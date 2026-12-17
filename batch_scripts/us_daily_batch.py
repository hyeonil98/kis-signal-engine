"""미국주식 일봉 수집 배치 (나스닥 · 뉴욕 · 아멕스)

- API: 해외주식 기간별시세 `HHDFS76240000` (`kis_api` → `api.overseas.dailyprice`)
- 저장: `us_daily_prices` UPSERT (거래소코드 + 심볼 + 현지 거래일이 키)

언제 돌리나
-----------
미국 정규장 마감은 한국 시각으로 **서머타임 05:00 / 표준시 06:00** 이다.
그래서 크론은 **07:00 KST** 다 — 두 경우 모두 마감 뒤이고, 07:20 의 해외선물 분봉
배치보다 앞이라 유량이 겹치지 않는다.

이 배치가 조심하는 것
---------------------
1. **"OK 인데 0행"** 을 안 만든다. 일봉이 5개월 반 멈춰 있었는데 배치는 매일 OK 를
   냈던 전례가 있다(korea_data_pipeline_bugs). 여기서는 저장한 행 수를 세어 요약에
   싣고, 한 행도 안 늘면 그 사실을 **경고로** 남긴다.

2. **날짜를 DB 시각으로 정하지 않는다.** DB 는 UTC 다. 게다가 여기서 다루는 날짜는
   한국도 UTC 도 아닌 **미국 현지 거래일**(API 가 주는 `xymd`)이다. 우리가 계산하지
   않고 API 가 준 값을 그대로 쓴다.

3. **호출당 100일** 이 상한이다. 이력을 채우려면 `bymd` 를 과거로 밀며 여러 번
   불러야 한다. 종목당 왕복이 늘어나므로 `--max-back-days` 로 상한을 둔다
   (국내 일봉 배치가 같은 이유로 두고 있는 옵션이다).

4. **유량은 앱키 단위** 다. 봇·다른 배치와 나눠 쓴다. 기본을 12건/초로 잡아
   실전 한도 20건/초에 여유를 남긴다. `KIS_RATE_LIMIT` 로 덮을 수 있다.

실행:
  python batch_scripts/us_daily_batch.py                       # 증분 (전 거래소)
  python batch_scripts/us_daily_batch.py --exchanges NAS
  python batch_scripts/us_daily_batch.py --symbols AAPL MSFT
  python batch_scripts/us_daily_batch.py --max-back-days 500   # 신규 종목 이력 상한
  python batch_scripts/us_daily_batch.py --limit 50 --dry-run
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta, timezone
from typing import Iterable, Optional

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from batch_scripts.base_batch import BaseBatch
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_US_DAILY_PRICES,
    CREATE_US_STOCK_INFO,
    SELECT_US_COLLECTION_GAPS,
    SELECT_US_TARGET_STOCKS,
    SELECT_US_LAST_TRADE_DATE,
    UPSERT_US_DAILY_PRICE,
    US_DAILY_PRICE_TABLE,
    US_EXCHANGES,
)

SLACK_CHANNEL = "자동매매"
LOG_TYPE = "us_daily_batch"

# 한 번의 dailyprice 호출이 돌려주는 최대 일수 (KIS 문서/실측)
ROWS_PER_CALL = 100
# 이력을 채울 때 종목당 최대 왕복 수. 100일 × 40 = 약 11년.
MAX_CALLS_PER_SYMBOL = 40
# 신규 종목의 기본 수집 범위. 전략이 224거래일(≈1년)을 보므로 2년이면 넉넉하다.
# 국내 배치와 같은 이유로 상한을 둔다 — 전 이력을 긁으면 종목당 30~40 왕복이다.
DEFAULT_MAX_BACK_DAYS = 800


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    s = str(value).strip().replace(",", "")
    if not s or s in ("-", "null"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _to_int(value) -> Optional[int]:
    f = _to_float(value)
    return int(f) if f is not None else None


def last_completed_us_session(now_utc: Optional[datetime] = None) -> date:
    """**마감이 끝난** 가장 최근 미국 거래일(현지 날짜)을 돌려준다.

    왜 필요한가: 장중이나 장전에 부르면 API 가 **그날의 부분 캔들**을 준다.
    실제로 한국 시각 20:46(미국 동부 07:46, 개장 전)에 돌렸더니 AAPL 의 그날 행이
    거래량 115,092 로 들어왔다 — 전날은 3,900만 주였다. 이런 행이 섞이면
    "거래량 50일 평균의 1.5배" 같은 조건이 통째로 틀어지고, 52주 신고가도 흔들린다.

    타임존 라이브러리를 안 쓰는 이유: 윈도우엔 tzdata 가 없을 수 있어 `ZoneInfo`
    가 환경에 따라 죽는다. 대신 **UTC 로만** 판정한다 —
      · 서머타임(EDT, UTC-4) 마감 16:00 → 20:00 UTC
      · 표준시(EST,  UTC-5) 마감 16:00 → 21:00 UTC
    그래서 `21:30 UTC` 를 넘겼으면 그 날짜의 장은 두 경우 모두 끝나 있다.
    (30분은 지연 체결·정정 대비 여유다. 늦게 잡는 건 안전하고, 이르게 잡는 건 아니다.)
    """
    now_utc = now_utc or datetime.now(timezone.utc)
    # UTC 날짜 D 의 미국 장은 같은 D 의 21:30 UTC 이후에 확실히 끝나 있다.
    cutoff = now_utc.replace(hour=21, minute=30, second=0, microsecond=0)
    session = now_utc.date() if now_utc >= cutoff else now_utc.date() - timedelta(days=1)
    # 주말이면 직전 금요일로. (미국 공휴일은 그날 데이터가 아예 안 오므로 문제없다)
    while session.weekday() >= 5:            # 5=토, 6=일
        session -= timedelta(days=1)
    return session


def _parse_xymd(value) -> Optional[date]:
    s = str(value or "").strip()
    if len(s) != 8 or not s.isdigit():
        return None
    try:
        return date(int(s[:4]), int(s[4:6]), int(s[6:]))
    except ValueError:
        return None


class UsDailyBatch(BaseBatch):
    """미국주식 일봉을 증분 수집해 `us_daily_prices` 에 넣는다."""

    def __init__(self, env: Optional[str] = None, rate_per_second: float = 12.0):
        super().__init__()
        from common_utils.log_config import set_logging
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)

        # 실전 키로만 해외 시세가 나온다. 모의는 해외주식 시세를 주지 않는다.
        self.env = env or os.getenv("TRADING_ENV") or "real"
        self.rate_per_second = rate_per_second
        self._api = None
        self._tables_ready = False
        self.max_back_days: Optional[int] = DEFAULT_MAX_BACK_DAYS

    # ── 준비 ────────────────────────────────────────────────────

    @property
    def api(self):
        """KIS 클라이언트. 지연 생성 — dry-run 목록만 볼 때 토큰을 안 건드린다."""
        if self._api is None:
            from kis_api import KISOpenAPI
            self._api = KISOpenAPI(env=self.env, rate_per_second=self.rate_per_second)
        return self._api

    def _ensure_tables(self):
        # 배치 시작에 **한 번만** 친다. 종목마다 DDL 을 날리면 메타데이터 락이
        # 걸려 같이 도는 웹 API 가 100초씩 멈춘다 (2026-09-12 실측).
        if self._tables_ready:
            return
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_US_STOCK_INFO))
            conn.execute(text(CREATE_US_DAILY_PRICES))
        self._tables_ready = True

    def _notify(self, msg: str, level: str = "info", slack: bool = True):
        getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception as e:
                self.logger.warning(f"슬랙 전송 실패: {e}")

    # ── 대상 조회 ───────────────────────────────────────────────

    def get_targets(self, exchange: Optional[str] = None,
                    symbols: Optional[Iterable[str]] = None,
                    limit: Optional[int] = None) -> list[dict]:
        self._ensure_tables()
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_TARGET_STOCKS),
                                {"exchange_code": exchange}).all()
        targets = [{"exchange_code": r[0], "symbol": r[1],
                    "english_name": r[2], "korean_name": r[3]} for r in rows]

        if symbols:
            wanted = {s.strip().upper() for s in symbols}
            targets = [t for t in targets if t["symbol"].upper() in wanted]
            missing = wanted - {t["symbol"].upper() for t in targets}
            if missing:
                self.logger.warning(
                    f"마스터에 없는 심볼 {len(missing)}건은 건너뛴다: {sorted(missing)[:10]}"
                )
        if limit:
            targets = targets[:limit]
        return targets

    def get_gaps(self, min_rows: int = 0, stale_days: int = 7,
                 limit: int = 100000) -> list[dict]:
        """수집이 빈 종목을 찾는다. 세 종류를 구분해서 돌려준다.

        - `MISSING` : 한 행도 없다. 일시적 오류로 통째로 빠진 경우 (첫 전수 수집에서 78종목)
        - `SHORT`   : 행 수가 `min_rows` 미만. **주의 — 대부분은 정상이다.**
                      2025-07 이후 상장한 종목은 API 에 그 이전 데이터가 아예 없다
                      (실측 확인). 그래서 기본값은 0 = 안 본다.
        - `STALE`   : 최근 수집이 끊겼다

        전략은 이 셋을 **"조건 미달" 과 구분하지 못한다.** 지표가 252거래일을 요구해
        이력이 짧으면 NaN 이 되어 조용히 빠지기 때문이다. 그래서 따로 센다.
        """
        self._ensure_tables()
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_COLLECTION_GAPS), {
                "min_rows":     max(0, min_rows),
                "stale_before": date.today() - timedelta(days=max(1, stale_days)),
                "limit":        limit,
            }).mappings().all()
        return [dict(r) for r in rows]

    def fill_gaps(self, min_rows: int = 0, stale_days: int = 7,
                  limit: Optional[int] = None, dry_run: bool = False) -> dict:
        """빈 종목을 **처음부터 다시** 긁는다.

        증분(`run()`)과 다른 점: `since` 를 무시하고 `max_back_days` 만큼 과거까지
        다시 받는다. 증분은 마지막 수집일 다음부터만 채우므로, 앞이 비어 있으면
        영원히 안 채워진다 — 실제로 AAPL 이 그랬다(시험 삼아 200일만 받아 둔 뒤
        전수 수집이 그걸 '기존 종목' 으로 보고 앞으로만 채웠다).

        멱등하다. API 에 더 이상 과거가 없는 종목은 몇 번을 돌려도 그대로 짧다.
        """
        gaps = self.get_gaps(min_rows=min_rows, stale_days=stale_days)
        if limit:
            gaps = gaps[:limit]

        kinds: dict[str, int] = {}
        for g in gaps:
            kinds[g["gap_kind"]] = kinds.get(g["gap_kind"], 0) + 1
        dr = " [DRY-RUN]" if dry_run else ""
        self.logger.info(
            f"===== 미국주식 일봉 구멍 메우기{dr} — 대상 {len(gaps):,}종목 "
            f"({', '.join(f'{k} {v:,}' for k, v in sorted(kinds.items()))}) ====="
        )
        if not gaps:
            self._notify("[미국주식 구멍] 메울 종목이 없다")
            return {"targets": 0, "saved": 0, "success": 0, "failed": 0, "kinds": kinds}

        if dry_run:
            for g in gaps[:20]:
                self.logger.info(f"    {g['gap_kind']:<8} {g['exchange_code']} "
                                 f"{g['symbol']:<8} 행={g['rows_cnt']} 최근={g['last_date']}")
            return {"targets": len(gaps), "saved": 0, "success": 0, "failed": 0,
                    "kinds": kinds, "dry_run": True}

        today = date.today()
        last_session = last_completed_us_session()
        before = self._row_count()
        saved = success = failed = 0
        started = datetime.now()

        for i, g in enumerate(gaps, 1):
            try:
                # since=None → 처음부터. 이게 증분과의 핵심 차이다.
                rows = self.fetch_symbol(g["exchange_code"], g["symbol"], None, today,
                                         last_session=last_session)
                if rows:
                    saved += self.save(rows)
                success += 1
            except Exception as e:
                failed += 1
                self.logger.warning(f"[{g['exchange_code']}/{g['symbol']}] 실패: {e}")
            if i % 100 == 0:
                self.logger.info(f"  진행 {i:,}/{len(gaps):,} — 저장 {saved:,}행 · "
                                 f"실패 {failed:,} · 경과 {str(datetime.now()-started).split('.')[0]}")

        after = self._row_count()
        added = (after - before if (before is not None and after is not None) else None)
        if success == 0 and failed > 0:
            raise RuntimeError(f"전 종목 실패 ({failed:,}/{len(gaps):,}) — 토큰·유량·네트워크를 볼 것")

        # 메운 뒤에도 남은 구멍을 다시 센다. "돌렸다" 와 "메워졌다" 는 다르다.
        remaining = self.get_gaps(min_rows=min_rows, stale_days=stale_days)
        added_str = f"+{added:,}행" if added is not None else "증가분 측정 실패"
        self._notify(
            f"[미국주식 구멍] {added_str} · 대상 {len(gaps):,} · 실패 {failed:,} · "
            f"남은 구멍 {len(remaining):,} · {str(datetime.now()-started).split('.')[0]}"
        )
        return {"targets": len(gaps), "saved": saved, "added_rows": added,
                "success": success, "failed": failed, "kinds": kinds,
                "remaining": len(remaining),
                "elapsed_sec": (datetime.now() - started).total_seconds()}

    def get_last_dates(self) -> dict[tuple, date]:
        """(거래소, 심볼) → 마지막 수집일. 한 번에 긁어 온다 (종목마다 조회하면 느리다)."""
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_LAST_TRADE_DATE)).all()
        return {(r[0], r[1]): r[2] for r in rows if r[2]}

    # ── 수집 ────────────────────────────────────────────────────

    def _dailyprice_with_retry(self, exchange_code: str, symbol: str,
                               bymd: str, attempts: int = 3) -> dict:
        """일시적 오류는 다시 걸어 본다.

        왜 필요한가: 첫 전수 수집에서 실패한 종목을 로그로 들여다봤더니 **전부**
        일시적 오류였다 — HTTP 500 이 12건, 연결 끊김이 3건, 종목 자체 문제는 0건.
        게다가 그중엔 DXCM(덱스컴) 같은 대형주가 있었다. 한 번 실패하고 넘어가면
        그 종목만 데이터가 비고, 전략은 "조건 미달" 로 조용히 지나친다.

        `KISApiError`(rt_cd != '0')는 **다시 걸지 않는다.** 그건 KIS 가 요청을 이해하고
        거절한 것이라 같은 요청을 반복해 봐야 같은 답이 오고, 유량만 깎는다.
        """
        import time
        import requests

        last_error = None
        for attempt in range(1, attempts + 1):
            try:
                return self.api.overseas.dailyprice(
                    auth="", excd=exchange_code, symb=symbol,
                    gubn="0", bymd=bymd, modp="1",
                )
            except requests.exceptions.RequestException as e:
                last_error = e
                if attempt < attempts:
                    # 서버가 힘들어하는 중이면 바로 다시 걸어도 같은 답이 온다
                    time.sleep(0.5 * attempt)
                    self.logger.debug(
                        f"[{exchange_code}/{symbol}] 일시적 오류, 재시도 "
                        f"{attempt}/{attempts - 1}: {str(e)[:80]}"
                    )
        raise last_error

    def fetch_symbol(self, exchange_code: str, symbol: str,
                     since: Optional[date], today: date,
                     last_session: Optional[date] = None) -> list[dict]:
        """한 종목의 일봉을 `since` 다음날까지 거슬러 모은다.

        `since` 가 None 이면 신규 종목 — `max_back_days` 만큼 과거까지.
        API 는 `bymd` 기준 **과거 방향으로 최대 100일** 을 준다.
        """
        if since is None:
            floor = (today - timedelta(days=self.max_back_days)
                     if self.max_back_days else date(1990, 1, 1))
        else:
            floor = since        # 이 날짜는 이미 있다. 이보다 최신만 새로 쌓인다.

        # 마감 안 끝난 날의 **부분 캔들**은 받지 않는다 (last_completed_us_session 주석)
        ceiling = last_session if last_session is not None else last_completed_us_session()

        rows: list[dict] = []
        bymd = ""                # 빈 값 = 오늘 기준
        seen_dates: set[date] = set()
        prev_oldest: Optional[date] = None      # 진전 여부 판정용

        for _ in range(MAX_CALLS_PER_SYMBOL):
            res = self._dailyprice_with_retry(exchange_code, symbol, bymd)
            chunk = res.get("output2") or []
            if not chunk:
                break

            oldest: Optional[date] = None
            new_in_chunk = 0
            for item in chunk:
                trade_date = _parse_xymd(item.get("xymd"))
                if trade_date is None:
                    continue
                oldest = trade_date if oldest is None else min(oldest, trade_date)
                if trade_date in seen_dates:
                    continue
                seen_dates.add(trade_date)
                if trade_date <= floor:
                    continue
                if trade_date > ceiling:
                    # 아직 장이 안 끝난 날 — 지금 저장하면 미완성 봉이 박힌다
                    continue
                close = _to_float(item.get("clos"))
                if close is None:
                    continue          # 종가 없는 행은 의미가 없다
                rows.append({
                    "exchange_code": exchange_code,
                    "symbol":        symbol,
                    "trade_date":    trade_date,
                    "open_price":    _to_float(item.get("open")),
                    "high_price":    _to_float(item.get("high")),
                    "low_price":     _to_float(item.get("low")),
                    "close_price":   close,
                    "volume":        _to_int(item.get("tvol")),
                    "amount":        _to_float(item.get("tamt")),
                    "change_rate":   _to_float(item.get("rate")),
                    "currency":      "USD",
                })
                new_in_chunk += 1

            if oldest is None:
                break
            # floor 까지 닿았으면 그만. 덜 찬 응답도 이력의 끝이라는 뜻이다.
            if oldest <= floor or len(chunk) < ROWS_PER_CALL:
                break
            # **진전이 없으면 그만둔다.** KIS 는 더 과거가 없는 종목에 대해 bymd 를
            # 무시하고 같은 100행을 계속 돌려준다. 그러면 oldest 가 안 줄고 bymd 는
            # 하루씩만 물러나, 한 종목이 MAX_CALLS_PER_SYMBOL(40) 왕복을 전부
            # 헛되이 쓴다. 6,600종목이면 시간 단위의 유량 낭비다.
            if new_in_chunk == 0 or (prev_oldest is not None and oldest >= prev_oldest):
                break
            prev_oldest = oldest
            # 다음 페이지: 이번에 받은 가장 오래된 날의 **하루 전** 기준으로
            bymd = (oldest - timedelta(days=1)).strftime("%Y%m%d")

        return rows

    def save(self, rows: list[dict]) -> int:
        if not rows:
            return 0
        self._ensure_tables()
        CHUNK = 500
        with self.engine.begin() as conn:
            for i in range(0, len(rows), CHUNK):
                conn.execute(text(UPSERT_US_DAILY_PRICE), rows[i:i + CHUNK])
        return len(rows)

    def _row_count(self) -> Optional[int]:
        """표의 행 수. **못 세면 0 이 아니라 None 이다.**

        예전엔 예외를 삼키고 0 을 돌려줬는데, 그러면 증가분이 양쪽으로 거짓말한다 —
        시작 측정이 실패하면 `added` 가 표 전체 크기가 되어 "추가 0행" 경보가 영영
        안 울리고, 끝 측정이 실패하면 멀쩡한 실행이 "추가 0행" 으로 보고된다.
        이 배치가 막겠다고 한 바로 그 종류의 조용한 성공이다.
        """
        try:
            with self.engine.connect() as conn:
                return conn.execute(
                    text(f"SELECT COUNT(*) FROM `{US_DAILY_PRICE_TABLE}`")
                ).scalar() or 0
        except Exception as e:
            self.logger.warning(f"행 수 측정 실패 (증가분 보고를 건너뛴다): {e}")
            return None

    # ── 실행 ────────────────────────────────────────────────────

    def run(self, exchanges: Optional[list[str]] = None,
            symbols: Optional[list[str]] = None,
            limit: Optional[int] = None,
            dry_run: bool = False,
            max_back_days: Optional[int] = None) -> dict:
        if max_back_days is not None:
            self.max_back_days = max_back_days

        exchange_list = exchanges or [None]        # None = 전 거래소
        unknown = [e for e in (exchanges or []) if e not in US_EXCHANGES]
        if unknown:
            raise ValueError(f"모르는 거래소코드: {unknown} (가능: {list(US_EXCHANGES)})")

        # limit 은 **합친 뒤 한 번만** 건다. 거래소마다 걸면 첫 거래소가 자리를
        # 다 채우고 나머지는 조용히 한 종목도 안 걷힌다
        # (`--exchanges NAS NYS --limit 50` 이면 NYS 가 통째로 빠진다).
        targets: list[dict] = []
        for excd in exchange_list:
            targets.extend(self.get_targets(exchange=excd, symbols=symbols))
        if limit:
            targets = targets[:limit]

        dr = " [DRY-RUN]" if dry_run else ""
        today = date.today()
        self.logger.info(
            f"===== 미국주식 일봉 수집 시작{dr} — 대상 {len(targets):,}종목 "
            f"(env={self.env}, 유량 {self.rate_per_second}/s, 신규 상한 "
            f"{self.max_back_days or '무제한'}일) ====="
        )
        if not targets:
            # 조용히 OK 로 끝내지 않는다. 대상이 0이면 수집이 **아예 안 일어난** 것이고,
            # 그 사실이 성공으로 보고되면 마스터가 비어 있다는 걸 영영 모른다.
            raise RuntimeError(
                "수집 대상 종목이 0건이다 — tb_us_stock_info 가 비었거나 필터가 다 걸렀다. "
                "us_master 단계를 먼저 돌릴 것"
            )

        if dry_run:
            for t in targets[:20]:
                self.logger.info(f"    {t['exchange_code']} {t['symbol']:<8} {t['english_name']}")
            self.logger.info(f"… 총 {len(targets):,}종목 (실제 수집 안 함)")
            return {"targets": len(targets), "saved": 0, "success": 0, "failed": 0,
                    "dry_run": True}

        last_dates = self.get_last_dates()
        before_rows = self._row_count()
        # 종목마다 다시 계산하지 않는다. 배치가 자정을 넘겨도 **한 배치 안에서는
        # 같은 기준**이어야 종목 간 마지막 거래일이 엇갈리지 않는다.
        last_session = last_completed_us_session()
        self.logger.info(f"  마감이 끝난 최근 미국 거래일: {last_session} "
                         f"(이보다 최신 날짜의 부분 캔들은 저장하지 않는다)")

        saved_total = success = failed = skipped = 0
        new_symbols = 0
        started = datetime.now()

        for i, t in enumerate(targets, 1):
            key = (t["exchange_code"], t["symbol"])
            since = last_dates.get(key)
            if since is None:
                new_symbols += 1
            try:
                rows = self.fetch_symbol(t["exchange_code"], t["symbol"], since, today,
                                         last_session=last_session)
                if rows:
                    saved_total += self.save(rows)
                else:
                    skipped += 1
                success += 1
            except Exception as e:
                failed += 1
                # 상장폐지·거래정지 종목은 흔하다. 종목 하나로 배치를 멈추지 않는다.
                self.logger.warning(f"[{t['exchange_code']}/{t['symbol']}] 실패: {e}")

            if i % 200 == 0:
                elapsed = datetime.now() - started
                self.logger.info(
                    f"  진행 {i:,}/{len(targets):,} — 저장 {saved_total:,}행 · "
                    f"성공 {success:,} · 실패 {failed:,} · 경과 {str(elapsed).split('.')[0]}"
                )

        elapsed = datetime.now() - started
        after_rows = self._row_count()
        # 한쪽이라도 못 쟀으면 증가분을 **모른다.** 0 으로 치면 거짓 경보가 되고,
        # 표 크기로 치면 경보가 영영 안 울린다. 모르면 모른다고 한다.
        added = (after_rows - before_rows
                 if (before_rows is not None and after_rows is not None) else None)

        summary = {
            "targets": len(targets), "saved": saved_total, "added_rows": added,
            "success": success, "failed": failed, "no_new_data": skipped,
            "new_symbols": new_symbols, "elapsed_sec": elapsed.total_seconds(),
        }

        # 한 종목도 성공하지 못했다 = 토큰·유량·네트워크 문제다. 종목 문제가 아니다.
        # 요약만 돌려주면 오케스트레이터가 OK 를 찍으므로 여기서 소리 내어 실패한다.
        if success == 0 and failed > 0:
            raise RuntimeError(
                f"전 종목 실패 ({failed:,}/{len(targets):,}) — 토큰·유량·네트워크를 볼 것"
            )

        # 함정 1: OK 인데 한 행도 안 늘었으면 분명히 말한다
        if added is None:
            self._notify(
                f"[미국주식 일봉] {len(targets):,}종목 처리 (UPSERT {saved_total:,}) · "
                f"실패 {failed:,} · {str(elapsed).split('.')[0]} — "
                f"**행 수를 못 재서 증가분은 확인 못 했다**", "warning")
        elif added <= 0 and success > 0:
            self._notify(
                f"[미국주식 일봉] *추가 0행* — {len(targets):,}종목을 돌았는데 데이터가 늘지 않았다. "
                f"장 마감 전이거나 API 가 빈 응답을 주고 있을 수 있다 "
                f"(성공 {success:,} · 실패 {failed:,})",
                "warning",
            )
        else:
            self._notify(
                f"[미국주식 일봉] +{added:,}행 (UPSERT {saved_total:,}) · "
                f"{len(targets):,}종목 · 신규 {new_symbols:,} · 실패 {failed:,} · "
                f"{str(elapsed).split('.')[0]}"
            )
        return summary


def _parse_args():
    p = argparse.ArgumentParser(description="미국주식 일봉 수집")
    p.add_argument("--exchanges", nargs="+", metavar="EXCD", choices=list(US_EXCHANGES),
                   help=f"수집할 거래소 (기본: 전체 {list(US_EXCHANGES)})")
    p.add_argument("--symbols", nargs="+", metavar="SYM",
                   help="특정 심볼만 (예: AAPL MSFT)")
    p.add_argument("--limit", type=int, metavar="N", help="처리할 최대 종목 수")
    p.add_argument("--max-back-days", type=int, metavar="N", dest="max_back_days",
                   default=DEFAULT_MAX_BACK_DAYS,
                   help=f"신규 종목을 과거로 몇 일까지 긁을지 (기본: {DEFAULT_MAX_BACK_DAYS}, "
                        f"0=무제한)")
    p.add_argument("--rate", type=float, default=12.0, metavar="N",
                   help="초당 API 호출 수 (기본: 12 — 실전 한도 20에 여유를 남긴다)")
    p.add_argument("--dry-run", action="store_true", dest="dry_run",
                   help="대상 목록만 출력, 수집 안 함")
    g = p.add_argument_group("구멍 메우기")
    g.add_argument("--fill-gaps", action="store_true", dest="fill_gaps",
                   help="빈 종목을 **처음부터** 다시 긁는다. 증분은 마지막 수집일 "
                        "다음부터만 채우므로 앞이 비면 영원히 안 메워진다")
    g.add_argument("--min-rows", type=int, default=0, metavar="N", dest="min_rows",
                   help="[--fill-gaps] 행 수가 N 미만인 종목도 대상에 넣는다. "
                        "기본 0=안 봄 -- 최근 상장 종목은 API 에 과거가 아예 없어서 "
                        "몇 번을 돌려도 짧다")
    g.add_argument("--stale-days", type=int, default=7, metavar="N", dest="stale_days",
                   help="[--fill-gaps] 최근 수집이 N일보다 오래된 종목도 대상 (기본: 7)")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    batch = UsDailyBatch(rate_per_second=args.rate)
    if args.max_back_days is not None:
        batch.max_back_days = args.max_back_days or None
    if args.fill_gaps:
        batch.fill_gaps(min_rows=args.min_rows, stale_days=args.stale_days,
                        limit=args.limit, dry_run=args.dry_run)
    else:
        batch.run(
            exchanges=args.exchanges,
            symbols=args.symbols,
            limit=args.limit,
            dry_run=args.dry_run,
            max_back_days=args.max_back_days or None,
        )
