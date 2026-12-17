"""
종가 베팅 전략 추상 기반 클래스

모든 전략은 이 클래스를 상속하여 구현합니다.
필수 구현 메서드: get_candidates(), select_top()
필수 클래스 속성: STRATEGY_ID, STRATEGY_NAME
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Optional

import pandas as pd
from sqlalchemy import text

from db_utils.db_manager import engine
from common_utils.log_config import set_logging


class BaseClosingStrategy(ABC):
    """종가 베팅 전략 공통 인터페이스"""

    # ── 전략 식별자 (서브클래스에서 반드시 정의) ──
    STRATEGY_ID: str   = ''   # e.g. 'scoring', 'bb_volume'
    STRATEGY_NAME: str = ''   # e.g. '볼린저 돌파 + 거래량 급등'

    # 어느 시장을 보는가. 'KR' | 'US'
    #
    # 왜 필요한가: `backtest_engine.py` 는 **국내 전용**이다 — `daily_stock_prices` 를
    # `short_code` 로 읽고 1일 보유가 박혀 있다. 웹의 백테스트·신호 화면은
    # REGISTRY 의 전략을 그 엔진에 그대로 넘기므로, 미국 전략을 고르면
    # `short_code` 가 없어 깨지거나 **엉뚱한 답**을 낸다.
    # 이 값으로 화면이 미리 걸러 낸다. 새 전략을 만들 때 반드시 맞게 적을 것.
    MARKET: str = 'KR'

    # ── 공통 파라미터 (서브클래스에서 오버라이드 가능) ──
    TARGET_PROFIT_RATE: float = 0.05    # 목표 수익률
    STOP_LOSS_RATE: float     = -0.02   # 손절 비율
    TARGET_COUNT: int         = 5       # 최대 선정 종목 수
    COMMISSION_RATE: float    = 0.00015 # 수수료 (매수/매도 각)
    TAX_RATE: float           = 0.002   # 증권거래세 (매도 시)

    def __init__(self):
        self.engine = engine
        self.logger = set_logging(
            log_type=f'strategy_{self.STRATEGY_ID}',
            enable_console=True,
        )

    # ── 추상 메서드 ──

    @abstractmethod
    def get_candidates(self, target_date: date) -> pd.DataFrame:
        """당일 후보 종목 조회 (DB → DataFrame)"""

    @abstractmethod
    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        """후보 DataFrame → 상위 TARGET_COUNT 종목 선정"""

    # ── 공통 실행 ──

    def run(self, target_date: Optional[date] = None, dry_run: bool = False) -> list:
        """
        전략 실행 (후보 조회 → 선정 → 선택적 저장)

        Args:
            target_date: 기준일 (None이면 오늘)
            dry_run: True면 저장 없이 결과만 반환
        Returns:
            선정 종목 리스트 (dict)
        """
        if target_date is None:
            target_date = date.today()

        self.logger.info(
            f"====== [{self.STRATEGY_NAME}] 시작 [{target_date}] "
            f"{'(dry-run)' if dry_run else ''} ======"
        )

        df = self.get_candidates(target_date)
        if df.empty:
            self.logger.warning(f"[{target_date}] 후보 없음")
            return []

        selected = self.select_top(df)
        if selected.empty:
            self.logger.warning("선정 종목 없음 - 조건 미달")
            return []

        self._print_result(selected, target_date)
        return selected.to_dict('records')

    # ── 결과 출력 (공통) ──

    def _print_result(self, df: pd.DataFrame, target_date: date):
        header = (
            f"\n{'='*70}\n"
            f"  [{self.STRATEGY_NAME}] 매수 대상 [{target_date}]  ({len(df)}종목)\n"
            f"  목표가 +{self.TARGET_PROFIT_RATE*100:.0f}%  /  손절가 {self.STOP_LOSS_RATE*100:.0f}%\n"
            f"{'='*70}\n"
            f"{'순위':<4} {'종목명':<14} {'코드':<8} {'시장':<6} "
            f"{'종가':>8} {'점수':>6}\n"
            f"{'-'*70}"
        )
        rows = []
        for i, row in df.iterrows():
            target_price = int(float(row['close_price']) * (1 + self.TARGET_PROFIT_RATE))
            stop_price   = int(float(row['close_price']) * (1 + self.STOP_LOSS_RATE))
            score_val    = row.get('strategy_score', '-')
            rows.append(
                f"{i+1:<4} {str(row.get('korean_name','')):<14} "
                f"{row['short_code']:<8} {str(row.get('market','')):<6} "
                f"{int(float(row['close_price'])):>8,} {str(score_val):>6}"
            )
            rows.append(f"       목표가: {target_price:,}  손절가: {stop_price:,}")

        self.logger.info("\n".join([header] + rows + [f"{'='*70}"]))
