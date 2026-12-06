# 個人持股真讀：前置清單與本人操作指引（草稿）（2026-12-05）

> **聲明（先讀）**
> - **草稿（內容＝已提出版本）、僅 repo 內。** R-02（DEC-230 正式生效）已由 DEC-233 收口（#1331 `963bc2d4`；G1 c7448974779）；10 步已由 AI2 於 2026-12-06 **一次**提出給客戶（GPT c7433773302「只提一次最窄本人操作」；紀錄 #1199 c7448983423），不再重提；之後只等客戶回報步驟 1（部署版本）與步驟 8（畫面狀態字樣）。
> - **2026-12-05 更新（S-B）**：依客戶 c7435964201 與 AI2 c7436635501，R-07、R-08 已解除、承載 App＝現有 Main file＝`app_ui2.py` 的 Cloud App；§4 已改寫為商業語言版（≤10 步）。**前提只剩 R-02 收口**（含待 G 新 DEC 的正式記錄）。本次更新仍**單組撰寫、未經非作者 QA**；DEC 號一律稱「待 G 新 DEC」。
> - 這是整理文件，**不是授權、不是 Gate 通過證明、不是 QA PASS**；單組撰寫，**未經非作者 QA**。
> - 本檔**不開旗標、不真讀、不改 Cloud、不外寄（NO-MAIL）**。
> - **AI 不索取、不接收、不保存 Secrets。** 本檔所有範例值皆為佔位，沒有任何真值。
> - 基線：初稿 `origin/main` = `91fb8e0b`；S-B 更新基線 `1b6e0257`（#1328 已合併為 `4c8e3ba8`）。配套文件：`docs/vnext/UI2_1315_DEC230_EFFECTIVE_GATE_GAP_CHECKLIST_2026-12-05.md`（DEC-230 差額清單）。
> - 標記：**FACT**＝撰寫者讀到的原文／程式；**INFERENCE**＝推論；**NV**＝未驗證。

## 1. 真讀前置清單

D5 原文（STK-R29-D5，#1199 comment 7410454731 §4 表 D5 列，FACT 已讀）：

> 「P3 真讀前置（客戶本人）｜在 GCP 建專用 OAuth client（同意畫面 Testing、測試使用者只有本人）＋本機 secrets 填 owner email、Sheet ID（不進 repo）＋本人登入｜程式與守衛完成後再做；我屆時給逐步指引」

