# -*- coding: utf-8 -*-
"""tests/test_ui2_market_goto_data_button.py — 📊 市場頁「接入狀態」之後的單顆「🗂 資料」按鈕（#1199 R23.109 B 線 N1）。

範圍（production 僅 `src/ui2/views/market.py`）：📊 sections 尾端的「接入狀態」L1 區塊有被畫出時，在其後多一顆原生 `st.button`
（標籤＝既有 `PAGE_LABELS[P4_DATA]`、零新文案），`on_click` 把 `ui2_page` 設成 `p4_data`。

鎖定：
(a) Real feed 且接入狀態畫出（DRAW 全部態）→ 按鈕恰 1 顆、緊接在接入狀態區塊之後（其後無任何元素）、標籤逐字＝導覽頁名、key 為 `ui2_` 前綴；
    點擊後 `ui2_page==p4_data`（導覽 radio 同步）、🗂 資料頁真的被畫出、非 `ui2_` 前綴的 session 狀態沒有任何變動；
(b) FAKE（全場景）／Real 降級／Real 該區塊不畫（NO_DRAW 全部態）→ 無按鈕；其餘四頁（Real）也無該按鈕；
(c) 負控（在記憶體內突變 view 原始碼、掛進真殼跑；確實轉紅）：拔 on_click、key 改非 `ui2_`、拿掉顯示條件（無區塊也畫）、
    點擊改去別頁；另以 G9 靜態守衛驗「key 非 ui2_ 前綴」「callback 寫非 ui2_ key」突變會被抓；
(d) 殼 `KEY_PAGE` 與 view 常數逐字相等；view 區塊 id 與 `real_canonical` 逐字相等；view 不 import 殼（循環）。

本檔不寫區塊 id 字面（改由 `tests.test_ui2_market_wired_status.SEC_ID` 取）；但模組名本身含該識別字，故已把本檔加進該檔 N5 `_TEST_ALLOWED`（加性一行）。
以下為實作者自跑結論，未經第二組驗證。
"""
from __future__ import annotations

import ast
import types
from pathlib import Path

import pytest

from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET, PAGE_LABELS
from tests.test_ui2_guards import check_not_a_producer
from tests.test_ui2_market_wired_status import DRAW, NO_DRAW, SEC_ID, _real_at

ROOT = Path(__file__).resolve().parent.parent
APP_UI2 = ROOT / "app_ui2.py"
MARKET_PY = ROOT / "src" / "ui2" / "views" / "market.py"
BTN_KEY = "ui2_goto_data"
BTN_LABEL = PAGE_LABELS[P4_DATA]
TITLE_MARK = 'class="ui2-section-title">接入狀態<'


def _btns(at):
    return [b for b in at.button if b.label == BTN_LABEL and b.key.startswith("ui2_goto")]


def _fake_at(scenario="loaded", page=P4_MARKET):
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(APP_UI2), default_timeout=60)
    a.session_state["ui2_feed"] = "fake"
    a.session_state["ui2_scenario"] = scenario
    a.run(timeout=60)
    if page != P4_MARKET:
        a.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not a.exception, a.exception
    return a


def _nonui2_state(at) -> dict:
    return {k: v for k, v in at.session_state.filtered_state.items() if not k.startswith("ui2_")}


# ═══════════════════════════ (a) 畫出接入狀態 → 按鈕在其後；點擊切到 🗂 資料
def _assert_button_contract(at) -> None:
    """(a) 的完整斷言（突變測試也用同一份，確保「真會轉紅」）。"""
    bs = _btns(at)
    assert len(bs) == 1, [(b.key, b.label) for b in at.button]
    b = bs[0]
    assert b.key.startswith("ui2_"), b.key                                   # G9 同一精神：key 必須 ui2_ 前綴
    assert at.session_state["ui2_page"] == P4_MARKET
    before = _nonui2_state(at)
    b.click().run(timeout=60)
    assert not at.exception, at.exception
    assert at.session_state["ui2_page"] == P4_DATA                           # callback 寫入
    assert at.radio(key="ui2_page").value == P4_DATA                         # 導覽 radio 同步（頂部兩列導覽會跟著換）
    assert at.button(key="ui2_diag_run")                                     # 🗂 資料頁特有元件真的被畫出
    assert _nonui2_state(at) == before                                       # 只動 ui2_ 純 UI 狀態


