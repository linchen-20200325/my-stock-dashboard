# DEC-230「正式生效 Gate」逐項差額清單（2026-12-05）

> **聲明（先讀）**
> - 這是**決策／核證清單**，不是授權、不是 Gate 通過證明、不是 QA PASS。
> - **單組撰寫，未經非作者 QA**（專案憲法 §-2 規則 6）。表內「已滿足」只代表撰寫者讀到的證據，不是第二組複驗。
> - **不改** `docs/DECISIONS.md`、`docs/BACKLOG.md`。DEC-230 的正式收口由原治理 writer 另案處理。
> - 基線：初稿 `origin/main` = `91fb8e0b`；**本次更新（STK-1315-CLOUD-ENTRY／S-B，2026-12-05）基線 `1b6e0257`**（`git rev-parse origin/main` 實測）。#1315 合併 commit = `c9437dac`（53 檔）；本清單與 S2 已隨 #1328 合併為 `4c8e3ba8`。
> - **更新範圍（S-B）**：只依 #1199 客戶 c7435964201、AI2 c7436635501 與 O-1328（c7434582284）更新 R-07／R-08／G-12 等列與 3 項非阻擋建議；**不改 `docs/DECISIONS.md`、`docs/BACKLOG.md`**。DEC 號待 G 新 PR，本檔一律稱「**待 G 新 DEC**」，不寫具體編號。
> - 本次更新同樣**單組撰寫，未經非作者 QA**；AI2 c7436635501 的「客戶原話」本檔**未見原文**（原文不在 repo、#1199 僅見 AI2 轉述，NV）。
> - 標記：**FACT**＝撰寫者直接讀到原文／跑過指令；**INFERENCE**＝由事實推論；**NV**＝未驗證。
> - ⚠️ DEC-230 內「最新有效規格／授權／差額追平」三要素只被概括，**逐項清單原文在 main 不存在**（見 G-01）。本表的逐項拆分是**整理，不是原文**。

## 0. 這份清單回答什麼

DEC-230 與 GPT 產品總管 c7428458251 都寫「產品技術方案採認，**正式生效**仍待 Gate」。本表把「Gate 到底還剩什麼」逐項列出，並標明誰能解除。

分類欄說明：

| 分類 | 意義 |
|---|---|
| AI2 可自裁施工 | 在既有授權內、不碰客戶保留或平台操作，可由 AI2 派工 |
| GPT 重大例外 | 需 GPT 產品總管具名答覆 |
| 客戶保留 | 對外動作、不可逆、或原文明定客戶才能決定 |
| 平台本人操作 | 只有客戶本人在 Google／Streamlit 平台上能做 |
| 證據缺口 | 原文或證據在 repo 內取不到，需先補證據才能分類 |

## 0.1 客戶裁示後更新（2026-12-05；S-B）

來源：#1199 c7435964201（客戶「STK-1315-REAL-READ-OWNER」裁示）、c7436635501（AI2 依客戶補答 Cloud 主檔＝`app_ui2.py` 的裁定）。**FACT**：我讀過這兩則原文。**NV**：客戶補答的原話不在 repo，僅見 AI2 轉述。

