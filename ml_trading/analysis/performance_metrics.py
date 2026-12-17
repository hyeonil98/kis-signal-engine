"""
성과 지표 계산 - 수익률, 샤프비율, MDD 등
"""

import os
import sys
from typing import Dict, Optional

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging

logger = set_logging('ml_trading')


class PerformanceMetrics:
    """성과 지표 계산 클래스"""

    def __init__(self, risk_free_rate: float = 0.03):
        """
        Args:
            risk_free_rate: 무위험 이자율 (연율, 기본 3%)
        """
        self.risk_free_rate = risk_free_rate

    def calculate_all(self, backtest_results: Dict) -> Dict:
        """
        모든 성과 지표 계산

        Args:
            backtest_results: 백테스트 결과 딕셔너리

        Returns:
            성과 지표 딕셔너리
        """
        equity_df = backtest_results.get('equity_df', pd.DataFrame())
        trades_df = backtest_results.get('trades_df', pd.DataFrame())
        daily_returns = backtest_results.get('daily_returns', np.array([]))
        summary = backtest_results.get('summary', {})

        metrics = {}

        # 수익률 지표
        metrics['total_return'] = summary.get('total_return_pct', 0)
        metrics['cagr'] = self._calculate_cagr(equity_df)

        # 리스크 지표
        if len(daily_returns) > 0:
            metrics['volatility'] = self._calculate_volatility(daily_returns)
            metrics['sharpe_ratio'] = self._calculate_sharpe_ratio(daily_returns)
            metrics['sortino_ratio'] = self._calculate_sortino_ratio(daily_returns)
        else:
            metrics['volatility'] = 0
            metrics['sharpe_ratio'] = 0
            metrics['sortino_ratio'] = 0

        # 낙폭 지표
        if len(equity_df) > 0:
            mdd_info = self._calculate_max_drawdown(equity_df['equity'])
            metrics['max_drawdown'] = mdd_info['max_drawdown']
            metrics['max_drawdown_duration'] = mdd_info['duration']
        else:
            metrics['max_drawdown'] = 0
            metrics['max_drawdown_duration'] = 0

        # 거래 지표
        if len(trades_df) > 0:
            trade_metrics = self._calculate_trade_metrics(trades_df)
            metrics.update(trade_metrics)
        else:
            metrics['win_rate'] = 0
            metrics['profit_factor'] = 0
            metrics['avg_profit'] = 0
            metrics['avg_loss'] = 0
            metrics['avg_trade_return'] = 0

        # Calmar 비율
        if metrics['max_drawdown'] != 0:
            metrics['calmar_ratio'] = metrics['cagr'] / abs(metrics['max_drawdown'])
        else:
            metrics['calmar_ratio'] = 0

        return metrics

    def _calculate_cagr(self, equity_df: pd.DataFrame) -> float:
        """연평균 복리 수익률 (CAGR)"""
        if len(equity_df) < 2:
            return 0

        start_value = equity_df['equity'].iloc[0]
        end_value = equity_df['equity'].iloc[-1]
        days = (equity_df['date'].iloc[-1] - equity_df['date'].iloc[0]).days

        if days <= 0 or start_value <= 0:
            return 0

        years = days / 365.0
        cagr = (end_value / start_value) ** (1 / years) - 1
        return cagr * 100

    def _calculate_volatility(self, daily_returns: np.ndarray) -> float:
        """연율화 변동성"""
        if len(daily_returns) == 0:
            return 0
        return np.std(daily_returns) * np.sqrt(252) * 100

    def _calculate_sharpe_ratio(self, daily_returns: np.ndarray) -> float:
        """샤프 비율"""
        if len(daily_returns) == 0:
            return 0

        daily_rf = self.risk_free_rate / 252
        excess_returns = daily_returns - daily_rf

        if np.std(excess_returns) == 0:
            return 0

        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)

    def _calculate_sortino_ratio(self, daily_returns: np.ndarray) -> float:
        """소르티노 비율 (하방 리스크만 고려)"""
        if len(daily_returns) == 0:
            return 0

        daily_rf = self.risk_free_rate / 252
        excess_returns = daily_returns - daily_rf

        downside_returns = excess_returns[excess_returns < 0]
        if len(downside_returns) == 0 or np.std(downside_returns) == 0:
            return 0

        downside_std = np.std(downside_returns)
        return np.mean(excess_returns) / downside_std * np.sqrt(252)

    def _calculate_max_drawdown(self, equity_series: pd.Series) -> Dict:
        """최대 낙폭 (MDD) 계산"""
        if len(equity_series) == 0:
            return {'max_drawdown': 0, 'duration': 0}

        # 누적 최고점
        cummax = equity_series.cummax()

        # 낙폭
        drawdown = (equity_series - cummax) / cummax * 100

        # 최대 낙폭
        max_dd = drawdown.min()

        # 낙폭 기간 계산
        is_in_drawdown = drawdown < 0
        dd_start = None
        max_duration = 0
        current_duration = 0

        for i, in_dd in enumerate(is_in_drawdown):
            if in_dd:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0

        return {
            'max_drawdown': max_dd,
            'duration': max_duration
        }

    def _calculate_trade_metrics(self, trades_df: pd.DataFrame) -> Dict:
        """거래 관련 지표 계산"""
        if trades_df.empty:
            return {}

        # 매도 거래만 (실현 손익이 있는)
        sell_trades = trades_df[trades_df['side'] == 'SELL'].copy()

        if sell_trades.empty:
            return {
                'win_rate': 0,
                'profit_factor': 0,
                'avg_profit': 0,
                'avg_loss': 0,
                'avg_trade_return': 0
            }

        # 승률
        winning_trades = sell_trades[sell_trades['realized_pnl'] > 0]
        losing_trades = sell_trades[sell_trades['realized_pnl'] < 0]

        win_rate = len(winning_trades) / len(sell_trades) * 100 if len(sell_trades) > 0 else 0

        # 손익비 (Profit Factor)
        total_profit = winning_trades['realized_pnl'].sum() if len(winning_trades) > 0 else 0
        total_loss = abs(losing_trades['realized_pnl'].sum()) if len(losing_trades) > 0 else 0

        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')

        # 평균 수익/손실
        avg_profit = winning_trades['realized_pnl'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['realized_pnl'].mean() if len(losing_trades) > 0 else 0

        # 평균 거래 수익률
        avg_trade_return = sell_trades['realized_pnl'].mean()

        return {
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_profit': avg_profit,
            'avg_loss': avg_loss,
            'avg_trade_return': avg_trade_return,
            'total_trades': len(sell_trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades)
        }

    def print_metrics(self, metrics: Dict) -> None:
        """성과 지표 출력"""
        print("\n" + "=" * 50)
        print("PERFORMANCE METRICS")
        print("=" * 50)

        print("\n[수익률 지표]")
        print(f"  Total Return: {metrics.get('total_return', 0):.2f}%")
        print(f"  CAGR: {metrics.get('cagr', 0):.2f}%")

        print("\n[리스크 지표]")
        print(f"  Volatility (연): {metrics.get('volatility', 0):.2f}%")
        print(f"  Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}")
        print(f"  Sortino Ratio: {metrics.get('sortino_ratio', 0):.2f}")
        print(f"  Calmar Ratio: {metrics.get('calmar_ratio', 0):.2f}")

        print("\n[낙폭 지표]")
        print(f"  Max Drawdown: {metrics.get('max_drawdown', 0):.2f}%")
        print(f"  Max DD Duration: {metrics.get('max_drawdown_duration', 0)} days")

        print("\n[거래 지표]")
        print(f"  Win Rate: {metrics.get('win_rate', 0):.2f}%")
        print(f"  Profit Factor: {metrics.get('profit_factor', 0):.2f}")
        print(f"  Avg Profit: {metrics.get('avg_profit', 0):,.0f}")
        print(f"  Avg Loss: {metrics.get('avg_loss', 0):,.0f}")
        print(f"  Total Trades: {metrics.get('total_trades', 0)}")


if __name__ == "__main__":
    # 테스트 데이터
    np.random.seed(42)

    # 가상 자산 곡선
    dates = pd.date_range('2023-01-01', periods=252, freq='B')
    returns = np.random.normal(0.0005, 0.02, 252)
    equity = 100_000_000 * (1 + returns).cumprod()

    equity_df = pd.DataFrame({
        'date': dates,
        'equity': equity
    })

    # 가상 거래 기록
    trades = []
    for i in range(50):
        pnl = np.random.normal(100000, 500000)
        trades.append({
            'trade_date': dates[i * 5],
            'short_code': '005930',
            'side': 'SELL',
            'quantity': 100,
            'price': 70000,
            'commission': 1050,
            'tax': 16100,
            'slippage': 7000,
            'realized_pnl': pnl
        })

    trades_df = pd.DataFrame(trades)

    # 결과 딕셔너리
    results = {
        'equity_df': equity_df,
        'trades_df': trades_df,
        'daily_returns': returns,
        'summary': {'total_return_pct': (equity[-1] / 100_000_000 - 1) * 100}
    }

    # 성과 계산
    pm = PerformanceMetrics()
    metrics = pm.calculate_all(results)
    pm.print_metrics(metrics)
