"""
범용 백테스트 엔진 (멀티전략 지원)

모든 BaseClosingStrategy 구현체를 동일한 방식으로 백테스트합니다.
결과는 tb_backtest_results 테이블에 strategy_id와 함께 저장됩니다.

[청산 규칙]
  개별:
    · 갭다운 오픈 <= 손절가(-%)  → STOP_GAP
    · 갭업 오픈  >= 목표가(+%)   → TARGET_GAP
    · 장중 저가  <= 손절가        → STOP
    · 장중 고가  >= 목표가        → TARGET
    · 위 미해당                  → CLOSE (종가 청산)
  그룹:
    · 같은 날 선정 종목 중 하나라도 TARGET 달성
      → 손절 제외 나머지 종목 당일 종가 강제 청산 (GROUP_SELL)

실행:
  # 단일 전략
  python trading_scripts/backtest_engine.py --strategy bb_volume --start 2024-01-01 --end 2024-12-31
  python trading_scripts/backtest_engine.py --strategy scoring   --start 2024-01-01 --end 2024-12-31

  # 전략 비교 (모든 전략 한번에)
  python trading_scripts/backtest_engine.py --strategy all --start 2024-01-01 --end 2024-12-31

  # dry-run (저장 없이 결과만 출력)
  python trading_scripts/backtest_engine.py --strategy bb_volume --start 2024-01-01 --end 2024-12-31 --dry-run
"""
from __future__ import annotations

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
from datetime import date, datetime
from typing import Callable, Optional

import pandas as pd
from sqlalchemy import text

from db_utils.db_manager import engine
from db_utils.db_info import (
    SELECT_TRADING_DATES,
    SELECT_NEXT_DAY_PRICE,
    CREATE_BACKTEST_RESULTS,
    INSERT_BACKTEST_RESULT,
    SELECT_BACKTEST_RESULTS_SUMMARY,
)
from trading_scripts.strategies import REGISTRY
from trading_scripts.strategies.base_strategy import BaseClosingStrategy
from common_utils.log_config import set_logging


