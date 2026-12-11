"""L1 外露字樣常數（資料語意五態／判定結果「無法判定」／capability「尚未提供」＋Preview 標示）。

出處：Freeze §5.1（四態字樣）、§9（資料日缺）、§0.1.4（Risk Cap `⬜ 無法判定`）、
Architecture Gate §4.6.5／§7（Preview 期動作欄）、DEC-124（三軸語意邊界）。
⛔ 字樣全站唯一；Missing 與 Not evaluated 同用 ⬜，**必須以文字區分**（Freeze §5.1）；
⛔ Not Evaluated 與 Unable to Determine 同用 ⬜，**同樣必須以文字區分、且分屬不同表**（DEC-124）。
"""
from __future__ import annotations

import re

# ── Missing（灰）：資料未取得／資料未備 ──────────────────────────────
TEXT_MISSING_NOT_FETCHED = "⬜ 資料未取得"   # 應有輸入但這次沒拿到
TEXT_MISSING_NOT_READY = "⬜ 資料未備"       # 來源尚未發布、歷史不足、不適用
TEXT_ASOF_MISSING = "⬜ 資料日未提供"        # 欄位級：缺 as_of（Freeze §9-3）

# ── Stale（琥珀）：有資料但超過 freshness tolerance ─────────────────
TEXT_STALE_DAYS_FMT = "⚠ 過期 {n} 天"
TEXT_STALE_UNKNOWN = "⚠ 可能已過期"

# ── Unavailable（紅，系統真錯誤）──────────────────────────────────────
TEXT_UNAVAILABLE = "🔴 來源目前不可用"       # 後面可接一句原因

# ── Not evaluated（灰）：規則／計算尚未執行或不在本次評估範圍（含子原因）────
TEXT_NOT_EVALUATED = "⬜ 尚未評估"
TEXT_NOT_DEFINED = "⬜ 尚未定義"
#: Freeze §5.2 metadata `not_approved`（規則／數值未核准 → 未執行）＝Not evaluated（Legacy 字樣）。
#: ⚠️ 字樣尾綴含「無法判定」，屬混合字樣（會與 Unable to Determine 混讀）⇒ **New UI2 ⛔ 使用**：
#: **不列入任何允許字樣表**（`FieldVM` 建構即 raise）；常數只為逐字對照 Legacy 保留。
#: Risk Cap 一律 `TEXT_RISK_CAP_UNDETERMINABLE`。待覆核：BACKLOG `NUI2-NOT-APPROVED-LITERAL-REVIEW`。
TEXT_NOT_APPROVED = "⬜ 尚未核准／無法判定"
TEXT_NOT_LOADED = "⬜ 尚未載入"

# ── Unable to Determine（灰；判定結果，非資料語意；DEC-124）────────────────
#: Risk Cap 在 Q1 數值 Gate 前恆「無法判定」（Freeze §0.1.4 第 3 點；逐字）。⛔ 此處不判定任何數值。
#: 語意歸類＝Unable to Determine（必要輸入「目前曝險」無正式來源）；⛔ 等同 Not evaluated（DEC-124）。
#: 亦為一般「無法判定」的預設字樣。無法判定 ≠ safe／neutral／no action／無需調整／可加碼。
TEXT_RISK_CAP_UNDETERMINABLE = "⬜ 無法判定"
#: 客戶逐字（DEC-074／075；字樣一字不改）。原始語境＝「受 breadth 影響且無法依既有正式規則可靠計算」
#: 「因缺少正式 breadth」→ 已進入計算、必要輸入不足 ⇒ 語意歸類 Unable to Determine（DEC-124；
#: 單組判讀，待覆核：BACKLOG `NUI2-DATA-SHORT-CLASSIFICATION-REVIEW`）。
TEXT_NOT_EVALUATED_DATA_SHORT = "⬜ 未評估／資料不足"

# ── 今日主要風險 退化／護欄句（DEC-117 Q6=A；客戶要求「必須外露逐字保留」；一字不改）──────────
#: 出處：Legacy `src/ui/views/_market_blocks.py` 的 NOT_LOADED／UNDETERMINED 與 `hero_risk_lines` 退化句
#: （tests/test_ui2_batch3.py 以原始碼逐字比對）。⛔ UI2 改寫、⛔ 縮短、⛔ 搬進摺疊。
#: 四個必須外露的語意：未評估不等於安全／資料不足／無法判定／尚未載入／真錯誤。
#: 這些是**整句**，前綴各自屬於既有三軸字樣表（尚未載入＝Not Evaluated、無法判定＝判定結果、
#: 真錯誤＝Unavailable），**不另立字樣表、不另立語意態**。
RISK_SENTENCE_NOT_LOADED = "⬜ 尚未載入，請按更新"
RISK_SENTENCE_ALL_INSUFFICIENT = "⬜ 無法判定（五桶資料皆不足）"
RISK_NOTE_UNEVALUATED_NOT_SAFE = "未評估不等於安全"
RISK_ERROR_FMT = "五桶風險摘要算不出來：{error}"

