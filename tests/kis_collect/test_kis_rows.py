"""Row extraction from real KIS responses."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pytest

from batch_scripts.kis_registry import INVESTOR_COLUMNS
from batch_scripts.kis_rows import investor_rows, snapshot_rows
from common_utils.kis_parse import ParseError

BASE = date(2026, 12, 10)
FETCHED = datetime(2026, 12, 10, 21, 0, 0)


def test_investor_rows_keeps_most_recent_trailing_days(investor_body: dict[str, Any]) -> None:
    rows = investor_rows("005930", investor_body, BASE, FETCHED, trailing_days=5)
    assert [r["trade_date"] for r in rows][:1] == [BASE]
    assert len(rows) == 5
    assert all(r["trade_date"] <= BASE for r in rows)


def test_investor_rows_maps_typed_columns(investor_body: dict[str, Any]) -> None:
    row = investor_rows("005930", investor_body, BASE, FETCHED, trailing_days=1)[0]
    assert row["short_code"] == "005930"
    assert row["fetched_at"] == FETCHED
    assert row["frgn_ntby_qty"] == 256881
    assert row["frgn_nreg_ntby_qty"] == -9376
    assert set(INVESTOR_COLUMNS) <= set(row)
    assert "stck_clpr" not in row  # prices live in daily_stock_prices already


def test_investor_rows_ignores_rows_after_base_date(investor_body: dict[str, Any]) -> None:
    rows = investor_rows("005930", investor_body, date(2026, 12, 9), FETCHED, trailing_days=3)
    assert rows[0]["trade_date"] == date(2026, 12, 9)


def test_investor_rows_missing_required_field_raises(investor_body: dict[str, Any]) -> None:
    del investor_body["output2"][0]["frgn_ntby_qty"]
    with pytest.raises(ParseError):
        investor_rows("005930", investor_body, BASE, FETCHED, trailing_days=1)


def test_investor_rows_empty_output_returns_empty() -> None:
    assert investor_rows("005930", {"output2": []}, BASE, FETCHED, trailing_days=5) == []


def test_snapshot_rows_one_row_per_date(market_investor_body: dict[str, Any]) -> None:
    rows = snapshot_rows(
        "inquire_investor_daily_by_market", "KSP", market_investor_body, BASE, FETCHED, 5
    )
    assert len(rows) == 5
    first = rows[0]
    assert first["api_key"] == "inquire_investor_daily_by_market"
    assert first["variant"] == "KSP"
    assert first["scope_code"] == ""
    assert first["base_date"] == BASE
    assert first["payload"]["frgn_ntby_qty"] == "-3664"
    assert len(first["payload_hash"]) == 20


def test_snapshot_rows_hash_is_stable_and_content_sensitive(
    program_trade_body: dict[str, Any],
) -> None:
    a = snapshot_rows("comp_program_trade_daily", "K", program_trade_body, BASE, FETCHED, 5)
    b = snapshot_rows("comp_program_trade_daily", "K", program_trade_body, BASE, FETCHED, 5)
    assert a[0]["payload_hash"] == b[0]["payload_hash"]
    program_trade_body["output"][0]["arbt_entm_seln_vol"] = "1"
    c = snapshot_rows("comp_program_trade_daily", "K", program_trade_body, BASE, FETCHED, 5)
    assert c[0]["payload_hash"] != a[0]["payload_hash"]


def test_padding_rows_without_date_are_skipped(investor_body: dict[str, Any]) -> None:
    investor_body["output2"].append(dict.fromkeys(investor_body["output2"][0], ""))
    rows = investor_rows("005930", investor_body, BASE, FETCHED, trailing_days=30)
    assert len(rows) == 30


def test_malformed_date_still_raises(investor_body: dict[str, Any]) -> None:
    investor_body["output2"][3]["stck_bsop_date"] = "2026-12-01"
    with pytest.raises(ParseError):
        investor_rows("005930", investor_body, BASE, FETCHED, trailing_days=5)
