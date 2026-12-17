"""분봉 파티션 관리 (5단계) — 다음 달 파티션 확보 + 보관 기간 경과분 제거

배치에서 부르는 용도다. run_batch.py 에 스텝으로 붙이면 된다:

    from db_utils.migrations.partition_maintenance import maintain_partitions
    report = maintain_partitions(months_ahead=12, retention_months=None)

단독 실행:

    cd korea
    .venv/Scripts/python.exe db_utils/migrations/partition_maintenance.py            # 현황만
    .venv/Scripts/python.exe db_utils/migrations/partition_maintenance.py --apply
    .venv/Scripts/python.exe db_utils/migrations/partition_maintenance.py --apply --retention-months 12

함정 두 가지
------------
1. `pmax VALUES LESS THAN (MAXVALUE)` 가 있으면 `ADD PARTITION` 이 안 된다
   (ERROR 1481). `REORGANIZE PARTITION pmax INTO (...)` 로 쪼개야 한다.
   pmax 가 비어 있으면 이 작업은 메타데이터만 건드려 즉시 끝난다 — 그래서 매일 돌려도 된다.

2. 보관 기간 삭제는 기본이 꺼져 있다(`retention_months=None`). 켜는 순간 되돌릴 수 없다.
   `DROP PARTITION` 은 3,600만 행을 즉시 없애고 디스크도 즉시 회수한다 — 그게 장점이자
   위험이다. 백테스트가 과거 분봉을 얼마나 거슬러 쓰는지 확인하고 켤 것.
"""
import argparse
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from sqlalchemy import text

from db_utils.db_manager import engine

TABLE = "tb_minute_candles"
MAX_PARTITION = "pmax"


def _next_month(d: date) -> date:
    return date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, d.month + 1, 1)


def _shift_month(d: date, months: int) -> date:
    total = d.year * 12 + (d.month - 1) + months
    return date(total // 12, total % 12 + 1, 1)


def _partition_name(d: date) -> str:
    return f"p{d.year}{d.month:02d}"


def current_partitions(conn):
    """{파티션명: 행 수}. 파티션 테이블이 아니면 None."""
    rows = conn.execute(
        text("""SELECT partition_name, table_rows
                FROM   information_schema.partitions
                WHERE  table_schema = DATABASE() AND table_name = :t
                ORDER  BY partition_ordinal_position"""),
        {"t": TABLE},
    ).all()
    if not rows or rows[0][0] is None:
        return None
    return {r[0]: r[1] for r in rows}


def maintain_partitions(months_ahead: int = 12, retention_months=None, apply: bool = False):
    """필요한 파티션을 만들고, 보관 기간이 지난 파티션을 지운다.

    Args:
        months_ahead: 오늘 기준 몇 달 뒤까지 파티션을 확보할지.
        retention_months: 이보다 오래된 달의 파티션을 지운다. None 이면 지우지 않는다.
        apply: False 면 무엇을 할지만 보고하고 실제로 바꾸지 않는다.

    Returns:
        {"created": [...], "dropped": [...], "skipped": bool}
    """
    report = {"created": [], "dropped": [], "skipped": False}

    with engine.connect() as conn:
        parts = current_partitions(conn)

    if parts is None:
        report["skipped"] = True
        return report

    today = date.today()
    existing = set(parts)

    # ── 앞으로 필요한 달 ────────────────────────────────────────────────────
    wanted = []
    for i in range(months_ahead + 1):
        d = _shift_month(date(today.year, today.month, 1), i)
        if _partition_name(d) not in existing:
            wanted.append(d)

    if wanted:
        # pmax 를 쪼개면서 새 파티션들을 한 번에 끼워 넣는다. 여러 번 REORGANIZE 하는
        # 것보다 한 문장이 낫다 — 각 REORGANIZE 가 테이블 메타데이터 락을 잡는다.
        defs = ",\n    ".join(
            f"PARTITION {_partition_name(d)} VALUES LESS THAN ('{_next_month(d).isoformat()}')"
            for d in wanted
        )
        sql = (
            f"ALTER TABLE {TABLE} REORGANIZE PARTITION {MAX_PARTITION} INTO (\n"
            f"    {defs},\n"
            f"    PARTITION {MAX_PARTITION} VALUES LESS THAN (MAXVALUE)\n)"
        )
        report["created"] = [_partition_name(d) for d in wanted]
        report["create_sql"] = sql
        if apply:
            with engine.begin() as conn:
                conn.execute(text(sql))

    # ── 보관 기간 경과분 ────────────────────────────────────────────────────
    if retention_months is not None:
        cutoff = _shift_month(date(today.year, today.month, 1), -retention_months)
        for name in sorted(existing):
            if name == MAX_PARTITION or not name.startswith("p") or len(name) != 7:
                continue
            try:
                y, m = int(name[1:5]), int(name[5:7])
            except ValueError:
                continue
            if date(y, m, 1) < cutoff:
                report["dropped"].append(name)
                if apply:
                    with engine.begin() as conn:
                        conn.execute(text(f"ALTER TABLE {TABLE} DROP PARTITION {name}"))

    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="실제로 적용한다 (기본은 보고만)")
    ap.add_argument("--months-ahead", type=int, default=12, help="몇 달 뒤까지 파티션을 확보할지")
    ap.add_argument("--retention-months", type=int, default=None,
                    help="이보다 오래된 파티션을 지운다. 지정하지 않으면 지우지 않는다")
    args = ap.parse_args()

    with engine.connect() as conn:
        parts = current_partitions(conn)

    if parts is None:
        print(f"{TABLE} 은 아직 파티션 테이블이 아니다. rebuild_minute_candles.py 를 먼저 돌릴 것.")
        return 1

    print(f"{TABLE} 파티션 {len(parts)}개")
    for name, rows in parts.items():
        print(f"  {name:<10} {(rows or 0):>14,}행")

    report = maintain_partitions(
        months_ahead=args.months_ahead,
        retention_months=args.retention_months,
        apply=args.apply,
    )

    print()
    if report["created"]:
        print(f"만들 파티션: {', '.join(report['created'])}")
        print(report["create_sql"])
    else:
        print(f"파티션 여유 충분 — {args.months_ahead}개월 뒤까지 이미 있다.")

    if args.retention_months is not None:
        if report["dropped"]:
            print(f"\n지울 파티션 ({args.retention_months}개월 초과): {', '.join(report['dropped'])}")
        else:
            print(f"\n보관 기간({args.retention_months}개월)을 넘긴 파티션 없음.")

    print("\n적용됨." if args.apply else "\n보고만 했다. 적용하려면 --apply.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