| # | 條件 | 誰有權解除／執行 | 狀態 | 出處 |
|---|---|---|---|---|
| R-01 | 程式與守衛完成 | AI2 | **已滿足（FACT）**：#1315 已合併 `c9437dac`；L3 `src/services/ui2_holdings_readonly_service.py::run_holdings_readonly` 由 `app_ui2.py` 零參數呼叫；O 非作者 QA 稱 0 必修（GPT c7428458251 §A） | D5 原文；P1 c7433877835 ① |
| R-02 | DEC-230 正式生效（最新有效規格／授權／差額追平） | 原治理 writer 收口；三要素實際範圍見差額清單 G-01 | **已收口（DEC-233；#1331 `963bc2d4`；G1 c7448974779）** | DEC-230 `docs/DECISIONS.md` L11454、L11456 |
| R-03 | Copy 落地 | AI2 | **已滿足（字樣面）**：S2 已隨 #1328 合併（19 項已核准、逐字凍結測試，O-1328 PASS）；畫面實測 NV | GPT c7428458251 §B；差額清單 G-04、G-05 |
| R-04 | **GCP OAuth client（專用）**：同意畫面狀態 Testing，測試使用者只有本人 | **客戶本人**（平台操作） | **NV**（repo 內無法也不應觀察） | D5 原文；c7433877835 ② |
| R-05 | **secrets 區段 `[ui2_holdings_readonly]`**（鍵名見 §2） | **客戶本人**（填在**該 Cloud App 的 Secrets 設定處**；不進 repo） | **NV**（地點已定為 Cloud，c7435964201） | D5 原文；`shared/sheet_readonly_oauth_policy.py` L58–71 |
| R-06 | **本人登入同意**（以授權的 Google 帳號登入一次） | **客戶本人** | 尚未進行（INFERENCE：旗標預設關、無真 OAuth 核准） | D5 原文 |
| R-07 | **Cloud／入口／redirect URI 相依** | 客戶 | **已解除（c7435964201＋AI2 c7436635501）**：開在**現有、Main file＝`app_ui2.py` 的 Cloud App**，不新開 App、不改 Main file（不觸 Runbook 停損 5）；`redirect_uri`＝該 App 網址、與 GCP 登記值逐字相同，真網址由客戶自填、不進 repo。**NV**：該 App 現部署 commit 是否含 #1315、Cloud 實際行為（需客戶貼設定頁，不含 Secrets）；DEC-230 L11508 文字仍寫「未核准」，正式記錄待 G 新 DEC | c7435964201；c7436635501；`.streamlit/secrets.toml.example` L28（`redirect_uri = "https://<your-app>.streamlit.app/"` 為註解佔位） |
| R-08 | **旗標授權**（`enabled`） | **客戶本人**（填 secrets 時自行開啟；AI 不碰、不替開） | **已解除**（c7435964201；見 §3） | c7435964201 |
| R-09 | P3-LENS-SCOPE | GPT | **Lens 接線仍未放行**；**AI2 裁定（c7436635501）**：只擋持股 Lens／OneBrain 接線，**不擋**持股頁唯讀顯示本身（依據 P1 c7433877835 原文判讀＝INFERENCE；原條文 r47 c7415799548 未讀＝NV） | BACKLOG L3296、L3401；DEC-230 L11509 |
| R-10 | DEC-227 六項 HOLD、DG-LIC／PIT／COV／SCOPE、I1144-WIRING-GATE | 依各 Gate 原文 | 維持 HOLD；六項列名 NV（DEC-227 只寫「六項 HOLD」未列名） | DEC-227（`docs/DECISIONS.md` L11398）；差額清單 G-15、G-16 |
| R-11 | NO-MAIL | 客戶 | 維持有效。**原文＝#1199 客戶 c7416804517**（STK-R29-D1-MAIL：不對 TWSE OpenAPI／證期局／其他外部窗口寄信）；範圍針對 TWSE 排程與對外聯繫，**與持股真讀前置無直接關係**（O-1328 建議 3），非 R-xx 的 Gate | c7416804517；GPT c7428458251 §A、c7433773302 Q6 |

**FACT（程式面）**：配置需 `client_id`、`client_secret`、`redirect_uri`、`owner_email`、`sheet_id` 皆合法才算可用；缺任一個、或 `enabled` 非開，一律視為「未設定」，**零網路呼叫、不畫登入鈕**（`src/data/portfolio/sheet_readonly_client.py::parse_config`）。**程式沒有額外「已核准」硬開關，只有 secrets 旗標**（c7433877835 ①）——因此「旗標由誰授權」是治理問題，不是程式問題（見 §3）。

## 2. secrets 區段 `[ui2_holdings_readonly]` 鍵名與格式限制

**只寫鍵名與格式，不寫值。** 範例一律是明顯佔位。

