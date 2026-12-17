"""Unit tests for db_utils.migrations.index_ddl (no database needed)."""

from __future__ import annotations

from pathlib import Path

import pytest

from db_utils.migrations.index_ddl import (
    IndexSpec,
    UnsafeDdlError,
    parse_add_index,
    pending_statements,
    rollback_statement,
)

ADD_DATE = (
    "ALTER TABLE daily_stock_prices ADD INDEX idx_date (stck_bsop_date), "
    "ALGORITHM=INPLACE, LOCK=NONE"
)


def test_parse_add_index_extracts_table_and_index() -> None:
    assert parse_add_index(ADD_DATE) == IndexSpec(
        "daily_stock_prices", "idx_date", ("stck_bsop_date",)
    )


def test_parse_add_index_handles_backticks_and_newlines() -> None:
    stmt = (
        "ALTER TABLE `daily_stock_prices`\n  ADD INDEX `idx_date` (`stck_bsop_date`),\n"
        "  ALGORITHM=INPLACE, LOCK=NONE"
    )
    assert parse_add_index(stmt) == IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))


def test_parse_add_index_rejects_non_add_index_statement() -> None:
    with pytest.raises(UnsafeDdlError):
        parse_add_index("ALTER TABLE daily_stock_prices DROP INDEX idx_date")


@pytest.mark.parametrize(
    "stmt",
    [
        # Without LOCK=NONE MySQL may silently pick a blocking algorithm.
        "ALTER TABLE daily_stock_prices ADD INDEX idx_date (stck_bsop_date)",
        "ALTER TABLE daily_stock_prices ADD INDEX idx_date (stck_bsop_date), ALGORITHM=COPY",
        (
            "ALTER TABLE daily_stock_prices ADD INDEX idx_date (stck_bsop_date), "
            "ALGORITHM=INPLACE, LOCK=SHARED"
        ),
    ],
)
def test_parse_add_index_requires_online_ddl(stmt: str) -> None:
    with pytest.raises(UnsafeDdlError):
        parse_add_index(stmt)


def test_pending_statements_skips_existing_indexes() -> None:
    other = (
        "ALTER TABLE tb_candle_patterns ADD INDEX idx_x (stck_bsop_date), "
        "ALGORITHM=INPLACE, LOCK=NONE"
    )
    existing = {IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))}
    assert pending_statements([ADD_DATE, other], existing) == [other]


def test_pending_statements_returns_all_when_nothing_exists() -> None:
    assert pending_statements([ADD_DATE], set()) == [ADD_DATE]


def test_pending_statements_rejects_unsafe_statement_even_if_existing() -> None:
    unsafe = "ALTER TABLE daily_stock_prices ADD INDEX idx_date (stck_bsop_date)"
    with pytest.raises(UnsafeDdlError):
        pending_statements(
            [unsafe], {IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))}
        )


def test_rollback_statement_drops_the_same_index() -> None:
    assert rollback_statement(IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))) == (
        "ALTER TABLE daily_stock_prices DROP INDEX idx_date, ALGORITHM=INPLACE, LOCK=NONE"
    )


@pytest.mark.parametrize("table,index", [("t; DROP TABLE x", "idx"), ("t", "idx`--")])
def test_rollback_statement_rejects_unsafe_identifiers(table: str, index: str) -> None:
    with pytest.raises(UnsafeDdlError):
        rollback_statement(IndexSpec(table, index))


def test_migration_file_statements_are_all_safe_add_index() -> None:
    from db_utils.migrations.index_ddl import ADD_INDEX_SQL_PATH, load_statements

    stmts = load_statements(ADD_INDEX_SQL_PATH)
    assert stmts, "migration file must contain at least one statement"
    specs = [parse_add_index(stmt) for stmt in stmts]
    assert IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",)) in specs


def test_load_statements_strips_comments_and_blank_parts(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import load_statements

    sql = tmp_path / "x.sql"
    sql.write_text("-- header\n\n" + ADD_DATE + ";\n-- trailing note\n;\n", encoding="utf-8")
    assert load_statements(sql) == [ADD_DATE]


_SAFE_TAIL = ", ALGORITHM=INPLACE, LOCK=NONE"


@pytest.mark.parametrize(
    "stmt",
    [
        # Extra clauses after the index definition (review finding 1).
        "ALTER TABLE t ADD INDEX i (c), DROP INDEX uk" + _SAFE_TAIL,
        "ALTER TABLE t ADD INDEX i (c), DROP COLUMN x" + _SAFE_TAIL,
        "ALTER TABLE t ADD INDEX i (c), ADD INDEX j (d)" + _SAFE_TAIL,
        "ALTER TABLE t ADD INDEX i (c)" + _SAFE_TAIL + ", ALGORITHM=COPY",
        "ALTER TABLE t ADD INDEX i (c) /*!50000 , DROP INDEX uk */" + _SAFE_TAIL,
        # Online keywords only inside comments or strings (review finding 2).
        "ALTER TABLE t ADD INDEX i (c) -- ALGORITHM=INPLACE, LOCK=NONE",
        "ALTER TABLE t ADD INDEX i (c) # ALGORITHM=INPLACE, LOCK=NONE",
        "ALTER TABLE t ADD INDEX i (c) /* ALGORITHM=INPLACE LOCK=NONE */",
        "ALTER TABLE t ADD INDEX i (c) COMMENT 'ALGORITHM=INPLACE LOCK=NONE'",
        # Malformed or out-of-scope identifiers.
        "ALTER TABLE `t ADD INDEX i (c)" + _SAFE_TAIL,
        "ALTER TABLE db.t ADD INDEX i (c)" + _SAFE_TAIL,
        "ALTER TABLE t ADD INDEX i (c); DROP TABLE t" + _SAFE_TAIL,
    ],
)
def test_parse_add_index_rejects_bypass_attempts(stmt: str) -> None:
    with pytest.raises(UnsafeDdlError):
        parse_add_index(stmt)


def test_parse_add_index_returns_columns_and_accepts_composite() -> None:
    spec = parse_add_index("ALTER TABLE t ADD INDEX i (a, `b`)" + _SAFE_TAIL)
    assert spec == IndexSpec("t", "i", ("a", "b"))


def test_pending_statements_matches_index_names_case_insensitively() -> None:
    stmt = "ALTER TABLE daily_stock_prices ADD INDEX IDX_DATE (stck_bsop_date)" + _SAFE_TAIL
    existing = {IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))}
    assert pending_statements([stmt], existing) == []


