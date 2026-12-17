"""Tier A (price-only) walk-forward experiment — design doc §2.5, acceptance §2.7.

Usage: PYTHONPATH=. uv run python research/signal/tier_a_walkforward.py [--top 600]
Writes files/signal_store/reports/tier_a_<date>.json and prints the summary.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from db_utils.db_manager import engine
from signal_engine.dataset import (
    DatasetConfig,
    assemble_chunk,
    code_chunks,
    finalize,
    warmup_start,
)
from signal_engine.features_price import FEATURE_NAMES
from signal_engine.metrics import (
    buffered_book,
    daily_rank_ic,
    summarize_ic,
    top_n_returns,
)
from signal_engine.model import run_walkforward
from signal_engine.prices import load_calendar, load_raw_prices
from signal_engine.universe import load_excluded_codes, load_first_dates
from signal_engine.walkforward import monthly_folds

TRAIN_START = date(2016, 1, 1)
TEST_START = date(2023, 7, 1)
END = date(2026, 12, 11)
TOP_NS = (30, 50)
# (book size, keep while rank <) — the band trades turnover for signal freshness.
BANDS = ((30, 30), (30, 100), (30, 200), (50, 150), (50, 300))
PRED_PATH = Path("files/signal_store/predictions/tier_a.parquet")
REPORT_DIR = Path("files/signal_store/reports")
TOP_CODES_SQL = """
    SELECT short_code FROM daily_stock_prices
    WHERE stck_bsop_date BETWEEN :start AND :end
    GROUP BY short_code ORDER BY SUM(acml_tr_pbmn) DESC LIMIT :n
"""


def build(top: int) -> pd.DataFrame:
    cfg = DatasetConfig()
    with engine.connect() as c:
        cal = load_calendar(c, date(1980, 1, 1))
        first, excluded = load_first_dates(c), load_excluded_codes(c)
        params = {"start": TRAIN_START, "end": END, "n": top}
        codes = [r[0] for r in c.execute(text(TOP_CODES_SQL), params)]
        parts = []
        for chunk in code_chunks(codes):
            raw = load_raw_prices(c, chunk, warmup_start(TRAIN_START), END)
            parts.append(assemble_chunk(raw, cal, first, excluded, cfg))
    panel = pd.concat(parts, ignore_index=True)
    return finalize(panel, TRAIN_START, FEATURE_NAMES), cal  # type: ignore[return-value]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=600)
    args = ap.parse_args()
    t0 = time.time()
    df, cal = build(args.top)
    print(
        f"panel {len(df):,} rows, {df.trade_date.nunique()} days,"
        f" {time.time() - t0:.0f}s",
        flush=True,
    )
    feats = [f"r_{f}" for f in FEATURE_NAMES]
    folds = monthly_folds(cal, TRAIN_START, TEST_START, END, horizon=5)
    res = run_walkforward(df, feats, folds)
    preds = res.predictions.merge(
        df[["short_code", "trade_date", "label", "fwd_ret", "oo_ret"]],
        on=["short_code", "trade_date"],
    )
    ic = summarize_ic(daily_rank_ic(preds, "score", "label"), 5)
    report = {
        "folds": len(folds),
        "ic": asdict(ic),
        "minutes": round((time.time() - t0) / 60, 1),
    }
    for n in TOP_NS:
        tn = top_n_returns(preds, "score", "fwd_ret", n)
        report[f"top{n}"] = {
            k: round(float(tn[k].mean()), 5)
            for k in ("gross", "net", "universe", "turnover")
        }
    for n, keep in BANDS:
        bk = buffered_book(preds, "score", "oo_ret", n, keep)
        stats = {
            k: round(float(bk[k].mean()), 5)
            for k in ("gross", "net", "universe", "turnover")
        }
        stats["net_annual"] = round(
            float((1 + bk["net"]).prod() ** (250 / len(bk)) - 1), 4
        )
        stats["universe_annual"] = round(
            float((1 + bk["universe"]).prod() ** (250 / len(bk)) - 1), 4
        )
        report[f"book{n}_keep{keep}"] = stats
    PRED_PATH.parent.mkdir(parents=True, exist_ok=True)
    preds.to_parquet(PRED_PATH, index=False)
    monthly = (
        daily_rank_ic(preds, "score", "label")
        .groupby(lambda d: (d.year, d.month))
        .mean()
    )
    report["monthly_ic_positive_share"] = round(float((monthly > 0).mean()), 3)
    imp = pd.Series(res.folds[-1].predictions.shape[0], index=["rows_last_fold"])
    report["rows_last_fold"] = int(imp.iloc[0])
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORT_DIR / f"tier_a_{END}.json"
    out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
