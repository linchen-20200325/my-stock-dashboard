"""XV-M3-S4h（40·§1.A-3）：`fetch_macro_news`／`fetch_stock_news`（TTL_30MIN，L1 共用）抓取失敗不入快取＋退避。

失敗＝任一源例外／（macro）proxy 無回應且直連無 entries／（stock）三路徑皆無回應內容且無 item／feedparser 缺；
「源回內容但 0 item」＝確定性（照舊快取）。回傳 list 值形狀不變。macro：任一源失敗（含部分）不快取、值照回；
個股：僅「全源失敗（無任何 item）」不快取，部分失敗照常快取（O1 成本建議 (a)）。`.last_call_failed()`（冷卻命中亦真）供呼叫端分辨。
5 則截斷／≥1 黃≥2 紅／is_systemic 語意不動（產品語意，NV）。
本片**不**動舊 UI（DEC-019）：「全失敗仍寫 [] 致新聞桶燈綠」屬舊 UI consumer，列 DEC-019 例外待 GPT／客戶裁示。
"""
from __future__ import annotations

import types

import feedparser
import pytest

import src.data.news.news_fetcher as NF
import src.data.proxy as PX

_REAL_PARSE = feedparser.parse


def _rss(titles):
    items = "".join(f"<item><title>{t}</title><link>http://x/{i}</link>"
                    f"<pubDate>Mon, 01 Dec 2025 0{i % 9}:00:00 GMT</pubDate></item>" for i, t in enumerate(titles))
    return f"<?xml version='1.0'?><rss version='2.0'><channel><title>c</title>{items}</channel></rss>".encode()


class _Resp:
    def __init__(self, content, status=200):
        self.content, self.status_code = content, status


class _Net:
    """fetch_url／nas_relay_fetch／feedparser.parse(url) 替身；plan(url)→ content bytes | None | Exception。"""

    def __init__(self, plan):
        self.plan, self.calls, self.direct = plan, 0, 0

    def fetch_url(self, url, *a, **k):
        self.calls += 1
        v = self.plan(url)
        if isinstance(v, BaseException):
            raise v
        return None if v is None else _Resp(v)

    def nas(self, url, *a, **k):
        return None

    def parse(self, x, *a, **k):
        if isinstance(x, (bytes, bytearray)):
            return _REAL_PARSE(x)
        self.direct += 1
        return types.SimpleNamespace(entries=[])


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    for c in (NF._macro_news_fail_cooldown, NF._stock_news_fail_cooldown):
        monkeypatch.setattr(c, "seconds", 0.0)
    NF.fetch_macro_news.clear()
    NF.fetch_stock_news.clear()
    yield
    NF.fetch_macro_news.clear()
    NF.fetch_stock_news.clear()


def _use(monkeypatch, plan):
    net = _Net(plan)
    monkeypatch.setattr(PX, "fetch_url", net.fetch_url)
    monkeypatch.setattr(PX, "nas_relay_fetch", net.nas)
    monkeypatch.setattr(feedparser, "parse", net.parse)
    return net


OK = lambda u: _rss(["台股 崩盤 風險", "一般新聞 A", "一般新聞 B"])   # noqa: E731
EMPTY_CONTENT = lambda u: _rss([])                                    # noqa: E731  回內容但 0 item
DEAD = lambda u: None                                                 # noqa: E731
BOOM = lambda u: RuntimeError("down")                                 # noqa: E731


# ───────────── macro ─────────────
def test_macro_all_fail_returns_empty_not_cached_flag_true_then_recovers(monkeypatch):
    net = _use(monkeypatch, DEAD)
    a = NF.fetch_macro_news(5)
    assert a == [] and NF.fetch_macro_news.last_call_failed() is True
    n1 = net.calls
    net.plan = OK
    b = NF.fetch_macro_news(5)
    assert net.calls > n1 and len(b) > 0 and NF.fetch_macro_news.last_call_failed() is False


def test_macro_exception_not_cached(monkeypatch):
    net = _use(monkeypatch, BOOM)
    assert NF.fetch_macro_news(5) == [] and NF.fetch_macro_news.last_call_failed() is True
    net.plan = OK
    assert len(NF.fetch_macro_news(5)) > 0


def test_macro_partial_failure_not_cached_value_returned(monkeypatch):
    def plan(u):
        return OK(u) if "cna.com.tw" in u else None
    net = _use(monkeypatch, plan)
    a = NF.fetch_macro_news(5)
    assert len(a) > 0 and NF.fetch_macro_news.last_call_failed() is True
    n1 = net.calls
    NF.fetch_macro_news(5)
    assert net.calls > n1                                # 冷卻 0 → 重抓（未凍結）


def test_macro_all_success_cached_control(monkeypatch):
    net = _use(monkeypatch, OK)
    NF.fetch_macro_news(5)
    n1 = net.calls
    NF.fetch_macro_news(5)
    assert net.calls == n1 and NF.fetch_macro_news.last_call_failed() is False


def test_macro_all_200_but_zero_items_deterministic_cached(monkeypatch):
    net = _use(monkeypatch, EMPTY_CONTENT)
    assert NF.fetch_macro_news(5) == [] and NF.fetch_macro_news.last_call_failed() is False
    n1 = net.calls
    NF.fetch_macro_news(5)
    assert net.calls == n1


