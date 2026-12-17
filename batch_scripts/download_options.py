"""
해외옵션 종목 마스터 다운로드 배치

파일 종류:
  focode.mst    — 해외지수옵션  → tb_overseas_index_options_info
  fostkcode.mst — 해외주식옵션  → tb_overseas_stock_options_info

바이트 레이아웃 (두 파일 동일, 해외옵션정보.h / 해외주식옵션정보.h 참조):
  [0:32]       종목코드 (sSrsCd)
  [32:33]      서버자동주문 (sAutoOrdGnrlYN)
  [33:34]      TWAP (sAutoOrdTwapYN)
  [34:35]      경제지표 (sAutoOrdEcnmYN)
  [35:37]      서브거래소코드 (sExchSubCd)  ← ffcode와 다름
  [37:82]      필러 (sFiller[45])
  [82:132]     종목한글명 (sSeriesKrNm[50])
  [-213:-203]  거래소코드 (sExchCd[10])
  [-203:-193]  품목코드 (sMrktCd[10])
  [-193:-190]  품목종류 (sClasCd[3])
  [-190:-185]  출력소수점 (sDispDesz[5])
  [-185:-180]  계산소수점 (sCalcDesz[5])
  [-180:-166]  틱사이즈 (sTickSz[14])
  [-166:-152]  틱가치 (sTickVal[14])
  [-152:-142]  계약크기 (sCtrtSz[10])
  [-142:-138]  가격표시진법 (sDispDigit[4])
  [-138:-128]  환산승수 (sMultiplier[10])
  [-128:-127]  옵션구분 C/P (sSymbol[1])
  [-127:-107]  행사가 (sStkPrc[20])
  [-107:-97]   기초자산코드 (sUndrInstr[10])
  [-97:-65]    기초자산명 (sUndrAsset[32])
  [-65:-33]    참조자산 Index명 (sRefrAsset[32])
  [-33:-14]    틱사이즈변경가 (sIncTickPrc[19])
  [-14:-9]     틱사이즈변경 (sIncTickSz[5])
  [-9:-3]      연월 (sYearMon[6])
  [-3:-2]      ATM 구분 A/I/O (sAtmFlg[1])
  [-2:-1]      최근월물여부 (sNearFlg[1])
  [-1]         개행

실행:
  python batch_scripts/download_options.py                  # 둘 다
  python batch_scripts/download_options.py --type index     # 지수옵션만
  python batch_scripts/download_options.py --type stock     # 주식옵션만
  python batch_scripts/download_options.py --dry-run        # 파싱만
  python batch_scripts/download_options.py --near-only      # 최근월물만 출력
"""
from __future__ import annotations

import argparse
import math
import os
import ssl
import sys
import urllib.request
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Literal

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from batch_scripts.base_batch import BaseBatch
from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_INDEX_OPTIONS_TABLE,
    UPSERT_INDEX_OPTIONS,
    CREATE_STOCK_OPTIONS_TABLE,
    UPSERT_STOCK_OPTIONS,
)

SLACK_CHANNEL = "자동매매"
LOG_TYPE      = "download_options"

# 해외지수옵션 마스터 URL
INDEX_OPTIONS_URL  = "https://new.real.download.dws.co.kr/common/master/focode.mst.zip"
INDEX_OPTIONS_MST  = "focode.mst"

# 해외주식옵션 마스터 URL
STOCK_OPTIONS_URL  = "https://new.real.download.dws.co.kr/common/master/fostkcode.mst.zip"
STOCK_OPTIONS_MST  = "fostkcode.mst"


@dataclass
class OptionsInfo:
    """해외옵션 종목 마스터 (focode.mst / fostkcode.mst 공통 레이아웃)"""
    item_code:               str   # 종목코드
    auto_order_yn:           str   # 서버자동주문 가능 여부
    twap_order_yn:           str   # TWAP 주문 가능 여부
    economic_index_order_yn: str   # 경제지표 주문 가능 여부
    sub_exchange_code:       str   # 서브 거래소 코드
    korean_name:             str   # 종목한글명
    exchange_code:           str   # 거래소코드
    item_type_code:          str   # 품목코드
    item_type:               str   # 품목종류 (1:지수 2:주식M 3:통화 4:금리 5:주식W)
    display_decimal:         str   # 출력 소수점
    calc_decimal:            str   # 계산 소수점
    tick_size:               str   # 틱사이즈
    tick_value:              str   # 틱가치
    contract_size:           str   # 계약크기
    price_notation:          str   # 가격표시진법
    conversion_multiplier:   str   # 환산승수
    option_symbol:           str   # 옵션구분 C:콜 P:풋
    strike_price:            str   # 행사가 (Strike Price)
    underlying_instr:        str   # 기초자산코드
    underlying_asset:        str   # 기초자산명
    reference_asset:         str   # 참조자산 Index명
    inc_tick_price:          str   # 틱사이즈변경가
    inc_tick_size:           str   # 틱사이즈변경
    year_month:              str   # 연월
    atm_flag:                str   # A:ATM I:ITM O:OTM
    near_flag:               str   # 최근월물여부 (0:원월물 1:최근월물)


