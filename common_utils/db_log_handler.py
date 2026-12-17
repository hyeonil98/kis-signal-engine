"""애플리케이션 로그를 DB 월별 샤드(`tb_app_log_YYYYMM`)에 적재하는 logging 핸들러.

파일 로그는 그대로 둔다. 이건 **추가**다 — DB 가 죽어도 파일에는 남아야 하기 때문이다.

설계에서 피해야 했던 것 네 가지
------------------------------
1. **순환 임포트.** `db_utils/db_manager.py` 가 `common_utils/log_config.py` 를 임포트한다.
   그래서 이 모듈은 `engine` 을 **모듈 수준에서 임포트하지 않는다.** 첫 flush 때
   함수 안에서 가져온다. 안 그러면 `import log_config` 만으로 DB 연결이 일어나고,
   연결이 안 되는 환경(로컬 오프라인)에서 로깅 자체가 죽는다.

2. **로그 재귀.** INSERT 를 날리면 SQLAlchemy/pymysql 이 로그를 남기고, 그 로그가
   다시 INSERT 를 부른다. 무한 루프다. 그래서 (a) 이 핸들러는 **root 에 붙이지 않고**
   명명된 로거에만 붙으며, (b) flush 중에는 스레드 로컬 플래그로 자기 자신을 막고,
   (c) `sqlalchemy`·`pymysql`·`urllib3` 로거는 아예 거른다.

3. **배치를 느리게 만들기.** 일봉 배치는 종목마다 여러 줄을 남긴다. 줄마다 INSERT 를
   날리면 수만 번의 왕복이 된다. 큐에 쌓아 **백그라운드 스레드가 묶어서** 넣는다.
   로그를 남기는 쪽은 큐에 넣고 바로 돌아온다.

4. **DB 가 죽었을 때 앱까지 죽이기.** flush 실패는 삼킨다. 대신 **stderr 에 한 번만**
   알리고, 큐가 차면 오래된 것부터 버리며 버린 개수를 센다. 로그를 못 남기는 것보다
   배치가 멈추는 게 나쁘다.

환경변수
--------
    DB_LOG_ENABLED   1/true 면 켠다 (기본: 켬)
    DB_LOG_LEVEL     DB 에 넣을 최소 레벨 (기본: INFO — DEBUG 는 양이 감당 안 된다)
    DB_LOG_BATCH     한 번에 묶어 넣을 줄 수 (기본: 200)
    DB_LOG_INTERVAL  최대 대기 시간(초). 이 시간이 지나면 덜 찼어도 넣는다 (기본: 3)
    DB_LOG_QUEUE_MAX 큐 상한 (기본: 20000)
    DB_LOG_TYPE_LEVELS  로거별 DB 적재 레벨. `이름=레벨` 을 쉼표로
                        (예: `kis_api=INFO,minute_chart_batch=WARNING`).
                        기본값은 `_DEFAULT_TYPE_LEVELS` 참고
"""
from __future__ import annotations

import atexit
import logging
import os
import queue
import socket
import sys
import threading
import time
from datetime import datetime

# 이 로거들이 남기는 말은 DB 에 안 넣는다 — 넣으면 자기 자신을 부른다.
_MUTED_PREFIXES = ("sqlalchemy", "pymysql", "urllib3", "asyncio", "botocore")

# 로거별 DB 적재 최소 레벨. 파일 로그는 **영향받지 않는다** — 여기서 거르는 건
# DB 행뿐이다.
#
# `kis_api` 가 기본값에 있는 이유: 이 로거는 API 호출마다 한 줄을 남긴다. 미국주식
# 일봉을 처음 채울 때만 4만 줄이 넘었다(2026-09-15 실측). 그대로 넣으면 로그 표가
# 호출 트레이스로 덮여, 정작 찾아야 할 "배치가 왜 0건을 처리했나" 가 묻힌다.
# 호출 단위 추적은 파일에 그대로 있고, DB 에는 경고 이상만 남긴다.
# 되돌리려면 `DB_LOG_TYPE_LEVELS=kis_api=INFO` 로 덮으면 된다.
_DEFAULT_TYPE_LEVELS = {"kis_api": logging.WARNING}

# flush 스레드가 자기 로그를 다시 큐에 넣지 않도록 하는 표식
_local = threading.local()

_HOSTNAME = socket.gethostname()[:60]
_PID = os.getpid()


def _truncate_utf8(text: str, max_bytes: int) -> str:
    """UTF-8 **바이트** 기준으로 자른다. 잘랐으면 잘랐다고 적는다.

    글자 수로 자르면 한글(3바이트)·이모지(4바이트)에서 컬럼 한계를 넘는다.
    """
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    # 멀티바이트 문자 중간에서 잘리지 않게 errors="ignore" 로 되돌린다
    head = raw[:max_bytes].decode("utf-8", errors="ignore")
    return head + "\n… (원본 %s바이트, 잘림)" % f"{len(raw):,}"


def _env_flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "y", "on")


