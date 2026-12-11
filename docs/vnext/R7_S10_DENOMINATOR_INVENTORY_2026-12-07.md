# R7 §10 獨立分母盤點（市場頁／標的頁）— 2026-12-07

> **草稿—待 D1 核、非生效規則。** 本檔是盤點證據（docs-only），**不是** SSOT、不是授權、不是法律意見、不是投資判斷、不是 CURRENT_TARGET 的修訂。
> 不改任何 code／測試／資料；不取數；不補未知值（未知一律寫 **NV**）；**不推定任何來源的權利已核**。
> 對應 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §3（獨立需求母集／分母）與 §10 第 1 條待查證項（「逐來源精確資料鍵、獨立分母清單／去重身份、歷史可得性、合法使用與發布節奏／休市／日期、來源門檻」）。
> 本檔**不**裁決：哪些項目該進分母、分母數字、門檻、完整度公式、`ok缺證據／no_row／分母0` 的 VM／Copy 映射。
> 遵守 R7 §3 與 DEC-124：缺值 ≠ 0（missing≠0）；分母 0／未定母集不得顯示比例、不得顯示 0/0 或 100%；不新增第六個資料語意態；四軸彼此不合成；不含投資建議。
> **單組產出，未經第二組獨立驗證**（舊 CLAUDE.md §-2 規則 6；現行見 `PROJECT_RULES.md` 第 37 節 37.3）。每個 FACT 附 `檔:行`，行號為 `origin/main` `add02313` 當日讀檔所得；**會漂移**，引用前請現場重讀。

---

## 0. 量測基準、範圍與方法

- **基準 HEAD**：`add02313e8615e613a69d41b256872fbc4778b01`（`origin/main`，2026-12-07）。
- **盤點對象 = 「現行程式碼實際會顯示」的資料項**（從 code 讀，不從文件抄）。兩套 UI 並存，**同一需求出現在兩套只計一次**，頁面欄標明出現處：
  - **NewUI2**：`app_ui2.py`（Preview 入口，非 `app.py` 預設；`app_ui2.py:1`）→ `src/ui2/views/*`（`market.py`／`target.py`）← `src/services/ui2/*`（`real_feed.py`→`real_canonical.py`→VM）。R7 的五頁目標即指此套。
  - **IA v2**：`app.py` 預設載入的 `src/ui/views/page_market.py`／`_market_blocks.py`（📊 市場）與 `page_target.py`／`_target_blocks.py`（🎯 標的），資料多來自 `session_state`（由「🚀 更新今日戰情」寫入，見 §0.2）。R2 清單稱其為 VW（`R2_COVERAGE_INVENTORY_2026-12-06.md` §1）。
- **未涵蓋（已知；不下「只有 N 處」封閉全稱句）**：
  1. 持有／我的／資料與設定三頁（不在本任務範圍）。
  2. IA v2 的 `src/ui/views/page_today.py`、`src/ui/views/page_find.py`、`src/ui/views/page_inspect.py` 內**未被市場頁／標的頁呼叫**的區塊。
  3. IA v2 標的頁各卡的**每一個子欄位**：本檔只到「該卡由哪個 loader 供給、dataclass 有哪些欄」層級，未逐一展開所有 facts 列（NV）。
  4. 各 fetcher 內部備援鏈逐源（PMI 7 源、融資 6 路…）：只到「鏈」層級，沿用 R2 §0 的同一限制。
  5. 線上實況（Streamlit Cloud、API 實際回應、Secrets 是否載入）：本環境不連網，一律 NV。
  6. parquet 內容：本環境未開啟任何 parquet（同 R2 §0 末條）；列數／最後資料日不在本檔斷言。
- **方法**：(a) 讀 R7 §3／§10；(b) 讀四軸 compute（`src/compute/health/four_axis_data_health.py`、`four_axis_status_payload.py`、`four_axis_denominator_universe.py`、`registry_calendar_map.py`、`shared/freshness_policy.py`）與 `DATA_REGISTRY`；(c) 從市場／標的頁的 view → VM／service → loader 逐層讀出「畫面上實際出現的資料項」；(d) 與 `R2_COVERAGE_INVENTORY_2026-12-06.md` 的 ID（A01…）對帳，**權利狀態與發布節奏只轉錄 R2／DPE3 既有記載，不新裁決**；(e) 本機純計算（無網路、無寫入）：以 `four_axis_data_health_service.build_denominator_universe` 實測 ① 候選母集總數（見 §3.3）。
- **§0.2 IA v2 的資料何時才有值（FACT）**：`load_macro_readout` 在 `upstream_requested(session)` 為 False 時連算都不算（`src/ui/views/page_today.py:1291`）；各 session key 由 `macro_refresh_service.refresh_macro_now` 的步驟寫入（`STEP_WRITES`，`src/services/macro_refresh_service.py:176-184`；`cl_data`／`li_latest` 等在 `src/compute/macro/macro_session_patch.py:68`）。故 IA v2 市場頁冷啟動**無值**，不是「有值但空」。

### 0.1 欄位與記號

| 欄 | 意義 |
|---|---|
| ID | `M`＝市場頁、`T`＝標的頁；僅供本檔引用，非 registry 序號。 |
| 頁面（UI） | 該項出現在哪個頁、哪套 UI（NewUI2／IA v2）。 |
| 類別 | **原始**＝需外部取得的獨立資料；**衍生**＝由另一項計算而得（不獨立進分母，待裁）；**自產**＝本專案本機狀態；**缺口**＝畫面有此需求、現無來源或定義；**後設**＝計數／文案等非資料項。 |
| 唯一識別 | 標的／面向／觀測窗／頻率／必要欄（R7 §3）。 |
| 現行來源 | `檔:行`。多來源只計一次：主來源在前，「alt:」後為替代來源。 |
| 資料日期欄 | 欄位名；沒有則寫「NV（…）」。 |
| 發布節奏 | 轉錄 R2／既有常數並註引用；未知寫 NV。 |
| 權利狀態 | **「已核 DEC-xxx」本檔無任何一列使用**（未發現可獨立支撐「已核可用」的記載）；其餘為「未核（原因）」或 NV。**不推定已核**。 |
| 四軸分母 | 本欄答「是否已在四軸取得分母」。**全表結論見 §3.3**：四軸 ① 的 `expected_count` 恆為 `None`（`src/compute/health/four_axis_denominator_universe.py:207`），故沒有任何一項「已取得分母數」。本欄另註 registry 候選序號與③日曆對照。 |
| FACT／INF | **F**＝repo 內可讀證據；**I**＝推論（寫明）；**T**＝轉錄 R2／DPE3 等既有文件，本組未重驗。 |

權利縮寫沿用 R2 §1：**FM-T**＝FinMind 條款 PARTIALLY VERIFIED（方案等級／商業與否 NV）；**TWSE-T**＝TWSE 使用條款現行頁有原文但「是否涵蓋各端點＝未判定」；**OGDL1**＝NOTICE 載明政府資料開放授權第1版（取得合法性 NV）；**DG-LIC**＝全站 HOLD、未解除。**DEC-231** 僅對證交所 OpenAPI 11672／11755 兩端點的「取得」直接授權，**不外推、不等於已核可用**。

---

## 1. 市場頁

> 「四軸分母」欄統一寫法：**否**＝無分母數（`expected_count=None`）；`#n`＝`DATA_REGISTRY`（`src/data/core/data_registry.py:68`；實測 76 筆、每筆 11 欄、無日曆欄、無權利欄）第 n 筆（0 起算）；「③日曆對照」僅 `^VIX` 一筆已登（`src/compute/health/registry_calendar_map.py:27`）。

