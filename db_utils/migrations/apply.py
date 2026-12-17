"""1·2단계 적용기 — 서버 설정 변경과 인덱스 정리를 한 스크립트로.

1단계(서버 설정)는 root 가 필요하다. 앱 DB 계정에는 SUPER 가 없다.
2단계(인덱스)는 앱 DB 계정 권한으로 된다.

    cd korea
    # 1단계 — 버퍼풀 등. 비밀번호는 환경변수로 넘긴다(명령 이력에 남기지 않으려면 set 으로 먼저).
    set MYSQL_ROOT_PASSWORD=...
    .venv\\Scripts\\python.exe db_utils\\migrations\\apply.py config --dry-run
    .venv\\Scripts\\python.exe db_utils\\migrations\\apply.py config

    # 2단계 — 읽기 0회 인덱스 제거
    .venv\\Scripts\\python.exe db_utils\\migrations\\apply.py indexes --dry-run
    .venv\\Scripts\\python.exe db_utils\\migrations\\apply.py indexes

무엇을 왜 바꾸는지는 01_server_config.sql · 02_drop_dead_indexes.sql 에 적어 뒀다.
되돌리는 DDL 도 그 파일들 안에 있다.
"""
import argparse
import os
import sys
import time
from collections.abc import Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from sqlalchemy import bindparam, text
from sqlalchemy.exc import OperationalError

from db_utils.db_manager import engine
from db_utils.migrations.index_ddl import ADD_INDEX_SQL_PATH, IndexSpec, run_add_indexes

HERE = os.path.dirname(os.path.abspath(__file__))

WATCH = (
    "innodb_buffer_pool_size", "innodb_buffer_pool_instances",
    "innodb_buffer_pool_chunk_size", "tmp_table_size",
    "max_heap_table_size", "innodb_redo_log_capacity",
)

# 1단계에서 바꿀 값. 근거는 01_server_config.sql 주석 참고.
CONFIG = [
    ("버퍼풀 128MB -> 2GB",              "SET PERSIST innodb_buffer_pool_size = 2147483648"),
    ("임시테이블 16MB -> 128MB",          "SET PERSIST tmp_table_size = 134217728"),
    ("힙테이블 16MB -> 128MB",            "SET PERSIST max_heap_table_size = 134217728"),
    ("redo 로그 100MB -> 1GB",            "SET PERSIST innodb_redo_log_capacity = 1073741824"),
    ("버퍼풀 인스턴스 1 -> 8 (재기동 시)", "SET PERSIST_ONLY innodb_buffer_pool_instances = 8"),
]


def _root_connection():
    """root 로 붙는다. 비밀번호는 MYSQL_ROOT_PASSWORD 환경변수에서 읽는다."""
    import pymysql

    pw = os.getenv("MYSQL_ROOT_PASSWORD")
    if not pw:
        print("MYSQL_ROOT_PASSWORD 환경변수가 없다.")
        print("  PowerShell:  $env:MYSQL_ROOT_PASSWORD = '...'")
        print("  cmd:         set MYSQL_ROOT_PASSWORD=...")
        return None
    return pymysql.connect(
        host=os.getenv("DB_HOST"), port=int(os.getenv("DB_PORT", 3307)),
        user="root", password=pw, charset="utf8mb4",
        connect_timeout=10, read_timeout=600, autocommit=True,
    )


def show_vars(cur, tag):
    cur.execute(
        "SELECT variable_name, variable_value FROM performance_schema.global_variables "
        "WHERE variable_name IN %s", (WATCH,)
    )
    print(f"  --- {tag} ---")
    for name, value in sorted(cur.fetchall()):
        mb = int(value) / 1024 / 1024 if value.isdigit() and int(value) > 10000 else None
        suffix = f"  ({mb:,.0f} MB)" if mb else ""
        print(f"    {name:<32} {value:>12}{suffix}")


def do_config(dry_run: bool) -> int:
    conn = _root_connection()
    if conn is None:
        return 1
    cur = conn.cursor()
    cur.execute("SELECT @@hostname, @@version")
    print("root 접속:", cur.fetchone())
    show_vars(cur, "변경 전")

    if dry_run:
        print("\n실행할 문장:")
        for label, sql in CONFIG:
            print(f"  {label}\n    {sql};")
        print("\n--dry-run 이라 아무것도 바꾸지 않았다.")
        conn.close()
        return 0

    print("\n  --- 적용 ---")
    for label, sql in CONFIG:
        try:
            cur.execute(sql)
            print(f"    [OK]   {label}")
        except Exception as exc:
            print(f"    [FAIL] {label} :: {str(exc)[:120]}")

    # 온라인 리사이즈가 끝날 때까지 기다린다. 청크(128MB) 단위로 늘어난다.
    status = ""
    for _ in range(120):
        cur.execute("SELECT @@innodb_buffer_pool_size")
        size = cur.fetchone()[0]
        cur.execute(
            "SELECT variable_value FROM performance_schema.global_status "
            "WHERE variable_name = 'Innodb_buffer_pool_resize_status'"
        )
        row = cur.fetchone()
        status = row[0] if row else ""
        if size >= 2147483648 and "progress" not in status.lower():
            break
        time.sleep(1)
    print(f"\n  리사이즈 상태: {status or '(빈 값 = 즉시 완료)'}")
    show_vars(cur, "변경 후")
    conn.close()

    print("\n서버에서 메모리를 확인할 것 — 가용이 2GB 정도 줄고 스왑이 더 늘지 않아야 한다:")
    print("  ssh <db-server> 'free -m; docker stats mysql --no-stream'")
    print("\n되돌리려면: SET PERSIST innodb_buffer_pool_size = 134217728;  (01_server_config.sql 참고)")
    return 0


