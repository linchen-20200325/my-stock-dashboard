# 介面與規約 (Interface SPEC)

> 集中記錄 **跨模組對外可見** 的命名、對應表、語意契約。涉及 UI／API 語意契約變更時依原 Gate；文件核證或修正不等於行為變更。依 PROJECT_RULES 第10節及36.14節同步適用現行契約／ARCHITECTURE、docs/PROJECT_STATE、BACKLOG／HANDOFF；根STATE.md為歷史，不再同步。
>
> 回測類 UI（「🧪 回測找參數」Tab、ETF 組合內「② 歷史回測」）與 `etf_tab_backtest` / `tab_backtest_optimization` / `backtest_engine` 模組已全數移除，現行驗證路徑為前進式驗證（見 `PROJECT_RULES.md` 資料／驗證規則）；下文若仍提及上述名稱，僅為歷史語意規約記錄，不代表現行功能。
>
> 標記「（NV：未驗證）」＝2026-12-08 逐章對程式查證時無法驗證（無外網、無實測環境，或屬設計自述）的敘述；僅為如實記錄，不是現行規格承諾。

---

## §1 策略代號對應表（UI 顯示用）

> 來源：`ui_widgets.STRATEGY_VALUATION / STRATEGY_FINANCIAL / STRATEGY_TECHNICAL` + `_to_strategy()`。
> `strategy_box` / `strategy_conclusion` / `etf_render._strategy_conclusion` 三個 render 入口共用。
>
> ⚠️ caller **一律直接傳策略代號常數**，不傳人名字串；變數名 / dict key / log / AI prompt 內部亦不得出現人名。

| 常數 | 值 | 方法論 | icon |
|------|-----|--------|------|
| `STRATEGY_VALUATION` | `策略1` | 估值 / 存股（殖利率、357 區間、年線位階） | 💡 |
| `STRATEGY_FINANCIAL` | `策略2` | 財報體檢（現金、負債、毛利、盈餘品質） | 🏥 |
| `STRATEGY_TECHNICAL` | `策略3` | 技術 / 動能 / 資金面（VCP、均線、M1B-M2、VIX、法人） | 🎯 |

**未登記的字串** → `('策略', '👤')` fallback。這條退化路徑同時是「還有 caller 沒改乾淨」的
可見訊號（畫面會出現 👤 策略），刻意不 raise、也刻意不靜默。

**範圍邊界**：
- ✅ **改**：UI 顯示字串、變數名、函式名／參數名、docstring、註解、AI prompt
- ❌ **不改**：策略 1/2/3 的顯示形式（user 明確要求保留）、任何門檻數值

---

## §2 ETF 身分一律「未知」（DEC-194）

程式內沒有任何可靠的**正向**身分證據（無私募名單、無投信揭露旗標），故**不**由「AUM＋費用率＋NAV 三項皆缺」推斷私募；`_likely_private` 已自程式與 `session_state['etf_single_data']` 移除（舊 session 殘留的該鍵一律忽略）。

- 三項皆缺（非海外、非主動式）→ health_inspector 三列皆 🔴；AUM 列文字「目前沒有可用 ETF 規模資料，暫時無法顯示。 ETF 類型無法確認；資料未取得不代表私募。」；費用率／NAV 列走 payload `_err_expense`／`_err_nav` 既有句。
- `prem['stale_nav']` 為真且 NAV 無值 → NAV 列「淨值資料已過期，暫時無法顯示。」（`_ERR_NAV_STALE`），不說成「沒有可用淨值資料」。
- 句子單一來源 `shared/etf_missing_text.py`。
- 副作用（已揭露）：`data_coverage.py` 讀 `_err_nav`，三缺時 ETF 覆蓋燈降級（不維持綠色）。
- 費用率來源：SITCA → 元大（主動式）→ yfinance；NAV 來源：FinMind + goodinfo + TWSE（僅 NAS Proxy 環境）+ yfinance 4 源（不再使用 MoneyDJ，DEC-189）。

**health_inspector 行為**：
| 條件 | AUM | 費用率 | NAV |
|------|-----|--------|------|
| 海外 ETF（`_is_overseas`；DEC-196） | 有值 🟢；缺值 🔴＋誠實缺值句（海外身分優先，不宣稱主動式） | `na` + 海外訊息 | NAV 無可信新鮮日期 ⇒ `na` + 海外訊息；有可信、非 stale 且非未來日期的 `nav_date`／`data_date` ⇒ 🟢（未來日期 fail-closed，見 `health_inspector.py` `_nav_future`） |
| 台股主動式（DEC-196） | payload 有失敗證據（`_err_aum`／`_err_expense`／`_err_nav`）⇒ 🔴＋明示句；無證據（舊 session）⇒ ⚪ 公開資料受限 | 同左 | 同左；NAV 有值僅在有可信 `nav_date`／`data_date` 且非 stale 才綠，否則 🔴（過期句／日期不明句） |
| 一般 | 缺漏 → 紅 | 缺漏 → 紅 + payload `_err_expense`（被動式「SITCA、yfinance 均未取得可用費用率，暫時無法顯示。」） | 缺漏 → 紅 + payload `_err_nav`（「目前沒有可用淨值資料，暫時無法顯示。」；stale 時為過期句） |

---

## §3 批次分析個股 K 線 — 三態語意

> 來源：`src/ui/tabs/stock_grp_sections/section_batch_fetcher.py` 內 `_fetch_single_t3`（由 `tab_stock_grp` 呼叫）回傳 dict。

| 情境 | dict 內容 | 是否快取 4hr | UI 表現 |
|------|----------|----------|---------|
| 成功 | `{'sid','df','name','avg_div','cl','cx','capital','rev_df'}` | ✅ 快取 | 🟢 正常 |
| 空 K 線（雙源皆空） | + `'error': _err4 or '無 K 線資料...'` | ❌ 跳過快取 | 🔴 + 顯示原因 |
| Exception | `{'sid','error': str(_e4)}` | ❌ | 🔴 + 顯示原因 |
| Future timeout | `{'sid','error':'timeout'}` | ❌ | 🔴 + 顯示原因 |

下游 `health_inspector.py`（個股組合逐檔診斷段）以 `_fetch_err`（由 `section_batch_fetcher` 寫入結果列，值＝上表 `error`）綁定到診斷列 `error_msg=`，顯示「🔴 抓取失敗：<原因>」，不再是空白「🔴 未取得」。

---

## §4 TW PMI 7 源並行賽跑 — 失敗追蹤格式

> 來源：`macro_core.fetch_tw_pmi` + `PMI_SOURCE_REGISTRY`（SSOT）。全部來源失敗且無 stale 快取時回 `{'_err_pmi': str, 'value': None, 'source': 'TW_PMI:all_tiers_failed', ...}`，`_err_pmi` 為各源失敗原因以 ` | ` 串接（逾時段另記 `race-deadline Ns 未回=[…]`）；有 stale 快取時改回 `is_stale=True`＋`stale_err`（內容同 `_err_pmi`）。
> 
| 優先序 | 來源 | 失敗 token 範例 |
|------|------|-----------------|
| 1 | CIER 英文月度頁 | `CIER-EN.taiwan-manufacturing-pmi-june-2026:HTTP404` |
| 2 | data.gov.tw dataset/6100 | `dgtw.v2:無回應` / `dgtw.v1:HTTP503` / `dgtw.page:non-JSON` |
| 3 | 國發會 NDC 景氣指標 | `NDC.a/indicator/PMI:無回應` / `NDC.xxx:HTTP404` |
| 4 | CIER 首頁標題掃描 | `CIER.ww.cier.edu.tw/:無回應` |
| 5 | StockFeel 搜尋頁 | `StockFeel:無回應` |
| 6 | 鉅亨網 API | `Cnyes:無回應` |
| 7 | CIER cid=8（PMI 專欄） | `CIER-cid8.news/list?cid=8:無回應` |

**設計原則**：每段失敗都必須寫入 `errs`，避免使用者只看到部分失敗訊息誤判系統。

---

## §5 etf_dashboard 三層職責邊界

> 來源：`etf_dashboard.py` 拆分為 `etf_fetch` / `etf_calc` / `etf_render` 三層。`etf_dashboard.py`（`src/ui/etf/`）為 L4 re-export shim，經 `src.ui.etf` 套件轉發（如 `app.py`、`grape_ladder`）；新程式碼與跨層呼叫（含 L2 `etf_quality`）一律直接 import 對應子模組（`src.data.etf`／`src.compute.etf`／`src.ui.render`），不得經 shim。

**依賴方向**（葉節點 → 上層，反向禁止）：

```
etf_fetch  ←  etf_calc  ←  etf_render  ←  etf_dashboard (shim)
```

| 層 | 模組 | 可放函式類型 | 禁止 |
|---|---|---|---|
| L1 純 I/O | `etf_fetch.py` | 對外 API 抓資料（yfinance / FinMind / SITCA / goodinfo / TWSE）、本地常數表（如 `_TW_ETF_LAUNCH_PRICE`）、檔位驗證 (`_safe_float` / `_NAV_MIN/MAX`) | 任何 `st.markdown` / `plotly` / 數值計算邏輯（除驗證外） |
| L2 純算 | `etf_calc.py` | 殖利率 / 總報酬 / 折溢價 / 風險指標 / 同儕排名 / 戰情室列；可呼叫 `etf_fetch.*` 取資料後計算 | 任何 `st.plotly_chart` / `st.markdown` UI 渲染 |
| L3 UI | `etf_render.py` | Streamlit / Plotly 渲染 (`_plot_etf_chart` / `_render_bias` / `_render_weakness_table` / `render_etf_holdings` / `render_sector_heatmap`)；news / sector returns 一律經 L3 `src/services/etf_sector_service`（`get_news_for` / `get_sector_returns`）取得，不直呼 `etf_fetch`；`ui_widgets` 的策略函式（`strategy_conclusion`）一律 late import | 重新發明 `etf_calc` 已有的數值邏輯；直接呼叫外部 API（請走 `etf_fetch`） |
| L4 Shim | `etf_dashboard.py` | 純 re-export — 50 個 symbol + 3 個 tab 入口 | 新增任何邏輯（破壞 shim 純粹性）|

**判定邊界 case**：
- `_compute_etf_warroom_row` 混 fetch + calc → 放 **L2** (calc 可依賴 fetch，反向不可)
- `_safe_float` / NAV 常數 → 放 **L1** (與 NAV 解析配套，calc 層也可用)
- `_fetch_sector_returns` 本質是 I/O → 放 **L1**（L1 不得有 `st.warning`／`st.error`，空回應只 `print` log，由 caller 偵測空結果）
- `_strategy_conclusion`（舊名 `_teacher_conclusion` 為過渡 alias，尚未移除）委派 `ui_widgets.strategy_conclusion` → 放 **L3**，採 late import 解循環風險

**新增 helper 流程**：
1. 看依賴：純抓資料 → L1；只算數字 → L2；產出 Streamlit element → L3
2. 寫好 helper 後，若需經 `src.ui.etf` 套件對外，於 `etf_dashboard.py` 對應區塊（fetch／calc／render／tab 入口）的 import 清單加入該名稱
3. 新程式碼直接 import 對應子模組（`src.data.etf`／`src.compute.etf`／`src.ui.render`），不必經 shim；跨層禁止反向（尤其 L2 不得 import L4/L5）

---

## §6 跨 tab 共用純函式

> 位置：`src/ui/tabs/tab_helpers.py`（跨 tab）＋ `src/compute/macro/macro_helpers.py`（總經）＋ `src/compute/etf/etf_helpers.py`（ETF）。零 Streamlit / Plotly 依賴，任何 module 皆可 import。

### §6.1 `tab_helpers.py`（10 函式）

| 函式 | 輸入 | 輸出 |
|---|---|---|
| `parse_cash_flow_ratio(value, threshold, strict)` | str/None/NaN, float, bool | True / False / None |
| `format_condition_emoji(value)` | bool / None / 其他 | '✅' / '❌' / '⚪' |
| `safe_get(value)` | Any | value or None |
| `safe_ma(df, n)` | DataFrame (需有 close 欄), int | float |
| `final_recommendation(row, score_map)` | dict, dict | (label, color_hex) |
| `classify_stock_status_lamp(health_score, trend_label, …)` | （簽章以檔內為準） | （以檔內為準） |
| `classify_rs_zone(rs_val, …)` | （簽章以檔內為準） | （以檔內為準） |
| `compute_stop_levels(price)` | float | dict ｜ None |
| `classify_bias_zone(bias_pct)` | float | (label, color) |
| `classify_trend_4tier(price, ma20, …)` | （簽章以檔內為準） | （以檔內為準） |

### §6.2 `macro_helpers.py`（總經純函式；本節只規範紅綠燈與 registry 輔助）

> 從 `tab_macro.render_tab_macro` 抽出，獨立模組以避免 `tab_helpers.py` 引入 tab_macro 專屬邏輯污染。

| 函式 | 輸入 | 輸出 |
|---|---|---|
| `calc_traffic_light(mkt_info, jingqi_info, cl_data, li_latest, *, health_defense_threshold=None, bull_min_score=None)` | dict, dict, dict, DataFrame | dict（24 keys）or None |
| `rp_ts(df)` | DataFrame | str (YYYY-MM-DD or 'N/A') |
| `rp_entry(df, cat, freq)` | DataFrame, str, str | dict (`last_updated`/`rows`/`category`/`frequency`[/`missing`]) |
| `rp_scalar(val, cat, freq, proxy_date)` | Any, str, str, str | dict (同上) |

**決策樹**：備料後交 `shared.regime_arbiter.arbitrate_regime()`（全站唯一仲裁點）：0. 三來源全空 → `None`（由 `calc_traffic_light` 外層處理；`arbitrate_regime` 本身對 `is_loaded=False` 或健康分未知回 ⬜ UNLOADED／UNEVALUATED_BREADTH，且**先於**分支 1 判定——健康分未知時即使外資期貨防禦條件成立也不輸出 🔴）；1. 外資期貨防禦（`is_foreign_futures_defense`：評分 < 2 且外資期貨淨口為負且 |淨口| ≥ 30,000（數值＝程式現值；設計原意 NV，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`），等於歸防禦；任一輸入未取得 → 不成立，語意＝「無法確認有大空單」，既非確認沒有、也不當安全訊號）→ 🔴 `空頭防禦｜降低部位`；2. 健康分 < 35（`macro_thresholds.json` `HEALTH_DEFENSE_THRESHOLD`；數值＝程式現值，設計原意 NV，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`）→ 🔴 `空頭防禦｜降低部位`；3. 趨勢 bull 且評分 ≥ 4（`BULL_MIN_SCORE`=4，數值＝程式現值；設計原意 NV，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`）→ 🟢 `多頭市場｜積極操作`；4. 趨勢 caution／bear → 🔴 `保守防禦｜縮減部位`；5. 其他 → 🟡 `震盪整理｜謹慎觀望`；另：health 算不出（旌旗缺席／僅代理廣度／兩腿皆缺）→ ⬜ `總經未評估｜資料不足`（不歸一、不補值，DEC-074）。

**回傳 dict 24 keys**：`color / icon / label / action / sub / health / health_partial / health_unavailable_reason / defense / score / jqavg / leek / fnet / fk / fut_net / frozen_cols / fut_net_frozen / conf / missing_sources / conf_groups / regime / effective_regime / light / regime_source`。`jqavg / leek / fut_net / fnet / score / health` 缺值為 `None`（不補 0／50）；多空判斷一律讀 `effective_regime`，`regime` 只是趨勢面輸入。

**`missing_sources: list[str]`**：從 conf 計分的 5 個資料源反向列出缺失項（外加外資期貨值凍結時追加 1 條），由 `src/ui/tabs/macro/handlers.py::_render_traffic_light` 逐項顯示。對應名稱固定為：

| 來源 | 缺失條件 | 顯示字串 |
|---|---|---|
| `mkt_info` | `score 取不到數值` | `大盤趨勢評分 (market_regime)` |
| `jingqi_info` | `旌旗 avg 取不到數值（含代理廣度被 DEC-074 擋下）` | `旌旗指數 (上漲佔比的 5 日均)` |
| `_fk`（外資 key） | 外資淨額未觀測（None／預填 0） | `外資買賣超 (三大法人)` |
| `li_latest` | None 或 empty | `先行指標 (期貨/PCR/韭菜)` |
| `_cd['adl']` | None 或僅為代理估算家數 | `ADL 騰落指標` |

**擋燈 gating（2026-08-19 方案 C）**：`_render_traffic_light` 渲染前以 `conf_groups`（獨立故障域）判斷，三條件缺一即擋：`^TWII` 域活著、`三大法人／期貨籌碼` 至少一域活著、`health` 非 None；缺 `conf_groups`（舊 dict）才退回 `conf < 70`：
- 擋燈 → 黃框「⏸️ 資料不足，無法判斷市場狀態」卡片 + 擋燈原因 + 逐項列 `missing_sources`，**不渲染燈號**（early-return）
- 未擋燈 → 正常渲染主燈號；只要 `missing_sources` 非空（含 conf=80% 缺 1 項），卡片下方逐項列出缺項並註明 `health_partial`／DEC-074 說明

**`rp_ts` 時間源（DatetimeIndex 優先，其後逐欄依序判定）**：
1. `DatetimeIndex` → `df.index.max()`
2. 「季度標籤」欄（如 `'2024Q4'`）→ `_QE_MAP` 對應到該季最後一日（Q1=03-31, Q2=06-30, Q3=09-30, Q4=12-31）；無效 Q 數預設 `12-31`
3. 「年度」欄（int）→ `'YYYY-12-31'`
4. `_date | date | datetime | timestamp | 日期 | quarter | period` 欄 — `_date` 強制 `'%Y%m%d'`，其餘自動推斷
5. 全失敗或例外 → `'N/A'`

**`rp_scalar` proxy_date 設計**：由呼叫端傳入（`src/services/macro_registry_patch.py` 用 `st.session_state['cl_ts']` 解析出的 `YYYY-MM-DD`，缺則 fallback 今日），避免 module-level 取系統時間造成測試不穩定。

### §6.3 通用慣例

**呼叫慣例**：
- ✅ Module-level `from src.ui.tabs.tab_helpers import ...` / `from src.compute.macro import ...`（純函式無循環風險）
- ❌ 不要在函式內 late import，會浪費 cache

**新增 helper 條件**：
1. 純 Python（含 pandas/numpy），無 `st.*` 呼叫、無 `plotly.*` 呼叫
2. **`tab_helpers.py`**：至少 2 個 tab_*.py 模組會用到（跨檔重複）；**`macro_helpers.py`**：總經專屬純計算但需 unit test
3. 必須附對應 `tests/test_*.py` 測試（至少 normal / edge / None 三類 case）

### §6.4 `etf_helpers.py`（`src/compute/etf/etf_helpers.py`）

> ETF 專屬純函式模組，避免 `tab_helpers.py` 混入 ETF 邏輯。

| 函式 | 輸入 | 輸出 |
|---|---|---|
| `auto_role(tk)` | str / None | '核心' / '衛星' |
| `etf_premium_sanity_max(is_active)` | bool | float（主動式 `ACTIVE_ETF_PREMIUM_MAX_PCT`＝2.0；被動式 `PASSIVE_ETF_PREMIUM_MAX_PCT`＝3.0） |
| `normalize_etf_ticker(raw)` | str / None | str（正規化代號；規則以檔內為準） |
| `bare_etf_code(raw)`（re-export 自 `shared.etf_codes`） | str | str |
| `yield_valuation_zone(cur_yield, avg_yield)` | float %, float %（5y 平均；None → `'—'`） | `'🟢 強烈買進'`／`'🔴 獲利了結'`／`'🟡 適度減碼'`／`'⚪ 中性持有'`／`'—'`（委派 `shared.thresholds.classify_yield_zone`） |
| `calc_sigma_metrics(df, window=252)` | DataFrame（`Close`） | dict：`std_price`（近 window 日**價格**標準差）、`std_pct_annual`（`日報酬 std × √window × 100`）、`ma20`／`ma60`／`ma240`、`n`；樣本不足對應欄位 None |
| `classify_etf_quick_sigma(cur, ma20, std_price)` | float ×3 | `(emoji, label, action)` 或 None；σ＝`std_price`（近 252 日**價格水準**標準差，非報酬標準差）；`cur < ma20−3σ`／`−2σ`／`−1σ`（`ETF_QUICK_SIGMA_DISASTER`／`OVERSOLD`／`CHEAP`）為三段買進、`≥ ma20+2σ`（`OVERBOUGHT`）停利、`≥ +1.5σ`（`HIGH`）偏高，其餘中性 |
| `classify_etf_deep_sigma(cur, ma240, std_pct_annual)` | float ×3 | `(label, color, action)` 或 None；`z = BIAS240% / std_pct_annual`，五個區間：`z ≤ ETF_SIGMA_DEEP_BUY`(−2)／`≤ ETF_SIGMA_BUY`(−1)／`≤ ETF_SIGMA_REDUCE`(+1)／`≤ ETF_SIGMA_STOP_PROFIT`(+2)／其上 |
| `compute_etf_annual_cashflow(div_series, shares, lookback_days=365)` | Series, int, int | dict（`annual_per_share`／`estimated_income`／`n_payments`／`monthly_distribution`）或 None；回看起點取系統現在時間（非純函式，`pd.Timestamp.now()`） |
| `dividend_health_label(cur_yield, total_ret_1y, cagr_3y)` | float %, float %, float % | 無息（殖利率 None 或 ≤ 0）：3Y CAGR 缺 → `'⬜ 資料不足'`，≥ `ETF_CAGR_TARGET_PCT` → `'✅ 無息但達標'`，否則 `'🟡 無息且未達標'`；有息：1Y 報酬缺 → `'⬜ 1Y 報酬缺'`，1Y 含息報酬 < 殖利率 → `'🔴 吃本金 …pp'`，否則 `'✅ 雙贏 …pp'` |

**`_CORE_TICKERS` 白名單**（存股框架 #9，frozenset 防呆）：

| 類別 | ticker（去後綴） |
|---|---|
| 台股高股息 / 大型 | 0050, 0051, 0056, 006208, 00713, 00878, 00919, 00929, 00940, 00946 |
| 台股債券 | 00713B, 00679B, 00937B |
| 美股全市場 / 高股息 | VTI, VOO, SPY, VT, SCHD, VEA, VWO, VNQ |
| 美股債券 / REITs | BND, AGG, VNQ |

另以 `CORE_TICKER_WHITELIST` 公開別名供 `portfolio_gates.classify_portfolio_role` 使用。

**邊界處理**：
- `auto_role`：`.TW` / `.TWO` 後綴自動剝離；`None` / 空字串 → 衛星；大小寫不敏感

### §6.5 `ui_widgets.cond_badge`（HTML 徽章函式）

> 位於 `src/ui/render/ui_widgets.py`，供總經點火條件列使用（`section_mid.py`）。

| 函式 | 輸入 | 輸出 |
|---|---|---|
| `cond_badge(ok, label)` | bool/truthy, str | str (HTML span) |

**配色**：
- `ok=True` → `TRAFFIC_GREEN`（`#22c55e`，數值＝程式現值；設計原意 NV，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`；背景 `+22` alpha + 邊框 + 文字皆同色）
- `ok=False` → 灰色 `#484f58`
- 其他純真值判斷（`0` / `None` / `''` 視為 False）

