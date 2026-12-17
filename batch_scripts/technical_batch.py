"""
기술적 지표 및 캔들 패턴 계산 배치
- tb_kospi_stock_info, tb_kosdaq_stock_info 테이블에서 종목코드 조회
- daily_stock_prices 테이블에서 일봉 데이터 조회
- 기술적 지표 계산 후 tb_technical_indicators에 저장
- 캔들 패턴 인식 후 tb_candle_patterns에 저장
"""
import sys
import os
import time
import traceback
from datetime import datetime, timedelta

import pandas as pd
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_TECHNICAL_INDICATORS, UPSERT_TECHNICAL_INDICATORS,
    CREATE_CANDLE_PATTERNS, UPSERT_CANDLE_PATTERNS,
    SELECT_STOCK_PRICES_FOR_ANALYSIS,
    SELECT_ALL_STOCK_CODES_FROM_INFO, SELECT_KOSPI_STOCK_CODES, SELECT_KOSDAQ_STOCK_CODES,
    SELECT_LAST_INDICATOR_DATE, SELECT_LAST_PATTERN_DATE,
)
from batch_scripts.base_batch import BaseBatch
from batch_scripts.technical_indicators import TechnicalIndicators
from batch_scripts.candle_patterns import CandlePatterns
from common_utils.log_config import set_logging

SLACK_CHANNEL = "자동매매"
MIN_DATA_DAYS = 224  # 최소 필요 데이터 일수 (224일 이동평균 계산용)
PROGRESS_INTERVAL = 50  # 진행 상황 슬랙 알림 간격
LOG_TYPE = "technical_batch"  # 별도 로그 파일


