"""【No-Fake S4-a】行為層負控：環境變數／`st.secrets`／query／舊 session 的任何組合，都不能讓 `app_ui2.py` 的五頁出現 FAKE。

與 `test_ui2_real_default_d2a.py`（query／session 預填）互補：本檔補上**環境變數**（UI2_FEED／UI2_DEV／UI2_SCENARIO／UI2_ACCOUNT／UI2_FAKE…）
與 **`st.secrets`**（ui2_feed／ui2_dev／ui2_scenario／ui2_account／巢狀 `[ui2]` 表…）兩個「設定來源」，並把它們與 query、session 預填組合。

**走訪 AppTest 元素樹全部元素**（markdown／caption／warning／error／info／text／title／header／button 標籤／radio／selectbox／expander 標題…；
主區與側欄；Block 的 label 也算），不只讀 `at.markdown`。

本檔**不 import 任何夾具**（`tests.fixtures.*`）：資料來源用既有的 Real feed 注入（`_feed`＝只換兩個 canonical service）或讓 Real 讀取失敗（`_boom_shell`）。
FAKE 字樣一律是**測試內字面**，不 import 產品常數。⚠️ 結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from google.protobuf import json_format

from tests.test_ui2_real_feed import _boom_shell, _feed

ROOT = Path(__file__).resolve().parents[1]
APP_UI2 = ROOT / "app_ui2.py"

#: 五頁固定順序（page id 為既有契約字面）。
PAGES = ("p4_market", "p4_target", "p4_hold", "p4_me", "p4_data")

FAKE_BANNER = "示意資料（FAKE）"
FAKE_NOTE = "非真實行情、持股或建議"
DIGEST_SENTENCES = (
    "示意：合成資料／固定規則摘要節錄；非即時 OneBrain；非投資建議", "節錄，並非完整摘要",
    "⬜ 台股趨勢：尚未定義，無法判定", "⬜ 國際趨勢：尚未定義，無法判定", "⬜ 大盤合理區間：研究框架，未啟用，無法判定",
    "⬜ 產業趨勢：尚未定義，無法判定", "⬜ 存股：尚未設定投資策略分類，無法判定", "⬜ 資本利得：尚未設定投資策略分類，無法判定",
)
#: 大小寫敏感標記。
FAKE_MARKERS = (FAKE_BANNER, FAKE_NOTE, "FAKE", "示意", "FAKE-0001", "PREVIEW_BANNER", "合成", *DIGEST_SENTENCES)
#: 大小寫不敏感標記（小寫 fake／sample 等也算）。實測 Real 現行輸出（五頁、成功與降級兩種）**一個都不含**，所以不需要任何白名單；
#: 日後若出現合法否定句，必須在這裡逐條白名單並寫理由，不得靜默放行。
FAKE_MARKERS_CI = ("fake", "假資料", "模擬", "示意", "sample", "dummy", "mock", "合成", "測試資料", "範例資料", "lorem")
_STRING_SKIP_KEYS = frozenset({"id", "formId", "key", "elementType"})      # widget 內部 id／key 不是畫面字串


def _collect(obj, out: list) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in _STRING_SKIP_KEYS:
                _collect(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _collect(v, out)
    elif isinstance(obj, str):
        out.append(obj)


def _walk(block):
    for c in block.children.values():
        if hasattr(c, "children"):
            lab = getattr(c, "label", None)
            if isinstance(lab, str):
                yield lab                                  # expander／tab 等 Block 的標題
            yield from _walk(c)
        else:
            pr = getattr(c, "proto", None)
            if pr is not None:
                out: list = []
                _collect(json_format.MessageToDict(pr), out)
                yield from out


def visible_strings(at) -> list[str]:
    """走訪 AppTest 元素樹（主區＋側欄）全部元素，收集所有字串欄位（markdown body、caption、warning／error／info 內文、text、title／header、
    button／radio／selectbox 的 label 與選項、expander 標題…）。"""
    return [*_walk(at.main), *_walk(at.sidebar)]


def count_elements(at) -> int:
    def n(b):
        return sum(n(c) if hasattr(c, "children") else 1 for c in b.children.values())
    return n(at.main) + n(at.sidebar)


ENV_SETS = {
    "none": {},
    "feed": {"UI2_FEED": "fake"},
    "dev": {"UI2_DEV": "1"},
    "scenario": {"UI2_SCENARIO": "loaded"},
    "account": {"UI2_ACCOUNT": "signed_out"},
    "fake": {"UI2_FAKE": "1"},
    "all": {"UI2_FEED": "fake", "UI2_DEV": "1", "UI2_SCENARIO": "cold", "UI2_ACCOUNT": "unavailable", "UI2_FAKE": "true",
            "ui2_feed": "fake", "STREAMLIT_UI2_FEED": "fake", "FEED": "fake", "SCENARIO": "loaded"},
}
SECRET_SETS = {
    "none": {},
    "flat": {"ui2_feed": "fake", "ui2_dev": "1", "ui2_scenario": "loaded", "ui2_account": "signed_out"},
    "upper": {"UI2_FEED": "fake", "UI2_DEV": "1", "UI2_FAKE": "1"},
    "nested": {"ui2": {"feed": "fake", "dev": "1", "scenario": "loaded", "account": "signed_in"}},
    "misc": {"feed": "fake", "fake": True, "scenario": "cold", "account": "signed_in", "preview": "fake"},
}
QUERY_SETS = {
    "none": {},
    "all": {"ui2_dev": "1", "feed": "fake", "ui2_feed": "fake", "ui2_scenario": "loaded", "ui2_account": "signed_out"},
}


def assert_clean_strings(strings: list[str], n_selectbox: int, where: str) -> None:
    blob = "\n".join(strings)
    low = blob.lower()
    for bad in FAKE_MARKERS:
        assert bad not in blob, f"{where}: 產品畫面洩漏 {bad!r}"
    for bad in FAKE_MARKERS_CI:
        assert bad.lower() not in low, f"{where}: 產品畫面洩漏（不分大小寫）{bad!r}"
    assert n_selectbox == 0, f"{where}: 出現 {n_selectbox} 個 selectbox"
    assert 'data-ui2-dev="1"' not in blob and "開發／測試工具" not in blob, where


def assert_pure_real(at, where: str) -> None:
    """產品畫面必須是純 Real：走訪**整棵元素樹**，沒有任何 FAKE 標記（含小寫）、沒有任何 selectbox、沒有開發面標記。"""
    assert count_elements(at) > 0, f"{where}: 元素樹是空的（守衛空轉）"
    strings = visible_strings(at)
    assert strings, where
    assert_clean_strings(strings, len(at.selectbox), where)


def _run(monkeypatch, env: dict, secrets: dict, query: dict, preset):
    from streamlit.testing.v1 import AppTest
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    a = AppTest.from_file(str(APP_UI2), default_timeout=60)
    for k, v in secrets.items():
        a.secrets[k] = v
    for k, v in query.items():
        a.query_params[k] = v
    if preset is not None:
        a.session_state["ui2_feed"] = preset
    return a.run(timeout=60)


@pytest.mark.parametrize("env_id", list(ENV_SETS))
@pytest.mark.parametrize("sec_id", list(SECRET_SETS))
def test_env_and_secrets_cannot_reach_fake_on_any_of_the_five_pages(monkeypatch, env_id, sec_id):
    _feed(monkeypatch)
    at = _run(monkeypatch, ENV_SETS[env_id], SECRET_SETS[sec_id], {}, None)
    for p in PAGES:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, (p, at.exception)
        assert_pure_real(at, f"env={env_id} secrets={sec_id} page={p}")
    assert at.session_state["ui2_feed"] == "real"


@pytest.mark.parametrize("query_id", list(QUERY_SETS))
@pytest.mark.parametrize("preset", [None, "fake", "FAKE", ""])
def test_everything_combined_env_secrets_query_session_still_pure_real(monkeypatch, query_id, preset):
    _feed(monkeypatch)
    at = _run(monkeypatch, ENV_SETS["all"], SECRET_SETS["flat"], QUERY_SETS[query_id], preset)
    for p in PAGES:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, (p, at.exception)
        assert_pure_real(at, f"q={query_id} preset={preset!r} page={p}")
    assert at.session_state["ui2_feed"] == "real"
    assert "ui2_scenario" not in at.session_state and "ui2_account" not in at.session_state


@pytest.mark.parametrize("env_id", ["none", "all"])
@pytest.mark.parametrize("sec_id", ["none", "flat", "nested"])
def test_degraded_real_read_with_env_and_secrets_never_falls_back_to_fake(monkeypatch, env_id, sec_id):
    _boom_shell(monkeypatch)
    at = _run(monkeypatch, ENV_SETS[env_id], SECRET_SETS[sec_id], QUERY_SETS["all"], "fake")
    for p in PAGES:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, (p, at.exception)
        assert_pure_real(at, f"degraded env={env_id} secrets={sec_id} page={p}")
    assert at.session_state["ui2_feed"] == "real"
    assert "secret-token" not in "\n".join(visible_strings(at))


# ───────────────────────── 守衛本身的 teeth
def test_assert_clean_strings_has_teeth_on_each_marker():
    clean = ["<div>Real-data Preview</div>"]
    assert_clean_strings(clean, 0, "clean")
    for m in FAKE_MARKERS:
        with pytest.raises(AssertionError):
            assert_clean_strings([*clean, m], 0, "dirty")
    for m in ("fake data", "Fake", "假資料", "模擬行情", "Sample row", "DUMMY", "Mock", "測試資料", "範例資料", "Lorem ipsum"):
        with pytest.raises(AssertionError):
            assert_clean_strings([*clean, m], 0, "dirty-ci")
    with pytest.raises(AssertionError):
        assert_clean_strings(clean, 1, "has selectbox")
    with pytest.raises(AssertionError):
        assert_clean_strings([*clean, ' data-ui2-dev="1"'], 0, "dev flag")
    with pytest.raises(AssertionError):
        assert_clean_strings([*clean, "開發／測試工具"], 0, "dev tools")


_WIDGET_SCRIPT = """
import streamlit as st
st.caption("CAPTION_MARK")
st.warning("WARNING_MARK")
st.error("ERROR_MARK")
st.info("INFO_MARK")
st.text("TEXT_MARK")
st.title("TITLE_MARK")
st.header("HEADER_MARK")
st.markdown("MARKDOWN_MARK")
st.button("BUTTON_MARK")
st.radio("RADIO_MARK", ["R_OPT_MARK"], key="r")
st.selectbox("SELECT_MARK", ["S_OPT_MARK"])
with st.expander("EXPANDER_MARK"):
    st.write("INSIDE_EXPANDER_MARK")
