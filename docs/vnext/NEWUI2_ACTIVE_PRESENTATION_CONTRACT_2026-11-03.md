# New UI2 Active Presentation Contract（現行唯一有效；R7 之下的呈現語意與安全回歸契約；以 R7 為準）

> 📌 **位階**：產品目標、五頁布局、🗂資料與設定頁、導覽、主題與色票＝R7（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2、§3；客戶核准 #1199 c7479212103），本檔不重述。本檔管 **presentation 語意**（Presentation Compression≠Information Loss、Missing、Risk Cap、Evidence／Digest、資料健康度呈現、Preview 控制邊界）與安全回歸；**與其他文件衝突時，以本文件與 `docs/DECISIONS.md` DEC-128 為準**，R7 另有規定者除外；與客戶原文（DEC-128～133 fence）不一致時以 fence 為準並修本文件。仍然只有這一套 Active SSOT，不並存第二份。
>
> **不放行任何 Gate**：資料權利、Auth／OAuth／Sheet、Provider、部署、金融公式、通知、真持股、OneBrain runtime 皆不變；不宣稱既有 UI 已變更。🗂資料頁、Cloud、正式 Auth／Sheet／來源、OneBrain、C1～C7 驗收的現況以 `docs/HANDOFF.md`／`docs/PROJECT_STATE.md` 為準，不因本檔而視為通過。
>
> **⛔ 不得依舊 Wireframes／Freeze／Presentation Contract 內「▸ 為什麼（L2）」「▸ 指標明細（16 項）（L3）」「▸ 原始資料表／工程診斷（L3）」等 L2／L3 expander 條文施工**（DEC-128 §二 S21～S35 已將其降為 `SUPERSEDED / HISTORICAL — NOT ACTIVE`）；四頁硬上限、桌機左 rail 舊稱、手機 Drawer、手機底部四格與 Dark-only 等舊布局亦不得復活。
>
> ### Active interpretation（11 點；客戶 2026-11-03 (14) §4）
>
> 1. Presentation Compression ≠ Information Loss　2. 簡單但不能失去判讀能力　3. Chart-first　4. 主要圖表提供精簡 SPEC　5. 四個主要投資頁（📊🎯💼👤）不承載完整 L2／L3 diagnostics　6. 完整 Evidence 仍保留　7. 完整資料健康度集中於 🗂 資料與設定（§5）　8. UI ViewModel ≠ Decision Digest　9. OneBrain 讀完整正式 Evidence（⛔ 只能讀 UI slice 的讀法不是 Active）　10. **桌機固定左導覽，帳號區為 compact Account Area（§2.5）**　11. **手機為上方五格導航**（不橫捲；R7 §2）
>
> - **決策來源**：客戶 2026-11-03 指示 (13)（逐字見 DEC-128 fence）、追加裁示 (14)（DEC-129 fence；**優先於 (13) 衝突處**）、(15) 覆核（DEC-130 fence）：(a) 為**有條件同意**（Data State 五態與 Capability／Implementation Availability 兩軸分離，§5.1），(b)(c) 同意並附客戶新增限制（§3.2／§3.4／§6）。**本文件不是新的客戶裁示**。標「撰寫組暫定」者仍是 AI 總管暫定讀法、未經客戶覆核（§11）。
> - **src 註解與 docstring 若與本契約衝突，以本契約為準**（過時註解登記 `docs/BACKLOG.md` §5.1.26 `NUI2-COMMENT-DOCSTRING-SYNC`）；**⛔ 不得反過來改本文件去配合現行 UI**（客戶 (12)-6）。
> - **範圍**：New UI2（`src/ui2/**`、`src/services/ui2/**`、`shared/ui2_contract/**`、`app_ui2.py`）的五頁 Human Presentation 與周邊（資料健康度、Preview 控制、OneBrain 區塊、projection 邊界）。Old UI／Legacy New UI 不在範圍（凍結，不刪不改）。
> - **不改**：資料語意（DEC-124）、Single Action Authority、Risk Cap、System Action 語意、Decision Digest schema、任何公式／門檻／source。

---

## §1 最高原則：Presentation Compression ≠ Information Loss

1. UI 越簡潔，Decision Context **不能**越少。簡單，但不能失去判讀能力。
2. New UI2 Human UI＝**簡潔、Chart-first、關鍵判斷優先、少量必要 evidence、source／as_of／freshness micro-tag、不堆完整資料清單**。
3. 完整資料仍保存在 backend Evidence／Decision Context；「從 UI 移除」**不等於**刪資料（§8 清單）。
4. 判讀能力的檢驗：看完第一屏，使用者仍答得出「現在狀態？要不要行動？依據是什麼？資料可信嗎？」——這四問的**答案**留在 Human UI，**推導過程的全部明細**移到資料健康度／Evidence。

## §2 五頁與每頁優先順序

現行五頁＝📊 市場／🎯 標的／💼 持有／👤 我的／🗂 資料與設定（R7 §2；頁數上限已由 DEC-135 取代，新增主頁須先論證獨立使用者任務、比較方案、提供正式線框與資料契約）。各頁布局、導覽與主題以 R7 §2 為準。

每頁由上到下的優先順序（客戶 (13)-2；與 Wireframes §1 第一屏四問、DEC-127 順序**相容**）：

1. **狀態／結論**
2. **是否需注意／正式 Action State**（只呈現來自正式 deterministic action state 的動作；無動作＝「今日無需調整」或 `⬜`，⛔ 硬填）
3. **主要圖表**（Chart-first，§4）
4. **關鍵 evidence**（少量必要；例：兩套刻度、價格資料日、Risk Cap 完整性 chip、外幣逐字句——Presentation Contract §16 保留者）
5. **必要數字**
6. **簡短 source／as_of／limitation**（micro-tag；一行）

