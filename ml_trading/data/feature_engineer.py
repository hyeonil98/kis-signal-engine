"""
피처 엔지니어링 - 수익률, 변동성, 시차 피처 생성
"""

import os
import sys
from typing import List, Optional

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from common_utils.log_config import set_logging
from ml_trading.config.settings import ModelConfig

logger = set_logging('ml_trading')


class FeatureEngineer:
    """피처 엔지니어링 클래스"""

    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or ModelConfig()

    def create_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        모든 피처 생성

        Args:
            df: 원본 데이터 (OHLCV + 기술적지표 + 캔들패턴)

        Returns:
            피처가 추가된 DataFrame
        """
        df = df.copy()
        df = df.sort_values(['short_code', 'trade_date']).reset_index(drop=True)

        # 종목별로 피처 생성
        result_dfs = []
        for code in df['short_code'].unique():
            stock_df = df[df['short_code'] == code].copy()
            stock_df = self._create_price_features(stock_df)
            stock_df = self._create_volatility_features(stock_df)
            stock_df = self._create_ma_ratio_features(stock_df)
            stock_df = self._create_lag_features(stock_df)
            stock_df = self._create_ichimoku_features(stock_df)
            result_dfs.append(stock_df)

        result = pd.concat(result_dfs, ignore_index=True)
        logger.info(f"Created features: {result.shape[1]} columns")
        return result

    def _create_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """가격 기반 피처 생성"""
        # 수익률
        df['return_1d'] = df['close'].pct_change(1)
        df['return_5d'] = df['close'].pct_change(5)
        df['return_10d'] = df['close'].pct_change(10)
        df['return_20d'] = df['close'].pct_change(20)

        # 고가/저가 대비 종가 위치
        df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-10)

        # 시가 대비 종가 (일중 수익률)
        df['intraday_return'] = (df['close'] - df['open']) / (df['open'] + 1e-10)

        # 거래량 변화율
        df['volume_change'] = df['volume'].pct_change(1)
        df['volume_ma5_ratio'] = df['volume'] / (df['volume'].rolling(5).mean() + 1e-10)
        df['volume_ma20_ratio'] = df['volume'] / (df['volume'].rolling(20).mean() + 1e-10)

        return df

    def _create_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """변동성 피처 생성"""
        # 일간 변동폭
        df['daily_range'] = (df['high'] - df['low']) / (df['close'] + 1e-10)

        # 변동성 (수익률 표준편차)
        df['volatility_5d'] = df['return_1d'].rolling(5).std()
        df['volatility_10d'] = df['return_1d'].rolling(10).std()
        df['volatility_20d'] = df['return_1d'].rolling(20).std()

        # ATR (Average True Range) 근사
        df['tr'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                abs(df['high'] - df['close'].shift(1)),
                abs(df['low'] - df['close'].shift(1))
            )
        )
        df['atr_14'] = df['tr'].rolling(14).mean()
        df['atr_ratio'] = df['tr'] / (df['atr_14'] + 1e-10)

        return df

    def _create_ma_ratio_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """이동평균 대비 비율 피처 생성"""
        ma_cols = ['sma_5', 'sma_10', 'sma_20', 'sma_60', 'sma_120']

        for col in ma_cols:
            if col in df.columns:
                df[f'close_vs_{col}'] = (df['close'] - df[col]) / (df[col] + 1e-10)

        # 이평선 정배열/역배열 여부
        if all(col in df.columns for col in ['sma_5', 'sma_20', 'sma_60']):
            df['ma_aligned_up'] = ((df['sma_5'] > df['sma_20']) & (df['sma_20'] > df['sma_60'])).astype(int)
            df['ma_aligned_down'] = ((df['sma_5'] < df['sma_20']) & (df['sma_20'] < df['sma_60'])).astype(int)

        return df

    def _create_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """시차(Lag) 피처 생성"""
        lag_cols = ['rsi_14', 'volume_ratio', 'macd_histogram', 'stoch_k', 'cci_20']

        for col in lag_cols:
            if col in df.columns:
                for lag in self.config.lag_periods:
                    df[f'{col}_lag{lag}'] = df[col].shift(lag)

        # RSI 변화량
        if 'rsi_14' in df.columns:
            df['rsi_change_1d'] = df['rsi_14'].diff(1)
            df['rsi_change_5d'] = df['rsi_14'].diff(5)

        # MACD 히스토그램 변화
        if 'macd_histogram' in df.columns:
            df['macd_hist_change'] = df['macd_histogram'].diff(1)

        return df

    def _create_ichimoku_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """일목균형표 파생 피처 생성"""
        ichimoku_cols = ['ichimoku_tenkan', 'ichimoku_kijun', 'ichimoku_senkou_a', 'ichimoku_senkou_b']

        if all(col in df.columns for col in ichimoku_cols):
            # 구름대 두께
            df['cloud_thickness'] = abs(df['ichimoku_senkou_a'] - df['ichimoku_senkou_b'])

            # 구름대 위/아래 여부
            cloud_top = np.maximum(df['ichimoku_senkou_a'], df['ichimoku_senkou_b'])
            cloud_bottom = np.minimum(df['ichimoku_senkou_a'], df['ichimoku_senkou_b'])

            df['above_cloud'] = (df['close'] > cloud_top).astype(int)
            df['below_cloud'] = (df['close'] < cloud_bottom).astype(int)
            df['in_cloud'] = ((df['close'] >= cloud_bottom) & (df['close'] <= cloud_top)).astype(int)

            # 전환선/기준선 교차
            df['tenkan_above_kijun'] = (df['ichimoku_tenkan'] > df['ichimoku_kijun']).astype(int)

        return df

    def get_feature_columns(self, df: pd.DataFrame) -> List[str]:
        """
        모델 학습에 사용할 피처 컬럼 목록 반환

        제외: trade_date, short_code, 타겟 관련 컬럼
        """
        exclude_cols = {
            'trade_date', 'short_code', 'target', 'target_return',
            'future_close', 'tr'  # 중간 계산용 컬럼
        }

        feature_cols = [
            col for col in df.columns
            if col not in exclude_cols
            and df[col].dtype in ['float64', 'int64', 'float32', 'int32']
        ]

        return feature_cols

    def prepare_features(self, df: pd.DataFrame, drop_na: bool = True) -> pd.DataFrame:
        """
        최종 피처 데이터 준비

        Args:
            df: 원본 데이터
            drop_na: NaN 행 제거 여부

        Returns:
            학습 준비가 완료된 DataFrame
        """
        df = self.create_all_features(df)

        if drop_na:
            feature_cols = self.get_feature_columns(df)
            before_len = len(df)
            df = df.dropna(subset=feature_cols)
            logger.info(f"Dropped {before_len - len(df)} rows with NaN values")

        return df


if __name__ == "__main__":
    from ml_trading.data.data_loader import DataLoader

    # 테스트
    loader = DataLoader()
    stocks = loader.get_available_stocks(min_records=200)[:3]

    if stocks:
        df = loader.load_merged_data(short_codes=stocks)
        engineer = FeatureEngineer()
        df = engineer.prepare_features(df)

        feature_cols = engineer.get_feature_columns(df)
        print(f"Number of features: {len(feature_cols)}")
        print(f"Features: {feature_cols}")
