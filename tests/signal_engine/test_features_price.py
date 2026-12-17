"""Price features: no lookahead (truncation invariance) and sane values."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from signal_engine.features_price import FEATURE_NAMES, price_features
from tests.signal_engine.conftest import make_panel, panel_calendar

CAL = panel_calendar(make_panel())


def test_every_declared_feature_is_produced() -> None:
    feats = price_features(make_panel(), CAL)
    assert list(feats.columns) == ["short_code", "trade_date", *FEATURE_NAMES]
    assert len(feats) == len(make_panel())


@pytest.mark.parametrize("cut", [130, 200, 299])
def test_features_at_t_do_not_change_when_future_rows_are_removed(cut: int) -> None:
    panel = make_panel()
    full = price_features(panel, CAL).set_index(["short_code", "trade_date"])
    day = panel.trade_date.iloc[cut]
    part = price_features(pd.DataFrame(panel[panel.trade_date <= day]), CAL).set_index(
        ["short_code", "trade_date"]
    )
    pd.testing.assert_frame_equal(
        part, full.loc[part.index], check_exact=False, rtol=1e-9
    )


def test_returns_match_definition() -> None:
    panel = make_panel(("005930",))
    f = price_features(panel, CAL)
    close = panel.adj_close
    assert f.ret_5.iloc[100] == pytest.approx(close.iloc[100] / close.iloc[95] - 1)
    assert f.mom_12_1.iloc[280] == pytest.approx(close.iloc[260] / close.iloc[30] - 1)


def test_features_are_scale_free() -> None:
    # Level columns (raw prices, SMA values) must not leak into features: doubling all
    # prices leaves every feature unchanged.
    panel = make_panel(("005930",))
    doubled = panel.copy()
    for c in ("adj_open", "adj_high", "adj_low", "adj_close", "close"):
        doubled[c] = doubled[c] * 2
    doubled["value"] = doubled["value"] * 2
    a, b = price_features(panel, CAL), price_features(doubled, CAL)
    cols = [c for c in FEATURE_NAMES if not c.startswith(("value_", "amihud"))]
    np.testing.assert_allclose(
        a[cols].to_numpy(), b[cols].to_numpy(), rtol=1e-9, equal_nan=True
    )


def test_stocks_do_not_bleed_into_each_other() -> None:
    panel = make_panel()
    alone = price_features(
        pd.DataFrame(panel[panel.short_code == "000660"]), CAL
    ).reset_index(drop=True)
    both = price_features(panel, CAL)
    pd.testing.assert_frame_equal(
        both[both.short_code == "000660"].reset_index(drop=True), alone
    )


def test_features_are_float32() -> None:
    feats = price_features(make_panel(), CAL)
    assert all(feats[c].dtype == np.float32 for c in FEATURE_NAMES)


def test_duplicate_index_is_rejected() -> None:
    panel = make_panel()
    with pytest.raises(ValueError):
        price_features(
            pd.concat([panel.iloc[:300], panel.iloc[300:].set_axis(range(300))]), CAL
        )


def test_shuffled_panel_gives_same_rows() -> None:
    panel = make_panel()
    shuffled = panel.sample(frac=1, random_state=1)
    a = price_features(panel, CAL).set_index(["short_code", "trade_date"])
    b = price_features(shuffled, CAL).set_index(["short_code", "trade_date"])
    pd.testing.assert_frame_equal(a.sort_index(), b.sort_index())


def test_missing_day_counts_as_a_session() -> None:
    panel = make_panel(("005930",))
    holed = pd.DataFrame(panel.drop(index=97))  # one day missing
    f = price_features(holed, CAL).set_index("trade_date")
    day = panel.trade_date.iloc[100]
    # ret_5 still spans 5 sessions: from the close 5 sessions before, not 6 rows before.
    expected = panel.adj_close.iloc[100] / panel.adj_close.iloc[95] - 1
    assert f.loc[day, "ret_5"] == pytest.approx(expected, rel=1e-5)


def test_dropping_old_history_beyond_warmup_does_not_change_values() -> None:
    from signal_engine.features_price import MIN_HISTORY_SESSIONS

    panel = make_panel(("005930",), n=MIN_HISTORY_SESSIONS + 200)
    cal = panel_calendar(panel)
    full = price_features(panel, cal)
    late = pd.DataFrame(panel.iloc[150:])
    part = price_features(late, cal)
    a = full.iloc[-1][list(FEATURE_NAMES)].to_numpy(dtype=float)
    b = part.iloc[-1][list(FEATURE_NAMES)].to_numpy(dtype=float)
    np.testing.assert_allclose(a, b, rtol=1e-5)


def test_rsi_is_100_without_down_days() -> None:
    panel = make_panel(("005930",), n=40)
    panel["adj_close"] = np.linspace(100, 200, 40)
    f = price_features(panel, panel_calendar(panel))
    assert f.rsi_14.iloc[-1] == pytest.approx(100.0)