| ID | 頁面（UI） | 類別 | 資料項 | 唯一識別 | 現行來源（檔:行） | 資料日期欄 | 發布節奏 | 權利狀態 | 四軸分母 | F/I |
|---|---|---|---|---|---|---|---|---|---|---|
| M01 | 市場（NewUI2 卡＋日 K 主圖；IA v2 圖 A＋X5「加權指數收盤」） | 原始 | 台股加權指數 日 K（最新收盤、OHLC、20／60 根；IA v2 為近 252 交易日收盤＋MA 參考線） | `^TWII`／指數 OHLC（收盤另獨立顯示）／窗＝1、20、60（NewUI2）、`TRADING_DAYS_PER_YEAR`（IA v2）／日／必要欄 date,open,high,low,close | 主：`src/services/ui2/real_feed.py:73`（卡）、`:99`（日 K）→`src/services/market_twii_view_service.py:121`→`src/data/macro/macro_cache_reader.py:338`（close）／`:394`（OHLC；同名 def 另見 `:441`）→`data_cache/twii_ohlcv.parquet`；IA v2 圖 A 同 service：`src/ui/views/_market_blocks.py:1183`、窗長 `:223`。alt：`mkt_info.index_price`（`src/ui/views/page_market.py:144`，由 `STEP_MARKET` 寫入 `macro_refresh_service.py:181`→`src/services/market_strategy.py:418`）；`cl_data['tw']` 的「台股加權指數」（`daily_checklist.py:65`）；官方 FMTQIK 的 `TAIEX`（見 M27）。 | NewUI2：`TwiiFact.as_of`（`src/services/ui2/real_canonical.py:129`）／`TwiiKbarFact.as_of`（`:203`）；IA v2：`view.as_of`、`mkt_info.index_as_of`（`page_market.py:146`） | R2:A01：日；cron UTC 09:00；Yahoo EOD 翌日 04:00 TW（T） | 未核（R2:A01 Yahoo 無條款原文；DG-LIC HOLD） | 否（#11；無③日曆對照：`registry_calendar_map.py` 明文不登 `^TWII`）。另為舊「八項新鮮度總覽」第 1 項（`src/services/ui2/data_page.py:46`，非四軸）。 | F（來源鏈／日期欄）；I（alt 之間是否同源 NV） |
| M02 | 市場（IA v2） | 衍生 | 加權指數衍生：MA5／MA60／MA120／MA200（＋ma200 說明、收盤是否低於 MA5）；乖離 BIAS20／60／240、MA240、乖離資料天數 | 衍生自 M01／窗 5、60、120、200；BIAS 20、60、240 | `page_market.py:144`（X5_FIELDS）；`mkt_info`←`market_strategy.py:418`；`bias_info`←`STEP_TRIO`（`macro_refresh_service.py:178`）；圖 A 參考線 `_market_blocks.py:623` | `mkt_info.index_as_of`、`bias_info.as_of`（`page_market.py:146,158`） | NV（衍生；沿用 M01） | 同 M01：未核 | 否（無獨立條目；I：上游為 #11） | F／I |
| M03 | 市場＋標的（NewUI2：市場目前狀態／位階說明／標的頁市場環境；IA v2：市場位階卡） | 自產 | 市場位階（規則仲裁結果與分支 id；`RegimeFact` 為**同一份**事實三處顯示） | 單值 regime＋light＋source 分支／無外部序列 | `src/services/ui2/real_feed.py:119`→`src/services/allocation_service.py:343`（`get_macro_regime(strict=True)`）；IA v2 `src/ui/views/page_today.py:2595`（同函式）；NewUI2 顯示處 `real_canonical.py:449`（`regime_spec`）、`:647`（標的頁） | **NV（契約無 as_of）**：`regime_spec` 的 `as_of` 恆 None（`real_canonical.py:451`）；IA v2 明文「逐項資料日：尚未提供」`page_market.py:116` | R2:M12「事件／每次刷新」（T） | NV（R2:M12 記為本機自產、不適用第三方授權；其輸入各源權利另計；本檔不裁決） | 否（R2:M12 為登記外：實測被 ① 母集排除，`outside_registry`，見 §3.3） | F |
| M04 | 市場＋標的（NewUI2 Risk Cap 列恆「⬜ 無法判定」；IA v2 建議總持股水位／風險上限） | 自產／缺口 | Risk Cap／建議總持股水位 | 單值（核心齊全＋現行規則版本）／NewUI2 不讀值 | NewUI2：`real_canonical.py:598`（`_risk_cap_row`，⛔ 讀 exposure）；IA v2：`src/ui/views/page_today.py:2430`→`allocation_service.py:235`（`get_allocation(require_valid_risk_cap=True)`；讀 `risk_cap_state.json`／`macro_state.json`） | NV | R2:M12「事件／每次刷新」（T） | NV（同 M03） | 否（R2:M12 登記外） | F |
| M05 | 市場（NewUI2 VIX 卡＝尚未提供；IA v2 VIX 燈＋X6） | 原始 | VIX 恐慌指數（current、20 日均、資料日、來源） | `^VIX`／日／current,ma20,date,source | NewUI2：`real_canonical.py:623`（`_not_provided`，無取數）；IA v2：燈 `shared/macro_buckets.py:387`、X6 `page_market.py:164`←`src/data/macro/macro_snapshot.py:171`（`fetch_vix_block`，`STEP_TRIO`） | `macro_info.vix.date`（`page_market.py:166`） | R2:A06：日（T） | 未核（R2:A06 Yahoo 無原文） | 否（#9；**③日曆對照已登**：`registry_calendar_map.py:27`→`FRESHNESS_POLICY["VIX_Index"]` weekday，`shared/freshness_policy.py:180`） | F |
| M06 | 市場（NewUI2 US 10Y 卡＝尚未提供；IA v2 燈＋X7＋圖 B） | 原始 | 美國 10 年期公債殖利率 | FRED `DGS10`（DEC-158 D1 已核准資料口徑；`^TNX` 為 alt；DEC-158 僅核准資料口徑，**不核准**新增 adapter、新來源、fetcher、排程或正式 UI 接線，實作須另行授權）／日 | NewUI2：`real_canonical.py:624`；IA v2：燈 `macro_buckets.py:396`；X7 `macro_info.us10y`（FRED，`page_market.py:191`←`macro_snapshot.py:673`）；alt：圖 B `INTL_MAP`「10Y公債殖利率」`^TNX`（`daily_checklist.py:63`，`_market_blocks.py:235`） | `macro_info.us10y.date`（X7）；圖 B 為 `IntlSeries.last_date`（`_market_blocks.py:750`） | R2:A05：日（T） | 未核（R2:A05 FRED 未登錄；Yahoo 無原文） | 否（#8＝`^TNX`；`DGS10` 在 registry 無條目，實測 grep 0 命中） | F／T |
| M07 | 市場（NewUI2 DXY 卡＝尚未提供；IA v2 燈＋圖 B） | 原始 | 美元指數 DXY | `DX-Y.NYB`／日 | NewUI2：`real_canonical.py:626`；IA v2：燈 `macro_buckets.py:401`；圖 B `daily_checklist.py:63`←`src/data/daily/daily_data_fetchers.py:190`（`fetch_single`） | `IntlSeries.last_date`（`_market_blocks.py:750`） | R2:A04：日（T） | 未核（R2:A04 Yahoo 無原文） | 否（#7） | F／T |
| M08 | 市場（NewUI2 利差卡＝尚未提供） | 缺口 | 殖利率差／利差 | **M08＝已定義為美債 10Y−2Y，正式資料尚未提供**（GPT c7581270667 21:45Z：百分點、同觀測日同口徑兩腿或官方等價序列；不採 M1B−M2；10Y-3M 另列不混；來源／日期／權利／公式及風控 Gate 核准前＝尚未提供、不入正式分數；`real_canonical.py:625` 現文仍為「待定義」） | 無取數；R2:M11「登記外；定義未訂」 | NV | NV | NV | 否（無條目，R2:M11 登記外） | F |
| M09 | 市場（NewUI2 PMI／景氣卡＝尚未提供；IA v2 PMI 燈＋X7） | 原始 | 台灣製造業 PMI（及前期） | 台灣 PMI（CIER，session key 沿用 `ism_pmi`）／月；**NewUI2 卡「PMI／景氣」與 NDC 燈號意義不同，用哪個待定義**（`real_canonical.py:627`） | IA v2：燈 `macro_buckets.py:366`；X7 `macro_info.ism_pmi`（`page_market.py:171`）←`macro_snapshot.py:819`（`fetch_tw_pmi_block`；7 源賽跑） | `macro_info.ism_pmi.date`（`page_market.py:173`） | R2:M02：月；data.gov.tw「每1月」（T）；`shared/staleness.py:234`（月後第 1 營業日） | 未核（R2:M02 OGDL1；取得合法性 NV） | 否（#1；`FRESHNESS_POLICY` 有 `ISM_PMI_or_OECD_CLI` 月頻規則 `freshness_policy.py:186`，但 registry 與其無對照表登錄） | F／T |
| M10 | 市場（IA v2 NDC 燈＋X7；NewUI2 無對應卡） | 原始 | 國發會景氣對策信號（分數＋燈號） | NDC 景氣燈號／月／score,signal | 燈 `macro_buckets.py:356`；X7 `macro_info.ndc_signal`（`page_market.py:174`）←`macro_snapshot.py:862`；alt：同需求另 2 備援源（registry #46、#47） | `macro_info.ndc_signal.date`（`page_market.py:177`） | R2:M03：月；`shared/staleness.py:238`（月後約 27 天） | 未核（R2:M03：FM-T／data.gov.tw 6099 NV；StockFeel／MacroMicro 無證據） | 否（#45；alt #46、#47） | F／T |
| M11 | 市場（IA v2 M1B-M2 燈＋X7；NewUI2 無對應卡，利差候選之一見 M08） | 原始 | M1B／M2 年增率（及 gap、資料月、來源） | M1B、M2／月／m1b_yoy,m2_yoy,data_month；gap 為**已停用不計分**（`page_market.py:182` 註記） | 燈 `macro_buckets.py:360`；X7 `page_market.py:182-186`←`macro_snapshot.py:233`（`fetch_m1b_m2_block`，`STEP_TRIO`） | `m1b_m2_info.data_month`（`page_market.py:185`） | R2:M04：月；EF15M01 約月後 27 天（T）；`shared/staleness.py`（`m1b_m2` 鍵，R2 §M04 引用） | 未核（R2:M04 CBC 無原文；OGDL v1 為搜尋摘要 INFERENCE） | 否（#43；alt #44、#52） | F／T |
| M12 | 市場（IA v2 CPI 燈＋X7） | 原始 | 美國核心 CPI 年增率（及前期） | `CPILFESL`／月／yoy,prev_yoy,date | 燈 `macro_buckets.py:369`；X7 `page_market.py:187-189`←`macro_snapshot.py:549` | `macro_info.us_core_cpi.date`（`page_market.py:189`） | R2:M01：月後約 13 天（T）；`shared/staleness.py:236` | 未核（R2:M01 FRED 未登錄） | 否（#0；alt #2 BLS） | F／T |
| M13 | 市場（IA v2 X7） | 原始 | Fed 利率（current／前期） | FRED `FEDFUNDS`／月／current,prev,date | X7 `page_market.py:190-192`←`macro_snapshot.py:726` | `macro_info.fed_funds.date` | R2:M10（登記外）；`shared/staleness.py:237`「月後數日」（F） | 未核（R2:M10 FRED 未登錄） | 否（**registry 無條目**：以字串 `FEDFUNDS` 檢索 `DATA_REGISTRY` 0 命中，單組檢索非窮舉；R2:M10 登記外） | F／T |
| M14 | 市場（IA v2 出口燈＋X7） | 原始 | 台灣出口金額年增率（海關） | 海關出口金額 YoY／月／yoy,date,source | 燈 `macro_buckets.py:376`；X7 `page_market.py:178-180`←`macro_snapshot.py:1038` | `macro_info.tw_export.date`（`page_market.py:180`） | R2:M05：月（T）；`shared/staleness.py:235`（月後約 8-10 天） | NV（R2:M05 MOF／海關「既有文件未見記載」；FRED 未登錄） | 否（#48；alt #49、#50、#51） | F／T |
| M15 | 市場（IA v2 ADL 燈＋X5 ADL 逐日） | 原始 | 漲跌家數 ADL（市場廣度） | TWSE 全市場漲跌家數／日／逐日序列；**主值為 `^TWII` 反推估算（`is_proxy=True`），精確值抓到才覆蓋**（registry #17 usage 自述） | 燈 `macro_buckets.py:408`；X5 ADL `page_market.py:540`（`_render_x5`）←`daily_data_fetchers.py:454`（`fetch_adl`），`cl_data['adl']` | NV（DataFrame 日期索引，欄名未讀） | R2:A12：日（T） | 未核（R2:A12 估算部分 Yahoo 無原文；TWSE-T） | 否（#17） | F／T |
| M16 | 市場（IA v2 旌旗燈＋X5） | 衍生 | 旌旗指數（上漲佔比 5 日均）＋來源 | 衍生自 M15（`compute_and_store_jingqi`） | 燈 `macro_buckets.py:467`；X5 `page_market.py:161`；`src/services/jingqi_calc.py:41` | **NV**（X5 該兩列只有 avg／source，無日期欄：`page_market.py:161-162`） | NV（衍生） | 同 M15：未核 | 否（無獨立條目；I：上游 #17） | F／I |
| M17 | 市場（IA v2 健康燈） | 衍生 | 總經健康評分 | 衍生（旌旗 ＋ 大盤評分；`macro_buckets.py:331` 註記「此分只有 2 個輸入」） | `macro_buckets.py:331` | NV | NV | NV | 否（無獨立條目） | F |
| M18 | 市場（IA v2 外資期貨燈＋X8 先行指標） | 原始 | 外資期貨淨口 | TAIFEX `largeTraderFutQry`／日／li_latest「外資大小」 | 燈 `macro_buckets.py:415`；X8 `page_market.py:198`（LEADING_COLUMNS）←`src/data/macro/leading_indicators.py:1174`（`build_leading_indicators`） | li_latest「日期」欄（`page_market.py:199`） | R2:C08：日；盤後約 14:00（T） | 未核（R2:C08 TAIFEX 僅一句無依據，不可引用） | 否（#24；`registry_calendar_map.py` 明文不登 `largeTraderFutQry`） | F／T |
| M19 | 市場（IA v2 外資現貨燈＋X8 三大法人） | 原始 | 三大法人現貨淨買賣超（外資／投信／自營；億元） | TWSE `BFI82U`／日／外資、投信、自營 net | 燈 `macro_buckets.py:484`；X8 `page_market.py:362`（`inst_rows`）←`daily_data_fetchers.py:394`（`fetch_institutional`）；alt：li_latest「外資／投信／自營」欄；備援 FinMind `TaiwanStockTotalInstitutionalInvestors`（R2:C03） | `cl_data['inst_date']`（`page_market.py:366`）；沿用上次值時標「上一次有效值」 | R2:C01：日；盤後約 14:30（T） | 未核（R2:C01 TWSE-T；C03 FM-T） | 否（#19；alt #37） | F／T |
| M20 | 市場（IA v2 融資燈＋X8） | 原始 | 融資餘額（大盤；億元） | TWSE `MI_MARGN`／日／純量 | 燈 `macro_buckets.py:433`；X8 `page_market.py:574`（`_render_x8`）←`daily_data_fetchers.py:674`（`fetch_margin_balance`）；alt：li_latest「融資餘額」欄；備援鏈 R2:C06（#71–#74） | **NV**（X8 該列只有 項目／原始值／註記 三欄，無日期欄）；註記「歷史單位混用區間屬資料疑義」 | R2:C05：日（T） | 未核（R2:C05 TWSE-T／FM-T；備援站台無證據） | 否（#21；alt #71–#74） | F／T |
| M21 | 市場（IA v2 X8 先行指標） | 原始 | 選擇權 PCR（「選PCR」法人估算）與「外(選)」 | **識別未定**：「選PCR」標註「法人估算」，是否即 TAIFEX `pcRatio`（#28）NV；「外(選)」身分 NV | `page_market.py:198`（LEADING_COLUMNS「選PCR」「外(選)」）←`leading_indicators.py:1174` | li_latest「日期」欄 | R2:C10 同 C08（T） | 未核（R2:C10 同 C08） | 否（I：#28 候選；`FRESHNESS_POLICY["PCR"]` 為台股日頻 `freshness_policy.py:182`，但 registry 無對照登錄） | F／I |
| M22 | 市場（IA v2 X8 先行指標） | 衍生 | 韭菜指數（散戶指標） | NV（來源欄未讀；`page_market.py:198` 註記「散戶指標」） | `page_market.py:198` | li_latest「日期」欄 | NV | NV | 否 | F |
| M23 | 市場（IA v2 新聞燈） | 原始 | 系統性風險新聞則數（每源≤3、共 n=5 則截斷後計數，非全量） | RSS 新聞（中央社財經／經濟日報／Google 中英／Yahoo Finance／CNBC；來源清單依 `fetch_macro_news` 現碼）／事件 | 燈 `macro_buckets.py:491`；`session['_macro_news_items']`（`src/services/section_inputs.py:105` 區段） | NV | R2:N01／N02：事件（T） | NV（R2:N01／N02「既有文件未見記載」） | 否（#67–#70） | F／T |
| M24 | 市場（IA v2 圖 B＋X6） | 原始 | 海外指數 3 序列：道瓊 DJI、納斯達克 IXIC、費城半導體 SOX | 3 個 `^DJI`／`^IXIC`／`^SOX`／日／close | `daily_checklist.py:63`（`INTL_MAP`）、分組 `_market_blocks.py:235`；`cl_data['intl']` | `IntlSeries.last_date`（`_market_blocks.py:750`）；X6 表「資料日」 | R2:A03：日；EOD 16:00 ET（T） | 未核（R2:A03 Yahoo 無原文） | 否（#3、#5、#6；`^GSPC`＝#4 在 registry 但本頁不顯示） | F／T |
| M25 | 市場（IA v2 X5「新台幣匯率」） | 原始 | USDTWD 新台幣匯率 | `TWD=X`／日 | `daily_checklist.py:65`（`TW_MAP`）；`page_market.py:354`（`frame_rows`） | `frame_last_close` 的最後一筆日期（`page_market.py:333`） | R2:A08：日（T） | 未核（R2:A08 Yahoo 無原文；FRED 未登錄） | 否（#57） | F／T |
| M26 | 市場（IA v2 X6「美股科技巨頭」） | 原始 | 美股科技 7 序列：TSM ADR、MSFT、AAPL、GOOGL、NVDA、AMD、AVGO | 7 個代號／日／close | `daily_checklist.py:67`（`TECH_MAP`）；`page_market.py:559`（`_render_x6`） | `frame_last_close` 日期欄 | NV（R2 無對應列；I：Yahoo EOD 同 A03 家族） | NV（R2 無對應列；I：Yahoo 無原文同 A03） | 否（**registry 無條目**：以代號字串檢索 `DATA_REGISTRY`（MSFT／TSM／AAPL／NVDA）皆 0 命中；R2 亦無列＝**覆蓋清單缺口**） | F／I |
| M27 | 市場（NewUI2「大盤當日資料」；旗標預設關＋loopback＋按鈕） | 原始 | 官方單日大盤資料：收盤指數與**官方漲跌點數**（`TAIEX` 另為 M01 的 alt） | TWSE OpenAPI `FMTQIK`（data.gov.tw 11672）／日／單日／TAIEX,Change（成交量金額單位官方未載，VM 不輸出） | `app_ui2.py:106-108`、`:75`（旗標）；`src/services/official_market_day_service.py:313`（唯一 `fetch_endpoint` 呼叫）←`src/data/stock/twse_openapi_client.py:354`；端點 id `src/data/stock/twse_market_day.py:65`；VM `shared/ui2_contract/official_market_day.py:161` | `OfficialMarketDayVM.as_of`（`official_market_day.py:166`）＋抓取時間（≠發布時間） | R2:A10：日；**發布時點官方未載（NV）** | 未核（R2:A10 OGDL1；DEC-231 僅「取得」授權；法律充分性 NV；DG-LIC HOLD） | 否（#13；R2:A11 快取 producer 實測無快取檔） | F／T |
| M28 | 市場（NewUI2 今日結論／今日主要風險＝尚未提供；IA v2 結論句、今日主要風險、⚡需要處理、圖 D、更新報告） | 後設 | 衍生展示：結論句、風險摘要、警示清單 | 無獨立資料（由 M03、M05–M23 衍生） | NewUI2：`real_canonical.py:641-642`；IA v2：`page_market.py:617`（`render_page_market`）、警示 `src/ui/views/page_today.py:2662` | NV | — | — | 不適用（衍生展示項，不進分母；I） | F |
| M29 | 市場（兩套 UI 皆標示） | 缺口 | 台股／國際「趨勢結論」 | **尚未定義**（IA v2 圖 A／B 固定「⬜ 尚未定義」；NewUI2 標的頁 `dim_trend` 同） | `real_canonical.py:652`；`_market_blocks.py`（`TREND_DEFINITION_NOTE` 引用處 `:810` 一帶） | NV | NV | NV | 否 | F |
| M30 | 市場（IA v2 X9 區塊） | 缺口 | 研究中三項：大盤 EPS×PE 情境估值、長天期殖利率×景氣領先、AI 資本支出→EPS | 定義與來源皆無（`page_market.py:131-137`「目前沒有資料」） | `page_market.py:131` | NV | NV | NV | 否 | F |
| M31 | 市場（NewUI2 OneBrain 槽＝尚未提供；IA v2 AI 狀態一行） | 缺口 | OneBrain Outlook／分析（四軸 ④ 的對象） | 無 producer／caller（`src/services/ui2/market_lens.py` 檔頭自述 0 production caller） | NewUI2：`real_canonical.py:631`；IA v2：`_market_blocks.py:958` | NV | NV | NV | 否（④ 僅「四段有值比例」`four_axis_data_health.py` ONEBRAIN_SCOPE；Digest 側車無 production producer，`four_axis_data_health_service.py` 檔頭自述） | F |
| M32 | 市場（NewUI2「今日變化」） | 缺口 | 與前版比較的變化 | 比較管線未開放，恆「不可比較」 | `src/services/ui2/vm_common.py:47`（`delta_not_comparable_field`） | NV | NV | NV | 否 | F |
| M33 | 市場（NewUI2 頁尾「接入狀態」） | 後設 | 「已接入 K／固定清單 N」計數（八項清單，現 2／8） | 固定八項：twii、foreign_flow、margin、m1b_m2、pmi、sector_flow、regime、fundamental | `src/services/ui2/real_canonical.py:869`（`_wired_status_section`）；`data_page.py:46`（`FRESHNESS_ITEMS`） | 無（計數） | — | — | 不適用（**此八項清單是目前唯一具名固定清單，但屬舊新鮮度總覽，非四軸 ① 分母**；與 R7 §3 的獨立母集關係待裁，見 §4 Q1） | F |

---

## 2. 標的頁

> 標的頁的母集**依查詢標的而變**（個股／ETF 面向不同）。表內「唯一識別」以「(代號, 面向, 窗, 頻率)」表示；母集是「頁面級固定清單」或「每次查詢動態產生」見 §4 Q2。NewUI2 即時查一檔（`src/ui2/views/target.py`）預設**關**（旗標，`app_ui2.py:45`、`:60`），且其「市場精選」模式全部為「尚未提供」。

