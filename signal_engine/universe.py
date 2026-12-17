"""Point-in-time investable universe: every condition uses data up to day T only.

Selecting stocks by their full-history row count (as ml_trading did) uses the future
and favours survivors; here a stock enters on the first day it qualifies.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from db_utils import db_info
from signal_engine.trading_calendar import TradingCalendar

# Six digits ending in 0 = common share (5/7/9 = preferred; letters = new ETP codes).
COMMON_CODE_PATTERN = r"\d{5}0"


@dataclass(frozen=True)
class UniverseConfig:
    min_price: float = 1_000  # raw KRW: sub-1,000 stocks trade in wide ticks
    min_age: int = 120  # sessions since the first price row in the DB (IPO effects)
    adv_window: int = 20
    min_adv: float = 1e9  # median daily traded value, KRW


def is_common_stock_code(code: str) -> bool:
    return bool(pd.Series([code]).str.fullmatch(COMMON_CODE_PATTERN).iloc[0])


def _listing_age(
    panel: pd.DataFrame, cal: TradingCalendar, first_dates: Mapping[str, date]
) -> np.ndarray:
    """Sessions since the stock's first DB row: independent of how much was loaded."""
    days = np.array(cal.days, dtype="datetime64[D]")
    first = pd.to_datetime(pd.Series(panel["short_code"]).map(dict(first_dates)))
    t = pd.to_datetime(panel["trade_date"]).to_numpy(dtype="datetime64[D]")
    t_pos = np.searchsorted(days, t, side="right")
    first_pos = np.searchsorted(
        days, first.to_numpy(dtype="datetime64[D]"), side="right"
    )
    return np.where(first.notna().to_numpy(), t_pos - first_pos, -1)


def universe_mask(
    panel: pd.DataFrame,
    excluded: Collection[str],
    cfg: UniverseConfig,
    cal: TradingCalendar,
    first_dates: Mapping[str, date],
) -> pd.Series:
    """Boolean Series aligned to `panel`, whatever its row order."""
    ordered = panel.sort_values(["short_code", "trade_date"])
    adv = ordered.groupby("short_code", sort=False)["value"].transform(
        lambda s: s.rolling(cfg.adv_window, min_periods=cfg.adv_window).median()
    )
    adv = pd.Series(adv).reindex(panel.index)
    codes = panel["short_code"].astype(str)
    return pd.Series(
        codes.str.fullmatch(COMMON_CODE_PATTERN)
        & ~codes.isin(list(excluded))
        & panel["traded"].astype(bool)
        & (panel["close"] >= cfg.min_price)
        & (_listing_age(panel, cal, first_dates) >= cfg.min_age)
        & (adv >= cfg.min_adv),
        index=panel.index,
        name="in_universe",
    )


def load_excluded_codes(conn: Connection) -> set[str]:
    """ETF/ETN/REIT/fund codes and SPACs from the (current-only) stock masters."""
    return {r[0] for r in conn.execute(text(db_info.SELECT_SIGNAL_EXCLUDED_CODES))}


def load_first_dates(conn: Connection) -> dict[str, date]:
    """First price row per stock (uk_stock_date makes this a loose index scan)."""
    return {r[0]: r[1] for r in conn.execute(text(db_info.SELECT_SIGNAL_FIRST_DATES))}
