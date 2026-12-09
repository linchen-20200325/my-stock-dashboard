"""DH-LI-OI-NITS ①②：依現行缺值契約的事實釘選（只加測試、不改 src）。

① TXO 某日完全沒有「外資」列：`外(選)` 為缺值 None（W-DH-LI-OI-TXO-FILL0，DEC-038 缺值不填 0；與期貨段「無外資列＝缺值」一致）；
   有外資列且淨額真為 0 ⇒ 仍為 0。修前此情形為 0（`round(0/10)`）＝幻影 0。
   下游 `section_chips` 「有效項數 < 2 ⇒ ⬜ 無法判定」閘（批 Z35）因此對「幻影 0＋僅 1 項真有效」改判無法判定（見本檔 TestSectionChipsConsequence）。
② `to_num("-")`＝None：不在本檔重複測試（既有 `tests/test_leading_indicators.py:82-84` 已涵蓋）；另已被 `test_dh_li_oi_coerce::TestTaifexLeekFallback::test_missing_cell_is_none_not_zero` 釘選為「缺值、整日 None」。
   TAIFEX 表格的 "-" 是否可能代表真 0＝NV（repo 內無真實 TAIFEX 表格樣本、不連網）；在 OI 路徑上「0 口」的真值會顯示 "0"，
   本檔不推翻既有契約。
"""
from __future__ import annotations

import pandas as pd
import pytest

import src.data.macro.leading_indicators as LI
from tests.test_batch_z25 import _DK, _D, _MTX, _TX, _frame
from tests.test_dh_li_oi_coerce import _fast, _txo


def _txo_day_without_foreign(day_idx: int) -> pd.DataFrame:
    df = _txo()
    m = df["date"] == _D[day_idx].isoformat()
    df.loc[m, "institutional_investors"] = "自營商"          # 該日只剩自營商列，沒有外資列
    return df


def test_item1_option_day_without_foreign_row_is_missing(monkeypatch, tmp_path):
    out = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo_day_without_foreign(2))
    assert pd.isna(out["外(選)"].get(_DK[2]))           # 無外資列 ⇒ 缺值（修前為 0）
    assert not pd.isna(out["外(選)"].get(_DK[1]))      # 其他日不受影響
    assert out["選PCR"].get(_DK[2]) == 100.0           # PCR 用全部法人列，不受影響


def test_item1_true_zero_net_stays_zero(monkeypatch, tmp_path):
    txo = _txo()
    m = txo["date"] == _D[2].isoformat()
    txo.loc[m, "long_open_interest_balance_amount"] = 500.0     # BC=SC=BP=SP=500 ⇒ 淨額真 0
    txo.loc[m, "short_open_interest_balance_amount"] = 500.0
    out = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), txo)
    v = out["外(選)"].get(_DK[2])
    assert v == 0 and not pd.isna(v)                    # 真 0 保 0


def test_item1_contrast_futures_day_without_foreign_row_is_missing(monkeypatch, tmp_path):
    tx = _frame(_TX)
    m = tx["date"] == _D[2].isoformat()
    tx.loc[m, "institutional_investors"] = "自營商"
    out = _fast(monkeypatch, tmp_path, tx, _frame(_MTX))
    assert pd.isna(out["外資大小"].get(_DK[2]))         # 期貨段：缺外資列 ⇒ 缺值（對照組）

def _txo_drop_foreign_side(day_idx: int, side: str) -> pd.DataFrame:
    df = _txo()
    m = (df["date"] == _D[day_idx].isoformat()) & (df["call_put"] == side)
    return df[~m].reset_index(drop=True)


@pytest.mark.parametrize("side", ["買權", "賣權"])
def test_item1_one_side_missing_is_missing_not_zero_filled(monkeypatch, tmp_path, side):
    """D1 SHOULD（QA-1549-D2）：只缺一邊外資列時，修前把缺的那端當 0 計入淨額（例：完整 0 → 缺賣權 250）。
    修後缺任一邊 ⇒ 缺值；兩邊皆在 ⇒ 照算。"""
    out = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo_drop_foreign_side(2, side))
    assert pd.isna(out["外(選)"].get(_DK[2]))
    assert not pd.isna(out["外(選)"].get(_DK[1]))


def test_item1_both_sides_present_with_real_zero_net(monkeypatch, tmp_path):
    txo = _txo()
    m = txo["date"] == _D[2].isoformat()
    txo.loc[m, "long_open_interest_balance_amount"] = 500.0
    txo.loc[m, "short_open_interest_balance_amount"] = 500.0
    out = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), txo)
    v = out["外(選)"].get(_DK[2])
    assert v == 0 and not pd.isna(v)


# ── 下游後果：section_chips Z35 有效項數閘（唯一判定輸出變化）──────────────────
import pytest
import tests.test_batch_z35 as Z35


class TestSectionChipsConsequence:
    def test_one_real_item_plus_phantom_zero_was_judged_now_cannot_judge(self, monkeypatch):
        """修前：外(選)=0（幻影）＋ pcr=110（唯一真有效）⇒ 2 項有效 ⇒ 給判定與操作建議；
        修後：外(選)=None ⇒ 只剩 1 項 ⇒ ⬜ 無法判定、無建議。"""
        before = Z35._card(monkeypatch, fnet=None, pcr=110.0, opt=0.0, top5=None, leek=None)
        assert "⬜ 無法判定" not in before and any(a in before for a in Z35._ADVICE)      # 修前輸出（幻影 0）
        monkeypatch.undo()
        after = Z35._card(monkeypatch, fnet=None, pcr=110.0, opt=None, top5=None, leek=None)
        Z35._assert_cannot_judge(after)
        assert "📌 外選 未取得" in after

    def test_two_real_items_with_missing_option_row_judgement_unchanged(self, monkeypatch):
        """2 項真有效（pcr、top5）＋ 外(選) 缺（無外資列）⇒ 判定與同輸入的 opt=0 版本相比，結論列不變。"""
        a = Z35._card(monkeypatch, fnet=None, pcr=140.0, opt=None, top5=3000.0, leek=None)
        monkeypatch.undo()
        b = Z35._card(monkeypatch, fnet=None, pcr=140.0, opt=0.0, top5=3000.0, leek=None)
        for adv in Z35._ADVICE:
            assert (adv in a) == (adv in b), adv
        assert "⬜ 無法判定" not in a and "⬜ 無法判定" not in b
