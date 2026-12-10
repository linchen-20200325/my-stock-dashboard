"""XV-M3-S4e（40·§1.A-3 (a)(b)）：`fetch_chip_concentration`／`fetch_annual_dividends`（皆 TTL_1DAY）
抓取失敗不入 st.cache_data＋退避冷卻。

失敗（回傳值不變、但不快取、冷卻期內不重打上游）：
  chip：代理與直連皆失敗(None)／連線例外／HTTP≠200／回應過短／找不到 HTML 表格／read_html 例外／空表格清單
  dividend：yfinance 未安裝／`Ticker.dividends` 拋例外
確定性結果（照舊快取）：
  chip：股票代號為空、200 且有表格但欄位無法辨識、成功解析
  dividend：呼叫成功但 `dividends` 為 None／空（確定性無配息）、成功
不觸網：fetch_url／yfinance 一律以假物件替身。
"""
from __future__ import annotations

import sys
import types
from unittest.mock import patch

import pandas as pd
import pytest

import src.data.stock.chip_concentration_fetcher as CC
import src.data.stock.dividend_fetcher as DV
from shared.fetch_monitor import get_monitor_registry

# ── chip：假 HTML／假回應 ─────────────────────────────────────────────────────
GOOD_HTML = (
    "<html><body><table>"
    "<tr><td>資料日期</td><td>>400張大股東持有百分比</td><td>股東人數</td></tr>"
    "<tr><td>20260102</td><td>71.5</td><td>1,000</td></tr>"
    "<tr><td>20260109</td><td>72.0</td><td>990</td></tr>"
    "</table></body></html>"
)
UNRECOGNIZED_HTML = ("<html><body><table><tr><td>foo</td><td>bar</td></tr>"
                     "<tr><td>1</td><td>2</td></tr></table></body></html>")
NO_TABLE_HTML = "<html><body><p>" + "這頁沒有任何表格，可能是錯誤頁或改版。" * 5 + "</p></body></html>"


class _Resp:
    def __init__(self, code=200, text=""):
        self.status_code, self.text, self.content = code, text, text.encode("utf-8")


class _Fetch:
    """依序回傳 items；每次呼叫 n+1；最後一項重複。項目可為 None／Exception／_Resp。"""

    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def __call__(self, *a, **k):
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        return it


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(CC._chip_fail_cooldown, "seconds", 0.0)
    monkeypatch.setattr(DV._dividends_fail_cooldown, "seconds", 0.0)
    CC.fetch_chip_concentration.clear()
    DV.fetch_annual_dividends.clear()
    yield
    CC.fetch_chip_concentration.clear()
    DV.fetch_annual_dividends.clear()


def _chip(fetch, tk="2330", n=2):
    with patch("src.data.proxy.proxy_helper.fetch_url", fetch):
        return [CC.fetch_chip_concentration(tk) for _ in range(n)]


# ════════════════════════════ chip：失敗不入快取 ════════════════════════════
@pytest.mark.parametrize("bad", [None, RuntimeError("down"), _Resp(500, "x"), _Resp(429, "x"),
                                 _Resp(200, "短"), _Resp(200, NO_TABLE_HTML)],
                         ids=["none", "exception", "http500", "http429", "short", "notable"])
def test_chip_failure_not_cached_then_recovers(bad):
    f = _Fetch(bad, _Resp(200, GOOD_HTML))
    a, b = _chip(f, tk=f"F{id(bad)}")
    assert a["err"] and a["df"].empty and set(a) == {"df", "err", "tables", "html_head"}
    assert b["err"] == "" and len(b["df"]) == 2 and f.n == 2


def test_chip_read_html_exception_and_empty_list_not_cached():
    f = _Fetch(_Resp(200, GOOD_HTML))
    with patch("pandas.read_html", side_effect=RuntimeError("parser boom")):
        a = _chip(f, "RH1", n=1)[0]
    assert a["err"].startswith("read_html 例外") and a["df"].empty
    b = _chip(f, "RH1", n=1)[0]            # 不清快取再呼叫 → 必須真重抓並成功
    assert b["err"] == "" and f.n == 2
    with patch("pandas.read_html", return_value=[]):
        c = _chip(_Fetch(_Resp(200, GOOD_HTML)), "RH2", n=1)[0]
    assert c["err"] == "read_html 回傳空清單"
    d = _chip(_Fetch(_Resp(200, GOOD_HTML)), "RH2", n=1)[0]
    assert d["err"] == ""


# ════════════════════════════ chip：確定性結果照舊快取（負控） ════════════════════════════
def test_chip_unrecognized_columns_is_deterministic_cached():
    f = _Fetch(_Resp(200, UNRECOGNIZED_HTML), _Resp(200, GOOD_HTML))
    a, b = _chip(f, "U1")
    assert a["err"] and a["df"].empty and b["err"] == a["err"] and f.n == 1


