"""NUI2-VF-HARNESS S-B：Real 狀態夾具 × 五頁 × 三視窗量測（`tests/ui2_viewport/real_states_shots.py`）的證據與覆蓋守衛（tests-only，離線）。

- 兄弟工具：不在 `MV.source_files()`；`MV.VIEWPORTS` 仍是 V1 三視窗；狀態組態 ⊆ `wired_status_launcher.CASES`（不改 launcher）。
- 證據（Streamlit 1.59.2／1.56.0 各一份）：每個狀態 × 視窗 × 頁各一筆（標的另有 lookup、手機寬另有市場 stress；期望格由 SSOT 常數現算）、
  全數 pass（判定＝既有 `MV.evaluate` 全部 check）、對外請求 0、meta 誠實（Real 狀態夾具覆寫，非產品驗收）。
- 狀態夾具確實不同：各組態的畫面指紋不得全部相同（防「五個組態其實量到同一個畫面」）。
"""
from __future__ import annotations

import ast
import collections
import hashlib
import json
import pathlib

import pytest

from shared.ui2_contract.pages import MODE_LOOKUP, P4_MARKET, P4_TARGET, PAGE_IDS, SCENARIO_REAL
from tests.ui2_viewport import measure_viewport as MV
from tests.ui2_viewport import real_states_shots as R

ROOT = pathlib.Path(__file__).resolve().parents[1]
_EVIDENCE = [(ROOT / "docs/vnext/newui2_real_states" / n, ver) for n, ver in
             (("real_states_measurements.json", "1.59.2"), ("real_states_measurements_streamlit156.json", "1.56.0"))]


def _launcher_cases() -> tuple:
    """`wired_status_launcher` 在 import 時會 runpy app_ui2，不能 import；以 AST 讀 `CASES` 常數。"""
    tree = ast.parse((ROOT / "tests/ui2_viewport/wired_status_launcher.py").read_text(encoding="utf-8"))
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CASES" for t in n.targets):
            return tuple(ast.literal_eval(n.value))
    raise AssertionError("找不到 wired_status_launcher.CASES")


def expected_cells(cases=None, viewports=None, pages=None) -> set:
    cases = R.STATE_CASES if cases is None else cases
    viewports = MV.VIEWPORTS if viewports is None else viewports
    pages = PAGE_IDS if pages is None else pages
    cells = set()
    for c in cases:
        for vp, (vw, _h) in viewports.items():
            for pid in pages:
                cells.add((c, vp, pid, "curated" if pid == P4_TARGET else None))
                if pid == P4_TARGET:
                    cells.add((c, vp, pid, MODE_LOOKUP))
                if pid == P4_MARKET and vw <= MV.MOBILE_MAX_W:
                    cells.add((c, vp, P4_MARKET, "stress"))
    return cells


def gaps(results: list, expected: set) -> dict:
    seen = collections.Counter((r["case"], r["viewport_name"], r["page"], r.get("mode")) for r in results)
    return {"missing": sorted(expected - set(seen), key=str), "unexpected": sorted(set(seen) - expected, key=str),
            "duplicated": sorted((k for k, n in seen.items() if n > 1), key=str)}


