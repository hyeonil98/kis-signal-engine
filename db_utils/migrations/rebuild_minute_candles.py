"""tb_minute_candles 재구축 — PK 재설계 + 월별 RANGE 파티션 (4단계)

왜 ALTER 가 아니라 재구축인가
----------------------------
MySQL 은 "파티션 함수의 모든 컬럼이 PK 에 포함되어야 한다"를 강제한다. 현행 PK 가
`idx BIGINT AUTO_INCREMENT` 라서 `stck_bsop_date` 로는 파티션을 만들 수 없다
(실서버에서 확인: ERROR 1503). 그런데 PK 를 바꾸는 것은 어차피 해야 할 일이다 —
지금 행이 '수집한 순서'로 깔려 있어 조회마다 랜덤 읽기가 발생하고, 그게 가장 느린
쿼리 소요의 약 87% 다. 두 작업을 한 번의 재구축으로 같이 끝낸다.

21.5GB 짜리 테이블이라 ALTER TABLE 인플레이스는 되돌릴 수 없고 실패 시 손해가 크다.
새 테이블을 만들어 월 단위로 옮기고, 다 옮긴 뒤 이름만 바꾼다. 원본은 남는다.

사용법
------
    cd korea
    .venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py --dry-run
    .venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py
    .venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py --verify
    .venv/Scripts/python.exe db_utils/migrations/rebuild_minute_candles.py --swap

중간에 끊겨도 다시 돌리면 된다 — 이미 옮긴 달은 건너뛴다.

전제
----
* 장 마감 후에. 분봉 수집 배치를 멈추고 (run_batch.py 의 minute 스텝).
* 디스크 22GB 이상 여유. 2026-09-12 기준 276GB 여유라 충분하다.
* 1단계(버퍼풀)를 먼저 적용해 두면 이관도 눈에 띄게 빨라진다.
"""
import argparse
import os
import sys
import time
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from sqlalchemy import text

from db_utils.db_manager import engine

SRC = "tb_minute_candles"
NEW = "tb_minute_candles_new"
OLD = "tb_minute_candles_old"

# 옮길 컬럼. 원본의 `idx` 는 버린다 — 저장소 전체에서 이 컬럼을 값으로 읽거나
# 조건에 쓰는 코드가 없다(DDL 에만 존재). 남기면 PK 가 넓어져 보조 인덱스만 커진다.
COLUMNS = [
    "short_code", "stck_bsop_date", "stck_cntg_hour",
    "stck_oprc", "stck_hgpr", "stck_lwpr", "stck_clpr",
    "cntg_vol", "acml_vol", "acml_tr_pbmn",
    "prdy_vrss_sign", "prdy_vrss", "created_at",
]

# 파티션을 데이터 끝보다 이만큼 더 만들어 둔다. 배치가 매달 새 파티션을 붙이지만,
# 한 번 놓쳐도 데이터가 pmax 로 흘러들지 않게 하는 안전 여유다.
MONTHS_AHEAD = 12


def month_starts(first: date, last: date, ahead: int = MONTHS_AHEAD):
    """first 가 속한 달부터 last 보다 `ahead` 달 뒤까지의 '월 1일' 목록."""
    out = []
    y, m = first.year, first.month
    end_y, end_m = last.year, last.month
    end_total = end_y * 12 + (end_m - 1) + ahead
    while y * 12 + (m - 1) <= end_total:
        out.append(date(y, m, 1))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def next_month(d: date) -> date:
    return date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, d.month + 1, 1)


