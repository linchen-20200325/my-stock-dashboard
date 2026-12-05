"""個人持股唯讀接入 —— 💼／👤 兩頁共用的**可選**控制列（登入連結／重新讀取／登出）。

只有 `holdings` 是「已設定」的 panel 才畫東西；`None` 或未設定態（旗標關／secret 缺）＝零輸出（畫面與沒有這個功能逐位元相同）。
這三個元件是規格已定的互動（原生 widget，不新增版面區塊、不新增欄位）；按鈕字樣是 DRAFT 常數（尚未經客戶審核，見 `holdings_auth`）。

⛔ 本檔不讀 session、不讀 query、不呼叫 panel 的動作（只把它們當 `on_click` 交給原生按鈕）、不處理授權；widget key 一律 `ui2_` 前綴（G9）。
"""
from __future__ import annotations

import streamlit as st

from shared.ui2_contract.holdings_auth import DRAFT_LABEL_LOGIN, DRAFT_LABEL_LOGOUT, DRAFT_LABEL_RELOAD

KEY_RELOAD = "ui2_holdings_reload"
KEY_LOGOUT = "ui2_holdings_logout"


def render_holdings_controls(holdings) -> None:
    if holdings is None or not holdings.configured:
        return
    if holdings.login_url is not None:
        st.link_button(DRAFT_LABEL_LOGIN, holdings.login_url)
    if holdings.on_reload is not None:
        st.button(DRAFT_LABEL_RELOAD, key=KEY_RELOAD, on_click=holdings.on_reload)
    if holdings.on_logout is not None:
        st.button(DRAFT_LABEL_LOGOUT, key=KEY_LOGOUT, on_click=holdings.on_logout)
