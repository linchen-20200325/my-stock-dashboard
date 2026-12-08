# 大盤 Lens 以官方 FMTQIK 快照為新輸入——契約修訂草稿（2026-12-05）

> **地位**：**草稿**。⛔ 不是施工授權、⛔ 不是 DEC、⛔ 不是 Active Contract、⛔ 不解除任何 Gate、⛔ 不改任何程式／版面／公式／門檻。
> 本檔只新增這一個檔案；基線 `main` 282983fa（工作樹 `a-line3-lens`）。
> **標籤約定**：每個事實句標 **FACT**（附 `檔:行` 或留言 ID／DEC 號）、**INFERENCE**（作者推論）、**RECOMMENDATION**（建議，非裁示）；查不到寫 **NV**，不補。
> 行號量測日 2026-12-05，會隨重構漂移（`docs/vnext` 慣例：以符號名為主，行號只供現場定位）。
> **驗證狀態**：本人自跑，**未經第二組驗證**（CLAUDE.md §-2 規則 6）；下列全稱式敘述（例如「零 caller」「只有這幾處」）只當待驗事項。
> **前置提醒（CLAUDE.md §-1）**：沒有客戶／總管指派或實際 bug 觸發，本草稿所述任何施工都不得動工；本檔是「若要做，契約該怎麼改」的資料整理，不是「該去做」的理由。

---

## 1. 背景與目的

1. **FACT**　Lens 契約 `docs/vnext/ONEBRAIN_TOPIC_LENS_CONTRACT_V0_2026-12-04.md` §4（:51）：📊 大盤 Lens 唯一輸入＝`RealFeedSnapshot.regime`／`regime_error`，加呼叫端選填 `regime_as_of`／`regime_is_stale`（現行恆 None）；§5（:68）寫明「現行位階契約沒有 as_of、也沒有 freshness 規則 ⇒ 所有現行輸入恆為 Level 0」。
2. **FACT**　`src/services/ui2/market_lens.py::build_market_lens`（:192-245）只讀 `snap.regime`；`RegimeFact` 只有 5 欄 `regime／light／source／is_loaded／has_file_error`（`src/services/ui2/real_canonical.py:171-175`），欄位集合被 `tests/test_ui2_real_feed.py:322` 釘死，**沒有資料日**。
3. **FACT**　`market_lens` 零 production caller，由 `tests/test_ui2_market_lens.py::test_lens_has_no_production_caller`（:170）鎖定；市場頁 `conclusion`／OneBrain 槽仍是 `⬜ 尚未提供`（`real_canonical.py:630-631`、`:641`）。
4. **FACT**　DEC-231（`docs/DECISIONS.md:11516`）記錄客戶對證交所 OpenAPI 11672／11755 的取得權利與「每日一次窄排程」的裁示，但同條「未授權／不含」（標題 :11582，內文 :11584）明寫排程、自動合併機制尚須施工 PR 驗收才生效。倉內現況：`data_cache/official/` 只有 `NOTICE.md`（`ls`，2026-12-05），**無任何快照**；既有 `.github/workflows/update_official_twse_cache.yml` 只有 `workflow_dispatch`、無 `schedule`（該檔開頭註解）。
5. **FACT**　FMTQIK 的讀取層 `src/services/official_twse_cache_fact_service.py`（#1314）與新鮮度層 `src/services/official_twse_freshness.py`（#1318，後續 #1324）都已存在，但 `src/`、`shared/`、`app*.py` 內除 `official_twse_freshness.py:28` 引用 fact_service 外，沒有其他 production 檔 import 這兩個模組（`grep -rn`，2026-12-05）。
6. **目的（INFERENCE）**　評估：是否讓 Lens 多一個**獨立標示**的輸入——官方 FMTQIK 快照的「事實狀態＋資料日＋新鮮度」，以取代 Lens 目前「資料日／新鮮度恆缺」的狀況。**關鍵風險（INFERENCE）**：FMTQIK 的 `Date` 是「加權指數收盤日」，**不是**位階（`arbitrate_regime`）各輸入腿的資料日；直接拿它填 `regime_as_of` 等於替位階發明資料日（見 §5 方案 C）。

---

## 2. 輸入欄位與單位表

**來源（FACT）**：`src/data/stock/twse_market_day.py`（`parse_fmtqik`，:460-462）解析官方 `exchangeReport/FMTQIK`；`SOURCE_FMTQIK="TWSE:openapi/exchangeReport/FMTQIK"`（:69）；快取讀取＋重驗＝`official_twse_cache_fact_service.get_official_close_fact`（:108-113），回傳 `OfficialCloseFact(state, reason, result, source, dataset, url, fetched_at)`（:69-96）。
**單位（FACT）**：`UNITS_DECLARED_BY_OFFICIAL = False`（`twse_market_day.py:74`）——官方 JSON 沒有逐欄單位聲明；網頁報表慣例「股／元／筆」是慣例不是聲明；因此欄名帶 `_raw`，**不換算、不補單位、不縮放**（docstring :20-25）。**本草稿不得宣稱任何單位。**

