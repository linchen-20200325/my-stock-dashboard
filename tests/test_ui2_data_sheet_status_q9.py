"""Q9（GPT #1199 c7574516879；AI2 核 Q9-a／Q9-b）：🗂 資料頁「Active Sheet 連線」納入既有 Sheet 狀態。

重用已核狀態字樣與**同一來源**（L6 每 rerun 已算好的 `HoldingsPanel.read`）；只呈現自身狀態，不顯私鍵、不新增私讀／寫。
- 只改 L3 `holdings_vm`（`_apply_data_sheet`）：資料頁該欄＝與 👤「連線狀態」同一函式 `_spec`、同一輸入、同一字樣；
- 頂欄 Active Sheet 占位、資料頁控制按鈕：本案不動（Q9-a／Q9-b）；
- `src/ui2/**`（source_hash 範圍）未改 → DEC-137／optin 證據不需重產。
"""
from __future__ import annotations

import ast
import copy
import functools
import pathlib
import sys
import types

import pytest
from streamlit.testing.v1 import AppTest

import shared.ui2_contract.holdings_reasons as RS
import src.services.ui2.holdings_vm as HV
from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S, HoldingsAuthView, HoldingsReadView
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME
from src.services.ui2.holdings_vm import get_holdings_page_vm
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm, real_canonical
from tests.ui2_viewport import measure_viewport as MV

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)
SENT_TICKER, SENT_LOTS, SENT_AVG = "ZZSENT9", 12345.678, 98765.4321


def _view(state, reason=None, **kw):
    return HoldingsReadView(HoldingsAuthView(state, reason), **kw)


_ROWS = (HoldingRowView(SENT_TICKER, SENT_LOTS, SENT_AVG),)
VIEWS = {
    "logged_out": _view(S.LOGGED_OUT),
    "authorizing": _view(S.AUTHORIZING),
    "expired": _view(S.EXPIRED, RS.REASON_HTTP_403),
    "error": _view(S.ERROR, RS.REASON_HTTP_5XX),
    "authorized_rows": _view(S.AUTHORIZED, rows=_ROWS, rows_seen=1, read_at="2026-01-01T00:00:00+00:00"),
    "authorized_empty": _view(S.AUTHORIZED, rows=(), rows_seen=0, read_at="2026-01-01T00:00:00+00:00"),
    "authorized_all_invalid": _view(S.AUTHORIZED, rows=(), rows_seen=3, rows_dropped=3, read_at="2026-01-01T00:00:00+00:00"),
}


def _sheet_field(vm):
    sec = next(s for s in vm.context.sections if s.section_id == "data_overview")
    return next(f for f in sec.fields if f.label == "Active Sheet 連線")


def _me_current(vm):
    return vm.context.first_screen.current_state


# ── 1. 同源 parity：資料頁欄 ＝ 👤 連線狀態（逐鍵相等；只有 key／label 不同） ──────────────
@pytest.mark.parametrize("name", list(VIEWS))
def test_data_sheet_field_equals_me_connection_state_spec(name):
    read = VIEWS[name]
    data_c = HV.apply_holdings(real_canonical(P4_DATA, SNAP), read)
    me_c = HV.apply_holdings(real_canonical(P4_ME, SNAP), read)
    data_f = next(f for s in data_c["sections"] if s["key"] == "data_overview" for f in s["fields"] if f["key"] == "active_sheet")
    strip = lambda d: {k: v for k, v in d.items() if k not in ("key", "label")}  # noqa: E731
    assert strip(data_f) == strip(me_c["current_state"])
    assert data_f["label"] == "Active Sheet 連線" and data_f["key"] == "active_sheet"


@pytest.mark.parametrize("name", list(VIEWS))
def test_vm_level_parity_on_rendered_fields(name):
    read = VIEWS[name]
    d = _sheet_field(get_holdings_page_vm(P4_DATA, SNAP, read))
    m = _me_current(get_holdings_page_vm(P4_ME, SNAP, read))
    for attr in ("value_text", "status_text", "reason_text", "state"):
        assert getattr(d, attr, None) == getattr(m, attr, None), attr


