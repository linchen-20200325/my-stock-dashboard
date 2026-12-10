"""src/services/ui2/market_conclusion_canonical.py — 📊 今日結論句（L3 canonical；純函式，零 I/O、零時鐘、零 streamlit）。

NUI2-PORT-CONCLUSION-CLAUSES（併 NUI2-CONCLUSION-REAL-FEED）：把 Legacy `page_market.regime_clause`（L5）搬到 L3，
吃 `RealFeedSnapshot.regime`（`RegimeFact`／錯誤代碼），並**重用** L0 `shared.market_conclusion.build_market_conclusion`
組句（DEC-081 Q2-1：各判斷並列、缺值明寫、⛔「但／因此」等連接詞；連接詞守衛在 L0，違反即 raise）。

═══ 範圍（只做計算層＋測試） ═══
- ⛔ 不接 UI：`real_canonical._market` 的 `conclusion` 仍是 `⬜ 今日結論尚未提供`（本檔零 caller；接線屬 A1，須草稿先行＋客戶 Copy Gate）。
- ⛔ 不改任何客戶可見字：子句字樣逐字取自 Legacy `regime_clause`（parity 測試以 Legacy 函式為對照鎖死）。

═══ 子句來源（缺值一律照實寫，§40 §1；⛔ 不補值、⛔ 不寫成中性） ═══
- 市場位階：`snap.regime`（`RegimeFact`）
    · `is_loaded` 且 `source=macro_state.json:rule_engine`（退回上次鎖定快照、**不是這一輪算的**）→ 「{位階字}（門檻已失準）」
      （＝Legacy `UI_DEGRADED` 子句；徽章字取 `shared.ui_state.UI_STATE_META[UI_DEGRADED]` SSOT）；⛔ 不把過期快照寫成現值；
    · 其餘 `is_loaded` → `REGIME_LABEL[regime]`（全站統一顯示字）；
    · `source=unevaluated:breadth_unavailable` → 「尚未評估（缺真實市場廣度，代理估算值不計分）」；
    · `source=unloaded` → 「尚未評估（尚未載入）」；L0 `is_not_loaded_pending_breadth` 為真時另帶「，正式廣度來源接上前，載入後仍為未評估」；
    · 讀取失敗（`regime=None`＋錯誤代碼）→ 「尚未評估（取得失敗）」（strict：「讀壞了」≠「未評估」，兩者字樣不同）；
    · 契約矛盾（未知 source／is_loaded 與 source 矛盾）→ `validate_regime_fact` raise `RealFeedContractError`（fail loud，不落某一態）。
- 指標危險度：**L3 尚無 canonical 危險度事實**（此態＝「L3 尚未接入」，**不是**「真無資料」或「危險度已評估為缺」；D1 SHOULD-1）（`RealFeedSnapshot` 無此欄）→ 恆缺 → L0 `MISSING_TEXT`「無資料（未評估）」。
  ⛔ 不沿用 Legacy 的「尚未載入」（那是 L5 tile 的卡態字；L3 沒有 tile）；待危險度事實進 snapshot 才接（本檔不收 `danger_text` 參數，
  免得有人把未驗證字串塞進來）。
- 台股趨勢／國際趨勢／風險上限：L0 固定字樣（客戶 Q3=A／Q2-2 逐字）；⛔ 本檔不讀 Risk Cap 數字。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from shared import regime_arbiter as RA
from shared.allocation_decision import REGIME_LABEL
from shared.ui_state import UI_DEGRADED, UI_STATE_META
from shared.market_conclusion import CONCEPT_DANGER, CONCEPT_REGIME, build_market_conclusion
from src.services.ui2.real_canonical import RealFeedSnapshot, RegimeFact, validate_regime_fact

#: 位階子句字樣（逐字同 Legacy `page_market.regime_clause`；parity 測試鎖定）。
CLAUSE_REGIME_NOT_EVALUATED = "尚未評估"
CLAUSE_REGIME_NOT_LOADED = "尚未評估（尚未載入）"
CLAUSE_REGIME_NOT_LOADED_PENDING_BREADTH = "尚未評估（尚未載入，正式廣度來源接上前，載入後仍為未評估）"
CLAUSE_REGIME_BREADTH_UNEVALUATED = "尚未評估（缺真實市場廣度，代理估算值不計分）"
CLAUSE_REGIME_FETCH_FAILED = "尚未評估（取得失敗）"


@dataclass(frozen=True)
class ConclusionSentence:
    """今日結論句＋可稽核的子句來源（⛔ 不含任何彙總燈號／分數）。

    `missing_concepts`：本句中以「缺值字樣」呈現的概念（位階未載入／未評估／取得失敗、危險度恆缺）；
    使用者端可據此知道「句子裡哪幾段是缺值而不是判斷」。"""

    text: str
    regime_text: str
    danger_text: Optional[str]
    missing_concepts: tuple[str, ...]


def regime_clause_text(fact: Optional[RegimeFact], error: str = "") -> tuple[str, bool]:
    """位階事實 → `(子句字樣, 是否為缺值子句)`。

    - `fact is None`：`error` 非空＝讀取失敗；`error` 為空＝尚未載入（冷態）。
    - `fact` 有值 → 先 `validate_regime_fact`（契約矛盾 raise，不默默落某一態）。"""
    if fact is None:
        return (CLAUSE_REGIME_FETCH_FAILED if error else CLAUSE_REGIME_NOT_LOADED), True
    validate_regime_fact(fact)
    if fact.is_loaded:
        if fact.source == RA.SOURCE_FILE_RULE_ENGINE:
            # Legacy UI_DEGRADED：退回 macro_state.json 上次鎖定快照 → 有值但門檻已失準；計入缺值概念（不當現值）
            return f"{REGIME_LABEL[fact.regime]}（{UI_STATE_META[UI_DEGRADED][0]}）", True
        return REGIME_LABEL[fact.regime], False
    if fact.source == RA.SOURCE_UNEVALUATED_BREADTH:
        return CLAUSE_REGIME_BREADTH_UNEVALUATED, True
    # SOURCE_UNLOADED（validate 已排除其他分支）
    if RA.is_not_loaded_pending_breadth({"is_loaded": fact.is_loaded, "source": fact.source}):
        return CLAUSE_REGIME_NOT_LOADED_PENDING_BREADTH, True
    return CLAUSE_REGIME_NOT_LOADED, True


def build_conclusion_sentence(snap: RealFeedSnapshot) -> ConclusionSentence:
    """snapshot → 今日結論句（L0 `build_market_conclusion` 組句；五概念並列、缺值明寫）。"""
    regime_text, regime_missing = regime_clause_text(snap.regime, snap.regime_error)
    text = build_market_conclusion(regime_text=regime_text, danger_text=None)
    missing = ((CONCEPT_REGIME,) if regime_missing else ()) + (CONCEPT_DANGER,)
    return ConclusionSentence(text=text, regime_text=regime_text, danger_text=None, missing_concepts=missing)
