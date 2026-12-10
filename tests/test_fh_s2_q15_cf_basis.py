"""GPT Q15(b)（#1199 c7576681276）：CF 期間口徑（YTD／單季）未證 → 100-100-10 的 A／C／B-單季估算「未評估」。
B 的 5 年實際（b_item_5y）為已證獨立路徑，保留。全離線、合成資料；作者自跑，未經第二組驗證。"""
from __future__ import annotations

import pytest

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE


def _surv(**o):
    fd = {k: v for k, v in {**BASE, **o}.items() if v is not Ellipsis}
    return F.analyze_financial_health("", "9", fd)["survival_module"]


def _rule(**o):
    return _surv(**o)["Rule_100_100_10"]


@pytest.fixture
def unproven(monkeypatch):
    monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", False)


def test_default_flag_keeps_current_formal_behaviour():
    """AI2 裁示：Q17 待 GPT 裁示前，預設＝現行正式行為（A/B/C 照算）。"""
    assert F.FH_CF_PERIOD_BASIS_PROVEN is True
    r = _rule()
    assert r["Status"] in ("Pass", "Fail") and r["Cash_Flow_Ratio"].endswith("%")
    assert "Data_Gap" not in _surv()


def test_ocf_present_but_basis_unproven_all_three_unevaluated_never_pass_fail(unproven):
    r = _rule()
    assert r["Cash_Flow_Ratio"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Cash_Flow_Adequacy"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Cash_Reinvestment"] == F.NA_CF_BASIS_UNPROVEN
    assert r["Status"] == "N/A"
    assert "口徑" in r["Insight"]


def test_five_year_actual_path_is_kept(unproven):
    r = _rule(b_item_5y={"status": "ok", "ratio": 150.0, "label": "150.0%（5年實際）"})
    assert r["Cash_Flow_Adequacy"] == "150.0%（5年實際）" and r["Status"] == "Pass"
    assert r["Cash_Flow_Ratio"] == F.NA_CF_BASIS_UNPROVEN
    r = _rule(b_item_5y={"status": "ok", "ratio": 50.0, "label": "50.0%（5年實際）"})
    assert r["Status"] == "Fail"


def test_cf_gap_keeps_its_own_literal_not_basis_literal(unproven):
    r = _rule(**{"OCF(千)": 0})
    assert r["Cash_Flow_Ratio"] == F.NA_NO_CASHFLOW
    assert "Data_Gap" in _surv(**{"OCF(千)": 0})


def test_unproven_basis_never_triggers_swap_even_for_bad_cash_flow(unproven):
    """OCF 極差（單期為負）→ 舊制 Fail 會拖低分；口徑未證時不得因 CF 項觸發 Fail。"""
    r = _rule(**{"OCF(千)": -5_000_000})
    assert r["Status"] == "N/A"


def test_other_survival_checks_still_evaluated(unproven):
    s = _surv()
    assert s["Cash_Ratio"]["Status"] != "N/A" and s["DSO_Speed"]["Status"] != "N/A"


def test_unproven_basis_without_5y_marks_survival_data_gap_and_overall_na(unproven):
    sv = _surv()
    assert sv["Data_Gap"]["missing"] == F.GAP_CASH_FLOW and "口徑" in sv["Data_Gap"]["why"]
    fd = {k: v for k, v in BASE.items()}
    v = F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))
    assert v["grade"] == "N/A" and v["score_pct"] is None
    assert v["evaluated_n"] < v["required_n"]


def test_unproven_basis_with_5y_actual_has_no_gap_and_still_rated(unproven):
    fd = {**BASE, "b_item_5y": {"status": "ok", "ratio": 150.0, "label": "150.0%（5年實際）"}}
    sv = F.analyze_financial_health("", "9", fd)["survival_module"]
    assert "Data_Gap" not in sv
    assert F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))["grade"] != "N/A"


def test_unproven_basis_never_swaps_via_assess_stock(unproven):
    from src.compute.etf import dividend_station as D
    fd = {**BASE, "負債比率(%)": 80, "毛利率(%)": 5, "流動資產(千)": 900_000}
    v = F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))
    sa = D.assess_stock(ticker="2330", name="x", asset_class="stock", mj_grade=v["grade"], mj_score_pct=v["score_pct"],
                        mj_headline=v["headline"], mj_fail_items=v["fail_items"], kd={"label": "KD"}, trend=None)
    assert v["grade"] == "N/A" and "換出" not in sa.swap_action


# ── Q17 補件（AI2 c7579908438）：N/A 揭露文案、live consumer 正負控 ─────────────────────
_ACTION_WORDS = ("買進", "加碼", "續抱", "換股", "換出", "賣出", "減碼", "停損")