# ── 2. 字樣＝既有字樣表；不外露私值／原因碼 ─────────────────────────────────────────
_EXPECT = {
    "logged_out": ("⬜ 資料未取得", None), "authorizing": ("⬜ 資料未取得", None),
    "expired": ("⬜ 資料未取得", None), "error": (None, None),
    "authorized_rows": (None, H.DRAFT_TEXT_CONNECTED_READONLY),
    "authorized_empty": (None, H.DRAFT_TEXT_CONNECTED_READONLY),
    "authorized_all_invalid": (None, H.DRAFT_TEXT_CONNECTED_READONLY),
}


@pytest.mark.parametrize("name,exp", list(_EXPECT.items()))
def test_five_auth_states_use_only_existing_wordings(name, exp):
    f = _sheet_field(get_holdings_page_vm(P4_DATA, SNAP, VIEWS[name]))
    status, value = exp
    if status:
        assert f.status_text == status
    if value:
        assert f.value_text == value
    if name == "error":
        assert H.category_text_for_reason(RS.REASON_HTTP_5XX) in repr(f)
    if name == "expired":
        assert H.DRAFT_TEXT_RELOGIN in repr(f)


@pytest.mark.parametrize("name", list(VIEWS))
def test_no_private_value_or_reason_code_reaches_the_data_page_vm(name):
    vm = get_holdings_page_vm(P4_DATA, SNAP, VIEWS[name])
    blob = repr(vm)
    for bad in (SENT_TICKER, "12345", "98765", "2026-01-01T00", RS.REASON_HTTP_5XX, RS.REASON_HTTP_403):
        assert bad not in blob, bad


def test_negative_control_surfacing_rows_would_be_caught():
    """突變：把 ok_value 換成持股列文字 → 哨兵出現（上面的守衛必紅）。"""
    pre = _variant()
    vm = _variant_vm(pre, VIEWS["authorized_rows"])
    assert SENT_TICKER in repr(vm)


@functools.lru_cache(maxsize=None)
def _variant():
    path = ROOT / "src/services/ui2/holdings_vm.py"
    code = path.read_text(encoding="utf-8")
    anchor = "ok_value=DRAFT_TEXT_CONNECTED_READONLY if authorized else None)"
    assert code.count(anchor) == 1
    m = types.ModuleType("_q9_mut_holdings_vm")
    m.__file__ = str(path)
    sys.modules["_q9_mut_holdings_vm"] = m
    exec(compile(code.replace(anchor, "ok_value=_rows_value(read) if authorized else None)"), str(path), "exec"), m.__dict__)
    return m


def _variant_vm(mod, read):
    return mod.get_holdings_page_vm(P4_DATA, SNAP, read)


# ── 3. 不改其他東西 ───────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("read", [None, _view(S.UNCONFIGURED)], ids=["none", "unconfigured"])
def test_unconfigured_or_none_is_byte_identical_to_plain_real_vm(read):
    assert get_holdings_page_vm(P4_DATA, SNAP, read) == get_real_page_vm(P4_DATA, SNAP)
    c = real_canonical(P4_DATA, SNAP)
    assert HV.apply_holdings(c, read) is c


@pytest.mark.parametrize("name", list(VIEWS))
def test_only_the_active_sheet_field_changes_and_input_is_not_mutated(name):
    base = real_canonical(P4_DATA, SNAP)
    before = copy.deepcopy(base)
    out = HV.apply_holdings(base, VIEWS[name])
    assert base == before                                           # 不就地修改輸入
    out_wo, base_wo = copy.deepcopy(out), copy.deepcopy(before)
    for c in (out_wo, base_wo):
        for s in c["sections"]:
            s["fields"] = [f for f in s["fields"] if f["key"] != "active_sheet"]
    assert out_wo == base_wo                                        # 除該欄外逐位元相同（含 context_rows／cta／其他欄位）
    assert out["sections"][0]["fields"][2]["key"] == "active_sheet"  # 位置不變


def test_missing_field_or_shape_returns_same_object():
    c = {"page": P4_DATA, "sections": [{"key": "data_overview", "fields": [{"key": "x", "label": "x"}]}]}
    assert HV.apply_holdings(c, VIEWS["logged_out"]) is c
    c2 = {"page": P4_DATA}
    assert HV.apply_holdings(c2, VIEWS["logged_out"]) is c2


