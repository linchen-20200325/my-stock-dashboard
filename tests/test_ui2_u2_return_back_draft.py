"""U2 草稿：跨頁「返回」鈕＋`ui2_ret_origin` 寫入點（`RETURN_BACK_DRAFT` 預設關）。真實殼 AppTest。"""
from __future__ import annotations

import pytest

import src.ui2.shell.app as SHELL
from shared.ui2_contract import return_keep as RK
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET, PAGE_LABELS
from tests.test_ui2_real_feed import _at, session_write_log, unapproved_session_writes  # noqa: F401  (fixture＋函式)

BACK = "ui2_return_back"


def _go(at, page):
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not at.exception, at.exception
    return at


def _state(at):
    return dict(at.session_state.filtered_state)


def test_default_off_writes_nothing_and_shows_no_back_button():
    assert SHELL.RETURN_BACK_DRAFT is False
    at = _at()
    _go(at, P4_MARKET)
    _go(at, P4_TARGET)
    assert RK.KEEP_RET_ORIGIN not in _state(at) and not [b for b in at.button if b.key == BACK]


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(SHELL, "RETURN_BACK_DRAFT", True)


@pytest.mark.parametrize("origin", [P4_MARKET, P4_HOLD, P4_ME, P4_DATA])
def test_origin_recorded_and_back_button_returns_to_origin(on, origin):
    at = _at()
    _go(at, origin)
    assert _state(at).get(RK.KEEP_RET_ORIGIN) == origin
    _go(at, P4_TARGET)
    assert _state(at).get(RK.KEEP_RET_ORIGIN) == origin          # 標的頁不覆寫來源
    btn = [b for b in at.button if b.key == BACK]
    assert len(btn) == 1 and PAGE_LABELS[origin] in btn[0].label
    btn[0].click().run(timeout=60)
    assert not at.exception and at.radio(key="ui2_page").value == origin


def test_no_back_button_without_a_valid_origin_and_tampered_origin_is_ignored(on):
    at = _at()
    _go(at, P4_TARGET)                                            # 直接進標的頁（沒有來源）
    # 預設起始頁為市場頁 ⇒ 先寫了來源；清掉再竄改，驗證 fail closed
    for bad in ("evil", 7, None, P4_TARGET, "", ["x"]):
        at.session_state[RK.KEEP_RET_ORIGIN] = bad
        at.run(timeout=60)
        assert not at.exception
        assert not [b for b in at.button if b.key == BACK], bad


def test_market_period_is_still_kept_after_going_back(on):
    at = _at()
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    _go(at, P4_TARGET)
    [b for b in at.button if b.key == BACK][0].click().run(timeout=60)
    assert at.radio(key="ui2_page").value == P4_MARKET and at.radio(key="ui2_kbar_days").value == 60


def test_only_approved_keys_are_written_and_back_never_carries_a_symbol(on, session_write_log):
    at = _at()
    session_write_log.clear()
    _go(at, P4_HOLD)
    _go(at, P4_TARGET)
    # 寫入守衛只看 `st.session_state[...] = ` 的程式寫入：導覽 radio 的值由 widget 自己管理，不經此路徑
    assert unapproved_session_writes(session_write_log) == []
    written = {k: v for k, v in session_write_log.values}
    assert written == {RK.KEEP_RET_ORIGIN: P4_HOLD}, session_write_log.values
    assert not any(k.startswith("ui2_") and "symbol" in k for k in _state(at))


def test_back_click_writes_the_nav_key_and_that_is_exactly_the_gate_to_approve(on, session_write_log):
    """誠實揭露：「返回」鈕 on_click 會程式寫 `ui2_page`（導覽鍵）。現行寫入守衛 `unapproved_session_writes` 把它列為違規＝
    本草稿翻開旗標前，D-R3 必須由本人核准並同步調整守衛（單向、僅放行『返回回呼寫來源頁』）；本測試把這個事實釘住，避免被悄悄忽略。"""
    at = _at()
    _go(at, P4_HOLD)
    _go(at, P4_TARGET)
    session_write_log.clear()
    [b for b in at.button if b.key == BACK][0].click().run(timeout=60)
    assert ("__setitem__", "ui2_page") in list(session_write_log)
    assert unapproved_session_writes(session_write_log) != []


