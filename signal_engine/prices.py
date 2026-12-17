"""Split/rights-adjusted OHLCV from daily_stock_prices.

daily_stock_prices stores raw prices, but KIS's prdy_vrss (change vs previous close) is
measured against the *adjusted* previous close. So on an event day
    r_t = (close_t - prdy_vrss_t) / close_{t-1}
is the adjustment ratio (1/50 on 005930 2018-05-04). Every earlier price is multiplied
by the product of later ratios (backward adjustment), so the latest prices equal what
trades today.

Event detection. Since KIS daily prices switched to the KRX+NXT feed (2025-03),
prdy_vrss disagrees with the stored closes by 1-10% on many ordinary days, so r_t alone
cannot be trusted. A day is an event only when the move is impossible as trading:
- consecutive sessions: raw close-to-close change outside the daily price limit;
- across a data hole: KIS's adjusted previous close vs our last stored close outside
  the limit compounded over the missing sessions (prdy_vrss spans only the last one).
Minor rights-issue adjustments inside the limit are therefore not detected. Across a
hole the ratio also absorbs the missing sessions' real move, so that hole's return is
lost (ret_1d is NaN there anyway). Stocks only: leveraged ETPs trade within ±60%.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import bindparam, text
from sqlalchemy.engine import Connection

from db_utils import db_info
from signal_engine.trading_calendar import TradingCalendar

PRICE_COLUMNS = ("open", "high", "low", "close")
OUTPUT_COLUMNS = (
    *(f"adj_{c}" for c in PRICE_COLUMNS),
    "adj_volume",
    "adj_factor",
    "gap_before",
    "traded",
    "ret_1d",
)
# KRX daily price limit, widened on 2015-06-15.
_LIMIT_OLD, _LIMIT_NEW = 0.15, 0.30
_LIMIT_CHANGE_DAY = np.datetime64("2015-06-15", "D")
# Rounding slack on the limit itself (limit prices are tick-rounded).
_LIMIT_SLACK = 0.005


def _session_positions(cal: TradingCalendar, dates: pd.Series) -> np.ndarray:
    days = np.array(cal.days, dtype="datetime64[D]")
    values = pd.to_datetime(dates).to_numpy(dtype="datetime64[D]")
    return np.searchsorted(days, values, side="right") - 1


def _outside(x: np.ndarray, lim: np.ndarray, power: np.ndarray) -> np.ndarray:
    return (x < (1 - lim) ** power) | (x > (1 + lim) ** power)


def _ratios(g: pd.DataFrame, cal: TradingCalendar) -> tuple[np.ndarray, np.ndarray]:
    """(adjustment ratio applied at each row, gap-before flag) for one sorted stock."""
    n = len(g)
    ratio, gap = np.ones(n), np.zeros(n, dtype=bool)
    if n < 2:
        return ratio, gap
    close = g["close"].to_numpy(dtype="float64")
    vrss = np.asarray(pd.to_numeric(g["prdy_vrss"], errors="coerce"), dtype="float64")
    dates = pd.to_datetime(g["trade_date"]).to_numpy(dtype="datetime64[D]")
    positions = _session_positions(cal, pd.Series(g["trade_date"]))
    sessions = np.maximum(np.diff(positions), 1)
    prev, cur = close[:-1], close[1:]
    lim = np.where(dates[1:] < _LIMIT_CHANGE_DAY, _LIMIT_OLD, _LIMIT_NEW) + _LIMIT_SLACK
    with np.errstate(divide="ignore", invalid="ignore"):
        raw_change = cur / prev
        kis_ratio = (cur - vrss[1:]) / prev
    has_kis = np.isfinite(kis_ratio) & (kis_ratio > 0)
    across_hole = sessions > 1
    event = np.where(
        across_hole & has_kis,
        _outside(kis_ratio, lim, sessions - 1),
        _outside(raw_change, lim, sessions),
    )
    value = np.where(has_kis, kis_ratio, raw_change)
    # A zero/NaN close must not poison every earlier price through the cumprod.
    usable = (prev > 0) & (cur > 0) & np.isfinite(value) & (value > 0)
    ratio[1:] = np.where(event & usable, value, 1.0)
    gap[1:] = across_hole
    return ratio, gap


def _adjust_one(g: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    g = g.sort_values("trade_date").reset_index(drop=True)
    ratio, gap = _ratios(g, cal)
    # factor_t = product of ratios strictly after t.
    factor = np.append(np.cumprod(ratio[::-1])[::-1][1:], 1.0)
    out = g.copy()
    for col in PRICE_COLUMNS:
        price = g[col].astype("float64")
        out[f"adj_{col}"] = price.where(price > 0) * factor
    out["adj_volume"] = g["volume"].astype("float64") / factor
    out["adj_factor"] = factor
    out["gap_before"] = gap
    out["traded"] = g["volume"].fillna(0).astype("int64") > 0
    # Row-to-row on adjusted closes (what labels use); undefined across a hole,
    # where it would span several sessions.
    ret = out["adj_close"].pct_change(fill_method=None)
    out["ret_1d"] = ret.where(~out["gap_before"])
    return out


def adjust_prices(df: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    """Per-stock backward adjustment of raw rows (short_code, trade_date, OHLC,
    volume, prdy_vrss). `cal` must start on or before the earliest row."""
    parts = [_adjust_one(g, cal) for _, g in df.groupby("short_code", sort=False)]
    if parts:
        return pd.concat(parts, ignore_index=True)
    return df.reindex(columns=[*df.columns, *OUTPUT_COLUMNS])


def load_calendar(conn: Connection, start: date) -> TradingCalendar:
    rows = conn.execute(text(db_info.SELECT_TRADING_DAY_COUNTS), {"start": start})
    return TradingCalendar.from_counts({r[0]: int(r[1]) for r in rows})


def load_raw_prices(
    conn: Connection, codes: Sequence[str], start: date, end: date
) -> pd.DataFrame:
    sql = text(db_info.SELECT_SIGNAL_RAW_PRICES).bindparams(
        bindparam("codes", expanding=True)
    )
    params = {"codes": list(codes), "start": start, "end": end}
    result = conn.execute(sql, params)
    return pd.DataFrame(result.fetchall(), columns=pd.Index(list(result.keys())))
