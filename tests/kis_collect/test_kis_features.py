"""Typed feature parsers for KIS snapshots (batch_scripts/kis_features.py)."""

from __future__ import annotations

import copy
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest

from batch_scripts.kis_features import (
    CREDIT_KEY,
    OPINION_KEY,
    PARSERS,
    PRICE_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
    credit_rows,
    latest_wins,
    opinion_rows,
    program_rows,
    short_sale_rows,
    valuation_row,
)
from common_utils.kis_parse import ParseError
from tests.kis_collect.conftest import load_probe

EVENING = datetime(2026, 12, 10, 21, 5)


def _body(key: str) -> dict[str, Any]:
    return copy.deepcopy(load_probe(key))


# ── credit balance ───────────────────────────────────────────────────────────
def test_credit_rows_maps_deal_and_settle_dates() -> None:
    parsed = credit_rows("068270", _body(CREDIT_KEY), date(2024, 5, 8), EVENING)
    first = parsed.rows[0]
    assert first["trade_date"] == date(2024, 5, 3)
    assert first["settle_date"] == date(2024, 5, 8)
    assert first["short_code"] == "068270"
    assert first["fetched_at"] == EVENING


def test_credit_rows_types_amounts_and_rates() -> None:
    first = credit_rows("068270", _body(CREDIT_KEY), date(2024, 5, 8), EVENING).rows[0]
    assert first["whol_loan_rmnd_stcn"] == 1924230
    assert first["whol_loan_rmnd_amt"] == 37255303  # 만원
    assert first["whol_loan_rmnd_rate"] == Decimal("0.87")
    assert first["whol_stln_gvrt"] == Decimal("0.00")


def test_credit_rows_drop_price_fields() -> None:
    # stck_prpr is the price at fetch time (same in every row) — leaks the future.
    first = credit_rows("068270", _body(CREDIT_KEY), date(2024, 5, 8), EVENING).rows[0]
    assert not {"stck_prpr", "stck_oprc", "acml_vol"} & first.keys()


def test_credit_rows_dated_after_base_are_dropped() -> None:
    parsed = credit_rows("068270", _body(CREDIT_KEY), date(2024, 5, 2), EVENING)
    assert all(r["trade_date"] <= date(2024, 5, 2) for r in parsed.rows)
    assert parsed.skipped_future >= 1


# ── program trade ────────────────────────────────────────────────────────────
def test_program_rows_types_net_buy() -> None:
    rows = program_rows("005930", _body(PROGRAM_KEY), date(2026, 12, 10), EVENING).rows
    by_date = {r["trade_date"]: r for r in rows}
    assert by_date[date(2026, 12, 10)]["whol_smtn_ntby_qty"] == 7542740
    assert by_date[date(2026, 12, 10)]["whol_smtn_ntby_tr_pbmn"] == 1411807187050
    assert "whol_ntby_vol_icdc" not in by_date[date(2026, 12, 10)]


def test_program_rows_drops_next_day_partial_row() -> None:
    body = _body(PROGRAM_KEY)
    partial = dict(body["output"][0], stck_bsop_date="20261211", acml_vol="35")
    body["output"].insert(0, partial)
    parsed = program_rows(
        "005930", body, date(2026, 12, 10), datetime(2026, 12, 11, 9, 0)
    )
    assert date(2026, 12, 11) not in {r["trade_date"] for r in parsed.rows}
    assert parsed.skipped_future == 1


def test_program_rows_drops_same_day_row_fetched_before_final_time() -> None:
    parsed = program_rows(
        "005930", _body(PROGRAM_KEY), date(2026, 12, 10), datetime(2026, 12, 10, 14, 0)
    )
    assert date(2026, 12, 10) not in {r["trade_date"] for r in parsed.rows}
    assert parsed.skipped_future == 1


