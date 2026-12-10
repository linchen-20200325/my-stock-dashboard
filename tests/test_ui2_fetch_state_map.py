# -*- coding: utf-8 -*-
"""tests/test_ui2_fetch_state_map.py — R7-S10-SOURCE-DENOM A3（m1b_m2）／A4（pmi）隔離映射。

鎖定：兩軸獨立（新鮮度軸決定狀態；上游軸只附句）；「freshness UNDETERMINED 永不 in_rule」「upstream 任何值永不升級／降級狀態」；
NO_NEW_DATA 非失敗、缺欄／缺證據→UNDETERMINED、例外路徑→FETCH_FAILED；row_count==0／無資料月→missing（不補 0）；壞輸入 fail closed；
隔離（無 consumer、不 import streamlit／不讀檔／不 import src.ui*）；lag_key 對照（pmi→ism_pmi）。
"""
from __future__ import annotations

import ast
import itertools
from datetime import date
from pathlib import Path

import pytest

from shared.fetch_outcome import FetchOutcome
from shared.staleness import EMPTY_FETCH_MARKER
from shared.upstream_state import (
    UPSTREAM_TEXT_FETCH_FAILED, UPSTREAM_TEXT_NO_NEW_DATA, UPSTREAM_TEXT_UNDETERMINED,
)
from src.services.ui2 import fetch_state_map as M
from src.services.ui2.data_page import (
    ITEM_STATES, S_IN_RULE, S_MISSING, S_STALE, S_UNAVAILABLE, S_UNDETERMINABLE,
)

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 10)
FRESH_M = date(2026, 11, 1)        # 上月資料月：12/10 時為當期
STALE_M = date(2026, 8, 1)
FUTURE_M = date(2026, 12, 1)       # ≥ 當月 → 新鮮度軸 UNDETERMINED
ITEMS = ("m1b_m2", "pmi")

