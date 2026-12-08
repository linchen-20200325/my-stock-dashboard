# New UI2｜五頁導覽施工安全驗收 Gate（現行；檔名沿用 2026-11-07）

- **位階**：`CLAUDE.md` 入口 → `PROJECT_RULES.md` → 現行產品目標 [`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`](NEWUI2_CURRENT_TARGET_R7_2026-12-07.md)（R7，唯一現行產品目標）→ `docs/DECISIONS.md`（DEC-146、DEC-177、DEC-138 (2)）→ 本檔。呈現語意見 [`NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md)（AC）。與上列衝突時以上列為準；DEC-177 與 R7 衝突時以 R7 為準（依 AC §13.1 第 6 列）。
- **性質**：施工安全驗收 Gate 與「資料與設定」頁連線診斷範圍。**不是**版型規格（版型見 R7 §2）、**不是**施工授權、**不是**任何 Gate 的通過；不授權正式 OAuth／Sheet、資料來源、公式、Risk Cap、System Action 或 OneBrain runtime。
- **版型讀法**：五頁＝市場／標的／持有／我的／資料與設定；桌機固定左導覽、手機上方五格（320px 自然折行、無水平捲動）、內容單欄、明亮預設（暗色與刷新偏好於「資料與設定」）〔R7 §2〕。2026-11-07 客戶核准的「頂部兩列導覽、Dark-only」方向（DEC-146）已由 R7 取代其版型部分，不再是現行目標；本檔不重述其線框。DEC-138 (2) 的 Light 對比停手條件保留為驗收條件。

## 1. 保留的施工原則（DEC-146）

- 不做臨時過渡導航：不得先把現行 Drawer／rail 改成五項、再做另一批替換（避免二次導航工程與測試負擔）。允許內部分 commit，但 PR 最終交付及每個外部可用 checkpoint 都須是完整可測的正式導覽。
- 現有頁面功能、正確性、空槽、來源／資料日／缺值、首屏決策與 CTA 不得退化；舊 UI／Legacy 不修改；不得直接修改共用 `shared/ia_nav4`，優先在 `shared/ui2_contract/pages.py` 的 UI2 自有登錄處理。
- 檢查 `_WRAP_TAGS` 元素造成的越界問題；既有 radiogroup／keyboard／focus／ARIA／inert／ESC 行為須保護，舊 JS 只能在已證明等價安全保障後退役，禁止先刪 hash／allowlist／測試求綠。
- 更新原硬編頁數的測試與 viewport 判定器，真瀏覽器量測並重生 `source_hash` 相關 JSON；守衛只因正規需求調整，不得降低驗收門檻或刪除失敗案例。
- 若實測發現要改 Auth／Sheet 內部、增加全新 JS 權限、移動主要 CTA 或破壞既有首屏安全空間，**STOP**，另提三案與證據供裁示；不要用填空假資料讓 UI 看似完成。

## 2. 「資料與設定」頁範圍（R7 §2；DEC-177 取代原「第一批不新增健康度欄位」限制）

2026-11-12 客戶 DEC-177（原文見 `docs/DECISIONS.md` DEC-177 fence；該條 AI 整理為單組撰寫、逐字一致性 NOT VERIFIED）已**取代**本檔原「🗂 第一批只做誠實空殼、不新增健康度欄位／分母」的限制，現行規定如下：

- **資料新鮮度總覽採 A 首屏＋B 展開明細**：沿用 #1173 定義的八項固定清單及既有順序（固定清單順序，非 `data_categories` 順序）；首屏同時顯示已接入、尚未接線與五態狀態計數（含 0）；明細預設收合、沿用 B 的列格式。
- **只使用已存在的資料日及距今天數**；⛔ 新增 `fetched_at`／`published_at` 欄位；保留授權、發布時點的未知／未評估說明；⛔ 將未接線、未載入或未評估視為正常；保留手機首屏四問與主 CTA。
- **允許依已核准線框做最小 UI 第一版實作，但不解除**資料接線（`I1144-WIRING-GATE`）、來源授權、PIT、Coverage、Old UI Removal 或正式切換 Gate；⛔ 以 placeholder 冒充真資料，未接線項目如實標「尚未接線」。需突破 `SHOWN_FOLDS` 白名單、UI 契約或測試 allowlist 時，先提精確範圍與最小修改方案、等另行裁示，不得自行放寬。
- 完整資料健康度的落點：DEC-177 當時寫「維持在 👤 我的既有契約位置」；R7 §2（客戶 2026-12-07 核准，較新）已定「資料與設定」為唯一全站四軸與完整明細頁，兩者衝突處以 R7 為準（依 AC §13.1 第 6 列）。新鮮度總覽（本節）與完整健康度的頁內分工，依 R7 §2／AC 並以 BACKLOG 為準，不在本檔另定。
- 其餘仍受限：未經核准的真實來源健康度欄位、分母、`retrieved_at`、proxy、刷新時間、真正登錄／Sheet 或完整 Evidence 維持 missing／unavailable，不填 0、不假裝已上線。「我的」頁僅在具合法連結的階段提供資料頁入口，不複製來源健康度牆。Active Sheet 與帳號未完成正式契約前，只用核准的「尚未接線」能力揭露，不得以 FAKE／query／session 當登入。

## 3. 施工拆分（Sonnet＋Medium 最小施工）

首個完整可合併工程 PR 只做：① 在 UI2 範圍登錄第五頁並接上 View／Preview VM（誠實空殼、可導覽）；② 以 R7 §2 的導覽版型替換 UI2 舊導覽；③ 更新相依測試與 viewport 判定器並重生量測 JSON。其餘一律另走 Gate。

## 4. 絕不可跳過的安全與驗收 Gate

- **版本與來源**：施工開始、每次 push、merge 前重新驗 main SHA、Open／Draft PR head／diff、相關 branches、CI／review；不與其他治理 Draft 的共享檔重疊；不把 docs PR 或 Draft 當 main 已實作。
- **Viewport**：390×844 與 1440×900（另含手機 320px 無水平捲動），Streamlit 1.56.0、1.59.2 真 Chromium；FAKE cold／loaded／stale／unavailable 及現有 Real snapshots 的相關守衛；五個導覽選項皆可由鍵盤與觸控到達，選中狀態不只靠顏色；focus、ESC、inert、listener 不累積；reduced-motion 與 safe-area 不退化。
- **首屏硬門檻**：導覽改版後的實際佔高必須重算；`p2_nav_margin_160` 的量測錨點須先定義可比較的首屏可操作空間並經獨立 QA，禁止只搬用舊錨點讀值。既有 **≥160px** 保留（歷史最窄 unavailable 162.5px，只剩 2.5px），不得把新增導覽列當額外 header 擠內容；以實測量淨高度及 CTA 可操作性。不達標則回視覺設計 Gate，不改 160px 門檻、不以隱藏關鍵資訊作弊。
- **安全與資料語意**：維持 G2／G2F／G4／G9、no-write、Data State／Capability、缺值／PIT／Risk Cap、同一 Action Authority；不可把 FAKE／Preview 當正式實況；不新增 API、公式、Schema、正式 OneBrain runtime、真 OAuth／Sheet。
- **證據與 CI**：保留所有既有守衛或以能證明等價／更嚴的負測取代；重新生成 `viewport_measurements*.json`（以實際檔案清單為準）及相關 hash、審核變化原因；最新 PR head 原生 CI jobs 全數 completed／success、獨立非作者 QA、review threads 0 未解、mergeability clean，方可 squash merge；workflow_dispatch 綠不當 head required-check。
- **未驗揭露**：iOS／Android 真機、Safari／WebKit、Cloud Manage app／CSP、VoiceOver／TalkBack 未實測則標 NOT VERIFIED，不得宣稱完成真機／無障礙全面驗收。

## 5. 後續仍獨立待辦（不在五頁外殼工程授權內）

正式「資料與設定」健康度清單及分母／欄位、第一版 Old UI 資料資格、正式 Active Sheet／持續登入、完整 Evidence→Digest coverage、OneBrain 協調、財報／EPS／PE／產業缺貨公式與實數來源、正式 Risk Cap／System Action，均各走獨立 Source／Schema／Security／Investment Decision Gate，不在外殼工程中順手接線。

## 6. Gate 判定與核准邊界

- **已核准**：以首屏安全與身分資料正確性為必要保護；不做臨時過渡導航；最小施工與驗收規劃。版型以 R7 為準。
- **未聲稱已通過**：具體像素、真瀏覽器高度、完整視覺 pixel parity、Auth／Sheet 實接、資料頁完整真資料、舊 JS 等價退役、production 切換。
- **不得合併條件**：首屏餘裕 <160px、缺任一必需測試／CI、真瀏覽器／等價安全證據不足、資料或權限造假、與現行 PR 衝突。以 fail-closed 回到本檔 Gate 調整，不要求客戶重覆核准同一方向。

## 7. 2026-11-16 裁示：「資料與設定」頁 NAS／Proxy 安全連線診斷（Issue #1110）

> **客戶已核准**在現有 New UI2 資料頁（現名「資料與設定」）安排 NAS／Proxy 連線檢查，避免使用者重新檢查或修改早已設定的舊 UI NAS、Proxy 與 Secrets。**本節只授權狹義診斷功能的最小施工，不等於部署、資料來源接線、投資資料資格或 Cloud 連線已通過**。待辦、owner／Gate／驗收生命週期唯一追蹤入口：[Issue #1110](https://github.com/linchen-20200325/my-stock-dashboard/issues/1110#issuecomment-6916608567)；不另開重複任務。

### 7.1 位置與內容（不改五頁導航）

- 在資料頁內新增 **「連線診斷」**（Mobile-first、簡潔資訊階層；配色依 R7 §2）。舊 UI「🔧 工具箱 → 🔎 資料診斷 → 進階診斷」只供參照；不得把舊 render、app.py 或其 session 邏輯直接移入 UI2。
- 狀態分四類：**NAS FastAPI 中繼、NAS Squid Proxy、已核准 API Provider、已發布資料的新鮮度**；最後一項是**獨立的資料發布狀態**，不得用 NAS 連通代替行情已更新。狀態須辨別 **未設定、尚未檢查、連線成功、連線失敗、認證未驗證**，沒有實際證據不顯示「正常」。
- 首屏只呈現簡短狀態摘要＋「檢查連線」手動按鈕；錯誤提示只用固定安全分類與最後檢查時間，不顯示 Secrets／網址／IP／內網位置／token／headers／例外原文／回應內容。

### 7.2 舊 UI First 重用與安全邊界

- 先核對 caller→service→L1→source：`src/ui/pages/api_diagnostic.py`、`src/data/proxy/proxy_helper.py`、`src/data/proxy/nas_server.py`、`src/data/proxy/yf_proxy.py`；優先沿用既有安全診斷與最小隔離的**唯讀 adapter**，不得為新 UI2 重新發明資料管線。
- **只在使用者主動點擊**時，才做固定 allowlist、有界次數、短 timeout 的安全探測；Streamlit rerun 不得自動對外探測。不得接受任意 URL／host 做 Proxy SSRF 測試，不得把 Secrets 或完整診斷結果寫進 repo、瀏覽器、公開 log。
- **NAS 安全前提**：舊 `nas_server.py` 在 `NAS_API_KEY` 未設定時，程式現狀可能允許未認證訪問；不能把該情況判為認證成功，未滿足認證／安全條件時應 fail-closed。既有 `verify=False` 為已知風險，診斷新功能不可擴大其使用或關閉新的 TLS 驗證；涉及 NAS server 安全修補／部署／CA／防火牆／Secrets 須另過安全 Gate，不要求使用者自行改。
- **UI2 Feed Gate**：不得偷偷新增 `src/services/ui2/real_feed.py` 外連或擴充已核准真實資料 I/O／來源白名單；如診斷與 G2F／資料頁 Wiring Gate 衝突，先提出最小裁示。不可因本功能取得新的 TWII／VIX／DXY／PMI 取數或發布資格。

### 7.3 完成條件與待驗範圍

- 必須有方案 A（既有能力直接重用）、B（最小唯讀診斷 adapter）、C（新建服務）的比對與對應本頁的精簡文字線框；僅在規則與 Gate 都容許的範圍施工。
- 測試涵蓋無設定／失效憑證／401、403／連線逾時／NAS 不可用／無自動探測／輸出遮罩／多 session 隔離，保留 fail-closed，無副作用。
- 非作者獨立 QA、同 head 原生 CI、merge 後 main CI、Cloud 實際連線驗收分開記錄。**GitHub code/CI PASS ≠ Cloud runtime NAS/APIs PASS**；缺 Cloud 證據維持 NOT VERIFIED，不宣告功能完成。
- #1107（UI2 Cloud）、#1116（ETF Managers）、#1119（workflow 清理 HOLD）、#1197（TWII DG-LIC/PIT HOLD）均平行追蹤到結案，但本節不解除任何既有 Gate，不修改 parquet、workflow、Risk Cap、OneBrain、Auth／Sheet 或正式 production cutover。
