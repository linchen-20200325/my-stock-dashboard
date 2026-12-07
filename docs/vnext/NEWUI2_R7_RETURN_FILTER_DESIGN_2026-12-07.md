# R7-RETURN-FILTER｜跨頁返回「保留原篩選條件」最小安全實作設計稿｜2026-12-07

> 派工 `R7-RETURN-FILTER`（AI2 → P1；依據 #1424 R7 §2、§10 末項；客戶微調：V1.0 必達「保留原篩選條件」，「保留捲動位置」**非 V1.0 必達**）。
> 基準 main `953a2489`。**本檔只是設計稿：`src/`、`tests/` 零變更，不是實作、不是驗收 PASS。** Writer→驗收：P1→O1＋D1。
> 事實（FACT）來自 main 程式與下列探針實測；推論（INFERENCE）與建議（RECOMMENDATION）分列標示。

## 1. 結論

| 項目 | 結論 |
|---|---|
| 現況（FACT） | **現行 UI2 沒有任何「跨頁跳轉」**：頁面只經導覽 `st.radio(key=ui2_page)` 切換（`app.py` L68–115）；`views/` 無跳頁按鈕。故「返回」語意尚不存在，是**新功能**，非回歸 |
| 關鍵實測（FACT，1.56.0＝1.59.2 一致） | 篩選若只存在 widget key，**離開該頁再回來即重設為預設**（kdays 60→20）；改用「非 widget 的影子 key＋建 widget 前還原」則換頁、跳轉往返皆保留；整頁刷新（新 session）回預設——與「私資料不入網址、不新增持久儲存」一致 |
| 建議方案（RECOMMENDATION） | 純 `st.session_state`：①`ui2_ret_origin`（來源頁 id 字串，跳轉時寫、返回時清）；②每個篩選一把**影子 key**（`ui2_keep_<name>`），widget 建立前還原、`on_change` 寫回。**不入網址、不用 cookie／localStorage／JS／外部儲存、不碰認證／`ui2_dev`／導覽路由語意**（導覽仍只是 `ui2_page` 這個既有 key）|
| 捲動位置 | 非必達；本方案**不做**（Streamlit 無 server 端捲動 API，需 JS，違反既有「無 JS」守衛）；列 V1.0 之後、須另案核可 JS 才可能 |
| 具名 Gate | 認證／外部儲存／新資料源／付費：不觸。**邊界（保守列待裁）**：①新增 session key 是否需修訂 `ALLOWED_UI2_WRITES`（5 鍵白名單）與 drawer-js 守衛；②跳轉到標的頁是否「預填代號」（見 §5 D-R1，涉及持有私資料進 session 與是否自動查詢）；③「跳轉」是否算「導航」具名 Gate（R7 §2：「導航、持久化仍依原 Gate」）|
| 本稿與 #1422 | 不衝突：#1422 只鏡像 `theme` 到 URL；本案不寫 URL |

## 2. 現行跨頁互動盤點（FACT）

### 2.1 R7 §2 列的跳轉
| R7 要求跳轉 | 現況 |
|---|---|
| 市場／持有／我的 → 標的 | **不存在**（無按鈕、無連結） |
| 提醒 → 對應分析 | **不存在**；R7 §8 的站內提醒本身尚未實作（V1.0 必達，另線） |
| 健康警示 → 資料與設定明細 | **不存在** |

### 2.2 各頁「篩選／輸入」狀態（會因離頁而掉的）
| 頁 | 狀態 | key／型態 | 現行保留行為 |
|---|---|---|---|
| 📊 市場 | 日 K 期間 20／60 日 | `ui2_kbar_days`（`st.radio`；殼層 `_selected_kbar_days` 於**每次 rerun** 讀並在不合法時重寫，`app.py` L55–60） | 在市場頁內保留；**離頁回來是否保留須在真實殼量測**（探針顯示單純 widget key 會掉；殼層該段讀寫是否改變此行為＝M1 必測，**不得先假設**）|
| 🎯 標的 | 模式（市場精選／即時查一檔） | `ui2_target_mode`（`st.radio`；殼層每次讀，`app.py` L79–84） | 同上，M1 |
| 🎯 標的 | 查詢輸入／結果 | `ui2_lookup_text`（form 內 text_input）、`ui2_lookup_state`／`ui2_lookup_symbol`（str 字串，非 widget）、`ui2_local_file`（selectbox） | state／symbol 為非 widget 字串，本就跨頁存活；text_input 為 widget，同樣可能被清 |
| 💼 持有／👤 我的 | 無篩選 widget | 僅 reload／logout 按鈕（`_holdings_controls.py`，非篩選） | 不適用 |
| 🗂 資料與設定 | 診斷報告 | `ui2_diag_report`（安全枚舉） | 非篩選 |

