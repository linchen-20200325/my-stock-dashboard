# New UI2｜R6-UI-S1-MEM：明暗主題「刷新記憶」— 單一白名單 `theme` URL 鏡像（設計核證稿）

> **性質**：設計＋實測可行性文件。**不含任何實作**（`src/`、`tests/` 零變更）；實作待 O1＋D1 核過本稿後由 AI2 另派。
> **依據**：#1199 c7471280909（客戶核准 R6-UI-S1：明亮預設＋暗色切換）、c7473164837／c7473634846（原 A 方案）、c7477799623（GPT 差額核證）、c7477857810 ⑤（明亮預設／暗色／刷新記憶分列）。AI2 派工 `R6-UI-S1-MEM`（main `953a2489`）。
> **邊界重申**：基金 #1296 D1–D5 核准**不得跨案套用**（僅作方向參考）；不移動既有暗色入口、不改色票、不碰 `.streamlit/config.toml`。
> **讀法**：FACT＝可由程式碼／實測驗證；INFERENCE＝依證據推論；RECOMMENDATION＝建議。

---

## 1. 結論（先看這裡）

| 項目 | 結論 |
|---|---|
| 做不做得到 | **FACT**：在 Streamlit 1.56.0 與 1.59.2 以原生 `st.query_params` ＋ `st.toggle(on_change=…)` 即可達成（不需 cookie／localStorage／JS／外部儲存／新依賴）。兩版實測行為**逐項相同**（§4）。 |
| 建議方案 | **「首次讀＋切換寫」**：session 第一次 run 讀 `?theme`（白名單）決定初值；使用者切換時由 `on_change` 單向寫回 URL；明亮＝無參數（不寫 `theme=light`）。見 §3。 |
| 具名 Gate | 本案**不觸**認證、儲存（無新增任何儲存）、既有 `ui2_dev` 語意；**唯一需 AI2／GPT 判定的邊界**＝「新增一個 URL query 鍵」是否被視為具名「路由」Gate（我方判定：**不是路由**——不選頁、不選資料源、不切模式；但為保守列為待裁，§7）。 |
| 已知限制（實測） | ① 每次切換在瀏覽器歷史新增 1 筆；② 瀏覽器「上一頁／下一頁」不會觸發 rerun，網址與畫面主題會暫時不一致（重新整理後以網址為準）；③ 首繪仍有 Streamlit 原生主題一閃（既有，非本案新增；分享連結暗色者反而少一次明→暗）。見 §5。 |
| 需裁示 | 2 點小決策（§8）；皆附推薦。 |

---

## 2. 現況證據（main `953a2489`）

| # | FACT | 位置 |
|---|---|---|
| E1 | 暗色是原生 `st.toggle`，key `ui2_dark`；預設明亮；「純 UI 狀態；session 內記憶」 | `src/ui2/shell/app.py` L34（`KEY_DARK`）、L123（`st.toggle("暗色", key=KEY_DARK)`） |
| E2 | 主題變數：`.stApp{…明亮…}`、`.stApp:has(.st-key-ui2_dark input:checked){…暗色…}`；明文「重新整理後回明亮預設」「⛔ 新外部儲存／JS／cookie」 | `src/ui2/shell/css.py` L75、L79–84 |
| E3 | 結果：重新整理、換新分頁、重新連線都回明亮（**不是已交付的記憶需求**；GPT c7477799623 已指出） | 同上 |
| E4 | `.streamlit/config.toml` 為舊 UI 共用的暗色底（`[theme] base="dark"`）；本案不動 | repo 根 |
| E5 | UI2 Preview 入口 `app_ui2.py` 不讀 query／cookie／secrets（除 L3 薄服務各自內部）；`?ui2_dev`、`?feed`、`?ui2_scenario` 一律不影響畫面 | `app_ui2.py` 檔頭、`src/ui2/shell/app.py` 檔頭 L9–13 |
| E6 | P3 持股唯讀接入（預設關）自行讀 `code／state／error`，處理後**只刪**回呼鍵（`code,state,error,scope,authuser,prompt,hd,error_description,error_uri`），不 `clear()` | `src/services/ui2_holdings_readonly_service.py` L61–64、L102–105 |
| E7 | 舊 UI OAuth 路徑（`app.py`／`src/data/portfolio/oauth_state.py`）會 `st.query_params.clear()` 後只回補 `sheet`；**UI2 入口不 import 該路徑** | `oauth_state.py` L758、L991；`app_ui2.py` 檔頭「⛔ 不得 import `app.py`」 |

