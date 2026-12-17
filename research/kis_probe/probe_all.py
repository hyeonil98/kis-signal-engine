"""Call every collectable KIS API once with its official sample params; record the shape.

    .venv/bin/python research/kis_probe/probe_all.py [--only domestic_stock.x ...]

Writes tests/fixtures/kis/probe/<key>.json (lists truncated) and
research/kis_probe/probe_summary.json (status, output keys, row counts, date fields).
Read-only quotation APIs only; shares the KISClient token cache (no new app keys).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv
from requests import RequestException

from batch_scripts.kis_params import build_request
from batch_scripts.kis_targets import ALLOWLIST_PATH
from kis_api import KISOpenAPI
from kis_api._catalog import SPECS
from kis_api._client import KISApiError

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "kis_api" / "_samples.json"
CATALOG = ROOT / "kis_api" / "_catalog.json"
FIXTURES = ROOT / "tests" / "fixtures" / "kis" / "probe"
SUMMARY = Path(__file__).with_name("probe_summary.json")
PROBE_RATE = 3.0
KEEP_ROWS = 3
# Field names that carry the per-row business date in KIS responses.
DATE_FIELDS = ("stck_bsop_date", "bsop_date", "xymd", "trade_date", "bass_dt", "stck_bsop_dt",
               "record_date", "data_date", "dt", "date", "kymd")  # fmt: skip
# The HTS id is personal; read it from the environment rather than the sample.
USER_ID_PARAMS = ("user_id",)


def _shape(body: dict[str, Any]) -> dict[str, Any]:
    outputs: dict[str, Any] = {}
    for key, val in body.items():
        if not key.startswith("output"):
            continue
        rows = val if isinstance(val, list) else [val]
        first = rows[0] if rows and isinstance(rows[0], dict) else {}
        outputs[key] = {
            "rows": len(rows),
            "fields": len(first),
            "date_fields": [f for f in DATE_FIELDS if f in first],
        }
    return outputs


def _truncate(body: dict[str, Any]) -> dict[str, Any]:
    return {k: v[:KEEP_ROWS] if isinstance(v, list) else v for k, v in body.items()}


def probe_one(api: KISOpenAPI, key: str) -> dict[str, Any]:
    overrides = {
        n: os.getenv("LOGIN_ID", "") for n in USER_ID_PARAMS if n in SPECS[key]["param_keys"]
    }
    params = build_request(key, overrides)
    started = time.monotonic()
    try:
        body = api.call(key, **params)
    except KISApiError as exc:
        return {"status": "kis_error", "msg_cd": exc.msg_cd, "msg": exc.msg[:120]}
    except (RequestException, TypeError, ValueError) as exc:
        return {"status": "error", "msg": f"{type(exc).__name__}: {str(exc)[:160]}"}
    FIXTURES.mkdir(parents=True, exist_ok=True)
    fixture = {"params": params, "body": _truncate(body)}
    (FIXTURES / f"{key}.json").write_text(json.dumps(fixture, ensure_ascii=False, indent=1))
    ms = round((time.monotonic() - started) * 1000)
    return {"status": "ok", "ms": ms, "outputs": _shape(body)}


def summary_prev() -> dict[str, Any]:
    return json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="probe just these keys")
    ap.add_argument("--retry-failed", action="store_true", help="only keys that failed last time")
    args = ap.parse_args()
    load_dotenv()
    samples: dict[str, dict[str, Any]] = json.loads(SAMPLES.read_text(encoding="utf-8"))
    failed_only = [k for k, v in summary_prev().items() if v.get("status") != "ok"]
    keys = args.only or (failed_only if args.retry_failed else sorted(samples))
    api = KISOpenAPI(env=os.getenv("TRADING_ENV") or "real", rate_per_second=PROBE_RATE)
    summary = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}
    for key in keys:
        summary[key] = probe_one(api, key)
        print(f"{summary[key]['status']:<10} {key}")
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=1, sort_keys=True))
    ok = sorted(k for k, v in summary.items() if v.get("status") == "ok")
    ALLOWLIST_PATH.write_text(json.dumps(ok, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
