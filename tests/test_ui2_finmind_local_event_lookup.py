"""本機 FinMind 帳號查一檔 — L5 事件式單次取數＋app_ui2 接線（階段 2；#1199 R23.136／R23.137）。

真 `app_ui2.py`（AppTest）＋真 L5（views/target.py）＋真 L3 薄入口＋真 L1，**取數一律走假 `finmind_get`**（零連網；autouse 封鎖 socket／requests 並斷言 0 次嘗試）。
`st.context.headers` 以真 `StreamlitHeaders` 注入、`server.address` 以 patch 注入（同 `test_ui2_m2_lookup_integration.py`）。`FINMIND_TOKEN` 是本檔自創的哨兵字串。
資料列皆為**合成**。

涵蓋：模式探知（旗標關／僅 CSV／僅 FinMind／兩旗標 fail closed／只有 token 不啟用）、事件式（提交那一輪恰一次呼叫、其他任何 rerun 零呼叫且結果消失、不存 session）、
六態畫面逐字與色階、F1–F8 文案、哨兵不外洩、session 紀律、AST 單一呼叫點、opt-in 矩陣、F1「不會公開」的隔離證據（無寫檔／無 session 資料／無 cache）。
"""
from __future__ import annotations

import ast
import builtins
import re
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import src.services.stock_local_lookup_service as svc
import src.ui2.views.target as target
from shared.ui2_contract import local_lookup_result as LLR
from shared.ui2_contract.local_lookup_request import (
    OP_FINMIND_QUERY, OP_LIST, REASON_BAD_REQUEST, REASON_CREDENTIAL_MISSING, REASON_FETCH_REJECTED, REASON_FETCH_TRANSIENT,
    REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT, REASON_PARSE_FAILED, SOURCE_KIND_FINMIND_ACCOUNT, LocalLookupRequest,
    LocalLookupResponse,
)
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_TARGET, PAGE_IDS
from src.data.core import finmind_client as fc
from tests.test_stock_local_lookup_finmind import FakeFinmind, real_fetch_with, synth_rows
from tests.test_ui2_lookup_p1 import _golden, _snapshot
from tests.test_ui2_m2_lookup_integration import (
    GOOD_HEADERS, _Ctx, _sh, assert_no_reason_codes, md, session_items,
)
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in

ROOT = Path(__file__).resolve().parent.parent
APP_UI2 = ROOT / "app_ui2.py"
TARGET_PY = ROOT / "src" / "ui2" / "views" / "target.py"
CSV_ENV, FM_ENV, TOKEN_ENV = "UI2_LOCAL_OHLCV_DIR", "UI2_LOCAL_FINMIND", "FINMIND_TOKEN"
TOKEN = "TOKEN-SENTINEL-9e1d77c0"
LOCAL_RESULT = 'data-ui2-l1="local_lookup_result"'
NOTICE = 'data-ui2-l1="local_lookup_notice"'
_TPE = timezone(timedelta(hours=8))
FM_LABEL = "FinMind 資料集 TaiwanStockPrice（您的帳號取得）"
CLOSE_MARK = "123.45"                                         # 合成收盤的唯一標記：用來證明它沒有出現在 session／檔案裡