> INFERENCE：V1.0「返回保留原篩選」在現行頁面真正有篩選的只有 **市場期間、標的模式、標的查詢輸入**；其餘頁尚無篩選可保留。

## 3. 探針實測（FACT；最小探針，**非真實殼**）

探針：一個導覽 `st.radio` ＋ 市場頁兩個篩選 radio（A：純 widget key；B：影子 key＋建 widget 前還原＋`on_change` 寫回）＋「跳標的」`on_click` 寫 `ret_origin` 與 `page`、「返回」`on_click` 還原 `page`。Playwright chromium 1280×800；Streamlit **1.56.0 與 1.59.2 結果完全相同**。

| 步驟 | A 純 widget key | B 影子 key |
|---|---|---|
| 兩者設為 60 後，按「跳標的」再按「返回」 | 回 20（掉） | **60（保留）** |
| 導覽到持有再回市場 | 20（掉） | **60** |
| 導覽到標的再回市場 | 20（掉） | **60** |
| 整頁刷新（新 session） | 20 | 20（預設；不持久，符合設計） |
| 瀏覽器「上一頁」（無 pushState） | 離開 app（about:blank） | 同左 |
| `on_click` 於 widget 建立前改 `page` | 兩版皆可，無例外 | 同左 |

揭露限制：①探針非真實殼，真實殼多了 `_selected_kbar_days`／`mode=` 每輪讀取，故 §6 M1 必須在真實殼重做；②刷新即回預設是**預期**（不持久化），與「新分頁無參數＝預設」同類；③瀏覽器上一頁離開 app 為既有行為，本案不改。

## 4. 設計（RECOMMENDATION）

1. **跳轉動作**（`st.button(on_click=...)`，原生元件，無 JS）：callback 內只做兩件事——`st.session_state["ui2_ret_origin"] = <目前頁 id>`、`st.session_state["ui2_page"] = "p4_target"`（或 `p4_data`／分析頁）。callback 於 script 執行前跑，故可寫 widget key `ui2_page`（探針已證兩版皆可）。
2. **返回**：目的頁頂部顯示「← 返回〈來源頁顯示名〉」按鈕（僅在 `ui2_ret_origin` 存在時）；callback 把 `ui2_page` 設回來源並 `pop("ui2_ret_origin")`。來源值**白名單驗證**（必屬 `PAGE_IDS`，否則忽略並清除；fail closed）。使用者直接點導覽離開時，下一輪清除 `ui2_ret_origin`，避免殘留舊返回。
3. **篩選保留（影子 key）**：每個要保留的篩選一把 `ui2_keep_<name>`（值＝原 widget 值，僅 int／str 枚舉）。widget 建立前：`if KEY not in session_state: session_state[KEY] = session_state.get(keep, DEFAULT)`；`on_change` 寫回 keep。還原值必經**既有白名單**（如 `KBAR_DAY_OPTIONS`、模式 id）再採用，不合法回預設。
4. **範圍**：V1.0 只保留 §2.2 三項（市場期間、標的模式、標的查詢文字）。查詢**結果**不保留（避免舊結果冒新資料；現行 `ui2_local_queried` 已有「重新進頁不顯示舊結果」fail-closed 語意，沿用）。
5. **不做**：捲動位置；URL 參數；任何持久化；帳號／持股值進任何 key（`ui2_ret_origin` 只存頁 id；影子 key 只存篩選枚舉／使用者自己輸入的查詢字串）。
6. **跳到標的頁是否帶代號**：見 §5 D-R1。本設計**預設不帶**（只切頁＋保留來源）。

## 5. 待裁示（Decision Gate）

