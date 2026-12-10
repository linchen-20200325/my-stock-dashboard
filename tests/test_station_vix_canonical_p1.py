"""tests/test_station_vix_canonical_p1.py — Q6 Phase 1：F 路徑 `_latest_vix_close` 委派 `shared.vix_canonical`。

守的是（AI2 核可條件）：
  1. 映射保持現行比較結果：OK→全精度 float；MISSING／RANGE→None；±inf 原值外流（交 Z51／Z52）；NaN 末筆回退前值；盤中棒保留（policy=keep）
  2. 新增 fail-closed（單調加嚴）：INVALID_FUTURE（棒日期>美東今日）／INVALID_DUPLICATE（同日值不同）→ None（修前照用末值）
  3. LINE 只走既有缺值路徑／既有字樣（None → `_vix_line` 既有「抓取失敗，不給建議」）
  4. 邊界表 19.96／19.99／29.94／29.99／100／100.01／0／-1／NaN／inf
  5. 突變：拿掉 FUTURE／DUPLICATE 映射、policy 改 drop、inf 轉 None → 被偵測
全程離線 fixture；patch 取數函式不用 raising=False。
"""
from __future__ import annotations

import datetime as dt
import math

import numpy as np
import pandas as pd
import pytest

import src.services.dividend_station_service as svc


def _patch(monkeypatch, s):
    monkeypatch.setattr("src.data.macro.macro_core.fetch_yf_close", lambda t, range_="6mo": s)


def _dti(vals, end=None, tz_days=0):
    """DatetimeIndex（UTC-naive，市場開盤時刻，與 fetch_yf_close 同形）：最後一棒日期＝今天（UTC）−tz_days。"""
    end = end or (pd.Timestamp.now("UTC").tz_localize(None).normalize() + pd.Timedelta(hours=14, minutes=30)
                  - pd.Timedelta(days=tz_days + 1))     # 預設＝昨天：避開在途／未來邊界
    idx = [end - pd.Timedelta(days=len(vals) - 1 - i) for i in range(len(vals))]
    return pd.Series(vals, index=pd.DatetimeIndex(idx), dtype=float)


# ── 1. 邊界表（含 #1614 全部 case）────────────────────────────────────────────
@pytest.mark.parametrize("last,expect", [
    (19.96, 19.96), (19.99, 19.99), (29.94, 29.94), (29.99, 29.99), (100.0, 100.0), (0.01, 0.01),
    (24.456789, 24.456789),                              # 全精度，不 round
    (100.01, None), (0.0, None), (-0.0, None), (-1.0, None), (500.0, None),
])
@pytest.mark.parametrize("strict", [False, True])
def test_boundary_table(monkeypatch, last, expect, strict):
    _patch(monkeypatch, _dti([20.0, 21.0, last]))
    assert svc.fetch_vix(strict=strict) == expect


@pytest.mark.parametrize("last", [float("inf"), float("-inf")])
def test_inf_still_leaks_raw(monkeypatch, last):
    _patch(monkeypatch, _dti([20.0, last]))
    out = svc.fetch_vix()
    assert out == last                                     # 原值外流（交 Z51／Z52），不轉 None


def test_nan_last_falls_back_to_previous(monkeypatch):
    _patch(monkeypatch, _dti([20.0, 21.5, float("nan")]))
    assert svc.fetch_vix() == 21.5                         # 現行語意（已知殘留，另案觀察）


@pytest.mark.parametrize("s", [pd.Series(dtype=float), None, pd.Series([float("nan"), float("nan")])])
def test_missing_is_none(monkeypatch, s):
    _patch(monkeypatch, s)
    assert svc.fetch_vix() is None


# ── 2. 新增 fail-closed ──────────────────────────────────────────────────────
def test_future_bar_is_none(monkeypatch):
    far = pd.Timestamp.now("UTC").tz_localize(None).normalize() + pd.Timedelta(days=5)
    _patch(monkeypatch, _dti([20.0, 21.0, 22.0], end=far))
    assert svc.fetch_vix() is None                         # 修前：照用 22.0


def test_duplicate_same_day_different_values_is_none(monkeypatch):
    t = pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=3) + pd.Timedelta(hours=14)
    s = pd.Series([20.0, 25.0], index=pd.DatetimeIndex([t, t + pd.Timedelta(hours=1)]))
    _patch(monkeypatch, s)
    assert svc.fetch_vix() is None                         # 修前：照用 25.0


def test_duplicate_same_day_same_value_dedups(monkeypatch):
    t = pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=3) + pd.Timedelta(hours=14)
    s = pd.Series([20.0, 20.0], index=pd.DatetimeIndex([t, t + pd.Timedelta(hours=1)]))
    _patch(monkeypatch, s)
    assert svc.fetch_vix() == 20.0