| ID | 頁面（UI） | 類別 | 資料項 | 唯一識別 | 現行來源（檔:行） | 資料日期欄 | 發布節奏 | 權利狀態 | 四軸分母 | F/I |
|---|---|---|---|---|---|---|---|---|---|---|
| T01 | 標的（NewUI2 即時查一檔；IA v2 現價／價格時間） | 原始 | 個股日 K 價量（開高低收量；IA v2 取現價與價格時間） | (單一代號, 日 K OHLCV, 近約 400 日曆日（FinMind 預設 `DEFAULT_LOOKBACK_DAYS`）, 日) | NewUI2 FinMind：`src/data/stock/stock_latest_ohlcv.py:106`（`TaiwanStockPrice`）、`:402`←`src/services/stock_local_lookup_service.py:725`（唯一呼叫點）；NewUI2 本機 CSV：`stock_local_lookup_service.py:573`←`src/data/stock/stock_local_ohlcv.py:269`；IA v2：`src/services/dividend_station_service.py:672`（個股 `StockDataLoader`：yfinance→FinMind→.TWO）、`:751`（ETF `fetch_etf_price`） | NewUI2：`StockLatestOhlcv.as_of`（`stock_latest_ohlcv.py:207`）；IA v2：`PriceAsOf.as_of`（`shared/price_asof_label.py:124`） | R2:A09：日（T） | 未核（R2:A09 FM-T；Yahoo 無原文；本機 CSV 為使用者自備檔，R2:A16 未載授權） | 否（#31；ETF 為 #63） | F／T |
| T02 | 標的（NewUI2 結果區） | 衍生 | MA20、MA240 | 衍生自 T01／窗 20、240 | `shared/ui2_contract/local_lookup_result.py:166`（INDICATOR_KEYS）←`src/compute/strategy/stock_research_facts.py:384` | 同 T01 | 同 T01 | 同 T01 | 否（無獨立條目） | F |
| T03 | 標的（NewUI2 證據區） | 衍生 | MA5、MA60、MA120、RSI14 | 衍生自 T01／窗 5、60、120、14 | `local_lookup_result.py:146`（`EVIDENCE_EXTRA_TO_CELL_KEY`）；證據項集合 `shared/ui2_contract/stock_research_evidence.py:103`（`ITEM_KEYS`） | 同 T01 | 同 T01 | 同 T01 | 否 | F |
| T04 | 標的（NewUI2） | 衍生 | 乖離 20、量比 5、支撐、壓力（根數不足時標實際根數） | 衍生自 T01 | `local_lookup_result.py:166`、`:305`（`build_local_lookup_result`） | 同 T01 | 同 T01 | 同 T01 | 否 | F |
| T05 | 標的（NewUI2） | 衍生 | 乖離與 RSI（過熱評估「N／2 項偏高」） | 衍生自 T01 | `local_lookup_result.py:156`（`EVIDENCE_OVERHEAT_CELL_KEY`） | 同 T01 | 同 T01 | 同 T01 | 否 | F |
| T06 | 標的（NewUI2 基本面維度＝尚未提供；IA v2 財報體檢卡） | 原始 | 個股季財報三表（損益、資產負債、現金流） | (單一代號, 三表, 季, 季) | IA v2：`dividend_station_service.py:672`（`_fetch_stock_metrics`，走 `fetch_financial_statements`）；NewUI2：`real_canonical.py:649`（`dim_fundamental`＝尚未提供） | **NV**（`StockReadout` 欄位無財報資料日：`src/ui/views/page_inspect.py:1020-1050`） | R2:F02：季；約季後 45 天（T） | 未核（R2:F02 FM-T；備援 MOPS／Goodinfo 無原文／無證據） | 否（#33、#34、#35；alt #40、#42） | F／T |
| T07 | 標的（IA v2 財報體檢卡；NewUI2＝尚未提供） | 衍生 | 財報體檢（score_pct、grade、headline、fail_items） | 衍生自 T06 | `src/ui/views/page_inspect.py:1020`（`StockReadout`）、`:1093`（`load_stock_readout`） | 同 T06（NV） | 同 T06 | 同 T06 | 否 | F |
| T08 | 標的（IA v2「EPS／營收」區的文字判讀） | 衍生 | 跨季財報趨勢文字判讀（`trend_verdict`） | 衍生自 T06；EPS 趨勢圖**尚未建置** | `src/ui/views/_target_blocks.py:164-165`（`EPS_BLOCK`／`EPS_PLACEHOLDER`）、`:1326`（`render_stock_blocks`） | NV | NV | 同 T06 | 否 | F |
| T09 | 標的（IA v2 獲利能力三格） | 衍生 | 毛利率、營業利益率、安全邊際 | 衍生自 T06（損益表） | `src/ui/views/page_inspect.py:1209`（`ProfitabilityReadout`）、`:1248`（`load_profitability`） | NV（無日期欄） | 同 T06 | 同 T06 | 否 | F |
| T10 | 標的（IA v2 357 存股評價；NewUI2 估值維度＝尚未提供） | 原始 | 配息歷史（估計殖利率、位階、平均配息、配息年數、來源） | (單一代號, 配息紀錄, 年, 年) ＋現價 | `src/ui/views/page_inspect.py:1352`（`ValuationReadout`）、`:1399`（`load_valuation`）；NewUI2：`real_canonical.py:650` | 價格時間 `price_asof`（`src/ui/views/page_inspect.py:1349` 一帶欄位）；配息資料日 NV | R2:F04：年（T） | 未核（R2:F04 FM-T／Yahoo 無原文） | 否（#38） | F／T |
| T11 | 標的（IA v2 籌碼卡與候選表籌碼欄；NewUI2 籌碼維度＝尚未提供） | 原始 | 近 20 日個股籌碼（集中度、連續性、訊號、異常值徽章） | (單一代號, 法人買賣超＋成交量, 近 20 日, 日)；「期間」只決定載入日線長度，非判讀窗 | `src/ui/views/page_inspect.py:1496`（`ChipsView`）、`:1553`（`load_chips`）→`src/services/stock_chips_service.py:277`；候選表 `_target_blocks.py:1073`（`chips_cell`）；NewUI2：`real_canonical.py:651` | **NV**（`ChipsView` 欄位無日期欄：`src/ui/views/page_inspect.py:1496-1530`） | R2:C02／C04：日（T） | 未核（R2:C02 TWSE-T；C04 FM-T） | 否（#20、#36；I：個股法人候選） | F／T／I |
| T12 | 標的（IA v2 ETF 版型） | 原始 | ETF 折溢價（％） | (單一代號, 折溢價, 日) | `src/ui/views/page_inspect.py:1616`（`EtfReadout`）、`:1651`（`load_etf_readout`）→`dividend_station_service.py:943`（`FAILED_PREMIUM` `:794`） | NV（`EtfReadout` 欄位無日期欄：`src/ui/views/page_inspect.py:1616-1650`） | R2:E02：日（T） | 未核（R2:E02 FM-T；官方折溢價 NV） | 否（#65；alt #66） | F／T |
| T13 | 標的（IA v2 ETF 版型） | 原始 | ETF 年化配息率 | (單一代號, 配息序列, 年, 事件) | `src/ui/views/page_inspect.py:1651`→`dividend_station_service.py:913`（`FAILED_DIVIDEND` `:793`） | NV | R2:E01／F04（T）；精確 NV | 未核（Yahoo 無原文；FM-T） | 否（#63／#38 擇一，I） | F／I |
| T14 | 標的（IA v2 ETF 版型） | 原始 | ETF 同儕排名（各月數分位） | (單一代號, 同儕分位, 1／3／6…月, 日) | `src/ui/views/page_inspect.py:1651`→`dividend_station_service.py`（`FAILED_PEER` `:795`；腿呼叫行 NV） | NV | NV | NV | 否 | F |
| T15 | 標的（IA v2 ETF 版型） | 原始 | ETF 品質：內扣費用、規模(AUM)、Beta、殖利率 CV；夏普、3 年年化報酬、成立年數 | (單一代號, ETF 資訊, 單點, 日) | `src/ui/views/page_inspect.py:1616`（`quality`、`sharpe`、`ann_return_3y_pct`、`inception_years` 欄位） | NV | R2:E01／E03（T）；SITCA 費用率節奏 NV | 未核（R2:E01 Yahoo 無原文；E03 SITCA 使用權利屬 DG-LIC NOT VERIFIED） | 否（#64、#66） | F／T |
| T16 | 標的（IA v2 單檔卡） | 原始 | 標的中文名稱 | (單一代號, 名稱, 事件) | `src/ui/views/page_inspect.py:1093`（`name=`）；名稱母體 R2:A13（`src/data/core/stock_names_fetcher.py`） | NV | R2:A13：日／事件（T） | 未核（R2:A13 TWSE-T；TPEX 無原文） | 否（#15、#16、#22） | F／T |
| T17 | 標的（NewUI2 產業機會 Top 5＝尚未提供；IA v2 第一區產業機會） | 原始 | 板塊資金流：各產業近 N 日法人累計淨流入（億）、象限、交易日數、旗標 | (產業, 法人淨流入, 近 `WINDOW_X` 日, 日) | IA v2：`_target_blocks.py:868`（`render_zone_industry`）→`src/ui/views/page_find.py:1434`（`load_sector_flow`）→`src/services/sector_flow_service.py:88`→`src/data/sector_flow/reader.py:140`（讀快取）；NewUI2：`real_canonical.py:668` | `SectorFlowReadout.observation_date`（`src/ui/views/page_find.py:1397`；`updated_at` 是排程執行時間、**非**資料日） | R2:C12：日；cron UTC 09:30（T） | 未核（R2:C12 TWSE-T；TPEX 無原文） | 否（R2:C12 為**登記外**：實測被 ① 母集排除，`outside_registry`，見 §3.3） | F／T |
| T18 | 標的（IA v2 產業×維度矩陣） | 缺口 | 矩陣「基本面成長」「相對強弱」「估值」三欄 | 定義與來源皆無（`NOT_BUILT`；只有「法人／籌碼」欄有資料） | `_target_blocks.py:100`（`MATRIX_COLS`）、`:118`（`ZONE1_MISSING_DIMS`）、`:573` | NV | NV | NV | 否 | F |
| T19 | 標的（IA v2 熱力圖／泡泡圖展開區） | 原始 | 類股期間報酬（熱力圖） | (類股宇宙, 期間報酬, `period_label`, 日) | `src/services/sector_heatmap_service.py:56`→`src/services/etf_sector_service.py:24`（`get_sector_returns`）；卡 `src/ui/views/page_find.py:1791`（`build_heatmap_card`） | NV | NV（R2 無專列） | NV | 否（registry 無對應條目，I：與 #63 yfinance ETF K 線可能同源，NV） | F／I |
| T20 | 標的（IA v2 候選表產業欄；NewUI2 產業維度＝尚未定義） | 原始 | 個股→產業對照表 | (代號, 產業, 靜態對照, 事件) | `src/services/target_industry_service.py:38`（`get_ticker_sector_map`）；R2:A13 記 `sector_flow/ticker_sector.json` 鍵數 3174（F，R2 E7b） | NV | R2:A13：日／事件（T） | 未核（R2:A13 TWSE-T；TPEX 無原文） | 否（#16；R2:A13） | F／T |
| T21 | 標的（NewUI2 候選 Top 10＝尚未提供；IA v2 第二區候選表） | 原始 | 選股候選與「綜合分」（存活池＋缺貨＋RS＋跨季＋總經位階） | (全市場候選池, 綜合分, 即時掃描, 月／季) | IA v2：`src/ui/views/page_find.py:1228`（`load_screen_result`）→`src/services/fundamental_screener_service.py:480`（`get_ranked_picks`）；候選列 `_target_blocks.py:1091`；NewUI2：`real_canonical.py:669` | NV（`ScreenResult` 無統一資料日；各因子 NV） | R2:F01 月、F02 季、F06「`update_fundamentals.yml` 僅 `workflow_dispatch`，schedule 已停」（T） | 未核（R2:F01／F02 FM-T；MOPS 無原文） | 否（#32、#33…；因子母集 NV） | F／T |
| T22 | 標的（IA v2 候選表估值欄） | 原始 | 個股當日本益比 | (全市場代號, 本益比, 日) | `src/ui/views/page_find.py:1182`（`_load_pe_name_maps`）；R2:F05 `BWIBBU_d` | NV | R2:F05：日（T） | 未核（R2:F05 TWSE-T；TPEX 無原文） | 否（#14） | F／T |
| T23 | 標的（NewUI2 估值明細／基本面明細＝尚未提供） | 缺口 | 估值（EPS basis／PE 口徑）、基本面明細 | **口徑未定**（`lk_f2` 標題即「EPS basis／PE 口徑」） | `real_canonical.py:697`、`:699` | NV | NV | NV | 否 | F |
| T24 | 標的（IA v2「風險」區塊） | 缺口 | 個股風險指標 | 無來源（`RISK_PLACEHOLDER`「⬜ 個股風險指標尚未提供」） | `_target_blocks.py:169-170` | NV | NV | NV | 否 | F |
| T25 | 標的（兩套 UI 皆標示） | 缺口 | 個股「趨勢」「產業」維度 | **尚未定義**（NewUI2 `dim_trend`／`dim_industry` 為 `not_evaluated＋TEXT_NOT_DEFINED`） | `real_canonical.py:652-655` | NV | NV | NV | 否 | F |
| T26 | 標的（NewUI2 研究解釋＝尚未提供；IA v2 AI 投資總結＝尚未提供） | 缺口 | OneBrain／研究解釋 | 無 producer／caller | `real_canonical.py:678`、`:701`；IA v2 `_target_blocks.py:86` | NV | NV | NV | 否（同 M31） | F |
| T27 | 標的（NewUI2「是否需要行動」＝本頁無法查詢是否持有） | 缺口 | 該標的是否持有 | 需持有證據（Sheet）；本頁不讀 | `real_canonical.py:664` | NV | — | NV（R2:X01 使用者資產；真 OAuth／持有／寫入仍原 Gate，R7 邊界段） | 否 | F |
| T28 | 標的（NewUI2 市場環境維度；標的頁 context_rows） | 自產 | 市場位階／Risk Cap（與 M03、M04 **同一事實**） | 見 M03、M04 | `real_canonical.py:647`（`_target`） | 見 M03 | 見 M03 | 見 M03 | 見 M03（只計一次） | F |

---

## 3. 結尾四項

### 3.1 候選獨立分母清單（供 ① 取得完整度；**僅列舉＋分類，不裁決、不給數字比例**）

> 依 R7 §3：「逐項唯一識別…同需求多來源只計一次…已定義但無合法來源仍列需求缺口，不因缺漏縮分母」。下列為**本表整理出的候選**，是否納入、粒度（序列級／欄位級）、是否排除衍生項，全部待 D1 核。**不計算任何比例**（母集未定，R7 §3「未定母集／分母0 不可計比例」）。
> **需求身份與去重（GPT c7581270667 S2）**：需求身份＝標的／級別／面向／觀測窗／頻率／必要欄；同一需求多來源（含 `DATA_REGISTRY` 76 筆，其為**來源候選、非需求分母**）按需求去重、只計一次，§3.5 以需求→來源／producer 映射呈現（§3.5 仍以盤點號代替身份；逐欄身份草表見 §3.6，待 D1／O1 核、GPT 驗收）；衍生與後設不冒獨立原始需求（見下 F）；無合法來源仍列缺口、不縮需求分母；「合法可用」「實際取得」「分析合格證據」另列、不以合格來源數當需求分母；R／O／E 無證不硬填，`expected_count` 維持 None 至正式核定。**NV 的 owner 與恢復條件**（O1 c7590157688 S1）：逐欄需求身份去重表：B1 草表已入 §3.6（候選、待核），疑似同序列待裁項與正式落實仍為 NV，owner＝B1（資料身份／日期權利映射）＋P1（證據分域）、C1（正式契約）、AI2 親核；恢復條件＝每一盤點項拆成 {標的,級別,面向,觀測窗,頻率,必要欄} 並列需求→來源／producer 映射，M24（3 序列）、M26（7 序列）、M06／M25（多來源）以需求為單位計；落實前本節維持候選。**補充（GPT 14:56:30Z）**：§3.5 仍以盤點號代正式身份、逐欄未落實；取得完整度按獨立需求計，舊「八項新鮮度總覽」（`data_page.py:46`）只作接入診斷、不冒分母；個股與 ETF 分開；自產市場位階／Risk Cap 列為衍生分析證據、不重複計其原始輸入；必要本機權威事實依實際契約定義，不一概排除。

