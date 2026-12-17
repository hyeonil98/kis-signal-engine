"""History backfill into the feature tables (batch_scripts/kis_feature_backfill.py)."""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta
from typing import Any

import pytest

from batch_scripts.kis_collector import Job
from batch_scripts.kis_feature_backfill import (
    MAX_CALLS_PER_JOB,
    OPINION_PAGE_ROWS,
    PROGRESS,
    SHORT_SALE_SPAN_DAYS,
    TARGET,
    Progress,
    backfill_overrides,
    make_backfill_fetch,
    next_cursor,
    plan_progress,
    progress_jobs,
    split_by_target,
    until,
)
from batch_scripts.kis_features import (
    CREDIT_KEY,
    OPINION_KEY,
    PROGRAM_KEY,
    SHORT_SALE_KEY,
)
from batch_scripts.kis_params import build_request
from tests.kis_collect.conftest import load_probe

BASE = date(2026, 12, 10)
NOW = datetime(2026, 12, 10, 22, 0)
START = date(2024, 12, 10)


def _ymd(d: date) -> str:
    return d.strftime("%Y%m%d")


# ── request parameters ───────────────────────────────────────────────────────
def test_backfill_overrides_per_api() -> None:
    cursor = date(2025, 6, 30)
    assert (
        backfill_overrides(CREDIT_KEY, "005930", cursor, START)["fid_input_date_1"]
        == "20250630"
    )
    assert (
        backfill_overrides(PROGRAM_KEY, "005930", cursor, START)["fid_input_date_1"]
        == "20250630"
    )
    short = backfill_overrides(SHORT_SALE_KEY, "005930", cursor, START)
    assert short["fid_input_date_2"] == "20250630"
    assert short["fid_input_date_1"] == _ymd(
        cursor - timedelta(days=SHORT_SALE_SPAN_DAYS)
    )
    opinion = backfill_overrides(OPINION_KEY, "005930", cursor, START)
    assert (opinion["fid_input_date_1"], opinion["fid_input_date_2"]) == (
        "20241210",
        "20250630",
    )


def test_short_sale_window_never_starts_before_target() -> None:
    cursor = START + timedelta(days=10)
    assert backfill_overrides(SHORT_SALE_KEY, "005930", cursor, START)[
        "fid_input_date_1"
    ] == _ymd(START)


@pytest.mark.parametrize("key", [CREDIT_KEY, PROGRAM_KEY, SHORT_SALE_KEY, OPINION_KEY])
def test_overrides_map_to_real_kis_fields(key: str) -> None:
    req = build_request(
        key, backfill_overrides(key, "005930", date(2025, 6, 30), START)
    )
    assert req["FID_INPUT_ISCD"] == "005930"
    assert req["FID_INPUT_DATE_1"]


# ── cursor movement ──────────────────────────────────────────────────────────
def test_next_cursor_moves_before_oldest_row() -> None:
    body = load_probe(PROGRAM_KEY)  # rows 2026-12-08..10
    assert next_cursor(PROGRAM_KEY, body, BASE, START) == date(2026, 12, 7)


def test_next_cursor_done_on_empty_or_target_reached() -> None:
    assert next_cursor(PROGRAM_KEY, {"output": []}, BASE, START) is None
    assert (
        next_cursor(PROGRAM_KEY, load_probe(PROGRAM_KEY), BASE, date(2026, 12, 8))
        is None
    )


def test_credit_cursor_uses_settle_date() -> None:
    body = load_probe(CREDIT_KEY)  # input date is a settlement date (T+2)
    oldest_settle = min(i["stlm_date"] for i in body["output"])
    expected = date(
        int(oldest_settle[:4]), int(oldest_settle[4:6]), int(oldest_settle[6:])
    ) - timedelta(days=1)
    assert next_cursor(CREDIT_KEY, body, date(2024, 5, 8), date(2023, 1, 1)) == expected


def test_short_sale_partial_page_jumps_to_window_start() -> None:
    cursor = date(2024, 3, 28)
    body = load_probe(SHORT_SALE_KEY)  # 3 rows < page size: window fully covered
    window_start = cursor - timedelta(days=SHORT_SALE_SPAN_DAYS)
    assert next_cursor(
        SHORT_SALE_KEY, body, cursor, date(2023, 1, 1)
    ) == window_start - timedelta(days=1)


def test_opinion_partial_page_is_done() -> None:
    assert next_cursor(OPINION_KEY, load_probe(OPINION_KEY), BASE, START) is None


def test_opinion_cursor_full_page_same_day_guard() -> None:
    body = copy.deepcopy(load_probe(OPINION_KEY))
    item = body["output"][0]
    body["output"] = [dict(item, stck_bsop_date="20250613")] * OPINION_PAGE_ROWS
    # The oldest event day may continue on the next page → re-ask that day.
    assert next_cursor(OPINION_KEY, body, date(2025, 6, 17), START) == date(2025, 6, 13)
    # A page filled by the cursor day itself must still move back to avoid looping.
    assert next_cursor(OPINION_KEY, body, date(2025, 6, 13), START) == date(2025, 6, 12)


