# R7 資料集日期契約草稿（B-DS-FRESH-B；2026-12-07；main c422c0b0）

> **狀態：草稿／證據文件；其中 §1「發布節奏」列（Q36）、§5 候選 C（資料發布時效共同口徑）與 §7（來源參數事實表）已依 GPT c7581270667（2026-12-11）為現行，其餘仍為草案。非正式門檻、非核准。** 不放行任何原保留 Gate；不新增新鮮度門檻、日曆或 production 接線；`RIGHTS_VERIFIED_SOURCE_AVAILABLE` 未碰。
> 出處：#1199 c7485564845（B-DS-FRESH-CONTRACT-RESEARCH 結果）、AI2 裁決（採 B＋負控測試；候選 A 程式碼暫不建，待 producer 接入時再做，列 BACKLOG 由 C1 收；候選 C 已由 GPT c7581270667 裁定為現行共同口徑，見 §5）。
> 讀法：FACT＝讀碼可驗（附 檔:符號，不寫行號）；INFERENCE＝推論；NV＝未證。全稱判斷原為單組 grep；D1 已以 AST import 圖與突變複核（#1199 c7485640056：引擎前向閉包 51 模組、含 official／mi5mins／twse_market_day 者 0；11755 無 registry 條目），其餘 FACT 仍以各列標註為準。
> 配套負控測試：`tests/test_dataset_date_not_engine_guard.py`（純新增；鎖「FRESHNESS_POLICY 無資料集鍵」「DATA_REGISTRY 無以數字 11672／11755 出現的條目」「引擎側模組不 import 官方資料集模組」「以資料集數字 11672／11755 出現的 src／shared 檔＝精確集合」；與 `test_twse_openapi_no_production_caller.py`（EXTRA_TOKENS 含 `MI_5MINS_HIST`）已覆蓋的端點名／import 情形**不重複**（D1 #1199 c7485640056 更正））。

方法：只讀 repo main c422c0b0；未連網、未寫 repo。FACT 皆附「檔:符號」。全稱句均附 grep；D1 複核見檔頭。

## 0. 結論優先
1. **「三個資料集」實為兩個**：FMTQIK 是 data.gov.tw **11672** 的 OpenAPI 端點名（`src/data/stock/official_cache_store.py:DATASET_FMTQIK = "data.gov.tw:dataset:11672"`；`shared/ui2_contract/official_market_day.py:URL_DATASET`）；11755 對應 `MI_5MINS_HIST`（`src/services/official_twse_mi5mins_cache_producer.py:DATASET_MI5MINS`、`docs/DECISIONS.md` DEC-231 範圍句）。
2. **repo 內沒有任何一份真實發布證據**：`data_cache/official/` 只有 `NOTICE.md`（ls 實測）；所有 fixtures 為合成資料（`tests/_official_twse_testkit.py:row/body_of`）。官方「實際發布時點」＝NV（`src/data/stock/twse_market_day.py` 檔頭自述「官方發布時點未知」）。排程的「台北 17:23」是**本專案取數時點**，不是官方發布時點。
3. **現存新鮮度機制全是「別人的門檻」**：`official_twse_freshness`＝引擎 3 交易日（限制 4 禁用為正式）；O-1a 服務用 `STALE_DAYS_DAILY=7` 曆日（`shared/staleness.py`）。兩者皆非資料集自有契約。
4. （研究組推薦；**AI2 已裁決：採 B＋負控測試，候選 A 暫不建**）推薦：**候選 A（只契約化「日期可呈現、新鮮度＝無法判定」＋身分/日期/去重鍵）**，共同口徑（候選 C）已由 GPT c7581270667 裁定，見 §5。

