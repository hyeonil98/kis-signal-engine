"""
캔들 패턴 인식 모듈
- 단일 캔들: 도지, 해머, 유성, 마루보즈 등
- 이중 캔들: 장악형, 하라미, 관통형 등
- 삼중 캔들: 샛별, 저녁별, 삼병 등
"""
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Optional


class CandlePatterns:
    """캔들 패턴 인식 클래스"""

    # 패턴 감지 임계값
    DOJI_THRESHOLD = 0.1       # 도지: 몸통 < 전체 범위의 10%
    SHADOW_RATIO = 2.0         # 해머/유성: 꼬리가 몸통의 2배 이상
    MARUBOZU_THRESHOLD = 0.05  # 마루보즈: 꼬리 < 전체의 5%
    ENGULFING_MIN_BODY = 0.5   # 장악형: 최소 몸통 비율

    def __init__(self, df: pd.DataFrame):
        """
        Args:
            df: 일봉 데이터프레임 (필수 컬럼: date, open, high, low, close, volume)
        """
        self.df = df.copy()
        self.df = self.df.sort_values('date').reset_index(drop=True)
        self._calculate_candle_components()

    def _calculate_candle_components(self):
        """캔들 구성요소 계산"""
        o = self.df['open']
        h = self.df['high']
        l = self.df['low']
        c = self.df['close']

        # 전체 범위
        self.df['range'] = h - l

        # 몸통 (시가-종가 절대값)
        self.df['body'] = abs(c - o)

        # 몸통 상단/하단
        self.df['body_top'] = np.maximum(o, c)
        self.df['body_bottom'] = np.minimum(o, c)

        # 윗꼬리, 아래꼬리
        self.df['upper_shadow'] = h - self.df['body_top']
        self.df['lower_shadow'] = self.df['body_bottom'] - l

        # 양봉/음봉
        self.df['is_bullish'] = c > o
        self.df['is_bearish'] = c < o

        # 비율 계산 (0으로 나누기 방지)
        range_safe = self.df['range'].replace(0, np.nan)
        body_safe = self.df['body'].replace(0, np.nan)

        self.df['body_pct'] = (self.df['body'] / range_safe) * 100
        self.df['upper_shadow_pct'] = (self.df['upper_shadow'] / range_safe) * 100
        self.df['lower_shadow_pct'] = (self.df['lower_shadow'] / range_safe) * 100

    # ── 캔들 타입 ──

    def candle_type(self) -> pd.Series:
        """캔들 타입 (BULLISH/BEARISH/DOJI)"""
        types = pd.Series(['DOJI'] * len(self.df), index=self.df.index)
        types[self.df['is_bullish']] = 'BULLISH'
        types[self.df['is_bearish']] = 'BEARISH'

        # 도지 조건: 몸통이 전체의 10% 미만
        doji_mask = (self.df['body_pct'] < self.DOJI_THRESHOLD * 100)
        types[doji_mask] = 'DOJI'

        return types

    # ── 단일 캔들 패턴 ──

    def is_doji(self) -> pd.Series:
        """도지: 시가=종가 (몸통이 매우 작음)"""
        return self.df['body_pct'] < self.DOJI_THRESHOLD * 100

    def is_hammer(self) -> pd.Series:
        """
        해머 (Hammer): 하락 추세 후 상승 반전 신호
        - 아래꼬리가 몸통의 2배 이상
        - 윗꼬리가 거의 없음
        """
        body = self.df['body']
        return (
            (self.df['lower_shadow'] >= body * self.SHADOW_RATIO) &
            (self.df['upper_shadow'] <= body * 0.5) &
            (body > 0)
        )

    def is_inverted_hammer(self) -> pd.Series:
        """
        역망치 (Inverted Hammer): 하락 추세 후 상승 반전 가능
        - 윗꼬리가 몸통의 2배 이상
        - 아래꼬리가 거의 없음
        """
        body = self.df['body']
        return (
            (self.df['upper_shadow'] >= body * self.SHADOW_RATIO) &
            (self.df['lower_shadow'] <= body * 0.5) &
            (body > 0)
        )

    def is_hanging_man(self) -> pd.Series:
        """
        행잉맨 (Hanging Man): 상승 추세 후 하락 반전 신호
        - 모양은 해머와 동일하나 상승 추세 후 출현
        """
        return self.is_hammer()  # 추세 조건은 별도 처리

    def is_shooting_star(self) -> pd.Series:
        """
        유성 (Shooting Star): 상승 추세 후 하락 반전 신호
        - 모양은 역망치와 동일하나 상승 추세 후 출현
        """
        return self.is_inverted_hammer()  # 추세 조건은 별도 처리

    def is_marubozu_bullish(self) -> pd.Series:
        """강세 대양봉 (Bullish Marubozu): 꼬리 없는 강한 양봉"""
        return (
            self.df['is_bullish'] &
            (self.df['upper_shadow_pct'] < self.MARUBOZU_THRESHOLD * 100) &
            (self.df['lower_shadow_pct'] < self.MARUBOZU_THRESHOLD * 100) &
            (self.df['body_pct'] > 80)
        )

    def is_marubozu_bearish(self) -> pd.Series:
        """약세 대음봉 (Bearish Marubozu): 꼬리 없는 강한 음봉"""
        return (
            self.df['is_bearish'] &
            (self.df['upper_shadow_pct'] < self.MARUBOZU_THRESHOLD * 100) &
            (self.df['lower_shadow_pct'] < self.MARUBOZU_THRESHOLD * 100) &
            (self.df['body_pct'] > 80)
        )

    def is_spinning_top(self) -> pd.Series:
        """팽이 (Spinning Top): 작은 몸통, 긴 양쪽 꼬리 - 우유부단"""
        return (
            (self.df['body_pct'] < 30) &
            (self.df['upper_shadow_pct'] > 25) &
            (self.df['lower_shadow_pct'] > 25)
        )

    # ── 이중 캔들 패턴 ──

    def is_bullish_engulfing(self) -> pd.Series:
        """
        강세 장악형 (Bullish Engulfing): 강한 상승 반전
        - 전일 음봉을 오늘 양봉이 완전히 감싸는 형태
        """
        prev_bearish = self.df['is_bearish'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)

        return (
            prev_bearish &
            self.df['is_bullish'] &
            (self.df['body_bottom'] < prev_body_bottom) &
            (self.df['body_top'] > prev_body_top) &
            (self.df['body_pct'] > self.ENGULFING_MIN_BODY * 100)
        ).fillna(False)

    def is_bearish_engulfing(self) -> pd.Series:
        """
        약세 장악형 (Bearish Engulfing): 강한 하락 반전
        - 전일 양봉을 오늘 음봉이 완전히 감싸는 형태
        """
        prev_bullish = self.df['is_bullish'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)

        return (
            prev_bullish &
            self.df['is_bearish'] &
            (self.df['body_top'] > prev_body_top) &
            (self.df['body_bottom'] < prev_body_bottom) &
            (self.df['body_pct'] > self.ENGULFING_MIN_BODY * 100)
        ).fillna(False)

    def is_piercing_line(self) -> pd.Series:
        """
        관통형 (Piercing Line): 상승 반전
        - 전일 음봉 후 오늘 양봉이 전일 몸통의 50% 이상 관통
        """
        prev_bearish = self.df['is_bearish'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)
        prev_midpoint = (prev_body_top + prev_body_bottom) / 2

        return (
            prev_bearish &
            self.df['is_bullish'] &
            (self.df['open'] < prev_body_bottom) &
            (self.df['close'] > prev_midpoint) &
            (self.df['close'] < prev_body_top)
        ).fillna(False)

    def is_dark_cloud_cover(self) -> pd.Series:
        """
        먹구름 (Dark Cloud Cover): 하락 반전
        - 전일 양봉 후 오늘 음봉이 전일 몸통의 50% 이상 침투
        """
        prev_bullish = self.df['is_bullish'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)
        prev_midpoint = (prev_body_top + prev_body_bottom) / 2

        return (
            prev_bullish &
            self.df['is_bearish'] &
            (self.df['open'] > prev_body_top) &
            (self.df['close'] < prev_midpoint) &
            (self.df['close'] > prev_body_bottom)
        ).fillna(False)

    def is_bullish_harami(self) -> pd.Series:
        """
        강세 잉태형 (Bullish Harami): 상승 반전 가능
        - 전일 큰 음봉 안에 오늘 작은 양봉이 들어있는 형태
        """
        prev_bearish = self.df['is_bearish'].shift(1)
        prev_body = self.df['body'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)

        return (
            prev_bearish &
            self.df['is_bullish'] &
            (self.df['body_top'] < prev_body_top) &
            (self.df['body_bottom'] > prev_body_bottom) &
            (self.df['body'] < prev_body * 0.5)
        ).fillna(False)

    def is_bearish_harami(self) -> pd.Series:
        """
        약세 잉태형 (Bearish Harami): 하락 반전 가능
        - 전일 큰 양봉 안에 오늘 작은 음봉이 들어있는 형태
        """
        prev_bullish = self.df['is_bullish'].shift(1)
        prev_body = self.df['body'].shift(1)
        prev_body_top = self.df['body_top'].shift(1)
        prev_body_bottom = self.df['body_bottom'].shift(1)

        return (
            prev_bullish &
            self.df['is_bearish'] &
            (self.df['body_top'] < prev_body_top) &
            (self.df['body_bottom'] > prev_body_bottom) &
            (self.df['body'] < prev_body * 0.5)
        ).fillna(False)

    # ── 삼중 캔들 패턴 ──

    def is_morning_star(self) -> pd.Series:
        """
        샛별 (Morning Star): 강력한 상승 반전
        - 1일차: 긴 음봉
        - 2일차: 작은 몸통 (갭 다운)
        - 3일차: 긴 양봉 (1일차 몸통의 50% 이상 회복)
        """
        day1_bearish = self.df['is_bearish'].shift(2)
        day1_body_pct = self.df['body_pct'].shift(2)
        day1_body_top = self.df['body_top'].shift(2)
        day1_body_bottom = self.df['body_bottom'].shift(2)
        day1_midpoint = (day1_body_top + day1_body_bottom) / 2

        day2_small = self.df['body_pct'].shift(1) < 30
        day2_body_top = self.df['body_top'].shift(1)

        day3_bullish = self.df['is_bullish']
        day3_body_pct = self.df['body_pct']

        return (
            day1_bearish &
            (day1_body_pct > 50) &
            day2_small &
            (day2_body_top < day1_body_bottom) &
            day3_bullish &
            (day3_body_pct > 50) &
            (self.df['close'] > day1_midpoint)
        ).fillna(False)

    def is_evening_star(self) -> pd.Series:
        """
        저녁별 (Evening Star): 강력한 하락 반전
        - 1일차: 긴 양봉
        - 2일차: 작은 몸통 (갭 업)
        - 3일차: 긴 음봉 (1일차 몸통의 50% 이상 하락)
        """
        day1_bullish = self.df['is_bullish'].shift(2)
        day1_body_pct = self.df['body_pct'].shift(2)
        day1_body_top = self.df['body_top'].shift(2)
        day1_body_bottom = self.df['body_bottom'].shift(2)
        day1_midpoint = (day1_body_top + day1_body_bottom) / 2

        day2_small = self.df['body_pct'].shift(1) < 30
        day2_body_bottom = self.df['body_bottom'].shift(1)

        day3_bearish = self.df['is_bearish']
        day3_body_pct = self.df['body_pct']

        return (
            day1_bullish &
            (day1_body_pct > 50) &
            day2_small &
            (day2_body_bottom > day1_body_top) &
            day3_bearish &
            (day3_body_pct > 50) &
            (self.df['close'] < day1_midpoint)
        ).fillna(False)

    def is_three_white_soldiers(self) -> pd.Series:
        """
        적삼병 (Three White Soldiers): 강력한 상승
        - 연속 3개의 양봉
        - 각각 종가가 이전보다 높음
        - 각 시가는 전일 몸통 내에서 시작
        """
        bullish_1 = self.df['is_bullish'].shift(2)
        bullish_2 = self.df['is_bullish'].shift(1)
        bullish_3 = self.df['is_bullish']

        close_1 = self.df['close'].shift(2)
        close_2 = self.df['close'].shift(1)
        close_3 = self.df['close']

        body_top_1 = self.df['body_top'].shift(2)
        body_bottom_1 = self.df['body_bottom'].shift(2)
        body_top_2 = self.df['body_top'].shift(1)
        body_bottom_2 = self.df['body_bottom'].shift(1)

        open_2 = self.df['open'].shift(1)
        open_3 = self.df['open']

        body_pct_1 = self.df['body_pct'].shift(2)
        body_pct_2 = self.df['body_pct'].shift(1)
        body_pct_3 = self.df['body_pct']

        return (
            bullish_1 & bullish_2 & bullish_3 &
            (close_2 > close_1) & (close_3 > close_2) &
            (open_2 > body_bottom_1) & (open_2 < body_top_1) &
            (open_3 > body_bottom_2) & (open_3 < body_top_2) &
            (body_pct_1 > 40) & (body_pct_2 > 40) & (body_pct_3 > 40)
        ).fillna(False)

    def is_three_black_crows(self) -> pd.Series:
        """
        흑삼병 (Three Black Crows): 강력한 하락
        - 연속 3개의 음봉
        - 각각 종가가 이전보다 낮음
        """
        bearish_1 = self.df['is_bearish'].shift(2)
        bearish_2 = self.df['is_bearish'].shift(1)
        bearish_3 = self.df['is_bearish']

        close_1 = self.df['close'].shift(2)
        close_2 = self.df['close'].shift(1)
        close_3 = self.df['close']

        body_top_1 = self.df['body_top'].shift(2)
        body_bottom_1 = self.df['body_bottom'].shift(2)
        body_top_2 = self.df['body_top'].shift(1)
        body_bottom_2 = self.df['body_bottom'].shift(1)

        open_2 = self.df['open'].shift(1)
        open_3 = self.df['open']

        body_pct_1 = self.df['body_pct'].shift(2)
        body_pct_2 = self.df['body_pct'].shift(1)
        body_pct_3 = self.df['body_pct']

        return (
            bearish_1 & bearish_2 & bearish_3 &
            (close_2 < close_1) & (close_3 < close_2) &
            (open_2 < body_top_1) & (open_2 > body_bottom_1) &
            (open_3 < body_top_2) & (open_3 > body_bottom_2) &
            (body_pct_1 > 40) & (body_pct_2 > 40) & (body_pct_3 > 40)
        ).fillna(False)

    # ── 추세 판단 ──

    def trend_before(self, lookback: int = 5) -> pd.Series:
        """
        패턴 전 추세 판단
        Args:
            lookback: 추세 판단에 사용할 일수
        """
        close_ma = self.df['close'].rolling(window=lookback, min_periods=lookback).mean()
        close_shifted = close_ma.shift(lookback)

        trend = pd.Series(['SIDEWAYS'] * len(self.df), index=self.df.index)

        # 상승 추세: 현재 이동평균 > 이전 이동평균 (5% 이상)
        uptrend = close_ma > close_shifted * 1.02
        # 하락 추세: 현재 이동평균 < 이전 이동평균 (5% 이상)
        downtrend = close_ma < close_shifted * 0.98

        trend[uptrend] = 'UPTREND'
        trend[downtrend] = 'DOWNTREND'

        return trend

    # ── 매매 신호 및 강도 ──

    def calculate_signal(self) -> pd.DataFrame:
        """매매 신호와 강도 계산"""
        result = pd.DataFrame(index=self.df.index)

        # 각 패턴별 점수 (양수: 매수, 음수: 매도)
        scores = pd.Series(0.0, index=self.df.index)

        # 강력한 패턴
        scores += self.is_morning_star().astype(int) * 5
        scores += self.is_evening_star().astype(int) * -5
        scores += self.is_three_white_soldiers().astype(int) * 4
        scores += self.is_three_black_crows().astype(int) * -4

        # 중간 패턴
        scores += self.is_bullish_engulfing().astype(int) * 3
        scores += self.is_bearish_engulfing().astype(int) * -3
        scores += self.is_piercing_line().astype(int) * 2
        scores += self.is_dark_cloud_cover().astype(int) * -2

        # 약한 패턴
        scores += self.is_bullish_harami().astype(int) * 1
        scores += self.is_bearish_harami().astype(int) * -1
        scores += self.is_hammer().astype(int) * 1
        scores += self.is_shooting_star().astype(int) * -1

        # 신호 변환
        result['signal'] = 'HOLD'
        result.loc[scores >= 4, 'signal'] = 'STRONG_BUY'
        result.loc[(scores >= 2) & (scores < 4), 'signal'] = 'BUY'
        result.loc[(scores <= -2) & (scores > -4), 'signal'] = 'SELL'
        result.loc[scores <= -4, 'signal'] = 'STRONG_SELL'

        # 신호 강도 (1~5)
        result['signal_strength'] = np.minimum(np.abs(scores), 5).astype(int)
        result.loc[result['signal_strength'] == 0, 'signal_strength'] = None

        # 패턴 신뢰도 (0~1)
        max_score = 5  # 최대 가능 점수
        result['pattern_score'] = np.minimum(np.abs(scores) / max_score, 1.0)

        return result

    # ── 종합 계산 ──

    def calculate_all(self) -> pd.DataFrame:
        """모든 캔들 패턴 계산"""
        result = self.df[['date']].copy()

        # 기본 정보
        result['candle_type'] = self.candle_type()
        result['body_size'] = self.df['body_pct']
        result['upper_shadow'] = self.df['upper_shadow_pct']
        result['lower_shadow'] = self.df['lower_shadow_pct']

        # 단일 캔들 패턴
        result['is_doji'] = self.is_doji()
        result['is_hammer'] = self.is_hammer()
        result['is_inverted_hammer'] = self.is_inverted_hammer()
        result['is_hanging_man'] = self.is_hanging_man()
        result['is_shooting_star'] = self.is_shooting_star()
        result['is_marubozu_bullish'] = self.is_marubozu_bullish()
        result['is_marubozu_bearish'] = self.is_marubozu_bearish()
        result['is_spinning_top'] = self.is_spinning_top()

        # 이중 캔들 패턴
        result['is_bullish_engulfing'] = self.is_bullish_engulfing()
        result['is_bearish_engulfing'] = self.is_bearish_engulfing()
        result['is_piercing_line'] = self.is_piercing_line()
        result['is_dark_cloud_cover'] = self.is_dark_cloud_cover()
        result['is_bullish_harami'] = self.is_bullish_harami()
        result['is_bearish_harami'] = self.is_bearish_harami()

        # 삼중 캔들 패턴
        result['is_morning_star'] = self.is_morning_star()
        result['is_evening_star'] = self.is_evening_star()
        result['is_three_white_soldiers'] = self.is_three_white_soldiers()
        result['is_three_black_crows'] = self.is_three_black_crows()

        # 추세 및 신호
        result['trend_before'] = self.trend_before()
        signals = self.calculate_signal()
        result['signal'] = signals['signal']
        result['signal_strength'] = signals['signal_strength']
        result['pattern_score'] = signals['pattern_score']

        return result

    def to_db_records(self, short_code: str, target_date: Optional[datetime] = None) -> list:
        """
        DB 저장용 레코드 리스트 생성
        Args:
            short_code: 종목코드
            target_date: 특정 날짜만 추출 (None이면 전체)
        """
        patterns = self.calculate_all()

        if target_date is not None:
            patterns = patterns[patterns['date'] == target_date]

        records = []
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        for _, row in patterns.iterrows():
            record = {
                'short_code': short_code,
                'stck_bsop_date': row['date'],
                'candle_type': row['candle_type'],
                'body_size': self._to_decimal(row['body_size']),
                'upper_shadow': self._to_decimal(row['upper_shadow']),
                'lower_shadow': self._to_decimal(row['lower_shadow']),
                'is_doji': int(row['is_doji']),
                'is_hammer': int(row['is_hammer']),
                'is_inverted_hammer': int(row['is_inverted_hammer']),
                'is_hanging_man': int(row['is_hanging_man']),
                'is_shooting_star': int(row['is_shooting_star']),
                'is_marubozu_bullish': int(row['is_marubozu_bullish']),
                'is_marubozu_bearish': int(row['is_marubozu_bearish']),
                'is_spinning_top': int(row['is_spinning_top']),
                'is_bullish_engulfing': int(row['is_bullish_engulfing']),
                'is_bearish_engulfing': int(row['is_bearish_engulfing']),
                'is_piercing_line': int(row['is_piercing_line']),
                'is_dark_cloud_cover': int(row['is_dark_cloud_cover']),
                'is_bullish_harami': int(row['is_bullish_harami']),
                'is_bearish_harami': int(row['is_bearish_harami']),
                'is_morning_star': int(row['is_morning_star']),
                'is_evening_star': int(row['is_evening_star']),
                'is_three_white_soldiers': int(row['is_three_white_soldiers']),
                'is_three_black_crows': int(row['is_three_black_crows']),
                'pattern_score': self._to_decimal(row['pattern_score']),
                'trend_before': row['trend_before'] if pd.notna(row['trend_before']) else None,
                'trade_signal': row['signal'] if row['signal'] != 'HOLD' else None,
                'signal_strength': int(row['signal_strength']) if pd.notna(row['signal_strength']) else None,
                'detected_at': now,
            }
            records.append(record)

        return records

    @staticmethod
    def _to_decimal(value, precision: int = 2):
        """NaN을 None으로, 나머지는 반올림"""
        if pd.isna(value) or np.isinf(value):
            return None
        return round(float(value), precision)
