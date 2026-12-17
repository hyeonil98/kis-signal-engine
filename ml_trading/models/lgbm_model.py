"""
LightGBM 분류 모델 구현
"""

import os
import sys
import pickle
from typing import Dict, List, Optional, Any

import numpy as np
import pandas as pd
import lightgbm as lgb

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging
from ml_trading.models.base_model import BaseModel
from ml_trading.config.settings import ModelConfig

logger = set_logging('ml_trading')


class LGBMModel(BaseModel):
    """LightGBM 분류 모델"""

    def __init__(self, config: Optional[ModelConfig] = None, name: str = "lgbm_model"):
        super().__init__(name)
        self.config = config or ModelConfig()
        self.model: Optional[lgb.Booster] = None
        self.best_iteration: int = 0

    def train(
            self,
            X_train: pd.DataFrame,
            y_train: pd.Series,
            X_val: Optional[pd.DataFrame] = None,
            y_val: Optional[pd.Series] = None
    ) -> Dict[str, Any]:
        """
        LightGBM 모델 학습

        Args:
            X_train: 학습 피처
            y_train: 학습 타겟
            X_val: 검증 피처 (옵션)
            y_val: 검증 타겟 (옵션)

        Returns:
            학습 결과 딕셔너리
        """
        self.feature_names = X_train.columns.tolist()

        # LightGBM 데이터셋 생성
        train_data = lgb.Dataset(X_train, label=y_train)

        valid_sets = [train_data]
        valid_names = ['train']

        if X_val is not None and y_val is not None:
            val_data = lgb.Dataset(X_val, label=y_val, reference=train_data)
            valid_sets.append(val_data)
            valid_names.append('valid')

        # 콜백 설정
        callbacks = [
            lgb.log_evaluation(period=100),
        ]

        if self.config.early_stopping_rounds > 0 and X_val is not None:
            callbacks.append(
                lgb.early_stopping(
                    stopping_rounds=self.config.early_stopping_rounds,
                    verbose=True
                )
            )

        # 학습
        self.model = lgb.train(
            params=self.config.lgbm_params,
            train_set=train_data,
            num_boost_round=self.config.num_boost_round,
            valid_sets=valid_sets,
            valid_names=valid_names,
            callbacks=callbacks
        )

        self.best_iteration = self.model.best_iteration
        self.is_trained = True

        # 학습 결과
        result = {
            'best_iteration': self.best_iteration,
            'feature_count': len(self.feature_names),
        }

        if X_val is not None and y_val is not None:
            y_pred = self.predict(X_val)
            from sklearn.metrics import accuracy_score, f1_score
            result['val_accuracy'] = accuracy_score(y_val, y_pred)
            result['val_f1_macro'] = f1_score(y_val, y_pred, average='macro')

        logger.info(f"Model trained: {result}")
        return result

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """클래스 예측"""
        if not self.is_trained:
            raise ValueError("Model not trained yet")

        proba = self.predict_proba(X)
        return np.argmax(proba, axis=1)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """클래스별 확률 예측"""
        if not self.is_trained:
            raise ValueError("Model not trained yet")

        return self.model.predict(X, num_iteration=self.best_iteration)

    def get_feature_importance(self) -> pd.DataFrame:
        """피처 중요도 반환"""
        if not self.is_trained:
            raise ValueError("Model not trained yet")

        importance = pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importance(importance_type='gain')
        })

        return importance.sort_values('importance', ascending=False).reset_index(drop=True)

    def save(self, path: str) -> None:
        """모델 저장"""
        if not self.is_trained:
            raise ValueError("Model not trained yet")

        model_data = {
            'model': self.model,
            'feature_names': self.feature_names,
            'best_iteration': self.best_iteration,
            'config': self.config,
            'name': self.name
        }

        with open(path, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"Model saved to {path}")

    def load(self, path: str) -> None:
        """모델 로드"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)

        self.model = model_data['model']
        self.feature_names = model_data['feature_names']
        self.best_iteration = model_data['best_iteration']
        self.config = model_data['config']
        self.name = model_data['name']
        self.is_trained = True

        logger.info(f"Model loaded from {path}")

    def generate_signal(self, prob_up: float, prob_down: float) -> str:
        """
        확률 기반 매매 신호 생성

        Args:
            prob_up: 상승 확률
            prob_down: 하락 확률

        Returns:
            매매 신호 (STRONG_BUY/BUY/HOLD/SELL/STRONG_SELL)
        """
        from ml_trading.config.settings import TradingConfig
        trading_config = TradingConfig()

        if prob_up >= trading_config.strong_buy_prob:
            return 'STRONG_BUY'
        elif prob_up >= trading_config.buy_prob:
            return 'BUY'
        elif prob_down >= trading_config.strong_sell_prob:
            return 'STRONG_SELL'
        elif prob_down >= trading_config.sell_prob:
            return 'SELL'
        else:
            return 'HOLD'

    def predict_with_signal(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        예측 및 매매 신호 생성

        Returns:
            예측 클래스, 확률, 신호가 담긴 DataFrame
        """
        proba = self.predict_proba(X)
        pred_class = np.argmax(proba, axis=1)

        result = pd.DataFrame({
            'predicted_class': pred_class,
            'prob_down': proba[:, 0],
            'prob_hold': proba[:, 1],
            'prob_up': proba[:, 2]
        })

        result['signal'] = result.apply(
            lambda row: self.generate_signal(row['prob_up'], row['prob_down']),
            axis=1
        )

        return result


if __name__ == "__main__":
    from ml_trading.data.data_loader import DataLoader
    from ml_trading.data.feature_engineer import FeatureEngineer
    from ml_trading.data.target_generator import TargetGenerator

    # 테스트
    loader = DataLoader()
    stocks = loader.get_available_stocks(min_records=300)[:5]

    if stocks:
        # 데이터 로드 및 전처리
        df = loader.load_merged_data(short_codes=stocks)

        engineer = FeatureEngineer()
        df = engineer.create_all_features(df)

        generator = TargetGenerator()
        df = generator.generate_target(df)

        # NaN 제거
        feature_cols = engineer.get_feature_columns(df)
        df = df.dropna(subset=feature_cols + ['target'])

        # 학습/검증 분할 (시계열)
        split_idx = int(len(df) * 0.8)
        train_df = df.iloc[:split_idx]
        val_df = df.iloc[split_idx:]

        X_train = train_df[feature_cols]
        y_train = train_df['target'].astype(int)
        X_val = val_df[feature_cols]
        y_val = val_df['target'].astype(int)

        # 모델 학습
        model = LGBMModel()
        result = model.train(X_train, y_train, X_val, y_val)
        print(f"\nTraining result: {result}")

        # 피처 중요도
        importance = model.get_feature_importance()
        print(f"\nTop 10 features:")
        print(importance.head(10))

        # 예측 및 신호
        predictions = model.predict_with_signal(X_val)
        print(f"\nSignal distribution:")
        print(predictions['signal'].value_counts())