# 逐字核准文案（P Copy 方向 F1–F5、F8；總管 R23.136 第 3 點）
F1 = "此功能僅供本機使用：以您自己的 FinMind 免費帳號查詢單一代號的日K，資料非即時；結果只用於本次畫面，不會公開。"
F2 = "尚未設定您的 FinMind 帳號憑證，無法查詢。"
F3 = "資料來源沒有回傳此代號在查詢區間的資料，原因無法判定；這不代表沒有交易。"
F4 = "資料來源拒絕了這次查詢，可能是憑證無效或額度已用完；請檢查您的 FinMind 帳號後再試。"
F5 = "資料來源暫時無法回應，請稍後再試。"
F8 = "結果只在本次查詢顯示；操作其他控制項後請重新查詢。"
F6 = "量為資料來源回傳的原值，單位未經系統驗證。"
FORBIDDEN_WORDS = ("使用者聲明", "使用者自述", "聲明", "自述", "查無", "停牌", "無成交", "無交易", "已驗證", "官方", "保證")


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return f
    monkeypatch.setattr(socket.socket, "connect", _boom("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _boom("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", _boom("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _boom("getaddrinfo"))
    import requests
    monkeypatch.setattr(requests.sessions.Session, "request", _boom("Session.request"))
    monkeypatch.setattr(requests, "get", _boom("requests.get"))
    yield
    assert attempts == [], f"測試期間出現連線嘗試：{attempts}"


def _today():
    return datetime.now(_TPE).date()


def _rows(n=30, mark=True):
    """合成日K；`mark` 時把最後一根收盤改成唯一標記 123.45（open/high/low 隨之落在合法範圍）。"""
    rows = synth_rows(n, last=_today() - timedelta(days=1))
    if mark:
        rows[-1].update(open=123.0, max=124.0, min=122.0, close=float(CLOSE_MARK))
    return rows


@pytest.fixture
def fw(monkeypatch, tmp_path):
    """FinMind 模式世界：旗標＋哨兵 token、真 StreamlitHeaders、spy 在薄入口外（記錄每個 request），取數走假 finmind_get。"""
    for k in ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV", "UI2_LOOKUP_INPUT", "UI2_DIAG_ENABLE", CSV_ENV):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(FM_ENV, "1")
    monkeypatch.setenv(TOKEN_ENV, TOKEN)
    monkeypatch.setattr(st, "context", _Ctx(_sh(GOOD_HEADERS)), raising=False)
    real_get_option = st.get_option
    monkeypatch.setattr(st, "get_option", lambda k: "127.0.0.1" if k == "server.address" else real_get_option(k))
    calls: list[LocalLookupRequest] = []
    real_run = svc.run_local_lookup_with_research_evidence

    def spy(request, **kw):
        calls.append(request)
        return real_run(request, **kw)

    monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", spy)
    ns = SimpleNamespace(calls=calls, monkeypatch=monkeypatch, tmp=tmp_path, fake=None)
    ns.fm_calls = lambda: [c for c in calls if c.op == OP_FINMIND_QUERY]
    ns.list_calls = lambda: [c for c in calls if c.op == OP_LIST]
    ns.fetches = lambda: [] if ns.fake is None else ns.fake.calls
    ns.data = lambda rows=None, failed=(): setattr(ns, "fake", real_fetch_with(monkeypatch, _rows() if rows is None else rows, failed)) or ns.fake
    ns.data()
    return ns


def app(*, mode=MODE_LOOKUP) -> AppTest:
    at = AppTest.from_file(str(APP_UI2), default_timeout=60)
    at.session_state["ui2_feed"] = "fake"
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_scenario"] = "cold"
    at.session_state["ui2_target_mode"] = mode
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def submit(at: AppTest, symbol="0050") -> AppTest:
    at.text_input(key="ui2_lookup_text").set_value(symbol)
    at.button[0].click().run(timeout=60)
    assert not at.exception, at.exception
    return at


def page(at: AppTest) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", md(at)))


def result_html(at: AppTest) -> str:
    hits = [m.value for m in at.markdown if LOCAL_RESULT in m.value]
    assert len(hits) == 1, hits
    return hits[0]


def notice_html(at: AppTest) -> str:
    hits = [m.value for m in at.markdown if NOTICE in m.value]
    assert len(hits) == 1, hits
    return hits[0]


def chip_classes(html: str) -> list[str]:
    return re.findall(r'class="ui2-chip (ui2-chip--[a-z]+)', html)


# ════════════════════════════════════════════════════════════════════
# 1. 模式探知：旗標關／僅 CSV／僅 FinMind／兩旗標／只有 token
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("scenario", ["cold", "loaded", "missing", "unavailable"])
@pytest.mark.parametrize("mode", [MODE_CURATED, MODE_LOOKUP])
def test_flags_off_even_with_token_present_is_identical_to_existing_golden(fw, scenario, mode):
    """兩旗標皆關（即使環境有 token）→ 畫面與既有 golden 逐元素相同；薄入口零呼叫；不出現 FinMind 表單／文案／結果區樣式。"""
    fw.monkeypatch.delenv(FM_ENV)
    at = AppTest.from_file(str(APP_UI2), default_timeout=60)
    at.session_state["ui2_feed"] = "fake"
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_scenario"] = scenario
    at.session_state["ui2_target_mode"] = mode
    at.run(timeout=60)
    assert not at.exception
    assert _snapshot(at) == _golden()[f"{scenario}|{mode}"]
    assert fw.calls == [] and not any("ui2-ll" in m.value for m in at.markdown) and F1 not in md(at)


@pytest.fixture
def run_spy(monkeypatch):
    import src.ui2.shell as shell_pkg
    got: list[dict] = []
    real = shell_pkg.run

    def spy(*a, **kw):
        got.append(dict(kw))
        return real(*a, **kw)

    monkeypatch.setattr(shell_pkg, "run", spy)
    return got


@pytest.mark.parametrize("csv,fm,token,injected", [
    (None, None, TOKEN, False),                   # 只有 token、沒有任何旗標 → 不啟用
    (None, "", TOKEN, False), (None, "0", TOKEN, False), (None, "true", TOKEN, False), (None, "True", TOKEN, False),
    (None, " 1", TOKEN, False), (None, "1 ", TOKEN, False), (None, "2", TOKEN, False), (None, "yes", TOKEN, False),
    (None, "1", None, True),                      # 旗標對、沒有 token → 仍注入（缺憑證由 L3 在提交時回 credential_missing，不是「未啟用」）
    (None, "1", TOKEN, True),
    ("", "1", TOKEN, True), ("  ", "1", TOKEN, True), ("\t\n", "1", TOKEN, True),    # CSV 旗標只有空白＝無效；FinMind 旗標有效
    ("/x", None, TOKEN, True), (" /x ", None, None, True),                            # 只有 CSV 旗標 → 注入（行為同既有）
    ("/x", "1", TOKEN, True),                     # 兩旗標同時有效 → 仍注入，由 L3 fail closed（見下一組）
    ("/x", "0", TOKEN, True),                     # CSV 有效、FinMind 無效 → 注入（CSV 路徑）
])
def test_opt_in_matrix_decides_whether_the_callable_is_injected(fw, run_spy, csv, fm, token, injected):
    for k, v in ((CSV_ENV, csv), (FM_ENV, fm), (TOKEN_ENV, token)):
        fw.monkeypatch.delenv(k, raising=False)
        if v is not None:
            fw.monkeypatch.setenv(k, v)
    at = app()
    assert run_spy, "run 沒被呼叫"
    got = run_spy[-1]["local_lookup"]
    assert (got is not None) is injected
    if injected:
        assert got is svc.run_local_lookup_with_research_evidence
    else:
        assert not any("ui2-ll" in m.value for m in at.markdown) and fw.calls == []


def test_only_token_without_any_flag_never_enables_and_never_reads_the_token_path(fw, run_spy):
    fw.monkeypatch.delenv(FM_ENV)
    at = app()
    assert run_spy[-1]["local_lookup"] is None and fw.calls == [] and fw.fetches() == []
    assert not [w for w in at.text_input if w.key == "ui2_lookup_text"] or F1 not in md(at)


def test_only_csv_flag_never_enables_finmind(fw, tmp_path):
    """只有 CSV 旗標：CSV 頁（檔案選單），沒有 FinMind 文案；即使環境有 token 與合法 proof，也不會有 finmind_query 呼叫、不取數。"""
    d = tmp_path / "csvdir"
    d.mkdir()
    (d / "a.csv").write_text("stock_id,date,open,high,low,close,volume\n0050,2026-11-20,1,2,1,2,10\n", encoding="utf-8")
    fw.monkeypatch.delenv(FM_ENV)
    fw.monkeypatch.setenv(CSV_ENV, str(d))
    at = app()
    assert [w.key for w in at.selectbox] == ["ui2_local_file"] and F1 not in md(at)
    submit(at)
    assert fw.fm_calls() == [] and fw.fetches() == []
    assert [c.op for c in fw.calls if c.op != OP_LIST] == ["query"]


def test_only_finmind_flag_shows_the_form_with_f1_and_no_file_selector_and_no_fetch(fw):
    at = app()
    assert [w.key for w in at.text_input] == ["ui2_lookup_text"] and [b.label for b in at.button] == ["查詢"]
    assert not at.selectbox or all(w.key != "ui2_local_file" for w in at.selectbox)
    assert F1 in md(at)
    assert fw.fm_calls() == [] and fw.fetches() == []                           # 沒提交＝零取數
    assert fw.list_calls() and all(c.symbol is None and c.filename is None for c in fw.list_calls())   # 只有無資料的模式探知
    assert LOCAL_RESULT not in md(at)


def test_finmind_mode_probe_reads_no_token(fw):
    """模式探知（list）不讀 token：以 SpyEnv 直打 L3。"""
    from tests.test_stock_local_lookup_finmind import ENV_OK, KW, PROOF, SpyEnv
    env = SpyEnv(ENV_OK)
    r = svc.run_local_lookup_with_research_evidence(LocalLookupRequest(OP_LIST, PROOF), environ=env, **KW)
    assert r.ok and r.source_kind == SOURCE_KIND_FINMIND_ACCOUNT and r.filenames == () and r.vm is None
    assert TOKEN_ENV not in env.reads


@pytest.mark.parametrize("mode", [MODE_CURATED, MODE_LOOKUP])
def test_both_flags_fail_closed_grey_no_fetch_no_token_read(fw, mode, tmp_path):
    d = tmp_path / "csvdir"
    d.mkdir()
    fw.monkeypatch.setenv(CSV_ENV, str(d))
    at = app(mode=mode)
    page_text = page(at)
    assert F1 not in page_text and LOCAL_RESULT not in md(at)
    assert [b.label for b in at.button] == ["查詢"]                               # 退回原代號輸入
    if mode == MODE_LOOKUP:
        assert LLR.TEXT_LOCAL_UNAVAILABLE in page_text
        assert "ui2-chip--danger" not in notice_html(at)                          # 灰、不是紅
    if mode == MODE_LOOKUP:
        at = submit(at)
        assert fw.fm_calls() == [] and fw.fetches() == [] and "ui2-chip--danger" not in md(at).split("</style>")[-1]
    assert [c.op for c in fw.calls] and {c.op for c in fw.calls} == {OP_LIST}
    assert_no_reason_codes(at)


def test_both_flags_direct_l3_returns_not_enabled_for_every_op_without_fetching(fw):
    from tests.test_stock_local_lookup_finmind import KW, PROOF
    env = {CSV_ENV: "/some/dir", FM_ENV: "1", TOKEN_ENV: TOKEN}
    for req in (LocalLookupRequest(OP_LIST, PROOF), LocalLookupRequest(OP_FINMIND_QUERY, PROOF, symbol="0050"),
                LocalLookupRequest("query", PROOF, symbol="0050", filename="a.csv")):
        r = svc.run_local_lookup_with_research_evidence(req, environ=dict(env), **KW)
        assert (r.ok, r.reason_code) == (False, REASON_NOT_ENABLED), req.op
    assert fw.fetches() == []


@pytest.mark.parametrize("bad", [
    lambda: (st.context.__setattr__("headers", _sh([("Host", "example.com"), ("Accept", "*/*")]))),
    lambda: (st.context.__setattr__("headers", _sh([("Host", "localhost:8501"), ("X-Forwarded-For", "1.2.3.4")]))),
    lambda: (st.context.__setattr__("headers", _sh([]))),
])
def test_non_local_or_proxied_or_no_context_requests_are_grey_and_never_fetch(fw, bad):
    bad()
    at = app()
    assert fw.fetches() == [] and fw.fm_calls() == []
    assert "ui2-chip--danger" not in md(at).split("</style>")[-1]
    assert_no_reason_codes(at)


def test_hosted_runtime_marker_is_grey_and_never_fetches(fw):
    fw.monkeypatch.setenv("STREAMLIT_SHARING_MODE", "1")
    at = app()
    assert fw.fetches() == [] and fw.fm_calls() == [] and F1 not in md(at)
    submit_buttons = [b for b in at.button]
    assert [b.label for b in submit_buttons] == ["查詢"]


# ════════════════════════════════════════════════════════════════════
# 2. 事件式單次取數
# ════════════════════════════════════════════════════════════════════
def test_submit_calls_the_callable_exactly_once_and_draws_the_result(fw):
    at = app()
    at = submit(at, "0050")
    assert len(fw.fm_calls()) == 1 and len(fw.fetches()) == 1                       # 薄入口恰一次、L1 取數恰一次
    req = fw.fm_calls()[0]
    assert (req.op, req.symbol, req.filename) == (OP_FINMIND_QUERY, "0050", None)
    h = result_html(at)
    assert CLOSE_MARK in h and "資料正常" in h and FM_LABEL in h
    assert F8 in page(at) and F1 in page(at)


@pytest.mark.parametrize("how", ["plain_rerun", "mode_toggle_and_back", "page_switch_and_back", "edit_text_no_submit", "two_reruns"])
def test_any_rerun_after_submit_has_zero_new_calls_and_the_result_disappears(fw, how):
    at = submit(app())
    assert len(fw.fm_calls()) == 1 and CLOSE_MARK in md(at)
    n_fm, n_fetch, n_all = len(fw.fm_calls()), len(fw.fetches()), len(fw.calls)
    if how == "plain_rerun":
        at.run(timeout=60)
    elif how == "two_reruns":
        at.run(timeout=60)
        at.run(timeout=60)
    elif how == "mode_toggle_and_back":
        at.radio(key="ui2_target_mode").set_value(MODE_CURATED).run(timeout=60)
        assert CLOSE_MARK not in md(at)
        at.radio(key="ui2_target_mode").set_value(MODE_LOOKUP).run(timeout=60)
    elif how == "page_switch_and_back":
        other = next(p for p in PAGE_IDS if p != P4_TARGET)
        at.radio(key="ui2_page").set_value(other).run(timeout=60)
        at.radio(key="ui2_page").set_value(P4_TARGET).run(timeout=60)
    else:
        at.text_input(key="ui2_lookup_text").set_value("2330").run(timeout=60)          # form 內改字不重跑；仍強制一次 run 檢查
        at.run(timeout=60)
    assert not at.exception, at.exception
    assert len(fw.fm_calls()) == n_fm and len(fw.fetches()) == n_fetch                   # 零新增 FinMind 呼叫
    assert CLOSE_MARK not in md(at) and LOCAL_RESULT not in md(at) and F8 not in md(at)  # 結果消失
    assert all(c.op in (OP_LIST, OP_FINMIND_QUERY) for c in fw.calls[n_all:]) and not [c for c in fw.calls[n_all:] if c.op == OP_FINMIND_QUERY]
    if how not in ("mode_toggle_and_back", "page_switch_and_back"):
        assert F1 in md(at)                                                              # 表單與 F1 仍在


def test_second_submit_calls_again_exactly_once_more(fw):
    at = submit(app(), "0050")
    at.text_input(key="ui2_lookup_text").set_value("2330")
    fw.data(_rows())                                                                      # 換一組假資料（同 stock_id 欄位不影響：L3 以請求代號驗證）
    at.button[0].click().run(timeout=60)
    assert len(fw.fm_calls()) == 2 and [c.symbol for c in fw.fm_calls()] == ["0050", "2330"]


def test_invalid_symbol_is_grey_with_zero_calls(fw):
    at = submit(app(), "zz")
    assert fw.fm_calls() == [] and fw.fetches() == [] and "代號無效" in md(at)
    assert "ui2-chip--danger" not in md(at).split("</style>")[-1] and LOCAL_RESULT not in md(at)
    at = submit(app(), "")
    assert fw.fm_calls() == [] and fw.fetches() == []


def test_curated_mode_has_no_form_no_finmind_note_and_no_call(fw):
    at = app(mode=MODE_CURATED)
    assert not [w for w in at.text_input if w.key == "ui2_lookup_text"] and not at.button
    assert F1 not in md(at) and fw.fm_calls() == [] and fw.fetches() == []
    assert 'role="searchbox"' in md(at)                                                  # 仍是既有 disabled searchbox（與旗標關相同）


def test_result_is_not_kept_in_session_state_and_session_has_only_ui2_scalars(fw):
    at = submit(app())
    for stage in ("after_submit", "after_rerun"):
        items = session_items(at)
        assert items, "取不到 session 狀態（防空迴圈假通過）"
        for k, v in items.items():
            if k.startswith("FormSubmitter:"):                                           # Streamlit 內部的表單提交旗標
                continue
            assert k.startswith("ui2_"), (stage, k)
            assert isinstance(v, (str, bool, int, type(None))), (stage, k, type(v))
            assert CLOSE_MARK not in str(v) and TOKEN not in str(v) and FM_LABEL not in str(v), (stage, k)
        for banned in ("ui2_lookup_state", "ui2_lookup_symbol", "ui2_local_queried", "ui2_local_file", "ui2_local_submitted_file"):
            assert banned not in items, (stage, banned)                                  # FinMind 模式不寫 CSV 路徑的任何查詢旗標
        at.run(timeout=60)


def test_csv_path_still_persists_across_rerun_unlike_finmind_mode(tmp_path, monkeypatch, fw):
    """對照組：CSV 模式行為不變（rerun 後結果仍在，由既有測試 `test_result_persists_across_rerun_without_storing_data` 守住）；FinMind 模式相反。"""
    at = submit(app())
    at.run(timeout=60)
    assert LOCAL_RESULT not in md(at)


# ════════════════════════════════════════════════════════════════════
# 3. 六態畫面（逐字與色階）
# ════════════════════════════════════════════════════════════════════
def test_state_ok_green_chip_result_with_f6_f7_f8(fw):
    at = submit(app())
    h = result_html(at)
    assert chip_classes(h)[0] == "ui2-chip--positive"
    t = page(at)
    assert F6 in t and F8 in t
    now_tpe = datetime.now(_TPE)
    assert re.search(r"抓取時間 \d{4}-\d{2}-\d{2} \d{2}:\d{2}（台北時間）", t)             # F7：真 fetched_at（非範例假值）
    stamp = re.search(r"抓取時間 (\d{4}-\d{2}-\d{2} \d{2}:\d{2})（台北時間）", t).group(1)
    assert abs((datetime.strptime(stamp, "%Y-%m-%d %H:%M").replace(tzinfo=_TPE) - now_tpe).total_seconds()) < 180
    assert f"來源 {FM_LABEL}" in t and "2026-12-02 10:00" not in t
    assert F2 not in t and F3 not in t and F4 not in t and F5 not in t


def test_state_credential_missing_grey_f2_never_called_disabled(fw):
    fw.monkeypatch.delenv(TOKEN_ENV)
    at = submit(app())
    assert fw.fetches() == []                                                             # 缺憑證：不發請求
    h = notice_html(at)
    assert F2 in h and chip_classes(h) == ["ui2-chip--neutral"] and "ui2-chip--danger" not in h
    t = page(at)
    assert LLR.TEXT_LOCAL_UNAVAILABLE not in t and "未啟用" not in t                      # 缺憑證不得畫成「未啟用」
    assert F8 in t and F5 not in t and "稍後再試" not in t.replace(F8, "")
    assert_no_reason_codes(at)


def test_state_ok_flow_when_whitespace_token_is_missing_too(fw):
    fw.monkeypatch.setenv(TOKEN_ENV, "   ")
    at = submit(app())
    assert fw.fetches() == [] and F2 in notice_html(at)


def test_state_empty_table_amber_missing_card_with_f3_and_no_retry_advice(fw):
    fw.data(rows=[], failed=())
    at = submit(app())
    assert len(fw.fetches()) == 1
    h = result_html(at)
    assert "資料未備" in h and "資料未備（非 0）" in h and chip_classes(h)[0] == "ui2-chip--warning" and "ui2-chip--danger" not in h
    t = page(at)
    assert F3 in t and F8 in t
    assert "稍後再試" not in t.replace(F8, "") and "重試" not in t and "再試" not in t
    for w in ("查無", "停牌", "無成交", "下市"):
        assert w not in t


def test_state_invalid_data_is_the_same_amber_card_as_empty(fw):
    rows = _rows(5, mark=False)
    rows[1]["close"] = None
    fw.data(rows=rows)
    at = submit(app())
    h = result_html(at)
    assert chip_classes(h)[0] == "ui2-chip--warning" and F3 in page(at) and "稍後再試" not in page(at)


def test_state_rejected_grey_f4(fw):
    fw.data(rows=[], failed=[fc.FINMIND_STRICT_REJECTED])
    at = submit(app())
    h = notice_html(at)
    assert F4 in h and chip_classes(h) == ["ui2-chip--neutral"] and "ui2-chip--danger" not in h
    t = page(at)
    assert F5 not in t and F3 not in t and F8 in t and TOKEN not in t


def test_state_refused_by_l1_is_credential_missing_grey_f2(fw):
    fw.data(rows=[], failed=[fc.FINMIND_STRICT_REFUSED])
    at = submit(app())
    h = notice_html(at)
    assert F2 in h and chip_classes(h) == ["ui2-chip--neutral"]


def test_state_transient_red_read_failed_with_f5(fw):
    fw.data(rows=[], failed=[fc.FINMIND_STRICT_TRANSIENT])
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and "讀取失敗" in h and F5 in h
    t = page(at)
    assert F8 in t and F2 not in t and F3 not in t and F4 not in t
    assert_no_reason_codes(at)


def test_state_fetch_raises_is_the_same_red_card_and_leaks_nothing(fw, capsys):
    def boom(*a, **k):
        raise RuntimeError(f"boom {TOKEN} REMOTE-TEXT")
    fw.monkeypatch.setattr(svc, "fetch_stock_latest_ohlcv", boom)
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and F5 in h
    out = capsys.readouterr()
    for needle in (TOKEN, "REMOTE-TEXT", "boom"):
        assert needle not in md(at) and needle not in out.out + out.err


def test_state_bad_request_from_the_callable_is_grey_invalid_symbol(fw):
    """L3 對代號的判定與 L5 不同時（縱深防禦）：callable 回 bad_request → 灰「代號無效」。"""
    def fake(request, **kw):
        fw.calls.append(request)
        return LocalLookupResponse(op=request.op, ok=True, source_kind=SOURCE_KIND_FINMIND_ACCOUNT) if request.op == OP_LIST \
            else LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=REASON_BAD_REQUEST)
    fw.monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", fake)
    at = submit(app())
    h = notice_html(at)
    assert "代號無效" in h and chip_classes(h) == ["ui2-chip--neutral"] and len(fw.fm_calls()) == 1