**設計**：HTML 字串模板（無 Streamlit 依賴），呼叫端負責用 `st.markdown(..., unsafe_allow_html=True)` 渲染。

**測試覆蓋**：`tests/test_ui_widgets.py`（78 條）涵蓋 `cond_badge` 8、`TERM_EXPLAIN` 3、`explain_box` 5、`traffic_light` 7、`beginner_kpi` 7、`show_term_help` 5、`kpi` 6、`_to_strategy` 8、`strategy_box` 6、`strategy_conclusion` 12、`signal_box` 9、去識別化守衛 2；`strategy_label`／`breadth_kpi_title` 另見 `tests/test_strategy_code_wiring.py` 等（`breadth_kpi_title` 無專屬測試，2026-12-08 grep `tests/` 0 命中）。
> `strategy_box` / `strategy_conclusion` 為正名（舊名 `teacher_box` / `teacher_conclusion` 保留過渡 alias，測試釘住 alias 指向新函式）。`TestNoPersonNameInSource`
> 守衛：`ui_widgets.py` 原始碼與渲染輸出皆不得再出現人名。

### §6.6 `_no_ai_survival` 100-100-10（A／B／C）現況｜目標（以 `src/services/financial_health_engine.py` 為準；2026-12-10 現況核對；**同一權威位置，不另立第二份公式**）

「現況」欄＝origin/main 程式實際行為；「目標」欄＝已裁示方向或「未裁」（未裁者**不改程式**；金融行為變更須客戶／本人裁示，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`）。

A＝現金流量比率 `OCF / 流動負債 × 100`；B＝現金流量允當比率（5 年實際，或 1Q 估算 `OCF / (capex + max(inv − inv_p, 0) + div) × 100`）；C＝現金再投資比率 `(OCF − 現金股利) / (固定資產 + 長期投資) × 100`。

| 項 | 現況（等號） | 目標 |
|---|---|---|
| A | `> FH_CASHFLOW_RATIO_MIN_PCT`（嚴格大於） | 維持（未裁示變更） |
| B | `> FH_CASHFLOW_ADEQUACY_MIN_PCT`（**嚴格大於**；本人 2026-12-10 裁示，#1199 c7588905546；射程僅 B；`financial_health_engine.py:682`［5 年，比 `ratio_raw`］、`:706`［1Q 估算，比未捨入原值］）；**判定用未捨入原值**：顯示值已四捨五入至 0.1，99.995／100.004 不因顯示改判；5 年路徑 `b_item_5y.ratio_raw` 缺／非有限數時退回顯示值 `ratio` | 同現況（已實作；B 恰等於 100 → Fail） |
| C | `> FH_CASH_REINVEST_MIN_PCT`（嚴格大於） | 維持（未裁示變更） |

其餘等號（現金 25%／DSO 15／流動速動比等）**未裁、不動**（見 §13.2）。Q30 候選已由 #1677（main 70a36a92）以旗標 `FH_B_UNKNOWN_NOT_EVALUATED`（`financial_health_engine.py:479`，**預設 False＝本節「現況」欄行為不變**）落碼，僅旗標開時生效；候選本文與原因碼見 §13.2；B 分母存貨項口徑之 Q31 候選（現況＝`abs(五年存貨變動淨和)`）亦見 §13.2。`FH_CF_PERIOD_BASIS_PROVEN` 現行預設 **True**＝維持正式行為，Q17 待裁前不切換。

B 項分支（依序判定）：

| 條件（依序） | b_val | b_display | b_st（現況） | 目標／Q30 候選 |
|---|---|---|---|---|
| `b_item_5y.status == "ok"` 且 `ratio is not None` | 5y 實際值 | `"127.3%（5年實際）"` | Pass/Fail | 同現況（等號依上表 B 列） |
| `"insufficient_data"` | None | `"N/A（上市未滿5年）"` | **Fail**（顯示 N/A 但 b_st＝Fail，`:683-684`）→ 整條 100-100-10 可能被拉成 Fail | **Q30 候選**（旗標開，`_b_unknown_override` `:589`；唯一本文見 §13.2）：N/A＋原因碼（依 fetcher 結構化 `reason`：`denominator_zero`→`invalid_denominator`、`numerator_missing`→`required_field_missing`，其餘／舊快取無 `reason`→`insufficient_history`）；顯示與判定不一致＝已識別落差，改 N/A 屬金融行為變更，須本人 Gate |
| `"error"` | None | `"N/A（5年歷史資料未取得）"` | N/A | 現況同；Q30 候選（旗標開）加原因碼 `history_api_failure`，且不退 1Q |
| 旗標 `FH_CF_PERIOD_BASIS_PROVEN=False` 且有 OCF | None | `NA_CF_BASIS_UNPROVEN`（`"N/A (現金流期間口徑未證)"`） | N/A | Q17 待本人裁示 |
| `_cf_gap`（見下） | None | `NA_NO_CASHFLOW`（`"N/A (現金流量表缺漏)"`） | N/A | **Q30 候選**（唯一本文見 §13.2）：原因碼 `required_field_missing`；**OCF 例外**：OCF 讀值 0 視同缺漏（P0-B，`:641`），不分流真 0；資本支出等走 `_read` 三態者照分流 |
| 資本支出查無，或「存貨 > 0 且存貨前期查無」 | None | `NA_FIELD_ABSENT`（`"N/A (欄位缺漏)"`） | N/A | 現況同；Q30 候選原因碼 `required_field_missing`（旗標 `FH_CF_PERIOD_BASIS_PROVEN=False` 列為 `basis_unproven`；分母 ≤0 為 `invalid_denominator`） |
| **其餘（甲）**：缺 `b_item_5y` key、`b_item_5y == {}`（未預填＝原契約／legacy／單測路徑） | **1Q 估算** | `"XX.X%(1Q估)"` | Pass/Fail | 同現況（#1677 對空 dict 仍走原 1Q）。**事實**（D1 #1677 QA c7596502228、c7596522408）：`fetch_5_years_cash_flow` 5 個 return＋2 個 `_CachedFailure` 皆帶 `status`、所有例外轉 `status=error`，不會回空 dict／缺 status；唯一「嘗試後 key 缺」路徑＝舊 UI 吞例外兩處（`section_financial_health.py:82-85`、`tab_stock.py:1046-1050`，DEC-019 凍結，列為翻旗標前置 MUST-1）；其餘呼叫端（`fin_trend_score`／`fin_health_diff`／`page_inspect`／`dividend_station_service`）從未嘗試 5 年＝原契約 1Q 合法；`stock_grp_service.py:69-71` 純透傳 |
| **其餘（乙）**：`status=="ok"` 但 `ratio is None`、**未知 status**（例 `"pending"`）、有 ratio 但無 status | **1Q 估算** | `"XX.X%(1Q估)"` | Pass/Fail | **Q30 候選**（旗標開）：已嘗試 5 年路徑但失敗→N/A，不得落 1Q；原因碼 `ok_no_valid_ratio`（ok 但 ratio 無效）／`status_unrecognized`（狀態無法辨識）；`ok` 且舊快取無 `ratio_raw`、顯示值 100.0 → `precision_insufficient`（見 §13.2） |

`_cf_gap` 現況（`:641`）：`_cf_gap = ocf_state != FIELD_VALUE`——`_read()`（`:432-454`）已把「欄位在且值真為 0」（`FIELD_ZERO`）與「查無／None／NaN」（`FIELD_ABSENT`）分開，但 `:641` **把兩者併為缺漏**——這是 2026-09-09 P0-B 既有規則（OCF 讀值 0 視同缺漏；#1677 未引入），OCF 真 0 與 OCF 查無走同一缺漏分支（**不是**「已證真 0 才缺」，也不是「僅查無才缺」）；同檔其他欄位（資本支出、固定資產、存貨前期）則是分開處理，兩處語意混用。分母 `capex + inv_inc + div ≤ 0` → display `"N/A"`、status N/A。

實測（合成資料，A／C 恆 Pass；`tests/test_fh_spec_branch_facts.py` 釘住）：

| 輸入 | `Cash_Flow_Adequacy` | 整條 `Status` |
|---|---|---|
| 無 `b_item_5y` key／`{}`／ok 無 ratio／未知 status／有 ratio 無 status | `"315.8%(1Q估)"`（單季估算） | Pass |
| `insufficient_data` | `"N/A（上市未滿5年）"` | **Fail** |
| `error` | `"N/A（5年歷史資料未取得）"` | Pass（N/A 項不計入失敗） |
| `ok`＋ratio 150.0 | `"150.0%（5年實際）"` | Pass |
| OCF 真 0／OCF 查無／OCF None | `"N/A (現金流量表缺漏)"` | N/A |
| 資本支出查無 | `"N/A (欄位缺漏)"` | Pass（B 為 N/A、A／C Pass） |
| 資本支出真 0 | `"1500.0%(1Q估)"` | Pass |

整條 100-100-10 的 `rule_st`：A、B、C 三項全 N/A，或旗標=False 導致口徑未證 → `N/A`（不判 Pass）；否則 A、B、C 皆為 Pass 或 N/A 才 Pass，任一 Fail → Fail。
旗標=False 時 A、C 與 B 的單季估算一律 N/A（B 的 5 年實際保留顯示於 Cash_Flow_Adequacy 供參考、不計入 Pass/Fail）；存活能力模組不可判時輸出 Data_Gap，`no_ai_overall_verdict` 整體 N/A（Q15(b)／Q17；正式切換仍待本人裁示）。

### §6.7 Sharpe 比率現況｜目標（三處並存；同一權威位置：現況＝程式實際，目標＝已裁方向，未裁者不改程式）

| 位置 | 公式 | 期間／年化 | rf | 缺值處理 | 消費端 |
|---|---|---|---|---|---|
| `src/compute/etf/dividend_station.py::sharpe_weekly` | `(週均報酬 − rf/100/52) / 週報酬標準差(ddof=1) × √52` | 週報酬；週數 < `MA_QUARTER_WEEKS`(13)＋1 或波動≈0 或非有限 → `None` | `rf_pct` 年化 %，呼叫端注入；缺省 0.0 | `None`（health_b → ⚪） | **現行**：`dividend_station_service` 戰情站 → `health_b`（< `SHARPE_NEG_THRESHOLD`＝0 → 🔴）→ 汰弱／換出建議與 Digest |
| `src/compute/etf/etf_calc.py::calc_sharpe` | `(ann_ret − rf) / ann_vol`；`ann_ret = 日報酬均值 × 252 × 100`、`ann_vol = 日報酬 std × √252 × 100`，四捨五入 2 位 | 日報酬；`TRADING_DAYS_PER_YEAR=252` | `_RF_PCT`（`set_risk_free_rate_pct` 注入，接受 [0, 25)；未注入＝`ETF_SHARPE_RF_FALLBACK_PCT`＝5.33） | 樣本 < 20、`ann_vol <= 0` 或例外 → **回 0.0**（非 None） | 僅 `etf_scoring_helpers.py:104`（`_r['sharpe']`）與 `etf_dashboard.py` 舊 UI（已停用，DEC-246） |
| `src/compute/scoring/scoring_engine.py`（動能子項） | `ret20 / (σ20 × √20 + 1e-10)`；`ret20 = 收盤[-1]/收盤[-20] − 1`；σ20＝20 日日報酬 std | 20 日期間值，**非年化**（年化須 ×√(252/20)）；`MOM_SHARPE_GOOD` 門檻對此值校準 | **無（等同 rf=0）** | 資料 < 20 根：`ret20=0`、`σ20=0.01` → 子分 0（非 None） | 個股評分 |

另：ETF 效率前緣（`etf_calc.py::compute_efficient_frontier`）以 rf=0 計 Sharpe（僅相對比較）。
rf 現況｜目標：

| | 現況 | 目標 |
|---|---|---|
| 5.33 | 2024 年 FEDFUNDS 水準的失敗 fallback（`shared/signal_thresholds.py::ETF_SHARPE_RF_FALLBACK_PCT`），**非合法固定基準**、不是已核准的基準 | 不得當固定基準 |
| live 路徑 | `dividend_station_service.py:884-891` 先 `ensure_etf_rf_injected()`（`etf_scoring_service.py:16-41`，吞例外回 None）再取 `get_risk_free_rate_pct()`：注入失敗 → 沿用未注入的 5.33；**僅取 rf 的呼叫本身拋例外才退 0.0**（兩個不同 fallback；0.0 同樣**非合法基準**） | 依下一列 |
| 幣別 | FEDFUNDS 為美元利率、報酬為台幣，**幣別不一致** | Q27(ii)／②方向已裁（#1199 c7585434902 及既有答案）：**未證同幣別 rf 不評 B（health_b）、不依 B 作正向加碼／換入**；#1659 候選施工，正式切換待本人 |

三個口徑的數值不可互比。

---

## §7 文件治理連動

任何本檔規約變更必須同步：
- 五檔 SSOT 中對應者（`docs/HANDOFF.md`／`docs/BACKLOG.md`／`docs/DECISIONS.md`／`docs/PROJECT_STATE.md`）— 依 `PROJECT_RULES.md` 第 10 節與第 36.3 節
- `ARCHITECTURE.md` — 對應模組章節
- `SPEC.md`（本檔） — 直接更新對應表 / 啟發式

依據：`PROJECT_RULES.md` 第 10 節「PR 規範與 merge 後同步」。（根層 `STATE.md` 為歷史檔，不再作為同步目標。）

---

## §8 持股組合雲端儲存 — 本人 OAuth 契約

對應模組：`src/data/portfolio/gsheet_portfolio.py` / `src/data/portfolio/oauth_state.py` / `infra/oauth.py` / `shared/sheet_id.py`（Sheet ID 單一 parser）；UI：`app.py` sidebar Google 帳號區 + `src/ui/tabs/portfolio_binder.py`（貼 ID／Drive 挑選）+ `src/ui/tabs/portfolio_manager.py`。

### §8.1 認證模式（SEC-3，DEC-062 Q3＝A）

`gsheet_portfolio.is_configured()` ＝ `_oauth_active()`；`_build_client()` 只建本人 OAuth client，未登入 / client 建不起來 → `LoginRequiredError`（`RuntimeError` 子類，訊息「請先登入 Google 才能讀取持股」），**所有**讀／寫／Drive 函式 fail closed。

| 模式 | 觸發條件 | Sheet ID 來源 | 適用場景 |
|------|---------|--------------|---------|
| **OAuth** | `is_oauth_configured()` + `session_state['gsheet_tokens']` 存在 + 有 Sheet ID | ETF／legacy：`session_state['portfolio_sheet_id']`（缺則 secrets `portfolio_sheet_id` 預設）；個股組合：`session_state['stock_portfolio_sheet_id']`（無 secrets fallback）；兩格由 `oauth_state.apply_sheet_binding` 同寫 | 使用者自帶 Sheet，無須管理員設定 SA secrets |

不得以 service account 代替使用者登入（匿名訪客會以 SA 身分讀到 SA 有權限的任何 Sheet，含 `?sheet=` 任意 ID）。`st.secrets['portfolio_sheet_id']` 仍可當預設 Sheet ID（非憑證）；SA 只留給排程（`gsheet_sa_reader`，讀 `os.environ`）。OAuth callback 只認 server 端一次性 nonce ＋ 同一瀏覽器（`oauth_nonce_store`，SEC-2），見 `docs/OAUTH_SETUP.md`。

### §8.2 OAuth Client 配置來源優先序

`oauth_state._resolve_oauth_cfg()`：

1. `st.secrets['google_oauth']`（部署層）— 三欄齊備：`client_id` / `client_secret` / `redirect_uri`
2. `st.session_state['custom_oauth_cfg']`（保留的 session 層覆寫；production 無寫入 UI）— 同三欄

兩者皆缺 → `is_oauth_configured()` 回 `False`，sidebar 不顯示登入鈕（現行無 in-app OAuth Client 設定 wizard；`custom_oauth_cfg` 僅保留讀取路徑）。

### §8.3 Sheet ID 解析

全 repo 唯一 parser＝`shared/sheet_id.parse_sheet_input(raw)`：貼整段編輯網址（`…/spreadsheets/d/<ID>/edit`）自動抽 ID、直接貼 ID 則消毒後使用（只放行 `[A-Za-z0-9_-]{1,120}`）；「發布到網路」連結（`/spreadsheets/d/e/…`）與無法辨識的輸入一律回錯誤、不寫入。綁定唯一寫入契約＝`oauth_state.apply_sheet_binding(raw)`：兩格 session（`portfolio_sheet_id`／`stock_portfolio_sheet_id`）與網址 `?sheet=` 同值寫入。

### §8.4 Token 生命週期

`infra.oauth.ensure_fresh_tokens(tokens, client_id, client_secret)` 在過期前 **60 秒** 自動 refresh；`_get_oauth_client()` 每次呼叫都跑一次 refresh 並回寫 `session_state['gsheet_tokens']`。因此 `_ws()` **不可** 用 `st.cache_resource` 包裝（token 換新後舊 client 會失效）。token 過期且無 refresh_token 時，`_build_client` 清除 session 登入並丟 `LoginRequiredError(LOGIN_EXPIRED_MSG)`，不自動轉跳 Google。

### §8.5 OAuth Callback 入點

`app.py` module body 在 `st.set_page_config` 之後、sidebar 渲染之前呼叫一次：

```python
from src.data.portfolio.oauth_state import handle_oauth_callback as _oauth_cb
from src.data.portfolio.oauth_state import maybe_silent_reauth as _oauth_silent
from src.data.portfolio.oauth_state import sync_silent_marker as _oauth_sync
_oauth_cb()
_oauth_silent()   # 重新整理後靜默恢復登入（1.0-B2）
_oauth_sync()
```

收到 `?code=...` 且 `gsheet_tokens` 尚未存在 → 先以 server 端一次性 nonce（綁同一瀏覽器，`oauth_nonce_store`，SEC-2）驗證 → 通過才換 token → 清 URL params → `st.rerun()`；驗證失敗不 rerun、顯示中文錯誤。`app.py` 外層例外一律吞掉並 `print`，避免阻擋主畫面渲染。

### §8.6 純函式 API 不變式

核心 5 個 API（`is_configured` / `list_portfolios` / `load_portfolio` / `save_portfolio` / `delete_portfolio`）簽章與語意穩定；未登入一律 fail closed（`LoginRequiredError`），不再有 SA 退路。`tests/test_gsheet_portfolio.py` 以 patch `_ws`（只開不建 worksheet）隔離 Google 連線，未碰 `_build_client` 內部分支。

---

## §9 判斷單一真相 ＋ 集保籌碼整合 ＋ 資料源備援 ＋ 故事化白話層

### §9.1 總經「今日行動建議」單一真相
總經 tab 原有 4 個獨立判斷引擎易互相矛盾，現以**紅綠燈為單一真相**：

| 元件 | 多空結論來源 | 建議持股來源 |
|---|---|---|
| ① 紅綠燈 / ② 戰情概覽 | `calc_traffic_light` → `effective_regime`（`_tl_eff_reg`） | `allocation_service.get_allocation()`（建議持股 SSOT） |
| ③ 今日唯一行動建議 | **`_wr_reg`（=紅綠燈 `effective_regime`，缺值為 `unknown`）** | **`get_allocation().range_text`** |
| ⑩ AI 總裁決 | `macro_state.json` 快照（市場體制／系統風險） | `get_allocation()`（不讀快照 `exposure_limit_pct`） |

- v4（`evaluate_market_status_v4_final`，僅 price vs ma240 + 期貨）降為「📐 年線位階參考」補充小字，不再主導 ③ 的結論/色彩/持股。
- ⑩ 快照 regime 與即時 `_tl_eff_reg` 不一致時 → `st.warning` 提醒重按「執行 AI 裁決」。
- ⑩ 的快照現況補記（AUD-C23，依碼）：Legacy New UI 的系統風險上限快照是 `risk_cap_state.json`（`shared/risk_cap_policy.py::RISK_CAP_STATE_FILE`），由 `src/services/risk_cap_apply.py::compute_and_lock_risk_cap` 先寫本檔、再寫同內容的 `macro_state.json`；快照除 `exposure_limit_pct` 外，蓋章欄為 `risk_cap_ruleset_version`（現行 `risk_cap.v2`）與 `required_core_ok: True`（Required Core `REQUIRED_CORE_INPUTS` 5 鍵全可評估才寫）。Legacy New UI（`src/ui/views`）讀端 `get_macro_state(require_valid_risk_cap=True)`（UI2 `real_feed` 亦以 `get_macro_regime(strict=True, require_valid_risk_cap=True)` 讀，但 UI2 Risk Cap 欄恆為 undeterminable、不收該值，見 `real_canonical._risk_cap_row`）只認兩蓋章欄皆符、且未過 7 天（`MACRO_VERDICT_MAX_AGE_DAYS`）的 `risk_cap_state.json`，否則 `exposure_limit_pct=None`。舊 UI 寫的 `macro_state.json` 不帶蓋章欄。現況總表見 `ARCHITECTURE.md` §0.6。

### §9.2 集保籌碼大戶雷達介面
`chip_radar.render_chip_radar(ticker: str = '') -> str`：
- 移除自有 `text_input` / 按鈕 / `_chip_radar_active`；改由呼叫端傳入個股主代碼 `sid2`。
- 回傳籌碼摘要字串（`集保籌碼：集保大戶持股比例=X%（近5期↑增／↓減／持平 ±Δ%） | 散戶人數=N`；無資料回 `''`）。
- 位置：`src/ui/tabs/tab_stock.py` 內、置於「🤖 AI 首席顧問總結」**上方**；摘要注入 AI 首席顧問總結 prompt 的「大戶、法人在買還是在賣（籌碼）」節（與三大法人、近20日籌碼集中度並列）。

### §9.3 FinMind SDK 缺失備援
`src/data/core/data_loader.py`：FinMind `DataLoader` import 失敗時 `self.dl = None`。個股價格改走 `_fetch_finmind_price_raw()`（v4 HTTP `TaiwanStockPrice`，回傳與 `taiwan_stock_daily` 相同原生欄位），不再 `NoneType` 崩潰。其餘 `dl.*` 呼叫皆已 try/except 或有 raw fallback，優雅降級為 N/A。

### §9.4 故事化白話層原則
- 純疊加 `st.expander` / `st.caption` 白話導讀；舊原文宣稱「零更動計算邏輯」，歷史 PR 範圍未逐一驗證（NV：未驗證）。
- **不重複既有白話**（總經 `beginner_kpi`/`strategy_conclusion`、個股白話問句標題等已白話處不再加）。
- 慣例：避免巢狀 expander（程式註解對可否巢狀有矛盾，NV）→ 白話 expander 置於既有 expander 之外（個股財報名詞快查在財報體檢 expander 外，`tab_stock.py`）。
- 各重點 tab（總經／個股／組合／智慧選股／ETF）各自已有 AI，不另加通用模組（個股只保留一個 AI 總結）。

### §9.5 個股 AI 總結納入近期新聞
`src/data/news/news_fetcher.fetch_stock_news(stock_id, stock_name, n, recency, _diag)`：每則含link；已取得候選依published_parsed排序，缺有效發布時間不可判定新鮮度；recency保留，免費RSS不保證完整期間、全來源或全池最新；正式證據依R7 §3/6/10及既有權利/PIT Gate。事實：`fetch_macro_news` 每源≤3、標題全字串去重、系統性命中前置、不依時間排序，回 n（預設 5）則；`fetch_stock_news` 無去重、先收滿 n 再排序，非全池最新 n。
- `tab_stock`「🤖 AI 首席顧問總結」：最多 25 則（上限，非保證）新聞；可摺疊「📰 近期相關新聞（N 則 · Google News RSS · 近期為主）」清單（日期＋可點標題＋來源；存 `session_state[_ai_sum_key+'_news']`，隨快取報告一併顯示）。
- Prompt 走共用 `ai_structured_summary.build_structured_summary_prompt`：新聞置於「最近相關新聞 / 時事」段，要求只挑與標的真正有關的 1–3 件白話說明好壞；無新聞則如實說沒抓到。
- **限制**：免費 Google News RSS 偏近期，無法保證涵蓋完整半年，介面已誠實標示「近期為主」。
- **新聞抓取串接**：NAS中繼站(`nas_relay_fetch`)→Squid proxy(請求 header 帶 `CONSENT=YES+cb; SOCS=CAI` cookie)→直連（前兩路徑皆無可解析 item 才試）；`fetch_stock_news` 逐 feed 先收滿 n 則再依 `published_parsed` 轉的 `_ts`（缺值＝0）排序後取前 n；診斷面板逐路徑記 HTTP/則數。個股 + ETF 新聞共用此模式。實際連線效果＝NV（未驗）。

### §9.6 個股 AI 總結補餵已算章節
AI 總結 prompt 補餵 `tab_stock` 已實算的章節（全程 try/except 防呆，未算到顯示「未計算」不崩）：
- 【關鍵價位｜支撐壓力與停利停損】：近20日壓力/支撐(`_hi20_p`/`_lo20_p`)、停利1/2(`_tp1_p`/`_tp2_p`，百分比取 `STOP_PROFIT_T*_PCT` SSOT)、停損(`_sl_p`)、固定方案盈虧比（`FIXED_PLAN_RR_T1/T2`，與個股無關）與實際盈虧比(`_rr2`，無紅K低點錨點則「未評估」)、型態買點/絕對停損(`_entry_half`/`_abs_sl`)。
- 【近20日籌碼集中度】：`_xsec["con20"]` 等（注入籌碼段）。
- 【基本面先行指標 D2】：`_xsec["li_green"]/["li_yellow"]/["li_red"]` + 明細。
- **另補兩章節（`locals().get()` 防呆）**：**RS 相對強度**（`_rs_val`，注入技術指標段）、**龍頭擴產檢測**（合約負債/股本比、資本支出/股本比 + 龍頭多方門檻判定，注入財務基本面段）。
- 價位一律取系統實算值（以結構化章節餵入），prompt 由共用 `build_structured_summary_prompt` 組裝（`src/` 內已無「嚴禁虛構價位」逐字指令，2026-12-08 grep 0 命中）。

### §9.7 個股新聞改走 NAS FastAPI 中繼站
雲端機房 IP 直連 Google News RSS 易被 403／限流；Squid proxy CONNECT 對 Google 亦可能受阻 → 新聞長期抓不到（NV：未驗證，現無現行實測證據）。
- `src/data/proxy/proxy_helper.nas_relay_fetch(url)`：呼叫 `src/data/proxy/nas_server.py` 的 `/proxy?url=...` 中繼端點（家用台灣 IP server-side 代抓、原樣回傳 body；伺服端拒絕私有／loopback／metadata 目標），帶 `X-API-Key`。
- `news_fetcher.fetch_stock_news` 抓取串接：**NAS 中繼站 → Squid proxy → 直連**；查詢字串 `urllib.parse.quote` 編碼；`_diag` 逐路徑記錄 HTTP/則數供 UI 顯示。
- 總經新聞路徑（`fetch_macro_news`）與個股不同：逐源以 `proxy_helper.fetch_url`（Squid proxy→降級直連，該函式內另有中繼備援，細節以 `proxy_helper.py` 為準）取 RSS，無 entries 才 `feedparser.parse(url)` 直連；不直接呼叫 `nas_relay_fetch`（以現碼為準；實際連線 NV）。
- **需設定**：Secrets `NAS_BASE_URL`（如 `http://xxx.synology.me:8765`）+ `NAS_API_KEY`，且 `src/data/proxy/nas_server.py` 運行、該埠對 Streamlit Cloud 可達。未設定則自動跳過、回退 Squid/直連。

