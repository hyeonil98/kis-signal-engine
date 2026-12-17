"""Point-in-time investable universe."""

from __future__ import annotations

import pandas as pd

from signal_engine.universe import UniverseConfig, is_common_stock_code, universe_mask
from tests.signal_engine.conftest import first_dates, make_panel, panel_calendar

PANEL_SRC = make_panel(n=300)


def test_common_stock_codes_only() -> None:
    assert is_common_stock_code("005930")
    assert not is_common_stock_code("005935")  # preferred
    assert not is_common_stock_code("0193T0")  # new-style ETP code
    assert not is_common_stock_code("12345")


def test_excluded_and_preferred_codes_drop_out() -> None:
    panel = make_panel(("005930", "005935", "069500"))
    mask = universe_mask(
        panel,
        excluded={"069500"},
        cfg=UniverseConfig(min_age=0, min_adv=0),
        cal=panel_calendar(panel),
        first_dates=first_dates(panel),
    )
    assert set(panel[mask].short_code) == {"005930"}


def test_listing_age_counts_only_past_rows() -> None:
    panel = make_panel(("005930",), n=200)
    mask = universe_mask(
        panel,
        excluded=set(),
        cfg=UniverseConfig(min_age=120, min_adv=0),
        cal=panel_calendar(panel),
        first_dates=first_dates(panel),
    )
    first = panel[mask].trade_date.min()
    assert first == panel.trade_date.iloc[120]


def test_liquidity_uses_trailing_median_only() -> None:
    panel = make_panel(("005930",), n=60)
    cfg = UniverseConfig(min_age=0, min_adv=1e20)
    assert not universe_mask(
        panel, set(), cfg, panel_calendar(PANEL_SRC), first_dates(PANEL_SRC)
    ).any()
    # A huge value on the last day alone must not qualify that day (median of 20).
    panel.loc[panel.index[-1], "value"] = 1e30
    assert not universe_mask(
        panel, set(), cfg, panel_calendar(PANEL_SRC), first_dates(PANEL_SRC)
    ).iloc[-1]


def test_halted_and_penny_days_excluded() -> None:
    panel = make_panel(("005930",), n=40)
    panel.loc[25, "traded"] = False
    panel.loc[26, "close"] = 900
    mask = universe_mask(
        panel,
        set(),
        UniverseConfig(min_age=0, min_adv=0),
        panel_calendar(PANEL_SRC),
        first_dates(PANEL_SRC),
    )
    assert (
        not mask.iloc[25] and not mask.iloc[26] and mask.iloc[27]
    )  # after ADV warm-up


def test_mask_is_truncation_invariant() -> None:
    panel = make_panel(n=200)
    cfg = UniverseConfig(min_age=50, min_adv=1e9)
    full = universe_mask(
        panel, set(), cfg, panel_calendar(PANEL_SRC), first_dates(PANEL_SRC)
    )
    cut_day = panel.trade_date.iloc[150]
    cut = panel[panel.trade_date <= cut_day]
    pd.testing.assert_series_equal(
        universe_mask(
            pd.DataFrame(cut),
            set(),
            cfg,
            panel_calendar(PANEL_SRC),
            first_dates(PANEL_SRC),
        ),
        full[cut.index],
    )


def test_shuffled_panel_gives_same_mask() -> None:
    panel = make_panel(n=200)
    cfg = UniverseConfig(min_age=50, min_adv=1e9)
    cal, first = panel_calendar(panel), first_dates(panel)
    a = universe_mask(panel, set(), cfg, cal, first)
    shuffled = panel.sample(frac=1, random_state=3)
    b = universe_mask(shuffled, set(), cfg, cal, first)
    pd.testing.assert_series_equal(a, b.reindex(a.index))


def test_listing_age_ignores_where_loading_started() -> None:
    panel = make_panel(("005930",), n=200)
    cal, first = panel_calendar(panel), first_dates(panel)
    late = pd.DataFrame(panel.iloc[150:])
    cfg = UniverseConfig(min_age=120, min_adv=0)
    # Loaded from row 150, but listed since row 0: already old enough.
    assert universe_mask(late, set(), cfg, cal, first).iloc[25:].all()