@pytest.mark.parametrize("bad", ["evil", None, 7, "", ["x"], P4_TARGET, "ui2_page", "2330"])
def test_go_back_negative_control_non_whitelisted_origin_never_navigates(monkeypatch, bad):
    """`_go_back` 白名單負控（O1 NIT）：非白名單（含標的頁自身、代號字串）不得寫 `ui2_page`；把守衛改成 `if True` 此測即紅。"""
    state: dict = {}
    monkeypatch.setattr(SHELL.st, "session_state", state)
    SHELL._go_back(bad)
    assert state == {}, bad


@pytest.mark.parametrize("ok", [P4_MARKET, P4_HOLD, P4_ME, P4_DATA])
def test_go_back_whitelisted_origin_navigates_and_writes_only_the_nav_key(monkeypatch, ok):
    state: dict = {}
    monkeypatch.setattr(SHELL.st, "session_state", state)
    SHELL._go_back(ok)
    assert state == {SHELL.KEY_PAGE: ok}


# ── U2 擴充：跳轉（📊／💼／👤 → 🎯；旗標預設關；不帶代號）──────────────────────────────
JUMP = "ui2_jump_target"


def test_jump_default_off_shows_no_jump_button():
    assert SHELL.JUMP_TARGET_DRAFT is False
    at = _at()
    for pg in (P4_MARKET, P4_HOLD, P4_ME, P4_TARGET, P4_DATA):
        _go(at, pg)
        assert not [b for b in at.button if b.key == JUMP], pg


@pytest.fixture
def jump_on(monkeypatch):
    monkeypatch.setattr(SHELL, "RETURN_BACK_DRAFT", True)
    monkeypatch.setattr(SHELL, "JUMP_TARGET_DRAFT", True)


@pytest.mark.parametrize("origin", [P4_MARKET, P4_HOLD, P4_ME])
def test_jump_from_allowed_pages_lands_on_target_with_back_to_origin(jump_on, origin):
    at = _at()
    _go(at, origin)
    btn = [b for b in at.button if b.key == JUMP]
    assert len(btn) == 1
    btn[0].click().run(timeout=60)
    assert not at.exception and at.radio(key="ui2_page").value == P4_TARGET
    back = [b for b in at.button if b.key == BACK]
    assert len(back) == 1 and PAGE_LABELS[origin] in back[0].label         # 跳轉＋返回成組


@pytest.mark.parametrize("page", [P4_TARGET, P4_DATA])
def test_jump_button_absent_on_target_and_data_pages(jump_on, page):
    at = _at()
    _go(at, page)
    assert not [b for b in at.button if b.key == JUMP]


def test_jump_writes_only_the_nav_key_and_no_symbol(jump_on, session_write_log):
    at = _at()
    _go(at, P4_HOLD)
    session_write_log.clear()
    [b for b in at.button if b.key == JUMP][0].click().run(timeout=60)
    keys = {k for op, k in session_write_log if op == "__setitem__"}
    assert "ui2_page" in keys
    assert not (keys & {"ui2_keep_lookup_text"})                             # ⛔ 不帶代號


@pytest.mark.parametrize("bad", ["evil", None, 7, "", ["x"], P4_MARKET, P4_HOLD, "2330"])
def test_go_jump_negative_control_only_target_is_accepted(monkeypatch, bad):
    state: dict = {}
    monkeypatch.setattr(SHELL.st, "session_state", state)
    SHELL._go_jump(bad)
    assert state == {}, bad


def test_go_jump_target_writes_only_the_nav_key(monkeypatch):
    state: dict = {}
    monkeypatch.setattr(SHELL.st, "session_state", state)
    SHELL._go_jump(P4_TARGET)
    assert state == {SHELL.KEY_PAGE: P4_TARGET}
