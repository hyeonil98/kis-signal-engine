"""월별 테이블 샤딩 공통 유틸 (`{base}_YYYYMM`)

이 저장소엔 월별 분할이 이미 하나 있다 — `tb_minute_candles` 의 **네이티브 RANGE
파티션**(`p202609` …). 그런데 파티션과 테이블명 샤딩은 쓰는 자리가 다르다.

    파티션이 맞는 자리   : 한 테이블을 **통짜로 조회**해야 하는 시계열.
                          분봉이 그렇다 — 백테스트가 `WHERE date BETWEEN` 한 방으로
                          몇 달을 훑는다. 옵티마이저가 프루닝해 주므로 SQL 은 안 바뀐다.
    테이블 샤딩이 맞는 자리: **거의 언제나 최근 것만** 보고, 오래된 건 통째로 버리는 로그성.
                          샤드를 `DROP TABLE` 하면 끝이고, 조회는 대개 한 샤드 안에서 끝난다.

그래서 이 모듈은 **로그성 테이블** 을 위한 것이다. 일봉·지표처럼 224일 이동평균을
계산하려고 과거를 넘나드는 표에 쓰면 모든 쿼리가 UNION 지옥이 된다. 쓰지 말 것.

함정 세 가지
------------
1. **DDL 을 매번 날리지 않는다.** 예전에 일봉 배치가 종목마다
   `CREATE TABLE IF NOT EXISTS` 를 날렸다가 수천 번의 DDL 이 메타데이터 락을 잡았고,
   같이 돌던 웹 API 하나가 110초씩 걸렸다(2026-09-12 실측). 여기서는 프로세스 안에
   `_ENSURED` 캐시를 두고 **샤드당 한 번만** 친다.

2. **없는 샤드를 조회하면 에러다.** 파티션은 없는 달을 물어도 0행이지만 샤드는
   `Table doesn't exist` 로 죽는다. 범위 조회는 반드시 `existing_shards()` 로
   **실재하는 것만** 골라 UNION 해야 한다.

3. **달 경계는 KST 로 나눈다.** DB 의 `CURDATE()`/`NOW()` 는 UTC 다. 자정~오전 9시에
   UTC 기준으로 샤드를 고르면 한국 시각으로 이번 달인 행이 지난달 샤드에 들어간다.
   이 모듈은 인자로 받은 **naive datetime(=앱의 KST)** 만 쓰고 DB 시각을 읽지 않는다.
"""
from __future__ import annotations

import os
import re
import sys
from datetime import date, datetime
from typing import Iterable, Optional, Sequence

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text

# 샤드 이름 규칙: 접미사는 정확히 6자리 숫자여야 한다.
# 사용자 입력이 테이블명에 섞이는 자리라, 식별자 검증을 느슨하게 두면 그대로 SQL 이 된다.
_BASE_RE  = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,50}$")
_SHARD_RE = re.compile(r"^(?P<base>[A-Za-z_][A-Za-z0-9_]{0,50})_(?P<ym>\d{6})$")

# {full_table_name} — 이 프로세스가 존재를 확인한 샤드. DDL 반복을 막는다.
_ENSURED: set[str] = set()


# ── 이름 계산 ────────────────────────────────────────────────────

def shard_suffix(when: date | datetime | None = None) -> str:
    """`date(2026, 9, 15)` → `'202609'`."""
    when = when or datetime.now()
    return f"{when.year}{when.month:02d}"


def shard_table(base: str, when: date | datetime | None = None) -> str:
    """`('tb_app_log', 2026-09-15)` → `'tb_app_log_202609'`."""
    if not _BASE_RE.match(base):
        raise ValueError(f"샤드 기준 테이블명이 규칙에 안 맞는다: {base!r}")
    return f"{base}_{shard_suffix(when)}"


