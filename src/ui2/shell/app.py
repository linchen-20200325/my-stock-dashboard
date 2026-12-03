"""New UI2 Preview 殼：五頁頂部兩列導覽（DEC-146）＋派發。

R23.177 No-Fake Hard Rule：產品碼**只有 Real 一條路**——`run()` 永遠走 Real-data Preview（`src.services.ui2.real_feed`
〔唯讀；每 rerun 讀一次、四頁共用〕→ `real_canonical`〔純〕→ 既有 VM builder）；⛔ 不存在任何 FAKE／場景／示意帳戶的
產品可達路徑（⛔ 資料來源開關、⛔ 場景切換、⛔ 帳戶示意態、⛔ 開發面——任何 query 參數一律被忽略）。
舊 session 殘留的資料來源／場景／帳戶 key（任何值）**完全忽略**（fail closed to Real，⛔ 改變畫面）。
測試夾具只能在測試載入（`tests/fixtures/ui2/`），產品不得 import。
⛔ 不觸發更新、不呼叫 producer、⛔ 把整包 session_state 傳出去。

session key 僅限 `ui2_` 前綴的純 UI 狀態（目前頁、標的頁模式、日 K 期間）；⛔ 寫任何投資狀態 key。
"""
from __future__ import annotations

import streamlit as st

from shared.ui2_contract.pages import P4_DATA, P4_MARKET, P4_TARGET, PAGE_IDS, PAGE_LABELS
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm
from src.services.ui2.real_feed import read_real_snapshot
from shared.ui2_contract.text import PREVIEW_BANNER_NOTE, REAL_FEED_DEGRADED_TEXT, REAL_PREVIEW_BANNER_NOTE
from src.ui2.components.html import degraded_notice_html, real_mobile_note_html, top_status_row_html
from src.ui2.shell.css import CSS, LOCAL_LOOKUP_RESULT_STYLE
from src.ui2.views import VIEWS
from src.ui2.views.market import KBAR_DAYS_DEFAULT, KBAR_DAY_OPTIONS
from src.ui2.views.target import render_with_local_lookup

KEY_PAGE = "ui2_page"
KEY_NAV = "ui2_nav"          # container key（CSS 錨點 `.st-key-ui2_nav`；非 session_state）
KEY_TARGET_MODE = "ui2_target_mode"    # 🎯 標的頁模式（widget 在 views/target.py；須與該檔常數相同）
KEY_KBAR_DAYS = "ui2_kbar_days"        # 📊 日 K 期間（widget 在 views/market.py；須與該檔常數相同；純 UI 狀態）


def lookup_flag_on(value: object) -> bool:
    """功能開關值判讀（純函式）：只有字串 '1'／'true'（大小寫不拘、去首尾空白）才開；其餘（None、空、'0'、'false'、亂字、非字串）一律關。
    ⛔ 本檔（L5）不讀 secrets／環境；讀取在 `app_ui2.py`（L6）並以參數注入。"""
    return isinstance(value, str) and value.strip().lower() in ("1", "true")


def _selected_kbar_days(page: str) -> int:
    """📊 日 K 所選期間。**只有市場頁**用 radio 的值；其他頁一律預設窗（原路徑）。
    session 值不在核准選項（非 int／bool／252／被竄改）→ 收斂回預設並寫回（fail closed，⛔ 讀更寬的窗）。
    不寫預設值（widget 自己預設 20；Real 模式不產生 session 寫入）。"""
    if page != P4_MARKET:
        return KBAR_DAYS_DEFAULT
    days = st.session_state.get(KEY_KBAR_DAYS, KBAR_DAYS_DEFAULT)
    if isinstance(days, int) and not isinstance(days, bool) and days in KBAR_DAY_OPTIONS:
        return days
    st.session_state[KEY_KBAR_DAYS] = KBAR_DAYS_DEFAULT
    return KBAR_DAYS_DEFAULT


