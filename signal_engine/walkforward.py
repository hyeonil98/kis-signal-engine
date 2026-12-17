"""Expanding-window walk-forward folds with a purge, counted in trading sessions.

A label of day d looks h sessions ahead, so a training row is only usable if its exit
(d + h) is before the test window starts; one extra session of embargo absorbs the
entry-at-next-open lag. Early stopping uses the last `valid_sessions` of the training
span (purged the same way), never the test fold.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from signal_engine.trading_calendar import TradingCalendar


@dataclass(frozen=True)
class Fold:
    fit_start: date
    fit_end: date  # last day used for fitting trees
    valid_start: date  # early-stopping window
    valid_end: date
    test_start: date
    test_end: date


def _month_starts(cal: TradingCalendar, start: date, end: date) -> list[date]:
    seen: set[tuple[int, int]] = set()
    out: list[date] = []
    for d in cal.days:
        if start <= d <= end and (d.year, d.month) not in seen:
            seen.add((d.year, d.month))
            out.append(d)
    return out


def _before(cal: TradingCalendar, day: date, sessions: int) -> date | None:
    return cal.offset(day, -sessions)


def monthly_folds(
    cal: TradingCalendar,
    train_start: date,
    test_start: date,
    test_end: date,
    horizon: int,
    valid_sessions: int = 60,
) -> list[Fold]:
    """One fold per calendar month in [test_start, test_end]."""
    purge = horizon + 1
    starts = _month_starts(cal, test_start, test_end)
    folds: list[Fold] = []
    for i, t0 in enumerate(starts):
        t1 = cal.previous_day(starts[i + 1]) if i + 1 < len(starts) else test_end
        valid_end = _before(cal, t0, purge)
        valid_start = valid_end and _before(cal, valid_end, valid_sessions - 1)
        fit_end = valid_start and _before(cal, valid_start, purge)
        if not (fit_end and valid_start and valid_end and t1) or fit_end < train_start:
            continue
        folds.append(Fold(train_start, fit_end, valid_start, valid_end, t0, t1))
    return folds