---

## 3. 方案規格

### 3.1 資料契約（單一鍵）

| 項目 | 規格 |
|---|---|
| 鍵名 | `theme`（唯一新增的 URL 鍵；**不新增任何其他偏好鍵**，不新增 session key——沿用既有 `ui2_dark`） |
| 合法值 | 精確字串 `dark`、`light`（區分大小寫） |
| 解讀 | `get_all("theme")` **恰一個值**且 ∈ {`dark`,`light`} → 依值；**其他一律＝明亮**：缺值、空字串、`DARK`／`Dark`、含空白、多值（`?theme=dark&theme=light`、`?theme=dark&theme=dark`）、任何非法字串、非字串 |
| 回顯 | **永不回顯**原始值：不進任何 `st.write`／markdown／錯誤訊息／log；非法值不產生任何畫面差異 |
| 寫入 | 切到暗色 → `theme=dark`；切回明亮 → **刪除** `theme`（明亮＝預設＝乾淨網址；**不寫** `theme=light`）。其他既有參數（`sheet` 等）原樣保留（實測 §4-T9）。 |
| 不帶 | 帳號、持股、OAuth 狀態、任何資料；不讀 `ui2_account`／`ui2_dev`；不新增 cookie／localStorage／JS／外部儲存／依賴 |
| 範圍 | 僅 UI2 入口（`app_ui2.py` → `src.ui2.shell`）；不改舊 UI、不改 `shared/ia_nav4`、不改 `.streamlit/config.toml` |

### 3.2 行為（兩個動作點）

```
session 首次 run（"ui2_dark" 尚未在 session_state）：
    st.session_state["ui2_dark"] = _theme_from_url_is_dark()      # 白名單；失敗／非法＝False
之後的 rerun：不再讀 URL（狀態以 session 為準；避免「上一頁」後換頁時主題被意外翻轉）
st.toggle("暗色", key="ui2_dark", on_change=_mirror_theme_to_url)  # 使用者動作 → 寫回 URL（單向）
```

- `_theme_from_url_is_dark()`、`_mirror_theme_to_url()`：各為**獨立小函式**，置於 `src/ui2/shell/` 內**但不在 `_render_nav` 與 `top_status_row_html` 之內**——既有守衛 `tests/test_ui2_drawer_js_guard.py`（`_ACCOUNT_IDS` 含 `query_params`／`session_state`，掃描頂列函式）與 `tests/test_ui2_guards.py::check_ui2_dev_not_auth`、`test_ui2_contract_teeth_pending.py::test_ui2_never_derives_auth_state_from_url_or_query_params`（同一函式內 `query_params` 與 auth／account／login 識別字共現即紅）。兩函式內**不得出現**這些識別字。
- 讀／寫皆包 `try/except`（取不到 `query_params`＝視為沒帶；寫入失敗不擋畫面）——Defensive Programming。
- **為何只在首次讀**：**FACT（§4，探針 B／C 對照）**：「每次 rerun 以 URL 覆寫 state」與「首次讀」在 T1–T9 全部情境**可觀察行為相同**（含上一頁後再換頁，主題不翻轉——伺服器端 `query_params` 不隨瀏覽器上一頁更新）；故選讀取次數較少、邏輯較簡的「首次讀」（**RECOMMENDATION**，非因行為差異）。
- **不採用「每次 rerun 自癒補寫 URL」**：**INFERENCE**（未實測自癒版在上一頁後的行為）——實測證實伺服器端寫 `query_params` 是 pushState（T2，歷史 +1），每次補寫會持續新增歷史紀錄；`oauth_state.py` 內亦有同類「上一頁陷阱」註記（SA2 SHOULD-1）。

### 3.3 CSS／DOM

不動 `css.py` 色票與選擇器：既有 `:has(.st-key-ui2_dark input:checked)` 仍是唯一主題載體；`ui2_dark` 初值在**首次 run 於 widget 建立前**寫入 session_state，因此首次輸出的 DOM 即為正確主題（不需二次 rerun）。

---

## 4. 實測（Streamlit 1.56.0 與 1.59.2；Playwright＋Chromium；零連外）

