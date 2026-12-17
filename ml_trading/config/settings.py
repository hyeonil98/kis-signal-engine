"""
ML Trading 설정
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class ModelConfig:
    """LightGBM 모델 하이퍼파라미터 설정"""

    # 타겟 설정
    prediction_days: int = 5  # N일 후 수익률 예측
    up_threshold: float = 0.02  # 상승 기준 (2%)
    down_threshold: float = -0.02  # 하락 기준 (-2%)

    # LightGBM 파라미터
    lgbm_params: Dict[str, Any] = field(default_factory=lambda: {
        'objective': 'multiclass',
        'num_class': 3,  # 상승/보합/하락
        'metric': 'multi_logloss',
        'boosting_type': 'gbdt',
        'num_leaves': 31,
        'learning_rate': 0.05,
        'feature_fraction': 0.8,
        'bagging_fraction': 0.8,
        'bagging_freq': 5,
        'verbose': -1,
        'n_jobs': -1,
        'random_state': 42,
    })

    # 학습 설정
    num_boost_round: int = 1000
    early_stopping_rounds: int = 50
    n_splits: int = 5  # 시계열 교차검증 fold 수

    # 피처 설정
    lag_periods: List[int] = field(default_factory=lambda: [1, 2, 3, 5])
    rolling_windows: List[int] = field(default_factory=lambda: [5, 10, 20])


@dataclass
class TradingConfig:
    """매매 전략 설정"""

    # 신호 임계값
    strong_buy_prob: float = 0.7  # STRONG_BUY 확률 임계값
    buy_prob: float = 0.5  # BUY 확률 임계값
    sell_prob: float = 0.5  # SELL 확률 임계값
    strong_sell_prob: float = 0.7  # STRONG_SELL 확률 임계값

    # 포지션 관리
    max_position_per_stock: float = 0.1  # 종목당 최대 비중 (10%)
    max_total_position: float = 0.8  # 최대 총 투자 비중 (80%)
    min_trade_amount: int = 100000  # 최소 거래금액 (10만원)


@dataclass
class BacktestConfig:
    """백테스트 설정"""

    # 초기 자본
    initial_capital: float = 100_000_000  # 1억원

    # 거래비용
    commission_rate: float = 0.00015  # 수수료율 (0.015%)
    tax_rate: float = 0.0023  # 세금 (0.23% - 매도 시에만)
    slippage_rate: float = 0.001  # 슬리피지 (0.1%)

    # 리밸런싱
    rebalance_frequency: str = 'daily'  # daily, weekly, monthly

    # 벤치마크
    benchmark_code: str = '005930'  # 삼성전자 (기본 벤치마크)