| 官方欄（:133-139） | 輸出欄（`MarketFactsRow` :154-169） | 型別 | 單位 | 解析／驗證（FACT，docstring :32-41） | Lens 可用？ |
|---|---|---|---|---|---|
| `Date` | `date`；結果層 `as_of`＝最後一列 | `date`（民國 7 碼→西元） | 不適用（日曆日） | 嚴格 7 碼、非週末、不晚於台北今日、嚴格遞增、不去重不排序；週末拒絕、**平日國定假日無法判斷** | **可用（僅作「加權指數官方資料日」）**；⛔ 當作位階資料日；⛔ 當作發布時點（官方發布時點未知，:27-30） |
| `TAIEX` | `taiex_close_points` | float（另帶 `taiex_close_raw_text`，`compare=False`） | 官方未聲明；欄名以 `_points` 標示語意為指數點（:22-23，**語意標示，非官方聲明**） | `≤0`→`taiex_close_not_positive`；缺值整批 invalid，絕不補 0 | **有條件可用**：只作「原值」證據；顯示須經 L0 `close_in_display_range`／`format_points`（`shared/ui2_contract/official_market_day.py:145`）；⛔ 自算任何衍生值 |
| `Change` | `change_points` | float（允許單一前導 `+`／`-`） | 官方未聲明；`_points` 語意同上 | 同上 | **v1 建議不納入 Lens**（INFERENCE：Level 0 禁方向詞，`validate_market_lens` :151-153；正負號易被讀成漲跌）；O-1a 路徑「不加色、不加箭頭、不加漲／跌字」（`official_market_day.py` docstring） |
| `TradeVolume` | `trade_volume_raw` | float | **未聲明（NV）** | `==0`→`trade_volume_zero_suspect`，整批 invalid | **不可用**（DEC-181 後續紀錄〔`docs/DECISIONS.md:11429` 起〕「不含」列：成交量與成交金額，單位 NV） |
| `TradeValue` | `trade_value_raw` | float | **未聲明（NV）** | 同上（負值→`_negative`） | **不可用**（同上） |
| `Transaction` | `transactions_raw` | float | **未聲明（NV）** | 同上 | **不可用**（同上） |
| （非官方欄）`fetched_at` | `OfficialCloseFact.fetched_at`／`TwseMarketDayResult.fetched_at` | UTC ISO／aware datetime | 時間點 | 抓取時間，與 `as_of` 完全分離 | **不可用於資料日／新鮮度**（FACT：fact_service docstring :12「不是官方發布時間」；SG-10 決策單同樣禁以 `fetched_at` 頂替資料日） |

**明確排除（FACT／INFERENCE）**
- ⛔ 不得自算漲跌幅／前日比／與 Yahoo／parquet 台股卡算差值（DEC-181 後續紀錄〔:11429 起〕「不含」列；FACT）。
- ⛔ 不得用於 OHLC 契約：FMTQIK 只有收盤，沒有開高低；OHLC 屬 `MI_5MINS_HIST`（O-1b 另批；`twse_market_day.py` docstring :17-18；本草稿**不含**該端點，FACT）。
- ⛔ 不得「補列、補 N 日 K、取最近日」：結果只含實際收到的列（docstring :41）。Lens 若取值，沿 O-1a 口徑只取 `rows[-1]`（`official_market_day_service.py` docstring「輸出」段）。
- 數值型別：JSON 數字或純數字字串兩種都收，實際是哪種屬 NV（docstring :25）。

**與 O-1a 既有「原值、不自算」口徑的關係（FACT）**：`src/services/official_market_day_service.py`（L3，單次取數）與 `shared/ui2_contract/official_market_day.py`（L0）只輸出單日收盤原值、官方漲跌點數、資料日、抓取時間，成交量／成交金額「VM 連欄位都沒有」（service docstring :9-10）。**RECOMMENDATION**：Lens 輸入沿用同一口徑——只收「狀態＋資料日＋新鮮度」，若需要數值也只用 O-1a 的 `format_points` 原值字串，不新發明格式化。

---

## 3. as_of／新鮮度判準（沿用既有常數，不新增門檻）

**時鐘規則（FACT）**：`tests/test_ui2_guards.py` G2（`check_vm_purity` :123-142；`_CLOCK_CALLS` :119）禁 `src/services/ui2/` 純 VM 檔讀時鐘；G2F（`G2F_IMPORT_ALLOWLIST` :184、`_G2F_BANNED_NAMES` :196、`_G2F_BANNED_ATTRS` :208）禁 `real_feed.py` 出現 `datetime`／`time`／`now`／`today`。→ **「今天」只能在 L3（`src/services/` 非 `ui2/`）或 L6 取得並注入**。現況 L3 已知至少三處讀時鐘（FACT，已核對）：`official_twse_cache_fact_service._current_taipei_today`（:103-105，薄包裝）、`src/services/market_twii_view_service.py:231`（`datetime.now(taipei_tz()).date()`）、`src/services/trading_calendar_service.py:44`（`taipei_today(now=None)` 內 `datetime.now(timezone.utc)`）；**本草稿未窮舉**（單組、未經第二組驗證，全稱「唯一」不成立）。結論不變：時鐘只能在 L3／L6 取得並注入；`assess_official_close_freshness` 要求呼叫端注入 aware `now`（:92-97）。

**兩套現存機制並陳（FACT）**

