"""D2-A（客戶 #1199 comment 7052908287，極窄授權）：獨立 `app_ui2.py` Preview 的一般入口預設以 Real-data Preview 呈現。

本檔釘：①預設 Real ②開發面不可達（R23.177 前：可切 FAKE 且持久） ③殘留預填值被忽略（R23.177 前：預填值不被覆蓋）
④Real 整體失敗只降級、不自動切 FAKE ⑤Real 缺值誠實 ⬜ ⑥session 寫入與 import 邊界不放寬。以下結論為作者自跑，未經第二組驗證。

R23.177 No-Fake（客戶硬規則）：產品端不再有 FAKE 路徑／開發面／資料來源播種。②③⑥與 AST 末項由「FAKE 軸存在」翻成「不可達」
負控；①④⑤沿用原斷言（僅 `session_state["ui2_feed"]=="real"` 因該鍵不再存在，改為斷言它不存在）。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

import shared.ui2_contract.text as T
from shared.ui2_contract.pages import FEED_FAKE, FEED_REAL, SCENARIO_REAL
from tests.test_ui2_real_feed import (  # noqa: F401  (session_write_log 為 fixture，須在本模組命名空間)
    ALLOWED_UI2_WRITES, _blob, _boom_shell, _feed, _twii_view, session_write_log,
)

ROOT = Path(__file__).resolve().parents[1]
APP_UI2 = ROOT / "app_ui2.py"


def _run(*, dev: bool = False, preset: str | None = None):
    """`dev`／`preset` 是產品端已移除的殘值：刻意仍可注入，當作『惡意／過期輸入』驗證產品忽略它們。"""
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(APP_UI2), default_timeout=60)
    if dev:
        a.query_params["ui2_dev"] = "1"
    if preset is not None:
        a.session_state["ui2_feed"] = preset
    return a.run(timeout=60)


def test_shell_has_no_feed_selection_constants_left():
    """B 類翻轉（原：播種常數與契約常數相等）→ 殼已無任何資料來源選擇常數。契約層 FEED_* 仍在 shared（L0，本批不動）。"""
    from src.ui2.shell import app as shell
    assert FEED_REAL == "real" and FEED_FAKE == "fake"
    for name in ("FEED_REAL", "FEED_FAKE", "KEY_FEED", "KEY_SCENARIO", "KEY_ACCOUNT", "DEV_FLAG_PARAM", "dev_surface_enabled",
                 "get_preview_page_vm", "preview_feed"):
        assert not hasattr(shell, name), name


# ① 一般入口預設 Real
def test_default_entry_is_real_data_preview(monkeypatch):
    _feed(monkeypatch)
    at = _run()
    blob = _blob(at)
    assert not at.exception and "ui2_feed" not in at.session_state
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and T.PREVIEW_BANNER_TEXT not in blob and "FAKE" not in blob
    assert f'data-ui2-scenario="{SCENARIO_REAL}"' in blob
    assert len(at.selectbox) == 0                                  # 一般入口仍無任何開發面控制
    assert "23,456" in blob                                        # 注入的 Real 台股卡存在


# ② 開發面不可達（B 類翻轉；原：開發面起始 real、可切 FAKE、切換持久）
def test_dev_flag_reaches_no_dev_surface_and_changes_nothing(monkeypatch):
    _feed(monkeypatch)
    clean = _run()
    at = _run(dev=True)                                            # `?ui2_dev=1`：產品端必須忽略
    assert not at.exception and len(at.selectbox) == 0 and "ui2_feed" not in at.session_state
    assert [m.value for m in at.markdown] == [m.value for m in clean.markdown]     # 與乾淨入口逐元素相同
    assert [e.label for e in at.expander] == [e.label for e in clean.expander]
    for _ in range(2):                                             # 後續 rerun（換頁）仍是 Real
        at.radio(key="ui2_page").set_value("p4_data").run(timeout=60)
        assert not at.exception and "ui2_feed" not in at.session_state
    blob = _blob(at)
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and T.PREVIEW_BANNER_TEXT not in blob
    assert f'data-ui2-scenario="{SCENARIO_REAL}"' in blob and 'data-ui2-scenario="loaded"' not in blob


# ③ 殘留預填值被忽略（B 類翻轉；原：預填 fake 不被播種覆蓋而走 FAKE）
def test_preset_fake_residue_is_ignored_and_stays_real():
    at = _run(preset="fake")
    blob = _blob(at)
    assert not at.exception
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and T.PREVIEW_BANNER_TEXT not in blob and "FAKE" not in blob


# ④ Real 讀取整體失敗：既有降級提示，不含 FAKE 場景字樣，ui2_feed 仍 real（絕不自動切 FAKE）
def test_real_read_failure_degrades_and_never_falls_back_to_fake(monkeypatch):
    _boom_shell(monkeypatch)
    at = _run()
    blob = _blob(at)
    assert not at.exception and "ui2_feed" not in at.session_state
    assert blob.count(T.REAL_FEED_DEGRADED_TEXT) == 1
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and f'data-ui2-scenario="{SCENARIO_REAL}"' in blob
    assert "FAKE" not in blob and T.PREVIEW_BANNER_TEXT not in blob and T.PREVIEW_BANNER_NOTE not in blob
    assert "secret-token" not in blob and "23,456" not in blob


# ⑤ Real 缺值：誠實 ⬜，無假數、不標成 FAKE
def test_real_missing_twii_is_honest_blank_not_fake_number(monkeypatch):
    _feed(monkeypatch, twii=_twii_view(ok=False, close=(), as_of=None, error="讀不到"))
    at = _run()
    blob = _blob(at)
    assert not at.exception and "ui2_feed" not in at.session_state
    assert "⬜" in blob and "23,456" not in blob and "<polyline" not in blob
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and "FAKE" not in blob and T.REAL_FEED_DEGRADED_TEXT not in blob


# ⑥ 邊界不放寬
def test_default_real_session_writes_stay_within_allowed_ui2_keys(monkeypatch, session_write_log):
    _feed(monkeypatch)
    at = _run(dev=True)
    assert ("__setitem__", "ui2_page") in session_write_log          # 紀錄器確實掛上（殼首跑寫入頁鍵）
    assert ("__setitem__", "ui2_feed") not in session_write_log      # R23.177：不再播種資料來源
    assert {k for _, k in session_write_log} <= ALLOWED_UI2_WRITES, session_write_log
    assert not at.exception


def test_app_ui2_has_no_feed_seeding_and_imports_nothing_private():
    """B 類翻轉（原：播種在 run() 前且僅 not in 守衛下）→ 入口完全不碰 ui2_feed；import 邊界斷言一字未改。"""
    src = APP_UI2.read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert all(m == "src.ui2" or m.startswith("src.ui2.") or m in ("src.services.connection_diag_service",
                                                                  "src.services.stock_local_lookup_service") for m in mods), mods
    assert not any(w in src for w in ("portfolio", "holdings", "OneBrain", "onebrain", "gsheet"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "run"]
    assert len(calls) == 1
    assert "ui2_feed" not in src and "FEED_REAL" not in src and "session_state" not in src
