"""XV-M3-S4g（40·§1.A-3 (a)(b)）：`fetch_foreign_flow_series`（TTL_30MIN）、`fetch_etf_nav_history`（2h）、
`fetch_etf_peer_history`（1h）抓取失敗不入 st.cache_data＋退避冷卻。

失敗（回傳值不變、不快取、冷卻期內不重打上游）：
  foreign_flow：`finmind_get` 拋例外，或回空且 `failed` 有說明（402／429／5xx／例外）
  etf_nav：各來源皆未產出淨值，且至少一個來源確定失敗（fetch_url 回 None／例外／HTTP≠200／FinMind 錯誤碼／yfinance 例外）
  etf_peer：`yf.download` 拋例外
確定性結果（照舊快取）：
  foreign_flow：200 空資料（`failed` 為空）、缺類別欄、無 Foreign 類別、成功
  etf_nav：所有來源皆正常回應但查無淨值、任一來源產出值
  etf_peer：呼叫成功但回空、空 tickers、成功
不觸網：fetch_url／finmind_get／yfinance 皆以假物件替身。
"""
from __future__ import annotations

import datetime as _dt
import sys
import types
from unittest.mock import patch

import pandas as pd
import pytest

import src.data.etf.etf_fetch as EF
import src.data.core.finmind_client as MACRO   # foreign_flow 直接走 L1 client
import src.data.macro.foreign_flow_fetcher as FF


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    for cd in (FF._foreign_flow_fail_cooldown, EF._etf_nav_fail_cooldown, EF._etf_peer_fail_cooldown):
        monkeypatch.setattr(cd, "seconds", 0.0)
    for fn in (FF.fetch_foreign_flow_series, EF.fetch_etf_nav_history, EF.fetch_etf_peer_history):
        fn.clear()
    yield
    for fn in (FF.fetch_foreign_flow_series, EF.fetch_etf_nav_history, EF.fetch_etf_peer_history):
        fn.clear()


# ════════════════════════════ foreign_flow ════════════════════════════
def _flow_df():
    return pd.DataFrame([
        {"date": "2026-12-01", "name": "Foreign_Investor", "buy": 300e8, "sell": 100e8},
        {"date": "2026-12-01", "name": "Foreign_Dealer_Self", "buy": 9e8, "sell": 1e8},
        {"date": "2026-12-01", "name": "Investment_Trust", "buy": 5e8, "sell": 3e8},
    ])


class _FM:
    """假 finmind_get：依序回 DataFrame／拋例外；item 可為 (df, failed_msg) 表示回 df 並寫 failed。"""

    def __init__(self, *items):
        self.items, self.n, self.kw = list(items), 0, []

    def __call__(self, *a, failed=None, **k):
        self.kw.append(failed)
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        df, msg = it if isinstance(it, tuple) else (it, None)
        if msg and failed is not None:
            failed.append(msg)
        return df


def _ff(fm, days=30, token="tok", n=2):
    with patch.object(MACRO, "finmind_get", fm, create=True):
        return [FF.fetch_foreign_flow_series(days, token) for _ in range(n)]


def test_foreign_exception_not_cached_then_recovers():
    fm = _FM(RuntimeError("down"), _flow_df())
    (a, ea), (b, eb) = _ff(fm, days=11)
    assert a.empty and ea.startswith("FinMind 抓取失敗:") and list(a.columns) == ["date", "foreign_net_yi"]
    assert eb == "" and round(float(b["foreign_net_yi"].iloc[0]), 2) == 200 - 0 and fm.n == 2


@pytest.mark.parametrize("msg", ["TaiwanStockTotalInstitutionalInvestors: HTTP=429 status=429",
                                 "TaiwanStockTotalInstitutionalInvestors: HTTP=402 status=402",
                                 "TaiwanStockTotalInstitutionalInvestors: ConnectionError"])
def test_foreign_empty_with_failed_flag_not_cached(msg):
    fm = _FM((pd.DataFrame(), msg), _flow_df())
    (a, ea), (b, eb) = _ff(fm, days=12 + len(msg))
    assert a.empty and ea == "無資料回傳(可能為非交易日區間)"      # 回傳值逐字不變
    assert eb == "" and not b.empty and fm.n == 2


def test_foreign_true_empty_is_deterministic_cached():
    fm = _FM(pd.DataFrame(), _flow_df())
    (a, ea), (b, eb) = _ff(fm, days=13)
    assert a.empty and eb == ea == "無資料回傳(可能為非交易日區間)" and fm.n == 1


