"""
전략 빌더 조건 카탈로그

28개 조건 × 8개 카테고리.
각 조건은 SQL WHERE 프래그먼트(필수 조건 시 사용)와
Python 스코어링 함수(가중치 계산)를 포함합니다.
"""
from __future__ import annotations
from dataclasses import dataclass, field


# ── 파라미터 스펙 (프론트 렌더링용) ──────────────────────────────
@dataclass
class ParamSpec:
    key:     str
    label:   str
    min:     float
    max:     float
    step:    float
    unit:    str = ""


# ── 조건 정의 ───────────────────────────────────────────────────
@dataclass
class Condition:
    id:             str
    category:       str       # 카테고리 ID
    label:          str       # 한글 조건명
    description:    str       # 설명
    type:           str       # 'boolean' | 'range' | 'number'
    sql_fragment:   str       # WHERE 절에 추가될 SQL 프래그먼트
    score_fn:       object    # callable(row: dict, params: dict) -> float
    default_weight: float
    default_params: dict      = field(default_factory=dict)
    param_schema:   list      = field(default_factory=list)  # list[ParamSpec]


# ── 스코어링 함수들 ─────────────────────────────────────────────

def _safe_float(v, default=None):
    try:
        return float(v) if v is not None else default
    except (TypeError, ValueError):
        return default

def _safe_int(v, default=0):
    try:
        return int(v) if v is not None else default
    except (TypeError, ValueError):
        return default

# 볼린저
def _score_bb_upper_breakout(row: dict, params: dict) -> float:
    cp  = _safe_float(row.get('close_price'))
    bbu = _safe_float(row.get('bb_upper_20'))
    if cp is None or bbu is None or bbu == 0:
        return 0.0
    if cp <= bbu:
        return 0.0
    bbp = _safe_float(row.get('bb_position'), 0)
    return 2.0 if bbp >= 105 else 1.0

def _score_bb_above_middle(row: dict, params: dict) -> float:
    cp  = _safe_float(row.get('close_price'))
    bbm = _safe_float(row.get('bb_middle_20'))
    return 1.0 if (cp and bbm and cp > bbm) else 0.0

def _score_bb_lower_bounce(row: dict, params: dict) -> float:
    bbp  = _safe_float(row.get('bb_position'), 100)
    thr  = params.get('bb_lower_threshold', 20)
    op   = _safe_float(row.get('open_price'))
    cp   = _safe_float(row.get('close_price'))
    return 2.0 if (bbp <= thr and cp and op and cp > op) else 0.0

def _score_bb_width_expansion(row: dict, params: dict) -> float:
    bw  = _safe_float(row.get('bb_width'), 0)
    thr = params.get('bb_min_width', 5.0)
    return 1.0 if bw >= thr else 0.0

# 일목균형표
def _score_cloud_breakout_up(row: dict, params: dict) -> float:
    return 2.0 if _safe_int(row.get('cloud_breakout_up')) == 1 else 0.0

def _score_price_above_cloud(row: dict, params: dict) -> float:
    return 1.0 if row.get('price_vs_cloud') == 'ABOVE' else 0.0

def _score_sangyaku_bullish(row: dict, params: dict) -> float:
    return 2.0 if _safe_int(row.get('sangyaku_bullish')) == 1 else 0.0

def _score_ichimoku_tk_golden(row: dict, params: dict) -> float:
    return 2.0 if row.get('ichimoku_tk_cross') == 'GOLDEN' else 0.0

def _score_ma_aligned_above_cloud(row: dict, params: dict) -> float:
    return 2.0 if _safe_int(row.get('ma_aligned_above_cloud')) == 1 else 0.0

def _score_cloud_support_bounce(row: dict, params: dict) -> float:
    return 2.0 if _safe_int(row.get('cloud_support_bounce')) == 1 else 0.0

