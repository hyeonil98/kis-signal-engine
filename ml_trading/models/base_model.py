"""
ML 모델 추상 기본 클래스
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd


class BaseModel(ABC):
    """ML 모델 추상 기본 클래스"""

    def __init__(self, name: str = "base_model"):
        self.name = name
        self.model = None
        self.feature_names: List[str] = []
        self.is_trained: bool = False

    @abstractmethod
    def train(
            self,
            X_train: pd.DataFrame,
            y_train: pd.Series,
            X_val: Optional[pd.DataFrame] = None,
            y_val: Optional[pd.Series] = None
    ) -> Dict[str, Any]:
        """
        모델 학습

        Args:
            X_train: 학습 피처
            y_train: 학습 타겟
            X_val: 검증 피처 (옵션)
            y_val: 검증 타겟 (옵션)

        Returns:
            학습 결과 딕셔너리
        """
        pass

    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        클래스 예측

        Args:
            X: 피처 DataFrame

        Returns:
            예측 클래스 배열
        """
        pass

    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        클래스별 확률 예측

        Args:
            X: 피처 DataFrame

        Returns:
            클래스별 확률 배열 (n_samples, n_classes)
        """
        pass

    @abstractmethod
    def get_feature_importance(self) -> pd.DataFrame:
        """
        피처 중요도 반환

        Returns:
            피처명과 중요도가 담긴 DataFrame
        """
        pass

    @abstractmethod
    def save(self, path: str) -> None:
        """모델 저장"""
        pass

    @abstractmethod
    def load(self, path: str) -> None:
        """모델 로드"""
        pass

    def cross_validate(
            self,
            X: pd.DataFrame,
            y: pd.Series,
            n_splits: int = 5
    ) -> Dict[str, Any]:
        """
        시계열 교차검증

        Args:
            X: 피처 DataFrame
            y: 타겟 Series
            n_splits: fold 수

        Returns:
            교차검증 결과 딕셔너리
        """
        from sklearn.model_selection import TimeSeriesSplit
        from sklearn.metrics import accuracy_score, f1_score

        tscv = TimeSeriesSplit(n_splits=n_splits)
        results = {
            'accuracy': [],
            'f1_macro': [],
            'f1_weighted': []
        }

        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

            self.train(X_train, y_train, X_val, y_val)
            y_pred = self.predict(X_val)

            results['accuracy'].append(accuracy_score(y_val, y_pred))
            results['f1_macro'].append(f1_score(y_val, y_pred, average='macro'))
            results['f1_weighted'].append(f1_score(y_val, y_pred, average='weighted'))

        # 평균 및 표준편차 계산
        summary = {}
        for metric, values in results.items():
            summary[f'{metric}_mean'] = np.mean(values)
            summary[f'{metric}_std'] = np.std(values)
            summary[f'{metric}_values'] = values

        return summary
