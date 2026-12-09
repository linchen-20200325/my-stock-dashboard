# New UI2 市場頁 L2 缺口 M11／M12（VIX＋參考線、Macro mini charts）文字線框草稿（390／1440）— 2026-12-05

> **收口版（STK-1319-CLOSE）｜Q1–Q5 已有 GPT 答覆、Q6 局部 HOLD｜不是施工授權｜docs-only｜問題 ID：STK-MKT-L2-CHARTS-WF**
>
> - **收口說明（2026-12-05）**：本檔原為待裁示草稿；GPT 產品總管已就 Q1–Q5 作答（**來源 #1199 c7433773302**），客戶自主邊界見 **c7431817051**。答覆逐項寫入 **§5.1**；§0／§3／§4 中與答覆衝突之處已就地改為「已依答覆」並保留原文脈絡。**Q6 資料取得／保存／顯示權利、PIT、producer／cron、接線 Gate 仍未解 → 局部 HOLD，不寫成已核准取數。** 答覆**不是**具名本人線框批准、**不是**施工授權；字樣／版面仍走原適用驗收與非作者 QA／CI／merge Gate。
> - **基準**：本檔最初撰寫時 `origin/main` `c5c7039a`；收口時已併入 `origin/main` `91fb8e0b`（merge，未 rebase）。**§1／§7 的資料現況為最初撰寫時（量測日 2026-12-05）的歷史快照，只於 §7 末「收口差額」更新有效差額**（#1317／#1318／#1324／#1323 已合併）；§1 資料表未重新盤點。量測日 **2026-12-05**（沙箱時鐘；本機 `data_cache` 最新資料日 2026-11-09）。
> - **範圍**：只畫 `FINAL_UI_CAPABILITY_MAP_2026-11-02.md` 的 **M11**（Volatility 圖：VIX＋正式參考線）與 **M12**（Macro mini charts：PMI、M1B/M2、CPI…）在 New UI2 市場頁的**文字線框**，並比較落點與第一切片。**不接資料、不改程式、不新增來源／API／cron、不改任何門檻值或公式。**
> - **證據標籤**：**FACT**＝本次讀檔／讀碼／執行確認；**INFERENCE**＝由 FACT 推得、未實測；**NOT VERIFIED**＝未驗，不得當前提；**RECOMMENDATION**＝AI 推薦，**非裁示**。引用只寫「檔::符號」，不寫行號。
> - ⚠️ **本線框不是經驗證畫面。** 沒有真機／Cloud／瀏覽器視覺驗收（NOT VERIFIED）。ASCII 內除「引自既有 SSOT 的 VIX 參考線數值（22／30；Q2 已答採用，見 §5.1）」；PMI 的 50／46 為既有 `DangerSpec("ism_pmi")` 數值，**Q5 已答：是否確切適用台灣 PMI 口徑未證，未證不畫**（本檔 W1 示意不畫該兩線）外，其餘數值皆為佔位符〈…〉，**不是資料**；折線形狀只是版面佔位，不代表任何走勢；欄寬以語意為準，不代表像素（CJK 全形字寬在框線內可能輕微錯位，非設計差異）。
> - **零假資料承諾**：本檔任何一張圖在目前資料狀態下**都不得畫任何線或點**（見 §1 結論）。W0 版位只是誠實空槽，W1 版位只是「資料與權利到位後」的外觀示意。
> - **單組聲明**：資料事實（§1）來自**兩組獨立唯讀盤點**，各組單獨產出，**未經第二組複驗**；權利欄為**二手轉述**（來源：DEC-184 矩陣、`data_cache/NOTICE.md`、派工訊息），本文未重讀上游條款（沙箱無外網）。本文**尚未經非作者獨立 QA、尚未跑遠端 CI**（`CLAUDE.md` §-2 規則 6）；全稱句只能當待驗事項。
> - **效力順序（衝突時）**：客戶原文（含 DEC-128／DEC-131／DEC-157 所載）＞ `NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`（AI 整理文件）＞ 本文。與 Active Contract 衝突處一律列「上報點」，**不自行折衷**。
> - **格式承接**：沿用 `NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md`、`NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` 的標題層級、狀態列與標記慣例；**不取代**前者（市場資金與籌碼區塊另有位置裁示，見 §2.1）。

---

## 0. 一頁摘要（給非工程讀者）

**要補的是什麼**：市場頁（📊）目前只有「台股日 K」一張真圖。能力地圖（M11／M12）還缺兩類圖：**VIX 恐慌指數圖（附兩條正式參考線）**，以及**總經小圖（台灣 PMI、M1B/M2、CPI…）**。

**先講三個現況事實（FACT，單組盤點）**
1. 13 條候選序列裡，**沒有任何一條同時具備「真資料＋使用權利＋新鮮」**。所以 M11／M12 現況**只能畫成「⬜ 資料未取得／尚未提供」的誠實空槽，不得畫任何線或點**。
2. **最近的一張是台灣 PMI**：資料已在 repo、資料月 2026-10 在發布週期內，但**前置仍有四項，缺一不可**：(a) 政府資料集 6100 的取得權利 HOLD（`data_cache/NOTICE.md` 寫「取得合法性：NV」）；(b) `macro_last_good/tw_pmi.json` 為 `is_proxy: true` 代理值，須明示；(c) `data_cache/metadata.json` 的 `tw_pmi` 為 `fetch_outcome=UNDETERMINED`（parser 略過列數無從核對；DEC-155：UNDETERMINED ≠ success）；(d) `tw_pmi` 未登記 `CACHE_DATASET_CADENCE`，程式目前一律判 Stale。
3. **VIX 是最遠的一張**：repo 沒有快取、唯一取數是舊版即時 Yahoo、「只用已完成收盤」規則未實作、Yahoo 權利未驗、新增排程客戶未授權。

**線框內含**：位置二選一（A 圖是可見內容／B 預設收合的「為什麼」折疊）、VIX 與 Macro mini 的 W0（現在能誠實畫的）與 W1（資料到位後）版位、各態該畫什麼、文案候選（全部待審）。

**AI 推薦（RECOMMENDATION，非裁示；收口後已被 GPT 答覆取代的部分見 §5.1）**：原推薦位置採 **A**、W0 版位不進程式、首張真圖＝台灣 PMI、VIX 第二。**GPT 答覆（c7433773302）**：Q1 採 A（既有核心卡後可見圖、無新 L2／L3 expander）；Q5 採 P 方向——**不做 W0 空殼，哪一張圖先通過全部資料／權利／新鮮度／接線 Gate 就先做**（PMI 若先具備先做 PMI，VIX 有合法 READY 可先行），不再固定「PMI 第一、VIX 第二」。原替代方案 Q／R 見 §4（歷史比較）。

**要客戶／GPT 回的**：原 §5 的 Q1～Q6。**收口後**：Q1–Q5 已有 GPT 答覆（§5.1）；**僅 Q6 局部 HOLD**。沉默不等於同意。

---

## 1. 資料事實表（13 序列；單組盤點、權利為二手；日期基準 2026-12-05）

**欄位說明**：「快取與最新資料日」＝repo 內 `data_cache/` 現況；「新鮮度」依 `shared/staleness.py` 日頻 7 日曆天規則推得（INFERENCE，未跑全部序列的判定函式）；「結論」＝**⬜**（只能空槽）、**可上**（資料與權利齊備才可畫）、**排除**（不建議畫）。

