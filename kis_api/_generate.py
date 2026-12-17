"""KIS 국내주식·해외주식 API 클라이언트 생성기.

공식 샘플(`korea/examples_llm/`)을 **AST 로 읽어** 스펙을 뽑고, 그 스펙으로
호출 메서드를 만들어 낸다. 손으로 옮겨 적지 않는 이유는 두 가지다.

  1. 236개를 손으로 적으면 오타가 반드시 섞이고, 그 오타는 에러가 아니라
     **엉뚱한 응답**으로 돌아온다 (경로와 TR 을 다른 행에서 가져오는 종류의 실수).
  2. KIS 가 샘플을 갱신하면 다시 돌리기만 하면 된다.

뽑아내는 것:
  · API_URL           — 호출 경로
  · 함수 시그니처       — 파라미터 이름·필수 여부·기본값·설명(줄 끝 주석)
  · params 딕셔너리     — 파이썬 인자 → KIS 파라미터 키 매핑 (대문자 규칙을 추측하지 않는다)
  · tr_id 분기         — `if env_dv == "real"` 같은 조건별 TR ID
  · postFlag           — GET/POST 구분

생성물:
  korea/kis_api/_catalog.py   스펙 데이터 (236개)
  korea/kis_api/domestic.py   [국내주식] REST 메서드
  korea/kis_api/overseas.py   [해외주식] REST 메서드
  korea/kis_api/realtime.py   실시간(WebSocket) TR 레지스트리

사용:
    python korea/kis_api/_generate.py
"""

from __future__ import annotations

import ast
import io
import json
import keyword
import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KOREA = os.path.join(ROOT, "korea")
LLM_DIR = os.path.join(KOREA, "examples_llm")
CATALOG_JSON = os.path.join(ROOT, "docs", "kis-api-catalog.json")
OUT_DIR = os.path.join(KOREA, "kis_api")

SCOPE_PREFIXES = ("[국내주식]", "[해외주식]")
MODULES = {"[국내주식]": "domestic", "[해외주식]": "overseas"}


# ── 소스 읽기 ────────────────────────────────────────────────────────────────

