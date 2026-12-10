"""NUI2-VF-HARNESS S-A：320px 窄視窗量測（`tests/ui2_viewport/narrow320_shots.py`）的證據與判定守衛（tests-only，離線，不起瀏覽器）。

- 兄弟工具：不在 `MV.source_files()`（不影響 DEC-137 source_hash）、`MV.VIEWPORTS` 仍是 V1 三視窗（本 PR 未加第四個）。
- 判定只用既有 check id（⊆ `MV.THRESHOLDS`），不新增門檻；其餘既有判定只作資訊欄、不計 pass。
- 證據 JSON（Streamlit 1.59.2／1.56.0 各一份）：320 視窗、頁×場景全覆蓋（期望格由 SSOT 常數現算）、全數 pass、對外請求 0、
  明標「fixture-driven, not product evidence」。
- 判定函式有 teeth：兩個被判定的 check 任一失敗 ⇒ pass=False；只有未判定的 check 失敗 ⇒ 不影響 pass 但照實列出。
真瀏覽器重跑與突變（對每頁塞 600px 寬元素 ⇒ 38 態全紅）記在 PR 本文。
"""
from __future__ import annotations

import ast
import json
import pathlib

import pytest

from shared.ui2_contract.pages import MODE_LOOKUP, P4_ME, P4_TARGET, PAGE_IDS
from tests.fixtures.ui2_fake_contract import ACCOUNT_SIGNED_IN, ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE, SCENARIO_IDS, SCENARIO_LOADED
from tests.ui2_viewport import measure_viewport as MV
from tests.ui2_viewport import narrow320_shots as N

ROOT = pathlib.Path(__file__).resolve().parents[1]
_EVIDENCE = [ROOT / "docs/vnext/newui2_narrow320" / n
             for n in ("narrow320_measurements.json", "narrow320_measurements_streamlit156.json")]


def _expected_cells() -> set:
    cells = set()
    for sc in SCENARIO_IDS:
        for pid in PAGE_IDS:
            cells.add((pid, sc, "curated" if pid == P4_TARGET else None, ACCOUNT_SIGNED_IN if pid == P4_ME else None))
            if pid == P4_TARGET:
                cells.add((pid, sc, MODE_LOOKUP, None))
    for acct in (ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE):
        cells.add((P4_ME, SCENARIO_LOADED, None, acct))
    return cells


# ── 邊界：兄弟工具、不新增門檻 ─────────────────────────────────────────────
def test_tool_is_a_sibling_outside_source_hash_scope_and_v1_viewports_untouched():
    names = {p.name for p in MV.source_files(ROOT)}
    assert "narrow320_shots.py" not in names
    assert MV.VIEWPORTS == {"mobile": (390, 844), "desktop": (1440, 900), "desktop1280": (1280, 900)}
    assert N.NARROW_VIEWPORT[0] == 320 and N.NARROW_VIEWPORT[0] <= MV.MOBILE_MAX_W


def test_judged_checks_are_existing_thresholds_no_new_gate():
    ids = {t["id"] for t in MV.THRESHOLDS}
    assert set(N.JUDGED_CHECK_IDS) == {"no_horizontal_scroll", "nav_fixed_five_top"}
    assert set(N.JUDGED_CHECK_IDS) <= ids


_BANNED = ("requests", "httpx", "urllib3", "gspread", "oauth", "finmind", "yfinance", "secrets")


def test_tool_imports_no_network_or_data_or_secret_modules():
    tree = ast.parse((ROOT / "tests/ui2_viewport/narrow320_shots.py").read_text(encoding="utf-8"))
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods.append(n.module or "")
    assert not [m for m in mods if any(b in m.lower() for b in _BANNED) or m.startswith("src.")], mods


# ── 判定函式 teeth ────────────────────────────────────────────────────────
def test_judge_passes_when_no_judged_check_fails_and_keeps_other_failures_visible():
    j = N.judge_narrow({"no_horizontal_scroll": [], "nav_fixed_five_top": [], "p2_nav_margin_160": ["餘裕不足"]})
    assert j["pass"] is True and j["failures"] == {} and j["other_checks_not_judged"] == {"p2_nav_margin_160": ["餘裕不足"]}


@pytest.mark.parametrize("cid", N.JUDGED_CHECK_IDS)
def test_judge_fails_when_either_judged_check_fails(cid):
    j = N.judge_narrow({cid: ["x"], "no_horizontal_scroll": ["x"] if cid == "no_horizontal_scroll" else []})
    assert j["pass"] is False and cid in j["failures"]


