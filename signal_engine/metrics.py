"""Evaluation of daily cross-sectional scores: rank IC and top-N portfolios.

Costs are charged here, not in the labels: a cost equal for every stock on a day does
not change the ranking, but it decides whether the ranking is worth trading.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

# Securities transaction tax on sells (KOSPI incl. rural tax; KOSDAQ equal), by start
# date. To be confirmed by the user (design doc "결정 필요" 5).
SELL_TAX_SCHEDULE: tuple[tuple[date, float], ...] = (
    (date(1900, 1, 1), 0.0025),
    (date(2021, 1, 1), 0.0023),
    (date(2023, 1, 1), 0.0020),
    (date(2024, 1, 1), 0.0018),
    (date(2025, 1, 1), 0.0015),
    (date(2026, 1, 1), 0.0020),
)
COMMISSION = 0.00015  # per side
DEFAULT_SLIPPAGE = 0.001  # per side


@dataclass(frozen=True)
class IcSummary:
    mean: float
    std: float
    icir: float
    nw_t: float
    positive_share: float
    days: int


def sell_tax(day: date) -> float:
    rate = SELL_TAX_SCHEDULE[0][1]
    for start, value in SELL_TAX_SCHEDULE:
        if day >= start:
            rate = value
    return rate


def round_trip_cost(day: date, slippage: float = DEFAULT_SLIPPAGE) -> float:
    return 2 * (COMMISSION + slippage) + sell_tax(day)


def daily_rank_ic(df: pd.DataFrame, score: str, target: str) -> pd.Series:
    """Spearman correlation of score vs target per trade_date (NaN rows dropped)."""

    def one(g: pd.DataFrame) -> float:
        both = pd.DataFrame(g[[score, target]]).dropna()
        if len(both) < 3:
            return np.nan
        a, b = pd.Series(both[score]).rank(), pd.Series(both[target]).rank()
        return float(a.corr(b))

    return pd.Series(df.groupby("trade_date")[[score, target]].apply(one)).dropna()


def newey_west_t(x: pd.Series, lags: int) -> float:
    """t-stat of the mean, Bartlett-weighted autocovariances (overlapping labels)."""
    v = x.to_numpy(dtype="float64") - x.mean()
    n = len(v)
    if n < 2:
        return float("nan")
    var = float(v @ v) / n
    for k in range(1, min(lags, n - 1) + 1):
        var += 2 * (1 - k / (lags + 1)) * float(v[k:] @ v[:-k]) / n
    return float(x.mean() / np.sqrt(var / n)) if var > 0 else float("nan")


def summarize_ic(ic: pd.Series, horizon: int) -> IcSummary:
    std = float(ic.std())
    return IcSummary(
        mean=float(ic.mean()),
        std=std,
        icir=float(ic.mean() / std) if std > 0 else float("nan"),
        nw_t=newey_west_t(ic, lags=max(horizon - 1, 0)),
        positive_share=float((ic > 0).mean()),
        days=len(ic),
    )


def top_n_returns(
    df: pd.DataFrame, score: str, ret: str, n: int, slippage: float = DEFAULT_SLIPPAGE
) -> pd.DataFrame:
    """Equal-weight top-n per day: gross, net (full round trip each day's book) and
    the universe average, so excess = net - universe. Turnover = share of names new
    versus the previous day's book."""
    rows = []
    prev: set[str] = set()
    for day, g in df.dropna(subset=[score, ret]).groupby("trade_date"):
        top = g.nlargest(n, score)
        names = set(top["short_code"])
        turnover = 1.0 if not prev else len(names - prev) / max(len(names), 1)
        gross = float(top[ret].mean())
        rows.append(
            {
                "trade_date": day,
                "gross": gross,
                "net": gross - round_trip_cost(day, slippage),  # type: ignore[arg-type]
                "universe": float(g[ret].mean()),
                "turnover": turnover,
            }
        )
        prev = names
    return pd.DataFrame(rows)


def buffered_book(
    df: pd.DataFrame,
    score: str,
    ret: str,
    n: int,
    keep_rank: int,
    slippage: float = DEFAULT_SLIPPAGE,
) -> pd.DataFrame:
    """Daily equal-weight book of n names that only trades what it must.

    Held names stay while their rank is within keep_rank; free slots are filled from
    the top. `ret` is the open-to-open return earned from the next open, so each day's
    net = gross - (buy + sell cost) x share of the book replaced. The band is the
    turnover lever: names drifting from rank 5 to 40 do not churn the book.
    """
    if keep_rank < n:
        raise ValueError("keep_rank must be >= n")
    rows = []
    held: list[str] = []
    for day, g in df.dropna(subset=[score, ret]).groupby("trade_date"):
        ranked = g.sort_values(score, ascending=False)["short_code"].tolist()
        rank = {code: i for i, code in enumerate(ranked)}
        kept = [c for c in held if rank.get(c, keep_rank) < keep_rank]
        fresh = [c for c in ranked if c not in set(kept)][: n - len(kept)]
        book = kept + fresh
        replaced = len(fresh) / n if held else 1.0
        cost = replaced * round_trip_cost(day, slippage)  # type: ignore[arg-type]
        gross = float(g.set_index("short_code").loc[book, ret].mean())
        rows.append(
            {
                "trade_date": day,
                "gross": gross,
                "net": gross - cost,
                "universe": float(g[ret].mean()),
                "turnover": replaced,
            }
        )
        held = book
    return pd.DataFrame(rows)
