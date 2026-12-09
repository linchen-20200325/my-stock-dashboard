"""DH-LI-OI-NITS ①②：依現行缺值契約的事實釘選（只加測試、不改 src）。

① TXO 某日完全沒有「外資」列：`外(選)` 現況為 **0**（`round(0/10)`），而非缺值 None。
   對照同函式期貨段：某日沒有外資列 ⇒ 該日缺值（不補 0）。**兩段對「沒有外資列」的處理不一致**＝FACT；
   「是否應為 None」＝依 CLAUDE.md §1／缺值契約（missing≠0）的 INFERENCE：應為 None，但改動會變更 `外(選)` 欄的值語意，
   需裁定後另案，**本檔只釘現況（若日後修成 None，本檔該測試須同步改為 None 並引用裁定）**。
② `to_num("-")`＝None：現況已被 `test_dh_li_oi_coerce::TestTaifexLeekFallback::test_missing_cell_is_none_not_zero` 釘選為「缺值、整日 None」。
   TAIFEX 表格的 "-" 是否可能代表真 0＝NV（repo 內無真實 TAIFEX 表格樣本、不連網）；在 OI 路徑上「0 口」的真值會顯示 "0"，
   本檔不推翻既有契約。
"""
from __future__ import annotations

import pandas as pd

import src.data.macro.leading_indicators as LI
from tests.test_batch_z25 import _DK, _D, _MTX, _TX, _frame
from tests.test_dh_li_oi_coerce import _fast, _txo


def _txo_day_without_foreign(day_idx: int) -> pd.DataFrame:
    df = _txo()
    m = df["date"] == _D[day_idx].isoformat()
    df.loc[m, "institutional_investors"] = "自營商"          # 該日只剩自營商列，沒有外資列
    return df


def test_item1_option_day_without_foreign_row_is_zero_today(monkeypatch, tmp_path):
    out = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo_day_without_foreign(2))
    v = out["外(選)"].get(_DK[2])
    assert v == 0, v                                   # 現況：缺外資列 ⇒ 0（不是 None）
    assert not pd.isna(out["外(選)"].get(_DK[1]))      # 其他日不受影響


def test_item1_contrast_futures_day_without_foreign_row_is_missing(monkeypatch, tmp_path):
    tx = _frame(_TX)
    m = tx["date"] == _D[2].isoformat()
    tx.loc[m, "institutional_investors"] = "自營商"
    out = _fast(monkeypatch, tmp_path, tx, _frame(_MTX))
    assert pd.isna(out["外資大小"].get(_DK[2]))         # 期貨段：缺外資列 ⇒ 缺值（對照組）


def test_item2_dash_is_missing_not_zero():
    for v in ("-", "--", "—", "", "nan"):
        assert LI.to_num(v) is None
    assert LI.to_num("0") == 0 and LI.to_num("0", as_int=True) == 0     # 真 0 仍為 0
