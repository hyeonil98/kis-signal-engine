"""Walk-forward purge rules and evaluation metrics."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
import pytest

from signal_engine.metrics import (
    buffered_book,
    daily_rank_ic,
    newey_west_t,
    round_trip_cost,
    sell_tax,
    summarize_ic,
    top_n_returns,
)
from signal_engine.trading_calendar import TradingCalendar
from signal_engine.walkforward import monthly_folds
from tests.signal_engine.conftest import weekdays

CAL = TradingCalendar(weekdays(400, date(2024, 1, 1)))


def test_folds_purge_the_label_horizon() -> None:
    h = 5
    folds = monthly_folds(CAL, date(2024, 1, 1), date(2024, 9, 1), date(2025, 3, 31), h)
    assert folds
    for f in folds:
        # Last validation label exits (valid_end + h) strictly before the test starts.
        assert CAL.days_between(f.valid_end, f.test_start) == h + 1
        assert CAL.days_between(f.fit_end, f.valid_start) == h + 1
        assert f.fit_start <= f.fit_end < f.valid_start <= f.valid_end < f.test_start
        assert f.test_start <= f.test_end


def test_folds_tile_the_test_period_without_overlap() -> None:
    folds = monthly_folds(CAL, date(2024, 1, 1), date(2024, 9, 1), date(2025, 3, 31), 5)
    for a, b in zip(folds, folds[1:], strict=False):
        assert CAL.next_day(a.test_end) == b.test_start
    assert folds[0].test_start.month == 9 and folds[-1].test_end <= date(2025, 3, 31)


def test_folds_without_enough_training_are_skipped() -> None:
    folds = monthly_folds(CAL, date(2024, 1, 1), date(2024, 2, 1), date(2024, 6, 30), 5)
    assert all(f.fit_end >= date(2024, 1, 1) for f in folds)
    assert folds[0].test_start > date(2024, 2, 1)  # Feb lacks 60+12 sessions of history


def test_tax_schedule_and_cost() -> None:
    assert sell_tax(date(2020, 6, 1)) == 0.0025
    assert sell_tax(date(2025, 6, 1)) == 0.0015
    assert round_trip_cost(date(2026, 3, 1), slippage=0) == pytest.approx(0.0023)


def _scores(signal: float) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    rows = []
    for d in range(40):
        x = rng.normal(size=50)
        y = signal * x + rng.normal(size=50)
        rows += [
            {
                "trade_date": date(2025, 1, 1 + d % 28),
                "short_code": f"{i:06d}",
                "s": a,
                "r": b,
            }
            for i, (a, b) in enumerate(zip(x, y, strict=True))
        ]
    return pd.DataFrame(rows).drop_duplicates(["trade_date", "short_code"])


def test_rank_ic_detects_signal_and_noise() -> None:
    assert daily_rank_ic(_scores(1.0), "s", "r").mean() > 0.4
    assert abs(daily_rank_ic(_scores(0.0), "s", "r").mean()) < 0.1


def test_newey_west_matches_plain_t_without_lags() -> None:
    x = pd.Series(np.random.default_rng(1).normal(0.1, 1, 500))
    plain = x.mean() / (x.std(ddof=0) / np.sqrt(len(x)))
    assert newey_west_t(x, 0) == pytest.approx(plain)
    assert summarize_ic(x, 1).days == 500


def test_top_n_portfolio_and_turnover() -> None:
    df = pd.DataFrame(
        {
            "trade_date": [date(2025, 1, 2)] * 3 + [date(2025, 1, 3)] * 3,
            "short_code": ["a", "b", "c"] * 2,
            "s": [3, 2, 1, 1, 2, 3],
            "r": [0.03, 0.02, 0.01, 0.01, 0.02, 0.03],
        }
    )
    out = top_n_returns(df, "s", "r", n=1, slippage=0)
    assert list(out.gross) == pytest.approx([0.03, 0.03])
    assert list(out.turnover) == [1.0, 1.0]
    assert out.net.iloc[0] == pytest.approx(0.03 - round_trip_cost(date(2025, 1, 2), 0))


def test_buffered_book_keeps_names_inside_the_band() -> None:
    d1, d2 = date(2025, 1, 2), date(2025, 1, 3)
    df = pd.DataFrame(
        {
            "trade_date": [d1] * 4 + [d2] * 4,
            "short_code": ["a", "b", "c", "d"] * 2,
            "s": [4, 3, 2, 1, 2, 1, 4, 3],  # day 2: a falls to rank 3 of 4
            "r": [0.01, 0.02, 0.0, 0.0, 0.01, 0.02, 0.03, 0.04],
        }
    )
    tight = buffered_book(df, "s", "r", n=2, keep_rank=2, slippage=0)
    loose = buffered_book(df, "s", "r", n=2, keep_rank=3, slippage=0)
    assert list(tight.turnover) == [1.0, 1.0]  # a, b both dropped for c, d
    assert list(loose.turnover) == [1.0, 0.5]  # a kept (rank 2 < 3), b replaced by c
    assert loose.gross.iloc[1] == pytest.approx((0.01 + 0.03) / 2)
    cost = round_trip_cost(d2, 0)
    assert loose.net.iloc[1] == pytest.approx(0.02 - 0.5 * cost)
    with pytest.raises(ValueError):
        buffered_book(df, "s", "r", n=3, keep_rank=2)