### §9.8 故事化白話覆蓋
任務二補完低密度 tab 的「💡 這項數據代表什麼？」`st.expander`（純疊加、非巢狀；舊原文宣稱「零更動計算」，歷史 PR 範圍未逐一驗證，NV：未驗證）：
- **ETF 單一**：內扣費用率 / Beta / AUM（`etf_tab_single.py`）。（ETF 回測分頁已移除，不再列。）
- **智慧選股**：「💡 三階段濾網在篩什麼？」（基本面9→籌碼技術6→AI，`tab_stock_picker.py`）。（高息網：現行 `src/ui/tabs/yield_screener.py` 無白話 expander，2026-12-08 grep 0 命中。）
- 總經 / 個股 / 個股組合 / 教學原已具備；葡萄串領息法（`grape_ladder.py`）與 ETF 組合配置（核心/衛星·再平衡·Overlap，`etf_tab_portfolio.py`）亦有 💡 說明。（產業熱力圖：`etf_render.py` 有「💡 怎麼用產業熱力圖？」expander。）

### §9.9 每 tab AI 補餵該頁全章節
稽核 4 個 tab AI 後，補齊「頁面有算但 AI 沒餵」的章節（皆 defensive 取值）：
- **個股組合 AI**：每檔五維分數（`score_single_stock` 實際回傳的維度；NV：RS 維度未逐一驗證）、SQ品質分/FGMS、財報體檢(DNA/現金水位/OCF/負債比/雷達) + 系統風控警示段（`stock_grp_sections/section_ai_portfolio.py`）。
- **智慧選股 Stage3 AI**：餵滿 Stage1 全項 + Stage2 全項，分母取 `len(PICKER_S1_CONDITIONS)`／`len(PICKER_S2_CONDITIONS)`（目前 9／6）。
- **總經 AI 裁決**：`_v_macro_ctx` 補 NDC 景氣對策信號 / 台灣 PMI / 台灣出口 YoY / 美核心 CPI（均帶 as_of 與過期標記）；美股科技動能(SOX/NVDA) 尚未接線（`section_news_ai.py` 註解明載待接線），不得宣稱已餵入。
- **ETF AI**：跨檔持久化 `session_state['etf_overlap_summary']`（持股重疊=重複押注）+ `['etf_weakness_summary']`（主動 ETF 換股訊號），注入 Input Data。

## §10 三維出場訊號（`src/compute/scoring/exit_signals.py`）

純邏輯模組（不抓資料、不畫 UI；個股 tab、個股組合 tab 與 `watchlist_triggers` 推播共用）。三個維度任一成立記 1 分，總分決定等級。

