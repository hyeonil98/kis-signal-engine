"""KIS Open API 공통 호출 계층 — 국내주식·해외주식 236개가 이 파일 하나를 거친다.

여기서만 하는 일:
  · 인증·토큰 캐시   기존 `trading_scripts/kis_client.KISClient` 를 **그대로 쓴다**
  · 실전/모의 변환   TR 앞글자 T/J/C → V, 호스트 전환
  · 유량 제한        앱키 단위 초당 호출 수 (프로세스 안에서만 지켜진다 — 아래 주의)
  · 연속조회         tr_cont / ctx_area_* 페이지 넘김 (opt-in)
  · 주문 차단        POST(주문 계열)는 항상 막는다 — 주문은 trading-agent 몫

**토큰을 새로 발급하지 않는 이유.** KIS 는 앱키당 활성 토큰이 하나다. 이 패키지가
자기 토큰을 따로 받으면 이미 돌고 있는 배치·봇의 토큰을 무효화한다. 그래서 인증은
`KISClient` 한 곳에 맡기고 캐시(`~/KIS/config/KIS{날짜}/`)를 공유한다.

**유량 제한은 프로세스 단위다.** 한도는 앱키 단위(실전 초당 20건)라, 봇·배치·이 패키지가
동시에 돌면 각자 20건을 쓸 수 있다고 착각한다. 장중에 쓸 거라면 봇의 여유분을 빼고 잡을 것.
"""

from __future__ import annotations

import os
import sys
import threading
import time
from typing import Any, Optional

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common_utils.log_config import set_logging  # noqa: E402
from kis_api._catalog import SPECS  # noqa: E402


class KISApiError(RuntimeError):
    """KIS 가 rt_cd != '0' 으로 답했을 때.

    조용히 빈 dict 를 돌려주지 않는다 — 실패를 '데이터 없음' 으로 오해하면
    그 위에 쌓인 판단이 전부 틀어진다.
    """

    def __init__(self, api: str, tr_id: str, rt_cd: str, msg_cd: str, msg: str):
        super().__init__("[%s] TR=%s rt_cd=%s %s %s" % (api, tr_id, rt_cd, msg_cd, msg))
        self.api, self.tr_id, self.rt_cd, self.msg_cd, self.msg = api, tr_id, rt_cd, msg_cd, msg


class _RateLimiter:
    """초당 N건 토큰 버킷."""

    def __init__(self, per_second: float):
        self.capacity = max(per_second, 1.0)
        self.tokens = self.capacity
        self.rate = per_second
        self.updated = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            while True:
                now = time.monotonic()
                self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
                self.updated = now
                if self.tokens >= 1:
                    self.tokens -= 1
                    return
                time.sleep((1 - self.tokens) / self.rate)