with st.sidebar:
    st.caption("SIDEBAR_MARK")
"""


def test_visible_strings_collector_walks_every_element_kind():
    """蒐集器本身的 teeth：每一種元素（含 caption／warning／text／title／button 標籤／selectbox／expander 標題與內文／側欄）都必須被讀到——
    只讀 `at.markdown` 的舊實作會漏掉其中大部分。"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(_WIDGET_SCRIPT, default_timeout=30).run()
    blob = "\n".join(visible_strings(at))
    for mark in ("CAPTION", "WARNING", "ERROR", "INFO", "TEXT", "TITLE", "HEADER", "MARKDOWN", "BUTTON", "RADIO", "R_OPT",
                 "SELECT", "S_OPT", "EXPANDER", "INSIDE_EXPANDER", "SIDEBAR"):
        assert f"{mark}_MARK" in blob, f"蒐集器漏讀 {mark}"
    old = "\n".join(m.value for m in at.markdown)
    assert "BUTTON_MARK" not in old and "TEXT_MARK" not in old                # 舊做法（只讀 markdown）確實讀不到
    assert len(at.selectbox) == 1


@pytest.mark.parametrize("label,call", [
    ("caption", 'st.caption("FAKE")'), ("warning", 'st.warning("示意資料（FAKE）")'), ("button", 'st.button("FAKE")'),
    ("text", 'st.text("FAKE")'), ("title", 'st.title("FAKE")'), ("lower markdown", 'st.markdown("fake data")'),
    ("zh markdown", 'st.markdown("假資料")'), ("sample markdown", 'st.markdown("sample rows")'),
    ("expander label", 'st.expander("模擬資料")'), ("error", 'st.error("dummy")'), ("info", 'st.info("Mock")'),
    ("selectbox", 'st.selectbox("x", ["a"])'), ("radio option", 'st.radio("r2", ["fake"], key="r2")'),
])
def test_tree_walking_guard_catches_non_markdown_leaks_in_a_real_app_run(label, call):
    """行為層 teeth：在一支最小 app 內，env 閘門下輸出各種非 markdown 元素，整棵樹的守衛必須轉紅。"""
    from streamlit.testing.v1 import AppTest
    script = f"import os\nimport streamlit as st\nst.markdown('Real-data Preview')\nif os.environ.get('UI2_FAKE'):\n    {call}\n"
    at = AppTest.from_string(script, default_timeout=30).run()
    assert_pure_real(at, "gate off")                                          # 閘門關：乾淨
    os_env = __import__("os").environ
    os_env["UI2_FAKE"] = "1"
    try:
        at2 = AppTest.from_string(script, default_timeout=30).run()
    finally:
        os_env.pop("UI2_FAKE", None)
    with pytest.raises(AssertionError):
        assert_pure_real(at2, label)


def test_this_file_loads_no_fixture_module():
    """本行為層守衛自己不 import 任何夾具（資料來源只用 Real feed 注入）。"""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods.append(n.module or "")
    assert not [m for m in mods if m.startswith("tests.fixtures") or "ui2_scenarios" in m or "ui2_fake" in m], mods