**A. 市場頁 — 原始（外部取得）候選識別**（以序列／欄位級列舉，編號 1–28）
1. `^TWII` 日 K OHLC（M01）；2. `^VIX`（M05）；3. 美 10Y 殖利率（M06；口徑 DEC-158 D1 已核准、實作未授權）；4. `DX-Y.NYB`（M07）；5. `TWD=X`（M25）；6–8. `^DJI`／`^IXIC`／`^SOX`（M24，3 序列）；9–15. TSM／MSFT／AAPL／GOOGL／NVDA／AMD／AVGO（M26，7 序列）；16. 台灣 PMI（M09）；17. NDC 景氣燈號（M10）；18. M1B／M2（M11）；19. 美核心 CPI（M12）；20. Fed 利率（M13）；21. 台灣出口 YoY（M14）；22. ADL（M15）；23. 外資期貨淨口（M18）；24. 三大法人現貨（M19）；25. 融資餘額（M20）；26. 選 PCR（M21；身分待定）；27. 系統性風險新聞則數（M23）；28. 官方單日漲跌點數（M27；`TAIEX` 為 M01 的 alt）。
> 筆數說明：上列編號 1–28 為序列／欄位級識別（M24 佔 3 條、M26 佔 7 條，M21 身分未定仍計 1 條）；此為本表整理，**非**封閉全稱，亦非建議分母。

**B. 市場頁 — 自產（本機狀態）**：市場位階（M03）、Risk Cap（M04）— **是否屬「獨立需求母集」待裁**（Q4）。

**C. 市場頁 — 缺口（已定義但無合法來源／定義；R7 §3 要求仍列需求缺口，不縮分母）**：利差定義（M08）、趨勢結論（M29）、研究中三項（M30）、OneBrain（M31）、今日變化（M32）。

**D. 標的頁 — 原始候選識別**（維度，非固定筆數）：個股日 K（T01）；季財報三表（T06）；配息歷史（T10）；個股法人買賣超（T11）；ETF 折溢價（T12）；ETF 配息（T13）；ETF 同儕（T14）；ETF 品質資訊（T15）；標的名稱（T16）；板塊資金流（T17）；類股期間報酬（T19）；個股→產業對照（T20）；選股候選池（T21）；當日本益比（T22）— 共 **14 個維度**。其「分母」是**每個查詢標的各一份**（個股：T01、T06、T10、T11、T16、T22；ETF：T01、T12–T15、T16），還是頁面級固定清單，見 Q2。

**E. 標的頁 — 缺口**：基本面成長／相對強弱／估值（T18）；估值口徑（T23）；個股風險（T24）；趨勢／產業（T25）；研究解釋（T26）；是否持有（T27）。

**F. 衍生項（建議不獨立進分母，待裁）**：M02、M16、M17、M22、T02–T05、T07–T09。**後設**：M28、M33。

### 3.2 缺口（無 registry 條目／無日曆／無權利／無日期欄）

1. **registry 無條目但畫面有顯示**：M13 Fed 利率（`FEDFUNDS` 0 命中）、M26 美股科技 7 序列（0 命中）、M06 的 `DGS10`（0 命中）；R2 另標登記外且畫面有用：板塊資金流 R2:C12（T17）、本機位階狀態檔 R2:M12（M03、M04）、`ticker_sector.json`（T20）。檢索為字串比對，**單組、非窮舉**。
2. **registry 條目有、四軸日曆對照無**：M01–M27 中除 M05（`^VIX`）外，**無任何一項**有③日曆對照（`registry_calendar_map.py:27` 僅一筆）；`FRESHNESS_POLICY` 共 9 個鍵（`shared/freshness_policy.py:179`：VIX、BIAS240、PCR、Futures_Net_Short、Index_Below_MA5、PMI、PMI_Prev_Month、M1B、M2），其中 M02（BIAS240）、M18（Futures_Net_Short）、M21（PCR）、M09（PMI）、M11（M1B／M2）雖有 policy 鍵，但**registry 識別與 policy 鍵的對照未登錄**（該檔明文：「⛔ 不登 …其餘 NV 項」）。
3. **權利欄**：`DATA_REGISTRY` 無權利欄（`tests/test_four_axis_axis23_scoped.py:147` 鎖定）；`RIGHTS_VERIFIED_SOURCE_AVAILABLE=False`（`four_axis_data_health.py:82`）使 ② 恆 `rights_unverified`。本表權利欄全為 R2／DPE3 轉錄，**無任何一列可標「已核 DEC-xxx」**。
4. **畫面顯示但無資料日期欄**：M03、M04（位階契約無 as_of）、M16、M20、M23（NV）、T06、T09、T11、T12 等；IA v2 16 盞燈**逐指標皆無 as_of**（`src/ui/views/page_today.py:961`「readiness 側車與 L3 總經契約都沒有逐指標的 as_of／timestamp 欄位（實測）」）。
5. **R2 覆蓋清單缺列**：M26（美股科技 7 序列）；R2 沒有 `FEDFUNDS` 之外的此類列。
6. **畫面佔位（需求已畫出、無來源）**：M05、M06、M07（NewUI2 卡＝尚未提供，IA v2 有值）、M08、M09 卡定義、M29–M32、T18、T23–T27。
7. **四軸模組現況**：`get_four_axis_page_vm`／`build_four_axis_vm` 在 production **無 caller**（`git grep` 非 tests 只有定義處與互相引用）；四軸尚未接到任何畫面。

### 3.3 與四軸現況差額

- **registry 規模（實測；76 筆是來源候選、非需求分母）**：`DATA_REGISTRY` **76 筆**、每筆 11 欄（category、endpoint、frequency、identifier、name、ping_url、pingable、requires_key、source、state_key、usage），**無日曆欄、無權利欄**（`tests/test_four_axis_axis23_scoped.py:147`）；頻率分佈 daily 39／monthly 22／event 9／quarterly 5／yearly 1。
- **① 候選母集（本機純計算，無網路）**：`build_denominator_universe(measured_commit="add02313")`（`src/services/four_axis_data_health_service.py:160`）→ `judgement=None`、`registry_total=76`、`r2_row_total=61`、`candidate_count=76`、`exclusion_count=15`（`outside_registry` 13、`not_a_data_source` 1、`no_registry_reference` 1）；被排除 R2 列：A15、A16、A17、C12、C13、M10、M11、M12、F06、X01、X03、X04、X05、X06、X07。**其中與本頁顯示直接相關者：C12（板塊資金流，T17）、M12（位階／Risk Cap，M03／M04）、M10（Fed 利率，M13）、M11（殖利率差定義，M08）、X01（持有 Sheet，T27）。**
- **① 分母數**：所有候選的 `expected_count` 恆 `None`（`four_axis_denominator_universe.py:207`；`EXPECTED_COUNT_NOT_AVAILABLE`）⇒ 每項判「分母缺漏／無法判定」，**沒有任何一項已有分母數**；且 registry 條目粒度（76 筆）與本表畫面識別粒度（序列級、欄位級）**不同**，二者不能直接相除。
- **② 正確性**：僅結構檢查（五欄 source／as_of／unit／currency／rights_status），權利一律未核（`four_axis_data_health.py:82-84`）。
- **③ 新鮮度**：僅日頻＋交易日曆（`assess_daily`），門檻 `DAILY_MAX_LAG_TRADING_DAYS=3`（`shared/freshness_policy.py:115`，DEC-029）；registry→policy 對照只登 `^VIX`（見 3.2-2）。月頻、`PreviousMonthOfPolicy` 在 `FRESHNESS_POLICY` 內有規則（`shared/freshness_policy.py:179`），但**四軸 ③ 不評**（`REASON_FREQUENCY_OUT_OF_SCOPE`，`four_axis_data_health.py` 常數段）。（現行共同口徑與來源參數見 `docs/vnext/R7_DATASET_DATE_CONTRACT_DRAFT_2026-12-07.md` §5／§7；本處不複製正文）
- **④ OneBrain 分析完整度**：僅「四段有值比例」（`ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY`）；R7 §3 要的「合格證據母集／批次版本／有效期」子項（`ONEBRAIN_UNCOVERED_ITEMS`）未實作。
- **與 R7 §3 的差額（摘要）**：R7 要求母集「逐項唯一識別（標的／級別／面向／觀測窗／頻率／必要欄）」；現行 registry 粒度為來源／端點級，**缺「觀測窗」「必要欄」「標的級」**。標的頁的母集更是依查詢標的而變，現行 registry 無此維度。

### 3.4 給 GPT／客戶的待決問題（本檔不代答）

1. **Q1 母集粒度與出處**：獨立分母以「序列／欄位」級（如 §3.1-A 的 28 條）還是以 registry 條目（76 筆）級計？舊「八項新鮮度總覽」（`data_page.py:46`）與四軸 ① 的母集是什麼關係（併入、取代、並存）？
2. **Q2 標的頁母集**：是否每個查詢標的各有一份動態母集（個股面向集合≠ETF 面向集合），還是頁面級固定清單？個股與 ETF 的面向集合由誰定義？
3. **Q3 衍生項**：MA／RSI／乖離／健康評分／旌旗等衍生項是否**不**進 ①（只計其上游原始序列）？若進，粒度為何？
4. **Q4 自產項**：市場位階、Risk Cap（本機狀態檔）是否屬「獨立需求母集」？R2:M12 為登記外，現被 ① 母集排除。
5. **Q5 同需求多來源**：`^TWII`（Yahoo parquet）與 FMTQIK `TAIEX`、NDC 三源，哪個為「唯一識別」下的主、哪個為替代？US10Y 資料口徑已裁示（DEC-158 D1：FRED `DGS10`，標示 source／as_of／missing／stale；`^TNX` 為 alt）；剩餘僅「實作授權」——DEC-158 不核准 adapter／新來源／fetcher／排程／UI 接線，實作須另行授權。註：R2:A05 仍寫「待裁」，屬 R2 既有文字（超出本檔範圍），另行登記。
6. **Q6 發布節奏與休市**：各月頻（PMI／NDC／M1B／出口／CPI）的「下一應有正式發布」日曆從哪來？`MACRO_PUBLICATION_LAG_DAYS` 為常數表（`shared/staleness.py:233-238`），是否為「來源日曆」的正式替代？官方發布時點（M27 FMTQIK）官方未載如何處理？
7. **Q7 權利**：R7 §3「權利逐源獨立，不入四軸、不推定已核」——權利狀態應落在哪個機器可讀欄（現無）？是否另立權利台帳，以及與 DG-LIC 逐資料集矩陣（DEC-184）的關係？
8. **Q8 缺資料日期欄的項目**：M03、M04、M16、M20、T06、T09、T11、T12 等畫面項沒有資料日期欄，③ 只能判「無法判定」；是否需新增契約欄位（屬 R7 §10 邊界：不得越過公式／文案 Gate）？
9. **Q9 R2 缺列**：M26（美股科技 7 序列）補進 R2 覆蓋清單與 registry——屬文件維護（B1／A1），不需 GPT／客戶裁示。
10. **Q10 NewUI2 佔位卡**：M05–M07（VIX／US10Y／DXY）在 NewUI2 為「尚未提供」、IA v2 有值——R7 §3「已定義但無合法來源仍列需求缺口」是否即指這類？取得是否須先過 §10 權利／口徑項（不得因此觸發未核取數）？

### 3.5 OneBrain 證據分域 manifest（候選，待 GPT 最終驗收）

> **候選、非生效規則、非第一順位 PASS；不計任何比例**。對應 R7 §6 L56 六域（總經、市場、產業／資產、標的、持有、反方風險）與 GPT c7574516879 Q12：母集由 B1 資料身份／日期權利映射、P1 證據分域、C1 正式契約、AI2 親核；輸入＝B1 12:21Z、P1 12:22Z 回報（AI2 轉錄；原件本檔未重驗；PIT 與缺 producer 欄另引 B1 實讀 origin/main 0c757fb 之檔:行，見下 PIT 欄與表後）。`R／O／E`＝Required／Optional／Excluded 建議，**全為候選，待 GPT 最終驗收**；`P1 未標`＝P1 未給建議，本檔不補。
> 邊界（R7 原文為準）：R7 L43「獨立需求母集與來源台帳、合法可用母集、實際取得、分析合格證據四者不可混用」——本表為**獨立需求母集**候選；producer、日期欄／PIT、權利狀態欄僅為該需求之屬性揭露，不等於「合法可用母集」「實際取得」或「分析合格證據」；L43「同需求多來源只計一次」「逐項唯一識別」本表**尚未落實**（以盤點號代替，M06、M25 等一列含多來源）；L43「不因缺漏縮分母」——已定義而無合法來源或無 producer 者仍列缺口；L46「非 UI Top-N、非已讀清單倒推」——本表不由 UI 顯示、已讀或 Top-N 倒推母集；持有域 `universe_not_independent`、缺持股 `as_of` 不假造；`evidence_id` 命名**未定**（下表 M／T 為本檔 §1／§2 之盤點引用號，**不是** evidence_id，不自創正式命名）。權利狀態欄逐字取自本檔 §1／§2 同列（皆未核／NV，含 DG-LIC HOLD 等，**不得讀作「已知來源＝可用」**），另引既有 `RIGHTS-PUSH-*`（BACKLOG；皆 OPEN）與 DEC-183（FinMind、Yahoo 不可再散布），**不新判**、不推定已核。
> PIT 欄（B1 S2 實讀）：B1 找不到「PIT 可證」的原始證據；M10、M11、M12、M14（另 M09 `ism_pmi`＝1、M13 `fed_funds`＝5 同屬 LAG 表項，僅補註、仍標未證）現僅有「自月底起算固定發布延遲日數（日曆天，LAG 表）」，非逐期官方發布時刻，**PIT 未驗證、不稱可證**；T01 **不在 LAG 表**（無 LAG 項，as_of＝末列資料日，賦值 `src/data/stock/stock_latest_ohlcv.py:495`、說明 :213；台北時區常數 :121-122），同樣 PIT 未驗證；全域無 `published_at` producer 賦值（`financial_period_adapter.py:228／491` 僅透傳驗證；FRED observations 無 realtime_start／vintage，僅 `macro_core.py:232` 查下次發布日；`macro_helpers.py:727-731` 自承 CPI 取最新修正值、PIT 鍵待 §7 對齊；§40·§2.3「FRED CPI 用 release_date」＝目標態）。其餘一律「未證」，不因「有日期欄」即稱 PIT（例：市場 macro_state `timestamp` 為寫入時刻非資料日；VIX F 路徑日期被丟；rf、財報、ETF 品質無日期欄——B1 轉錄）。缺 producer 八項：M05（§1 類別為原始；NewUI2 VIX 卡尚未提供，IA v2 有值）、M08、T18、T23–T27；原始證據見表後。