### §10.1 維度定義
| 維度 | 成立條件 | 資料來源 |
|---|---|---|
| ① 利空新聞 | LLM 判 `label=='利空'` 且 `confidence>=50` | Gemini 情緒判讀（呼叫端傳入 `gemini_call`）|
| ② 技術轉空 | 含**強訊號**（空頭排列 股<月<季線／週MACD翻負：日K每5根合成週K、標準12/26/9、需≥35週）或 **≥2 條警示**（跌破季線/年線/5MA、月線正乖離>15%、KD高檔死叉 K>80，`KD_OVERBOUGHT_LEVEL`，數值＝程式現值；設計原意 NV，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`）| OHLC DataFrame（+ 呼叫端算好的 KD）|
| ③ 籌碼倒貨 | `analyze_20d_chips_from_df()` 之 `signal` 含「大戶倒貨」（🔴）| 近 20 日法人/量（複用 K 線 df）|

### §10.2 分級（命中維度數）
`3 → 🔴 強烈出場` / `2 → 🟠 建議減碼` / `1 → 🟡 留意觀察` / `0 → 🟢 訊號清淡`

### §10.3 公開 API（不變式）
- `compute_tech_bearish(df, k=None, d=None) -> {'bearish':bool,'reasons':[str],'hits':int,'strong':bool}`
- `judge_news_sentiment(_gemini_call, name, headlines) -> {'label':'利空|中性|利多','confidence':0-100,'reason':str,'ok':bool}`；Gemini 失效或無新聞一律回**中性**（不阻斷流程）。
- `judge_news_sentiment_cached(_gemini_call, sid, name, headlines)`：以 `st.cache_data(ttl=6h)` 包裝，key=`(sid, name, 標題 tuple)`，`_gemini_call` 以底線前綴排除於 hash 外；無 streamlit 環境（單元測試）自動退回未快取版。
- `parse_news_sentiment(raw)`：去 ```json 圍欄 + 抓首個 `{...}`（本檔自帶正則）；非法 label 正規化為「中性」、confidence clamp 0-100。
- `evaluate_exit_signals(tech, chip_signal, news, news_conf_threshold=50) -> {'score','icon','label','color','dims':[(名稱,命中,說明)],'hit_names','headline'}`；`news=None` 代表「未掃描」（最高僅能達 2 分）。
  - **缺值現況（只記現況）**：`compute_tech_bearish` 在資料 < 20 根、無 `close` 欄或例外時回 `bearish=False`、`reasons=[]`（僅例外分支寫 stderr；資料 < 20 根與無 `close` 欄為靜默回傳）；`tech=None`、`chip_signal=''`、AI 失效（`judge_news_sentiment` 回「中性、ok=False」）都不產生「未評估」標示，三維皆未命中時 headline 為「🟢 訊號清淡（三維未轉空）」。現行 consumer：舊 UI（個股／個股組合 tab，DEC-246 已停用）與 `src/compute/notify/watchlist_triggers.py`（推播；觸發＝`TRIGGER_MA_CROSS`（均線跌破穿越）、`TRIGGER_TECH_BEARISH`（技術面轉空）、`TRIGGER_EXIT_SIGNALS`（score ≥ `EXIT_SIGNAL_ACTIONABLE_SCORE`＝2），缺資料不觸發；`scan_ticker` 預設 `min_bars=21`，K 線 < 21 根或缺 `close` 欄於呼叫 `compute_tech_bearish` 前即 skipped（`watchlist_triggers.py:236-245`），故預設路徑資料不足不會進入 `evaluated_dims`；其 `evaluated_dims` 以 `tech is not None and not tech_failed` 計：`compute_tech_bearish` 恆回 dict，但函式內例外時回 `failed=True`（本批加法式）→ 該維度**不計入** `evaluated_dims`（無已評維度則 `exit_score=None`）；呼叫端調低 `min_bars` 造成的資料不足（`evaluable` 子規則為 False）仍計為已評估、僅經 `tech_unevaluated`／`fully_evaluated` 揭露，訊息層尚無對應文案〔Copy Gate〕）。缺值改標「資料不足」屬金融行為變更，未裁示。

    **現況｜目標（§10.3 缺值）**：｜現況｜`compute_tech_bearish` 對資料不足回 `bearish=False`，與「真無轉空」同值；`tech` 恆回 dict 故 `tech is not None` 恆成立；0 命中時 headline 顯示「🟢 訊號清淡」。已識別現況缺陷（GPT 2026-12-10 14:11Z 判定）：**真無轉空 ≠ 無可評證據；未評不得標安全**；獨立有效風險保留。｜目標｜未裁（缺值改標屬金融行為變更）；**不因舊 UI（DEC-246）停用而結案**——義務保留，掛 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`。｜Live 呼叫端實測（B1，origin/main d4655da5，合成 K 線、零網路）｜`watchlist_triggers.evaluate_ticker`：n=21/30/59 根 → `evaluated_dims=1`、無觸發、`exit_score=0`；n=70/239/245 → `tech_bearish`、dims=1；令 `exit_signals._ma` 丟例外 → 本批前仍 `evaluated=True`、dims=1、無觸發；**本批後 `failed=True`、dims=0、`exit_score=None`**（stderr 仍一行 log）。碼證：①`evaluated_dims` 計「該維度函式有回傳 dict」而非「資料足夠評估」；`compute_tech_bearish`（`exit_signals.py` L114–171）資料不足時 `_ma` 回 None 使對應規則靜默略過、週 MACD 不足 35 週回 False、`len<20` 回預設 out——21–59 根時 MA60／MA240／週 MACD 三規則全未評，結果與「評完無空訊」同形；②函式內部 try/except 吞例外回 partial out（`bearish=False`），外層 except 不觸發＝內部失敗呈現為「已評、無觸發」；③`scripts/push_watchlist_signals.py:172` 從未傳 `chip_signal`／`news`，故「三維出場」實為單維（技術），dims 最多 1；`format_watchlist_alert` 僅在已觸發且 `exit_score` 非 None 且 dims<3 時印「只評估了 n/3 維」，未觸發標的與 `format_quiet_health_check`（「目前無觸發」＋n_evaluated）不揭露維度／子規則缺口；④K 線抓不到／缺 close／<21 根 → `skipped_reason`＋「未評估（不代表沒事）」清單、全部 skipped → 診斷訊息（不推「今日無觸發」）＝合規路徑。｜本批已實作的加法式揭露（不改觸發規則、不改訊息文案）｜`compute_tech_bearish` 另回 `evaluable{ma5,ma20,ma60,ma240,weekly_macd}`（子規則資料量是否足夠；False＝未評估）與 `failed`（內部例外被吞）；`TickerVerdict` 新增 `tech_unevaluated`／`tech_failed`／`fully_evaluated`（False 時「無觸發」不得標安全）；內部失敗不再計入 `evaluated_dims`（無已評維度時 `exit_score=None`，不當 0 分）；src 內 `exit_score` 讀取點僅 `watchlist_message.py` 的 `is not None` 防呆。獨立有效風險（均線跌破）在技術面失敗時保留。｜仍未裁（Copy Gate／本人 Gate）｜訊息層對「部分子規則未評」「未觸發標的」的揭露文案；`push_watchlist_signals.py` 不傳 `chip_signal`／`news`（三維實為單維）的處置。
- `compute_macd(series, *, fast=12, slow=26, signal=9, adjust=False)`：MACD 三線 SSOT kernel，回 `(dif, dea, hist)`；`weekly_macd_hist(close) -> list ｜ None`：日K→週K→標準週 MACD 柱，樣本 <35 週回 None；`build_news_prompt(name, headlines)`。

### §10.4 兩 tab 接線
- **個股 tab**（`src/ui/tabs/stock_sections/section_when_buy_sell.py`）：進出場訊號三欄**上方**插入「🚨 出場點綜合提示」banner（NV：「三欄上方」位置未驗證）（舊各策略 `_exit`/`_entry` 訊號完整保留為詳細層）；新聞自動判讀（近 3 個月、8 則標題，以 session_state 暫存避免每次 rerun 重打 RSS；`judge_news_sentiment_cached` 6h 快取）。
- **個股組合 tab**（`src/ui/tabs/stock_grp_sections/`）：批次迴圈（`section_batch_fetcher.py`）每檔算 ②③ 兩維存入 `_ex_tech`/`_ex_chip_sig`（隨 `t3_data` 快取）；④汰弱留強表新增「出場」欄（`🔴3/3` 格式）。① 利空新聞 LLM 第三維由「🤖 AI 掃利空」鈕**按需觸發**（避免每次開組合對每檔打 Gemini 耗額度），結果存 `session_state['_grp_news_sent']`。

---

## §11 總經五桶 × 危險門檻一覽（`shared/macro_buckets.py` SSOT）

> 「總經」頂部五桶總結 bar、指標圖表上的黃/紅標準線、本表三者**同源** —
> 全部讀 `shared/macro_buckets.py::BUCKET_DANGER_SPECS`，改門檻只改一處。
> 目的：一眼看出**哪個指標正逼近危險線**。
>
> **Fund 式分組卡片網格（第 4 個同源 surface）**：`bucket_indicator_cards_html`
> 把某桶 `details` 渲染成卡片網格，每張卡 = **小圖**（`DangerSpec.emoji`）+ 名稱 +
> 燈號值 + **SPEC 註解**（`DangerSpec.note`，即本表「綠/黃/紅」語意）。先套用 🌳 長期桶
> 當模板（`render_macro_bucket_summary_bar('long', with_cards=True)`，呼叫點 `src/ui/tabs/macro/section_long.py`）；
> 其餘 4 桶待 user 確認後續套。小圖：總經健康評分 🩺 / NDC 🚦 / M1B-M2 💰。
>
> **相關**：個股面板（`tab_stock`）6 桶 Bar 亦加「一句結論 + 燈號」
> （`compute_stock_section_levels` → `section_header_html(level=, headline=)`），
> 門檻同走 SSOT（健康度 `HEALTH_GRADE_*` / RS `STOCK_RS_STRONG_MIN`/`STOCK_RS_NEUTRAL_MIN`（75／50） / 先行指標最差燈號聚合）。

**門檻來源透明度**（`DangerSpec.source`）:
- 🔵 **官方 / SSOT**：有既有常數背書（`MACRO_THRESHOLDS` 鏡像由 `test_macro_buckets.py` 守漂移；或直接 import `signal_thresholds`）。
- ⚪ **系統設計**：本桶為 UI 判讀方便自訂之警示線，無單一官方源（具名 + 文件化，非腦補；§1 反捏造不適用 — 此為 UI 門檻 config，非偽造資料輸出）。

**方向**：`high_bad`=值越高越危險（紅線在上）｜`low_bad`=值越低越危險（紅線在下）｜`band`=兩端皆危險。

**等號歸屬**：數字剛好等於門檻時算**較差那一邊**（客戶裁示「等於門檻歸較差側」，見 `docs/DECISIONS.md` DEC-032；Q-r9d 原文未查到）——
與 `classify_danger` 判式一致（`high_bad` 用 `>=`、`low_bad` 用 `<=`、`band` 兩側各用 `<=`／`>=`）。
下表黃欄「A–B」區間的端點若與紅欄相同，該端點以紅欄為準。

### 🌳 長期（結構 / 景氣位階）
| 指標 | 單位 | 🟢 綠 | 🟡 黃線 | 🔴 紅線 | 方向 | 來源 |
|---|---|---|---|---|---|---|
| 總經健康評分 | — | >50 | 35–50 | ≤35 | low_bad | 🔵35(DEFENSE)+⚪50 |
| NDC 景氣對策燈號 | 分 | 23–31 綠 | 17–22 / 32–37 | ≤16 藍 / ≥38 紅 | band | ⚪NDC 9藍-45紅 |
| M1B-M2 資金動能 | % | >1 黃金交叉 | 0–1 | ≤0 死亡交叉 | low_bad | ⚪資金交叉慣例 |

> 註（現況）：此燈仍顯示，但 `market_regime` **不計**這條腿（`shared/signal_thresholds.py::M1B_M2_LEG_ENABLED = False`，停用理由與復活條件見該常數 docstring）；`gap` 燈值為兩個官方年增率相減（EF15M01 層，各至多 2 位小數），與 parquet `m1b_m2_gap`（由餘額自算、不捨入）**定義不同**，序列末值對不上燈值；燈值落到 ^TWII 動能代理層時兩者更不是同一個量（`shared/lamp_direction_thresholds.py` 說明）。

### 📈 中期（景氣循環 3-12 月）
| 指標 | 單位 | 🟢 綠 | 🟡 黃線 | 🔴 紅線 | 方向 | 來源 |
|---|---|---|---|---|---|---|
| 台灣 PMI | — | >50 | 46–50（=50 中性／榮枯線；<50 收縮） | ≤46 嚴重收縮 | low_bad | 🔵MACRO_THRESHOLDS.PMI |
| 美國核心 CPI YoY | % | <3.5 | 3.5–4.0 | ≥4.0 通膨嚴峻 | high_bad | 🔵MACRO_THRESHOLDS.CPI |
| 台灣出口金額 YoY（海關） | % | >0 | −5–0 | ≤−5 連續衰退 | low_bad | 🔵出口否決權 −5%＋⚪黃線 0 |
| 年線乖離 BIAS240 | % | <10 | 10–20 | ≥20 正乖離過熱 | high_bad | ⚪紅線 20＋⚪黃線 10（皆系統設計；負乖離=超賣機會非危險）|
| 10Y 公債殖利率 | % | <4.5 | 4.5–5.0 | ≥5.0 緊縮 | high_bad | 🔵MACRO_THRESHOLDS.US10Y |
| 美元指數 DXY | — | <105 | 105–110 | ≥110 強勢美元壓力 | high_bad | 🔵MACRO_THRESHOLDS.DXY |

> 註：「台灣出口金額 YoY（海關）」取自 `macro_snapshot.fetch_export_block`（海關出口金額年增率），不是經濟部外銷訂單。

### ⚡ 短線急殺（即時 risk-off）
| 指標 | 單位 | 🟢 綠 | 🟡 黃線 | 🔴 紅線 | 方向 | 來源 |
|---|---|---|---|---|---|---|
| VIX 恐慌指數 | — | <22 | 22–30 | ≥30 強制空手 | high_bad | 🔵MACRO_THRESHOLDS.VIX |
| ADL 漲跌家數比 | % | >50 | 35–50 | ≤35 廣度崩 | low_bad | 🔵黃線 50（MARKET_BREADTH_NEUTRAL_PCT）＋⚪紅線 35 |
| 外資期貨淨口 | 口 | >−10000 | −20000～−10000 | ≤−20000 大戶閃人 | low_bad | 🔵FOREIGN_FUTURES_*_LOTS |

### 🧩 籌碼（大戶定位 日線）
| 指標 | 單位 | 🟢 綠 | 🟡 黃線 | 🔴 紅線 | 方向 | 來源 |
|---|---|---|---|---|---|---|
| 融資餘額 | 億 | <2500 | 2500–3400 | ≥3400 散戶槓桿極危 | high_bad | 🔵3400（歷史 P95）＋🔵2500（MARGIN_BALANCE_WARN_THRESHOLD_YI）；discriminative=False（絕對門檻已被市值成長淹沒）|
| 旌旗指數（上漲佔比 5 日均 %） | % | >60 積極 | 40–60 中性 | ≤40 弱勢 | low_bad | ⚪廣度佔比經驗切點 |
| 外資現貨淨買賣 | 億 | >0 買超 | −200–0 賣超 | ≤−200 大賣（軟線）| low_bad | ⚪外資現貨流向 |

### 📰 新聞（系統性風險掃描）
| 指標 | 單位 | 🟢 綠 | 🟡 黃線 | 🔴 紅線 | 方向 | 來源 |
|---|---|---|---|---|---|---|
| 系統性風險新聞數 | 則 | 0 | 1 | ≥2（戰爭/倒閉/崩盤命中）| high_bad | ⚪命中則數規則 |

> 桶燈號 = 該桶所有指標分級取**最危險者**（紅>黃>綠>灰未載入）。籌碼/新聞桶資料屬
> Phase 2（需按「🚀 一鍵更新全部數據」/「執行 AI 裁決」），未載入時顯示 ⬜ 而非偽綠（§1 Fail Loud）。
>
> 另有 2 條「參考走勢」（新台幣 USDTWD、加權指數）不算燈，不在本表（`REFERENCE_TREND_SPECS`）。

---

## §12 個股組合（`tab_stock_grp.py`）評分門檻 SSOT + 舊評分退役

### §12.1 「舊評分」退役（Option A）

- **決策**：移除「④ 汰弱留強」原本的 0-10「舊評分」(`old_score4`)，④ 改以**純健康度**排序。
- **理由**（3 點）：
  1. 已被「多因子評分 0-100」(`scoring_engine.score_single_stock`，含景氣動態權重) 大幅取代；連 AI ⑤ 綜合判讀都優先用 `total`、舊評分僅當 fallback。
  2. **重複計算**：舊評分內的「健康度÷50」「估值便宜+3」與同表的健康度欄、357評價欄同源再算一次。
  3. **名實不符**：頁面「🔰 怎麼看」自述 ④ = 「健康度（均線／RSI／KD／量比／布林）」，但實際排序鍵是舊評分（含估值/VCP/合約負債）。退役後 ④ 真的以健康度排，名實一致。
- **影響**：④ 表移除「評分 ⭐」欄；排序由 `['舊評分','健康度']` → `健康度` 單鍵。AI ⑤ fallback 由 `舊評分` → `健康度`。**多因子 ③ 排行不受影響**。

### §12.2 個股組合判斷門檻 SSOT（原 inline → `shared/signal_thresholds.py`）

| 常數 | 值 | 用途 |
|---|---|---|
| `GRP_VOL_SHRINK_RATIO` | 0.7 | 操作狀態燈「量縮」(量<20日均量×0.7) |
| `GRP_NEAR_MA20_BIAS_PCT` | 3.0 | 操作狀態燈「近20MA」(\|乖離\|<3%) |
| `GRP_BIAS_OVERHEAT_WARN_PCT` | 25.0 | 操作狀態燈「乖離過熱」(>+25%→🟡) |
| `GRP_NEWS_BEARISH_CONFIDENCE_MIN` | 50.0 | 利空新聞採信門檻(AI confidence≥50) |
| `MULTIFACTOR_GRADE_A_MIN` | 75.0 | 多因子總分 A 級下限 |
| `MULTIFACTOR_GRADE_B_MIN` | 55.0 | 多因子總分 B 級下限 |
| `MULTIFACTOR_ENTRY_MIN` | 70.0 | 多因子「入選候選」門檻 |

- 健康度分級 `80/50` 改 import 既有 `HEALTH_GRADE_A_MIN`/`HEALTH_GRADE_B_MIN`。
- **多因子分級(75/A,55/B) ≠ 健康度分級(80/A,50/B)**：兩套評分體系，門檻各自獨立，**不可耦合相等**（`tests/test_grp_ssot.py` 守此不變量）。

### §12.3 單一個股 vs 個股組合「評分不同」— 維持（user 確認）

- 兩頁本就不同引擎：**單一**以健康度(6技術)+四維基本面深挖一檔；**組合**以多因子0-100(動態權重)排序 + 批次財報體檢 + 財報趨勢 + **綜合評論**。
- user 2026-06-27 明示：「組合一定會跟單一不同，因為要綜合評論+評分，這可以維持」→ **不統一跨頁總分**，此差異為設計，非違憲。（客戶語出自舊 SPEC 原文；`docs/DECISIONS.md`、#1199 查無對應原件，來歷 NV，見 BACKLOG `SPEC-EX-SCORE-1-PROVENANCE`。）

### §12.4 版面（維持）

- 上方 = 整體結論（⑤ 最終綜合建議 `strategy_conclusion`）；下方 = Raw 明細（③④ 排行表 / 🏥 批次財報體檢）+ 🤖 AI 綜合判讀，**已符合**「上結論／下 Raw+AI」。

## §13 財報體檢門檻 SSOT + 3 漂移修正（`src/services/financial_health_engine.py`）

> `financial_health_engine.py` 的
> 「4 力 1 棒子 + 現金流矩陣」門檻原同時硬寫在 **AI prompt 文字** 與 **6 個 `_no_ai_*`
> fallback 計算**兩處。本節為審計結論與決策紀錄。SSOT 落於 `shared/financial_health_thresholds.py`。
>
> ⚠️ **去識別化**：常數前綴改為 `FH_*`（Financial Health），**數值一個都沒改**；
> 舊前綴（人名縮寫）保留為過渡期 alias（同檔尾段），caller 收乾淨後可刪 —— 見
> `tests/test_financial_health_ssot.py::test_all_19_plus_aliases_match` 釘住同值。

### §13.1 SSOT 化策略（prompt 與 code 雙表徵）

- **code 端**（6 個 `_no_ai_*` + `_derive_basic_from_fin_data`）：inline 數字 → `import` 常數，消滅計算端 magic number。
- **prompt 端**：門檻數字寫在自然語言 prompt 內（如「Pass (綠燈)：>= 25%」），僅現金 25/10 與負債 40/60 四個值以 `_PROMPT_TEMPLATE.format` 插值，其餘仍寫死於 prompt 文字、由 `tests/test_financial_health_ssot.py` **golden test** 釘住「prompt 文字內數值 == SSOT 常數」，任一邊漂移測試即紅。
- radar 估分曲線（`_derive` 的 `_score`）僅生死關門檻（現金 25/10、毛利 Good 40）走 SSOT，其餘 radar 專屬曲線斷點屬單用途，保 inline。

### §13.2 財報體檢門檻常數表（`shared/financial_health_thresholds.py`）

> 前綴為 `FH_*`；下表括號註記舊 alias 名。

| 常數 | 值 | 用途 |
|---|---|---|
| `FH_CASH_RATIO_SAFE_PCT` / `_WATCH_PCT` | 25 / 10 | 氣長（現金/總資產）安全/注意線 |
| `FH_DSO_FAST_DAYS` / `_SLOW_DAYS` | 15 / 90 | 收現速度（DSO）快/慢線；亦為償債交叉驗證條件 B |
| `FH_CASHFLOW_RATIO_MIN_PCT` / `_ADEQUACY_MIN_PCT` / `FH_CASH_REINVEST_MIN_PCT` | 100 / 100 / 10 | 現金流自給「100-100-10 法則」A/B/C |
| `FH_DEBT_RATIO_EXCELLENT_PCT` / `_PASS_PCT` / `_WARN_PCT` | 40 / 60 / 70 | 負債結構：優秀/安全/警戒線 |
| `FH_LONG_TERM_FUNDING_MIN_PCT` | 100 | 以長支長比率 |
| `FH_CURRENT_RATIO_MIN_PCT` / `FH_QUICK_RATIO_MIN_PCT` | 300 / 150 | 流動/速動比率（極嚴標準） |
| `FH_GROSS_MARGIN_GOOD_PCT` | 40 | 毛利率 Good 線（**漂移2修正**） |
| `FH_MOS_STRONG_PCT` | 60 | 經營安全邊際 Strong 線（**漂移3修正**） |
| `FH_NET_MARGIN_PASS_PCT` | 10 | 稅後淨利率 Pass 線 |
| `FH_ROE_LEVERAGE_CHECK_PCT` | 15 | ROE 槓桿防呆觸發線 |
| `FH_DUPONT_LEVERAGE_DEBT_PCT` | 65 | 杜邦槓桿膨脹警報負債門檻（**漂移1修正**，與結構線 60 刻意分離） |
| `FH_EARNINGS_QUALITY_MIN_PCT` | 100 | 盈餘品質（OCF/淨利） |
| `FH_OPERATING_MARGIN_EXCELLENT_PCT` | 10 | 營業利益率 Excellent 線（>10%） |
| `FH_ROE_TOP_PCT` | 20 | ROE Top Tier 線（>20%） |
| `FH_ASSET_TURNOVER_MIN` | 1.0 | 總資產翻桌率下限（倍） |

**等號歸屬（現行實作；多處不一致、尚未裁示統一，見 BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`）**——只在「恰等於門檻」時才有差別：

| 門檻 | 判定處 | 恰等於時 |
|---|---|---|
| 現金佔總資產 25% | `_no_ai_survival`／`_derive_basic_from_fin_data`：`>= 25` Pass／🟢；`_no_ai_solvency` 條件 A：`> 25` | 前者算安全、後者算未達 |
| DSO 15 天 | `_no_ai_survival`：`< 15` Pass；`_no_ai_solvency` 條件 B：`0 < 天數 <= 15` | 前者 Acceptable、後者算「天天收現」 |
| 現金流 100／100／10 | A、C、B 皆 `>`（B 於 2026-12-10 本人裁示改嚴格大於，#1199 c7588905546，見 §6.6；判定用未捨入原值）；其餘等號未裁、不動 | 恰等於 100／100／10 時 A、B、C 皆 Fail |
| 流動／速動比 300／150 | `_no_ai_solvency`：`>`（常數名為 `MIN`） | Fail_Initial |
| 負債比 60／70 | `_no_ai_financial_structure`：`< 60` Pass、`<= 70` Warning；`_derive_basic_from_fin_data`：`<= 40` 🟢、`<= 60` 🟡 | 60 在前者為 Warning、後者為 🟡 |
| 毛利 40／安全邊際 60／淨利率 10／以長支長 100／盈餘品質 100 | `>=` | Pass／Good／Strong |
| 杜邦槓桿警報 ROE 15／負債 65 | `roe > 15 and debt > 65` | 不觸發 |

