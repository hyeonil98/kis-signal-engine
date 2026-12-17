"""
ML 모델 학습 스크립트
"""

import os
import sys
import argparse
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
from sqlalchemy import text

from common_utils.log_config import set_logging
from db_utils.db_manager import engine
from ml_trading.config.settings import ModelConfig
from ml_trading.data.data_loader import DataLoader
from ml_trading.data.feature_engineer import FeatureEngineer
from ml_trading.data.target_generator import TargetGenerator
from ml_trading.models.lgbm_model import LGBMModel

logger = set_logging('ml_trading', enable_console=True)


def save_predictions_to_db(
        predictions_df: pd.DataFrame,
        trade_dates: pd.Series,
        short_codes: pd.Series
) -> None:
    """예측 결과를 DB에 저장"""
    result_df = pd.DataFrame({
        'prediction_date': trade_dates.values,
        'short_code': short_codes.values,
        'predicted_class': predictions_df['predicted_class'].values,
        'prob_up': predictions_df['prob_up'].values,
        'signal': predictions_df['signal'].values
    })

    # 클래스 변환 (0->-1, 1->0, 2->1)
    class_map = {0: -1, 1: 0, 2: 1}
    result_df['predicted_class'] = result_df['predicted_class'].map(class_map)

    with engine.connect() as conn:
        # 테이블 생성 (없으면)
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS tb_ml_predictions (
                prediction_date DATE,
                short_code VARCHAR(10),
                predicted_class INT,
                prob_up DECIMAL(5,4),
                signal VARCHAR(20),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (prediction_date, short_code)
            )
        """))

        # 기존 데이터 삭제 후 삽입
        for _, row in result_df.iterrows():
            conn.execute(text("""
                INSERT INTO tb_ml_predictions
                (prediction_date, short_code, predicted_class, prob_up, signal)
                VALUES (:prediction_date, :short_code, :predicted_class, :prob_up, :signal)
                ON DUPLICATE KEY UPDATE
                    predicted_class = VALUES(predicted_class),
                    prob_up = VALUES(prob_up),
                    signal = VALUES(signal),
                    created_at = CURRENT_TIMESTAMP
            """), row.to_dict())

        conn.commit()

    logger.info(f"Saved {len(result_df)} predictions to DB")


def train_model(
        stocks: list = None,
        start_date: str = None,
        end_date: str = None,
        save_path: str = None,
        cross_validate: bool = True,
        save_predictions: bool = False
) -> dict:
    """
    모델 학습 메인 함수

    Args:
        stocks: 학습할 종목 리스트 (None이면 자동 선택)
        start_date: 시작일
        end_date: 종료일
        save_path: 모델 저장 경로
        cross_validate: 교차검증 수행 여부
        save_predictions: 예측 결과 DB 저장 여부

    Returns:
        학습 결과 딕셔너리
    """
    logger.info("=" * 50)
    logger.info("Starting model training...")
    logger.info("=" * 50)

    # 1. 데이터 로드
    loader = DataLoader()

    if stocks is None:
        stocks = loader.get_available_stocks(min_records=300)
        logger.info(f"Auto-selected {len(stocks)} stocks with sufficient data")

    df = loader.load_merged_data(
        short_codes=stocks,
        start_date=start_date,
        end_date=end_date
    )
    logger.info(f"Loaded data: {len(df)} records for {df['short_code'].nunique()} stocks")

    # 2. 피처 엔지니어링
    engineer = FeatureEngineer()
    df = engineer.create_all_features(df)

    # 3. 타겟 생성
    generator = TargetGenerator()
    df = generator.generate_target(df)

    # 4. NaN 제거
    feature_cols = engineer.get_feature_columns(df)
    df = df.dropna(subset=feature_cols + ['target'])
    logger.info(f"After cleaning: {len(df)} records")

    # 5. 학습/검증 분할 (시계열 기준)
    df = df.sort_values(['trade_date', 'short_code']).reset_index(drop=True)
    split_idx = int(len(df) * 0.8)

    train_df = df.iloc[:split_idx]
    val_df = df.iloc[split_idx:]

    X_train = train_df[feature_cols]
    y_train = train_df['target'].astype(int)
    X_val = val_df[feature_cols]
    y_val = val_df['target'].astype(int)

    logger.info(f"Train: {len(X_train)}, Validation: {len(X_val)}")

    # 6. 모델 학습
    model = LGBMModel()
    train_result = model.train(X_train, y_train, X_val, y_val)

    result = {
        'train_result': train_result,
        'train_size': len(X_train),
        'val_size': len(X_val),
        'feature_count': len(feature_cols),
        'stocks_count': df['short_code'].nunique(),
        'date_range': f"{df['trade_date'].min()} ~ {df['trade_date'].max()}"
    }

    # 7. 교차검증
    if cross_validate:
        logger.info("Running cross-validation...")
        X_all = df[feature_cols]
        y_all = df['target'].astype(int)
        cv_result = model.cross_validate(X_all, y_all, n_splits=5)
        result['cv_result'] = cv_result
        logger.info(f"CV Accuracy: {cv_result['accuracy_mean']:.4f} (+/- {cv_result['accuracy_std']:.4f})")
        logger.info(f"CV F1 Macro: {cv_result['f1_macro_mean']:.4f} (+/- {cv_result['f1_macro_std']:.4f})")

    # 8. 피처 중요도
    importance = model.get_feature_importance()
    result['top_features'] = importance.head(20).to_dict('records')
    logger.info("\nTop 10 Features:")
    for i, row in importance.head(10).iterrows():
        logger.info(f"  {i+1}. {row['feature']}: {row['importance']:.2f}")

    # 9. 모델 저장
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        model.save(save_path)
        result['model_path'] = save_path

    # 10. 예측 결과 저장
    if save_predictions:
        predictions = model.predict_with_signal(X_val)
        save_predictions_to_db(
            predictions,
            val_df['trade_date'],
            val_df['short_code']
        )

    logger.info("=" * 50)
    logger.info("Training completed!")
    logger.info("=" * 50)

    return result


def main():
    parser = argparse.ArgumentParser(description='Train ML model for stock prediction')
    parser.add_argument('--stocks', nargs='+', help='Stock codes to train on')
    parser.add_argument('--start-date', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--save-path', type=str,
                        default='ml_trading/saved_models/lgbm_model.pkl',
                        help='Path to save the trained model')
    parser.add_argument('--no-cv', action='store_true', help='Skip cross-validation')
    parser.add_argument('--save-predictions', action='store_true',
                        help='Save predictions to database')

    args = parser.parse_args()

    result = train_model(
        stocks=args.stocks,
        start_date=args.start_date,
        end_date=args.end_date,
        save_path=args.save_path,
        cross_validate=not args.no_cv,
        save_predictions=args.save_predictions
    )

    print("\n" + "=" * 50)
    print("TRAINING SUMMARY")
    print("=" * 50)
    print(f"Train size: {result['train_size']}")
    print(f"Validation size: {result['val_size']}")
    print(f"Features: {result['feature_count']}")
    print(f"Stocks: {result['stocks_count']}")
    print(f"Date range: {result['date_range']}")

    if 'cv_result' in result:
        print(f"\nCV Accuracy: {result['cv_result']['accuracy_mean']:.4f}")
        print(f"CV F1 Macro: {result['cv_result']['f1_macro_mean']:.4f}")

    print(f"\nValidation Accuracy: {result['train_result'].get('val_accuracy', 'N/A')}")


if __name__ == "__main__":
    main()
