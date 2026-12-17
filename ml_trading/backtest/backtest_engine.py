"""
백테스트 엔진 - 시뮬레이션 매매 실행
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging
from db_utils.db_manager import engine
from ml_trading.config.settings import BacktestConfig, TradingConfig, ModelConfig
from ml_trading.backtest.portfolio import Portfolio
from ml_trading.models.lgbm_model import LGBMModel

logger = set_logging('ml_trading')


class BacktestEngine:
    """백테스트 엔진"""

    def __init__(
            self,
            model: LGBMModel,
            backtest_config: Optional[BacktestConfig] = None,
            trading_config: Optional[TradingConfig] = None
    ):
        self.model = model
        self.backtest_config = backtest_config or BacktestConfig()
        self.trading_config = trading_config or TradingConfig()
        self.portfolio: Optional[Portfolio] = None
        self.results: Dict = {}

    def run(
            self,
            data: pd.DataFrame,
            feature_cols: List[str],
            start_date: Optional[str] = None,
            end_date: Optional[str] = None
    ) -> Dict:
        """
        백테스트 실행

        Args:
            data: OHLCV + 피처 + 타겟이 포함된 DataFrame
            feature_cols: 피처 컬럼 리스트
            start_date: 시작일
            end_date: 종료일

        Returns:
            백테스트 결과 딕셔너리
        """
        logger.info("=" * 50)
        logger.info("Starting backtest...")
        logger.info("=" * 50)

        # 데이터 필터링
        df = data.copy()
        df = df.sort_values(['trade_date', 'short_code']).reset_index(drop=True)

        if start_date:
            df = df[df['trade_date'] >= pd.to_datetime(start_date)]
        if end_date:
            df = df[df['trade_date'] <= pd.to_datetime(end_date)]

        # 포트폴리오 초기화
        self.portfolio = Portfolio(
            initial_capital=self.backtest_config.initial_capital,
            backtest_config=self.backtest_config,
            trading_config=self.trading_config
        )

        # 날짜별 시뮬레이션
        dates = df['trade_date'].unique()
        logger.info(f"Backtest period: {dates[0]} ~ {dates[-1]} ({len(dates)} days)")

        for date in dates:
            self._process_day(df, date, feature_cols)

        # 결과 정리
        self.results = self._compile_results(df)

        logger.info("=" * 50)
        logger.info("Backtest completed!")
        logger.info("=" * 50)

        return self.results

    def _process_day(
            self,
            df: pd.DataFrame,
            date: pd.Timestamp,
            feature_cols: List[str]
    ) -> None:
        """일별 시뮬레이션 처리"""
        day_data = df[df['trade_date'] == date].copy()

        if day_data.empty:
            return

        # 현재가 딕셔너리
        current_prices = dict(zip(day_data['short_code'], day_data['close']))

        # 1. 매도 먼저 처리 (포지션 청산)
        self._process_sells(day_data, date, feature_cols, current_prices)

        # 2. 매수 처리
        self._process_buys(day_data, date, feature_cols, current_prices)

        # 3. 자산 기록
        self.portfolio.record_equity(date, current_prices)

    def _process_sells(
            self,
            day_data: pd.DataFrame,
            date: pd.Timestamp,
            feature_cols: List[str],
            current_prices: Dict[str, float]
    ) -> None:
        """매도 신호 처리"""
        positions_to_sell = []

        for code in list(self.portfolio.positions.keys()):
            stock_data = day_data[day_data['short_code'] == code]

            if stock_data.empty:
                continue

            # 예측
            X = stock_data[feature_cols]
            if X.isnull().any().any():
                continue

            predictions = self.model.predict_with_signal(X)
            signal = predictions['signal'].iloc[0]

            # 매도 신호
            if signal in ['SELL', 'STRONG_SELL']:
                positions_to_sell.append((code, current_prices[code]))

        # 매도 실행
        for code, price in positions_to_sell:
            self.portfolio.sell(date, code, price)

    def _process_buys(
            self,
            day_data: pd.DataFrame,
            date: pd.Timestamp,
            feature_cols: List[str],
            current_prices: Dict[str, float]
    ) -> None:
        """매수 신호 처리"""
        buy_candidates = []

        for _, row in day_data.iterrows():
            code = row['short_code']
            price = row['close']

            # 이미 포지션이 있으면 스킵
            if code in self.portfolio.positions:
                continue

            # 피처 추출
            X = day_data[day_data['short_code'] == code][feature_cols]
            if X.isnull().any().any():
                continue

            # 예측
            predictions = self.model.predict_with_signal(X)
            signal = predictions['signal'].iloc[0]
            prob_up = predictions['prob_up'].iloc[0]

            # 매수 신호
            if signal in ['BUY', 'STRONG_BUY']:
                buy_candidates.append({
                    'short_code': code,
                    'price': price,
                    'signal': signal,
                    'prob_up': prob_up
                })

        # 확률 높은 순으로 정렬
        buy_candidates.sort(key=lambda x: x['prob_up'], reverse=True)

        # 매수 실행
        for candidate in buy_candidates:
            code = candidate['short_code']
            price = candidate['price']

            # 매수 수량 계산 (종목당 최대 비중 고려)
            equity = self.portfolio.get_total_equity(current_prices)
            max_amount = equity * self.trading_config.max_position_per_stock
            quantity = int(max_amount / price)

            if quantity <= 0:
                continue

            # 매수 가능 여부 확인
            if self.portfolio.can_buy(code, price, quantity, current_prices):
                self.portfolio.buy(date, code, price, quantity)

    def _compile_results(self, df: pd.DataFrame) -> Dict:
        """결과 정리"""
        equity_df = self.portfolio.get_equity_df()
        trades_df = self.portfolio.get_trades_df()

        # 최종 현재가 (마지막 날 기준)
        last_date = df['trade_date'].max()
        last_day_data = df[df['trade_date'] == last_date]
        final_prices = dict(zip(last_day_data['short_code'], last_day_data['close']))

        # 포트폴리오 요약
        summary = self.portfolio.get_summary(final_prices)

        # 수익률 계산
        if len(equity_df) > 0:
            returns = equity_df['equity'].pct_change().dropna()
            daily_returns = returns.values
        else:
            daily_returns = np.array([])

        # 벤치마크 수익률 (데이터가 있으면)
        benchmark_return = None
        benchmark_code = self.backtest_config.benchmark_code
        benchmark_data = df[df['short_code'] == benchmark_code]
        if len(benchmark_data) > 0:
            first_price = benchmark_data['close'].iloc[0]
            last_price = benchmark_data['close'].iloc[-1]
            benchmark_return = (last_price / first_price - 1) * 100

        return {
            'summary': summary,
            'equity_df': equity_df,
            'trades_df': trades_df,
            'daily_returns': daily_returns,
            'benchmark_return': benchmark_return,
            'period': {
                'start': str(df['trade_date'].min()),
                'end': str(df['trade_date'].max()),
                'days': len(df['trade_date'].unique())
            }
        }

    def save_trades_to_db(self) -> None:
        """거래 기록을 DB에 저장"""
        if self.portfolio is None:
            return

        trades_df = self.portfolio.get_trades_df()
        if trades_df.empty:
            return

        with engine.connect() as conn:
            # 테이블 생성
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS tb_simulation_trades (
                    trade_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    trade_date DATE,
                    short_code VARCHAR(10),
                    side VARCHAR(10),
                    quantity INT,
                    price DECIMAL(12,2),
                    commission DECIMAL(12,2),
                    tax DECIMAL(12,2),
                    slippage DECIMAL(12,2),
                    realized_pnl DECIMAL(12,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """))

            # 데이터 삽입
            for _, row in trades_df.iterrows():
                conn.execute(text("""
                    INSERT INTO tb_simulation_trades
                    (trade_date, short_code, side, quantity, price, commission, tax, slippage, realized_pnl)
                    VALUES (:trade_date, :short_code, :side, :quantity, :price, :commission, :tax, :slippage, :realized_pnl)
                """), {
                    'trade_date': row['trade_date'],
                    'short_code': row['short_code'],
                    'side': row['side'],
                    'quantity': row['quantity'],
                    'price': row['price'],
                    'commission': row['commission'],
                    'tax': row['tax'],
                    'slippage': row['slippage'],
                    'realized_pnl': row['realized_pnl']
                })

            conn.commit()

        logger.info(f"Saved {len(trades_df)} trades to DB")

    def print_summary(self) -> None:
        """결과 요약 출력"""
        if not self.results:
            print("No results available. Run backtest first.")
            return

        summary = self.results['summary']
        period = self.results['period']

        print("\n" + "=" * 50)
        print("BACKTEST SUMMARY")
        print("=" * 50)
        print(f"Period: {period['start']} ~ {period['end']} ({period['days']} days)")
        print(f"\nInitial Capital: {summary['initial_capital']:,.0f}")
        print(f"Final Equity: {summary['final_equity']:,.0f}")
        print(f"Total P&L: {summary['total_pnl']:,.0f}")
        print(f"Total Return: {summary['total_return_pct']:.2f}%")

        if self.results['benchmark_return'] is not None:
            print(f"Benchmark Return: {self.results['benchmark_return']:.2f}%")
            excess = summary['total_return_pct'] - self.results['benchmark_return']
            print(f"Excess Return: {excess:.2f}%")

        print(f"\nTrade Count: {summary['trade_count']}")
        print(f"Total Commission: {summary['total_commission']:,.0f}")
        print(f"Total Tax: {summary['total_tax']:,.0f}")
        print(f"Final Position Count: {summary['position_count']}")


