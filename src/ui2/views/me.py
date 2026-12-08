"""me 頁 view：只渲染 PageVM（👤 我的頁）。

⛔ 真 Google OAuth、⛔ 讀寫 Sheet、⛔ 改 portfolio／watchlist／strategy、⛔ 寫 secrets、
⛔ import oauth_state／gsheet_portfolio／任何 src.data。Real-data Preview 不知道真實帳戶狀態：沒有任何帳戶動作列、沒有登入示意
（帳號入口只在第一列以固定占位 `⬜ 尚未提供` 呈現）。
例外（P3 個人持股唯讀接入，預設關）：殼在「已設定」時才傳入 `holdings`（L3 組好的凍結 panel），本頁只多畫原生的登入連結／重新讀取／登出鈕
（`_holdings_controls.render_holdings_controls`；字樣全是尚待客戶審核的 DRAFT 常數）；`holdings=None` 或未設定態＝零輸出，與以上敘述完全一致。
"""
from __future__ import annotations

from shared.ui2_contract.models import PageVM
from src.ui2.components.html import first_screen_html
from src.ui2.views._holdings_controls import render_holdings_controls
from src.ui2.views._page import BOTTOM_SLOT_SECTION_ID, _md, render_cards, render_page_bottom_slot, render_sections, render_title


#: R7-U1：外觀偏好／通知偏好改集中在 🗂；👤 VM 不動，只在畫面層不畫這兩欄（Strategy 留在 👤）。(section_id, label)；以測試釘住與 👤 canonical 同欄。
ME_HIDDEN_FIELDS = frozenset({("settings", "Notifications"), ("settings", "Display preference")})

def render(vm: PageVM, holdings=None) -> None:
    """`holdings`（個人持股唯讀接入；L6 注入的 `HoldingsPanel`）預設 None＝與沒有這個功能逐位元相同；未設定態亦同（零輸出）。"""
    render_title(vm)
    _md(first_screen_html(vm.context.first_screen))      # ① 連線狀態 ② 連線異常 ③ 下一步 ④ 主 CTA
    render_holdings_controls(holdings)
    render_cards(vm)
    render_sections(vm, skip={BOTTOM_SLOT_SECTION_ID}, hide_fields=ME_HIDDEN_FIELDS)
    render_page_bottom_slot(vm)      # R6-UI-S3：頁底單一 OneBrain 槽（稽核入口之後；內容原樣）
