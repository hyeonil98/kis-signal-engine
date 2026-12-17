"""Classification of KIS APIs into collection scopes (from official sample params)."""

from __future__ import annotations

import pytest

from batch_scripts.kis_targets import ApiTarget, classify, load_targets


@pytest.mark.parametrize(
    "key,sample,scope,param",
    [
        ("domestic_stock.inquire_daily_price", {"fid_input_iscd": "005930"}, "stock",
         "fid_input_iscd"),
        ("domestic_stock.volume_rank", {"fid_input_iscd": "0000"}, "market", None),
        ("domestic_stock.top_interest_stock", {"fid_input_iscd_2": "000000"}, "market", None),
        ("overseas_stock.price", {"excd": "NAS", "symb": "TSLA"}, "us_symbol", "symb"),
        ("overseas_stock.trade_vol", {"excd": "NAS"}, "market", None),
        ("etfetn.inquire_price", {"fid_input_iscd": "069500"}, "etf", "fid_input_iscd"),
        ("elw.indicator", {"fid_input_iscd": "58J297"}, "elw", "fid_input_iscd"),
        ("domestic_stock.inquire_daily_indexchartprice", {"fid_input_iscd": "0001",
         "fid_input_date_1": "20250101"}, "market", None),
        ("domestic_stock.inquire_elw_price", {"fid_cond_mrkt_div_code": "W",
         "fid_input_iscd": "57LA50"}, "elw", "fid_input_iscd"),
        ("elw.compare_stocks", {"fid_input_iscd": "005930"}, "stock", "fid_input_iscd"),
        ("elw.udrl_asset_price", {"fid_unas_input_iscd": "005930", "fid_input_iscd": "00000"},
         "stock", "fid_unas_input_iscd"),
    ],
)  # fmt: skip
def test_classify(key: str, sample: dict[str, str], scope: str, param: str | None) -> None:
    target = classify(key, sample)
    assert (target.scope, target.target_param) == (scope, param)


def test_load_targets_covers_only_working_collectable_apis() -> None:
    targets = load_targets()
    assert len(targets) >= 140
    assert all(isinstance(t, ApiTarget) for t in targets)
    assert not any("/trading/" in t.key for t in targets)
    for t in targets:
        assert (t.scope == "market") == (t.target_param is None), t


def test_search_info_is_classified_per_us_symbol_via_sample_patch() -> None:
    from batch_scripts.kis_params import _samples

    sample = _samples()["overseas_stock.search_info"]
    assert classify("overseas_stock.search_info", sample).scope == "us_symbol"


def test_apis_with_typed_tables_are_not_collected_twice() -> None:
    keys = {t.key for t in load_targets()}
    assert "domestic_stock.investor_trade_by_stock_daily" not in keys
    assert "domestic_stock.comp_program_trade_daily" not in keys


def test_allowlist_is_a_versioned_file_outside_research() -> None:
    from batch_scripts.kis_targets import ALLOWLIST_PATH

    assert "research" not in ALLOWLIST_PATH.parts and ALLOWLIST_PATH.exists()
