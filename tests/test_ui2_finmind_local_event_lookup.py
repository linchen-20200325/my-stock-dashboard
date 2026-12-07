"""本機 FinMind 帳號查一檔 — L5 事件式單次取數＋app_ui2 接線（階段 2；#1199 R23.136／R23.137）。

真 `app_ui2.py`（AppTest）＋真 L5（views/target.py）＋真 L3 薄入口＋真 L1，**取數一律走假 `finmind_get`**（零連網；autouse 封鎖 socket／requests 並斷言 0 次嘗試）。
`st.context.headers` 以真 `StreamlitHeaders` 注入、`server.address` 以 patch 注入（同 `test_ui2_m2_lookup_integration.py`）。`FINMIND_TOKEN` 是本檔自創的哨兵字串。
資料列皆為**合成**。

涵蓋：模式探知（旗標關／僅 CSV／僅 FinMind／兩旗標 fail closed／只有 token 不啟用）、事件式（提交那一輪恰一次呼叫、其他任何 rerun 零呼叫且結果消失、不存 session）、
十態畫面（13 碼分態）逐字與色階、F1–F8 文案、哨兵不外洩、session 紀律、AST 單一呼叫點、opt-in 矩陣、F1「不會公開」的隔離證據（無寫檔／無 session 資料／無 cache）。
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
from shared.ui2_contract import local_lookup_request as REQ
from shared.ui2_contract.local_lookup_request import (
    FINMIND_OUTCOMES, OP_FINMIND_QUERY, OP_LIST, REASON_BAD_REQUEST, REASON_CREDENTIAL_MISSING, REASON_FETCH_REJECTED,
    REASON_FETCH_TRANSIENT, REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT, REASON_PARSE_FAILED, SOURCE_KIND_FINMIND_ACCOUNT,
    LocalLookupRequest, LocalLookupResponse,
)
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_TARGET, PAGE_IDS
from shared.staleness import expected_latest_trading_day
from src.data.core import finmind_client as fc
from src.data.stock import stock_latest_ohlcv as l1_mod
from tests.test_stock_local_lookup_finmind import FakeFinmind, real_fetch_with, synth_rows
from tests.test_ui2_lookup_p1 import _golden, _snapshot, _snapshot_ex_slot
from tests.test_ui2_m2_lookup_integration import (
    GOOD_HEADERS, _Ctx, _sh, assert_no_reason_codes, md, session_items,
)
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in
from tests.fixtures.ui2_fake_harness import LAUNCHER as FAKE_LAUNCHER  # noqa: E402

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

# 逐字核准文案（P Copy F1–F8＋P-FM-r02 13 碼對映表；總管 R23.136／R23.138）。**獨立重寫**，不引用 L0 常數（改字即紅燈）。
F1 = "此功能僅供本機使用：以您自己的 FinMind 免費帳號查詢單一代號的日K，資料非即時；結果只用於本次畫面，不會公開。"
F2 = "尚未設定您的 FinMind 帳號憑證，無法查詢。"
F3 = "資料來源沒有回傳此代號近約 400 天的資料，原因無法判定；這不代表該標的沒有成交。"
F4_REJECTED = "資料來源拒絕了這次查詢，或回應無法辨識，目前無法顯示資料。"
F4_REFUSED = "查詢在送出前就被擋下（憑證格式或本機查詢元件不符），尚未向資料來源發出請求。"
F_INVALID = "資料來源回傳的資料未通過檢查，無法顯示。"
F5 = "資料來源暫時無法完成這次查詢，請稍後再試；若持續發生，請檢查網路與帳號額度。"
F_UNAVAILABLE = "FinMind 查詢功能目前無法使用"
CHIP_UNSUCCESSFUL = "查詢未成功"
CHIP_RED = "讀取失敗"
CHIP_MISSING = "資料未備（非 0）"
F8 = "結果只在本次查詢顯示；操作其他控制項後請重新查詢。"
F6 = "量為資料來源回傳的原值，單位未經系統驗證。"
EXISTING_RED_NOTICE = "讀取失敗，請稍後再試"                       # 既有紅卡的說明（quote_view 既有文案）；fetch_error 沿用、不加句
ALL_STATE_SENTENCES = (F2, F3, F4_REJECTED, F4_REFUSED, F_INVALID, F5, F_UNAVAILABLE)
FORBIDDEN_WORDS = ("使用者聲明", "使用者自述", "聲明", "自述", "查無", "停牌", "無成交", "無交易", "下市", "已驗證", "官方", "保證")
NEW_SENTENCE_FORBIDDEN = FORBIDDEN_WORDS + ("即時",)                  # 本批新句（F2–F5 系列）0 命中；F1／既有「日K非即時」句本來就含「非即時」，不在此範圍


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


def _last_bar_day():
    """夾具「最新一根」日：不晚於昨天的最近預期交易日（STK-CI-SUNDAY-FIX）。
    直接用 `today-1` 在台北週日會得到週六；產品的預期最新交易日是週五 → staleness_days＝-1（負值）→ 依設計輸出「無法判定」。
    週末沒有 K 棒，夾具不該造週末最新一根；與產品同源（shared.staleness，無休市日注入）。"""
    return expected_latest_trading_day(today=_today() - timedelta(days=1))


def _rows(n=30, mark=True):
    """合成日K；`mark` 時把最後一根收盤改成唯一標記 123.45（open/high/low 隨之落在合法範圍）。"""
    rows = synth_rows(n, last=_last_bar_day())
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
    at = AppTest.from_file(str(FAKE_LAUNCHER), default_timeout=60)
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
    at = AppTest.from_file(str(FAKE_LAUNCHER), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_scenario"] = scenario
    at.session_state["ui2_target_mode"] = mode
    at.run(timeout=60)
    assert not at.exception
    assert _snapshot_ex_slot(at) == _golden()[f"{scenario}|{mode}"]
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
        assert F_UNAVAILABLE in page_text and "日K檔" not in page_text and LLR.TEXT_LOCAL_UNAVAILABLE not in page_text   # R23.138 G1：兩旗標衝突＝FinMind 灰字，不出現「日K檔」
        assert "ui2-chip--danger" not in notice_html(at)                          # 灰、不是紅
    if mode == MODE_LOOKUP:
        at = submit(at)
        assert fw.fm_calls() == [] and fw.fetches() == [] and "ui2-chip--danger" not in md(at).split("</style>")[-1]
    assert [c.op for c in fw.calls] and {c.op for c in fw.calls} == {OP_LIST}
    assert_no_reason_codes(at)
    if mode == MODE_CURATED:
        assert "日K檔" not in md(at)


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


def _break_hosted(fw):
    fw.monkeypatch.setenv("STREAMLIT_SHARING_MODE", "1")


def _break_bind(fw):
    real = st.get_option
    fw.monkeypatch.setattr(st, "get_option", lambda k: "0.0.0.0" if k == "server.address" else real(k))


def _break_proxy(fw):
    st.context.__setattr__("headers", _sh([("Host", "localhost:8501"), ("X-Forwarded-For", "1.2.3.4")]))


def _break_host(fw):
    st.context.__setattr__("headers", _sh([("Host", "example.com")]))


def _break_context(fw):
    st.context.__setattr__("headers", _sh([]))


LIST_FAILURES = {"hosted": _break_hosted, "bind_not_loopback": _break_bind, "proxy_headers": _break_proxy, "host_not_loopback": _break_host}


@pytest.mark.parametrize("mode", [MODE_LOOKUP, MODE_CURATED])
@pytest.mark.parametrize("name", sorted(LIST_FAILURES))
def test_g1_finmind_flag_list_failures_show_the_finmind_grey_sentence_and_never_the_csv_wording(fw, name, mode):
    LIST_FAILURES[name](fw)
    at = app(mode=mode)
    t = page(at)
    assert "日K檔" not in t and LLR.TEXT_LOCAL_UNAVAILABLE not in t and LLR.TEXT_LOCAL_NO_FILES not in t
    assert F1 not in t and fw.fm_calls() == [] and fw.fetches() == [] and TOKEN not in md(at)
    assert [b.label for b in at.button] == ["查詢"]                                     # 退回原代號輸入（有輸入框與送出鈕）
    assert F_UNAVAILABLE in t and "ui2-chip--danger" not in notice_html(at) and chip_classes(notice_html(at)) == ["ui2-chip--neutral"]
    assert_no_reason_codes(at)
    assert {c.op for c in fw.calls} == {OP_LIST}
    if mode == MODE_LOOKUP:
        at = submit(at)                                                                 # 以舊 CSV 路徑的形式提交也不取數、不連網
        assert fw.fm_calls() == [] and fw.fetches() == [] and "日K檔" not in page(at)


@pytest.mark.parametrize("name", sorted(LIST_FAILURES))
def test_g1_csv_only_flag_list_failures_keep_the_old_screen_byte_for_byte(fw, name, tmp_path):
    d = tmp_path / "csvdir"
    d.mkdir()
    fw.monkeypatch.delenv(FM_ENV)
    fw.monkeypatch.setenv(CSV_ENV, str(d))
    LIST_FAILURES[name](fw)
    at = app()
    code = {"hosted": "hosted_runtime", "bind_not_loopback": "bind_not_loopback", "proxy_headers": "proxy_headers_present",
            "host_not_loopback": "host_not_loopback"}[name]
    golden = target.local_notice_html(code)                                              # 舊畫面＝既有函式對同一失敗碼的輸出（本批未改）
    assert notice_html(at) == golden and LLR.TEXT_LOCAL_UNAVAILABLE in golden and F_UNAVAILABLE not in md(at)
    assert F1 not in md(at) and fw.fm_calls() == [] and fw.fetches() == []


def test_g1b_known_residual_l5_level_proof_unreadable_still_shows_the_old_wording(fw):
    """⚠️ 已知殘餘（回報 G1b，待總管裁示）：`st.context.headers` 讀不到／格式不可證時，**L5 自己**（`derive_local_proof`）就拒絕、不呼叫 callable，
    L3 無從帶 `source_kind`，L5 又不讀環境不知道模式 → 仍顯示既有「本機日K檔功能目前無法使用」。本測試**只記錄現況**，不是核准的行為。"""
    _break_context(fw)
    at = app()
    assert fw.calls == [] and LLR.TEXT_LOCAL_UNAVAILABLE in page(at)


def test_g1_flag_off_screen_is_unchanged_with_a_hosted_marker_present(fw):
    fw.monkeypatch.delenv(FM_ENV)
    _break_hosted(fw)
    at = app()
    t = page(at)
    assert F_UNAVAILABLE not in t and LLR.TEXT_LOCAL_UNAVAILABLE not in t and F1 not in t and not fw.calls     # 旗標關：callable 未注入，完全沒有 FinMind／日K檔字樣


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


@pytest.mark.parametrize("n", [15, 20, 30, 240])
def test_y1_flat_close_finmind_has_one_rsi_sentence_and_no_unknown_reason_contradiction(fw, n):
    """Y1（R23.148）：FinMind 模式（假 finmind_get）收盤價全平且 ≥15 根：限制列只有 facts 的 RSI14 無變動句，沒有「原因未知」＋RSI14。"""
    rows = synth_rows(n, last=_last_bar_day())
    for r in rows:
        r.update(open=100.0, max=101.0, min=99.0, close=100.0)
    fw.data(rows)
    h = result_html(submit(app(), "0050"))
    notes = [x.replace("&amp;", "&") for x in re.findall(r'data-ll-evid-note="1">([^<]*)<', h)]
    flat = "RSI14 因整段收盤價完全沒有變動而無定義。"
    assert notes.count(flat) == 1, notes
    assert not [x for x in notes if "RSI14" in x and x != flat], notes
    assert "原因未知" not in re.sub(r"<[^>]*>", " ", h)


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
# 3. 分態畫面（13 碼 → 10 種畫面；逐字與色階；R23.138）
# ════════════════════════════════════════════════════════════════════
def _drop_other_sentences(t: str, keep: str) -> str:
    """把其餘固定句從頁面文字移除後，確認某一句獨有（避免子字串互含造成誤判）。"""
    for x in ALL_STATE_SENTENCES:
        if x != keep:
            t = t.replace(x, "")
    return t


def _scenario(fw, name):
    """名稱 → 注入假資料／環境；回傳可提交的情境（取數一律假 `finmind_get`／假 fetch）。"""
    if name == "ok":
        fw.data(rows=_rows())
    elif name == "no_data":
        fw.data(rows=[], failed=())
    elif name == "invalid_data":
        rows = _rows(5, mark=False)
        rows[1]["close"] = None
        fw.data(rows=rows)
    elif name == "rejected":
        fw.data(rows=[], failed=[fc.FINMIND_STRICT_REJECTED])
    elif name == "refused":
        fw.data(rows=[], failed=[fc.FINMIND_STRICT_REFUSED])
    elif name == "transient":
        fw.data(rows=[], failed=[fc.FINMIND_STRICT_TRANSIENT])
    elif name == "credential_missing":
        fw.monkeypatch.delenv(TOKEN_ENV)
    elif name == "fetch_error":
        def boom(*a, **k):
            raise RuntimeError(f"boom {TOKEN} REMOTE-TEXT")
        fw.monkeypatch.setattr(svc, "fetch_stock_latest_ohlcv", boom)
    elif name == "unavailable":
        fw.monkeypatch.setenv("STREAMLIT_SHARING_MODE", "1")          # 託管負向證據 → L3 hosted_runtime（粗碼、無 outcome）
    else:                                                              # pragma: no cover
        raise AssertionError(name)


STATE_NAMES = ("ok", "no_data", "invalid_data", "rejected", "refused", "transient", "fetch_error", "credential_missing", "unavailable")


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
    for x in ALL_STATE_SENTENCES + (CHIP_UNSUCCESSFUL,):
        assert x not in t, x


def test_state_credential_missing_grey_f2_never_called_disabled(fw):
    _scenario(fw, "credential_missing")
    at = submit(app())
    assert fw.fetches() == []                                                             # 缺憑證：不發請求
    h = notice_html(at)
    assert F2 in h and chip_classes(h) == ["ui2-chip--neutral"] and "ui2-chip--danger" not in h and "ui2-chip--warning" not in h
    t = page(at)
    assert F_UNAVAILABLE not in t and LLR.TEXT_LOCAL_UNAVAILABLE not in t and "未啟用" not in t       # 缺憑證不得畫成「未啟用」／無法使用
    assert "日K檔" not in t and CHIP_UNSUCCESSFUL not in t
    assert F8 in t and F5 not in t and "稍後再試" not in t.replace(F8, "")
    assert_no_reason_codes(at)


def test_state_credential_missing_whitespace_token_too(fw):
    fw.monkeypatch.setenv(TOKEN_ENV, "   ")
    at = submit(app())
    assert fw.fetches() == [] and F2 in notice_html(at)


def test_state_no_data_amber_missing_card_with_f3_and_no_retry_advice(fw):
    _scenario(fw, "no_data")
    at = submit(app())
    assert len(fw.fetches()) == 1
    h = result_html(at)
    assert CHIP_MISSING in h and chip_classes(h)[0] == "ui2-chip--warning" and "ui2-chip--danger" not in h
    t = page(at)
    assert F3 in t and F8 in t and "近約 400 天" in t
    assert F_INVALID not in t and CHIP_UNSUCCESSFUL not in t
    assert "稍後再試" not in t.replace(F8, "") and "重試" not in t and "再試" not in t
    for w in NEW_SENTENCE_FORBIDDEN:
        assert w not in F3, w
    assert "不代表該標的沒有成交" in t and "這不代表沒有交易" not in t


def test_state_no_data_window_in_the_copy_equals_the_window_actually_requested(fw):
    """查詢區間字樣必須與實際 lookback 一致（不寫死不符的天數）。"""
    _scenario(fw, "no_data")
    submit(app())
    call = fw.fetches()[-1]
    days = (datetime.fromisoformat(call["end_date"]) - datetime.fromisoformat(call["start_date"])).days
    assert f"近約 {days} 天" in LLR.TEXT_FINMIND_NO_DATA and days == LLR.FINMIND_LOOKBACK_DAYS


def test_state_invalid_data_is_amber_missing_card_with_its_own_sentence_and_no_retry_or_no_trade_claim(fw):
    _scenario(fw, "invalid_data")
    at = submit(app())
    h = result_html(at)
    assert chip_classes(h)[0] == "ui2-chip--warning" and CHIP_MISSING in h
    t = page(at)
    assert F_INVALID in t and F3 not in t and CHIP_UNSUCCESSFUL not in t and F8 in t
    assert "不代表" not in t and "沒有成交" not in t and "沒有交易" not in t                   # 資料有回傳：不寫「這不代表沒有交易」
    assert "稍後再試" not in t.replace(F8, "") and "再試" not in t and "重試" not in t


def test_state_rejected_amber_unsuccessful_chip_with_its_own_sentence(fw):
    _scenario(fw, "rejected")
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--warning"] and CHIP_UNSUCCESSFUL in h and F4_REJECTED in h
    assert "ui2-chip--danger" not in h and "ui2-chip--neutral" not in h and CHIP_MISSING not in h
    t = page(at)
    assert F4_REFUSED not in t and F5 not in t and F3 not in t and F2 not in t and F8 in t and TOKEN not in t
    assert "憑證" not in F4_REJECTED and "額度" not in F4_REJECTED                           # 保守句：不點名憑證或額度
    assert "稍後再試" not in t.replace(F8, "")


def test_state_refused_amber_unsuccessful_chip_separately_worded_from_rejected_and_from_missing_credential(fw):
    _scenario(fw, "refused")
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--warning"] and CHIP_UNSUCCESSFUL in h and F4_REFUSED in h
    t = page(at)
    assert F4_REJECTED not in t and F2 not in t and F_UNAVAILABLE not in t and "未啟用" not in t and F8 in t
    assert "尚未向資料來源發出請求" in t                                                      # 拒絕與未送出分述：本句只在 refused
    assert "稍後再試" not in t.replace(F8, "")


def test_state_transient_red_read_failed_with_f5_and_no_time_claim(fw):
    _scenario(fw, "transient")
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and CHIP_RED in h and F5 in h
    assert EXISTING_RED_NOTICE not in h                                                    # 新版句取代既有紅卡說明（僅 transient）
    t = page(at)
    assert F8 in t and _drop_other_sentences(t, F5).count("稍後再試") == 1
    for needle in ("分鐘", "小時", "明天", "隔日", "重置", "秒後"):
        assert needle not in F5, needle                                                    # 402／429 不冒稱已知重置時間
    assert_no_reason_codes(at)


@pytest.mark.parametrize("code", [402, 429])
def test_state_402_and_429_are_transient_not_rejected(fw, code):
    """402／429（額度／頻率）走暫時失敗：紅＋F5，不要求盲重試、不寫時間；以真嚴格 `finmind_get`＋假 Session 實跑。"""
    from tests.test_stock_local_lookup_finmind import _Resp, _Session
    fw.monkeypatch.setattr(l1_mod, "finmind_get", fc.finmind_get)                       # 還原真 finmind_get（fixture 預設是假的）
    made = []

    def _make():
        sess = _Session(_Resp({"status": code}, code))
        made.append(sess)
        return sess
    fw.monkeypatch.setattr(fc, "_new_strict_session", _make)
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and F5 in h and CHIP_UNSUCCESSFUL not in h
    assert len(made) == 1 and len(made[0].calls) == 1                                      # 單次、無自動重試


def test_state_fetch_error_reuses_the_existing_red_card_without_guessing_or_adding_a_sentence(fw, capsys):
    _scenario(fw, "fetch_error")
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and CHIP_RED in h and EXISTING_RED_NOTICE in h
    t = page(at)
    for x in (F2, F3, F4_REJECTED, F4_REFUSED, F_INVALID, F5, F_UNAVAILABLE, CHIP_UNSUCCESSFUL):
        assert x not in t, x                                                                # 不猜原因、不加句
    for needle in ("網路", "額度", "憑證", "帳號"):
        assert needle not in h, needle
    out = capsys.readouterr()
    for needle in (TOKEN, "REMOTE-TEXT", "boom"):
        assert needle not in md(at) and needle not in out.out + out.err


@pytest.mark.parametrize("junk", [None, "x", 5, object()])
def test_state_fetch_error_also_from_a_non_result_object_of_the_fetch_boundary(fw, junk):
    fw.monkeypatch.setattr(svc, "fetch_stock_latest_ohlcv", lambda *a, **k: junk)
    at = submit(app())
    h = notice_html(at)
    assert chip_classes(h) == ["ui2-chip--danger"] and EXISTING_RED_NOTICE in h and F5 not in h


def _fake_resp(fw, resp_for_query):
    def fake(request, **kw):
        fw.calls.append(request)
        return LocalLookupResponse(op=request.op, ok=True, source_kind=SOURCE_KIND_FINMIND_ACCOUNT) if request.op == OP_LIST \
            else resp_for_query
    fw.monkeypatch.setattr(svc, "run_local_lookup_with_research_evidence", fake)


def test_state_bad_request_from_the_callable_is_the_generic_grey_unavailable_sentence(fw):
    """L3 對代號的判定與 L5 不同時（縱深防禦）：callable 回 bad_request → 灰「FinMind 查詢功能目前無法使用」（不出現「日K檔」、不洩漏碼）。"""
    _fake_resp(fw, LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=REASON_BAD_REQUEST))
    at = submit(app())
    h = notice_html(at)
    assert F_UNAVAILABLE in h and chip_classes(h) == ["ui2-chip--neutral"] and len(fw.fm_calls()) == 1
    assert "日K檔" not in page(at) and "代號無效" not in h
    assert_no_reason_codes(at)


@pytest.mark.parametrize("code", [REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT, "bind_not_loopback", "host_not_loopback",
                                  "proxy_headers_present", "hosted_runtime"])
def test_state_other_refusals_use_the_finmind_grey_sentence_without_the_csv_wording_and_never_leak_the_code(fw, code):
    _fake_resp(fw, LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=code))
    at = submit(app())
    h = notice_html(at)
    assert F_UNAVAILABLE in h and chip_classes(h) == ["ui2-chip--neutral"]
    t = page(at)
    assert "日K檔" not in t and LLR.TEXT_LOCAL_UNAVAILABLE not in t                         # FinMind 模式不得出現「本機日K檔功能目前無法使用」
    assert_no_reason_codes(at)


def test_state_hosted_marker_through_the_real_l3_is_the_generic_grey_sentence(fw):
    _scenario(fw, "unavailable")
    at = app()
    assert F1 not in md(at) and fw.fm_calls() == []                                         # 託管：根本不畫 FinMind 表單（退回原代號輸入）
    assert F_UNAVAILABLE in page(at) and "日K檔" not in page(at)                           # R23.138 G1：FinMind 灰字，不出現「日K檔」


def test_unknown_future_code_or_outcome_falls_back_to_the_generic_grey_sentence(fw):
    """未知碼／未知細分碼 fail-safe 灰：以 `object.__new__` 偽造（L0 建構式會擋，故只測 L5 的 `finmind_response_html`）。"""
    def forged(**kw):
        resp = object.__new__(LocalLookupResponse)
        base = dict(op=OP_FINMIND_QUERY, ok=False, reason_code="brand_new_code", filenames=(), vm=None, source_kind=None, finmind_outcome=None)
        base.update(kw)
        for k, v in base.items():
            object.__setattr__(resp, k, v)
        return resp
    for resp in (forged(), forged(finmind_outcome="brand_new_outcome"), forged(reason_code=REASON_FETCH_REJECTED, finmind_outcome=None)):
        h = target.finmind_response_html(resp)
        assert F_UNAVAILABLE in h and "ui2-chip--danger" not in h and "ui2-chip--warning" not in h
        assert "brand_new_code" not in h and "brand_new_outcome" not in h and "fetch_rejected" not in h and F8 in h


def test_l5_selects_the_copy_by_the_outcome_not_by_the_coarse_reason_code():
    """同一個粗碼 `fetch_rejected`：有 outcome＝rejected 才畫「查詢未成功」；沒有 outcome 只畫灰「無法使用」。同一粗碼 `credential_missing`：
    outcome＝credential_missing 畫 F2、outcome＝refused 畫「查詢未成功」＋送出前被擋句。"""
    rej = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code="fetch_rejected", finmind_outcome="rejected")
    bare = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code="fetch_rejected")
    assert CHIP_UNSUCCESSFUL in target.finmind_response_html(rej) and CHIP_UNSUCCESSFUL not in target.finmind_response_html(bare)
    cm = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code="credential_missing", finmind_outcome="credential_missing")
    rf = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code="credential_missing", finmind_outcome="refused")
    hc, hr = target.finmind_response_html(cm), target.finmind_response_html(rf)
    assert F2 in hc and F4_REFUSED not in hc and F4_REFUSED in hr and F2 not in hr and hc != hr


def _signature(at, t):
    sentences = tuple(x for x in ALL_STATE_SENTENCES + (CHIP_UNSUCCESSFUL, CHIP_MISSING, CHIP_RED) if x in _drop_other_sentences(t, x) or x in (CHIP_UNSUCCESSFUL, CHIP_MISSING, CHIP_RED) and x in t)
    cards = [m.value for m in at.markdown if (LOCAL_RESULT in m.value or NOTICE in m.value)]
    return (sentences, "RESULT" if CLOSE_MARK in t else "", tuple(sorted(set(chip_classes(" ".join(cards))))), "form" if F1 in t else "")


def test_all_states_are_pairwise_distinguishable_on_screen(fw):
    shots = {}
    for name in STATE_NAMES:
        if name == "unavailable":                                     # 託管：整個 FinMind 區不畫（與旗標關相同），不在「提交後」分態之內
            continue
        _scenario(fw, name)
        at = submit(app())
        shots[name] = _signature(at, page(at))
        fw.monkeypatch.setenv(TOKEN_ENV, TOKEN)
    assert len(set(shots.values())) == len(shots), shots
    # 三個關鍵對：refused≠credential_missing≠rejected；rejected／refused≠no_data
    assert shots["refused"] != shots["credential_missing"] != shots["rejected"] and shots["refused"] != shots["rejected"]
    assert shots["rejected"] != shots["no_data"] and shots["refused"] != shots["no_data"]


def test_each_state_draws_exactly_one_state_sentence_never_two(fw):
    expect = {"no_data": F3, "invalid_data": F_INVALID, "rejected": F4_REJECTED, "refused": F4_REFUSED, "transient": F5, "credential_missing": F2}
    for name, sentence in expect.items():
        _scenario(fw, name)
        t = page(submit(app()))
        present = [x for x in ALL_STATE_SENTENCES if x in t]
        assert present == [sentence], (name, present)
        fw.monkeypatch.setenv(TOKEN_ENV, TOKEN)


@pytest.mark.parametrize("name", [n for n in STATE_NAMES if n not in ("unavailable",)])
def test_every_state_is_event_scoped_one_call_then_zero_after_rerun_and_the_result_disappears(fw, name):
    _scenario(fw, name)
    at = submit(app())
    n_fm = len(fw.fm_calls())
    n_fetch = len(fw.fetches())
    assert n_fm == 1
    visible = page(at)
    assert F8 in visible
    at.run(timeout=60)
    at.run(timeout=60)
    assert len(fw.fm_calls()) == n_fm and len(fw.fetches()) == n_fetch                    # rerun 零呼叫、零取數
    t = page(at)
    assert F8 not in t and CHIP_UNSUCCESSFUL not in t and CLOSE_MARK not in t
    for x in ALL_STATE_SENTENCES:
        assert x not in t, x                                                               # 該態的畫面與說明句都消失
    assert F1 in t                                                                        # 表單與 F1 仍在


def _cell_texts(html: str, key: str):
    m = re.search(rf'<div class="ui2-ll__cell( ui2-ll__cell--missing)?" data-ll-key="{key}" data-ll-missing="(\d)"><span class="ui2-ll__k">([^<]*)</span><span class="ui2-ll__v">([^<]*)</span>', html)
    assert m, key
    return m.group(2), m.group(4)


@pytest.mark.parametrize("scope", ["latest_bar_only", "whole_series"])
def test_state_volume_zero_is_shown_as_a_real_zero_with_the_unit_note_and_no_trade_claims(fw, scope):
    """R23.138 第 4 點：個股量為 0（單日或整段）→ 照實顯示「0」（真 0≠缺值），F6 仍在；不宣稱停牌／無成交／無交易；不換算單位、不補值、不隱藏量欄。
    （v3 §02 的「隱藏全 0 量欄」針對加權指數日 K；個股單日 0 的處置屬決策，**未**在此自行隱藏——待 O／總管判斷。）"""
    rows = _rows()
    for r in (rows if scope == "whole_series" else rows[-1:]):
        r["Trading_Volume"] = 0
    fw.data(rows=rows)
    at = submit(app())
    h = result_html(at)
    assert "ui2-chip--positive" in h
    assert _cell_texts(h, "volume") == ("0", "0")                                          # missing=0（不是缺值）、顯示「0」
    t = page(at)
    assert F6 in t and F8 in t
    for w in ("停牌", "無成交", "無交易", "沒有成交", "沒有交易", "下市"):
        assert w not in t, w
    for unit in ("張", "千股", "萬股", "億"):
        assert unit not in t, unit                                                          # 不換算、不臆測單位
    assert _cell_texts(h, "close")[0] == "0"                                               # 收盤價格格仍是有值


# ════════════════════════════════════════════════════════════════════
# 4. 文案常數與哨兵
# ════════════════════════════════════════════════════════════════════
def test_approved_copy_is_verbatim():
    assert LLR.TEXT_FINMIND_MODE_NOTE == F1 and LLR.TEXT_FINMIND_CREDENTIAL_MISSING == F2 and LLR.TEXT_FINMIND_NO_DATA == F3
    assert LLR.TEXT_FINMIND_REJECTED == F4_REJECTED and LLR.TEXT_FINMIND_REFUSED == F4_REFUSED and LLR.TEXT_FINMIND_INVALID_DATA == F_INVALID
    assert LLR.TEXT_FINMIND_TRANSIENT == F5 and LLR.TEXT_FINMIND_UNAVAILABLE == F_UNAVAILABLE and LLR.TEXT_FINMIND_RESULT_NOTE == F8
    assert LLR.TEXT_FINMIND_QUERY_UNSUCCESSFUL_CHIP == CHIP_UNSUCCESSFUL
    from shared.ui2_contract.stock_research_evidence import LIMITATION_FINMIND_VOLUME_UNIT
    assert LIMITATION_FINMIND_VOLUME_UNIT == F6
    assert LLR.TEXT_FETCHED_AT_TAIPEI_FMT.format(stamp="2026-12-02 10:00") == "抓取時間 2026-12-02 10:00（台北時間）"
    assert LLR.TEXT_FINMIND_NO_DATA_FMT.format(days=400) == F3


def test_removed_superseded_copy_is_gone():
    """被 P 新版取代的舊句不得殘留在 L0（舊 F4「可能是憑證無效或額度已用完…」、舊 F5「暫時無法回應」、舊 F3「查詢區間」）。"""
    src = (ROOT / "shared" / "ui2_contract" / "local_lookup_result.py").read_text(encoding="utf-8")
    for old in ("可能是憑證無效或額度已用完", "資料來源暫時無法回應，請稍後再試。", "此代號在查詢區間的資料", "這不代表沒有交易"):
        assert old not in src, old


def test_the_lookback_mirror_equals_the_l1_default_and_the_l3_window():
    from src.data.stock.stock_latest_ohlcv import DEFAULT_LOOKBACK_DAYS
    assert LLR.FINMIND_LOOKBACK_DAYS == DEFAULT_LOOKBACK_DAYS == svc.FINMIND_LOOKBACK_DAYS


def test_copy_has_no_forbidden_or_engineering_wording():
    for t in (F2, F3, F4_REJECTED, F4_REFUSED, F_INVALID, F5, F_UNAVAILABLE, F8, CHIP_UNSUCCESSFUL):
        for w in NEW_SENTENCE_FORBIDDEN + ("查無此股", "token", "Token", "FINMIND_TOKEN", "http", "日K檔"):
            assert w not in t, (w, t)
        assert hits_in(t) == [] and not [w for w in ENGINEERING_VOCAB if w in t], t
    for t in (F1, F6):
        for w in ("查無此股", "停牌", "無成交", "已驗證", "官方", "保證", "使用者聲明", "自述", "token", "Token", "FINMIND_TOKEN", "http"):
            assert w not in t, (w, t)
        assert hits_in(t) == [] and not [w for w in ENGINEERING_VOCAB if w in t]
    for t in (F2, F3, F4_REJECTED, F4_REFUSED, F_INVALID, F_UNAVAILABLE):
        assert "稍後" not in t and "再試" not in t, t                                        # 只有 transient 可含「請稍後再試」；其餘不給盲重試
    assert F5.count("請稍後再試") == 1 and F5.count("稍後再試") == 1
    assert "這不代表" in F3 and "這不代表" not in F_INVALID and "不代表" not in F4_REJECTED and "不代表" not in F4_REFUSED


def test_sentinel_token_never_appears_anywhere_on_any_state(fw, capsys):
    for name in STATE_NAMES:
        if name == "unavailable":
            continue
        _scenario(fw, name)
        at = submit(app())
        blob = "\n".join([md(at), repr(at.main), repr(session_items(at)), repr(fw.calls)] + [repr(c) for c in fw.calls])
        assert TOKEN not in blob
        at.run(timeout=60)
        assert TOKEN not in "\n".join([md(at), repr(session_items(at))])
        fw.monkeypatch.setenv(TOKEN_ENV, TOKEN)
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


def test_no_forbidden_wording_on_any_state_and_no_engineering_vocab(fw):
    for name in STATE_NAMES:
        if name == "unavailable":
            continue
        _scenario(fw, name)
        at = submit(app())
        t = page(at)
        for w in FORBIDDEN_WORDS:
            assert w not in t, (name, w)                                                    # 含「聲明」「自述」「使用者聲明」「查無」「停牌」「無成交」「下市」「已驗證」「官方」「保證」
        card = " ".join(re.sub(r"<[^>]*>", " ", m.value) for m in at.markdown if (LOCAL_RESULT in m.value or NOTICE in m.value or "data-ui2-finmind-note" in m.value))
        assert [w for w in ENGINEERING_VOCAB if w in card] == [] and hits_in(card) == []
        fw.monkeypatch.setenv(TOKEN_ENV, TOKEN)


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


def test_call_finmind_wraps_every_exception_into_the_unexpected_outcome_without_text(monkeypatch, capsys):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    secret = f"{TOKEN} https://api.example/secret"
    for exc in (RuntimeError(secret), OSError(secret), ValueError(secret), KeyError(secret), Exception(secret)):
        def boom(req, e=exc):
            raise e
        r = target.call_finmind(boom, "0050")
        assert (r.op, r.ok, r.reason_code, r.finmind_outcome, r.vm) == (OP_FINMIND_QUERY, False, REASON_FETCH_TRANSIENT, "fetch_error", None)
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err and "secret" not in out.out + out.err


@pytest.mark.parametrize("bad", [None, "x", 5, object(), LocalLookupResponse(op="list", ok=False, reason_code="not_enabled")])
def test_call_finmind_wrong_return_type_or_op_is_the_unexpected_outcome(monkeypatch, bad):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    r = target.call_finmind(lambda req: bad, "0050")
    assert (r.op, r.ok, r.reason_code, r.finmind_outcome) == (OP_FINMIND_QUERY, False, REASON_FETCH_TRANSIENT, "fetch_error")


def test_call_finmind_returns_the_outcome_carrying_response_untouched(monkeypatch):
    monkeypatch.setattr(target, "_read_proof", lambda: (_proof_ok(), None))
    for outcome in FINMIND_OUTCOMES:
        reason, has_vm = REQ.FINMIND_OUTCOME_SHAPE[outcome]
        vm = _vm_for_missing() if has_vm else None
        resp = LocalLookupResponse(op=OP_FINMIND_QUERY, ok=False, reason_code=reason, vm=vm, finmind_outcome=outcome)
        assert target.call_finmind(lambda req, r=resp: r, "0050") is resp                 # 細分碼經 call_finmind 原樣傳到 L5（不改寫、不看自由字串）


def _vm_for_missing():
    return svc._no_value_vm("0050", "來源")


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


def test_l5_never_references_the_reason_code_constants_that_contain_the_fetch_substring_or_the_old_fallback_code():
    """L5 以細分碼選字：不引用 `REASON_FETCH_*`（也是 `check_adhoc_isolation` 的 `fetch_` 子字串約束）、不引用舊的 `FINMIND_FALLBACK_CODE`／`FINMIND_FAILURE_KIND`。"""
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    idents = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    idents |= {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
    for banned in ("REASON_FETCH_REJECTED", "REASON_FETCH_TRANSIENT", "REASON_CREDENTIAL_MISSING", "FINMIND_FALLBACK_CODE", "FINMIND_FAILURE_KIND"):
        assert banned not in idents, banned
    assert not [i for i in idents if i.startswith("FINMIND_KIND_")]
    assert not [i for i in idents if "fetch_" in i.lower()]


def test_finmind_response_html_reads_the_outcome_and_never_the_reason_code_or_free_text():
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "finmind_response_html")
    body = ast.Module(body=fn.body[1:], type_ignores=[])
    attrs = {n.attr for n in ast.walk(body) if isinstance(n, ast.Attribute)}
    assert "finmind_outcome" in attrs and "reason_code" not in attrs and "notice_text" not in attrs
    names = {n.id for n in ast.walk(body) if isinstance(n, ast.Name)}
    for const in ("FINMIND_OUTCOME_CREDENTIAL_MISSING", "FINMIND_OUTCOME_REFUSED", "FINMIND_OUTCOME_REJECTED", "FINMIND_OUTCOME_TRANSIENT",
                  "FINMIND_OUTCOME_ERROR", "FINMIND_OUTCOME_NO_DATA", "FINMIND_OUTCOME_INVALID_DATA"):
        assert const in names, const                                                         # 七個細分碼各有專屬分支（少一個即紅燈）
    assert not [n for n in ast.walk(body) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in REQ.REASON_CODE_SET]


def test_finmind_notice_state_labels_never_equal_a_reason_code_or_an_outcome_value():
    """畫面上的 `data-ui2-finmind-state` 標籤只是畫面分類：不得等於任何原因碼（`assert_no_reason_codes` 會抓）。"""
    tree = ast.parse(TARGET_PY.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "finmind_response_html")
    labels = {n.value for n in ast.walk(ast.Module(body=fn.body[1:], type_ignores=[])) if isinstance(n, ast.Constant) and isinstance(n.value, str)
              and re.fullmatch(r"[a-z_]+", n.value)}
    assert {"no_credential", "refused", "rejected", "transient", "unexpected", "unavailable", "no_data", "invalid_data"} <= labels | {"no_data", "invalid_data"}
    assert not (labels & REQ.REASON_CODE_SET), labels & REQ.REASON_CODE_SET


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
