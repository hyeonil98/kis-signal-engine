"""Generic collection loop: retry, partial failure, circuit breaker, chunked writes.

No KIS or DB objects are created here; callers inject `fetch` and `write`, which keeps
the control flow unit-testable.
"""

from __future__ import annotations

import json
import logging
import time
from collections import Counter, deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

import requests
from sqlalchemy.exc import SQLAlchemyError

from batch_scripts.kis_registry import (
    BACKOFF_BASE_SEC,
    DB_CHUNK,
    MAX_CONSECUTIVE_FAILURES,
    MAX_RETRIES,
    RETRYABLE_MSG_CODES,
    ROLLING_MAX_FAIL_RATIO,
    ROLLING_WINDOW,
)
from common_utils.kis_parse import ParseError
from kis_api._client import KISApiError

logger = logging.getLogger(__name__)

Row = dict[str, Any]
_LOG_CHARS = 160
# Errors that mean "this one job failed"; anything else is a bug and propagates.
JOB_ERRORS = (KISApiError, requests.RequestException, ParseError, SQLAlchemyError)


@dataclass(frozen=True)
class Job:
    api_key: str
    target: str
    variant: str = ""


@dataclass
class CollectSummary:
    calls: int = 0
    ok: int = 0
    failed: int = 0
    rows: int = 0
    aborted: bool = False
    write_failures: int = 0
    failed_rows: int = 0
    failed_by_api: Counter[str] = field(default_factory=Counter)

    @property
    def fail_ratio(self) -> float:
        return self.failed / self.calls if self.calls else 0.0


def _http_msg_cd(exc: requests.HTTPError) -> str:
    # KIS reports rate limiting as HTTP 500 with the code in the JSON body, and
    # _client.py raises for status before it inspects rt_cd.
    try:
        return str(exc.response.json().get("msg_cd", "")) if exc.response is not None else ""
    except (ValueError, AttributeError):
        return ""


SERVER_ERROR_MIN = 500


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, KISApiError):
        return exc.msg_cd in RETRYABLE_MSG_CODES
    if isinstance(exc, requests.HTTPError):
        msg_cd = _http_msg_cd(exc)
        if msg_cd:  # a KIS verdict in the body decides
            return msg_cd in RETRYABLE_MSG_CODES
        # No KIS body: a gateway/server hiccup (5xx) is transient, a 4xx is not.
        status = exc.response.status_code if exc.response is not None else 0
        return status >= SERVER_ERROR_MIN
    return isinstance(exc, requests.RequestException)


def call_with_retry(
    fn: Callable[[], dict[str, Any]], sleep: Callable[[float], None] = time.sleep
) -> dict[str, Any]:
    for attempt in range(MAX_RETRIES + 1):
        try:
            return fn()
        except (KISApiError, requests.RequestException) as exc:
            if attempt == MAX_RETRIES or not _is_retryable(exc):
                raise
            sleep(BACKOFF_BASE_SEC * (2**attempt))
    raise AssertionError("unreachable")  # loop always returns or raises


def _flush(buffer: list[Row], write: Callable[[list[Row]], int], summary: CollectSummary) -> None:
    """Write and clear the buffer; a DB failure loses only this chunk and is counted."""
    if not buffer:
        return
    try:
        summary.rows += write(list(buffer))
    except SQLAlchemyError as exc:
        summary.write_failures += 1
        summary.failed_rows += len(buffer)
        logger.error("[kis] write of %d rows failed: %s", len(buffer), str(exc)[:_LOG_CHARS])
    buffer.clear()


class _Breaker:
    """Trips on N consecutive failures or a high failure share in the recent window."""

    def __init__(self) -> None:
        self.consecutive = 0
        self.recent: deque[bool] = deque(maxlen=ROLLING_WINDOW)

    def record(self, ok: bool) -> bool:
        self.consecutive = 0 if ok else self.consecutive + 1
        self.recent.append(ok)
        window_full = len(self.recent) == ROLLING_WINDOW
        fail_share = self.recent.count(False) / len(self.recent)
        return self.consecutive >= MAX_CONSECUTIVE_FAILURES or (
            window_full and fail_share > ROLLING_MAX_FAIL_RATIO
        )


def _run_one(
    job: Job, fetch: Callable[[Job], list[Row]], buffer: list[Row], summary: CollectSummary
) -> bool:
    summary.calls += 1
    try:
        buffer.extend(fetch(job))
    except JOB_ERRORS as exc:
        summary.failed += 1
        summary.failed_by_api[job.api_key] += 1
        logger.warning("[kis] %s %s failed: %s", job.api_key, job.target, str(exc)[:_LOG_CHARS])
        return False
    summary.ok += 1
    return True


def run_jobs(
    jobs: Iterable[Job],
    fetch: Callable[[Job], list[Row]],
    write: Callable[[list[Row]], int],
    chunk_size: int = DB_CHUNK,
) -> CollectSummary:
    summary = CollectSummary()
    buffer: list[Row] = []
    breaker = _Breaker()
    try:
        for job in jobs:
            if breaker.record(_run_one(job, fetch, buffer, summary)):
                summary.aborted = True
                break
            if len(buffer) >= chunk_size:
                _flush(buffer, write, summary)
    finally:
        # Even when an unexpected bug propagates, keep the rows already paid for.
        _flush(buffer, write, summary)
    return summary


def to_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
