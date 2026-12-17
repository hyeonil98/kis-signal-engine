"""Retention policy for tb_kis_snapshot (batch_scripts/kis_retention.py)."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from batch_scripts.kis_retention import (
    DAILY_KEEP_DAYS,
    DELETE_CHUNK,
    MARKET_KEEP_DAYS,
    MARKET_SCOPES,
    WEEKLY_KEEP_DAYS,
    RetentionPolicy,
    count_purgeable,
    purge_snapshots,
)
from db_utils import db_info

TODAY = date(2026, 12, 11)


class _Result:
    def __init__(self, value: int) -> None:
        self.rowcount = value
        self._value = value

    def scalar_one(self) -> int:
        return self._value


class FakeConn:
    """Records statements and answers each with the next queued number."""

    def __init__(self, answers: list[int]) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.commits = 0

    def execute(self, stmt: Any, params: dict[str, Any], /) -> _Result:
        self.calls.append((" ".join(str(stmt).split()), params))
        return _Result(self.answers.pop(0))

    def commit(self) -> None:
        self.commits += 1


def _flat(name: str) -> str:
    return " ".join(getattr(db_info, name).split())


def _sql_names(conn: FakeConn) -> list[str]:
    """Map each executed statement back to its db_info constant name."""
    names = [n for n in dir(db_info) if "KIS_SNAPSHOT_" in n and n.isupper()]
    rendered = {
        _flat(n).replace(":market_scopes", "(__[POSTCOMPILE_market_scopes])"): n
        for n in names
    }
    return [rendered[sql] for sql, _ in conn.calls]


def test_default_policy_tiers() -> None:
    policy = RetentionPolicy()
    assert (policy.daily_days, policy.weekly_days, policy.market_days) == (
        DAILY_KEEP_DAYS,
        WEEKLY_KEEP_DAYS,
        MARKET_KEEP_DAYS,
    )
    assert DAILY_KEEP_DAYS < WEEKLY_KEEP_DAYS <= MARKET_KEEP_DAYS


def test_cutoffs_count_back_from_today() -> None:
    cut = RetentionPolicy(daily_days=90, weekly_days=365, market_days=730).cutoffs(
        TODAY
    )
    assert cut.daily == date(2026, 9, 12)
    assert cut.weekly == date(2025, 12, 11)
    assert cut.market == date(2024, 12, 11)


@pytest.mark.parametrize(
    ("daily", "weekly", "market"),
    [(0, 365, 730), (90, 30, 730), (90, 365, -1), (400, 365, 730), (90, 365, 100)],
)
def test_invalid_policy_rejected(daily: int, weekly: int, market: int) -> None:
    with pytest.raises(ValueError):
        RetentionPolicy(daily_days=daily, weekly_days=weekly, market_days=market)


def test_market_scopes_cover_domestic_and_us_exchanges() -> None:
    assert set(MARKET_SCOPES) == {"", "NAS", "NYS", "AMS"}


def test_purge_order_maps_to_report_fields() -> None:
    conn = FakeConn([7, 5, 2])
    report = purge_snapshots(conn, TODAY)
    assert _sql_names(conn) == [
        "THIN_KIS_SNAPSHOT_WEEKLY",
        "DELETE_KIS_SNAPSHOT_EXPIRED_TARGET",
        "DELETE_KIS_SNAPSHOT_EXPIRED_MARKET",
    ]
    assert (report.thinned, report.expired_target, report.expired_market) == (7, 5, 2)
    assert report.total == 14


def test_expiry_repeats_full_chunks_and_commits_each() -> None:
    conn = FakeConn([0, DELETE_CHUNK, DELETE_CHUNK, 3, 0])
    report = purge_snapshots(conn, TODAY)
    assert report.expired_target == 2 * DELETE_CHUNK + 3
    assert report.expired_market == 0
    assert conn.commits == len(conn.calls) == 5
    assert all(p["chunk"] == DELETE_CHUNK for _, p in conn.calls[1:])


def test_dry_run_only_counts_and_never_commits() -> None:
    conn = FakeConn([4, 3, 1])
    report = count_purgeable(conn, TODAY)
    assert _sql_names(conn) == [
        "COUNT_KIS_SNAPSHOT_THIN",
        "COUNT_KIS_SNAPSHOT_EXPIRED_TARGET",
        "COUNT_KIS_SNAPSHOT_EXPIRED_MARKET",
    ]
    assert report.total == 8
    assert conn.commits == 0


def test_purge_binds_cutoffs_and_scopes() -> None:
    conn = FakeConn([0, 0, 0])
    purge_snapshots(conn, TODAY, RetentionPolicy(90, 365, 730))
    params = conn.calls[0][1]
    assert params["daily_cutoff"] == date(2026, 9, 12)
    assert params["weekly_cutoff"] == date(2025, 12, 11)
    assert params["market_cutoff"] == date(2024, 12, 11)
    assert params["market_scopes"] == list(MARKET_SCOPES)


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        ("THIN_KIS_SNAPSHOT_WEEKLY", "DELETE"),
        ("DELETE_KIS_SNAPSHOT_EXPIRED_TARGET", "DELETE"),
        ("DELETE_KIS_SNAPSHOT_EXPIRED_MARKET", "DELETE"),
        ("COUNT_KIS_SNAPSHOT_THIN", "SELECT"),
        ("COUNT_KIS_SNAPSHOT_EXPIRED_TARGET", "SELECT"),
        ("COUNT_KIS_SNAPSHOT_EXPIRED_MARKET", "SELECT"),
    ],
)
def test_retention_sql_uses_bind_params_only(name: str, verb: str) -> None:
    sql = _flat(name)
    assert sql.upper().startswith(verb)
    assert ":market_scopes" in sql
    assert "{" not in sql  # every placeholder already resolved, values go through binds


@pytest.mark.parametrize("kind", ["DELETE_KIS_SNAPSHOT", "COUNT_KIS_SNAPSHOT"])
def test_market_and_target_expiry_scopes_not_swapped(kind: str) -> None:
    market = _flat(f"{kind}_EXPIRED_MARKET")
    target = _flat(f"{kind}_EXPIRED_TARGET")
    assert "scope_code IN :market_scopes" in market and "NOT IN" not in market
    assert "scope_code NOT IN :market_scopes" in target
    assert ":market_cutoff" in market and ":weekly_cutoff" in target


def test_thin_keeps_latest_day_per_iso_week_inside_window() -> None:
    sql = _flat("THIN_KIS_SNAPSHOT_WEEKLY")
    assert "MAX(base_date)" in sql
    assert "YEARWEEK(base_date, 3)" in sql  # ISO weeks: no split at year end
    assert "s.base_date < k.keep_date" in sql
    assert ":daily_cutoff" in sql and ":weekly_cutoff" in sql
    assert "NOT IN :market_scopes" in sql
    assert _flat("COUNT_KIS_SNAPSHOT_THIN").endswith(sql.split(" s ", 1)[1])


def test_compressed_table_definition_has_date_index() -> None:
    ddl = db_info.CREATE_KIS_SNAPSHOT
    assert "idx_base_date" in ddl
    assert "ROW_FORMAT=COMPRESSED" in ddl