## 1. 三名稱／兩資料集 身分與屬性對照
| 項目 | 11672（端點 FMTQIK） | 11755（端點 MI_5MINS_HIST） |
|---|---|---|
| endpoint | `https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK`（FACT `twse_openapi_client:URL_FMTQIK`） | `.../v1/indicesReport/MI_5MINS_HIST`（FACT `official_twse_mi5mins_cache_producer:URL_MI5MINS_RECORDED`） |
| dataset id | `data.gov.tw:dataset:11672`（FACT `official_cache_store:DATASET_FMTQIK`） | `data.gov.tw:dataset:11755`（FACT `…mi5mins_cache_producer:DATASET_MI5MINS`） |
| 官方名稱 | 集中市場每日市場成交資訊（FACT `data_cache/official/NOTICE.md`） | 發行量加權股價指數歷史資料（FACT `…mi5mins_cache_producer:NOTICE_SECTION_REQUIRED`；NOTICE.md 另有 11755 節） |
| 檔名 | `twse_fmtqik.json`／`.body.json`／`.attempts.json`（FACT `official_cache_store:*FILENAME_FMTQIK`）；日快照 `twse_fmtqik.snapshot.<as_of>.body.json`（FACT `…mi5mins_cache_producer:snapshot_filename`） | `twse_mi5mins.json`／`.body.json`／`.attempts.json`／`twse_mi5mins.snapshot.<as_of>.body.json`（同上） |
| data registry 條目 | **有**：「大盤成交統計」identifier `FMTQIK`、frequency `daily`、`state_key=None`（FACT `src/data/core/data_registry.py` DATA_REGISTRY） | **無**（grep `11755\|MI_5MINS` 於 data_registry.py 0 命中；R2 盤點 A17 亦載「登記外」）。未經第二組驗證 |
| 日期欄 | `Date`，嚴格 7 碼**民國**YYYMMDD→西元（FACT `twse_market_day:_parse_roc_date`、`parse_fmtqik`） | 同（`parse_mi_5mins_hist`，同檔） |
| 其他欄 | `TradeVolume/TradeValue/Transaction/TAIEX/Change`；單位官方未聲明（`UNITS_DECLARED_BY_OFFICIAL=False`） | `OpeningIndex/HighestIndex/LowestIndex/ClosingIndex`（同檔檔頭） |
| 發布節奏 | 官方：NV。本專案：`cron '23 9 * * 1-5'` UTC＝台北平日 17:23；producer 過 `PUBLISH_AFTER_TAIPEI_HOUR=17` 才取（FACT `.github/workflows/publish_official_twse_daily.yml`、`official_twse_cache_producer:PUBLISH_AFTER_TAIPEI_HOUR`）。每個端點每個執行台北日最多 1 次實際 GET＝專案自設保守預算（Q36＝GPT c7581270667 (ii)；資料日另作去重鍵；17:00／17:23 僅適用此兩個 TWSE 端點，非其他來源共同門檻），非官方（FACT producer docstring） | 同；官方頁自述「最新月份之逐日資料」，實際窗口列數＝NV（FACT mi5mins producer docstring） |
| 去重鍵 | 解析層**不去重、不排序**，要求嚴格遞增，重複日期→invalid（FACT `twse_market_day` 檔頭規則 3）。落地去重＝日快照以**資料日 as_of** 為檔名、write-once（FACT `write_bytes_once`、`tests/test_official_twse_mi5mins_producer.py` 「named by the data date as_of not the fetch day」）。同一帳本鍵＝（台北日、端點範圍 claim） | 同 |
| as_of 口徑 | 最後一列 `Date`（`rows[-1]`）；與 `fetched_at`（UTC，抓取時間，非發布時間）分離；讀取層驗 `as_of==最後列`、`as_of_after_fetch_day`（FACT `official_twse_cache_fact_service:REASON_AS_OF_MISMATCH/REASON_AS_OF_AFTER_FETCH`） | 同（producer `meta["as_of"]`） |
| 讀取層（fact） | **有** `official_twse_cache_fact_service.get_official_close_fact` | **無**（grep `mi5mins` 非 tests 僅 producer＋3 個 scripts：`update_official_twse_cache.py`、`publish_data_pr.py`、`merge_official_twse_data_pr.py`）。未經第二組驗證 |
| 休市判斷 | 解析層：週末拒絕、**平日國定假日無法判**；休市表由 `twse_holiday_fetcher`（官方 holidaySchedule，Date 亦 7 碼民國；檔頭自述沙箱未拿到真實回應＝**格式 INFERENCE**）轉 `CalendarSets` | 同 |
| 授權 | NOTICE：OGDL 第1版；NOTICE 自述「取得合法性與排程授權 NV／HOLD」；DEC-231 客戶就 11672／11755 取得權利授權、**不外推**；DEC-238 另於專案層級涵蓋較寬的 TWSE／TPEx 官方 OpenAPI，逐集條款仍待證（本草稿不將任何資料集升為已核可來源）（FACT docs/DECISIONS.md DEC-231） | 11755 NOTICE 節缺＝producer fail-closed `notice_unverified`（FACT） |

