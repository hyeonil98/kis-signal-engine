"""Request-parameter completion from catalog + official samples + server-required extras."""

from __future__ import annotations

from datetime import date

import pytest

from batch_scripts.kis_params import (
    EXTRA_FIELDS,
    build_request,
    collectable_keys,
    is_collectable,
)
from kis_api._catalog import SPECS


def test_collectable_excludes_orders_accounts_and_realtime() -> None:
    keys = collectable_keys()
    assert keys, "catalog must yield targets"
    for key in keys:
        spec = SPECS[key]
        assert (
            spec["http"] == "GET" and not spec["ws"] and "/trading/" not in spec["path"]
        )
    assert not any(is_collectable(s) for s in SPECS.values() if s["ws"])


def test_build_request_fills_every_catalog_field_with_kis_keys() -> None:
    req = build_request("domestic_stock.inquire_daily_indexchartprice", {})
    assert set(req) == {
        "FID_COND_MRKT_DIV_CODE", "FID_INPUT_ISCD", "FID_INPUT_DATE_1",
        "FID_INPUT_DATE_2", "FID_PERIOD_DIV_CODE",
    }  # fmt: skip


def test_build_request_keeps_catalog_case_for_mixed_case_apis() -> None:
    req = build_request(
        "domestic_stock.finance_financial_ratio", {"fid_input_iscd": "005930"}
    )
    assert req["fid_input_iscd"] == "005930" and "FID_DIV_CLS_CODE" in req


def test_overrides_win_over_samples() -> None:
    req = build_request(
        "domestic_stock.inquire_daily_indexchartprice", {"fid_input_iscd": "1001"}
    )
    assert req["FID_INPUT_ISCD"] == "1001"


def test_extra_server_fields_are_added() -> None:
    req = build_request("overseas_stock.market_cap", {})
    assert "CURR_GB" in req
    for key in EXTRA_FIELDS:
        assert key in SPECS, key


def test_dates_are_substituted_when_base_given() -> None:
    req = build_request(
        "domestic_stock.inquire_daily_indexchartprice", {}, base=date(2026, 12, 10)
    )
    assert req["FID_INPUT_DATE_2"] == "20261210"
    assert req["FID_INPUT_DATE_1"] < "20261210"


def test_unknown_key_raises() -> None:
    with pytest.raises(KeyError):
        build_request("domestic_stock.does_not_exist", {})


@pytest.mark.parametrize(
    "name,is_end",
    [("inqr_strt_dt", False), ("inqr_end_dt", True), ("f_dt", False), ("t_dt", True),
     ("st_ymd", False), ("ed_ymd", True), ("fid_input_date_1", False),
     ("fid_input_date_2", True), ("bass_dt", True)],
)  # fmt: skip
def test_date_role_by_name_tokens(name: str, is_end: bool) -> None:
    from batch_scripts.kis_params import _is_start

    assert _is_start(name) is not is_end


def test_range_keeps_sample_span_for_event_apis() -> None:
    # Sample asks 2023-01-01..2023-12-31; a 10-day window would miss most dividends.
    req = build_request("domestic_stock.dividend_rate", {}, base=date(2026, 12, 10))
    assert req["T_DT"] == "20261210"
    assert req["F_DT"] == "20251211"  # 364-day span of the sample


def test_range_span_is_capped() -> None:
    from batch_scripts.kis_params import MAX_SPAN_DAYS

    req = build_request("domestic_stock.ksdinfo_forfeit", {}, base=date(2026, 12, 10))
    start = date.fromisoformat(
        f"{req['F_DT'][:4]}-{req['F_DT'][4:6]}-{req['F_DT'][6:]}"
    )
    assert (date(2026, 12, 10) - start).days == MAX_SPAN_DAYS


BASE = date(2026, 12, 10)
SINGLE_DATE_APIS = [
    "domestic_stock.investor_trade_by_stock_daily",
    "domestic_stock.inquire_time_dailychartprice",
    "domestic_stock.daily_credit_balance",
    "domestic_stock.inquire_vi_status",
    "domestic_stock.inquire_index_daily_price",
    "elw.newly_listed",
]


@pytest.mark.parametrize("key", SINGLE_DATE_APIS)
def test_single_date_apis_ask_for_the_base_date(key: str) -> None:
    from batch_scripts.kis_params import _DATE_VALUE

    req = build_request(key, {}, base=BASE)
    dated = {
        k: v for k, v in req.items() if isinstance(v, str) and _DATE_VALUE.fullmatch(v)
    }
    assert dated, key
    assert set(dated.values()) == {"20261210"}, dated


def test_forward_event_apis_also_look_ahead() -> None:
    from batch_scripts.kis_params import MAX_SPAN_DAYS

    req = build_request("domestic_stock.ksdinfo_forfeit", {}, base=BASE)
    end = date(int(req["T_DT"][:4]), int(req["T_DT"][4:6]), int(req["T_DT"][6:]))
    assert (end - BASE).days == MAX_SPAN_DAYS


def test_backward_range_apis_end_on_base() -> None:
    req = build_request("domestic_stock.inquire_daily_indexchartprice", {}, base=BASE)
    assert (
        req["FID_INPUT_DATE_2"] == "20261210" and req["FID_INPUT_DATE_1"] < "20261210"
    )


# ── fiscal-period fields (samples hard-code 2023) ────────────────────────────
@pytest.mark.parametrize(
    ("base", "expected"),
    [
        (date(2026, 1, 10), ("2025", "2")),  # Q3 2025 is the latest report out
        (date(2026, 3, 31), ("2025", "2")),  # annual report due by 03-31: not yet safe
        (date(2026, 4, 1), ("2025", "3")),  # annual (결산)
        (date(2026, 5, 15), ("2025", "3")),
        (date(2026, 5, 16), ("2026", "0")),  # Q1
        (date(2026, 8, 15), ("2026", "1")),  # half year
        (date(2026, 11, 15), ("2026", "2")),  # Q3
        (date(2026, 12, 11), ("2026", "2")),
    ],
)
def test_latest_published_fiscal_period(base: date, expected: tuple[str, str]) -> None:
    from batch_scripts.kis_params import latest_fiscal_period

    assert latest_fiscal_period(base) == expected


@pytest.mark.parametrize(
    "key",
    [
        "domestic_stock.finance_ratio",
        "domestic_stock.market_value",
        "domestic_stock.profit_asset_index",
    ],
)
def test_fiscal_period_apis_follow_the_base_date(key: str) -> None:
    req = build_request(key, {}, date(2026, 12, 11))
    lowered = {k.lower(): v for k, v in req.items()}
    assert (lowered["fid_input_option_1"], lowered["fid_input_option_2"]) == (
        "2026",
        "2",
    )


def test_fiscal_period_overrides_still_win() -> None:
    req = build_request(
        "domestic_stock.finance_ratio",
        {"fid_input_option_1": "2024"},
        date(2026, 12, 11),
    )
    assert {k.lower(): v for k, v in req.items()}["fid_input_option_1"] == "2024"
