"""【No-Fake S4-a】行為層負控：環境變數／`st.secrets`／query／舊 session 的任何組合，都不能讓 `app_ui2.py` 的五頁出現 FAKE。

與 `test_ui2_real_default_d2a.py`（query／session 預填）互補：本檔補上**環境變數**（UI2_FEED／UI2_DEV／UI2_SCENARIO／UI2_ACCOUNT／UI2_FAKE…）
與 **`st.secrets`**（ui2_feed／ui2_dev／ui2_scenario／ui2_account／巢狀 `[ui2]` 表…）兩個「設定來源」，並把它們與 query、session 預填組合。

本檔**不 import 任何夾具**（`tests.fixtures.*`）：資料來源用既有的 Real feed 注入（`_feed`＝只換兩個 canonical service）或讓 Real 讀取失敗（`_boom_shell`）。
FAKE 字樣一律是**測試內字面**，不 import 產品常數。⚠️ 結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.test_ui2_real_feed import _blob, _boom_shell, _feed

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
FAKE_MARKERS = (FAKE_BANNER, FAKE_NOTE, "FAKE", "示意", "FAKE-0001", "PREVIEW_BANNER", "合成", *DIGEST_SENTENCES)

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


def assert_pure_real(blob: str, n_selectbox: int, where: str) -> None:
    """產品畫面必須是純 Real：沒有任何 FAKE 標記、沒有任何 selectbox（資料來源／場景／帳戶控制）、沒有開發面標記。"""
    for bad in FAKE_MARKERS:
        assert bad not in blob, f"{where}: 產品畫面洩漏 {bad!r}"
    assert n_selectbox == 0, f"{where}: 出現 {n_selectbox} 個 selectbox"
    assert 'data-ui2-dev="1"' not in blob and "開發／測試工具" not in blob, where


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
        assert_pure_real(_blob(at), len(at.selectbox), f"env={env_id} secrets={sec_id} page={p}")
    assert at.session_state["ui2_feed"] == "real"


@pytest.mark.parametrize("query_id", list(QUERY_SETS))
@pytest.mark.parametrize("preset", [None, "fake", "FAKE", ""])
def test_everything_combined_env_secrets_query_session_still_pure_real(monkeypatch, query_id, preset):
    _feed(monkeypatch)
    at = _run(monkeypatch, ENV_SETS["all"], SECRET_SETS["flat"], QUERY_SETS[query_id], preset)
    for p in PAGES:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, (p, at.exception)
        assert_pure_real(_blob(at), len(at.selectbox), f"q={query_id} preset={preset!r} page={p}")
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
        assert_pure_real(_blob(at), len(at.selectbox), f"degraded env={env_id} secrets={sec_id} page={p}")
    assert at.session_state["ui2_feed"] == "real"
    assert "secret-token" not in _blob(at)


# ───────────────────────── 守衛本身的 teeth
def test_assert_pure_real_has_teeth_on_each_marker():
    clean = "<div>Real-data Preview</div>"
    assert_pure_real(clean, 0, "clean")
    for m in FAKE_MARKERS:
        with pytest.raises(AssertionError):
            assert_pure_real(clean + m, 0, "dirty")
    with pytest.raises(AssertionError):
        assert_pure_real(clean, 1, "has selectbox")
    with pytest.raises(AssertionError):
        assert_pure_real(clean + ' data-ui2-dev="1"', 0, "dev flag")
    with pytest.raises(AssertionError):
        assert_pure_real(clean + "開發／測試工具", 0, "dev tools")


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
