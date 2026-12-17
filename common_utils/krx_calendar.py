"""KRX 영업일 달력.

trading-agent 의 `agent/core/risk.py` MARKET_HOLIDAYS 와 같은 목록이다. 두 곳을 함께
갱신해야 한다 (연말에 다음 해 휴장일을 넣을 것).

목록에 없는 해의 휴장일은 영업일로 보인다. 그래서 `previous_trading_day` 는 실제보다
**늦은** 날을 기대하게 되고, 후보 선정은 "지표가 아직 없다"며 멈춘다. 틀린 날짜로
사는 것보다 하루 쉬는 쪽이 낫기 때문에 이 방향으로 틀리도록 두었다.
"""
from __future__ import annotations

from datetime import date, timedelta

MARKET_HOLIDAYS: frozenset[date] = frozenset(
    {
        date(2026, 1, 1),
        date(2026, 2, 16),
        date(2026, 2, 17),
        date(2026, 2, 18),
        date(2026, 3, 1),
        date(2026, 5, 1),
        date(2026, 5, 5),
        date(2026, 5, 24),
        date(2026, 6, 6),
        date(2026, 8, 15),
        date(2026, 9, 24),
        date(2026, 9, 25),
        date(2026, 9, 26),
        date(2026, 10, 3),
        date(2026, 10, 9),
        date(2026, 12, 25),
        date(2026, 12, 31),  # 연말 폐장
    }
)


def is_trading_day(day: date) -> bool:
    return day.weekday() < 5 and day not in MARKET_HOLIDAYS


def previous_trading_day(day: date) -> date:
    """day 직전의 영업일 (day 자신은 포함하지 않는다)."""
    cur = day - timedelta(days=1)
    while not is_trading_day(cur):
        cur -= timedelta(days=1)
    return cur
