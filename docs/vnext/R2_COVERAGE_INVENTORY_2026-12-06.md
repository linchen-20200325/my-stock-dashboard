# R2 全站資料覆蓋清單（Coverage Inventory）— 2026-12-06

> **性質**：盤點證據，docs-only。**不是 SSOT、不是授權、不是法律意見、不是投資判斷**。不換來源、不定新鮮度門檻、不改任何值、不修任何 code／測試／資料。
> **量測日**：2026-12-06。**base SHA**：初稿量測於 `227c134a4a66a19a0014ffba583ee3f47059e987`；已於 main `6f7b0315` 經 O-1378 複驗（本次補正僅重跑 E02 相關 `git grep` 與 E15，其餘指令未重跑）。
> ~~**單組產出，未經第二組驗證**~~ → **第二組 A1 補正（2026-12-07；#1199 c7469281659、c7469309833，main `23231087`）**：附錄 B 指令（E1–E15、E2b、E7b、E13b）經第二組重跑，**FACT 欄逐項一致**；全 61 列的符號級 C 未由第二組全數重跑＝**NV**；本檔依 A1 差額表 D1–D12 逐項補正（每項皆經本組重跑該留言所列指令確認，結果見各處就地註記）。以下原聲明保留（舊 CLAUDE.md §-2 規則 6：`docs/archive/historical/CLAUDE_MD_PRE_B3_2026-12-06.md` L91；現行 `PROJECT_RULES.md` 第 37 節 37.3 規則 6）：下列每個 FACT 附可重跑指令或 檔案::符號；未附者視為推論。**不得**把本表引為「已查證的事實」去支撐下一步決策，除非另派獨立一組重跑附錄 B 的指令。

## 0. 覆蓋範圍與已知未涵蓋範圍（分類敘述，不下封閉全稱句）

**涵蓋**：
1. `src/data/core/data_registry.py::DATA_REGISTRY` 的每一筆登記（以 ast 解析計數，E4；DATASTATION.md 附錄的「76」與 ast 解析結果一致）。同實作、同路徑、同狀態的登記合併成一列，列內註明對應的 registry 序號（0 起算）。
2. `src/data/**` 內有取數／落地實作、但**不在** DATA_REGISTRY 的來源（標「登記外」）。
3. `data_cache/` 內 git 追蹤的落地檔與其中繼檔（E1）。
4. 為判讀 consumer，已讀：`docs/vnext/ISSUE1110_DATA_AVAILABILITY_MATRIX_2026-11-10.md`、`DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md`（權利欄來源）、`data_cache/NOTICE.md`、`data_cache/official/NOTICE.md`。`NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md`、`NEWUI2_CUTOVER_GAP_MATRIX_2026-11-10.md` 僅抽讀開頭與摘要，**未逐列對帳**。

**未涵蓋（已知）**：
- 非「資料來源」的輸出通道（`src/data/notify/*` 的 LINE／Telegram）、NAS 中繼本身（`src/data/proxy/nas_server.py`，屬基礎設施）。
- `scripts/` 內僅供診斷的 probe 腳本（`probe_*`）所打的端點，除非同時被 `src/` 使用。
- `mcp_server/`、`tools/`、`references/`、`scratchpad/`：未檢視。
- 各 fetcher 內部的備援鏈（多源賽跑）逐源明細：僅列到「鏈」層級，未逐源拆列（PMI 7 源、融資 6 路等）。
- 函式層級的實際呼叫：舊 UI／views 欄以「首跳直接呼叫者（git grep 符號）」與「模組可達（靜態 import 閉包）」兩種證據表示，**不是**執行期呼叫軌跡。
- 以動態 import／`getattr`／字串組裝路徑的呼叫：靜態閉包看不到（見附錄 A 的限制）。
- 任何線上實況（Streamlit Cloud、各 API 實際回應、Secrets 是否載入）：本環境不連網，一律 NV。
- parquet 內容：本環境 `pyarrow`／`fastparquet` 皆未安裝（E12），**未能開啟任何 parquet**；parquet 的列數／最後資料日只引 `metadata.json` 的記載（那是「中繼檔宣稱」，不是本組對檔案的實測）。**2026-12-07 補註**：第二組 A1（c7469309833）在 pyarrow 24.0.0 環境開過 5 個 parquet，列數與最後日與 `metadata.json` 一致（見 E12）；本組補正環境仍無 pyarrow，**未重跑**。

## 1. 讀表說明

- **consumer 記號**：`C`＝實際呼叫點（git grep 符號或 import 鏈可指出的檔案）；`R`＝僅「模組可達」（附錄 A 靜態閉包；過度近似，含經 `__init__` barrel 的字串條目）；`—`＝閉包不可達。
  - **UI2**＝`app_ui2.py` ∪ `src/ui2/**` ∪ `src/services/ui2/**` 的 import 閉包（含 app_ui2 的四個例外 import）。
  - **VW**＝`src/ui/views/**` 閉包（IA v2 戰情室；`app.py` 預設載入）。**LG**＝`app.py`（切掉 views 邊）∪ `src/ui/tabs|etf|pages/**` 閉包。⚠️ VW 閉包經 `tab_today` 等會進入 tabs 內容，故 VW 與 LG 的 R 常同時出現。
- **權利狀態**：只轉錄既有文件已記載的狀態，**不裁決**。縮寫：
  - **OGDL1**＝`data_cache/NOTICE.md`／`data_cache/official/NOTICE.md` 載明「政府資料開放授權條款第1版」（該 NOTICE 自述部分內容引自 G 單組讀頁、作者組未獨立查證，且「取得合法性：NV」）。
  - **FM-T**＝FinMind：條款逐字摘錄 PARTIALLY VERIFIED，版本日 2026-10-31，方案等級／商業與否 NV（DPE3 文件 §1.2）。
  - **無原文**＝DPE3 文件 §1.2／§1.4 記載該來源「repo 內無官方條款原文」（NOT VERIFIED）。 ⚠️ **TWSE／TPEX 例外（2026-12-07 補正）**：TWSE 之「無原文」已過期，見下 **TWSE-T**；TPEX 仍無新證據，維持「無原文」。
  - **TWSE-T**＝TWSE 使用條款現行頁已有逐字原文（#1199 G-OPENAPI-r01 c7347720820、STK-G-11672-AUTO c7433954886，皆 HTTP 200；含〈下載軟體或資料〉禁止未經同意之自動化下載、但書排除「已授權政府資料開放平臺提供公眾使用之本網站資料」、「清楚註明資料來源並確保資料完整性」）；**是否涵蓋各端點＝未判定**；『交易資訊使用管理辦法』全文**仍未取得**（BACKLOG `DGLIC-PER-DATASET-MATRIX`）。標 TWSE-T 的列結論不變：仍 HOLD，不下可用／不可用。引自 #1199 留言本文，本組未重讀原頁。
  - **歸檔 CLAUDE.md**＝`docs/archive/historical/CLAUDE_MD_PRE_B3_2026-12-06.md`（舊版 CLAUDE.md 全文；現行 `CLAUDE.md` 已是短入口；行號為 2026-12-07 實測）。
  - **未登錄**＝DPE3 文件 §1.2 記載 `DG-LIC` 對照表未登錄該來源。
  - 全站另有 **`DG-LIC`＝HOLD、未解除**（DPE3 文件 §1.3）；本表不對任何一列宣告「可用／不可用」。
- **接線≠有值 欄**：開頭標 **FACT**＝repo 內有可重跑證據能決定「落地值存在／缺席／宣告結果」；標 **NV**＝缺網路、缺 Secrets、缺 Cloud 或無法開 parquet，寫明缺什麼。**missing≠0**：缺值一律寫缺，不補。
- 「無落地檔」只表示 repo 內沒有落地快照，**不**推論線上能否取得。「識別字串 0 命中」只表示該字串不在 `src/` 取數程式內，**不**推論無取數（可能以別的拼法實作）。

## 2. 全站覆蓋清單

### 2.1 行情（價量、指數、匯率、市場統計）

| ID | 來源（registry 序號） | 分母（應有欄位／序列數） | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑（檔案::符號） | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| A01 | Yahoo Chart `^TWII` 加權指數（#11） | 1 序列 × OHLCV 5 欄；metadata 記載 4913 列 | 日；cron UTC 09:00 每日（E6）；Yahoo EOD 翌日 | **C**：`market_twii_view_service::get_twii_trend_view`→`macro_cache_reader::load_twii_close`／`load_twii_ohlc`；`real_feed::read_real_snapshot`（卡片 days=1、主圖 with_ohlc） | VW **C**：`_market_blocks`（import `market_twii_view_service`）；LG **R**（另有線上路徑 `macro_core::fetch_yf_ohlcv`，首跳 `macro_refresh_service`、`market_strategy`） | cron：`scripts/update_macro_history.py::fetch_twii_ohlcv`→`data_cache/twii_ohlcv.parquet`；讀：`src/data/macro/macro_cache_reader.py::load_twii_ohlc` | Yahoo：無條款原文（NV；BACKLOG `DGLIC-PER-DATASET-MATRIX`〔DEC-184 (三)〕另載 Yahoo Help SLN2310 一句，非完整 ToS、非特指 `^TWII`；Yahoo ToS 未取得）；DPE3 §1.5 列為對帳疑點一 | **FACT**：`metadata.json` 記載 `twii_ohlcv` `last_updated=2026-11-09`、`row_count=4913`、`last_error=null`（E3）。距量測日 27 天（純日期差，不套門檻）。parquet 本體未開（E12） |
| A02 | Yahoo `^TWOII` 櫃買指數（#12） | 1 序列（欄位 NV） | 日 | — | LG／VW **R**：`shared/sector_heatmap.py`、`ui/pages/health_inspector.py` 出現該字串（E11 變體） | 取數函式 NV：`git grep -F '^TWOII' -- src shared` 僅見 sector_heatmap、health_inspector（非 `data_registry`／edu） | Yahoo：無原文 | **NV**：無落地檔（E1）；缺網路實測；未確認是否有真正取數呼叫 |
| A03 | Yahoo 美股領先市場 `^GSPC` `^IXIC` `^DJI` `^SOX`（#3–#6） | 4 序列（`shared/global_lead_markets.py::LEAD_MARKETS`） | 日；EOD 16:00 ET | ~~—~~ → **R**（2026-12-07 補正 D1，A1 c7469309833；本組重跑附錄 A 腳本：`macro_cache_reader.py`、`macro_core.py` 皆在 UI2 閉包。過度近似：UI2 `real_feed` 不呼叫此符號，機制見 §5 限制(2)） | VW／LG **R**：`macro_cache_reader::fetch_lead_market_changes`（`git grep -lw` 於 ui／services 無首跳呼叫者，E13）；`src/services/daily_checklist.py` 含代號 | `src/data/macro/macro_cache_reader.py::fetch_lead_market_changes`；`macro_core::fetch_yf_ohlcv` | Yahoo：無原文 | **NV**：無落地檔（E1）；DEC-070「只用已完成收盤」於 #1110 §6 記載 `VN1-PG-VIX-ASOF` 未實作，是否適用本列 NV；缺網路 |
| A04 | Yahoo `DX-Y.NYB` 美元指數 DXY（#7） | 1 序列 | 日 | UI2：`real_canonical` 硬編 `not_provided`（#1110 §2；本組僅引用，未重驗）；~~模組不可達~~ → 路徑檔 `macro_core.py` 在 UI2 閉包＝**R**（D2 補正，A1 c7469309833；本組重跑閉包確認；過度近似：機制為 `macro_cache_reader.py` 函式層級 `from src.data.macro.macro_core import fetch_yf_close`〔`git grep -n macro_core src/data/macro/macro_cache_reader.py` :547，註解 :533–535〕，UI2 路徑實際只呼叫 parquet 讀取函式，見 §5 限制(2)）；`daily_data_fetchers`、`macro_alert` 不在 UI2 閉包（僅 VW／LG） | VW／LG **R**：`macro_alert`、`macro_v2_service`、`macro_fetch_orchestrator`、`daily_data_fetchers::fetch_single`（備援鏈 `DX-Y.NYB→DX=F→UUP`，首跳含 `app.py`、`daily_checklist`、`tab_macro_v2`） | `src/data/daily/daily_data_fetchers.py::fetch_single`；`macro_core::_fetch_yf_close_base`（經 `macro_alert`） | Yahoo：無原文 | **NV**：無落地檔（E1）。#1110 §6 記載備援鏈回傳不帶 `source`／`is_proxy`，落到 UUP 時可能被當 DXY；本組僅引文，未重驗；缺網路 |
| A05 | Yahoo `^TNX`（#8）／FRED `DGS10`（`macro_snapshot::fetch_us10y_block`） | 1 序列（兩口徑並存，客戶口徑 D1 待裁，#1110 §9） | 日 | UI2：`not_provided`（#1110 §2）；另補（D3，A1 c7469309833；本組重跑閉包）：路徑檔 `macro_core.py` 在 UI2 閉包＝**R**（過度近似，機制同 A04） | LG **C**：`ui/pages/data_coverage.py`、`section_cross_ai.py`、`src/services/macro_trio_orchestrator.py`（D10 補列；`fetch_us10y_block`，E13 指令範圍含 src/services，本組重跑 `git grep -lw fetch_us10y_block -- src/ui app.py src/services app_ui2.py` 命中此三檔）；VW **R**（`macro_trio_orchestrator` 在 VW 與 LG 閉包） | `src/data/macro/macro_snapshot.py::fetch_us10y_block`（FRED fredgraph.csv、經 `fetch_url`）；`macro_core::fetch_yf_close` | FRED：**未登錄**；Yahoo：無原文 | **NV**：無落地檔（E1）；`^TNX` 刻度現行是否 ÷10 NV（#1110 §10）；缺網路 |
| A06 | Yahoo `^VIX`（#9） | 1 序列 | 日 | UI2：`not_provided`；模組不可達（路徑檔 `macro_snapshot.py`、`macro_alert.py` 不在 UI2 閉包，本組重跑確認，A1 c7469309833 未列為差額） | LG **C**：`ui/tabs/macro/section_chips.py`、`src/services/macro_trio_orchestrator.py`（D10 補列；`fetch_vix_block`，E13）；`dividend_station_service::fetch_vix`；VW **R**（`page_hold`） | `src/data/macro/macro_snapshot.py::fetch_vix_block`；`macro_alert` 另可補抓 | Yahoo：無原文 | **NV**：無落地檔（E1：`data_cache` 追蹤檔無 vix 字樣）；缺網路 |
| A07 | Yahoo `HG=F` 銅（#10） | 1 序列 | 日 | — | — | 取數程式 NV：`git grep -lF 'HG=F' -- src shared scripts` 僅命中 `data_registry`、`tab_edu` 教學文字（E11） | Yahoo：無原文 | **NV**：src 取數程式內識別字串 0 命中（僅登記與教學字串）；無落地檔；是否另以別名取數 NV |
| A08 | Yahoo `TWD=X` USDTWD／FRED `DEXTAUS`（#57） | 1 序列 | 日 | ~~—~~ → **R**（D4，A1 c7469309833；本組重跑：`shared/fred_series.py` 在 UI2 閉包，為常數檔，過度近似） | LG **C**：`ui/etf/etf_tab_portfolio.py`（`fetch_usdtwd_close`，E13）、`tab/macro/section_state`；VW **R** | `src/data/macro/tw_macro.py::fetch_usdtwd_close`；`shared/fred_series.py::FRED_USDTWD` | Yahoo 無原文；FRED 未登錄 | **NV**：無落地檔（E1）；缺網路 |
| A09 | FinMind `TaiwanStockPrice` 個股日 K（#31） | 每檔 OHLCV 5 欄；母體＝使用者查詢代號 | 日 | **C**：`stock_local_lookup_service`→`stock_latest_ohlcv::fetch_stock_latest_ohlcv`（唯一取數點；旗標預設關，需本機 loopback 證明與使用者按鈕；`app_ui2.py` 第二個例外 import） | LG／VW **R**：`data_loader`、`picker_fetcher::fetch_stock_history_1y`（首跳 `tab_stock_picker`、`rs_leader_service`、`forward_test_service` 等）、`app_stock_fetchers::fetch_price_data`（首跳 `page_inspect`、`tab_stock`） | `src/data/stock/stock_latest_ohlcv.py::fetch_stock_latest_ohlcv`；`picker_fetcher::fetch_stock_history_1y`；`data_loader` | **FM-T** | **NV**：需 `FINMIND_TOKEN` 與網路；無落地檔（個股級）；Cloud 載入 NV（#1110 §3） |
| A10 | TWSE OpenAPI `FMTQIK` 大盤成交統計（現場取數；#13） | 1 端點 × 欄位 `Date/TradeVolume/TradeValue/Transaction/TAIEX/Change` 6（`twse_market_day` 檔頭宣告） | 日；發布時點官方未載 | **C**：`official_market_day_service::run_official_market_day`→`twse_openapi_client::fetch_endpoint('fmtqik')`（旗標 `UI2_OFFICIAL_MARKET_DAY=1` 預設關＋loopback＋非託管；`app_ui2.py` 第三個例外 import；成交量／金額單位官方未載故 VM 不輸出） | VW／LG：`—`（`twse_openapi_client` 閉包不可達，附錄 A） | `src/data/stock/twse_openapi_client.py::fetch_endpoint`；解析 `src/data/stock/twse_market_day.py` | **OGDL1**（data.gov.tw 11672；`data_cache/official/NOTICE.md`；取得合法性 NV）；**另**：客戶 DEC-231（#1199 c7434089683）僅對 11672／11755 兩端點直接授權自動取得，不外推；DG-LIC／DG-PIT／DG-COV／DG-SCOPE／I1144-WIRING-GATE／DEC-227 **不因此解除**，法律充分性 NV；DG-LIC 仍 HOLD | **NV**：需網路；現場讀取無落地。UI2 預設旗標關閉＝預設不取數 |
| A11 | TWSE `FMTQIK` 官方快取快照（producer；#13） | 1 端點；快取檔 3 種（`twse_fmtqik.body.json`／`.json`／`.attempts.json`，依 NOTICE） | 日；cron `23 9 * * 1-5`（UTC，E6） | — | — | `scripts/update_official_twse_cache.py`、`.github/workflows/publish_official_twse_daily.yml`；檔案層 `src/data/stock/official_cache_store.py` | **OGDL1**；取得頻率為本專案自訂保守規則（NOTICE）；**另**：客戶 DEC-231（#1199 c7434089683）對本端點的取得授權（僅 11672／11755，不外推；DG-LIC 仍 HOLD、其餘 Gate 不解除、法律充分性 NV） | **FACT**：`data_cache/official/` 內僅 `NOTICE.md`，**無 `twse_fmtqik.*` 任何快取檔**（E2：`git ls-files data_cache/official` 只列 NOTICE.md）。排程存在≠快取存在 |
| A12 | TWSE 漲跌家數 ADL（#17；Yahoo `^TWII` 估算＋精確源覆蓋） | 1 序列 | 日 | — | LG **C**：`ui/tabs/macro/section_short.py`、`tab_macro.py`（`fetch_adl`，E13）；D11 補列（A1 c7469309833；本組重跑 `git grep -lw fetch_adl -- src/ui app.py src/services app_ui2.py` 另命中）：`src/services/daily_checklist.py`、`jingqi_calc.py`、`macro_fetch_orchestrator.py`、`macro_refresh_service.py`、`market_assessment_apply.py`、`market_strategy.py`（前五者在 VW／LG 閉包；`market_strategy.py` 不在任一閉包，僅 grep 首跳）；VW **R** | `src/data/daily/daily_data_fetchers.py::fetch_adl` | 估算部分取自 Yahoo：無原文；**TWSE-T** | **NV**：registry 文字（DEC-074 B／DEC-075）註明估算列 `is_proxy=True`，只顯示不計分；無落地檔；缺網路 |
| A13 | TWSE `STOCK_DAY_AVG_ALL`／`t187ap03_L`／TPEX `tpex_mainboard` 名稱母體（#15、#16、#22） | 全市場上市＋上櫃代號名稱表 | 日／事件 | — | VW／LG **R**：`stock_names_fetcher`（`_build_dynamic_name_cache`；`src/data/core/stock_names_fetcher.py` 在 VW／LG 閉包，成立）；~~`market_close_fetcher::fetch_industry_map_bulk`（`t187ap03_L`／`mopsfin_t187ap03_O`）VW／LG R~~ → **該符號 VW／LG＝`—`，僅 scripts 可達**（D8 補正，A1 c7469309833；本組重跑：`src/data/stock/market_close_fetcher.py` 不在 U2／VW／LG 任一閉包；`git grep -n market_close_fetcher -- src app.py scripts shared` 於 src／app.py 無 import，僅 `scripts/update_sector_flow.py:113`、`scripts/probe_tw_sources.py`〔2071／2175／2356／2982〕及註解字串；`fetch_industry_map_bulk` 呼叫者＝上述兩支 scripts）（`t187ap03_L`／`mopsfin_t187ap03_O`） | `src/data/core/stock_names_fetcher.py::_build_dynamic_name_cache`；`src/data/stock/market_close_fetcher.py::fetch_industry_map_bulk` | **TWSE-T**；TPEX：無原文 | **FACT**（部分）：`sector_flow/ticker_sector.json` 為 dict，鍵數 3174（E7b：`python3 -c`），代表產業對照落地存在；母體完整性 NV |
| A14 | TWSE `TWT49U` 除權息預告（#18） | 事件清單 | 事件 | — | LG **R**：`src/data/stock/app_stock_fetchers.py`（取數程式內出現） | `src/data/stock/app_stock_fetchers.py`（符號 NV：僅確認字串出現於該檔） | **TWSE-T** | **NV**：無落地檔；缺網路 |
| A15 | TWSE `holidaySchedule` 休市曆（登記外） | 1 端點（年度假日表） | 年／事件 | — | VW／LG **C**：`trading_calendar_service`、`macro_engine_inputs`（`fetch_twse_holiday_calendar`，E13） | `src/data/stock/twse_holiday_fetcher.py::fetch_twse_holiday_calendar` | **TWSE-T** | **NV**：該檔檔頭自陳寫成時未拿到真實回應比對（DPE3 §1.1 #6）；無落地檔；缺網路 |
| A16 | 使用者本機日 K CSV／TWSE 日 K CSV 匯入（登記外） | 使用者提供檔；欄位依 `twse_daily_ohlcv`／`stock_local_ohlcv` 解析器 | 使用者決定 | **C**：`stock_local_lookup_service`→`stock_local_ohlcv::parse_local_ohlcv_csv`、`twse_daily_ohlcv::parse_twse_daily_ohlcv_csv`（本機旗標；檔案大小上限 `MAX_FILE_BYTES`） | — | `src/data/stock/stock_local_ohlcv.py::parse_local_ohlcv_csv`；`src/data/stock/twse_daily_ohlcv.py::parse_twse_daily_ohlcv_csv` | 使用者自備檔；既有文件未載其授權（本組未查） | **NV**：無使用者檔即無值；repo 內無樣本資料 |
| A17 | TWSE OpenAPI `MI_5MINS_HIST` 加權指數歷史資料（data.gov.tw 11755；登記外，`DATA_REGISTRY` 無此識別） | 1 端點 × 欄位 `Date/OpeningIndex/HighestIndex/LowestIndex/ClosingIndex` 5（`src/data/stock/twse_market_day.py` 檔頭宣告）；官方頁自述「最新月份之該月份每日」OHLC，不含跨月歷史（#1199 c7347720820） | 日；producer 與 A11 同一 cron `23 9 * * 1-5`（UTC，E6） | —（`git grep -n -e ENDPOINT_MI_5MINS_HIST -e parse_mi_5mins_hist -e mi5mins -- src app.py app_ui2.py` 除 L1 解析／client 與 producer 外無呼叫點；`official_market_day_service` 只呼叫 `fetch_endpoint(ENDPOINT_FMTQIK)`；僅經共用 `twse_openapi_client` 模組可達） | VW／LG：`—` | producer：`src/services/official_twse_mi5mins_cache_producer.py::run_mi5mins_cache_update`（`scripts/update_official_twse_cache.py` 引用）；L1：`src/data/stock/twse_openapi_client.py::fetch_endpoint`（`URL_MI_5MINS_HIST`）；解析：`twse_market_day.py::parse_mi_5mins_hist`；排程：`.github/workflows/publish_official_twse_daily.yml` | **OGDL1**（data.gov.tw 11755；`data_cache/official/NOTICE.md` 有「11755」節；取得合法性 NV）；**另**：客戶 DEC-231（#1199 c7434089683）對本端點的取得授權（僅 11672／11755，不外推；DG-LIC 仍 HOLD、其餘 Gate 不解除、法律充分性 NV）；producer 檔頭自述「NOTICE.md 無已驗證的 11755 條目時 fail-closed」（本組未跑，NOTICE 條目是否合格＝未判） | **FACT**：`data_cache/official/` 內僅 `NOTICE.md`，**無 `twse_mi5mins.*` 任何快取檔**（E2）。排程存在≠快取存在；`MI_5MINS_HIST` 解析結果在 `src/` 無 consumer（併見 A11 的 FMTQIK 快取同況）。本列為 2026-12-07 依 G-1378-RIGHTS 複核（#1199 c7467522059）補列，原清單缺列 |