def _load(p: pathlib.Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


# ── 邊界：兄弟工具、不改 launcher、不新增門檻 ─────────────────────────────
def test_tool_is_a_sibling_outside_source_hash_scope_and_v1_viewports_untouched():
    assert "real_states_shots.py" not in {p.name for p in MV.source_files(ROOT)}
    assert MV.VIEWPORTS == {"mobile": (390, 844), "desktop": (1440, 900), "desktop1280": (1280, 900)}


def test_state_cases_are_a_subset_of_the_existing_launcher_cases_and_cover_the_five_states():
    assert set(R.STATE_CASES) <= set(_launcher_cases())
    assert set(R.STATE_CASES) == {"loaded", "stale", "missing", "unavailable", "degraded"}


_BANNED = ("requests", "httpx", "urllib3", "gspread", "oauth", "finmind", "yfinance", "secrets")


def test_tool_imports_no_network_or_data_or_secret_modules():
    tree = ast.parse((ROOT / "tests/ui2_viewport/real_states_shots.py").read_text(encoding="utf-8"))
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods.append(n.module or "")
    assert not [m for m in mods if any(b in m.lower() for b in _BANNED) or m.startswith("src.")], mods


def test_tool_judges_with_the_existing_record_function_not_its_own_rules():
    src = (ROOT / "tests/ui2_viewport/real_states_shots.py").read_text(encoding="utf-8")
    assert "MV._record(" in src and "MV._record_stress(" in src
    assert "def evaluate" not in src and "THRESHOLDS" not in src


# ── 證據 ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("path,ver", _EVIDENCE, ids=["st159", "st156"])
def test_evidence_covers_every_case_viewport_page_cell_exactly_once_and_all_pass(path, ver):
    d = _load(path)
    assert gaps(d["results"], expected_cells()) == {"missing": [], "unexpected": [], "duplicated": []}
    assert all(r["pass"] is True and r["failures"] == {} for r in d["results"])
    s = d["summary"]
    assert s["failed"] == [] and s["states"] == len(d["results"]) == s["passed"]


@pytest.mark.parametrize("path,ver", _EVIDENCE, ids=["st159", "st156"])
def test_evidence_meta_is_honest_and_offline(path, ver):
    m = _load(path)["meta"]
    assert m["streamlit_version"] == ver and m["feed"] == "real" and "非產品驗收" in m["evidence_kind"]
    assert m["external_requests_total"] == 0
    assert set(m["cases"]) == set(R.STATE_CASES)
    assert {k: tuple(v) for k, v in m["viewports"].items()} == MV.VIEWPORTS
    for k in ("git_sha", "generated_at", "playwright_version", "chromium_version"):
        assert m.get(k), k


def screen_fingerprints(results: list) -> dict:
    """各組態的畫面指紋＝所有（視窗×頁×模式）第一屏文字＋卡片高度的雜湊（stress 態不計）。"""
    by = collections.defaultdict(list)
    for r in results:
        if r.get("mode") != "stress":
            by[r["case"]].append((r["viewport_name"], r["page"], r.get("mode"),
                                  [e["text"] for e in r["elements"]], r["card_heights"]))
    return {c: hashlib.sha1(json.dumps(sorted(v, key=str), ensure_ascii=False, sort_keys=True).encode()).hexdigest()
            for c, v in by.items()}


@pytest.mark.parametrize("path,ver", _EVIDENCE, ids=["st159", "st156"])
def test_state_cases_really_render_different_screens(path, ver):
    """每個組態都必須量到**各不相同**的畫面（== 組態數；任兩個狀態相同即紅），防「其實量到同一個畫面」。"""
    fp = screen_fingerprints(_load(path)["results"])
    assert set(fp) == set(R.STATE_CASES)
    assert len(set(fp.values())) == len(R.STATE_CASES), fp


def test_mutation_two_states_with_identical_screens_turn_the_distinctness_guard_red():
    res = _load(_EVIDENCE[0][0])["results"]
    assert len(set(screen_fingerprints(res).values())) == len(R.STATE_CASES)           # 對照：原版五個各不相同
    src = {(r["viewport_name"], r["page"], r.get("mode")): r for r in res if r["case"] == "stale" and r.get("mode") != "stress"}
    mutated = [({**src[(r["viewport_name"], r["page"], r.get("mode"))], "case": "unavailable"}
                if r["case"] == "unavailable" and r.get("mode") != "stress" else r) for r in res]
    fp = screen_fingerprints(mutated)
    assert fp["stale"] == fp["unavailable"]
    assert len(set(fp.values())) < len(R.STATE_CASES)


# ── 覆蓋守衛 teeth ────────────────────────────────────────────────────────
_RES = _load(_EVIDENCE[0][0])["results"]


def test_mutation_missing_extra_duplicate_and_ssot_growth_are_detected():
    exp = expected_cells()
    assert gaps(_RES, exp) == {"missing": [], "unexpected": [], "duplicated": []}
    assert len(gaps(_RES[:3] + _RES[4:], exp)["missing"]) == 1
    assert gaps(_RES + [dict(_RES[0])], exp)["duplicated"]
    assert gaps(_RES + [{**_RES[0], "page": "p4_ghost"}], exp)["unexpected"]
    assert gaps(_RES, expected_cells(pages=(*PAGE_IDS, "p4_new")))["missing"]
    assert gaps(_RES, expected_cells(viewports={**MV.VIEWPORTS, "narrow": (320, 844)}))["missing"]
    assert gaps(_RES, expected_cells(cases=(*R.STATE_CASES, "fetch_failed")))["missing"]
    for c in R.STATE_CASES:                                         # 任一狀態整組缺漏都抓得到
        assert gaps([r for r in _RES if r["case"] != c], exp)["missing"]
