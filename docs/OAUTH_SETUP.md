# Google 登入（OAuth）— 設定、SEC-2 防偽造量測與安全閥、1.0-B2 靜默恢復登入

## GCP OAuth Client 設定（一次性，由擁有者完成）

1. GCP console → APIs & Services → Credentials → Create OAuth Client ID。
2. Application type：Web application。
3. Authorized redirect URIs 加入 Streamlit Cloud app 網址（`https://<app>.streamlit.app/`）與本地開發網址（`http://localhost:8501/`）。
4. 取得 client_id／client_secret，放 secrets 的 `[google_oauth]` 區段：`client_id`、`client_secret`、`redirect_uri`（`https://<app>.streamlit.app/`）。⛔ 不得把值寫入文件、PR 或 log。

`infra/oauth.py` 檔頭指向本節。

## 機制（SEC-2）

登入鈕產生的 `state` nonce 存在 **server 端**（`src/data/portfolio/oauth_nonce_store.py`，process 級、15 分鐘 TTL、上限 1 萬筆，常數見 `shared/oauth_csrf_policy.py`），並綁定**發起登入的瀏覽器**（Streamlit 的 `_streamlit_xsrf` cookie 解遮罩後的 token 取 sha256）。Google 轉跳回來時，只有「登記過、未過期、同一瀏覽器、第一次使用」才換 token（consume 先 pop，一次性）。nonce 表只存 nonce 與綁定雜湊。

⛔ 不存 Google 密碼、不存 token、不存 cookie 原文（DEC-062）。

## SEC-2 量測（看 Streamlit Cloud 的 app log）

驗證未通過時 log 只會有一行（⛔ 不含任何 nonce／cookie／token 值）：

```
[oauth_state] SEC-2 callback state 驗證未通過 reason=<代碼> enforce=<on|off>
```

畫登入鈕時若讀不到 cookie（nonce 因此不登記），每個 session 記一次：

```
[oauth_state] SEC-2 login nonce 未登記 reason=no_cookie
```

| reason | 意思 | 正常會出現嗎 |
|---|---|---|
| `unknown` | 查無此 nonce：已用過（重新整理回呼網址）、被容量上限擠掉、**或回呼落到另一個 process**（多副本／重啟） | 偶發可以；**正常登入就一直出現** ⇒ 懷疑多副本或 process 重啟 |
| `expired` | 登入鈕最後一次畫出後超過 15 分鐘才回來。過期項即使已被別的 session 清掉，也留有墓碑（只存 nonce，上限 1 萬筆、滿了丟最舊）⇒ 仍回 `expired`，不會混進 `unknown`（被容量擠掉的不進墓碑，回 `unknown`） | 偶發（例：分頁閒置很久才按登入） |
| `mismatch` | 回呼的瀏覽器不是發起登入的那個（login CSRF 的樣子，或在 A 瀏覽器按、B 瀏覽器開回呼） | 不應常見 |
| `no_cookie` | 回呼請求讀不到 `_streamlit_xsrf` cookie（nonce 同樣被消耗） | **正常登入就出現**（且畫登入鈕時也有上面那行 `login nonce 未登記`）⇒ 正式環境拿不到 cookie |

墓碑也在單一 process 記憶體內：process 重啟後，重啟前發出的 nonce 一律回 `unknown`。
實測（2026-10-18，本機 streamlit 1.59.2 starlette server、真 websocket）：同一瀏覽器兩個 session 綁定值相同、不同瀏覽器不同、沒 cookie 為 None。
⚠️ **未在 Streamlit Cloud 實測**（沙箱連不到；DEC-233、BACKLOG `B1-FU-2`／`B2-FU-1`）。

## 安全閥 `oauth_csrf_enforce`（只給擁有者在正式環境登入壞掉時用）

若正式環境量到「正常登入就被拒」（`no_cookie` 或持續 `unknown`），在 Streamlit Cloud secrets 加：

```toml
oauth_csrf_enforce = false
```

只有 `false`／`"false"`／`"0"`／`0`／`"no"`／`"off"` 會關閉；預設（沒設）＝嚴格。效果：驗證失敗**仍放行登入**，但照記上面那行 log（`enforce=off`）；放行的登入**不會**自動回綁 state 帶回的 Sheet ID、**不會**掛靜默記號。⚠️ 關閉期間 login CSRF 防護失效，查明原因後應移除。

## 1.0-B2 重新整理後靜默恢復 Google 登入（DEC-062 Q2＝B）

