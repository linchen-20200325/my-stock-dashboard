"""src/services/macro_refresh_service.py — 頁1「🚀 更新今日戰情」的**取數編排**（L3）。

T3-1（客戶 2026-09-09 裁決：頁1 的按鈕要**原地**觸發台股今日資料重抓並即時
刷新本頁，不跳轉回舊分頁）。

═══ 這是「平行路徑」，不是「重構既有的」════════════════════════════════
客戶明令**舊 7 個頁籤保留原樣** ⇒ `src/ui/tabs/**` 本階段一個字都不動。
本檔因此是 `src/ui/tabs/tab_macro.py` spinner 區塊那條路徑的**第二條路**，
兩條並存。收編舊分頁是第二階段，**尚未獲准**。

⚠️ **本檔刻意不宣稱「與 `tab_macro` 零行為變更」** —— 那句話是假的。
已知的**刻意差異**共五處（批 Z65 起；原為四處），每一處都在下面就地寫明理由：
  1. **`compute_and_store_jingqi` 帶 `df_adl is not None` 守衛**（`_step_jingqi`）
     —— `tab_macro` 沒有這個守衛，cron `scripts/update_macro_forward_test.py` 有。
     本檔跟 cron 站同一邊，理由見該處。
  2. **`compute_and_apply_market_assessment` 包在有逾時的執行緒裡**
     （`_run_with_timeout`）—— `tab_macro` 是直接同步呼叫，可以無限期卡住。
  3. **強制重抓模式不 pop 任何 session key** —— `tab_macro` 的
     `handlers._macro_session_reset()` 會 pop 14 個 key。理由見 `clear_macro_caches`。
  4. **`warroom_summary` 由本路徑自己組一份**（`STEP_WARROOM`，批 Z60）—— 舊頁是
     `section_traffic_light`（整包賦值）＋ `section_state`（就地 update）兩段**渲染期**
     寫入，本路徑不渲染那兩段，改呼叫 L3 `warroom_apply.compute_and_store_warroom_summary`
     組出「舊頁 TL 先、SS 後」的**最終結果**（等價性由 `tests/test_batch_z60.py` 釘住）。
     與舊頁不同處：(a) 指定新 dict 而非就地 update（`_writes_recorded` 以 id 量測）；
     (b) 整理不出結論 / 例外時 **pop** 既有的那份（舊頁是按更新時先 pop）；「三來源全空」
     看 session 的原始 `mkt_info` / `jingqi_info` / `cl_data`，**不**拿上一份 warroom 的
     `jingqi_avg` 退路當本輪來源（舊頁 rerun 會，那等於上一輪結論冒充今天的）；
     (c) 不寫 session `macro_state`（只有舊頁讀）；(d) 不產生舊 `section_mid` 那句
     「三環火力分級偏多被壓制」說明（只影響說明，不影響數字）；(e) `mkt_info` 沒有
     `regime` 鍵時寫 `None` —— 舊頁 TL→SS 的最終結果同樣是 `None`，但舊頁**只跑到 TL**
     的那一輪是 `'neutral'`（TL 捏的預設值）。新路徑較誠實：⛔ 不以缺值推導「中性」。
     ⚠️ 若 `STEP_MARKET` 這一輪沒成功（含逾時），組裝用的是 session **現有**的
     `mkt_info`（可能是上一輪的）—— 步驟報告會寫明。
     ⚠️ 同理，若 `STEP_APPLY` 這一輪沒成功，`cl_data` / `cl_ts` / `li_latest` 仍是 session
     **現有**的（籌碼資料與先行指標本輪未更新）—— 步驟報告同樣寫明。
  5. **系統風險上限由本路徑自己算並寫 `macro_state.json`**（`STEP_RISK_CAP`，批 Z65，客戶
     2026-10-14 題2＝A）—— 舊頁是 `section_news_ai` §十一「執行 AI 裁決」按鈕
     （`calculate_system_state` → `lock_system_state_only`）。本路徑呼叫 L3
     `risk_cap_apply.compute_and_lock_risk_cap`：同一個引擎（公式／門檻／權重一個都沒動）、
     同一支寫檔 API。輸入端的刻意差異沿用 Z64（`macro_engine_inputs` 檔頭逐條：PMI 前月取
     parquet 真正前一資料月、過期輸入不計分、PCR／外資期貨逐欄往回找、bool／字串判缺、
     薩姆送 None）。**無法計算時不寫檔**（舊頁會寫一份 fail-safe 檔）—— 保住 7 天內最近一次的
     有效上限（`MACRO_VERDICT_MAX_AGE_DAYS`），⛔ 不讓「這一輪沒資料」刪掉上一次的有效上限。
     📌 批 Z66（客戶 2026-10-16 Q2，有意識的變更）：上句「公式／門檻／權重一個都沒動」在 Z65 當天為真；
     Z66 起引擎與 `shared.signal_thresholds.M1B_M2_LEG_ENABLED = False` 同步、M1B-M2 腿停用不計分
     （新舊 UI 共用同一個引擎，兩邊一起生效）；步驟報告把它寫成「已停用、不計分」，⛔ 不算「未評估」。
     📌 AUD-C21（客戶 2026-10-16，有意識的變更）：本步驟改為**雙寫** —— 先寫新 UI 自己的
     `risk_cap_state.json`（`shared.risk_cap_policy.RISK_CAP_STATE_FILE`；新頁的上限只讀它），再把同一份內容
     寫 `macro_state.json`（舊 UI 的上限來源、`get_macro_state()` 位階第 3 順位來源，照舊）。上句「寫
     `macro_state.json`」仍屬實，只是不再是唯一的檔；逐檔結果見步驟報告與 `STEP_FILE_WRITES`。

═══ 分層（CLAUDE.md §8.2）═════════════════════════════════════════════
**L3 Service**：編排 L1 fetcher（`src.data.daily.daily_data_fetchers`）
＋ 既有 L3（`macro_fetch_orchestrator` / `macro_session_apply` / `jingqi_calc` /
`macro_trio_orchestrator` / `market_assessment_apply` / `data_registry_scanner`），
寫 `st.session_state`。**零 L4 / L5 import、零 UI 呼叫**（進度一律走
`on_event` 回呼交給呼叫端畫）。

§1 Fail Loud：每一步的成敗**逐步記錄在報告裡**，不吞、不合併、不四捨五入成
「更新完成」。部分成功**一律**回 `ok=False`（見 `MacroRefreshReport.ok`）。
報告自己被稽核**三次**，三次看的是完全不同的東西，缺一不可：
  1. `STEP_SOURCE_AUDIT` —— **收到幾個來源結論**對不對得上 `SOURCE_LABELS`。
     它**不看內容**。
  2. `STEP_CONTENT_AUDIT` —— **每一桶真的收到了什麼**（`audit_source_contents`）。
     ⚠️ 這一步是 2026-09-09 獨立 QA 抓到的洞：orchestrator 的 `ok=True`
     只代表「這個 job 沒有以例外收場」，它的 docstring 明寫
     「**判空是 caller 的事，不是本層的**」—— 而在此之前這個 caller
     一處判空都沒有，於是「7 個來源全部回空」會走成 `ok=True` ＋ 綠燈。
  3. `STEP_WRITE_AUDIT` —— **實測寫進 session 的 key** 有沒有超出
     `WRITES_SESSION_KEYS` 的對外宣告。同一天的第二個洞：那份宣告原本
     **沒有任何 production code 讀它**（只有測試 import），而畫面的
     「有更新到 / 摸不到」全部建立在它上面。
"""
from __future__ import annotations

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

import streamlit as st

from shared.fetch_monitor import has_content
from shared.macro_compute import tw_now_str
from shared.risk_cap_policy import RISK_CAP_STATE_FILE
from src.compute.macro.macro_session_patch import MACRO_PATCH_KEYS
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

# ══════════════════════════════════════════════════════════════════
# 模式
# ══════════════════════════════════════════════════════════════════
#: 正常更新：吃既有 `@st.cache_data` TTL 暖快取。
MODE_WARM: str = "warm"
#: 強制重抓：先清快取再抓（對齊舊分頁「🆕 強制重抓」的清除範圍）。
MODE_FORCE: str = "force"

# ══════════════════════════════════════════════════════════════════
# 顯示名 SSOT（呼叫端不得手抄 job key 或自己翻中文）
# ══════════════════════════════════════════════════════════════════
#: `fetch_macro_bundle` 的 job key → 畫面上的名字。
#:
#: key 一律沿用 orchestrator 自己的字串（`_jobs` 的鍵），**本檔不另立命名**。
SOURCE_LABELS: dict[str, str] = {
    "intl": "國際指數（道瓊 / 那斯達克 / 費半 / 10Y / DXY）",
    "tw": "台股大盤與匯率（^TWII / TWD=X）",
    "tech": "權值科技股（TSM / MSFT / NVDA …）",
    "inst": "三大法人買賣超（TWSE BFI82U → FinMind 補救）",
    "margin": "融資餘額（TWSE → HiStock → Wearn）",
    "adl": "市場廣度 ADL（漲跌家數比）",
    "li": "先行指標（期貨 / 選擇權 / 法人留倉）",
}

#: 取數之後的計算 / 落地步驟 → 畫面上的名字。
STEP_CLEAR: str = "clear"
STEP_FETCH: str = "fetch"
STEP_APPLY: str = "apply"
STEP_JINGQI: str = "jingqi"
STEP_TRIO: str = "trio"
STEP_MARKET: str = "market"
STEP_WARROOM: str = "warroom"
STEP_RISK_CAP: str = "risk_cap"
STEP_REGISTRY: str = "registry"
STEP_SOURCE_AUDIT: str = "source_audit"
STEP_CONTENT_AUDIT: str = "content_audit"
STEP_WRITE_AUDIT: str = "write_audit"