> 四問是**資訊需求**，不要求視覺 DOM 逐字 1→2→3→4（DEC-127 第 1 點）；frozen visual contract 優先決定排版。

### §2.5 Account Area（compact 帳號區；客戶 (14) §1；DEC-129）

- **未登入**：「登入」＋「⬜ 尚未登入」（客戶明示採用該字面）；**已登入**：「✅ 已登入」＋必要使用者識別＋登出入口。可選一行 Sheet／Portfolio selection compact status——**僅限已有正式 contract**，⛔ 新語意。
- **Account Area 不算獨立頁面、不增導覽項（五頁之外不開第六項）；⛔ 顯示 secret／credential；⛔ 從 URL／query parameter 猜登入狀態。**
- **Authentication State 必須來自正式 auth contract。⚠ 目前 repo 沒有 New UI2 用的正式 auth contract**：Preview 殼的 `ui2_account` selectbox（signed_out／signed_in／unavailable）只是**開發面 FAKE 場景**，**不是 auth contract**，不得當登入狀態來源；真實 auth 架構（OAuth 本體）屬 Opus 5.5＋High Gate（`NUI2-AUTH-CONTRACT-GATE`），本文件**不設計它**。
- 與 👤 我的頁內「連線狀態」的分工：頁內連線卡只出現一次（§3.4）；Account Area 只放 compact 狀態，兩者資料來源須同一個 auth contract（避免兩套登入狀態）。

## §3 各頁「應有／不應有」（L1 為主；L2／L3 明細移出的內容改放哪裡）

> **形態規則**（📊🎯💼 整頁 0 個完整 evidence expander；👤 的稽核面入口〔Digest Viewer L1、Rule Registry，預設收合〕為明列例外〔Active：DEC-130 (b)，預設收合、不搶主 UI〕，但 👤 同樣不得有「為什麼／指標明細／原始資料／工程診斷」類 evidence expander）：Human VM 的 `SectionVM.level` 只允許 `L1` 與「關鍵 evidence 精簡層」；**⛔ 不得出現任何標示 L2／L3 的 expander、標題或標籤**（資料健康度的 Level 3 developer diagnostics 除外，見 §5）。「精簡 evidence」＝單行／小 chip／圖下方 SPEC 行／必要數字旁的 micro-tag，**不是**被摺起來的段落。
>
> **客戶特定例外（DEC-209；客戶「同意」，#1199 comment [7025346343](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7025346343)）**：🗂 資料頁**僅 Real-data Preview** 多一個預設收合 L2「各項明細」（`data_freshness_items`；八項固定順序），`SHOWN_FOLDS` 因此為 4 項。FAKE 軸無此區塊；不是全域解凍，不開放其他頁／其他 section。

### 3.1 📊 市場