客戶硬性條件（原文）：「不得保存 Google 密碼或 Google 憑證」。所以**沒有任何 token 活得比 Streamlit session 久**：沒有 server 端 token 表、不寫 cookie／localStorage、不用 `st.login`。重新整理頁面＝新 session＝沒有 token；恢復靠「靜默重新授權」。

### 怎麼運作

1. 你按「🔐 用 Google 登入」成功、且 SEC-2 是**強驗通過**（consume ok）時，網址多一個記號 `?gs=<32 個 hex>`（與 `?sheet=` 並列）。記號＝HMAC-SHA256（金鑰＝OAuth client_secret，內容＝網域分隔字串 `vn1-gs`＋Google 帳號 ID（sub）＋網址上這本 Sheet 的 ID）的前 32 個 hex。
   - 輪換 client_secret 會讓所有舊記號一次失效（每位使用者下一次重新整理看到一次「帳號或 Sheet 與上次不同」，按登入鈕即可）。
   - 登入後才綁／換 Sheet（側欄、📁 組合管理、💼 頁就地綁定）→ app 以**這個 session 自己的** Google 帳號 ID 重算記號（只對強驗登入的 session；安全閥放行的登入不會）。重算時 Sheet **只信這個 session 裡使用者自己設定的那本**；網址上的 `?sheet=` 若被外部改成別本、與 session 不同 → 不重算（log `resync_skip reason=url_sheet_not_session_sheet`）。
2. 重新整理 → 新 session 沒有 token，但網址有記號 → app 發一個 15 分鐘的 nonce，`state` 帶 `nonce.Sheet.記號`；頁首短暫出現灰字（`st.caption`）「正在恢復 Google 登入…」；瀏覽器端 script 先在要導的那個視窗上 `history.replaceState` 把網址裡的 `gs` 拿掉（同一筆歷史紀錄，不新增），成功後才把整個分頁導去 Google，帶 `prompt=none`。
3. Google 判斷仍登入且授權過 → 帶 `code` 回原 redirect_uri → 走 SEC-2 驗證 → 換到 token 後，用這次的帳號 ID 與 state 帶回的 Sheet 重算記號比對（`hmac.compare_digest`）：
   - 對得上 → 登入（token 只放在這個 session 的記憶體）→ 記號重新掛上。
   - 對不上（換帳號、Sheet 被換、記號被竄改或偽造）→ 丟掉 token、不登入、不把 Sheet 綁進這個 session，顯示藍色提示（`st.info`）「自動恢復登入的帳號或 Sheet 與上次不同，請按「🔐 用 Google 登入」手動登入。」state 帶回的 Sheet 會寫回網址 `?sheet=`（只在 SEC-2 強驗通過時；⛔ 不寫 `gs`），手動登入時照常回綁。
4. Google 做不到（要選帳號、要同意、沒登入 Google…）→ 帶 `?error=` 回來 → 藍色提示「未能自動恢復登入（Google 需要你再確認一次），請按側欄「🔐 用 Google 登入」。」落地網址沒有記號 ⇒ 不會再轉、不會迴圈。靜默恢復的回呼不論 Google 回哪種錯誤、被 SEC-2 拒絕或換 token 失敗，state 帶回的 Sheet 都寫回網址 `?sheet=`（僅強驗通過時；原有的 `?sheet=` 保留）；**已登入**的分頁收到 `?error=` 時**不**寫 state 帶回的 Sheet。
5. 按「🚪 登出」拿掉**這個分頁**網址上的記號 ⇒ 重新整理不會又登回去（限制見下）。
6. 同一個 session 最多轉一次。script 沒成功時分兩種：
   - **還沒動到網址就停了**（app 在跨來源 iframe 裡、或 `replaceState` 失敗）→ 網址仍帶記號，下一次重新整理會再試一次——仍是「每一次使用者動作最多一次」。
   - **網址已拿掉記號、但導去 Google 被瀏覽器擋下** → 網址已沒有記號，頁首停在灰字，重新整理也不會再試，請手動按登入鈕。

**不變式**：記號不是憑證，不含 sub／email 原文，是單向 MAC，沒有 client_secret 算不出；攻擊者寄 `?gs=<亂數>&sheet=<他的 Sheet>` 不會登入；只有 consume ok（強驗）才掛記號、才回綁 Sheet；`?error=` 回呼的非標準代碼只顯示通用文字「Google 登入未完成。」、不顯示網址上的字。

### 存了什麼（全部不是 Google 憑證）

