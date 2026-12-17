"""Snapshot → feature-table ETL (batch_scripts/kis_feature_etl.py)."""

from __future__ import annotations

import copy
import json
from datetime import date, datetime
from typing import Any

from batch_scripts.kis_feature_etl import (
    ALL_SNAPSHOTS_START,
    ETL_CHUNK,
    ETL_CODE_BATCH,
    etl_window,
    parse_records,
    run_feature_etl,
)
from batch_scripts.kis_features import OPINION_KEY, PROGRAM_KEY
from db_utils import db_info
from tests.kis_collect.conftest import load_probe


class _Result:
    def __init__(
        self, rows: list[tuple[Any, ...]] | None = None, rowcount: int = 0
    ) -> None:
        self._rows = rows or []
        self.rowcount = rowcount

    def __iter__(self) -> Any:
        return iter(self._rows)


class FakeConn:
    """SELECTs answer with queued snapshot records; writes report len(params)."""

    def __init__(self, records: dict[str, list[tuple[Any, ...]]]) -> None:
        self.records = records
        self.selects: list[dict[str, Any]] = []
        self.writes: list[tuple[str, Any]] = []
        self.commits = 0

    def execute(self, stmt: Any, params: Any, /) -> _Result:
        sql = str(stmt)
        records = self.records.get(
            params.get("api_key", "") if isinstance(params, dict) else "", []
        )
        if "DISTINCT" in sql:
            return _Result([(code,) for code in {r[0] for r in records}])
        if sql.lstrip().upper().startswith("SELECT"):
            self.selects.append(params)
            return _Result([r for r in records if r[0] in params["codes"]])
        self.writes.append((sql, params))
        return _Result(rowcount=len(params))

    def commit(self) -> None:
        self.commits += 1


def _record(
    code: str, base: date, fetched_at: datetime, body: dict[str, Any]
) -> tuple[Any, ...]:
    payload = {k: v for k, v in body.items() if k.startswith("output")}
    return (code, base, json.dumps(payload), fetched_at)


def test_etl_window_lookback_and_all() -> None:
    today = date(2026, 12, 11)
    assert etl_window(today, 7) == (date(2026, 12, 4), today)
    assert etl_window(today, 0) == (ALL_SNAPSHOTS_START, today)


def test_overlapping_snapshots_union_and_newer_fetch_wins() -> None:
    body = load_probe(PROGRAM_KEY)
    newer = copy.deepcopy(body)
    newer["output"][1][
        "whol_smtn_ntby_qty"
    ] = "999"  # revised value in a later snapshot
    records = [
        _record("005930", date(2026, 12, 10), datetime(2026, 12, 10, 21), body),
        _record("005930", date(2026, 12, 10), datetime(2026, 12, 11, 21), newer),
    ]
    rows, counts = parse_records(PROGRAM_KEY, records)
    assert len(rows) == 3  # same three dates, no duplicates
    revised = {r["trade_date"]: r for r in rows}[date(2026, 12, 9)]
    assert revised["whol_smtn_ntby_qty"] == 999
    assert counts.read == 2 and counts.parse_errors == 0


def test_parse_error_counted_and_run_continues() -> None:
    bad = copy.deepcopy(load_probe(PROGRAM_KEY))
    del bad["output"][0]["whol_smtn_ntby_qty"]
    records = [
        _record("000001", date(2026, 12, 10), datetime(2026, 12, 10, 21), bad),
        _record(
            "005930",
            date(2026, 12, 10),
            datetime(2026, 12, 10, 21),
            load_probe(PROGRAM_KEY),
        ),
    ]
    rows, counts = parse_records(PROGRAM_KEY, records)
    assert counts.parse_errors == 1
    assert {r["short_code"] for r in rows} == {"005930"}


def test_parse_records_accepts_already_decoded_payload() -> None:
    code, base, payload, fetched = _record(
        "005930",
        date(2026, 12, 10),
        datetime(2026, 12, 10, 21),
        load_probe(PROGRAM_KEY),
    )
    rows, _ = parse_records(PROGRAM_KEY, [(code, base, json.loads(payload), fetched)])
    assert len(rows) == 3


def test_run_feature_etl_uses_upsert_constants_and_bind_params() -> None:
    conn = FakeConn(
        {
            PROGRAM_KEY: [
                _record(
                    "005930",
                    date(2026, 12, 10),
                    datetime(2026, 12, 10, 21),
                    load_probe(PROGRAM_KEY),
                )
            ],
            OPINION_KEY: [
                _record(
                    "005930",
                    date(2025, 6, 17),
                    datetime(2025, 6, 17, 21),
                    load_probe(OPINION_KEY),
                )
            ],
        }
    )
    report = run_feature_etl(conn, date(2025, 1, 1), date(2026, 12, 10))
    written_sql = {" ".join(sql.split()) for sql, _ in conn.writes}
    assert " ".join(db_info.UPSERT_KIS_PROGRAM_TRADE_DAILY.split()) in written_sql
    assert " ".join(db_info.UPSERT_KIS_INVEST_OPINION.split()) in written_sql
    assert report.written[PROGRAM_KEY] == 3 and report.written[OPINION_KEY] == 3
    assert {p["api_key"] for p in conn.selects} == {
        PROGRAM_KEY,
        OPINION_KEY,
    }  # others: no codes
    assert all(
        p["start"] == date(2025, 1, 1) and p["end"] == date(2026, 12, 10)
        for p in conn.selects
    )


def test_run_feature_etl_passes_code_filter() -> None:
    conn = FakeConn({})
    run_feature_etl(conn, date(2026, 12, 4), date(2026, 12, 10), codes=["005930"])
    assert all(p["codes"] == ["005930"] for p in conn.selects)


def test_write_rows_commits_per_chunk() -> None:
    from batch_scripts.kis_feature_etl import write_rows

    conn = FakeConn({})
    rows = [{"i": i} for i in range(ETL_CHUNK + 7)]
    assert write_rows(conn, db_info.UPSERT_KIS_PROGRAM_TRADE_DAILY, rows) == len(rows)
    assert [len(p) for _, p in conn.writes] == [ETL_CHUNK, 7]
    assert conn.commits == 2


def test_run_feature_etl_reads_in_stock_batches() -> None:
    body = load_probe(PROGRAM_KEY)
    n = ETL_CODE_BATCH + 5
    records = [
        _record(f"{i:06d}", date(2026, 12, 10), datetime(2026, 12, 10, 21), body)
        for i in range(n)
    ]
    conn = FakeConn({PROGRAM_KEY: records})
    report = run_feature_etl(
        conn, date(2026, 12, 4), date(2026, 12, 10), api_keys=(PROGRAM_KEY,)
    )
    assert [len(p["codes"]) for p in conn.selects] == [ETL_CODE_BATCH, 5]
    assert report.written[PROGRAM_KEY] == n * 3
    assert report.counts[PROGRAM_KEY].read == n
