"""me 頁 view：只渲染 PageVM（👤 我的頁）。

⛔ 真 Google OAuth、⛔ 讀寫 Sheet、⛔ 改 portfolio／watchlist／strategy、⛔ 寫 secrets、
⛔ import oauth_state／gsheet_portfolio／任何 src.data。Real-data Preview 不知道真實帳戶狀態：沒有任何帳戶動作列、沒有登入示意
（帳號入口只在第一列以固定占位 `⬜ 尚未提供` 呈現）。
"""
from __future__ import annotations

from shared.ui2_contract.models import PageVM
from src.ui2.components.html import first_screen_html
from src.ui2.views._page import _md, render_cards, render_sections, render_title


def render(vm: PageVM) -> None:
    render_title(vm)
    _md(first_screen_html(vm.context.first_screen))      # ① 連線狀態 ② 連線異常 ③ 下一步 ④ 主 CTA
    render_cards(vm)
    render_sections(vm)