def test_placeholder_row_skipped_but_zero_with_volume_kept() -> None:
    body = _body(PROGRAM_KEY)
    zero_cols = [k for k in body["output"][0] if k.startswith("whol_")]
    body["output"][1].update(dict.fromkeys(zero_cols, "0"), acml_vol="0")  # halted day
    body["output"][2].update(dict.fromkeys(zero_cols, "0"))  # traded, no program flow
    parsed = program_rows("005930", body, date(2026, 12, 10), EVENING)
    assert len(parsed.rows) == 2
    assert parsed.skipped_placeholder == 1


def test_missing_required_field_raises() -> None:
    body = _body(PROGRAM_KEY)
    del body["output"][0]["whol_smtn_ntby_qty"]
    with pytest.raises(ParseError):
        program_rows("005930", body, date(2026, 12, 10), EVENING)


def test_malformed_date_raises() -> None:
    body = _body(PROGRAM_KEY)
    body["output"][0]["stck_bsop_date"] = "2026-12-10"
    with pytest.raises(ParseError):
        program_rows("005930", body, date(2026, 12, 10), EVENING)


def test_blank_date_padding_is_ignored() -> None:
    body = _body(PROGRAM_KEY)
    body["output"].append(dict.fromkeys(body["output"][0], ""))
    assert len(program_rows("005930", body, date(2026, 12, 10), EVENING).rows) == 3


# ── short sale ───────────────────────────────────────────────────────────────
def test_short_sale_uses_output2_and_excludes_window_cumulative_fields() -> None:
    rows = short_sale_rows(
        "005930", _body(SHORT_SALE_KEY), date(2024, 3, 28), EVENING
    ).rows
    first = {r["trade_date"]: r for r in rows}[date(2024, 3, 28)]
    assert first["ssts_cntg_qty"] == 173300
    assert first["ssts_tr_pbmn"] == 13876864100
    assert first["ssts_vol_rlim"] == Decimal("0.69")
    assert first["avrg_prc"] == 80074
    assert not {k for k in first if k.startswith(("acml_ssts", "stnd_"))}


# ── analyst opinions ─────────────────────────────────────────────────────────
def test_opinion_rows_excludes_leaky_fields() -> None:
    rows = opinion_rows("005930", _body(OPINION_KEY), date(2025, 6, 17), EVENING).rows
    first = rows[0]
    assert first["opinion_date"] == date(2025, 6, 13)
    assert first["mbcr_name"] == "한화투자"
    assert first["hts_goal_prc"] == 79000
    assert first["stck_prdy_clpr"] == 59500
    assert not {"dprt", "nday_dprt", "stck_nday_esdg", "stft_esdg"} & first.keys()


def test_opinion_rows_dedupes_same_broker_same_day_keeps_newest() -> None:
    body = _body(OPINION_KEY)
    dup = dict(body["output"][0], invt_opnn="HOLD", hts_goal_prc="70000")
    body["output"].insert(1, dup)
    parsed = opinion_rows("005930", body, date(2025, 6, 17), EVENING)
    same = [
        r
        for r in parsed.rows
        if (r["opinion_date"], r["mbcr_name"]) == (date(2025, 6, 13), "한화투자")
    ]
    assert len(same) == 1 and same[0]["invt_opnn"] == "BUY"
    assert parsed.skipped_duplicate == 1


def test_opinion_blank_target_price_is_none() -> None:
    body = _body(OPINION_KEY)
    body["output"][0]["hts_goal_prc"] = ""
    assert (
        opinion_rows("005930", body, date(2025, 6, 17), EVENING).rows[0]["hts_goal_prc"]
        is None
    )


# ── valuation snapshot ───────────────────────────────────────────────────────
def test_valuation_row_types_and_flags() -> None:
    parsed = valuation_row("005930", _body(PRICE_KEY), date(2026, 12, 10), EVENING)
    row = parsed.rows[0]
    assert row["base_date"] == date(2026, 12, 10)
    assert row["per"] == Decimal("28.44")
    assert row["hts_frgn_ehrt"] == Decimal("45.98")
    assert row["hts_avls"] == 10915002  # 억원
    assert row["lstn_stcn"] == 5846278608
    assert (row["invt_caful_yn"], row["crdt_able_yn"]) == ("N", "Y")


