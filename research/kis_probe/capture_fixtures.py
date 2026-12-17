"""Capture one real response per phase-1 KIS API into tests/fixtures/kis/ (run manually).

Uses KISOpenAPI(env="real"), which reuses the shared KISClient token cache, so no new
token is issued. Only read-only GET quotation APIs are called.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dotenv import load_dotenv

from kis_api import KISOpenAPI
from kis_api._client import KISApiError

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "kis"
SAMPLE_CODE = "005930"
# Low rate on purpose: this runs ad hoc, possibly while bots are active.
CAPTURE_RATE = 2.0


def _calls(base: str) -> dict[str, dict[str, Any]]:
    return {
        "investor_trade_by_stock_daily": {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": SAMPLE_CODE,
            "fid_input_date_1": base,
            "fid_org_adj_prc": "",
            "fid_etc_cls_code": "",
        },
        "inquire_investor_daily_by_market": {
            "fid_cond_mrkt_div_code": "U",
            "fid_input_iscd": "0001",
            "fid_input_date_1": base,
            "fid_input_iscd_1": "KSP",
            "fid_input_date_2": base,
            "fid_input_iscd_2": "0001",
        },
        "comp_program_trade_daily": {
            "fid_cond_mrkt_div_code": "J",
            "fid_mrkt_cls_code": "K",
            "fid_input_date_1": base,
            "fid_input_date_2": base,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="YYYYMMDD base date")
    args = ap.parse_args()
    load_dotenv()  # KISClient reads APP_KEY/SECRET_KEY from the project .env
    api = KISOpenAPI(env=os.getenv("TRADING_ENV", "real"), rate_per_second=CAPTURE_RATE)
    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    for method, params in _calls(args.date).items():
        try:
            body = getattr(api.domestic, method)(**params)
        except KISApiError as exc:
            print(f"[FAIL] {method}: {exc}")
            continue
        out = FIXTURE_DIR / f"{method}.json"
        out.write_text(json.dumps({"params": params, "body": body}, ensure_ascii=False, indent=1))
        sizes = {k: len(v) if isinstance(v, list) else 1 for k, v in body.items() if "output" in k}
        print(f"[OK]   {method}: {sizes} -> {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