def parse_options_mst(file_path: str) -> List[OptionsInfo]:
    """
    focode.mst / fostkcode.mst 고정폭 파일 파싱 → OptionsInfo 리스트
    (두 파일은 바이트 레이아웃이 동일)
    """
    result = []
    with open(file_path, mode="r", encoding="cp949") as f:
        for row in f:
            item = OptionsInfo(
                item_code=               row[:32].rstrip(),
                auto_order_yn=           row[32:33].rstrip(),
                twap_order_yn=           row[33:34].rstrip(),
                economic_index_order_yn= row[34:35].rstrip(),
                sub_exchange_code=       row[35:37].rstrip(),
                korean_name=             row[82:132].rstrip(),
                exchange_code=           row[-213:-203].rstrip(),
                item_type_code=          row[-203:-193].rstrip(),
                item_type=               row[-193:-190].rstrip(),
                display_decimal=         row[-190:-185].rstrip(),
                calc_decimal=            row[-185:-180].rstrip(),
                tick_size=               row[-180:-166].rstrip(),
                tick_value=              row[-166:-152].rstrip(),
                contract_size=           row[-152:-142].rstrip(),
                price_notation=          row[-142:-138].rstrip(),
                conversion_multiplier=   row[-138:-128].rstrip(),
                option_symbol=           row[-128:-127].rstrip(),
                strike_price=            row[-127:-107].rstrip(),
                underlying_instr=        row[-107:-97].rstrip(),
                underlying_asset=        row[-97:-65].rstrip(),
                reference_asset=         row[-65:-33].rstrip(),
                inc_tick_price=          row[-33:-14].rstrip(),
                inc_tick_size=           row[-14:-9].rstrip(),
                year_month=              row[-9:-3].rstrip(),
                atm_flag=                row[-3:-2].rstrip(),
                near_flag=               row[-2:-1].rstrip(),
            )
            result.append(item)
    return result