STEP_LABELS: dict[str, str] = {
    STEP_CLEAR: "清除快取（強制重抓模式）",
    STEP_FETCH: "並行抓取 7 個來源",
    STEP_APPLY: "寫入 session（cl_data / 先行指標 / 時間戳）",
    STEP_JINGQI: "旌旗指數（上漲佔比 5 日均）",
    STEP_TRIO: "M1B-M2 / 年線乖離 / 6 源總經快照",
    STEP_MARKET: "市場評估（mkt_info）",
    STEP_WARROOM: "紅綠燈結論（warroom_summary：燈號 / 健康分 / 位階）",
    # ~~STEP_RISK_CAP: "系統風險上限（規則引擎 → macro_state.json）",~~ —— 📌 AUD-C21（有意識的變更）：雙寫
    STEP_RISK_CAP: "系統風險上限（規則引擎 → risk_cap_state.json ＋ macro_state.json）",
    STEP_REGISTRY: "資料登錄中心掃描",
    STEP_SOURCE_AUDIT: "逐來源回報的完整性",
    STEP_CONTENT_AUDIT: "逐來源實際收到的內容（判空）",
    STEP_WRITE_AUDIT: "寫入的 session key 與對外宣告對帳",
}

#: `compute_and_apply_market_assessment` 的逾時（秒）。
#:
#: 為什麼一定要包逾時：它的備援分支是
#: `get_market_assessment(df_index=None)` → `src.data.macro.fetch_yf_ohlcv('^TWII')`
#: —— **一次真的 yfinance 取數**，而 `tab_macro` 那條路是**直接同步呼叫、
#: 沒有任何上限**（socket hang 時整頁卡死）。
_MARKET_ASSESS_TIMEOUT_S: int = 45

# ══════════════════════════════════════════════════════════════════
# 這條路徑寫得到什麼 / 摸不到什麼（**畫面誠實標示的唯一來源**）
# ══════════════════════════════════════════════════════════════════
#: **哪一步**寫得到哪些 session key（本檔的寫入宣告 SSOT）。
#:
#: 來源逐項（五個模組的 session 寫入點以 AST 掃描逐一確認，2026-09-09）：
#:   · `STEP_APPLY`    ← `MACRO_PATCH_KEYS`（9）—— L2 純函式的契約。
#:   · `STEP_JINGQI`   ← `services.jingqi_calc`
#:   · `STEP_TRIO`     ← `services.macro_trio_orchestrator`（**三個** key）
#:   · `STEP_MARKET`   ← `services.market_assessment_apply`
#:   · `STEP_WARROOM`  ← `services.warroom_apply`（批 Z60）
#:   · `STEP_RISK_CAP` ← `services.risk_cap_apply`（批 Z65）—— **0 個 session key**：
#:     它只寫檔案 `macro_state.json`（登記在 `STEP_FILE_WRITES`，見下）
#:   · `STEP_REGISTRY` ← `services.data_registry_scanner`
#: `tests/test_p01_macro_refresh.py::TestWrittenKeysMatchTheModules` 逐模組
#: AST 比對，任何一支多寫 / 少寫一個 key 而這裡沒跟著改 → 紅燈。
#:
#: ⚠️ **它是「寫得到」不是「這一輪寫了」**：`macro_trio_orchestrator` 對三個
#: 子任務各有 truthy guard（失敗的那個**不覆蓋**舊值），所以一次成功的
#: `STEP_TRIO` 可能只寫 0~3 個 key。**報告裡的「有更新到」一律以實測為準**
#: （`refresh_macro_now` 逐步量測 session 的變化），本表只負責對帳。
STEP_WRITES: dict[str, tuple[str, ...]] = {
    STEP_APPLY: MACRO_PATCH_KEYS,
    STEP_JINGQI: ("jingqi_info",),
    STEP_TRIO: ("m1b_m2_info", "bias_info", "macro_info"),
    STEP_MARKET: ("mkt_info",),
    STEP_WARROOM: ("warroom_summary",),
    STEP_RISK_CAP: (),
    STEP_REGISTRY: ("data_registry",),
}

#: **哪一步**寫得到哪些**檔案**（批 Z65）。
#:
#: ⚠️ **為什麼不塞進 `STEP_WRITES`**：`STEP_WRITES` 是 **session key** 的宣告 ——
#: 它推導出 `WRITES_SESSION_KEYS`，再被拿去做寫入對帳（`STEP_WRITE_AUDIT`，以 session
#: 物件 id 量測）與「宣稱寫得到、這一輪沒寫到」（`MacroRefreshReport.not_written_keys`）。
#: 檔案不在 session 裡，量測永遠量不到它 ⇒ 若混進去，畫面會**每一輪**都說
#: 「`macro_state.json` 這一輪沒寫到」，包括真的寫了的那一輪 —— 那是假話（§1）。
#: 這一步寫沒寫，看步驟報告（`STEP_RISK_CAP` 的 detail）。
#: ~~`STEP_RISK_CAP: ("macro_state.json",),`~~
#: 📌 AUD-C21（客戶 2026-10-16，有意識的變更，⛔ 不是漏刪）：雙寫 —— 新 UI 自己的快照檔在前（寫入順序），
#:    `macro_state.json` 照舊（舊 UI 的上限來源＋位階第 3 順位來源，AUD-C22 不動）。
STEP_FILE_WRITES: dict[str, tuple[str, ...]] = {
    STEP_RISK_CAP: (RISK_CAP_STATE_FILE, "macro_state.json"),
}

#: 本路徑**可能**寫入的 session key 全集。
#:
#: ⚠️ **2026-09-09 改為由 `STEP_WRITES` 推導，不再手抄一份。**
#: 修前它是一份獨立的字面清單，而**沒有任何 production code 讀它**
#: （只有測試 import）—— 一個沒人用的宣告就是下一個會漂掉的宣告
#: （§8.2.A.0 規則 2/3 講的正是這件事）。現在它有兩個真實用途：
#:   1. `refresh_macro_now` 拿它跟**實測寫入**對帳（`STEP_WRITE_AUDIT`）——
#:      寫到了沒宣告的 key ＝ 這份宣告過期，當場記成失敗；
#:   2. `MacroRefreshReport.not_written_keys` 用它算出「宣稱寫得到、
#:      但這一輪沒寫到」，讓每一個宣告的 key 都落在畫面的某一份清單裡。
WRITES_SESSION_KEYS: tuple[str, ...] = tuple(dict.fromkeys(
    _k for _ks in STEP_WRITES.values() for _k in _ks))


@dataclass(frozen=True)
class UntouchedBlock:
    """一個**這條路徑碰不到**的畫面區塊。

    ⚠️ 這份清單存在的理由（§1）：使用者按了「更新今日戰情」之後，**沒有更新到
    的東西如果留白，看起來就跟更新過一模一樣**。那是最便宜的一種說謊 ——
    畫面沒有寫任何假數字，卻讓人以為整頁都是今天的。

    Attributes:
        label: 畫面上那一塊叫什麼（使用者看得懂的名字，不是 session key）。
            ⚠️ **不要在 label 裡寫 Markdown 粗體**：呼叫端已經整段包 `**`，
            巢狀的 `**` 會讓畫面冒出裸露的星號（本批 AppTest 實測踩過）。
        session_key: 對應的 session key；`""` = 這一塊沒有單一對應 key。
        why: 為什麼這條路徑碰不到它。
        writer: **誰才寫得到**（2026-09-09 grep 實測結果，逐項可複查）。
    """

    label: str
    session_key: str
    why: str
    writer: str


