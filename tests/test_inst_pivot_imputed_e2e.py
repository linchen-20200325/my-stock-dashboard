"""批 C 接線（#1199 c7588144851；AI2/GPT 14:56Z）：法人 pivot 的補 0 遮罩須存活到實際 consumer。

問題：`_normalize_inst_pivot` 在 pivot 內把 buy／sell 缺值補 0，之後 `pd.merge` 會丟 attrs，且 data_loader 的 DH-INST-FILL0
只看 merge 後的 NaN（pivot 內早已補 0，看不到）⇒ 該格在最終 `df.attrs['imputed_cells']` 中消失＝「缺值被當成真 0」。
修補：pivot 遮罩於 merge 前取出（SDK 路徑本地變數；raw 路徑經暫時鍵 `INST_PIVOT_IMPUTED_ATTR` 帶出並 pop），於
DH-INST-FILL0 區併入。數值（補 0 後的值）完全不動。負向對照＝拿掉 `_attach_buysell_imputed` ⇒ 該日不在旗標中。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import src.data.core.data_loader as DL
import src.data.core.data_loader_inst_fetchers as IFX
from tests.test_v2_silent_fail_b13_q5r2 import _FmSess, _yf_price_frame, chips_env  # noqa: F401  (fixture)


def _days():
    return [d.strftime("%Y-%m-%d") for d in _yf_price_frame().index[-5:]]


def _rows(miss: tuple[str, str] | None = None):
    """FinMind 法人 JSON 列；miss＝(日期, 法人名) 該列 buy 為缺值（None）。"""
    out = []
    for d in _days():
        for nm, b, s in (("Foreign_Investor", 5000.0, 2000.0), ("Investment_Trust", 3000.0, 1000.0),
                         ("Dealer_self", 1000.0, 500.0)):
            out.append({"date": d, "name": nm,
                        "buy": None if miss == (d, nm) else b, "sell": s})
    return out


def _load_raw(chips_env, monkeypatch, miss=None):
    loader = chips_env(fm="none", twse="none", tpex="none")
    monkeypatch.setattr(DL, "_bps_dl", lambda: _FmSess({"status": 200, "data": _rows(miss)}))
    df, err, _ = loader.get_combined_data("2330", 60, True)
    assert err is None
    return df


def test_raw_path_pivot_imputed_cell_survives_to_final_attrs(chips_env, monkeypatch):
    d = _days()[-2]
    df = _load_raw(chips_env, monkeypatch, miss=(d, "Foreign_Investor"))
    cells = df.attrs["imputed_cells"]
    assert cells is not None and d in cells["外資"] and d in cells["主力合計"]
    assert d not in cells.get("投信", []) and d not in cells.get("自營商", [])
    # 數值不動：缺 buy 補 0 ⇒ (0 - 2000) / 1000 = -2（既有取捨）
    row = df[pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d") == d].iloc[0]
    assert row["外資"] == pytest.approx(-2.0)
    assert IFX is not None and DL.INST_PIVOT_IMPUTED_ATTR not in df.attrs      # 暫時鍵不外洩


def test_raw_path_no_pivot_missing_does_not_flag_pivot_days(chips_env, monkeypatch):
    df = _load_raw(chips_env, monkeypatch, miss=None)
    cells = df.attrs["imputed_cells"]
    for d in _days():
        assert d not in cells.get("外資", [])          # 真有值的日子不誤標；pivot 窗外的 NaN 另由既有 merge 後遮罩處理


def test_raw_path_true_zero_not_flagged(chips_env, monkeypatch):
    """buy／sell 皆有值且相減為 0（真 0）⇒ 不旗標。"""
    loader = chips_env(fm="none", twse="none", tpex="none")
    rows = [{"date": d, "name": nm, "buy": 100.0, "sell": 100.0}
            for d in _days() for nm in ("Foreign_Investor", "Investment_Trust", "Dealer_self")]
    monkeypatch.setattr(DL, "_bps_dl", lambda: _FmSess({"status": 200, "data": rows}))
    df, err, _ = loader.get_combined_data("2330", 60, True)
    assert err is None
    for d in _days():
        assert d not in df.attrs["imputed_cells"].get("外資", [])


def test_pivot_record_failure_makes_final_none_not_empty(chips_env, monkeypatch):
    """pivot 層記錄失敗（None）⇒ 最終 imputed_cells=None（≠ {}，不可當成無缺值）；數值不變。"""
    base = _load_raw(chips_env, monkeypatch, miss=None)
    monkeypatch.setattr(IFX, "_buysell_missing_dates", lambda df_raw: None)
    df = _load_raw(chips_env, monkeypatch, miss=None)
    assert df.attrs["imputed_cells"] is None
    pd.testing.assert_frame_equal(df, base)


def test_mutation_without_attach_loses_the_flag(chips_env, monkeypatch):
    """負向對照：把 pivot 遮罩寫入拿掉 ⇒ 該日不在最終旗標（證明上面的綠不是巧合）。"""
    d = _days()[-2]
    monkeypatch.setattr(IFX, "_attach_buysell_imputed", lambda pv, imp, rn: pv.attrs.update({"imputed_cells": {}}))
    df = _load_raw(chips_env, monkeypatch, miss=(d, "Foreign_Investor"))
    assert d not in df.attrs["imputed_cells"].get("外資", [])


def test_sdk_path_pivot_imputed_cell_survives(chips_env, monkeypatch):
    d = _days()[-2]
    loader = chips_env(fm="none", twse="none", tpex="none")

    class _Dl:
        def taiwan_stock_institutional_investors(self, **kw):
            return pd.DataFrame(_rows((d, "Investment_Trust")))

        def __getattr__(self, name):                       # 其餘 SDK 方法一律「查無」
            return lambda **kw: pd.DataFrame()

    loader.dl = _Dl()
    monkeypatch.setattr(DL, "_bps_dl", lambda: _FmSess({"status": 200, "data": []}))
    df, err, _ = loader.get_combined_data("2330", 60, True)
    assert err is None
    cells = df.attrs["imputed_cells"]
    assert cells is not None and d in cells["投信"] and d in cells["主力合計"]
    assert d not in cells.get("外資", [])
