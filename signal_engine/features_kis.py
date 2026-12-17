"""KIS supply/demand features joined to signal days by when each value became known.

Every source row gets an avail_date: the first signal day (scored ~21:40) on which the
value was public. A signal day T sees only rows with avail_date <= T. Rolling windows
run on the source's own dates first, so they too contain only already-known rows.

- investor, program: trade_date (final after 18:00, collected at 21:00)
- short sale: next trading day (KRX publishes it the next morning)
- credit: first trading day >= settle_date (T+2; balance known at settlement)
- opinion: next trading day, or same day if configured (release time unknown)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from signal_engine.trading_calendar import TradingCalendar

FLOW_WINDOWS = (1, 5, 20)
SHORT_LONG_WINDOW = 20
SHORT_SHORT_WINDOW = 5
CREDIT_CHANGE_WINDOWS = (5, 20)
OPINION_WINDOW_DAYS = 90
# Amount units as stored (see batch_scripts/kis_features.py), converted to KRW.
INVESTOR_UNIT_KRW = 1_000_000  # 백만원
CREDIT_UNIT_KRW = 10_000  # 만원
PERCENT = 100.0
# Max trading-day age before a value counts as missing (a stale flow is not a flow).
MAX_AGE = {"investor": 2, "program": 2, "short": 3, "credit": 4}
INVESTOR_TYPES = {
    "frgn": "frgn_ntby_tr_pbmn",
    "orgn": "orgn_ntby_tr_pbmn",
    "prsn": "prsn_ntby_tr_pbmn",
}


@dataclass(frozen=True)
class KisConfig:
    opinion_same_day: bool = False  # True = opinion usable on its own date


# ── calendar helpers (vectorised) ─────────────────────────────────────────────
def _day_array(cal: TradingCalendar) -> np.ndarray:
    return np.array(cal.days, dtype="datetime64[D]")


def _as_days(values: Any) -> np.ndarray:
    return pd.to_datetime(values).to_numpy(dtype="datetime64[D]")


def session_index(cal: TradingCalendar, values: Any) -> np.ndarray:
    """Position of the last trading day <= each date (-1 before the calendar)."""
    return np.searchsorted(_day_array(cal), _as_days(values), side="right") - 1


def _day_at(cal: TradingCalendar, pos: np.ndarray) -> pd.Series:
    days = _day_array(cal)
    ok = (pos >= 0) & (pos < len(days))
    out = np.full(len(pos), np.datetime64("NaT"), dtype="datetime64[D]")
    out[ok] = days[pos[ok]]
    return pd.Series(out)


def next_session(cal: TradingCalendar, values: Any) -> pd.Series:
    return _day_at(cal, session_index(cal, values) + 1)


def session_on_or_after(cal: TradingCalendar, values: Any) -> pd.Series:
    return _day_at(cal, np.searchsorted(_day_array(cal), _as_days(values), side="left"))


# ── per-source feature frames (columns: short_code, src_date, avail_date, ...) ─
def _rolling_sum(df: pd.DataFrame, col: str, n: int) -> pd.Series:
    return df.groupby("short_code")[col].transform(
        lambda s: s.rolling(n, min_periods=n).sum()
    )


def investor_source(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.sort_values(["short_code", "trade_date"]).reset_index(drop=True)
    out = df[["short_code"]].assign(
        src_date=df["trade_date"], avail_date=df["trade_date"]
    )
    for name, col in INVESTOR_TYPES.items():
        krw = df[col].astype("float64") * INVESTOR_UNIT_KRW
        df[f"_{name}"] = krw
        for n in FLOW_WINDOWS:
            out[f"{name}_net_{n}"] = _rolling_sum(df, f"_{name}", n)
    out["frgn_streak"] = df.groupby("short_code")["_frgn"].transform(_signed_streak)
    return out


def _signed_streak(s: pd.Series) -> pd.Series:
    """+k after k straight net-buy days, -k after k net-sell days, 0 on a flat day."""
    sign = np.sign(s.fillna(0).to_numpy())
    out = np.zeros(len(sign))
    for i, v in enumerate(sign):
        same = i > 0 and v != 0 and np.sign(out[i - 1]) == v
        out[i] = out[i - 1] + v if same else v
    return pd.Series(out, index=s.index)


def program_source(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.sort_values(["short_code", "trade_date"]).reset_index(drop=True)
    df["_pgm"] = df["whol_smtn_ntby_tr_pbmn"].astype("float64")
    out = df[["short_code"]].assign(
        src_date=df["trade_date"], avail_date=df["trade_date"]
    )
    for n in FLOW_WINDOWS:
        out[f"pgm_net_{n}"] = _rolling_sum(df, "_pgm", n)
    return out


def short_source(raw: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    df = raw.sort_values(["short_code", "trade_date"]).reset_index(drop=True)
    ratio = df["ssts_vol_rlim"].astype("float64") / PERCENT
    df["_ratio"] = ratio
    by = df.groupby("short_code")["_ratio"]
    short_mean = by.transform(
        lambda s: s.rolling(SHORT_SHORT_WINDOW, min_periods=SHORT_SHORT_WINDOW).mean()
    )
    long_mean = by.transform(
        lambda s: s.rolling(SHORT_LONG_WINDOW, min_periods=SHORT_LONG_WINDOW).mean()
    )
    return df[["short_code"]].assign(
        src_date=df["trade_date"],
        avail_date=next_session(cal, df["trade_date"]).to_numpy(),
        short_ratio_1=ratio,
        short_ratio_5=short_mean,
        short_ratio_chg=pd.Series(short_mean) - pd.Series(long_mean),
    )


def credit_source(raw: pd.DataFrame, cal: TradingCalendar) -> pd.DataFrame:
    df = raw.sort_values(["short_code", "trade_date"]).reset_index(drop=True)
    rate = df["whol_loan_rmnd_rate"].astype("float64")
    out = df[["short_code"]].assign(
        src_date=df["trade_date"],
        avail_date=session_on_or_after(cal, df["settle_date"]).to_numpy(),
        credit_rate=rate,
        credit_new_krw=df["whol_loan_new_amt"].astype("float64") * CREDIT_UNIT_KRW,
    )
    for n in CREDIT_CHANGE_WINDOWS:
        out[f"credit_rate_chg_{n}"] = rate - df.groupby("short_code")[
            "whol_loan_rmnd_rate"
        ].shift(n).astype("float64")
    return out


# ── as-of join ────────────────────────────────────────────────────────────────
def attach_asof(
    grid: pd.DataFrame, src: pd.DataFrame, cal: TradingCalendar, name: str, max_age: int
) -> pd.DataFrame:
    """Latest src row with avail_date <= trade_date per stock; stale rows become NaN."""
    left = pd.DataFrame(grid[["short_code", "trade_date"]]).copy()
    left["_row"] = np.arange(len(left))
    left["_t"] = pd.to_datetime(left["trade_date"]).astype("datetime64[ns]")
    right = src.dropna(subset=["avail_date"]).copy()
    right["_t"] = pd.to_datetime(right["avail_date"]).astype("datetime64[ns]")
    merged = pd.merge_asof(
        left.sort_values(by="_t"),
        pd.DataFrame(right.drop(columns=["avail_date"])).sort_values(by="_t"),
        on="_t",
        by="short_code",
        direction="backward",
    )
    merged = pd.DataFrame(merged).sort_values(by="_row")
    age = session_index(cal, merged["trade_date"]) - session_index(
        cal, merged["src_date"]
    )
    has = merged["src_date"].notna().to_numpy()
    age = np.where(has, age, np.nan)
    feats = [
        c for c in src.columns if c not in ("short_code", "src_date", "avail_date")
    ]
    out = merged[feats].reset_index(drop=True)
    out.loc[~(age <= max_age), feats] = np.nan
    out[f"{name}_age"] = age
    return pd.DataFrame(out)


# ── opinions: event counts in a trailing calendar window ──────────────────────
def opinion_features(
    grid: pd.DataFrame, raw: pd.DataFrame, cal: TradingCalendar, cfg: KisConfig
) -> pd.DataFrame:
    ev = raw.copy()
    avail = (
        ev["opinion_date"]
        if cfg.opinion_same_day
        else next_session(cal, ev["opinion_date"]).to_numpy()
    )
    ev["_avail"] = _as_days(pd.Series(avail))
    ev["_upside"] = (
        ev["hts_goal_prc"].astype("float64") / ev["stck_prdy_clpr"].astype("float64")
        - 1
    )
    ev.loc[~np.isfinite(ev["_upside"]) | (ev["hts_goal_prc"] <= 0), "_upside"] = np.nan
    prev = ev["rgbf_invt_opnn"].fillna("").str.strip()
    ev["_changed"] = (
        (prev != "") & (prev != ev["invt_opnn"].fillna("").str.strip())
    ).astype(float)
    out = pd.DataFrame(
        index=grid.index,
        columns=pd.Index(["opn_cnt_90", "opn_upside_90", "opn_change_90"]),
        dtype="float64",
    )
    for code, idx in grid.groupby("short_code").groups.items():
        out.loc[idx] = _opinion_window(
            grid.loc[idx, "trade_date"], ev[ev["short_code"] == code]
        )
    return out.reset_index(drop=True)


def _opinion_window(days: Any, ev: Any) -> np.ndarray:
    ev = ev.sort_values("_avail")
    t = _as_days(days)
    hi = np.searchsorted(ev["_avail"].to_numpy(), t, side="right")
    lo = np.searchsorted(
        ev["_avail"].to_numpy(),
        t - np.timedelta64(OPINION_WINDOW_DAYS, "D"),
        side="right",
    )
    up = ev["_upside"].fillna(0).to_numpy()
    has_up = ev["_upside"].notna().to_numpy().astype(float)
    cum = lambda a: np.concatenate([[0.0], np.cumsum(a)])  # noqa: E731
    cnt = hi - lo
    n_up = cum(has_up)[hi] - cum(has_up)[lo]
    upside = np.where(
        n_up > 0, (cum(up)[hi] - cum(up)[lo]) / np.where(n_up > 0, n_up, 1), np.nan
    )
    changed = cum(ev["_changed"].to_numpy())[hi] - cum(ev["_changed"].to_numpy())[lo]
    return np.column_stack([cnt, upside, changed])


# ── assembly ──────────────────────────────────────────────────────────────────
def scale_by_value(feats: pd.DataFrame, adv_krw: pd.Series) -> pd.DataFrame:
    """Flows as a fraction of the stock's 20-day average traded value (known at T)."""
    out = feats.copy()
    denom = adv_krw.where(adv_krw > 0).to_numpy()
    flow_cols = [c for c in out.columns if "_net_" in c] + ["credit_new_krw"]
    for c in flow_cols:
        if c in out:
            out[c] = out[c].to_numpy() / denom
    return out.rename(columns={"credit_new_krw": "credit_new_ratio"})


