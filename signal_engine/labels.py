"""Forward-return labels, counted in trading sessions.

Entry is configurable because the execution assumption is still open: "next_open"
buys at T+1's open (features arrive after 18:00, so T's close is not tradable for
them); "close" buys at T's close (the legacy closing-bet assumption). Exit is the close
h sessions after T. A label is NaN when the trade could not have happened as modelled:
a missing or halted session in the holding window, a limit-up open at entry (no
fill), or an exit day beyond the data.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import NormalDist
from typing import Literal

import numpy as np
import pandas as pd

from signal_engine.trading_calendar import TradingCalendar

Entry = Literal["next_open", "close"]
# "open" exits at the open h+1 sessions after T: chaining h=1 gives the daily
# open-to-open return of a book that trades only at the open.
Exit = Literal["close", "open"]
# Limit-up open: buy orders queue at the limit and usually do not fill.
LIMIT_UP_GAP = 0.295


@dataclass(frozen=True)
class LabelConfig:
    horizon: int = 5
    entry: Entry = "next_open"
    exit: Exit = "close"


def _on_calendar(g: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    g = g.sort_values("trade_date").set_index("trade_date")
    days = [d for d in cal.days if g.index[0] <= d <= g.index[-1]]
    full = g.reindex(pd.Index(days, name="trade_date"))
    # Reindexed holes are NaN (object dtype); a missing session is an untraded one.
    full["traded"] = full["traded"].eq(True)
    return full.reset_index()


def _forward_all(flag: pd.Series, start: int, end: int) -> pd.Series:
    """True when flag holds on every session T+start .. T+end."""
    shifted = [flag.shift(-k) for k in range(start, end + 1)]
    return pd.Series(pd.concat(shifted, axis=1).eq(True).all(axis=1))


def _one_stock(g: pd.DataFrame, cal: TradingCalendar, cfg: LabelConfig) -> pd.DataFrame:
    full = _on_calendar(g, cal)
    close, open_ = pd.Series(full["adj_close"]), pd.Series(full["adj_open"])
    traded = pd.Series(full["traded"])
    if cfg.exit == "open" and cfg.entry != "next_open":
        raise ValueError("exit='open' requires entry='next_open'")
    last = cfg.horizon + 1 if cfg.exit == "open" else cfg.horizon
    exit_price = (open_ if cfg.exit == "open" else close).shift(-last)
    if cfg.entry == "next_open":
        entry_price = open_.shift(-1)
        fillable = (entry_price / close - 1) < LIMIT_UP_GAP
        ok = _forward_all(traded, 1, last) & fillable
    else:
        entry_price = close
        ok = traded & _forward_all(traded, 1, cfg.horizon)
    ret = (exit_price / entry_price - 1).where(ok)
    out = pd.DataFrame({"trade_date": full["trade_date"], "fwd_ret": ret})
    keyed = pd.DataFrame(g[["short_code", "trade_date"]])
    keyed["_pos"] = keyed.index
    return keyed.merge(out, on="trade_date", how="left").set_index("_pos")


def forward_returns(
    panel: pd.DataFrame, cal: TradingCalendar, cfg: LabelConfig
) -> pd.Series:
    """Raw forward return per panel row (aligned to panel.index)."""
    if not panel.index.is_unique:
        raise ValueError("panel index must be unique")
    parts = [
        _one_stock(g, cal, cfg) for _, g in panel.groupby("short_code", sort=False)
    ]
    out = pd.Series(pd.concat(parts)["fwd_ret"]).reindex(panel.index)
    out.name = "fwd_ret"
    return out


_GAUSS = NormalDist()


def _rank_gauss(s: pd.Series) -> pd.Series:
    n = s.notna().sum()
    if n == 0:
        return s
    pct = (s.rank(method="average") - 0.5) / n
    return pct.map(lambda p: _GAUSS.inv_cdf(p) if pd.notna(p) else np.nan)


def cross_sectional_labels(
    fwd_ret: pd.Series, dates: pd.Series, in_universe: pd.Series
) -> pd.DataFrame:
    """Excess return over the day's universe median and its rank-gauss transform.

    Only universe rows get labels: the median and ranks must describe the set the
    model will actually choose from.
    """
    ret = fwd_ret.where(in_universe.astype(bool))
    median = ret.groupby(dates).transform("median")
    excess = ret - median
    gauss = excess.groupby(dates).transform(_rank_gauss)
    return pd.DataFrame({"excess_ret": excess, "label": gauss.astype("float32")})
