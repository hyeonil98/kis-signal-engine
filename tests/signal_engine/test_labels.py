"""Labels: what a trade entered after the signal would really have earned."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from signal_engine.labels import LabelConfig, cross_sectional_labels, forward_returns
from tests.signal_engine.conftest import make_panel, panel_calendar

PANEL = make_panel(("005930", "000660"), n=60)
CAL = panel_calendar(PANEL)


def _one(code: str = "005930") -> pd.DataFrame:
    return pd.DataFrame(PANEL[PANEL.short_code == code]).reset_index(drop=True)


def test_next_open_entry_to_close_h_sessions_later() -> None:
    g = _one()
    r = forward_returns(g, CAL, LabelConfig(horizon=5))
    assert r.iloc[10] == pytest.approx(g.adj_close.iloc[15] / g.adj_open.iloc[11] - 1)


def test_close_entry_mode() -> None:
    g = _one()
    r = forward_returns(g, CAL, LabelConfig(horizon=1, entry="close"))
    assert r.iloc[10] == pytest.approx(g.adj_close.iloc[11] / g.adj_close.iloc[10] - 1)


def test_last_h_days_have_no_label() -> None:
    r = forward_returns(_one(), CAL, LabelConfig(horizon=5))
    assert r.iloc[-5:].isna().all() and r.iloc[-6:-5].notna().all()


def test_missing_or_halted_session_in_window_voids_label() -> None:
    g = _one()
    holed = pd.DataFrame(g.drop(index=13))
    r = forward_returns(holed, CAL, LabelConfig(horizon=5))
    assert r.loc[[8, 9, 10, 11, 12]].isna().all()  # windows covering session 13
    assert r.loc[[7, 14]].notna().all()
    halted = g.copy()
    halted.loc[20, "traded"] = False
    r = forward_returns(halted, CAL, LabelConfig(horizon=5))
    assert np.isnan(r.loc[16]) and not np.isnan(r.loc[20])


def test_limit_up_open_cannot_be_bought() -> None:
    g = _one()
    g.loc[11, "adj_open"] = g.loc[10, "adj_close"] * 1.30
    r = forward_returns(g, CAL, LabelConfig(horizon=5))
    assert np.isnan(r.loc[10])


def test_labels_ignore_future_beyond_the_exit() -> None:
    g = _one()
    full = forward_returns(g, CAL, LabelConfig(horizon=5))
    cut = forward_returns(pd.DataFrame(g.iloc[:31]), CAL, LabelConfig(horizon=5))
    pd.testing.assert_series_equal(cut.iloc[:26], full.iloc[:26])


def test_cross_sectional_labels_are_per_day_and_universe_only() -> None:
    dates = pd.Series(["d1"] * 4 + ["d2"] * 4)
    ret = pd.Series([0.01, 0.02, 0.03, 0.50, -0.1, 0.0, 0.1, 0.2])
    uni = pd.Series([True, True, True, False, True, True, True, True])
    out = cross_sectional_labels(ret, dates, uni)
    assert out.excess_ret.iloc[1] == pytest.approx(0.0)  # median of d1 universe = 0.02
    assert np.isnan(out.label.iloc[3])  # outside the universe
    assert out.label.iloc[:3].mean() == pytest.approx(0.0, abs=1e-6)
    assert list(out.label.iloc[4:].rank()) == [1, 2, 3, 4]


def test_open_exit_gives_open_to_open_return() -> None:
    g = _one()
    r = forward_returns(g, CAL, LabelConfig(horizon=1, exit="open"))
    assert r.iloc[10] == pytest.approx(g.adj_open.iloc[12] / g.adj_open.iloc[11] - 1)
    assert r.iloc[-2:].isna().all()
    with pytest.raises(ValueError):
        forward_returns(g, CAL, LabelConfig(entry="close", exit="open"))
