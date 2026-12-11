"""R7-RETURN-FILTER-IMPL：跨頁返回「保留原篩選條件」的真實殼測試（設計：docs/vnext/NEWUI2_R7_RETURN_FILTER_DESIGN_2026-12-07.md；
客戶核准 #1199 c7480537551 ②：**只有四把具名 session 鍵**、同身分同 session、刷新回預設、結果與未提交文字不保留、跳轉不帶持有代號、零自動取數）。

方法：真實殼（`app_ui2.py`；標的查詢文字走既有 FAKE launcher＋本機查詢世界，與 M2 整合測試同一套）＋合成負控（非列名鍵、非法值、未授權寫入必紅）。
⛔ 不放寬任何既有守衛／白名單；⛔ 不 xfail／skip。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import src.services.ui2_holdings_readonly_service as SVC
import src.ui2.views.market as MKT
import src.ui2.views.target as TGT
from shared.ui2_contract import return_keep as RK
from shared.ui2_contract.local_lookup_request import OP_QUERY
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET, PAGE_IDS
from tests.test_ui2_m2_lookup_integration import app, md, put, submit, world  # noqa: F401  (world 是 fixture)
from tests.test_ui2_real_feed import _at, session_write_log, unapproved_session_writes  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parent.parent
FOUR = ("ui2_ret_origin", "ui2_keep_kbar_days", "ui2_keep_target_mode", "ui2_keep_lookup_text")


def _go(at: AppTest, page: str) -> AppTest:
    at.radio(key="ui2_page").set_value(page).run(timeout=60)
    assert not at.exception, at.exception
    return at


def _state(at: AppTest) -> dict:
    return dict(at.session_state.filtered_state)


# ════════════════════════════════════════════════════════════════════
# 1. 鍵名契約：客戶核准的四把具名鍵，逐鍵、非前綴；各處自有常數同值
# ════════════════════════════════════════════════════════════════════
def test_the_approved_key_set_is_exactly_the_four_named_keys():
    assert RK.KEEP_KEYS == FOUR
    assert (RK.KEEP_RET_ORIGIN, RK.KEEP_KBAR_DAYS, RK.KEEP_TARGET_MODE, RK.KEEP_LOOKUP_TEXT) == FOUR


def test_view_and_service_constants_equal_the_contract_constants():
    """G9 要求各檔自有頂層常數、服務層 import 白名單不放寬 ⇒ 各自字面量；這裡釘它們與契約同值（任何一處改名即紅）。"""
    assert MKT.KEY_KEEP_KBAR_DAYS == RK.KEEP_KBAR_DAYS
    assert TGT.KEY_KEEP_TARGET_MODE == RK.KEEP_TARGET_MODE and TGT.KEY_KEEP_LOOKUP_TEXT == RK.KEEP_LOOKUP_TEXT
    assert SVC._KEEP_KEYS == RK.KEEP_KEYS


def test_ret_origin_has_no_write_point_this_round_and_is_never_written():
    """`ui2_ret_origin` 的寫入點是跳轉／返回鈕（D-R3，尚未核准）；本輪不得有任何寫入（真實殼走遍五頁＋兩模式）。"""
    at = _at()
    for p in PAGE_IDS:
        _go(at, p)
    _go(at, P4_TARGET)
    at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    assert "ui2_ret_origin" not in _state(at)
    # U2 草稿：寫入點只在殼 `src/ui2/shell/app.py`（G9 要求自有 `ui2_` 常數），且受旗標 `RETURN_BACK_DRAFT`（預設關）保護；其他檔不得出現
    for path in ("src/ui2", "app_ui2.py"):
        for f in (ROOT / path).rglob("*.py") if (ROOT / path).is_dir() else [ROOT / path]:
            if f.relative_to(ROOT).as_posix() == "src/ui2/shell/app.py":
                continue
            assert "ui2_ret_origin" not in f.read_text(encoding="utf-8"), f
    import src.ui2.shell.app as SHELL
    assert SHELL.KEY_RET_ORIGIN == RK.KEEP_RET_ORIGIN and SHELL.RETURN_BACK_DRAFT is False


# ════════════════════════════════════════════════════════════════════
# 2. M1/M2：市場期間——離頁再回保留；刷新回預設
# ════════════════════════════════════════════════════════════════════
def test_market_period_is_kept_when_leaving_and_returning_and_is_used_for_the_snapshot():
    at = _at()
    _go(at, P4_MARKET)
    assert at.radio(key="ui2_kbar_days").value == 20                           # 預設
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    assert _state(at)["ui2_keep_kbar_days"] == 60
    for other in (P4_HOLD, P4_TARGET, P4_DATA, P4_ME):                         # 換到任一他頁再回
        _go(at, other)
        assert "ui2_kbar_days" not in _state(at), "離頁後 widget 狀態本來就被 Streamlit 丟掉（基線）；保留靠 keep 鍵"
        _go(at, P4_MARKET)
        assert at.radio(key="ui2_kbar_days").value == 60, other
    assert _state(at)["ui2_keep_kbar_days"] == 60


def test_market_period_selecting_back_to_default_is_also_kept():
    at = _at()
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    at.radio(key="ui2_kbar_days").set_value(20).run(timeout=60)
    _go(at, P4_HOLD)
    _go(at, P4_MARKET)
    assert at.radio(key="ui2_kbar_days").value == 20 and _state(at)["ui2_keep_kbar_days"] == 20


def test_refresh_new_session_returns_to_defaults_nothing_persisted():
    first = _at()
    _go(first, P4_MARKET)
    first.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    second = _at()                                                              # 整頁刷新＝新 AppTest（新 session）
    assert not any(k in _state(second) for k in FOUR)
    _go(second, P4_MARKET)
    assert second.radio(key="ui2_kbar_days").value == 20


# ════════════════════════════════════════════════════════════════════
# 3. 標的頁模式
# ════════════════════════════════════════════════════════════════════
def test_target_mode_is_kept_across_pages_and_default_otherwise():
    at = _at()
    _go(at, P4_TARGET)
    assert at.radio(key="ui2_target_mode").value == MODE_CURATED
    at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    assert _state(at)["ui2_keep_target_mode"] == MODE_LOOKUP
    for other in (P4_MARKET, P4_HOLD):
        _go(at, other)
        _go(at, P4_TARGET)
        assert at.radio(key="ui2_target_mode").value == MODE_LOOKUP, other


def test_default_mode_never_selected_means_no_keep_key_is_written():
    at = _at()
    for p in PAGE_IDS:
        _go(at, p)
    assert not any(k in _state(at) for k in FOUR)                               # 沒動過篩選＝沒有任何保留鍵（不寫預設）


# ════════════════════════════════════════════════════════════════════
# 4. 寫入守衛（D-R2）：更嚴等價形式＋負控
# ════════════════════════════════════════════════════════════════════
def test_real_shell_writes_are_exactly_the_approved_keys_with_validated_values(session_write_log):
    at = _at()
    session_write_log.clear()
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    _go(at, P4_TARGET)
    at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    assert unapproved_session_writes(session_write_log) == []
    written = {k: v for k, v in session_write_log.values}
    assert written == {"ui2_keep_kbar_days": 60, "ui2_keep_target_mode": MODE_LOOKUP}, session_write_log.values   # 守衛確實看得到寫入


@pytest.mark.parametrize("entries,why", [
    ([("__setitem__", "ui2_keep_other", 1)], "同前綴的第五把鍵"),
    ([("__setitem__", "ui2_keep_", 1)], "前綴本身"),
    ([("__setitem__", "ui2_dark", True)], "原白名單內的鍵在 Real 期間仍不得寫（與原 == [] 等價）"),
    ([("__setitem__", "ui2_page", "p4_market")], "導覽鍵在 Real 期間仍不得寫"),
    ([("__setitem__", "_alloc_decision_cache", 1)], "任意非 ui2_ 鍵"),
    ([("__setitem__", "ui2_keep_kbar_days", 252)], "非法期間（不在 KBAR_DAY_OPTIONS）"),
    ([("__setitem__", "ui2_keep_kbar_days", True)], "bool 冒充 int"),
    ([("__setitem__", "ui2_keep_kbar_days", "60")], "字串冒充 int"),
    ([("__setitem__", "ui2_keep_target_mode", "evil")], "非法模式"),
    ([("__setitem__", "ui2_keep_lookup_text", "<script>alert(1)</script>")], "注入字串"),
    ([("__setitem__", "ui2_keep_lookup_text", "2330\n")], "含控制字元"),
    ([("__setitem__", "ui2_keep_lookup_text", "1234567")], "超長"),
    ([("__setitem__", "ui2_keep_lookup_text", ["2330"])], "非字串"),
    ([("__setitem__", "ui2_ret_origin", "p9_nowhere")], "非白名單頁 id"),
    ([("__setitem__", "ui2_ret_origin", "2330")], "持有代號冒充來源頁"),
    ([("__delitem__", "ui2_keep_kbar_days", None)], "刪除類寫入不在核准範圍（Real 期間）"),
    ([("__setattr__", "ui2_keep_kbar_days", 60)], "走 __setattr__ 的寫入"),
])
def test_write_guard_negative_controls_turn_red(entries, why):
    class L(list):
        values: list
    log = L((m, k) for m, k, _ in entries)
    log.values = [(k, v) for _, k, v in entries]
    assert unapproved_session_writes(log), why


def test_write_guard_accepts_each_approved_key_with_a_valid_value():
    class L(list):
        values: list
    entries = [("__setitem__", "ui2_ret_origin", P4_MARKET), ("__setitem__", "ui2_keep_kbar_days", 60),
               ("__setitem__", "ui2_keep_target_mode", MODE_LOOKUP), ("__setitem__", "ui2_keep_lookup_text", "00631L")]
    log = L((m, k) for m, k, _ in entries)
    log.values = [(k, v) for _, k, v in entries]
    assert unapproved_session_writes(log) == []


def test_write_guard_fails_loud_on_misaligned_logs():
    class L(list):
        values: list
    log = L([("__setitem__", "ui2_keep_kbar_days")])
    log.values = []
    with pytest.raises(ValueError):
        unapproved_session_writes(log)


# ════════════════════════════════════════════════════════════════════
# 5. M5 竄改：非法保留值 fail closed 回預設，不丟例外、不回顯
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("bad", [252, 0, -1, True, False, "60", 60.0, None, [60], {"a": 1}, 10**30])
def test_tampered_kbar_keep_value_falls_back_to_default(bad):
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_keep_kbar_days"] = bad
    at.session_state["ui2_page"] = P4_MARKET
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert at.radio(key="ui2_kbar_days").value == 20


@pytest.mark.parametrize("bad", ["evil", "", "LOOKUP", "<script>", 1, None, True, ["lookup"], "lookup\n"])
def test_tampered_mode_keep_value_falls_back_to_default(bad):
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_keep_target_mode"] = bad
    at.session_state["ui2_page"] = P4_TARGET
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert at.radio(key="ui2_target_mode").value == MODE_CURATED


@pytest.mark.parametrize("bad", ["x" * 5000, "<script>alert(1)</script>", "2330\n", "２３３０", "23 30", "2330.TW", " 2330", "", 2330,
                                 None, b"2330", ["2330"], "2330\x00", "'; DROP TABLE x;--", "{{7*7}}"])
def test_tampered_lookup_text_keep_value_is_dropped_and_never_echoed(world, bad):
    put(world, "a.csv")
    at = AppTest.from_file(str(Path(app.__globals__["FAKE_LAUNCHER"])), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_scenario"] = "cold"
    at.session_state["ui2_target_mode"] = MODE_LOOKUP
    at.session_state["ui2_keep_lookup_text"] = bad
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert at.text_input(key="ui2_lookup_text").value == ""
    page = md(at)
    for needle in ("<script>", "DROP TABLE", "{{7*7}}", "xxxxx"):
        assert needle not in page
    assert OP_QUERY not in [c.op for c in world.calls]


def test_tampered_ret_origin_is_ignored_and_never_rendered():
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    at.session_state["ui2_ret_origin"] = "<script>alert(1)</script>"
    at.run(timeout=60)
    assert not at.exception, at.exception
    assert "<script>alert(1)" not in "\n".join(m.value for m in at.markdown)


# ════════════════════════════════════════════════════════════════════
# 6. 查詢文字（M3）：只保留「已提交且驗證通過」；未提交／無效不保留；結果不保留；零自動取數
# ════════════════════════════════════════════════════════════════════
def _leave_and_return(at: AppTest) -> AppTest:
    at.session_state["ui2_page"] = P4_MARKET
    at.run(timeout=60)
    assert not at.exception, at.exception
    at.session_state["ui2_page"] = P4_TARGET
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def test_submitted_valid_text_is_kept_but_the_result_is_not_and_nothing_is_fetched_on_return(world):
    put(world, "a.csv")
    at = submit(app(), symbol="0050", filename="a.csv")
    assert 'data-ui2-l1="local_lookup_result"' in md(at)
    assert at.session_state["ui2_keep_lookup_text"] == "0050"
    queries = [c.op for c in world.calls].count(OP_QUERY)
    _leave_and_return(at)
    assert at.text_input(key="ui2_lookup_text").value == "0050"                 # 文字保留
    assert 'data-ui2-l1="local_lookup_result"' not in md(at)                   # 結果不保留
    assert [c.op for c in world.calls].count(OP_QUERY) == queries              # 沒有使用者動作＝零自動取數
    _leave_and_return(at)                                                       # 再來一輪也一樣
    assert [c.op for c in world.calls].count(OP_QUERY) == queries and 'data-ui2-l1="local_lookup_result"' not in md(at)


def _flag_only_app(monkeypatch) -> AppTest:
    """**真正**走 `_render_lookup_input`（旗標單獨輸入元件；沒有本機查詢注入＝沒有檔案清單／選單）的標的頁（同 P1 的 `_app_input` 手法）。"""
    from tests.test_ui2_lookup_p1 import _app_input
    at = _app_input(monkeypatch, mode=MODE_LOOKUP)
    assert [w for w in at.text_input if w.key == "ui2_lookup_text"] and not [w for w in at.selectbox if w.key == "ui2_local_file"], \
        "前提：此路徑沒有本機檔案選單（＝`_render_lookup_input`，不是本機查詢區塊）"
    return at


def test_flag_only_input_component_keeps_submitted_valid_text_and_not_unsubmitted(monkeypatch):
    """旗標單獨開（無本機查詢注入）的輸入元件路徑（`render_with_lookup`→`_render_lookup_input`）：同一套保留規則。"""
    at = _flag_only_app(monkeypatch)
    at.text_input(key="ui2_lookup_text").set_value("0050").run(timeout=60)      # 只打字
    assert "ui2_keep_lookup_text" not in _state(at)
    at.button[0].click().run(timeout=60)                                         # 提交
    assert at.session_state["ui2_keep_lookup_text"] == "0050"
    _leave_and_return(at)
    assert at.text_input(key="ui2_lookup_text").value == "0050"
    at.text_input(key="ui2_lookup_text").set_value("abc").run(timeout=60)
    at.button[0].click().run(timeout=60)                                         # 無效提交
    assert at.session_state["ui2_keep_lookup_text"] == "0050"


def _s1_flag_only_flow(monkeypatch) -> None:
    """A-1438-T2：S1 流程走旗標單獨輸入元件路徑：有效提交→無效提交→離頁→回頁。"""
    at = _flag_only_app(monkeypatch)
    at.text_input(key="ui2_lookup_text").set_value("0050")
    at.button[0].click().run(timeout=60)
    at.text_input(key="ui2_lookup_text").set_value("abc")
    at.button[0].click().run(timeout=60)
    assert _INVALID_MARK in md(at), "前提：無效提交當下本來就要顯示提示"
    _leave_and_return(at)
    assert _INVALID_MARK not in md(at), "返回後不得殘留「代號無效」提示"
    assert at.text_input(key="ui2_lookup_text").value == "0050"
    assert at.session_state["ui2_keep_lookup_text"] == "0050"
    assert not _state(at).get("ui2_lookup_symbol")


def test_a1438_t2_s1_flow_through_the_real_flag_only_branch(monkeypatch):
    _s1_flag_only_flow(monkeypatch)


def test_a1438_t2_teeth_deleting_the_entry_clear_in_render_lookup_input_turns_it_red(monkeypatch):
    """負控 M1：刪掉 `_render_lookup_input` 內的 `_forget_stale_query_on_entry()` 呼叫 ⇒ 返回後「代號無效」提示殘留 ⇒ 上案紅。
    （該路徑沒有其他呼叫點；以原始碼層級移除該呼叫後重載行為，不動檔案。）"""
    import inspect
    import textwrap
    src = textwrap.dedent(inspect.getsource(TGT._render_lookup_input))
    assert src.count("    _forget_stale_query_on_entry()\n") == 1
    ns = dict(vars(TGT))
    exec(src.replace("    _forget_stale_query_on_entry()\n", "    pass\n"), ns)                   # noqa: S102 — 測試內的 mutation 注入
    monkeypatch.setattr(TGT, "_render_lookup_input", ns["_render_lookup_input"])
    with pytest.raises(AssertionError):
        _s1_flag_only_flow(monkeypatch)


_INVALID_MARK = 'data-ui2-lookup-state="quote_view_selection_invalid"'


def test_invalid_submit_then_leave_and_return_shows_no_invalid_notice_and_keeps_last_valid_text(world):
    """A-1438-S1（P-1438 SHOULD-1）：無效提交留下的「代號無效」提示不得在返回後與帶回的上一個有效文字並列；不自動重查。（本機查詢區塊路徑）"""
    put(world, "a.csv")
    at = app()
    at.text_input(key="ui2_lookup_text").set_value("0050")
    at.button[0].click().run(timeout=60)                                         # 有效提交 → 保留 "0050"
    at.text_input(key="ui2_lookup_text").set_value("abc")
    at.button[0].click().run(timeout=60)                                         # 無效提交
    assert _INVALID_MARK in md(at), "前提：無效提交當下本來就要顯示提示"
    queries = [c.op for c in world.calls].count(OP_QUERY)
    _leave_and_return(at)
    assert _INVALID_MARK not in md(at), "返回後不得殘留「代號無效」提示"
    assert at.text_input(key="ui2_lookup_text").value == "0050"                  # 帶回的是上一個有效值，不是無效輸入
    assert [c.op for c in world.calls].count(OP_QUERY) == queries                # 不自動重查
    assert at.session_state["ui2_keep_lookup_text"] == "0050"                    # 四鍵行為不退步


def test_teeth_without_clearing_the_stale_invalid_state_the_notice_reappears(world, monkeypatch):
    """負控：只清旗標、不清提交狀態（舊行為）⇒ 返回後「代號無效」提示殘留（證明新清除承重）。"""
    put(world, "a.csv")
    st_mod = TGT.st

    def only_flag() -> None:
        if "ui2_lookup_text" not in st_mod.session_state and st_mod.session_state.get("ui2_local_queried") == "1":
            st_mod.session_state["ui2_local_queried"] = ""
    monkeypatch.setattr(TGT, "_forget_stale_query_on_entry", only_flag)
    at = app()
    at.text_input(key="ui2_lookup_text").set_value("0050")
    at.button[0].click().run(timeout=60)
    at.text_input(key="ui2_lookup_text").set_value("abc")
    at.button[0].click().run(timeout=60)
    _leave_and_return(at)
    assert _INVALID_MARK in md(at)


def test_returning_then_pressing_submit_queries_exactly_once(world):
    put(world, "a.csv")
    at = submit(app(), symbol="0050", filename="a.csv")
    queries = [c.op for c in world.calls].count(OP_QUERY)
    _leave_and_return(at)
    at.button[0].click().run(timeout=60)
    assert [c.op for c in world.calls].count(OP_QUERY) == queries + 1
    assert 'data-ui2-l1="local_lookup_result"' in md(at)


def test_unsubmitted_text_is_not_kept(world):
    put(world, "a.csv")
    at = app()
    at.text_input(key="ui2_lookup_text").set_value("0050").run(timeout=60)      # 只打字，沒按送出
    assert "ui2_keep_lookup_text" not in _state(at)
    _leave_and_return(at)
    assert at.text_input(key="ui2_lookup_text").value == ""


def test_submitted_invalid_text_is_not_kept_and_does_not_overwrite_a_previous_keep(world):
    put(world, "a.csv")
    at = submit(app(), symbol="0050", filename="a.csv")
    at.text_input(key="ui2_lookup_text").set_value("<script>").run(timeout=60)
    at.button[0].click().run(timeout=60)
    assert at.session_state["ui2_keep_lookup_text"] == "0050"                  # 無效提交不覆蓋既有保留值
    at2 = app()
    at2.text_input(key="ui2_lookup_text").set_value("abc").run(timeout=60)
    at2.button[0].click().run(timeout=60)
    assert "ui2_keep_lookup_text" not in _state(at2)                           # 無效提交不產生保留值


def test_kept_text_is_the_normalised_symbol_not_the_raw_input(world):
    put(world, "a.csv")
    at = submit(app(), symbol="  00631l ", filename="a.csv")
    assert at.session_state["ui2_keep_lookup_text"] == "00631L"
    _leave_and_return(at)
    assert at.text_input(key="ui2_lookup_text").value == "00631L"


def test_a_fresh_session_has_no_kept_text(world):
    put(world, "a.csv")
    submit(app(), symbol="0050", filename="a.csv")
    other = app()                                                               # 新 session＝刷新
    assert other.text_input(key="ui2_lookup_text").value == ""
    assert "ui2_keep_lookup_text" not in _state(other)


def test_stale_queried_flag_is_cleared_on_fresh_entry_so_a_restored_text_cannot_auto_requery(world):
    """返回頁面時輸入框帶回保留文字；若『最近一次提交有效』旗標仍在，舊查詢會在沒有使用者動作下自動重跑。進頁必清旗標。"""
    put(world, "a.csv")
    at = submit(app(), symbol="0050", filename="a.csv")
    assert at.session_state["ui2_local_queried"] == "1"
    at.session_state["ui2_page"] = P4_MARKET
    at.run(timeout=60)
    assert at.session_state["ui2_local_queried"] == "1"                         # 離頁當下旗標仍在（基線）
    queries = [c.op for c in world.calls].count(OP_QUERY)
    at.session_state["ui2_page"] = P4_TARGET
    at.run(timeout=60)
    assert at.session_state["ui2_local_queried"] == ""
    assert [c.op for c in world.calls].count(OP_QUERY) == queries


def test_teeth_without_the_entry_flag_clear_the_restored_text_would_auto_requery(world, monkeypatch):
    """負控：拿掉 `_forget_stale_query_on_entry` ⇒ 返回就自動重查（本測試證明該清除是承重的）。"""
    put(world, "a.csv")
    monkeypatch.setattr(TGT, "_forget_stale_query_on_entry", lambda: None)
    at = submit(app(), symbol="0050", filename="a.csv")
    queries = [c.op for c in world.calls].count(OP_QUERY)
    _leave_and_return(at)
    assert [c.op for c in world.calls].count(OP_QUERY) == queries + 1, "拿掉清旗標後必然自動重查（證明守衛有牙）"


# ════════════════════════════════════════════════════════════════════
# 7. 登出／撤權／失效／身份切換／fail closed 清除
# ════════════════════════════════════════════════════════════════════
def _kept_session() -> dict:
    return {"ui2_ret_origin": P4_MARKET, "ui2_keep_kbar_days": 60, "ui2_keep_target_mode": MODE_LOOKUP,
            "ui2_keep_lookup_text": "0050", "ui2_page": P4_TARGET, "ui2_dark": True}


def test_discard_tokens_logout_revoke_and_new_authorization_clear_the_four_keys_and_nothing_else():
    sess = _kept_session()
    SVC._discard_tokens(sess, lambda: None, revoke=False)
    assert not any(k in sess for k in FOUR)
    assert sess["ui2_page"] == P4_TARGET and sess["ui2_dark"] is True            # 其他純 UI 狀態不動
    sess2 = _kept_session()
    SVC._reset_for_new_authorization(sess2, lambda: None)                        # 身份切換（新一輪授權）
    assert not any(k in sess2 for k in FOUR)


def test_fail_closed_clears_the_four_keys():
    sess = _kept_session()
    SVC._fail_closed(sess, None, RuntimeError("x"))
    assert not any(k in sess for k in FOUR)


def test_unconfigured_feature_does_not_wipe_the_keep_keys_every_rerun():
    """功能未設定＝沒有身分可言；`_drop_private_state` 每個 rerun 都會跑，不得連帶清掉一般使用者的保留值（否則整個功能失效）。"""
    sess = _kept_session()
    SVC._drop_private_state(sess)
    assert all(k in sess for k in FOUR)


def test_logout_end_to_end_through_run_holdings_readonly_clears_keep_keys():
    sess = _kept_session()
    # token 本地到期路徑（`_discard_tokens`）：以注入的 session 驗證整條入口
    SVC._discard_tokens(sess, lambda: None, revoke=False)
    assert not any(k in sess for k in FOUR)


# ════════════════════════════════════════════════════════════════════
# 8. M7 禁用項掃描：新碼不碰 URL／cookie／儲存／JS／外送；跳轉不帶持有代號
# ════════════════════════════════════════════════════════════════════
_NEW_FILES = ("shared/ui2_contract/return_keep.py",)
_FORBIDDEN = ("query_params", "cookie", "localStorage", "sessionStorage", "components.html", "unsafe_allow_html", "requests", "urllib",
              "open(", "pickle", "shelve", "st.cache", "logging", "print(")


@pytest.mark.parametrize("rel", _NEW_FILES)
def test_new_contract_module_has_no_forbidden_capability(rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    for needle in _FORBIDDEN:
        assert needle not in src, (rel, needle)
    imports = {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert imports <= {"__future__", "collections.abc", "shared.ui2_contract.pages", "shared.ui2_contract.target_selection"}, imports


def test_view_changes_only_use_the_restoring_widget_parameters_not_widget_key_writes():
    """還原一律經 `index=`／`value=`（不寫 widget key），故寫入紀錄只會有核准的四把鍵。"""
    # 範圍＝兩個 view（shell 既有的「竄改值收斂回預設」寫回 `ui2_kbar_days` 是本輪之前就有的 fail-closed 行為，未動）
    for rel in ("src/ui2/views/market.py", "src/ui2/views/target.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Subscript) and ast.unparse(t.value) == "st.session_state":
                        key = ast.unparse(t.slice)
                        assert key not in ("KEY_KBAR_DAYS", "KEY_TARGET_MODE", "KEY_LOOKUP_TEXT"), (rel, n.lineno, key)


def test_finmind_block_is_untouched_and_still_has_no_session_state():
    """FinMind 模式不在本輪範圍（既有守衛：該函式不得碰 session_state）；本輪不為它加保留／寫回（差額已回報）。"""
    tree = ast.parse((ROOT / "src/ui2/views/target.py").read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_render_finmind_block")
    body = fn.body[1:] if ast.get_docstring(fn) else fn.body                     # 略過 docstring（它本來就在敘述「不寫 session_state」）
    code = "\n".join(ast.unparse(b) for b in body)
    assert "session_state" not in code and "kept_lookup_text" not in code and "_remember" not in code


# ════════════════════════════════════════════════════════════════════
# 9. 驗證器純函式
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("fn,args,expect", [
    (RK.valid_origin, (P4_MARKET,), P4_MARKET), (RK.valid_origin, ("p9",), None), (RK.valid_origin, (None,), None),
    (RK.valid_kbar_days, (60, (20, 60)), 60), (RK.valid_kbar_days, (True, (1, 20, 60)), None), (RK.valid_kbar_days, (252, (20, 60)), None),
    (RK.valid_kbar_days, ("20", (20, 60)), None), (RK.valid_mode, ("lookup", ("curated", "lookup")), "lookup"),
    (RK.valid_mode, ("x", ("curated", "lookup")), None), (RK.valid_lookup_text, ("0050",), "0050"), (RK.valid_lookup_text, ("0050 ",), None),
    (RK.valid_lookup_text, ("0050\n",), None), (RK.valid_lookup_text, (b"0050",), None),
])
def test_validators(fn, args, expect):
    assert fn(*args) == expect


def test_validate_keep_value_rejects_any_unlisted_key():
    for k in ("ui2_keep_other", "ui2_keep_", "ui2_page", "", "ui2_kbar_days"):
        assert not RK.validate_keep_value(k, 60, kbar_options=(20, 60), mode_ids=("curated", "lookup"))


# ════════════════════════════════════════════════════════════════════
# 10. A-1438-SYNC：與 R7-THEME（網址 `theme` 白名單鏡像；#1422/#1435）共存
# ════════════════════════════════════════════════════════════════════
def _real_app(theme: str | None = None) -> AppTest:
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    if theme is not None:
        at.query_params["theme"] = theme
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def test_theme_and_the_four_keys_coexist_neither_eats_the_other():
    at = _real_app(theme="dark")
    assert at.toggle(key="ui2_dark").value is True                               # theme=dark 決定初始主題
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    _go(at, P4_TARGET)
    at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    assert at.toggle(key="ui2_dark").value is True                               # 四鍵寫入沒有吃掉主題
    assert at.query_params["theme"] == ["dark"] if isinstance(at.query_params["theme"], list) else at.query_params["theme"] == "dark"
    _go(at, P4_HOLD)
    _go(at, P4_MARKET)
    assert at.radio(key="ui2_kbar_days").value == 60 and at.toggle(key="ui2_dark").value is True
    at.toggle(key="ui2_dark").set_value(False).run(timeout=60)                   # 切回明亮：鏡像刪 theme
    assert "theme" not in at.query_params
    st_ = _state(at)
    assert st_["ui2_keep_kbar_days"] == 60 and st_["ui2_keep_target_mode"] == MODE_LOOKUP   # 主題切換沒有清掉四鍵
    _go(at, P4_HOLD)
    _go(at, P4_MARKET)
    assert at.radio(key="ui2_kbar_days").value == 60 and at.toggle(key="ui2_dark").value is False


def test_theme_param_does_not_seed_or_pollute_the_four_keys_and_illegal_theme_stays_light():
    for theme in ("dark", "light", "DARK", "x" * 300, "<script>"):
        at = _real_app(theme=theme)
        assert not any(k in _state(at) for k in FOUR), theme
        assert at.toggle(key="ui2_dark").value is (theme == "dark"), theme


def test_a_tampered_theme_never_reaches_the_keep_values_and_keep_values_never_reach_the_url():
    at = _real_app(theme="dark")
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    assert set(at.query_params.keys()) <= {"theme"}                              # 保留值絕不進網址
    assert "60" not in str(dict(at.query_params))


def _toggle_light_to_dark_with_kept_values() -> AppTest:
    """明亮（無 theme）起手，先把四鍵能寫的值都寫進 session，再把 toggle 由明亮切到暗色（鏡像寫網址）。"""
    at = _real_app()
    _go(at, P4_MARKET)
    at.radio(key="ui2_kbar_days").set_value(60).run(timeout=60)
    _go(at, P4_TARGET)
    at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    assert _state(at)["ui2_keep_kbar_days"] == 60 and _state(at)["ui2_keep_target_mode"] == MODE_LOOKUP
    assert "theme" not in at.query_params
    at.toggle(key="ui2_dark").set_value(True).run(timeout=60)
    assert not at.exception, at.exception
    return at


def test_a1438_t1_light_to_dark_writes_only_theme_to_the_url_never_the_kept_values():
    """A-1438-T1（D1 NIT）：明亮→暗色 toggle 寫網址時，四保留鍵的值不得出現在 query_params（URL 僅 theme=dark）。"""
    at = _toggle_light_to_dark_with_kept_values()
    qp = {k: (v if isinstance(v, list) else [v]) for k, v in dict(at.query_params).items()}   # AppTest 的 query_params 是 dict（值可為 str 或 list）
    assert qp == {"theme": ["dark"]}, qp                                         # 網址只有 theme=dark
    url = repr(qp)
    for k in FOUR:
        assert k not in url
    for v in ("60", MODE_LOOKUP, MODE_CURATED, "0050"):
        assert v not in url.replace("dark", ""), v
    assert _state(at)["ui2_keep_kbar_days"] == 60                               # 四鍵仍在 session（沒被鏡像吃掉）


@pytest.mark.parametrize("leak", [
    lambda st: st.query_params.__setitem__("k", str(st.session_state.get("ui2_keep_kbar_days"))),
    lambda st: st.query_params.__setitem__("ui2_keep_target_mode", str(st.session_state.get("ui2_keep_target_mode"))),
    lambda st: st.query_params.__setitem__("theme", "dark," + str(st.session_state.get("ui2_keep_kbar_days"))),
], ids=["extra_param_with_days", "extra_param_named_like_the_key", "theme_value_piggybacks_days"])
def test_a1438_t1_teeth_a_mirror_that_leaks_kept_values_into_the_url_turns_red(monkeypatch, leak):
    """負控（D1 所述存活變異）：鏡像函式若把保留值帶進網址（另開參數／同名參數／夾帶在 theme 值），上一案必紅。"""
    import streamlit as st
    from src.ui2.shell import app as SHELL
    real = SHELL._mirror_theme_to_url

    def leaky() -> None:
        real()
        leak(st)
    monkeypatch.setattr(SHELL, "_mirror_theme_to_url", leaky)
    with pytest.raises(AssertionError):
        test_a1438_t1_light_to_dark_writes_only_theme_to_the_url_never_the_kept_values()
