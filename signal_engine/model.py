"""LightGBM regressor on rank-gauss labels, trained fold by fold.

Deterministic (fixed seed, deterministic=True, fixed thread count) so the same data
reproduces the same model; saved in LightGBM's text format with a sha256, never pickle.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from signal_engine.walkforward import Fold

SEED = 20261212
NUM_THREADS = 4  # leave cores for the batch jobs and MySQL
EARLY_STOPPING_ROUNDS = 100
MAX_ROUNDS = 2000


def default_params() -> dict[str, Any]:
    return {
        "objective": "regression",
        "learning_rate": 0.03,
        "num_leaves": 31,
        "min_data_in_leaf": 500,  # thousands of stocks per day: avoid fitting noise
        "feature_fraction": 0.8,
        "bagging_fraction": 0.8,
        "bagging_freq": 1,
        "lambda_l2": 1.0,
        "seed": SEED,
        "deterministic": True,
        "force_col_wise": True,
        "num_threads": NUM_THREADS,
        "verbosity": -1,
    }


@dataclass
class FoldResult:
    fold: Fold
    best_iteration: int
    predictions: pd.DataFrame  # short_code, trade_date, score


@dataclass
class WalkForwardResult:
    folds: list[FoldResult] = field(default_factory=list)

    @property
    def predictions(self) -> pd.DataFrame:
        return pd.concat([f.predictions for f in self.folds], ignore_index=True)


def _between(df: pd.DataFrame, start: Any, end: Any) -> pd.DataFrame:
    rows = pd.DataFrame(df[(df["trade_date"] >= start) & (df["trade_date"] <= end)])
    return pd.DataFrame(rows[pd.Series(rows["label"]).notna()])


def train(
    train_df: pd.DataFrame,
    valid_df: pd.DataFrame,
    features: Sequence[str],
    params: dict[str, Any] | None = None,
) -> lgb.Booster:
    cols = list(features)
    dtrain = lgb.Dataset(train_df[cols], label=train_df["label"], free_raw_data=True)
    dvalid = lgb.Dataset(valid_df[cols], label=valid_df["label"], reference=dtrain)
    return lgb.train(
        params or default_params(),
        dtrain,
        num_boost_round=MAX_ROUNDS,
        valid_sets=[dvalid],
        callbacks=[lgb.early_stopping(EARLY_STOPPING_ROUNDS, verbose=False)],
    )


def predict(
    booster: lgb.Booster, df: pd.DataFrame, features: Sequence[str]
) -> np.ndarray:
    raw = booster.predict(df[list(features)], num_iteration=booster.best_iteration)
    return np.asarray(raw, dtype="float64")


def run_walkforward(
    df: pd.DataFrame,
    features: Sequence[str],
    folds: Sequence[Fold],
    params: dict[str, Any] | None = None,
) -> WalkForwardResult:
    """Fit on each fold's training span; score its test month (labels not needed)."""
    result = WalkForwardResult()
    for fold in folds:
        booster = train(
            _between(df, fold.fit_start, fold.fit_end),
            _between(df, fold.valid_start, fold.valid_end),
            features,
            params,
        )
        in_test = (df["trade_date"] >= fold.test_start) & (
            df["trade_date"] <= fold.test_end
        )
        test = pd.DataFrame(df[in_test])
        preds = pd.DataFrame(test[["short_code", "trade_date"]]).reset_index(drop=True)
        preds["score"] = predict(booster, test, features)
        result.folds.append(FoldResult(fold, int(booster.best_iteration), preds))
    return result


def save_model(booster: lgb.Booster, path: Path) -> str:
    """Native text format; returns the file's sha256 for the model registry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    booster.save_model(str(path), num_iteration=booster.best_iteration)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_model(path: Path, sha256: str) -> lgb.Booster:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != sha256:
        raise ValueError(f"model file {path} changed (sha256 {digest} != {sha256})")
    return lgb.Booster(model_file=str(path))
