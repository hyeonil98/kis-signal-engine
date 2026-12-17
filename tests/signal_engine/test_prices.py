"""Split/rights adjustment from the raw closes and KIS's adjusted prdy_vrss."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
import pytest

from signal_engine.prices import adjust_prices
from signal_engine.trading_calendar import TradingCalendar

# 005930's 50:1 split, as stored in daily_stock_prices (raw prices; prdy_vrss adjusted).
SPLIT = [
    (date(2018, 4, 26), 2607000, 87000, 360931),
    (date(2018, 4, 27), 2650000, 43000, 606216),
    (date(2018, 4, 30), 2650000, 0, 0),
    (date(2018, 5, 2), 2650000, 0, 0),
    (date(2018, 5, 3), 2650000, 0, 0),
    (date(2018, 5, 4), 51900, -1100, 39565391),
]


def _frame(
    rows: list[tuple[date, int, int, int]], code: str = "005930"
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "short_code": code,
            "trade_date": [r[0] for r in rows],
            "open": [r[1] for r in rows],
            "high": [r[1] for r in rows],
            "low": [r[1] for r in rows],
            "close": [r[1] for r in rows],
            "volume": [r[3] for r in rows],
            "prdy_vrss": [r[2] for r in rows],
        }
    )


def _cal(rows: list[tuple[date, int, int, int]]) -> TradingCalendar:
    return TradingCalendar([r[0] for r in rows])


def test_split_is_adjusted_backwards() -> None:
    out = adjust_prices(_frame(SPLIT), _cal(SPLIT)).set_index("trade_date")
    assert out.loc[date(2018, 5, 3), "adj_close"] == pytest.approx(53000)
    assert out.loc[date(2018, 4, 27), "adj_close"] == pytest.approx(53000)
    assert (
        out.loc[date(2018, 5, 4), "adj_close"] == 51900
    )  # latest prices are untouched
    assert out.loc[date(2018, 4, 27), "adj_volume"] == pytest.approx(606216 * 50)


def test_daily_return_is_continuous_across_the_split() -> None:
    out = adjust_prices(_frame(SPLIT), _cal(SPLIT)).set_index("trade_date")
    assert out.loc[date(2018, 5, 4), "ret_1d"] == pytest.approx(51900 / 53000 - 1)
    assert out["ret_1d"].abs().max() < 0.05


def test_halted_days_are_flagged_not_traded() -> None:
    out = adjust_prices(_frame(SPLIT), _cal(SPLIT)).set_index("trade_date")
    assert not out.loc[date(2018, 5, 2), "traded"]
    assert out.loc[date(2018, 5, 4), "traded"]


def test_missing_previous_day_keeps_moves_but_catches_splits() -> None:
    days = [date(2026, 1, d) for d in (5, 6, 7, 8)]
    cal = TradingCalendar(days)
    # 01-06 missing for this stock; 01-07 prdy_vrss is vs the (unseen) 01-06 close.
    normal = [(days[0], 1000, 0, 10), (days[2], 1100, 50, 10), (days[3], 1100, 0, 10)]
    out = adjust_prices(_frame(normal, "000660"), cal).set_index("trade_date")
    assert (
        out.loc[days[0], "adj_close"] == 1000
    )  # ordinary move across the hole: no factor
    assert out.loc[days[2], "gap_before"]
    assert pd.isna(out.loc[days[2], "ret_1d"])  # would span two sessions
    split = [(days[0], 100000, 0, 10), (days[2], 2100, 100, 10), (days[3], 2100, 0, 10)]
    out = adjust_prices(_frame(split, "000660"), cal).set_index("trade_date")
    assert out.loc[days[0], "adj_close"] == pytest.approx(2000)  # 50:1 during the hole


def test_stocks_are_adjusted_independently() -> None:
    other = [(r[0], 10000, 0, 5) for r in SPLIT]
    df = pd.concat([_frame(SPLIT), _frame(other, "000020")])
    out = adjust_prices(df, _cal(SPLIT))
    assert (out[out.short_code == "000020"]["adj_close"] == 10000).all()


def test_nxt_era_prdy_vrss_noise_is_not_an_event() -> None:
    # 005930 2025-03-24/25: close 60800 -> 59800 but prdy_vrss -700 (base 60500).
    rows = [(date(2025, 3, 24), 60800, -900, 1), (date(2025, 3, 25), 59800, -700, 1)]
    out = adjust_prices(_frame(rows), _cal(rows))
    assert list(out["adj_close"]) == [60800, 59800]


def test_pre_2015_limit_is_fifteen_percent() -> None:
    # A 20% drop was impossible under the old ±15% limit: a bonus issue, adjust it.
    rows = [(date(2014, 3, 3), 10000, 0, 1), (date(2014, 3, 4), 8000, -100, 1)]
    out = adjust_prices(_frame(rows), _cal(rows))
    assert out["adj_close"].iloc[0] == pytest.approx(8100)
    # The same drop after 2015-06-15 is a tradable limit-down move.
    rows = [(date(2016, 3, 3), 10000, 0, 1), (date(2016, 3, 4), 8000, -2000, 1)]
    assert adjust_prices(_frame(rows), _cal(rows))["adj_close"].iloc[0] == 10000


def test_split_across_a_missing_day_is_caught_via_prdy_vrss() -> None:
    days = [date(2026, 1, d) for d in (5, 6, 7)]
    rows = [(days[0], 10000, 0, 1), (days[2], 5100, 100, 1)]  # 01-06 missing; 2:1 split
    out = adjust_prices(_frame(rows), TradingCalendar(days))
    assert out["adj_close"].iloc[0] == pytest.approx(5000)


def test_zero_or_missing_close_does_not_poison_history() -> None:
    rows = [
        (SPLIT[0][0], 1000, 0, 1),
        (SPLIT[1][0], 0, 0, 0),
        (SPLIT[2][0], 1000, 0, 1),
    ]
    out = adjust_prices(_frame(rows), _cal(SPLIT))
    assert out["adj_close"].iloc[0] == 1000
    assert pd.isna(out["adj_close"].iloc[1])
    assert np.isfinite(out["adj_volume"]).all()


def test_several_events_compound() -> None:
    days = [date(2026, 1, d) for d in (5, 6, 7)]
    rows = [(days[0], 100000, 0, 1), (days[1], 50000, 0, 1), (days[2], 5000, 0, 1)]
    out = adjust_prices(_frame(rows), TradingCalendar(days))
    assert list(out["adj_close"]) == pytest.approx([5000, 5000, 5000])


def test_empty_input_keeps_output_schema() -> None:
    from signal_engine.prices import OUTPUT_COLUMNS

    out = adjust_prices(_frame(SPLIT).iloc[0:0], _cal(SPLIT))
    assert set(OUTPUT_COLUMNS) <= set(out.columns)


def test_missing_prdy_vrss_on_an_event_adjusts_the_whole_jump() -> None:
    rows = [(SPLIT[0][0], 100000, 0, 1), (SPLIT[1][0], 2000, 0, 1)]
    df = _frame(rows)
    df["prdy_vrss"] = [None, None]
    out = adjust_prices(df, _cal(SPLIT))
    assert out["adj_close"].iloc[0] == pytest.approx(2000)


def test_null_prdy_vrss_on_an_ordinary_day_is_no_adjustment() -> None:
    rows = [(SPLIT[0][0], 1000, 0, 1), (SPLIT[1][0], 1010, 0, 1)]
    df = _frame(rows)
    df["prdy_vrss"] = [None, None]
    out = adjust_prices(df, _cal(SPLIT))
    assert list(out["adj_close"]) == [1000, 1010]


def test_loader_sql_binds_and_columns() -> None:
    from sqlalchemy import text

    from db_utils import db_info
    from signal_engine.prices import PRICE_COLUMNS

    sql = db_info.SELECT_SIGNAL_RAW_PRICES
    assert set(text(sql).compile().params) == {"codes", "start", "end"}
    for col in (*PRICE_COLUMNS, "volume", "prdy_vrss", "trade_date", "short_code"):
        assert col in sql
    assert set(text(db_info.SELECT_TRADING_DAY_COUNTS).compile().params) == {"start"}
