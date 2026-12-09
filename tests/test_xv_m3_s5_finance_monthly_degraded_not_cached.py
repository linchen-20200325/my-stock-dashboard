"""XV-M3-S5（40·§1.A-3 (a)(b)）：`get_quarterly_data` 金融股分支遇「月營收失敗／空 df／欄位不符／加總例外」時，
結果退化為財報原始營收（甚至 `是否金融股=False`）——修前被當成功快取 TTL_3DAY。現改為：回傳值不變、不入 st.cache_data、
冷卻期內回同一份；月營收可用時照舊（早退 qsum／月加總覆蓋）並快取。一般股不受影響。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import src.data.core.data_loader as DL
import src.data.core.finmind_client as FC


def _rows_general():
    out = []
    for i, d in enumerate(["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31"]):
        q = f"Q{(i % 4) + 1}"
        out.append({"date": d, "type": q, "origin_name": "營業收入合計", "value": 1000 + i, "stock_id": "x"})
        out.append({"date": d, "type": q, "origin_name": "營業毛利（毛損）", "value": 300 + i, "stock_id": "x"})
    return pd.DataFrame(out)


def _rows_finance_proxy():
    """無一般營收欄位、僅金融代理欄位（利息淨收益）＋稅後淨利 → 由欄位判定為金融股（第二判定路徑）。"""
    out = []
    for i, d in enumerate(["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31"]):
        q = f"Q{(i % 4) + 1}"
        out.append({"date": d, "type": q, "origin_name": "利息淨收益", "value": 500 + i, "stock_id": "x"})
        out.append({"date": d, "type": q, "origin_name": "本期稅後淨利", "value": 100 + i, "stock_id": "x"})
    return pd.DataFrame(out)


def _monthly_ok():
    return (pd.DataFrame({"date": pd.date_range("2025-01-01", periods=15, freq="MS"),
                          "revenue": [100.0 + i for i in range(15)]}), None)


class _Fm:
    def __init__(self, rows):
        self.rows, self.n = rows, 0

    def __call__(self, dataset, **kw):
        self.n += 1
        return self.rows()


class _BadCopy:
    empty = False

    def copy(self):
        raise RuntimeError("sum boom")


def _yf_none():
    t = MagicMock()
    t.quarterly_income_stmt = None
    t.quarterly_financials = None
    return t


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    DL.StockDataLoader.get_quarterly_data.clear()
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 0.0)
    yield
    DL.StockDataLoader.get_quarterly_data.clear()


def _loader():
    ld = DL.StockDataLoader.__new__(DL.StockDataLoader)
    ld.dl = None
    return ld


def _patch_monthly(monkeypatch, state):
    """state['m'] 為 callable → 回傳 (df, err)。"""
    def fake(self, sid):
        state["calls"] = state.get("calls", 0) + 1
        return state["m"]()
    monkeypatch.setattr(DL.StockDataLoader, "get_monthly_revenue", fake, raising=True)


def _call(fm, sid, n=1):
    ld = _loader()
    with patch.object(FC, "finmind_get", fm), patch("yfinance.Ticker", side_effect=lambda *a, **k: _yf_none()):
        return [ld.get_quarterly_data(sid) for _ in range(n)]


BAD_MONTHLY = {
    "err": lambda: (None, "月營收：所有來源均失敗（MOPS/FinMind）"),
    "none_df": lambda: (None, None),
    "empty_df": lambda: (pd.DataFrame(), None),
    "bad_cols": lambda: (pd.DataFrame({"foo": [1]}), None),
    "sum_exc": lambda: (_BadCopy(), None),
}


@pytest.mark.parametrize("kind", list(BAD_MONTHLY))
def test_finance_early_branch_monthly_bad_not_cached_then_recovers(monkeypatch, kind):
    st = {"m": BAD_MONTHLY[kind]}
    _patch_monthly(monkeypatch, st)
    fm = _Fm(_rows_general)
    a = _call(fm, "2881")[0]
    assert a[1] is None and a[0] is not None and bool(a[0]["是否金融股"].iloc[0]) is False   # 值同修前（退化）
    n1 = fm.n
    st["m"] = _monthly_ok
    b = _call(fm, "2881")[0]
    assert fm.n > n1                                   # 第二次重抓（未凍結 3 天）
    assert b[1] is None and bool(b[0]["是否金融股"].iloc[0]) is True and b[0]["毛利率"].isna().all()


def test_finance_success_cached_control(monkeypatch):
    st = {"m": _monthly_ok}
    _patch_monthly(monkeypatch, st)
    fm = _Fm(_rows_general)
    _call(fm, "2882")
    n1 = fm.n
    _call(fm, "2882")
    assert fm.n == n1                                  # 早退 qsum 成功 → 快取


def test_general_stock_never_degraded_cached_control(monkeypatch):
    st = {"m": BAD_MONTHLY["err"]}
    _patch_monthly(monkeypatch, st)
    fm = _Fm(_rows_general)
    _call(fm, "2330")
    n1 = fm.n
    _call(fm, "2330")
    assert fm.n == n1 and st.get("calls", 0) == 0      # 一般股不碰月營收、照舊快取


def test_second_path_finance_by_columns_monthly_bad_not_cached(monkeypatch):
    """非 28/58 開頭、由欄位判定為金融股 → 第二路徑月營收失敗亦不快取；恢復後以月加總覆蓋並快取。"""
    st = {"m": BAD_MONTHLY["err"]}
    _patch_monthly(monkeypatch, st)
    fm = _Fm(_rows_finance_proxy)
    a = _call(fm, "9999")[0]
    assert a[1] is None and a[0] is not None and bool(a[0]["是否金融股"].iloc[0]) is True
    n1 = fm.n
    st["m"] = _monthly_ok
    b = _call(fm, "9999")[0]
    assert fm.n > n1 and b[1] is None
    n2 = fm.n
    _call(fm, "9999")
    assert fm.n == n2                                  # 恢復後成功 → 快取


def test_cooldown_blocks_refetch(monkeypatch):
    monkeypatch.setattr(DL._quarterly_fail_cooldown, "seconds", 180.0)
    st = {"m": BAD_MONTHLY["err"]}
    _patch_monthly(monkeypatch, st)
    fm = _Fm(_rows_general)
    a = _call(fm, "2884")[0]
    n1 = fm.n
    b = _call(fm, "2884")[0]
    assert fm.n == n1 and a[1] is None and b[1] is None and len(a[0]) == len(b[0])


def test_degraded_sets_last_call_failed_for_outer_cache(monkeypatch):
    """退化結果須令外層 fetch_quarterly 也不快取（last_call_failed 為真）。"""
    st = {"m": BAD_MONTHLY["err"]}
    _patch_monthly(monkeypatch, st)
    _call(_Fm(_rows_general), "2885")
    assert DL.StockDataLoader.get_quarterly_data.last_call_failed() is True