#: 本階段**確定摸不到**的區塊。每一列的 `writer` 都是 2026-09-09 對
#: `src/` ＋ `app.py` ＋ `scripts/` grep `session_state['<key>'] =` 的實測結果。
#:
#: ⚠️ **單組結論**（§-2 規則 6）：這份清單是本次實作組一次掃描的產物，
#: 沒有第二組獨立驗過。它可能**漏列**（少講一個沒更新到的區塊），
#: 但它列出來的每一項都有 grep 證據。
UNTOUCHED_BLOCKS: tuple[UntouchedBlock, ...] = (
    UntouchedBlock(
        label="今日關鍵橫幅的門檻層（④）",
        session_key="macro_alerts",
        why=("門檻層掃描（`check_macro_alerts`）掛在舊「🌍 總經」分頁的"
             "中期桶渲染裡，本路徑沒有渲染那一段，所以掃不到。"
             "本輪之後那張卡最多是「已列出急變層、門檻層未評估」，**不會變綠**"),
        writer="src/ui/tabs/macro/section_mid.py（全 repo 唯一寫入點）",
    ),
    # ⚠️ 批 Z65 刪除（有意識的修改，不是漏刪；決策：客戶 2026-10-14 題2＝A）：本處原有一列
    #    「建議持股（卡①）的「系統風險上限」那一條天花板」／`macro_state.json`／寫入點
    #    `section_news_ai.py`，說「本路徑不跑那個引擎、不寫那個檔」。那句話**在它寫下的當天為真**；
    #    Z65 起 `STEP_RISK_CAP` 會跑同一個引擎、經同一支 `lock_system_state_only` 寫這個檔
    #    （算不出來時不寫、保留 7 天內最近一次的有效上限）⇒ 這一列已不成立，整列移除。
    UntouchedBlock(
        label="新聞桶（🗞 系統性風險新聞數）",
        session_key="_macro_news_items",
        why="新聞 RSS 掃描掛在舊分頁的 News AI 區塊，本路徑不跑它",
        writer="src/ui/tabs/macro/section_news_ai.py",
    ),
    UntouchedBlock(
        label="外資期貨淨口的 `futures_net` 旗標",
        session_key="futures_net",
        why=("**全 repo 沒有任何一處寫這個 key**（實測 0 個寫入點）——"
             "⚠️ 這不是本路徑的缺口，是全站的：舊分頁按一百次也一樣。"
             "（判燈實際用的是 `li_latest['外資大小']`，那一項本路徑有更新）"),
        writer="（無）",
    ),
    UntouchedBlock(
        label="舊分頁的「已載入」旗標 `chips_loaded`",
        session_key="chips_loaded",
        why=("那是舊「🌍 總經」分頁自己的 gate 旗標。本路徑刻意不寫 —— "
             "寫了等於替另一個分頁宣稱「你的重資料已經載入」，"
             "而那頁的區塊有一半本路徑沒跑（見上面幾列）"),
        # ⚠️ 2026-09-09 更正：原本寫「app.py ＋ src/ui/tabs/tab_macro.py」。
        #    `app.py` 那一處是**註解**（一段講 `chips_loaded` 舊 bug 的說明，
        #    含一行被註解掉的賦值），AST 掃描實測 0 個寫入點 ——
        #    照原文去 `app.py` 找的人會找不到東西，然後開始懷疑這份清單。
        writer="src/ui/tabs/tab_macro.py（全 repo 唯一寫入點）",
    ),
    UntouchedBlock(
        label="舊分頁的兩份畫圖快照 `intl_snap` / `ma_snap`",
        session_key="intl_snap / ma_snap",
        why="舊分頁渲染期才產生的繪圖中繼資料，與本頁的卡片無關",
        writer="src/ui/tabs/tab_macro.py（intl_snap）／macro/section_mid.py（ma_snap）",
    ),
)


# ══════════════════════════════════════════════════════════════════
# 報告
# ══════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class SourceResult:
    """單一資料來源（`fetch_macro_bundle` 的一個 job）的結論。"""

    name: str
    ok: bool
    detail: str = ""

    @property
    def label(self) -> str:
        """畫面顯示名。找不到就回 key 本身（**不編一個中文名**）。"""
        return SOURCE_LABELS.get(self.name, self.name)


@dataclass(frozen=True)
class SourceContent:
    """一個來源**真的收到了多少東西**。`SourceResult.ok` 管不到這件事。

    ⚠️ **這個型別存在的理由是一個實測的說謊路徑**（2026-09-09 獨立 QA）：
    `macro_fetch_orchestrator._parallel_fetch` 把**單檔失敗吞成 `None`**、
    照樣回傳整包 dict 而不拋例外，`fetch_macro_bundle` 的 `on_job_done`
    因此回報 `ok=True`。它的 docstring 自己寫著「`ok=True` **不代表資料非空**
    …**判空是 caller 的事，不是本層的**」—— 而在本型別出現之前，
    這個 caller **一處判空都沒有**。結果：4 檔全部 raise → `intl_raw` 兩個值
    都是 `None` → 報告零失敗 → `st.status` **綠燈 complete**，
    畫面還印「7 個來源與全部步驟都跑完了」。那就是 §1 的造假。

    ⚠️ **不是把 `_parallel_fetch` 改掉**：吞單檔例外是它刻意的設計
    （一檔壞不該讓整包垮），而且舊分頁與 cron 都吃那個行為。
    **判空是 caller 的責任，這個型別就是 caller 負起責任的地方。**

    Attributes:
        name: `SOURCE_LABELS` 的 key（＝ orchestrator 的 job key）。
        filled: 這一桶**真的有內容**的子項數。
        total: 這一桶**要抓幾項**（分母取自呼叫端送出去的 `*_map`，
            **不是**回傳的 dict —— 整個 job 失敗時回傳是 `{}`，
            拿它當分母會算出「0/0」這種看起來很完整的東西）。
        unit: 分母的單位（畫面上的「5/5 **檔**」）。
        missing: 沒拿到的子項名（`total == 1` 的桶不填）。
    """

    name: str
    filled: int
    total: int
    unit: str = "項"
    missing: tuple[str, ...] = ()

    @property
    def label(self) -> str:
        return SOURCE_LABELS.get(self.name, self.name)

    @property
    def empty(self) -> bool:
        """**整桶全空**（含 `total == 0`：連要抓什麼都沒有）。"""
        return self.filled <= 0

    @property
    def partial(self) -> bool:
        """拿到一部分。**這一態既不是成功也不是失敗，要單獨講。**"""
        return 0 < self.filled < self.total

    @property
    def ok(self) -> bool:
        """有沒有拿到東西。⚠️ **部分拿到也是 `True`** —— 別拿它當綠燈判準，
        綠燈要另外排除 `partial`（見 `MacroRefreshReport.partials`）。"""
        return not self.empty

    @property
    def text(self) -> str:
        """`2/4 檔` —— 「全空」與「部分空」在畫面上分得出來的那個形狀。"""
        return f"{self.filled}/{self.total} {self.unit}"

    @property
    def detail(self) -> str:
        """畫面上那一行。**全空 / 部分 / 完整三種說法，不合併。**"""
        if self.total <= 0:
            return (f"{self.text} —— **這一桶連要抓什麼都沒有**"
                    "（送進來的對照表是空的），不是「抓到 0 筆」")
        if self.empty:
            return (f"{self.text} —— **這一源回空**：沒有拋例外，"
                    "但一筆資料都沒有。畫面上這一塊是**上一輪的值**")
        if self.partial:
            return (f"{self.text} —— **只拿到一部分**"
                    + (f"（缺：{'、'.join(self.missing)}）" if self.missing else "")
                    + "；缺的那幾檔在畫面上維持上一輪的值")
        return self.text


#: UIA-02（2026-10-18）：判空規則下沉到 L0 `shared.fetch_monitor.has_content`（規則一字未改），
#: 讓「今天」頁的更新報告與「憑什麼」頁的資料體檢**用同一支判空**（兩把尺會漂開）。
#: 舊私有名保留為別名（本檔 `audit_source_contents` 照舊呼叫它；突變測試可照舊拔它）。
_has_content = has_content


def audit_source_contents(bundle: Mapping[str, Any], *,
                          intl_map: Mapping[str, Any],
                          tw_map: Mapping[str, Any],
                          tech_map: Mapping[str, Any],
                          ) -> tuple[SourceContent, ...]:
    """逐來源判空。**純函式**（不碰 session、不碰 streamlit、不重抓）。

    Args:
        bundle: `fetch_macro_bundle()` 的回傳。
        intl_map / tw_map / tech_map: 送出去的標的對照表 —— **分母的出處**。

    Returns:
        7 個 `SourceContent`，順序同 `SOURCE_LABELS`。

    七個桶的「空」長得不一樣（**依 `fetch_macro_bundle` 的回傳契約逐項判**，
    不是猜的）：
      · `intl` / `tw` / `tech` → `{名稱: DataFrame | None}`。
        `_parallel_fetch` 對失敗 / 逾時的單檔**顯式塞 `None`**，
        所以 value 全 `None` ＝ 整桶全空、部分 `None` ＝ 部分空。
      · `inst` → `dict`。orchestrator 在 FinMind rescue 也沒補到時
        **一律收斂成 `{}`**（它自己的 v19.175 P0 註解），所以 `{}` ＝ 空。
      · `margin` → `float | None`；`adl` / `li` → `DataFrame | None`。

    ⚠️ **抽成獨立純函式不是為了好看**：它是本檔唯一決定「這一輪算不算
    有拿到資料」的地方，也就是最容易被人「順手放寬」的一段
    （空的也算有吧？反正下游會 fallback）。抽出來之後
    `tests/test_p01_macro_refresh.py` 的突變測試才拔得動它。
    """
    _out: list[SourceContent] = []
    for _name, _map in (("intl", intl_map), ("tw", tw_map), ("tech", tech_map)):
        _got = bundle.get(f"{_name}_raw") or {}
        _missing = tuple(str(_k) for _k in _map if not _has_content(_got.get(_k)))
        _out.append(SourceContent(
            name=_name, filled=len(_map) - len(_missing), total=len(_map),
            unit="檔", missing=_missing))
    for _name, _val, _unit in (
            ("inst", bundle.get("inst"), "組"),
            ("margin", bundle.get("margin"), "個值"),
            ("adl", bundle.get("df_adl_raw"), "份"),
            ("li", bundle.get("df_li_a"), "份")):
        _out.append(SourceContent(
            name=_name, filled=1 if _has_content(_val) else 0, total=1,
            unit=_unit))
    return tuple(_out)


@dataclass(frozen=True)
class StepResult:
    """單一步驟（取數之後的計算 / 落地）的結論。

    `skipped=True` 的語意是「**這一步這一輪沒有條件跑**」，與 `ok=False`
    （跑了但失敗）是兩件事 —— 混在一起就分不出「沒有廣度資料所以沒算旌旗」
    與「算旌旗的時候炸了」。

    `partial=True` 是**第三種**結局：跑完了、沒失敗，但**只涵蓋一部分**
    （例：7 個來源裡有 2 個只拿到半桶資料）。它照樣不准被畫成 ✅ ——
    呼叫端的圖示與 `st.status` 收尾都要看得到它（見 `page_today._event_icon`）。
    """

    name: str
    ok: bool
    detail: str = ""
    skipped: bool = False
    partial: bool = False

    @property
    def label(self) -> str:
        return STEP_LABELS.get(self.name, self.name)