標記：身分、欄名、格式、去重鍵＝FACT（讀碼）。「官方實際發布時點、11755 窗口列數、真實回應是否恆為此形狀」＝NV。

## 2. 與 risk engine 的邊界
- FACT：引擎新鮮度規則唯一出處 `shared/freshness_policy.py:FRESHNESS_POLICY`（9 鍵：VIX_Index/BIAS240_pct/PCR/Futures_Net_Short/Index_Below_MA5/ISM_PMI_or_OECD_CLI/PMI_Prev_Month/M1B_YoY_pct/M2_YoY_pct），`DAILY_MAX_LAG_TRADING_DAYS=3`。
- FACT：registry→policy 對照 `src/compute/health/registry_calendar_map.py` 只登 `^VIX`；`FMTQIK` 不在其中（`tests/test_registry_calendar_map.py::test_only_fact_vix_registered`、`test_all_other_daily_registry_identifiers_return_none`）。
- FACT：引擎日期輸入 BIAS240/MA5 來自 `^TWII`（Yahoo）`bias_info.as_of`／`index_as_of`（`src/compute/macro/dated_inputs.py:extract_bias240/extract_ma5`），**不讀 FMTQIK/11755**。
- 誰讀誰：`official_twse_freshness` → import `shared.freshness_policy.assess_daily`＋fact service；**反向無**（引擎不 import 它）。grep：`grep -rln "official_twse_freshness\|official_twse_cache_fact_service" --include=*.py .` 非 tests 僅 shared 常數 docstring、freshness、fact、producer 自身 → **無 production 消費者**；`tests/test_twse_openapi_no_production_caller.py` 鎖 import 形狀（亦見 R2 盤點）。未經第二組驗證。
- 唯一 production caller：`official_market_day_service`（僅 FMTQIK，旗標預設關、loopback）→ `app_ui2.py`／`src/ui2/views/market.py`；其新鮮度用 `STALE_DAYS_DAILY=7` 曆日，非引擎 3 交易日。
- 結論：**無 import 路徑**把 11672/11755 接進引擎；新契約必須維持這個狀態。

## 3. 負控（現有測試防誤映／誤判新鮮）
| 測試 | 防什麼 |
|---|---|
| `tests/test_registry_calendar_map.py`（`test_only_fact_vix_registered`、`..._return_none`、`test_map_holds_no_calendar_rights_values`） | 防 FMTQIK 被硬映進 policy key／對照表存日曆值 |
| `tests/test_batch_z61.py`（`FRESHNESS_POLICY[...]==` 鎖、突變 `FRESHNESS_POLICY["PCR"]=` 失敗） | 鍵集與值被鎖、mapping 唯讀 |
| `tests/test_official_twse_freshness.py`（無休市表→寬區間 undeterminable 不判 stale；資料日在未來→undeterminable；非 ok fact→undeterminable） | 判不出不冒 fresh/stale |
| `tests/test_official_twse_freshness_consistency.py` | 結果物件不可自相矛盾（突變測試） |
| `tests/test_twse_openapi_no_production_caller.py` | 限制 L1/producer/fact 的 caller 與 import 形狀 |
| `tests/test_twse_market_day.py` | 解析 fail-closed、零量/缺值不補 0 |
| 缺口（依 D1 c7485640056 縮窄）：`test_twse_openapi_no_production_caller.py`（EXTRA_TOKENS 含 `MI_5MINS_HIST`＋AST import 掃描）已鎖 11755 的**具名形態**（registry／reader／producer 匯入）；真缺口僅 (1) 不含該字樣、只以數字 `11672`／`11755` 出現的 registry 條目或 src／shared 檔，(2) 「資料集日期不得當引擎 as_of」無專屬測試（原僅由 import 圖結構保證）。本 PR 的 `tests/test_dataset_date_not_engine_guard.py` 補此兩項：引擎側模組的**傳遞 import 閉包**（AST）不得含官方資料集模組、FRESHNESS_POLICY 鍵集無資料集鍵、數字形態精確集合；限制＝動態匯入僅以字串常數補強，起點清單為寫死（新增引擎根檔須同步）。 |

