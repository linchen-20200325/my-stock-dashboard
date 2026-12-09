"""XV-M3-S2（40·§1.A-3 (a)(b)）：`StockDataLoader.get_quarterly_data` 的「抓取失敗」不得被 st.cache_data
凍結 TTL_3DAY（3 天），且失敗後冷卻期內同鍵不重打上游。

只改「失敗」的快取／退避：回傳 `(df|None, err|None)` 的型別與文案、成功值、TTL 一律不變。
確定性結果（全來源確定回空、欄位結構不符、查無有效季度）照舊快取。
取捨（PR 描述亦載）：函式內任何例外（含解析類例外）一律視為失敗而不入快取，成本＝該檔至多每 180 秒重算一次。
負控：每個失敗案例旁有「確定性結果仍快取」對照案例；對修前碼重跑，失敗案例會失敗（見 PR 描述紀錄）。
另含 O1 於 #1558 的 SHOULD／NIT：cooldown.success() 競態路徑守衛（S2 與 S1 包裝各一）與跨執行緒案例。
"""
from __future__ import annotations

import threading
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import src.data.core.data_loader as DL
import src.data.core.finmind_client as FC

ERR_NO_DATA = "季財報：所有來源（FinMind/yfinance）均無資料"


def _rows():
    """5 個季末 × 營收／毛利兩科目（一般公司；type 為 Q1..Q4）。"""
    out = []
    for i, d in enumerate(["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31"]):
        q = f"Q{(i % 4) + 1}"
        out.append({"date": d, "type": q, "origin_name": "營業收入合計", "value": 1000 + i, "stock_id": "x"})
        out.append({"date": d, "type": q, "origin_name": "營業毛利（毛損）", "value": 300 + i, "stock_id": "x"})
    return pd.DataFrame(out)


class _Fm:
    """finmind_get 替身：依序回應；可模擬「確定失敗」（寫入 failed）與「真空表」。"""

    def __init__(self, *kinds):
        self.kinds, self.n = list(kinds), 0

    def __call__(self, dataset, **kw):
        k = self.kinds[min(self.n, len(self.kinds) - 1)]
        self.n += 1
        if k == "ok":
            return _rows()
        if k == "fail":
            if kw.get("failed") is not None:
                kw["failed"].append(f"{dataset}: HTTP=200 status=402")
            return pd.DataFrame()
        if k == "boom":
            raise RuntimeError("down")
        return pd.DataFrame()   # "empty"


def _yf_none():
    t = MagicMock()
    t.quarterly_income_stmt = None
    t.quarterly_financials = None
    return t


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    DL.StockDataLoader.get_quarterly_data.clear()
    if hasattr(DL, "_quarterly_fail_cooldown"):   # 修前版本無此物件（負控重跑用）
        monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 0.0)   # 預設冷卻 0：恢復案例可立即重抓
    yield
    DL.StockDataLoader.get_quarterly_data.clear()


def _loader():
    ld = DL.StockDataLoader.__new__(DL.StockDataLoader)
    ld.dl = None     # production 無 FinMind SDK
    return ld


def _run(fm, sid, yf=_yf_none, n=2):
    ld = _loader()
    with patch.object(FC, "finmind_get", fm), patch("yfinance.Ticker", side_effect=lambda *a, **k: yf()):
        return [ld.get_quarterly_data(sid) for _ in range(n)]


# ───────────────────────── 失敗不入快取，恢復後取得真值 ─────────────────────────
@pytest.mark.parametrize("bad", ["fail", "boom"], ids=["402_transient", "exception"])
def test_finmind_failure_with_empty_other_sources_not_cached_then_recovers(bad):
    fm = _Fm(bad, bad, "ok")      # 第一次呼叫打 2 個 dataset 皆失敗；第二次呼叫第一個 dataset 成功
    r1, r2 = _run(fm, "S2A" + bad)
    assert r1[0] is None and ERR_NO_DATA in r1[1]          # 失敗回傳值型別／文案與修前相同
    assert r2[0] is not None and len(r2[0]) > 0 and r2[1] is None   # 恢復後取得真值，不是被凍結的失敗


def test_true_empty_all_sources_still_cached_control():
    """FinMind 200＋空 list（不寫 failed）、yfinance 無資料 → 確定性：照常快取。"""
    fm = _Fm("empty", "empty", "ok")
    r1, r2 = _run(fm, "S2B")
    assert r1[0] is None and r2[0] is None and r1 == r2
    assert fm.n == 2          # 第一次呼叫 2 個 dataset；第二次來自快取，沒有再打


def test_yfinance_exception_with_empty_finmind_not_cached():
    def boom():
        raise RuntimeError("yf down")
    fm = _Fm("empty", "empty", "ok")
    r1, r2 = _run(fm, "S2C", yf=boom)
    assert r1[0] is None
    assert r2[0] is not None        # 冷卻 0 → 重抓；FinMind 恢復


def test_success_is_cached_control():
    fm = _Fm("ok")
    r1, r2 = _run(fm, "S2D")
    assert r1[0] is not None and r2[0] is not None
    assert fm.n == 1


def test_deterministic_structure_negative_still_cached_control():
    """欄位不足（:1238 類）屬確定性結果：照舊快取。"""
    bad_cols = pd.DataFrame([{"date": "2025-03-31", "foo": 1}])
    calls = {"n": 0}

    def fm(dataset, **kw):
        calls["n"] += 1
        return bad_cols
    r1, r2 = _run(fm, "S2E")
    assert r1[0] is None and "欄位不足" in r1[1] and r1 == r2
    assert calls["n"] == 1


