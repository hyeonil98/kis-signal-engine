"""KIS Open API — 국내주식·해외주식 236개를 파이썬에서 그대로 부른다.

    from kis_api import KISOpenAPI

    api = KISOpenAPI(env="paper")                     # 기본: 모의 + 주문 차단
    api.domestic.inquire_price("J", "005930")         # 주식현재가 시세
    api.overseas.price("", "NAS", "AAPL")             # 해외주식 현재체결가
    api.realtime.subscribe_frame("ccnl_krx", "005930", approval_key)

구성:
    api.domestic   [국내주식] 157개 — 주문/계좌·기본시세·ELW·업종/기타·종목정보·시세분석·순위분석
    api.overseas   [해외주식]  46개 — 주문/계좌·기본시세·시세분석
    api.realtime   실시간(WebSocket) 33개 — 구독 프레임 조립

설계에서 지킨 것:
  · **토큰을 따로 발급하지 않는다.** `trading_scripts.kis_client.KISClient` 의 캐시를
    그대로 쓴다. KIS 는 앱키당 활성 토큰이 하나라, 따로 받으면 봇·배치의 토큰이 죽는다.
  · **주문은 보내지 않는다.** POST 계열(주문·정정·취소)은 `allow_orders` 와 상관없이
    항상 PermissionError 다. 같은 계좌에 주문을 내는 곳은 trading-agent 하나다.
  · **실패를 빈 값으로 돌려주지 않는다.** rt_cd != '0' 이면 `KISApiError` 를 던진다.
  · **모르는 파라미터 키를 추측하지 않는다.** 공식 샘플의 params 딕셔너리에서
    인자 → KIS 키 매핑을 그대로 옮겼다 (`_generate.py`).

메서드·스펙은 생성물이다. 고치려면 `python korea/kis_api/_generate.py` 를 다시 돌린다.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kis_api import realtime  # noqa: E402
from kis_api._catalog import SPECS  # noqa: E402
from kis_api._client import KISApiError, KISOpenAPIBase, KISSession, resolve_tr  # noqa: E402
from kis_api.domestic import DomesticStockAPI  # noqa: E402
from kis_api.overseas import OverseasStockAPI  # noqa: E402

__all__ = [
    "KISOpenAPI", "KISApiError", "KISSession", "SPECS",
    "DomesticStockAPI", "OverseasStockAPI", "realtime",
    "list_apis", "describe", "resolve_tr",
]


class KISOpenAPI:
    """국내주식·해외주식 네임스페이스를 한 세션 위에 얹은 진입점."""

    def __init__(
        self,
        env: str = "paper",
        allow_orders: bool = False,
        dry_run: bool = True,
        rate_per_second: float | None = None,
        timeout: float = 10.0,
        client=None,
    ):
        self.session = KISSession(
            env=env, allow_orders=allow_orders, dry_run=dry_run,
            rate_per_second=rate_per_second, timeout=timeout, client=client,
        )
        self.domestic = DomesticStockAPI(self.session)
        self.overseas = OverseasStockAPI(self.session)
        self.realtime = realtime

    # ── 저수준 탈출구 ──

    def call(self, api: str, **params) -> dict:
        """생성된 메서드를 거치지 않고 스펙 키로 직접 부른다.

        새 API 가 추가됐는데 아직 생성물에 없을 때, 또는 이름을 동적으로
        정할 때 쓴다. 파라미터 키는 KIS 원래 대문자 키 그대로다.
        """
        data, _ = self.session.request(api, params)
        return data

    def __repr__(self) -> str:
        return "<KISOpenAPI env=%s orders=%s dry_run=%s apis=%d>" % (
            self.session.env, self.session.allow_orders, self.session.dry_run, len(SPECS))


def list_apis(group: str | None = None, q: str | None = None, ws: bool | None = None) -> list:
    """조건에 맞는 API 스펙 목록.

        list_apis(group="[국내주식] 순위분석")
        list_apis(q="거래량")
        list_apis(ws=True)
    """
    out = []
    for spec in SPECS.values():
        if group and spec["group"] != group:
            continue
        if ws is not None and bool(spec["ws"]) != ws:
            continue
        if q and q not in spec["name"] and q not in spec["key"]:
            continue
        out.append(spec)
    return sorted(out, key=lambda s: (s["group"], s["name"]))


def describe(api: str) -> str:
    """스펙 한 개를 사람이 읽을 형태로."""
    s = SPECS[api]
    lines = [
        "%s  (%s)" % (s["name"], s["group"]),
        "  %s %s" % (s["http"], s["path"] or "실시간(WebSocket)"),
        "  TR: %s" % " / ".join(sorted({r["tr"] for r in s["tr_rules"]} or set(s["trs"])) or ["—"]),
        "  샘플: korea/%s" % s["sample"],
    ]
    if s["params"]:
        lines.append("  파라미터:")
        for p in s["params"]:
            lines.append("    %-28s %s%s" % (
                p["name"], "[필수] " if p["required"] else "", p["desc"]))
    return "\n".join(lines)
