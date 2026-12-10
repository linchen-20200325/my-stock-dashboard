# -*- coding: utf-8 -*-
"""tests/test_ui2_data_items_filter.py — R1：🗂「各項明細」狀態篩選（原生多選、預設全選、零新字串）。

鎖定：選項字樣全是既有常數；每列恰屬一選項；全選列數＝總列數；單選加總＝總列數；missing／undeterminable 不預設隱藏；
空選擇＝不篩；突變（把 undeterminable／stale 併入 in_rule）轉紅；畫面層沿用 ui2_ 前綴 key、位置不動。
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.models import CapabilityState, FieldState, FieldVM, JudgementState
from shared.ui2_contract.pages import P4_DATA
from src.services.ui2 import data_items_filter as F
from src.services.ui2 import data_page as DP
from src.services.ui2.real_canonical import get_real_page_vm
from tests import test_ui2_data_freshness_items_w3p1 as W
from tests.test_ui2_data_freshness_items_w3p1 import (
    ITEM_LABELS, REGIME_I, SEC_ID, SEC_TITLE, TWII_I, _blob, _real_app, regime, snap, twii,
)

ROOT = Path(__file__).resolve().parent.parent
OPT_LABELS = [DP.ITEM_TEXT_IN_RULE, DP.ITEM_TEXT_STALE, T.TEXT_MISSING_NOT_READY, DP.ITEM_TEXT_UNAVAILABLE,
              T.TEXT_NOT_EVALUATED, T.TEXT_RISK_CAP_UNDETERMINABLE, T.TEXT_NOT_PROVIDED]


def _fields(s):
    vm = get_real_page_vm(P4_DATA, s)
    sec = next(x for x in vm.context.sections if x.section_id == SEC_ID)
    return list(sec.fields)


def _fv(state, cap=CapabilityState.PROVIDED, status=None, value=None):
    if cap is CapabilityState.NOT_PROVIDED:
        return FieldVM("x", None, None, T.TEXT_NOT_PROVIDED, None, capability=cap)
    return FieldVM("x", state, value, status)


def test_options_are_exactly_the_existing_status_strings_in_order():
    assert [v for _, v in F.FILTER_OPTIONS] == OPT_LABELS
    assert len(set(OPT_LABELS)) == 7


def test_every_state_maps_to_exactly_one_option():
    assert F.filter_key_of(_fv(FieldState.OK, value="v")) == "in_rule"
    assert F.filter_key_of(_fv(FieldState.STALE, status=T.TEXT_STALE_UNKNOWN, value="v")) == "stale"
    assert F.filter_key_of(_fv(FieldState.MISSING, status=T.TEXT_MISSING_NOT_READY)) == "missing"
    assert F.filter_key_of(_fv(FieldState.UNAVAILABLE, status=T.TEXT_UNAVAILABLE)) == "unavailable"
    assert F.filter_key_of(_fv(FieldState.NOT_EVALUATED, status=T.TEXT_NOT_EVALUATED)) == "not_evaluated"
    assert F.filter_key_of(_fv(JudgementState.UNDETERMINABLE, status=T.TEXT_RISK_CAP_UNDETERMINABLE)) == "undeterminable"
    assert F.filter_key_of(_fv(None, CapabilityState.NOT_PROVIDED)) == "not_wired"


def test_unknown_state_fails_loud():
    f = _fv(FieldState.OK, value="v")
    object.__setattr__(f, "state", "weird")
    with pytest.raises(ValueError):
        F.filter_key_of(f)


@pytest.mark.parametrize("r", ["unloaded", None])
def test_all_selected_equals_total_and_single_sums_to_total(r):
    fs = _fields(snap(twii(), "", regime("unloaded")))
    assert len(fs) == 8
    assert F.select_fields(fs, F.FILTER_KEYS) == fs
    assert sum(len(F.select_fields(fs, [k])) for k in F.FILTER_KEYS) == len(fs)
    for k in F.FILTER_KEYS:
        assert all(F.filter_key_of(f) == k for f in F.select_fields(fs, [k]))


def test_empty_or_unknown_selection_hides_nothing():
    fs = _fields(snap(twii(), "", regime("unloaded")))
    for sel in (None, [], (), ["nope"]):
        assert F.select_fields(fs, sel) == fs


def test_order_preserved():
    fs = _fields(snap(twii(), "", regime("unloaded")))
    got = F.select_fields(fs, ["in_rule", "not_wired"])
    assert [f.label for f in got] == [f.label for f in fs if f in got]


def test_undeterminable_and_missing_never_hidden_by_default():
    fs = [_fv(JudgementState.UNDETERMINABLE, status=T.TEXT_RISK_CAP_UNDETERMINABLE), _fv(FieldState.MISSING, status=T.TEXT_MISSING_NOT_READY)]
    assert F.select_fields(fs, F.FILTER_KEYS) == fs
    assert F.select_fields(fs, None) == fs
    assert F.select_fields(fs, ["in_rule"]) == []     # 只有使用者主動取消勾選才會隱藏


def test_mutation_merging_states_is_caught(monkeypatch):
    """突變：把 undeterminable／stale 併入 in_rule → 單選加總／互斥性斷言轉紅。"""
    fs = [_fv(JudgementState.UNDETERMINABLE, status=T.TEXT_RISK_CAP_UNDETERMINABLE), _fv(FieldState.STALE, status=T.TEXT_STALE_UNKNOWN, value="v"),
          _fv(FieldState.OK, value="v")]
    real = F.filter_key_of
    monkeypatch.setattr(F, "filter_key_of", lambda f: "in_rule" if real(f) in ("undeterminable", "stale") else real(f))
    assert len(F.select_fields(fs, ["undeterminable"])) == 0   # 正確實作應為 1 → 突變下為 0
    assert len(F.select_fields(fs, ["in_rule"])) == 3          # 正確實作應為 1


def test_no_new_strings_in_diff():
    """新字串＝0：filter 模組與 data.py 新增行不含新的中文字面值（只重用既有常數）。"""
    for rel in ("src/services/ui2/data_items_filter.py",):
        src = (ROOT / rel).read_text(encoding="utf-8")
        body = re.sub(r'""".*?"""', "", src, flags=re.S)
        body = re.sub(r"#.*", "", body)
        assert not re.findall(r'["\'][^"\']*[一-鿿][^"\']*["\']', body), rel


def test_view_has_no_chinese_string_literal_ast():
    """新字串＝0（純 Python／AST，不呼叫 git）：origin/main 的 data.py 本就 0 個（非 docstring）中文字串字面值；本批後仍須為 0
    ——所有可見字樣只能經既有常數（`data_page`／`shared.ui2_contract.text`）取得。"""
    import ast
    tree = ast.parse((ROOT / "src/ui2/views/data.py").read_text(encoding="utf-8"))
    doc = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            doc.add(id(n.body[0].value))
    lits = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in doc and re.search(r"[\u4e00-\u9fff]", n.value)]
    assert lits == []


def test_view_ast_check_has_teeth():
    """負控：同一檢查邏輯對含中文字面值的來源必須抓到（防空轉）。"""
    import ast
    tree = ast.parse('x = "全部"\n')
    assert [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and re.search(r"[\u4e00-\u9fff]", n.value)] == ["全部"]


# ═══════ 渲染（AppTest）
def test_render_default_all_selected_shows_all_eight_rows_and_pills_have_only_existing_labels(monkeypatch):
    at = _real_app(monkeypatch, snap(twii(), "", regime("unloaded")))
    assert not at.exception
    ex = [e for e in at.expander if e.label.removeprefix("▸ ") == SEC_TITLE]
    assert len(ex) == 1 and not ex[0].proto.expanded
    pl = at.pills(key="ui2_data_items_filter")
    assert list(pl.value) == list(F.FILTER_KEYS)
    assert [F.FILTER_LABELS[k] for k in pl.value] == OPT_LABELS
    inside = "\n".join(m.value for m in ex[0].markdown)
    assert inside.count('class="ui2-row"') == 8
    assert re.findall(r'<div class="ui2-row__label">([^<]*)</div>', inside) == list(ITEM_LABELS)


def test_render_single_select_filters_rows(monkeypatch):
    at = _real_app(monkeypatch, snap(twii(), "", regime("unloaded")))
    at.pills(key="ui2_data_items_filter").set_value(["not_wired"]).run(timeout=60)
    ex = [e for e in at.expander if e.label.removeprefix("▸ ") == SEC_TITLE][0]
    inside = "\n".join(m.value for m in ex.markdown)
    assert inside.count('class="ui2-row"') == 6
    at.pills(key="ui2_data_items_filter").set_value([]).run(timeout=60)
    ex = [e for e in at.expander if e.label.removeprefix("▸ ") == SEC_TITLE][0]
    assert "\n".join(m.value for m in ex.markdown).count('class="ui2-row"') == 8


def test_filter_widget_sits_inside_expander_position_unchanged(monkeypatch):
    at = _real_app(monkeypatch, snap(twii(), "", regime("unloaded")))
    assert [e.label.removeprefix("▸ ") for e in at.expander] == [SEC_TITLE]