| 域 | 盤點ID | 資料項 | producer | 日期欄／PIT | 權利狀態（逐字取自 §1／§2 同列；不新判） | R／O／E（候選） |
|---|---|---|---|---|---|---|
| 總經 | M06 | 美國 10 年期公債殖利率 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A05 FRED 未登錄；Yahoo 無原文） | R（B 級，規則推導；`risk_radar.py:280` DGS10；是否入 Risk Cap 計分 NV；P1 S2 核證 c7619050274：Risk Cap 兩清單皆無 DGS10、R 無 A 級碼證，降 O 或加註「僅舊 UI 雷達消費、非 Risk Cap」候選、待 Q42）（P1 候選） |
| 總經 | M07 | 美元指數 DXY | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A04 Yahoo 無原文） | O（B 級，規則推導）（P1 候選） |
| 總經 | M08 | 殖利率差／利差 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | 未分類（已定義為 10Y−2Y＋無序列＝缺口列，不縮母集）（P1 候選） |
| 總經 | M09 | 台灣製造業 PMI | 未列缺口 | 有日期欄；PIT 未證（LAG 表 ism_pmi＝1 日，`shared/staleness.py:234`，僅補註） | 未核（R2:M02 OGDL1；取得合法性 NV） | R（A 級；`shared/risk_cap_policy.py:56-62` REQUIRED_CORE_INPUTS `ISM_PMI_or_OECD_CLI`＝台灣 PMI 當月；前月 `PMI_Prev_Month` 併入本項去重）（P1 候選） |
| 總經 | M10 | 國發會景氣對策信號 | 未列缺口 | 有日期欄；PIT 未驗證（LAG 表 ndc_signal＝27 日，`shared/staleness.py:238`） | 未核（R2:M03：FM-T／data.gov.tw 6099 NV；StockFeel／MacroMicro 無證據） | O（B 級，規則推導）（P1 候選） |
| 總經 | M11 | M1B／M2 年增率 | 未列缺口 | 有日期欄；PIT 未驗證（LAG 表 m1b_m2＝27 日，`staleness.py:241-254`；僅 1 個完整觀測點，:250-252 自承央行行事曆未核對） | 未核（R2:M04 CBC 無原文；OGDL v1 為搜尋摘要 INFERENCE） | m1b_yoy／m2_yoy＝O（A 級；`page_market.py:182-183`；`shared/risk_cap_policy.py:71` OPTIONAL_INPUTS `M1B_YoY_pct`／`M2_YoY_pct`，M1B／M2 腿 `shared/signal_thresholds.py:221` `M1B_M2_LEG_ENABLED=False`＝停用時報已停用、不計分）；gap＝E（A 級；`:184` 已停用不計分且為衍生）（P1 候選） |
| 總經 | M12 | 美國核心 CPI 年增率 | 未列缺口 | 有日期欄；PIT 未驗證（LAG 表 us_core_cpi＝13 日，`staleness.py:236`；CPI 取最新修正值） | 未核（R2:M01 FRED 未登錄） | O（B 級，規則推導）（P1 候選） |
| 總經 | M13 | Fed 利率 | 未列缺口 | 有日期欄；PIT 未證（LAG 表 fed_funds＝5 日，`shared/staleness.py:237`，僅補註） | 未核（R2:M10 FRED 未登錄） | O（B 級，規則推導）（P1 候選） |
| 總經 | M14 | 台灣出口金額年增率 | 未列缺口 | 有日期欄；PIT 未驗證（LAG 表 tw_export＝10 日，`staleness.py:235`） | NV（R2:M05 MOF／海關「既有文件未見記載」；FRED 未登錄） | O（B 級，規則推導）（P1 候選） |
| 總經 | M25 | USDTWD 新台幣匯率 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A08 Yahoo 無原文；FRED 未登錄） | O（B 級，規則推導）（P1 候選） |
| 市場 | M01 | 台股加權指數 日 K | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A01 Yahoo 無條款原文；DG-LIC HOLD） | R（A 級；`shared/risk_cap_policy.py:56-62` REQUIRED_CORE_INPUTS `Index_Below_MA5`）（P1 候選） |
| 市場 | M05 | VIX 恐慌指數 | 缺 producer | 有日期欄；PIT 未證 | 未核（R2:A06 Yahoo 無原文） | R（A 級；`shared/risk_cap_policy.py:56-62` REQUIRED_CORE_INPUTS `VIX_Index`）（P1 候選） |
| 市場 | M15 | 漲跌家數 ADL | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:A12 估算部分 Yahoo 無原文；TWSE-T） | O（A 級；BACKLOG DH-ADL-OPEN-NAN，估算 proxy）（P1 候選） |
| 市場 | M18 | 外資期貨淨口 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:C08 TAIFEX 僅一句無依據，不可引用） | R（A 級；`shared/risk_cap_policy.py:56-62` REQUIRED_CORE_INPUTS `Futures_Net_Short`）（P1 候選） |
| 市場 | M19 | 三大法人現貨淨買賣超 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:C01 TWSE-T；C03 FM-T） | O（B 級，規則推導）（P1 候選） |
| 市場 | M20 | 融資餘額 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:C05 TWSE-T／FM-T；備援站台無證據） | O（B 級，規則推導）（P1 候選） |
| 市場 | M21 | 選擇權 PCR | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:C10 同 C08） | O（A 級；`shared/risk_cap_policy.py:71` OPTIONAL_INPUTS `PCR`：缺照算、未評估須揭露）（P1 候選） |
| 市場 | M24 | 海外指數 3 序列 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A03 Yahoo 無原文） | O（B 級，規則推導）（P1 候選） |
| 市場 | M27 | 官方單日大盤資料 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:A10 OGDL1；DEC-231 僅「取得」授權；法律充分性 NV；DG-LIC HOLD） | O（B 級，規則推導）；DG-LIC HOLD「權利未核」不得當分析合格證據（P1 候選） |
| 市場 | M03 | 市場位階 | 自產（本機狀態） | 無日期欄（NV）；PIT 未證 | NV（R2:M12 記為本機自產、不適用第三方授權；其輸入各源權利另計；本檔不裁決） | R（分析證據；自產／衍生，不重複計原始輸入，GPT 14:56:30Z；P1 候選，B 級待證） |
| 市場 | M04 | Risk Cap／建議總持股水位 | 自產；risk_cap 為唯一 producer（P1 轉錄） | 無日期欄（NV）；PIT 未證 | NV（同 M03） | R（分析證據；自產／衍生，不重複計原始輸入，GPT 14:56:30Z；P1 候選，B 級待證） |
| 市場 | M16 | 旌旗指數 | 衍生 | 無日期欄（NV）；PIT 未證 | 同 M15：未核 | 衍生，不計獨立需求（§3.1 F）；R/O/E 隨上游（P1 候選；待裁） |
| 市場 | M17 | 總經健康評分 | 衍生 | 無日期欄（NV）；PIT 未證 | NV | 衍生，不計獨立需求（§3.1 F）；R/O/E 隨上游（P1 候選；待裁） |
| 市場 | M22 | 韭菜指數 | 衍生 | 有日期欄；PIT 未證 | NV | 衍生，不計獨立需求（§3.1 F）；R/O/E 隨上游（P1 候選；待裁） |
| 產業／資產 | T17 | 板塊資金流 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:C12 TWSE-T；TPEX 無原文） | O |
| 產業／資產 | T19 | 類股期間報酬 | 未列缺口 | 無日期欄（NV）；PIT 未證 | NV | O |
| 產業／資產 | T20 | 個股→產業對照表 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:A13 TWSE-T；TPEX 無原文） | R |
| 產業／資產 | T18 | 矩陣「基本面成長」「相對強弱」「估值」三欄 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | R（缺口） |
| 產業／資產 | T25 | 個股「趨勢」「產業」維度 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | R（缺口） |
| 標的 | T01 | 個股日 K 價量 | 未列缺口 | 有日期欄；PIT 未驗證（不在 LAG 表；as_of＝末列資料日，`src/data/stock/stock_latest_ohlcv.py:495`，說明 :213；台北時區常數 :121-122） | 未核（R2:A09 FM-T；Yahoo 無原文；本機 CSV 為使用者自備檔，R2:A16 未載授權） | R |
| 標的 | T06 | 個股季財報三表 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:F02 FM-T；備援 MOPS／Goodinfo 無原文／無證據） | R（PIT 阻礙） |
| 標的 | T10 | 配息歷史 | 未列缺口 | 有日期欄；PIT 未證 | 未核（R2:F04 FM-T／Yahoo 無原文） | O |
| 標的 | T11 | 近 20 日個股籌碼 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:C02 TWSE-T；C04 FM-T） | O |
| 標的 | T22 | 個股當日本益比 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:F05 TWSE-T；TPEX 無原文） | O |
| 標的 | T12 | ETF 折溢價 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:E02 FM-T；官方折溢價 NV） | E 或 O |
| 標的 | T13 | ETF 年化配息率 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（Yahoo 無原文；FM-T） | E 或 O |
| 標的 | T14 | ETF 同儕排名 | 未列缺口 | 無日期欄（NV）；PIT 未證 | NV | E 或 O |
| 標的 | T15 | ETF 品質 | 未列缺口 | 無日期欄（NV）；PIT 未證 | 未核（R2:E01 Yahoo 無原文；E03 SITCA 使用權利屬 DG-LIC NOT VERIFIED） | E 或 O |
| 標的 | T23 | 估值 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | 缺口；P1 未標 |
| 標的 | T24 | 個股風險指標 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | 缺口；P1 未標 |
| 標的 | T26 | OneBrain／研究解釋 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV | 缺口；P1 未標 |
| 持有 | T27 | 該標的是否持有 | 缺 producer | 無日期欄（NV）；PIT 未證 | NV（R2:X01 使用者資產；真 OAuth／持有／寫入仍原 Gate，R7 邊界段） | R PARTIAL／NV（缺口） |
| 反方風險 | （P1 未逐項列）；同 M04（risk_cap，唯一 producer） | 整域 | 只 risk_cap 有 producer（P1 轉錄） | NV（risk_cap `snapshot_ts` 為 B1 轉錄，PIT 未證） | 自產，NV（沿 M03／M04） | R（整域；候選） |

> M04 雙域引用（市場、反方風險）＝同一盤點號，非兩個證據。
> **R／O／E 分級僅表證據角色，≠資料權利已核；權利依 DG-LIC／G 權利條款另判**（權利欄仍以逐字取自 §1／§2 者為準）。
> **R／O／E 欄來源（AI2 轉 P1 唯讀候選，基準 main 70a36a92）**：A＝有碼證；B＝規則推導、僅候選，**不得寫成 R／O／E 定論**，契約標「候選／B 級待證」；M02 之 BIAS240＝O（A 級；`shared/risk_cap_policy.py:71` OPTIONAL_INPUTS `BIAS240_pct`）單列（衍生、不重複計其原始輸入 M01），其餘 M02 衍生欄上游為 M01；M29–M33 不補；M08 無定義無序列＝缺口列、不縮母集；M06 是否入 Risk Cap 計分＝NV。M08／M11 與 M31／T26 同序列判定見 §3.7。
> **缺 producer 八項原始證據（B1 實讀 origin/main 0c757fb；皆為 UI 端「尚未提供／未定義」佔位）**：M05 `src/services/ui2/real_canonical.py:623`（`_not_provided("vix",…)` 無取數；IA v2 有 producer＝`src/data/macro/macro_snapshot.py:171` fetch_vix_block，故缺口僅限 NewUI2）；M08 `real_canonical.py:625`（利差尚無正式定義，10Y-2Y／10Y-3M／M1B-M2 擇一）；T18 `src/ui/views/_target_blocks.py:100`（MATRIX_COLS）、`:118`（ZONE1_MISSING_DIMS「尚未建置」）；T23 `real_canonical.py:697`（lk_f1）、`:699`（lk_f2 EPS basis／PE 口徑）；T24 `_target_blocks.py:169-170`（RISK_BLOCK／RISK_PLACEHOLDER）；T25 `real_canonical.py:652-655`（dim_trend／dim_industry not_evaluated）；T26 `real_canonical.py:678`、`:701`、`_target_blocks.py:86`（AI_PLACEHOLDER）；T27 `real_canonical.py:664`（本頁不產生持股動作；持有需 Sheet）。「無 producer」之全域證明（src 內無任何呼叫端）B1 未逐項 grep＝NV，僅 M31／T26 檔頭自述 0 production caller（`market_lens.py`）。完整 file:line 日期語意盤點（A 市場／B 公司／C 總經）在 P1 的 #1665 批，可引用。
> **未歸域（P1 未列，本檔不補）**：M23、M26、M28–M33、T02–T05、T07–T09、T16、T21、T28。

### 3.6 逐欄需求身份與去重（B1 S2 草表；候選、非 SSOT、非第一順位 PASS）

> 來源：B1→C1（副本 O1）15:10Z 回報（AI2 轉錄；B1 僅引本檔 §1／§2 既有欄位，**本檔未沿 §1／§2 重驗**；§1／§2 沒寫＝NV，不推定）。回報所引盤點行號為 B1 讀取舊版之行號，2394d07e 後可能位移，**以盤點 ID 為準**。R／O／E 本表不補（§3.5 另列候選）。GPT 14:56:30Z 原則：①取得完整度按獨立需求計，不按 `DATA_REGISTRY` 76 筆，也不按舊「八項新鮮度總覽」（M33 僅接入狀態診斷）；②個股與 ETF 分開；③自產列＝衍生分析證據、不重複計其原始輸入；④R／O／E 本檔不補。

**去重與拆分結果（候選）**
- **性質（O1 c7590814130 S5）**：下列 60／68 為候選拆分計數，**含缺口／衍生／後設／自產，非取得完整度分母**；分母待 D1／GPT 核定後另列；不得依列數算比例。68 的分類小計（O1 重算，候選）＝原始 42＋缺口 11＋衍生 11＋後設 2＋自產 2。
- 61 列（M01–M33、T01–T28）→ 60 個需求 ID：僅 T28（市場位階／Risk Cap 同 M03／M04）併入 REQ-M03＋REQ-M04（§1／§2 載「同一事實、只計一次」「同一份事實三處顯示」）。
- 衍生列各保留獨立並標上游（不併）：M02→M01；M16→M15；M17→M16＋大盤評分；T02–T05→T01；T07–T09→T06。M27 的 TAIEX 欄為 REQ-M01 的 alt、Change 欄獨立，M27 不整列併。
- 一列多序列拆需求：M24 拆 3（^DJI／^IXIC／^SOX）；M26 拆 7（TSM ADR／MSFT／AAPL／GOOGL／NVDA／AMD／AVGO）；拆後總需求數 68（為拆分、非去重）。
- M06：^TNX 為 DGS10 的 alt（§1 同處理、Q5 同）→同一需求、來源登記 2 筆（若 D1 裁不同序列再拆）。M25：§1 該列只有 TWD=X 單一來源；FRED 只出現在權利欄「FRED 未登錄」、不是來源；「M25 一列含多來源」僅見於 §3.5 轉錄＝NV。
- 同序列多來源（同需求 ID、來源各自登記）：M01（Yahoo parquet＋3 alt）、M10（alt #46／#47）、M11（#44／#52）、M12（#2）、M14（#49–#51）、M19（BFI82U／li_latest／FinMind）、M20（MI_MARGN／li_latest／#71–#74）、M09（7 源賽跑）、M23（RSS 5 源）、T01（FinMind／本機 CSV／yfinance 鏈；僅個股，`fetch_etf_price`＝ETF 價量，個股與 ETF 分開，ETF 日 K 另列 ETF 需求＝待裁、本表尚未建列）、T06（alt #40／#42）。M15：主值為 ^TWII 反推估算（is_proxy）、精確值抓到才覆蓋，估算與精確是否算兩個序列待裁。
- 疑似同序列但依據不足、**不併、待裁**：M09／M10、M08／M11、M29／T25、M31／T26、T10／T13（registry #38／#63）、T22／T23（PE 口徑未定）。
- 個股／ETF／市場分組：個股＝T01–T11、T16、T20–T22；ETF＝T12–T15（T10 配息歷史標「357存股」、與 T13 同指 registry #38，是否同需求待裁，不併）；市場／產業＝M01–M27、T17、T19。