| # | 序列 | 快取與最新資料日 | 來源 | 權利（二手） | 新鮮度 | 參考線 SSOT | 結論 |
|---|---|---|---|---|---|---|---|
| 1 | TWII 加權指數 | `data_cache/twii_ohlcv.parquet`，末列 **2026-11-09**（FACT：本次讀檔）；已接 UI2 日 K | Yahoo `^TWII` | **ToS 未取得**（DEC-184 矩陣） | 距今 **26 天**，**Stale**（日頻 7 天） | 無（本檔不畫 TWII 新圖） | 不在 M11／M12 範圍；僅列為對照 |
| 2 | VIX | **無快取**；唯一取數＝舊 L1 `fetch_vix_block`（即時 yfinance `^VIX`，UI2 不得直接用） | Yahoo `^VIX` | Yahoo 權利 NV | 無資料可判 | `shared/macro_buckets.py::DangerSpec("vix")`＝黃 **22**／紅 **30**（`_VIX_YELLOW`／`_VIX_RED`，high_bad；對齊 `macro_core.MACRO_THRESHOLDS['VIX']`）；**另有不同數值的兩組，見 §2.4** | **⬜** |
| 3 | US10Y | 無快取 | FRED 或 Yahoo `^TNX`（多管線） | NV 或排除 | — | `DangerSpec("us10y")`（本文未逐值核對） | ⬜（不在本批圖範圍） |
| 4 | DXY | 無快取 | Yahoo；備援鏈**可能把 UUP 當 DXY** | NV 或排除 | — | `DangerSpec("dxy")` | ⬜（口徑疑義未解） |
| 5 | 殖利率利差（10Y-2Y／10Y-3M） | 無快取 | FRED 衍生 | NV 或排除 | — | **尚無正式定義** | ⬜ |
| 6 | HY OAS | 無快取 | FRED | NV 或排除 | — | **無水位門檻 SSOT** | ⬜ |
| 7 | 美國 PMI | 無快取 | FRED／DBnomics／ISM | NV 或排除 | — | 無獨立 SSOT（`DangerSpec("ism_pmi")` 是**台灣** PMI） | ⬜ |
| 8 | 美國核心 CPI | 無快取 | FRED（`CPILFESL`） | NV 或排除 | — | `DangerSpec("us_core_cpi")` 黃 3.5／紅 4.0（`_CPI_YELLOW`／`_CPI_RED`；本文未逐值核對） | ⬜ |
| 9 | 景氣對策燈號（併：台灣 CPI） | 無快取 | FinMind 衍生 | **FinMind 衍生→排除**（再散布禁止） | — | `DangerSpec("ndc_signal")` | **排除** |
| 10 | **台灣 PMI** | `data_cache/tw_pmi.parquet` 172 列，末列 **2026-10-01＝62.5**（FACT）；`fetched_at` 2026-11-02；`macro_last_good/tw_pmi.json` 另有 `is_proxy: true`（FACT，見 `data_cache/NOTICE.md`） | data.gov.tw 資料集 **6100** | **取得權利 HOLD**（國發會條款讀不到；來源：派工訊息）。⚠️ 與 `data_cache/NOTICE.md` 有出入，見 §7-①；顯名 NOTICE 已有（#1316） | 資料月 2026-10 在發布週期內（11 月資料約 12-09 起才算落後，INFERENCE）。**但程式目前一律判 Stale**：`tw_pmi` 未登記 `macro_cache_reader.CACHE_DATASET_CADENCE`（FACT：本次以 `compute_cache_staleness('tw_pmi', today=2026-12-05)` 實跑，`is_stale=True`、原因＝未登記）。⚠️ 另 `metadata.json` 的 `tw_pmi` `fetch_outcome=UNDETERMINED`（parser 略過列數無從核對；DEC-155：UNDETERMINED ≠ success）→ 「新鮮度在規則內」**只是推論，不是已驗證的新鮮** | `DangerSpec("ism_pmi")` 黃 **50**／紅 **46**（low_bad；有效範圍 30–70） | **⬜（6100 仍 HOLD→只能空槽）**；解除後為**可上** |
| 11 | M1B／M2 | `data_cache/finmind_m1m2.parquet`，末列 **2026-09-01**（資料月 2026-09；檔名沿用 finmind，實為央行 EF15M01） | CBC EF15M01 | 權利未證 | **Stale、已落後 1 期**（FACT：以 `compute_cache_staleness('finmind_m1m2', today=2026-12-05)` 實跑，末列 2026-09-01 距今 **95 天**、`periods_behind=1`；2026-10 資料依 27 天規則已該出）；`fetch_outcome=NO_NEW_DATA`（≠ 資料最新） | `DangerSpec("m1b_m2_gap")` 黃 1.0／紅 0.0 | **排除（建議）**：客戶已停用 M1B-M2、不重啟（見 §7-⑤）；GPT 另核准 M1B 首切片只顯「資料月與新鮮度、零數值」，排在 #1311 之後 |
| 12 | 外資買賣超 | `finmind_inst.parquet` 末列 2026-11-09 | FinMind 衍生 | **再散布禁止→排除** | 距今 26 天 Stale | `DangerSpec("foreign_net")` | **排除**（M11／M12 也不涉及） |
| 13 | 融資餘額 | `finmind_margin.parquet` 末列 2026-11-09 | FinMind 衍生 | **再散布禁止→排除** | 距今 26 天 Stale | `DangerSpec("margin")` | **排除** |

**共通缺口（FACT／單組）**：
- 所有快取**皆無 `published_at`**（缺 PIT）；`fetched_at` 只是上界，且是「列首次寫入」時間，不代表最後修改。
- `macro_state.json`／`risk_cap_state.json` 為 gitignore，UI2 獨立 session 位階恆未載入。
- 缺日是否為休市 NOT VERIFIED；本文不把缺日當休市、也不當漏抓。

**本表結論（單組，待覆核）**：
> **沒有任何序列同時具備「真資料＋權利＋新鮮」。M11 與 M12 現況只能是「⬜ 資料未取得」或「⬜ 尚未提供」；不得畫線、不得畫點、不得補值、不得用其他序列代替。**

---

## 2. 約束與兩個衝突（不自行折衷）

### 2.1 位置：兩個互斥讀法（上報點 U-1）

**現行市場頁渲染順序（FACT，`src/ui2/views/market.py::render`）**：標題 → L1 區塊（CTA／結論／狀態／Risk Cap／是否需要行動／下一步／今日主要風險）→ 台股日 K（`kbar_chart_html`；VM 無日 K 時為誠實空槽）→ 期間 radio（20／60）→ 今日變化（`delta_below_html`）→ 6 張核心卡（`MARKET_CARD_IDS`；`twii`／`vix`／`us10y`／`spread`／`dxy`／`pmi`，僅 `twii` 接線，其餘 `⬜ 尚未提供`）→ 大盤當日資料（opt-in，旗標關＝零輸出）→ OneBrain → 其餘 L1 區塊 → 頁尾接入狀態。

**衝突本身**：
- `NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §3.1「不應有」欄寫：**不得有** `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 三個 expander；同一格「應有」欄的順序卻寫（逐字節錄）「…`🤖 OneBrain Outlook`（§7；P2 已落位）→ Primary 台股主圖（+SPEC）→ 核心指標卡（台股、VIX、US10Y、利差、DXY、PMI／景氣；每卡值·短狀態·as_of·源）→ 國際 small multiples → **VIX＋既有門檻帶** → **Macro mini** → 圖 C Research 空槽」（FACT：本次讀檔；此處是對契約原文的引用，故保留「門檻帶」；使用者可見字樣仍不得用，見下）。其中 **OneBrain 前移到 Primary 之前的讀法已被 DEC-157 取代**（現行順序＝日 K 主圖 → 核心卡 → OneBrain）。**國際 small multiples 不在本批範圍，位置待定**（本檔不畫、不排）。
- `FINAL_UI_CAPABILITY_MAP` M11／M12 的「Final 建議落點」寫「**市 L2**」。但 Active Contract 檔頭與 DEC-128 已把「市 L2／L3」作為**頁內層**的落點標為 SUPERSEDED（落點改為「Human UI 精簡卡／圖」或「backend Evidence」）；`views/_page.py::SHOWN_FOLDS` 現為 4 項（`p4_target/conditions`、`p4_me/digest`、`p4_me/registry`、`p4_data/data_freshness_items`），**不含 market**（FACT）。
- **INFERENCE**：M11／M12 的「市 L2」標籤被 DEC-128「L2 標籤不外露」取代；能力不消失，只換落點。這是 INFERENCE，非客戶逐字。

**因此線框二選一**：

| | **位置 A：圖是可見內容（推薦）** | **位置 B：預設收合的「為什麼」折疊** |
|---|---|---|
| 讀法 | 圖本身就是 L1 可見內容，沿用 Contract 的順序，**不掛 L2 折疊、不動 `SHOWN_FOLDS`** | 做成預設收合的 L2 區塊，圖在展開後才看得到 |
| 與 Contract §3.1 | 一致（無新 expander） | **牴觸**「整頁 0 個 evidence expander」；須客戶**具名例外**（先例：DEC-209 對 🗂 的特定例外） |
| 連動改動（若選 B） | — | `SHOWN_FOLDS`；`tests/test_ui2_p3_evidence_preservation.py::EXPECTED_SHOWN_FOLDS`；`tests/test_ui2_market_wired_status.py`；`tests/test_ui2_digest_excerpt_parity.py`；`tests/test_ui2_data_freshness_items_w3p1.py`（其中斷言 `SHOWN_FOLDS == EXPECTED_SHOWN_FOLDS`） |
| 優點 | 圖不被藏；對手機使用者一眼可見；零渲染白名單改動 | 首屏後捲動較短；資料未備時不佔空間 |
| 缺點／風險 | 在資料未備期，空槽會佔手機捲動長度（見 §3.1） | 需客戶例外＋多測試連動；與 Chart-first 精神相反（圖被收合） |

