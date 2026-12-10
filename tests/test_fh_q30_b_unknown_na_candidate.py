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
    ("history_short", {"b_item_5y": {"status": "insufficient_data", "reason": "insufficient_history", "label": "年份不足（僅2年）", "ratio": None}}, "insufficient_history"),
    ("history_api", {"b_item_5y": {"status": "error", "label": "FinMind status=402", "ratio": None}}, "history_api_failure"),
    ("ok_no_ratio", {"b_item_5y": {"status": "ok", "label": "x"}}, "ok_no_valid_ratio"),
    ("ok_nan_ratio", {"b_item_5y": {"status": "ok", "ratio": float("nan"), "label": "x"}}, "ok_no_valid_ratio"),
    ("ok_bool_ratio", {"b_item_5y": {"status": "ok", "ratio": True, "label": "x"}}, "ok_no_valid_ratio"),
    ("status_weird", {"b_item_5y": {"status": "weird", "label": "x"}}, "status_unrecognized"),
    ("numerator_missing", {"b_item_5y": {"status": "insufficient_data", "reason": "numerator_missing", "label": "（label 只供顯示）"}}, "required_field_missing"),
    ("denominator_zero", {"b_item_5y": {"status": "insufficient_data", "reason": "denominator_zero", "label": "（label 只供顯示）"}}, "invalid_denominator"),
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


def test_all_unknown_is_na(cand):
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


def test_actual_consumer_render_survival_module_with_flag_on_neutral_color_for_na(cand, monkeypatch):
    """實際呼叫 consumer：`_render_survival_module` 吃旗標開的 Rule（含 B_* 加法鍵）不 raise；Status=N/A 畫中性色（非紅）。
    （UI 旗標開後的完整顯示／Copy 仍 NV，屬翻旗標前置；舊 UI `tab_stock.py:1189` 預設紅屬凍結 UI，另列前置條件。）"""
    from unittest.mock import MagicMock
    import src.ui.tabs.stock_grp_sections.section_financial_health as S
    fake = MagicMock()
    fake.columns.side_effect = lambda n: [MagicMock() for _ in range(n)]
    monkeypatch.setattr(S, "st", fake)
    fd = F.analyze_financial_health("", "9", _fd("P", "P", dict(_UNKNOWN[0][1])))
    assert fd["survival_module"]["Rule_100_100_10"]["Status"] == "N/A"
    S._render_survival_module(fd)
    boxes = [str(c.args[0]) for c in fake.markdown.call_args_list if c.args and "100/100/10" in str(c.args[0])]
    assert len(boxes) == 1
    assert f"background:{S.TRAFFIC_NEUTRAL}18" in boxes[0] and f"background:{S.TRAFFIC_RED}18" not in boxes[0]   # N/A＝中性色，不畫紅
    assert "B⚪N/A" in boxes[0]                                                                                  # B 分項勾叉顯示未評估


def test_fetcher_emits_structured_reason_and_engine_uses_it_not_label(monkeypatch):
    """原因碼依 fetcher 結構化 `reason`（NIT-a）：用真 fetcher 輸出對拍；label 改字不影響原因碼。"""
    import src.data.stock.tw_stock_data_fetcher as TW
    from unittest.mock import patch
    from tests.test_xv_m3_s4b_cash_flow_5y_fail_not_cached import _Sess
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)

    def rows(years, ocf=1000, capex=200, div=100):
        out = []
        for y in years:
            d = f"{y}-12-31"
            if ocf is not None:
                out.append({"date": d, "type": "CashFlowsFromOperatingActivities", "origin_name": "營業活動之淨現金流入（流出）", "value": ocf})
            if capex:
                out.append({"date": d, "type": "AcquisitionOfPropertyPlantAndEquipment", "origin_name": "取得不動產、廠房及設備", "value": -capex})
            if div:
                out.append({"date": d, "type": "CashDividendsPaid", "origin_name": "發放現金股利", "value": -div})
            out.append({"date": d, "type": "Dummy", "origin_name": "其他", "value": 1})
        return {"status": 200, "data": out}

    cases = [("S1", rows((2024, 2025)), "insufficient_history"),
             ("S2", rows((2021, 2022, 2023, 2024, 2025), ocf=None), "numerator_missing"),
             ("S3", rows((2021, 2022, 2023, 2024, 2025), capex=0, div=0), "denominator_zero")]
    expect = {"insufficient_history": "insufficient_history", "numerator_missing": "required_field_missing",
              "denominator_zero": "invalid_denominator"}
    for sid, resp, reason in cases:
        TW.fetch_5_years_cash_flow.clear()
        with patch.object(TW, "build_proxy_session", lambda r=resp: _Sess(r)):
            b5 = TW.fetch_5_years_cash_flow(sid, "t")
        assert b5["status"] == "insufficient_data" and b5["reason"] == reason, (sid, b5)
        o = F._b_unknown_override({**b5, "label": "任意改字"})
        assert o[3] == expect[reason]
    TW.fetch_5_years_cash_flow.clear()


