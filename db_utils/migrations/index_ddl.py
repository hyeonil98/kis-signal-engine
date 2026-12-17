"""Pure helpers for online ADD INDEX migrations (no DB access here).

Kept separate from apply.py so the safety rules can be unit-tested without MySQL.

Accepted grammar is deliberately tiny — exactly one statement shape, matched in full:

    ALTER TABLE <t> ADD INDEX <i> (<col>[, <col>...]), ALGORITHM=INPLACE, LOCK=NONE

Migration files may contain only full-line ``--`` comments besides such statements.
Block comments, ``#``, inline ``--`` and quotes are rejected outright, because MySQL
executes ``/*! ... */`` version comments and a naive splitter mis-reads ``;`` inside them.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

ADD_INDEX_SQL_PATH = Path(__file__).with_name("03_add_date_index.sql")

_LINE_COMMENT = "--"
_FORBIDDEN_TOKENS = ("/*", "*/", "#", "'", '"')
_PREVIEW_CHARS = 80

_BARE_IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
_BARE_IDENT_RE = re.compile(_BARE_IDENT)
# Backticks must be balanced: either `name` or name, never a lone backtick.
_IDENT = rf"(?:`({_BARE_IDENT})`|({_BARE_IDENT}))"
_COL = rf"(?:`{_BARE_IDENT}`|{_BARE_IDENT})"
_ADD_INDEX_RE = re.compile(
    rf"ALTER\s+TABLE\s+{_IDENT}\s+ADD\s+INDEX\s+{_IDENT}\s*"
    rf"\(\s*({_COL}(?:\s*,\s*{_COL})*)\s*\)\s*,\s*"
    # Without LOCK=NONE MySQL may pick a blocking algorithm and stall batch writers.
    r"ALGORITHM\s*=\s*INPLACE\s*,\s*LOCK\s*=\s*NONE",
    # ASCII: with IGNORECASE alone [A-Za-z] also matches the Kelvin sign and similar.
    re.IGNORECASE | re.ASCII,
)


class UnsafeDdlError(ValueError):
    """Raised for statements or files this tool refuses to run."""


@dataclass(frozen=True)
class IndexSpec:
    table: str
    index_name: str
    columns: tuple[str, ...] = ()

    @property
    def key(self) -> tuple[str, str]:
        # MySQL index names are case-insensitive; table names are on Linux but we
        # compare the index part case-insensitively to match server behaviour.
        return (self.table, self.index_name.casefold())

    @property
    def column_key(self) -> tuple[str, ...]:
        return tuple(col.casefold() for col in self.columns)


def _preview(stmt: str) -> str:
    return " ".join(stmt.split())[:_PREVIEW_CHARS]


def load_statements(path: Path) -> list[str]:
    """Read a migration file; only full-line ``--`` comments are allowed besides DDL."""
    kept: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith(_LINE_COMMENT):
            continue
        if _LINE_COMMENT in line or any(tok in line for tok in _FORBIDDEN_TOKENS):
            raise UnsafeDdlError(f"unsupported comment/quote syntax in {path.name}: {line!r}")
        kept.append(line)
    stmts = [stmt.strip() for stmt in "\n".join(kept).split(";") if stmt.strip()]
    if not stmts:
        raise UnsafeDdlError(f"no statements in {path.name}")
    return stmts


def parse_add_index(stmt: str) -> IndexSpec:
    """Return the index an online ADD INDEX statement creates; reject anything else."""
    match = _ADD_INDEX_RE.fullmatch(stmt.strip())
    if match is None:
        raise UnsafeDdlError(f"not a single online ADD INDEX statement: {_preview(stmt)}")
    table = match.group(1) or match.group(2)
    index_name = match.group(3) or match.group(4)
    columns = tuple(col.strip().strip("`") for col in match.group(5).split(","))
    return IndexSpec(table, index_name, columns)


def pending_statements(stmts: Iterable[str], existing: set[IndexSpec]) -> list[str]:
    """Validate every statement, then keep those whose index does not exist yet.

    An existing index with the same name but different columns is an error rather than
    a silent skip — it means the file and the live schema disagree.
    """
    by_key = {spec.key: spec for spec in existing}
    pending: list[str] = []
    seen: set[tuple[str, str]] = set()
    for stmt in stmts:
        spec = parse_add_index(stmt)
        if spec.key in seen:
            raise UnsafeDdlError(f"duplicate statement for {spec.table}.{spec.index_name}")
        seen.add(spec.key)
        found = by_key.get(spec.key)
        if found is None:
            pending.append(stmt)
        elif found.column_key != spec.column_key:
            raise UnsafeDdlError(
                f"{spec.table}.{spec.index_name} exists on {found.columns}, "
                f"file wants {spec.columns}"
            )
    return pending


def rollback_statement(spec: IndexSpec) -> str:
    """Online DROP INDEX that undoes an ADD INDEX."""
    for name in (spec.table, spec.index_name):
        if _BARE_IDENT_RE.fullmatch(name) is None:
            raise UnsafeDdlError(f"unsafe identifier: {name!r}")
    return f"ALTER TABLE {spec.table} DROP INDEX {spec.index_name}, ALGORITHM=INPLACE, LOCK=NONE"


EXIT_OK = 0
EXIT_UNSAFE = 2


def run_add_indexes(
    path: Path,
    fetch_existing: Callable[[set[str]], set[IndexSpec]],
    execute: Callable[[str], None],
    dry_run: bool,
) -> int:
    """Validate the whole file first, then apply only missing indexes.

    DB access is injected so the decision flow is testable without MySQL; nothing
    reaches the database until every statement in the file has passed validation.
    """
    try:
        stmts = load_statements(path)
        specs = [parse_add_index(stmt) for stmt in stmts]
        pending = pending_statements(stmts, fetch_existing({s.table for s in specs}))
    except UnsafeDdlError as exc:
        print(f"[REFUSED] {exc}")
        return EXIT_UNSAFE

    print(f"{path}\n적용 대상 {len(pending)}개 (이미 있는 인덱스는 건너뜀):")
    for stmt in pending:
        print(f"  {' '.join(stmt.split())}")
    if dry_run or not pending:
        print("\n--dry-run 이라 아무것도 바꾸지 않았다." if dry_run else "\n할 일이 없다.")
        return EXIT_OK

    for stmt in pending:
        spec = parse_add_index(stmt)
        started = time.monotonic()
        execute(stmt)
        print(f"    [OK] ({time.monotonic() - started:.1f}s) {spec.table}.{spec.index_name}")
        print(f"         되돌리기: {rollback_statement(spec)};")
    return EXIT_OK