| ID | 標的／系列 | 級別 | 面向（頁） | 觀測窗 | 頻率 | 必要欄 | 來源／producer（B1 節錄，`src/` 下 file:line，箭頭＝呼叫鏈） | 需求ID |
|---|---|---|---|---|---|---|---|---|
| M01 | ^TWII 日K | 原始 | 市場頁 | 1/20/60(NewUI2)、TRADING_DAYS_PER_YEAR(IA v2) | 日 | date,open,high,low,close | real_feed.py:73/:87→market_twii_view_service.py:121→macro_cache_reader.py:338/:394→data_cache/twii_ohlcv.parquet；IA v2 _market_blocks.py:1183/:223；alt page_market.py:144、daily_checklist.py:65、FMTQIK TAIEX(M27) | REQ-M01 |
| M02 | 加權指數衍生(MA5/60/120/200、BIAS20/60/240、MA240) | 衍生 | 市場頁 | 5/60/120/200；20/60/240 | NV | NV | page_market.py:144；market_strategy.py:418；macro_refresh_service.py:178；_market_blocks.py:623 | REQ-M02(上游M01) |
| M03 | 市場位階 regime(單值) | 自產 | 市場頁+標的頁 | 單值 | 事件/每次刷新(R2:M12 轉錄) | regime+light+source 分支 | real_feed.py:119→allocation_service.py:343；page_today.py:2595；real_canonical.py:449/:647 | REQ-M03 |
| M04 | Risk Cap/建議總持股水位 | 自產/缺口 | 市場頁+標的頁 | 單值 | 同M03 | 核心齊全+現行規則版本 | real_canonical.py:598；page_today.py:2430→allocation_service.py:235 | REQ-M04 |
| M05 | ^VIX | 原始 | 市場頁 | NV | 日 | current,ma20,date,source | real_canonical.py:623(NewUI2 無取數)；macro_buckets.py:387；page_market.py:164←macro_snapshot.py:171 | REQ-M05 |
| M06 | US10Y FRED DGS10(^TNX alt) | 原始 | 市場頁 | NV | 日 | NV | real_canonical.py:624；macro_buckets.py:396；page_market.py:191←macro_snapshot.py:672（fetch_us10y_block）；alt daily_checklist.py:63、_market_blocks.py:235 | REQ-M06 |
| M07 | DX-Y.NYB | 原始 | 市場頁 | NV | 日 | NV | real_canonical.py:626；macro_buckets.py:401；daily_checklist.py:63←daily_data_fetchers.py:190 | REQ-M07 |
| M08 | 美債 10Y−2Y 利差(已定義；正式資料尚未提供) | 缺口 | 市場頁 | NV | NV | NV | real_canonical.py:625；無取數 | REQ-M08 |
| M09 | 台灣製造業PMI | 原始 | 市場頁 | NV | 月 | NV | macro_buckets.py:366；page_market.py:171←macro_snapshot.py:819（fetch_tw_pmi_block，7源） | REQ-M09 |
| M10 | NDC 景氣對策信號 | 原始 | 市場頁 | NV | 月 | score,signal | macro_buckets.py:356；page_market.py:174←macro_snapshot.py:867（fetch_ndc_block）；alt #46/#47 | REQ-M10 |
| M11 | M1B/M2 年增率 | 原始 | 市場頁 | NV | 月 | m1b_yoy,m2_yoy,data_month | macro_buckets.py:360；page_market.py:182-186←macro_snapshot.py:233 | REQ-M11 |
| M12 | 美國核心CPI YoY CPILFESL | 原始 | 市場頁 | NV | 月 | yoy,prev_yoy,date | macro_buckets.py:369；page_market.py:187-189←macro_snapshot.py:548（fetch_cpi_block） | REQ-M12 |
| M13 | FEDFUNDS | 原始 | 市場頁 | NV | 月 | current,prev,date | page_market.py:190-192←macro_snapshot.py:725（fetch_fed_funds_block） | REQ-M13 |
| M14 | 台灣出口YoY(海關) | 原始 | 市場頁 | NV | 月 | yoy,date,source | macro_buckets.py:376；page_market.py:178-180←macro_snapshot.py:1037（fetch_export_block def；B1 原記 :1053） | REQ-M14 |
| M15 | TWSE 漲跌家數 ADL | 原始 | 市場頁 | 逐日序列 | 日 | NV | macro_buckets.py:408；page_market.py:540←daily_data_fetchers.py:454 | REQ-M15 |
| M16 | 旌旗指數 | 衍生 | 市場頁 | 5日均 | NV | NV | macro_buckets.py:467；page_market.py:161；jingqi_calc.py:41 | REQ-M16(上游M15) |
| M17 | 總經健康評分 | 衍生 | 市場頁 | NV | NV | NV | macro_buckets.py:331 | REQ-M17(上游M16；另一上游「大盤評分」非盤點項) |
| M18 | TAIFEX largeTraderFutQry 外資期貨淨口 | 原始 | 市場頁 | NV | 日 | li_latest「外資大小」 | macro_buckets.py:415；page_market.py:198←leading_indicators.py:1174 | REQ-M18 |
| M19 | TWSE BFI82U 三大法人現貨淨買賣超 | 原始 | 市場頁 | NV | 日 | 外資/投信/自營 net | macro_buckets.py:484；page_market.py:362←daily_data_fetchers.py:394；alt li_latest、FinMind TotalInstitutionalInvestors | REQ-M19 |
| M20 | TWSE MI_MARGN 融資餘額(大盤) | 原始 | 市場頁 | NV | 日 | 純量 | macro_buckets.py:433；page_market.py:574←daily_data_fetchers.py:674；alt li_latest、#71–#74 | REQ-M20 |
| M21 | 選擇權 PCR(識別未定) | 原始 | 市場頁 | NV | NV(R2:C10 同C08=日) | NV | page_market.py:198←leading_indicators.py:1174 | REQ-M21 |
| M22 | 韭菜指數(來源NV) | 衍生 | 市場頁 | NV | NV | NV | page_market.py:198 | REQ-M22 |
| M23 | RSS 系統性風險新聞則數 | 原始 | 市場頁 | 每源≤3、共5則截斷後計數 | 事件 | NV | macro_buckets.py:491；section_inputs.py:105 | REQ-M23 |
| M24 | ^DJI/^IXIC/^SOX | 原始 | 市場頁 | NV | 日 | close | daily_checklist.py:63；_market_blocks.py:235 | REQ-M24(拆3) |
| M25 | TWD=X USDTWD | 原始 | 市場頁 | NV | 日 | NV | daily_checklist.py:65；page_market.py:354 | REQ-M25 |
| M26 | TSM ADR、MSFT、AAPL、GOOGL、NVDA、AMD、AVGO | 原始 | 市場頁 | NV | 日 | close | daily_checklist.py:67；page_market.py:559 | REQ-M26(拆7) |
| M27 | TWSE FMTQIK 官方單日大盤(TAIEX,Change) | 原始 | 市場頁 | 單日 | 日 | TAIEX,Change | app_ui2.py:106-108；official_market_day_service.py:313←twse_openapi_client.py:354；twse_market_day.py:65；official_market_day.py:161 | REQ-M27(TAIEX欄為M01 alt) |
| M28 | 結論句/風險摘要/警示 | 後設 | 市場頁 | NV | — | NV | real_canonical.py:641-642；page_market.py:617；page_today.py:2662 | REQ-M28 |
| M29 | 台股/國際趨勢結論(尚未定義) | 缺口 | 市場頁 | NV | NV | NV | real_canonical.py:652；_market_blocks.py:810一帶 | REQ-M29 |
| M30 | 研究中三項 | 缺口 | 市場頁 | NV | NV | NV | page_market.py:131 | REQ-M30 |
| M31 | OneBrain Outlook/分析 | 缺口 | 市場頁 | NV | NV | NV | real_canonical.py:631；_market_blocks.py:958 | REQ-M31 |
| M32 | 與前版比較變化 | 缺口 | 市場頁 | NV | NV | NV | vm_common.py:47 | REQ-M32 |
| M33 | 「已接入K/固定八項」計數 | 後設 | 市場頁 | NV | — | twii,foreign_flow,margin,m1b_m2,pmi,sector_flow,regime,fundamental | real_canonical.py:869；data_page.py:46 | REQ-M33(診斷，非分母) |
| T01 | 個股日K OHLCV | 原始 | 標的頁 | 近約400日曆日(FinMind DEFAULT_LOOKBACK_DAYS) | 日 | OHLCV | stock_latest_ohlcv.py:106/:402←stock_local_lookup_service.py:725；:573←stock_local_ohlcv.py:269；dividend_station_service.py:672/:751 | REQ-T01 |
| T02 | MA20、MA240 | 衍生 | 標的頁 | 20/240 | NV | NV | local_lookup_result.py:166←stock_research_facts.py:384 | REQ-T02(上游T01) |
| T03 | MA5/60/120、RSI14 | 衍生 | 標的頁 | 5/60/120/14 | NV | NV | local_lookup_result.py:146；stock_research_evidence.py:103 | REQ-T03(上游T01) |
| T04 | 乖離20、量比5、支撐、壓力 | 衍生 | 標的頁 | 20/5 | NV | NV | local_lookup_result.py:166/:305 | REQ-T04(上游T01) |
| T05 | 乖離與RSI過熱評估 | 衍生 | 標的頁 | NV | NV | NV | local_lookup_result.py:156 | REQ-T05(上游T01) |
| T06 | 個股季財報三表 | 原始 | 標的頁 | 季 | 季 | 損益/資產負債/現金流 | dividend_station_service.py:672；real_canonical.py:649；alt #40/#42 | REQ-T06 |
| T07 | 財報體檢 | 衍生 | 標的頁 | NV | NV | score_pct,grade,headline,fail_items | page_inspect.py:1020/:1093 | REQ-T07(上游T06) |
| T08 | 跨季財報趨勢文字判讀 | 衍生 | 標的頁 | NV | NV | NV | _target_blocks.py:164-165/:1326 | REQ-T08(上游T06) |
| T09 | 毛利率/營益率/安全邊際 | 衍生 | 標的頁 | NV | NV | NV | page_inspect.py:1209/:1248 | REQ-T09(上游T06) |
| T10 | 個股配息歷史(357存股) | 原始 | 標的頁 | 年 | 年 | 配息紀錄+現價 | page_inspect.py:1352/:1399；real_canonical.py:650 | REQ-T10 |
| T11 | 個股近20日籌碼 | 原始 | 標的頁 | 近20日 | 日 | 法人買賣超+成交量 | page_inspect.py:1496/:1553→stock_chips_service.py:277；_target_blocks.py:1073；real_canonical.py:651 | REQ-T11 |
| T12 | ETF 折溢價 | 原始(ETF) | 標的頁 | NV | 日 | 折溢價 | page_inspect.py:1616/:1651→dividend_station_service.py:943 | REQ-T12 |
| T13 | ETF 年化配息率 | 原始(ETF) | 標的頁 | 年 | 事件 | 配息序列 | page_inspect.py:1651→dividend_station_service.py:913 | REQ-T13 |
| T14 | ETF 同儕排名 | 原始(ETF) | 標的頁 | 1/3/6…月 | 日 | 同儕分位 | page_inspect.py:1651→dividend_station_service.py（`FAILED_PEER` :795；腿呼叫行 NV） | REQ-T14 |
| T15 | ETF 品質(費用/AUM/Beta/殖利率CV/夏普/3年年化/成立年數) | 原始(ETF) | 標的頁 | 單點 | 日 | ETF 資訊 | page_inspect.py:1616 | REQ-T15 |
| T16 | 個股中文名稱 | 原始 | 標的頁 | NV | 事件 | NV | page_inspect.py:1093；stock_names_fetcher.py | REQ-T16 |
| T17 | 各產業法人累計淨流入(板塊資金流) | 原始 | 標的頁 | 近WINDOW_X日 | 日 | 法人淨流入 | _target_blocks.py:868→page_find.py:1434→sector_flow_service.py:88→reader.py:140；real_canonical.py:668 | REQ-T17 |
| T18 | 矩陣：基本面成長/相對強弱/估值 | 缺口 | 標的頁 | NV | NV | NV | _target_blocks.py:100/:118/:573 | REQ-T18 |
| T19 | 類股期間報酬(熱力圖) | 原始 | 標的頁 | period_label | 日 | 期間報酬 | sector_heatmap_service.py:56→etf_sector_service.py:24；page_find.py:1791 | REQ-T19 |
| T20 | 個股→產業對照表 | 原始 | 標的頁 | 靜態 | 事件 | 代號,產業 | target_industry_service.py:38 | REQ-T20 |
| T21 | 選股候選與綜合分(全市場候選池) | 原始 | 標的頁 | 即時掃描 | 月/季 | 綜合分 | page_find.py:1228→fundamental_screener_service.py:480；_target_blocks.py:1091；real_canonical.py:669 | REQ-T21 |
| T22 | 全市場個股當日本益比 | 原始 | 標的頁 | NV | 日 | 本益比 | page_find.py:1182 | REQ-T22 |
| T23 | 估值(EPS basis/PE口徑)、基本面明細(口徑未定) | 缺口 | 標的頁 | NV | NV | NV | real_canonical.py:697/:699 | REQ-T23 |
| T24 | 個股風險指標 | 缺口 | 標的頁 | NV | NV | NV | _target_blocks.py:169-170 | REQ-T24 |
| T25 | 個股「趨勢」「產業」維度(尚未定義) | 缺口 | 標的頁 | NV | NV | NV | real_canonical.py:652-655 | REQ-T25 |
| T26 | OneBrain/研究解釋 | 缺口 | 標的頁 | NV | NV | NV | real_canonical.py:678/:701；_target_blocks.py:86 | REQ-T26 |
| T27 | 該標的是否持有 | 缺口 | 標的頁 | NV | — | NV | real_canonical.py:664 | REQ-T27(持有證據需Sheet，本頁不讀) |
| T28 | 市場位階/Risk Cap(同M03/M04) | 自產 | 市場頁+標的頁 | 見M03/M04 | 見M03/M04 | 見M03/M04 | real_canonical.py:647 | 併入REQ-M03+REQ-M04 |

> NV 統計（61 列）：標的／級別／來源／需求 ID＝0；面向六域細分 §1／§2 未載＝61 列 NV（頁面別有填）；觀測窗 NV 38 列；頻率 NV 22 列；必要欄 NV 30 列。
> 缺口列「無 producer」現行檔證（B1 grep 實證）：M31／T26 OneBrain＝`src/services/ui2/market_lens.py`、`onebrain_shadow.py` 在 `src/scripts/app*.py` 內無任何 production importer（`onebrain_holdings_adapter.py` 僅被自己引用）；M08 利差＝`src/shared` 內無 10Y-2Y／10Y-3M／DGS2／T10Y2Y 取數（僅 `flow_engine.py:283` HYG／LQD 信用利差＝不同定義、`tab_edu.py` 教學文字）；M05 VIX＝NewUI2 無取數（`real_canonical.py:623`）但 IA v2 有 producer（`macro_snapshot.py:171`，呼叫 `macro_trio_orchestrator.py:74／79`）；M29／M30／M32／T18／T23–T25／T27 僅 UI 佔位字串，未逐項 grep 全域＝維持 NV。
> 本草表尚待 D1／O1 核、GPT 最終驗收；「面向」欄為 §1／§2 所載頁別，六域（R7 §6 L56）細分未載；尚未落實正式 `evidence_id`。

### 3.7 疑似同序列六組判定與 ETF 獨立需求候選列（B1 15:31Z 讀碼證據；候選、非 SSOT、非第一順位 PASS）

