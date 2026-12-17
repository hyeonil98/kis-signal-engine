"""
해외선물옵션 종목 마스터 다운로드 배치 (ffcode.mst)
- 다운로드: https://new.real.download.dws.co.kr/common/master/ffcode.mst.zip
- 파싱: 고정폭 바이너리(cp949) → FuturesInfo 리스트
- 저장: tb_futures_info UPSERT (most_traded_yn 등 월물 변경 반영)

참조: stocks_info/overseas_future_code.py (KIS 오픈트레이딩 GitHub)
      stocks_info/해외선물정보.h (ffcode.mst 필드 레이아웃)

실행:
  python batch_scripts/download_futures.py
  python batch_scripts/download_futures.py --dry-run   # 파싱만, DB 저장 X
  python batch_scripts/download_futures.py --most-only # most_traded=1 만 출력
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
from typing import List

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from batch_scripts.base_batch import BaseBatch
from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    CREATE_OVERSEAS_FUTURES_TABLE,
    UPSERT_FUTURES_INFO,
)

SLACK_CHANNEL = "자동매매"
LOG_TYPE      = "download_futures"
DOWNLOAD_URL  = "https://new.real.download.dws.co.kr/common/master/ffcode.mst.zip"

# ── ffcode.mst 필드 레이아웃 (해외선물정보.h 기준) ─────────────────
#   오프셋  길이  필드
#   0       32    종목코드 (sSrsCd)
#   32       1    서버자동주문가능여부 (sAutoOrdGnrlYN)
#   33       1    TWAP주문가능여부 (sAutoOrdTwapYN)
#   34       1    경제지표주문가능여부 (sAutoOrdEcnmYN)
#   35      47    필러 (sFiller)
#   82      25    종목한글명 (sSeriesKrNm — 실제 파일 25바이트)
#  -92     +10    거래소코드 (sExchCd)       ← 뒤에서부터 음수 인덱스
#  -82     +10    품목코드 (sMrktCd)
#  -72      +3    품목종류 (sClasCd)
#  -69      +5    출력소수점 (sDispDesz)
#  -64      +5    계산소수점 (sCalcDesz)
#  -59     +14    틱사이즈 (sTickSz)
#  -45     +14    틱가치 (sTickVal)
#  -31     +10    계약크기 (sCtrtSz)
#  -21      +4    가격표시진법 (sDispDigit)
#  -17     +10    환산승수 (sMultiplier)
#   -7      +1    최다월물여부 (sNearFlg)    0:원월물, 1:최다월물
#   -6      +1    최근월물여부 (sNearFlgDt)  0:원월물, 1:최근월물
#   -5      +1    스프레드여부 (sSprdYN)
#   -4      +1    스프레드LEG1여부 (sSprdLeg1YN)
#   -3      +3    서브거래소코드 (sExchSubCd) — 개행 포함


@dataclass
class FuturesInfo:
    item_code:               str   # 종목코드
    auto_order_yn:           str   # 서버자동주문 가능 여부
    twap_order_yn:           str   # TWAP 주문 가능 여부
    economic_index_order_yn: str   # 경제지표 주문 가능 여부
    korean_name:             str   # 종목한글명
    exchange_code:           str   # 거래소코드
    item_type_code:          str   # 품목코드
    item_type:               str   # 품목종류
    display_decimal:         str   # 출력 소수점
    calc_decimal:            str   # 계산 소수점
    tick_size:               str   # 틱사이즈
    tick_value:              str   # 틱가치
    contract_size:           str   # 계약크기
    price_notation:          str   # 가격표시진법
    conversion_multiplier:   str   # 환산승수
    most_traded_yn:          str   # 최다월물여부 (0:원월물, 1:최다월물)
    nearest_month_yn:        str   # 최근월물여부 (0:원월물, 1:최근월물)
    spread_yn:               str   # 스프레드여부
    spread_leg1_yn:          str   # 스프레드 LEG1 여부
    sub_exchange_code:       str   # 서브 거래소 코드


def parse_ffcode_mst(file_path: str) -> List[FuturesInfo]:
    """
    ffcode.mst 고정폭 파일 파싱 → FuturesInfo 리스트 반환

    overseas_future_code.py (KIS GitHub) 와 동일한 오프셋을 사용합니다.
    음수 인덱스는 개행 문자를 포함한 행 끝에서부터의 위치입니다.
    """
    result = []
    with open(file_path, mode="r", encoding="cp949") as f:
        for row in f:
            item = FuturesInfo(
                item_code=               row[:32].rstrip(),
                auto_order_yn=           row[32:33].rstrip(),
                twap_order_yn=           row[33:34].rstrip(),
                economic_index_order_yn= row[34:35].rstrip(),
                korean_name=             row[82:107].rstrip(),
                exchange_code=           row[-92:-82].rstrip(),
                item_type_code=          row[-82:-72].rstrip(),
                item_type=               row[-72:-69].rstrip(),
                display_decimal=         row[-69:-64].rstrip(),
                calc_decimal=            row[-64:-59].rstrip(),
                tick_size=               row[-59:-45].rstrip(),
                tick_value=              row[-45:-31].rstrip(),
                contract_size=           row[-31:-21].rstrip(),
                price_notation=          row[-21:-17].rstrip(),
                conversion_multiplier=   row[-17:-7].rstrip(),
                most_traded_yn=          row[-7:-6].rstrip(),
                nearest_month_yn=        row[-6:-5].rstrip(),
                spread_yn=               row[-5:-4].rstrip(),
                spread_leg1_yn=          row[-4:-3].rstrip(),
                sub_exchange_code=       row[-3:].rstrip(),
            )
            result.append(item)
    return result


class FuturesMasterBatch(BaseBatch):
    """해외선물 종목 마스터(ffcode.mst) 다운로드 및 DB 저장 배치"""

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

    # ── 다운로드 ──

    def download(self) -> str:
        """ffcode.mst.zip 다운로드 → 압축 해제 → mst 파일 경로 반환"""
        zip_path = self.base_dir / "ffcode.mst.zip"
        mst_path = self.base_dir / "ffcode.mst"

        self._log(f"해외선물 마스터 파일 다운로드 시작: {DOWNLOAD_URL}")

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode    = ssl.CERT_NONE
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
        with opener.open(DOWNLOAD_URL) as resp, open(zip_path, "wb") as f:
            f.write(resp.read())

        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(self.base_dir)

        zip_path.unlink(missing_ok=True)
        self._log(f"다운로드 완료 → {mst_path}")
        return str(mst_path)

    # ── 파싱 ──

    def parse(self, mst_path: str) -> List[FuturesInfo]:
        """ffcode.mst 파싱"""
        self._log(f"파싱 시작: {mst_path}")
        items = parse_ffcode_mst(mst_path)
        self._log(f"파싱 완료: {len(items):,}건")
        return items

    # ── DB 저장 ──

    def _init_table(self):
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_OVERSEAS_FUTURES_TABLE))

    def save_to_db(self, futures_list: List[FuturesInfo]) -> dict:
        """UPSERT — most_traded_yn 등 월물 변경도 반영"""
        self._log(f"DB 저장 시작: {len(futures_list):,}건 (UPSERT)")

        upserted = 0
        failed   = 0

        with self.engine.begin() as conn:
            for item in futures_list:
                try:
                    params = {
                        k: (None if isinstance(v, float) and math.isnan(v) else v)
                        for k, v in asdict(item).items()
                    }
                    conn.execute(text(UPSERT_FUTURES_INFO), params)
                    upserted += 1
                except Exception as e:
                    failed += 1
                    self._log(f"[{item.item_code}] 저장 실패: {e}", "error")

        return {"upserted": upserted, "failed": failed}

    # ── 통계 출력 ──

    def _print_summary(self, items: List[FuturesInfo], db_result: dict | None):
        most_traded = [i for i in items if i.most_traded_yn == "1"]
        nearest     = [i for i in items if i.nearest_month_yn == "1"]

        by_exchange: dict[str, int] = {}
        for item in most_traded:
            ex = item.exchange_code.strip()
            by_exchange[ex] = by_exchange.get(ex, 0) + 1

        self._notify(
            f"======== 해외선물 마스터 수집 완료 ========\n"
            f"  전체: {len(items):,}건\n"
            f"  최다월물(most_traded=1): {len(most_traded)}건\n"
            f"  최근월물(nearest=1):     {len(nearest)}건\n"
            f"  거래소별 최다월물: "
            + ", ".join(f"{ex}:{cnt}" for ex, cnt in sorted(by_exchange.items()))
            + (f"\n  DB upserted={db_result['upserted']} failed={db_result['failed']}"
               if db_result else "")
        )

    # ── 메인 ──

    def run(self, dry_run: bool = False, most_only: bool = False):
        """
        Args:
            dry_run  : True면 DB 저장 없이 파싱 결과만 출력
            most_only: True면 most_traded=1 종목만 콘솔 출력 (저장은 전체)
        """
        start = datetime.now()
        dr_str = " [DRY-RUN]" if dry_run else ""
        self._notify(
            f"======== 해외선물 마스터 다운로드 시작{dr_str} "
            f"{start.strftime('%Y-%m-%d %H:%M:%S')} ========"
        )

        try:
            mst_path = self.download()
        except Exception as e:
            self._notify(f"다운로드 실패: {e}", "error")
            return

        try:
            items = self.parse(mst_path)
        except Exception as e:
            self._notify(f"파싱 실패: {e}", "error")
            return

        # most_only 모드: 콘솔에 최다월물만 출력
        if most_only:
            print(f"\n{'='*70}")
            print(f"{'코드':<15} {'종목명':<25} {'거래소':<8} most nearest")
            print(f"{'-'*70}")
            for item in items:
                if item.most_traded_yn == "1":
                    print(
                        f"{item.item_code:<15} {item.korean_name:<25} "
                        f"{item.exchange_code:<8} "
                        f"most={item.most_traded_yn} near={item.nearest_month_yn}"
                    )
            print(f"{'='*70}\n")

        db_result = None
        if not dry_run:
            self._init_table()
            db_result = self.save_to_db(items)

        self._print_summary(items, db_result)
        elapsed = datetime.now() - start
        self._log(f"총 소요: {elapsed}")


# ── CLI ──

def _parse_args():
    p = argparse.ArgumentParser(description="해외선물 종목 마스터 다운로드 배치 (ffcode.mst)")
    p.add_argument('--dry-run',   action='store_true', dest='dry_run',
                   help='DB 저장 없이 파싱 결과만 출력')
    p.add_argument('--most-only', action='store_true', dest='most_only',
                   help='최다월물(most_traded=1) 종목만 콘솔 출력 (저장은 전체)')
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    FuturesMasterBatch().run(dry_run=args.dry_run, most_only=args.most_only)