## 4. 欄位映射對照（資料集日期欄 → 現有 consumer 欄）
| 資料集欄 | 現有 consumer 欄 | 狀態 |
|---|---|---|
| FMTQIK `Date` | `TwseMarketDayResult.as_of`→`OfficialMarketDayVM.as_of`(ISO)；cache meta `as_of`；`OfficialCloseFact` 的資料日 | FACT 已通 |
| FMTQIK `TAIEX`／`Change` | `OfficialMarketDayVM.close_text/change_text` | FACT 已通（僅 O-1a 單日卡） |
| FMTQIK `TradeVolume/Value/Transaction` | 無（單位 NV，VM 無欄） | 刻意不接 |
| 11755 `Date`／`ClosingIndex` 等 | **無任何 consumer**（無 reader、無 VM、無 registry） | 空白 |
| 任一資料集 `Date` | 引擎 `BIAS240_pct`/`Index_Below_MA5` 之 as_of | **不得映射**（來源為 ^TWII；FMTQIK 為不同來源，TAIEX 對帳只存在於 `pair_facts_and_ohlc`） |
| `fetched_at` | 不得當資料日／新鮮度（`official_twse_cache_fact_service` docstring） | FACT |

## 5. 具名最小合法設計候選
### 候選 A：`DatasetDateContract`（日期可呈現、新鮮度恆「無法判定」）— **工程自決（內部設計）**
- 做：L0 純契約（frozen dataclass／常數）描述「資料集身分（dataset id、endpoint）＋資料日(as_of)＋抓取時間＋去重鍵(as_of)＋新鮮度＝`undeterminable`、原因碼 `dataset_threshold_unratified`」；日期照顯，不輸出 fresh/stale、不輸出天數。11755 先只登身分，不建 reader。
- 不做：不改 `FRESHNESS_POLICY`／registry_calendar_map／原 6 鎖；不用 3 交易日或 7 曆日；不接引擎；不新增排程/來源；不碰 `RIGHTS_VERIFIED_SOURCE_AVAILABLE`。
- 檔案範圍（僅列名）：新 L0 檔（如 `shared/ui2_contract/` 下）＋新測試（含負控：registry 不得多登、鍵集不變、無 import 自引擎）。
- 優：零新判定、與限制(4)完全相容；缺：沒有新鮮度資訊；使用者只看到日期。風險：被誤讀為「已新鮮」→以固定文案與原因碼壓住。
- 自決理由：純內部契約、未定義任何門檻/日曆語意，屬資料真實性防護。
### 候選 B：文件化契約（docs-only）— **工程自決**
- 做：把本報告 §1/§4 升為 docs 契約草稿（身分、欄名、格式、去重鍵、as_of 口徑、NV 清單）。不做：不改程式。檔案：新 docs 一份。優：零風險、可供客戶裁示引用；缺：無機器鎖。風險：文件漂移（本檔 §8.2.A.0 規則式問題）。
### 候選 C：資料發布時效共同口徑（GPT c7581270667【12/11 雙案資料發布時效共同口徑】已裁定；現行）
> 股票交易日、基金NAV估值日與發布/可得時點、取得時點、執行日分立；共同產品原則＝按各資料項/合法來源/標的級別/頻率及已核發布日曆與時區判下一應有發布，未到應發布時點不因本日資料尚未出而判過期，亦不因當日下載舊資料即判新鮮；實際發布未證不填取得日，發布規則/資料日期/日曆未核則無法判定，區分尚未發布/取數失敗/來源隔離/缺資料/未評。延遲、距今、預期發布落差、TTL獨立。取得後依資料身份+觀測日+適用版本/修訂去重及核日期，不能把週二下載週一NAV當週二NAV；正式修訂仍依原契約。

