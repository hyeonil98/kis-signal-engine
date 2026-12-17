"""Retention policy for tb_kis_snapshot.

Why tiered instead of a flat cutoff:
- Per-instrument rows are ~95% of the volume, and many of those APIs return
  overlapping date windows, so old days only need a weekly sample. The kept
  day is the last one of each ISO week, which is the weekend full-universe run.
- Market-level rows (rankings, sectors, exchanges) are tiny, and their daily
  history is what a backtest cannot rebuild later, so they live longest.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Protocol

from sqlalchemy import TextClause, bindparam, text

from batch_scripts.kis_generic import US_EXCHANGES
from db_utils import db_info

DAILY_KEEP_DAYS = 90
WEEKLY_KEEP_DAYS = 365
MARKET_KEEP_DAYS = 730
# Rows per expiry DELETE; committing each chunk keeps a
# long-stalled cron from building one huge undo log.
DELETE_CHUNK = 5000
# Market-level scope codes: domestic market rows use "", overseas ones the exchange.
MARKET_SCOPES: tuple[str, ...] = ("", *US_EXCHANGES)


class _Executor(Protocol):
    def execute(self, statement: Any, parameters: dict[str, Any], /) -> Any: ...

    def commit(self) -> None: ...


@dataclass(frozen=True)
class Cutoffs:
    daily: date
    weekly: date
    market: date


@dataclass(frozen=True)
class RetentionPolicy:
    """Days kept per tier; the cutoff day itself stays, so daily_days=90 keeps 91."""

    daily_days: int = DAILY_KEEP_DAYS
    weekly_days: int = WEEKLY_KEEP_DAYS
    market_days: int = MARKET_KEEP_DAYS

    def __post_init__(self) -> None:
        if min(self.daily_days, self.weekly_days, self.market_days) <= 0:
            raise ValueError("retention days must be positive")
        if not self.daily_days <= self.weekly_days <= self.market_days:
            raise ValueError("expected daily_days <= weekly_days <= market_days")

    def cutoffs(self, today: date) -> Cutoffs:
        return Cutoffs(
            daily=today - timedelta(days=self.daily_days),
            weekly=today - timedelta(days=self.weekly_days),
            market=today - timedelta(days=self.market_days),
        )


@dataclass(frozen=True)
class RetentionReport:
    thinned: int
    expired_target: int
    expired_market: int

    @property
    def total(self) -> int:
        return self.thinned + self.expired_target + self.expired_market


def _statement(sql: str) -> TextClause:
    return text(sql).bindparams(bindparam("market_scopes", expanding=True))


def _params(today: date, policy: RetentionPolicy | None) -> dict[str, Any]:
    cut = (policy or RetentionPolicy()).cutoffs(today)
    return {
        "daily_cutoff": cut.daily,
        "weekly_cutoff": cut.weekly,
        "market_cutoff": cut.market,
        "market_scopes": list(MARKET_SCOPES),
    }


def count_purgeable(
    conn: _Executor, today: date, policy: RetentionPolicy | None = None
) -> RetentionReport:
    """Dry run: count what purge_snapshots would delete, taking no write locks."""
    params = _params(today, policy)
    counts = [
        conn.execute(_statement(sql), params).scalar_one()
        for sql in (
            db_info.COUNT_KIS_SNAPSHOT_THIN,
            db_info.COUNT_KIS_SNAPSHOT_EXPIRED_TARGET,
            db_info.COUNT_KIS_SNAPSHOT_EXPIRED_MARKET,
        )
    ]
    return RetentionReport(*counts)


def _delete_chunked(conn: _Executor, sql: str, params: dict[str, Any]) -> int:
    total = 0
    while True:
        deleted = conn.execute(
            _statement(sql), {**params, "chunk": DELETE_CHUNK}
        ).rowcount
        conn.commit()
        total += deleted
        if deleted < DELETE_CHUNK:
            return total


def purge_snapshots(
    conn: _Executor, today: date, policy: RetentionPolicy | None = None
) -> RetentionReport:
    """Apply the policy, committing after each statement or chunk."""
    params = _params(today, policy)
    # A multi-table DELETE takes no LIMIT; a daily run only thins about one day of rows.
    thinned = conn.execute(
        _statement(db_info.THIN_KIS_SNAPSHOT_WEEKLY), params
    ).rowcount
    conn.commit()
    return RetentionReport(
        thinned=thinned,
        expired_target=_delete_chunked(
            conn, db_info.DELETE_KIS_SNAPSHOT_EXPIRED_TARGET, params
        ),
        expired_market=_delete_chunked(
            conn, db_info.DELETE_KIS_SNAPSHOT_EXPIRED_MARKET, params
        ),
    )
