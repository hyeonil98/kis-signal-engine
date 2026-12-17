"""
종가 베팅 전략 (1일 스윙)
- 장 마감 직전 기술적 지표 + 캔들 패턴 스코어링으로 매수 후보 선정
- KOSPI / KOSDAQ 통합 상위 12종목 종가 매수
- 다음날 목표가 +2% / 손절가 -1%
- 결과: tb_simulation_trades 저장

실행:
  python trading_scripts/closing_price_strategy.py
  python trading_scripts/closing_price_strategy.py --date 2025-03-28
  python trading_scripts/closing_price_strategy.py --dry-run
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
from datetime import datetime, date

import pandas as pd
from sqlalchemy import text

from db_utils.db_manager import engine
from db_utils.db_info import SELECT_CLOSING_PRICE_CANDIDATES, UPSERT_SIMULATION_TRADE
from common_utils.log_config import set_logging
from trading_scripts.indicator_units import VOLUME_RATIO_SCALE

# ── 전략 파라미터 ──
TARGET_COUNT       = 5        # 최대 선정 종목 수
MIN_SCORE          = 5        # 최소 진입 점수
TARGET_PROFIT_RATE = 0.10     # 목표 수익률 +10%
STOP_LOSS_RATE     = -0.03    # 손절 -3%
COMMISSION_RATE    = 0.00015  # 수수료 (매수/매도 각 0.015%)
TAX_RATE           = 0.002    # 증권거래세 (매도 시 0.2%)


class ClosingPriceStrategy:
    """종가 베팅 전략 (스코어링 기반 1일 스윙)"""

    def __init__(self):
        self.engine = engine
        self.logger = set_logging(log_type='closing_strategy', enable_console=True)

    # ── 스코어링 ──

    def _score(self, row) -> int:
        """
        종목 점수 계산 (최대 13점)

        기술적 지표 (최대 9점):
          +2  complex_signal = STRONG_BUY or BUY
          +2  cloud_breakout_up = 1 (구름대 상향 돌파)
          +2  sangyaku_bullish = 1  (삼역호전)
          +1  macd_cross = GOLDEN
          +1  rsi_14 40~65 (모멘텀 확인, 과매수 제외)
          +1  volume_ratio > 1.5배 (거래량 급증 — 저장값은 퍼센트라 100 으로 나눠 본다)
          +1  ma_aligned_above_cloud = 1 (이평선 정배열 + 구름 위)
          +1  price_vs_cloud = ABOVE

        캔들 패턴 (최대 2점):
          +1  candle_signal = STRONG_BUY or BUY
          +1  is_morning_star / is_three_white_soldiers / is_bullish_engulfing
        """
        score = 0

        # 거래대금 순위 가산점 (TOP 60 안에서도 상위일수록 우선)
        tr_rank = row.get('trading_value_rank')
        if tr_rank is not None:
            tr_rank = int(tr_rank)
            if tr_rank <= 10:
                score += 2   # 거래대금 TOP 10
            elif tr_rank <= 30:
                score += 1   # 거래대금 TOP 11~30

        # 기술적 지표
        if row.get('complex_signal') in ('STRONG_BUY', 'BUY'):
            score += 2
        if row.get('cloud_breakout_up') == 1:
            score += 2
        if row.get('sangyaku_bullish') == 1:
            score += 2
        if row.get('macd_cross') == 'GOLDEN':
            score += 1

        rsi = row.get('rsi_14')
        if rsi is not None and 40 <= float(rsi) <= 65:
            score += 1

        # volume_ratio 는 퍼센트로 적재된다(100 = 20일 평균). 배수로 바꿔 비교한다 —
        # 안 그러면 평균 104 가 늘 1.5 를 넘어 **이 점수가 늘 +1** 이 된다.
        vol_ratio = row.get('volume_ratio')
        if vol_ratio is not None and float(vol_ratio) / VOLUME_RATIO_SCALE > 1.5:
            score += 1

        if row.get('ma_aligned_above_cloud') == 1:
            score += 1
        if row.get('price_vs_cloud') == 'ABOVE':
            score += 1

        # 캔들 패턴
        if row.get('candle_signal') in ('STRONG_BUY', 'BUY'):
            score += 1
        if any([
            row.get('is_morning_star'),
            row.get('is_three_white_soldiers'),
            row.get('is_bullish_engulfing'),
        ]):
            score += 1

        return score

    # ── DB 조회 ──

    def get_candidates(self, target_date: date) -> pd.DataFrame:
        """당일 후보 종목 조회 (complex_signal BUY 이상 전체)"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_CLOSING_PRICE_CANDIDATES),
                    {'target_date': target_date}
                )
                rows = result.fetchall()
                if not rows:
                    self.logger.warning(f"[{target_date}] 후보 종목 없음 (기술적 지표 데이터 확인 필요)")
                    return pd.DataFrame()

                df = pd.DataFrame(rows, columns=result.keys())
                self.logger.info(f"[{target_date}] 후보 조회: {len(df)}건 (거래대금 TOP 60 필터 적용)")
                return df
        except Exception as e:
            self.logger.error(f"후보 조회 실패: {e}")
            return pd.DataFrame()

    # ── 선정 ──

    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        """스코어링 후 상위 TARGET_COUNT 종목 선정"""
        if df.empty:
            return df

        df = df.copy()
        df['strategy_score'] = df.apply(self._score, axis=1)

        before = len(df)
        df = df[df['strategy_score'] >= MIN_SCORE]
        self.logger.info(f"최소 점수 필터({MIN_SCORE}점): {before}건 → {len(df)}건")

        if df.empty:
            return df

        df = (
            df
            .sort_values(
                ['strategy_score', 'complex_pattern_score'],
                ascending=[False, False]
            )
            .head(TARGET_COUNT)
            .reset_index(drop=True)
        )

        self.logger.info(
            f"최종 선정: {len(df)}건 "
            f"(최고 {df['strategy_score'].max()}점 / 최저 {df['strategy_score'].min()}점)"
        )
        return df

    # ── 저장 ──

    def save_simulation_buy(self, candidates: pd.DataFrame, trade_date: date) -> int:
        """시뮬레이션 매수 저장 (side=BUY, realized_pnl=0)"""
        if candidates.empty:
            return 0

        saved = 0
        now = datetime.now()

        try:
            with self.engine.begin() as conn:
                for _, row in candidates.iterrows():
                    price = float(row['close_price'])
                    commission = round(price * COMMISSION_RATE, 2)

                    conn.execute(text(UPSERT_SIMULATION_TRADE), {
                        'trade_date':   trade_date,
                        'short_code':   row['short_code'],
                        'side':         'BUY',
                        'quantity':     1,
                        'price':        price,
                        'commission':   commission,
                        'tax':          0.0,
                        'slippage':     0.0,
                        'realized_pnl': 0.0,
                        'created_at':   now,
                    })
                    saved += 1

            self.logger.info(f"시뮬레이션 매수 {saved}건 저장 완료")
        except Exception as e:
            self.logger.error(f"시뮬레이션 저장 실패: {e}")

        return saved

    # ── 결과 출력 ──

    def _print_result(self, df: pd.DataFrame, target_date: date):
        header = (
            f"\n{'='*75}\n"
            f"  종가 매수 대상 [{target_date}]  ({len(df)}종목)  ★ 거래대금 TOP 60 필터 적용\n"
            f"  목표가 +{TARGET_PROFIT_RATE*100:.0f}%  /  손절가 {STOP_LOSS_RATE*100:.0f}%\n"
            f"{'='*75}\n"
            f"{'순위':<4} {'종목명':<14} {'코드':<8} {'시장':<6} "
            f"{'종가':>8} {'점수':>4} {'신호':>10} {'RSI':>6} {'거래량비율':>8} {'대금순위':>6}\n"
            f"{'-'*75}"
        )
        rows = []
        for i, row in df.iterrows():
            target_price = int(row['close_price'] * (1 + TARGET_PROFIT_RATE))
            stop_price   = int(row['close_price'] * (1 + STOP_LOSS_RATE))
            rsi_val      = f"{float(row['rsi_14']):.1f}" if row.get('rsi_14') is not None else '-'
            # 저장값은 퍼센트다. 화면에는 배수로 보여 준다 (104.08 → 1.04배)
            vol_val      = f"{float(row['volume_ratio']) / VOLUME_RATIO_SCALE:.2f}" if row.get('volume_ratio') is not None else '-'
            rank_val     = f"#{int(row['trading_value_rank'])}" if row.get('trading_value_rank') is not None else '-'
            tv_val       = f"{int(row['trading_value'])//100_000_000:,}억" if row.get('trading_value') else '-'

            rows.append(
                f"{i+1:<4} {str(row['korean_name']):<14} {row['short_code']:<8} "
                f"{str(row['market']):<6} {int(row['close_price']):>8,} "
                f"{int(row['strategy_score']):>4} {str(row['complex_signal']):>10} "
                f"{rsi_val:>6} {vol_val:>8} {rank_val:>6}"
            )
            rows.append(
                f"       목표가: {target_price:,}  손절가: {stop_price:,}  거래대금: {tv_val}"
            )

        footer = f"{'='*65}"
        self.logger.info("\n".join([header] + rows + [footer]))

    # ── 메인 ──

    def run(self, target_date: date = None, dry_run: bool = False) -> list:
        """
        전략 실행

        Args:
            target_date: 기준일 (None이면 오늘)
            dry_run: True면 저장 없이 결과만 출력

        Returns:
            선정 종목 리스트 (dict)
        """
        if target_date is None:
            target_date = date.today()

        self.logger.info(
            f"====== 종가 베팅 전략 시작 [{target_date}] "
            f"{'(dry-run)' if dry_run else ''} ======"
        )

        df = self.get_candidates(target_date)
        if df.empty:
            return []

        selected = self.select_top(df)
        if selected.empty:
            self.logger.warning("선정 종목 없음 - 조건 미달")
            return []

        self._print_result(selected, target_date)

        if not dry_run:
            self.save_simulation_buy(selected, target_date)

        return selected.to_dict('records')


def main():
    parser = argparse.ArgumentParser(description='종가 베팅 전략')
    parser.add_argument('--date', help='기준일 (YYYY-MM-DD, 기본: 오늘)')
    parser.add_argument('--dry-run', action='store_true', help='저장 없이 결과만 출력')
    args = parser.parse_args()

    target_date = date.fromisoformat(args.date) if args.date else date.today()

    strategy = ClosingPriceStrategy()
    strategy.run(target_date=target_date, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
