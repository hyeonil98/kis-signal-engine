"""Turn KIS response bodies into DB rows (pure functions, no I/O)."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from typing import Any

from batch_scripts.kis_registry import INVESTOR_COLUMNS
from common_utils.kis_parse import ParseError, to_date, to_int

_DATE_FIELD = "stck_bsop_date"
_INVESTOR_OUTPUT = "output2"


def dated_rows(
    items: list[dict[str, Any]], date_field: str = _DATE_FIELD
) -> list[tuple[date, dict[str, Any]]]:
    """(parsed date, row) pairs, newest first, skipping all-blank padding rows."""
    # KIS pads short histories (e.g. new listings) with all-blank rows; a row whose
    # date is present but malformed is still an error.
    real = [item for item in items if (item.get(date_field) or "").strip()]
    dated = [(to_date(item[date_field]), item) for item in real]
    return sorted(dated, key=lambda p: p[0], reverse=True)


def _recent_dated(
    items: list[dict[str, Any]], base: date, keep: int
) -> list[dict[str, Any]]:
    """Rows dated on/before `base`, newest first, at most `keep` of them."""
    eligible = [p for p in dated_rows(items) if p[0] <= base]
    return [dict(item, **{_DATE_FIELD: d}) for d, item in eligible[:keep]]


def investor_rows(
    short_code: str,
    body: dict[str, Any],
    base: date,
    fetched_at: datetime,
    trailing_days: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in _recent_dated(body.get(_INVESTOR_OUTPUT) or [], base, trailing_days):
        missing = [c for c in INVESTOR_COLUMNS if c not in item]
        if missing:
            raise ParseError(f"{short_code}: missing fields {missing[:3]}")
        row: dict[str, Any] = {c: to_int(item[c]) for c in INVESTOR_COLUMNS}
        row.update(
            short_code=short_code, trade_date=item[_DATE_FIELD], fetched_at=fetched_at
        )
        rows.append(row)
    return rows


def payload_hash(payload: dict[str, Any]) -> bytes:
    # Canonical JSON so key order never causes a spurious "changed" write.
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha1(canonical.encode("utf-8")).digest()


def snapshot_rows(
    api_key: str,
    variant: str,
    body: dict[str, Any],
    base: date,
    fetched_at: datetime,
    trailing_days: int,
    output_key: str = "output",
    scope_code: str = "",
) -> list[dict[str, Any]]:
    raw = body.get(output_key) or []
    items = raw if isinstance(raw, list) else [raw]
    rows: list[dict[str, Any]] = []
    for item in _recent_dated(items, base, trailing_days):
        payload = {k: v for k, v in item.items() if k != _DATE_FIELD}
        rows.append(
            {
                "api_key": api_key,
                "scope_code": scope_code,
                "base_date": item[_DATE_FIELD],
                "variant": variant,
                "payload": payload,
                "payload_hash": payload_hash(payload),
                "fetched_at": fetched_at,
            }
        )
    return rows


# Per-call status, not data; dropped so the hash moves only when content does.
_STATUS_FIELDS = frozenset({"rt_cd", "msg_cd", "msg1"})


def _has_content(value: Any) -> bool:
    """KIS answers unknown codes with rt_cd=0 and all-blank records; that is no data."""
    if isinstance(value, dict):
        return any(_has_content(v) for v in value.values())
    if isinstance(value, list):
        return any(_has_content(v) for v in value)
    return value not in ("", None)


def body_snapshot_row(
    api_key: str,
    scope_code: str,
    body: dict[str, Any],
    base: date,
    fetched_at: datetime,
) -> dict[str, Any] | None:
    """One row holding every data block (output*, outblock*...), for APIs without a typed table.

    Status fields (rt_cd/msg) are dropped so the hash changes only with content.
    Returns None for an empty answer so it never overwrites an earlier good one.
    """
    payload = {k: v for k, v in body.items() if k not in _STATUS_FIELDS}
    if not any(_has_content(v) for v in payload.values()):
        return None
    return {
        "api_key": api_key,
        "scope_code": scope_code,
        "base_date": base,
        "variant": "",
        "payload": json.dumps(payload, ensure_ascii=False, sort_keys=True),
        "payload_hash": payload_hash(payload),
        "fetched_at": fetched_at,
    }
