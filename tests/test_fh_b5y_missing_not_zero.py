"""FH-B5Y-FETCHER-MISSING-AS-ZERO：5 年現金流量允當比率——科目「缺失」不得當「真零」（40·§1 Fail Loud, Never Fake；Missing≠0）。

三態 `_sum_opt`：absent／present_zero／present。AI2 裁示（對齊 1Q 路徑）：
OCF absent→insufficient_data（標籤「分子缺失」）、OCF 真零→insufficient_data（標籤「分子為 0」，兩者可區分）；
CapEx absent→不可判定（沿用既有 insufficient_data 通道；⛔ 不新增 Pass/Fail）；
存貨：當期（窗內最新年）有值且前期有缺年→不可判定；全窗皆無存貨列→視為未發生（=0）；
現金股利 absent→維持 0（查無＝0，不變）。ok 路徑數值逐位元不變；ratio_raw／status 語意不變。離線、合成 FinMind 回應。
"""
from __future__ import annotations

from unittest.mock import patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW
from tests.test_xv_m3_s4b_cash_flow_5y_fail_not_cached import _Sess

_YEARS = (2021, 2022, 2023, 2024, 2025)
_OCF = ("CashFlowsFromOperatingActivities", "營業活動之淨現金流入（流出）")
_CAPEX = ("AcquisitionOfPropertyPlantAndEquipment", "取得不動產、廠房及設備")
_INV = ("IncreaseDecreaseInInventories", "存貨增加")
_DIV = ("CashDividendsPaid", "發放現金股利")


def _rows(spec: dict, years=_YEARS):
    """spec: {科目tuple: 每年值 | {年:值}}；值為 None＝該年不給列。"""
    out = []
    for y in years:
        for (t, o), v in spec.items():
            val = v.get(y) if isinstance(v, dict) else v
            if val is None:
                continue
            out.append({"date": f"{y}-12-31", "type": t, "origin_name": o, "value": val})
    return {"status": 200, "data": out}


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


def _run(spec, sid):
    with patch.object(TW, "build_proxy_session", lambda: _Sess(_rows(spec))):
        return TW.fetch_5_years_cash_flow(sid, "t")


def test_ok_path_numbers_unchanged_and_components_state_additive():
    r = _run({_OCF: 40000, _CAPEX: -24000, _DIV: -16000}, "A1")
    assert r["status"] == "ok" and r["ratio"] == 100.0 and r["ratio_raw"] == pytest.approx(100.0)
    assert (r["ocf_5y"], r["capex_5y"], r["inv_inc_5y"], r["div_5y"], r["denom_5y"]) == (200000, 120000, 0, 80000, 200000)
    assert r["components_state"] == {"ocf": "present", "capex": "present", "inventory": "absent", "dividend": "present"}


def test_capex_absent_with_dividend_present_is_undeterminable_not_pass():
    """突變：舊碼把缺失 CapEx 當 0，分母只剩股利 → ratio 暴增而誤判 Pass。"""
    r = _run({_OCF: 40000, _DIV: -1000}, "A2")                 # OCF 20 萬、僅股利 5000 → 舊碼 ratio=4000%
    assert r["status"] == "insufficient_data" and r["ratio"] is None
    assert r["reason"] == "denominator_component_missing" and "CapEx" in r["label"]
    assert r["components_state"]["capex"] == "absent"


def test_capex_present_zero_is_distinguishable_from_absent():
    r = _run({_OCF: 40000, _CAPEX: 0, _DIV: -16000}, "A3")      # 真零（有列、值 0）→ 可判定
    assert r["status"] == "ok" and r["components_state"]["capex"] == "present_zero"


def test_ocf_absent_vs_zero_distinguishable_labels():
    a = _run({_CAPEX: -24000, _DIV: -16000}, "A4")
    z = _run({_OCF: 0, _CAPEX: -24000, _DIV: -16000}, "A5")
    assert a["status"] == z["status"] == "insufficient_data"
    assert "分子缺失" in a["label"] and a["reason"] == "numerator_missing" and a["components_state"]["ocf"] == "absent"
    assert "分子為 0" in z["label"] and z["reason"] == "numerator_zero" and z["components_state"]["ocf"] == "present_zero"


def test_inventory_current_present_prior_gap_is_undeterminable():
    inv = {2025: 500, 2024: 400}                                 # 當期有值、2021-2023 缺列
    r = _run({_OCF: 40000, _CAPEX: -24000, _DIV: -16000, _INV: inv}, "A6")
    assert r["status"] == "insufficient_data" and r["reason"] == "denominator_component_missing"
    assert "存貨" in r["label"] and r["components_state"]["inventory"] == "partial_years"


def test_inventory_absent_all_years_treated_as_not_occurred():
    r = _run({_OCF: 40000, _CAPEX: -24000, _DIV: -16000}, "A7")
    assert r["status"] == "ok" and r["inv_inc_5y"] == 0 and r["components_state"]["inventory"] == "absent"


def test_inventory_full_years_present_included_in_denominator():
    r = _run({_OCF: 40000, _CAPEX: -24000, _DIV: -16000, _INV: 1000}, "A8")
    assert r["status"] == "ok" and r["inv_inc_5y"] == 5000 and r["denom_5y"] == 205000
    assert r["components_state"]["inventory"] == "present"


def test_dividend_absent_keeps_zero_unchanged():
    r = _run({_OCF: 40000, _CAPEX: -24000}, "A9")
    assert r["status"] == "ok" and r["div_5y"] == 0 and r["components_state"]["dividend"] == "absent"
    assert r["ratio_raw"] == pytest.approx(200000 / 120000 * 100)


def test_all_denominator_components_absent_keeps_denominator_zero_result():
    r = _run({_OCF: 40000}, "B1")
    assert r["status"] == "insufficient_data" and r["reason"] == "denominator_zero" and "分母為零" in r["label"]


def test_ratio_raw_boundary_exactly_100_not_pass_semantics_unchanged():
    r = _run({_OCF: 40000, _CAPEX: -24000, _DIV: -16000}, "B2")
    assert r["ratio_raw"] == pytest.approx(100.0) and not (r["ratio_raw"] > 100.0)


def test_fuzzy_fallback_triggers_on_absent_only_not_on_present_zero():
    """OCF 真零（有列加總 0）不再被模糊比對覆蓋；別名缺失才模糊比對。"""
    other = ("OtherOperatingActivitiesX", "其他營業活動")
    r = _run({_OCF: 0, _CAPEX: -24000, other: 999}, "B3")
    assert r["status"] == "insufficient_data" and r["reason"] == "numerator_zero"
    r2 = _run({("NetCashFromOperatingActivitiesZ", "來自營業活動之現金流"): 40000, _CAPEX: -24000, _DIV: -16000}, "B4")
    assert r2["status"] == "ok" and r2["components_state"]["ocf"] == "present"
