"""📊 大盤 Topic Lens 候選 v0（`src/services/ui2/market_lens.py`）——隔離驗證（不接畫面）。

依據：#1199 留言 7392188277 R-3；契約 `docs/vnext/ONEBRAIN_TOPIC_LENS_CONTRACT_V0_2026-12-04.md`。
覆蓋：unloaded／未評估廣度／讀取錯誤／有位階但缺資料日或新鮮度／Level 2 路徑；方向詞、連接詞、安全讀法、
反證不取自 Risk Cap、首屏預算、逐句追溯、零 production caller（隔離）。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from shared import regime_arbiter as RA
from shared.allocation_decision import REGIME_LABEL
from shared.market_conclusion import FORBIDDEN_CONNECTORS
from shared.ui2_contract.text import (
    TEXT_ASOF_MISSING, TEXT_NOT_EVALUATED_DATA_SHORT, TEXT_NOT_LOADED, TEXT_RISK_CAP_UNDETERMINABLE,
    TEXT_STALE_UNKNOWN, TEXT_UNAVAILABLE,
)
from src.services.ui2 import market_lens as ML
from src.services.ui2.market_lens import (
    EV_COUNTER, EV_REGIME, EV_RISK_CAP, LEVEL_0, LEVEL_2, LensEvidence, LensSentence, MarketLens,
    build_market_lens,
)
from src.services.ui2.real_canonical import RealFeedContractError, RealFeedSnapshot, RegimeFact
from tests.test_ui2_guards import check_vm_purity
from tests.test_ui2_p1_human_text import ENGINEERING_VOCAB

ROOT = pathlib.Path(__file__).resolve().parents[1]
LENS_FILE = ROOT / "src" / "services" / "ui2" / "market_lens.py"

_LOADED = {"bull": RA.SOURCE_BULL_SCORE, "neutral": RA.SOURCE_NEUTRAL_FALLTHROUGH,
           "caution": RA.SOURCE_FILE_RULE_ENGINE, "bear": RA.SOURCE_BEAR_TREND}


def _snap(regime: RegimeFact | None, err: str = "") -> RealFeedSnapshot:
    return RealFeedSnapshot.of(None, "OSError", regime, err)


def _fact(regime: str, source: str, loaded: bool) -> RegimeFact:
    return RegimeFact(regime=regime, light="⬜", source=source, is_loaded=loaded)


UNLOADED = _snap(_fact("unknown", RA.SOURCE_UNLOADED, False))
BREADTH = _snap(_fact("unknown", RA.SOURCE_UNEVALUATED_BREADTH, False))
ERROR = _snap(None, "OSError")


def _texts(lens: MarketLens) -> list[str]:
    return [s.text for s in lens.all_sentences()]


def _all_cases() -> list[MarketLens]:
    out = [build_market_lens(s) for s in (UNLOADED, BREADTH, ERROR)]
    for r, src in _LOADED.items():
        snap = _snap(_fact(r, src, True))
        out += [build_market_lens(snap),
                build_market_lens(snap, regime_as_of="2026-12-03"),
                build_market_lens(snap, regime_as_of="2026-12-03", regime_is_stale=True),
                build_market_lens(snap, regime_as_of="2026-12-03", regime_is_stale=False)]
    return out


# ── Level 0：缺資料一律誠實 Level 0（⛔ 冒充 Lens 交付）────────────────────────
@pytest.mark.parametrize("snap,status", [(UNLOADED, TEXT_NOT_LOADED), (BREADTH, TEXT_NOT_EVALUATED_DATA_SHORT),
                                         (ERROR, TEXT_UNAVAILABLE)], ids=["unloaded", "breadth", "error"])
def test_missing_regime_is_level0(snap, status):
    lens = build_market_lens(snap)
    assert lens.level == LEVEL_0 and lens.status_text == status
    assert lens.support == () and lens.counter == () and lens.actions == ()
    assert lens.headline[0].text == f"市場位階：{status}"
    assert not any(w in t for t in _texts(lens) for w in ML.DIRECTION_WORDS)


@pytest.mark.parametrize("regime", sorted(_LOADED))
def test_loaded_regime_without_asof_is_level0_and_hides_direction(regime):
    """有位階、缺資料日（現行契約恆如此）→ Level 0 無法判定；位階值只留證據，⛔ 進句子。"""
    lens = build_market_lens(_snap(_fact(regime, _LOADED[regime], True)))
    assert lens.level == LEVEL_0 and lens.status_text == TEXT_RISK_CAP_UNDETERMINABLE
    assert f"資料日：{TEXT_ASOF_MISSING}" in _texts(lens)
    assert f"資料新鮮度：{TEXT_STALE_UNKNOWN}" in _texts(lens)
    assert not any(REGIME_LABEL[regime] in t for t in _texts(lens))
    assert {e.evidence_id: e.fact for e in lens.evidence}[EV_REGIME] == REGIME_LABEL[regime]


@pytest.mark.parametrize("stale", [None, True])
def test_loaded_with_asof_but_freshness_not_confirmed_is_level0(stale):
    lens = build_market_lens(_snap(_fact("bull", RA.SOURCE_BULL_SCORE, True)),
                             regime_as_of="2026-12-03", regime_is_stale=stale)
    assert lens.level == LEVEL_0 and not lens.support


# ── 有位階但缺 Risk Cap：Level 2 路徑仍把 Risk Cap／反證／短中長期列缺口 ──────────────
@pytest.mark.parametrize("regime", sorted(_LOADED))
def test_level2_path_keeps_risk_cap_and_counter_as_gaps(regime):
    lens = build_market_lens(_snap(_fact(regime, _LOADED[regime], True)),
                             regime_as_of="2026-12-03", regime_is_stale=False)
    assert lens.level == LEVEL_2 and lens.status_text == "ok"
    assert lens.support[0].text == f"市場位階：{REGIME_LABEL[regime]}（資料日 2026-12-03）"
    assert lens.counter == () and lens.actions == ()
    gaps = [s.text for s in lens.gaps]
    assert f"風險上限：{TEXT_RISK_CAP_UNDETERMINABLE}" in gaps
    assert any(t.startswith("反方證據：") and TEXT_RISK_CAP_UNDETERMINABLE in t for t in gaps)


def test_all_cases_respect_budget_traceability_and_vocab():
    for lens in _all_cases():
        assert 1 <= len(lens.headline) <= 3
        assert sum(len(s.text) for s in lens.headline) < 100
        ids = {e.evidence_id for e in lens.evidence}
        for s in lens.all_sentences():
            assert s.evidence_ids and set(s.evidence_ids) <= ids
            assert not any(w in s.text for w in FORBIDDEN_CONNECTORS), s.text
            assert not any(w in s.text for w in ENGINEERING_VOCAB), s.text     # 含 "Gate"：⛔ L0 RISK_CAP_PENDING_TEXT
            assert not any(w in s.text for w in ML.SAFE_READINGS), s.text
        assert all(EV_RISK_CAP not in s.evidence_ids for s in lens.counter)


# ── 輸入防呆 ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("bad", ["2026-02-30", "2026-1-03", "2026-12-03\n", "２０２６-12-03", 20261203])
def test_bad_asof_raises(bad):
    with pytest.raises(ValueError):
        build_market_lens(UNLOADED, regime_as_of=bad)


@pytest.mark.parametrize("bad", [1, 0, "False"])
def test_bad_stale_flag_raises(bad):
    with pytest.raises(ValueError):
        build_market_lens(UNLOADED, regime_is_stale=bad)


def test_contradictory_regime_fact_fails_loud():
    with pytest.raises(RealFeedContractError):
        build_market_lens(_snap(_fact("bull", RA.SOURCE_UNLOADED, True)))


# ── 不變量守衛的牙齒（直接建構違規 Lens 必須 raise）────────────────────────────
_EV = (LensEvidence(EV_REGIME, None, "r", None, None, TEXT_NOT_LOADED),
       LensEvidence(EV_RISK_CAP, None, "r", None, None, TEXT_RISK_CAP_UNDETERMINABLE),
       LensEvidence(EV_COUNTER, None, "r", None, None, TEXT_RISK_CAP_UNDETERMINABLE))
_H = (LensSentence("市場位階：⬜ 尚未載入", (EV_REGIME,)),)


@pytest.mark.parametrize("kwargs", [
    dict(level=1),                                                                     # Level 1 待 DEC Gate
    dict(actions=("續抱",)),                                                           # 不得產生動作
    dict(headline=(LensSentence("市場位階：多頭", (EV_REGIME,)),)),                     # Level 0 方向詞
    dict(gaps=(LensSentence("位階未評估，因此偏空頭", (EV_REGIME,)),)),                  # 禁用連接詞＋方向詞
    dict(gaps=(LensSentence("風險上限：安全", (EV_RISK_CAP,)),)),                       # 安全讀法
    dict(headline=(LensSentence("x", ("ev.unknown",)),)),                              # 無法追溯
    dict(headline=_H * 4),                                                             # 句數超標
    dict(headline=(LensSentence("字" * 100, (EV_REGIME,)),)),                          # 字數超標
    dict(support=(LensSentence("市場位階：⬜ 尚未載入", (EV_REGIME,)),)),                # Level 0 有支持句
    dict(level=2, status_text="ok", support=(LensSentence("市場位階：多頭", (EV_REGIME,)),),
         counter=(LensSentence("風險上限偏低", (EV_RISK_CAP,)),)),                       # 反證取自 Risk Cap
])
def test_lens_invariants_have_teeth(kwargs):
    base = dict(level=0, status_text=TEXT_NOT_LOADED, headline=_H, support=(), counter=(), gaps=(), evidence=_EV)
    MarketLens(**base)                                                                 # 乾淨版可建構
    with pytest.raises(ValueError):
        MarketLens(**{**base, **kwargs})


# ── 隔離：G2 純度、零 production caller、畫面槽不動 ─────────────────────────────
def test_lens_module_is_pure_vm_layer():
    assert check_vm_purity(LENS_FILE.read_text(encoding="utf-8")) == []


def test_lens_has_no_production_caller():
    files = [*ROOT.glob("src/**/*.py"), *ROOT.glob("shared/**/*.py"), *ROOT.glob("scripts/**/*.py"),
             *ROOT.glob("app*.py")]
    hits = []
    for p in files:
        if p == LENS_FILE or "__pycache__" in p.parts:
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            mods = ([a.name for a in n.names] if isinstance(n, ast.Import)
                    else [n.module or "", *(f"{n.module}.{a.name}" for a in n.names)] if isinstance(n, ast.ImportFrom)
                    else [])
            if any("market_lens" in m for m in mods):
                hits.append(p.relative_to(ROOT).as_posix())
    assert hits == [], "Lens 正式接線（M6／OneBrain 槽）仍待 Gate：" + repr(hits)


def test_market_page_slots_stay_unprovided():
    from src.services.ui2 import real_canonical as RC
    m = RC._market(UNLOADED)
    assert m["conclusion"]["state"] == m["sections"][0]["fields"][0]["state"]
    assert m["conclusion"]["value"] is None and m["sections"][0]["fields"][0]["value"] is None