# ── Capability／Implementation Availability（與資料語意正交；Preview-only；DEC-124）──
#: ≠ Unavailable（來源壞了）；≠ 資料品質態；⛔ 稱為「第 6 個資料語意態」。
TEXT_NOT_PROVIDED = "⬜ 尚未提供"
TEXT_NOT_PROVIDED_AGGREGATOR = "⬜ 尚未提供（待系統動作整合）"

#: Real-data 單行標示（客戶 (11) A3／2026-11-03 Real Feed 指示：標明 Real-data Preview／非正式 production default；
#: P1：縮為單行、不再帶工程句）。
REAL_PREVIEW_BANNER_TEXT = "Real-data Preview（非正式 production default）"
REAL_PREVIEW_BANNER_NOTE = "目前僅部分台股資料已接入；各項指標請以卡片顯示的資料日與狀態為準。"
#: Real 讀取整體失敗（`read_real_snapshot` 拋 Exception）時五頁共用的固定警示（#1204；ChatGPT 定稿，逐字）。
REAL_FEED_DEGRADED_TEXT = "⚠️ 真實資料讀取失敗，數值已隱藏。"

#: 「規則分支 id」型 provenance 的來源前綴：它是規則分支識別，不是資料來源（Active Contract §8）。
#: 值留在 `FieldVM.freshness.source`；UI 不把它畫成「來源」chip（P1）。
RULE_BRANCH_SOURCE_PREFIX = "規則分支 id："

#: **正式資料語意**五態允許的 L1 字樣前綴。key 為 `FieldState.value`（恰五個；DEC-124）。
#: 三張表（資料語意／判定結果／capability）互斥：同一字樣不得出現在兩處（見 tests/test_ui2_guards.py）。
ALLOWED_STATUS_PREFIXES: dict[str, tuple[str, ...]] = {
    "ok": (),   # OK 態不外露狀態字樣
    "missing": (TEXT_MISSING_NOT_FETCHED, TEXT_MISSING_NOT_READY, TEXT_ASOF_MISSING),
    "stale": ("⚠ 過期", TEXT_STALE_UNKNOWN),
    "unavailable": (TEXT_UNAVAILABLE,),
    "not_evaluated": (TEXT_NOT_EVALUATED, TEXT_NOT_DEFINED, TEXT_NOT_LOADED),   # ⛔ TEXT_NOT_APPROVED（混合字樣）
}

#: **判定結果**允許字樣（key 為 `JudgementState.value`）。⛔ 併入 `not_evaluated`（DEC-124）。
JUDGEMENT_STATUS_PREFIXES: dict[str, tuple[str, ...]] = {
    "undeterminable": (TEXT_RISK_CAP_UNDETERMINABLE, TEXT_NOT_EVALUATED_DATA_SHORT),
}

#: **Capability marker** 允許字樣（key 為 `CapabilityState.value`；Preview-only）。
CAPABILITY_STATUS_PREFIXES: dict[str, tuple[str, ...]] = {
    "not_provided": (TEXT_NOT_PROVIDED,),
}


#: 「治理／實作參照」型句子：含決策編號（`DEC-074`）、狀態檔檔名（`macro_state.json`）或 backtick 程式碼標記。
#: 這類句子（例：L0 `regime_arbiter.*_EXPLAIN` 逐字常數，客戶裁示原文含 DEC 編號）**逐字保留在 VM**（teeth 鎖定、不得改），
#: 但 Human UI 不畫（P1；完整說明的去處＝資料健康度·市場位階項，P6）。
_DEV_ONLY_RX = re.compile(r"DEC-\d+|macro_state\.json|`")


def is_dev_only_text(text: str | None) -> bool:
    return bool(text) and bool(_DEV_ONLY_RX.search(text))


def is_known_l0_explain(text: str | None) -> bool:
    """`text` 是否含 L0 `regime_arbiter` 逐字說明常數（唯一獲准「含治理參照卻被 Human UI 略過」的句子）。"""
    if not text:
        return False
    from shared import regime_arbiter as RA     # 延遲 import（L0 內部；避免載入期循環）
    return RA.NOT_LOADED_PENDING_BREADTH_EXPLAIN in text or RA.UNEVALUATED_BREADTH_EXPLAIN in text


def stale_text(days: int | None) -> str:
    """Stale 字樣；天數未知 → `⚠ 可能已過期`（⛔ 不補推估天數）。"""
    if days is None or days < 0:
        # Issue #1140 C2：負天數＝資料日晚於基準日（未來日）；⛔ 印「過期 -N 天」、⛔ 截成 0 天 → 一律「天數未知」。
        return TEXT_STALE_UNKNOWN
    return TEXT_STALE_DAYS_FMT.format(n=int(days))


