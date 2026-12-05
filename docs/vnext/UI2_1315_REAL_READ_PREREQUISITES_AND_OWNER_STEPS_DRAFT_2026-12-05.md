# 個人持股真讀：前置清單與本人操作指引（草稿）（2026-12-05）

> **聲明（先讀）**
> - **草稿、僅 repo 內、尚不得外送或提出給客戶。** 提出時機＝所有前置具備後，且依 GPT c7433773302 的要求「只提一次最窄本人操作」。
> - 這是整理文件，**不是授權、不是 Gate 通過證明、不是 QA PASS**；單組撰寫，**未經非作者 QA**。
> - 本檔**不開旗標、不真讀、不改 Cloud、不外寄（NO-MAIL）**。
> - **AI 不索取、不接收、不保存 Secrets。** 本檔所有範例值皆為佔位，沒有任何真值。
> - 基線：`origin/main` = `91fb8e0b`。配套文件：`docs/vnext/UI2_1315_DEC230_EFFECTIVE_GATE_GAP_CHECKLIST_2026-12-05.md`（DEC-230 差額清單）。
> - 標記：**FACT**＝撰寫者讀到的原文／程式；**INFERENCE**＝推論；**NV**＝未驗證。

## 1. 真讀前置清單

D5 原文（STK-R29-D5，#1199 comment 7410454731 §4 表 D5 列，FACT 已讀）：

> 「P3 真讀前置（客戶本人）｜在 GCP 建專用 OAuth client（同意畫面 Testing、測試使用者只有本人）＋本機 secrets 填 owner email、Sheet ID（不進 repo）＋本人登入｜程式與守衛完成後再做；我屆時給逐步指引」

| # | 條件 | 誰有權解除／執行 | 狀態 | 出處 |
|---|---|---|---|---|
| R-01 | 程式與守衛完成 | AI2 | **已滿足（FACT）**：#1315 已合併 `c9437dac`；L3 `src/services/ui2_holdings_readonly_service.py::run_holdings_readonly` 由 `app_ui2.py` 零參數呼叫；O 非作者 QA 稱 0 必修（GPT c7428458251 §A） | D5 原文；GPT c7433877835 ① |
| R-02 | DEC-230 正式生效（最新有效規格／授權／差額追平） | 原治理 writer 收口；三要素實際範圍見差額清單 G-01 | **差額**（未生效） | DEC-230 `docs/DECISIONS.md` L11454、L11456 |
| R-03 | Copy 落地 | AI2 | S2 提交後滿足（19 項已核准、凍結測試）；畫面實測 NV | GPT c7428458251 §B；差額清單 G-04、G-05 |
| R-04 | **GCP OAuth client（專用）**：同意畫面狀態 Testing，測試使用者只有本人 | **客戶本人**（平台操作） | **NV**（repo 內無法也不應觀察） | D5 原文；c7433877835 ② |
| R-05 | **secrets 區段 `[ui2_holdings_readonly]`**（鍵名見 §2） | **客戶本人**（本機或其選定的部署處；不進 repo） | **NV** | D5 原文；`shared/sheet_readonly_oauth_policy.py` L58–71 |
| R-06 | **本人登入同意**（以授權的 Google 帳號登入一次） | **客戶本人** | 尚未進行（INFERENCE：旗標預設關、無真 OAuth 核准） | D5 原文 |
| R-07 | **Cloud／入口／redirect URI 相依** | 客戶（部署位置決定者） | **未定**：Cloud 未核准（DEC-230 L11508）；redirect URI 取決於部署位置，部署位置尚未定 | DEC-230 L11508；`.streamlit/secrets.toml.example` L28（`redirect_uri = "https://<your-app>.streamlit.app/"` 為註解佔位） |
| R-08 | **旗標授權**（`enabled`） | **待定（客戶保留，不得自行指定）** | **差額**（見 §3） | 無原文 |
| R-09 | P3-LENS-SCOPE | GPT | **未放行**；是否擋「真讀」本身，原文未寫（INFERENCE：條文只擋持股 Lens 接線） | BACKLOG L3296、L3401；DEC-230 L11509 |
| R-10 | DEC-227 六項 HOLD、DG-LIC／PIT／COV／SCOPE、I1144-WIRING-GATE | 依各 Gate 原文 | 維持 HOLD；六項列名 NV（DEC-227 只寫「六項 HOLD」未列名） | DEC-227（`docs/DECISIONS.md` L11398）；差額清單 G-15、G-16 |
| R-11 | NO-MAIL | 客戶 | 維持有效；定義原文不在 repo（`git grep NO-MAIL` 於 main 0 命中） | GPT c7428458251 §A、c7433773302 Q6 |

**FACT（程式面）**：配置需 `client_id`、`client_secret`、`redirect_uri`、`owner_email`、`sheet_id` 皆合法才算可用；缺任一個、或 `enabled` 非開，一律視為「未設定」，**零網路呼叫、不畫登入鈕**（`src/data/portfolio/sheet_readonly_client.py::parse_config`）。**程式沒有額外「已核准」硬開關，只有 secrets 旗標**（c7433877835 ①）——因此「旗標由誰授權」是治理問題，不是程式問題（見 §3）。

## 2. secrets 區段 `[ui2_holdings_readonly]` 鍵名與格式限制

**只寫鍵名與格式，不寫值。** 範例一律是明顯佔位。

