"""finance_db 조회 성능 벤치마크 (읽기 전용)

각 단계 전후로 돌려 같은 잣대로 비교한다. 쿼리는 코드에서 실제로 쓰이는 패턴을 뽑았다.

    cd korea
    .venv/Scripts/python.exe db_utils/migrations/benchmark.py
    .venv/Scripts/python.exe db_utils/migrations/benchmark.py --json results.json

A 와 A1 을 나란히 두는 게 핵심이다. 둘은 완전히 같은 행을 같은 인덱스로 찾는데,
A 만 실제 컬럼을 읽는다. 그 차이가 곧 '클러스터드 인덱스 랜덤 읽기' 비용이다.
"""
import argparse
import json
import os
import sys
import time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Windows 콘솔(cp949)에서도 한글/기호가 깨지지 않게 한다
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from sqlalchemy import text

from db_utils.db_manager import engine


# 측정 대상 날짜 — 데이터가 있는 마지막 영업일을 자동으로 잡는다.
LAST_DAY_SQL = "SELECT MAX(stck_bsop_date) FROM tb_minute_candles"
FIRST_DAY_SQL = "SELECT MIN(stck_bsop_date) FROM tb_minute_candles"


def queries(last_day: date, first_day: date):
    return [
        (
            "A  하루치 전 종목 분봉 집계 (SELECT_LAST_HOUR_VOLUME_SURGE)",
            """
            SELECT short_code,
                   SUM(CASE WHEN stck_cntg_hour >= '135000' THEN cntg_vol ELSE 0 END) AS last_hour_vol,
                   SUM(CASE WHEN stck_cntg_hour <  '135000' THEN cntg_vol ELSE 0 END) AS before_vol
            FROM   tb_minute_candles
            WHERE  stck_bsop_date = :d
              AND  stck_cntg_hour BETWEEN '090000' AND '145959'
            GROUP  BY short_code
            """,
            {"d": last_day},
        ),
        (
            "A1 같은 날짜, 인덱스만 읽는 COUNT(*)  ← A 와의 차이가 랜덤 읽기 비용",
            "SELECT COUNT(*) FROM tb_minute_candles WHERE stck_bsop_date = :d",
            {"d": last_day},
        ),
        (
            "B  한 종목 전체 기간 분봉",
            """
            SELECT stck_bsop_date, stck_cntg_hour, stck_clpr, cntg_vol
            FROM   tb_minute_candles
            WHERE  short_code = '005930'
              AND  stck_bsop_date BETWEEN :s AND :e
            """,
            {"s": first_day, "e": last_day},
        ),
        (
            "C  한 종목 당일 마지막 분봉 (SELECT_LAST_MINUTE_CANDLE)",
            """
            SELECT stck_cntg_hour
            FROM   tb_minute_candles
            WHERE  short_code = '005930' AND stck_bsop_date = :d
            ORDER  BY stck_cntg_hour DESC
            LIMIT  1
            """,
            {"d": last_day},
        ),
        (
            "D  일봉 + 지표 조인 (ML 학습 로드)",
            """
            SELECT p.stck_bsop_date, p.short_code, p.stck_clpr, t.rsi_14, t.macd_line
            FROM   daily_stock_prices p
            JOIN   tb_technical_indicators t
                   ON p.short_code = t.short_code
                  AND p.stck_bsop_date = t.stck_bsop_date
            WHERE  p.stck_bsop_date BETWEEN :s AND :e
            """,
            {"s": first_day, "e": last_day},
        ),
        (
            "E  볼린저 돌파 후보 (전략 스캔, 일봉만)",
            """
            SELECT t.short_code, t.bb_upper_20, t.volume_ratio
            FROM   tb_technical_indicators t
            JOIN   daily_stock_prices p
                   ON t.short_code = p.short_code
                  AND t.stck_bsop_date = p.stck_bsop_date
            WHERE  t.stck_bsop_date = (SELECT MAX(stck_bsop_date) FROM tb_technical_indicators)
              AND  p.stck_clpr > t.bb_upper_20
              AND  t.volume_ratio >= 300
            """,
            {},
        ),
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", metavar="PATH", help="결과를 JSON 으로 저장 (단계별 비교용)")
    ap.add_argument("--label", default="", help="이 측정에 붙일 이름 (예: before, after-step1)")
    args = ap.parse_args()

    with engine.connect() as conn:
        last_day = conn.execute(text(LAST_DAY_SQL)).scalar()
        first_day = conn.execute(text(FIRST_DAY_SQL)).scalar()

        cfg = dict(
            conn.execute(
                text(
                    """SELECT variable_name, variable_value
                       FROM performance_schema.global_variables
                       WHERE variable_name IN
                         ('innodb_buffer_pool_size','innodb_buffer_pool_instances','tmp_table_size')"""
                )
            ).all()
        )
        pool_mb = int(cfg.get("innodb_buffer_pool_size", 0)) / 1024 / 1024

        parts = conn.execute(
            text(
                """SELECT COUNT(*) FROM information_schema.partitions
                   WHERE table_schema = DATABASE() AND table_name = 'tb_minute_candles'
                     AND partition_name IS NOT NULL"""
            )
        ).scalar()

        print(f"대상        {engine.url.host}:{engine.url.port}/{engine.url.database}")
        print(f"데이터 범위 {first_day} ~ {last_day}")
        print(f"버퍼풀      {pool_mb:,.0f} MB (instances={cfg.get('innodb_buffer_pool_instances')})")
        print(f"분봉 파티션 {parts if parts else '없음'}")
        if args.label:
            print(f"라벨        {args.label}")
        print("-" * 78)

        results = []
        for name, sql, params in queries(last_day, first_day):
            started = time.time()
            try:
                rows = conn.execute(text(sql), params).fetchall()
                elapsed = time.time() - started
                print(f"{name:<62} {elapsed:7.2f}s  {len(rows):>9,}행")
                results.append({"query": name, "seconds": round(elapsed, 3), "rows": len(rows)})
            except Exception as exc:  # 측정 도중 하나가 실패해도 나머지는 계속 잰다
                elapsed = time.time() - started
                print(f"{name:<62} {elapsed:7.2f}s  실패: {str(exc)[:60]}")
                results.append({"query": name, "seconds": round(elapsed, 3), "error": str(exc)[:200]})

        a = next((r for r in results if r["query"].startswith("A ")), None)
        a1 = next((r for r in results if r["query"].startswith("A1")), None)
        if a and a1 and "error" not in a and "error" not in a1:
            gap = a["seconds"] - a1["seconds"]
            share = gap / a["seconds"] * 100 if a["seconds"] else 0
            print("-" * 78)
            print(f"A - A1 = {gap:.2f}s : A 소요의 {share:.0f}% 가 클러스터드 인덱스 랜덤 읽기다.")
            print("        이 값이 크면 PK 재설계(4단계)가 남은 병목이다.")

    if args.json:
        payload = {
            "label": args.label,
            "buffer_pool_mb": round(pool_mb),
            "partitions": parts,
            "data_range": [str(first_day), str(last_day)],
            "results": results,
        }
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        print(f"\n저장: {args.json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
