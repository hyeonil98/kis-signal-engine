"""Static checks on the KIS feature-table SQL (db_utils/db_info.py)."""

from __future__ import annotations

import re
from datetime import date, datetime

import pytest
from sqlalchemy import text

from batch_scripts.kis_features import (
    CREDIT_KEY,
    OPINION_KEY,
    PARSERS,
    PRICE_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
)
from db_utils import db_info
from tests.kis_collect.conftest import load_probe

UPSERT_FOR = {
    CREDIT_KEY: "UPSERT_KIS_CREDIT_DAILY",
    SHORT_SALE_KEY: "UPSERT_KIS_SHORT_SALE_DAILY",
    PROGRAM_KEY: "UPSERT_KIS_PROGRAM_TRADE_DAILY",
    OPINION_KEY: "UPSERT_KIS_INVEST_OPINION",
    PRICE_KEY: "UPSERT_KIS_VALUATION_DAILY",
}
FEATURE_UPSERTS = [*UPSERT_FOR.values(), "UPSERT_KIS_BACKFILL_PROGRESS"]
FEATURE_CREATES = [
    "CREATE_KIS_CREDIT_DAILY",
    "CREATE_KIS_SHORT_SALE_DAILY",
    "CREATE_KIS_PROGRAM_TRADE_DAILY",
    "CREATE_KIS_INVEST_OPINION",
    "CREATE_KIS_VALUATION_DAILY",
    "CREATE_KIS_BACKFILL_PROGRESS",
]
# Base dates matching each probe fixture's request window.
FIXTURE_BASE = {
    CREDIT_KEY: date(2024, 5, 8),
    SHORT_SALE_KEY: date(2024, 3, 28),
    PROGRAM_KEY: date(2026, 12, 10),
    OPINION_KEY: date(2025, 6, 17),
    PRICE_KEY: date(2026, 12, 10),
}


def _binds(name: str) -> set[str]:
    return set(text(getattr(db_info, name)).compile().params)


def _update_clause(name: str) -> str:
    return getattr(db_info, name).upper().split("ON DUPLICATE KEY UPDATE", 1)[1]


@pytest.mark.parametrize("api_key", list(UPSERT_FOR))
def test_upsert_binds_exactly_the_parsed_row_keys(api_key: str) -> None:
    rows = PARSERS[api_key](
        "005930", load_probe(api_key), FIXTURE_BASE[api_key], datetime(2026, 12, 10, 21)
    ).rows
    assert rows, api_key
    assert _binds(UPSERT_FOR[api_key]) == set(rows[0])


@pytest.mark.parametrize("name", FEATURE_UPSERTS)
def test_feature_upserts_use_values_function_not_bind_params(name: str) -> None:
    update = _update_clause(name)
    assert "VALUES(" in update.replace(" ", "")
    assert not re.search(r"=\s*:", update)


@pytest.mark.parametrize("name", list(UPSERT_FOR.values()))
def test_feature_upserts_guard_on_fetched_at_and_update_it_last(name: str) -> None:
    # MySQL applies assignments left to right: fetched_at must change only after
    # every guarded column has compared against the old value.
    clause = _update_clause(name).strip()
    assignments = [a.strip() for a in re.split(r",\s*\n", clause) if a.strip()]
    assert assignments[-1].startswith("FETCHED_AT")
    assert "GREATEST(" in assignments[-1]
    assert (
        assignments[-2] == "FIRST_SEEN_AT = LEAST(FIRST_SEEN_AT, VALUES(FIRST_SEEN_AT))"
    )
    for a in assignments[:-2]:
        assert "IF(VALUES(FETCHED_AT) >= FETCHED_AT" in a, a


@pytest.mark.parametrize("name", list(UPSERT_FOR.values()))
def test_first_seen_at_inserted_from_fetch_time(name: str) -> None:
    insert = getattr(db_info, name).split("ON DUPLICATE KEY UPDATE")[0]
    assert "first_seen_at" in insert and insert.rstrip().endswith(":fetched_at)")


@pytest.mark.parametrize("name", FEATURE_CREATES)
def test_feature_creates_idempotent_without_binds(name: str) -> None:
    assert "CREATE TABLE IF NOT EXISTS" in getattr(db_info, name).upper()
    assert _binds(name) == set()


def test_feature_view_is_replaceable_without_binds() -> None:
    sql = db_info.CREATE_V_KIS_STOCK_DAILY_FEATURES
    assert "CREATE OR REPLACE VIEW" in sql.upper()
    assert _binds("CREATE_V_KIS_STOCK_DAILY_FEATURES") == set()


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("SELECT_KIS_SNAPSHOT_CODES", {"api_key", "start", "end"}),
        ("SELECT_KIS_SNAPSHOT_FOR_ETL_CODES", {"api_key", "start", "end", "codes"}),
        ("SELECT_KIS_BACKFILL_PROGRESS", {"api_keys", "codes"}),
        ("SELECT_KIS_STOCKS_TRADED_BETWEEN", {"start", "end"}),
        (
            "UPSERT_KIS_BACKFILL_PROGRESS",
            {
                "api_key",
                "short_code",
                "target_start",
                "cursor_date",
                "done",
                "calls",
                "rows_loaded",
                "updated_at",
            },
        ),
    ],
)
def test_feature_statement_binds(name: str, expected: set[str]) -> None:
    assert _binds(name) == expected