def build_ddl(starts) -> str:
    parts = []
    for s in starts:
        nxt = next_month(s)
        parts.append(
            f"  PARTITION p{s.year}{s.month:02d} VALUES LESS THAN ('{nxt.isoformat()}')"
        )
    parts.append("  PARTITION pmax VALUES LESS THAN (MAXVALUE)")
    return f"""CREATE TABLE {NEW} (
  short_code     VARCHAR(10) NOT NULL COMMENT '종목코드',
  stck_bsop_date DATE        NOT NULL COMMENT '영업일자',
  stck_cntg_hour VARCHAR(6)  NOT NULL COMMENT '체결시간 (HHMMSS)',
  stck_oprc      INT    COMMENT '시가',
  stck_hgpr      INT    COMMENT '고가',
  stck_lwpr      INT    COMMENT '저가',
  stck_clpr      INT    COMMENT '종가(체결가)',
  cntg_vol       BIGINT COMMENT '체결량 (해당 분봉)',
  acml_vol       BIGINT COMMENT '누적 거래량',
  acml_tr_pbmn   BIGINT COMMENT '누적 거래대금',
  prdy_vrss_sign CHAR(1) COMMENT '전일 대비 부호',
  prdy_vrss      INT     COMMENT '전일 대비',
  created_at     DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '생성시간',
  -- 날짜 선행: 하루치가 디스크에 연속 배치된다. 전 종목 일별 집계(A 쿼리)가 이걸 쓴다.
  PRIMARY KEY (stck_bsop_date, short_code, stck_cntg_hour),
  -- 종목 선행: 한 종목 장기 조회(B·C 쿼리)용
  KEY idx_code_date (short_code, stck_bsop_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='주식 분봉 (월별 파티션)'
PARTITION BY RANGE COLUMNS(stck_bsop_date) (
{chr(10).join(p + ',' for p in parts[:-1])}
{parts[-1]}
);"""