def _env_type_levels() -> dict:
    """`DB_LOG_TYPE_LEVELS="kis_api=INFO,foo=ERROR"` → {"kis_api": 20, "foo": 40}."""
    raw = (os.getenv("DB_LOG_TYPE_LEVELS") or "").strip()
    if not raw:
        return {}
    out = {}
    for part in raw.split(","):
        if "=" not in part:
            continue
        name, _, level = part.partition("=")
        resolved = getattr(logging, level.strip().upper(), None)
        if isinstance(resolved, int):
            out[name.strip()] = resolved
    return out


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


class DBLogHandler(logging.Handler):
    """로그 레코드를 큐에 넣고, 백그라운드 스레드가 월별 샤드에 묶어 넣는다.

    핸들러 인스턴스는 **프로세스당 하나**로 공유한다 (`get_db_log_handler()`).
    로거마다 새로 만들면 스레드와 연결이 로거 수만큼 생긴다.
    """

    def __init__(self, level: int = logging.INFO, batch_size: int = 200,
                 interval: float = 3.0, queue_max: int = 20000,
                 type_levels: dict | None = None):
        super().__init__(level=level)
        self.type_levels = dict(_DEFAULT_TYPE_LEVELS)
        if type_levels:
            self.type_levels.update(type_levels)
        self.batch_size = max(1, batch_size)
        self.interval = max(0.2, interval)
        self._queue: queue.Queue = queue.Queue(maxsize=max(100, queue_max))
        self._stop = threading.Event()
        self._dropped = 0
        self._failed_once = False
        self._worker = threading.Thread(
            target=self._run, name="db-log-writer", daemon=True
        )
        self._worker.start()
        atexit.register(self.close)

    # ── 로깅 쪽에서 불리는 부분 (빠르게 끝나야 한다) ────────────

    def emit(self, record: logging.LogRecord) -> None:
        # 닫힌 뒤에는 **큐에 넣지 않는다.** 넣어 봐야 비워 줄 스레드가 없어 조용히
        # 사라지고, 큐가 찰 때까지는 "버렸다" 알림조차 안 나간다. run_batch 처럼
        # 한 프로세스에서 배치를 여러 개 돌릴 때 실제로 물린다.
        if self._stop.is_set():
            return
        if getattr(_local, "emitting", False):
            return                                    # 함정 2: 자기 재귀
        if record.name.startswith(_MUTED_PREFIXES):
            return
        floor = self.type_levels.get(record.name)
        if floor is not None and record.levelno < floor:
            return                                    # 파일엔 남고 DB 에만 안 들어간다
        try:
            row = self._to_row(record)
        except Exception:
            return                                    # 포맷 실패로 앱을 죽이지 않는다
        try:
            self._queue.put_nowait(row)
        except queue.Full:
            # 큐가 찼다 = DB 가 느리거나 죽었다. 오래된 것부터 버린다.
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(row)
            except (queue.Empty, queue.Full):
                pass
            self._dropped += 1

    def _to_row(self, record: logging.LogRecord) -> dict:
        exc = None
        if record.exc_info:
            exc = self.format_exception(record)
        message = record.getMessage()
        # TEXT 는 65,535 **바이트** 다 — 글자 수가 아니다. 한글은 UTF-8 로 3바이트,
        # 이모지는 4바이트라 2만 '자' 면 6만 바이트를 넘길 수 있다. 넘치면 그 한 줄
        # 때문에 **묶음 전체(최대 200줄)의 INSERT 가 통째로 실패**하고,
        # _failed_once 때문에 두 번째부터는 stderr 알림도 안 나가 조용히 사라진다.
        message = _truncate_utf8(message, 40000)
        return {
            "logged_at": datetime.fromtimestamp(record.created),   # 앱 기준(KST)
            "level":     record.levelname[:10],
            "log_type":  record.name[:40],
            "source":    f"{record.filename}:{record.lineno}"[:120],
            "func":      (record.funcName or "")[:120],
            "message":   message,
            "exception": exc,
            "run_id":    getattr(record, "run_id", None),
            "host":      _HOSTNAME,
            "pid":       _PID,
        }

    def format_exception(self, record: logging.LogRecord) -> str:
        import traceback
        text = "".join(traceback.format_exception(*record.exc_info))
        return text[:200000]

    # ── 백그라운드 스레드 ────────────────────────────────────────

    def _run(self) -> None:
        buf: list[dict] = []
        while not self._stop.is_set():
            timeout = self.interval
            try:
                row = self._queue.get(timeout=timeout)
                buf.append(row)
            except queue.Empty:
                pass

            # 큐에 더 있으면 한 번에 긁어온다
            while len(buf) < self.batch_size:
                try:
                    buf.append(self._queue.get_nowait())
                except queue.Empty:
                    break

            if buf:
                self._flush(buf)
                buf = []

        # 종료 직전 남은 것 마저
        while True:
            try:
                buf.append(self._queue.get_nowait())
            except queue.Empty:
                break
            if len(buf) >= self.batch_size:
                self._flush(buf)
                buf = []
        if buf:
            self._flush(buf)

    def _flush(self, rows: list[dict]) -> None:
        _local.emitting = True                        # 함정 2
        try:
            # 함정 1: 여기서 처음 임포트한다
            from sqlalchemy import text
            from db_utils.db_manager import engine
            from db_utils.shard_utils import ensure_shard
            from db_utils.db_info import (
                APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD, INSERT_APP_LOG,
            )

            # 한 배치가 달을 걸칠 수 있다(자정 직전). 달별로 나눠 넣는다.
            by_month: dict[tuple, list[dict]] = {}
            for r in rows:
                key = (r["logged_at"].year, r["logged_at"].month)
                by_month.setdefault(key, []).append(r)

            with engine.begin() as conn:
                for (year, month), chunk in by_month.items():
                    # **`engine` 이 아니라 `conn` 을 넘긴다.** engine 을 넘기면 이미
                    # 커넥션 하나를 쥔 채 풀에서 **두 번째**를 빌린다. 배치가 여러
                    # 스레드로 돌아 풀(기본 5+10)이 차면 로그 기록자가 pool_timeout
                    # 30초를 기다리다 TimeoutError 를 내고, 그 묶음(최대 200줄)이
                    # 통째로 버려진다. DDL 도 INSERT 와 같은 트랜잭션에 들어간다.
                    table = ensure_shard(
                        conn, APP_LOG_TABLE_BASE, CREATE_APP_LOG_SHARD,
                        datetime(year, month, 1),
                    )
                    conn.execute(text(INSERT_APP_LOG.format(table=table)), chunk)

            if self._dropped:
                dropped, self._dropped = self._dropped, 0
                print(f"[db_log] 큐가 넘쳐 {dropped:,}줄을 버렸다", file=sys.stderr)
            self._failed_once = False
        except Exception as e:
            # 함정 4: 삼킨다. 단, 처음 한 번은 알린다.
            if not self._failed_once:
                self._failed_once = True
                print(f"[db_log] DB 적재 실패(이후 조용히 넘어간다): {e}", file=sys.stderr)
        finally:
            _local.emitting = False

    # ── 비우기 / 종료 ───────────────────────────────────────────

    def flush_now(self, timeout: float = 10.0) -> None:
        """큐가 빌 때까지 기다린다. **스레드는 계속 살아 있다.**"""
        if self._stop.is_set():
            return
        deadline = time.monotonic() + max(0.1, timeout)
        while time.monotonic() < deadline:
            if self._queue.empty():
                # 워커가 마지막 묶음을 쓰는 중일 수 있어 한 박자 준다
                time.sleep(min(self.interval, 0.5))
                if self._queue.empty():
                    return
            time.sleep(0.05)

    def close(self, timeout: float = 10.0) -> None:
        if self._stop.is_set():
            return
        self._stop.set()
        try:
            self._worker.join(timeout=timeout)
        except RuntimeError:
            pass
        try:
            super().close()
        except Exception:
            pass