**同頁既有的位置裁示（FACT）**：`NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md` 依客戶 Issue #1136 把「市場資金與籌碼」放在 **OneBrain 下方**。本檔收口後採 **A′**（圖區在 OneBrain 之後、`render_sections` 其餘區塊內；原位置 A〔6 卡後、OneBrain 前〕已撤回，見 §3.1 收口段），圖區與「市場資金與籌碼」的先後**未排**，須另核，兩者**不得佔同一位**。

**順序**：Contract 寫 cards → 國際 → VIX → Macro mini；DEC-157 規定 OneBrain 在 cards 之後。圖放在「cards 與 OneBrain 之間」或「OneBrain 之後」都不違反 `p2_onebrain_primary_slot_order`（單組判讀）。**〔收口更新〕**本檔原推薦前者（Chart-first、離相關核心卡最近）、後者列為替代；**AI2 裁定改採後者＝A′（OneBrain 之後）**，依據見 §3.1 收口段與 §5.1 Q1（原推薦文字保留作歷史脈絡，已被取代）。**國際 small multiples 不在本批範圍，位置待定**（本檔不畫、不排）。

### 2.2 「門檻」禁詞與 Copy

`tests/test_ui2_p1_human_text.py::ENGINEERING_VOCAB` 禁止使用者可見字樣出現（節錄）：「門檻」「Gate」「Stage」「契約」「接線」「canonical」「session」「parquet」「DEC-」「冷啟動」「FAKE·」「Preview」…（FACT）。
- **「門檻帶」不能當使用者可見字樣**，需另擬。本檔所有候選一律標「**Copy 待審**」（§3.6），**候選不是定案**。
- 既有缺值字樣（FACT，`shared/ui2_contract/text.py`，逐字）：`TEXT_MISSING_NOT_FETCHED`＝「⬜ 資料未取得」（應有輸入但這次沒拿到）、`TEXT_MISSING_NOT_READY`＝「⬜ 資料未備」（來源尚未發布、歷史不足、不適用）、`TEXT_NOT_PROVIDED`＝「⬜ 尚未提供」（未接線，Capability 軸）、`TEXT_ASOF_MISSING`＝「⬜ 資料日未提供」、Stale「⚠ 過期 N 天」（`TEXT_STALE_DAYS_FMT`）／「⚠ 可能已過期」、`TEXT_UNAVAILABLE`＝「🔴 來源目前不可用」（只給系統真錯誤）。
- 色彩分離（`CLAUDE.md` §1.A 第 4 點）：灰＝缺值類、琥珀＝Stale（照畫）、紅＝Unavailable（僅系統真錯誤）。**「還沒載入／還沒接」不得畫紅。**

### 2.3 圖的硬規則（Active Contract §4；FACT）

每圖一行 SPEC（來源｜資料日｜缺值不補）；⛔ 新增無正式語意的圖；⛔ 不同單位疊在同一座標；⛔ 雙軸；⛔ **新門檻**（參考線只引既有 SSOT）。

### 2.4 VIX 參考線：repo 內有三組不同數值（上報點 U-2）

| 組別 | 數值 | 出處（FACT：本次讀碼） | 實際用途 |
|---|---|---|---|
| 總經單燈／舊 UI 圖 | 黃 **22**／紅 **30** | `shared/macro_buckets.py::DangerSpec("vix")`（`_VIX_YELLOW`／`_VIX_RED`；對齊 `macro_core.MACRO_THRESHOLDS['VIX']`） | 舊 UI VIX 圖畫的是這組（`add_danger_hlines(fig,'vix')`，取近 60 筆日線，標題含現值與 MA20；派工訊息轉述，本文未重讀舊圖程式） |
| 風險上限／配置 | **20**／**25** | `shared/signal_thresholds.py::VIX_MEDIUM_RISK_THRESHOLD`＝20、`VIX_HIGH_RISK_THRESHOLD`＝25；`shared/allocation_decision.py` 引用 20 | 配置否決線等 |
| 股息站 | **20**／**25**／**30** | `shared/dividend_station_thresholds.py::VIX_LIGHT1／2／3` | 股息站燈號 |

**線框採用立場**：參考線必須是「圖要表達的那個語意」的既有 SSOT。M11 的語意是「VIX＋**既有**參考線」（能力地圖原文：VIX＋正式門檻帶），而舊 UI 圖與 `DangerSpec` 皆為 22／30，故**候選＝22／30**。但**哪一組才是「正式」是客戶／GPT 的裁示題，不由本文決定**（Q2）。任何一組都不得新增數值。VIX 值規則：`>100`、`≤0`、非有限值一律當缺值，不畫點。

### 2.5 手機 390×844 約束（單組量測值，沿用既有 viewport 存證）

- 斷點 640／768／769；`.block-container` 側距 14.4px；圖寬實量 **361.2px**（`docs/vnext/newui2_realfeed/viewport_measurements.json` 內有 361.2、14.4、`no_horizontal_scroll` 欄位，FACT；本批未重測）。
- `.ui2-grid`＝`repeat(auto-fit,minmax(150px,1fr))`（FACT：`src/ui2/shell/css.py`）→ 390 寬為 **2 欄**（每欄約 173px）。INFERENCE：mini 小卡的 SPEC 行在 173px 欄寬內會折成 3～4 行，故 W0／W1 mini 版位在手機建議**單欄堆疊**（Q4 子項）。
- 字級下限：chip .7rem、meta／圖例 .75rem、SVG 軸字 10px；明亮預設、暗色可選（R7 §2）；手機單欄堆疊、無水平捲動。
- 現行日 K 圖元件（FACT）：自刻 inline SVG `_kbar_svg`，`KBAR_PLOT_H=220`、左 y 軸 52px、無 plotly、無 JS；圖下 meta 行格式為 `資料日 <日期>｜<來源>｜缺值不補`（`kbar_meta_text`）。**註**：Active Contract §4 的 SPEC 範例是 `SPEC｜<頻率>｜<來源>｜資料日 <MM/DD>｜<缺值處理>`，與已落地的 meta 行**順序不同**；本檔沿用**已落地**的 meta 行格式（與派工格式一致），並把差異列為 Q3 子項。

---

## 3. 文字線框（手機 390 寬優先；Progressive Disclosure）

**約定**：`〈…〉`＝佔位符，**不是資料**。標 **◀ 新增** 的是本草稿提出的版位；「（既有）」為現行區塊，不動。

### 3.1 位置 A（推薦）：圖區位於 6 卡之後、大盤當日資料／OneBrain 之前

**手機 390（單欄由上而下；W0＝資料接線前的現況）**

```
┌────────────────────────────────┐
│ （既有）標題＋L1 首屏＋今日主要風險 │
│ （既有）台股日 K／空槽＋期間 20|60  │
│ （既有）今日變化                  │
│ （既有）六張核心卡（僅台股有值）    │
├────────────────────────────────┤
│ 波動與總經走勢                    │ ◀ 新增（區塊標題 Copy 待審）
│ ┌ VIX 恐慌指數 ──────────────┐ │ ◀ 3.2 VIX 版位（W0）
│ │ ⬜ 尚未提供                  │ │
│ │ 〈一句缺什麼〉                │ │
│ │ SPEC｜資料日 ⬜ 資料日未提供   │ │
│ │ ｜來源 〈—〉｜缺值不補         │ │
│ └──────────────────────────┘ │
│ ┌ 台灣 PMI ─────────────────┐ │ ◀ 3.3 Macro mini（W0）
│ │ ⬜ 尚未提供                  │ │
│ │ 〈一句缺什麼〉                │ │
│ │ SPEC｜…缺值不補              │ │
│ └──────────────────────────┘ │
│ ┌ 美國核心 CPI ──────────────┐ │
│ │ ⬜ 尚未提供 …                │ │
│ └──────────────────────────┘ │
├────────────────────────────────┤
│ （既有）大盤當日資料（opt-in）     │
│ （既有）🤖 OneBrain Outlook       │
│ （既有，另案）市場資金與籌碼        │
│ （既有）其餘 L1／頁尾接入狀態       │
└────────────────────────────────┘
```

**桌機 1440（≥769px）**：VIX 一張全寬圖卡；Macro mini 三張並排（`auto-fit` 三欄）。其餘區塊不動。

**註**：Contract 順序中的「國際 small multiples」**不在本批範圍，位置待定**；本檔位置 A 只排 VIX 與 Macro mini，日後插入國際 small multiples 不須改動本檔版位。

**替代位置 A′**：圖區放在 OneBrain 之後、「市場資金與籌碼」之前（或之後）。優點：不推遲 OneBrain 的捲動位置；缺點：離核心卡較遠，Chart-first 弱。選擇交 Q1。

