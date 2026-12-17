"""과거 분봉 소급 수집 배치 (KIS API: inquire-time-dailychartprice)

왜 따로 있나 — 당일 API 는 과거를 못 준다
------------------------------------------
`minute_chart_batch` 가 쓰는 `FHKST03010200` 은 '주식**당일**분봉조회'라
날짜 파라미터가 없다. 그래서 배치가 못 돈 날은 영영 빈다.
실제로 2025-09 ~ 2026-03 이 통째로 비었고 2026-04·07 도 결손이었다.

`FHKST03010230` 은 '주식**일별**분봉조회'라 날짜를 받는다. 2026-09-13 기준
**2025-09-02 까지** 돌려주는 것을 실측으로 확인했다(그 이전은 0건).

한 번 호출에 기준시각 이전 **120분**이 온다. 09:00~15:30(391분)을 덮으려면
기준시각을 11:00 / 13:00 / 15:00 / 15:30 으로 나눠 4번 부른다.

비용
----
결손 169영업일 × 4,603종목 × 4회 = 311만 회 ≈ **173시간**. 전 종목은 비현실적이다.
전략 유니버스가 거래대금 상위라 `--top` 으로 좁혀 쓴다
(상위 300종목이면 약 11시간, 500종목이면 약 19시간).

실행:
  python batch_scripts/minute_history_batch.py --dry-run
  python batch_scripts/minute_history_batch.py --top 300
  python batch_scripts/minute_history_batch.py --codes 005930 000660 --from 2026-07-01
  python batch_scripts/minute_history_batch.py --top 300 --repair   # 종가 NULL 복구

종가가 NULL 인 문제
------------------
적재된 1.41억 행은 **종가(`stck_clpr`)가 전부 NULL** 이다. KIS 분봉은 종가를
`stck_prpr`(현재가)로 주는데 예전 코드가 응답에서도 `stck_clpr` 을 찾았다.
2026-09-13 에 `minute_chart_batch._to_records` 를 고쳤으므로 **앞으로 받는 건 정상**이고,
이미 적재된 것은 `--repair` 로 다시 받아 UPSERT 로 덮어야 한다 (소급 한계 안쪽만).
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date, datetime, timedelta

from sqlalchemy import text

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from batch_scripts.base_batch import KIS_API_SLEEP
from batch_scripts.minute_chart_batch import MinuteChartBatch
from common_utils.log_config import set_logging
from db_utils.db_info import CREATE_MINUTE_CANDLES, UPSERT_MINUTE_CANDLE

LOG_TYPE = "minute_history_batch"

# 한 번에 기준시각 이전 120분이 오므로 이 네 시각이면 09:01~15:30 이 덮인다
# (겹침은 UPSERT 로 흡수).
#
# **이 API 로는 못 받는 11분이 있다** — 실측(005930, 2026-09-11):
#   · 09:00      : 앵커를 091000 으로 줘야 온다 (호출이 25% 늘어난다)
#   · 15:20~15:29: 어떤 앵커로도 안 온다. 종가 단일가 구간이라 연속체결이 없다.
# 당일 API(FHKST03010200)는 이 구간을 직전가로 메운 행을 주므로 391건이고,
# 여기서는 380건이 된다. 쓰는 곳(13:50~14:50 거래량 급등 필터)과 무관해서
# 앵커를 늘려 값을 더 치르지 않았다.
ANCHOR_HOURS = ("110000", "130000", "150000", "153000")

# 2026-09-13 실측 한계. API 가 더 과거를 주기 시작하면 넓히면 된다.
DEFAULT_FROM = date(2025, 9, 2)


class MinuteHistoryBatch(MinuteChartBatch):
    """과거 분봉 소급 수집.

    토큰 관리·레코드 변환·저장은 MinuteChartBatch 것을 그대로 쓴다.
    다른 건 **호출하는 TR 과 날짜 파라미터**뿐이다.
    """

    def __init__(self, market: str = 'ALL'):
        super().__init__(market=market)
        self.logger = set_logging(log_type=LOG_TYPE, enable_console=True)
        api_url = os.getenv("API_URL")
        self.api_url = api_url + "/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice"
        self.tr_id = "FHKST03010230"

    # ── 대상 ──────────────────────────────────────────────────

    def missing_days(self, since: date) -> list[date]:
        """분봉이 있어야 하는데 **한 종목도 없는** 영업일.

        영업일 목록은 일봉에서 가져온다 — 달력으로 계산하면 휴장일을 헛짚는다.
        """
        with self.engine.connect() as conn:
            return [r[0] for r in conn.execute(text("""
                SELECT d.dt FROM (
                    SELECT DISTINCT stck_bsop_date AS dt FROM daily_stock_prices
                    WHERE stck_bsop_date >= :since
                ) d
                LEFT JOIN (
                    SELECT DISTINCT stck_bsop_date AS dt FROM tb_minute_candles
                    WHERE stck_bsop_date >= :since
                ) m ON m.dt = d.dt
                WHERE m.dt IS NULL
                ORDER BY d.dt
            """), {"since": since})]

    def days_missing_for(self, short_code: str, days: list[date]) -> list[date]:
        """`days` 중 **이 종목에** 없는 날만.

        왜 종목별로 보나 — `missing_days()` 는 "한 종목도 없는 날" 을 고른다.
        그러면 첫 종목을 끝낸 순간 그 날들이 전부 '있는 날' 이 되어,
        **중단 후 재시작하면 할 일이 0건으로 보인다.** 11시간짜리 작업에서
        이건 치명적이다(월요일 아침 크론을 피해 멈췄다가 이어서 돌려야 한다).
        종목별로 보면 이미 받은 종목은 건너뛰고 남은 종목부터 이어진다.
        """
        if not days:
            return []
        with self.engine.connect() as conn:
            have = {r[0] for r in conn.execute(text("""
                SELECT DISTINCT stck_bsop_date FROM tb_minute_candles
                WHERE short_code = :c AND stck_bsop_date BETWEEN :lo AND :hi
            """), {"c": short_code, "lo": days[0], "hi": days[-1]})}
        return [d for d in days if d not in have]

    def all_business_days(self, since: date) -> list[date]:
        """영업일 전부 — 이미 분봉이 있는 날도 포함한다.

        `--repair` 용이다. 적재된 1.41억 행은 종가(`stck_prpr`)를 안 받아서
        `stck_clpr` 이 전부 NULL 이다. 저장이 UPSERT 라 같은 날을 다시 받으면
        덮어써진다 — 다만 API 소급 한계(약 1년) 안쪽만 고칠 수 있다.
        """
        with self.engine.connect() as conn:
            return [r[0] for r in conn.execute(text("""
                SELECT DISTINCT stck_bsop_date FROM daily_stock_prices
                WHERE stck_bsop_date >= :since
                ORDER BY stck_bsop_date
            """), {"since": since})]

    def top_codes(self, limit: int) -> list[tuple[str, str]]:
        """직전 영업일 거래대금 상위 종목.

        전 종목을 돌리면 173시간이다. 전략이 보는 건 거래대금 상위뿐이므로
        거기부터 채운다.
        """
        with self.engine.connect() as conn:
            return [(r[0], r[1] or r[0]) for r in conn.execute(text("""
                SELECT p.short_code,
                       COALESCE(k.korean_name, kd.korean_name) AS korean_name
                FROM daily_stock_prices p
                LEFT JOIN tb_kospi_stock_info  k  ON k.short_code  = p.short_code
                LEFT JOIN tb_kosdaq_stock_info kd ON kd.short_code = p.short_code
                WHERE p.stck_bsop_date = (SELECT MAX(stck_bsop_date) FROM daily_stock_prices)
                  AND p.short_code REGEXP '^[0-9]{6}$'
                ORDER BY CAST(p.acml_tr_pbmn AS DECIMAL(24,0)) DESC
                LIMIT :lim
            """), {"lim": limit})]

    # ── 수집 ──────────────────────────────────────────────────

    def _fetch_day(self, short_code: str, day: date, input_hour: str) -> list:
        """하루 중 한 구간(기준시각 이전 120분)을 받는다."""
        self._check_token()
        header = {
            "Content-Type": "application/json",
            "appkey": self.appkey,
            "appsecret": self.secretkey,
            "tr_id": self.tr_id,
            "authorization": f"Bearer {self._get_access_token()}",
            "custtype": "P",
        }
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": short_code,
            "FID_INPUT_HOUR_1": input_hour,
            "FID_INPUT_DATE_1": day.strftime("%Y%m%d"),
            "FID_PW_DATA_INCU_YN": "Y",
            "FID_FAKE_TICK_INCU_YN": "",
        }
        import requests
        time.sleep(KIS_API_SLEEP)
        try:
            resp = requests.get(self.api_url, headers=header, params=params, timeout=10)
            if resp.status_code != 200:
                self._log(f"[{short_code}] {day} {input_hour} HTTP {resp.status_code}", "error")
                return []
            body = resp.json()
            if body.get("rt_cd") != "0":
                self._log(f"[{short_code}] {day} {input_hour} rt_cd={body.get('rt_cd')} "
                          f"{body.get('msg1','')}", "error")
                return []
            return body.get("output2") or []
        except Exception as e:
            self._log(f"[{short_code}] {day} 요청 예외: {e}", "error")
            return []

    def collect_day(self, short_code: str, day: date) -> int:
        """한 종목의 하루치. 저장한 행 수를 돌려준다."""
        seen, records = set(), []
        for hour in ANCHOR_HOURS:
            out2 = self._fetch_day(short_code, day, hour)
            if not out2:
                continue
            for d in out2:
                # 요청한 날이 아닌 게 섞여 오면 버린다 — 조용히 다른 날을 저장하면
                # 나중에 "채워졌다" 고 착각하게 된다.
                if d.get("stck_bsop_date") != day.strftime("%Y%m%d"):
                    continue
                key = d.get("stck_cntg_hour")
                if key in seen:
                    continue
                seen.add(key)
                records.append(d)
        if not records:
            return 0
        rows = self._to_records(short_code, records)
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_MINUTE_CANDLES))
            conn.execute(text(UPSERT_MINUTE_CANDLE), rows)
        return len(rows)

    # ── 실행 ──────────────────────────────────────────────────

    def run(self, since: date, top: int | None, codes: list[str] | None,
            dry_run: bool = False, max_days: int | None = None,
            repair: bool = False, stop_at: datetime | None = None) -> dict:
        t0 = datetime.now()
        days = self.all_business_days(since) if repair else self.missing_days(since)
        if max_days:
            days = days[-max_days:]          # 최근 쪽부터 — 전략이 쓰는 건 최근이다

        if codes:
            targets = [(c, c) for c in codes]
        else:
            targets = self.top_codes(top or 300)

        calls = len(days) * len(targets) * len(ANCHOR_HOURS)
        mode = "전 영업일(repair)" if repair else "결손 영업일"
        print(f"\n{mode} {len(days)}일 · 대상 {len(targets):,}종목 "
              f"· 예상 호출 {calls:,}회 ≈ {calls * KIS_API_SLEEP / 3600:.1f}시간")
        if days:
            print(f"   기간: {days[0]} ~ {days[-1]}")
        if stop_at:
            print(f"   중단 예정: {stop_at:%Y-%m-%d %H:%M} "
                  f"(아침 배치와 KIS 유량이 겹치지 않게)")
        print(f"   대상 예: {', '.join(c for c, _ in targets[:5])}"
              f"{' …' if len(targets) > 5 else ''}\n")

        if dry_run:
            print("DRY-RUN: 실제 수집은 하지 않습니다.")
            return {"days": len(days), "stocks": len(targets), "calls": calls, "saved": 0}
        if not days:
            print("채울 날이 없습니다.")
            return {"days": 0, "stocks": len(targets), "calls": 0, "saved": 0}

        saved = skipped = 0
        for i, (code, name) in enumerate(targets, 1):
            # 이 종목이 실제로 빠뜨린 날만. 이어 돌릴 때 이미 받은 종목을 건너뛴다.
            todo = days if repair else self.days_missing_for(code, days)
            if not todo:
                skipped += 1
                self._log(f"[{i}/{len(targets)}] {name}({code}) 이미 완료 — skip")
                continue

            got = 0
            for day in todo:
                got += self.collect_day(code, day)
                if stop_at and datetime.now() >= stop_at:
                    saved += got
                    msg = (f"[중단] 예정 시각({stop_at:%H:%M}) 도달 — "
                           f"{i}/{len(targets)}종목까지 · 저장 {saved:,}행. "
                           f"같은 명령으로 다시 돌리면 이어서 받는다.")
                    self._log(msg)
                    print(f"\n{msg}")
                    return {"days": len(days), "stocks": i, "calls": calls,
                            "saved": saved, "stopped": True}
            saved += got
            self._log(f"[{i}/{len(targets)}] {name}({code}) {len(todo)}일 · "
                      f"{got:,}행 저장 (누적 {saved:,})")
            if i % 25 == 0:
                print(f"   {i}/{len(targets)}종목 · 누적 {saved:,}행 "
                      f"· skip {skipped} · 경과 {datetime.now() - t0}")

        elapsed = datetime.now() - t0
        msg = (f"과거 분봉 수집 완료 — {len(targets):,}종목 × 최대 {len(days)}일 "
               f"(이미 완료 {skipped}종목 skip) · 저장 {saved:,}행 · 소요 {elapsed}")
        self._log(msg)
        print(f"\n{msg}")
        return {"days": len(days), "stocks": len(targets), "calls": calls, "saved": saved}


def main():
    p = argparse.ArgumentParser(description="과거 분봉 소급 수집")
    p.add_argument("--from", dest="since", default=None,
                   help=f"이 날짜부터 채운다 (기본 {DEFAULT_FROM} — API 소급 한계)")
    p.add_argument("--top", type=int, default=300,
                   help="거래대금 상위 N종목만 (기본 300). 전 종목은 173시간이라 권하지 않는다")
    p.add_argument("--codes", nargs="+", default=None, help="특정 종목코드만 (--top 무시)")
    p.add_argument("--max-days", type=int, default=None,
                   help="결손일 중 최근 N일만 (시험용)")
    p.add_argument("--repair", action="store_true",
                   help="이미 분봉이 있는 날도 다시 받는다. 적재분의 종가(stck_clpr)가 "
                        "전부 NULL 이라 덮어쓰려면 필요하다 (UPSERT)")
    p.add_argument("--stop-at", default=None, metavar="HH:MM",
                   help="이 시각이 되면 멈춘다(다음날로 해석). 아침 크론 배치와 "
                        "KIS 유량이 겹치지 않게 쓴다. 같은 명령으로 이어서 돌릴 수 있다")
    p.add_argument("--dry-run", action="store_true", help="대상·비용만 출력")
    args = p.parse_args()

    since = date.fromisoformat(args.since) if args.since else DEFAULT_FROM
    if since < DEFAULT_FROM:
        print(f"[경고] {since} 는 실측 소급 한계({DEFAULT_FROM})보다 과거다 — "
              f"그 구간은 빈 응답이 온다.")

    stop_at = None
    if args.stop_at:
        hh, mm = (int(x) for x in args.stop_at.split(":"))
        now = datetime.now()
        stop_at = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if stop_at <= now:                       # 이미 지난 시각이면 다음날로 본다
            stop_at += timedelta(days=1)

    batch = MinuteHistoryBatch()
    batch.run(since=since, top=args.top, codes=args.codes,
              dry_run=args.dry_run, max_days=args.max_days, repair=args.repair,
              stop_at=stop_at)


if __name__ == "__main__":
    main()
