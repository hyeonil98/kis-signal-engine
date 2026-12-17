"""DB 에 저장된 커스텀 전략을 불러온다.

웹(app.py)과 실매매(live_trading.py)가 **같은 경로**로 전략을 읽게 하려고 뺐다.
예전에는 웹만 DB 전략을 썼고 실매매는 ClosingPriceStrategy 를 하드코딩해서,
화면에서 튜닝한 전략이 실제 주문에는 전혀 반영되지 않았다.
"""
import json
from typing import Optional

from sqlalchemy import text

from db_utils.db_info import SELECT_ALL_STRATEGY_CONFIGS, SELECT_STRATEGY_CONFIG_BY_ID
from db_utils.db_manager import engine

from .custom_strategy import CustomStrategy, make_custom_strategy_class


def _to_config(row: dict) -> dict:
    """DB 한 행을 CustomStrategy 가 먹는 설정 딕셔너리로."""
    cfg = json.loads(row['config_json']) if isinstance(row['config_json'], str) else dict(row['config_json'] or {})
    cfg.update({
        'strategy_name':      row['strategy_name'],
        'target_profit_rate': float(row['target_profit_rate']),
        'stop_loss_rate':     float(row['stop_loss_rate']),
        'target_count':       int(row['target_count']),
        'min_score':          float(row['min_score']),
        'tr_rank_limit':      int(row['tr_rank_limit']),
    })
    return cfg


def fetch_config(strategy_id: str) -> Optional[dict]:
    """전략 하나의 설정을 읽는다. 없으면 None."""
    with engine.connect() as conn:
        result = conn.execute(text(SELECT_STRATEGY_CONFIG_BY_ID), {"strategy_id": strategy_id})
        row = result.mappings().fetchone()
    return _to_config(dict(row)) if row else None


def load_strategy(strategy_id: str) -> CustomStrategy:
    """전략 인스턴스를 만든다.

    없는 id 면 조용히 기본 전략으로 넘어가지 않고 **에러를 낸다** —
    실매매에서 의도한 전략이 아닌 것이 돌면 안 된다.
    """
    cfg = fetch_config(strategy_id)
    if cfg is None:
        raise ValueError(f"전략 '{strategy_id}' 을(를) DB 에서 찾을 수 없습니다 (비활성이거나 삭제됨)")
    return CustomStrategy(strategy_id, cfg)


def load_all() -> dict:
    """활성 전략 전부를 {strategy_id: 클래스} 로."""
    with engine.connect() as conn:
        rows = [dict(r) for r in conn.execute(text(SELECT_ALL_STRATEGY_CONFIGS)).mappings()]
    return {r['strategy_id']: make_custom_strategy_class(r['strategy_id'], _to_config(r)) for r in rows}
