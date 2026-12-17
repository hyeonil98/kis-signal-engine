"""
종가 베팅 전략 모니터링 웹 서버 (FastAPI)

실행:
  uvicorn web.app:app --host 0.0.0.0 --port 8000 --reload
  python web/app.py
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import json
import logging
import time
import threading
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from sqlalchemy import text

from common_utils.log_config import set_logging
from db_utils.db_manager import engine
from db_utils.db_info import (
    SELECT_LIVE_TRADE_HISTORY,
    SELECT_OPEN_LIVE_POSITIONS,
    SELECT_STRATEGY_PICKS_BY_DATE,
    CREATE_STRATEGY_PICKS,
    CREATE_LIVE_TRADES,
    CREATE_STRATEGY_CONFIGS,
    INSERT_STRATEGY_CONFIG,
    SELECT_ALL_STRATEGY_CONFIGS,
    SELECT_STRATEGY_CONFIG_BY_ID,
    DELETE_STRATEGY_CONFIG,
    SELECT_LATEST_INDICATOR_DATE,
    SELECT_CHART_DATA,
    SELECT_CHART_STOCK_INFO,
    SELECT_STOCK_SEARCH,
    SELECT_LAST_COLLECT_SHORT_CODE,
    SELECT_ANALYTICS_SUMMARY,
    SELECT_ANALYTICS_DAILY,
    SELECT_ANALYTICS_BY_REASON,
    SELECT_ANALYTICS_MONTHLY,
    SELECT_ANALYTICS_TOP_STOCKS,
    SELECT_SCREENER,
    SELECT_SCREENER_LATEST_DATE,
    CREATE_TRADE_HISTORY,
    SELECT_HOLDING_TRADES,
    SELECT_TODAY_TRADES,
    SELECT_TRADE_PNL_SUMMARY,
    SELECT_TRADE_PNL_BY_STOCK,
    SELECT_TRADE_HISTORY_LIST,
    SELECT_STOCKS_LIST,
    SELECT_STOCK_DETAIL,
    SELECT_STOCK_SECTORS,
    CREATE_BATCH_RUN_LOG,
    CREATE_BACKTEST_RUNS,
    INSERT_BACKTEST_RUN,
    SELECT_BACKTEST_RUNS,
)
from web import batch_manager
from web import data_health

# ── 로거 설정 ──────────────────────────────────────────────────
logger      = set_logging(log_type='web', enable_console=True)
api_logger  = set_logging(log_type='web_api', enable_console=False)

# 인메모리 로그 버퍼 (웹 UI 실시간 표시용, 최근 500줄)
_log_buffer: deque = deque(maxlen=500)

class _BufferHandler(logging.Handler):
    """로그를 인메모리 버퍼에 누적하는 핸들러"""
    def emit(self, record: logging.LogRecord):
        _log_buffer.append({
            "ts":      datetime.fromtimestamp(record.created).strftime("%H:%M:%S"),
            "level":   record.levelname,
            "logger":  record.name,
            "message": self.format(record),
        })

_buf_handler = _BufferHandler()
_buf_handler.setFormatter(logging.Formatter('%(message)s'))
_buf_handler.setLevel(logging.DEBUG)

# 주요 로거에 버퍼 핸들러 부착
for _lg_name in ('web', 'web_api', 'live_trading', 'kis_client', 'closing_strategy'):
    _lg = logging.getLogger(_lg_name)
    _lg.addHandler(_buf_handler)

# ── trading_scripts 가용 여부 (Docker 배포 시 미포함 가능) ──
try:
    import trading_scripts as _ts_pkg  # noqa: F401
    _TRADING_SCRIPTS_AVAILABLE = True
except ImportError:
    _TRADING_SCRIPTS_AVAILABLE = False

# ── 실매매는 trading-agent 몫이다 ──
# 2026-12-17 부터 이 웹은 주문을 내지 않는다. 같은 계좌에 주문을 내는 곳을 trading-agent
# 하나로 줄였다. 여기서는 trading-agent 가 쓴 tb_live_trades 와, 배치(picks)가 쓴
# tb_strategy_picks 를 읽어서 보여 주기만 한다. 시세·잔고는 조회 전용 KISClient 로 본다.
_kis_reader = None


def _get_kis_reader():
    """조회 전용 KIS 클라이언트 (현재가·잔고). trading_scripts 가 없으면 None."""
    global _kis_reader
    if not _TRADING_SCRIPTS_AVAILABLE:
        return None
    if _kis_reader is None:
        from trading_scripts.kis_client import KISClient
        _kis_reader = KISClient(env=os.environ.get("TRADING_ENV", "paper"))
    return _kis_reader


def _server_error(e: Exception, where: str) -> JSONResponse:
    """500 응답을 만든다. **예외 원문은 클라이언트로 보내지 않는다.**

    예전엔 `content={"error": str(e)}` 였는데, 검증 없는 limit 에 음수가 들어오자
    pymysql 의 1064 오류가 SQL 문장째로 화면에 나갔다 — 테이블명·칼럼명이 그대로 노출된다.
    상세는 로그에만 남기고, 밖으로는 어디서 났는지와 예외 종류만 알린다
    (통합 웹 모니터링이 사유를 표시할 수 있을 만큼은 남긴다).
    """
    logger.error(f"[{where}] 오류: {e}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": f"{where} 처리 중 오류가 발생했습니다", "type": type(e).__name__},
    )


# ── FastAPI 앱 ──
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _init_db():
    """서버 시작 시 필요한 테이블을 자동 생성하고 저장된 전략을 로드합니다"""
    try:
        with engine.begin() as conn:
            conn.execute(text(CREATE_LIVE_TRADES))
            conn.execute(text(CREATE_STRATEGY_PICKS))
            conn.execute(text(CREATE_STRATEGY_CONFIGS))
            conn.execute(text(CREATE_TRADE_HISTORY))
            conn.execute(text(CREATE_BATCH_RUN_LOG))
            conn.execute(text(CREATE_BACKTEST_RUNS))
        logger.info("[DB] 테이블 확인/생성 완료")
    except Exception as e:
        logger.error(f"[DB] 테이블 초기화 실패: {e}")
    _load_saved_strategies()


def _load_saved_strategies():
    """DB에 저장된 커스텀 전략을 REGISTRY에 동적 등록"""
    try:
        from trading_scripts.strategies import REGISTRY
        from trading_scripts.strategies.db_loader import load_all
        loaded = load_all()          # 실매매(live_trading)와 같은 경로로 읽는다
        REGISTRY.update(loaded)
        if loaded:
            logger.info(f"[DB] 저장된 커스텀 전략 {len(loaded)}개 REGISTRY 등록")
    except Exception as e:
        logger.warning(f"[DB] 커스텀 전략 로드 실패 (무시): {e}")


from contextlib import asynccontextmanager
import decimal as _decimal

@asynccontextmanager
async def lifespan(app):
    _init_db()
    yield


templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
app = FastAPI(title="종가베팅 모니터링", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# ── HTTP 접근 로그 미들웨어 ────────────────────────────────────
class AccessLogMiddleware(BaseHTTPMiddleware):
    """모든 HTTP 요청/응답을 로깅하는 미들웨어"""

    _SKIP_PATHS = {"/static", "/favicon"}  # 정적 파일은 스킵

    async def dispatch(self, request: Request, call_next):
        # 정적 파일 요청은 로깅 생략
        if any(request.url.path.startswith(p) for p in self._SKIP_PATHS):
            return await call_next(request)

        start = time.perf_counter()
        client_ip = request.client.host if request.client else "-"

        try:
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - start) * 1000
            level = logging.WARNING if response.status_code >= 400 else logging.INFO
            api_logger.log(
                level,
                f"[{request.method}] {request.url.path} "
                f"→ {response.status_code}  {elapsed_ms:.1f}ms  client={client_ip}"
            )
            return response
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            api_logger.error(
                f"[{request.method}] {request.url.path} "
                f"→ 500 EXCEPTION  {elapsed_ms:.1f}ms  client={client_ip}  err={exc}"
            )
            raise


app.add_middleware(AccessLogMiddleware)


# ── WebSocket 연결 관리 ──
class ConnectionManager:
    def __init__(self):
        self._clients: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._clients.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._clients:
            self._clients.remove(ws)

    async def broadcast(self, data: dict):
        msg = json.dumps(data, ensure_ascii=False, default=str)
        dead = []
        for ws in self._clients:
            try:
                await ws.send_text(msg)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


# ── REST API ──

@app.get("/favicon.svg", include_in_schema=False)
@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(
        os.path.join(BASE_DIR, "static", "favicon.svg"),
        media_type="image/svg+xml",
    )

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/status")
async def get_status():
    """실매매 상태. 엔진은 trading-agent 에서 돈다 — 여기서는 켜고 끄지 않는다."""
    return {
        "running":    False,
        "managed_by": "trading-agent",
        "env":        os.environ.get("TRADING_ENV", "paper"),
        "dry_run":    True,
        "available":  False,
        "note":       "실매매는 trading-agent 의 전략 실행기가 한다 (python -m agent.cli strategy run)",
        "timestamp":  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


@app.get("/api/signals")
async def get_signals():
    """오늘의 매수 후보 — 배치(picks, 14:45)가 tb_strategy_picks 에 쓴 것."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STRATEGY_PICKS_BY_DATE), {"trade_date": date.today()})
            rows = [dict(r) for r in result.mappings()]
    except Exception as e:
        return _server_error(e, "/api/signals")
    return {
        "date":    str(date.today()),
        "count":   len(rows),
        "signals": [
            {
                "strategy_id":    r["strategy_id"],
                "signal_date":    str(r["signal_date"]),
                "short_code":     r["short_code"],
                "korean_name":    r["korean_name"],
                "market":         r["market"],
                "close_price":    int(r["ref_price"] or 0),
                "strategy_score": float(r["score"] or 0),
                # 목표·손절은 실제 매수 체결가 기준으로 trading-agent 가 정한다. 여기 값은 기준가 기준 참고치다.
                "target_price":   int((r["ref_price"] or 0) * (1 + float(r["target_rate"]))),
                "stop_price":     int((r["ref_price"] or 0) * (1 + float(r["stop_rate"]))),
            }
            for r in rows
        ],
    }