- 四量分立（GPT c7581270667 M3；原文）：改各自欄：資料日距今(曆日/已核交易日)、發布至取得延遲(時間差)、應發布缺口(已到期且缺的目標觀測期與最早欠缺截止時刻，不能用下一未到期發布日掩歷史缺口)、快取保存期限TTL(原單位，秒/分/天不強轉，非資料有效期)；weekday推估不冒交易日。
- 單一判定入口（GPT c7581270667 M2；規則句）：新鮮度只有單一正式判定入口，須核時區、有證據的日曆覆蓋上界、評估瞬間與 next_expected_release_at；日粒度只顯示日期，不下日內是否已發布的結論；17:00 是專案自訂的取數窗口，不是官方發布證明；缺規則、日曆或覆蓋期一律無法判定；已證資料早於自訂窗口取得，不得只因窗口就判錯。
- 狀態分立（規則句；P1 c7613868155 對照 #1695）：RELEASE_DUE＝已到預期發布時點而最新一期尚未取得（已有前期值），或前期有已到期缺口；完全無值且已到期＝MISSING_DATA，兩者不混讀；與尚未發布、取數失敗、來源隔離、未評、無法判定各自分立。
- 狀態獨立（GPT c7581270667 M4；規則句）：來源與取數狀態跟新鮮度互相獨立；已知的隔離、失敗或未執行原因要保留，不得由它推斷資料新舊；日曆或規則未知只影響新鮮度；未到發布時點時，「沒有值」不得算成應有缺值。
- 有值但無資料日（GPT c7581270667 共同口徑「資料日期未核則無法判定」；#1698 實作）：有值而缺資料日＝`UNDETERMINED`（reason 固定「有值但無資料日」）；`MISSING_DATA` 僅指**無值**事實（未到應發布時點之無值＝尚未發布，不算缺值）。
- 同鍵異值（GPT c7581270667 M1；原文）：取代為相同身份/觀測日/版本且規範化內容相同才冪等；同鍵異值conflict隔離、禁止任選首筆/最後筆，未證修訂版本不自行編號冒官方；不同已證版本留存及PIT可得時間後選適用，不一律當衝突。
- 不新增真取數／排程／正式金融門檻／權利／私值／部署；既有 Gate 不變；其他文件只引用本節，不複製正文。各來源參數見 §7。

**推薦**：A（＋B 作證據文件）立即可行；C 已有現行口徑（上）；發布規則、資料日期或日曆未核之項一律維持 `undeterminable`。理由：A/B 不產生任何未核門檻，且補上 §3 缺口的負控。

## 6. NV 清單
官方實際發布時點；11755 窗口列數與真實回應形狀；holidaySchedule 真實回應格式（來源檔自述未驗）；repo 無真實快取樣本可驗節奏；授權/排程合法性（NOTICE 自述 NV/HOLD）；「11755 無 consumer/registry」之全稱判斷（grep 見上，未經第二組驗證）。

## 7. 來源參數事實表（B1 c7612270074 純唯讀盤點，GPT c7581270667 (2)；只列事實）
證據等級：**已證**＝repo 內有官方文件／程式／測試可核；**專案自訂**＝本專案保守規則、非官方；**二手**＝僅 repo 文件轉述；**NV**＝無法核（含官方原文不可得）。時區未註明者＝台北。二手與 NV 等級之欄位不得直接作為接線判定依據；須先升級為已證，才可作為接線判定依據（G1 c7614528456）。