| 面向 | 判準 A（曆日 7）：`shared/staleness.py::STALE_DAYS_DAILY` | 判準 B（交易日 3）：`src/services/official_twse_freshness.py`（#1318／#1324） |
|---|---|---|
| 數值／單位 | `7`，**曆日**（`shared/staleness.py:135`；註解範疇含「大盤 regime」） | `DAILY_MAX_LAG_TRADING_DAYS = 3`，**交易日**（`shared/freshness_policy.py:115`，由 `official_twse_freshness.py:25` import；不另設門檻） |
| 規則出處 | 顯示用＋AI 標記，**不是計分規則**（`shared/freshness_policy.py` 檔頭「已知待接線事項」表） | 客戶 2026-10-14 Q-z37=A（`shared/freshness_policy.py:5-9`） |
| 判定 | `days > 7`→STALE（`official_market_day_service.py:211`、`:220`；`staleness_days` 為 None→UNDETERMINABLE） | `fresh`／`stale`／`undeterminable`（`official_twse_freshness.py:31-33`）；`is_stale` 對映 `False／True／None`（:48） |
| 休市表 | 不需要 | 呼叫端注入 `CalendarSets` 或 `None`；`None`→區間法，`count_trading_days_after` 在 `cal is None` 時 lower=0、upper＝曆日數（`shared/trading_days.py:138-139`）→ 常得 `undeterminable`（原因碼 `trading_calendar_unavailable`） |
| 現用者 | O-1a 單次取數路徑（`official_market_day_service.py:62`）；UI2 台股卡片（SG-10 §4 F2） | **無 production 使用者**（上節第 5 點）；為官方快取路徑（fact_service→freshness）而寫 |

**哪一個是官方快取路徑已採用的（FACT）**：判準 B。`official_twse_freshness.py` 直接 `import` fact_service（:28）並以 `OfficialCloseFact` 為輸入；判準 A 被 O-1a「單次取數」路徑採用，而非快取讀取路徑。

**RECOMMENDATION（待裁示 G-3）**：Lens 採 **判準 B**（交易日制、委派 L0 `assess_daily`），理由（皆 INFERENCE，據上表）：①判準 B 是快取路徑已有的判定，Lens 不必另寫第三套；②判準 B 的三態對映 `False／True／None` 與 Lens 既有 `regime_is_stale: bool | None` 簽名同形（`market_lens.py:192-193`）；③判準 B 的門檻是客戶核准的計分輸入規則，判準 A 是顯示用，SG-10 決策單也警告兩套並存會讓同一資料出現兩種「過期」（`UI2_REGIME_ASOF_FRESHNESS_DECISION_SHEET_SG10_2026-12-05.md` §4 F1／F2 列）；④判準 B 對「判不出來」有原生的 `undeterminable`，不會把缺休市表補成 fresh。**不得自創新門檻、不得兩套並用。**
**休市表來源（NV／待裁示）**：判準 B 的精確判定需要 `CalendarSets`，既有取得路徑是 L1 `src/data/stock/twse_holiday_fetcher.py`（GET `holidaySchedule`，另一個 openapi 端點，已被 `src/services/trading_calendar_service.py`、`macro_engine_inputs.py` 使用，FACT）。在 Lens 路徑重用它＝**新增一個 call site 與一次執行期取數**，與 §8「不新 GET」衝突與否＝待裁示；v1 保守選項＝傳 `None`（零額外 I/O，代價＝常得 `undeterminable`，INFERENCE；此選項下 §4 表「ok＋`stale`」列不可達，見 §4 表後 FACT）。

---

## 4. missing 顯式規則

**通則（FACT／RECOMMENDATION）**：missing≠0、missing≠中性、missing≠安全（契約 §3(3)、`SAFE_READINGS` `market_lens.py:64`）；無證據＝`⬜ 無法判定`（`TEXT_RISK_CAP_UNDETERMINABLE`，`shared/ui2_contract/text.py:38`）；`fetched_at` 不得頂替資料日。

**映射（RECOMMENDATION；字樣只引 L0 `TEXT_*`，不發明新文案）**

| 情形 | fact（`official_twse_cache_fact_service`） | freshness（`official_twse_freshness`） | Lens 影響 | 呈現（L0 常數） |
|---|---|---|---|---|
| 無快照檔 | `missing`／`cache_missing`（:119） | `undeterminable`／`fact_missing` | 官方證據缺 → 缺口句；**不改變** regime 路徑的 Level | 狀態用 `TEXT_RISK_CAP_UNDETERMINABLE`「⬜ 無法判定」（依本草稿任務指示）；見下「待裁示 C-1」 |
| 有檔但重驗失敗（`bad_schema`／`sha256_mismatch`／`as_of_mismatch`／`parse_*`… 18 類固定原因碼＋`parse_<原因>` 前綴，:42-61） | `invalid`／固定原因碼 | `undeterminable`／`fact_invalid` | 同上；**原因碼只留內部證據**，不上畫面（工程字樣，`tests/test_ui2_p1_human_text.py:39` `ENGINEERING_VOCAB` 精神） | `TEXT_RISK_CAP_UNDETERMINABLE` |
| ok＋`fresh` | `ok` | `fresh`／`within_lag_limit` | 官方證據齊備（資料日＋原值可追溯）；**單獨不構成 Level 2**（見下） | 無缺口句 |
| ok＋`stale`（**僅休市表已提供時可達**，見表後 FACT） | `ok` | `stale`／`beyond_lag_limit` | 缺口句「資料新鮮度」 | `TEXT_STALE_UNKNOWN`「⚠ 可能已過期」；⛔ 用 `TEXT_STALE_DAYS_FMT`（單位是「天」，判準 B 給的是**交易日**數，直接套會誤標，INFERENCE；要印天數須先過 Copy Gate） |
| ok＋`undeterminable`（`trading_calendar_unavailable`／`_incomplete`／`data_date_in_future`） | `ok` | `undeterminable` | 缺口句「資料新鮮度」 | `TEXT_STALE_UNKNOWN`（與 `market_lens.py:221-222` 現行 `regime_is_stale=None` 的處理一致，FACT） |