### 2.2 籌碼（法人、融資融券、期貨選擇權、板塊）

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| C01 | TWSE `BFI82U` 三大法人合計（#19） | 3 法人（外資／投信／自營）× 日 | 日；TWSE 盤後約 14:30 | — | LG **C**：`daily_data_fetchers::fetch_institutional`（首跳 `daily_checklist`、`macro_refresh_service`、`tab_macro`）；VW **R** | `src/data/daily/daily_data_fetchers.py::fetch_institutional`；`src/data/core/data_loader.py` | **TWSE-T** | **NV**：無落地檔（`BFI82U` 本身；FinMind 版見 C03）；缺網路 |
| C02 | TWSE `T86` 個股法人（#20） | 全市場個股 × 3 法人 | 日 | — | LG／VW **R**：`data_loader_inst_fetchers`；cron 側 `scripts/update_sector_flow.py` | `src/data/core/data_loader_inst_fetchers.py`；`scripts/update_sector_flow.py` | **TWSE-T** | **FACT**：板塊落地 metadata 記載 `20261109` `twse_inst=17119`、`tpex_inst=911`、`written=true`（E7）；單日資料 |
| C03 | FinMind `TaiwanStockTotalInstitutionalInvestors`（#37） | 1 序列（外資淨買賣超；`fetch_finmind_inst` 只取外資） | 日；cron UTC 09:00 | — | LG **C**：`ui/tabs/hot_money.py`（`fetch_foreign_flow_series`，E13）；`market_strategy`（`fetch_finmind_foreign_investor`）；VW **R**（`macro_cache_reader::load_extreme_risk_legs` 路徑） | cron：`scripts/update_macro_history.py::fetch_finmind_inst`→`data_cache/finmind_inst.parquet`；`src/data/macro/foreign_flow_fetcher.py::fetch_foreign_flow_series` | **FM-T** | **FACT**：`metadata.json` `finmind_inst` `last_updated=2026-11-09`、`row_count=4939`、`last_error=null`（E3）；parquet 本體未開 |
| C04 | FinMind `TaiwanStockInstitutionalInvestorsBuySell` 個股法人（#36） | 個股 × 3 法人 | 日 | — | LG／VW **R**：`data_loader`、`tab_stock_picker` | `src/data/core/data_loader.py`（字串出現）；`tab_stock_picker` | **FM-T** | **NV**：無落地檔；需 `FINMIND_TOKEN`；缺網路 |
| C05 | 融資餘額：TWSE `MI_MARGN`／FinMind `TaiwanStockTotalMarginPurchaseShortSale`（#21） | 1 序列（元；門檻在億，見歸檔 CLAUDE.md §4.1 單位陷阱（L1379）） | 日；cron UTC 09:00 | — | LG **C**：`fetch_margin_balance`（首跳 `daily_checklist`、`macro_refresh_service`、`tab_macro`、`health_inspector`；VW `page_find`）；`macro_cache_reader::load_v2_chart_series`（margin） | cron：`scripts/update_macro_history.py::fetch_finmind_margin`→`data_cache/finmind_margin.parquet`；`daily_data_fetchers::fetch_margin_balance`（6 路備援） | **TWSE-T**／**FM-T** | **FACT**：`metadata.json` `finmind_margin` `last_updated=2026-11-09`、`row_count=4939`、`last_error=null`（E3）。單位混用疑義：見 `docs/vnext/FINMIND_MARGIN_THREE_LAYER_EVIDENCE_TABLE_2026-11-22.md`（本組未讀內文，NV） |
| C06 | 融資備援鏈：HiStock／Goodinfo／TWSE `dayMargin`／Wearn（#71–#74） | 同 C05 | 日 | — | LG **R**：`daily_data_fetchers::fetch_margin_balance` 內含 HiStock（`histock.tw/stock/margin.aspx`）、Goodinfo（`ShowMarginChart.asp`） | `src/data/daily/daily_data_fetchers.py::fetch_margin_balance` | T3 站台：無證據（DPE3 §1.4 b） | **NV**：registry 識別字串 `wearn-margin`／`goodinfo-margin`／`dayMargin` 在 `src/` 取數程式 0 命中（E11）；HiStock／Goodinfo 有程式內 URL；鏈實際命中順序需線上實測 |
| C07 | TPEX 三大法人 `insti_dailyTrade`（#23） | 櫃買個股 × 3 法人 | 日 | — | LG／VW **R**：`data_loader_inst_fetchers::TPEX_INST_URL`（批 Z41 新端點） | `src/data/core/data_loader_inst_fetchers.py`；`scripts/update_sector_flow.py` | TPEX：無原文 | **FACT**：板塊落地 metadata `20261109` `tpex_inst=911`、`tpex_inst_status=ok`（E7）；單日 |
| C08 | TAIFEX `largeTraderFutQry` 外資期貨留倉（#24） | 外資多空口數 | 日；盤後約 14:00 | — | LG／VW **R**：`leading_indicators`；`ui/tabs/macro/section_chips.py` | `src/data/macro/leading_indicators.py`（符號 NV：函式名未逐一列） | TAIFEX：僅一句無依據（DPE3 §1.2），不可引用 | **NV**：無落地檔；`leading_indicators` 檔內註記免費版 FinMind 無「前五大留倉」資料常態失敗（原碼註解，行為未實測） |
| C09 | TAIFEX `futContractsDate`／`futDailyMarketReport`／`callsAndPutsDate`（#25–#27） | 契約日資料 | 日 | — | LG／VW **R**：`leading_indicators`、`section_chips` | `src/data/macro/leading_indicators.py::taifex_post` 等 | 同 C08 | **NV**：無落地檔；缺網路 |
| C10 | TAIFEX `pcRatio` PCR（#28） | 1 序列 | 日 | — | LG／VW **R**：`leading_indicators`、`section_chips`、`health_inspector`；`shared/pcr_scale.py` | `src/data/macro/leading_indicators.py` | 同 C08 | **NV**：無落地檔；缺網路 |
| C11 | 前五大／前十大留倉（#29、#30） | 2 欄 | 日 | — | LG／VW **R**：`leading_indicators`（回傳欄「前五大留倉」「前十大留倉」） | `src/data/macro/leading_indicators.py`（大額交易人段） | 同 C08 | **NV**：`macro_helpers` 註解記載曾有連續 9 個交易日數值不變的陳舊疑義（原碼註解）；現況需線上實測 |
| C12 | 板塊資金流快取（TWSE T86＋TPEX＋收盤＋產業對照；登記外） | 46 業別（`n_sectors=46`）× 日；`n_days=37`（`metadata.json`） | 日；cron UTC 09:30 每日（E6） | — | VW **C**：`page_find`→`sector_flow_service::get_sector_flow_view`、`sector_heatmap_service`；LG **C**：`tab_sector_flow` | cron：`scripts/update_sector_flow.py`；讀：`src/data/sector_flow/reader.py::read_sector_flow_cache` | **TWSE-T**；TPEX：無原文 | **FACT**：`sector_flow/metadata.json` `last_updated=2026-11-09`、`row_count=1716`、`n_days=37`、`last_error=null`；`n_dropped_missing_price=15761`（資料缺價被剔除的股日，E7）；`bubble_latest.json` 鍵含 `tpex_complete`（E7b） |
| C13 | 股東持股集中度（`norway.twsthr.info`；登記外） | 個股 | 週／NV | — | LG **C**：`ui/tabs/chip_radar.py`（`fetch_chip_concentration`，E13）；VW — → 補列（G-CHIP-RADAR-RIGHTS，#1199 c7469941617；本組重跑 E13c）：(1) `scripts/push_daily_signals.py`（取「大戶比例」做 LINE／Telegram 外送推播徽章；E13 原 grep 範圍不含 `scripts/`，故原漏列）；其 workflow `.github/workflows/push_daily_signals.yml` 的 `on:` 僅 `workflow_dispatch`，檔內註記「排程已停用（user 2026-08-23）」（本組讀檔確認）；是否曾被手動觸發＝**NV**；(2) `src/ui/tabs/tab_stock.py` 首跳呼叫 `render_chip_radar`（`git grep -n render_chip_radar -- src/ui/tabs/tab_stock.py` 確認）；(3) New UI2 consumer＝0（E13c 第二條指令 0 命中）；Cloud 實際入口與是否顯示＝**NV**（沙箱無法驗證） | `src/data/stock/chip_concentration_fetcher.py::fetch_chip_concentration` | 第三方站台：無證據（DPE3 §1.4 b 歸類；**INFERENCE**：DPE3 與舊 CLAUDE.md T3 表未點名 `norway.twsthr.info`，此為同類歸類，非既載登記） | **NV**：無落地檔；缺網路 |

