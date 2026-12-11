"""FH-B5Y-FETCHER-MISSING-AS-ZERO：5 年現金流量允當比率——科目「缺失」不當「真零」、符號未證不盲 abs、存貨改 Q31 (ii)。

規格出處：P1 金融對拍 oracle v2（22:02／22:03Z，基準 main 70a36a92）＋AI2 裁示（22:03Z）＋GPT Q31＝(ii)（c7581270667 21:45Z）。單位千元、Y1 最舊（2021）。
  Inv+ ＝ Σ_{y=1..5} max(I_y − I_{y−1}, 0)，I_0…I_5＝資產負債表「存貨」6 個年末餘額（5 個年度差）；⛔ 不用 CF 存貨 alias、不 abs、不五年淨額。
  ratio_raw ＝ OCF5 ÷ (CapEx5 ＋ Inv+ ＋ Div5) × 100（未捨入）；ratio＝round(raw,1)；B 判 ratio_raw>100（嚴格）。
  · 「列存在」先於加總；alias 或 fuzzy 命中＝存在；fuzzy 只在 alias 無列時跑（真 0 列不得被 fuzzy 偷換）。
  · OCF 無列→numerator_missing；OCF 有列且 Σ＝0＝真 0→ok、0.0、B Fail；負 OCF（真負）→ok、−100.0、不取 abs。
  · CapEx 無列／部分年份無列→capex_missing；CapEx／股利欄位方向＝流出（負），有正值＝符號未證→capex_sign_unproven／dividend_sign_unproven。
  · 同年同事實：完全相同列或值相同的別名列只計一次；值衝突→duplicate_conflict；僅取 12 月累計列（季 YTD 不計）。
  · 存貨：6 年末表皆在且皆無存貨科目→0（K13a）；缺年末表→inventory_year_missing（K13b）；缺年末餘額→inventory_year_missing（K12）；
    BS 部分年＋CF alias 補→inventory_source_mixed（K15a）；BS 無存貨僅 CF alias→inventory_sign_unproven（K15b）；股利無列→0（K14）。
  · 引擎映射（AI2 裁示）：required_field_missing＝numerator_missing／capex_missing／inventory_year_missing；
    basis_unproven＝inventory_source_mixed／inventory_sign_unproven／capex_sign_unproven／dividend_sign_unproven；status_unrecognized＝duplicate_conflict。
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
_OCF2 = ("OperatingActivities", "營業活動現金流量")                # 另一個 OCF 別名（K17）
_CAPEX = ("AcquisitionOfPropertyPlantAndEquipment", "取得不動產、廠房及設備")
_INV_CF = ("IncreaseDecreaseInInventories", "存貨增加")           # CF 存貨變動 alias：符號未證，不得參與 Inv+
_DIV = ("CashDividendsPaid", "發放現金股利")
_BAL = ("Inventories", "存貨")                                    # BS 存貨餘額


def _cf(ocf=None, capex=None, div=None, *, cf_inv=None, years=_YEARS, extra=()):
    """CF 回應。各科目＝逐年值 list（長度＝len(years)）；None＝無列。extra：額外列 (年, 月-日, (type, origin), 值)。"""
    out = []
    for key, vals in ((_OCF, ocf), (_CAPEX, capex), (_DIV, div), (_INV_CF, cf_inv)):
        if vals is None:
            continue
        for y, v in zip(years, vals):
            if v is not None:
                out.append({"date": f"{y}-12-31", "type": key[0], "origin_name": key[1], "value": v})
    for y, md, key, v in extra:
        out.append({"date": f"{y}-{md}", "type": key[0], "origin_name": key[1], "value": v})
    return {"status": 200, "data": out}


def _bs(bal=None, *, no_table=(), quarterly=False, truncated=(), unbalanced=()):
    """BS 回應：2020..2025 各年末有表（資產＝負債＋權益勾稽成立）；bal＝6 個年末存貨餘額（None＝該年無存貨列；整個 None＝皆無）；
    no_table＝整表缺的年末；truncated＝缺負債／權益列（截斷）的年末；unbalanced＝勾稽不平的年末。"""
    out = []
    for i, y in enumerate(range(2020, 2026)):
        if y in no_table:
            continue
        out.append({"date": f"{y}-12-31", "type": "TotalAssets", "origin_name": "資產總額", "value": 1000.0})
        if y not in truncated:
            out.append({"date": f"{y}-12-31", "type": "Liabilities", "origin_name": "負債總額", "value": 400.0})
            out.append({"date": f"{y}-12-31", "type": "Equity", "origin_name": "權益總額", "value": 650.0 if y in unbalanced else 600.0})
        if quarterly:
            out.append({"date": f"{y}-06-30", "type": _BAL[0], "origin_name": _BAL[1], "value": 999999.0})
        if bal is not None and bal[i] is not None:
            out.append({"date": f"{y}-12-31", "type": _BAL[0], "origin_name": _BAL[1], "value": bal[i]})
    return {"status": 200, "data": out}


class _Sess:
    """依 dataset 回應：CF → cf；BalanceSheet → bs（Exception 實例＝拋例外）。"""

    def __init__(self, cf, bs):
        self.cf, self.bs, self.calls = cf, bs, []

    def get(self, *a, **k):
        ds = (k.get("params") or {}).get("dataset")
        self.calls.append(ds)
        it = self.cf if ds == "TaiwanStockCashFlowsStatement" else self.bs
        if isinstance(it, BaseException):
            raise it
        r = MagicMock()
        r.json.return_value = it
        return r


@pytest.fixture
def _proof(monkeypatch):
    """模擬「適用性有證」（現無合法來源，正式碼恆 False）。"""
    monkeypatch.setattr(TW, "_inventory_not_applicable_proof", lambda code: True)


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", True)       # 本檔測候選路徑；旗標關（預設）見 test_flag_off_*
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", True)  # Q31 只在 Q30 旗標也開時生效（P1 S2）
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


def _run(cf, sid, bs=None):
    sess = _Sess(cf, bs if bs is not None else _bs(None))
    with patch.object(TW, "build_proxy_session", lambda: sess):
        r = TW.fetch_5_years_cash_flow(sid, "t")
    r["__calls__"] = list(sess.calls)
    return r


def _assert_contract(r):
    if r["status"] == "ok":
        assert r["ratio"] == round(r["ratio_raw"], 1)
        assert abs(r["denom_5y"] - (r["capex_5y"] + r["inv_inc_5y"] + r["div_5y"])) <= 1
    else:
        assert r["ratio"] is None and "ratio_raw" not in r and "%" not in r["label"]


def _b(r, flag: bool):
    """把 fetcher 結果餵給引擎（A／C 設 Pass，rule 只由 B 決定）；flag＝Q30 候選旗標。回 (B_Status, 原因碼, rule Status)。"""
    fd = _fd("P", "P", {"b_item_5y": r, "現金股利(千)": 0})
    rule = F._no_ai_survival(fd, _b_unknown_na=flag)["Survival_Module"]["Rule_100_100_10"]
    return (rule.get("B_Status"), rule.get("B_Unknown_Cause"), rule["Status"])


_B50 = [100, 110, 120, 130, 140, 150]                 # Inv+ 50
_B100 = [100, 120, 140, 160, 180, 200]                # Inv+ 100
_B2000 = [1000, 1400, 1800, 2200, 2600, 3000]         # Inv+ 2000
_BGPT = [1000, 1100, 1020, 1040, 1040, 1030]          # +100,−80,+20,0,−10 → Inv+ 120（淨額 30、abs 210 皆錯）
_BDOWN = [1000, 900, 800, 700, 600, 500]              # 五年全減 → Inv+ 0（真 0）

# (id, CF 回應, BS 回應, status, reason, ratio, raw, off(Status), on(B_Status, 原因碼, rule Status))
_OK_P, _OK_F = ("Pass", "", "Pass"), ("Fail", "", "Fail")
_NA = lambda cause: ("N/A", cause, "N/A")   # noqa: E731
_CASES = [
    ("K1", _cf([200, 220, 240, 260, 280], [-50, -60, -70, -80, -90], [-40] * 5), _bs(_B50), "ok", None, 200.0, 200.0, "Pass", _OK_P),
    ("K2", _cf([100] * 5, [-80] * 5, [-20] * 5), _bs(_B100), "ok", None, 83.3, 500 / 600 * 100, "Fail", _OK_F),
    ("K3", _cf([120] * 5, [-60] * 5, [-40] * 5), _bs(_B100), "ok", None, 100.0, 100.0, "Fail", _OK_F),                 # 嚴格 >100
    ("K4", _cf([2001, 2001, 2001, 2001, 2000], [-1200] * 5, [-400] * 5), _bs(_B2000), "ok", None, 100.0, 100.04, "Pass", _OK_P),
    ("K5", _cf([1999, 1999, 1999, 1999, 2000], [-1200] * 5, [-400] * 5), _bs(_B2000), "ok", None, 100.0, 99.96, "Fail", _OK_F),
    ("K6", _cf(None, [-70] * 5, [-40] * 5), _bs(_B50), "insufficient_data", "numerator_missing", None, None, "Fail", _NA("required_field_missing")),
    ("K7", _cf([0] * 5, [-70] * 5, [-40] * 5), _bs(_B50), "ok", None, 0.0, 0.0, "Fail", _OK_F),                         # OCF 真 0
    ("K8", _cf([240] * 5, None, [-40] * 5), _bs(_B50), "insufficient_data", "capex_missing", None, None, "Fail", _NA("required_field_missing")),
    ("K9", _cf([240] * 5, [0] * 5, [-40] * 5), _bs(_B50), "ok", None, 480.0, 480.0, "Pass", _OK_P),                     # CapEx 真 0
    ("K10", _cf([120] * 5, [-60] * 5, [-40] * 5), _bs(_BGPT), "ok", None, 96.8, 600 / 620 * 100, "Fail", _OK_F),         # 淨額錯值會翻成 113.2 Pass
    ("K11", _cf([140] * 5, [-60] * 5, [-40] * 5), _bs(_BDOWN), "ok", None, 140.0, 140.0, "Pass", _OK_P),                 # 五年全減＝真 0
    ("K12", _cf([200] * 5, [-60] * 5, [-40] * 5), _bs([1000, 1100, 1200, None, 1400, 1500]), "insufficient_data", "inventory_year_missing", None, None, "Fail", _NA("required_field_missing")),
    ("K13a", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None), "insufficient_data", "inventory_applicability_unproven", None, None, "Fail", _NA("basis_unproven")),   # 六表齊、無存貨列，適用性無證→N/A（GPT 23:44Z）
    ("K13b", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None, no_table=(2023,)), "insufficient_data", "inventory_year_missing", None, None, "Fail", _NA("required_field_missing")),
    ("K14", _cf([240] * 5, [-70] * 5, None), _bs(_B50), "ok", None, 300.0, 300.0, "Pass", _OK_P),                        # 股利無列＝0
    ("K15a", _cf([240] * 5, [-70] * 5, [-40] * 5, cf_inv=[None, None, None, -10, -10]), _bs([100, 110, 120, 130, None, None]),
     "insufficient_data", "inventory_source_mixed", None, None, "Fail", _NA("basis_unproven")),
    ("K15b", _cf([240] * 5, [-70] * 5, [-40] * 5, cf_inv=[-10] * 5), _bs(None), "insufficient_data", "inventory_sign_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("K16", _cf([-120] * 5, [-60] * 5, [-40] * 5), _bs(_B100), "ok", None, -100.0, -100.0, "Fail", _OK_F),               # OCF 真負，不取 abs
    ("K17a", _cf([110] * 5, [-60] * 5, [-40] * 5, extra=[(2021, "12-31", _OCF2, 110)]), _bs(_B100), "ok", None, 91.7, 550 / 600 * 100, "Fail", _OK_F),
    ("K17b", _cf([110] * 5, [-60] * 5, [-40] * 5, extra=[(2021, "12-31", _OCF2, 90)]), _bs(_B100), "insufficient_data", "duplicate_conflict", None, None, "Fail", _NA("status_unrecognized")),
    ("K18", _cf([110] * 5, [-60] * 5, [-40] * 5, extra=[(2022, m, _OCF, v) for m, v in (("03-31", 50), ("06-30", 80), ("09-30", 100))]
                + [(2023, "12-31", _OCF, 110)]), _bs(_B100), "ok", None, 91.7, 550 / 600 * 100, "Fail", _OK_F),          # 季 YTD 不計、Y3 重抓只計一次
    ("K19a", _cf([120] * 5, [-60, -60, -60, -60, 60], [-40] * 5), _bs(_B100), "insufficient_data", "capex_sign_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("K19b", _cf([120] * 5, [60] * 5, [-40] * 5), _bs(_B100), "insufficient_data", "capex_sign_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("K20a", _cf([120] * 5, [-60] * 5, [-40, -40, -40, 40, 40]), _bs(_B100), "insufficient_data", "dividend_sign_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("K13d_truncated", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None, truncated=(2022,)), "insufficient_data", "inventory_coverage_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("K13d_unbalanced", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None, unbalanced=(2024,)), "insufficient_data", "inventory_coverage_unproven", None, None, "Fail", _NA("basis_unproven")),
]
_PROVEN = [   # 適用性＋完整覆蓋皆有證（_proof fixture）
    ("K13c", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None), "ok", None, 218.2, 1200 / 550 * 100, "Pass", _OK_P),
    ("K13d_truncated_even_with_proof", _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(None, truncated=(2022,)), "insufficient_data", "inventory_coverage_unproven", None, None, "Fail", _NA("basis_unproven")),
    ("E2", _cf([240] * 5, [0] * 5, None), _bs(None), "insufficient_data", "denominator_zero", None, None, "Fail", _NA("invalid_denominator")),
]


@pytest.mark.parametrize("cid,cf,bs,status,reason,ratio,raw,b_off,b_on", _CASES, ids=[c[0] for c in _CASES])
def test_oracle_v2_cases(cid, cf, bs, status, reason, ratio, raw, b_off, b_on):
    r = _run(cf, f"O{cid}", bs=bs)
    assert r["status"] == status and r.get("reason") == reason, r
    _assert_contract(r)
    if status == "ok":
        assert r["ratio"] == ratio and r["ratio_raw"] == pytest.approx(raw, abs=1e-6)
    assert _b(r, False)[2] == b_off                                  # 旗標關（現行）：只看 Status
    assert _b(r, True) == b_on                                       # 旗標開（Q30 候選）


@pytest.mark.parametrize("cid,cf,bs,status,reason,ratio,raw,b_off,b_on", _PROVEN, ids=[c[0] for c in _PROVEN])
def test_oracle_v2_cases_with_applicability_proof(_proof, cid, cf, bs, status, reason, ratio, raw, b_off, b_on):
    r = _run(cf, f"P{cid}"[:12], bs=bs)
    assert r["status"] == status and r.get("reason") == reason, r
    _assert_contract(r)
    if status == "ok":
        assert r["ratio"] == ratio and r["ratio_raw"] == pytest.approx(raw, abs=1e-6)
        assert r["inv_inc_5y"] == 0 and r["components_state"]["inventory"] == "absent"
    assert _b(r, True) == b_on


def test_k10_inventory_increase_is_positive_deltas_only():
    r = _run(*_CASES[9][1:3], "K10x") if False else _run(_CASES[9][1], "K10x", bs=_CASES[9][2])
    assert r["inv_inc_5y"] == 120 and r["denom_5y"] == 300 + 120 + 200            # 淨額 30／abs 錯值會得 530
    assert r["components_state"]["inventory"] == "present"


def test_e3_only_two_years_is_insufficient_history():
    r = _run(_cf([240] * 2, [-70] * 2, [-40] * 2, years=(2024, 2025)), "E3", bs=_bs(_B50))
    assert r["status"] == "insufficient_data" and r.get("reason") == "insufficient_history"
    _assert_contract(r)


def test_e1_old_cache_without_ratio_raw_precision():
    old = {"status": "ok", "ratio": 100.0, "label": "100.0%（5年實際）"}
    assert _b(old, False)[2] == "Fail" and _b(old, True)[:2] == ("N/A", "precision_insufficient")
    hi = {"status": "ok", "ratio": 100.1, "label": "100.1%（5年實際）"}
    assert _b(hi, False)[2] == "Pass" and _b(hi, True)[2] == "Pass"


def test_k4_k5_same_inputs_within_8k_flip_rule_pass_fail_membership():
    """K4／K5 輸入只差 8 千元：rule 由 Pass→Fail（總評 pass／fail 項成員相反）。"""
    k4, k5 = _CASES[3], _CASES[4]
    r4, r5 = _run(k4[1], "K4y", bs=k4[2]), _run(k5[1], "K5y", bs=k5[2])
    assert (r4["ratio"], r5["ratio"]) == (100.0, 100.0)                          # 顯示值同為 100.0
    assert _b(r4, True)[2] == "Pass" and _b(r5, True)[2] == "Fail"


def test_components_state_distinguishes_absent_zero_present_partial_and_sign():
    r = _run(*[_CASES[0][1]], "S1", bs=_CASES[0][2])
    assert r["components_state"] == {"ocf": "present", "capex": "present", "inventory": "present", "dividend": "present"}
    r = _run(_cf([240] * 5, [0] * 5, [-40] * 5), "S2", bs=_bs(_B50))
    assert r["components_state"]["capex"] == "present_zero"
    r = _run(_cf([240] * 5, [-70] * 5, [-40] * 5), "S3", bs=_bs(None))
    assert r["components_state"]["inventory"] == "applicability_unproven"
    r = _run(_cf([240] * 5, None, [-40] * 5), "S4", bs=_bs(_B50))
    assert r["components_state"]["capex"] == "absent"
    r = _run(_cf([240] * 5, [-70] * 5, [-40] * 5), "S5", bs=_bs([1, 2, 3, 4, 5, None]))
    assert r["components_state"]["inventory"] == "year_missing"


def test_ocf_or_capex_partial_years_are_conservative_insufficient():
    r = _run(_cf([200, 200, 200, None, None][::-1][::-1], [-70] * 5, [-40] * 5), "P1", bs=_bs(_B50))
    assert r["status"] == "insufficient_data" and r["reason"] == "numerator_missing" and r["components_state"]["ocf"] == "partial_years"
    r = _run(_cf([240] * 5, [None, None, None, -100, -100], [-40] * 5), "P2", bs=_bs(_B50))
    assert r["status"] == "insufficient_data" and r["reason"] == "capex_missing" and r["components_state"]["capex"] == "partial_years"


def test_balance_sheet_transient_failure_is_error_not_cached_and_recovers():
    """BS 暫時失敗（402／429／例外）→ 與 CF 路徑一致：status=error、不入 7 天快取；BS 恢復後重抓得 ok。CF 的存貨變動 alias 不得頂替。"""
    cf = _cf([240] * 5, [-70] * 5, [-40] * 5, cf_inv=[500] * 5)
    for bad in ({"status": 402, "data": []}, {"status": 429, "data": []},
                RuntimeError("boom api_key=abcdef0123456789abcdef0123456789")):
        r = _run(cf, "Q5", bs=bad)
        assert r["status"] == "error" and r["ratio"] is None
        assert "abcdef0123456789abcdef0123456789" not in repr(r)
        r2 = _run(_cf([240] * 5, [-70] * 5, [-40] * 5), "Q5", bs=_bs(_B50))      # 恢復：不得吃到前一次失敗
        assert r2["status"] == "ok" and r2["inv_inc_5y"] == 50, r2
        TW.fetch_5_years_cash_flow.clear()


def test_balance_sheet_http200_empty_is_deterministic_year_missing():
    r = _run(_cf([240] * 5, [-70] * 5, [-40] * 5), "Q5e", bs={"status": 200, "data": []})
    assert r["status"] == "insufficient_data" and r["reason"] == "inventory_year_missing"


def test_no_balance_sheet_request_when_ocf_missing():
    r = _run(_cf(None, [-70] * 5, [-40] * 5), "Q9", bs=_bs(_B50))
    assert r["reason"] == "numerator_missing" and r["__calls__"] == ["TaiwanStockCashFlowsStatement"]


def test_customer_visible_labels_have_no_internal_words():
    bad = ("Q31", "FinMind", "盲", "abs", "oracle", "reason", "alias", "BalanceSheet")
    for c in _CASES:
        r = _run(c[1], f"L{c[0]}", bs=c[2])
        TW.fetch_5_years_cash_flow.clear()
        assert not any(w in r["label"] for w in bad), (c[0], r["label"])


def test_negative_balance_sign_unproven():
    r = _run(_cf([240] * 5, [-70] * 5, [-40] * 5), "Q4", bs=_bs([100, 110, -120, 130, 140, 150]))
    assert r["status"] == "insufficient_data" and r["reason"] == "inventory_sign_unproven"


def test_bs_duplicate_aliases_same_value_counted_once_and_quarterly_ignored():
    bs = _bs(_B50, quarterly=True)
    for i, y in enumerate(range(2020, 2026)):
        bs["data"].append({"date": f"{y}-12-31", "type": "InventoriesNet", "origin_name": "存貨淨額", "value": _B50[i]})
    r = _run(_CASES[0][1], "Q7", bs=bs)
    assert r["status"] == "ok" and r["inv_inc_5y"] == 50


def test_balance_sheet_requested_once_per_fetch_after_cash_flow():
    r = _run(_CASES[0][1], "Q8", bs=_bs(_B50))
    assert r["__calls__"] == ["TaiwanStockCashFlowsStatement", "TaiwanStockBalanceSheet"]


def test_fuzzy_never_replaces_a_real_zero_row():
    """OCF alias 有列且 Σ＝0 時，另一個『營業活動』字樣的列不得被 fuzzy 拿來偷換（K9 對應 CapEx 側同理）。"""
    other = ("OtherOperatingActivitiesX", "其他營業活動")
    r = _run(_cf([100, -100, 100, -100, 0], [-70] * 5, [-40] * 5, extra=[(2021, "12-31", other, 999)]), "F1", bs=_bs(_B50))
    assert r["status"] == "ok" and r["ratio_raw"] == 0.0
    r = _run(_cf([240] * 5, [0] * 5, [-40] * 5, extra=[(2021, "12-31", ("PlantEquipmentOther", "其他設備支出"), -999)]), "F2", bs=_bs(_B50))
    assert r["status"] == "ok" and r["capex_5y"] == 0 and r["ratio_raw"] == pytest.approx(480.0)


def test_fuzzy_still_used_when_alias_has_no_row():
    fz = ("NetCashFromOperatingActivitiesZ", "來自營業活動之現金流")
    cf = _cf(None, [-70] * 5, [-40] * 5, extra=[(y, "12-31", fz, 240) for y in _YEARS])
    r = _run(cf, "F3", bs=_bs(_B50))
    assert r["status"] == "ok" and r["components_state"]["ocf"] == "present"


# ── 突變（舊／天真寫法必紅；以原始碼替換後在樁環境重跑）──────────────────────────────────────
def _run_mutated(monkeypatch, tmp_path, old, new, cf, sid, bs=None, flag=True, proof=False):
    import importlib.util
    import pathlib
    import sys
    src = pathlib.Path(TW.__file__).read_text(encoding="utf-8")
    assert src.count(old) >= 1, old
    head, sep, tail = src.rpartition(old)                      # 只突變最後一處＝候選（q31）本體；前面的相同片段屬 main 逐位元組不變的舊本體
    p = tmp_path / "tw_mut.py"
    p.write_text(head + new + tail, encoding="utf-8")
    name = "src.data.stock._tw_mut_" + sid.lower()
    spec_ = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec_)
    sys.modules[name] = mod
    try:
        spec_.loader.exec_module(mod)
        monkeypatch.setattr(mod._cash_flow_5y_fail_cooldown, "seconds", 0.0)
        monkeypatch.setattr(mod, "FH_B5Y_Q31_CANDIDATE", flag)
        if proof:
            monkeypatch.setattr(mod, "_inventory_not_applicable_proof", lambda code: True)
        mod.fetch_5_years_cash_flow.clear()
        sess = _Sess(cf, bs if bs is not None else _bs(None))
        with patch.object(mod, "build_proxy_session", lambda: sess):
            return mod.fetch_5_years_cash_flow(sid, "t")
    finally:
        sys.modules.pop(name, None)


def _case(cid):
    return next(c for c in _CASES if c[0] == cid)


@pytest.mark.parametrize("tag,old,new,cid,check", [
    ("m1_net_instead_of_per_year_max", "max(_by_year[int(y)] - _by_year[int(y) - 1], 0.0)", "(_by_year[int(y)] - _by_year[int(y) - 1])", "K10",
     lambda r: r["inv_inc_5y"] == 30),
    ("m5_capex_absent_goes_ok", "if (_st_cx == 'absent' and not (_st_inv == 'absent' and _st_div == 'absent')) or _cx_part:", "if False:", "K8",
     lambda r: r["status"] == "ok" and r["ratio_raw"] == pytest.approx(480.0)),
    ("m6_ocf_real_zero_as_missing", "if _st_ocf == 'absent' or _ocf_part:", "if _st_ocf == 'absent' or _ocf_part or ocf_5y == 0:", "K7",
     lambda r: r["status"] == "insufficient_data"),
    ("m9_ocf_abs", "_tot = float(_vals.sum())", "_tot = float(_vals.abs().sum())", "K16",
     lambda r: r.get("ratio_raw") == pytest.approx(100.0)),
    ("m10_no_dedupe", "_vals = _g.first()", "_vals = _sub[\"value\"]", "K17a",
     lambda r: r.get("ratio_raw") == pytest.approx(110.0)),
    ("m11_quarterly_rows_summed", 'df = df[df["date"].dt.month == 12].copy()', "df = df.copy()", "K18",
     lambda r: r.get("ratio_raw") != pytest.approx(550 / 600 * 100)),
    ("m12_fuzzy_steals_real_zero_capex", "if _st_cx == 'absent':\n            _kw = [", "if _st_cx in ('absent', 'present_zero'):\n            _kw = [", None,
     lambda r: r["capex_5y"] != 0),
    ("m13_blind_abs_capex", "_cx_sign_bad = _st_cx != 'absent' and _fl_cx[\"pos\"]", "_cx_sign_bad = False", "K19a",
     lambda r: r["status"] == "ok" and r["ratio_raw"] == pytest.approx(125.0)),
    ("m14_missing_table_as_zero", 'if any(y not in _tables for y in _need):               # 某年末資產負債表整表缺 → 不可判定（不得當 0）\n            return "year_missing", 0.0',
     "if False:\n            return \"year_missing\", 0.0", "K13b",
     lambda r: r["status"] == "ok" and r["ratio"] == 218.2),
])
def test_mutation_turns_naive_behavior_red(monkeypatch, tmp_path, tag, old, new, cid, check):
    if cid is None:                                                                   # m12：K9 風格＋另有『設備』字樣列
        cf = _cf([240] * 5, [0] * 5, [-40] * 5, extra=[(2021, "12-31", ("PlantEquipmentOther", "其他設備支出"), -999)])
        bs = _bs(_B50)
    else:
        _c = _case(cid)
        cf, bs = _c[1], _c[2]
    r = _run_mutated(monkeypatch, tmp_path, old, new, cf, f"mut{tag}"[:20], bs=bs, proof=(cid == "K13b"))
    assert check(r), (tag, r)                       # 突變後出現天真結果 ⇒ 對應 oracle 案（正常程式碼下）斷言的是相反結果


def test_engine_reason_mapping_new_codes():
    for code, cause in (("capex_missing", "required_field_missing"), ("inventory_year_missing", "required_field_missing"),
                        ("inventory_source_mixed", "basis_unproven"), ("inventory_sign_unproven", "basis_unproven"),
                        ("capex_sign_unproven", "basis_unproven"), ("dividend_sign_unproven", "basis_unproven"),
                        ("inventory_coverage_unproven", "basis_unproven"), ("inventory_applicability_unproven", "basis_unproven"),
                        ("duplicate_conflict", "status_unrecognized")):
        r = {"status": "insufficient_data", "reason": code, "label": "x", "ratio": None}
        assert _b(r, True)[:2] == ("N/A", cause), code


# ── 旗標關（預設、現行正式行為）：對 main 逐位元組相同、不發資產負債表請求（G1 MUST1／P1 S2）────────────────
def _main_module(tmp_path, monkeypatch):
    """用還原鏈把現行原始碼還原成 main 基底（06cf7cbe）後載入，作差分對照。"""
    import importlib.util
    import pathlib
    import sys
    from tests.test_fh_b5y_revert_chain import fh_b5y_revert_for
    rel = "src/data/stock/tw_stock_data_fetcher.py"
    code = fh_b5y_revert_for(rel, pathlib.Path(TW.__file__).read_text(encoding="utf-8"))
    p = tmp_path / "tw_main.py"
    p.write_text(code, encoding="utf-8")
    name = "src.data.stock._tw_main_base"
    spec_ = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec_)
    sys.modules[name] = mod
    spec_.loader.exec_module(mod)
    monkeypatch.setattr(mod._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    return mod, name


def _strip(r):
    return {k: v for k, v in r.items() if k not in ("fetched_at", "__calls__")}


_NCI = ("CashDividendsPaidToNCI", "發放現金股利予非控制權益")
_OFF_CASES = [c[0] for c in _CASES] + ["D_capex_absent_5000", "D_cf_inv_alias_625", "D1_normal_cf_alias", "D1_capex_absent_ok", "D1_nci_row"]


@pytest.mark.parametrize("cid", _OFF_CASES)
def test_flag_off_output_identical_to_main_and_no_balance_sheet_request(monkeypatch, tmp_path, cid):
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", False)
    if cid == "D_capex_absent_5000":                  # main 現況：CapEx 無列＝當 0，分母只剩股利（舊行為；候選旗標開才改 insufficient）
        cf = _cf([240] * 5, None, [-1000] * 5)
        bs = _bs(None)
    elif cid == "D_cf_inv_alias_625":                 # main 現況：CF 存貨變動 alias 取 abs 加總進分母
        cf = _cf([2000] * 5, [-100] * 5, [-100] * 5, cf_inv=[-125] * 5)
        bs = _bs(None)
    elif cid == "D1_normal_cf_alias":                 # D1 例①：正常公司（CF 存貨 alias 現況 abs 加總；不得因 BS 改變）
        cf = _cf([300] * 5, [-100] * 5, [-40] * 5, cf_inv=[-25] * 5)
        bs = _bs(_B100)
    elif cid == "D1_capex_absent_ok":                 # D1 例②：CapEx 無列現況仍 ok（旗標開才改 capex_missing）
        cf = _cf([250] * 5, None, [-50] * 5)
        bs = _bs(_B50)
    elif cid == "D1_nci_row":                         # D1 例③：NCI 股利列與母公司股利同日不同值，現況加總、Pass
        cf = _cf([400] * 5, [-60] * 5, [-40] * 5, extra=[(y, "12-31", _NCI, -10) for y in _YEARS])
        bs = _bs(_B50)
    else:
        c = _case(cid)
        cf, bs = c[1], c[2]
    mod, name = _main_module(tmp_path, monkeypatch)
    try:
        sess = _Sess(cf, bs)
        with patch.object(TW, "build_proxy_session", lambda: sess):
            TW.fetch_5_years_cash_flow.clear()
            new = TW.fetch_5_years_cash_flow(f"OFF{cid}"[:12], "t")
        sess2 = _Sess(cf, bs)
        with patch.object(mod, "build_proxy_session", lambda: sess2):
            mod.fetch_5_years_cash_flow.clear()
            old = mod.fetch_5_years_cash_flow(f"OFF{cid}"[:12], "t")
    finally:
        import sys
        sys.modules.pop(name, None)
    assert _strip(new) == _strip(old), cid
    assert sess.calls == ["TaiwanStockCashFlowsStatement"], sess.calls          # 旗標關不發 BalanceSheet 請求
    assert "components_state" not in new                                        # 旗標關不輸出新欄位


def test_flag_off_differential_examples_are_the_documented_legacy_values(monkeypatch):
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", False)
    sess = _Sess(_cf([240] * 5, None, [-1000] * 5), _bs(None))
    with patch.object(TW, "build_proxy_session", lambda: sess):
        r = TW.fetch_5_years_cash_flow("OFFD1", "t")
    assert r["status"] == "ok" and r["capex_5y"] == 0 and r["div_5y"] == 5000 and r["denom_5y"] == 5000
    TW.fetch_5_years_cash_flow.clear()
    sess = _Sess(_cf([2000] * 5, [-100] * 5, [-100] * 5, cf_inv=[-125] * 5), _bs(None))
    with patch.object(TW, "build_proxy_session", lambda: sess):
        r = TW.fetch_5_years_cash_flow("OFFD2", "t")
    assert r["inv_inc_5y"] == 625


def test_flag_toggle_does_not_share_cache(monkeypatch):
    cf, bs = _cf([240] * 5, [-70] * 5, [-40] * 5), _bs(_B50)
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", False)
    off = _run(cf, "TG", bs=bs)
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", True)
    on = _run(cf, "TG", bs=bs)
    assert "components_state" not in off and "components_state" in on


def test_mutation_bs_transient_failure_cached_as_missing_turns_red(monkeypatch, tmp_path):
    """突變：status≠200 當作 year_missing（確定性）→ 會被 7 天快取；正常碼必拋 _CachedFailure（status=error）。"""
    r = _run_mutated(monkeypatch, tmp_path, 'return "error", 0.0                                # status≠200',
                     'return "year_missing", 0.0                                # status≠200',
                     _cf([240] * 5, [-70] * 5, [-40] * 5), "mutbs402", bs={"status": 402, "data": []})
    assert r["status"] == "insufficient_data"          # 天真結果；正常碼為 error（見 transient_failure 測試）


def test_mutation_flag_ignored_leaks_candidate_into_formal_path_turns_red(monkeypatch, tmp_path):
    """突變：包裝層無視旗標一律走候選 → 旗標關時會發 BalanceSheet 請求並輸出 components_state（flag-off 對拍測試必紅）。"""
    r = _run_mutated(monkeypatch, tmp_path, "_q31 = bool(FH_B5Y_Q31_CANDIDATE and _q30_flag_on())", "_q31 = True",
                     _CASES[0][1], "mutflag", bs=_CASES[0][2], flag=False)
    assert "components_state" in r                      # 旗標關仍出現候選欄位＝洩漏


def test_nci_dividend_row_is_a_separate_fact_not_duplicate_conflict_and_is_summed():
    """D1 SHOULD-1：NCI 股利列與母公司股利同日不同值不判 duplicate_conflict；沿舊口徑加總計入 Div5（含 NCI 與否 P1 記 NV，不改口徑）。"""
    cf = _cf([400] * 5, [-60] * 5, [-40] * 5, extra=[(y, "12-31", _NCI, -10) for y in _YEARS])
    r = _run(cf, "NCI1", bs=_bs(_B50))
    assert r["status"] == "ok" and r["div_5y"] == 250 and r["ratio_raw"] == pytest.approx(2000 / (300 + 50 + 250) * 100)
    # 同一事實（母公司別名）值衝突仍判 duplicate_conflict
    cf2 = _cf([400] * 5, [-60] * 5, [-40] * 5, extra=[(2021, "12-31", ("DividendsPaid", "支付現金股利"), -99)])
    r2 = _run(cf2, "NCI2", bs=_bs(_B50))
    assert r2["status"] == "insufficient_data" and r2["reason"] == "duplicate_conflict"


def test_mutation_six_tables_without_inventory_auto_zero_turns_red(monkeypatch, tmp_path):
    """突變：無存貨列＋六表齊就自動判真 0（無視適用性證據）→ K13a 會變 ok（GPT 23:44Z 不得）。"""
    r = _run_mutated(monkeypatch, tmp_path, '("absent" if _inventory_not_applicable_proof(stock_code) else "applicability_unproven")',
                     '"absent"', _case("K13a")[1], "mutk13a", bs=_case("K13a")[2])
    assert r["status"] == "ok"


def test_mutation_coverage_check_ignored_turns_red(monkeypatch, tmp_path):
    """突變：不驗完整覆蓋（截斷表也當完整）→ 即使有適用性證據，截斷報表也會被判真 0。"""
    r = _run_mutated(monkeypatch, tmp_path, "if not all(_bs_year_table_complete(_g) for _, _g in", "if False and not all(_bs_year_table_complete(_g) for _, _g in",
                     _case("K13d_truncated")[1], "mutcov", bs=_case("K13d_truncated")[2], proof=True)
    assert r["status"] == "ok"


# ── 兩旗標錯配（P1 S2）：Q31 只在 Q30 旗標也開時生效；否則 legacy（與 main 逐位同、零 BS 請求、無新欄位）──
@pytest.mark.parametrize("q31,q30", [(True, False), (False, True), (False, False)])
def test_flag_mismatch_falls_back_to_legacy_with_no_balance_sheet_request(monkeypatch, tmp_path, q31, q30):
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", q31)
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", q30)
    cf, bs = _case("K8")[1], _case("K8")[2]            # CapEx 無列：候選＝capex_missing；legacy＝ok（舊行為）
    mod, name = _main_module(tmp_path, monkeypatch)
    try:
        sess = _Sess(cf, bs)
        with patch.object(TW, "build_proxy_session", lambda: sess):
            TW.fetch_5_years_cash_flow.clear()
            new = TW.fetch_5_years_cash_flow("MISM1", "t")
        sess2 = _Sess(cf, bs)
        with patch.object(mod, "build_proxy_session", lambda: sess2):
            mod.fetch_5_years_cash_flow.clear()
            old = mod.fetch_5_years_cash_flow("MISM1", "t")
    finally:
        import sys
        sys.modules.pop(name, None)
    assert _strip(new) == _strip(old) and new["status"] == "ok"
    assert sess.calls == ["TaiwanStockCashFlowsStatement"] and "components_state" not in new


def test_both_flags_on_takes_candidate_path(monkeypatch):
    r = _run(_case("K8")[1], "MISM2", bs=_case("K8")[2])
    assert r["status"] == "insufficient_data" and r["reason"] == "capex_missing"


def test_mutation_q30_gate_removed_leaks_candidate_under_mismatch(monkeypatch, tmp_path):
    """突變：拿掉 Q30 旗標條件 → Q31 開／Q30 關時候選邏輯外洩（錯配假負向）。"""
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", False)
    r = _run_mutated(monkeypatch, tmp_path, "_q31 = bool(FH_B5Y_Q31_CANDIDATE and _q30_flag_on())", "_q31 = bool(FH_B5Y_Q31_CANDIDATE and True)",
                     _case("K8")[1], "mutq30gate", bs=_case("K8")[2])
    assert r["status"] == "insufficient_data"          # 正常碼此情境走 legacy＝ok（見上）


def test_fail_cooldown_key_separates_flag_paths(monkeypatch):
    """G1：旗標關下的失敗冷卻不得沿用到旗標開（反之亦然）。"""
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 600.0)
    bad = {"status": 402, "data": []}
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", False)
    sess = _Sess(bad, _bs(None))
    with patch.object(TW, "build_proxy_session", lambda: sess):
        r_off = TW.fetch_5_years_cash_flow("CD1", "t")
    assert r_off["status"] == "error"
    monkeypatch.setattr(TW, "FH_B5Y_Q31_CANDIDATE", True)                    # Q30 旗標已由 autouse 開
    sess2 = _Sess(_cf([240] * 5, [-70] * 5, [-40] * 5), _bs(_B50))
    with patch.object(TW, "build_proxy_session", lambda: sess2):
        r_on = TW.fetch_5_years_cash_flow("CD1", "t")
    assert r_on["status"] == "ok" and sess2.calls                             # 未被 off 路徑的冷卻擋下


def test_q31_failure_labels_do_not_expose_vendor_or_status():
    for bad in ({"status": 402, "data": []}, {"status": 200, "data": []}):
        r = _run(bad, "LB1")
        assert "FinMind" not in r["label"] and "status" not in r["label"], r
        TW.fetch_5_years_cash_flow.clear()


@pytest.mark.parametrize("exc", [
    RuntimeError("GET https://api.finmindtrade.com/api/v4/data?token=SECRETTOKEN123 failed"),
    ValueError("api.finmindtrade.com 402 Payment Required"),
    KeyError("api.finmindtrade.com"),
    ConnectionError("HTTPSConnectionPool(host='api.finmindtrade.com', port=443)"),
    TimeoutError("finmindtrade read timed out"),
    TypeError("FinMind status 402"),
])
def test_q31_exception_labels_are_fixed_generic_for_any_exception_type(exc):
    """q31 路徑任何例外型別（CF／BS 任一拋出）→ label 為固定通用句，不含廠商主機／狀態碼／token／例外型別。"""
    for cf, bs in ((exc, _bs(_B50)), (_cf([240] * 5, [-70] * 5, [-40] * 5), exc)):
        TW.fetch_5_years_cash_flow.clear()
        r = _run(cf, "EX1", bs=bs)
        lab = r["label"]
        for w in ("finmind", "FinMind", "api.", "402", "status", "SECRET", "token", "Error", "Exception"):
            assert w not in lab, (w, lab)