def _statements(path):
    """SQL 파일에서 주석을 걷어내고 실행할 문장만 뽑는다."""
    raw = open(path, encoding="utf-8").read()
    lines = [ln for ln in raw.splitlines() if not ln.strip().startswith("--")]
    for stmt in "\n".join(lines).split(";"):
        stmt = stmt.strip()
        if stmt:
            yield stmt


def do_indexes(dry_run: bool) -> int:
    path = os.path.join(HERE, "02_drop_dead_indexes.sql")
    stmts = list(_statements(path))
    changing = [s for s in stmts if s.upper().startswith(("ALTER", "ANALYZE"))]

    print(f"{path}\n실행할 문장 {len(changing)}개:\n")
    for stmt in changing:
        print(f"  {' '.join(stmt.split())[:100]}")

    if dry_run:
        print("\n--dry-run 이라 아무것도 바꾸지 않았다.")
        return 0

    print("\n  --- 적용 ---")
    for stmt in changing:
        started = time.time()
        try:
            with engine.begin() as conn:
                conn.execute(text(stmt))
            print(f"    [OK]   ({time.time() - started:5.1f}s) {' '.join(stmt.split())[:80]}")
        except Exception as exc:
            print(f"    [FAIL] {' '.join(stmt.split())[:60]} :: {str(exc)[:100]}")

    with engine.connect() as conn:
        rows = conn.execute(text(
            """SELECT table_name, ROUND(data_length/1024/1024,1), ROUND(index_length/1024/1024,1)
               FROM information_schema.tables
               WHERE table_schema = DATABASE()
                 AND table_name IN ('daily_stock_prices','tb_technical_indicators')"""
        )).all()
    print("\n  변경 후:")
    for name, data_mb, index_mb in rows:
        print(f"    {name:<26} 데이터 {data_mb:>8} MB / 인덱스 {index_mb:>8} MB")

    print("\n되돌리는 DDL 은 02_drop_dead_indexes.sql 안에 있다.")
    return 0


# A long backtest SELECT holding a metadata lock would otherwise make the ALTER wait in
# front of the queue and block every later read/write (default timeout is one year).
DDL_LOCK_WAIT_SECONDS = 10
EXIT_FAILED = 1


def _existing_indexes(tables: set[str]) -> set[IndexSpec]:
    """Indexes (with ordered columns) that already exist on the given tables."""
    sql = text(
        "SELECT table_name, index_name, "
        "GROUP_CONCAT(column_name ORDER BY seq_in_index SEPARATOR ',') "
        "FROM information_schema.statistics "
        "WHERE table_schema = DATABASE() AND table_name IN :tables "
        "GROUP BY table_name, index_name"
    ).bindparams(bindparam("tables", expanding=True))
    with engine.connect() as conn:
        rows = conn.execute(sql, {"tables": sorted(tables)}).all()
    return {IndexSpec(table, index, tuple((cols or "").split(","))) for table, index, cols in rows}


def _execute_ddl(stmt: str) -> None:
    with engine.begin() as conn:
        conn.execute(text("SET SESSION lock_wait_timeout = :t"), {"t": DDL_LOCK_WAIT_SECONDS})
        conn.execute(text(stmt))


def do_add_indexes(dry_run: bool) -> int:
    """3단계: 03_add_date_index.sql 의 온라인 ADD INDEX 를 아직 없는 것만 적용."""
    try:
        return run_add_indexes(ADD_INDEX_SQL_PATH, _existing_indexes, _execute_ddl, dry_run)
    except OperationalError as exc:
        # 1205 = lock wait timeout: someone holds a metadata lock; nothing was changed.
        print(f"[FAIL] {exc.orig}")
        print("  락 대기 초과(1205)라면 아무것도 바뀌지 않았다. 긴 백테스트가 없는 시간에 재실행.")
        print("  재실행은 이미 만든 인덱스를 건너뛰므로 안전하다.")
        return EXIT_FAILED


STEPS: dict[str, Callable[[bool], int]] = {
    "config": do_config,
    "indexes": do_indexes,
    "add-indexes": do_add_indexes,
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "step", choices=sorted(STEPS), help="config=1단계, indexes=2단계, add-indexes=3단계"
    )
    ap.add_argument("--dry-run", action="store_true", help="무엇을 할지만 보여준다")
    args = ap.parse_args()
    return STEPS[args.step](args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
