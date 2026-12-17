"""
배치 관리 웹 백엔드
run_batch.BatchRunner를 백그라운드 스레드에서 실행하고
진행 상태(in-memory) 및 이력(DB) 조회를 담당합니다.
"""
import subprocess
import threading
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Optional

from sqlalchemy import text

from common_utils.log_config import set_logging
from db_utils.db_manager import engine
from db_utils.db_info import SELECT_BATCH_RUN_HISTORY, SELECT_BATCH_RUN_STEPS

logger = set_logging(log_type='web', enable_console=True)

_lock = threading.Lock()
_state: dict = {
    "running":      False,
    "run_id":       None,
    "current_step": None,
    "message":      "대기 중",
    "steps":        [],       # [{step, status, detail, elapsed_sec}]
    "started_at":   None,
    "finished_at":  None,
}


def _default_args(overrides: dict) -> SimpleNamespace:
    """run_batch._parse_args() 기본값과 동일한 Namespace 생성 후 overrides 적용

    steps는 명시적으로 요청된 값만 사용한다 — 빈 리스트를 기본값으로
    치환하면 사용자가 아무 단계도 선택하지 않았을 때 의도치 않게
    download/daily/technical 전체가 실행되어 운영 DB/외부 API에
    영향을 주므로 반드시 검증 후 예외를 던진다.
    """
    from batch_scripts.run_batch import ALL_STEPS

    steps = overrides.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("실행할 단계를 하나 이상 선택하세요")
    invalid = [s for s in steps if s not in ALL_STEPS]
    if invalid:
        raise ValueError(f"알 수 없는 단계: {invalid}")

    args = SimpleNamespace(
        steps=steps,
        market=overrides.get("market", "ALL"),
        full=bool(overrides.get("full", False)),
        codes=overrides.get("codes") or None,
        backfill_start=overrides.get("backfill_start") or None,
        backfill_code=overrides.get("backfill_code") or None,
        # [history] 과거로 이력을 늘릴 목표 시작일. backfill_start 와 다르다 —
        # 이쪽은 MIN(날짜) 기준으로 대상을 고른다 (docs/가격수집_경로.md 참고).
        history_start=overrides.get("history_start") or None,
        limit=overrides.get("limit"),
        # [daily] 신규 종목 역방향 수집 깊이 상한. 없으면 상장일까지 긁어
        # 종목당 API 를 30~40번 부른다(4,000종목이면 17시간).
        max_back_days=overrides.get("max_back_days"),
        dry_run=bool(overrides.get("dry_run", False)),
        all_futures=bool(overrides.get("all_futures", False)),
        options_type=overrides.get("options_type", "both"),
        unit=int(overrides.get("unit", 1)),
        continue_on_error=bool(overrides.get("continue_on_error", False)),
    )
    return args


def _on_progress(event: str, payload):
    with _lock:
        if event == "step_start":
            _state["current_step"] = payload
            _state["message"] = f"[{payload}] 실행 중..."
        elif event == "step_done":
            _state["steps"].append({
                "step":        payload.name,
                "status":      payload.status,
                "detail":      payload.detail,
                "elapsed_sec": payload.elapsed.total_seconds() if payload.elapsed else None,
            })
            _state["current_step"] = None


def _run_thread(args: SimpleNamespace, run_id: str):
    from batch_scripts.run_batch import BatchRunner
    try:
        runner = BatchRunner(args, run_id=run_id, triggered_by="web", on_progress=_on_progress)
        runner.run()
        with _lock:
            _state["message"] = "완료"
    except Exception as e:
        logger.error(f"[Batch] 웹 실행 오류: {e}", exc_info=True)
        with _lock:
            _state["message"] = f"오류: {e}"
    finally:
        with _lock:
            _state["running"] = False
            _state["current_step"] = None
            _state["finished_at"] = datetime.now().isoformat()


def trigger_run(overrides: dict) -> dict:
    """웹에서 배치 실행 요청. 이미 실행 중이면 already_running 반환"""
    with _lock:
        if _state["running"]:
            return {"status": "already_running", "run_id": _state["run_id"]}

        try:
            args = _default_args(overrides)
        except ValueError as e:
            return {"status": "error", "message": str(e)}
        run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_web"
        _state.update(
            running=True, run_id=run_id, current_step=None,
            message=f"{' → '.join(args.steps)} 실행 시작...",
            steps=[], started_at=datetime.now().isoformat(), finished_at=None,
        )

    thread = threading.Thread(target=_run_thread, args=(args, run_id), daemon=True, name=f"batch-web-{run_id}")
    thread.start()
    return {"status": "started", "run_id": run_id, "steps": args.steps}