#: 上游 dataset 區塊（metadata.json 形狀）。
NONE_UP = {"last_error": "", "row_count": 100}
NND = {"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "NO_NEW_DATA", "row_count": 100}
FF = {"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "FETCH_FAILED", "fetch_evidence": "HTTP 500", "row_count": 100}
FF_NOEV = {"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "FETCH_FAILED", "row_count": 100}
UND = {"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "UNDETERMINED", "row_count": 100}
OLD_META = {"last_error": EMPTY_FETCH_MARKER, "row_count": 100}                 # 舊 metadata 無三態欄
EXC = {"last_error": "ConnectionError", "row_count": 100}                        # 例外路徑：不寫 fetch_outcome
ALL_UP = {"none": NONE_UP, "nnd": NND, "ff": FF, "ff_noev": FF_NOEV, "und": UND, "old": OLD_META, "exc": EXC}
UP_TEXT = {"none": "", "nnd": UPSTREAM_TEXT_NO_NEW_DATA, "ff": UPSTREAM_TEXT_FETCH_FAILED,
           "ff_noev": UPSTREAM_TEXT_UNDETERMINED, "und": UPSTREAM_TEXT_UNDETERMINED, "old": UPSTREAM_TEXT_UNDETERMINED,
           "exc": UPSTREAM_TEXT_FETCH_FAILED}
FRESH_STATE = {FRESH_M: S_IN_RULE, STALE_M: S_STALE, FUTURE_M: S_UNDETERMINABLE, None: S_MISSING}


# ── 新鮮度軸決定狀態；上游軸永不升級／降級（全矩陣）──────────────────────────────────────
@pytest.mark.parametrize("item", ITEMS)
@pytest.mark.parametrize("up", list(ALL_UP))
@pytest.mark.parametrize("dm", [FRESH_M, STALE_M, FUTURE_M, None], ids=["fresh", "stale", "future", "none"])
def test_matrix_state_comes_from_freshness_axis_only(item, up, dm):
    r = M.map_item_state(item, ALL_UP[up], dm, today=TODAY)
    assert r.state == FRESH_STATE[dm]
    assert r.state in ITEM_STATES
    assert r.upstream_text == UP_TEXT[up]


@pytest.mark.parametrize("item", ITEMS)
@pytest.mark.parametrize("up", list(ALL_UP))
def test_freshness_undetermined_never_in_rule(item, up):
    assert M.map_item_state(item, ALL_UP[up], FUTURE_M, today=TODAY).state != S_IN_RULE


@pytest.mark.parametrize("item", ITEMS)
@pytest.mark.parametrize("dm", [STALE_M, FUTURE_M, None])
@pytest.mark.parametrize("up", list(ALL_UP))
def test_upstream_never_upgrades_to_in_rule(item, dm, up):
    assert M.map_item_state(item, ALL_UP[up], dm, today=TODAY).state != S_IN_RULE


@pytest.mark.parametrize("item", ITEMS)
def test_upstream_never_changes_state_whatever_its_value(item):
    for dm in FRESH_STATE:
        states = {M.map_item_state(item, d, dm, today=TODAY).state for d in ALL_UP.values()}
        assert len(states) == 1, (dm, states)


# ── 上游三態語意 ─────────────────────────────────────────────────────────────────────
def test_no_new_data_is_not_a_failure_text():
    r = M.map_item_state("pmi", NND, FRESH_M, today=TODAY)
    assert r.state == S_IN_RULE and r.upstream_text == UPSTREAM_TEXT_NO_NEW_DATA and "失敗" not in r.upstream_text


def test_failed_without_evidence_degrades_to_undetermined_text():
    assert M.map_item_state("pmi", FF_NOEV, FRESH_M, today=TODAY).upstream_text == UPSTREAM_TEXT_UNDETERMINED


def test_exception_path_without_outcome_reads_as_failed():
    assert M.map_item_state("m1b_m2", EXC, FRESH_M, today=TODAY).upstream_text == UPSTREAM_TEXT_FETCH_FAILED


def test_empty_fetch_with_old_metadata_is_undetermined_not_success_not_failure():
    assert M.map_item_state("m1b_m2", OLD_META, FRESH_M, today=TODAY).upstream_text == UPSTREAM_TEXT_UNDETERMINED


# ── 缺值／分母 0／壞輸入 ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("item", ITEMS)
def test_zero_row_count_is_missing_even_with_a_date(item):
    r = M.map_item_state(item, {**NONE_UP, "row_count": 0}, FRESH_M, today=TODAY)
    assert r.state == S_MISSING


@pytest.mark.parametrize("rc", [None, False, "0", 0.0, -1])
def test_non_integer_zero_row_count_does_not_trigger_missing(rc):
    assert M.map_item_state("pmi", {**NONE_UP, "row_count": rc}, FRESH_M, today=TODAY).state == S_IN_RULE


@pytest.mark.parametrize("bad", [None, [], "x", 3, ()])
def test_non_mapping_dataset_fails_closed(bad):
    r = M.map_item_state("pmi", bad, FRESH_M, today=TODAY)
    assert r.state == S_UNDETERMINABLE and r.upstream_text == ""


@pytest.mark.parametrize("dm", ["2026-11-01", date(2026, 11, 15), 202611, float("nan")])
def test_bad_data_month_fails_closed(dm):
    assert M.map_item_state("pmi", NONE_UP, dm, today=TODAY).state == S_UNDETERMINABLE


def test_unknown_item_raises():
    for k in ("sector_flow", "ism_pmi", "", None):
        with pytest.raises(ValueError):
            M.map_item_state(k, NONE_UP, FRESH_M, today=TODAY)


def test_never_returns_unavailable_or_zero_fill():
    outs = {M.map_item_state(i, d, dm, today=TODAY).state for i in ITEMS for d in ALL_UP.values() for dm in FRESH_STATE}
    assert S_UNAVAILABLE not in outs and outs <= ITEM_STATES


# ── lag_key 對照（pmi→ism_pmi 歷史誤稱；對調必紅）────────────────────────────────────────
def test_lag_key_table_is_exact():
    assert M.LAG_KEY_BY_ITEM == {"m1b_m2": "m1b_m2", "pmi": "ism_pmi"}


def test_each_item_uses_its_own_policy_key(monkeypatch):
    seen = []
    real = M.assess_monthly
    monkeypatch.setattr(M, "assess_monthly", lambda dm, *, today, lag_key: (seen.append(lag_key), real(dm, today=today, lag_key=lag_key))[1])
    M.map_item_state("pmi", NONE_UP, FRESH_M, today=TODAY)
    M.map_item_state("m1b_m2", NONE_UP, FRESH_M, today=TODAY)
    assert seen == ["ism_pmi", "m1b_m2"]


# ── 突變（每條都必須轉紅）─────────────────────────────────────────────────────────────
def _run_matrix():
    bad = []
    for item, up, dm in itertools.product(ITEMS, ALL_UP, FRESH_STATE):
        r = M.map_item_state(item, ALL_UP[up], dm, today=TODAY)
        if r.state != FRESH_STATE[dm] or r.upstream_text != UP_TEXT[up]:
            bad.append((item, up, dm))
    return bad


def test_matrix_helper_is_green_on_production():
    assert _run_matrix() == []


@pytest.mark.parametrize("name,mut", [
    ("no_new_data_treated_as_failure", lambda up: M.upstream_state_text and (FetchOutcome.FETCH_FAILED if up is FetchOutcome.NO_NEW_DATA else up)),
    ("failed_treated_as_stale", None),
    ("undetermined_treated_as_success", lambda up: None if up is FetchOutcome.UNDETERMINED else up),
])
def test_mutation_upstream_semantics_turn_red(monkeypatch, name, mut):
    real = M.classify_upstream
    if name == "failed_treated_as_stale":
        monkeypatch.setattr(M, "assess_monthly", lambda dm, *, today, lag_key: type("V", (), {"status": M.FreshnessStatus.STALE})())
    else:
        def fake(le, fo, fe):
            up, ev = real(le, fo, fe)
            return mut(up), ev
        monkeypatch.setattr(M, "classify_upstream", fake)
    assert _run_matrix() != []


def test_mutation_swapped_lag_keys_turn_red(monkeypatch):
    monkeypatch.setattr(M, "LAG_KEY_BY_ITEM", {"m1b_m2": "ism_pmi", "pmi": "m1b_m2"})
    seen = []
    real = M.assess_monthly
    monkeypatch.setattr(M, "assess_monthly", lambda dm, *, today, lag_key: (seen.append(lag_key), real(dm, today=today, lag_key=lag_key))[1])
    M.map_item_state("pmi", NONE_UP, FRESH_M, today=TODAY)
    assert seen != ["ism_pmi"]


def test_mutation_missing_zero_filled_turns_red(monkeypatch):
    monkeypatch.setattr(M, "_row_count_is_zero", lambda v: False)
    assert M.map_item_state("pmi", {**NONE_UP, "row_count": 0}, None, today=TODAY).state == S_MISSING   # 無資料月仍 missing
    assert M.map_item_state("pmi", {**NONE_UP, "row_count": 0}, FRESH_M, today=TODAY).state != S_MISSING   # 突變下 row_count==0 被忽略


def test_mutation_upstream_upgrades_state_turns_red(monkeypatch):
    real = M.assess_monthly

    def upgraded(dm, *, today, lag_key):
        v = real(dm, today=today, lag_key=lag_key)
        return type("V", (), {"status": M.FreshnessStatus.FRESH})() if v.status is M.FreshnessStatus.UNDETERMINED else v
    monkeypatch.setattr(M, "assess_monthly", upgraded)
    assert M.map_item_state("pmi", NND, FUTURE_M, today=TODAY).state == S_IN_RULE      # 突變後確實升級
    assert _run_matrix() != []


# ── 隔離守衛（AST）────────────────────────────────────────────────────────────────────
def _tree():
    return ast.parse((ROOT / "src/services/ui2/fetch_state_map.py").read_text(encoding="utf-8"))


def test_module_is_isolated_pure():
    mods, calls = set(), set()
    for n in ast.walk(_tree()):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(n.module or "")
        elif isinstance(n, ast.Call):
            f = n.func
            calls.add(f.id if isinstance(f, ast.Name) else getattr(f, "attr", ""))
    assert not [m for m in mods if m.split(".")[0] in {"streamlit", "requests", "urllib", "pandas", "os", "pathlib", "json"}]
    assert not [m for m in mods if m.startswith(("src.ui", "src.data", "src.services.ui2.real_canonical", "app"))]
    assert not (calls & {"open", "read_text", "read_bytes", "now", "today", "read_parquet", "read_csv"})


def test_isolation_guard_has_teeth():
    t = ast.parse("import streamlit\nx = open('f')\n")
    mods = {a.name for n in ast.walk(t) if isinstance(n, ast.Import) for a in n.names}
    assert "streamlit" in mods


def test_no_production_consumer_yet():
    """隔離：src／app_ui2／scripts／mcp 內沒有任何檔 import 本模組（接線須 G1 權利核證後另批；日後接線時須同步改本測試）。"""
    hits = []
    for base in ("src", "shared", "scripts", "mcp_server"):
        p = ROOT / base
        if not p.exists():
            continue
        for f in p.rglob("*.py"):
            if f.name == "fetch_state_map.py":
                continue
            if "fetch_state_map" in f.read_text(encoding="utf-8", errors="ignore"):
                hits.append(f.relative_to(ROOT).as_posix())
    for f in ("app_ui2.py", "app.py"):
        if (ROOT / f).exists() and "fetch_state_map" in (ROOT / f).read_text(encoding="utf-8"):
            hits.append(f)
    assert hits == []


def test_no_new_display_strings():
    """不新增任何顯示字串：模組內中文字面值（非 docstring）==0。"""
    import re
    t = _tree()
    doc = set()
    for n in ast.walk(t):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            doc.add(id(n.body[0].value))
    assert [n.value for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in doc and re.search(r"[一-鿿]", n.value)] == []


def test_wired_items_still_only_twii_and_regime():
    from src.services.ui2 import data_page as DP
    assert set(DP.WIRED_ITEM_KEYS) == {"twii", "regime"}