def test_valuation_row_none_for_blank_output() -> None:
    assert (
        valuation_row("005930", {"output": {}}, date(2026, 12, 10), EVENING).rows == []
    )


def test_valuation_row_none_when_fetched_in_later_session() -> None:
    # Fetched during the next trading session: price-derived values describe that day.
    parsed = valuation_row(
        "005930", _body(PRICE_KEY), date(2026, 12, 10), datetime(2026, 12, 11, 9, 30)
    )
    assert parsed.rows == [] and parsed.skipped_future == 1


def test_valuation_row_kept_when_fetched_next_morning_before_open() -> None:
    parsed = valuation_row(
        "005930", _body(PRICE_KEY), date(2026, 12, 10), datetime(2026, 12, 11, 7, 0)
    )
    assert len(parsed.rows) == 1


# ── registry / dedupe ────────────────────────────────────────────────────────
def test_parsers_registry_covers_all_feature_apis() -> None:
    from batch_scripts.kis_features import INVESTOR_KEY

    assert set(PARSERS) == {
        INVESTOR_KEY,
        CREDIT_KEY,
        SHORT_SALE_KEY,
        PROGRAM_KEY,
        OPINION_KEY,
        PRICE_KEY,
    }


def test_latest_wins_keeps_max_fetched_at() -> None:
    old = {
        "short_code": "A",
        "trade_date": date(2026, 12, 9),
        "v": 1,
        "fetched_at": datetime(2026, 12, 9, 21),
    }
    new = dict(old, v=2, fetched_at=datetime(2026, 12, 10, 21))
    other = dict(old, short_code="B")
    out = latest_wins([new, old, other], ("short_code", "trade_date"))
    assert sorted((r["short_code"], r["v"]) for r in out) == [("A", 2), ("B", 1)]


def test_opinion_blank_broker_skipped_not_stored() -> None:
    body = _body(OPINION_KEY)
    body["output"][0]["mbcr_name"] = "  "
    parsed = opinion_rows("005930", body, date(2025, 6, 17), EVENING)
    assert all(r["mbcr_name"] for r in parsed.rows)
    assert parsed.skipped_placeholder == 1


def test_parse_turns_shape_drift_into_parse_error() -> None:
    from batch_scripts.kis_features import parse

    with pytest.raises(ParseError):
        parse(
            PROGRAM_KEY,
            "005930",
            {"output": {"not": "a list"}},
            date(2026, 12, 10),
            EVENING,
        )
    with pytest.raises(ParseError):
        parse(
            PRICE_KEY, "005930", {"output": ["unexpected"]}, date(2026, 12, 10), EVENING
        )


def test_is_final_exact_close_boundary() -> None:
    from batch_scripts.kis_features import DAILY_FINAL_TIME, is_final

    d = date(2026, 12, 10)
    assert is_final(d, d, datetime.combine(d, DAILY_FINAL_TIME))
    assert not is_final(d, d, datetime(2026, 12, 10, 17, 59))


@pytest.mark.parametrize(
    ("fetched", "ok"),
    [
        (datetime(2026, 12, 12, 10, 0), True),  # Fri base, Sat 10:00
        (datetime(2026, 12, 14, 7, 59), True),  # Mon before the open
        (datetime(2026, 12, 14, 8, 0), False),  # Mon session started
        (datetime(2026, 12, 15, 7, 0), False),  # a whole Monday session in between
    ],
)
def test_valuation_weekend_boundaries(fetched: datetime, ok: bool) -> None:
    parsed = valuation_row("005930", _body(PRICE_KEY), date(2026, 12, 11), fetched)
    assert bool(parsed.rows) is ok