| 鍵 | 格式限制（FACT，`sheet_readonly_client.py` 與 `shared/sheet_readonly_oauth_policy.py`） | 範例佔位 |
|---|---|---|
| `enabled` | 布林 `true`，或字串 `true`／`1`／`yes`／`on`（大小寫不拘）才算開；其餘（含沒設）一律關 | 見 §3：**由客戶本人填 secrets 時自開** |
| `client_id` | 非空字串 | `<你的 client id>` |
| `client_secret` | 非空字串 | `<你的 client secret>` |
| `redirect_uri` | 須為 `https://` 且有主機名、無 fragment；或 `http://localhost`／`http://127.0.0.1`（本機）。程式**不**驗尾斜線、不驗是否等於 Cloud 網域。**＝該 Cloud App 的網址，且必須與你在 GCP 登錄的重新導向 URI 逐字一致**（INFERENCE：OAuth 常規；repo 範例一律帶尾斜線；Google 端比對細節未驗證，見 §5） | `<你的 Cloud App 網址>` |
| `owner_email` | 非空字串，恰一個 `@`，不以 `@` 開頭或結尾；比對時 strip＋不分大小寫，其他帳號會被拒絕並撤銷 | `<你的 Google 帳號信箱>` |
| `sheet_id` | 只允許英數、`_`、`-`，長度 10–128；程式只讀 `portfolios!A:E` 這一個範圍，Sheet ID 只來自 secrets，不接受網址參數覆寫 | `<你的 Sheet ID>` |

**其他 FACT**：scope 恰三個且只讀（`spreadsheets.readonly`、`openid`、`email`）；`access_type=online`（不發 refresh token）；不沿用舊的 `[google_oauth]` 區段（`.streamlit/secrets.toml.example` L20）。

⛔ **不要**把任何值寫進 repo 的範例檔、PR、issue、留言或聊天。

## 3. 旗標由誰授權開、何時開（**已解除**：客戶本人，填 secrets 時自行開啟）

- **FACT**：客戶裁示 #1199 c7435964201：`[ui2_holdings_readonly] enabled` 由**客戶本人**在填入 secrets 時自行開啟；AI 不碰其 secrets、不替開。AI2 c7436635501 確認範圍。
- **範圍（窄）**：僅客戶本人單一帳號（`owner_email`）、唯讀三 scope、只讀 `portfolios!A:E`、現有 Main file＝`app_ui2.py` 的 Cloud App；範圍外照舊。
- **歷史（保留追溯）**：此前 DEC-227、DEC-230、BACKLOG §E 與 GPT c7428458251／c7433773302 都沒有「誰授權開旗標」一句（P1 c7433877835 轉述：#1199 查無此句，本檔未重做），故曾列差額；現由客戶本人裁示填補。
- **仍須注意**：此裁示解除的是**旗標授權**與**地點**，不解除 DEC-227 六項 HOLD、DG-*、P3-LENS-SCOPE 對 **Lens 接線**的限制（見 §1）；R-02（DEC-230 正式生效）已由 DEC-233 收口（治理面齊備；Cloud 部署版本＝NV，見 §4 步驟 1）。

## 4. 本人操作（商業語言版；R-02 已由 DEC-233 收口，10 步已由 AI2 於 2026-12-06 一次提出，紀錄 c7448983423）

> 已由 AI2 於 2026-12-06 **一次**提出（GPT c7433773302；紀錄 c7448983423），不再重提。下列已用客戶看得懂的商業語言重寫（專案憲法 §-1.5 請示規範：商業語言＋推薦方案＋具體原因）。

**推薦（AI 推薦，非事實）**：就用你現有、Main file＝`app_ui2.py` 的那個 Cloud App，不新開、不改 Main file。原因：不觸 Runbook 停損 5、不影響舊站，且只需一組設定。

**提出前提（已齊備）**：R-02——DEC-230 正式生效已由 DEC-233 收口（#1331 `963bc2d4`；G1 c7448974779）。其餘前置（R-07、R-08）已由你本人裁示解除。Cloud 部署版本仍為 NV（見步驟 1）。

