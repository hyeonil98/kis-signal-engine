"""Job planning and fetching for the generic all-API steps."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

import pytest

from batch_scripts.kis_collector import Job
from batch_scripts.kis_generic import US_EXCHANGES, make_generic_fetch, market_jobs, target_jobs
from batch_scripts.kis_targets import ApiTarget

BASE = date(2026, 12, 10)
NOW = datetime(2026, 12, 11, 21, 0)
BODY = {"rt_cd": "0", "output": [{"x": "1"}]}


def test_market_jobs_iterate_us_exchanges_for_overseas() -> None:
    targets = [
        ApiTarget("overseas_stock.trade_vol", "market"),
        ApiTarget("domestic_stock.volume_rank", "market"),
        ApiTarget("domestic_stock.inquire_price", "stock", "fid_input_iscd"),
    ]
    jobs = market_jobs(targets)
    assert [j.target for j in jobs if j.api_key.startswith("overseas")] == list(US_EXCHANGES)
    assert Job("domestic_stock.volume_rank", "") in jobs
    assert len(jobs) == len(US_EXCHANGES) + 1


def test_target_jobs_cross_codes_with_scope_apis() -> None:
    targets = [
        ApiTarget("domestic_stock.inquire_price", "stock", "fid_input_iscd"),
        ApiTarget("etfetn.inquire_price", "etf", "fid_input_iscd"),
    ]
    jobs = target_jobs(targets, "stock", ["005930", "000660"])
    assert jobs == [
        Job("domestic_stock.inquire_price", "005930"),
        Job("domestic_stock.inquire_price", "000660"),
    ]


def test_generic_fetch_builds_request_and_one_snapshot_row() -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    def call(key: str, params: dict[str, Any]) -> dict[str, Any]:
        calls.append((key, params))
        return BODY

    targets = {"domestic_stock.inquire_price": ApiTarget(
        "domestic_stock.inquire_price", "stock", "fid_input_iscd")}  # fmt: skip
    fetch = make_generic_fetch(call, targets, BASE, lambda: NOW)
    rows = fetch(Job("domestic_stock.inquire_price", "005930"))
    key, params = calls[0]
    assert key == "domestic_stock.inquire_price" and params["FID_INPUT_ISCD"] == "005930"
    assert len(rows) == 1 and rows[0]["scope_code"] == "005930"
    assert json.loads(rows[0]["payload"]) == {"output": [{"x": "1"}]}


def test_generic_fetch_overseas_market_sets_exchange() -> None:
    seen: list[dict[str, Any]] = []

    def call(key: str, params: dict[str, Any]) -> dict[str, Any]:
        seen.append(params)
        return BODY

    targets = {"overseas_stock.trade_vol": ApiTarget("overseas_stock.trade_vol", "market")}
    fetch = make_generic_fetch(call, targets, BASE, lambda: NOW)
    fetch(Job("overseas_stock.trade_vol", "NYS"))
    assert seen[0]["EXCD"] == "NYS"


def test_generic_fetch_empty_answer_yields_no_rows() -> None:
    targets = {"domestic_stock.volume_rank": ApiTarget("domestic_stock.volume_rank", "market")}
    fetch = make_generic_fetch(lambda k, p: {"rt_cd": "0", "output": []}, targets, BASE,
                               lambda: NOW)  # fmt: skip
    assert fetch(Job("domestic_stock.volume_rank", "")) == []


def test_all_market_step_plans_every_market_api() -> None:
    from batch_scripts.kis_data_batch import STEPS, plan_calls
    from batch_scripts.kis_targets import load_targets

    assert "kis_all_market" in STEPS
    n_market = sum(1 for t in load_targets() if t.scope == "market")
    assert plan_calls("kis_all_market", 0) >= n_market


def test_us_symbol_job_sets_exchange_and_symbol() -> None:
    seen: list[dict[str, Any]] = []

    def call(key: str, params: dict[str, Any]) -> dict[str, Any]:
        seen.append(params)
        return BODY

    target = ApiTarget("overseas_stock.price", "us_symbol", "symb")
    fetch = make_generic_fetch(call, {target.key: target}, BASE, lambda: NOW)
    rows = fetch(Job("overseas_stock.price", "NYS:IBM"))
    assert seen[0]["SYMB"] == "IBM" and seen[0]["EXCD"] == "NYS"
    assert rows[0]["scope_code"] == "NYS:IBM"


def test_us_code_joins_exchange_and_symbol() -> None:
    from batch_scripts.kis_generic import us_code

    assert us_code("NAS", "AAPL") == "NAS:AAPL"


def test_overseas_api_without_exchange_param_runs_once() -> None:
    jobs = market_jobs([ApiTarget("overseas_stock.news_title", "market")])
    assert jobs == [Job("overseas_stock.news_title", "")]


def test_us_product_type_derived_from_exchange() -> None:
    seen: list[dict[str, Any]] = []

    def call(key: str, params: dict[str, Any]) -> dict[str, Any]:
        seen.append(params)
        return BODY

    target = ApiTarget("overseas_stock.search_info", "us_symbol", "pdno")
    fetch = make_generic_fetch(call, {target.key: target}, BASE, lambda: NOW)
    fetch(Job("overseas_stock.search_info", "NYS:IBM"))
    assert seen[0]["PRDT_TYPE_CD"] == "513" and seen[0]["PDNO"] == "IBM"


def test_fixed_params_only_reach_apis_that_take_them() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []

    def call(key: str, params: dict[str, Any]) -> dict[str, Any]:
        seen.append((key, params))
        return BODY

    keys = ("domestic_stock.intstock_grouplist", "domestic_stock.volume_rank")
    targets = {k: ApiTarget(k, "market") for k in keys}
    fetch = make_generic_fetch(call, targets, BASE, lambda: NOW, fixed={"user_id": "me"})
    fetch(Job("domestic_stock.intstock_grouplist", ""))
    fetch(Job("domestic_stock.volume_rank", ""))
    assert seen[0][1]["USER_ID"] == "me"
    assert "me" not in seen[1][1].values()


def test_target_jobs_interleave_apis_so_one_broken_api_cannot_trip_the_breaker() -> None:
    targets = [
        ApiTarget("domestic_stock.a", "stock", "p"),
        ApiTarget("domestic_stock.b", "stock", "p"),
    ]
    jobs = target_jobs(targets, "stock", ["1", "2"])
    assert [j.api_key for j in jobs] == ["domestic_stock.a", "domestic_stock.b"] * 2


def test_generic_steps_tolerate_more_failures_than_typed_steps() -> None:
    from batch_scripts.kis_data_batch import fail_limit
    from batch_scripts.kis_registry import MAX_FAIL_RATIO

    assert fail_limit("kis_flow") == MAX_FAIL_RATIO
    assert fail_limit("kis_all_stock") > MAX_FAIL_RATIO


@pytest.mark.parametrize("bad", ["AAPL", "XXX:AAPL", "NAS:", ":AAPL"])
def test_us_jobs_reject_malformed_codes(bad: str) -> None:
    from batch_scripts.kis_generic import parse_us_code

    with pytest.raises(ValueError):
        parse_us_code(bad)


def test_empty_valued_answer_is_not_content() -> None:
    from batch_scripts.kis_rows import body_snapshot_row

    for body in ({"output": {"a": "", "b": None}}, {"output": [{"a": ""}, {}]},
                 {"output1": {"a": ""}, "output2": []}):  # fmt: skip
        assert body_snapshot_row("k", "", body, BASE, NOW) is None, body
    assert body_snapshot_row("k", "", {"output": [{"a": "", "b": "0"}]}, BASE, NOW) is not None


def test_universe_limits() -> None:
    from batch_scripts.kis_data_batch import universe_limits

    assert universe_limits(0) == {"stock": None, "etf": None, "elw": None, "us_symbol": None}
    assert universe_limits(200) == {"stock": 200, "etf": 50, "elw": 50, "us_symbol": 400}
    assert universe_limits(2)["etf"] == 1  # a small top never turns into "everyone"


def test_codes_only_reach_steps_that_take_domestic_codes() -> None:
    from batch_scripts.kis_data_batch import codes_for

    assert codes_for("kis_flow", ["005930"]) == ["005930"]
    assert codes_for("kis_all_stock", ["005930"]) == ["005930"]
    assert codes_for("kis_all_us", ["005930"]) is None
    assert codes_for("kis_all_market", ["005930"]) is None