> **誠實揭露**：本節用**最小探針 App**（`st.radio`＋`st.toggle(key="ui2_dark")`＋`st.query_params`，另載 `.stApp` 明／暗背景 CSS）取得，**不是真實殼**；真實殼上的同項實測列在 §6，屬實作階段。探針與驅動腳本在本機暫存、**未入 repo**（結果已全數抄入本表）。兩版結果**逐項相同**（下表單欄）。
> 探針共三種：**A**＝首次讀＋每次 rerun 補寫／刪除；**B**＝每次 rerun 讀 URL＋`on_change` 寫；**C**＝首次讀＋`on_change` 寫（**§3.2 建議方案**）。T1–T9 對 B、C 各跑一次，結果相同；T8 的「不回顯」以 A 檢查 body；T9 與 T10 於 B、C 皆跑（相同）。

| T | 情境 | 結果（1.56.0＝1.59.2） |
|---|---|---|
| T1 | 無參數新分頁 | 明亮；網址 `/` |
| T2 | 按暗色切換 | 暗色；網址變 `/?theme=dark`；**歷史 +1 筆**（伺服器端寫 query＝pushState） |
| T3 | 換頁（radio） | 主題與網址不變；歷史不增 |
| T4 | 瀏覽器「上一頁」／「下一頁」 | **不觸發 rerun**：上一頁後網址回 `/` 但畫面仍暗；此時再換頁，畫面**仍暗**（不翻轉；B、C 相同）；下一頁網址回 `/?theme=dark`（畫面仍暗）。切回明亮後上一頁：網址 `?theme=dark`、畫面仍明亮 → 網址與畫面**暫時不一致** |
| T5 | 重新整理 | 以網址為準：`?theme=dark` → 暗色 |
| T6 | 另開無參數新分頁 | 明亮（不洩漏他分頁狀態） |
| T7 | 帶 `?theme=dark` 分享連結（新分頁） | 暗色；首次輸出 DOM 即暗色 |
| T8 | 非法／重複／大小寫：`?theme=evil%3Cscript%3E`、`?theme=dark&theme=light`、`?theme=dark&theme=dark`、`?theme=DARK`、`?theme=light` | **全部明亮**；非法值**未出現在頁面 HTML**（以探針 A 檢查原始字串不在 body；B／C 的探針碼本身不輸出該值）；網址不被改寫（B、C 不寫入；A 因補寫／刪除會清掉非法值，故不採；§3.2 建議不改寫） |
| T9 | 其他參數共存：`?theme=dark&sheet=abc&ui2_dev=1` | 首次＝暗色；切回明亮 → `/?sheet=abc&ui2_dev=1`（只刪 `theme`）；再切暗 → `/?sheet=abc&ui2_dev=1&theme=dark`（附加在尾端；既有參數順序不變） |
| T10 | 首繪背景序列（`.stApp` 取樣；探針以 repo 根為 cwd 載入 `config.toml` 暗色底） | `?theme=dark`：白(255)→原生暗 `#0e1117`→`#0D1420`（暗→暗，差異極小）；無參數：白→原生暗→`#F5F7FA`（暗→亮一閃，**既有行為**，因 `config.toml` 為共用暗色底；兩版、兩次取樣，暗→亮間隔約 75–150 ms；各階段時間點隨機器負載浮動，故只記範圍） |

**INFERENCE**：T10 顯示本案不增加首繪閃爍；分享連結暗色者反而少一次「亮」閃。徹底消除原生暗→亮一閃需改 `config.toml`（共用，**本案不動**）。

---

## 5. 風險與限制（含實測）