**`calendar=None` 時 `stale` 不可達（FACT，讀碼＋實測，非窮舉）**：`assess_official_close_freshness(calendar=None)` 時，`count_trading_days_after` 的 lower 恆為 0（`shared/trading_days.py:138-139`，`cal is None`⇒區間內每天皆未知⇒lower 0、upper＝曆日數），而 `assess_daily` 只在 `cnt.upper <= max_lag` 回 FRESH、`cnt.lower > max_lag` 才回 STALE（`shared/freshness_policy.py:270-290`；`src/services/official_twse_freshness.py:93-130` 轉出）⇒ 只會回 `fresh`（upper≤3）或 `undeterminable`，**不會回 `stale`**。另以 3 組資料日 2026-11-02／2026-01-05／2026-12-01 對 today=2026-12-05（calendar=None）實測，皆得 lower=0、UNDETERMINED（upper 依序 33／334／4）；**僅 3 組，非窮舉**。據此：§3 v1 保守選項（傳 `None`）下，上表「ok＋`stale`」列**不可達**，該列只在提供休市表（`CalendarSets`）時成立。

**待裁示 C-1（語意歸類）**：「檔案不存在」依 `text.py` 語意可歸 Missing（`TEXT_MISSING_NOT_FETCHED`「⬜ 資料未取得」:13）或 Unable to Determine（`TEXT_RISK_CAP_UNDETERMINABLE` :38；DEC-124 區分兩者，`text.py` :75-88 允許字樣表）。本草稿依任務指示用「⬜ 無法判定」；改用「資料未取得」＝文案裁示（Copy Gate）。`invalid`（資料壞）是否改紅（`TEXT_UNAVAILABLE`）＝NV；**RECOMMENDATION**：與 `missing` 同為灰，因 Lens 現行只在「位階讀取例外」用紅（`market_lens.py:211-213`），而重驗失敗是「資料不可用於判斷」不是「系統當機」。

**Level 2 能否成立的條件（INFERENCE，依規格第六章 `UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md` 第六章「Level 2／Level 1／Level 0」條目 與契約 §3(1)「不造第二判定」）**
- FMTQIK 是**事實**，不是規則結果；它單獨為 ok＋fresh，**不足以**讓 Lens 升到 Level 2。Level 2＝「所有原正式必要條件成立並揭露日期來源」＝現行 §5 的路徑（位階已載入＋合法位階資料日＋明確未過期，`market_lens.py:229-245`）。
- 位階資料日／新鮮度要由 SG-10 另案決定（決策單 §3 候選 A–E，**不是**由 FMTQIK 供應）。
- 規格第六章把「核心價格證據有效、輔助證據不足」描述成 Level 1，而 Lens 的 Level 1 仍受 #1275 DEC Gate 擋（`LEVEL_1_HOLD`，`market_lens.py:45-47`）→ 即使 FMTQIK 有效，位階缺值時仍停在 Level 0。
- 若將來裁示把「FMTQIK ok＋fresh」列為 Level 2 的**額外必要條件**（而非替代位階資料日），只會讓 Level 2 更難成立，不會更容易。

---

## 5. 與現行 RegimeFact 的關係

| 方案 | 內容 | 優點 | 缺點 | 風險 |
|---|---|---|---|---|
| **A 並存（含值）** | 新增獨立證據 `ev.market.official_close`（狀態＋資料日＋新鮮度＋收盤原值），與 `ev.market.regime` 並列；regime 路徑一字不動 | 可追溯；不碰位階 Level 判定 | Level 0 禁 `support`（`validate_market_lens` :146-148）→ 數值只能留 `evidence`（內部）；要上畫面須改 Lens 不變量＋Copy Gate | 數值句易被讀成趨勢結論（Market Trend 與 Market Regime 混讀） |
| **B 並存（只放狀態／資料日／新鮮度，不含值）** | 同 A，但證據 `fact` 不含收盤值與漲跌點 | 最小；沒有 Copy 面積；符合 O-1a 窄口徑 | Level 0 下對客戶幾乎不可見（evidence 為內部用，契約 §3(8)）；價值主要是可追溯與日後 Level 2 前置 | 容易被誤讀成「Lens 因此有資料日」→ 必須在證據 `rule` 欄寫明「這是加權指數收盤日，不是位階資料日」 |
| **C 取代（以 FMTQIK `as_of` 填 `regime_as_of`）** | `regime_as_of=fact.result.as_of`，`regime_is_stale` 取 freshness | 實作最短，Lens 立刻可到 Level 2（僅位階已載入時；`market_lens.py:214-217` 位階未載入即回 Level 0，`:229-245` 的 Level 2 路徑仍要求位階已載入且 `regime_as_of` 有值、`regime_is_stale is False`） | **發明位階資料日**：位階由多條腿決定，單一指數日會高估新鮮度（SG-10 決策單 §2 備註 B）；違反「不得發明位階資料日」與 §1 Fail Loud | 高：把一份指數資料的日期當成位階的日期，且不經 SG-10 與 `I1144-WIRING-GATE` |
| **D 不採用（維持現狀）** | Lens 維持 `regime` 單一輸入、恆 Level 0 | 零風險；符合 CLAUDE.md §-1（無實際需求不動） | 不產生任何新資訊 | 無 |

