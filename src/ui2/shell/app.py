"""New UI2 Preview 殼：五頁頂部兩列導覽（DEC-146）＋派發；開發專用的 Preview 控制僅在 `?ui2_dev=1` 時顯示。

session key 僅限 `ui2_` 前綴的純 UI 狀態（目前頁、場景、資料來源）；⛔ 寫任何投資狀態 key。
資料來源（`ui2_feed`）：預設 FAKE（`src.services.ui2.preview_feed`，既有行為不變）；
Real-data Preview（NUI2-REAL-FEED）＝`src.services.ui2.real_feed`（唯讀；每 rerun 讀一次、四頁共用）
→ `real_canonical`（純）→ 既有 VM builder。⛔ 不觸發更新、不呼叫 producer、⛔ 把整包 session_state 傳出去。

Preview 控制的去向（Active Contract §6／DEC-130 (c)／UI Correction P1）：
- 預設（無旗標）**0 個** Preview 控制；預設值＝FAKE／loaded／帳戶預設態（`ui2_` session 預設）。
- `?ui2_dev=1`：在頁面內容之後畫一個虛線框、標明「🧪 開發／測試工具（非產品內容）」的獨立區塊
  （不是 expander、不在 sidebar、不新增導覽項、不佔桌機左導覽）。
- ⛔ `ui2_dev` 只決定「開發面是否顯示」；不是任何登入／授權證據（守衛 `check_ui2_dev_not_auth`、`T_new_9`）。
  帳戶場景只是 FAKE 示意，不是正式 auth contract（`NUI2-AUTH-CONTRACT-GATE`）。
"""
from __future__ import annotations

import streamlit as st

from shared.ui2_contract.pages import (
    ACCOUNT_IDS, ACCOUNT_SIGNED_IN, ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE, FEED_FAKE, FEED_IDS, FEED_REAL,
    P4_DATA, P4_MARKET, P4_TARGET, PAGE_IDS, PAGE_LABELS, SCENARIO_IDS,
)
from src.services.ui2.preview_feed import DEFAULT_SCENARIO, get_preview_page_vm
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm
from src.services.ui2.real_feed import read_real_snapshot
from shared.ui2_contract.text import PREVIEW_BANNER_NOTE, REAL_FEED_DEGRADED_TEXT, REAL_PREVIEW_BANNER_NOTE
from src.ui2.components.html import degraded_notice_html, real_mobile_note_html, top_status_row_html
from src.ui2.shell.css import CSS, LOCAL_LOOKUP_RESULT_STYLE
from src.ui2.views import VIEWS
from src.ui2.views.market import KBAR_DAYS_DEFAULT, KBAR_DAY_OPTIONS
from src.ui2.views.target import render_with_local_lookup

KEY_PAGE = "ui2_page"
KEY_SCENARIO = "ui2_scenario"
KEY_NAV = "ui2_nav"          # container key（CSS 錨點 `.st-key-ui2_nav`；非 session_state）
KEY_ACCOUNT = "ui2_account"            # 👤 我的頁 FAKE 帳戶狀態（Preview 控制；純 UI 狀態）
KEY_TARGET_MODE = "ui2_target_mode"    # 🎯 標的頁模式（widget 在 views/target.py；須與該檔常數相同）
KEY_KBAR_DAYS = "ui2_kbar_days"        # 📊 日 K 期間（widget 在 views/market.py；須與該檔常數相同；純 UI 狀態）
KEY_FEED = "ui2_feed"                  # 資料來源（FAKE／Real-data Preview；Preview 控制；純 UI 狀態）
KEY_DEV_SURFACE = "ui2_dev_surface"    # 開發面 container key（CSS／測試錨點 `.st-key-ui2_dev_surface`；非 session_state）
DEV_FLAG_PARAM = "ui2_dev"             # 開發面旗標（query parameter）
DEV_SURFACE_TITLE = "🧪 開發／測試工具（非產品內容）"

_FEED_LABELS = {
    FEED_FAKE: "FAKE 場景", FEED_REAL: "Real-data Preview（唯讀）",
}

_ACCOUNT_LABELS = {
    ACCOUNT_SIGNED_IN: "signed-in（已登入）", ACCOUNT_SIGNED_OUT: "signed-out（尚未登入）",
    ACCOUNT_UNAVAILABLE: "unavailable（Sheet 讀取失敗）",
}

_SCENARIO_LABELS = {
    "cold": "冷啟動（未載入）", "loaded": "已載入", "missing": "Missing（資料未取得／未備）",
    "stale": "Stale（過期）", "unavailable": "Unavailable（來源不可用）",
    "not_evaluated": "Not evaluated／無法判定（兩者不同態）",
}


def dev_surface_enabled() -> bool:
    """`?ui2_dev=1` → True。只決定開發面是否顯示；⛔ 其結果不得流入任何使用者身分或權限判斷。"""
    return st.query_params.get(DEV_FLAG_PARAM) == "1"


def _render_dev_surface(real: bool) -> None:
    """開發／測試專用區塊（僅 `?ui2_dev=1`）：資料來源／場景／帳戶示意態的切換。非產品內容。"""
    with st.container(key=KEY_DEV_SURFACE):
        st.markdown(f'<div class="ui2-dev__head" data-ui2-dev="1">{DEV_SURFACE_TITLE}</div>',
                    unsafe_allow_html=True)
        st.selectbox("資料來源（feed）", FEED_IDS, key=KEY_FEED, format_func=lambda f: _FEED_LABELS[f])
        # Real-data Preview 時 FAKE 維度不適用：保留 widget（狀態不丟），但 disabled。
        st.selectbox("場景", SCENARIO_IDS, key=KEY_SCENARIO, disabled=real,
                     format_func=lambda s: _SCENARIO_LABELS[s])
        # label 固定（避免切換模式時 widget 身分改變而丟狀態）。
        st.selectbox("帳戶狀態（👤 我的頁，示意場景）", ACCOUNT_IDS, key=KEY_ACCOUNT, disabled=real,
                     format_func=lambda a: _ACCOUNT_LABELS[a])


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


