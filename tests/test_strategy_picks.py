"""batch_scripts/strategy_picks.py — 후보 선정 (DB 없이, 가짜 엔진으로)."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date

import pandas as pd
import pytest

from batch_scripts import strategy_picks as sp
from common_utils.krx_calendar import is_trading_day, previous_trading_day


class _Result:
    def __init__(self, value):
        self.value = value

    def scalar(self):
        return self.value


class FakeConn:
    def __init__(self, engine):
        self.engine = engine

    def execute(self, clause, params=None):
        sql = str(clause)
        self.engine.executed.append((sql.strip().split()[0].upper(), params))
        if "COUNT(*)" in sql:
            self.engine.count_dates.append(params["d"])
            return _Result(self.engine.indicator_rows)
        return _Result(None)


class FakeEngine:
    def __init__(self, indicator_rows: int = 100):
        self.indicator_rows = indicator_rows
        self.executed: list[tuple[str, dict | None]] = []
        self.count_dates: list[date] = []

    @contextmanager
    def connect(self):
        yield FakeConn(self)

    begin = connect


class FakeStrategy:
    TARGET_PROFIT_RATE = 0.1
    STOP_LOSS_RATE = -0.12

    def __init__(self, rows):
        self.rows = rows
        self.asked: list[date] = []

    def get_candidates(self, d):
        self.asked.append(d)
        return pd.DataFrame(self.rows)

    def select_top(self, df):
        return df


@pytest.fixture
def strategy(monkeypatch):
    s = FakeStrategy([
        {"short_code": "005930", "korean_name": "삼성전자", "market": "KOSPI",
         "close_price": "71000.0", "strategy_score": 7.5},
        {"short_code": "035720", "korean_name": "카카오", "market": "KOSPI",
         "close_price": 40000, "strategy_score": 6},
    ])
    monkeypatch.setattr(sp, "_load", lambda sid: (s, 0.1, -0.12))
    return s


def test_calendar_skips_weekend_and_holidays():
    assert previous_trading_day(date(2026, 12, 21)) == date(2026, 12, 18)   # 월 → 금
    assert previous_trading_day(date(2026, 12, 28)) == date(2026, 12, 24)   # 25일 성탄절
    assert not is_trading_day(date(2026, 12, 31))                            # 연말 폐장


def test_picks_use_previous_trading_day_signals(strategy):
    eng = FakeEngine()
    out = sp.run_picks("s1", trade_date=date(2026, 12, 21), engine=eng)
    assert out.signal_date == date(2026, 12, 18)
    assert strategy.asked == [date(2026, 12, 18)]          # 오늘이 아니라 직전 영업일 지표
    assert eng.count_dates == [date(2026, 12, 18)]
    assert [p["rank_no"] for p in out.picks] == [1, 2]
    assert out.picks[0]["ref_price"] == 71000
    assert out.picks[0]["target_rate"] == 0.1 and out.picks[0]["stop_rate"] == -0.12
    kinds = [k for k, _ in eng.executed]
    # 지우고 넣는다 (같은 날 재실행해도 중복이 생기지 않게)
    assert kinds.count("DELETE") == 1 and kinds.count("INSERT") == 2


def test_stale_indicators_stop_without_writing(strategy):
    eng = FakeEngine(indicator_rows=0)
    with pytest.raises(sp.StalePicksError):
        sp.run_picks("s1", trade_date=date(2026, 12, 21), engine=eng)
    assert strategy.asked == []
    assert not any(k in ("DELETE", "INSERT") for k, _ in eng.executed)


def test_holiday_refuses(strategy):
    with pytest.raises(sp.StalePicksError):
        sp.run_picks("s1", trade_date=date(2026, 12, 25), engine=FakeEngine())


def test_dry_run_writes_nothing(strategy):
    eng = FakeEngine()
    out = sp.run_picks("s1", trade_date=date(2026, 12, 21), engine=eng, dry_run=True)
    assert len(out.picks) == 2 and not out.written
    assert not any(k in ("DELETE", "INSERT", "CREATE") for k, _ in eng.executed)