def test_macro_value_shape_and_systemic_unchanged(monkeypatch):
    _use(monkeypatch, OK)
    r = NF.fetch_macro_news(5)
    assert all(set(x) == {"title", "summary", "source", "published", "is_systemic"} for x in r)
    assert r[0]["is_systemic"] is True                   # 系統性前置語意不動


def test_macro_cooldown_blocks_refetch_flag_stays(monkeypatch):
    monkeypatch.setattr(NF._macro_news_fail_cooldown, "seconds", 180.0)
    net = _use(monkeypatch, DEAD)
    NF.fetch_macro_news(5)
    n1 = net.calls
    assert NF.fetch_macro_news(5) == [] and net.calls == n1
    assert NF.fetch_macro_news.last_call_failed() is True     # 冷卻命中也帶旗標


def test_macro_feedparser_missing_is_failure(monkeypatch):
    import builtins
    real = builtins.__import__

    def imp(name, *a, **k):
        if name == "feedparser":
            raise ImportError("no fp")
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", imp)
    assert NF.fetch_macro_news(5) == [] and NF.fetch_macro_news.last_call_failed() is True


# ───────────── stock ─────────────
def test_stock_all_fail_not_cached_then_recovers(monkeypatch):
    net = _use(monkeypatch, DEAD)
    d: list = []
    assert NF.fetch_stock_news("2330", "台積電", 5, _diag=d) == [] and NF.fetch_stock_news.last_call_failed() is True
    net.plan = OK
    b = NF.fetch_stock_news("2330", "台積電", 5)
    assert len(b) > 0 and NF.fetch_stock_news.last_call_failed() is False


def test_stock_exception_not_cached(monkeypatch):
    net = _use(monkeypatch, BOOM)
    assert NF.fetch_stock_news("2317", "鴻海", 5) == []
    net.plan = OK
    assert len(NF.fetch_stock_news("2317", "鴻海", 5)) > 0


def test_stock_partial_failure_still_cached_cost_control(monkeypatch):
    """O1 成本建議 (a)：個股新聞僅「全源失敗」才不快取；部分失敗（已有 item）照常快取，不阻塞 tab_stock 渲染。"""
    def plan(u):
        return OK(u) if "hl=zh-TW" in u else None
    net = _use(monkeypatch, plan)
    a = NF.fetch_stock_news("2454", "聯發科", 25)
    assert len(a) > 0
    n1 = net.calls
    NF.fetch_stock_news("2454", "聯發科", 25)
    assert net.calls == n1


def test_stock_cooldown_hit_sets_failed_flag(monkeypatch):
    """O1 SHOULD：冷卻命中（不重抓）時 last_call_failed 仍須為真；中間插入另一檔成功把旗標洗成假，再打失敗檔。"""
    monkeypatch.setattr(NF._stock_news_fail_cooldown, "seconds", 180.0)
    net = _use(monkeypatch, DEAD)
    assert NF.fetch_stock_news("9901", "甲", 5) == [] and NF.fetch_stock_news.last_call_failed() is True
    net.plan = OK
    assert len(NF.fetch_stock_news("9902", "乙", 5)) > 0 and NF.fetch_stock_news.last_call_failed() is False
    net.plan = DEAD
    n1 = net.calls
    assert NF.fetch_stock_news("9901", "甲", 5) == [] and net.calls == n1       # 冷卻命中，不重抓
    assert NF.fetch_stock_news.last_call_failed() is True                         # 旗標仍真


def test_macro_cooldown_hit_sets_failed_flag_after_interleaved_success(monkeypatch):
    monkeypatch.setattr(NF._macro_news_fail_cooldown, "seconds", 180.0)
    net = _use(monkeypatch, DEAD)
    NF.fetch_macro_news(5)
    net.plan = OK
    assert len(NF.fetch_macro_news(7)) > 0 and NF.fetch_macro_news.last_call_failed() is False   # 另一鍵成功洗旗標
    net.plan = DEAD
    n1 = net.calls
    assert NF.fetch_macro_news(5) == [] and net.calls == n1
    assert NF.fetch_macro_news.last_call_failed() is True


def test_stock_success_and_zero_item_cached_control(monkeypatch):
    net = _use(monkeypatch, OK)
    NF.fetch_stock_news("1101", "台泥", 5)
    n1 = net.calls
    NF.fetch_stock_news("1101", "台泥", 5)
    assert net.calls == n1
    net2 = _use(monkeypatch, EMPTY_CONTENT)
    assert NF.fetch_stock_news("1102", "亞泥", 5) == [] and NF.fetch_stock_news.last_call_failed() is False
    c = net2.calls
    NF.fetch_stock_news("1102", "亞泥", 5)
    assert net2.calls == c


def test_stock_diag_param_still_accepted_and_filled(monkeypatch):
    _use(monkeypatch, OK)
    d: list = []
    NF.fetch_stock_news("3008", "大立光", 5, _diag=d)
    assert d, "_diag 仍須逐源記錄（修前行為）"


def test_stock_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(NF._stock_news_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}

    def fake(sid, name, n, rec, _diag=None):
        st["n"] += 1
        if st["n"] == 1:
            assert NF.fetch_stock_news(sid, name, n, rec) == ["ok"]
            raise NF._CachedFailure([])
        return ["ok"]
    monkeypatch.setattr(NF, "_fetch_stock_news_body", fake)
    assert NF.fetch_stock_news("R1", "n", 5, "") == []
    assert NF.fetch_stock_news("R1", "n", 5, "") == ["ok"] and st["n"] == 3
