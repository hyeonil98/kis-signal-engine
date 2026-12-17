"""Shared fixtures: real KIS responses captured by research/kis_probe/capture_fixtures.py."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "kis"


def load_body(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        (FIXTURE_DIR / f"{name}.json").read_text(encoding="utf-8")
    )
    return data["body"]


@pytest.fixture
def investor_body() -> dict[str, Any]:
    return load_body("investor_trade_by_stock_daily")


@pytest.fixture
def market_investor_body() -> dict[str, Any]:
    return load_body("inquire_investor_daily_by_market")


@pytest.fixture
def program_trade_body() -> dict[str, Any]:
    return load_body("comp_program_trade_daily")


PROBE_DIR = FIXTURE_DIR / "probe"


def load_probe(name: str) -> dict[str, Any]:
    """Body of a probe_all.py fixture (lists trimmed to 3 rows), by catalog key."""
    data: dict[str, Any] = json.loads(
        (PROBE_DIR / f"{name}.json").read_text(encoding="utf-8")
    )
    return data["body"]