def _verdict(**o):
    fd = {k: v for k, v in {**BASE, **o}.items() if v is not Ellipsis}
    return F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))


def test_basis_only_na_disclosure_is_accurate_and_not_an_action(unproven):
    v = _verdict()
    assert v["grade"] == "N/A"
    assert "口徑未證實" in v["headline"] and "只拿到一半" not in v["headline"]
    assert "不代表體質好或壞" in v["comment"] and "不是任何買賣" in v["comment"]
    # 「不是任何買賣、續抱或換股的訊號」是否定句；其餘部分不得出現行動指令
    stripped = v["comment"].replace("不是任何買賣、續抱或換股的訊號", "")
    assert not any(w in stripped for w in _ACTION_WORDS), stripped
    assert not any(w in v["headline"] for w in _ACTION_WORDS)


def test_default_flag_does_not_use_basis_disclosure():
    v = _verdict()
    assert v["grade"] != "N/A" and "口徑未證實" not in v["headline"]


def test_genuine_cf_missing_keeps_half_statement_headline_in_both_flag_states(monkeypatch):
    for flag in (True, False):
        monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", flag)
        v = _verdict(**{"OCF(千)": 0})
        assert v["grade"] == "N/A" and "只拿到一半的財報" in v["headline"]
        assert "不代表體質好或壞" not in v["comment"]


@pytest.mark.parametrize("flag,expect_na", [(True, False), (False, True)])
def test_live_consumer_line_assess_stock_positive_negative_control(flag, expect_na, monkeypatch):
    """LINE（dividend_station_service → assess_stock）：旗標 True＝現行；False＝⚪不判、無換出。"""
    from src.compute.etf import dividend_station as D
    monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", flag)
    v = _verdict()
    sa = D.assess_stock(ticker="2330", name="x", asset_class="stock", mj_grade=v["grade"], mj_score_pct=v["score_pct"],
                        mj_headline=v["headline"], mj_fail_items=v["fail_items"], kd={"label": "KD"}, trend=None)
    assert (v["grade"] == "N/A") is expect_na
    assert (sa.swap_level == "⚪") is expect_na
    assert "換出" not in sa.swap_action


# ── Q17（GPT c7579101837）：N/A 不升級；旗標不接正式 caller ──────────────────────────
_RANK = {"F": 0, "C": 1, "B": 2, "B+": 3, "A": 4, "A+": 5}
_SCENARIOS = [{}, {"負債比率(%)": 80, "毛利率(%)": 5, "流動資產(千)": 900_000}, {"稅後淨利(千)": -100_000},
              {"is_finance": True}, {"資本支出(千)": Ellipsis}]


@pytest.mark.parametrize("o", _SCENARIOS)
def test_unproven_basis_never_upgrades_any_grade(o, monkeypatch):
    fd = {k: v for k, v in {**BASE, **o}.items() if v is not Ellipsis}
    cur = F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))["grade"]
    monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", False)
    new = F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))["grade"]
    assert new == "N/A" or (cur in _RANK and _RANK[new] <= _RANK[cur]), (cur, new)


def test_flag_and_literal_are_not_referenced_by_any_non_test_caller():
    import ast
    from pathlib import Path
    repo = Path(__file__).resolve().parents[1]
    defs = {"src/services/financial_health_engine.py"}
    hits = []
    roots = [repo / d for d in ("src", "shared", "scripts", "mcp_server")] + [repo / "app.py", repo / "app_ui2.py"]
    files = [p for r in roots for p in ([r] if r.is_file() else r.rglob("*.py"))]
    for p in files:
        rel = p.relative_to(repo).as_posix()
        if rel in defs:
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            nm = n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute) else \
                n.name.split(".")[-1] if isinstance(n, ast.alias) else ""
            if nm in ("FH_CF_PERIOD_BASIS_PROVEN", "NA_CF_BASIS_UNPROVEN"):
                hits.append((rel, getattr(n, "lineno", 0)))
    assert not hits, hits


def test_flag_in_engine_is_only_a_module_constant_never_assigned_elsewhere_in_engine():
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "src/services/financial_health_engine.py").read_text(encoding="utf-8")
    assigns = [n for n in ast.walk(ast.parse(src)) if isinstance(n, (ast.Assign, ast.AnnAssign)) and any(
        getattr(t, "id", "") == "FH_CF_PERIOD_BASIS_PROVEN"
        for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))]
    assert len(assigns) == 1 and assigns[0].value.value is True