**【收口：Q1 已答，確切插入點待核】**（來源 c7433773302 Q1）：方向採 **A（既有核心卡之後的可見圖，無新 L2／L3 expander）**；**不改五頁、原強制視覺順序、`SHOWN_FOLDS`、OneBrain 或「市場資金與籌碼」位置**；拒絕 B（新 fold 例外）。GPT 並要求「依 DEC-157 及核准視覺原件核確切插入點，若有尚未解除的具名本人線框批准則只保留該範圍，不能以本方向代批」。**本文只列原文，不自行裁定插入點（INFERENCE 標示如下）**：
- **DEC-157 原文（`docs/DECISIONS.md` DEC-157「新（本條）」）**：「…今日主要風險 → **台股日 K 主圖／誠實空槽 → 核心指標卡（TWII、VIX、US10Y、DXY、利差、PMI，VM 原狀）→ 🤖 OneBrain Outlook**（…）→ 其餘區塊」；並寫明「**本條只取代其中『OneBrain 的位置』**」。
- **Active Contract §3.1 原文（本檔 §2.1 已逐字節錄）**：「…`🤖 OneBrain Outlook` → Primary 台股主圖（+SPEC）→ 核心指標卡 → 國際 small multiples → **VIX＋既有門檻帶** → **Macro mini** → 圖 C Research 空槽」——即原順序中 **OneBrain 先於 VIX／Macro mini**。
- **AI2 裁定（2026-12-05，來源：AI2→C1 跨 session 訊息，**非 #1199 留言**；依 c7431817051 自主邊界、c7433773302 Q1「依 DEC-157 及核准視覺原件核確切插入點」；本文引碼／引原文核對如下）**：**採 A′——圖區放在 OneBrain 之後**（落在 `render_sections` 的「其餘區塊」範圍內）。
  - **依據 1（FACT：本次讀 `src/ui2/views/market.py::render`）**：現行實際順序＝日 K（`kbar_chart_html`／`primary_slot_html`）→ 期間切換 → 今日變化（`delta_below_html`）→ 核心卡（`render_cards`）→ 大盤當日資料（`render_official_market_day`）→ OneBrain → 其餘區塊（`render_sections`）。
  - **依據 2（引原文）**：Active Contract §3.1 原序中「VIX＋既有門檻帶 → Macro mini」本屬核心卡之後的其餘區塊；DEC-157 原文「**本條只取代其中『OneBrain 的位置』**」，只把 OneBrain 移到核心卡之後、其餘區塊之前。
  - **結果**：A′＝圖落在原契約 VIX／Macro mini 的槽位，**不推移 OneBrain 位置**，符合 GPT Q1「不改 OneBrain 位置」。本文最初的位置 A（6 卡後、OneBrain 前）**撤回**；§6「位置 A：`render_cards` 之後、`render_official_market_day` 之前」之插入點敘述同此更正。
  - **核准視覺原件對讀（O-1319-CLOSE 補核；FACT：本次讀 `docs/vnext/NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md`〔DEC-146，使用者 2026-11-07 核准五頁頂部導覽〕§2）**：該原件對 📊 市場頁只核准「頂部兩列導覽 → 各頁現有主要狀態／是否需要行動 → 下一步／主要 CTA → 必要資料日期、缺值及來源提示 → 既有首屏安全量測邊界 → Primary 圖／誠實空槽與 SPEC → **後續必要資訊**」（手機）與「既有頁面標題／主要 CTA、狀態…→ 既有圖表／合法資料與必要來源」（桌機），且明寫「核准位置與順序，**不核准固定像素高度**」。**它沒有列出 VIX、Macro mini 或 OneBrain 的位置，也沒有對圖區位置的具名約束。** A′（圖區在 OneBrain 之後的其餘區塊）落在其「後續必要資訊」範圍內、不動首屏與 Primary 圖／空槽，故**判定與原件一致、不衝突**（INFERENCE：原件對圖區位置沉默，故為「不衝突」而非「已被明文核准」）。另：`NEWUI2_MARKET_TWII_CHART_WIRING_VISUAL_SPEC_2026-11-09.md` 檔頭自稱「客戶核准視覺契約與接線契約前不得施工、全部為研究候選」，**不是核准視覺**，未作為約束；DEC-133 G-3 的舊順序已由 DEC-157 取代（見上）。**限制**：只讀了上述兩份原件與 DEC-157 引文，**未逐檔讀其他 `NEWUI2_*` 文件**；是否存在其他具名本人線框約束圖區位置，本文**無法排除**，若有須停手回報。（導覽部分已由 R7 §2 取代：桌機左導覽／手機上方五格）
  - **未解（INFERENCE，不影響上述）**：圖區在「其餘區塊」內相對「市場資金與籌碼」（OneBrain 下方，客戶 Issue #1136 指定）的先後，本文**不排**；實作前另核。
- 因此本節 §3.1 ASCII 的「圖區在 6 卡之後、OneBrain 之前」**僅為最初撰寫時的位置 A 示意，已被 A′ 取代，不是插入點**。圖區的區塊本身（VIX＋Macro mini）、W0 不進程式（§5.1 Q5）、無新 expander 三項不受影響。

**高度影響（INFERENCE，未量測；⚠️ 本段針對最初的位置 A，收口後採 A′ 即不推遲 OneBrain，見下方收口段）**：W0 的 3 張空槽，手機各約 5～6 行，合計約 +16～18 行、把 OneBrain 往下推。已有量測存證 `OneBrain 位置 1525～1602（手機）`（`viewport_measurements.json`，本批未重測）；若放 A，**必然推遲 OneBrain 與 `scroll_end_bottom`**，須實作後實測，且改 `src/ui2/**` 會使 viewport 存證過期（見 §6）。**這是 §4 推薦「W0 不進程式」的主要理由之一。**

### 3.2 VIX 圖位兩版

#### W0：資料接線前的誠實空槽（0 圖形）

```
┌ VIX 恐慌指數 ─────────────────┐
│ ⬜ 尚未提供                     │  ← Capability 軸字樣（灰）
│ 〈一句缺什麼〉                   │  ← 人話原因，見 §3.6（Copy 待審）
│ SPEC｜資料日 ⬜ 資料日未提供      │
│ ｜來源 〈—〉｜缺值不補            │
└───────────────────────────┘
```
- **0 圖形**：無軸、無格線、無參考線、無「示意折線」。參考線**不在 W0 畫**（沒有序列時單獨畫兩條水平線＝暗示有資料）。
- 為什麼是「尚未提供」而非「資料未取得」：目前是**沒接上**（Capability），不是「應該有、這次沒拿到」。若日後接上但當次取數失敗，才是 `⬜ 資料未取得`（灰）／`🔴 來源目前不可用`（紅，僅系統真錯誤）。

#### W1：資料接線後（折線＋兩條參考線＋現值＋資料日／來源）

```
┌ VIX 恐慌指數 ─────────────────────────────┐
│ 現值 〈NN.NN〉　〈資料日 YYYY-MM-DD〉          │
│ 單位：指數點｜日頻｜近〈60〉個交易日            │
│ ┌────────────────────────────────────────┐ │
│ │ 〈y 軸刻度〉│                              │ │
│ │ 〈30〉──────┼─ ─ ─ ─ ─ ─ ─ ─ ─ ─ 參考線 30 │ │ ◀ 中性參考線樣式（Q2：不以顏色表達警戒語意；線色待原視覺驗收）
│ │ 〈22〉──────┼─ ─ ─ ─ ─ ─ ─ ─ ─ ─ 參考線 22 │ │ ◀ 同上
│ │            │   ╱╲╱╲___╱╲__ …（單條折線） │ │
│ │ 〈起日〉                         〈迄日〉  │ │
│ └────────────────────────────────────────┘ │
│ ▮ VIX　┈ 參考線 22　┈ 參考線 30                │ ← 文字圖例＝中性參考線文字（Q2／Q3：不採「警戒／高度警戒」圖例）
│ 資料日〈YYYY-MM-DD〉｜〈來源〉｜缺值不補        │
└─────────────────────────────────────────┘
```
- 折線＋2 條水平參考線；**不畫 MA20、不畫成交量、不畫第二軸、不畫買賣訊號**（舊 UI 標題有 MA20；是否保留屬新語意，Q4 不納入第一版）。
- **窗長（已答：c7433773302 Q4）**：VIX 固定**近 60 筆已完成日線**；**不新增 20／60 切換**、不改既有台股 K 圖 20／60。（原：沿用舊圖 60 筆〔派工訊息轉述〕；是否加切換列 Q4。）
- **y 軸 domain（已答：Q4）**：**涵蓋兩條參考線**，不截斷造成誤導（即使近 60 日 VIX 都低於 22，兩線仍在圖內）。
- **缺值**：個別日缺資料＝**斷線**（不補、不內插）；VIX>100／≤0／非有限一律當缺值，不畫點。
- **現值與圖末點一致**；Stale 時（資料日距今>7 天）照畫，另加 `⚠ 過期 N 天`（琥珀）。
- 顏色建議（待審）：折線中性色；兩條參考線用 Warning／Danger 色調**＋文字標示**，不單靠顏色。**K 棒紅綠不得沿用**。

