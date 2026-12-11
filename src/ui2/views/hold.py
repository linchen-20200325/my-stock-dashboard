"""hold 頁 view：只渲染 PageVM。

版面（Wireframes §4.1／§4.2、W-11〔客戶 Q3 核准〕；DEC-141 客戶 2026-11-05 Q1~Q8，**僅版面／欄位結構／空槽，⛔ 資料接線**）：
標題 → 組合狀態行 → 第一屏（Risk Cap／目前曝險／組合狀態／**今日需處理單行**／主 CTA）→（B-UI2-DELTA-BELOW）**今日變化**（唯讀、恆不可比較；同一 `.ui2-h-l1` 容器內、CTA 列之後）→ 建議持股水位（市場端）空槽 →
Primary（產業曝險／集中度）空槽 → 持股表（桌機八欄／手機四欄＋展開；無資料＝欄名＋原因）→ **OneBrain（頁底唯一 🤖 槽；R7 §2、R6-UI-S3，取代 DEC-157 原順序；DOM／手機順序，桌機 grid 位置見 `hold_body_html`）**。
桌機由 CSS 排成 header 列＋三 tile（Q1=A；桌機 OneBrain 目前仍在首列、尚未移頁底，待 css 變更授權另批）。
VM 全量不動：「下一步」欄位與 `holdings_table` 卡仍在 PageVM（只是畫面合併／改以持股表呈現，Presentation Compression ≠ Information Loss）。
"""
from __future__ import annotations

from shared.ui2_contract.models import PageVM
from shared.ui2_contract import text as _T
from src.ui2.components.html import hold_body_html, hold_l1_v2_html, page_title_html, skeleton_slot_html
from src.ui2.views._holdings_controls import render_holdings_controls
from src.ui2.views._page import _md, render_sections, section_l1_html

#: R7 §2「持有：成本、報酬、配置、健檢」缺「健檢」槽的草稿開關（**預設關**＝與先前逐位元相同）。開啟後在持股清單之後、OneBrain 之前
#: 多畫一個「持股健檢」確定性空槽（OneBrain 仍為頁內最後一個 L1）。⛔ 私值／schema／caller；新字樣為 Copy 候選（`text.HOLD_HEALTH_SLOT_TITLE_DRAFT`）。
HOLD_ME_SKELETON_DRAFT: bool = False
#: 本人授權 GPT 定稿（c7581270667）：桌機「持股健檢」沒有並列內容就用全寬（手機本來就全寬）。**僅旗標開啟時**以內聯 `<style>` 帶出
#: （全域 CSS／golden 不動；precedent＝`diag.DIAG_TECH_CSS`）；`.ui2-h-body` 是 ≥769px 才變 grid，故規則同斷點。
HOLD_HEALTH_FULLWIDTH_CSS = '@media (min-width:769px){.ui2-h-body>[data-ui2-l1=hold_health_slot]{grid-column:1/-1}}'
ONEBRAIN_SECTION_ID = "onebrain"
HOLDINGS_TABLE_CARD_ID = "holdings_table"


def _table_slot(vm: PageVM, holdings):
    """功能實際可操作（`HoldingsPanel.operable`）時，持股表槽改畫 VM 的 `holdings_table` 欄位；否則 None＝原槽（逐位元不變）。
    ⛔ 本函式不判斷授權態、不造字樣：欄位內容完全由 L3 VM 決定。"""
    if holdings is None or not holdings.operable:
        return None
    card = next((c for c in vm.context.cards if c.card_id == HOLDINGS_TABLE_CARD_ID), None)
    return card.field if card is not None else None


def render(vm: PageVM, holdings=None) -> None:
    """`holdings`（個人持股唯讀接入；L6 注入的 `HoldingsPanel`）預設 None＝與沒有這個功能逐位元相同；未設定態亦同（零輸出）。"""
    _md(hold_l1_v2_html(page_title_html(vm.page_id, vm.scenario_id, vm.title), vm.context.first_screen, vm.context.delta))
    render_holdings_controls(holdings)
    onebrain = next((s for s in vm.context.sections if s.section_id == ONEBRAIN_SECTION_ID and s.level == "L1"), None)
    # 空態原因按實際狀態匹配：登入／讀取功能已可操作時，「需登入…尚未開放」與畫面矛盾 → 改用既有泛用句（⛔ 新字樣）。
    _reason = _T.MARKET_SKELETON_REASON if (holdings is not None and holdings.operable) else _T.HOLD_PRIMARY_REASON
    _extra = (f"<style>{HOLD_HEALTH_FULLWIDTH_CSS}</style>"
              + skeleton_slot_html("hold_health_slot", _T.HOLD_HEALTH_SLOT_TITLE_DRAFT, _reason)) if HOLD_ME_SKELETON_DRAFT else ""
    _md(hold_body_html(section_l1_html(onebrain) if onebrain is not None else "", _table_slot(vm, holdings), _extra))
    render_sections(vm, skip={ONEBRAIN_SECTION_ID} if onebrain is not None else frozenset())
