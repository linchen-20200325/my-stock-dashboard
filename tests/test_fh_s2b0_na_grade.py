"""P1-FH-S2 S2-b0 —— 財報體檢 grade="N/A"（本輪不評等）不得被個股汰換判成「契約漂移」。

事實（修前，main 4f3ae610 合成實測）：`no_ai_overall_verdict` 在損益表／資產負債表缺漏（P0／P0-B gate）回 `grade="N/A"`；
`dividend_station_service` 原樣傳入 `assess_stock`；`STOCK_HEALTH_GRADES` 不含 "N/A" → `miss_reason=contract_drift`、
文案「財報評等「N/A」不在已知分級內（上游契約漂移,請回報）」。判燈同為 ⚪（不會變 🔴換出），但病因標錯。
本批只修標示：N/A ≡ None（no_input「財報資料不足」）；零新字串；⛔ 不動門檻／判燈／換出規則。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import sys
import types

import pytest

_st = types.ModuleType("streamlit")
_st.cache_data = lambda **kw: (lambda f: f)
_st.secrets = {}
sys.modules.setdefault("streamlit", _st)

import shared.dividend_station_thresholds as T  # noqa: E402
import src.services.financial_health_engine as FHE  # noqa: E402
from src.compute.etf import dividend_station as DS  # noqa: E402
from src.services import dividend_station_service as DSS  # noqa: E402
from tests.test_dh_fin_health_cf_s1_missing import BASE  # noqa: E402

_KD = {"label": "KD 中性"}


def _assess(grade, score=None, **kw):
    return DS.assess_stock(ticker="2330", name="測試", asset_class="stock", mj_grade=grade, mj_score_pct=score,
                           mj_headline="h", mj_fail_items=kw.pop("fails", []), kd=_KD, trend=None)


def test_sentinel_matches_real_engine_output():
    """哨兵字面必須與引擎真實輸出一致（引擎改字面 → 此測試先紅，不讓兩邊靜默漂移）。"""
    fd = {**BASE, "總資產(千)": 0, "負債比率(%)": 0, "現金佔總資產(%)": 0}
    v = FHE.no_ai_overall_verdict(fd, FHE.analyze_financial_health("", "9999", fd))
    assert v["grade"] == T.STOCK_HEALTH_GRADE_UNRATED == "N/A"
    assert v["score_pct"] is None


def test_unrated_is_no_input_not_contract_drift():
    sa = _assess("N/A")
    assert sa.miss_reason == DS.SS.MISS_NO_INPUT
    assert "契約漂移" not in sa.swap_action and "不在已知分級" not in sa.swap_action
    assert sa.swap_action.startswith("⚪ 財報資料不足")
    assert sa.swap_level == "⚪"


def test_unrated_is_identical_to_none():
    a, b = _assess("N/A", 55), _assess(None, None)
    assert (a.swap_level, a.swap_action, a.miss_reason, a.mj_grade, a.mj_score_pct) == \
           (b.swap_level, b.swap_action, b.miss_reason, b.mj_grade, b.mj_score_pct)
    assert a.mj_grade is None and a.mj_score_pct is None


def test_unrated_never_becomes_swap_or_hold():
    sa = _assess("N/A")
    assert "換出" not in sa.swap_action and "續抱" not in sa.swap_action


@pytest.mark.parametrize("bad", ["Z", "n/a", "NA", "N／A", "未知"])
def test_real_contract_drift_still_detected(bad):
    """負控：真正不在分級表的髒值仍是 contract_drift（只認精確字面 "N/A"，不吞其他值）。"""
    sa = _assess(bad)
    assert sa.miss_reason == DS.SS.MISS_CONTRACT_DRIFT
    assert "上游契約漂移" in sa.swap_action


@pytest.mark.parametrize("g", list(T.STOCK_HEALTH_GRADES))
def test_known_grades_unaffected(g):
    sa = _assess(g, 60)
    assert sa.miss_reason != DS.SS.MISS_CONTRACT_DRIFT and sa.miss_reason != DS.SS.MISS_NO_INPUT
    assert sa.mj_grade == g and sa.mj_score_pct == 60
    assert ("換出" in sa.swap_action) == (g in T.STOCK_SWAP_GRADES)


def test_service_row_shows_insufficient_not_na_none():
    """下游列：不再顯示「N/A（None）」，沿用既有「資料不足」。"""
    row = DSS.stock_row_from_assessment(_assess("N/A", None))
    assert row["健檢"] == "⚪"
    assert "N/A（None）" not in str(row) and "資料不足" in str(row)
