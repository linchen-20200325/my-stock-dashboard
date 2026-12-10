"""R-1（GPT Q2，Missing≠0）：股東權益「查無」≠「真 0」。查無 → 依恆等式（總資產−總負債）合法推導；
推導不出 → 長期資金適合率「N/A (欄位缺漏)」，⛔ 不以 0 代入算出假 Fail。真 0 維持原公式。全離線、合成資料；作者自跑。"""
from __future__ import annotations

import pytest

import src.services.financial_health_engine as FHE
from tests.test_dh_fin_health_cf_s1_missing import BASE, _fetch


def _lt(**o):
    fd = {k: v for k, v in {**BASE, **o}.items() if v is not Ellipsis}
    return FHE._no_ai_financial_structure(fd)["Financial_Structure_Module"]["Long_Term_Funding_Ratio"]


@pytest.mark.parametrize("eq", [None, Ellipsis])
def test_absent_equity_derived_from_identity_matches_present_value(eq):
    assert _lt(**{"股東權益(千)": eq}) == _lt()                      # 5.0M−2.1M＝2.9M＝原權益


def test_absent_equity_and_not_derivable_is_unevaluated_not_fail():
    r = _lt(**{"股東權益(千)": None, "總負債(千)": 0})
    assert r == {"Value": FHE.NA_FIELD_ABSENT, "Status": "N/A"}
    r = _lt(**{"股東權益(千)": Ellipsis, "總資產(千)": 0})
    assert r["Status"] == "N/A"


def test_identity_not_used_when_liabilities_exceed_assets():
    assert _lt(**{"股東權益(千)": None, "總負債(千)": 9_000_000})["Status"] == "N/A"


def test_true_zero_equity_keeps_original_formula():
    r = _lt(**{"股東權益(千)": 0})
    assert r["Status"] == "Fail" and r["Value"] == "80.0%"             # 原語意：觀測到 0 → 原公式


def test_normal_equity_unchanged():
    assert _lt()["Status"] == "Pass"


def test_l1_present_equity_unchanged(monkeypatch):
    assert _fetch(monkeypatch)["股東權益(千)"] == 2_900_000


def test_l1_equity_absent_outputs_none_and_engine_derives_from_identity(monkeypatch):
    out = _fetch(monkeypatch, bs_drop=("TotalEquity",))
    assert out["股東權益(千)"] is None                                  # 修前為 0（缺值被壓成 0 → 假 Fail）
    fm = FHE.analyze_financial_health("", "9", out)["financial_structure_module"]["Long_Term_Funding_Ratio"]
    ok = FHE.analyze_financial_health("", "9", _fetch(monkeypatch))["financial_structure_module"]["Long_Term_Funding_Ratio"]
    assert fm == ok and fm["Status"] == "Pass"