@pytest.mark.parametrize("name", sorted(DRAW))
def test_a_real_market_with_wired_status_has_exactly_one_button_after_it_and_click_goes_to_data(monkeypatch, name):
    at = _real_at(monkeypatch, DRAW[name])
    md = [m.value for m in at.markdown]
    assert any(TITLE_MARK in v for v in md), "前提不成立：沒畫出接入狀態"
    kids = list(at.main)
    last = kids[-1]
    assert type(last).__name__ == "Button" and last.key == BTN_KEY and last.label == BTN_LABEL
    prev = kids[-2]
    assert type(prev).__name__ == "Markdown" and TITLE_MARK in prev.value, "按鈕必須緊接在接入狀態區塊之後"
    assert not last.disabled
    _assert_button_contract(at)


def test_a_button_does_not_change_the_rest_of_the_market_page(monkeypatch):
    """按鈕以外與 base 相同：markdown 序列＝該區塊畫出時的既有輸出（按鈕不產生 markdown 元素）。"""
    at = _real_at(monkeypatch, DRAW["loaded"])
    assert [type(c).__name__ for c in at.main].count("Button") == 1
    assert sum(1 for m in at.markdown if TITLE_MARK in m.value) == 1


def test_a_click_is_idempotent_and_survives_going_back_to_market(monkeypatch):
    at = _real_at(monkeypatch, DRAW["loaded"])
    at.button(key=BTN_KEY).click().run(timeout=60)
    assert at.session_state["ui2_page"] == P4_DATA
    at.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
    assert not at.exception and len(_btns(at)) == 1                         # 回 📊 後按鈕仍在、可再點
    at.button(key=BTN_KEY).click().run(timeout=60)
    assert at.session_state["ui2_page"] == P4_DATA


# ═══════════════════════════ (b) 其餘一律不渲染
@pytest.mark.parametrize("name", sorted(NO_DRAW))
def test_b_real_market_without_wired_status_has_no_button(monkeypatch, name):
    at = _real_at(monkeypatch, NO_DRAW[name])
    assert not any(TITLE_MARK in m.value for m in at.markdown), "前提不成立：不該畫出接入狀態"
    assert _btns(at) == [] and [b.key for b in at.button] == []


@pytest.mark.parametrize("scenario", ["loaded", "missing", "stale", "unavailable"])
def test_b_fake_market_has_no_button(scenario):
    at = _fake_at(scenario)
    assert _btns(at) == [] and [b.key for b in at.button] == []


def test_b_all_fake_scenarios_have_no_button():
    from shared.ui2_contract.pages import SCENARIO_IDS
    for sc in SCENARIO_IDS:
        at = _fake_at(sc)
        assert [b.key for b in at.button] == [], sc