# ── progress / jobs ──────────────────────────────────────────────────────────
def test_plan_progress_seeds_new_and_reopens_extended_target() -> None:
    stored = {
        (PROGRAM_KEY, "005930"): Progress(
            target_start=date(2025, 12, 10), cursor_date=date(2025, 12, 10), done=True
        )
    }
    plan = plan_progress(["005930", "000660"], (PROGRAM_KEY,), stored, BASE, START)
    assert plan[(PROGRAM_KEY, "000660")] == Progress(START, BASE, False)
    reopened = plan[(PROGRAM_KEY, "005930")]
    assert reopened.target_start == START and not reopened.done
    assert reopened.cursor_date == date(2025, 12, 9)


def test_progress_jobs_code_major_and_skip_done() -> None:
    progress = {
        (PROGRAM_KEY, "A"): Progress(START, BASE, False),
        (CREDIT_KEY, "A"): Progress(START, BASE, False),
        (OPINION_KEY, "A"): Progress(START, BASE, True),
        (OPINION_KEY, "B"): Progress(START, BASE, False),
        (PROGRAM_KEY, "B"): Progress(START, BASE, False),
        (CREDIT_KEY, "B"): Progress(START, BASE, False),
    }
    jobs = progress_jobs(["A", "B"], (PROGRAM_KEY, CREDIT_KEY, OPINION_KEY), progress)
    assert [(j.target, j.api_key) for j in jobs] == [
        ("A", PROGRAM_KEY), ("A", CREDIT_KEY),
        ("B", PROGRAM_KEY), ("B", CREDIT_KEY), ("B", OPINION_KEY),
    ]  # fmt: skip


def test_until_stops_at_deadline() -> None:
    ticks = iter([0.0, 1.0, 5.0, 11.0, 12.0])
    jobs = [Job(PROGRAM_KEY, c) for c in "ABCDE"]
    assert [j.target for j in until(jobs, 10.0, lambda: next(ticks))] == ["A", "B", "C"]


# ── fetch ────────────────────────────────────────────────────────────────────
def _program_page(end: date, n: int = 30) -> dict[str, Any]:
    item = load_probe(PROGRAM_KEY)["output"][0]
    days = [end - timedelta(days=i) for i in range(n)]
    return {"output": [dict(item, stck_bsop_date=_ymd(d)) for d in days]}


def _program_call(calls: list[dict[str, Any]] | None = None) -> Any:
    def call_key(key: str, params: dict[str, Any]) -> dict[str, Any]:
        if calls is not None:
            calls.append(params)
        raw = params["FID_INPUT_DATE_1"]
        return _program_page(date(int(raw[:4]), int(raw[4:6]), int(raw[6:])))

    return call_key


def test_fetch_walks_back_until_target_and_emits_progress_row() -> None:
    calls: list[dict[str, Any]] = []
    target = BASE - timedelta(days=75)
    progress = {(PROGRAM_KEY, "005930"): Progress(target, BASE, False)}
    fetch = make_backfill_fetch(_program_call(calls), progress, BASE, lambda: NOW)
    rows = fetch(Job(PROGRAM_KEY, "005930"))
    data = [r for r in rows if r[TARGET] == PROGRAM_KEY]
    prog = [r for r in rows if r[TARGET] == PROGRESS]
    assert len(calls) == 3  # 30-day pages: 75 days need three
    assert min(r["trade_date"] for r in data) <= target
    assert prog == [
        dict(prog[0], api_key=PROGRAM_KEY, short_code="005930", done=1, calls=3)
    ]
    # Nothing is committed yet, so the in-memory cursor must not move.
    assert progress[(PROGRAM_KEY, "005930")] == Progress(target, BASE, False)


def test_fetch_respects_max_calls_per_job() -> None:
    def call_key(key: str, params: dict[str, Any]) -> dict[str, Any]:
        end = date(
            int(params["FID_INPUT_DATE_1"][:4]),
            int(params["FID_INPUT_DATE_1"][4:6]),
            int(params["FID_INPUT_DATE_1"][6:]),
        )
        return _program_page(end)

    progress = {(PROGRAM_KEY, "005930"): Progress(date(2000, 1, 1), BASE, False)}
    rows = make_backfill_fetch(call_key, progress, BASE, lambda: NOW)(
        Job(PROGRAM_KEY, "005930")
    )
    prog = next(r for r in rows if r[TARGET] == PROGRESS)
    assert prog["calls"] == MAX_CALLS_PER_JOB and prog["done"] == 0
    assert prog["cursor_date"] == BASE - timedelta(days=30 * MAX_CALLS_PER_JOB)


def test_split_by_target_strips_routing_key() -> None:
    rows = [
        {TARGET: PROGRAM_KEY, "a": 1},
        {TARGET: PROGRESS, "b": 2},
        {TARGET: PROGRAM_KEY, "a": 3},
    ]
    groups = split_by_target(rows)
    assert groups == {PROGRAM_KEY: [{"a": 1}, {"a": 3}], PROGRESS: [{"b": 2}]}


