"""Typed feature rows from KIS per-stock responses (pure functions, no I/O).

Shared by the snapshot ETL (kis_feature_etl) and the history backfill
(kis_feature_backfill) so both write identical rows.

Point-in-time rules (when a row may be used by a decision):
  program trade  trade_date      final after that day's close (~18:00)
  short sale     trade_date      conservatively the next business day
  credit balance trade_date      queried by settle_date (T+2); use settle_date
  invest opinion opinion_date    conservatively the next session
  valuation      base_date       only snapshots taken after base_date's close and
                                 before the next session opens
Rows dated after the snapshot's base date (e.g. a partial next-day row from a morning
fetch) and same-day rows fetched before the close are dropped. Fields measured against
the price at fetch time (current price, opinion "disparity") are never stored.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from batch_scripts.kis_registry import INVESTOR_COLUMNS
from batch_scripts.kis_rows import dated_rows
from common_utils.kis_parse import ParseError, to_date, to_decimal, to_flag, to_int

Row = dict[str, Any]

CREDIT_KEY = "domestic_stock.daily_credit_balance"
SHORT_SALE_KEY = "domestic_stock.daily_short_sale"
PROGRAM_KEY = "domestic_stock.program_trade_by_stock_daily"
OPINION_KEY = "domestic_stock.invest_opinion"
PRICE_KEY = "domestic_stock.inquire_price"
INVESTOR_KEY = "domestic_stock.investor_trade_by_stock_daily"
# daily_loan_trans answers with the same market-wide aggregate for every stock code.
EXCLUDED_KEYS = ("domestic_stock.daily_loan_trans",)

# Daily values are final once investor/program tallies settle after the close.
DAILY_FINAL_TIME = time(18, 0)
SESSION_OPEN = time(8, 0)  # NXT pre-market opens 08:00
_SATURDAY = 5
_VOLUME = "acml_vol"
_BASE_DATE_FIELD = "stck_bsop_date"


@dataclass
class ParsedRows:
    rows: list[Row] = field(default_factory=list)
    skipped_future: int = 0
    skipped_placeholder: int = 0
    skipped_duplicate: int = 0


@dataclass(frozen=True)
class DailySpec:
    output_key: str
    date_field: str
    int_columns: tuple[str, ...]
    decimal_columns: tuple[str, ...] = ()
    store_volume: bool = True


_CREDIT_SPEC = DailySpec(
    output_key="output",
    date_field="deal_date",
    int_columns=tuple(
        f"whol_{kind}_{stat}"
        for kind in ("loan", "stln")
        for stat in (
            "new_stcn",
            "rdmp_stcn",
            "rmnd_stcn",
            "new_amt",
            "rdmp_amt",
            "rmnd_amt",
        )
    ),
    decimal_columns=(
        "whol_loan_rmnd_rate",
        "whol_loan_gvrt",
        "whol_stln_rmnd_rate",
        "whol_stln_gvrt",
    ),
    store_volume=False,
)
_SHORT_SALE_SPEC = DailySpec(
    output_key="output2",
    date_field=_BASE_DATE_FIELD,
    int_columns=("ssts_cntg_qty", "ssts_tr_pbmn", "avrg_prc"),
    decimal_columns=("ssts_vol_rlim", "ssts_tr_pbmn_rlim"),
)
_PROGRAM_SPEC = DailySpec(
    output_key="output",
    date_field=_BASE_DATE_FIELD,
    int_columns=tuple(
        f"whol_smtn_{c}"
        for c in (
            "seln_vol",
            "shnu_vol",
            "ntby_qty",
            "seln_tr_pbmn",
            "shnu_tr_pbmn",
            "ntby_tr_pbmn",
        )
    ),
)
# Amounts are in 백만원 (frgn_ntby_tr_pbmn 37,613 vs acml_tr_pbmn 1.13조 on 005930).
_INVESTOR_SPEC = DailySpec(
    output_key="output2",
    date_field=_BASE_DATE_FIELD,
    int_columns=INVESTOR_COLUMNS,
    store_volume=False,
)

OPINION_TEXT = (
    "mbcr_name",
    "invt_opnn",
    "invt_opnn_cls_code",
    "rgbf_invt_opnn",
    "rgbf_invt_opnn_cls_code",
)
OPINION_INT = ("hts_goal_prc", "stck_prdy_clpr")
VALUATION_DECIMAL = (
    "per",
    "pbr",
    "eps",
    "bps",
    "hts_frgn_ehrt",
    "vol_tnrt",
    "marg_rate",
)
VALUATION_INT = ("hts_avls", "lstn_stcn", "cpfn")
VALUATION_FLAGS = ("invt_caful_yn", "short_over_yn", "temp_stop_yn", "crdt_able_yn")
VALUATION_TEXT = ("iscd_stat_cls_code",)


def is_final(row_date: date, base: date, fetched_at: datetime) -> bool:
    if row_date > base:
        return False
    return not (row_date == fetched_at.date() and fetched_at.time() < DAILY_FINAL_TIME)


def _require(item: Row, columns: Iterable[str], code: str) -> None:
    missing = [c for c in columns if c not in item]
    if missing:
        raise ParseError(f"{code}: missing fields {missing[:3]}")


def is_placeholder(item: Row, spec: DailySpec) -> bool:
    """All values and the day's volume blank/zero: a halted or not-yet-traded day."""
    values = [
        to_decimal(item.get(c)) for c in (*spec.int_columns, *spec.decimal_columns)
    ]
    return not any(values) and not to_int(item.get(_VOLUME))