class BacktestEngine:
    """범용 백테스트 엔진 — BaseClosingStrategy 구현체라면 무엇이든 실행 가능"""

    def __init__(self, strategy: BaseClosingStrategy):
        self.strategy = strategy
        self.engine   = engine
        self.logger   = set_logging(
            log_type=f'backtest_{strategy.STRATEGY_ID}',
            enable_console=True,
        )

    # ── DB 초기화 ──

    def _init_db(self):
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_BACKTEST_RESULTS))

    # ── 영업일 목록 ──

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

    # ── 다음 영업일 OHLCV ──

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
            self.logger.warning(f"[{short_code}] 다음 영업일 가격 조회 실패: {e}")
            return None

    # ── 그룹 청산 시뮬레이션 ──

    def _simulate_group(self, group: list) -> list:
        """
        동일 날짜 선정 종목 그룹의 청산 시뮬레이션

        Args:
            group: [{'row': Series, 'next_day': dict}, ...]
        Returns:
            각 종목별 청산 결과 리스트
        """
        st  = self.strategy
        resolved = []

        for item in group:
            buy_price    = float(item['row']['close_price'])
            next_day     = item['next_day']
            target_price = buy_price * (1 + st.TARGET_PROFIT_RATE)
            stop_price   = buy_price * (1 + st.STOP_LOSS_RATE)

            next_open  = float(next_day['open'])
            next_high  = float(next_day['high'])
            next_low   = float(next_day['low'])
            next_close = float(next_day['close'])

            if next_open <= stop_price:
                exit_price, exit_type = next_open, 'STOP_GAP'
            elif next_open >= target_price:
                exit_price, exit_type = next_open, 'TARGET_GAP'
            elif next_low <= stop_price:
                exit_price, exit_type = stop_price, 'STOP'
            elif next_high >= target_price:
                exit_price, exit_type = target_price, 'TARGET'
            else:
                exit_price, exit_type = next_close, 'CLOSE'

            resolved.append({
                'row':        item['row'],
                'next_day':   next_day,
                'buy_price':  buy_price,
                'exit_price': exit_price,
                'exit_type':  exit_type,
            })

        # 그룹 트리거: 손절 제외 종목 중 TARGET 달성이 있으면 나머지 종가 청산
        stopped  = {'STOP', 'STOP_GAP'}
        targeted = {'TARGET', 'TARGET_GAP'}
        if any(r['exit_type'] in targeted for r in resolved):
            for r in resolved:
                if r['exit_type'] not in stopped and r['exit_type'] not in targeted:
                    r['exit_price'] = float(r['next_day']['close'])
                    r['exit_type']  = 'GROUP_SELL'

        return resolved

    # ── 손익 계산 ──

    def _calc_pnl(self, buy_price: float, exit_price: float) -> dict:
        st              = self.strategy
        commission_buy  = buy_price  * st.COMMISSION_RATE
        commission_sell = exit_price * st.COMMISSION_RATE
        tax             = exit_price * st.TAX_RATE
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
        try:
            with self.engine.begin() as conn:
                conn.execute(text(INSERT_BACKTEST_RESULT), {
                    **trade,
                    'created_at': datetime.now(),
                })
        except Exception as e:
            self.logger.error(f"[{trade['short_code']}] 저장 실패: {e}")

    # ── 성과 요약 ──

    def _print_summary(self, trades: list, start_date: date, end_date: date):
        if not trades:
            self.logger.info("체결 거래 없음")
            return

        df = pd.DataFrame(trades)
        total     = len(df)
        wins      = len(df[df['net_pnl'] > 0])
        losses    = total - wins
        win_rate  = wins / total * 100 if total else 0
        avg_pnl   = df['pnl_rate'].mean()
        total_pnl = df['net_pnl'].sum()
        max_pr    = df['pnl_rate'].max()
        min_pr    = df['pnl_rate'].min()

        exit_counts = df['exit_type'].value_counts().to_dict()
        cumulative  = df['net_pnl'].cumsum()
        max_dd      = (cumulative - cumulative.cummax()).min()

        st = self.strategy
        summary = [
            f"\n{'='*60}",
            f"  [{st.STRATEGY_NAME}] 백테스트 결과",
            f"  기간: {start_date} ~ {end_date}",
            f"  목표 +{st.TARGET_PROFIT_RATE*100:.0f}% / 손절 {st.STOP_LOSS_RATE*100:.0f}%",
            f"{'='*60}",
            f"  총 거래 수      : {total}건",
            f"  승률            : {win_rate:.1f}%  ({wins}승 {losses}패)",
            f"  평균 수익률     : {avg_pnl:+.2f}%",
            f"  최대 수익률     : {max_pr:+.2f}%",
            f"  최대 손실률     : {min_pr:+.2f}%",
            f"  누적 손익       : {total_pnl:+,.0f}원 (1주 기준)",
            f"  최대 낙폭(MDD)  : {max_dd:+,.0f}원",
            f"",
            f"  [청산 유형]",
            f"  목표가 청산     : {exit_counts.get('TARGET', 0) + exit_counts.get('TARGET_GAP', 0)}건",
            f"  그룹 강제 청산  : {exit_counts.get('GROUP_SELL', 0)}건",
            f"  손절 청산       : {exit_counts.get('STOP', 0) + exit_counts.get('STOP_GAP', 0)}건",
            f"  시간 청산       : {exit_counts.get('CLOSE', 0)}건",
            f"{'='*60}",
        ]
        self.logger.info("\n".join(summary))

        # 상위 수익 10건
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

    # ── 메인 실행 ──

    def run(
        self,
        start_date: date,
        end_date: date,
        dry_run: bool = False,
        on_progress: Optional[Callable[[int, int, date], None]] = None,
    ) -> list:
        """
        백테스트 실행

        Args:
            start_date:  시작일
            end_date:    종료일
            dry_run:     True면 저장 없이 결과만 반환
            on_progress: (현재, 전체, 날짜) 콜백. 웹 화면의 진행바가 이걸 쓴다 —
                         없으면 화면은 0% 에 멈춰 있다가 끝날 때 100% 로 점프한다.
                         300영업일 백테스트가 7분쯤 걸리므로 그동안 멈춘 것과
                         구분이 안 된다. 콜백이 실패해도 백테스트는 계속한다.
        Returns:
            전체 거래 결과 리스트 (dict)
        """
        st = self.strategy
        self.logger.info(
            f"====== [{st.STRATEGY_NAME}] 백테스트 시작 "
            f"[{start_date} ~ {end_date}] "
            f"{'(dry-run)' if dry_run else ''} ======"
        )

        if not dry_run:
            self._init_db()

        trading_dates = self._get_trading_dates(start_date, end_date)
        if not trading_dates:
            return []

        all_trades: list = []

        for i, trade_date in enumerate(trading_dates, 1):
            self.logger.info(f"[{i}/{len(trading_dates)}] {trade_date}")
            if on_progress:
                try:
                    on_progress(i, len(trading_dates), trade_date)
                except Exception:
                    pass   # 진행 보고가 백테스트를 멈추게 두지 않는다

            candidates_df = st.get_candidates(trade_date)
            selected      = st.select_top(candidates_df)
            if selected.empty:
                continue

            # 다음 영업일 OHLCV 조회
            group = []
            for _, row in selected.iterrows():
                next_day = self._get_next_day_price(row['short_code'], trade_date)
                if next_day is None:
                    self.logger.warning(
                        f"  [{row['short_code']}] 다음 영업일 데이터 없음 - 스킵"
                    )
                    continue
                group.append({'row': row, 'next_day': next_day})

            if not group:
                continue

            # 그룹 청산 시뮬레이션
            results = self._simulate_group(group)

            for r in results:
                row      = r['row']
                pnl_info = self._calc_pnl(r['buy_price'], r['exit_price'])
                trade = {
                    'strategy_id':   st.STRATEGY_ID,
                    'buy_date':      trade_date,
                    'sell_date':     r['next_day']['date'],
                    'short_code':    row['short_code'],
                    'korean_name':   row.get('korean_name', ''),
                    'market':        row.get('market', ''),
                    'buy_price':     r['buy_price'],
                    'exit_price':    r['exit_price'],
                    'exit_type':     r['exit_type'],
                    'strategy_score': float(row.get('strategy_score', 0)),
                    **pnl_info,
                }
                all_trades.append(trade)

                self.logger.info(
                    f"  [{row['short_code']}] {row.get('korean_name', '')} | "
                    f"매수 {int(r['buy_price']):,} → 청산 {int(r['exit_price']):,} "
                    f"({pnl_info['pnl_rate']:+.2f}%) [{r['exit_type']}]"
                )

                if not dry_run:
                    self._save_trade(trade)

        self._print_summary(all_trades, start_date, end_date)
        return all_trades


