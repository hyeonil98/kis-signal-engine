import sys
import time
import math
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    UPSERT_DAILY_STOCK, UPSERT_DAILY_STOCK_PRICES,
    CREATE_DAILY_STOCK, CREATE_DAILY_STOCK_PRICES,
    SELECT_LAST_COLLECT_SHORT_CODE, SELECT_UNCOLLECTED_STOCKS,
    UPDATE_COLLECTED_STOCK,
)
from batch_scripts.base_batch import BaseBatch, KIS_API_SLEEP

load_dotenv()

SLACK_CHANNEL = "자동매매"
# 지표(224일 이동평균)에 필요한 최소 행 수. 이보다 적으면 역방향으로 다시 채운다.
MIN_HISTORY_ROWS = 250
FETCH_DAYS = 99


class DailyStockBatch(BaseBatch):
    def __init__(self):
        super().__init__()
        self.appkey = os.getenv("APP_KEY")
        self.secretkey = os.getenv("SECRET_KEY")
        api_url = os.getenv("API_URL")
        if not all([self.appkey, self.secretkey, api_url]):
            missing = [k for k, v in {"APP_KEY": self.appkey, "SECRET_KEY": self.secretkey, "API_URL": api_url}.items() if not v]
            raise EnvironmentError(f"필수 환경변수 누락: {', '.join(missing)}")
        self.token_path = Path(__file__).parent / "access_token.json"
        # 신규 종목을 역방향으로 긁을 때 **얼마나 과거까지** 갈지 (일수). None 이면 상장일까지.
        #
        # 전 이력을 긁으면 종목당 API 를 30~40번 부른다(10년치 ÷ 99일). 4,000종목이면
        # 17시간이다. 정작 지표는 224거래일(≈1년)이면 계산되므로, 처음 채울 때는
        # 상한을 두고 나중에 여유 있을 때 늘리는 편이 낫다.
        self.max_back_days = None
        # 테이블 생성은 **배치 시작에 한 번**만 한다.
        # 예전엔 종목마다(_save_output1/2 마다) `CREATE TABLE IF NOT EXISTS` 를 날렸다.
        # 수천 번의 DDL 이 메타데이터 락을 잡아, 같은 시간에 도는 웹 API 하나가
        # 110초씩 걸렸다(2026-09-12 실측). 결과는 같은데 값만 비싸다.
        self._tables_ready = False
        self.api_url = api_url + "/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
        self.token_pub_url = api_url + "/oauth2/tokenP"
        self.tr_id = "FHKST03010100"

    def _notify(self, msg: str, level: str = "info", log: bool = True, slack: bool = True):
        if log:
            getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception as e:
                if log:
                    self.logger.warning(f"슬랙 전송 실패: {e}")
            time.sleep(1)

    # ── 토큰 관리 ──

    def _check_token(self):
        try:
            with open(self.token_path, "r") as f:
                token_data = json.load(f)
            expired_str = token_data["access_token_token_expired"]
            expired_date = datetime.strptime(expired_str, '%Y-%m-%d %H:%M:%S')
            if expired_date < datetime.now() + timedelta(minutes=30):
                self._notify(f"토큰 만료 임박 ({expired_str}), 재발급")
                self._pub_token()
            else:
                self.logger.info(f"토큰 유효 (만료: {expired_str})")
        except Exception as e:
            self.logger.error(f"토큰 확인 오류: {e}")
            self._pub_token()

    def _get_access_token(self):
        if not self.token_path.exists():
            self._pub_token()
        with open(self.token_path, "r") as f:
            return json.load(f)["access_token"]

    def _pub_token(self):
        self.logger.info("토큰 신규 발급 요청")
        body = {
            "grant_type": "client_credentials",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
        }
        response = requests.post(url=self.token_pub_url, json=body)
        if response.status_code == 200:
            with open(self.token_path, "w") as f:
                json.dump(response.json(), f)
            self.logger.info("토큰 발급 완료, 파일 저장 성공")
        else:
            self._notify(f"토큰 발급 실패: HTTP {response.status_code} - {response.text}", "error")

    # ── DB 조회 ──

    def _get_uncollected_stocks(self):
        self.logger.info("미수집 종목 조회 시작")
        try:
            with self.engine.connect() as conn:
                # 날짜는 **앱 기준(KST)** 으로 넘긴다. DB 의 CURDATE() 는 UTC 라
                # 자정~오전 9시 사이에 0건이 된다 (db_info 의 주석 참고).
                result = conn.execute(text(SELECT_UNCOLLECTED_STOCKS),
                                      {"target_date": datetime.now().date()})
                rows = result.fetchall()
                stocks = [{"idx": r[0], "short_code": r[1], "korean_name": r[2], "stock_types": r[3]} for r in rows]
                self.logger.info(f"미수집 종목 {len(stocks)}건 조회 완료")
                return stocks
        except Exception as e:
            self._notify(f"미수집 종목 조회 실패: {e}", "error")
            return []

    def _history_span(self, short_code: str):
        """이 종목의 (일봉 행 수, 가장 오래된 거래일)."""
        try:
            with self.engine.connect() as conn:
                row = conn.execute(text(
                    "SELECT COUNT(*), MIN(stck_bsop_date) "
                    "FROM daily_stock_prices WHERE short_code = :c"
                ), {"c": short_code}).fetchone()
            return int(row[0] or 0), row[1]
        except Exception as e:
            self.logger.warning(f"[{short_code}] 이력 조회 실패: {e}")
            return 0, None

    def _get_last_collected_date(self, short_code: str):
        self.logger.info(f"[{short_code}] 마지막 수집일 조회")
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(SELECT_LAST_COLLECT_SHORT_CODE), {"short_code": short_code})
                rows = result.fetchall()
                if not rows:
                    self.logger.info(f"[{short_code}] 수집 이력 없음 (신규 종목)")
                    return None
                last_date = rows[0][1]
                if last_date is None:
                    self.logger.info(f"[{short_code}] 수집 이력 없음 (날짜 NULL)")
                    return None
                if isinstance(last_date, str):
                    last_date = datetime.strptime(last_date, '%Y-%m-%d').date()
                self.logger.info(f"[{short_code}] 마지막 수집일: {last_date}")
                return last_date
        except Exception as e:
            self._notify(f"[{short_code}] 마지막 수집일 조회 실패: {e}", "error")
            return None

    def _mark_collected(self, idx: int):
        self.logger.info(f"[idx={idx}] 수집 완료 플래그 갱신")
        with self.engine.begin() as conn:
            conn.execute(text(UPDATE_COLLECTED_STOCK), {"idx": idx})

    # ── API 호출 ──

    def _fetch_chart_data(self, short_code: str, date_from: str, date_to: str):
        self.logger.info(f"[{short_code}] API 호출: {date_from} ~ {date_to}")
        access_token = self._get_access_token()
        header = {
            "Content-Type": "application/json",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
            "tr_id": self.tr_id,
            "authorization": f"Bearer {access_token}",
            "custtype": "P",
        }
        params = {
            "FID_COND_MRKT_DIV_CODE": "UN",
            "FID_INPUT_ISCD": short_code,
            "FID_INPUT_DATE_1": date_from,
            "FID_INPUT_DATE_2": date_to,
            "FID_PERIOD_DIV_CODE": "D",
            "FID_ORG_ADJ_PRC": "1",
        }
        time.sleep(KIS_API_SLEEP)
        response = requests.get(self.api_url, headers=header, params=params)
        if response.status_code == 200:
            data = response.json()
            # KIS는 200이어도 rt_cd="1"이면 실패
            if data.get("rt_cd") != "0":
                msg_cd  = data.get("msg_cd", "")
                msg1    = data.get("msg1", "")
                self.logger.error(
                    f"[{short_code}] API 논리 오류 ({date_from}~{date_to}) "
                    f"rt_cd={data.get('rt_cd')} msg_cd={msg_cd} msg={msg1}"
                )
                return None
            output2_cnt = len(data.get("output2") or [])
            self.logger.info(f"[{short_code}] API 응답 성공: output2 {output2_cnt}건")
            return data
        # HTTP 에러
        try:
            err_body = response.json()
            msg_cd = err_body.get("msg_cd", "")
            msg1   = err_body.get("msg1", "").strip()
        except Exception:
            msg_cd, msg1 = "", response.text[:200]
        self._notify(
            f"[{short_code}] API 호출 실패: HTTP {response.status_code} "
            f"({date_from}~{date_to}) msg_cd={msg_cd} msg={msg1}",
            "error",
        )
        return None

    # ── DB 저장 ──

    def _ensure_tables(self):
        """필요한 테이블을 **한 번만** 만든다 (이미 있으면 아무 일도 안 한다)."""
        if self._tables_ready:
            return
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_DAILY_STOCK))
            conn.execute(text(CREATE_DAILY_STOCK_PRICES))
        self._tables_ready = True

    def _save_output1(self, output1, short_code: str = ""):
        self.logger.info(f"[{short_code}] output1 저장 (종목명: {output1.get('hts_kor_isnm')})")
        try:
            self._ensure_tables()
            with self.engine.begin() as conn:
                conn.execute(text(UPSERT_DAILY_STOCK), output1)
            self.logger.info(f"[{short_code}] output1 저장 완료")
        except Exception as e:
            self._notify(f"[{short_code}] output1 저장 실패: {e}", "error")
            raise

    def _save_output2(self, output2, short_code: str = ""):
        self.logger.info(f"[{short_code}] output2 저장 시작: {len(output2)}건")
        try:
            self._ensure_tables()
            with self.engine.begin() as conn:
                if output2:
                    conn.execute(text(UPSERT_DAILY_STOCK_PRICES), output2)
            self.logger.info(f"[{short_code}] output2 {len(output2)}건 저장 완료")
        except Exception as e:
            self._notify(f"[{short_code}] output2 저장 실패: {e}", "error")
            raise

    # ── 종목 1건 수집 ──

    def _collect_stock(self, stock: dict):
        short_code = stock["short_code"]
        korean_name = stock["korean_name"]
        stock_types = stock["stock_types"]
        today = datetime.now().date()

        last_date = self._get_last_collected_date(short_code)

        # 행이 하나라도 있으면 순방향(마지막 수집일 → 오늘)을 타는데, 그러면
        # **이력이 1~2일뿐인 종목은 영원히 그대로 남는다.** 역방향 수집이 중간에
        # 끊기면 딱 그 상태가 된다(실제로 2,859종목이 1~2일치만 갖고 있었다).
        # 지표에 224거래일이 필요하므로, 그보다 적으면 다시 과거로 긁는다.
        if last_date is not None:
            have, oldest = self._history_span(short_code)
            if have < MIN_HISTORY_ROWS:
                # 다만 **이미 받을 수 있는 데까지 받은 종목**은 다시 긁지 않는다.
                # 상장한 지 얼마 안 된 종목은 이력이 원래 250일 미만이라,
                # 이 조건만으로는 매 실행마다 전 이력을 다시 받게 된다(낭비).
                # 가장 오래된 행이 이미 수집 상한(max_back_days) 근처면 그만둔다.
                limit_reached = (
                    self.max_back_days is not None
                    and oldest is not None
                    and oldest <= today - timedelta(days=self.max_back_days - 10)
                )
                if limit_reached:
                    self.logger.info(
                        f"[{korean_name}({short_code})] 이력 {have}행 — 수집 상한까지 이미 받음, 순방향 진행")
                else:
                    self.logger.info(
                        f"[{korean_name}({short_code})] 이력 {have}행뿐 — 역방향으로 다시 채운다")
                    last_date = None

        self.logger.info(f"[{korean_name}({short_code})] 수집 시작 (마켓: {stock_types}, 마지막 수집일: {last_date or '없음'})")

        output1_saved = False
        api_call_count = 0
        total_output2_count = 0

        if last_date is not None:
            # 순방향: last_date → today (99일씩)
            self.logger.info(f"[{korean_name}({short_code})] 순방향 수집: {last_date} → {today}")
            cursor = last_date
            while cursor < today:
                end = min(cursor + timedelta(days=FETCH_DAYS), today)
                self._check_token()
                self.logger.info(f"[{short_code}] API #{api_call_count + 1}: {cursor.strftime('%Y%m%d')} ~ {end.strftime('%Y%m%d')}")
                data = self._fetch_chart_data(short_code, cursor.strftime('%Y%m%d'), end.strftime('%Y%m%d'))
                api_call_count += 1

                if data is None:
                    self.logger.error(f"[{short_code}] API #{api_call_count} 응답 없음, 수집 중단")
                    return False

                chart = ChartData(data)

                if not output1_saved:
                    self._save_output1(chart.output1_model(short_code), short_code)
                    output1_saved = True

                output2 = chart.get_output2()
                if output2:
                    output2_count = len(output2)
                    total_output2_count += output2_count
                    self._save_output2(chart.output2_model(short_code), short_code)
                    self.logger.info(f"[{short_code}] 구간 {cursor} ~ {end}: {output2_count}건 저장")
                else:
                    self.logger.info(f"[{short_code}] 구간 {cursor} ~ {end}: output2 없음")

                cursor = end + timedelta(days=1)
        else:
            # 역방향: today → 과거 (99일씩, output2 빈 배열이면 중단)
            self.logger.info(f"[{korean_name}({short_code})] 역방향 수집: {today} → 과거 (신규)")
            cursor_end = today
            oldest_allowed = (today - timedelta(days=self.max_back_days)
                              if self.max_back_days else None)
            while True:
                if oldest_allowed and cursor_end < oldest_allowed:
                    self.logger.info(
                        f"[{short_code}] 수집 깊이 상한({self.max_back_days}일) 도달 — 중단")
                    break
                cursor_start = cursor_end - timedelta(days=FETCH_DAYS)
                if oldest_allowed and cursor_start < oldest_allowed:
                    cursor_start = oldest_allowed
                self._check_token()
                self.logger.info(f"[{short_code}] API #{api_call_count + 1}: {cursor_start.strftime('%Y%m%d')} ~ {cursor_end.strftime('%Y%m%d')}")
                data = self._fetch_chart_data(short_code, cursor_start.strftime('%Y%m%d'), cursor_end.strftime('%Y%m%d'))
                api_call_count += 1

                if data is None:
                    self.logger.error(f"[{short_code}] API #{api_call_count} 응답 없음, 수집 중단")
                    return False

                chart = ChartData(data)

                if not output1_saved:
                    self._save_output1(chart.output1_model(short_code), short_code)
                    output1_saved = True

                output2 = chart.get_output2()
                if not output2:
                    self.logger.info(f"[{short_code}] output2 빈 배열, 역방향 수집 종료 (구간: ~{cursor_start.strftime('%Y%m%d')})")
                    break

                output2_count = len(output2)
                total_output2_count += output2_count
                self._save_output2(chart.output2_model(short_code), short_code)
                self.logger.info(f"[{short_code}] 구간 {cursor_start} ~ {cursor_end}: {output2_count}건 저장")
                cursor_end = cursor_start - timedelta(days=1)

        self._notify(f"[{korean_name}({short_code})] 수집 완료 | API 호출: {api_call_count}회 | 총 저장: {total_output2_count}건")
        return True

    # ── 메인 ──

    def start(self):
        start_time = datetime.now()
        self._notify(msg=f"======== 일일 주식 가격 수집 배치 시작 ({start_time.strftime('%Y-%m-%d %H:%M:%S')}) ========", slack=False)

        stocks = self._get_uncollected_stocks()
        total = len(stocks)

        if total == 0:
            self._notify(msg="수집 대상 종목이 없습니다. 배치를 종료합니다.", slack=False)
            return

        self._notify(f"미수집 종목 {total}건 조회 완료")

        success_count = 0
        fail_count = 0

        for i, stock in enumerate(stocks, 1):
            self._notify(f"[{i}/{total}] {stock['korean_name']}({stock['short_code']}) 수집 시작")
            try:
                success = self._collect_stock(stock)
                if success:
                    self._mark_collected(stock["idx"])
                    success_count += 1
                else:
                    fail_count += 1
            except Exception as e:
                fail_count += 1
                self.logger.error(f"[{stock['short_code']}] 수집 중 예외 발생: {e}", exc_info=True)

        end_time = datetime.now()
        elapsed = end_time - start_time
        self._notify(msg=
            f"======== 일일 주식 가격 수집 배치 종료 ({end_time.strftime('%Y-%m-%d %H:%M:%S')}) ========\n"
            f"  총 {total}건 | 성공 {success_count}건 | 실패 {fail_count}건 | 소요시간 {elapsed}",
            slack=False
        )


