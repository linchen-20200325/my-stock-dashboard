"""New UI2 Preview 殼：五頁頂部兩列導覽（DEC-146）＋派發。**一律走 Real-data Preview（唯讀）**。

session key 僅限 `ui2_` 前綴的純 UI 狀態（目前頁、標的頁模式、日 K 期間）；⛔ 寫任何投資狀態 key。
資料來源：`src.services.ui2.real_feed.read_real_snapshot`（唯讀；每 rerun 讀一次、四頁共用）→ `real_canonical`（純）→ 既有 VM builder。
⛔ 不觸發更新、不呼叫 producer、⛔ 把整包 session_state 傳出去。

No-Fake（客戶永久裁示 R23.177）：本殼**只有一條資料路徑＝Real**。
- ⛔ 沒有 FAKE／示意資料分支；沒有任何 query／session／env／dev flag 能切到非 Real 來源。
  舊 session 殘留的 `ui2_feed`（例如 `fake`）、`?ui2_dev=1`、`?feed=fake`、`?ui2_scenario=…` 一律**不影響**畫面（本殼不讀它們）。
- ⛔ 沒有「開發／測試工具」面：資料來源／場景／帳戶示意態的切換控制已移除（產品畫面不得有任何 FAKE 控制）。
  自動化測試需要的合成輸入只存在於測試夾具目錄（不在產品樹內），由測試自己的 launcher 注入；產品檔不得載入。
- Real 讀取整體失敗只降級顯示固定警示（#1204），⛔ 不退回其他來源。
- `ui2_dev` 從來不是登入／授權證據；現在連畫面開關也不是（守衛 `check_ui2_dev_not_auth`、`T_new_9`）。
"""
from __future__ import annotations

from datetime import datetime
import struct
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import streamlit as st

from shared.ui2_contract.return_keep import valid_origin
from shared.ui2_contract.pages import FEED_REAL, P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET, PAGE_IDS, PAGE_LABELS
from src.services.ui2.holdings_vm import get_holdings_page_vm
from src.services.ui2 import release_display as _RD
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm
from src.services.ui2.real_feed import read_real_snapshot
from shared.ui2_contract.text import REAL_FEED_DEGRADED_TEXT, REAL_PREVIEW_BANNER_NOTE
from src.ui2.components.html import degraded_notice_html, real_mobile_note_html, top_status_row_html
from src.ui2.shell.css import CSS, LOCAL_LOOKUP_RESULT_STYLE
from src.ui2.views import VIEWS
from src.ui2.views.market import KBAR_DAYS_DEFAULT, KBAR_DAY_OPTIONS, kept_kbar_days
from src.ui2.views.target import kept_target_mode, render_with_local_lookup

def _release_now() -> "datetime | None":
    """發布時效顯示用的評估瞬間（台北 tz-aware）。**全 UI2 唯一讀時鐘處**（VM／契約層保持純函式，`now` 由此注入）；
    旗標 `RELEASE_AXIS_DRAFT` 關（預設）＝不讀時鐘、回 None＝VM 逐位元不變。"""
    if not _RD.RELEASE_AXIS_DRAFT:
        return None
    try:
        return datetime.now(ZoneInfo("Asia/Taipei"))
    except (ZoneInfoNotFoundError, OSError, ValueError, struct.error):   # 降級邊界（G1 c7617314231）：缺 tzdata（ZoneInfoNotFoundError）／tz 檔讀取失敗（OSError）／鍵非法（ValueError）／TZif 標頭截斷（struct.error；G1 c7618578738） ⇒ 不顯示發布時效句，⛔ 整頁拋例外；⛔ 記錄例外原文
        return None


