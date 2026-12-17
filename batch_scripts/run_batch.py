"""
종합 배치 실행기
모든 배치를 순서대로 또는 선택적으로 실행합니다.

실행 예시:
  # 전체 배치 (기본 순서: download → daily → technical)
  python batch_scripts/run_batch.py

  # 특정 단계만
  python batch_scripts/run_batch.py --steps download
  python batch_scripts/run_batch.py --steps daily technical
  python batch_scripts/run_batch.py --steps technical --market KOSPI --full

  # 백필 모드
  python batch_scripts/run_batch.py --steps backfill --backfill-start 2024-01-01
  python batch_scripts/run_batch.py --steps backfill --backfill-code 005930
  python batch_scripts/run_batch.py --steps backfill --dry-run

  # 분봉 수집 포함
  python batch_scripts/run_batch.py --steps minute
  python batch_scripts/run_batch.py --steps minute --codes 005930 000660

  # 전체 + 분봉
  python batch_scripts/run_batch.py --steps download daily technical minute
"""

from __future__ import annotations

import argparse
import functools
import os
import sys
import time
import traceback
import uuid
from datetime import date, datetime, timedelta
from typing import Callable, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common_utils.log_config import set_logging
from common_utils.slack_utils import slack_send_msg

SLACK_CHANNEL = "자동매매"
LOG_TYPE = "run_batch"
# Slack/report detail is one line; longer exception text stays in the log file.
ERROR_DETAIL_CHARS = 120

ALL_STEPS = [
    "download", "daily", "technical", "minute", "backfill", "history",
    "futures", "futures_master", "options_master", "futures_minute",
    "partition", "us_master", "us_daily", "us_backfill", "shard",
    "kis_market", "kis_flow", "kis_all_market", "kis_all_stock", "kis_all_us",
    "kis_retention", "kis_features", "kis_feature_backfill", "picks",
]

# 웹 UI 등에서 재사용하는 단계별 설명
STEP_DESCRIPTIONS = {
    "download":       "종목 마스터 다운로드 (tb_kospi/kosdaq_stock_info)",
    "daily":          "일봉 가격 수집 (daily_stock_prices)",
    "technical":      "기술적 지표 + 캔들 패턴 계산",
    "minute":         "당일 분봉 수집 (tb_minute_candles)",
    "backfill":       "누락 가격 데이터 백필",
    "history":        "과거 일봉 이력 확장 (이력이 짧은 종목)",
    "futures":        "해외선물 현재가 수집 (tb_futures_price)",
    "futures_master": "해외선물 종목 마스터 다운로드 (tb_futures_info, ffcode.mst)",
    "options_master": "해외옵션 종목 마스터 다운로드 (focode.mst / fostkcode.mst)",
    "futures_minute": "해외선물 분봉 수집 (tb_futures_minute_candles)",
    "partition":      "분봉 월별 파티션 확보 (tb_minute_candles)",
    "us_master":      "미국주식 종목 마스터 다운로드 (tb_us_stock_info, nas/nys/ams)",
    "us_daily":       "미국주식 일봉 수집 (us_daily_prices)",
    "us_backfill":    "미국주식 일봉 구멍 메우기 (빠진 종목을 처음부터 재수집)",
    "shard":          "로그 월별 샤드 확보·보관기간 정리 (tb_app_log_YYYYMM)",
    "kis_market":     "KIS 시장 전체 일별 (시장 투자자·프로그램매매 → tb_kis_snapshot)",
    "kis_all_market": "KIS 전체 API 시장단위 스냅샷 (국내·ELW·미국 순위 등 → tb_kis_snapshot)",
    "kis_all_stock":  "KIS 국내 종목·ETF별 API (거래대금 상위 200/50) → tb_kis_snapshot",
    "kis_all_us":     "KIS 미국 종목별 API (거래대금 상위 400) → tb_kis_snapshot",
    "kis_flow":       "KIS 종목별 투자자 매매동향 (tb_kis_investor_daily)",
    "kis_retention":  "KIS 스냅샷 보관 정리 (종목별 90일 일별·1년 주별, 시장 2년)",
    "kis_features":   "KIS 스냅샷 → 피처 표 ETL (신용·공매도·프로그램·투자의견·밸류)",
    "kis_feature_backfill": "KIS 피처 과거 백필 (직접 호출, 이어받기, 시간 제한)",
    "picks":          "전략 당일 매수 후보 선정 → tb_strategy_picks (--strategy, 주문은 trading-agent)",
}


# ── 결과 레코드 ──────────────────────────────────────────────────

class StepResult:
    def __init__(self, name: str):
        self.name = name
        self.status = "SKIP"      # SKIP | OK | FAIL
        self.elapsed: Optional[timedelta] = None
        self.detail = ""

    def set_ok(self, elapsed: timedelta, detail: str = ""):
        self.status = "OK"
        self.elapsed = elapsed
        self.detail = detail

    def set_fail(self, elapsed: timedelta, detail: str = ""):
        self.status = "FAIL"
        self.elapsed = elapsed
        self.detail = detail

    def __str__(self):
        elapsed_str = f"{self.elapsed}" if self.elapsed else "-"
        return f"[{self.status:4}] {self.name:<12} {elapsed_str}  {self.detail}"


# ── 종합 배치 오케스트레이터 ─────────────────────────────────────

