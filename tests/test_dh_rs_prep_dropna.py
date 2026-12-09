"""DH-RS-PREP-DROPNA（§3.3：dropna 必須 log 受影響筆數）：`rs_leader_screener._prep_close` 清理筆數紀錄。

只補觀測：批次路徑（rank_rs_leaders）結束時**一行彙總**（不逐檔）；單檔直接呼叫＝一檔的批次，印一行；0 筆不印；
回傳 DataFrame 與修前逐格相同（含 0／負值／重複索引／tz-aware 變體）。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.compute.screener import rs_leader_screener as R

_TAG = "[rs_leader_screener/_prep_close]"
_SUM = "缺值清理彙總"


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


def _variants():
    base = [1.0, np.nan, 3.0, np.nan, 5.0]
    yield "nan_mix", _frame(base)
    yield "clean", _frame([1.0, 2.0, 3.0])
    yield "all_nan", _frame([np.nan, np.nan])
    yield "strings", _frame(["a", "2", None, "4"])
    yield "zero_and_negative", _frame([0.0, -1.0, np.nan, 4.0])     # 0／負值必須原樣保留（M6：不得多丟非正 close）
    dup = _frame([1.0, 2.0, np.nan, 4.0])
    dup.index = pd.DatetimeIndex(["2026-01-01", "2026-01-01", "2026-01-02", "2026-01-03"])
    yield "duplicate_index", dup
    tz = _frame([1.0, np.nan, 3.0])
    tz.index = tz.index.tz_localize("Asia/Taipei")
    yield "tz_aware", tz
    up = pd.DataFrame({"Close": [1.0, np.nan, 3.0]}, index=pd.date_range("2026-01-01", periods=3))
    yield "capital_close_col", up
    yield "unsorted", _frame([3.0, 2.0, np.nan, 1.0]).iloc[::-1]


@pytest.mark.parametrize("name,df", list(_variants()), ids=[n for n, _ in _variants()])
def test_return_value_identical_to_before_all_exits(name, df):
    old = _old_prep_close(df)
    for kw in ({}, {"log_series": "stock:x"}, {"log_series": "stock:x", "drops": {}}):
        new = R._prep_close(df, **kw)
        assert (new is None) == (old is None), (name, kw)
        if new is not None:
            pd.testing.assert_frame_equal(new, old)


def test_nonpositive_close_is_kept_not_dropped():
    r = R._prep_close(_frame([0.0, -1.0, 3.0]), log_series="stock:x", drops={})
    assert list(r["close"]) == [0.0, -1.0, 3.0]


def _stocks(n, nan_each=True, start=0):
    m = 80
    out = []
    for k in range(n):
        d = _frame([50.0 + i for i in range(m)])
        if nan_each:
            d.iloc[-1, 0] = np.nan                    # 每檔 1 個尾端 NaN
        out.append({"stock_id": str(1000 + start + k), "name": "x", "df": d})
    return out


def _mkt(nan=True):
    d = _frame([100.0 + i for i in range(80)])
    if nan:
        d.iloc[3, 0] = np.nan
    return d


def test_rank_300_stocks_prints_exactly_one_summary_line(capsys):
    R.rank_rs_leaders(_stocks(300), _mkt(), lookback=60)
    ls = _lines(capsys)
    assert len(ls) == 1, len(ls)                       # 修前版本印 300＋行
    assert _SUM in ls[0] and "300 檔中 300 檔" in ls[0] and "共 300 筆" in ls[0] and "大盤 ^TWII 清 1 筆" in ls[0], ls[0]


def test_rank_no_drops_prints_nothing(capsys):
    R.rank_rs_leaders(_stocks(20, nan_each=False), _mkt(nan=False), lookback=60)
    assert _lines(capsys) == []


def test_rank_summary_counts_only_stocks_with_drops(capsys):
    stocks = _stocks(10, nan_each=False)
    for k in (2, 7):
        stocks[k]["df"].iloc[-1, 0] = np.nan
        stocks[k]["df"].iloc[-2, 0] = np.nan
    R.rank_rs_leaders(stocks, _mkt(nan=False), lookback=60)
    ls = _lines(capsys)
    assert len(ls) == 1 and "10 檔中 2 檔" in ls[0] and "共 4 筆" in ls[0] and "大盤" not in ls[0], ls
    assert "stock:1002×2" in ls[0] and "stock:1007×2" in ls[0]


def test_direct_score_rs_leader_is_one_stock_batch_prints_one_line(capsys):
    st = _stocks(1)[0]
    R.score_rs_leader(st, _mkt(), lookback=60)
    ls = _lines(capsys)
    assert len(ls) == 1 and "stock:1000" in ls[0] and "清掉 1 筆" in ls[0], ls     # 單檔直接呼叫：個股一行；大盤不在此印


def test_market_interval_return_and_count_insufficient_print_nothing(capsys):
    R.market_interval_return(_mkt(), 60)
    R.count_insufficient(_stocks(5), _mkt(), lookback=60)
    assert _lines(capsys) == []


def test_rank_result_identical_with_and_without_logging(monkeypatch):
    stocks, mkt = _stocks(30), _mkt()
    with_log = R.rank_rs_leaders(stocks, mkt, lookback=60, beat_only=False)
    monkeypatch.setattr(R, "_emit_drop_summary", lambda *a, **k: None)
    monkeypatch.setattr(R, "log_na_drop", lambda *a, **k: None)
    without = R.rank_rs_leaders(stocks, mkt, lookback=60, beat_only=False)
    assert [r.to_row() for r in with_log] == [r.to_row() for r in without]


def test_mutation_summary_removed_means_no_line(monkeypatch, capsys):
    """與上方「恰一行」成對：把彙總拿掉 ⇒ 0 行（證明斷言真的在守這個輸出，不是空轉）。"""
    R.rank_rs_leaders(_stocks(5), _mkt(), lookback=60)
    assert len(_lines(capsys)) == 1
    monkeypatch.setattr(R, "_emit_drop_summary", lambda *a, **k: None)
    R.rank_rs_leaders(_stocks(5), _mkt(), lookback=60)
    assert _lines(capsys) == []


def test_summary_helper_top_n_and_silence(capsys):
    from shared.na_drop_log import log_na_drop_summary
    log_na_drop_summary(tag="t", n_series=3, dropped_by_series={})
    assert capsys.readouterr().out == ""
    log_na_drop_summary(tag="t", n_series=9, dropped_by_series={f"s{i}": i + 1 for i in range(8)}, top_n=3)
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1 and "9 檔中 8 檔" in out[0] and "共 36 筆" in out[0] and "s7×8、s6×7、s5×6 …" in out[0], out
