"""
기술적 지표 계산 모듈
- SMA, EMA, RSI, MACD, 볼린저밴드, 스토캐스틱, ADX, CCI
- 일목균형표 (Ichimoku Cloud)
- 복합 패턴 탐지 (60일선 아래 구름대 위 등)
"""
import numpy as np
import pandas as pd
from typing import Optional
from datetime import datetime


class TechnicalIndicators:
    """기술적 지표 계산 클래스"""

    def __init__(self, df: pd.DataFrame):
        """
        Args:
            df: 일봉 데이터프레임 (필수 컬럼: date, open, high, low, close, volume)
        """
        self.df = df.copy()
        self.df = self.df.sort_values('date').reset_index(drop=True)

    # ── 이동평균선 ──

    def sma(self, period: int) -> pd.Series:
        """단순이동평균 (Simple Moving Average)"""
        return self.df['close'].rolling(window=period, min_periods=period).mean()

    def ema(self, period: int) -> pd.Series:
        """지수이동평균 (Exponential Moving Average)"""
        return self.df['close'].ewm(span=period, adjust=False, min_periods=period).mean()

    # ── RSI ──

    def rsi(self, period: int = 14) -> pd.Series:
        """
        RSI (Relative Strength Index)
        Returns: 0~100 사이의 값
        """
        delta = self.df['close'].diff()
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)

        avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

        # avg_loss == 0이면 RSI = 100 (완전 상승), NaN 방지
        rs = avg_gain / avg_loss.replace(0, float('nan'))
        rsi = 100 - (100 / (1 + rs))
        rsi = rsi.fillna(100)
        return rsi

    def rsi_signal(self, rsi_value: float) -> str:
        """RSI 신호 판단"""
        if pd.isna(rsi_value):
            return None
        if rsi_value >= 70:
            return 'OVERBOUGHT'
        elif rsi_value <= 30:
            return 'OVERSOLD'
        return 'NEUTRAL'

    # ── 볼린저 밴드 ──

    def bollinger_bands(self, period: int = 20, std_dev: float = 2.0) -> dict:
        """
        볼린저 밴드
        Returns: dict with upper, middle, lower, width, position
        """
        middle = self.df['close'].rolling(window=period, min_periods=period).mean()
        std = self.df['close'].rolling(window=period, min_periods=period).std()

        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        width = upper - lower

        # 볼린저 밴드 내 위치 (%) - 하단=0%, 상단=100%
        position = ((self.df['close'] - lower) / (upper - lower)) * 100

        return {
            'upper': upper,
            'middle': middle,
            'lower': lower,
            'width': width,
            'position': position
        }

    # ── MACD ──

    def macd(self, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
        """
        MACD (Moving Average Convergence Divergence)
        Returns: dict with line, signal, histogram, cross
        """
        ema_fast = self.df['close'].ewm(span=fast, adjust=False, min_periods=fast).mean()
        ema_slow = self.df['close'].ewm(span=slow, adjust=False, min_periods=slow).mean()

        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
        histogram = macd_line - signal_line

        # 교차 신호 계산
        cross = self._detect_macd_cross(macd_line, signal_line)

        return {
            'line': macd_line,
            'signal': signal_line,
            'histogram': histogram,
            'cross': cross
        }

    def _detect_macd_cross(self, macd_line: pd.Series, signal_line: pd.Series) -> pd.Series:
        """MACD 교차 감지"""
        cross = pd.Series(['NONE'] * len(self.df), index=self.df.index)

        prev_diff = (macd_line - signal_line).shift(1)
        curr_diff = macd_line - signal_line

        # 골든크로스: 음→양
        golden = (prev_diff < 0) & (curr_diff >= 0)
        # 데드크로스: 양→음
        death = (prev_diff > 0) & (curr_diff <= 0)

        cross[golden] = 'GOLDEN'
        cross[death] = 'DEATH'

        return cross

    # ── 스토캐스틱 ──

    def stochastic(self, k_period: int = 14, d_period: int = 3) -> dict:
        """
        스토캐스틱 오실레이터
        Returns: dict with k, d, signal
        """
        lowest_low = self.df['low'].rolling(window=k_period, min_periods=k_period).min()
        highest_high = self.df['high'].rolling(window=k_period, min_periods=k_period).max()

        hl_range = (highest_high - lowest_low).replace(0, float('nan'))
        stoch_k = ((self.df['close'] - lowest_low) / hl_range) * 100
        stoch_d = stoch_k.rolling(window=d_period, min_periods=d_period).mean()

        # 신호
        signal = stoch_k.apply(self._stochastic_signal)

        return {
            'k': stoch_k,
            'd': stoch_d,
            'signal': signal
        }

    def _stochastic_signal(self, k_value: float) -> str:
        """스토캐스틱 신호"""
        if pd.isna(k_value):
            return None
        if k_value >= 80:
            return 'OVERBOUGHT'
        elif k_value <= 20:
            return 'OVERSOLD'
        return 'NEUTRAL'

    # ── 거래량 지표 ──

    def volume_ma(self, period: int) -> pd.Series:
        """거래량 이동평균"""
        return self.df['volume'].rolling(window=period, min_periods=period).mean()

    def volume_ratio(self, period: int = 20) -> pd.Series:
        """당일 거래량 / 평균 거래량 — **퍼센트**로 저장한다 (100 = 평균과 같음)

        ⚠ 이름은 '비율'인데 값은 퍼센트다. 이미 적재된 346만 행이 이 단위이므로
        계산식을 배수로 바꾸면 과거와 신규가 섞여 더 나빠진다. **읽는 쪽에서 100 으로
        나눈다** — `condition_catalog.VOLUME_RATIO_SCALE` 참고.

        이 단위 불일치 때문에 거래량 필터가 **사실상 항상 참**이었다: 읽는 쪽이
        퍼센트(평균 104)를 배수 기준 1.5 와 비교해, 2023년 이후 455,155건 중
        452,255건(99.4%)이 통과했다. 거르라고 만든 조건이 아무것도 안 걸렀다.
        """
        vol_ma = self.volume_ma(period)
        return (self.df['volume'] / vol_ma) * 100

    # ── ADX ──

    def adx(self, period: int = 14) -> pd.Series:
        """
        ADX (Average Directional Index) - 추세 강도 지표
        Returns: 0~100 사이의 값 (25 이상이면 강한 추세)
        """
        high = self.df['high']
        low = self.df['low']
        close = self.df['close']

        # True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # +DM, -DM
        up_move = high - high.shift(1)
        down_move = low.shift(1) - low

        plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
        minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

        plus_dm = pd.Series(plus_dm, index=self.df.index)
        minus_dm = pd.Series(minus_dm, index=self.df.index)

        # Smoothed TR, +DM, -DM (Wilder's smoothing)
        atr = tr.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        plus_di = 100 * (plus_dm.ewm(alpha=1/period, min_periods=period, adjust=False).mean() / atr)
        minus_di = 100 * (minus_dm.ewm(alpha=1/period, min_periods=period, adjust=False).mean() / atr)

        # DX와 ADX (plus_di + minus_di == 0이면 NaN 처리)
        denom = plus_di + minus_di
        dx = 100 * abs(plus_di - minus_di) / denom.replace(0, float('nan'))
        adx = dx.ewm(alpha=1/period, min_periods=period, adjust=False).mean()

        return adx

    # ── CCI ──

    def cci(self, period: int = 20) -> pd.Series:
        """
        CCI (Commodity Channel Index)
        Returns: -100 이하 과매도, +100 이상 과매수
        """
        typical_price = (self.df['high'] + self.df['low'] + self.df['close']) / 3
        sma_tp = typical_price.rolling(window=period, min_periods=period).mean()

        # Mean Absolute Deviation
        mad = typical_price.rolling(window=period, min_periods=period).apply(
            lambda x: np.mean(np.abs(x - np.mean(x))), raw=True
        )

        cci = (typical_price - sma_tp) / (0.015 * mad)
        return cci

    # ── 일목균형표 (Ichimoku Cloud) ──

    def ichimoku(self, tenkan: int = 9, kijun: int = 26, senkou_b: int = 52) -> dict:
        """
        일목균형표 (Ichimoku Kinko Hyo)

        Args:
            tenkan: 전환선 기간 (기본 9일)
            kijun: 기준선 기간 (기본 26일)
            senkou_b: 선행스팬B 기간 (기본 52일)

        Returns: dict with tenkan_sen, kijun_sen, senkou_span_a, senkou_span_b,
                 chikou_span, cloud_top, cloud_bottom
        """
        high = self.df['high']
        low = self.df['low']
        close = self.df['close']

        # 전환선 (Tenkan-sen): (9일 고가 + 9일 저가) / 2
        tenkan_high = high.rolling(window=tenkan, min_periods=tenkan).max()
        tenkan_low = low.rolling(window=tenkan, min_periods=tenkan).min()
        tenkan_sen = (tenkan_high + tenkan_low) / 2

        # 기준선 (Kijun-sen): (26일 고가 + 26일 저가) / 2
        kijun_high = high.rolling(window=kijun, min_periods=kijun).max()
        kijun_low = low.rolling(window=kijun, min_periods=kijun).min()
        kijun_sen = (kijun_high + kijun_low) / 2

        # 선행스팬A (Senkou Span A): (전환선 + 기준선) / 2, 26일 앞으로 이동
        senkou_span_a = ((tenkan_sen + kijun_sen) / 2).shift(kijun)

        # 선행스팬B (Senkou Span B): (52일 고가 + 52일 저가) / 2, 26일 앞으로 이동
        senkou_b_high = high.rolling(window=senkou_b, min_periods=senkou_b).max()
        senkou_b_low = low.rolling(window=senkou_b, min_periods=senkou_b).min()
        senkou_span_b = ((senkou_b_high + senkou_b_low) / 2).shift(kijun)

        # 후행스팬 (Chikou Span): 종가를 26일 뒤로 이동
        chikou_span = close.shift(-kijun)

        # 구름대 상단/하단
        cloud_top = pd.concat([senkou_span_a, senkou_span_b], axis=1).max(axis=1)
        cloud_bottom = pd.concat([senkou_span_a, senkou_span_b], axis=1).min(axis=1)

        return {
            'tenkan_sen': tenkan_sen,
            'kijun_sen': kijun_sen,
            'senkou_span_a': senkou_span_a,
            'senkou_span_b': senkou_span_b,
            'chikou_span': chikou_span,
            'cloud_top': cloud_top,
            'cloud_bottom': cloud_bottom
        }

    def ichimoku_signals(self) -> dict:
        """
        일목균형표 기반 신호 계산
        Returns: dict with tk_cross, price_vs_cloud, cloud_color, cloud_thickness
        """
        ichimoku = self.ichimoku()
        close = self.df['close']

        # 전환선/기준선 교차 (TK Cross)
        tk_cross = pd.Series(['NONE'] * len(self.df), index=self.df.index)
        prev_diff = (ichimoku['tenkan_sen'] - ichimoku['kijun_sen']).shift(1)
        curr_diff = ichimoku['tenkan_sen'] - ichimoku['kijun_sen']

        # 골든크로스: 전환선이 기준선 위로 돌파
        golden = (prev_diff < 0) & (curr_diff >= 0)
        # 데드크로스: 전환선이 기준선 아래로 돌파
        death = (prev_diff > 0) & (curr_diff <= 0)
        tk_cross[golden] = 'GOLDEN'
        tk_cross[death] = 'DEATH'

        # 가격 vs 구름대 위치
        price_vs_cloud = pd.Series(['IN_CLOUD'] * len(self.df), index=self.df.index)
        above_cloud = close > ichimoku['cloud_top']
        below_cloud = close < ichimoku['cloud_bottom']
        price_vs_cloud[above_cloud] = 'ABOVE'
        price_vs_cloud[below_cloud] = 'BELOW'

        # 구름대 색상 (향후 추세)
        cloud_color = pd.Series(['RED'] * len(self.df), index=self.df.index)
        green_cloud = ichimoku['senkou_span_a'] > ichimoku['senkou_span_b']
        cloud_color[green_cloud] = 'GREEN'

        # 구름대 두께 (%)
        cloud_thickness = (
            (ichimoku['cloud_top'] - ichimoku['cloud_bottom']) /
            ichimoku['cloud_bottom'] * 100
        )

        return {
            'tk_cross': tk_cross,
            'price_vs_cloud': price_vs_cloud,
            'cloud_color': cloud_color,
            'cloud_thickness': cloud_thickness
        }

    # ── 복합 패턴 탐지 ──

    def detect_complex_patterns(self) -> dict:
        """
        이동평균선 + 일목균형표 복합 패턴 탐지

        Returns: dict with pattern flags and signals
        """
        close = self.df['close']
        sma_20 = self.sma(20)
        sma_60 = self.sma(60)
        sma_120 = self.sma(120)
        ichimoku = self.ichimoku()

        patterns = {}

        # 1. 60일선 아래 + 구름대 위 (단기 조정 후 반등 가능)
        # 중기 하락 추세이나 일목균형표 지지 받는 상태
        patterns['below_sma60_above_cloud'] = (
            (close < sma_60) &
            (close > ichimoku['cloud_top'])
        )

        # 2. 20일선 아래 + 구름대 위 (더 단기적 조정)
        patterns['below_sma20_above_cloud'] = (
            (close < sma_20) &
            (close > ichimoku['cloud_top'])
        )

        # 3. 구름대 내부 진입 (변곡점 가능)
        patterns['entering_cloud'] = (
            (close <= ichimoku['cloud_top']) &
            (close >= ichimoku['cloud_bottom'])
        )

        # 4. 구름대 상향 돌파 (강한 매수 신호)
        prev_close = close.shift(1)
        patterns['cloud_breakout_up'] = (
            (prev_close <= ichimoku['cloud_top'].shift(1)) &
            (close > ichimoku['cloud_top'])
        )

        # 5. 구름대 하향 돌파 (강한 매도 신호)
        patterns['cloud_breakout_down'] = (
            (prev_close >= ichimoku['cloud_bottom'].shift(1)) &
            (close < ichimoku['cloud_bottom'])
        )

        # 6. 삼역호전 (Three Line Strike) - 강한 매수
        # 가격이 구름대 위 + 전환선 > 기준선 + 후행스팬이 과거 가격 위
        chikou_vs_price = ichimoku['chikou_span'].shift(26) > close.shift(26)
        patterns['sangyaku_bullish'] = (
            (close > ichimoku['cloud_top']) &
            (ichimoku['tenkan_sen'] > ichimoku['kijun_sen']) &
            chikou_vs_price
        ).fillna(False)

        # 7. 삼역역전 - 강한 매도
        chikou_below_price = ichimoku['chikou_span'].shift(26) < close.shift(26)
        patterns['sangyaku_bearish'] = (
            (close < ichimoku['cloud_bottom']) &
            (ichimoku['tenkan_sen'] < ichimoku['kijun_sen']) &
            chikou_below_price
        ).fillna(False)

        # 8. 이동평균선 정배열 + 구름대 위 (강한 상승 추세)
        patterns['ma_aligned_above_cloud'] = (
            (close > sma_20) &
            (sma_20 > sma_60) &
            (sma_60 > sma_120) &
            (close > ichimoku['cloud_top'])
        )

        # 9. 이동평균선 역배열 + 구름대 아래 (강한 하락 추세)
        patterns['ma_aligned_below_cloud'] = (
            (close < sma_20) &
            (sma_20 < sma_60) &
            (sma_60 < sma_120) &
            (close < ichimoku['cloud_bottom'])
        )

        # 10. 60일선 돌파 + 구름대 상단 근처 (상승 전환 초기)
        prev_above_sma60 = close.shift(1) > sma_60.shift(1)
        near_cloud_top = abs(close - ichimoku['cloud_top']) / close < 0.03  # 3% 이내
        patterns['sma60_breakout_near_cloud'] = (
            ~prev_above_sma60 &
            (close > sma_60) &
            near_cloud_top
        ).fillna(False)

        # 11. 구름대 지지 반등 (구름대 상단에서 지지)
        touched_cloud = (self.df['low'] <= ichimoku['cloud_top'] * 1.01)
        bounced = (close > ichimoku['cloud_top'])
        patterns['cloud_support_bounce'] = (
            touched_cloud & bounced
        )

        # 12. 구름대 저항 이탈 (구름대 하단에서 저항)
        touched_cloud_bottom = (self.df['high'] >= ichimoku['cloud_bottom'] * 0.99)
        rejected = (close < ichimoku['cloud_bottom'])
        patterns['cloud_resistance_reject'] = (
            touched_cloud_bottom & rejected
        )

        return patterns

    def get_pattern_signal(self) -> pd.DataFrame:
        """
        복합 패턴 기반 종합 신호 생성

        Returns: DataFrame with pattern_name, signal, strength
        """
        patterns = self.detect_complex_patterns()
        ichimoku_sig = self.ichimoku_signals()

        result = pd.DataFrame(index=self.df.index)

        # 패턴 플래그
        for name, series in patterns.items():
            result[f'pattern_{name}'] = series.astype(int)

        # 종합 신호 점수 계산
        score = pd.Series(0, index=self.df.index, dtype=float)

        # 강한 매수 신호
        score += patterns['cloud_breakout_up'].astype(int) * 3
        score += patterns['sangyaku_bullish'].astype(int) * 3
        score += patterns['ma_aligned_above_cloud'].astype(int) * 2
        score += patterns['cloud_support_bounce'].astype(int) * 2
        score += patterns['sma60_breakout_near_cloud'].astype(int) * 2

        # 중간 매수 신호
        score += patterns['below_sma60_above_cloud'].astype(int) * 1
        score += patterns['below_sma20_above_cloud'].astype(int) * 1

        # 강한 매도 신호
        score -= patterns['cloud_breakout_down'].astype(int) * 3
        score -= patterns['sangyaku_bearish'].astype(int) * 3
        score -= patterns['ma_aligned_below_cloud'].astype(int) * 2
        score -= patterns['cloud_resistance_reject'].astype(int) * 2

        # TK Cross 반영
        score += (ichimoku_sig['tk_cross'] == 'GOLDEN').astype(int) * 1
        score -= (ichimoku_sig['tk_cross'] == 'DEATH').astype(int) * 1

        result['pattern_score'] = score

        # 신호 변환
        result['complex_signal'] = 'NEUTRAL'
        result.loc[score >= 4, 'complex_signal'] = 'STRONG_BUY'
        result.loc[(score >= 2) & (score < 4), 'complex_signal'] = 'BUY'
        result.loc[(score <= -2) & (score > -4), 'complex_signal'] = 'SELL'
        result.loc[score <= -4, 'complex_signal'] = 'STRONG_SELL'

        return result

    # ── 224일선 돌파 탐지 ──

    def ma224_signals(self) -> dict:
        """
        224일 단순이동평균 관련 신호 계산

        Returns:
            sma_224: 224일 SMA 시리즈
            ma224_breakout: 신선한 돌파 플래그 (당일 위, 최근 1~5일 중 하루라도 아래)
            ma224_breakout_pct: 돌파 폭 (%) = (close - sma224) / sma224 * 100
            ma224_slope: 5일 기울기 변화율 (%) = (sma224 - sma224_5d_ago) / sma224_5d_ago * 100
        """
        close = self.df['close']
        sma_224 = close.rolling(window=224, min_periods=224).mean()

        # 신선한 돌파: 오늘 종가 > 224MA, 그리고 최근 1~5일 중 하루라도 종가 < 224MA
        above_today = close > sma_224
        was_below_recent = pd.Series(False, index=self.df.index)
        for lag in range(1, 6):
            was_below_recent = was_below_recent | (close.shift(lag) < sma_224.shift(lag))

        ma224_breakout = (above_today & was_below_recent).fillna(False)

        # 돌파 폭 (%): 224MA 위에 있을 때만 의미 있음
        ma224_breakout_pct = ((close - sma_224) / sma_224 * 100).where(above_today)

        # 5일 기울기 변화율
        sma_224_5d_ago = sma_224.shift(5)
        ma224_slope = ((sma_224 - sma_224_5d_ago) / sma_224_5d_ago * 100)

        return {
            'sma_224': sma_224,
            'ma224_breakout': ma224_breakout,
            'ma224_breakout_pct': ma224_breakout_pct,
            'ma224_slope': ma224_slope,
        }

    # ── 종합 계산 ──

    def calculate_all(self) -> pd.DataFrame:
        """모든 기술적 지표 계산"""
        result = self.df[['date']].copy()

        # SMA
        result['sma_5'] = self.sma(5)
        result['sma_10'] = self.sma(10)
        result['sma_20'] = self.sma(20)
        result['sma_60'] = self.sma(60)
        result['sma_120'] = self.sma(120)

        # 224일선 신호
        ma224 = self.ma224_signals()
        result['sma_224'] = ma224['sma_224']
        result['ma224_breakout'] = ma224['ma224_breakout']
        result['ma224_breakout_pct'] = ma224['ma224_breakout_pct']
        result['ma224_slope'] = ma224['ma224_slope']

        # EMA
        result['ema_12'] = self.ema(12)
        result['ema_26'] = self.ema(26)

        # RSI
        result['rsi_14'] = self.rsi(14)
        result['rsi_signal'] = result['rsi_14'].apply(self.rsi_signal)

        # 볼린저 밴드
        bb = self.bollinger_bands(20, 2.0)
        result['bb_upper_20'] = bb['upper']
        result['bb_middle_20'] = bb['middle']
        result['bb_lower_20'] = bb['lower']
        result['bb_width'] = bb['width']
        result['bb_position'] = bb['position']

        # MACD
        macd_data = self.macd(12, 26, 9)
        result['macd_line'] = macd_data['line']
        result['macd_signal'] = macd_data['signal']
        result['macd_histogram'] = macd_data['histogram']
        result['macd_cross'] = macd_data['cross']

        # 스토캐스틱
        stoch = self.stochastic(14, 3)
        result['stoch_k'] = stoch['k']
        result['stoch_d'] = stoch['d']
        result['stoch_signal'] = stoch['signal']

        # 거래량
        result['volume_ma_5'] = self.volume_ma(5)
        result['volume_ma_20'] = self.volume_ma(20)
        result['volume_ratio'] = self.volume_ratio(20)

        # ADX, CCI
        result['adx_14'] = self.adx(14)
        result['cci_20'] = self.cci(20)

        # 일목균형표
        ichimoku = self.ichimoku()
        result['ichimoku_tenkan'] = ichimoku['tenkan_sen']
        result['ichimoku_kijun'] = ichimoku['kijun_sen']
        result['ichimoku_senkou_a'] = ichimoku['senkou_span_a']
        result['ichimoku_senkou_b'] = ichimoku['senkou_span_b']
        result['ichimoku_chikou'] = ichimoku['chikou_span']
        result['cloud_top'] = ichimoku['cloud_top']
        result['cloud_bottom'] = ichimoku['cloud_bottom']

        # 일목균형표 신호
        ichimoku_sig = self.ichimoku_signals()
        result['ichimoku_tk_cross'] = ichimoku_sig['tk_cross']
        result['price_vs_cloud'] = ichimoku_sig['price_vs_cloud']
        result['cloud_color'] = ichimoku_sig['cloud_color']
        result['cloud_thickness'] = ichimoku_sig['cloud_thickness']

        # 복합 패턴
        patterns = self.detect_complex_patterns()
        result['below_sma60_above_cloud'] = patterns['below_sma60_above_cloud']
        result['below_sma20_above_cloud'] = patterns['below_sma20_above_cloud']
        result['entering_cloud'] = patterns['entering_cloud']
        result['cloud_breakout_up'] = patterns['cloud_breakout_up']
        result['cloud_breakout_down'] = patterns['cloud_breakout_down']
        result['sangyaku_bullish'] = patterns['sangyaku_bullish']
        result['sangyaku_bearish'] = patterns['sangyaku_bearish']
        result['ma_aligned_above_cloud'] = patterns['ma_aligned_above_cloud']
        result['ma_aligned_below_cloud'] = patterns['ma_aligned_below_cloud']
        result['sma60_breakout_near_cloud'] = patterns['sma60_breakout_near_cloud']
        result['cloud_support_bounce'] = patterns['cloud_support_bounce']
        result['cloud_resistance_reject'] = patterns['cloud_resistance_reject']

        # 종합 신호
        pattern_signal = self.get_pattern_signal()
        result['complex_pattern_score'] = pattern_signal['pattern_score']
        result['complex_signal'] = pattern_signal['complex_signal']

        return result

    def to_db_records(self, short_code: str, target_date: Optional[datetime] = None) -> list:
        """
        DB 저장용 레코드 리스트 생성
        Args:
            short_code: 종목코드
            target_date: 특정 날짜만 추출 (None이면 전체)
        """
        indicators = self.calculate_all()

        if target_date is not None:
            indicators = indicators[indicators['date'] == target_date]

        records = []
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        for _, row in indicators.iterrows():
            record = {
                'short_code': short_code,
                'stck_bsop_date': row['date'],
                'sma_5': self._to_decimal(row['sma_5']),
                'sma_10': self._to_decimal(row['sma_10']),
                'sma_20': self._to_decimal(row['sma_20']),
                'sma_60': self._to_decimal(row['sma_60']),
                'sma_120': self._to_decimal(row['sma_120']),
                'sma_224': self._to_decimal(row['sma_224']),
                'ma224_breakout': int(row['ma224_breakout']) if pd.notna(row['ma224_breakout']) else 0,
                'ma224_breakout_pct': self._to_decimal(row['ma224_breakout_pct'], 3),
                'ma224_slope': self._to_decimal(row['ma224_slope'], 4),
                'ema_12': self._to_decimal(row['ema_12']),
                'ema_26': self._to_decimal(row['ema_26']),
                'rsi_14': self._to_decimal(row['rsi_14']),
                'rsi_signal': row['rsi_signal'] if pd.notna(row['rsi_signal']) else None,
                'bb_upper_20': self._to_decimal(row['bb_upper_20']),
                'bb_middle_20': self._to_decimal(row['bb_middle_20']),
                'bb_lower_20': self._to_decimal(row['bb_lower_20']),
                'bb_width': self._to_decimal(row['bb_width']),
                'bb_position': self._to_decimal(row['bb_position']),
                'macd_line': self._to_decimal(row['macd_line'], 4),
                'macd_signal': self._to_decimal(row['macd_signal'], 4),
                'macd_histogram': self._to_decimal(row['macd_histogram'], 4),
                'macd_cross': row['macd_cross'] if row['macd_cross'] != 'NONE' else None,
                'stoch_k': self._to_decimal(row['stoch_k']),
                'stoch_d': self._to_decimal(row['stoch_d']),
                'stoch_signal': row['stoch_signal'] if pd.notna(row['stoch_signal']) else None,
                'volume_ma_5': int(row['volume_ma_5']) if pd.notna(row['volume_ma_5']) else None,
                'volume_ma_20': int(row['volume_ma_20']) if pd.notna(row['volume_ma_20']) else None,
                'volume_ratio': self._to_decimal(row['volume_ratio']),
                'adx_14': self._to_decimal(row['adx_14']),
                'cci_20': self._to_decimal(row['cci_20']),
                # 일목균형표
                'ichimoku_tenkan': self._to_decimal(row['ichimoku_tenkan']),
                'ichimoku_kijun': self._to_decimal(row['ichimoku_kijun']),
                'ichimoku_senkou_a': self._to_decimal(row['ichimoku_senkou_a']),
                'ichimoku_senkou_b': self._to_decimal(row['ichimoku_senkou_b']),
                'ichimoku_chikou': self._to_decimal(row['ichimoku_chikou']),
                'cloud_top': self._to_decimal(row['cloud_top']),
                'cloud_bottom': self._to_decimal(row['cloud_bottom']),
                'ichimoku_tk_cross': row['ichimoku_tk_cross'] if row['ichimoku_tk_cross'] != 'NONE' else None,
                'price_vs_cloud': row['price_vs_cloud'] if pd.notna(row['price_vs_cloud']) else None,
                'cloud_color': row['cloud_color'] if pd.notna(row['cloud_color']) else None,
                'cloud_thickness': self._to_decimal(row['cloud_thickness']),
                # 복합 패턴
                'below_sma60_above_cloud': int(row['below_sma60_above_cloud']) if pd.notna(row['below_sma60_above_cloud']) else 0,
                'below_sma20_above_cloud': int(row['below_sma20_above_cloud']) if pd.notna(row['below_sma20_above_cloud']) else 0,
                'entering_cloud': int(row['entering_cloud']) if pd.notna(row['entering_cloud']) else 0,
                'cloud_breakout_up': int(row['cloud_breakout_up']) if pd.notna(row['cloud_breakout_up']) else 0,
                'cloud_breakout_down': int(row['cloud_breakout_down']) if pd.notna(row['cloud_breakout_down']) else 0,
                'sangyaku_bullish': int(row['sangyaku_bullish']) if pd.notna(row['sangyaku_bullish']) else 0,
                'sangyaku_bearish': int(row['sangyaku_bearish']) if pd.notna(row['sangyaku_bearish']) else 0,
                'ma_aligned_above_cloud': int(row['ma_aligned_above_cloud']) if pd.notna(row['ma_aligned_above_cloud']) else 0,
                'ma_aligned_below_cloud': int(row['ma_aligned_below_cloud']) if pd.notna(row['ma_aligned_below_cloud']) else 0,
                'sma60_breakout_near_cloud': int(row['sma60_breakout_near_cloud']) if pd.notna(row['sma60_breakout_near_cloud']) else 0,
                'cloud_support_bounce': int(row['cloud_support_bounce']) if pd.notna(row['cloud_support_bounce']) else 0,
                'cloud_resistance_reject': int(row['cloud_resistance_reject']) if pd.notna(row['cloud_resistance_reject']) else 0,
                'complex_pattern_score': self._to_decimal(row['complex_pattern_score']),
                'complex_signal': row['complex_signal'] if row['complex_signal'] != 'NEUTRAL' else None,
                'calculated_at': now,
            }
            records.append(record)

        return records

    @staticmethod
    def _to_decimal(value, precision: int = 2):
        """NaN을 None으로, 나머지는 반올림"""
        if pd.isna(value) or np.isinf(value):
            return None
        return round(float(value), precision)