def test_inprogress_bar_is_kept(monkeypatch):
    """policy=keep：盤中（美東今日、收盤前）棒仍被採用＝現行行為（DH-INTRADAY 的 VIX 部分未解，另案）。"""
    from zoneinfo import ZoneInfo
    et_today = dt.datetime.now(ZoneInfo("America/New_York")).date()
    ts = pd.Timestamp(et_today) + pd.Timedelta(hours=14, minutes=30)
    prev = ts - pd.Timedelta(days=1)
    _patch(monkeypatch, pd.Series([20.0, 23.0], index=pd.DatetimeIndex([prev, ts])))
    assert svc.fetch_vix() == 23.0


def test_non_datetime_index_behaves_like_before(monkeypatch):
    """無日期資訊（RangeIndex）：不做 PIT／重複判定，只取末筆做範圍檢查（等同修前）。"""
    _patch(monkeypatch, pd.Series([20.0, 21.0, 22.5]))
    assert svc.fetch_vix() == 22.5
    _patch(monkeypatch, pd.Series([20.0, 21.0, 0.0]))
    assert svc.fetch_vix() is None


def test_unsorted_datetime_index_takes_latest_date(monkeypatch):
    s = _dti([20.0, 21.0, 22.0])
    _patch(monkeypatch, s.iloc[[2, 0, 1]])                 # 亂序：canonical 依日期取末日（22.0）
    assert svc.fetch_vix() == 22.0


# ── 3. LINE：None 只走既有缺值路徑／既有字樣 ─────────────────────────────────
def test_line_text_for_missing_vix_is_existing_wording(monkeypatch):
    from src.compute.notify.holdings_digest_message import _vix_line
    _patch(monkeypatch, _dti([20.0, 21.0, 0.0]))
    assert svc.fetch_vix() is None
    assert _vix_line(svc.fetch_vix(), 1) == _vix_line(None, 1)
    text = "".join(_vix_line(None, 1))
    assert "無資料" in text and "不是「市場平靜」" in text   # 既有缺值字樣（#1614 以來不變）


def test_no_new_user_text_in_function():
    import inspect
    src = inspect.getsource(svc._latest_vix_close)
    for w in ("市場平靜", "市場恐慌", "加碼"):
        assert w not in src.split('"""')[2]                # 函式本體（docstring 之後）不新增任何使用者文案


# ── 4. 單一實作：不再自帶判定 ────────────────────────────────────────────────
def test_delegates_to_canonical_with_keep_policy():
    import inspect
    body = inspect.getsource(svc._latest_vix_close)
    assert "canonicalize_vix" in body and 'inprogress_policy="keep"' in body
    assert "vix_value_or_none" not in body                 # 不再自帶壞值判定


# ── 5. 突變 ──────────────────────────────────────────────────────────────────
import pathlib
import sys
import types


def _mutant(old: str, new: str):
    path = pathlib.Path(svc.__file__)
    src = path.read_text(encoding="utf-8")
    assert src.count(old) == 1, (old[:50], src.count(old))
    mod = types.ModuleType("_mut_dss")
    mod.__file__, mod.__package__ = str(path), svc.__package__
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(src.replace(old, new), mod.__name__, "exec"), mod.__dict__)   # noqa: S102
    finally:
        sys.modules.pop(mod.__name__, None)
    return mod


def test_mutation_policy_drop_loses_inprogress_bar(monkeypatch):
    from zoneinfo import ZoneInfo
    m = _mutant('inprogress_policy="keep")\n    if _obs.status', 'inprogress_policy="drop")\n    if _obs.status')
    et_today = dt.datetime.now(ZoneInfo("America/New_York")).date()
    ts = pd.Timestamp(et_today) + pd.Timedelta(hours=14, minutes=30)
    s = pd.Series([20.0, 23.0], index=pd.DatetimeIndex([ts - pd.Timedelta(days=1), ts]))
    monkeypatch.setattr("src.data.macro.macro_core.fetch_yf_close", lambda t, range_="6mo": s)
    now_et = dt.datetime.now(ZoneInfo("America/New_York"))
    if now_et.hour < 16 or (now_et.hour == 16 and now_et.minute < 45):
        assert m._latest_vix_close() != 23.0 and svc._latest_vix_close() == 23.0   # 突變體丟掉盤中棒（正式版保留 23.0）
    else:
        pytest.skip("美東收盤緩衝後，當日棒非在途，突變不可觀測")


def test_mutation_inf_to_none_detected(monkeypatch):
    m = _mutant("return sorted(_bars, key=lambda _t: _t[0])[-1][1]", "return None")
    _patch(monkeypatch, _dti([20.0, float("inf")]))
    assert m._latest_vix_close() is None and svc._latest_vix_close() == float("inf")


def test_mutation_future_mapped_to_raw_detected(monkeypatch):
    m = _mutant("    return None                                                  # MISSING／RANGE／FUTURE／DUPLICATE",
                "    return _obs.value if _obs.value is not None else sorted(_bars, key=lambda _t: _t[0])[-1][1]")
    far = pd.Timestamp.now("UTC").tz_localize(None).normalize() + pd.Timedelta(days=5)
    _patch(monkeypatch, _dti([20.0, 22.0], end=far))
    assert m._latest_vix_close() == 22.0 and svc._latest_vix_close() is None
