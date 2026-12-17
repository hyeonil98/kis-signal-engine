"""Daily scoring: ranks, the rank band and per-candidate explanations."""

from __future__ import annotations

import json
from datetime import date

import lightgbm as lgb
import numpy as np
import pandas as pd
import pytest

from signal_engine.score_daily import (
    BookConfig,
    pick_book,
    score_day,
    top_contributions,
)

FEATS = ["x", "noise"]


@pytest.fixture(scope="module")
def booster() -> lgb.Booster:
    rng = np.random.default_rng(0)
    x, noise = rng.normal(size=5000), rng.normal(size=5000)
    data = lgb.Dataset(pd.DataFrame({"x": x, "noise": noise}), label=x)
    params = {"objective": "regression", "verbosity": -1, "seed": 1, "num_threads": 1}
    return lgb.train(params, data, num_boost_round=30)


def _day(n: int = 10) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "short_code": [f"{i:05d}0" for i in range(n)],
            "trade_date": date(2026, 12, 11),
            "x": np.linspace(-1, 1, n),
            "noise": 0.0,
        }
    )


def test_score_day_ranks_best_first(booster: lgb.Booster) -> None:
    s = score_day(_day(), booster, FEATS)
    assert s.short_code.iloc[0] == "000090" and s.score_rank.iloc[0] == 1
    assert s.score_pct.max() == 1.0
    with pytest.raises(ValueError):
        two = pd.concat([_day(), _day().assign(trade_date=date(2026, 12, 10))])
        score_day(two, booster, FEATS)


def test_pick_book_keeps_band_and_fills_from_top() -> None:
    scores = pd.DataFrame(
        {
            "short_code": list("abcdef"),
            "score": [6, 5, 4, 3, 2, 1],
            "score_rank": [1, 2, 3, 4, 5, 6],
        }
    )
    book = pick_book(scores, held=["e", "f", "z"], cfg=BookConfig(size=3, keep_rank=5))
    assert list(book.short_code) == ["a", "b", "e"]  # e kept (rank 5), f/z dropped
    assert dict(zip(book.short_code, book.action, strict=True)) == {
        "a": "BUY",
        "b": "BUY",
        "e": "HOLD",
    }
    assert len(pick_book(scores, held=[], cfg=BookConfig(size=3, keep_rank=3))) == 3


def test_top_contributions_name_the_driving_feature(booster: lgb.Booster) -> None:
    out = top_contributions(booster, _day(3), FEATS)
    assert len(out) == 3 and next(iter(json.loads(out[0]))) == "x"
