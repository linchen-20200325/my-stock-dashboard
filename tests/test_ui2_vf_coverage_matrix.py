"""NUI2-VF-HARNESS S-C：viewport 量測的覆蓋矩陣守衛（tests-only；不改 harness、不改證據 JSON、不降門檻）。

守什麼：`PAGE_IDS × SCENARIO_IDS × VIEWPORTS` 的每一格都必須在證據 JSON 內有**恰好一筆**量測，少一格或多一筆即紅。
期望格由 SSOT 常數（`PAGE_IDS`／`SCENARIO_IDS`／`MV.VIEWPORTS`／`MV.MOBILE_MAX_W`）現算，**不寫死 120／19**——日後新增頁、場景或視窗，
而證據沒有重生，這支就紅（證據過期的覆蓋面向；內容過期仍由 source_hash 守衛負責）。

期望格的組成（與 `measure_viewport.run_measurements`／`_run_real` 的迴圈逐項對應）：
- FAKE（每視窗）：每場景 × 每頁一筆（標的頁 mode=curated、我的頁 account=signed_in）＋標的頁每場景一筆 lookup
  ＋我的頁（loaded 場景）signed_out／unavailable 兩筆；手機寬（≤ MOBILE_MAX_W）每場景另加一筆市場頁 stress。
- Real（每視窗）：每頁一筆（標的頁 curated）＋標的頁 lookup；手機寬另加一筆市場頁 stress。
另以 AST 釘住：兩支量測函式的迴圈確實迭代這三個 SSOT 常數（防止有人把迴圈改回寫死子集而證據剛好仍齊）。
"""
from __future__ import annotations

import ast
import collections
import json
import pathlib

import pytest

from shared.ui2_contract.pages import MODE_LOOKUP, P4_ME, P4_MARKET, P4_TARGET, PAGE_IDS, SCENARIO_REAL
from tests.fixtures.ui2_fake_contract import (
    ACCOUNT_SIGNED_IN, ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE, SCENARIO_IDS, SCENARIO_LOADED,
)
from tests.ui2_viewport import measure_viewport as MV