def test_parse_exception_treated_as_failure_not_cached():
    """取捨：解析類例外（外層 except）一律視為失敗＝不入快取（回傳值仍 `(None, '載入錯誤: …')`）。"""
    ld = _loader()
    with patch.object(FC, "finmind_get", _Fm("ok")), \
            patch("yfinance.Ticker", side_effect=lambda *a, **k: _yf_none()), \
            patch("pandas.DataFrame.pivot_table", side_effect=ValueError("bad parse")):
        r1 = ld.get_quarterly_data("S2F")
    assert r1[0] is None and r1[1].startswith("載入錯誤: bad parse")
    # 失敗不入快取：撤掉替身後（冷卻 0）同鍵重抓即得真值
    with patch.object(FC, "finmind_get", _Fm("ok")), patch("yfinance.Ticker", side_effect=lambda *a, **k: _yf_none()):
        r2 = ld.get_quarterly_data("S2F")
    assert r2[0] is not None and r2[1] is None


# ───────────────────────── 退避冷卻／clear／隔離 ─────────────────────────
def test_cooldown_blocks_refetch_other_symbol_unaffected_and_clear_resets(monkeypatch):
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 180.0)
    fm = _Fm("fail", "fail", "ok", "ok", "ok")
    ld = _loader()
    with patch.object(FC, "finmind_get", fm), patch("yfinance.Ticker", side_effect=lambda *a, **k: _yf_none()):
        a1 = ld.get_quarterly_data("S2G")
        n_after_first = fm.n                                  # 2（兩個 dataset 各一次）
        a2 = ld.get_quarterly_data("S2G")                    # 冷卻中：不重打、回同一份失敗值
        assert fm.n == n_after_first and a1 == a2
        b = ld.get_quarterly_data("S2G_OTHER")               # 跨標的互不影響
        assert b[0] is not None
        DL.StockDataLoader.get_quarterly_data.clear()        # clear 同清退避
        a3 = ld.get_quarterly_data("S2G")
        assert a3[0] is not None


# ───────────────────────── O1 SHOULD／NIT（#1558）─────────────────────────
def test_success_race_stale_failure_not_recorded_quarterly(monkeypatch):
    """競態路徑：A 失敗途中，B 對同鍵成功（success() 令世代 +1）；A 之後寫失敗時世代已變 → 不得留下失敗紀錄。"""
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 180.0)
    ld = _loader()
    state = {"n": 0}

    def fake_body(self, sid):
        state["n"] += 1
        if state["n"] == 1:
            DL._quarterly_fail_cooldown.success(str(sid))      # 同一時間另一呼叫成功
            raise DL._CachedFailure((None, "boom"))
        return (pd.DataFrame({"x": [1]}), None)
    monkeypatch.setattr(DL.StockDataLoader, "_get_quarterly_data_body", fake_body)
    assert ld.get_quarterly_data("S2H") == (None, "boom")      # A 照常回失敗值
    df, err = ld.get_quarterly_data("S2H")                      # 未被冷卻擋下：直接重抓到成功
    assert err is None and state["n"] == 2


def test_success_race_stale_failure_not_recorded_s1_wrapper(monkeypatch):
    monkeypatch.setattr(DL._industry_fail_cooldown, "seconds", 180.0)
    DL.fetch_industry_category.clear()
    seq = {"n": 0}

    def get(*a, **k):
        seq["n"] += 1
        r = MagicMock()
        if seq["n"] == 1:
            DL._industry_fail_cooldown.success("S2I")           # 他人先成功 → 世代 +1
            r.status_code = 500
            r.json.return_value = {}
        else:
            r.status_code = 200
            r.json.return_value = {"status": 200, "data": [{"industry_category": "半導體業"}]}
        return r
    with patch("requests.get", get):
        assert DL.fetch_industry_category("S2I") == ""           # 失敗回傳值不變
        assert DL.fetch_industry_category("S2I") == "半導體業"    # 世代已變 → 沒留失敗紀錄 → 不被冷卻擋
    DL.fetch_industry_category.clear()


def test_threads_failure_same_key_all_get_failure_value_and_cooldown_holds(monkeypatch):
    """跨執行緒：同鍵並行失敗，每緒都拿到同一份失敗值、不 raise；其後冷卻期內不再打上游。"""
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 180.0)
    fm = _Fm("fail")
    ld = _loader()
    out, errs = [], []
    barrier = threading.Barrier(6)

    def work():
        try:
            barrier.wait(timeout=5)
            out.append(ld.get_quarterly_data("S2J"))
        except Exception as e:      # noqa: BLE001
            errs.append(e)
    with patch.object(FC, "finmind_get", fm), patch("yfinance.Ticker", side_effect=lambda *a, **k: _yf_none()):
        ts = [threading.Thread(target=work) for _ in range(6)]
        [t.start() for t in ts]
        [t.join(timeout=20) for t in ts]
        n_after = fm.n
        again = ld.get_quarterly_data("S2J")
        assert fm.n == n_after          # 冷卻期內不重打
    assert not errs and len(out) == 6
    assert all(o[0] is None and ERR_NO_DATA in o[1] for o in out) and again == out[0]