class TechnicalBatch(BaseBatch):
    """기술적 지표 및 캔들 패턴 배치"""

    def __init__(self, incremental: bool = True, market: str = 'ALL'):
        """
        Args:
            incremental: True면 마지막 계산일 이후만 계산, False면 전체 재계산
            market: 'KOSPI', 'KOSDAQ', 'ALL' (기본: 전체)
        """
        super().__init__()
        # 별도 로그 파일 사용
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.incremental = incremental
        self.market = market.upper()

        # 중요 패턴 발견 종목 저장
        self.important_signals = {
            'cloud_breakout_up': [],      # 구름대 상향 돌파
            'cloud_breakout_down': [],    # 구름대 하향 돌파
            'sangyaku_bullish': [],       # 삼역호전
            'sangyaku_bearish': [],       # 삼역역전
            'below_sma60_above_cloud': [],# 60일선 아래 구름대 위
            'ma224_breakout': [],         # 224일선 신선한 돌파
            'morning_star': [],           # 샛별
            'evening_star': [],           # 저녁별
            'strong_buy': [],             # 강한 매수 신호
            'strong_sell': [],            # 강한 매도 신호
        }

    def _notify(self, msg: str, level: str = "info", log: bool = True, slack: bool = True):
        """로깅 및 슬랙 알림 (파라미터로 제어)"""
        if log:
            getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception as e:
                if log:
                    self.logger.warning(f"슬랙 전송 실패: {e}")
            time.sleep(0.3)

    def _log(self, msg: str, level: str = "info"):
        """로깅만 (슬랙 X)"""
        self._notify(msg, level, slack=False)

    def _notify_error(self, msg: str, error: Exception = None, log: bool = True, slack: bool = True):
        """에러 알림 (상세 정보 포함)"""
        error_msg = f"[ERROR] {msg}"
        if error:
            error_msg += f"\n  → {type(error).__name__}: {str(error)[:200]}"
        if log:
            self.logger.error(error_msg, exc_info=error is not None)
        if slack:
            try:
                slack_send_msg(error_msg, SLACK_CHANNEL)
            except Exception:
                pass

    # ── DB 조회 ──

    def _get_all_stock_codes(self) -> list:
        """
        종목코드 조회 (tb_kospi_stock_info, tb_kosdaq_stock_info 테이블에서)
        Returns: list of dict {'short_code': str, 'korean_name': str, 'market': str}
        """
        self._log(f"종목코드 조회 시작 (market: {self.market})")

        try:
            with self.engine.connect() as conn:
                if self.market == 'KOSPI':
                    result = conn.execute(text(SELECT_KOSPI_STOCK_CODES))
                    rows = result.fetchall()
                    stocks = [{'short_code': row[0], 'korean_name': row[1], 'market': 'KOSPI'} for row in rows]
                elif self.market == 'KOSDAQ':
                    result = conn.execute(text(SELECT_KOSDAQ_STOCK_CODES))
                    rows = result.fetchall()
                    stocks = [{'short_code': row[0], 'korean_name': row[1], 'market': 'KOSDAQ'} for row in rows]
                else:  # ALL
                    result = conn.execute(text(SELECT_ALL_STOCK_CODES_FROM_INFO))
                    rows = result.fetchall()
                    stocks = [{'short_code': row[0], 'korean_name': row[1], 'market': row[2]} for row in rows]

                self._log(f"종목코드 {len(stocks)}건 조회 완료")
                return stocks
        except Exception as e:
            self._notify_error(f"종목코드 조회 실패", e)
            return []

    def _get_stock_prices(self, short_code: str) -> pd.DataFrame:
        """종목별 일봉 데이터 조회"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_STOCK_PRICES_FOR_ANALYSIS),
                    {"short_code": short_code}
                )
                rows = result.fetchall()
                if not rows:
                    return pd.DataFrame()

                df = pd.DataFrame(rows, columns=['date', 'open', 'high', 'low', 'close', 'volume'])
                # 숫자형으로 변환
                for col in ['open', 'high', 'low', 'close', 'volume']:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                return df
        except Exception as e:
            self._log(f"[{short_code}] 일봉 데이터 조회 실패: {e}", "error")
            return pd.DataFrame()

    def _get_first_calculated_date(self, short_code: str):
        """이 종목 지표의 **가장 오래된** 날짜.

        증분 로직이 마지막 계산일만 보면 **과거로 채워진 데이터를 영영 못 본다.**
        실제로 그랬다: 9/11 하루치 가격만 있을 때 지표를 만들어 뒀더니
        last_date=9/11 이 됐고, 그 뒤 과거 600일을 백필했는데도
        "새로운 데이터 없음" 으로 4,315종목을 건너뛰며 "성공" 을 보고했다.
        """
        try:
            with self.engine.connect() as conn:
                return conn.execute(text(
                    "SELECT MIN(stck_bsop_date) FROM tb_technical_indicators "
                    "WHERE short_code = :c"
                ), {"c": short_code}).scalar()
        except Exception:
            return None

    def _get_last_calculated_date(self, short_code: str, table_type: str = 'indicator') -> datetime:
        """마지막 계산일 조회"""
        try:
            query = SELECT_LAST_INDICATOR_DATE if table_type == 'indicator' else SELECT_LAST_PATTERN_DATE
            with self.engine.connect() as conn:
                result = conn.execute(text(query), {"short_code": short_code})
                row = result.fetchone()
                if row and row[0]:
                    return row[0]
                return None
        except Exception as e:
            # 테이블이 없는 경우 None 반환 (첫 실행 시)
            if "doesn't exist" in str(e):
                return None
            self._log(f"[{short_code}] 마지막 계산일 조회 실패: {e}", "error")
            return None

    def _init_tables(self):
        """테이블 초기화 (없으면 생성)"""
        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_TECHNICAL_INDICATORS))
                conn.execute(text(CREATE_CANDLE_PATTERNS))
            self._log("테이블 초기화 완료")
        except Exception as e:
            self._notify_error("테이블 초기화 실패", e)

    # ── DB 저장 ──

    def _save_indicators(self, records: list, short_code: str):
        """기술적 지표 저장"""
        if not records:
            return

        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_TECHNICAL_INDICATORS))
                conn.execute(text(UPSERT_TECHNICAL_INDICATORS), records)
            self._log(f"[{short_code}] 기술적 지표 {len(records)}건 저장 완료")
        except Exception as e:
            self._log(f"[{short_code}] 기술적 지표 저장 실패: {e}", "error")
            raise

    def _save_patterns(self, records: list, short_code: str):
        """캔들 패턴 저장"""
        if not records:
            return

        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_CANDLE_PATTERNS))
                conn.execute(text(UPSERT_CANDLE_PATTERNS), records)
            self._log(f"[{short_code}] 캔들 패턴 {len(records)}건 저장 완료")
        except Exception as e:
            self._log(f"[{short_code}] 캔들 패턴 저장 실패: {e}", "error")
            raise

    # ── 중요 패턴 체크 ──

    def _check_important_patterns(self, indicator_records: list, pattern_records: list,
                                   short_code: str, korean_name: str):
        """중요 패턴 발견 시 저장 (마지막 날짜 기준)"""
        display_name = f"{korean_name}({short_code})" if korean_name else short_code

        # 가장 최근 날짜 데이터만 체크
        if indicator_records:
            latest = indicator_records[-1]

            if latest.get('cloud_breakout_up') == 1:
                self.important_signals['cloud_breakout_up'].append(display_name)
            if latest.get('cloud_breakout_down') == 1:
                self.important_signals['cloud_breakout_down'].append(display_name)
            if latest.get('sangyaku_bullish') == 1:
                self.important_signals['sangyaku_bullish'].append(display_name)
            if latest.get('sangyaku_bearish') == 1:
                self.important_signals['sangyaku_bearish'].append(display_name)
            if latest.get('below_sma60_above_cloud') == 1:
                self.important_signals['below_sma60_above_cloud'].append(display_name)
            if latest.get('ma224_breakout') == 1:
                self.important_signals['ma224_breakout'].append(display_name)
            if latest.get('complex_signal') == 'STRONG_BUY':
                self.important_signals['strong_buy'].append(display_name)
            if latest.get('complex_signal') == 'STRONG_SELL':
                self.important_signals['strong_sell'].append(display_name)

        if pattern_records:
            latest = pattern_records[-1]

            if latest.get('is_morning_star') == 1:
                self.important_signals['morning_star'].append(display_name)
            if latest.get('is_evening_star') == 1:
                self.important_signals['evening_star'].append(display_name)

    # ── 종목 1건 처리 ──

    def _process_stock(self, short_code: str, korean_name: str = '') -> dict:
        """
        종목 1건 처리
        Returns: {'indicators': int, 'patterns': int, 'error': str or None}
        """
        result = {'indicators': 0, 'patterns': 0, 'error': None}

        # 1. 일봉 데이터 조회
        df = self._get_stock_prices(short_code)
        if df.empty:
            result['error'] = '일봉 데이터 없음'
            return result

        if len(df) < MIN_DATA_DAYS:
            self._log(f"[{short_code}] 데이터 부족 ({len(df)}일 < {MIN_DATA_DAYS}일)")
            # 데이터가 부족해도 있는 만큼은 계산

        # 2. 증분 처리: 마지막 계산일 이후만 필터링
        if self.incremental:
            last_indicator_date = self._get_last_calculated_date(short_code, 'indicator')
            last_pattern_date = self._get_last_calculated_date(short_code, 'pattern')

            # 둘 중 더 오래된 날짜 기준
            if last_indicator_date and last_pattern_date:
                last_date = min(last_indicator_date, last_pattern_date)
            else:
                last_date = last_indicator_date or last_pattern_date

            # 가격이 지표보다 **더 과거까지** 있으면 증분으로는 못 따라간다.
            # (백필은 과거 방향으로 들어오는데 증분은 앞쪽만 본다)
            if last_date:
                first_ind = self._get_first_calculated_date(short_code)
                first_px = df['date'].min() if not df.empty else None
                if first_ind and first_px and first_px < first_ind:
                    self._log(
                        f"[{short_code}] 가격이 지표보다 과거({first_px} < {first_ind}) — 전체 재계산")
                    last_date = None

            if last_date:
                # 이동평균에 필요한 만큼 **거래일 수**로 거슬러 올라간다.
                #
                # 예전엔 `last_date - timedelta(days=MIN_DATA_DAYS)` 로 **캘린더 224일**을
                # 잡았는데, 그 사이 주말·공휴일이 빠져 실제로는 150여 거래일밖에 안 들어온다.
                # 224일선은 224행이 있어야 계산되므로 **sma_224 가 단 한 행도 안 나왔다**
                # (2026-01~03 전 구간 100% NULL — 그래서 ma224_breakout 신호가 영구히 0건,
                #  전략빌더의 'ma224_fresh_breakout' 조건도 영구히 거짓이었다).
                # sma_120 도 창이 짧아지면서 2026-02 83%, 2026-03 100% NULL 로 번졌고,
                # 그 여파로 ma_aligned_above_cloud(정배열) 신호가 3월에 0이 됐다.
                #
                # 날짜가 아니라 **행 개수**로 자르면 달력과 무관하게 항상 충분하다.
                past = df.index[df['date'] <= last_date]
                cut = max(0, len(past) - MIN_DATA_DAYS)
                df_filtered = df.iloc[cut:].copy()

                if df_filtered.empty:
                    return result

                # 새로 계산할 날짜만 필터링 (저장 시)
                new_dates = df_filtered[df_filtered['date'] > last_date]['date'].tolist()
                if not new_dates:
                    self._log(f"[{short_code}] 새로운 데이터 없음 (마지막: {last_date})")
                    return result
            else:
                df_filtered = df
                new_dates = None
        else:
            df_filtered = df
            new_dates = None

        indicator_records = []
        pattern_records = []

        # 3. 기술적 지표 계산
        try:
            ti = TechnicalIndicators(df_filtered)
            indicator_records = ti.to_db_records(short_code)

            # 증분 모드일 때 새 날짜만 필터링
            if new_dates:
                indicator_records = [r for r in indicator_records if r['stck_bsop_date'] in new_dates]

            if indicator_records:
                self._save_indicators(indicator_records, short_code)
                result['indicators'] = len(indicator_records)
        except Exception as e:
            self._log(f"[{short_code}] 기술적 지표 계산 오류: {e}", "warning")
            result['error'] = f'지표 계산 오류: {e}'

        # 4. 캔들 패턴 계산
        try:
            cp = CandlePatterns(df_filtered)
            pattern_records = cp.to_db_records(short_code)

            # 증분 모드일 때 새 날짜만 필터링
            if new_dates:
                pattern_records = [r for r in pattern_records if r['stck_bsop_date'] in new_dates]

            if pattern_records:
                self._save_patterns(pattern_records, short_code)
                result['patterns'] = len(pattern_records)
        except Exception as e:
            self._log(f"[{short_code}] 캔들 패턴 계산 오류: {e}", "warning")
            if not result['error']:
                result['error'] = f'패턴 계산 오류: {e}'

        # 5. 중요 패턴 체크
        if indicator_records or pattern_records:
            self._check_important_patterns(indicator_records, pattern_records, short_code, korean_name)

        return result

    # ── 결과 요약 ──

    def _generate_summary(self, success_count: int, fail_count: int, skip_count: int,
                          total_indicators: int, total_patterns: int, elapsed) -> str:
        """배치 결과 요약 생성"""
        summary = [
            f"======== 기술적 지표/캔들패턴 배치 완료 ========",
            f"",
            f"[처리 결과]",
            f"  • 성공: {success_count}건",
            f"  • 실패: {fail_count}건",
            f"  • 스킵: {skip_count}건",
            f"  • 저장: 지표 {total_indicators}건, 패턴 {total_patterns}건",
            f"  • 소요시간: {elapsed}",
        ]

        # 중요 신호 요약
        has_important = False
        for key, stocks in self.important_signals.items():
            if stocks:
                has_important = True
                break

        if has_important:
            summary.append("")
            summary.append("[중요 패턴 발견]")

            if self.important_signals['strong_buy']:
                summary.append(f"  🔥 강한 매수: {', '.join(self.important_signals['strong_buy'][:10])}")
                if len(self.important_signals['strong_buy']) > 10:
                    summary.append(f"      외 {len(self.important_signals['strong_buy']) - 10}건")

            if self.important_signals['cloud_breakout_up']:
                summary.append(f"  📈 구름대 상향돌파: {', '.join(self.important_signals['cloud_breakout_up'][:10])}")
                if len(self.important_signals['cloud_breakout_up']) > 10:
                    summary.append(f"      외 {len(self.important_signals['cloud_breakout_up']) - 10}건")

            if self.important_signals['sangyaku_bullish']:
                summary.append(f"  ⭐ 삼역호전: {', '.join(self.important_signals['sangyaku_bullish'][:10])}")

            if self.important_signals['below_sma60_above_cloud']:
                cnt = len(self.important_signals['below_sma60_above_cloud'])
                summary.append(f"  📊 60일선↓ 구름대↑: {cnt}건")

            if self.important_signals['ma224_breakout']:
                summary.append(f"  🚀 224일선 돌파: {', '.join(self.important_signals['ma224_breakout'][:10])}")
                if len(self.important_signals['ma224_breakout']) > 10:
                    summary.append(f"      외 {len(self.important_signals['ma224_breakout']) - 10}건")

            if self.important_signals['morning_star']:
                summary.append(f"  🌟 샛별: {', '.join(self.important_signals['morning_star'][:10])}")

            if self.important_signals['strong_sell']:
                summary.append(f"  ⚠️ 강한 매도: {', '.join(self.important_signals['strong_sell'][:10])}")

            if self.important_signals['cloud_breakout_down']:
                summary.append(f"  📉 구름대 하향돌파: {', '.join(self.important_signals['cloud_breakout_down'][:10])}")

            if self.important_signals['evening_star']:
                summary.append(f"  🌙 저녁별: {', '.join(self.important_signals['evening_star'][:10])}")

        return "\n".join(summary)

    # ── 메인 ──

    def start(self, stock_codes: list = None):
        """
        배치 실행
        Args:
            stock_codes: 처리할 종목코드 리스트 (None이면 전체)
                         리스트 형태: [{'short_code': str, 'korean_name': str, 'market': str}, ...]
                         또는 단순 리스트: ['005930', '000660', ...]
        """
        start_time = datetime.now()
        mode = "증분" if self.incremental else "전체"

        self._notify(
            f"======== 기술적 지표/캔들패턴 배치 시작 ========\n"
            f"  • 모드: {mode}\n"
            f"  • 시장: {self.market}\n"
            f"  • 시작: {start_time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

        # 테이블 초기화 (없으면 생성)
        self._init_tables()

        # 종목코드 조회
        if stock_codes is None:
            stocks = self._get_all_stock_codes()
        else:
            # 단순 코드 리스트인 경우 dict 형태로 변환
            if stock_codes and isinstance(stock_codes[0], str):
                stocks = [{'short_code': code, 'korean_name': '', 'market': ''} for code in stock_codes]
            else:
                stocks = stock_codes

        total = len(stocks)
        if total == 0:
            self._notify("처리할 종목이 없습니다. 배치를 종료합니다.")
            return

        self._notify(f"처리 대상 종목: {total}건")

        success_count = 0
        fail_count = 0
        skip_count = 0
        total_indicators = 0
        total_patterns = 0
        error_stocks = []

        for i, stock in enumerate(stocks, 1):
            short_code = stock['short_code']
            korean_name = stock.get('korean_name', '')
            market = stock.get('market', '')

            display_name = f"{korean_name}({short_code})" if korean_name else short_code
            self._log(f"[{i}/{total}] [{market}] {display_name} 처리 시작")

            try:
                result = self._process_stock(short_code, korean_name)

                if result['error']:
                    if '일봉 데이터 없음' in result['error']:
                        skip_count += 1
                        self._log(f"[{short_code}] 일봉 데이터 없음 - 스킵")
                    else:
                        fail_count += 1
                        error_stocks.append(f"{display_name}: {result['error'][:50]}")
                        self._log(f"[{short_code}] {result['error']}", "warning")
                else:
                    success_count += 1
                    total_indicators += result['indicators']
                    total_patterns += result['patterns']

                    if result['indicators'] > 0 or result['patterns'] > 0:
                        self._log(
                            f"[{display_name}] 완료 - 지표: {result['indicators']}건, 패턴: {result['patterns']}건"
                        )
            except Exception as e:
                fail_count += 1
                error_stocks.append(f"{display_name}: {str(e)[:50]}")
                self._log(f"[{short_code}] 처리 중 예외: {e}", "error")

            # 진행 상황 슬랙 알림 (매 PROGRESS_INTERVAL 건마다)
            if i % PROGRESS_INTERVAL == 0:
                progress_pct = i / total * 100
                elapsed_so_far = datetime.now() - start_time
                self._notify(
                    f"[진행 중] {i}/{total} ({progress_pct:.1f}%)\n"
                    f"  • 성공: {success_count} / 실패: {fail_count} / 스킵: {skip_count}\n"
                    f"  • 경과: {elapsed_so_far}"
                )

        end_time = datetime.now()
        elapsed = end_time - start_time

        # 최종 결과 요약
        summary = self._generate_summary(
            success_count, fail_count, skip_count,
            total_indicators, total_patterns, elapsed
        )
        self._notify(summary)

        # 에러 발생 종목이 많으면 별도 알림
        if error_stocks and len(error_stocks) <= 20:
            error_msg = "[에러 발생 종목]\n" + "\n".join(error_stocks[:20])
            self._notify(error_msg)


def main():
    import argparse

    parser = argparse.ArgumentParser(description='기술적 지표 및 캔들 패턴 배치')
    parser.add_argument('--full', action='store_true', help='전체 재계산 (기본: 증분)')
    parser.add_argument('--market', choices=['KOSPI', 'KOSDAQ', 'ALL'], default='ALL',
                        help='처리할 시장 (기본: ALL)')
    parser.add_argument('--codes', nargs='+', help='처리할 종목코드 (기본: 전체)')
    args = parser.parse_args()

    incremental = not args.full
    batch = TechnicalBatch(incremental=incremental, market=args.market)
    batch.start(stock_codes=args.codes)


if __name__ == "__main__":
    main()
