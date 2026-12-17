"""
시각화 - 차트 생성
"""

import os
import sys
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging

logger = set_logging('ml_trading')

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    logger.warning("Plotly not installed. Visualization features will be limited.")


class Visualizer:
    """시각화 클래스"""

    def __init__(self, output_dir: str = 'ml_trading/outputs/charts'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def plot_equity_curve(
            self,
            equity_df: pd.DataFrame,
            benchmark_df: Optional[pd.DataFrame] = None,
            title: str = "Portfolio Equity Curve",
            save_path: Optional[str] = None
    ) -> Optional[go.Figure]:
        """
        자산 곡선 차트

        Args:
            equity_df: 자산 기록 DataFrame (date, equity 컬럼)
            benchmark_df: 벤치마크 DataFrame (옵션)
            title: 차트 제목
            save_path: 저장 경로

        Returns:
            Plotly Figure 객체
        """
        if not PLOTLY_AVAILABLE:
            logger.warning("Plotly not available for visualization")
            return None

        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.7, 0.3],
            subplot_titles=('Equity Curve', 'Drawdown')
        )

        # 자산 곡선
        fig.add_trace(
            go.Scatter(
                x=equity_df['date'],
                y=equity_df['equity'],
                name='Portfolio',
                line=dict(color='blue', width=2)
            ),
            row=1, col=1
        )

        # 벤치마크 (있으면)
        if benchmark_df is not None and len(benchmark_df) > 0:
            # 초기값 정규화
            normalized = benchmark_df['close'] / benchmark_df['close'].iloc[0] * equity_df['equity'].iloc[0]
            fig.add_trace(
                go.Scatter(
                    x=benchmark_df['date'],
                    y=normalized,
                    name='Benchmark',
                    line=dict(color='gray', width=1, dash='dash')
                ),
                row=1, col=1
            )

        # 낙폭 차트
        cummax = equity_df['equity'].cummax()
        drawdown = (equity_df['equity'] - cummax) / cummax * 100

        fig.add_trace(
            go.Scatter(
                x=equity_df['date'],
                y=drawdown,
                name='Drawdown',
                fill='tozeroy',
                line=dict(color='red', width=1)
            ),
            row=2, col=1
        )

        fig.update_layout(
            title=title,
            height=600,
            showlegend=True,
            legend=dict(x=0, y=1),
            xaxis2_title='Date',
            yaxis_title='Equity (KRW)',
            yaxis2_title='Drawdown (%)'
        )

        if save_path:
            fig.write_html(save_path)
            logger.info(f"Equity curve saved to {save_path}")

        return fig

    def plot_monthly_returns(
            self,
            equity_df: pd.DataFrame,
            title: str = "Monthly Returns Heatmap",
            save_path: Optional[str] = None
    ) -> Optional[go.Figure]:
        """
        월별 수익률 히트맵

        Args:
            equity_df: 자산 기록 DataFrame
            title: 차트 제목
            save_path: 저장 경로

        Returns:
            Plotly Figure 객체
        """
        if not PLOTLY_AVAILABLE:
            return None

        df = equity_df.copy()
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')

        # 월별 수익률 계산
        monthly = df['equity'].resample('M').last().pct_change() * 100

        # 연도/월로 피벗
        monthly_df = pd.DataFrame({
            'year': monthly.index.year,
            'month': monthly.index.month,
            'return': monthly.values
        })

        pivot = monthly_df.pivot(index='year', columns='month', values='return')

        # 히트맵
        fig = go.Figure(data=go.Heatmap(
            z=pivot.values,
            x=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
               'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
            y=pivot.index,
            colorscale='RdYlGn',
            zmid=0,
            text=np.round(pivot.values, 1),
            texttemplate='%{text:.1f}%',
            textfont=dict(size=10),
            hoverongaps=False
        ))

        fig.update_layout(
            title=title,
            xaxis_title='Month',
            yaxis_title='Year',
            height=400
        )

        if save_path:
            fig.write_html(save_path)
            logger.info(f"Monthly returns saved to {save_path}")

        return fig

    def plot_trade_analysis(
            self,
            trades_df: pd.DataFrame,
            title: str = "Trade Analysis",
            save_path: Optional[str] = None
    ) -> Optional[go.Figure]:
        """
        거래 분석 차트

        Args:
            trades_df: 거래 기록 DataFrame
            title: 차트 제목
            save_path: 저장 경로

        Returns:
            Plotly Figure 객체
        """
        if not PLOTLY_AVAILABLE:
            return None

        if trades_df.empty:
            return None

        sell_trades = trades_df[trades_df['side'] == 'SELL'].copy()

        if sell_trades.empty:
            return None

        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                'P&L Distribution',
                'Cumulative P&L',
                'Trade by Stock',
                'Win/Loss Ratio'
            )
        )

        # 1. P&L 분포
        fig.add_trace(
            go.Histogram(
                x=sell_trades['realized_pnl'],
                name='P&L Distribution',
                marker_color='blue',
                opacity=0.7
            ),
            row=1, col=1
        )

        # 2. 누적 P&L
        sell_trades = sell_trades.sort_values('trade_date')
        cumulative_pnl = sell_trades['realized_pnl'].cumsum()

        fig.add_trace(
            go.Scatter(
                x=sell_trades['trade_date'],
                y=cumulative_pnl,
                name='Cumulative P&L',
                line=dict(color='green', width=2)
            ),
            row=1, col=2
        )

        # 3. 종목별 거래 수
        stock_trades = sell_trades.groupby('short_code').size().sort_values(ascending=True)

        fig.add_trace(
            go.Bar(
                x=stock_trades.values,
                y=stock_trades.index,
                orientation='h',
                name='Trades by Stock',
                marker_color='orange'
            ),
            row=2, col=1
        )

        # 4. 승/패 비율
        wins = (sell_trades['realized_pnl'] > 0).sum()
        losses = (sell_trades['realized_pnl'] <= 0).sum()

        fig.add_trace(
            go.Pie(
                labels=['Win', 'Loss'],
                values=[wins, losses],
                marker_colors=['green', 'red'],
                name='Win/Loss Ratio'
            ),
            row=2, col=2
        )

        fig.update_layout(
            title=title,
            height=700,
            showlegend=False
        )

        if save_path:
            fig.write_html(save_path)
            logger.info(f"Trade analysis saved to {save_path}")

        return fig

    def plot_feature_importance(
            self,
            importance_df: pd.DataFrame,
            top_n: int = 20,
            title: str = "Feature Importance",
            save_path: Optional[str] = None
    ) -> Optional[go.Figure]:
        """
        피처 중요도 차트

        Args:
            importance_df: 피처 중요도 DataFrame
            top_n: 상위 N개 피처
            title: 차트 제목
            save_path: 저장 경로

        Returns:
            Plotly Figure 객체
        """
        if not PLOTLY_AVAILABLE:
            return None

        top_features = importance_df.head(top_n).sort_values('importance')

        fig = go.Figure(go.Bar(
            x=top_features['importance'],
            y=top_features['feature'],
            orientation='h',
            marker_color='steelblue'
        ))

        fig.update_layout(
            title=title,
            xaxis_title='Importance',
            yaxis_title='Feature',
            height=max(400, top_n * 20)
        )

        if save_path:
            fig.write_html(save_path)
            logger.info(f"Feature importance saved to {save_path}")

        return fig

    def create_report(
            self,
            backtest_results: Dict,
            metrics: Dict,
            model_importance: Optional[pd.DataFrame] = None,
            report_name: str = "backtest_report"
    ) -> str:
        """
        전체 보고서 생성

        Args:
            backtest_results: 백테스트 결과
            metrics: 성과 지표
            model_importance: 피처 중요도
            report_name: 보고서 파일명

        Returns:
            보고서 HTML 경로
        """
        equity_df = backtest_results.get('equity_df', pd.DataFrame())
        trades_df = backtest_results.get('trades_df', pd.DataFrame())

        # 개별 차트 생성
        charts = []

        if len(equity_df) > 0:
            eq_fig = self.plot_equity_curve(equity_df)
            if eq_fig:
                charts.append(('Equity Curve', eq_fig))

            monthly_fig = self.plot_monthly_returns(equity_df)
            if monthly_fig:
                charts.append(('Monthly Returns', monthly_fig))

        if len(trades_df) > 0:
            trade_fig = self.plot_trade_analysis(trades_df)
            if trade_fig:
                charts.append(('Trade Analysis', trade_fig))

        if model_importance is not None:
            imp_fig = self.plot_feature_importance(model_importance)
            if imp_fig:
                charts.append(('Feature Importance', imp_fig))

        # HTML 보고서 생성
        report_path = self.output_dir / f"{report_name}.html"

        html_content = f"""
        <html>
        <head>
            <title>Backtest Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                h1 {{ color: #333; }}
                h2 {{ color: #666; border-bottom: 1px solid #ddd; padding-bottom: 5px; }}
                .metrics {{ display: flex; flex-wrap: wrap; gap: 20px; }}
                .metric-box {{ background: #f5f5f5; padding: 15px; border-radius: 5px; min-width: 150px; }}
                .metric-value {{ font-size: 24px; font-weight: bold; color: #333; }}
                .metric-label {{ font-size: 12px; color: #666; }}
                .chart-container {{ margin: 20px 0; }}
            </style>
        </head>
        <body>
            <h1>Backtest Report</h1>

            <h2>Performance Summary</h2>
            <div class="metrics">
                <div class="metric-box">
                    <div class="metric-value">{metrics.get('total_return', 0):.2f}%</div>
                    <div class="metric-label">Total Return</div>
                </div>
                <div class="metric-box">
                    <div class="metric-value">{metrics.get('sharpe_ratio', 0):.2f}</div>
                    <div class="metric-label">Sharpe Ratio</div>
                </div>
                <div class="metric-box">
                    <div class="metric-value">{metrics.get('max_drawdown', 0):.2f}%</div>
                    <div class="metric-label">Max Drawdown</div>
                </div>
                <div class="metric-box">
                    <div class="metric-value">{metrics.get('win_rate', 0):.1f}%</div>
                    <div class="metric-label">Win Rate</div>
                </div>
                <div class="metric-box">
                    <div class="metric-value">{metrics.get('total_trades', 0)}</div>
                    <div class="metric-label">Total Trades</div>
                </div>
            </div>
        """

        # 차트 추가
        for title, fig in charts:
            html_content += f"""
            <h2>{title}</h2>
            <div class="chart-container">
                {fig.to_html(full_html=False, include_plotlyjs='cdn')}
            </div>
            """

        html_content += """
        </body>
        </html>
        """

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        logger.info(f"Report saved to {report_path}")
        return str(report_path)


if __name__ == "__main__":
    # 테스트
    np.random.seed(42)

    # 가상 데이터
    dates = pd.date_range('2023-01-01', periods=252, freq='B')
    returns = np.random.normal(0.0005, 0.02, 252)
    equity = 100_000_000 * (1 + returns).cumprod()

    equity_df = pd.DataFrame({
        'date': dates,
        'equity': equity
    })

    # 시각화
    viz = Visualizer()

    if PLOTLY_AVAILABLE:
        fig = viz.plot_equity_curve(equity_df, save_path='ml_trading/outputs/charts/test_equity.html')
        print("Equity curve chart created")

        monthly_fig = viz.plot_monthly_returns(equity_df, save_path='ml_trading/outputs/charts/test_monthly.html')
        print("Monthly returns chart created")
    else:
        print("Plotly not installed. Install with: pip install plotly")
