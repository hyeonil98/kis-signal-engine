"""Build complete KIS request parameters for any collectable API in the catalog.

Sources, in increasing priority:
  1. every field the catalog defines (KIS rejects absent fields even when optional),
     defaulting to the catalog default or "";
  2. official sample literals (kis_api/_samples.json, extracted by AST);
  3. date fields re-pointed at the batch base date (see date_plan);
  4. caller overrides (e.g. the stock code being iterated).
Server-required fields missing from both catalog and samples come from EXTRA_FIELDS.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

from kis_api._catalog import SPECS

SAMPLES_PATH = Path(__file__).resolve().parents[1] / "kis_api" / "_samples.json"
# Arguments of the official sample harness, not request fields.
_HARNESS_ARGS = frozenset({"env_dv", "dataframe", "dataframe1", "dataframe2", "dataframe3",
                           "tr_cont", "depth", "max_depth"})  # fmt: skip
# Minimum span of a range request, so late revisions are re-collected.
DATE_LOOKBACK_DAYS = 10
# When the sample asks for a wider range (event/dividend APIs), keep its span up to
# a year: one call either way, and rows already stored dedupe by payload hash.
MAX_SPAN_DAYS = 366
_DATE_VALUE = re.compile(r"(19|20)\d{6}")
# Matched against "_"-separated name tokens; substring matching misread inqr_strt_dt.
_START_TOKENS = frozenset({"1", "strt", "start", "f", "st", "fr", "from", "bgn", "sdt"})
_YMD = "%Y%m%d"
# Scheduled-event APIs (dividends, meetings, offerings, ELW expiries) list future dates
# too, so their window extends past the base date as well.
FORWARD_RANGE_PREFIXES = ("domestic_stock.ksdinfo_", "elw.expiration_stocks")

# Fields the server requires that neither the catalog nor the official samples send
# (verified by probing 2026-12-11: "ERROR INPUT FIELD NOT FOUND [X]").
EXTRA_FIELDS: dict[str, dict[str, str]] = {
    "overseas_stock.market_cap": {"CURR_GB": "0"},  # 0 = local currency
    "overseas_stock.new_highlow": {"NDAY": "0", "MINX": "0"},
    "overseas_stock.price_fluct": {"MINX": "0"},
    "overseas_stock.volume_surge": {"MINX": "0"},
    "domestic_stock.investor_program_trade_today": {
        "EXCH_DIV_CLS_CODE": "J"
    },  # J = KRX
}


def is_collectable(spec: Mapping[str, Any]) -> bool:
    return spec["http"] == "GET" and not spec["ws"] and "/trading/" not in spec["path"]


def collectable_keys() -> list[str]:
    return sorted(k for k, s in SPECS.items() if is_collectable(s))


# Official samples that are missing or unusable (the AST extractor found no literal).
SAMPLE_PATCHES: dict[str, dict[str, Any]] = {
    # The sample passes variables; values taken from its docstring example.
    "overseas_stock.search_info": {"prdt_type_cd": "512", "pdno": "AAPL"},
}


# Ranking APIs keyed by fiscal period; the samples pin 2023, which returns stale data.
FISCAL_PERIOD_KEYS = frozenset(
    {
        "domestic_stock.finance_ratio",
        "domestic_stock.market_value",
        "domestic_stock.profit_asset_index",
    }
)
_FISCAL_YEAR_FIELD = "fid_input_option_1"
_FISCAL_PERIOD_FIELD = "fid_input_option_2"
# Statutory filing deadlines: quarterly/half reports 45 days after quarter end, the
# annual report 90 days after year end. (month, day) from which each is safely out,
# with the KIS period code (0 = Q1, 1 = half, 2 = Q3, 3 = annual).
_FILING_SCHEDULE: tuple[tuple[int, int, str], ...] = (
    (4, 1, "3"),  # previous year's annual
    (5, 16, "0"),
    (8, 15, "1"),
    (11, 15, "2"),
)
_ANNUAL = "3"
_Q3 = "2"


def latest_fiscal_period(base: date) -> tuple[str, str]:
    """(fiscal year, KIS period code) of the newest report every company has filed."""
    year, code = base.year - 1, _Q3  # Jan–Mar: last year's Q3 is the newest certain one
    for month, day, period in _FILING_SCHEDULE:
        if base >= date(base.year, month, day):
            year = base.year - 1 if period == _ANNUAL else base.year
            code = period
    return str(year), code


@cache
def _samples() -> dict[str, dict[str, Any]]:
    data: dict[str, dict[str, Any]] = json.loads(
        SAMPLES_PATH.read_text(encoding="utf-8")
    )
    for key, patch in SAMPLE_PATCHES.items():
        data[key] = {**data.get(key, {}), **patch}
    return data


def _is_start(name: str) -> bool:
    return bool(_START_TOKENS & set(name.lower().split("_")))


def _sample_dates(sample: Mapping[str, Any]) -> dict[str, date]:
    out: dict[str, date] = {}
    for name, value in sample.items():
        if isinstance(value, str) and _DATE_VALUE.fullmatch(value):
            try:
                out[name] = datetime.strptime(value, _YMD).date()
            except ValueError:  # 8 digits that are not a calendar date
                continue
    return out


def _is_forward(key: str) -> bool:
    return key.startswith(FORWARD_RANGE_PREFIXES)


def date_plan(key: str, sample: Mapping[str, Any], base: date) -> dict[str, str]:
    """New values for the sample's date fields.

    A lone date field asks for that day, so it gets `base`. A start/end pair keeps the
    sample's span (clamped): ending on `base`, or centred on it for scheduled events.
    """
    dates = _sample_dates(sample)
    starts = [d for n, d in dates.items() if _is_start(n)]
    ends = [d for n, d in dates.items() if not _is_start(n)]
    if not (starts and ends):
        return {n: base.strftime(_YMD) for n in dates}
    span = timedelta(days=min(max((max(ends) - min(starts)).days, DATE_LOOKBACK_DAYS),
                              MAX_SPAN_DAYS))  # fmt: skip
    end = base + span if _is_forward(key) else base
    start = base - span
    return {n: (start if _is_start(n) else end).strftime(_YMD) for n in dates}


def _arguments(
    key: str, overrides: Mapping[str, Any], base: date | None
) -> dict[str, Any]:
    spec = SPECS[key]
    sample = _samples().get(key, {})
    dated = date_plan(key, sample, base) if base is not None else {}
    if base is not None and key in FISCAL_PERIOD_KEYS:
        fiscal_year, period = latest_fiscal_period(base)
        dated.update({_FISCAL_YEAR_FIELD: fiscal_year, _FISCAL_PERIOD_FIELD: period})
    args: dict[str, Any] = {}
    for p in spec["params"]:
        name = p["name"]
        if name in _HARNESS_ARGS or name not in spec["param_keys"]:
            continue
        default = p["default"] if p["default"] is not None else ""
        args[name] = dated.get(name, sample.get(name, default))
    args.update(overrides)
    return args


def build_request(
    key: str, overrides: Mapping[str, Any], base: date | None = None
) -> dict[str, Any]:
    """Request dict keyed by the exact KIS field names (case as the catalog defines)."""
    spec = SPECS[key]  # KeyError for unknown APIs is intended
    keys: dict[str, str] = spec["param_keys"]
    req = {keys[n]: v for n, v in _arguments(key, overrides, base).items() if n in keys}
    req.update(EXTRA_FIELDS.get(key, {}))
    return req
