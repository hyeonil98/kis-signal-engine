"""
종가 베팅 전략 레지스트리

새 전략 추가 방법:
  1. trading_scripts/strategies/ 에 새 파일 생성
  2. BaseClosingStrategy 상속 및 STRATEGY_ID 정의
  3. 아래 REGISTRY에 등록

사용 예:
  from trading_scripts.strategies import REGISTRY
  strategy = REGISTRY['bb_volume']()
"""
from trading_scripts.strategies.scoring_strategy import ScoringStrategy
from trading_scripts.strategies.bb_volume_strategy import BBVolumeStrategy
from trading_scripts.strategies.us_momentum_strategy import UsMomentumStrategy
from trading_scripts.strategies.custom_strategy import CustomStrategy, make_custom_strategy_class

# ── 전략 레지스트리 ──
# 새 전략 추가: 1) 파일 생성 → 2) 여기 등록
# 커스텀 전략은 서버 시작 시 DB에서 동적으로 등록됩니다
REGISTRY: dict = {
    ScoringStrategy.STRATEGY_ID:  ScoringStrategy,   # 'scoring'
    BBVolumeStrategy.STRATEGY_ID: BBVolumeStrategy,  # 'bb_volume'
    # 미국주식. 국내 전략과 달리 **다중일 보유**라 backtest_engine.py 로는 못 잰다
    # (그 엔진은 국내 표 + 1일 보유 고정). 전략 파일 안에 백테스트가 들어 있다.
    UsMomentumStrategy.STRATEGY_ID: UsMomentumStrategy,  # 'us_momentum'
}

__all__ = [
    'REGISTRY',
    'ScoringStrategy',
    'BBVolumeStrategy',
    'UsMomentumStrategy',
    'CustomStrategy',
    'make_custom_strategy_class',
]
