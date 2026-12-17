"""미국주식 종목 마스터 다운로드 배치 (nasmst.cod / nysmst.cod / amsmst.cod)

- 다운로드: https://new.real.download.dws.co.kr/common/master/{val}mst.cod.zip
- 파싱: 탭 구분 텍스트(cp949) → UsStockInfo 리스트
- 저장: tb_us_stock_info UPSERT

원본 참조: stocks_info/overseas_stock_code.py (KIS 공식 샘플)

공식 샘플을 그대로 쓰지 않은 이유 두 가지
------------------------------------------
1. 샘플은 `input()` 으로 시장을 물어본다 — 크론에서 못 돈다.
2. 샘플은 `pd.read_table(...)` 을 **기본값(header=0)** 으로 읽고 나서 `df.columns` 를
   덮어쓴다. 그러면 파일의 **첫 줄이 헤더로 먹혀 종목 하나가 조용히 사라진다.**
   (.cod 파일에는 헤더 줄이 없다.) 여기서는 `header=None` 으로 읽는다.

실행:
  python batch_scripts/download_us_stocks.py
  python batch_scripts/download_us_stocks.py --exchanges NAS
  python batch_scripts/download_us_stocks.py --dry-run     # 파싱만, DB 저장 X
"""
from __future__ import annotations

import argparse
import os
import ssl
import sys
import urllib.request
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from batch_scripts.base_batch import BaseBatch
from common_utils.slack_utils import slack_send_msg
from db_utils.db_info import (
    ADD_US_LAST_SEEN_COLUMN,
    CREATE_US_STOCK_INFO,
    DEACTIVATE_MISSING_US_STOCKS,
    HAS_COLUMN,
    UPSERT_US_STOCK_INFO,
    US_EXCHANGES,
    US_STOCK_INFO_TABLE,
)

SLACK_CHANNEL = "자동매매"
LOG_TYPE = "download_us_stocks"
DOWNLOAD_URL = "https://new.real.download.dws.co.kr/common/master/{val}mst.cod.zip"

# 비활성화를 실행해도 되는 최소 파싱 비율.
# 파싱 결과가 기존 활성 종목 수의 이 비율보다 적으면 "다운로드가 잘렸다" 로 보고
# 비활성화를 하지 않는다. 0.7 은 하루 사이 30% 가 상장폐지될 일은 없다는 뜻이다.
MIN_PARSE_RATIO = 0.7

# .cod 파일의 열 순서 (KIS 공식 샘플과 동일). 헤더 줄은 파일에 없다.
COD_COLUMNS = [
    "national_code", "exchange_id", "exchange_code_raw", "exchange_name",
    "symbol", "realtime_symbol", "korean_name", "english_name",
    "security_type", "currency", "float_position", "data_type",
    "base_price", "bid_order_size", "ask_order_size",
    "market_start_time", "market_end_time",
    "dr_yn", "dr_country", "industry_code", "index_member_yn",
    "tick_size_type", "category_code", "tick_size_type_detail",
]


@dataclass
class UsStockInfo:
    exchange_code: str
    symbol: str
    realtime_symbol: Optional[str]
    national_code: Optional[str]
    exchange_id: Optional[str]
    exchange_name: Optional[str]
    korean_name: Optional[str]
    english_name: Optional[str]
    security_type: Optional[str]
    currency: Optional[str]
    float_position: Optional[str]
    data_type: Optional[str]
    base_price: Optional[float]
    bid_order_size: Optional[str]
    ask_order_size: Optional[str]
    market_start_time: Optional[str]
    market_end_time: Optional[str]
    dr_yn: Optional[str]
    dr_country: Optional[str]
    industry_code: Optional[str]
    index_member_yn: Optional[str]
    tick_size_type: Optional[str]
    category_code: Optional[str]


