"""本人 2026-12-10 裁示（#1199 c7588905546）：100-100-10 B 項（現金流量允當比率）必須**嚴格大於** 100。
射程僅 B（A／C 原即 `>`；現金 25%／DSO 15／流動速動比等號未裁、不動）。兩條路徑（5 年實際／1Q 估算）各釘邊界。全離線、合成資料。"""
from __future__ import annotations

import pytest

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE

# A、C 在此組合必 Pass（OCF/流動負債=150%、(OCF−股利)/(固定+長投)≈17.6%），使整條 Status 只取決於 B。
_AC_PASS = {**BASE, "流動負債(千)": 200_000, "現金股利(千)": 0}


def _rule(fd):
    return F.analyze_financial_health("", "9", fd)["survival_module"]["Rule_100_100_10"]


@pytest.mark.parametrize("ratio,exp", [(99.9, "Fail"), (100.0, "Fail"), (100.1, "Pass")])
def test_b_five_year_path_strictly_greater_than_100(ratio, exp):
    r = _rule({**_AC_PASS, "b_item_5y": {"status": "ok", "ratio": ratio, "label": f"{ratio}%（5年實際）"}})
    assert r["Status"] == exp


@pytest.mark.parametrize("capex,b_text,exp", [
    (280_000, "100.0%(1Q估)", "Fail"),     # denom=280000+20000+0=300000 → 300000/300000×100=100.0
    (279_700, "100.1%(1Q估)", "Pass"),     # denom=299700 → 100.1001 → round 100.1
    (280_300, "99.9%(1Q估)", "Fail"),      # denom=300300 → 99.9001 → 99.9
])
def test_b_single_quarter_estimate_path_strictly_greater_than_100(capex, b_text, exp):
    r = _rule({**_AC_PASS, "資本支出(千)": capex})
    assert b_text in r["Cash_Flow_Adequacy"]
    assert r["Status"] == exp


def test_threshold_constant_unchanged_and_consumers_agree():
    from shared import financial_health_thresholds as T
    assert T.FH_CASHFLOW_ADEQUACY_MIN_PCT == 100.0 and T.MJ_CASHFLOW_ADEQUACY_MIN_PCT == 100.0


# ── 未捨入原值：99.995／100.004 不因顯示四捨五入改判（GPT／AI2 14:46Z）────────
@pytest.mark.parametrize("raw,exp", [(99.9, "Fail"), (99.995, "Fail"), (100.0, "Fail"), (100.004, "Pass"), (100.1, "Pass")])
def test_five_year_uses_unrounded_raw_not_display_rounding(raw, exp):
    # 顯示值 ratio 為四捨五入至 0.1（99.995→100.0、100.004→100.0）；判定看 ratio_raw
    r = _rule({**_AC_PASS, "b_item_5y": {"status": "ok", "ratio": round(raw, 1), "ratio_raw": raw, "label": f"{round(raw, 1)}%（5年實際）"}})
    assert r["Status"] == exp


def test_five_year_falls_back_to_display_ratio_when_raw_missing_or_invalid():
    for bad in (None, "x", True, float("nan"), float("inf")):
        r = _rule({**_AC_PASS, "b_item_5y": {"status": "ok", "ratio": 100.0, "ratio_raw": bad, "label": "100.0%（5年實際）"}})
        assert r["Status"] == "Fail", bad                                  # 100.0 → 嚴格 > 仍 Fail
        r2 = _rule({**_AC_PASS, "b_item_5y": {"status": "ok", "ratio": 100.1, "ratio_raw": bad, "label": "100.1%（5年實際）"}})
        assert r2["Status"] == "Pass", bad


@pytest.mark.parametrize("denom,exp", [
    (300_000, "Fail"),        # 300000/300000×100 = 100.0 exactly
    (299_999, "Pass"),        # 100.00033… → 顯示 100.0 但原值 > 100
    (300_015, "Fail"),        # 99.995 → 顯示 100.0（round 1 位）但原值 < 100
])
def test_single_quarter_uses_unrounded_raw(denom, exp):
    # capex 調整使 denom＝capex＋inv_inc(20000)＋div(0)
    r = _rule({**_AC_PASS, "資本支出(千)": denom - 20_000})
    assert r["Cash_Flow_Adequacy"].startswith("100.0%(1Q估)") and r["Status"] == exp
