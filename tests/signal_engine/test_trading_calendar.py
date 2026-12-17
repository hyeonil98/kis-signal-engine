"""Trading-day calendar built from the days the market actually traded."""

from __future__ import annotations

from datetime import date

import pytest

from signal_engine.trading_calendar import TradingCalendar

DAYS = [date(2026, 12, d) for d in (1, 2, 3, 4, 7, 8, 9, 10, 11)]


@pytest.fixture
def cal() -> TradingCalendar:
    return TradingCalendar(DAYS)


def test_from_counts_drops_thin_days() -> None:
    counts = {date(2026, 12, 5): 3, date(2026, 12, 4): 4300, date(2026, 12, 7): 4310}
    assert TradingCalendar.from_counts(counts).days == (
        date(2026, 12, 4),
        date(2026, 12, 7),
    )


def test_next_and_previous_skip_non_trading_days(cal: TradingCalendar) -> None:
    assert cal.next_day(date(2026, 12, 4)) == date(2026, 12, 7)
    assert cal.next_day(date(2026, 12, 5)) == date(2026, 12, 7)  # from a weekend
    assert cal.previous_day(date(2026, 12, 7)) == date(2026, 12, 4)
    assert cal.previous_day(date(2026, 12, 6)) == date(2026, 12, 4)


def test_offset_counts_trading_days(cal: TradingCalendar) -> None:
    assert cal.offset(date(2026, 12, 4), 1) == date(2026, 12, 7)
    assert cal.offset(date(2026, 12, 4), 5) == date(2026, 12, 11)
    assert cal.offset(date(2026, 12, 7), -1) == date(2026, 12, 4)
    assert cal.offset(date(2026, 12, 4), 0) == date(2026, 12, 4)


def test_offset_beyond_known_days_is_none(cal: TradingCalendar) -> None:
    # A label whose exit day has not happened yet must stay unknown, not wrap.
    assert cal.offset(date(2026, 12, 10), 5) is None
    assert cal.next_day(date(2026, 12, 11)) is None


def test_offset_from_a_non_trading_day_raises(cal: TradingCalendar) -> None:
    with pytest.raises(ValueError):
        cal.offset(date(2026, 12, 5), 1)


def test_days_between_is_trading_day_distance(cal: TradingCalendar) -> None:
    assert cal.days_between(date(2026, 12, 4), date(2026, 12, 7)) == 1
    assert cal.days_between(date(2026, 12, 1), date(2026, 12, 11)) == 8
