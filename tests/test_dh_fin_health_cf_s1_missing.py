"""DH-FIN-HEALTH-CF S1 —— 財報體檢「查無科目」不得當 0（Missing≠0，DEC-026）。

範圍（AI2 核可的唯一一片；⛔ 不動門檻／公式／評分權重／拆季／年化）：
  1. L1 `financial_statements_fetcher`：資本支出／現金股利／固定資產／長期投資／存貨前期（含 prev_period_data）
     輸出「查無＝None、真 0＝0、有值＝原值」；`_v` 其餘呼叫端行為不變（另有舊測試覆蓋）。
  2. L3 `financial_health_engine._no_ai_survival`：capex／固定資產／存貨前期（存貨>0）**查無** → B／C 項「未評估」，
     沿用既有 `NA_FIELD_ABSENT`／`NA_NO_PPE` 字面（零新字串）；現金股利／長期投資數值維持修前（查無＝0，optional 語意）。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import sys
import types

import pytest

_st = types.ModuleType("streamlit")
_st.cache_data = lambda **kw: (lambda f: f)
_st.secrets = {}
sys.modules.setdefault("streamlit", _st)

import src.data.core.financial_statements_fetcher as FFS  # noqa: E402
import src.services.financial_health_engine as FHE  # noqa: E402

# ═══════════════════════════════════════════════════════════════
# 合成公司（單季 OCF 300k；與 DH-FIN-HEALTH-CF 判定同一組輸入）
# ═══════════════════════════════════════════════════════════════
BASE: dict = {
    "現金佔總資產(%)": 18.0, "負債比率(%)": 42.0,
    "總資產(千)": 5_000_000, "總負債(千)": 2_100_000,
    "流動資產(千)": 3_000_000, "流動負債(千)": 900_000,
    "股東權益(千)": 2_900_000, "非流動負債(千)": 1_200_000,
    "存貨(千)": 400_000, "存貨前期(千)": 380_000,
    "固定資產(千)": 1_500_000, "長期投資(千)": 200_000,
    "應收帳款天數": 45.0, "應付帳款天數": 60.0,
    "OCF符號": "正", "ICF符號": "負", "籌資CF符號": "負", "is_finance": False,
    "營業收入(千)": 1_000_000, "毛利率(%)": 45.0, "毛利(千)": 450_000,
    "營業利益(千)": 250_000, "稅後淨利(千)": 300_000, "營業成本(千)": 550_000,
    "OCF(千)": 300_000, "資本支出(千)": 75_000, "現金股利(千)": 0,
}


def _rule(fd: dict) -> dict:
    return FHE._no_ai_survival(fd)["Survival_Module"]["Rule_100_100_10"]


def _without(*keys: str) -> dict:
    return {k: v for k, v in BASE.items() if k not in keys}


# ═══════════════════════════════════════════════════════════════
# L3 引擎：紅轉綠
# ═══════════════════════════════════════════════════════════════
def test_baseline_values_unchanged_when_all_fields_present():
    r = _rule(BASE)
    assert r["Cash_Flow_Ratio"] == "33.3%"
    assert r["Cash_Flow_Adequacy"] == "315.8%(1Q估)"      # 300000 /(75000 + (400000−380000) + 0)
    assert r["Cash_Reinvestment"] == "17.6%"


@pytest.mark.parametrize("fd", [_without("資本支出(千)"), {**BASE, "資本支出(千)": None}],
                         ids=["key不存在", "值None"])
def test_capex_absent_b_item_not_evaluated_not_1500pct(fd):
    """修前：capex 查無 → 分母只剩 存貨增加＋股利 → 假 Pass「1500.0%(1Q估)」。修後：未評估。"""
    r = _rule(fd)
    assert r["Cash_Flow_Adequacy"] == FHE.NA_FIELD_ABSENT
    assert "1500" not in r["Cash_Flow_Adequacy"]
    assert "%" not in r["Cash_Flow_Adequacy"]


def test_capex_true_zero_is_an_observation_and_still_computed():
    """真 0（上游明確給 0）＝觀測值，B 項照算（與修前同）；與「查無」可分。"""
    r = _rule({**BASE, "資本支出(千)": 0})
    assert r["Cash_Flow_Adequacy"].endswith("(1Q估)")
    assert r["Cash_Flow_Adequacy"] != FHE.NA_FIELD_ABSENT


def test_capex_absent_and_true_zero_are_distinguishable():
    a = _rule(_without("資本支出(千)"))["Cash_Flow_Adequacy"]
    z = _rule({**BASE, "資本支出(千)": 0})["Cash_Flow_Adequacy"]
    assert a != z


def test_ppe_absent_c_item_not_evaluated_uses_existing_literal():
    r = _rule(_without("固定資產(千)"))
    assert r["Cash_Reinvestment"] == FHE.NA_NO_PPE
    assert r["Cash_Flow_Ratio"] == "33.3%"          # A 項不受影響


def test_ppe_absent_with_longterm_inv_does_not_compute_lt_only_denominator():
    """修前：ppe 查無、lt=200k → 分母只剩 lt → C 項被灌大；修後 N/A。"""
    r = _rule({**_without("固定資產(千)"), "長期投資(千)": 200_000})
    assert r["Cash_Reinvestment"] == FHE.NA_NO_PPE


def test_ppe_true_zero_with_lt_still_computed_as_before():
    r = _rule({**BASE, "固定資產(千)": 0, "長期投資(千)": 200_000})
    assert r["Cash_Reinvestment"].endswith("%") and r["Cash_Reinvestment"] != FHE.NA_NO_PPE


def test_inv_prev_absent_with_inventory_b_item_not_evaluated():
    r = _rule(_without("存貨前期(千)"))
    assert r["Cash_Flow_Adequacy"] == FHE.NA_FIELD_ABSENT


def test_inv_prev_absent_without_inventory_is_irrelevant():
    """存貨 0（服務業）時存貨增加額恆為 0，前期查無不影響 B 項 → 照算。"""
    r = _rule({**_without("存貨前期(千)"), "存貨(千)": 0})
    assert r["Cash_Flow_Adequacy"].endswith("(1Q估)")


# 現金股利／長期投資：optional 語意 → 數值與修前逐位相同（查無＝0），且與「真 0」結果相同
@pytest.mark.parametrize("key", ["現金股利(千)", "長期投資(千)"])
def test_optional_fields_absent_equal_true_zero_unchanged_behaviour(key):
    assert _rule(_without(key)) == _rule({**BASE, key: 0})


def test_cashflow_gap_still_wins_over_new_branches():
    r = _rule({**_without("資本支出(千)"), "OCF(千)": 0})
    assert r["Cash_Flow_Adequacy"] == FHE.NA_NO_CASHFLOW      # 既有 P0-B 優先序不變
    assert r["Status"] == "N/A"


# ── 修前／修後 grade 對照（同一合成公司）──────────────────────────
def _grade(fd: dict) -> tuple:
    fh = FHE.analyze_financial_health("", "9999", fd)
    ov = FHE.no_ai_overall_verdict(fd, fh)
    return ov.get("grade"), ov.get("score_pct"), tuple(ov.get("fail_items") or ())


def test_grade_with_all_fields_present_unchanged_vs_before():
    """全欄位在 → 與修前相同（修前於 main 實測：B+ 70 ('100-100-10',)）。"""
    assert _grade(BASE) == ("B+", 70, ("100-100-10",))


def test_grade_capex_absent_does_not_manufacture_pass_item():
    """capex 查無：B 項由假「1500%」Pass 變「未評估」；A／C 仍 Fail → 100-100-10 仍 Fail，grade 不變。"""
    g = _grade(_without("資本支出(千)"))
    assert g[2] == ("100-100-10",)
    assert g[0] == "B+"


# ═══════════════════════════════════════════════════════════════
# L1 fetcher：查無＝None、真 0＝0
# ═══════════════════════════════════════════════════════════════
_D1, _D0 = "2026-06-30", "2026-03-31"


def _fake_finmind(monkeypatch, bs: dict, cf: dict, is_: dict) -> dict:
    import requests

    def _rows(slot_by_date):
        out = []
        for d, kv in slot_by_date.items():
            for k, v in kv.items():
                out.append({"date": d, "type": k, "value": v, "origin_name": ""})
        return out

    class _R:
        def __init__(self, data):
            self._d = data

        def json(self):
            return {"status": 200, "data": self._d}

    def fake_get(url, params=None, **kw):
        ds = (params or {}).get("dataset")
        if ds == "TaiwanStockBalanceSheet":
            return _R(_rows(bs))
        if ds == "TaiwanStockCashFlowsStatement":
            return _R(_rows(cf))
        return _R(_rows(is_))

    monkeypatch.setattr(requests, "get", fake_get)
    return FFS._fetch_financial_statements_compute("9999", "tok")


_BS = {"TotalAssets": 5_000_000, "CurrentLiabilities": 900_000, "CurrentAssets": 3_000_000,
       "Liabilities": 2_100_000, "CashAndCashEquivalents": 900_000, "Inventories": 400_000,
       "PropertyPlantAndEquipmentNet": 1_500_000, "LongTermInvestments": 200_000,
       "TotalEquity": 2_900_000, "應收帳款淨額": 100_000}   # 有 AR → 不觸發 yfinance 補值（測試零網路）
_CF = {"CashFlowsFromOperatingActivities": 300_000,
       "AcquisitionOfPropertyPlantAndEquipment": -75_000, "CashDividendsPaid": 0}
_IS = {"Revenue": 1_000_000, "CostOfGoodsSold": 550_000, "OperatingIncome": 250_000, "NetIncome": 300_000}


def _fetch(monkeypatch, bs_drop=(), cf_over=None, bs_over=None):
    bs = {k: v for k, v in {**_BS, **(bs_over or {})}.items() if k not in bs_drop}
    cf = {k: v for k, v in {**_CF, **(cf_over or {})}.items() if v is not Ellipsis}
    return _fake_finmind(monkeypatch, {_D0: dict(bs), _D1: dict(bs)}, {_D0: dict(cf), _D1: dict(cf)},
                         {_D0: dict(_IS), _D1: dict(_IS)})


def test_l1_present_values_unchanged(monkeypatch):
    out = _fetch(monkeypatch, cf_over={"CashDividendsPaid": -120_000})
    assert out["資本支出(千)"] == 75_000
    assert out["現金股利(千)"] == 120_000
    assert out["固定資產(千)"] == 1_500_000
    assert out["長期投資(千)"] == 200_000
    assert out["存貨前期(千)"] == 400_000
    assert out["自由現金流(千)"] == 225_000


def test_l1_absent_is_none_not_zero(monkeypatch):
    out = _fetch(monkeypatch, bs_drop=("PropertyPlantAndEquipmentNet", "LongTermInvestments", "Inventories"),
                 cf_over={"AcquisitionOfPropertyPlantAndEquipment": Ellipsis, "CashDividendsPaid": Ellipsis})
    for k in ("資本支出(千)", "現金股利(千)", "固定資產(千)", "長期投資(千)", "存貨前期(千)"):
        assert out[k] is None, k
    assert out["自由現金流(千)"] is None            # capex 查無 → FCF 不可得（⛔ 不是 OCF−0）
    assert out["prev_period_data"]["資本支出(千)"] is None
    assert out["prev_period_data"]["自由現金流(千)"] is None


def test_l1_true_zero_kept_as_zero_and_distinct_from_absent(monkeypatch):
    out = _fetch(monkeypatch, cf_over={"CashDividendsPaid": 0, "AcquisitionOfPropertyPlantAndEquipment": 0},
                 bs_over={"LongTermInvestments": 0})
    assert out["現金股利(千)"] == 0 and out["現金股利(千)"] is not None
    assert out["資本支出(千)"] == 0 and out["資本支出(千)"] is not None
    assert out["長期投資(千)"] == 0 and out["長期投資(千)"] is not None
    assert out["自由現金流(千)"] == 300_000          # capex 真 0 → FCF＝OCF
    pp = out["prev_period_data"]
    assert pp["現金股利(千)"] == 0 and pp["資本支出(千)"] == 0


def test_l1_alias_nonzero_wins_over_zero_alias(monkeypatch):
    """多別名：第一個別名真 0、第二個別名有值 → 取非零值（與舊 `_v` 行為一致）。"""
    out = _fetch(monkeypatch, cf_over={"AcquisitionOfPropertyPlantAndEquipment": 0, "取得不動產、廠房及設備": -50_000})
    assert out["資本支出(千)"] == 50_000


def test_l1_end_to_end_capex_absent_makes_b_item_unevaluated(monkeypatch):
    """L1→L3 整條：FinMind 沒有 capex 科目 → 體檢 B 項「N/A (欄位缺漏)」，不是 1500%。"""
    out = _fetch(monkeypatch, cf_over={"AcquisitionOfPropertyPlantAndEquipment": Ellipsis})
    assert out["資本支出(千)"] is None
    fh = FHE.analyze_financial_health("", "9999", out)
    assert fh["survival_module"]["Rule_100_100_10"]["Cash_Flow_Adequacy"] == FHE.NA_FIELD_ABSENT


def test_l1_all_aliases_zero_returns_zero_not_none(monkeypatch):
    """多別名取首個非零；**所有別名都是 0 → 0.0（真 0），不得回 None**。"""
    out = _fetch(monkeypatch, cf_over={"AcquisitionOfPropertyPlantAndEquipment": 0, "取得不動產、廠房及設備": 0})
    assert out["資本支出(千)"] == 0 and out["資本支出(千)"] is not None


def test_l1_v_legacy_behaviour_pinned_for_unchanged_fields(monkeypatch):
    """`_v` 保留不動：未列入 S1 的欄位（OCF／流動負債…）查無仍是 0（不是 None），第一別名真 0 時仍取後面別名的非零值。"""
    out = _fetch(monkeypatch, cf_over={"CashFlowsFromOperatingActivities": 0, "營業活動之淨現金流入（流出）": 123_000})
    assert out["OCF(千)"] == 123_000                       # 舊 `_v`：跳過 0、取後面別名
    out2 = _fetch(monkeypatch, cf_over={"CashFlowsFromOperatingActivities": Ellipsis})
    assert out2["OCF(千)"] == 0 and out2["OCF(千)"] is not None   # 舊 `_v`：查無＝0（由 L3 `_read` 判缺）
    out3 = _fetch(monkeypatch, bs_drop=("CurrentLiabilities",))
    assert out3["流動負債(千)"] == 0 and out3["流動負債(千)"] is not None


def test_inventory_prev_absent_two_cases_in_one_place():
    """存貨前期查無：存貨>0 → B 未評估；存貨=0 → B 照算（存貨增加額恆 0）。"""
    pos = _rule(_without("存貨前期(千)"))["Cash_Flow_Adequacy"]
    zero = _rule({**_without("存貨前期(千)"), "存貨(千)": 0})["Cash_Flow_Adequacy"]
    assert pos == FHE.NA_FIELD_ABSENT and zero.endswith("(1Q估)")


# ═════════════════════════════════════════════════════════════
# O1 SHOULD（#1616）：prev_period_data 的五欄也要釘死「查無＝None、真 0＝0、有值＝原值」
#   三個日期才分得出 `_pp`（上一季＝D0）與 `_pp_prv`（上上季＝DM1，供存貨前期）。
#   每項附突變：把 src 對應 `_v_opt` 改回 `_v` ⇒ 查無變 0.0 ⇒ 下列斷言轉紅（見 PR 描述的突變結果）。
# ═════════════════════════════════════════════════════════════
_DM1 = "2026-03-01"
_D0P, _D1P = "2026-04-30", "2026-06-30"


def _fetch3(monkeypatch, bs_by_date: dict, cf_by_date: dict) -> dict:
    is_ = {d: dict(_IS) for d in (_DM1, _D0P, _D1P)}
    return _fake_finmind(monkeypatch, bs_by_date, cf_by_date, is_)


def _three(bs_over=None, cf_over=None, *, drop_bs_at=None, drop_cf_at=None):
    """三個日期的 BS／CF；`drop_*_at={date: (keys…)}` 只在指定日期拿掉科目；Ellipsis 值＝拿掉。"""
    bs, cf = {}, {}
    for d in (_DM1, _D0P, _D1P):
        b = {k: v for k, v in {**_BS, **(bs_over or {})}.items() if v is not Ellipsis}
        c = {k: v for k, v in {**_CF, **(cf_over or {})}.items() if v is not Ellipsis}
        for k in (drop_bs_at or {}).get(d, ()):
            b.pop(k, None)
        for k in (drop_cf_at or {}).get(d, ()):
            c.pop(k, None)
        bs[d], cf[d] = b, c
    return bs, cf


def test_prev_period_present_values_pinned(monkeypatch):
    bs, cf = _three(cf_over={"CashDividendsPaid": -120_000})
    pp = _fetch3(monkeypatch, bs, cf)["prev_period_data"]
    assert pp["存貨前期(千)"] == 400_000 and pp["現金股利(千)"] == 120_000
    assert pp["固定資產(千)"] == 1_500_000 and pp["長期投資(千)"] == 200_000


def test_prev_period_inventory_prev_absent_is_none_not_zero(monkeypatch):
    """存貨前期取自上上季（DM1）：DM1 沒有存貨科目 → None（⛔ 不是 0）。"""
    bs, cf = _three(drop_bs_at={_DM1: ("Inventories",)})
    pp = _fetch3(monkeypatch, bs, cf)["prev_period_data"]
    assert pp["存貨前期(千)"] is None
    assert pp["存貨(千)"] == 400_000             # 上一季本身的存貨不受影響（非 S1 欄位，維持舊行為）


def test_prev_period_inventory_prev_true_zero_is_zero(monkeypatch):
    bs, cf = _three()
    bs[_DM1]["Inventories"] = 0
    pp = _fetch3(monkeypatch, bs, cf)["prev_period_data"]
    assert pp["存貨前期(千)"] == 0 and pp["存貨前期(千)"] is not None


def test_prev_period_ppe_absent_is_none_and_true_zero_is_zero(monkeypatch):
    bs, cf = _three(drop_bs_at={_D0P: ("PropertyPlantAndEquipmentNet",)})
    assert _fetch3(monkeypatch, bs, cf)["prev_period_data"]["固定資產(千)"] is None
    bs2, cf2 = _three()
    bs2[_D0P]["PropertyPlantAndEquipmentNet"] = 0
    v = _fetch3(monkeypatch, bs2, cf2)["prev_period_data"]["固定資產(千)"]
    assert v == 0 and v is not None


def test_prev_period_long_term_investment_absent_is_none_and_true_zero_is_zero(monkeypatch):
    bs, cf = _three(drop_bs_at={_D0P: ("LongTermInvestments",)})
    assert _fetch3(monkeypatch, bs, cf)["prev_period_data"]["長期投資(千)"] is None
    bs2, cf2 = _three()
    bs2[_D0P]["LongTermInvestments"] = 0
    v = _fetch3(monkeypatch, bs2, cf2)["prev_period_data"]["長期投資(千)"]
    assert v == 0 and v is not None


def test_prev_period_cash_dividend_absent_is_none_and_true_zero_is_zero(monkeypatch):
    bs, cf = _three(cf_over={"CashDividendsPaid": Ellipsis})
    assert _fetch3(monkeypatch, bs, cf)["prev_period_data"]["現金股利(千)"] is None
    bs2, cf2 = _three(cf_over={"CashDividendsPaid": 0})
    v = _fetch3(monkeypatch, bs2, cf2)["prev_period_data"]["現金股利(千)"]
    assert v == 0 and v is not None


def test_prev_period_absent_fields_flow_to_l3_as_not_evaluated(monkeypatch):
    """L1→L3：prev_period_data 缺固定資產／存貨前期 → 對上一季跑體檢時 C／B 項「未評估」，不是假算。"""
    bs, cf = _three(drop_bs_at={_D0P: ("PropertyPlantAndEquipmentNet",), _DM1: ("Inventories",)})
    pp = _fetch3(monkeypatch, bs, cf)["prev_period_data"]
    rule = FHE._no_ai_survival(pp)["Survival_Module"]["Rule_100_100_10"]
    assert rule["Cash_Flow_Adequacy"] == FHE.NA_FIELD_ABSENT
    assert rule["Cash_Reinvestment"] == FHE.NA_NO_PPE


def test_v_opt_treats_nonfinite_as_absent_while_legacy_v_returns_nan(monkeypatch):
    """O1 NIT：`_v_opt` 與 `_v` 僅在「有限值域」相同；FinMind 回 nan／inf 時 `_v_opt` 視為查無（None），
    `_v` 回 nan（後續 round() 會炸）。釘住差異，避免文件再寫成「完全相同」。"""
    for bad in (float("nan"), float("inf")):
        out = _fetch(monkeypatch, cf_over={"AcquisitionOfPropertyPlantAndEquipment": bad})
        assert out["資本支出(千)"] is None, bad
