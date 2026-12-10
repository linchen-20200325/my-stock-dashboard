"""GPT Q15(b)（#1199 c7576681276）：CF 期間口徑（YTD／單季）未證 → 100-100-10 的 A／C／B-單季估算「未評估」。
B 的 5 年實際（b_item_5y）為已證獨立路徑，保留。全離線、合成資料；作者自跑，未經第二組驗證。"""
from __future__ import annotations

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE


def _surv(**o):
    fd = {k: v for k, v in {**BASE, **o}.items() if v is not Ellipsis}
    return F.analyze_financial_health("", "9", fd)["survival_module"]


def _rule(**o):
    return _surv(**o)["Rule_100_100_10"]


def test_default_flag_is_false():
    assert F.FH_CF_PERIOD_BASIS_PROVEN is False


def test_ocf_present_but_basis_unproven_all_three_unevaluated_never_pass_fail():
    r = _rule()
    assert r["Cash_Flow_Ratio"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Cash_Flow_Adequacy"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Cash_Reinvestment"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Status"] == "N/A"
    assert "口徑" in r["Insight"]


def test_five_year_actual_path_is_kept():
    r = _rule(b_item_5y={"status": "ok", "ratio": 150.0, "label": "150.0%（5年實際）"})
    assert r["Cash_Flow_Adequacy"] == "150.0%（5年實際）" and r["Status"] == "Pass"
    assert r["Cash_Flow_Ratio"] == F.NA_CF_BASIS_UNPROVEN
    r = _rule(b_item_5y={"status": "ok", "ratio": 50.0, "label": "50.0%（5年實際）"})
    assert r["Status"] == "Fail"


def test_cf_gap_keeps_its_own_literal_not_basis_literal():
    r = _rule(**{"OCF(千)": 0})
    assert r["Cash_Flow_Ratio"] == F.NA_NO_CASHFLOW
    assert "Data_Gap" in _surv(**{"OCF(千)": 0})


def test_unproven_basis_never_triggers_swap_even_for_bad_cash_flow():
    """OCF 極差（單期為負）→ 舊制 Fail 會拖低分；口徑未證時不得因 CF 項觸發 Fail。"""
    r = _rule(**{"OCF(千)": -5_000_000})
    assert r["Status"] == "N/A"


def test_other_survival_checks_still_evaluated():
    s = _surv()
    assert s["Cash_Ratio"]["Status"] != "N/A" and s["DSO_Speed"]["Status"] != "N/A"


def test_flag_true_restores_formula_values():
    import pytest
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", True)
        r = _rule()
        assert r["Status"] in ("Pass", "Fail") and r["Cash_Flow_Ratio"].endswith("%")
