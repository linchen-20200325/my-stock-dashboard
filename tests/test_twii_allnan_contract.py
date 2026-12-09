"""R-TWII-ALLNAN：TWII 日 K 檔「close 全 NaN」依既有 missing/error 契約的落點（只加測試、不改 src）。

證明範圍（FACT，合成負控；不連網；不改紅／灰分類；不擴紅狀態授權）：
  全 NaN close（schema 合法、無任何有效觀測）在 L3／UI2 與「合法空表」**同一個灰態**：
  卡片 `missing_kind == "not_fetched"`、無 `state`、無數值、日 K 無 candles、`failed`／`read_corrupt` 皆 False。
  與壞檔／缺欄（紅）不同。
未證明、因此只釘現況不下結論（見各測試註解）：
  · L1 內部差異：全 NaN 的 `load_twii_close` 回空但**不帶** `read_status`（合法空表帶 "empty"）；`load_twii_ohlc` 仍回 3 列（close 為 NaN），
    是否該歸類另立碼＝待 GPT 裁定（BACKLOG NUI2-TWII-ALLNAN-CLOSE），本檔不判。
  · 部分 NaN：卡片因有效列不足走灰、日 K 為 `state=undeterminable`，與全 NaN 的 `not_fetched` 不同——只記錄現況。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.macro import macro_cache_reader as R

_GOOD = pd.DataFrame({
    "date": pd.to_datetime(["2026-12-03", "2026-12-04", "2026-12-05"]),
    "open": [1.0, 2.0, 3.0], "high": [2.0, 3.0, 4.0], "low": [1.0, 1.0, 2.0], "close": [1.5, 2.5, 3.5],
    "volume": [1, 2, 3], "fetched_at": ["2026-12-05T10:00:00Z"] * 3,
})
_CASES = {
    "all_nan_close": lambda: _GOOD.assign(close=np.nan),
    "partial_nan_close": lambda: _GOOD.assign(close=[np.nan, 2.5, np.nan]),
    "legit_empty_table": lambda: _GOOD.iloc[0:0],
    "missing_close_col": lambda: _GOOD.drop(columns=["close"]),
}


@pytest.fixture
def stack(tmp_path, monkeypatch):
    oc, oo = R.load_twii_close, R.load_twii_ohlc
    monkeypatch.setattr(R, "load_twii_close", lambda *a, **k: oc(tmp_path, **k))
    monkeypatch.setattr(R, "load_twii_ohlc", lambda *a, **k: oo(tmp_path, **k))
    from src.services import market_twii_view_service as M
    from src.services.ui2 import real_canonical as RC
    from src.services.ui2.real_feed import read_real_snapshot

    def _run(case):
        _CASES[case]().to_parquet(tmp_path / "twii_ohlcv.parquet")
        snap = read_real_snapshot()
        return {
            "l1_close": oc(tmp_path), "l1_ohlc": oo(tmp_path),
            "card_view": M.get_twii_trend_view(5, with_ohlc=False),
            "kbar_view": M.get_twii_trend_view(5, with_ohlc=True),
            "card": RC.twii_card_spec(snap), "kbar": RC.kbar_chart_spec(snap),
        }
    return _run


def test_all_nan_close_is_same_gray_as_legit_empty_and_shows_no_value(stack):
    a, e = stack("all_nan_close"), stack("legit_empty_table")
    for r in (a, e):
        assert r["card"].get("state") is None and r["card"]["missing_kind"] == "not_fetched"
        assert r["card"].get("value") is None
        assert r["kbar"]["candles"] == [] and r["kbar"]["field"].get("missing_kind") == "not_fetched"
        assert r["kbar"]["field"].get("state") is None
        for v in (r["card_view"], r["kbar_view"]):
            assert v.ok is False and len(v.close) == 0 and v.failed is False and v.read_corrupt is False
    # 全 NaN 與合法空表：UI2 卡／日 K 逐鍵相同（同一合法空結果路徑）
    assert a["card"] == e["card"] and a["kbar"] == e["kbar"]


def test_missing_column_is_red_not_gray_control(stack):
    r = stack("missing_close_col")
    assert r["card"]["state"] == "unavailable" and r["card"]["reason"] == "台股加權指數暫時無法讀取"
    assert r["kbar"]["field"]["state"] == "unavailable" and r["kbar"]["candles"] == []
    assert r["card_view"].read_corrupt is True


def test_partial_nan_current_state_is_recorded_not_judged(stack):
    r = stack("partial_nan_close")
    # 卡片：只剩 1 個有效 close → 與無資料同灰；不顯示任何數值
    assert r["card"].get("state") is None and r["card"]["missing_kind"] == "not_fetched" and r["card"].get("value") is None
    # 日 K：現況為 state=undeterminable、無 candles（與全 NaN 的 missing_kind=not_fetched 不同——只記錄）
    assert r["kbar"]["candles"] == [] and r["kbar"]["field"].get("state") == "undeterminable" and r["kbar"]["field"].get("missing_kind") is None
    assert r["card_view"].read_corrupt is False and r["kbar_view"].read_corrupt is False


def test_l1_internal_difference_is_pinned_only(stack):
    a, e = stack("all_nan_close"), stack("legit_empty_table")
    assert len(a["l1_close"]) == 0 and a["l1_close"].attrs.get("read_status") is None     # 全 NaN：無 read_status
    assert e["l1_close"].attrs.get("read_status") == R.READ_STATUS_EMPTY                    # 合法空表：帶 "empty"
    # load_twii_ohlc 對全 NaN close 仍回 3 列（close=NaN）；L3 已因無有效收盤而不採用——歸類另立碼待 GPT 裁定，本檔不判
    assert len(a["l1_ohlc"]) == 3 and a["l1_ohlc"]["close"].isna().all()
