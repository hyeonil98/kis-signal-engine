"""Strict parsers for KIS Open API string fields.

KIS returns every value as a string. Blank or "-" means "no value"; anything else that
is not a number is an error — silently turning it into 0/None would hide field drift.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

_BLANK_VALUES = frozenset({"", "-"})
_KIS_DATE_FORMAT = "%Y%m%d"
_KIS_DATE_LEN = 8
_FLAGS = frozenset({"Y", "N"})


class ParseError(ValueError):
    """A KIS field could not be parsed into the expected type."""


def to_int(raw: str | None) -> int | None:
    if raw is None:
        return None
    text = raw.strip().replace(",", "")
    if text in _BLANK_VALUES:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise ParseError(f"not an integer: {raw!r}") from exc


def to_date(raw: str | None) -> date:
    if raw is None or len(raw) != _KIS_DATE_LEN or not raw.isdigit():
        raise ParseError(f"not a YYYYMMDD date: {raw!r}")
    try:
        return datetime.strptime(raw, _KIS_DATE_FORMAT).date()
    except ValueError as exc:
        raise ParseError(f"invalid date: {raw!r}") from exc


def to_decimal(raw: str | None) -> Decimal | None:
    if raw is None:
        return None
    text = raw.strip().replace(",", "")
    if text in _BLANK_VALUES:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ParseError(f"not a decimal: {raw!r}") from exc
    # Decimal accepts "NaN"/"Infinity"; no KIS numeric field legitimately sends them.
    if not value.is_finite():
        raise ParseError(f"not a finite decimal: {raw!r}")
    return value


def to_flag(raw: str | None) -> str | None:
    text = (raw or "").strip().upper()
    if not text:
        return None
    if text not in _FLAGS:
        raise ParseError(f"not a Y/N flag: {raw!r}")
    return text
