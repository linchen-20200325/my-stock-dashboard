"""DG-357-DIV-FIELD 證據測試（tests-only；不改 src、不寫任何假設的 FinMind 官方欄名）。

走真 `fetch_dividend_data`，只 mock 網路層（沿用 test_q3r5_q5r2_fail_not_cached 的 `div` fixture）。
欄位語意（單欄／合計、date 語意、單位）仍 NV，故只釘與官方欄名無關的行為：

* 案例 3 真 0：綠測，真 0 與缺值可區分。
* 案例 4 無任何股利欄卻取任意數值欄冒現金：xfail(strict)，修復待金融 Gate。
* 案例 5 NaN 被 fillna(0) 當成 0 年：xfail(strict)；NaN 年「不入平均」或「整體標異常」
  兩者擇一由 Gate 定，故斷言只寫「≠2.5 且不把 NaN 當 0」。
修復落地後 strict xfail 會轉 XPASS 失敗，提醒移除標記。
"""
from __future__ import annotations

import math

import pytest

from tests.test_q3r5_q5r2_fail_not_cached import A, div  # noqa: F401  (fixture 重用)


def _run(div_fx, rows):
    plan, _yf, _log = div_fx
    plan["finmind"] = {"status": 200, "data": rows}
    return A.fetch_dividend_data("0000")


def test_case3_true_zero_is_zero_and_distinguishable(div):
    """真 0（有現金股利欄且值為 0）→ avg 0.0、逐年明細保留 0.0；與缺值（無明細）不同。

    本測只驗真 0 側；與缺值側的「可區分」須待案例 4 修復後，以其 source／yearly 對照（缺值表示法待 Gate）。
    """
    avg, yearly, src = _run(div, [
        {"date": "2024-07-01", "CashDividend": 0.0},
        {"date": "2025-07-01", "CashDividend": 0.0}])
    assert src == "FinMind"
    assert avg == 0.0
    assert [r["cash"] for r in yearly] == [0.0, 0.0]


@pytest.mark.xfail(strict=True, reason="DG-357-DIV-FIELD：任意數值欄冒現金；修復待金融 Gate。缺值表示法待 Gate；missing≠0 另由 Gate 落實")
def test_case4_no_dividend_column_must_not_be_read_as_cash(div):
    """只有 ParValue=10、無任何股利欄 → 現行取首個數值欄＝10.0（冒現金）。

    只釘「任意數值欄冒現金」本身；缺值如何表示（None／NaN／0.0 加空明細）屬 Gate，不斷言。
    """
    avg, yearly, _src = _run(div, [
        {"date": "2024-07-01", "ParValue": 10.0},
        {"date": "2025-07-01", "ParValue": 10.0}])
    assert avg != 10.0
    assert not any(r.get("cash") == 10.0 for r in (yearly or []))


@pytest.mark.xfail(strict=True, reason="DG-357-DIV-FIELD：缺值冒 0（NaN→fillna(0)）；修復待金融 Gate")
def test_case5_nan_year_must_not_become_zero(div):
    """CashDividend 為 NaN,5 → 現行 NaN 年變 0.0、avg 2.5；期望 ≠2.5 且 NaN 年不被當 0。"""
    avg, yearly, _src = _run(div, [
        {"date": "2024-07-01", "CashDividend": float("nan")},
        {"date": "2025-07-01", "CashDividend": 5.0}])
    assert avg is None or math.isnan(avg) or avg != 2.5
    assert not any(r.get("year") == 2024 and r.get("cash") == 0.0 for r in (yearly or []))
