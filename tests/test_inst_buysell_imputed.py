"""資料契約整頓批 C（#1199 c7588144851；AI2 裁）：法人 pivot 的 buy／sell 缺值遮罩（只記錄、數值不動）。

`_normalize_inst_pivot` 既有取捨：buy／sell 缺值先 fillna(0) 再相減（v18.241 D1）。本批**不改任何數值**，
只在補 0 之前記下「哪個法人、哪一天的 buy 或 sell 原為缺值」→ `pv.attrs['imputed_cells']`
（形狀＝DH-INST-FILL0：{欄: [YYYY-MM-DD]}；無 → {}；記錄失敗 → None）。主力合計＝外資／投信／自營商任一補過即記。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import src.data.core.data_loader_inst_fetchers as IFX

_D1, _D2 = "2026-12-08", "2026-12-09"


def _raw(buy_nan=(), sell_nan=()):
    rows = []
    for d in (_D1, _D2):
        for nm, b, s in (("Foreign_Investor", 5000.0, 2000.0), ("Investment_Trust", 3000.0, 1000.0),
                         ("Dealer_self", 1000.0, 500.0), ("Foreign_Dealer_Self", 700.0, 100.0)):
            rows.append({"date": d, "name": nm,
                         "buy": np.nan if (d, nm) in buy_nan else b,
                         "sell": np.nan if (d, nm) in sell_nan else s})
    return pd.DataFrame(rows)


def test_buy_nan_recorded_values_unchanged():
    pv = IFX._normalize_inst_pivot(_raw(buy_nan={(_D1, "Foreign_Investor")}))
    assert pv.attrs["imputed_cells"] == {"外資": [_D1], "主力合計": [_D1]}
    assert pv.attrs["imputed_cells_cols"] == ["主力合計", "外資", "投信", "自營商"]
    r = pv.set_index("date")
    d1 = pd.Timestamp(_D1).date()
    assert r.loc[d1, "外資"] == pytest.approx((0.0 - 2000.0) / 1000)       # 數值＝既有取捨（缺→0），未改


def test_sell_nan_recorded_for_trust():
    pv = IFX._normalize_inst_pivot(_raw(sell_nan={(_D2, "Investment_Trust")}))
    assert pv.attrs["imputed_cells"] == {"投信": [_D2], "主力合計": [_D2]}
    assert pv.set_index("date").loc[pd.Timestamp(_D2).date(), "投信"] == pytest.approx(3000.0 / 1000)


def test_no_missing_gives_empty_dict_not_none():
    pv = IFX._normalize_inst_pivot(_raw())
    assert pv.attrs["imputed_cells"] == {} and pv.attrs["imputed_cells_cols"]


def test_dropped_foreign_dealer_self_not_recorded():
    pv = IFX._normalize_inst_pivot(_raw(buy_nan={(_D1, "Foreign_Dealer_Self")}))
    assert pv.attrs["imputed_cells"] == {}                                   # 該欄已 drop，不入旗標


def test_values_identical_to_legacy_fill0_semantics():
    """加記錄不改值：同一輸入，NaN 版與「人工把 NaN 換成 0」版逐格相同。"""
    a = IFX._normalize_inst_pivot(_raw(buy_nan={(_D1, "Foreign_Investor")}, sell_nan={(_D2, "Dealer_self")}))
    raw0 = _raw().assign()
    raw0.loc[(raw0.date == _D1) & (raw0.name == "Foreign_Investor"), "buy"] = 0.0
    raw0.loc[(raw0.date == _D2) & (raw0.name == "Dealer_self"), "sell"] = 0.0
    b = IFX._normalize_inst_pivot(raw0)
    pd.testing.assert_frame_equal(a, b)                                      # attrs 不參與比較；值逐格相同


def test_record_failure_is_none_not_empty():
    assert IFX._buysell_missing_dates(pd.DataFrame({"x": [1]})) is None
    pv = pd.DataFrame({"date": [1], "外資": [1.0]})
    IFX._attach_buysell_imputed(pv, None, {})
    assert pv.attrs["imputed_cells"] is None                                 # ≠ 確認無缺值


def test_mutation_without_attach_is_caught(monkeypatch):
    monkeypatch.setattr(IFX, "_attach_buysell_imputed", lambda *a, **k: None)
    pv = IFX._normalize_inst_pivot(_raw(buy_nan={(_D1, "Foreign_Investor")}))
    assert "imputed_cells" not in pv.attrs                                    # 突變：拿掉賦值 → 上面的記錄測試必紅


def test_attach_mapping_failure_is_none_not_empty_and_values_unchanged(monkeypatch):
    """映射階段例外（非 buy/sell 缺值偵測）→ imputed_cells=None（≠ {}）、不拋、數值不變。"""
    base = IFX._normalize_inst_pivot(_raw()).copy()

    class _Boom(dict):
        def get(self, *a, **k):
            raise RuntimeError("boom")

    pv = base.copy()
    pv.attrs.clear()
    IFX._attach_buysell_imputed(pv, {"Foreign_Investor": [_D1]}, _Boom())
    assert pv.attrs["imputed_cells"] is None
    assert "imputed_cells_cols" not in pv.attrs
    pd.testing.assert_frame_equal(pv, base)


def test_failure_log_is_scrubbed(monkeypatch, capsys):
    """失敗輸出經 scrub_secrets：例外訊息內的金鑰 query 不得原樣出現在 log。"""
    secret = "token=ABCDEF1234567890SECRETVALUE"

    class _Boom(dict):
        def get(self, *a, **k):
            raise RuntimeError(f"https://example.test/x?{secret}")

    pv = IFX._normalize_inst_pivot(_raw())
    IFX._attach_buysell_imputed(pv, {"Foreign_Investor": [_D1]}, _Boom())
    out = capsys.readouterr().out
    assert "缺值遮罩映射失敗" in out
    assert "ABCDEF1234567890SECRETVALUE" not in out