def test_chip_empty_ticker_deterministic_no_fetch():
    f = _Fetch(_Resp(200, GOOD_HTML))
    a, b = _chip(f, "  ")
    assert a["err"] == "股票代號為空" and b["err"] == a["err"] and f.n == 0


def test_chip_success_cached_control():
    f = _Fetch(_Resp(200, GOOD_HTML), RuntimeError("must not be called"))
    a, b = _chip(f, "S1")
    assert a["err"] == "" and len(a["df"]) == 2 and f.n == 1
    assert list(a["df"].columns) == ["日期", "大戶比例", "散戶人數"] and b["df"].equals(a["df"])


def test_chip_non_str_ticker_boundary():
    f = _Fetch(_Resp(200, GOOD_HTML))
    a = _chip(f, 2330, n=1)[0]
    assert a["err"] == "" and f.n == 1


# ════════════════════════════ chip：冷卻／clear／複本／monitor／世代 ════════════════════════════
def test_chip_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(CC._chip_fail_cooldown, "seconds", 180.0)
    f = _Fetch(_Resp(500, "x"), _Resp(200, GOOD_HTML))
    a, b = _chip(f, "C1")
    assert a["err"] and b["err"] == a["err"] and f.n == 1      # 冷卻命中：不重打、仍帶失敗旗標（err 非空）
    CC.fetch_chip_concentration.clear()
    assert _chip(f, "C1", n=1)[0]["err"] == "" and f.n == 2


def test_chip_cooldown_returns_copy_not_shared(monkeypatch):
    monkeypatch.setattr(CC._chip_fail_cooldown, "seconds", 180.0)
    f = _Fetch(_Resp(500, "x"))
    a = _chip(f, "CP1", n=1)[0]
    a["err"] = "tampered"
    b = _chip(f, "CP1", n=1)[0]
    assert b["err"] != "tampered" and f.n == 1


def test_chip_monitor_failed_then_ok():
    _chip(_Fetch(_Resp(500, "x")), "M1", n=1)
    assert get_monitor_registry()["fetch_chip_concentration"]["last_status"] == "failed"
    CC.fetch_chip_concentration.clear()
    _chip(_Fetch(_Resp(200, GOOD_HTML)), "M2", n=1)
    assert get_monitor_registry()["fetch_chip_concentration"]["last_status"] == "ok"


def test_chip_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    """失敗途中同鍵巢狀呼叫經真 wrapper 成功 → success() 世代 +1 → 外層失敗不得留紀錄。刪 success() 變異必紅。"""
    monkeypatch.setattr(CC._chip_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}
    ok = {"df": pd.DataFrame({"x": [1]}), "err": "", "tables": [], "html_head": ""}

    def fake(tk):
        st["n"] += 1
        if st["n"] == 1:
            assert CC.fetch_chip_concentration(tk)["err"] == ""
            raise CC._CachedFailure({"df": pd.DataFrame(), "err": "boom", "tables": [], "html_head": ""})
        return ok
    monkeypatch.setattr(CC, "_fetch_chip_concentration_body", fake)
    assert CC.fetch_chip_concentration("R1")["err"] == "boom"
    assert CC.fetch_chip_concentration("R1")["err"] == "" and st["n"] == 3


# ════════════════════════════ dividend ════════════════════════════
class _Tk:
    """假 yfinance.Ticker；behaviors 依序：Exception／None／空 Series／有值 Series。"""
    calls = 0
    behaviors: list = []

    def __init__(self, sym):
        self.sym = sym

    @property
    def dividends(self):
        b = _Tk.behaviors[min(_Tk.calls, len(_Tk.behaviors) - 1)]
        _Tk.calls += 1
        if isinstance(b, BaseException):
            raise b
        return b


def _divs(*years_vals):
    idx = pd.to_datetime([f"{y}-07-01" for y, _ in years_vals])
    return pd.Series([v for _, v in years_vals], index=idx, dtype=float)


@pytest.fixture
def fake_yf(monkeypatch):
    _Tk.calls, _Tk.behaviors = 0, []
    m = types.ModuleType("yfinance")
    m.Ticker = _Tk
    monkeypatch.setitem(sys.modules, "yfinance", m)
    return _Tk


def test_dividend_exception_not_cached_then_recovers(fake_yf):
    fake_yf.behaviors = [RuntimeError("yf down"), _divs((2024, 3.0), (2025, 4.0))]
    a = DV.fetch_annual_dividends("D1")
    b = DV.fetch_annual_dividends("D1")      # 不清快取再呼叫 → 必須真重抓
    assert a.empty and a.dtype == float
    assert list(b.index) == [2024, 2025] and list(b.values) == [3.0, 4.0] and fake_yf.calls == 2


