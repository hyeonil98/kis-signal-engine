"""Investor (foreign/institution flow) history joins the feature backfill."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import text

from batch_scripts.kis_feature_backfill import (
    BACKFILL_KEYS,
    backfill_overrides,
    next_cursor,
)
from batch_scripts.kis_feature_etl import FEATURE_KEYS, UPSERTS
from batch_scripts.kis_features import INVESTOR_KEY, KEY_COLUMNS, PARSERS, parse
from batch_scripts.kis_registry import INVESTOR_COLUMNS
from db_utils import db_info
from tests.kis_collect.conftest import load_probe

FIXTURE_BASE = date(2025, 8, 12)
EVENING = datetime(2026, 12, 11, 22, 30)


def _rows() -> list[dict]:
    return parse(
        INVESTOR_KEY, "005930", load_probe(INVESTOR_KEY), FIXTURE_BASE, EVENING
    ).rows


def test_investor_rows_carry_every_flow_column() -> None:
    rows = _rows()
    assert len(rows) == 3
    assert rows[0]["trade_date"] == date(2025, 8, 12)
    assert set(INVESTOR_COLUMNS) <= set(rows[0])
    assert all(isinstance(rows[0][c], int) for c in INVESTOR_COLUMNS)


def test_investor_upsert_binds_exactly_the_parsed_row_keys() -> None:
    binds = set(text(UPSERTS[INVESTOR_KEY]).compile().params)
    assert binds == set(_rows()[0])
    assert UPSERTS[INVESTOR_KEY] == db_info.UPSERT_KIS_INVESTOR_DAILY


def test_same_day_before_close_is_not_final() -> None:
    body = load_probe(INVESTOR_KEY)
    parsed = PARSERS[INVESTOR_KEY](
        "005930", body, FIXTURE_BASE, datetime(2025, 8, 12, 15, 0)
    )
    assert date(2025, 8, 12) not in {r["trade_date"] for r in parsed.rows}
    assert parsed.skipped_future == 1


def test_investor_is_backfilled_first_but_not_replayed_from_snapshots() -> None:
    assert BACKFILL_KEYS[0] == INVESTOR_KEY  # the flow features matter most
    # kis_flow writes tb_kis_investor_daily directly; there are no snapshots to replay.
    assert INVESTOR_KEY not in FEATURE_KEYS
    assert KEY_COLUMNS[INVESTOR_KEY] == ("short_code", "trade_date")


def test_investor_pages_back_from_the_oldest_row() -> None:
    cursor = date(2025, 8, 12)
    params = backfill_overrides(
        INVESTOR_KEY, "005930", cursor, cursor - timedelta(days=730)
    )
    assert params == {"fid_input_iscd": "005930", "fid_input_date_1": "20250812"}
    nxt = next_cursor(INVESTOR_KEY, load_probe(INVESTOR_KEY), cursor, date(2024, 1, 1))
    assert nxt == date(2025, 8, 7)  # oldest fixture row 2025-08-08, minus one day