| 項 | 更新後狀態 | 範圍與限制 |
|---|---|---|
| R-07（地點／Cloud 入口／redirect URI） | **已解除**：第一次真讀直接開在**現有、Main file＝`app_ui2.py` 的 Cloud App**；不新開 App、不改 Main file（**不觸** Runbook 停損 5）。`redirect_uri`＝該 App 網址，與 GCP 登記值逐字相同；真網址由客戶自填，不進 repo | 部署 commit 是否含 #1315（`c9437dac`）、Cloud 實際行為＝**NV**（需客戶貼設定頁，不含 Secrets） |
| R-08／G-12（旗標授權） | **已解除**：`enabled` 由**客戶本人**填 secrets 時自行開啟；AI 不碰 secrets、不替開 | 授權人＝客戶本人；AI 不索取、不接收任何值 |
| N-1／N-2（DEC-230「真 OAuth／真 Sheet／Cloud 未准許」與 DEC-227「不得接真持股」） | **窄範圍取代（AI2 裁定 c7436635501）**：僅 ① 客戶本人單一帳號（`owner_email`）② 唯讀三 scope ③ 只讀 `portfolios!A:E` ④ 上述 Cloud App ⑤ `enabled` 由客戶本人自開；**範圍外照舊** | DECISIONS 的正式記錄＝**DEC-233**（#1331 `963bc2d4`，已合併；G1 c7448974779）；DEC-230 L11506–11508 原文不改，逐項處置以 DEC-233 為準，本檔不重述 |
| P3-LENS-SCOPE（G-13／R-09） | **AI2 裁定**：只擋持股 Lens／OneBrain 接線，**不擋**持股頁唯讀顯示本身；Lens 接線**仍未放行** | 裁定依據為 P1 c7433877835 的原文判讀（INFERENCE，原條文 r47 c7415799548 本檔未讀＝NV）；真讀後計數範圍仍是整張 `portfolios` 分頁（`ui2_holdings_readonly_service.py` 檔頭「未解」），Lens 接線前須另解 |
| **仍未解除** | DEC-227 六項 HOLD（列名 NV）、DG-LIC／PIT／COV／SCOPE、I1144-WIRING-GATE、NO-MAIL（維持）、真資料內容正確性／PIT／授權；**R-02 已由 DEC-233 收口**（治理面齊備；Cloud 部署版本 NV＝10 步文件 §4 步驟 1），10 步已由 AI2 於 2026-12-06 一次提出給客戶（c7448983423） | 本次裁示**未**解除上列仍未解除項 |

## 1. 逐項差額

### A. DEC-230 地位與「三要素」

| # | 項目 | 原文出處 | main 現況證據 | 狀態 | 分類 |
|---|---|---|---|---|---|
| G-01 | **三要素：最新有效規格／授權／差額追平**（逐項清單） | DEC-230 `docs/DECISIONS.md` L11454、L11456（「正式生效仍待候選原文所列最新有效規格／授權／差額追平 Gate」）；GPT c7428458251 §B「正式生效保留候選原文明定的最新有效規格/授權/差額追平Gate」 | **FACT**：main 的 DEC-230 只重複這個概括語，**沒有逐項定義**。**FACT**：「候選原文」是 #1315 合併前的 DEC-230 候選版；`git log --oneline -S"最新有效規格" -- docs/DECISIONS.md` 於 main 只有 `c9437dac` 一個 squash commit，**候選版原文不在 main 歷史**。**NV**：候選版是否列了逐項清單、列了什麼 | **證據缺口** | 證據缺口（需取得候選版原文：#1315 分支歷史或 #1199 對應留言） |
| G-01a | 三要素整理（**非原文**，僅供對照） | 同 G-01 | **INFERENCE**：(1) 最新有效規格＝現行 UI2 契約與 DEC-227／DEC-230 本身未被後續裁示取代；(2) 授權＝GPT／客戶對 Copy、B2／B3、DEC 編號等具名項的授權；(3) 差額追平＝#1315 合併後 main 與候選原文要求的差額為 0。三者的實際判準由原治理 writer 據候選原文定 | NV | GPT 重大例外（若候選原文取不到，需 GPT 說明三要素的實際範圍） |
| G-02 | DEC-230 正式生效狀態 | DEC-230 標題與 L11454：「正式生效仍待…Gate」；BACKLOG O1-1315-NB-1（`docs/BACKLOG.md` L3384） | **FACT**：標題以「【正式採認…」開頭，括號補句限縮；BACKLOG 稱殘餘為 nit | **差額**（未生效） | AI2 可自裁（收口由原治理 writer；本表不代收） |
| G-03 | 「去除歷史『待批』歧義」 | GPT c7428458251 §B：「複核DEC編號、真差額、去除歷史『待批』歧義」 | 見第 3 節 | **差額** | AI2 可自裁（原治理 writer 另案） |

### B. 前置條件（原文明列）

