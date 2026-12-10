"""GPT Q30 (i)（c7581270667 17:23Z）候選：B 證據不足 → 一律「未評估 N/A」（旗標 `FH_B_UNKNOWN_NOT_EVALUATED`，預設 False＝現行行為不變）。
矩陣：A／C 各 Pass／Fail／N/A × 各 B 未知路徑；真 B 邊界；舊快取無 ratio_raw；無評級升級；實際 consumer。全離線、合成資料。"""
from __future__ import annotations

import itertools

import pytest

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE

# A（OCF/流動負債）：Pass 150%／Fail 33.3%／N/A（流動負債 0）；C（OCF/(固定+長投)）：Pass 17.6%／Fail 4.8%／N/A（無固定資產＋長投）
_A = {"P": {"流動負債(千)": 200_000}, "F": {"流動負債(千)": 900_000}, "N": {"流動負債(千)": 0}}
_C = {"P": {"固定資產(千)": 1_500_000, "長期投資(千)": 200_000}, "F": {"固定資產(千)": 6_000_000, "長期投資(千)": 0},
      "N": {"固定資產(千)": 0, "長期投資(千)": 0}}
_ST = {"P": "Pass", "F": "Fail", "N": "N/A"}

# B 未知路徑：(名稱, fd 增量, 預期原因碼)
_UNKNOWN = [
    ("history_short", {"b_item_5y": {"status": "insufficient_data", "label": "年份不足（僅2年）", "ratio": None}}, "insufficient_history"),
    ("history_api", {"b_item_5y": {"status": "error", "label": "FinMind status=402", "ratio": None}}, "history_api_failure"),
    ("ok_no_ratio", {"b_item_5y": {"status": "ok", "label": "x"}}, "ok_no_valid_ratio"),
    ("ok_nan_ratio", {"b_item_5y": {"status": "ok", "ratio": float("nan"), "label": "x"}}, "ok_no_valid_ratio"),
    ("ok_bool_ratio", {"b_item_5y": {"status": "ok", "ratio": True, "label": "x"}}, "ok_no_valid_ratio"),
    ("status_weird", {"b_item_5y": {"status": "weird", "label": "x"}}, "status_unrecognized"),
    ("numerator_missing", {"b_item_5y": {"status": "insufficient_data", "label": "分子缺失（FinMind 未提供 OCF 欄位）"}}, "required_field_missing"),
    ("denominator_zero", {"b_item_5y": {"status": "insufficient_data", "label": "分母為零（CapEx+存貨+股利均缺失）"}}, "invalid_denominator"),
    ("old_cache_100_0", {"b_item_5y": {"status": "ok", "ratio": 100.0, "label": "100.0%（5年實際）"}}, "precision_insufficient"),
    ("capex_absent", {"__drop__": ("資本支出(千)",)}, "required_field_missing"),
    ("denom_invalid_1q", {"資本支出(千)": 0, "存貨前期(千)": 400_000, "現金股利(千)": 0}, "invalid_denominator"),
]


def _fd(a, c, extra):
    fd = {**BASE, **_A[a], **_C[c]}
    drop = extra.get("__drop__", ())
    fd.update({k: v for k, v in extra.items() if k != "__drop__"})
    for k in drop:
        fd.pop(k, None)
    return fd


def _rule(fd):
    return F._no_ai_survival(fd)["Survival_Module"]["Rule_100_100_10"]


@pytest.fixture
def cand(monkeypatch):
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", True)


def test_default_flag_is_off_and_output_has_no_candidate_keys():
    assert F.FH_B_UNKNOWN_NOT_EVALUATED is False
    r = _rule(_fd("P", "P", dict(_UNKNOWN[0][1])))
    assert "B_Status" not in r and "B_Unknown_Cause" not in r
    assert r["Status"] == "Fail"                              # 現行：歷史不足顯示 N/A 卻判 Fail（Q30 記錄；候選才改）


@pytest.mark.parametrize("a,c", list(itertools.product("PFN", "PFN")))
@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_unknown_b_matrix_never_pass_keeps_real_a_c_fail(cand, a, c, name, extra, cause):
    r = _rule(_fd(a, c, extra))
    assert r["B_Status"] == "N/A" and r["B_Unknown_Cause"] == cause, (a, c, name, r)
    if "F" in (a, c):
        assert r["Status"] == "Fail"                           # A／C 自身已證 Fail 不被 B 未知吃掉
    else:
        assert r["Status"] == "N/A"                            # 其餘＝整條不得 Pass、也不編負結論
    assert r["Status"] != "Pass"