ROOT = pathlib.Path(__file__).resolve().parents[1]
_FAKE_EVIDENCE = [("newui2_batch3b", "viewport_measurements.json"), ("newui2_batch3b", "viewport_measurements_streamlit156.json"),
                  ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven.json"),
                  ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven_streamlit156.json")]
_REAL_EVIDENCE = [("newui2_realfeed", "viewport_measurements.json"), ("newui2_realfeed", "viewport_measurements_streamlit156.json")]

Cell = tuple  # (viewport_name, page, scenario, mode, account)


def expected_fake_cells(viewports=None, pages=None, scenarios=None) -> set:
    viewports = MV.VIEWPORTS if viewports is None else viewports
    pages = PAGE_IDS if pages is None else pages
    scenarios = SCENARIO_IDS if scenarios is None else scenarios
    cells: set = set()
    for vp, (vw, _vh) in viewports.items():
        for sc in scenarios:
            for pid in pages:
                cells.add((vp, pid, sc, "curated" if pid == P4_TARGET else None, ACCOUNT_SIGNED_IN if pid == P4_ME else None))
                if pid == P4_MARKET and vw <= MV.MOBILE_MAX_W:
                    cells.add((vp, P4_MARKET, sc, "stress", None))
                if pid == P4_TARGET:
                    cells.add((vp, P4_TARGET, sc, MODE_LOOKUP, None))
        for acct in (ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE):
            cells.add((vp, P4_ME, SCENARIO_LOADED, None, acct))
    return cells


def expected_real_cells(viewports=None, pages=None) -> set:
    viewports = MV.VIEWPORTS if viewports is None else viewports
    pages = PAGE_IDS if pages is None else pages
    cells: set = set()
    for vp, (vw, _vh) in viewports.items():
        for pid in pages:
            cells.add((vp, pid, SCENARIO_REAL, "curated" if pid == P4_TARGET else None, None))
            if pid == P4_MARKET and vw <= MV.MOBILE_MAX_W:
                cells.add((vp, P4_MARKET, SCENARIO_REAL, "stress", None))
            if pid == P4_TARGET:
                cells.add((vp, P4_TARGET, SCENARIO_REAL, MODE_LOOKUP, None))
    return cells


def coverage_gaps(results: list, expected: set) -> dict:
    """回傳 {missing, unexpected, duplicated}；三者皆空才算矩陣精確吻合。"""
    seen = collections.Counter((r["viewport_name"], r["page"], r["scenario"], r.get("mode"), r.get("account")) for r in results)
    return {"missing": sorted(expected - set(seen), key=str),
            "unexpected": sorted(set(seen) - expected, key=str),
            "duplicated": sorted((k for k, n in seen.items() if n > 1), key=str)}


def _load(d: str, n: str) -> list:
    return json.loads((ROOT / "docs" / "vnext" / d / n).read_text(encoding="utf-8"))["results"]


@pytest.mark.parametrize("d,n", _FAKE_EVIDENCE)
def test_fake_evidence_covers_every_page_scenario_viewport_cell_exactly_once(d, n):
    assert coverage_gaps(_load(d, n), expected_fake_cells()) == {"missing": [], "unexpected": [], "duplicated": []}, "證據尚待重產"


@pytest.mark.parametrize("d,n", _REAL_EVIDENCE)
def test_real_evidence_covers_every_page_viewport_cell_exactly_once(d, n):
    assert coverage_gaps(_load(d, n), expected_real_cells()) == {"missing": [], "unexpected": [], "duplicated": []}, "證據尚待重產"


def test_expected_matrix_is_not_vacuous_and_agrees_with_an_independent_formula():
    """期望格非空，且與**獨立公式**交叉核對（不寫死筆數；SSOT 合法擴充並重生證據後仍成立）。

    FAKE 每視窗：場景×頁 ＋ 標的 lookup（每場景 1）＋ 我的 signed_out／unavailable（2）＋ 手機寬每場景 1 筆市場 stress；
    Real 每視窗：頁 ＋ 標的 lookup（1）＋ 手機寬 1 筆市場 stress。
    """
    f, r = expected_fake_cells(), expected_real_cells()
    assert f and r
    n_vp, n_mobile = len(MV.VIEWPORTS), sum(1 for w, _h in MV.VIEWPORTS.values() if w <= MV.MOBILE_MAX_W)
    n_pg, n_sc = len(PAGE_IDS), len(SCENARIO_IDS)
    assert len(f) == n_vp * (n_sc * n_pg + n_sc + 2) + n_mobile * n_sc
    assert len(r) == n_vp * (n_pg + 1) + n_mobile
    assert {c[0] for c in f} == set(MV.VIEWPORTS) and {c[1] for c in f} == set(PAGE_IDS)
    assert {c[2] for c in f} >= set(SCENARIO_IDS)


# ── 突變：缺一格／多一筆／重複／SSOT 新增頁·場景·視窗而證據沒跟 ⇒ 必須紅 ─────────────────────
#: FAKE 證據（batch3b 預設版）的 results；突變測試都在它的副本上做。
_FAKE_RESULTS = _load(*_FAKE_EVIDENCE[0])


def test_mutation_removing_any_single_record_is_detected():
    exp = expected_fake_cells()
    for i in range(0, len(_FAKE_RESULTS), 7):                     # 取樣覆蓋各視窗／頁／場景／mode／account
        cut = _FAKE_RESULTS[:i] + _FAKE_RESULTS[i + 1:]
        gaps = coverage_gaps(cut, exp)
        assert len(gaps["missing"]) == 1, (i, gaps)


def test_mutation_removing_each_dimension_value_is_detected():
    exp = expected_fake_cells()
    for key_idx, label in ((0, "viewport"), (1, "page"), (2, "scenario")):
        for val in sorted({c[key_idx] for c in exp}):
            keep = [r for r in _FAKE_RESULTS if (r["viewport_name"], r["page"], r["scenario"])[key_idx] != val]
            assert coverage_gaps(keep, exp)["missing"], (label, val)


def test_mutation_extra_and_duplicate_records_are_detected():
    exp = expected_fake_cells()
    assert coverage_gaps(_FAKE_RESULTS + [{**_FAKE_RESULTS[0]}], exp)["duplicated"]
    ghost = {**_FAKE_RESULTS[0], "page": "p4_ghost"}
    assert coverage_gaps(_FAKE_RESULTS + [ghost], exp)["unexpected"]


def test_mutation_new_page_scenario_or_viewport_in_ssot_without_regenerated_evidence_turns_red():
    base = _FAKE_RESULTS
    assert coverage_gaps(base, expected_fake_cells()) == {"missing": [], "unexpected": [], "duplicated": []}
    assert coverage_gaps(base, expected_fake_cells(pages=(*PAGE_IDS, "p4_new")))["missing"]
    assert coverage_gaps(base, expected_fake_cells(scenarios=(*SCENARIO_IDS, "partial")))["missing"]
    assert coverage_gaps(base, expected_fake_cells(viewports={**MV.VIEWPORTS, "mobile320": (320, 640)}))["missing"]
    real = _load(*_REAL_EVIDENCE[0])
    assert coverage_gaps(real, expected_real_cells(pages=(*PAGE_IDS, "p4_new")))["missing"]
    assert coverage_gaps(real, expected_real_cells(viewports={**MV.VIEWPORTS, "mobile320": (320, 640)}))["missing"]


def test_mobile_width_viewports_carry_the_extra_stress_cell_and_desktops_do_not():
    exp = expected_fake_cells()
    for vp, (vw, _h) in MV.VIEWPORTS.items():
        has = any(c[0] == vp and c[3] == "stress" for c in exp)
        assert has is (vw <= MV.MOBILE_MAX_W), vp


# ── AST：兩支量測函式的迴圈確實迭代 SSOT 常數（不是寫死子集）──────────────────────
def _func(name: str) -> ast.FunctionDef:
    tree = ast.parse((ROOT / "tests/ui2_viewport/measure_viewport.py").read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def loop_iterables(fn: ast.FunctionDef) -> set:
    out = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.For):
            it = n.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute):
                it = it.func.value                       # VIEWPORTS.items()
            if isinstance(it, ast.Name):
                out.add(it.id)
    return out


def test_fake_runner_iterates_the_three_ssot_constants():
    assert {"VIEWPORTS", "SCENARIO_IDS", "PAGE_IDS"} <= loop_iterables(_func("run_measurements"))


def test_real_runner_iterates_viewports_and_page_ids():
    assert {"VIEWPORTS", "PAGE_IDS"} <= loop_iterables(_func("_run_real"))


def test_ast_loop_guard_bites_when_a_loop_is_replaced_by_a_hardcoded_subset():
    src = "def run_measurements():\n    for vp in ('mobile', 'desktop'):\n        pass\n    for pid in PAGE_IDS:\n        pass\n"
    fn = ast.parse(src).body[0]
    got = loop_iterables(fn)
    assert "VIEWPORTS" not in got and "PAGE_IDS" in got
