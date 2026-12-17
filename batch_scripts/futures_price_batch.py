"""
해외선물 현재가 수집 배치
- KIS API: /uapi/overseas-futureoption/v1/quotations/inquire-price
- TR ID: HHDFC55010000
- tb_futures_info.most_traded_yn='1' 종목 대상으로 현재가 수집
- tb_futures_price 테이블에 upsert

실행:
  python batch_scripts/futures_price_batch.py
  python batch_scripts/futures_price_batch.py --codes ESMU25 NQMU25
  python batch_scripts/futures_price_batch.py --all       # most_traded 포함 전체
  python batch_scripts/futures_price_batch.py --dry-run   # DB 저장 없이 결과만 출력
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from batch_scripts.base_batch import BaseBatch, KIS_API_SLEEP
from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_FUTURES_PRICE,
    UPSERT_FUTURES_PRICE,
    SELECT_FUTURES_FOR_BATCH,
    FUTURES_TABLE,
)

load_dotenv()

SLACK_CHANNEL = "자동매매"
LOG_TYPE      = "futures_price_batch"
TR_ID         = "HHDFC55010000"
API_PATH      = "/uapi/overseas-futureoption/v1/quotations/inquire-price"


class FuturesPriceBatch(BaseBatch):
    """해외선물 현재가 수집 배치"""

    def __init__(self):
        super().__init__()
        self.logger    = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.appkey    = os.getenv("APP_KEY")
        self.secretkey = os.getenv("SECRET_KEY")
        api_url        = os.getenv("API_URL")

        if not all([self.appkey, self.secretkey, api_url]):
            missing = [k for k, v in {
                "APP_KEY": self.appkey,
                "SECRET_KEY": self.secretkey,
                "API_URL": api_url,
            }.items() if not v]
            raise EnvironmentError(f"필수 환경변수 누락: {', '.join(missing)}")

        self.api_url       = api_url + API_PATH
        self.token_pub_url = api_url + "/oauth2/tokenP"
        self.token_path    = Path(__file__).parent / "access_token.json"

    # ── 알림 ──

    def _notify(self, msg: str, level: str = "info", log: bool = True, slack: bool = True):
        if log:
            getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception:
                pass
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
                self._log("토큰 만료 임박 — 재발급")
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
        resp = requests.post(self.token_pub_url, json={
            "grant_type": "client_credentials",
            "appkey":     self.appkey,
            "appsecret":  self.secretkey,
        })
        if resp.status_code == 200:
            with open(self.token_path, "w") as f:
                json.dump(resp.json(), f)
            self._log("토큰 발급 완료")
        else:
            self._notify(f"토큰 발급 실패: HTTP {resp.status_code}", "error")

    # ── DB 조회 ──

    def _get_target_stocks(self, all_items: bool = False) -> list[dict]:
        """수집 대상 종목 조회 (기본: most_traded_yn='1')"""
        if all_items:
            sql = f"SELECT item_code, korean_name, exchange_code FROM {FUTURES_TABLE} ORDER BY exchange_code, item_code"
        else:
            sql = SELECT_FUTURES_FOR_BATCH

        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(sql))
                stocks = [
                    {"item_code": r[0], "korean_name": r[1], "exchange_code": r[2]}
                    for r in result.fetchall()
                ]
            self._log(f"수집 대상 {len(stocks)}종목 조회 완료")
            return stocks
        except Exception as e:
            self._notify(f"종목 조회 실패: {e}", "error")
            return []

    # ── API 호출 ──

    def _fetch_price(self, item_code: str) -> dict | None:
        """단건 현재가 API 호출"""
        self._check_token()
        header = {
            "Content-Type": "application/json",
            "appkey":       self.appkey,
            "appsecret":    self.secretkey,
            "tr_id":        TR_ID,
            "authorization": f"Bearer {self._get_access_token()}",
            "custtype":     "P",
        }
        params = {"SRS_CD": item_code}

        time.sleep(KIS_API_SLEEP)
        try:
            resp = requests.get(self.api_url, headers=header, params=params, timeout=10)
            if resp.status_code != 200:
                self._log(f"[{item_code}] HTTP {resp.status_code}: {resp.text[:200]}", "error")
                return None

            data = resp.json()
            if data.get("rt_cd") != "0":
                self._log(
                    f"[{item_code}] API 오류 rt_cd={data.get('rt_cd')} "
                    f"msg={data.get('msg1', '')}", "warning"
                )
                return None

            return data.get("output1")
        except Exception as e:
            self._log(f"[{item_code}] 요청 예외: {e}", "error")
            return None

    # ── 데이터 변환 ──

    @staticmethod
    def _sanitize(v):
        if v is None:
            return None
        if isinstance(v, float) and math.isnan(v):
            return None
        if isinstance(v, str) and v.strip() == "":
            return None
        return v

    @staticmethod
    def _to_decimal(v):
        """빈 문자열·None → None, 나머지 → float"""
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return None
        try:
            return float(v)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _to_int(v):
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return None
        try:
            return int(float(v))
        except (ValueError, TypeError):
            return None

    def _to_record(self, item_code: str, korean_name: str, exchange_code: str, output1: dict) -> dict:
        s  = self._sanitize
        d  = self._to_decimal
        i_ = self._to_int
        return {
            "item_code":       item_code,
            "korean_name":     korean_name,
            "exchange_code":   exchange_code,
            "proc_date":       s(output1.get("proc_date")),
            "proc_time":       s(output1.get("proc_time")),
            "open_price":      d(output1.get("open_price")),
            "high_price":      d(output1.get("high_price")),
            "low_price":       d(output1.get("low_price")),
            "last_price":      d(output1.get("last_price")),
            "prev_price":      d(output1.get("prev_price")),
            "sttl_price":      d(output1.get("sttl_price")),
            "prev_diff_flag":  s(output1.get("prev_diff_flag")),
            "prev_diff_price": d(output1.get("prev_diff_price")),
            "prev_diff_rate":  d(output1.get("prev_diff_rate")),
            "vol":             i_(output1.get("vol")),
            "last_qntt":       i_(output1.get("last_qntt")),
            "bid_price":       d(output1.get("bid_price")),
            "bid_qntt":        i_(output1.get("bid_qntt")),
            "ask_price":       d(output1.get("ask_price")),
            "ask_qntt":        i_(output1.get("ask_qntt")),
            "tot_bid_qntt":    i_(output1.get("tot_bid_qntt")),
            "tot_ask_qntt":    i_(output1.get("tot_ask_qntt")),
            "trst_mgn":        d(output1.get("trst_mgn")),
            "tick_size":       d(output1.get("tick_size")),
            "crc_cd":          s(output1.get("crc_cd")),
            "expr_date":       s(output1.get("expr_date")),
            "trd_to_date":     s(output1.get("trd_to_date")),
            "remn_cnt":        i_(output1.get("remn_cnt")),
            "open_date":       s(output1.get("open_date")),
            "open_time":       s(output1.get("open_time")),
            "close_date":      s(output1.get("close_date")),
            "close_time":      s(output1.get("close_time")),
            "sbsnsdate":       s(output1.get("sbsnsdate")),
            "collected_at":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    # ── DB 저장 ──

    def _init_table(self):
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_FUTURES_PRICE))

    def _save(self, record: dict):
        with self.engine.begin() as conn:
            conn.execute(text(UPSERT_FUTURES_PRICE), record)

    # ── 출력 ──

    def _print_record(self, record: dict):
        sign = {
            "1": "+", "2": "-", "3": "±", "4": "+", "5": "-",
        }.get(str(record.get("prev_diff_flag", "")), " ")
        self._log(
            f"  [{record['exchange_code']:<5}] {record['item_code']:<12} "
            f"{record['korean_name'] or '':20} "
            f"현재가={record.get('last_price')}  "
            f"전일대비={sign}{record.get('prev_diff_price')}({record.get('prev_diff_rate')}%)  "
            f"거래량={record.get('vol')}  만기={record.get('expr_date')}"
        )

    # ── 메인 ──

    def run(self, codes: list[str] | None = None, all_items: bool = False, dry_run: bool = False):
        """
        Args:
            codes    : 직접 지정 종목코드 리스트 (None이면 DB에서 조회)
            all_items: True면 most_traded 여부 무관 전체 조회
            dry_run  : True면 DB 저장 없이 결과만 출력
        """
        start_time = datetime.now()
        dr_str = " [DRY-RUN]" if dry_run else ""
        self._notify(
            f"======== 해외선물 현재가 수집 시작{dr_str} "
            f"{start_time.strftime('%Y-%m-%d %H:%M:%S')} ========"
        )

        # 대상 종목 결정
        if codes:
            stocks = [{"item_code": c, "korean_name": c, "exchange_code": ""} for c in codes]
        else:
            stocks = self._get_target_stocks(all_items=all_items)

        total = len(stocks)
        if total == 0:
            self._notify("수집 대상 종목이 없습니다.")
            return

        self._log(f"수집 대상: {total}종목")

        if not dry_run:
            self._init_table()

        success = 0
        failed  = 0
        skipped = 0

        self._check_token()

        for i, stock in enumerate(stocks, 1):
            item_code    = stock["item_code"]
            korean_name  = stock.get("korean_name", item_code)
            exchange_code = stock.get("exchange_code", "")

            self._log(f"[{i}/{total}] {korean_name}({item_code}) 조회 중...")

            output1 = self._fetch_price(item_code)
            if output1 is None:
                self._log(f"[{item_code}] 응답 없음 — 스킵", "warning")
                skipped += 1
                continue

            # output1이 dict가 아닌 경우(리스트) 처리
            if isinstance(output1, list):
                if not output1:
                    skipped += 1
                    continue
                output1 = output1[0]

            try:
                record = self._to_record(item_code, korean_name, exchange_code, output1)
                self._print_record(record)

                if not dry_run:
                    self._save(record)
                success += 1
            except Exception as e:
                self._log(f"[{item_code}] 저장 실패: {e}", "error")
                failed += 1

        elapsed = datetime.now() - start_time
        self._notify(
            f"======== 해외선물 현재가 수집 완료{dr_str} ========\n"
            f"  성공: {success}  스킵: {skipped}  실패: {failed}  소요: {elapsed}"
        )


# ── CLI ──

def _parse_args():
    p = argparse.ArgumentParser(
        description="해외선물 현재가 수집 배치",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python batch_scripts/futures_price_batch.py
  python batch_scripts/futures_price_batch.py --codes ESMU25 NQMU25 CLN25
  python batch_scripts/futures_price_batch.py --all
  python batch_scripts/futures_price_batch.py --dry-run
        """,
    )
    p.add_argument(
        '--codes', nargs='+', metavar='CODE',
        help='수집할 종목코드 직접 지정 (예: ESMU25 NQMU25)',
    )
    p.add_argument(
        '--all', action='store_true',
        help='most_traded_yn 무관 전체 tb_futures_info 종목 수집',
    )
    p.add_argument(
        '--dry-run', action='store_true', dest='dry_run',
        help='DB 저장 없이 API 응답만 출력',
    )
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    FuturesPriceBatch().run(
        codes    = args.codes,
        all_items = args.all,
        dry_run  = args.dry_run,
    )
