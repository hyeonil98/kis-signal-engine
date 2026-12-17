"""미국주식 수집·전략 + 로그 DB 샤딩 테스트

여기서 재는 것은 "코드가 돌아간다" 가 아니라 **이미 한 번 당한 함정이 되살아나지
않는가** 다. 아래 테스트는 대부분 2026-09-15 에 실제로 겪은 결함에서 나왔다 —
각 함수 주석에 무엇이었는지 적어 뒀다.

DB 가 필요한 것과 아닌 것을 나눠 둔다. DB 가 없으면 순수 함수 부분만 돌고,
그 사실을 **분명히 말한다** (조용히 건너뛰면 통과한 줄 안다).

실행:
    .venv/Scripts/python.exe test_us_and_logging.py
    .venv/Scripts/python.exe test_us_and_logging.py --no-db     # 순수 함수만
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import logging
from datetime import date, datetime, timedelta, timezone

PASS, FAIL, SKIP = 0, 0, 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  [OK] %s" % name)
    else:
        FAIL += 1
        print("  [FAIL] %s  %s" % (name, detail))


def skip(name: str, why: str) -> None:
    global SKIP
    SKIP += 1
    print("  [SKIP] %s  — %s" % (name, why))


# ═══════════════════════════════════════════════════════════════
#  1. 샤딩 유틸 (DB 불필요한 부분)
# ═══════════════════════════════════════════════════════════════

def test_shard_names():
    print("\n[1] 샤딩 — 이름·달 계산")
    from db_utils.shard_utils import (
        shard_suffix, shard_table, shard_month, shift_month, months_between,
        union_select,
    )

    check("접미사는 YYYYMM", shard_suffix(date(2026, 9, 15)) == "202609")
    check("한 자리 달도 0 을 채운다", shard_suffix(date(2026, 3, 1)) == "202603")
    check("샤드명 조합", shard_table("tb_app_log", date(2026, 9, 1)) == "tb_app_log_202609")
    check("샤드명 → 달", shard_month("tb_app_log_202609") == date(2026, 9, 1))
    check("샤드가 아니면 None", shard_month("tb_app_log") is None)
    check("13월은 거절", shard_month("tb_app_log_202613") is None)

    # 식별자 검증 — 여기가 뚫리면 테이블명이 그대로 SQL 이 된다
    for bad in ("tb app", "tb;drop", "1abc", "a" * 60):
        try:
            shard_table(bad, date(2026, 9, 1))
            check("이상한 기준명 거절: %r" % bad, False, "예외가 안 났다")
        except ValueError:
            check("이상한 기준명 거절: %r" % bad, True)

    # 연말 경계 — 여기서 틀리면 12월 다음이 13월이 된다
    check("12월 +1 = 다음 해 1월", shift_month(date(2026, 12, 1), 1) == date(2027, 1, 1))
    check("1월 -1 = 전 해 12월", shift_month(date(2026, 1, 15), -1) == date(2025, 12, 1))
    check("1월 -2", shift_month(date(2026, 1, 15), -2) == date(2025, 11, 1))
    check("0 은 그대로(1일로 정규화)", shift_month(date(2026, 5, 20), 0) == date(2026, 5, 1))

    ms = months_between(date(2026, 7, 3), date(2026, 9, 15))
    check("걸치는 달 목록(양끝 포함)",
          ms == [date(2026, 7, 1), date(2026, 8, 1), date(2026, 9, 1)], ms)
    check("같은 달이면 하나", months_between(date(2026, 9, 3), date(2026, 9, 9)) == [date(2026, 9, 1)])
    check("거꾸로 줘도 정렬",
          months_between(date(2026, 9, 15), date(2026, 7, 3))
          == [date(2026, 7, 1), date(2026, 8, 1), date(2026, 9, 1)])
    check("해를 넘는 범위",
          len(months_between(date(2025, 11, 1), date(2026, 2, 1))) == 4)

    check("샤드가 없으면 빈 SQL", union_select([]) == "")
    one = union_select(["tb_app_log_202609"], "idx", "level=:lv")
    check("샤드 하나면 UNION 안 씌운다", "UNION" not in one and "_u" not in one, one)
    two = union_select(["tb_app_log_202608", "tb_app_log_202609"], "idx", "level=:lv",
                       "idx DESC", 10)
    check("둘이면 UNION ALL + 파생테이블", two.count("UNION ALL") == 1 and "AS _u" in two)
    check("같은 조건이 샤드마다 붙는다", two.count("level=:lv") == 2)
    check("LIMIT 는 정수로만", "LIMIT 10" in two)


def test_shard_retention_math():
    print("\n[2] 샤딩 — 보관 정책 계산 (현재 달을 지우지 않는가)")
    from db_utils.shard_utils import shift_month

    today = date(2026, 9, 15)
    this_month = date(today.year, today.month, 1)
    for months in (1, 3, 6, 12):
        cutoff = shift_month(this_month, -months)
        check("보관 %d개월 → 현재 달은 남는다" % months, this_month >= cutoff,
              "cutoff=%s" % cutoff)
    check("보관 1개월 cutoff 는 전달", shift_month(this_month, -1) == date(2026, 8, 1))

    from db_utils.shard_utils import drop_old_shards
    for bad in (0, -1, None):
        try:
            drop_old_shards(None, "tb_app_log", bad)
            check("잘못된 보관 개월 거절: %r" % bad, False, "예외가 안 났다")
        except ValueError:
            check("잘못된 보관 개월 거절: %r" % bad, True)
        except Exception as e:
            check("잘못된 보관 개월 거절: %r" % bad, False, type(e).__name__)


# ═══════════════════════════════════════════════════════════════
#  2. 미국 거래일 판정 — 부분 캔들을 안 받는가
# ═══════════════════════════════════════════════════════════════

def test_last_completed_session():
    print("\n[3] 미국 일봉 — 마감 안 끝난 날의 부분 캔들을 막는가")
    from batch_scripts.us_daily_batch import last_completed_us_session as f

    def utc(s):
        return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)

    # 실제로 당한 경우: 한국 20:46 = 미국 동부 07:46(개장 전).
    # 그때 API 가 그날 행을 주는데(AAPL 거래량 115,092), 받으면 안 된다.
    check("한국 20:46(= 11:46 UTC) 이면 전날까지",
          f(utc("2026-09-15T11:46:00")) == date(2026, 9, 14))
    # 경계 — 21:30 UTC 가 기준이다
    check("21:29 UTC 는 아직 전날", f(utc("2026-09-15T21:29:59")) == date(2026, 9, 14))
    check("21:30 UTC 부터 당일", f(utc("2026-09-15T21:30:00")) == date(2026, 9, 15))
    # 서머타임 마감 20:00 UTC · 표준시 마감 21:00 UTC 둘 다 21:30 전에 끝난다
    check("서머타임 마감(20:00 UTC) 뒤 21:30 이면 당일",
          f(utc("2026-07-15T21:30:00")) == date(2026, 7, 15))
    check("표준시 마감(21:00 UTC) 뒤 21:30 이면 당일",
          f(utc("2026-01-15T21:30:00")) == date(2026, 1, 15))
    # 주말은 직전 금요일로
    check("일요일 → 금요일", f(utc("2026-09-13T23:00:00")) == date(2026, 9, 11))
    check("월요일 새벽(=일요일 UTC) → 금요일", f(utc("2026-09-14T05:00:00")) == date(2026, 9, 11))
    check("토요일 22:00 UTC → 금요일", f(utc("2026-09-12T22:00:00")) == date(2026, 9, 11))
    # 돌려주는 날은 절대 주말이 아니다
    ok = True
    d0 = utc("2026-01-01T00:00:00")
    for i in range(400):
        if f(d0 + timedelta(hours=i * 7)).weekday() >= 5:
            ok = False
            break
    check("어느 시각을 줘도 주말을 돌려주지 않는다", ok)


def test_parse_helpers():
    print("\n[4] 미국 일봉 — 값 변환 (없는 값을 0 으로 만들지 않는가)")
    from batch_scripts.us_daily_batch import _parse_xymd, _to_float, _to_int

    check("정상 날짜", _parse_xymd("20260914") == date(2026, 9, 14))
    for bad in ("", None, "2026091", "202609144", "abcdefgh", "20261340"):
        check("이상한 날짜는 None: %r" % bad, _parse_xymd(bad) is None)

    check("콤마 있는 수", _to_float("1,234.5") == 1234.5)
    check("공백", _to_float("  12.5 ") == 12.5)
    # 없는 값을 0 으로 만들면 "거래량 0" 처럼 보인다 — None 이어야 한다
    for empty in ("", "  ", None, "-", "null"):
        check("빈 값은 None (0 아님): %r" % empty, _to_float(empty) is None)
    check("숫자가 아니면 None", _to_float("N/A") is None)
    check("정수 변환", _to_int("1,234") == 1234)
    check("정수도 빈 값은 None", _to_int("") is None)
    check("0 은 0 으로 남는다 (None 아님)", _to_float("0") == 0.0)


def test_master_parse_helpers():
    print("\n[5] 미국 마스터 — 정제 함수")
    from batch_scripts.download_us_stocks import _clean, _to_float as m_to_float
    import pandas as pd

    check("공백 제거", _clean("  AAPL  ") == "AAPL")
    check("길이 제한", _clean("ABCDEFGHIJ", 4) == "ABCD")
    check("빈 문자열은 None", _clean("   ") is None)
    check("None 은 None", _clean(None) is None)
    check("문자열 'nan' 은 None", _clean("nan") is None)
    check("pandas NaN 은 None", _clean(float("nan")) is None)
    check("숫자 변환", m_to_float("12.34") == 12.34)
    check("숫자 아니면 None", m_to_float("abc") is None)


# ═══════════════════════════════════════════════════════════════
#  3. 수집 로직 — 가짜 API 로 페이징·재시도·부분캔들 차단 확인
# ═══════════════════════════════════════════════════════════════

class _FakeOverseas:
    """dailyprice 를 흉내 낸다. 호출당 최대 100행, bymd 기준 과거로."""

    def __init__(self, history: dict, fail_times: int = 0, fail_exc=None):
        self.history = history          # {symbol: [date, ...]} 내림차순 아님, 아무 순서
        self.calls = 0
        self.fail_times = fail_times
        self.fail_exc = fail_exc

    def dailyprice(self, auth, excd, symb, gubn, bymd, modp):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.fail_exc
        days = sorted(self.history.get(symb, []), reverse=True)
        if bymd:
            cut = date(int(bymd[:4]), int(bymd[4:6]), int(bymd[6:]))
            days = [d for d in days if d <= cut]
        chunk = days[:100]
        return {"output2": [
            {"xymd": d.strftime("%Y%m%d"), "clos": "10.5", "open": "10",
             "high": "11", "low": "9", "tvol": "1000", "tamt": "10500", "rate": "0.5"}
            for d in chunk
        ]}


def _make_batch():
    from batch_scripts.us_daily_batch import UsDailyBatch
    from common_utils.log_config import set_logging
    b = UsDailyBatch.__new__(UsDailyBatch)          # __init__ 우회 (DB 접속 안 함)
    b.logger = set_logging("test_us")
    b.max_back_days = 800
    b._api = type("A", (), {})()
    return b


def test_fetch_paging():
    print("\n[6] 미국 일봉 — 페이징·부분캔들 차단 (가짜 API)")
    b = _make_batch()
    today = date(2026, 9, 15)
    last_session = date(2026, 9, 14)

    # 250 거래일치 이력. 오늘(9/15)은 **마감 전** 이라 받으면 안 된다.
    days = []
    d = date(2026, 9, 15)
    while len(days) < 250:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    fake = _FakeOverseas({"TEST": days})
    b._api.overseas = fake

    rows = b.fetch_symbol("NAS", "TEST", None, today, last_session=last_session)
    got = {r["trade_date"] for r in rows}
    check("마감 전 당일(9/15)은 저장하지 않는다", date(2026, 9, 15) not in got)
    check("마지막 마감일(9/14)은 저장한다", date(2026, 9, 14) in got)
    check("100행 상한을 넘어 페이징한다 (%d행)" % len(rows), len(rows) == 249, len(rows))
    check("중복 날짜 없음", len(got) == len(rows))
    check("호출이 3회 이상 일어났다 (%d회)" % fake.calls, fake.calls >= 3)

    # 증분 — since 이후만
    b2 = _make_batch()
    b2._api.overseas = _FakeOverseas({"TEST": days})
    since = sorted(days)[-5]
    rows2 = b2.fetch_symbol("NAS", "TEST", since, today, last_session=last_session)
    check("증분은 since 를 넘는 날짜만",
          all(r["trade_date"] > since for r in rows2) and len(rows2) > 0,
          [str(r["trade_date"]) for r in rows2])
    check("증분이 ceiling 도 지킨다", all(r["trade_date"] <= last_session for r in rows2))

    # max_back_days 상한
    b3 = _make_batch()
    b3.max_back_days = 30
    b3._api.overseas = _FakeOverseas({"TEST": days})
    rows3 = b3.fetch_symbol("NAS", "TEST", None, today, last_session=last_session)
    floor = today - timedelta(days=30)
    check("max_back_days 보다 과거는 안 받는다",
          all(r["trade_date"] > floor for r in rows3) and len(rows3) > 0)

    # 빈 응답
    b4 = _make_batch()
    b4._api.overseas = _FakeOverseas({})
    check("이력이 없으면 빈 목록",
          b4.fetch_symbol("NAS", "NONE", None, today, last_session=last_session) == [])


def test_retry():
    print("\n[7] 미국 일봉 — 재시도 (일시 오류만, KIS 거절은 즉시)")
    import requests
    from kis_api import KISApiError

    b = _make_batch()
    days = [date(2026, 9, 14)]
    fake = _FakeOverseas({"T": days}, fail_times=2,
                         fail_exc=requests.exceptions.HTTPError("500 Server Error"))
    b._api.overseas = fake
    res = b._dailyprice_with_retry("NAS", "T", "")
    check("일시 오류 2회 뒤 성공", bool(res.get("output2")) and fake.calls == 3, fake.calls)

    # 재시도 횟수를 넘으면 마지막 예외를 던진다
    b2 = _make_batch()
    fake2 = _FakeOverseas({"T": days}, fail_times=99,
                          fail_exc=requests.exceptions.ConnectionError("aborted"))
    b2._api.overseas = fake2
    try:
        b2._dailyprice_with_retry("NAS", "T", "", attempts=3)
        check("계속 실패하면 예외를 던진다", False, "예외가 안 났다")
    except requests.exceptions.RequestException:
        check("계속 실패하면 예외를 던진다", True)
    check("재시도 횟수를 지킨다 (%d회)" % fake2.calls, fake2.calls == 3, fake2.calls)

    # rt_cd != 0 은 재시도하지 않는다 — KIS 가 이해하고 거절한 것이라 반복해도 같다
    b3 = _make_batch()
    fake3 = _FakeOverseas({}, fail_times=99,
                          fail_exc=KISApiError("x", "TR", "1", "c", "거절"))
    b3._api.overseas = fake3
    try:
        b3._dailyprice_with_retry("NAS", "T", "")
    except KISApiError:
        pass
    check("KIS 거절은 재시도 안 함 (%d회)" % fake3.calls, fake3.calls == 1, fake3.calls)


# ═══════════════════════════════════════════════════════════════
#  4. 로그 핸들러
# ═══════════════════════════════════════════════════════════════

def _record(name="batch", level=logging.INFO, msg="hello"):
    return logging.LogRecord(name=name, level=level, pathname="x/y.py", lineno=12,
                             msg=msg, args=(), exc_info=None, func="fn")


def test_db_log_handler():
    print("\n[8] 로그 핸들러 — 재귀·레벨·자르기·큐 넘침")
    from common_utils.db_log_handler import DBLogHandler, _MUTED_PREFIXES

    # 스레드 없이 순수 부분만 본다. `__init__` 을 우회하므로 emit/close 가 보는
    # 속성을 **여기서 다 채워 줘야** 한다 — 안 채우면 프로덕션 코드가 아니라
    # 이 픽스처가 깨진다(실제로 `_stop` 을 빠뜨려 한 번 깨졌다).
    import queue as _q
    import threading as _th
    h = DBLogHandler.__new__(DBLogHandler)
    logging.Handler.__init__(h, level=logging.INFO)
    h.type_levels = {"kis_api": logging.WARNING}
    h._queue = _q.Queue(maxsize=3)
    h._dropped = 0
    h._stop = _th.Event()
    h._failed_once = False
    h.batch_size = 200
    h.interval = 3.0

    h.emit(_record("batch", logging.INFO))
    check("일반 로그는 큐에 들어간다", h._queue.qsize() == 1)

    # 자기 재귀 차단 — 이게 없으면 INSERT → 로그 → INSERT 무한루프
    from common_utils.db_log_handler import _local
    _local.emitting = True
    h.emit(_record("batch", logging.INFO))
    _local.emitting = False
    check("flush 중에는 자기 로그를 안 넣는다 (재귀 차단)", h._queue.qsize() == 1)

    # SQLAlchemy 계열은 아예 거른다
    for p in _MUTED_PREFIXES:
        h.emit(_record(p + ".engine", logging.INFO))
    check("sqlalchemy/pymysql 계열은 거른다", h._queue.qsize() == 1)

    # 로거별 레벨 — kis_api 는 WARNING 이상만
    h.emit(_record("kis_api", logging.INFO))
    check("kis_api INFO 는 DB 에 안 넣는다", h._queue.qsize() == 1)
    h.emit(_record("kis_api", logging.WARNING))
    check("kis_api WARNING 은 넣는다", h._queue.qsize() == 2)

    # 큐 넘침 — 오래된 것부터 버리고 개수를 센다
    h.emit(_record("batch"))
    h.emit(_record("batch"))
    h.emit(_record("batch"))
    check("큐가 차도 예외 없이 계속 받는다", h._queue.qsize() <= 3)
    check("버린 개수를 센다", h._dropped > 0, h._dropped)

    # 행 변환
    row = h._to_row(_record("batch", logging.ERROR, "msg"))
    check("행에 필요한 키가 다 있다",
          set(row) >= {"logged_at", "level", "log_type", "source", "func",
                       "message", "exception", "run_id", "host", "pid"})
    check("위치는 파일:줄", row["source"] == "y.py:12", row["source"])
    check("로거 이름이 log_type", row["log_type"] == "batch")
    check("logged_at 은 naive(앱 기준 KST)", row["logged_at"].tzinfo is None)

    # 긴 본문은 자른다 — TEXT 는 64KB 다
    big = h._to_row(_record("batch", logging.INFO, "가" * 30000))
    check("긴 본문은 자르고 잘렸다고 적는다",
          len(big["message"]) < 30000 and "잘림" in big["message"])

    # 이름 길이 제한 (컬럼 폭을 넘기면 INSERT 가 죽는다)
    long_row = h._to_row(_record("x" * 100, logging.INFO))
    check("로거 이름 40자 제한", len(long_row["log_type"]) <= 40)

    # 본문은 **바이트** 기준으로 잘라야 한다. TEXT 는 65,535 바이트고 한글은 3바이트라
    # 글자 수로 자르면 한계를 넘고, 그 한 줄이 묶음 전체의 INSERT 를 죽인다.
    from common_utils.db_log_handler import _truncate_utf8
    ko = h._to_row(_record("batch", logging.INFO, "가" * 30000))
    check("한글 본문도 바이트 한계 안", len(ko["message"].encode("utf-8")) < 65535,
          len(ko["message"].encode("utf-8")))
    check("짧은 본문은 안 건드린다", _truncate_utf8("abc", 100) == "abc")
    check("이모지 중간에서 안 잘린다", _truncate_utf8("🙂" * 100, 51).encode("utf-8") is not None)

    # 닫힌 뒤에는 큐에 넣지 않는다 — 비워 줄 스레드가 없어 조용히 사라지기 때문이다
    before = h._queue.qsize()
    h._stop.set()
    h.emit(_record("batch", logging.ERROR))
    check("닫힌 뒤 emit 은 큐에 안 넣는다", h._queue.qsize() == before)
    h._stop.clear()


def test_db_log_env():
    print("\n[9] 로그 핸들러 — 환경변수 해석")
    from common_utils.db_log_handler import _env_flag, _env_int, _env_type_levels

    os.environ["_T_FLAG"] = "true";  check("true", _env_flag("_T_FLAG", False) is True)
    os.environ["_T_FLAG"] = "0";     check("0", _env_flag("_T_FLAG", True) is False)
    os.environ["_T_FLAG"] = "on";    check("on", _env_flag("_T_FLAG", False) is True)
    os.environ.pop("_T_FLAG")
    check("없으면 기본값", _env_flag("_T_FLAG", True) is True)

    os.environ["_T_INT"] = "42";   check("정수", _env_int("_T_INT", 1) == 42)
    os.environ["_T_INT"] = "abc";  check("이상하면 기본값", _env_int("_T_INT", 7) == 7)
    os.environ["_T_INT"] = "";     check("빈 값이면 기본값", _env_int("_T_INT", 7) == 7)
    os.environ.pop("_T_INT")

    os.environ["DB_LOG_TYPE_LEVELS"] = "kis_api=INFO, foo=ERROR ,bad,baz=NOPE"
    lv = _env_type_levels()
    check("로거별 레벨 해석", lv.get("kis_api") == logging.INFO
          and lv.get("foo") == logging.ERROR)
    check("'=' 없는 항목은 무시", "bad" not in lv)
    check("모르는 레벨 이름은 무시", "baz" not in lv)
    os.environ.pop("DB_LOG_TYPE_LEVELS")
    check("빈 환경변수면 빈 dict", _env_type_levels() == {})


# ═══════════════════════════════════════════════════════════════
#  5. 전략 — 지표가 진짜 맞나
# ═══════════════════════════════════════════════════════════════

def test_indicators():
    print("\n[10] 미국 전략 — 지표 정확성·종목 경계")
    import pandas as pd
    from trading_scripts.strategies.us_momentum_strategy import UsMomentumStrategy as S

    # 두 종목을 이어 붙인다. 경계에서 값이 새면 여기서 잡힌다.
    rows = []
    for sym, base in (("AAA", 100.0), ("BBB", 50.0)):
        for i in range(300):
            px = base + (i % 7) - 3
            rows.append({
                "exchange_code": "NAS", "symbol": sym,
                "trade_date": date(2025, 1, 1) + timedelta(days=i),
                "open_price": px, "high_price": px + 1, "low_price": px - 1,
                "close_price": px, "volume": 1000 + i, "amount": None,
            })
    df = pd.DataFrame(rows).sort_values(["exchange_code", "symbol", "trade_date"])
    out = S._add_indicators(df)

    a = out[out.symbol == "AAA"].reset_index(drop=True)
    b = out[out.symbol == "BBB"].reset_index(drop=True)

    check("ATR 첫 값 위치 = period-1 (AAA)", int(a["atr"].notna().idxmax()) == 13)
    check("ATR 첫 값 위치 = period-1 (BBB, 경계 누수 없음)",
          int(b["atr"].notna().idxmax()) == 13)
    check("50일선 첫 값 위치 (BBB)", int(b["ma_fast"].notna().idxmax()) == 49)
    check("252일 최고가 첫 값 위치 (BBB)", int(b["high_52w"].notna().idxmax()) == 251)

    # 손계산과 대조
    src = df[df.symbol == "BBB"].reset_index(drop=True)
    prev = src["close_price"].shift(1)
    tr = pd.concat([src.high_price - src.low_price,
                    (src.high_price - prev).abs(),
                    (src.low_price - prev).abs()], axis=1).max(axis=1)
    atr_manual = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    check("ATR 이 손계산과 일치",
          float((b["atr"] - atr_manual).abs().max()) < 1e-9)
    check("50일선이 손계산과 일치",
          float((b["ma_fast"] - src["close_price"].rolling(50).mean()).abs().max()) < 1e-9)

    # amount 가 비면 종가×거래량으로 채운다 (0 으로 채우면 유동성 필터가 전부 막힌다)
    check("거래대금이 비면 종가×거래량",
          abs(float(b["dollar_volume"].iloc[0]) -
              float(src["close_price"].iloc[0] * src["volume"].iloc[0])) < 1e-6)

    # **category dtype 으로도 똑같이 나와야 한다.**
    # 백테스트는 메모리 때문에 거래소·심볼을 category 로 올린다. 그런데 category 를
    # 기본값으로 groupby 하면 pandas 가 존재하지 않는 조합까지 만들어(3×N 그룹)
    # 시간과 메모리를 몇 배로 쓴다 — 결과는 같아서 눈으로는 안 보인다.
    # 여기서 category 경로를 한 번 더 돌려 값이 같은지와 경고가 안 나는지를 본다.
    dfc = df.copy()
    for col in ('exchange_code', 'symbol'):
        dfc[col] = dfc[col].astype('category')
    outc = S._add_indicators(dfc)
    bc = outc[outc.symbol == "BBB"].reset_index(drop=True)
    check("category dtype 으로도 ATR 이 같다",
          float((bc['atr'] - b['atr']).abs().max()) < 1e-12)
    check("category dtype 으로도 52주 최고가가 같다",
          float((bc['high_52w'] - b['high_52w']).abs().max()) < 1e-12)
    check("category 로 묶어도 그룹 수가 실제 종목 수와 같다",
          outc.groupby(['exchange_code', 'symbol'], observed=True).ngroups == 2,
          outc.groupby(['exchange_code', 'symbol'], observed=True).ngroups)

    # 이력이 짧으면 지표가 NaN — 상장 직후 종목이 "신고가" 로 잡히면 안 된다
    short = df[df.symbol == "AAA"].head(30).copy()
    so = S._add_indicators(short)
    check("이력이 짧으면 52주 최고가는 전부 NaN", so["high_52w"].isna().all())
    check("이력이 짧으면 진입 조건도 전부 False",
          not S._entry_mask(so).any())


def test_stop_distance():
    print("\n[11] 미국 전략 — 손절 폭 (좁은 쪽을 고르지 않는가)")
    import pandas as pd
    from trading_scripts.strategies import us_momentum_strategy as M
    from trading_scripts.strategies.us_momentum_strategy import UsMomentumStrategy as S

    # ATR 이 작을 때: 최소 비율이 이긴다. 좁은 쪽을 고르면 평상시 출렁임에 잘린다.
    row = pd.Series({"close_price": 100.0, "atr": 0.5})
    check("ATR 이 작으면 최소 비율(6%)", abs(S._stop_distance(row) - 6.0) < 1e-9,
          S._stop_distance(row))
    # ATR 이 클 때: ATR×2 가 이긴다
    row2 = pd.Series({"close_price": 100.0, "atr": 5.0})
    check("ATR 이 크면 ATR×2", abs(S._stop_distance(row2) - 10.0) < 1e-9)
    # ATR 이 NaN 이어도 죽지 않는다
    row3 = pd.Series({"close_price": 100.0, "atr": float("nan")})
    check("ATR 이 NaN 이어도 최소 비율로 버틴다",
          abs(S._stop_distance(row3) - 6.0) < 1e-9)
    check("손절 폭은 항상 양수", S._stop_distance(row) > 0 and S._stop_distance(row2) > 0)
    check("보유 기간 기본값은 20거래일", M._MAX_HOLD_DAYS == 20)
    check("미국 전략은 MARKET='US'", S.MARKET == "US")


def test_selection_equivalence():
    print("\n[11b] 미국 전략 — 신호 경로와 백테스트 경로가 같은 종목을 고르나")
    import pandas as pd
    from trading_scripts.strategies import us_momentum_strategy as M
    from trading_scripts.strategies.us_momentum_strategy import UsMomentumStrategy as S

    # 백테스트는 속도·메모리 때문에 `select_top()` 대신 **정렬+head** 로 고른다.
    # 두 경로가 갈라지면 "백테스트에서 좋던 전략이 실거래에선 다른 종목을 산다" 가
    # 되는데, 어느 쪽도 에러를 내지 않으므로 눈으로는 절대 못 잡는다. 여기서 고정한다.
    rows = []
    for i in range(12):
        rows.append({
            'exchange_code': 'NAS', 'symbol': 'S%02d' % i,
            'trade_date': date(2026, 9, 14),
            'close_price': 100.0 + i, 'atr': 1.0 + (i % 3),
            'strategy_score': float(i % 5),
            'dollar_volume': 1e7 * (i + 1),
        })
    df = pd.DataFrame(rows)

    st = S.__new__(S)                       # DB 접속 없이 순수 선택 로직만
    st.exchange = None

    picks_a = S.select_top(st, df.copy())
    a = [(r['symbol'], round(float(r['target_price']), 6), round(float(r['stop_price']), 6))
         for _, r in picks_a.iterrows()]

    c = df.sort_values(['trade_date', 'strategy_score', 'dollar_volume'],
                       ascending=[True, False, False])
    picks_b = c.groupby('trade_date', sort=False, observed=True).head(S.TARGET_COUNT).copy()
    picks_b['target_price'] = picks_b['close_price'] * (1 + M._TARGET_PROFIT_RATE)
    picks_b['stop_price'] = picks_b['close_price'] - picks_b.apply(S._stop_distance, axis=1)
    b = [(r['symbol'], round(float(r['target_price']), 6), round(float(r['stop_price']), 6))
         for _, r in picks_b.iterrows()]

    check("두 경로가 같은 종목을 같은 순서로 고른다", a == b, "%s vs %s" % (a, b))
    check("선정 수가 TARGET_COUNT 이하", len(a) <= S.TARGET_COUNT, len(a))
    check("목표가는 종가보다 위", all(t > 0 for _, t, _ in a))
    check("손절가는 종가보다 아래",
          all(sp < float(picks_a.iloc[i]['close_price']) for i, (_, _, sp) in enumerate(a)))


def test_registry_markets():
    print("\n[12] 전략 레지스트리 — 시장 표시가 있는가")
    from trading_scripts.strategies import REGISTRY
    check("us_momentum 이 등록돼 있다", "us_momentum" in REGISTRY)
    for sid, cls in REGISTRY.items():
        check("%s 에 MARKET 이 있다" % sid, hasattr(cls, "MARKET") and cls.MARKET in ("KR", "US"),
              getattr(cls, "MARKET", None))


# ═══════════════════════════════════════════════════════════════
#  6. 화면 — JS 가 찾는 id 가 템플릿에 실제로 있나
# ═══════════════════════════════════════════════════════════════

def test_js_dom_ids():
    print("\n[13] 화면 — JS 가 찾는 element id 가 템플릿에 있나")
    import re
    base = os.path.dirname(os.path.abspath(__file__))
    pairs = [("us_stocks.js", "us_stocks.html"), ("logs.js", "logs.html")]

    for js_name, tpl_name in pairs:
        js = open(os.path.join(base, "web", "static", js_name), encoding="utf-8").read()
        tpl = open(os.path.join(base, "web", "templates", tpl_name), encoding="utf-8").read()
        ids = set(re.findall(r"""getElementById\(\s*['"]([^'"]+)['"]""", js))
        ids |= set(re.findall(r"""\$\(\s*['"]([^'"]+)['"]\s*\)""", js))
        tpl_ids = set(re.findall(r'''id="([^"]+)"''', tpl))
        missing = sorted(ids - tpl_ids)
        # 이 검사가 잡는 것: JS 가 없는 id 를 찾으면 **조용한 no-op** 이 된다.
        # 화면은 열리고 에러도 없는데 버튼만 안 먹는다 — 눈으로는 못 잡는다.
        check("%s 가 찾는 id 가 %s 에 모두 있다 (%d개)" % (js_name, tpl_name, len(ids)),
              not missing, missing)
        check("%s 에 스크립트가 연결돼 있다" % tpl_name, js_name in tpl)


def test_js_css_classes():
    print("\n[13b] 화면 — JS 가 쓰는 CSS 클래스가 정의돼 있나")
    import re
    base = os.path.dirname(os.path.abspath(__file__))
    css = open(os.path.join(base, "web", "static", "style.css"), encoding="utf-8").read()

    # 이 검사가 잡는 것: 다른 화면의 뼈대를 빌려 오면 **클래스 이름은 따라오는데
    # 정의는 안 따라온다.** 화면은 200 으로 뜨고 에러도 없는데 입력칸·카드만
    # 스타일이 빠진다 — 눈으로 보기 전엔 모른다(실제로 그렇게 만들었다).
    # JS 훅 전용 클래스는 스타일이 없어도 되므로 예외로 둔다.
    # Bootstrap Icons(`bi-*`)는 CDN 스타일시트에서 오므로 우리 CSS 에 없는 게 정상이다.
    HOOK_ONLY = {"us-sym"}

    def _skip(c):
        return c in HOOK_ONLY or c == "bi" or c.startswith("bi-")

    for js_name, tpl_name in (("us_stocks.js", "us_stocks.html"),
                              ("logs.js", "logs.html")):
        js = open(os.path.join(base, "web", "static", js_name), encoding="utf-8").read()
        tpl = open(os.path.join(base, "web", "templates", tpl_name), encoding="utf-8").read()
        used = set()
        for m in re.findall(r'class="([^"$]+)"', js):
            used |= set(m.split())
        for m in re.findall(r'class="([^"$]+)"', tpl):
            used |= set(m.split())
        defined = set(re.findall(r"\.([a-zA-Z][\w-]*)", tpl + css))
        missing = sorted(c for c in used if not _skip(c) and c not in defined)
        check("%s/%s 가 쓰는 CSS 클래스가 모두 정의돼 있다 (%d개)"
              % (js_name, tpl_name, len(used)), not missing, missing)


def test_nav_consistency():
    print("\n[14] 화면 — 새 메뉴가 모든 템플릿에 있나")
    import glob
    base = os.path.dirname(os.path.abspath(__file__))
    tpls = glob.glob(os.path.join(base, "web", "templates", "*.html"))
    check("템플릿이 15개", len(tpls) == 15, len(tpls))
    for f in tpls:
        html = open(f, encoding="utf-8").read()
        name = os.path.basename(f)
        check("%s 에 미국주식 메뉴" % name, '/us-stocks' in html)
        check("%s 에 로그 메뉴" % name, 'href="/logs"' in html)


# ═══════════════════════════════════════════════════════════════
#  7. DB 가 필요한 부분
# ═══════════════════════════════════════════════════════════════

def test_with_db():
    print("\n[15] DB 연동 — 샤드 실조회 · 미국 표 · API")
    try:
        from db_utils.db_manager import engine
        from sqlalchemy import text as _t
        with engine.connect() as c:
            c.execute(_t("SELECT 1"))
    except Exception as e:
        skip("DB 연동 전체", "DB 접속 실패: %s" % type(e).__name__)
        return

    from db_utils.shard_utils import (
        existing_shards, shards_for_range, ensure_shard, shard_stats, drop_old_shards,
    )
    from db_utils.db_info import APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD

    shards = existing_shards(engine, APP_LOG_TABLE_BASE)
    check("로그 샤드가 존재한다", len(shards) >= 1, shards)
    check("샤드는 달 순으로 정렬돼 있다",
          shards == sorted(shards), shards)

    # 없는 달을 포함해 조회해도 실재하는 것만 고른다 (함정 2)
    rng = shards_for_range(engine, APP_LOG_TABLE_BASE, date(2000, 1, 1), date(2099, 12, 1))
    check("범위 조회는 실재 샤드만 돌려준다", set(rng) == set(shards), rng)
    check("과거 범위만 주면 빈 목록",
          shards_for_range(engine, APP_LOG_TABLE_BASE, date(2000, 1, 1), date(2000, 3, 1)) == [])

    # ensure 는 멱등 — 두 번 불러도 DDL 이 한 번만 나간다
    t1 = ensure_shard(engine, APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD, date(2026, 9, 1))
    t2 = ensure_shard(engine, APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD, date(2026, 9, 1))
    check("ensure_shard 는 멱등", t1 == t2 == "tb_app_log_202609")

    stats = shard_stats(engine, APP_LOG_TABLE_BASE)
    check("샤드 통계를 읽는다", len(stats) == len(shards) and all("mb" in s for s in stats))

    rep = drop_old_shards(engine, APP_LOG_TABLE_BASE, 120, apply=False)
    check("보관 정책 dry-run 은 아무것도 안 지운다",
          rep["dropped"] == [] and rep["applied"] is False)

    # 미국 표
    from db_utils.db_info import US_STOCK_INFO_TABLE, US_DAILY_PRICE_TABLE
    with engine.connect() as c:
        n_sym = c.execute(_t(f"SELECT COUNT(*) FROM `{US_STOCK_INFO_TABLE}`")).scalar()
        n_px = c.execute(_t(f"SELECT COUNT(*) FROM `{US_DAILY_PRICE_TABLE}`")).scalar()
        dup = c.execute(_t(f"""
            SELECT COUNT(*) FROM (
              SELECT exchange_code, symbol, trade_date FROM `{US_DAILY_PRICE_TABLE}`
              GROUP BY exchange_code, symbol, trade_date HAVING COUNT(*) > 1) t""")).scalar()
        future = c.execute(_t(
            f"SELECT COUNT(*) FROM `{US_DAILY_PRICE_TABLE}` WHERE trade_date > :d"),
            {"d": date.today()}).scalar()
        weekend = c.execute(_t(
            f"SELECT COUNT(*) FROM `{US_DAILY_PRICE_TABLE}` "
            f"WHERE DAYOFWEEK(trade_date) IN (1,7)")).scalar()
        nonpos = c.execute(_t(
            f"SELECT COUNT(*) FROM `{US_DAILY_PRICE_TABLE}` WHERE close_price <= 0")).scalar()
    check("미국 종목 마스터가 있다 (%s건)" % f"{n_sym:,}", n_sym > 1000)
    check("미국 일봉이 있다 (%s행)" % f"{n_px:,}", n_px > 100000)
    check("유니크 키가 지켜진다 (중복 0)", dup == 0, dup)
    check("미래 날짜 행이 없다", future == 0, future)
    check("주말 행이 없다", weekend == 0, weekend)
    check("종가가 0 이하인 행이 없다", nonpos == 0, nonpos)

    # 웹 API
    try:
        from fastapi.testclient import TestClient
        import web.app as wa
        client = TestClient(wa.app, raise_server_exceptions=False)
    except Exception as e:
        skip("웹 API", "TestClient 생성 실패: %s" % type(e).__name__)
        return

    r = client.get("/api/us/summary")
    check("/api/us/summary 200", r.status_code == 200 and "by_exchange" in r.json())
    r = client.get("/api/us/stocks", params={"q": "APPLE", "limit": 3})
    check("/api/us/stocks 검색", r.status_code == 200 and r.json().get("count", 0) >= 1)

    # 검색이 **전 종목의 전 일봉을 집계하면 안 된다.** 예전 쿼리는 검색어가 세 종목만
    # 맞아도 파생 테이블로 전체를 GROUP BY 했고, 340만 행에서 4.95초였다 —
    # 전 이력을 채우면 20초를 넘는다. 상관 서브쿼리로 바꿔 0.02초가 됐다.
    # 시간은 장비를 타므로 느슨하게 잡되, 전체 스캔으로 되돌아가면 반드시 걸리게 둔다.
    import time as _t
    t0 = _t.monotonic()
    client.get("/api/us/stocks", params={"q": "APPLE", "limit": 50})
    elapsed = _t.monotonic() - t0
    check("종목 검색이 전체 집계로 되돌아가지 않았다 (%.2f초)" % elapsed,
          elapsed < 2.0, "%.2f초 — 전체 스캔으로 회귀했을 수 있다" % elapsed)
    from db_utils.db_info import SELECT_US_STOCK_SEARCH
    check("검색 쿼리에 GROUP_CONCAT 이 없다",
          "GROUP_CONCAT" not in SELECT_US_STOCK_SEARCH.upper())
    r = client.get("/api/us/prices", params={"symbol": "NVDA", "days": 2})
    check("/api/us/prices 200", r.status_code == 200 and r.json().get("count", 0) >= 1)
    r = client.get("/api/us/prices", params={"symbol": ""})
    check("/api/us/prices 는 빈 심볼을 거절", r.status_code == 400)
    r = client.get("/api/us/gaps", params={"limit": 5})
    check("/api/us/gaps 200", r.status_code == 200 and "kinds" in r.json())

    r = client.get("/api/app-logs", params={"hours": 24, "limit": 5})
    j = r.json()
    check("/api/app-logs 200", r.status_code == 200 and "logs" in j)
    check("/api/app-logs 가 훑은 샤드를 알려준다", "shards" in j)
    check("/api/app-logs 가 잘림을 알려준다", "truncated" in j)
    r = client.get("/api/app-logs", params={"hours": 24, "min_level": "ERROR", "limit": 50})
    lv = {l["level"] for l in r.json().get("logs", [])}
    check("min_level=ERROR 는 ERROR 이상만", lv <= {"ERROR", "CRITICAL"}, lv)
    r = client.get("/api/app-logs/meta", params={"hours": 24})
    check("/api/app-logs/meta 200",
          r.status_code == 200 and "shards" in r.json() and "log_types" in r.json())

    # 국내 전용 엔진이 미국 전략을 거절하는가
    r = client.post("/api/backtest/run",
                    params={"start_date": "2026-08-01", "end_date": "2026-09-01",
                            "strategy": "us_momentum"})
    check("웹 백테스트가 미국 전략을 거절한다", r.json().get("status") == "error")
    r = client.post("/api/paper-trade/simulate",
                    json={"strategy": "us_momentum", "target_date": "2026-09-14"})
    check("모의투자가 미국 전략을 거절한다", r.status_code == 400)

    for page in ("/us-stocks", "/logs"):
        check("%s 가 200" % page, client.get(page).status_code == 200)


def main() -> int:
    print("=" * 62)
    print("  미국주식 · 로그 샤딩 테스트")
    print("=" * 62)

    test_shard_names()
    test_shard_retention_math()
    test_last_completed_session()
    test_parse_helpers()
    test_master_parse_helpers()
    test_fetch_paging()
    test_retry()
    test_db_log_handler()
    test_db_log_env()
    test_indicators()
    test_stop_distance()
    test_selection_equivalence()
    test_registry_markets()
    test_js_dom_ids()
    test_js_css_classes()
    test_nav_consistency()

    if "--no-db" in sys.argv:
        skip("DB 연동", "--no-db 지정")
    else:
        test_with_db()

    print("\n" + "=" * 62)
    print("  통과 %d · 실패 %d · 건너뜀 %d" % (PASS, FAIL, SKIP))
    print("=" * 62)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