def test_pending_statements_rejects_same_name_on_different_columns() -> None:
    existing = {IndexSpec("daily_stock_prices", "idx_date", ("short_code",))}
    with pytest.raises(UnsafeDdlError):
        pending_statements([ADD_DATE], existing)


@pytest.mark.parametrize("bad", ["/* block */\n", "# hash\n", "x -- inline\n", "'quoted'\n"])
def test_load_statements_rejects_files_with_unsupported_syntax(tmp_path: Path, bad: str) -> None:
    from db_utils.migrations.index_ddl import load_statements

    sql = tmp_path / "x.sql"
    sql.write_text(bad + ADD_DATE + ";\n", encoding="utf-8")
    with pytest.raises(UnsafeDdlError):
        load_statements(sql)


def test_load_statements_rejects_empty_file(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import load_statements

    sql = tmp_path / "x.sql"
    sql.write_text("-- nothing here\n", encoding="utf-8")
    with pytest.raises(UnsafeDdlError):
        load_statements(sql)


class FakeDb:
    def __init__(self, existing: set[IndexSpec]) -> None:
        self.existing = existing
        self.executed: list[str] = []
        self.lookups = 0

    def fetch_existing(self, tables: set[str]) -> set[IndexSpec]:
        self.lookups += 1
        return self.existing

    def execute(self, stmt: str) -> None:
        self.executed.append(stmt)


def _sql_file(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "m.sql"
    path.write_text(body, encoding="utf-8")
    return path


def test_run_add_indexes_applies_pending(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import run_add_indexes

    db = FakeDb(set())
    code = run_add_indexes(
        _sql_file(tmp_path, ADD_DATE + ";"), db.fetch_existing, db.execute, False
    )
    assert code == 0 and db.executed == [ADD_DATE]


def test_run_add_indexes_dry_run_executes_nothing(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import run_add_indexes

    db = FakeDb(set())
    path = _sql_file(tmp_path, ADD_DATE + ";")
    assert run_add_indexes(path, db.fetch_existing, db.execute, True) == 0
    assert db.executed == []


def test_run_add_indexes_skips_existing(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import run_add_indexes

    db = FakeDb({IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))})
    assert (
        run_add_indexes(_sql_file(tmp_path, ADD_DATE + ";"), db.fetch_existing, db.execute, False)
        == 0
    )
    assert db.executed == []


def test_run_add_indexes_unsafe_file_never_touches_db(tmp_path: Path) -> None:
    from db_utils.migrations.index_ddl import EXIT_UNSAFE, run_add_indexes

    db = FakeDb(set())
    path = _sql_file(
        tmp_path, "ALTER TABLE t ADD INDEX i (c), DROP INDEX uk, ALGORITHM=INPLACE, LOCK=NONE;"
    )
    assert run_add_indexes(path, db.fetch_existing, db.execute, False) == EXIT_UNSAFE
    assert db.lookups == 0 and db.executed == []


@pytest.mark.parametrize("ident", ["Kidx", "ſt"])  # Kelvin sign, long s
def test_parse_add_index_rejects_non_ascii_identifiers(ident: str) -> None:
    with pytest.raises(UnsafeDdlError):
        parse_add_index(f"ALTER TABLE {ident} ADD INDEX {ident} (c)" + _SAFE_TAIL)


def test_pending_statements_compares_columns_case_insensitively() -> None:
    stmt = "ALTER TABLE daily_stock_prices ADD INDEX idx_date (STCK_BSOP_DATE)" + _SAFE_TAIL
    existing = {IndexSpec("daily_stock_prices", "idx_date", ("stck_bsop_date",))}
    assert pending_statements([stmt], existing) == []


def test_pending_statements_rejects_duplicate_statements() -> None:
    with pytest.raises(UnsafeDdlError):
        pending_statements([ADD_DATE, ADD_DATE], set())
