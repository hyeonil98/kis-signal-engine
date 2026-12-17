"""데이터 신선도 점검 — 표가 조용히 멈추는 것을 **화면에서** 알아채기 위한 것.

2026-09-12 에 일봉이 5개월 반 동안 멈춰 있었던 걸 뒤늦게 발견했다. 그동안 배치는
매일 "daily OK" 를 남겼고(다중행 INSERT 가 깨져 한 행도 안 들어갔는데도), 화면에는
그걸 볼 곳이 아예 없었다. 아무도 모를 수밖에 없었다.

그래서 여기서는 **"배치가 성공했다"가 아니라 "데이터가 실제로 늘었다"** 를 본다.
  · 최신 거래일이 최근 영업일과 얼마나 벌어져 있나
  · 마지막 적재(created_at)가 언제였나 — upsert 는 created_at 을 안 건드릴 수 있어
    거래일과 **둘 다** 본다
  · 전체 상장 대비 몇 종목이나 담고 있나 (커버리지)

기준은 표마다 다르다. 분봉은 매일, 해외선물 마스터는 주간이라 같은 잣대를 대면
멀쩡한 표가 빨간불이 된다.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import text

from common_utils.log_config import set_logging
from db_utils.db_manager import engine

logger = set_logging(log_type="web_api", enable_console=False)


def _last_business_day(today: date | None = None) -> date:
    """가장 최근 영업일(주말만 제외 — 공휴일까지는 보지 않는다).

    공휴일을 빼지 않으므로 연휴 다음날엔 하루이틀 늦어 보일 수 있다.
    그래서 경고 임계값에 여유(warn_days)를 둔다.
    """
    d = today or date.today()
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


# (표, 라벨, 거래일 칼럼, 기대 주기 설명, 경고 임계일, 위험 임계일)
TABLES = [
    ("daily_stock_prices",      "일봉 가격",       "stck_bsop_date", "매 영업일", 2, 5),
    ("tb_technical_indicators", "기술적 지표",     "stck_bsop_date", "매 영업일", 2, 5),
    ("tb_candle_patterns",      "캔들 패턴",       "stck_bsop_date", "매 영업일", 2, 5),
    ("tb_minute_candles",       "분봉",           "stck_bsop_date", "매 영업일", 2, 5),
    ("daily_stock_indicator",   "종목 현재가 스냅", None,            "매 영업일", 2, 5),
    ("tb_futures_price",        "해외선물 시세",   None,            "매 영업일", 3, 7),
    ("tb_futures_info",         "해외선물 마스터", None,            "주 1회",   9, 21),
    # 미국주식. 임계값이 국내보다 느슨한 건 **거래일이 어긋나기 때문**이다.
    # 한국 월요일에 보면 미국 최신 장은 금요일이라 지연이 이미 3일이다
    # (한국 토요일 아침 배치가 미국 금요일 장을 담는다). 국내 기준 2일을 그대로
    # 쓰면 매주 월요일마다 멀쩡한 표가 '주의' 로 뜬다.
    ("us_daily_prices",         "미국 일봉",       "trade_date",    "미 영업일", 3, 6),
    ("tb_us_stock_info",        "미국 종목 마스터", None,            "주 1회",   9, 21),
]

# 일부러 수집을 멈춘 표.
#
# 안 적어 두면 **영구히 빨간불**이 된다. 늘 켜져 있는 경보는 아무도 안 본다 —
# 그러면 정작 일봉이 멈췄을 때도 못 알아챈다. 이 화면이 존재하는 이유가 그거였다.
# 여기 있는 표는 지연을 그대로 보여 주되 전체 상태(overall)를 끌어내리지 않는다.
#
# 되살리려면 이 줄을 지우고 크론의 해당 항목 주석을 벗긴다.
RETIRED_TABLES = {
    "tb_minute_candles": "2026-09-15 수집 중단 — 스윙 전용 전환",
}

# 커버리지를 볼 표 — 상장 종목 수 대비 몇 종목이나 담고 있나
COVERAGE_TABLES = {"daily_stock_prices", "tb_technical_indicators", "tb_minute_candles"}

# 적재 시각(created_at 등)까지는 보지 않을 표.
#
# 분봉은 1.41억 행인데 `created_at` 에는 인덱스가 없다. 거래일로 30일을 좁혀도
# 그 구간(약 3,600만 행)을 훑으며 MAX(created_at) 을 계산하느라 **28초**가 걸렸다.
# 거래일만 봐도 '멈췄는지' 는 알 수 있으므로 큰 표에서는 생략한다.
SKIP_TIMESTAMP = {"tb_minute_candles"}


def _listed_count(conn) -> int:
    return int(conn.execute(text(
        "SELECT (SELECT COUNT(*) FROM tb_kospi_stock_info) "
        "     + (SELECT COUNT(*) FROM tb_kosdaq_stock_info)"
    )).scalar() or 0)


# 적재 시각 칼럼 이름이 표마다 다르다 — created_at / calculated_at / detected_at /
# collected_at … 하나로 가정하면 멀쩡한 표가 '조회 실패' 로 뜬다(실제로 3개가 그랬다).
_TS_CANDIDATES = ("created_at", "updated_at", "calculated_at", "detected_at",
                  "collected_at", "reg_date")


# 탐지 결과 캐시. 런타임에 스키마가 바뀌지 않으므로 한 번만 보면 된다.
#
# ⚠ 캐시가 없으면 호출마다 표 7개에 `SHOW COLUMNS` 를 날린다. 그게 문제였다 —
# 일봉 배치가 도는 동안 `SHOW COLUMNS` 가 메타데이터 락 뒤에 줄을 서서
# 이 API 하나가 **110초** 걸렸다(호스트에서 같은 쿼리는 2초). 캐시로 없앤다.
_TS_COL_CACHE: dict[str, str | None] = {}


def _timestamp_col(conn, table: str) -> str | None:
    """이 표에서 '언제 적재됐는지' 를 담은 칼럼을 찾는다. 없으면 None."""
    if table in _TS_COL_CACHE:
        return _TS_COL_CACHE[table]
    try:
        cols = {r[0].lower() for r in conn.execute(text(f"SHOW COLUMNS FROM `{table}`")).fetchall()}
    except Exception:
        return None      # 실패는 캐시하지 않는다 (일시적일 수 있다)
    found = next((c for c in _TS_CANDIDATES if c in cols), None)
    _TS_COL_CACHE[table] = found
    return found


def _check_table(conn, table, label, date_col, cadence, warn_days, bad_days, listed):
    row = {"table": table, "label": label, "cadence": cadence}
    ts_col = _timestamp_col(conn, table)
    try:
        if table in SKIP_TIMESTAMP:
            ts_col = None
        sel = [f"MAX(`{date_col}`) AS d"] if date_col else []
        sel.append(f"MAX(`{ts_col}`) AS c" if ts_col else "NULL AS c")
        base = f"SELECT {', '.join(sel)} FROM `{table}`"

        # 먼저 **최근 30일로 범위를 좁혀** 본다.
        # 분봉은 1.41억 행이다. 평소엔 인덱스를 타서 MAX 가 5ms 지만, 배치가 도는 동안
        # 버퍼 풀이 밀리면 같은 쿼리가 **101초**까지 갔다(2026-09-12 실측).
        # 범위를 좁히면 그 상황에서도 0ms 다. 정상일 때는 여기서 값이 나온다.
        # 값이 안 나오면(=30일 넘게 정체) 그때만 전체를 훑는다 — 느려도 되는 경우다.
        cutoff_col = date_col or ts_col
        r = None
        if cutoff_col:
            # 날짜 기준은 앱(KST). DB 는 UTC 라 CURDATE() 와 9시간 어긋난다.
            r = conn.execute(text(
                f"{base} WHERE `{cutoff_col}` >= :cut"
            ), {"cut": date.today() - timedelta(days=30)}).mappings().fetchone()
            if (r["d"] if date_col else r["c"]) is None:
                r = None            # 최근 30일에 아무것도 없다 → 전체를 본다
        if r is None:
            r = conn.execute(text(base)).mappings().fetchone()

        if date_col:
            latest = r["d"]
        else:
            latest = r["c"].date() if r["c"] else None
        last_insert = r["c"]
    except Exception as e:
        logger.warning(f"[DataHealth] {table} 조회 실패: {e}")
        return {**row, "status": "unknown", "note": f"조회 실패: {type(e).__name__}"}

    if latest is None:
        return {**row, "status": "bad", "latest": None, "lag_days": None,
                "note": "데이터가 없습니다"}

    if isinstance(latest, datetime):
        latest = latest.date()
    lag = (_last_business_day() - latest).days
    if table in RETIRED_TABLES:
        # 멈춰 있는 게 정상이다. 지연 일수는 그대로 보여 준다 — 언제부터 멈췄는지가
        # 정보이기 때문이다. 다만 '이상' 으로는 치지 않는다.
        return {**row, "latest": latest.isoformat(), "lag_days": lag,
                "status": "retired", "note": RETIRED_TABLES[table]}
    status = "ok" if lag <= warn_days else ("warn" if lag <= bad_days else "bad")

    row.update({
        "latest": latest.isoformat(),
        "lag_days": lag,
        "last_insert": last_insert.isoformat(sep=" ", timespec="seconds") if last_insert else None,
        "status": status,
    })

    if table in COVERAGE_TABLES and listed:
        try:
            col = date_col or ts_col
            if not col:
                raise ValueError("기준 칼럼 없음")
            n = int(conn.execute(text(
                f"SELECT COUNT(DISTINCT short_code) FROM `{table}` WHERE `{col}` = :d"
            ), {"d": latest}).scalar() or 0)
            row["stocks"] = n
            row["coverage_pct"] = round(n / listed * 100, 1)
            # 데이터는 최신인데 **담긴 종목이 절반도 안 되면** 그것도 문제다.
            # 일봉이 딱 이 상태였다(최신일은 맞는데 900종목뿐).
            if row["coverage_pct"] < 50 and status == "ok":
                row["status"] = "warn"
                row["note"] = f"최신이지만 상장 대비 {row['coverage_pct']}% 만 담고 있습니다"
        except Exception as e:
            logger.warning(f"[DataHealth] {table} 커버리지 조회 실패: {e}")

    if "note" not in row:
        if status == "ok":
            row["note"] = "정상"
        else:
            row["note"] = f"최신 거래일이 {lag}일 뒤처져 있습니다 ({cadence} 기대)"
    return row


# 보고서 캐시. 하루 단위로 바뀌는 값이라 매 요청마다 다시 잴 이유가 없다.
# 배치가 도는 동안에는 같은 쿼리도 수십 배 느려지므로, 캐시가 있어야 화면이 안 멈춘다.
_CACHE: dict = {"at": None, "data": None}
_CACHE_TTL_SEC = 60


def get_report(fresh: bool = False) -> dict:
    """표별 신선도 보고서. 화면과 모니터링이 같이 쓴다.

    Args:
        fresh: True 면 캐시를 무시하고 다시 잰다.
    """
    if not fresh and _CACHE["data"] is not None:
        age = (datetime.now() - _CACHE["at"]).total_seconds()
        if age < _CACHE_TTL_SEC:
            return {**_CACHE["data"], "cached_sec": round(age)}
    return _build_report()


def _build_report() -> dict:
    with engine.connect() as conn:
        listed = _listed_count(conn)
        rows = [_check_table(conn, *t, listed) for t in TABLES]

    worst = "ok"
    for r in rows:
        if r["status"] == "retired":
            continue                      # 일부러 멈춘 표는 전체 상태에 넣지 않는다
        if r["status"] == "bad":
            worst = "bad"
            break
        if r["status"] in ("warn", "unknown") and worst == "ok":
            worst = "warn"

    report = {
        "checked_at":   datetime.now().isoformat(timespec="seconds"),
        "business_day": _last_business_day().isoformat(),
        "listed_count": listed,
        "overall":      worst,
        "tables":       rows,
        "cached_sec":   0,
    }
    _CACHE["at"] = datetime.now()
    _CACHE["data"] = report
    return report
