"""일봉이 1행뿐인 주권 종목의 전체 이력을 다시 받는다.

왜 따로 만드나 — 그 1행이 자기 자신을 막는다
---------------------------------------------
삼일씨엔에스·모나미·깨끗한나라 같은 정상 거래 종목 345개가 일봉을 딱 1행
(2026-09-11)만 갖고 있다. 분봉은 391건씩 정상 수집된다. 그런데 기존 수집 경로가
양쪽 다 이 상태를 못 고친다:

* `daily_stock_batch` 는 `last_date` 부터 **순방향**으로만 가져온다 →
  last_date 가 2026-09-11 이니 가져올 게 없다.
* `backfill_price.backfill_stock()` 은 `fetch_from = max(last_date + 1, start_date)` 다 →
  `--start` 를 아무리 과거로 줘도 하한선이 last_date 라 소용없다.
  `--code` 경로는 `last_date >= threshold` 면 "이미 최신" 으로 건너뛴다.

행을 지우면 풀리지만(`last_date` → None), 프로덕션 DELETE 는 피하고 싶다.
대신 **`backfill_stock()` 에 `last_date=None` 을 그대로 넘겨** 하한선 계산을 건너뛴다.
저장이 UPSERT 라 기존 1행은 자연스럽게 덮어써진다 — 지울 필요가 없다.

검증: 004440(삼일씨엔에스) 1행 → 1,644행 (2020-01-02 ~ 2026-09-11).

사용법
------
    cd korea
    .venv/Scripts/python.exe db_utils/migrations/refill_singlerow_stocks.py --dry-run
    .venv/Scripts/python.exe db_utils/migrations/refill_singlerow_stocks.py
    .venv/Scripts/python.exe db_utils/migrations/refill_singlerow_stocks.py --start 2010-01-01

`--start` 기본값은 2020-01-01 이다. 224일 이동평균에 충분하고 종목당 약 25회
API 호출로 끝난다. 기존 정상 종목들은 1985년부터 있으므로 유니버스 깊이가
불균형해진다 — 장기 백테스트를 할 거면 나중에 더 과거로 한 번 더 돌린다.
"""
import argparse
import os
import sys
import time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

if hasattr(sys.stdout, "reconfigure"):
    # line_buffering=True 가 핵심이다. 이게 없으면 `> refill.log` 로 돌렸을 때
    # 파이썬이 stdout 을 블록 버퍼링해서 로그가 수 KB 쌓일 때까지 0바이트로 보인다.
    # 몇 시간짜리 작업에서 "도는지 죽었는지" 를 구분할 수 없게 된다.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from sqlalchemy import text

from db_utils.db_manager import engine

# 일봉이 1행뿐인 주권(ST) 종목. ETF/ETN 은 KIS 일봉 API 가 빈 배열을 주는 게 정상이라 제외한다.
_TARGETS = """
    SELECT p.short_code, COALESCE(k.korean_name, kd.korean_name) AS korean_name
    FROM   daily_stock_prices p
    JOIN  (SELECT short_code FROM tb_kospi_stock_info  WHERE security_group_code = 'ST'
           UNION
           SELECT short_code FROM tb_kosdaq_stock_info WHERE security_group_code = 'ST') s
           ON s.short_code = p.short_code
    LEFT JOIN tb_kospi_stock_info  k  ON k.short_code  = p.short_code
    LEFT JOIN tb_kosdaq_stock_info kd ON kd.short_code = p.short_code
    GROUP BY p.short_code, korean_name
    HAVING COUNT(*) <= :max_rows
    ORDER BY p.short_code
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--start", default="2020-01-01", help="수집 시작일 (기본 2020-01-01)")
    ap.add_argument("--max-rows", type=int, default=1,
                    help="보유 행이 이 값 이하인 종목을 대상으로 한다 (기본 1)")
    ap.add_argument("--limit", type=int, default=None, help="앞에서 N개만 처리 (시험용)")
    ap.add_argument("--dry-run", action="store_true", help="대상만 보여준다")
    args = ap.parse_args()

    start_date = date.fromisoformat(args.start)
    end_date = date.today()

    with engine.connect() as conn:
        targets = [
            {"short_code": r[0], "korean_name": r[1] or r[0]}
            for r in conn.execute(text(_TARGETS), {"max_rows": args.max_rows}).all()
        ]

    if args.limit:
        targets = targets[: args.limit]

    print(f"대상 {len(targets)}종목  수집 구간 {start_date} ~ {end_date}")
    if not targets:
        print("대상이 없다. 할 일이 없다.")
        return 0

    if args.dry_run:
        for t in targets[:20]:
            print(f"  {t['short_code']}  {t['korean_name']}")
        if len(targets) > 20:
            print(f"  … 외 {len(targets) - 20}종목")
        print("\n--dry-run 이라 아무것도 받지 않았다.")
        return 0

    from batch_scripts.backfill_price import BackfillBatch

    batch = BackfillBatch()
    # 종목마다 슬랙을 울리면 수백 건이 날아간다.
    for attr in ("slack_enabled", "use_slack", "enable_slack"):
        if hasattr(batch, attr):
            setattr(batch, attr, False)

    started = time.time()
    ok = fail = 0
    total_rows = 0

    for i, t in enumerate(targets, 1):
        code, name = t["short_code"], t["korean_name"]
        try:
            # 핵심: last_date=None 을 넘겨 fetch_from 의 하한선 계산을 건너뛴다.
            calls, saved = batch.backfill_stock(
                short_code=code,
                korean_name=name,
                last_date=None,
                start_date=start_date,
                end_date=end_date,
            )
            total_rows += saved
            ok += 1
            print(f"  [{i}/{len(targets)}] {code} {name[:12]:<12} API {calls:>3}회  {saved:>6,}행")
        except Exception as exc:
            fail += 1
            print(f"  [{i}/{len(targets)}] {code} {name[:12]:<12} 실패: {str(exc)[:70]}")

    elapsed = time.time() - started
    print(f"\n완료 — 성공 {ok} / 실패 {fail} / 총 {total_rows:,}행 / {elapsed:.0f}s")
    print("\n확인 (MAX 날짜가 아니라 기간 내 행 수로 볼 것):")
    print("  SELECT COUNT(*) FROM daily_stock_prices")
    print("  WHERE short_code = '004440' AND stck_bsop_date BETWEEN '2026-01-01' AND '2026-09-11';")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