### 3.3 Macro mini 圖位（PMI／M1B-M2／CPI；W0 版）

每張小卡一個版位，W0 全部是 0 圖形。**以下是「畫不畫、畫什麼」的建議，不是三張都要做：**

```
手機 390（單欄堆疊）                        桌機 1440（三欄並排）
┌ 台灣 PMI ───────────────┐              ┌ 台灣 PMI ───┐┌ 美國核心 CPI ┐┌（保留）─┐
│ ⬜ 尚未提供               │              │ ⬜ 尚未提供   ││ ⬜ 尚未提供    ││        │
│ 〈一句缺什麼〉             │              │ 〈缺什麼〉     ││ 〈缺什麼〉      ││        │
│ SPEC｜…缺值不補           │              │ SPEC｜…       ││ SPEC｜…        ││        │
└─────────────────────────┘              └──────────────┘└──────────────┘└────────┘
┌ 美國核心 CPI ────────────┐
│ ⬜ 尚未提供               │
│ 〈一句缺什麼〉             │
└─────────────────────────┘
```

| 小卡 | W0 是否畫版位 | 缺什麼（寫給審閱者；使用者可見字樣另擬） | 理由 |
|---|---|---|---|
| **台灣 PMI** | **畫**（`⬜ 尚未提供`） | 資料已有，但前置未齊：**6100 取得權利 HOLD**（NOTICE 寫取得合法性 NV）、**代理值**（`is_proxy: true`）、**`fetch_outcome=UNDETERMINED`**（parser 略過列數無從核對）、**更新頻率未登錄**（`tw_pmi` 未進 `CACHE_DATASET_CADENCE`，目前一律判過期）。另：2026-11 資料依原定發布日（月後第 1 營業日，`MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]=1`）已逾數日，仍在緩衝內（INFERENCE） | 最近一張；`DangerSpec("ism_pmi")` 黃 50／紅 46 為既有 SSOT |
| **美國核心 CPI** | **畫**（`⬜ 尚未提供`） | 無快取；來源 FRED，權利 NV；且 PIT 風險（FRED CPI 須用 `release_date`，現無） | 保留版位以維持 M12 的「CPI」能力不消失；**不是要立刻做** |
| **M1B／M2** | **不畫（建議）** | 客戶已停用 M1B-M2、不重啟（轉述）；GPT 另核准 M1B 首切片只顯資料月與新鮮度、零數值 | 若畫「⬜ 尚未提供」會暗示「之後會有」，與客戶停用決定相反；改走 M1B 首切片（零數值）另案 |
| **台灣 CPI／景氣燈號** | **不畫** | FinMind 衍生，再散布禁止 | 排除 |

**為什麼 M1B/M2 建議排除（說清楚）**：(1) 客戶已停用 M1B-M2 腿（`docs/PROJECT_STATE.md`：Risk Cap 規則 `risk_cap.v2` 為停用後版本、M1B−M2 項已停用、不計分），重啟須客戶明示；(2) 它的 `DangerSpec("m1b_m2_gap")` 黃 1.0／紅 0.0 是為已停用的計分腿服務，畫成圖會讓讀者以為仍在參考；(3) 資料取得權利未證。
**為什麼台灣 CPI 排除**：只有 FinMind 衍生路徑，再散布禁止（單組、二手）。

**W1（資料到位後）的外觀**（以台灣 PMI 為例，月頻）：

```
┌ 台灣 PMI ──────────────────────────┐
│ 現值 〈NN.N〉　資料月〈YYYY-MM〉        │
│ 月頻｜近〈24〉個月                      │
│ ┌──────────────────────────────────┐ │
│ │ 〈參考線：口徑未證前不畫（Q5）〉      │ │ ◀ 50／46 為既有 DangerSpec("ism_pmi")，是否確切適用台灣 PMI 口徑未證；未證不畫、不加「榮枯線」等新字樣
│ │       ╱╲╱╲___╱─●（末點）           │ │
│ │ 〈起月〉                  〈迄月〉    │ │
│ └──────────────────────────────────┘ │
│ 資料月〈YYYY-MM〉｜〈來源〉｜缺值不補     │
│ 〈代理值時顯示：代理值，僅供參考（Copy 待審）〉│
└───────────────────────────────────┘
```
- 發布時點（INFERENCE）：PMI 下一期（2026-11）原定發布日（月後第 1 營業日）已逾約 3～4 天，仍在緩衝內（約 12-09 起才判落後）；故 W1 上線時最新月可能仍是 2026-10，**不得補 2026-11**。
- 月頻只畫已發布月；**未發布月不補、不延伸**。PMI 有效範圍 30–70，範圍外當缺值。
- **`is_proxy: true`**（FACT：`data_cache/NOTICE.md` 與 `PROJECT_STATE.md`）：現行 PMI 為代理值，只顯示、不計分；DEC-155 的限制（代理值不得為正式訊號，來源：`DATA_FRESHNESS` 線框 §1.2，二手）使 W1 **必須明示「代理值」**，否則會被讀成正式官方值（見 §7-②）。

### 3.4 態表（每圖共通）

| 態 | 觸發 | 該畫什麼 | **不畫什麼** |
|---|---|---|---|
| **OK** | 有序列、資料日在規則內 | 折線＋參考線＋現值＋meta 行 | 補值、示意線 |
| **Stale（琥珀）** | 有序列、資料日超過規則 | **照畫**（資料是真歷史）＋`⚠ 過期 N 天`（無法算天數＝`⚠ 可能已過期`） | 把它當 fresh；改成灰；隱藏圖 |
| **Missing（灰）** | 應有序列這次沒拿到／來源尚未發布／歷史不足 | 標題＋`⬜ 資料未取得`／`⬜ 資料未備`＋一句人話原因＋meta 行；**0 圖形** | 折線、點、軸、參考線、0 值 |
| **NotEvaluated（灰）** | 規則尚未執行 | `⬜ 尚未評估`／`⬜ 尚未載入`＋meta 行；0 圖形 | 把未評估畫成安全 |
| **尚未提供（灰，Capability 軸）** | 該圖未接線（**目前 M11／M12 全部是這態**） | 標題＋`⬜ 尚未提供`＋一句缺什麼＋一行 SPEC；0 圖形 | 把它畫紅；冒充五態 |
| **Unavailable（紅，**僅**系統真錯誤）** | 來源讀取出錯 | `🔴 來源目前不可用`＋一句脫敏原因；0 圖形 | 例外型別名、traceback、原因碼；把「還沒接」畫成紅 |
| **部分缺值** | 序列中間有缺日 | 缺日**斷線**＋圖下附「缺〈n〉日」（Copy 待審） | 內插、前值填補 |

### 3.5 每圖 meta 行格式

沿用已落地的 `kbar_meta_text`：

```
資料日 <YYYY-MM-DD>｜<來源>｜缺值不補            ← 日頻
資料月 <YYYY-MM>｜<來源>｜缺值不補                ← 月頻（候選；月頻是否用「資料月」字樣為 Copy 待審）
⬜ 資料日未提供｜<來源，缺→省略>｜缺值不補          ← 缺 as_of
```
- 資料日只取該圖的 `FreshnessInfo.as_of`（⛔ 手寫日期、⛔ 用現在時間頂替）；缺 as_of 顯示 `⬜ 資料日未提供`。
- 來源字樣：官方資料須依顯名要求（`shared/ui2_contract/official_market_day.py::SOURCE_CREDIT_FMT` 為格式先例；PMI 另有 `data_cache/NOTICE.md`）。**VIX／Yahoo 無顯名文件（NV）**，因此 W1 的 VIX 來源字樣在權利釐清前**不得定稿**。

### 3.6 Copy 候選清單（已避開 `ENGINEERING_VOCAB`；**收口：Copy 方向已獲核准，來源 c7433773302 Q2／Q3**）

> **核准範圍（逐字摘 Q3）**：「核准§3.6候選標題、單位、缺日提示、資料來源／使用條件確認中、月頻資料月等**普通Copy方向**；代理值僅如實標示，不能當真官方序列或以標示代替原權利。圖例沿中性參考線文字，不採警戒圖例。」**「字樣／版面仍走原適用驗收」**——本表是方向核准，**不是逐字終稿**；`ENGINEERING_VOCAB` 自動掃描、非作者 QA 仍適用。本表**不新增**任何門檻或新文案定義（下列「已不採用」列即為依答覆移除者）。

