"""Batch wiring with a fake KIS caller (fixtures) and a fake sink — no network, no DB."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pytest

from batch_scripts.kis_collector import Job
from batch_scripts.kis_data_batch import (
    flow_jobs,
    make_flow_fetch,
    make_market_fetch,
    market_jobs,
    plan_calls,
)
from batch_scripts.kis_registry import MARKET_JOBS, STOCK_API_KEY

BASE = date(2026, 12, 10)
NOW = datetime(2026, 12, 10, 21, 0)


class FakeCaller:
    def __init__(self, bodies: dict[str, dict[str, Any]]) -> None:
        self.bodies = bodies
        self.calls: list[tuple[str, dict[str, str]]] = []

    def __call__(self, pkg: str, method: str, params: dict[str, str]) -> dict[str, Any]:
        self.calls.append((method, dict(params)))
        return self.bodies[method]


def test_flow_jobs_skip_already_collected() -> None:
    jobs = flow_jobs(["000001", "000002", "000003"], skip={"000002"})
    assert [j.target for j in jobs] == ["000001", "000003"]
    assert all(j.api_key == STOCK_API_KEY for j in jobs)


def test_flow_fetch_calls_investor_api_with_code_and_date(investor_body: dict[str, Any]) -> None:
    caller = FakeCaller({STOCK_API_KEY: investor_body})
    fetch = make_flow_fetch(caller, BASE, lambda: NOW, trailing_days=5)
    rows = fetch(Job(STOCK_API_KEY, "005930"))
    method, params = caller.calls[0]
    assert method == STOCK_API_KEY
    assert params["fid_input_iscd"] == "005930" and params["fid_input_date_1"] == "20261210"
    assert len(rows) == 5 and rows[0]["short_code"] == "005930"


def test_market_fetch_produces_snapshot_rows(
    market_investor_body: dict[str, Any], program_trade_body: dict[str, Any]
) -> None:
    caller = FakeCaller(
        {
            "inquire_investor_daily_by_market": market_investor_body,
            "comp_program_trade_daily": program_trade_body,
        }
    )
    fetch = make_market_fetch(caller, BASE, lambda: NOW, trailing_days=5)
    rows = [r for job in market_jobs() for r in fetch(job)]
    variants = {(r["api_key"], r["variant"]) for r in rows}
    assert variants == {(m.api_key, m.variant) for m in MARKET_JOBS}
    assert all(isinstance(r["payload"], str) for r in rows)  # serialized for the JSON column


def test_plan_calls_counts_without_calling() -> None:
    assert plan_calls("kis_flow", n_stocks=4325) == 4325
    assert plan_calls("kis_market", n_stocks=4325) == len(MARKET_JOBS)
    with pytest.raises(ValueError):
        plan_calls("nope", n_stocks=1)


def test_program_trade_requests_a_trailing_window() -> None:
    from batch_scripts.kis_registry import PROGRAM_TRADE_LOOKBACK_DAYS

    spec = next(m for m in MARKET_JOBS if m.api_key == "comp_program_trade_daily")
    params = spec.params(BASE)
    assert params["fid_input_date_2"] == "20261210"
    assert params["fid_input_date_1"] < params["fid_input_date_2"]
    assert PROGRAM_TRADE_LOOKBACK_DAYS >= 7


def test_kis_lock_is_shared_and_world_writable(tmp_path: Any, monkeypatch: Any) -> None:
    import os
    import stat

    from batch_scripts import kis_data_batch

    monkeypatch.setattr(kis_data_batch, "LOCK_DIR", tmp_path)
    with kis_data_batch.kis_lock() as first:
        assert first
        with kis_data_batch.kis_lock() as second:
            assert not second  # one KIS process at a time shares the 20/s app-key budget
    mode = stat.S_IMODE(os.stat(tmp_path / kis_data_batch.LOCK_NAME).st_mode)
    assert mode & 0o666 == 0o666  # root and deploy-user crontabs can both open it
