"""Intraday observation of KIS endpoints that cannot be queried historically.

Records, as JSONL, for a small fixed universe:
  * estimate      - foreign/institution provisional net buy (HHPTJ04160200): when each slot appears
  * auction       - closing call auction snapshot (FHKST01010200): expected price/qty, book
  * investor      - daily investor row (FHPTJ04160001): when today's row appears / stops changing

Read-only quotation calls only. Run once per trading day (cron at 08:50), exits at END_AT.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = Path(__file__).resolve().parent / "logs"
TOKEN_PATH = ROOT / "batch_scripts" / "access_token.json"
Q = "/uapi/domestic-stock/v1/quotations"

UNIVERSE = [
    "005930",
    "000660",
    "005380",
    "035420",
    "035720",
    "247540",
    "196170",
    "086520",
    "028300",
    "900110",
]
CALL_SLEEP_SEC = 0.3
TOKEN_MARGIN = timedelta(minutes=30)
RETRY_MSG = "OPSQ0008"
MAX_TRIES = 4

# (start, end, period_sec): wide windows so a shifted session (e.g. CSAT day) is still covered.
ESTIMATE_WINDOW = ("09:20", "16:00", 120)
AUCTION_WINDOWS = [("15:15", "15:33", 20), ("16:15", "16:33", 20)]
INVESTOR_WINDOW = ("15:40", "23:30", 1800)
END_AT = "23:31"

load_dotenv(ROOT / ".env")


def _token() -> str:
    data = json.loads(TOKEN_PATH.read_text()) if TOKEN_PATH.exists() else {}
    exp = data.get("access_token_token_expired")
    if exp and datetime.strptime(exp, "%Y-%m-%d %H:%M:%S") > datetime.now() + TOKEN_MARGIN:
        return data["access_token"]
    # Same file format the batch jobs use, so they keep working with it.
    r = requests.post(
        os.environ["API_URL"] + "/oauth2/tokenP",
        timeout=15,
        json={
            "grant_type": "client_credentials",
            "appkey": os.environ["APP_KEY"],
            "appsecret": os.environ["SECRET_KEY"],
        },
    )
    r.raise_for_status()
    TOKEN_PATH.write_text(json.dumps(r.json()))
    return r.json()["access_token"]


def call(tr: str, path: str, params: dict[str, str]) -> dict:
    headers = {
        "content-type": "application/json; charset=utf-8",
        "appkey": os.environ["APP_KEY"],
        "appsecret": os.environ["SECRET_KEY"],
        "authorization": f"Bearer {_token()}",
        "tr_id": tr,
        "custtype": "P",
    }
    body: dict = {}
    for _ in range(MAX_TRIES):
        time.sleep(CALL_SLEEP_SEC)
        try:
            body = requests.get(
                os.environ["API_URL"] + path, headers=headers, params=params, timeout=15
            ).json()
        except (requests.RequestException, ValueError) as exc:
            body = {"rt_cd": "X", "msg1": str(exc)}
            continue
        if body.get("msg_cd") != RETRY_MSG:
            break
    return body


def write(kind: str, code: str, body: dict) -> None:
    LOG_DIR.mkdir(exist_ok=True)
    rec = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "kind": kind,
        "code": code,
        "body": body,
    }
    with (LOG_DIR / f"{datetime.now():%Y%m%d}_{kind}.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def snap_estimate(code: str) -> None:
    write(
        "estimate",
        code,
        call("HHPTJ04160200", f"{Q}/investor-trend-estimate", {"MKSC_SHRN_ISCD": code}),
    )


def snap_auction(code: str) -> None:
    write(
        "auction",
        code,
        call(
            "FHKST01010200",
            f"{Q}/inquire-asking-price-exp-ccn",
            {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": code},
        ),
    )


def snap_investor(code: str) -> None:
    body = call(
        "FHPTJ04160001",
        f"{Q}/investor-trade-by-stock-daily",
        {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": code,
            "FID_INPUT_DATE_1": f"{datetime.now():%Y%m%d}",
            "FID_ORG_ADJ_PRC": "",
            "FID_ETC_CLS_CODE": "",
        },
    )
    rows = body.get("output2") or []
    body["output2"] = rows[:2]  # only today/yesterday matter here
    write("investor", code, body)


def _in(window: tuple[str, str, int], now: str) -> bool:
    return window[0] <= now <= window[1]


def main() -> None:
    jobs = [(ESTIMATE_WINDOW, snap_estimate), (INVESTOR_WINDOW, snap_investor)]
    jobs += [(w, snap_auction) for w in AUCTION_WINDOWS]
    last_run: dict[int, float] = {}
    while (now := datetime.now().strftime("%H:%M")) < END_AT:
        for i, (window, fn) in enumerate(jobs):
            if _in(window, now) and time.time() - last_run.get(i, 0) >= window[2]:
                last_run[i] = time.time()
                for code in UNIVERSE:
                    fn(code)
        time.sleep(1)


if __name__ == "__main__":
    main()
