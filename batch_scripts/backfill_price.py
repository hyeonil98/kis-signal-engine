"""
주식 가격 데이터 백필 배치
근 1년 간 수집이 안 된 종목의 OHLCV 데이터를 KIS API를 통해 재수집합니다.

실행 예:
  # 기본 (1년 전 기준, 전체 시장)
  python batch_scripts/backfill_price.py

  # 특정 날짜 기준
  python batch_scripts/backfill_price.py --start 2024-01-01

  # KOSPI만, 최대 200종목
  python batch_scripts/backfill_price.py --market kospi --limit 200

  # 실행 없이 대상 종목만 확인
  python batch_scripts/backfill_price.py --dry-run

  # 특정 종목만
  python batch_scripts/backfill_price.py --code 005930
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta

from sqlalchemy import text

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from batch_scripts.daily_stock_batch import DailyStockBatch, ChartData
from batch_scripts.base_batch import KIS_API_SLEEP
from db_utils.db_info import (
    KOSPI_TABLE,
    KOSDAQ_TABLE,
    DAILY_STOCK_PRICE_TABLE,
    CREATE_DAILY_STOCK_PRICES,
    UPSERT_DAILY_STOCK_PRICES,
)

# ── 상수 ──────────────────────────────────────────────────────────
FETCH_DAYS = 99   # API 1회 최대 조회 일수
# API_SLEEP는 base_batch.KIS_API_SLEEP 사용 (0.2s = 초당 5건)


# ── 백필 대상 조회 SQL ────────────────────────────────────────────
_SELECT_STOCKS_NEEDING_BACKFILL = f"""
    SELECT
        k.short_code,
        k.korean_name,
        'KOSPI' AS market,
        MAX(p.stck_bsop_date) AS last_date
    FROM {KOSPI_TABLE} k
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON k.short_code = p.short_code
    GROUP BY k.short_code, k.korean_name
    HAVING last_date IS NULL OR last_date < :threshold
    UNION ALL
    SELECT
        kd.short_code,
        kd.korean_name,
        'KOSDAQ' AS market,
        MAX(p.stck_bsop_date) AS last_date
    FROM {KOSDAQ_TABLE} kd
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON kd.short_code = p.short_code
    GROUP BY kd.short_code, kd.korean_name
    HAVING last_date IS NULL OR last_date < :threshold
    ORDER BY last_date IS NULL DESC, last_date ASC
"""

_SELECT_STOCKS_NEEDING_BACKFILL_KOSPI = f"""
    SELECT
        k.short_code,
        k.korean_name,
        'KOSPI' AS market,
        MAX(p.stck_bsop_date) AS last_date
    FROM {KOSPI_TABLE} k
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON k.short_code = p.short_code
    GROUP BY k.short_code, k.korean_name
    HAVING last_date IS NULL OR last_date < :threshold
    ORDER BY last_date IS NULL DESC, last_date ASC
"""

_SELECT_STOCKS_NEEDING_BACKFILL_KOSDAQ = f"""
    SELECT
        kd.short_code,
        kd.korean_name,
        'KOSDAQ' AS market,
        MAX(p.stck_bsop_date) AS last_date
    FROM {KOSDAQ_TABLE} kd
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON kd.short_code = p.short_code
    GROUP BY kd.short_code, kd.korean_name
    HAVING last_date IS NULL OR last_date < :threshold
    ORDER BY last_date IS NULL DESC, last_date ASC