# RSI
def _score_rsi_range(row: dict, params: dict) -> float:
    rsi = _safe_float(row.get('rsi_14'))
    if rsi is None:
        return 0.0
    rmin = params.get('rsi_min', 40)
    rmax = params.get('rsi_max', 65)
    return 2.0 if rmin <= rsi <= rmax else 0.0

def _score_rsi_oversold_recovery(row: dict, params: dict) -> float:
    rsi = _safe_float(row.get('rsi_14'))
    if rsi is None:
        return 0.0
    rmin = params.get('rsi_recovery_min', 30)
    return 2.0 if rsi >= rmin and rsi < 50 else 0.0

def _score_rsi_bullish(row: dict, params: dict) -> float:
    rsi = _safe_float(row.get('rsi_14'))
    thr = params.get('rsi_bullish_min', 50)
    return 1.0 if (rsi is not None and rsi >= thr) else 0.0

def _score_rsi_not_overbought(row: dict, params: dict) -> float:
    rsi = _safe_float(row.get('rsi_14'))
    thr = params.get('rsi_overbought_max', 70)
    return 1.0 if (rsi is not None and rsi <= thr) else 0.0

# 스토캐스틱
def _score_stoch_k_above_d(row: dict, params: dict) -> float:
    k = _safe_float(row.get('stoch_k'))
    d = _safe_float(row.get('stoch_d'))
    return 1.0 if (k is not None and d is not None and k > d) else 0.0

def _score_stoch_oversold_exit(row: dict, params: dict) -> float:
    k   = _safe_float(row.get('stoch_k'))
    if k is None:
        return 0.0
    low  = params.get('stoch_exit_low',  20)
    high = params.get('stoch_exit_high', 50)
    return 2.0 if low <= k <= high else 0.0

def _score_stoch_k_range(row: dict, params: dict) -> float:
    k   = _safe_float(row.get('stoch_k'))
    if k is None:
        return 0.0
    mn  = params.get('stoch_min', 20)
    mx  = params.get('stoch_max', 80)
    return 1.0 if mn <= k <= mx else 0.0

# MACD
def _score_macd_golden(row: dict, params: dict) -> float:
    return 2.0 if row.get('macd_cross') == 'GOLDEN' else 0.0

def _score_macd_histogram_positive(row: dict, params: dict) -> float:
    h = _safe_float(row.get('macd_histogram'), 0)
    return 1.0 if h > 0 else 0.0

def _score_macd_line_positive(row: dict, params: dict) -> float:
    m = _safe_float(row.get('macd_line'), 0)
    return 1.0 if m > 0 else 0.0

# 이동평균선
def _score_ma224_fresh_breakout(row: dict, params: dict) -> float:
    if _safe_int(row.get('ma224_breakout')) != 1:
        return 0.0
    pct = _safe_float(row.get('ma224_breakout_pct'), 0)
    thr = params.get('bonus_pct_threshold', 2.0)
    return 3.0 if pct >= thr else 2.0

def _score_complex_signal_buy(row: dict, params: dict) -> float:
    sig = row.get('complex_signal')
    if sig == 'STRONG_BUY':
        return 2.0
    if sig == 'BUY':
        return 1.0
    return 0.0

def _score_price_above_sma20(row: dict, params: dict) -> float:
    cp  = _safe_float(row.get('close_price'))
    s20 = _safe_float(row.get('sma_20'))
    return 1.0 if (cp and s20 and cp > s20) else 0.0

def _score_adx_trending(row: dict, params: dict) -> float:
    adx    = _safe_float(row.get('adx_14'), 0)
    thr    = params.get('adx_min', 20)
    strong = params.get('adx_strong', 30)
    if adx >= strong:
        return 2.0
    if adx >= thr:
        return 1.0
    return 0.0

# 거래량/수급

