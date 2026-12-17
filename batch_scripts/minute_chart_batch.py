"""
주식 당일 분봉 수집 배치 (KIS API: inquire-time-itemchartprice)
- TR ID: FHKST03010200
- 1회 호출당 최대 30건 반환 → 시간 역순 페이지네이션으로 전체 수집
- 09:00 ~ 15:30 전 구간 수집 (약 10~13회 호출/종목)
- tb_minute_candles 테이블에 저장

실행:
  python batch_scripts/minute_chart_batch.py
  python batch_scripts/minute_chart_batch.py --codes 005930 000660
  python batch_scripts/minute_chart_batch.py --market KOSPI
"""
import sys
import os
import time
import json
import math
import argparse
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_MINUTE_CANDLES,
    UPSERT_MINUTE_CANDLE,
    SELECT_LAST_MINUTE_CANDLE,
    SELECT_KOSPI_STOCK_CODES,
    SELECT_KOSDAQ_STOCK_CODES,
    SELECT_ALL_STOCK_CODES_FROM_INFO,
)
from batch_scripts.base_batch import BaseBatch, KIS_API_SLEEP
from common_utils.log_config import set_logging

load_dotenv()

SLACK_CHANNEL  = "자동매매"
MARKET_OPEN    = "090000"   # 장 시작
MARKET_CLOSE   = "153000"   # 장 마감
API_SLEEP      = KIS_API_SLEEP  # 호출 간격 (초) — KIS 초당 20건 제한, 안전 마진 적용 (0.2s = 5건/s)
LOG_TYPE       = "minute_chart_batch"


