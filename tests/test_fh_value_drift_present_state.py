"""SPEC-CODE-VALUE-DRIFT-AUDIT 現況負控（只釘「現況」、不改評級預設、不越金融 Gate；GPT S9 15:45Z 補驗）。
四類：空 key／ok 無 ratio／真 0 vs 查無／必要歷史不足（B insufficient_data：顯示 N/A 但判 Fail＝現況落差，只記錄不改）。全離線、合成資料。"""
from __future__ import annotations

import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE

_AC_PASS = {**BASE, "流動負債(千)": 200_000, "現金股利(千)": 0}


def _rule(fd):
    return F.analyze_financial_health("", "9", fd)["survival_module"]["Rule_100_100_10"]


def test_empty_fd_and_none_keys_do_not_raise_and_are_not_judged():
    for fd in ({}, {"OCF(千)": None}, {"b_item_5y": None}):
        r = F._no_ai_survival(fd)["Survival_Module"]["Rule_100_100_10"]
        assert r["Status"] == "N/A", fd                        # 全缺 → 整條未評估（不開及格證、不當 0 Fail）


def test_five_year_ok_without_ratio_falls_to_estimate_path_not_fake_pass():
    # 現況：status=ok 但 ratio 缺 → 不採 5 年值，退回 1Q 估算路徑（顯示 "(1Q估)"），不 raise、不顯示「5年實際」
    r = _rule({**_AC_PASS, "b_item_5y": {"status": "ok", "label": "999.0%（5年實際）"}})
    assert "5年實際" not in str(r["Cash_Flow_Adequacy"]) and "(1Q估)" in str(r["Cash_Flow_Adequacy"])


def test_true_zero_vs_missing_capex_and_ocf():
    absent = {k: v for k, v in _AC_PASS.items() if k != "資本支出(千)"}
    r_abs = _rule(absent)
    assert "(1Q估)" not in str(r_abs["Cash_Flow_Adequacy"])     # 查無 → B 未評估（不當 0 灌大成假 Pass）
    r_zero = _rule({**_AC_PASS, "資本支出(千)": 0})
    assert "(1Q估)" in str(r_zero["Cash_Flow_Adequacy"])        # 真 0＝觀測值，照算
    r_ocf0 = _rule({**_AC_PASS, "OCF(千)": 0})
    assert r_ocf0["Status"] == "N/A"                            # OCF 0＝現金流量表沒回來 → 未評估


def test_insufficient_history_shows_na_but_judges_fail_present_state():
    """現況落差（只記錄，不改）：上市未滿 5 年 → 顯示「N/A（…）」，但 B 判 Fail 並拖 100-100-10 成 Fail（A、C 皆 Pass 時）。"""
    r = _rule({**_AC_PASS, "b_item_5y": {"status": "insufficient_data", "label": "上市未滿5年"}})
    assert str(r["Cash_Flow_Adequacy"]).startswith("N/A")
    assert r["Status"] == "Fail"