| # | 限制 | 影響 | 緩解／處置 |
|---|---|---|---|
| R1 | 每次切換新增 1 筆瀏覽器歷史（T2） | 使用者連按切換後「上一頁」要多按幾次 | Streamlit 無伺服器端 replaceState；改法需 JS（**禁**）。**接受並揭露**。 |
| R2 | 上一頁／下一頁不 rerun，網址與畫面暫時不一致（T4） | 在該狀態複製網址，可能複製到與畫面相反的主題；重新整理後以網址為準 | 不自癒（避免再寫歷史）；**接受並揭露**；實作測試以真瀏覽器鎖定此行為（避免被「修成」每次補寫）。 |
| R3 | 分享連結帶 `theme=dark` 會讓收件者首繪即暗色 | 即預期功能；URL 為使用者可見狀態 | 設計即如此；非敏感資料。 |
| R4 | 非法值留在網址（不改寫） | 無畫面影響、不回顯；但網址仍含該字串 | 預設不改寫（避免無謂歷史寫入）；若要清理見 §8-D2。 |
| R5 | 舊 UI OAuth 的 `st.query_params.clear()` 會清掉 `theme` | 僅發生在舊 UI 路徑；**UI2 入口不 import 該路徑**（E7）；UI2 的 P3 持股回呼只刪回呼鍵（E6），`theme` 不受影響 | 實作測試：以 `?theme=dark&code=x&state=y` 驅動 P3 回呼處理，斷言 `theme` 仍在（§6）。 |
| R6 | 重新連線（websocket 重連）後 session 為新 → 首次 run 會讀網址 | 正向：暗色者重連後仍暗 | 實作階段實測（§6-M6）。**目前未測，不宣稱**。 |

---

## 6. 實作階段實測計畫（雙版 1.56.0／1.59.2；實作 PR 才執行）

> 對應 GPT c7477799623 所列：換頁、刷新、無參數新分頁、帶參數分享連結、OAuth 清參數、rerun／首繪差額。**以真實殼（`app_ui2.py`）**，非探針。

| M | 項目 | 方法 | 通過判準 |
|---|---|---|---|
| M1 | 換頁 | Playwright：暗色後切五頁 | 每頁暗色；網址仍 `theme=dark`；歷史不增 |
| M2 | 刷新 | 暗色→reload；明亮→reload | 暗色保持／明亮保持 |
| M3 | 無參數新分頁 | 新 context 開 `/` | 明亮；不受他分頁影響 |
| M4 | 帶參數分享連結 | `/?theme=dark` | 首次輸出 DOM（`input:checked`）即暗色；CSS 變數為暗色 |
| M5 | 非法／重複／大小寫 | §3.1 全列舉（含 XSS 字串） | 全明亮；原始值不在 DOM／log；網址不被改寫 |
| M6 | 重連 | 暗色 → 斷線重連（`context.set_offline` 或重啟 server 後頁面自動重連） | 暗色保持（若平台行為不同，如實記錄，不宣稱） |
| M7 | OAuth 清參數 | 以 `?theme=dark&code=x&state=y&scope=z` 驅動 `run_holdings_readonly`（旗標開、假 transport、零連外） | 回呼鍵被刪、`theme` 保留；另確認 UI2 入口不 import `oauth_state` |
| M8 | rerun／首繪差額 | 重跑 §4-T10 取樣於真實殼；比較 S1 現況（`953a2489`）與實作後 | 序列不增新色階／新閃爍；若有差，列精確 old→new |
| M9 | 其他參數共存 | `?theme=dark&sheet=abc&ui2_dev=1` 切換 | 只增刪 `theme`；`ui2_dev` 仍不影響畫面、不算授權（既有守衛綠） |
| M10 | 版本等價 | M1–M9 於 1.56.0 與 1.59.2 各跑 | 兩版斷言**皆實際執行**（不 skip、不版本分支吞斷言） |
| M11 | 不引入禁用項 | 既有 CSS／JS 守衛 + 新增原始碼掃描 | 無 `<script`、`localStorage`、`document.cookie`、`components.html`、新依賴 |
| M12 | 負向對照（teeth） | 暫時改壞：寫入 `theme=light`／不白名單／回顯原值／每次 rerun 補寫 | 各自被對應測試抓到 |

**跟隨式守衛（實作 PR 需更新；屬 F=A 跟隨型，不放寬）**：
- `tests/test_ui2_real_feed.py`：`ALLOWED_UI2_WRITES` **不變**（`ui2_dark` 已在內；本案不新增 session key）；不變即為證據。
- `tests/test_ui2_drawer_js_guard.py`／`tests/test_ui2_guards.py`／`test_ui2_contract_teeth_pending.py`：頂列函式的帳號識別字掃描**不放寬**；新函式須置於被掃描函式之外，並新增「兩新函式內無 auth／account 識別字」斷言（teeth）。
- `src/ui2/shell/app.py` 檔頭與 `css.py` L75 註解「重新整理後回明亮預設」改為新語意；`tests/test_ui2_batch2.py` 內 CSS 文字守衛如釘該句，依實測更新並註明 old→new。
- DEC-137 存證與 `official_market_day_optin` 第 5 份：實作動到 `src/ui2/**` → **同 commit 重生**。