# ── passes ───────────────────────────────────────────────────────────────────
from batch_scripts.kis_collector import CollectSummary  # noqa: E402
from batch_scripts.kis_feature_backfill import run_passes  # noqa: E402


def test_run_passes_repeats_until_no_jobs_and_merges_summaries() -> None:
    remaining = [
        [Job(PROGRAM_KEY, "A"), Job(PROGRAM_KEY, "B")],
        [Job(PROGRAM_KEY, "B")],
        [],
    ]
    seen: list[int] = []

    def run_pass(jobs: list[Job]) -> CollectSummary:
        seen.append(len(jobs))
        return CollectSummary(calls=len(jobs), ok=len(jobs), rows=10 * len(jobs))

    total = run_passes(
        lambda: remaining.pop(0), run_pass, deadline=100.0, monotonic=lambda: 0.0
    )
    assert seen == [2, 1]
    assert (total.calls, total.ok, total.rows) == (3, 3, 30)


def test_run_passes_stops_at_deadline_or_when_a_pass_makes_no_progress() -> None:
    jobs = [Job(PROGRAM_KEY, "A")]
    failing = run_passes(
        lambda: jobs, lambda j: CollectSummary(calls=1, failed=1), 100.0, lambda: 0.0
    )
    assert failing.calls == 1  # no success → no second pass on the same broken job
    ticks = iter([0.0, 200.0])
    timed = run_passes(
        lambda: jobs,
        lambda j: CollectSummary(calls=1, ok=1),
        100.0,
        lambda: next(ticks),
    )
    assert timed.calls == 1


# ── review fixes ─────────────────────────────────────────────────────────────
from common_utils.kis_parse import ParseError  # noqa: E402


class _Conn:
    def __init__(self, fail: bool) -> None:
        self.fail = fail
        self.executed: list[str] = []

    def execute(self, stmt: Any, params: Any) -> None:
        if self.fail:
            raise RuntimeError("deadlock")
        self.executed.append(str(stmt))


class _Engine:
    def __init__(self, fail: bool = False) -> None:
        self.conn = _Conn(fail)

    def begin(self) -> Any:
        engine = self

        class _Ctx:
            def __enter__(self) -> _Conn:
                return engine.conn

            def __exit__(self, *exc: object) -> None:
                return None

        return _Ctx()


def _fetched_rows(progress: dict[tuple[str, str], Progress]) -> list[dict[str, Any]]:
    return make_backfill_fetch(_program_call(), progress, BASE, lambda: NOW)(
        Job(PROGRAM_KEY, "005930")
    )


def test_progress_moves_only_after_commit() -> None:
    from batch_scripts.kis_feature_backfill import write_grouped

    progress = {
        (PROGRAM_KEY, "005930"): Progress(BASE - timedelta(days=75), BASE, False)
    }
    rows = _fetched_rows(progress)
    written = write_grouped(_Engine(), progress)(rows)
    assert written > 0
    assert progress[(PROGRAM_KEY, "005930")].done


def test_failed_write_leaves_progress_for_refetch() -> None:
    from batch_scripts.kis_feature_backfill import write_grouped

    before = Progress(BASE - timedelta(days=75), BASE, False)
    progress = {(PROGRAM_KEY, "005930"): before}
    with pytest.raises(RuntimeError):
        write_grouped(_Engine(fail=True), progress)(_fetched_rows(progress))
    assert progress[(PROGRAM_KEY, "005930")] == before


def test_cursor_that_does_not_move_raises() -> None:
    # API ignored the requested date and answered with rows newer than the cursor.
    with pytest.raises(ParseError):
        next_cursor(PROGRAM_KEY, load_probe(PROGRAM_KEY), date(2026, 12, 1), START)


def test_short_sale_empty_window_keeps_paging_back() -> None:
    cursor = date(2025, 6, 30)
    expected = cursor - timedelta(days=SHORT_SALE_SPAN_DAYS + 1)
    assert next_cursor(SHORT_SALE_KEY, {"output2": []}, cursor, START) == expected
    assert (
        next_cursor(SHORT_SALE_KEY, {"output2": []}, START + timedelta(days=5), START)
        is None
    )


def test_short_sale_window_fits_reply_cap() -> None:
    weekdays = sum(
        (date(2025, 1, 1) + timedelta(days=i)).weekday() < 5
        for i in range(SHORT_SALE_SPAN_DAYS + 1)
    )
    assert weekdays < 100


def test_run_batch_step_constants_exist() -> None:
    # run_batch imports these lazily inside the step, so a missing name only fails at run time.
    from batch_scripts import kis_feature_backfill as bf

    assert bf.BACKFILL_RATE < 20  # app-key limit shared with live bots
    assert bf.BACKFILL_DEFAULT_DAYS > 0 and bf.BACKFILL_DEFAULT_MINUTES > 0