def test_all_unknown_is_na():
    fd = {k: v for k, v in BASE.items() if k != "OCF(千)"}
    r = _rule(fd)
    assert r["Status"] == "N/A"


def test_basis_unproven_is_a_distinct_cause(cand, monkeypatch):
    monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", False)
    r = _rule(_fd("P", "P", {}))
    assert r["Status"] == "N/A" and r["B_Unknown_Cause"] == "basis_unproven"


def test_five_year_failure_does_not_silently_fall_back_to_1q(cand):
    # BASE 單季估算會得出 1Q 估值（有 capex、存貨）；5 年嘗試失敗時不得改用它
    r_1q = _rule(_fd("P", "P", {}))
    assert "(1Q估)" in r_1q["Cash_Flow_Adequacy"] and r_1q["B_Status"] in ("Pass", "Fail")      # 原契約（未預填）仍可用
    for st in ("error", "insufficient_data", "weird"):
        r = _rule(_fd("P", "P", {"b_item_5y": {"status": st, "label": "x"}}))
        assert "(1Q估)" not in r["Cash_Flow_Adequacy"] and r["B_Status"] == "N/A"
    r = _rule(_fd("P", "P", {"b_item_5y": {"status": "ok", "label": "x"}}))                     # ok 但無有效 ratio
    assert "(1Q估)" not in r["Cash_Flow_Adequacy"] and r["B_Status"] == "N/A"


def test_true_zero_stays_separate_from_missing(cand):
    r0 = _rule(_fd("P", "P", {"資本支出(千)": 0}))            # 真 0＝觀測值（分母＝存貨增＋股利仍 >0）→ 照算
    assert r0["B_Status"] in ("Pass", "Fail") and r0["B_Unknown_Cause"] == ""
    ra = _rule(_fd("P", "P", {"__drop__": ("資本支出(千)",)}))                                   # 查無＝未評估
    assert ra["B_Status"] == "N/A"


@pytest.mark.parametrize("raw,exp", [(99.9, "Fail"), (99.995, "Fail"), (100.0, "Fail"), (100.004, "Pass"), (100.1, "Pass")])
def test_known_b_unchanged_incl_unrounded_boundary(cand, raw, exp):
    r = _rule(_fd("P", "P", {"b_item_5y": {"status": "ok", "ratio": round(raw, 1), "ratio_raw": raw, "label": "x"}}))
    assert r["B_Status"] == exp and r["B_Unknown_Cause"] == "" and r["Status"] == exp


@pytest.mark.parametrize("ratio,exp_b", [(99.9, "Fail"), (100.1, "Pass")])
def test_old_cache_without_raw_still_judges_when_precision_sufficient(cand, ratio, exp_b):
    # 顯示值 99.9 ⇒ raw<99.95＜100；100.1 ⇒ raw≥100.05＞100 → 精度足以判嚴格 >100
    r = _rule(_fd("P", "P", {"b_item_5y": {"status": "ok", "ratio": ratio, "label": "x"}}))
    assert r["B_Status"] == exp_b


def test_no_pass_inflation_when_b_unknown_rule_never_pass(cand, monkeypatch):
    """候選對『整條 Status』不產生任何 Pass：旗標開時，B 未知的組合其 Status ∈ {Fail, N/A}（不給缺證據的正分）。"""
    for a, c in itertools.product("PFN", "PFN"):
        for name, extra, _ in _UNKNOWN:
            assert _rule(_fd(a, c, extra))["Status"] in ("Fail", "N/A"), (a, c, name)


def _grade(fd):
    res = F.analyze_financial_health("", "9", fd)
    return F.no_ai_overall_verdict(fd, res)


def test_actual_consumers_read_status_only_via_known_keys():
    """實際 consumer：僅讀 `Rule_100_100_10["Status"]`（總評 checks）與 UI 區塊；新增 B_* 鍵加法式、只在旗標開時出現。"""
    import pathlib
    root = pathlib.Path(F.__file__).resolve().parents[2]
    for rel in ("src/ui/tabs/stock_grp_sections/section_financial_health.py", "src/ui/tabs/tab_stock.py"):
        t = (root / rel).read_text(encoding="utf-8")
        assert "B_Unknown_Cause" not in t and "B_Status" not in t


_RANK = F._GRADE_RANK


def _both(fd, monkeypatch):
    res_fh = F.analyze_financial_health("", "9", fd)
    on = F.no_ai_overall_verdict(fd, res_fh)
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", False)
    off = F.no_ai_overall_verdict(fd, F.analyze_financial_health("", "9", fd))
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", True)
    return on, off