"""

# ── 과거로 이력을 늘리는 대상 조회 ────────────────────────────────
# 위의 백필들은 **MAX(날짜)가 오래된** 종목(= 수집이 끊긴 종목)을 찾는다.
# 그런데 "최신까지 잘 들어오지만 과거가 짧은" 종목은 거기 안 걸린다.
# 실제로 2023~2024 가 1,300종목뿐이었던 건 이 경로가 없어서였다 —
# 전 종목의 MAX 가 어제라서 백필 대상이 0건으로 나왔다.
# 그래서 MIN(날짜)를 보고 고른다.
_SELECT_STOCKS_NEEDING_HISTORY = f"""
    SELECT short_code, korean_name, market, first_date
    FROM (
        SELECT k.short_code, k.korean_name, 'KOSPI' AS market,
               MIN(p.stck_bsop_date) AS first_date
        FROM {KOSPI_TABLE} k
        LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON k.short_code = p.short_code
        GROUP BY k.short_code, k.korean_name
        UNION ALL
        SELECT kd.short_code, kd.korean_name, 'KOSDAQ' AS market,
               MIN(p.stck_bsop_date) AS first_date
        FROM {KOSDAQ_TABLE} kd
        LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON kd.short_code = p.short_code
        GROUP BY kd.short_code, kd.korean_name
    ) t
    WHERE (first_date IS NULL OR first_date > :history_start)
      AND (:market = 'all' OR LOWER(market) = :market)
      -- 6자리 숫자만 = 실제 주권. 마스터 테이블에는 펀드(F70...)·ELW(J06...) 코드도
      -- 섞여 있는데, 이것들은 일봉 API 가 늘 빈 응답을 준다. 걸러 내지 않으면
      -- 289개 코드 × 14청크 ≈ 4,000회를 허공에 쓴다.
      AND short_code REGEXP '^[0-9]{{6}}$'
    ORDER BY first_date IS NULL DESC, first_date DESC
"""

_SELECT_SINGLE_STOCK = f"""
    SELECT
        COALESCE(k.korean_name, kd.korean_name) AS korean_name,
        CASE WHEN k.short_code IS NOT NULL THEN 'KOSPI' ELSE 'KOSDAQ' END AS market,
        MAX(p.stck_bsop_date) AS last_date
    FROM (SELECT :code AS sc) s
    LEFT JOIN {KOSPI_TABLE} k ON k.short_code = s.sc
    LEFT JOIN {KOSDAQ_TABLE} kd ON kd.short_code = s.sc
    LEFT JOIN {DAILY_STOCK_PRICE_TABLE} p ON p.short_code = s.sc
    GROUP BY k.korean_name, kd.korean_name, k.short_code
    LIMIT 1