| 來源群（R2 ID） | 發布週期 | 營業曆 | 發布時點證據 | 取數預算現況 | 修訂規則 |
|---|---|---|---|---|---|
| TWSE FMTQIK／MI_5MINS_HIST（A10／A11／A17）、`holidaySchedule`（A15） | 日（A15＝年度＋臨時休市事件） | TWSE（A15 本身即營業曆來源；補抓才用 `is_verified_business_day`） | 官方 NV；17:00／17:23＝專案自訂 | 每端點每執行台北日 ≤1 GET（帳本硬界線）；失敗冷卻 | NV（本專案只信快取當下值，日快照 write-once 不覆寫） |
| TWSE BFI82U／T86／MI_MARGN／BWIBBU_d（C01、C02、C05、F05）、TPEX 對應（C07、F05）、板塊資金流快取（C12） | 日；BFI82U 盤後約 14:30（二手） | TWSE／TPEX | 二手／NV；C12 cron 時點＝專案自訂 | 讀取時取；cron 每日 UTC 09:00／09:30；無統一預算紀錄 | NV |
| TAIFEX（C08–C11） | 日；盤後約 14:00（二手） | TAIFEX（與 TWSE 同曆否 NV） | 二手 | 讀取時取 | NV |
| FinMind 日頻（A09、C03、C04、C05） | 日（上游自 TWSE 彙整，落後量 NV） | TWSE | NV | 受 FinMind 配額（限額逐一核 NV） | NV |
| Yahoo 台股指數（A01、A02）；其餘 Yahoo 日頻（A03–A08） | 日；美股 EOD 16:00 ET（二手） | 台股指數＝TWSE；美股序列＝NYSE（`freshness_policy` 對 VIX 用平日上界） | NV | cron UTC 09:00 | NV；程式內去時區（`tz_localize(None)`），原時區標記未保留，資料日可能與台北日差一天（NV） |
| FRED／BLS、中國序列、重貼現率（M01、M08、M09、M10） | 月；FRED CPI 月後約 13 天（二手） | 不適用（以資料月＋發布週期判，`shared.staleness.monthly_release_status`） | 二手；FRED 權利 HOLD | 讀取時取 | NV（FRED vintage 規則 repo 未載） |
| 台灣 PMI（M02，data.gov.tw 6100） | 月（官方頁「每1月」＝已證） | 不適用 | 週期已證、實際發布日 NV | 現況＝A 管線（每日 cron；7 源賽跑，代理，停在 2026-10 metadata）；目標＝B 官方嚴格解析，合法取得與版本／失敗／回滾驗證齊備後單一切換（Q40） | NV |
| NDC 燈號（M03）、CBC M1B／M2（M04；EF15M01 月後約 27 天，二手）、出口（M05）、FinMind CPI／失業率（M07） | 月 | 不適用 | 二手／NV | 每日 cron（讀取時取） | CBC EF15M01 歷史列可被修訂＝已證（`cbc_ef15m01.py:29` 註解），窗口 NV；其餘 NV |
| FinMind 月營收（F01，約月後 10 天，二手）／MOPS t21sc03 | 月 | 不適用 | 二手 | 查詢時取 | NV |
| FinMind 財報三表（F02，約季後 45 天，二手）、MOPS 財報（F03、F06）、Goodinfo 備援 | 季；法定申報期限 NV（repo 無法規原文，law.fsc.gov.tw 403） | 不適用 | NV／二手 | `update_fundamentals.yml` 僅 `workflow_dispatch`（schedule 已停）；是否觸發屬本人保留；快照現況落後一期（P1 c7611544263） | 財報重編規則 NV，不得假設不修訂 |
| 股利／事件類（F04、F07、A14）；ETF（E01–E03） | 年／事件；ETF 日 | 事件；ETF＝TWSE | NV | 讀取時取 | NV |
| 本專案自產（X04–X06、M12） | 事件／月／營業日 | TWSE（總經訊號日） | 專案自訂 | 1 次／觸發（X05 cron `0 6 2 * *`、`40 9 * * 1-5`） | 不適用 |

事實小結：①只有 TWSE 兩個 OpenAPI 端點有專案內已程式化的發布時點規則；其餘來源 repo 內無發布時點規則，新鮮度只靠 `freshness_policy`（日頻＝落後交易日數、月頻＝資料月＋發布週期）。②營業曆不是單一（TWSE／TPEX／TAIFEX、NYSE、月頻無營業曆），現行唯一已核營業曆來源＝TWSE `holidaySchedule`（只對 TWSE 端點有證據）。③除 TWSE 兩端點外，取數預算無統一紀錄。④NV 恢復條件：官方發布時點需官方原文或經授權之唯讀探測（本環境對該等主機被拒，不繞）；FinMind 配額與欄位需逐欄讀 fetcher；Yahoo 時區標記需一次授權的唯讀樣本。

（本檔除上列已標現行之節外為草稿，非生效規則；沙箱路徑已移除）
