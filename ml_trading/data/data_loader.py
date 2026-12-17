"""
DB에서 OHLCV + 기술적지표 + 캔들패턴 데이터 로드
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Optional, List, Tuple

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from db_utils.db_manager import engine
from common_utils.log_config import set_logging

logger = set_logging('ml_trading')


class DataLoader:
    """DB 데이터 로더"""

    def __init__(self):
        self.engine = engine

    def load_stock_prices(
            self,
            short_codes: Optional[List[str]] = None,
            start_date: Optional[str] = None,
            end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        일별 주가 데이터 로드

        Args:
            short_codes: 종목 코드 리스트 (None이면 전체)
            start_date: 시작일 (YYYY-MM-DD)
            end_date: 종료일 (YYYY-MM-DD)

        Returns:
            DataFrame with columns: trade_date, short_code, open, high, low, close, volume
        """
        query = """
            SELECT
                stck_bsop_date as trade_date,
                short_code,
                stck_oprc as `open`,
                stck_hgpr as high,
                stck_lwpr as low,
                stck_clpr as `close`,
                acml_vol as volume
            FROM daily_stock_prices
            WHERE 1=1
        """
        params = {}

        if short_codes:
            query += " AND short_code IN :short_codes"
            params['short_codes'] = tuple(short_codes)

        if start_date:
            query += " AND stck_bsop_date >= :start_date"
            params['start_date'] = start_date

        if end_date:
            query += " AND stck_bsop_date <= :end_date"
            params['end_date'] = end_date

        query += " ORDER BY short_code, stck_bsop_date"

        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)

        df['trade_date'] = pd.to_datetime(df['trade_date'])
        logger.info(f"Loaded {len(df)} price records for {df['short_code'].nunique()} stocks")
        return df

    def load_technical_indicators(
            self,
            short_codes: Optional[List[str]] = None,
            start_date: Optional[str] = None,
            end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        기술적 지표 데이터 로드

        Returns:
            DataFrame with technical indicators (SMA, EMA, RSI, MACD, etc.)
        """
        query = """
            SELECT
                stck_bsop_date as trade_date,
                short_code,
                sma_5, sma_10, sma_20, sma_60, sma_120,
                ema_12, ema_26,
                rsi_14,
                macd_line as macd, macd_signal, macd_histogram,
                bb_upper_20 as bb_upper, bb_middle_20 as bb_middle,
                bb_lower_20 as bb_lower, bb_width as bb_bandwidth,
                bb_position as bb_percent,
                stoch_k, stoch_d,
                adx_14 as adx,
                cci_20,
                volume_ratio,
                ichimoku_tenkan, ichimoku_kijun, ichimoku_senkou_a,
                ichimoku_senkou_b, ichimoku_chikou,
                complex_signal
            FROM tb_technical_indicators
            WHERE 1=1
        """
        params = {}

        if short_codes:
            query += " AND short_code IN :short_codes"
            params['short_codes'] = tuple(short_codes)

        if start_date:
            query += " AND stck_bsop_date >= :start_date"
            params['start_date'] = start_date

        if end_date:
            query += " AND stck_bsop_date <= :end_date"
            params['end_date'] = end_date

        query += " ORDER BY short_code, stck_bsop_date"

        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)

        df['trade_date'] = pd.to_datetime(df['trade_date'])
        logger.info(f"Loaded {len(df)} technical indicator records")
        return df

    def load_candle_patterns(
            self,
            short_codes: Optional[List[str]] = None,
            start_date: Optional[str] = None,
            end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        캔들 패턴 데이터 로드

        Returns:
            DataFrame with candle pattern flags
        """
        query = """
            SELECT
                stck_bsop_date as trade_date,
                short_code,
                is_doji as doji, is_hammer as hammer,
                is_inverted_hammer as inverted_hammer,
                is_shooting_star as shooting_star,
                is_bullish_engulfing as bullish_engulfing,
                is_bearish_engulfing as bearish_engulfing,
                is_morning_star as morning_star,
                is_evening_star as evening_star,
                is_three_white_soldiers as three_white_soldiers,
                is_three_black_crows as three_black_crows,
                is_bullish_harami as bullish_harami,
                is_bearish_harami as bearish_harami,
                is_piercing_line as piercing_pattern,
                is_dark_cloud_cover as dark_cloud_cover,
                is_spinning_top as spinning_top,
                trade_signal, signal_strength
            FROM tb_candle_patterns
            WHERE 1=1
        """
        params = {}

        if short_codes:
            query += " AND short_code IN :short_codes"
            params['short_codes'] = tuple(short_codes)

        if start_date:
            query += " AND stck_bsop_date >= :start_date"
            params['start_date'] = start_date

        if end_date:
            query += " AND stck_bsop_date <= :end_date"
            params['end_date'] = end_date

        query += " ORDER BY short_code, stck_bsop_date"

        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params=params)

        df['trade_date'] = pd.to_datetime(df['trade_date'])
        logger.info(f"Loaded {len(df)} candle pattern records")
        return df

    def load_merged_data(
            self,
            short_codes: Optional[List[str]] = None,
            start_date: Optional[str] = None,
            end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        OHLCV + 기술적지표 + 캔들패턴 데이터 통합 로드

        Returns:
            Merged DataFrame
        """
        prices = self.load_stock_prices(short_codes, start_date, end_date)
        indicators = self.load_technical_indicators(short_codes, start_date, end_date)
        patterns = self.load_candle_patterns(short_codes, start_date, end_date)

        # Merge on trade_date and short_code
        df = prices.merge(
            indicators,
            on=['trade_date', 'short_code'],
            how='left'
        )

        df = df.merge(
            patterns,
            on=['trade_date', 'short_code'],
            how='left'
        )

        logger.info(f"Merged data: {len(df)} records, {df.shape[1]} columns")
        return df

    def get_available_stocks(self, min_records: int = 200) -> List[str]:
        """
        충분한 데이터가 있는 종목 코드 목록 반환

        Args:
            min_records: 최소 레코드 수

        Returns:
            종목 코드 리스트
        """
        query = """
            SELECT short_code, COUNT(*) as cnt
            FROM daily_stock_prices
            GROUP BY short_code
            HAVING cnt >= :min_records
            ORDER BY cnt DESC
        """

        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params={'min_records': min_records})

        return df['short_code'].tolist()

    def get_date_range(self) -> Tuple[str, str]:
        """데이터의 날짜 범위 반환"""
        query = """
            SELECT MIN(stck_bsop_date) as min_date, MAX(stck_bsop_date) as max_date
            FROM daily_stock_prices
        """

        with self.engine.connect() as conn:
            result = conn.execute(text(query)).fetchone()

        return str(result[0]), str(result[1])


if __name__ == "__main__":
    loader = DataLoader()

    # 테스트: 데이터 로드
    stocks = loader.get_available_stocks(min_records=100)
    print(f"Available stocks: {len(stocks)}")

    if stocks:
        # 샘플 데이터 로드
        sample_stocks = stocks[:3]
        df = loader.load_merged_data(short_codes=sample_stocks)
        print(f"\nSample data shape: {df.shape}")
        print(f"Columns: {df.columns.tolist()}")