if __name__ == "__main__":
    from ml_trading.data.data_loader import DataLoader
    from ml_trading.data.feature_engineer import FeatureEngineer
    from ml_trading.data.target_generator import TargetGenerator

    # 데이터 로드
    loader = DataLoader()
    stocks = loader.get_available_stocks(min_records=300)[:10]

    if stocks:
        df = loader.load_merged_data(short_codes=stocks)

        # 피처 및 타겟 생성
        engineer = FeatureEngineer()
        df = engineer.create_all_features(df)

        generator = TargetGenerator()
        df = generator.generate_target(df)

        # NaN 제거
        feature_cols = engineer.get_feature_columns(df)
        df = df.dropna(subset=feature_cols + ['target'])

        # 학습/테스트 분할
        df = df.sort_values(['trade_date', 'short_code']).reset_index(drop=True)
        split_idx = int(len(df) * 0.7)
        train_df = df.iloc[:split_idx]
        test_df = df.iloc[split_idx:]

        # 모델 학습
        X_train = train_df[feature_cols]
        y_train = train_df['target'].astype(int)

        model = LGBMModel()
        model.train(X_train, y_train)

        # 백테스트
        backtest = BacktestEngine(model)
        results = backtest.run(test_df, feature_cols)

        backtest.print_summary()