"""


class BackfillBatch(DailyStockBatch):
    """
    가격 데이터 백필 배치
    DailyStockBatch의 토큰 관리·API 호출·DB 저장 로직을 재사용합니다.
    """

    def __init__(self):
        super().__init__()

    # ── 대상 종목 조회 ──────────────────────────────────────────

    def get_target_stocks(
        self,
        threshold: date,
        market: str = 'all',
        limit: int | None = None,
        code: str | None = None,
    ) -> list[dict]:
        """백필 대상 종목 목록 반환"""
        try:
            with self.engine.connect() as conn:
                if code:
                    row = conn.execute(text(_SELECT_SINGLE_STOCK), {"code": code}).fetchone()
                    if not row or (row[0] is None and row[1] is None):
                        self.logger.warning(f"[{code}] 종목 정보를 찾을 수 없습니다")
                        return []
                    last_date = row[2]
                    if last_date and last_date >= threshold:
                        self.logger.info(f"[{code}] 이미 최신 상태 (마지막: {last_date})")
                        return []
                    return [{"short_code": code, "korean_name": row[0] or code,
                             "market": row[1] or "UNKNOWN", "last_date": last_date}]

                if market == 'kospi':
                    sql = _SELECT_STOCKS_NEEDING_BACKFILL_KOSPI
                elif market == 'kosdaq':
                    sql = _SELECT_STOCKS_NEEDING_BACKFILL_KOSDAQ
                else:
                    sql = _SELECT_STOCKS_NEEDING_BACKFILL

                result = conn.execute(text(sql), {"threshold": threshold})
                rows = result.fetchall()

            stocks = [
                {
                    "short_code":  r[0],
                    "korean_name": r[1],
                    "market":      r[2],
                    "last_date":   r[3],   # date or None
                }
                for r in rows
            ]

            if limit:
                stocks = stocks[:limit]

            return stocks

        except Exception as e:
            self.logger.error(f"대상 조회 실패: {e}", exc_info=True)
            return []

    def get_stocks_needing_history(
        self,
        history_start: date,
        market: str = 'all',
        limit: int | None = None,
        code: str | None = None,
    ) -> list[dict]:
        """이력이 history_start 까지 닿지 않는 종목 목록.

        (최신 데이터는 멀쩡해도 과거가 짧은 종목이 여기 걸린다)
        """
        try:
            with self.engine.connect() as conn:
                if code:
                    row = conn.execute(text(_SELECT_SINGLE_STOCK), {"code": code}).fetchone()
                    if not row or (row[0] is None and row[1] is None):
                        self.logger.warning(f"[{code}] 종목 정보를 찾을 수 없습니다")
                        return []
                    first = conn.execute(
                        text(f"SELECT MIN(stck_bsop_date) FROM {DAILY_STOCK_PRICE_TABLE} "
                             f"WHERE short_code = :c"), {"c": code}).scalar()
                    if first is not None and first <= history_start:
                        self.logger.info(f"[{code}] 이미 {first} 까지 있음 — skip")
                        return []
                    return [{"short_code": code, "korean_name": row[0] or code,
                             "market": row[1] or "UNKNOWN", "first_date": first}]

                rows = conn.execute(
                    text(_SELECT_STOCKS_NEEDING_HISTORY),
                    {"history_start": history_start, "market": market.lower()},
                ).fetchall()

            stocks = [{"short_code": r[0], "korean_name": r[1],
                       "market": r[2], "first_date": r[3]} for r in rows]
            return stocks[:limit] if limit else stocks

        except Exception as e:
            self.logger.error(f"이력 확장 대상 조회 실패: {e}", exc_info=True)
            return []

    # ── 단일 종목 백필 ──────────────────────────────────────────

    def backfill_stock(
        self,
        short_code:  str,
        korean_name: str,
        last_date:   date | None,
        start_date:  date,
        end_date:    date,
    ) -> tuple[int, int]:
        """
        단일 종목 가격 백필.
        Returns: (api_calls, saved_rows)
        """
        # 수집 시작일: DB 마지막 날짜 다음날 or start_date 중 늦은 날
        fetch_from = start_date
        if last_date is not None:
            next_day = last_date + timedelta(days=1)
            fetch_from = max(next_day, start_date)

        if fetch_from > end_date:
            self.logger.info(f"[{short_code}] 이미 최신 상태 — skip")
            return 0, 0

        api_calls         = 0
        saved_rows        = 0
        cursor            = fetch_from
        consecutive_fail  = 0
        consecutive_empty = 0
        MAX_CONSEC_FAIL   = 2  # 연속 N회 실패 시 해당 종목 전체 skip
        # 응답은 성공인데 데이터가 계속 비는 코드가 있다(펀드·ELW·상장 전 구간).
        # 이건 '실패'로 안 세지기 때문에 예전에는 구간 끝까지 전부 호출했다.
        MAX_CONSEC_EMPTY  = 3

        self.logger.info(
            f"[{korean_name}({short_code})] 백필 시작: {fetch_from} ~ {end_date}"
            f"  (DB 마지막: {last_date or '없음'})"
        )

        while cursor <= end_date:
            chunk_end = min(cursor + timedelta(days=FETCH_DAYS - 1), end_date)

            self._check_token()
            data = self._fetch_chart_data(
                short_code,
                cursor.strftime('%Y%m%d'),
                chunk_end.strftime('%Y%m%d'),
            )
            api_calls += 1

            if data is None:
                consecutive_fail += 1
                self.logger.error(
                    f"[{short_code}] API 실패 ({cursor}~{chunk_end}) "
                    f"— 연속 {consecutive_fail}회"
                )
                if consecutive_fail >= MAX_CONSEC_FAIL:
                    self.logger.warning(
                        f"[{short_code}] 연속 {consecutive_fail}회 API 실패 "
                        f"— 상장폐지/잘못된 코드로 판단, 종목 전체 skip"
                    )
                    break
                cursor = chunk_end + timedelta(days=1)
                continue

            consecutive_fail = 0  # 성공 시 초기화

            chart = ChartData(data)
            output2 = chart.get_output2()

            if not output2:
                consecutive_empty += 1
                self.logger.info(
                    f"[{short_code}] {cursor}~{chunk_end}: output2 없음 "
                    f"— 연속 {consecutive_empty}회"
                )
                if consecutive_empty >= MAX_CONSEC_EMPTY:
                    self.logger.info(
                        f"[{short_code}] 연속 {consecutive_empty}구간 빈 응답 "
                        f"— 일봉이 없는 코드로 보고 종목 전체 skip"
                    )
                    break
                cursor = chunk_end + timedelta(days=1)
                continue

            consecutive_empty = 0
            records = chart.output2_model(short_code)
            self._save_output2_records(records, short_code)
            saved_rows += len(records)
            self.logger.info(
                f"[{short_code}] {cursor}~{chunk_end}: {len(records)}건 저장"
            )

            cursor = chunk_end + timedelta(days=1)

        return api_calls, saved_rows

    # ── DB 저장 (output2 레코드 리스트) ────────────────────────

    def _save_output2_records(self, records: list[dict], short_code: str):
        """output2_model() 결과를 DB에 upsert"""
        if not records:
            return
        try:
            with self.engine.begin() as conn:
                conn.execute(text(CREATE_DAILY_STOCK_PRICES))
                conn.execute(text(UPSERT_DAILY_STOCK_PRICES), records)
        except Exception as e:
            self.logger.error(f"[{short_code}] DB 저장 실패: {e}", exc_info=True)
            raise

    # ── 과거 이력 확장 실행 ────────────────────────────────────

    def extend_history(
        self,
        history_start: date,
        market:  str = 'all',
        limit:   int | None = None,
        dry_run: bool = False,
        code:    str | None = None,
        on_progress=None,
    ):
        """이력이 짧은 종목을 **과거 방향으로** 채운다.

        각 종목은 history_start ~ (현재 가진 가장 오래된 날 - 1일) 구간만 받는다.
        이미 있는 구간은 다시 안 받으므로 API 호출이 낭비되지 않는다.
        """
        run_start = datetime.now()
        self.logger.info("=" * 60)
        self.logger.info(f"  과거 이력 확장 시작  {run_start:%Y-%m-%d %H:%M:%S}")
        self.logger.info(f"  목표 시작일: {history_start} | 시장: {market} | 제한: {limit or '없음'}"
                         + (" | DRY-RUN" if dry_run else ""))
        self.logger.info("=" * 60)

        stocks = self.get_stocks_needing_history(history_start, market, limit, code)
        total = len(stocks)
        if total == 0:
            self.logger.info(f"모든 종목이 이미 {history_start} 까지 이력을 갖고 있습니다.")
            print(f"이력 확장 대상 없음 — 모든 종목이 이미 {history_start} 까지 있습니다.")
            return {"total": 0, "success": 0, "failed": 0, "saved": 0, "api": 0}

        self.logger.info(f"이력 확장 대상: {total}종목")

        # 배치 로거는 콘솔 출력이 꺼져 있다. CLI 로 돌렸을 때 아무것도 안 보이면
        # 멈춘 건지 대상이 없는 건지 알 수 없으므로 여기서는 직접 찍는다.
        print(f"\n{'='*68}")
        print(f"이력 확장 대상: {total}종목  (목표 시작일 {history_start})")
        print(f"{'#':>4}  {'코드':<10}  {'종목명':<18}  {'시장':<6}  현재 최초일")
        print(f"{'-'*68}")
        for i, s in enumerate(stocks[:10], 1):
            print(f"{i:>4}  {s['short_code']:<10}  {(s['korean_name'] or '')[:18]:<18}  "
                  f"{s['market']:<6}  {s['first_date'] or '없음(신규)'}")
        if total > 10:
            print(f"{'…':>4}  외 {total - 10}종목")
        print(f"{'='*68}\n")

        if dry_run:
            self.logger.info("DRY-RUN: 실제 수집은 하지 않습니다.")
            print("DRY-RUN 모드: 실제 수집을 수행하지 않습니다.")
            return {"total": total, "success": 0, "failed": 0, "saved": 0, "api": 0}

        self._check_token()
        total_api = total_saved = success = failed = skipped = 0

        for i, s in enumerate(stocks, 1):
            short_code, korean_name = s['short_code'], s['korean_name']
            first = s['first_date']
            # 이미 가진 가장 오래된 날 바로 전날까지만 받는다.
            # 이력이 아예 없으면 오늘까지 전부 받는다.
            end = (first - timedelta(days=1)) if first else date.today()
            if end < history_start:
                skipped += 1
                continue

            try:
                api_calls, saved = self.backfill_stock(
                    short_code  = short_code,
                    korean_name = korean_name,
                    last_date   = None,          # 구간을 직접 지정한다
                    start_date  = history_start,
                    end_date    = end,
                )
                total_api   += api_calls
                total_saved += saved
                success     += 1
                self.logger.info(f"[{i}/{total}] {korean_name}({short_code}) 완료 "
                                 f"— {history_start}~{end}  API {api_calls}회 / 저장 {saved}건")
            except Exception as e:
                failed += 1
                self.logger.error(f"[{i}/{total}] {korean_name}({short_code}) 실패: {e}",
                                  exc_info=True)

            if on_progress:
                try:
                    on_progress(i, total, short_code)
                except Exception:
                    pass   # 진행률 보고가 배치를 멈추면 안 된다

        elapsed = datetime.now() - run_start
        self.logger.info("=" * 60)
        self.logger.info(f"  이력 확장 완료  |  성공: {success}  실패: {failed}  "
                         f"skip: {skipped}  API: {total_api}회  저장: {total_saved}건  "
                         f"소요: {elapsed}")
        self.logger.info("=" * 60)
        print(f"\n이력 확장 완료 — 성공 {success} · 실패 {failed} · skip {skipped} · "
              f"API {total_api:,}회 · 저장 {total_saved:,}행 · 소요 {elapsed}")
        return {"total": total, "success": success, "failed": failed,
                "saved": total_saved, "api": total_api}

    # ── 메인 실행 ──────────────────────────────────────────────

    def run(
        self,
        start_date: date,
        market:     str  = 'all',
        limit:      int  | None = None,
        dry_run:    bool = False,
        code:       str  | None = None,
    ):
        run_start  = datetime.now()
        today      = date.today()
        threshold  = start_date   # 이 날보다 이전 데이터면 백필 대상

        self.logger.info("=" * 60)
        self.logger.info(
            f"  주식 가격 백필 배치 시작  {run_start:%Y-%m-%d %H:%M:%S}"
        )
        self.logger.info(
            f"  기준일: {threshold} | 시장: {market} | 제한: {limit or '없음'}"
            + (" | DRY-RUN" if dry_run else "")
        )
        self.logger.info("=" * 60)

        # 대상 조회
        stocks = self.get_target_stocks(threshold, market, limit, code)
        total  = len(stocks)

        if total == 0:
            self.logger.info("백필 대상 종목이 없습니다.")
            return

        self.logger.info(f"백필 대상: {total}종목")

        # 대상 종목 미리보기
        print(f"\n{'='*65}")
        print(f"{'#':>4}  {'코드':<8}  {'종목명':<16}  {'시장':<6}  {'DB 마지막':<12}  {'수집시작'}")
        print(f"{'-'*65}")
        for i, s in enumerate(stocks, 1):
            ld      = s['last_date']
            ld_str  = str(ld) if ld else '없음(신규)'
            # 수집 시작 = DB마지막 다음날 or start_date 중 늦은 것
            fs = max(start_date, ld + timedelta(days=1)) if ld else start_date
            print(f"{i:>4}  {s['short_code']:<8}  {s['korean_name']:<16}  {s['market']:<6}  {ld_str:<12}  {fs}")
        print(f"{'='*65}\n")

        if dry_run:
            self.logger.info("DRY-RUN 모드: 실제 수집을 수행하지 않습니다.")
            return

        # 백필 실행
        total_api   = 0
        total_saved = 0
        success     = 0
        failed      = 0

        self._check_token()   # 시작 전 토큰 확인

        for i, s in enumerate(stocks, 1):
            short_code  = s['short_code']
            korean_name = s['korean_name']
            last_date   = s['last_date']

            self.logger.info(
                f"[{i}/{total}] {korean_name}({short_code}) 백필 시작"
            )

            try:
                api_calls, saved = self.backfill_stock(
                    short_code  = short_code,
                    korean_name = korean_name,
                    last_date   = last_date,
                    start_date  = start_date,
                    end_date    = today,
                )
                total_api   += api_calls
                total_saved += saved
                success     += 1
                self.logger.info(
                    f"[{i}/{total}] {korean_name}({short_code}) 완료"
                    f" — API {api_calls}회 / 저장 {saved}건"
                )
            except Exception as e:
                failed += 1
                self.logger.error(
                    f"[{i}/{total}] {korean_name}({short_code}) 실패: {e}",
                    exc_info=True,
                )

        elapsed = datetime.now() - run_start
        self.logger.info("=" * 60)
        self.logger.info(
            f"  백필 완료  |  성공: {success}  실패: {failed}  "
            f"API: {total_api}회  저장: {total_saved}건  소요: {elapsed}"
        )
        self.logger.info("=" * 60)


# ── CLI ────────────────────────────────────────────────────────

def _parse_args():
    p = argparse.ArgumentParser(description="주식 가격 데이터 백필 배치")

    p.add_argument(
        '--start', default=None,
        help="수집 기준 시작일 YYYY-MM-DD (기본: 1년 전). 이 날짜보다 오래된 종목이 대상입니다.",
    )
    p.add_argument(
        '--market', choices=['all', 'kospi', 'kosdaq'], default='all',
        help="대상 시장 (기본: all)",
    )
    p.add_argument(
        '--limit', type=int, default=None,
        help="처리할 최대 종목 수 (기본: 무제한). 테스트 시 10~50 권장.",
    )
    p.add_argument(
        '--code', default=None,
        help="특정 종목 코드만 백필 (예: 005930). 지정 시 --market, --limit 무시.",
    )
    p.add_argument(
        '--dry-run', action='store_true',
        help="실제 수집 없이 대상 종목만 출력합니다.",
    )
    p.add_argument(
        '--history-start', default=None,
        help="과거 이력 확장 모드. 이 날짜까지 이력이 없는 종목을 **과거 방향으로** 채웁니다. "
             "(예: --history-start 2023-01-01). 기본 백필과 달리 최신 데이터가 멀쩡한 종목도 대상입니다.",
    )
    return p.parse_args()


if __name__ == '__main__':
    args = _parse_args()

    # 시작일 계산
    if args.start:
        try:
            start_date = date.fromisoformat(args.start)
        except ValueError:
            print(f"날짜 형식 오류: {args.start}  (YYYY-MM-DD 형식으로 입력하세요)")
            sys.exit(1)
    else:
        start_date = date.today() - timedelta(days=365)

    batch = BackfillBatch()

    if args.history_start:
        try:
            hs = date.fromisoformat(args.history_start)
        except ValueError:
            print(f"날짜 형식 오류: {args.history_start}  (YYYY-MM-DD 형식으로 입력하세요)")
            sys.exit(1)
        batch.extend_history(
            history_start = hs,
            market        = args.market,
            limit         = args.limit,
            dry_run       = args.dry_run,
            code          = args.code,
        )
    else:
        batch.run(
            start_date = start_date,
            market     = args.market,
            limit      = args.limit,
            dry_run    = args.dry_run,
            code       = args.code,
        )