> 來源：B1→C1 15:31Z（AI2 轉錄；GPT c7581270667 15:24Z 要求）。唯讀讀碼、未連外；registry id＝`DATA_REGISTRY` list index，B1 抽核 #1／#14／#38／#43／#45–47／#63–66 屬實，其餘 file:line 由唯讀查證代理列出、B1 未逐一重驗（本檔更未重驗）；行號基準同 §3.6，**以函式名／盤點 ID 為準**。全為候選，正式分母與必要性仍 None，待 D1／O1 核、GPT 驗收。

**一、§3.6「疑似同序列、待裁」六組之判定（候選）**

| 組 | 判定 | 依據（B1 讀碼） |
|---|---|---|
| M09 vs M10 | **不同序列** | M09＝`macro_snapshot.py:819` `fetch_tw_pmi_block`（CIER，registry #1）；M10＝`macro_snapshot.py:867` `fetch_ndc_block`（score＋signal，#45／#46／#47）；session 鍵 `ism_pmi`（`page_market.py:171-173`）≠ `ndc_signal`（:174-177）；`real_canonical.py:627` UI 自述「台灣PMI與景氣燈號意義不同」 |
| M08 vs M11 | **FACT：現況不可併**（P1 唯讀，基準 70a36a92；B1 資料身份覆核見下）；M08 已定義為美債 10Y−2Y 利差，正式資料尚未提供（GPT c7581270667 21:45Z；與 M11 分立） | M08 無 producer、無序列（`real_canonical.py:625`）；①10Y-2Y 無 producer；②10Y-3M 僅 `macro_core.py:1713／:1724` 純函式，production 呼叫點 0（B1 覆核：scripts 無、tests 有，僅數學／守衛；repo 無 DGS2／T10Y2Y／DGS3MO／T10Y3M／TB3MS 取數，僅 `tab_edu.py:362` 教育文案／註解提及，另 `src/data/macro/macro_core.py:1731` docstring 提及 TB3MS（非取數）；行號核於 06cf7cbe）；①②皆與 M11 不同序列；M1B−M2＝M11 衍生欄 gap（`macro_snapshot.py:256-282` 已輸出，`page_market.py:182` 標「已停用（不計分）」，不計分）——**M08 不採 M1B−M2**（GPT 裁），故 M08 與 M11 分立；10Y−3M 另列、不與 10Y−2Y 混；M11＝`macro_snapshot.py:233`（#43）。**M11 producer 鏈（B1 FACT，基準 70a36a92）**：`macro_snapshot.py:234` `fetch_m1b_m2_block`→`tw_macro.py:550` `fetch_cbc_m1b_m2`（CBC ms1.json→EF15M01）→FRED MYAGM1TWA189S／MYAGM2TWA189S→IMF DataMapper（年頻）→^TWII 代理（只顯示不計分）；gap＝round(m1b_yoy−m2_yoy,2) 百分點、月頻單點 data_month、無歷史序列、無 published_at；CBC 線上命中層 NV（FRED 層取數風險僅記 BACKLOG `RIGHTS-PUSH-FRED`，FRED 權利 HOLD 下不查）。 |
| M29 vs T25 | **不同序列**（層級不同；皆未定義、皆無 producer） | M29 市場級（`_market_blocks.py` `TREND_DEFINITION_NOTE`「尚未定義」）；T25 個股級 dim_trend／dim_industry（`real_canonical.py:652-655` not_evaluated＋TEXT_NOT_DEFINED）；欄位口徑兩邊 NV。注意：§1 M29 引 `real_canonical.py:652` 與 T25 的 :652-655 為同一段 dim_trend，M29 市場側行號未獨立驗到＝NV，待複核 |
| M31 vs T26 | **NV**（現不併） | 皆無 producer／輸出序列（`market_lens.py`、`src/services/onebrain_shadow.py` 皆 0 production caller；adapter 無 production importer）；同用 `_R_STAGE_G`（`real_canonical.py:631` 市場槽）。**T26 分列兩槽**：標的頁頁底 `:677-678` 與查一檔 lk_f3 `:700-701`；**裁（GPT c7581270667 21:45Z）**：M31／T26 為同一 OneBrain 核心、不同頁級投影，各自記證據／分析完成狀態；不合成一個頁級結果、不按兩槽重複計原始取數分母；T26 頁底（`:677-678`）＝唯一正式分析槽，lk_f3（`:700-701`）僅既有靜態／確定性摘要或指向頁底，不得新增第二 AI 分析／caller；盤點分列「功能／分析需求」與「原始資料需求」；資料身份（B1 FACT）：`real_canonical.py:630-631／:677-678／:700-701／:721-722／:762-763` 五槽全為 `_not_provided(…, _R_STAGE_G)`（`_R_STAGE_G`＝:611「此功能尚未開放」）；`market_lens.py`、`onebrain_shadow.py` production importer 0；無 producer→consumer 實線 |
| T10 vs T13 | **不同序列** | T10 個股＝`valuation_service.py:164` `get_stock_dividends`→`app_stock_fetchers.py:201` `fetch_dividend_data`（FinMind REST→SDK→yfinance→TWSE TWT49U；TaiwanStockDividend :247、TWSE :331），消費 `page_inspect.py:1399` 近 5 年平均；T13 ETF＝`etf_fetch.py:419／429` `yf.Ticker().dividends`（provenance `Yahoo:{ticker}:dividends`），再 `dividend_station_service.py:906-917`（`fetch_etf_dividends` 呼叫 :906-907，TTM 365 天加總 :916-917） 取 TTM 加總÷現價；producer、來源、窗（5 年平均 vs TTM）皆不同。**registry 對應修正建議**：#38＝TaiwanStockDividend（`data_registry.py:293`）只對應 T10 第一腿；ETF 配息路徑不呼叫 FinMind 配息，故 T13「#63／#38 擇一」兩者皆不準（#63＝ETF K 線 :476、#64＝`Ticker.info` :481，皆非 `.dividends`）；**yfinance ETF `.dividends` 無 registry 條目＝登記外 NV** |
| T22 vs T23 | **不同序列** | T22＝`valuation_service.py:85` `get_pe_name_maps`→`yield_pe_fetcher.py:248`（上市 BWIBBU_d :58＋上櫃 TPEX peratio :59；PE≤0 不入 map），消費 `page_find.py:1182`；registry #14 只涵蓋 TWSE 腿，TPEX 腿無條目＝NV；T23＝`real_canonical.py:697／699` 口徑未定、無 producer，不能視為同欄 |

**二、ETF 獨立需求候選列（與個股分開；僅列有消費端者）**

| ID | 面向（資料） | 級別 | 觀測窗 | 頻率 | 必要欄 | producer | 消費端 | §1／§2 狀態 |
|---|---|---|---|---|---|---|---|---|
| E1 | ETF 日 K 價量（yfinance auto_adjust=True；registry #63） | 原始 | 依 caller：5y（戰情室／同組比較）、1y（etf_calc／組合）、2y（smart）、5d（匯率），底層抓 max（`etf_fetch.py:242`） | 日 | Close（還原）、Volume、日期索引 | `etf_fetch.py:342` `fetch_etf_price`（:277、快取 :242／:299） | `dividend_station_service.py:830`；`etf_calc.py:119／1113-1114／552`（`calc_avg_volume_20d`）；`etf_tab_single.py:126`；`etf_tab_grp_compare.py:75`；`etf_tab_smart.py:36` | **候選新增**（§1／§2 僅 T01 個股列） |
| E2 | ETF 配息序列（含 TTM 年化率、殖利率 CV） | 原始（序列）／衍生（年化率、CV） | TTM 365 天（`dividend_station_service.py:916-917`）；CV 窗 `etf_quality.py:109` | 事件（除息） | 除息日索引、每單位配息 | `etf_fetch.py:430`（:419） | `dividend_station_service.py:906-917`（`fetch_etf_dividends` 呼叫 :906-907，TTM 365 天加總 :916-917）；`etf_quality.py:187`；`etf_calc.py:122`；`grape_ladder.py:50／68／87`；`etf_tab_single.py:127`；`etf_tab_portfolio.py:335／1279` | 已列 T13（registry 對應需修，見上 T10 vs T13） |
| E3 | ETF 折溢價（NAV；#65 TaiwanETFNetAssetValue、#66 TWSE ETF/v1） | 原始（NAV）／衍生（折溢價%） | 單日（NAV 與市價須同日；歷史 days=10／35） | 日 | NAV、市價、同日日期、premium_pct | `etf_fetch.py:1106` `fetch_etf_nav_history`（含 FinMind／TWSE／yfinance navPrice 等 5 段＋過舊兜底 :1137-1141）；:975 `fetch_etf_official_premium`；`etf_calc.py:376` | `dividend_station_service.py:930-937`；`etf_tab_single.py:566`；`etf_calc.py:420／436` | 已列 T12（官方折溢價實際可抓性未驗＝NV） |
| E4 | ETF AUM／費用率／Beta（yfinance `.info`；費用率 SITCA→元大→yfinance；#64） | 原始 | 單點（最新） | 日（`.info`）；SITCA 節奏 NV | totalAssets、beta／beta3Year、expenseRatio | `etf_fetch.py:473`（:485）、:499、:897 | `etf_quality.py:183-187`；`etf_calc.py:569／657`；`etf_tab_single.py:145`；`dividend_station_service.py:953`（`compute_etf_quality`） | 已列 T15 |
| E5 | ETF 持股／成分（名稱→權重%） | 原始 | 單點（最新） | NV（無 as-of 欄） | 成分名稱、權重 | `etf_fetch.py:676`（yfinance `funds_data` :700；台灣 Yahoo :570） | `etf_tab_portfolio.py:935`；`etf_render.py:508`；`etf_calc.py:911-1013`；`etf_smart_analysis.py:155` | **候選新增**（§1／§2 無；registry 無條目＝NV） |
| E6 | ETF 同儕比較（3M／6M／1Y 報酬分位、同儕中位） | 衍生（輸入同儕日 K） | 63／126／252 交易日；抓 2y | 日 | 目標＋同儕 Close（Adj）、percentile、peer_median | `etf_calc.py:817`；`etf_categories.py:98／120`；`etf_fetch.py:1579` `fetch_etf_peer_history` | `dividend_station_service.py:959-960`（`_fetch_peer_ranks` :965）；`etf_tab_smart.py:42` | 已列 T14（registry 無條目＝NV） |
| E7 | ETF 夏普所需報酬序列＋rf（美國 FEDFUNDS） | 衍生／原始（rf） | 序列同日 K 窗；rf 取當期 | 日（etf_calc）／週（戰情室 sharpe_weekly） | Close 報酬、年化 rf%（rf 與 M13 同序列只計一次；rf 缺值時 `etf_calc` 退 fallback 5.33，證據層須揭露「rf＝fallback」，沿 XV-M5；P1 c7619050274） | `etf_calc.py:844` `calc_sharpe`；`etf_scoring_service.py:17` `ensure_etf_rf_injected`→`macro_snapshot.fetch_fed_funds_block`→`etf_calc.py:67／85`（fallback `ETF_SHARPE_RF_FALLBACK_PCT`） | `dividend_station_service.py:890-902`（`ensure_etf_rf_injected` :890、`sharpe_weekly` :902）；`etf_tab_grp_compare.py` | 夏普含於 T15；**rf 候選新增**（§1 M13 為 FEDFUNDS 但未標 ETF 用途）。rf 口徑（USD FEDFUNDS 套台股 ETF）由 PR #1659 Q27 以 provenance fail-closed 處理（TWD 標的不評級；該 PR 未合），屬 AI2 裁示事項，本檔不判 |
| E8 | ETF Beta 基準（自算 Beta／追蹤誤差） | 原始（基準 0050.TW／^GSPC 日 K；P1 S2 c7619050274：`0050.TW` 為 E1 標的實例不另計面向，`^GSPC` 不在 `INTL_MAP`、非 M24，列獨立需求候選，NV、待 Q42） | 日報酬重疊 ≥60 日；1y／5y | 日 | 基準 Close | `etf_calc.py:893` `auto_detect_benchmark`、:865 `calc_beta`、:789 `calc_tracking_error`、:1156 `_auto_bench_for_etf` | `etf_tab_single.py:116／129／151`；`etf_tab_grp_compare.py:88-90`；`etf_tab_portfolio.py:1179` | **候選新增**。Beta 有兩套（yfinance `.info` beta：`etf_quality.py:185`；自算 `calc_beta`：`etf_tab_single.py:151`），是否同序列 NV，不併 |
| E9 | 類股期間報酬（熱力圖） | 原始 | UI 1 日／5 日／1 月／3 月 | 日 | 各 ticker 區間報酬% | `etf_fetch.py:1393`；`etf_sector_service.py:24` | `sector_heatmap_service.py:56`；`etf_render.py:726`；`page_find.py:1791` | 已列 T19 |

> NV：T12–T15 資料日欄沿用 §1／§2「EtfReadout 無日期欄」未重驗；持股頻率／時點；官方折溢價實抓；M08 與 M31／T26 之**正式來源／實例／接線**尚未核（方向已裁：M08 已定義為美債 10Y−2Y（正式資料尚未提供）、M31／T26 同核心不同投影，GPT c7581270667；非待問）；M29／T25 口徑；yfinance 實抓未驗（全為讀碼）。P1 R／O／E 候選（B 級待證）：E1＝R（B 級）；E2–E9＝O（E7 的 rf 口徑＝Q27(ii) HOLD；E9＝T19）。ETF 需求（E1–E9）獨立於個股需求計（GPT 14:56:30Z「個股與 ETF 分開」）；與 §3.6 T12–T15 的對應見「§1／§2 狀態」欄，是否取代 T12–T15 列＝待裁；T01 僅個股，ETF 日 K＝E1。

---


**三、OneBrain 頁級契約（候選；GPT c7581270667 21:45Z；供 A1 T26／lk_f3 Draft 對齊；非定稿，UI 文案若需改只列「Copy Gate 候選」）**

1. M31（市場頁）與 T26（標的頁）為**同一 OneBrain 核心、不同頁級投影**：各自記證據／分析完成狀態；不合成一個頁級結果；不按兩槽重複計原始取數分母。
2. T26 頁底（`real_canonical.py:677-678`）＝**唯一正式分析槽**；查一檔 lk_f3（`:700-701`）僅可放既有靜態／確定性摘要或指向頁底，**不得新增第二 AI 分析／caller**。
3. 盤點分列「功能／分析需求」與「原始資料需求」兩類，後者以原始資料為母集、不隨頁級槽位增減。
4. 現況（B1 c7609939483 讀碼盤點，基準 main cac839c8，O1 c7609957576 核實屬實；皆候選、不新增 schema）：五槽（`real_canonical.py` :631 市場、:678 標的頁底、:701 lk_f3、:722 持股、:763 我的頁底）全為 `_not_provided(…, _R_STAGE_G)`，實際讀取＝0；OneBrain 核心 producer 鏈（`market_lens.py`、`decision_digest_*`、`onebrain_shadow.py`、`onebrain_holdings_adapter.py`）皆 0 production caller；本契約不改現況。
5. M31／T26 契約宣告輸入（非現讀）：M31＝`build_market_lens`（`market_lens.py:192`）本體只讀 `snap.regime`（`regime_error` 僅 docstring、本體未讀；O1 NIT）；`regime_as_of`／`regime_is_stale` 呼叫端恆 None、無來源（NV）。T26＝`build_decision_digest`（`decision_digest_builder.py:645`）之 macro_state（regime／light／health／exposure_limit_pct／risk_cap_disclosure）、allocation、station_rows、holdings_rows＋holding_keys 與各 SourceStamp。跨頁共享僅 regime，以盤點號為單位只計一次，前提＝digest `macro_state` 與 `snap.regime` 同源（digest 側尚無 production producer，同源性 NV）；其餘（light／health／Risk Cap／station_rows／holdings）為 T26 獨有，其原始需求已在各自既有盤點號內、OneBrain 不另造。計數單位＝原始資料需求（盤點號）；OneBrain 分析需求另列；`expected_count=None`。缺口（不自造對映）：M31 證據 ID（`ev.market.*` 六個，`market_lens.py:54-59`）與 T26 事實 ID（`market.*`）為兩套命名空間、無對映表。持股為私資料、不得外送、無 production producer。
6. ④ 段映射（P1 04:34Z 候選，NV 待核）：Digest 四段 market／risk_cap／holdings／actions 之 used 判定見 `decision_digest_assembly.py:333-357`；M31 僅覆蓋 market 段之 regime 一個事實，以四段比例當 M31 分析完整度＝分母含非其投影之段；R7 §6 六域中產業／資產、標的、反方風險三域 Digest 無任何輸入（是否由 station_rows 間接覆蓋未逐欄核＝NV）；④「應讀／已讀」計數須以同一盤點號去重（regime 在 M31 與 T26 只算一次）；as_of／published_at 無 producer 為同源缺口。SPEC 目前無 OneBrain 專節，故未於 SPEC 另立（AI2 裁：SPEC 不另立 OneBrain 節、不複寫；頁級契約唯一本文＝本節三）。


