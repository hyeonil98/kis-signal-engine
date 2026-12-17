"""
종합 트레이딩 대시보드 - 5페이지 구성
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd
import numpy as np

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from ml_trading.dashboard.data_service import DashboardDataService

# ── 페이지 설정 ──
st.set_page_config(
    page_title="Trading Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS 커스텀 스타일 ──
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 16px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .metric-card .value { font-size: 24px; font-weight: bold; }
    .metric-card .label { font-size: 12px; opacity: 0.85; }
    .signal-buy { color: #FF3B30; font-weight: bold; }
    .signal-sell { color: #007AFF; font-weight: bold; }
    .signal-neutral { color: #8E8E93; }
    div[data-testid="stMetricValue"] { font-size: 1.1rem; }
    div[data-testid="stMetricLabel"] { font-size: 0.85rem; color: #555; }
    div[data-testid="stMetricDelta"] { font-size: 0.8rem; }
    .js-plotly-plot { border-radius: 8px; }
    button[data-baseweb="tab"] { font-size: 0.9rem; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

# ── 차트 크기 상수 ──
CHART_MARGIN = dict(l=50, r=20, t=40, b=24)
CHART_MARGIN_TITLED = dict(l=50, r=20, t=60, b=24)
MODAL_PRICE_HEIGHT = 540
MODAL_ICHIMOKU_HEIGHT = 480
MODAL_INDICATOR_HEIGHT = 300
MAIN_CHART_HEIGHT = 1000
STOCH_ADX_HEIGHT_PER_ROW = 380
ICHIMOKU_FULL_HEIGHT = 650
TRADES_CHART_HEIGHT = 360


# ── 캐시된 데이터 서비스 ──
@st.cache_resource
def get_data_service():
    return DashboardDataService()


@st.cache_data(ttl=3600)
def cached_stock_codes():
    svc = get_data_service()
    return svc.get_all_stock_codes()


@st.cache_data(ttl=600)
def cached_market_summary():
    svc = get_data_service()
    return svc.get_market_summary()


@st.cache_data(ttl=600)
def cached_screening_dates():
    svc = get_data_service()
    return svc.get_available_screening_dates(limit=60)


@st.cache_data(ttl=300)
def cached_complex_buy_signals(target_date: str):
    svc = get_data_service()
    return svc.get_complex_buy_signals(target_date)


@st.cache_data(ttl=300)
def cached_candle_alerts(target_date: str):
    svc = get_data_service()
    return svc.get_candle_alerts(target_date)


@st.cache_data(ttl=300)
def cached_stock_prices(short_codes, start_date, end_date):
    svc = get_data_service()
    return svc.get_stock_prices(short_codes, start_date, end_date)


@st.cache_data(ttl=300)
def cached_technical_indicators(short_codes, start_date, end_date):
    svc = get_data_service()
    return svc.get_technical_indicators(short_codes, start_date, end_date)


@st.cache_data(ttl=300)
def cached_candle_patterns(short_codes, start_date, end_date):
    svc = get_data_service()
    return svc.get_candle_patterns(short_codes, start_date, end_date)


# ── 유틸리티 ──
def format_number(val):
    """숫자 포맷팅 (천 단위 콤마)"""
    if val is None or pd.isna(val):
        return "-"
    return f"{val:,.0f}"


def format_price(val):
    """가격 포맷팅"""
    if val is None or pd.isna(val):
        return "-"
    return f"{val:,.0f}원"


def format_pct(val, decimals=2):
    """퍼센트 포맷팅"""
    if val is None or pd.isna(val):
        return "-"
    return f"{val:.{decimals}f}%"


def signal_color(signal_str):
    """신호에 따른 색상 반환"""
    if signal_str in ("STRONG_BUY", "BUY", "GOLDEN"):
        return "#FF3B30"
    elif signal_str in ("STRONG_SELL", "SELL", "DEATH"):
        return "#007AFF"
    return "#8E8E93"


def signal_badge(signal_str):
    """신호를 컬러 배지 HTML로 반환"""
    color = signal_color(signal_str)
    return f'<span style="color:{color};font-weight:bold;">{signal_str}</span>'


def build_stock_options(stock_df: pd.DataFrame):
    """종목 선택용 옵션 리스트 생성: '005930 (삼성전자)' 형태"""
    options = {}
    for _, row in stock_df.iterrows():
        label = f"{row['short_code']} ({row['korean_name']})"
        options[label] = row["short_code"]
    return options


def get_period_start(period: str, end_date) -> str:
    """기간 선택에 따른 시작일 계산"""
    mapping = {
        "1개월": timedelta(days=30),
        "3개월": timedelta(days=90),
        "6개월": timedelta(days=180),
        "1년": timedelta(days=365),
        "2년": timedelta(days=730),
    }
    if period == "전체":
        return "2000-01-01"
    delta = mapping.get(period, timedelta(days=90))
    start = pd.to_datetime(end_date) - delta
    return start.strftime("%Y-%m-%d")


def detected_patterns_text(pattern_dict: dict) -> list:
    """감지된 캔들 패턴 목록 텍스트"""
    pattern_names = {
        "is_doji": "도지",
        "is_hammer": "해머 (상승 반전)",
        "is_inverted_hammer": "역망치 (상승 반전)",
        "is_hanging_man": "행잉맨 (하락 반전)",
        "is_shooting_star": "유성 (하락 반전)",
        "is_marubozu_bullish": "강세 대양봉",
        "is_marubozu_bearish": "약세 대음봉",
        "is_spinning_top": "팽이",
        "is_bullish_engulfing": "강세 장악형",
        "is_bearish_engulfing": "약세 장악형",
        "is_piercing_line": "관통형 (상승)",
        "is_dark_cloud_cover": "먹구름 (하락)",
        "is_bullish_harami": "강세 잉태형",
        "is_bearish_harami": "약세 잉태형",
        "is_morning_star": "샛별 (강력 상승)",
        "is_evening_star": "저녁별 (강력 하락)",
        "is_three_white_soldiers": "삼병 (강력 상승)",
        "is_three_black_crows": "흑삼병 (강력 하락)",
    }
    detected = []
    for key, name in pattern_names.items():
        if pattern_dict.get(key):
            detected.append(name)
    return detected


# ═══════════════════════════════════════════════════════
# 공통: 종목 상세 모달 + 테이블 행 클릭 헬퍼
# ═══════════════════════════════════════════════════════
@st.dialog("종목 상세 분석", width="large")
def stock_detail_dialog(short_code: str, stock_name: str, target_date: str):
    """모달 다이얼로그: 종목 상세 차트 + 지표"""
    st.markdown(f"### {stock_name} ({short_code})")
    st.caption(f"기준일: {target_date}")

    if not PLOTLY_AVAILABLE:
        st.warning("Plotly가 필요합니다.")
        return

    svc = get_data_service()
    detail = svc.get_stock_detail_for_signal(short_code, target_date, lookback_days=120)
    prices = detail["prices"]
    indicators = detail["indicators"]
    latest = detail["latest_indicators"]
    latest_candle = detail["latest_candle"]

    if prices.empty:
        st.warning("가격 데이터가 없습니다.")
        return

    prices = prices.sort_values("trade_date")
    if not indicators.empty:
        indicators = indicators.sort_values("trade_date")
        merged = prices.merge(indicators, on=["trade_date", "short_code"], how="left")
    else:
        merged = prices.copy()

    # 가격 요약
    last = prices.iloc[-1]
    prev = prices.iloc[-2] if len(prices) > 1 else last
    chg = last["close"] - prev["close"]
    pct = (chg / prev["close"] * 100) if prev["close"] else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("현재가", format_price(last["close"]), delta=f"{chg:+,.0f} ({pct:+.2f}%)")
    m2.metric("고가", format_price(last["high"]))
    m3.metric("저가", format_price(last["low"]))
    m4.metric("거래량", format_number(last["volume"]))

    # 차트 탭
    chart_tabs = st.tabs(["가격 + MA + 볼린저", "일목균형표", "RSI / MACD"])

    with chart_tabs[0]:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04,
                            row_heights=[0.75, 0.25])
        fig.add_trace(go.Candlestick(
            x=merged["trade_date"], open=merged["open"], high=merged["high"],
            low=merged["low"], close=merged["close"],
            increasing_line_color="#FF3B30", increasing_fillcolor="#FF3B30",
            decreasing_line_color="#007AFF", decreasing_fillcolor="#007AFF",
            name="가격"), row=1, col=1)
        for col, nm, clr in [("sma_5", "MA5", "#FF9500"), ("sma_20", "MA20", "#34C759"), ("sma_60", "MA60", "#AF52DE")]:
            if col in merged.columns and merged[col].notna().any():
                fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged[col], name=nm,
                                         line=dict(color=clr, width=1)), row=1, col=1)
        if "bb_upper" in merged.columns and "bb_lower" in merged.columns:
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["bb_upper"], name="BB Upper",
                                     line=dict(color="rgba(150,150,150,0.5)", width=1, dash="dot")), row=1, col=1)
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["bb_lower"], name="BB Lower",
                                     line=dict(color="rgba(150,150,150,0.5)", width=1, dash="dot"),
                                     fill="tonexty", fillcolor="rgba(150,150,150,0.06)"), row=1, col=1)
        vc = ["#FF3B30" if c >= o else "#007AFF" for c, o in zip(merged["close"], merged["open"])]
        fig.add_trace(go.Bar(x=merged["trade_date"], y=merged["volume"], marker_color=vc,
                             showlegend=False, opacity=0.7), row=2, col=1)
        fig.update_layout(height=MODAL_PRICE_HEIGHT, xaxis_rangeslider_visible=False, hovermode="x unified",
                          legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                          margin=CHART_MARGIN)
        st.plotly_chart(fig, use_container_width=True)

    with chart_tabs[1]:
        icols = ["ichimoku_tenkan", "ichimoku_kijun", "ichimoku_senkou_a", "ichimoku_senkou_b"]
        if all(c in merged.columns for c in icols) and merged["ichimoku_tenkan"].notna().any():
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=merged["trade_date"], open=merged["open"], high=merged["high"],
                low=merged["low"], close=merged["close"],
                increasing_line_color="#FF3B30", increasing_fillcolor="#FF3B30",
                decreasing_line_color="#007AFF", decreasing_fillcolor="#007AFF", name="가격"))
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["ichimoku_tenkan"],
                                     name="전환선", line=dict(color="#007AFF", width=1)))
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["ichimoku_kijun"],
                                     name="기준선", line=dict(color="#FF3B30", width=1)))
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["ichimoku_senkou_a"],
                                     name="선행A", line=dict(color="rgba(52,199,89,0.7)", width=0.5)))
            fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["ichimoku_senkou_b"],
                                     name="선행B", line=dict(color="rgba(255,59,48,0.7)", width=0.5),
                                     fill="tonexty", fillcolor="rgba(200,200,200,0.15)"))
            fig.update_layout(height=MODAL_ICHIMOKU_HEIGHT, xaxis_rangeslider_visible=False, hovermode="x unified",
                              legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                              margin=CHART_MARGIN)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("일목균형표 데이터가 없습니다.")

    with chart_tabs[2]:
        has_rsi = "rsi_14" in merged.columns and merged["rsi_14"].notna().any()
        has_macd = "macd" in merged.columns and merged["macd"].notna().any()
        n = (1 if has_rsi else 0) + (1 if has_macd else 0)
        if n == 0:
            st.info("RSI/MACD 데이터가 없습니다.")
        else:
            titles = (["RSI (14)"] if has_rsi else []) + (["MACD"] if has_macd else [])
            fig = make_subplots(rows=n, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                                subplot_titles=titles)
            r = 1
            if has_rsi:
                fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["rsi_14"], name="RSI",
                                         line=dict(color="#5856D6", width=1.5)), row=r, col=1)
                fig.add_hline(y=70, line_dash="dash", line_color="rgba(255,59,48,0.5)", row=r, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="rgba(52,199,89,0.5)", row=r, col=1)
                fig.update_yaxes(range=[0, 100], row=r, col=1)
                r += 1
            if has_macd:
                fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["macd"], name="MACD",
                                         line=dict(color="#007AFF", width=1.5)), row=r, col=1)
                if "macd_signal" in merged.columns:
                    fig.add_trace(go.Scatter(x=merged["trade_date"], y=merged["macd_signal"], name="Signal",
                                             line=dict(color="#FF9500", width=1.5)), row=r, col=1)
                if "macd_histogram" in merged.columns:
                    hv = merged["macd_histogram"].fillna(0)
                    hc = ["#FF3B30" if v >= 0 else "#007AFF" for v in hv]
                    fig.add_trace(go.Bar(x=merged["trade_date"], y=hv, marker_color=hc,
                                         showlegend=False, opacity=0.6), row=r, col=1)
                fig.add_hline(y=0, line_color="rgba(0,0,0,0.3)", line_width=0.5, row=r, col=1)
            fig.update_layout(height=MODAL_INDICATOR_HEIGHT * n, hovermode="x unified",
                              legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                              margin=CHART_MARGIN_TITLED)
            st.plotly_chart(fig, use_container_width=True)

    # 지표 요약
    if latest:
        st.markdown("---")
        ic1, ic2, ic3 = st.columns(3)
        with ic1:
            st.markdown("**추세**")
            rv = latest.get("rsi_14")
            rs = "과매수" if rv and float(rv) > 70 else ("과매도" if rv and float(rv) < 30 else "중립")
            st.write(f"- RSI: **{rv}** ({rs})")
            st.write(f"- ADX: **{latest.get('adx_14', '-')}**")
            st.write(f"- BB: **{latest.get('bb_position', '-')}**%")
        with ic2:
            st.markdown("**모멘텀**")
            st.write(f"- MACD: **{latest.get('macd_cross', '-')}**")
            st.write(f"- Stoch: **{latest.get('stoch_k', '-')}**/**{latest.get('stoch_d', '-')}**")
            st.write(f"- CCI: **{latest.get('cci_20', '-')}**")
        with ic3:
            st.markdown("**일목 / 복합신호**")
            st.write(f"- 구름대: **{latest.get('price_vs_cloud', '-')}**")
            st.write(f"- TK교차: **{latest.get('ichimoku_tk_cross', '-')}**")
            cs = latest.get("complex_signal", "-")
            clr = signal_color(str(cs))
            st.markdown(f"- 복합: <span style='color:{clr};font-weight:bold'>{cs}</span>",
                        unsafe_allow_html=True)

    # 캔들 패턴
    if latest_candle:
        det = detected_patterns_text(latest_candle)
        if det:
            sig = latest_candle.get("trade_signal", "-")
            strength = latest_candle.get("signal_strength", 0)
            clr = signal_color(str(sig))
            st.markdown(f"**캔들 패턴:** {', '.join(det)} | "
                        f"<span style='color:{clr};font-weight:bold'>{sig}</span> (강도: {strength}/5)",
                        unsafe_allow_html=True)

    st.markdown("---")
    if st.button("닫기", type="primary", use_container_width=True, key="dlg_close"):
        st.rerun()


def _dataframe_with_detail(df, table_key: str, target_date: str,
                           show_click_hint: bool = True, **kwargs):
    """DataFrame + 행 클릭 시 모달 상세 보기.

    행을 클릭(선택)하면 stock_detail_dialog 모달이 열립니다.
    이전 선택과 동일한 행이면 모달을 다시 열지 않습니다.
    """
    if df.empty:
        return

    if show_click_hint:
        st.markdown(
            '<div style="height:3px;background:linear-gradient(90deg,#667eea,#764ba2);'
            'border-radius:2px;margin-bottom:4px"></div>'
            '<span style="font-size:0.78rem;color:#888;">'
            '행 클릭 → 상세 분석</span>',
            unsafe_allow_html=True,
        )

    event = st.dataframe(
        df, on_select="rerun", selection_mode="single-row",
        key=f"tbl_{table_key}", **kwargs,
    )

    cur = event.selection.rows[0] if event.selection.rows else None
    prev_key = f"_prev_{table_key}"
    prev = st.session_state.get(prev_key)

    if cur is not None and cur != prev:
        st.session_state[prev_key] = cur
        row = df.iloc[cur]
        code = str(row["short_code"])
        name = str(row.get("korean_name", code))
        row_date = str(row["stck_bsop_date"]) if "stck_bsop_date" in df.columns else target_date
        stock_detail_dialog(code, name, row_date)
    elif cur is None:
        st.session_state.pop(prev_key, None)


def _filter_df_by_stock_search(df: pd.DataFrame, search_term: str) -> pd.DataFrame:
    """종목코드 또는 종목명으로 DataFrame 필터링"""
    if not search_term.strip():
        return df
    term = search_term.strip()
    mask = df["short_code"].str.contains(term, case=False, na=False)
    if "korean_name" in df.columns:
        mask |= df["korean_name"].str.contains(term, case=False, na=False)
    return df[mask].reset_index(drop=True)


# ═══════════════════════════════════════════════════════
# Page 1: 홈/대시보드
# ═══════════════════════════════════════════════════════
def page_home():
    st.title("홈 / 대시보드")

    # 시장 요약 카드
    summary = cached_market_summary()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("추적 종목 수", format_number(summary.get("tracked_stocks")))
    c2.metric("최근 가격 업데이트", str(summary.get("last_update", "-")))
    c3.metric("최근 지표 업데이트", str(summary.get("indicator_date", "-")))
    c4.metric("KOSPI 종목 수", format_number(summary.get("kospi_count")))
    c5.metric("KOSDAQ 종목 수", format_number(summary.get("kosdaq_count")))

    st.markdown("---")

    # 기준일 선택
    dates = cached_screening_dates()
    if not dates:
        st.warning("기술적 지표 데이터가 없습니다.")
        return

    target_date = st.selectbox("기준일 선택", dates, index=0, key="home_date")

    # ── 복합 매수 신호 ──
    st.subheader("복합 매수 신호 종목")
    df_buy = cached_complex_buy_signals(target_date)
    if df_buy.empty:
        st.info("해당 날짜에 복합 매수 신호 종목이 없습니다.")
    else:
        st.write(f"총 **{len(df_buy)}**개 종목")
        display_cols = [c for c in ["short_code", "korean_name", "close_price", "complex_signal",
                                    "complex_pattern_score", "price_vs_cloud", "ichimoku_tk_cross",
                                    "rsi_14", "macd_cross"] if c in df_buy.columns]
        _dataframe_with_detail(
            df_buy[display_cols].reset_index(drop=True),
            table_key="home_buy",
            target_date=target_date,
            use_container_width=True,
            hide_index=True,
            column_config={
                "short_code": st.column_config.TextColumn("종목코드", width="small"),
                "korean_name": st.column_config.TextColumn("종목명"),
                "close_price": st.column_config.NumberColumn("종가", format="%d"),
                "complex_signal": st.column_config.TextColumn("복합신호"),
                "complex_pattern_score": st.column_config.NumberColumn("패턴점수", format="%.2f"),
                "rsi_14": st.column_config.NumberColumn("RSI", format="%.1f"),
                "macd_cross": st.column_config.TextColumn("MACD교차"),
            },
        )

    st.markdown("---")

    # ── 캔들 패턴 알림 ──
    st.subheader("캔들 패턴 알림")
    df_candle = cached_candle_alerts(target_date)
    if df_candle.empty:
        st.info("해당 날짜에 주요 캔들 패턴이 없습니다.")
    else:
        buy_signals = df_candle[df_candle["trade_signal"].isin(["STRONG_BUY", "BUY"])]
        sell_signals = df_candle[df_candle["trade_signal"].isin(["STRONG_SELL", "SELL"])]

        col_buy, col_sell = st.columns(2)

        with col_buy:
            st.markdown("**매수 신호 캔들 패턴**")
            if buy_signals.empty:
                st.info("매수 신호 없음")
            else:
                display_cols = [c for c in ["short_code", "korean_name", "close_price", "trade_signal",
                                            "signal_strength", "candle_type"] if c in buy_signals.columns]
                _dataframe_with_detail(
                    buy_signals[display_cols].reset_index(drop=True),
                    table_key="home_candle_buy",
                    target_date=target_date,
                    use_container_width=True, hide_index=True,
                )

        with col_sell:
            st.markdown("**매도 신호 캔들 패턴**")
            if sell_signals.empty:
                st.info("매도 신호 없음")
            else:
                display_cols = [c for c in ["short_code", "korean_name", "close_price", "trade_signal",
                                            "signal_strength", "candle_type"] if c in sell_signals.columns]
                _dataframe_with_detail(
                    sell_signals[display_cols].reset_index(drop=True),
                    table_key="home_candle_sell",
                    target_date=target_date,
                    use_container_width=True, hide_index=True,
                )


# ═══════════════════════════════════════════════════════
# Page 2: 개별 종목 분석
# ═══════════════════════════════════════════════════════
def page_stock_analysis():
    st.title("개별 종목 분석")

    if not PLOTLY_AVAILABLE:
        st.error("Plotly가 설치되지 않았습니다. `pip install plotly` 후 다시 시도하세요.")
        return

    svc = get_data_service()
    stock_df = cached_stock_codes()
    if stock_df.empty:
        st.warning("종목 정보를 불러올 수 없습니다.")
        return

    options = build_stock_options(stock_df)
    option_labels = list(options.keys())

    # 컨트롤 영역
    col_sel, col_period = st.columns([3, 1])
    with col_sel:
        selected_label = st.selectbox("종목 선택", option_labels, index=0, key="stock_select")
    with col_period:
        period = st.selectbox("기간", ["1개월", "3개월", "6개월", "1년", "2년", "전체"], index=2, key="stock_period")

    short_code = options[selected_label]
    stock_name = selected_label.split("(")[-1].rstrip(")")

    # 날짜 계산
    dates = cached_screening_dates()
    end_date = dates[0] if dates else datetime.now().strftime("%Y-%m-%d")
    start_date = get_period_start(period, end_date)

    # 데이터 로드
    prices = cached_stock_prices([short_code], start_date, end_date)
    indicators = cached_technical_indicators([short_code], start_date, end_date)
    candle_pats = cached_candle_patterns([short_code], start_date, end_date)

    if prices.empty:
        st.warning("해당 기간에 주가 데이터가 없습니다.")
        return

    prices = prices.sort_values("trade_date")

    # ── 최신 가격 요약 카드 ──
    last_row = prices.iloc[-1]
    prev_row = prices.iloc[-2] if len(prices) > 1 else last_row
    price_change = last_row["close"] - prev_row["close"]
    price_change_pct = (price_change / prev_row["close"] * 100) if prev_row["close"] else 0

    pc1, pc2, pc3, pc4 = st.columns(4)
    pc1.metric("현재가", format_price(last_row["close"]),
               delta=f"{price_change:+,.0f} ({price_change_pct:+.2f}%)")
    pc2.metric("시가", format_price(last_row["open"]))
    pc3.metric("고가", format_price(last_row["high"]))
    pc4.metric("저가", format_price(last_row["low"]))

    period_high = prices["high"].max()
    period_low = prices["low"].min()
    pc5, pc6 = st.columns(2)
    pc5.metric("거래량", format_number(last_row["volume"]))
    pc6.metric("기간 고/저", f"{format_number(period_high)} / {format_number(period_low)}")

    st.markdown("---")

    # 데이터 병합
    if not indicators.empty:
        indicators = indicators.sort_values("trade_date")
        merged = prices.merge(indicators, on=["trade_date", "short_code"], how="left")
    else:
        merged = prices.copy()

    # ── 차트 유형 선택 ──
    chart_tabs = st.tabs(["메인 차트 (캔들+지표)", "스토캐스틱/ADX", "일목균형표"])

    with chart_tabs[0]:
        _render_main_chart(merged, stock_name)

    with chart_tabs[1]:
        _render_stoch_adx_chart(merged, stock_name)

    with chart_tabs[2]:
        _render_ichimoku_chart(merged, stock_name)

    st.markdown("---")

    # ── 기술적 지표 요약 패널 ──
    st.subheader("기술적 지표 요약")

    latest = svc.get_latest_indicators(short_code)
    if latest:
        ind_c1, ind_c2, ind_c3 = st.columns(3)

        with ind_c1:
            st.markdown("**추세 지표**")
            rsi_val = latest.get("rsi_14")
            rsi_status = "과매수" if rsi_val and float(rsi_val) > 70 else ("과매도" if rsi_val and float(rsi_val) < 30 else "중립")
            st.write(f"- RSI (14): **{rsi_val}** ({rsi_status})")
            st.write(f"- ADX (14): **{latest.get('adx_14', '-')}** ({'강한 추세' if latest.get('adx_14') and float(latest.get('adx_14', 0)) > 25 else '약한 추세'})")
            st.write(f"- CCI (20): **{latest.get('cci_20', '-')}**")
            st.write(f"- 볼린저 위치: **{latest.get('bb_position', '-')}**%")

        with ind_c2:
            st.markdown("**모멘텀 지표**")
            st.write(f"- MACD Cross: **{latest.get('macd_cross', '-')}**")
            st.write(f"- MACD Line: **{latest.get('macd_line', '-')}**")
            st.write(f"- MACD Signal: **{latest.get('macd_signal_line', '-')}**")
            st.write(f"- MACD Histogram: **{latest.get('macd_histogram', '-')}**")
            st.write(f"- Stoch %K: **{latest.get('stoch_k', '-')}**")
            st.write(f"- Stoch %D: **{latest.get('stoch_d', '-')}**")

        with ind_c3:
            st.markdown("**일목균형표 / 복합 신호**")
            st.write(f"- 가격 vs 구름대: **{latest.get('price_vs_cloud', '-')}**")
            st.write(f"- 전환/기준선 교차: **{latest.get('ichimoku_tk_cross', '-')}**")
            complex_signal = latest.get("complex_signal", "-")
            score = latest.get("complex_pattern_score", "-")
            color = signal_color(str(complex_signal))
            st.markdown(f"- 복합 신호: <span style='color:{color};font-weight:bold'>{complex_signal}</span> (점수: {score})",
                        unsafe_allow_html=True)
            st.write(f"- 기준일: {latest.get('stck_bsop_date', '-')}")
    else:
        st.info("기술적 지표 데이터가 없습니다.")

    st.markdown("---")

    # ── 감지된 캔들 패턴 ──
    st.subheader("감지된 캔들 패턴")
    pattern = svc.get_latest_candle_pattern(short_code)
    if pattern:
        detected = detected_patterns_text(pattern)
        if detected:
            signal = pattern.get("trade_signal", "-")
            strength = pattern.get("signal_strength", 0)
            color = signal_color(str(signal))
            st.markdown(
                f"매매 신호: <span style='color:{color};font-weight:bold'>{signal}</span> | "
                f"신호 강도: **{strength}/5** | 기준일: {pattern.get('stck_bsop_date', '-')}",
                unsafe_allow_html=True
            )
            cols = st.columns(min(len(detected), 4))
            for i, pat_name in enumerate(detected):
                cols[i % len(cols)].success(pat_name) if "상승" in pat_name or "강세" in pat_name or "해머" in pat_name else \
                    cols[i % len(cols)].error(pat_name) if "하락" in pat_name or "약세" in pat_name else \
                    cols[i % len(cols)].info(pat_name)
        else:
            st.info("최근 감지된 패턴이 없습니다.")
    else:
        st.info("캔들 패턴 데이터가 없습니다.")

    st.markdown("---")

    # ── 최근 가격 데이터 테이블 ──
    st.subheader("최근 가격 데이터")
    recent = prices.tail(20).sort_values("trade_date", ascending=False).copy()
    recent["등락률"] = recent["close"].pct_change(periods=-1) * 100  # 이전일 대비
    display_price = recent[["trade_date", "open", "high", "low", "close", "volume", "등락률"]].copy()
    display_price.columns = ["일자", "시가", "고가", "저가", "종가", "거래량", "등락률(%)"]
    st.dataframe(
        display_price,
        use_container_width=True,
        hide_index=True,
        column_config={
            "일자": st.column_config.DateColumn("일자", format="YYYY-MM-DD"),
            "시가": st.column_config.NumberColumn("시가", format="%d"),
            "고가": st.column_config.NumberColumn("고가", format="%d"),
            "저가": st.column_config.NumberColumn("저가", format="%d"),
            "종가": st.column_config.NumberColumn("종가", format="%d"),
            "거래량": st.column_config.NumberColumn("거래량", format="%d"),
            "등락률(%)": st.column_config.NumberColumn("등락률(%)", format="%.2f"),
        },
    )

    # ── 캔들 패턴 이력 테이블 ──
    if not candle_pats.empty:
        st.subheader("캔들 패턴 이력")
        pat_display = candle_pats.sort_values("trade_date", ascending=False).head(20)
        pat_cols = [c for c in ["trade_date", "trade_signal", "signal_strength"] if c in pat_display.columns]
        # 감지된 패턴명 추가
        pat_names_list = []
        for _, row in pat_display.iterrows():
            names = detected_patterns_text(row.to_dict())
            pat_names_list.append(", ".join(names) if names else "-")
        pat_display = pat_display[pat_cols].copy()
        pat_display["감지 패턴"] = pat_names_list
        st.dataframe(pat_display, use_container_width=True, hide_index=True)


def _render_main_chart(merged, stock_name):
    """메인 차트: 캔들스틱 + MA + 볼린저 + 거래량 + RSI + MACD"""
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.45, 0.13, 0.21, 0.21],
        subplot_titles=(
            f"{stock_name} - 가격 차트",
            "거래량",
            "RSI (14)",
            "MACD",
        ),
    )

    # Row 1: 캔들스틱 (한국식: 빨강=상승, 파랑=하락)
    fig.add_trace(
        go.Candlestick(
            x=merged["trade_date"],
            open=merged["open"], high=merged["high"],
            low=merged["low"], close=merged["close"],
            increasing_line_color="#FF3B30", increasing_fillcolor="#FF3B30",
            decreasing_line_color="#007AFF", decreasing_fillcolor="#007AFF",
            name="가격",
        ),
        row=1, col=1,
    )

    # 이동평균선 (5/20/60/120)
    ma_configs = [
        ("sma_5", "MA5", "#FF9500", 1),
        ("sma_20", "MA20", "#34C759", 1.2),
        ("sma_60", "MA60", "#AF52DE", 1.5),
        ("sma_120", "MA120", "#FF2D55", 1.5),
    ]
    for ma_col, ma_name, color, width in ma_configs:
        if ma_col in merged.columns and merged[ma_col].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=merged["trade_date"], y=merged[ma_col],
                    name=ma_name, line=dict(color=color, width=width),
                ),
                row=1, col=1,
            )

    # 볼린저밴드
    if "bb_upper" in merged.columns and "bb_lower" in merged.columns:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["bb_upper"],
                name="BB Upper", line=dict(color="rgba(150,150,150,0.5)", width=1, dash="dot"),
                showlegend=True,
            ),
            row=1, col=1,
        )
        if "bb_middle" in merged.columns:
            fig.add_trace(
                go.Scatter(
                    x=merged["trade_date"], y=merged["bb_middle"],
                    name="BB Middle", line=dict(color="rgba(150,150,150,0.7)", width=1, dash="dash"),
                    showlegend=False,
                ),
                row=1, col=1,
            )
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["bb_lower"],
                name="BB Lower", line=dict(color="rgba(150,150,150,0.5)", width=1, dash="dot"),
                fill="tonexty", fillcolor="rgba(150,150,150,0.06)",
                showlegend=True,
            ),
            row=1, col=1,
        )

    # Row 2: 거래량 (상승=빨강, 하락=파랑)
    vol_colors = ["#FF3B30" if c >= o else "#007AFF" for c, o in zip(merged["close"], merged["open"])]
    fig.add_trace(
        go.Bar(
            x=merged["trade_date"], y=merged["volume"],
            marker_color=vol_colors, name="거래량", showlegend=False,
            opacity=0.7,
        ),
        row=2, col=1,
    )
    # 거래량 이동평균 (5일, 20일)
    if "volume" in merged.columns and len(merged) > 5:
        vol_ma5 = merged["volume"].rolling(5).mean()
        vol_ma20 = merged["volume"].rolling(20).mean()
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=vol_ma5,
                name="거래량 MA5", line=dict(color="#FF9500", width=1),
                showlegend=False,
            ),
            row=2, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=vol_ma20,
                name="거래량 MA20", line=dict(color="#5856D6", width=1),
                showlegend=False,
            ),
            row=2, col=1,
        )

    # Row 3: RSI
    if "rsi_14" in merged.columns:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["rsi_14"],
                name="RSI", line=dict(color="#5856D6", width=1.5),
            ),
            row=3, col=1,
        )
        # 과매수/과매도 기준선
        fig.add_hline(y=70, line_dash="dash", line_color="rgba(255,59,48,0.6)", line_width=1, row=3, col=1,
                      annotation_text="과매수(70)", annotation_position="right")
        fig.add_hline(y=30, line_dash="dash", line_color="rgba(52,199,89,0.6)", line_width=1, row=3, col=1,
                      annotation_text="과매도(30)", annotation_position="right")
        fig.add_hline(y=50, line_dash="dot", line_color="rgba(0,0,0,0.2)", line_width=0.5, row=3, col=1)
        fig.add_hrect(y0=70, y1=100, fillcolor="rgba(255,59,48,0.05)", line_width=0, row=3, col=1)
        fig.add_hrect(y0=0, y1=30, fillcolor="rgba(52,199,89,0.05)", line_width=0, row=3, col=1)

    # Row 4: MACD + Signal + Histogram
    if "macd" in merged.columns:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["macd"],
                name="MACD", line=dict(color="#007AFF", width=1.5),
            ),
            row=4, col=1,
        )
    if "macd_signal" in merged.columns:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["macd_signal"],
                name="Signal", line=dict(color="#FF9500", width=1.5),
            ),
            row=4, col=1,
        )
    if "macd_histogram" in merged.columns:
        hist_vals = merged["macd_histogram"].fillna(0)
        hist_colors = ["#FF3B30" if v >= 0 else "#007AFF" for v in hist_vals]
        fig.add_trace(
            go.Bar(
                x=merged["trade_date"], y=hist_vals,
                marker_color=hist_colors, name="Histogram", showlegend=False,
                opacity=0.6,
            ),
            row=4, col=1,
        )
    fig.add_hline(y=0, line_color="rgba(0,0,0,0.3)", line_width=0.5, row=4, col=1)

    fig.update_layout(
        height=MAIN_CHART_HEIGHT,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=CHART_MARGIN_TITLED,
        hovermode="x unified",
    )
    fig.update_yaxes(title_text="가격 (원)", row=1, col=1)
    fig.update_yaxes(title_text="거래량", row=2, col=1)
    fig.update_yaxes(title_text="RSI", row=3, col=1, range=[0, 100])
    fig.update_yaxes(title_text="MACD", row=4, col=1)

    st.plotly_chart(fig, use_container_width=True)


def _render_stoch_adx_chart(merged, stock_name):
    """스토캐스틱 오실레이터 + ADX 차트"""
    has_stoch = "stoch_k" in merged.columns and merged["stoch_k"].notna().any()
    has_adx = "adx" in merged.columns and merged["adx"].notna().any()

    if not has_stoch and not has_adx:
        st.info("스토캐스틱/ADX 데이터가 없습니다.")
        return

    num_rows = (1 if has_stoch else 0) + (1 if has_adx else 0)
    titles = []
    if has_stoch:
        titles.append("Stochastic Oscillator (%K, %D)")
    if has_adx:
        titles.append("ADX (14) - 추세 강도")

    fig = make_subplots(
        rows=num_rows, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=titles,
    )

    current_row = 1

    if has_stoch:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["stoch_k"],
                name="%K", line=dict(color="#007AFF", width=1.5),
            ),
            row=current_row, col=1,
        )
        if "stoch_d" in merged.columns:
            fig.add_trace(
                go.Scatter(
                    x=merged["trade_date"], y=merged["stoch_d"],
                    name="%D", line=dict(color="#FF9500", width=1.5),
                ),
                row=current_row, col=1,
            )
        fig.add_hline(y=80, line_dash="dash", line_color="rgba(255,59,48,0.5)", line_width=1,
                      row=current_row, col=1, annotation_text="과매수(80)")
        fig.add_hline(y=20, line_dash="dash", line_color="rgba(52,199,89,0.5)", line_width=1,
                      row=current_row, col=1, annotation_text="과매도(20)")
        fig.add_hrect(y0=80, y1=100, fillcolor="rgba(255,59,48,0.05)", line_width=0, row=current_row, col=1)
        fig.add_hrect(y0=0, y1=20, fillcolor="rgba(52,199,89,0.05)", line_width=0, row=current_row, col=1)
        fig.update_yaxes(title_text="Stochastic", range=[0, 100], row=current_row, col=1)
        current_row += 1

    if has_adx:
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["adx"],
                name="ADX", line=dict(color="#AF52DE", width=2),
                fill="tozeroy", fillcolor="rgba(175,82,222,0.1)",
            ),
            row=current_row, col=1,
        )
        fig.add_hline(y=25, line_dash="dash", line_color="rgba(0,0,0,0.3)", line_width=1,
                      row=current_row, col=1, annotation_text="추세 기준(25)")
        fig.update_yaxes(title_text="ADX", row=current_row, col=1)

    fig.update_layout(
        height=STOCH_ADX_HEIGHT_PER_ROW * num_rows,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=CHART_MARGIN_TITLED,
        hovermode="x unified",
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_ichimoku_chart(merged, stock_name):
    """일목균형표 차트"""
    ichimoku_cols = ["ichimoku_tenkan", "ichimoku_kijun", "ichimoku_senkou_a", "ichimoku_senkou_b"]
    has_ichimoku = all(c in merged.columns for c in ichimoku_cols) and merged["ichimoku_tenkan"].notna().any()

    if not has_ichimoku:
        st.info("일목균형표 데이터가 없습니다.")
        return

    fig = go.Figure()

    # 캔들스틱
    fig.add_trace(
        go.Candlestick(
            x=merged["trade_date"],
            open=merged["open"], high=merged["high"],
            low=merged["low"], close=merged["close"],
            increasing_line_color="#FF3B30", increasing_fillcolor="#FF3B30",
            decreasing_line_color="#007AFF", decreasing_fillcolor="#007AFF",
            name="가격",
        )
    )

    # 전환선 (9일)
    fig.add_trace(
        go.Scatter(
            x=merged["trade_date"], y=merged["ichimoku_tenkan"],
            name="전환선 (9)", line=dict(color="#007AFF", width=1),
        )
    )

    # 기준선 (26일)
    fig.add_trace(
        go.Scatter(
            x=merged["trade_date"], y=merged["ichimoku_kijun"],
            name="기준선 (26)", line=dict(color="#FF3B30", width=1),
        )
    )

    # 선행스팬 A
    fig.add_trace(
        go.Scatter(
            x=merged["trade_date"], y=merged["ichimoku_senkou_a"],
            name="선행스팬A", line=dict(color="rgba(52,199,89,0.7)", width=0.5),
        )
    )

    # 선행스팬 B (구름대 채우기)
    fig.add_trace(
        go.Scatter(
            x=merged["trade_date"], y=merged["ichimoku_senkou_b"],
            name="선행스팬B", line=dict(color="rgba(255,59,48,0.7)", width=0.5),
            fill="tonexty", fillcolor="rgba(200,200,200,0.15)",
        )
    )

    # 후행스팬
    if "ichimoku_chikou" in merged.columns and merged["ichimoku_chikou"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=merged["trade_date"], y=merged["ichimoku_chikou"],
                name="후행스팬", line=dict(color="#FF9500", width=1, dash="dot"),
            )
        )

    fig.update_layout(
        title=f"{stock_name} - 일목균형표",
        height=ICHIMOKU_FULL_HEIGHT,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=CHART_MARGIN_TITLED,
        hovermode="x unified",
        yaxis_title="가격 (원)",
    )
    st.plotly_chart(fig, use_container_width=True)


# ═══════════════════════════════════════════════════════
# Page 3: 기술적 스크리닝
# ═══════════════════════════════════════════════════════
def page_screening():
    st.title("기술적 스크리닝")

    dates = cached_screening_dates()
    if not dates:
        st.warning("기술적 지표 데이터가 없습니다.")
        return

    svc = get_data_service()

    # 날짜 선택 모드
    st.subheader("날짜 선택")
    date_mode = st.radio("조회 방식", ["단일 날짜", "날짜 범위 검색"], horizontal=True, key="screen_date_mode")

    if date_mode == "단일 날짜":
        target_date = st.selectbox("기준일 선택", dates, index=0, key="screen_date")
        screening_dates = [target_date]
    else:
        dc1, dc2 = st.columns(2)
        latest_date = pd.to_datetime(dates[0]).date() if dates else datetime.now().date()
        earliest_date = pd.to_datetime(dates[-1]).date() if dates else (datetime.now() - timedelta(days=60)).date()
        with dc1:
            search_start = st.date_input("시작일", value=latest_date - timedelta(days=7), key="screen_start",
                                         min_value=earliest_date, max_value=latest_date)
        with dc2:
            search_end = st.date_input("종료일", value=latest_date, key="screen_end",
                                       min_value=earliest_date, max_value=latest_date)
        screening_dates = svc.get_screening_dates_in_range(str(search_start), str(search_end))
        if not screening_dates:
            st.warning(f"{search_start} ~ {search_end} 기간에 데이터가 없습니다.")
            return
        st.info(f"조회 기간: {search_start} ~ {search_end} ({len(screening_dates)}일)")

    # 종목 검색 필터
    stock_search = st.text_input(
        "종목 검색 (코드 또는 종목명)",
        key="screen_stock_search",
        placeholder="예: 005930 또는 삼성전자",
    )

    st.markdown("---")

    tab_names = [
        "복합 매수 신호",
        "구름대 상향 돌파",
        "삼역호전",
        "이평선 정배열",
        "RSI 과매도",
        "MACD 골든크로스",
        "구름대 지지 반등",
    ]
    tabs = st.tabs(tab_names)

    screening_configs = [
        ("복합 매수 신호", "복합 기술적 지표 기반 BUY/STRONG_BUY 종목", svc.get_complex_buy_signals),
        ("구름대 상향 돌파", "가격이 일목균형표 구름대를 상향 돌파한 종목 (강한 매수 신호)", svc.get_cloud_breakout_up),
        ("삼역호전", "일목균형표 삼역호전 조건 충족 종목 (강력 매수)", svc.get_sangyaku_bullish),
        ("이평선 정배열 + 구름대 위", "5일 > 20일 > 60일 이평선 정배열 + 구름대 위에 위치", svc.get_ma_aligned_above_cloud),
        ("RSI 과매도 (RSI < 30)", "RSI 14일 기준 30 미만인 과매도 종목 (반등 가능성)", svc.get_rsi_oversold),
        ("MACD 골든크로스", "MACD 선이 시그널 선을 상향 돌파한 종목", svc.get_macd_golden_cross),
        ("구름대 지지 반등", "구름대 지지선에서 반등 시그널이 나타난 종목", svc.get_cloud_support_bounce),
    ]

    for tab_idx, (tab, (label, description, func)) in enumerate(zip(tabs, screening_configs)):
        with tab:
            st.subheader(label)
            st.caption(description)

            # 고유한 테이블 키 생성
            safe_label = label.replace(" ", "_").replace("+", "p").replace("/", "")
            tbl_key = f"screen_{safe_label}"

            if len(screening_dates) == 1:
                df = func(screening_dates[0])
                df = _filter_df_by_stock_search(df, stock_search) if not df.empty else df
                if df.empty:
                    st.info(f"{screening_dates[0]} 기준 해당 조건 종목이 없습니다.")
                else:
                    st.write(f"총 **{len(df)}**개 종목")
                    _dataframe_with_detail(
                        df.reset_index(drop=True), table_key=tbl_key,
                        target_date=screening_dates[0],
                        use_container_width=True, hide_index=True,
                    )
            else:
                all_dfs = []
                for d in screening_dates:
                    day_df = func(d)
                    if not day_df.empty:
                        all_dfs.append(day_df)

                if not all_dfs:
                    st.info(f"해당 기간에 조건을 충족하는 종목이 없습니다.")
                else:
                    combined = pd.concat(all_dfs, ignore_index=True)
                    date_col = "stck_bsop_date" if "stck_bsop_date" in combined.columns else None

                    # 날짜별 필터
                    if date_col:
                        unique_dates = sorted(combined[date_col].unique(), reverse=True)
                        date_filter = st.selectbox(
                            "날짜별 필터", ["전체"] + [str(d) for d in unique_dates],
                            key=f"screen_range_{safe_label}",
                        )
                        if date_filter != "전체":
                            combined = combined[combined[date_col].astype(str) == date_filter]

                    # 종목 검색 필터 적용
                    combined = _filter_df_by_stock_search(combined, stock_search)

                    if combined.empty:
                        st.info("검색 조건에 맞는 종목이 없습니다.")
                    else:
                        st.write(f"총 **{len(combined)}**개 결과")
                        first_date = str(combined.iloc[0].get("stck_bsop_date", screening_dates[0])) \
                            if "stck_bsop_date" in combined.columns else screening_dates[0]
                        _dataframe_with_detail(
                            combined.reset_index(drop=True), table_key=f"{tbl_key}_range",
                            target_date=first_date,
                            use_container_width=True, hide_index=True,
                        )

                    # 날짜별 종목 수 요약 차트
                    if date_col and PLOTLY_AVAILABLE:
                        full_combined = pd.concat(all_dfs, ignore_index=True)
                        full_combined = _filter_df_by_stock_search(full_combined, stock_search)
                        if not full_combined.empty:
                            u_dates = sorted(full_combined[date_col].unique(), reverse=True)
                            if len(u_dates) > 1:
                                date_counts = full_combined.groupby(date_col).size().reset_index(name="종목수")
                                date_counts = date_counts.sort_values(date_col)
                                fig = go.Figure(go.Bar(
                                    x=date_counts[date_col].astype(str),
                                    y=date_counts["종목수"],
                                    marker_color="#667eea",
                                ))
                                fig.update_layout(
                                    height=250, xaxis_title="날짜", yaxis_title="종목 수",
                                    margin=CHART_MARGIN,
                                )
                                st.plotly_chart(fig, use_container_width=True)


# ═══════════════════════════════════════════════════════
# Page 4: 거래 내역
# ═══════════════════════════════════════════════════════
def page_trades():
    st.title("거래 내역")

    svc = get_data_service()

    # 필터
    st.subheader("조회 필터")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        start_date = st.date_input("시작일", value=datetime.now() - timedelta(days=365), key="trade_start")
    with col2:
        end_date = st.date_input("종료일", value=datetime.now(), key="trade_end")
    with col3:
        filter_code = st.text_input("종목코드 (선택)", key="trade_code", placeholder="예: 005930")
    with col4:
        filter_side = st.selectbox("매수/매도", ["전체", "BUY", "SELL"], key="trade_side")

    side_val = filter_side if filter_side != "전체" else None
    code_val = filter_code.strip() if filter_code.strip() else None

    trades_df = svc.get_simulation_trades(
        start_date=str(start_date),
        end_date=str(end_date),
        short_code=code_val,
        side=side_val,
    )

    if trades_df.empty:
        st.info("조회된 거래 내역이 없습니다. (tb_simulation_trades 테이블에 데이터가 필요합니다)")
        return

    # 매도 거래만 필터 (실현 손익 분석)
    sell_trades = trades_df[trades_df["side"] == "SELL"].copy()
    buy_trades = trades_df[trades_df["side"] == "BUY"].copy()

    st.markdown("---")

    # ── 요약 카드 ──
    st.subheader("거래 요약")
    total_sell_trades = len(sell_trades)
    total_buy_trades = len(buy_trades)
    if total_sell_trades > 0:
        wins = (sell_trades["realized_pnl"] > 0).sum()
        losses = (sell_trades["realized_pnl"] <= 0).sum()
        win_rate = wins / total_sell_trades * 100
        total_pnl = sell_trades["realized_pnl"].sum()
        avg_pnl = sell_trades["realized_pnl"].mean()
        max_profit = sell_trades["realized_pnl"].max()
        max_loss = sell_trades["realized_pnl"].min()
        total_commission = sell_trades["commission"].sum() if "commission" in sell_trades.columns else 0
        total_tax = sell_trades["tax"].sum() if "tax" in sell_trades.columns else 0
    else:
        wins = losses = 0
        win_rate = total_pnl = avg_pnl = max_profit = max_loss = 0
        total_commission = total_tax = 0

    r1c1, r1c2, r1c3, r1c4, r1c5, r1c6 = st.columns(6)
    r1c1.metric("총 매수", f"{total_buy_trades}건")
    r1c2.metric("총 매도", f"{total_sell_trades}건")
    r1c3.metric("승/패", f"{wins}W / {losses}L")
    r1c4.metric("승률", format_pct(win_rate, 1))
    r1c5.metric("총 손익", format_number(total_pnl))
    r1c6.metric("평균 손익", format_number(avg_pnl))

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    r2c1.metric("최대 수익", format_number(max_profit))
    r2c2.metric("최대 손실", format_number(max_loss))
    r2c3.metric("총 수수료", format_number(total_commission))
    r2c4.metric("총 세금", format_number(total_tax))

    st.markdown("---")

    # ── 차트 영역 ──
    if PLOTLY_AVAILABLE and total_sell_trades > 0:
        chart_tab1, chart_tab2, chart_tab3 = st.tabs(["손익 분석", "시계열 분석", "종목별 분석"])

        with chart_tab1:
            ch1, ch2 = st.columns(2)

            with ch1:
                st.markdown("**손익 분포 히스토그램**")
                fig_hist = go.Figure()
                # 수익/손실 분리
                profit_trades = sell_trades[sell_trades["realized_pnl"] > 0]["realized_pnl"]
                loss_trades = sell_trades[sell_trades["realized_pnl"] <= 0]["realized_pnl"]
                if not profit_trades.empty:
                    fig_hist.add_trace(go.Histogram(x=profit_trades, name="수익", marker_color="#FF3B30", opacity=0.7))
                if not loss_trades.empty:
                    fig_hist.add_trace(go.Histogram(x=loss_trades, name="손실", marker_color="#007AFF", opacity=0.7))
                fig_hist.update_layout(
                    height=TRADES_CHART_HEIGHT, barmode="overlay",
                    xaxis_title="손익 (원)", yaxis_title="횟수",
                    margin=CHART_MARGIN,
                )
                st.plotly_chart(fig_hist, use_container_width=True)

            with ch2:
                st.markdown("**승/패 비율**")
                fig_pie = go.Figure(go.Pie(
                    labels=["수익", "손실"],
                    values=[wins, losses],
                    marker_colors=["#FF3B30", "#007AFF"],
                    hole=0.4,
                    textinfo="percent+value",
                ))
                fig_pie.update_layout(height=TRADES_CHART_HEIGHT, margin=CHART_MARGIN)
                st.plotly_chart(fig_pie, use_container_width=True)

        with chart_tab2:
            ch3, ch4 = st.columns(2)

            with ch3:
                st.markdown("**누적 손익 추이**")
                sell_sorted = sell_trades.sort_values("trade_date")
                cum_pnl = sell_sorted["realized_pnl"].cumsum()
                fig_cum = go.Figure()
                fig_cum.add_trace(go.Scatter(
                    x=sell_sorted["trade_date"], y=cum_pnl,
                    line=dict(color="#34C759", width=2),
                    fill="tozeroy", fillcolor="rgba(52,199,89,0.1)",
                    name="누적 손익",
                ))
                fig_cum.add_hline(y=0, line_color="rgba(0,0,0,0.3)", line_width=1)
                fig_cum.update_layout(
                    height=TRADES_CHART_HEIGHT, xaxis_title="일자", yaxis_title="누적 손익 (원)",
                    margin=CHART_MARGIN,
                )
                st.plotly_chart(fig_cum, use_container_width=True)

            with ch4:
                st.markdown("**월별 손익 추이**")
                sell_sorted2 = sell_trades.copy()
                sell_sorted2["month"] = pd.to_datetime(sell_sorted2["trade_date"]).dt.to_period("M").astype(str)
                monthly_pnl = sell_sorted2.groupby("month")["realized_pnl"].sum().reset_index()
                monthly_colors = ["#FF3B30" if v >= 0 else "#007AFF" for v in monthly_pnl["realized_pnl"]]
                fig_monthly = go.Figure(go.Bar(
                    x=monthly_pnl["month"], y=monthly_pnl["realized_pnl"],
                    marker_color=monthly_colors,
                ))
                fig_monthly.add_hline(y=0, line_color="rgba(0,0,0,0.3)", line_width=1)
                fig_monthly.update_layout(
                    height=TRADES_CHART_HEIGHT, xaxis_title="월", yaxis_title="월별 손익 (원)",
                    margin=CHART_MARGIN,
                )
                st.plotly_chart(fig_monthly, use_container_width=True)

        with chart_tab3:
            st.markdown("**종목별 거래 횟수 및 손익**")
            stock_stats = sell_trades.groupby("short_code").agg(
                거래수=("realized_pnl", "count"),
                총손익=("realized_pnl", "sum"),
            ).reset_index().sort_values("총손익", ascending=True)

            fig_stock = make_subplots(rows=1, cols=2, subplot_titles=("종목별 거래 횟수", "종목별 총 손익"))

            fig_stock.add_trace(
                go.Bar(
                    y=stock_stats["short_code"], x=stock_stats["거래수"],
                    orientation="h", marker_color="#FF9500", name="거래수",
                ),
                row=1, col=1,
            )
            stock_pnl_colors = ["#FF3B30" if v >= 0 else "#007AFF" for v in stock_stats["총손익"]]
            fig_stock.add_trace(
                go.Bar(
                    y=stock_stats["short_code"], x=stock_stats["총손익"],
                    orientation="h", marker_color=stock_pnl_colors, name="총손익",
                ),
                row=1, col=2,
            )
            fig_stock.update_layout(height=max(TRADES_CHART_HEIGHT, len(stock_stats) * 25), showlegend=False,
                                    margin=CHART_MARGIN_TITLED)
            st.plotly_chart(fig_stock, use_container_width=True)

    st.markdown("---")

    # ── 거래 내역 상세 테이블 ──
    st.subheader("거래 내역 상세")
    st.dataframe(
        trades_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "trade_id": st.column_config.NumberColumn("ID", width="small"),
            "trade_date": st.column_config.DateColumn("일자", format="YYYY-MM-DD"),
            "short_code": st.column_config.TextColumn("종목코드", width="small"),
            "side": st.column_config.TextColumn("매매구분", width="small"),
            "quantity": st.column_config.NumberColumn("수량", format="%d"),
            "price": st.column_config.NumberColumn("가격", format="%,.0f"),
            "commission": st.column_config.NumberColumn("수수료", format="%,.0f"),
            "tax": st.column_config.NumberColumn("세금", format="%,.0f"),
            "slippage": st.column_config.NumberColumn("슬리피지", format="%,.0f"),
            "realized_pnl": st.column_config.NumberColumn("실현손익", format="%,.0f"),
        },
    )

    # ── 종목별 성과 분석 테이블 ──
    if total_sell_trades > 0:
        st.subheader("종목별 성과 분석")
        stock_perf = (
            sell_trades.groupby("short_code")
            .agg(
                거래수=("realized_pnl", "count"),
                총손익=("realized_pnl", "sum"),
                평균손익=("realized_pnl", "mean"),
                최대수익=("realized_pnl", "max"),
                최대손실=("realized_pnl", "min"),
                승률=("realized_pnl", lambda x: (x > 0).sum() / len(x) * 100),
            )
            .sort_values("총손익", ascending=False)
            .reset_index()
        )
        st.dataframe(
            stock_perf,
            use_container_width=True,
            hide_index=True,
            column_config={
                "short_code": st.column_config.TextColumn("종목코드"),
                "거래수": st.column_config.NumberColumn("거래수", format="%d"),
                "총손익": st.column_config.NumberColumn("총손익", format="%,.0f"),
                "평균손익": st.column_config.NumberColumn("평균손익", format="%,.0f"),
                "최대수익": st.column_config.NumberColumn("최대수익", format="%,.0f"),
                "최대손실": st.column_config.NumberColumn("최대손실", format="%,.0f"),
                "승률": st.column_config.NumberColumn("승률", format="%.1f%%"),
            },
        )


# ═══════════════════════════════════════════════════════
# Page 5: ML 백테스트
# ═══════════════════════════════════════════════════════
def page_backtest():
    st.title("ML 백테스트")

    from ml_trading.config.settings import ModelConfig, BacktestConfig, TradingConfig
    from ml_trading.data.data_loader import DataLoader
    from ml_trading.data.feature_engineer import FeatureEngineer
    from ml_trading.data.target_generator import TargetGenerator
    from ml_trading.models.lgbm_model import LGBMModel
    from ml_trading.backtest.backtest_engine import BacktestEngine
    from ml_trading.analysis.performance_metrics import PerformanceMetrics
    from ml_trading.analysis.visualizer import Visualizer

    svc = get_data_service()

    # 설정 영역
    with st.expander("백테스트 설정", expanded=True):
        s1, s2 = st.columns(2)

        with s1:
            available_stocks = svc.get_available_stocks(min_records=200)
            if not available_stocks:
                st.error("종목을 불러올 수 없습니다.")
                return
            default_stocks = [s for s in ["005930", "000660", "035420", "005380", "051910"] if s in available_stocks][:5]
            selected_stocks = st.multiselect("종목 코드", options=available_stocks, default=default_stocks, max_selections=20)

            min_date, max_date = svc.get_date_range()
            dc1, dc2 = st.columns(2)
            with dc1:
                if min_date and max_date:
                    bt_start = st.date_input("시작일", value=datetime.strptime(min_date, "%Y-%m-%d").date(), key="bt_start")
                else:
                    bt_start = st.date_input("시작일", value=datetime.now() - timedelta(days=365), key="bt_start")
            with dc2:
                if min_date and max_date:
                    bt_end = st.date_input("종료일", value=datetime.strptime(max_date, "%Y-%m-%d").date(), key="bt_end")
                else:
                    bt_end = st.date_input("종료일", value=datetime.now(), key="bt_end")

        with s2:
            prediction_days = st.slider("예측 기간 (일)", 1, 20, 5, key="bt_pred")
            up_threshold = st.slider("상승 기준 (%)", 1.0, 10.0, 2.0, 0.5, key="bt_thresh") / 100
            train_ratio = st.slider("학습 데이터 비율", 0.5, 0.9, 0.7, 0.05, key="bt_train")
            initial_capital = st.number_input(
                "초기 자본금", min_value=10_000_000, max_value=1_000_000_000,
                value=100_000_000, step=10_000_000, format="%d", key="bt_capital",
            )

    run_bt = st.button("백테스트 실행", use_container_width=True, type="primary", key="bt_run")

    if run_bt and selected_stocks:
        progress = st.progress(0)
        status = st.empty()

        status.text("데이터 로딩 중...")
        progress.progress(10)
        loader = DataLoader()
        df = loader.load_merged_data(short_codes=selected_stocks, start_date=str(bt_start), end_date=str(bt_end))

        if df.empty:
            st.error("데이터가 없습니다.")
            return

        status.text("피처 생성 중...")
        progress.progress(30)
        engineer = FeatureEngineer()
        df = engineer.create_all_features(df)

        status.text("타겟 생성 중...")
        progress.progress(40)
        config = ModelConfig(prediction_days=prediction_days, up_threshold=up_threshold, down_threshold=-up_threshold)
        generator = TargetGenerator(config)
        df = generator.generate_target(df)

        feature_cols = engineer.get_feature_columns(df)
        df = df.dropna(subset=feature_cols + ["target"])
        df = df.sort_values(["trade_date", "short_code"]).reset_index(drop=True)

        if df.empty:
            st.error("전처리 후 데이터가 없습니다.")
            return

        status.text("모델 학습 중...")
        progress.progress(50)
        split_idx = int(len(df) * train_ratio)
        train_df = df.iloc[:split_idx]
        test_df = df.iloc[split_idx:]

        X_train = train_df[feature_cols]
        y_train = train_df["target"].astype(int)
        val_split = int(len(train_df) * 0.8)
        X_val = train_df.iloc[val_split:][feature_cols]
        y_val = train_df.iloc[val_split:]["target"].astype(int)

        model = LGBMModel(config)
        train_result = model.train(X_train, y_train, X_val, y_val)
        progress.progress(70)

        status.text("백테스트 실행 중...")
        backtest_config = BacktestConfig(initial_capital=initial_capital)
        bt_engine = BacktestEngine(model, backtest_config)
        results = bt_engine.run(test_df, feature_cols)
        progress.progress(90)

        status.text("성과 분석 중...")
        pm = PerformanceMetrics()
        metrics = pm.calculate_all(results)
        importance = model.get_feature_importance()
        progress.progress(100)
        status.text("완료!")

        st.session_state["bt_results"] = {
            "train_result": train_result,
            "backtest_results": results,
            "metrics": metrics,
            "feature_importance": importance,
        }

    # 결과 표시
    if "bt_results" not in st.session_state:
        st.info("위 설정을 완료하고 '백테스트 실행' 버튼을 클릭하세요.")
        return

    res = st.session_state["bt_results"]
    metrics = res["metrics"]
    bt_results = res["backtest_results"]
    equity_df = bt_results.get("equity_df", pd.DataFrame())
    trades_df = bt_results.get("trades_df", pd.DataFrame())
    importance_df = res.get("feature_importance", pd.DataFrame())
    train_result = res.get("train_result", {})

    # 주요 지표 카드
    st.subheader("주요 성과 지표")
    mc1, mc2, mc3, mc4, mc5 = st.columns(5)
    total_ret = metrics.get("total_return", 0)
    mc1.metric("총 수익률", f"{total_ret:.2f}%", delta=f"{total_ret:.2f}%")
    mc2.metric("샤프 비율", f"{metrics.get('sharpe_ratio', 0):.2f}")
    mc3.metric("최대 낙폭", f"{metrics.get('max_drawdown', 0):.2f}%")
    mc4.metric("승률", f"{metrics.get('win_rate', 0):.1f}%")
    mc5.metric("총 거래", f"{metrics.get('total_trades', 0)}")

    # 추가 지표
    mc6, mc7, mc8, mc9, mc10 = st.columns(5)
    mc6.metric("CAGR", f"{metrics.get('cagr', 0):.2f}%")
    mc7.metric("소르티노", f"{metrics.get('sortino_ratio', 0):.2f}")
    mc8.metric("칼마", f"{metrics.get('calmar_ratio', 0):.2f}")
    mc9.metric("손익비", f"{metrics.get('profit_factor', 0):.2f}")
    mc10.metric("변동성", f"{metrics.get('volatility', 0):.2f}%")

    benchmark_ret = bt_results.get("benchmark_return")
    if benchmark_ret is not None:
        st.caption(f"벤치마크 수익률: {benchmark_ret:.2f}% | 초과 수익률: {total_ret - benchmark_ret:.2f}%")

    st.markdown("---")

    # 5개 탭
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "자산 추이", "월별 수익률 히트맵", "거래 분석", "피처 중요도", "상세 지표",
    ])

    viz = Visualizer()

    with tab1:
        if not equity_df.empty and PLOTLY_AVAILABLE:
            fig = viz.plot_equity_curve(equity_df)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

    with tab2:
        if not equity_df.empty and PLOTLY_AVAILABLE:
            fig = viz.plot_monthly_returns(equity_df)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

    with tab3:
        if not trades_df.empty and PLOTLY_AVAILABLE:
            fig = viz.plot_trade_analysis(trades_df)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

            # 거래 내역 테이블
            st.subheader("거래 내역")
            display_cols = [c for c in ["trade_date", "short_code", "side", "quantity", "price", "realized_pnl"]
                           if c in trades_df.columns]
            st.dataframe(
                trades_df[display_cols].tail(50),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "trade_date": st.column_config.DateColumn("일자", format="YYYY-MM-DD"),
                    "price": st.column_config.NumberColumn("가격", format="%,.0f"),
                    "realized_pnl": st.column_config.NumberColumn("실현손익", format="%,.0f"),
                },
            )

    with tab4:
        if importance_df is not None and not importance_df.empty and PLOTLY_AVAILABLE:
            fig = viz.plot_feature_importance(importance_df, top_n=20)
            if fig:
                st.plotly_chart(fig, use_container_width=True)

            # 피처 중요도 테이블
            st.subheader("피처 중요도 상세")
            st.dataframe(
                importance_df.head(30),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "feature": st.column_config.TextColumn("피처"),
                    "importance": st.column_config.NumberColumn("중요도", format="%.4f"),
                },
            )

    with tab5:
        st.subheader("상세 성과 지표")
        d1, d2 = st.columns(2)
        with d1:
            st.markdown("**수익률 지표**")
            st.write(f"- 총 수익률: {metrics.get('total_return', 0):.2f}%")
            st.write(f"- CAGR: {metrics.get('cagr', 0):.2f}%")

            st.markdown("**리스크 지표**")
            st.write(f"- 변동성 (연): {metrics.get('volatility', 0):.2f}%")
            st.write(f"- 샤프 비율: {metrics.get('sharpe_ratio', 0):.2f}")
            st.write(f"- 소르티노 비율: {metrics.get('sortino_ratio', 0):.2f}")
            st.write(f"- 칼마 비율: {metrics.get('calmar_ratio', 0):.2f}")

        with d2:
            st.markdown("**낙폭 지표**")
            st.write(f"- 최대 낙폭: {metrics.get('max_drawdown', 0):.2f}%")
            st.write(f"- 최대 낙폭 기간: {metrics.get('max_drawdown_duration', 0)}일")

            st.markdown("**거래 지표**")
            st.write(f"- 총 거래 수: {metrics.get('total_trades', 0)}")
            st.write(f"- 승리 거래: {metrics.get('winning_trades', 0)}")
            st.write(f"- 패배 거래: {metrics.get('losing_trades', 0)}")
            st.write(f"- 승률: {metrics.get('win_rate', 0):.2f}%")
            st.write(f"- 손익비: {metrics.get('profit_factor', 0):.2f}")
            st.write(f"- 평균 수익: {metrics.get('avg_profit', 0):,.0f}원")
            st.write(f"- 평균 손실: {metrics.get('avg_loss', 0):,.0f}원")

        st.markdown("---")
        st.subheader("모델 학습 결과")
        tr1, tr2, tr3 = st.columns(3)
        tr1.metric("Best Iteration", str(train_result.get("best_iteration", "N/A")))
        tr2.metric("Validation Accuracy", f"{train_result.get('val_accuracy', 0):.4f}")
        tr3.metric("Validation F1 (Macro)", f"{train_result.get('val_f1_macro', 0):.4f}")


# ═══════════════════════════════════════════════════════
# 메인 라우터
# ═══════════════════════════════════════════════════════
def main():
    with st.sidebar:
        st.header("Trading Dashboard")
        st.markdown("---")
        page = st.radio(
            "페이지 선택",
            [
                "홈/대시보드",
                "개별 종목 분석",
                "기술적 스크리닝",
                "거래 내역",
                "ML 백테스트",
            ],
            index=0,
        )
        st.markdown("---")
        st.caption("v2.1 - 종합 트레이딩 대시보드")

    page_map = {
        "홈/대시보드": page_home,
        "개별 종목 분석": page_stock_analysis,
        "기술적 스크리닝": page_screening,
        "거래 내역": page_trades,
        "ML 백테스트": page_backtest,
    }

    page_map[page]()


if __name__ == "__main__":
    main()
