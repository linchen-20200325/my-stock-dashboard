"""DH-NA-DROP-LOG-2:rs 彙總累加 + forward_test / cross_quarter_trends dropna 清理筆數 log(純觀測)。"""
from __future__ import annotations

import numpy as np
import pandas as pd

from shared.na_drop_log import na_drop_note
from src.compute.screener import cross_quarter_trends as cqt
from src.compute.screener import forward_test as ft
from src.compute.screener import rs_leader_screener as rs


def _df(closes):
    idx = pd.date_range("2026-01-01", periods=len(closes))
    return pd.DataFrame({"close": closes}, index=idx)


# ---- (a) 重複 stock_id 累加 ----
def test_prep_close_accumulates_same_series():
    d = {}
    rs._prep_close(_df([1, np.nan, np.nan, 4]), log_series="stock:X", drops=d)
    rs._prep_close(_df([np.nan, 2, 3]), log_series="stock:X", drops=d)
    assert d == {"stock:X": 3}


def test_prep_close_accumulate_mutation_overwrite_would_fail():
    d = {}
    rs._prep_close(_df([1, np.nan, np.nan]), log_series="s", drops=d)
    rs._prep_close(_df([1, np.nan]), log_series="s", drops=d)
    assert d["s"] == 3 and d["s"] != 1   # 覆寫版會得 1


# ---- (b) wording 參數:預設逐字不變 ----
def test_na_drop_note_default_wording_unchanged():
    b = pd.Series([1.0, np.nan], index=pd.to_datetime(["2026-01-01", "2026-01-02"]))
    a = b.dropna()
    n = na_drop_note(b, a, tag="t", series="S")
    assert "清掉 1 筆收盤為空值的列" in n
    assert "清掉 1 筆基準收盤為空值的列" in na_drop_note(b, a, tag="t", series="S", what="基準收盤")


# ---- forward_test:回傳 bit-identical + log ----
def _old_bench(close, cohorts):
    """變更前逐字副本(僅 dropna 位置)。"""
    if close is None or len(close) == 0:
        return {}
    s = pd.Series(close).dropna()
    if s.empty:
        return {}
    idx = pd.to_datetime(s.index, errors="coerce")
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    s = pd.Series(s.to_numpy(), index=idx).dropna().sort_index()
    if s.empty:
        return {}
    _cur = float(s.iloc[-1])
    if not (_cur > 0):
        return {}
    out = {}
    for c in cohorts:
        try:
            _d = pd.Timestamp(str(c))
        except (ValueError, TypeError):
            continue
        _prior = s[s.index <= _d]
        if _prior.empty:
            continue
        _entry = float(_prior.iloc[-1])
        if _entry > 0:
            out[str(c)] = _cur / _entry - 1.0
    return out


def test_benchmark_return_identical_and_logs(capsys):
    close = pd.Series([100.0, np.nan, 110.0, np.nan, 120.0],
                      index=pd.to_datetime(["2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05", "2026-01-06"]))
    co = ["2026-01-02", "2026-01-04", "2025-01-01", "bad"]
    new = ft.benchmark_returns_from_close(close, co)
    out = capsys.readouterr().out
    assert new == _old_bench(close, co)
    assert "清掉 2 筆基準收盤為空值的列" in out and "forward_test/benchmark_returns_from_close" in out


def test_benchmark_no_na_prints_nothing_and_identical(capsys):
    close = pd.Series([100.0, 110.0], index=pd.to_datetime(["2026-01-02", "2026-01-03"]))
    assert ft.benchmark_returns_from_close(close, ["2026-01-03"]) == _old_bench(close, ["2026-01-03"])
    assert capsys.readouterr().out == ""


def test_benchmark_edge_inputs_identical(capsys):
    for c in (None, pd.Series([], dtype=float), pd.Series([np.nan, np.nan], index=pd.to_datetime(["2026-01-02", "2026-01-03"]))):
        assert ft.benchmark_returns_from_close(c, ["2026-01-03"]) == _old_bench(c, ["2026-01-03"]) == {}
    capsys.readouterr()


# ---- cross_quarter_trends:回傳 bit-identical + log ----
def _quarters():
    rows = []
    for y, s_ in ((114, 1), (114, 2), (114, 3), (114, 4)):
        rows.append(dict(stock_id="2330", revenue=100.0 * s_, gross_profit=50.0 * s_, op_income=30.0 * s_,
                         total_assets=1000.0, total_liab=400.0, roc_year=y, season=s_))
    bad = dict(stock_id="2330", revenue=1.0, gross_profit=1.0, op_income=1.0, total_assets=1.0,
               total_liab=1.0, roc_year=None, season=None)
    return pd.DataFrame(rows), pd.DataFrame(rows + [bad, dict(bad, season=2)])


