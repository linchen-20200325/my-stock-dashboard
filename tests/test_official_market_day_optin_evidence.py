"""tests/test_official_market_day_optin_evidence.py — 「大盤當日資料」opt-in 態（UI2_OFFICIAL_MARKET_DAY=1＋loopback＋Real 軸＋假 transport）的真瀏覽器量測證據檔的 meta 與結構釘死（R23.172）。

證據檔：`docs/vnext/newui2_realfeed/official_market_day_optin_measurements.json`（兩個 Streamlit 版本 × 390／1280／1440 × 10 場景（O-1b 增 ohlc_failed／ohlc_mismatch））。
數值由 `official_market_day_optin_tools/` 下的工具（副檔名 `.txt` 保存，不參與匯入）對真瀏覽器機器彙整，**非手寫**；本檔只釘住：
meta（source_hash 為現算值、git_sha 為 40 碼且與 DEC-137 Real 軸證據同一個 commit、Streamlit 版本）、覆蓋範圍（3×10）、每一項檢查皆通過、瀏覽器對外請求 0、
工具檔的 sha256 與證據記錄一致。⚠️ 本檔**不會**重跑瀏覽器；「現算 source_hash 與證據相同」只證明量測後 `src/ui2`／`app_ui2.py`／量測腳本沒再改過。
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

from tests.ui2_viewport import measure_viewport as MV

ROOT = Path(__file__).resolve().parent.parent
EVID_DIR = ROOT / "docs" / "vnext" / "newui2_realfeed"
EVID = EVID_DIR / "official_market_day_optin_measurements.json"
TOOLS_DIR = EVID_DIR / "official_market_day_optin_tools"
DEC137_REAL = EVID_DIR / "viewport_measurements.json"
VIEWPORTS = {"390", "1280", "1440"}
SCENARIOS = {"ok_neg", "ok_pos", "ok_big", "stale", "no_data", "failed", "rejected", "invalid", "ohlc_failed", "ohlc_mismatch"}
#: O-1b：一次點按的上游 GET 總數（每個場景）。FMTQIK 有可顯示收盤才發第二個請求（開高低收端點）；FMTQIK 失敗／空／無效／被拒 → 不發第二個（共 1）。
EXPECTED_CALLS = {"ok_neg": 2, "ok_pos": 2, "ok_big": 2, "stale": 2, "ohlc_failed": 2, "ohlc_mismatch": 2,
                  "no_data": 1, "failed": 1, "rejected": 1, "invalid": 1}
CHECKS = {"calls_before_click_is_0", "upstream_calls_on_first_click_match_scenario", "ohlc_line_matches_scenario", "second_click_adds_no_call", "navigation_roundtrip_adds_no_call",
          "result_gone_after_roundtrip", "no_document_overflow", "box_inside_viewport", "no_clipped_elements", "no_text_overflow",
          "no_overlap_with_neighbours", "after_core_cards_before_onebrain", "no_html_links_in_block", "single_block_single_onebrain",
          "button_present_before_click"}
_SHA40 = re.compile(r"[0-9a-f]{40}")


def check_optin_evidence(data: dict, *, current_source_hash: str, dec137_git_sha: str, tool_hashes: dict) -> list[str]:
    bad: list[str] = []
    if data.get("schema") != "official_market_day_optin_measurements/2":
        bad.append("schema 不符")
    vers = data.get("versions", {})
    if sorted(v[:5] for v in vers) != ["1.56.", "1.59."]:
        bad.append(f"版本集合不符：{sorted(vers)}")
    if data.get("tools") != tool_hashes:
        bad.append("工具檔 sha256 與證據記錄不一致")
    for ver, x in vers.items():
        meta = x.get("meta", {})
        for k in ("git_sha", "source_hash", "generated_at", "playwright_version", "chromium_version", "streamlit_version"):
            if not meta.get(k):
                bad.append(f"{ver}: meta 缺 {k}")
        if meta.get("streamlit_version") != ver:
            bad.append(f"{ver}: streamlit_version 與鍵不符")
        if not _SHA40.fullmatch(str(meta.get("git_sha", ""))):
            bad.append(f"{ver}: git_sha 不是 40 碼小寫十六進位")
        if meta.get("git_sha") != dec137_git_sha:
            bad.append(f"{ver}: git_sha 與 DEC-137 Real 軸證據不是同一個 commit")
        if meta.get("source_hash") != current_source_hash:
            bad.append(f"{ver}: 證據過期（source_hash 不符），請重跑量測")
        if x.get("browser_blocked_non_loopback_requests") != 0:
            bad.append(f"{ver}: 瀏覽器對外請求不是 0")
        if x.get("upstream_calls_are_fake_transport_only") is not True:
            bad.append(f"{ver}: 未標明只走假 transport")
        states = x.get("states", [])
        if {(s.get("viewport"), s.get("scenario")) for s in states} != {(v, s) for v in VIEWPORTS for s in SCENARIOS} or len(states) != 30:
            bad.append(f"{ver}: 覆蓋範圍不是 3 視窗 × 10 場景")
        if x.get("n_states") != len(states) or x.get("all_pass") is not True:
            bad.append(f"{ver}: n_states／all_pass 不符")
        for s in states:
            if set(s.get("checks", {})) != CHECKS:
                bad.append(f"{ver} {s.get('viewport')}/{s.get('scenario')}: 檢查項集合不符")
            fails = [k for k, ok in s.get("checks", {}).items() if ok is not True]
            if fails or s.get("all_checks_pass") is not True:
                bad.append(f"{ver} {s.get('viewport')}/{s.get('scenario')}: 檢查未過 {fails}")
            e = EXPECTED_CALLS.get(s.get("scenario"))
            if e is None or s.get("calls") != {"before_click": 0, "after_click1": e, "after_click2": e, "after_roundtrip": e}:
                bad.append(f"{ver} {s.get('viewport')}/{s.get('scenario')}: 上游呼叫數不是 0／{e}／{e}／{e}（每端點至多 1 次）")
    return bad


def _inputs():
    data = json.loads(EVID.read_text(encoding="utf-8"))
    dec = json.loads(DEC137_REAL.read_text(encoding="utf-8"))["meta"]["git_sha"]
    tools = {p.name[:-4]: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(TOOLS_DIR.glob("*.py.txt"))}
    return data, dict(current_source_hash=MV.source_hash(ROOT), dec137_git_sha=dec, tool_hashes=tools)


def test_the_optin_evidence_is_fresh_complete_and_all_checks_pass():
    data, kw = _inputs()
    assert check_optin_evidence(data, **kw) == []


def test_both_streamlit_versions_are_present():
    data, _ = _inputs()
    assert sorted(data["versions"]) == ["1.56.0", "1.59.2"]


def test_the_tools_are_kept_as_text_and_not_importable_python():
    names = sorted(p.name for p in TOOLS_DIR.iterdir())
    assert names == ["launcher.py.txt", "md_evidence.py.txt", "mdbrowse.py.txt"]
    assert not list(TOOLS_DIR.glob("*.py"))


@pytest.mark.parametrize("label,mutate", [
    ("source_hash 過期", lambda d: d["versions"]["1.59.2"]["meta"].update(source_hash="0" * 64)),
    ("git_sha 不是 40 碼", lambda d: d["versions"]["1.56.0"]["meta"].update(git_sha="d19fd8ed")),
    ("git_sha 與 DEC-137 不同", lambda d: d["versions"]["1.56.0"]["meta"].update(git_sha="1" * 40)),
    ("瀏覽器對外請求 ≠ 0", lambda d: d["versions"]["1.59.2"].update(browser_blocked_non_loopback_requests=1)),
    ("某一檢查未過", lambda d: d["versions"]["1.59.2"]["states"][0]["checks"].update(no_document_overflow=False)),
    ("少一個場景", lambda d: d["versions"]["1.56.0"]["states"].pop()),
    ("上游呼叫數不對", lambda d: d["versions"]["1.56.0"]["states"][3]["calls"].update(after_click2=3)),
    ("成功場景只有 1 次呼叫（少了開高低收端點）", lambda d: next(x for x in d["versions"]["1.56.0"]["states"] if x["scenario"] == "ok_neg")["calls"].update(after_click1=1, after_click2=1, after_roundtrip=1)),
    ("FMTQIK 失敗卻發了第二個請求", lambda d: next(x for x in d["versions"]["1.56.0"]["states"] if x["scenario"] == "failed")["calls"].update(after_click1=2, after_click2=2, after_roundtrip=2)),
    ("少一個版本", lambda d: d["versions"].pop("1.56.0")),
    ("工具 sha 被改", lambda d: d["tools"].update({"mdbrowse.py": "0" * 64})),
    ("streamlit_version 與鍵不符", lambda d: d["versions"]["1.59.2"]["meta"].update(streamlit_version="1.56.0")),
])
def test_the_checker_has_teeth(label, mutate):
    data, kw = _inputs()
    bad = copy.deepcopy(data)
    mutate(bad)
    assert check_optin_evidence(bad, **kw), label