| # | 項目 | 原文出處 | main 現況證據 | 狀態 | 分類 |
|---|---|---|---|---|---|
| G-04 | **Copy 落地**（19 個 `DRAFT_TEXTS`） | GPT c7428458251 §B：「核准#1315現行head的15個…及4個列文字常數…無須客戶再審普通Copy」；DEC-230 L11505：「Copy 落地仍是 #1315 合併的前置之一，本條不審、不改字」；GPT：「Copy落地、正式DEC與所有適用前置完成才可執行#1315合併」 | **FACT**：`shared/ui2_contract/holdings_auth.py` 有 19 個 `DRAFT_*` 字串常數，`len(DRAFT_TEXTS)==19`（15 個原因／按鈕／狀態＋4 個列文字）。**FACT**：該檔僅 `c9437dac` 一個提交（`git log --oneline --follow -- shared/ui2_contract/holdings_auth.py`），故核准時的字樣＝main 現值（BACKLOG O1-1315-NB-6，L3389，亦稱兩 head 此檔逐位元相同）。**FACT（S2，已隨 #1328 合併為 `4c8e3ba8`）**：新增 `tests/test_p3_holdings_copy_frozen.py` 逐字凍結 19 項，並把 `holdings_auth.py` 檔頭 docstring「尚未經客戶審核」改為「已由 GPT c7428458251 §B 核准」。**不變**：字樣本身、常數名。**未解（INFERENCE）**：「落地」若指「字樣在程式內，且程式內標示與核准事實一致」，則 S2 合併後滿足；若另含畫面實測（390／1440 版面），見 G-05 | **已滿足**（字樣面；S2 已合併，O-1328 驗過 19 項逐字與 10 種突變）；畫面面向見 G-05 | 已完成（字樣不改） |
| G-04a | Copy 殘留與同檔註解 | 本表撰寫時讀碼 | **FACT（`1b6e0257` 實測，O-1328 建議 2 更正）**：`shared/ui2_contract/holdings_auth.py` **L50、L65** 的行內註解寫「未經客戶審核」（**不含「尚」字**）；`src/services/ui2/holdings_vm.py` **只有 L22**、`src/ui2/views/_holdings_controls.py` **L4** 寫「尚未經客戶審核」。可重跑指令：`git grep -n "未經客戶審核" -- src shared`（`"尚未經客戶"` 會漏掉前兩處，且另命中無關的 `shared/decision_digest.py:145`）。S2 只動 `holdings_auth.py` 檔頭 docstring | **差額**（文字不一致，非字樣） | AI2 可自裁（但屬 `src/` 檔，且 `src/ui2/**` 受 DEC-137 `source_hash` 涵蓋，改動會使 UI2 量測證據過期；動前須評估） |
| G-05 | 持股表槽在 390／1440 的實際版面 | BACKLOG L3392 「↳ NV」（O-1315-d c7430637185；d2 c7431200208） | **FACT**：BACKLOG 記為 NV，稱 DEC-137 證據只涵蓋「槽未啟用」舊版面。**NV**：本表未量測 | **NV** | AI2 可自裁（量測屬唯讀；但量測需瀏覽器環境，且 `src/ui2/**` 改動連動證據重產） |
| G-06 | **B2／B3**（原稱 tally 邊界） | GPT c7428458251 §A（#1315 列）：「原B3 tally零caller不動；B2-A僅一檔，c7416287338精確放行、c7416468779」；DEC-230 L11504 | **FACT**：`pytest tests/test_onebrain_gx1_l1_tally.py tests/test_v2_silent_fail_b10_sheet.py` 於 main 為 `65 passed`。**FACT（O-1328 建議 1 更正，我已於 `1b6e0257` 複驗）**：允許傳 `keep_blank` 的檔清單在 **`tests/test_v2_silent_fail_b10_sheet.py` L382–385**（不是 `test_onebrain_gx1_l1_tally.py`），其中含 `src/data/portfolio/sheet_readonly_client.py`（即 B2-A 的那一檔）。**NV**：c7416287338、c7416468779 原文本表未讀；DEC-230 自己也標「未重讀」 | 測試面**已滿足**；授權原文 **NV** | AI2 可自裁（核對留言原文）／證據缺口 |
| G-07 | **DEC 編號與衝突** | GPT c7428458251 §B「複核DEC編號」；DEC-230 L11468–11471 | **FACT**：DEC-230 已在 main。**FACT**：DEC-230 自記「#1313 占 DEC-229」；本表未重查目前各 open PR 的 DEC 最大號（**NV**，快照會過期） | NV | AI2 可自裁 |
| G-08 | **非作者 QA** | DEC-230 L11513：「本條文字是否已被 O 或其他非作者核過：不確定」；DEC-230 L11465：「本次改寫者只讀了 c7428458251」 | **FACT**：DEC-230 自述單組撰寫、他處留言原文未重讀。**FACT**：BACKLOG L3380 稱 O-1315-d／d2 驗過 #1315 程式面與 DEC 地位行補句，**未稱驗過 DEC-230 全文** | **差額**（DEC 文字面） | AI2 可自裁（派非作者 QA） |