@pytest.mark.parametrize("code", [REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT, "bind_not_loopback", "host_not_loopback",
                                  "proxy_headers_present", "hosted_runtime"])
def test_state_other_refusals_use_the_existing_grey_sentence_and_never_leak_the_code(fw, code):
    def fake(request, **kw):
        fw.calls.append(request)
        return LocalLookupResponse(op=request.op, ok=True, source_kind=SOURCE_KIND_FINMIND_ACCOUNT) if request.op == OP_LIST \
            else LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=code)
    fw.monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", fake)
    at = submit(app())
    h = notice_html(at)
    assert LLR.TEXT_LOCAL_UNAVAILABLE in h and chip_classes(h) == ["ui2-chip--neutral"]
    assert_no_reason_codes(at)


def test_unknown_future_code_falls_back_to_grey(fw):
    """未知碼 fail-safe 灰：以 `object.__new__` 偽造一個不在集合內的碼（L0 建構式會擋，故只測 L5 的 `finmind_response_html`）。"""
    resp = object.__new__(LocalLookupResponse)
    for k, v in dict(op=OP_FINMIND_QUERY, ok=False, reason_code="brand_new_code", filenames=(), vm=None, source_kind=None).items():
        object.__setattr__(resp, k, v)
    h = target.finmind_response_html(resp)
    assert LLR.TEXT_LOCAL_UNAVAILABLE in h and "ui2-chip--danger" not in h and "brand_new_code" not in h and F8 in h