def get_collection_progress() -> dict:
    """오늘 일봉 수집이 어디까지 갔는지 **DB 에서** 읽는다.

    메모리 상태(_state)는 프로세스가 죽으면 사라진다. 실제로 컨테이너를 재시작할 때마다
    몇 시간짜리 수집이 통째로 사라진 것처럼 보였다 — 진행은 DB(`is_collected_yn`)에
    남아 있는데 화면이 그걸 안 봤을 뿐이다. 여기서 DB 를 직접 읽어
    **재시작과 무관하게** 실제 진행률을 돌려준다.

    반환:
        total/done/left  오늘 수집 대상과 진행
        resumable        중단된 채 남아 있는가 (있으면 이어 돌리면 된다)
    """
    try:
        with engine.connect() as conn:
            # 날짜는 **앱 기준(KST)**. DB 는 UTC 라 CURDATE() 를 쓰면 자정~오전 9시에
            # 진행률이 0/0 으로 보인다 (db_info.SELECT_UNCOLLECTED_STOCKS 주석 참고).
            row = conn.execute(text(
                "SELECT COUNT(*) AS total, "
                "       SUM(is_collected_yn = 'Y') AS done "
                "FROM tb_daily_collection_stocks WHERE DATE(created_at) = :d"
            ), {"d": datetime.now().date()}).mappings().fetchone()
        total = int(row["total"] or 0)
        done = int(row["done"] or 0)
    except Exception as e:
        logger.warning(f"[Batch] 수집 진행률 조회 실패: {e}")
        return {"total": 0, "done": 0, "left": 0, "percent": None, "resumable": False}

    left = total - done
    return {
        "total":     total,
        "done":      done,
        "left":      left,
        "percent":   round(done / total * 100, 1) if total else None,
        # 대상은 있는데 안 끝났고 지금 돌고 있지도 않다 → 이어 돌릴 수 있다
        "resumable": bool(total and left > 0 and not _state["running"]),
    }


def get_status() -> dict:
    with _lock:
        st = dict(_state, steps=list(_state["steps"]))
    # 종목 단위 진행은 메모리가 아니라 DB 가 진실이다 (재시작해도 남는다)
    st["collection"] = get_collection_progress()
    return st


def get_history(limit: int = 30) -> list:
    with engine.connect() as conn:
        result = conn.execute(text(SELECT_BATCH_RUN_HISTORY), {"limit": limit})
        keys = list(result.keys())
        rows = [dict(zip(keys, r)) for r in result.fetchall()]
    for r in rows:
        started = r.get("started_at")
        finished = r.get("finished_at")
        if started and finished:
            r["elapsed_sec"] = (finished - started).total_seconds()
        else:
            r["elapsed_sec"] = None
        r["started_at"] = str(started) if started else None
        r["finished_at"] = str(finished) if finished else None
        r["steps"] = (r.get("steps") or "").split(",") if r.get("steps") else []
    return rows


def get_run_detail(run_id: str) -> list:
    with engine.connect() as conn:
        result = conn.execute(text(SELECT_BATCH_RUN_STEPS), {"run_id": run_id})
        keys = list(result.keys())
        rows = [dict(zip(keys, r)) for r in result.fetchall()]
    for r in rows:
        r["started_at"] = str(r["started_at"]) if r.get("started_at") else None
        r["finished_at"] = str(r["finished_at"]) if r.get("finished_at") else None
        if r.get("elapsed_sec") is not None:
            r["elapsed_sec"] = float(r["elapsed_sec"])
    return rows


# ── Cron 스케줄 (setup_cron.sh 등록 내용 기준 정적 참고표) ──────────
CRON_MARKER = "# [trading-batch]"

STATIC_CRON_SCHEDULE = [
    {"time": "평일 07:30",           "step": "download",       "desc": "종목 마스터 다운로드"},
    {"time": "평일 15:35",           "step": "minute",         "desc": "국내 분봉 수집"},
    {"time": "평일 16:10",           "step": "daily",          "desc": "일봉 가격 수집"},
    {"time": "평일 17:30",           "step": "technical",      "desc": "기술지표 + 캔들패턴"},
    {"time": "토요일 02:00",         "step": "backfill",       "desc": "누락 데이터 백필"},
    {"time": "월요일 07:00",         "step": "futures_master", "desc": "해외선물 종목마스터"},
    {"time": "월요일 07:10",         "step": "options_master", "desc": "해외옵션 종목마스터"},
    {"time": "평일 07:20",           "step": "futures_minute", "desc": "해외선물 분봉"},
    {"time": "평일 09:00 / 15:30",   "step": "futures",        "desc": "해외선물 현재가 스냅샷"},
]


def get_cron_schedule() -> dict:
    """서버의 실제 crontab을 읽어보고, 실패하면 setup_cron.sh 기준 정적 표를 반환"""
    try:
        out = subprocess.run(
            ["crontab", "-l"], capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0 and CRON_MARKER in out.stdout:
            lines = [
                line for line in out.stdout.splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            return {"source": "live", "raw": lines, "schedule": STATIC_CRON_SCHEDULE}
    except Exception as e:
        logger.info(f"[Batch] crontab 조회 불가 (정적 표로 대체): {e}")
    return {"source": "static", "raw": [], "schedule": STATIC_CRON_SCHEDULE}