**RECOMMENDATION**：若要做，**採方案 B，明確不採方案 C**；是否值得做（對客戶的可見價值僅在 Level 0 的缺口揭露與日後 Level 2 前置）本身列為 G-0 待裁示。**不得**發明「位階」資料日。

**必須保留（FACT，契約 §3／§2 與程式不變量）**
- Lens 不得由 Risk Cap 推反證：`counter` 句若引用 `EV_RISK_CAP` → raise（`market_lens.py:143-145`；契約 §3(2)）。
- `counter` 恆空（v0 `market_lens.py:244`）、`actions` 恆空（:123-124；契約 §2）。FMTQIK 不提供任何反證來源，新輸入**不構成**解除 `ev.market.counter` 缺口的理由。
- 不同投資語意不得合併成單一分數：規則模組（市場位階、指標危險度、Risk Cap、台股趨勢、國際趨勢…）不得硬合併成單一不可追溯分數，需要 aggregate 時須保存 constituent signals 與 provenance（`docs/vnext/INTERACTION_COVERAGE_MATRIX_2026-10-25.md:1713`；通則 :1250「不得合併成單一分數」）。市場頁線框把「Market Regime（市場位階）」標為「市場位階，不是台股趨勢」並與 Market Trend 分列（`PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md:316-317`）。**INFERENCE**：FMTQIK 的 TAIEX 收盤屬台股指數價格證據（接近 Market Trend），**不得**併入位階句或與位階合成同一判斷；它與既有 `RealFeedSnapshot.twii`（`get_twii_trend_view`）是否重複＝NV，且 DEC-181 後續紀錄禁止兩者算差值。

**待裁示 C-2（兩套過期口徑並存）**：若採方案 B，且 `RealFeedSnapshot.twii`（`get_twii_trend_view`）的 TWII 卡片同時存在，畫面／證據上會並存兩種過期口徑。**FACT（讀碼，單組）**：TWII 卡片的 `is_stale` 由 L1 `compute_cache_staleness`（`src/data/macro/macro_cache_reader.py:96-203`）判定、經 `src/services/market_twii_view_service.py:206-218` 原樣轉述；`twii_ohlcv` 登記為 daily（`macro_cache_reader.py:63`），`age_days`＝曆日差（`:169`），`age_days > stale_days_threshold("daily")`（`:196-197`；`shared/staleness.py:178-183`；`STALE_DAYS_DAILY=7` 曆日，`:135`）即過期，判不出年齡與未來日一律視為過期（`macro_cache_reader.py:126-135`、`:171-179`）。與方案 B 的判準 B（交易日 3、三態含 `undeterminable`）口徑不同：同一個加權指數可能 TWII 卡片判「未過期」（曆日 ≤7）而 B 判「過期」（>3 交易日），或反之（B 在 `calendar=None` 時為 `undeterminable`）。是否統一、以何者為準＝**待裁示**（INFERENCE：統一前不得兩者並列同屏）。

---

## 6. 需解的 Gate 清單

「裁決人」只引 repo／#1199 留言內明載者；找不到＝NV。