### C. 授權邊界（採認不等於放行）

| # | 項目 | 原文出處 | main 現況證據 | 狀態 | 分類 |
|---|---|---|---|---|---|
| G-09 | **真 OAuth** | DEC-230 L11506：「未核准…D5『本人官方 OAuth』照舊保留，待原條件具備時另行處理」；GPT c7428458251 §A：「原真OAuth、真Sheet、Cloud、P3-LENS-SCOPE不放行」 | **FACT**：`app_ui2.py` L33、L109 呼叫 `run_holdings_readonly()`（零參數）；`.streamlit/secrets.toml.example` L24 以下為**註解佔位**，旗標預設關。**FACT**：程式沒有額外「已核准」硬開關，只有 secrets 旗標（見 STK-1315-D5-GAP c7433877835 ①，**FACT 該留言原文已讀**） | **未核准（原文）→ 窄範圍取代**（見 §0.1：本人單一帳號／三唯讀 scope／`portfolios!A:E`／現有 `app_ui2.py` Cloud App／本人自開旗標；DEC 記錄待 G 新 DEC）。範圍外維持 HOLD | 客戶保留＋平台本人操作（見 S3 文件） |
| G-10 | **真 Google Sheet 讀取** | DEC-230 L11507；GPT c7428458251 §A | 同 G-09 | **未核准（原文）→ 同 G-09 窄範圍取代**（只讀 `portfolios!A:E`、單一 `owner_email`）；範圍外維持 HOLD | 客戶保留 |
| G-11 | **Cloud** | DEC-230 L11508；GPT c7428458251 §A | **FACT**：repo 內無 Cloud 核准紀錄（DEC-230 明示未核准）。**NV**：Cloud 實際部署 SHA／runtime（BACKLOG L3420「NOT VERIFIED」） | **未核准（原文）→ 窄範圍取代**：僅現有 Main file＝`app_ui2.py` 的 Cloud App；不改 Main file、不新開 App；部署 SHA／runtime 仍 NV | 客戶保留（已就窄範圍裁示） |
| G-12 | **旗標由誰授權開、何時開** | 無 | **FACT**：DEC-230、DEC-227、本批讀到的 GPT 裁示與 BACKLOG §E 均**無**此句。**FACT（轉述）**：STK-1315-D5-GAP c7433877835 稱 #1199 全文（16 頁 1592 則）查無此句——該搜尋結論來自該留言，**本表未重做**，屬 NV | **已解除（c7435964201）**：旗標由**客戶本人**填 secrets 時自行開啟；AI 不替開、不碰 secrets。（原差額＝無人被授權，已由客戶本人裁示填補） | 客戶本人 |
| G-13 | **P3-LENS-SCOPE** | BACKLOG L3296、L3401；DEC-230 L11509；GPT c7428458251 §A | **FACT**：BACKLOG 稱「持股 Lens 接線前必須解掉…**GPT 未放行**持股 Lens」，並稱「不擋 #1315」。**NV（原文未寫）**：它是否擋「真讀」本身——r47 c7415799548 原文本表未讀。**INFERENCE**：條文語意只擋「持股 Lens 接線」，不直接擋真讀；但真讀後的計數範圍＝整張 `portfolios` 分頁（`ui2_holdings_readonly_service.py` 檔頭「未解」）。不可據此推定「真讀不受影響」 | 維持未放行；**AI2 裁定（c7436635501）**：只擋持股 Lens／OneBrain 接線，**不擋**持股頁唯讀顯示本身。依據＝P1 c7433877835 原文判讀（INFERENCE；r47 c7415799548 原文本檔未讀＝NV）。真讀後計數範圍＝整張 `portfolios` 分頁，Lens 接線前須另解 | 已由 AI2 就真讀範圍裁定；Lens 接線仍需 GPT 放行 |
| G-14 | **合併須 squash** | DEC-230 L11510 | **FACT**：#1315 已以 `c9437dac` 合併（GPT c7433773302 稱已合併並與 r68／r69 一致） | 已執行 | — |

### D. DEC-227 六項 HOLD 與其他 Gate