def _typed_daily(spec: DailySpec, item: Row) -> Row:
    row: Row = {c: to_int(item[c]) for c in spec.int_columns}
    row.update({c: to_decimal(item[c]) for c in spec.decimal_columns})
    if spec.store_volume:
        row[_VOLUME] = to_int(item[_VOLUME])
    return row


def daily_rows(
    spec: DailySpec, code: str, body: Row, base: date, fetched_at: datetime
) -> ParsedRows:
    out = ParsedRows()
    required = (*spec.int_columns, *spec.decimal_columns, _VOLUME)
    for row_date, item in dated_rows(body.get(spec.output_key) or [], spec.date_field):
        if not is_final(row_date, base, fetched_at):
            out.skipped_future += 1
            continue
        _require(item, required, code)
        if is_placeholder(item, spec):
            out.skipped_placeholder += 1
            continue
        row = _typed_daily(spec, item)
        row.update(short_code=code, trade_date=row_date, fetched_at=fetched_at)
        out.rows.append(row)
    return out


def credit_rows(code: str, body: Row, base: date, fetched_at: datetime) -> ParsedRows:
    parsed = daily_rows(_CREDIT_SPEC, code, body, base, fetched_at)
    settle = {
        to_date(i["deal_date"]): i.get("stlm_date")
        for i in body.get("output") or []
        if i.get("deal_date")
    }
    for row in parsed.rows:
        row["settle_date"] = to_date(settle[row["trade_date"]])
    return parsed


def short_sale_rows(
    code: str, body: Row, base: date, fetched_at: datetime
) -> ParsedRows:
    return daily_rows(_SHORT_SALE_SPEC, code, body, base, fetched_at)


def program_rows(code: str, body: Row, base: date, fetched_at: datetime) -> ParsedRows:
    return daily_rows(_PROGRAM_SPEC, code, body, base, fetched_at)


def investor_rows(code: str, body: Row, base: date, fetched_at: datetime) -> ParsedRows:
    return daily_rows(_INVESTOR_SPEC, code, body, base, fetched_at)


def _typed_opinion(code: str, row_date: date, item: Row, fetched_at: datetime) -> Row:
    row: Row = {c: (item[c] or "").strip() or None for c in OPINION_TEXT}
    row.update({c: to_int(item[c]) for c in OPINION_INT})
    row.update(short_code=code, opinion_date=row_date, fetched_at=fetched_at)
    return row