| 東西 | 放哪 | 多久 | 是什麼 |
|---|---|---|---|
| `gs=<MAC>` 記號 | 網址 | 直到登出／被 script 拿掉／換掉 | 單向 MAC，綁帳號＋Sheet；不含帳號／email 原文 |
| OAuth nonce（`state`） | server process 記憶體（綁瀏覽器 cookie 雜湊） | 15 分鐘、一次性 | 防 login CSRF |
| access token／id_token | **只**在本 session 的 `st.session_state` | session 結束即消失 | Google 憑證（不落地） |
| Sheet 讀取快取（`st.cache_data`） | server process 記憶體 | 15 分鐘（`TTL_15MIN`） | Sheet 內容（持股列／組合名）；快取鍵含身分指紋（refresh_token 或 sub 的 sha256，**不是**憑證本身）；SEC-1 每人一格 |

別人拿到你的網址，在他自己的瀏覽器打開，只會用**他自己的** Google 帳號去問 Google；回呼重算記號時帳號 ID 對不上 → 不登入。

### 開關（停用）

```toml
oauth_silent_reauth = false
```

只有 `false`／`"false"`／`"0"`／`0`／`"no"`／`"off"` 會停用；沒設或其他值＝啟用。停用後不掛記號、不轉跳 ⇒ 退回「重新整理後要再按一次登入」。安全閥 `oauth_csrf_enforce = false` 放行的登入不會掛記號；OAuth Client 沒有 client_secret 時靜默恢復整個停用。**驗收不過時的退路：`oauth_silent_reauth = false`。**

### log（只有代碼，⛔ 不含 nonce／token／email／URL／Sheet ID／記號值）

```
[oauth_state] 1.0-B2 silent_reauth=redirect                        # 發出了靜默轉跳
[oauth_state] 1.0-B2 silent_reauth=skip reason=no_cookie           # 網址有記號，但讀不到瀏覽器 cookie（每 session 一次）
[oauth_state] 1.0-B2 silent_reauth=skip reason=disabled            # 網址有記號，但開關已關
[oauth_state] 1.0-B2 silent_reauth=skip reason=not_configured      # 網址有記號，但 OAuth Client 沒設定
[oauth_state] 1.0-B2 silent_reauth=skip reason=no_client_secret    # 網址有記號，但沒有 client_secret
[oauth_state] 1.0-B2 silent_reauth=skip reason=bad_url             # 防禦：組出來的轉跳目標不是 Google（不應發生）
[oauth_state] 1.0-B2 silent_reauth=reject reason=tag_mismatch      # 回呼重算記號對不上 → 不登入
[oauth_state] 1.0-B2 silent_reauth=reject reason=no_sub            # id_token 沒有帳號 ID → 不登入
[oauth_state] 1.0-B2 silent_reauth=marker_not_set_no_sub           # 登入成功但沒有帳號 ID → 不掛記號
[oauth_state] 1.0-B2 silent_reauth=marker_set_failed (<例外型別>)   # 掛記號失敗（登入不受影響）
[oauth_state] 1.0-B2 silent_reauth=marker_remove_failed (<例外型別>) # 登出時拿不掉記號
[oauth_state] 1.0-B2 silent_reauth=marker_resynced                 # 登入後換了 Sheet → 記號已依新 Sheet 重算
[oauth_state] 1.0-B2 silent_reauth=resync_skip reason=url_sheet_not_session_sheet  # 網址 Sheet ≠ session 的 Sheet → 不重算（每 session 一次）
[oauth_state] 1.0-B2 callback error=<標準代碼|other> state=<ok|unknown|expired|mismatch|no_cookie|kept|absent>
[gsheet_portfolio] 1.0-B2 login_expired reason=no_refresh_token    # 靜默恢復的登入用滿約 1 小時
```

`callback error=` 的 `state=`：靜默恢復（三段 state）的任何錯誤都會燒掉那個一次性 nonce，記的是 SEC-2 reason；一般登入（兩段 state）的錯誤（例：在新分頁按了取消）**不燒** nonce → `kept`（原分頁登入鈕再按仍能登入）；`absent`＝沒帶 state。不在標準錯誤代碼表裡的代碼記成 `other`。

### 已知限制

- **約 1 小時後要重新整理**：`prompt=none` 時 Google 通常不發 refresh_token。access token 過期後，「💼 我的持股」的綁定／持股卡顯示**灰色**「Google 登入已逾時」卡（指路：「Google 登入已逾時，請重新整理頁面以自動恢復登入，或按側欄「🔐 用 Google 登入」重新登入。」），本 session 的 token 被清掉；session 進行中途不會自動轉跳。手動按鈕登入（`prompt=select_account consent`）是否一定拿到 refresh_token 取決於 Google 實際行為（NOT VERIFIED，待 `B2-FU-1` 實測）。
  - ⚠️ 重新整理會丟掉畫面上還沒存的編輯（例：組合管理的表格編輯器）。
  - ⚠️ 側欄「🔐 用 Google 登入」按鈕會開新分頁（`st.link_button` 行為，NOT VERIFIED）。
  - ⚠️ 舊版頁籤（凍結）：📁 組合管理把逾時顯示成紅色 `st.error`、股利站顯示黃色警告（NOT VERIFIED 逐檔；`B1-FU-1`／`B2-FU-2`）。