| 步 | 你要做的事（白話） | 為什麼／備註 |
|---|---|---|
| 1 | 打開 Streamlit Cloud 該 App 的「Manage app」，確認「Main file path＝`app_ui2.py`」，並回報「目前部署的版本前 7 碼＋日期」 | **不含任何密碼或金鑰。** 要確認線上版本已包含持股讀取功能；若不含，先重新部署／Reboot（你先前陳述更新需手動 Reboot） |
| 2 | 在你自己的 Google Cloud 建一個**新的**專用 OAuth client（類型：網頁應用程式）；**不要沿用**舊的 `google_oauth` | 讓持股讀取與舊功能的授權互不影響 |
| 3 | 同意畫面維持 **Testing**，「測試使用者」**只填你本人**的 Google 帳號 | 只有你能授權 |
| 4 | 在該 client 的「已授權的重新導向 URI」填入**這個 Cloud App 的網址（https）** | 必須與步驟 5 的 `redirect_uri` **逐字相同（含有無結尾斜線，兩處都要一樣）**；真網址只有你知道，不貼給任何人 |
| 5 | 在**這個 Cloud App 的 Secrets 設定處**新增 `[ui2_holdings_readonly]` 區段，填六項：`client_id`、`client_secret`、`redirect_uri`、`owner_email`（你的帳號）、`sheet_id`（你的持股試算表 ID）、`enabled`；**`enabled` 最後填、由你本人設為開** | 值只放在 Secrets，**不貼聊天、不進 repo**；程式只讀你試算表 `portfolios!A:E` 這一個範圍 |
| 6 | 存檔後 Reboot 該 App | 讓新設定生效（是否需 Reboot 屬你先前陳述，未實測） |
| 7 | 打開 App 的「💼 持股」或「👤 我的」頁，應看到「登入以讀取個人持股」按鈕；按下後用你本人帳號登入並同意（只有 3 項唯讀權限） | 這是**第一次在 Cloud 實跑**，行為未經實測 |
| 8 | 回報**畫面狀態字樣**：成功時畫面會顯示「已連線（唯讀）」；否則請回報畫面上的原因字樣（例如「授權被拒絕或已取消」「安全檢查未通過」）。若要截圖，**請裁掉網址列與設定頁**，並遮蔽帳號與 ID | **只回報狀態，不貼 client_id／client_secret／email／sheet_id／網址參數／token**；AI 不索取、不接收任何值 |
| 9 | 若看到錯誤字樣、沒有「登入以讀取個人持股」按鈕、或登入回來後沒有出現「已連線（唯讀）」：把 `enabled` 改回 `false` 存檔，並回報看到的字樣 | 關閉＝零網路呼叫、畫面與沒有此功能相同 |
| 10 | （收尾，可選）不再使用時，到 Google 帳戶「第三方存取」移除該授權，並把 `enabled` 設回 `false` | 程式本身設計為用完撤銷授權、token 只留在本次連線、不落地 |

**這項操作做完之後仍不會發生的事**：不會把持股接進 Lens／OneBrain（P3-LENS-SCOPE 仍未放行）、不改任何其他 HOLD。

**AI 不索取、不接收、不保存 Secrets。** AI 不會要求你提供 client secret、token、授權網址或試算表內容。

**需要你注意的誠實限制（NV）**：Cloud 上 OAuth 整頁回跳後 cookie／nonce 是否仍在同一個程序、Google 端對重新導向 URI 的比對細節、Cloud 讀 secrets 的實際行為——repo 內都沒有 Cloud 實測證據（`docs/OAUTH_SETUP.md` 自陳未在 Cloud 實測）。步驟 7～9 的回報就是第一次實測。

## 5. 本文件不做什麼

- **不開旗標**、**不真讀**、不改 Cloud、不改 repo 內任何 secrets 範例。
- **不外寄**（NO-MAIL）；不對外聯絡 Google 或任何第三方。
- **Google 應用驗證相關的外部知識一律 NV**：例如 Testing 狀態對測試使用者數量與 token 效期的限制、敏感 scope 是否需要審核、同意畫面設定項目名稱與流程，**本檔未查證任何外部文件**，撰寫者的記憶不構成證據。提出給客戶前須先查 Google 官方當下文件，或於指引中明示「以你看到的畫面為準」。
- 不處理真資料的內容正確性、PIT、授權（DG-LIC／PIT／COV／SCOPE）；那些 Gate 不因本檔解除。
