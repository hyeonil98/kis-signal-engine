"""What the KIS data batch collects, and how fast.

Adding an API is meant to be one entry here: typed tables exist only for the
high-volume per-stock series; everything else lands in tb_kis_snapshot as JSON.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta

# ── Throttling / robustness ───────────────────────────────────────────────
# KIS allows 20 req/s per app key, shared with live bots and other batches; the
# limiter is per process, so leave headroom for them.
KIS_EVENING_RATE = 12.0
KIS_WEEKEND_RATE = 15.0
# The investor API returns ~30 days per call; re-upserting the newest N rows absorbs
# the 20:10/20:40 revisions and T+1/T+2 disclosures without extra calls.
TRAILING_UPSERT_DAYS = 5
MAX_TRAILING_DAYS = 30
MAX_RETRIES = 3
BACKOFF_BASE_SEC = 0.5
# EGW00201 = per-second limit exceeded; OPSQ0008 was retried by the earlier probe.
RETRYABLE_MSG_CODES = frozenset({"EGW00201", "OPSQ0008"})
# Stop instead of burning thousands of calls when the token or DB is broken.
MAX_CONSECUTIVE_FAILURES = 50
MAX_FAIL_RATIO = 0.05
# Also stop when failures dominate a recent window even if successes are interleaved
# (e.g. a rate-limit storm), so one bad night does not cost thousands of retries.
ROLLING_WINDOW = 200
ROLLING_MAX_FAIL_RATIO = 0.5
DB_CHUNK = 500

# ── Per-stock typed series ────────────────────────────────────────────────
STOCK_API_KEY = "investor_trade_by_stock_daily"
MARKET_DIV_STOCK = "J"

# Net-buy quantity/amount per investor type plus foreign gross flows. Price columns
# are omitted on purpose: daily_stock_prices already stores them.
INVESTOR_COLUMNS: tuple[str, ...] = (
    "frgn_ntby_qty", "frgn_reg_ntby_qty", "frgn_nreg_ntby_qty", "prsn_ntby_qty",
    "orgn_ntby_qty", "scrt_ntby_qty", "ivtr_ntby_qty", "pe_fund_ntby_vol",
    "bank_ntby_qty", "insu_ntby_qty", "mrbn_ntby_qty", "fund_ntby_qty",
    "etc_ntby_qty", "etc_corp_ntby_vol", "etc_orgt_ntby_vol",
    "frgn_ntby_tr_pbmn", "frgn_reg_ntby_pbmn", "frgn_nreg_ntby_pbmn", "prsn_ntby_tr_pbmn",
    "orgn_ntby_tr_pbmn", "scrt_ntby_tr_pbmn", "ivtr_ntby_tr_pbmn", "pe_fund_ntby_tr_pbmn",
    "bank_ntby_tr_pbmn", "insu_ntby_tr_pbmn", "mrbn_ntby_tr_pbmn", "fund_ntby_tr_pbmn",
    "etc_ntby_tr_pbmn", "etc_corp_ntby_tr_pbmn", "etc_orgt_ntby_tr_pbmn",
    "frgn_seln_vol", "frgn_shnu_vol", "frgn_seln_tr_pbmn", "frgn_shnu_tr_pbmn",
)  # fmt: skip


def investor_params(short_code: str, base: date) -> dict[str, str]:
    return {
        "fid_cond_mrkt_div_code": MARKET_DIV_STOCK,
        "fid_input_iscd": short_code,
        "fid_input_date_1": base.strftime("%Y%m%d"),
        "fid_org_adj_prc": "",
        "fid_etc_cls_code": "",
    }


# ── Market-wide snapshots (generic JSON sink) ─────────────────────────────
ParamBuilder = Callable[[date], Mapping[str, str]]


@dataclass(frozen=True)
class MarketJob:
    """One call per run; each dated row of `output_key` becomes one snapshot row."""

    api_key: str
    variant: str
    params: ParamBuilder
    output_key: str = "output"
    pkg: str = "domestic"
    tags: tuple[str, ...] = field(default=())


def _ymd(d: date) -> str:
    return d.strftime("%Y%m%d")


def _market_investor(sector: str, market: str) -> ParamBuilder:
    def build(d: date) -> Mapping[str, str]:
        return {
            "fid_cond_mrkt_div_code": "U",
            "fid_input_iscd": sector,
            "fid_input_date_1": _ymd(d),
            "fid_input_iscd_1": market,
            "fid_input_date_2": _ymd(d),
            "fid_input_iscd_2": sector,
        }

    return build


# The API honours the date range (one row per day), so ask for a window to pick up
# late revisions just like the trailing re-upsert of the investor series.
PROGRAM_TRADE_LOOKBACK_DAYS = 10


def _program_trade(market: str) -> ParamBuilder:
    def build(d: date) -> Mapping[str, str]:
        return {
            "fid_cond_mrkt_div_code": MARKET_DIV_STOCK,
            "fid_mrkt_cls_code": market,
            "fid_input_date_1": _ymd(d - timedelta(days=PROGRAM_TRADE_LOOKBACK_DAYS)),
            "fid_input_date_2": _ymd(d),
        }

    return build


MARKET_JOBS: tuple[MarketJob, ...] = (
    MarketJob("inquire_investor_daily_by_market", "KSP", _market_investor("0001", "KSP")),
    MarketJob("inquire_investor_daily_by_market", "KSQ", _market_investor("1001", "KSQ")),
    MarketJob("comp_program_trade_daily", "K", _program_trade("K")),
    MarketJob("comp_program_trade_daily", "Q", _program_trade("Q")),
)