| 應有（`KEEP`） | 不應有（Human UI） | 移出內容的新去處 |
|---|---|---|
| 頁首 → 🚀 更新今日戰情 CTA（含不可用原因）→ 今日結論（逐字）→ **手機**：市場目前狀態（五態；⛔ 偏多／中性／偏空）→ Risk Cap（`⬜ 無法判定`）→ 是否需要行動 → 下一步 → 今日主要風險（L1；退化句逐字；緊接、⛔ 被插隊）；**桌機**：三個狀態 tile〔市場目前狀態／Risk Cap／今日主要風險（L1；退化句逐字）〕→ 是否需要行動 → 下一步（客戶確認，DEC-133；不改已核准視覺順序 Wireframes §2.1／DEC-122 Q3=A）；兩端其後依 R7 §2：Primary 台股主圖（+SPEC）→ 核心指標卡（台股、VIX、US10Y、利差、DXY、PMI／景氣；每卡值·短狀態·as_of·源）→ 國際 small multiples → VIX＋既有門檻帶 → Macro mini → 圖 C Research 空槽；頁底全寬單一 `🤖 OneBrain Outlook` 槽（§7） | `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 三個 expander；L0 位階完整說明（`NOT_LOADED_PENDING_BREADTH_EXPLAIN` 等）整段；工程字樣（PORT／Gate／Stage／Aggregator／路徑 C／nonce／規則分支 id…）；大量 Missing 清單；題號鷹架「①②③④」可見文字（INFERENCE：它們是線框註記，不是產品文字；`data-ui2-q` 錨點保留） | 位階完整說明→**資料健康度·市場位階項 Level 2**；16 項逐格明細→Evidence／Digest ＋資料健康度摘要（例「14／16 可讀」）；原始資料表→backend（不上 UI）；工程診斷→**資料健康度 Level 3**；counter evidence→🤖 OneBrain Outlook（§7）＋Digest；Missing 清單→資料健康度 |

> **今日主要風險的範圍性覆蓋（DEC-208；使用者「同意」，#1199 comment [7021388731](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7021388731)）**：「今日主要風險（L1；退化句逐字）」**僅限 New UI2＋FAKE＋SCENARIO_COLD＋更新 CTA disabled 的 📊 今日主要風險**：外露由 `⬜ 尚未載入，請按更新` 改為 `⬜ 尚未載入`（detail『FAKE 示意：尚未載入』）；全域 `RISK_SENTENCE_NOT_LOADED` 與 Legacy `_market_blocks.py` 逐字保留；其餘場景（含 Real）不變。

### 3.2 🎯 標的

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 模式膠囊（市場精選／即時查一檔）→ 搜尋 → 查詢摘要 → W-4 context 行（輕量、Neutral／Info）→ **精選**：產業機會 Top 5、候選 Top 10、**查看全部候選／CSV／`› 查看此檔`**（使用者功能，DEC-121 Q2=B）、選股條件＋一行摘要（使用者功能；**Active：DEC-130 (b)**——選股條件只顯示精簡、人類可讀版本，完整 rule detail／engineering detail 不上主頁；全部候選／CSV 為次層操作；⛔ 不得讓這些功能把 🎯 主頁做成資料牆）→ **查一檔**：Header＋chips → 6 維 Snapshot → Primary 價格圖（+SPEC）→ 基本面／估值（EPS basis·source·as_of·PE multiple 壓成一行 SPEC，Freeze §10）／籌碼／產業／風險的**精簡 chart-first 卡** → `🤖 研究解釋` 槽 → 加入觀察（disabled，直到寫入 Gate） | 標題含「（L2）」「（L3）」的 expander；`▸ 完整 6 欄表／跨季趨勢（L3）` 作為 **evidence** 摺疊（「查看全部」是使用者功能，保留）；「Legacy UI 層…第二套規則…PORT 至 L3」類工程句；大量 Missing 清單 | 跨季趨勢／完整分析明細→Evidence／Digest（是否保留為使用者「完整分析」功能＝DEC-132 設計候選，§11）；來源／口徑／公式→資料健康度 Level 2 |

### 3.3 💼 持有

持有頁含成本、報酬、配置、健檢；配置穿透、重疊／集中度、替代標的、What-If 主在「持有」、標的可作候選比較（R7 §7）；唯讀記憶體、不寫 Sheet、不下單；真持股／OAuth／Sheet HOLD 不變。

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 頁首＋主 CTA（依 Wireframes §4.1 在 header 列）→ Portfolio 狀態／Risk Cap／今日需處理（只放正式 Action）→ Portfolio Overview 圖（performance、benchmark、sector exposure、strategy distribution、concentration）→ Holdings Table L1 八欄（代碼、名稱、持股比例、成本、現價、報酬、策略、System Action）→ 建議持股水位（市場端）卡 → OneBrain 持股摘要槽 | `▸ L2 明細`（fundamental、risk、chip、**evidence、rule IDs**）與 `▸ L3 原始明細` 作為頁內 expander；工程句 | evidence／rule IDs→**Decision Digest／Evidence**；兩套刻度、80/20、停利、換股、VaR 等**使用者分析**以精簡 chart-first 形態保留（Freeze §2.3），不以 expander 摺疊；原始明細→backend |

### 3.4 👤 我的

我的＝候選池、觀察清單、綜合決策提醒、帳號（另：個人期限／風險偏好、條件提醒、歷史訊號驗證與績效歸因；R7 §2）；**完整資料健康度不由「我的」承載**（集中於 🗂 資料與設定，§5）。稽核入口方向＝「我的」（客戶 §14 ⑦）；通知設定與稽核面落點的**內容**受 `docs/BACKLOG.md` GOV-B3-D8 約束；稽核面「預設收合、不搶主 UI」（DEC-130 (b)）。通知／外觀偏好屬 🗂 資料與設定（§3.5）。

| 應有 | 不應有 | 新去處 |
|---|---|---|
| 候選池、觀察清單、綜合決策提醒、帳號、個人期限／風險偏好、條件提醒、歷史訊號驗證與績效歸因（R7 §2）；連線狀態（Google／Sheet）＋主 CTA（**各只出現一次**）→ 一般設定（Portfolio、Watchlist、Strategy；各項歸屬依 R7 §2，不在此擅定）→ **稽核面**（Audit：Decision Digest Viewer L1 句型、Rule Registry 唯讀；預設收合、不搶主 UI；**Active：DEC-130 (b)**） | 同一連線狀態或 CTA 重複出現；「OAuth…nonce…路徑 C」等工程句；Digest 的 raw structured snapshot／Registry 明細／工程診斷放在 Audit 一般層 | Data Freshness、System Information→**資料健康度 Level 1／2**；Digest raw snapshot、工程診斷→**資料健康度 Level 3（預設收合）**；過 `scrub_secrets`，⛔ 外露 §5 禁曝險清單 |

### 3.5 🗂 資料與設定

全站完整資料健康度（四軸、逐來源明細、進階診斷）唯一集中於此（R7 §2、§3；§5 為其呈現語意）；**不呼叫投資 AI**；各投資頁只留必要來源／日期／缺值與健康入口，不重複整張診斷牆，也不因集中而刪必要證據。一般設定（外觀偏好、通知偏好）亦集中於本頁。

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

## §5 🗂 資料與設定 → 資料健康度（完整資料診斷的唯一集中處）

**定位**：完整資料診斷**集中**至此，不再散落各投資頁（投資頁只留 micro-tag 與一行狀態入口，點擊導向本區；**Active：DEC-130 (b)**）。四軸（取得完整度／正確性／新鮮度／分析完整度）、功能級降級與母集定義以 R7 §3、§4 為準；四軸是覆蓋面向的**加法**，不取代下方 Data State 五態。客戶原話：「資料健康度 我仍然堅持要保留，資料不齊全 分析就會錯誤」——資料健康度中心不得因 UI 簡化、五頁整併、OneBrain 或去重而取消、分散完整診斷或降級，也不因集中而刪除必要證據；全站完整健康唯一集中於「資料與設定」，「我的」無完整診斷牆。

**涵蓋項目（適用者）**：台股大盤、國際市場、VIX、利率／殖利率／利差、DXY、PMI／景氣、市場廣度、產業、法人／籌碼／融資、個股價格、基本面、估值、持股／portfolio、Risk Cap inputs、System Action inputs、Sheet／settings、其他正式 canonical sources。（尚無 canonical 的項目顯示 `⬜ 尚未接線`，⛔ 捏造來源。）股票原八項（TWII、外資、融資、M1B／M2、PMI、板塊、市場位階、基本面）是最低集、不是全站母集；分母／欄位在 vnext 內尚無核准定義＝**未定**；不把缺值當零、不把局部覆蓋當全部。

**每項可含的欄位**：資料名稱｜status｜是否取得｜source｜as_of｜retrieved_at｜freshness｜Missing／failed reason｜proxy／estimated｜source health。（缺的欄位顯示缺，⛔ 補推估值；`retrieved_at`、`source health` 若 canonical 尚無＝資料契約缺口，登記 `NUI2-DATA-HEALTH-FIELD-GAPS`，⛔ 自行新增資料 contract。）

**三層**：

| 層 | 內容 | 預設 |
|---|---|---|
| **Level 1 使用者可讀摘要**（含覆蓋範圍） | 逐項**兩個分離欄位**（見 §5.1）：`狀態(Data State)` 欄用符號 `✅ 正常`、`◷ 可能過期`、`◇ 資料未備`、`⛔ 來源不可用`（＋Not Evaluated 的既有字樣）；`接線(Capability)` 欄用 `⬜ 尚未接線`／已接線；頂端一行總計（例「資料 8／9 正常 · 1 項待更新」，DEC-091 §二） | 展開可見（撰寫組暫定：預設展開未經客戶覆核） |
| **Level 2 完整逐項可篩選清單** | source、as_of、retrieved_at、freshness、Missing／failed reason、proxy／estimated；完整逐項可篩選明細不得因收合而藏重要缺漏（R7 §2；DEC-209 八項預設收合明細沿用） | 見 DEC-209 |
| **Level 3 developer diagnostics** | 供 QA／工程；**預設收合**；仍受下列禁曝險清單約束（「Level 3 只准遮罩後診斷代碼」**比客戶原文嚴格**，屬撰寫組暫定；客戶原文只禁清單所列項目） | 收合（進階診斷預設收合為客戶原文） |

**⛔ 不得一般曝光（任何層、任何 Human 面）**：API key、secret、token、env var 名、raw exception、traceback、module path、credential detail、internal stack、OAuth credential（Sheet ID 只顯示末 6 碼）。一律過 `scrub_secrets`。

### §5.1 Level 1 兩軸分離（Active；客戶 2026-11-03 (15)(a)「有條件同意」；DEC-130 §二）

資料健康度同時涉及**兩條互相獨立的軸**，**不得混成單一 status**：

| 軸 | 成員 | 規則 |
|---|---|---|
| **Data State 軸** | **只有五態**：OK／Missing／Stale／Unavailable／Not Evaluated | **不得新增第六態**；`Not Evaluated` **保留原有正式語意**（規則／計算尚未執行或不在本次評估範圍） |
| **Capability／Implementation Availability 軸** | 尚未接線（`⬜ 尚未接線`）／已接線 | **`⬜ 尚未接線` 不是 Data State**；⛔ 映射成 Not Evaluated、Missing、Unavailable 或任何第六態 |

「衝突」「未核權利」是否需新增 Data State 成員＝**未定**，**不得由本層自行新增**，須先過 DEC-124／FieldVM Gate；與 `PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`「五軸」的關係＝NV。缺值／過期／衝突／未核權利／未接線／未評估須分列（R7 §3）。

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
- **Digest `DataStatus` 六值 vs UI2 `FieldState` 五值：無核准對映**，不得在本節或實作中自行對映；現行落點見 `docs/BACKLOG.md` `FUI-FOUR-STATE-MAP`（#1456 矩陣 §0「資料語意對映」）。
- **守衛**：`tests/test_ui2_guards.py` `check_axis_separation`（FieldState 恰五態、capability 不共用成員、Data State 欄不得含「尚未接線／尚未提供」）；`tests/test_ui2_contract_teeth_pending.py` `T_new_8`（待 P6，strict xfail）。

## §6 Preview 控制的去向（FAKE／Real 切換、場景、帳戶）

> **現況更新（事實更新，不新增裁示、不擴大核准範圍；2026-12-08）**：下列四句舊敘述已不再現行，依序是「去向＝僅 `?ui2_dev=1` 顯示的開發面」「預設 feed＝FAKE 不變」「FAKE／場景／帳戶維度 cutover 前移除」「橫幅（fake data）保留至 cutover」，各句於原位以〔歷史〕標註、原文保留。現況＝`app_ui2.py` 一律 Real-data Preview：`?ui2_dev=1`、`?feed=fake`、舊 session 殘留的 `ui2_feed` 皆不影響畫面；預設道 0 個 Preview 控制；FAKE／場景／帳戶維度只存在於 `tests/fixtures/`（守衛 `tests/test_no_fake_in_product.py`）；Real 缺值如實顯示 ⬜／STALE，不 fallback 到任何其他來源。**依據**：D2=A（客戶 #1199 comment 7052908287，預設 Real）＋R23.177（comment 7368574215）第 3 點「測試夾具隔離」（最小合成輸入只放 `tests/fixtures/`，正式產品不得以 query／session／env／dev flag 繞出）與第 4 點「清理」（已入庫 FAKE 執行路徑改成標準空態）＋R23.178（comment 7369585675）S0（先斷 dev／query／session／未知 feed 的 FAKE 分派）。程式入口事實見 `app_ui2.py` 檔頭說明。`NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md`「預設資料來源為 FAKE」＝歷史（凍結檔不改，依 PROJECT_RULES 38.7 換讀），現況以本節為準。

- **不是正式產品資訊架構**；⛔ 不得讓它看起來像產品內容（**Active：DEC-130 (c)**）。
- **去向**〔歷史，不再現行：現況見本節首段；`?ui2_dev=1` 現不影響畫面〕：開發／測試專用面——僅當 `?ui2_dev=1`（或等價的 developer-only surface）時顯示；明顯標示「非產品內容」；外觀與產品區隔（虛線框、等寬字）。客戶 (15)(c) 要求（Active）：**①一般使用者 UI 不顯示 ②不放 sidebar（亦與桌機左導覽衝突）③不增加正式導航（不開第六導覽項）④production presentation 不依賴它 ⑤不曝光 secret／credential／raw developer diagnostics ⑥`ui2_dev` query parameter 只能控制 developer preview surface，⛔ 不得與正式 auth state 混用、⛔ 不能被當成登入證據**（Authentication State 只來自正式 auth contract，§2.5）。守衛：`tests/test_ui2_guards.py` `check_ui2_dev_not_auth`（defense-in-depth）；`T_new_5`／`T_new_9`（待 P1）。
- 預設道（無旗標）**0 個** Preview 控制（含 `ui2_account` 帳戶場景——它只屬開發面 FAKE，非 auth contract）；預設 feed＝FAKE 不變〔歷史，已取代：預設一律 Real，見本節首段〕。session key 仍限 `ui2_` 前綴（`ALLOWED_UI2_WRITES` 不擴）。
- FAKE／Real 與場景維度（loaded／cold／missing／stale／unavailable／not_evaluated）、帳戶三態**保留供測試**，不屬 production presentation contract；cutover 前移除〔歷史，已取代：現只在 `tests/fixtures/`，產品入口無此維度，見本節首段〕（`NUI2-PREVIEW-CONTROL-AXES` 不變）。
- 〔歷史，不再現行：產品入口無 FAKE 模式，無 fake data 橫幅；`git grep -n -i "fake data" -- src/ui2 shared/ui2_contract app_ui2.py` 0 命中〕橫幅（「New UI2 Preview（fake data）」／Real 版）屬 Preview 標示，保留至 cutover（客戶 (11) A3）。
- **未驗（NV）**：Cloud 上 Streamlit Deploy／⋮ 按鈕可見性（UI2 CSS 已隱藏、本機實測不可見；`NUI2-P1-TOOLBAR-CLOUD-UNVERIFIED`）。

## §7 `🤖 OneBrain Outlook` 區塊

- **位置與範圍**：各投資頁主功能下方單一頁級 OneBrain 分析（桌機頁底全寬；有 8:4 兩欄時在兩欄之後；先核心結論，再條件／反證／來源按需；R7 §2、§6；A2 客戶 c7480644972）；**不建每頁獨立 AI；設定／資料頁無投資 AI**；AI-off 仍須可用；靜態槽不等於 AI 接線。摘要項數／句數僅為 R7 §6 呈現候選、非硬上限，原更嚴文案保留；字數上限＝**未定**。
- **一般使用者只看適合人的精簡結果**：summary、outlook、signal consistency／可判定覆蓋資訊（依 Freeze §15.2 正式 contract）、主要 reasons、重要 counter-evidence、limitations。完整底層 evidence **不必**全部展示。
- 未啟用前（Stage G 前）＝ `🤖 OneBrain Outlook ⬜ 尚未提供`＋資料狀態 coverage chip（⛔ 寫成 confidence）。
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

**永久 invariant**：**UI 沒顯示的資料，不代表 OneBrain 不得讀；OneBrain 能讀的資料，也不代表 UI 必須全部呈現。** 兩個 projection 彼此不決定對方；現行 `PageVM`／`PageContext` 的 `context` 是「Human UI 全量」，**不是** Decision Context（Digest 由 canonical services headless 組裝，不由 UI2 VM sections 衍生，Freeze §14）。完整證據母集獨立於 UI 顯示：UI Top-N／圖表／摘要不得成為 AI 母集上限。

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

> **T_new_1b 驗收對象（P3，客戶 2026-11-03 (17) A2；DEC-131）**：「Human UI 不渲染 L2／L3 evidence expander」與「`PageVM`／`PageContext.sections`／lookup sections 仍完整保存 evidence」是**兩件事、都要驗**——前者驗渲染層（`T_new_1`）、後者驗 VM 層（`tests/test_ui2_p3_evidence_preservation.py` baseline）。渲染白名單＝`src/ui2/views/_page.py::SHOWN_FOLDS`（🎯 選股條件、👤 Decision Digest／Rule Registry 稽核入口；🗂 Real-data 資料頁各項明細，DEC-209）。

## §9 現行 runtime 與本契約的落差

現行 Preview 與本文件有落差時屬 **implementation deviation**：由 `docs/BACKLOG.md` §5.1.26 與各 PORT 項登記修正，**不得反過來改本文件配合 UI**。⚠ 缺的圖／持股表／候選清單需要資料或 VM 欄位，**不是純 presentation**：只能先放 honest `⬜` 槽，功能留在 `NUI2-COMPONENT-GAP` 與各 PORT 項。落差的現況快照以 BACKLOG／HANDOFF 為準，不在本檔維護。

## §10 仍有效的跨文件對照（取代清單見 DEC-128 §二 S21～S35）

> 狀態：**KEEP**＝仍有效｜**MIGRATE**＝內容仍需要、落點改到資料健康度或 Evidence／Digest。被取代（SUPERSEDE／REMOVE）的段落清單以 `docs/DECISIONS.md` DEC-128 §二（S21～S35）與 `FINAL_UI_SUPERSEDE_MAP` §1 為準，不在此重列。

| 文件 | 段落 | 狀態 | S／備註 |
|---|---|---|---|
| `PROJECT_RULES.md` | §19.2 資料中心責任 | MIGRATE | S23 → 資料與設定 → 資料健康度 |
| 〃 | §19.8 Missing 語意／DEC-124 五態三軸 | KEEP | 資料健康度符號為別名；兩軸分離（Active，DEC-130 (a)） |
| 〃 | §19.9／§19.4 Presentation vs Decision Logic 分離 | KEEP | |
| 〃 | §24.1 Presentation Contract 是呈現 SSOT | KEEP | 現行 SSOT＝本文件（見 §30） |
| 〃 | §25.1 位階；§30（新） | KEEP | 新 DEC 依位階第 4 點優先；永久規則 |
| `DECISIONS.md` | DEC-091 §二 資料健康小入口；DEC-072／DEC-076 §6 資料中心；DEC-081 第 7 點其餘互動完整性／Q4=C 資料中心分流 | MIGRATE／KEEP | S22／S23 |
| 〃 | DEC-081 Q2-2 卡面客戶措辭；DEC-109 十五～十七（invariant 前身）；DEC-121 Q2=B 查看全部／CSV；DEC-122 §0.1.3-6、§14、§15；DEC-123 (5)-6／(5)-8（audit presentation 落點改 👤 稽核面／資料健康度）；DEC-124；DEC-127 | KEEP | 使用者功能與 invariant |
| `PRESENTATION_CONTRACT_vNext` | §1、§2 Budget、§3 五問與 L1／L2；§8 Missing ≠ 0、§9、§10 Top-N、§11 R10、§12.4、§18 工程字樣 | KEEP | §18 擴及各投資頁全部 Human UI；§10 Top-N 規則本文只在該契約 §10（本表不重抄），各頁實際 N 以 WIREFRAMES／DEC-121 為準 |
| `FINAL_UI_CONTRACT_FREEZE` | §0.1、§1、§5、§6～§9、§13～§15、§16.5 後半 | KEEP | §16.5「下沉」落點→Evidence／資料健康度（MIGRATE） |
| `NEWUI2_WIREFRAMES` | §1、§6、§9（W-1～W-11、DEC-127、W-4）及版面其餘 | KEEP | L2／L3 `▸` 行已取代（S30） |
| `NEWUI2_ARCHITECTURE_GATE` | §1.5 invariant、§4.2-6、§7 Preview strategy、§9 守衛 | KEEP | 加 projection 與 Preview 控制位置補註（S35） |
| `NEWUI2_MIGRATION_CUTOVER_CONTRACT` | 新債 Preview 控制 cutover 前移除 | KEEP | |
| `NEWUI2_REUSE_MATRIX` | `src/ui2` 重用分類 | KEEP | render policy 只改 views |
| `NEWUI2_REAL_FEED_MAPPING` | 四頁 canonical 對映、跨頁一致性、白名單 | KEEP | |
| `docs/governance/UI_VISUAL_FIDELITY_GATE` | Decision Density | KEEP | |
| `DECISION_DIGEST_CONTRACT_vNext` | §1 Data View ≠ Decision Context；A6 資料健康 | KEEP | (13)-8 要求 Digest 含 data health／freshness → `NUI2-DIGEST-DATAHEALTH-XREF`（另案 Gate） |
| `ONEBRAIN_ARCHITECTURE` | 「不把大量 raw 無差別塞 LLM」 | KEEP | Digest 是結構化，不是 raw dump |
| `BACKLOG.md` | `NUI2-PREVIEW-CONTROL-AXES` | KEEP | S35 |
| `FINAL_UI_CAPABILITY_MAP` | 落點欄 L2／L3（M06、M11～M17、T、H、E10 …） | MIGRATE | S31（能力一個都不消失；原文見 DEC-128 §二 S31） |
| `NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST`、`NEWUI2_MIGRATION_CUTOVER_CONTRACT` | §15 C2、§17 L2／L3 插隊、§19-2；C2「L1／L2／L3」 | MIGRATE／SUPERSEDE | S32（驗收口徑改依本文件；四頁整頁 0 evidence expander 的現行讀法見 DEC-128 S32 用語澄清） |
| `NEWUI2_REAL_FEED_MAPPING` | M1b／M15～M17／E13／E14；§11-6；§11-9 | MIGRATE | S33（L2 落點與指引改指資料健康度） |
| `BACKLOG.md` | `DH-DATA-CENTER`、`UIX-DATACENTER-CONTROLS`、`NEWUI-STAGE-D8-DATA-CENTER`、`NEWUI-STAGE-D10-SHARED-COMPONENTS`、`UIX-MKT-ENTRY-BUTTONS`、`NUI2-REALFEED-REGIME-L1-BRIEF` | MIGRATE | S34（能力保存義務） |
| `PROJECT_RULES.md` 第 40 節 §1.A-4 | 灰＝未載入、紅＝真錯誤 | KEEP（不動） | 與 `⛔ 來源不可用` 色張力見 §5.1（沿 Unavailable 紅，撰寫組讀法） |

Legacy 測試（`test_uim_market_page.py`、`test_p4_1_market_first_screen.py`、`test_p4_2_market_charts.py`、`test_p05_why_v2_cards.py`、`test_uim_revert_chain.py`、`test_nav1_revert_chain.py`、`test_batch_z54.py`）鎖的是 **Legacy-only**，不是 New UI2 active contract，保留不動；New UI2 待改測試清單見 `docs/BACKLOG.md` §5.1.26 與 `tests/test_ui2_active_contract_docs.py::PENDING_UI_CORRECTION_TESTS`。

## §11 撰寫組暫定與未驗

- **DEC-130 (a)(b)(c) 已是正式 Active**（客戶 2026-11-03 (15)）：(a) 資料健康度 Level 1 符號為別名，**有條件同意**＝Data State 五態與 Capability 軸分離、`⬜ 尚未接線` 不是 Data State、同列拆欄（§5.1）；(b) 稽核面保留在 👤 並預設收合／🎯 選股條件與查看全部候選・CSV・查看此檔保留但維持 Presentation Compression（§3.2／§3.4）；(c) Preview 控制去 `?ui2_dev=1` 開發面且不得當登入證據（§6）。
- **撰寫組暫定（客戶 (15) 未涵蓋；未經客戶覆核）**：Level 1 預設展開；「Level 3 只准遮罩後診斷代碼」嚴於客戶原文；`⛔ 來源不可用` 的顏色（沿 Unavailable 紅）。DEC-128 §四 (d) Re-open 模板仍可用於推翻。
- **🎯 跨季趨勢／完整分析**（客戶 2026-11-04 (18)／DEC-132）：暫不恢復舊 L3 expander；保留為後續使用者分析能力的**設計候選**（精簡圖卡優先；資料來源、EPS 口徑、版型另行驗證；不自行開工或新增公式）——**仍 Pending／設計候選，不是核准功能**；另 👤 Data Freshness／System Information 維持不在一般 Human UI、由 P6 承接（`NUI2-P3-FRESH-SYSINFO-HIDDEN` 為客戶裁示）。
- **過渡期限制（P3）**：L0 市場位階**完整說明**（`regime_arbiter.*_EXPLAIN` 逐字常數；VM `位階說明` 列）保留在 VM／canonical，Human UI 不再渲染 L2，過渡期使用者看不到完整說明——L1 只保留 `REGIME_SEE_WHY` 一句簡短原因；完整說明由 P6 資料健康度承接。**Decision Digest 是否涵蓋未驗**（實測 Digest builder 不含位階完整說明、指標明細、lookup 基本面／估值；`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY`），未來 OneBrain 批須先核對 Digest 缺欄（`NUI2-P1-L0-EXPLAIN-WITHHELD`）。
- **INFERENCE**：題號鷹架可見文字應移除；工程字樣擴及各投資頁全部 Human UI（PC §18 擴大）。
- **未驗（NV）**：FAKE 非 loaded 場景截圖；Safari／Firefox／iOS／真機；Cloud 上 Deploy 按鈕；AppTest query_params 在 Streamlit 1.56 floor 的支援（1.59.2 已實測；DEC-130）；本文件由單組撰寫（獨立 QA 見 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §20，**未自勾**）。

- **R6 明說未定／保留（不擅填）**：短中長精確視窗（沿股票 DEC-142，不是固定 3/6/9 月；精確視窗另核）；新鮮度門檻與覆蓋口徑；刷新頻率、通知途徑、預測驗證門檻；全站監控覆蓋清單（待盤點）；通知設定與稽核入口落點；四 Lens 與「每頁單一頁級分析」的對應；頁底 OneBrain 字數上限（摘要項數／句數僅為 R7 呈現候選、非硬上限）；「持有」頁的程式識別碼是否更名（`PAGE_IDS` 與頁名標籤分開）；資料與設定頁的設定項目清單；C-tier 前瞻研究兩份互相取代（`NEWUI2_C_TIER_RESEARCH_SCOPE…` vs `…FORWARD_RESEARCH_VALIDATION_PLAN…`），具體研究切片（C-R1～R4）**不視為已重啟**，依原 Gate 另行派工（c7455170503 第 3 點）。
- **出處揭露**：本文件及相關文件中標示「AI2 裁示」者＝AI 總管裁示，**不是客戶逐字**；R6→R7 取代鏈以 `docs/DECISIONS.md` DEC-236 為準，現行目標＝R7（客戶核准 #1199 c7479212103）。
- **色票守衛**：色票唯一定義＝R7 §2；落地時須新增對應色票與對比守衛（現行 `tests/test_ui2_chip_contrast.py`）；守衛只能跟契約改，不得放寬。

## §12 怎麼用（給新 session）

1. 先讀本文件＋DEC-128＋R7；再讀 `docs/PROJECT_STATE.md`、`docs/HANDOFF.md`。
2. 要施工 UI：以 R7 與 #1199 AI2 最新工作池為準；本文件只管 presentation 語意與安全回歸基線；UI 批每批 ≤3 項（DEC-006，生效）；舊文件的 L2／L3 `▸` 行一律不照做。
3. 遇到衝突：R7（產品目標與五頁布局）＞本文件／DEC-128＞其他文件。若本文件與客戶原文（DEC-128 fence）不一致，以 fence 為準並修本文件。
4. 版面結構（新區塊版型、桌機兩欄）仍須先出文字線框草稿（`PROJECT_RULES.md` 38.5 A-8）；把壞畫面修回本 contract 不在此限。
5. **守衛只能跟著契約改，不得為通過而放寬**：實作 PR 會觸及 `tests/test_ui2_registration_and_boot.py::test_nav_has_exactly_the_five_pages`（整串標籤）、`tests/test_ui2_batch2.py`（PAGE_LABELS）、`tests/test_ui2_drawer_browser.py`、`tests/test_ui2_chip_contrast.py`、`tests/test_ui2_twii_kbar.py`、`tests/test_ui2_real_feed.py`（DEC-137 `source_hash`）；`tests/test_ui2_drawer_js_guard.py::test_drawer_js_is_fully_retired` 守 drawer 零 JS。改頁名時勿動 `shared/ia_nav4.PAGE4_LABELS`（Legacy 四頁守衛共用），應於 `shared/ui2_contract/pages.py` 覆寫。動 `src/ui2`／`app_ui2.py` 須先過原 amendment 程序並重量測（DEC-137 `source_hash`）。

## §14 視覺核准條款（客戶 c7471280909；R6-UI-S0）

> 客戶正式核准 [#1199 c7471280909](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471280909)（客戶逐字：「核准上述 UI 方案」），承接 GPT c7471250225、線框 `NEWUI2_R6_NAV_THEME_TEXT_WIREFRAME_2026-12-06.md`。**〔客戶〕**＝客戶核准的方向；**〔工程〕**＝工程依方向細化、**不是**客戶逐字核准的精確值，須於實作 PR 揭露實際值；**〔未核〕**＝仍須最小差額送審。
>
> **不變（c7471280909 原文）**：不以視覺核准替代 Stage F／G、實際 OneBrain caller、真持股、金融公式、資料權利、通知、部署、守衛改動等原保留 Gate；客戶未核准新增費用或資料權限；本核准不是全產品驗收或已施工聲明；雙版 Streamlit（1.56／1.59）、原 viewport／可及性／零假資料守衛**不得放寬**（只能跟隨契約改）；**對比不合格不得上線**。

| # | 條款（現行有效讀法） | 標記 | 邊界與驗收 |
|---|---|---|---|
| ① | 桌機左側**固定**五頁導覽，可收合 | 方向〔客戶〕；欄寬、收合樣式與記憶、選中樣式〔工程〕 | Account Area 規則（⛔ secret／credential、⛔ 從 URL 猜登入）保留；鍵盤可操作、focus-visible、不以色彩單獨傳意 |
| ② | 手機上方五格導覽，**無橫向捲動**，支援 320px；採已量測候選 F（保留圖示、等寬、自然折行） | 方向＋候選 F〔客戶〕；等寬 CSS 與內距等細值〔工程〕 | 量測依據：線框 §3.2（390／375／360／320 溢出皆 0、格高 44）；實作後須重量測並附報告；每格可點區 ≥44×44 |
| ③ | **明亮預設**，可切換暗色並**記憶** | 方向〔客戶〕；切換位置與記憶機制〔工程〕 | 記憶只用既有偏好機制（session／既有），**不新增外部儲存、不新增外部服務**；不得因記憶失敗而卡住頁面（預設明亮） |
| ④ | 修正對比不足；維持台股**紅漲綠跌**與 **DEC-156 平盤灰十字**語意 | 方向〔客戶〕；色票與具體十六進位值〔工程〕（色票唯一定義＝R7 §2） | 對比以實測為準：一般文字 ≥4.5:1（依 DEC-138(2)／chip 契約 `tests/test_ui2_chip_contrast.py` 的原適用門檻；DEC-138(2)「Light 若可達且對比不合格須停手回報」保留為驗收條件）；K 棒語意（`close>open` 紅、`<` 綠、`==` 灰十字線）不變，只換色值；具名 Copy 或色值若確需客戶核准〔未核〕，按最小差額送審，只阻相依切片 |
| ⑤ | 頁底**全寬** OneBrain 白話摘要；詳細條件／反證／證據按需展開 | 方向〔客戶〕；字數、收合預設〔工程〕 | 位置取代舊「今日主要風險之後、Primary 圖之前」（DEC-157 順序）；真正的 OneBrain caller／Provider／Stage F 仍 HOLD，在其放行前 AI-off 與現行 projection 讀法不得破壞 |
| ⑥ | 「資料與設定」集中全站**四軸**、缺漏數、完整明細；進階診斷預設收合；**不呼叫投資 AI** | 方向〔客戶〕；呈現（chips／表／條）、設定項目內容〔工程〕／〔未核〕 | 四軸為加法（兩軸規則保留）；不得新增第六 Data State（DEC-124／FieldVM Gate）；覆蓋清單待盤點仍不擅填；資料權利未核者標「未核權利」不顯示為正常 |
| ⑦ | 「我的」含候選池、提醒、綜合決策、稽核入口 | 方向〔客戶〕；版位〔工程〕 | 通知設定與稽核入口落點的**內容**仍受通知 Gate／GOV-B3-D8 約束；稽核面預設收合（DEC-130 (b)） |
| — | 延續：五頁名稱（市場／標的／持有／我的／資料與設定）、8＋4 格線（僅適用有主圖與側重點的版面，其他頁不強造空欄；R7 §2）、頁首資料日期／狀態／帳號、各頁必要健康入口 | 〔客戶〕不重問 | 頁名顯示字落地若需改 `shared/ui2_contract/pages.py` 與其守衛，屬 `src/ui2/shell/**` 以外的寫入，須 AI2 另核寫入範圍 |

細部欄寬、字數、圖示／選中樣式、切換位置、版位由工程依上述方向細化；V2（手機五格排版）與 V10（1280 欄比例）維持〔工程〕內部自決，於實作 PR 揭露實際值；**不得把工程細值冒為客戶逐字核准**。