def test_foreign_missing_name_col_and_no_foreign_rows_cached():
    fm = _FM(pd.DataFrame({"date": ["2026-12-01"], "buy": [1], "sell": [1]}), _flow_df())
    (a, ea), (b, eb) = _ff(fm, days=14)
    assert ea.startswith("FinMind 缺類別欄") and eb == ea and fm.n == 1
    only_trust = _flow_df().loc[lambda d: d["name"] == "Investment_Trust"]
    fm2 = _FM(only_trust, _flow_df())
    (a2, ea2), (b2, eb2) = _ff(fm2, days=15)
    assert ea2 == "FinMind 無 Foreign 類別資料" and eb2 == ea2 and fm2.n == 1


def test_foreign_success_cached_control_and_failed_list_passed():
    fm = _FM(_flow_df(), RuntimeError("must not be called"))
    (a, ea), (b, eb) = _ff(fm, days=16)
    assert ea == eb == "" and b.equals(a) and fm.n == 1
    assert isinstance(fm.kw[0], list)          # 確實把 failed list 交給 finmind_get


def test_foreign_cooldown_blocks_refetch_clear_and_key(monkeypatch):
    monkeypatch.setattr(FF._foreign_flow_fail_cooldown, "seconds", 180.0)
    fm = _FM(RuntimeError("x"), _flow_df())
    (a, ea), (b, eb) = _ff(fm, days=17)
    assert ea == eb and a.empty and b.empty and fm.n == 1        # 冷卻命中：不重打、仍帶失敗訊息
    with patch.object(MACRO, "finmind_get", fm, create=True):
        assert FF.fetch_foreign_flow_series(18, "tok")[1] == ""  # 不同 days＝不同鍵，不被冷卻擋
    FF.fetch_foreign_flow_series.clear()
    fm.n = 0
    assert _ff(_FM(_flow_df()), days=17, n=1)[0][1] == ""


def test_foreign_cooldown_returns_copy_not_shared(monkeypatch):
    monkeypatch.setattr(FF._foreign_flow_fail_cooldown, "seconds", 180.0)
    fm = _FM(RuntimeError("x"))
    (a, ea), _ = _ff(fm, days=19)
    a.loc[0] = ["2026-01-01", 1.0]
    (b, eb) = _ff(fm, days=19, n=1)[0]
    assert b.empty and fm.n == 1


def test_foreign_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(FF._foreign_flow_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}
    ok = (pd.DataFrame({"date": [pd.Timestamp("2026-12-01")], "foreign_net_yi": [1.0]}), "")

    def fake(days, token):
        st["n"] += 1
        if st["n"] == 1:
            assert FF.fetch_foreign_flow_series(days, token)[1] == ""
            raise FF._CachedFailure((pd.DataFrame(columns=["date", "foreign_net_yi"]), "boom"))
        return ok
    monkeypatch.setattr(FF, "_fetch_foreign_flow_series_body", fake)
    assert FF.fetch_foreign_flow_series(20, "t")[1] == "boom"
    assert FF.fetch_foreign_flow_series(20, "t")[1] == "" and st["n"] == 3


# ════════════════════════════ etf_nav ════════════════════════════
class _R:
    def __init__(self, code=200, js=None, text=""):
        self.status_code, self._js, self.text = code, js, text

    def json(self):
        if isinstance(self._js, BaseException):
            raise self._js
        return self._js


def _day(offset=1):
    return (_dt.date.today() - _dt.timedelta(days=offset)).isoformat()


FM_OK = {"status": 200, "data": [{"date": _day(1), "nav": 50.0}]}
FM_STALE = {"status": 200, "data": [{"date": _day(30), "nav": 48.0}]}
FM_EMPTY = {"status": 200, "data": []}
GOODINFO_NONAV = _R(200, text="<html><body><table><tr><td>其他</td><td>1</td></tr></table></body></html>")


class _Net:
    """假 fetch_url：依 URL 分派；每個來源可給固定值或序列（list 依序、用完重複最後一項）。"""

    def __init__(self, finmind, goodinfo, twse):
        self.src = {"finmind": finmind, "goodinfo": goodinfo, "twse": twse}
        self.cnt = {"finmind": 0, "goodinfo": 0, "twse": 0}

    def __call__(self, url, *a, **k):
        key = "finmind" if "finmindtrade" in url or "finmind" in url.lower() else (
            "goodinfo" if "goodinfo" in url else "twse")
        v = self.src[key]
        if isinstance(v, list):
            v = v[min(self.cnt[key], len(v) - 1)]
        self.cnt[key] += 1
        if isinstance(v, BaseException):
            raise v
        return v

    @property
    def total(self):
        return sum(self.cnt.values())