def shard_month(table: str) -> Optional[date]:
    """`'tb_app_log_202609'` → `date(2026, 9, 1)`. 샤드가 아니면 None."""
    m = _SHARD_RE.match(table)
    if not m:
        return None
    ym = m.group("ym")
    year, month = int(ym[:4]), int(ym[4:])
    if not 1 <= month <= 12:
        return None
    return date(year, month, 1)


def shift_month(d: date, months: int) -> date:
    """달 단위 이동. `date(2026,1,15), -2` → `date(2025,11,1)`."""
    total = d.year * 12 + (d.month - 1) + months
    return date(total // 12, total % 12 + 1, 1)


def months_between(start: date | datetime, end: date | datetime) -> list[date]:
    """`start`~`end` 가 걸치는 달들의 1일 목록 (양끝 포함)."""
    if isinstance(start, datetime):
        start = start.date()
    if isinstance(end, datetime):
        end = end.date()
    if end < start:
        start, end = end, start
    cur = date(start.year, start.month, 1)
    last = date(end.year, end.month, 1)
    out = []
    while cur <= last:
        out.append(cur)
        cur = shift_month(cur, 1)
    return out


# ── 생성 / 조회 ──────────────────────────────────────────────────

def ensure_shard(engine, base: str, ddl_template: str,
                 when: date | datetime | None = None) -> str:
    """해당 달 샤드를 확보하고 테이블명을 돌려준다.

    `ddl_template` 은 `{table}` 자리표시자를 가진 `CREATE TABLE IF NOT EXISTS` 문이다.
    같은 샤드에 대해 **프로세스당 한 번만** DDL 을 친다 (모듈 주석의 함정 1).

    Args:
        engine: SQLAlchemy Engine 또는 Connection.
        base: 기준 테이블명 (예: `tb_app_log`).
        ddl_template: `{table}` 을 포함한 DDL.
        when: 대상 달. None 이면 지금(=앱 시각, KST).
    """
    table = shard_table(base, when)
    if table in _ENSURED:
        return table

    ddl = ddl_template.format(table=table)
    # **`hasattr(engine, "begin")` 으로 갈라서는 안 된다.** Connection 에도 `begin()` 이
    # 있어서 Connection 을 줘도 Engine 쪽으로 빠지고, `with conn.begin() as x` 는
    # Connection 이 아니라 Transaction 을 내놓아 `x.execute(...)` 가 AttributeError 가 된다
    # (이미 트랜잭션이 열려 있으면 InvalidRequestError). 타입으로 가른다.
    from sqlalchemy.engine import Connection, Engine
    if isinstance(engine, Connection):
        engine.execute(text(ddl))          # 호출자의 트랜잭션 안에서 실행
    elif isinstance(engine, Engine):
        with engine.begin() as conn:
            conn.execute(text(ddl))
    else:
        raise TypeError(
            "engine 은 SQLAlchemy Engine 또는 Connection 이어야 한다: %r" % type(engine))
    _ENSURED.add(table)
    return table


def existing_shards(engine, base: str) -> list[str]:
    """실재하는 샤드 테이블명을 **오래된 달 → 최근 달** 순으로."""
    if not _BASE_RE.match(base):
        raise ValueError(f"샤드 기준 테이블명이 규칙에 안 맞는다: {base!r}")
    sql = text("""
        SELECT table_name
        FROM   information_schema.tables
        WHERE  table_schema = DATABASE()
          AND  table_name REGEXP :pattern
    """)
    params = {"pattern": f"^{base}_[0-9]{{6}}$"}
    if hasattr(engine, "connect"):
        with engine.connect() as conn:
            rows = conn.execute(sql, params).all()
    else:
        rows = engine.execute(sql, params).all()
    names = [r[0] for r in rows if shard_month(r[0])]
    return sorted(names, key=lambda t: shard_month(t))


def shards_for_range(engine, base: str,
                     start: date | datetime,
                     end: date | datetime) -> list[str]:
    """기간이 걸치는 샤드 중 **실재하는 것만**. (모듈 주석의 함정 2)"""
    wanted = {shard_table(base, m) for m in months_between(start, end)}
    return [t for t in existing_shards(engine, base) if t in wanted]


def union_select(tables: Sequence[str], columns: str = "*",
                 where: str = "", order_by: str = "", limit: Optional[int] = None) -> str:
    """여러 샤드를 훑는 `UNION ALL` 문을 만든다. 샤드가 없으면 빈 문자열.

    `where` 는 바인드 파라미터를 쓴 조각이다(예: `"created_at >= :since"`).
    각 샤드에 **같은 파라미터**가 그대로 들어간다.
    """
    if not tables:
        return ""
    clause = f" WHERE {where}" if where else ""
    parts = [f"SELECT {columns} FROM `{t}`{clause}" for t in tables]
    sql = "\nUNION ALL\n".join(parts) if len(parts) > 1 else parts[0]
    if len(parts) > 1:
        sql = f"SELECT * FROM (\n{sql}\n) AS _u"
    if order_by:
        sql += f" ORDER BY {order_by}"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return sql


# ── 보관 정책 ────────────────────────────────────────────────────

def drop_old_shards(engine, base: str, retention_months: int,
                    apply: bool = False, today: Optional[date] = None) -> dict:
    """`retention_months` 보다 오래된 샤드를 지운다.

    기본이 `apply=False` 인 이유는 파티션 쪽과 같다 — `DROP TABLE` 은 되돌릴 수 없다.
    현재 달 샤드는 어떤 값을 줘도 지우지 않는다.

    Returns:
        `{"dropped": [...], "kept": [...], "cutoff": date}`
    """
    if retention_months is None or retention_months < 1:
        raise ValueError("retention_months 는 1 이상이어야 한다")
    today = today or date.today()
    this_month = date(today.year, today.month, 1)
    cutoff = shift_month(this_month, -retention_months)

    dropped, kept = [], []
    for table in existing_shards(engine, base):
        month = shard_month(table)
        if month < cutoff:
            dropped.append(table)
        else:
            kept.append(table)

    if apply and dropped:
        with engine.begin() as conn:
            for table in dropped:
                conn.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
                _ENSURED.discard(table)

    return {"dropped": dropped, "kept": kept, "cutoff": cutoff, "applied": bool(apply)}


def ensure_months_ahead(engine, base: str, ddl_template: str,
                        months_ahead: int = 2, today: Optional[date] = None) -> list[str]:
    """이번 달부터 `months_ahead` 달 뒤까지 샤드를 미리 만들어 둔다.

    로그 핸들러는 달이 바뀌는 **그 순간** 샤드를 만들어야 하는데, 하필 그때가
    자정이라 배치가 몰려 있는 시각이다. 미리 만들어 두면 DDL 이 바쁜 시각을 피한다.
    """
    today = today or date.today()
    base_month = date(today.year, today.month, 1)
    made = []
    for i in range(months_ahead + 1):
        made.append(ensure_shard(engine, base, ddl_template, shift_month(base_month, i)))
    return made


def shard_stats(engine, base: str) -> list[dict]:
    """샤드별 행 수·용량. 화면/점검용."""
    tables = existing_shards(engine, base)
    if not tables:
        return []
    placeholders = ", ".join(f":t{i}" for i in range(len(tables)))
    params = {f"t{i}": t for i, t in enumerate(tables)}
    sql = text(f"""
        SELECT table_name, table_rows,
               ROUND((data_length + index_length) / 1024 / 1024, 1) AS mb
        FROM   information_schema.tables
        WHERE  table_schema = DATABASE() AND table_name IN ({placeholders})
    """)
    with engine.connect() as conn:
        rows = {r[0]: (r[1], r[2]) for r in conn.execute(sql, params).all()}
    return [
        {"table": t, "month": shard_month(t), "rows": rows.get(t, (0, 0))[0],
         "mb": rows.get(t, (0, 0))[1]}
        for t in tables
    ]
