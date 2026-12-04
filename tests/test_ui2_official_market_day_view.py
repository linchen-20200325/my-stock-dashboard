"""tests/test_ui2_official_market_day_view.py — 📊「大盤當日資料」區塊（R23.162 客戶核准 O-1a）的 L5／L6 與端到端整合。

真 `app_ui2.py`（AppTest）＋真 shell／view／L3 薄服務／L1 取數＋解析；**取數一律走假 transport**（把 L1 的預設 transport 換成計數的假物件；
production 碼沒有任何測試後門）。⛔ 全離線：autouse 封鎖 socket／requests／（真）transport，測試結束斷言 0 次嘗試。
`st.context.headers` 以真 `StreamlitHeaders` 注入、`server.address` 以 patch 注入（同 `test_ui2_finmind_local_event_lookup.py`）。資料列皆**合成**，不是官方回應。

涵蓋：旗標關（**整塊零輸出**：不畫標題／灰字／CSS／容器，與沒有本區塊的畫面逐元素相同；零呼叫）／旗標開（probe 只過閘門不連網、按鈕才出現）／事件式單次（按下那一輪恰一次 read、其他 rerun 零呼叫、結果消失、不存 session）／
連按與跨 session 的 memo／四態畫面與灰紅分離／區塊位置（核心卡之後、OneBrain 之前）／只在市場頁／沿用既有 CSS class／字樣守衛／L5 邊界（AST）。
"""
from __future__ import annotations

import ast
import json
import re
import socket
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

import src.services.official_market_day_service as svc
from shared.ui2_contract import official_market_day as MD
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET
from src.data.stock import twse_openapi_client as client
from src.ui2.components import html as H
from src.ui2.shell.css import CSS
from src.ui2.views import market as market_view
from tests.test_ui2_m2_lookup_integration import GOOD_HEADERS, _Ctx, _sh, md, session_items
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB, hits_in

ROOT = Path(__file__).resolve().parent.parent
APP_UI2 = ROOT / "app_ui2.py"
MARKET_PY = ROOT / "src" / "ui2" / "views" / "market.py"
SHELL_PY = ROOT / "src" / "ui2" / "shell" / "app.py"
FLAG = "UI2_OFFICIAL_MARKET_DAY"
BLOCK = 'data-ui2-l1="official_market_day"'
RESULT = 'data-ui2-md-result="1"'
BUTTON_KEY = "ui2_market_day_read"
VOLUME_MARK = "987654321"
_TPE = timezone(timedelta(hours=8))


def _taipei_today() -> date:
    return datetime.now(_TPE).date()


def _last_weekday_before_today(extra_days: int = 0) -> date:
    d = _taipei_today() - timedelta(days=1 + extra_days)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def roc(d: date) -> str:
    return f"{d.year - 1911:03d}{d.month:02d}{d.day:02d}"


def row(d: date, taiex="21000.50", chg="-123.45"):
    return {"Date": roc(d), "TradeVolume": VOLUME_MARK, "TradeValue": "55555555555", "Transaction": "1234567", "TAIEX": taiex, "Change": chg}


def ohlc_row(d: date, o="20900.10", h="21100.00", lo="20800.00", c="21000.50"):
    """MI_5MINS_HIST 合成一列（收盤預設與 `row()` 的 TAIEX 一致＝同日收盤對帳通過）。"""
    return {"Date": roc(d), "OpeningIndex": o, "HighestIndex": h, "LowestIndex": lo, "ClosingIndex": c}


class FakeResp:
    def __init__(self, status=200, payload=None):
        chunk = json.dumps(payload).encode("utf-8") if not isinstance(payload, bytes) else payload
        self.status_code = status
        self.headers = {"Content-Type": "application/json", "Content-Length": str(len(chunk))}
        self._chunk = chunk

    def iter_content(self, chunk_size=1):
        yield self._chunk

    def close(self):
        pass


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return f
    for obj, attr in ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket, "create_connection"), (socket, "getaddrinfo"),
                      (requests.sessions.Session, "request")):
        monkeypatch.setattr(obj, attr, _boom(f"{getattr(obj, '__name__', obj)}.{attr}"))
    yield
    assert attempts == [], f"測試期間出現真連網嘗試：{attempts}"


@pytest.fixture
def world(monkeypatch):
    """旗標開、本機證據成立、假 transport（回合成的單日資料）、行程內狀態隔離、spy 記錄每個進入 L3 的請求。"""
    for k in ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV", "UI2_LOOKUP_INPUT", "UI2_DIAG_ENABLE", "UI2_LOCAL_OHLCV_DIR",
              "UI2_LOCAL_FINMIND", "FINMIND_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(FLAG, "1")
    bind = {"v": "127.0.0.1"}
    hdrs = {"v": GOOD_HEADERS}
    real_get_option = st.get_option
    monkeypatch.setattr(st, "context", SimpleNamespace(headers=None), raising=False)
    monkeypatch.setattr(st, "context", _Ctx(_sh(hdrs["v"])), raising=False)
    monkeypatch.setattr(st, "get_option", lambda k: bind["v"] if k == "server.address" else real_get_option(k))
    fetches: list[str] = []
    responses = {"v": FakeResp(payload=[row(_last_weekday_before_today())]), "ohlc": FakeResp(payload=[ohlc_row(_last_weekday_before_today())])}

    def fake_transport(url, *, headers, timeout):
        fetches.append(url)
        return responses["ohlc"] if url == client.URL_MI_5MINS_HIST else responses["v"]

    monkeypatch.setattr(client, "_default_transport", fake_transport)
    monkeypatch.setattr(svc, "_DEFAULT_STATE", svc.MarketDayState())
    client._DEFAULT_COOLDOWN.clear()
    requests_seen: list = []
    real_run = svc.run_official_market_day

    def spy(request, **kw):
        requests_seen.append(request)
        return real_run(request, **kw)

    monkeypatch.setattr(svc, "run_official_market_day", spy)

    def set_headers(pairs):
        monkeypatch.setattr(st, "context", _Ctx(_sh(pairs)), raising=False)

    ns = SimpleNamespace(fetches=fetches, responses=responses, requests=requests_seen, monkeypatch=monkeypatch, bind=bind,
                         set_headers=set_headers,
                         reads=lambda: [r for r in requests_seen if r.op == "read"], probes=lambda: [r for r in requests_seen if r.op == "probe"])
    yield ns
    client._DEFAULT_COOLDOWN.clear()


