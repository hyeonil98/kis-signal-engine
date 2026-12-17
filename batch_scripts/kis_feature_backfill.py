"""Backfill feature-table history by calling KIS directly (resumable).

Snapshots only start in 2026-12, so years of credit / short-sale / program-trade /
analyst-opinion history come from paging each API backwards per stock. Responses go
straight through the same parsers as the snapshot ETL into the typed tables (never into
tb_kis_snapshot), and tb_kis_backfill_progress records how far each (api, stock) got:
data rows and the progress row commit in one transaction, so a crash replays at most
one idempotent chunk. Runs under kis_lock with a deadline so it never blocks the
scheduled collection steps.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import bindparam, text

from batch_scripts.kis_collector import CollectSummary, Job, call_with_retry, run_jobs
from batch_scripts.kis_feature_etl import UPSERTS, ensure_feature_tables
from batch_scripts.kis_features import (
    CREDIT_KEY,
    INVESTOR_KEY,
    KEY_COLUMNS,
    OPINION_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
    Row,
    latest_wins,
    parse,
)
from batch_scripts.kis_params import build_request
from batch_scripts.kis_rows import dated_rows
from common_utils.kis_parse import ParseError
from db_utils import db_info

logger = logging.getLogger(__name__)

BACKFILL_DEFAULT_DAYS = 730
BACKFILL_DEFAULT_MINUTES = 300
# Nights are shared with live bots on the 20/s app-key limit.
BACKFILL_RATE = 6.0
# 131 calendar days hold at most 94 weekdays: always under the 100-row reply cap.
SHORT_SALE_SPAN_DAYS = 130
SHORT_SALE_PAGE_ROWS = 100
OPINION_PAGE_ROWS = 100
# Calls per (api, stock) visit, so one long history cannot starve the rest;
# the saved cursor resumes it on the next pass.
MAX_CALLS_PER_JOB = 12
# Investor flow first: it is the core supply/demand feature and had no history.
BACKFILL_KEYS: tuple[str, ...] = (
    INVESTOR_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
    CREDIT_KEY,
    OPINION_KEY,
)

TARGET = "_target"  # routing key on emitted rows, stripped before writing
PROGRESS = "progress"
_YMD = "%Y%m%d"
KST = ZoneInfo("Asia/Seoul")
# Block and date field each API pages backwards on (credit's input is a settle date).
_CURSOR_FIELD: dict[str, tuple[str, str]] = {
    CREDIT_KEY: ("output", "stlm_date"),
    INVESTOR_KEY: ("output2", "stck_bsop_date"),
    PROGRAM_KEY: ("output", "stck_bsop_date"),
    SHORT_SALE_KEY: ("output2", "stck_bsop_date"),
    OPINION_KEY: ("output", "stck_bsop_date"),
}


@dataclass(frozen=True)
class Progress:
    target_start: date
    cursor_date: date
    done: bool


def _short_window_start(cursor: date, target_start: date) -> date:
    return max(target_start, cursor - timedelta(days=SHORT_SALE_SPAN_DAYS))


def backfill_overrides(
    api_key: str, code: str, cursor: date, target_start: date
) -> dict[str, str]:
    """Lower-case overrides for build_request; they beat the sample defaults."""
    params = {"fid_input_iscd": code}
    if api_key == SHORT_SALE_KEY:
        params["fid_input_date_1"] = _short_window_start(cursor, target_start).strftime(
            _YMD
        )
        params["fid_input_date_2"] = cursor.strftime(_YMD)
    elif api_key == OPINION_KEY:
        params["fid_input_date_1"] = target_start.strftime(_YMD)
        params["fid_input_date_2"] = cursor.strftime(_YMD)
    else:
        params["fid_input_date_1"] = cursor.strftime(_YMD)
    return params


def _raw_next(
    api_key: str, oldest: date, rows: int, cursor: date, target_start: date
) -> date | None:
    if api_key == SHORT_SALE_KEY and rows < SHORT_SALE_PAGE_ROWS:
        return _short_window_start(cursor, target_start) - timedelta(days=1)
    if api_key == OPINION_KEY:
        if rows < OPINION_PAGE_ROWS:
            return None  # the whole [target_start, cursor] window fit in one page
        # The oldest day may continue on the next page: re-ask it unless that loops.
        return oldest if oldest < cursor else cursor - timedelta(days=1)
    return oldest - timedelta(days=1)


def next_cursor(
    api_key: str, body: Row, cursor: date, target_start: date
) -> date | None:
    """Next request end date, or None when this (api, stock) history is complete."""
    block, field = _CURSOR_FIELD[api_key]
    items = dated_rows(body.get(block) or [], field)
    if not items and api_key != SHORT_SALE_KEY:
        return None  # nothing older: listing date or end of KIS history
    # An empty short-sale window may just be a long halt: keep paging to the target.
    oldest = items[-1][0] if items else cursor
    nxt = _raw_next(api_key, oldest, len(items), cursor, target_start)
    if nxt is not None and nxt >= cursor:
        # The API ignored the requested date; looping would burn calls under kis_lock.
        raise ParseError(f"{api_key}: cursor did not move back from {cursor}")
    return None if nxt is None or nxt < target_start else nxt


def plan_progress(
    codes: Sequence[str],
    keys: Sequence[str],
    stored: dict[tuple[str, str], Progress],
    base: date,
    target_start: date,
) -> dict[tuple[str, str], Progress]:
    """Seed missing pairs at `base`; reopen finished ones when the target moves back."""
    plan: dict[tuple[str, str], Progress] = {}
    for code in codes:
        for key in keys:
            old = stored.get((key, code))
            if old is None:
                plan[(key, code)] = Progress(target_start, base, False)
            elif target_start < old.target_start:
                cursor = (
                    old.target_start - timedelta(days=1)
                    if old.done
                    else old.cursor_date
                )
                plan[(key, code)] = Progress(target_start, cursor, False)
            else:
                plan[(key, code)] = old
    return plan


def progress_jobs(
    codes: Sequence[str], keys: Sequence[str], progress: dict[tuple[str, str], Progress]
) -> list[Job]:
    """Stock-major, so a broken API fails between successes (no breaker trip)."""
    return [
        Job(key, code)
        for code in codes
        for key in keys
        if not progress[(key, code)].done
    ]


def until(
    jobs: Iterable[Job], deadline: float, clock: Callable[[], float]
) -> Iterator[Job]:
    for job in jobs:
        if clock() >= deadline:
            return
        yield job


def _progress_row(
    key: str, code: str, state: Progress, calls: int, rows: int, now: datetime
) -> Row:
    return {
        TARGET: PROGRESS, "api_key": key, "short_code": code,
        "target_start": state.target_start, "cursor_date": state.cursor_date,
        "done": int(state.done), "calls": calls, "rows_loaded": rows, "updated_at": now,
    }  # fmt: skip


def make_backfill_fetch(
    call_key: Callable[[str, dict[str, Any]], dict[str, Any]],
    progress: dict[tuple[str, str], Progress],
    base: date,
    clock: Callable[[], datetime],
) -> Callable[[Job], list[Row]]:
    """Rows for one (api, stock) visit; the progress row is emitted, not applied."""

    def fetch(job: Job) -> list[Row]:
        key, code = job.api_key, job.target
        state = progress[(key, code)]
        cursor, rows, calls, done = state.cursor_date, [], 0, False
        while calls < MAX_CALLS_PER_JOB and not done:
            overrides = backfill_overrides(key, code, cursor, state.target_start)
            req = build_request(key, overrides)
            body = call_with_retry(functools.partial(call_key, key, req))
            calls += 1
            parsed = parse(key, code, body, base, clock())
            rows += [dict(r, **{TARGET: key}) for r in parsed.rows]
            nxt = next_cursor(key, body, cursor, state.target_start)
            done = nxt is None
            cursor = state.target_start if nxt is None else nxt
        new = Progress(state.target_start, cursor, done)
        return [*rows, _progress_row(key, code, new, calls, len(rows), clock())]

    return fetch


def split_by_target(rows: Iterable[Row]) -> dict[str, list[Row]]:
    groups: dict[str, list[Row]] = {}
    for row in rows:
        target = row[TARGET]
        groups.setdefault(target, []).append(
            {k: v for k, v in row.items() if k != TARGET}
        )
    return groups


def _apply_progress(
    progress: dict[tuple[str, str], Progress], rows: Iterable[Row]
) -> None:
    for p in rows:
        key = (p["api_key"], p["short_code"])
        progress[key] = Progress(p["target_start"], p["cursor_date"], bool(p["done"]))


def write_grouped(
    engine: Any, progress: dict[tuple[str, str], Progress]
) -> Callable[[list[Row]], int]:
    """Data and progress commit together; the in-memory cursor follows only a commit.

    If the write fails, run_jobs drops the chunk and the next pass re-fetches it from
    the old cursor — never from a cursor whose rows were lost.
    """

    def write(rows: list[Row]) -> int:
        groups = split_by_target(rows)
        steps = groups.pop(PROGRESS, [])
        written = 0
        with engine.begin() as conn:
            for target, items in groups.items():
                unique = latest_wins(items, KEY_COLUMNS[target])
                conn.execute(text(UPSERTS[target]), unique)
                written += len(unique)
            if steps:
                conn.execute(text(db_info.UPSERT_KIS_BACKFILL_PROGRESS), steps)
        _apply_progress(progress, steps)
        return written

    return write


def load_progress(
    engine: Any, keys: Sequence[str], codes: Sequence[str]
) -> dict[tuple[str, str], Progress]:
    if not codes:
        return {}
    sql = text(db_info.SELECT_KIS_BACKFILL_PROGRESS).bindparams(
        bindparam("api_keys", expanding=True), bindparam("codes", expanding=True)
    )
    with engine.connect() as conn:
        rows = conn.execute(sql, {"api_keys": list(keys), "codes": list(codes)})
        return {(r[0], r[1]): Progress(r[2], r[3], bool(r[4])) for r in rows}


def _merge(total: CollectSummary, part: CollectSummary) -> None:
    for name in ("calls", "ok", "failed", "rows", "write_failures", "failed_rows"):
        setattr(total, name, getattr(total, name) + getattr(part, name))
    total.failed_by_api.update(part.failed_by_api)
    total.aborted = total.aborted or part.aborted


def run_passes(
    next_jobs: Callable[[], list[Job]],
    run_pass: Callable[[list[Job]], CollectSummary],
    deadline: float,
    monotonic: Callable[[], float],
) -> CollectSummary:
    """Revisit unfinished pairs until done or out of time (visits are capped)."""
    total = CollectSummary()
    while monotonic() < deadline and (jobs := next_jobs()):
        part = run_pass(jobs)
        _merge(total, part)
        if part.aborted or part.ok == 0:
            break  # nothing advanced: another pass would only repeat the failures
    return total


@dataclass
class BackfillResult:
    summary: CollectSummary
    jobs: int
    remaining: int


def kst_now() -> datetime:
    """Naive KST wall clock, matching fetched_at elsewhere regardless of host TZ."""
    return datetime.now(KST).replace(tzinfo=None)


def backfill_universe(
    batch: Any, base: date, days: int, codes: Sequence[str] | None
) -> list[str]:
    """--codes, else all stocks traded in the window, delisted ones included."""
    if codes:
        return list(codes)
    return batch.stocks_traded_between(base - timedelta(days=days), base)


def run_feature_backfill(
    batch: Any,
    *,
    codes: Sequence[str] | None,
    limit: int | None,
    days: int,
    minutes: float,
    dry_run: bool,
    monotonic: Callable[[], float],
) -> BackfillResult:
    base: date = batch.base_date()
    universe = backfill_universe(batch, base, days, codes)[: limit or None]
    stored = load_progress(batch.engine, BACKFILL_KEYS, universe)
    progress = plan_progress(
        universe, BACKFILL_KEYS, stored, base, base - timedelta(days=days)
    )
    pending = len(progress_jobs(universe, BACKFILL_KEYS, progress))
    if dry_run:
        return BackfillResult(CollectSummary(), pending, pending)
    with batch.engine.connect() as conn:
        ensure_feature_tables(conn)
    fetch = make_backfill_fetch(batch.call_key, progress, base, kst_now)
    write = write_grouped(batch.engine, progress)
    deadline = monotonic() + minutes * 60
    summary = run_passes(
        lambda: progress_jobs(universe, BACKFILL_KEYS, progress),
        lambda todo: run_jobs(until(todo, deadline, monotonic), fetch, write),
        deadline,
        monotonic,
    )
    return BackfillResult(summary, pending, sum(not p.done for p in progress.values()))
