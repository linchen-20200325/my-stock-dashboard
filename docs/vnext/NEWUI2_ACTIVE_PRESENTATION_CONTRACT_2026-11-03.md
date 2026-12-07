# New UI2 Active Presentation Contract（R7 之下現行唯一有效；以 R7 為準；2026-11-03）

> 📌 **現行讀法（C-P0-R3 取代式整併）**：現行產品目標與五頁布局／🗂資料與設定頁／導覽＝R7（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2、§3）。本檔仍有效者為 Presentation Compression≠Information Loss、Missing、Risk Cap、Evidence/Digest 等語意（依 DEC-128；與其他文件衝突時以本文件與 DEC-128 為準，R7 另有規定者除外）；本檔下方四頁硬上限、Drawer、rail、👤我的承載完整資料健康度、手機底部四格等條文僅作歷史／安全回歸基線，**不可作新施工指令**，亦不得依舊 L2／L3 expander 條文施工。🗂資料頁、Cloud、正式 Auth／Sheet／來源、OneBrain、完整 C1～C7 驗收的現況以 HANDOFF／PROJECT_STATE 為準，不因本檔而視為通過。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l3`，sha256 `345f529f6cccd0eeffb2de7a4cf990b185d17ca0c9e83124655dde6498db88c9`）

> 📌 **現行入口（R7 單一入口）**：現行產品目標與五頁布局／🗂資料與設定頁／導覽＝R7（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2、§3；客戶核准 [#1199 c7479212103](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7479212103)）。2026-12-06 R6 取代式整併（STK-R6-INTEG；客戶核准 R6〔[c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)〕；整併裁示 AI2〔c7455170503〕；採用與取代鏈見 `docs/DECISIONS.md` DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準））已由 R7 取代為歷史層：**§13「R6 取代式整併層」只作歷史證據／未變需求索引**（標題與守衛釘住，保留），R7 未改處沿用。目標層**不是已發行產品、不放行任何 Gate**（資料權利、Auth、Provider、部署、金融公式、通知皆不變），**不宣稱既有 UI 已變更**。§1～§12 原文保留作**安全語意與回歸基線**（非新施工指令）；§2／§2.5／§3.3／§3.4／§5／§7 的標題與正文保留（被守衛釘住）。仍然只有這一套 Active SSOT，不並存第二份。

> 📌 **2026-11-07 DEC-146（歷史）**：當時方向為頂部兩列導覽；現行導覽＝R7 §2（桌機固定左導覽、手機上方五格不橫捲）。既有 Missing/Risk Cap/Digest/JS_V4/a11y/viewport 等守衛依舊有效，真瀏覽器與 CI/QA 未過不得合併工程 PR；未核准正式 Auth/Sheet/source/schema/公式/OneBrain runtime。五頁核准視覺方向見 [五頁核准視覺方向與安全 Gate](NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md)。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l7`，sha256 `c6a0245c9f57a4377f924de659c0af63641bdf56084d2ef5edad18348a176954`）

> 📌 **範圍（R7 單一入口）**：本檔 §1～§12 所述四頁 runtime、頂部五頁導覽（2026-11-06 方向，#1030／#1045）、桌機左 rail／手機 Drawer 與 Dark-only 等舊布局，**僅作歷史與安全回歸基線**，已被 R7 取代；現行五頁（📊市場／🎯標的／💼持有／👤我的／🗂資料與設定）、導覽（桌機固定左導覽、手機上方五格）與主題＝R7 §2。完整來源健康度集中🗂資料與設定、投資頁保留必要 source／as_of／缺值。**尚未獲准直接改 Layout、OAuth／Sheet、路由、JS、正式資料或 OneBrain Runtime**；此文件已批准的投資語意、Missing、Risk Cap、Digest 與目前安全回歸要求繼續有效。不要把此註當「已實作五頁」。