def test_six_states_are_pairwise_distinguishable_on_screen(fw):
    shots = {}
    for name, kw, env_token in (("ok", dict(rows=_rows()), TOKEN), ("empty", dict(rows=[]), TOKEN),
                                ("rejected", dict(rows=[], failed=[fc.FINMIND_STRICT_REJECTED]), TOKEN),
                                ("transient", dict(rows=[], failed=[fc.FINMIND_STRICT_TRANSIENT]), TOKEN),
                                ("nocred", dict(rows=[]), None)):
        fw.data(**kw)
        if env_token is None:
            fw.monkeypatch.delenv(TOKEN_ENV)
        else:
            fw.monkeypatch.setenv(TOKEN_ENV, env_token)
        at = submit(app())
        t = page(at)
        shots[name] = tuple(f for f, x in (("F2", F2), ("F3", F3), ("F4", F4), ("F5", F5)) if x in t) + (
            "RESULT" if CLOSE_MARK in t else "", tuple(sorted(set(chip_classes(md(at).split("</style>")[-1])))))
    assert len(set(shots.values())) == len(shots), shots


def test_no_forbidden_wording_on_any_state_and_no_engineering_vocab(fw):
    for kw, drop in ((dict(rows=_rows()), False), (dict(rows=[]), False), (dict(rows=[], failed=[fc.FINMIND_STRICT_REJECTED]), False),
                     (dict(rows=[], failed=[fc.FINMIND_STRICT_TRANSIENT]), False), (dict(rows=[]), True)):
        fw.data(**kw)
        if drop:
            fw.monkeypatch.delenv(TOKEN_ENV)
        at = submit(app())
        t = page(at)
        for w in FORBIDDEN_WORDS:
            assert w not in t, w                                                            # 含「聲明」「自述」「使用者聲明」「查無」「停牌」「無成交」「已驗證」「官方」「保證」
        card = " ".join(re.sub(r"<[^>]*>", " ", m.value) for m in at.markdown if (LOCAL_RESULT in m.value or NOTICE in m.value or "data-ui2-finmind-note" in m.value))
        assert [w for w in ENGINEERING_VOCAB if w in card] == [] and hits_in(card) == []


