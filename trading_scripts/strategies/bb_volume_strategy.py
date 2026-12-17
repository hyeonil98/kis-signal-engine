"""
볼린저 상단 돌파 + 거래량 급등 전략 (종가 베팅)

[진입 조건]
  1. 일봉 종가 > 볼린저 상단 (20일, 2σ)  → 강한 모멘텀 확인
  2. 당일 거래량 ≥ 20일 평균의 3배         → 세력/수급 급변 확인
  3. 거래대금 TOP 100 이내                  → 유동성 확보

[실시간 추가 필터] (live_trading 사용 시)
  - 장마감 1시간 전(13:50~14:50) 거래량이 이전 시간대 시간당 평균의 3배 이상

[파라미터]
  목표가: +5%  /  손절가: -2%  /  최대 종목 수: 5

실행:
  python trading_scripts/strategies/bb_volume_strategy.py
  python trading_scripts/strategies/bb_volume_strategy.py --date 2025-03-28
  python trading_scripts/strategies/bb_volume_strategy.py --dry-run
"""
from __future__ import annotations

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import argparse
from datetime import date

import pandas as pd
from sqlalchemy import text

from trading_scripts.strategies.base_strategy import BaseClosingStrategy
from trading_scripts.strategies.condition_catalog import VOLUME_RATIO_SCALE
from db_utils.db_info import (
    MINUTE_CANDLES_TABLE,
    SELECT_BB_VOLUME_CANDIDATES,
    SELECT_LAST_HOUR_VOLUME_SURGE,
)

# ── 전략 파라미터 ──
_TARGET_PROFIT_RATE = 0.05   # 목표 수익률 +5%
_STOP_LOSS_RATE     = -0.02  # 손절 -2%
_TARGET_COUNT       = 5      # 최대 선정 종목 수
_MIN_SCORE          = 2      # 최소 점수 (너무 엄격하게 하지 않음)
_SURGE_RATIO        = 3.0    # 마감 1시간 전 거래량 배수 기준


