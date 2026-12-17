"""
종가 베팅 전략 백테스트
- 기간 내 매 영업일에 ClosingPriceStrategy 신호로 3종목 선정
- 종가 매수 → 다음날 청산 (그룹 연동 규칙 적용)

[청산 규칙]
  개별:
    · 다음날 저가 <= 손절가(-3%)  → 손절 청산 (STOP / STOP_GAP)
    · 다음날 고가 >= 목표가(+10%) → 목표가 청산 (TARGET / TARGET_GAP)
  그룹:
    · 3종목 중 1종목이라도 +10% 도달 → 나머지 2종목 즉시 종가 청산 (GROUP_SELL)
    · 단, 이미 손절된 종목은 GROUP_SELL 적용 안 함

실행:
  python trading_scripts/backtest_closing_strategy.py --start 2024-01-01 --end 2024-12-31
  python trading_scripts/backtest_closing_strategy.py --start 2024-01-01 --end 2024-12-31 --dry-run
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
from datetime import datetime, date
from typing import Optional

import pandas as pd
from sqlalchemy import text

from db_utils.db_manager import engine
from db_utils.db_info import (
    SELECT_TRADING_DATES,
    SELECT_NEXT_DAY_PRICE,
    UPSERT_SIMULATION_TRADE,
    CREATE_SIMULATION_TRADES,
)
from trading_scripts.closing_price_strategy import (
    ClosingPriceStrategy,
    TARGET_PROFIT_RATE,
    STOP_LOSS_RATE,
    COMMISSION_RATE,
    TAX_RATE,
)
from common_utils.log_config import set_logging


class BacktestClosingStrategy:
    """종가 베팅 전략 백테스트 (3종목 그룹 연동 청산)"""

    def __init__(self):
        self.engine = engine
        self.logger = set_logging(log_type='backtest_closing', enable_console=True)
        self.strategy = ClosingPriceStrategy()

    # ── DB 조회 ──

    def _get_trading_dates(self, start_date: date, end_date: date) -> list:
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_TRADING_DATES),
                    {'start_date': start_date, 'end_date': end_date}
                )
                dates = [row[0] for row in result.fetchall()]
            self.logger.info(f"영업일 {len(dates)}일 ({start_date} ~ {end_date})")
            return dates
        except Exception as e:
            self.logger.error(f"영업일 조회 실패: {e}")
            return []

    def _get_next_day_price(self, short_code: str, base_date: date) -> Optional[dict]:
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_NEXT_DAY_PRICE),
                    {'short_code': short_code, 'base_date': base_date}
                )
                row = result.fetchone()
                return dict(zip(result.keys(), row)) if row else None
        except Exception as e:
            self.logger.warning(f"[{short_code}] 다음날 가격 조회 실패: {e}")
            return None

    # ── 그룹 청산 시뮬레이션 ──

    def _simulate_group(self, group: list) -> list:
        """
        3종목 그룹 청산 시뮬레이션

        Args:
            group: [{'row': Series, 'next_day': dict}, ...]

        Returns:
            각 종목별 청산 결과 리스트
        """
        # 1단계: 각 종목 개별 청산 유형 결정 (stop / target / close)
        resolved = []
        for item in group:
            buy_price    = float(item['row']['close_price'])
            next_day     = item['next_day']
            target_price = buy_price * (1 + TARGET_PROFIT_RATE)
            stop_price   = buy_price * (1 + STOP_LOSS_RATE)

            next_open  = float(next_day['open'])
            next_high  = float(next_day['high'])
            next_low   = float(next_day['low'])
            next_close = float(next_day['close'])

            # 갭다운 손절
            if next_open <= stop_price:
                exit_price, exit_type = next_open, 'STOP_GAP'
            # 갭업 목표가
            elif next_open >= target_price:
                exit_price, exit_type = next_open, 'TARGET_GAP'
            # 장중 손절 (저가 기준 우선)
            elif next_low <= stop_price:
                exit_price, exit_type = stop_price, 'STOP'
            # 장중 목표가
            elif next_high >= target_price:
                exit_price, exit_type = target_price, 'TARGET'
            # 시간 청산
            else:
                exit_price, exit_type = next_close, 'CLOSE'

            resolved.append({
                'row':        item['row'],
                'next_day':   next_day,
                'buy_price':  buy_price,
                'exit_price': exit_price,
                'exit_type':  exit_type,
            })

        # 2단계: 그룹 트리거 확인 — 손절 제외 종목 중 TARGET 도달이 있는지
        stopped  = {'STOP', 'STOP_GAP'}
        targeted = {'TARGET', 'TARGET_GAP'}

        group_trigger = any(r['exit_type'] in targeted for r in resolved)

        # 3단계: 그룹 트리거 시 손절 제외 나머지 종목 → 종가 강제 청산
        if group_trigger:
            for r in resolved:
                if r['exit_type'] not in stopped and r['exit_type'] not in targeted:
                    r['exit_price'] = float(r['next_day']['close'])
                    r['exit_type']  = 'GROUP_SELL'

        return resolved

    # ── 손익 계산 ──

    def _calc_pnl(self, buy_price: float, exit_price: float) -> dict:
        commission_buy  = buy_price  * COMMISSION_RATE
        commission_sell = exit_price * COMMISSION_RATE
        tax             = exit_price * TAX_RATE
        net_pnl         = exit_price - buy_price - commission_buy - commission_sell - tax
        pnl_rate        = net_pnl / buy_price * 100
        return {
            'gross_pnl':  round(exit_price - buy_price, 2),
            'net_pnl':    round(net_pnl, 2),
            'pnl_rate':   round(pnl_rate, 4),
            'commission': round(commission_buy + commission_sell, 2),
            'tax':        round(tax, 2),
        }

    # ── DB 저장 ──

    def _save_trade(self, trade: dict):
        now = datetime.now()
        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_SIMULATION_TRADES))

                conn.execute(text(UPSERT_SIMULATION_TRADE), {
                    'trade_date':   trade['buy_date'],
                    'short_code':   trade['short_code'],
                    'side':         'BUY',
                    'quantity':     1,
                    'price':        trade['buy_price'],
                    'commission':   round(trade['buy_price'] * COMMISSION_RATE, 2),
                    'tax':          0.0,
                    'slippage':     0.0,
                    'realized_pnl': 0.0,
                    'created_at':   now,
                })
                conn.execute(text(UPSERT_SIMULATION_TRADE), {
                    'trade_date':   trade['sell_date'],
                    'short_code':   trade['short_code'],
                    'side':         'SELL',
                    'quantity':     1,
                    'price':        trade['exit_price'],
                    'commission':   round(trade['exit_price'] * COMMISSION_RATE, 2),
                    'tax':          round(trade['exit_price'] * TAX_RATE, 2),
                    'slippage':     0.0,
                    'realized_pnl': trade['net_pnl'],
                    'created_at':   now,
                })
        except Exception as e:
            self.logger.error(f"[{trade['short_code']}] 거래 저장 실패: {e}")

    # ── 성과 요약 ──

    def _print_summary(self, trades: list, start_date: date, end_date: date):
        if not trades:
            self.logger.info("체결 거래 없음")
            return

        df = pd.DataFrame(trades)
        total      = len(df)
        wins       = len(df[df['net_pnl'] > 0])
        losses     = len(df[df['net_pnl'] <= 0])
        win_rate   = wins / total * 100
        avg_pnl    = df['pnl_rate'].mean()
        total_pnl  = df['net_pnl'].sum()
        max_profit = df['pnl_rate'].max()
        max_loss   = df['pnl_rate'].min()

        exit_counts  = df['exit_type'].value_counts().to_dict()
        cumulative   = df['net_pnl'].cumsum()
        max_dd       = (cumulative - cumulative.cummax()).min()

        summary = [
            f"\n{'='*57}",
            f"  백테스트 결과  [{start_date} ~ {end_date}]",
            f"{'='*57}",
            f"  총 거래 수      : {total}건  ({total // 3}그룹)",
            f"  승률            : {win_rate:.1f}%  ({wins}승 {losses}패)",
            f"  평균 수익률     : {avg_pnl:+.2f}%",
            f"  최대 수익률     : {max_profit:+.2f}%",
            f"  최대 손실률     : {max_loss:+.2f}%",
            f"  누적 손익       : {total_pnl:+,.0f}원 (1주 기준)",
            f"  최대 낙폭(MDD)  : {max_dd:+,.0f}원",
            f"",
            f"  [청산 유형]",
            f"  목표가 청산     : {exit_counts.get('TARGET', 0) + exit_counts.get('TARGET_GAP', 0)}건",
            f"  그룹 강제 청산  : {exit_counts.get('GROUP_SELL', 0)}건",
            f"  손절 청산       : {exit_counts.get('STOP', 0) + exit_counts.get('STOP_GAP', 0)}건",
            f"  시간 청산       : {exit_counts.get('CLOSE', 0)}건",
            f"{'='*57}",
        ]
        self.logger.info("\n".join(summary))

        # 개별 거래 내역 (상위 수익 10건)
        header = (
            f"\n[개별 거래 내역 - 상위 수익 10건]\n"
            f"{'날짜':<12} {'종목코드':<10} {'매수가':>8} {'청산가':>8} "
            f"{'수익률':>7} {'청산유형'}"
        )
        rows = []
        for _, row in df.nlargest(10, 'pnl_rate').iterrows():
            rows.append(
                f"{str(row['buy_date']):<12} {row['short_code']:<10} "
                f"{int(row['buy_price']):>8,} {int(row['exit_price']):>8,} "
                f"{row['pnl_rate']:>+6.2f}%  {row['exit_type']}"
            )
        self.logger.info(header + "\n" + "\n".join(rows))

    # ── 메인 ──

    def run(
        self,
        start_date: date,
        end_date: date,
        dry_run: bool = False,
    ) -> list:
        self.logger.info(
            f"====== 백테스트 시작 [{start_date} ~ {end_date}] "
            f"목표 +{TARGET_PROFIT_RATE*100:.0f}% / 손절 {STOP_LOSS_RATE*100:.0f}% "
            f"{'(dry-run)' if dry_run else ''} ======"
        )

        trading_dates = self._get_trading_dates(start_date, end_date)
        if not trading_dates:
            return []

        all_trades = []

        for i, trade_date in enumerate(trading_dates, 1):
            self.logger.info(f"[{i}/{len(trading_dates)}] {trade_date}")

            candidates_df = self.strategy.get_candidates(trade_date)
            selected      = self.strategy.select_top(candidates_df)
            if selected.empty:
                continue

            # 다음날 가격 일괄 조회
            group = []
            for _, row in selected.iterrows():
                next_day = self._get_next_day_price(row['short_code'], trade_date)
                if next_day is None:
                    self.logger.warning(f"  [{row['short_code']}] 다음 영업일 데이터 없음 - 스킵")
                    continue
                group.append({'row': row, 'next_day': next_day})

            if not group:
                continue

            # 그룹 청산 시뮬레이션
            results = self._simulate_group(group)

            for r in results:
                row       = r['row']
                pnl_info  = self._calc_pnl(r['buy_price'], r['exit_price'])
                trade = {
                    'buy_date':       trade_date,
                    'sell_date':      r['next_day']['date'],
                    'short_code':     row['short_code'],
                    'korean_name':    row.get('korean_name', ''),
                    'market':         row.get('market', ''),
                    'buy_price':      r['buy_price'],
                    'exit_price':     r['exit_price'],
                    'exit_type':      r['exit_type'],
                    'strategy_score': int(row.get('strategy_score', 0)),
                    **pnl_info,
                }
                all_trades.append(trade)

                self.logger.info(
                    f"  [{row['short_code']}] {row.get('korean_name','')} | "
                    f"매수 {int(r['buy_price']):,} → 청산 {int(r['exit_price']):,} "
                    f"({pnl_info['pnl_rate']:+.2f}%) [{r['exit_type']}]"
                )

                if not dry_run:
                    self._save_trade(trade)

        self._print_summary(all_trades, start_date, end_date)
        return all_trades


def main():
    parser = argparse.ArgumentParser(description='종가 베팅 전략 백테스트')
    parser.add_argument('--start',   required=True,        help='시작일 (YYYY-MM-DD)')
    parser.add_argument('--end',     required=True,        help='종료일 (YYYY-MM-DD)')
    parser.add_argument('--dry-run', action='store_true',  help='저장 없이 결과만 출력')
    args = parser.parse_args()

    BacktestClosingStrategy().run(
        start_date=date.fromisoformat(args.start),
        end_date=date.fromisoformat(args.end),
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