**Q30 候選（唯一本文；§6.6 僅引用）**（來源：GPT c7581270667，Q30 於 17:18Z 裁、17:23Z 版；qb c7572586166；落碼＝#1677，main 70a36a92，`financial_health_engine.py`）：旗標 `FH_B_UNKNOWN_NOT_EVALUATED`（`:479`）**預設 False＝正式行為逐位不變**，翻旗標與正式評級／文案／推播屬本人 Gate。旗標開時：①已嘗試 5 年路徑（`b_item_5y` 非空）但證據不足一律「未評估 N/A」（不 Pass、不 Fail）並輸出原因碼 `B_Unknown_Cause`——`insufficient_history`／`history_api_failure`／`ok_no_valid_ratio`／`required_field_missing`／`basis_unproven`／`invalid_denominator`／`precision_insufficient`／`status_unrecognized`（共 8 類）；②5 年嘗試失敗**不得**靜默退回 1Q，1Q 估算僅限未預填 `b_item_5y`（原契約）；③整條 100-100-10：B 未知→不得 Pass，A／C 已證 Fail 仍 Fail，其餘 N/A；④`precision_insufficient`＝舊快取無 `ratio_raw` 且顯示值四捨五入為 100.0（原值 ∈ [99.95, 100.05)），無法判嚴格 >100，故 N/A（此時不再「退回顯示值」，與 §6.6 B 列旗標關行為並存）；⑤總評 `no_ai_overall_verdict`（`:1555`）等級／分數取 min(旗標開, 旗標關)，被 cap 時只輸出布林 `b_unknown_cap`（候選常數 `B_UNKNOWN_CAP_NOTE`「B 未評估，總評不因缺證上調」不寫入輸出文字，正式 Copy 屬本人 Gate）；例：BASE＋A／C Pass＋歷史不足＝B+／70（非 A+／89）；B 未知時不用高分 headline／現金流肯定句。**真 0 與缺漏範圍**：資本支出、固定資產、存貨前期等走 `_read` 三態者，真 0 照算、查無→未評估；**OCF 例外**——OCF 讀值 0 視同缺漏（2026-09-09 P0-B，`:641`），不分流；現金股利／長期投資查無維持＝0（引擎既有保留項）；**5 年 fetcher 目前不成立**（`_sum` 空集回 0.0、`denom_5y` 以 0.0 進分母，見 BACKLOG `FH-B5Y-FETCHER-MISSING-AS-ZERO`），故「真 0≠查無」僅 1Q 路徑成立。**候選字樣（皆為候選；逐字引自 #1677 PR 本文／main 70a36a92 常數，翻旗標前須本人 Copy Gate）**：`B_UNKNOWN_HEADLINE`（6 句，`financial_health_engine.py:1548`；A／A+ 同為「已評估項目表現良好」）——F「🔴 高危企業！多項生死指標亮紅燈」；C「🟡 有明顯改善空間，需謹慎評估」；B+「🟡 大致穩健，單點需留意」；B「🔵 財務穩定，中規中矩」；A「🟢 已評估項目表現良好」；A+「🟢 已評估項目表現良好」；`B_UNKNOWN_INSIGHT`（8 句，`:487`）——`insufficient_history`「未評估（B項：上市未滿5年／年份不足；不以單季估算頂替）」；`history_api_failure`「未評估（B項：5年歷史資料未取得；不以單季估算頂替）」；`ok_no_valid_ratio`「未評估（B項：5年資料狀態正常但比率無效；不以單季估算頂替）」；`required_field_missing`「未評估（B項：必要欄位缺漏）」；`basis_unproven`「未評估（B項：現金流期間口徑尚未證實）」；`invalid_denominator`「未評估（B項：分母無效）」；`precision_insufficient`「未評估（B項：舊快取精度不足，無法判定是否嚴格大於100%）」；`status_unrecognized`「未評估（B項：5年資料狀態無法辨識；不以單季估算頂替）」；`B_UNKNOWN_CAP_NOTE`「B 未評估，總評不因缺證上調」（`:1552`，不寫入輸出文字）。現況（上表「等號歸屬」與 §6.6 現況欄）不變，待本人 Gate 後才改寫現況欄。

**Q31 候選（B 分母「存貨」項口徑；唯一本文；§6.6 僅引用）**（來源：GPT c7581270667 21:45Z；候選、**不改程式**；正式切換屬本人 Gate）：

| 欄 | 內容 |
|---|---|
| 現況 | 5 年路徑存貨項＝`abs(五年現金流量表存貨變動淨和)`（`tw_stock_data_fetcher.py:695` `inv_inc_5y = abs(_sum(_INV))`，基準 main 06cf7cbe；與 1Q 估算 `max(inv − inv_p, 0)` 口徑不同） |
| 候選 | Σ_{y=1..5} max(期末存貨_y − 同年期初存貨_y, 0)；優先使用資產負債表 6 個年末存貨（5 個年度差）；現金流量表 alias 口徑未證不得做 max；**來源混用**（資產負債表餘額與現金流量表混用）→拒（`inventory_source_mixed`→`basis_unproven`）；**無存貨列**：6 年末資產負債表齊全但無存貨列**不自動證明 0**，須科目適用性及完整資產負債表列覆蓋有證才可為真 0，缺列／口徑不明→N/A（出處：GPT c7581270667 留言段【本輪具名問題收口與產品續行｜12/11】，取代 AI2 22:06Z K13）；與**缺一表**（`inventory_year_missing`→N/A）分界；缺年或符號未證→N/A；五年皆無增加（含持平）→0（真 0，與缺值分列）；CapEx／股利依欄位方向核證、不盲 `abs`（現況 fetcher :693／:696）、alias 重複去重、僅 Dec 年度累計列，詳見 FH-B5Y 對拍規格（P1 oracle v2） |
| Gate | 正式切換＝本人 Gate；未過 Gate 前不得改 fetcher 現況；候選以獨立旗標 `FH_B5Y_Q31_CANDIDATE`（預設關、關＝逐位同 main）承載，旗標名以 #1683 合併版為準；**適用性證據現無合法來源＝恆不成立，旗標開時無存貨科目公司 B 為 N/A**（GPT c7581270667 留言段【本輪具名問題收口與產品續行｜12/11】）；`FH_B5Y_Q31_CANDIDATE` 僅在 `FH_B_UNKNOWN_NOT_EVALUATED` 同為 True 時生效（#1683 d83e54d5〔尚未合併〕`tw_stock_data_fetcher.py:569` `_q31 = bool(FH_B5Y_Q31_CANDIDATE and _q30_flag_on())`，旗標宣告 `:548`）；單開＝legacy、與 main 逐位同、零資產負債表請求（P1 S2）；B 項完整「未評估」語意須兩旗標同開（行號以 #1683 最終 head 回填） |
| 出處註記 | 候選口徑之 S1–S4 子條款（來源混用、無存貨列真 0 之證明門檻 vs 缺一表、五年皆無增加→0、CapEx／股利符號核證）出處：AI2 22:06Z 裁＋P1 oracle v2（既有規則解釋），非 GPT 逐字 |

### §13.3 3 處漂移收斂決策

| 漂移 | prompt vs code | 決策 | no-AI 輸出影響 |
|---|---|---|---|
| **1. 負債槓桿警報** | prof prompt 60 vs prof code 65（advanced 兩端皆 65） | **名稱分離**：一般負債結構安全線 `FH_DEBT_RATIO_PASS_PCT=60`（不同用途）與杜邦槓桿警報 `FH_DUPONT_LEVERAGE_DEBT_PCT=65` 各自具名；修 prof prompt 60→65 對齊其 code + advanced | 無（僅 AI prompt 文字對齊） |
| **2. 毛利率 Good** | prompt >20% vs code >=40% | **對齊 40%**（保 code 現值，修 prompt 20→40），合「高毛利才是護城河」原則 | 無（AI 變嚴格） |
| **3. 安全邊際 Strong** | prompt >60% vs code >=20% | **對齊 60%**（安全邊際>60% 表毛利衰退 40% 本業仍不虧；修 code bug 20→60，保三階 Strong/Acceptable/Weak） | 20–60% MOS 由 Strong→Acceptable |

- golden test `tests/test_financial_health_ssot.py` 守 3 漂移修正 + prompt/code 一致；`tests/test_financial_health_engine.py` 既有負債 45→Pass / 65→Warning / 75→Fail 邊界不受影響（仍釘 60/70）。

## §14 scoring_engine 評分曲線 / 交易濾網斷點全抽 SSOT

> scoring_engine 評分曲線與交易濾網斷點全數抽至 shared/signal_thresholds.py（行為不變）。
>
> 來歷：「全數抽至 SSOT」原載客戶 2026-06-27 覆寫（舊 SPEC 原文）；`docs/DECISIONS.md`、#1199 查無對應原件（NV），登記待 BACKLOG `SPEC-EX-SCORE-1-PROVENANCE`。規格本身（全數抽至 `shared/signal_thresholds.py`）維持。

### §14.1 抽取範圍（純等值替換，行為不變）

`scoring_engine.py` 各「判斷門檻」(value→score/label/signal 的比較斷點)全部抽至
`shared/signal_thresholds.py`（單一 import 源，延續既有 ATR_PCT/MULTIFACTOR 先例），涵蓋：
- **評分函式**：動能 Sharpe(`MOM_*`)、風險波動率(`RISK_*`)、RS 相對強度(`RS_*`)、
  獲利品質 SQ(`SQ_*`)、前瞻動能 FGMS 含維度權重 + 曲線(`FGMS_*`)
- **先行指標 narrative**：I3 合約負債 / I4 CapEx / I5 存貨 的 🟢🟡🔴 斷點(`LEAD_*`)
- **進階因子 check_***：相對強度天數(`RS_STRONG_DAYS_MIN`)；`CL_*` 現由 `shortage_screener` 消費；`BOLL_*`／`FAKEOUT_*` 常數仍在 signal_thresholds 但目前無消費端（scoring_engine 已無對應函式）
- **風控 / 部位**：盈虧比(`RR_*`)、ATR 停損(`ATR_STOP_*`)、時間停損(`TIME_STOP_*`，目前無消費端；`src/config/config.py` 另有同值常數)、
  VCP 收縮(`VCP_*`)、軋空加分(`SQUEEZE_*`)、動態部位(`POS_*`)

### §14.2 不抽（明確排除，非判斷門檻）

指標視窗期（MA5/20/60/120、RSI14、ATR14、rolling 20）= TA 慣例；評分輸出值（2/1/0 子分、
`/6 /3 *100` 正規化）= 評分刻度結構；數學防呆（`1e-10`）；年化倍數（`×4`）；日數慣例（360/365）；
自然零界（`>0`）。這些非「判斷閾值」，抽取無助於 SSOT 反增噪音（設計理由）。

### §14.3 前綴分名「同數字不同義」不耦合（不變量）

SQ 標籤 `75` ≠ FGMS 標籤 `75` ≠ 多因子總分 `75` —— 三者同值但語意獨立，各自具名
（`SQ_GOOD_MIN` / `FGMS_LABEL_T1` / `MULTIFACTOR_GRADE_A_MIN`），改其一不牽動其餘。
此為避開「多用途閾值機械式 swap」教訓的關鍵守則，
`tests/test_scoring_thresholds_ssot.py` 守此不變量 + 行為不變 smoke。

### §14.4 對照 financial_health（§13）的策略差異

financial_health 因 prompt/code 雙表徵 + 真漂移 → SSOT 有「修 bug」實益；scoring_engine
為純單用途曲線 → 抽取為**形式 SSOT**（無 bug 可修，純消滅 inline magic）。兩者落地手法
（前綴分名、行為不變）一致，但 ROI 性質不同，已如實記錄供日後評估。

## §15 跨檔 SSOT 稽核 A/B 類收斂（融資 / 廣度 / macro_compass / 健康度）

### §15.1 PR-C（A 類）— 既有 SSOT 常數被 inline 繞過（零行為變動）

| 既有常數 | 值 | 主要消費端 |
|---|---|---|
| `MARGIN_BALANCE_OVERHEAT_THRESHOLD_YI` | 3400 | `src/ui/tabs/macro/section_chips.py`、`section_warroom.py`、`stock_sections/section_psy_checklist.py`、`ui/render/macro_ui_components.py` |
| `HEALTH_GRADE_A_MIN` / `HEALTH_GRADE_B_MIN` | 80 / 50 | `stock_sections/section_health_score.py`、`scoring_helpers.py`、`unified_verdict.py`、`tab_helpers.py` |
| `CAPEX_TO_EQUITY_RATIO_THRESHOLD_PCT` | 80 | 龍頭資本支出/股本（`tab_stock.py`、`stock_sections/section_financial_leading.py`、`compute/strategy/v5_modules.py`） |

### §15.2 PR-D（B 類）— 新增常數 + VIX 對齊

| 新常數 | 值 | 用途 |
|---|---|---|
| `MARGIN_BALANCE_WARN_THRESHOLD_YI` | 2500 | 融資黃線（macro 各 section、五桶 `macro_buckets`） |
| `BREADTH_BULL/NEUTRAL/BEAR_PCT` | 60/40/20 | 市場廣度 jq_ratio/ADL regime（`macro/section_short.py` 等） |
| `TNX_VALUATION_PRESSURE_PCT` / `TNX_NEUTRAL_PCT` | 4.5 / 3.5 | macro_compass 殖利率燈號（保行為） |

**唯一行為變動（user 核准）**：`macro_compass._sig_vix` 黃線 **25→22**，複用
`MACRO_THRESHOLDS['VIX']`，對齊全站統一黃線 22（註：`_sig_vix` 判式為嚴格 `>`，>30 現為 ⚫ 極端恐慌，見 macro_core.py）。

### §15.3 ✅ 分歧統一收斂

PR-D 過程發現 3 組同概念門檻在不同卡片用不同值（會讓使用者看到自打架結論，如 health2=55
標籤顯示弱勢、評語卻說可分批布局）。user 依存股風險邏輯**全面對齊標準值**，
移除分歧變體常數，行為變動如下：

| 概念 | 統一值 | 原分歧值 → | 位置 | 依據 |
|---|---|---|---|---|
| 健康度中間級 | **50**（`HEALTH_GRADE_B_MIN`） | 60 下修 | tab_stock 健康度標籤（`stock_sections/section_health_score.py`） | 50 = 經典榮枯線（PMI 擴張/衰退界），標籤與評語一致（NV：未驗證）|
| 融資黃線 | **2500**（`MARGIN_BALANCE_WARN_THRESHOLD_YI`） | 2800 下修 | `macro/section_chips.py` SQL 卡片 | 籌碼面提早預警，更早捕捉散戶過度樂觀 |
| 廣度黃線 | **40**（`BREADTH_NEUTRAL_PCT`） | 30 上修 | `macro/section_overview.py` 全市場健康度 KPI | 與 regime 中性線對齊，提供預警緩衝區 |

- 分歧變體常數（`MARGIN_BALANCE_WARN_HIGH_THRESHOLD_YI` / `BREADTH_KPI_YELLOW_PCT` /
  `HEALTH_LABEL_MID_MIN`）已**全數移除**，標籤與評語/regime 從此一致，無語意矛盾。
- `tests/test_ssot_b_class_guard.py::TestDivergenceHarmonized` 守「分歧常數已移除 + 消費端走標準值」。
- 注意：五桶 ADL 黃線用 `MARKET_BREADTH_NEUTRAL_PCT`=50（§11），與 regime／KPI 的 `BREADTH_NEUTRAL_PCT`=40 為不同用途的兩條線，非分歧；是否刻意／收斂＝待決→BACKLOG `SPEC-CODE-VALUE-DRIFT-AUDIT`（子項 a 廣度中性線）。

### §15.4 TNX vs US10Y 刻意不同源（非分歧，設計）

`macro_compass` TNX 紅線 4.5（`TNX_VALUATION_PRESSURE_PCT`）與 `MACRO_THRESHOLDS['US10Y']`
red_above 5.0 **刻意不同**：compass 快訊用較嚴 4.5，US10Y 桶 regime 用 5.0，屬不同用途
（類比 §13.3 負債槓桿 60/65 名稱分離），非分歧旗標。

---

## §16 IA v2 第 1 頁「🚦 今天（能不能出手）」畫面規格（`src/ui/views/page_today.py`，2026-09-07）

> **規格出處**：`docs/wireframes/stock_ia_v1.html` 的 `PAGES[0]`（`id='today'`），客戶 2026-09-05 拍板。
> 落地檔案與分層見 `ARCHITECTURE.md §0.13`。
> **單一職責**（線框 `job` 原文）：**回答「今天能不能出手、出手到幾成」。**
>
> ⚠️ **本頁屬 Legacy New UI（IA v2 五頁之一）**：由 `app.py::_ia_view_today()` 掛載，只在 `?legacy=1` 的 D2 側欄可達（`shared/ia_nav4.py::LEGACY_ONLY_VIEWS`）；預設四頁導覽不含本頁。現行新 UI 是 New UI2（`src/ui2/`、`app_ui2.py`）；本頁是能力參照，新 UI 完整驗收前不得刪。
> 本節記的是本頁的畫面契約（能力參照）；預設畫面是否看得到本頁，以 `shared/ia_nav4.py` 為準。
>
> ⚠️ 本節**不重述**分層規則（權威在 `PROJECT_RULES.md` 第 41 節 8.2）與五桶門檻值（權威在
> `shared/macro_buckets.py`，本檔 §11 為其一覽）。

### §16.1 兩葉結構

分頁名 / 分區名 / 按鈕名一律讀 L0 `shared/ia_nav.py`，**畫面上不手抄字面值**：

| 葉 | `ia_nav` key | `SECTION_LABELS` 標題 | 內容 |
|---|---|---|---|
| 葉1 | `today.conclusion` | 今日結論 | ① 三張並排判決卡 · ② 操作列 · ③ 三欄摘要 · ④ 今日關鍵橫幅 · ⑤⑥ 今日作戰室＋AI 摘要 |
| 葉2 | `today.detail` | 指標明細（五桶逐段） | 頁首五桶摘要 ＋ 五桶逐段的 16 盞燈明細 |

**（跨頁）頂部狀態列**常駐一條、位在兩葉之上（交易日 / 總經 / Sheet 綁定），
「總經」格復用 `tab_today.build_status_bar_cards()`（不重寫）；「交易日」「Sheet 綁定」兩格由本頁接 L3（`load_trading_day_status()`／`load_sheet_binding()`）後取代對面的未接線骨架。

**葉1 各區的資料出處**（全部唯讀，零 L1 直呼、零新 fetcher）：

| 區 | 內容 | 出處 |
|---|---|---|
| ① | 建議持股 % / 指標危險度 / 市場位階（**三張並排，見 §16.5**） | L3 `allocation_service.get_allocation` / `get_macro_regime`；危險度吃 L2 算好的 readiness 側車 |
| ② | 操作列：`st.form` 內 **radio 選模式 ＋ 單一 `form_submit_button`** | `_ui_kit.single_submit_form()`；已套用值由 `tab_today.applied_update_mode()` 讀（**widget 當下值與 applied 值分家**） |
| ③ | 三欄摘要（位階 / 動能 / 風險） | `tab_today.build_today_blocks()` 的 `today.summary` block，**零新增取數**；「風險」格已接上指標危險度（與卡② 同一份讀數）；動能**誠實標未接線** |
| ④ | 今日關鍵橫幅 | L2 `compute.macro.daily_key_alerts.collect_key_alerts` |
| ⑤⑥ | 今日作戰室 ＋ AI 摘要（尚未接線） | `tab_today.build_today_blocks()` 的 `today.warroom` block，連「為什麼未接線」的文案都走對面 SSOT |

**葉2 的取數路徑（唯一一條）**：
L3 `services.section_inputs.load_section_inputs(st.session_state)`
→ L2 `compute.macro.macro_helpers.compute_five_bucket_summary(..., readiness_out=rd)`
→ 側車 `rd`（**恆 16 筆，缺席也有紀錄**）→ 門檻與燈號一律走 L0 `shared/macro_buckets.py`。
⚠️ **任何從 `st.session_state` 直抽 `macro_info['vix']` 之類的寫法都是第二條取數路徑**，本頁一處都沒有。

### §16.2 四態模型 —— 一律走 L0 `shared/ui_state.py` 十態（`UI_STATES`），**本頁不自建狀態**

線框畫的四態是 L0 十態（`shared/ui_state.py::UI_STATES`：`unwired` / `idle` / `loading` / `failed` / `empty` / `missing_retryable` / `not_applicable` / `partial` / `degraded` / `live`；量測日 2026-12-06）的子集；本頁**只 import、不鏡像、不加第十一態**：