| # | Gate／守衛 | 內容與出處（逐字引用 ≤6 行） | 本草稿影響 | 裁決人（明載者） |
|---|---|---|---|---|
| G-1 | **I1144-WIRING-GATE** | `docs/BACKLOG.md:2220`：「**I1144-WIRING-GATE** \| UI2 市場頁 runtime 接線（feed／section） \| **仍未授權**；需新 Gate；前置研究完成≠接線授權」。DEC-167（`docs/DECISIONS.md:8218`）：「本裁示不是 runtime 接線授權，停在 `WIRING-GATE`（`I1144-WIRING-GATE` 仍未授權）。」DEC-231（:11556）：「接線至 UI2 另批，依原 I1144 接線 Gate 之差額由 AI2 核。」DEC-231（:11580）：「I1144-WIRING-GATE…不因本條解除」。契約 §7（:90）與 #1199 c7416880198：「I1144 Gate 本身未解除」「I1144 Gate 不解除」 | 任何把 FMTQIK 接進 feed／snapshot／畫面的切片（§7 切片 3 起）都需此 Gate | **客戶**（DEC-166 `:8198-8200` 把「UI2 runtime 接線 Gate（`WIRING-GATE`）」列在「二、仍待客戶裁示」）；DEC-231 另載「差額由 AI2 核」。AUTONOMY-V1（#1199 c7416316255）載「不自動解除既有具名…Gate」；**兩者關係（誰有權解除）＝NV** |
| G-2 | **Active Contract Copy Gate** | 契約 §3(8)（:44）：「Lens 字樣是內部字樣；任何上畫面須先過 Active Contract Copy Gate。」§7 D2：沿用既有 `⬜ 無法判定` | 本草稿 §4 的所有字樣皆引既有 L0 常數；**任何新字樣（含「加權指數官方資料日」這類標籤、`⚠ 可能已過期` 套用於本輸入的語境）＝需 Copy Gate** | G c7416889870 ③：「Copy 屬客戶保留」；AUTONOMY-V1 之後是否改由總管裁定＝NV |
| G-3 | **Lens 輸入白名單修訂** | 契約 §4（:51）現行白名單只含 `regime`／`regime_error`／`regime_as_of`／`regime_is_stale`。要加新輸入，須同步改：`tests/test_ui2_market_lens.py`（`_all_cases`、`test_lens_module_is_pure_vm_layer` :166）、`tests/test_lens_guard_market_lens_imports.py`（`BANNED_SEGMENTS_EXACT` :44，純 import 守衛，新輸入不得 import 被禁家族）、`tests/test_lens_guard_agg_zero_consumer.py`、`tests/test_ui2_real_feed.py`（`RegimeFact` 欄位集合 :322——若選擇「新增 snapshot 欄位」則另需 Real Feed mapping Gate，契約 §4 ⚖️ 列 :54 同理）、`tests/test_ui2_guards.py`（G2 允許清單 `_G2_ALLOWED_PROJECT` :118 只准 `shared`／`src.services.ui2`；G2F 白名單 :184） | 契約 §4 修訂＝本草稿的主題；§3 新鮮度採判準 A 或判準 B 亦在此裁 | 契約首段（:4）依據為產品總管 #1199 c7392188277 R-3（核准候選 v0）；**修訂白名單的裁決人＝NV** |
| G-4 | **市場頁雜湊鎖** | `tests/test_ui2_market_wired_status.py::BASE_HASHES`（:315；`test_n9…` :450）：「在 base（origin/main 2fd0773e）上以同一組 snapshot 計算的 `repr(PageVM)` 雜湊」。Lens 零 production caller 時不改任何 VM→雜湊不變；**只有**把 Lens 輸出接到 `conclusion`（M6）或 OneBrain 槽（`real_canonical.py:630-631`、`:641`）才會使 `p4_market` 雜湊變動，須重算 | 切片 5（上畫面）才觸及 | 重算基準的核准者＝**NV**（該檔 docstring 只列原始施工授權 c7167315139 等，未載重新定基準的裁決人） |
| G-5 | **v3 §03-2 ① 版面線框 Gate** | CLAUDE.md §-1.5.D v3 §03-2 ①：「任何版面佈局（Layout）、欄位增減或分頁動線異動前，必須先提『文字線框草稿（Wireframe）』供客戶拍板。」A-8：「修正錯誤 vs 改變設計」判準 | 本草稿**不改版面**。把 Lens 放進 M6 `conclusion` 或 Stage G OneBrain 槽：槽位已存在（`real_canonical.py:630-641`），改的是內容與文案而非區塊數量；**是否算版面異動＝待裁示**（INFERENCE：若不增減欄位／區塊／動線，較接近 D1 的內容問題；但判定權在 §-1.5 A-8 的兩步判準，且判為「非版面」仍須有人明確裁，不得自行宣稱） | 客戶（CLAUDE.md §-1.5.D「唯一允許向客戶展示與請示的情境 ①」）；AUTONOMY-V1 後是否由總管代裁＝NV |
| G-6 | **DEC-231 窄排程施工與首批快照** | DEC-231「決策者／狀態」列（:11520）：「自動合併機制尚未生效，待施工 PR 驗收」；「未授權／不含」（標題 :11582，引文在 :11584）：「不啟用任何排程、不開 auto-merge、不寫 production、不改 branch protection：本條是記錄；新窄排程與自動合併機制須由 B1 施工 PR 走『PR＋非作者 QA＋同 head CI＋branch protection』並合併後才生效。」 | 切片 0 的前置；若 `data_cache/official/` 仍無快照＝整條停止（§7） | 施工：DEC-231（:11556）載「由 B1（唯一資料 writer）STK-TWSE-OPENAPI-AUTO」；驗收：非作者 QA（DEC-231 :11563 條件）。排程啟用的最終核准者＝**NV** |
| G-7 | **DG-LIC／DG-PIT 對 FMTQIK 的適用範圍** | DG-LIC：DEC-231 客戶原話「我直接授權不需要官方授權，因為台灣股市的OpenAI，是給大家使用的」（c7434089683），AI2 界定範圍＝11672／11755 取得權利，「不外推」（:11552）；G c7416889870 判定①取得（OpenAPI 端點）附條件、②保存附條件、③公開呈現附條件，「無 PASS」，條件含「每端點每日 ≤1 次」「原值呈現」「不暗示機關背書」「Copy 屬客戶保留」。DG-PIT：DEC-181 後續紀錄（:11449）：「客戶原話所述的『DG-PIT單日原值用途』僅限上列單日原值用途」；DEC-231（:11563）：「PIT／新鮮度規則不變」；`twse_market_day.py:27-30`：官方發布時點未知，不輸出 PIT 聲稱 | **INFERENCE**：Lens 把 FMTQIK 當「判斷證據」的一個輸入，**超出** O-1a 的「單日原值顯示」與 G 判定③（公開呈現）的字面範圍；是否涵蓋＝**不推廣**，待裁示 | DG-LIC／DG-PIT 的原核准者＝客戶（c7352046385、c7434089683）；**擴及 Lens 證據用途的裁決人＝NV** |
| G-8 | **Stage F／D1／D3（契約 §7 已裁）** | 契約 §7（:90-97）：D1「暫不改，待位階有資料日（§5 步驟 3）再一起開」；D2「採既有 `⬜ 無法判定`」；D3「Digest A2 授權（I1144）不涵蓋 OneBrain Lens 讀 Digest market 段，另走 Stage F」。Stage F 守衛：`tests/test_decision_digest_invariants_guard.py:286`：`ALLOWED_CALLERS: frozenset = frozenset()` | **INFERENCE**：FMTQIK 的資料日**不是**「位階有資料日」，故 D1 的重啟條件**不因本輸入成立**；本草稿不讀 Digest、不涉 Stage F | 契約 §7（:90）：總管AI2 依客戶 AUTONOMY-V1（c7416316255）照原推薦裁定，紀錄 c7416880198 |
| G-9 | **保留不動（列示用）** | P3-LENS-SCOPE（持股 Lens）：「未放行（GPT 裁決明示不放行）」（`docs/DECISIONS.md:11509`，位於 DEC-230）；DEC-181 後續紀錄〔:11429 起〕「不含」列：OneBrain／Stage F caller | 本草稿全部不涉及 | NV（引用即止） |
| G-10 | **其他仍 HOLD／維持原狀的項目（列示用）** | ①**DG-COV／DG-SCOPE**：`docs/DECISIONS.md:8220`「仍待客戶裁示：`DG-COV`…`DG-SCOPE`…」；`:8265`（DEC-169，`:8256`）「仍 HOLD／待客戶裁示…本批未關閉任何 Gate」；DEC-231（`:11580`）「DG-LIC／DG-PIT／DG-COV／DG-SCOPE、I1144-WIRING-GATE、DEC-227 六項 HOLD：不因本條解除」。②**DEC-225**（`:11304`）：客戶 2026-11-24 採納 FORMAL／UNDETERMINABLE 二分，自述「NOT A CONSTRUCTION / MERGE / DEPLOY GATE」（`:11306`），Level 0～2 僅為呈現／投影層（`:11315`），第 6 點「HOLD 不變」（`:11319`）列 DG-LIC／PIT／COV／SCOPE、I1144…。**FACT：DEC-225 本身是已採納的語意登記，不是 HOLD 項**；維持原狀的是它所列的那些 HOLD。③**DEC-227**（`:11389`）：「唯讀持股母體」方案方向核准，自述 NOT A GATE（`:11391`），「不得接真持股或私人資料」（`:11395`），「六項 HOLD 不因本條解除」（`:11398`）——**六項具體指哪些＝NV**（本檔未逐項查）；DEC-232（`:11596`）於窄範圍取代其「不得接真持股」（`:11605`）。 | 本草稿全部不涉及；僅列示，避免誤讀為已解除或已授權 | DG-COV／DG-SCOPE：客戶（`:8220`「仍待客戶裁示」）；DEC-225：客戶（`:11308`）；DEC-227：總管依使用者授權（`:11394`）；其餘＝NV |

