"""
대시보드용 DB 데이터 액세스 통합 서비스
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Optional, List, Dict

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from db_utils.db_manager import engine
from db_utils.db_info import (
    KOSPI_TABLE, KOSDAQ_TABLE,
    DAILY_STOCK_PRICE_TABLE, TECHNICAL_INDICATORS_TABLE, CANDLE_PATTERNS_TABLE,
    SELECT_ALL_STOCK_CODES_FROM_INFO,
    SELECT_COMPLEX_BUY_SIGNALS,
    SELECT_CLOUD_BREAKOUT_UP,
    SELECT_SANGYAKU_BULLISH,
    SELECT_MA_ALIGNED_ABOVE_CLOUD,
    SELECT_CLOUD_SUPPORT_BOUNCE,
    SELECT_BELOW_SMA60_ABOVE_CLOUD,
)
from ml_trading.data.data_loader import DataLoader


class DashboardDataService:
    """대시보드용 DB 데이터 액세스 통합 서비스"""

    def __init__(self):
        self.engine = engine
        self.data_loader = DataLoader()

    # ── 종목 정보 ──

    def get_all_stock_codes(self) -> pd.DataFrame:
        """KOSPI + KOSDAQ 전체 종목코드 조회 (short_code, korean_name, market)"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_ALL_STOCK_CODES_FROM_INFO), conn)
        return df

    def get_stock_name(self, short_code: str) -> str:
        """종목코드로 한글명 조회"""
        query = f"""
            SELECT korean_name FROM {KOSPI_TABLE} WHERE short_code = :code
            UNION ALL
            SELECT korean_name FROM {KOSDAQ_TABLE} WHERE short_code = :code
            LIMIT 1
        """
        with self.engine.connect() as conn:
            result = conn.execute(text(query), {"code": short_code}).fetchone()
        return result[0] if result else short_code

    # ── 시장 요약 ──

    def get_market_summary(self) -> Dict:
        """시장 요약 정보 (추적 종목 수, 최근 업데이트일, KOSPI/KOSDAQ 종목 수)"""
        queries = {
            "tracked_stocks": f"SELECT COUNT(DISTINCT short_code) as cnt FROM {DAILY_STOCK_PRICE_TABLE}",
            "last_update": f"SELECT MAX(stck_bsop_date) as last_date FROM {DAILY_STOCK_PRICE_TABLE}",
            "kospi_count": f"SELECT COUNT(*) as cnt FROM {KOSPI_TABLE} WHERE short_code IS NOT NULL",
            "kosdaq_count": f"SELECT COUNT(*) as cnt FROM {KOSDAQ_TABLE} WHERE short_code IS NOT NULL",
            "indicator_date": f"SELECT MAX(stck_bsop_date) as last_date FROM {TECHNICAL_INDICATORS_TABLE}",
        }
        summary = {}
        with self.engine.connect() as conn:
            for key, query in queries.items():
                result = conn.execute(text(query)).fetchone()
                summary[key] = result[0] if result else None
        return summary

    # ── 주가 데이터 (DataLoader 위임) ──

    def get_stock_prices(
        self,
        short_codes: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """일별 주가 데이터 로드"""
        return self.data_loader.load_stock_prices(short_codes, start_date, end_date)

    def get_technical_indicators(
        self,
        short_codes: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """기술적 지표 데이터 로드"""
        return self.data_loader.load_technical_indicators(short_codes, start_date, end_date)

    def get_candle_patterns(
        self,
        short_codes: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """캔들 패턴 데이터 로드"""
        return self.data_loader.load_candle_patterns(short_codes, start_date, end_date)

    def get_merged_data(
        self,
        short_codes: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """OHLCV + 기술적지표 + 캔들패턴 통합 로드"""
        return self.data_loader.load_merged_data(short_codes, start_date, end_date)

    # ── 기술적 스크리닝 (db_info 쿼리 재사용) ──

    def get_complex_buy_signals(self, target_date: str) -> pd.DataFrame:
        """복합 매수 신호 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_COMPLEX_BUY_SIGNALS), conn, params={"target_date": target_date})
        return df

    def get_cloud_breakout_up(self, target_date: str) -> pd.DataFrame:
        """구름대 상향 돌파 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_CLOUD_BREAKOUT_UP), conn, params={"target_date": target_date})
        return df

    def get_sangyaku_bullish(self, target_date: str) -> pd.DataFrame:
        """삼역호전 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_SANGYAKU_BULLISH), conn, params={"target_date": target_date})
        return df

    def get_ma_aligned_above_cloud(self, target_date: str) -> pd.DataFrame:
        """이평선 정배열 + 구름대 위 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_MA_ALIGNED_ABOVE_CLOUD), conn, params={"target_date": target_date})
        return df

    def get_cloud_support_bounce(self, target_date: str) -> pd.DataFrame:
        """구름대 지지 반등 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_CLOUD_SUPPORT_BOUNCE), conn, params={"target_date": target_date})
        return df

    def get_below_sma60_above_cloud(self, target_date: str) -> pd.DataFrame:
        """60일선 아래 + 구름대 위 종목 조회"""
        with self.engine.connect() as conn:
            df = pd.read_sql(text(SELECT_BELOW_SMA60_ABOVE_CLOUD), conn, params={"target_date": target_date})
        return df

    # ── 신규 스크리닝 쿼리 ──

    def get_rsi_oversold(self, target_date: str) -> pd.DataFrame:
        """RSI 과매도 종목 스크리닝 (RSI < 30)"""
        query = f"""
            SELECT
                t.short_code,
                COALESCE(k.korean_name, q.korean_name) as korean_name,
                t.stck_bsop_date,
                p.stck_clpr as close_price,
                t.rsi_14,
                t.stoch_k,
                t.stoch_d,
                t.complex_signal,
                t.complex_pattern_score
            FROM {TECHNICAL_INDICATORS_TABLE} t
            JOIN {DAILY_STOCK_PRICE_TABLE} p
                ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
            LEFT JOIN {KOSPI_TABLE} k ON t.short_code = k.short_code
            LEFT JOIN {KOSDAQ_TABLE} q ON t.short_code = q.short_code
            WHERE t.rsi_14 < 30
              AND t.stck_bsop_date = :target_date
            ORDER BY t.rsi_14 ASC
        """
        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params={"target_date": target_date})
        return df

    def get_macd_golden_cross(self, target_date: str) -> pd.DataFrame:
        """MACD 골든크로스 종목 스크리닝"""
        query = f"""
            SELECT
                t.short_code,
                COALESCE(k.korean_name, q.korean_name) as korean_name,
                t.stck_bsop_date,
                p.stck_clpr as close_price,
                t.macd_line,
                t.macd_signal,
                t.macd_histogram,
                t.rsi_14,
                t.complex_signal
            FROM {TECHNICAL_INDICATORS_TABLE} t
            JOIN {DAILY_STOCK_PRICE_TABLE} p
                ON t.short_code = p.short_code AND t.stck_bsop_date = p.stck_bsop_date
            LEFT JOIN {KOSPI_TABLE} k ON t.short_code = k.short_code
            LEFT JOIN {KOSDAQ_TABLE} q ON t.short_code = q.short_code
            WHERE t.macd_cross = 'GOLDEN'
              AND t.stck_bsop_date = :target_date
            ORDER BY t.macd_histogram DESC
        """
        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params={"target_date": target_date})
        return df

    # ── 캔들 패턴 알림 ──

    def get_candle_alerts(self, target_date: str) -> pd.DataFrame:
        """금일 주요 캔들 패턴 알림"""
        query = f"""
            SELECT
                c.short_code,
                COALESCE(k.korean_name, q.korean_name) as korean_name,
                c.stck_bsop_date,
                p.stck_clpr as close_price,
                c.trade_signal,
                c.signal_strength,
                c.candle_type,
                c.is_morning_star, c.is_evening_star,
                c.is_bullish_engulfing, c.is_bearish_engulfing,
                c.is_three_white_soldiers, c.is_three_black_crows,
                c.is_hammer, c.is_shooting_star
            FROM {CANDLE_PATTERNS_TABLE} c
            JOIN {DAILY_STOCK_PRICE_TABLE} p
                ON c.short_code = p.short_code AND c.stck_bsop_date = p.stck_bsop_date
            LEFT JOIN {KOSPI_TABLE} k ON c.short_code = k.short_code
            LEFT JOIN {KOSDAQ_TABLE} q ON c.short_code = q.short_code
            WHERE c.stck_bsop_date = :target_date
              AND c.trade_signal IN ('STRONG_BUY', 'BUY', 'STRONG_SELL', 'SELL')
              AND c.signal_strength >= 3
            ORDER BY c.signal_strength DESC, c.trade_signal
        """
        with self.engine.connect() as conn:
            df = pd.read_sql(text(query), conn, params={"target_date": target_date})
        return df

    # ── 개별 종목 상세 지표 ──

    def get_latest_indicators(self, short_code: str) -> Optional[Dict]:
        """종목의 최신 기술적 지표 요약"""
        query = f"""
            SELECT
                t.stck_bsop_date,
                t.rsi_14, t.rsi_signal,
                t.macd_line, t.macd_signal as macd_signal_line, t.macd_histogram, t.macd_cross,
                t.adx_14,
                t.stoch_k, t.stoch_d, t.stoch_signal,
                t.cci_20,
                t.bb_position,
                t.price_vs_cloud,
                t.complex_signal, t.complex_pattern_score,
                t.ichimoku_tk_cross
            FROM {TECHNICAL_INDICATORS_TABLE} t
            WHERE t.short_code = :short_code
            ORDER BY t.stck_bsop_date DESC
            LIMIT 1
        """
        with self.engine.connect() as conn:
            result = conn.execute(text(query), {"short_code": short_code}).fetchone()
        if result is None:
            return None
        return dict(result._mapping)

    def get_latest_candle_pattern(self, short_code: str) -> Optional[Dict]:
        """종목의 최신 캔들 패턴"""
        query = f"""
            SELECT *
            FROM {CANDLE_PATTERNS_TABLE}
            WHERE short_code = :short_code
            ORDER BY stck_bsop_date DESC
            LIMIT 1
        """
        with self.engine.connect() as conn:
            result = conn.execute(text(query), {"short_code": short_code}).fetchone()
        if result is None:
            return None
        return dict(result._mapping)

    # ── 거래 내역 ──

    def get_simulation_trades(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        short_code: Optional[str] = None,
        side: Optional[str] = None,
    ) -> pd.DataFrame:
        """시뮬레이션 거래 내역 조회"""
        query = """
            SELECT
                trade_id, trade_date, short_code, side,
                quantity, price, commission, tax, slippage, realized_pnl
            FROM tb_simulation_trades
            WHERE 1=1
        """
        params = {}

        if start_date:
            query += " AND trade_date >= :start_date"
            params["start_date"] = start_date
        if end_date:
            query += " AND trade_date <= :end_date"
            params["end_date"] = end_date
        if short_code:
            query += " AND short_code = :short_code"
            params["short_code"] = short_code
        if side:
            query += " AND side = :side"
            params["side"] = side

        query += " ORDER BY trade_date DESC, trade_id DESC"

        try:
            with self.engine.connect() as conn:
                df = pd.read_sql(text(query), conn, params=params)
            if "trade_date" in df.columns:
                df["trade_date"] = pd.to_datetime(df["trade_date"])
            return df
        except Exception:
            return pd.DataFrame()

    # ── 종목 상세 지표 (기간별) ──

    def get_stock_detail_for_signal(
        self,
        short_code: str,
        target_date: str,
        lookback_days: int = 90,
    ) -> Dict:
        """신호 테이블에서 클릭한 종목의 상세 데이터 (가격 + 지표 + 캔들패턴)"""
        end_date = target_date
        start_date = (pd.to_datetime(target_date) - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

        prices = self.data_loader.load_stock_prices([short_code], start_date, end_date)
        indicators = self.data_loader.load_technical_indicators([short_code], start_date, end_date)
        candle_pats = self.data_loader.load_candle_patterns([short_code], start_date, end_date)
        latest_ind = self.get_latest_indicators(short_code)
        latest_candle = self.get_latest_candle_pattern(short_code)
        stock_name = self.get_stock_name(short_code)

        return {
            "prices": prices,
            "indicators": indicators,
            "candle_patterns": candle_pats,
            "latest_indicators": latest_ind,
            "latest_candle": latest_candle,
            "stock_name": stock_name,
        }

    # ── 스크리닝 가능 날짜 ──

    def get_screening_dates_in_range(self, start_date: str, end_date: str) -> List[str]:
        """지정된 날짜 범위 내에서 기술적 지표가 있는 날짜 목록"""
        query = f"""
            SELECT DISTINCT stck_bsop_date
            FROM {TECHNICAL_INDICATORS_TABLE}
            WHERE stck_bsop_date BETWEEN :start_date AND :end_date
            ORDER BY stck_bsop_date DESC
        """
        with self.engine.connect() as conn:
            result = conn.execute(text(query), {"start_date": start_date, "end_date": end_date}).fetchall()
        return [str(row[0]) for row in result]

    def get_available_screening_dates(self, limit: int = 30) -> List[str]:
        """기술적 지표가 있는 최근 날짜 목록"""
        query = f"""
            SELECT DISTINCT stck_bsop_date
            FROM {TECHNICAL_INDICATORS_TABLE}
            ORDER BY stck_bsop_date DESC
            LIMIT :limit
        """
        with self.engine.connect() as conn:
            result = conn.execute(text(query), {"limit": limit}).fetchall()
        return [str(row[0]) for row in result]

    def get_date_range(self):
        """데이터의 날짜 범위 반환"""
        return self.data_loader.get_date_range()

    def get_available_stocks(self, min_records: int = 200) -> List[str]:
        """충분한 데이터가 있는 종목 코드 목록"""
        return self.data_loader.get_available_stocks(min_records)