class KISSession:
    """토큰·유량·HTTP 를 들고 있는 세션. 네임스페이스들이 이걸 공유한다."""

    def __init__(
        self,
        env: str = "paper",
        allow_orders: bool = False,
        dry_run: bool = True,
        rate_per_second: Optional[float] = None,
        timeout: float = 10.0,
        client: Any = None,
    ):
        if env not in ("real", "paper"):
            raise ValueError("env 는 'real' 또는 'paper' 여야 한다")
        self.env = env
        self.allow_orders = allow_orders
        self.dry_run = dry_run
        self.timeout = timeout
        self.logger = set_logging(log_type="kis_api", enable_console=True)

        if client is not None:
            self._kis = client            # 테스트에서 갈아 끼운다
        else:
            from trading_scripts.kis_client import KISClient  # 지연 import (.env 필요)
            self._kis = KISClient(env=env)

        default_rate = 20.0 if env == "real" else 2.0
        env_rate = os.environ.get("KIS_RATE_LIMIT", "").strip()
        self._limiter = _RateLimiter(float(env_rate) if env_rate else
                                     (rate_per_second or default_rate))

    # ── 계좌 (주문·잔고 API 가 요구한다) ──

    @property
    def cano(self) -> str:
        return self._kis.account_no

    @property
    def acnt_prdt_cd(self) -> str:
        return self._kis.account_prod

    # ── 내부 ──

    @property
    def env_dv(self) -> str:
        """샘플의 실전모의구분 값 (real | demo)."""
        return "real" if self.env == "real" else "demo"

    def _fill_account(self, params: dict) -> dict:
        """계좌번호를 비워 두면 .env 의 값으로 채운다.

        `or 기본값` 으로 쓰지 않는 이유: 호출자가 **일부러 준 값**을 덮으면 안 된다.
        비어 있을 때만 채운다.
        """
        out = dict(params)
        if out.get("CANO", None) == "":
            out["CANO"] = self.cano
        if out.get("ACNT_PRDT_CD", None) == "":
            out["ACNT_PRDT_CD"] = self.acnt_prdt_cd
        return out

    def _headers(self, tr_id: str, tr_cont: str = "") -> dict:
        headers = self._kis._headers(tr_id)
        headers["tr_cont"] = tr_cont
        return headers

    def request(self, api: str, params: dict, selectors: Optional[dict] = None,
                tr_cont: str = "") -> tuple:
        spec = SPECS.get(api)
        if spec is None:
            raise KeyError("알 수 없는 API: %s" % api)
        if spec["ws"]:
            raise ValueError("%s 는 실시간(WebSocket) API 다 — kis_api.realtime 을 쓸 것" % api)

        params = self._fill_account(params)
        tr_id = resolve_tr(spec, dict(params, **(selectors or {})), self.env_dv)
        if spec["http"] == "POST":
            # 이 카탈로그의 POST 는 전부 주문·정정·취소다. trading-api 는 주문을 내지 않는다 —
            # 같은 계좌에 주문을 내는 곳은 trading-agent 하나로 정했다 (2026-12-17).
            # allow_orders 를 켜도 열리지 않는다.
            raise PermissionError(
                "%s 는 주문 계열(POST)이다. trading-api 는 주문을 내지 않는다 — "
                "주문은 trading-agent 에서 한다" % api)

        payload = {k: v for k, v in params.items() if v is not None}

        url = self._kis._base_url + spec["path"]
        self._limiter.acquire()
        started = time.perf_counter()
        if spec["http"] == "POST":
            res = requests.post(url, headers=self._headers(tr_id, tr_cont),
                                json=payload, timeout=self.timeout)
        else:
            res = requests.get(url, headers=self._headers(tr_id, tr_cont),
                               params=payload, timeout=self.timeout)
        elapsed = (time.perf_counter() - started) * 1000
        res.raise_for_status()
        data = res.json()
        rt_cd = str(data.get("rt_cd", ""))
        self.logger.info("[KIS] %s %s TR=%s rt_cd=%s %.0fms",
                         spec["http"], spec["path"], tr_id, rt_cd, elapsed)
        if rt_cd not in ("0", ""):
            raise KISApiError(api, tr_id, rt_cd, str(data.get("msg_cd", "")),
                              str(data.get("msg1", "")))
        return data, res.headers.get("tr_cont", "")


def resolve_tr(spec: dict, params: dict, env_dv: str) -> str:
    """스펙의 조건별 TR 목록에서 지금 호출에 맞는 것을 고른다.

    샘플이 `if env_dv == "real"` / `if ord_dv == "buy"` 처럼 분기해 둔 것을
    그대로 옮겨 둔 것이라, 여기서도 같은 순서로 맞춰 본다.
    """
    rules = spec.get("tr_rules") or []
    ctx = dict(params)
    ctx.setdefault("env_dv", env_dv)
    lowered = {str(k).lower(): v for k, v in params.items()}
    for rule in rules:
        when = rule.get("when") or {}
        ok = True
        for key, expected in when.items():
            actual = ctx.get(key, lowered.get(key))
            if actual is None or str(actual) != str(expected):
                ok = False
                break
        if ok:
            return rule["tr"]
    for rule in rules:
        if not rule.get("when"):
            return rule["tr"]
    if rules:
        return rules[0]["tr"]
    trs = spec.get("trs") or []
    if trs:
        return trs[0]
    raise ValueError("TR ID 를 정할 수 없다: %s" % spec["key"])


class KISOpenAPIBase:
    """생성된 네임스페이스(domestic / overseas)의 부모."""

    def __init__(self, session: KISSession):
        self._session = session

    # ── 호출 ──

    def _call(self, api: str, params: dict, selectors: Optional[dict] = None) -> dict:
        data, _ = self._session.request(api, params, selectors)
        return data

    def call_paged(self, api: str, params: dict, max_pages: int = 20) -> list:
        """연속조회(tr_cont)를 따라가며 모든 페이지를 모은다.

        기본 호출에 섞지 않고 따로 둔 이유: 페이지를 자동으로 끝까지 따라가면
        한 번의 호출이 조용히 수십 건이 되어 유량을 갉아먹는다. 필요할 때만 쓴다.
        """
        pages, cont, body = [], "", dict(params)
        for _ in range(max_pages):
            data, cont = self._session.request(api, body, tr_cont=cont)
            pages.append(data)
            if cont not in ("F", "M"):
                break
            cont = "N"
            for key in ("ctx_area_fk100", "ctx_area_nk100", "ctx_area_fk200", "ctx_area_nk200"):
                if key in data:
                    body[key.upper()] = data[key]
        return pages

    # ── 탐색 ──

    @staticmethod
    def spec(api: str) -> dict:
        return SPECS[api]
