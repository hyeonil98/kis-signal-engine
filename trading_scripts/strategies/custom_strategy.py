"""
커스텀 전략 — 조건 카탈로그 기반 동적 전략

전략 빌더 UI에서 구성한 조건 목록을 받아
동적으로 SQL을 구성하고 Python 스코어링을 수행합니다.
"""
from __future__ import annotations

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from datetime import date
from typing import Optional

import pandas as pd
from sqlalchemy import text

from trading_scripts.strategies.base_strategy import BaseClosingStrategy
from trading_scripts.strategies.condition_catalog import CATALOG
from db_utils.db_info import (
    TECHNICAL_INDICATORS_TABLE,
    DAILY_STOCK_PRICE_TABLE,
    CANDLE_PATTERNS_TABLE,
    KOSPI_TABLE,
    KOSDAQ_TABLE,
)

# ── 커스텀 전략 기본 SQL 템플릿 ──────────────────────────────────
_BASE_SQL_TEMPLATE = f"""
    SELECT
        t.short_code,
        COALESCE(k.korean_name, kd.korean_name)       AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market,
        p.stck_clpr         AS close_price,
        p.stck_oprc         AS open_price,
        p.acml_vol          AS volume,
        p.acml_tr_pbmn      AS trading_value,
        tr.tr_rank          AS trading_value_rank,
        mk.mkt_ret          AS market_return,
        -- 볼린저
        t.bb_upper_20, t.bb_middle_20, t.bb_lower_20,
        t.bb_width, t.bb_position,
        -- RSI
        t.rsi_14, t.rsi_signal,
        -- MACD
        t.macd_line, t.macd_signal, t.macd_histogram, t.macd_cross,
        -- 스토캐스틱
        t.stoch_k, t.stoch_d, t.stoch_signal,
        -- 거래량
        t.volume_ratio, t.volume_ma_20,
        -- ADX
        t.adx_14, t.cci_20,
        -- 이동평균선
        t.sma_20, t.sma_60, t.sma_224,
        t.ma224_breakout, t.ma224_breakout_pct,
        -- 일목균형표
        t.cloud_breakout_up, t.cloud_support_bounce,
        t.sangyaku_bullish, t.ichimoku_tk_cross,
        t.price_vs_cloud, t.cloud_top, t.cloud_bottom,
        t.ma_aligned_above_cloud,
        -- 복합 신호
        t.complex_signal, t.complex_pattern_score,
        -- 캔들 패턴
        cp.trade_signal      AS candle_signal,
        cp.signal_strength   AS candle_signal_strength,
        cp.is_morning_star, cp.is_three_white_soldiers,
        cp.is_bullish_engulfing, cp.is_hammer, cp.is_inverted_hammer
    FROM {TECHNICAL_INDICATORS_TABLE} t
    JOIN {DAILY_STOCK_PRICE_TABLE} p
        ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
    JOIN (
        SELECT short_code,
               RANK() OVER (ORDER BY acml_tr_pbmn DESC) AS tr_rank
        FROM {DAILY_STOCK_PRICE_TABLE}
        WHERE stck_bsop_date = :target_date
          AND acml_tr_pbmn IS NOT NULL AND acml_tr_pbmn > 0
    ) tr ON p.short_code = tr.short_code
         AND tr.tr_rank <= :tr_rank_limit
    -- 그날 시장이 오른 날인가. 코스닥 지수 시계열이 DB 에 없어 **전 종목 등락률 평균**을
    -- 대용으로 쓴다. 신호일 종가에 사므로 그날 시장 방향은 이미 알 수 있는 값이다.
    -- (측정: 시장이 오른 날만 사면 거래당 +0.95% → +1.44%, 4년 모두 개선)
    JOIN (
        SELECT AVG(CAST(prdy_vrss AS DECIMAL(18,2))
                   / NULLIF(CAST(stck_clpr AS DECIMAL(18,2))
                            - CAST(prdy_vrss AS DECIMAL(18,2)), 0)) * 100 AS mkt_ret
        FROM {DAILY_STOCK_PRICE_TABLE}
        WHERE stck_bsop_date = :target_date AND prdy_vrss IS NOT NULL
    ) mk ON 1 = 1
    LEFT JOIN {CANDLE_PATTERNS_TABLE} cp
        ON t.short_code = cp.short_code AND t.stck_bsop_date = cp.stck_bsop_date
    LEFT JOIN {KOSPI_TABLE}  k  ON t.short_code = k.short_code
    LEFT JOIN {KOSDAQ_TABLE} kd ON t.short_code = kd.short_code
    WHERE t.stck_bsop_date = :target_date
      AND (k.short_code IS NOT NULL OR kd.short_code IS NOT NULL)
      {{required_where}}
    ORDER BY tr.tr_rank ASC, t.complex_pattern_score DESC
"""


