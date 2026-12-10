"""P1-FH-S2 R-2 —— 必要模組缺漏 → 整體 N/A；「已評估／應評估」揭露（GPT #1199 c7574516879 Q2；AI2 裁定 2）。

事實（修前，main 4f3ae610 合成實測，作者自跑，未經第二組驗證）：
  `no_ai_overall_verdict` 只讀 profitability／financial_structure 的 `Data_Gap`；存活能力（現金流量表沒回來）與
  償債能力（流動負債缺）早就自帶同型 `Data_Gap` 卻沒人讀 → OCF=0 或 流動負債=0 時，被吃掉的 Fail 項讓評級**升高**
  （BASE：B+→A+）。本批：讀這兩個既有旗標 → 整體 N/A；另加 additive 揭露鍵 `evaluated_n`／`required_n`。
  ⛔ 不動門檻／權重／評級演算法／UI／LINE 文案；必要模組＝`checks` 內 5 模組（operating 不在內）。
"""
from __future__ import annotations

import sys
import types

import pytest

_st = types.ModuleType("streamlit")
_st.cache_data = lambda **kw: (lambda f: f)
_st.secrets = {}
sys.modules.setdefault("streamlit", _st)

import src.services.financial_health_engine as FHE  # noqa: E402
from tests.test_dh_fin_health_cf_s1_missing import BASE  # noqa: E402


def _verdict(**over):
    fd = {**BASE, **over}
    fh = FHE.analyze_financial_health("", "9999", fd)
    return FHE.no_ai_overall_verdict(fd, fh), fh


def test_baseline_unchanged_and_fully_evaluated():
    v, _ = _verdict()
    assert v["grade"] == "B+" and v["fail_items"] == ["100-100-10"]
    assert (v["evaluated_n"], v["required_n"]) == (5, 5)


def test_cash_flow_statement_missing_is_not_rated_instead_of_upgrading():
    """OCF 缺（現金流量表沒回來）：修前 B+→A+（缺項抬升）；修後整體 N/A，不得給等級／換出。"""
    v, fh = _verdict(**{"OCF(千)": 0})
    assert fh["survival_module"].get("Data_Gap")                 # 既有旗標（本批只是開始讀它）
    assert v["grade"] == "N/A" and v["score_pct"] is None
    assert v["grade"] not in ("A+", "A", "B+", "B", "C", "F")
    # 存活能力（Data_Gap）與綜合診斷（盈餘含金量／雙高皆因 OCF 缺而 N/A）皆未評估 → 3／5
    assert (v["evaluated_n"], v["required_n"]) == (3, 5)
    assert "現金流量表" in v["comment"]


def test_solvency_inputs_missing_is_not_rated_instead_of_upgrading():
    v, fh = _verdict(**{"流動負債(千)": 0})
    assert fh["solvency_module"].get("Data_Gap")
    assert v["grade"] == "N/A" and (v["evaluated_n"], v["required_n"]) == (4, 5)


def test_s1_capex_absent_alone_still_rated_not_gated():
    """S1 語意不變：只缺 capex（現金流量表在）→ 該項未評估，但仍有等級。"""
    fd = {k: v for k, v in BASE.items() if k != "資本支出(千)"}
    fh = FHE.analyze_financial_health("", "9999", fd)
    v = FHE.no_ai_overall_verdict(fd, fh)
    assert v["grade"] in ("A+", "A", "B+", "B", "C", "F")
    assert (v["evaluated_n"], v["required_n"]) == (5, 5)


def test_spec_na_is_not_a_gap_finance_and_loss_making_still_rated():
    """規格內的 N/A（金融特許行業負債比、虧損公司盈餘含金量）不是缺漏，不得被誤擋成整體 N/A。"""
    v_fin, _ = _verdict(is_finance=True)
    assert v_fin["grade"] == "B+" and v_fin["evaluated_n"] == 5
    v_loss, _ = _verdict(**{"稅後淨利(千)": -100_000})
    assert v_loss["grade"] in ("A+", "A", "B+", "B", "C", "F")


def test_existing_statement_gates_still_work_and_disclose():
    v_bs, _ = _verdict(**{"總資產(千)": 0, "負債比率(%)": 0, "現金佔總資產(%)": 0})
    v_is, _ = _verdict(**{"營業收入(千)": 0, "毛利率(%)": 0})
    for v in (v_bs, v_is):
        assert v["grade"] == "N/A" and v["required_n"] == 5 and v["evaluated_n"] < 5


def test_disclosure_keys_are_additive_and_on_every_return_path():
    base_keys = {"grade", "grade_color", "headline", "comment", "score_pct", "pass_count", "fail_count",
                 "pass_items", "fail_items", "dna"}
    for over in ({}, {"OCF(千)": 0}, {"總資產(千)": 0}):
        v, _ = _verdict(**over)
        assert base_keys <= set(v) and {"evaluated_n", "required_n"} <= set(v)


@pytest.mark.parametrize("over", [{"OCF(千)": 0}, {"流動負債(千)": 0}])
def test_gated_cases_never_swap_downstream(over):
    """下游（LINE 的 assess_stock）拿到 N/A：不得出現「換出」。（N/A→no_input 標示另見 S2-b0。）"""
    from src.compute.etf import dividend_station as DS
    v, _ = _verdict(**over)
    sa = DS.assess_stock(ticker="2330", name="x", asset_class="stock", mj_grade=v["grade"],
                         mj_score_pct=v["score_pct"], mj_headline=v["headline"],
                         mj_fail_items=v["fail_items"], kd={"label": "KD"}, trend=None)
    assert sa.swap_level == "⚪" and "換出" not in sa.swap_action


# GPT Q15(b)：CF 期間口徑未證時 A/C/B-單季預設「未評估」（見 tests/test_fh_s2_q15_cf_basis.py）。
# 本檔驗的是「口徑已證」前提下公式算術與缺值語意不變 → 以旗標 True 保留原斷言（斷言本身未改）。
import pytest as _pytest_q15  # noqa: E402


@_pytest_q15.fixture(autouse=True)
def _cf_basis_proven_for_formula_tests(monkeypatch):
    import src.services.financial_health_engine as _fhe
    monkeypatch.setattr(_fhe, "FH_CF_PERIOD_BASIS_PROVEN", True)