class ChartData:
    def __init__(self, data):
        self.output1 = data.get("output1")
        self.output2 = data.get("output2")

    def get_output1(self):
        return self.output1

    def get_output2(self):
        return self.output2

    @staticmethod
    def _sanitize(value):
        if value is None:
            return None
        if isinstance(value, float) and math.isnan(value):
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    def output1_model(self, short_code):
        s = self._sanitize
        return {
            "short_code": short_code,
            "prdy_vrss": s(self.output1.get("prdy_vrss")),
            "prdy_vrss_sign": s(self.output1.get("prdy_vrss_sign")),
            "prdy_ctrt": s(self.output1.get("prdy_ctrt")),
            "stck_prdy_clpr": s(self.output1.get("stck_prdy_clpr")),
            "acml_vol": s(self.output1.get("acml_vol")),
            "acml_tr_pbmn": s(self.output1.get("acml_tr_pbmn")),
            "hts_kor_isnm": s(self.output1.get("hts_kor_isnm")),
            "stck_prpr": s(self.output1.get("stck_prpr")),
            "stck_shrn_iscd": s(self.output1.get("stck_shrn_iscd")),
            "prdy_vol": s(self.output1.get("prdy_vol")),
            "stck_mxpr": s(self.output1.get("stck_mxpr")),
            "stck_llam": s(self.output1.get("stck_llam")),
            "stck_oprc": s(self.output1.get("stck_oprc")),
            "stck_hgpr": s(self.output1.get("stck_hgpr")),
            "stck_lwpr": s(self.output1.get("stck_lwpr")),
            "stck_prdy_oprc": s(self.output1.get("stck_prdy_oprc")),
            "stck_prdy_hgpr": s(self.output1.get("stck_prdy_hgpr")),
            "stck_prdy_lwpr": s(self.output1.get("stck_prdy_lwpr")),
            "askp": s(self.output1.get("askp")),
            "bidp": s(self.output1.get("bidp")),
            "prdy_vrss_vol": s(self.output1.get("prdy_vrss_vol")),
            "vol_tnrt": s(self.output1.get("vol_tnrt")),
            "stck_fcam": s(self.output1.get("stck_fcam")),
            "lstn_stcn": s(self.output1.get("lstn_stcn")),
            "cpfn": s(self.output1.get("cpfn")),
            "hts_avls": s(self.output1.get("hts_avls")),
            "per": s(self.output1.get("per")),
            "eps": s(self.output1.get("eps")),
            "pbr": s(self.output1.get("pbr")),
            "itewhol_loan_rmnd_ratem": s(self.output1.get("itewhol_loan_rmnd_ratem")),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    def output2_model(self, short_code):
        s = self._sanitize
        result = []
        for data in self.output2:
            result.append({
                "short_code": short_code,
                "stck_bsop_date": s(data.get("stck_bsop_date")),
                "stck_clpr": s(data.get("stck_clpr")),
                "stck_oprc": s(data.get("stck_oprc")),
                "stck_hgpr": s(data.get("stck_hgpr")),
                "stck_lwpr": s(data.get("stck_lwpr")),
                "acml_vol": s(data.get("acml_vol")),
                "acml_tr_pbmn": s(data.get("acml_tr_pbmn")),
                "flng_cls_code": s(data.get("flng_cls_code")),
                "prtt_rate": s(data.get("prtt_rate")),
                "mod_yn": s(data.get("mod_yn")),
                "prdy_vrss_sign": s(data.get("prdy_vrss_sign")),
                "prdy_vrss": s(data.get("prdy_vrss")),
                "revl_issu_reas": s(data.get("revl_issu_reas")),
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
        return result


if __name__ == "__main__":
    batch = DailyStockBatch()
    batch.start()