def _clean(value, limit: int = 0) -> Optional[str]:
    """NaN·공백을 None 으로. 길이 제한이 있으면 자른다."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return None
    return s[:limit] if limit else s


def _to_float(value) -> Optional[float]:
    s = _clean(value)
    if s is None:
        return None
    try:
        return float(s)
    except ValueError:
        return None


class UsStockMasterBatch(BaseBatch):
    """미국 3개 거래소 종목 마스터를 받아 tb_us_stock_info 로 UPSERT."""

    def __init__(self):
        super().__init__()
        from common_utils.log_config import set_logging
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.download_dir = self.base_dir / "us_master"
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self._table_ready = False

    def _notify(self, msg: str, level: str = "info", slack: bool = True):
        getattr(self.logger, level)(msg)
        if slack and self.slack_enabled:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception as e:
                self.logger.warning(f"슬랙 전송 실패: {e}")

    # ── 다운로드 / 파싱 ─────────────────────────────────────────

    def download(self, market: str) -> str:
        """`nas` 같은 시장코드로 .cod 를 받아 압축을 푼다. 푼 파일 경로를 돌려준다.

        **압축 안의 이름을 추측하지 않는다.** 받는 주소는 `nasmst.cod.zip` 인데
        압축 안의 파일은 `NASMST.COD` 다(대문자). 윈도우는 대소문자를 안 가려서
        소문자로 열어도 열리지만 **리눅스에선 FileNotFoundError** 다 — 개발 PC 에선
        통과하고 서버에서만 깨진다(2026-09-15 실측). namelist() 가 준 이름을 쓴다.
        """
        url = DOWNLOAD_URL.format(val=market)
        zip_path = self.download_dir / f"{market}mst.cod.zip"

        # KIS 다운로드 서버는 인증서 체인이 끊겨 있다 (공식 샘플도 검증을 끈다)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        self.logger.info(f"[{market}] 마스터 다운로드: {url}")
        with urllib.request.urlopen(url, context=ctx, timeout=120) as resp, \
                open(zip_path, "wb") as out:
            out.write(resp.read())

        with zipfile.ZipFile(zip_path) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if not names:
                raise RuntimeError(f"[{market}] 압축 안이 비어 있다: {zip_path}")
            cod_name = next((n for n in names if n.lower().endswith(".cod")), names[0])
            zf.extractall(self.download_dir)

        cod_path = self.download_dir / cod_name
        if not cod_path.exists():
            raise FileNotFoundError(f"[{market}] 압축을 풀었는데 파일이 없다: {cod_path}")
        self.logger.info(f"[{market}] 압축 해제 완료: {cod_path.name} "
                         f"({cod_path.stat().st_size:,} bytes)")
        return str(cod_path)

    def parse(self, cod_path: str, exchange_code: str) -> List[UsStockInfo]:
        """.cod (탭 구분, cp949) → UsStockInfo 리스트."""
        df = pd.read_table(
            cod_path, sep="\t", encoding="cp949",
            header=None,            # 파일에 헤더 줄이 없다 (모듈 주석의 이유 2)
            dtype=str,
            on_bad_lines="warn",
            engine="python",
        )

        # 열 수가 바뀌는 일이 있다(공식 샘플도 경고한다). 모자라면 채우고 남으면 버린다.
        if df.shape[1] != len(COD_COLUMNS):
            self.logger.warning(
                f"[{exchange_code}] 열 수가 다르다: 파일 {df.shape[1]} vs 기대 {len(COD_COLUMNS)}. "
                f"앞에서부터 맞춘다"
            )
            for i in range(df.shape[1], len(COD_COLUMNS)):
                df[i] = None
            df = df.iloc[:, :len(COD_COLUMNS)]
        df.columns = COD_COLUMNS

        items: List[UsStockInfo] = []
        for row in df.itertuples(index=False):
            symbol = _clean(row.symbol, 20)
            if not symbol:
                continue
            items.append(UsStockInfo(
                # 거래소코드는 파일 안의 값이 아니라 **우리가 받은 시장**으로 정한다.
                # 파일의 Exchange code 는 API 의 EXCD 와 표기가 다를 때가 있다.
                exchange_code=exchange_code,
                symbol=symbol,
                realtime_symbol=_clean(row.realtime_symbol, 30),
                national_code=_clean(row.national_code, 10),
                exchange_id=_clean(row.exchange_id, 10),
                exchange_name=_clean(row.exchange_name, 60),
                korean_name=_clean(row.korean_name, 120),
                english_name=_clean(row.english_name, 160),
                security_type=_clean(row.security_type, 4),
                currency=_clean(row.currency, 10),
                float_position=_clean(row.float_position, 4),
                data_type=_clean(row.data_type, 4),
                base_price=_to_float(row.base_price),
                bid_order_size=_clean(row.bid_order_size, 20),
                ask_order_size=_clean(row.ask_order_size, 20),
                market_start_time=_clean(row.market_start_time, 8),
                market_end_time=_clean(row.market_end_time, 8),
                dr_yn=_clean(row.dr_yn, 4),
                dr_country=_clean(row.dr_country, 10),
                industry_code=_clean(row.industry_code, 20),
                index_member_yn=_clean(row.index_member_yn, 4),
                tick_size_type=_clean(row.tick_size_type, 10),
                category_code=_clean(row.category_code, 10),
            ))
        return items

    # ── 저장 ────────────────────────────────────────────────────

    def _ensure_table(self):
        if self._table_ready:
            return
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_US_STOCK_INFO))
            # 먼저 만들어진 표에는 last_seen_at 이 없다. 있을 때만 건너뛴다.
            has = conn.execute(text(HAS_COLUMN), {
                "table": US_STOCK_INFO_TABLE, "column": "last_seen_at",
            }).scalar()
            if not has:
                self.logger.info("tb_us_stock_info 에 last_seen_at 컬럼을 추가한다")
                conn.execute(text(ADD_US_LAST_SEEN_COLUMN))
        self._table_ready = True

    def save(self, items: List[UsStockInfo], exchange_code: str,
             batch_ts: datetime) -> int:
        """UPSERT 하고, 이번 마스터에 없던 종목은 is_active=0 으로 내린다.

        `batch_ts` 는 **이번 실행을 가리키는 표식**이지 '지금 몇 시' 가 아니다.
        UPSERT 가 이 값을 `last_seen_at` 에 넣고, 그보다 오래된 행 = 이번에 안 들어온
        종목이다. 앱이 넣은 값끼리만 비교하므로 DB(UTC)/앱(KST) 차이가 끼어들지 않는다.
        """
        if not items:
            return 0
        self._ensure_table()
        rows = [dict(asdict(x), last_seen_at=batch_ts) for x in items]

        saved = 0
        CHUNK = 1000
        with self.engine.begin() as conn:
            for i in range(0, len(rows), CHUNK):
                chunk = rows[i:i + CHUNK]
                conn.execute(text(UPSERT_US_STOCK_INFO), chunk)
                saved += len(chunk)

            # 이번 실행 표식(last_seen_at)이 더 오래된 행 = 이번 마스터에 없던 종목.
            # 지우지 않고 내린다(상장폐지 종목의 과거 일봉은 백테스트에 필요하다).
            #
            # **다만 먼저 말이 되는 수인지 본다.** 다운로드가 중간에 끊기거나
            # 인코딩이 바뀌어 `on_bad_lines="warn"` 이 대부분을 버리면, 이 UPDATE
            # 한 방이 **살아 있는 수천 종목을 통째로 비활성화**한다. 그러고도 배치는
            # 성공을 보고하고, 다음 날 `us_daily` 가 "수집 대상 0건" 으로 죽는다.
            active_before = conn.execute(text(
                f"SELECT COUNT(*) FROM {US_STOCK_INFO_TABLE} "
                f"WHERE exchange_code = :e AND is_active = 1"
            ), {"e": exchange_code}).scalar() or 0
            if active_before and len(rows) < active_before * MIN_PARSE_RATIO:
                raise RuntimeError(
                    f"[{exchange_code}] 파싱 결과가 너무 적다: {len(rows):,}건 "
                    f"(기존 활성 {active_before:,}건의 {MIN_PARSE_RATIO:.0%} 미만). "
                    f"다운로드가 잘렸을 수 있어 비활성화를 중단한다 — "
                    f"UPSERT 는 이미 끝났으므로 데이터는 최신이다"
                )

            result = conn.execute(text(DEACTIVATE_MISSING_US_STOCKS), {
                "exchange_code": exchange_code,
                "last_seen_at": batch_ts,
            })
            deactivated = result.rowcount or 0

        if deactivated:
            self.logger.info(f"[{exchange_code}] 마스터에서 사라진 {deactivated:,}종목 비활성화")
        return saved

    # ── 실행 ────────────────────────────────────────────────────

    def run(self, exchanges: Optional[List[str]] = None, dry_run: bool = False) -> dict:
        targets = exchanges or list(US_EXCHANGES)
        unknown = [e for e in targets if e not in US_EXCHANGES]
        if unknown:
            raise ValueError(f"모르는 거래소코드: {unknown} (가능: {list(US_EXCHANGES)})")

        dr = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"===== 미국주식 종목 마스터 수집 시작{dr} — {', '.join(targets)} =====")

        summary = {"total_parsed": 0, "total_saved": 0, "by_exchange": {}}
        for excd in targets:
            meta = US_EXCHANGES[excd]
            # 이번 실행을 가리키는 표식. 시각 계산에 쓰지 않으므로 타임존이 무관하다.
            batch_ts = datetime.now().replace(microsecond=0)
            try:
                cod_path = self.download(meta["master"])
                items = self.parse(cod_path, excd)
                stocks = sum(1 for x in items if x.security_type == "2")
                self.logger.info(
                    f"[{excd}/{meta['name']}] 파싱 {len(items):,}건 (보통주 {stocks:,})"
                )
                summary["total_parsed"] += len(items)

                if dry_run:
                    for x in items[:5]:
                        self.logger.info(f"    {x.symbol:<8} {x.english_name} "
                                         f"(type={x.security_type}, {x.currency})")
                    summary["by_exchange"][excd] = {"parsed": len(items), "saved": 0}
                    continue

                saved = self.save(items, excd, batch_ts)
                summary["total_saved"] += saved
                summary["by_exchange"][excd] = {"parsed": len(items), "saved": saved,
                                                "stocks": stocks}
                self.logger.info(f"[{excd}] 저장 완료 {saved:,}건")
            except Exception as e:
                self.logger.error(f"[{excd}] 실패: {e}", exc_info=True)
                summary["by_exchange"][excd] = {"error": str(e)[:200]}

        detail = " · ".join(
            f"{k} {v.get('saved', v.get('parsed', 0)):,}" if "error" not in v else f"{k} 실패"
            for k, v in summary["by_exchange"].items()
        )
        self._notify(f"[미국주식 마스터]{dr} {detail}")

        # 거래소별 예외를 삼키고 요약만 돌려주면, 전부 실패해도 오케스트레이터는
        # **OK 를 찍는다.** 실제로 처음 서버에서 돌렸을 때 3개 거래소가 모두 깨졌는데
        # `us_master OK (파싱 0 · 저장 0)` 이 나왔다. 이 저장소가 일봉에서 5개월 반
        # 당했던 바로 그 모양이다. 그래서 여기서 소리 내어 실패한다.
        errors = {k: v["error"] for k, v in summary["by_exchange"].items() if "error" in v}
        if errors and len(errors) == len(targets):
            raise RuntimeError(
                f"모든 거래소 실패 ({len(errors)}/{len(targets)}): "
                + " | ".join(f"{k}: {v[:80]}" for k, v in errors.items())
            )
        if errors:
            self.logger.warning(f"일부 거래소 실패: {list(errors)}")
        summary["errors"] = errors
        return summary


def _parse_args():
    p = argparse.ArgumentParser(description="미국주식 종목 마스터 다운로드")
    p.add_argument("--exchanges", nargs="+", metavar="EXCD",
                   choices=list(US_EXCHANGES),
                   help=f"수집할 거래소 (기본: 전체 {list(US_EXCHANGES)})")
    p.add_argument("--dry-run", action="store_true", dest="dry_run",
                   help="파싱만 하고 DB 에 저장하지 않는다")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    UsStockMasterBatch().run(exchanges=args.exchanges, dry_run=args.dry_run)