| 鍵 | 格式限制（FACT，`sheet_readonly_client.py` 與 `shared/sheet_readonly_oauth_policy.py`） | 範例佔位 |
|---|---|---|
| `enabled` | 布林 `true`，或字串 `true`／`1`／`yes`／`on`（大小寫不拘）才算開；其餘（含沒設）一律關 | 見 §3，**由誰設為開：待定** |
| `client_id` | 非空字串 | `<你的 client id>` |
| `client_secret` | 非空字串 | `<你的 client secret>` |
| `redirect_uri` | 須為 `https://` 且有主機名、無 fragment；或 `http://localhost`／`http://127.0.0.1`（本機）。**必須與你在 GCP 登錄的重新導向 URI 一致**（INFERENCE：OAuth 常規；本表未驗證 Google 端行為，見 §5） | `<你的部署網址>` |
| `owner_email` | 非空字串，恰一個 `@`，不以 `@` 開頭或結尾；比對時 strip＋不分大小寫，其他帳號會被拒絕並撤銷 | `<你的 Google 帳號信箱>` |
| `sheet_id` | 只允許英數、`_`、`-`，長度 10–128；程式只讀 `portfolios!A:E` 這一個範圍，Sheet ID 只來自 secrets，不接受網址參數覆寫 | `<你的 Sheet ID>` |

**其他 FACT**：scope 恰三個且只讀（`spreadsheets.readonly`、`openid`、`email`）；`access_type=online`（不發 refresh token）；不沿用舊的 `[google_oauth]` 區段（`.streamlit/secrets.toml.example` L20）。

⛔ **不要**把任何值寫進 repo 的範例檔、PR、issue、留言或聊天。

## 3. 「旗標由誰授權開、何時開」＝待定（客戶保留，不得自行指定）

- **待定。** 這個決定屬客戶保留，本文件與撰寫者**不得自行指定**，也不預設任何答案。
- **FACT**：DEC-227、DEC-230（L11452–11513）、BACKLOG §E 與本批讀到的 GPT 裁示（c7428458251、c7433773302）**都沒有**「誰授權開旗標、何時開」這一句。
- **FACT（轉述，NV）**：STK-1315-D5-GAP（c7433877835）稱查過 #1199 全 16 頁、1592 則留言，亦查無此句。該搜尋由那一則留言完成，**本檔未重做**。
- **INFERENCE**：D5 原文的「本人登入」＝本人操作；但「把 `enabled` 設為開」是否等於「授權真讀」、以及由誰在何時決定，原文沒有答。因此在被客戶明確答覆之前，R-08 一律視為差額，不得因為「前置都做完了」就推定可開。

## 4. 本人操作逐步指引（草稿）

> **草稿、僅 repo 內、尚不得外送或提出；提出時機＝所有前置具備後，且 GPT c7433773302 要求只提一次最窄本人操作。**
> 提出時須以客戶看得懂的商業語言重寫，並附推薦方案（專案憲法 §-1.5 請示規範）。下面是技術草稿，不是給客戶的最終文字。

**前提（缺一不做）**：R-02（DEC-230 正式生效）、R-07（部署位置已定，redirect URI 已知）、R-08（旗標授權已由客戶明確答覆）。

1. **在自己的 GCP 專案建立 OAuth client**
   - 專案、帳號、計費由你自己決定與負責；用途是「只讀自己的一本持股 Sheet」。
   - OAuth 同意畫面使用 **Testing** 狀態。
   - **測試使用者只填你本人的 Google 帳號**，不加任何其他人。
   - 建立「網頁應用程式」類型的 OAuth client，並把**授權的重新導向 URI** 設成與你將填入 secrets 的 `redirect_uri` 完全相同。
   - 申請的 scope 只有 `spreadsheets.readonly`、`openid`、`email`。
2. **在自己的 secrets 填入 §2 的鍵與 `enabled`**
   - 值只填在你自己的 secrets 設定處（本機或你選定的部署處），**不進 repo**。
   - ⛔ **不要把任何值貼給 AI、GitHub 或聊天。** 需要確認時，只回報「已填／未填」與「畫面看到什麼狀態」，不貼值。
   - `enabled` 設為開的時點，依 §3（待定）。
3. **以本人帳號登入一次**
   - 在畫面上按「登入以讀取個人持股」，用你本人的帳號同意唯讀授權。
   - 回報時只說：成功進到哪個畫面狀態、看到的原因類別字樣（例如「授權被拒絕或已取消」「安全檢查未通過」）。不要貼網址、不要貼 code／state 參數。

**AI 不索取、不接收、不保存 Secrets。** AI 不會要求你提供 client secret、token、授權網址或試算表內容。

## 5. 本文件不做什麼

- **不開旗標**、**不真讀**、不改 Cloud、不改 repo 內任何 secrets 範例。
- **不外寄**（NO-MAIL）；不對外聯絡 Google 或任何第三方。
- **Google 應用驗證相關的外部知識一律 NV**：例如 Testing 狀態對測試使用者數量與 token 效期的限制、敏感 scope 是否需要審核、同意畫面設定項目名稱與流程，**本檔未查證任何外部文件**，撰寫者的記憶不構成證據。提出給客戶前須先查 Google 官方當下文件，或於指引中明示「以你看到的畫面為準」。
- 不處理真資料的內容正確性、PIT、授權（DG-LIC／PIT／COV／SCOPE）；那些 Gate 不因本檔解除。
