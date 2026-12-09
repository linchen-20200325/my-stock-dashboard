"""XV-M3-S3（40·§1.A-3 (a)(b)）：`get_monthly_revenue`（TTL_1HOUR）與外層 `fetch_revenue`／`fetch_quarterly`
（app_stock_fetchers，TTL_1HOUR）的「抓取失敗」不得被 st.cache_data 凍結，冷卻期內同鍵不重打上游。

只改「失敗」的快取／退避：回傳 `(df|None, err|None)` 型別與文案、成功值、TTL 一律不變。
確定性結果（FinMind 200＋空 list、無 token 且 MOPS 無資料）照舊快取。
含 O1 #1563 兩點 SHOULD：①走真實 wrapper 成功路徑的 cooldown.success() 守衛（拿掉 success() 變異必紅）；
②SDK 例外且 `dl` 非 None 的失敗記錄。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import src.data.core.data_loader as DL
import src.data.core.finmind_client as FC
import src.data.stock.app_stock_fetchers as AF

MSG_REV = "月營收：所有來源均失敗（MOPS/FinMind）"


def _rev_json(n=14):
    rows = [{"date": f"2025-{(i % 12) + 1:02d}-01", "revenue": 1000 + i,
             "revenue_year": 2025, "revenue_month": (i % 12) + 1} for i in range(n)]
    return {"status": 200, "data": rows}


class _Sess:
    """_bps_dl() 的替身 session：依序回應 `.get`。"""

    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def get(self, *a, **k):
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        r = MagicMock()
        r.status_code = 200
        r.json.return_value = it
        return r


def _fm_empty(*a, **k):
    return pd.DataFrame()


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    for n in ("_monthly_revenue_fail_cooldown", "_quarterly_fail_cooldown"):
        monkeypatch.setattr(getattr(DL, n), "seconds", 0.0)
    for n in ("_revenue_fail_cooldown", "_quarterly_fail_cooldown"):
        monkeypatch.setattr(getattr(AF, n), "seconds", 0.0)
    DL.StockDataLoader.get_monthly_revenue.clear()
    DL.StockDataLoader.get_quarterly_data.clear()
    AF.fetch_revenue.clear()
    AF.fetch_quarterly.clear()
    yield
    DL.StockDataLoader.get_monthly_revenue.clear()
    DL.StockDataLoader.get_quarterly_data.clear()
    AF.fetch_revenue.clear()
    AF.fetch_quarterly.clear()


def _loader():
    ld = DL.StockDataLoader.__new__(DL.StockDataLoader)
    ld.dl = None
    return ld


def _run_rev(monkeypatch, sess, sid, *, token="tok", n=2, fm=_fm_empty):
    if token:
        monkeypatch.setenv("FINMIND_TOKEN", token)
    else:
        monkeypatch.delenv("FINMIND_TOKEN", raising=False)
        monkeypatch.delenv("FM_TOKEN", raising=False)
    monkeypatch.setattr(DL, "_bps_dl", lambda: sess)
    monkeypatch.setattr(DL, "_fetch_url_dl", lambda *a, **k: None)   # MOPS：恆無資料
    ld = _loader()
    with patch.object(FC, "finmind_get", fm):
        return [ld.get_monthly_revenue(sid) for _ in range(n)]


# ───────────────────── get_monthly_revenue（data_loader）─────────────────────
@pytest.mark.parametrize("bad", [{"status": 402, "msg": "quota"}, RuntimeError("down")],
                         ids=["402", "exception"])
def test_monthly_failure_not_cached_then_recovers(monkeypatch, bad):
    sess = _Sess(bad, _rev_json())
    r1, r2 = _run_rev(monkeypatch, sess, "S3A" + type(bad).__name__)
    assert r1 == (None, MSG_REV)                     # 失敗回傳值與修前相同
    assert r2[0] is not None and len(r2[0]) > 0 and r2[1] is None   # 恢復後取得真值


def test_monthly_true_empty_still_cached_control(monkeypatch):
    sess = _Sess({"status": 200, "data": []}, _rev_json())
    r1, r2 = _run_rev(monkeypatch, sess, "S3B")
    assert r1 == r2 == (None, MSG_REV)
    assert sess.n == 1                                # 第二次來自快取


def test_monthly_no_token_deterministic_cached_control(monkeypatch):
    sess = _Sess(_rev_json())
    r1, r2 = _run_rev(monkeypatch, sess, "S3C", token="")
    assert r1 == r2 == (None, MSG_REV) and sess.n == 0


def test_monthly_success_cached_control(monkeypatch):
    sess = _Sess(_rev_json())
    r1, r2 = _run_rev(monkeypatch, sess, "S3D")
    assert r1[0] is not None and r2[0] is not None and sess.n == 1


def test_monthly_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(DL._monthly_revenue_fail_cooldown, "seconds", 180.0)
    sess = _Sess({"status": 402}, _rev_json())
    r1, r2 = _run_rev(monkeypatch, sess, "S3E")
    assert r1 == r2 == (None, MSG_REV) and sess.n == 1     # 冷卻期內不重打
    DL.StockDataLoader.get_monthly_revenue.clear()
    with patch.object(FC, "finmind_get", _fm_empty):
        assert _loader().get_monthly_revenue("S3E")[0] is not None


# ───────────────────── 外層 fetch_revenue／fetch_quarterly ─────────────────────
class _FakeLoader:
    """可控內層：回傳序列＋失敗旗標（模擬 StockDataLoader 方法的 last_call_failed 屬性）。"""

    def __init__(self, *outcomes):
        self.outcomes, self.n = list(outcomes), 0
        self.flag = False

    def _call(self, sid):
        o = self.outcomes[min(self.n, len(self.outcomes) - 1)]
        self.n += 1
        if isinstance(o, BaseException):
            raise o
        res, failed = o
        self.flag = failed
        return res

    def _m(self):
        def f(sid):
            return self._call(sid)
        f.last_call_failed = lambda: self.flag
        return f

    @property
    def get_monthly_revenue(self):
        return self._m()

    @property
    def get_quarterly_data(self):
        return self._m()


OK_DF = pd.DataFrame({"revenue": [1.0, 2.0]})
FAIL = ((None, "inner failed"), True)
EMPTY_TRUE = ((None, "inner true empty"), False)
OK = ((OK_DF.copy(), None), False)


@pytest.mark.parametrize("fn,args", [("fetch_revenue", ("S3F",)), ("fetch_quarterly", ("S3G",))])
def test_outer_inner_failure_not_cached_then_recovers(monkeypatch, fn, args):
    fl = _FakeLoader(FAIL, OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl)
    r1 = getattr(AF, fn)(*args)
    assert r1 == (None, "inner failed")                       # 回傳值與修前相同
    r2 = getattr(AF, fn)(*args)
    assert r2[0] is not None and r2[1] is None and fl.n == 2   # 冷卻 0 → 重抓成功，非凍結的失敗


@pytest.mark.parametrize("fn,args", [("fetch_revenue", ("S3H",)), ("fetch_quarterly", ("S3I",))])
def test_outer_true_negative_and_success_still_cached_control(monkeypatch, fn, args):
    fl = _FakeLoader(EMPTY_TRUE, OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl)
    assert getattr(AF, fn)(*args) == (None, "inner true empty")
    assert getattr(AF, fn)(*args) == (None, "inner true empty") and fl.n == 1
    getattr(AF, fn).clear()
    fl2 = _FakeLoader(OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl2)
    getattr(AF, fn)(*args); getattr(AF, fn)(*args)
    assert fl2.n == 1


@pytest.mark.parametrize("fn,args", [("fetch_revenue", ("S3J",)), ("fetch_quarterly", ("S3K",))])
def test_outer_exception_not_cached_value_unchanged(monkeypatch, fn, args):
    fl = _FakeLoader(RuntimeError("boom"), OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl)
    assert getattr(AF, fn)(*args) == (None, "boom")           # 回傳值同修前 (None, str(e))
    assert getattr(AF, fn)(*args)[1] is None and fl.n == 2


def test_outer_cooldown_blocks_rerun_and_clear(monkeypatch):
    monkeypatch.setattr(AF._revenue_fail_cooldown, "seconds", 180.0)
    fl = _FakeLoader(FAIL, OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl)
    a, b = AF.fetch_revenue("S3L"), AF.fetch_revenue("S3L")
    assert a == b == (None, "inner failed") and fl.n == 1
    AF.fetch_revenue.clear()
    assert AF.fetch_revenue("S3L")[0] is not None


def test_outer_loader_without_flag_behaves_like_before(monkeypatch):
    """測試替身 loader 無 last_call_failed → 不當失敗（維持修前行為：照舊快取）。"""
    calls = {"n": 0}

    class Plain:
        def get_monthly_revenue(self, sid):
            calls["n"] += 1
            return None, "plain"
    monkeypatch.setattr(AF, "_get_loader", lambda: Plain())
    assert AF.fetch_revenue("S3M") == (None, "plain") == AF.fetch_revenue("S3M")
    assert calls["n"] == 1


def test_end_to_end_real_loader_failure_not_frozen_by_outer_cache(monkeypatch):
    """端到端：真 StockDataLoader.get_monthly_revenue 失敗 → 外層 fetch_revenue 也不凍結。"""
    sess = _Sess({"status": 402}, _rev_json())
    monkeypatch.setenv("FINMIND_TOKEN", "tok")
    monkeypatch.setattr(DL, "_bps_dl", lambda: sess)
    monkeypatch.setattr(DL, "_fetch_url_dl", lambda *a, **k: None)
    monkeypatch.setattr(AF, "_get_loader", lambda: _loader())
    with patch.object(FC, "finmind_get", _fm_empty):
        assert AF.fetch_revenue("S3N") == (None, MSG_REV)
        df, err = AF.fetch_revenue("S3N")
    assert err is None and df is not None


# ───────────────────── O1 #1563 SHOULD ─────────────────────
@pytest.mark.parametrize("meth,body,cd", [
    ("get_quarterly_data", "_get_quarterly_data_body", "_quarterly_fail_cooldown"),
    ("get_monthly_revenue", "_get_monthly_revenue_body", "_monthly_revenue_fail_cooldown"),
])
def test_real_wrapper_success_path_bumps_generation_race_guard(monkeypatch, meth, body, cd):
    """①走**真實 wrapper** 的成功路徑：A 失敗途中，B（同鍵）經 wrapper 成功 → wrapper 內 cooldown.success()
    令世代 +1 → A 之後 fail() 不得留紀錄。若 wrapper 漏呼叫 success()（變異）→ 留下紀錄 → 第三次呼叫被冷卻擋下 → 紅。"""
    monkeypatch.setattr(getattr(DL, cd), "seconds", 180.0)
    ld = _loader()
    state = {"n": 0}

    def fake_body(self, sid):
        state["n"] += 1
        if state["n"] == 1:
            nested = getattr(ld, meth)(sid)      # 同一時間另一呼叫（走真實 wrapper）成功
            assert nested[1] is None
            raise DL._CachedFailure((None, "boom"))
        return (pd.DataFrame({"x": [1]}), None)
    monkeypatch.setattr(DL.StockDataLoader, body, fake_body)
    # 第 1 次：外層失敗，但期間 nested 成功；第 2 次：不得被（過期世代的）失敗紀錄擋住
    assert getattr(ld, meth)("S3O") == (None, "boom")
    df, err = getattr(ld, meth)("S3O")
    assert err is None and state["n"] == 3     # 第三次 body 呼叫＝第 2 次公開呼叫真的重抓


def test_sdk_exception_with_dl_present_is_failure_not_cached():
    """②SDK 例外且 `dl` 非 None → 記為抓取失敗（不入快取，恢復後取得真值）；對照：dl is None（production）不算。"""
    up = {"ok": False}

    def fm_counted(dataset, **kw):
        return _rows() if up["ok"] else pd.DataFrame()

    def _rows():
        out = []
        for i, d in enumerate(["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31"]):
            q = f"Q{(i % 4) + 1}"
            out.append({"date": d, "type": q, "origin_name": "營業收入合計", "value": 1000 + i})
            out.append({"date": d, "type": q, "origin_name": "營業毛利（毛損）", "value": 300 + i})
        return pd.DataFrame(out)

    ld = _loader()
    ld.dl = MagicMock()
    ld.dl.taiwan_stock_financial_statement.side_effect = RuntimeError("sdk down")
    yf = MagicMock(); yf.quarterly_income_stmt = None; yf.quarterly_financials = None
    with patch.object(FC, "finmind_get", fm_counted), patch("yfinance.Ticker", return_value=yf):
        r1 = ld.get_quarterly_data("S3P")
        assert r1[0] is None and ld.get_quarterly_data.last_call_failed()   # 記為失敗
        up["ok"] = True
        r2 = ld.get_quarterly_data("S3P")                                   # 冷卻 0、不入快取 → 重抓
    assert r2[0] is not None and r2[1] is None


# ───────────────────── O1 #1564 追加守衛（A7／變異守） ─────────────────────
def _counting_loader(meth):
    """真實 loader 方法外包計數器（保留 last_call_failed），回 (loader替身, 計數 dict)。"""
    real = _loader()
    inner = getattr(real, meth)
    cnt = {"n": 0}

    def g(sid):
        cnt["n"] += 1
        return inner(sid)
    g.last_call_failed = inner.last_call_failed
    return type("L", (), {meth: staticmethod(g)})(), cnt


def test_a7_inner_cooldown_hit_sets_flag_outer_not_cached(monkeypatch):
    """A7：內層冷卻命中（不重打上游）時 last_call_failed 仍須為 True，外層 st.cache 才不會凍結失敗值。
    外層冷卻設 0（模擬外層退避已過／被清、內層仍在冷卻）→ 外層每次都須重跑本體（不得由 st.cache 回舊失敗值）。
    變異：拿掉 get_monthly_revenue 冷卻命中分支的 flag=True → 第 2 次起外層快取失敗值 → cnt 停在 1 → 紅。"""
    sess = _Sess({"status": 402}, _rev_json())
    monkeypatch.setenv("FINMIND_TOKEN", "tok")
    monkeypatch.setattr(DL, "_bps_dl", lambda: sess)
    monkeypatch.setattr(DL, "_fetch_url_dl", lambda *a, **k: None)
    ld, cnt = _counting_loader("get_monthly_revenue")
    monkeypatch.setattr(AF, "_get_loader", lambda: ld)
    monkeypatch.setattr(DL._monthly_revenue_fail_cooldown, "seconds", 180.0)
    monkeypatch.setattr(AF._revenue_fail_cooldown, "seconds", 0.0)
    ok_sess = _Sess(_rev_json())
    with patch.object(FC, "finmind_get", _fm_empty):
        r = [AF.fetch_revenue("A7Y")]
        # 同執行緒插入「另一檔成功」→ 旗標被重設為 False（stale flag 不得掩蓋缺口）
        monkeypatch.setattr(DL, "_bps_dl", lambda: ok_sess)
        assert DL.StockDataLoader.get_monthly_revenue.last_call_failed() is True
        assert _loader().get_monthly_revenue("A7OK")[0] is not None
        assert DL.StockDataLoader.get_monthly_revenue.last_call_failed() is False
        r += [AF.fetch_revenue("A7Y") for _ in range(2)]
    assert all(x == (None, MSG_REV) for x in r)
    assert cnt["n"] == 3 and sess.n == 1     # 外層每次重跑、上游只打 1 次（內層冷卻擋）


def test_a7_quarterly_inner_cooldown_hit_sets_flag(monkeypatch):
    """同 A7，季報：get_quarterly_data 冷卻命中仍須 flag=True。"""
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 180.0)
    monkeypatch.setattr(DL.StockDataLoader, "_get_quarterly_data_body",
                        lambda self, sid: (_ for _ in ()).throw(DL._CachedFailure((None, "q boom"))))
    ld = _loader()
    assert ld.get_quarterly_data("A7Q") == (None, "q boom") and ld.get_quarterly_data.last_call_failed()
    DL._last_call_failed_tl.quarterly = False          # 模擬同執行緒其他呼叫已重設旗標
    assert ld.get_quarterly_data("A7Q") == (None, "q boom") and ld.get_quarterly_data.last_call_failed()
    ld.get_quarterly_data.clear()


def test_monthly_finmind_get_failed_list_path_is_failure(monkeypatch):
    """finmind_get(failed=) 回報失敗且無資料 → 失敗（不入快取，恢復後重抓成功）。"""
    state = {"fail": True}

    def fm(dataset, *a, failed=None, **k):
        if state["fail"]:
            if failed is not None:
                failed.append(dataset)
            return pd.DataFrame()
        return pd.DataFrame({"date": ["2025-01-01"] * 14, "revenue": range(14),
                             "revenue_year": [2025] * 14, "revenue_month": [1] * 14})
    monkeypatch.setenv("FINMIND_TOKEN", "tok")
    monkeypatch.setattr(DL, "_bps_dl", lambda: _Sess({"status": 200, "data": []}))
    monkeypatch.setattr(DL, "_fetch_url_dl", lambda *a, **k: None)
    ld = _loader()
    with patch.object(FC, "finmind_get", fm):
        r1 = ld.get_monthly_revenue("FLST")
        assert r1[0] is None and ld.get_monthly_revenue.last_call_failed()
        state["fail"] = False
        r2 = ld.get_monthly_revenue("FLST")
    assert r2[0] is not None and not ld.get_monthly_revenue.last_call_failed()


def test_monthly_http_exception_sets_flag(monkeypatch):
    """FM-Rev 例外分支：RuntimeError → flag=True、不入快取。"""
    sess = _Sess(RuntimeError("down"), _rev_json())
    r = _run_rev(monkeypatch, sess, "EXFL", n=1)
    assert r[0][0] is None and DL._last_call_failed_tl.monthly is True
    assert _run_rev(monkeypatch, sess, "EXFL", n=1)[0][0] is not None


@pytest.mark.parametrize("fn,args,cd", [("fetch_revenue", ("S3S",), "_revenue_fail_cooldown"),
                                         ("fetch_quarterly", ("S3T",), "_quarterly_fail_cooldown")])
def test_outer_real_wrapper_success_bumps_generation(monkeypatch, fn, args, cd):
    """外層 wrapper 的 success() 守衛：失敗途中同鍵巢狀呼叫成功 → 之後失敗不得留紀錄（否則第 2 次公開呼叫被擋）。
    變異：刪 wrapper 內 cooldown.success() → 第 2 次呼叫被冷卻擋 → 紅。"""
    monkeypatch.setattr(getattr(AF, cd), "seconds", 180.0)
    body = AF._fetch_revenue_body if fn == "fetch_revenue" else AF._fetch_quarterly_body
    st = {"n": 0}
    real = getattr(AF, fn)

    def fake(*a, **k):
        st["n"] += 1
        if st["n"] == 1:
            assert real(*args)[1] is None          # 巢狀成功（走真 wrapper）
            raise AF._CachedFailure((None, "boom"))
        return (OK_DF.copy(), None)
    monkeypatch.setattr(AF, "_fetch_revenue_body" if fn == "fetch_revenue" else "_fetch_quarterly_body", fake)
    assert real(*args) == (None, "boom")
    assert real(*args)[1] is None and st["n"] == 3


def test_fetch_quarterly_clear_clears_cooldown(monkeypatch):
    monkeypatch.setattr(AF._quarterly_fail_cooldown, "seconds", 180.0)
    fl = _FakeLoader(FAIL, OK)
    monkeypatch.setattr(AF, "_get_loader", lambda: fl)
    a, b = AF.fetch_quarterly("S3U"), AF.fetch_quarterly("S3U")
    assert a == b and fl.n == 1
    AF.fetch_quarterly.clear()
    assert AF.fetch_quarterly("S3U")[0] is not None and fl.n == 2