# tb_technical_indicators.volume_ratio 의 저장 단위. 칼럼 이름은 '비율'이지만 실제로는
# 퍼센트(100 = 평균과 같음)로 들어간다. 이미 적재된 346만 행이 이 단위라 계산식을 못 바꾼다.
from trading_scripts.indicator_units import VOLUME_RATIO_SCALE  # noqa: F401  (단위 정의는 잎 모듈에 있다)


def _score_volume_surge(row: dict, params: dict) -> float:
    # tb_technical_indicators.volume_ratio 는 이름과 달리 **퍼센트**로 적재돼 있다
    # (100 = 20일 평균과 같음). 화면이 받는 기준값은 '배수'(1.5배)이므로 여기서 맞춘다.
    # 이걸 안 나누면 평균 104 가 늘 1.5 보다 커서 **거래량 필터가 무력화**된다 —
    # 2023년 이후 표본의 99.4% 가 통과했다. (technical_indicators.volume_ratio 주석 참고)
    vr  = _safe_float(row.get('volume_ratio'), 0) / VOLUME_RATIO_SCALE
    thr = params.get('volume_min_ratio', 1.5)
    if vr < thr:
        return 0.0
    if vr >= 5.0:
        return 3.0
    if vr >= 3.0:
        return 2.0
    return 1.0

def _score_market_up_day(row: dict, params: dict) -> float:
    """시장이 많이 오른 날일수록 점수를 더 준다."""
    mr = _safe_float(row.get('market_return'), 0)
    thr = params.get('min_ret', 0.0)
    if mr < thr:
        return 0.0
    if mr >= 1.5:
        return 2.0
    return 1.0


def _score_tr_rank_filter(row: dict, params: dict) -> float:
    rk  = _safe_int(row.get('trading_value_rank'), 9999)
    lim = params.get('tr_rank_limit', 60)
    if rk <= 10:
        return 2.0
    if rk <= lim:
        return 1.0
    return 0.0

# 캔들 패턴
def _score_candle_buy_signal(row: dict, params: dict) -> float:
    sig = row.get('candle_signal')
    if sig == 'STRONG_BUY':
        return 2.0
    if sig == 'BUY':
        return 1.0
    return 0.0

def _score_candle_bullish_reversal(row: dict, params: dict) -> float:
    ms  = _safe_int(row.get('is_morning_star'))
    tws = _safe_int(row.get('is_three_white_soldiers'))
    be  = _safe_int(row.get('is_bullish_engulfing'))
    if ms or tws:
        return 2.0
    if be:
        return 1.0
    return 0.0