def test_judge_ignores_unjudged_failures_for_pass_but_not_for_visibility():
    j = N.judge_narrow({"first_screen_within_usable_height": ["太高"]})
    assert j["pass"] is True and "first_screen_within_usable_height" in j["other_checks_not_judged"]


# ── 證據 JSON ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("path", _EVIDENCE, ids=lambda p: p.name)
def test_evidence_covers_every_cell_once_and_all_pass(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    res = d["results"]
    seen = [(r["page"], r["scenario"], r.get("mode"), r.get("account")) for r in res]
    assert len(seen) == len(set(seen)), "重複筆"
    assert set(seen) == _expected_cells(), (sorted(_expected_cells() - set(seen), key=str), sorted(set(seen) - _expected_cells(), key=str))
    assert all(r["viewport"] == {"w": 320, "h": 844} and r["viewport_name"] == "narrow320" for r in res)
    assert all(r["pass"] is True and r["failures"] == {} for r in res)
    assert d["summary"]["failed"] == [] and d["summary"]["states"] == len(res) == d["summary"]["passed"]


@pytest.mark.parametrize("path,ver", [(_EVIDENCE[0], "1.59.2"), (_EVIDENCE[1], "1.56.0")], ids=["st159", "st156"])
def test_evidence_meta_is_honest_fixture_driven_and_offline(path, ver):
    m = json.loads(path.read_text(encoding="utf-8"))["meta"]
    assert m["streamlit_version"] == ver and m["feed"] == "fake" and "not product evidence" in m["evidence_kind"]
    assert m["viewport"] == [320, 844] and set(m["judged_check_ids"]) == set(N.JUDGED_CHECK_IDS)
    assert m["external_requests"]["count"] == 0
    for k in ("git_sha", "generated_at", "playwright_version", "chromium_version"):
        assert m.get(k), k


@pytest.mark.parametrize("path", _EVIDENCE, ids=lambda p: p.name)
def test_evidence_judged_fields_really_hold_at_320(path):
    """不只信 pass 旗標：直接從記錄的原始量測重驗「無橫捲、五格導覽全在視窗內」。"""
    for r in json.loads(path.read_text(encoding="utf-8"))["results"]:
        h = r["hscroll"]
        for k in ("doc", "main"):
            assert h[k]["scrollWidth"] <= h[k]["clientWidth"] + 0.5, (r["page"], r["scenario"], k)
        assert not h["qa_clipped"] and not h.get("top1_clipped")
        nav = r["nav"]
        assert tuple(nav["labels"]) == MV.NAV_LABELS
        assert all(x <= 320 + 0.5 for x in nav["label_rights"]) and all(x >= -0.5 for x in nav["label_lefts"])


@pytest.mark.parametrize("path", _EVIDENCE, ids=lambda p: p.name)
def test_evidence_scope_note_says_320_is_supplementary_not_v1(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    assert d["meta"]["scope_note"] == N.SCOPE_NOTE
    assert "補充量測" in N.SCOPE_NOTE and "不屬 V1 核准三視窗" in N.SCOPE_NOTE


@pytest.mark.parametrize("path", _EVIDENCE, ids=lambda p: p.name)
def test_unjudged_real_failures_are_surfaced_in_summary_not_hidden(path):
    """未判定但真實為紅的既有判定必須彙整在 summary.unjudged_failures，且與逐筆資訊欄一致（不得只藏在逐筆裡）。"""
    d = json.loads(path.read_text(encoding="utf-8"))
    per_record = [(r["page"], r["scenario"], r.get("mode"), r.get("account"), r["other_checks_not_judged"])
                  for r in d["results"] if r["other_checks_not_judged"]]
    summ = [(x["page"], x["scenario"], x["mode"], x["account"], x["checks"]) for x in d["summary"]["unjudged_failures"]]
    assert summ == per_record
    assert all(set(c) <= {t["id"] for t in MV.THRESHOLDS} for *_h, c in summ)       # 只可能是既有 check id


def test_judge_reuses_the_existing_evaluate_implementation_not_a_copy():
    """判定函式直接取用 `MV.evaluate` 的輸出，不複製判準（避免兩套判準漂移）。"""
    src = (ROOT / "tests/ui2_viewport/narrow320_shots.py").read_text(encoding="utf-8")
    assert "MV.evaluate(m)" in src and "def evaluate" not in src and "THRESHOLDS" not in src.split("JUDGED_CHECK_IDS =")[1].split("\n")[0]
