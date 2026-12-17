"""한투 웹의 머신러닝·DB 도구 화면 계약 테스트 — 학습을 실제로 돌리지 않는다.

학습·백테스트는 몇 분씩 걸리고 DB 를 크게 읽는다. **테스트가 그걸 진짜로 돌리면
안 된다** — 그래서 실행 함수를 가짜로 갈아 끼우고 "무엇을 어떤 인자로 부르려 했는가",
"동시 실행을 막는가", "결과를 어떻게 돌려주는가"만 본다.

DB 조회(상태·적재 현황)는 실제 DB 를 읽는다. 읽기 전용이라 안전하다.

실행:
    .venv/Scripts/python.exe test_web_ml_db.py
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS, FAIL = 0, 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  [OK] %s" % name)
    else:
        FAIL += 1
        print("  [FAIL] %s  %s" % (name, detail))


def make_client():
    from fastapi.testclient import TestClient
    import web.app as app_module
    return TestClient(app_module.app), app_module


# ── 1. 머신러닝 — 상태 ───────────────────────────────────────────

def test_ml_status(client):
    print("\n[1] 머신러닝 — 상태")
    res = client.get("/api/ml/status")
    check("200 응답", res.status_code == 200, res.status_code)
    d = res.json()
    check("lightgbm 탑재 여부를 말해 준다", isinstance(d["available"], bool), d)
    check("실행 상태가 있다", "running" in d["state"], d["state"])
    check("모델 목록이 리스트", isinstance(d["models"], list), type(d["models"]))
    check("처음엔 놀고 있다", d["state"]["running"] is False, d["state"])

    res = client.get("/api/ml/result")
    check("결과 조회 200", res.status_code == 200, res.status_code)


# ── 2. 머신러닝 — 실행 (가짜 학습) ───────────────────────────────

class FakeJob:
    """진짜 학습 대신 인자만 기록하고 잠깐 머문다."""
    calls: list = []
    block = False

    @classmethod
    def train(cls, **kwargs):
        cls.calls.append(("train", kwargs))
        while cls.block:
            time.sleep(0.01)
        return {"train_size": 1000, "val_size": 200, "feature_count": 42,
                "stocks_count": 3, "date_range": "2024-01-01 ~ 2024-12-31",
                "cv_result": {"accuracy_mean": 0.51, "f1_macro_mean": 0.48},
                "train_result": {"val_accuracy": 0.53}}

    @classmethod
    def backtest(cls, **kwargs):
        cls.calls.append(("backtest", kwargs))
        return {"performance": {"total_return": 0.12, "sharpe_ratio": 1.1,
                                "max_drawdown": -0.08, "win_rate": 0.55,
                                "total_trades": 30}}


def _wait_idle(client, timeout=5.0):
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        if not client.get("/api/ml/status").json()["state"]["running"]:
            return True
        time.sleep(0.05)
    return False


def test_ml_run(client, app_module):
    print("\n[2] 머신러닝 — 실행")
    import ml_trading.scripts.train_model as tm
    import ml_trading.scripts.run_backtest as rb
    real_train, real_bt = tm.train_model, rb.run_backtest
    tm.train_model, rb.run_backtest = FakeJob.train, FakeJob.backtest
    FakeJob.calls.clear()
    try:
        res = client.post("/api/ml/train", json={
            "stocks": "005930, 000660", "start_date": "2024-01-01",
            "cross_validate": True, "save_predictions": False})
        check("학습 시작 200", res.status_code == 200, res.text[:160])
        check("started 로 답한다", res.json()["status"] == "started", res.json())
        check("작업이 끝난다", _wait_idle(client), "타임아웃")

        job, kwargs = FakeJob.calls[-1]
        check("train_model 이 불렸다", job == "train", job)
        check("종목 문자열을 리스트로 쪼갠다",
              kwargs["stocks"] == ["005930", "000660"], kwargs["stocks"])
        check("빈 값은 None 으로 넘긴다", kwargs["end_date"] is None, kwargs)
        check("기본 저장 경로", kwargs["save_path"].endswith("lgbm_model.pkl"), kwargs)

        result = client.get("/api/ml/result").json()["result"]
        check("결과가 남는다", result and result["job"] == "train", result)
        check("결과가 JSON 으로 나온다", result["result"]["feature_count"] == 42, result)

        res = client.post("/api/ml/backtest", json={
            "model_path": "ml_trading/saved_models/lgbm_model.pkl",
            "train_ratio": 0.8, "initial_capital": 50_000_000})
        check("백테스트 시작 200", res.status_code == 200, res.text[:160])
        check("작업이 끝난다", _wait_idle(client), "타임아웃")
        job, kwargs = FakeJob.calls[-1]
        check("run_backtest 가 불렸다", job == "backtest", job)
        check("숫자 인자가 형 변환된다",
              kwargs["train_ratio"] == 0.8 and kwargs["initial_capital"] == 50_000_000, kwargs)

        # 동시 실행 금지
        FakeJob.block = True
        client.post("/api/ml/train", json={})
        time.sleep(0.2)
        res = client.post("/api/ml/train", json={})
        check("이미 돌고 있으면 409", res.status_code == 409, res.status_code)
        FakeJob.block = False
        check("풀리면 끝난다", _wait_idle(client), "타임아웃")
    finally:
        FakeJob.block = False
        tm.train_model, rb.run_backtest = real_train, real_bt


def test_ml_predictions(client):
    print("\n[3] 머신러닝 — 예측 조회")
    res = client.get("/api/ml/predictions?limit=5")
    check("200 응답", res.status_code == 200, res.status_code)
    d = res.json()
    check("data/count 를 준다", "data" in d and "count" in d, list(d))
    check("테이블이 없어도 오류가 아니라 '아직 없음'",
          d["count"] == 0 or isinstance(d["data"], list), d.get("note", ""))
    check("limit 범위 밖은 422",
          client.get("/api/ml/predictions?limit=99999").status_code == 422)


# ── 4. DB 도구 ───────────────────────────────────────────────────

def test_db_status(client):
    print("\n[4] DB 도구 — 상태")
    res = client.get("/api/db/status")
    check("200 응답", res.status_code == 200, res.text[:160])
    d = res.json()
    check("DB 이름·버전", bool(d.get("database")) and bool(d.get("version")), d.get("database"))
    check("버퍼풀 크기(MB)", isinstance(d.get("buffer_pool_mb"), int), d.get("buffer_pool_mb"))
    check("테이블 목록", isinstance(d.get("tables"), list) and len(d["tables"]) > 0,
          len(d.get("tables", [])))
    check("테이블에 크기가 있다",
          all("total_mb" in t for t in d["tables"][:5]), d["tables"][:1])
    check("마이그레이션 목록 4개", len(d.get("migrations", [])) == 4,
          len(d.get("migrations", [])))
    check("각 마이그레이션에 되돌리기가 적혀 있다",
          all(m.get("revert") for m in d["migrations"]), d["migrations"][:1])
    check("파티션 정보 칸이 있다", isinstance(d.get("partitions"), list),
          type(d.get("partitions")))


def test_db_health(client):
    print("\n[5] DB 도구 — 적재 현황")
    res = client.get("/api/db/data-health")
    check("200 응답", res.status_code == 200, res.text[:160])
    checks = res.json()["checks"]
    check("핵심 테이블 4개를 본다", len(checks) == 4, len(checks))
    names = {c["table"] for c in checks}
    check("일봉·지표·패턴·분봉",
          names == {"daily_stock_prices", "tb_technical_indicators",
                    "tb_candle_patterns", "tb_minute_candles"}, names)
    for c in checks:
        check("%s: 최근 적재일과 건수를 준다" % c["label"],
              ("latest" in c and "rows_on_latest" in c), c)


# ── 6. 화면 ──────────────────────────────────────────────────────

def test_pages(client):
    print("\n[6] 화면")
    for path, needle, script in (("/ml", "머신러닝", "/static/ml.js"),
                                 ("/db-tools", "DB 도구", "/static/db_tools.js")):
        res = client.get(path)
        check("%s 200" % path, res.status_code == 200, res.status_code)
        check("%s 제목" % path, needle in res.text)
        check("%s 스크립트" % path, script in res.text)

    import glob
    templates = glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "web", "templates", "*.html"))
    missing = []
    for f in templates:
        html = open(f, encoding="utf-8").read()
        for href in ('href="/kis"', 'href="/ml"', 'href="/db-tools"'):
            if href not in html:
                missing.append((os.path.basename(f), href))
    # 템플릿 **개수**는 여기서 재지 않는다. 화면이 늘 때마다 이 상수를 같이 고쳐야
    # 하는데, 안 고치면 멀쩡한 추가가 빨간불이 된다(실제로 15개가 되자 깨졌다).
    # 개수 대조는 test_web_coverage.py 가 라우트와 템플릿을 **코드에서 유도해** 이미 한다.
    # 여기서는 "모든 화면이 서로를 가리키나" 만 본다.
    check("모든 화면(%d개)에 메뉴 3개가 있다" % len(templates),
          not missing and len(templates) > 0, "%s" % (missing[:3],))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("=" * 62)
    print("  한투 웹 · 머신러닝 / DB 도구 계약 테스트")
    print("=" * 62)
    client, app_module = make_client()
    test_ml_status(client)
    test_ml_run(client, app_module)
    test_ml_predictions(client)
    test_db_status(client)
    test_db_health(client)
    test_pages(client)
    print("\n" + "=" * 62)
    print("  통과 %d · 실패 %d" % (PASS, FAIL))
    print("=" * 62)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