def test_cross_quarter_result_identical_with_na_rows_and_logs(capsys):
    clean, dirty = _quarters()
    r_clean = cqt.compute_cross_quarter_trends(clean)
    capsys.readouterr()
    r_dirty = cqt.compute_cross_quarter_trends(dirty)
    out = capsys.readouterr().out
    pd.testing.assert_frame_equal(r_clean, r_dirty)   # 髒列被清掉,結果與乾淨輸入相同(行為未變)
    assert "清掉 2 筆期別(roc_year/season)為空值的列" in out
    assert "cross_quarter_trends/compute_cross_quarter_trends" in out


def test_cross_quarter_clean_input_prints_nothing(capsys):
    clean, _ = _quarters()
    cqt.compute_cross_quarter_trends(clean)
    assert capsys.readouterr().out == ""


# ---- W-FT-BENCH-NAT:NaT 索引列不得被當最新現價 ----
def _nat_series():
    return pd.Series(np.arange(1.0, 11.0),
                     index=pd.Index([pd.NaT] + list(pd.date_range("2026-01-01", periods=9))))


def test_benchmark_nat_index_row_not_used_as_latest(capsys):
    r = ft.benchmark_returns_from_close(_nat_series(), ["2026-01-04"])
    out = capsys.readouterr().out
    assert r == {"2026-01-04": 1.0}          # 修前為 -0.8(NaT 列值 1 被當現價)
    assert "清掉 1 筆日期索引為空值的列" in out


def test_benchmark_nat_equals_prefiltered_input():
    s = _nat_series()
    co = ["2026-01-04", "2026-01-09", "2025-01-01"]
    assert ft.benchmark_returns_from_close(s, co) == ft.benchmark_returns_from_close(s[s.index.notna()], co)


def test_benchmark_all_nat_index_returns_empty():
    s = pd.Series([1.0, 2.0], index=pd.Index([pd.NaT, pd.NaT]))
    assert ft.benchmark_returns_from_close(s, ["2026-01-04"]) == {}


def test_benchmark_identical_to_old_when_no_nat_many_shapes(capsys):
    d = pd.date_range("2026-01-01", periods=12)
    cases = [
        pd.Series(np.linspace(10, 20, 12), index=d),
        pd.Series(np.linspace(10, 20, 12), index=d.tz_localize("Asia/Taipei")),
        pd.Series(np.linspace(10, 20, 12), index=[str(x.date()) for x in d]),
        pd.Series(np.linspace(10, 20, 12), index=d[::-1]),                 # 亂序
        pd.Series(list(np.linspace(10, 20, 11)) + [np.nan], index=d),      # 值 NaN
        pd.Series([5.0] * 6 + [6.0] * 6, index=list(d[:6]) + list(d[:6])),  # 重複索引
    ]
    co = ["2026-01-01", "2026-01-05", "2026-01-12", "2025-01-01", "bad"]
    for c in cases:
        assert ft.benchmark_returns_from_close(c, co) == _old_bench(c, co)
    capsys.readouterr()


# ---- O1 SHOULD①:非正值收盤、僅 season 空 ----
def test_benchmark_nonpositive_prices_behavior_pinned():
    d = pd.date_range("2026-01-01", periods=5)
    # 最新收盤 <=0 → {}(不猜);cohort 當日進場價 <=0 → 該 cohort 不放 key
    assert ft.benchmark_returns_from_close(pd.Series([10, 10, 10, 10, 0.0], index=d), ["2026-01-02"]) == {}
    assert ft.benchmark_returns_from_close(pd.Series([10, 10, 10, 10, -3.0], index=d), ["2026-01-02"]) == {}
    r = ft.benchmark_returns_from_close(pd.Series([0.0, 8.0, 10.0, 10.0, 12.0], index=d), ["2026-01-01", "2026-01-03"])
    assert r == {"2026-01-03": 12.0 / 10.0 - 1.0}   # 進場價 0 的 cohort 被略過


def test_cross_quarter_season_only_nan_rows_are_dropped(capsys):
    clean, _ = _quarters()
    bad = dict(stock_id="2330", revenue=1.0, gross_profit=1.0, op_income=1.0, total_assets=1.0,
               total_liab=1.0, roc_year=115, season=None)    # 僅 season 空
    dirty = pd.concat([clean, pd.DataFrame([bad])], ignore_index=True)
    r_clean = cqt.compute_cross_quarter_trends(clean)
    capsys.readouterr()
    r_dirty = cqt.compute_cross_quarter_trends(dirty)
    out = capsys.readouterr().out
    pd.testing.assert_frame_equal(r_clean, r_dirty)
    assert "清掉 1 筆期別(roc_year/season)為空值的列" in out
