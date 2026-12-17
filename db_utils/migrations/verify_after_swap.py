"""교체 후 검증 — 배치가 새 구조에서 그대로 도는지 확인한다.

    cd korea
    .venv/Scripts/python.exe db_utils/migrations/verify_after_swap.py

확인하는 것:
  1. 파티션 프루닝이 실제로 걸리는지 (EXPLAIN 의 partitions 칸)
  2. 배치의 UPSERT 가 중복 없이 갱신되는지  ← 가장 중요
     uk_code_date_hour 가 사라지고 PK 가 그 역할을 넘겨받았다. ON DUPLICATE KEY UPDATE
     가 새 PK 로 걸리는지 실제로 두 번 넣어 본다. 여기가 깨지면 분봉 배치가 매일
     중복 행을 쌓는다 — 조용히 망가지는 종류라 반드시 눈으로 봐야 한다.
  3. 배치가 쓰는 조회 쿼리들이 그대로 동작하는지

테스트 행은 실제 종목과 겹치지 않는 코드를 쓰고, 끝나면 지운다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from datetime import datetime

from sqlalchemy import text

from db_utils.db_manager import engine
from db_utils.db_info import (
    MINUTE_CANDLES_TABLE,
    UPSERT_MINUTE_CANDLE,
    SELECT_LAST_MINUTE_CANDLE,
    SELECT_LAST_HOUR_VOLUME_SURGE,
)

TEST_CODE = "ZZ9999"   # 실제 종목코드와 겹치지 않는다
passed, failed = [], []


def check(name, ok, detail=""):
    (passed if ok else failed).append(name)
    print(f"  [{'OK  ' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def main() -> int:
    with engine.connect() as conn:
        last_day = conn.execute(
            text(f"SELECT MAX(stck_bsop_date) FROM {MINUTE_CANDLES_TABLE}")
        ).scalar()

        # ── 1. 구조 ──────────────────────────────────────────────────────────
        print("\n1. 테이블 구조")
        parts = conn.execute(text(
            """SELECT partition_name, partition_description, table_rows
               FROM information_schema.partitions
               WHERE table_schema = DATABASE() AND table_name = :t
               ORDER BY partition_ordinal_position"""),
            {"t": MINUTE_CANDLES_TABLE},
        ).all()
        check("파티션 테이블이다", bool(parts) and parts[0][0] is not None,
              f"{len(parts)}개 파티션")

        idx = conn.execute(text(f"SHOW INDEX FROM {MINUTE_CANDLES_TABLE}")).all()
        names = {r[2] for r in idx}
        check("PRIMARY 가 (날짜, 종목, 시각)", "PRIMARY" in names)
        check("uk_code_date_hour 가 사라졌다", "uk_code_date_hour" not in names,
              "PK 가 유일성을 넘겨받았다")
        check("idx_code_date 는 남아 있다", "idx_code_date" in names,
              "종목별 장기 조회용")
        check("idx 컬럼이 없다", not any(r[4] == "idx" for r in idx))

        # ── 2. 파티션 프루닝 ─────────────────────────────────────────────────
        print("\n2. 파티션 프루닝")
        row = conn.execute(text(
            f"""EXPLAIN FORMAT=TRADITIONAL
                SELECT short_code, SUM(cntg_vol) FROM {MINUTE_CANDLES_TABLE}
                WHERE stck_bsop_date = :d GROUP BY short_code"""),
            {"d": last_day},
        ).first()
        pruned = (row[3] or "")
        check("하루치 조회가 1개 파티션만 연다", pruned.count(",") == 0 and bool(pruned),
              f"partitions = {pruned}")

    # ── 3. 배치 UPSERT ──────────────────────────────────────────────────────
    print("\n3. 배치 UPSERT (ON DUPLICATE KEY 가 새 PK 로 걸리는지)")
    base = {
        "short_code": TEST_CODE, "stck_bsop_date": last_day, "stck_cntg_hour": "090000",
        "stck_oprc": 100, "stck_hgpr": 110, "stck_lwpr": 90, "stck_clpr": 105,
        "cntg_vol": 1, "acml_vol": 1, "acml_tr_pbmn": 100,
        "prdy_vrss_sign": "2", "prdy_vrss": 5, "created_at": datetime.now(),
    }
    try:
        with engine.begin() as conn:
            conn.execute(text(UPSERT_MINUTE_CANDLE), [base])
            # 같은 키로 값만 바꿔 한 번 더 — 행이 늘면 안 되고 값은 바뀌어야 한다
            second = dict(base, stck_clpr=999, cntg_vol=7)
            conn.execute(text(UPSERT_MINUTE_CANDLE), [second])

        with engine.connect() as conn:
            rows = conn.execute(text(
                f"""SELECT stck_clpr, cntg_vol FROM {MINUTE_CANDLES_TABLE}
                    WHERE short_code = :c AND stck_bsop_date = :d"""),
                {"c": TEST_CODE, "d": last_day},
            ).all()

        check("두 번 넣어도 행은 1개", len(rows) == 1, f"{len(rows)}행")
        check("값이 갱신됐다", bool(rows) and rows[0][0] == 999 and rows[0][1] == 7,
              f"stck_clpr={rows[0][0] if rows else '-'}")
    finally:
        with engine.begin() as conn:
            conn.execute(text(
                f"DELETE FROM {MINUTE_CANDLES_TABLE} WHERE short_code = :c"),
                {"c": TEST_CODE},
            )
        print(f"  (테스트 행 {TEST_CODE} 삭제 완료)")

    # ── 4. 배치가 쓰는 조회 쿼리 ────────────────────────────────────────────
    print("\n4. 배치 조회 쿼리")
    with engine.connect() as conn:
        try:
            conn.execute(text(SELECT_LAST_MINUTE_CANDLE),
                         {"short_code": "005930", "trade_date": last_day}).first()
            check("SELECT_LAST_MINUTE_CANDLE", True)
        except Exception as exc:
            check("SELECT_LAST_MINUTE_CANDLE", False, str(exc)[:70])

        try:
            n = len(conn.execute(text(SELECT_LAST_HOUR_VOLUME_SURGE),
                                 {"trade_date": last_day, "surge_ratio": 3.0}).all())
            check("SELECT_LAST_HOUR_VOLUME_SURGE", True, f"{n}종목")
        except Exception as exc:
            check("SELECT_LAST_HOUR_VOLUME_SURGE", False, str(exc)[:70])

    print(f"\n통과 {len(passed)} / 실패 {len(failed)}")
    if failed:
        print("실패:", ", ".join(failed))
        print("\n교체를 되돌리려면:")
        print("  RENAME TABLE tb_minute_candles TO tb_minute_candles_new,")
        print("               tb_minute_candles_old TO tb_minute_candles;")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
