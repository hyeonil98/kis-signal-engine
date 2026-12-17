"""Price/volume features from adjusted OHLCV, computed per stock with trailing windows.

Only ratios and returns: price *levels* (SMA values, band edges) are non-stationary
and were a weakness of ml_trading. Cross-sectional ranking happens in dataset assembly.

Windows count trading sessions: each stock is reindexed onto the calendar first, so a
missing day (000660) is a flat, untraded session rather than a silently longer window.
EWM features depend on where loading starts; load at least MIN_HISTORY_SESSIONS before
the first day you use, identically in training and live scoring.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from signal_engine.trading_calendar import TradingCalendar

RETURN_WINDOWS = (1, 5, 20, 60, 120)
MA_WINDOWS = (5, 20, 60, 120)
YEAR = 250  # sessions in a year
QUARTER = 60
MONTH = 20
WEEK = 5
# EWM memory (13/14)^500 ~ 1e-16: values no longer depend on the load start.
MIN_HISTORY_SESSIONS = 2 * YEAR
# Liquidity windows tolerate a few halted (zero-value) sessions.
VALUE_MIN_PERIODS = 15
FEATURE_DTYPE = "float32"  # 4M rows x 25 features: halves memory vs float64
RSI_WINDOW = ATR_WINDOW = 14
BB_WINDOW = 20
BB_WIDTH = 2.0
MACD_FAST, MACD_SLOW = 12, 26
AMIHUD_SCALE = 1e9  # |return| per 1bn KRW traded

FEATURE_NAMES: tuple[str, ...] = (
    *(f"ret_{n}" for n in RETURN_WINDOWS),
    "mom_12_1",
    "dist_52w_high",
    "vol_20",
    "vol_60",
    "atr_ratio_14",
    "gap",
    "intraday",
    "max_ret_20",
    "value_z_20",
    "vol_ratio_5_20",
    "amihud_20",
    *(f"ma_gap_{n}" for n in MA_WINDOWS),
    "rsi_14",
    "bb_pos_20",
    "macd_norm",
)


def _rsi(close: pd.Series, n: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rsi = pd.Series(100 - 100 / (1 + gain / loss.replace(0, np.nan)), index=close.index)
    # No down day in the window: RSI is 100 by definition, not undefined.
    return rsi.mask((loss == 0) & (gain > 0), 100.0)


def _returns_and_trend(g: pd.DataFrame) -> dict[str, pd.Series]:
    close = pd.Series(g["adj_close"])
    out = {f"ret_{n}": close / close.shift(n) - 1 for n in RETURN_WINDOWS}
    out["mom_12_1"] = close.shift(MONTH) / close.shift(YEAR) - 1
    out["dist_52w_high"] = (
        close / g["adj_high"].rolling(YEAR, min_periods=YEAR).max() - 1
    )
    for n in MA_WINDOWS:
        out[f"ma_gap_{n}"] = close / close.rolling(n, min_periods=n).mean() - 1
    mid = close.rolling(BB_WINDOW, min_periods=BB_WINDOW).mean()
    std = close.rolling(BB_WINDOW, min_periods=BB_WINDOW).std()
    out["bb_pos_20"] = (close - mid) / (BB_WIDTH * std)
    fast = close.ewm(span=MACD_FAST, adjust=False, min_periods=MACD_SLOW).mean()
    slow = close.ewm(span=MACD_SLOW, adjust=False, min_periods=MACD_SLOW).mean()
    out["macd_norm"] = (fast - slow) / close
    out["rsi_14"] = _rsi(close, RSI_WINDOW)
    return out


def _risk_and_liquidity(g: pd.DataFrame) -> dict[str, pd.Series]:
    close, ret = g["adj_close"], g["adj_close"].pct_change(fill_method=None)
    prev = close.shift(1)
    true_range = pd.concat(
        [
            g["adj_high"] - g["adj_low"],
            (g["adj_high"] - prev).abs(),
            (g["adj_low"] - prev).abs(),
        ],
        axis=1,
    ).max(axis=1)
    value = g["value"].where(g["value"] > 0)
    log_value = pd.Series(np.log(value), index=g.index)
    vol = g["adj_volume"]
    return {
        "vol_20": ret.rolling(MONTH, min_periods=MONTH).std(),
        "vol_60": ret.rolling(QUARTER, min_periods=QUARTER).std(),
        "atr_ratio_14": true_range.rolling(ATR_WINDOW, min_periods=ATR_WINDOW).mean()
        / close,
        "gap": g["adj_open"] / prev - 1,
        "intraday": close / g["adj_open"] - 1,
        "max_ret_20": ret.rolling(MONTH, min_periods=MONTH).max(),
        "value_z_20": (log_value - log_value.rolling(MONTH, VALUE_MIN_PERIODS).mean())
        / log_value.rolling(MONTH, VALUE_MIN_PERIODS).std(),
        "vol_ratio_5_20": vol.rolling(WEEK, min_periods=WEEK).mean()
        / vol.rolling(MONTH, min_periods=MONTH).mean(),
        "amihud_20": (ret.abs() / value * AMIHUD_SCALE)
        .rolling(MONTH, VALUE_MIN_PERIODS)
        .mean(),
    }


def _on_calendar(g: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    """The stock's rows on every session of its span; holes are flat, untraded days."""
    g = g.sort_values("trade_date").set_index("trade_date")
    days = [d for d in cal.days if g.index[0] <= d <= g.index[-1]]
    full = g.reindex(pd.Index(days, name="trade_date"))
    full["adj_close"] = full["adj_close"].ffill()
    for col in ("adj_open", "adj_high", "adj_low"):
        full[col] = full[col].fillna(full["adj_close"])
    full[["adj_volume", "value"]] = full[["adj_volume", "value"]].fillna(0.0)
    return full.reset_index()


def _one_stock(g: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    full = _on_calendar(g, cal)
    cols = {**_returns_and_trend(full), **_risk_and_liquidity(full)}
    feats = pd.DataFrame(cols, index=full.index)[list(FEATURE_NAMES)]
    feats = feats.astype(FEATURE_DTYPE)
    feats["trade_date"] = full["trade_date"]
    # Back to the stock's own rows, keeping their original panel index.
    keyed = pd.DataFrame(g[["short_code", "trade_date"]])
    keyed["_pos"] = keyed.index
    return keyed.merge(feats, on="trade_date", how="left").set_index("_pos")


def price_features(panel: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    """One row per input row (same order); NaN until each window has enough history."""
    if not panel.index.is_unique:
        raise ValueError("panel index must be unique (concat with ignore_index)")
    parts = [_one_stock(g, cal) for _, g in panel.groupby("short_code", sort=False)]
    out = pd.concat(parts).reindex(panel.index)
    cols = ["short_code", "trade_date", *FEATURE_NAMES]
    return pd.DataFrame(out[cols]).reset_index(drop=True)