**另需同步的守衛（FACT，非 Gate）**
- `tests/test_twse_openapi_no_production_caller.py`：`MODULE_NAMES=("twse_openapi_client","twse_market_day")`（:49）、核准 caller 恆為兩檔（:48）、fact_service 的「3 名稱頂層 ImportFrom」為唯一豁免（:51）。**INFERENCE**：任何新 Lens 消費端不得出現這兩個模組名字；只能消費 `OfficialCloseFact`／`OfficialCloseFreshness`，或由新 L3 薄服務轉成 L0 契約型別。
- `tests/test_ui2_p1_human_text.py::ENGINEERING_VOCAB`（:39）：任何上畫面字樣不得含 `Gate`／`契約`／`DEC-` 等。

---

## 7. 首批快照落地後的施工切片順序（僅描述；不含程式碼）

> 每片都以「前一片的 Gate 已有裁示」為前提；任何一片被擋，後面的不啟動。

| 切片 | 內容 | 檔案範圍 | 守衛／驗收 | 所需 Gate | 改版面？ |
|---|---|---|---|---|---|
| **0（前置，本草稿不含）** | B1 窄排程產出**首批快照**並依 DEC-231 條件合併 | `data_cache/official/**`、`.github/workflows/`（B1 施工 PR） | `official_twse_cache_fact_service` 對主分支快照回 `ok`；非作者 QA＋同 head CI | G-6、G-7 | 否 |
| **停止條件** | 若 `main` 的 `data_cache/official/` 仍只有 `NOTICE.md`（或 fact 回 `missing`／`invalid`），**切片 1 起整條不啟動** | — | `ls`＋以注入 `today` 的方式跑 `get_official_close_fact`（唯讀） | — | — |
| 1（docs-only） | 把本草稿經裁示後的內容寫成 Lens 契約 §4 修訂（含方案 A／B／C 取捨、採用的新鮮度機制（判準 A 或判準 B）、休市表來源） | `docs/vnext/ONEBRAIN_TOPIC_LENS_CONTRACT_V0_*.md`（新版本檔，不覆寫既有） | 文件不含任何「生效／授權／通過」類宣稱；列出 NV | G-3、G-7（範圍）、G-2（若含字樣） | 否 |
| 2（L0 契約型別） | 純 frozen dataclass：官方大盤收盤事實的「狀態／原因／資料日／新鮮度三態」；字樣一律引 `shared/ui2_contract/text.py` | `shared/ui2_contract/`（新檔） | G2 純度（`tests/test_ui2_guards.py`）、欄位白名單測試、突變測試（拿掉缺值處理必紅） | G-1（若碰 feed 欄位）、G-3 | 否 |
| 3（L3 薄服務，非 `ui2/`） | 讀 fact＋判 freshness＋**在此取時鐘與（如裁示）休市表**，輸出切片 2 的型別；⛔ 不 import `twse_market_day`／`twse_openapi_client`（上節守衛） | `src/services/`（新檔，名稱待定） | `tests/test_twse_openapi_no_production_caller.py` 同步；零 GET 驗證（socket guard，沿用既有隔離測試作法）；missing／invalid／stale／undeterminable／future 各一例＋突變 | G-1、G-3、G-7 | 否 |
| 4（Lens 擴充，仍零 production caller） | `build_market_lens` 增加選填輸入（方案 B），其餘 Level 判定一字不動；更新 `test_ui2_market_lens.py` 與 lens 守衛 | `src/services/ui2/market_lens.py`、`tests/test_ui2_market_lens.py`、`tests/test_lens_guard_*` | G2、`test_lens_has_no_production_caller` 維持綠；`regime_as_of` 不得被新輸入填值的負控 | G-3 | 否 |
| 5（上畫面，Stage G／M6） | 把 Lens 輸出接到 `conclusion` 或 OneBrain 槽；feed 注入新事實 | `src/services/ui2/real_feed.py`、`real_canonical.py`、`tests/test_ui2_guards.py`（G2F 白名單）、`tests/test_ui2_market_wired_status.py`（`BASE_HASHES` 重算） | 市場頁雜湊重算須有核准；`ui2-browser` 守衛不得降級 | **G-1、G-2、G-4、G-5**、D1 重啟（契約 §7） | **待裁示**（見 G-5） |