KEY_PAGE = "ui2_page"
KEY_NAV = "ui2_nav"          # container key（CSS 錨點 `.st-key-ui2_nav`；非 session_state）
KEY_STATUS = "ui2_status"    # 狀態列 container key（CSS 錨點 `.st-key-ui2_status`）
KEY_NAVTOOLS = "ui2_navtools"        # 導覽工具區 container key（桌機左欄底部；手機隱藏）
KEY_DARK = "ui2_dark"                # 暗色切換（原生 st.toggle；純 UI 狀態；預設＝明亮；session 內記憶；網址 `theme` 白名單鏡像見 `_theme_from_url_is_dark`）
#: 明暗主題的網址鏡像（R7-THEME-IMPL；客戶核准 #1199 c7480537551 ①）：**唯一**允許的網址參數鍵，值域精確 `dark`／`light`，**只影響外觀**。
THEME_PARAM = "theme"
THEME_DARK = "dark"

#: 暗色首繪變數（與 `css.py` 的 `.stApp:has(.st-key-ui2_dark input:checked){…}` 逐值相同；`tests/test_ui2_theme_url.py` 守衛兩處數值相等，防漂移）。
DARK_FIRSTPAINT_CSS = "<style>.stApp{--ui2-bg:#0D1420;--ui2-panel:#162233;--ui2-fg:#E8EEF6;--ui2-fg2:#9CAFC4;--ui2-accent:#60A5FA;--ui2-link:#60A5FA;--ui2-line:#2A3B52;--ui2-nav-bg:#162233;--ui2-nav-fg:#E8EEF6;--ui2-nav-line:#2A3B52;--ui2-up:#FF7B7B;--ui2-down:#4ADE80;--ui2-k-up:#ef5564;--ui2-k-down:#25be87;--ui2-k-flat:#9aaec0;--ui2-warn:#FBBF24;--ui2-err:#FF7B7B;--ui2-unk:#9CAFC4}</style>"
#: U2 草稿開關（**draft 預設關**＝與先前逐位元相同，不寫任何新 session 值）。開啟後：非標的頁記住「來源頁」（只寫客戶核准的
#: 客戶核准的具名鍵 `ui2_ret_origin`；值經 `valid_origin` 白名單），標的頁於有合法來源時顯示「返回」鈕回該頁（保留的篩選條件由既有三把鍵還原）。
#: ⛔ 跳轉不帶持有代號、⛔ 不新增第五把鍵、⛔ 不入網址／持久化／log／外送、⛔ 自動取數／AI。本人 Visual／Copy Gate 核准後才翻開。
RETURN_BACK_DRAFT: bool = False
#: G9 要求本檔自有頂層 `ui2_` 常數（與 `shared/ui2_contract/return_keep.py::KEEP_RET_ORIGIN` 同值，測試釘相等；客戶核准的四把具名鍵之一）。
KEY_RET_ORIGIN = "ui2_ret_origin"
KEY_RETURN_BACK = "ui2_return_back"    # 「返回」鈕 widget key（非自訂 session 值）
RETURN_BACK_LABEL_DRAFT = "← 返回"      # ⛔ 草稿字樣（Copy Gate 待核）；實際按鈕字樣＝本字樣＋既有頁名
#: U2 擴充草稿「跳轉」開關（**預設關**＝與先前逐位元相同）。開啟後：📊／💼／👤 頁多一顆按鈕前往 🎯 標的頁；來源頁沿用上方
#: `RETURN_BACK_DRAFT` 的 `ui2_ret_origin`（需同時開）。⛔ 跳轉不帶任何標的／持有代號、⛔ 不新增 session 鍵（只寫既有導覽鍵）、⛔ 不入網址。
JUMP_TARGET_DRAFT: bool = False
KEY_JUMP_TARGET = "ui2_jump_target"    # 「前往標的」鈕 widget key（非自訂 session 值）
JUMP_TARGET_LABEL_DRAFT = "前往 🎯 標的"   # ⛔ 草稿字樣（Copy Gate 待核）
_JUMP_FROM_PAGES = (P4_MARKET, P4_HOLD, P4_ME)
KEY_NAV_COLLAPSED = "ui2_nav_collapsed"      # 桌機左欄收合（原生 st.toggle；純 UI 狀態；預設＝展開）
KEY_TARGET_MODE = "ui2_target_mode"    # 🎯 標的頁模式（widget 在 views/target.py；須與該檔常數相同）
KEY_KBAR_DAYS = "ui2_kbar_days"        # 📊 日 K 期間（widget 在 views/market.py；須與該檔常數相同；純 UI 狀態）
#: 舊版「資料來源」session key。**本殼不再讀它**（只有 Real 一條路徑）；常數只留給入口 `app_ui2.py` 把舊 session 的殘留值
#: （例如 `fake`）無條件正規化為 `FEED_REAL`，以及測試釘死兩處同名。⛔ 用它做任何分支。
KEY_FEED = "ui2_feed"