def run(diag_check=None, lookup_input: bool = False, local_lookup=None) -> None:
    """五頁殼層（永遠 Real-data Preview）。`lookup_input`（旗標 `ui2_lookup_input`／`UI2_LOOKUP_INPUT`）**單獨**為 True 時不改畫面（Q2；見下方標的頁派發註解）；簽名維持不變。"""
    st.markdown(CSS, unsafe_allow_html=True)
    if local_lookup is not None:       # 本機日K查詢（opt-in；L6 注入）：僅此時多注入一次結果區 CSS（None＝零額外元素）
        st.markdown(LOCAL_LOOKUP_RESULT_STYLE, unsafe_allow_html=True)
    if KEY_PAGE not in st.session_state:
        st.session_state[KEY_PAGE] = PAGE_IDS[0]
    degraded = False     # Real 讀取整體失敗（#1204）；僅此當次 render
    # 每 rerun 只讀一次；只建目前頁的 VM（四頁共用同一個 snapshot 函式與轉換，位階三處同一次呼叫結果）。
    days = _selected_kbar_days(st.session_state[KEY_PAGE])
    try:
        # 預設窗維持**無參**呼叫（與期間切換之前逐字相同；既有注入點／入口包裝 `lambda: snap` 不受影響）；非預設才帶 `days`。
        snap = read_real_snapshot() if days == KBAR_DAYS_DEFAULT else read_real_snapshot(days=days)
    except Exception:   # noqa: BLE001 — 僅此邊界、僅 Exception（#1204 G1）；⛔ 不留例外原文／traceback（固定分類 "Exception"）
        degraded = True
        snap = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=days)
    vm = get_real_page_vm(st.session_state[KEY_PAGE], snap,
                          mode=st.session_state.get(KEY_TARGET_MODE))
    # 頂部兩列導覽（fixed；DOM 順序＝Tab 順序最先）。第一列含資料模式標示（Real＝Real-data Preview（非正式 production default））。
    _render_nav(vm)
    page = st.session_state[KEY_PAGE]
    if degraded:         # 導覽之後、第一屏內容之前；五頁相同
        st.markdown(degraded_notice_html(REAL_FEED_DEGRADED_TEXT), unsafe_allow_html=True)
    if not vm.is_fake and vm.banner_text and not degraded:   # 手機 Real 揭露小字（桌機 CSS 隱藏；降級態不輸出：該句指向卡片，降級時卡片數值已隱藏）；文字＝橫幅旁註同一常數
        st.markdown(real_mobile_note_html(REAL_PREVIEW_BANNER_NOTE), unsafe_allow_html=True)
    if page == P4_DATA:      # 🔌 連線診斷：唯一注入點（只傳給資料頁；其他頁 render 簽名不變）
        VIEWS[page](vm, diag_check=diag_check)
    elif page == P4_TARGET and local_lookup is not None:    # 本機日K檔查詢（opt-in；優先於僅代號輸入；不經 VIEWS）
        render_with_local_lookup(vm, local_lookup)
    else:   # Q2（R23.146 方案 i）：單獨 `lookup_input is True`（沒有 `local_lookup` 注入）**不再**多一個可輸入、可按、但不取數的「查詢」——
        #         一律走既有 VIEWS（旗標關畫面：disabled 搜尋框＋「尚未開放查詢」）；輸入框與「查詢」鈕只在 `local_lookup` 注入的本機取數模式才出現。
        VIEWS[page](vm)


def _render_nav(vm) -> None:
    """DEC-146 頂部兩列導覽（桌機與手機同一份 DOM；⛔ 左 rail、⛔ Drawer、⛔ JS）。

    第一列＝Active Sheet｜資料模式標示（FAKE／Real-data Preview）｜帳號入口狀態（Sheet／帳號為固定占位的 Capability `⬜ 尚未提供`，非互動）；第二列＝五頁主導覽。
    用 `st.container(key=...)`（`st-key-ui2_nav` class）當唯一 CSS 錨點；元件仍是 `st.radio`（key=`ui2_page`；
    原生 radiogroup／checked＝當前頁語意、方向鍵切換、Tab 進出；AppTest 可切頁）。⛔ 新增 session key；
    第一列不讀 session／query。位置由 CSS `position:fixed` 決定（手機第二列只在自身容器內橫向捲動）。
    """
    with st.container(key=KEY_NAV):
        note = (PREVIEW_BANNER_NOTE if vm.is_fake else REAL_PREVIEW_BANNER_NOTE) if vm.banner_text else ""
        st.markdown(top_status_row_html(vm.banner_text, note, note_hidden_on_mobile=not vm.is_fake), unsafe_allow_html=True)
        st.radio("導覽", PAGE_IDS, key=KEY_PAGE, horizontal=True,
                 format_func=lambda p: PAGE_LABELS[p], label_visibility="collapsed")
