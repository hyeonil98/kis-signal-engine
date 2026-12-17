"""Synthetic adjusted-price panels for signal_engine tests."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from signal_engine.trading_calendar import TradingCalendar


def weekdays(n: int, start: date = date(2024, 1, 1)) -> list[date]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def make_panel(
    codes: tuple[str, ...] = ("005930", "000660"), n: int = 300
) -> pd.DataFrame:
    """Random-walk adjusted panel with the columns adjust_prices produces."""
    rng = np.random.default_rng(7)
    days = weekdays(n)
    frames = []
    for k, code in enumerate(codes):
        ret = rng.normal(0.0005, 0.02, n)
        close = 10000 * (1 + k) * np.cumprod(1 + ret)
        open_ = close * (1 + rng.normal(0, 0.005, n))
        high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.01, n)))
        low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.01, n)))
        volume = rng.integers(100_000, 1_000_000, n).astype(float)
        frames.append(
            pd.DataFrame(
                {
                    "short_code": code,
                    "trade_date": days,
                    "adj_open": open_,
                    "adj_high": high,
                    "adj_low": low,
                    "adj_close": close,
                    "adj_volume": volume,
                    "close": close,
                    "value": close * volume,
                    "traded": True,
                    "gap_before": False,
                    "ret_1d": pd.Series(close).pct_change().to_numpy(),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def panel_calendar(panel: pd.DataFrame) -> TradingCalendar:
    return TradingCalendar(panel["trade_date"].unique())


def first_dates(panel: pd.DataFrame) -> dict[str, date]:
    return panel.groupby("short_code")["trade_date"].min().to_dict()