| 線框態 | `shared/ui_state.py` | 判定來源 |
|---|---|---|
| 灰態（無資料） | `UI_IDLE`（**還沒有人叫過**）／ `UI_EMPTY`（已請求但沒回值；L0 再依 `reason=` 分出 `UI_MISSING_RETRYABLE`＝再按有用／`UI_NOT_APPLICABLE`＝結構上不適用，原因不明才留 `UI_EMPTY`） | **兩者不准合併**（`PROJECT_RULES.md` 第 40 節 §1.A 第 4 點：未點擊載入＝灰色說明，系統真出錯＝紅色警示） |
| 未接線 | `UI_UNWIRED` | `DangerSpec.wired=False`，理由讀 `spec.unwired_reason`（**不自寫理由**） |
| 已失準 | `UI_DEGRADED` | `DangerSpec.discriminative=False`，理由讀 `spec.degraded_reason` |
| 紅態（真故障） | `UI_FAILED` | 呼叫拋例外 / 來源回錯，畫面保留 `repr(e)` |
| （正常） | `UI_LIVE` | — |

**`requested=` 的三個 gate 旗標來源**（每一個都是「上游自己標的事實」，
**禁止由 `bool(data)` 反推**）：

1. 五桶 / 16 盞燈 / 今日關鍵 ← `upstream_requested(session)`：讀上游 session key 的**存在性**；
2. 市場位階 ← `classify_macro_contract()`：讀契約自己的 `source` 分支標記；
3. 建議持股（卡①）← `contract_attempted()`：沿用第 2 條（`get_allocation()` 的 `is_loaded`
   就是從同一次 `get_macro_state()` 帶下來的）。

⚠️ **狀態頻道與訊號頻道正交**：狀態 glyph（`UI_STATE_META`）與燈號 emoji
（`macro_buckets.LEVEL_EMOJI`）**兩邊都有 `🔴`**，同一張卡若兩個頻道都出 emoji，
使用者無從分辨「VIX 真的很高」與「VIX 抓不到」。故**狀態頻道出 glyph ＋ 中文、
訊號頻道只出中文標籤**，由 `_ui_kit.assert_signal_text_clean()` 在**建構期**先驗一次
（`render_card()` 內那一道保留，作為最後一道防線）。

### §16.3 訊號可信度分母 **恆 16**

- **分母來源**：`len(shared.macro_buckets.BUCKET_DANGER_SPECS)`（量測日 2026-12-10 為 **16**，與 2026-09-07 同）。
- **`wired=False` 與 `discriminative=False` 刻意不排除出分母** ——
  把未接線的燈藏起來，等於製造一個永遠 100% 的假可信度。
  現況（量測日 2026-12-10，`shared/macro_buckets.py::BUCKET_DANGER_SPECS`）：`wired=False` 0 盞（`foreign_net` 外資現貨淨買賣已為 `wired=True`）、
  `margin`（融資餘額）`discriminative=False` 1 盞。
- **參考走勢**（`usdtwd` / `taiex`）住 `REFERENCE_TREND_SPECS`，**不進分母**。
- **畫面字串格式**（線框原文）：
  `訊號可信度 {live}／{total} 個指標正常運作中（無資料 N · 已失準 N · 未接線 N · 故障 N）`，
  由 `Coverage.text()` 產生；`coverage()` **只數已經判好態的卡，不重判態**（重判就是第二把尺）。

### §16.4 葉2 分段：**維持五桶**（**總管解讀 ＋ user 未反對**，非 user 逐字明示）

**線框自身矛盾**：`PAGES[0].leaves` 寫「葉2 指標明細（**五桶逐段**）」，
而 `PAGES[0].blocks` 最後一塊寫「葉2 指標明細 — **七段**（A 市場狀態 / B 長期 / C 中期 /
D 短線 / E 籌碼 / F 全球風險 / G 跨桶裁決）」。**同一份線框的兩處對不上。**

**現行裁定：以五桶為準 —— 這是有效的裁定，照做。**
但依 `PROJECT_RULES.md` 第 37.3 節 規則 6（承重宣稱要嘛有第二組驗過、要嘛明說來源），
**本項的來源強度必須據實標明，不得寫成「user 明示拍板」**。

**來源強度（2026-09-07）**：「總管解讀＋user 未反對」——user 僅回覆單一詞「五通」，總管明文宣告解讀為「五桶」，user 後續未提異議。**高於**總管自行決定、**低於** user 逐字明示；**不得寫成「user 明示拍板」**。若 user 本意不同，此裁定即刻可推翻，本節與落地碼一併改。


**支撐這個裁定的技術理由（獨立於上述來源鏈；來源鏈就算作廢，這兩條仍然成立）**：

- 16 盞燈涵蓋的是 B / C / D / E；**A 與 G 沒有對應的燈，F 只被 `us10y` / `dxy` / `vix`
  三盞部分涵蓋** —— 硬套七段會留下三段空殼、假裝有結構，
  正是 §1「**嚴禁用空值冒充**」所禁的那種造假。
- ⭐ **第二個佐證，且獨立於 user**：L0 `ia_nav.SECTION_LABELS['today.detail']`
  **實測就是**「指標明細（五桶逐段）」（`shared/ia_nav.py`，量測日 2026-12-10 重核同值）——
  **SSOT 本身就站在五桶那一邊**，線框那句「七段」才是與 SSOT 對不上的一方。

**落地**：

- 分段順序走 L0 `BUCKET_ORDER`（`long` / `mid` / `short` / `chips` / `news`），
  段標題與副標走 `BUCKET_META`。
- 差異**就地揭露**，不靠讀者自己發現：常數 `SEGMENT_COVERAGE_NOTE` 在葉2 頁首講明
  「線框寫七段、本葉照 16 盞燈真正的歸屬分五桶」。
- 線框的七段名 `tab_today.DETAIL_SEGMENTS` **未刪**，仍在 L5 契約檔內
  ——「來源鏈被推翻就改回七段」這條路留著，不必先把契約撿回來。

### §16.5 葉1 ①：三張並排判決卡，**危險度與位階不得調和**

- 三張卡＝**建議持股 %** / **指標危險度** / **市場位階**。
- **不平均、不取 worst、不合成第三顆燈**（客戶 2026-08-27 裁示並列揭露）：
  「指標危險度」問的是 16 盞燈有沒有踩到危險門檻（**不含多空方向**）；
  「市場位階」問的是多空（看不到 VIX / PMI / CPI / 融資）。
  實跑比對兩者燈色不一致約四成、方向相反 18 組 —— **併成一顆會毀掉這個資訊**。
  固定說明字串為 `PARALLEL_DISCLOSURE`。
- **三張卡的取數與失敗完全獨立**：危險度（`_load_danger`）與位階（`_load_regime`）
  各自一支 loader，**誰失敗只影響誰那一張卡**。
  不變式：任何一半失敗只影響它自己那一張卡；危險度不依賴 regime，不得因 regime 失敗而印出一個「沒發生過的計算」的結論（§1 造假）。守衛 `tests/test_p01_today_view.py::TestTwoLightsFailIndependently`。
- 兩張卡的字面各走各的 SSOT（危險度：L4 `macro_v2_cards.BAND_META`；位階：L0
  `allocation_decision.REGIME_LABEL`），與 `tab_macro_v2.parallel_verdict()` 內部讀的是同一份。

### §16.6 三個會讓畫面說謊的契約陷阱（實測結論，逐條處置）

| # | 陷阱 | 處置 |
|---|---|---|
| 1 | `get_macro_state()` 只有 9 個 key，**沒有 `as_of` / `timestamp`** | 本頁**不顯示任何「資料時間」欄位**；改以 `AS_OF_NOT_IN_CONTRACT` 一句話講明「契約無此欄位、要顯示得先擴充 L3」。**寧可說沒有，也不編一個時間。** 可顯示的是側車真的有的 `hit_source`（命中來源） |
| 2 | `normalize_regime()` 不認得 `'unknown'`，會洗成 `'neutral'`（把「未評估」偽裝成「震盪」） | 本頁**一次都沒有** import 或呼叫 `normalize_regime`；位階一律用 `get_macro_regime()` 回來的原值，不做二次正規化 |
| 3 | 危險度燈與位階燈實測不一致 | 見 §16.5：**並列揭露，不合成第三顆** |

### §16.7 已知未解（**不得當成已完成**）

1. **module-level import 失敗**：`src/ui/tabs/__init__.py` 已改 lazy（不再連坐 15 個子模組）；`app.py` 以 `_render_tab_isolated` 包住本頁的 import 與 render，失敗時顯示紅色 `st.error` 與 stderr traceback，不再整頁空白。殘餘風險：本頁自身 module-level import 失敗時本頁渲染不出來（但不拖垮導覽與其他頁）。
2. **渲染邊界**：本頁自 2026-09-24 整頁卡化後不再走 `_ui_kit.render_cards()`，所有卡經 `_tiles_of_cards()`→`_render_tiles`→v2 卡面；`_ui_kit.render_cards()` 本身仍供其他頁使用。
3. **守衛是護欄不是證明**（`tests/test_ui_state_model.py` 自陳，`tests/test_p01_today_view.py` 引用）——
   釘住的是已知那幾種說謊方式不會回來，不是「這一頁不會再說謊」。
4. 實機驗證以 Streamlit AppTest 冒煙為主；`requirements.txt` 宣告 `streamlit>=1.56.0,<1.60.0`，沙箱實測 1.59.2（量測日 2026-12-08，cap 之內）。

---

## §17 IA v2 第 2 頁「🔍 找標的」畫面規格（`src/ui/views/page_find.py`，2026-09-07）

> **規格出處**：`docs/wireframes/stock_ia_v1.html` 的 `PAGES[1]`（`id='find'`），客戶 2026-09-05 拍板、
> 2026-09-07 明示動工。落地檔案與分層見 `ARCHITECTURE.md §0.13`。
> **單一職責**（線框 `job` 原文）：**從全市場縮到一張候選清單。**
>
> ✅ **本頁屬 Legacy New UI**：僅 `?legacy=1` 的 D2 側欄渲染（`app.py::_ia_view_find()` 依 session 旗標 `_nav4_legacy` 分流；預設模式走 `page_target`）。舊分頁與本頁不得刪，直到新 UI（New UI2）完整驗收。
>
> ⚠️ 本節**不重述**分層規則（權威在 `PROJECT_RULES.md` 第 41 節 8.2）與選股門檻（權威在 L3
> `services/fundamental_screener_service.py` 與 `shared/*`）。

### §17.1 兩葉結構與各區出處

⚠️ **葉名是本檔就地定義的常數，不是讀 L0** —— `shared/ia_nav.py` 目前**沒有**
`LEAF_FIND_*` 與本頁的 `ACTION_*` 登錄（`SECTION_LABELS` 目前收 today／why／hold／me 各頁分區，**沒有** find 頁的任何一筆）。**這是已知缺口**，見 §17.5；L0 補上之後本檔應改為讀它。

| 葉 | 葉名常數 | 內容 |
|---|---|---|
| 葉1 | `LEAF_SCREEN_TITLE`＝「選股網」 | 條件表單（`st.form`）＋ 選股結果卡 ＋ CSV |
| 葉2 | `LEAF_MAP_TITLE`＝「板塊地圖（＝產業熱力圖＋板塊資金潮汐）」 | 熱力圖 ＋ 三大法人資金泡泡圖 ＋ **常駐口徑揭露** |

| 區 | 內容 | 出處 |
|---|---|---|
| 葉1 條件表單 | ① 基本面優選（自動四項全過）· ② 勾因子（估值／EPS／缺貨／抗跌 RS／跨季轉強）· ③ 排序與筆數 | 本檔 `_render_screen_form()`；因子標籤走 L3 `load_factor_labels()` |
| 葉1 選股結果 | 存活池 → 綜合入選；本次因子命中數 | L3 `fundamental_screener_service.get_ranked_picks` / `get_fundamental_survivors` / `build_trend_map`、L3 `valuation_service.get_pe_name_maps`（估值／名稱）、L3 `shortage_screener_service.run_shortage_scan`、L3 `rs_leader_service.run_rs_leader_scan`、L3 `allocation_service.get_macro_regime`（空頭濾網）；因子命中片語走 L5 純函式 `tab_stock_picker.summarize_factor_hits()` |
| 葉2 熱力圖 | 產業漲跌熱力圖 | L3 `sector_heatmap_service.get_sector_heatmap_view` → L4 `ui.render.sector_heatmap_render.build_sector_treemap`（純繪圖）；類股宇宙與口徑常數走 L0 `shared/sector_heatmap.py` |
| 葉2 泡泡圖 | 三大法人資金流向泡泡圖 | L3 `sector_flow_service.get_sector_flow_view` → L4 `ui.render.sector_flow_render.build_sector_flow_figure`（純繪圖） |
| 葉2 口徑揭露 | 三軸口徑 caption | **常駐，不隨狀態消失**；視窗長度（X／Y／泡泡）一律讀 L0 常數 `WINDOW_X` / `WINDOW_Y_RECENT` / `WINDOW_Y_PRIOR` / `WINDOW_SIZE` / `WINDOW_Y_MIN_DAYS`，**畫面上不寫死 5／5／20** |

**排名邏輯不在本頁**：一律走 L3 `get_ranked_picks()`——那是「畫面 / 每月凍結 / MCP / 推播」
四處的**同源入口**（該函式 docstring 明文）。本檔**不自己排序、不自己算百分位、
不自己決定哪些檔進榜**。

### §17.2 四態對映 —— 一律走 L0 `shared/ui_state.py`，**本頁不自建狀態**

| 線框態 | `shared/ui_state.py` | 判定來源 |
|---|---|---|
| 灰態（還沒選） | `UI_IDLE` | gate 旗標為 False（見下） |
| 灰態（選了、跑完、**0 檔**） | `UI_EMPTY` | **這是一個有效的結果**，不是故障、也不是還沒跑 |
| 未接線 | `UI_UNWIRED` | 本頁目前無此態（熱力圖、估值皆已接線）；若日後再有未接線項，規則為 `wired=False` 先判，與請求與否無關 |
| 紅態（真故障） | `UI_FAILED` | 呼叫拋例外／來源回錯，畫面保留 `repr(e)` |
| （正常） | `UI_LIVE` | — |

**`requested=` 的兩個 gate（一個都不是從資料反推）**：

1. **選股結果** ← `SS_APPLIED_SCREEN in session_state`（`"_p02_applied_screen"`）。
   那個 key **只有** `_render_screen_form()` 的 submit 分支會寫。
   ⚠️ **不是** `bool(cands_df)`、**不是** `not df.empty`、**不是** `len(rows) > 0` ——
   那三種都分不出「還沒選」與「選了但 0 檔」。
2. **板塊地圖** ← `session_state[SS_MAP_REQUESTED]`（`"_p02_map_requested"`），
   只有「🗺️ 載入板塊地圖」那顆 `st.button` 的分支會寫。
3. 熱力圖與估值都已接線，本頁目前沒有 `wired=False` 的卡；熱力圖的 gate 就是上面第 2 條 `SS_MAP_REQUESTED`。

⚠️ **`requested=False` 時本頁一行 L3 都不呼叫。**

### §17.3 已接線項目與仍有效的防呆義務

本頁目前**沒有未接線的卡**：

1. **產業熱力圖**：L3 `sector_heatmap_service.get_sector_heatmap_view` → L4 `sector_heatmap_render.build_sector_treemap`，類股宇宙在 L0 `shared/sector_heatmap.py`；本頁不重用舊 `etf_render.render_sector_heatmap()` 的 widget key（`heatmap_market`／`heatmap_period`／`heatmap_refresh`／`heatmap_load`／`heatmap_loaded`；`heatmap_loaded` 是跨 rerun 存活的 session 旗標，共用會互相污染）。
2. **估值（本益比）因子與「名稱」欄**：L3 `valuation_service.get_pe_name_maps` 供 `get_ranked_picks(pe_map=, name_map=)`。

**⭐ 本頁特有判準：勾了的因子沒拿到輸入，不靜默降級。** 勾了估值而估值輸入取不到（拋例外或上市／上櫃任一邊沒給）→ 結果卡轉紅「選股中止」，不得讓使用者以為他勾的條件生效了；部分覆蓋由 L3「因子實際覆蓋：估值分 N/M」揭露；沒勾估值時缺料只在 facts 講（只影響「名稱」欄），不轉紅。

### §17.4 該頁特有的三個判準

1. **`st.download_button`（CSV）與 `st.button`（🗺️ 載入板塊地圖）一律在 `st.form` 外。**
   線框 F11：form 內放 `st.button` 實跑即拋 `StreamlitAPIException`（不是風格問題，是會炸）。
2. **空結果不得冒充綠燈，反方向也擋。** 本檔**沒有任何一處**把「0 檔」寫成 live
   （`Card.__post_init__` 也擋著：非 live 不准帶結論文字）；把「還沒選」畫成紅色錯誤則是
   捏造一個不存在的故障（`PROJECT_RULES.md` 第 40 節 §1.A 第 4 點）。
3. **口徑揭露常駐。** 「X＝近 N 日累計淨流入／Y＝動能變化／泡泡＝近 M 日淨額規模、
   **面積不等於權重**」不隨狀態消失 —— 使用者看圖之前就該知道這張圖在量什麼；
   交易日不足的板塊**不硬塞象限位置**，另行列名。

### §17.5 已知未解（**不得當成已完成**）

1. **`live` 態只在沙箱用替身驗過**（無外網、FinMind SDK 未安裝）；**真實部署未實測**。
2. **`shared/ia_nav.py` 缺本頁的 `ACTION_*` / `LEAF_*` 登錄** → 葉名與按鈕字串就地定義，
   **跨頁 SSOT 仍缺**（頁 2~5 同一項）。
3. **`_ui_kit.single_submit_form()` 只吃一組 `st.radio`** → 本頁就地實作 `_render_screen_form()`，
   **未改共用層**（頁 3 同病，兩支會漂移）。
4. 頁名單一來源：頁名由 `app.py` 讀 `ia_nav.PAGE_LABELS`，且 `_IA_VIEWS` 與 `PAGE_LABELS` 對不起來即 `RuntimeError`（Fail Loud）。
5. **線框 N6 改名**：本頁按鈕是「🗺️ 載入板塊地圖」；舊「🗺️ 載入產業熱力圖」仍保留在 `etf_render.py`（舊頁籤，凍結不改）。新 UI 文案一律指「🗺️ 載入板塊地圖」。

---

## §18 IA v2 第 3 頁「🔬 查一檔」畫面規格（`src/ui/views/page_inspect.py`，2026-09-07）

> **規格出處**：`docs/wireframes/stock_ia_v1.html` 的 `PAGES[2]`（`id='inspect'`）。
> 落地檔案與分層見 `ARCHITECTURE.md §0.13`。
> **單一職責**（線框 `job` 原文）：**一個代碼進去，一份判決出來 —— 系統判型，
> 然後走兩套完全不同的明細。**
>
> ✅ **本頁屬 Legacy New UI**（`?legacy=1` 側欄可達；預設模式併入 🎯 標的，`ia_nav4.MERGED_VIEWS`）。⚠️ **「🔬 查一檔」與既有「🔬 選股」emoji 相同、
> 名稱不同 —— 兩個都保留，是雙軌並存期的刻意並存，不是漏改。** 新頁是「一個代碼進去，
> 一份判決出來」；舊群組是「篩一批出來」。**不得合併、也不得為了看起來不重複而改名**
> （改名會動到既有頁籤，違反客戶定版）。

### §18.1 兩葉結構與各區出處

| 葉 | 葉名常數 | 內容 |
|---|---|---|
| 葉1 | `LEAF_SINGLE_TITLE`＝「單檔診斷（個股／ETF/unknown 三分支）」 | 輸入表單＋判型 → **三條分支** → 判決卡 ＋ 明細 |
| 葉2 | `LEAF_BATCH_TITLE`＝「多檔比較（可混貼）」 | 批次表單 → 批次評分表 → 下鑽 |

