"""Which KIS APIs to collect and over what scope (market-wide, per stock, per US symbol...).

The scope comes from the official sample call: if the sample passes a concrete
instrument code, the API is per-instrument and the batch iterates that parameter.
Only APIs that answered a live probe (research/kis_probe/probe_summary.json) are used.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from batch_scripts.kis_params import _samples, collectable_keys

# APIs that answered a live probe; rewritten by research/kis_probe/probe_all.py and
# kept under version control so production never reads research output.
ALLOWLIST_PATH = Path(__file__).with_name("kis_allowlist.json")
SCOPE_MARKET = "market"
SCOPE_STOCK = "stock"
SCOPE_ETF = "etf"
SCOPE_ELW = "elw"
SCOPE_US = "us_symbol"
# Domestic/ETF/ELW short codes are 6 alphanumerics; all-zero means "whole market".
_KR_CODE = re.compile(r"(?=.*[1-9A-Z])[0-9A-Z]{6}")
# Listed shares/ETFs use 6 digits; ELW codes carry letters (e.g. 57LA50).
_NUMERIC_CODE = re.compile(r"\d{6}")
_KR_CODE_PARAM = re.compile(r"iscd|pdno|sht_cd|shrn")
_US_SYMBOL = re.compile(r"[A-Z][A-Z.]{0,5}")
_US_SYMBOL_PARAMS = ("symb", "ovrs_pdno", "pdno")
_ETF_PKG = "etfetn"
# Collected into typed tables by kis_flow / kis_market; skip them here.
TYPED_KEYS = frozenset({
    "domestic_stock.investor_trade_by_stock_daily",
    "domestic_stock.inquire_investor_daily_by_market",
    "domestic_stock.comp_program_trade_daily",
})  # fmt: skip


@dataclass(frozen=True)
class ApiTarget:
    key: str
    scope: str
    target_param: str | None = None


def _us_symbol_param(sample: dict[str, Any]) -> str | None:
    for name in _US_SYMBOL_PARAMS:
        value = sample.get(name)
        if isinstance(value, str) and _US_SYMBOL.fullmatch(value):
            return name
    return None


def _kr_code_param(sample: dict[str, Any]) -> str | None:
    for name, value in sample.items():
        if _KR_CODE_PARAM.search(name) and isinstance(value, str) and _KR_CODE.fullmatch(value):
            return name
    return None


def classify(key: str, sample: dict[str, Any]) -> ApiTarget:
    pkg = key.split(".", 1)[0]
    if pkg == "overseas_stock":
        param = _us_symbol_param(sample)
        return ApiTarget(key, SCOPE_US if param else SCOPE_MARKET, param)
    param = _kr_code_param(sample)
    if param is None:
        return ApiTarget(key, SCOPE_MARKET)
    # Scope follows the code the sample passes, not the package: elw.compare_stocks takes
    # an underlying share, domestic_stock.inquire_elw_price takes an ELW.
    if not _NUMERIC_CODE.fullmatch(sample[param]):
        return ApiTarget(key, SCOPE_ELW, param)
    return ApiTarget(key, SCOPE_ETF if pkg == _ETF_PKG else SCOPE_STOCK, param)


def _allowlist() -> set[str]:
    keys: list[str] = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    return set(keys)


@cache
def load_targets() -> tuple[ApiTarget, ...]:
    ok = _allowlist() - TYPED_KEYS
    samples = _samples()
    return tuple(classify(k, samples.get(k, {})) for k in collectable_keys() if k in ok)