# ════════════════════════════════════════════════════════════════════
# 4. 文案常數與哨兵
# ════════════════════════════════════════════════════════════════════
def test_approved_copy_is_verbatim():
    assert LLR.TEXT_FINMIND_MODE_NOTE == F1 and LLR.TEXT_FINMIND_CREDENTIAL_MISSING == F2 and LLR.TEXT_FINMIND_NO_DATA == F3
    assert LLR.TEXT_FINMIND_REJECTED == F4 and LLR.TEXT_FINMIND_TRANSIENT == F5 and LLR.TEXT_FINMIND_RESULT_NOTE == F8
    from shared.ui2_contract.stock_research_evidence import LIMITATION_FINMIND_VOLUME_UNIT
    assert LIMITATION_FINMIND_VOLUME_UNIT == F6
    assert LLR.TEXT_FETCHED_AT_TAIPEI_FMT.format(stamp="2026-12-02 10:00") == "抓取時間 2026-12-02 10:00（台北時間）"


def test_copy_has_no_forbidden_or_engineering_wording():
    for t in (F1, F2, F3, F4, F5, F8):
        for w in ("查無此股", "停牌", "無成交", "已驗證", "官方", "保證", "使用者聲明", "自述", "token", "Token", "FINMIND_TOKEN", "http"):
            assert w not in t, (w, t)
        assert hits_in(t) == [] and not [w for w in ENGINEERING_VOCAB if w in t]
    assert "稍後再試" not in F3 and "再試" not in F3 and "稍後" not in F2 and "稍後" not in F4        # 空表／缺憑證／被拒不給盲重試（F4 的「請檢查…後再試」是檢查帳號後再試）
    assert F5.count("稍後再試") == 1