def app(*, feed="real", page=P4_MARKET) -> AppTest:
    at = AppTest.from_file(str(APP_UI2), default_timeout=60)
    at.session_state["ui2_feed"] = feed
    at.session_state["ui2_page"] = page
    at.session_state["ui2_scenario"] = "loaded"
    at.run(timeout=60)
    assert not at.exception, at.exception
    return at


def block_html(at: AppTest) -> str:
    chunks = [m.value for m in at.markdown if BLOCK in m.value or RESULT in m.value]
    assert len(chunks) <= 2, chunks           # 標題（錨點）一塊＋（按下那一輪）結果一塊
    return "\n".join(chunks)


def note_html(at: AppTest) -> str:
    """本區塊「按下後 read 被拒」那一輪補畫的灰字（單獨一塊 markdown，沒有區塊錨點）。"""
    return "\n".join(m.value for m in at.markdown if 'data-ui2-md="unavailable"' in m.value)


def visible(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def click(at: AppTest) -> AppTest:
    at.button(key=BUTTON_KEY).click().run(timeout=60)
    assert not at.exception, at.exception
    return at


def full_text(at: AppTest) -> str:
    return visible(md(at))


# ═════════════════════ 1. 旗標關 ═════════════════════
def _flat(node):
    for c in node.children.values():
        yield c
        if hasattr(c, "children"):
            yield from _flat(c)


def snapshot(at: AppTest) -> list:
    """整頁元素快照（型別＋完整 proto）；用來證明「旗標關＝與沒有本區塊的畫面逐元素相同」。"""
    return [(c.type, str(getattr(c, "proto", ""))) for c in _flat(at.main)]


class TestFakeAxisZeroBlock:
    """（整合 main #1308 R23.177 No-Fake 後改寫為**負控**，未刪除）原 R23.169 1 釘的是「FAKE 軸零新增輸出」；R23.177 起產品**沒有 FAKE 軸**
    （殼層只有 Real 一條路徑、入口把任何殘留 `ui2_feed` 正規化為 Real），所以「FAKE 軸不出現本區塊」已無對象可測。
    依 #1308 對同類舊測試的處置（反轉為負控而非刪除），本類改釘：**任何 FAKE 殘留（session 值、查詢參數）都不能讓本區塊進入非 Real 畫面，
    也不能讓它消失或改變行為**——旗標開時，殘留 fake 的畫面與純 Real 逐元素相同、取數仍只在按下那一輪、畫面不帶任何 FAKE 字樣。"""

    FAKE_MARKS = ("示意資料（FAKE）", "非真實行情、持股或建議", "FAKE", "示意", "FAKE-0001", "合成")

    @pytest.mark.parametrize("preset", ["fake", "FAKE", "", None])
    def test_residual_fake_session_value_still_renders_the_real_block_with_zero_fetch_and_no_fake_text(self, world, preset):
        at = app(feed=preset)
        assert at.session_state["ui2_feed"] == "real"                          # 入口正規化（#1308）
        assert [b for b in at.button if b.key == BUTTON_KEY]                   # 本區塊照常（Real 唯一路徑）
        page = md(at)
        assert BLOCK in page and RESULT not in page
        for bad in self.FAKE_MARKS:
            assert bad not in page, bad
        assert world.fetches == [] and world.reads() == []                     # 未按鈕＝零取數（只有探針）

    def test_residual_fake_session_is_element_for_element_identical_to_the_real_entry(self, world):
        fake_left = snapshot(app(feed="fake"))
        real = snapshot(app(feed="real"))
        assert fake_left == real and len(real) > 5
        assert world.fetches == []

    @pytest.mark.parametrize("query", [{"ui2_dev": "1"}, {"feed": "fake"}, {"ui2_feed": "fake", "ui2_scenario": "loaded"}],
                             ids=lambda q: "&".join(f"{k}={v}" for k, v in q.items()))
    def test_fake_query_params_do_not_change_the_block(self, world, query):
        at = AppTest.from_file(str(APP_UI2), default_timeout=60)
        for k, v in query.items():
            at.query_params[k] = v
        at.session_state["ui2_page"] = P4_MARKET
        at.run(timeout=60)
        assert not at.exception, at.exception
        assert [b for b in at.button if b.key == BUTTON_KEY]
        assert snapshot(at) == snapshot(app(feed="real"))
        assert world.fetches == []

    def test_switching_the_session_value_to_fake_mid_session_neither_removes_the_block_nor_fetches(self, world):
        at = app(feed="real")
        assert [b for b in at.button if b.key == BUTTON_KEY]
        at.session_state["ui2_feed"] = "fake"
        at.run(timeout=60)
        assert not at.exception, at.exception
        assert at.session_state["ui2_feed"] == "real"
        assert [b for b in at.button if b.key == BUTTON_KEY] and BLOCK in md(at)
        assert world.fetches == []

    def test_the_shell_dispatch_for_the_block_does_not_depend_on_any_feed_or_axis_value(self):
        """殼層派發條件只看「市場頁＋已注入」，不讀 `ui2_feed`／`real`／`is_fake`（No-Fake 下不得重新引入軸分支）。"""
        tree = ast.parse(SHELL_PY.read_text(encoding="utf-8"))
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
        conds = [ast.unparse(n.test) for n in ast.walk(fn) if isinstance(n, ast.If) and "market_day" in ast.unparse(n.test)]
        assert conds == ["page == P4_MARKET and market_day is not None"], conds


class TestFlagOff:
    """R23.167／R23.163 裁示：旗標關（`market_day is None`）＝整塊**零輸出**——不畫標題、不畫灰字、不加 CSS／markdown／容器；
    市場頁與沒有本區塊時逐元素相同。（取代先前「旗標關也畫標題＋灰字」的做法。）"""

    def test_default_world_renders_nothing_for_this_block_and_never_calls_anything(self, world, monkeypatch):
        monkeypatch.delenv(FLAG)
        at = app()
        page = md(at)
        for mark in (BLOCK, RESULT, MD.TEXT_BLOCK_TITLE, MD.TEXT_UNAVAILABLE, "大盤當日資料", "gate_closed", "official_market_day", "讀取一次大盤資料"):
            assert mark not in page, mark
        assert not [b for b in at.button if b.key == BUTTON_KEY]
        assert "ui2_market_day_box" not in repr([str(getattr(c, "proto", "")) for c in _flat(at.main)])         # 連容器（st.container key）都不建
        assert world.requests == [] and world.fetches == []                    # 旗標關：注入的 callable 是 None → 零呼叫、零取數

    def test_default_market_page_is_element_for_element_identical_to_a_page_without_the_block(self, world, monkeypatch):
        """基準＝把本區塊的渲染函式換成空操作（等同沒有這段程式）。旗標關的真畫面必須與基準逐元素（型別＋完整 proto）相同。"""
        monkeypatch.delenv(FLAG)
        real = snapshot(app())
        monkeypatch.setattr(market_view, "render_official_market_day", lambda market_day: None)
        baseline = snapshot(app())
        assert real == baseline and len(real) > 5

    def test_the_view_makes_zero_streamlit_calls_when_nothing_is_injected(self, monkeypatch):
        from unittest.mock import MagicMock
        spy = MagicMock()
        monkeypatch.setattr(market_view, "st", spy)
        monkeypatch.setattr(market_view, "_md", spy)
        assert market_view.render_official_market_day(None) is None
        assert spy.mock_calls == []

    def test_no_css_or_markdown_is_added_by_the_shell_when_nothing_is_injected(self, world, monkeypatch):
        monkeypatch.delenv(FLAG)
        at = app()
        css_blocks = [m.value for m in at.markdown if "<style" in m.value]
        assert len(css_blocks) == 1                                              # 殼層只注入既有那一份 CSS；本區塊不另外加
        assert "official_market_day" not in css_blocks[0] and "ui2-md" not in css_blocks[0]

    @pytest.mark.parametrize("value", ["0", "", "true", " 1", "yes", "TRUE", "1 "])
    def test_only_the_exact_value_1_turns_the_flag_on(self, world, monkeypatch, value):
        monkeypatch.setenv(FLAG, value)
        at = app()
        assert not [b for b in at.button if b.key == BUTTON_KEY]
        assert world.requests == [] and world.fetches == []

    def test_other_local_flags_do_not_turn_it_on(self, world, monkeypatch):
        monkeypatch.delenv(FLAG)
        for k in ("UI2_LOCAL_FINMIND", "UI2_LOCAL_OHLCV_DIR"):
            monkeypatch.setenv(k, "1" if k == "UI2_LOCAL_FINMIND" else "/tmp/x")
        at = app()
        assert not [b for b in at.button if b.key == BUTTON_KEY] and world.fetches == []

    def test_the_old_flags_are_not_turned_on_by_this_flag(self, world):
        at = app(page=P4_TARGET)
        assert not [t for t in at.text_input if t.key == "ui2_lookup_text"]       # 查一檔輸入仍是旗標關畫面
        assert world.fetches == []


# ═════════════════════ 2. 旗標開：probe／按鈕／事件式單次 ═════════════════════
class TestFlagOnEventDriven:
    def test_first_render_probes_but_never_reads_or_fetches(self, world):
        at = app()
        assert [r.op for r in world.requests] == ["probe"] * len(world.requests) and world.requests
        assert world.reads() == [] and world.fetches == []
        btn = at.button(key=BUTTON_KEY)
        assert btn.label == "讀取一次大盤資料"
        html = block_html(at)
        assert MD.TEXT_BLOCK_TITLE in html and MD.TEXT_UNAVAILABLE not in html
        assert "更新" not in btn.label

    def test_click_reads_exactly_once_and_shows_official_raw_values(self, world):
        at = click(app())
        assert len(world.reads()) == 1 and len(world.fetches) == 2 and world.fetches == [client.URL_FMTQIK, client.URL_MI_5MINS_HIST]
        html = block_html(at)
        text = visible(html)
        d = _last_weekday_before_today()
        assert "收盤指數 21,000.50 點" in text
        assert "漲跌點數 -123.45 點 （官方原值）" in text or "漲跌點數 -123.45 點（官方原值）" in text.replace(" （", "（")
        assert f"資料日 {d.isoformat()}" in text and "抓取時間 " in text and "（台北時間）" in text
        assert MD.source_credit(d.isoformat()) in text        # 顯名全文（兩個網址是可見純文字）
        assert MD.TEXT_SCOPE_NOTE in text
        assert 'data-ui2-md-state="ok"' in html
        assert VOLUME_MARK not in full_text(at) and "55,555,555,555" not in full_text(at)

    def test_as_of_and_fetched_at_are_two_separate_rows(self, world):
        """R23.169 5：資料日與抓取時間各自獨立一列（ui2-row）；用語是「抓取時間」，⛔「取得時間」。"""
        html = block_html(click(app()))
        d = _last_weekday_before_today()
        rows = {m.group(1): m.group(0) for m in re.finditer(r'<div class="ui2-row" data-ui2-md-field="([a-z_]+)">.*?</div></div>', html)}
        assert {"as_of", "fetched_at"} <= set(rows) and rows["as_of"] != rows["fetched_at"]
        assert visible(rows["as_of"]) == f"資料日 {d.isoformat()}"
        assert visible(rows["fetched_at"]).startswith("抓取時間 ") and "資料日" not in visible(rows["fetched_at"])
        assert "取得時間" not in visible(html)
        assert html.index('data-ui2-md-field="as_of"') < html.index('data-ui2-md-field="fetched_at"') < html.index('data-ui2-md-field="source"')

    def test_the_two_approved_urls_are_visible_plain_text_and_no_html_link_is_emitted(self, world):
        """DEC-146／`tests/test_ui2_drawer_js_guard.py`：New UI2 **不寫 raw `<a>`／href**——兩個核准網址以**可見純文字**呈現（G c7361867957：可點為建議、非阻斷）。
        若日後要讓它可點，須先由客戶／總管裁示並**明確**修改該守衛的白名單（本檔不自行放寬守衛）。"""
        html = block_html(click(app()))
        assert "<a " not in html and "href" not in html and "javascript:" not in html
        text = visible(html)
        assert MD.URL_DATASET in text and MD.URL_LICENSE in text

    def test_credit_card_text_has_every_g_component_and_no_year_version_or_engineering_id(self, world):
        text = visible(re.sub(r"</?a[^>]*>", "", block_html(click(app()))))
        for comp in ("金融監督管理委員會證券期貨局", "集中市場每日市場成交資訊", "臺灣證券交易所", "資料集 11672", MD.URL_DATASET, "OGDL 第1版", MD.URL_LICENSE):
            assert comp in text, comp
        for bad in ("FMTQIK", "OpenAPI", "即時", "最新", "更新", "未載釋出", "年版"):
            assert bad not in text.replace(MD.TEXT_SCOPE_NOTE, ""), bad
        years = set(re.findall(r"\b(20[0-9]{2})\b", text))
        assert years <= {_last_weekday_before_today().isoformat()[:4], _taipei_today().isoformat()[:4]}          # 只可能是資料日／抓取時間的年份

    def test_the_result_disappears_on_the_next_interaction_and_nothing_is_read_again(self, world):
        at = click(app())
        assert "收盤指數" in full_text(at)
        at.run(timeout=60)                                               # 任何下一次 rerun
        assert "收盤指數" not in full_text(at) and "21,000.50" not in full_text(at)
        assert len(world.reads()) == 1 and len(world.fetches) == 2       # 沒有自動重讀（2＝點按那一輪的 FMTQIK＋開高低收）
        at.radio(key="ui2_page").set_value(P4_HOLD).run(timeout=60)
        at.radio(key="ui2_page").set_value(P4_MARKET).run(timeout=60)
        assert "收盤指數" not in full_text(at)
        assert len(world.reads()) == 1 and len(world.fetches) == 2
        assert at.button(key=BUTTON_KEY).label == "讀取一次大盤資料"          # 回來後仍是按鈕，等使用者明示

    def test_clicking_again_is_a_read_request_but_the_memo_prevents_a_second_fetch(self, world):
        at = click(app())
        click(at)
        click(at)
        assert len(world.reads()) == 3 and len(world.fetches) == 2
        assert "收盤指數 21,000.50 點" in full_text(at)

    def test_two_independent_sessions_share_the_process_memo(self, world):
        a = click(app())
        b = click(app())
        assert len(world.fetches) == 2
        assert "收盤指數 21,000.50 點" in full_text(a) and "收盤指數 21,000.50 點" in full_text(b)

    def test_nothing_is_stored_in_session_state_cache_or_files(self, world, tmp_path, monkeypatch):
        at = click(app())
        items = session_items(at)
        blob = repr({k: v for k, v in items.items()})
        for mark in ("21,000.50", "21000.5", "-123.45", "官方", VOLUME_MARK, "OfficialMarketDayVM"):
            assert mark not in blob, mark
        assert all(k.startswith("ui2_") for k in items if not k.startswith("$$")), sorted(items)
        assert not (ROOT / "data_cache").joinpath("official_market_day").exists()

    def test_probe_runs_only_on_the_market_page(self, world):
        at = app(page=P4_HOLD)
        for p in (P4_TARGET, P4_ME, P4_DATA):
            at.radio(key="ui2_page").set_value(p).run(timeout=60)
            assert BLOCK not in md(at)
        assert world.requests == [] and world.fetches == []

    def test_block_sits_after_the_core_cards_and_before_onebrain(self, world):
        at = app()
        chunks = [m.value for m in at.markdown]
        i_cards = max(i for i, c in enumerate(chunks) if 'class="ui2-grid"' in c)
        i_block = next(i for i, c in enumerate(chunks) if BLOCK in c)
        i_one = next(i for i, c in enumerate(chunks) if 'data-ui2-l1="onebrain"' in c)
        assert i_cards < i_block < i_one
        assert sum(BLOCK in c for c in chunks) == 1
        # 不在 OneBrain 槽內
        assert BLOCK not in chunks[i_one] and "OneBrain" not in chunks[i_block]

    def test_works_with_the_real_data_preview_default_feed_too(self, world):
        at = AppTest.from_file(str(APP_UI2), default_timeout=60).run(timeout=60)     # 預設 Real-data Preview（D2=A）
        assert not at.exception
        assert at.button(key=BUTTON_KEY).label == "讀取一次大盤資料"
        click(at)
        assert "收盤指數 21,000.50 點" in full_text(at)
        assert len(world.fetches) == 2

    def test_the_existing_twii_card_and_the_kbar_are_untouched_by_the_click(self, world):
        at = app()
        other = lambda m: BLOCK not in m.value and RESULT not in m.value      # noqa: E731
        before = [m.value for m in at.markdown if other(m)]
        click(at)
        after = [m.value for m in at.markdown if other(m)]
        assert before == after                                                 # 既有台股卡／日 K／其他區塊逐字不變（不與舊卡算差值）


# ═════════════════════ 3. 閘門不成立（旗標開但環境不隔離）═════════════════════
class TestGateClosedWithFlagOn:
    def _assert_closed(self, world, at):
        html = block_html(at)
        assert MD.TEXT_UNAVAILABLE in html and 'data-ui2-md-state="gate_closed"' in html
        assert not [b for b in at.button if b.key == BUTTON_KEY]
        assert world.reads() == [] and world.fetches == []
        assert "ui2-chip" not in html
        page = md(at)
        for code in MD.GATE_REASON_CODES:
            assert code not in page, code                                         # 不洩漏原因碼

    def test_bind_not_loopback(self, world):
        world.bind["v"] = "0.0.0.0"
        self._assert_closed(world, app())

    def test_no_headers(self, world):
        world.monkeypatch.setattr(st, "context", SimpleNamespace(), raising=False)
        self._assert_closed(world, app())

    def test_non_loopback_host(self, world):
        world.set_headers([("Host", "my-app.streamlit.app"), ("Accept", "*/*")])
        self._assert_closed(world, app())

    def test_proxy_headers(self, world):
        world.set_headers([("Host", "localhost:8501"), ("X-Forwarded-For", "1.2.3.4")])
        self._assert_closed(world, app())

    @pytest.mark.parametrize("marker", ["STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"])
    def test_hosted_markers(self, world, monkeypatch, marker):
        monkeypatch.setenv(marker, "cloud")
        self._assert_closed(world, app())

    def test_headers_vanish_between_probe_and_click_falls_back_to_the_grey_sentence(self, world):
        at = app()
        assert at.button(key=BUTTON_KEY)
        world.set_headers([])                                                       # 按下時證據已不成立
        click(at)
        assert MD.TEXT_UNAVAILABLE in block_html(at)
        assert world.fetches == []


class TestReadTimeGateNotSatisfiedAfterPress:
    """R23.172 O 缺口 (c)：probe 通過、按下按鈕後 read 當下閘門不成立（**非 rerun 的 probe 失敗路徑**：同一輪內 read 回 `ok=False`）→ 同一句灰字、
    按鈕仍在、沒有紅色、沒有原因碼、沒有取數。（與「headers 消失＝下一輪 probe 就失敗」不同路徑。）"""

    @pytest.mark.parametrize("reason", sorted(MD.GATE_REASON_CODES))
    def test_read_refused_with_each_gate_reason_shows_the_grey_sentence_only(self, world, reason):
        real = svc.run_official_market_day

        def flips(request, **kw):
            if request.op == "read":
                return MD.MarketDayResponse(op="read", ok=False, reason_code=reason)
            return real(request, **kw)
        world.monkeypatch.setattr(svc, "run_official_market_day", flips)
        at = app()
        assert at.button(key=BUTTON_KEY)                                               # probe 通過：按鈕在
        click(at)
        note = note_html(at)
        assert MD.TEXT_UNAVAILABLE in note and note.count('data-ui2-md="unavailable"') == 1      # 固定一句灰字（單獨補畫的一塊）
        assert RESULT not in md(at) and "ui2-chip" not in note                         # 沒有結果卡、沒有 chip（⛔ 紅色「讀取失敗」）
        assert "讀取失敗" not in md(at) and reason not in md(at)                       # 不洩漏原因碼
        assert world.fetches == []
        assert at.button(key=BUTTON_KEY)                                               # 按鈕仍在（可再按）

    def test_control_when_the_read_succeeds_the_result_card_replaces_the_sentence(self, world):
        at = click(app())
        assert RESULT in block_html(at) and note_html(at) == ""


def _color_hits(html: str) -> list[str]:
    """灰字區塊裡**任何**顏色／紅色指示（inline style、顏色屬性、danger／紅色 class、常見紅色字面）。回傳命中清單；空＝灰。"""
    h = html.lower()
    hits = [n for n in ("style=", "color", "danger", "ui2-chip--danger", "red", "#f00", "#ff0000", "rgb(", "bgcolor", "<font")
            if n in h]
    return hits


class TestGreyTextCarriesNoRedStyling:
    """R23.172 O 缺口 (b)：本區塊的灰字（閘門關一句、標題、尚未按、缺值／無法判定）**行為層**不得帶任何紅色指示。
    先證明檢查器本身抓得到（負向對照），再對真輸出套用——把灰字改成 `style="color:red"` ＝紅。"""

    @pytest.mark.parametrize("bad", [
        '<div class="ui2-row__detail" style="color:red">功能目前無法使用</div>',
        "<div style='color: red'>x</div>", '<div style="COLOR:#F00">x</div>', '<div style="color:#ff0000">x</div>',
        '<span class="ui2-chip--danger">x</span>', '<div class="x" style="color:rgb(255,0,0)">x</div>', '<font color="red">x</font>',
    ])
    def test_the_checker_catches_red_styling(self, bad):
        assert _color_hits(bad), bad

    def test_the_checker_passes_the_plain_grey_sentence(self):
        assert _color_hits('<div class="ui2-row__detail" data-ui2-md="unavailable">功能目前無法使用</div>') == []

    def test_each_grey_component_is_free_of_color_hints(self):
        for html in (H.official_market_day_unavailable_note_html(), H.official_market_day_unavailable_html(), H.official_market_day_title_html(),
                     H.official_market_day_head_html(), H.official_market_day_vm_html(MD.OfficialMarketDayVM(state=FieldState.MISSING)),
                     H.official_market_day_vm_html(MD.OfficialMarketDayVM(state=JudgementState.UNDETERMINABLE))):
            assert _color_hits(html) == [], (html, _color_hits(html))

    def test_the_failure_chip_is_the_only_place_a_danger_tone_may_appear(self):
        red = H.official_market_day_vm_html(MD.OfficialMarketDayVM(state=FieldState.UNAVAILABLE))
        assert "danger" in red.lower()                                                # 對照：真出錯才紅

    def test_gate_closed_screen_is_grey_in_the_real_app(self, world):
        world.bind["v"] = "0.0.0.0"
        html = block_html(app())
        assert MD.TEXT_UNAVAILABLE in html and _color_hits(html) == [], _color_hits(html)

    def test_before_press_and_non_error_results_are_grey_in_the_real_app(self, world):
        at = app()
        assert _color_hits(block_html(at)) == []                                       # 尚未按
        world.responses["v"] = FakeResp(payload=[])                                    # 官方回空：缺值（灰）
        html = block_html(click(at))
        assert RESULT in html and _color_hits(html) == [], _color_hits(html)

    def test_read_time_refusal_screen_is_grey(self, world):
        real = svc.run_official_market_day
        world.monkeypatch.setattr(svc, "run_official_market_day", lambda request, **kw: (
            MD.MarketDayResponse(op="read", ok=False, reason_code=MD.REASON_HOSTED_RUNTIME) if request.op == "read" else real(request, **kw)))
        note = note_html(click(app()))
        assert MD.TEXT_UNAVAILABLE in note and _color_hits(note) == [], _color_hits(note)


# ═════════════════════ 4. 四態畫面與灰紅分離 ═════════════════════
class TestStates:
    def test_ok_has_no_chip_and_no_red(self, world):
        html = block_html(click(app()))
        assert "ui2-chip--danger" not in html and "ui2-chip--warning" not in html

    def test_missing_is_grey_with_no_number(self, world):
        world.responses["v"] = FakeResp(payload=[])
        html = block_html(click(app()))
        assert "⬜ 資料未備" in html and "ui2-chip--neutral" in html and "ui2-chip--danger" not in html
        assert "點" not in visible(html).replace("大盤當日資料（證交所開放資料，僅本機單次讀取）", "")
        assert not re.search(r"\d", visible(html).replace(MD.TEXT_BLOCK_TITLE, ""))

    def test_failed_is_the_only_red(self, world):
        world.responses["v"] = FakeResp(status=503)
        html = block_html(click(app()))
        assert "讀取失敗" in html and "ui2-chip--danger" in html
        assert not re.search(r"\d", visible(html).replace(MD.TEXT_BLOCK_TITLE, ""))

    @pytest.mark.parametrize("status", [403, 429])
    def test_403_429_are_red_and_not_retried_or_downgraded(self, world, status):
        world.responses["v"] = FakeResp(status=status)
        at = click(app())
        click(at)
        click(at)
        assert "讀取失敗" in block_html(at)
        assert world.fetches == [client.URL_FMTQIK]                                 # 一次；沒有重試、沒有降級

    def test_invalid_is_grey_undeterminable(self, world):
        world.responses["v"] = FakeResp(payload=b"not json")
        html = block_html(click(app()))
        assert "⬜ 無法判定" in html and "ui2-chip--danger" not in html and "ui2-chip--neutral" in html
        assert not re.search(r"\d", visible(html).replace(MD.TEXT_BLOCK_TITLE, ""))

    def test_stale_data_date_still_shows_the_values_with_the_existing_stale_marker(self, world):
        d = _last_weekday_before_today(extra_days=40)
        world.responses["v"] = FakeResp(payload=[row(d)])
        html = block_html(click(app()))
        assert "21,000.50" in html and "⚠ 過期" in html and "ui2-chip--warning" in html and 'data-ui2-md-state="stale"' in html
        assert f"資料日 {d.isoformat()}" in visible(html)

    def test_positive_and_negative_change_are_both_shown_verbatim_without_color_or_arrow(self, world):
        for chg, shown in (("-88.5", "-88.50"), ("+88.5", "88.50"), ("0", "0.00")):
            world.responses["v"] = FakeResp(payload=[row(_last_weekday_before_today(), chg=chg)])
            world.monkeypatch.setattr(svc, "_DEFAULT_STATE", svc.MarketDayState())
            client._DEFAULT_COOLDOWN.clear()
            html = block_html(click(app()))
            assert f">{shown} 點<" in html
            for bad in ("▲", "▼", "↑", "↓", "漲", "跌之", "color:", "style="):
                assert bad not in html.replace("漲跌點數", ""), bad

    def test_only_one_row_is_ever_shown_even_if_the_response_has_many(self, world):
        d = _last_weekday_before_today()
        days = [d - timedelta(days=k) for k in range(8, -1, -1)]
        days = [x for x in days if x.weekday() < 5]
        world.responses["v"] = FakeResp(payload=[row(x, taiex=f"{20000 + i}.00") for i, x in enumerate(days)])
        text = visible(block_html(click(app())))
        assert text.count("收盤指數") == 1 and text.count("漲跌點數") == 1
        assert text.count(f"資料日 {days[-1].isoformat()}") == 2                 # 「資料日」列一次＋顯名格式內的資料日一次，都是同一天
        for x in days[:-1]:
            assert f"資料日 {x.isoformat()}" not in text

    def test_unexpected_exception_from_the_callable_is_a_fixed_red_failure_without_leaks(self, world, monkeypatch):
        marker = "EXC-LEAK-MARKER-31"

        def boom(request, **kw):
            if request.op == "probe":
                return MD.MarketDayResponse(op="probe", ok=True)
            raise RuntimeError(marker)
        monkeypatch.setattr(svc, "run_official_market_day", boom)
        at = click(app())
        html = md(at)
        assert "讀取失敗" in html and marker not in html and "RuntimeError" not in html

    def test_wrong_response_type_or_op_fails_closed(self, world, monkeypatch):
        monkeypatch.setattr(svc, "run_official_market_day",
                            lambda request, **kw: MD.MarketDayResponse(op="probe", ok=True) if request.op == "probe" else {"ok": True})
        at = click(app())
        assert "讀取失敗" in md(at)


class TestProbeStageFailClosed:
    """非作者 QA Q20／Q21：probe 階段的任何非預期（例外、op 不符）都必須 fail-closed——不畫按鈕、不 read、不顯示「閘門通過」。"""

    def _closed(self, world, at):
        html = block_html(at)
        assert MD.TEXT_UNAVAILABLE in html and 'data-ui2-md-state="gate_closed"' in html
        assert not [b for b in at.button if b.key == BUTTON_KEY]                       # 不畫按鈕
        assert world.fetches == []                                                      # 沒有取數
        assert 'data-ui2-md-state="ready"' not in md(at) and RESULT not in md(at)       # 沒有「閘門通過」的畫面、沒有結果
        assert "ui2-chip--danger" not in html                                           # 閘門關＝灰字，不是紅

    def test_q20_callable_raises_during_probe(self, world, monkeypatch):
        marker = "PROBE-EXC-LEAK-77"
        seen: list[str] = []

        def boom(request, **kw):
            seen.append(request.op)
            raise RuntimeError(marker)
        monkeypatch.setattr(svc, "run_official_market_day", boom)
        at = app()
        self._closed(world, at)
        assert seen and set(seen) == {"probe"}                                          # 只到 probe，從未 read
        assert marker not in md(at) and "RuntimeError" not in md(at)

    @pytest.mark.parametrize("exc", [ValueError("x"), TypeError("x"), KeyError("x"), OSError("x"), TimeoutError("x")])
    def test_q20_any_exception_class_is_fail_closed(self, world, monkeypatch, exc):
        def boom(request, **kw):
            raise exc
        monkeypatch.setattr(svc, "run_official_market_day", boom)
        self._closed(world, app())

    def test_q20_call_market_day_returns_a_gate_failure_for_a_probe_exception(self, monkeypatch):
        monkeypatch.setattr(st, "context", _Ctx(_sh(GOOD_HEADERS)), raising=False)
        monkeypatch.setattr(st, "get_option", lambda k: "127.0.0.1")

        def boom(request):
            raise RuntimeError("x")
        r = market_view.call_market_day(boom, MD.OP_PROBE)
        assert r.op == MD.OP_PROBE and r.ok is False and r.reason_code == MD.REASON_BAD_REQUEST and r.vm is None

    def test_q21_probe_answered_with_a_read_response_is_fail_closed(self, world, monkeypatch):
        good_vm = MD.OfficialMarketDayVM(state=FieldState.MISSING)
        monkeypatch.setattr(svc, "run_official_market_day", lambda request, **kw: MD.MarketDayResponse(op="read", ok=True, vm=good_vm))
        self._closed(world, app())

    def test_q21_read_answered_with_a_probe_response_is_fail_closed(self, world, monkeypatch):
        calls: list[str] = []

        def mismatched(request, **kw):
            calls.append(request.op)
            return MD.MarketDayResponse(op="probe", ok=True)                            # probe 一律對；read 卻回 probe 型回應
        monkeypatch.setattr(svc, "run_official_market_day", mismatched)
        at = app()
        assert at.button(key=BUTTON_KEY).label == "讀取一次大盤資料"
        click(at)
        assert calls.count("read") == 1
        html = md(at)
        assert MD.TEXT_UNAVAILABLE in html or "讀取失敗" in html                        # 固定失敗畫面之一；不得是「成功」
        assert 'data-ui2-md-state="ok"' not in html and "21,000.50" not in html

    def test_q21_call_market_day_rejects_each_op_mismatch(self, monkeypatch):
        monkeypatch.setattr(st, "context", _Ctx(_sh(GOOD_HEADERS)), raising=False)
        monkeypatch.setattr(st, "get_option", lambda k: "127.0.0.1")
        vm = MD.OfficialMarketDayVM(state=FieldState.MISSING)
        as_read = lambda request: MD.MarketDayResponse(op="read", ok=True, vm=vm)       # noqa: E731
        as_probe = lambda request: MD.MarketDayResponse(op="probe", ok=True)            # noqa: E731
        r = market_view.call_market_day(as_read, MD.OP_PROBE)                            # probe 請求拿到 read 回應
        assert r.op == MD.OP_PROBE and r.ok is False and r.vm is None
        r = market_view.call_market_day(as_probe, MD.OP_READ)                            # read 請求拿到 probe 回應
        assert r.op == MD.OP_READ and r.ok is True and r.vm is not None and r.vm.state is FieldState.UNAVAILABLE   # 固定紅色失敗，不是成功
        assert not r.vm.has_value
        # 對照：op 相符時原樣放行
        assert market_view.call_market_day(as_read, MD.OP_READ).vm == vm
        assert market_view.call_market_day(as_probe, MD.OP_PROBE).ok is True


# ═════════════════════ 5. 版面與字樣 ═════════════════════
def _css_classes() -> set[str]:
    from src.ui2.shell.css import CSS as MAIN_CSS
    return set(re.findall(r"\.([A-Za-z][\w-]*)", MAIN_CSS))


class TestPresentationRules:
    def test_only_existing_css_classes_are_used(self, world):
        defined = _css_classes()
        htmls = [H.official_market_day_unavailable_html(), H.official_market_day_title_html(), H.official_market_day_head_html()]
        for state in (FieldState.MISSING, FieldState.UNAVAILABLE, JudgementState.UNDETERMINABLE):
            htmls.append(H.official_market_day_vm_html(MD.OfficialMarketDayVM(state=state)))
        ok = MD.OfficialMarketDayVM(state=FieldState.OK, close_text="1.00", change_text="-1.00", as_of="2026-12-01",
                                    fetched_at_text="抓取時間 2026-12-02 22:00（台北時間）", source_text=MD.source_credit("2026-12-01"))
        htmls += [H.official_market_day_vm_html(ok), H.official_market_day_vm_html(
            MD.OfficialMarketDayVM(state=FieldState.STALE, close_text="1.00", change_text="1.00", as_of="2026-12-01",
                                   fetched_at_text="抓取時間 2026-12-02 22:00（台北時間）", source_text=MD.source_credit("2026-12-01"), stale_days=9))]
        used = set()
        for h in htmls:
            for m in re.finditer(r'class="([^"]+)"', h):
                used |= set(m.group(1).split())
        assert used and used <= defined, sorted(used - defined)

    def test_no_new_css_in_the_shell_for_this_block(self):
        src = SHELL_PY.read_text(encoding="utf-8")
        assert "official_market_day" not in CSS and "ui2-md" not in CSS and "ui2-md" not in src

    def test_every_visible_state_has_no_forbidden_word(self, world):
        texts = []
        for resp in (FakeResp(payload=[row(_last_weekday_before_today())]), FakeResp(payload=[]), FakeResp(status=503), FakeResp(payload=b"x"),
                     FakeResp(payload=[row(_last_weekday_before_today(extra_days=40))])):
            world.responses["v"] = resp
            world.monkeypatch.setattr(svc, "_DEFAULT_STATE", svc.MarketDayState())
            client._DEFAULT_COOLDOWN.clear()
            texts.append(visible(block_html(click(app()))))
        texts.append(visible(H.official_market_day_unavailable_html()))
        for t in texts:
            for bad in ("即時", "最新", "已更新", "正常", "建議", "買", "賣"):
                assert bad not in t, (bad, t)
            rest = t.replace(MD.TEXT_SCOPE_NOTE, "")
            for bad in ("成交量", "成交金額", "成交筆數", "成交股數"):
                assert bad not in rest, (bad, t)
            assert hits_in(t) == [], hits_in(t)
            for w in ENGINEERING_VOCAB:
                assert w not in t, w

    def test_the_approved_scope_sentence_is_present_on_every_value_state(self, world):
        assert MD.TEXT_SCOPE_NOTE in full_text(click(app()))

    def test_html_escapes_everything(self):
        evil = MD.OfficialMarketDayVM(state=FieldState.OK, close_text="<b>1</b>", change_text="<i>2</i>", as_of="2026-12-01",
                                      fetched_at_text="抓取時間 <script>x</script>", source_text=MD.source_credit("2026-12-01"))
        out = H.official_market_day_vm_html(evil)
        assert "<b>" not in out and "<i>" not in out and "<script>" not in out and "&lt;script&gt;" in out

    def test_title_is_a_level_2_heading_in_every_state(self):
        assert 'role="heading" aria-level="2"' in H.official_market_day_title_html()
        assert 'role="heading" aria-level="2"' in H.official_market_day_unavailable_html()
        assert 'role="heading" aria-level="2"' in H.official_market_day_head_html()


# ═════════════════════ 6. L5／L6 邊界（AST）═════════════════════
def _tree(path: Path) -> ast.AST:
    return ast.parse(path.read_text(encoding="utf-8"))


class TestBoundaries:
    def test_market_view_calls_the_injected_callable_in_exactly_one_place(self):
        tree = _tree(MARKET_PY)
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "market_day"]
        assert len(calls) == 1
        owner = next(fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) and calls[0] in list(ast.walk(fn)))
        assert owner.name == "call_market_day"
        callers = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "call_market_day"]
        assert len(callers) == 2                                                    # probe 與 read 各一處
        assert sorted(c.args[1].id for c in callers) == ["OP_PROBE", "OP_READ"]

    def test_read_is_only_requested_under_the_button_click_branch(self):
        tree = _tree(MARKET_PY)
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "render_official_market_day")
        read_calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "call_market_day"
                      and n.args[1].id == "OP_READ"]
        assert len(read_calls) == 1
        ifs = [n for n in ast.walk(fn) if isinstance(n, ast.If) and read_calls[0] in list(ast.walk(n))]
        assert any(isinstance(i.test, ast.Name) and i.test.id == "clicked" for i in ifs)
        btn = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "button"]
        assert len(btn) == 1 and any(k.arg == "key" for k in btn[0].keywords)

    def test_market_view_imports_no_l1_l2_l3_and_no_network_libs(self):
        mods = []
        for n in ast.walk(_tree(MARKET_PY)):
            if isinstance(n, ast.ImportFrom):
                mods.append(n.module or "")
            elif isinstance(n, ast.Import):
                mods += [a.name for a in n.names]
        assert not [m for m in mods if m.startswith(("src.data", "src.compute", "requests", "urllib", "http", "socket", "yfinance"))]
        assert not [m for m in mods if m.startswith("src.services") and not m.startswith("src.services.ui2")]
        text = MARKET_PY.read_text(encoding="utf-8")
        for tok in ("official_market_day_service", "run_official_market_day", "fetch_endpoint", "twse_"):
            assert tok not in text, tok

    def test_shell_forwards_market_day_only_to_the_market_page(self):
        tree = _tree(SHELL_PY)
        run_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
        uses = [n for n in ast.walk(run_fn) if isinstance(n, ast.Name) and n.id == "market_day"]
        assert len(uses) == 2                                                       # `is not None` 判斷一次＋傳給 VIEWS[page] 一次
        branch = [n for n in ast.walk(run_fn) if isinstance(n, ast.If) and "market_day" in ast.unparse(n.test)]
        assert branch and "P4_MARKET" in ast.unparse(branch[0].test)
        text = SHELL_PY.read_text(encoding="utf-8")
        assert "official_market_day_service" not in text and "fetch_endpoint" not in text

    def test_real_feed_and_canonical_do_not_reference_the_block_or_the_service(self):
        # #1308 後 FAKE preview_feed 已移出產品樹（tests/fixtures/ui2_preview_feed.py）；產品樹內不得再有該檔，夾具版照樣掃。
        assert not (ROOT / "src/services/ui2/preview_feed.py").exists()
        for rel in ("src/services/ui2/real_feed.py", "src/services/ui2/real_canonical.py", "tests/fixtures/ui2_preview_feed.py"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for tok in ("official_market_day", "run_official_market_day", "twse_openapi", "twse_market_day"):
                assert tok not in text, (rel, tok)

    def test_app_ui2_passes_the_injection_through_one_conditional_and_reads_no_secrets_for_it(self):
        src = APP_UI2.read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_read_market_day_opt_in")
        text = "\n".join(ast.unparse(st_) for st_ in fn.body[1:])                  # 不含 docstring
        assert "os.environ.get('UI2_OFFICIAL_MARKET_DAY') == '1'" in text
        assert "secrets" not in text and "query_params" not in text and "ui2_dev" not in text
        runs = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "run"]
        assert len(runs) == 1
        kw = {k.arg: ast.unparse(k.value) for k in runs[0].keywords}
        assert kw["market_day"] == "run_official_market_day if _read_market_day_opt_in() else None"
        assert MD.ENV_FLAG_OFFICIAL_MARKET_DAY == "UI2_OFFICIAL_MARKET_DAY"

    def test_run_signature_market_day_defaults_to_none(self):
        import inspect
        from src.ui2.shell import app as shell_app
        assert inspect.signature(shell_app.run).parameters["market_day"].default is None
        assert list(inspect.signature(market_view.render).parameters) == ["vm", "market_day"]
        assert inspect.signature(market_view.render).parameters["market_day"].default is None

    def test_session_keys_are_ui2_prefixed_module_constants(self):
        assert market_view.KEY_MARKET_DAY_READ == BUTTON_KEY and market_view.KEY_MARKET_DAY_BOX.startswith("ui2_")