| 位置 | 候選文字 | 狀態（來源） |
|---|---|---|
| 區塊標題 | 「波動與總經走勢」 | 方向核准（Q3：標題） |
| VIX 標題／副標 | 「VIX 恐慌指數」／「單位：指數點」 | 方向核准（Q3：標題、單位） |
| 參考線名（取代「門檻帶」） | 「參考線 22」「參考線 30」 | **採用**（Q2：顯示「參考線 22」「參考線 30」，**不**額外標「警戒／高度警戒」或暗示下單） |
| ~~參考線名替代~~ | ~~「警戒線 22」「高度警戒線 30」~~ | **已不採用**（Q2 明示不標警戒／高度警戒；原文保留作歷史） |
| 圖例 | 「┈ 參考線 22　┈ 參考線 30」（中性參考線文字） | **採用**（Q3：圖例沿中性參考線文字） |
| ~~圖例原候選~~ | ~~「┈ 22（警戒）　┈ 30（高度警戒）」~~ | **已不採用**（Q3：不採警戒圖例；原文保留） |
| W0 缺什麼（VIX） | 「資料來源與使用條件確認中，暫不顯示」 | 方向核准（Q3：資料來源／使用條件確認中）；**W0 不進程式（Q5）**，此列僅供日後空態用字參考 |
| W0 缺什麼（PMI） | 「資料使用條件確認中，暫不顯示」 | 同上 |
| W0 缺什麼（CPI） | 「資料來源確認中，暫不顯示」 | 同上 |
| 缺日提示 | 「缺〈n〉日，未補值」 | 方向核准（Q3：缺日提示）；不補缺日（Q4） |
| PMI 代理值 | 「代理值，僅供參考」 | 方向核准（Q3：**代理值僅如實標示，不能當真官方序列或以標示代替原權利**）；是否顯示取決於資料是否為代理值（現況：是；工程欄位名不上畫面） |
| 月頻 meta | 「資料月 YYYY-MM」 | 方向核准（Q3：月頻資料月） |

**meta 行（Q3）**：須滿足 Active Contract §4 正式最小集——**頻率、實際來源、資料日／月、缺值不補**。可沿已落地格式（`資料日 <日期>｜<來源>｜缺值不補`，見 §3.5／§2.5），但**不得手寫值、不得漏必備欄**；缺 `as_of` 照原空態（`⬜ 資料日未提供`）。⚠️ 已落地 meta 行**本身不含「頻率」欄**（FACT：`src/ui2/components/html.py::kbar_meta_text` 只組「資料日｜來源｜缺值不補」；見 §2.5 註）。**AI2 裁定（跨 session 訊息，非 #1199 留言）**：新圖的 meta 行**必須含 Q3 最小集四欄（頻率、實際來源、資料日／月、缺值不補）**；**已落地格式缺頻率欄，新圖施工時補齊；既有卡是否補頻率另案**；本批不改程式。

---

## 4. AI 推薦方案＋理由＋最小第一切片（RECOMMENDATION，**非裁示**）

> **收口註記（Q5，c7433773302）**：GPT 採 **P 方向**——**不做 W0 空殼施工；哪一張圖先通過全部資料／權利／新鮮度／接線 Gate 就先做**（PMI 若先具備先做 PMI，VIX 有合法 READY 可先行）。下列「方案 P：首張＝PMI、VIX 第二」中的**固定先後順序已被答覆放寬**（保留原文作比較）；方案 Q（VIX 為第一張）不再是被排除的替代方案，而是「VIX 若先通過全部 Gate 即可先行」的情形；**方案 R（W0 空槽先進程式）依 Q5 不採**。本節其餘內容（事實基礎、前置、風險）為歷史比較，不是已核准取數。

**事實基礎**：VIX 三項前置（快取／權利／收盤規則）**全缺**；台灣 PMI 是**最近**的一張（資料已在、資料月在發布週期內），但前置仍有四項：6100 取得權利 HOLD（NOTICE 寫取得合法性 NV）、`is_proxy: true` 代理值、`fetch_outcome=UNDETERMINED`（DEC-155：UNDETERMINED ≠ success）、`tw_pmi` 未登記 cadence（程式目前一律判 Stale）。

### 方案 P（推薦）：「本批只定版面；首張真圖＝台灣 PMI（6100 解除後）；VIX 第二」

| 項目 | 內容 |
|---|---|
| 做什麼 | 本批只拍板線框（位置 A、版位、態表、Copy）。**W0 版位不進程式**。待 6100 取得權利解除、PMI cadence 登錄後，**第一張真圖＝台灣 PMI（W1）**；VIX 待來源落地與權利後作第二張 |
| 優點 | (1) 不產生「全是 ⬜ 空殼」的畫面，避免推遲 OneBrain／加長手機捲動卻沒資訊；(2) 第一張真圖的資料已在 repo，工程最短；(3) 參考線 SSOT（`DangerSpec("ism_pmi")` 50／46）已存在、不新增數值——**〔Q5 已取代〕但該 50／46 是否確切適用台灣 PMI 口徑未證，未證不畫**，故此項不得作為「可直接畫兩條線」的依據；(4) 先定版面讓後續每張圖都是「套 VM＋接資料」的小批 |
| 缺點 | (1) 6100 解除時點不可控，可能長期無真圖；(2) 本批客戶看不到任何新畫面；(3) PMI 是月頻、更新慢，視覺價值低於 VIX（INFERENCE） |
| 風險 | PMI 為**代理值**（`is_proxy`）→ 必須明示，否則被讀成官方值；`tw_pmi` 未登記 cadence → 上線前若漏登錄會一律顯示 Stale；6100 的**取得權利與顯名範圍**仍待確認（見 §7-①） |
| 前置 | 6100 權利解除（客戶／G）；`CACHE_DATASET_CADENCE` 登錄 `tw_pmi`（`MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]=1` 已存在；登錄方式屬另案，INFERENCE）；新薄服務＋ `real_feed` G2F 白名單＋ `WIRED_PATHS`；新 L0 圖 VM 型別 |

### 替代方案 Q：「VIX 為第一張」

| 項目 | 內容 |
|---|---|
| 做什麼 | 先做 VIX（W0→W1），因其視覺價值與既有參考線（22／30）最明確 |
| 優點 | 使用者最想看的風險圖；舊 UI 已有 22／30 對照可驗 |
| 缺點 | **前置全缺**，是 13 條裡最難的一張（下列四項缺一不可） |
| 風險 | Yahoo 權利 NV；`^VIX` 當日 bar 尚在形成中，若未實作「只用已完成收盤」會把未完成值當收盤（`VN1-PG-VIX-ASOF` 未實作；`drop_in_progress_bar` 目前未套用於 `fetch_vix_block`，來源：`ISSUE1110_DATA_AVAILABILITY_MATRIX_2026-11-10.md`，二手） |
| 前置（缺一不可） | (a) **權利**：客戶／G 對 Yahoo `^VIX` 的使用條件裁示；(b) **快取**：新增 VIX 落地（新 cron／producer，**客戶未授權**，決策題 D5）；(c) **收盤規則**：實作 `VN1-PG-VIX-ASOF`（只用已完成收盤）；(d) **參考線**：Q2 裁示 22／30 或其他；(e) 新薄服務＋G2F 白名單＋`WIRED_PATHS`＋新 L0 VM |

### 方案 R：「W0 空槽先進程式」

| 項目 | 內容 |
|---|---|
| 做什麼 | 先把 3 張 `⬜ 尚未提供` 空槽進程式，之後逐張補真資料 |
| 優點 | 版位與測試先到位；後續只換 VM 內容 |
| 缺點 | 現況畫面全是灰色空殼，手機捲動變長、OneBrain 被推遲；改 `src/ui2/**` 使 4 份 viewport 存證過期須重量測；客戶得到的只是「很多個尚未提供」 |
| 風險 | 空殼長期存在，違反「不為漂亮新增沒有正式語意的圖」的精神；空槽被讀成「系統壞了」 |
| 結論 | **不推薦**；除非客戶明確要求先看到版位 |

**最小第一切片（若採 P）**：6100 解除＋cadence 登錄後的**台灣 PMI 一張 W1 小圖**（月頻、≤24 點、現值、資料月、來源顯名、代理值標示；**參考線：口徑未證前不畫（Q5）**——原稿「兩條參考線 50／46」已被 Q5 取代，不得依其施工）。**不含** VIX、不含其他 mini、不含互動控制項。

---

## 5. 待裁示清單（唯一問題 ID 表）