@dataclass(frozen=True)
class MacroRefreshReport:
    """一次「更新今日戰情」的完整結論。**呼叫端照這份畫，不自己判斷成敗。**"""

    mode: str
    started_at: str
    elapsed_s: float
    sources: tuple[SourceResult, ...] = ()
    steps: tuple[StepResult, ...] = ()
    contents: tuple[SourceContent, ...] = ()
    written_keys: tuple[str, ...] = ()
    popped_keys: tuple[str, ...] = ()
    cleared: tuple[str, ...] = ()
    untouched: tuple[UntouchedBlock, ...] = UNTOUCHED_BLOCKS
    #: VN1-STORE 最小 PoC（客戶 2026-10-19 裁示 A）：`STEP_RISK_CAP` 的結構化結論
    #: （`risk_cap_apply.RiskCapApplyResult`；這一步沒跑到或拋例外 ⇒ None）。
    #: 給無頭紀錄端（`risk_cap_history_service.build_record`）照實取狀態用，⛔ 不必解析步驟報告的中文 detail。
    #: 畫面不讀它；`compare=False`／`repr=False` ⇒ 報告的相等判定與顯示逐字同修前。
    risk_cap_result: Any = field(default=None, compare=False, repr=False)

    @property
    def failures(self) -> tuple[str, ...]:
        """失敗項的顯示名 ＋ 原因。**跳過的步驟不算失敗。**"""
        _out = [f"{_s.label}：{_s.detail or '（來源沒有給原因）'}"
                for _s in self.sources if not _s.ok]
        _out += [f"{_t.label}：{_t.detail or '（沒有給原因）'}"
                 for _t in self.steps if not _t.ok and not _t.skipped]
        return tuple(_out)

    @property
    def skipped(self) -> tuple[str, ...]:
        """這一輪沒有條件跑的步驟。"""
        return tuple(f"{_t.label}：{_t.detail}" for _t in self.steps if _t.skipped)

    @property
    def empties(self) -> tuple[str, ...]:
        """**整桶回空**的來源（沒有例外、但一筆資料都沒有）。

        這幾桶由 `STEP_CONTENT_AUDIT` 那一步計入 `failures`（因此 `ok=False`），
        本屬性只是把它們**單獨列得出來**給畫面用 —— 「哪幾桶空」比
        「這一輪有失敗」有用得多。
        """
        return tuple(f"{_c.label}：{_c.detail}" for _c in self.contents if _c.empty)

    @property
    def not_written_keys(self) -> tuple[str, ...]:
        """**宣稱寫得到、這一輪卻沒有寫到**的 session key。

        ⚠️ 這個屬性是 2026-09-09 獨立 QA 的第二個洞的另一半：修前
        `written_keys` 只放 `apply_macro_bundle` 的 patch（≤9 鍵），
        步驟 3~6 真的寫進去的 `jingqi_info` / `mkt_info` / `m1b_m2_info` /
        `bias_info` / `macro_info` / `data_registry` **兩份清單都不在** ——
        使用者想確認「旌旗更新了沒」，畫面上哪裡都找不到答案。
        修好 `written_keys` 之後還缺這一半：**沒寫到的也要看得見**，
        否則「不在有更新到的清單裡」會被讀成「這一頁沒有這個東西」。

        扣掉 `popped_keys`：那幾個 key 這一輪是**被刪掉**的，
        它們在畫面上有自己的一段（「刪除的 key」）。同一個 key 同時出現在
        「沒寫到」與「刪掉了」會讀成兩件互相矛盾的事。
        """
        _got = set(self.written_keys) | set(self.popped_keys)
        return tuple(_k for _k in WRITES_SESSION_KEYS if _k not in _got)

    @property
    def partials(self) -> tuple[str, ...]:
        """**只拿到一部分**的來源（例：4 檔裡 2 檔有值）。

        ⚠️ **刻意不併進 `failures`**：整桶標失敗會把「兩檔有值」講成
        「什麼都沒有」，那是往另一個方向說謊。它也**不准算成功** ——
        呼叫端的綠燈判準必須把它排除（`page_today.refresh_is_clean`）。
        """
        return tuple(f"{_c.label}：{_c.detail}" for _c in self.contents if _c.partial)

    @property
    def ok(self) -> bool:
        """**全部來源與步驟都成功**才算成功。

        ⚠️ 這裡刻意沒有「大部分成功就算成功」的門檻：
        部分成功的那一輪，畫面上會有幾格是舊的、幾格是新的，而使用者**無從分辨**。
        把它標成成功，就是讓人拿混合新舊的畫面當今天的結論（§1）。

        ⚠️ **`ok=True` 仍然不等於可以畫綠燈**：`partials`（某桶只拿到一部分）
        刻意**不**進 `failures`，所以它不會把 `ok` 打成 False。
        綠燈的判準是呼叫端的 `page_today.refresh_is_clean()`
        —— `ok` ＋ 沒有 `skipped` ＋ 沒有 `partials`，三個條件。
        """
        return not self.failures


# ══════════════════════════════════════════════════════════════════
# 寫入量測（「有更新到」是**量**出來的，不是宣告的）
# ══════════════════════════════════════════════════════════════════
def _session_fingerprint() -> dict[str, int]:
    """`st.session_state` 現在每個 key 指到**哪一個物件**（`id`）。

    為什麼存 `id` 而不是值：session 裡放的是 DataFrame 與大 dict，
    複製一份來比對又慢又會踩到 `DataFrame.__eq__` 回傳整張表的脾氣。
    本路徑呼叫的五個模組**一律是整個 key 重新賦值**
    （`st.session_state['x'] = {...}`，AST 掃描確認，2026-09-09），
    所以「物件換了」＝「這一步寫了它」。

    ⚠️ **量不到的一種寫法要講在明處**：若哪天有人改成**就地修改**
    （`st.session_state['x'].update(...)`），`id` 不變 → 這裡量不到，
    報告會**少講**一個有更新到的 key。那時要改的是這支函式，不是把它拿掉。

    ⚠️ **為什麼要重試**：`_run_with_timeout` 的 docstring 自陳「逾時之後那條
    thread **無法被殺掉**，它稍後若跑完仍可能把結果寫進 session」。也就是說
    這裡**真的可能**在迭代到一半時被另一條執行緒改動（`RuntimeError:
    dictionary changed size during iteration`）。不重試的話，那個例外會從
    `finally` 竄出去**蓋掉原本的 `TimeoutError`** —— 報告上就會把一次逾時
    說成一個看不懂的字典錯誤。重試三次仍失敗才拋（§1：不吞）。
    """
    _last: Exception | None = None
    for _ in range(3):
        try:
            return {str(_k): id(_v) for _k, _v in list(st.session_state.items())}
        except RuntimeError as _e:      # 迭代中被改 —— 逾時的 zombie thread
            _last = _e
            print(f"[總經刷新] ⚠️ session 量測撞上並行寫入，重試：{scrub_secrets(repr(_e))}")
    raise RuntimeError(
        "連續 3 次都在量測 session 時撞上並行寫入 —— "
        "多半是上一步逾時的 worker thread 還活著且正在寫 session") from _last


@contextmanager
def _writes_recorded(sink: list[str]):
    """量測這個區塊**真的寫了哪些 session key**，附加到 `sink`（去重、保序）。

    ⚠️ **`finally` 不是裝飾**：一步跑到一半才炸（例如 trio 寫完 `m1b_m2_info`
    才在 `macro_info` 那一段失敗）時，前面那個 key **已經被寫進去了**。
    不量它 ＝ 報告說「沒更新到」，而畫面上那一格其實是今天的新值 ——
    那是往另一個方向說謊。
    """
    _before = _session_fingerprint()
    try:
        yield
    finally:
        _after = _session_fingerprint()
        for _k, _v in _after.items():
            if _before.get(_k) != _v and _k not in sink:
                sink.append(_k)


# ══════════════════════════════════════════════════════════════════
# 逾時工具
# ══════════════════════════════════════════════════════════════════
def _run_with_timeout(fn: Callable[[], Any], *, timeout_s: int) -> Any:
    """在**有上限**的執行緒裡跑 `fn`，逾時就拋 `TimeoutError`。

    ⚠️ **不得寫成 `with ThreadPoolExecutor(...) as ex:`** ——
    `__exit__` 會 `shutdown(wait=True)`，也就是**等那條卡住的 thread 跑完**，
    `timeout=` 於是形同不存在。這個坑 `macro_fetch_orchestrator` 的
    「shutdown(wait=False) — 消除 `with TPE` 阻塞 7-20 分鐘的問題」註解記載過。
    這裡用 `try/finally` ＋ `shutdown(wait=False, cancel_futures=True)`。

    ⚠️ **ScriptRunContext 必須手動接到 worker thread 上**：`fn` 多半會碰
    `st.session_state`（例如 `compute_and_apply_market_assessment` 寫 `mkt_info`），
    而沒有 ctx 的 thread 讀寫 session 在 Streamlit 上會失敗 / 變成 no-op。
    接不上時（裸跑 / CI / streamlit 內部 API 改名）**照跑不誤**，
    因為那些環境本來就沒有 session runtime。

    ⚠️ **誠實揭露一個做不到的事**：逾時之後那條 thread **無法被殺掉**
    （Python 沒有這種東西）。它稍後若跑完，仍可能把結果寫進 session ——
    也就是報告說「逾時」，而下一輪 rerun 可能看到那份資料**遲到**。
    報告不會因此改口：它記錄的是「這一輪等到逾時為止沒等到」，那是實話。
    """
    _ctx = None
    try:  # noqa: SIM105 — 這一段在裸跑環境本來就會缺，不是錯誤
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        _ctx = get_script_run_ctx()
    except Exception as _e_ctx:  # noqa: BLE001
        print(f"[總經刷新] ⚠️ 取不到 ScriptRunContext（裸跑環境？）：{scrub_secrets(repr(_e_ctx))}")

    def _runner():
        if _ctx is not None:
            try:
                from streamlit.runtime.scriptrunner import add_script_run_ctx
                add_script_run_ctx(threading.current_thread(), _ctx)
            except Exception as _e_add:  # noqa: BLE001
                print(f"[總經刷新] ⚠️ ctx 掛不上 worker thread：{scrub_secrets(repr(_e_add))}")
        return fn()

    _ex = ThreadPoolExecutor(max_workers=1)
    try:
        return _ex.submit(_runner).result(timeout=timeout_s)
    finally:
        try:
            _ex.shutdown(wait=False, cancel_futures=True)
        except TypeError:          # Python < 3.9
            _ex.shutdown(wait=False)