# ── 전략 비교 출력 ──

def _print_comparison(results_by_strategy: dict):
    """여러 전략 결과를 나란히 비교 출력"""
    print(f"\n{'='*70}")
    print(f"  전략 비교 요약")
    print(f"{'='*70}")
    print(f"{'전략':<22} {'거래수':>6} {'승률':>7} {'평균수익':>8} {'누적손익':>12} {'MDD':>10}")
    print(f"{'-'*70}")

    for strategy_id, trades in results_by_strategy.items():
        if not trades:
            print(f"{strategy_id:<22} {'데이터없음':>6}")
            continue
        df       = pd.DataFrame(trades)
        total    = len(df)
        wins     = len(df[df['net_pnl'] > 0])
        win_rate = wins / total * 100 if total else 0
        avg_pnl  = df['pnl_rate'].mean()
        total_pnl = df['net_pnl'].sum()
        cum = df['net_pnl'].cumsum()
        mdd = (cum - cum.cummax()).min()
        strat_name = REGISTRY[strategy_id].STRATEGY_NAME if strategy_id in REGISTRY else strategy_id
        print(
            f"{strat_name:<22} {total:>6,} {win_rate:>6.1f}% "
            f"{avg_pnl:>+7.2f}% {total_pnl:>+11,.0f}원 {mdd:>+9,.0f}원"
        )
    print(f"{'='*70}")


# ── CLI ──

def main():
    # DB 에 저장된 커스텀 전략을 먼저 REGISTRY 에 올린다.
    # 이게 없으면 화면에서 만든 전략을 CLI 로는 백테스트할 수 없었다 —
    # 코드에 박힌 bb_volume / scoring 만 --strategy 로 고를 수 있었다.
    try:
        from trading_scripts.strategies.db_loader import load_all
        REGISTRY.update(load_all())
    except Exception as e:
        print(f"[경고] DB 커스텀 전략 로드 실패 — 내장 전략만 사용합니다: {e}")

    parser = argparse.ArgumentParser(description='범용 백테스트 엔진')
    parser.add_argument(
        '--strategy',
        default='bb_volume',
        choices=list(REGISTRY.keys()) + ['all'],
        help=f'전략 선택: {list(REGISTRY.keys())} 또는 all (기본: bb_volume)',
    )
    parser.add_argument('--start',   required=True, help='시작일 (YYYY-MM-DD)')
    parser.add_argument('--end',     required=True, help='종료일 (YYYY-MM-DD)')
    parser.add_argument('--dry-run', action='store_true', help='저장 없이 결과만 출력')
    args = parser.parse_args()

    start_date = date.fromisoformat(args.start)
    end_date   = date.fromisoformat(args.end)

    strategy_ids = list(REGISTRY.keys()) if args.strategy == 'all' else [args.strategy]

    results_by_strategy: dict = {}
    for sid in strategy_ids:
        strategy = REGISTRY[sid]()
        engine_  = BacktestEngine(strategy)
        trades   = engine_.run(start_date, end_date, dry_run=args.dry_run)
        results_by_strategy[sid] = trades

    if len(strategy_ids) > 1:
        _print_comparison(results_by_strategy)


if __name__ == '__main__':
    main()