class BatchRunner:
    def __init__(
        self,
        args: argparse.Namespace,
        run_id: Optional[str] = None,
        triggered_by: str = "cron",
        on_progress: Optional[Callable[[str, object], None]] = None,
    ):
        self.args = args
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)
        self.results: list[StepResult] = []
        self.run_id = run_id or f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        self.triggered_by = triggered_by
        self.on_progress = on_progress

    def _persist_step(self, result: StepResult, started_at: datetime, finished_at: Optional[datetime]):
        """단계 실행 결과를 tb_batch_run_log에 기록 (실패해도 배치 흐름에 영향 없음)"""
        try:
            from sqlalchemy import text
            from db_utils.db_manager import engine
            from db_utils.db_info import INSERT_BATCH_RUN_STEP
            elapsed_sec = (finished_at - started_at).total_seconds() if finished_at else None
            with engine.begin() as conn:
                conn.execute(text(INSERT_BATCH_RUN_STEP), {
                    "run_id":       self.run_id,
                    "step":         result.name,
                    "status":       result.status,
                    "detail":       result.detail,
                    "triggered_by": self.triggered_by,
                    "started_at":   started_at,
                    "finished_at":  finished_at,
                    "elapsed_sec":  elapsed_sec,
                })
        except Exception as e:
            self.logger.warning(f"[DB] 배치 이력 저장 실패: {e}")

    # 단계별로 "실제로 무엇이 늘었는지" 를 재는 대상 표.
    # 단계가 OK 를 내도 데이터가 안 늘 수 있다 — 실제로 일봉이 5개월 반 그랬다
    # (다중행 INSERT 가 깨져 한 행도 안 들어갔는데 매일 "daily OK").
    # 상태만 알리면 그걸 영영 모른다. 그래서 **증가분과 최신 거래일**을 같이 본다.
    _STEP_TABLES = {
        "download":  ("tb_daily_collection_stocks", None),
        "daily":     ("daily_stock_prices",         "stck_bsop_date"),
        "technical": ("tb_technical_indicators",    "stck_bsop_date"),
        "minute":    ("tb_minute_candles",          "stck_bsop_date"),
        "backfill":  ("daily_stock_prices",         "stck_bsop_date"),
        "history":   ("daily_stock_prices",         "stck_bsop_date"),
        "us_master": ("tb_us_stock_info",           None),
        "us_daily":  ("us_daily_prices",            "trade_date"),
        "us_backfill": ("us_daily_prices",          "trade_date"),
        "kis_market":  ("tb_kis_snapshot",          "base_date"),
        "kis_all_market": ("tb_kis_snapshot",       "base_date"),
        "kis_all_stock":  ("tb_kis_snapshot",       "base_date"),
        "kis_all_us":     ("tb_kis_snapshot",       "base_date"),
        "kis_flow":    ("tb_kis_investor_daily",    "trade_date"),
        "kis_features": ("tb_kis_program_trade_daily", "trade_date"),
        "kis_feature_backfill": ("tb_kis_program_trade_daily", "trade_date"),
    }

    def _snapshot(self, step: str) -> Optional[tuple]:
        """단계가 건드릴 표의 (행 수, 최신 거래일)."""
        target = self._STEP_TABLES.get(step)
        if not target:
            return None
        table, date_col = target
        try:
            from sqlalchemy import text
            from db_utils.db_manager import engine
            sel = "COUNT(*)"
            if date_col:
                sel += f", MAX(`{date_col}`)"
            with engine.connect() as conn:
                row = conn.execute(text(f"SELECT {sel} FROM `{table}`")).fetchone()
            return (row[0], row[1] if date_col else None)
        except Exception as e:
            self.logger.warning(f"[{step}] 증가분 측정 실패: {e}")
            return None

    @staticmethod
    def _delta_text(before: Optional[tuple], after: Optional[tuple]) -> str:
        """알림에 붙일 '무엇이 늘었나' 한 줄. 측정 못 하면 빈 문자열."""
        if not before or not after:
            return ""
        added = after[0] - before[0]
        latest = f" · 최신 {after[1]}" if after[1] else ""
        if added > 0:
            return f" (+{added:,}행{latest})"
        # OK 인데 한 행도 안 늘었으면 그 사실을 분명히 적는다
        return f" (**추가 0행**{latest})"

    def _notify(self, msg: str, slack: bool = True):
        self.logger.info(msg)
        if slack:
            try:
                slack_send_msg(msg, SLACK_CHANNEL)
            except Exception:
                pass

    def _banner(self, title: str):
        line = "=" * 56
        self.logger.info(line)
        self.logger.info(f"  {title}")
        self.logger.info(line)

    # ── 각 단계 실행 ────────────────────────────────────────────

    @staticmethod
    def _disable_slack(batch) -> None:
        """개별 배치의 내부 Slack 알림 비활성화 (run_batch가 대신 관리)"""
        batch.slack_enabled = False

    def _run_download(self) -> StepResult:
        result = StepResult("download")
        self.logger.info("▶ [1/5] 종목 마스터 다운로드 시작")
        t0 = datetime.now()
        try:
            from batch_scripts.download_batch import DownloadBatch
            batch = DownloadBatch()
            self._disable_slack(batch)
            batch.download()
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "KOSPI/KOSDAQ 마스터 갱신 완료")
            self.logger.info(f"✔ download 완료 ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ download 실패: {e}", exc_info=True)
        return result

    def _run_daily(self) -> StepResult:
        result = StepResult("daily")
        self.logger.info("▶ [2/5] 일봉 가격 수집 시작")
        t0 = datetime.now()
        try:
            from batch_scripts.daily_stock_batch import DailyStockBatch
            batch = DailyStockBatch()
            # 처음 채우는 종목이 많을 때 전 이력을 긁으면 몇 시간씩 걸린다
            batch.max_back_days = getattr(self.args, 'max_back_days', None)
            self._disable_slack(batch)
            batch.start()
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "daily_stock_prices 수집 완료")
            self.logger.info(f"✔ daily 완료 ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ daily 실패: {e}", exc_info=True)
        return result

    def _run_technical(self) -> StepResult:
        result = StepResult("technical")
        market = getattr(self.args, 'market', 'ALL') or 'ALL'
        incremental = not getattr(self.args, 'full', False)
        codes = getattr(self.args, 'codes', None)
        mode_str = "전체 재계산" if not incremental else "증분"
        self.logger.info(f"▶ [3/5] 기술적 지표/캔들패턴 계산 시작 (모드: {mode_str}, 시장: {market})")
        t0 = datetime.now()
        try:
            from batch_scripts.technical_batch import TechnicalBatch
            batch = TechnicalBatch(incremental=incremental, market=market)
            self._disable_slack(batch)
            batch.start(stock_codes=codes)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "tb_technical_indicators / tb_candle_patterns 저장 완료")
            self.logger.info(f"✔ technical 완료 ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ technical 실패: {e}", exc_info=True)
        return result

    def _run_minute(self) -> StepResult:
        result = StepResult("minute")
        market = getattr(self.args, 'market', 'ALL') or 'ALL'
        codes = getattr(self.args, 'codes', None)
        self.logger.info(f"▶ [4/5] 분봉 수집 시작 (시장: {market})")
        t0 = datetime.now()
        try:
            from batch_scripts.minute_chart_batch import MinuteChartBatch
            batch = MinuteChartBatch(market=market)
            self._disable_slack(batch)
            batch.start(stock_codes=codes)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "tb_minute_candles 저장 완료")
            self.logger.info(f"✔ minute 완료 ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ minute 실패: {e}", exc_info=True)
        return result

    def _run_options_master(self) -> StepResult:
        result  = StepResult("options_master")
        dry_run = getattr(self.args, 'dry_run', False)
        opt_type = getattr(self.args, 'options_type', 'both')
        dr_str  = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [options_master] 해외옵션 종목마스터(focode/fostkcode){dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.download_options import OptionsMasterBatch
            batch = OptionsMasterBatch()
            self._disable_slack(batch)
            batch.run(option_type=opt_type, dry_run=dry_run)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "options master UPSERT 완료")
            self.logger.info(f"✔ options_master 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ options_master 실패: {e}", exc_info=True)
        return result

    def _run_futures_minute(self) -> StepResult:
        result   = StepResult("futures_minute")
        codes    = getattr(self.args, 'codes', None)
        unit     = getattr(self.args, 'unit', 1)
        dry_run  = getattr(self.args, 'dry_run', False)
        dr_str   = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [futures_minute] 해외선물 {unit}분봉 수집{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.futures_minute_batch import FuturesMinuteBatch
            batch = FuturesMinuteBatch()
            self._disable_slack(batch)
            batch.run(codes=codes, unit=unit, dry_run=dry_run)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, f"{unit}분봉 수집 완료")
            self.logger.info(f"✔ futures_minute 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ futures_minute 실패: {e}", exc_info=True)
        return result

    def _run_futures_master(self) -> StepResult:
        result  = StepResult("futures_master")
        dry_run = getattr(self.args, 'dry_run', False)
        dr_str  = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [futures_master] 해외선물 종목 마스터(ffcode.mst) 다운로드{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.download_futures import FuturesMasterBatch
            batch = FuturesMasterBatch()
            self._disable_slack(batch)
            batch.run(dry_run=dry_run)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "tb_futures_info UPSERT 완료")
            self.logger.info(f"✔ futures_master 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ futures_master 실패: {e}", exc_info=True)
        return result

    def _run_futures(self) -> StepResult:
        result   = StepResult("futures")
        codes    = getattr(self.args, 'codes', None)
        all_items = getattr(self.args, 'all_futures', False)
        dry_run  = getattr(self.args, 'dry_run', False)
        dr_str   = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [futures] 해외선물 현재가 수집 시작{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.futures_price_batch import FuturesPriceBatch
            batch = FuturesPriceBatch()
            self._disable_slack(batch)
            batch.run(codes=codes, all_items=all_items, dry_run=dry_run)
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, "tb_futures_price 저장 완료")
            self.logger.info(f"✔ futures 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ futures 실패: {e}", exc_info=True)
        return result

    def _run_us_master(self) -> StepResult:
        result    = StepResult("us_master")
        exchanges = getattr(self.args, 'us_exchanges', None)
        dry_run   = getattr(self.args, 'dry_run', False)
        dr_str    = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [us_master] 미국주식 종목 마스터 다운로드{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.download_us_stocks import UsStockMasterBatch
            batch = UsStockMasterBatch()
            self._disable_slack(batch)
            summary = batch.run(exchanges=exchanges, dry_run=dry_run) or {}
            elapsed = datetime.now() - t0
            result.set_ok(
                elapsed,
                f"tb_us_stock_info UPSERT 완료 (파싱 {summary.get('total_parsed', 0):,} · "
                f"저장 {summary.get('total_saved', 0):,})"
            )
            self.logger.info(f"✔ us_master 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ us_master 실패: {e}", exc_info=True)
        return result

    def _run_us_daily(self) -> StepResult:
        """미국주식 일봉.

        크론은 **07:00 KST** 다. 미국 정규장 마감이 서머타임 05:00 / 표준시 06:00 KST 라
        두 경우 모두 마감 뒤이고, 07:20 의 해외선물 분봉보다 앞이라 유량이 안 겹친다.
        """
        result    = StepResult("us_daily")
        exchanges = getattr(self.args, 'us_exchanges', None)
        symbols   = getattr(self.args, 'us_symbols', None)
        limit     = getattr(self.args, 'limit', None)
        dry_run   = getattr(self.args, 'dry_run', False)
        rate      = getattr(self.args, 'us_rate', 12.0) or 12.0
        back_days = getattr(self.args, 'us_max_back_days', None)
        dr_str    = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [us_daily] 미국주식 일봉 수집{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.us_daily_batch import UsDailyBatch
            batch = UsDailyBatch(rate_per_second=rate)
            self._disable_slack(batch)
            summary = batch.run(
                exchanges=exchanges, symbols=symbols, limit=limit,
                dry_run=dry_run, max_back_days=back_days,
            ) or {}
            elapsed = datetime.now() - t0
            result.set_ok(
                elapsed,
                f"us_daily_prices 수집 완료 (대상 {summary.get('targets', 0):,}종목 · "
                f"실패 {summary.get('failed', 0):,})"
            )
            self.logger.info(f"✔ us_daily 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ us_daily 실패: {e}", exc_info=True)
        return result

    def _run_kis_data(self, step: str) -> StepResult:
        """KIS 데이터 수집 (kis_market / kis_flow / kis_all_*). 본체는 batch_scripts/kis_data_batch.py.

        실패율이 기준을 넘거나 연속 실패로 중단되면 FAIL 로 올린다 —
        "OK 인데 0행" 이 다섯 달 반 숨어 있던 일을 되풀이하지 않으려고.
        """
        from batch_scripts.kis_data_batch import (
            DEFAULT_TOP,
            KisDataBatch,
            codes_for,
            fail_limit,
            kis_lock,
            summary_text,
        )
        from batch_scripts.kis_registry import KIS_EVENING_RATE

        result = StepResult(step)
        rate = getattr(self.args, "kis_rate", None) or KIS_EVENING_RATE
        t0 = datetime.now()
        try:
            with kis_lock() as acquired:
                if not acquired:
                    result.detail = "다른 KIS 수집 프로세스가 실행 중"  # status stays SKIP
                    return result
                top = getattr(self.args, "kis_top", None)
                summary = KisDataBatch(rate_per_second=rate).run(
                    step,
                    codes=codes_for(step, getattr(self.args, "codes", None)),
                    limit=getattr(self.args, "limit", None),
                    dry_run=getattr(self.args, "dry_run", False),
                    top=DEFAULT_TOP if top is None else top,
                )
            elapsed = datetime.now() - t0
            if summary.aborted or summary.write_failures or summary.fail_ratio > fail_limit(step):
                result.set_fail(elapsed, summary_text(summary))
            else:
                result.set_ok(elapsed, summary_text(summary))
        except Exception as e:  # noqa: BLE001 — step boundary: report and continue
            result.set_fail(datetime.now() - t0, str(e)[:120])
            self.logger.error(f"✘ {step} 실패: {e}", exc_info=True)
        return result

    def _run_us_backfill(self) -> StepResult:
        """미국주식 일봉의 **빈 구멍**을 처음부터 다시 긁는다.

        증분(`us_daily`)은 마지막 수집일 **다음부터만** 채운다. 그래서 앞이 비어 있는
        종목은 증분을 아무리 돌려도 영원히 안 메워진다 — 국내에 `backfill` 단계가
        따로 있는 것과 같은 이유다.
        """
        result     = StepResult("us_backfill")
        min_rows   = getattr(self.args, 'us_min_rows', 0) or 0
        stale_days = getattr(self.args, 'us_stale_days', 7) or 7
        limit      = getattr(self.args, 'limit', None)
        dry_run    = getattr(self.args, 'dry_run', False)
        rate       = getattr(self.args, 'us_rate', 12.0) or 12.0
        back_days  = getattr(self.args, 'us_max_back_days', None)
        dr_str     = " [DRY-RUN]" if dry_run else ""
        self.logger.info(f"▶ [us_backfill] 미국주식 일봉 구멍 메우기{dr_str}")
        t0 = datetime.now()
        try:
            from batch_scripts.us_daily_batch import UsDailyBatch
            batch = UsDailyBatch(rate_per_second=rate)
            if back_days is not None:
                batch.max_back_days = back_days or None
            self._disable_slack(batch)
            summary = batch.fill_gaps(min_rows=min_rows, stale_days=stale_days,
                                      limit=limit, dry_run=dry_run) or {}
            elapsed = datetime.now() - t0
            result.set_ok(
                elapsed,
                f"대상 {summary.get('targets', 0):,}종목 · 실패 {summary.get('failed', 0):,} · "
                f"남은 구멍 {summary.get('remaining', 0):,}"
            )
            self.logger.info(f"✔ us_backfill 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ us_backfill 실패: {e}", exc_info=True)
        return result

    def _run_shard(self) -> StepResult:
        """로그 월별 샤드를 미리 만들고, 보관 기간이 지난 것을 정리한다.

        분봉 파티션(`partition`)과 같은 이유로 매일 돈다 — 달이 바뀌는 그 순간에
        DDL 이 일어나지 않게 미리 만들어 둔다. 삭제는 `--log-retention-months` 를
        **명시할 때만** 한다. `DROP TABLE` 은 되돌릴 수 없다.
        """
        result    = StepResult("shard")
        ahead     = getattr(self.args, 'shard_months_ahead', 2) or 2
        retention = getattr(self.args, 'log_retention_months', None)
        self.logger.info(f"▶ [shard] 로그 샤드 점검 (앞으로 {ahead}개월 확보)")
        t0 = datetime.now()
        try:
            from db_utils.db_manager import engine
            from db_utils.shard_utils import (
                ensure_months_ahead, drop_old_shards, shard_stats,
            )
            from db_utils.db_info import APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD

            before = {s["table"] for s in shard_stats(engine, APP_LOG_TABLE_BASE)}
            ensured = ensure_months_ahead(
                engine, APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD, months_ahead=ahead)
            created = [t for t in ensured if t not in before]

            dropped = []
            if retention:
                report = drop_old_shards(
                    engine, APP_LOG_TABLE_BASE, retention_months=retention, apply=True)
                dropped = report["dropped"]

            stats = shard_stats(engine, APP_LOG_TABLE_BASE)
            total_mb = sum((s["mb"] or 0) for s in stats)
            elapsed = datetime.now() - t0
            detail = (
                (f"생성 {len(created)}개 ({', '.join(created)})" if created else "변경 없음")
                + (f", 삭제 {len(dropped)}개 ({', '.join(dropped)})" if dropped else "")
                + f" · 현재 샤드 {len(stats)}개 {total_mb:,.1f}MB"
            )
            result.set_ok(elapsed, detail)
            self.logger.info(f"✔ shard 완료 - {detail} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ shard 실패: {e}", exc_info=True)
        return result

    def _arg(self, name: str, default):
        """Option value, or `default` only when it was not given (an explicit 0 stays 0)."""
        value = getattr(self.args, name, None)
        return default if value is None else value

    def _run_kis_features(self) -> StepResult:
        """tb_kis_snapshot → 피처 표 ETL. 본체는 batch_scripts/kis_feature_etl.py.

        KIS 를 부르지 않으므로 kis_lock 을 잡지 않는다. 보관 정리(05:30)가 90일 지난 스냅샷을
        솎기 전에 매일 돌아야 한다 — 기본은 최근 7일 기준일만 다시 읽는다.
        """
        from zoneinfo import ZoneInfo

        from batch_scripts import kis_feature_etl as etl
        from db_utils.db_manager import engine

        result = StepResult("kis_features")
        today = datetime.now(ZoneInfo("Asia/Seoul")).date()
        start, end = etl.etl_window(today, self._arg("kis_etl_days", etl.ETL_LOOKBACK_DAYS))
        t0 = datetime.now()
        try:
            with engine.connect() as conn:
                etl.ensure_feature_tables(conn)
                report = etl.run_feature_etl(conn, start, end, codes=self._arg("codes", None))
            detail = f"{start}~{end} {report.summary()}"
            if report.failed:
                result.set_fail(datetime.now() - t0, detail[:ERROR_DETAIL_CHARS])
            else:
                result.set_ok(datetime.now() - t0, detail)
            self.logger.info(f"kis_features {detail}")
        except Exception as e:  # noqa: BLE001 — step boundary: report FAIL, keep the batch going
            result.set_fail(datetime.now() - t0, str(e)[:ERROR_DETAIL_CHARS])
            self.logger.error(f"✘ kis_features 실패: {e}", exc_info=True)
        return result

    def _backfill_once(self):
        import time as _time

        from batch_scripts import kis_feature_backfill as bf
        from batch_scripts.kis_data_batch import KisDataBatch

        return bf.run_feature_backfill(
            KisDataBatch(rate_per_second=self._arg("kis_rate", bf.BACKFILL_RATE)),
            codes=self._arg("codes", None),
            limit=self._arg("limit", None),
            days=self._arg("kis_backfill_days", bf.BACKFILL_DEFAULT_DAYS),
            minutes=self._arg("kis_backfill_minutes", bf.BACKFILL_DEFAULT_MINUTES),
            dry_run=self._arg("dry_run", False),
            monotonic=_time.monotonic,
        )

    def _run_kis_feature_backfill(self) -> StepResult:
        """피처 표 과거 백필. 본체는 batch_scripts/kis_feature_backfill.py.

        KIS 를 직접 부르므로 kis_lock 안에서, --kis-backfill-minutes 가 지나면 멈춘다 —
        잠금을 오래 쥐면 21:00/07:00 수집 단계가 SKIP 된다. 남은 일은 다음 실행이 이어받는다.
        """
        from batch_scripts.kis_data_batch import fail_limit, kis_lock, summary_text

        result = StepResult("kis_feature_backfill")
        t0 = datetime.now()
        try:
            with kis_lock() as acquired:
                if not acquired:
                    result.detail = "다른 KIS 수집 프로세스가 실행 중"  # status stays SKIP
                    return result
                out = self._backfill_once()
            s = out.summary
            detail = f"작업 {out.jobs:,} · 남은 {out.remaining:,} · {summary_text(s)}"
            if s.aborted or s.write_failures or s.fail_ratio > fail_limit("kis_feature_backfill"):
                result.set_fail(datetime.now() - t0, detail[:ERROR_DETAIL_CHARS])
            else:
                result.set_ok(datetime.now() - t0, detail)
            self.logger.info(f"kis_feature_backfill {detail}")
        except Exception as e:  # noqa: BLE001 — step boundary: report FAIL, keep the batch going
            result.set_fail(datetime.now() - t0, str(e)[:ERROR_DETAIL_CHARS])
            self.logger.error(f"✘ kis_feature_backfill 실패: {e}", exc_info=True)
        return result

    def _run_picks(self) -> StepResult:
        """전략별 당일 매수 후보 → tb_strategy_picks. 본체는 batch_scripts/strategy_picks.py.

        주문은 내지 않는다. trading-agent 의 전략 실행기가 15:10 에 이 표를 읽어 산다.
        전략 하나라도 실패하면 FAIL — 후보가 비면 그날은 아무것도 사지 않으므로 알림이 필요하다.
        """
        from batch_scripts.strategy_picks import StalePicksError, run_picks

        result = StepResult("picks")
        strategies = self._arg("strategy", None) or []
        dry_run = self._arg("dry_run", False)
        t0 = datetime.now()
        if not strategies:
            result.set_fail(timedelta(0), "--strategy 가 필요합니다 (예: --strategy custom_ma_cloud_volume)")
            self.logger.error(result.detail)
            return result

        details, failed = [], False
        for sid in strategies:
            try:
                out = run_picks(sid, dry_run=dry_run)
                details.append(out.summary)
                self.logger.info(f"✔ picks {out.summary}")
            except (StalePicksError, ValueError) as e:
                failed = True
                details.append(f"{sid}: {e}")
                self.logger.error(f"✘ picks {sid}: {e}")
            except Exception as e:  # noqa: BLE001 — 다음 전략은 계속 고른다
                failed = True
                details.append(f"{sid}: {type(e).__name__}")
                self.logger.error(f"✘ picks {sid} 실패: {e}", exc_info=True)

        detail = " / ".join(details)
        if failed:
            result.set_fail(datetime.now() - t0, detail[:ERROR_DETAIL_CHARS * 2])
        else:
            result.set_ok(datetime.now() - t0, detail)
        return result

    def _run_kis_retention(self) -> StepResult:
        """tb_kis_snapshot 보관 정책 적용. 정책 값은 batch_scripts/kis_retention.py.

        --dry-run 이면 같은 조건으로 COUNT 만 한다 (쓰기 락 없음 — 낮에 웹 UI 에서 눌러도 안전).
        """
        from zoneinfo import ZoneInfo

        from batch_scripts.kis_retention import count_purgeable, purge_snapshots
        from db_utils.db_manager import engine

        result = StepResult("kis_retention")
        dry_run = getattr(self.args, "dry_run", False)
        # Cutoffs follow the KST trading calendar regardless of the host time zone.
        today = datetime.now(ZoneInfo("Asia/Seoul")).date()
        t0 = datetime.now()
        try:
            with engine.connect() as conn:
                purge = count_purgeable if dry_run else purge_snapshots
                report = purge(conn, today)
            detail = (
                f"{'[DRY-RUN] 삭제 예정' if dry_run else '삭제'} {report.total:,}행 "
                f"(주별 솎음 {report.thinned:,} · 종목 만료 {report.expired_target:,} · "
                f"시장 만료 {report.expired_market:,})"
            )
            result.set_ok(datetime.now() - t0, detail)
            self.logger.info(f"✔ kis_retention {detail}")
        except Exception as e:
            result.set_fail(datetime.now() - t0, str(e)[:ERROR_DETAIL_CHARS])
            self.logger.error(f"✘ kis_retention 실패: {e}", exc_info=True)
        return result

    def _run_partition(self) -> StepResult:
        """분봉 테이블에 다음 달 파티션을 미리 확보한다.

        왜 매일 도는가: 파티션이 없는 날짜의 행은 pmax 로 흘러들어가고, 그러면 그 달은
        프루닝이 안 되는 거대 파티션이 된다. 한 번 섞이면 되돌리려고 REORGANIZE 를
        돌 때 수천만 행을 다시 써야 한다. 확보할 게 없으면 이 단계는 아무것도 하지
        않으므로(메타데이터 조회 한 번), 매일 돌려 놓치지 않는 편이 싸다.

        보관 기간 삭제는 기본으로 켜지 않는다. --retention-months 로 명시할 때만 지운다 —
        DROP PARTITION 은 수천만 행을 즉시 없애고 되돌릴 수 없다.
        """
        result = StepResult("partition")
        months_ahead = getattr(self.args, 'partition_months_ahead', 12) or 12
        retention = getattr(self.args, 'retention_months', None)
        self.logger.info(f"▶ [partition] 분봉 파티션 점검 (앞으로 {months_ahead}개월 확보)")
        t0 = datetime.now()
        try:
            from db_utils.migrations.partition_maintenance import maintain_partitions
            report = maintain_partitions(
                months_ahead=months_ahead,
                retention_months=retention,
                apply=True,
            )
            elapsed = datetime.now() - t0

            if report.get("skipped"):
                # 아직 파티션 테이블이 아니다. 재구축 전이라는 뜻이므로 실패가 아니다.
                result.set_ok(elapsed, "파티션 테이블이 아님 - 건너뜀")
                self.logger.info("… tb_minute_candles 가 아직 파티션 테이블이 아니다. 건너뛴다.")
                return result

            created = report.get("created") or []
            dropped = report.get("dropped") or []
            detail = (
                f"생성 {len(created)}개" + (f" ({', '.join(created)})" if created else "")
                + (f", 삭제 {len(dropped)}개 ({', '.join(dropped)})" if dropped else "")
            ) if (created or dropped) else "변경 없음 (여유 충분)"
            result.set_ok(elapsed, detail)
            self.logger.info(f"✔ partition 완료 - {detail} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ partition 실패: {e}", exc_info=True)
        return result

    def _run_backfill(self) -> StepResult:
        result = StepResult("backfill")
        market = getattr(self.args, 'market', 'all') or 'all'
        limit = getattr(self.args, 'limit', None)
        dry_run = getattr(self.args, 'dry_run', False)
        code = getattr(self.args, 'backfill_code', None)

        # 기준 시작일 결정
        start_str = getattr(self.args, 'backfill_start', None)
        if start_str:
            try:
                start_date = date.fromisoformat(start_str)
            except ValueError:
                result.set_fail(timedelta(0), f"날짜 형식 오류: {start_str} (YYYY-MM-DD 필요)")
                self.logger.error(result.detail)
                return result
        else:
            start_date = date.today() - timedelta(days=365)

        dr_str = " [DRY-RUN]" if dry_run else ""
        self.logger.info(
            f"▶ [5/5] 가격 백필 시작{dr_str}"
            f" (기준일: {start_date}, 시장: {market}, 코드: {code or '전체'}, 제한: {limit or '없음'})"
        )
        t0 = datetime.now()
        try:
            from batch_scripts.backfill_price import BackfillBatch
            batch = BackfillBatch()
            self._disable_slack(batch)
            batch.run(
                start_date=start_date,
                market=market,
                limit=limit,
                dry_run=dry_run,
                code=code,
            )
            elapsed = datetime.now() - t0
            result.set_ok(elapsed, f"백필 완료 (기준일: {start_date})")
            self.logger.info(f"✔ backfill 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ backfill 실패: {e}", exc_info=True)
        return result

    def _run_history(self) -> StepResult:
        """과거 방향으로 일봉 이력을 늘린다.

        backfill 과 다르다. backfill 은 **수집이 끊긴** 종목(MAX 날짜가 오래됨)을 찾고,
        이쪽은 **과거가 짧은** 종목(MIN 날짜가 늦음)을 찾는다. 매일 잘 들어오는
        종목이라도 2023 년치가 없으면 여기 걸린다.
        """
        result = StepResult("history")
        market = getattr(self.args, 'market', 'all') or 'all'
        limit = getattr(self.args, 'limit', None)
        dry_run = getattr(self.args, 'dry_run', False)
        code = getattr(self.args, 'backfill_code', None)

        start_str = getattr(self.args, 'history_start', None)
        if not start_str:
            result.set_fail(timedelta(0), "--history-start 가 필요합니다 (예: 2023-01-01)")
            self.logger.error(result.detail)
            return result
        try:
            history_start = date.fromisoformat(start_str)
        except ValueError:
            result.set_fail(timedelta(0), f"날짜 형식 오류: {start_str} (YYYY-MM-DD 필요)")
            self.logger.error(result.detail)
            return result

        dr_str = " [DRY-RUN]" if dry_run else ""
        self.logger.info(
            f"▶ 과거 이력 확장 시작{dr_str}"
            f" (목표 시작일: {history_start}, 시장: {market}, 코드: {code or '전체'}, 제한: {limit or '없음'})"
        )
        t0 = datetime.now()
        try:
            from batch_scripts.backfill_price import BackfillBatch
            batch = BackfillBatch()
            self._disable_slack(batch)
            summary = batch.extend_history(
                history_start=history_start,
                market=market,
                limit=limit,
                dry_run=dry_run,
                code=code,
            ) or {}
            elapsed = datetime.now() - t0
            result.set_ok(
                elapsed,
                f"이력 확장 완료 ({history_start} 기준) — 대상 {summary.get('total', 0)}종목 · "
                f"성공 {summary.get('success', 0)} · 저장 {summary.get('saved', 0):,}행"
            )
            self.logger.info(f"✔ history 완료{dr_str} ({elapsed})")
        except Exception as e:
            elapsed = datetime.now() - t0
            result.set_fail(elapsed, str(e)[:120])
            self.logger.error(f"✘ history 실패: {e}", exc_info=True)
        return result

    # ── 메인 실행 ───────────────────────────────────────────────

    def run(self):
        steps: list[str] = self.args.steps
        start_time = datetime.now()

        self._banner(
            f"종합 배치 시작  {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"  실행 단계: {' → '.join(steps)}"
        )
        # ① Slack 메시지 #1: 시작
        self._notify(
            f"*[배치 시작]* {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"단계: {' → '.join(steps)}"
        )

        step_funcs = {
            "download":        self._run_download,
            "daily":           self._run_daily,
            "technical":       self._run_technical,
            "minute":          self._run_minute,
            "backfill":        self._run_backfill,
            "history":         self._run_history,
            "futures":         self._run_futures,
            "futures_master":  self._run_futures_master,
            "options_master":  self._run_options_master,
            "futures_minute":  self._run_futures_minute,
            "partition":       self._run_partition,
            "us_master":       self._run_us_master,
            "us_daily":        self._run_us_daily,
            "us_backfill":     self._run_us_backfill,
            "shard":           self._run_shard,
            "kis_market":      functools.partial(self._run_kis_data, "kis_market"),
            "kis_all_market":  functools.partial(self._run_kis_data, "kis_all_market"),
            "kis_all_stock":   functools.partial(self._run_kis_data, "kis_all_stock"),
            "kis_all_us":      functools.partial(self._run_kis_data, "kis_all_us"),
            "kis_flow":        functools.partial(self._run_kis_data, "kis_flow"),
            "kis_retention":   self._run_kis_retention,
            "kis_features":    self._run_kis_features,
            "kis_feature_backfill": self._run_kis_feature_backfill,
            "picks":           self._run_picks,
        }

        for step in steps:
            func = step_funcs.get(step)
            if func is None:
                self.logger.warning(f"알 수 없는 단계: {step} -- 건너뜀")
                continue

            if self.on_progress:
                try:
                    self.on_progress("step_start", step)
                except Exception:
                    pass

            t0 = datetime.now()
            before = self._snapshot(step)
            result = func()
            t1 = datetime.now()

            # 단계가 OK 라도 데이터가 안 늘 수 있다. 증가분을 detail 에 붙여
            # 알림·이력 어디서든 "정말 일했나" 를 볼 수 있게 한다.
            delta = self._delta_text(before, self._snapshot(step))
            if delta:
                result.detail = f"{result.detail or ''}{delta}"
                if "추가 0행" in delta and result.status == "OK":
                    self.logger.warning(f"[{step}] OK 로 끝났지만 데이터가 늘지 않았다{delta}")

            self.results.append(result)
            self._persist_step(result, t0, t1)

            if self.on_progress:
                try:
                    self.on_progress("step_done", result)
                except Exception:
                    pass

            # 치명적 실패 시 후속 단계 중단 (download/daily 실패 시 technical 무의미)
            if result.status == "FAIL" and step in ("download", "daily") and not self.args.continue_on_error:
                self.logger.warning(f"[{step}] 실패로 인해 후속 배치 중단. --continue-on-error 옵션으로 강제 진행 가능.")
                # 남은 단계 SKIP 처리
                remaining = steps[steps.index(step) + 1:]
                for s in remaining:
                    r = StepResult(s)
                    r.detail = f"{step} 실패로 스킵"
                    self.results.append(r)
                    now = datetime.now()
                    self._persist_step(r, now, now)
                    if self.on_progress:
                        try:
                            self.on_progress("step_done", r)
                        except Exception:
                            pass
                break

        elapsed_total = datetime.now() - start_time
        self._print_summary(elapsed_total)

    def _print_summary(self, elapsed_total: timedelta):
        self._banner(f"종합 배치 완료  (소요: {elapsed_total})")

        ok_count   = sum(1 for r in self.results if r.status == "OK")
        fail_count = sum(1 for r in self.results if r.status == "FAIL")
        skip_count = sum(1 for r in self.results if r.status == "SKIP")

        lines = [
            "",
            "  단계별 결과:",
        ]
        for r in self.results:
            icon = "✔" if r.status == "OK" else ("✘" if r.status == "FAIL" else "–")
            elapsed_str = str(r.elapsed).split(".")[0] if r.elapsed else "-"
            lines.append(f"    {icon} {r.name:<12} {r.status:<4}  {elapsed_str}  {r.detail}")

        lines += [
            "",
            f"  성공: {ok_count}  실패: {fail_count}  스킵: {skip_count}",
            f"  총 소요: {elapsed_total}",
            "",
        ]

        for line in lines:
            self.logger.info(line)

        # ② Slack 메시지 #2: 종료
        self._notify(
            f"*[배치 종료]* 총 소요: {str(elapsed_total).split('.')[0]}"
        )

        # ③ Slack 메시지 #3: 결과
        step_lines = "\n".join(
            f"  {'✔' if r.status == 'OK' else ('✘' if r.status == 'FAIL' else '–')} "
            f"{r.name:<12} {r.status}  "
            f"{str(r.elapsed).split('.')[0] if r.elapsed else '-':>8}  {r.detail}"
            for r in self.results
        )
        self._notify(
            f"*[배치 결과]*\n"
            f"{step_lines}\n"
            f"성공 {ok_count} / 실패 {fail_count} / 스킵 {skip_count}"
        )


# ── CLI ─────────────────────────────────────────────────────────

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="종합 배치 실행기",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
단계 목록:
  download        종목 마스터 다운로드 (tb_kospi/kosdaq_stock_info)
  daily           일봉 가격 수집 (daily_stock_prices)
  technical       기술적 지표 + 캔들 패턴 계산
  minute          당일 분봉 수집 (tb_minute_candles)
  backfill        누락 가격 데이터 백필
  futures         해외선물 현재가 수집 (tb_futures_price)
  futures_master  해외선물 종목 마스터 다운로드 (tb_futures_info, ffcode.mst)
  options_master  해외옵션 종목 마스터 다운로드 (focode.mst / fostkcode.mst)
  futures_minute  해외선물 분봉 수집 (tb_futures_minute_candles)
  partition       분봉 월별 파티션 확보 (tb_minute_candles)
  us_master       미국주식 종목 마스터 다운로드 (tb_us_stock_info)
  us_daily        미국주식 일봉 수집 (us_daily_prices)
  us_backfill     미국주식 일봉 구멍 메우기 (빠진 종목 재수집)
  shard           로그 월별 샤드 확보·정리 (tb_app_log_YYYYMM)
  picks           전략 당일 매수 후보 선정 → tb_strategy_picks (--strategy 필요)

사용 예시:
  python batch_scripts/run_batch.py
  python batch_scripts/run_batch.py --steps download daily technical
  python batch_scripts/run_batch.py --steps technical --full --market KOSPI
  python batch_scripts/run_batch.py --steps backfill --backfill-start 2024-01-01
  python batch_scripts/run_batch.py --steps backfill --backfill-code 005930 --dry-run
  python batch_scripts/run_batch.py --steps minute --codes 005930 000660
  python batch_scripts/run_batch.py --steps futures
  python batch_scripts/run_batch.py --steps futures --codes ESMU25 NQMU25
  python batch_scripts/run_batch.py --steps futures --all-futures --dry-run
  python batch_scripts/run_batch.py --steps futures_master
  python batch_scripts/run_batch.py --steps futures_master --dry-run
  python batch_scripts/run_batch.py --steps options_master
  python batch_scripts/run_batch.py --steps options_master --options-type index
  python batch_scripts/run_batch.py --steps futures_minute --unit 5
  python batch_scripts/run_batch.py --steps futures_minute --codes ESMU25 NQMU25
  python batch_scripts/run_batch.py --steps us_master
  python batch_scripts/run_batch.py --steps us_daily
  python batch_scripts/run_batch.py --steps us_daily --us-exchanges NAS --limit 50
  python batch_scripts/run_batch.py --steps us_master us_daily --dry-run
  python batch_scripts/run_batch.py --steps us_backfill
  python batch_scripts/run_batch.py --steps us_backfill --dry-run
  python batch_scripts/run_batch.py --steps shard
  python batch_scripts/run_batch.py --steps shard --log-retention-months 6
  python batch_scripts/run_batch.py --steps picks --strategy custom_ma_cloud_volume
        """,
    )

    p.add_argument(
        '--steps',
        nargs='+',
        choices=ALL_STEPS,
        default=["download", "daily", "technical"],
        metavar='STEP',
        help=f"실행할 단계 (기본: download daily technical). 선택: {ALL_STEPS}",
    )
    p.add_argument(
        '--market',
        choices=['ALL', 'KOSPI', 'KOSDAQ', 'all', 'kospi', 'kosdaq'],
        default='ALL',
        help="처리 시장 (기본: ALL). technical/minute/backfill 단계에 적용",
    )
    p.add_argument(
        '--full',
        action='store_true',
        help="[technical] 마지막 계산일 무시하고 전체 재계산",
    )
    p.add_argument(
        '--codes',
        nargs='+',
        metavar='CODE',
        help="[technical/minute] 처리할 종목코드 직접 지정 (예: 005930 000660)",
    )
    p.add_argument(
        '--strategy',
        nargs='+',
        metavar='STRATEGY_ID',
        help="[picks] 후보를 고를 전략 id (tb_strategy_configs, 여러 개 가능). "
             "기본 스코어링 전략은 closing_price",
    )

    p.add_argument(
        '--max-back-days',
        type=int,
        metavar='N',
        help="[daily] 신규 종목을 역방향 수집할 때 최대 N일 과거까지만 (미지정=상장일까지). "
             "지표는 224거래일이면 계산되므로 처음 채울 때 500 정도로 두면 훨씬 빠르다",
    )

    # backfill 전용
    bf = p.add_argument_group('백필 옵션 (--steps backfill 사용 시)')
    bf.add_argument(
        '--backfill-start',
        metavar='YYYY-MM-DD',
        default=None,
        dest='backfill_start',
        help="백필 기준 시작일 (기본: 1년 전). 이 날짜보다 오래된 종목이 대상",
    )
    bf.add_argument(
        '--backfill-code',
        metavar='CODE',
        default=None,
        dest='backfill_code',
        help="특정 종목 코드만 백필 (예: 005930)",
    )
    bf.add_argument(
        '--history-start',
        metavar='YYYY-MM-DD',
        default=None,
        dest='history_start',
        help="--steps history 전용. 이 날짜까지 이력을 **과거 방향으로** 늘린다 "
             "(예: 2023-01-01). backfill 과 달리 최신 데이터가 멀쩡한 종목도 대상",
    )
    bf.add_argument(
        '--limit',
        type=int,
        default=None,
        metavar='N',
        help="[backfill] 처리할 최대 종목 수",
    )
    bf.add_argument(
        '--dry-run',
        action='store_true',
        dest='dry_run',
        help="[backfill] 대상 목록만 출력, 실제 수집 안 함",
    )

    # futures 전용
    ft = p.add_argument_group('해외선물/옵션 옵션 (--steps futures/options_master/futures_minute 사용 시)')
    ft.add_argument(
        '--all-futures',
        action='store_true',
        dest='all_futures',
        help='[futures] most_traded_yn 무관 tb_futures_info 전체 종목 수집',
    )
    ft.add_argument(
        '--options-type',
        choices=['index', 'stock', 'both'],
        default='both',
        dest='options_type',
        help='[options_master] index=지수옵션(focode.mst) stock=주식옵션(fostkcode.mst) (기본: both)',
    )
    ft.add_argument(
        '--unit',
        type=int,
        default=1,
        metavar='N',
        help='[futures_minute] 분봉 단위 -- 1/3/5/10/15/30/60 (기본: 1)',
    )

    # partition 전용
    pt = p.add_argument_group('파티션 옵션 (--steps partition 사용 시)')
    pt.add_argument(
        '--partition-months-ahead',
        type=int,
        default=12,
        metavar='N',
        dest='partition_months_ahead',
        help='[partition] 앞으로 N개월치 파티션을 확보한다 (기본: 12)',
    )
    pt.add_argument(
        '--retention-months',
        type=int,
        default=None,
        metavar='N',
        dest='retention_months',
        help='[partition] N개월보다 오래된 파티션을 DROP 한다. '
             '지정하지 않으면 지우지 않는다 -- 되돌릴 수 없으므로 기본은 끔',
    )

    # 미국주식 전용
    us = p.add_argument_group('미국주식 옵션 (--steps us_master/us_daily 사용 시)')
    us.add_argument(
        '--us-exchanges',
        nargs='+',
        metavar='EXCD',
        choices=['NAS', 'NYS', 'AMS'],
        default=None,
        dest='us_exchanges',
        help='[us_master/us_daily] 대상 거래소 (기본: NAS NYS AMS 전부)',
    )
    us.add_argument(
        '--us-symbols',
        nargs='+',
        metavar='SYM',
        default=None,
        dest='us_symbols',
        help='[us_daily] 특정 심볼만 수집 (예: AAPL MSFT)',
    )
    us.add_argument(
        '--us-rate',
        type=float,
        default=12.0,
        metavar='N',
        dest='us_rate',
        help='[us_daily] 초당 API 호출 수 (기본: 12 -- 실전 한도 20에 여유를 남긴다). '
             '유량은 앱키 단위라 봇/다른 배치와 나눠 쓴다',
    )
    kis = p.add_argument_group('KIS 데이터 옵션 (--steps kis_* 사용 시)')
    kis.add_argument(
        '--kis-rate',
        type=float,
        default=None,
        metavar='N',
        dest='kis_rate',
        help='[kis_*] 초당 API 호출 수 (기본: 12). 앱키 한도 20 을 봇/다른 배치와 나눠 쓴다',
    )
    kis.add_argument(
        '--kis-top',
        type=int,
        default=None,
        metavar='N',
        dest='kis_top',
        help='[kis_all_stock/kis_all_us] 거래대금 상위 N 종목 (기본: 200, 0=전체 — 수 시간 걸림)',
    )
    kis.add_argument(
        '--kis-etl-days',
        type=int,
        default=None,
        metavar='N',
        dest='kis_etl_days',
        help='[kis_features] 최근 N 일 기준일의 스냅샷을 다시 읽는다 (기본: 7, 0=전체)',
    )
    kis.add_argument(
        '--kis-backfill-days',
        type=int,
        default=None,
        metavar='N',
        dest='kis_backfill_days',
        help='[kis_feature_backfill] 기준일로부터 N 일 전까지 거슬러 받는다 (기본: 730)',
    )
    kis.add_argument(
        '--kis-backfill-minutes',
        type=float,
        default=None,
        metavar='N',
        dest='kis_backfill_minutes',
        help='[kis_feature_backfill] N 분이 지나면 멈추고 다음 실행이 이어받는다 (기본: 300)',
    )
    us.add_argument(
        '--us-min-rows',
        type=int,
        default=0,
        metavar='N',
        dest='us_min_rows',
        help='[us_backfill] 행 수가 N 미만인 종목도 구멍으로 본다. 기본 0=안 봄 -- '
             '최근 상장 종목은 API 에 과거가 아예 없어서 몇 번을 돌려도 짧다',
    )
    us.add_argument(
        '--us-stale-days',
        type=int,
        default=7,
        metavar='N',
        dest='us_stale_days',
        help='[us_backfill] 최근 수집이 N일보다 오래된 종목도 구멍으로 본다 (기본: 7)',
    )
    us.add_argument(
        '--us-max-back-days',
        type=int,
        default=None,
        metavar='N',
        dest='us_max_back_days',
        help='[us_daily] 신규 종목을 과거로 몇 일까지 긁을지 (기본: 800). '
             '전 이력을 긁으면 종목당 30~40 왕복이라 몇 시간이 걸린다',
    )

    # 샤드 전용
    sh = p.add_argument_group('로그 샤드 옵션 (--steps shard 사용 시)')
    sh.add_argument(
        '--shard-months-ahead',
        type=int,
        default=2,
        metavar='N',
        dest='shard_months_ahead',
        help='[shard] 앞으로 N개월치 로그 샤드를 미리 만든다 (기본: 2)',
    )
    sh.add_argument(
        '--log-retention-months',
        type=int,
        default=None,
        metavar='N',
        dest='log_retention_months',
        help='[shard] N개월보다 오래된 로그 샤드를 DROP 한다. '
             '지정하지 않으면 지우지 않는다 -- 되돌릴 수 없으므로 기본은 끔',
    )

    p.add_argument(
        '--continue-on-error',
        action='store_true',
        dest='continue_on_error',
        help="download/daily 실패 시에도 후속 단계 강제 진행",
    )

    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    runner = BatchRunner(args)
    runner.run()
