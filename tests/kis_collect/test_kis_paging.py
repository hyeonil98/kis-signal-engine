"""Following KIS continuation (tr_cont + ctx_area_*) for list APIs."""

from __future__ import annotations

from typing import Any

from batch_scripts.kis_generic import fetch_all_pages


def test_follows_pages_and_concatenates_lists() -> None:
    pages = [
        ({"rt_cd": "0", "output1": [{"a": 1}], "output2": {"sum": 9},
          "ctx_area_fk100": "F1", "ctx_area_nk100": "N1"}, "F"),
        ({"rt_cd": "0", "output1": [{"a": 2}], "output2": {"sum": 9},
          "ctx_area_fk100": "F2", "ctx_area_nk100": "N2"}, "D"),
    ]  # fmt: skip
    sent: list[tuple[dict[str, Any], str]] = []

    def request(params: dict[str, Any], tr_cont: str) -> tuple[dict[str, Any], str]:
        sent.append((dict(params), tr_cont))
        return pages[len(sent) - 1]

    body = fetch_all_pages(request, {"X": "1"}, max_pages=5)
    assert body["output1"] == [{"a": 1}, {"a": 2}]
    assert body["output2"] == {"sum": 9}
    assert sent[0] == ({"X": "1"}, "")
    assert sent[1][1] == "N"
    assert sent[1][0]["CTX_AREA_NK100"] == "N1" and sent[1][0]["CTX_AREA_FK100"] == "F1"


def test_stops_at_max_pages() -> None:
    calls = 0

    def request(params: dict[str, Any], tr_cont: str) -> tuple[dict[str, Any], str]:
        nonlocal calls
        calls += 1
        return {"output": [{"i": calls}], "ctx_area_nk": str(calls)}, "M"

    body = fetch_all_pages(request, {}, max_pages=3)
    assert calls == 3 and len(body["output"]) == 3


def test_cursor_padding_is_stripped() -> None:
    # KIS pads cursors with blanks; sent back as-is they exceed the field size (OPSQ2002).
    sent: list[dict[str, Any]] = []

    def request(params: dict[str, Any], tr_cont: str) -> tuple[dict[str, Any], str]:
        sent.append(dict(params))
        return {"output": [{}], "ctx_area_nk100": "key   "}, ("M" if len(sent) == 1 else "D")

    fetch_all_pages(request, {}, max_pages=3)
    assert sent[1]["CTX_AREA_NK100"] == "key"