def test_same_grade_higher_score_is_capped_reachable(cand, monkeypatch):
    """O1 NIT-b：cap 的『同級比分』分支可達——B 歷史不足＋氣長／收現 Fail：off＝C/40（3 項 Fail），未 cap 的 on＝C/56（2 項 Fail）。"""
    fd = _fd("P", "P", dict(_UNKNOWN[0][1]))
    fd["現金佔總資產(%)"] = 5.0
    fd["應收帳款天數"] = 120.0
    raw_on = F._no_ai_overall_verdict_core(fd, F.analyze_financial_health("", "9", fd))
    assert (raw_on["grade"], raw_on["score_pct"]) == ("C", 56)             # 未 cap：同級較高分
    on, off = _both(fd, monkeypatch)
    assert (off["grade"], off["score_pct"]) == ("C", 40)
    assert (on["grade"], on["score_pct"]) == ("C", 40) and on["b_unknown_cap"] is True   # 同級分數也不得上調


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


_HIGH_SCORE_WORDS = ("印鈔機", "最愛標的", "現金流真實可信", "財務體質堅實", "符合 策略2", "核心標準", "優質企業")


@pytest.mark.parametrize("a,c", [("P", "P"), ("P", "N"), ("N", "P")])
@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_b_unknown_never_uses_high_score_headline_or_cashflow_affirmation(cand, monkeypatch, a, c, name, extra, cause):
    """D1 SHOULD-5（AI2 裁 ii）：旗標開且 B 未知 → 不論是否被 cap，headline／comment 不得有高分模板與現金流肯定句；等級／分數不變。"""
    on, off = _both(_fd(a, c, extra), monkeypatch)
    for w in _HIGH_SCORE_WORDS:
        assert w not in on["headline"] and w not in on["comment"], (a, c, name, w)
    assert _RANK[on["grade"]] <= _RANK[off["grade"]]
    assert on["headline"] == F.B_UNKNOWN_HEADLINE.get(on["grade"], on["headline"])
    assert "100-100-10" in on["unevaluated_items"] or "100-100-10" in on["fail_items"]


def test_uncapped_a_plus_keeps_grade_score_but_neutral_text(cand, monkeypatch):
    """A+/89 照舊（cap 規則不動），但文字不再是『印鈔機／最愛標的』；舊值（旗標關）保持原模板。"""
    fd = _fd("P", "P", {"__drop__": ("資本支出(千)",)})                 # capex 查無 → B 未評估（required_field_missing）
    on, off = _both(fd, monkeypatch)
    assert (on["grade"], off["grade"]) == ("A+", "A+") and on["score_pct"] <= off["score_pct"]
    assert "印鈔機" in off["headline"] and "印鈔機" not in on["headline"]
    assert "現金流真實可信" in off["comment"] and "現金流真實可信" not in on["comment"]
    assert on["headline"] == F.B_UNKNOWN_HEADLINE["A+"] and "100-100-10" in on["unevaluated_items"]


def test_real_fail_items_are_kept_in_text_when_b_unknown(cand, monkeypatch):
    fd = _fd("P", "P", dict(_UNKNOWN[0][1]))
    fd["現金佔總資產(%)"] = 5.0
    on, _ = _both(fd, monkeypatch)
    assert "氣長" in on["comment"] and "未達標" in on["comment"]        # A/C 以外的真實風險不被吃掉


@pytest.mark.parametrize("a,c", list(itertools.product("PFN", "PFN")))
@pytest.mark.parametrize("name,extra,cause", _UNKNOWN, ids=[u[0] for u in _UNKNOWN])
def test_existing_na_grade_text_is_preserved_when_b_unknown(cand, monkeypatch, a, c, name, extra, cause):
    """O1 SHOULD S1：總評 grade=="N/A"（既有不評等）時，新碼不得覆寫 headline／comment，免責句與『不發體質等級』說明須保留＝與旗標關逐字相同。"""
    on, off = _both(_fd(a, c, extra), monkeypatch)
    if on["grade"] == "N/A":
        assert on["headline"] == off["headline"], (a, c, name)
        for core in ("不代表體質好或壞", "不拿 0 頂替", "沒有資料，不是", "不評等"):          # 既有 N/A 免責／說明句：off 有則 on 必須保留
            if core in off["comment"] + off["headline"]:
                assert core in on["comment"] + on["headline"], (a, c, name, core)
        assert "已評估項目表現良好" not in on["headline"]


def test_na_grade_core_text_exists_for_basis_gap(cand, monkeypatch):
    monkeypatch.setattr(F, "FH_CF_PERIOD_BASIS_PROVEN", False)
    fd = _fd("P", "P", {})
    on, off = _both(fd, monkeypatch)
    assert on["grade"] == "N/A" and "不代表體質好或壞" in on["comment"] and on["comment"] == off["comment"]
