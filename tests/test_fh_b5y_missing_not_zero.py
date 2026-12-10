"""FH-B5Y-FETCHER-MISSING-AS-ZERO：5 年現金流量允當比率——科目「缺失」不得當「真零」（40·§1 Fail Loud, Never Fake；Missing≠0）。

規格出處：P1 金融對拍 oracle（20:55Z，基準 main 70a36a92）＋AI2 裁示（#1199 18:38Z 補充；20:56Z 裁示 A–E）。單位千元、Y1 最舊（2021）。
  · 「列存在」判定先於加總；alias 或 fuzzy 命中＝存在；fuzzy 只在 alias 無列時跑（真 0 列不得被 fuzzy 偷換）。
  · OCF 無列→insufficient_data／numerator_missing；OCF 有列且 Σ＝0＝真 0→ok、ratio 0.0、B Fail。
  · CapEx 無列或部分年份無列→insufficient_data／capex_missing；OCF 部分缺年→numerator_missing；股利無列→維持 0。
  · 存貨（GPT Q31 (ii)，c7581270667 21:45Z）：增加額＝Σ_{y=1..5} max(年末餘額_y − 年末餘額_{y−1}, 0)，取**資產負債表**餘額
    （不是五年淨額 floor、不是 abs；⛔ 不以 CF 存貨變動 alias 頂替）；缺年末餘額／餘額為負（符號未證）／BS 取不到→insufficient_data／
    inventory_partial_missing；BS 有列但無存貨科目→0；五年全減＝真 0 合法。
  · 每案：ratio＝round(raw,1)；status≠ok 不出 ratio／raw／百分比 label；ok 時 denom＝round(capex+inv+div)。
離線、合成 FinMind 回應。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW
import src.services.financial_health_engine as F
from tests.test_fh_q30_b_unknown_na_candidate import _fd

_YEARS = (2021, 2022, 2023, 2024, 2025)
_OCF = ("CashFlowsFromOperatingActivities", "營業活動之淨現金流入（流出）")
_CAPEX = ("AcquisitionOfPropertyPlantAndEquipment", "取得不動產、廠房及設備")
_INV_CF = ("IncreaseDecreaseInInventories", "存貨增加")        # CF 存貨變動 alias：Q31 後**不得**參與分母（測試以餵入但無影響證明）
_BAL = ("Inventories", "存貨")                                   # BS 存貨餘額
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


def _bs(inv=None, *, extra=True, dup=False, quarterly=False, years=range(2020, 2026)):
    """資產負債表回應。inv：逐年末餘額（list 對應 2020..2025 或 {年:餘額}）；None＝BS 有列但無存貨科目。"""
    out = []
    for y in years:
        if extra:
            out.append({"date": f"{y}-12-31", "type": "TotalAssets", "origin_name": "資產總額", "value": 1000.0})
        if quarterly:
            out.append({"date": f"{y}-06-30", "type": _BAL[0], "origin_name": _BAL[1], "value": 999999.0})     # 非年末列不得被採用
        if inv is None:
            continue
        v = inv.get(y) if isinstance(inv, dict) else inv[list(range(2020, 2026)).index(y)]
        if v is None:
            continue
        out.append({"date": f"{y}-12-31", "type": _BAL[0], "origin_name": _BAL[1], "value": v})
        if dup:
            out.append({"date": f"{y}-12-31", "type": "InventoriesNet", "origin_name": "存貨淨額", "value": v})
    return {"status": 200, "data": out}


class _Sess:
    """依 dataset 回應：CF → cf；BalanceSheet → bs（bs 為 Exception 實例＝該呼叫拋例外；None＝status≠200）。"""

    def __init__(self, cf, bs):
        self.cf, self.bs, self.calls = cf, bs, []

    def get(self, *a, **k):
        ds = (k.get("params") or {}).get("dataset")
        self.calls.append(ds)
        it = self.cf if ds == "TaiwanStockCashFlowsStatement" else self.bs
        if isinstance(it, BaseException):
            raise it
        r = MagicMock()
        r.json.return_value = it if it is not None else {"status": 402, "data": []}
        return r


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


def _run(spec, sid, years=_YEARS, bs=None):
    """spec＝CF 各科目；bs＝資產負債表回應（預設：BS 有列、無存貨科目）。"""
    sess = _Sess(_rows(spec, years), bs if bs is not None else _bs(None))
    with patch.object(TW, "build_proxy_session", lambda: sess):
        r = TW.fetch_5_years_cash_flow(sid, "t")
    r["__calls__"] = list(sess.calls)
    return r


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
_FULL = {_OCF: 1200, _CAPEX: -300, _DIV: -250}
_INV50 = _bs([100, 110, 120, 130, 140, 150])      # 增加額 5×10＝50
_CASES = [
    # (id, CF spec, status, reason, ratio, raw, 旗標關 B, 旗標開 (B_Status, cause), BS 回應)
    ("G1", _FULL, "ok", None, 200.0, 200.0, "Pass", ("Pass", ""), _INV50),
    ("G2", {**_FULL, _OCF: 500}, "ok", None, 83.3, 500 / 600 * 100, "Fail", ("Fail", ""), _INV50),
    ("G3", {**_FULL, _OCF: 600}, "ok", None, 100.0, 100.0, "Fail", ("Fail", ""), _INV50),                  # 嚴格 >100
    ("G4", {**_FULL, _OCF: 10004, _CAPEX: -9700}, "ok", None, 100.0, 100.04, "Pass", ("Pass", ""), _INV50),
    ("G5", {**_FULL, _OCF: 9996, _CAPEX: -9700}, "ok", None, 100.0, 99.96, "Fail", ("Fail", ""), _INV50),
    ("G6", {k: v for k, v in _FULL.items() if k != _OCF}, "insufficient_data", "numerator_missing", None, None, "Fail", ("N/A", "required_field_missing"), _INV50),
    ("G7", {**_FULL, _OCF: [100, -100, 100, -100, 0]}, "ok", None, 0.0, 0.0, "Fail", ("Fail", ""), _INV50),   # OCF 真 0（有列且 Σ＝0）
    ("G8", {_OCF: 1200, _DIV: -250}, "insufficient_data", "capex_missing", None, None, "Fail", ("N/A", "required_field_missing"), None),
    ("G9", {_OCF: 1200, _CAPEX: [0] * 5, _DIV: -250}, "ok", None, 480.0, 480.0, "Pass", ("Pass", ""), None),   # CapEx 真 0 → 分母 250
    ("G10", {_OCF: 1200, _CAPEX: -300, _DIV: -250}, "insufficient_data", "inventory_partial_missing", None, None, "Fail", ("N/A", "required_field_missing"),
     _bs({2025: 150})),                                                                                       # 存貨餘額只有 Y5 → 缺年末餘額
    ("G11", {_OCF: 1200, _CAPEX: -300, _DIV: -250}, "ok", None, 218.2, 1200 / 550 * 100, "Pass", ("Pass", ""), None),   # BS 有列但無存貨科目＝0
    ("G12", {_OCF: 1200, _CAPEX: -300}, "ok", None, 300.0, 300.0, "Pass", ("Pass", ""), _bs([100, 120, 140, 160, 180, 200])),   # 股利無列＝0；存貨 5×20＝100
    ("E2", {_OCF: 1200, _CAPEX: [0] * 5}, "insufficient_data", "denominator_zero", None, None, "Fail", ("N/A", "invalid_denominator"), None),
]


@pytest.mark.parametrize("cid,spec,status,reason,ratio,raw,b_off,b_on,bs", _CASES, ids=[c[0] for c in _CASES])
def test_oracle_cases(cid, spec, status, reason, ratio, raw, b_off, b_on, bs):
    r = _run(spec, f"O{cid}", bs=bs)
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
    r = _run(_FULL, "S1", bs=_INV50)
    assert r["components_state"] == {"ocf": "present", "capex": "present", "inventory": "present", "dividend": "present"}
    r = _run({_OCF: 1200, _CAPEX: [0] * 5, _DIV: -250}, "S2")
    assert r["components_state"]["capex"] == "present_zero" and r["components_state"]["inventory"] == "absent"
    r = _run({_OCF: 1200, _CAPEX: -300, _DIV: -250}, "S3", bs=_bs({2025: 150}))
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
    r = _run({_OCF: 1200, _CAPEX: -300, _DIV: -250}, "P3", bs=_bs({2020: 40, 2021: 10, 2022: 20}))   # 早期有、當期無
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
def _run_mutated(monkeypatch, tmp_path, old, new, spec, sid, bs=None):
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
        with patch.object(mod, "build_proxy_session", lambda: _Sess(_rows(spec), bs if bs is not None else _bs(None))):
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


# ── Q31 (ii)：存貨增加額＝Σ max(年末餘額差, 0)（資產負債表餘額）────────────────────────────────
def _inv_run(balances, sid, **bs_kw):
    return _run(_FULL, sid, bs=_bs(balances, **bs_kw))


def test_q31_positive_increase_only_not_net_not_abs():
    """P1 oracle 新例：逐年差 +100,−80,+20,0,−10 → 正增加 120（淨額 30、abs 210 皆錯）。"""
    r = _inv_run([1000, 1100, 1020, 1040, 1040, 1030], "Q1")
    assert r["status"] == "ok" and r["inv_inc_5y"] == 120
    assert r["denom_5y"] == 300 + 250 + 120 and r["components_state"]["inventory"] == "present"


def test_q31_all_decreasing_is_legit_real_zero_not_missing():
    r = _inv_run([600, 500, 400, 300, 200, 100], "Q2")
    assert r["status"] == "ok" and r["inv_inc_5y"] == 0 and r["components_state"]["inventory"] == "present"


def test_q31_missing_year_end_balance_is_undeterminable_not_zero():
    r = _inv_run({2020: 100, 2021: 110, 2022: 120, 2024: 140, 2025: 150}, "Q3")      # 缺 2023 年末
    assert r["status"] == "insufficient_data" and r["reason"] == "inventory_partial_missing"
    assert r["components_state"]["inventory"] == "partial_years"


def test_q31_negative_balance_sign_unproven_is_undeterminable():
    r = _inv_run([100, 110, -120, 130, 140, 150], "Q4")
    assert r["status"] == "insufficient_data" and r["reason"] == "inventory_partial_missing"
    assert r["components_state"]["inventory"] == "sign_unproven"


def test_q31_balance_sheet_unavailable_is_undeterminable_not_cf_alias_substitute():
    """BS 取不到（status≠200／例外）→ 存貨項不可判定；CF 內的存貨變動 alias 不得頂替。"""
    spec = {**_FULL, _INV_CF: 500}                                    # CF 有存貨變動列（若被拿來頂＝分母多 500）
    for bs in ({"status": 402, "data": []}, RuntimeError("boom api_key=abcdef0123456789abcdef0123456789")):
        r = _run(spec, "Q5", bs=bs)
        assert r["status"] == "insufficient_data" and r["reason"] == "inventory_partial_missing"
        assert r["components_state"]["inventory"] == "unavailable"
        TW.fetch_5_years_cash_flow.clear()


def test_q31_cf_inventory_alias_never_feeds_denominator():
    r = _run({**_FULL, _INV_CF: [100, -80, 20, 0, -10]}, "Q6", bs=_bs(None))
    assert r["status"] == "ok" and r["inv_inc_5y"] == 0 and r["denom_5y"] == 550     # CF alias 只被忽略


def test_q31_duplicate_aliases_not_double_counted_and_quarterly_rows_ignored():
    r = _inv_run([100, 110, 120, 130, 140, 150], "Q7", dup=True, quarterly=True)    # 同年末 Inventories＋InventoriesNet 皆有；另有 6 月列
    assert r["status"] == "ok" and r["inv_inc_5y"] == 50                               # 不加倍、不吃季度列


def test_q31_balance_sheet_requested_with_dataset_param_and_header_only_token():
    r = _inv_run([100, 110, 120, 130, 140, 150], "Q8")
    assert r["__calls__"] == ["TaiwanStockCashFlowsStatement", "TaiwanStockBalanceSheet"]


def test_mutation_net_instead_of_per_year_max_turns_red(monkeypatch, tmp_path):
    r = _run_mutated(monkeypatch, tmp_path, "max(_by_year[int(y)] - _by_year[int(y) - 1], 0.0)", "(_by_year[int(y)] - _by_year[int(y) - 1])",
                     _FULL, "M3", bs=_bs([1000, 1100, 1020, 1040, 1040, 1030]))
    assert r["inv_inc_5y"] == 30                                  # 五年淨額 30 ≠ 正增加 120 → Q1 必紅

