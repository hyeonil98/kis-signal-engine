"""KIS 국내주식·해외주식 API 스펙 로더.

스펙 자체는 `_catalog.json` 에 있다 (생성물 — `python korea/kis_api/_generate.py`).
파이썬 리터럴로 구우면 40만 자짜리 소스가 되어 diff 도 import 도 무거워진다.
"""

from __future__ import annotations

import io
import json
import os

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_catalog.json")

with io.open(_PATH, encoding="utf-8") as _f:
    SPECS: dict = json.load(_f)
