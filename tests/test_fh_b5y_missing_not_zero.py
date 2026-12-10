"""FH-B5Y-FETCHER-MISSING-AS-ZERO：5 年現金流量允當比率——科目「缺失」不得當「真零」（40·§1 Fail Loud, Never Fake；Missing≠0）。

規格出處：P1 金融對拍 oracle（20:55Z，基準 main 70a36a92）＋AI2 裁示（#1199 18:38Z 補充；20:56Z 裁示 A–E）。單位千元、Y1 最舊（2021）。
  · 「列存在」判定先於加總；alias 或 fuzzy 命中＝存在；fuzzy 只在 alias 無列時跑（真 0 列不得被 fuzzy 偷換）。
  · OCF 無列→insufficient_data／numerator_missing；OCF 有列且 Σ＝0＝真 0→ok、ratio 0.0、B Fail。
  · CapEx 無列或部分年份無列→insufficient_data／capex_missing；存貨「部分年份有列」→insufficient_data／inventory_partial_missing；
    OCF 部分缺年→numerator_missing；存貨全窗無列→視為未發生（=0）；股利無列→維持 0。
  · 存貨混號（abs(淨和) vs 僅正值）＝已上拋 GPT Q31，本 PR 不改；本檔只用同號資料，混號＝NV。
  · 每案：ratio＝round(raw,1)；status≠ok 不出 ratio／raw／百分比 label；ok 時 denom＝round(capex+inv+div)。
離線、合成 FinMind 回應。
"""
from __future__ import annotations

from unittest.mock import patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW
import src.services.financial_health_engine as F
from tests.test_fh_q30_b_unknown_na_candidate import _fd
from tests.test_xv_m3_s4b_cash_flow_5y_fail_not_cached import _Sess

_YEARS = (2021, 2022, 2023, 2024, 2025)
_OCF = ("CashFlowsFromOperatingActivities", "營業活動之淨現金流入（流出）")
_CAPEX = ("AcquisitionOfPropertyPlantAndEquipment", "取得不動產、廠房及設備")
_INV = ("IncreaseDecreaseInInventories", "存貨增加")
_DIV = ("CashDividendsPaid", "發放現金股利")


def _rows(spec: dict, years=_YEARS):
    """spec: {科目: 五年總額（均分）| {年: 值} | [逐年值]}；None＝無列。CapEx／股利以負值入表（取絕對值）。"""
    out = []
    for y in years:
        for (t, o), v in spec.items():
            if v is None:
                continue
            if isinstance(v, dict):
                val = v.get(y)
            elif isinstance(v, (list, tuple)):
                val = v[years.index(y)]
            else:
                val = v / len(years)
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


def _run(spec, sid, years=_YEARS):
    with patch.object(TW, "build_proxy_session", lambda: _Sess(_rows(spec, years))):
        return TW.fetch_5_years_cash_flow(sid, "t")


def _assert_contract(r):
    if r["status"] == "ok":
        assert r["ratio"] == round(r["ratio_raw"], 1)
        assert r["denom_5y"] == round(r["capex_5y"] + r["inv_inc_5y"] + r["div_5y"]) or abs(r["denom_5y"] - (r["capex_5y"] + r["inv_inc_5y"] + r["div_5y"])) <= 1
    else:
        assert r["ratio"] is None and "ratio_raw" not in r and "%" not in r["label"]


def _b(r, flag: bool):
    """把 fetcher 結果餵給引擎；回 (B_Status, 原因碼, 舊口徑 Status)。flag＝Q30 候選旗標。"""
    fd = _fd("P", "P", {"b_item_5y": r, "現金股利(千)": 0})
    on = F._no_ai_survival(fd, _b_unknown_na=True)["Survival_Module"]["Rule_100_100_10"]
    off = F._no_ai_survival(fd, _b_unknown_na=False)["Survival_Module"]["Rule_100_100_10"]
    return (on["B_Status"], on["B_Unknown_Cause"]) if flag else off["Status"]