### 2.3 總經

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| M01 | FRED `CPILFESL`（#0）／BLS `CUUR0000SA0`（#2） | 1 序列（+備援） | 月；FRED 月後約 13 天（歸檔 CLAUDE.md §2.3，L1222 起） | — | LG **C**：`ui/tabs/macro/section_state.py`、`src/services/macro_trio_orchestrator.py`（D10 補列；`fetch_cpi_block`，E13，本組重跑 `git grep -lw fetch_cpi_block -- src/ui app.py src/services app_ui2.py` 命中此二檔）；VW **R**（`macro_v2_service`） | `src/data/macro/macro_snapshot.py::fetch_cpi_block`（BLS 為 POST 備援） | FRED：未登錄；BLS：既有文件未見記載 | **NV**：無落地檔（E1）；`FRED_API_KEY` 載入 NV；缺網路 |
| M02 | 台灣製造業 PMI（7 源賽跑；#1）＋落地 `tw_pmi.parquet`／`macro_last_good/tw_pmi.json` | 1 序列 PMI（parquet 欄 `date/pmi/source/fetched_at`，無 NMI） | 月；data.gov.tw 官方頁更新頻率「每1月」 | ~~—~~ → **R**（D5，A1 c7469309833；本組重跑：`macro_cache_reader.py`、`macro_core.py` 在 UI2 閉包；過度近似，見 §5 限制(2)） | LG／VW **R**：`macro_cache_reader::load_tw_pmi_history`（首跳 `macro_engine_inputs`、`risk_cap_apply`）；`macro_snapshot::fetch_tw_pmi_block` | cron：`scripts/update_macro_history.py::fetch_tw_pmi_history`；`macro_core::fetch_tw_pmi`（`PMI_SOURCE_REGISTRY`） | **OGDL1**（dataset 6100；NOTICE 引 G 單組讀頁；取得合法性 NV） | **FACT**：`tw_pmi.json` `value=62.5`、`date=2026-10-01`、`is_proxy=true`、`fetched_at=2026-11-09T19:40:36Z`（E8）；`metadata.json` `tw_pmi` `last_updated=2026-10-01`、`row_count=172`、`fetch_outcome=UNDETERMINED`、`last_error=抓取結果為空`（E3）。#1110 §6 另載 `compute_cache_staleness('tw_pmi')` 因 cadence 未登錄必回 stale（本組未重驗） |
| M03 | NDC 景氣燈號：FinMind `TaiwanBusinessIndicator`／StockFeel／MacroMicro／data.gov.tw 6099（#45–#47） | 1 序列（監測分數＋燈號＋領先指標） | 月 | — | LG **C**：`section_state`（`fetch_ndc_signal_history`、`fetch_ndc_leading_index`，E13）；VW **C**：`page_today`（`fetch_ndc_block`）；另 `src/services/macro_trio_orchestrator.py` 亦為 `fetch_ndc_block` 首跳呼叫者（A1 c7469309833 D10 所列符號之一；本組重跑 `git grep -lw fetch_ndc_block` 命中，此為 consumer 補列、非原差額 M03 列） | `src/data/macro/tw_macro.py::fetch_ndc_signal_history`；`macro_snapshot::fetch_ndc_block` | **FM-T**／data.gov.tw 6099 NV；StockFeel／MacroMicro：無證據 | **NV**：無落地檔；`tw_macro` 註解記載 dgtw 6099 為 ZIP 包 CSV 曾致 production 恆空（原碼註解，已否修復 NV）；缺網路 |
| M04 | CBC M1B／M2（EF15M01；`ms1.json` 為舊識別）／IMF 備援（#43、#44、#52） | 3 欄 `m1b/m2/m1b_m2_gap`（`fetch_finmind_m1m2` docstring） | 月；EF15M01 月後約 27 天（歸檔 CLAUDE.md §2.3 CBC 列與 §4.5，L1235／L1453 實測註記） | — | LG **C**：`section_long.py`、`section_state.py`（`fetch_cbc_m1b_m2`，E13）；`macro_snapshot::fetch_m1b_m2_block`；VW **R** | cron：`scripts/update_macro_history.py::fetch_finmind_m1m2`→`data_cache/finmind_m1m2.parquet`；`src/data/macro/cbc_ef15m01.py` | CBC：無原文；搜尋摘要稱 OGDL v1（DPE3 §1.2，INFERENCE） | **FACT**：`metadata.json` `finmind_m1m2` `last_updated=2026-09-01`、`row_count=239`、`fetch_outcome=NO_NEW_DATA`、`last_error=抓取結果為空`（E3）。`NO_NEW_DATA`≠fresh（#1110 §6） |
| M05 | 台灣出口：MOF `trade-csv`／`trade-api`／FRED `XTEXVA01TWM664S`／海關 `6053`（#48–#51） | 1 序列 YoY | 月；海關 6053 | — | LG／VW **R**：`macro_snapshot::fetch_export_block`（首跳 `macro_trio_orchestrator`）；`macro_v2_service` | `src/data/macro/macro_snapshot.py::fetch_export_block` | MOF／海關：既有文件未見記載；FRED 未登錄 | **NV**：registry 識別 `trade-csv`／`trade-api` 於 `src/` 取數程式 0 命中（E11）；`XTEXVA01TWM664S`、`dataset/6053` 見於 `macro_snapshot`；無落地檔 |
| M06 | data.gov.tw `package_search`（#53） | 事件查詢 | 事件 | — | LG／VW **R**：`macro_snapshot`；`scripts/probe_tw_sources.py` | `src/data/macro/macro_snapshot.py`（字串出現） | 無原文 | **NV**：無落地檔；缺網路 |
| M07 | FinMind `TaiwanCPI_YoY`／`TaiwanUnemployment`（#54、#55；實作走 `TaiwanMacroEconomics`） | 2 序列（CPI YoY、失業率） | 月 | — | ~~**—**~~ → 檔案級 VW／LG **R**（D7，A1 c7469309833；本組重跑：路徑檔 `src/data/macro/tw_macro.py` 在 VW 與 LG 閉包）；**符號級（E13b 類）**：`fetch_tw_cpi_yoy`／`fetch_tw_unemployment` 於 ui／services 無呼叫者（`git grep -lw`，E13；本組並重跑 `git grep -lw <符號> -- src shared scripts` 僅 `tw_macro.py` 自身）＝符號級無呼叫者，與檔案級 R 並存、不矛盾 | `src/data/macro/tw_macro.py::fetch_tw_cpi_yoy`／`fetch_tw_unemployment`→`_finmind_macro_series`（`'dataset': 'TaiwanMacroEconomics'`） | **FM-T** | **FACT**：`_finmind_macro_series` 的 dataset 字面值為 `TaiwanMacroEconomics`（E10），同檔註解自述「同病待另源（見 STATE v19.85）」；ui／services 呼叫者為 0（E13）。`TaiwanMacroEconomics` 於 FinMind 是否存在：NV（缺網路） |
| M08 | FRED `INTDSRTWM193N` CBC 重貼現率（#56） | 1 序列 | 月 | — | ~~**—**~~ → 檔案級 VW／LG **R**（D7，同 M07：`tw_macro.py` 在 VW／LG 閉包）；符號級：`fetch_cbc_discount_rate` ui／services 無呼叫者（E13；`src shared scripts` 亦僅 `tw_macro.py` 自身） | `src/data/macro/tw_macro.py::fetch_cbc_discount_rate` | FRED：未登錄 | **NV**：無落地檔；無 UI 呼叫者；缺網路 |
| M09 | FRED 中國 5 序列：`CHNLOLITONOSTSAM`／`BSCICP03CNM665S`／`CPALTT01CNM659N`／`MABMM301CNM189S`／`DEXCHUS`（#58–#62） | 5 序列 | 月（匯率日） | ~~—~~ → **R**（D6，A1 c7469309833；本組重跑：`shared/fred_series.py`、`macro_core.py` 在 UI2 閉包，過度近似） | LG／VW **R**：`macro_helpers`（`BSCICP03CNM665S`、`MABMM301CNM189S`）、`tab/macro/helpers`；其餘僅 `shared/fred_series.py` 常數 | `shared/fred_series.py`；`macro_core::fetch_fred` | FRED：未登錄 | **NV**：`CHNLOLITONOSTSAM`、`CPALTT01CNM659N` 在 `src/` 取數程式僅見常數定義（E11 變體：`git grep -lF` 僅 `shared/fred_series.py`）；無落地檔 |
| M10 | FRED 其他 series（登記外；`shared/fred_series.py` 11 個 `FRED_*` 常數，E14） | 11 常數；其中 `FRED_NAPM`／`FRED_ISPMANPMI` 註解為 legacy／停更 | 月 | ~~—~~ → **R**（D6，同 M09，A1 c7469309833；本組重跑閉包確認） | LG／VW **R**：`macro_core::fetch_fred` | `shared/fred_series.py`；`src/data/macro/macro_core.py::fetch_fred` | FRED：未登錄 | **NV**：#1110 §6 記載 ISM PMI 兩 series 已停更（原寫「CLAUDE.md §2.3 亦載」已更正：歸檔 CLAUDE.md 中 `停更`／`2016-08` 0 命中，查無此記載）；本組未重驗；無落地檔 |
| M11 | 殖利率差 10Y-2Y／10Y-3M（登記外；定義未訂） | 0（無取數） | — | UI2：`not_provided`（#1110） | — | **無**：`git grep -nE 'DGS2|DGS3MO|T10Y2Y|T10Y3M' -- src shared scripts` 去除 `tab_edu` 後 0 命中（E11） | — | **FACT**：repo 內無該序列取數程式字串（指令可重跑）；定義待客戶（#1110 D3）。屬缺口列，**非**有值 |
| M12 | 本機位階狀態檔 `macro_state.json`／`risk_cap_state.json`＋`session_state['warroom_summary']`（登記外） | 1 位階事實（regime） | 事件／每次刷新 | **C**：`real_feed`→`allocation_service::get_macro_regime(strict=True, require_valid_risk_cap=True)` | VW **C**：`page_today`、`page_find`（`get_macro_regime`） | `src/services/allocation_service.py::get_macro_regime`；`src/services/macro_state_locker.py` | 本機自產；不適用第三方授權 | **FACT**：兩檔皆不在 git 追蹤（E1：`git ls-files data_cache` 無此二檔；#1110 §2 同載 `.gitignore`），全新 Cloud 部署不會有；值存在與否取決於本機是否跑過刷新 |

### 2.4 基本面與估值

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| F01 | FinMind `TaiwanStockMonthRevenue`／MOPS `t21sc03`（#32、#41） | 個股月營收；母體＝查詢代號 | 月；約月後 10 天 | — | LG **C**：`tab_stock`（`fetch_monthly_revenue`）；VW／LG **C**：`shortage_screener_service`（`fetch_batch_monthly_revenue`，E13） | `src/data/stock/monthly_revenue_fetcher.py::fetch_monthly_revenue`；`data_loader`（MOPS 備援） | **FM-T**；MOPS：無原文 | **NV**：無落地檔；需 token 與網路 |
| F02 | FinMind 財報三表＋股本：`TaiwanStockFinancialStatement`／`BalanceSheet`／`CashFlowsStatement`（#33–#35；`share_capital_fetcher` 用 `TaiwanStockBalanceSheet`） | 個股 × 季 | 季；約季後 45 天 | — | LG **C**：`tab_stock`、`tab_stock_grp`、`financial_health_engine`（`fetch_financial_statements`，E13）；VW **C**：`page_inspect`→`financial_health_engine` | `src/data/core/financial_statements_fetcher.py::fetch_financial_statements`；`src/data/stock/quarterly_financials_fetcher.py`；`share_capital_fetcher::fetch_share_capital` | **FM-T** | **NV**：無個股落地檔；需 token 與網路 |
| F03 | MOPS `ajax_t164sb03`／Goodinfo `StockFinDetail` 財報備援（#40、#42） | 個股 × 季 | 季 | — | LG／VW **R**：`data_loader`、`tw_stock_data_fetcher`（~~後者三組閉包皆不可達，見附錄 A~~ → 附錄 A 腳本只處理 `level==0` 的 import，漏掉 `src/data/stock/__init__.py` 第 2 行的相對 import `from . import tw_stock_data_fetcher, picker_fetcher`；本組重跑 `python3 -c "import src.data.stock.picker_fetcher, sys; print('src.data.stock.tw_stock_data_fetcher' in sys.modules)"` → **True**，即執行期 import 任一 `src.data.stock.*` 即載入該模組，故為 **R 級可達**（D9 補正，A1 c7469309833；『三組閉包皆不可達』是腳本盲點的產物，見 §5 限制(4)）） | `src/data/core/data_loader.py`；`src/data/stock/tw_stock_data_fetcher.py` | MOPS：無原文；Goodinfo：無證據 | **NV**：無落地檔；缺網路 |
| F04 | FinMind `TaiwanStockDividend`／yfinance 股利（#38；`dividend_fetcher` 用 `yfinance.Ticker.dividends`） | 個股 × 年 | 年 | — | LG **C**：`valuation_service`、`yield_screener_service`（`fetch_annual_dividends`）；VW **C**：`page_inspect`（`valuation_service::get_stock_dividends`） | `src/data/stock/dividend_fetcher.py::fetch_annual_dividends`；`app_stock_fetchers::fetch_dividend_data` | **FM-T**／Yahoo：無原文 | **NV**：無落地檔；缺網路 |
| F05 | TWSE `BWIBBU_d`／TPEX `tpex_mainboard_peratio_analysis` 殖利率／本益比／PBR（#14） | 全市場個股 × 3 欄（殖利率／PE／PBR） | 日 | — | LG **C**：`tab_stock`／`yield_screener`（`fetch_twse_yield_pe`，E13）；VW **C**：`page_find`→`valuation_service::get_pe_name_maps` | `src/data/stock/yield_pe_fetcher.py::fetch_twse_yield_pe`／`fetch_tpex_yield_pe` | **TWSE-T**；TPEX：無原文 | **NV**：無落地檔；缺網路 |
| F06 | MOPS 全市場財報彙總（`ajax_t163sb04`／`t163sb05`；登記外）→`data_cache/fundamentals/` | 上市 1083＋上櫃 891＝1974 檔（115Q2） | 季；`update_fundamentals.yml` 僅 `workflow_dispatch`，schedule 已停（E6） | — | VW／LG **C**：`fundamental_screener_service`（`load_fundamentals_snapshot`）；`health_history_service` | `src/data/stock/mops_bulk_fetcher.py::fetch_mops_income_bulk`；讀：`src/data/stock/fundamentals_snapshot_loader.py::load_fundamentals_snapshot` | MOPS：無原文 | **FACT**：`fundamentals/latest.json` `roc_year=115`、`season=2`、`coverage.total=1974`、`prev_total=1968`、`updated_at=2026-09-18`（E9）；追蹤的季檔 `sii_114Q1…115Q2`、`otc_114Q1…115Q2` 各 6，共 12（E1） |
| F07 | FinMind `TaiwanStockInfo` 公司基本資料（#39） | 全市場 | 事件 | — | LG／VW **R**：`data_loader`、`etf_fetch`、`market_close_fetcher`；`app.py` | `src/data/core/data_loader.py`（字串出現） | **FM-T** | **NV**：無落地檔；缺網路 |

### 2.5 ETF／基金

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| E01 | yfinance ETF K 線／`Ticker.info`（#63、#64） | 每檔 OHLCV；Info（AUM／Beta／費用率） | 日 | — | LG **C**：`ui/etf/*`（`fetch_etf_price`／`fetch_etf_info`，E13）；VW **C**：`page_hold`（`fetch_etf_info`） | `src/data/etf/etf_fetch.py::fetch_etf_price`／`fetch_etf_info` | Yahoo：無原文 | **NV**：無落地檔；缺網路 |
| E02 | FinMind `TaiwanETFNetAssetValue`（#65）＋官方折溢價 | 每檔 NAV 序列 | 日 | — | LG **C**：`etf_dashboard`、`etf_tab_single`（`fetch_etf_nav_history`）；`fetch_etf_official_premium` 於 ui／services 無直接呼叫（E13），唯一呼叫處為 `src/compute/etf/etf_calc.py::calc_premium_discount`；該函式再往上有舊 UI 呼叫者 `src/ui/etf/etf_tab_single.py`（直接）、`src/ui/etf/etf_dashboard.py` 經 `etf_calc.py::_compute_etf_warroom_row`、`src/services/dividend_station_service.py::fetch_metrics`、`src/compute/etf/etf_scoring_helpers.py::build_etf_score_row`（其上游 consumer 未逐一追，NV）；New UI2（`src/ui2`／`app_ui2.py`／`src/services/ui2`）對 `etf_calc`／`dividend_station_service` 無命中（E13b）；`dividend_station_service::fetch_metrics` 上游是否有 New UI2 consumer：NV | `src/data/etf/etf_fetch.py::fetch_etf_nav_history`／`fetch_etf_official_premium` | **FM-T** | **NV**：無落地檔；缺網路 |
| E03 | TWSE ETF API（`openapi.twse.com.tw/v1/ETF/`、`mis.twse.com.tw all_etf.txt`）／SITCA 費用率（#66） | 每檔 | 日 | — | LG **R**：`etf_fetch`（`fetch_sitca_expense_ratio`、`fetch_etf_holdings`） | `src/data/etf/etf_fetch.py` | **TWSE-T**；SITCA：無條款原文，`docs/DECISIONS.md` DEC-189「邊界」條載「替代來源（含 SITCA）之使用權利屬 DG-LIC、NOT VERIFIED」 | **NV**：無落地檔；缺網路。registry 識別 `ETF/v1` 為字串形式不同，E11 無法以該字串命中 |