def make_custom_strategy_class(strategy_id: str, config: dict):
    """
    REGISTRY 저장용 전략 클래스 팩토리.
    REGISTRY[id]() 호출 시 config가 바인딩된 인스턴스를 반환합니다.
    """
    _sid    = strategy_id
    _config = config

    class _CustomStrategyBound(CustomStrategy):
        STRATEGY_ID        = _sid
        STRATEGY_NAME      = _config.get('strategy_name', _sid)
        TARGET_PROFIT_RATE = _config.get('target_profit_rate', 0.05)
        STOP_LOSS_RATE     = _config.get('stop_loss_rate', -0.02)
        TARGET_COUNT       = _config.get('target_count', 5)

        def __init__(self_inner):
            CustomStrategy.__init__(self_inner, _sid, _config)

    _CustomStrategyBound.__name__     = f'CustomStrategy_{strategy_id}'
    _CustomStrategyBound.__qualname__ = f'CustomStrategy_{strategy_id}'
    return _CustomStrategyBound


class CustomStrategy(BaseClosingStrategy):
    """조건 카탈로그 기반 동적 전략"""

    STRATEGY_ID        = '__custom__'
    STRATEGY_NAME      = '커스텀 전략'
    TARGET_PROFIT_RATE = 0.05
    STOP_LOSS_RATE     = -0.02
    TARGET_COUNT       = 5

    def __init__(self, strategy_id: str, config: dict):
        # BaseClosingStrategy.__init__ 전에 인스턴스 속성으로 오버라이드
        self.STRATEGY_ID        = strategy_id
        self.STRATEGY_NAME      = config.get('strategy_name', strategy_id)
        self.TARGET_PROFIT_RATE = float(config.get('target_profit_rate', 0.05))
        self.STOP_LOSS_RATE     = float(config.get('stop_loss_rate', -0.02))
        self.TARGET_COUNT       = int(config.get('target_count', 5))

        super().__init__()

        self._config         = config
        self._min_score      = float(config.get('min_score', 3.0))
        self._tr_rank_limit  = int(config.get('tr_rank_limit', 100))
        # 시장 제한. 같은 신호라도 코스닥과 코스피의 성과가 뚜렷하게 갈린다 —
        # 2023~2026 측정에서 코스닥 +0.29% / 코스피 -0.13% (거래당 순수익률),
        # 게다가 **4년 내내 같은 방향**이었다(코스피는 3년 연속 마이너스).
        # 국면 탓이 아니라 구조적 차이로 보여 한쪽만 사는 선택지를 둔다.
        self._market         = str(config.get('market', 'ALL')).upper()
        # 거래대금 **절대액** 하한(억원). 0 이면 안 건다.
        #
        # `tr_rank_limit`(순위)만으로는 위험하다 — 순위는 **그날 가격이 있는 종목 수**에
        # 따라 뜻이 달라진다. 실제로 일봉 수집이 900종목에만 돌던 시기에 상위20 은
        # '상위 2.1%' 였는데, 전 종목(4,300)으로 넓히자 같은 값이 '상위 0.47%' 가 되어
        # 후보가 하루 2건에서 0건으로 떨어졌다(2026-09-12 실측).
        # 절대액은 모집단이 바뀌어도 뜻이 그대로다.
        self._tr_value_min   = float(config.get('tr_value_min_eok', 0)) * 100_000_000
        self._all_conditions = config.get('conditions', [])
        self._enabled        = [c for c in self._all_conditions if c.get('enabled')]
        self._required       = [c for c in self._enabled if c.get('required')]

    # ── SQL 빌드 ──────────────────────────────────────────────────

    def _build_sql_and_params(self, target_date: date) -> tuple[str, dict]:
        """필수 조건을 WHERE 절에 추가한 SQL과 파라미터 반환"""
        where_clauses = []
        params: dict = {
            'target_date':   target_date,
            'tr_rank_limit': self._tr_rank_limit,
        }

        for cond_conf in self._required:
            cid  = cond_conf['id']
            cond = CATALOG.get(cid)
            if cond is None:
                continue

            fragment = cond.sql_fragment
            # 파라미터 충돌 방지: :key → :{cid}_{key}
            for pk, pv in cond_conf.get('params', cond.default_params).items():
                placeholder = f':{cid}_{pk}'
                params[f'{cid}_{pk}'] = pv
                # sql_fragment 내 이미 네임스페이스된 형식으로 정의됨
                # (e.g. :rsi_range_rsi_min) — 이미 적용되어 있음

            where_clauses.append(f'AND {fragment}')

        if self._tr_value_min > 0:
            where_clauses.append('AND p.acml_tr_pbmn >= :tr_value_min')
            params['tr_value_min'] = self._tr_value_min

        # 시장 제한 (ALL 이면 걸지 않는다)
        if self._market == 'KOSPI':
            where_clauses.append('AND k.short_code IS NOT NULL')
        elif self._market == 'KOSDAQ':
            where_clauses.append('AND kd.short_code IS NOT NULL')

        required_where = '\n      '.join(where_clauses)
        sql = _BASE_SQL_TEMPLATE.format(required_where=required_where)
        return sql, params

    # ── 후보 조회 ─────────────────────────────────────────────────

    def get_candidates(self, target_date: date) -> pd.DataFrame:
        try:
            sql, params = self._build_sql_and_params(target_date)
            with self.engine.connect() as conn:
                result = conn.execute(text(sql), params)
                rows = result.fetchall()
                if not rows:
                    self.logger.warning(f"[{target_date}] 후보 없음 (조건: {len(self._required)}개 필수)")
                    return pd.DataFrame()
                df = pd.DataFrame(rows, columns=result.keys())
                self.logger.info(
                    f"[{target_date}] 후보 조회: {len(df)}건 "
                    f"(필수 {len(self._required)}조건 / 거래대금 TOP{self._tr_rank_limit})"
                )
                return df
        except Exception as e:
            self.logger.error(f"후보 조회 실패: {e}")
            return pd.DataFrame()

    # ── 스코어링 ──────────────────────────────────────────────────

    def _compute_score(self, row: dict) -> float:
        total = 0.0
        for cond_conf in self._enabled:
            cid  = cond_conf['id']
            cond = CATALOG.get(cid)
            if cond is None:
                continue
            params = cond_conf.get('params', cond.default_params)
            weight = float(cond_conf.get('weight', cond.default_weight))
            raw    = cond.score_fn(row, params)
            if raw > 0:
                # 최대 원점수(default_weight)로 정규화 후 사용자 가중치 적용
                normalized = raw / max(cond.default_weight, 1) * weight
                total += normalized
        return round(total, 2)

    # ── 종목 선정 ─────────────────────────────────────────────────

    def select_top(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df

        df = df.copy()
        df['strategy_score'] = df.apply(
            lambda row: self._compute_score(row.to_dict()), axis=1
        )

        before = len(df)
        df = df[df['strategy_score'] >= self._min_score]
        self.logger.info(f"최소 점수({self._min_score}점) 필터: {before}건 → {len(df)}건")

        if df.empty:
            return df

        df = (
            df.sort_values('strategy_score', ascending=False)
            .head(self.TARGET_COUNT)
            .reset_index(drop=True)
        )
        self.logger.info(
            f"최종 선정: {len(df)}건 "
            f"(최고 {df['strategy_score'].max():.1f}점 / 최저 {df['strategy_score'].min():.1f}점)"
        )
        return df

    # ── 설정 직렬화 ───────────────────────────────────────────────

    def to_config(self) -> dict:
        """현재 전략 설정을 저장 가능한 dict로 반환"""
        return {
            'strategy_name':      self.STRATEGY_NAME,
            'target_profit_rate': self.TARGET_PROFIT_RATE,
            'stop_loss_rate':     self.STOP_LOSS_RATE,
            'target_count':       self.TARGET_COUNT,
            'min_score':          self._min_score,
            'tr_rank_limit':      self._tr_rank_limit,
            'conditions':         self._all_conditions,
        }