# 主案：(id, spec, status, reason, ratio, raw, 旗標關 B 判定, 旗標開 (B_Status, cause))
_FULL = {_OCF: 1200, _CAPEX: -300, _INV: 50, _DIV: -250}
_CASES = [
    ("G1", _FULL, "ok", None, 200.0, 200.0, "Pass", ("Pass", "")),
    ("G2", {**_FULL, _OCF: 500}, "ok", None, 83.3, 500 / 600 * 100, "Fail", ("Fail", "")),
    ("G3", {**_FULL, _OCF: 600}, "ok", None, 100.0, 100.0, "Fail", ("Fail", "")),                      # 嚴格 >100
    ("G4", {**_FULL, _OCF: 10004, _CAPEX: -9700, _INV: 50, _DIV: -250}, "ok", None, 100.0, 100.04, "Pass", ("Pass", "")),
    ("G5", {**_FULL, _OCF: 9996, _CAPEX: -9700, _INV: 50, _DIV: -250}, "ok", None, 100.0, 99.96, "Fail", ("Fail", "")),
    ("G6", {k: v for k, v in _FULL.items() if k != _OCF}, "insufficient_data", "numerator_missing", None, None, "Fail", ("N/A", "required_field_missing")),
    ("G7", {**_FULL, _OCF: [100, -100, 100, -100, 0]}, "ok", None, 0.0, 0.0, "Fail", ("Fail", "")),       # OCF 真 0（有列且 Σ＝0）
    ("G8", {_OCF: 1200, _DIV: -250}, "insufficient_data", "capex_missing", None, None, "Fail", ("N/A", "required_field_missing")),
    ("G9", {_OCF: 1200, _CAPEX: [0] * 5, _DIV: -250}, "ok", None, 480.0, 480.0, "Pass", ("Pass", "")),    # CapEx 真 0 → 分母 250
    ("G10", {_OCF: 1200, _CAPEX: -300, _DIV: -250, _INV: {2025: 10}}, "insufficient_data", "inventory_partial_missing", None, None, "Fail", ("N/A", "required_field_missing")),
    ("G11", {_OCF: 1200, _CAPEX: -300, _DIV: -250}, "ok", None, 218.2, 1200 / 550 * 100, "Pass", ("Pass", "")),   # 存貨全無＝未發生
    ("G12", {_OCF: 1200, _CAPEX: -300, _INV: 100}, "ok", None, 300.0, 300.0, "Pass", ("Pass", "")),             # 股利無列＝0
    ("E2", {_OCF: 1200, _CAPEX: [0] * 5}, "insufficient_data", "denominator_zero", None, None, "Fail", ("N/A", "invalid_denominator")),
]


@pytest.mark.parametrize("cid,spec,status,reason,ratio,raw,b_off,b_on", _CASES, ids=[c[0] for c in _CASES])
def test_oracle_cases(cid, spec, status, reason, ratio, raw, b_off, b_on):
    r = _run(spec, f"O{cid}")
    assert r["status"] == status and r.get("reason") == reason, r
    _assert_contract(r)
    if status == "ok":
        assert r["ratio"] == ratio and r["ratio_raw"] == pytest.approx(raw, abs=1e-6)
    assert _b(r, flag=False) == b_off
    assert _b(r, flag=True) == b_on


def test_e3_only_two_years_is_insufficient_history():
    r = _run(_FULL, "E3", years=(2024, 2025))
    assert r["status"] == "insufficient_data" and r.get("reason") == "insufficient_history"
    _assert_contract(r)


def test_e1_old_cache_without_ratio_raw_precision():
    old = {"status": "ok", "ratio": 100.0, "label": "100.0%（5年實際）"}
    assert _b(old, flag=False) == "Fail" and _b(old, flag=True) == ("N/A", "precision_insufficient")
    hi = {"status": "ok", "ratio": 100.1, "label": "100.1%（5年實際）"}
    assert _b(hi, flag=False) == "Pass" and _b(hi, flag=True) == ("Pass", "")


def test_components_state_distinguishes_absent_zero_present_partial():
    r = _run(_FULL, "S1")
    assert r["components_state"] == {"ocf": "present", "capex": "present", "inventory": "present", "dividend": "present"}
    r = _run({_OCF: 1200, _CAPEX: [0] * 5, _DIV: -250}, "S2")
    assert r["components_state"]["capex"] == "present_zero" and r["components_state"]["inventory"] == "absent"
    r = _run({_OCF: 1200, _CAPEX: -300, _DIV: -250, _INV: {2025: 10}}, "S3")
    assert r["components_state"]["inventory"] == "partial_years"
    r = _run({_OCF: 1200, _DIV: -250}, "S4")
    assert r["components_state"]["capex"] == "absent"
    r = _run({_OCF: 1200}, "S5")                              # 三項分母元件均無列＝既有 denominator_zero 語意不變
    assert r["reason"] == "denominator_zero"