# ── 프로세스 공유 인스턴스 ──────────────────────────────────────

_handler: DBLogHandler | None = None
_handler_lock = threading.Lock()


def get_db_log_handler() -> DBLogHandler | None:
    """켜져 있으면 공유 핸들러를, 꺼져 있으면 None 을 돌려준다."""
    global _handler
    if not _env_flag("DB_LOG_ENABLED", True):
        return None
    if _handler is None:
        with _handler_lock:
            if _handler is None:
                level_name = (os.getenv("DB_LOG_LEVEL") or "INFO").upper()
                level = getattr(logging, level_name, logging.INFO)
                _handler = DBLogHandler(
                    level=level,
                    batch_size=_env_int("DB_LOG_BATCH", 200),
                    interval=float(_env_int("DB_LOG_INTERVAL", 3)),
                    queue_max=_env_int("DB_LOG_QUEUE_MAX", 20000),
                    type_levels=_env_type_levels(),
                )
    return _handler


def attach_db_handler(logger: logging.Logger) -> bool:
    """로거에 DB 핸들러를 붙인다. 이미 붙어 있으면 아무것도 안 한다.

    Returns:
        붙였으면(또는 이미 붙어 있으면) True, 꺼져 있으면 False.
    """
    handler = get_db_log_handler()
    if handler is None:
        return False
    if any(isinstance(h, DBLogHandler) for h in logger.handlers):
        return True
    logger.addHandler(handler)
    return True


def flush_db_logs(timeout: float = 10.0) -> None:
    """남은 로그를 **밀어 넣기만** 한다. 핸들러는 계속 살아 있다.

    예전엔 여기서 `close()` 를 불렀는데, 그러면 스레드는 멈추고 핸들러는 로거에
    그대로 붙어 있어서 **그 뒤의 로그가 전부 조용히 사라졌다.** `run_batch.py` 처럼
    한 프로세스에서 배치를 여러 개 돌리면 첫 배치 뒤로는 DB 로그가 안 남는다.
    프로세스 종료 시점의 정리는 atexit 에 걸린 `close()` 가 한다.
    """
    if _handler is not None:
        _handler.flush_now(timeout=timeout)