| 區（對應線框 7 個 block） | 落點 | 出處 |
|---|---|---|
| 輸入表單 ＋ 判型結果 | `_render_ticker_form()` ＋ `build_kind_card()` | L2 純函式 `compute.etf.asset_lag.classify_asset_kind` / `pick_benchmark`（零 I/O） |
| 葉1-A 個股判決卡（3 欄） | 健康度／估值／籌碼 | 健康度：L3 `dividend_station_service.fetch_metrics(t, 'stock')`；估值（357）：L3 `valuation_service.get_stock_dividends` ＋ L2 `calc_dividend_yield_357`；籌碼：L3 `stock_chips_service.get_chips_readout`（含異常值徽章） |
| 葉1-A 個股明細（七段） | `build_detail_card()` | **未接線**，七段名見 `STOCK_DETAIL_SECTIONS`（§18.3） |
| 葉1-A 💰 獲利能力診斷 | `build_profit_cards()`，線框 `st.columns(5)` → **3 欄 × 2 排** | L3 `stock_grp_service.get_financial_statements` → L3 `financial_health_engine.analyze_financial_health` 的 `profitability_module`；門檻住 L0 `shared/financial_health_thresholds.py`，**本頁只讀 Status 字串** |
| 葉1-B ETF 判決卡 ＋ 明細 | 折溢價／配息／追蹤・同儕 ＋ 明細卡 | L3 `fetch_metrics(t, 'etf')`；**ETF 明細七段未接線** |
| 葉1-C unknown | `build_unknown_card()` | 見 §18.4（**本頁最重要的判準**） |
| 葉2 多檔比較 | `_render_batch_form()` ＋ `build_batch_card()` | 同上 L3；**下鑽零額外 L3 呼叫**（讀已算完的那一份） |

**取數唯一規則是「一律走 L3」**（判型例外走 L2 純函式）。
⚠️ **判型的 L2 late import 是刻意的、不是懶惰**：實測（量測日 2026-12-10；2026-09-07 舊量為 33 個）
`import src.compute.etf.asset_lag` 會連帶拉進 **pandas / requests / yfinance / streamlit
＋ 30 個 `src.*` 模組**（計法：新行程 import 前後 `sys.modules` 差集、不含根 `src`、含套件節點與 `asset_lag` 本身）（含 `src.data.core.data_loader`）——
放在 module level 會讓「打開這一頁」的故障半徑等於整條資料層。

### §18.2 四態對映 —— **四種「沒有結果」絕不可混**

```
還沒輸入代碼         → UI_IDLE    （灰。還沒有人叫過）
輸入了、查無此代碼   → UI_EMPTY   （灰。這是一個有效的結果）
判不出是個股還是 ETF → UI_NOT_APPLICABLE（由 UI_EMPTY + MISS_NOT_APPLICABLE 判得，灰。再按幾次都一樣；見 §18.4）
上游掛了             → UI_FAILED  （紅。唯一准用紅色的狀態）
```

**`requested=` 的兩個 gate**：葉1 全部區塊 ← `SS_APPLIED_TICKER`（`"_p03_applied_ticker"`）；
葉2 批次表 ← `SS_APPLIED_BATCH`。兩個 key **各自只有對應 form 的 submit 分支會寫**。

⚠️ **下游 gate 多帶一個條件：「判型判成這一支才算有人叫過它」。**
使用者輸入 `00878` 時，**沒有任何人要求過個股財報** —— 個股那三格的正確狀態是
**`idle` 不是 `empty`**。

⚠️ **本頁沒有任何一格會判 `UI_DEGRADED`**，這是刻意的：上游沒有回傳任何「門檻已失準」的
訊號，硬湊一個等於捏造一種使用者無從查證的狀態。線框葉1-A 的 `degradedCells`
（「趨勢因子無 MA，不計入」）描述的是**接線後**的樣子 —— 那一格（K 線＋均線）在本頁是
`unwired`，**沒有 MA 可以「不計入」**。

### §18.3 未接線兩項與「去哪補」

（個股「估值（357）」與「籌碼」已接線：L3 `valuation_service.get_stock_dividends` 與 `stock_chips_service.get_chips_readout`。**仍有效的防呆**：個股 357 **不得**拿 `etf_grp_compare_service.get_etf_dividends()`（ETF 用的 pass-through）頂替——那是替上游宣稱一件它沒說的事；測試以 AST 釘死此拒絕。）

1. ⛔ **葉1-A 明細其餘七段**（K 線＋均線／357 河流圖／財報領先指標／VCP・布林／月營收／
   什麼時候買賣／心理檢查）。**只有 💰 獲利能力診斷這一段接上了。** 其餘七段的現行實作是
   `src/ui/tabs/stock_sections/section_*.py`，每一支都直接 import L1 並自帶 widget key／session 旗標，在本頁再掛一次會讓跨頁存活的 session 旗標互相污染（同輪撞 ID 的舊理由已不成立，見 `page_inspect.DETAIL_WHY`）。
2. ⛔ **葉1-B ETF 明細七段**（淨值 vs 市價／折溢價帶／配息紀錄與以息養股／成分股與集中度／
   同儕 7 維／標準差買賣帶／破發檢查）。同上。

⚠️ **線框對葉1-B 的紅隊註記**：「與個股分支**重疊近零**（13 個個股概念在 ETF 頁 0 命中、
6 個 ETF 概念在個股頁 0 命中）—— **合併的是入口與骨架，不是內容**。」
本頁照這句寫：骨架（form／判型／3 欄判決卡／單欄堆疊明細）兩支共用，
**每一張卡的 label 與 facts 全部換掉，沒有一個欄位是兩邊共用的**。

### §18.4 ⭐ **unknown 是灰態，不是紅態**（本頁最容易寫錯、而且錯了最像對的地方）

線框葉1-C 的 `n` 欄原文就是「**第三條路 · 不是紅態**」。落地為
**`MISS_NOT_APPLICABLE` → `UI_NOT_APPLICABLE`（灰；由 `classify_ui_state(requested=True, has_value=False, reason=MISS_NOT_APPLICABLE)` 判得）**：

- **不是 `failed`** —— 判型本身是好的，只是誠實說判不出來。`classify_asset_kind` 對
  美股／指數／興櫃／打錯的代碼一律回 `unknown`，那是**這個輸入不在本站的射程內**，
  不是「本站壞了」。
- **不是 `unwired`** —— 它接了，而且正常運作。
- **不是 `idle`** —— 使用者確實叫過了。

**文案**（線框原文落地）：「**無法判定這是個股還是 ETF** —— 已停在這裡，沒有替你猜」／
「非台股代號…依 §4.6 不猜，**這不是故障，重按一百次也是同一個答案**」／
「確認代碼；或在表單把判型改成強制個股／ETF」。

⭐ **並且釘住：`is_resolved` 不得寫成 `bool(kind)`。**
`unknown` 是一個**非空字串**（L2 的 `ASSET_UNKNOWN`），拿它當「有值」會把
**「判不出來」畫成綠燈** —— 那正是線框葉1-C 要防的「把 unknown 塞進另外兩態」。
落地為 `is_resolved = self.is_stock or self.is_etf`，守衛
`tests/test_p03_inspect_view.py::TestThreeBranchesOfClassification`。

**判型可手動覆寫（線框 F4，不是裝飾）**：理由是 repo 已記錄的同型事故 ——
`station_cards.py` 記著「型別大小寫打錯一個字母 → **可信度虛高到 100% 並打開巡航 gate**」。
故表單有一個「判型」下拉（自動／個股／ETF），判決卡的 facts **永遠**顯示
「系統判的是什麼」與「這一輪實際用的是什麼」兩列，覆寫時兩列會不同。

### §18.5 已知未解（**不得當成已完成**）

1. **線框那 14 段明細，本頁一段都沒畫**（§18.3 的 2 項：個股七段、ETF 七段）。
2. **期間與 6 個 MA 是「記錄了但沒人用」** —— K 線未接線；已在常駐 caption 明講
   「調了不會有效」，但這仍是一組目前無下游的控制項。
3. **`fetch_metrics` 的個股／ETF 不對稱未抹平**：ETF 拿不到日線 → L3 raise → 三格同時紅；
   個股是 best-effort → 灰。**照實透傳**（抹平＝替其中一邊宣稱它沒說的話），
   但與線框 `errCells` 畫的「折溢價🔴／配息🟢」形狀不同；L3 `fetch_metrics(failed=)` 已能回報抓取失敗的腿，UI 是否已拆三格待複驗。
4. **未在真部署驗過**：沙箱無外網，`live` 路徑用假 L3 注入驗。真實 FinMind／yfinance
   回來的欄位形狀（尤其 `mj_grade` 字面、`etf_quality["stars"]` 型別）**沒有實測過**。
5. **`_cell()` 缺值判定依 `_no_ai_profitability` 原始碼推得，未窮舉 L3 所有可能的 Status 字面**；
   對面新增詞彙時本頁會畫成「有數字、無結論標籤」（已為此加測試），不會變紅也不會冒充綠。（NV：未驗證）
6. **冷啟動預覽用個股欄位**（未判型前顯示個股三格 idle）是實作組的判斷，**非線框明文指定**。（NV：未驗證）
7. **MA 5 與 100 在 L0 無 SSOT**（`config.py` 只有 20／60／120／240），寫成具名常數並就地標明，
   **沒有假裝它們有出處**。
8. **批次每次 rerun 會重跑 L3**（同頁 2 既有模式，靠 L1 內部 cache）。（NV：未驗證）
9. **`_ui_kit.single_submit_form()` 只吃 radio** → 本頁就地實作兩支表單，未改共用層。
10. **`shared/ia_nav.py` 缺本頁 `ACTION_*` / `LEAF_*`**。
11. **測試是護欄不是證明。**

---

## §19 IA v2 第 4 頁「💼 我的持股」畫面規格（`src/ui/views/page_hold.py`，2026-09-07）

> **規格出處**：`docs/wireframes/stock_ia_v1.html` 的 `PAGES[3]`（`id='hold'`）。
> 落地檔案與分層見 `ARCHITECTURE.md §0.13`。
> **單一職責**（線框 `job` 原文）：**我已經持有的，該加、該換、該減。**
>
> ✅ **本頁屬 Legacy New UI，預設四頁導覽的 🛡️ 持股即掛本頁**（`ia_nav4.P4_HOLD`）。⚠️ **「💼 我的持股」（新 IA v2）與既有
> 「💼 我的持股戰情室」（舊 7 頁籤）emoji 相同、名稱高度相似 —— 兩個都保留，
> 是雙軌並存期的刻意並存，不是漏改。** 新頁是 IA v2 的版面層（多數區塊已接線，餘見 §19.3）；舊頁是**既有實作**
> （`etf_tab_dividend_station.py`，線上已在跑的完整功能）。**不得合併、不得改名。**
> （New UI2 五頁導覽現行＝R7 §2，見 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`；本頁不屬 UI2 五頁。）
>
> ⚠️ **本頁讀使用者資產（Google Sheets 持股帳本），一律唯讀**（Sheet 綁定／選定的設定入口在 `page_me`，見 `ia_nav.SECTION_ME_*`）。

### §19.0 ⭐ 唯讀四道保證（**不是宣告，是機械擋**）

本頁多一條前三頁沒有的鐵律：**一律唯讀。不寫入、不刪除、不改動任何一列持股。**
落實方式四道，**缺一道就只剩自律**：

| # | 保證 | 落地方式 |
|---|---|---|
| 1 | **AST 白名單** | 本頁可以呼叫的 L3 符號是一張白名單，**名單外的 `from src.services… import` 即 CI 紅燈**。皆為讀取型 L3、純函式或常數（不含任何寫入路徑），並在各自 docstring 自陳唯讀（`gemini_call` 是唯一會花錢的一支，見 §19.3 ⑦） |
| 2 | **AST 黑名單** | `save_portfolio` / `delete_portfolio` / `save_stock_watchlist` / `add_to_stock_watchlist` / `create_new_sheet` / `rename_sheet` / `append_forward_test_picks` / `register_cap` / `apply_vix_veto`…**一個識別字都不准出現**（實碼零命中；docstring 內的提及不算） |
| 3 | **憑證結構性隔離** | `BindingReadout` **沒有 `sheet_id` 欄位**（測試斷言），`load_binding()` 實碼裡連這個字都不出現 —— **讀了就有機會漏出去**。畫面只回答「有沒有綁」這個布林 |
| 4 | **寫入型功能一律 `unwired`** | 觀察清單管理的 `why` 用 `READONLY_WHY`（「本質是寫入，本頁不做」），**不得**寫成「缺 L3」（舊 `HOLDINGS_WHY`／`MISSING_L3_WRAPPER_WHY` 已刪，`TestUnwiredStaysUnwired` 釘住它們不得復活）—— 混了等於**騙人說「補一支 L3 就會有」**；「Sheet 選擇」用 `PICK_SHEET_WHY`（指向 👤 我的，選 Sheet 不是改 Sheet 內容） |

守衛：`tests/test_p04_hold_view.py::TestReadOnly` ＋ `::TestHoldingsServiceIsReadOnly`。

⚠️ **一個已揭露的例外**（「唯讀」這種全稱句不該有沒講出來的例外，`PROJECT_RULES.md` 第 37.3 節 規則 6）：
`allocation_service.get_allocation()` 會寫 `st.session_state` 的**兩個記憶化快取鍵**。
那是 session 內的計算快取，**不碰 Google Sheets、不碰任何使用者資產**，且寫入發生在 L3 內部。

### §19.1 兩葉結構與各區出處

| 葉 | 葉名常數 | 內容 |
|---|---|---|
| 葉1 | `LEAF_WARROOM_TITLE`＝「戰情室（1️⃣~6️⃣ ＋ 80/20 配置偏離）」（常量字面，`page_hold.py:454`） | ①~⑦（區號；標題「1~6＋80/20」與區號 ①~⑦ 為兩套計法，逐區對映未核＝NV，待 A1） |
| 葉2 | `LEAF_SETUP_TITLE`＝「組合設定（＝組合管理＋Sheet 綁定）」 | 表單（唯一的 `st.form`）＋ 綁定兩張卡 ＋ 持股列預覽 ＋ 未接線兩項 |

| 區 | 內容 | 出處 |
|---|---|---|
| ① 結論三張卡 | 該做什麼／訊號可信度／需要處理 | L3 `dividend_station_service.build_station_digest` ＋ `compute_portfolio_totals`；可信度分母走 L4 `station_cards.aggregate_judged` / `tally_states`（**與既有戰情室同一把尺**；分母＝適用判定的燈格數（逐格計；排除結構不適用與依規格不出等級者），**不是** §16.3 的恆 16——同名「訊號可信度」兩處分母不同、不可互引；逐式核實＝NV，待 A1） |
| ② 同一個名詞，兩套刻度 | **常駐揭露、非摺疊** | L0 `shared/station_specs.py`（純常數，零 I/O） |
| ③ 戰情表（燈牆 ＋ VIX） | 235 加碼燈 / 3-3-3 / 健檢四盞 | L3 `get_station_rows` / `fetch_vix`；燈牆渲染走 L4 `station_cards.render_light_wall` / `render_legend` |
| ④ 換股建議 | 換出（體質轉弱）→ 換入（來自觀察清單）＋ 已套用總經位階 | L3 `get_switch_in_candidates` ＋ `build_switch_advice` ＋ `get_station_macro` |
| ⑤ 80/20 配置偏離 ＋ 衛星停利 | 核心／衛星偏離、停利觸發 | L3 `build_station_digest`（內含 `compute_allocation_split` ＋ `flag_take_profit`）；目標與門檻讀 L0 `shared/dividend_station_thresholds.py`，**本頁不寫死任何一個數字** |
| ⑥ 組合深度分析 | 再平衡・核心／衛星・壓力測試・VaR・配息現金流・葡萄串領息（**3 欄 × 2 排，不是 `columns(6)`**） | 核心／衛星、壓力測試、VaR、配息現金流已接線（L3 `portfolio_deep_service`）；再平衡、葡萄串領息未接線（§19.3） |
| ⑦ AI 戰情總結 | 唯一推播出口 | 已接線：L3 `build_station_digest`→`build_summary_prompt`→`build_ai_summary`，`gemini_call` 注入；**按鈕當次回傳才打付費 AI**（§19.3） |
| 葉2 | 表單／綁定／持股列預覽／Sheet 選擇／觀察清單管理 | L3 `portfolio_binding_service.get_binding_state`；**持股清單走本批新增的 L3 `holdings_service.get_holdings`** |

**建議持股水位一律走 L3 `allocation_service.get_allocation()` 動態取**
（守衛 `TestNoHardcodedPositionPct`：畫面上不得寫死任何一個 % 數字）。

### §19.2 四態對映 —— ⭐ **三種「沒有持股」絕不可混**

```
還沒按 🚀（或選了「只讀市場端」）        → UI_IDLE    灰。還沒有人叫過。
讀了，發現你還沒綁 Sheet                → UI_EMPTY   灰。有效結果，不是故障。
讀了，綁到了，但那本 Sheet 一本組合都沒有 → UI_EMPTY   灰。與上一條**不是同一件事**。
讀了，Google 那端掛了                   → UI_FAILED  紅。唯一准用紅色的狀態。
```

⭐ **「空的組合」是有效結果，不是故障。** 一個剛註冊、還沒填任何一列的使用者，
看到的應該是「你的 Sheet 綁好了，只是還沒有內容」，**不是一片紅色的錯誤**。
把它畫成紅色＝ v3 §02 前半句要杜絕的「假性錯誤滿版」，而且會讓**真的**壞掉那一次沒有人看得見。

⚠️ **這裡有意識地偏離線框**：線框葉2 的 `err` 把「已綁定但讀不到任何持股列」整塊畫成 🔴
並把「可能是空表」列為原因；**本實作把空表拆出來走灰**，只有真讀不到走紅。

⭐ **「還沒綁」與「綁了但空」也不可混** —— 前者要你去綁，後者要你去填，**指路句完全不同**。
結構性解法：**拆成兩張卡**（`build_binding_card` 判「有沒有綁」、`build_portfolio_count_card`
判「綁到的那本裡有幾本組合」），**沒有任何一格需要同時代表兩件事**。沒綁時第二張卡是 `idle`
—— 這與 L3 契約對齊：`BindingState.portfolio_count=None` 的註解寫著「未知；**不腦補 0**」。

**`requested=` 的兩個 gate ＋ 一個「不需要 gate」**：

1. **戰情室全部區塊 ＋ 葉2 持股列預覽** ← `SS_APPLIED_HOLD in session_state`
   （`"_p04_applied_hold"`，只有 `_ui_kit.single_submit_form()` 的 submit 分支會寫）。
2. **綁定狀態那兩張卡** ← 上面那個 gate **並且**使用者這一輪選了「連 Google Sheet 綁定狀態
   一起讀」。**選「只讀市場端」時本頁真的不會發那一次網路呼叫。**
3. **② 兩套刻度是常駐的**，輸入是 L0 的 `@dataclass(frozen=True)` 常數表、**零取數**，
   故傳**字面 `True`** —— 那是**陳述**「這個揭露永遠開著」，不是恆真式。
   （恆真式的問題不在於它恆真，而在於它**假裝自己在判斷**。）

⚠️ **本頁會判 `UI_DEGRADED` 的有三處（② 兩套刻度；⑥ 壓力測試與 VaR；⑥ 配息現金流），都不是硬湊的；以下先說 ②（⑥ 兩處的判定依據本節尚未逐項說明＝NV，待 A1 實讀補）**：它直接讀 L0
`station_specs` 的 `discriminative` 旗標。實測（量測日 2026-12-10 重核，2026-09-07 同）`KEY_STOCK_TREND`
（財報趨勢）標了 `discriminative=False`，而那盞燈正是本頁個股「健檢」欄的輸入之一 ——
**所以本頁這一側的刻度確實有一個已失準的輸入**。旗標若被改回 `True`，這張卡會**自己**變回 live。

### §19.3 未接線四項與「去哪補」（**各自卡在不同地方，不共用同一句**）

1. **⑥ 再平衡**：缺的**不是 L3 wrapper**（`portfolio_deep_service` 已在），是**目標權重**——持股帳本只有 `name/ticker/lots/avg_price/updated_at`，沒有目標比例；L2 `evaluate_rebalance_gate` 無目標時判「⚪ 無法判定」，拿現況當目標只會得到 0.0% 偏離（那不是「已平衡」而是「沒算」）。**不得**改用 `compute.strategy.portfolio_manager.CoreSatelliteManager` 頂替（它的核心比例依 regime 0.60~0.85，與本頁 L0 80/20 互相矛盾）。要讓使用者填目標比例＝新增畫面元件，須先出線框草稿（`PROJECT_RULES.md` 第 38.5 節 A-8）。
2. **⑥ 葡萄串領息**：實作在 L5 `tabs.grape_ladder` 且自帶寫死的 widget key／session 旗標，再掛一次會互相污染。
3. **葉2 Sheet 選擇**：選 Sheet／選組合集中在「👤 我的」（本頁不另放一份）。
4. **葉2 觀察清單管理**：本質是**寫入**，本頁一律唯讀（缺授權，不是缺 L3）。

**已接線**：⑥ 壓力測試／VaR／配息現金流走 L3 `portfolio_deep_service`——「張→股→元」換算只住在該檔 `_lot_to_shares()`（本頁一個乘法都沒有；`PROJECT_RULES.md` 第 40 節 §4.1 漏乘＝1000 倍低估）；配息現金流一律 `marginal_rate=None`，卡面**必須**講「不含綜所稅」。
**⑦ AI 戰情總結已接線**：gate 是 `st.button()` 的**當次回傳值**，**不會**用自動生成繞過那顆鈕（每次 rerun 都打付費 AI 比少一顆鈕嚴重得多）；結果不存 session（按一次生成一次，畫面上講明）。

### §19.4 ⭐ ④ 換入候選**必須**帶 `exclude=已持有代號`

`get_switch_in_candidates()` 需要 `exclude=`。**少了它，L3 會從全市場挑，
於是畫面會叫使用者買他已經持有的股票** —— 那不是「降級的建議」，是**錯的建議**。
故在持股清單接上之前，④ **刻意整塊不出，一半都不出**；接上之後才解禁並傳入 `exclude`。

配套：L3 `holdings_service` **會去重** —— 同一檔同時出現在 Portfolio（held）與 Watchlist（觀察）時
**只留 held 那一列**，比對走 L0 `normalize_ticker()`（去 `.TW` / `.TWO` 再比），
否則 `2330` 與 `2330.TW` 會被當兩檔、`exclude` 就會漏掉一個。

**`holdings_service` 的 §1 Fail Loud 切法**（兩半不同待遇，理由不是潔癖）：

- **投資組合（真正持有的部位）讀取失敗 → `raise`。** 80/20 偏離、未實現損益、停利判定的
  **分母都是整份清單**，少一半算出來的百分比**看起來完全正常、實際上是錯的**。
- **觀察清單（還沒買的候選）讀取失敗 → 不 raise，記在 `watchlist_error`。**
  它不進任何金額計算，只影響「換入優先從觀察清單挑」；為它把整頁變紅＝把「一格壞」放大成
  「整頁壞」。⚠️ **但不可被靜默吞掉** —— 呼叫端拿得到 `watchlist_error`，**必須顯示**。
- **沒有綁 Sheet ≠ 失敗** → 回 `bound=False` ＋ 空清單，由呼叫端畫成灰的「你還沒綁」。

⚠️ **顯式傳 `sheet_id=`**：L1 讀取函式是 `@st.cache_data(ttl=TTL_15MIN)`；SEC-1 起快取鍵含「實際呼叫 Google 的身分＋實際 sheet_id」（`sheet_id=None` 先解析），不再有跨 Sheet 張冠李戴。`holdings_service` 仍**每次呼叫都顯式帶 `sheet_id=`**（讀哪一本由 caller 說清楚，不靠 L1 猜）。

### §19.5 兩條渲染／gate 不變式（防重犯）

1. **`count_gate`**：整支 L3 拋例外時，第二張卡若拿到 `requested=False` ＋ `error`，
   L0 會當場 `ValueError` → **一張該畫的紅卡變成整頁未捕捉例外**。
   已改 `count_gate = count_requested or (requested and error)` ＋ 回歸測試。
2. **渲染順序**：表單在葉2、gate 被葉1 消費，而 `st.tabs` 兩葉**同輪都跑** →
   葉1 先跑會讀到寫入**前**的 session，按了鈕戰情室仍顯示「尚未執行」且不會自動 rerun。
   已改為「先把表單畫進葉2 容器 → 再畫葉1 → 回葉2 畫下半」，AST 測試釘住此順序
   （`TestFormRunsBeforeItsConsumers`），AppTest 實跑驗證 submit 後「尚未執行」確實消失。

### §19.6 已知未解（**不得當成已完成**）

1. ⭐ **`live` 態沒有實機驗過** —— 沙箱無 Google 憑證、proxy 對 Yahoo 回 403。
   實跑到的只有 idle／empty／failed／unwired／degraded；「真的綁到一本 Sheet」
   「真的拿到 VIX 數字」「真的拿到總經位階」三種 `live` 畫面**未實測**。
2. ⭐ **送出後每次 rerun 會重跑整段編排** —— 本頁**不得**存 session（測試禁止），
   網路層由 L1 `@st.cache_data` 擋住，**逐檔純運算會重算**。既有 🏦 ETF ›存股戰情室 是靠
   自己存 session 避開的。**這是已知代價，不是沒想到；沙箱量不到實際延遲。**
3. **唯讀保證只證到本檔的靜態文字** —— AST 白／黑名單證明「本檔沒有任何一條通往寫入面的路」，
   **不能**證明那幾支 L3 執行時絕不寫東西。讀過其 docstring 自陳「純讀不寫」，
   但**沒有逐行追進 L1 驗證**。
4. **「`src/services/` 沒有任何一支回傳持股清單」的結論是單組窮舉**（AUD-5 稽核組），
   **未經第二組複驗**。`holdings_service` 的存在**不依賴它成立**。
5. **「單一持股」邊界跑不到**（跑的是最接近的 `portfolio_count == 1`）。（NV：未驗證）
6. **② 判 degraded 的推導鏈是單組讀碼得到的**（`KEY_STOCK_TREND.discriminative=False`
   是實測，但「它影響本頁健檢欄」那條鏈**未經第二組複驗**）。旗標翻面時卡會自己變回 live，
   故錯了也不會寫死一個假 degraded。
7. **`st.tabs` 容器重複進入只在 AppTest 驗過，未在真瀏覽器驗。**
8. **「兩套刻度」的兩句 prose 在本頁與頁 5 各有一份**（漂移風險；正解是 L0
   `station_specs` 補 `scale_shape` 欄位）。
9. **`shared/ia_nav.py` 只收本頁兩個分區（`SECTION_HOLD_WARROOM`／`SECTION_HOLD_PORTFOLIO_SETUP`）**，本頁按鈕字串（🚀 跑存股戰情室、⚡ 生成 AI 總結…）與完整葉名仍就地定義，跨頁 SSOT 未補。

---

## §20 IA v2 第 5 頁「📖 憑什麼」畫面規格（`src/ui/views/page_why.py`，2026-09-07）

> **規格出處**：`docs/wireframes/stock_ia_v1.html` 的 `PAGES[4]`（`id='why'`）。
> 落地檔案與分層見 `ARCHITECTURE.md §0.13`。
> **單一職責**（線框 `job` 原文）：**解釋數字怎麼來、資料新不新鮮、以及直接問。**
>
> ✅ **本頁屬 Legacy New UI**（`?legacy=1` 的 D2 側欄可達，預設四頁導覽不含本頁；`ia_nav4.LEGACY_ONLY_VIEWS`）。⚠️ **本頁與三個既有頁籤功能重疊，
> 全部刻意並存、不合併不改名**：既有「🔧 工具箱」底下的 **🔎 資料診斷** 與 **📚 教學**、
> 以及頂層最後的 **🧬 AI 問答**。新頁把這三塊收成一頁三葉。
> ⚠️ 葉3 與既有 🧬 AI 問答**走同一支 L3**（`services/ai_qa_service.run_agent`），
> 差別在**動線與 session key，不是取數來源不同**；葉2 與既有 🔎 資料診斷是
> **兩套不同實作、讀的來源部分重疊，誰也不是誰的 wrapper**。
> （New UI2 五頁導覽現行＝R7 §2，見 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`；本頁不屬 UI2 五頁。）
>
> ⭐ **這頁是全站四態紀律的示範頁。**

