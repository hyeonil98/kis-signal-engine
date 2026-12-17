"""Collector engine: retry, partial failure, circuit breaker, chunked writes."""

from __future__ import annotations

from typing import Any

import pytest
import requests

from batch_scripts.kis_collector import Job, call_with_retry, run_jobs
from batch_scripts.kis_registry import MAX_CONSECUTIVE_FAILURES, MAX_RETRIES
from common_utils.kis_parse import ParseError
from kis_api._client import KISApiError


def _http_error(msg_cd: str) -> requests.HTTPError:
    resp = requests.Response()
    resp.status_code = 500
    resp._content = (f'{{"rt_cd":"1","msg_cd":"{msg_cd}","msg1":"x"}}').encode()
    return requests.HTTPError(response=resp)


class Flaky:
    """Raises the given errors in order, then returns {'ok': True}."""

    def __init__(self, errors: list[Exception]) -> None:
        self.errors = errors
        self.calls = 0

    def __call__(self) -> dict[str, Any]:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return {"ok": True}


def _no_sleep(_: float) -> None:
    return None


def test_retry_on_rate_limit_http_error_then_success() -> None:
    fn = Flaky([_http_error("EGW00201"), _http_error("EGW00201")])
    assert call_with_retry(fn, sleep=_no_sleep) == {"ok": True}
    assert fn.calls == 3


def test_retry_on_connection_error() -> None:
    fn = Flaky([requests.ConnectionError("reset")])
    assert call_with_retry(fn, sleep=_no_sleep) == {"ok": True}
    assert fn.calls == 2


def test_gives_up_after_max_retries() -> None:
    fn = Flaky([requests.ConnectionError("x")] * (MAX_RETRIES + 1))
    with pytest.raises(requests.ConnectionError):
        call_with_retry(fn, sleep=_no_sleep)
    assert fn.calls == MAX_RETRIES + 1


def test_non_retryable_kis_error_is_not_retried() -> None:
    fn = Flaky([KISApiError("a", "TR", "1", "OPSQ0002", "bad param")])
    with pytest.raises(KISApiError):
        call_with_retry(fn, sleep=_no_sleep)
    assert fn.calls == 1


def test_non_retryable_http_error_is_not_retried() -> None:
    fn = Flaky([_http_error("EGW00123")])
    with pytest.raises(requests.HTTPError):
        call_with_retry(fn, sleep=_no_sleep)
    assert fn.calls == 1


def _bare_server_error(status: int) -> requests.HTTPError:
    resp = requests.Response()
    resp.status_code = status
    resp._content = b"<html>Internal Server Error</html>"
    return requests.HTTPError(response=resp)


def test_bare_5xx_is_retried() -> None:
    # Seen on overseas search_info: sporadic 500 with no KIS body, fine on retry.
    fn = Flaky([_bare_server_error(500), _bare_server_error(502)])
    assert call_with_retry(fn, sleep=_no_sleep) == {"ok": True}
    assert fn.calls == 3


def test_bare_4xx_is_not_retried() -> None:
    fn = Flaky([_bare_server_error(404)])
    with pytest.raises(requests.HTTPError):
        call_with_retry(fn, sleep=_no_sleep)
    assert fn.calls == 1


class FakeSink:
    """Upsert semantics keyed by primary key, like the MySQL table."""

    def __init__(self) -> None:
        self.rows: dict[tuple[Any, ...], dict[str, Any]] = {}
        self.batches: list[int] = []

    def write(self, rows: list[dict[str, Any]]) -> int:
        self.batches.append(len(rows))
        for r in rows:
            self.rows[(r["k"], r["d"])] = r
        return len(rows)


def _fetch_ok(job: Job) -> list[dict[str, Any]]:
    return [{"k": job.target, "d": 1}, {"k": job.target, "d": 2}]


def _jobs(n: int) -> list[Job]:
    return [Job(api_key="api", target=f"{i:06d}") for i in range(n)]


def test_run_jobs_counts_and_writes_in_chunks() -> None:
    sink = FakeSink()
    summary = run_jobs(_jobs(7), _fetch_ok, sink.write, chunk_size=4)
    assert (summary.calls, summary.ok, summary.failed, summary.rows) == (7, 7, 0, 14)
    assert sum(sink.batches) == 14 and max(sink.batches) <= 4 + 1  # flushed at chunk boundary
    assert not summary.aborted


def test_run_jobs_is_idempotent() -> None:
    sink = FakeSink()
    run_jobs(_jobs(3), _fetch_ok, sink.write)
    first = dict(sink.rows)
    run_jobs(_jobs(3), _fetch_ok, sink.write)
    assert sink.rows == first


def test_partial_failure_does_not_stop_others() -> None:
    def fetch(job: Job) -> list[dict[str, Any]]:
        if job.target == "000001":
            raise ParseError("missing field")
        return _fetch_ok(job)

    sink = FakeSink()
    summary = run_jobs(_jobs(3), fetch, sink.write)
    assert (summary.ok, summary.failed) == (2, 1)
    assert summary.failed_by_api == {"api": 1}
    assert len(sink.rows) == 4


def test_circuit_breaker_aborts_after_consecutive_failures() -> None:
    def fetch(job: Job) -> list[dict[str, Any]]:
        raise requests.ConnectionError("down")

    summary = run_jobs(_jobs(MAX_CONSECUTIVE_FAILURES + 30), fetch, FakeSink().write)
    assert summary.aborted
    assert summary.calls == MAX_CONSECUTIVE_FAILURES


def test_fail_ratio() -> None:
    def fetch(job: Job) -> list[dict[str, Any]]:
        if int(job.target) % 2:
            raise ParseError("x")
        return _fetch_ok(job)

    summary = run_jobs(_jobs(10), fetch, FakeSink().write)
    assert summary.fail_ratio == pytest.approx(0.5)


def test_db_write_failure_is_counted_not_raised() -> None:
    from sqlalchemy.exc import OperationalError

    def write(rows: list[dict[str, Any]]) -> int:
        raise OperationalError("INSERT", {}, Exception("gone away"))

    summary = run_jobs(_jobs(3), _fetch_ok, write)
    assert summary.write_failures == 1
    assert summary.failed_rows == 6 and summary.rows == 0


def test_rolling_fail_rate_aborts_even_with_some_successes() -> None:
    from batch_scripts.kis_registry import ROLLING_WINDOW

    def fetch(job: Job) -> list[dict[str, Any]]:
        if int(job.target) % 3 == 0:  # 1 in 3 succeeds -> never 50 in a row
            return _fetch_ok(job)
        raise requests.ConnectionError("flaky")

    summary = run_jobs(_jobs(ROLLING_WINDOW * 5), fetch, FakeSink().write)
    assert summary.aborted
    assert summary.calls == ROLLING_WINDOW


def test_unexpected_error_flushes_buffer_before_propagating() -> None:
    sink = FakeSink()

    def fetch(job: Job) -> list[dict[str, Any]]:
        if job.target == "000002":
            raise AttributeError("bug")
        return _fetch_ok(job)

    with pytest.raises(AttributeError):
        run_jobs(_jobs(5), fetch, sink.write)
    assert len(sink.rows) == 4  # rows from 000000 and 000001 were not lost
