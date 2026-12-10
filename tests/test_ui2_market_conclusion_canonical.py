"""NUI2-PORT-CONCLUSION-CLAUSES：L3 今日結論句與 Legacy `page_market.regime_clause` 的 parity＋缺值／契約／零接線守衛。
全離線、合成事實；⛔ 不接 UI、⛔ 不改客戶可見字。"""
from __future__ import annotations

import pathlib
import re

import pytest

from shared import market_conclusion as MC
from shared import regime_arbiter as RA
from shared.allocation_decision import REGIME_LABEL
from src.services.ui2 import market_conclusion_canonical as C
from src.services.ui2.real_canonical import (
    RealFeedContractError, RealFeedSnapshot, RegimeFact)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _snap(regime=None, err=""):
    return RealFeedSnapshot.of(None, "OSError", regime, err)


def _legacy_clause(regime_dict, regime_error=""):
    from src.ui.views import page_market as M
    from src.ui.views import page_today as P
    _base = dict(alloc=None, alloc_error="", danger=None, danger_error="", danger_requested=False,
                 regime=regime_dict, regime_error=regime_error)
    _e, _d, _r = P.build_verdict_tiles(**_base)
    return M.regime_clause(_r, regime_dict)


def _d(fact: RegimeFact):
    return {"source": fact.source, "is_loaded": fact.is_loaded, "regime": fact.regime, "light": fact.light,
            "health": None, "exposure_limit_pct": None}


_LOADED_SRC = {"bull": RA.SOURCE_BULL_SCORE, "neutral": RA.SOURCE_NEUTRAL_FALLTHROUGH,
               "caution": RA.SOURCE_DEFENSE_HEALTH, "bear": RA.SOURCE_BEAR_TREND}


@pytest.mark.parametrize("regime", ["bull", "neutral", "caution", "bear"])
def test_loaded_regime_parity_with_legacy(regime):
    f = RegimeFact(regime=regime, light="🟢", source=_LOADED_SRC[regime], is_loaded=True)
    text, missing = C.regime_clause_text(f)
    assert text == _legacy_clause(_d(f)) == REGIME_LABEL[regime] and missing is False


@pytest.mark.parametrize("regime", ["bull", "neutral", "caution", "bear"])
def test_degraded_rule_engine_snapshot_parity_with_legacy_all_labels(regime):
    """D1 MUST-1：Legacy 第 5 種輸出——退回上次鎖定快照（source=macro_state.json:rule_engine）＝「{位階字}（門檻已失準）」，不得寫成現值。"""
    f = RegimeFact(regime=regime, light="🟢", source=RA.SOURCE_FILE_RULE_ENGINE, is_loaded=True)
    text, missing = C.regime_clause_text(f)
    assert text == _legacy_clause(_d(f)) == f"{REGIME_LABEL[regime]}（門檻已失準）"
    assert missing is True                                  # 計入缺值概念：不是這一輪算的現值
    r = C.build_conclusion_sentence(_snap(f))
    assert r.missing_concepts == (MC.CONCEPT_REGIME, MC.CONCEPT_DANGER)
    assert f"市場位階：{text}；" in r.text and text != REGIME_LABEL[regime]


def test_unevaluated_breadth_parity_with_legacy():
    f = RegimeFact(regime="unknown", light="⬜", source=RA.SOURCE_UNEVALUATED_BREADTH, is_loaded=False)
    text, missing = C.regime_clause_text(f)
    assert text == _legacy_clause(_d(f)) == C.CLAUSE_REGIME_BREADTH_UNEVALUATED and missing is True
    assert "可重跑" not in text          # 與 Legacy 同：卡上徽章與原因句矛盾，⛔ 不帶進結論句


def test_unloaded_parity_with_legacy_both_flag_states(monkeypatch):
    f = RegimeFact(regime="unknown", light="⬜", source=RA.SOURCE_UNLOADED, is_loaded=False)
    for pending in (True, False):
        monkeypatch.setattr(RA, "is_not_loaded_pending_breadth", lambda st, _p=pending: _p)
        text, missing = C.regime_clause_text(f)
        assert text == _legacy_clause(_d(f)) and missing is True
        assert text == (C.CLAUSE_REGIME_NOT_LOADED_PENDING_BREADTH if pending else C.CLAUSE_REGIME_NOT_LOADED)


