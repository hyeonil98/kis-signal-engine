"""
해외선물 분봉 수집 배치
- KIS API: /uapi/overseas-futureoption/v1/quotations/inquire-time-futurechartprice
- TR_ID   : HHDFC55020000
- 대상    : tb_futures_info.most_traded_yn='1' 종목 (또는 --codes로 직접 지정)
- 저장    : tb_futures_minute_candles UPSERT

실행:
  python batch_scripts/futures_minute_batch.py
  python batch_scripts/futures_minute_batch.py --codes ESMU25 NQMU25
  python batch_scripts/futures_minute_batch.py --unit 5        # 5분봉 (기본: 1분)
  python batch_scripts/futures_minute_batch.py --dry-run       # DB 저장 없이 출력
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
    FUTURES_TABLE,
    FUTURES_MINUTE_TABLE,
    CREATE_FUTURES_MINUTE_TABLE,
    UPSERT_FUTURES_MINUTE,
    SELECT_FUTURES_FOR_BATCH,
    SELECT_FUTURES_MINUTE_LATEST,
)

load_dotenv()

SLACK_CHANNEL = "자동매매"
LOG_TYPE      = "futures_minute_batch"

# KIS 해외선물 분봉 API
TR_ID    = "HHDFC55020000"
API_PATH = "/uapi/overseas-futureoption/v1/quotations/inquire-time-futurechartprice"

# 지원 시간단위 (분)
VALID_UNITS = {1, 3, 5, 10, 15, 30, 60}


class FuturesMinuteBatch(BaseBatch):
    """해외선물 분봉 수집 배치"""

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

    def _log(self, msg: str, level: str = "info"):
        self._notify(msg, level, slack=False)

    # ── 토큰 관리 ──

    def _check_token(self):
        try:
            with open(self.token_path, "r") as f:
                token_data = json.load(f)
            from datetime import timedelta
            expired_date = datetime.strptime(
                token_data["access_token_token_expired"], "%Y-%m-%d %H:%M:%S"
            )
            if expired_date < datetime.now() + timedelta(minutes=30):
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

    def _get_target_stocks(self) -> list[dict]:
        with self.engine.connect() as conn:
            rows = conn.execute(text(SELECT_FUTURES_FOR_BATCH)).fetchall()
        return [{"item_code": r[0], "korean_name": r[1], "exchange_code": r[2]} for r in rows]

    def _get_latest_time(self, item_code: str) -> tuple[str, str] | None:
        """DB에 저장된 마지막 (trade_date, trade_time) 반환"""
        with self.engine.connect() as conn:
            row = conn.execute(
                text(SELECT_FUTURES_MINUTE_LATEST),
                {"item_code": item_code},
            ).fetchone()
        return (row[0], row[1]) if row else None

    # ── API 호출 ──

    def _fetch_chart(
        self,
        item_code: str,
        unit: int,
        end_time: str = "",
    ) -> list[dict] | None:
        """
        단일 API 호출 — 최대 30건 반환
        Args:
            end_time: 조회 기준 시간 HHmmss (빈 문자열 = 현재)
        """
        self._check_token()
        header = {
            "Content-Type":  "application/json",
            "appkey":        self.appkey,
            "appsecret":     self.secretkey,
            "tr_id":         TR_ID,
            "authorization": f"Bearer {self._get_access_token()}",
            "custtype":      "P",
        }
        params = {
            "SRS_CD":   item_code,           # 종목코드
            "UNIT_CD":  str(unit),           # 시간단위(분)
            "END_TIME": end_time,            # 조회기준시간 (빈문자: 현재)
        }

        time.sleep(KIS_API_SLEEP)
        try:
            resp = requests.get(self.api_url, headers=header, params=params, timeout=15)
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
            return data.get("output2") or []
        except Exception as e:
            self._log(f"[{item_code}] 요청 예외: {e}", "error")
            return None

    # ── 데이터 변환 ──

    @staticmethod
    def _to_decimal(v) -> float | None:
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return None
        try:
            return float(v)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _to_int(v) -> int | None:
        if v is None or (isinstance(v, str) and v.strip() == ""):
            return None
        try:
            return int(float(v))
        except (ValueError, TypeError):
            return None

    def _to_record(self, item_code: str, bar: dict) -> dict | None:
        # API 응답 필드: stck_bsop_date(날짜), stck_cntg_hour(시간)
        # open/high/low/close: ovrs_futs_oprc/hgpr/lwpr/prpr
        date_ = bar.get("stck_bsop_date", "").strip()
        time_ = bar.get("stck_cntg_hour", "").strip()
        if not date_ or not time_:
            return None
        return {
            "item_code":   item_code,
            "trade_date":  date_,
            "trade_time":  time_,
            "open_price":  self._to_decimal(bar.get("ovrs_futs_oprc")),
            "high_price":  self._to_decimal(bar.get("ovrs_futs_hgpr")),
            "low_price":   self._to_decimal(bar.get("ovrs_futs_lwpr")),
            "close_price": self._to_decimal(bar.get("ovrs_futs_prpr")),
            "volume":      self._to_int(bar.get("cntg_vol")),
            "acml_volume": self._to_int(bar.get("acml_vol")),
            "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    # ── DB 저장 ──

    def _init_table(self):
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_FUTURES_MINUTE_TABLE))

    def _save(self, records: list[dict]) -> int:
        if not records:
            return 0
        with self.engine.begin() as conn:
            for rec in records:
                conn.execute(text(UPSERT_FUTURES_MINUTE), rec)
        return len(records)

    # ── 단일 종목 처리 ──

    def _run_one(self, item_code: str, unit: int, dry_run: bool) -> int:
        """분봉 조회 + 저장. 반환값 = 저장(또는 조회)한 건수"""
        bars = self._fetch_chart(item_code, unit)
        if bars is None:
            return 0

        records = []
        for bar in bars:
            rec = self._to_record(item_code, bar)
            if rec:
                records.append(rec)

        if not records:
            return 0

        latest = records[0]
        self._log(
            f"  [{item_code}] {len(records)}건 | "
            f"최신={latest['trade_date']} {latest['trade_time']} "
            f"close={latest.get('close_price')}"
        )

        if dry_run:
            return len(records)

        return self._save(records)

    # ── 메인 ──

    def run(
        self,
        codes: list[str] | None = None,
        unit: int = 1,
        dry_run: bool = False,
    ):
        """
        Args:
            codes  : 직접 지정 종목코드 리스트 (None이면 most_traded=1 종목)
            unit   : 분봉 단위 (1/3/5/10/15/30/60분)
            dry_run: True면 DB 저장 없이 결과만 출력
        """
        if unit not in VALID_UNITS:
            raise ValueError(f"unit은 {VALID_UNITS} 중 하나여야 합니다 (입력: {unit})")

        dr_str = " [DRY-RUN]" if dry_run else ""
        self._notify(
            f"======== 해외선물 {unit}분봉 수집 시작{dr_str} "
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ========"
        )

        if codes:
            stocks = [{"item_code": c, "korean_name": c, "exchange_code": ""} for c in codes]
        else:
            stocks = self._get_target_stocks()

        total = len(stocks)
        if total == 0:
            self._notify("수집 대상 종목이 없습니다.")
            return

        self._log(f"대상: {total}종목 ({unit}분봉)")

        if not dry_run:
            self._init_table()

        total_saved = 0
        self._check_token()

        for i, stock in enumerate(stocks, 1):
            item_code = stock["item_code"]
            name      = stock.get("korean_name", item_code)
            self._log(f"[{i}/{total}] {name}({item_code})")
            saved = self._run_one(item_code, unit, dry_run)
            total_saved += saved

        elapsed = datetime.now()
        self._notify(
            f"======== 해외선물 {unit}분봉 수집 완료{dr_str} ========\n"
            f"  종목={total}  저장건수={total_saved}"
        )


# ── CLI ──

def _parse_args():
    p = argparse.ArgumentParser(
        description="해외선물 분봉 수집 배치",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python batch_scripts/futures_minute_batch.py
  python batch_scripts/futures_minute_batch.py --codes ESMU25 NQMU25
  python batch_scripts/futures_minute_batch.py --unit 5
  python batch_scripts/futures_minute_batch.py --dry-run
        """,
    )
    p.add_argument('--codes', nargs='+', metavar='CODE', help='종목코드 직접 지정')
    p.add_argument('--unit',  type=int, default=1,
                   help=f'분봉 단위 — {sorted(VALID_UNITS)} 중 선택 (기본: 1)')
    p.add_argument('--dry-run', action='store_true', dest='dry_run',
                   help='DB 저장 없이 API 응답만 출력')
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    FuturesMinuteBatch().run(
        codes   = args.codes,
        unit    = args.unit,
        dry_run = args.dry_run,
    )
