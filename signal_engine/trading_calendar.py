"""KRX trading-day calendar derived from the days stocks actually traded.

Labels and point-in-time joins count trading days, not rows: a stock with a hole in
daily_stock_prices must not make "5 days later" silently mean 6.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Mapping
from datetime import date

# A real session has thousands of listed stocks; a handful of stray rows on a
# holiday (late corrections, test inserts) must not create a trading day.
MIN_STOCKS_PER_DAY = 50


class TradingCalendar:
    def __init__(self, days: Iterable[date]) -> None:
        self.days: tuple[date, ...] = tuple(sorted(set(days)))

    @classmethod
    def from_counts(cls, counts: Mapping[date, int]) -> TradingCalendar:
        return cls(d for d, n in counts.items() if n >= MIN_STOCKS_PER_DAY)

    def is_trading_day(self, day: date) -> bool:
        i = bisect_left(self.days, day)
        return i < len(self.days) and self.days[i] == day

    def next_day(self, day: date) -> date | None:
        i = bisect_right(self.days, day)
        return self.days[i] if i < len(self.days) else None

    def previous_day(self, day: date) -> date | None:
        i = bisect_left(self.days, day)
        return self.days[i - 1] if i > 0 else None

    def offset(self, day: date, n: int) -> date | None:
        """Trading day n sessions after (n < 0: before) `day`; None past the data."""
        if not self.is_trading_day(day):
            raise ValueError(f"{day} is not a trading day")
        j = bisect_left(self.days, day) + n
        return self.days[j] if 0 <= j < len(self.days) else None

    def days_between(self, start: date, end: date) -> int:
        """Trading sessions after `start` up to and including `end`."""
        return bisect_right(self.days, end) - bisect_right(self.days, start)
