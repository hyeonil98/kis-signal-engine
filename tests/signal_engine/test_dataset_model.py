"""Dataset assembly, rank normalisation, LightGBM walk-forward and model files."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from signal_engine.dataset import (
    DatasetConfig,
    assemble_chunk,
    code_chunks,
    finalize,
    load_parquet,
    rank_normalize,
    save_parquet,
)
from signal_engine.labels import LabelConfig
from signal_engine.metrics import daily_rank_ic
from signal_engine.model import load_model, predict, run_walkforward, save_model, train
from signal_engine.trading_calendar import TradingCalendar
from signal_engine.universe import UniverseConfig
from signal_engine.walkforward import monthly_folds
from tests.signal_engine.conftest import weekdays

DAYS = weekdays(320, date(2024, 1, 1))
CAL = TradingCalendar(DAYS)


def _synthetic(n_codes: int = 120, seed: int = 0) -> pd.DataFrame:
    """Daily cross-sections where the label depends on feature x."""
    rng = np.random.default_rng(seed)
    frames = []
    for d in DAYS:
        x = rng.normal(size=n_codes)
        frames.append(
            pd.DataFrame(
                {
                    "short_code": [f"{i:05d}0" for i in range(n_codes)],
                    "trade_date": d,
                    "x": x.astype("float32"),
                    "noise": rng.normal(size=n_codes).astype("float32"),
                    "label": (0.5 * x + rng.normal(size=n_codes)).astype("float32"),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def _raw(codes: tuple[str, ...] = ("005930", "000660"), n: int = 320) -> pd.DataFrame:
    rng = np.random.default_rng(3)
    rows = []
    for code in codes:
        close = (20000 * np.cumprod(1 + rng.normal(0, 0.02, n))).round()
        for i, d in enumerate(DAYS[:n]):
            rows.append(
                {
                    "short_code": code,
                    "trade_date": d,
                    "open": close[i],
                    "high": close[i] * 1.01,
                    "low": close[i] * 0.99,
                    "close": close[i],
                    "volume": 1_000_000,
                    "value": close[i] * 1_000_000,
                    "prdy_vrss": 0 if i == 0 else close[i] - close[i - 1],
                }
            )
    return pd.DataFrame(rows)


def test_rank_normalize_is_per_day_and_centred() -> None:
    df = pd.DataFrame({"trade_date": [1, 1, 1, 2, 2], "a": [10, 20, 30, 5, np.nan]})
    r = rank_normalize(df, ["a"])
    assert list(r.a.iloc[:3]) == pytest.approx([-1 / 6, 1 / 6, 0.5])
    assert np.isnan(r.a.iloc[4]) and r.dtypes["a"] == np.float32


def test_assemble_and_finalize_produce_labelled_universe_rows() -> None:
    cfg = DatasetConfig(UniverseConfig(min_age=0, min_adv=0), LabelConfig(horizon=5))
    first = {"005930": DAYS[0], "000660": DAYS[0]}
    chunk = assemble_chunk(_raw(), CAL, first, set(), cfg)
    assert len(chunk) == 640 and bool(chunk["in_universe"].any())
    out = finalize(chunk, DAYS[260], ["ret_5", "vol_20"])
    assert out["trade_date"].min() >= DAYS[260]
    assert {"label", "excess_ret", "r_ret_5", "r_vol_20"} <= set(out.columns)
    assert out["label"].iloc[-1:].isna().all()  # last day: exit not yet known


def test_code_chunks() -> None:
    assert code_chunks(["a", "b", "c"], 2) == [["a", "b"], ["c"]]


def test_parquet_round_trip_by_year(tmp_path: Path) -> None:
    df = _synthetic(n_codes=5)
    written = save_parquet(df, tmp_path)
    assert {p.name for p in written} == {"year=2024.parquet", "year=2025.parquet"}
    back = load_parquet(tmp_path, years=[2025])
    assert set(pd.to_datetime(back.trade_date).dt.year) == {2025}


def test_walkforward_learns_a_planted_signal() -> None:
    df = _synthetic()
    folds = monthly_folds(CAL, DAYS[0], date(2024, 10, 1), DAYS[-1], horizon=5)
    res = run_walkforward(df, ["x", "noise"], folds)
    preds = res.predictions.merge(df, on=["short_code", "trade_date"])
    assert daily_rank_ic(preds, "score", "label").mean() > 0.3
    assert preds["trade_date"].min() >= date(2024, 10, 1)


def test_training_is_deterministic_and_files_are_verified(tmp_path: Path) -> None:
    df = _synthetic(seed=1)
    tr = pd.DataFrame(df[df.trade_date < DAYS[200]])
    va = pd.DataFrame(df[(df.trade_date >= DAYS[210]) & (df.trade_date < DAYS[260])])
    a, b = train(tr, va, ["x", "noise"]), train(tr, va, ["x", "noise"])
    pa, pb = predict(a, va, ["x", "noise"]), predict(b, va, ["x", "noise"])
    np.testing.assert_array_equal(pa, pb)
    digest = save_model(a, tmp_path / "m.txt")
    loaded = load_model(tmp_path / "m.txt", digest)
    np.testing.assert_allclose(predict(loaded, va, ["x", "noise"]), pa)
    (tmp_path / "m.txt").write_text("tampered")
    with pytest.raises(ValueError):
        load_model(tmp_path / "m.txt", digest)
