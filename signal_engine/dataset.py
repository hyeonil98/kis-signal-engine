"""Assemble the point-in-time training/scoring panel and cache it as parquet.

Per-stock work (adjustment, features, labels, universe ADV) runs in code chunks so the
whole market never sits in memory as float64; cross-sectional steps run per date after.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from signal_engine.features_kis import kis_features
from signal_engine.features_price import (
    FEATURE_NAMES,
    MIN_HISTORY_SESSIONS,
    price_features,
)
from signal_engine.labels import LabelConfig, cross_sectional_labels, forward_returns
from signal_engine.prices import adjust_prices
from signal_engine.trading_calendar import TradingCalendar
from signal_engine.universe import UniverseConfig, universe_mask

KEY_COLUMNS = ("short_code", "trade_date")
ADV_WINDOW = 20
CODE_CHUNK = 300
# Calendar days to load before `start` for MIN_HISTORY_SESSIONS (~1.45 per session).
WARMUP_CALENDAR_DAYS = int(MIN_HISTORY_SESSIONS * 1.45) + 30
FEATURE_SET_VERSION = "price_v1"


@dataclass(frozen=True)
class DatasetConfig:
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    label: LabelConfig = field(default_factory=LabelConfig)


def warmup_start(start: date) -> date:
    return start - timedelta(days=WARMUP_CALENDAR_DAYS)


def rank_normalize(df: pd.DataFrame, cols: Sequence[str]) -> pd.DataFrame:
    """Per-day percentile rank centred on 0 ([-0.5, 0.5]); NaN stays NaN."""
    ranked = df.groupby("trade_date")[list(cols)].rank(pct=True) - 0.5
    return ranked.astype("float32")


def assemble_chunk(
    raw: pd.DataFrame,
    cal: TradingCalendar,
    first_dates: Mapping[str, date],
    excluded: Collection[str],
    cfg: DatasetConfig,
    kis_raw: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """Raw rows of some stocks -> keys, raw features, universe flag, fwd return."""
    adj = adjust_prices(raw, cal)
    feats = price_features(adj, cal).drop(columns=list(KEY_COLUMNS))
    parts = [adj[list(KEY_COLUMNS)], feats]
    if kis_raw is not None:
        ordered = adj.sort_values(list(KEY_COLUMNS))
        adv = ordered.groupby("short_code")["value"].transform(
            lambda s: s.rolling(ADV_WINDOW, min_periods=ADV_WINDOW).mean()
        )
        adv = pd.Series(adv).reindex(adj.index)
        kis = kis_features(pd.DataFrame(adj[list(KEY_COLUMNS)]), kis_raw, cal, adv)
        parts.append(kis.astype("float32"))
    out = pd.concat(parts, axis=1)
    out["in_universe"] = universe_mask(adj, excluded, cfg.universe, cal, first_dates)
    out["fwd_ret"] = forward_returns(adj, cal, cfg.label).astype("float32")
    daily = LabelConfig(horizon=1, entry="next_open", exit="open")
    out["oo_ret"] = forward_returns(adj, cal, daily).astype("float32")
    out["value"] = adj["value"]
    return out


def finalize(
    panel: pd.DataFrame, start: date, feature_cols: Sequence[str]
) -> pd.DataFrame:
    """Keep universe rows from `start`, add per-day labels and rank features."""
    rows = panel["in_universe"] & (panel["trade_date"] >= start)
    kept = pd.DataFrame(panel[rows]).reset_index(drop=True)
    labels = cross_sectional_labels(
        pd.Series(kept["fwd_ret"]),
        pd.Series(kept["trade_date"]),
        pd.Series(kept["in_universe"]),
    )
    ranked = rank_normalize(kept, feature_cols).add_prefix("r_")
    return pd.concat([kept, labels, ranked], axis=1)


def code_chunks(codes: Sequence[str], size: int = CODE_CHUNK) -> list[list[str]]:
    return [list(codes[i : i + size]) for i in range(0, len(codes), size)]


def save_parquet(df: pd.DataFrame, root: Path) -> list[Path]:
    """One file per year: training loads only the years a fold needs."""
    root.mkdir(parents=True, exist_ok=True)
    years = pd.to_datetime(df["trade_date"]).dt.year
    written = []
    for year, part in df.groupby(years):
        path = root / f"year={year}.parquet"
        part.to_parquet(path, index=False)
        written.append(path)
    return written


def load_parquet(root: Path, years: Sequence[int] | None = None) -> pd.DataFrame:
    files = sorted(root.glob("year=*.parquet"))
    if years is not None:
        files = [f for f in files if int(f.stem.split("=")[1]) in set(years)]
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


PRICE_FEATURES: tuple[str, ...] = FEATURE_NAMES