### 2.6 新聞

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| N01 | Google News RSS 中／英（#67、#68） | 事件文字（非數值） | 事件 | — | LG **C**：`app.py`、`tab_macro`、`tab_stock`（`fetch_macro_news`／`fetch_stock_news`，E13） | `src/data/news/news_fetcher.py::fetch_macro_news`／`fetch_stock_news` | 既有文件未見記載（T4 僅文本，歸檔 CLAUDE.md §2.1 T4 列 L1192） | **NV**：無落地檔；缺網路 |
| N02 | CNBC／Yahoo Finance RSS（#69、#70） | 事件文字 | 事件 | — | LG **R**：`news_fetcher`（含 `search.cnbc.com`、`finance.yahoo.com/news` 字串） | `src/data/news/news_fetcher.py` | 同 N01 | **NV**：同 N01 |

### 2.7 其他

| ID | 來源（registry 序號） | 分母 | 發布週期 | 新 UI2 consumer | 舊 UI／views consumer | 取數路徑 | 權利狀態 | 接線≠有值 |
|---|---|---|---|---|---|---|---|---|
| X01 | Google Sheet 持股（登記外） | 使用者試算表；工作表欄位依 `sheet_readonly_client` | 使用者編輯 | **C**：`ui2_holdings_readonly_service::run_holdings_readonly`→`sheet_readonly_client::read_portfolio_sheet`（旗標預設關；`app_ui2.py` 第四個例外 import） | VW **C**：`page_hold`／`page_me`（`portfolio_binding_service`）；LG **R**（`gsheet_portfolio`） | `src/data/portfolio/sheet_readonly_client.py::read_portfolio_sheet`；`gsheet_portfolio.py` | 使用者資產；歸檔 CLAUDE.md §-1.5.F 判定 3（`docs/archive/historical/CLAUDE_MD_PRE_B3_2026-12-06.md` L873–874「使用者資產，任何情況下不得由 GC 觸及」；原寫「§-1.5.1c」標籤有誤）；授權文件未見 | **NV**：需 `[google_oauth]` 與使用者 Sheet；repo 無樣本 |
| X02 | Gemini（#75） | 文字生成（非資料來源） | 事件 | — | LG／VW **C**：`app_ai_service`、`ai_qa_service`、`financial_health_engine`、`page_why`、`page_hold` | `src/services/app_ai_service.py::gemini_call` | 既有文件未見記載 | **NV**：UI2 無 Gemini 路徑，OneBrain 硬編 `not_provided`（#1110 §2）；需 `GEMINI_API_KEY` |
| X03 | 連線診斷探測（Yahoo 首頁＋NAS 中繼；非資料來源） | 最多 4 個請求（`MAX_REQUESTS=4`） | 使用者按鈕 | **C**：`connection_diag_service::run_connection_check`（`app_ui2.py` 第一個例外 import） | VW／LG：`—`（閉包不可達） | `src/services/connection_diag_service.py::run_connection_check` | — | **NV**：僅回連線狀態，不產生資料值；FinMind／TWSE／NAS 代理固定「尚未檢查」（檔頭） |
| X04 | 系統歷史 Sheet（risk cap；登記外） | 歷史列 | 事件 | — | LG **R**：`src/data/risk_cap/history.py` | `src/data/risk_cap/history.py::read_history_records`；`GspreadWorksheetAdapter` | 本專案自產 | **NV**：檔頭記載「尚未核准正式 production 排程寫入」（`PRODUCTION_WRITE_APPROVED=False`）；repo 無落地樣本 |
| X05 | 前進式驗證帳本 `data_cache/forward_test/picks.parquet`；`macro_forward_test/signals.parquet`（登記外） | 凍結選股列／總經訊號列 | 月（cron `0 6 2 * *`）；總經訊號日（cron `40 9 * * 1-5`）（E6） | — | LG **R**：`forward_test_store`；`macro_fwd_test_store`：三組閉包皆 — | `src/data/portfolio/forward_test_store.py`；`src/data/macro/macro_fwd_test_store.py` | 本專案自產 | **NV**：兩個 parquet 皆在 git 追蹤（E1）但本環境無法開啟，內容 NV |
| X06 | `data_cache/health_watchlist.json` | 清單 | — | — | — | `scripts/*`（health history；workflow schedule 已註解停用，E6） | 本專案自產 | **FACT**：`stocks` 為空陣列 `[]`（`cat data_cache/health_watchlist.json`），檔內說明該 workflow 僅保留 `workflow_dispatch` |
| X07 | PMI 官方快取 producer（`official_pmi_csv`／`official_pmi_store`，登記外） | 1 端點（data.gov.tw 6100 CSV；表頭 `Date,PMI,NMI`） | 月 | — | 三組閉包皆 —（附錄 A：`official_pmi_*` U2／VW／LG 皆不可達；測試 `test_official_pmi_not_imported_by_production.py` 存在） | `src/data/macro/official_pmi_csv.py`；`src/data/macro/official_pmi_store.py`；`src/services/official_pmi_cache_producer.py` | OGDL1（同 M02） | **FACT**：`data_cache/official_pmi/` 目錄不存在（`ls`，E2b）；git 追蹤無該快取檔 |

## 3. 彙總（由附錄 B 的 E15 指令重跑得出；未含逐列人工覆核）

| 項目 | 數 |
|---|---|
| 列數（A01–A17、C01–C13、M01–M12、F01–F07、E01–E03、N01–N02、X01–X07） | 61 |
| 接線≠有值 欄開頭標 FACT 的列 | 17 |
| 同欄標 NV 的列 | 44 |
| DATA_REGISTRY 登記數（ast） | 76 |

（計數以附錄 B 的 E15 指令對本檔機器計算；若輸出與本表不符，以指令輸出為準並視為本表錯誤。注意：A13 標 FACT 但僅部分；M12／M11／X06／X07 的 FACT 是「缺席或宣告結果」的事實，不是「有值」。）

## 4. 觀察（不是建議、不是動工授權）

1. **UI2 實際有取數呼叫的來源只有五類**（A01 `^TWII` 落地、A09／A16 本機日 K、A10 FMTQIK 現場取數、M12 本機位階狀態、X01 Google Sheet，另 X03 為連線診斷）。其中 A09、A10、A16、X01 皆為「旗標預設關」，需本機 loopback 與使用者按鈕；M12 兩個狀態檔不在 git 內。
2. **「有 consumer」與「有落地值」多半不同列**：總經類（A04–A06、M01、M03、M05）在 repo 內完全沒有落地檔（E1），其「值」只存在於線上取數；舊 UI 有呼叫者不等於可在沙箱證明有值。
3. **登記有、`src/` 取數字串 0 命中**的識別（E11）：`HG=F`、`goodinfo-margin`、`wearn-margin`、`dayMargin`、`trade-csv`、`trade-api`、`NDC_signal_v2` 等；這只是字串層證據，不等於未實作。
4. **FinMind CPI／失業率取數程式（M07）在 ui／services 無呼叫者**，且其 dataset 字面值於原碼註解被自述為「同病待另源」；「同名 dataset 不存在」之說原引 CLAUDE.md §2.1，但歸檔 CLAUDE.md 中 `TaiwanMacroEconomics` 0 命中、查無出處，真偽 NV。
5. **FMTQIK 官方快取 producer 有排程（A11）但 `data_cache/official/` 只有 NOTICE.md**。

## 5. 附錄 A：靜態 import 閉包腳本（重跑 consumer 可達性）

```python
# 於 repo 根目錄執行；只用標準庫。輸出三組閉包大小並可 dump json。
import ast, os, re, json, sys
def modfile(m):
    p = m.replace('.', '/')
    if os.path.isfile(p + '.py'): return p + '.py'
    if os.path.isfile(p + '/__init__.py'): return p + '/__init__.py'
cache = {}
def imports(f):
    if f in cache: return cache[f]
    try: t = ast.parse(open(f, encoding='utf8').read())
    except Exception: cache[f] = set(); return set()
    out = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            for a in n.names: out.add(a.name)
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            out.add(n.module)
            for a in n.names: out.add(n.module + '.' + a.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and f.endswith('__init__.py'):
            if re.fullmatch(r'(src|shared|infra)(\.[A-Za-z0-9_]+)+', n.value): out.add(n.value)
    res = set()
    for m in out:
        if m.split('.')[0] in ('src', 'shared', 'infra', 'app', 'app_ui2'):
            mf = modfile(m)
            if mf: res.add(mf)
            parts = m.split('.')
            for i in range(1, len(parts)):
                pf = modfile('.'.join(parts[:i]))
                if pf and pf.endswith('__init__.py'): res.add(pf)
    cache[f] = res; return res
def closure(entries, cut=None):
    seen, st = set(), [e for e in entries if os.path.isfile(e)]
    while st:
        f = st.pop()
        if f in seen or (cut and cut(f)): continue
        seen.add(f); st.extend(imports(f) - seen)
    return seen
def listpy(d): return [os.path.join(r, x) for r, _, fs in os.walk(d) for x in fs if x.endswith('.py')]
U2 = closure(['app_ui2.py'] + listpy('src/ui2') + listpy('src/services/ui2'))
VW = closure(listpy('src/ui/views'))
LG = closure(['app.py'] + listpy('src/ui/tabs') + listpy('src/ui/etf') + listpy('src/ui/pages'),
             cut=lambda f: f.startswith('src/ui/views/'))
print(len(U2), len(VW), len(LG))   # 本次量測：127 242 321
```

**限制**：(1) 只看 `import`／`from … import` 與 `__init__.py` 內的模組路徑字串；動態 import、`importlib`、`getattr`、字串組路徑看不到。(2) 函式層級 import（`def` 內）也算入閉包，故為**過度近似**（如 UI2 閉包含 `macro_core`，是因 `macro_cache_reader` 內有該 import，但 `real_feed` 路徑只呼叫 parquet 讀取函式）。(3) 結果＝「可達」，**不是**「被呼叫」；(4)（2026-12-07 補，D9）**不處理相對 import**（`n.level != 0` 被略過，如 `src/data/stock/__init__.py` 的 `from . import tw_stock_data_fetcher, picker_fetcher`），故 `tw_stock_data_fetcher` 等經相對 import 載入的模組在 U2／VW／LG 被低估為 ∅；表內 **C** 皆另以 `git grep -lw <符號>` 或原碼檔頭註記佐證。

## 6. 附錄 B：證據指令（皆於 repo 根目錄執行；初稿量測於 base `227c134a`，已於 main `6f7b0315` 經 O-1378 複驗，本次補正僅重跑 E02 相關 `git grep` 與 E15）

| ID | 指令／檔案 | 本次輸出摘要 |
|---|---|---|
| E1 | `git ls-files data_cache` | 31 個追蹤檔：`twii_ohlcv`／`finmind_inst`／`finmind_margin`／`finmind_m1m2`／`tw_pmi` parquet、`metadata.json`、`fundamentals/*`（12 季檔＋`latest.json`）、`sector_flow/*`（5 檔）、`forward_test/picks.parquet`、`macro_forward_test/signals.parquet`、`macro_last_good/tw_pmi.json`、`health_watchlist.json`、`official/NOTICE.md`、`NOTICE.md`、`.gitkeep`；`git ls-files data_cache \| grep -ciE 'vix\|dxy\|tnx\|us10y\|fred\|dgs'` → **0** |
| E2 | `git ls-files data_cache/official`；`ls data_cache/official` | 僅 `NOTICE.md` |
| E2b | `ls data_cache/official_pmi` | `No such file or directory` |
| E3 | `cat data_cache/metadata.json` | `twii_ohlcv` 2026-11-09／4913；`finmind_inst` 2026-11-09／4939；`finmind_margin` 2026-11-09／4939；`finmind_m1m2` 2026-09-01／239／`NO_NEW_DATA`；`tw_pmi` 2026-10-01／172／`UNDETERMINED`；`updated_at=2026-11-09T19:40:36Z` |
| E4 | 以 `ast.parse` 讀 `src/data/core/data_registry.py`，取 `DATA_REGISTRY` 賦值節點 `ast.literal_eval` 後 `len()` | **76**；各 `category` 計數與 `DATASTATION.md` 分類統計表一致（已逐類核對一致：2／8／8／12／12／16／5／4／4／4／1） |
| E5 | 附錄 A 腳本 | `127 242 321` |
| E6 | `grep -n -B2 'cron:' .github/workflows/{update_macro_history,update_sector_flow,update_macro_forward_test,update_forward_test,publish_official_twse_daily}.yml` | 每日 UTC 09:00；每日 UTC 09:30；平日 UTC 09:40；每月 2 日 UTC 06:00；平日 UTC 09:23。`update_fundamentals.yml`（schedule 段已停用）與 `update_health_history.yml`（schedule 已註解）；`update_official_twse_cache.yml` 僅 `workflow_dispatch` |
| E7 | `cat data_cache/sector_flow/metadata.json` | `last_updated=2026-11-09`、`row_count=1716`、`n_days=37`、`last_error=null`、`per_day.20261109` `twse_inst=17119`、`tpex_inst=911`、`written=true`；`coverage.n_dropped_missing_price=15761`、`n_sectors=46` |
| E7b | `python3 -c "import json;print(len(json.load(open('data_cache/sector_flow/ticker_sector.json'))));print(list(json.load(open('data_cache/sector_flow/bubble_latest.json'))))"` | `3174`；鍵含 `n_trading_days_used`、`tpex_complete`、`sectors` |
| E8 | `cat data_cache/macro_last_good/tw_pmi.json` | `value 62.5`、`date 2026-10-01`、`is_proxy true`、`source data.gov.tw/6100` |
| E9 | `cat data_cache/fundamentals/latest.json` | `roc_year 115`、`season 2`、`coverage` sii 1083／otc 891／total 1974／prev_total 1968 |
| E10 | `git grep -n "'dataset': *'TaiwanMacroEconomics'" -- src`；`git grep -n '同病待另源' -- src` | `src/data/macro/tw_macro.py` 各 1 命中 |
| E11 | `git grep -lF -- '<識別字串>' -- src shared scripts app.py`（排除 `data_registry`／`edu`／`tab_edu`） | `HG=F`、`goodinfo-margin`、`wearn-margin`、`dayMargin`、`NDC_signal_v2`、`trade-csv`、`trade-api`、`IMF-M1B`、`ETF/v1`、`cpx-api`、`CUUR0000SA0` → 0 檔；`DGS2\|DGS3MO\|T10Y2Y\|T10Y3M` 去 `tab_edu` 後 0 命中 |
| E12 | `python3 -c "import pyarrow"`；`python3 -c "import fastparquet"` | 兩者皆 `ModuleNotFoundError`（`pandas` 可用）；故未開任何 parquet。**2026-12-07 補註**：第二組 A1（c7469281659、c7469309833）環境 `pyarrow 24.0.0` 可用（fastparquet 仍無），其以 `python3 -c "import pandas as pd;d=pd.read_parquet('data_cache/<name>.parquet');print(len(d),d['date'].max())"` 開 5 個 parquet：`twii_ohlcv` 4913／2026-11-09、`finmind_inst` 4939／2026-11-09、`finmind_margin` 4939／2026-11-09、`finmind_m1m2` 239／2026-09-01、`tw_pmi` 172／2026-10-01，**與 `metadata.json` 記載一致**（`fundamentals`／`sector_flow`／`forward_test` 等其餘 parquet A1 未開＝NV）。**本組補正環境仍無 pyarrow（本組 `python3 -c 'import pyarrow'` 重試仍 `ModuleNotFoundError`，不得 pip install），此段為引用 A1，本組未重跑** |
| E13 | `git grep -lw <符號> -- src/ui app.py src/services app_ui2.py` | 例：`load_twii_close`→僅 `market_twii_view_service`；`fetch_tw_cpi_yoy`／`fetch_tw_unemployment`／`fetch_cbc_discount_rate`／`fetch_etf_official_premium`／`fetch_mops_income_bulk`／`fetch_tpex_close_day`／`fetch_twse_close_day`→無命中；`read_portfolio_sheet`→僅 `ui2_holdings_readonly_service`；其餘符號見各列 |
| E13b | `git grep -n -E 'etf_calc\|dividend_station_service' -- src/ui2 src/services/ui2 app_ui2.py`；`git grep -n calc_premium_discount -- src/ui src/services app.py` | 前者無命中（New UI2 側）；後者命中 `etf_tab_single`、`etf_dashboard`（import）、`dividend_station_service::fetch_metrics`（2026-12-07 補正實跑）；另命中 `src/ui/etf/etf_tab_grp_compare.py:299`（**註解字串，非呼叫**；D12，A1 c7469309833，本組重跑同指令確認） |
| E13c | `git grep -n fetch_chip_concentration -- . ':!docs' ':!tests'`；`git grep -ln "chip_concentration_fetcher\|chip_radar\|fetch_chip_concentration" -- app_ui2.py src/ui2 src/services/ui2`；`git grep -n render_chip_radar -- src/ui/tabs/tab_stock.py` | 第一條（含 `scripts/` 範圍；**E13 原 grep 範圍為 `src/ui app.py src/services app_ui2.py`，不含 `scripts/`**）：除 `ARCHITECTURE.md`／`STATE.md` 敘述外，命中定義檔 `chip_concentration_fetcher.py`、`src/ui/tabs/chip_radar.py`（import 與呼叫）、`scripts/push_daily_signals.py`（L77–78）；第二條（New UI2）：0 命中（exit 1）；第三條：`tab_stock.py` 於 `from src.ui.tabs import render_chip_radar` 與 `render_chip_radar(sid2)` 命中（2026-12-07 補正實跑） |
| E14 | `grep -cE '^FRED_' shared/fred_series.py` | 11 |
| E15 | `grep -E '^\| ([ACMFNX][0-9]+\|E0[0-9]) \|' docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md \| awk -F'\|' '{print $(NF-1)}' \| sed 's/^ *//' \| cut -c1-8 \| sort \| uniq -c`（第九欄開頭 `**FACT**`／`**NV**` 計數；模式涵蓋 E01–E03 ETF 列，不含附錄 `E1`–`E15`） | 17 FACT／44 NV（共 61 列）；A1 補正（D1–D12）後本組重跑未轉義 `\|` 之同指令，輸出仍 17／44、列數 61（宣告值＝實際值；補正未動「接線≠有值」欄） |