**RECOMMENDATION**：切片 1–4 彼此獨立於版面；**切片 5 另行重新評估**，且依契約 §7 D1，在位階本身有資料日之前，M6 維持「暫不改」。

---

## 8. 不做清單（FACT：本草稿範圍；RECOMMENDATION：切片範圍）

- 不改位階契約（`get_macro_regime`／`RegimeFact`／`regime_arbiter`）；不為位階新增資料日欄位（SG-10 另案）。
- 不改任何門檻、公式、`DAILY_MAX_LAG_TRADING_DAYS`、`STALE_DAYS_DAILY`；不新增第三套新鮮度規則。
- 不新增外部資料來源；不納入 `MI_5MINS_HIST`（O-1b）、網站報表、Yahoo、FRED、6100（DEC-231 :11585「不涵蓋」）。
- 不新增 GET：Lens 路徑只讀本地快照；休市表若需新取數須另案裁示（§3）。
- 不碰 DEC-185 暫停的三支 workflow（`update_macro_history.yml`／`update_sector_flow.yml`／`update_macro_forward_test.yml`，DEC-231 :11556）。
- 不做持股 Lens／P3-LENS-SCOPE（`docs/DECISIONS.md:11509`，DEC-230）；不做 U1。
- 不改版面、不改 `SHOWN_FOLDS`、不改既有 `BASE_HASHES`、不新增上畫面字樣。
- 不把成交量／成交金額／成交筆數納入任何輸出；不自算漲跌幅；不以 `fetched_at` 頂替資料日。

---

## 9. NV／限制

1. 本草稿全部內容為單組撰寫，未經第二組驗證；`src/`、`shared/`、`tests/` 的行號為 2026-12-05 於 `282983fa` 量測。
2. **FMTQIK 遠端回應是否恆為預期形狀**＝NV（`twse_market_day.py` docstring :15-16）；官方是否逐欄聲明單位＝NV，實際 JSON 值型別（字串或數字）＝NV。
3. **沒有任何真實快照**可驗：倉內 `data_cache/official/` 只有 `NOTICE.md`；§4 的映射只由程式與既有測試推得，**未以真實檔案實跑**（`tests/test_official_twse_freshness.py` 等的輸入為合成資料，BACKLOG O1-1318 NV 列已載）。
4. **未實跑任何 pytest 於 Lens／雜湊鎖路徑**（本檔 docs-only）；§6 守衛清單由讀碼得出，可能漏列。
5. 交易日曆：平日國定假日無法由 L1 解析器判斷（`twse_market_day.py` docstring :29-30）；休市表取得方式、是否在 Lens 路徑啟用＝待裁示（§3）。
6. `RealFeedSnapshot.twii`（既有台股指數事實）與 FMTQIK TAIEX 是否同一口徑、能否交叉驗證＝NV；DEC-181 後續紀錄禁止兩者算差值。
7. 各 Gate「裁決人」：G-1 的客戶／AI2 分工、G-2 的 Copy 保留、G-3 白名單修訂、G-4 雜湊重算、G-6 排程最終核准、G-7 擴及 Lens 的範圍——皆**僅引到 repo／#1199 明載者**，其餘＝NV；AUTONOMY-V1（c7416316255）對各 Gate 的實際影響本草稿未判定。
8. #1199 留言 c7416889870（G）、c7416880198（總管AI2）、c7416316255（AUTONOMY-V1）、c7392188277（R-3）、c7352046385（R23.162）以 `gh api` 唯讀讀取；撰寫者未見客戶原訊息本身，逐字一致性 NV（DEC-231 同樣標示）。
9. DEC-231 的「窄排程」與倉內 `update_official_twse_cache.yml`（`workflow_dispatch`-only，#1314）的關係（取代／改寫／並存）＝NV；`docs/DECISIONS.md:11573` 稱「新窄排程的檔名與形式由施工 PR 定義，本條不預設」。
10. 本檔提到的「方案 B 在 Level 0 對客戶幾乎不可見」是 INFERENCE：依契約 §3(8)「Lens 字樣是內部字樣」與 `validate_market_lens` 對 Level 0 的限制推得，未與客戶需求核對（§-1：價值待客戶／總管判斷）。
11. 本檔經 O-1332 退件修訂後的新增敘述（`calendar=None` 行為、反例列舉，及 §5 末 TWII 卡片過期判準的讀碼）亦為單組撰寫，未經第二組驗證。
