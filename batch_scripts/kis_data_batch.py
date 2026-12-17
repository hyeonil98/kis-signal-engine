"""KIS data collection batch.

Steps: kis_market, kis_flow (typed tables); kis_all_market, kis_all_stock, kis_all_us
(every other probed API, whole response as JSON in tb_kis_snapshot).

    uv run python batch_scripts/kis_data_batch.py --step kis_flow --limit 20
    uv run python batch_scripts/kis_data_batch.py --step kis_flow --dry-run

Pure job/fetch builders are module functions (unit-tested with fakes); KisDataBatch
only adds the real KIS session, DB engine, lock and logging around them.
"""

from __future__ import annotations

import argparse
import fcntl
import os
import sys
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import bindparam, text

from batch_scripts.kis_collector import (
    CollectSummary,
    Job,
    Row,
    call_with_retry,
    run_jobs,
    to_json,
)
from batch_scripts.kis_generic import (
    MAX_PAGES,
    PAGED_APIS,
    US_EXCHANGES,
    fetch_all_pages,
    make_generic_fetch,
    parse_us_code,
    target_jobs,
    us_code,
)
from batch_scripts.kis_generic import market_jobs as generic_market_jobs
from batch_scripts.kis_registry import (
    KIS_EVENING_RATE,
    MARKET_JOBS,
    MAX_FAIL_RATIO,
    MAX_TRAILING_DAYS,
    STOCK_API_KEY,
    TRAILING_UPSERT_DAYS,
    investor_params,
)
from batch_scripts.kis_rows import investor_rows, snapshot_rows
from batch_scripts.kis_targets import (
    SCOPE_ELW,
    SCOPE_ETF,
    SCOPE_STOCK,
    SCOPE_US,
    load_targets,
)

Caller = Callable[[str, str, dict[str, str]], dict[str, Any]]
Clock = Callable[[], datetime]
STEPS = ("kis_market", "kis_flow", "kis_all_market", "kis_all_stock", "kis_all_us")
GENERIC_STEPS = frozenset({"kis_all_market", "kis_all_stock", "kis_all_us"})
# Generic steps mix ~150 different APIs; a few that answer errors for some instruments
# (e.g. ETF-only APIs on ETNs) are expected, a dead KIS is caught by the breaker.
GENERIC_MAX_FAIL_RATIO = 0.2


def fail_limit(step: str) -> float:
    return GENERIC_MAX_FAIL_RATIO if step in GENERIC_STEPS else MAX_FAIL_RATIO


# One call per instrument per API: weekdays take the most liquid names, --top 0 = all.
DEFAULT_TOP = 200
UNLIMITED = 1_000_000  # LIMIT bound used when --top 0 asks for everyone
ETF_SHARE = 4  # ETFs/ELWs get top // ETF_SHARE slots next to the stocks
US_TOP_FACTOR = 2  # the US universe is broader, so it gets twice the top
US_MAX_AGE_DAYS = 5  # older US prices mean us_daily stalled; warn, the names still work
# Steps whose --codes are domestic short codes.
DOMESTIC_CODE_STEPS = frozenset({"kis_flow", "kis_all_stock"})