## 7. 本組自陳的限制

- 單組產出、單次通讀；consumer 判讀（C／R／—）依附錄 A 與 `git grep` 符號，**未做執行期追蹤**；四個「例外 import」的描述取自 `app_ui2.py` 檔頭註記與各 service 檔頭，未跑測試驗證旗標行為。
- 權利欄全為既有文件轉錄；其中 data.gov.tw／OGDL 內容引自 NOTICE 自述的 G 單組讀頁；**本組沒有連網、沒有讀過任何官方條款頁**。
- 本表不含任何 freshness 判定（未套任何天數門檻）；A01 的「距量測日 27 天」只是日期減法。

## 8. W-D9-1-2 增補（只讀；#1199 c7529394336；AI2 派工 W-D9-1-2）

> **性質**：盤點證據增補，docs-only。**不是 SSOT、不是授權、不是法律意見、不是投資判斷**；不換來源、不改任何值、不解 `DG-LIC`／FinMind 商業權利 HOLD。**不重做 §2 原盤點，只補缺口**。作者＝A1（單組）；非作者驗收（G1 權利＋O1）前，本節 FACT 未經第二組複驗＝**NV**。

### 8.1 D9-1 登記 × 落地 × 權利對帳

**量測**：main `9e45783b`（本 PR 分支基底）；2026-12-08。**只讀、不連網、不改任何值**。本節是對帳證據，不是授權、不是法律意見、不解 `DG-LIC`（HOLD 未解除，DPE3 §1.3）。

**重跑指令**（repo 根目錄；輸出為本節第 1、2 點的計數與清單）：

```bash
python3 - <<'PY'
import ast,re
t=ast.parse(open('src/data/core/data_registry.py').read())
for n in t.body:
    if isinstance(n,(ast.Assign,ast.AnnAssign)):
        tg=n.targets[0] if isinstance(n,ast.Assign) else n.target
        if getattr(tg,'id','')=='DATA_REGISTRY': print(len(ast.literal_eval(n.value)))
PY
python3 - <<'PY'
import re
r=[l for l in open('docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md',encoding='utf-8') if re.match(r'\| [A-Z]\d{2} \|',l) and len([c for c in l.strip().strip('|').split(' | ')])==9]
print(len(r))   # 61＝R2 §2 九欄列（E10–E15 為附錄 B 的三欄列，不計）
PY
```

**對帳結果（FACT，腳本見 PR 描述）**

1. `DATA_REGISTRY` ast 解析＝**76** 項（與 §0 第 1 點、DATASTATION.md 附錄「76」一致）。
2. 以 R2 §2 九欄表（61 列）「來源（registry 序號）」欄解析 `#N`：registry 序號 0–75 **全部**至少被一列引用（無「登記有、R2 無」）；R2 引用序號無超出 0–75（無「R2 有、登記無」）；**唯一一個序號被兩列引用＝#13（A10 現場取數、A11 官方快取 producer，屬同一 registry 項對兩個落地角色，非錯誤）**。
3. 序號在對應 R2 列全文「逐字」找不到 identifier 的 12 項（**不判為錯誤**：R2 以別名／來源名描述，需人工對讀確認；NV＝未逐項人工確認）：#1 cier-pmi、#17 MI_INDEX、#35 TaiwanStockCashFlowsStatement、#44 cpx-api、#46 NDC_signal_v2、#47 NDC_signal_dgtw6099、#52 IMF-M1B、#67 gnews-tw、#68 gnews-en、#69 cnbc-rss、#70 yahoo-finance-rss、#75 gemini-2.5-flash。
4. **R2 有列、但無 registry 序號者（15 列，＝登記外或非資料來源，FACT：解析結果）**：A15、A16、A17、C12、C13、M10、M11、M12、F06、X01、X03、X04、X05、X06、X07。其權利／落地狀態見 R2 原列，本節不重做。
5. **落地×NOTICE**：git 追蹤 `data_cache/` 共 31 檔＝3 個非資料檔（`.gitkeep`、`NOTICE.md`、`official/NOTICE.md`）＋28 個資料檔。`data_cache/NOTICE.md` 自述只涵蓋 `tw_pmi.parquet`、`macro_last_good/tw_pmi.json`（2 檔），「不涵蓋 data_cache 內其他檔案」；`data_cache/official/NOTICE.md` 涵蓋 `data_cache/official/` 內 FMTQIK 三檔，但該目錄 git **只追蹤 NOTICE.md 本身**（無快取檔）。故其餘 **26 個資料檔無 NOTICE 顯名涵蓋＝NV（不推論有／無授權）**。

**欄位定義**（避免推論）：
- **研究用途依據（≠取數授權）**（原欄名「可研究」，G1 SHOULD-1 改名）：只轉錄 GPT c7529394336 對**盤點工作**的通則原文「允許既有合法唯讀盤點、來源權利、業務鍵／日期／版本／單位／PIT／consumer、……免費來源及舊引擎重用研究現在並行」；**這不是個別來源的放行，更不是取數授權（研究≠正式取數授權；研究≠接入）**。真資料寫入、搬移、刪除、權限、部署仍逐項 Gate。每列另附 DPE3 §1.2 對該來源的條款線索（原文轉錄，未證實者標 INFERENCE／NV）。
- **可正式用**：只轉錄既有文件對該來源的權利記載；`DG-LIC` 全站 HOLD 未解除（DPE3 §1.3）→ **無任何一列可在本節標「可」**；一律寫「NV／不可宣告」並附該來源既有權利記載。

| # | identifier | 來源 | R2 列 | DPE3 §1.2 對應 | R2 權利欄（轉錄） | 研究用途依據（≠取數授權） | 可正式用 |
|---|---|---|---|---|---|---|---|
| 0 | CPILFESL | FRED | M01 | FRED：未登錄（NOT VERIFIED） | M01:FRED：未登錄；BLS：既有文件未見記載 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 1 | cier-pmi | CIER-EN／政府資料開放平臺／NDC／CIER 首頁／StockFeel／鉅亨／CIER cid8（7 源並行） | M02 | data.gov.tw：PARTIALLY VERIFIED（OGDL 轉錄本；適用本專案 NV） | M02:OGDL1（dataset 6100；NOTICE 引 G 單組讀頁；取得合法性 NV） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅 OGDL 轉錄本 | NV（DG-LIC HOLD；不可宣告） |
| 2 | CUUR0000SA0 | BLS | M01 | §1.2 無此來源列＝NV | M01:FRED：未登錄；BLS：既有文件未見記載 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 3 | ^DJI | yfinance | A03 | Yahoo：NOT VERIFIED（無官方文字） | A03:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 4 | ^GSPC | yfinance | A03 | Yahoo：NOT VERIFIED（無官方文字） | A03:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 5 | ^IXIC | yfinance | A03 | Yahoo：NOT VERIFIED（無官方文字） | A03:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 6 | ^SOX | yfinance | A03 | Yahoo：NOT VERIFIED（無官方文字） | A03:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 7 | DX-Y.NYB | yfinance | A04 | Yahoo：NOT VERIFIED（無官方文字） | A04:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 8 | ^TNX | yfinance | A05 | Yahoo：NOT VERIFIED（無官方文字） | A05:FRED：未登錄；Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 9 | ^VIX | yfinance | A06 | Yahoo：NOT VERIFIED（無官方文字） | A06:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 10 | HG=F | yfinance | A07 | Yahoo：NOT VERIFIED（無官方文字） | A07:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 11 | ^TWII | yfinance | A01 | Yahoo：NOT VERIFIED（無官方文字） | A01:Yahoo：無條款原文（NV；BACKLOG DGLIC-PER-DATASET-MATRIX〔DEC-184 (三)〕另載 Yahoo Help SLN2310 一句，非完整 ToS、非特指 ^TWII；Yahoo ToS 未取得）；DPE3 §1.5 列為對帳疑點一 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 12 | ^TWOII | yfinance | A02 | Yahoo：NOT VERIFIED（無官方文字） | A02:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 13 | FMTQIK | TWSE OpenAPI | A10、A11 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | A10:OGDL1（data.gov.tw 11672；data_cache/official/NOTICE.md；取得合法性 NV）；另：客戶 DEC-231（#1199 c7434089683）僅對 11672／11755 兩端點直接授權自動取得，不外推；DG-LIC／DG-PIT／DG-COV／DG-SCOPE／I1144-WIRING-GATE／DEC-227 不因此解除，法律充分性 NV；DG-LIC 仍 HOLD；A11:OGDL1；取得頻率為本專案自訂保守規則（NOTICE）；另：客戶 DEC-231（#1199 c7434089683）對本端點的取得授權（僅 11672／11755，不外推；DG-LIC 仍 HOLD、其餘 Gate 不解除、法律充分性 NV） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 14 | BWIBBU_d | TWSE OpenAPI | F05 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | F05:TWSE-T；TPEX：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 15 | STOCK_DAY_AVG_ALL | TWSE OpenAPI | A13 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | A13:TWSE-T；TPEX：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 16 | t187ap03_L | TWSE OpenAPI | A13 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | A13:TWSE-T；TPEX：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 17 | MI_INDEX | yfinance ^TWII 估算(主)+精確源覆蓋 | A12 | Yahoo：NOT VERIFIED（無官方文字） | A12:估算部分取自 Yahoo：無原文；TWSE-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 18 | TWT49U | TWSE | A14 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | A14:TWSE-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 19 | BFI82U | TWSE | C01 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | C01:TWSE-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 20 | T86 | TWSE | C02 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | C02:TWSE-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 21 | MI_MARGN | TWSE | C05 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | C05:TWSE-T／FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 22 | tpex_mainboard | TPEX OpenAPI | A13 | TPEX：NOT VERIFIED（無原文） | A13:TWSE-T；TPEX：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止自動化下載」搜尋摘要線索；不得套用 TWSE 條款 | NV（DG-LIC HOLD；不可宣告） |
| 23 | insti_dailyTrade | TPEX | C07 | TPEX：NOT VERIFIED（無原文） | C07:TPEX：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止自動化下載」搜尋摘要線索；不得套用 TWSE 條款 | NV（DG-LIC HOLD；不可宣告） |
| 24 | largeTraderFutQry | TAIFEX | C08 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C08:TAIFEX：僅一句無依據（DPE3 §1.2），不可引用 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 25 | futContractsDate | TAIFEX | C09 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C09:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 26 | futDailyMarketReport | TAIFEX | C09 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C09:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 27 | callsAndPutsDate | TAIFEX | C09 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C09:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 28 | pcRatio | TAIFEX | C10 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C10:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 29 | 前五大留倉 | TAIFEX | C11 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C11:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 30 | 前十大留倉 | TAIFEX | C11 | TAIFEX：僅一句無依據，不可引用（NOT VERIFIED） | C11:同 C08 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅一句無依據，不可引用 | NV（DG-LIC HOLD；不可宣告） |
| 31 | TaiwanStockPrice | FinMind | A09 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | A09:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 32 | TaiwanStockMonthRevenue | FinMind | F01 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F01:FM-T；MOPS：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 33 | TaiwanStockFinancialStatement | FinMind | F02 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F02:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 34 | TaiwanStockBalanceSheet | FinMind | F02 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F02:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 35 | TaiwanStockCashFlowsStatement | FinMind | F02 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F02:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 36 | TaiwanStockInstitutionalInvestorsBuySell | FinMind | C04 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | C04:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 37 | TaiwanStockTotalInstitutionalInvestors | FinMind | C03 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | C03:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 38 | TaiwanStockDividend | FinMind | F04 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F04:FM-T／Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 39 | TaiwanStockInfo | FinMind | F07 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | F07:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 40 | ajax_t164sb03 | MOPS | F03 | MOPS：NOT VERIFIED（無原文） | F03:MOPS：無原文；Goodinfo：無證據 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：無原文 | NV（DG-LIC HOLD；不可宣告） |
| 41 | t21sc03 | MOPS | F01 | MOPS：NOT VERIFIED（無原文） | F01:FM-T；MOPS：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：無原文 | NV（DG-LIC HOLD；不可宣告） |
| 42 | StockFinDetail | Goodinfo | F03 | §1.2 無此來源列＝NV | F03:MOPS：無原文；Goodinfo：無證據 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 43 | ms1.json | CBC | M04 | CBC：NOT VERIFIED（無原文） | M04:CBC：無原文；搜尋摘要稱 OGDL v1（DPE3 §1.2，INFERENCE） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：無原文 | NV（DG-LIC HOLD；不可宣告） |
| 44 | cpx-api | CBC | M04 | CBC：NOT VERIFIED（無原文） | M04:CBC：無原文；搜尋摘要稱 OGDL v1（DPE3 §1.2，INFERENCE） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：無原文 | NV（DG-LIC HOLD；不可宣告） |
| 45 | TaiwanBusinessIndicator | FinMind | M03 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | M03:FM-T／data.gov.tw 6099 NV；StockFeel／MacroMicro：無證據 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 46 | NDC_signal_v2 | StockFeel | M03 | §1.2 無此來源列＝NV | M03:FM-T／data.gov.tw 6099 NV；StockFeel／MacroMicro：無證據 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 47 | NDC_signal_dgtw6099 | data.gov.tw | M03 | data.gov.tw：PARTIALLY VERIFIED（OGDL 轉錄本；適用本專案 NV） | M03:FM-T／data.gov.tw 6099 NV；StockFeel／MacroMicro：無證據 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅 OGDL 轉錄本 | NV（DG-LIC HOLD；不可宣告） |
| 48 | trade-csv | MOF | M05 | §1.2 無此來源列＝NV | M05:MOF／海關：既有文件未見記載；FRED 未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 49 | trade-api | MOF | M05 | §1.2 無此來源列＝NV | M05:MOF／海關：既有文件未見記載；FRED 未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 50 | XTEXVA01TWM664S | FRED | M05 | FRED：未登錄（NOT VERIFIED） | M05:MOF／海關：既有文件未見記載；FRED 未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 51 | dataset/6053 | data.gov.tw | M05 | data.gov.tw：PARTIALLY VERIFIED（OGDL 轉錄本；適用本專案 NV） | M05:MOF／海關：既有文件未見記載；FRED 未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅 OGDL 轉錄本 | NV（DG-LIC HOLD；不可宣告） |
| 52 | IMF-M1B | IMF | M04 | §1.2 無此來源列＝NV | M04:CBC：無原文；搜尋摘要稱 OGDL v1（DPE3 §1.2，INFERENCE） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 53 | package_search | data.gov.tw | M06 | data.gov.tw：PARTIALLY VERIFIED（OGDL 轉錄本；適用本專案 NV） | M06:無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅 OGDL 轉錄本 | NV（DG-LIC HOLD；不可宣告） |
| 54 | TaiwanCPI_YoY | FinMind | M07 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | M07:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 55 | TaiwanUnemployment | FinMind | M07 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | M07:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 56 | INTDSRTWM193N | FRED | M08 | CBC：NOT VERIFIED（無原文） | M08:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：無原文 | NV（DG-LIC HOLD；不可宣告） |
| 57 | TWD=X | Yahoo | A08 | Yahoo：NOT VERIFIED（無官方文字） | A08:Yahoo 無原文；FRED 未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 58 | CHNLOLITONOSTSAM | FRED | M09 | FRED：未登錄（NOT VERIFIED） | M09:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 59 | BSCICP03CNM665S | FRED | M09 | FRED：未登錄（NOT VERIFIED） | M09:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 60 | CPALTT01CNM659N | FRED | M09 | FRED：未登錄（NOT VERIFIED） | M09:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 61 | MABMM301CNM189S | FRED | M09 | FRED：未登錄（NOT VERIFIED） | M09:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 62 | DEXCHUS | FRED | M09 | FRED：未登錄（NOT VERIFIED） | M09:FRED：未登錄 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：未登錄 | NV（DG-LIC HOLD；不可宣告） |
| 63 | (各 ETF .TW) | yfinance | E01 | Yahoo：NOT VERIFIED（無官方文字） | E01:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 64 | Ticker.info | yfinance | E01 | Yahoo：NOT VERIFIED（無官方文字） | E01:Yahoo：無原文 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 65 | TaiwanETFNetAssetValue | FinMind | E02 | FinMind：PARTIALLY VERIFIED（條款摘錄 2026-10-31；方案等級／商業 NV） | E02:FM-T | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：條款摘錄 PARTIALLY VERIFIED；商業／方案 NV | NV（DG-LIC HOLD；不可宣告） |
| 66 | ETF/v1 | TWSE OpenAPI | E03 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | E03:TWSE-T；SITCA：無條款原文，docs/DECISIONS.md DEC-189「邊界」條載「替代來源（含 SITCA）之使用權利屬 DG-LIC、NOT VERIFIED」 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 67 | gnews-tw | Google News | N01 | §1.2 無此來源列＝NV | N01:既有文件未見記載（T4 僅文本，歸檔 CLAUDE.md §2.1 T4 列 L1192） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 68 | gnews-en | Google News | N01 | §1.2 無此來源列＝NV | N01:既有文件未見記載（T4 僅文本，歸檔 CLAUDE.md §2.1 T4 列 L1192） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 69 | cnbc-rss | CNBC | N02 | §1.2 無此來源列＝NV | N02:同 N01 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 70 | yahoo-finance-rss | Yahoo Finance | N02 | Yahoo：NOT VERIFIED（無官方文字） | N02:同 N01 | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：僅第三方 yfinance「personal use only」線索（INFERENCE，非 Yahoo 文字） | NV（DG-LIC HOLD；不可宣告） |
| 71 | margin.aspx | HiStock | C06 | §1.2 無此來源列＝NV | C06:T3 站台：無證據（DPE3 §1.4 b） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 72 | goodinfo-margin | Goodinfo | C06 | §1.2 無此來源列＝NV | C06:T3 站台：無證據（DPE3 §1.4 b） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 73 | dayMargin | TWSE | C06 | TWSE：§1.2 原為無原文；R2 補正＝TWSE-T 現行頁已有原文，涵蓋各端點未判定 | C06:T3 站台：無證據（DPE3 §1.4 b） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2：有未證實（INFERENCE）「禁止未經同意自動化下載」搜尋摘要線索；R2 另記 TWSE-T 原文，涵蓋各端點未判定 | NV（DG-LIC HOLD；不可宣告） |
| 74 | wearn-margin | Wearn | C06 | §1.2 無此來源列＝NV | C06:T3 站台：無證據（DPE3 §1.4 b） | 盤點通則 c7529394336（≠放行）；DPE3 §1.2 無此來源列＝無條款證據（NV） | NV（DG-LIC HOLD；不可宣告） |
| 75 | gemini-2.5-flash | Google | X02 | §1.2 無此來源列＝NV | X02:既有文件未見記載 | NV（非資料來源） | NV（DG-LIC HOLD；不可宣告） |