def run(diag_check=None, lookup_input: bool = False, local_lookup=None, market_day=None) -> None:
    """五頁殼層。`market_day`（R23.162 O-1a；L6 注入的 callable 或 None）只傳給市場頁。`lookup_input`（旗標 `ui2_lookup_input`／`UI2_LOOKUP_INPUT`）**單獨**為 True 時不改畫面（Q2；見下方標的頁派發註解）；原三個參數的順序與預設不變（`market_day` 是 R23.162 精確新增的末位參數）。"""
    st.markdown(CSS, unsafe_allow_html=True)
    if local_lookup is not None:       # 本機日K查詢（opt-in；L6 注入）：僅此時多注入一次結果區 CSS（None＝零額外元素）
        st.markdown(LOCAL_LOOKUP_RESULT_STYLE, unsafe_allow_html=True)
    dev = dev_surface_enabled()
    if KEY_PAGE not in st.session_state:
        st.session_state[KEY_PAGE] = PAGE_IDS[0]
    if KEY_SCENARIO not in st.session_state:
        st.session_state[KEY_SCENARIO] = DEFAULT_SCENARIO
    # 預設值（無開發面時也維持）：皆 ui2_ 純 UI 狀態。
    if KEY_ACCOUNT not in st.session_state:
        st.session_state[KEY_ACCOUNT] = ACCOUNT_SIGNED_IN
    if KEY_FEED not in st.session_state:
        st.session_state[KEY_FEED] = FEED_FAKE
    real = st.session_state[KEY_FEED] == FEED_REAL
    degraded = False     # Real 讀取整體失敗（#1204）；僅此當次 render
    if real:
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
    else:
        vm = get_preview_page_vm(st.session_state[KEY_PAGE], st.session_state[KEY_SCENARIO],
                                 mode=st.session_state.get(KEY_TARGET_MODE),
                                 account=st.session_state[KEY_ACCOUNT])
    # 頂部兩列導覽（fixed；DOM 順序＝Tab 順序最先）。第一列含資料模式標示（FAKE＝示意資料、Real＝Real-data Preview（非正式 production default））。
    _render_nav(vm)
    page = st.session_state[KEY_PAGE]
    if degraded:         # 導覽之後、第一屏內容之前；五頁相同
        st.markdown(degraded_notice_html(REAL_FEED_DEGRADED_TEXT), unsafe_allow_html=True)
    if not vm.is_fake and vm.banner_text and not degraded:   # 手機 Real 揭露小字（桌機 CSS 隱藏；FAKE 不輸出；降級態不輸出：該句指向卡片，降級時卡片數值已隱藏）；文字＝橫幅旁註同一常數
        st.markdown(real_mobile_note_html(REAL_PREVIEW_BANNER_NOTE), unsafe_allow_html=True)
    if page == P4_DATA:      # 🔌 連線診斷：唯一注入點（只傳給資料頁；其他頁 render 簽名不變）
        VIEWS[page](vm, diag_check=diag_check)
    elif page == P4_TARGET and local_lookup is not None:    # 本機日K檔查詢（opt-in；優先於僅代號輸入；不經 VIEWS）
        render_with_local_lookup(vm, local_lookup)
    elif page == P4_MARKET and market_day is not None and real:   # R23.162 O-1a「大盤當日資料」（opt-in；L6 注入；只傳給市場頁的 **Real 軸**——FAKE 軸一律走既有路徑、零新增輸出，R23.169 1；None＝既有路徑）
        VIEWS[page](vm, market_day=market_day)
    else:   # Q2（R23.146 方案 i）：單獨 `lookup_input is True`（沒有 `local_lookup` 注入）**不再**多一個可輸入、可按、但不取數的「查詢」——
        #         一律走既有 VIEWS（旗標關畫面：disabled 搜尋框＋「尚未開放查詢」）；輸入框與「查詢」鈕只在 `local_lookup` 注入的本機取數模式才出現。
        VIEWS[page](vm)
    if dev:
        _render_dev_surface(real)


def _render_nav(vm) -> None:
    """DEC-146 頂部兩列導覽（桌機與手機同一份 DOM；⛔ 左 rail、⛔ Drawer、⛔ JS）。

    第一列＝Active Sheet｜資料模式標示（FAKE／Real-data Preview）｜帳號入口狀態（Sheet／帳號為固定占位的 Capability `⬜ 尚未提供`，非互動）；第二列＝五頁主導覽。
    用 `st.container(key=...)`（`st-key-ui2_nav` class）當唯一 CSS 錨點；元件仍是 `st.radio`（key=`ui2_page`；
    原生 radiogroup／checked＝當前頁語意、方向鍵切換、Tab 進出；AppTest 可切頁）。⛔ 新增 session key；
    第一列不讀 `ui2_account`／`ui2_dev`／query。位置由 CSS `position:fixed` 決定（手機第二列只在自身容器內橫向捲動）。
    """
    with st.container(key=KEY_NAV):
        note = (PREVIEW_BANNER_NOTE if vm.is_fake else REAL_PREVIEW_BANNER_NOTE) if vm.banner_text else ""
        st.markdown(top_status_row_html(vm.banner_text, note, note_hidden_on_mobile=not vm.is_fake), unsafe_allow_html=True)
        st.radio("導覽", PAGE_IDS, key=KEY_PAGE, horizontal=True,
                 format_func=lambda p: PAGE_LABELS[p], label_visibility="collapsed")