@app.get("/api/positions")
async def get_positions():
    """미청산 포지션 (trading-agent 가 기록한 tb_live_trades). 현재가는 조회 전용 클라이언트로 본다."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_OPEN_LIVE_POSITIONS))
            rows = [dict(zip(result.keys(), r)) for r in result.fetchall()]

        kis = _get_kis_reader() if any(r.get("status") != "DRY_RUN" for r in rows) else None
        for row in rows:
            buy_price = int(row.get("buy_fill_price") or row.get("order_price") or 0)
            current = None
            if kis is not None and row.get("status") != "DRY_RUN":
                try:
                    current = kis.get_current_price(row["short_code"])
                except Exception as e:  # noqa: BLE001 — 시세가 안 와도 목록은 보여 준다
                    logger.warning(f"[API] 현재가 조회 실패 {row['short_code']}: {e}")
            if current and buy_price:
                row["current_price"] = current
                row["pnl_pct"]       = round((current - buy_price) / buy_price * 100, 2)
                row["pnl_amount"]    = current - buy_price
            else:
                row["current_price"] = buy_price
                row["pnl_pct"]       = 0.0
                row["pnl_amount"]    = 0
        return {"positions": rows}
    except Exception as e:
        return _server_error(e, "/api/positions")


@app.get("/api/trades")
async def get_trades(limit: int = Query(100, ge=1, le=1000, description="최대 반환 건수")):
    """최근 거래 이력"""
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text(SELECT_LIVE_TRADE_HISTORY),
                {"limit": limit}
            )
            rows = [dict(zip(result.keys(), r)) for r in result.fetchall()]
        logger.info(f"[API] 거래 이력 조회: {len(rows)}건")
        return {"trades": rows}
    except Exception as e:
        logger.error(f"[API] /api/trades 오류: {e}", exc_info=True)
        return {"error": str(e), "trades": []}


@app.get("/api/balance")
async def get_balance():
    """계좌 잔고 조회 (조회 전용)"""
    kis = _get_kis_reader()
    if kis is None:
        return {"holdings": [], "summary": {}, "note": "trading_scripts 모듈 미탑재"}
    try:
        return await asyncio.to_thread(kis.get_balance)
    except Exception as e:
        return _server_error(e, "/api/balance")


# ── 로그 조회 API ─────────────────────────────────────────────

@app.get("/api/logs")
async def get_logs(n: int = 100, level: str = ""):
    """최근 로그 조회
    Args:
        n:     반환할 최대 줄 수 (기본 100)
        level: 필터 레벨 (DEBUG/INFO/WARNING/ERROR, 빈 문자열=전체)
    """
    logs = list(_log_buffer)
    if level:
        lvl = level.upper()
        logs = [l for l in logs if l["level"] == lvl]
    return {"logs": logs[-n:], "total": len(logs)}


@app.get("/api/logs/files")
async def get_log_files():
    """로그 파일 목록 조회"""
    log_dir = Path(__file__).parent.parent / "logs"
    files = []
    if log_dir.exists():
        for f in sorted(log_dir.rglob("*.log"), key=lambda x: x.stat().st_mtime, reverse=True)[:20]:
            stat = f.stat()
            files.append({
                "name":     f.name,
                "path":     str(f.relative_to(log_dir)),
                "size_kb":  round(stat.st_size / 1024, 1),
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return {"files": files}


@app.get("/api/logs/tail")
async def tail_log_file(path: str, lines: int = 200):
    """특정 로그 파일의 마지막 N줄 조회"""
    log_dir = Path(__file__).parent.parent / "logs"
    target  = (log_dir / path).resolve()

    # 디렉토리 탈출 방지
    if not str(target).startswith(str(log_dir.resolve())):
        return JSONResponse(status_code=403, content={"error": "접근 거부"})
    if not target.exists():
        return JSONResponse(status_code=404, content={"error": "파일 없음"})

    try:
        with open(target, encoding="utf-8", errors="replace") as f:
            all_lines = f.readlines()
        tail = [l.rstrip() for l in all_lines[-lines:]]
        return {"path": path, "lines": tail, "total": len(all_lines)}
    except Exception as e:
        return _server_error(e, "/api/logs/tail")


# ── 미국주식 ────────────────────────────────────────────────────
#
# 국내 화면과 표를 나눠 둔 이유는 db_info 의 미국주식 절에 적어 뒀다 —
# 키에 거래소코드가 들어가고, 통화가 다르고, 가격에 소수점이 있다.
# 그래서 여기서도 원화 정수 서식(`int(...)`)을 쓰지 않는다. 쓰면 센트가 잘린다.

def _us_num(v):
    """Decimal/None 을 화면이 쓸 수 있는 float 로. 0 으로 채우지 않는다 —
    없는 값을 0 으로 만들면 화면이 '값이 0' 이라고 거짓말한다."""
    return float(v) if v is not None else None


@app.get("/api/us/summary")
async def api_us_summary():
    """미국주식 수집 현황 (종목 수·행 수·기간·거래소별)."""
    try:
        from db_utils.db_info import (
            SELECT_US_SUMMARY, SELECT_US_SUMMARY_BY_EXCHANGE, US_EXCHANGES,
        )
        with engine.connect() as conn:
            row = conn.execute(text(SELECT_US_SUMMARY)).mappings().one()
            by_ex = [dict(r) for r in
                     conn.execute(text(SELECT_US_SUMMARY_BY_EXCHANGE)).mappings().all()]
        out = dict(row)
        for k in ("first_date", "last_date"):
            out[k] = out[k].isoformat() if out[k] else None
        for e in by_ex:
            e["common_active"] = int(e["common_active"] or 0)
            e["name"] = US_EXCHANGES.get(e["exchange_code"], {}).get("name", e["exchange_code"])
        out["by_exchange"] = by_ex
        return out
    except Exception as e:
        return _server_error(e, "/api/us/summary")


@app.get("/api/us/stocks")
async def api_us_stocks(q: str = "", exchange: str = "", active_only: bool = True,
                        limit: int = 50):
    """종목 검색. 심볼과 영문명 둘 다 본다 — 심볼을 외우고 있는 경우가 드물다."""
    try:
        from db_utils.db_info import SELECT_US_STOCK_SEARCH
        limit = max(1, min(int(limit), 500))
        with engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_STOCK_SEARCH), {
                "q":             f"%{q.strip()}%" if q.strip() else None,
                "exchange_code": exchange or None,
                "active_only":   1 if active_only else 0,
                "limit":         limit,
            }).mappings().all()
        out = []
        for r in rows:
            d = dict(r)
            d["last_close"] = _us_num(d.get("last_close"))
            d["last_date"]  = d["last_date"].isoformat() if d.get("last_date") else None
            d["rows_cnt"]   = int(d.get("rows_cnt") or 0)
            out.append(d)
        return {"stocks": out, "count": len(out), "limit": limit,
                "truncated": len(out) >= limit}
    except Exception as e:
        return _server_error(e, "/api/us/stocks")


@app.get("/api/us/prices")
async def api_us_prices(symbol: str, exchange: str = "", days: int = 120):
    """한 종목의 일봉. 최신순으로 돌려준다."""
    try:
        from db_utils.db_info import SELECT_US_SYMBOL_PRICES
        symbol = (symbol or "").strip().upper()
        if not symbol:
            return JSONResponse(status_code=400, content={"error": "symbol 이 필요합니다"})
        days = max(1, min(int(days), 2000))
        with engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_SYMBOL_PRICES), {
                "symbol": symbol, "exchange_code": exchange or None, "limit": days,
            }).mappings().all()
        prices = [{
            "trade_date":  r["trade_date"].isoformat(),
            "open":        _us_num(r["open_price"]),
            "high":        _us_num(r["high_price"]),
            "low":         _us_num(r["low_price"]),
            "close":       _us_num(r["close_price"]),
            "volume":      int(r["volume"]) if r["volume"] is not None else None,
            "amount":      _us_num(r["amount"]),
            "change_rate": _us_num(r["change_rate"]),
        } for r in rows]
        return {"symbol": symbol, "exchange": exchange or None,
                "count": len(prices), "prices": prices}
    except Exception as e:
        return _server_error(e, "/api/us/prices")


@app.get("/api/us/gaps")
async def api_us_gaps(min_rows: int = 0, stale_days: int = 7, limit: int = 100):
    """수집 구멍 — 없는/짧은/끊긴 종목.

    이 화면이 있는 이유: 전략은 이 셋을 **"조건 미달" 과 구분하지 못한다.**
    지표가 252거래일을 요구하므로 이력이 짧으면 NaN 이 되어 조용히 빠진다.
    """
    try:
        from db_utils.db_info import SELECT_US_COLLECTION_GAPS
        limit = max(1, min(int(limit), 2000))
        with engine.connect() as conn:
            rows = conn.execute(text(SELECT_US_COLLECTION_GAPS), {
                "min_rows":     max(0, int(min_rows)),
                "stale_before": date.today() - timedelta(days=max(1, int(stale_days))),
                "limit":        limit,
            }).mappings().all()
        kinds: dict = {}
        out = []
        for r in rows:
            d = dict(r)
            d["last_date"] = d["last_date"].isoformat() if d.get("last_date") else None
            d["rows_cnt"] = int(d.get("rows_cnt") or 0)
            kinds[d["gap_kind"]] = kinds.get(d["gap_kind"], 0) + 1
            out.append(d)
        return {"gaps": out, "count": len(out), "kinds": kinds,
                "min_rows": min_rows, "stale_days": stale_days,
                "truncated": len(out) >= limit}
    except Exception as e:
        return _server_error(e, "/api/us/gaps")


@app.get("/api/us/signals")
async def api_us_signals(target_date: str = "", exchange: str = ""):
    """미국 전략(`us_momentum`)을 그 자리에서 돌려 매수 후보를 낸다.

    DB 조회가 아니라 **스캔**이라 몇 초 걸린다. 국내 `/api/signals` 와 같은 방식이다.
    """
    if not _TRADING_SCRIPTS_AVAILABLE:
        return {"signals": [], "note": "trading_scripts 모듈 미탑재"}
    try:
        from trading_scripts.strategies import REGISTRY
        from db_utils.db_info import US_DAILY_PRICE_TABLE
        if "us_momentum" not in REGISTRY:
            return {"signals": [], "note": "us_momentum 전략이 등록되어 있지 않다"}

        if target_date:
            target = date.fromisoformat(target_date)
        else:
            # 기본은 **수집된 마지막 거래일**. date.today() 를 쓰면 한국 낮에는
            # 미국 장이 아직 안 끝나 늘 0건이 된다.
            with engine.connect() as conn:
                target = conn.execute(
                    text(f"SELECT MAX(trade_date) FROM `{US_DAILY_PRICE_TABLE}`")
                ).scalar()
            if target is None:
                return {"signals": [], "note": "수집된 미국 일봉이 없다"}

        strategy = REGISTRY["us_momentum"](exchange=exchange or None)

        def _scan():
            df = strategy.get_candidates(target)
            if df.empty:
                return [], 0
            total = len(df)
            picks = strategy.select_top(df)
            out = []
            for i, r in picks.iterrows():
                out.append({
                    "rank":         int(i) + 1,
                    "exchange":     r["exchange_code"],
                    "symbol":       r["symbol"],
                    "name":         r.get("english_name") or r.get("korean_name") or "",
                    "close":        round(float(r["close_price"]), 4),
                    "target_price": round(float(r["target_price"]), 4),
                    "stop_price":   round(float(r["stop_price"]), 4),
                    "high_52w_pct": round(float(r["high_52w_ratio"]) * 100, 2),
                    "volume_ratio": round(float(r["volume_ratio"]), 2),
                    "atr_pct":      round(float(r["atr_ratio"]) * 100, 2),
                    "score":        float(r["strategy_score"]),
                    "dollar_volume": float(r["dollar_volume"]),
                })
            return out, total

        signals, total = await asyncio.to_thread(_scan)
        return {
            "target_date":     target.isoformat(),
            "exchange":        exchange or None,
            "candidates_total": total,
            "count":           len(signals),
            "signals":         signals,
            "params": {
                "target_profit_rate": strategy.TARGET_PROFIT_RATE,
                "max_hold_days":      strategy.MAX_HOLD_DAYS,
                "commission_rate":    strategy.COMMISSION_RATE,
            },
        }
    except Exception as e:
        return _server_error(e, "/api/us/signals")


# ── 애플리케이션 로그 (DB 월별 샤드) ────────────────────────────
#
# 파일 로그(`/api/logs/*`)와 **다른 것**이다. 파일은 서버에 ssh 로 들어가야 보이고,
# 컨테이너로 옮긴 뒤로는 uid 충돌로 통째로 사라진 적도 있다. 이쪽은 DB 라
# 화면에서 바로 걸러 볼 수 있다. 둘 다 남긴다 — DB 가 죽으면 파일이 유일한 단서다.

def _app_log_query(params: dict, limit: int, order: str = "logged_at DESC, idx DESC"):
    """샤드를 가로질러 로그를 읽는다. (쿼리 파라미터, 행 목록, 훑은 샤드)

    기간이 걸치는 샤드 중 **실재하는 것만** 고른다. 없는 샤드를 조회하면
    파티션과 달리 그냥 에러이기 때문이다.
    """
    from sqlalchemy import text as _text
    from db_utils.shard_utils import shards_for_range
    from db_utils.db_info import (
        APP_LOG_TABLE_BASE, APP_LOG_COLUMNS, APP_LOG_FILTERS,
    )
    from db_utils.shard_utils import union_select

    since = params["since"]
    until = params["until"]
    tables = shards_for_range(engine, APP_LOG_TABLE_BASE, since, until)
    if not tables:
        return [], []

    where = " AND ".join(
        APP_LOG_FILTERS[k] for k in params if k in APP_LOG_FILTERS and params[k] is not None
    )
    sql = union_select(tables, APP_LOG_COLUMNS, where, order, limit)
    bind = {k: v for k, v in params.items() if k in APP_LOG_FILTERS and v is not None}
    with engine.connect() as conn:
        rows = conn.execute(_text(sql), bind).mappings().all()
    return [dict(r) for r in rows], tables


@app.get("/api/app-logs")
async def get_app_logs(
    hours:     int = 24,
    level:     str = "",
    min_level: str = "",
    log_type:  str = "",
    run_id:    str = "",
    host:      str = "",
    q:         str = "",
    limit:     int = 200,
):
    """DB 에 적재된 애플리케이션 로그 조회 (tb_app_log_YYYYMM).

    Args:
        hours:     최근 몇 시간 (1~720). 날짜 범위를 먼저 좁혀야 LIKE 검색이 감당된다
        level:     정확히 이 레벨만 (INFO/WARNING/…)
        min_level: 이 레벨 **이상**. level 과 같이 주면 level 이 이긴다
        log_type:  로거 이름 (배치명 등)
        run_id:    배치 실행 그룹 ID
        host:      기록한 호스트
        q:         본문 부분 일치
        limit:     최대 행 수 (1~2000)
    """
    try:
        hours = max(1, min(int(hours), 720))
        limit = max(1, min(int(limit), 2000))
        now = datetime.now()
        params = {
            "since": now - timedelta(hours=hours),
            "until": now,
        }
        # level 과 min_level 을 **둘 다** 걸면 서로를 깎아 0건이 되기 쉽다.
        # 정확 지정이 더 좁은 요청이므로 그쪽을 택한다.
        if level:
            params["level"] = level.upper()
        elif min_level:
            params["min_level"] = min_level.upper()
        if log_type:
            params["log_type"] = log_type
        if run_id:
            params["run_id"] = run_id
        if host:
            params["host"] = host
        if q:
            params["q"] = f"%{q}%"

        rows, tables = _app_log_query(params, limit)
        for r in rows:
            if isinstance(r.get("logged_at"), datetime):
                r["logged_at"] = r["logged_at"].isoformat(sep=" ", timespec="milliseconds")
        return {
            "logs":    rows,
            "count":   len(rows),
            "limit":   limit,
            "hours":   hours,
            "shards":  tables,
            # 상한에 걸렸으면 **잘렸다는 사실을 말한다.** 안 그러면 화면이
            # "이게 전부" 로 보이고, 정작 찾던 줄이 잘려 나간 걸 모른다.
            "truncated": len(rows) >= limit,
        }
    except Exception as e:
        return _server_error(e, "/api/app-logs")


def _app_log_facet(col: str, since, until) -> list:
    """한 컬럼의 값별 건수를 **DB 에서** 센다.

    행을 끌어와 파이썬에서 세면 상한에 걸리는 순간 숫자가 조용히 틀려진다 —
    "INFO 100,000건" 이 실제로는 130만 건일 수 있고 화면은 그걸 사실처럼 보여 준다.
    틀린 숫자는 없는 숫자보다 나쁘다.
    """
    from sqlalchemy import text as _text
    from db_utils.shard_utils import shards_for_range
    from db_utils.db_info import APP_LOG_TABLE_BASE, APP_LOG_FACET_COLUMNS, APP_LOG_FACET_SQL

    # 컬럼명이 문자열로 SQL 에 들어가는 자리다. 목록 밖이면 거절한다.
    if col not in APP_LOG_FACET_COLUMNS:
        raise ValueError("집계할 수 없는 컬럼: %r" % col)

    tables = shards_for_range(engine, APP_LOG_TABLE_BASE, since, until)
    if not tables:
        return []
    tmpl = APP_LOG_FACET_SQL.format(col=col)
    where = "WHERE logged_at >= :since AND logged_at <= :until"
    sql = "\nUNION ALL\n".join(tmpl.format(table=t, where=where) for t in tables)
    # 샤드마다 따로 세어지므로 바깥에서 한 번 더 합친다
    sql = ("SELECT k, SUM(n) AS n FROM (\n" + sql +
           "\n) AS _f WHERE k IS NOT NULL GROUP BY k ORDER BY n DESC")
    with engine.connect() as conn:
        rows = conn.execute(_text(sql), {"since": since, "until": until}).all()
    return [[r[0], int(r[1])] for r in rows]


@app.get("/api/app-logs/meta")
async def get_app_logs_meta(hours: int = 24):
    """필터 드롭다운을 채울 값들 + 샤드 현황."""
    try:
        hours = max(1, min(int(hours), 720))
        now = datetime.now()
        since, until = now - timedelta(hours=hours), now

        types  = _app_log_facet("log_type", since, until)
        levels = _app_log_facet("level", since, until)
        hosts  = _app_log_facet("host", since, until)

        from db_utils.shard_utils import shard_stats, shards_for_range
        from db_utils.db_info import APP_LOG_TABLE_BASE
        tables = shards_for_range(engine, APP_LOG_TABLE_BASE, since, until)
        stats = shard_stats(engine, APP_LOG_TABLE_BASE)
        for s in stats:
            s["month"] = s["month"].isoformat() if s.get("month") else None

        return {
            "hours":      hours,
            "log_types":  types,
            "levels":     levels,
            "hosts":      hosts,
            "shards":     stats,
            "total_mb":   round(sum((s["mb"] or 0) for s in stats), 1),
            "scanned":    tables,
        }
    except Exception as e:
        return _server_error(e, "/api/app-logs/meta")


# ── 백테스트 ──────────────────────────────────────────────────

_bt_lock    = threading.Lock()
_bt_state: dict = {
    "running": False, "progress": 0, "total": 0,
    "message": "대기 중", "started_at": None,
}
_bt_results: Optional[dict] = None


def _calc_bt_summary(trades: list) -> dict:
    if not trades:
        return {}
    total     = len(trades)
    wins      = sum(1 for t in trades if t.get("net_pnl", 0) > 0)
    pnl_rates = [t.get("pnl_rate", 0) for t in trades]
    net_pnls  = [t.get("net_pnl", 0) for t in trades]

    cum = peak = max_dd = 0.0
    for p in net_pnls:
        cum += p
        if cum > peak:
            peak = cum
        dd = cum - peak
        if dd < max_dd:
            max_dd = dd

    exit_types: dict = {}
    for t in trades:
        et = t.get("exit_type", "UNKNOWN")
        exit_types[et] = exit_types.get(et, 0) + 1

    return {
        "total_trades":    total,
        "wins":            wins,
        "losses":          total - wins,
        "win_rate":        round(wins / total * 100, 1),
        "avg_pnl_rate":    round(sum(pnl_rates) / total, 2),
        "total_pnl":       round(sum(net_pnls), 0),
        "max_profit_rate": round(max(pnl_rates), 2),
        "max_loss_rate":   round(min(pnl_rates), 2),
        "max_drawdown":    round(max_dd, 0),
        "exit_types":      exit_types,
    }


def _calc_equity_curve(trades: list) -> list:
    by_date: dict = {}
    for t in trades:
        d = str(t.get("sell_date", ""))
        if d:
            by_date[d] = by_date.get(d, 0.0) + t.get("net_pnl", 0.0)
    cum = 0.0
    curve = []
    for d in sorted(by_date):
        cum += by_date[d]
        curve.append({"date": d, "daily_pnl": round(by_date[d], 0), "cumulative": round(cum, 0)})
    return curve


@app.get("/backtest", response_class=HTMLResponse)
async def backtest_page(request: Request):
    return templates.TemplateResponse(request=request, name="backtest.html")


@app.get("/api/backtest/strategies")
async def api_backtest_strategies():
    """사용 가능한 전략 목록 조회"""
    if not _TRADING_SCRIPTS_AVAILABLE:
        return {"strategies": [], "note": "trading_scripts 모듈 미탑재"}
    from trading_scripts.strategies import REGISTRY
    return {
        "strategies": [
            {
                "id":                  cls.STRATEGY_ID,
                "name":                cls.STRATEGY_NAME,
                "market":              getattr(cls, "MARKET", "KR"),
                "target_profit_rate":  cls.TARGET_PROFIT_RATE,
                "stop_loss_rate":      cls.STOP_LOSS_RATE,
                "target_count":        cls.TARGET_COUNT,
            }
            for cls in REGISTRY.values()
        ]
    }


@app.post("/api/backtest/run")
async def api_run_backtest(
    start_date: str,
    end_date:   str,
    strategy:   str  = "scoring",
    dry_run:    bool = True,
):
    """백테스트 실행 (백그라운드 스레드)"""
    global _bt_results
    if not _TRADING_SCRIPTS_AVAILABLE:
        return {"status": "unavailable", "message": "trading_scripts 모듈 미탑재"}
    with _bt_lock:
        if _bt_state["running"]:
            return {"status": "already_running", "message": "백테스트가 이미 실행 중입니다"}

    from trading_scripts.strategies import REGISTRY
    if strategy not in REGISTRY:
        return {"status": "error", "message": f"알 수 없는 전략: {strategy}"}

    # 이 화면의 엔진(backtest_engine)은 **국내 전용**이다. 미국 전략을 넘기면
    # `short_code` 가 없어 깨지거나, 더 나쁘게는 엉뚱한 숫자를 그럴듯하게 낸다.
    # 조용히 틀린 답을 주느니 여기서 분명히 거절한다.
    _market = getattr(REGISTRY[strategy], "MARKET", "KR")
    if _market != "KR":
        return {"status": "error", "message":
                f"[{strategy}] 은 {_market} 시장 전략이라 이 화면의 백테스트 엔진"
                f"(국내 일봉·1일 보유 고정)으로는 잴 수 없습니다. "
                f"전략 파일의 자체 백테스트를 쓰세요: "
                f"python trading_scripts/strategies/{strategy}_strategy.py "
                f"--backtest --start YYYY-MM-DD"}

    logger.info(f"[BT] 백테스트 시작: strategy={strategy}  {start_date} ~ {end_date}  dry_run={dry_run}")

    _bt_t0 = datetime.now()

    def _run():
        global _bt_results
        with _bt_lock:
            _bt_state.update(
                running=True, progress=0, total=0,
                message=f"[{strategy}] {start_date} ~ {end_date} 실행 중...",
                started_at=datetime.now().isoformat(),
            )
        try:
            from trading_scripts.backtest_engine import BacktestEngine
            from trading_scripts.strategies import REGISTRY as _REG
            from datetime import date as _date

            st     = _REG[strategy]()
            engine_ = BacktestEngine(st)

            def _report(done: int, total: int, cur_date):
                """진행 상황을 화면이 볼 수 있는 곳에 적는다.

                이게 없으면 /api/backtest/status 의 progress 가 0 에 멈춰 있다가
                끝날 때 100 으로 점프한다 — 300영업일이면 7분쯤 걸리는데 그동안
                화면에서는 멈춘 것과 구분이 안 된다.
                """
                with _bt_lock:
                    _bt_state.update(
                        progress=int(done / total * 100) if total else 0,
                        total=total,
                        message=f"[{strategy}] {cur_date} 처리 중 ({done}/{total})",
                    )

            trades = engine_.run(
                _date.fromisoformat(start_date),
                _date.fromisoformat(end_date),
                dry_run=dry_run,
                on_progress=_report,
            )
            summary = _calc_bt_summary(trades)
            equity  = _calc_equity_curve(trades)
            _bt_results = {
                "strategy_id":   strategy,
                "strategy_name": st.STRATEGY_NAME,
                "target_count":  st.TARGET_COUNT,
                "start_date":    start_date,
                "end_date":      end_date,
                "dry_run":       dry_run,
                "summary":       summary,
                "trades":        trades,
                "equity_curve":  equity,
                "completed_at":  datetime.now().isoformat(),
            }
            _save_bt_run(strategy, st, start_date, end_date, dry_run, summary, _bt_t0)
            with _bt_lock:
                _bt_state.update(
                    running=False, progress=100,
                    message=f"완료 — {summary.get('total_trades', 0)}건 처리",
                )
            logger.info(f"[BT] 완료: {summary.get('total_trades', 0)}건")
        except Exception as e:
            logger.error(f"[BT] 오류: {e}", exc_info=True)
            with _bt_lock:
                _bt_state.update(running=False, message=f"오류: {e}")

    threading.Thread(target=_run, daemon=True, name="backtest").start()
    return {"status": "started", "strategy": strategy, "start_date": start_date, "end_date": end_date}


@app.get("/api/backtest/status")
async def api_backtest_status():
    with _bt_lock:
        return dict(_bt_state)


def _save_bt_run(strategy_id, st, start_date, end_date, dry_run, summary, started_at):
    """백테스트 **요약 한 줄**을 남긴다.

    거래 내역은 dry_run=False 일 때만 저장되는데 화면에서 돌리면 기본이 dry_run=True 라,
    재시작하면 결과가 통째로 사라지고 전략끼리 비교할 수도 없었다.
    요약은 가벼우니 dry_run 이든 아니든 항상 남긴다. 실패해도 백테스트는 성공으로 둔다.
    """
    try:
        cfg = getattr(st, "_config", None)
        with engine.begin() as conn:
            conn.execute(text(INSERT_BACKTEST_RUN), {
                "strategy_id":   strategy_id,
                "strategy_name": getattr(st, "STRATEGY_NAME", strategy_id),
                "start_date":    start_date,
                "end_date":      end_date,
                "dry_run":       1 if dry_run else 0,
                "total_trades":  summary.get("total_trades"),
                "win_rate":      summary.get("win_rate"),
                "avg_pnl_rate":  summary.get("avg_pnl_rate"),
                "total_pnl":     summary.get("total_pnl"),
                "max_drawdown":  summary.get("max_drawdown"),
                "config_json":   json.dumps(cfg, ensure_ascii=False) if cfg else None,
                "elapsed_sec":   round((datetime.now() - started_at).total_seconds(), 2),
                "created_at":    datetime.now(),
            })
        logger.info(f"[BT] 실행 요약 저장: {strategy_id} {start_date}~{end_date}")
    except Exception as e:
        logger.warning(f"[BT] 실행 요약 저장 실패(백테스트 자체는 성공): {e}")


@app.get("/api/backtest/runs")
async def api_backtest_runs(limit: int = Query(20, ge=1, le=200)):
    """지난 백테스트 실행 요약 — 전략끼리 비교하려고 둔다."""
    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_BACKTEST_RUNS), {"limit": limit})
            keys = list(result.keys())
            return [_fmt_row(dict(zip(keys, r))) for r in result.fetchall()]
    try:
        return {"runs": await asyncio.to_thread(_do)}
    except Exception as e:
        return _server_error(e, "/api/backtest/runs")


@app.get("/api/backtest/results")
async def api_backtest_results():
    if _bt_results is None:
        return {"results": None}
    trades_serial = [
        {k: str(v) if hasattr(v, "isoformat") else v for k, v in t.items()}
        for t in _bt_results.get("trades", [])
    ]
    return {"results": {**_bt_results, "trades": trades_serial}}


@app.get("/api/backtest/history")
async def api_backtest_history(start_date: str, end_date: str):
    """DB에 저장된 시뮬레이션 거래 이력 조회 (dry_run=False 시 저장됨)"""
    try:
        with engine.connect() as conn:
            result = conn.execute(
                text("""
                    SELECT trade_date, short_code, side, quantity,
                           price, realized_pnl, commission, tax, created_at
                    FROM tb_simulation_trades
                    WHERE trade_date BETWEEN :start_date AND :end_date
                    ORDER BY trade_date ASC
                """),
                {"start_date": start_date, "end_date": end_date},
            )
            rows = [dict(zip(result.keys(), r)) for r in result.fetchall()]
        return {"trades": rows, "count": len(rows)}
    except Exception as e:
        logger.error(f"[BT] 이력 조회 오류: {e}")
        return {"error": str(e), "trades": []}


# ── 전략 빌더 ────────────────────────────────────────────────────

@app.get("/strategy-builder", response_class=HTMLResponse)
async def strategy_builder_page(request: Request):
    return templates.TemplateResponse(request=request, name="strategy_builder.html")


@app.get("/api/strategy-builder/catalog")
async def api_sb_catalog():
    """조건 카탈로그 조회 (UI 렌더링용)"""
    if not _TRADING_SCRIPTS_AVAILABLE:
        return {"categories": [], "conditions": [], "note": "trading_scripts 모듈 미탑재"}
    from trading_scripts.strategies.condition_catalog import get_catalog_serializable, CATEGORIES
    return {"categories": CATEGORIES, "conditions": get_catalog_serializable()}


@app.post("/api/strategy-builder/preview")
async def api_sb_preview(request: Request):
    """현재 설정으로 오늘(또는 최근 영업일) 후보 종목 미리보기"""
    body = await request.json()
    config      = body.get("config", {})
    target_date_str = body.get("target_date")

    # 날짜 결정: 파라미터 > 최근 지표일
    if target_date_str:
        target_date = date.fromisoformat(target_date_str)
    else:
        try:
            with engine.connect() as conn:
                row = conn.execute(text(SELECT_LATEST_INDICATOR_DATE)).fetchone()
                target_date = row[0] if row and row[0] else date.today()
        except Exception:
            target_date = date.today()

    if not _TRADING_SCRIPTS_AVAILABLE:
        return JSONResponse(status_code=503, content={
            "error": "trading_scripts 모듈 미탑재 — 미리보기 불가"})
    try:
        from trading_scripts.strategies.custom_strategy import CustomStrategy
        strat = CustomStrategy("__preview__", config)
        df    = strat.get_candidates(target_date)
        if df.empty:
            return {"date": str(target_date), "count": 0, "candidates": []}
        selected = strat.select_top(df)
        cols = [
            'short_code', 'korean_name', 'market', 'close_price',
            'trading_value_rank', 'volume_ratio', 'rsi_14',
            'complex_signal', 'strategy_score',
        ]
        records = []
        for _, row in selected.iterrows():
            rec = {}
            for c in cols:
                v = row.get(c)
                rec[c] = float(v) if hasattr(v, '__float__') and v is not None else (str(v) if v is not None else None)
            records.append(rec)
        return {"date": str(target_date), "count": len(records), "candidates": records}
    except Exception as e:
        return _server_error(e, "SB")


@app.post("/api/strategy-builder/save")
async def api_sb_save(request: Request):
    """전략 설정 저장 (신규 또는 덮어쓰기)"""
    body = await request.json()
    strategy_id   = body.get("strategy_id") or f"custom_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    strategy_name = body.get("strategy_name", "커스텀 전략")
    description   = body.get("description", "")
    config        = body.get("config", {})

    # DB 저장 데이터
    config_for_db = {
        "conditions": config.get("conditions", []),
        # 시장 제한(ALL/KOSPI/KOSDAQ)은 DB 칼럼이 없어 config_json 안에 같이 둔다.
        # 빼먹으면 저장은 되는데 다시 불러올 때 조용히 ALL 로 돌아간다.
        "market":     str(config.get("market", "ALL")).upper(),
        # 거래대금 절대액 하한(억원). 순위 기반 필터는 모집단이 바뀌면
        # 뜻이 달라지므로, 절대액을 함께 둘 수 있게 한다.
        "tr_value_min_eok": float(config.get("tr_value_min_eok", 0) or 0),
    }
    try:
        with engine.begin() as conn:
            conn.execute(text(INSERT_STRATEGY_CONFIG), {
                "strategy_id":        strategy_id,
                "strategy_name":      strategy_name,
                "description":        description,
                "config_json":        json.dumps(config_for_db, ensure_ascii=False),
                "target_profit_rate": float(config.get("target_profit_rate", 0.05)),
                "stop_loss_rate":     float(config.get("stop_loss_rate", -0.02)),
                "target_count":       int(config.get("target_count", 5)),
                "min_score":          float(config.get("min_score", 3.0)),
                "tr_rank_limit":      int(config.get("tr_rank_limit", 100)),
            })

        # REGISTRY 등록 (trading_scripts 있을 때만)
        if _TRADING_SCRIPTS_AVAILABLE:
            from trading_scripts.strategies import REGISTRY
            from trading_scripts.strategies.custom_strategy import make_custom_strategy_class
            full_config = {**config_for_db,
                           "strategy_name":      strategy_name,
                           "target_profit_rate": float(config.get("target_profit_rate", 0.05)),
                           "stop_loss_rate":     float(config.get("stop_loss_rate", -0.02)),
                           "target_count":       int(config.get("target_count", 5)),
                           "min_score":          float(config.get("min_score", 3.0)),
                           "tr_rank_limit":      int(config.get("tr_rank_limit", 100))}
            REGISTRY[strategy_id] = make_custom_strategy_class(strategy_id, full_config)
        logger.info(f"[SB] 전략 저장: {strategy_id} ({strategy_name})")
        return {"status": "saved", "strategy_id": strategy_id}
    except Exception as e:
        return _server_error(e, "SB")


@app.get("/api/strategy-builder/list")
async def api_sb_list():
    """저장된 커스텀 전략 목록 조회"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_ALL_STRATEGY_CONFIGS))
            rows = [dict(zip(result.keys(), r)) for r in result.fetchall()]
        strategies = []
        for row in rows:
            cfg = json.loads(row['config_json']) if isinstance(row['config_json'], str) else row['config_json']
            conds = cfg.get('conditions', [])
            strategies.append({
                "strategy_id":        row['strategy_id'],
                "strategy_name":      row['strategy_name'],
                "description":        row.get('description', ''),
                "target_profit_rate": float(row['target_profit_rate']),
                "stop_loss_rate":     float(row['stop_loss_rate']),
                "target_count":       int(row['target_count']),
                "min_score":          float(row['min_score']),
                "tr_rank_limit":      int(row['tr_rank_limit']),
                "market":             str(cfg.get('market', 'ALL')).upper(),
                "tr_value_min_eok":   float(cfg.get('tr_value_min_eok', 0) or 0),
                "condition_count":    len([c for c in conds if c.get('enabled', True)]),
                "created_at":         str(row['created_at']),
                "updated_at":         str(row['updated_at']),
            })
        return {"strategies": strategies}
    except Exception as e:
        logger.error(f"[SB] 목록 조회 오류: {e}")
        return {"strategies": [], "error": str(e)}