def month_counts(conn, table: str, starts):
    """월별 행 수. 테이블이 없으면 None.

    `GROUP BY DATE_FORMAT(...)` 로 짜면 함수 결과로 묶느라 인덱스를 못 쓰고 1.4억 행을
    전부 훑는다 (실측 7분). 달마다 범위 조건으로 나눠 세면 idx_date 범위 스캔이 걸려
    수십 초로 끝난다.
    """
    exists = conn.execute(
        text("""SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = DATABASE() AND table_name = :t"""),
        {"t": table},
    ).scalar()
    if not exists:
        return None
    out = {}
    for s in starts:
        n = conn.execute(
            text(f"""SELECT COUNT(*) FROM {table}
                     WHERE stck_bsop_date >= :a AND stck_bsop_date < :b"""),
            {"a": s, "b": next_month(s)},
        ).scalar()
        if n:
            out[f"{s.year}-{s.month:02d}"] = n
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="DDL 과 이관 계획만 출력한다")
    ap.add_argument("--verify", action="store_true", help="원본과 새 테이블의 월별 행 수를 대조한다")
    ap.add_argument("--swap", action="store_true", help="검증 통과 시 RENAME 으로 교체한다")
    args = ap.parse_args()

    with engine.connect() as conn:
        first = conn.execute(text(f"SELECT MIN(stck_bsop_date) FROM {SRC}")).scalar()
        last = conn.execute(text(f"SELECT MAX(stck_bsop_date) FROM {SRC}")).scalar()
        if first is None:
            print(f"{SRC} 가 비어 있다. 할 일이 없다.")
            return 1
        starts = month_starts(first, last)
        ddl = build_ddl(starts)

    # ── --verify / --swap : 대조부터 ──────────────────────────────────────────
    if args.verify or args.swap:
        with engine.connect() as conn:
            src_counts = month_counts(conn, SRC, starts)
            new_counts = month_counts(conn, NEW, starts)
        if new_counts is None:
            print(f"{NEW} 가 없다. 먼저 이관을 돌릴 것.")
            return 1
        print(f"{'월':<10} {'원본':>14} {'새 테이블':>14}  일치")
        ok = True
        for ym in sorted(src_counts):
            s, n = src_counts[ym], new_counts.get(ym, 0)
            match = s == n
            ok &= match
            print(f"{ym:<10} {s:>14,} {n:>14,}  {'OK' if match else '불일치'}")
        extra = set(new_counts) - set(src_counts)
        for ym in sorted(extra):
            ok = False
            print(f"{ym:<10} {'-':>14} {new_counts[ym]:>14,}  원본에 없는 달")
        print(f"\n합계  원본 {sum(src_counts.values()):,} / 새 테이블 {sum(new_counts.values()):,}")
        if not ok:
            print("\n불일치가 있다. 교체하지 않는다. 해당 달을 다시 이관할 것.")
            return 1
        print("\n전 구간 일치.")

        if args.swap:
            print(f"\n교체: {SRC} -> {OLD}, {NEW} -> {SRC}")
            with engine.begin() as conn:
                conn.execute(text(
                    f"RENAME TABLE {SRC} TO {OLD}, {NEW} TO {SRC}"
                ))
            print("완료. 원본은 {} 로 남아 있다 — 배치·웹·백테스트가 며칠 정상 동작한 뒤 지울 것:".format(OLD))
            print(f"  DROP TABLE {OLD};")
        return 0

    # ── 계획 출력 ────────────────────────────────────────────────────────────
    print(f"원본 {SRC}  데이터 범위 {first} ~ {last}")
    print(f"파티션 {len(starts)}개 + pmax  (데이터 끝보다 {MONTHS_AHEAD}개월 여유)")
    print()
    print(ddl)
    print()

    if args.dry_run:
        with engine.connect() as conn:
            counts = month_counts(conn, SRC, starts)
        print("이관 계획 (월별 행 수):")
        for ym in sorted(counts):
            print(f"  {ym}  {counts[ym]:>12,}")
        print(f"  {'합계':<7} {sum(counts.values()):>12,}")
        print("\n--dry-run 이라 아무것도 만들지 않았다.")
        return 0

    # ── 새 테이블 생성 ───────────────────────────────────────────────────────
    with engine.connect() as conn:
        exists = conn.execute(
            text("""SELECT COUNT(*) FROM information_schema.tables
                    WHERE table_schema = DATABASE() AND table_name = :t"""),
            {"t": NEW},
        ).scalar()
    if exists:
        print(f"{NEW} 가 이미 있다. 이어서 이관한다 (이미 옮긴 달은 건너뛴다).")
    else:
        print(f"{NEW} 생성 중...")
        with engine.begin() as conn:
            conn.execute(text(ddl))
        print("생성 완료.")

    # ── 월 단위 이관 ─────────────────────────────────────────────────────────
    with engine.connect() as conn:
        src_counts = month_counts(conn, SRC, starts)
        new_counts = month_counts(conn, NEW, starts) or {}

    cols = ", ".join(COLUMNS)
    total_moved = 0
    started_all = time.time()

    for s in starts:
        ym = f"{s.year}-{s.month:02d}"
        want = src_counts.get(ym, 0)
        if want == 0:
            continue
        have = new_counts.get(ym, 0)
        if have == want:
            print(f"  {ym}  건너뜀 (이미 {have:,}행)")
            continue
        if have:
            # 부분 이관된 달은 지우고 다시 옮긴다. 섞인 상태로 두는 것보다 안전하다.
            print(f"  {ym}  부분 이관 {have:,}/{want:,} — 지우고 다시 옮긴다")
            with engine.begin() as conn:
                conn.execute(
                    text(f"DELETE FROM {NEW} WHERE stck_bsop_date >= :a AND stck_bsop_date < :b"),
                    {"a": s, "b": next_month(s)},
                )

        # 한 달치(최대 3,600만 행)를 한 트랜잭션으로 넣으면 undo 가 수 GB 로 불어나고
        # 실패 시 롤백에만 오래 걸린다. 영업일 단위(약 180만 행)로 끊어 커밋한다.
        started = time.time()
        moved = 0
        with engine.connect() as conn:
            days = [
                r[0] for r in conn.execute(
                    text(f"""SELECT DISTINCT stck_bsop_date FROM {SRC}
                             WHERE stck_bsop_date >= :a AND stck_bsop_date < :b
                             ORDER BY stck_bsop_date"""),
                    {"a": s, "b": next_month(s)},
                ).all()
            ]
        for day in days:
            with engine.begin() as conn:
                res = conn.execute(
                    text(f"""INSERT INTO {NEW} ({cols})
                             SELECT {cols} FROM {SRC} WHERE stck_bsop_date = :d"""),
                    {"d": day},
                )
                moved += res.rowcount or 0
            print(f"    {day}  {moved:>12,} / {want:,}", end="\r", flush=True)

        elapsed = time.time() - started
        total_moved += moved
        rate = moved / elapsed if elapsed else 0
        flag = "" if moved == want else f"  ⚠ 예상 {want:,}"
        print(f"  {ym}  {moved:>12,}행  {elapsed:7.1f}s  ({rate:,.0f}행/s, {len(days)}영업일){flag}")

    print(f"\n이관 완료 — {total_moved:,}행 / {time.time() - started_all:.0f}s")
    print("다음: --verify 로 대조한 뒤 --swap 으로 교체할 것.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
