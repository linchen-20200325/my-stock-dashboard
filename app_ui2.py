"""New UI2 Preview 的 `streamlit run` 入口（L6）—— 只接 `src.ui2`。

    streamlit run app_ui2.py

⚠️ 這是 **Preview 入口**，不是 production default：`app.py` 不引用本檔、不加路由、不加 `?ui=2`
（Architecture Gate §7／§8；Cutover 另走 Gate）。**一律以 Real-data Preview（唯讀）呈現**
（客戶 D2=A，#1199 comment 7052908287；客戶永久裁示 R23.177 No-Fake：產品零假資料）。
Real 缺值如實顯示（⬜／STALE），⛔ 不自動 fallback 到任何其他來源；⛔ 沒有任何 query／session／env／dev flag 能切到非 Real
（`?ui2_dev=1`、`?feed=fake`、舊 session 殘留的 `ui2_feed` 等一律不影響畫面）。本檔在殼的進入呼叫之前，**無論殘留值為何**
（任何 ≠ Real 的值：fake／空字串／None／非字串）一律把舊 session 的 `ui2_feed` 正規化為 Real；已是 Real 就不重寫（避免每次 rerun
都寫 session）。殼本身也不讀該 key。

⛔ 本檔不得 import `app.py`／Legacy UI（`src.ui.*`、`src.ui_v2`）。
`st.set_page_config()` 必須是第一個 Streamlit 呼叫（host 設定，不屬頁面邏輯）。
入口放 repo 根以避開 `sys.path` 問題（Gate §7.2）。
"""
import os

import streamlit as st

st.set_page_config(page_title="New UI2 Preview", page_icon="🧪", layout="wide")

from src.services.connection_diag_service import run_connection_check  # noqa: E402  (唯一允許的非 src.ui2 import；#1110 D-T2)
from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence  # noqa: E402  (第二個精確例外；M2 本機日K查詢＋研究證據，R23.52 U2／R23.61／R23.97)
from src.ui2.shell import run  # noqa: E402
from src.ui2.shell.app import FEED_REAL, lookup_flag_on  # noqa: E402  (常數取自 src.ui2；與 shared.ui2_contract.pages.FEED_REAL 同值，測試釘相等)

# No-Fake（R23.177）：**值比較式、與殘留值內容無關**的正規化——舊 session 殘留的 `ui2_feed`（例如 "fake"／"FAKE"／""／None／非字串）
# 凡 ≠ Real 一律覆寫，不存在「使用者已選的非 Real 值」這種合法狀態（殼也不讀此 key；這一步只是不讓殘留值留在 session）。
# 已是 Real 就不寫：維持 d2a 以來「首跑之後 Real 模式 0 次 session 寫入」的既有保證（test_runtime_real_mode_writes…）。
if st.session_state.get("ui2_feed") != FEED_REAL:
    st.session_state["ui2_feed"] = FEED_REAL



def _read_lookup_flag() -> bool:
    """標的頁股票代號輸入的功能開關（預設關）。來源：st.secrets 鍵 `ui2_lookup_input`，否則環境變數 `UI2_LOOKUP_INPUT`；
    值 '1'／'true' 才開（判讀見 `lookup_flag_on`）。任何讀取失敗＝視為該來源不存在（不會因失敗而開啟）。
    ⛔ 不使用 `?ui2_dev`（它不是授權）；開關只經參數注入 L5，L5 自己不讀 secrets／環境。"""
    try:
        if "ui2_lookup_input" in st.secrets:
            return lookup_flag_on(st.secrets["ui2_lookup_input"])
    except Exception:  # noqa: BLE001 — 無 secrets 檔／讀取失敗＝該來源不存在
        pass
    try:
        return lookup_flag_on(os.environ.get("UI2_LOOKUP_INPUT"))
    except Exception:  # noqa: BLE001
        return False


def _read_local_ohlcv_opt_in() -> bool:
    """本機查詢（M2 本機日K檔；R23.136 本機 FinMind 帳號）的 opt-in（預設關）：**兩個環境變數任一有效才開**（單一函式、單一注入點）——
    ① `UI2_LOCAL_OHLCV_DIR` 已設且去除空白後非空（日K檔目錄；行為與原本逐字相同）；② `UI2_LOCAL_FINMIND` 精確等於 `"1"`（本機 FinMind 帳號）。
    非安全隔離證明；L3 仍自行驗證（旗標互斥、loopback、非託管、憑證皆在 L3；兩旗標同時設定＝L3 fail closed）；值本身此處不使用、不記錄。
    ⛔ callable 存在不是 opt-in；⛔ 不使用 secrets／`?ui2_dev`；⛔ 這裡**不讀、不轉傳憑證**（只有旗標；token 只在 L3 讀注入的環境）。
    只有憑證沒有旗標＝不開；只有 CSV 旗標＝不開 FinMind。任何讀取失敗＝關。"""
    try:
        v = os.environ.get("UI2_LOCAL_OHLCV_DIR")
        if v is not None and v.strip() != "":              # 純空白（" "、"\t"、"\n"）不是 opt-in；L3 自己仍會再驗
            return True
        return os.environ.get("UI2_LOCAL_FINMIND") == "1"   # 精確 "1"（與 L3 同一判讀；"true"／" 1"／"0"／空 一律不開）
    except Exception:  # noqa: BLE001
        return False


def _read_diag_flag() -> bool:
    """資料頁「連線診斷」的功能開關（預設關）。來源：st.secrets 鍵 `ui2_diag_enabled`，否則環境變數 `UI2_DIAG_ENABLE`；
    值 '1'／'true' 才開（判讀見 `lookup_flag_on`）。任何讀取失敗＝視為該來源不存在（不會因失敗而開啟）。
    關閉時不注入 `run_connection_check`（按鈕 disabled、不探測、不連外）。⛔ 開發面旗標不是授權，不參與判斷。"""
    try:
        if "ui2_diag_enabled" in st.secrets:
            return lookup_flag_on(st.secrets["ui2_diag_enabled"])
    except Exception:  # noqa: BLE001 — 無 secrets 檔／讀取失敗＝該來源不存在
        pass
    try:
        return lookup_flag_on(os.environ.get("UI2_DIAG_ENABLE"))
    except Exception:  # noqa: BLE001
        return False


run(diag_check=(run_connection_check if _read_diag_flag() else None), lookup_input=_read_lookup_flag(),
    local_lookup=(run_local_lookup_with_research_evidence if _read_local_ohlcv_opt_in() else None))
