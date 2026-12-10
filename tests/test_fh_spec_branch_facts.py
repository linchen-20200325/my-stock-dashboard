"""SPEC §6.6 實測表釘住（現況事實，不是目標態）：B 項分支落入單季估算、insufficient_data＝Fail、OCF 真 0／查無同走缺漏分支。
全離線、合成資料；不依賴等號歸屬（B 的 >= → > 另案）。"""
from __future__ import annotations

import pytest

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE

_AC = {**BASE, "流動負債(千)": 200_000}


def _rule(**o):
    fd = {k: v for k, v in {**_AC, **o}.items() if v is not Ellipsis}
    r = F.analyze_financial_health("", "9", fd)["survival_module"]["Rule_100_100_10"]
    return r["Cash_Flow_Adequacy"], r["Status"]


@pytest.mark.parametrize("b5", [
    None, {}, {"status": "ok", "ratio": None, "label": "x"}, {"status": "pending", "ratio": 150.0, "label": "x"},
    {"ratio": 150.0, "label": "x"}])
def test_unqualified_or_unknown_5y_result_falls_into_single_quarter_estimate(b5):
    kw = {} if b5 is None else {"b_item_5y": b5}
    disp, st = _rule(**kw)
    assert disp.endswith("%(1Q估)") and st == "Pass"


def test_insufficient_history_displays_na_but_is_fail():
    disp, st = _rule(b_item_5y={"status": "insufficient_data", "ratio": None, "label": "上市未滿5年"})
    assert disp == "N/A（上市未滿5年）" and st == "Fail"


def test_error_is_na_and_not_counted_as_failure():
    assert _rule(b_item_5y={"status": "error", "ratio": None, "label": "x"}) == ("N/A（5年歷史資料未取得）", "Pass")


def test_five_year_ok_uses_actual():
    assert _rule(b_item_5y={"status": "ok", "ratio": 150.0, "label": "150.0%（5年實際）"}) == ("150.0%（5年實際）", "Pass")


@pytest.mark.parametrize("ocf", [0, None, ...])
def test_ocf_true_zero_and_absent_take_same_gap_branch(ocf):
    assert _rule(**{"OCF(千)": ocf}) == (F.NA_NO_CASHFLOW, "N/A")


def test_capex_absent_vs_true_zero():
    assert _rule(**{"資本支出(千)": ...}) == (F.NA_FIELD_ABSENT, "Pass")
    disp, st = _rule(**{"資本支出(千)": 0})
    assert disp.endswith("%(1Q估)") and st == "Pass"