def _yf_module(info=None, exc=None):
    m = types.ModuleType("yfinance")

    class T:
        def __init__(self, sym):
            self.sym = sym

        @property
        def info(self):
            if exc is not None:
                raise exc
            return info or {}
    m.Ticker = T
    return m


def _nav(net, monkeypatch, yfm, ticker="0050.TW", days=10, n=2):
    monkeypatch.setitem(sys.modules, "yfinance", yfm)
    monkeypatch.setattr(EF.st, "secrets", {}, raising=False)      # 無 secrets.toml 的測試環境
    monkeypatch.setattr("src.data.etf.etf_fetch.FINMIND_API_URL", "https://api.finmindtrade.com/api/v4/data")
    with patch("src.data.proxy.proxy_helper.fetch_url", net):
        return [EF.fetch_etf_nav_history(ticker, days=days) for _ in range(n)]


ALL_FAIL = dict(finmind=None, goodinfo=None, twse=None)


def test_nav_all_sources_fail_not_cached_then_recovers(monkeypatch):
    net = _Net(finmind=[None, None, _R(200, FM_OK)], goodinfo=None, twse=None)   # 一輪打兩個 dataset
    a, b = _nav(net, monkeypatch, _yf_module(exc=RuntimeError("yf down")), days=11)
    assert a.empty and not b.empty and float(b["nav"].iloc[0]) == 50.0


@pytest.mark.parametrize("finmind,goodinfo,twse,yfm", [
    (_R(200, {"status": 429, "data": [{"date": _day(1), "nav": 1.0}]}), GOODINFO_NONAV, _R(200, []), _yf_module(info={})),
    (_R(200, FM_EMPTY), _R(503, text="x"), _R(200, []), _yf_module(info={})),
    (_R(200, FM_EMPTY), None, _R(200, []), _yf_module(info={})),
    (_R(200, FM_EMPTY), GOODINFO_NONAV, RuntimeError("twse boom"), _yf_module(info={})),
    (_R(200, FM_EMPTY), GOODINFO_NONAV, None, _yf_module(info={})),
    (None, GOODINFO_NONAV, _R(200, []), _yf_module(info={})),
    (RuntimeError("fm boom"), GOODINFO_NONAV, _R(200, []), _yf_module(info={})),
    (_R(200, FM_EMPTY), GOODINFO_NONAV, _R(200, []), _yf_module(exc=RuntimeError("yf boom"))),
], ids=["finmind_429", "goodinfo_503", "goodinfo_none", "twse_exception", "twse_none", "finmind_none", "finmind_exception", "yfinance_exception"])
def test_nav_single_source_failure_blocks_cache(monkeypatch, finmind, goodinfo, twse, yfm):
    """其餘來源皆『正常回應但查無淨值』，只有一個來源確定失敗 → 空 df 但不入快取：第二次呼叫必須真重打上游。"""
    net = _Net(finmind, goodinfo, twse)
    a, b = _nav(net, monkeypatch, yfm, ticker=f"S{id(twse) % 997}.TW", days=20 + id(twse) % 7)
    assert a.empty and b.empty
    assert net.cnt["finmind"] == 4 and net.cnt["twse"] == 4      # 兩輪各打兩個 dataset／兩個端點（未被快取凍結）


def test_nav_all_ok_but_no_nav_is_deterministic_cached(monkeypatch):
    net = _Net(_R(200, FM_EMPTY), GOODINFO_NONAV, _R(200, []))
    a, b = _nav(net, monkeypatch, _yf_module(info={}), ticker="9999.TW", days=31)
    assert a.empty and b.empty
    assert net.cnt["finmind"] == 2 and net.cnt["goodinfo"] == 1 and net.cnt["twse"] == 2   # 兩輪中只第一輪打上游


def test_nav_success_cached_control(monkeypatch):
    net = _Net([_R(200, FM_OK), RuntimeError("must not be called")], None, None)
    a, b = _nav(net, monkeypatch, _yf_module(exc=RuntimeError("n/a")), ticker="0056.TW", days=32)
    assert not a.empty and b.equals(a) and net.cnt["finmind"] == 1


def test_nav_stale_fallback_returned_and_cached_control(monkeypatch):
    """既有語意不變：FinMind 過舊資料＋其他來源失敗 → 兜底回過舊資料，照舊快取（NV：不在本批範圍）。"""
    net = _Net(_R(200, FM_STALE), None, None)
    a, b = _nav(net, monkeypatch, _yf_module(exc=RuntimeError("yf")), ticker="0061.TW", days=33)
    assert not a.empty and a["source"].iloc[0] == "FinMind:fallback_stale" and b.equals(a)
    assert net.cnt["finmind"] == 1


