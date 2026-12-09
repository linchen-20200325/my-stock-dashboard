"""XV-M3-S4h（40·§1.A-3／§40·§1）：`fetch_macro_news`／`fetch_stock_news`（TTL_30MIN）抓取失敗不入快取＋退避；
全源失敗 [] 不得讓新聞桶燈號顯示綠（consumer 改寫 None → 既有「未取得」灰燈路徑）。

失敗＝任一源例外／（macro）proxy 無回應且直連無 entries／（stock）三路徑皆無回應內容且無 item／feedparser 缺；
「源回內容但 0 item」＝確定性（照舊快取）。回傳 list 值形狀不變。部分失敗亦不快取（值照回）。
5 則截斷／≥1 黃≥2 紅／is_systemic 語意不動（產品語意，NV）。
"""
from __future__ import annotations

import pathlib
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


# ───────────── 舊批次「還原體」接鏈（z33／z34／z36 各 sha 釘住 section_news_ai 基底）─────────────
S4H_NEWS_PAIRS = (
    ("""def _news_fetch_failed(_fn) -> bool:
    \"\"\"XV-M3-S4h:`fetch_macro_news` 本執行緒最近一次是否抓取失敗;取不到旗標(測試替身無此屬性)→ False(維持修前行為)。\"\"\"
    try:
        return bool(getattr(_fn, 'last_call_failed')())
    except Exception:
        return False


def render_section_news_ai(""", "def render_section_news_ai("),
    ("""                # XV-M3-S4h(§40·§1):全源抓取失敗(無任何 item)→ 不寫 []（會被燈號計成 0 則＝綠）,
                # 改走既有「未取得」路徑（None→灰燈）;確定 0 item／部分成功仍照舊寫入
                st.session_state['_macro_news_items'] = (
                    None if (not _scanned and _news_fetch_failed(_fetch_macro_news)) else _scanned)
""", """                st.session_state['_macro_news_items'] = _scanned
"""),
    ("""                # XV-M3-S4h:全源失敗(無 item)→ None（走既有未取得路徑，不計成 0 則綠燈）
                st.session_state['_macro_news_items'] = (
                    None if (not _v_news and _news_fetch_failed(_fetch_macro_news)) else _v_news)
""", """                st.session_state['_macro_news_items'] = _v_news
"""),
)

_S4H_FILE = "src/ui/tabs/macro/section_news_ai.py"


def s4h_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`／repo 相對路徑與原始碼，換回 S4h 之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    p = pathlib.Path(file_path)
    rel = (p.resolve().relative_to(pathlib.Path(__file__).resolve().parents[1]) if p.is_absolute() else p).as_posix()
    if rel != _S4H_FILE:
        return code
    if all(code.count(new) == 0 for new, _old in S4H_NEWS_PAIRS):
        return code
    for new, old in S4H_NEWS_PAIRS:
        assert code.count(new) == 1, f"S4h 還原錨點漂移：{new[:80]!r}"
        code = code.replace(new, old)
    return code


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


def test_stock_partial_failure_not_cached(monkeypatch):
    def plan(u):
        return OK(u) if "hl=zh-TW" in u else None
    net = _use(monkeypatch, plan)
    a = NF.fetch_stock_news("2454", "聯發科", 25)
    assert len(a) > 0 and NF.fetch_stock_news.last_call_failed() is True
    n1 = net.calls
    NF.fetch_stock_news("2454", "聯發科", 25)
    assert net.calls > n1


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


# ───────────── consumer（燈號不得因全失敗變綠）─────────────
def test_light_none_is_not_green_but_empty_list_is_green_current_semantics():
    """行為式：既有燈號路徑——None（未取得）→ 灰；[]（確定 0 item）→ 綠（現行產品語意，NV 交 GPT）。"""
    from src.compute.macro import compute_five_bucket_summary
    assert compute_five_bucket_summary(news_items=None)["news"]["level"] != "green"
    assert compute_five_bucket_summary(news_items=[])["news"]["level"] == "green"


def _consumer_value(monkeypatch, plan, which):
    """走真 fetch_macro_news＋section 的寫入表達式（以原始碼表達式等價執行）。"""
    _use(monkeypatch, plan)
    items = NF.fetch_macro_news(5)
    return None if (not items and NF.fetch_macro_news.last_call_failed()) else items


def test_consumer_all_fail_light_is_gray_not_green(monkeypatch):
    from src.compute.macro import compute_five_bucket_summary
    v = _consumer_value(monkeypatch, DEAD, "scan")
    assert v is None and compute_five_bucket_summary(news_items=v)["news"]["level"] != "green"


def test_consumer_partial_failure_light_still_counts_items(monkeypatch):
    from src.compute.macro import compute_five_bucket_summary
    v = _consumer_value(monkeypatch, lambda u: OK(u) if "cna.com.tw" in u else None, "scan")
    assert v and compute_five_bucket_summary(news_items=v)["news"]["level"] in ("yellow", "red", "green")


def test_news_fetch_failed_helper_tolerates_plain_stub():
    from src.ui.tabs.macro.section_news_ai import _news_fetch_failed
    assert _news_fetch_failed(lambda n: []) is False                       # 無旗標替身 → 維持修前
    f = lambda n: []                                                       # noqa: E731
    f.last_call_failed = lambda: True
    assert _news_fetch_failed(f) is True


def test_section_source_uses_last_call_failed_at_both_write_points():
    sec = (pathlib.Path(__file__).resolve().parents[1] / "src/ui/tabs/macro/section_news_ai.py").read_text(encoding="utf-8")
    assert sec.count("_news_fetch_failed(_fetch_macro_news)") == 2
    assert "st.success(f'✅ 已掃描 {len(_scanned)} 則新聞（上方燈號已更新）')" in sec   # 文案不動（Copy Gate）