# ══════════════════════════════════════════════════════════════════
# 快取清除
# ══════════════════════════════════════════════════════════════════
def clear_macro_caches() -> tuple[str, ...]:
    """強制重抓模式的快取清除。回傳「實際清掉了哪幾層」。

    清除範圍對齊舊分頁「🆕 強制重抓」（`src/ui/tabs/macro/handlers.py::
    _on_force_clear_click`）的**前三段**：pkl → `st.cache_data` → proxy URL cache。

    ⚠️ **這是一份刻意的重複實作，不是漏看**（§2.1 SSOT）：
    正解是讓 `handlers._on_force_clear_click` 改成呼叫本函式，但
    `src/ui/tabs/**` 在本階段**一個字都不准動**（客戶明令舊 7 頁籤保留原樣）。
    兩份會不會漂開？會 —— 所以 `tests/test_p01_macro_refresh.py::
    TestForceClearMatchesTheOldTab` 逐項比對兩邊清的東西，漂了就紅燈。
    **第二階段收編舊分頁時，第一件事就是把這份併回去。**

    ⛔ **本函式刻意不做 `_macro_session_reset()`（舊分頁的第四段）。**
    那一段會 pop 掉 14 個 session key，其中 `warroom_summary` **本路徑寫不回來**
    （唯一寫入點在 `section_traffic_light.py`，見 `UNTOUCHED_BLOCKS`）——
    清掉它等於讓使用者按一次「更新」之後，建議持股與市場位階兩張卡
    從「上一輪的舊值」變成「完全沒有」。**那不是更新，是刪資料。**
    📌 批 Z60 更正（上一段保留不刪，它在寫下的當天為真）：`warroom_summary` 現在由
    `STEP_WARROOM` 寫得回來；但本函式**仍然不做** `_macro_session_reset()` —— 那 14 個 key
    裡其餘幾個（`_last_inst` / `_ndc_hist_cache` …）本路徑一樣寫不回來，理由不變。
    `warroom_summary` 的「整理不出結論就刪」由 `STEP_WARROOM` 自己處理（見 `warroom_apply`）。
    代價：強制重抓模式下，舊值會被新值覆蓋而不是先歸零 —— 若某一源全敗，
    畫面上留的是上一輪的值。這一點由 `cl_ts` 時間戳與本報告的失敗清單承載。
    """
    _cleared: list[str] = []
    try:
        from shared.cache_layer import _pkl_clear_all
        _pkl_clear_all()
        _cleared.append("本機 pkl 快取")
    except Exception as _e:  # noqa: BLE001 — §1：出聲，不吞
        print(f"[總經刷新] pkl clear failed: {scrub_secrets(repr(_e))}")
    try:
        st.cache_data.clear()
        _cleared.append("st.cache_data")
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] st.cache_data clear failed: {scrub_secrets(repr(_e))}")
    try:
        from src.data.proxy import proxy_helper as _ph
        _ph._URL_CACHE.clear()
        _ph.reset_proxy_cache()
        _cleared.append("proxy URL / config 快取")
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] proxy clear failed: {scrub_secrets(repr(_e))}")
    print(f"[總經刷新] 🗑️ 強制重抓已清：{_cleared}")
    return tuple(_cleared)


# ══════════════════════════════════════════════════════════════════
# 主流程
# ══════════════════════════════════════════════════════════════════
def _secret(key: str) -> str:
    """讀 `st.secrets`；無 secrets.toml 時（CI / 裸跑）回空字串，不炸。"""
    try:
        return str(st.secrets.get(key) or "") if hasattr(st, "secrets") else ""
    except Exception:  # noqa: BLE001
        return ""


def _is_risk_cap_restore_failed(exc: BaseException) -> bool:
    """AUD-C25：`exc` 是不是 `risk_cap_apply.RiskCapRestoreFailed`（isinstance，不比型別名）。
    匯入失敗（連 `risk_cap_apply` 都載不進來）⇒ 不可能是它 ⇒ False，⛔ 不讓報告路徑自己再拋例外。"""
    try:
        from src.services.risk_cap_apply import RiskCapRestoreFailed
    except Exception:  # noqa: BLE001
        return False
    return isinstance(exc, RiskCapRestoreFailed)


def _utc_now():
    """`STEP_RISK_CAP` 的基準時間（帶時區的 UTC `datetime`）。獨立成函式只為讓測試能釘住時鐘。"""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def warroom_written_detail(health_missing: bool, regime_source: Any) -> str:
    """STEP_WARROOM 寫入成功時的步驟說明（純函式；QA2 S-1 回修抽出以便行為測試）。

    DEC-074 B／DEC-075 D-1(a)（2026-10-23）：健康分未評估的**原因**是「缺真實市場廣度」時，
    既有那句（「兩條腿都缺」「位階會改讀 macro_state.json」）兩半都不屬實 ⇒ 換成屬實的那句；
    其餘情形逐字照舊。⛔ 不寫「重新抓取」之類的指引（重跑不會讓代理值變成可計分）。
    📌 QA-4 S-1 連帶（2026-10-23，有意識的修改，⛔ 不是漏刪；決策者 AI 總管）：~~只在 `regime_source` 是 breadth 時才換~~ ——
    DEC-075 D-1(a) 回修（QA3 MUST-R1）起，代理廣度不計分（L0 `BREADTH_PROXY_SCORING_ENABLED` 為 False）時
    warroom 在而健康分缺 ⇒ `get_macro_state()` **不論 L2 標的原因**都判位階未評估、⛔ 不改讀 macro_state.json ⇒
    ^TWII 全滅（L2 標 `unloaded`）時舊句「位階若有可用的 macro_state.json 會改讀它」不屬實。選擇條件改與
    `get_macro_state` 的 `_wr_breadth` 同口徑；旗標開時逐字照舊。
    """
    from shared import regime_arbiter as _RA_wr
    from shared.signal_thresholds import BREADTH_PROXY_SCORING_ENABLED as _BPSE_wr
    if health_missing and (regime_source == _RA_wr.SOURCE_UNEVALUATED_BREADTH or not _BPSE_wr):
        return ("寫入 warroom_summary"
                "（⚠️ 健康分因缺真實市場廣度（漲跌家數）未評估 —— 代理估算值依 DEC-074 不計分："
                "建議持股的姿態帶與市場位階一併未評估（DEC-075，不改讀 macro_state.json）；"
                "更新資料不會改變此狀態）")
    return ("寫入 warroom_summary"
            + ("（⚠️ 健康分兩條腿都缺 → `get_macro_state()` 把這份 warroom 視同**未載入**："
               "建議持股的姿態帶算不出來；市場位階若有可用的 macro_state.json 會改讀它）"
               if health_missing else ""))