# ── 카탈로그 정의 ────────────────────────────────────────────────
_CATALOG_LIST: list[Condition] = [

    # ── 볼린저 밴드 ──────────────────────────────────────────────
    Condition(
        id='bb_upper_breakout', category='bollinger',
        label='상단 돌파', type='boolean',
        description='종가 > 볼린저 상단 (20일, 2σ) — 강한 모멘텀 확인',
        sql_fragment='p.stck_clpr > t.bb_upper_20 AND t.bb_upper_20 IS NOT NULL',
        default_weight=2, default_params={},
        score_fn=_score_bb_upper_breakout,
    ),
    Condition(
        id='bb_above_middle', category='bollinger',
        label='중간선 위', type='boolean',
        description='종가 > 볼린저 중간선 (20일 SMA)',
        sql_fragment='p.stck_clpr > t.bb_middle_20 AND t.bb_middle_20 IS NOT NULL',
        default_weight=1, default_params={},
        score_fn=_score_bb_above_middle,
    ),
    Condition(
        id='bb_lower_bounce', category='bollinger',
        label='하단 반등', type='number',
        description='볼린저 하단 근처에서 양봉 반등 (과매도 반등)',
        sql_fragment='t.bb_position <= :bb_lower_bounce_bb_lower_threshold AND p.stck_clpr > p.stck_oprc',
        default_weight=2, default_params={'bb_lower_threshold': 20},
        param_schema=[ParamSpec('bb_lower_threshold', '하단 기준(%)', 0, 40, 5, '%')],
        score_fn=_score_bb_lower_bounce,
    ),
    Condition(
        id='bb_width_expansion', category='bollinger',
        label='밴드 폭 확대', type='number',
        description='볼린저 밴드 폭 >= 기준값 (변동성 확대 구간)',
        sql_fragment='t.bb_width >= :bb_width_expansion_bb_min_width',
        default_weight=1, default_params={'bb_min_width': 5.0},
        param_schema=[ParamSpec('bb_min_width', '최소 밴드 폭', 0, 30, 0.5, '')],
        score_fn=_score_bb_width_expansion,
    ),

    # ── 일목균형표 ───────────────────────────────────────────────
    Condition(
        id='cloud_breakout_up', category='ichimoku',
        label='구름대 상향 돌파', type='boolean',
        description='전일 이하 → 당일 구름대 위로 상향 돌파 (강력 매수)',
        sql_fragment='t.cloud_breakout_up = 1',
        default_weight=3, default_params={},
        score_fn=_score_cloud_breakout_up,
    ),
    Condition(
        id='price_above_cloud', category='ichimoku',
        label='구름대 위 위치', type='boolean',
        description='현재가 > 구름대 상단 (추세 확인)',
        sql_fragment="t.price_vs_cloud = 'ABOVE'",
        default_weight=1, default_params={},
        score_fn=_score_price_above_cloud,
    ),
    Condition(
        id='sangyaku_bullish', category='ichimoku',
        label='삼역호전', type='boolean',
        description='전환선 > 기준선 > 구름대 + 가격 > 구름대 (최강 매수)',
        sql_fragment='t.sangyaku_bullish = 1',
        default_weight=3, default_params={},
        score_fn=_score_sangyaku_bullish,
    ),
    Condition(
        id='ichimoku_tk_golden', category='ichimoku',
        label='전환선/기준선 골든크로스', type='boolean',
        description='전환선(9일)이 기준선(26일)을 상향 돌파',
        sql_fragment="t.ichimoku_tk_cross = 'GOLDEN'",
        default_weight=2, default_params={},
        score_fn=_score_ichimoku_tk_golden,
    ),
    Condition(
        id='ma_aligned_above_cloud', category='ichimoku',
        label='이평선 정배열 + 구름 위', type='boolean',
        description='단기 > 중기 > 장기 이평선 정배열이면서 구름대 위',
        sql_fragment='t.ma_aligned_above_cloud = 1',
        default_weight=2, default_params={},
        score_fn=_score_ma_aligned_above_cloud,
    ),
    Condition(
        id='cloud_support_bounce', category='ichimoku',
        label='구름대 지지 반등', type='boolean',
        description='구름대 상단에서 지지받아 반등',
        sql_fragment='t.cloud_support_bounce = 1',
        default_weight=2, default_params={},
        score_fn=_score_cloud_support_bounce,
    ),

    # ── RSI ─────────────────────────────────────────────────────
    Condition(
        id='rsi_range', category='rsi',
        label='RSI 범위', type='range',
        description='RSI가 지정 범위 내 (모멘텀 확인, 과매수·과매도 제외)',
        sql_fragment='t.rsi_14 BETWEEN :rsi_range_rsi_min AND :rsi_range_rsi_max',
        default_weight=2, default_params={'rsi_min': 40, 'rsi_max': 65},
        param_schema=[
            ParamSpec('rsi_min', '최소 RSI', 0, 100, 1, ''),
            ParamSpec('rsi_max', '최대 RSI', 0, 100, 1, ''),
        ],
        score_fn=_score_rsi_range,
    ),
    Condition(
        id='rsi_oversold_recovery', category='rsi',
        label='과매도 탈출', type='number',
        description='RSI가 과매도(30 이하) 구간에서 회복 (반등 포착)',
        sql_fragment='t.rsi_14 >= :rsi_oversold_recovery_rsi_recovery_min AND t.rsi_14 < 50',
        default_weight=2, default_params={'rsi_recovery_min': 30},
        param_schema=[ParamSpec('rsi_recovery_min', '과매도 회복 기준', 20, 45, 1, '')],
        score_fn=_score_rsi_oversold_recovery,
    ),
    Condition(
        id='rsi_bullish', category='rsi',
        label='RSI 강세 (50↑)', type='number',
        description='RSI >= 기준값 (상승 모멘텀)',
        sql_fragment='t.rsi_14 >= :rsi_bullish_rsi_bullish_min',
        default_weight=1, default_params={'rsi_bullish_min': 50},
        param_schema=[ParamSpec('rsi_bullish_min', '최소 RSI', 30, 80, 1, '')],
        score_fn=_score_rsi_bullish,
    ),
    Condition(
        id='rsi_not_overbought', category='rsi',
        label='과매수 제외', type='number',
        description='RSI <= 기준값 (과매수 구간 진입 방지)',
        sql_fragment='t.rsi_14 <= :rsi_not_overbought_rsi_overbought_max',
        default_weight=1, default_params={'rsi_overbought_max': 70},
        param_schema=[ParamSpec('rsi_overbought_max', '과매수 기준', 60, 90, 1, '')],
        score_fn=_score_rsi_not_overbought,
    ),

    # ── 스토캐스틱 ───────────────────────────────────────────────
    Condition(
        id='stoch_k_above_d', category='stochastic',
        label='%K > %D (상승)', type='boolean',
        description='스토캐스틱 %K가 %D 위에 위치 (상승 추세)',
        sql_fragment='t.stoch_k > t.stoch_d AND t.stoch_k IS NOT NULL',
        default_weight=1, default_params={},
        score_fn=_score_stoch_k_above_d,
    ),
    Condition(
        id='stoch_oversold_exit', category='stochastic',
        label='과매도 탈출 구간', type='range',
        description='%K가 과매도 탈출 범위 내 (저점 매수)',
        sql_fragment='t.stoch_k BETWEEN :stoch_oversold_exit_stoch_exit_low AND :stoch_oversold_exit_stoch_exit_high',
        default_weight=2, default_params={'stoch_exit_low': 20, 'stoch_exit_high': 50},
        param_schema=[
            ParamSpec('stoch_exit_low',  '최소 %K', 0, 50, 5, ''),
            ParamSpec('stoch_exit_high', '최대 %K', 10, 80, 5, ''),
        ],
        score_fn=_score_stoch_oversold_exit,
    ),
    Condition(
        id='stoch_k_range', category='stochastic',
        label='%K 범위 필터', type='range',
        description='%K 범위 내 (과매도·과매수 동시 제외)',
        sql_fragment='t.stoch_k BETWEEN :stoch_k_range_stoch_min AND :stoch_k_range_stoch_max',
        default_weight=1, default_params={'stoch_min': 20, 'stoch_max': 80},
        param_schema=[
            ParamSpec('stoch_min', '최소 %K', 0, 50, 5, ''),
            ParamSpec('stoch_max', '최대 %K', 50, 100, 5, ''),
        ],
        score_fn=_score_stoch_k_range,
    ),

    # ── MACD ────────────────────────────────────────────────────
    Condition(
        id='macd_golden', category='macd',
        label='MACD 골든크로스', type='boolean',
        description='MACD 선이 Signal 선을 상향 돌파 (매수 전환)',
        sql_fragment="t.macd_cross = 'GOLDEN'",
        default_weight=2, default_params={},
        score_fn=_score_macd_golden,
    ),
    Condition(
        id='macd_histogram_positive', category='macd',
        label='히스토그램 양전환', type='boolean',
        description='MACD 히스토그램 > 0 (모멘텀 우위)',
        sql_fragment='t.macd_histogram > 0',
        default_weight=1, default_params={},
        score_fn=_score_macd_histogram_positive,
    ),
    Condition(
        id='macd_line_positive', category='macd',
        label='MACD 0선 위', type='boolean',
        description='MACD 선 > 0 (중기 추세 양전)',
        sql_fragment='t.macd_line > 0',
        default_weight=1, default_params={},
        score_fn=_score_macd_line_positive,
    ),

    # ── 이동평균선 ───────────────────────────────────────────────
    Condition(
        id='ma224_fresh_breakout', category='ma',
        label='224일선 신선한 돌파', type='number',
        description='224일 이동평균선을 최근 처음 상향 돌파 (장기 추세 전환)',
        sql_fragment='t.ma224_breakout = 1',
        default_weight=3, default_params={'bonus_pct_threshold': 2.0},
        param_schema=[ParamSpec('bonus_pct_threshold', '추가 가중치 폭(%)', 0, 10, 0.5, '%')],
        score_fn=_score_ma224_fresh_breakout,
    ),
    Condition(
        id='complex_signal_buy', category='ma',
        label='복합 매수 신호', type='boolean',
        description='이치모쿠 + MACD + 이평선 기반 복합 신호 BUY/STRONG_BUY',
        sql_fragment="t.complex_signal IN ('STRONG_BUY', 'BUY')",
        default_weight=2, default_params={},
        score_fn=_score_complex_signal_buy,
    ),
    Condition(
        id='price_above_sma20', category='ma',
        label='20일선 위', type='boolean',
        description='종가 > 20일 단순이동평균 (단기 추세 확인)',
        sql_fragment='p.stck_clpr > t.sma_20 AND t.sma_20 IS NOT NULL',
        default_weight=1, default_params={},
        score_fn=_score_price_above_sma20,
    ),
    Condition(
        id='adx_trending', category='ma',
        label='ADX 추세 강도', type='range',
        description='ADX >= 기준값 (강한 추세 확인, 횡보 제외)',
        sql_fragment='t.adx_14 >= :adx_trending_adx_min',
        default_weight=1, default_params={'adx_min': 20, 'adx_strong': 30},
        param_schema=[
            ParamSpec('adx_min',    '기본 추세 기준', 10, 50, 5, ''),
            ParamSpec('adx_strong', '강한 추세 기준', 20, 60, 5, ''),
        ],
        score_fn=_score_adx_trending,
    ),

    # ── 거래량/수급 ──────────────────────────────────────────────
    Condition(
        id='volume_surge', category='volume',
        label='거래량 급등', type='number',
        description='당일 거래량 / 20일 평균 >= 배수 (수급 폭발)',
        # 화면이 주는 값은 '배수'(1.5x)인데 칼럼은 퍼센트(100 = 평균)로 적재된다.
        # 여기서 100 을 곱해 단위를 맞춘다 — 안 그러면 이 조건을 '필수'로 걸어도
        # 거의 모든 종목이 통과해 필터가 없는 것과 같아진다. (VOLUME_RATIO_SCALE 참고)
        sql_fragment='t.volume_ratio >= :volume_surge_volume_min_ratio * 100',
        default_weight=2, default_params={'volume_min_ratio': 1.5},
        param_schema=[ParamSpec('volume_min_ratio', '거래량 최소 배수', 1.0, 10.0, 0.5, 'x')],
        score_fn=_score_volume_surge,
    ),
    Condition(
        id='market_up_day', category='volume',
        label='시장이 오른 날만', type='number',
        description='그날 시장 평균 등락률이 기준 이상일 때만 (전 종목 평균을 지수 대용으로 사용)',
        # 신호일 종가에 사므로 그날 시장 방향은 이미 확정된 값이다 — 미래를 보는 게 아니다.
        # 측정(코스닥·거래대금2000억↑·정배열·거래량2배·RSI65↑, 883건):
        #   필터 없음 +0.95% → 0% 하한 +1.44%. 2023~2026 **네 해 모두** 개선됐다.
        #   다만 거래가 883 → 551건으로 38% 줄어든다.
        sql_fragment='mk.mkt_ret >= :market_up_day_min_ret',
        default_weight=2, default_params={'min_ret': 0.0},
        param_schema=[ParamSpec('min_ret', '시장 최소 등락률', -3.0, 3.0, 0.5, '%')],
        score_fn=_score_market_up_day,
    ),
    Condition(
        id='tr_rank_filter', category='volume',
        label='거래대금 상위', type='number',
        description='당일 거래대금 순위 상위 N 이내 (유동성 확보)',
        sql_fragment='tr.tr_rank <= :tr_rank_filter_tr_rank_limit',
        default_weight=2, default_params={'tr_rank_limit': 60},
        param_schema=[ParamSpec('tr_rank_limit', '거래대금 순위 상한', 10, 200, 10, '위')],
        score_fn=_score_tr_rank_filter,
    ),

    # ── 캔들 패턴 ────────────────────────────────────────────────
    Condition(
        id='candle_buy_signal', category='candle',
        label='캔들 매수 신호', type='boolean',
        description='캔들 패턴 분석 결과 BUY / STRONG_BUY',
        sql_fragment="cp.trade_signal IN ('STRONG_BUY', 'BUY')",
        default_weight=2, default_params={},
        score_fn=_score_candle_buy_signal,
    ),
    Condition(
        id='candle_bullish_reversal', category='candle',
        label='강세 반전 패턴', type='boolean',
        description='샛별(morning star) · 삼병(three white soldiers) · 강세 장악형(bullish engulfing)',
        sql_fragment='(cp.is_morning_star = 1 OR cp.is_three_white_soldiers = 1 OR cp.is_bullish_engulfing = 1)',
        default_weight=2, default_params={},
        score_fn=_score_candle_bullish_reversal,
    ),
]