class OptionsMasterBatch(BaseBatch):
    """해외옵션 종목 마스터 (focode.mst / fostkcode.mst) 다운로드 및 DB 저장 배치"""

    def __init__(self):
        super().__init__()
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)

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

    # ── SSL 우회 opener ──

    def _make_opener(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode    = ssl.CERT_NONE
        return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))

    # ── 다운로드 ──

    def download(self, url: str, zip_name: str, mst_name: str) -> str:
        """zip 다운로드 → 압축 해제 → mst 파일 경로 반환"""
        zip_path = self.base_dir / zip_name
        mst_path = self.base_dir / mst_name
        self._log(f"다운로드: {url}")
        opener = self._make_opener()
        with opener.open(url) as resp, open(zip_path, "wb") as f:
            f.write(resp.read())
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(self.base_dir)
        zip_path.unlink(missing_ok=True)
        self._log(f"다운로드 완료 → {mst_path}")
        return str(mst_path)

    # ── DB 저장 ──

    def _init_table(self, option_type: Literal["index", "stock"]):
        ddl = CREATE_INDEX_OPTIONS_TABLE if option_type == "index" else CREATE_STOCK_OPTIONS_TABLE
        with self.engine.begin() as conn:
            conn.execute(text(ddl))

    def save_to_db(self, items: List[OptionsInfo], option_type: Literal["index", "stock"]) -> dict:
        upsert_sql = UPSERT_INDEX_OPTIONS if option_type == "index" else UPSERT_STOCK_OPTIONS
        upserted = 0
        failed   = 0
        with self.engine.begin() as conn:
            for item in items:
                try:
                    params = {
                        k: (None if isinstance(v, float) and math.isnan(v) else v)
                        for k, v in asdict(item).items()
                    }
                    conn.execute(text(upsert_sql), params)
                    upserted += 1
                except Exception as e:
                    failed += 1
                    self._log(f"[{item.item_code}] 저장 실패: {e}", "error")
        return {"upserted": upserted, "failed": failed}

    # ── 요약 출력 ──

    def _print_summary(
        self,
        label: str,
        items: List[OptionsInfo],
        db_result: dict | None,
        near_only: bool,
    ):
        near_items = [i for i in items if i.near_flag == "1"]
        calls      = [i for i in near_items if i.option_symbol == "C"]
        puts       = [i for i in near_items if i.option_symbol == "P"]

        if near_only:
            print(f"\n{'='*80}")
            print(f"[{label}] 최근월물 종목 ({len(near_items)}건)")
            print(f"{'코드':<20} {'종목명':<30} {'거래소':<8} C/P  행사가     연월")
            print(f"{'-'*80}")
            for i in near_items:
                print(
                    f"{i.item_code:<20} {i.korean_name:<30} "
                    f"{i.exchange_code:<8} {i.option_symbol}    "
                    f"{i.strike_price:<10} {i.year_month}"
                )
            print(f"{'='*80}\n")

        msg = (
            f"[{label}] 완료: 전체={len(items):,}건  "
            f"최근월물={len(near_items)}건 (콜={len(calls)} 풋={len(puts)})"
        )
        if db_result:
            msg += f"  DB upserted={db_result['upserted']} failed={db_result['failed']}"
        self._notify(msg)

    # ── 단일 파일 처리 ──

    def _run_one(
        self,
        option_type: Literal["index", "stock"],
        dry_run: bool,
        near_only: bool,
    ):
        if option_type == "index":
            url, zip_name, mst_name = INDEX_OPTIONS_URL, "focode.mst.zip", INDEX_OPTIONS_MST
            label = "해외지수옵션(focode.mst)"
        else:
            url, zip_name, mst_name = STOCK_OPTIONS_URL, "fostkcode.mst.zip", STOCK_OPTIONS_MST
            label = "해외주식옵션(fostkcode.mst)"

        try:
            mst_path = self.download(url, zip_name, mst_name)
        except Exception as e:
            self._notify(f"[{label}] 다운로드 실패: {e}", "error")
            return

        try:
            items = parse_options_mst(mst_path)
            self._log(f"[{label}] 파싱 완료: {len(items):,}건")
        except Exception as e:
            self._notify(f"[{label}] 파싱 실패: {e}", "error")
            return

        db_result = None
        if not dry_run:
            self._init_table(option_type)
            db_result = self.save_to_db(items, option_type)

        self._print_summary(label, items, db_result, near_only)

    # ── 메인 ──

    def run(
        self,
        option_type: Literal["index", "stock", "both"] = "both",
        dry_run: bool = False,
        near_only: bool = False,
    ):
        """
        Args:
            option_type: 'index'=지수옵션, 'stock'=주식옵션, 'both'=둘 다
            dry_run    : True면 DB 저장 없이 파싱 결과만 확인
            near_only  : True면 최근월물만 콘솔 출력 (저장은 전체)
        """
        dr_str = " [DRY-RUN]" if dry_run else ""
        self._notify(
            f"======== 해외옵션 종목 마스터 다운로드 시작{dr_str} "
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ========"
        )
        t0 = datetime.now()

        types = ["index", "stock"] if option_type == "both" else [option_type]
        for ot in types:
            self._run_one(ot, dry_run, near_only)

        self._log(f"총 소요: {datetime.now() - t0}")


# ── CLI ──

def _parse_args():
    p = argparse.ArgumentParser(
        description="해외옵션 종목 마스터 다운로드 배치 (focode.mst / fostkcode.mst)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        '--type', choices=['index', 'stock', 'both'], default='both',
        help='지수옵션(focode.mst), 주식옵션(fostkcode.mst), 또는 둘 다 (기본: both)',
    )
    p.add_argument('--dry-run',   action='store_true', dest='dry_run',
                   help='DB 저장 없이 파싱만 실행')
    p.add_argument('--near-only', action='store_true', dest='near_only',
                   help='최근월물(near_flag=1) 종목만 콘솔 출력')
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    OptionsMasterBatch().run(
        option_type=args.type,
        dry_run=args.dry_run,
        near_only=args.near_only,
    )