| # | 項目 | 原文出處 | main 現況證據 | 狀態 | 分類 |
|---|---|---|---|---|---|
| G-15 | **DEC-227 六項 HOLD** | DEC-227（L11389 起）L11398：「六項 HOLD、DG-LIC／DG-PIT／DG-COV／DG-SCOPE、I1144-WIRING-GATE 不因本條解除」 | **FACT**：DEC-227 全文**只寫「六項 HOLD」，未逐項列名**（`grep -n "六項 HOLD" docs/DECISIONS.md` 僅命中 L11398 等引用處，無列舉）。**NV**：六項是哪六項（來源應是 #1199 R23.4 comment 7205711405，本表未讀）。**INFERENCE（不可當事實）**：與 DEC-226 L11385 的 HOLD 清單（v1.1、#1237 NAS、Cloud、真持股、Sheet／OAuth、Secrets…）有重疊 | 維持 HOLD；**列名 NV** | 證據缺口 |
| G-16 | DG-LIC／DG-PIT／DG-COV／DG-SCOPE、I1144-WIRING-GATE | DEC-230 L11511；`PROJECT_RULES.md` L262 | **FACT**：均「不因本條解除」。**NV**：這些 Gate 與「持股唯讀」的關聯（DG-LIC／PIT／COV 的條文出自 Digest 與資料授權研究，DEC `docs/DECISIONS.md` L8196、L8220） | 維持 HOLD | 客戶保留／GPT 重大例外（依各 Gate 原文） |
| G-17 | **NO-MAIL** | GPT c7428458251 §A（#1314 列）「NO-MAIL不變」；c7433773302 Q6「NO-MAIL仍有效」 | **FACT（O-1328 建議 3 更正）**：NO-MAIL 的**原文在 #1199 客戶 c7416804517**（STK-R29-D1-MAIL：拒絕對 TWSE OpenAPI、證期局或其他外部窗口寄信；本檔已讀該則）。初稿寫「定義原文不在 repo」＝只對 **repo 內**成立（初稿基線 `git grep NO-MAIL` 於 main 0 命中；`1b6e0257` 起僅命中 vnext 文件本身），不代表原文不存在。**範圍**：該裁示針對 TWSE 排程／對外聯繫，**與 DEC-230 持股真讀前置無直接關係**（DEC-230 全文與 D5-GAP 第 10 列皆如此）；本檔列於此處只是因為 GPT c7428458251 §A／c7433773302 Q6 重申「NO-MAIL 仍有效」，**它不是持股真讀的 Gate** | 維持有效（客戶保留的是「不對外寄信」）；**不屬 DEC-230 差額 Gate** | 客戶保留；無證據缺口（原文＝c7416804517） |

### E. 非阻斷建議（BACKLOG §E）

| # | 項目 | 原文出處 | main 現況證據 | 狀態 | 分類 |
|---|---|---|---|---|---|
| G-18 | O1-1315-NB-1：標題仍以「正式採認」開頭 | BACKLOG L3384 | **FACT**：已補括號限縮；殘餘 nit | 已處理（殘餘 nit） | AI2 可自裁（原治理 writer 收口時處理） |
| G-19 | O1-1315-NB-2：HTML 出口 escape 無測試 | BACKLOG L3385 | **FACT**：標「已處理」（`tests/test_p3_holdings_slot_escape.py`）；`git ls-files tests/test_p3_holdings_slot_escape.py` 命中 | 已處理 | — |
| G-20 | O1-1315-NB-3：👤 持股卡 `metric_card_html` ticker escape 守衛 | BACKLOG L3386 | **FACT**：BACKLOG 標「待辦」；`91fb8e0b` 的提交標題為「STK-1315-ESC-GUARD：👤 持股卡 metric_card_html 惡意 ticker 轉義守衛」（`git log -1`）。**INFERENCE**：該提交應已處理 NB-3；BACKLOG 該列未更新。**NV**：未讀該提交內容 | 疑已處理（BACKLOG 待更新） | AI2 可自裁（核對後更新） |
| G-21 | O1-1315-NB-4：PR 描述與 docstring 不符、`assert_inert` 子字串 | BACKLOG L3387 | **FACT**：標待辦；PR 已合併，描述僅供追溯 | 待辦（nit） | AI2 可自裁 |
| G-22 | O1-1315-NB-5：`operable` docstring 與突變存活（M06／M48／M44／M45） | BACKLOG L3388 | **FACT**：標待辦，非阻擋、服務層實際不產出此形狀 | 待辦 | AI2 可自裁（GPT c7433773302 另稱「不為填滿三線做非阻斷守衛」，優先序低） |
| G-23 | O1-1315-NB-6：`DRAFT_TEXTS` 無逐字凍結 | BACKLOG L3389 | **FACT（S2，已隨 #1328 合併）**：`tests/test_p3_holdings_copy_frozen.py` 補上 | **已處理**（BACKLOG L3389 仍寫「待辦」，待原治理 writer 更新） | AI2 可自裁 |
| G-24 | O1-1315-NB-7：DEC-230 (3)「17 檔」 vs 現況 18 檔 | BACKLOG L3390 | **FACT**：`ls tests/test_p3_holdings_*.py | wc -l` 於 main 初稿基線（`91fb8e0b`）為 **19 檔**，S2 合併後（`1b6e0257`）為 **20**；DEC-230 寫 17、BACKLOG 寫 18，數字已漂移。**NV**：漂移是哪些後續提交造成DEC-230 內文已自註「撰寫時量測」 | 待辦（nit） | AI2 可自裁 |
| G-25 | O1-1315-NB-8：💼 operable 時「尚未開放」字樣矛盾 | BACKLOG L3391、L3399（P3-COPY-RESIDUAL） | **FACT**：轉 P3-COPY-RESIDUAL，產品裁示。GPT c7428458251 §B 已裁「功能實際可操作時（旗標開且配置有效）不並列同功能『尚未開放』」；「若需實質改碼，由原owner只修該差額」 | 方向已裁；是否已改碼 **NV** | AI2 可自裁（依 GPT 已答覆） |

