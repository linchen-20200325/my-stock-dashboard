"""📊 大盤 Topic Lens（候選 v0）——**純函式**：既有位階事實 → Lens 結構（支持／反證／缺口／Level／逐句追溯）。

契約：`docs/vnext/ONEBRAIN_TOPIC_LENS_CONTRACT_V0_2026-12-04.md`（候選 v0，**非** Active Contract override）。
依據：#1199 留言 7392188277 R-3（核准 A：最小 Topic Lens Contract 候選＋首個大盤 Lens 接線方案，隔離驗證）。

═══ 本模組**不做**什麼（違反＝程式錯誤，建構即 raise）═══════════════════════
- **不造第二判定**：位階只轉述 `shared.regime_arbiter.arbitrate_regime` 經 `get_macro_regime` 已得的結果
  （`RealFeedSnapshot.regime`，與 📊／🎯 畫面同一個 `RegimeFact`）；⛔ 重算、⛔ 平均、⛔ 補值。
- **不接畫面**：本檔目前 0 production caller；OneBrain 槽／今日結論（M6）維持 `⬜`（Active Contract §7 Stage G 前）。
- **不產生動作**：`actions` 恆為空（Single Action Authority＝System Action Aggregator；Lens 只解釋）。
- **反證不取自 Risk Cap**（規格 第八章）：反證句若引用 Risk Cap 證據 → raise。
- **不讀 Risk Cap 數值**：Risk Cap 在 Lens 內恆為缺口「⬜ 無法判定」；⛔ 用 L0 `RISK_CAP_PENDING_TEXT`
  （含工程詞，舊 UI 客戶逐字；畫面字樣待 Copy Gate）。
- **Level 1 不產生**：Level 1（研究參考）對映仍待 #1275 正式 DEC Gate → 本檔只會給 Level 0 或 Level 2。

Level 判定（純、可推翻者已標）：
- 讀取錯誤／未載入／未評估（缺廣度）→ Level 0，⛔ 投資結論（不得出現方向詞）。
- 已載入位階，但**資料日**未提供或**新鮮度**不是明確 False（未過期）→ Level 0「⬜ 無法判定」
  （規格 第六章 Level 2「並揭露日期來源」＋第八章「每句可追溯 …as_of…」；位階契約目前**沒有 as_of**，
  `RegimeFact` 欄位被測試釘死 ⇒ 現行所有輸入恆落此分支。AI 總管內部判準，可推翻）。
- 已載入＋合法資料日＋明確未過期 → Level 2（照既有規則的正式結果；反證／Risk Cap／短中長期仍列缺口）。

分層：L3 UI2 VM 層（G2 純度：⛔ streamlit／I/O／時鐘／session_state）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from shared import regime_arbiter as RA
from shared.allocation_decision import REGIME_LABEL
from shared.market_conclusion import FORBIDDEN_CONNECTORS
from shared.ui2_contract.text import (
    TEXT_ASOF_MISSING, TEXT_NOT_DEFINED, TEXT_NOT_EVALUATED_DATA_SHORT, TEXT_NOT_LOADED,
    TEXT_RISK_CAP_UNDETERMINABLE, TEXT_STALE_UNKNOWN, TEXT_UNAVAILABLE,
)
from src.services.ui2.real_canonical import REGIME_SEE_WHY, RealFeedSnapshot, validate_regime_fact

LENS_DEF_VERSION = "market_lens.v0"
TOPIC_MARKET = "market"

LEVEL_0 = 0
LEVEL_2 = 2
#: Level 1（研究參考）尚待 #1275 正式 DEC Gate ⇒ v0 ⛔ 產生（只登記數值，建構時拒收）。
LEVEL_1_HOLD = 1
EMITTABLE_LEVELS: frozenset[int] = frozenset({LEVEL_0, LEVEL_2})

#: 首屏 Text Budget（規格 第八章：≤3 句且 <100 字；產品目標，非已生效驗收——此處只當 Lens 內部上限）。
HEADLINE_MAX_SENTENCES = 3
HEADLINE_MAX_CHARS = 99

#: 證據 id（每句追溯到這裡）。
EV_REGIME = "ev.market.regime"
EV_ASOF = "ev.market.regime_as_of"
EV_FRESH = "ev.market.regime_freshness"
EV_COUNTER = "ev.market.counter"
EV_RISK_CAP = "ev.market.risk_cap"
EV_HORIZON = "ev.market.horizon"

#: 方向詞＝既有位階顯示字（SSOT `REGIME_LABEL`，扣掉 unknown）。Level 0 任何句子出現 → raise（禁止投資結論）。
DIRECTION_WORDS: tuple[str, ...] = tuple(v for k, v in REGIME_LABEL.items() if k != "unknown")
#: 安全讀法（無法判定 ≠ 安全／中性／無需調整；DEC-124 精神）。任一句出現 → raise。
SAFE_READINGS: tuple[str, ...] = ("安全", "中性", "無需調整", "可加碼", "風險低")

#: Lens 內部字樣（**非畫面字樣**；上畫面前須走 Copy Gate）。缺值字樣一律引用既有 L0 常數。
STALE_KNOWN_TEXT = "⚠ 已過期"
REASON_NO_ASOF = "原因：市場位階未提供資料日"
REASON_FRESH_UNKNOWN = "原因：市場位階新鮮度未判定"
REASON_STALE = "原因：市場位階資料已過期"
REASON_UNAVAILABLE = "原因：市場位階暫時無法讀取"

_RULE_REGIME = "shared.regime_arbiter.arbitrate_regime（經 allocation_service.get_macro_regime strict）"
_RULE_COUNTER = "反證來源（AllocationDecision.conflicts／SOURCE_DEFENSE_*）未進 Lens 輸入白名單"
_RULE_RISK_CAP = "shared.risk_cap_policy（UI2 Risk Cap 數值 Gate 前恆無法判定）"
_RULE_HORIZON = "shared.market_conclusion.TREND_UNDEFINED_TEXT（趨勢兩軸尚未定義）"

_ISO_RX = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@dataclass(frozen=True)
class LensEvidence:
    """一筆可追溯證據（evidence-id → fact → rule／source／as_of／status；規格 第八章）。內部追溯用，⛔ 直接上畫面。"""

    evidence_id: str
    fact: str | None       # 事實（既有字樣）；None＝沒有事實
    rule: str              # 規則／權威函式出處
    source: str | None     # 規則分支 id（⛔ 偽裝成資料來源）
    as_of: str | None
    status: str            # "ok" 或既有 L0 缺值字樣


@dataclass(frozen=True)
class LensSentence:
    text: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class MarketLens:
    level: int
    status_text: str                       # "ok"（Level 2）或既有 L0 缺值字樣
    headline: tuple[LensSentence, ...]     # 首屏核心觀察（≤3 句、<100 字）
    support: tuple[LensSentence, ...]      # 支持證據
    counter: tuple[LensSentence, ...]      # 反證（v0 恆空：無正式來源 → 列缺口）
    gaps: tuple[LensSentence, ...]         # 缺口（照實寫，⛔ 省略）
    evidence: tuple[LensEvidence, ...]
    actions: tuple[str, ...] = ()          # 恆空：Lens 不產生動作
    topic: str = TOPIC_MARKET
    lens_def_version: str = LENS_DEF_VERSION

    def __post_init__(self) -> None:
        validate_market_lens(self)

    def all_sentences(self) -> tuple[LensSentence, ...]:
        return self.headline + self.support + self.counter + self.gaps


def validate_market_lens(lens: MarketLens) -> None:
    """Lens 不變量（純；違反 → ValueError，§1 fail loud）。"""
    if lens.level not in EMITTABLE_LEVELS:
        raise ValueError(f"Lens level 只能是 {sorted(EMITTABLE_LEVELS)}（Level 1 待 #1275 DEC Gate），收到 {lens.level!r}")
    if lens.actions:
        raise ValueError("Lens 不得產生動作（Single Action Authority＝System Action Aggregator）")
    ids = [e.evidence_id for e in lens.evidence]
    if len(ids) != len(set(ids)):
        raise ValueError(f"evidence_id 重複：{ids}")
    known = set(ids)
    if not lens.headline or len(lens.headline) > HEADLINE_MAX_SENTENCES:
        raise ValueError(f"首屏句數須 1～{HEADLINE_MAX_SENTENCES}，收到 {len(lens.headline)}")
    total = sum(len(s.text) for s in lens.headline)
    if total > HEADLINE_MAX_CHARS:
        raise ValueError(f"首屏總字數 {total} 超過 {HEADLINE_MAX_CHARS}")
    for s in lens.all_sentences():
        if not s.evidence_ids or not set(s.evidence_ids) <= known:
            raise ValueError(f"句子無法追溯到證據：{s.text!r} → {s.evidence_ids}")
        bad = [w for w in FORBIDDEN_CONNECTORS if w in s.text]
        if bad:
            raise ValueError(f"句子含禁用連接詞 {bad}：{s.text!r}（只准並列，沿 shared.market_conclusion R2）")
        safe = [w for w in SAFE_READINGS if w in s.text]
        if safe:
            raise ValueError(f"句子含安全讀法 {safe}：{s.text!r}（無法判定 ≠ 安全）")
    for s in lens.counter:
        if EV_RISK_CAP in s.evidence_ids:
            raise ValueError(f"反證不得取自 Risk Cap：{s.text!r}")
    if lens.level == LEVEL_0:
        if lens.support or lens.counter:
            raise ValueError("Level 0 不得有支持／反證句（禁止投資結論）")
        if lens.status_text == "ok":
            raise ValueError("Level 0 的 status_text 不得為 ok")
        hit = [w for s in lens.all_sentences() for w in DIRECTION_WORDS if w in s.text]
        if hit:
            raise ValueError(f"Level 0 句子含方向詞 {hit}（禁止投資結論）")
    else:   # LEVEL_2
        if lens.status_text != "ok" or not lens.support:
            raise ValueError("Level 2 須 status_text=ok 且至少一句支持證據")


def _valid_iso(v: object) -> bool:
    if not isinstance(v, str) or not _ISO_RX.fullmatch(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def _fixed_gaps() -> tuple[list[LensEvidence], list[LensSentence]]:
    """三個與位階無關、v0 恆為缺口的項目（反證／Risk Cap／短中長期）。"""
    ev = [
        LensEvidence(EV_COUNTER, None, _RULE_COUNTER, None, None, TEXT_RISK_CAP_UNDETERMINABLE),
        LensEvidence(EV_RISK_CAP, None, _RULE_RISK_CAP, None, None, TEXT_RISK_CAP_UNDETERMINABLE),
        LensEvidence(EV_HORIZON, None, _RULE_HORIZON, None, None, TEXT_NOT_DEFINED),
    ]
    gaps = [
        LensSentence(f"反方證據：{TEXT_RISK_CAP_UNDETERMINABLE}（尚無正式反證來源）", (EV_COUNTER,)),
        LensSentence(f"風險上限：{TEXT_RISK_CAP_UNDETERMINABLE}", (EV_RISK_CAP,)),
        LensSentence(f"短中長期：{TEXT_NOT_DEFINED}", (EV_HORIZON,)),
    ]
    return ev, gaps


def _level0(status: str, reason: str, reason_ids: tuple[str, ...], ev: list[LensEvidence],
            extra_gaps: list[LensSentence]) -> MarketLens:
    fixed_ev, fixed_gaps = _fixed_gaps()
    headline = (LensSentence(f"市場位階：{status}", (EV_REGIME,)), LensSentence(reason, reason_ids))
    return MarketLens(level=LEVEL_0, status_text=status, headline=headline, support=(), counter=(),
                      gaps=tuple(extra_gaps + fixed_gaps), evidence=tuple(ev + fixed_ev))


def build_market_lens(snap: RealFeedSnapshot, *, regime_as_of: str | None = None,
                      regime_is_stale: bool | None = None) -> MarketLens:
    """📊 大盤 Lens（純）。輸入白名單：`snap.regime`／`snap.regime_error`（⛔ 讀 snapshot 其他欄、⛔ Risk Cap 值）。

    Args:
        snap: Real feed snapshot（與畫面同一份）。
        regime_as_of: 位階資料日（ISO）。**位階契約目前不提供**（現行呼叫端恆 None）；HOLD 解除條件見契約 §5 步驟 3。
        regime_is_stale: 位階新鮮度（依正式 freshness 規則；目前未定義，恆 None）。只有 `False` 才可能 Level 2。

    Raises:
        RealFeedContractError: 位階事實自相矛盾（同 `regime_spec`，fail loud）。
        ValueError: `regime_as_of` 不是合法 ISO 日期、或 `regime_is_stale` 不是 True／False／None。
    """
    if regime_as_of is not None and not _valid_iso(regime_as_of):
        raise ValueError(f"regime_as_of 必須是合法 YYYY-MM-DD，收到 {regime_as_of!r}")
    if not (regime_is_stale is True or regime_is_stale is False or regime_is_stale is None):
        raise ValueError(f"regime_is_stale 必須是 True／False／None，收到 {regime_is_stale!r}")

    f = snap.regime
    if f is None:
        ev = [LensEvidence(EV_REGIME, None, _RULE_REGIME, None, None, TEXT_UNAVAILABLE)]
        return _level0(TEXT_UNAVAILABLE, REASON_UNAVAILABLE, (EV_REGIME,), ev, [])
    validate_regime_fact(f)
    if not f.is_loaded:
        status = TEXT_NOT_EVALUATED_DATA_SHORT if f.source == RA.SOURCE_UNEVALUATED_BREADTH else TEXT_NOT_LOADED
        ev = [LensEvidence(EV_REGIME, None, _RULE_REGIME, f.source, None, status)]
        return _level0(status, REGIME_SEE_WHY, (EV_REGIME,), ev, [])

    label = REGIME_LABEL[f.regime]
    fresh_status = ("ok" if regime_is_stale is False
                    else STALE_KNOWN_TEXT if regime_is_stale is True else TEXT_STALE_UNKNOWN)
    ev = [
        LensEvidence(EV_REGIME, label, _RULE_REGIME, f.source, regime_as_of, "ok"),
        LensEvidence(EV_ASOF, regime_as_of, "位階契約資料日（get_macro_regime 目前未提供）", None, regime_as_of,
                     "ok" if regime_as_of else TEXT_ASOF_MISSING),
        LensEvidence(EV_FRESH, None, "位階新鮮度規則（尚未定義）", None, regime_as_of, fresh_status),
    ]
    if regime_as_of is None or regime_is_stale is not False:
        extra: list[LensSentence] = []
        if regime_as_of is None:
            extra.append(LensSentence(f"資料日：{TEXT_ASOF_MISSING}", (EV_ASOF,)))
        if regime_is_stale is not False:
            extra.append(LensSentence(f"資料新鮮度：{fresh_status}", (EV_FRESH,)))
        reason, rid = ((REASON_NO_ASOF, EV_ASOF) if regime_as_of is None
                       else (REASON_STALE, EV_FRESH) if regime_is_stale is True else (REASON_FRESH_UNKNOWN, EV_FRESH))
        # 位階值只留在證據（可追溯），⛔ 寫進句子（Level 0 禁止投資結論）
        return _level0(TEXT_RISK_CAP_UNDETERMINABLE, reason, (rid,), ev, extra)

    fixed_ev, fixed_gaps = _fixed_gaps()
    support = (LensSentence(f"市場位階：{label}（資料日 {regime_as_of}）", (EV_REGIME, EV_ASOF, EV_FRESH)),)
    headline = (support[0],
                LensSentence(f"反方證據、風險上限：{TEXT_RISK_CAP_UNDETERMINABLE}", (EV_COUNTER, EV_RISK_CAP)))
    return MarketLens(level=LEVEL_2, status_text="ok", headline=headline, support=support, counter=(),
                      gaps=tuple(fixed_gaps), evidence=tuple(ev + fixed_ev))