def opinion_rows(code: str, body: Row, base: date, fetched_at: datetime) -> ParsedRows:
    """Analyst opinion events; the first of a (date, broker) collision (newest) wins."""
    out = ParsedRows()
    seen: set[tuple[date, str]] = set()
    for row_date, item in dated_rows(body.get("output") or [], _BASE_DATE_FIELD):
        if row_date > base:
            out.skipped_future += 1
            continue
        _require(item, (*OPINION_TEXT, *OPINION_INT), code)
        broker = (item["mbcr_name"] or "").strip()
        if not broker:
            # Broker is part of the key (NOT NULL); an anonymous event cannot be stored.
            out.skipped_placeholder += 1
            continue
        key = (row_date, broker)
        if key in seen:
            out.skipped_duplicate += 1
            continue
        seen.add(key)
        out.rows.append(_typed_opinion(code, row_date, item, fetched_at))
    return out


def _sessions_between(base: date, fetched_at: datetime) -> bool:
    """True if a trading session (weekday, holidays ignored) ran after base's close."""
    day = base + timedelta(days=1)
    while day < fetched_at.date():
        if day.weekday() < _SATURDAY:
            return True
        day += timedelta(days=1)
    later_day = fetched_at.date() > base
    return (
        later_day
        and fetched_at.weekday() < _SATURDAY
        and fetched_at.time() >= SESSION_OPEN
    )


def _valuation_knowable(base: date, fetched_at: datetime) -> bool:
    if fetched_at.date() < base:
        return False
    if fetched_at.date() == base:
        return fetched_at.time() >= DAILY_FINAL_TIME
    return not _sessions_between(base, fetched_at)


def valuation_row(code: str, body: Row, base: date, fetched_at: datetime) -> ParsedRows:
    out = ParsedRows()
    item = body.get("output") or {}
    if not item:
        return out
    if not _valuation_knowable(base, fetched_at):
        out.skipped_future = 1
        return out
    _require(
        item,
        (*VALUATION_DECIMAL, *VALUATION_INT, *VALUATION_FLAGS, *VALUATION_TEXT),
        code,
    )
    row: Row = {c: to_decimal(item[c]) for c in VALUATION_DECIMAL}
    row.update({c: to_int(item[c]) for c in VALUATION_INT})
    row.update({c: to_flag(item[c]) for c in VALUATION_FLAGS})
    row.update({c: (item[c] or "").strip() or None for c in VALUATION_TEXT})
    row.update(short_code=code, base_date=base, fetched_at=fetched_at)
    out.rows.append(row)
    return out


Parser = Callable[[str, Row, date, datetime], ParsedRows]
# Shape drift (a list turned dict, a non-string value) surfaces as these; report it as a
# parse failure of that one response instead of crashing the whole step.
_SHAPE_ERRORS = (TypeError, AttributeError, KeyError, ValueError)
PARSERS: dict[str, Parser] = {
    CREDIT_KEY: credit_rows,
    SHORT_SALE_KEY: short_sale_rows,
    PROGRAM_KEY: program_rows,
    OPINION_KEY: opinion_rows,
    PRICE_KEY: valuation_row,
    INVESTOR_KEY: investor_rows,
}
# Natural key of each target table (matches the PRIMARY KEY in db_info).
KEY_COLUMNS: dict[str, tuple[str, ...]] = {
    CREDIT_KEY: ("short_code", "trade_date"),
    SHORT_SALE_KEY: ("short_code", "trade_date"),
    PROGRAM_KEY: ("short_code", "trade_date"),
    OPINION_KEY: ("short_code", "opinion_date", "mbcr_name"),
    PRICE_KEY: ("short_code", "base_date"),
    INVESTOR_KEY: ("short_code", "trade_date"),
}


def latest_wins(rows: Iterable[Row], key_columns: tuple[str, ...]) -> list[Row]:
    """One row per key, the newest fetch; duplicate keys make executemany unordered."""
    best: dict[tuple[Any, ...], Row] = {}
    for row in rows:
        key = tuple(row[c] for c in key_columns)
        if key not in best or row["fetched_at"] > best[key]["fetched_at"]:
            best[key] = row
    return list(best.values())


def parse(
    api_key: str, code: str, body: Row, base: date, fetched_at: datetime
) -> ParsedRows:
    """PARSERS[api_key] with any shape error normalised to ParseError."""
    try:
        return PARSERS[api_key](code, body, base, fetched_at)
    except ParseError:
        raise
    except _SHAPE_ERRORS as exc:
        raise ParseError(
            f"{api_key} {code}: unexpected response shape ({exc!r})"
        ) from exc