def test_sentinel_token_never_appears_anywhere_on_any_state(fw, capsys):
    for kw in (dict(rows=_rows()), dict(rows=[]), dict(rows=[], failed=[fc.FINMIND_STRICT_REJECTED]),
               dict(rows=[], failed=[fc.FINMIND_STRICT_TRANSIENT]), dict(rows=[], failed=[fc.FINMIND_STRICT_REFUSED])):
        fw.data(**kw)
        at = submit(app())
        blob = "\n".join([md(at), repr(at.main), repr(session_items(at)), repr(fw.calls)] + [repr(c) for c in fw.calls])
        assert TOKEN not in blob
        at.run(timeout=60)
        assert TOKEN not in "\n".join([md(at), repr(session_items(at))])
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


def test_the_token_name_never_appears_in_l5_or_l6_code():
    for rel in ("app_ui2.py", "src/ui2/views/target.py", "src/ui2/shell/app.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and not (len(n.value) > 60):
                assert "FINMIND_TOKEN" not in n.value, rel                                   # 非 docstring 的字串常數
            if isinstance(n, (ast.Name, ast.Attribute)):
                ident = n.id if isinstance(n, ast.Name) else n.attr
                assert ident != "get_finmind_token", (rel, ident)
                assert rel == "app_ui2.py" or ident != "secrets", (rel, ident)             # app_ui2 的其他兩個旗標（lookup／diag）本來就讀 st.secrets；本批新旗標函式內不得（見下）
    tree = ast.parse(APP_UI2.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_read_local_ohlcv_opt_in")
    body = "\n".join(ast.unparse(x) for x in fn.body[1:])
    assert "secrets" not in body and "FINMIND_TOKEN" not in body and "ui2_dev" not in body and body.count("os.environ.get") == 2


# ════════════════════════════════════════════════════════════════════
# 5. F1「不會公開」的隔離證據：無寫檔／無 session 資料／無 cache
# ════════════════════════════════════════════════════════════════════
def test_a_submit_writes_no_file_and_creates_no_cache(fw, tmp_path, monkeypatch):
    work = tmp_path / "cwd"
    work.mkdir()
    monkeypatch.chdir(work)
    writes: list[str] = []
    real_open = builtins.open

    def spy_open(file, mode="r", *a, **k):
        if isinstance(mode, str) and any(c in mode for c in "wax+"):
            writes.append(f"{file}:{mode}")
        return real_open(file, mode, *a, **k)

    at = app()
    monkeypatch.setattr(builtins, "open", spy_open)
    before = sorted(p.name for p in work.rglob("*"))
    submit(at)
    at.run(timeout=60)
    assert writes == [], writes
    assert sorted(p.name for p in work.rglob("*")) == before
    from pathlib import Path as _P
    monkeypatch.setattr(builtins, "open", real_open)
    assert not list(_P(work).rglob("*"))


def test_static_isolation_no_cache_no_session_write_no_file_api_in_the_finmind_path():
    banned_attr = {"write_text", "write_bytes", "to_parquet", "to_csv", "to_pickle", "to_json", "unlink", "mkdir", "makedirs",
                   "cache_data", "cache_resource", "session_state", "setdefault", "update"}
    banned_name = {"open", "print_exc", "exec", "eval"}
    t_tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    fns = {n.name: n for n in t_tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("call_finmind", "_render_finmind_block", "finmind_response_html", "finmind_note_html", "_finmind_notice_html"):
        fn = fns[name]
        assert not fn.decorator_list, name
        for n in ast.walk(fn):
            if isinstance(n, ast.Attribute):
                assert n.attr not in banned_attr, (name, n.attr)
            if isinstance(n, ast.Name):
                assert n.id not in banned_name, (name, n.id)
            assert not isinstance(n, (ast.Global, ast.Nonlocal)), name
    s_tree = ast.parse(Path(svc.__file__).read_text(encoding="utf-8"))
    for n in s_tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in ("_finmind_mode_probe", "_finmind_lookup", "_assemble_finmind", "_finmind_from_result"):
            assert not n.decorator_list, n.name
            assert not [m for m in ast.walk(n) if isinstance(m, ast.Attribute) and m.attr in banned_attr], n.name


def test_finmind_result_is_not_retained_in_module_level_state_of_l5():
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    for n in tree.body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and ("FINMIND" in t.id.upper() or "RESULT" in t.id.upper()):
                    assert isinstance(n.value, (ast.Constant, ast.Name)), ast.unparse(n)


# ════════════════════════════════════════════════════════════════════
# 6. call_finmind 單元＋AST 單一呼叫點
# ════════════════════════════════════════════════════════════════════
def _proof_ok():
    from shared.ui2_contract.local_lookup_request import build_local_proof
    return build_local_proof("127.0.0.1", {"Host": "localhost:8501"})


def test_call_finmind_forwards_exact_request_and_returns_the_response(monkeypatch):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    seen = []
    resp = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=REASON_FETCH_REJECTED)

    def fake(req):
        seen.append(req)
        return resp

    assert target.call_finmind(fake, "0050") is resp
    assert len(seen) == 1 and (seen[0].op, seen[0].symbol, seen[0].filename) == (OP_FINMIND_QUERY, "0050", None)


def test_call_finmind_proof_rejection_never_calls_callable(monkeypatch):
    monkeypatch.setattr(target, "_read_proof", lambda: (None, REASON_NO_REQUEST_CONTEXT))
    seen = []
    r = target.call_finmind(lambda req: seen.append(req), "0050")
    assert (r.op, r.ok, r.reason_code) == (OP_FINMIND_QUERY, False, REASON_NO_REQUEST_CONTEXT) and seen == []


def test_call_finmind_bad_symbol_never_calls_callable(monkeypatch):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    seen = []
    for bad in ("", None, 5):
        r = target.call_finmind(lambda req: seen.append(req), bad)      # type: ignore[arg-type]
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)
    assert seen == []


def test_call_finmind_wraps_every_exception_into_fetch_transient_without_text(monkeypatch, capsys):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    secret = f"{TOKEN} https://api.example/secret"
    for exc in (RuntimeError(secret), OSError(secret), ValueError(secret), KeyError(secret), Exception(secret)):
        def boom(req, e=exc):
            raise e
        r = target.call_finmind(boom, "0050")
        assert (r.op, r.ok, r.reason_code) == (OP_FINMIND_QUERY, False, REASON_FETCH_TRANSIENT)
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err and "secret" not in out.out + out.err


@pytest.mark.parametrize("bad", [None, "x", 5, object(), LocalLookupResponse(op="list", ok=False, reason_code="not_enabled")])
def test_call_finmind_wrong_return_type_or_op_is_fetch_transient(monkeypatch, bad):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    r = target.call_finmind(lambda req: bad, "0050")
    assert (r.op, r.ok, r.reason_code) == (OP_FINMIND_QUERY, False, REASON_FETCH_TRANSIENT)


def _calls_named(tree, name):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]