### §20.0 ⭐ 四道防假綠燈（本頁的存在理由）

本頁的職責就是「**誠實報告哪些源是壞的**」。也就是說：
**一個源取不到，那張卡必須顯示它取不到 —— 不是跳過不畫、也不是畫成綠色。**

| # | 防線 | 落地方式 |
|---|---|---|
| 1 | **只有 `last_status == 'ok'` 能變 live** | 認不得的字面值一律走**紅**，**不 fallback 成綠、也不成灰**。守衛跑 8 種輸入（含 `'OK'` / `'success'` / 空字串）：`TestNoFakeGreenLight` |
| 2 | ⭐ **形狀怪的那一列照畫成紅，不跳過** | 實作組自審時從「跳過並 log」改掉 —— **跳過就是本頁最隱形的那種假綠燈** |
| 3 | ⭐ **量不到的來源具名畫出來** | 這面牆只看得到掛了 `@monitored` 的 fetcher，而 **FinMind 額度量不到**（FRED、TWSE 已各掛一支 `@monitored`，但單位是 fetcher 不是來源）—— 不畫的話畫面會是**滿版綠**。故把量不到的來源（目前是 FinMind 額度）**具名畫成「未接線」灰卡**，機制保留給日後任何量不到的來源。守衛 `TestUnmeasuredSourcesAreVisible`；線框示意的 `62%` **明文禁止出現在真畫面**（有守衛） |
| 4 | **常駐涵蓋率揭露** | 牆下方一段**常駐** `COVERAGE_DISCLOSURE`，明說「**這面牆上沒有紅燈，不等於全站都好**」。AST 確認它**沒有被包進任何 `if`** |

### §20.1 **三葉**結構與各區出處（五頁裡唯一的三葉頁）

| 葉 | 葉名常數 | 內容 | gate |
|---|---|---|---|
| 葉1 | `LEAF_EDU_TITLE`＝「教學」 | 紅綠燈怎麼判・門檻出處・健康評分六因子・**兩套「健康度」刻度的差別** | **靜態·無 gate**（線框：「這頁沒有灰態」） |
| 葉2 | `LEAF_DATA_HEALTH_TITLE`＝「資料體檢」 | 使用者版**常駐 3 欄燈牆** ＋ 工程師版摺疊 | 工程師版＝**1 個 checkbox 全有全無、不加 form** |
| 葉3 | `LEAF_QA_TITLE`＝「AI 問答」 | `st.chat_input` | **天然 gate**（送出即 submit） |

| 區 | 出處 |
|---|---|
| 來源健康（葉2 使用者版 ＋ 工程師版 Fetcher 監控） | **L0** `shared.fetch_monitor.get_monitor_registry()` —— 純 in-process dict，**零 I/O、零網路** |
| 燈號規格（葉1 門檻表 ＋ 葉2 未接線／已失準卡） | **L0** `shared/macro_buckets.py`（`BUCKET_DANGER_SPECS` / `REFERENCE_TREND_SPECS`）＋ `shared/station_specs.py`（`STATION_SPECS`）。`unwired_reason` / `degraded_reason` / `no_level_reason` **原文透傳**（線框 note 明文要求「直接讀自 SSOT」） |
| 葉3 AI 問答 | **L3** `services.app_ai_service.get_gemini_api_key` ＋ `services.ai_qa_service.run_agent` |

⚠️ **為什麼葉1／葉2 走 L0 而不是 L3**：它們要的東西**本來就住在 L0**（規格常數表、
in-process 呼叫紀錄），**中間沒有任何取數**。硬加一層 L3 pass-through 正是
`PROJECT_RULES.md` 第 41 節 8.1 step 6 點名的「用不到的抽象」；**L5 → L0 不受 §8.2 五條硬規則任何一條限制**。
**「一律走 L3」規範的是「取數」，不是「讀常數」。**

⚠️ **本頁不 import 任何 `src/ui/pages/` 診斷面板**（`data_coverage`、`api_diagnostic`、
`health_inspector`、`data_registry_panel`、`reconcile_panel`、`calibration_ui`）——
它們自己直接讀 `st.session_state` 或直呼 L1，**把它們拉進來等於把違憲一起繼承**。
工程師版的資料源清單、門檻校準、雙演算法對帳改由本頁自己經
`services.data_registry_summary_service`（L3）、`shared.macro_calibration.read_calibration_meta`（L0）、
`services.reconcile_service`（L3）取數，不經上述面板。

### §20.2 四態對映 —— 三種狀態絕不可混

```
還沒打開進階診斷            → UI_IDLE   ⬜ 還沒有人叫過。
打開了，但某個源這輪沒回    → **有效結果**：那一盞自己 idle／empty，
                              **整段診斷仍然是 live**（一格沒回不把整段染色）。
診斷本身掛了（L0 登錄表讀不出來）→ UI_FAILED 🔴 唯一准用紅色的狀態。
```

⛔ **把「還沒打開」畫成紅色**＝ v3 §02 前半句要杜絕的「假性錯誤滿版」，
而滿版假紅字會讓**真的**壞掉那一次沒有人看得見。
⛔ **把「某一源沒回」升級成「整段診斷壞了」**＝ 用一格的狀態去代表一整段。
結構性解法：**狀態掛在卡上，不掛在區塊上**；整段的狀態由 `build_engineer_card()`
**只看「L0 登錄表讀不讀得出來」**，不看任何一盞燈的死活。

**`requested=` 的三個 gate ＋ 一個「不需要 gate」**：

1. **葉2 每一盞來源燈** ← `SourceProbe.called`，來自 L0 `fetch_monitor` 的 `last_status`。
   ⚠️ **這不是從資料反推**：`last_status` 是**呼叫紀錄**（`@monitored` 在 import 時寫
   `'未執行'`、真被呼叫時改寫），**不是那支 fetcher 抓回來的東西**（那是 `last_rows`，
   本頁**沒有**拿它當 gate）。守衛 `TestCallRecordIsTheGateNotTheRows`。
2. **葉2 工程師版整段** ← `EngineerRequest.opened`，即那**一顆** `st.checkbox` 的回傳值。
   沒勾 → 六個面板**一個都不建構**。
3. **葉3** ← `QaRequest.asked`，即 `st.chat_input` 這一輪有沒有回傳字串。
4. **葉1 與所有 L0-only 的卡** 走 `build_l0_card()`，傳**字面 `True`**，
   而且**全檔的字面 `requested=` 只有那一處**（守衛 `TestLeafOneHasNoGate`）。

**兩個本頁特有的狀態判準**：

- **一盞紅不把整段診斷染色**（見上）。
- **`emits_level=False`（KD）不給狀態燈，走獨立 caption** —— 十態裡**沒有一態講得對它**。
  ⚠️ **這是實作組的判斷，非線框明文。**

**⚠️ 本頁刻意一個 `st.form` 都沒有。** 線框葉2 原文「內含 **1 個 checkbox 全有全無** ·
**不加 form**」，且線框 DECISIONS #7 明文**撤回**了 v1 的 `form_diag` 提案 ——
實測 `app.py` 是 **1 個** checkbox、六個 panel 檔內 checkbox **各為 0**，
**要解的問題不存在**。一個 widget 包 form **省不到任何一次 rerun**，只是多一次點擊。
守衛 `TestEngineerGateHasNoForm`。（`st.chat_input` 同理是天然 gate，
而且 Streamlit 明文禁止把它放進 `st.form`。）

### §20.3 未接線三項與「去哪補」（**各自卡在不同地方**）

1. ⛔ **FinMind 額度的健康燈** → 額度是 FinMind **帳號層級**資訊，不在任何 fetcher 的回傳裡，「幫 fetcher 掛監控」補不到；不得拿「已用次數」冒充「剩餘額度」。（FRED、TWSE 已各掛一支 `@monitored`，現列已接線；健康評分六因子已改讀 L0 `shared/health_score_factors.py`。）
2. ⛔ **既有靜態教學內容的搬遷**（`src/ui/tabs/tab_edu.py` 約 1600 行；線框 DECISIONS #9 裁決「原樣搬過來」）→ 跨檔搬遷，屬 `PROJECT_RULES.md` 第 41 節 8.4 step 4 的範圍問題；既有 📚 教學分頁沒有下架。
3. ⛔ **工程師版六個面板裡的兩個**（API 根因診斷、原始資料表）→ 現行實作在 L5，直接讀 `st.session_state` 或直呼 L1／`scripts/`。（資料源清單、門檻校準、雙演算法對帳已接線。）

另：AI 問答的「就地設定金鑰入口」是**收憑證**，需客戶先拍板「這一頁可以收金鑰」，本頁不做。

### §20.4 已知未解（**不得當成已完成**）

1. ⭐ **本頁重抄了 L0 的三個狀態字面值**（`'未執行'` / `'ok'` / `'failed'`）——
   L0 `shared/fetch_monitor.py` **沒有匯出常數**。**這是第二真相源**，已標為交接事項；
   守衛 `TestStatusLiteralsMatchL0` 直接掃 L0 原始碼，漂移即紅燈，
   另有一條在 L0 真的匯出常數時會轉紅提醒改成 import。
2. **`@monitored` 支數**由 `page_why.MONITORED_FETCHER_COUNT`（現為 9）單一持有，`TestMonitoredCountIsNotStale` 每次 CI 以 AST 重數 `src/`，漂移即紅燈；FRED、TWSE（`twse_volume`）已各掛一支。
3. **「兩套刻度」的兩句 prose 在本頁與頁 4 各有一份**（本頁刻意不 import 頁 4，因當時頁 4
   正被另一組改）。**確實是漂移風險**，正解是 L0 `station_specs` 補 `scale_shape` 欄位。
4. **`DIRECTION_LABELS` 中文對映是實作組寫的**，L0 無此表；認不得的方向字面值**原樣顯示、
   不編說法**，但這幾句理想上仍該住 L0。
5. **AI 問答只驗到假物件與無金鑰路徑** —— 沙箱無 `GEMINI_API_KEY`，`run_agent` 的真實往返
   （多輪工具呼叫、history 接續）**沒有實測到**。
6. **`emits_level=False` 不給狀態燈是實作組的判斷，非線框明文。**
7. **工程師版剩餘 2 個面板（API 根因診斷、原始資料表）未接線的成因是單組逐檔閱讀**，**未窮舉**確認「沒有任何其他 L3 能供給它們」。
8. **`_scale_rows()` 查無 spec key 時跳過並 log**，與防線 2 的「不跳過」**方向相反**；
   差別在「規格表沒有這盞燈」（畫出來會憑空生出不存在的燈）vs「這盞燈存在但狀態壞了」。
   **這個區分是實作組的判斷，值得複驗。**
9. **部署環境沒實測到**：Streamlit Cloud 的 `st.secrets`、真實多頁交互只在單一 process 內模擬過。
10. **兩支 `st.chat_input`**：既有 `tab_ai_chat`（舊 7 頁籤，未帶 key）與本頁葉3 屬不同渲染路徑（選到新頁那一輪 `st.stop()`，舊頁籤不建立），不會同輪共存；若日後改成同頁並列需重驗 widget ID。
11. **`shared/ia_nav.py` 只收本頁兩個分區（`SECTION_WHY_DATA_HEALTH`／`SECTION_WHY_QA`）**，缺『教學』葉與 `ACTION_*`，跨頁 SSOT 未補。
