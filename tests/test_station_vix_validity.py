"""F 路徑 VIX（`dividend_station_service._latest_vix_close`／`fetch_vix`）有限壞值 → None。

依據：客戶批 Z13（Q-r8b ②「取數層 VIX ≤0／>100 當抓取失敗」）在同一事實另一取數層的延伸；
AI2 裁定、G1 實證缺口（0／-1 原會讓 LINE 推播寫「市場平靜」、500 原觸發 light3 加碼＋「市場恐慌」）。
⛔ 非有限（±inf）照舊外流，交 Z51／Z52；⛔ NaN 末筆維持 dropna 後回退前值（另案觀察）；⛔ 不 round。
"""
from __future__ import annotations

import math

import pandas as pd
import pytest

import src.services.dividend_station_service as svc
from src.compute.etf import dividend_station as ds
from src.compute.notify.holdings_digest_message import _vix_line


def _patch(monkeypatch, vals):
    monkeypatch.setattr("src.data.macro.macro_core.fetch_yf_close",
                        lambda t, range_="6mo": pd.Series(vals), raising=False)


@pytest.mark.parametrize("last", [0.0, -1.0, -0.0, 100.01, 500.0])
@pytest.mark.parametrize("strict", [False, True])
def test_finite_bad_last_is_none(monkeypatch, last, strict):
    _patch(monkeypatch, [20.0, 21.0, last])
    assert svc.fetch_vix(strict=strict) is None


@pytest.mark.parametrize("last", [100.0, 0.01, 18.5, 24.456])
def test_valid_last_unchanged_not_rounded(monkeypatch, last):
    _patch(monkeypatch, [20.0, 21.0, last])
    assert svc.fetch_vix() == last
    assert svc._latest_vix_close() == last


@pytest.mark.parametrize("last", [float("inf"), float("-inf")])
def test_inf_still_leaks_to_z51(monkeypatch, last):
    _patch(monkeypatch, [20.0, last])
    v = svc._latest_vix_close()
    assert v is not None and math.isinf(v)
    r = ds.light_235(vix=v, weekly_close=100.0, ma4w=100.0, ma13w=100.0, ma52w=100.0, z=0.0)
    assert r.invalid is True and "資料異常" in r.label


def test_nan_last_keeps_fallback_to_previous(monkeypatch):
    _patch(monkeypatch, [20.0, 23.0, float("nan")])
    assert svc._latest_vix_close() == 23.0


@pytest.mark.parametrize("vals", [[], [float("nan")]])
def test_empty_or_all_nan_none(monkeypatch, vals):
    _patch(monkeypatch, vals)
    assert svc._latest_vix_close() is None


def test_exception_not_swallowed_strict(monkeypatch):
    def _boom(t, range_="6mo"):
        raise RuntimeError("x")
    monkeypatch.setattr("src.data.macro.macro_core.fetch_yf_close", _boom, raising=False)
    with pytest.raises(RuntimeError):
        svc.fetch_vix(strict=True)


@pytest.mark.parametrize("last", [0.0, -1.0, 500.0])
def test_downstream_fail_closed(monkeypatch, last):
    """壞值 → None → 推播「無資料」、不得出現「市場平靜」「市場恐慌」；燈走缺軸降級、不亮 light3。"""
    _patch(monkeypatch, [20.0, last])
    v = svc.fetch_vix()
    assert v is None
    txt = "".join(_vix_line(v, 5))
    assert "無資料" in txt and "市場平靜" not in txt.replace("不是「市場平靜」", "") and "市場恐慌" not in txt
    r = ds.light_235(vix=v, weekly_close=100.0, ma4w=100.0, ma13w=100.0, ma52w=100.0, z=0.0)
    assert r.light != "light3"
    assert svc.build_station_digest([], v)["vix"] is None
