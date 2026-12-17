"""Score one signal date and pick the book with a rank band.

Pure functions over an already-finalised day of rows: DB reads/writes live in the
batch runner, so this stays testable and identical between backtest and production.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Sequence
from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd

from signal_engine.model import predict

TOP_CONTRIB = 3


@dataclass(frozen=True)
class BookConfig:
    size: int = 30
    keep_rank: int = 200  # Tier A walk-forward: 13% daily turnover at 30/200


def score_day(
    day: pd.DataFrame, booster: lgb.Booster, features: Sequence[str]
) -> pd.DataFrame:
    """Rows of one date -> short_code, score, score_rank (1 = best), score_pct."""
    if day["trade_date"].nunique() != 1:
        raise ValueError("score_day expects exactly one trade_date")
    out = pd.DataFrame(day[["short_code"]]).reset_index(drop=True)
    out["score"] = predict(booster, day, features)
    out["score_rank"] = out["score"].rank(ascending=False, method="first").astype(int)
    out["score_pct"] = out["score"].rank(pct=True)
    return out.sort_values(by="score_rank").reset_index(drop=True)


def pick_book(
    scores: pd.DataFrame, held: Collection[str], cfg: BookConfig
) -> pd.DataFrame:
    """Rule of metrics.buffered_book: keep held names in the band, fill the rest."""
    rank = dict(zip(scores["short_code"], scores["score_rank"], strict=True))
    kept = [c for c in held if rank.get(c, cfg.keep_rank + 1) <= cfg.keep_rank]
    kept = sorted(kept, key=lambda c: rank[c])[: cfg.size]
    free = cfg.size - len(kept)
    fresh = [c for c in scores["short_code"] if c not in set(kept)][:free]
    book = pd.DataFrame(scores[scores["short_code"].isin(kept + fresh)])
    book["action"] = np.where(book["short_code"].isin(kept), "HOLD", "BUY")
    return book.sort_values(by="score_rank").reset_index(drop=True)


def top_contributions(
    booster: lgb.Booster, rows: pd.DataFrame, features: Sequence[str]
) -> list[str]:
    """JSON of each row's largest |SHAP| features, for explaining a candidate."""
    contrib = np.asarray(booster.predict(rows[list(features)], pred_contrib=True))
    out = []
    for vec in contrib[:, :-1]:  # last column is the bias
        idx = np.argsort(-np.abs(vec))[:TOP_CONTRIB]
        out.append(json.dumps({features[i]: round(float(vec[i]), 5) for i in idx}))
    return out