class BBVolumeStrategy(BaseClosingStrategy):
    """볼린저 상단 돌파 + 거래량 급등 종가 베팅 전략"""

    STRATEGY_ID   = 'bb_volume'
    STRATEGY_NAME = '볼린저 돌파 + 거래량 급등'

    TARGET_PROFIT_RATE = _TARGET_PROFIT_RATE
    STOP_LOSS_RATE     = _STOP_LOSS_RATE
    TARGET_COUNT       = _TARGET_COUNT

    # ── 스코어링 ──

    def _score(self, row) -> float:
        """
        점수 계산 (최대 9점)

          +3  volume_ratio ≥ 5.0  (거래량 5배 이상)
          +2  volume_ratio ≥ 4.0  (거래량 4배 이상)
          +1  volume_ratio ≥ 3.0  (기본 조건 충족)
          +2  bb_position ≥ 105   (상단 5% 이상 초과 돌파)
          +1  bb_position ≥ 100   (상단 돌파)
          +1  RSI 50~70           (과매수 아닌 모멘텀)
          +1  macd_cross = GOLDEN (모멘텀 전환 확인)
          +1  complex_signal = STRONG_BUY or BUY
          +1  거래대금 TOP 20
        """
        score = 0.0

        # 거래량 배수 (핵심)
        # volume_ratio 는 퍼센트로 적재된다(100 = 20일 평균). 배수로 바꿔 본다 —
        # 안 나누면 평균 104 가 늘 5.0 을 넘어 **항상 최고점(+3)** 이 붙는다.
        vol_ratio = row.get('volume_ratio')
        if vol_ratio is not None:
            vol_ratio = float(vol_ratio) / VOLUME_RATIO_SCALE
            if vol_ratio >= 5.0:
                score += 3
            elif vol_ratio >= 4.0:
                score += 2
            else:
                score += 1  # 3.0 이상은 이미 필터됨

        # 볼린저 상단 돌파 폭
        bb_pos = row.get('bb_position')
        if bb_pos is not None:
            bb_pos = float(bb_pos)
            if bb_pos >= 105:
                score += 2
            elif bb_pos >= 100:
                score += 1

        # RSI
        rsi = row.get('rsi_14')
        if rsi is not None and 50 <= float(rsi) <= 70:
            score += 1

        # MACD 골든크로스
        if row.get('macd_cross') == 'GOLDEN':
            score += 1

        # 복합신호
        if row.get('complex_signal') in ('STRONG_BUY', 'BUY'):
            score += 1

        # 거래대금 순위
        tr_rank = row.get('trading_value_rank')
        if tr_rank is not None and int(tr_rank) <= 20:
            score += 1

        return score

    # ── 후보 조회 ──

    def get_candidates(self, target_date: date) -> pd.DataFrame:
        """볼린저 상단 돌파 + 거래량 3배 이상 종목 조회"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_BB_VOLUME_CANDIDATES),
                    {'target_date': target_date}
                )
                rows = result.fetchall()
                if not rows:
                    self.logger.warning(
                        f"[{target_date}] 볼린저 돌파 후보 없음 "
                        f"(기술적 지표 데이터 확인 필요)"
                    )
                    return pd.DataFrame()

                df = pd.DataFrame(rows, columns=result.keys())
                self.logger.info(
                    f"[{target_date}] 후보 조회: {len(df)}건 "
                    f"(볼린저 상단 돌파 + 거래량 3배↑ 필터)"
                )
                return df
        except Exception as e:
            self.logger.error(f"후보 조회 실패: {e}")
            return pd.DataFrame()

    # ── 종목 선정 ──

    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        """스코어링 후 상위 TARGET_COUNT 종목 선정"""
        if df.empty:
            return df

        df = df.copy()
        df['strategy_score'] = df.apply(self._score, axis=1)

        before = len(df)
        df = df[df['strategy_score'] >= _MIN_SCORE]
        self.logger.info(
            f"최소 점수 필터({_MIN_SCORE}점): {before}건 → {len(df)}건"
        )

        if df.empty:
            return df

        df = (
            df
            .sort_values(
                ['strategy_score', 'volume_ratio'],
                ascending=[False, False]
            )
            .head(self.TARGET_COUNT)
            .reset_index(drop=True)
        )

        self.logger.info(
            f"최종 선정: {len(df)}건 "
            f"(최고 {df['strategy_score'].max():.0f}점 "
            f"/ 최저 {df['strategy_score'].min():.0f}점)"
        )
        return df

    # ── 실시간 분봉 거래량 확인 (live_trading 전용) ──

    def filter_by_minute_volume(
        self,
        candidates: list,
        trade_date: date,
        surge_ratio: float = _SURGE_RATIO,
    ) -> list:
        """
        장마감 1시간 전 분봉 거래량 급등 필터 (실시간용)

        tb_minute_candles 데이터를 활용하여 13:50 이후 거래량이
        이전 시간대 시간당 평균보다 surge_ratio배 이상인 종목만 통과.

        Args:
            candidates: 일봉 조건 통과 종목 리스트 (dict)
            trade_date: 확인할 날짜
            surge_ratio: 거래량 배수 기준 (기본 3.0)
        Returns:
            필터 통과 종목 리스트
        """
        if not candidates:
            return candidates

        try:
            with self.engine.connect() as conn:
                # 그날 분봉이 **아예 없는지** 부터 본다.
                #
                # 2026-09-15 에 분봉 수집을 멈췄다(스윙 전용 전환). 그러면 아래 쿼리는
                # 에러 없이 **0건**을 돌려주고, 그 결과 후보가 전부 잘려 나간다.
                # 예외가 아니라 정상 응답이라 아래 `except` 도 못 잡는다 —
                # 전략이 조용히 아무것도 안 고르게 된다. 그건 "급등 종목이 없다" 가
                # 아니라 "잴 데이터가 없다" 이므로, 필터를 **적용하지 않고** 넘긴다.
                has_data = conn.execute(text(
                    f"SELECT 1 FROM {MINUTE_CANDLES_TABLE} "
                    f"WHERE stck_bsop_date = :trade_date LIMIT 1"
                ), {'trade_date': trade_date}).scalar()
                if not has_data:
                    self.logger.warning(
                        f"[분봉 거래량 필터] {trade_date} 분봉이 없어 필터를 건너뛴다 "
                        f"({len(candidates)}건 그대로 통과). 분봉 수집이 꺼져 있다면 정상이다"
                    )
                    return candidates

                result = conn.execute(
                    text(SELECT_LAST_HOUR_VOLUME_SURGE),
                    {'trade_date': trade_date, 'surge_ratio': surge_ratio}
                )
                surge_codes = {row[0] for row in result.fetchall()}

            filtered = [c for c in candidates if c['short_code'] in surge_codes]
            self.logger.info(
                f"[분봉 거래량 필터] {len(candidates)}건 → {len(filtered)}건 "
                f"(13:50↑ {surge_ratio}배↑ 통과)"
            )
            return filtered
        except Exception as e:
            self.logger.warning(f"분봉 거래량 필터 실패 (스킵): {e}")
            return candidates  # 실패 시 필터 없이 통과


# ── 단독 실행 ──

def main():
    parser = argparse.ArgumentParser(description='볼린저 돌파 + 거래량 급등 전략')
    parser.add_argument('--date',    help='기준일 (YYYY-MM-DD, 기본: 오늘)')
    parser.add_argument('--dry-run', action='store_true', help='저장 없이 결과만 출력')
    args = parser.parse_args()

    target_date = date.fromisoformat(args.date) if args.date else date.today()
    BBVolumeStrategy().run(target_date=target_date, dry_run=args.dry_run)


if __name__ == '__main__':
    main()