def test_dividend_yfinance_not_installed_is_failure_not_cached(monkeypatch):
    monkeypatch.setitem(sys.modules, "yfinance", None)         # import yfinance → ImportError
    a = DV.fetch_annual_dividends("D2")
    assert a.empty
    m = types.ModuleType("yfinance")
    _Tk.calls, _Tk.behaviors = 0, [_divs((2025, 5.0))]
    m.Ticker = _Tk
    monkeypatch.setitem(sys.modules, "yfinance", m)
    b = DV.fetch_annual_dividends("D2")
    assert list(b.values) == [5.0] and _Tk.calls == 1


@pytest.mark.parametrize("det", [None, pd.Series(dtype=float)], ids=["none", "empty"])
def test_dividend_true_no_dividend_is_deterministic_cached(fake_yf, det):
    fake_yf.behaviors = [det, _divs((2025, 9.0))]
    a = DV.fetch_annual_dividends("D3")
    b = DV.fetch_annual_dividends("D3")
    assert a.empty and b.empty and fake_yf.calls == 1


def test_dividend_success_cached_control_and_aggregation(fake_yf):
    fake_yf.behaviors = [_divs((2025, 2.0), (2025, 3.0), (2024, 1.0)), RuntimeError("must not be called")]
    a = DV.fetch_annual_dividends("D4")
    b = DV.fetch_annual_dividends("D4")
    assert dict(a) == {2024: 1.0, 2025: 5.0} and b.equals(a) and fake_yf.calls == 1
    assert a.attrs.get("source", "").startswith("yfinance.Ticker(")


def test_dividend_cooldown_blocks_refetch_and_clear(fake_yf, monkeypatch):
    monkeypatch.setattr(DV._dividends_fail_cooldown, "seconds", 180.0)
    fake_yf.behaviors = [RuntimeError("x"), _divs((2025, 4.0))]
    a = DV.fetch_annual_dividends("D5")
    b = DV.fetch_annual_dividends("D5")
    assert a.empty and b.empty and fake_yf.calls == 1          # 冷卻命中：不重打
    DV.fetch_annual_dividends.clear()
    assert list(DV.fetch_annual_dividends("D5").values) == [4.0] and fake_yf.calls == 2


def test_dividend_cooldown_key_normalised(fake_yf, monkeypatch):
    monkeypatch.setattr(DV._dividends_fail_cooldown, "seconds", 180.0)
    fake_yf.behaviors = [RuntimeError("x"), _divs((2025, 4.0))]
    DV.fetch_annual_dividends("d6")
    DV.fetch_annual_dividends(" D6 ")                          # 同一檔不同寫法 → 共用冷卻、不重打
    assert fake_yf.calls == 1


def test_dividend_cooldown_returns_copy_not_shared(fake_yf, monkeypatch):
    monkeypatch.setattr(DV._dividends_fail_cooldown, "seconds", 180.0)
    fake_yf.behaviors = [RuntimeError("x")]
    a = DV.fetch_annual_dividends("D7")
    a.loc[1999] = 1.0
    assert DV.fetch_annual_dividends("D7").empty


def test_dividend_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(DV._dividends_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}

    def fake(t):
        st["n"] += 1
        if st["n"] == 1:
            assert list(DV.fetch_annual_dividends(t).values) == [7.0]
            raise DV._CachedFailure(pd.Series(dtype=float))
        return pd.Series([7.0], index=[2025], dtype=float)
    monkeypatch.setattr(DV, "_fetch_annual_dividends_body", fake)
    assert DV.fetch_annual_dividends("R2").empty
    assert list(DV.fetch_annual_dividends("R2").values) == [7.0] and st["n"] == 3


# ════════════ O1 存活變異補強（#1569）：read_html ValueError 分支、解碼失敗分支 ════════════
def test_chip_read_html_valueerror_branch_not_cached_with_html_head():
    """頁面無表格（最常見錯誤頁）→ read_html 拋 ValueError → 視為失敗：err 專屬文案、html_head 留頭、不入快取、恢復後重抓。"""
    f = _Fetch(_Resp(200, GOOD_HTML), _Resp(200, GOOD_HTML))
    with patch("pandas.read_html", side_effect=ValueError("No tables found")):
        a = _chip(f, "VE1", n=1)[0]
    assert a["err"].startswith("pandas.read_html 在頁面找不到任何 HTML 表格")
    assert a["df"].empty and a["html_head"] and a["tables"] == []
    b = _chip(f, "VE1", n=1)[0]            # 不清快取再呼叫 → 必須真重抓
    assert b["err"] == "" and len(b["df"]) == 2 and f.n == 2


class _BadDecodeResp:
    status_code = 200
    content = b"x"

    @property
    def text(self):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "boom")


def test_chip_decode_failure_branch_not_cached():
    f = _Fetch(_BadDecodeResp(), _Resp(200, GOOD_HTML))
    a, b = _chip(f, "DEC1")
    assert a["err"] == "回應內容解碼失敗" and a["df"].empty
    assert b["err"] == "" and len(b["df"]) == 2 and f.n == 2
