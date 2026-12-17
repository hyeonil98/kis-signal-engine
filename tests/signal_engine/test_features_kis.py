"""KIS features: a value is used only from the day it became public."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
import pytest

from signal_engine.features_kis import (
    KisConfig,
    attach_asof,
    credit_source,
    kis_features,
    opinion_features,
    short_source,
)
from signal_engine.trading_calendar import TradingCalendar
from tests.signal_engine.conftest import weekdays

DAYS = weekdays(60, date(2026, 1, 5))
CAL = TradingCalendar(DAYS)


def _grid(code: str = "005930") -> pd.DataFrame:
    return pd.DataFrame({"short_code": code, "trade_date": DAYS})


def _short(code: str = "005930") -> pd.DataFrame:
    return pd.DataFrame(
        {
            "short_code": code,
            "trade_date": DAYS,
            "ssts_vol_rlim": np.arange(len(DAYS), dtype=float),
        }
    )


def _credit() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "short_code": "005930",
            "trade_date": DAYS[:-2],
            "settle_date": DAYS[2:],  # T+2
            "whol_loan_rmnd_rate": np.linspace(1, 2, len(DAYS) - 2),
            "whol_loan_new_amt": 100.0,
        }
    )


def _at(feats: pd.DataFrame, day: date, col: str) -> float:
    return float(feats.loc[DAYS.index(day), col])


def test_short_sale_of_day_d_is_seen_only_from_d_plus_1() -> None:
    feats = attach_asof(_grid(), short_source(_short(), CAL), CAL, "short", 3)
    d = DAYS[10]
    # On d the newest visible row is d-1 (ratio = index 9 / 100).
    assert _at(feats, d, "short_ratio_1") == pytest.approx(9 / 100)
    assert _at(feats, DAYS[11], "short_ratio_1") == pytest.approx(10 / 100)
    assert _at(feats, d, "short_age") == 1


def test_credit_is_seen_from_settlement_day() -> None:
    src = credit_source(_credit(), CAL)
    feats = attach_asof(_grid(), src, CAL, "credit", 4)
    rate = _credit().set_index("trade_date")["whol_loan_rmnd_rate"]
    # On DAYS[12] the newest settled trade is DAYS[10].
    assert _at(feats, DAYS[12], "credit_rate") == pytest.approx(rate[DAYS[10]])
    assert _at(feats, DAYS[12], "credit_age") == 2
    assert np.isnan(_at(feats, DAYS[1], "credit_rate"))  # nothing settled yet


def test_stale_values_become_missing() -> None:
    short = _short()
    short = pd.DataFrame(short[short.trade_date <= DAYS[20]])  # data stops
    feats = attach_asof(_grid(), short_source(short, CAL), CAL, "short", 3)
    assert not np.isnan(_at(feats, DAYS[23], "short_ratio_1"))  # age 3
    assert np.isnan(_at(feats, DAYS[24], "short_ratio_1"))  # age 4 > 3
    assert _at(feats, DAYS[24], "short_age") == 4


def test_grid_order_is_preserved() -> None:
    grid = _grid().iloc[::-1].reset_index(drop=True)
    feats = attach_asof(grid, short_source(_short(), CAL), CAL, "short", 3)
    assert feats.loc[0, "short_ratio_1"] == pytest.approx((len(DAYS) - 2) / 100)


@pytest.mark.parametrize("cut", [15, 30, 59])
def test_truncation_invariance(cut: int) -> None:
    day = DAYS[cut]
    raw = {"short": _short(), "credit": _credit()}
    adv = pd.Series(1e9, index=range(len(DAYS)))
    full = kis_features(_grid(), raw, CAL, adv)
    past = {k: pd.DataFrame(v[v.trade_date <= day]) for k, v in raw.items()}
    part = kis_features(_grid(), past, CAL, adv)
    pd.testing.assert_series_equal(full.iloc[cut], part.iloc[cut], check_names=False)


def _opinions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "short_code": "005930",
            "opinion_date": [DAYS[5], DAYS[5], DAYS[40]],
            "hts_goal_prc": [120, 0, 150],
            "stck_prdy_clpr": [100, 100, 100],
            "invt_opnn": ["BUY", "BUY", "HOLD"],
            "rgbf_invt_opnn": ["BUY", None, "BUY"],
        }
    )


def test_opinions_count_from_next_day_within_90_days() -> None:
    feats = opinion_features(_grid(), _opinions(), CAL, KisConfig())
    assert _at(feats, DAYS[5], "opn_cnt_90") == 0  # released after the close
    assert _at(feats, DAYS[6], "opn_cnt_90") == 2
    assert _at(feats, DAYS[6], "opn_upside_90") == pytest.approx(
        0.2
    )  # target 0 ignored
    assert _at(feats, DAYS[41], "opn_cnt_90") == 3
    assert _at(feats, DAYS[41], "opn_change_90") == 1  # BUY -> HOLD
    same_day = opinion_features(
        _grid(), _opinions(), CAL, KisConfig(opinion_same_day=True)
    )
    assert _at(same_day, DAYS[5], "opn_cnt_90") == 2


def test_flows_are_scaled_by_traded_value() -> None:
    inv = pd.DataFrame(
        {
            "short_code": "005930",
            "trade_date": DAYS,
            "frgn_ntby_tr_pbmn": 1000.0,  # 백만원 -> 1e9 KRW
            "orgn_ntby_tr_pbmn": -500.0,
            "prsn_ntby_tr_pbmn": 0.0,
        }
    )
    adv = pd.Series(1e10, index=range(len(DAYS)))
    feats = kis_features(_grid(), {"investor": inv}, CAL, adv)
    assert _at(feats, DAYS[30], "frgn_net_1") == pytest.approx(0.1)
    assert _at(feats, DAYS[30], "frgn_net_5") == pytest.approx(0.5)
    assert _at(feats, DAYS[30], "orgn_net_20") == pytest.approx(-1.0)
    assert _at(feats, DAYS[30], "frgn_streak") == 31


def test_source_sql_binds() -> None:
    from sqlalchemy import text

    from db_utils import db_info
    from signal_engine.features_kis import SOURCE_SQL

    for const in SOURCE_SQL.values():
        assert set(text(getattr(db_info, const)).compile().params) == {
            "codes",
            "start",
            "end",
        }