def _go_back(origin: str) -> None:
    """on_click 回呼（widget 建立之前執行，可改 `ui2_page`）：只接受白名單頁；⛔ 帶任何標的／持有代號。"""
    if valid_origin(origin) is not None and origin != P4_TARGET:
        st.session_state[KEY_PAGE] = origin


def _go_jump(dest: str) -> None:
    """on_click 回呼：只接受 🎯 標的頁；⛔ 帶任何代號／參數。"""
    if dest == P4_TARGET:
        st.session_state[KEY_PAGE] = P4_TARGET


def _render_jump(page: str) -> None:
    """U2 擴充草稿（`JUMP_TARGET_DRAFT` 開才呼叫）：📊／💼／👤 頁畫「前往標的」鈕；其他頁不畫。"""
    if page in _JUMP_FROM_PAGES:
        st.button(JUMP_TARGET_LABEL_DRAFT, key=KEY_JUMP_TARGET, on_click=_go_jump, args=(P4_TARGET,))


def _track_origin_and_back(page: str) -> None:
    """U2 草稿（`RETURN_BACK_DRAFT` 開才呼叫）：非標的頁→記來源頁；標的頁→有合法來源才畫「返回」鈕。"""
    if page != P4_TARGET:
        if valid_origin(page) is not None:
            st.session_state[KEY_RET_ORIGIN] = page
        return
    origin = valid_origin(st.session_state.get(KEY_RET_ORIGIN))
    if origin is not None and origin != P4_TARGET:
        st.button(RETURN_BACK_LABEL_DRAFT + PAGE_LABELS[origin], key=KEY_RETURN_BACK, on_click=_go_back, args=(origin,))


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
    days = st.session_state.get(KEY_KBAR_DAYS, kept_kbar_days())      # R7：widget 尚未建立（剛回到本頁）＝用保留值
    if isinstance(days, int) and not isinstance(days, bool) and days in KBAR_DAY_OPTIONS:
        return days
    st.session_state[KEY_KBAR_DAYS] = KBAR_DAYS_DEFAULT
    return KBAR_DAYS_DEFAULT


def _theme_from_url_is_dark() -> bool:
    """首次 run 讀網址 `theme`：**恰一個值且精確等於 `dark`** 才是暗色；缺值、`light`、空字串、大小寫不符、含空白、多值（含重複同值）、
    非法字串、讀取失敗一律＝明亮。⛔ 回顯原始值（不進任何輸出／log）；⛔ 讀其他參數；⛔ 影響頁面、資料、Real 來源或任何非外觀行為。"""
    try:
        vals = st.query_params.get_all(THEME_PARAM)
    except Exception:  # noqa: BLE001 — 取不到＝視為沒帶（明亮）
        return False
    return len(vals) == 1 and vals[0] == THEME_DARK


def _mirror_theme_to_url() -> None:
    """使用者切換暗色時的單向寫回（`st.toggle(on_change=…)`）：暗色→`theme=dark`；明亮→**刪除** `theme`（不寫 `theme=light`；乾淨網址＝預設）。
    只增刪 `theme` 一鍵，其他既有參數原樣保留；寫入失敗不擋畫面。⛔ 讀／寫其他參數；⛔ 帶任何資料。"""
    try:
        if st.session_state.get(KEY_DARK) is True:
            if st.query_params.get_all(THEME_PARAM) != [THEME_DARK]:
                st.query_params[THEME_PARAM] = THEME_DARK
        elif THEME_PARAM in st.query_params:
            del st.query_params[THEME_PARAM]
    except Exception:  # noqa: BLE001
        pass