def test_read_failure_vs_cold_parity_and_distinct():
    failed, m1 = C.regime_clause_text(None, "OSError")
    cold, m2 = C.regime_clause_text(None, "")
    assert failed == _legacy_clause(None, "RuntimeError('y')") == C.CLAUSE_REGIME_FETCH_FAILED
    assert cold == _legacy_clause(None, "") == C.CLAUSE_REGIME_NOT_LOADED
    assert failed != cold and m1 and m2                       # 「讀壞了」≠「未評估」


@pytest.mark.parametrize("fact", [
    RegimeFact("bull", "🟢", "no-such-source", True),                              # 未知 source
    RegimeFact("unknown", "⬜", RA.SOURCE_BULL_SCORE, True),                       # loaded 卻 unknown
    RegimeFact("bull", "🟢", RA.SOURCE_UNLOADED, True),                            # loaded 卻 unloaded source
    RegimeFact("unknown", "⬜", RA.SOURCE_BULL_SCORE, False),                      # not loaded 卻已載入分支
])
def test_contract_violation_fails_loud_not_silently_mapped(fact):
    with pytest.raises(RealFeedContractError):
        C.regime_clause_text(fact)


def test_sentence_is_l0_build_market_conclusion_with_regime_and_missing_danger():
    f = RegimeFact(regime="bear", light="🔴", source=RA.SOURCE_BEAR_TREND, is_loaded=True)
    r = C.build_conclusion_sentence(_snap(f))
    assert r.text == MC.build_market_conclusion(regime_text="空頭", danger_text=None)
    assert r.text == ("市場位階：空頭；台股趨勢：尚未定義；國際趨勢：尚未定義；"
                      f"指標危險度：{MC.MISSING_TEXT}；風險上限：{MC.RISK_CAP_CLAUSE_TEXT}。")
    assert r.missing_concepts == (MC.CONCEPT_DANGER,)           # 位階有值；危險度恆缺（L3 尚無 canonical 事實）
    assert r.danger_text is None


@pytest.mark.parametrize("kw,expect_regime_missing", [
    (dict(regime=None, err="OSError"), True),
    (dict(regime=RegimeFact("unknown", "⬜", RA.SOURCE_UNEVALUATED_BREADTH, False)), True),
    (dict(regime=RegimeFact("unknown", "⬜", RA.SOURCE_UNLOADED, False)), True),
])
def test_missing_regime_is_stated_in_sentence_and_flagged_never_neutral(kw, expect_regime_missing):
    r = C.build_conclusion_sentence(_snap(**kw))
    assert r.regime_text.startswith("尚未評估") and r.regime_text in r.text
    assert r.missing_concepts == (MC.CONCEPT_REGIME, MC.CONCEPT_DANGER)
    for w in ("中性", "正常", "震盪", "安全", "多頭", "空頭"):
        assert w not in r.regime_text
    for w in MC.FORBIDDEN_CONNECTORS:                        # DEC-081 Q2-1：⛔ 但／因此…
        assert w not in r.text


def test_every_state_sentence_has_five_clauses_in_order():
    facts = [None, RegimeFact("bull", "🟢", RA.SOURCE_FILE_RULE_ENGINE, True), RegimeFact("unknown", "⬜", RA.SOURCE_UNLOADED, False),
             RegimeFact("unknown", "⬜", RA.SOURCE_UNEVALUATED_BREADTH, False),
             RegimeFact("neutral", "🟡", RA.SOURCE_NEUTRAL_FALLTHROUGH, True)]
    for f in facts:
        t = C.build_conclusion_sentence(_snap(f, "" if f else "OSError")).text
        assert t.endswith("。") and t.count("；") == 4
        assert re.findall(r"(市場位階|台股趨勢|國際趨勢|指標危險度|風險上限)：", t) == list(MC.CONCEPT_ORDER)


def test_not_wired_zero_callers_and_ui_conclusion_still_not_provided():
    callers = []
    for base in ("src", "shared", "scripts", "app_ui2.py"):
        p = ROOT / base
        files = [p] if p.is_file() else list(p.rglob("*.py"))
        for fp in files:
            if fp.name == "market_conclusion_canonical.py":
                continue
            if "market_conclusion_canonical" in fp.read_text(encoding="utf-8", errors="ignore"):
                callers.append(str(fp.relative_to(ROOT)))
    assert callers == []                                      # 本批只做計算層；接線屬 A1（草稿先行＋Copy Gate）
    from src.services.ui2 import real_canonical as RC
    spec = RC._market(_snap(RegimeFact("bull", "🟢", RA.SOURCE_BULL_SCORE, True)))["conclusion"]
    assert spec["value"] is None and spec["state"] != "ok"    # 仍是 ⬜ 今日結論尚未提供