### 8.2 D9-2 `data_cache/` git 追蹤 31 檔欄位矩陣

**方法（只讀）**：`git ls-files data_cache`＝31 檔；parquet 只用 `pyarrow.parquet.read_schema`／`read_metadata`（本環境 pyarrow 24.0.0），**不讀資料列、不開啟資料值、不改寫任何檔**；JSON 只讀頂層鍵。因此：
- 「業務鍵」＝**由欄位名稱推出的候選**（INFERENCE）；**唯一性／重複列是否存在＝NV**（要驗須讀資料列，本批不做）。
- 「觀測日 vs fetched_at」＝欄位是否存在與型別（FACT）；兩者先後關係、是否有落差＝NV（需讀值）。
- 「單位／幣別」「版本／修訂」「PIT」：schema 未宣告者一律 NV；有欄位名或既有文件佐證者轉錄並標出處。**fetched_at／cached_at 是「取得時點」，不是 PIT（as-of）證明**。
- consumer＝**統一規則**：`git grep -l -F "<檔名（basename）>" -- src shared scripts app.py app_ui2.py .github mcp_server tools` 的命中檔數，**不做任何手動排除**；另列「帶目錄」(`<子目錄/檔名>`) 命中數對照。**過度近似、非執行期呼叫軌跡**。basename 命中數與帶目錄命中數不同，表示有程式用變數／常數拼路徑或同名子字串（例：`latest.json`⊂`bubble_latest.json`；`metadata.json` 為 `data_cache/` 與 `sector_flow/` 兩檔同名；`signals.parquet` 另命中註解中的暫存殘留檔名），**不是**各列獨立的 consumer 數。動態 import／字串組路徑／Cloud／NAS／Sheets／線上實況＝NV。

**重跑指令**

```bash
git ls-files data_cache | wc -l                      # 31
python3 - <<'PY'
import subprocess
import pyarrow.parquet as pq
for f in subprocess.check_output(['git','ls-files','data_cache'],text=True).split():
    if f.endswith('.parquet'):
        s=pq.read_schema(f); m=pq.read_metadata(f)
        print(f, m.num_rows, m.num_row_groups, [(x.name,str(x.type)) for x in s])
PY
git grep -l -F "twii_ohlcv.parquet" -- src shared scripts app.py app_ui2.py .github mcp_server tools   # 換檔名即得該檔 consumer
```