def run(diag_check=None, lookup_input: bool = False, local_lookup=None, market_day=None, holdings=None) -> None:
    """五頁殼層（**一律 Real-data Preview**）。`holdings`（個人持股唯讀接入；L6 注入的 `HoldingsPanel` 或 None；末位新增參數）只影響 💼／👤 兩頁，
    `None`＝與沒有這個功能逐位元相同（未設定態的 panel 亦同）；⛔ 本殼不讀 secrets／cookie、不處理授權；網址參數只有 `theme`（白名單 dark／light，僅外觀；見 `_theme_from_url_is_dark`），其餘 query 一律不影響畫面。`market_day`（R23.162 O-1a；L6 注入的 callable 或 None）只傳給市場頁。`lookup_input`（旗標 `ui2_lookup_input`／`UI2_LOOKUP_INPUT`）**單獨**為 True 時不改畫面（Q2；見下方標的頁派發註解）；原三個參數的順序與預設不變（`market_day` 是 R23.162 精確新增的末位參數）。"""
    if KEY_DARK not in st.session_state:       # 首次 run、widget 建立之前：依網址白名單決定初始主題（之後以 session 為準，不再讀網址）
        st.session_state[KEY_DARK] = _theme_from_url_is_dark()
    # 暗色首繪（W-PROD-DARK-FIRSTPAINT-FIX）：`css.py` 的暗色規則靠 `:has(.st-key-ui2_dark input:checked)`，要等 toggle 進 DOM 才生效，
    # 暗色分享連結因此先閃明亮底。此處以 session 值在**同一個** CSS 元素內直接給暗色變數（不加新元素、不動版面）；明亮／回明亮＝不輸出。
    st.markdown(CSS + (DARK_FIRSTPAINT_CSS if st.session_state[KEY_DARK] is True else ""), unsafe_allow_html=True)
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
    _now = _release_now()
    _nkw = {} if _now is None else {"now": _now}     # 旗標關＝不帶新參數（呼叫形狀與既有逐字相同）
    if holdings is None or not holdings.configured:      # 預設路徑（含未設定態）：與個人持股唯讀接入加入之前逐字相同（同一個呼叫點、同一組參數）
        vm = get_real_page_vm(st.session_state[KEY_PAGE], snap,
                              mode=st.session_state.get(KEY_TARGET_MODE, kept_target_mode()), **_nkw)
    else:                     # 只有 panel 已設定時才走這裡（且只有 💼／👤 的結果不同）（`get_holdings_page_vm` 其餘情形直接委派 `get_real_page_vm`）
        vm = get_holdings_page_vm(st.session_state[KEY_PAGE], snap, holdings.read,
                                  mode=st.session_state.get(KEY_TARGET_MODE, kept_target_mode()), operable=holdings.operable,
                                  **_nkw)
    # 頂部兩列導覽（fixed；DOM 順序＝Tab 順序最先）。第一列含資料模式標示（Real-data Preview（非正式 production default））。
    _render_nav(vm)
    page = st.session_state[KEY_PAGE]
    if RETURN_BACK_DRAFT:
        _track_origin_and_back(page)
    if JUMP_TARGET_DRAFT:
        _render_jump(page)
    if degraded:         # 導覽之後、第一屏內容之前；五頁相同
        st.markdown(degraded_notice_html(REAL_FEED_DEGRADED_TEXT), unsafe_allow_html=True)
    if vm.banner_text and not degraded:   # 手機 Real 揭露小字（桌機 CSS 隱藏；降級態不輸出：該句指向卡片，降級時卡片數值已隱藏）；文字＝橫幅旁註同一常數
        st.markdown(real_mobile_note_html(REAL_PREVIEW_BANNER_NOTE), unsafe_allow_html=True)
    if page == P4_DATA:      # 🔌 連線診斷：唯一注入點（只傳給資料頁；其他頁 render 簽名不變）
        VIEWS[page](vm, diag_check=diag_check)
    elif page == P4_TARGET and local_lookup is not None:    # 本機日K檔查詢（opt-in；優先於僅代號輸入；不經 VIEWS）
        render_with_local_lookup(vm, local_lookup)
    elif page == P4_MARKET and market_day is not None:   # R23.162 O-1a「大盤當日資料」（opt-in；L6 注入；只傳給市場頁；本殼只有 Real 一條路徑（R23.177 No-Fake），原 R23.169「僅 Real 軸」條件因 FAKE 軸已移除而恆成立；None＝既有路徑）
        VIEWS[page](vm, market_day=market_day)
    elif page in (P4_HOLD, P4_ME) and holdings is not None and holdings.configured:   # 個人持股唯讀接入：只把 panel 傳給 💼／👤（可選元件；未設定態 view 零輸出）
        VIEWS[page](vm, holdings=holdings)
    else:   # Q2（R23.146 方案 i）：單獨 `lookup_input is True`（沒有 `local_lookup` 注入）**不再**多一個可輸入、可按、但不取數的「查詢」——
        #         一律走既有 VIEWS（旗標關畫面：disabled 搜尋框＋「尚未開放查詢」）；輸入框與「查詢」鈕只在 `local_lookup` 注入的本機取數模式才出現。
        VIEWS[page](vm)


