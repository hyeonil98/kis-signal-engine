"""
백테스트 실행 스크립트
"""

import os
import sys
import argparse
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd

from common_utils.log_config import set_logging
from ml_trading.config.settings import BacktestConfig, TradingConfig, ModelConfig
from ml_trading.data.data_loader import DataLoader
from ml_trading.data.feature_engineer import FeatureEngineer
from ml_trading.data.target_generator import TargetGenerator
from ml_trading.models.lgbm_model import LGBMModel
from ml_trading.backtest.backtest_engine import BacktestEngine
from ml_trading.analysis.performance_metrics import PerformanceMetrics

logger = set_logging('ml_trading', enable_console=True)


def run_backtest(
        model_path: str = None,
        stocks: list = None,
        start_date: str = None,
        end_date: str = None,
        train_ratio: float = 0.7,
        initial_capital: float = 100_000_000,
        save_trades: bool = False
) -> dict:
    """
    백테스트 실행 메인 함수

    Args:
        model_path: 저장된 모델 경로 (없으면 새로 학습)
        stocks: 종목 리스트
        start_date: 시작일
        end_date: 종료일
        train_ratio: 학습 데이터 비율 (모델 새로 학습 시)
        initial_capital: 초기 자본금
        save_trades: 거래 기록 DB 저장 여부

    Returns:
        백테스트 결과 딕셔너리
    """
    logger.info("=" * 50)
    logger.info("Starting backtest pipeline...")
    logger.info("=" * 50)

    # 1. 데이터 로드
    loader = DataLoader()

    if stocks is None:
        stocks = loader.get_available_stocks(min_records=300)
        logger.info(f"Auto-selected {len(stocks)} stocks")

    df = loader.load_merged_data(
        short_codes=stocks,
        start_date=start_date,
        end_date=end_date
    )

    # 2. 피처 엔지니어링
    engineer = FeatureEngineer()
    df = engineer.create_all_features(df)

    # 3. 타겟 생성
    generator = TargetGenerator()
    df = generator.generate_target(df)

    # 4. NaN 제거
    feature_cols = engineer.get_feature_columns(df)
    df = df.dropna(subset=feature_cols + ['target'])
    df = df.sort_values(['trade_date', 'short_code']).reset_index(drop=True)

    logger.info(f"Total data: {len(df)} records")

    # 5. 모델 로드 또는 학습
    model = LGBMModel()

    if model_path and Path(model_path).exists():
        logger.info(f"Loading model from {model_path}")
        model.load(model_path)
        test_df = df  # 전체 데이터로 백테스트
    else:
        logger.info("Training new model...")
        split_idx = int(len(df) * train_ratio)
        train_df = df.iloc[:split_idx]
        test_df = df.iloc[split_idx:]

        X_train = train_df[feature_cols]
        y_train = train_df['target'].astype(int)

        # 검증 데이터
        val_split = int(len(train_df) * 0.8)
        X_val = train_df.iloc[val_split:][feature_cols]
        y_val = train_df.iloc[val_split:]['target'].astype(int)

        model.train(X_train, y_train, X_val, y_val)

    logger.info(f"Test data: {len(test_df)} records")

    # 6. 백테스트 실행
    backtest_config = BacktestConfig(initial_capital=initial_capital)
    backtest = BacktestEngine(
        model=model,
        backtest_config=backtest_config
    )

    results = backtest.run(test_df, feature_cols)

    # 7. 성과 분석
    metrics = PerformanceMetrics()
    performance = metrics.calculate_all(results)
    results['performance'] = performance

    # 8. 거래 기록 저장
    if save_trades:
        backtest.save_trades_to_db()

    # 9. 결과 출력
    backtest.print_summary()
    metrics.print_metrics(performance)

    return results


def main():
    parser = argparse.ArgumentParser(description='Run backtest simulation')
    parser.add_argument('--model-path', type=str,
                        help='Path to saved model (if not provided, will train new model)')
    parser.add_argument('--stocks', nargs='+',
                        help='Stock codes to backtest')
    parser.add_argument('--start-date', type=str,
                        help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str,
                        help='End date (YYYY-MM-DD)')
    parser.add_argument('--train-ratio', type=float, default=0.7,
                        help='Training data ratio (default: 0.7)')
    parser.add_argument('--initial-capital', type=float, default=100_000_000,
                        help='Initial capital (default: 100,000,000)')
    parser.add_argument('--save-trades', action='store_true',
                        help='Save trades to database')

    args = parser.parse_args()

    results = run_backtest(
        model_path=args.model_path,
        stocks=args.stocks,
        start_date=args.start_date,
        end_date=args.end_date,
        train_ratio=args.train_ratio,
        initial_capital=args.initial_capital,
        save_trades=args.save_trades
    )

    # 자산 곡선 저장
    equity_df = results['equity_df']
    if len(equity_df) > 0:
        output_dir = Path('ml_trading/outputs')
        output_dir.mkdir(parents=True, exist_ok=True)

        equity_df.to_csv(output_dir / 'equity_curve.csv', index=False)
        logger.info(f"Equity curve saved to {output_dir / 'equity_curve.csv'}")

        # 거래 기록 저장
        trades_df = results['trades_df']
        if len(trades_df) > 0:
            trades_df.to_csv(output_dir / 'trades.csv', index=False)
            logger.info(f"Trades saved to {output_dir / 'trades.csv'}")


if __name__ == "__main__":
    main()