@app.get("/api/strategy-builder/config/{strategy_id}")
async def api_sb_get_config(strategy_id: str):
    """저장된 커스텀 전략 설정 단건 조회"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STRATEGY_CONFIG_BY_ID), {"strategy_id": strategy_id})
            keys = result.keys()
            raw  = result.fetchone()
        if not raw:
            return JSONResponse(status_code=404, content={"error": "전략을 찾을 수 없습니다"})
        row = dict(zip(keys, raw))
        cfg = json.loads(row['config_json']) if isinstance(row['config_json'], str) else row['config_json']
        return {
            "strategy_id": row['strategy_id'],
            "config": {
                "strategy_name":      row['strategy_name'],
                "description":        row.get('description', ''),
                "target_profit_rate": float(row['target_profit_rate']),
                "stop_loss_rate":     float(row['stop_loss_rate']),
                "target_count":       int(row['target_count']),
                "min_score":          float(row['min_score']),
                "tr_rank_limit":      int(row['tr_rank_limit']),
                # market 은 DB 칼럼이 아니라 config_json 안에 있다. 여기서 안 꺼내면
                # 화면이 되읽을 때 값이 사라져 저장할 때마다 ALL 로 초기화된다.
                "market":             str(cfg.get('market', 'ALL')).upper(),
                "tr_value_min_eok":   float(cfg.get('tr_value_min_eok', 0) or 0),
                "conditions":         cfg.get('conditions', []),
            },
        }
    except Exception as e:
        return _server_error(e, "SB")


@app.delete("/api/strategy-builder/{strategy_id}")
async def api_sb_delete(strategy_id: str):
    """커스텀 전략 삭제 (소프트 삭제)"""
    try:
        with engine.begin() as conn:
            conn.execute(text(DELETE_STRATEGY_CONFIG), {"strategy_id": strategy_id})
        if _TRADING_SCRIPTS_AVAILABLE:
            from trading_scripts.strategies import REGISTRY
            REGISTRY.pop(strategy_id, None)
        logger.info(f"[SB] 전략 삭제: {strategy_id}")
        return {"status": "deleted", "strategy_id": strategy_id}
    except Exception as e:
        return _server_error(e, "SB")


# ── 차트 페이지 ──────────────────────────────────────────────────

@app.get("/chart", response_class=HTMLResponse)
async def chart_page(request: Request):
    return templates.TemplateResponse(request=request, name="chart.html")


@app.get("/api/chart/search")
async def api_chart_search(q: str = ""):
    """종목 검색 (이름 or 코드)"""
    if not q or len(q) < 1:
        return {"results": []}

    def _do_search():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STOCK_SEARCH), {
                "q":      f"%{q}%",
                "raw":    q,        # 정확히 일치하는 것을 맨 앞에
                "prefix": f"{q}%",  # 그 다음이 '이걸로 시작하는' 것
            })
            return [dict(zip(result.keys(), r)) for r in result.fetchall()]

    try:
        rows = await asyncio.to_thread(_do_search)
        return {"results": rows}
    except Exception as e:
        logger.error(f"[Chart] 검색 오류: {e}")
        return {"results": [], "error": str(e)}


def _val(v):
    if v is None:
        return None
    try:
        f = float(v)
        return None if (f != f) else f   # NaN check
    except (TypeError, ValueError):
        return str(v)


@app.get("/api/chart/data/{short_code}")
async def api_chart_data(short_code: str, start: str = "", end: str = ""):
    """종목 차트 데이터 (OHLCV + 기술적 지표)"""
    from datetime import timedelta
    if not end:
        end = date.today().isoformat()
    if not start:
        start = (date.today() - timedelta(days=365)).isoformat()

    def _do_query():
        with engine.connect() as conn:
            info_res = conn.execute(text(SELECT_CHART_STOCK_INFO), {"short_code": short_code})
            info_row = info_res.fetchone()
            stock = {"short_code": short_code, "korean_name": None, "market": None}
            if info_row:
                stock["korean_name"] = info_row[0]
                stock["market"]      = info_row[1]

            data_res = conn.execute(text(SELECT_CHART_DATA), {
                "short_code": short_code,
                "start_date": start,
                "end_date":   end,
            })
            keys = list(data_res.keys())
            rows = data_res.fetchall()

            # 기간 내 데이터 없을 때 전체 가용 범위 조회 (진단용)
            avail_min = avail_max = None
            if not rows:
                avail_res = conn.execute(
                    text(SELECT_LAST_COLLECT_SHORT_CODE),
                    {"short_code": short_code},
                )
                avail_row = avail_res.fetchone()
                if avail_row and avail_row[1]:
                    avail_max = str(avail_row[1])
                    # 최솟값도 조회
                    min_res = conn.execute(
                        text(f"SELECT MIN(stck_bsop_date) FROM daily_stock_prices WHERE short_code = :sc"),
                        {"sc": short_code},
                    )
                    min_row = min_res.fetchone()
                    if min_row and min_row[0]:
                        avail_min = str(min_row[0])

        records = []
        for r in rows:
            d = dict(zip(keys, r))
            rec = {"date": str(d["stck_bsop_date"])}
            for k, v in d.items():
                if k != "stck_bsop_date":
                    rec[k] = _val(v)
            records.append(rec)

        return stock, records, avail_min, avail_max

    try:
        stock, records, avail_min, avail_max = await asyncio.to_thread(_do_query)
        resp = {"stock": stock, "data": records, "count": len(records)}
        if not records:
            resp["avail_min"] = avail_min
            resp["avail_max"] = avail_max
        return resp
    except Exception as e:
        return _server_error(e, "Chart")


# ── 성과 분석 페이지 ──────────────────────────────────────────────

@app.get("/analytics", response_class=HTMLResponse)
async def analytics_page(request: Request):
    return templates.TemplateResponse(request=request, name="analytics.html")


@app.get("/api/analytics/data")
async def api_analytics_data(period: int = 90):
    """성과 분석 데이터 (기간: 일수)"""
    from datetime import timedelta
    end_dt   = date.today()
    start_dt = end_dt - timedelta(days=period)
    start, end = start_dt.isoformat(), end_dt.isoformat()

    def _query():
        with engine.connect() as conn:
            params = {"start_date": start, "end_date": end}

            def _rows(q, p=None):
                r = conn.execute(text(q), p or params)
                ks = list(r.keys())
                return [dict(zip(ks, row)) for row in r.fetchall()]

            summary_row = conn.execute(text(SELECT_ANALYTICS_SUMMARY), params).fetchone()
            summary = {}
            if summary_row:
                summary = dict(zip(
                    ["total_trades","win_count","loss_count","total_pnl",
                     "avg_pct","best_pct","worst_pct","avg_win_pct","avg_loss_pct"],
                    summary_row
                ))

            daily    = _rows(SELECT_ANALYTICS_DAILY)
            by_reason= _rows(SELECT_ANALYTICS_BY_REASON)
            monthly  = _rows(SELECT_ANALYTICS_MONTHLY)
            top      = _rows(SELECT_ANALYTICS_TOP_STOCKS)

        # 누적 손익 계산
        cumulative, cum = [], 0
        for d in daily:
            cum += float(d["daily_pnl"] or 0)
            cumulative.append({"date": str(d["trade_date"]), "cum_pnl": round(cum, 2),
                               "daily_pnl": float(d["daily_pnl"] or 0),
                               "trade_count": d["trade_count"], "win_count": d["win_count"]})

        def _fmt(row):
            return {k: (float(v) if isinstance(v, __import__('decimal').Decimal) else
                        str(v)  if hasattr(v, 'isoformat') else v)
                    for k, v in row.items()}

        return {
            "summary":    {k: (float(v) if isinstance(v, __import__('decimal').Decimal) else v)
                           for k, v in summary.items()},
            "daily":      cumulative,
            "by_reason":  [_fmt(r) for r in by_reason],
            "monthly":    [_fmt(r) for r in monthly],
            "top_stocks": [_fmt(r) for r in top],
            "period":     {"start": start, "end": end},
        }

    try:
        return await asyncio.to_thread(_query)
    except Exception as e:
        return _server_error(e, "Analytics")


# ── 스크리너 페이지 ───────────────────────────────────────────────

@app.get("/screener", response_class=HTMLResponse)
async def screener_page(request: Request):
    return templates.TemplateResponse(request=request, name="screener.html")


@app.get("/api/screener/latest-date")
async def api_screener_latest_date():
    def _q():
        with engine.connect() as conn:
            row = conn.execute(text(SELECT_SCREENER_LATEST_DATE)).fetchone()
            return str(row[0]) if row and row[0] else None
    try:
        d = await asyncio.to_thread(_q)
        return {"latest_date": d}
    except Exception as e:
        return {"latest_date": None, "error": str(e)}


@app.get("/api/screener/scan")
async def api_screener_scan(
    base_date: str = "",
    market:    str = "ALL",
    rsi_min:   Optional[float] = None,
    rsi_max:   Optional[float] = None,
    score_min: Optional[int]   = None,
    signal:    str = "ALL",
):
    """기술적 지표 조건으로 종목 필터링"""
    if not base_date:
        def _get_date():
            with engine.connect() as conn:
                row = conn.execute(text(SELECT_SCREENER_LATEST_DATE)).fetchone()
                return str(row[0]) if row and row[0] else date.today().isoformat()
        base_date = await asyncio.to_thread(_get_date)

    def _scan():
        with engine.connect() as conn:
            rows = conn.execute(text(SELECT_SCREENER), {
                "base_date": base_date,
                "market":    market,
                "rsi_min":   rsi_min,
                "rsi_max":   rsi_max,
                "score_min": score_min,
                "signal":    signal,
            }).fetchall()
            keys = ["short_code","korean_name","market","close_price","change_rate",
                    "rsi_14","macd_line","macd_signal","macd_histogram",
                    "bb_position","sma_20","sma_60","stoch_k","stoch_d",
                    "complex_signal","score"]
            import decimal
            def _v(v):
                if v is None: return None
                if isinstance(v, decimal.Decimal): return float(v)
                return v
            return [dict(zip(keys, [_v(c) for c in r])) for r in rows]

    try:
        results = await asyncio.to_thread(_scan)
        return {"data": results, "count": len(results), "base_date": base_date}
    except Exception as e:
        return _server_error(e, "Screener")


# ── 매매내역 페이지 (tb_trade_history) ────────────────────────────

@app.get("/trade-history", response_class=HTMLResponse)
async def trade_history_page(request: Request):
    return templates.TemplateResponse(request=request, name="trade_history.html")


def _fmt_row(row: dict) -> dict:
    """Decimal / date 직렬화"""
    import decimal
    out = {}
    for k, v in row.items():
        if v is None:
            out[k] = None
        elif isinstance(v, decimal.Decimal):
            out[k] = float(v)
        elif hasattr(v, "isoformat"):
            out[k] = str(v)
        else:
            out[k] = v
    return out


@app.get("/api/trade-history/holdings")
async def api_th_holdings(mode: str = "LIVE"):
    """보유 중 종목 조회"""
    def _q():
        with engine.connect() as conn:
            rows = conn.execute(text(SELECT_HOLDING_TRADES), {"trade_mode": mode}).fetchall()
            keys = list(conn.execute(text(SELECT_HOLDING_TRADES), {"trade_mode": mode}).keys())
            return [dict(zip(keys, r)) for r in rows]

    try:
        def _do():
            with engine.connect() as conn:
                result = conn.execute(text(SELECT_HOLDING_TRADES), {"trade_mode": mode})
                keys = list(result.keys())
                return [_fmt_row(dict(zip(keys, r))) for r in result.fetchall()]
        rows = await asyncio.to_thread(_do)
        return {"holdings": rows, "count": len(rows)}
    except Exception as e:
        return _server_error(e, "TradeHistory")


@app.get("/api/trade-history/today")
async def api_th_today(mode: str = "LIVE"):
    """오늘 매매내역"""
    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_TODAY_TRADES), {
                "trade_date": date.today(),
                "trade_mode": mode,
            })
            keys = list(result.keys())
            return [_fmt_row(dict(zip(keys, r))) for r in result.fetchall()]
    try:
        rows = await asyncio.to_thread(_do)
        return {"trades": rows, "count": len(rows), "date": str(date.today())}
    except Exception as e:
        return _server_error(e, "TradeHistory")


@app.get("/api/trade-history/list")
async def api_th_list(
    from_date: str = "",
    to_date:   str = "",
    mode:      str = "LIVE",
    status:    str = "",
    limit:     int = Query(200, ge=1, le=1000, description="최대 반환 건수"),
    offset:    int = Query(0, ge=0, description="건너뛸 건수"),
):
    """기간별 매매내역 리스트"""
    from datetime import timedelta
    if not to_date:
        to_date = date.today().isoformat()
    if not from_date:
        from_date = (date.today() - timedelta(days=90)).isoformat()

    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_TRADE_HISTORY_LIST), {
                "trade_mode": mode,
                "from_date":  from_date or None,
                "to_date":    to_date or None,
                "status":     status or None,
                "limit":      limit,
                "offset":     offset,
            })
            keys = list(result.keys())
            return [_fmt_row(dict(zip(keys, r))) for r in result.fetchall()]
    try:
        rows = await asyncio.to_thread(_do)
        return {"trades": rows, "count": len(rows), "from_date": from_date, "to_date": to_date}
    except Exception as e:
        return _server_error(e, "TradeHistory")


@app.get("/api/trade-history/summary")
async def api_th_summary(
    from_date: str = "",
    to_date:   str = "",
    mode:      str = "LIVE",
):
    """기간별 손익 요약"""
    from datetime import timedelta
    if not to_date:
        to_date = date.today().isoformat()
    if not from_date:
        from_date = (date.today() - timedelta(days=90)).isoformat()

    def _do():
        with engine.connect() as conn:
            row = conn.execute(text(SELECT_TRADE_PNL_SUMMARY), {
                "trade_mode": mode,
                "from_date":  from_date,
                "to_date":    to_date,
            }).fetchone()
            if not row:
                return {}
            keys = ["total_trades","win_count","lose_count","total_net_pnl",
                    "avg_net_pnl","max_profit","max_loss","avg_pnl_pct",
                    "avg_holding_days","win_rate_pct"]
            return _fmt_row(dict(zip(keys, row)))
    try:
        summary = await asyncio.to_thread(_do)
        return {"summary": summary, "from_date": from_date, "to_date": to_date}
    except Exception as e:
        return _server_error(e, "TradeHistory")


@app.get("/api/trade-history/by-stock")
async def api_th_by_stock(
    from_date: str = "",
    to_date:   str = "",
    mode:      str = "LIVE",
):
    """종목별 손익 요약"""
    from datetime import timedelta
    if not to_date:
        to_date = date.today().isoformat()
    if not from_date:
        from_date = (date.today() - timedelta(days=90)).isoformat()

    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_TRADE_PNL_BY_STOCK), {
                "trade_mode": mode,
                "from_date":  from_date,
                "to_date":    to_date,
            })
            keys = list(result.keys())
            return [_fmt_row(dict(zip(keys, r))) for r in result.fetchall()]
    try:
        rows = await asyncio.to_thread(_do)
        return {"stocks": rows, "count": len(rows)}
    except Exception as e:
        return _server_error(e, "TradeHistory")


# ── WebSocket (실시간 업데이트) ──

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    client_ip = websocket.client.host if websocket.client else "-"
    await manager.connect(websocket)
    logger.info(f"[WS] 클라이언트 연결  ip={client_ip}  총={len(manager._clients)}명")
    try:
        while True:
            await asyncio.sleep(30)  # 30초마다 업데이트

            try:
                pos_resp    = await get_positions()
                status_resp = await get_status()
                await manager.broadcast({
                    "type":      "update",
                    "positions": pos_resp.get("positions", []),
                    "status":    status_resp,
                })
            except Exception:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"[WS] 클라이언트 연결 해제  ip={client_ip}  총={len(manager._clients)}명")


# ── 종목 조회 페이지 ──────────────────────────────────────────────

@app.get("/stocks", response_class=HTMLResponse)
async def stocks_page(request: Request):
    return templates.TemplateResponse(request=request, name="stocks.html")


def _stocks_fmt(row: dict) -> dict:
    import decimal
    out = {}
    for k, v in row.items():
        if v is None:
            out[k] = None
        elif isinstance(v, decimal.Decimal):
            out[k] = float(v)
        elif hasattr(v, "isoformat"):
            out[k] = str(v)
        else:
            out[k] = v
    return out


@app.get("/api/stocks/sectors")
async def api_stocks_sectors():
    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STOCK_SECTORS))
            return [r[0] for r in result.fetchall() if r[0]]
    try:
        sectors = await asyncio.to_thread(_do)
        return {"sectors": sectors}
    except Exception as e:
        logger.error(f"[Stocks] sectors 오류: {e}", exc_info=True)
        return {"sectors": [], "error": str(e)}


@app.get("/api/stocks/list")
async def api_stocks_list(
    q:       str = "",
    market:  str = "ALL",
    sector:  str = "",
    sort_by: str = "trading_value",
    order:   str = "desc",
    # 종목 조회 화면은 **전 종목**(코스피+코스닥 4,608 건)을 한 번에 받아 클라이언트에서
    # 거른다. 상한이 1000 이던 동안 화면은 3000 을 요청했고 매번 422 로 떨어졌다 —
    # 서버 로그에도 화면에도 조용히 남지 않아서, 목록이 비어 보이는 것으로만 드러났다.
    # 실제 건수보다 넉넉히 잡는다. 딱 맞게 잡으면 상장 하나에 마지막 종목이 사라진다.
    limit:   int = Query(200, ge=1, le=10000, description="최대 반환 건수"),
    offset:  int = Query(0, ge=0, description="건너뛸 건수"),
):
    valid_sorts = {"trading_value", "korean_name", "market_cap", "change_rate", "rsi_14"}
    if sort_by not in valid_sorts:
        sort_by = "trading_value"

    def _get_base_date():
        with engine.connect() as conn:
            row = conn.execute(text(SELECT_SCREENER_LATEST_DATE)).fetchone()
            return str(row[0]) if row and row[0] else date.today().isoformat()

    def _do(base_date: str):
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STOCKS_LIST), {
                "base_date": base_date,
                "q":         f"%{q}%" if q else None,
                "market":    market,
                "sector":    sector if sector else None,
            })
            keys = list(result.keys())
            return [_stocks_fmt(dict(zip(keys, r))) for r in result.fetchall()]

    try:
        base_date = await asyncio.to_thread(_get_base_date)
        rows = await asyncio.to_thread(_do, base_date)

        reverse = (order == "desc")
        def _key(r):
            v = r.get(sort_by)
            if v is None:
                return -1e18 if reverse else 1e18
            try:
                return float(v)
            except (TypeError, ValueError):
                return str(v)

        if sort_by == "korean_name":
            rows.sort(key=lambda r: r.get("korean_name") or "", reverse=False)
        else:
            rows.sort(key=_key, reverse=reverse)

        total = len(rows)
        page  = rows[offset: offset + limit]
        return {
            "data":      page,
            "total":     total,
            "offset":    offset,
            "limit":     limit,
            "base_date": base_date,
        }
    except Exception as e:
        return _server_error(e, "Stocks")


@app.get("/api/stocks/{short_code}")
async def api_stock_detail(short_code: str):
    def _do():
        with engine.connect() as conn:
            result = conn.execute(text(SELECT_STOCK_DETAIL), {"short_code": short_code})
            keys = list(result.keys())
            row  = result.fetchone()
            if not row:
                return None
            return _stocks_fmt(dict(zip(keys, row)))
    try:
        detail = await asyncio.to_thread(_do)
        if detail is None:
            return JSONResponse(status_code=404, content={"error": "종목을 찾을 수 없습니다"})
        return {"stock": detail}
    except Exception as e:
        return _server_error(e, "Stocks")


# ── 모의투자 시뮬레이션 페이지 ───────────────────────────────────

@app.get("/paper-trading", response_class=HTMLResponse)
async def paper_trading_page(request: Request):
    return templates.TemplateResponse(request=request, name="paper_trading.html")


@app.get("/api/paper-trade/config-status")
async def api_paper_trade_config_status():
    """KIS 모의투자 계좌 설정 상태 확인"""
    paper_app   = os.environ.get("TEST_APP_KEY", "")
    paper_sec   = os.environ.get("TEST_SECRET_KEY", "")
    paper_acct  = os.environ.get("TEST_ACCOUNT_NUMBER", "")

    # yaml 파일에서 확인
    if not paper_app:
        try:
            import yaml as _yaml
            from pathlib import Path as _Path
            cfg_paths = [
                _Path(os.environ.get("KIS_CONFIG_PATH", "")),
                _Path.home() / "KIS" / "config" / "kis_devlp.yaml",
                _Path(__file__).parent.parent / "kis_devlp.yaml",
            ]
            for p in cfg_paths:
                if p and p.exists():
                    cfg = _yaml.safe_load(p.read_text(encoding="utf-8"))
                    v = cfg.get("paper_app", "")
                    if v and "모의투자" not in v and len(v) > 10:
                        paper_app  = v
                        paper_sec  = cfg.get("paper_sec", "")
                        paper_acct = cfg.get("my_paper_stock", "")
                    break
        except Exception:
            pass

    configured = bool(
        paper_app and len(paper_app) > 10 and "모의투자" not in paper_app
        and paper_acct and "모의투자" not in paper_acct
    )
    return {
        "configured":    configured,
        "has_app_key":   bool(paper_app and len(paper_app) > 10),
        "has_account":   bool(paper_acct and len(paper_acct) >= 8 and "모의투자" not in paper_acct),
        "account_hint":  paper_acct[:4] + "****" if (paper_acct and len(paper_acct) >= 8 and "모의투자" not in paper_acct) else None,
    }


@app.get("/api/paper-trade/latest-date")
async def api_paper_trade_latest_date():
    """시뮬레이션 가능한 최근 영업일 목록 조회 (다음날 데이터가 있는 날짜)"""
    def _do():
        with engine.connect() as conn:
            # 다음날 데이터가 있는 최근 날짜 = 지표 테이블 최근 날짜 바로 전날
            result = conn.execute(text("""
                SELECT DISTINCT stck_bsop_date
                FROM tb_technical_indicators
                ORDER BY stck_bsop_date DESC
                LIMIT 30
            """))
            dates = [str(r[0]) for r in result.fetchall()]
        # 가장 최근 날짜는 다음날이 없을 수 있으므로 두 번째 날짜 기본값
        return dates
    try:
        dates = await asyncio.to_thread(_do)
        # 기본값: 두 번째로 최근 날짜 (다음날 데이터 확보 가능성 높음)
        default = dates[1] if len(dates) > 1 else (dates[0] if dates else None)
        return {"dates": dates, "default": default}
    except Exception as e:
        logger.error(f"[PaperTrade] latest-date 오류: {e}")
        return {"dates": [], "default": None, "error": str(e)}


@app.post("/api/paper-trade/simulate")
async def api_paper_trade_simulate(request: Request):
    """단일 날짜 모의투자 DB 시뮬레이션 (백테스트 엔진 활용)"""
    body       = await request.json()
    target_str = body.get("target_date", "")
    strategy   = body.get("strategy", "scoring")

    if not _TRADING_SCRIPTS_AVAILABLE:
        return JSONResponse(status_code=503, content={"error": "trading_scripts 모듈 미탑재"})

    if not target_str:
        def _get_date():
            with engine.connect() as conn:
                rows = conn.execute(text(
                    "SELECT DISTINCT stck_bsop_date FROM tb_technical_indicators "
                    "ORDER BY stck_bsop_date DESC LIMIT 3"
                )).fetchall()
                return [str(r[0]) for r in rows]
        dates = await asyncio.to_thread(_get_date)
        target_str = dates[1] if len(dates) > 1 else (dates[0] if dates else date.today().isoformat())

    from trading_scripts.strategies import REGISTRY
    if strategy not in REGISTRY:
        return JSONResponse(status_code=400, content={"error": f"알 수 없는 전략: {strategy}"})

    # 백테스트와 같은 이유 — 이 경로도 국내 전용 엔진을 탄다.
    _market = getattr(REGISTRY[strategy], "MARKET", "KR")
    if _market != "KR":
        return JSONResponse(status_code=400, content={
            "error": f"[{strategy}] 은 {_market} 시장 전략입니다. "
                     f"이 화면은 국내 일봉·1일 보유 엔진을 쓰므로 지원하지 않습니다"})

    target_dt = date.fromisoformat(target_str)

    def _run_sim():
        from trading_scripts.backtest_engine import BacktestEngine
        from trading_scripts.strategies import REGISTRY as _REG
        st      = _REG[strategy]()
        bt_eng  = BacktestEngine(st)
        trades  = bt_eng.run(target_dt, target_dt, dry_run=True)

        # 다음 영업일 가격을 trade 별로 추가
        for t in trades:
            nd = bt_eng._get_next_day_price(t["short_code"], t["buy_date"])
            t["next_day"] = {
                "open":  float(nd["open"])  if nd and nd.get("open")  is not None else None,
                "high":  float(nd["high"])  if nd and nd.get("high")  is not None else None,
                "low":   float(nd["low"])   if nd and nd.get("low")   is not None else None,
                "close": float(nd["close"]) if nd and nd.get("close") is not None else None,
            } if nd else None

        # 후보 목록도 별도 조회
        cand_df = st.get_candidates(target_dt)
        sel_df  = st.select_top(cand_df)
        if not sel_df.empty:
            candidates = []
            for _, row in sel_df.iterrows():
                candidates.append({
                    "short_code":        row["short_code"],
                    "korean_name":       row.get("korean_name", ""),
                    "market":            row.get("market", ""),
                    "close_price":       float(row.get("close_price", 0)),
                    "strategy_score":    int(row.get("strategy_score", 0)),
                    "complex_signal":    row.get("complex_signal", ""),
                    "rsi_14":            float(row["rsi_14"]) if row.get("rsi_14") is not None else None,
                    "volume_ratio":      float(row["volume_ratio"]) if row.get("volume_ratio") is not None else None,
                    "trading_value_rank": int(row["trading_value_rank"]) if row.get("trading_value_rank") is not None else None,
                    "target_price":      int(float(row["close_price"]) * (1 + st.TARGET_PROFIT_RATE)),
                    "stop_price":        int(float(row["close_price"]) * (1 + st.STOP_LOSS_RATE)),
                })
        else:
            candidates = []

        # 손익 요약
        total    = len(trades)
        wins     = sum(1 for t in trades if t.get("net_pnl", 0) > 0)
        avg_pnl  = sum(t.get("pnl_rate", 0) for t in trades) / total if total else 0
        total_pnl = sum(t.get("net_pnl", 0) for t in trades)

        # 직렬화
        def _ser(t):
            out = {}
            for k, v in t.items():
                if v is None:
                    out[k] = None
                elif isinstance(v, _decimal.Decimal):
                    out[k] = float(v)
                elif hasattr(v, "isoformat"):
                    out[k] = str(v)
                else:
                    out[k] = v
            return out

        return {
            "target_date": target_str,
            "strategy":    strategy,
            "strategy_name": st.STRATEGY_NAME,
            "target_profit_rate": st.TARGET_PROFIT_RATE,
            "stop_loss_rate":     st.STOP_LOSS_RATE,
            "candidates": candidates,
            "trades":    [_ser(t) for t in trades],
            "summary": {
                "total_trades": total,
                "wins":         wins,
                "losses":       total - wins,
                "win_rate":     round(wins / total * 100, 1) if total else 0,
                "avg_pnl_rate": round(avg_pnl, 2),
                "total_pnl":    round(total_pnl, 0),
            },
        }

    try:
        result = await asyncio.to_thread(_run_sim)
        return result
    except Exception as e:
        return _server_error(e, "PaperTrade")


# ── 배치 관리 페이지 ─────────────────────────────────────────────

@app.get("/batch", response_class=HTMLResponse)
async def batch_page(request: Request):
    return templates.TemplateResponse(request=request, name="batch.html")


@app.get("/api/batch/steps")
async def api_batch_steps():
    """배치 단계 카탈로그 (ALL_STEPS + 설명)"""
    from batch_scripts.run_batch import ALL_STEPS, STEP_DESCRIPTIONS
    return {
        "steps": [
            {"id": s, "description": STEP_DESCRIPTIONS.get(s, "")}
            for s in ALL_STEPS
        ],
        "default_steps": ["download", "daily", "technical"],
    }


@app.post("/api/batch/run")
async def api_batch_run(request: Request):
    """배치 실행 (백그라운드 스레드)"""
    body = await request.json()
    logger.info(f"[Batch] 실행 요청: {body}")
    result = await asyncio.to_thread(batch_manager.trigger_run, body)
    if result["status"] == "already_running":
        return JSONResponse(status_code=409, content=result)
    if result["status"] == "error":
        return JSONResponse(status_code=400, content=result)
    return result


@app.get("/api/data-health")
async def api_data_health(fresh: bool = False):
    """표별 데이터 신선도.

    "배치가 성공했다" 가 아니라 **"데이터가 실제로 최신인가"** 를 본다.
    일봉이 5개월 반 멈춰 있는 동안 배치는 매일 OK 를 냈고, 그걸 볼 화면이 없었다.
    """
    try:
        return await asyncio.to_thread(data_health.get_report, fresh)
    except Exception as e:
        return _server_error(e, "/api/data-health")


@app.get("/api/batch/status")
async def api_batch_status():
    return await asyncio.to_thread(batch_manager.get_status)


@app.get("/api/batch/history")
async def api_batch_history(limit: int = Query(30, ge=1, le=500, description="최대 반환 건수")):
    try:
        rows = await asyncio.to_thread(batch_manager.get_history, limit)
        return {"runs": rows}
    except Exception as e:
        return _server_error(e, "Batch")


@app.get("/api/batch/history/{run_id}")
async def api_batch_history_detail(run_id: str):
    try:
        steps = await asyncio.to_thread(batch_manager.get_run_detail, run_id)
        if not steps:
            # 없는 run_id 도 200 + 빈 목록이었다. 그러면 "실행은 있었는데 단계가
            # 하나도 안 돌았다" 와 "그런 실행 자체가 없다" 를 구분할 수 없다.
            return JSONResponse(status_code=404,
                                content={"error": "해당 배치 실행을 찾을 수 없습니다",
                                         "run_id": run_id})
        return {"run_id": run_id, "steps": steps}
    except Exception as e:
        return _server_error(e, "Batch")


@app.get("/api/batch/cron")
async def api_batch_cron():
    return await asyncio.to_thread(batch_manager.get_cron_schedule)


# ── KIS API 탐색기 ───────────────────────────────────────────────
#
# `kis_api` 패키지가 들고 있는 국내주식·해외주식 236개를 화면에서 그대로 부른다.
# 화면이 아는 것은 카탈로그 하나뿐이라, API 가 늘어도 화면 코드는 그대로다.
#
# **주문(POST)은 기본적으로 막혀 있다.** 켜려면 요청에 confirm=true 를 함께 보내야
# 하고, 그래도 dry_run 이 기본이라 실제로 나가지 않는다. 브라우저에서 실수로
# 한 번 누르는 것과 주문이 체결되는 것 사이에 단계를 둘 셋 끼워 둔 것이다.

try:
    import kis_api as _kis_api
    _KIS_API_AVAILABLE = True
except Exception as _kis_exc:  # pragma: no cover - 패키지 미생성 환경
    _KIS_API_AVAILABLE = False
    _KIS_IMPORT_ERROR = str(_kis_exc)


def _kis_specs() -> dict:
    return _kis_api.SPECS if _KIS_API_AVAILABLE else {}


def _kis_rt_key(spec: dict) -> Optional[str]:
    """실시간 레지스트리 키. 국내·해외에 같은 함수명이 있어 접두사가 붙은 것이 있다."""
    if not spec["ws"] or not _KIS_API_AVAILABLE:
        return None
    registry = _kis_api.realtime.REALTIME
    if spec["method"] in registry:
        return spec["method"]
    prefixed = "%s_%s" % (spec["pkg"], spec["method"])
    return prefixed if prefixed in registry else None


def _kis_summary(spec: dict) -> dict:
    trs = sorted({r["tr"] for r in spec["tr_rules"]} or set(spec["trs"]))
    return {
        "rt_key": _kis_rt_key(spec),
        "key":    spec["key"],
        "name":   spec["name"],
        "group":  spec["group"],
        "method": spec["method"],
        "http":   "WS" if spec["ws"] else spec["http"],
        "path":   spec["path"],
        "ws":     spec["ws"],
        "trs":    trs,
        "sample": "korea/" + spec["sample"],
        "param_count": len([p for p in spec["params"] if p["name"] != "env_dv"]),
        "required_count": len([p for p in spec["params"]
                               if p["required"] and p["name"] != "env_dv"]),
    }


@app.get("/kis", response_class=HTMLResponse)
async def kis_page(request: Request):
    return templates.TemplateResponse(request=request, name="kis.html")


@app.get("/api/kis/catalog")
async def api_kis_catalog():
    """분류별 API 목록. 화면의 좌측 트리가 이걸 그대로 그린다."""
    if not _KIS_API_AVAILABLE:
        return JSONResponse(status_code=503, content={
            "error": "kis_api 패키지 미탑재", "detail": _KIS_IMPORT_ERROR,
            "groups": [], "total": 0})

    groups: dict = {}
    for spec in _kis_specs().values():
        groups.setdefault(spec["group"], []).append(_kis_summary(spec))
    ordered = []
    for name in sorted(groups, key=lambda g: (not g.startswith("[국내주식]"), g)):
        items = sorted(groups[name], key=lambda s: s["name"])
        ordered.append({"group": name, "count": len(items), "apis": items})
    total = sum(g["count"] for g in ordered)
    return {
        "groups": ordered,
        "total": total,
        "rest": sum(1 for s in _kis_specs().values() if not s["ws"]),
        "ws":   sum(1 for s in _kis_specs().values() if s["ws"]),
    }


@app.get("/api/kis/spec/{key}")
async def api_kis_spec(key: str):
    """API 한 개의 파라미터까지. 화면이 이걸로 입력 폼을 만든다."""
    spec = _kis_specs().get(key)
    if spec is None:
        return JSONResponse(status_code=404, content={"error": f"알 수 없는 API: {key}"})
    out = _kis_summary(spec)
    out["params"] = [
        {
            "name":     p["name"],
            "required": p["required"],
            "default":  p["default"] if p["default"] is not None else "",
            "desc":     p["desc"],
            "api_key":  spec["param_keys"].get(p["name"], p["name"].upper()),
        }
        for p in spec["params"] if p["name"] != "env_dv"
    ]
    out["fixed"] = spec["fixed"]
    out["tr_rules"] = spec["tr_rules"]
    return out


@app.post("/api/kis/call")
async def api_kis_call(request: Request):
    """카탈로그의 API 를 실제로 호출한다.

    body: {key, params:{인자명: 값}, env:"paper"|"real", dry_run:bool, confirm:bool}

    파라미터를 `or 기본값` 으로 채우지 않는다. 사용자가 비워 둔 칸은 빈 문자열
    그대로 보낸다 — 조용히 다른 값이 들어가면 무엇을 물었는지 알 수 없게 된다.
    """
    if not _KIS_API_AVAILABLE:
        return JSONResponse(status_code=503, content={"error": "kis_api 패키지 미탑재"})

    body = await request.json()
    key = body.get("key")
    spec = _kis_specs().get(key)
    if spec is None:
        return JSONResponse(status_code=400, content={"error": f"알 수 없는 API: {key}"})
    if spec["ws"]:
        return JSONResponse(status_code=400, content={
            "error": "실시간(WebSocket) API 는 여기서 호출하지 않는다",
            "hint": "구독 프레임은 /api/kis/realtime/frame 으로 확인한다"})

    env = body.get("env") if body.get("env") in ("real", "paper") else "paper"
    dry_run = body.get("dry_run")
    dry_run = True if dry_run is None else bool(dry_run)
    confirm = bool(body.get("confirm"))
    raw_params = body.get("params") or {}

    if spec["http"] == "POST" and not confirm:
        return JSONResponse(status_code=403, content={
            "error": "주문·정정·취소 계열(POST)은 확인이 필요하다",
            "need": "confirm=true"})

    # 인자명 → KIS 키
    payload, selectors = {}, {}
    for p in spec["params"]:
        if p["name"] == "env_dv":
            continue
        value = raw_params.get(p["name"])
        if value is None:
            value = p["default"] if p["default"] is not None else ""
        api_key = spec["param_keys"].get(p["name"])
        if api_key is None:
            selectors[p["name"]] = value      # TR 만 고르는 인자 (ord_dv 등)
        else:
            payload[api_key] = str(value)
    for fixed_key, fixed_val in (spec["fixed"] or {}).items():
        payload.setdefault(fixed_key, fixed_val)

    def _run():
        api = _kis_api.KISOpenAPI(env=env, allow_orders=confirm, dry_run=dry_run)
        started = time.perf_counter()
        data, _ = api.session.request(key, payload, selectors)
        return data, (time.perf_counter() - started) * 1000

    try:
        data, elapsed = await asyncio.to_thread(_run)
        return {
            "key": key, "env": env, "dry_run": dry_run,
            "tr_id": _kis_api.resolve_tr(spec, dict(payload, **selectors),
                                         "real" if env == "real" else "demo"),
            "http": spec["http"], "path": spec["path"],
            "sent": payload, "elapsed_ms": round(elapsed, 1),
            "response": data,
        }
    except PermissionError as e:
        return JSONResponse(status_code=403, content={"error": str(e)})
    except Exception as e:
        logger.error(f"[KIS] 호출 실패 {key}: {e}", exc_info=True)
        return JSONResponse(status_code=502, content={
            "error": f"{type(e).__name__}: {e}", "key": key,
            "sent": payload, "hint": "인증(.env APP_KEY/SECRET_KEY)과 파라미터를 확인할 것"})


@app.get("/api/kis/realtime/frame")
async def api_kis_realtime_frame(api: str, tr_key: str = "005930", subscribe: bool = True):
    """실시간 구독 프레임 미리보기 — 실제로 연결하지는 않는다."""
    if not _KIS_API_AVAILABLE:
        return JSONResponse(status_code=503, content={"error": "kis_api 패키지 미탑재"})
    # 카탈로그 키(pkg.method)로 불러도 받아 준다 — 화면은 카탈로그 키만 들고 있다
    if api not in _kis_api.realtime.REALTIME and api in _kis_specs():
        api = _kis_rt_key(_kis_specs()[api]) or api
    try:
        frame = _kis_api.realtime.subscribe_frame(api, tr_key, "<approval_key>", subscribe)
    except KeyError:
        return JSONResponse(status_code=404, content={"error": f"알 수 없는 실시간 API: {api}"})
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return {"api": api, "spec": _kis_api.realtime.REALTIME[api], "frame": frame}


# ── 머신러닝 (ml_trading) ────────────────────────────────────────
#
# 학습·백테스트는 몇 분이 걸린다. 배치 화면과 같은 방식으로 **백그라운드 스레드**에서
# 돌리고 진행 상태를 메모리에 둔다. 한 번에 하나만 돈다 — 둘이 겹치면 같은 DB 를
# 읽으며 서로를 느리게 하고, 어느 쪽 결과인지도 알 수 없게 된다.

_ml_lock = threading.Lock()
_ml_state: dict = {
    "running": False, "job": None, "message": "대기 중",
    "started_at": None, "finished_at": None, "error": None,
}
_ml_result: Optional[dict] = None


def _ml_available() -> tuple:
    """lightgbm 은 무거워서 없는 환경이 있다. 화면이 그 사실을 말할 수 있어야 한다."""
    try:
        import lightgbm  # noqa: F401
        return True, ""
    except Exception as e:
        return False, str(e)


def _ml_run(job: str, fn, kwargs: dict):
    global _ml_result
    with _ml_lock:
        _ml_state.update(running=True, job=job, message=f"[{job}] 실행 중...",
                         started_at=datetime.now().isoformat(),
                         finished_at=None, error=None)
    try:
        result = fn(**kwargs)
        with _ml_lock:
            _ml_result = {"job": job, "result": result,
                          "finished_at": datetime.now().isoformat()}
            _ml_state.update(running=False, message=f"[{job}] 완료",
                             finished_at=datetime.now().isoformat())
    except Exception as e:
        logger.error(f"[ML] {job} 실패: {e}", exc_info=True)
        with _ml_lock:
            _ml_state.update(running=False, message=f"[{job}] 실패",
                             finished_at=datetime.now().isoformat(),
                             error=f"{type(e).__name__}: {e}")


def _ml_json(value):
    """numpy·pandas 값이 섞여 오므로 JSON 으로 낼 수 있게 좁힌다."""
    import math
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, (int, float)):
        return None if isinstance(value, float) and math.isnan(value) else value
    if isinstance(value, dict):
        return {str(k): _ml_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_ml_json(v) for v in value]
    if hasattr(value, "item"):          # numpy 스칼라
        try:
            return _ml_json(value.item())
        except Exception:
            pass
    if hasattr(value, "to_dict"):       # DataFrame/Series 는 통째로 내보내지 않는다
        try:
            return {"_shape": list(getattr(value, "shape", []))}
        except Exception:
            pass
    return str(value)


@app.get("/ml", response_class=HTMLResponse)
async def ml_page(request: Request):
    return templates.TemplateResponse(request=request, name="ml.html")


@app.get("/api/ml/status")
async def api_ml_status():
    available, err = _ml_available()
    with _ml_lock:
        state = dict(_ml_state)
    models_dir = Path(BASE_DIR).parent / "ml_trading" / "saved_models"
    models = []
    if models_dir.exists():
        for f in sorted(models_dir.glob("*.pkl")):
            stat = f.stat()
            models.append({
                "name": f.name,
                "path": f"ml_trading/saved_models/{f.name}",
                "size_mb": round(stat.st_size / 1024 / 1024, 2),
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            })
    return {"available": available, "error": err, "state": state, "models": models}


@app.get("/api/ml/result")
async def api_ml_result():
    with _ml_lock:
        return {"result": _ml_json(_ml_result)}


@app.post("/api/ml/train")
async def api_ml_train(request: Request):
    """LightGBM 학습. 종목을 비우면 전체(데이터 로더 기본값)."""
    available, err = _ml_available()
    if not available:
        return JSONResponse(status_code=503, content={"error": f"lightgbm 미탑재: {err}"})
    with _ml_lock:
        if _ml_state["running"]:
            return JSONResponse(status_code=409, content={
                "error": "이미 실행 중입니다", "state": dict(_ml_state)})

    body = await request.json()
    stocks = body.get("stocks") or None
    if isinstance(stocks, str):
        stocks = [s.strip() for s in stocks.split(",") if s.strip()] or None

    from ml_trading.scripts.train_model import train_model
    kwargs = {
        "stocks":           stocks,
        "start_date":       body.get("start_date") or None,
        "end_date":         body.get("end_date") or None,
        "save_path":        body.get("save_path") or "ml_trading/saved_models/lgbm_model.pkl",
        "cross_validate":   bool(body.get("cross_validate", True)),
        "save_predictions": bool(body.get("save_predictions", False)),
    }
    threading.Thread(target=_ml_run, args=("train", train_model, kwargs), daemon=True).start()
    return {"status": "started", "job": "train", "params": kwargs}


@app.post("/api/ml/backtest")
async def api_ml_backtest(request: Request):
    """저장된 모델로 백테스트. 모델 경로가 없으면 그 자리에서 학습한다."""
    available, err = _ml_available()
    if not available:
        return JSONResponse(status_code=503, content={"error": f"lightgbm 미탑재: {err}"})
    with _ml_lock:
        if _ml_state["running"]:
            return JSONResponse(status_code=409, content={
                "error": "이미 실행 중입니다", "state": dict(_ml_state)})

    body = await request.json()
    stocks = body.get("stocks") or None
    if isinstance(stocks, str):
        stocks = [s.strip() for s in stocks.split(",") if s.strip()] or None

    from ml_trading.scripts.run_backtest import run_backtest
    kwargs = {
        "model_path":      body.get("model_path") or None,
        "stocks":          stocks,
        "start_date":      body.get("start_date") or None,
        "end_date":        body.get("end_date") or None,
        "train_ratio":     float(body.get("train_ratio", 0.7)),
        "initial_capital": float(body.get("initial_capital", 100_000_000)),
        "save_trades":     bool(body.get("save_trades", False)),
    }
    threading.Thread(target=_ml_run, args=("backtest", run_backtest, kwargs),
                     daemon=True).start()
    return {"status": "started", "job": "backtest", "params": kwargs}


@app.get("/api/ml/predictions")
async def api_ml_predictions(
    limit: int = Query(200, ge=1, le=2000, description="최대 반환 건수"),
    short_code: str = "",
    signal: str = "",
):
    """tb_ml_predictions 조회 — 학습이 남긴 예측을 화면에서 본다."""
    where, params = [], {"limit": limit}
    if short_code:
        where.append("p.short_code = :short_code")
        params["short_code"] = short_code
    if signal:
        where.append("p.signal = :signal")
        params["signal"] = signal
    clause = ("WHERE " + " AND ".join(where)) if where else ""

    sql = f"""
        SELECT p.prediction_date, p.short_code, p.predicted_class, p.prob_up,
               p.signal, p.created_at,
               COALESCE(k.korean_name, d.korean_name) AS korean_name
          FROM tb_ml_predictions p
          LEFT JOIN tb_kospi_stock_info  k ON k.short_code = p.short_code
          LEFT JOIN tb_kosdaq_stock_info d ON d.short_code = p.short_code
          {clause}
         ORDER BY p.prediction_date DESC, p.prob_up DESC
         LIMIT :limit
    """

    def _query():
        with engine.connect() as conn:
            rows = conn.execute(text(sql), params).fetchall()
            keys = ["prediction_date", "short_code", "predicted_class", "prob_up",
                    "signal", "created_at", "korean_name"]
            out = []
            for r in rows:
                item = dict(zip(keys, r))
                item["prediction_date"] = str(item["prediction_date"])
                item["created_at"] = str(item["created_at"])
                item["prob_up"] = float(item["prob_up"]) if item["prob_up"] is not None else None
                out.append(item)
            return out

    try:
        data = await asyncio.to_thread(_query)
        return {"data": data, "count": len(data)}
    except Exception as e:
        # 학습을 한 번도 안 돌렸으면 테이블이 없다 — 그건 오류가 아니라 '아직 없음' 이다
        if "doesn't exist" in str(e) or "1146" in str(e):
            return {"data": [], "count": 0, "note": "tb_ml_predictions 없음 — 학습을 먼저 돌리세요"}
        return _server_error(e, "ML")


# ── DB 도구 (db_utils/migrations) ────────────────────────────────
#
# 마이그레이션은 **적용을 웹에서 하지 않는다.** 버퍼풀 변경·파티션 재구축은
# 되돌리는 절차가 따로 있고 배치를 멈춰야 하는 것도 있어서, 화면은 '무엇이 있고
# 지금 상태가 어떤지' 까지만 보여 준다. 실행은 사람이 터미널에서 한다.

_MIGRATIONS = [
    {"id": "01_server_config", "file": "01_server_config.sql",
     "title": "서버 설정 (버퍼풀 128MB → 2GB)",
     "run": "python db_utils/migrations/apply.py config",
     "revert": "SET PERSIST innodb_buffer_pool_size = 134217728;",
     "risk": "낮음", "stop_batch": False},
    {"id": "02_drop_dead_indexes", "file": "02_drop_dead_indexes.sql",
     "title": "안 쓰는 인덱스 정리",
     "run": "python db_utils/migrations/apply.py indexes",
     "revert": "CREATE INDEX … (README 참고)",
     "risk": "낮음", "stop_batch": False},
    {"id": "rebuild_minute_candles", "file": "rebuild_minute_candles.py",
     "title": "분봉 PK 재설계 + 월별 파티션",
     "run": "python db_utils/migrations/rebuild_minute_candles.py",
     "revert": "구 테이블 보존 (스크립트 참고)",
     "risk": "중간", "stop_batch": True},
    {"id": "partition_maintenance", "file": "partition_maintenance.py",
     "title": "월별 파티션 자동 생성·삭제",
     "run": "python db_utils/migrations/partition_maintenance.py",
     "revert": "없음 (추가만 한다)",
     "risk": "낮음", "stop_batch": False},
]


@app.get("/db-tools", response_class=HTMLResponse)
async def db_tools_page(request: Request):
    return templates.TemplateResponse(request=request, name="db_tools.html")


@app.get("/us-stocks", response_class=HTMLResponse)
async def us_stocks_page(request: Request):
    return templates.TemplateResponse(request=request, name="us_stocks.html")


@app.get("/logs", response_class=HTMLResponse)
async def logs_page(request: Request):
    return templates.TemplateResponse(request=request, name="logs.html")


@app.get("/api/db/status")
async def api_db_status():
    """접속 정보·버퍼풀·테이블 크기·파티션 — 지금 DB 가 어떤 상태인지."""
    def _query():
        out: dict = {}
        with engine.connect() as conn:
            row = conn.execute(text(
                "SELECT DATABASE(), VERSION(), @@innodb_buffer_pool_size")).fetchone()
            out["database"] = row[0]
            out["version"] = row[1]
            out["buffer_pool_mb"] = round(int(row[2]) / 1024 / 1024)
            out["host"] = f"{os.getenv('DB_HOST', '')}:{os.getenv('DB_PORT', '')}"

            tables = conn.execute(text("""
                SELECT table_name,
                       table_rows,
                       ROUND((data_length + index_length) / 1024 / 1024) AS total_mb,
                       ROUND(data_length  / 1024 / 1024) AS data_mb,
                       ROUND(index_length / 1024 / 1024) AS index_mb
                  FROM information_schema.tables
                 WHERE table_schema = DATABASE()
                 ORDER BY (data_length + index_length) DESC
                 LIMIT 40
            """)).fetchall()
            out["tables"] = [
                {"name": t[0], "rows": int(t[1] or 0), "total_mb": int(t[2] or 0),
                 "data_mb": int(t[3] or 0), "index_mb": int(t[4] or 0)}
                for t in tables
            ]

            parts = conn.execute(text("""
                SELECT partition_name, table_rows,
                       ROUND((data_length + index_length) / 1024 / 1024) AS total_mb
                  FROM information_schema.partitions
                 WHERE table_schema = DATABASE()
                   AND table_name = 'tb_minute_candles'
                   AND partition_name IS NOT NULL
                 ORDER BY partition_ordinal_position
            """)).fetchall()
            out["partitions"] = [
                {"name": p[0], "rows": int(p[1] or 0), "total_mb": int(p[2] or 0)}
                for p in parts
            ]
        return out

    try:
        data = await asyncio.to_thread(_query)
        data["migrations"] = _MIGRATIONS
        return data
    except Exception as e:
        return _server_error(e, "DBTools")


@app.get("/api/db/data-health")
async def api_db_data_health():
    """핵심 테이블의 **최근 적재일**. 배치가 'OK' 를 보고하면서 멈춰 있던 적이 있다."""
    checks = [
        ("daily_stock_prices",     "일봉",       "stck_bsop_date"),
        ("tb_technical_indicators", "기술적 지표", "stck_bsop_date"),
        ("tb_candle_patterns",     "캔들 패턴",   "stck_bsop_date"),
        ("tb_minute_candles",      "분봉",       "stck_bsop_date"),
    ]

    def _query():
        out = []
        with engine.connect() as conn:
            for table, label, col in checks:
                try:
                    row = conn.execute(text(
                        f"SELECT MAX({col}), COUNT(*) FROM {table} "
                        f"WHERE {col} = (SELECT MAX({col}) FROM {table})")).fetchone()
                    latest = str(row[0]) if row and row[0] else None
                    lag = None
                    if latest:
                        lag = (date.today() - date.fromisoformat(latest)).days
                    out.append({"table": table, "label": label, "latest": latest,
                                "rows_on_latest": int(row[1] or 0) if row else 0,
                                "lag_days": lag})
                except Exception as e:
                    out.append({"table": table, "label": label, "latest": None,
                                "rows_on_latest": 0, "lag_days": None,
                                "error": str(e)[:120]})
        return out

    try:
        return {"checks": await asyncio.to_thread(_query)}
    except Exception as e:
        return _server_error(e, "DBTools")


WEB_PORT = int(os.environ.get("WEB_PORT", 18081))

if __name__ == "__main__":
    uvicorn.run("web.app:app", host="0.0.0.0", port=WEB_PORT, reload=True)