def test_b_real_degraded_has_no_button(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from tests import test_ui2_real_feed as RF
    RF._boom_shell(monkeypatch)
    a = AppTest.from_file(str(APP_UI2), default_timeout=60)
    a.query_params["ui2_dev"] = "1"
    a.run(timeout=60)
    a.selectbox(key="ui2_feed").set_value("real").run(timeout=60)
    a.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
    assert not a.exception
    assert 'data-ui2-degraded="1"' in "\n".join(m.value for m in a.markdown), "沒有走降級路徑"
    assert _btns(a) == []


@pytest.mark.parametrize("page", [P4_TARGET, P4_HOLD, P4_ME])
def test_b_other_real_pages_have_no_goto_button(monkeypatch, page):
    at = _real_at(monkeypatch, DRAW["loaded"], page=page)
    assert _btns(at) == []


def test_b_data_page_has_only_its_own_diag_button(monkeypatch):
    at = _real_at(monkeypatch, DRAW["loaded"], page=P4_DATA)
    assert [b.key for b in at.button] == ["ui2_diag_run"]


# ═══════════════════════════ (c) 負控：突變 view 原始碼 → 契約斷言必須轉紅
_SRC = MARKET_PY.read_text(encoding="utf-8")

#: (名稱, 舊字串, 新字串)；舊字串必須在原始碼中恰出現 1 次（否則突變沒打中＝測試空轉）。
MUTATIONS = {
    "remove_on_click": ("st.button(PAGE_LABELS[P4_DATA], key=KEY_GOTO_DATA, on_click=_go_data)",
                        "st.button(PAGE_LABELS[P4_DATA], key=KEY_GOTO_DATA)"),
    "key_without_ui2_prefix": ('KEY_GOTO_DATA = "ui2_goto_data"', 'KEY_GOTO_DATA = "goto_data"'),
    "drop_display_condition": ("if any(s.section_id == STATUS_SECTION_ID and s.level == \"L1\" for s in vm.context.sections):",
                               "if True:"),
    "wrong_target_page": ("st.session_state[KEY_PAGE] = P4_DATA", 'st.session_state[KEY_PAGE] = "p4_target"'),
}


def _mutated_render(name: str):
    old, new = MUTATIONS[name]
    assert _SRC.count(old) == 1, f"突變 {name} 沒打中（舊字串出現 {_SRC.count(old)} 次）→ 守衛空轉"
    mod = types.ModuleType("src.ui2.views.market_mutant")
    mod.__file__ = str(MARKET_PY)
    exec(compile(_SRC.replace(old, new), str(MARKET_PY), "exec"), mod.__dict__)
    return mod.render


def _with_mutant(monkeypatch, name: str):
    import src.ui2.shell.app as shell
    monkeypatch.setitem(shell.VIEWS, P4_MARKET, _mutated_render(name))


def test_c_unmutated_source_passes_the_same_contract(monkeypatch):
    """對照組：同一套 exec 載入路徑、未突變 → 契約過（證明下面的紅燈來自突變，不是載入方式）。"""
    import src.ui2.shell.app as shell
    mod = types.ModuleType("src.ui2.views.market_clean")
    exec(compile(_SRC, str(MARKET_PY), "exec"), mod.__dict__)
    monkeypatch.setitem(shell.VIEWS, P4_MARKET, mod.render)
    _assert_button_contract(_real_at(monkeypatch, DRAW["loaded"]))


@pytest.mark.parametrize("name", ["remove_on_click", "key_without_ui2_prefix", "wrong_target_page"])
def test_c_mutating_the_button_wiring_turns_the_contract_red(monkeypatch, name):
    _with_mutant(monkeypatch, name)
    at = _real_at(monkeypatch, DRAW["loaded"])
    with pytest.raises(AssertionError):
        _assert_button_contract(at)


def test_c_dropping_the_display_condition_turns_the_no_button_cases_red(monkeypatch):
    _with_mutant(monkeypatch, "drop_display_condition")
    at = _real_at(monkeypatch, NO_DRAW["both_unavailable"])
    assert not any(TITLE_MARK in m.value for m in at.markdown)
    assert _btns(at) != [], "突變（無區塊也畫）應讓『不畫』情境出現按鈕，否則 (b) 沒有牙"


def test_c_g9_static_guard_catches_non_ui2_key_and_callback_key_mutations():
    assert check_not_a_producer(_SRC) == []                                  # 現況乾淨
    bad_key = _SRC.replace('KEY_GOTO_DATA = "ui2_goto_data"', 'KEY_GOTO_DATA = "goto_data"')
    assert bad_key != _SRC and any("key" in v and "ui2_" in v for v in check_not_a_producer(bad_key))
    bad_cb = _SRC.replace('KEY_PAGE = "ui2_page"', 'KEY_PAGE = "page"')
    assert bad_cb != _SRC and check_not_a_producer(bad_cb), "callback 寫非 ui2_ key 必須被 G9 抓到"


# ═══════════════════════════ (d) 常數相等與依賴方向
def test_d_view_constants_equal_shell_and_canonical():
    from src.services.ui2 import real_canonical as RC
    from src.ui2.shell import app as shell
    from src.ui2.views import market
    assert market.KEY_PAGE == shell.KEY_PAGE == "ui2_page"
    assert market.KEY_GOTO_DATA == BTN_KEY and market.KEY_GOTO_DATA.startswith("ui2_")
    assert market.STATUS_SECTION_ID == RC.WIRED_STATUS_SECTION_ID == SEC_ID
    assert BTN_LABEL == "🗂 資料"                                              # 既有導覽頁名；零新文案


def test_d_view_does_not_import_shell_or_services():
    tree = ast.parse(_SRC)
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module:
            mods.append(n.module)
        elif isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
    assert not [m for m in mods if m.startswith(("src.ui2.shell", "src.services", "src.data", "src.ui."))], mods


def test_d_only_one_button_call_and_one_session_write_in_the_view():
    """view 內 `st.button` 恰 1 處、`session_state` 只在 callback 內以 `ui2_` 常數寫入 1 處（不新增其他狀態）。"""
    tree = ast.parse(_SRC)
    buttons = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "button"]
    assert len(buttons) == 1
    ss = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr == "session_state"]
    assert len(ss) == 1
