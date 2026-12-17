"""
타겟 변수 생성 - N일 후 수익률 기반 분류
"""

import os
import sys
from typing import Optional

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging
from ml_trading.config.settings import ModelConfig

logger = set_logging('ml_trading')


class TargetGenerator:
    """타겟 변수 생성 클래스"""

    # 타겟 클래스 정의
    CLASS_DOWN = 0    # 하락
    CLASS_HOLD = 1    # 보합
    CLASS_UP = 2      # 상승

    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or ModelConfig()

    def generate_target(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        N일 후 수익률 기반 타겟 생성

        Args:
            df: 종목별 정렬된 OHLCV 데이터

        Returns:
            target, target_return 컬럼이 추가된 DataFrame
        """
        df = df.copy()
        df = df.sort_values(['short_code', 'trade_date']).reset_index(drop=True)

        n_days = self.config.prediction_days
        up_thresh = self.config.up_threshold
        down_thresh = self.config.down_threshold

        # 종목별로 타겟 생성
        result_dfs = []
        for code in df['short_code'].unique():
            stock_df = df[df['short_code'] == code].copy()

            # N일 후 종가
            stock_df['future_close'] = stock_df['close'].shift(-n_days)

            # N일 후 수익률
            stock_df['target_return'] = (
                (stock_df['future_close'] - stock_df['close']) / stock_df['close']
            )

            # 분류 타겟
            conditions = [
                stock_df['target_return'] <= down_thresh,  # 하락
                stock_df['target_return'] >= up_thresh,    # 상승
            ]
            choices = [self.CLASS_DOWN, self.CLASS_UP]
            stock_df['target'] = np.select(conditions, choices, default=self.CLASS_HOLD)

            result_dfs.append(stock_df)

        result = pd.concat(result_dfs, ignore_index=True)

        # 타겟이 없는 마지막 N일 데이터 제거
        valid_mask = result['target_return'].notna()
        dropped_count = (~valid_mask).sum()
        result = result[valid_mask].reset_index(drop=True)

        # 로깅
        target_dist = result['target'].value_counts().sort_index()
        logger.info(
            f"Target distribution - Down: {target_dist.get(0, 0)}, "
            f"Hold: {target_dist.get(1, 0)}, Up: {target_dist.get(2, 0)}"
        )
        logger.info(f"Dropped {dropped_count} rows without target")

        return result

    def get_class_names(self) -> dict:
        """클래스 이름 매핑 반환"""
        return {
            self.CLASS_DOWN: '하락',
            self.CLASS_HOLD: '보합',
            self.CLASS_UP: '상승'
        }

    def get_class_weights(self, df: pd.DataFrame) -> dict:
        """
        클래스 불균형 처리를 위한 가중치 계산

        Args:
            df: target 컬럼이 있는 DataFrame

        Returns:
            클래스별 가중치 딕셔너리
        """
        class_counts = df['target'].value_counts()
        total = len(df)
        n_classes = len(class_counts)

        weights = {}
        for cls in range(n_classes):
            count = class_counts.get(cls, 1)
            weights[cls] = total / (n_classes * count)

        return weights


if __name__ == "__main__":
    from ml_trading.data.data_loader import DataLoader
    from ml_trading.data.feature_engineer import FeatureEngineer

    # 테스트
    loader = DataLoader()
    stocks = loader.get_available_stocks(min_records=200)[:3]

    if stocks:
        df = loader.load_merged_data(short_codes=stocks)

        # 피처 생성
        engineer = FeatureEngineer()
        df = engineer.create_all_features(df)

        # 타겟 생성
        generator = TargetGenerator()
        df = generator.generate_target(df)

        print(f"\nData shape: {df.shape}")
        print(f"\nTarget distribution:")
        print(df['target'].value_counts().sort_index())

        print(f"\nClass weights: {generator.get_class_weights(df)}")