> ## ⛔ 讀我先：這是**現行唯一有效**的 New UI2 presentation contract
>
> 📌 **2026-11-04 DEC-134（歷史；手機 Drawer 已退役）**：現行手機導覽＝上方五格（R7 §2）。DEC-134 曾取代本檔手機固定底部四格的定位／呈現規則，細節見 [NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md](NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md)（歷史）；不因舊文仍在而恢復底部四格。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l14`，sha256 `8b0fe89de6637a236c3bfcd2b9e547a0337ff897ff074cfc7a02abe02b036099`）
>
> 📌 **2026-11-04 較新客戶裁示（DEC-135，視覺參考及頁面彈性；歷史，現行頁數與頁名＝R7 §2）**：以客戶提供四面板設計參考作為後續視覺基準；**四頁（當時）為核心，不再是永久硬上限**。本檔出現「不得新增第五頁」等條文，僅其**頁數上限部分**被較新裁示取代。新增主頁或次層頁須先論證獨立使用者任務、比較方案、提供正式線框與資料契約，未指定立即增加任何頁。見 [NEWUI2_VISUAL_REFERENCE_AND_PAGE_EXPANSION_2026-11-04.md](NEWUI2_VISUAL_REFERENCE_AND_PAGE_EXPANSION_2026-11-04.md)。附圖中的數值與投資訊號均非正式證據。
>
> **四頁逐區塊施工附件（歷史／四頁 runtime 回歸附件；新施工以 R7 為準；乾淨、無舊 expander 施工句）**：[`NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`](NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md)。施工時讀**本 Active Contract＋該附件**；2026-11-02 舊 Wireframes 只作歷史／不衝突細節的查核，**不可直接當新 UI2 的施工腳本**。附件不是新的客戶 Decision，所有 Pending／Gate 仍有效。
>
>
> **與其他文件衝突時，以本文件與 `docs/DECISIONS.md` DEC-128 為準。** 不得要求任何 session 自己猜「哪一段比較新」：下列舊條文**全部已降為 `SUPERSEDED / HISTORICAL — NOT ACTIVE`**（歷史證據保留、原文一字不刪），其清單見 §10 與 DEC-128 §二（S21～S35）。**⛔ 不得依舊 Wireframes／Freeze／Presentation Contract 內「▸ 為什麼（L2）」「▸ 指標明細（16 項）（L3）」「▸ 原始資料表／工程診斷（L3）」等 L2／L3 expander 條文施工。**
>
> ### Active interpretation（11 點；客戶 2026-11-03 (14) §4；新 session 只能得到這一套）
>
> 1. Presentation Compression ≠ Information Loss　2. 簡單但不能失去判讀能力　3. Chart-first　4. 主要圖表提供精簡 SPEC　5. 四個主要投資頁不承載完整 L2／L3 diagnostics　6. 完整 Evidence 仍保留　7. 👤 我的 → 資料健康度　8. UI ViewModel ≠ Decision Digest　9. OneBrain 讀完整正式 Evidence（⛔ 只能讀 UI slice 的讀法不是 Active）　10. **桌機左側有 Login＋Auth Status（compact Account Area，§2.5）**　11. **手機仍只有四格導航**
>
> - **決策來源**：客戶 2026-11-03 指示 (13)（逐字見 DEC-128 fence）與追加裁示 (14)（逐字見 DEC-129 fence；**優先於 (13) 衝突處**）。**本文件不是新的客戶裁示**。📌 **2026-11-03 客戶 (15) 覆核（`docs/DECISIONS.md` DEC-130，逐字 fence）**：DEC-128 §四 (a)(b)(c) 三項已由 ~~PROVISIONAL~~ **升為正式 Active interpretation**——(a) 為**有條件同意**（Data State 五態與 Capability／Implementation Availability 兩軸分離，見 §5）、(b)(c) 同意並附客戶新增限制（§3.2／§3.4／§6）。凡標「撰寫組暫定」者（非 (a)(b)(c)）仍是 AI 總管暫定讀法、未經客戶覆核（見 §11）。
> - **src 註解與 docstring 若與本契約衝突，以本契約為準**（現存過時註解已登記 `docs/BACKLOG.md` §5.1.26 `NUI2-COMMENT-DOCSTRING-SYNC`，待 UI 批 P1／P3 改；本批不改 src）。
> - **範圍**：只管 New UI2（`src/ui2/**`、`src/services/ui2/**`、`shared/ui2_contract/**`、`app_ui2.py`）的**四個正式投資頁（歷史範圍；現行五頁＝R7 §2）** Human Presentation 與其周邊（資料健康度、Preview 控制、OneBrain Outlook 區塊、projection 邊界）。Old UI／Legacy New UI 不在範圍（凍結，不刪不改）。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w16-ac-l29`，sha256 `1879003716a6f6010ef3abe0cf27f726f255a22166637979cb0368bbb529a409`）
> - **不改**：資料語意（DEC-124）、Single Action Authority、Risk Cap、System Action 語意、Decision Digest schema、任何公式／門檻／source。
> - **本批沒有改任何 UI 程式**（只改 docs 與測試清理，DEC-129 §四）：現行 Preview 與本文件有落差，屬 **implementation deviation**（§9），由後續 UI correction 批（`docs/BACKLOG.md` §5.1.26）修正；**⛔ 不得反過來改本文件去配合現行 UI**（客戶 (12)-6）。

---

## §1 最高原則：Presentation Compression ≠ Information Loss

1. UI 越簡潔，Decision Context **不能**越少。簡單，但不能失去判讀能力。
2. New UI2 Human UI＝**簡潔、Chart-first、關鍵判斷優先、少量必要 evidence、source／as_of／freshness micro-tag、不堆完整資料清單**。
3. 完整資料仍保存在 backend Evidence／Decision Context；「從 UI 移除」**不等於**刪資料（§8 清單）。
4. 判讀能力的檢驗：看完第一屏，使用者仍答得出「現在狀態？要不要行動？依據是什麼？資料可信嗎？」——這四問的**答案**留在 Human UI，**推導過程的全部明細**移到資料健康度／Evidence。

## §2 四頁正式 Human UI 與每頁優先順序

正式主頁（歷史契約基線；現行五頁目標＝R7 §2：📊 市場／🎯 標的／💼 持有／👤 我的／🗂 資料與設定，頁數上限已由 DEC-135 取代）。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l44`，sha256 `265f546226903574a3df966657dee56605119fb165c8e2ade2265637a35df290`）

> 📌 **R6（2026-12-06；DEC-236；目標層，見 §13.1 #1）**：本節「只有四個…不得新增第五頁」的**頁數上限**早已被 DEC-135／DEC-142／DEC-146 取代為五頁（📊🎯💼👤🗂）；R6 進一步把共同五頁目標定名為**市場／標的／持有／我的／資料與設定**（持股→持有、資料→資料與設定）。標題與上段原文保留為歷史錨點；各頁「優先順序」維持有效。

每頁由上到下的優先順序（客戶 (13)-2；與 Wireframes §1 第一屏四問、DEC-127 順序**相容**）：

1. **狀態／結論**
2. **是否需注意／正式 Action State**（只呈現來自正式 deterministic action state 的動作；無動作＝「今日無需調整」或 `⬜`，⛔ 硬填）
3. **主要圖表**（Chart-first，§4）
4. **關鍵 evidence**（少量必要；例：兩套刻度、價格資料日、Risk Cap 完整性 chip、外幣逐字句——Presentation Contract §16 保留者）
5. **必要數字**
6. **簡短 source／as_of／limitation**（micro-tag；一行）

> 四問是**資訊需求**，不要求視覺 DOM 逐字 1→2→3→4（DEC-127 第 1 點）；frozen visual contract 優先決定排版。

### §2.5 桌機左側 Navigation Rail 與 compact Account Area（客戶 (14) §1；DEC-129）

> 📌 **R6（2026-12-06；DEC-236；見 §13.1 #2～#3）**：桌機現行（DEC-146）為頂端兩列導覽、不留左 rail；R6 目標改為**桌機固定左導覽五頁＋頂列頁名／資料日期／狀態／帳號**、手機**上方五格**（取代 DEC-146 第二列橫滑）。**目前 main 實作（R6-UI-S1，#1406）：桌機＝左側固定五頁導覽（可收合）、手機＝頂端狀態列＋其下五格導覽；手機 drawer 已退役、零 JS；R6 稱「股票現行 drawer」為現況描述過時，事實更正見 §13 開頭**（原句逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w3-active-l61`，sha256 `e43e0075c7155aa6366831ab967122c46a92c365160972db4c058b3531601501`）。本節 Account Area 規則（⛔ 顯示 secret／credential、⛔ 從 URL 猜登入、Auth State 只來自正式 auth contract）**保留**。

- **桌機（1440）結構（歷史）**：Product／Logo → Login／Auth Status（compact Account Area）→ 市場 → 標的 → 持股 → 我的；現行桌機＝固定左導覽、手機＝上方五格（R7 §2）；DEC-134 手機 Drawer 已退役；Wireframes §0.4 手機部分、DEC-127 導覽餘裕不變。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l63`，sha256 `fd87f2a26029fe9e9b75bd2b1bd14c567e7c8d1d02f0139b54e3a598727ff1b1`）
- **未登入**：「登入」＋「⬜ 尚未登入」（客戶明示採用該字面）；**已登入**：「✅ 已登入」＋必要使用者識別＋登出入口。可選一行 Sheet／Portfolio selection compact status——**僅限已有正式 contract**，⛔ 新語意。
- **Account Area 不算第五頁、不增第五個主導航；⛔ 顯示 secret／credential；⛔ 從 URL／query parameter 猜登入狀態。**
- **Authentication State 必須來自正式 auth contract。⚠ 目前 repo 沒有 New UI2 用的正式 auth contract**：Preview 殼的 `ui2_account` selectbox（signed_out／signed_in／unavailable）只是**開發面 FAKE 場景**，**不是 auth contract**，不得當登入狀態來源；真實 auth 架構（OAuth 本體）屬 Opus 5.5＋High Gate（`NUI2-AUTH-CONTRACT-GATE`），本文件**不設計它**。
- 與 👤 我的頁內「連線狀態」的分工：頁內連線卡只出現一次（§3.4）；Account Area 只放 compact 狀態，兩者資料來源須同一個 auth contract（避免兩套登入狀態）。

## §3 各頁「應有／不應有」（L1 為主；L2／L3 明細移出的內容改放哪裡）

> **形態規則**（📊🎯💼 整頁 0 個完整 evidence expander；👤 的稽核面入口〔Digest Viewer L1、Rule Registry，預設收合〕為明列例外〔Active：DEC-130 (b)，預設收合、不搶主 UI；~~⚠ PROVISIONAL (b)①~~ 📌 已升格〕，但 👤 同樣不得有「為什麼／指標明細／原始資料／工程診斷」類 evidence expander）：四頁 Human VM 的 `SectionVM.level` 只允許 `L1` 與「關鍵 evidence 精簡層」；**⛔ 不得出現任何標示 L2／L3 的 expander、標題或標籤**（資料健康度的 Level 3 developer diagnostics 除外，見 §5）。「精簡 evidence」＝單行／小 chip／圖下方 SPEC 行／必要數字旁的 micro-tag，**不是**被摺起來的段落。

> 📌 **2026-11-20 指向性註記（DEC-209；append-only，上文一字未動；有意識的範圍性例外，不是漏刪；決策者 客戶「同意」，#1199 comment [7025346343](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7025346343)，該留言為 GPT 總管對客戶直接回答的轉錄）**：上段「📊🎯💼 整頁 0 個完整 evidence expander」＋「👤 為明列例外」維持；另有**客戶特定例外**：🗂 資料頁 **僅 Real-data Preview** 多一個預設收合 L2「各項明細」（`data_freshness_items`；八項固定順序），`SHOWN_FOLDS` 因此為 4 項。FAKE 軸無此區塊；不是全域解凍，不開放其他頁／其他 section。見 `docs/DECISIONS.md` DEC-209。

### 3.1 📊 市場

| 應有（順序依 Wireframes §2.1／§2.2 與 DEC-127；`KEEP`） | 不應有（Human UI） | 移出內容的新去處 |
|---|---|---|
| 頁首 → 🚀 更新今日戰情 CTA（含不可用原因）→ 今日結論（逐字）→ ~~市場目前狀態（五態；⛔ 偏多／中性／偏空）／Risk Cap（`⬜ 無法判定`）／今日主要風險（L1；退化句逐字）→ 是否需要行動~~ 📌 **最小文字勘誤（2026-11-04，客戶確認，DEC-133；有意識的勘誤，不是漏刪；決策者 客戶〔順序結論〕、AI 總管〔文字〕）**：原句是「桌機三 tile」排法的扁平轉述，套到手機會與客戶已核准的 Wireframes §2.1／DEC-122 Q3=A 相反；**不改已核准視覺順序**，正確讀法——**手機**：市場目前狀態（五態；⛔ 偏多／中性／偏空）→ Risk Cap（`⬜ 無法判定`）→ 是否需要行動 → 下一步 → 今日主要風險（L1；退化句逐字；緊接、⛔ 被插隊）；**桌機**：三個狀態 tile〔市場目前狀態／Risk Cap／今日主要風險（L1；退化句逐字）〕→ 是否需要行動 → 下一步；兩端其後皆為 `🤖 OneBrain Outlook`（§7；P2 已落位）→ Primary 台股主圖（+SPEC）→ 核心指標卡（台股、VIX、US10Y、利差、DXY、PMI／景氣；每卡值·短狀態·as_of·源）→ 國際 small multiples → VIX＋既有門檻帶 → Macro mini → 圖 C Research 空槽 | `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 三個 expander；L0 位階完整說明（`NOT_LOADED_PENDING_BREADTH_EXPLAIN` 等）整段；工程字樣（PORT／Gate／Stage／Aggregator／路徑 C／nonce／規則分支 id…）；大量 Missing 清單；題號鷹架「①②③④」可見文字（⚠ INFERENCE：它們是線框註記，不是產品文字；`data-ui2-q` 錨點保留） | 位階完整說明→**資料健康度·市場位階項 Level 2**；16 項逐格明細→Evidence／Digest ＋資料健康度摘要（例「14／16 可讀」）；原始資料表→backend（不上 UI）；工程診斷→**資料健康度 Level 3**；counter evidence→🤖 OneBrain Outlook（§7）＋Digest；Missing 清單→資料健康度 |

> 📌 **2026-11-20 註記（DEC-208；append-only，上文一字未動；有意識的範圍性覆蓋，不是漏刪；決策者 使用者「同意」，#1199 comment [7021388731](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7021388731)）**：本節「今日主要風險（L1；退化句逐字）」**僅限 New UI2＋FAKE＋SCENARIO_COLD＋更新 CTA disabled 的 📊 今日主要風險**：外露由 `⬜ 尚未載入，請按更新` 改為 `⬜ 尚未載入`（detail『FAKE 示意：尚未載入』）；全域 `RISK_SENTENCE_NOT_LOADED` 與 Legacy `_market_blocks.py` 逐字保留；其餘場景（含 Real）不變。

### 3.2 🎯 標的

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 模式膠囊（市場精選／即時查一檔）→ 搜尋 → 查詢摘要 → W-4 context 行（輕量、Neutral／Info）→ **精選**：產業機會 Top 5、候選 Top 10、**查看全部候選／CSV／`› 查看此檔`**（使用者功能，DEC-121 Q2=B）、選股條件＋一行摘要（使用者功能；**Active：DEC-130 (b)**——選股條件只顯示精簡、人類可讀版本，完整 rule detail／engineering detail 不上主頁；全部候選／CSV 為次層操作；⛔ 不得讓這些功能把 🎯 主頁做成資料牆；~~⚠ PROVISIONAL (b)②~~ 📌 已升格）→ **查一檔**：Header＋chips → 6 維 Snapshot → Primary 價格圖（+SPEC）→ 基本面／估值（EPS basis·source·as_of·PE multiple 壓成一行 SPEC，Freeze §10）／籌碼／產業／風險的**精簡 chart-first 卡** → `🤖 研究解釋` 槽 → 加入觀察（disabled，直到寫入 Gate） | 標題含「（L2）」「（L3）」的 expander；`▸ 完整 6 欄表／跨季趨勢（L3）` 作為 **evidence** 摺疊（「查看全部」是使用者功能，保留）；「Legacy UI 層…第二套規則…PORT 至 L3」類工程句；大量 Missing 清單 | 跨季趨勢／完整分析明細→Evidence／Digest（⚠ 撰寫組暫定：是否保留為使用者「完整分析」功能待客戶確認；非 DEC-130 範圍）；來源／口徑／公式→資料健康度 Level 2 |

### 3.3 💼 持股

> 📌 **R6（見 §13.1 #4）**：R6 頁名定為「持有」（成本、報酬、配置、健檢；配置穿透、重疊／集中度、替代標的、What-If）。What-If 原列 🎯標的（V1.0 規格 3.2），R6 列於「持有」；現行 R7 §7：What-If 主在「持有」、標的可作候選比較。唯讀記憶體、不寫 Sheet、不下單；真持股／OAuth／Sheet HOLD 不變。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-active-l91`，sha256 `9e766d6dcb1464382afe3e56283316c458e7f1c8a4888ef28b3ce4aa5badc775`）

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 頁首＋主 CTA（依 Wireframes §4.1 在 header 列）→ Portfolio 狀態／Risk Cap／今日需處理（只放正式 Action）→ Portfolio Overview 圖（performance、benchmark、sector exposure、strategy distribution、concentration）→ Holdings Table L1 八欄（代碼、名稱、持股比例、成本、現價、報酬、策略、System Action）→ 建議持股水位（市場端）卡 → OneBrain 持股摘要槽 | `▸ L2 明細`（fundamental、risk、chip、**evidence、rule IDs**）與 `▸ L3 原始明細` 作為頁內 expander；工程句 | evidence／rule IDs→**Decision Digest／Evidence**；兩套刻度、80/20、停利、換股、VaR 等**使用者分析**以精簡 chart-first 形態保留（Freeze §2.3），不以 expander 摺疊；原始明細→backend |

### 3.4 👤 我的

> 📌 **R6（見 §13.1 #5）**：R6「我的」＝候選池、觀察清單、綜合決策提醒、帳號；**完整資料健康度不再由「我的」承載**（集中於「資料與設定」）。通知設定與 Digest／Rule Registry 稽核入口的落點 R6 未寫＝**未定**（`docs/BACKLOG.md` GOV-B3-D8）；稽核面「預設收合、不搶主 UI」（DEC-130 (b)）保留。

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 連線狀態（Google／Sheet）＋主 CTA（**各只出現一次**）→ 一般設定（Portfolio、Watchlist、Strategy、Notifications、Display）→ **資料健康度**（§5，新增／預留）→ **稽核面**（Audit：Decision Digest Viewer L1 句型、Rule Registry 唯讀；預設收合、不搶主 UI；**Active：DEC-130 (b)**；~~⚠ PROVISIONAL (b)①~~ 📌 已升格） | 同一連線狀態或 CTA 重複出現；「OAuth…nonce…路徑 C」等工程句；Digest 的 raw structured snapshot／Registry 明細／工程診斷放在 Audit 一般層 | Data Freshness、System Information→**資料健康度 Level 1／2**；Digest raw snapshot、工程診斷→**資料健康度 Level 3（預設收合）**；過 `scrub_secrets`，⛔ 外露 §5 禁曝險清單 |

## §4 Chart-first＋Chart SPEC

**何時用圖**：能用圖表清楚表達**趨勢、比較、強弱、歷史位置、配置、風險**時優先用圖表（Presentation Contract §24.1：圖表＞數字＞短句＞長文字）。

**⛔ 不得**：(a) 為漂亮新增沒有正式語意的圖；(b) 不同單位硬疊在同一座標；(c) 用雙軸造成誤導；(d) 讓圖表自行產生 investment semantics（圖只畫既有正式事實；門檻帶只引既有 SSOT 門檻，⛔ 新門檻）。

**每個主要 chart 附一行精簡 SPEC**（"SPEC 必須短"）。格式：

```
SPEC｜<頻率>｜<來源>｜資料日 <MM/DD>｜<缺值處理>        ← 最小集（客戶範例）
SPEC｜日頻｜TWSE｜資料日 11/03｜缺值不補                  ← 範例 1（台股主圖）
SPEC｜日頻｜<標的> vs 0050｜base=100（<期間起點>）｜資料日 11/03｜缺值不補   ← 範例 2（比較圖，normalized）
SPEC｜日頻｜FRED｜單位 %｜資料日 11/02（T+1）｜缺值不補     ← 範例 3（利率／殖利率）
```

依需求可含：標的、期間、normalized base、單位、頻率、最新資料日、Missing handling、comparison rule、source。**單行**；欄位值只能取自該圖的 `FieldVM.freshness`／既有 SSOT（⛔ 手寫日期、⛔ 寫服務名冒充資料源；缺 as_of 顯示 `⬜ 資料日未提供`）。長度上限在 UI 批以 390px 實測決定（`T-new-6`），本文件不釘死數字。

## §5 👤 我的 → 資料健康度（完整資料診斷的唯一集中處）

> 📌 **R6（2026-12-06；DEC-236；見 §13.1 #6～#9）**：本節標題「👤 我的 → 資料健康度」為 DEC-128／DEC-130 的歷史錨點（守衛釘住，保留不改）。R6 目標：**全站完整健康（四軸、逐來源明細、進階診斷）唯一集中於「資料與設定」**；各投資頁只留必要來源／日期／缺值與健康入口；「我的」無完整診斷牆。落點取代由 DEC-236 的取代鏈處理（DEC-177「完整資料健康度仍在👤我的…不搬移入口」原文保留）。**實作未動**：目前 main 的資料健康度仍依本節與 DEC-177／DEC-190／DEC-209。

**定位**：完整資料診斷**集中**至此，不再散落四個投資頁（四頁只留 micro-tag 與一行狀態入口，點擊導向本區；**Active：DEC-130 (b)**；~~⚠ PROVISIONAL (b)④~~ 📌 已升格）。

**涵蓋項目（適用者）**：台股大盤、國際市場、VIX、利率／殖利率／利差、DXY、PMI／景氣、市場廣度、產業、法人／籌碼／融資、個股價格、基本面、估值、持股／portfolio、Risk Cap inputs、System Action inputs、Sheet／settings、其他正式 canonical sources。（尚無 canonical 的項目顯示 `⬜ 尚未接線`，⛔ 捏造來源。）

**每項可含的欄位**：資料名稱｜status｜是否取得｜source｜as_of｜retrieved_at｜freshness｜Missing／failed reason｜proxy／estimated｜source health。（缺的欄位顯示缺，⛔ 補推估值；`retrieved_at`、`source health` 若 canonical 尚無＝資料契約缺口，登記 `NUI2-DATA-HEALTH-FIELD-GAPS`，⛔ 本批自行新增資料 contract。）

**三層**：

| 層 | 內容 | 預設 |
|---|---|---|
| **Level 1 使用者可讀摘要** | 逐項**兩個分離欄位**（見下「兩軸分離」）：`狀態(Data State)` 欄用符號 `✅ 正常`、`◷ 可能過期`、`◇ 資料未備`、`⛔ 來源不可用`（＋Not Evaluated 的既有字樣）；`接線(Capability)` 欄用 `⬜ 尚未接線`／已接線；頂端一行總計（例「資料 8／9 正常 · 1 項待更新」，DEC-091 §二） | 展開可見（⚠ 撰寫組暫定：預設展開未經客戶覆核） |
| **Level 2 來源／日期／provenance／freshness** | source、as_of、retrieved_at、freshness、Missing／failed reason、proxy／estimated | 預設收合或點開（⚠ 撰寫組暫定：客戶原文只規定 Level 3 預設收合） |
| **Level 3 developer diagnostics** | 供 QA／工程；**預設收合**；仍受下列禁曝險清單約束（⚠ 「Level 3 只准遮罩後診斷代碼」**比客戶原文嚴格**，屬撰寫組暫定；客戶原文只禁清單所列項目） | 收合 |

**⛔ 不得一般曝光（任何層、任何 Human 面；⚠ 「Level 3 只准遮罩後診斷代碼」比客戶原文嚴格，屬撰寫組暫定）**：API key、secret、token、env var 名、raw exception、traceback、module path、credential detail、internal stack、OAuth credential（Sheet ID 只顯示末 6 碼）。一律過 `scrub_secrets`。

### §5.1 Level 1 兩軸分離（Active；客戶 2026-11-03 (15)(a)「有條件同意」；DEC-130 §二）

> 📌 **R6（見 §13.1 #8）**：兩軸分離規則**保留**（Data State 五態、Capability 軸、同列拆欄）。R6 的「四軸」（取得完整度／正確性／新鮮度／OneBrain 分析完整度）是**覆蓋面向的加法**，不是取代；R6 要求「缺值／過期／衝突／未核權利／未接線／未評估分列」——其中「衝突」「未核權利」是否需要新的 Data State 成員＝**未定**，**不得由本層自行新增第六態**，須先過 DEC-124／FieldVM Gate。

資料健康度同時涉及**兩條互相獨立的軸**，**不得混成單一 status**：

| 軸 | 成員 | 規則 |
|---|---|---|
| **Data State 軸** | **只有五態**：OK／Missing／Stale／Unavailable／Not Evaluated | **不得新增第六態**；`Not Evaluated` **保留原有正式語意**（規則／計算尚未執行或不在本次評估範圍） |
| **Capability／Implementation Availability 軸** | 尚未接線（`⬜ 尚未接線`）／已接線 | **`⬜ 尚未接線` 不是 Data State**；⛔ 映射成 Not Evaluated、Missing、Unavailable 或任何第六態 |

**Level 1 符號對映表**（符號是資料健康度面的**顯示別名**；只有 Data State 四項有對映）：

| Level 1 符號 | 軸 | 對映（DEC-124／Freeze §5.1） | 備註 |
|---|---|---|---|
| `✅ 正常` | Data State | **OK** | |
| `◷ 可能過期` | Data State | **Stale**（全站字樣 `⚠ 過期 N 天／⚠ 可能已過期`） | 別名僅限本面 |
| `◇ 資料未備` | Data State | **Missing**（全站字樣 `⬜ 資料未備`／`⬜ 資料未取得`） | 別名僅限本面 |
| `⛔ 來源不可用` | Data State | **Unavailable**（全站字樣 `🔴 來源目前不可用`） | **本面 `⛔`＝來源不可用（新義）**；Freeze §5.3 舊義「功能未接」在其他頁不變；色沿 Unavailable 紅（撰寫組讀法，客戶未指定） |
| `⬜ 尚未接線` | **Capability／Implementation Availability** | **不是 Data State；無對映**（全站同源字樣 `⬜ 尚未提供`） | **不是** Not Evaluated／Missing／Unavailable／第六態 |

- **Not Evaluated 的呈現**：Level 1 符號集**不含 Not Evaluated 的專用符號**。Not Evaluated 另以**既有字樣**（`⬜ 尚未評估` 等 DEC-124／Freeze §5 全站字樣）呈現，**不併入 `⬜`（尚未接線）**，也不另造符號。
- **欄位拆分（硬規則）**：資料健康度表格每列若需同時表達「Data State」與「尚未接線」，**必須拆成不同欄位**——`狀態(Data State)` 欄與 `接線(Capability)` 欄；⛔ 單一 status 欄混用。`⬜ 尚未接線` **只准出現在 `接線(Capability)` 欄**；尚未接線的項目其 `狀態(Data State)` 欄**不得**填五態中任何一個來冒充（無資料可評＝該欄不適用，⛔ 填 Missing／Not Evaluated）。
- 範例列（版型示意，非線框；版型仍須先出草稿）：

| 項目 | 狀態(Data State) | 接線(Capability) | source | as_of |
|---|---|---|---|---|
| 台股大盤 | ✅ 正常 | 已接線 | TWSE | 11/03 |
| 利率／殖利率 | ◷ 可能過期 | 已接線 | FRED | 10/30 |
| 市場廣度 | ◇ 資料未備 | 已接線 | — | — |
| 法人／籌碼 | ⛔ 來源不可用 | 已接線 | — | — |
| 估值 | （不適用） | ⬜ 尚未接線 | — | — |

- 不改全站 DEC-124／Freeze §5.1 既有字樣、`shared/ui2_contract/text.py` 與其 guard；全站統一需客戶另裁示。
- **守衛**：`tests/test_ui2_guards.py` `check_axis_separation`（FieldState 恰五態、capability 不共用成員、Data State 欄不得含「尚未接線／尚未提供」）；`tests/test_ui2_contract_teeth_pending.py` `T_new_8`（待 P6，strict xfail）。

## §6 Preview 控制的去向（FAKE／Real 切換、場景、帳戶）

- **不是正式產品資訊架構**；⛔ 不得讓它看起來像四頁的產品內容（**Active：DEC-130 (c)**；~~⚠ PROVISIONAL (c)~~ 📌 已升格）。
- **去向**：開發／測試專用面——僅當 `?ui2_dev=1`（或等價的 developer-only surface）時顯示；明顯標示「非產品內容」；外觀與產品區隔（虛線框、等寬字）。客戶 (15)(c) 要求（Active）：**①一般使用者 UI 不顯示 ②不放 sidebar（亦與桌機 W-1 左導覽衝突）③不增加正式導航（不開第五導覽項）④production presentation 不依賴它 ⑤不曝光 secret／credential／raw developer diagnostics ⑥`ui2_dev` query parameter 只能控制 developer preview surface，⛔ 不得與正式 auth state 混用、⛔ 不能被當成登入證據**（Authentication State 只來自正式 auth contract，§2.5）。守衛：`tests/test_ui2_guards.py` `check_ui2_dev_not_auth`（defense-in-depth）；`T_new_5`／`T_new_9`（待 P1）。
- 預設道（無旗標）**0 個** Preview 控制（含 `ui2_account` 帳戶場景——它只屬開發面 FAKE，非 auth contract）；預設 feed＝FAKE 不變。session key 仍限 `ui2_` 前綴（`ALLOWED_UI2_WRITES` 不擴）。
- FAKE／Real 與場景維度（loaded／cold／missing／stale／unavailable／not_evaluated）、帳戶三態**保留供測試**，不屬 production presentation contract；cutover 前移除（`NUI2-PREVIEW-CONTROL-AXES` 不變）。
- 橫幅（「New UI2 Preview（fake data）」／Real 版）屬 Preview 標示，保留至 cutover（客戶 (11) A3）。
- ⚠ 未驗：AppTest `query_params` 在 Streamlit 1.56／1.59 的支援；Cloud 上 Streamlit Deploy／⋮ 按鈕可見性。
- 📌 **2026-11-03 UI Correction P1 已實作本節**（`src/ui2/shell/app.py`：`?ui2_dev=1` 開發面；預設 0 控制）；AppTest `query_params` 於 1.56.0／1.59.2 與真瀏覽器（Chromium）皆已實測可用；**Cloud 上 Deploy／⋮ 可見性仍未驗**（UI2 CSS 已隱藏，本機實測不可見；`NUI2-P1-TOOLBAR-CLOUD-UNVERIFIED`）。上一條「未驗」為 P1 前原文（有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）。

## §7 `🤖 OneBrain Outlook` 區塊

> 📌 **R6（2026-12-06；DEC-236；見 §13.1 #10）**：R6 目標＝各投資頁**主功能下方**單一頁級 OneBrain 分析（桌機頁底全寬；先核心結論，再條件／反證／來源按需），**不建每頁獨立 AI**；**設定／資料頁無投資 AI**。本節原位置（今日主要風險之後、Primary 圖之前；DEC-157）的目標位置已由 A2（客戶 c7480644972）取代為四投資頁統一頁底全寬唯一槽；現行 UI 契約的改動仍須走原 Active Contract／線框 Gate 與 amendment，**不得以本註直接改 UI**。本節「不得創造 canonical data／覆寫 Risk Cap／System Action／建立第二套 action authority」「讀完整 Decision Digest」**保留**。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w7-active-l190`，sha256 `db756593e37684571ef4c46a21acda1e010afd435b297547373f9d51f9a4ba2f`）

- **一般使用者只看適合人的精簡結果**：summary、outlook、signal consistency／可判定覆蓋資訊（依 Freeze §15.2 正式 contract）、主要 reasons、重要 counter-evidence、limitations。完整底層 evidence **不必**全部展示。
- 未啟用前（Stage G 前）＝ `🤖 OneBrain Outlook ⬜ 尚未提供`＋資料狀態 coverage chip（⛔ 寫成 confidence）。位置＝R7 §2／§6：各投資頁頁底全寬唯一槽。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l193`，sha256 `a1eb0904b4982cdab227cb10d4dcc2f0db25120f63e85f7055d33e8e5263176d`）
- **OneBrain 不得**：創造 canonical data、自己重算正式投資規則、覆寫 System Action、覆寫 Risk Cap、建立第二套 action authority（Single Action Authority 不變）。
- **OneBrain 不是 UI Summary Bot**：它讀**完整 Decision Digest**（市場、標的、持股、portfolio、events、data health／freshness、deterministic rules、Risk Cap、System Action、counter-evidence、所有已核准正式 evidence），不是摘要畫面（§8）。Digest 是否補 data health／freshness 區塊＝需另案 Opus High Gate（`NUI2-DIGEST-DATAHEALTH-XREF`），本文件不授權。

## §8 Projection 邊界與「UI 移除不得刪」清單

```
Data / Sources → Validation / Normalization → Domain / Deterministic Logic
   → Risk Cap / System Action → Complete Evidence Layer
                                   ├─ projection A：Human UI ViewModel（簡化、Chart-first、關鍵 evidence、少量文字）
                                   └─ projection B：Decision Digest / OneBrain Context（完整 evidence、Missing、provenance、
                                      source、as_of、freshness、deterministic results、Risk Cap、System Action、
                                      counter-evidence、limitations、cross-page context）
```

**永久 invariant**：**UI 沒顯示的資料，不代表 OneBrain 不得讀；OneBrain 能讀的資料，也不代表 UI 必須全部呈現。** 兩個 projection 彼此不決定對方；現行 `PageVM`／`PageContext` 的 `context` 是「Human UI 全量」，**不是** Decision Context（Digest 由 canonical services headless 組裝，不由 UI2 VM sections 衍生，Freeze §14）。

**從 Human UI 移除時，⛔ 不得刪除（必須仍可供 OneBrain／Audit／QA 取得）**：adapter、canonical data、deterministic result、health result、provenance、source、as_of、retrieved_at、freshness、Missing／Stale／Unavailable、tests、RuleIDs、Risk Cap evidence、System Action evidence、Decision Context、未來 Digest input、OneBrain 未來需要的 evidence。

**機制**：只改 views 的 render policy（例如 `render_sections` 只畫 L1）；**不改** `PageVM`／`PageContext.sections` 內容、`real_canonical`、`real_feed`、`scenarios`。若需把「給人看的一句話」與「debug detail」分開成兩個欄位，屬 VM schema 變更，須先過 Gate。

| 離開 Human UI 的內容 | 必須保留於 | 上游 |
|---|---|---|
| 📊 為什麼／指標明細／原始表／工程診斷 | VM `sections`（why／detail／raw）；資料健康度（市場位階項 L2、工程 L3） | `real_canonical._market`＋`regime_spec(brief=False)`；L0 `regime_arbiter.*_EXPLAIN` 常數；`shared/macro_buckets.DangerSpec`（16 項） |
| 位階規則分支 id 等 provenance | `FieldVM.freshness.source`；資料健康度 L2 | `RegimeFact.source` |
| 工程原因句（尚未接線／PORT／Gate／Stage…） | `FieldVM.detail`／`state`／`capability`／`layer`／`status_text`（capability marker 是 `NUI2-CAPABILITY-MARKER-CUTOVER-ZERO` 的追蹤標的）；資料健康度 L3 | `real_canonical._R_*`、`scenarios.py` |
| 卡片 microtag as_of／source | `FieldVM.freshness` | `TwiiFact` |
| Risk Cap 無法判定的 evidence | `context_rows[risk_cap]` | `_risk_cap_row()` |
| 持股 rule IDs／80/20／停利／VaR 明細 | `sections[why/raw]`；Digest | `RULE_ID_ALLOWLIST` |
| 👤 Audit 內容 | `sections[digest/registry/fresh/sysinfo]`；Digest 本體 | `decision_digest_builder` |
| FAKE／Real 標記 | `PageVM.is_fake`／`scenario_id`／`banner_text` | `preview_feed`／`real_canonical` |

> 📌 **T_new_1b 驗收對象（P3，客戶 2026-11-03 (17) A2；DEC-131）**：「Human UI 不渲染 L2／L3 evidence expander」與「`PageVM`／`PageContext.sections`／lookup sections 仍完整保存 evidence」是**兩件事、都要驗**——前者驗渲染層（`T_new_1`）、後者驗 VM 層（`tests/test_ui2_p3_evidence_preservation.py` baseline）。舊 T_new_1b「VM sections 不得有 L2／L3」是測試規格錯誤（與本節矛盾），已由 DEC-131 取代。渲染白名單＝`src/ui2/views/_page.py::SHOWN_FOLDS`（🎯 選股條件、👤 Decision Digest／Rule Registry 稽核入口）。

## §9 目前 Preview 與本 contract 的落差（implementation deviation 快照；非規格）

> 來源：兩份獨立 Gap Audit（2026-11-03；組 A 讀碼、組 B Playwright 24 態＋74 張截圖；皆單組、未驗 FAKE 非 loaded 場景、Safari／iOS、Cloud）。**本批不修**；由 `docs/BACKLOG.md` §5.1.26 的 P1～P6 修正。

- 📌 **P1（2026-11-03）已修下列「首屏工程字樣」「題號鷹架可見」「Preview 控制 expander 畫在頁面內」「Streamlit Deploy／⋮ 外露」四項（以 `docs/BACKLOG.md` §5.1.26「P1 完成補記」為準）；其餘仍為快照。**
- 四頁共有：L2／L3 expander（📊 3、🎯 2～3、💼 2、👤 4〔Audit〕）；Real 模式 expander 內可見約 437 字（📊）；首屏工程字樣（Real：📊 13／32、👤 27／39 個 jargon token，手機／桌機）；題號鷹架可見；Preview 控制 expander 畫在頁面內（四頁皆是）；Streamlit Deploy／⋮ 外露。
- 📊 缺 Primary 圖／VIX／國際圖槽（只能先放 honest `⬜` 槽）；🤖 OneBrain 槽位置判準現行讀 R7 §2／§6（本行原「位置偏後」為 §9 落差快照）。🎯 缺「查看全部候選」入口。💼 CTA 位置偏後、缺持股表／建議水位卡；桌機 W-11 三 tile 未實作。👤 重複連線卡／CTA、桌機兩欄未實作。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l233`，sha256 `7c5b820b14d6325df9dc77b6b814a1595b619539f2947b1c7fa47386810962ac`）
- ⚠ 缺的圖／持股表／候選清單需要資料或 VM 欄位，**不是純 presentation**（只能先放 honest `⬜` 槽；功能留在 `NUI2-COMPONENT-GAP` 與各 PORT 項）。

## §10 取代對照表（文件→段落→狀態；歷史證據保留，原文不刪）

> 狀態：**KEEP**＝仍有效｜**SUPERSEDE**＝歷史保存、已不是 active｜**REMOVE**＝從現行規格移除（原文以橫幅／刪除線保留）｜**MIGRATE**＝內容仍需要、落點改到資料健康度或 Evidence／Digest。表內 S 號＝DEC-128 §二／`FINAL_UI_SUPERSEDE_MAP` §1。單組實查；**非窮舉保證**。

| 文件 | 段落 | 狀態 | S／備註 |
|---|---|---|---|
| `PROJECT_RULES.md` | §19.2 資料中心責任 | MIGRATE | S23 → 👤 資料健康度 |
| 〃 | §19.8 Missing 語意／DEC-124 五態三軸 | KEEP | 資料健康度符號為別名；兩軸分離（Active，DEC-130 (a)） |
| 〃 | §19.9／§19.4 Presentation vs Decision Logic 分離 | KEEP | |
| 〃 | §24.1 Presentation Contract 是呈現 SSOT | KEEP | 現行 SSOT＝本文件（見 §30） |
| 〃 | §24.2「第一屏三層答不出＝FAIL」 | SUPERSEDE | S21 |
| 〃 | §25.1 位階 | KEEP | 新 DEC 依位階第 4 點優先 |
| 〃 | §30（新） | KEEP（新增） | 永久規則 |
| `DECISIONS.md` | DEC-091 §一 Level 3；§二 憑什麼 | SUPERSEDE | S22 |
| 〃 | DEC-091 §二 資料健康小入口 | MIGRATE | S22／S23 |
| 〃 | DEC-072／DEC-076 §6 資料中心 | MIGRATE | S23 |
| 〃 | DEC-081 第 7 點「展開理由」 | SUPERSEDE | S23 |
| 〃 | DEC-081 第 7 點其餘互動完整性／Q4=C 資料中心分流 | KEEP／MIGRATE | S23 |
| 〃 | DEC-081 Q2-2 卡面客戶措辭 | KEEP | |
| 〃 | DEC-105 第 4 點／DEC-117 Q2 指路 | SUPERSEDE | S24 |
| 〃 | DEC-117 Q3／Q6／Q8 摺疊落點 | SUPERSEDE／MIGRATE | S25（Q6 退化句外露 KEEP） |
| 〃 | DEC-109 四 三層判準 | SUPERSEDE | S21（五問 KEEP） |
| 〃 | DEC-109 五／六／七 頁內摺疊／下沉／展開 | SUPERSEDE／MIGRATE | S26 |
| 〃 | DEC-109 十五～十七 | KEEP | invariant 前身 |
| 〃 | DEC-111／DEC-112（對 New UI2） | SUPERSEDE | S27（Legacy KEEP） |
| 〃 | DEC-121 Q2=B 查看全部／CSV | KEEP | 使用者功能 |
| 〃 | DEC-122 §9／§22／§25～§27 | SUPERSEDE／MIGRATE | S28 |
| 〃 | DEC-122 §0.1.3-6、§14、§15 | KEEP | |
| 〃 | DEC-123 (5)-6／(5)-8 | KEEP | audit presentation 落點改 👤 資料健康度／稽核面 |
| 〃 | DEC-124 | KEEP | |
| 〃 | DEC-127 | KEEP | |
| `PRESENTATION_CONTRACT_vNext` | §1、§2 Budget、§3 五問與 L1／L2 | KEEP | |
| 〃 | §3 L3 列；§4 摺疊入口；§5 下沉位置；§7；§8 第 2／5 點；§11 R7；§12.1 下沉；§12.2／§12.3 頁內 L2／L3 落點；§9 判準 (a)；§16 對應列；§17 落點欄 | SUPERSEDE／MIGRATE／REMOVE | S26 |
| 〃 | §8 Missing ≠ 0、§9、§11 R10、§12.4、§18 工程字樣 | KEEP | §18 擴及四頁全部 Human UI |
| `FINAL_UI_CONTRACT_FREEZE` | §0.1、§1、§5、§6～§9、§13～§15、§16.5 後半 | KEEP | |
| 〃 | §2.0 三層；§2.1～§2.4 L2／L3 列；§10 完整 calculation；§12.2 raw；§16.1～§16.4 摺疊線框 | SUPERSEDE／REMOVE／MIGRATE | S29 |
| 〃 | §16.5 「下沉」落點 | MIGRATE | 落點＝Evidence／資料健康度 |
| `NEWUI2_WIREFRAMES` | §0.1；§2.1／§2.2；§3.1～§3.3；§4.1／§4.2；§5.1／§5.2 的 L2／L3 `▸` 行 | REMOVE／MIGRATE | S30（版面其餘 KEEP） |
| 〃 | §1、§6、§9（W-1～W-11、DEC-127、W-4） | KEEP | |
| `FINAL_UI_CAPABILITY_MAP` | 落點欄 L2／L3（M06、M11～M17、T、H、E10 …） | MIGRATE | S31（能力不消失） |
| `NEWUI2_ARCHITECTURE_GATE` | §1.5 invariant、§4.2-6、§9 守衛 | KEEP | 加 projection 與 Preview 控制位置補註 |
| 〃 | §7 Preview strategy | KEEP＋新增 | S35 位置規則 |
| `NEWUI2_MIGRATION_CUTOVER_CONTRACT` | C2「L1／L2／L3」 | SUPERSEDE | S32 |
| 〃 | 新債 Preview 控制 cutover 前移除 | KEEP | |
| `NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST` | §15 C2、§17 L2／L3 插隊、§19-2 | SUPERSEDE／MIGRATE | S32 |
| `NEWUI2_REUSE_MATRIX` | `src/ui2` 重用分類 | KEEP | 加 projection 補註（render policy 只改 views） |
| `NEWUI2_REAL_FEED_MAPPING` | M1b／M15～M17／E13／E14；§11-6；§11-9 | MIGRATE／REMOVE／SUPERSEDE | S33 |
| 〃 | 四頁 canonical 對映、跨頁一致性、白名單 | KEEP | |
| `docs/governance/UI_VISUAL_FIDELITY_GATE` | §1-3、V7 三層 | SUPERSEDE | S21（Decision Density KEEP） |
| `ME_PAGE_DRAFT_2026-10-25` | 資料健康→🩺 | SUPERSEDE（HISTORICAL） | S34 |
| Legacy New UI 時代文件：`PHASE3_SHARED_COMPONENTS_WIREFRAME`、`PHASE4_MARKET_PAGE_WIREFRAME`、`PHASE5_TARGET_PAGE_WIREFRAME`、`PRESENTATION_MIGRATION_PLAN`、`NEWUI_D25_A_FOUR_PAGE_SPEC`、`NEWUI_D25_UIT_WIREFRAME` | 頁內 L3 摺疊／「▸ 為什麼」／「查看依據」／16 項明細 | SUPERSEDE（對 New UI2；Legacy 凍結維持） | S26／S30 同源；頂端已加橫幅。其餘 Legacy 時代文件（`d25_wireframes/*.html` blueprint、`visual_fidelity/`、`phase4_market/`、`phase5_target/` 證據與量測檔、`INTERACTION_COVERAGE_MATRIX`、`MARKET_PAGE_DECISION_GATE`、`NEWUI_STAGE_B_DRAFT`、`NEWUI_D25_B／C／NAV1／PLAN／XVIEW`）**未逐檔加橫幅**：一律視為 Legacy 歷史證據，**對 New UI2 不是 active rule**（本表為準；見 DEC-128 §六「掃描範圍」） |
| `DECISION_DIGEST_CONTRACT_vNext` | §1 Data View ≠ Decision Context；A6 資料健康 | KEEP | (13)-8 要求 Digest 含 data health／freshness → `NUI2-DIGEST-DATAHEALTH-XREF`（另案 Gate） |
| `ONEBRAIN_ARCHITECTURE` | 「不把大量 raw 無差別塞 LLM」 | KEEP | Digest 是結構化，不是 raw dump |
| `BACKLOG.md` | `DH-DATA-CENTER`、`UIX-DATACENTER-CONTROLS`、`NEWUI-STAGE-D8-DATA-CENTER`、`NEWUI-STAGE-D10-SHARED-COMPONENTS`、`UIX-MKT-ENTRY-BUTTONS`、`NUI2-REALFEED-REGIME-L1-BRIEF` | MIGRATE／SUPERSEDE | S34 |
| 〃 | `NUI2-PREVIEW-CONTROL-AXES` | KEEP＋新增位置列 | S35 |
| `CLAUDE.md` §1.A-4 | 灰＝未載入、紅＝真錯誤 | KEEP（不動） | 與 `⛔ 來源不可用` 色張力見 §5.1（沿 Unavailable 紅，撰寫組讀法） |

> 📌 **2026-11-20 註記（DEC-208；append-only，上文一字未動；有意識的範圍性覆蓋，不是漏刪；決策者 使用者「同意」，#1199 comment [7021388731](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7021388731)）**：S25「Q6 退化句外露 KEEP」**僅限 New UI2＋FAKE＋SCENARIO_COLD＋更新 CTA disabled 的 📊 今日主要風險**：外露由 `⬜ 尚未載入，請按更新` 改為 `⬜ 尚未載入`（detail『FAKE 示意：尚未載入』）；全域 `RISK_SENTENCE_NOT_LOADED` 與 Legacy `_market_blocks.py` 逐字保留；其餘場景（含 Real）不變。

### 程式／測試（本批不改；列為後續 UI correction 批的待改清單）

見 `docs/BACKLOG.md` §5.1.26「測試改動清單」與 `tests/test_ui2_active_contract_docs.py::PENDING_UI_CORRECTION_TESTS`。Legacy 測試（`test_uim_market_page.py`、`test_p4_1_market_first_screen.py`、`test_p4_2_market_charts.py`、`test_p05_why_v2_cards.py`、`test_uim_revert_chain.py`、`test_nav1_revert_chain.py`、`test_batch_z54.py`）鎖的是 **Legacy-only**，不是 New UI2 active contract，**保留不動**。

## §11 PROVISIONAL 與未驗

- **~~PROVISIONAL (a)(b)(c)~~ 📌 已升為正式 Active**（客戶 2026-11-03 (15)，`docs/DECISIONS.md` DEC-130）：(a) 資料健康度 Level 1 符號為別名，**有條件同意**＝Data State 五態與 Capability 軸分離、`⬜ 尚未接線` 不是 Data State、同列拆欄（§5.1）；(b) 稽核面保留在 👤 並預設收合／🎯 選股條件與查看全部候選・CSV・查看此檔保留但維持 Presentation Compression（§3.2／§3.4）；(c) Preview 控制去 `?ui2_dev=1` 開發面且不得當登入證據（§6）。**現行殘留的 (a)(b)(c) PROVISIONAL＝0。**
- **撰寫組暫定（非 (a)(b)(c)；客戶 (15) 未涵蓋；未經客戶覆核）**：Level 1／2 預設展開或收合；「Level 3 只准遮罩後診斷代碼」嚴於客戶原文；`⛔ 來源不可用` 的顏色（沿 Unavailable 紅）；~~🎯 跨季趨勢／完整分析是否保留為使用者功能~~ 📌 **2026-11-04 客戶 (18)／`docs/DECISIONS.md` DEC-132**：暫不恢復舊 L3 expander；保留為後續使用者分析能力的**設計候選**（精簡圖卡優先；資料來源、EPS 口徑、版型另行驗證；不自行開工或新增公式）——**仍 Pending／設計候選，不是核准功能**（有意識的更新，不是漏刪；決策者 **客戶**；原文刪除線保留）；另 👤 Data Freshness／System Information 維持不在四頁一般 Human UI、由 P6 承接（DEC-132；`NUI2-P3-FRESH-SYSINFO-HIDDEN` 升為客戶裁示）。DEC-128 §四 (d) Re-open 模板仍可用於推翻。
- **過渡期限制（P3）**：L0 市場位階**完整說明**（`regime_arbiter.*_EXPLAIN` 逐字常數；VM `位階說明` 列）仍完整保留在 VM／canonical，但 P3 起 Human UI 不再渲染 L2，**過渡期使用者看不到完整說明**——L1 只保留 `REGIME_SEE_WHY` 一句簡短原因；完整說明由 P6 資料健康度承接；~~此期間仍可由 VM／Digest 取得~~ 📌 QA 更正（2026-11-04；過度宣稱已更正，有意識的更正，不是漏刪；決策者 AI 總管〔QA 修正〕）：**保留於 VM**（`regime_arbiter.*_EXPLAIN` 逐字常數與 VM `why` 等 sections）；**Decision Digest 是否涵蓋未驗**（實測 Digest builder 不含位階完整說明、指標明細、lookup 基本面／估值；`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY`），未來 OneBrain 批須先核對 Digest 缺欄（BACKLOG `NUI2-P1-L0-EXPLAIN-WITHHELD`）。
- **INFERENCE**：題號鷹架可見文字應移除；工程字樣擴及四頁全部 Human UI（PC §18 擴大）。
- **未驗**：FAKE 非 loaded 場景截圖；Safari／Firefox／iOS／真機；Cloud 上 Deploy 按鈕；AppTest query_params 在 Streamlit 1.56 floor 的支援（1.59.2 已實測可設定；DEC-130）；本文件由單組撰寫（獨立 QA 見 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §20，**未自勾**）。

## §12 怎麼用（給新 session）

1. 先讀本文件＋DEC-128；再讀 `docs/PROJECT_STATE.md` §59、`docs/HANDOFF.md` 最末 Safe Handoff。
2. 要施工 UI：以 R7 載體（`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`）與 #1199 AI2 最新工作池為準；本文件只管 presentation 語意與安全回歸基線（歷史：`docs/BACKLOG.md` §5.1.26 的 P1～P7 與附件 `NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`）；舊文件的 L2／L3 `▸` 行一律不照做。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w16-ac-s12-2`，sha256 `576282b26bfe9be036bf4282e8b5f061852f9c35d24cb1888443e21966ecc2bb`）
3. 遇到衝突：本文件／DEC-128 > 其他文件。若本文件與客戶原文（DEC-128 fence）不一致，以 fence 為準並修本文件。
4. 版面結構（新區塊版型、桌機兩欄）仍須先出文字線框草稿（`CLAUDE.md` §-1.5.D v3 §03-2 ①）；把壞畫面修回本 contract 不在此限。

5. **目標層（R7）**：產品目標的現行讀法＝R7 載體（`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`；§13 為 R6 歷史層／未變需求索引；不放行 Gate、不宣稱 UI 已變更）。§1～§12 是安全語意與回歸基線；兩層衝突時，**目標層以 R7 為準、現行 runtime 事實與守衛以 §1～§12 與 main 為準**，直到實作 PR 經原 amendment 程序落地。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w16-ac-s12-5`，sha256 `5745e99a32167d0809ebd0250655dcfb9790246ed90183e007f49993bcab6962`）

## §13 R6 取代式整併層（2026-12-06；STK-R6-INTEG；目標層，非現行 UI）

> **來源與地位**：現行正式產品目標＝CURRENT_TARGET R7（客戶核准 [#1199 c7479212103](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7479212103)；`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`；單一權威；現行讀法併入 §13.1 各列）；本節 R6 層轉為歷史證據／未變需求索引，R7 未改處沿用；R6（客戶核准，[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)）取代 R5（[c7216114645](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7216114645)）及舊草案中與 R6 衝突的產品目標與「等待再確認藍圖」讀法；整併裁示 AI2 [c7455170503](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7455170503)；P1 對映表 [c7455159828](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7455159828)；採用與取代鏈＝`docs/DECISIONS.md` DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準）。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-active-l318`，sha256 `b40241618b27921e4e302aec5481f61ae945fcfacac8b3da73e6bbdf4ae7fece`）
>
> **R6 自述**：不是已發行產品、程式合併、部署或全部具名 Gate 放行。本節**不放行任何 Gate**：資料權利、Auth／OAuth／Sheet、Provider／caller、部署、金融公式、通知、真持股、#1237、DEC-227 六項 HOLD、P3-LENS-SCOPE 等原保留項**一律不變**；本節**不宣稱既有 UI 已變更**。實作留到產品交付階段，動 `src/ui2`／`app_ui2.py` 須先過原 amendment 程序並重量測（DEC-137 `source_hash`）。
>
> **事實更正（c7455170503 第 1 點）**：R6 稱「股票現行 drawer」——現況是 UI2 手機 drawer 已退役、零 JS，現為桌機左側固定五頁導覽＋手機頂端狀態列下五格導覽（R6-UI-S1，#1406；`tests/test_ui2_drawer_js_guard.py::test_drawer_js_is_fully_retired` 仍守 drawer 零 JS）（原句逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w3-active-l322`，sha256 `094b59b9eabd3ad4800a74b4297e77f61e786cea9823552e497c46b255bc4318`）。這只是 R6 對現況的描述過時；R6 的**目標**「手機上方五格」不受影響。
>
> **append-only**：下表「保留」「取代」皆指**目標讀法**；DEC 原文與客戶 fence（DEC-128～133）不改，取代一律走新 DEC 的取代鏈；被守衛釘住的標題與原文（`## §2 四頁正式 Human UI`、`### §2.5 桌機左側 Navigation Rail…`、`## §5 👤 我的 → 資料健康度`、`### §5.1 Level 1 兩軸分離` 等）保留為歷史錨點。

### 13.1 本檔條文 → R6 → 處置

| # | 本檔現行條文（出處） | R6 新條款 | 處置 |
|---|---|---|---|
| 1 | §2「正式主頁只有四個…不得新增第五頁」與標題「四頁正式 Human UI」 | 共同五頁：市場／標的／持有／我的／資料與設定 | **取代**（頁數與頁名目標；頁數上限早被 DEC-135／142／146 取代）；標題文字為守衛釘住的歷史錨點。各頁優先順序（狀態→行動→圖→evidence→數字→source）**保留** |
| 2 | §2.5 桌機左 rail＋compact Account Area；現行實作＝DEC-146 頂端兩列、不留 rail | 桌機固定左導覽五頁、12 欄；頂列頁名／資料日期／狀態／帳號 | **取代**（桌機導覽目標；DEC-146「桌機不留 rail」與 DEC-135 曾保留 rail 的時序由 DEC-236 取代鏈處理，舊 DEC 原文保留）。Account Area 規則（⛔ secret／credential、⛔ 從 URL 猜登入、Auth State 只來自正式 auth contract）**保留** |
| 3 | §2.5 手機底部四格（已由 DEC-134 抽屜、DEC-146 第二列橫滑逐層取代） | 手機上方五格；單欄「狀態→主圖→重點卡→詳細→本頁 OneBrain」；避免橫捲 | **取代**（手機導覽目標）。R6 要求避免橫捲，不弱化；五格版型細節（是否等寬等）屬一般工程細節，實作時決定並寫入 PR 揭露（AI2 裁示 c7455170503 第 4 點）；390／1280／1440 與既有雙版／瀏覽器／可及性 Gate 依原適用範圍 |
| 4 | §3.3 💼 持股 | 「持有」：成本、報酬、配置、健檢；配置穿透、重疊／集中度、替代標的、What-If | **補充**；What-If 原列 🎯標的（V1.0 規格 3.2），R6 列於「持有」，What-If 主在「持有」、標的可作候選比較（R7 §7）；唯讀記憶體、不寫 Sheet、不下單；真持股／OAuth／Sheet HOLD 不變 （本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-active-r4`，sha256 `539fa8d9f5bd495c7ea4799e637be6ce5826b54957b76ff2f66481f125ee0a7b`） |
| 5 | §3.4 👤 我的 | 「我的」＝候選池、觀察清單、綜合決策提醒、帳號（另：個人期限／風險偏好、條件提醒、歷史訊號驗證與績效歸因） | **補充＋取代**（完整資料健康度移出「我的」）。通知設定與 Digest／Rule Registry 稽核入口落點＝**未定**（`docs/BACKLOG.md` GOV-B3-D8）；稽核面預設收合（DEC-130 (b)）保留 |
| 6 | §5 標題「👤 我的 → 資料健康度（完整資料診斷的唯一集中處）」；DEC-128 標題、DEC-177「完整資料健康度仍在👤我的…不搬移入口」 | 全站完整健康唯一集中於「資料與設定」（R6 原句：不得因 UI 簡化、五頁整併、OneBrain 或去重而取消、分散完整診斷或降級，也不因集中而刪除必要證據）；各投資頁只留必要來源／日期／缺值與健康入口；「我的」無完整診斷牆 | **取代**（落點；由 DEC-236 取代鏈處理 DEC-177 該點，DEC-128 標題與 DEC-177 原文保留）。「四個投資頁只留 micro-tag 與一行入口」**保留** |
| 7 | §5 三層 Level 1／2／3（Level 2「預設收合或點開」為撰寫組暫定） | 首屏摘要及覆蓋範圍→完整逐項可篩選清單→進階診斷預設收合 | **補充**；R6 第二層為「完整逐項可篩選清單」，取代「Level 2 預設收合」這個**撰寫組暫定**讀法（客戶原文只規定進階診斷預設收合）；DEC-209 八項預設收合明細沿用至實作時對齊；完整逐項可篩選明細不得因收合而藏重要缺漏（R7 §2；c7480714433） |
| 8 | §5.1 兩軸分離（Data State 五態＋Capability 軸、同列拆欄）；V1.0 規格第六章「不增加新的正式狀態列舉」 | 四軸（取得完整度／正確性／新鮮度／OneBrain 分析完整度）；缺值／過期／衝突／未核權利／未接線／未評估分列 | **補充（加法）**：兩軸規則**保留**；四軸是覆蓋面向，不取代 Data State。「衝突」「未核權利」是否需新增 Data State 成員＝**未定**，須先過 DEC-124／FieldVM Gate，**不得自行新增第六態**。與 `PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md` 的「五軸」關係＝NV。四軸母集各自獨立（需求母集與來源台帳、合法可用母集、實際取得、分析合格證據不混用）；未定母集、分母 0 或必要證據不足＝受影響判定「無法判定」，比例不顯示 0/0、100% 或 0%（R7 §3；c7479382478）；功能級降級 L0–L4 不是新增狀態列舉，「不適用」為說明及既有合法映射、PARTIAL／NV 為批次運行說明，不新增正式資料態（R7 §4；c7479382478） |
| 9 | §5「涵蓋項目（適用者）」 | 股票原八項（TWII、外資、融資、M1B／M2、PMI、板塊、市場位階、基本面）；完整全站監控覆蓋「待盤點」 | **補充**：八項為最低集、不是全站母集；分母／欄位在 vnext 內尚無核准定義＝**未定**；不把缺值當零、不把局部覆蓋當全部 |
| 10 | §7 `🤖 OneBrain Outlook`（位置：今日主要風險之後、Primary 圖之前；DEC-157 同序）；歷史草案「資料頁也有分析此頁」 | 各投資頁主功能下方單一頁級分析（桌機頁底全寬；先核心結論，再條件／反證／來源按需）；不建每頁獨立 AI；設定／資料頁無投資 AI | **取代（位置）**＋**取代（資料頁 AI 入口）**；§7「不得創造 canonical data／覆寫 Risk Cap／System Action／建立第二套 action authority」「讀完整 Digest」**保留**；AI-off 仍須可用。A2（客戶 c7480644972）：四投資頁統一頁底全寬唯一槽（8:4 適用時在兩欄之後），取代市場 DEC-157／持有 Q1=A 舊位置；靜態槽不等於 AI 接線；版面受保護契約與實測仍依原 Gate。摘要項數／句數僅為 R7 §6 呈現候選、非硬上限，原更嚴文案保留；字數上限＝**未定** （本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w5-active-r10`，sha256 `e7c1932e52bc9c98fef5c2ba43c37ac7d3b4ab48af142b37a45f6e509d2c7bbe`） |
| 11 | §8 Projection 邊界與永久 invariant | 完整證據母集獨立於 UI 顯示；分批、版本指紋、PARTIAL／NV 與接續點 | **保留＋補充**；Digest 是否補 data health／freshness 區塊仍屬 `NUI2-DIGEST-DATAHEALTH-XREF` 另案 Gate |
| 12 | 本檔「Dark-only」相關條文（第 7 行等）與 DEC-138／142 | 明亮預設（#F5F7FA／#FFFFFF／#172B45…）、可選暗色；台股紅漲 #C62828、綠跌 #15803D；警戒 #B45309、錯誤 #B91C1C、未知 #64748B；不以色彩單獨傳意 | **取代（主題目標）**；DEC-138 (2)「Light 若可達且對比不合格須停手」**保留為驗收條件**；明暗切換機制、對比驗收（R6 原文：色票／對比／既有 K 棒語意須依原適用視覺契約驗收及合法修訂；「依 WCAG 4.5:1」為 AI2 裁示 c7455170503 第 4 點的內部決定，非客戶核准的 R6 原文）屬一般工程細節，實作時決定並寫 PR；K 棒色（DEC-156）依 R6 色票透過 DEC-236 取代鏈落地、DEC-156 原文保留；主題 URL 方案 #1422（單一 `theme∈{light,dark}` 白名單）已獲客戶核准（c7480537551），**實作 #1435 已合併（main 986f1843）、尚未驗收**（分級屬 HANDOFF「十項能力分級」；產品驗收以 #1435 評論與 main CI 為準），另列 BACKLOG `R7-THEME-URL-1422`（本列舊句逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-active-r12`，sha256 `ad002e20f485c5054744f96004730019296a0ef7692073b83aef233046c5beca`） |
| 13 | §1 Presentation Compression≠Information Loss、§4 Chart-first＋SPEC、§5 禁曝險清單、§6 Preview 控制 | 同向（R6：優先真資料／短句／可讀、不以 FAKE 冒充產品） | **保留** |

| 14 | 跨頁導航與返回（本檔 §2.5 等未規定跨頁返回） | R7 §2：返回原頁保留原篩選條件為 V1.0 必達，保留捲動位置非必達；瀏覽／翻頁／搜尋／跨頁不自動觸發 AI（已核意圖之 GPT 實作解讀，不阻合法背景監控） | **補充**；客戶 c7480537551 僅核准四個具名 session 鍵（`ui2_ret_origin`、`ui2_keep_kbar_days`、`ui2_keep_target_mode`、`ui2_keep_lookup_text`），不允許前綴白名單；**現行 runtime 無跨頁跳轉**，實作未完成另列 BACKLOG `R7-RETURN-KEYS-1426`；私人資料／帳號／交易不放網址 |
| 15 | §7 OneBrain 區塊（未規定新標的觸發方式） | R7 §6：新查詢標的無有效快取先呈現確定性數據／圖表，OneBrain 由使用者手動點擊觸發；有效快取可展示 | **補充**（V1.0 觸發方式）；按需觸發仍須原 caller／權利／額度 Gate，不把按鈕當放行 |
| 16 | 版本切分、歷史年限（本檔未規定） | R7 §1／§9：V1.0 必達／V1.1 強化／V2.0 進階；歷史 5／10 年、20 季為蒐集候選目標，非 V1.0 硬年限 | **補充**；V1.0 不延後安全、資料可靠性、必要證據完整性、正式規則驗證及原 Gate；不以版本名稱放行原 HOLD |

### 13.2 與 V1.0 規格、DELTA 的關係

V1.0 規格（`UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md`）仍是股票案 v1.0 產品規格基準，其與 R6 的逐章差額見該檔文首〈R6 對映〉；`UI2_ONEBRAIN_V1_0_ACTIVE_PRESENTATION_CONTRACT_DELTA_2026-11-24.md` 仍是 DIFF、不是契約覆寫，其「OneBrain 移首屏」等欄位已由 R6 的頁底位置取代（見該檔文首註記）。**本檔仍是唯一的 Active presentation contract**，不並存第二份。

### 13.3 R6 明說未定／保留（不擅填）

短中長精確視窗（沿股票 DEC-142，不是固定 3/6/9 月；精確視窗另核）；新鮮度門檻與覆蓋口徑；刷新頻率、通知途徑、預測驗證門檻；全站監控覆蓋清單（待盤點）；通知設定與稽核入口落點；四 Lens 與「每頁單一頁級分析」的對應；頁底 OneBrain 字數上限（摘要項數／句數僅為 R7 §6 呈現候選、非硬上限；字數上限仍未定）；「持有」頁的程式識別碼是否更名（`PAGE_IDS` 與頁名標籤分開）；資料與設定頁的設定項目清單；C-tier 前瞻研究兩份互相取代（`NEWUI2_C_TIER_RESEARCH_SCOPE…` vs `…FORWARD_RESEARCH_VALIDATION_PLAN…`）R6 未指明沿用哪份，具體研究切片（C-R1～R4）**不視為已重啟**，依原 Gate 另行派工（c7455170503 第 3 點）。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-active-l350`，sha256 `dafccb8bd4160fb1c91a94d96400673da4eb36ebac480659a70904c0de26eecc`）

### 13.4 實作與守衛提示（給後續 writer）

- 本整併為 docs-only：**不動** `src/ui2`、`app_ui2.py`、`shared/ui2_contract/**`、`.streamlit/config.toml`。
- 實作 PR 會觸及的現行守衛（本批未實跑、未修改）：`tests/test_ui2_registration_and_boot.py::test_nav_has_exactly_the_five_pages`（整串標籤）、`tests/test_ui2_batch2.py`（PAGE_LABELS）、`tests/test_ui2_drawer_browser.py`（以標籤點頁、頂端固定導覽）、`tests/test_ui2_chip_contrast.py`、`tests/test_ui2_twii_kbar.py`、`tests/test_ui2_real_feed.py`（DEC-137 `source_hash`）。**守衛只能跟著契約改，不得為通過而放寬**；改頁名時勿動 `shared/ia_nav4.PAGE4_LABELS`（Legacy 四頁守衛共用），應於 `shared/ui2_contract/pages.py` 覆寫。
- R6 未在 `src/ui2`、`app_ui2.py` 內落地色票（R6 十六進位色值在這些路徑零命中）；落地時須新增 R6 色票與對比守衛。

---

## §14 R6 UI 視覺核准納入契約（2026-12-07；R6-UI-S0；append-only；目標層→施工授權限於下列切片，不放行任何原保留 Gate）

> **來源與地位**：客戶正式核准 [#1199 c7471280909](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471280909)（客戶逐字：「核准上述 UI 方案」），承接 GPT [c7471250225](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471250225)、R6（c7454799931／DEC-236）、線框 `NEWUI2_R6_NAV_THEME_TEXT_WIREFRAME_2026-12-06.md`（#1377／#1384／#1389 已合併）。本節是 §13「目標層」之後的**已核准視覺方向條款**；原 §1～§13 與 DEC 原文一字不動，取代走 DEC-236 取代鏈。
>
> **標記**：**〔客戶〕**＝客戶核准的方向（c7471280909 ①～⑦）；**〔工程〕**＝由工程依方向細化、**不是**客戶逐字核准的精確值，須於實作 PR 揭露實際值；**〔未核〕**＝仍須最小差額送審。
>
> **不變（原文 c7471280909）**：不以視覺核准替代 Stage F／G、實際 OneBrain caller、真持股、金融公式、資料權利、通知、部署、守衛改動等原保留 Gate；客戶未核准新增費用或資料權限；本核准不是全產品驗收或已施工聲明；雙版 Streamlit（1.56／1.59）、原 viewport／可及性／零假資料守衛**不得放寬**（只能跟隨契約改）；**對比不合格不得上線**。

### 14.1 核准條款

| # | 條款（現行有效讀法） | 標記 | 邊界與驗收 |
|---|---|---|---|
| ① | 桌機左側**固定**五頁導覽，可收合 | 方向〔客戶〕；欄寬、收合樣式與記憶、選中樣式〔工程〕 | 取代 §2.5／DEC-146 的頂端兩列（桌機）；Account Area 規則（⛔ secret／credential、⛔ 從 URL 猜登入）保留；鍵盤可操作、focus-visible、不以色彩單獨傳意 |
| ② | 手機上方五格導覽，**無橫向捲動**，支援 320px；採已量測候選 F（保留圖示、等寬、自然折行） | 方向＋候選 F〔客戶〕；等寬 CSS 與內距等細值〔工程〕 | 量測依據：線框 §3.2（390／375／360／320 溢出皆 0、格高 44）；實作後須重量測並附報告；每格可點區 ≥44×44；V2 屬〔工程〕內部自決 |
| ③ | **明亮預設**，可切換暗色並**記憶** | 方向〔客戶〕；切換位置與記憶機制〔工程〕 | 記憶只用既有偏好機制（session／既有），**不新增外部儲存、不新增外部服務**；不得因記憶失敗而卡住頁面（預設明亮） |
| ④ | 修正對比不足；維持台股**紅漲綠跌**與 **DEC-156 平盤灰十字**語意 | 方向〔客戶〕；色票與具體十六進位值〔工程〕（R6 原值為起點，見線框 §4） | 對比以實測為準：一般文字 ≥4.5:1（依 DEC-138(2)／chip 契約 `tests/test_ui2_chip_contrast.py` 的原適用門檻）；淺色次文字、暗色各狀態、chip、平盤灰須符合原可及性與 K 棒門檻；**不合格不得上線**；K 棒語意（`close>open` 紅、`<` 綠、`==` 灰十字線）不變，只換色值；具名 Copy 或色值若確需客戶核准〔未核〕，按最小差額送審，只阻相依切片 |
| ⑤ | 頁底**全寬** OneBrain 白話摘要；詳細條件／反證／證據按需展開 | 方向〔客戶〕；字數、收合預設〔工程〕 | 位置取代 §7（今日主要風險之後、Primary 圖之前）與 DEC-157 順序，**本節僅確立目標讀法**；真正的 OneBrain caller／Provider／Stage F 仍 HOLD，在其放行前 AI-off 與現行 projection 讀法不得破壞；本切片（S1）**不做頁底 OneBrain 內容** |
| ⑥ | 「資料與設定」集中全站**四軸**、缺漏數、完整明細；進階診斷預設收合；**不呼叫投資 AI** | 方向〔客戶〕；呈現（chips／表／條）、設定項目內容〔工程〕／〔未核〕 | 取代 §5 落點；四軸為加法（兩軸規則保留）；不得新增第六 Data State（DEC-124／FieldVM Gate）；覆蓋清單待盤點仍不擅填；資料權利未核者標「未核權利」不顯示為正常 |
| ⑦ | 「我的」含候選池、提醒、綜合決策、稽核入口 | 方向〔客戶〕；版位〔工程〕 | 通知設定與稽核入口落點的**內容**仍受通知 Gate／GOV-B3-D8 約束；稽核面預設收合（DEC-130 (b)）保留 |
| — | 延續：R6 五頁名稱（市場／標的／持有／我的／資料與設定）、8＋4 格線（僅適用有主圖與側重點的版面，其他頁不強造空欄；R7 §2；c7479382478）、頁首資料日期／狀態／帳號、各頁必要健康入口 | 〔客戶〕不重問 | 頁名顯示字落地若需改 `shared/ui2_contract/pages.py` 與其守衛（`tests/test_ui2_registration_and_boot.py` 等），屬 `src/ui2/shell/**` 以外的寫入，須 AI2 另核寫入範圍；`shared/ia_nav4.PAGE4_LABELS`（Legacy 共用）不得動 （本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w5-active-l379`，sha256 `5abd2670e0ef2280f3b2071c1ac1e4eea46fbfb15310bca8373f214183ce06aa`） |

### 14.2 V 清單收口

V1、V3–V9、V11–V13 依本次核准方向收口（c7471280909）；**V2（手機五格排版）與 V10（1280 欄比例）維持〔工程〕內部自決**，於實作 PR 揭露實際值。細部欄寬、字數、圖示／選中樣式、切換位置、色票、版位由工程依 14.1 方向細化，**不得把工程細值冒為客戶逐字核准**。

### 14.3 切片與授權範圍

- **R6-UI-S0（本節）**：docs-only，把核准寫成契約條款。
- **R6-UI-S1 導覽殼＋主題**（AI2 派工）：寫入限 `src/ui2/shell/**` 與其測試；不碰 views 內容與資料層；先跑既有 ui2 守衛與雙版 browser 測試；對比實測值附報告；動 `src/ui2` 後須重量測並重算 `source_hash`（DEC-137）。S0 合併前 S1 不 Ready。
- 其餘（⑤⑥⑦ 的內容落地）依各自原 Gate 與 AI2 後續派工，**本節不構成其施工授權**。

> 📌 **2026-12-07 射程註記（C-P0-R2）**：首行標題舊文（「現行唯一有效的 presentation contract」未限射程）
> 已加射程「R7 之下、與 R7 衝突時以 R7 為準」；產品目標唯一權威＝R7，治理規則唯一本文＝`PROJECT_RULES.md`。（首行舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ac-l1`，sha256 `781a88d2209fb74deff03791ba7f48c0402722f11efb9e032f6a8fba1fdcaf04`）
> 另：頂端 L3／L7／L14 與 L44／L63／L193／L233 已於 C-P0-R3 取代式改寫（舊行逐字存封存檔 `w15-ac-*` 區塊，區塊內含較早的 `w12-ac-*` 指標）；較早封存（base eac2e765 原行）id＝sha256：`w12-ac-l3`＝202ced502e568951effa73874e97e7dc053d23059a4e1c13b46ae412bd442d17、`w12-ac-l7`＝c65f2abbb17281b70664fd2ba37d3521e8ca3331358c4093d0a89250bb21ee58、`w12-ac-l14`＝e6b967c150da19fcd79d46fedfce48d8311d217a67cea138c0dacf367056b11e、`w12-ac-l44`＝7321e65a7886634f843344880fd59e67d3c4120c42dcff89747daa2705e3e75d、`w12-ac-l63`＝c43aca1ebe23bd7ff2f7614dd4a6c6bd2975c7cfca8f508024f29cc6a93817c4、`w12-ac-l193`＝ffca872a9aabcdac2e299641a8313c22ad12e73a6b6814e7e4fa14c50f0973d9、`w12-ac-l233`＝3ab5a5dc97d8c244c34257198124b8ab0c72c017a11071474c71fb2207655b3d；檔 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md`。

> 📌 **C-P0-R4 取代註（檔首 L5／L9／L16／L17 的舊行封存指標；放檔尾以免擠出首 4000 字守衛視窗）**：`w16-ac-l5`＝sha256 `24605243d46995b09e76eeab72b92a5b3a83444b1a8c990e91c4dcfdc392d3ef`；`w16-ac-l9`＝sha256 `3eb119495f91e1d1e506d545259d55f7cefad8f48165b16dab47b5251dab4bbb`；`w16-ac-l16`＝sha256 `18f200f19a535df333f9a27ce0893970530099d6b05100968f459c476c777cb8`；`w16-ac-l17`＝sha256 `ae61a37cd42b58dfb3861211a9582426d4e349198f92dec868fe581e17cf9ac8`（皆存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md`）。
