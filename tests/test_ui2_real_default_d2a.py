"""D2-A（客戶 #1199 comment 7052908287，極窄授權）＋ No-Fake（客戶永久裁示 R23.177）：獨立 `app_ui2.py` 入口**一律** Real-data Preview。

歷史：D2-A 原本只把「session 尚無 `ui2_feed` 才播種為 Real」，FAKE 開發模式保留於 `?ui2_dev=1`、舊 session 殘留的 `ui2_feed='fake'` 也不覆蓋。
R23.177 之後那兩條**繞出 Real 的路徑已被切斷**，本檔因此把舊的「開發面可切 FAKE 且持久」「預填 fake 不被覆蓋」兩個斷言**反轉為負控**
（不是刪除；舊斷言原文見 git 歷史）：
①預設 Real ②`?ui2_dev=1`／`?feed=fake`／`?ui2_scenario=…`／`?ui2_account=…` 全部無效（沒有任何控制、沒有任何 FAKE 字樣、沒有場景／帳戶 session 寫入）
③舊 session 殘留的任何 `ui2_feed`（"fake"／"FAKE"／""／None／123／["real"]）一律被正規化為 Real（絕不＝FAKE）
④Real 整體失敗只降級、不自動切 FAKE ⑤Real 缺值誠實 ⬜ ⑥session 寫入與 import 邊界不放寬 ⑦直接呼叫 `run()`（無入口）同樣只有 Real。

⚠️ 本檔的 FAKE 字樣一律用**測試內字面**（"示意資料（FAKE）" 等），不 import 產品常數：產品常數日後會被移除，
負控不得因為被測常數消失而一起失效。以下結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

import shared.ui2_contract.text as T
from shared.ui2_contract.pages import FEED_REAL, SCENARIO_REAL
from tests.test_ui2_real_feed import (  # noqa: F401  (session_write_log 為 fixture，須在本模組命名空間)
    ALLOWED_UI2_WRITES, _blob, _boom_shell, _feed, _twii_view, session_write_log,
)

ROOT = Path(__file__).resolve().parents[1]
APP_UI2 = ROOT / "app_ui2.py"

#: 測試內字面（⛔ 不從產品 import）：任何一個出現在產品畫面＝FAKE 洩漏。
FAKE_BANNER = "示意資料（FAKE）"
FAKE_NOTE = "非真實行情、持股或建議"
#: 舊 FAKE 夾具的靜態 Digest 節錄句（測試內字面；產品任何頁都不得出現。⛔ 不得把這些句子加進 Real 當成填充）。
DIGEST_EXCERPT_SENTENCES = (
    "示意：合成資料／固定規則摘要節錄；非即時 OneBrain；非投資建議", "節錄，並非完整摘要",
    "⬜ 台股趨勢：尚未定義，無法判定", "⬜ 國際趨勢：尚未定義，無法判定", "⬜ 大盤合理區間：研究框架，未啟用，無法判定",
    "⬜ 產業趨勢：尚未定義，無法判定", "⬜ 存股：尚未設定投資策略分類，無法判定", "⬜ 資本利得：尚未設定投資策略分類，無法判定",
)
FAKE_MARKERS = (FAKE_BANNER, FAKE_NOTE, "FAKE", "示意", "FAKE-0001", "合成", *DIGEST_EXCERPT_SENTENCES)


def _run(*, query: dict | None = None, preset=None, has_preset: bool = False):
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(APP_UI2), default_timeout=60)
    for k, v in (query or {}).items():
        a.query_params[k] = v
    if has_preset:
        a.session_state["ui2_feed"] = preset
    return a.run(timeout=60)


def _assert_pure_real(at, blob: str) -> None:
    assert not at.exception
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and f'data-ui2-scenario="{SCENARIO_REAL}"' in blob
    for bad in FAKE_MARKERS:
        assert bad not in blob, f"產品畫面洩漏 FAKE 字樣 {bad!r}"
    assert len(at.selectbox) == 0                       # 沒有任何資料來源／場景／帳戶控制
    assert 'data-ui2-dev="1"' not in blob and "開發／測試工具" not in blob


def test_seed_constant_equals_contract_constants():
    from src.ui2.shell import app as shell
    assert shell.FEED_REAL == FEED_REAL == "real" and shell.KEY_FEED == "ui2_feed"


# ① 一般入口預設 Real
def test_default_entry_is_real_data_preview(monkeypatch):
    _feed(monkeypatch)
    at = _run()
    blob = _blob(at)
    assert at.session_state["ui2_feed"] == "real"
    _assert_pure_real(at, blob)
    assert "23,456" in blob                                        # 注入的 Real 台股卡存在


# ② 反轉的舊 ②（原：開發面可切 FAKE 且持久）：任何 query 都不能讓產品畫面出現 FAKE，也沒有任何控制
@pytest.mark.parametrize("query", [
    {"ui2_dev": "1"}, {"ui2_dev": "true"}, {"feed": "fake"}, {"ui2_feed": "fake"},
    {"ui2_dev": "1", "ui2_feed": "fake", "ui2_scenario": "loaded", "ui2_account": "signed_out"},
    {"ui2_scenario": "loaded"}, {"ui2_account": "signed_out"}, {"scenario": "cold", "account": "signed_in"},
], ids=lambda q: "&".join(f"{k}={v}" for k, v in q.items()))
def test_dev_and_feed_query_params_cannot_reach_fake(monkeypatch, query):
    _feed(monkeypatch)
    at = _run(query=query)
    blob = _blob(at)
    _assert_pure_real(at, blob)
    assert at.session_state["ui2_feed"] == "real"
    assert "ui2_scenario" not in at.session_state and "ui2_account" not in at.session_state    # 殼不再寫這兩個 key
    for _ in range(2):                                             # 後續 rerun（換頁）仍是 Real
        at.radio(key="ui2_page").set_value("p4_hold").run(timeout=60)
        _assert_pure_real(at, _blob(at))


# ③ 反轉的舊 ③（原：預填 fake 不被播種覆蓋）：任何殘留值都被正規化為 Real，畫面絕不是 FAKE
@pytest.mark.parametrize("preset", ["fake", "FAKE", "Fake", "", None, 123, ["real"], "real "])
def test_stale_session_feed_is_normalised_to_real_never_fake(monkeypatch, preset):
    _feed(monkeypatch)
    at = _run(preset=preset, has_preset=True)
    blob = _blob(at)
    _assert_pure_real(at, blob)
    assert at.session_state["ui2_feed"] == "real"


# ④ Real 讀取整體失敗：既有降級提示，不含 FAKE 場景字樣，ui2_feed 仍 real（絕不自動切 FAKE）
@pytest.mark.parametrize("preset,has_preset", [(None, False), ("fake", True)])
def test_real_read_failure_degrades_and_never_falls_back_to_fake(monkeypatch, preset, has_preset):
    _boom_shell(monkeypatch)
    at = _run(preset=preset, has_preset=has_preset)
    blob = _blob(at)
    assert not at.exception and at.session_state["ui2_feed"] == "real"
    assert blob.count(T.REAL_FEED_DEGRADED_TEXT) == 1
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and f'data-ui2-scenario="{SCENARIO_REAL}"' in blob
    for bad in FAKE_MARKERS:
        assert bad not in blob, bad
    assert "secret-token" not in blob and "23,456" not in blob


# ⑤ Real 缺值：誠實 ⬜，無假數、不標成 FAKE
def test_real_missing_twii_is_honest_blank_not_fake_number(monkeypatch):
    _feed(monkeypatch, twii=_twii_view(ok=False, close=(), as_of=None, error="讀不到"))
    at = _run()
    blob = _blob(at)
    assert not at.exception and at.session_state["ui2_feed"] == "real"
    assert "⬜" in blob and "23,456" not in blob and "<polyline" not in blob
    assert T.REAL_PREVIEW_BANNER_TEXT in blob and "FAKE" not in blob and T.REAL_FEED_DEGRADED_TEXT not in blob


# ⑥ 邊界不放寬
def test_default_real_session_writes_stay_within_allowed_ui2_keys(monkeypatch, session_write_log):
    _feed(monkeypatch)
    at = _run(query={"ui2_dev": "1"})
    assert ("__setitem__", "ui2_feed") in session_write_log          # 正規化確實發生且被記錄
    assert {k for _, k in session_write_log} <= ALLOWED_UI2_WRITES, session_write_log
    assert not {k for _, k in session_write_log} & {"ui2_scenario", "ui2_account"}   # No-Fake：殼不再寫場景／帳戶 key
    assert not at.exception


_SEED_TEST = "st.session_state.get('ui2_feed') != FEED_REAL"
_SEED_ASSIGN = "st.session_state['ui2_feed']"


def _seed_ifs(tree):
    return [n for n in tree.body if isinstance(n, ast.If) and "ui2_feed" in ast.unparse(n)]


def test_app_ui2_normalises_before_run_regardless_of_stale_value_and_imports_nothing_private():
    src = APP_UI2.read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert all(m == "src.ui2" or m.startswith("src.ui2.") or m in ("src.services.connection_diag_service",
                                                                  "src.services.stock_local_lookup_service",
                                                                  "src.services.official_market_day_service",
                                                                      "src.services.ui2_holdings_readonly_service") for m in mods), mods   # R23.162 O-1a：第三個精確例外；P3 個人持股唯讀接入：第四個
    for a in ("from src.services.ui2_holdings_readonly_service import run_holdings_readonly", "holdings=run_holdings_readonly()"):   # P3：只放行這兩處精確字串
        assert src.count(a) == 1, a
        src = src.replace(a, "")
    assert not any(w in src for w in ("portfolio", "holdings", "OneBrain", "onebrain", "gsheet"))
    calls = [n for n in tree.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
             and isinstance(n.value.func, ast.Name) and n.value.func.id == "run"]
    assert len(calls) == 1
    # 唯一一個以 ui2_feed 為條件的 if：頂層、位於 run 之前、條件必須是「值 ≠ Real」（與殘留值內容無關），body 只有一句 `= FEED_REAL`
    ifs = _seed_ifs(tree)
    assert len(ifs) == 1 and ifs[0].lineno < calls[0].lineno
    assert ast.unparse(ifs[0].test) == _SEED_TEST and not ifs[0].orelse
    assert len(ifs[0].body) == 1 and isinstance(ifs[0].body[0], ast.Assign)
    assert ast.unparse(ifs[0].body[0].targets[0]) == _SEED_ASSIGN and ast.unparse(ifs[0].body[0].value) == "FEED_REAL"
    # 全檔對 ui2_feed 的賦值只有這一句
    assigns = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == _SEED_ASSIGN]
    assert len(assigns) == 1


@pytest.mark.parametrize("old,new", [
    # 舊版「只在尚無才播種」：殘留 fake 會活下來
    ("if st.session_state.get(\"ui2_feed\") != FEED_REAL:", "if \"ui2_feed\" not in st.session_state:"),
    # 條件被改成只處理某些值
    ("if st.session_state.get(\"ui2_feed\") != FEED_REAL:", "if st.session_state.get(\"ui2_feed\") == \"fake\":"),
    # 值被改成非 Real
    ("    st.session_state[\"ui2_feed\"] = FEED_REAL", "    st.session_state[\"ui2_feed\"] = st.session_state.get(\"ui2_feed\")"),
])
def test_normalisation_guard_has_teeth(old, new):
    """mutation：把值比較式正規化改弱 → 上面那組 AST 斷言（`_SEED_TEST`／賦值值）必須能抓到。"""
    original = APP_UI2.read_text(encoding="utf-8")
    assert old in original, old
    mutated = original.replace(old, new, 1)
    tree = ast.parse(mutated)
    ifs = _seed_ifs(tree)
    ok = (len(ifs) == 1 and ast.unparse(ifs[0].test) == _SEED_TEST
          and ast.unparse(ifs[0].body[0].value) == "FEED_REAL")
    assert not ok


# ⑦ 沒有入口、直接呼叫 `run()`：同樣只有 Real（舊版預設 `ui2_feed` 缺值 → FAKE；殼不再讀該 key）
_DIRECT_RUN_SCRIPT = "from src.ui2.shell import run\nrun()\n"


@pytest.mark.parametrize("preset,has_preset", [(None, False), ("fake", True), ("FAKE", True), (123, True)])
def test_direct_run_without_entry_is_real_only(monkeypatch, preset, has_preset):
    from streamlit.testing.v1 import AppTest
    _feed(monkeypatch)
    a = AppTest.from_string(_DIRECT_RUN_SCRIPT, default_timeout=60)
    a.query_params["ui2_dev"] = "1"
    if has_preset:
        a.session_state["ui2_feed"] = preset
    at = a.run(timeout=60)
    blob = _blob(at)
    _assert_pure_real(at, blob)


# ⑧ 五頁 × 各種 Real 快照（正常／整體缺值／全空）：任何頁、任何快照都沒有 FAKE 字樣與靜態 Digest 節錄句
def _all_snapshots():
    from src.services.ui2.real_canonical import RealFeedSnapshot
    return {
        "all_missing": RealFeedSnapshot.of(None, "OSError", None, "OSError", kbar_error="OSError"),
    }


@pytest.mark.parametrize("name", ["feed_ok", "all_missing", "read_raises"])
def test_every_page_every_snapshot_has_no_fake_marker_and_no_static_digest_sentence(monkeypatch, name):
    from src.ui2.shell import app as shell
    if name == "feed_ok":
        _feed(monkeypatch)
    elif name == "read_raises":
        _boom_shell(monkeypatch)
    else:
        snap = _all_snapshots()[name]
        monkeypatch.setattr(shell, "read_real_snapshot", lambda **_k: snap)
    at = _run(query={"ui2_dev": "1", "feed": "fake"}, preset="fake", has_preset=True)
    for page in ("p4_market", "p4_target", "p4_hold", "p4_me", "p4_data"):
        at.radio(key="ui2_page").set_value(page).run(timeout=60)
        assert not at.exception, (name, page)
        blob = _blob(at)
        for bad in FAKE_MARKERS:
            assert bad not in blob, (name, page, bad)
        assert f'data-ui2-scenario="{SCENARIO_REAL}"' in blob and len(at.selectbox) == 0, (name, page)


def test_product_shell_has_no_fake_branch_or_import():
    """殼本身不得 import／呼叫任何 FAKE 來源（靜態；行為層見上面各負控）。"""
    src = (ROOT / "src" / "ui2" / "shell" / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    imported |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not [m for m in imported if "preview_feed" in m or "scenarios" in m or m.startswith("tests")], imported
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"get_preview_page_vm", "fake_canonical", "FEED_FAKE", "FEED_IDS", "KEY_SCENARIO", "KEY_ACCOUNT",
                        "dev_surface_enabled", "_render_dev_surface", "DEV_FLAG_PARAM"}, names