def test_hold_and_me_pages_unchanged_by_the_data_branch():
    for page in (P4_HOLD, P4_ME):
        for name, read in VIEWS.items():
            vm = get_holdings_page_vm(page, SNAP, read)
            assert vm.page_id == page


# ── 4. 零新字串／零 I/O（AST） ────────────────────────────────────────────────────────
def _fn(name):
    tree = ast.parse((ROOT / "src/services/ui2/holdings_vm.py").read_text(encoding="utf-8"))
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def test_data_branch_adds_no_customer_facing_string():
    fn = _fn("_apply_data_sheet")
    doc = fn.body[0].value.value          # 原始 docstring（get_docstring 會縮排清洗，不等於 AST 常數）
    lits = {n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value != doc}
    assert lits <= {"sections", "key", "fields", "label"}, lits          # 只有 dict 鍵；⛔ 客戶字樣
    mod = ast.parse((ROOT / "src/services/ui2/holdings_vm.py").read_text(encoding="utf-8"))
    consts = {n.targets[0].id: n.value.value for n in mod.body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id.startswith("_DATA_")}
    assert consts == {"_DATA_SECTION_KEY": "data_overview", "_DATA_SHEET_FIELD_KEY": "active_sheet"}


def test_holdings_vm_stays_pure_no_io_imports():
    tree = ast.parse((ROOT / "src/services/ui2/holdings_vm.py").read_text(encoding="utf-8"))
    names = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any(w in nm for nm in names for w in ("streamlit", "requests", "gspread", "oauth", "secrets", "time", "datetime"))


# ── 5. source_hash 範圍外 → DEC-137 證據不需重產 ──────────────────────────────────────
def test_change_lives_outside_the_source_hash_scope():
    rels = {p.relative_to(ROOT).as_posix() for p in MV.source_files(ROOT)}
    assert "src/services/ui2/holdings_vm.py" not in rels
    assert not any(r.startswith("src/services/") for r in rels)


# ── 6. 整合：五授權態的資料頁 DOM 文字（AppTest；零網路） ─────────────────────────────
def _script():
    import streamlit as st
    from src.ui2.shell.app import run
    run(holdings=st.session_state.get("_q9_panel"))


@pytest.fixture(autouse=True)
def _restore_snapshot(monkeypatch):
    from src.ui2.shell import app as shell
    monkeypatch.setattr(shell, "read_real_snapshot", lambda **_k: SNAP)


@pytest.mark.parametrize("name", list(VIEWS))
def test_data_page_dom_shows_status_and_leaks_nothing(name, monkeypatch):
    from src.ui2.shell import app as shell
    monkeypatch.setattr(shell, "read_real_snapshot", lambda **_k: SNAP)
    login = "https://accounts.google.com/o/oauth2/v2/auth?state=ro1.NONCESENTINEL"
    panel = HoldingsPanel(VIEWS[name], login_url=login if name in ("logged_out", "authorizing", "expired") else None,
                          on_reload=(lambda: None) if name.startswith(("authorized", "error")) else None)
    at = AppTest.from_function(_script, default_timeout=60)
    at.session_state["_q9_panel"] = panel
    at.session_state["ui2_page"] = P4_DATA
    at.run(timeout=60)
    assert not at.exception, [e.value for e in at.exception]
    text = "\n".join(str(getattr(e, "proto", "")) for e in at.main)
    for bad in (SENT_TICKER, "12345", "98765", "NONCESENTINEL", "accounts.google.com", "2026-01-01T00"):
        assert bad not in text, bad
    assert "Active Sheet 連線" in text
    if name in ("authorized_rows", "authorized_empty", "authorized_all_invalid"):
        assert H.DRAFT_TEXT_CONNECTED_READONLY in text
    if name in ("logged_out", "authorizing", "expired"):
        assert "⬜ 資料未取得" in text
    assert [b.label for b in at.get("link_button")] == []          # Q9-b：資料頁不畫登入連結
    assert H.DRAFT_LABEL_RELOAD not in [b.label for b in at.button] and H.DRAFT_LABEL_LOGOUT not in [b.label for b in at.button]
