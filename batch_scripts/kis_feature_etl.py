"""tb_kis_snapshot → typed feature tables (no KIS calls, so no kis_lock).

Runs right after the per-stock snapshot steps. Each daily series response covers
27–167 days, so overlapping snapshots re-deliver the same dates; the newest fetch wins
both inside a run (latest_wins) and across runs (fetched_at guard in the upserts).
That also makes the job safe to replay over any date range in any order.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import bindparam, text

from batch_scripts.kis_features import (
    CREDIT_KEY,
    INVESTOR_KEY,
    KEY_COLUMNS,
    OPINION_KEY,
    PRICE_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
    Row,
    parse,
)
from common_utils.kis_parse import ParseError
from db_utils import db_info

logger = logging.getLogger(__name__)

ETL_LOOKBACK_DAYS = 7
ETL_CHUNK = 500
# Above this share of unparsable snapshots the step reports FAIL (field drift).
ETL_MAX_PARSE_ERROR_RATIO = 0.05
# Stocks parsed per round trip: bounds memory to ~100 stocks of payloads at a time.
ETL_CODE_BATCH = 100
# "--kis-etl-days 0" replays every snapshot; any date before collection began works.
ALL_SNAPSHOTS_START = date(2000, 1, 1)

UPSERTS: dict[str, str] = {
    CREDIT_KEY: db_info.UPSERT_KIS_CREDIT_DAILY,
    SHORT_SALE_KEY: db_info.UPSERT_KIS_SHORT_SALE_DAILY,
    PROGRAM_KEY: db_info.UPSERT_KIS_PROGRAM_TRADE_DAILY,
    OPINION_KEY: db_info.UPSERT_KIS_INVEST_OPINION,
    PRICE_KEY: db_info.UPSERT_KIS_VALUATION_DAILY,
    # Backfill only: kis_flow writes this table directly, so no snapshots exist.
    INVESTOR_KEY: db_info.UPSERT_KIS_INVESTOR_DAILY,
}
FEATURE_KEYS: tuple[str, ...] = tuple(k for k in UPSERTS if k != INVESTOR_KEY)

Record = tuple[str, date, Any, datetime]  # scope_code, base_date, payload, fetched_at


class _Executor(Protocol):
    def execute(self, statement: Any, parameters: Any, /) -> Any: ...

    def commit(self) -> None: ...


@dataclass
class ParseCounts:
    read: int = 0
    parse_errors: int = 0
    skipped_future: int = 0
    skipped_placeholder: int = 0
    skipped_duplicate: int = 0


@dataclass
class EtlReport:
    written: dict[str, int] = field(default_factory=dict)
    counts: dict[str, ParseCounts] = field(default_factory=dict)

    @property
    def total_written(self) -> int:
        return sum(self.written.values())

    @property
    def read(self) -> int:
        return sum(c.read for c in self.counts.values())

    @property
    def parse_errors(self) -> int:
        return sum(c.parse_errors for c in self.counts.values())

    @property
    def failed(self) -> bool:
        return (
            self.read > 0 and self.parse_errors / self.read > ETL_MAX_PARSE_ERROR_RATIO
        )

    def summary(self) -> str:
        parts = " · ".join(f"{k.split('.')[-1]} {n:,}" for k, n in self.written.items())
        return (
            f"스냅샷 {self.read:,}건 → {self.total_written:,}행 ({parts}), "
            f"파싱 실패 {self.parse_errors}"
        )


def etl_window(today: date, lookback_days: int) -> tuple[date, date]:
    """lookback_days=0 replays every snapshot."""
    if lookback_days <= 0:
        return ALL_SNAPSHOTS_START, today
    return today - timedelta(days=lookback_days), today


def _decode(payload: Any) -> dict[str, Any]:
    return json.loads(payload) if isinstance(payload, str | bytes) else payload


def parse_records(
    api_key: str, records: Iterable[Record]
) -> tuple[list[Row], ParseCounts]:
    counts = ParseCounts()
    best: dict[tuple[Any, ...], Row] = {}
    for code, base, payload, fetched_at in records:
        counts.read += 1
        try:
            parsed = parse(api_key, code, _decode(payload), base, fetched_at)
        except (ParseError, json.JSONDecodeError) as exc:
            # One malformed snapshot must not block the rest; many fail the step.
            counts.parse_errors += 1
            logger.warning(
                "feature parse failed %s %s %s: %s", api_key, code, base, exc
            )
            continue
        counts.skipped_future += parsed.skipped_future
        counts.skipped_placeholder += parsed.skipped_placeholder
        counts.skipped_duplicate += parsed.skipped_duplicate
        # Dedupe while reading so overlapping windows never pile up in memory.
        for row in parsed.rows:
            key = tuple(row[c] for c in KEY_COLUMNS[api_key])
            if key not in best or row["fetched_at"] > best[key]["fetched_at"]:
                best[key] = row
    return list(best.values()), counts


def snapshot_codes(conn: _Executor, api_key: str, start: date, end: date) -> list[str]:
    params = {"api_key": api_key, "start": start, "end": end}
    return sorted(
        r[0] for r in conn.execute(text(db_info.SELECT_KIS_SNAPSHOT_CODES), params)
    )


def snapshot_records(
    conn: _Executor, api_key: str, start: date, end: date, codes: Sequence[str]
) -> list[Record]:
    sql = text(db_info.SELECT_KIS_SNAPSHOT_FOR_ETL_CODES).bindparams(
        bindparam("codes", expanding=True)
    )
    params = {"api_key": api_key, "start": start, "end": end, "codes": list(codes)}
    return [(r[0], r[1], r[2], r[3]) for r in conn.execute(sql, params)]


def write_rows(
    conn: _Executor, sql: str, rows: Sequence[Row], chunk: int = ETL_CHUNK
) -> int:
    """executemany in committed chunks: no huge transaction on a long replay."""
    written = 0
    for i in range(0, len(rows), chunk):
        batch = list(rows[i : i + chunk])
        conn.execute(text(sql), batch)
        conn.commit()
        written += len(batch)
    return written


def _etl_one_api(
    conn: _Executor, api_key: str, start: date, end: date, codes: Sequence[str] | None
) -> tuple[int, ParseCounts]:
    todo = (
        list(codes) if codes is not None else snapshot_codes(conn, api_key, start, end)
    )
    written, total = 0, ParseCounts()
    for i in range(0, len(todo), ETL_CODE_BATCH):
        records = snapshot_records(
            conn, api_key, start, end, todo[i : i + ETL_CODE_BATCH]
        )
        rows, counts = parse_records(api_key, records)
        for name in vars(total):
            setattr(total, name, getattr(total, name) + getattr(counts, name))
        written += write_rows(conn, UPSERTS[api_key], rows)
    return written, total


def run_feature_etl(
    conn: _Executor,
    start: date,
    end: date,
    codes: Sequence[str] | None = None,
    api_keys: Sequence[str] = FEATURE_KEYS,
) -> EtlReport:
    report = EtlReport()
    for api_key in api_keys:
        report.written[api_key], report.counts[api_key] = _etl_one_api(
            conn, api_key, start, end, codes
        )
    return report


def ensure_feature_tables(conn: _Executor) -> None:
    for sql in db_info.KIS_FEATURE_CREATES:
        conn.execute(text(sql), {})
    conn.commit()
