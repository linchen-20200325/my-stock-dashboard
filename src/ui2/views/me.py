"""me 頁 view：只渲染 PageVM（第一屏＋卡片＋區塊）。R23.177：⛔ 不渲染任何示意帳戶／登入切換 skeleton。

⛔ 真 Google OAuth、⛔ 讀寫 Sheet、⛔ 改 portfolio／watchlist／strategy、⛔ 寫 secrets、
⛔ import oauth_state／gsheet_portfolio／任何 src.data。帳戶狀態 Real 恆為 None（不知道真實帳戶狀態）。
"""
from __future__ import annotations

from shared.ui2_contract.models import PageVM
from src.ui2.components.html import first_screen_html
from src.ui2.views._page import _md, render_cards, render_sections, render_title


def render(vm: PageVM) -> None:
    acc = vm.context.account
    render_title(vm, account=acc.account_state if acc else "")
    _md(first_screen_html(vm.context.first_screen))      # ① 連線狀態 ② 連線異常 ③ 下一步 ④ 主 CTA
    render_cards(vm)
    render_sections(vm)