| ID | 待裁示 | 選項 | AI 推薦（非裁示） | 解鎖者 |
|---|---|---|---|---|
| **Q1** | 位置：A（圖是可見內容、不動 `SHOWN_FOLDS`）／B（預設收合「為什麼」折疊，需客戶具名例外）；A 的圖區放 6 卡後或 OneBrain 後（A′） | A／A′／B | **A**（6 卡與 OneBrain 之間） | **客戶**（B 需例外）；總管 AI2 先出 A／B 衝突說明 |
| **Q2** | VIX 參考線採 22／30（`DangerSpec("vix")`＝舊 UI 圖）、20／25（`signal_thresholds`）或其他；是否外露「警戒」字樣 | 22／30／20-25／其他 | **22／30**（與舊圖、`DangerSpec` 一致；M11 原文「既有」參考線） | **GPT／客戶**（口徑） |
| **Q3** | Copy（§3.6 全部候選）；SPEC 行用已落地 meta 格式或 Contract §4 格式 | 採候選／自訂；meta／SPEC 格式 | 採候選；**沿用已落地 meta 行** | **GPT／客戶** |
| **Q4** | 窗長與切換控制：VIX 60 筆 vs 20／60 切換；y 軸 domain 恆含兩條參考線；mini 手機單欄 vs 2 欄；PMI 近 24 月；是否保留 MA20 | 見左 | VIX 先**固定 60 筆、不加切換**；domain 恆含參考線；mini 手機**單欄**；PMI 24 月；**不含 MA20** | **客戶／GPT**；總管 AI2 彙整 |
| **Q5** | 第一切片選 PMI 或 VIX | P（PMI）／Q（VIX）／R（W0 先進） | **P（PMI；6100 解除後），VIX 第二** | **客戶** |
| **Q6** | 資料來源權利與 producer 授權：Yahoo `^VIX`／FRED／data.gov.tw 6100（取得權利）；新 VIX 落地 cron 是否授權（D5）；PMI cadence 登錄是否納入下一批 | 逐項 | 6100 先；VIX 與 FRED 後；cron 不授權直到權利釐清 | **客戶＋G**（權利）；**客戶**（cron） |

⚠️ **沉默不等於同意**；Q1～Q6 任何一項未裁示，對應內容維持 HOLD，**不得因本草稿存在而施工**。

### 5.1 收口：Q1–Q6 答覆紀錄（2026-12-05；**每項標來源留言 ID，答覆文字為摘錄，不重寫語意**）

來源：**GPT 產品總管 #1199 c7433773302**（Q1–Q5 答覆、Q6 局部 HOLD）；自主邊界 **c7431817051**（AI2 可自主處理原核准布局內的可逆文字／窗長／切片優先序；新布局例外、金融參考線口徑、資料權利／producer 與具名保留仍逐項原 Gate）。**答覆不放寬任何具名本人線框／資料／金融語意／正式施工 Gate，不是線框批准、不是取數批准、不是施工授權。**

| ID | 答覆（摘自 c7433773302） | 對本線框的落實 | 狀態 |
|---|---|---|---|
| **Q1** | 方向採 **A**：既有核心卡後可見圖、**無新 L2／L3 expander**；不改五頁、原強制視覺順序、`SHOWN_FOLDS`、OneBrain 或市場資金籌碼位置；拒絕 B（新 fold 例外）。依 DEC-157 及核准視覺原件核確切插入點，若有尚未解除的具名本人線框批准則只保留該範圍，不能以本方向代批 | §3.1 末「收口」段：引 DEC-157 與 Contract §3.1 原文；**插入點經 AI2 裁定採 A′（OneBrain 之後）**，依據為 `market.py::render` 實際順序＋DEC-157「只取代 OneBrain 的位置」；位置 B 與其連動改動（§2.1、§6）**不採** | **已答（方向）；插入點＝A′（AI2 裁定，非 GPT／客戶逐字）** |
| **Q2** | VIX 參考線採既有 SSOT `DangerSpec(vix)` **22／30**，僅圖示既有參考線，不新增或改任何正式門檻、Risk Cap、System Action、配置或股息站 20／25 等各自規則；顯示「**參考線 22**」「**參考線 30**」，**不**額外標「警戒／高度警戒」或暗示下單。GPT 稱已直接核 main `shared/macro_buckets.py` 的 22／30，舊圖本輪未核實 | §3.2 W1 圖例與線名改為中性參考線；§2.4 三組數值**僅採第一組（22／30）**，另兩組（配置 20／25、股息站）**不畫、不引用**；§3.6 移除警戒字樣 | **已答** |
| **Q3** | 核准 §3.6 候選標題、單位、缺日提示、資料來源／使用條件確認中、月頻資料月等普通 Copy 方向；代理值僅如實標示；圖例沿中性參考線文字；meta 行須滿足 Active Contract §4 最小集（頻率、實際來源、資料日／月、缺值不補），可沿已落地格式，不手寫值或漏必備欄；缺 `as_of` 照原空態；字樣／版面仍走原適用驗收 | §3.6 表重寫（方向核准／採用／已不採用）；meta 行最小集見 §3.6 末段（含已落地格式缺「頻率」欄的對讀） | **已答（Copy 方向）；字樣仍走原驗收** |
| **Q4** | VIX 固定近 60 筆已完成日線，不新增 20／60 切換、不改既有台股 K 圖 20／60；y 軸涵蓋兩條參考線不截斷；mini 手機單欄、PMI 近 24 月，不補缺日、不畫 MA20；原核准桌機及手機視覺不變；需新增跨域金融語意或原具名視覺例外另核 | §3.2 窗長與 y 軸、§3.3 手機單欄與 PMI 24 月、不畫 MA20（原文已如此）已與答覆一致 | **已答** |
| **Q5** | 採 **P 方向**，**不做 W0 空殼施工**；優先第一個已通過全部資料／權利／新鮮度及接線 Gate 的真圖，PMI 若先具備則先做 PMI，VIX 有合法 READY 可先行，不把 PMI HOLD 變成固定全線等待；PMI 50／46 等參考線需核是否原正式 SSOT 確切適用台灣該口徑，**未證不畫**；代理值、UNDETERMINED、cadence、真 CSV 及權利未證不得視為官方真圖 | §0、§4 改為「哪張先過 Gate 先做」；§3.3 W1 PMI 參考線改為「口徑未證前不畫」；W0 版位**不進程式**（空態字樣僅供參考） | **已答** |
| **Q6** | **不解除** Yahoo／FRED／6100 取得、保存、顯示權利、PIT、producer／cron 及原接線 Gate；NO-MAIL 仍有效；不用本裁示開排程、GET、改守衛或發布；台灣 PMI 專用休眠 #1317 已合併，不再依 #1319 舊快照當未完成；歷史快照只更新有效差額 | **局部 HOLD**：資料取得／保存／顯示權利、PIT、producer／cron、接線 Gate **未解**；本文**不寫成已核准取數**，§1 表的「權利（二手）」欄維持 NV／HOLD 原樣；§7 末「收口差額」只更新已合併事實 | **局部 HOLD（未解）** |

**沒有被這批答覆放行的事（避免誤讀）**：(1) 任何圖都**不得**因本檔存在而進程式；(2) 任何序列的取得／保存／顯示權利、PIT、producer／cron 皆未放行（Q6）；(3) PMI 50／46 參考線在口徑未證前**不畫**；(4) 「哪張圖先做」由**先通過全部 Gate 者**決定，本文**不預設** PMI 或 VIX 為第一張。

---

## 6. 實作影響（只列不施工）

**若日後授權，預期會碰到（INFERENCE，單組，未實跑任何測試）**

