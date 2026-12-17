"""Generic whole-response snapshot for every probed KIS API."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from batch_scripts.kis_rows import body_snapshot_row, payload_hash

BASE = date(2026, 12, 10)
NOW = datetime(2026, 12, 11, 21, 0)


def test_body_snapshot_keeps_all_outputs_and_drops_status_fields() -> None:
    body: dict[str, Any] = {
        "rt_cd": "0", "msg_cd": "MCA00000", "msg1": "ok",
        "output1": {"a": "1"}, "output2": [{"b": "2"}],
    }  # fmt: skip
    row = body_snapshot_row("overseas_stock.trade_vol", "NAS", body, BASE, NOW)
    assert row is not None
    assert row["api_key"] == "overseas_stock.trade_vol"
    assert row["scope_code"] == "NAS" and row["base_date"] == BASE and row["variant"] == ""
    assert json.loads(row["payload"]) == {"output1": {"a": "1"}, "output2": [{"b": "2"}]}
    assert row["payload_hash"] == payload_hash({"output1": {"a": "1"}, "output2": [{"b": "2"}]})
    assert row["fetched_at"] == NOW


def test_body_snapshot_returns_none_when_no_output() -> None:
    assert body_snapshot_row("k", "", {"rt_cd": "0"}, BASE, NOW) is None
    assert body_snapshot_row("k", "", {"rt_cd": "0", "output": []}, BASE, NOW) is None


def test_body_snapshot_keeps_non_output_blocks() -> None:
    # overseas news_title answers in "outblock1", not "output*".
    body: dict[str, Any] = {"rt_cd": "0", "msg_cd": "MCA00000", "msg1": "ok",
                            "outblock1": [{"title": "t"}]}  # fmt: skip
    row = body_snapshot_row("overseas_stock.news_title", "", body, BASE, NOW)
    assert row is not None
    assert json.loads(row["payload"]) == {"outblock1": [{"title": "t"}]}
