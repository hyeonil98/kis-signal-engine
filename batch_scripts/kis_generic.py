"""Generic collection of every probed KIS API into tb_kis_snapshot (one row per call).

Typed tables (kis_flow) stay for high-volume series we query by column; everything
else is kept whole as JSON so no field KIS returns is lost.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import date, datetime
from typing import Any

from batch_scripts.kis_collector import Job, call_with_retry
from batch_scripts.kis_params import build_request
from batch_scripts.kis_rows import body_snapshot_row
from batch_scripts.kis_targets import SCOPE_MARKET, SCOPE_US, ApiTarget
from kis_api._catalog import SPECS

US_EXCHANGES = ("NAS", "NYS", "AMS")
_OVERSEAS_PREFIX = "overseas_stock."
_EXCHANGE_PARAM = "excd"
_US_SEP = ":"

KeyCaller = Callable[[str, dict[str, Any]], dict[str, Any]]
Row = dict[str, Any]


def _is_overseas(key: str) -> bool:
    return key.startswith(_OVERSEAS_PREFIX)


def _takes_exchange(key: str) -> bool:
    return _is_overseas(key) and _EXCHANGE_PARAM in SPECS[key]["param_keys"]


def market_jobs(targets: Iterable[ApiTarget]) -> list[Job]:
    """Market-wide APIs: once, or once per US exchange for overseas rankings."""
    jobs: list[Job] = []
    for t in targets:
        if t.scope != SCOPE_MARKET:
            continue
        exchanges = US_EXCHANGES if _takes_exchange(t.key) else ("",)
        jobs.extend(Job(t.key, ex) for ex in exchanges)
    return jobs


def target_jobs(targets: Iterable[ApiTarget], scope: str, codes: Sequence[str]) -> list[Job]:
    """Per-instrument APIs of one scope, crossed with the instrument codes."""
    # Code-major order: a broken API fails once per code, interleaved with successes,
    # instead of failing 50 times in a row and tripping the run-wide breaker.
    scoped = [t for t in targets if t.scope == scope]
    return [Job(t.key, code) for code in codes for t in scoped]


def us_code(exchange: str, symbol: str) -> str:
    """US instruments need the exchange too; it travels inside Job.target / scope_code."""
    return f"{exchange}{_US_SEP}{symbol}"


# KIS product-type codes for US listings (search_info takes these instead of excd).
US_PRODUCT_TYPE = {"NAS": "512", "NYS": "513", "AMS": "529"}
_PRODUCT_TYPE_PARAM = "prdt_type_cd"


def parse_us_code(code: str) -> tuple[str, str]:
    """ "NAS:AAPL" -> ("NAS", "AAPL"); anything else is a caller error."""
    exchange, sep, symbol = code.partition(_US_SEP)
    if not sep or exchange not in US_EXCHANGES or not symbol:
        raise ValueError(f"US code must look like NAS:AAPL, got {code!r}")
    return exchange, symbol


def _overrides(target: ApiTarget, job: Job) -> dict[str, str]:
    if target.scope == SCOPE_US and target.target_param is not None:
        exchange, symbol = parse_us_code(job.target)
        return {
            _EXCHANGE_PARAM: exchange,
            _PRODUCT_TYPE_PARAM: US_PRODUCT_TYPE.get(exchange, ""),
            target.target_param: symbol,
        }
    if target.target_param is not None:
        return {target.target_param: job.target}
    if job.target and _is_overseas(target.key):
        return {_EXCHANGE_PARAM: job.target}
    return {}


def make_generic_fetch(
    call: KeyCaller,
    targets: Mapping[str, ApiTarget],
    base: date,
    now: Callable[[], datetime],
    fixed: Mapping[str, str] | None = None,
) -> Callable[[Job], list[Row]]:
    """`fixed` (e.g. the HTS user_id) is sent only to APIs that define that field."""
    always = dict(fixed or {})

    def fetch(job: Job) -> list[Row]:
        target = targets[job.api_key]
        wanted = SPECS[job.api_key]["param_keys"]
        overrides = {k: v for k, v in always.items() if k in wanted}
        overrides.update(_overrides(target, job))
        params = build_request(job.api_key, overrides, base)
        body = call_with_retry(lambda: call(job.api_key, params))
        row = body_snapshot_row(job.api_key, job.target, body, base, now())
        return [] if row is None else [row]

    return fetch


# List APIs whose first page is a truncated answer (verified by probing 2026-12-11).
PAGED_APIS = frozenset({"domestic_stock.lendable_by_company"})
MAX_PAGES = 50
_MORE_PAGES = ("F", "M")  # tr_cont values meaning "more data follows"
_NEXT_PAGE = "N"
_CTX_PREFIX = "ctx_area_"
PageRequest = Callable[[dict[str, Any], str], tuple[dict[str, Any], str]]


def _merge(body: dict[str, Any], page: dict[str, Any]) -> None:
    for key, value in page.items():
        if isinstance(value, list) and isinstance(body.get(key), list):
            body[key].extend(value)
        elif key not in body:
            body[key] = value


def fetch_all_pages(request: PageRequest, params: dict[str, Any], max_pages: int) -> dict[str, Any]:
    """Follow tr_cont, carrying every ctx_area_* cursor; list blocks are concatenated."""
    body: dict[str, Any] = {}
    sent, cont = dict(params), ""
    for _ in range(max_pages):
        page, more = request(sent, cont)
        _merge(body, page)
        if more not in _MORE_PAGES:
            break
        cont = _NEXT_PAGE
        sent.update(
            {k.upper(): str(v).strip() for k, v in page.items() if k.startswith(_CTX_PREFIX)}
        )
    return body