def _enclosing_fn(tree, node):
    parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    while node in parents:
        node = parents[node]
        if isinstance(node, ast.FunctionDef):
            return node.name
    return None


def test_target_py_has_exactly_two_direct_callable_calls_one_in_each_caller_function():
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    calls = _calls_named(tree, "local_lookup")
    assert sorted(_enclosing_fn(tree, c) for c in calls) == ["call_finmind", "call_local"]
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "local_lookup"]


def test_call_finmind_has_exactly_one_call_site_and_call_local_is_not_reused_for_finmind():
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    sites = _calls_named(tree, "call_finmind")
    assert len(sites) == 1 and _enclosing_fn(tree, sites[0]) == "_render_finmind_block"
    assert len(_calls_named(tree, "call_local")) == 2                                      # list 與 query 各一處（原鎖不動）
    for c in _calls_named(tree, "call_local"):
        assert _enclosing_fn(tree, c) == "_render_local_block"
        # FinMind 的 op 不經 call_local
        assert "OP_FINMIND_QUERY" not in ast.unparse(c)
    call_local_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "call_local")
    assert "OP_FINMIND_QUERY" not in ast.unparse(call_local_fn)
    finmind_refs = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "OP_FINMIND_QUERY"]
    assert {_enclosing_fn(tree, n) for n in finmind_refs} == {"call_finmind"}                  # 只在 call_finmind 內使用