SourceBuilder = Callable[[pd.DataFrame, TradingCalendar], pd.DataFrame]


def kis_features(
    grid: pd.DataFrame,
    raw: dict[str, pd.DataFrame],
    cal: TradingCalendar,
    adv_krw: pd.Series,
    cfg: KisConfig = KisConfig(),
) -> pd.DataFrame:
    """grid: short_code/trade_date rows, any order. raw: table frames by source."""
    builders: dict[str, SourceBuilder] = {
        "investor": lambda df, _c: investor_source(df),
        "program": lambda df, _c: program_source(df),
        "short": short_source,
        "credit": credit_source,
    }
    parts = [
        attach_asof(grid, builders[name](raw[name], cal), cal, name, MAX_AGE[name])
        for name in builders
        if name in raw
    ]
    if "opinion" in raw:
        parts.append(opinion_features(grid, raw["opinion"], cal, cfg))
    joined = pd.concat(parts, axis=1) if parts else pd.DataFrame(index=range(len(grid)))
    return scale_by_value(joined, adv_krw.reset_index(drop=True))


# ── loading ───────────────────────────────────────────────────────────────────
SOURCE_SQL = {
    "investor": "SELECT_SIGNAL_KIS_INVESTOR",
    "program": "SELECT_SIGNAL_KIS_PROGRAM",
    "short": "SELECT_SIGNAL_KIS_SHORT",
    "credit": "SELECT_SIGNAL_KIS_CREDIT",
    "opinion": "SELECT_SIGNAL_KIS_OPINION",
}


def load_kis_sources(
    conn: Any, codes: list[str], start: Any, end: Any
) -> dict[str, pd.DataFrame]:
    from sqlalchemy import bindparam, text

    from db_utils import db_info

    params = {"codes": codes, "start": start, "end": end}
    out: dict[str, pd.DataFrame] = {}
    for name, const in SOURCE_SQL.items():
        sql = text(getattr(db_info, const)).bindparams(
            bindparam("codes", expanding=True)
        )
        result = conn.execute(sql, params)
        out[name] = pd.DataFrame(
            result.fetchall(), columns=pd.Index(list(result.keys()))
        )
    return out