| 決定 | 選項 | 優點 | 缺點／風險 | 推薦 |
|---|---|---|---|---|
| D-R1 從持有／市場跳「標的」時是否帶入代號 | A 只切頁、不帶代號（使用者自行輸入）｜B 帶入並預填輸入框、須使用者按「查詢」｜C 帶入並自動查詢 | A 最小、不動資料流；B 貼近 R7「可跳標的頁」意圖；C 最順 | B：持有代號（私資料）進 session 與輸入框，需確認不違「私資料不入網址」之外的隔離規則；C：自動取數＝跳轉即觸發外部查詢（可能觸新資料源／額度；且 R7 §6 明定瀏覽／跳轉不自動呼叫 OneBrain） | **B**（預填、使用者手動查詢）；但 B 涉及持有代號流入標的頁，建議先由 AI2 判是否觸「私資料／資料層」Gate，**未裁前實作僅做 A** |
| D-R2 `ALLOWED_UI2_WRITES` 白名單擴充 | 新增 `ui2_ret_origin`＋三把 `ui2_keep_*` | 守衛維持 fail-closed，明確列名 | 需同 PR 更新守衛測試（屬測試契約修改，須 O1／D1 認可） | 擴充白名單（逐鍵列名，不放寬為前綴萬用） |
| D-R3 跳轉是否屬具名導航 Gate | 視為既有導航（僅 `ui2_page` 寫入）｜視為新導航 Gate | 前者無額外流程 | 後者較保守 | 前者；但依 R7 §2「導航、持久化仍依原 Gate」，**交 O1＋D1 獨立核**，任一方認定觸 Gate 即停、由 AI2 集中差額 |

## 6. 實作階段雙版實測計畫（Streamlit 1.56.0／1.59.2；真實殼；`UI2_BROWSER_LANE=required`）

| # | 項目 | 通過條件 |
|---|---|---|
| M1 | **基線**：真實殼，市場期間設 60 → 導覽到持有 → 回市場；標的模式切「即時查一檔」→ 換頁 → 回 | 記錄現況（保留或掉），作為負向對照；**不先假設** |
| M2 | 市場期間 60 → 跳轉標的 → 返回 | 回市場、期間仍 60 |
| M3 | 標的模式／查詢文字 → 跳轉他頁 → 返回 | 保留；查詢**結果**不顯示舊值 |
| M4 | 導覽直接離開後再用返回鈕 | 不出現過期返回鈕（`ui2_ret_origin` 已清） |
| M5 | 竄改 `ui2_ret_origin`／`ui2_keep_*` 為非法值（AppTest 注入） | fail closed 回預設，不丟例外、不回顯原值 |
| M6 | 整頁刷新／新分頁 | 回預設（不持久化） |
| M7 | 禁用項掃描 | 新碼無 `query_params`／cookie／localStorage／JS／外部儲存／新依賴；`ui2_ret_origin` 不含帳號／持股值 |
| M8 | 守衛 | `test_ui2_drawer_js_guard`、`check_ui2_dev_not_auth`、`test_ui2_never_derives_auth_state_from_url_or_query_params`、`ALLOWED_UI2_WRITES` 全綠（D-R2 後） |
| M9 | 手機 390／320 與桌機 1280／1440 | 返回鈕不造成橫捲、非色彩辨識（文字＋箭頭）、可鍵盤操作 |
| M10 | 雙版等價 | 1.56.0 與 1.59.2 同結果 |
| M11 | 證據 | 動 `src/ui2/**` ⇒ DEC-137 四份＋optin 第 5 份證據與實作同 commit 重生 |
| M12 | 零自動呼叫 | 跳轉／返回不觸發 OneBrain 或外部取數（呼叫計數＝0） |

## 7. 風險
R1 真實殼與探針差異（M1 化解）｜R2 影子 key 與殼層 `_selected_kbar_days` 每輪重寫互相干擾（M1／M2）｜R3 D-R1 若選 B／C 涉私資料與自動取數（未裁前只做 A）｜R4 新增 session key 需改守衛測試（D-R2）｜R5 捲動位置不做，使用者長頁返回後回到頁首（已獲客戶接受為非必達）。

## 8. 交接
實作待 O1＋D1 核證本設計且 D-R1～D-R3 裁定後另派；writer 寫入範圍預估：`src/ui2/shell/app.py`、`src/ui2/views/{market,target}.py`、`tests/test_ui2_real_feed.py`（白名單）、新測試、證據 5 份。
