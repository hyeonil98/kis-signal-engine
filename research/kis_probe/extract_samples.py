"""Extract sample call parameters from KIS official examples (AST only — never executed).

    python research/kis_probe/extract_samples.py <path-to>/open-trading-api/examples_llm

Writes kis_api/_samples.json: {"<pkg>.<method>": {param: value, ...}} for every
read-only REST API in our catalog. The official chk_*.py files call each API once
with realistic literal arguments; those literals are what we need to probe the API.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "kis_api" / "_catalog.json"
OUT = ROOT / "kis_api" / "_samples.json"
# Arguments that steer the sample harness itself, not the API request.
HARNESS_ARGS = frozenset({"env_dv", "dataframe", "dataframe1", "dataframe2", "dataframe3",
                          "tr_cont", "depth", "max_depth"})  # fmt: skip


def is_collectable(spec: dict[str, Any]) -> bool:
    return spec["http"] == "GET" and not spec["ws"] and "/trading/" not in spec["path"]


def _literal_kwargs(call: ast.Call) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kw in call.keywords:
        if kw.arg and kw.arg not in HARNESS_ARGS and isinstance(kw.value, ast.Constant):
            out[kw.arg] = kw.value.value
    return out


def sample_call(chk_file: Path, method: str) -> dict[str, Any] | None:
    """Keyword literals of the first `method(...)` call inside `main()`."""
    tree = ast.parse(chk_file.read_text(encoding="utf-8"))
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"):
            continue
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == method:
                return _literal_kwargs(node)
    return None


def main() -> int:
    examples = Path(sys.argv[1])
    catalog: dict[str, dict[str, Any]] = json.loads(CATALOG.read_text(encoding="utf-8"))
    samples: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    for key, spec in sorted(catalog.items()):
        if not is_collectable(spec):
            continue
        chk = examples / spec["pkg"] / spec["method"] / f"chk_{spec['method']}.py"
        found = sample_call(chk, spec["method"]) if chk.exists() else None
        if found is None:
            missing.append(key)
        else:
            samples[key] = found
    OUT.write_text(json.dumps(samples, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"samples {len(samples)} / missing {len(missing)}: {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