class MinuteChartBatch(BaseBatch):
    """주식 당일 분봉 수집 배치"""

    def __init__(self, market: str = 'ALL'):
        super().__init__()
        self.logger      = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.market      = market.upper()
        self.appkey      = os.getenv("APP_KEY")
        self.secretkey   = os.getenv("SECRET_KEY")
        api_url = os.getenv("API_URL")
        if not all([self.appkey, self.secretkey, api_url]):
            missing = [k for k, v in {"APP_KEY": self.appkey, "SECRET_KEY": self.secretkey, "API_URL": api_url}.items() if not v]
            raise EnvironmentError(f"필수 환경변수 누락: {', '.join(missing)}")
        self.token_path  = Path(__file__).parent / "access_token.json"
        self.api_url     = api_url + "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice"
        self.token_pub_url = api_url + "/oauth2/tokenP"
        self.tr_id       = "FHKST03010200"

    def _notify(self, msg: str, level: str = "info", log: bool = True, slack: bool = True):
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
        self._notify(msg, level, slack=False)

    # ── 토큰 관리 ──

    def _check_token(self):
        try:
            with open(self.token_path, "r") as f:
                token_data = json.load(f)
            from datetime import timedelta
            expired_str  = token_data["access_token_token_expired"]
            expired_date = datetime.strptime(expired_str, '%Y-%m-%d %H:%M:%S')
            if expired_date < datetime.now() + timedelta(minutes=30):
                self._log(f"토큰 만료 임박, 재발급")
                self._pub_token()
        except Exception:
            self._pub_token()

    def _get_access_token(self) -> str:
        if not self.token_path.exists():
            self._pub_token()
        with open(self.token_path, "r") as f:
            return json.load(f)["access_token"]

    def _pub_token(self):
        self._log("토큰 신규 발급")
        body = {
            "grant_type": "client_credentials",
            "appkey":     self.appkey,
            "appsecret":  self.secretkey,
        }
        resp = requests.post(self.token_pub_url, json=body)
        if resp.status_code == 200:
            with open(self.token_path, "w") as f:
                json.dump(resp.json(), f)
            self._log("토큰 발급 완료")
        else:
            self._notify(f"토큰 발급 실패: HTTP {resp.status_code}", "error")

    # ── 시간 유틸 ──

    @staticmethod
    def _prev_minute(time_str: str) -> str | None:
        """HHMMSS 에서 1분 뺀 시간 반환 (09:00 이전이면 None)"""
        h = int(time_str[:2])
        m = int(time_str[2:4])
        total = h * 60 + m - 1
        if total < 9 * 60:   # 09:00 이전
            return None
        return f"{total // 60:02d}{total % 60:02d}00"

    # ── DB 조회 ──

    def _get_stock_codes(self) -> list:
        try:
            with self.engine.connect() as conn:
                if self.market == 'KOSPI':
                    result = conn.execute(text(SELECT_KOSPI_STOCK_CODES))
                    return [{'short_code': r[0], 'korean_name': r[1], 'market': 'KOSPI'} for r in result.fetchall()]
                elif self.market == 'KOSDAQ':
                    result = conn.execute(text(SELECT_KOSDAQ_STOCK_CODES))
                    return [{'short_code': r[0], 'korean_name': r[1], 'market': 'KOSDAQ'} for r in result.fetchall()]
                else:
                    result = conn.execute(text(SELECT_ALL_STOCK_CODES_FROM_INFO))
                    return [{'short_code': r[0], 'korean_name': r[1], 'market': r[2]} for r in result.fetchall()]
        except Exception as e:
            self._notify(f"종목코드 조회 실패: {e}", "error")
            return []

    def _get_last_candle_time(self, short_code: str, trade_date: str) -> str | None:
        """당일 마지막 수집 시간 조회 (증분용)"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(SELECT_LAST_MINUTE_CANDLE),
                    {'short_code': short_code, 'trade_date': trade_date}
                )
                row = result.fetchone()
                return row[0] if row else None
        except Exception:
            return None

    # ── API 호출 ──

    def _fetch(self, short_code: str, input_hour: str) -> dict | None:
        """
        분봉 API 단건 호출

        Args:
            short_code : 종목코드 (6자리)
            input_hour : 조회 기준시간 (HHMMSS)
        """
        self._check_token()
        header = {
            "Content-Type": "application/json",
            "appkey":       self.appkey,
            "appsecret":    self.secretkey,
            "tr_id":        self.tr_id,
            "authorization": f"Bearer {self._get_access_token()}",
            "custtype":     "P",
        }
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD":         short_code,
            "FID_INPUT_HOUR_1":       input_hour,
            "FID_PW_DATA_INCU_YN":    "Y",
            "FID_ETC_CLS_CODE":       "",
        }
        time.sleep(API_SLEEP)
        try:
            resp = requests.get(self.api_url, headers=header, params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            self._log(f"[{short_code}] API 오류 HTTP {resp.status_code}: {resp.text[:200]}", "error")
            return None
        except Exception as e:
            self._log(f"[{short_code}] 요청 예외: {e}", "error")
            return None

    # ── 데이터 변환 ──

    @staticmethod
    def _sanitize(v):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return None
        if isinstance(v, str) and v.strip() == "":
            return None
        return v

    def _to_records(self, short_code: str, output2: list) -> list:
        """KIS 응답 → DB 레코드.

        **종가는 `stck_prpr` 다.** 칼럼 이름이 `stck_clpr` 이라 예전 코드가
        응답에서도 `stck_clpr` 을 찾았는데, KIS 분봉은 당일(FHKST03010200)·
        일별(FHKST03010230) 둘 다 `stck_prpr`(현재가)로 준다. 그래서 적재된
        1.41억 행의 종가가 전부 NULL 이었다 — 시가·고가·저가만 있고 종가가 없는
        캔들이다. 쓰는 곳이 거래량뿐이라 드러나지 않았다.
        `acml_vol`·`prdy_vrss*` 는 분봉 응답에 아예 없다(NULL 이 정상).
        """
        s = self._sanitize
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        records = []
        for d in output2:
            records.append({
                "short_code":     short_code,
                "stck_bsop_date": s(d.get("stck_bsop_date")),
                "stck_cntg_hour": s(d.get("stck_cntg_hour")),
                "stck_oprc":      s(d.get("stck_oprc")),
                "stck_hgpr":      s(d.get("stck_hgpr")),
                "stck_lwpr":      s(d.get("stck_lwpr")),
                "stck_clpr":      s(d.get("stck_prpr")) or s(d.get("stck_clpr")),
                "cntg_vol":       s(d.get("cntg_vol")),
                "acml_vol":       s(d.get("acml_vol")),
                "acml_tr_pbmn":   s(d.get("acml_tr_pbmn")),
                "prdy_vrss_sign": s(d.get("prdy_vrss_sign")),
                "prdy_vrss":      s(d.get("prdy_vrss")),
                "created_at":     now,
            })
        return records

    # ── DB 저장 ──

    def _save(self, records: list, short_code: str):
        if not records:
            return
        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_MINUTE_CANDLES))
                conn.execute(text(UPSERT_MINUTE_CANDLE), records)
        except Exception as e:
            self._log(f"[{short_code}] 저장 실패: {e}", "error")
            raise

    # ── 종목 1건 수집 ──

    def _collect_stock(self, short_code: str, korean_name: str) -> int:
        """
        단일 종목 당일 분봉 전체 수집 (역순 페이지네이션)

        Returns:
            저장된 레코드 수
        """
        today_str = datetime.now().strftime("%Y%m%d")

        # 증분: 이미 수집된 마지막 시간 확인
        last_time = self._get_last_candle_time(short_code, today_str)
        if last_time and last_time >= MARKET_CLOSE:
            self._log(f"[{korean_name}({short_code})] 이미 전체 수집 완료 ({last_time}) - 스킵")
            return 0

        cursor     = MARKET_CLOSE
        total_saved = 0
        call_count  = 0
        seen_times  = set()

        self._log(f"[{korean_name}({short_code})] 분봉 수집 시작 (기준시간: {cursor})")

        while cursor is not None:
            data = self._fetch(short_code, cursor)
            call_count += 1

            if data is None:
                self._log(f"[{short_code}] API 응답 없음 - 수집 중단", "warning")
                break

            output2 = data.get("output2") or []
            if not output2:
                self._log(f"[{short_code}] output2 빈 배열 - 수집 완료")
                break

            # 중복 제거 및 시간 범위 필터 (09:00 이전 제외)
            new_records = []
            earliest_time = cursor
            for d in output2:
                t = d.get("stck_cntg_hour", "")
                if t < MARKET_OPEN:
                    continue
                if t in seen_times:
                    continue
                seen_times.add(t)
                new_records.append(d)
                if t < earliest_time:
                    earliest_time = t

            if new_records:
                records = self._to_records(short_code, new_records)
                self._save(records, short_code)
                total_saved += len(records)
                self._log(f"[{short_code}] {len(records)}건 저장 (cursor: {cursor})")

            # 다음 페이지: 가장 이른 시간 - 1분
            next_cursor = self._prev_minute(earliest_time)
            if next_cursor is None or earliest_time <= MARKET_OPEN:
                break
            # 무한루프 방지: cursor가 줄지 않으면 종료
            if next_cursor >= cursor:
                break
            cursor = next_cursor

        self._log(
            f"[{korean_name}({short_code})] 완료 | API {call_count}회 | 저장 {total_saved}건"
        )
        return total_saved

    # ── 메인 ──

    def start(self, stock_codes: list = None):
        """
        Args:
            stock_codes: [{'short_code': str, 'korean_name': str}, ...] 또는 ['005930', ...] (None이면 전체)
        """
        start_time = datetime.now()
        self._notify(
            f"======== 분봉 수집 배치 시작 ========\n"
            f"  시장: {self.market} | {start_time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

        if stock_codes is None:
            stocks = self._get_stock_codes()
        elif stock_codes and isinstance(stock_codes[0], str):
            stocks = [{'short_code': c, 'korean_name': c, 'market': ''} for c in stock_codes]
        else:
            stocks = stock_codes

        total = len(stocks)
        if total == 0:
            self._notify("처리할 종목 없음")
            return

        self._log(f"처리 대상: {total}건")

        success_count = 0
        fail_count    = 0
        total_records = 0

        for i, stock in enumerate(stocks, 1):
            short_code  = stock['short_code']
            korean_name = stock.get('korean_name', short_code)
            self._log(f"[{i}/{total}] {korean_name}({short_code})")

            try:
                saved = self._collect_stock(short_code, korean_name)
                total_records += saved
                success_count += 1
            except Exception as e:
                fail_count += 1
                self._log(f"[{short_code}] 처리 예외: {e}", "error")

        elapsed = datetime.now() - start_time
        self._notify(
            f"======== 분봉 수집 배치 완료 ========\n"
            f"  성공: {success_count}건 | 실패: {fail_count}건\n"
            f"  총 저장: {total_records}건 | 소요: {elapsed}"
        )


def main():
    parser = argparse.ArgumentParser(description='주식 당일 분봉 수집 배치')
    parser.add_argument('--market', choices=['KOSPI', 'KOSDAQ', 'ALL'], default='ALL',
                        help='수집 시장 (기본: ALL)')
    parser.add_argument('--codes', nargs='+', help='종목코드 직접 지정 (예: 005930 000660)')
    args = parser.parse_args()

    batch = MinuteChartBatch(market=args.market)
    batch.start(stock_codes=args.codes)


if __name__ == "__main__":
    main()