| 檔 | 型式 | 列數 | 欄位（read_schema） | 業務鍵（候選＝INFERENCE；唯一性 NV） | 觀測日 vs fetched_at | 單位／幣別 | 版本／修訂 | PIT | consumer（字串命中） |
|---|---|---|---|---|---|---|---|---|---|
| `data_cache/.gitkeep` | gitkeep | — | — | — | — | — | — | — | 非資料檔（說明／佔位）；`NOTICE.md` 涵蓋範圍見 §8.1 第 5 點 |
| `data_cache/NOTICE.md` | md | — | — | — | — | — | — | — | 非資料檔（說明／佔位）；`NOTICE.md` 涵蓋範圍見 §8.1 第 5 點 |
| `data_cache/finmind_inst.parquet` | parquet | 4939 | date:date32[day], foreign_buy:double, source:large_string, fetched_at:large_string | `date`（單序列） | `date`:date32[day]；`fetched_at`:large_string | NV（`foreign_buy`；R2 C03 記「外資淨買賣超」，單位未於 schema 宣告） | 無；FinMind 修訂政策 NV | `fetched_at`=取得時點；無 as-of 欄＝NV | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/analyze_ring1_gate.py`、`scripts/calibrate_health_weights.py`、`scripts/calibrate_macro_traffic.py`…；讀側/常數：`src/data/macro/macro_cache_reader.py`（`-F "finmind_inst.parquet"` 命中 7 檔） |
| `data_cache/finmind_m1m2.parquet` | parquet | 239 | date:date32[day], m1b:int64, m2:int64, m1b_m2_gap:double, source:large_string, fetched_at:large_string | `date` | `date`:date32[day]；`fetched_at`:large_string | NV（`m1b`/`m2`/`m1b_m2_gap`；單位 schema 未宣告） | 無；CBC 修訂政策 NV | `fetched_at`=取得時點；無 as-of 欄＝NV | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/calibrate_health_weights.py`、`scripts/calibrate_macro_traffic.py`、`scripts/export_stock_db.py`…；讀側/常數：`shared/lamp_direction_thresholds.py`、`shared/signal_thresholds.py`、`src/compute/macro/health_calibration.py`、`src/compute/macro/lamp_direction.py`…（`-F "finmind_m1m2.parquet"` 命中 14 檔） |
| `data_cache/finmind_margin.parquet` | parquet | 4939 | date:date32[day], margin_balance:int64, source:large_string, fetched_at:large_string | `date` | `date`:date32[day]；`fetched_at`:large_string | `margin_balance`：契約＝元（`shared/margin_schema.py:36-39`）；⚠ 同檔 :21-22 記載歷史序列曾有「張／元」混口徑（4,929 列中約 40% 元、36% 張、25% 不明；引原文，本批未重驗）；parquet schema 本身未宣告 | 無 | `fetched_at`=取得時點；無 as-of 欄＝NV | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/_out/margin_units_report.txt`、`scripts/analyze_ring1_gate.py`、`scripts/calibrate_macro_traffic.py`…；讀側/常數：`shared/margin_schema.py`、`src/data/macro/macro_cache_reader.py`（`-F "finmind_margin.parquet"` 命中 9 檔） |
| `data_cache/forward_test/picks.parquet` | parquet | 100 | cohort:large_string, stock_id:large_string, name:large_string, entry_price:double, factors:large_string, frozen_at:large_string | `cohort`＋`stock_id` | 無觀測日欄；`frozen_at`:large_string（凍結時點）；無 `fetched_at` | `entry_price`：價格（幣別 NV；台股應為 TWD＝INFERENCE） | `cohort` 為批次標籤；無 schema_version／hash 欄 | `frozen_at`＝凍結時點（前進式帳本語意；PIT 完整性＝NV，需讀值與 git 歷史） | 寫側/排程：`.github/workflows/update_forward_test.yml`、`scripts/update_forward_test_freeze.py`；讀側/常數：`shared/forward_test_thresholds.py`、`src/compute/screener/cross_quarter_trends.py`、`src/data/portfolio/forward_test_store.py`（`-F "picks.parquet"` 命中 5 檔；帶目錄 `-F "forward_test/picks.parquet"` 4 檔） |
| `data_cache/fundamentals/latest.json` | json | 208 bytes | 頂層鍵：roc_year, season, prev_roc_year, updated_at, coverage | `roc_year`＋`season`（最新期別指標） | `updated_at`；`coverage` | NV | `prev_roc_year`；無版本欄 | `updated_at`=更新時點；非 PIT | 寫側/排程：`scripts/publish_data_pr.py`、`scripts/update_fundamentals_snapshot.py`、`scripts/update_sector_flow.py`；讀側/常數：`shared/sector_flow_thresholds.py`、`src/data/sector_flow/reader.py`、`src/data/stock/fundamentals_snapshot_loader.py`、`src/services/fundamental_screener_service.py`…（`-F "latest.json"` 命中 10 檔；帶目錄 `-F "fundamentals/latest.json"` 0 檔）⚠子字串碰撞：`latest.json` 也命中 `bubble_latest.json`（`git grep -o -F "bubble_latest.json" -- src shared scripts app.py app_ui2.py .github mcp_server tools | wc -l`＝23 處，分布 7 檔；計法＝逐次出現、非檔數）及 `sector_flow` 系檔；依規則得 10 檔，**未手動排除**；帶目錄 `fundamentals/latest.json` 為 0 檔，此檔真正 consumer 需人工讀碼＝NV（舊稿「4 檔」為手動篩選、已撤回） |
| `data_cache/fundamentals/otc_114Q1.parquet` | parquet | 875 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_114Q1.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_114Q1.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/otc_114Q2.parquet` | parquet | 891 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_114Q2.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_114Q2.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/otc_114Q3.parquet` | parquet | 891 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_114Q3.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_114Q3.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/otc_114Q4.parquet` | parquet | 891 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_114Q4.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_114Q4.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/otc_115Q1.parquet` | parquet | 891 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_115Q1.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_115Q1.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/otc_115Q2.parquet` | parquet | 891 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "otc_115Q2.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/otc_115Q2.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_114Q1.parquet` | parquet | 1059 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_114Q1.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_114Q1.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_114Q2.parquet` | parquet | 1077 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_114Q2.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_114Q2.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_114Q3.parquet` | parquet | 1079 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_114Q3.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_114Q3.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_114Q4.parquet` | parquet | 1078 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_114Q4.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_114Q4.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_115Q1.parquet` | parquet | 1078 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_115Q1.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_115Q1.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/fundamentals/sii_115Q2.parquet` | parquet | 1083 | stock_id, revenue, gross_profit, op_income, net_income, eps, market, roc_year, season, source, fetched_at, total_assets, total_liab, current_assets, total_equity | `stock_id`＋（`roc_year`,`season`,`market`） | 無逐列觀測日；期別＝`roc_year`+`season`（int／str 型別見 `read_schema`）；`fetched_at`=large_string | NV（金額欄單位／幣別 schema 未宣告） | `roc_year`/`season` 為期別；無修訂／版本欄；重編報表處理＝NV | 無 as-of／公告日欄；`fetched_at` 非 PIT＝**PIT 不可由本檔證明（NV）** | 寫側/排程：無；讀側/常數：無（`-F "sii_115Q2.parquet"` 命中 0 檔；帶目錄 `-F "fundamentals/sii_115Q2.parquet"` 0 檔）；⚠檔名由程式動態組成（期別／市場），字串命中不代表無 consumer＝NV |
| `data_cache/health_watchlist.json` | json | 737 bytes | 頂層鍵：_說明, _格式, stocks | `stocks`（R2 X06：FACT 為空陣列） | 無 | — | 無 | —（設定清單） | 寫側/排程：`.github/workflows/update_health_history.yml`、`scripts/update_health_history.py`；讀側/常數：`src/services/health_history_service.py`（`-F "health_watchlist.json"` 命中 3 檔） |
| `data_cache/macro_forward_test/signals.parquet` | parquet | 47 | date:large_string, captured_at:large_string, date_source:large_string, icon:large_string, label:large_string, effective_regime:large_string, regime_source:large_string, defense:bool, health:double, health_partial:bool, score:double, max_score:null, jqavg:double, conf:int64, conf_groups:large_string, missing_sources:large_string, twii_close:double, inputs_as_of:large_string, git_sha:large_string, ruleset_hash:large_string, schema_version:int64, score_index_as_of:large_string, inst_as_of:large_string, adl_as_of:large_string, li_as_of:large_string | `date`（單序列；`captured_at` 為擷取時點） | `date`:large_string；`captured_at`:large_string；多個 `*_as_of`（`inputs_as_of`、`score_index_as_of`、`inst_as_of`、`adl_as_of`、`li_as_of`） | `twii_close`＝指數點；`score`/`max_score`＝無單位分數；其餘 NV | `schema_version`、`ruleset_hash`、`git_sha` 欄（FACT：欄位存在；值未讀） | 有 `inputs_as_of`／各輸入 `*_as_of` 欄（FACT：欄位存在）；是否真為 PIT＝**NV（需讀值驗證）** | 寫側/排程：`scripts/publish_data_pr.py`；讀側/常數：`shared/lamp_direction_thresholds.py`、`shared/macro_forward_test_schema.py`、`src/data/macro/macro_fwd_test_store.py`（`-F "signals.parquet"` 命中 4 檔；帶目錄 `-F "macro_forward_test/signals.parquet"` 2 檔）⚠子字串碰撞：另命中 `macro_fwd_test_store.py` 註解內暫存殘留檔名 `.signals.parquet.*.tmp`（非該檔 consumer 的證據） |
| `data_cache/macro_last_good/tw_pmi.json` | json | 291 bytes | 頂層鍵：value, date, label, source, is_proxy, series_id, fetched_at, cached_at | `series_id`＋`date` | `date`、`fetched_at`、`cached_at`（三者並存） | `value`；`is_proxy` 欄標 proxy 與否（FACT：欄位存在） | 無版本欄；`label` | `fetched_at`／`cached_at`=時點；非 PIT | 寫側/排程：`scripts/export_stock_db.py`、`scripts/publish_data_pr.py`、`scripts/update_macro_history.py`；讀側/常數：無（`-F "tw_pmi.json"` 命中 3 檔；帶目錄 `-F "macro_last_good/tw_pmi.json"` 3 檔） |
| `data_cache/metadata.json` | json | 1107 bytes | 頂層鍵：updated_at, datasets | `datasets`（內層鍵見檔；本批未逐項展開） | `updated_at`（頂層） | NV | 無版本欄（頂層） | `updated_at`=更新時點；非 PIT | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/analyze_ring1_gate.py`、`scripts/calibrate_health_weights.py`、`scripts/export_stock_db.py`…；讀側/常數：`shared/fetch_outcome.py`、`shared/staleness.py`、`shared/upstream_state.py`、`src/data/macro/macro_cache_reader.py`…（`-F "metadata.json"` 命中 13 檔）⚠與 `sector_flow/metadata.json` 共用同一命中集（同名 basename 碰撞；兩列皆為 13 檔，非各自 13 個 consumer）；帶目錄 `data_cache/metadata.json` 字串＝NV（本列未量） |
| `data_cache/official/NOTICE.md` | md | — | — | — | — | — | — | — | 非資料檔（說明／佔位）；`NOTICE.md` 涵蓋範圍見 §8.1 第 5 點 |
| `data_cache/sector_flow/bubble_latest.json` | json | 15105 bytes | 頂層鍵：updated_at, window_size, n_trading_days_used, n_days_tpex_ok, tpex_complete, n_absent_cells, sector_aliases_version, sectors | `sectors`（各業別） | `updated_at`；`window_size`/`n_trading_days_used` | NV | `sector_aliases_version`（FACT：鍵存在） | `updated_at`=更新時點；非 PIT | 寫側/排程：`scripts/publish_data_pr.py`、`scripts/update_sector_flow.py`；讀側/常數：`shared/sector_flow_thresholds.py`、`src/data/sector_flow/reader.py`、`src/services/sector_flow_fact_service.py`、`src/ui/render/sector_flow_render.py`…（`-F "bubble_latest.json"` 命中 7 檔；帶目錄 `-F "sector_flow/bubble_latest.json"` 2 檔） |
| `data_cache/sector_flow/daily_net.parquet` | parquet | 1716 | date:timestamp[ns], sector:large_string, net_amt_yi:double, foreign_yi:double, trust_yi:double, dealer_yi:double, n_stocks:int64, twse_ok:bool, tpex_ok:bool, source:large_string, industry_ok:bool, industry_scheme:large_string, fetched_at:large_string | `date`＋`sector` | `date`:timestamp[ns]；`fetched_at`:large_string | `*_yi`＝億（欄名；幣別 NV）；`n_stocks`＝家數 | `industry_scheme`（欄）；`sector_aliases_version` 在 `metadata.json`／`bubble_latest.json` | `fetched_at`=取得時點；無 as-of 欄＝NV | 寫側/排程：`scripts/probe_tw_sources.py`、`scripts/publish_data_pr.py`、`scripts/update_sector_flow.py`；讀側/常數：`shared/industry_codes.py`、`shared/sector_flow_thresholds.py`、`src/data/sector_flow/reader.py`、`src/services/sector_flow_fact_service.py`（`-F "daily_net.parquet"` 命中 7 檔；帶目錄 `-F "sector_flow/daily_net.parquet"` 2 檔） |
| `data_cache/sector_flow/industry_raw.json` | json | 875758 bytes | 頂層鍵：codes, fetched_at, finmind_status, official_status, scheme, scheme_written, sources, unavailable_markets, warnings | `codes`（代號→業別） | `fetched_at` | NV | `scheme`／`scheme_written`；`sources`、`*_status` 鍵 | `fetched_at`=取得時點；非 PIT | 寫側/排程：`scripts/publish_data_pr.py`、`scripts/update_sector_flow.py`；讀側/常數：`src/data/stock/market_close_fetcher.py`（`-F "industry_raw.json"` 命中 3 檔；帶目錄 `-F "sector_flow/industry_raw.json"` 2 檔） |
| `data_cache/sector_flow/metadata.json` | json | 3019 bytes | 頂層鍵：updated_at, last_updated, row_count, n_days, fetch_diag, coverage, last_error, warnings, per_day, markets_summary, unresolved_days, backfilled_days, tpex_backfill, bubble_window, sector_aliases_versio | `per_day`（逐日診斷；本批未展開） | `updated_at`、`last_updated` | NV | `sector_aliases_version`；`industry` | `updated_at`=更新時點；非 PIT | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/analyze_ring1_gate.py`、`scripts/calibrate_health_weights.py`、`scripts/export_stock_db.py`…；讀側/常數：`shared/fetch_outcome.py`、`shared/staleness.py`、`shared/upstream_state.py`、`src/data/macro/macro_cache_reader.py`…（`-F "metadata.json"` 命中 13 檔；帶目錄 `-F "sector_flow/metadata.json"` 2 檔）⚠與 `data_cache/metadata.json` 共用同一命中集（同名 basename 碰撞；兩列皆為 13 檔，非各自 13 個 consumer）；帶目錄 `sector_flow/metadata.json` 才是本檔專屬線索 |
| `data_cache/sector_flow/ticker_sector.json` | json | 85070 bytes | 頂層鍵：00400A, 00401A, 00402A, 00403A, 00404A, 00405A, 00406A, 00407A, 00408A, 00409A, 00410A, 00411A, 00412A, 00415A, 00416A, 0050, 0051, 0052, 0053, 0054, 0055, 0056, 0057, 0058, 0059, 0060, 0061, 006201,  | 代號（頂層鍵＝ticker） | 無 | — | 無 | —（對照表） | 寫側/排程：`scripts/probe_tw_sources.py`、`scripts/publish_data_pr.py`、`scripts/update_sector_flow.py`；讀側/常數：`shared/sector_flow_thresholds.py`、`shared/sector_heatmap.py`、`src/data/sector_flow/reader.py`、`src/services/sector_flow_service.py`…（`-F "ticker_sector.json"` 命中 9 檔；帶目錄 `-F "sector_flow/ticker_sector.json"` 1 檔） |
| `data_cache/tw_pmi.parquet` | parquet | 172 | date:date32[day], pmi:double, source:large_string, fetched_at:large_string | `date` | `date`:date32[day]；`fetched_at`:large_string | `pmi`：指數（無單位／幣別宣告）；R2 M02 記無 NMI 欄 | 無；官方 CSV 表頭含 `Date,PMI,NMI`（R2 X07）≠ 本檔欄位 | `fetched_at`=取得時點；`source` 欄逐列來源＝NOTICE 自述「逐列來源是否可證不判定」 | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/update_macro_history.py`；讀側/常數：`src/compute/macro/dated_inputs.py`、`src/data/core/data_registry.py`、`src/data/macro/macro_cache_reader.py`、`src/services/macro_v2_service.py`（`-F "tw_pmi.parquet"` 命中 6 檔） |
| `data_cache/twii_ohlcv.parquet` | parquet | 4913 | date:date32[day], open:double, high:double, low:double, close:double, volume:double, source:large_string, fetched_at:large_string | `date` | `date`:date32[day]；`fetched_at`:large_string | `open/high/low/close`＝指數點；`volume`＝NV（schema 未宣告；單位未查） | 無；`source` 欄標來源（Yahoo `^TWII`，R2 A01） | `fetched_at`=取得時點；無 as-of 欄＝NV | 寫側/排程：`.github/workflows/update_macro_history.yml`、`scripts/analyze_ring1_gate.py`、`scripts/calibrate_health_weights.py`、`scripts/calibrate_macro_traffic.py`…；讀側/常數：`shared/global_lead_markets.py`、`shared/lamp_direction_thresholds.py`、`shared/schemas.py`、`src/config/config.py`…（`-F "twii_ohlcv.parquet"` 命中 17 檔） |

### 8.3 本節已知限制（全部＝NV，不推論）

- **Cloud、NAS、Sheets、線上實況、動態 import／`getattr`／字串組路徑**：本環境不連網，一律 NV；consumer 欄只是字串命中。
- parquet **資料列內容未讀**：業務鍵唯一性、觀測日與 `fetched_at` 先後、單位實值、PIT 是否成立＝NV。
- 12 個 identifier 逐字不在 R2 對應列（§8.1 第 3 點）未逐項人工對讀；NV。
- 「可研究」只轉錄 c7529394336 的通則；「可正式用」因 `DG-LIC` HOLD 一律不可宣告，**不是**對任何來源的法律判斷。
- 本節 FACT 指令見各小節「重跑指令」；§8.1 對帳腳本全文見 PR 描述。

### 8.4 D9-3 `data_cache/` 31 檔六類分流與重建性

**性質**：只讀盤點，docs-only；不寫、不搬、不刪 `data_cache`；不連網。承接 §8.2（D9-2）。**作者單組；非作者驗收（O1＋D1）前＝NV。**

**六類判定慣例（A1 慣例、非 SSOT；repo 內無六類正式定義，`git grep` 已查，原文僅 c7529394336「原始／正規化／衍生／快取／歷史／備份分流」六詞）**：依序判定，第一個成立者為主類，其餘性質寫在註記欄：
1. **原始**：外部回應原樣保存、未改任何值（例：`data_cache/official/twse_fmtqik.body.json`，但 git 不追蹤）；本批 31 檔**無一標原始**。
2. **衍生**：本專案計算／聚合／評分／狀態自陳的產物（不論是否逐日累積）。
3. **快取**：為降級或加速保存的「上次已知值」。
4. **歷史**：依期別凍結、不回頭改舊期的快照。
5. **正規化**：由來源取得後整理成統一 schema 的表（含增量累積時序）。
6. **備份**：為還原目的複製；本批 31 檔**無一標備份**（僅依檔名與腳本／文件自述，未見備份用途；未讀 parquet 內容）。
設定檔／說明文件／佔位檔**不屬六類資料**，標「不適用六類」（硬套＝NV，不推論）。

**重建性三態**：可由公開來源重抓／不可重建／NV。「可重抓」只表示技術上有取數路徑，**不含權利判斷**（`DG-LIC` HOLD 未解除，見 §8.1）；`forward_test/picks.parquet`＝不可重建，引用 `docs/PROJECT_STATE.md` L73。

**git 歷史（FACT，重要前提）**：本表「首次／最近 commit（commit 數）」以**完整歷史**量測（`git fetch --unshallow` 後 2648 commits）。**淺層 clone 會把所有檔的首次與最近都顯示成淺層邊界 commit（本環境原為 307 commits，邊界 `a862fae4` 2026-11-21）——那是假值，不得引用。**重跑前先 `git rev-parse --is-shallow-repository`，是 true 就先 `git fetch --unshallow`。commit 數含 `--follow` 追蹤與資料型 cron commit。

**實際儲存位置（NAS／Sheets／Cloud）：全部 NV**。FACT 僅限「git 追蹤」。需由誰提供：Streamlit Cloud 實際執行環境與其檔案系統內容＝**平台**（或客戶以截圖／匯出提供）；NAS 中繼上的資料＝**客戶**（NAS 擁有者；`DEC-168` 脈絡）；Google Sheets 內容＝**客戶**（需其授權讀取，且本環境無網路）。

**重跑指令**

```bash
git rev-parse --is-shallow-repository      # 必須 false；true 先 git fetch --unshallow
git ls-files data_cache | wc -l             # 31
for f in $(git ls-files data_cache); do echo "$f | $(git log --follow --diff-filter=A --format='%h %ad' --date=short -- $f | tail -1) | $(git log --follow -1 --format='%h %ad' --date=short -- $f)"; done
git grep -n "data_cache" -- .github scripts src | head -80   # 寫入點（各列另附專屬指令）
```

| 檔 | 主類 | 註記（多重性質／依據） | 寫入點（FACT：workflow／腳本檔頭） | 首次／最近 commit（`--follow` 數） | 重建性（技術可行，**非取數授權**；依據） | 實際儲存位置 | 重跑（寫入點） |
|---|---|---|---|---|---|---|---|
| `data_cache/.gitkeep` | 不適用六類 | 空檔佔位 | 人為撰寫／佔位，無自動寫入點 | 6e5a334b 2026-05-07／3aeb5c40 2026-06-02（3） | 不適用（git 為唯一來源） | — | `git log --follow --format="%h %ad %s" --date=short -- data_cache/.gitkeep` |
| `data_cache/NOTICE.md` | 不適用六類 | 顯名說明（人為撰寫文件）；涵蓋範圍見 §8.1 第 5 點 | 人為撰寫／佔位，無自動寫入點 | 6206da48 2026-12-05／6206da48 2026-12-05（1） | 不適用（git 為唯一來源） | — | `git log --follow --format="%h %ad %s" --date=short -- data_cache/NOTICE.md` |
| `data_cache/finmind_inst.parquet` | **正規化** | 增量累積時序；單位「億元」見腳本檔頭（補註 §8.2「單位 NV」） | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | 0816bf61 2026-06-02／4432d5a7 2026-11-10（107） | **可由公開來源重抓**（技術可行，非取數授權）：FinMind `TaiwanStockTotalInstitutionalInvestors`；需 token；權利 FM-T 方案等級／商業 NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "finmind_inst" -- .github scripts/update_macro_history.py` |
| `data_cache/finmind_m1m2.parquet` | **正規化** | 增量累積時序；**含衍生欄 `m1b_m2_gap`**（M1B 年增率 − M2 年增率，計算欄）；檔名 finmind_ 為歷史沿用，實際來源 CBC EF15M01（腳本檔頭） | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | edb8fceb 2026-06-03／978ecedc 2026-10-29（10） | **可由公開來源重抓**（技術可行，非取數授權）：CBC PXWeb EF15M01；權利 CBC 無原文；EF15M01 失敗本輪不寫（腳本自述） | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "finmind_m1m2" -- .github scripts/update_macro_history.py` |
| `data_cache/finmind_margin.parquet` | **正規化** | 增量累積時序；歷史口徑混雜見 §8.2／`shared/margin_schema.py:21-22` | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | f2621b2a 2026-06-02／4432d5a7 2026-11-10（107） | **可由公開來源重抓**（技術可行，非取數授權）：FinMind；需 token；權利 FM-T NV；歷史混口徑列重抓後是否一致＝NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "finmind_margin" -- .github scripts/update_macro_history.py` |
| `data_cache/forward_test/picks.parquet` | **衍生** | 選股排名＋當下進場價；凍結帳本（歷史性質） | `.github/workflows/update_forward_test.yml:62`（`git add data_cache/forward_test/`；cron `0 6 2 * *`）＋`scripts/update_forward_test_freeze.py`（檔頭自述）＋`src/data/portfolio/forward_test_store.py:78` | 45a99e86 2026-07-22／692a6ea9 2026-11-02（5） | **不可重建**：`docs/PROJECT_STATE.md` L73（`PROJECT_RULES.md` 第 39 節）：屬不可重建，GC 不得碰（引用，未另行推論） | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "forward_test" -- .github scripts/update_forward_test_freeze.py` |
| `data_cache/fundamentals/latest.json` | **衍生** | 最新季別指標；腳本自述「由磁碟實況重算」 | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 9ad7c032 2026-07-05／61ce0d54 2026-09-18（6） | **可由公開來源重抓**（技術可行，非取數授權）：間接：由各季 parquet 重算；各季 parquet 可重抓（見下） | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_114Q1.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 6b79d808 2026-07-05／6b79d808 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_114Q2.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_114Q3.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_114Q4.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_115Q1.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 9ad7c032 2026-07-05／9ad7c032 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/otc_115Q2.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | f3ce26a6 2026-08-21／61ce0d54 2026-09-18（2） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_114Q1.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 6b79d808 2026-07-05／6b79d808 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_114Q2.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_114Q3.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_114Q4.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 0ecbd62f 2026-07-05／0ecbd62f 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_115Q1.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | 9ad7c032 2026-07-05／9ad7c032 2026-07-05（1） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/fundamentals/sii_115Q2.parquet` | **歷史** | 依季凍結快照（同季重跑覆蓋同檔＝腳本自述；各季分檔存放＝FACT）；內容為 MOPS 損益表＋資產負債表 merge（亦具正規化性質） | `.github/workflows/update_fundamentals.yml:53`（`git add data_cache/fundamentals/`；僅 `workflow_dispatch`，schedule 已停）＋`scripts/update_fundamentals_snapshot.py`（檔頭自述） | f3ce26a6 2026-08-21／61ce0d54 2026-09-18（2） | **可由公開來源重抓**（技術可行，非取數授權）：MOPS 全市場彙總 bulk fetcher；腳本 `--roc-year --season` 可回補；重編報表後數值是否與當時快照一致＝NV；權利 MOPS 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "fundamentals" -- .github scripts/update_fundamentals_snapshot.py` |
| `data_cache/health_watchlist.json` | **不適用六類** | 人為設定檔（`stocks` 清單；R2 X06：現為空陣列），非資料值 | 無自動寫入點（`scripts/update_health_history.py` 只讀；`.github/workflows/update_health_history.yml:22` 註解寫明由人填入） | e721262d 2026-07-10／d37f4420 2026-11-15（2） | **不可重建**：人為輸入、非任何公開來源；僅可由 git 歷史還原 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "health_watchlist" -- .github scripts` |
| `data_cache/macro_forward_test/signals.parquet` | **衍生** | 總經燈號每日輸出；逐日 append 帳本（歷史性質）；含 `git_sha`／`ruleset_hash`／`captured_at` 欄 | `.github/workflows/update_macro_forward_test.yml:103`（`--paths data_cache/macro_forward_test/`；cron `40 9 * * 1-5`）＋`scripts/update_macro_forward_test.py`（檔頭自述） | e3e422c0 2026-08-20／0f6f648a 2026-11-04（51） | **NV**：傾向不可重建（腳本檔頭自述僅：燈號輸出「從來沒有離開過瀏覽器 session」、本腳本「補上那條缺的 headless 入口」；「本檔為唯一落點」為 **A1 推論（非腳本自述）**；列帶 captured_at／git_sha／ruleset_hash 欄＝FACT），但 `PROJECT_STATE` **未標**不可重建，故不推論＝NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "macro_forward_test" -- .github scripts/update_macro_forward_test.py` |
| `data_cache/macro_last_good/tw_pmi.json` | **快取** | durable「上次已知值」，只存 live hit、不存過期 fallback（腳本檔頭） | `.github/workflows/update_macro_history.yml:119`（`--paths data_cache/macro_last_good/`）＋`src/data/macro/macro_core.py:112 _macro_durable_save` | 2d94ce3c 2026-07-13／4432d5a7 2026-11-10（76） | **可由公開來源重抓**（技術可行，非取數授權）：僅「值」可重抓（data.gov.tw 6100）；`fetched_at`／`cached_at` 為當次時點，不可重現 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "macro_last_good" -- .github scripts src/data/macro/macro_core.py` |
| `data_cache/metadata.json` | **衍生** | 營運自陳狀態（last_updated／row_count／last_error／fetch_outcome），非資料值 | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | 36aa8f15 2026-06-02／4432d5a7 2026-11-10（178） | **NV**：內容是歷次執行當下的事實（含 last_error），重抓外部來源不會重現；row_count 等可由各表重算＝部分可重建；整體判定 NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "metadata.json" -- .github/workflows/update_macro_history.yml scripts/update_macro_history.py` |
| `data_cache/official/NOTICE.md` | 不適用六類 | 顯名說明（人為撰寫文件）；該目錄其餘快取檔 git 不追蹤 | 人為撰寫／佔位，無自動寫入點 | 6581bce8 2026-12-05／134e67f4 2026-12-06（2） | 不適用（git 為唯一來源） | — | `git log --follow --format="%h %ad %s" --date=short -- data_cache/official/NOTICE.md` |
| `data_cache/sector_flow/bubble_latest.json` | **衍生** | 由 daily_net 計算的泡泡座標（秒讀用） | `.github/workflows/update_sector_flow.yml:85`（`--paths data_cache/sector_flow/`；cron `30 9 * * *`）＋`scripts/update_sector_flow.py`（檔頭自述；寫檔函式 `_write_*`） | 2737ab25 2026-08-10／fb41096d 2026-11-10（93） | **可由公開來源重抓**（技術可行，非取數授權）：間接：由 daily_net 重算（`_write_bubble_json`） | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "_write_bubble_json" -- scripts` |
| `data_cache/sector_flow/daily_net.parquet` | **衍生** | L2 聚合（per-sector 每日淨額）日頻長表；累積時序（亦具歷史性質） | `.github/workflows/update_sector_flow.yml:85`（`--paths data_cache/sector_flow/`；cron `30 9 * * *`）＋`scripts/update_sector_flow.py`（檔頭自述；寫檔函式 `_write_*`） | 2737ab25 2026-08-10／fb41096d 2026-11-10（61） | **可由公開來源重抓**（技術可行，非取數授權）：TWSE T86／TPEX／收盤／產業別（腳本檔頭）；`--bootstrap --days` 回補；可回補天數上限與來源保留期＝NV；權利 TWSE-T／TPEX 無原文 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "sector_flow" -- .github scripts/update_sector_flow.py` |
| `data_cache/sector_flow/industry_raw.json` | **正規化** | 腳本自稱「原始資料不覆寫、可追溯」，但含 chosen label／rule 與 status，非回應原樣位元組，故不標「原始」（`_write_industry_raw_json`） | `.github/workflows/update_sector_flow.yml:85`（`--paths data_cache/sector_flow/`；cron `30 9 * * *`）＋`scripts/update_sector_flow.py`（檔頭自述；寫檔函式 `_write_*`） | f96b5e1d 2026-10-12／fb41096d 2026-11-10（22） | **可由公開來源重抓**（技術可行，非取數授權）：同 ticker_sector；沿用上一份 chosen 的行為使歷史狀態不可保證重現＝NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "_write_industry_raw_json" -- scripts` |
| `data_cache/sector_flow/metadata.json` | **衍生** | 營運自陳狀態（fetch_diag／coverage／last_error／per_day），非資料值 | `.github/workflows/update_sector_flow.yml:85`（`--paths data_cache/sector_flow/`；cron `30 9 * * *`）＋`scripts/update_sector_flow.py`（檔頭自述；寫檔函式 `_write_*`） | 2737ab25 2026-08-10／fb41096d 2026-11-10（74） | **NV**：同 `data_cache/metadata.json`：歷次執行事實，重抓不會重現 | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "_write_metadata" -- scripts` |
| `data_cache/sector_flow/ticker_sector.json` | **衍生** | 扁平 {代號: chosen label}，由產業別對照決定（`_write_ticker_sector_json`） | `.github/workflows/update_sector_flow.yml:85`（`--paths data_cache/sector_flow/`；cron `30 9 * * *`）＋`scripts/update_sector_flow.py`（檔頭自述；寫檔函式 `_write_*`） | 703bad19 2026-08-11／783a556f 2026-11-04（49） | **可由公開來源重抓**（技術可行，非取數授權）：官方產業別端點＋FinMind；官方端點失敗時「沿用上一份 industry_raw 的 chosen」（腳本檔頭 L60-61）→ 歷史當時狀態不可保證重現＝NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "_write_ticker_sector_json" -- scripts` |
| `data_cache/tw_pmi.parquet` | **正規化** | 月頻增量時序；`source` 逐列標來源 | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | 7d1754de 2026-08-28／e5be97a6 2026-11-02（5） | **可由公開來源重抓**（技術可行，非取數授權）：data.gov.tw dataset 6100（腳本檔頭）；逐列來源可證性＝NV（`data_cache/NOTICE.md` 自述不判定） | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "tw_pmi" -- .github scripts/update_macro_history.py` |
| `data_cache/twii_ohlcv.parquet` | **正規化** | 增量累積時序（亦具歷史性質） | `.github/workflows/update_macro_history.yml:116-119`（`--paths`；cron `0 9 * * *`）＋`scripts/update_macro_history.py`（檔頭 L4-20 自述） | 36aa8f15 2026-06-02／4432d5a7 2026-11-10（155） | **可由公開來源重抓**（技術可行，非取數授權）：Yahoo Chart 端點（腳本檔頭）——**第三方 Yahoo 轉述，非官方 TWSE 發布**；權利 DG-LIC HOLD、Yahoo 無原文；完整歷史能否重現＝NV | git 追蹤（FACT）；NAS／Sheets／Cloud 副本＝NV | `git grep -n "twii_ohlcv" -- .github scripts/update_macro_history.py` |

**補註（對 §8.2，不改 §8.2 原文）**：§8.2 `finmind_inst.parquet` 單位欄寫「NV」；`scripts/update_macro_history.py` 檔頭自述該檔為「外資淨買賣超（億元；FinMind `TaiwanStockTotalInstitutionalInvestors` 的 `Foreign_Investor`；批 Z40 起不含 `Foreign_Dealer_Self`）」。此為腳本自述（FACT：檔頭文字），parquet schema 本身仍未宣告單位；實值未驗＝NV。

**本節已知限制（NV）**：不讀 parquet 資料列；Cloud／NAS／Sheets／線上實況／動態 import 全部 NV；`signals.parquet` 重建性、`metadata.json` 兩檔重建性＝NV（理由見列）；分類慣例為 A1 判定，非 repo 正式定義，驗收者可改標，改標不影響事實欄。

### 8.5 D9-4 資料集 × 既有 fetcher × 舊引擎重用 × 免費官方候選替代矩陣

**性質**：只讀、靜態盤點，docs-only；**不連網、不取數、不寫 `data_cache`、不換源**。承接 §8.1（權利）、§8.2（欄位）、§8.4（六類分流）。**作者 B1（單組）；非作者驗收（G1 權利＋D1）前＝NV。** 凡標「**B1 推論**」者＝作者推論，非 FACT。

**邊界（逐條遵守，不得外推）**：
1. 「免費官方候選」欄**一律是研究候選，非取數授權，不構成換源決定**。研究≠正式取數授權；新增／替換 production 來源＝Decision Gate。
2. 候選**只列 repo 程式或文件已出現者**（附 file:line）；repo 內查無者填「無（NV）」，**不新增任何來源**。
3. 權利欄只轉錄 §8.1 既有結論：`DG-LIC` HOLD 未解除；§8.1「可正式用」**0 列**，本節**不改寫、不抵觸**；FinMind 商業權利＝NV。
4. 外部條款、網頁、端點實況（含費率、回補上限、可用性）**未取得、未連網＝NV**。
5. 本節不改 §8.1–§8.4 任何一字（`git diff` 僅新增行）。

**欄位**：「現行 fetcher」＝目前寫入該檔的取數函式；「可重用舊引擎」＝repo 內已存在、與該資料集同領域的函式（**可重用性為 B1 推論**，未做行為比對）；「候選」＝上述研究候選；「頻率」＝現行寫入點頻率（§8.4 FACT）。

**重跑指令**（repo 根目錄；皆唯讀）：

```bash
git grep -n "def fetch" -- src/data                       # 本節 fetcher 清單來源（2026-12-08 main 5b0a5829 共 84 行）
git grep -n "def fetch\|def update" -- scripts            # 寫入腳本內 fetcher
git ls-files data_cache | wc -l                           # 31（含 3 個非資料檔）
```

| 資料集（§8.4 檔） | 現行 fetcher（file:line） | 可重用舊引擎（file:line；B1 推論） | 免費官方候選（研究候選，非取數授權，不構成換源決定；repo 出處） | 權利（轉錄 §8.1，不新判斷） | 頻率（§8.4） | 備註 |
|---|---|---|---|---|---|---|
| `twii_ohlcv.parquet` | `scripts/update_macro_history.py:203 fetch_twii_ohlcv`（Yahoo Chart，腳本檔頭自述） | `src/data/macro/macro_core.py:659 fetch_yf_ohlc**v**`※；讀端 `src/data/macro/macro_cache_reader.py:393/440 load_twii_ohlc` | TWSE OpenAPI `MI_5MINS_HIST`（`src/data/stock/twse_openapi_client.py:84`；`twse_market_day.py:66`） | §8.1 #11：Yahoo 無原文；DG-LIC HOLD；TWSE 各端點涵蓋範圍未判定 | 每日 cron | 欄位是否含 OHLC、歷史深度、單位＝NV（`twse_market_day.py` 自述官方未逐欄聲明單位）；與現行是否同口徑＝NV |
| `finmind_inst.parquet` | `scripts/update_macro_history.py:287 fetch_finmind_inst`（FinMind） | `src/data/daily/daily_data_fetchers.py:394 fetch_institutional`；`src/data/macro/tw_macro.py:223 fetch_finmind_foreign_investor`；`src/data/macro/foreign_flow_fetcher.py:43` | TWSE `BFI82U`（`shared/macro_buckets.py:476` 註解；`src/config/config.py:321`） | FinMind 商業權利 NV；TWSE 條款涵蓋未判定（§8.1 #19） | 每日 cron | **口徑差異＝NV**：現行為 `Foreign_Investor`，批 Z40 起不含外資自營商（腳本檔頭）；BFI82U 列名見 `shared/inst_labels.py:16`。歷史回補能力＝NV |
| `finmind_margin.parquet` | `scripts/update_macro_history.py:375 fetch_finmind_margin` | `src/data/daily/daily_data_fetchers.py:674 fetch_margin_balance`（docstring 鏈：FinMind → MI_MARGN → HiStock → …） | TWSE `MI_MARGN`（同 :674 docstring；`scripts/diagnose_margin_units.py:82`） | FinMind NV；§8.1 #21 MI_MARGN 涵蓋未判定 | 每日 cron | 單位混用歷史見 `shared/margin_schema.py:21-22`（§8.4 註記）；MI_MARGN 原生單位「仟元」（`diagnose_margin_units.py:82`）；歷史列重抓一致性＝NV |
| `finmind_m1m2.parquet` | `scripts/update_macro_history.py:648 fetch_finmind_m1m2`（實際來源 CBC EF15M01） | `src/data/macro/tw_macro.py:548 fetch_cbc_m1b_m2`；`src/data/macro/cbc_ef15m01.py:179 parse_cbc_ef15m01` | 已是官方來源：CBC EF15M01（`src/data/macro/tw_macro.py:122`）；**無其他候選（repo 內查無＝NV）** | CBC：無原文（§8.4） | 每日 cron（月頻資料） | 檔名 `finmind_` 為歷史沿用（§8.4）；本列**無「替代」可談**，僅記現況 |
| `tw_pmi.parquet` | `scripts/update_macro_history.py:841 fetch_tw_pmi_history`（data.gov.tw 6100） | `src/data/macro/macro_core.py:1084 fetch_tw_pmi`；`src/data/macro/official_pmi_csv.py:140 parse_pmi_csv` | 已是官方來源：data.gov.tw dataset 6100（`update_macro_history.py:791`）；**無其他候選（NV）** | §8.1 #1：OGDL 轉錄本；適用本專案 NV | 每日 cron（月頻） | `data_cache/NOTICE.md` 自述不判定逐列來源可證性 |
| `macro_last_good/tw_pmi.json` | `src/data/macro/macro_core.py:112 _macro_durable_save`（呼叫 `fetch_tw_pmi`:1084） | 同上 | 同 `tw_pmi.parquet` | 同上 | 每日 cron | 快取類；只存 live hit（腳本檔頭） |
| `fundamentals/{sii,otc}_{114Q1…115Q2}.parquet`（12 檔）＋`latest.json` | `scripts/update_fundamentals_snapshot.py:126 _fetch_market` → `src/data/stock/mops_bulk_fetcher.py:190/199 fetch_mops_income_bulk／fetch_mops_balance_bulk` | 同左（即現行舊引擎）；`src/data/stock/tw_stock_data_fetcher.py:343 fetch_mops_financials` | 已是官方來源：MOPS 全市場彙總（`mops_bulk_fetcher.py:32`）；**無其他候選（NV）** | MOPS 無原文（§8.4） | 手動 dispatch（schedule 已停；§8.4） | 重編報表後與當時快照是否一致＝NV；`latest.json` 由各季重算 |
| `sector_flow/daily_net.parquet`（＋`bubble_latest.json`） | `scripts/update_sector_flow.py`：`src/data/core/data_loader_inst_fetchers.py:40 _get_t86_day`／`:332 _get_tpex_day`；`src/data/stock/market_close_fetcher.py:78 fetch_twse_close_day`／`:212 fetch_tpex_close_day` | 同左（即現行舊引擎）；`src/data/daily/daily_data_fetchers.py:394` | 已是官方來源：TWSE T86／MI_INDEX、TPEx 官網 JSON（`data_loader_inst_fetchers.py:212`；`market_close_fetcher.py:137`）；**無其他候選（NV）** | §8.1 #20 T86、#22/#23 TPEX：TWSE 涵蓋未判定、TPEX 無原文 | 每日 cron | `bubble_latest.json` 為由 daily_net 重算之衍生；回補天數上限＝NV |
| `sector_flow/ticker_sector.json`、`industry_raw.json` | `src/data/stock/market_close_fetcher.py:488 fetch_industry_map_bulk`（FinMind TaiwanStockInfo＋官方 openapi 產業代碼，同函式 docstring） | 同左 | 已是官方＋FinMind 併用（同函式 docstring）；**無其他候選（NV）** | FinMind NV；官方端點涵蓋未判定 | 每日 cron | 官方端點失敗時沿用上一份 chosen（§8.4）＝歷史不可保證重現 |
| `forward_test/picks.parquet` | `src/services/fundamental_screener_service.py:480 get_ranked_picks`（經 `scripts/update_forward_test_freeze.py`；寫入 `src/data/portfolio/forward_test_store.py:78`） | 同左 | **不適用**（衍生凍結帳本；不可重建，§8.4） | — | 每月 cron | **替代矩陣不適用**：重抓只會得到今日排名（§8.4 引用 `docs/PROJECT_STATE.md` L73） |
| `macro_forward_test/signals.parquet` | `scripts/update_macro_forward_test.py:89 _fetch_live_bundle`（組合多 fetcher） | `src/services/macro_fetch_orchestrator`（該檔 import 於 :92；行號未逐項查＝NV） | **不適用**（衍生逐日帳本；§8.4 重建性 NV） | — | 平日 cron | 底層各輸入來源另見上列各資料集 |
| `metadata.json`、`sector_flow/metadata.json` | 由 `update_macro_history.py`／`update_sector_flow.py:724 _write_metadata` 自陳 | — | **不適用**（營運自陳狀態，非資料值） | — | 隨各腳本 | 重抓不會重現（§8.4） |
| `health_watchlist.json` | 無（人為輸入） | — | **不適用** | — | — | §8.4：不可重建 |

**本節已知限制（NV）**：外部網頁／條款／端點實況未取得；可重用舊引擎的行為等價性未比對；各候選來源的歷史深度、單位、PIT、速率限制＝NV；不含任何換源建議，換源＝Decision Gate；`DG-LIC` HOLD、FinMind 商業權利＝NV 不因本節改變。
