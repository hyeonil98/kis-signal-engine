"""Parsing of KIS string fields."""

from __future__ import annotations

from datetime import date

import pytest

from common_utils.kis_parse import ParseError, to_date, to_int


@pytest.mark.parametrize(
    "raw,expected",
    [("256881", 256881), ("-9376", -9376), ("1,234", 1234), (" 42 ", 42), ("0", 0)],
)
def test_to_int_parses_numbers(raw: str, expected: int) -> None:
    assert to_int(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "   ", "-"])
def test_to_int_blank_is_none(raw: str | None) -> None:
    assert to_int(raw) is None


@pytest.mark.parametrize("raw", ["N", "12.5", "abc"])
def test_to_int_rejects_non_integer(raw: str) -> None:
    with pytest.raises(ParseError):
        to_int(raw)


def test_to_date_parses_yyyymmdd() -> None:
    assert to_date("20261210") == date(2026, 12, 10)


@pytest.mark.parametrize("raw", ["", "2026-12-10", "20261340", None])
def test_to_date_rejects_invalid(raw: str | None) -> None:
    with pytest.raises(ParseError):
        to_date(raw)


# ── to_decimal / to_flag (feature tables) ────────────────────────────────────
from decimal import Decimal  # noqa: E402

from common_utils.kis_parse import to_decimal, to_flag  # noqa: E402


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("28.44", Decimal("28.44")),
        ("-1.5", Decimal("-1.5")),
        ("1,234.50", Decimal("1234.50")),
        ("+0.00", Decimal("0.00")),
        ("7", Decimal("7")),
    ],
)
def test_to_decimal_parses_signed_and_comma(raw: str, expected: Decimal) -> None:
    assert to_decimal(raw) == expected


@pytest.mark.parametrize("raw", [None, "", " ", "-"])
def test_to_decimal_blank_is_none(raw: str | None) -> None:
    assert to_decimal(raw) is None


@pytest.mark.parametrize("raw", ["abc", "1.2.3", "NaN", "inf"])
def test_to_decimal_garbage_raises(raw: str) -> None:
    with pytest.raises(ParseError):
        to_decimal(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Y", "Y"), ("N", "N"), (" y ", "Y"), ("", None), (None, None)],
)
def test_to_flag_accepts_y_n_blank(raw: str | None, expected: str | None) -> None:
    assert to_flag(raw) == expected


def test_to_flag_rejects_other_values() -> None:
    with pytest.raises(ParseError):
        to_flag("X")