## 2. 現在誰能做什麼（摘要）

> **2026-12-05 更新（S-B）**：下列分類以初稿為底；客戶 c7435964201／AI2 c7436635501 後，**G-12、R-07、R-08 已解除，G-13 的「是否擋真讀」已由 AI2 裁定（只擋 Lens 接線）**，G-09～G-11 改為「窄範圍取代」（見 §0.1）。仍開放的是 R-02 的 G-01／G-06／G-07／G-08、G-15、G-02／G-03 文字面與 DEC 記錄（待 G 新 DEC）。

**FACT／INFERENCE 分開**：

- **AI2 可自裁（INFERENCE，依 GPT c7433773302「先定位已合併證據對原D5/真讀前置的剩餘差額」與 c7428458251）**：G-02、G-03、G-04（S2）、G-04a、G-07、G-08、G-18～G-25 的文件／測試層面。
- **GPT 重大例外**：G-01a（三要素實際範圍，若原文取不到）。~~G-13（P3-LENS-SCOPE 是否擋真讀）~~ → **已由 AI2 裁定**（見 §0.1；Lens 接線仍待 GPT）。
- **客戶保留**：~~G-09～G-12~~ → **已就窄範圍裁示**（見 §0.1，範圍外維持客戶保留）；G-17（NO-MAIL，維持，非 DEC-230 差額 Gate）。
- **平台本人操作**：GCP OAuth client、本人 secrets、本人登入（見 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md`）。
- **證據缺口**：G-01（候選原文）、G-15（六項 HOLD 列名）、G-06（兩則放行留言原文）。~~G-17（NO-MAIL 定義）~~ → 已補出處 c7416804517。

## 3. 歷史「待批」歧義：DEC-230 內可能被誤讀的字樣（只列出，不改 DEC）

> 範圍：`docs/DECISIONS.md` L11452–L11513（`sed -n 11452,11513p`）與同段引用。**FACT**：下列是撰寫者認為可能被誤讀的字面；是否須改由原治理 writer 判斷。

| # | 位置 | 字樣 | 可能的誤讀 | 較準確的讀法（INFERENCE） |
|---|---|---|---|---|
| W-1 | 標題 L11452 | 「【正式採認…」 | 讀成「已正式生效」。BACKLOG L3384 亦承認殘餘字面風險 | 採認的是產品技術方案；生效待 Gate |
| W-2 | 標題 L11452 | 「產品總管建議、客戶收件確認」 | 讀成「客戶已核准」。L11466 另寫「非客戶親撰條文」 | 客戶只確認收件，不是核准 |
| W-3 | L11456 | 「Copy 落地、正式 DEC 與所有適用前置完成才可執行 #1315 合併」 | 讀成「合併前須完成」；但 #1315 已於 `c9437dac` 合併，與該句**時序不一致**（INFERENCE：該句寫於合併前，現屬歷史表述） | 現為歷史前置；「是否已全數滿足」由 G-04 等逐項核 |
| W-4 | L11505 | 「Copy 落地仍是 #1315 合併的前置之一」 | 同 W-3；且「落地」未定義（見 G-04） | 同上 |
| W-5 | L11506 | 「D5『本人官方 OAuth』照舊保留，待原條件具備時另行處理」 | 讀成「條件具備後即可真讀」。**FACT**：STK-1315-D5-GAP c7433877835 指出「本人官方 OAuth」只見 GPT c7428458251 與 DEC-230，**非客戶或 ENG 原話**；D5 原文是 STK-R29-D5（c7410454731 §4 表 D5 列） | 「條件具備」＝D5 原文列的前置＋G-09～G-12；不是自動放行 |
| W-6 | L11504 | 「B2-A 僅限一檔、已由所引留言精確放行」 | 讀成「原文已驗」。**FACT**：同行自註「所引兩則留言原文本次未重讀」 | 轉述，原文 NV（G-06） |
| W-7 | L11465、L11513 | 「本次未重讀」「待非作者核對」 | 讀成「已核對」的反面——**FACT**：這兩處明示**未**核對 | 見 G-08 |
| W-8 | 候選與正式 | 「候選原文」「最新有效規格」 | 讀成 main 上有一份「候選原文」可對照。**FACT**：main 無此文（G-01） | 見 G-01 |
| W-9 | 「待批」 | **FACT**：DEC-230 L11459 引 GPT 要求「去除歷史『待批』歧義」，但 L11452–L11513 範圍內「待批」字樣僅出現於該引述處（`sed -n 11452,11513p docs/DECISIONS.md \| grep -n 待批`）；歷史「待批」多半在已不在 main 的候選版。**NV**：候選版內何處寫了「待批」 | 無法從 main 判斷；與 G-01 同根因 | 證據缺口 |
| W-10 | L11513 | 「不宣稱任何功能已接線」 | 與 `app_ui2.py` L33／L109 的**實際呼叫**並讀可能被誤讀為矛盾。**FACT**：呼叫存在，但預設旗標關、未設定時為 no-op（`src/services/ui2_holdings_readonly_service.py` 檔頭第 1 點） | 「接線」＝程式已呼叫；「功能上線」＝尚未 |

## 4. 撰寫者查證與限制

- **查證指令（可重跑）**：
  - `git rev-parse origin/main`（`91fb8e0b…`）；`git log --oneline --follow -- shared/ui2_contract/holdings_auth.py`
  - `sed -n 11452,11513p docs/DECISIONS.md`；`grep -n "六項 HOLD" docs/DECISIONS.md`；`git grep -n "NO-MAIL"`（0 命中）
  - `git grep -n "尚未經客戶" -- src shared`；`ls tests/test_p3_holdings_*.py | wc -l`（19）
  - `pytest tests/test_onebrain_gx1_l1_tally.py tests/test_v2_silent_fail_b10_sheet.py -q`（65 passed）
- **讀過的原文**：GPT c7428458251、c7433773302、c7415351905（HG-1315-O）、c7415509429（r44）、STK-R29-D5（c7410454731）、STK-1315-D5-GAP（c7433877835 前半）；DEC-227 L11389–11398、DEC-230 全文；BACKLOG §E。
- **未讀的原文**：r47 c7410270112／c7415799548、O c7419414428／c7420905241／c7430637185／c7431200208、c7416287338、c7416468779、R23.4 c7205711405。表內凡依賴它們處均標轉述或 NV。
- **全稱句查證**：「`git grep NO-MAIL` 於 main 0 命中」「DEC-227 未列名六項 HOLD」「`尚未經客戶` 於 `src`／`shared` 的命中處」均由上列指令得出；其餘全稱句（例如 #1199 全文無「旗標由誰授權」）**非本表查證，來自 c7433877835，NV**。
- **S-B 更新（2026-12-05）查證**：`git rev-parse origin/main`（`1b6e0257`）；`git grep -n "未經客戶審核" -- src shared`（3 檔 4 處：`holdings_auth.py` L50／L65、`holdings_vm.py` L22、`_holdings_controls.py` L4）；`grep -n keep_blank tests/test_v2_silent_fail_b10_sheet.py`；`ls tests/test_p3_holdings_*.py | wc -l`（20）；讀 #1199 c7435964201、c7436635501、c7434582284（O-1328）、c7416804517。
- **本表未處理**：真資料、真網路（零 GET）、Secrets（未讀不寫）、對外通知（NO-MAIL）。