# ════════════════════════════════════════════════════════════════════
# 💼 持股 W-11 版面空槽（DEC-141；客戶 2026-11-05 Q1~Q8）——純 presentation 字樣，⛔ 資料值／來源／公式
# ════════════════════════════════════════════════════════════════════
HOLD_STATUS_PORTFOLIO_LABEL = "組合"
HOLD_STATUS_ASOF_LABEL = "資料日"
HOLD_STATUS_JUDGED_LABEL = "判得出"
HOLD_ACTION_LABEL = "今日需處理"                       # Q6：單行；內容仍是 Capability 空槽（待系統動作整合）
HOLD_PRIMARY_TITLE = "產業曝險／集中度"                  # Q2：Primary 主圖標題（Wireframes §4.2／W-11）
HOLD_PRIMARY_REASON = "需登入並讀取持股後才會顯示，目前尚未開放"
HOLD_PRIMARY_SPEC = "SPEC｜單位 %（產業別占持股比例）｜來源 ⬜ 尚未提供｜資料日 ⬜ 資料日未提供｜缺值不補"
HOLD_CAP_TITLE = "建議持股水位（市場端）"                # Q5：卡標題逐字沿用（W-11／DEC-051）；僅空槽
HOLD_CAP_REASON = "市場端建議區間尚未開放；這不是投資上限"
HOLD_TABLE_TITLE = "持股清單"
#: ⛔ 草稿字樣（Copy Gate 待核；僅 `HOLD_ME_SKELETON_DRAFT` 開啟時使用）：R7 §2 要求但現況缺的空槽標題。原因句沿用既有字樣（`HOLD_PRIMARY_REASON`／下列 `ME_SKELETON_REASON`＝real_canonical `_R_ME` 同字）。
HOLD_HEALTH_SLOT_TITLE_DRAFT = "持股健檢"
#: GPT 定稿（#1199 c7581270667，本人授權 GPT 核准一般文案）：🎯 查一檔結果下方的**指標句**（只指向頁底唯一 OneBrain 槽；⛔ 第二個 🤖／研究解釋占位、
#: ⛔ 第二個 AI caller）。僅 `views/target.py::LK_RESEARCH_POINTER_DRAFT` 開啟時使用（預設關＝與 main 逐位元相同）。
LK_RESEARCH_POINTER = "完整研究解釋請見頁底 🤖 OneBrain Outlook"
ME_SKELETON_REASON = "需登入 Google 才能顯示，目前尚未開放"
#: 📊 市場 AC §3.1「國際 small multiples→VIX＋既有門檻帶→Macro mini→圖 C Research 空槽」缺口空槽（草稿；`MARKET_SKELETON_DRAFT` 開才使用；Copy 候選，標題未核）。
#: 原因句沿用既有 `real_canonical._R_SESSION`（同字，測試釘相等）。
MARKET_SKELETON_REASON = "此項目尚未開放"
MARKET_SKELETON_SLOTS_DRAFT: tuple[tuple[str, str], ...] = (
    ("mk_intl", "國際市場"),
    ("mk_vix_band", "VIX 與門檻"),
    ("mk_macro_mini", "總經迷你圖"),
    ("mk_research", "研究圖"),
)
ME_SKELETON_SLOTS_DRAFT: tuple[tuple[str, str], ...] = (
    ("me_pool", "候選池"),
    ("me_decision", "綜合決策"),
    ("me_alerts", "提醒"),
    ("me_signal_history", "歷史訊號驗證"),
    ("me_attribution", "績效歸因"),
)
HOLD_TABLE_REASON = "需登入並讀取 Sheet 後才會列出，目前尚未開放"   # Q7：原因句；⛔ 寫成「0 檔」「沒有持股」
#: Q7：桌機八欄（Wireframes §4.2／W-6 逐字）。第二個元素＝手機是否顯示（手機四欄；其餘四欄收進每列展開）。
HOLD_TABLE_COLS: tuple[tuple[str, bool], ...] = (
    ("代碼", True), ("名稱", True), ("持股比例", False), ("成本", False),
    ("現價", False), ("報酬", True), ("策略", False), ("System Action", True),
)
HOLD_TABLE_EXPAND_HINT = "每列可展開：持股比例、成本、現價、策略"

# ── 標的頁「股票代號輸入」（B-UI2-LOOKUP-P1-INPUT-1；功能開關預設關；P1 不接資料）──
#: 只放輸入元件自己的兩個標籤；狀態 chip／說明一律用 `shared/ui2_contract/quote_view.py` 的 CHIP_TEXT／NOTICE_TEXT（不新增第二套文案）。
LOOKUP_INPUT_LABEL = "股票代號"
LOOKUP_SUBMIT_LABEL = "查詢"
