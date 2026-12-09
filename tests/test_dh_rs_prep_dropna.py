"""DH-RS-PREP-DROPNA（§3.3：dropna 必須 log 受影響筆數）：`rs_leader_screener._prep_close` 清理筆數紀錄。

只補觀測：被清掉 N>0 列才印一行（0 筆不印）；回傳 DataFrame 與修前逐格相同；大盤在逐檔路徑不重複印。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.compute.screener import rs_leader_screener as R

_TAG = "[rs_leader_screener/_prep_close]"


def _frame(vals, start="2026-01-01"):
    return pd.DataFrame({"close": vals}, index=pd.date_range(start, periods=len(vals)))


def _old_prep_close(df):
    """修前寫法（逐字，無 log）— 作為『回傳逐格相同』的對照。"""
    if df is None or len(df) == 0:
        return None
    _col = next((c for c in ("close", "Close", "CLOSE", "收盤價") if c in df.columns), None)
    if _col is None:
        return None
    out = df[[_col]].rename(columns={_col: "close"}).copy()
    try:
        _idx = pd.to_datetime(out.index)
        if getattr(_idx, "tz", None) is not None:
            _idx = _idx.tz_localize(None)
        out.index = _idx.normalize()
    except Exception:
        return None
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out["close"] = pd.to_numeric(out["close"], errors="coerce")
    out = out.dropna(subset=["close"])
    return out if len(out) else None


def _lines(capsys):
    return [ln for ln in capsys.readouterr().out.splitlines() if _TAG in ln]


def test_drop_n_rows_logs_one_line_with_correct_count(capsys):
    r = R._prep_close(_frame([1.0, np.nan, 3.0, np.nan, 5.0]), log_series="stock:2330")
    ls = _lines(capsys)
    assert len(ls) == 1 and "stock:2330" in ls[0] and "清掉 2 筆" in ls[0], ls
    assert len(r) == 3


def test_zero_drop_logs_nothing(capsys):
    R._prep_close(_frame([1.0, 2.0, 3.0]), log_series="stock:2330")
    assert _lines(capsys) == []


def test_no_log_series_is_silent(capsys):
    R._prep_close(_frame([1.0, np.nan, 3.0]))
    assert _lines(capsys) == []


@pytest.mark.parametrize("vals", [[1.0, np.nan, 3.0, np.nan], [1.0, 2.0, 3.0], [np.nan, np.nan], ["a", "2", None, "4"]])
def test_return_value_identical_to_before(vals):
    df = _frame(vals)
    new, old = R._prep_close(df, log_series="stock:x"), _old_prep_close(df)
    assert (new is None) == (old is None)
    if new is not None:
        pd.testing.assert_frame_equal(new, old)


def test_per_stock_scoring_logs_stock_but_not_market_per_call(capsys):
    n = 80
    mkt = _frame([100.0 + i for i in range(n)])
    mkt.iloc[3, 0] = np.nan                         # 大盤有 1 筆缺值
    st = _frame([50.0 + i for i in range(n)])
    st.iloc[5, 0] = np.nan
    st.iloc[6, 0] = np.nan                          # 個股 2 筆缺值
    R.score_rs_leader({"stock_id": "2330", "name": "x", "df": st}, mkt, lookback=60)
    ls = _lines(capsys)
    assert len(ls) == 1 and "stock:2330" in ls[0] and "清掉 2 筆" in ls[0], ls     # 大盤不在逐檔路徑重複印


def test_rank_logs_market_once_not_per_stock(capsys):
    n = 80
    mkt = _frame([100.0 + i for i in range(n)])
    mkt.iloc[3, 0] = np.nan
    stocks = [{"stock_id": str(1000 + k), "name": "x", "df": _frame([50.0 + i for i in range(n)])} for k in range(5)]
    R.rank_rs_leaders(stocks, mkt, lookback=60) if hasattr(R, "rank_rs_leaders") else None
    ls = _lines(capsys)
    assert len([x for x in ls if "^TWII" in x]) == 1, ls
    assert not any("stock:" in x for x in ls)       # 個股皆無缺值 → 不印


def test_market_interval_return_logs_once(capsys):
    mkt = _frame([100.0 + i for i in range(80)])
    mkt.iloc[3, 0] = np.nan
    R.market_interval_return(mkt, 60)
    ls = _lines(capsys)
    assert len(ls) == 1 and "^TWII" in ls[0]


def test_negative_control_without_logging_call_the_log_tests_would_fail(monkeypatch, capsys):
    monkeypatch.setattr(R, "log_na_drop", lambda *a, **k: None)
    R._prep_close(_frame([1.0, np.nan, 3.0]), log_series="stock:2330")
    assert _lines(capsys) == []                      # 拿掉 log ⇒ 與上方「有一行」的斷言矛盾（守衛有咬合力）