@pytest.mark.parametrize("a,c", list(itertools.product("PFN", "PFN")))
@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_no_upgrade_on_any_b_unknown_path(cand, monkeypatch, a, c, name, extra, cause):
    """GPT 17:23Z 兩項裁示同時成立：B 未知＝N/A（不 Fail、不 Pass），且總評不得高於旗標關的結果（cap＝min(on, off)）。"""
    on, off = _both(_fd(a, c, extra), monkeypatch)
    r_on, r_off = _RANK[on["grade"]], _RANK[off["grade"]]
    assert r_on <= r_off, (a, c, name, on["grade"], off["grade"])
    if r_on == r_off and on["score_pct"] is not None and off["score_pct"] is not None:
        assert on["score_pct"] <= off["score_pct"], (a, c, name, on["score_pct"], off["score_pct"])


def test_base_history_short_cap_grade_only_text_from_flag_on_state(cand, monkeypatch):
    """AI2 兩護欄：等級／分數＝min(on, off)（B+/70，不是 A+/89）；總評文字由旗標開狀態產生（B 未評估），不沿用 off 的負向句；
    候選文案不入輸出文字，只輸出布林＋原因碼。"""
    fd = _fd("P", "P", dict(_UNKNOWN[0][1]))
    on, off = _both(fd, monkeypatch)
    assert (off["grade"], off["score_pct"]) == ("B+", 70)
    assert (on["grade"], on["score_pct"]) == ("B+", 70)            # 移除一個 Fail 不得升級
    assert on.get("b_unknown_cap") is True
    assert F.B_UNKNOWN_CAP_NOTE not in on["comment"] and F.B_UNKNOWN_CAP_NOTE not in on["headline"]   # G1：候選句不寫入文字欄
    assert "尚需改善" not in on["comment"] and "尚需改善" in off["comment"]       # 不沿用 off 的『100-100-10 尚需改善』假負向句
    assert "100-100-10" not in on["fail_items"] and "100-100-10" in on["unevaluated_items"]
    assert "未評估" in on["comment"] and "100-100-10" in on["comment"]            # 只講『未評估』
    assert "印鈔機" not in on["headline"] and "印鈔機" not in on["comment"]        # 不沿用高分模板


@pytest.mark.parametrize("a,c", list(itertools.product("PFN", "PFN")))
@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_capped_text_never_blames_b_as_failing(cand, monkeypatch, a, c, name, extra, cause):
    on, _off = _both(_fd(a, c, extra), monkeypatch)
    if on.get("b_unknown_cap"):
        assert "100-100-10" not in on["fail_items"] or c == "F" or a == "F"      # B 未知本身不入 fail_items（A/C 真 Fail 例外）
        assert "100-100-10」尚需改善" not in on["comment"]


@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_insight_never_claims_1q_estimate_or_5y_actual_when_b_unknown(cand, name, extra, cause):
    r = _rule(_fd("P", "P", extra))
    assert r["B_Status"] == "N/A"
    assert "單季估算" not in r["Insight"].replace("不以單季估算頂替", "") and "5年實際" not in r["Insight"]
    assert r["Insight"] == F.B_UNKNOWN_INSIGHT[cause]


def test_insight_unchanged_when_flag_off():
    r = _rule(_fd("P", "P", dict(_UNKNOWN[0][1])))
    assert r["Insight"] == "原始數據直接計算（B項單季估算）"      # 現行舊字（Q30 記錄；候選才改）


def test_precision_insufficient_b_val_is_none_and_labels_locked_to_fetcher_source():
    import pathlib
    assert F._b_unknown_override({"status": "ok", "ratio": 100.0, "label": "x"})[0] is None
    src = (pathlib.Path(F.__file__).resolve().parents[1] / "data/stock/tw_stock_data_fetcher.py").read_text(encoding="utf-8")
    for lab in ("年份不足", "分子缺失", "分母為零"):             # 原因碼由 fetcher 標籤推導：標籤改字須同步改這裡（D1 NIT-1）
        assert lab in src


def test_cap_not_applied_when_b_is_known_or_flag_off(cand, monkeypatch):
    fd = _fd("P", "P", {"b_item_5y": {"status": "ok", "ratio": 150.0, "ratio_raw": 150.0, "label": "150%"}})
    on, off = _both(fd, monkeypatch)
    assert {k: v for k, v in on.items() if k != "unevaluated_items"} == off and "b_unknown_cap" not in on
    monkeypatch.setattr(F, "FH_B_UNKNOWN_NOT_EVALUATED", False)
    fd2 = _fd("P", "P", dict(_UNKNOWN[0][1]))
    assert "b_unknown_cap" not in F.no_ai_overall_verdict(fd2, F.analyze_financial_health("", "9", fd2))