---

## 7. 具名 Gate 對照（本案是否觸及）

| 具名 Gate／約束 | 觸及？ | 理由／證據 |
|---|---|---|
| 認證／授權語意（Authentication State 不得由 URL 猜；`ui2_dev` 非授權） | **否** | 不讀登入狀態、不讀 `ui2_account`／`ui2_dev`；既有 AST 守衛維持不放寬（§3.2）。 |
| 儲存（cookie／localStorage／外部儲存／新依賴／新 session key） | **否** | 全數不新增；沿用 `ui2_dark`。URL 為使用者可見、可分享的傳輸面，**非儲存**（INFERENCE；若 GPT 另有定義請指示）。 |
| 路由（頁面／資料源／模式選擇） | **邊界、保守列為待裁** | `theme` **不選頁、不選 feed、不切模式**（`ui2_page` 仍僅 session 內；`?feed`／`?ui2_scenario` 仍不影響畫面），故我方判定**非路由**。但「UI2 新增第一個產品可見 query 鍵」是新語意；若被視為具名路由 Gate → 本稿即為「精確差額」，由 AI2 送裁。 |
| 資料／金融語意、PIT／來源 | 否 | 純 UI 偏好。 |
| 外部依賴／新來源／付費 | 否 | 無。 |
| 共用 `.streamlit/config.toml`、舊 UI | 否 | 不動（首繪一閃屬既有，§4-T10）。 |
| 基金 #1296 D1–D5 | 不套用 | 僅參考方向；本案獨立設計。 |

---

## 8. 需裁示（各附推薦）

| 決策 | 方案 | 優點 | 缺點 | 風險 | **推薦** |
|---|---|---|---|---|---|
| **D1** 明亮是否寫 `theme=light` | (a) 明亮＝無參數（建議） | 網址乾淨；切回明亮不留參數 | 分享明亮連結＝無參數（與預設相同，無損） | 無 | **(a)**：不新增無資訊參數；讀取仍接受 `light`（相容手寫連結） |
| | (b) 兩態都寫 | 網址明示 | 多一個常駐參數；每次切換仍新增歷史 | 低 | — |
| **D2** 非法／重複值是否改寫網址 | (a) 不改寫、僅忽略（建議） | 零額外歷史；邏輯最少 | 網址仍含該字串（不回顯、無畫面影響） | 低 | **(a)** |
| | (b) 偵測到非法即刪除 | 網址乾淨 | 多 1 筆歷史＋多一條寫路徑 | 中（上一頁陷阱） | — |
| **D3**（資訊性）是否把「路由」判定提請 GPT | AI2 依 §7 決定 | — | — | — | 若 AI2／GPT 認為新增 URL 參數須走原 Gate，請直接以 §7 為差額送裁 |

---

## 9. 實作切片建議（待核證後另派；本稿不執行）

- **寫入檔界**：`src/ui2/shell/app.py`（兩個小函式＋`on_change` 掛載＋檔頭文字）、`src/ui2/shell/css.py` 僅改 L75 註解；相關跟隨式守衛（§6）；`docs/vnext/…` 實測回填；DEC-137＋optin 第 5 份同 commit 重生。
- **不碰**：舊 UI、`shared/ia_nav4`、`.streamlit/config.toml`、色票、`ui2_dev`／認證、P3 持股回呼邏輯、OneBrain 槽、頁內順序。
- **驗收**：O1＋D1（非作者）；Draft；雙版 CI 5/5 新 head；不 Ready。

---

## 10. 讀回清單（供核證者）

1. §2 E1–E7 行號是否與 main 一致。
2. §3.1 白名單／回顯／寫入規格是否滿足 c7477799623 全部列舉（light/dark、非法／重複回明亮、不回顯、不帶帳號持股 OAuth 資料、單鍵、無 cookie／localStorage／JS／外部儲存／依賴、不碰 `ui2_dev`／認證／路由安全語意）。
3. §4 實測限制（探針≠真實殼）是否被接受；§6 是否涵蓋 GPT 所列六項。
4. §7 路由邊界判定。