# ── 조회용 dict ──────────────────────────────────────────────────
CATALOG: dict[str, Condition] = {c.id: c for c in _CATALOG_LIST}

# ── 카테고리 메타 ─────────────────────────────────────────────────
CATEGORIES: list[dict] = [
    {"id": "bollinger",  "label": "볼린저 밴드",      "icon": "bi-layout-three-columns", "color": "#7B61FF"},
    {"id": "ichimoku",   "label": "일목균형표",        "icon": "bi-cloud",                "color": "#2979FF"},
    {"id": "rsi",        "label": "RSI",               "icon": "bi-activity",             "color": "#00C853"},
    {"id": "stochastic", "label": "스토캐스틱",        "icon": "bi-arrow-left-right",     "color": "#FFD600"},
    {"id": "macd",       "label": "MACD",              "icon": "bi-bar-chart-line",       "color": "#FF6D00"},
    {"id": "ma",         "label": "이동평균선",         "icon": "bi-graph-up",             "color": "#00BCD4"},
    {"id": "volume",     "label": "거래량 / 수급",      "icon": "bi-droplet-fill",         "color": "#FF3B30"},
    {"id": "candle",     "label": "캔들 패턴",          "icon": "bi-bar-chart-steps",      "color": "#E91E63"},
]

_CAT_ORDER = {c["id"]: i for i, c in enumerate(CATEGORIES)}


def get_catalog_serializable() -> list[dict]:
    """JSON 직렬화 가능한 카탈로그 반환 (score_fn 제외)"""
    result = []
    for cond in _CATALOG_LIST:
        result.append({
            "id":             cond.id,
            "category":       cond.category,
            "label":          cond.label,
            "description":    cond.description,
            "type":           cond.type,
            "default_weight": cond.default_weight,
            "default_params": cond.default_params,
            "param_schema": [
                {
                    "key":   ps.key,
                    "label": ps.label,
                    "min":   ps.min,
                    "max":   ps.max,
                    "step":  ps.step,
                    "unit":  ps.unit,
                }
                for ps in cond.param_schema
            ],
        })
    return result