# ═════════════════════ O-1b：第二行「開盤 xx｜最高 xx｜最低 xx」（r12-B 線框；r21 字樣）═════════════════════
def _ohlc_row_html(html: str) -> str:
    m = re.search(r'<div class="ui2-row" data-ui2-md-field="ohlc">.*?</div></div>', html)
    assert m, html
    return m.group(0)


class TestOhlcLine:
    def test_success_shows_the_second_line_with_official_values_and_the_candidate_credit(self, world):
        html = block_html(click(app()))
        text = visible(html)
        d = _last_weekday_before_today().isoformat()
        assert visible(_ohlc_row_html(html)) == "開盤 20,900.10｜最高 21,100.00｜最低 20,800.00"
        assert "收盤指數 21,000.50 點" in text and MD.source_credit(d) in text and MD.source_credit_ohlc(d) in text
        assert MD.TEXT_SCOPE_NOTE in text and text.index("僅開高低收，不含成交量金額") < text.index("僅單日，不含走勢")
        assert html.index('data-ui2-md-field="close"') < html.index('data-ui2-md-field="ohlc"') < html.index('data-ui2-md-field="as_of"')
        assert VOLUME_MARK not in text

    @pytest.mark.parametrize("bad", [
        FakeResp(status=503, payload=[]),
        FakeResp(payload=[]),
        FakeResp(payload=[{"Date": "x", "OpeningIndex": "1", "HighestIndex": "1", "LowestIndex": "1", "ClosingIndex": "1"}]),
        FakeResp(payload=[ohlc_row(_last_weekday_before_today(), c="21001.00")]),                    # 收盤對帳不符
    ])
    def test_failed_ohlc_shows_undeterminable_and_leaves_the_close_line_unchanged(self, world, bad):
        world.responses["ohlc"] = bad
        html = block_html(click(app()))
        text = visible(html)
        row_text = visible(_ohlc_row_html(html))
        assert "⬜ 無法判定" in row_text and not re.search(r"\d", row_text)                           # 該行沒有任何數字、不補 0
        assert "收盤指數 21,000.50 點" in text and "漲跌點數 -123.45" in text.replace("  ", " ")
        assert MD.SOURCE_CREDIT_OHLC_FMT.split("{")[0] not in text                                     # 無開高低收來源列
        assert MD.source_credit(_last_weekday_before_today().isoformat()) in text

    def test_total_requests_for_one_click_are_exactly_two_and_repeats_add_none(self, world):
        at = click(app())
        click(at)
        assert world.fetches == [client.URL_FMTQIK, client.URL_MI_5MINS_HIST]