def read_text(path: str) -> str:
    raw = open(path, "rb").read()
    for enc in ("utf-8", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def sample_path(pkg: str, method: str) -> str | None:
    d = os.path.join(LLM_DIR, pkg, method)
    p = os.path.join(d, method + ".py")
    if os.path.exists(p):
        return p
    cands = [
        os.path.join(d, f)
        for f in sorted(os.listdir(d))
        if f.endswith(".py") and not f.startswith("chk_")
    ] if os.path.isdir(d) else []
    return cands[0] if cands else None


# ── AST 추출 ────────────────────────────────────────────────────────────────

def pick_function(tree: ast.Module, method: str) -> ast.FunctionDef | None:
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    for f in funcs:
        if f.name == method:
            return f
    for f in funcs:
        if f.name not in ("main", "_main"):
            return f
    return None


def arg_comments(src: str, func: ast.FunctionDef) -> dict:
    """시그니처 줄 끝 주석에서 파라미터 설명을 줍는다."""
    lines = src.split("\n")
    out = {}
    start = func.lineno - 1
    for line in lines[start:start + 80]:
        m = re.match(r"\s*([a-z_][a-z0-9_]*)\s*:?[^#]*#\s*(.+?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
        if line.rstrip().endswith(":") and ")" in line:
            break
    return out


def extract_params_map(func: ast.FunctionDef) -> dict:
    """`params = {"FID_...": fid_...}` 에서 인자 → KIS 키 매핑을 뽑는다.

    대문자 변환 규칙을 추측하지 않는다. 실제로 `auth`/`excd` 처럼 규칙이 다른
    API 가 있고, 추측하면 조용히 틀린 키를 보내게 된다.
    """
    mapping = {}
    literals = {}
    for node in ast.walk(func):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id in ("params", "body", "data")
                   for t in node.targets):
            continue
        if not isinstance(node.value, ast.Dict):
            continue
        for k, v in zip(node.value.keys, node.value.values):
            if not isinstance(k, ast.Constant) or not isinstance(k.value, str):
                continue
            if isinstance(v, ast.Name):
                mapping.setdefault(v.id, k.value)
            elif isinstance(v, ast.Constant) and isinstance(v.value, str):
                literals.setdefault(k.value, v.value)
    return {"map": mapping, "literals": literals}


def _cond_pairs(test: ast.expr) -> list | None:
    """`env_dv == "real"` / `a == "x" and b == "y"` → [(name, value), ...]"""
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
        acc = []
        for v in test.values:
            part = _cond_pairs(v)
            if part is None:
                return None
            acc += part
        return acc
    if (isinstance(test, ast.Compare) and len(test.ops) == 1
            and isinstance(test.ops[0], ast.Eq)
            and isinstance(test.left, ast.Name)
            and isinstance(test.comparators[0], ast.Constant)
            and isinstance(test.comparators[0].value, str)):
        return [(test.left.id, test.comparators[0].value)]
    return None


def extract_tr_rules(func: ast.FunctionDef) -> list:
    """tr_id 대입을 감싸고 있는 조건과 함께 모은다 → [{"when": {...}, "tr": "..."}]"""
    rules = []

    def walk(body: list, conds: dict, unknown: bool):
        for node in body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if (isinstance(t, ast.Name) and t.id in ("tr_id", "ptr_id")
                            and isinstance(node.value, ast.Constant)
                            and isinstance(node.value.value, str)):
                        rules.append({"when": dict(conds), "tr": node.value.value,
                                      "fuzzy": unknown})
            elif isinstance(node, ast.If):
                pairs = _cond_pairs(node.test)
                sub = dict(conds)
                unk = unknown
                if pairs:
                    sub.update(dict(pairs))
                else:
                    unk = True
                walk(node.body, sub, unk)
                walk(node.orelse, conds, True)
            elif isinstance(node, (ast.For, ast.While, ast.Try, ast.With)):
                walk(node.body, conds, unknown)
                walk(getattr(node, "orelse", []) or [], conds, unknown)
                walk(getattr(node, "finalbody", []) or [], conds, unknown)
                for h in getattr(node, "handlers", []) or []:
                    walk(h.body, conds, unknown)
    walk(func.body, {}, False)
    # 같은 조건이 여러 번 나오면 처음 것만 남긴다
    seen, out = set(), []
    for r in rules:
        key = (json.dumps(r["when"], sort_keys=True), r["tr"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def extract(entry: dict) -> dict | None:
    path_py = sample_path(entry["pkg"], entry["method"])
    if not path_py:
        return None
    src = read_text(path_py)
    tree = ast.parse(src)
    func = pick_function(tree, entry["method"])
    if func is None:
        return None

    url = ""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in ("API_URL", "URL_API", "API_PATH"):
                    if isinstance(node.value, ast.Constant):
                        url = node.value.value

    comments = arg_comments(src, func)
    args = func.args.args
    defaults = list(func.args.defaults)
    pad = [None] * (len(args) - len(defaults))
    params = []
    for a, d in zip(args, pad + defaults):
        if a.arg == "self":
            continue
        default = None
        if d is not None:
            default = d.value if isinstance(d, ast.Constant) else None
        desc = comments.get(a.arg, "")
        # 주석이 이미 "[필수]" 를 달고 있는 경우가 있다. 표시는 required 로 하므로 지운다.
        desc = re.sub(r"^\s*\[필수\]\s*", "", desc)
        params.append({
            "name": a.arg,
            "required": d is None,
            "default": default,
            "desc": desc,
        })

    pmap = extract_params_map(func)
    rules = extract_tr_rules(func)
    is_post = "postFlag=True" in src or "postFlag = True" in src

    doc = ast.get_docstring(func) or ""
    summary = ""
    for line in doc.split("\n"):
        line = line.strip()
        if line:
            summary = line
            break

    return {
        "key": "%s.%s" % (entry["pkg"], entry["method"]),
        "pkg": entry["pkg"],
        "method": entry["method"],
        "name": entry["name"],
        "group": entry["group"],
        "ws": entry["ws"],
        "path": url or entry["path"],
        "http": "POST" if is_post else "GET",
        "tr_rules": rules,
        "trs": entry["trs"],
        "params": params,
        "param_keys": pmap["map"],
        "fixed": pmap["literals"],
        "summary": summary,
        "sample": "examples_llm/%s/%s" % (entry["pkg"], entry["method"]),
    }


# ── 코드 생성 ────────────────────────────────────────────────────────────────

HEADER = '''"""%s

**이 파일은 생성됐다. 직접 고치지 말 것** — `python korea/kis_api/_generate.py` 가 다시 만든다.
원본은 KIS 공식 샘플 `korea/examples_llm/` 이다.
"""

from __future__ import annotations

from kis_api._client import KISOpenAPIBase
'''


def py_name(spec: dict, dupes: set, primary: str) -> str:
    """이름이 겹치면 **주 패키지가 아닌 쪽에만** 접두사를 붙인다.

    둘 다 붙이면 가장 많이 쓰는 `inquire_price`(주식현재가 시세)가
    `domestic_stock_inquire_price` 가 되어 버린다. 곁다리(ELW·ETF/ETN)를 비킨다.
    """
    n = spec["method"]
    if n in dupes and spec["pkg"] != primary:
        n = "%s_%s" % (spec["pkg"], n)
    if keyword.iskeyword(n):
        n += "_"
    return n


# 샘플이 자기 편의로 둔 인자들. KIS 파라미터가 아니므로 시그니처에서 뺀다.
#   env_dv            실전/모의 — 세션이 안다
#   tr_cont/dataframe/depth/max_depth   샘플의 연속조회 재귀 plumbing
CONTROL_ARGS = {"env_dv", "tr_cont", "dataframe", "depth", "max_depth", "tr_type"}

# 계좌번호는 세션이 채운다 (비워 두면 .env 의 ACCOUNT_NUMBER 에서 온다)
ACCOUNT_ARGS = {"cano", "acnt_prdt_cd"}


def method_params(spec: dict) -> tuple:
    """시그니처에 남길 인자와, 그중 실제로 전송할 인자를 가른다.

    전송 대상은 **샘플의 params/body 딕셔너리에 실제로 들어간 인자만**이다.
    `ord_dv`(매수/매도) 처럼 TR 을 고르기만 하는 인자는 시그니처에는 남기되
    페이로드에는 넣지 않는다 — 넣으면 KIS 가 모르는 키를 받게 된다.
    """
    keys = spec["param_keys"]
    selectors = {k for rule in spec["tr_rules"] for k in (rule.get("when") or {})}
    sig, send = [], []
    for p in spec["params"]:
        name = p["name"]
        if name in CONTROL_ARGS:
            continue
        mapped = keys.get(name) if keys else name.upper()
        if mapped is None and name not in selectors:
            continue                      # 샘플 내부용 인자
        sig.append(p)
        if mapped is not None:
            send.append((mapped, name))
    return sig, send


def gen_method(spec: dict, name: str) -> str:
    sig_params, send = method_params(spec)

    # 파이썬은 기본값 있는 인자를 뒤에 요구한다. 샘플 순서를 유지하되 필수를 앞으로 모은다.
    required, optional = [], []
    for p in sig_params:
        if p["required"] and p["name"] not in ACCOUNT_ARGS:
            required.append("%s: str" % p["name"])
        else:
            default = p["default"]
            optional.append("%s: str = %r" % (p["name"], "" if default is None else default))
    sig = required + optional

    body_items = ['            %r: %s,' % (key, arg) for key, arg in send]
    mapped_keys = {key for key, _ in send}
    for k, v in sorted(spec["fixed"].items()):
        if k not in mapped_keys:
            body_items.append('            %r: %r,' % (k, v))

    doc = [spec["name"]]
    if spec["summary"] and spec["summary"] != spec["name"]:
        doc += ["", spec["summary"][:200]]
    doc += ["", "%s `%s`" % (spec["http"], spec["path"])]
    trs = " / ".join(sorted({r["tr"] for r in spec["tr_rules"]} or set(spec["trs"])))
    doc.append("TR: %s" % (trs or "—"))
    doc.append("샘플: korea/%s" % spec["sample"])
    if any(p["desc"] for p in sig_params):
        doc += ["", "Args:"]
        for p in sig_params:
            mark = "[필수] " if p["required"] and p["name"] not in ACCOUNT_ARGS else ""
            note = " (비우면 .env 계좌)" if p["name"] in ACCOUNT_ARGS else ""
            doc.append("    %s: %s%s%s" % (p["name"], mark, p["desc"], note))

    docstring = "\n".join(("        " + d).rstrip() for d in doc).lstrip()
    args = ", ".join(["self"] + sig)
    payload = "\n".join(body_items) if body_items else "            # 파라미터 없음"

    # TR 을 고르기만 하는 인자(ord_dv 등)는 페이로드가 아니라 선택자로 넘긴다
    selectors = [p["name"] for p in sig_params
                 if p["name"] not in {k for k, _ in send}
                 and p["name"] not in [a for _, a in send]]
    if selectors:
        sel = ", ".join("%r: %s" % (s, s) for s in selectors)
        tail = ', {%s})' % sel
    else:
        tail = ')'
    return (
        '    def %s(%s) -> dict:\n'
        '        """%s\n        """\n'
        '        return self._call(%r, {\n%s\n        }%s\n'
        % (name, args, docstring, spec["key"], payload, tail)
    )


def gen_module(specs: list, title: str) -> str:
    names = Counter(s["method"] for s in specs)
    dupes = {k for k, v in names.items() if v > 1}
    primary = "domestic_stock" if "국내" in title else "overseas_stock"
    cls = "DomesticStockAPI" if "국내" in title else "OverseasStockAPI"
    out = [HEADER % title, "", "", "class %s(KISOpenAPIBase):" % cls,
           '    """%s — %d개. 메서드 이름은 KIS 공식 샘플의 함수명과 같다."""\n'
           % (title, len(specs))]
    for s in sorted(specs, key=lambda s: (s["group"], s["method"])):
        out.append(gen_method(s, py_name(s, dupes, primary)))
    return "\n".join(out)


def gen_realtime(specs: list) -> str:
    lines = ['"""KIS 실시간(WebSocket) 시세 — 국내주식·해외주식 %d종.' % len(specs),
             "",
             "**이 파일은 생성됐다. 직접 고치지 말 것** — `python korea/kis_api/_generate.py`.",
             "",
             "REST 와 달리 구독/해지 프레임을 웹소켓으로 보낸다. 프레임 모양은 공통이고,",
             "다른 것은 `tr_id` 와 `tr_key`(보통 종목코드) 뿐이다.",
             '"""',
             "",
             "from __future__ import annotations",
             "",
             "REALTIME: dict[str, dict] = {"]
    # 국내와 해외에 같은 함수명이 있다(ccnl_notice). 겹치면 pkg 를 붙여 가른다 —
    # 키가 겹치면 dict 가 조용히 하나를 덮어써서 33개가 32개가 된다.
    dupes = {k for k, v in Counter(s["method"] for s in specs).items() if v > 1}
    for s in sorted(specs, key=lambda s: (s["group"], s["method"])):
        tr = (sorted({r["tr"] for r in s["tr_rules"]}) or s["trs"] or [""])[0]
        key = "%s_%s" % (s["pkg"], s["method"]) if s["method"] in dupes else s["method"]
        lines.append("    %r: {" % key)
        lines.append("        'name': %r," % s["name"])
        lines.append("        'tr_id': %r," % tr)
        lines.append("        'group': %r," % s["group"])
        lines.append("        'sample': %r," % ("korea/" + s["sample"]))
        lines.append("    },")
    lines += ["}", "", "",
              "def subscribe_frame(api: str, tr_key: str, approval_key: str,",
              "                    subscribe: bool = True) -> dict:",
              '    """구독(또는 해지) 프레임을 만든다. 실제 전송은 호출자가 한다.',
              "",
              "    전송은 일부러 하지 않는다 — 이 저장소의 웹소켓 연결 관리(재접속·",
              "    구독 한도·복호화)는 서비스마다 다르고, 프레임 조립만 공유하면 충분하다.",
              '    """',
              "    spec = REALTIME.get(api)",
              "    if spec is None:",
              "        raise KeyError('알 수 없는 실시간 API: %s' % api)",
              "    if not tr_key:",
              "        raise ValueError('tr_key(종목코드)는 비울 수 없다')",
              "    return {",
              "        'header': {",
              "            'approval_key': approval_key,",
              "            'custtype': 'P',",
              "            'tr_type': '1' if subscribe else '2',",
              "            'content-type': 'utf-8',",
              "        },",
              "        'body': {'input': {'tr_id': spec['tr_id'], 'tr_key': tr_key}},",
              "    }",
              ""]
    return "\n".join(lines)


CATALOG_LOADER = '''"""KIS 국내주식·해외주식 API 스펙 로더.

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
'''


def gen_catalog(specs: list) -> tuple:
    slim = []
    for s in specs:
        row = {k: s[k] for k in
               ("key", "pkg", "method", "name", "group", "ws", "path", "http",
                "tr_rules", "trs", "param_keys", "fixed", "sample")}
        row["params"] = [{kk: p[kk] for kk in ("name", "required", "default", "desc")}
                         for p in s["params"]]
        slim.append(row)
    return (json.dumps({s["key"]: s for s in slim}, ensure_ascii=False, indent=1),
            CATALOG_LOADER)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    catalog = json.load(io.open(CATALOG_JSON, encoding="utf-8"))
    scope = [c for c in catalog if c["group"].startswith(SCOPE_PREFIXES)]

    specs, failed = [], []
    for entry in scope:
        s = extract(entry)
        if s is None:
            failed.append(entry["key"] if "key" in entry else entry["method"])
            continue
        specs.append(s)

    rest = [s for s in specs if not s["ws"]]
    ws = [s for s in specs if s["ws"]]
    dom = [s for s in rest if s["group"].startswith("[국내주식]")]
    ovs = [s for s in rest if s["group"].startswith("[해외주식]")]

    os.makedirs(OUT_DIR, exist_ok=True)
    data, loader = gen_catalog(specs)
    io.open(os.path.join(OUT_DIR, "_catalog.json"), "w", encoding="utf-8", newline="\n").write(data)
    io.open(os.path.join(OUT_DIR, "_catalog.py"), "w", encoding="utf-8", newline="\n").write(loader)
    io.open(os.path.join(OUT_DIR, "domestic.py"), "w", encoding="utf-8", newline="\n").write(
        gen_module(dom, "[국내주식] KIS Open API"))
    io.open(os.path.join(OUT_DIR, "overseas.py"), "w", encoding="utf-8", newline="\n").write(
        gen_module(ovs, "[해외주식] KIS Open API"))
    io.open(os.path.join(OUT_DIR, "realtime.py"), "w", encoding="utf-8", newline="\n").write(
        gen_realtime(ws))

    print("생성 완료: 국내주식 REST %d · 해외주식 REST %d · 실시간 %d (합계 %d)"
          % (len(dom), len(ovs), len(ws), len(specs)))
    noparam = [s["key"] for s in rest if not s["param_keys"] and s["params"]]
    if noparam:
        print("파라미터 키 매핑을 못 찾은 API %d개 (대문자 규칙으로 폴백): %s"
              % (len(noparam), ", ".join(noparam[:8])))
    notr = [s["key"] for s in specs if not s["tr_rules"] and not s["trs"]]
    if notr:
        print("TR 을 못 찾은 API: %s" % ", ".join(notr))
    if failed:
        print("샘플을 못 읽은 API: %s" % ", ".join(failed))


if __name__ == "__main__":
    main()