def _render_nav(vm) -> None:
    """R6-UI-S1 導覽（客戶核准 #1199 c7471280909；取代 DEC-142／146 頂部兩列；⛔ JS／Drawer／外部儲存）。

    桌機＝左側固定五頁導覽（可收合；`ui2_nav_collapsed`）；手機＝頂端狀態列＋其下五格導覽（無橫捲）；位置與外觀全由 CSS 決定（同一份 DOM）。
    狀態列（`ui2_status`）＝Active Sheet｜資料模式標示（Real-data Preview）｜帳號入口狀態（Sheet／帳號為固定占位的 Capability `⬜ 尚未提供`，非互動）
    ＋「暗色」切換（原生 st.toggle `ui2_dark`；預設明亮；R7-THEME-IMPL：首次 run 依網址 `theme` 白名單決定初值，切換時單向鏡像回網址 `theme`——刷新與分享連結可保留；仍不引入 cookie／localStorage／JS）。
    導覽 container（`st-key-ui2_nav`）內仍是 `st.radio`（key=`ui2_page`；原生 radiogroup／checked＝當前頁語意、方向鍵切換、Tab 進出；AppTest 可切頁）。
    新增的兩個 session key（`ui2_dark`／`ui2_nav_collapsed`）只是純 UI 偏好；⛔ 投資狀態。狀態列不讀 `ui2_account`／`ui2_dev`／query／session。
    """
    with st.container(key=KEY_NAV):
        st.radio("導覽", PAGE_IDS, key=KEY_PAGE, horizontal=True,
                 format_func=lambda p: PAGE_LABELS[p], label_visibility="collapsed")
        with st.container(key=KEY_NAVTOOLS):
            st.toggle("收合導覽", key=KEY_NAV_COLLAPSED)
    # DOM 順序：導覽在前（Tab 序列最先進導覽；狀態列內的暗色切換在其後）；位置全由 CSS fixed 決定
    with st.container(key=KEY_STATUS):
        note = REAL_PREVIEW_BANNER_NOTE if vm.banner_text else ""
        st.markdown(top_status_row_html(vm.banner_text, note, note_hidden_on_mobile=True), unsafe_allow_html=True)
        st.toggle("暗色", key=KEY_DARK, on_change=_mirror_theme_to_url)