**四、M08（美債 10Y−2Y）候選來源（B1 讀碼／AI2 轉錄；候選；M08 維持「尚未提供」）**

| 方案 | 內容 | 判定 |
|---|---|---|
| A | 美國財政部 Daily Par Yield Curve，**同列取 10Y、2Y 兩腿**（同觀測日同口徑） | 推薦候選 |
| B | FRED `T10Y2Y` | 權利 HOLD，不採（見 BACKLOG `RIGHTS-PUSH-FRED`） |
| C | 同列兩腿相減（A 之計算方式）；**不跨源拼腿** | 計算規則 |

`home.treasury.gov` 於本 session 網路不可達＝來源可得性、授權與格式 NV；是否放行取數屬**本人決策包**。未核來源／日期／權利／公式及風控 Gate 前，M08＝尚未提供、不入正式分數。


**五、P1 母集三類與 M31／T26 殘留、錨點漂移（P1 唯讀離線盤點，基準 main f56c5403；全為候選、B 級＝讀碼推論；evidence_id 命名未定，仍用盤點號；各項 R／O／E＝**P1 未標**）**

1. **A 孤兒（§3.5 manifest 未歸域）**：M02、M23、M26、M28、M29、M30、M32、M33、T02–T05、T07–T09、T16、T21、T28。P1 分類建議：①衍生不計獨立需求＝M02（BIAS240 除外＝O）、T02–T05、T07–T09、T28（＝M03／M04 同一事實）；②後設＝M28、M33；③原始但未標 R／O／E＝M23（新聞則數）、M26（美股科技 7 序列）、T16（中文名稱）、T21（選股候選，`real_canonical.py:669` 未開放）；④缺口＝M29、M30、M32（不縮母集）。
2. **B 重複／同事實**：M03＝M04 域雙引＝T28（同一事實只計一次）；M31＝T26 同核心（T26 兩槽）；M01 與 M27（TAIEX alt）；M06 兩序列同需求（FRED DGS10 vs `INTL_MAP` `^TNX`，`daily_checklist.py:63`）；M07／M24 共用 `INTL_MAP`、M25 `TW_MAP:65`、M26 `TECH_MAP:67` 同走 `fetch_single`（`daily_data_fetchers.py:191`）＝同一取數管線不同序列（不併）；M09 的 `PMI_Prev_Month` 併入 M09（`risk_cap_policy.py:56`）；T06→T07／T08／T09 同源衍生；T12–T15 vs ETF E1–E9 待裁（§3.7 二）。跨檔 ID 命名碰撞：`FINAL_UI_CAPABILITY_MAP_2026-11-02.md:91`、`NEWUI2_CAPMAP_3COL_2026-11-10.md:25／59-69／205`、`ME_PAGE_DRAFT_2026-10-25.md:257` 的「M08／M11」是另一套（核心指標卡／ME 頁自動綁定），引用本盤點須標「R7_S10 盤點號」。
3. **C 無來源**：M05（NewUI2 缺；IA v2 有 `macro_snapshot.py:172`）、M08、M29、M30、M31、M32、T18、T23、T24、T25、T26、T27（皆 `_not_provided`／placeholder）。
4. **M31／T26 殘留（FACT；非 caller，屬命名／VM 殘留；不改碼）**：無第二 AI caller——`onebrain_shadow`（唯一 importer 為自身與測試）、`market_lens`、`onebrain_holdings_adapter` 皆 0 production importer，lk_f3 僅 `real_canonical.py:700-701` 的 `_not_provided`。殘留：a. `real_canonical.py:699-701` VM 仍有 section `lk_research`「🤖 研究解釋」（未渲染：`html.py:802`、`tests/test_ui2_local_lookup_result.py:335／350` 斷言不畫 🤖；`test_ui2_p3_evidence_preservation.py:159`、`tests/fixtures/ui2_scenarios.py:110` 釘 key 存在）；b. `shared/ui2_contract/local_lookup_result.py:94／:320` `research_text=TEXT_RESEARCH_DISABLED`（「🤖 研究解釋：尚未啟用 ⬜」，未渲染；tests :85／:409 釘值）；c. `NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md:111` T-14 仍把 `lk_research`／`lk_f3` 列為待渲染 BLOCKED（已依 AI2 裁於該列改述）。**AI2 裁（既有規則解釋）**：上述殘留非 caller、未渲染（不在 SHOWN_FOLDS），依 PROJECT_RULES 第 39 節（無實際 bug 不動工）不動碼；正式分析槽＝T26 頁底（GPT c7581270667），lk_f3 僅靜態／決定性摘要或指向頁底、無第二 AI caller；契約測試＝#1684。持有（`:720-721` onebrain／ob_f）、我的（`:762-763` onebrain_f，另 `:754` digest_f）＝同一 OneBrain core 的頁級投影，各頁不得自有 caller；OneBrain real caller HOLD 解除前維持 `not_provided`（`_R_STAGE_G`）；canonical ID 規則＝core ID＋頁投影後綴，具體表待 B1／P1 於 #1683 後對齊再補（NV）。
5. **M08 現況文案過時、待 Copy Gate**：`real_canonical.py:625`「（10Y-2Y／10Y-3M／M1B-M2 擇一，待定義）」與 GPT 21:45Z 裁（M08 已定義為美債 10Y−2Y，正式資料尚未提供）不一致；屬客戶可見字串，只列 Copy Gate 候選（AI2 併入業主包），不改碼、不定稿。
6. **錨點漂移（P1 於 f56c5403 親核；本檔 §1／§2／§3.6／§3.7 引用處已依下列校正，仍以函式名為準）**：`macro_snapshot.py` fetch_cpi_block 544→549、fetch_us10y_block 668→673、fetch_fed_funds_block 721→726、fetch_tw_pmi_block 814→819（§3.7 引 :818）、fetch_ndc_block 862→867（§3.7 引 :866）、fetch_export_block 1053→1038；`real_feed.py` M01 卡 `_read_twii` 63→73（:63 現為 `_red_error_type`）、日 K `_read_twii_kbar` 87→99；M03 應為 `_read_regime` 119-131（原引 :107 是 kbar 呼叫）；`macro_cache_reader.py` `load_twii_close` 291→338、`load_twii_ohlc` 346→394／441（同名 def 兩處＝重複定義，394 為 wrapper 或 stub NV）；`leading_indicators.py` build_leading_indicators 1122→1174（路徑 `src/data/macro/`）；`dividend_station_service.py` `_fetch_stock_metrics` 625→672；`FAILED_DIVIDEND／PREMIUM／PEER` 746-748→793-795；ETF 腿約 :913／:943。
7. **M15 ADL 代理（B1 22:43Z 讀碼；C1 已核錨點；R／O／E＝B 級待證、未標定論）**：`fetch_adl`（`src/data/daily/daily_data_fetchers.py:455`）唯一現行來源＝yfinance ^TWII，**非 TWSE 真值**（O1 S2 核證：`:454-455`；`:550-552` 由 ^TWII 漲跌幅反推估算家數，中性 900、±1%≈±150、限 50–1750；`is_proxy=True` 見 `:506／:574／:589`；docstring「精確值自動覆蓋估算值」main 無對應覆蓋碼路徑；TWSE MI_INDEX 已停用 `:452／:559`；DEC-074 B：可顯示、不得計分／補 0／重配權重，算不出→未評估；up＝clip(900＋(Close−Open)/Open×15000, 50, 1750)、down＝max(50, 1800−up)，每列 `is_proxy=True`，`:552` 附近）；`BREADTH_PROXY_SCORING_ENABLED=False`（`shared/signal_thresholds.py:277`）→代理只顯示不計分。結論：M15 與「TWSE 真實漲跌家數」**不可併**（真值＝缺口，來源待 DG-LIC／可讀性驗證）；M16 衍生自 M15、同為代理。NV：X5 ADL 逐日圖是否另標代理。
8. **T12 ETF 折溢價資料身份（B1 讀碼、O1 S2 核證，基準 main 771b4513；候選）**：**腿 A**＝官方 TWSE MIS all_etf（`src/data/etf/etf_fetch.py:975` `fetch_etf_official_premium`；e＝成交價、f＝iNAV 盤中預估淨值、g＝折溢價%、i／j＝資料日／時；僅傳出 `data_date`；`:1011` 起「Squid 代理→直連」為**同一端點的兩條連線腿，非兩個獨立資料來源**；代理 URL 未設→None；僅台股數字代號 ETF）口徑＝盤中成交價 vs 盤中 iNAV；**腿 B**＝`fetch_etf_nav_history`（public wrapper `:1106`，快取本體 `_fetch_etf_nav_history_body` `:1133`；NAV 鏈 docstring `:1137-1140`＝FinMind→goodinfo→TWSE OpenAPI（段④空號）→yfinance；dataset 兩個 `:1193`，欄位偵測 `:1217`；FinMind TaiwanETFNetAssetValue／TaiwanStockETFNAV，NAV 欄名依序自動偵測，容忍落後 ≤14 天，與 yfinance 收盤價同日 inner join，過舊→N/A）口徑＝收盤價 vs 已公告（日終／前日）淨值——「前日淨值」是否即 FinMind 欄位定義＝NV（待 B1 T12 細節）；**後備腿**（goodinfo `:1238` 起、TWSE OpenAPI ETF/* `:1290` 起）NAV 日期被硬戳為 `_last_bd`＝推定非觀測；B2 假日兜底可在日期差 ≤4 天時配對（`:526-545`）。MIS 失敗後由 `src/compute/etf/etf_calc.py:376` `calc_premium_discount` 走既有 NAV 鏈；路徑 0 另有守衛：官方 premium |值|＞`_PREM_MAX` 時回 stale payload（`stale_reason='nav_value_stale'`，`etf_calc.py:425` 附近），段 B／B2／G1–G3 與缺值→None／`failed[PREMIUM_CALC_FAILED_KEY]` 未逐行核＝NV。**更正（B1）**：`premium_pct` 欄**無法辨識來源腿**——`fetch_etf_official_premium` 的 `source='TWSE-MIS:all_etf'`（`:1090`）在 `etf_calc.py:430` 被丟棄，各路徑回傳 dict 皆無 `source`（僅 log／`_prov_log` 有，UI 端無）＝Missing-provenance 缺口（動 etf_calc 屬正式輸出契約，未派工不動）。結論（候選）：兩腿資料身份不同、不得因同欄視為同一序列；建議 R7 同需求 ID 下來源各自登記、口徑各自標。覆蓋：A＝台股 ETF＋需代理；B＝FinMind 有 NAV 之台股 ETF；海外 ETF 僅 yfinance（無官方折溢價）。NV：FinMind NAV 欄位定義／發布時點、MIS iNAV 更新頻率、goodinfo／TWSE OpenAPI 可達性、線上命中率、非交易時段欄位。T13–T15 與 T12 不同序列結論維持。
9. **M31／T26 canonical 去重 key（候選，待 B1／P1 於 #1683 後對齊；具體表留 batch9）**：以既有欄位 `key`＋`title`＋`_R_STAGE_G` 為 canonical 身份（`real_canonical.py:631／:678／:763` 三處 `onebrain_f`／「OneBrain Outlook」同鍵同標題同文案）；`lk_f3`（`:701`）與 ob_f（`:722` 持股摘要）標題／鍵不同＝不併。三槽是否同一投影＝NV。
10. **逐項狀態表（C1 依 P1 分類逐項落；候選；R／O／E 一律「P1 未標」；O1 S2 canonical 核對、G1 C17 啟用前置清單到時併入）**。A 孤兒逐項計＝**19**（§3.5「未歸域」18 項＋M02；M31 於 C 類另列）；P1 更正：先前轉述「22」為算錯、無另外 3 項，以 19 為準。

| 類 | ID | 狀態（候選） |
|---|---|---|
| A①衍生不計獨立需求 | M02（BIAS240 除外；BIAS240＝O、A 級，上游 M01）、T02、T03、T04、T05、T07、T08、T09、T28（＝M03／M04 同一事實） | 衍生；不單獨計原始分母，以上游需求為準 |
| A②後設 | M28、M33 | 後設；不計原始資料分母 |
| A③原始但未標 R／O／E | M23（新聞則數）、M26（美股科技 7 序列）、T16（中文名稱）、T21（選股候選，`real_canonical.py:669` 未開放） | 原始；R／O／E＝P1 未標 |
| A④缺口（不縮母集） | M29、M30、M32（M31 見 C） | 缺口列；無 producer／定義 |
| B 重複／同事實（8 類） | (a) M03＝M04＝T28；(b) M31＝T26 同核心；(c) M01／M27；(d) M06 兩序列同需求；M07／M24／M25／M26 同取數管線不同序列（不併）；(e) M09＋`PMI_Prev_Month`；(f) T06→T07／T08／T09；(g) T12–T15 vs E1–E9 待裁（P1 建議對映 T12→E3、T13→E2、T14→E6、T15→E4、T19→E9；E1、E5、E8 的 ^GSPC 為母集新增；僅建議、候選、待 Q42）；(h) 跨檔 ID 命名碰撞（引用須標「R7_S10 盤點號」） | (a)(e)(f) 可定＝併為一筆；(b) 同核心、各自證據狀態；(c)(d) 同需求多來源（來源各自登記）；(g) 待裁；(h) 僅標註 |
| C 無來源（12） | M05、M08、M29、M30、M31、M32、T18、T23、T24、T25、T26、T27 | 皆 `_not_provided`／placeholder；M08 已定義為美債 10Y−2Y，正式資料尚未提供；M31／T26＝同核心，正式 canonical／producer／來源待證 |


## 附：本檔使用的可重跑指令（單行、repo 根執行、不連網）

- registry 規模：`python3 -c "import sys;sys.path.insert(0,'.');from src.data.core.data_registry import DATA_REGISTRY as R;print(len(R), sorted({k for e in R for k in e}))"`（會印 Streamlit 無害警告）。
- ① 候選母集：`python3 -c "import sys;sys.path.insert(0,'.');from src.services import four_axis_data_health_service as S;u=S.build_denominator_universe(measured_commit='add02313');print(u.judgement,u.totals)"`。
- 四軸無 production caller：`git grep -n "get_four_axis_page_vm\|build_four_axis_vm" -- '*.py'` 後濾掉 `tests/`。
- 登記對照：`git grep -n "REGISTRY_IDENTIFIER_TO_POLICY_KEYS" -- src/compute/health/registry_calendar_map.py`。
- 以上指令的輸出轉述於 §3.3；**本組未做負控測試**（本檔不引入任何負控字串，見 §-2.A 第 8 款精神）。