| 面向 | 項目 |
|---|---|
| 檔案 | `shared/ui2_contract/models.py`：新增 L0 圖 VM 型別（仿 `KbarChartVM`：`field`＋序列點＋參考線＋`notes`）；`src/ui2/components/html.py`：新 SVG 元件（仿 `_kbar_svg`／`kbar_chart_html`，**折線＋水平參考線**；無 plotly、無 JS）；`src/ui2/views/market.py::render`：插入點（**收口後採 A′：OneBrain 之後、`render_sections` 的其餘區塊內**，見 §3.1 收口段；原寫「位置 A：`render_cards` 之後、`render_official_market_day` 之前」已撤回）；`src/services/ui2/` 新薄服務 ＋ `real_feed.py` ＋ `real_canonical.py` |
| 取數邊界 | L3 讀取走**新薄服務**（只讀 git 追蹤快取，零網路）；`real_feed` 由 G2F 精確白名單控管（`tests/test_ui2_guards.py::G2F_IMPORT_ALLOWLIST`）；`tests/test_ui2_real_feed.py::WIRED_PATHS` 精確新增；**UI2 不得 import `src.data`／`src/ui/`**（舊 `src/ui/render/{chart_plotter,ui_widgets,macro_ui_components.sparkline}` UI2 不可用，G4） |
| 守衛連動 | 位置 B 才需動 `SHOWN_FOLDS` ＋ `EXPECTED_SHOWN_FOLDS` ＋ `test_ui2_market_wired_status`／`test_ui2_digest_excerpt_parity`／`test_ui2_data_freshness_items_w3p1`；位置 A 不需。`test_ui2_p1_human_text.py` 的詞彙守衛對新文案**自動掃描**（候選須全數避開 `ENGINEERING_VOCAB`） |
| DEC-137 存證 | 改 `src/ui2/**` 任一檔會使 `measure_viewport.source_hash` 改變（`source_hash` 涵蓋 `src/ui2/**/*.py`＋`app_ui2.py`＋量測腳本；來源：`docs/DECISIONS.md` 內 DEC-137 相關條目）→ **4 份 viewport 存證**（realfeed／batch3b × Streamlit 1.59.2／1.56.0）須在真瀏覽器重量測；本沙箱無 Python Playwright，**能否重生 NOT VERIFIED** |
| 資料層前置 | PMI：6100 權利解除；`CACHE_DATASET_CADENCE` 登錄 `tw_pmi`；顯名（`data_cache/NOTICE.md`）納入 UI。VIX：新快取＋producer（客戶未授權）＋`VN1-PG-VIX-ASOF`＋權利。CPI：PIT（`release_date`）缺 |
| 驗收（若授權） | 390／1440 `no_horizontal_scroll`；`scroll_end_bottom` 與 `market_stress_reachable` 實測；Missing／Stale／Unavailable 三態 0 圖形斷言；負例：「缺值被補」「Stale 被畫灰」「尚未提供被畫紅」；真機／Cloud 如實標 NOT VERIFIED |

---

## 7. 限制與未驗證；與 main 讀到內容的出入（逐條）

**與派工訊息的出入（以 main 內容為準）**

1. **6100 權利**：派工訊息寫「6100 取得權利 HOLD（國發會條款讀不到）」。但 `data_cache/NOTICE.md`（#1316，已在 main）寫的是「官方頁載明授權條款＝政府資料開放授權條款－第 1 版」，且註明該段為**引自 #1199 c7417571485、G 單組讀頁、作者組未獨立查證**。兩者**不一定矛盾**（可能是「條款字樣已見、但取得與再散布範圍仍 HOLD」），但本文**無法裁定**；以「HOLD 為準」處理，並請 G 確認（Q6）。
2. **PMI 為代理值**：派工訊息未提。main 的 `data_cache/NOTICE.md` 與 `docs/PROJECT_STATE.md` 載明 `macro_last_good/tw_pmi.json` 的 `is_proxy: true`、6100 段回傳 `is_proxy=True`。本文因此在 §3.3 W1 加了「代理值」標示要求；派工訊息的「僅缺權利與 cadence」**低估**：另有代理值呈現與 `fetch_outcome=UNDETERMINED` 兩項（已於 §0、§1、§4 列入）。
3. **`#1317`**：派工訊息稱「#1317 有 parser 與 store、零 GET」。在最初撰寫時的 `origin/main` `c5c7039a` 的 `git log` 中**只見 #1316（PMI NOTICE）**，**沒有 #1317**；`src/`、`shared/`、`scripts/` 內也無 6100 專用 parser／store（只有 `macro_core.py`／`tw_macro.py` 等既有 data.gov.tw 6100 段）。**（歷史快照；收口時 #1317 已合併，見下方「收口差額」，不再以本條當未完成。）**
4. **`PROJECT_STATE.md`／`PMI` 現況**：派工訊息「資料月 2026-10 在規則內」＝FACT 可由 parquet 末列驗證；但 `compute_cache_staleness('tw_pmi')` 因未登記 cadence 一律回 Stale（FACT：本次實跑），且 `fetch_outcome=UNDETERMINED`，與「新鮮度在規則內」**並不同義**（只是推論，非已驗證新鮮）；須先登錄 cadence 並釐清 UNDETERMINED 才可信。另：審稿實測 `finmind_m1m2` 末列 2026-09-01 距今 95 天、`periods_behind=1`，**已落後 1 期、Stale**（初稿誤寫「在規則內」，已更正於 §1）。
5. **客戶停用 M1B-M2**：派工訊息「引 CURRENT 轉述」。`docs/PROJECT_STATE.md` 載明「M1B−M2 資金項已停用、不計分」（Risk Cap 規則 v2，DEC-049），但**我未找到客戶逐字原文**，沿用轉述。`docs/CURRENT.md` 於本 repo 內未找到對應檔（本次僅 grep `PROJECT_STATE.md`／`HANDOFF.md`）。
6. **13 序列**：派工訊息列了 13 條；本表第 9 列合併「景氣燈號＋台灣 CPI」以維持 13。
7. **市場頁其餘事實**（頁序、`KbarChartVM`、`_kbar_svg`、`SHOWN_FOLDS`、`ENGINEERING_VOCAB`、既有缺值字樣）本次讀碼均與派工訊息**一致**（FACT）；`SHOWN_FOLDS` 現為 **4 項**（含 DEC-209 的 🗂 例外），market 不在內，一致。
8. **「舊 UI VIX 圖畫 22／30、取近 60 筆」**：本文僅由 `DangerSpec` 與派工訊息轉述推得，**未重讀舊圖程式**（`add_danger_hlines`、MA20）；視為二手。

**未驗證／限制**
- 兩組盤點**各單組、未複驗**；權利欄全是二手；本文沙箱無外網，**未連任何上游**，未對外部真值對帳。
- 13 序列的新鮮度只對 TWII／PMI／M1B-M2／外資／融資有讀檔證據；其餘「無快取」是 `ls data_cache` 的結果（FACT），不是「來源不存在」。
- 所有高度、折行、對比、捲動影響皆 INFERENCE；**無任何真機／Cloud／瀏覽器驗收（NOT VERIFIED）**。
- 「M11／M12 的『市 L2』被 DEC-128 取代」是 INFERENCE。
- 缺日是否休市 NOT VERIFIED。
- 本檔只新增／修改這一個 docs 檔；未改 `src`／`tests`／workflow／資料；未連網。本文不是 QA PASS，也不是施工授權；收口版尚待非作者 QA、同 head CI 與既有 merge Gate。

**收口差額（STK-1319-CLOSE；只列有效差額，來源為本次 `gh api` 讀回與 `origin/main` `91fb8e0b` 讀檔，單組、未複驗）**

| 項 | 事實（FACT） | 對本檔的影響 |
|---|---|---|
| #1317 | 已合併，merge SHA `0923d45b7a9d0e8283f2b9432698b5227e2eac28`（2026-12-05）；標題「6100 PMI 官方快取 parser／store／producer／reader（無 HTTP）」；`src/services/` 現有 `official_pmi_cache_fact_service.py`、`official_pmi_cache_producer.py` | 上方 §7-3 與 §1 第 10 列「無 6100 專用 parser／store」為**歷史快照**；GPT（Q6）稱其為「台灣 PMI 專用休眠」，**本文未驗證其休眠／是否已有 consumer／是否已接線**；**6100 取得／保存／顯示權利仍 HOLD（Q6），不因其合併而解除** |
| #1318 | 已合併，`1c1db970b876d4868ea441678fed79c1cdd90613`；FMTQIK 官方快取新鮮度判定 | 屬 FMTQIK（市場日資料）新鮮度，**不是 VIX／PMI 圖的資料**；對本檔圖的 Gate 無直接解除作用（INFERENCE） |
| #1324 | 已合併，`5ed02f8336ddb53aa9d5cde98ab28ad87f04542a`；#1318 的 policy_detail／最後防線／偏移副本後續 | 同上 |
| #1323 | 已合併，`0cd1c8fcdd2eda391eec5d72c1bd8b212d1ecdf0`；#1317 的非阻擋建議（tests／docs） | 同上 |
| `tw_pmi` cadence | `origin/main` `91fb8e0b` 的 `src/data/macro/macro_cache_reader.py::CACHE_DATASET_CADENCE` 仍只有 `twii_ohlcv`／`finmind_inst`／`finmind_margin`／`finmind_m1m2` 四項，**沒有 `tw_pmi`**（FACT：本次讀檔） | §1 第 10 列「`tw_pmi` 未登記 cadence、程式判 Stale」**仍然成立**（本次未重跑 `compute_cache_staleness`） |
| 其餘 | §1 的資料日、權利（二手）、新鮮度**未重新盤點**（本批 docs-only、零網路） | 仍為 2026-12-05 最初撰寫時的歷史快照；不得當作收口時的新鮮度證據 |
