"""P3 個人持股唯讀接入 Phase 2 —— 殼／view 層整合測試（AppTest；注入假 snapshot 與合成 panel；零網路）。

守衛：
- `holdings=None`／未設定態 panel 與「沒有這個功能」畫面逐位元相同（整棵元素樹的 proto 相等；五頁都比）；
- 只有 💼／👤 兩頁多出控制項；其他三頁在任何 panel 下都不變；
- 殼層寫的 session key 一律 `ui2_` 前綴（G9）、不放 token／列；
- 按鈕的 `on_click` 只把 L3 閉包接上（點一下呼叫一次）。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import re

import pytest
from streamlit.testing.v1 import AppTest

from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S, HoldingsAuthView, HoldingsReadView
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET, PAGE_IDS
from src.services.ui2.real_canonical import RealFeedSnapshot

SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)
LOGIN_URL = "https://accounts.google.com/o/oauth2/v2/auth?state=ro1.synthetic"
ROWS = (HoldingRowView("2330", 3, 600.5), HoldingRowView("0050", None, 150))

# 本檔專用的 session 參數名（AppTest 腳本與測試之間傳遞物件用；不是產品 key）
_PANEL_KEY = "_p3_test_panel"
_PASS_KEY = "_p3_test_pass_holdings"


def view(state: S, reason=None, **kw) -> HoldingsReadView:
    return HoldingsReadView(HoldingsAuthView(state, reason), **kw)


def noop() -> None:
    return None


UNCONFIGURED = HoldingsPanel(view(S.UNCONFIGURED))
LOGGED_OUT = HoldingsPanel(view(S.LOGGED_OUT), login_url=LOGIN_URL)
ERROR_PANEL = HoldingsPanel(view(S.ERROR, "http_5xx"), on_reload=noop, on_logout=noop)
AUTHORIZED = HoldingsPanel(view(S.AUTHORIZED, rows=ROWS, rows_seen=2, read_at="2026-01-01T00:00:00+00:00"),
                           on_reload=noop, on_logout=noop)


@pytest.fixture(autouse=True)
def _snapshot(monkeypatch):
    from src.ui2.shell import app as shell
    monkeypatch.setattr(shell, "read_real_snapshot", lambda **_k: SNAP)


def script():
    import streamlit as st
    from src.ui2.shell.app import run
    if st.session_state.get("_p3_test_pass_holdings"):
        run(holdings=st.session_state.get("_p3_test_panel"))
    else:
        run()


def start(panel=None, *, pass_holdings: bool = True, page: str = P4_HOLD) -> AppTest:
    at = AppTest.from_function(script, default_timeout=60)
    at.session_state[_PASS_KEY] = pass_holdings
    at.session_state[_PANEL_KEY] = panel
    at.session_state["ui2_page"] = page
    at.run(timeout=60)
    assert not at.exception, [e.value for e in at.exception]
    return at


def dump(node) -> list:
    out = []
    for child in node.children.values():
        if hasattr(child, "children") and getattr(child, "children", None) is not None and type(child).__name__ == "Block":
            out.append((child.type, dump(child)))
        else:
            out.append((child.type, str(getattr(child, "proto", ""))))
    return out


def screen(at: AppTest) -> list:
    return dump(at.main)


def goto(at: AppTest, page: str) -> AppTest:
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not at.exception, [e.value for e in at.exception]
    return at


def controls(at: AppTest) -> dict:
    return {"link": [str(b.proto) for b in at.get("link_button")],
            "buttons": sorted(b.label for b in at.button)}


# ════════════════════════════════════════════════════════════════════
# 傳 None／未設定 panel ＝ 與沒傳逐位元相同（五頁都比）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", PAGE_IDS)
def test_none_and_unconfigured_panel_render_exactly_like_no_feature(page):
    baseline = screen(start(None, pass_holdings=False, page=page))
    assert baseline                                                                 # 守衛不是空轉
    assert screen(start(None, pass_holdings=True, page=page)) == baseline
    assert screen(start(UNCONFIGURED, pass_holdings=True, page=page)) == baseline


def test_unconfigured_panel_draws_no_control_and_writes_no_session_key():
    plain = start(None, pass_holdings=False)
    cfg = start(UNCONFIGURED)
    assert controls(cfg) == controls(plain) and controls(cfg)["link"] == []
    assert set(cfg.session_state.filtered_state) - {_PASS_KEY, _PANEL_KEY} == set(plain.session_state.filtered_state) - {_PASS_KEY, _PANEL_KEY}


# ════════════════════════════════════════════════════════════════════
# 控制項：只有 💼／👤、只在已設定時
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_logged_out_panel_adds_one_native_login_link_and_nothing_else(page):
    plain = controls(start(None, pass_holdings=False, page=page))
    got = controls(start(LOGGED_OUT, page=page))
    assert len(got["link"]) == 1 and LOGIN_URL in got["link"][0] and H.DRAFT_LABEL_LOGIN in got["link"][0]
    assert got["buttons"] == plain["buttons"]                                       # 沒有登出／重新讀取


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
@pytest.mark.parametrize("panel", [AUTHORIZED, ERROR_PANEL], ids=["authorized", "error"])
def test_token_holding_panel_adds_reload_and_logout_buttons_and_no_login_link(page, panel):
    plain = controls(start(None, pass_holdings=False, page=page))
    got = controls(start(panel, page=page))
    assert got["link"] == []
    assert got["buttons"] == sorted(plain["buttons"] + [H.DRAFT_LABEL_LOGOUT, H.DRAFT_LABEL_RELOAD])


# Q9（GPT #1199）：🗂 資料頁的「Active Sheet 連線」欄改接同一個 panel（見 tests/test_ui2_data_sheet_status_q9.py）→ 本守衛不再含資料頁；
# 資料頁「除該欄外逐位元不變」由 Q9 測試釘住。市場／標的頁在任何 panel 下仍逐位元相同。
@pytest.mark.parametrize("page", [P4_MARKET, P4_TARGET])
@pytest.mark.parametrize("panel", [LOGGED_OUT, ERROR_PANEL, AUTHORIZED], ids=["logged_out", "error", "authorized"])
def test_other_two_pages_are_identical_under_any_panel(page, panel):
    assert screen(start(panel, page=page)) == screen(start(None, pass_holdings=False, page=page))


def test_switching_pages_back_and_forth_keeps_controls_only_on_the_two_pages():
    at = start(LOGGED_OUT, page=P4_MARKET)
    assert controls(at)["link"] == []
    assert len(controls(goto(at, P4_HOLD))["link"]) == 1
    assert len(controls(goto(at, P4_ME))["link"]) == 1
    assert controls(goto(at, P4_DATA))["link"] == []


@pytest.mark.parametrize("which,label", [("on_reload", H.DRAFT_LABEL_RELOAD), ("on_logout", H.DRAFT_LABEL_LOGOUT)])
def test_clicking_a_control_calls_exactly_that_l3_closure_once(which, label):
    calls: list[str] = []
    panel = HoldingsPanel(AUTHORIZED.read, on_reload=lambda: calls.append("on_reload"),
                          on_logout=lambda: calls.append("on_logout"))
    at = start(panel)
    next(b for b in at.button if b.label == label).click().run(timeout=60)
    assert not at.exception and calls == [which]


# ════════════════════════════════════════════════════════════════════
# 畫面內容：未登入沒有任何值；已授權只有 Sheet 原值
# ════════════════════════════════════════════════════════════════════
def _page_text(at: AppTest) -> str:
    return "\n".join(str(getattr(e, "proto", "")) for e in at.main)


# Streamlit 內部元件 id（形如 `$$ID-<32 位 hex>-ui2_nav`）：hex 部分隨機，偶爾含「0050」等數字串，
# 不是使用者可見文字。只剝「$$ID-＋32 位 hex＋-」這段隨機前綴；key 後綴完整保留給下方原掃描，
# 一般文字（含單獨的 0050）不受影響。
_COMPONENT_ID_RE = re.compile(r"\$\$ID-[0-9a-f]{32}-")


def _strip_component_ids(text: str) -> str:
    return _COMPONENT_ID_RE.sub("", text)


def _assert_no_holdings_leak(text: str, base: str, page) -> None:
    zero_pct = re.compile(r"(?<![0-9.])0%")                                          # 不是 100%／10% 的尾巴
    text, base = _strip_component_ids(text), _strip_component_ids(base)
    for bad in ("2330", "0050", "0 檔", "0檔", "lots", "avg_price", H.DRAFT_TEXT_CONNECTED_READONLY):
        assert bad not in text, (page, bad)
    assert len(zero_pct.findall(text)) <= len(zero_pct.findall(base)), page           # 沒有比「沒有這個功能」多出任何 0%


def test_logged_out_screen_has_no_holdings_value_zero_or_count():
    for page in (P4_HOLD, P4_ME):
        text = _page_text(start(LOGGED_OUT, page=page))
        base = _page_text(start(None, pass_holdings=False, page=page))
        _assert_no_holdings_leak(text, base, page)


def test_id_filter_negative_control_visible_text_still_fails():
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak('text: "持股 0050"', "", "x")                         # 可見文字含 0050 仍紅
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak('text: "2330（lots 3）"', "", "x")
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak('text: "0 檔"', "", "x")
    with pytest.raises(AssertionError):                                              # id 旁邊的可見文字也不被吃掉
        _assert_no_holdings_leak('id: "$$ID-8be995c0b096d3fd765f650c97e183ae-ui2_nav"\ntext: "0050"', "", "x")


_H32 = "8be995c0b096d3fd765f650c97e183ae"


@pytest.mark.parametrize("line", [
    f'id: "$$ID-{_H32}-ui2_nav" text: "0050"',                                      # id 後同一行緊接可見文字
    f'$$ID-{_H32}-ui2_page 2330',                                                    # id 後空白接代號
    f'$$ID-{_H32}-ui2_nav 0 檔',                                                     # id 後接「0 檔」
    f'text: "2330" id: "$$ID-{_H32}-ui2_nav"',                                       # id 前有可見文字
    f'0050 $$ID-{_H32}-ui2_page 2330',                                               # id 前後各一
    f'id: "$$ID-{_H32}-ui2_nav" text: "lots 3" id: "$$ID-{_H32}-ui2_page"',         # 兩個 id 夾可見文字
])
def test_id_filter_negative_control_same_line_visible_text_after_id_still_fails(line):
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak(line, "", "x")


_H31_0050 = "8be995c0b0960050765f650c97e183a"        # 31 位 hex（含 0050）
_H32_0050 = "8b0050c0b096d3fd765f650c97e183ae"        # 32 位 hex（含 0050）
assert len(_H31_0050) == 31 and len(_H32_0050) == 32


@pytest.mark.parametrize("line", [
    '$$ID-0050-ui2_nav',                                  # 短 hex（4 位）含 0050：不是 32 位，不得被剝
    '$$ID-a2330b-ui2_nav',                                # 短 hex（6 位）含 2330
    f'$$ID-{_H31_0050}-ui2_nav',                          # 31 位 hex：差一位也不得被剝
    f'$$ID-{_H32_0050}0-ui2_nav',                         # 33 位 hex：超長不得被剝
], ids=["short4_0050", "short6_2330", "hex31", "hex33"])
def test_id_filter_negative_control_hex_length_must_be_exactly_32(line):
    with pytest.raises(AssertionError):                    # 擋住 `[0-9a-f]+` 之類長度不限的放寬
        _assert_no_holdings_leak(line, "", "x")


def test_id_filter_negative_control_requires_dollar_id_prefix():
    with pytest.raises(AssertionError):                    # 擋住拿掉 `$$ID-` 前綴錨點
        _assert_no_holdings_leak(f'{_H32_0050}-ui2_nav', "", "x")
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak(f'ID-{_H32_0050}-ui2_nav', "", "x")


def test_id_filter_negative_control_requires_trailing_dash():
    with pytest.raises(AssertionError):                    # 擋住不要求結尾 `-`
        _assert_no_holdings_leak(f'$$ID-{_H32_0050}ui2_nav', "", "x")
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak(f'$$ID-{_H32_0050} 2330', "", "x")


@pytest.mark.parametrize("line", [
    '$$ID-xx0050xx-ui2_nav',                              # 非 hex 字元：`.*-`／`[^-]*-` 會誤剝
    '$$ID-zz2330-ui2_nav',
    f'$$ID-{_H32}-ui2_nav text: "0050" a-b',              # 貪婪 `.*-` 會一路吃到最後一個 `-`，吞掉可見的 0050
], ids=["nonhex_0050", "nonhex_2330", "greedy_swallows_visible"])
def test_id_filter_negative_control_only_hex_chars_and_non_greedy(line):
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak(line, "", "x")


def test_id_filter_negative_control_hash_only_0050_does_not_fail():
    _assert_no_holdings_leak('id: "$$ID-8b0050c0b096d3fd765f650c97e183ae-ui2_nav"', "", "x")
    _assert_no_holdings_leak('id: "$$ID-00500050005000500050005000500050-ui2_page"', "", "x")


@pytest.mark.parametrize("line", [
    f'text: "$$ID-{_H32}-0050"',                                                    # A key 後綴即代號
    f'text: "$$ID-{_H32}-ui2_hold0050"',                                             # B key 內嵌代號
    f'body: "$$ID-{_H32}-ui2_hold_2330"',                                            # C key 內嵌 2330
    f'text: "$$ID-{_H32}-lots"',                                                     # D key 後綴為禁字 lots
    f'id: "$$ID-{_H32}-ui2_hold_2330"',                                              # E 真 id 欄位、key 含代號
], ids=["A_key_0050", "B_key_hold0050", "C_key_hold_2330", "D_key_lots", "E_id_field_key_2330"])
def test_id_filter_negative_control_key_suffix_with_holding_token_still_fails(line):
    with pytest.raises(AssertionError):
        _assert_no_holdings_leak(line, "", "x")


def test_authorized_hold_screen_shows_only_raw_sheet_values():
    text = _page_text(start(AUTHORIZED, page=P4_HOLD))
    assert "2330（lots 3、avg_price 600.5）" in text and "0050（lots ⬜ 資料未備、avg_price 150）" in text
    base = _page_text(start(None, pass_holdings=False, page=P4_HOLD))
    for bad in ("損益", "OneBrain", "0 檔"):                                          # 靜態版面本來就有的字樣不算；不得比「沒有這個功能」更多
        assert text.count(bad) <= base.count(bad), bad


def test_error_screen_says_source_unavailable_with_category_and_no_reason_code():
    text = _page_text(start(ERROR_PANEL, page=P4_HOLD))
    assert "來源目前不可用" in text and H.DRAFT_CATEGORY_NETWORK in text and "http_5xx" not in text


# ════════════════════════════════════════════════════════════════════
# G9（行為面）：殼層 session key 一律 ui2_ 前綴；token／列不進 session
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("panel", [LOGGED_OUT, ERROR_PANEL, AUTHORIZED], ids=["logged_out", "error", "authorized"])
def test_g9_shell_with_holdings_writes_only_ui2_prefixed_keys_and_never_values(panel):
    at = start(panel, page=P4_HOLD)
    goto(at, P4_ME)
    goto(at, P4_HOLD)
    keys = set(at.session_state.filtered_state) - {_PASS_KEY, _PANEL_KEY}
    assert keys and all(k.startswith("ui2_") for k in keys), keys
    blob = repr({k: at.session_state[k] for k in keys})
    for bad in ("2330", "0050", "600.5", "SYNTHETIC", LOGIN_URL):
        assert bad not in blob