def universe_limits(top: int) -> dict[str, int | None]:
    """Instruments per scope; None = everyone (top == 0)."""
    if top == 0:
        return {SCOPE_STOCK: None, SCOPE_ETF: None, SCOPE_ELW: None, SCOPE_US: None}
    side = max(1, top // ETF_SHARE)
    return {SCOPE_STOCK: top, SCOPE_ETF: side, SCOPE_ELW: side, SCOPE_US: top * US_TOP_FACTOR}


def codes_for(step: str, codes: list[str] | None) -> list[str] | None:
    """run_batch's --codes are domestic; never hand them to market or US steps."""
    return codes if step in DOMESTIC_CODE_STEPS else None


LOG_TYPE = "kis_data_batch"
LOCK_DIR = Path(__file__).resolve().parents[1] / "logs"


# ── Pure builders ─────────────────────────────────────────────────────────
def flow_jobs(codes: Iterable[str], skip: set[str] | None = None) -> list[Job]:
    done = skip or set()
    return [Job(STOCK_API_KEY, code) for code in codes if code not in done]


def market_jobs() -> list[Job]:
    return [Job(m.api_key, "", m.variant) for m in MARKET_JOBS]


def make_flow_fetch(
    call: Caller, base: date, now: Clock, trailing_days: int
) -> Callable[[Job], list[Row]]:
    def fetch(job: Job) -> list[Row]:
        params = investor_params(job.target, base)
        body = call_with_retry(lambda: call("domestic", STOCK_API_KEY, params))
        return investor_rows(job.target, body, base, now(), trailing_days)

    return fetch


def make_market_fetch(
    call: Caller, base: date, now: Clock, trailing_days: int
) -> Callable[[Job], list[Row]]:
    specs = {(m.api_key, m.variant): m for m in MARKET_JOBS}

    def fetch(job: Job) -> list[Row]:
        spec = specs[(job.api_key, job.variant)]
        params = dict(spec.params(base))
        body = call_with_retry(lambda: call(spec.pkg, spec.api_key, params))
        rows = snapshot_rows(
            spec.api_key, spec.variant, body, base, now(), trailing_days, spec.output_key
        )
        return [dict(r, payload=to_json(r["payload"])) for r in rows]

    return fetch


def plan_calls(step: str, n_stocks: int) -> int:
    if step == "kis_flow":
        return n_stocks
    if step == "kis_market":
        return len(MARKET_JOBS)
    if step == "kis_all_market":
        return len(generic_market_jobs(load_targets()))
    raise ValueError(f"unknown step: {step}")


LOCK_NAME = ".kis_data.lock"
_LOCK_MODE = 0o666


@contextmanager
def kis_lock() -> Iterator[bool]:
    """One KIS collection process at a time, across both the root and deploy-user crontabs.

    A single lock (not per step) because the 20/s budget is per app key while the rate
    limiter is per process — two KIS steps in parallel would together exceed it.
    """
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    path = LOCK_DIR / LOCK_NAME
    fd = os.open(path, os.O_RDWR | os.O_CREAT, _LOCK_MODE)
    try:
        try:
            os.fchmod(fd, _LOCK_MODE)  # umask would otherwise drop group/other write
        except PermissionError:
            pass  # created by the other account, which already set the mode
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


# ── Real wiring (KIS session, DB) ─────────────────────────────────────────
def _write_rows(engine: Any, sql: str) -> Callable[[list[Row]], int]:
    def write(rows: list[Row]) -> int:
        with engine.begin() as conn:
            conn.execute(text(sql), rows)
        return len(rows)

    return write


class KisDataBatch:
    """Collects KIS data into tb_kis_* tables. API and engine are created lazily."""

    def __init__(self, rate_per_second: float = KIS_EVENING_RATE) -> None:
        from common_utils.log_config import set_logging

        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.rate_per_second = rate_per_second
        self._api: Any = None
        self._engine: Any = None

    @property
    def engine(self) -> Any:
        if self._engine is None:
            from db_utils.db_manager import engine

            self._engine = engine
        return self._engine

    def call(self, pkg: str, method: str, params: dict[str, str]) -> dict[str, Any]:
        return getattr(getattr(self._session(), pkg), method)(**params)

    def call_key(self, key: str, params: dict[str, Any]) -> dict[str, Any]:
        """Call by catalog key with raw KIS field names (generic steps)."""
        api = self._session()
        if key not in PAGED_APIS:
            return api.call(key, **params)

        def request(sent: dict[str, Any], cont: str) -> tuple[dict[str, Any], str]:
            data, more = api.session.request(key, sent, tr_cont=cont)
            return data, more

        return fetch_all_pages(request, params, MAX_PAGES)

    def _session(self) -> Any:
        """Lazy KIS session on the real host; shares KISClient's token cache (no new keys)."""
        if self._api is None:
            from dotenv import load_dotenv

            from kis_api import KISOpenAPI

            load_dotenv()
            env = os.getenv("TRADING_ENV") or "real"
            self._api = KISOpenAPI(env=env, rate_per_second=self.rate_per_second)
            # _client.py lets KIS_RATE_LIMIT silently override the requested rate.
            override = os.getenv("KIS_RATE_LIMIT")
            self.logger.info(
                f"[kis] env={env} rate={self.rate_per_second}/s"
                + (f" (KIS_RATE_LIMIT={override} 가 우선 적용됨)" if override else "")
            )
        return self._api

    def ensure_tables(self) -> None:
        # Once per run: per-stock DDL caused metadata-lock stalls before (us_daily_batch).
        from db_utils import db_info

        with self.engine.begin() as conn:
            conn.execute(text(db_info.CREATE_KIS_INVESTOR_DAILY))
            conn.execute(text(db_info.CREATE_KIS_SNAPSHOT))

    def base_date(self) -> date:
        from db_utils import db_info

        with self.engine.connect() as conn:
            value = conn.execute(text(db_info.SELECT_KIS_BASE_DATE)).scalar()
        if value is None:
            raise RuntimeError("daily_stock_prices is empty; run the daily step first")
        return value

    def _scalars(self, sql: str, base: date) -> list[str]:
        with self.engine.connect() as conn:
            return [r[0] for r in conn.execute(text(sql), {"base_date": base})]

    def _fetch_rows(self, sql: str, params: dict[str, Any]) -> list[tuple[Any, ...]]:
        with self.engine.connect() as conn:
            return [tuple(r) for r in conn.execute(text(sql), params)]

    def _top_codes(self, sql: str, base: date, n: int | None) -> list[str]:
        rows = self._fetch_rows(sql, {"base_date": base, "n": UNLIMITED if n is None else n})
        return [r[0] for r in rows]

    def top_stock_codes(self, base: date, n: int | None = None) -> list[str]:
        """Stocks (no ETF/ETN) traded on `base`, by traded value; None = all."""
        from db_utils import db_info

        return self._top_codes(db_info.SELECT_KIS_TOP_STOCKS, base, n)

    def stocks_traded_between(self, start: date, end: date) -> list[str]:
        """Stocks (no ETF/ETN) with any daily price in [start, end], most recent first."""
        from db_utils import db_info

        params = {"start": start, "end": end}
        return [r[0] for r in self._fetch_rows(db_info.SELECT_KIS_STOCKS_TRADED_BETWEEN, params)]

    def _us_codes(self, base: date, n: int | None) -> list[str]:
        from db_utils import db_info

        sql = text(db_info.SELECT_KIS_TOP_US).bindparams(bindparam("exchanges", expanding=True))
        with self.engine.connect() as conn:
            params = {"n": UNLIMITED if n is None else n, "exchanges": list(US_EXCHANGES)}
            rows = conn.execute(sql, params).fetchall()
        if rows and (base - rows[0][2]).days > US_MAX_AGE_DAYS:
            self.logger.warning(f"[kis_all_us] 미국 일봉 최신일 {rows[0][2]} — us_daily 정체 의심")
        return [us_code(r[0], r[1]) for r in rows]

    def _universe(self, base: date, top: int) -> dict[str, list[str]]:
        from db_utils import db_info

        limits = universe_limits(top)
        found = {
            SCOPE_STOCK: self._top_codes(db_info.SELECT_KIS_TOP_STOCKS, base, limits[SCOPE_STOCK]),
            SCOPE_ETF: self._top_codes(db_info.SELECT_KIS_TOP_ETFS, base, limits[SCOPE_ETF]),
            SCOPE_ELW: self._top_codes(db_info.SELECT_KIS_TOP_ELWS, base, limits[SCOPE_ELW]),
        }
        for scope, codes in found.items():
            if not codes:
                self.logger.warning(f"[kis_all_stock] {scope} 대상 0건 (기준일 {base})")
        return found

    def generic_jobs(self, step: str, base: date, codes: list[str] | None, top: int) -> list[Job]:
        targets = load_targets()
        if step == "kis_all_market":
            return generic_market_jobs(targets)
        if step == "kis_all_us":
            us = codes or self._us_codes(base, universe_limits(top)[SCOPE_US])
            for code in us:
                parse_us_code(code)  # fail fast on "AAPL" instead of sending SYMB=""
            return target_jobs(targets, SCOPE_US, us)
        universe = {SCOPE_STOCK: codes} if codes else self._universe(base, top)
        return [
            job for scope, found in universe.items() for job in target_jobs(targets, scope, found)
        ]

    def jobs_for(self, step: str, base: date, codes: list[str] | None, resume: bool) -> list[Job]:
        from db_utils import db_info

        if step == "kis_market":
            return market_jobs()
        universe = codes or self._scalars(db_info.SELECT_KIS_UNIVERSE, base)
        skip = set(self._scalars(db_info.SELECT_KIS_COLLECTED_CODES, base)) if resume else set()
        return flow_jobs(universe, skip)

    def run(
        self,
        step: str,
        *,
        codes: list[str] | None = None,
        limit: int | None = None,
        dry_run: bool = False,
        resume: bool = False,
        trailing_days: int = TRAILING_UPSERT_DAYS,
        top: int = DEFAULT_TOP,
    ) -> CollectSummary:
        if step not in STEPS:
            raise ValueError(f"unknown step: {step}")
        if limit is not None and limit < 0:
            raise ValueError("limit must be >= 0")
        if top < 0:
            raise ValueError("top must be >= 0")
        if not dry_run:
            self.ensure_tables()  # before --resume reads the table on a first run
        base = self.base_date()
        if step in GENERIC_STEPS:
            jobs = self.generic_jobs(step, base, codes, top)[:limit]
        else:
            jobs = self.jobs_for(step, base, codes, resume)[:limit]
        self.logger.info(
            f"[{step}] 기준일 {base} · 호출 예정 {len(jobs):,}건 "
            f"· 예상 {len(jobs) / self.rate_per_second / 60:.1f}분"
        )
        if dry_run:
            return CollectSummary(calls=0)
        return self._collect(step, base, jobs, trailing_days)

    def _collect(
        self, step: str, base: date, jobs: list[Job], trailing_days: int
    ) -> CollectSummary:
        from db_utils import db_info

        if step == "kis_flow":
            fetch = make_flow_fetch(self.call, base, datetime.now, trailing_days)
            write = _write_rows(self.engine, db_info.UPSERT_KIS_INVESTOR_DAILY)
        elif step in GENERIC_STEPS:
            targets = {t.key: t for t in load_targets()}
            # Watchlist APIs (intstock_*) answer only for the account's own HTS id;
            # the session loads .env, so open it before reading LOGIN_ID.
            self._session()
            fixed = {"user_id": os.getenv("LOGIN_ID", "")}
            fetch = make_generic_fetch(self.call_key, targets, base, datetime.now, fixed)
            write = _write_rows(self.engine, db_info.UPSERT_KIS_SNAPSHOT)
        else:
            fetch = make_market_fetch(self.call, base, datetime.now, trailing_days)
            write = _write_rows(self.engine, db_info.UPSERT_KIS_SNAPSHOT)
        summary = run_jobs(jobs, fetch, write)
        self.logger.info(f"[{step}] {summary_text(summary)}")
        return summary


def summary_text(summary: CollectSummary) -> str:
    top = ", ".join(f"{k}({v})" for k, v in summary.failed_by_api.most_common(3))
    aborted = " · **중단(실패 누적)**" if summary.aborted else ""
    lost = f" · **DB 쓰기 실패 {summary.failed_rows:,}행**" if summary.write_failures else ""
    return (
        f"호출 {summary.calls:,} · 실패 {summary.failed:,} · 저장 {summary.rows:,}행"
        f"{' · 실패상위 ' + top if top else ''}{aborted}{lost}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="KIS 데이터 수집")
    ap.add_argument("--step", choices=STEPS, required=True)
    ap.add_argument("--codes", nargs="*", help="종목코드 지정 (kis_flow)")
    ap.add_argument("--limit", type=int, help="앞에서 N건만")
    ap.add_argument("--rate", type=float, default=KIS_EVENING_RATE, help="초당 호출 수")
    ap.add_argument("--resume", action="store_true", help="기준일에 이미 받은 종목 건너뛰기")
    ap.add_argument(
        "--trailing-days",
        type=int,
        default=TRAILING_UPSERT_DAYS,
        help=f"응답 중 최근 N 영업일 저장 (최대 {MAX_TRAILING_DAYS}, 백필용)",
    )
    ap.add_argument(
        "--top", type=int, default=DEFAULT_TOP,
        help=f"kis_all_stock/us: 거래대금 상위 N (기본 {DEFAULT_TOP}, 0=전체)",
    )  # fmt: skip
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.limit is not None and args.limit < 0:
        ap.error("--limit must be >= 0")
    if args.top < 0:
        ap.error("--top must be >= 0")
    if not 1 <= args.trailing_days <= MAX_TRAILING_DAYS:
        ap.error(f"--trailing-days must be 1..{MAX_TRAILING_DAYS}")
    with kis_lock() as acquired:
        if not acquired:
            print(f"[{args.step}] 다른 프로세스가 실행 중이라 건너뜀")
            return 0
        summary = KisDataBatch(rate_per_second=args.rate).run(
            args.step,
            codes=args.codes,
            limit=args.limit,
            dry_run=args.dry_run,
            resume=args.resume,
            trailing_days=args.trailing_days,
            top=args.top,
        )
    failed = summary.aborted or summary.write_failures or summary.fail_ratio > fail_limit(args.step)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