def test_ocf_or_capex_partial_years_are_conservative_insufficient():
    r = _run({_OCF: {2023: 200, 2024: 200, 2025: 200}, _CAPEX: -300, _DIV: -250}, "P1")
    assert r["status"] == "insufficient_data" and r["reason"] == "numerator_missing" and r["components_state"]["ocf"] == "partial_years"
    r = _run({_OCF: 1200, _CAPEX: {2024: -100, 2025: -100}, _DIV: -250}, "P2")
    assert r["status"] == "insufficient_data" and r["reason"] == "capex_missing" and r["components_state"]["capex"] == "partial_years"
    r = _run({_OCF: 1200, _CAPEX: -300, _DIV: -250, _INV: {2021: 40, 2022: 10}}, "P3")       # 早期有、當期無
    assert r["status"] == "insufficient_data" and r["reason"] == "inventory_partial_missing"


def test_fuzzy_never_replaces_a_real_zero_row():
    """OCF alias 有列且 Σ＝0 時，另一個『營業活動』字樣的列不得被 fuzzy 拿來偷換（G9 對應 CapEx 側同理）。"""
    other = ("OtherOperatingActivitiesX", "其他營業活動")
    r = _run({_OCF: [100, -100, 100, -100, 0], other: 999, _CAPEX: -300, _DIV: -250}, "F1")
    assert r["status"] == "ok" and r["ratio_raw"] == 0.0
    r = _run({_OCF: 1200, _CAPEX: [0] * 5, ("PlantEquipmentOther", "其他設備支出"): -999, _DIV: -250}, "F2")
    assert r["status"] == "ok" and r["capex_5y"] == 0 and r["ratio_raw"] == pytest.approx(480.0)


def test_fuzzy_still_used_when_alias_has_no_row():
    r = _run({("NetCashFromOperatingActivitiesZ", "來自營業活動之現金流"): 1200, _CAPEX: -300, _DIV: -250}, "F3")
    assert r["status"] == "ok" and r["components_state"]["ocf"] == "present"


# ── 突變（舊／天真寫法必紅；以原始碼替換後在樁環境重跑）──────────────────────────────────────
def _run_mutated(monkeypatch, tmp_path, old, new, spec, sid):
    import importlib.util
    import pathlib
    import sys
    src = pathlib.Path(TW.__file__).read_text(encoding="utf-8")
    assert src.count(old) == 1, old
    p = tmp_path / "tw_mut.py"
    p.write_text(src.replace(old, new), encoding="utf-8")
    name = "src.data.stock._tw_mut_" + sid.lower()
    spec_ = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec_)
    sys.modules[name] = mod
    try:
        spec_.loader.exec_module(mod)
        monkeypatch.setattr(mod._cash_flow_5y_fail_cooldown, "seconds", 0.0)
        mod.fetch_5_years_cash_flow.clear()
        with patch.object(mod, "build_proxy_session", lambda: _Sess(_rows(spec))):
            return mod.fetch_5_years_cash_flow(sid, "t")
    finally:
        sys.modules.pop(name, None)


def test_mutation_capex_absent_goes_ok_turns_red(monkeypatch, tmp_path):
    r = _run_mutated(monkeypatch, tmp_path, "if (_st_cx == 'absent' and not (_st_inv == 'absent' and _st_div == 'absent')) or _cx_part:", "if False:", {_OCF: 1200, _DIV: -250}, "M1")
    assert r["status"] == "ok" and r["ratio_raw"] == pytest.approx(480.0)      # 天真 480.0 Pass → 本檔 G8 必紅


def test_mutation_ocf_real_zero_as_missing_turns_red(monkeypatch, tmp_path):
    r = _run_mutated(monkeypatch, tmp_path, "if _st_ocf == 'absent' or _ocf_part:", "if _st_ocf == 'absent' or _ocf_part or ocf_5y == 0:",
                     {**_FULL, _OCF: [100, -100, 100, -100, 0]}, "M2")
    assert r["status"] == "insufficient_data"                                   # 把真 0 當缺失 → G7 必紅