def test_finmind_block_is_event_based_by_construction():
    """`_render_finmind_block` 的 `call_finmind(...)` 只可能在 `submitted`（且代號有效）之後；沒有 session_state 的讀寫。"""
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_render_finmind_block")
    body = ast.Module(body=fn.body[1:], type_ignores=[])                              # 去掉 docstring（只看程式碼）
    src = ast.unparse(body)
    assert "session_state" not in src and "st.cache" not in src
    assert src.count("form_submit_button") == 1
    # call_finmind 之前必有以 `submitted` 為條件的早退
    call_line = _calls_named(fn, "call_finmind")[0].lineno
    guards = [n for n in ast.walk(fn) if isinstance(n, ast.If) and "view is None" in ast.unparse(n.test) and n.lineno < call_line]
    assert guards and any(isinstance(b, ast.Return) for g in guards for b in g.body)
    view_assign = [n for n in ast.walk(fn) if isinstance(n, ast.Assign) and "submitted" in ast.unparse(n.value)]
    assert view_assign and "lookup_submission_view(raw) if submitted else None" in ast.unparse(view_assign[0])


def test_render_local_block_probes_the_mode_via_the_existing_list_call_only():
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_render_local_block")
    src = ast.unparse(fn)
    assert "SOURCE_KIND_FINMIND_ACCOUNT" in src and src.index("call_local(local_lookup, OP_LIST)") < src.index("SOURCE_KIND_FINMIND_ACCOUNT")


def test_target_py_has_no_environment_secret_or_fetch_reference():
    t = TARGET_PY.read_text(encoding="utf-8")
    code = re.sub(r'"""[\s\S]*?"""', "", t)
    for needle in ("os.environ", "getenv", "st.secrets", "FINMIND_TOKEN", "fetch_stock_latest_ohlcv", "finmind_client", "stock_latest_ohlcv", "requests"):
        assert needle not in code, needle
    tree = ast.parse(t)
    mods = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module]
    assert not [m for m in mods if m.startswith(("src.data", "src.compute")) or (m.startswith("src.services") and not m.startswith("src.services.ui2"))]
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Import) and any(a.name.split(".")[0] in ("os", "requests") for a in n.names)]


# ════════════════════════════════════════════════════════════════════
# 7. F7：抓取時間格式（只限 FinMind 來源；CSV／11549 逐字不變）
# ════════════════════════════════════════════════════════════════════
def test_format_taipei_fetched_at_text_contract():
    f = LLR.format_taipei_fetched_at_text
    d = datetime(2026, 12, 2, 10, 0, 59, 999, tzinfo=_TPE)
    assert f(d) == "抓取時間 2026-12-02 10:00（台北時間）"                                   # 截到分、不進位
    assert f(datetime(2026, 12, 2, 23, 59, 59, tzinfo=_TPE)) == "抓取時間 2026-12-02 23:59（台北時間）"
    for bad in (datetime(2026, 12, 2, 10, 0), datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc), "2026-12-02", None, 5,
                datetime(2026, 12, 2, 10, 0, tzinfo=timezone(timedelta(hours=9)))):
        with pytest.raises(ValueError):
            f(bad)                                                                          # type: ignore[arg-type]


def test_other_sources_keep_the_iso_fetched_at_format_in_the_evidence_section():
    """11549／本機日K來源的證據區抓取時間格式逐字不變（`test_local_lookup_evidence_vm.py` 既有斷言不動）。"""
    src = (ROOT / "shared" / "ui2_contract" / "local_lookup_result.py").read_text(encoding="utf-8")
    assert 'f"抓取時間 {fa.isoformat()}"' in src and "SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT" in src