def test_nav_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(EF._etf_nav_fail_cooldown, "seconds", 180.0)
    net = _Net([None, None, _R(200, FM_OK)], None, None)
    a, b = _nav(net, monkeypatch, _yf_module(exc=RuntimeError("yf")), ticker="0052.TW", days=34)
    assert a.empty and b.empty and net.cnt["finmind"] == 2    # 第一輪兩個 dataset 各打一次；第二輪被冷卻擋下
    EF.fetch_etf_nav_history.clear()
    c = _nav(_Net(_R(200, FM_OK), None, None), monkeypatch, _yf_module(), ticker="0052.TW", days=34, n=1)[0]
    assert not c.empty


def test_nav_return_type_dataframe_on_failure(monkeypatch):
    net = _Net(None, None, None)
    a = _nav(net, monkeypatch, _yf_module(exc=RuntimeError("x")), ticker="0053.TW", days=35, n=1)[0]
    assert isinstance(a, pd.DataFrame) and a.empty


def test_nav_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(EF._etf_nav_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}

    def fake(ticker, days=35, ver=5):
        st["n"] += 1
        if st["n"] == 1:
            assert not EF.fetch_etf_nav_history(ticker, days, ver).empty
            raise EF._CachedFailure(pd.DataFrame())
        return pd.DataFrame([{"date": _dt.date.today(), "nav": 1.0}])
    monkeypatch.setattr(EF, "_fetch_etf_nav_history_body", fake)
    assert EF.fetch_etf_nav_history("0050.TW", 7).empty
    assert not EF.fetch_etf_nav_history("0050.TW", 7).empty and st["n"] == 3


# ════════════════════════════ etf_peer ════════════════════════════
def _peer_frame(tks):
    idx = pd.date_range("2026-11-01", periods=3)
    cols = pd.MultiIndex.from_product([["Close"], list(tks)])
    return pd.DataFrame([[1.0] * len(tks)] * 3, index=idx, columns=cols)


class _DL:
    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def __call__(self, tks, **k):
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        return it if it is not None else _peer_frame(tks)


def _peer(dl, tks=("0050.TW", "0056.TW"), period="2y", n=2):
    with patch.object(EF.yf, "download", dl):
        return [EF.fetch_etf_peer_history(tks, period=period) for _ in range(n)]


def test_peer_exception_not_cached_then_recovers():
    dl = _DL(RuntimeError("yf boom"), None)
    a, b = _peer(dl, tks=("P1.TW", "P2.TW"))
    assert a.empty and list(b.columns) == ["P1.TW", "P2.TW"] and dl.n == 2


def test_peer_true_empty_is_deterministic_cached():
    dl = _DL(pd.DataFrame(columns=pd.MultiIndex.from_product([["Close"], ["P3.TW"]])), None)
    a, b = _peer(dl, tks=("P3.TW", "P4.TW"))
    assert a.empty and b.empty and dl.n == 1


def test_peer_success_cached_control():
    dl = _DL(None, RuntimeError("must not be called"))
    a, b = _peer(dl, tks=("P5.TW",))
    assert not a.empty and b.equals(a) and dl.n == 1


def test_peer_empty_tickers_boundary_no_download():
    dl = _DL(RuntimeError("must not be called"))
    a, b = _peer(dl, tks=())
    assert a.empty and b.empty and dl.n == 0


def test_peer_cooldown_blocks_refetch_clear_and_key(monkeypatch):
    monkeypatch.setattr(EF._etf_peer_fail_cooldown, "seconds", 180.0)
    dl = _DL(RuntimeError("x"), None)
    a, b = _peer(dl, tks=("P6.TW",))
    assert a.empty and b.empty and dl.n == 1
    c = _peer(dl, tks=("P6.TW",), period="1y", n=1)[0]       # 不同 period＝不同鍵
    assert not c.empty and dl.n == 2
    EF.fetch_etf_peer_history.clear()
    assert not _peer(_DL(None), tks=("P6.TW",), n=1)[0].empty


def test_peer_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(EF._etf_peer_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}

    def fake(tickers, period="2y"):
        st["n"] += 1
        if st["n"] == 1:
            assert not EF.fetch_etf_peer_history(tickers, period).empty
            raise EF._CachedFailure(pd.DataFrame())
        return _peer_frame(tickers)
    monkeypatch.setattr(EF, "_fetch_etf_peer_history_body", fake)
    assert EF.fetch_etf_peer_history(("P7.TW",)).empty
    assert not EF.fetch_etf_peer_history(("P7.TW",)).empty and st["n"] == 3
