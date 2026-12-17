"""Static safety checks on KIS SQL constants and run_batch wiring."""

from __future__ import annotations

import re

import pytest

from db_utils import db_info

KIS_UPSERTS = ["UPSERT_KIS_INVESTOR_DAILY", "UPSERT_KIS_SNAPSHOT"]
KIS_CREATES = ["CREATE_KIS_INVESTOR_DAILY", "CREATE_KIS_SNAPSHOT"]


@pytest.mark.parametrize("name", KIS_UPSERTS)
def test_upsert_uses_values_function_not_bind_params(name: str) -> None:
    # Multi-row INSERT breaks with "= :param" in the UPDATE clause (db_info.py:365 incident).
    sql = getattr(db_info, name)
    update = sql.upper().split("ON DUPLICATE KEY UPDATE", 1)[1]
    assert "VALUES(" in update.replace(" ", "")
    assert not re.search(r"=\s*:", update)


@pytest.mark.parametrize("name", KIS_CREATES)
def test_create_is_idempotent(name: str) -> None:
    assert "CREATE TABLE IF NOT EXISTS" in getattr(db_info, name).upper()


def test_investor_upsert_covers_every_column() -> None:
    from batch_scripts.kis_registry import INVESTOR_COLUMNS

    sql = db_info.UPSERT_KIS_INVESTOR_DAILY
    for col in ("short_code", "trade_date", "fetched_at", *INVESTOR_COLUMNS):
        assert f":{col}" in sql, col
        assert col in db_info.CREATE_KIS_INVESTOR_DAILY, col


def test_registry_only_uses_get_quotation_apis() -> None:
    from batch_scripts.kis_registry import MARKET_JOBS, STOCK_API_KEY
    from kis_api._catalog import SPECS

    keys = {STOCK_API_KEY} | {m.api_key for m in MARKET_JOBS}
    for key in keys:
        spec = SPECS[f"domestic_stock.{key}"]
        assert spec["http"] == "GET" and not spec["ws"] and "/trading/" not in spec["path"]


def test_run_batch_registers_kis_steps() -> None:
    from batch_scripts import run_batch

    for step in ("kis_flow", "kis_market", "kis_features", "kis_feature_backfill"):
        assert step in run_batch.ALL_STEPS
        assert step in run_batch.STEP_DESCRIPTIONS
        assert step in run_batch.BatchRunner._STEP_TABLES


@pytest.mark.parametrize("name", KIS_CREATES)
def test_create_has_no_bind_params(name: str) -> None:
    # text() treats ":name" anywhere — even inside SQL comments — as a bind parameter.
    from sqlalchemy import text

    assert text(getattr(db_info, name)).compile().params == {}


@pytest.mark.parametrize(
    "name,expected",
    [
        (
            "UPSERT_KIS_SNAPSHOT",
            {
                "api_key",
                "scope_code",
                "base_date",
                "variant",
                "payload",
                "payload_hash",
                "fetched_at",
            },
        ),
        ("SELECT_KIS_UNIVERSE", {"base_date"}),
        ("SELECT_KIS_COLLECTED_CODES", {"base_date"}),
        ("SELECT_KIS_BASE_DATE", set()),
    ],
)
def test_statement_bind_params_are_exactly_expected(name: str, expected: set[str]) -> None:
    from sqlalchemy import text

    assert set(text(getattr(db_info, name)).compile().params) == expected


def test_universe_queries_bind_exactly_their_parameters() -> None:
    import re

    from db_utils import db_info

    expected = {
        "SELECT_KIS_TOP_STOCKS": {"base_date", "n"},
        "SELECT_KIS_TOP_ETFS": {"base_date", "n"},
        "SELECT_KIS_TOP_ELWS": {"base_date", "n"},
        "SELECT_KIS_TOP_US": {"exchanges", "n"},
    }
    for name, params in expected.items():
        sql = getattr(db_info, name)
        assert set(re.findall(r"(?<!:):([a-z_]+)", sql)) == params, name
        assert "LIMIT :n" in sql and "ORDER BY" in sql, name
