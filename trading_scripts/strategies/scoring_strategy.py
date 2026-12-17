"""
스코어링 전략 (이치모쿠 + 캔들 패턴)

기존 ClosingPriceStrategy를 BaseClosingStrategy 인터페이스로 래핑합니다.
실제 로직은 trading_scripts/closing_price_strategy.py 에 있습니다.
"""
from __future__ import annotations

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from datetime import date
import pandas as pd

from trading_scripts.strategies.base_strategy import BaseClosingStrategy
from trading_scripts.closing_price_strategy import (
    ClosingPriceStrategy,
    TARGET_PROFIT_RATE,
    STOP_LOSS_RATE,
    TARGET_COUNT,
    COMMISSION_RATE,
    TAX_RATE,
    MIN_SCORE,
)


class ScoringStrategy(BaseClosingStrategy):
    """이치모쿠 + 캔들 패턴 복합 스코어링 전략"""

    STRATEGY_ID   = 'scoring'
    STRATEGY_NAME = '스코어링 전략 (이치모쿠 + 캔들)'

    TARGET_PROFIT_RATE = TARGET_PROFIT_RATE
    STOP_LOSS_RATE     = STOP_LOSS_RATE
    TARGET_COUNT       = TARGET_COUNT
    COMMISSION_RATE    = COMMISSION_RATE
    TAX_RATE           = TAX_RATE

    def __init__(self):
        super().__init__()
        self._impl = ClosingPriceStrategy()

    def get_candidates(self, target_date: date) -> pd.DataFrame:
        return self._impl.get_candidates(target_date)

    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        return self._impl.select_top(df)