def refresh_macro_now(*, mode: str = MODE_WARM,
                      on_event: Callable[[str, Any], None] | None = None,
                      risk_cap_state_file_path: str | None = None,
                      ) -> MacroRefreshReport:
    """原地重抓今日台股 / 總經資料，並把結果寫進 `st.session_state`。

    Args:
        mode: `MODE_WARM`（吃暖快取）或 `MODE_FORCE`（先清快取再抓）。
            非這兩者一律當 `MODE_WARM`（**並在報告的 `mode` 欄照實記下傳進來的
            值**，不假裝使用者選了 warm）。
        on_event: 進度回呼 `on_event(kind, result)`，
            `kind` ∈ `{"source", "step"}`，`result` 是 `SourceResult` /
            `StepResult` **本體**（不是散開的欄位）。
            ⚠️ 傳物件不傳欄位是刻意的：呼叫端因此拿得到 `label`（顯示名 SSOT
            在本檔）與 `skipped`（跳過 ≠ 成功）。散開成 `(name, ok, detail)`
            會逼呼叫端自己查一次中文名、並且**看不到 `skipped`** ——
            那會讓「本輪沒有條件跑」在進度列上顯示成一個 ✅。
            **純顯示用**；自己拋例外不影響取數。
        risk_cap_state_file_path: `STEP_RISK_CAP` 寫 `macro_state.json` 的路徑（新 UI 的
            `risk_cap_state.json` 依 `risk_cap_state_path` 規則落在**同一目錄**）。
            None（預設，畫面呼叫端一律不傳）⇒ 呼叫方式與修前逐字相同（`compute_and_lock_risk_cap`
            用它自己的預設相對路徑）。VN1-STORE 最小 PoC（客戶 2026-10-19 裁示 A，`scripts/risk_cap_history_poc.py`）
            傳暫存目錄，讓無頭驗證**不覆寫** app 工作目錄裡的兩個狀態檔。⛔ 只改「寫到哪」，
            不改計算、不改判定、不改其餘任何步驟。

    Returns:
        `MacroRefreshReport` —— 逐來源、逐步驟的成敗，加上「這一輪寫了哪些
        session key」與「哪些區塊本路徑摸不到」。

    ⚠️ **本函式一律 `load_heavy=True`。** 頁1 的按鈕語意就是「抓今天的」，
    冷啟動輕量模式（只抓 3 個 yfinance job）是舊分頁**進頁不自動抓**那個
    設計的產物，按鈕路徑用不到它。
    """
    _t0 = time.time()
    _started = tw_now_str()
    _sources: list[SourceResult] = []
    _steps: list[StepResult] = []
    _contents: tuple[SourceContent, ...] = ()
    _cleared: tuple[str, ...] = ()

    def _emit(kind: str, result: Any) -> None:
        if on_event is None:
            return
        try:
            on_event(kind, result)
        except Exception as _e:  # noqa: BLE001 — 顯示壞掉不得擋取數
            print(f"[總經刷新] ⚠️ on_event 回呼失敗，已略過：{scrub_secrets(repr(_e))}")

    def _step(name: str, ok: bool, detail: str = "", skipped: bool = False,
              partial: bool = False) -> None:
        _r = StepResult(name=name, ok=ok,
                        detail=scrub_secrets(detail) if isinstance(detail, str) else detail,   # A-6：單一寫入點；scrub_secrets 對 str 為純字串運算、不會拋（detail 非 str 時原樣放行），故不需包 try
                        skipped=skipped,
                        partial=partial)
        _steps.append(_r)
        _emit("step", _r)

    # ── 0. 清快取（force）──────────────────────────────────────
    if mode == MODE_FORCE:
        _cleared = clear_macro_caches()
        _step(STEP_CLEAR, True, "、".join(_cleared) or "（沒有任何一層清成功）")

    # ── 1. 並行抓 7 個來源 ─────────────────────────────────────
    # ⚠️ **刻意不把 `fetch_macro_bundle` 包進 `_run_with_timeout`**：
    #   (a) 它自己已經有上限（`_AS_COMPLETED_TIMEOUT` = max(job timeout)+20s）
    #       ＋ `shutdown(wait=False, cancel_futures=True)`，會準時回來；
    #   (b) 包起來會讓 `on_job_done` 從 worker thread 被呼叫 → 呼叫端的
    #       `st.status().write()` 失去 ScriptRunContext，逐來源進度就不會出現。
    #   兩害相權：留在主執行緒。
    from src.data.daily.daily_data_fetchers import (
        fetch_adl, fetch_institutional, fetch_margin_balance, fetch_single,
    )
    from src.services.daily_checklist import INTL_MAP, TECH_MAP, TW_MAP
    from src.services.macro_fetch_orchestrator import fetch_macro_bundle

    from src.config import FINMIND_TOKEN, get_finmind_token
    _fm = (get_finmind_token() or FINMIND_TOKEN
           or os.environ.get("FINMIND_TOKEN", "") or "")

    def _on_job(name: str, ok: bool, detail: str) -> None:
        _r = SourceResult(name=name, ok=ok, detail=detail)
        _sources.append(_r)
        _emit("source", _r)

    try:
        _bundle = fetch_macro_bundle(
            load_heavy=True,
            prev_cl_data=st.session_state.get("cl_data") or {},
            fm_token=_fm, li_token=_fm,
            intl_map=INTL_MAP, tw_map=TW_MAP, tech_map=TECH_MAP,
            fetch_single=fetch_single,
            fetch_institutional=fetch_institutional,
            fetch_margin_balance=fetch_margin_balance,
            fetch_adl=fetch_adl,
            on_job_done=_on_job,
        )
        _step(STEP_FETCH, True, f"{_bundle.get('elapsed_s', 0.0):.1f}s")
        # ── 報告的自我稽核（§-2「沒查證的宣稱比沒有宣稱更危險」）──────────
        # `sources` 是由 `on_job_done` 一筆一筆長出來的。哪天回呼漏掉幾個 job
        # （回呼路徑改了、或 orchestrator 換了 job 集合），`failures` 就會
        # **少算**那幾個 —— 於是一輪其實有來源失敗的更新會被判成 `ok=True`、
        # `st.status` 收綠燈。畫面不會顯示任何錯，因為**它根本不知道有那一項**。
        # 這一步就是不讓那件事靜靜發生：對不上就據實記成一個失敗的步驟。
        _got = {_r.name for _r in _sources}
        _want = set(SOURCE_LABELS)
        if _got != _want:
            _step(STEP_SOURCE_AUDIT, False,
                  f"這一輪只收到 {len(_got)}/{len(_want)} 個來源的結論"
                  f"（缺 {sorted(_want - _got) or '無'}；"
                  f"多出 {sorted(_got - _want) or '無'}）—— "
                  "**本報告的成敗判定因此不完整**，不要當成「其餘都成功」")
        else:
            _step(STEP_SOURCE_AUDIT, True, f"{len(_got)}/{len(_want)}")
        # ── 逐來源判空（§1：看起來成功、實際沒資料 ＝ 造假）──────────────
        # 上面那個稽核比的是「收到幾個**結論**」，**它不看內容**：
        # 7 個 job 全部回報 ok=True、而 7 桶資料全是 None，它照樣給綠燈
        # （2026-09-09 獨立 QA 實測的路徑）。判空只能在這裡做 ——
        # `_parallel_fetch` 吞單檔例外是它刻意的設計，而它的 docstring 明寫
        # 「判空是 caller 的事」。**這裡就是那個 caller。**
        _contents = audit_source_contents(
            _bundle, intl_map=INTL_MAP, tw_map=TW_MAP, tech_map=TECH_MAP)
        for _c in _contents:
            _emit("content", _c)
        _empty_c = [_c for _c in _contents if _c.empty]
        _part_c = [_c for _c in _contents if _c.partial]
        _full_n = len(_contents) - len(_empty_c) - len(_part_c)
        _step(STEP_CONTENT_AUDIT,
              not _empty_c,
              (f"{_full_n}/{len(_contents)} 桶完整"
               + (f"；**全空 {len(_empty_c)} 桶**："
                  + "、".join(f"{_c.label}（{_c.text}）" for _c in _empty_c)
                  if _empty_c else "")
               + (f"；部分空 {len(_part_c)} 桶："
                  + "、".join(f"{_c.label}（{_c.text}）" for _c in _part_c)
                  if _part_c else "")),
              partial=bool(_part_c))
    except Exception as _e:  # noqa: BLE001 — 整條抓取鏈掛掉：據實回報，不假裝有資料
        print(f"[總經刷新] ❌ fetch_macro_bundle 整條失敗：{scrub_secrets(repr(_e))}")
        _step(STEP_FETCH, False, f"{type(_e).__name__}: {_e}")
        return MacroRefreshReport(
            mode=mode, started_at=_started, elapsed_s=time.time() - _t0,
            sources=tuple(_sources), steps=tuple(_steps), cleared=_cleared)

    # ── 2. 寫 session（純函式算 patch，L3 負責寫）─────────────
    # ⚠️ **步驟 2~6 每一步都量測它真的寫了哪些 session key**（`_writes_recorded`）。
    #   修前 `written_keys` 只放這一步的 patch（≤9 鍵），步驟 3~6 寫進去的
    #   `jingqi_info` / `mkt_info` / `m1b_m2_info` / `bias_info` / `macro_info` /
    #   `data_registry` **六個 key 既不在「有更新到」、也不在「沒更新到」** ——
    #   使用者想確認「旌旗更新了沒」，兩份清單都找不到（2026-09-09 獨立 QA）。
    #   **量測而不是照 `STEP_WRITES` 填**：trio 對三個子任務各有 truthy guard，
    #   一次「成功」可能只寫 0~3 個 key —— 照宣告填就會講一件沒發生的事。
    _writes: dict[str, list[str]] = {}
    _popped: tuple[str, ...] = ()
    try:
        from src.services.macro_session_apply import apply_macro_bundle
        with _writes_recorded(_writes.setdefault(STEP_APPLY, [])):
            _patch, _pops = apply_macro_bundle(
                _bundle, load_heavy=True, now_str=tw_now_str())
        _popped = _pops
        _step(STEP_APPLY, True,
              f"寫入 {len(_writes[STEP_APPLY])} 鍵 / 刪除 {len(_popped)} 鍵")
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] ❌ apply_macro_bundle 失敗：{scrub_secrets(repr(_e))}")
        _step(STEP_APPLY, False, f"{type(_e).__name__}: {_e}")

    # ── 3. 旌旗指數 ─────────────────────────────────────────────
    # ⛔ **與 `tab_macro` 刻意不同：這裡帶 `df_adl is not None` 守衛。**
    # `tab_macro.py` 是無條件 `compute_and_store_jingqi(df_adl_raw)`，
    # 而 cron `scripts/update_macro_forward_test.py` 有守衛。本檔站 cron 那邊。
    # **理由（不是風格偏好）**：`compute_and_store_jingqi(None)` **不是 no-op** ——
    # 它會掉進「大盤估算」備援（`40 + 上漲天數 × 5`）生出一個看起來正常的數字，
    # 並讓下游的 `health_partial` 由 True 變 False，也就是把「沒有廣度資料」
    # 寫成「有一個估算值、而且資料是齊的」。那是 §1 的造假，而且這個值會被
    # 前進式驗證帳本（`macro_fwd_test_store`）吃進去，**污染的是歷史紀錄**。
    _df_adl = _bundle.get("df_adl_raw")
    if _df_adl is not None:
        try:
            from src.services.jingqi_calc import compute_and_store_jingqi
            with _writes_recorded(_writes.setdefault(STEP_JINGQI, [])):
                compute_and_store_jingqi(_df_adl)
            _step(STEP_JINGQI, True, "ADL 主源")
        except Exception as _e:  # noqa: BLE001
            print(f"[總經刷新] ❌ compute_and_store_jingqi 失敗：{scrub_secrets(repr(_e))}")
            _step(STEP_JINGQI, False, f"{type(_e).__name__}: {_e}")
    else:
        _step(STEP_JINGQI, True,
              "本輪沒有 ADL 廣度資料 → **不以大盤漲跌估算一個旌旗值**"
              "（估出來的數字會被當成真的廣度，並清掉「資料不全」的記號）",
              skipped=True)

    # ── 4. M1B-M2 / 乖離 / 6 源總經 ────────────────────────────
    # 同 1：內部已有 200s 全域上限 ＋ `shutdown(wait=False)`，且它的 session
    # 寫入發生在**呼叫端執行緒**（pool 收完之後）→ 不再外包一層 thread。
    # `global_timeout_s` 不覆寫：覆寫等於在 `tab_macro` 之外多一個上限數字，
    # 而 `tests/test_p0a_key_alerts_and_spinner.py` 的上界守衛是從**預設值**解析的。
    try:
        from src.services.macro_trio_orchestrator import run_macro_trio_and_persist
        with _writes_recorded(_writes.setdefault(STEP_TRIO, [])):
            run_macro_trio_and_persist(
                tw_raw=_bundle.get("tw_raw") or {},
                fred_api_key=(os.environ.get("FRED_API_KEY")
                              or _secret("FRED_API_KEY")),
                fm_token=(os.environ.get("FINMIND_TOKEN")
                          or _secret("FINMIND_TOKEN") or _fm),
            )
        # ⚠️ 三個子任務各有 truthy guard（失敗的那個不覆蓋舊值）→ 這裡照實說
        #    寫到了幾個，不說「成功」就等於三個都更新了。
        _step(STEP_TRIO, True,
              f"寫入 {len(_writes[STEP_TRIO])}/{len(STEP_WRITES[STEP_TRIO])} 鍵"
              + ("（沒寫到："
                 + "、".join(_k for _k in STEP_WRITES[STEP_TRIO]
                            if _k not in _writes[STEP_TRIO]) + "）"
                 if len(_writes[STEP_TRIO]) < len(STEP_WRITES[STEP_TRIO]) else ""))
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] ❌ run_macro_trio_and_persist 失敗：{scrub_secrets(repr(_e))}")
        _step(STEP_TRIO, False, f"{type(_e).__name__}: {_e}")

    # ── 5. 市場評估（**會打 yfinance → 必須有上限**）───────────
    try:
        from src.services.market_assessment_apply import (
            compute_and_apply_market_assessment,
        )
        with _writes_recorded(_writes.setdefault(STEP_MARKET, [])):
            _run_with_timeout(
                lambda: compute_and_apply_market_assessment(
                    inst=_bundle.get("inst") or {},
                    tw_raw=_bundle.get("tw_raw") or {},
                    margin=_bundle.get("margin"),
                    df_adl=_df_adl),
                timeout_s=_MARKET_ASSESS_TIMEOUT_S)
        _step(STEP_MARKET, True, f"寫入 {len(_writes[STEP_MARKET])} 鍵")
    except Exception as _e:  # noqa: BLE001 — 含 TimeoutError
        print(f"[總經刷新] ❌ 市場評估失敗 / 逾時：{scrub_secrets(repr(_e))}")
        _step(STEP_MARKET, False,
              f"{type(_e).__name__}: {_e or f'超過 {_MARKET_ASSESS_TIMEOUT_S}s'}")

    # ── 5b. 紅綠燈結論 warroom_summary（批 Z60，RA-1）─────────────
    # ⚠️ **順序是故意的**：放在市場評估之後（要吃本輪的 `mkt_info`）、資料登錄中心之前
    #   （registry 掃描的旌旗那一列走 `load_section_inputs` 的 warroom 退路，
    #   要讓它看到**本輪**的 warroom，不是上一輪的）。
    # ⚠️ 刪除也要記：`compute_and_store_warroom_summary` 整理不出結論 / 拋例外時會
    #   pop 既有的那份 —— 「有沒有被刪」用**量**的（前後比對 key 在不在），不靠回傳值，
    #   因為拋例外的那一條根本沒有回傳值。
    _market_ok = any(_t.name == STEP_MARKET and _t.ok for _t in _steps)
    _stale_inputs_note = ("" if _market_ok else
                          "；⚠️ 市場評估這一輪沒有成功（含逾時），組裝用的是 session **現有**的"
                          " `mkt_info`（可能是上一輪的值）")
    # 📌 批 Z60 QA：`STEP_APPLY` 失敗時，它負責的 `MACRO_PATCH_KEYS`（`cl_data` / `cl_ts` /
    #   `li_latest` …）沒被本輪覆蓋；`apply_macro_bundle` 是先算整份 patch（純函式）再一次
    #   `update`，算的時候炸 ⇒ 一個 key 都沒寫。這一步照樣會吃 session 現有的那兩份輸入
    #   （`load_section_inputs` 讀 `cl_data` 與 `li_latest`；後者是外資期貨與韭菜指數的來源）
    #   —— 與上面市場評估同構，同樣據實揭露。
    _apply_ok = any(_t.name == STEP_APPLY and _t.ok for _t in _steps)
    _stale_inputs_note += ("" if _apply_ok else
                           "；⚠️ 寫入 session（cl_data / 先行指標 / 時間戳）這一輪沒有成功："
                           "籌碼資料（`cl_data`）與先行指標（`li_latest`：外資期貨、韭菜指數的來源）"
                           "本輪未更新，組裝用的是 session **現有**的那兩份（可能是上一輪的值，或根本沒有）")
    _wr_had = "warroom_summary" in st.session_state
    try:
        from src.services.warroom_apply import compute_and_store_warroom_summary
        with _writes_recorded(_writes.setdefault(STEP_WARROOM, [])):
            _wr_res = compute_and_store_warroom_summary()
        if _wr_res.written:
            # DEC-074 B／DEC-075 D-1(a)（2026-10-23）：健康分未評估的**原因**是「缺真實市場廣度」時，
            #   下面那句既有說明（「兩條腿都缺」「位階會改讀 macro_state.json」）兩半都不屬實 ⇒ 換成屬實的那句；
            #   其餘情形逐字照舊。⛔ 不寫「重新抓取」之類的指引（重跑不會讓代理值變成可計分）。
            _step(STEP_WARROOM, True,
                  warroom_written_detail(
                      _wr_res.health_missing,
                      (st.session_state.get("warroom_summary") or {}).get("regime_source"))
                  + _stale_inputs_note)
        else:
            _step(STEP_WARROOM, True,
                  f"{_wr_res.reason}"
                  + ("；**已刪除上一份 warroom_summary**（不讓上一輪的結論冒充今天的）"
                     if _wr_res.popped else "")
                  + _stale_inputs_note,
                  skipped=True)
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] ❌ compute_and_store_warroom_summary 失敗：{scrub_secrets(repr(_e))}")
        _step(STEP_WARROOM, False, f"{type(_e).__name__}: {_e}" + _stale_inputs_note)
    finally:
        if _wr_had and "warroom_summary" not in st.session_state:
            _popped = tuple(dict.fromkeys((*_popped, "warroom_summary")))

    # ── 5c. 系統風險上限 → macro_state.json（批 Z65，F5）───────────────
    # ⚠️ **順序是故意的**：引擎要吃前序步驟寫好的 session —— `macro_info` / `bias_info` /
    #   `m1b_m2_info`（STEP_TRIO）、`li_latest`（STEP_APPLY：PCR／外資期貨）、`mkt_info`
    #   （STEP_MARKET：指數是否跌破 MA5）—— 所以排在它們與 WARROOM 之後；排在 REGISTRY 之前，
    #   是為了不動 Z60 定下的「WARROOM 緊接在 REGISTRY 前一段」之外的任何相對順序
    #   （registry 掃描不讀本步驟的任何產出）。
    # ⚠️ 本步驟**不寫 session**（`STEP_WRITES[STEP_RISK_CAP] == ()`），只寫檔
    #   （`STEP_FILE_WRITES`）。仍包 `_writes_recorded`：哪天它開始寫 session，寫入對帳會當場抓到。
    # 📌 批 Z65 QA：TRIO 是否寫齊以**實際量到的寫入**判定（三個子任務各有 truthy guard，
    #   步驟 `ok=True` 不代表三個 key 都更新了）；沒寫齊 ⇒ 揭露本輪用的是 session 既有的哪幾個值。
    _trio_written = _writes.get(STEP_TRIO, [])
    _trio_missing = [_k for _k in STEP_WRITES[STEP_TRIO] if _k not in _trio_written]
    _trio_ok = len(_trio_written) == len(STEP_WRITES[STEP_TRIO])
    _rc_inputs_note = _stale_inputs_note + (
        "" if _trio_ok else
        "；⚠️ M1B-M2 / 年線乖離 / 6 源總經快照這一輪沒寫齊（沒寫到："
        + "、".join(f"`{_k}`" for _k in _trio_missing)
        + "）：本輪用的是 session 既有的 " + "、".join(f"`{_k}`" for _k in _trio_missing)
        + " 值（可能是上一輪的值，或根本沒有；過期者由新鮮度規則判不計分）")
    _rc_result = None
    try:
        from shared.staleness import MACRO_VERDICT_MAX_AGE_DAYS
        from src.services.risk_cap_apply import compute_and_lock_risk_cap
        with _writes_recorded(_writes.setdefault(STEP_RISK_CAP, [])):
            # VN1-STORE PoC：只有呼叫端明確傳了路徑才多帶這個參數（None ⇒ 與修前同一個呼叫）。
            _rc_kw = ({} if risk_cap_state_file_path is None
                      else {"state_file_path": risk_cap_state_file_path})
            _rc = compute_and_lock_risk_cap(st.session_state, now=_utc_now(), **_rc_kw)
        _rc_result = _rc
        # 批 Z66（客戶 2026-10-16 Q2）：停用 ≠ 未評估 —— M1B-M2 腿停用時另起一句，⛔ 不算進「未評估 N 項」。
        _dis = list((_rc.bundle_summary or {}).get("disabled_inputs") or ())
        _dis_note = (f"；M1B-M2 資金活水已停用、不計分（{'、'.join(_dis)}；不屬未評估）" if _dis else "")
        if _rc.written:
            _ne = list((_rc.bundle_summary or {}).get("not_evaluated") or ())
            # 批 Z66（Q1）收尾（v3 §01-2：因本次改動才變成死碼）：修前此處另有「硬否決紅線無法判定」那一句（列出 undetermined 的紅線）。
            #   兩條硬紅線（PMI 連兩月、外資期貨＋MA5）的必要輸入全屬 Required Core，`risk_cap_apply` 的
            #   核心閘門保證「寫得出檔 ⇒ 紅線必可評估」⇒ 那句永遠不會出現，已刪（tests/test_batch_z66b.py 守）。
            # ~~f"已寫入 macro_state.json：系統風險上限 "~~ —— 📌 AUD-C21（有意識的變更，⛔ 不是漏刪）：雙寫，逐檔照實報。
            _files = tuple(getattr(_rc, "files_written", ()) or ())
            _step(STEP_RISK_CAP, True,
                  "；".join(f"已寫入 {_fn}" + ("（新 UI 讀的系統風險上限）" if _fn == RISK_CAP_STATE_FILE
                                              else "（舊 UI 與市場位階備援，內容相同）")
                           for _fn in _files)
                  + "：系統風險上限 "
                  f"{(_rc.engine_result or {}).get('exposure_limit_pct')}%；"
                  f"未評估 {len(_ne)} 項"
                  + (f"（{'、'.join(_ne)}；缺項不計分）" if _ne else "")
                  + _dis_note
                  + "；薩姆規則目前無資料來源、未評估（不代表已通過）"
                  + _rc_inputs_note)
        else:
            # 批 Z66（客戶 2026-10-16 Q1）：沒寫檔時一律點名哪幾個 Required Core 無法評估、Optional 哪幾項未評估；
            #   沿用規則改寫成「7 天內的**有效**快照」（核心齊全＋現行規則版本）—— 舊 UI 寫的、舊版本的檔新頁不認。
            from shared.risk_cap_policy import REQUIRED_CORE_INPUTS, REQUIRED_CORE_LABELS
            _mc = list(getattr(_rc, "missing_core", ()) or ())
            _ne = list((_rc.bundle_summary or {}).get("not_evaluated") or ())
            _opt_ne = [k for k in _ne if k not in REQUIRED_CORE_INPUTS]
            _core_note = (
                ("；Required Core 無法評估：" + "、".join(f"{REQUIRED_CORE_LABELS.get(k, k)}（{k}）" for k in _mc)
                 + "（本輪不產生新的系統風險上限）") if _mc and not _rc.reason.startswith("Required Core") else "")
            _opt_note = (f"；選配項未評估：{'、'.join(_opt_ne)}（缺項不計分）" if _opt_ne else "")
            _step(STEP_RISK_CAP, True,
                  f"{_rc.reason}" + _core_note + _opt_note
                  # ~~（既有 macro_state.json 若是…~~ —— 📌 AUD-C21：新頁的上限只讀新 UI 自己的檔（有意識的更正）
                  + f"（兩個檔都不動；既有 {RISK_CAP_STATE_FILE} 若是 {MACRO_VERDICT_MAX_AGE_DAYS} 天有效期內的有效快照"
                  "〔Required Core 齊全、現行規則版本〕，卡①仍沿用它的上限；過期、不存在、"
                  "舊版或核心不齊的檔，新頁的建議持股顯示「無法判定」）"
                  + _dis_note + _rc_inputs_note,
                  skipped=True)
    except Exception as _e:  # noqa: BLE001 — 例外已由 risk_cap_apply 原樣拋出；此處據實記成失敗
        print(f"[總經刷新] ❌ compute_and_lock_risk_cap 失敗：{scrub_secrets(repr(_e))}")
        if _is_risk_cap_restore_failed(_e):     # AUD-C25：isinstance（不比型別名；子類別也算）
            # 📌 AUD-C21 NB-3：還原本身失敗 ⇒ ⛔ 不說「已還原」；照實講兩個檔可能不一致，原例外照列。
            _step(STEP_RISK_CAP, False,
                  f"{type(_e).__name__}: {_e}（⚠️ macro_state.json 寫入失敗後，{RISK_CAP_STATE_FILE} 的還原也失敗："
                  f"{RISK_CAP_STATE_FILE} 可能是本輪的內容、macro_state.json 是上一輪的，兩個檔可能不一致）"
                  + _rc_inputs_note)
        else:
            _step(STEP_RISK_CAP, False,
                  # ~~（既有 macro_state.json 不會因此被清除）~~ —— 📌 AUD-C21：雙寫，兩個檔都照實講（有意識的更正）
                  f"{type(_e).__name__}: {_e}（既有 {RISK_CAP_STATE_FILE} 與 macro_state.json 不會因此被清除；"
                  f"若 {RISK_CAP_STATE_FILE} 已先寫入、macro_state.json 寫入失敗，{RISK_CAP_STATE_FILE} 已還原成寫入前的內容）"
                  + _rc_inputs_note)

    # ── 6. 資料登錄中心（純 session 掃描，無對外請求）───────────
    try:
        from src.services.data_registry_scanner import scan_and_write_data_registry
        with _writes_recorded(_writes.setdefault(STEP_REGISTRY, [])):
            scan_and_write_data_registry(
                intl_map=INTL_MAP, tw_map=TW_MAP, tech_map=TECH_MAP)
        _step(STEP_REGISTRY, True, f"寫入 {len(_writes[STEP_REGISTRY])} 鍵")
    except Exception as _e:  # noqa: BLE001
        print(f"[總經刷新] ❌ scan_and_write_data_registry 失敗：{scrub_secrets(repr(_e))}")
        _step(STEP_REGISTRY, False, f"{type(_e).__name__}: {_e}")

    # ── 7. 寫入對帳（`WRITES_SESSION_KEYS` 在這裡真的被用到）─────────
    # 這一步存在的理由與 `STEP_SOURCE_AUDIT` 同一族：**一份沒人讀的宣告
    # 就是下一個會漂掉的宣告**（§8.2.A.0 規則 2/3）。畫面上「這一輪碰了哪些
    # 資料」與 16 盞燈的「摸不到」文案全部建立在 `WRITES_SESSION_KEYS` 上；
    # 一旦某一步開始寫沒宣告的 key，那些話就默默變成假的，而**沒有人會發現**。
    # 對帳只問一件事：**寫到的東西有沒有超出宣告**（少寫不是錯，那叫這一輪
    # 沒寫到，由 `not_written_keys` 列出來）。
    _written = tuple(dict.fromkeys(_k for _ks in _writes.values() for _k in _ks))
    _undeclared = tuple(_k for _k in _written if _k not in WRITES_SESSION_KEYS)
    if _undeclared:
        _step(STEP_WRITE_AUDIT, False,
              f"這一輪寫了 `WRITES_SESSION_KEYS` 沒宣告的 key：{list(_undeclared)}"
              " —— **本檔對外的寫入宣告已經過期**，畫面上「這一輪碰了哪些資料」"
              "與「摸不到哪幾塊」都會少講一項（請補 `STEP_WRITES`）")
    else:
        _step(STEP_WRITE_AUDIT, True,
              f"{len(_written)}/{len(WRITES_SESSION_KEYS)} 個宣告的 key 這一輪有寫到")

    _report = MacroRefreshReport(
        mode=mode, started_at=_started, elapsed_s=time.time() - _t0,
        sources=tuple(_sources), steps=tuple(_steps), contents=_contents,
        written_keys=_written, popped_keys=_popped, cleared=_cleared,
        risk_cap_result=_rc_result)
    print(f"[總經刷新] {'✅' if _report.ok else '⚠️'} "
          f"{_report.elapsed_s:.1f}s 失敗 {len(_report.failures)} 項"
          f"（全空 {len(_report.empties)} 桶 / 部分空 {len(_report.partials)} 桶）")
    return _report