- **記號仍可能對不上的情況**：日後若新增「寫 `?sheet=` 但寫完不重跑、也沒呼叫 `sync_silent_marker()`」的入口，換完 Sheet 立刻重新整理就會對不上一次（藍色提示、Sheet 留在網址、按一次登入即可）。新增 Sheet 入口須呼叫 `sync_silent_marker`。
- **`?sheet=` 的網址信任模型是既有的**（app.py：開新 session 時把網址上的 `?sheet=` 還原成「目前選的 Sheet」，未登入也會；登入時跟著 state 回綁）。任何人都能寄帶 `?sheet=<某本>` 的連結 —— 那一本仍要你自己的 Google 帳號有權限才讀得到；追蹤見 BACKLOG `B2-FU-3`。
- **觀察清單那一半**：讀觀察清單的瞬間剛好逾時，會記成「觀察清單讀不到」（持股本身不受影響），與其他讀取失敗同一個說法；機率極低（要剛好落在兩次讀取之間），不另外處理。
- **瀏覽器同時登入多個 Google 帳號**：Google 可能回 `account_selection_required`／`interaction_required` → 藍色提示，按一次登入鈕選帳號即可（不會迴圈）。
- **Streamlit Cloud 的 iframe**：script 只會在「最上層頁面與 app 同源」時動最上層頁面；跨來源時什麼都不做（不會把 iframe 自己導去 Google → 白畫面），網址原封不動，下一次重新整理會再試一次。⚠️ **未在 Streamlit Cloud 實測**。
- **登出只管得到這個分頁現在的網址**：其他還開著的分頁、或按「上一頁」回到帶記號的舊網址，在你的 Google 仍登入時會再靜默登入一次——但只會登回同一個帳號、同一本 Sheet。要徹底登出請一併登出 Google 或關掉那些分頁。
- **連線中斷太久後自動重連**：websocket 斷線超過 Streamlit 的 session 保留時間後重連＝新 session → 網址若還帶記號，會在沒按任何東西的情況下靜默轉跳一次（Streamlit 行為，NOT VERIFIED）。
- **process 重啟／多副本**：nonce 在單一 process 記憶體內。轉跳出去後 process 換了 → 回呼查無 nonce → 顯示 SEC-2 紅字「Google 登入驗證未通過…」（log `reason=unknown`），按一次登入鈕即可；不會迴圈。

### 客戶驗收清單（Streamlit Cloud；BACKLOG `B2-FU-1` 的驗收依據）

1. 開 app → 側欄「🔐 用 Google 登入」→ 登入成功。看網址：應有 `gs=` 後面 32 個英數字（有綁 Sheet 的話還有 `sheet=`）。
2. **按瀏覽器重新整理**。預期：頁面閃一下（或短暫看到灰字「正在恢復 Google 登入…」）→ 側欄回到「🟢 已登入：<你的信箱>」，持股照常讀得到，沒有跳出 Google 選帳號畫面。
3. 按瀏覽器「**上一頁**」。預期：不會又自動轉一次 Google、也不會卡在 app 出不去。
4. 若第 2 步停在灰字超過幾秒沒反應 → iframe 擋住了最上層轉跳（請回報）。
5. 若第 2 步出現藍色「未能自動恢復登入…」→ 按一次登入鈕可登入；回報當時瀏覽器是否登入多個 Google 帳號。
6. 按「🚪 登出」→ 再重新整理 → 預期維持登出。
6b. （第一次使用）登入時還沒綁 Sheet → 登入後在側欄貼上 Sheet → **馬上**重新整理 → 預期仍自動恢復登入，且持股讀的是剛綁的那一本（網址 `gs=` 那串在綁 Sheet 後會變）。
7. 登入後放著超過 1 小時，再到「💼 我的持股」按一次執行 → 預期綁定／持股卡是**灰色**「Google 登入已逾時」（不是紅色）→ 重新整理 → 恢復登入（沒存的編輯會不見）。

回報時請附：第幾步、看到的字（截圖，遮蔽網址上的記號與 Sheet ID）、網址上有沒有 `gs=`，以及 Streamlit Cloud log 裡以 `[oauth_state] 1.0-B2`／`[gsheet_portfolio] 1.0-B2` 開頭的幾行。
