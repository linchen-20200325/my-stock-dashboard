# 台股 AI 戰情室 — 技術規格書

> 本文件為系統架構師視角的唯讀規格書，不含任何實作程式碼。
>
> **現行分層硬規則的權威**＝`PROJECT_RULES.md` 第 41 節 41·8.2（七層與五條硬規則）；現行待修違憲清單＝同節 41·8.2.A.2。本檔不重抄、不另立分層定義。
>
> 下方 §1–§4 為 v7.1 的目錄／分層／資料流向／函式 I/O 敘述，其編號體系（L0–L5）與現行七層不同，已於 2026-12-08 逐段對程式現況核對；分層判斷一律以 41·8.2 為準。
>
> 回測類模組（`backtest_engine.py`／`tab_backtest_optimization.py`／`etf_tab_backtest.py`）已移除，現行驗證為前進式驗證（forward test；Point-in-Time 規則見 `PROJECT_RULES.md` 40·§2.3）。

---

## §0. 現行補充（不屬 §1–§4 的現況事實）

本節只記錄 §1–§4 沒有涵蓋、且現行仍成立的事實；規模數字（檔數、LOC、測試數）一律現場量測，不在此記載（`PROJECT_RULES.md` 41·8.2.A.0 規則 4）。

### 0.1 已決議「維持不合併」的重複（WONTFIX 判決）

下列重複經審計判定「合併的成本大於收益」，不得再被當成待辦重構提議。

| 項目 | 判決理由 | 現況 |
|---|---|---|
| R-FETCH-2 月營收 3 路 | 同一 dataset 的 3 條路，wrapper 各自服務不同下游（個股深度／健康度趨勢／全市場批次）；endpoint 層已收斂到 SSOT，wrapper 差異有理由保留 | `src/data/stock/monthly_revenue_fetcher.py` 的 `fetch_monthly_revenue`（單檔）與 `fetch_batch_monthly_revenue`（全市場批次）、`src/data/stock/app_stock_fetchers.py` 的 `fetch_revenue`（經 `data_loader.get_monthly_revenue`）並存 |
| R-FETCH-3 三大法人 4 路 | 4 路中 3 路 FinMind 已全走 `FINMIND_API_URL`，TWSE BFI82U 的 URL 已收為 `TWSE_BFI82U_URL`；dispatcher 統一仍不做（各 endpoint 的業務差異真實） | `src/config/config.py` 的 `FINMIND_API_URL`、`TWSE_BFI82U_URL`；`TWSE_BFI82U_URL` 由 `src/data/macro/leading_indicators.py` 取用；個股法人 fallback 在 `src/data/core/data_loader_inst_fetchers.py` |
| R-FETCH-4 配息 | `fetch_dividend_data` 與 `fetch_annual_dividends` 的輸出格式、5 年 cutoff、fallback 鏈差異大，共用 helper 的收益不抵增加的耦合 | `src/data/stock/app_stock_fetchers.py` `fetch_dividend_data`（FinMind REST → SDK → yfinance → TWSE 多段備援，回傳 3-tuple）與 `src/data/stock/dividend_fetcher.py` `fetch_annual_dividends`（yfinance，回傳按年合計的 Series）並存 |
| 趨勢分類 inline | 這些 inline 位置是 scoring 函式，不是 label 分類函式；分類 SSOT 早已存在，兩者是不同物件 | SSOT＝`src/ui/tabs/tab_helpers.py` `classify_trend_4tier` |
| 殖利率三層不統一 | 個股與 ETF 的殖利率口徑出於業務需求而不同，強制統一會改變語意 | `src/compute/etf/etf_calc.py` `calc_current_yield` 以近 365 天滾動現金股利和計；`src/compute/etf/etf_quality.py` `_yield_cv` 以年度 `groupby(...).sum()` 計；個股存股殖利率走 `src/compute/strategy/v5_modules.py` `calc_dividend_yield_357`（輸入為近 N 年平均年股利，分級委派 `classify_stock_357_price`）；分區 SSOT＝`shared/thresholds.py` `classify_yield_zone`。原判決「個股＝365-day rolling、ETF＝groupby.sum」的對應關係與現行函式的歸屬未逐一核對（NV：未驗證） |
| R-UI-1 inline `border-left` HTML | 殘留的 inline 全是多行客製形狀（漸層底、巢狀 div、動態色、多段文字），強行套 `border_left_banner` 只會擴大 API 面或在 caller 端再包 inline，違反 SSOT 初衷 | SSOT＝`src/ui/render/tab_sections.py` `border_left_banner`／`box_wrapper_open`；`src/` 內 `border-left` 字串現場計數為 70 處（計數會漂移，以現場量測為準） |

### 0.2 價格第二來源備援

`src/data/stock/picker_fetcher.py` 的 `fetch_stock_history_1y(ticker)`：先走 Yahoo（`.TW`／`.TWO` 雙後綴），全敗時降級用 FinMind `TaiwanStockPrice` 作第二來源（取數經 `src/data/core/data_loader.py` 的 `_fetch_finmind_price_raw`，屬 L1→L1 同層；結果 `attrs["source"]` 形如 `FinMind:TaiwanStockPrice:{ticker}(yahoo-fallback)`）。備援也失敗時印出錯誤並回空，不捏造。

### 0.3 FinMind／TWSE URL 集中

FinMind 與 TWSE BFI82U 的 URL 一律由 `src/config/config.py` 的 `FINMIND_API_URL`、`TWSE_BFI82U_URL` 取用，不在各檔 hardcode（資料真實性與 SSOT 原則見 `PROJECT_RULES.md` 第 40 節）。

### 0.4 重複判斷用的 SSOT 位置

新增計算或 UI 容器前，先查既有 SSOT，不要再寫一份：

| 範圍 | 位置 |
|---|---|
| 乖離率 | `shared/calc_helpers.py` `calc_bias_pct` |
| MA series | `src/compute/strategy/tech_indicators.py` `calc_ma_series` |
| ETF σ | `src/compute/etf/etf_helpers.py` `calc_sigma_metrics` |
| 趨勢分類 | `src/ui/tabs/tab_helpers.py` `classify_trend_4tier` |
| UI 容器 | `src/ui/render/tab_sections.py` `box_wrapper_open`／`border_left_banner` |
| 健康評分對帳 | `src/compute/health/health_reconcile.py` `reconcile_health_score`（health 版；非 `src/compute/risk/reconcile.py` 同名函式；由 `src/compute/macro/macro_helpers.py` 的 `calc_traffic_light` 內呼叫） |
| 信號閾值 | `shared/signal_thresholds.py` |
| 財報體檢門檻 | `shared/financial_health_thresholds.py`（`FH_*`） |
| RS 評分 | `src/compute/scoring/scoring_engine.py` `calc_rs_score`／`rs_slope` |
| 紅綠燈色 | `shared/colors.py` `TRAFFIC_{GREEN,YELLOW,ORANGE,RED}` |
| 圖表生成 | `src/ui/render/chart_plotter.py` `plot_*` |
| TTL | `shared/ttls.py` `TTL_*` |
| 資料源登錄 | `src/data/core/data_registry.py`；PMI 來源見 `macro_core.PMI_SOURCE_REGISTRY` |

### 0.5 分層違憲清單

> New UI2（`src/ui2`、`src/services/ui2`、`shared/ui2_contract`、`app_ui2.py`）之分層歸屬與硬規則依 `PROJECT_RULES.md` 第 41 節 41·8.2（UI 層列），本節不重述。

不在本檔重抄。現行待修違憲與例外的逐字 ID 與狀態，見 `PROJECT_RULES.md` 41·8.2.A.2（待修）與 41·8.2.A.1（例外）；機械化守衛為 `tests/test_c3_layering_guard.py`。

### 0.6 系統風險上限（`risk_cap.v2`）現況（AUD-C23；依碼補記，不新增語意）

> 本節只敘述現況；規則本文與版本史以各碼錨的 docstring 為準，不在此重抄。

| 項目 | 現況 | 碼錨 |
|---|---|---|
| 規則版本 | `RISK_CAP_RULESET_VERSION = "risk_cap.v2"`，寫入快照鍵 `risk_cap_ruleset_version`；M1B-M2 腿停用（`M1B_M2_LEG_ENABLED = False`），回報為 `disabled_inputs`，不計分、不算未評估 | `shared/risk_cap_policy.py`（`RISK_CAP_RULESET_VERSION`、`RULESET_DISABLED_INPUTS`） |
| Required Core | `REQUIRED_CORE_INPUTS` 5 鍵：`VIX_Index`、`ISM_PMI_or_OECD_CLI`、`PMI_Prev_Month`、`Futures_Net_Short`、`Index_Below_MA5`；任一無法評估 ⇒ 本輪不產生新上限、不寫檔 | `shared/risk_cap_policy.py`；寫端判定 `src/services/risk_cap_apply.py`（`REASON_CORE_MISSING`） |
| Optional | `OPTIONAL_INPUTS`（`M1B_YoY_pct`、`M2_YoY_pct`、`BIAS240_pct`、`PCR`）缺時照寫，`not_evaluated` 揭露 | `shared/risk_cap_policy.py` |
| 蓋章欄 | 核心齊全才寫檔並蓋 `required_core_ok: True`（`REQUIRED_CORE_OK_KEY`）＋ `risk_cap_ruleset_version` | `src/services/risk_cap_apply.py`（`payload[REQUIRED_CORE_OK_KEY] = True`） |
| 有效快照判斷 | `is_valid_risk_cap_snapshot`：`required_core_ok is True`（bool）且版本等於現行版本；7 天有效期另由 `macro_state_is_expired` 判（`MACRO_VERDICT_MAX_AGE_DAYS`） | `shared/risk_cap_policy.py`；`src/services/macro_state_locker.py` |
| 快照檔 | `risk_cap_state.json`（`RISK_CAP_STATE_FILE`），與 `macro_state.json` 同目錄，路徑一律經 `risk_cap_state_path`；寫端先寫本檔再寫 `macro_state.json`（雙寫，內容相同） | `src/services/risk_cap_apply.py`（`compute_and_lock_risk_cap`）；`src/services/macro_state_locker.py`（`risk_cap_state_path`） |
| 讀端 | `get_macro_state(require_valid_risk_cap=True)` 的 `exposure_limit_pct` 只取自 `risk_cap_state.json`（另要求 `market_regime` 非 None／「系統異常」、未過期、上限值為 0~100 整數值），無退回讀 `macro_state.json` 的路；預設 `False`＝既有行為不變。以 keyword 直接傳 `True` 的呼叫點（掃描方法：AST 掃 `src`／`shared`／`scripts`／根目錄 `*.py` 的 `Call.keywords`，排除 `tests`；字典展開 `**{...}` 另以 grep 補查）：Legacy New UI（`src/ui/views`）`page_today.py:2437／2602`、`page_hold.py:1001`、`page_why.py:2446-2448`（`run_agent`）；`src/services/ai_qa_service.py:211／922`；`src/services/risk_cap_history_service.py:176-177`（`get_macro_state`）；UI2 `src/services/ui2/real_feed.py:122`（`get_macro_regime(strict=True, require_valid_risk_cap=True)`，回傳的 Risk Cap 欄位不收）。透傳層（本身不決定 True，由上游傳入）：`src/services/allocation_service.py`（`get_allocation`／`get_macro_regime`，以 `{'require_valid_risk_cap': True}` 字典展開轉給 `get_macro_state`）、`ai_qa_service._macro_state`（同法） | `src/services/macro_state_locker.py`（`get_macro_state`、`_read_risk_cap_snapshot`）；上列 caller |
| Legacy New UI（`src/ui/views`，?ui=1）無有效快照時 | 無有效快照 ⇒「建議持股：無法判定」 | `src/ui/views/risk_cap_gate.py` |
| New UI2 Risk Cap 欄 | 恆為 `undeterminable`（Freeze §0.1.4／DEC-124；不讀 exposure、不讀 disclosure） | `src/services/ui2/real_canonical.py::_risk_cap_row` |


### 0.13 `src/ui/views/` — IA v2 戰情室 View 層現況

> 本節只敘述現況，不另立規則；畫面規格見 `SPEC.md` §16–§20（SPEC 內「落地檔案與分層見 ARCHITECTURE.md §0.13」即指本節）。分層以 `PROJECT_RULES.md` 41·8.2 為準。

**這是什麼**：`src/ui/views/` 是 IA v2 戰情室的 View 層，現行分層屬 L5（UI Tabs），與 `tabs/`、`etf/`、`pages/` 同層（`tests/test_c3_layering_guard.py` 的 `_PATH_LAYERS` 以具名前綴 `("src/ui/views/", L5)` 登記）。檔案如下（檔數不寫死，以 `src/ui/views/` 現場為準；`__init__.py` 與各 `page_*.py`／`shell_nav*.py`／輔助模組皆列於下表）：

| 檔 | 內容 |
|---|---|
| `__init__.py` | 套件宣告，刻意不 re-export 任何 view（re-export 會讓 `from src.ui import views` 把 streamlit 與整條依賴鏈拉起，且每新增一頁就得動一次共用檔）；呼叫端直接寫 `from src.ui.views.page_today import render_page_today` |
| `_ui_kit.py` | 共用渲染層：`grid()`（欄數上限）、`single_submit_form()`（一個 form、一組 `st.radio`、一顆 submit）、`render_card`／`render_cards`／`render_note`／`section_header`、`assert_signal_text_clean()`。不定義狀態、不取數、不判燈、不建快取 |
| `page_today.py`／`page_find.py`／`page_inspect.py`／`page_hold.py`／`page_why.py` | 五頁（今天／找標的／查一檔／我的持股／憑什麼），規格見 `SPEC.md` §16／§17／§18／§19／§20。`page_hold` 對使用者持股帳本一律唯讀，由 `tests/test_p04_hold_view.py::TestReadOnly` 釘死；`page_why` 為三葉頁（教學／資料體檢／AI 問答） |
| `page_market.py`、`page_target.py`、`page_me.py` | 後續新增的大盤、標的、我的頁 |
| `shell_nav.py`、`shell_nav4.py` | 導覽殼（`shell_nav4` 為 Legacy New UI 的固定四頁主導覽；New UI2 五頁導覽現行＝R7 §2） |
| `risk_cap_gate.py`、`_market_blocks.py`、`_target_blocks.py` | 頁內共用區塊與閘門 |

**掛載方式**：`app.py`（L6）向下呼叫 views（L5），合規。各頁一律是函式內的 late import（`_ia_view_*` wrapper，例如 `from src.ui.views.page_today import render_page_today`），只有被選到的那一頁才會 import；呼叫走既有的 `_render_tab_isolated()` 隔離器，import 或 render 失敗不會白屏全站。預設為新版固定四頁主導覽（`_nav4_legacy` 為真時走舊的 `page_find`，否則 `page_target`），並保留 7 個舊頁籤（`st.tabs`：市場環境／選股／ETF／工具箱／我的持股戰情室／組合管理／AI 問答）。

**依賴方向**：取數走 L3（`src/services/*`）、計算走 L2（`src/compute/macro/*` 等）、狀態／門檻／導覽字串走 L0（`shared/*`）、同層讀 L5（`src/ui/tabs/*`、`src/ui_v2/*`）、燈號標籤走 L4（`src/ui/render/*`）。`src/ui/views/` 內沒有任何 `src.data.*`／`requests`／`yfinance` 的 import，沒有 `@st.cache_data`／`@st.cache_resource` 的使用（僅註解提及），沒有 `from app import`。`page_why` 的葉 1／葉 2 刻意直讀 L0（`shared.fetch_monitor`／`shared.macro_buckets`／`shared.station_specs`）：這些東西本來就在 L0，中間加一層 L3 pass-through 屬 41·8.1 step 6 點名的「用不到的抽象」，且 L5→L0 不受 41·8.2 五條硬規則限制。

**C3 分層守衛的登記**：`_PATH_LAYERS` 只加具名前綴 `("src/ui/views/", L5)`，刻意不補 `("src/ui/", L5)` 兜底，否則會把 `src/ui/render/`（L4）誤標成 L5，使 R4／R5 對 `render/` 失效。補登記後生效的只有 R4（L4／L5／L6 不得直呼 L1）與 R5（跨層上行）。

**`src/services/holdings_service.py` 契約**（屬 L3，供頁 4 與持股相關頁使用）：唯讀的「持有哪幾檔、各幾張、均價」loader（入口 `get_holdings`）。只呼叫 L1 `gsheet_portfolio` 的讀取面（`list_portfolios`／`load_portfolio`／`list_stock_watchlists`／`load_stock_watchlist`），不呼叫任何 `save_*`／`delete_*`／`create_*`／`rename_*`／`add_to_*`，也不呼叫 `clear_read_cache()`；守衛為 `tests/test_p04_hold_view.py::TestHoldingsServiceIsReadOnly`。讀取一律顯式帶 `sheet_id=`。投資組合讀取失敗就 `raise`（分母是整份清單，少一半的百分比會是錯的）；觀察清單讀取失敗不 `raise`，記入 `watchlist_error` 由呼叫端顯示，不得靜默吞掉；沒有綁 Sheet 不算失敗，回 `bound=False` 與空清單。同一檔同時出現在持股與觀察清單時只留持股那列。

**已知未解（尚無 BACKLOG ID，僅如實記錄，不下結論）**

1. `shared/ia_nav.py` 的 `ACTION_LABELS` 只有 `ACTION_UPDATE_TODAY`／`ACTION_ME_USE_SHEET`／`ACTION_ME_RELOAD`／`ACTION_GOOGLE_LOGIN`，`LEAF_*` 只登錄了 `LEAF_TODAY_*`；頁 2～5 的動作與葉名常數（如 `ACTION_RUN_SCREEN_LABEL`、`LEAF_SCREEN_TITLE`、`LEAF_WARROOM_TITLE`、`LEAF_QA_TITLE`）仍就地定義在各 `page_*.py` 內，跨頁 SSOT 未建立。
2. `_ui_kit.single_submit_form()` 只吃一組 `st.radio`；`page_find.py` 因此就地實作了自己的表單入口（檔內自陳「交接事項：應泛化」），`page_today.py`／`page_hold.py` 直接用共用層。
3. 「兩套健康度刻度」的說明文字在頁 4 與頁 5 各有一份；`shared/station_specs.py` 現場無 `scale_shape` 欄位（`page_why.py` 檔內註記與 `SPEC.md` 皆記為建議作法）。
4. `st.chat_input` 在 `page_why.py`（key `p05v_qa_input`）與 `src/ui/tabs/tab_ai_chat.py` 各有一支；兩支是否會同頁同時渲染未實測（NV：未驗證）。
5. `_ui_kit.render_cards()` 路徑沒有渲染邊界，殘餘風險未窮舉實測；`page_today.py` 已不呼叫它，其餘頁是否仍呼叫未驗證（NV：未驗證，`grep render_cards` 於 `page_{find,inspect,hold,why}.py` 無呼叫命中）。
6. `requirements.txt` 宣告 `streamlit>=1.56.0,<1.60.0`，cap 之內的版本行為未逐版驗證（NV：未驗證）。
7. `shared/fetch_monitor.py` 未匯出狀態常數，`page_why.py`（`STATUS_NEVER_RUN`／`STATUS_FAILED` 等）重抄三個 L0 狀態字面值＝第二真相源；守衛 `tests/test_p05_why_view.py::TestStatusLiteralsMatchL0` 掃 L0 原始碼，漂移即紅燈（現場 FACT，D1 QA 查證）。L0 匯出常數後應改 import。
8. `page_hold` 不將結果存 `st.session_state`（測試禁止 session 下標寫入），故每次 rerun 重跑整段編排，網路層由 L1 `@st.cache_data` 擋住、逐檔純運算重算；為已知代價，實際延遲未量測（NV：未驗證）。
9. 各頁 `live` 態的取數行為是否已於真實部署逐頁與舊分頁比對＝未驗證（NV：未驗證；舊稿僅在無外網沙箱以替身驗過）。
10. F-5 `MarketDataFacade`：候選（未授權），非失效亦非客戶裁示 → BACKLOG `ARCH-F5-MARKETDATAFACADE`（B1 登記；#1487 合併前該 ID 須已在 main）。

---
## 目錄

> 本檔 §1–§4 的編號體系與現行七層架構不同；現行分層硬規則見 PROJECT_RULES.md 41·8.2。

1. [目錄結構](#1-目錄結構)
2. [分層架構](#2-分層架構)
3. [資料流向](#3-資料流向)
4. [核心函式 IO 定義](#4-核心函式-io-定義)

---

## 1. 目錄結構

### 1.1 專案根目錄

```
my-stock-dashboard/
├── app.py                # 舊入口／歷史（不再施工；c7580080171）
├── app_ui2.py            # 股票 Cloud 入口（main file；c7580080171，證據範圍見 docs/PROJECT_STATE.md）
├── shared/               # 共用常數與純函式（SSOT）
├── src/
│   ├── config/           # config.py／data_config.py／persona.py／stock_names.py
│   ├── data/             # 抓取層（core／daily／etf／macro／news／portfolio／proxy／stock…）
│   ├── compute/          # 計算層（scoring／strategy／risk／etf／macro／health／screener…）
│   ├── services/         # 服務層（daily_checklist／market_strategy…）
│   ├── ui/               # UI 層（render／etf／tabs／pages／views）
│   ├── ui2/、ui_v2/      # New UI2
├── tests/
├── .streamlit/config.toml
├── requirements.txt
├── pytest.ini
├── STATE.md
└── CLAUDE.md
```

（以 `ls`/`find` 實測為準；子目錄清單以 `find src -maxdepth 2 -type d` 為準）

### 1.2 各檔案職責說明

#### 應用層

| 檔案 | 職責 |
|------|------|
| `app.py` | 舊入口／歷史（股票 Cloud 入口＝`app_ui2.py`；c7580080171）；建立頂層頁籤並委派 `src/ui/` 渲染；管理 session_state 生命週期 |

#### 資料層

| 檔案 | 職責 |
|------|------|
| `src/data/core/data_loader.py` | `StockDataLoader`：FinMind（raw HTTP）優先、Yahoo 備援，抓個股 OHLCV、三大法人、融資、月營收、季報與資產負債／現金流；TWSE T86／TPEx 備援在 `data_loader_inst_fetchers.py` |
| `src/services/daily_checklist.py` | 每日市場總覽的向後相容 re-export barrel（抓取實作在 `src/data/daily/daily_data_fetchers.py`；快取基礎設施 `_pkl_get/_pkl_put/_pkl_clear_all` 在 `shared/cache_layer.py`；`section_header` 在 `src/ui/render/macro_ui_components.py`、`kpi` 在 `src/ui/render/ui_widgets.py`） |
| `src/data/macro/leading_indicators.py` | 抓取 TAIFEX 期貨／選擇權／PCR 與 FinMind 期貨／選擇權法人資料，組建先行指標 |

#### 評分層

| 檔案 | 職責 |
|------|------|
| `src/compute/scoring/scoring_engine.py` | 6 因子（趨勢／動能／籌碼／量價／風險／基本面）個股評分；權重依市場狀態（bull／neutral／bear）由 `src/config/config.py::WEIGHT_TABLES` 切換；另含 VCP／ATR 濾網、ATR 停損、RS 等 |
| `src/compute/strategy/v4_strategy_engine.py` | `V4StrategyEngine`：相對籌碼（外／投本比）、總經否決（VIX＋外資期貨→紅／黃／綠燈與持股上限，資料不足為「⬜ 無法判定」）、套牢賣壓、停損防守線、VCP 與假突破偵測 |
| `src/compute/strategy/v5_modules.py` | v5 進階模組：基本面領先指標、RS 相對強度（Z-Score）、估值河流圖（P/E＋P/B）、Bollinger 突破、股息殖利率情境與防禦配置 |

#### 策略層

| 檔案 | 職責 |
|------|------|
| `src/services/market_strategy.py` | 市場多空判斷：`market_regime`（bull／neutral／bear＋建議持股比例）與 `market_score`（年線／外資／量能 5 分制）；`get_market_assessment` 彙整 |
| `src/compute/risk/risk_control.py` | 固定停損（-8%）、追蹤停利（-7%）、ATR 動態停損、投資組合層級風控（最大回撤／現金下限） |
| `src/compute/scoring/exit_signals.py` | 三維出場訊號綜合判斷（純邏輯，零 UI）：①利空新聞 LLM 情緒判讀（Gemini 由呼叫端注入、`st.cache_data` 6h）②技術轉空 ③籌碼倒貨 → 命中維度數 3/2/1 分級；詳見 SPEC §10 |

#### 視覺化層

| 檔案 | 職責 |
|------|------|
| `src/ui/render/chart_plotter.py` | Plotly 5 子圖（K 線＋成交量＋外資＋投信＋第 5 列，secondary_y）、月營收趨勢圖、季度財務圖 |
| `src/ui/etf/etf_dashboard.py` | 純 re-export shim；讓既有 `from ... etf_dashboard import ...` 的下游（`etf_quality`／`page_find`／`etf_render`／`etf_tab_single`）不必改 import |
| `src/data/etf/etf_fetch.py` | 純 I/O 層：價格／配息／基本資訊／費用率（SITCA→元大→yfinance）／NAV 多段備援／類股漲跌／新聞；MoneyDJ 已全面移除（不得再加 MoneyDJ 請求，守衛 `tests/test_issue1208_moneydj_zero_requests.py`） |
| `src/compute/etf/etf_calc.py` | 純計算層：殖利率／總報酬／折溢價／風險指標（TE／MDD／CAGR／Sharpe）／同儕排名／戰情室列；依賴 etf_fetch，不得依賴 render |
| `src/ui/render/etf_render.py` | Streamlit／Plotly UI 層：MACRO 配置橫幅／走勢圖／BIAS／蒙地卡羅／類股熱力圖；新聞與類股資料經 `src/services/etf_sector_service.py` 取得 |

#### 服務層（AI）

| 檔案 | 職責 |
|------|------|
| `src/services/ai_fetcher.py` | 統一 Gemini 呼叫入口（模型嘗試／備援）；上層服務為 `app_ai_service.py`、`ai_qa_service.py` |

#### 基礎設施

| 檔案 | 職責 |
|------|------|
| `src/config/config.py` | 全域常數：均線週期、因子權重表 `WEIGHT_TABLES`、停損參數、市場曝險比例等；`src/config/__init__.py` 聚合 re-export（`from src.config import ...`） |
| `src/config/stock_names.py` | 台股代號↔名稱：靜態 `_STATIC_NAMES` 與 `get_stock_name` 介面；動態名稱抓取在 `src/data/core/stock_names_fetcher.py` |

### 1.3 支援檔案說明

| 檔案 | 用途 |
|------|------|
| `.streamlit/config.toml` | 暗色主題（base `#0e1117`）、主色 `#1f6feb`、關閉遙測；`enableCORS = false` 僅聲明意圖，實際生效值為 true（受 enableXsrfProtection 預設覆寫，見檔內註解） |
| `requirements.txt` | 生產依賴（streamlit／pandas／plotly／yfinance／google-generativeai 等；FinMind 走 raw HTTP，不在依賴內）；MCP 與 risk-cap writer 另有 `requirements-mcp.txt`、`requirements-risk-cap-writer.*` |
| `pytest.ini` | 測試探索路徑 `tests`、`test_*.py`、pythonpath；markers `slow`／`ui2_browser` 預設不跑（`addopts`） |
| `STATE.md` | 歷史重構狀態看板（非現行狀態來源；現行狀態見 GitHub 實況、`docs/HANDOFF.md`、`docs/BACKLOG.md`） |
| `CLAUDE.md` | 平台自動注入的短入口，指向唯一現行規則本文 `PROJECT_RULES.md` |

### 1.4 程式碼規模

> 本文件不記錄程式碼規模數字（行數、檔數易腐）。需要時以 `find . -name '*.py' | wc -l`、`wc -l` 現場量測；曾有過期規模表被引入規則文件造成錯誤，故不得引用舊表。

---

## 2. 分層架構

> 分層規範唯一現行本文＝PROJECT_RULES.md 第 41 節 41·8.2（七層 L0 Infra／L1 Data／L2 Compute／L3 Service／L4 Render／L5 UI Tabs／L6 App 與五條硬規則，由 `tests/test_c3_layering_guard.py` 強制）；本章只作導覽。

### 2.1 整體架構圖

```
╔══════════════════════════════════════════════════════════════════════╗
║                    台股 AI 戰情室                                      ║
║              Streamlit Cloud  ·  GitHub                              ║
╚══════════════════════════════════════════════════════════════════════╝
                              │
                    ┌─────────▼─────────┐
                    │   app.py (L6)      │  ← 舊入口（歷史）；session_state 路由＋全域編排
                    │   Streamlit 主程式  │    session_state 管理
                    └─────────┬─────────┘
                              ▼
          ┌─────────────────────────────┐
          │  L5 · UI Tabs               │
          │  etf_dashboard.py           │  ← src/ui/etf/（re-export shim）
          └────────────┬────────────────┘
                       │
          ┌────────────▼────────────────┐
          │  L4 · Render                │
          │  chart_plotter.py           │
          │  etf_render.py              │
          │  ui_widgets.py              │
          │  macro_ui_components.py     │
          └────────────┬────────────────┘
                       │
          ┌────────────▼────────────────┐
          │  L3 · Service               │
          │  market_strategy.py         │  ← 多空判斷 / 倉位比例
          │  app_ai_service.py          │  ← AI 整合（Gemini）
          │  ai_fetcher.py              │
          │  ai_structured_summary.py   │
          └────────────┬────────────────┘
                       │
          ┌────────────▼────────────────┐
          │  L2 · Compute               │
          │  scoring_engine.py          │  ← 多因子評分 (0-100)
          │  v4_strategy_engine.py      │  ← 相對籌碼 / 總體否決
          │  v5_modules.py              │  ← RS 強度 / 估值區間
          │  risk_control.py            │  ← 停損 / 追蹤停利
          └────────────┬────────────────┘
                       │
          ┌────────────▼────────────────┐
          │  L1 · Data                  │
          │  data_loader.py             │  ← 個股 OHLCV + 法人
          │  daily_data_fetchers.py     │  ← 大盤 / 外資 / ADL
          │  leading_indicators.py      │  ← 期貨 / PCR / 先行
          └────────────┬────────────────┘
                       │
          ┌────────────▼────────────────┐
          │  L0 · Infra                 │
          │  config.py                  │  ← 全域常數
          │  stock_names.py             │  ← 代號映射
          │  finmind_subject_aliases.py │  ← FinMind 科目別名
          └─────────────────────────────┘

外部服務（唯讀，不屬於任何層）：
  TWSE / TPEx API  ·  TAIFEX POST  ·  FinMind API
  yfinance (Yahoo)  ·  Gemini API  ·  dbnomics
```

---

### 2.2 各層職責與設計原則

#### L0 — 基礎設施層（Infrastructure）

| 模組 | 類型 | 設計原則 |
|------|------|---------|
| `src/config/config.py` | 常數為主（含 `get_finmind_token()` 與啟動時權重和檢核） | 全域常數集中在此，其他層只讀不寫；個別門檻 SSOT 另見 `shared/` |
| `src/config/stock_names.py` | 靜態映射表 `_STATIC_NAMES`（`get_stock_name` 另有動態查詢 late import L1，屬已登記違憲 V-L0-NAME-1） | 靜態表不依賴任何外部 API；動態查詢部分見 41·8.2.A.2 |
**設計原則**：不得依賴任何 L1+（現行例外見 41·8.2.A.1 EX-L0-1、待修見 V-L0-NAME-1）；被全層 import，須無循環依賴。

---

#### L1 — 資料層（Data Layer）

| 模組 | 主要外部源 | 快取策略 |
|------|-----------|---------|
| `src/data/core/data_loader.py` | TWSE T86／TPEx（三大法人 fallback 在同目錄 `data_loader_inst_fetchers.py`）、FinMind | `@st.cache_data(ttl=TTL_1HOUR 等)`；T86 單日 process-level dict 在 `data_loader_inst_fetchers.py` |
| `src/data/daily/daily_data_fetchers.py`（`src/services/daily_checklist.py` 為 L3 re-export barrel） | TWSE BFI82U、yfinance、FinMind ADL | 取數實作住 `src/data/daily/daily_data_fetchers.py`：`fetch_institutional` / `fetch_margin_balance`（及 `_fetch_otc_via_finmind`）為 `@st.cache_data(ttl=TTL_30MIN)`（1800 s）；`fetch_adl` 與被裝飾的私有函式 `_fetch_single_cached` / `_fetch_flow_snapshot_cached` 為 `ttl=TTL_1HOUR`（3600 s）——公開的 `fetch_single` / `fetch_flow_snapshot` 本身不帶 `@st.cache_data`（`fetch_single` 另有 /tmp pkl 30 分層）（`shared/ttls.py`；證據 `src/data/daily/daily_data_fetchers.py` 各函式裝飾器） |
| `leading_indicators.py` | TAIFEX POST、FinMind 未平倉、TWSE 成交量 | `@_safe_cache(ttl=TTL_30MIN)`（1800 s；`src/data/macro/leading_indicators.py` 各 fetcher，`shared/ttls.py::TTL_30MIN`） |

**設計原則**：
- 每個 fetcher 職責單一（多源競速／備援類 fetcher 以 registry 表達，例 `PMI_SOURCE_REGISTRY`）
- 所有 HTTP 呼叫有 retry + fallback（TWSE IP 封鎖 → FinMind 備援）
- 回傳純 `pd.DataFrame` 或 `dict`，不含任何 UI 邏輯

**macro 韌性機制（`src/data/macro/macro_core.py`）**：
- **durable last-known-good 快照**：macro fetcher（目前僅 `fetch_tw_pmi`）除
  in-memory `@st.cache_data` 外，另在 `data_cache/macro_last_good/*.json`（**已 committed**，
  隨 deploy 帶上）存「上次成功值」。即時全敗時 `_macro_cache_load` 讀它，回傳帶
  `is_stale=True`，UI 顯示 🟡「N 天前」而非「待取得」（§1 不捏造）（NV：未驗證）。寫入僅由 cron
  （`scripts/update_macro_history.py`）經 `scripts/publish_data_pr.py` 提交；runtime
  只讀。此層**補強**原 `cache/macro_snapshot/`（Streamlit Cloud ephemeral 磁碟，container
  recycle 即抹，撐不過重啟）。
- **race budget（逾時前必回落）**：`fetch_tw_pmi` 7 源並行賽跑設 `_PMI_RACE_DEADLINE_S=45s`
  硬上限（`as_completed(timeout=...)` + `shutdown(wait=False)`），**必須 < macro_trio
  orchestrator inner budget（70s）**，確保單源慢 timeout（dgtw 25s×2）不會拖到整個 block
  被 orchestrator cancel，durable 快照 fallback 才讀得到。出口鏈同精神收 timeout fit budget。
- **假綠燈治理**：`@monitored` 加 `success_check`，fetcher 回 `value=None` 才算 failed（🔴），
  不再「回 dict 不拋例外就恆綠」誤導診斷。

---

#### L2 — 評分層（Scoring Layer）

| 模組 | 輸入來源 | 輸出格式 |
|------|---------|---------|
| `src/compute/scoring/scoring_engine.py` | L1 DataFrame | `dict`（各因子分數 + 總分 + 訊號） |
| `v4_strategy_engine.py` | L1 DataFrame + 總經 `dict` | `dict`（相對籌碼比 + 限倉燈號） |
| `v5_modules.py` | L1 DataFrame + 財務數據 | `dict`（RS Z-Score / 估值標籤 / 突破訊號） |

**設計原則**：
- 純函式（Pure Functions）—— 相同輸入永遠相同輸出
- 不呼叫任何 API；不依賴 `st.session_state`
- 評分結果以 0–100 正規化，便於跨模組比較

**因子權重表（依市場狀態動態切換）**：

```
              趨勢    動能    籌碼    量價    風險    基本面
bull（多頭）  30%     25%     20%     15%      5%      5%
neutral（中性）25%    20%     20%     15%     10%     10%
bear（空頭）  15%     10%     15%     15%     25%     20%
```

---

#### L3 — 服務層（Service Layer；業務邏輯編排／AI 整合／摘要，以 41·8.2 為準）

| 模組 | 核心判斷邏輯 | 輸出給 |
|------|------------|--------|
| `src/services/market_strategy.py` | `market_regime()`：多腿計分(滿分 4／5／6 依選填腿而定) → regime（bull/neutral/bear）；四態 `caution` 見 `macro_state_locker.normalize_regime` | L5 UI、AI prompt、`session_state` |
| `src/compute/risk/risk_control.py`（L2） | 固定停損 / 追蹤停利 / ATR 動態停損 / 最大回撤 | L5 UI（tab_stock_grp 等） |

**設計原則**：
- 策略邏輯與 UI 完全分離
- `market_strategy.get_market_assessment` 的結果由 `src/services/market_assessment_apply.py` 寫入 `session_state['mkt_info']`，供全站各頁共用
- `risk_control.RiskController` 為有狀態類別，封裝單一交易週期的風控計算

---

#### L4 — 視覺化層（Visualization Layer）

| 模組 | 渲染目標 | 依賴層 |
|------|---------|--------|
| `src/ui/render/chart_plotter.py` | 個股 K 線 5 子圖、月營收、季度財務 | 僅第三方（plotly／pandas／streamlit），不 import `src.*` |
| `src/ui/etf/etf_dashboard.py`（L5） | ETF 三子頁（單檔／組合／AI）Public API shim（純 re-export）；實際邏輯在 `src/data/etf/etf_fetch.py` (L1) / `src/compute/etf/etf_calc.py` (L2) / `src/ui/render/etf_render.py` (L4) | L1、L2、L4（re-export） |
| `src/ui/render/macro_ui_components.py`、`src/ui/render/ui_widgets.py` | 共用 UI 元件（`section_header`、`sparkline`；`kpi`） | 無 L1 依賴 |

**設計原則**：
- 所有 `render_*` 函式接受純資料 dict，不自行抓取資料
- Plotly 圖表以 `st.plotly_chart` 渲染，支援互動縮放（NV：未驗證）
- `st.session_state` gate pattern：大按鈕（開始診斷/計算組合）觸發後持久化狀態，避免 AI 按鈕 rerun 時閘門失效（NV：未驗證）
- **結論先行，數據在後**：渲染順序以現行五頁 IA(`src/ui/views/`)與 PROJECT_RULES 為準
- **禁止 `st.expander` 隱藏核心結論**：停損點位、體制燈號、評分結果全展開顯示，確保決策透明度（NV：未驗證；程式現況未全面遵守）
- **延遲執行（Lazy Execution）**：重運算（如 ETF 效率前緣蒙地卡羅，樣本數見 `shared/signal_thresholds.EFFICIENT_FRONTIER_N_SIM`）宜以獨立按鈕／Checkbox Gate 擋在點擊之後觸發，嚴禁在頁面載入或切換 Tab 時自動執行

---

#### AI 整合（Gemini；現行歸 41·8.2 L3 Service）

| 模組 | 呼叫方式 | Prompt 架構 |
|------|---------|------------|
| `src/services/app_ai_service.py`（L3） | `gemini_call` 金鑰池 round-robin 直呼 Gemini REST；`build_llm_context` | 呼叫端各自組 prompt |
| `src/services/ai_fetcher.py`（L3） | `post_gemini`（多模型重試） | 呼叫端各自組 prompt |

**設計原則（AI 整合邊界）**：
- AI 整合**只讀傳入的靜態 data dict**，不自行呼叫 TWSE / FinMind / yfinance 等外部 API（prompt 內容由呼叫端自評分／策略結果清洗後傳入）
- **禁止 Google Search Grounding**：Gemini Prompt 不得包含 `"tools": [{"google_search": {}}]` 或任何連網查詢指令
- 單向資料流：L1 資料層 → 清洗為靜態 dict → 傳給 AI 純文字推理
- Gemini 回傳強制為 JSON 格式，`re.search` 提取後 `json.loads` 解析（NV：未驗證）
- 結果以 `session_state[_sess_key]` 持久化，跨 rerun 不消失（Gate Pattern 防止重複觸發 LLM）（NV：未驗證）
- **AI 串流輸出（Streaming）**：個股 AI 首席顧問報告使用 `st.write_stream()` + 打字機 generator，消除介面等待焦慮
- Fallback 模型順序以 `src/services/app_ai_service.py` `gemini_call` 為準（2.5-flash-lite → 2.5-flash → 2.0-flash → 2.0-flash-lite）

---

### 2.3 跨層依賴矩陣

> 分層依賴以 PROJECT_RULES.md 41·8.2 五條硬規則與 `tests/test_c3_layering_guard.py` 為準；本章不另列依賴矩陣。

> **關鍵約束**：資料永遠向上流（L1 → L2 → L3 → UI）；禁止反向依賴（見 41·8.2 五條硬規則）。

---

### 2.4 環境變數與 Secrets

| 變數名 | 作用範圍 | 用途 |
|--------|---------|------|
| `GEMINI_API_KEY`（另 `GEMINI_API_KEY_2`…`_6` 金鑰池） | L3（`app_ai_service`、`ai_fetcher`）、L5（`tab_ai_chat`） | Gemini API 金鑰 |
| `FINMIND_TOKEN` | L0（`src/config/config.py` 讀取）、L1（`data_loader`、`daily_data_fetchers`；`leading_indicators` 以參數接收） | FinMind API token |
| `PROXY_URL` | L1（`src/data/proxy/proxy_helper.py`） | NAS Squid Proxy 上游 URL |
| `FRED_API_KEY` | L3（`macro_refresh_service` 讀取，傳入 L1 `macro_core`／`macro_snapshot`） | FRED 經濟資料 API 金鑰 |
| `portfolio_sheet_id` | 雲端儲存（`src/data/portfolio/gsheet_portfolio.py`）| 預設 Google Sheet ID（使用者 in-app 輸入優先，存 `session_state`；存取仍需本人 OAuth） |
| `[google_oauth]` | 雲端儲存（oauth_state）| **OAuth**：`client_id` / `client_secret` / `redirect_uri`；亦可由使用者透過 in-app wizard 寫入 `session_state['custom_oauth_cfg']` |

前 4 項儲存於 Streamlit Secrets（`st.secrets`），部署時不進版控。OAuth 契約見 SPEC.md §8。完整清單以 secrets.toml.example 與 src 讀取點為準。

---

## 3. 資料流向

### 3.1 全域 Session State 架構

`st.session_state` 是全站各 Tab 的共用記憶體，所有資料載入後寫入此處，避免重複抓取。

```
                       st.session_state（全站共用）
  ┌────────────────────────────────────────────────────────────┐
  │  mkt_info          市場評估 dict（`get_market_assessment()` 回傳；含 regime[bull/neutral/bear] / score / max_score / signals / label / exposure_pct / index_price / ma60 / ma120 …）│
  │  jingqi_info       旌旗（市場廣度，上漲佔比 ad_ratio 的 5 日均，%；dict 含 avg/pos/regime/color/label/total/source/is_proxy）│
  │  cl_data           每日總覽資料（intl / tw / tech / inst / inst_date / margin / adl）│
  │  cl_ts             上次更新時間戳（判斷快取是否新鮮）           │
  │  li_latest         先行指標 DataFrame（期貨/PCR/韭菜指數）      │
  │  m1b_m2_info       M1B / M2 年增率與 gap（m1b_yoy / m2_yoy / gap / source / data_month）│
  │  bias_info         年線乖離率 BIAS240                          │
  │  warroom_summary   戰情總結 dict（經 `get_macro_state` 供全站 regime 契約；個股組合頁等跨 tab 共用）│
  └────────────────────────────────────────────────────────────┘
```

---

### 3.2 流程一：個股分析

**觸發**：使用者在「🔬 選股」下「🔬 個股」子 Tab 輸入代號，按「🔍 載入完整分析」。

```
使用者輸入（🔬 選股 → 🔬 個股）
  t2_sid（股票代號）／t2_days（分析週期）／t2_use_normal
  按「🔍 載入完整分析」
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  L5 · tab_stock：ThreadPoolExecutor(max_workers=7) 並行     │
│  ├─ fetch_price_data → L1 StockDataLoader.get_combined_data()│
│  │     K 線＋法人＋融資合併為單一 df；                      │
│  │     價格：Yahoo 還原價 → FinMind；                       │
│  │     法人：FinMind SDK → raw → TWSE T86／TPEx 備援；       │
│  │     融資：FinMind                                       │
│  ├─ fetch_dividend_data                                    │
│  ├─ fetch_financials                                       │
│  ├─ fetch_revenue                                          │
│  ├─ fetch_quarterly                                        │
│  ├─ fetch_quarterly_extra                                  │
│  └─ fetch_stock_news                                       │
└──────────────────────┬───────────────────────────────────┘
                       ▼
┌──────────────────────────────────────────────────────────┐
│  L2 純計算                                                 │
│  ├─ calc_rsi / calc_ibs / calc_volume_ratio / calc_kd /     │
│  │  calc_bollinger / calc_vcp / detect_bollinger_breakout   │
│  ├─ calc_health_score / calc_rs_score                       │
│  │   （`score_single_stock` 屬多檔比較流程，個股頁不呼叫）   │
│  └─ V4StrategyEngine(df, {vix, foreign_futures, pcr}, shares)│
│      .generate_report()（於 stock_sections/section_health_score.py）│
│      ├─ check_macro_veto()                                  │
│      │   VIX + 外資期貨 → 紅黃綠燈＋⬜無法判定（四態）限倉，缺值不補預設│
│      ├─ calc_relative_chips()                               │
│      │   外本比／投本比（近 N 日外資／投信淨買超 ÷ 發行張數）  │
│      └─ chip_analysis／resistance／stop_loss／vcp_breakout／false_breakout│
│  （個股頁的大盤背景改讀 session_state['mkt_info'] 與          │
│    allocation_service.get_macro_regime()）                   │
└──────────────────────┬───────────────────────────────────┘
                       ▼
          ┌─────────────────────────┐
          │  L4 · chart_plotter     │
          │  plot_combined_chart()  │
          │  （由 stock_sections/section_kline_chart.py 呼叫）│
          │  ├─ K 線 + 均線         │
          │  ├─ 成交量              │
          │  ├─ 外資/投信/自營子圖   │
          │  └─ 融資餘額            │
          └────────────┬────────────┘
                       ▼
          ┌────────────────────────────────────────────┐
          │  L5 · stock_sections/* 各章節                 │
          │  ├─ render_chip_radar(sid2)                   │
          │  ├─ assess_unified() → render_unified_verdict_html()（統一判決）│
          │  └─ 「🤖 AI 首席顧問總結」                      │
          │      build_structured_summary_prompt() → gemini_call()│
          └────────────────────────────────────────────┘

最終輸出：個股分析頁（`stock_sections/*` 各章節＋統一判決＋AI 首席顧問總結）
```

**關鍵資料轉換節點**：

| 節點 | 輸入型別 | 輸出型別 | 備註 |
|------|---------|---------|------|
| `StockDataLoader.get_combined_data()` | `str`（代號）, `int`（天數） | `tuple(df, err, stock_name)`（df 含法人／融資欄；與 §4.1 一致） | Yahoo 還原價→FinMind；法人 FinMind→TWSE T86／TPEx 備援 |
| `score_single_stock()`（多檔比較流程） | `DataFrame`, `stock_id`, `stock_name`, `**kwargs` | `dict`（各因子分數） | 多檔比較／問答使用；個股頁改用 `calc_health_score` 等 |
| `market_regime()`（經 `get_market_assessment()`） | 指數收盤／MA60／MA120／外資淨買／廣度／量／M1B-M2 gap | `dict`（regime[bull/neutral/bear]＋score/max_score/signals/label） | 合併後由 `market_assessment_apply.py` 寫入 `session_state['mkt_info']` |
| `build_structured_summary_prompt()` | `subject_title`, `sections: list[dict]`, `news_text`, `overall_question` | `str`（完整 Prompt） | `src/services/ai_structured_summary.py` |

**現行行為**：
- **資料源備援**：`StockDataLoader` 在 FinMind SDK import 失敗（`dl=None`）時，個股價格改走 `_fetch_finmind_price_raw`（v4 HTTP `TaiwanStockPrice`），不再 `NoneType` 崩潰。
- **集保籌碼整合**：`chip_radar.render_chip_radar(sid2)` 由個股主代碼驅動、置於「AI 首席顧問總結」上方，回傳摘要注入 AI prompt 籌碼段。
- **總經判斷單一真相**：全站 regime 由 `shared/regime_arbiter.arbitrate_regime()` 唯一仲裁（`calc_traffic_light()` 回 `effective_regime`），建議持股取自 `allocation_service.get_allocation()`，不再讀 `mkt_info['exposure_pct']`。
- **個股 AI 納入近半年新聞**：`fetch_stock_news(sid, name, 25, recency='6m')`（`src/data/news`）；結果存 `session_state[_ai_sum_key+'_news']`，以可摺疊「📰 近期相關新聞」清單顯示，並以 `news_text` 餵入 `build_structured_summary_prompt`。

---

### 3.3 流程二：ETF 分析

**觸發**：使用者在「🏦 ETF」Tab 輸入代號並點擊「開始診斷」。

```
使用者輸入
  ETF 代號 (ticker)
       │
       ▼
┌──────────────────────────────────────────────┐
│  L5 · etf_tab_single · render_etf_single（經 etf_dashboard re-export） │
│                                              │
│  載入（序列呼叫，spinner）：                  │
│  ├─ fetch_etf_price()     ← yfinance 日K      │
│  ├─ fetch_etf_nav_history() ← FinMind／goodinfo／TWSE OpenAPI／yfinance │
│  ├─ fetch_etf_dividends()  ← 歷史配息紀錄      │
│  └─ fetch_etf_info()       ← 基本資料/規模      │
│                                              │
│  輸出：price_df / nav_df / div_df / info_dict │
└─────────────────┬────────────────────────────┘
                  │
    ┌─────────────▼──────────────────────────────────┐
    │  指標計算層（純函式，無外部 I/O）                  │
    │                                                │
    │  calc_current_yield()    現金殖利率              │
    │  calc_avg_yield()        近 5 年平均殖利率（years=5）│
    │  calc_premium_discount() 折溢價率（市價/NAV-1）   │
    │  calc_tracking_error()   追蹤誤差（vs 指數）      │
    │  calc_mdd()              最大回撤（由 etf_scoring_helpers 呼叫）│
    │  calc_cagr()             年化報酬率              │
    │  calc_sharpe()           Sharpe Ratio（由 etf_scoring_helpers 呼叫）│
    │  check_vcp_signal()      VCP 波動收縮訊號         │
    │  _render_bias()          BIAS240 年線乖離率       │
    └─────────────┬──────────────────────────────────┘
                  │
    ┌─────────────▼──────────────────────────────────┐
    │  AI 決策（選用）                                 │
    │                                                │
    │  build_structured_summary_prompt(sections, news_text) │
    │  → gemini_fn(prompt, max_tokens=1600) → 白話總結 markdown │
    └────────────────────────────────────────────────┘

ETF 組合子頁（render_etf_portfolio）額外流程：
  使用者輸入多支 ETF + 持倉比例
       │
       ├─ 相關係數矩陣計算 → 熱力圖（價格報酬 Pearson）
       ├─ 持股 Overlap 矩陣 → 熱力圖（fetch_etf_holdings + Σmin / Jaccard）
       │     └  來源：yfinance funds_data（海外）→ 台灣 Yahoo 股市 holding 頁（台股，經 proxy_helper.fetch_url）→ 全敗回 None
       ├─ 主動 ETF 弱勢度檢測 → ProgressColumn 表格
       │     │  is_active_etf 過濾 → calc_weakness_metrics
       │     │  大跌弱勢率 / 反彈弱勢率 / 連敗季數 / TE%
       │     └  連敗 ≥ 2 季 → 紅卡換股建議
       ├─ 與 0050 累積報酬比較、VaR、效率前緣、壓力測試
       ├─ 效率前緣（`compute_efficient_frontier`：Dirichlet 隨機配置雲，樣本數 `EFFICIENT_FRONTIER_N_SIM`）
       └─ （組合 AI 見獨立「🧬 AI」子頁 `etf_tab_ai.render_etf_ai()`；本頁寫入 `etf_portfolio_data` 供其讀取）
```

前進式驗證屬 `src/compute/screener/forward_test.py` ＋ `src/services/forward_test_service.py`（見本檔前言）。

---

### 3.4 流程三：每日市場總覽

**觸發**：使用者點擊「🚀 一鍵更新全部數據（總經 + 籌碼 + 先行指標）」。

> **嚴格原則**：進頁 0 並發 0 抓取，必須使用者明確點按鈕才觸發。
> 副作用：所有資料區塊冷啟動顯示「更新後顯示」placeholder，由 `_show_market_data` gate 統一控制。

```
點擊更新按鈕
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  並發任務（`macro_fetch_orchestrator.fetch_macro_bundle`， │
│  ThreadPoolExecutor，max_workers=job 數；重載入時 7 個）   │
│                                                          │
│  _job_intl()   yfinance 國際指數（SOX/DJI/DXY/10Y）        │
│  _job_tw()     yfinance 台股指數（^TWII/匯率）              │
│  _job_tech()   yfinance 科技股（NVDA/TSMC/AAPL…）          │
│  _job_inst()   data.daily · fetch_institutional()         │
│                  └─ TWSE BFI82U；空值時由 orchestrator 以 FinMind 補救 │
│  _job_margin() data.daily · fetch_margin_balance()        │
│                  └─ FinMind → MI_MARGN → HiStock → Goodinfo → Yahoo → 鉅亨網 │
│  _job_adl()    data.daily · fetch_adl()                   │
│                  └─ yfinance ^TWII 估算（pkl 快取 30 分）  │
└──────────────────────┬───────────────────────────────────┘
                       │（全部完成後合併）
                       ▼
         ┌─────────────────────────┐
         │  （併在上方池內 `li` job）│
         │  build_leading_fast()   │
         │  ├─ FinMind 外資期貨 TX/MTX 淨部位 │
         │  ├─ 選擇權 PCR（FinMind TXO 估算）│
         │  └─ 韭菜指數             │
         └────────────┬────────────┘
                      │
         ┌────────────▼────────────┐
         │  market_strategy        │
         │  market_regime()        │
         │                         │
         │  輸入：MA60／MA120 連3日確認＋斜率、外資淨買、廣度(選填)、M1B-M2 gap(選填；目前停用)；成交量只觸發瘋牛 signal 不計分 │
         │                         │
         │  輸出：mkt_info dict     │
         │   regime / score /       │
         │   label / exposure_pct  │
         └────────────┬────────────┘
                      │
         ┌────────────▼────────────┐
         │  macro_helpers          │
         │  calc_traffic_light()   │
         │  （決策樹委派 regime_arbiter）│
         │                         │
         │  主要驅動：regime        │
         │  緊急覆蓋：defense /     │
         │           health < HEALTH_DEFENSE_THRESHOLD(35) │
         │                         │
         │  輸出：tl dict (24 keys) │
         │   icon / label /         │
         │   color / action / sub  │
         │   health / conf /        │
         │   missing_sources       │
         └────────────┬────────────┘
                      │
         ┌────────────▼────────────┐
         │  _render_traffic_light()│
         │  + mkt_info（合併看板）  │
         │                         │
         │  擋燈 gate（獨立故障域 conf_groups）：│
         │  任一域條件不成立 → 「⏸️ 資料不足，無法判斷市場狀態」卡 + 列缺項，early-return │
         │                         │
         │  通過時渲染：①主燈號＋操作建議 ②市場評分/指數/持股% ③信號 badges │
         └─────────────────────────┘
                      │
                      ▼
          後續 Section 渲染（順序執行）：
          （順序見 `src/ui/tabs/macro/__init__.py` reading order）
          §二  拐點／市場狀態
          §一/§六/§七  長期桶
          §八  總經拼圖
          §五  短線急殺
          全球風險桶
          §三  籌碼
          §九  跨桶規則決策（離線規則引擎，五維度卡）
          §十一  AI 總裁決（Gemini × RSS 新聞）
          （§十 歷史驗證已封存）
```

---

### 3.5 資料新鮮度管理

| 快取機制 | 適用資料 | 有效期 | 過期策略 |
|---------|---------|-------|---------|
| **`_URL_CACHE` dict（Storm Shield）** | **`fetch_url()` 所有外部 HTTP 請求** | **300 秒** | **相同 URL+params 直接命中記憶體快取，嚴禁重複衝擊 NAS/外部 API** |
| `@st.cache_data(ttl=TTL_1HOUR)` | 個股 K 線＋法人＋融資（`StockDataLoader._get_combined_data_body`）、總經 yfinance 單檔（`_fetch_single_cached`）、ADL（`fetch_adl`） | 60 分鐘 | Streamlit 自動失效，重新抓取 |
| `@st.cache_data(ttl=1800)`（`TTL_30MIN`） | 每日大盤資料（BFI82U 三大法人 `fetch_institutional`、融資 `fetch_margin_balance`）、先行指標（`leading_indicators.py` 各 fetcher） | 30 分鐘 | 同上 |
| `_pkl_get/put` pickle 檔 | 三大法人、融資餘額 | `src/config/data_config.py::TTL_CONFIG`：`institutional`＝`TTL_30MIN`（1800 s）、`margin_balance`＝`TTL_30MIN`（1800 s）（`volume` 為 600 s） | 按「🆕 強制重抓最新（清快取）」觸發 `_pkl_clear_all()` 強制清除；其餘依 mtime＋TTL 過期 |
| `session_state['cl_ts']` | 最後更新時間戳 | 30 分鐘 | 超過後燈號顯示「等待中」，拒絕渲染過期數據 |
| process-level `dict`（`data_loader_inst_fetchers._T86_DAY_CACHE`） | TWSE T86 / TPEx 當日資料 | 程序生命週期（失敗採短 TTL 負快取，見該檔註解） | 僅限同一 Python 程序，Cloud 重啟後清除 |

> **嚴格原則**：任何資料來源全部失敗時，回傳 `None`（N/A），不得以跨次執行的舊值冒充當日資料；`_last_inst`／`_last_margin` 僅作失敗時的帶日期 fallback，須標示非當日。

> **防誤判設計**：燈號渲染前先比對 `cl_ts` 與當前時間。若快取超過 30 分鐘，`_tl_placeholder` 顯示「⏳ 燈號等待中（上次更新 N 分鐘前，已過期）」，不渲染過時的多空訊號，避免誤導投資決策。

> **App 初始化閘門**：`app.py` 以 `'_app_boot_done' not in st.session_state` 讓下列動作每個 Session 只做一次：從 URL 還原選股代號（`sid`→`_qp_sid`）與 Sheet ID 綁定（`restore_sheet_binding_from_query()`）；不清 `st.cache_data`，也不從 URL 還原 `chips_loaded`（避免空 session 被渲染成「已載入」）。

> **Streamlit 環境封印（`.streamlit/config.toml`）**：`runOnSave = false`（禁止存檔自動重載）、`[logger] level = "warning"`（不靜音框架警告）。

#### 冷啟動完全停機：使用者點按鈕才抓資料

冷啟動 **0 並發 0 抓取**，必須使用者明確點按鈕（避免部分資料即觸發燈號計算、新舊混雜誤導決策）。

```
冷啟動：                [無動作] 所有資料區塊顯示 placeholder「更新後顯示」
                        燈號區顯示「⏳ 燈號等待中（尚無資料）」
                        │
                        ▼
使用者點「🚀 一鍵更新全部數據」 (do_refresh=True，同步 chips_loaded=True)
                        │
                        ▼ on_click callback（分兩顆按鈕，見 handlers.py）：
                          一般更新 `_on_refresh_click`：只做 ③，吃既有 @st.cache_data TTL 暖快取
                          強制重抓 `_on_force_clear_click`（「🆕 強制重抓最新（清快取）」）：
                             `_pkl_clear_all()` + ① + ② + ③
                          ① st.cache_data.clear()
                          ② proxy_helper._URL_CACHE.clear() + reset_proxy_cache()
                          ③ session_state pop 14 key（cl_data / cl_ts / mkt_info /
                             jingqi_info / li_latest / warroom_summary /
                             _last_inst / _last_inst_date / _last_margin /
                             futures_net / adl_debug_msg / _ndc_hist_cache /
                             _ndc_li_cache / _fi_streak_cache）
                        │
                        ▼ 7 job 全量並發：
                          [輕量] intl + tw + tech
                          [重量] inst + margin + adl + li_fast
```

**設計理由**：
- `_render_traffic_light` 判**獨立故障域**（`conf_groups`：^TWII 域活著、兩個獨立域至少 1 個活著、health 至少 1 條腿），任一不成立即擋燈並列出缺項；`conf < 70` 只在上游缺 `conf_groups` 時當退回門檻（現碼：`src/ui/tabs/macro/handlers.py`）
- 一般更新吃暖快取、不清其他頁快取；要「全部重新下載」按「🆕 強制重抓最新（清快取）」
- `chips_loaded=True` 僅表示「本 session 按過更新」，**不**從 URL 還原（`app.py` 會刪除 `chips` 參數，避免空 session 被當成已載入）

#### 頂部總經指南針：按鈕觸發即時抓取

`src/ui/render/app_render.py:154` `render_macro_compass()` 渲染頂部三卡（由 `app.py:850-851` 呼叫）（VIX × 10Y × S&P 500 vs 60MA）。

進頁不抓資料；右上「📡 抓取最新 / 🔄 重抓」按鈕觸發 `_do_fetch()` callback，按了才寫 `st.session_state['_macro_compass_cache']`。

**設計理由**：避免「進頁顯示上次抓到的舊值」誤判 — 收盤後、盤前、離線時的過時數字會讓使用者以為是當下行情。改成按鈕觸發後，**按的當下＝盤面當下＝決策當下真實狀態**，語意一致。副標動態顯示「即將抓取（無快取）」or「更新於 HH:MM:SS」讓資料新鮮度可追溯。

#### Google Sheet 雲端儲存：使用者持股組合可攜

`src/data/portfolio/gsheet_portfolio.py` 的 5 個核心函式（`is_configured` / `list_portfolios` / `load_portfolio` / `save_portfolio` / `delete_portfolio`；另有個股觀察清單與 forward-test 分頁函式）支援多組命名持股組合，管理入口為「📁 組合管理」(`src/ui/tabs/portfolio_manager.py`)（攻擊組合 / 存股組合 / 老婆帳戶 …）跨 session、跨裝置儲存。

**Schema**（worksheet `portfolios`；同檔另有 `stock_watchlist`、`forward_test_picks` 兩分頁）：

| 欄位 | 型別 | 說明 |
|------|------|------|
| `name` | str | 組合名稱（多組以多列共用同表） |
| `ticker` | str | 股票/ETF 代號（自動 upper） |
| `lots` | float | 持有張數（1 張 = 1000 股） |
| `avg_price` | float | 平均買入價格 |
| `updated_at` | str | `YYYY-MM-DD HH:MM:SS` 寫入時間戳 |

**設計**：
- 依賴 `gspread` + `google-auth`，認證僅 OAuth（使用者以 Google 登入，secrets `[google_oauth]` 或 in-app wizard 設定 client）；Sheet ID 由使用者輸入（`session_state['portfolio_sheet_id']`），secrets `portfolio_sheet_id` 只作預設；未登入一律 fail closed（`LoginRequiredError`）
- 讀取（list／load）以 `st.cache_data` 快取，快取鍵含 identity 與讀取世代；寫入後 `clear_read_cache()` 失效
- 未登入或未選 Sheet ID 時 `is_configured()` 回 `False`，UI 顯 warning 不爆炸 — 純可選增強功能
- 同名儲存：僅取代同名且可載入的列、其餘列原樣保留，整張表單次 `ws.update`；刪除：重寫整張 worksheet 並跳過該組；表頭不符則在任何寫入前拒絕（`SheetSchemaMismatchError`）
- 載入後預設資料改變 → `_editor_sig` 改變 → `st.data_editor` key（`etf_p_table_{_editor_sig}`）換新，新資料流入 `_default_df`
- 儲存讀 `edited_df`（data_editor 回傳值）而非 `st.session_state['etf_p_table']` — 後者在 data_editor 場景儲存的是 edit-deltas (`{'edited_rows', 'added_rows', 'deleted_rows'}`)，不是完整 DataFrame

**設計理由**：Streamlit Cloud 多人共用且容器重啟會洗，本地檔不持久；下載/上傳 JSON 則需手動管理檔案。Google Sheet 一次設定、跨裝置自動同步、Sheet 也可手動編輯查看，是兼具可攜性與低門檻的方案。OAuth client 設定在 secrets／wizard，Sheet 存取仍由使用者本人 OAuth token 與 Sheet ACL 控制。

#### ETF 組合 + 葡萄串去重：AI 與配息分布單一入口

組合 AI 與 12 月配息分布各保留單一入口，避免同一資訊在多處重複顯示。

**處置**：
- **AI 收斂**：組合 AI 只保留 `etf_tab_ai.py`（戰情研判報告 + 自由提問 + 主動 ETF 弱勢度整合，功能最完整）。`etf_portfolio_data` session_state 由 `etf_tab_portfolio` 寫入，讀者為 `etf_tab_ai`、`health_inspector`、`macro_registry_patch`、`data_registry_scanner`；組合層不再於末尾呼叫統一 AI 元件。
- **配息收斂**：葡萄串主視圖（`_render_propose_subtab`）：已載入組合時評估持股的月月領覆蓋；未載入時 fallback「💡 從高股息 10 檔自動挑選最佳組合」（`_render_curated_recommendation`）。持股的 12 月配息分布仍以 `etf_tab_portfolio`「💰 配息日曆 × 年度現金流預估」為唯一入口。

**單一入口原則**：
| 層級 / 功能 | 唯一入口 | 不得重複實作的功能 |
|-------------|----------|------------------|
| 單檔 ETF AI 評斷 | `etf_tab_single`（`build_structured_summary_prompt` + `gemini_fn` 白話總結） | — |
| 組合 AI 評斷 | `etf_tab_ai.py`（戰情報告 + 自由提問） | —（`etf_tab_portfolio` 不再重複渲染 AI） |
| 自家持股 12 月配息 | `etf_tab_portfolio` 配息日曆 | `grape_ladder` 不另做持股配息評估 |
| 從零挑選月配組合 | `grape_ladder._render_propose_subtab` | — |

> **不抓融資維持率**：Streamlit Cloud 非台灣 IP，經代理仍常 8s+ 失敗，現行只抓融資餘額（`fetch_margin_balance`）。

---

## 4. 核心函式 I/O 定義

> 本節按分層列出各模組的核心公開函式（路徑以 `src/<層>/…` 實際位置為準，各子節標題標明）。格式統一為：函式簽名（無實作）、輸入參數、回傳值、副作用。

---

### 4.1 L1 資料層

#### `src/data/core/data_loader.py` / `data_loader_inst_fetchers.py` / `src/data/daily/daily_data_fetchers.py`

---

**`_get_t86_day(ds)`**（`data_loader_inst_fetchers.py`）

| 項目 | 說明 |
|------|------|
| 輸入 | `ds: str` — 日期字串，格式 `YYYYMMDD` |
| 輸出 | `dict` — `{股票代碼: {'外資': float, '投信': float, '自營商': float}}`（單位：張；缺欄或守衛不過者為 NaN，不補 0），抓取失敗回傳 `{}` |
| 副作用 | 結果寫入進程級 `_T86_DAY_CACHE`；暫時性失敗（網路 None／例外）記入 `_T86_FAIL_TS`，TTL_15MIN 內不重打；`stat != OK`（如假日）永久快取空 dict |
| 備援 | 本函式是 TWSE T86 備援段（由 `_fetch_twse_inst_fallback` 逐日呼叫）；主來源為 `_fetch_finmind_inst_raw()`（FinMind） |

---

**`StockDataLoader.get_combined_data(stock_id, days, use_adjusted=True, *, strict=False)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `stock_id: str` — 台股代號（如 `'2330'`）；`days: int` — 載入天數；`use_adjusted: bool=True` — 還原 K 線；`strict: bool=False` — True 時暫時性失敗照樣往上拋 |
| 輸出 | `tuple[DataFrame \| None, str \| None, str \| None]` — `(df, err, stock_name)` |
| `df` | 單一 DataFrame：小寫欄 `date / open / high / low / close / volume`（日頻升序）＋法人欄 `外資 / 投信 / 自營商 / 主力合計`（單位：張，正買負賣）＋融資融券欄；來源記於 `df.attrs['price_src'/'inst_src'/'margin_src']` |
| 副作用 | `_get_combined_data_body` 以 `@st.cache_data(ttl=TTL_1HOUR, max_entries=64)` 快取；暫時性失敗不入快取並經 `shared.fail_cooldown` 退避；多源備援（價格／法人／融資各自 fallback，來源標於 `df.attrs`） |

---

**`fetch_institutional(date_str=None)`**（`src/data/daily/daily_data_fetchers.py`）

| 項目 | 說明 |
|------|------|
| 輸入 | `date_str: str \| None` — 預設 None（取最近交易日）；自該日起最多回推 7 個平日 |
| 輸出 | `tuple[InstNetDict \| dict, str]` — `(inst_dict, date_str)`；全失敗回 `({}, date_str)` |
| `inst_dict` | `{ '外資及陸資': {'net': float}, '投信': {'net': float}, '自營商': {'net': float} }`（單位：億元；未觀測列預填 0.0 並記於 `unobserved_net`） |
| 第二元素 | 實際命中的交易日 `YYYYMMDD`（來源固定為 TWSE BFI82U，記於 provenance log） |
| 副作用 | `@st.cache_data(ttl=TTL_30MIN)`＋pickle 快取＋provenance log |

---

**`fetch_margin_balance(date_str)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `date_str=None` — 保留參數，內部自行取最近交易日（週末往前推） |
| 輸出 | `float \| None` — 全市場融資餘額（億元）；6 路備援全失敗回 `None`（不補 0） |
| 副作用 | `@st.cache_data(ttl=TTL_30MIN)`＋pickle 快取；數值須通過融資 sanity 區間，否則棄用改走下一來源 |

---

#### `src/data/macro/leading_indicators.py`

---

**`build_leading_fast(days, token)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `days: int = 7` — 回溯天數；`token: str = ""` — FinMind API Token |
| 輸出 | `DataFrame \| None` — 欄位含 `外資大小 / 選PCR / 外(選) / 未平倉口數 / 韭菜指數 / …`（底線開頭欄為內部 marker：`_date`／`_pcr_src`／`_is_stale`）；無資料且無可用 stale 快取時回 `None` |
| 副作用 | 跨 session pickle 快取（30 分鐘 TTL，僅主來源有資料才寫）；暫時性失敗時回退過期 pickle 並標 `is_stale`（超過 `_STALE_MAX_AGE_MIN` 則回 `None`）；函式本身不寫 session_state |
| 用途 | 先行指標快速版（純 FinMind，無 TAIFEX 爬蟲，零多線程） |

---

**`finmind_get(dataset, data_id, start_ymd, end_ymd, token)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `dataset: str` — FinMind 資料集代號；`data_id: str` — 標的代號；`start/end_ymd: str` — 日期範圍 `YYYYMMDD` |
| 輸出 | `DataFrame` — 原始 FinMind JSON 轉換結果；失敗回傳空 DataFrame |
| 副作用 | 薄 re-export，實作於 `src/data/core/finmind_client.finmind_get`（timeout=25、retries=2；失敗回空 DataFrame 並記 log） |

---

**`taifex_pcr(start_ymd, end_ymd)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `start_ymd, end_ymd: str` — 日期範圍 `YYYYMMDD` |
| 輸出 | `dict[str, float]` — `{日期: PCR 值（%，區間 20–500）}`；失敗回空 dict |
| 副作用 | TAIFEX POST 請求（`taifex_post`）；例外時 stderr log 並回已累積結果 |

---

### 4.2 L2 評分層與相鄰共用模組（各子節標題標明實際路徑與層別）

#### `src/compute/strategy/tech_indicators.py`

**設計原則**：純技術指標計算，**零 Streamlit / 零 session state 依賴**，可在 CLI / pytest 環境直接 import。輸入皆為 `pandas.DataFrame`（必含 `close / high / low / volume` 欄位），失敗統一回 `None`（`calc_kd` 回 `(None, None)`；不丟例外）。`calc_rsi` 數學 kernel 委派 `src.compute.scoring.scoring_engine.compute_rsi`。

| 函式 | 簽名 | 用途 |
|---|---|---|
| `calc_rsi` | `(df, period=14) -> float \| None` | 相對強弱指標 RSI |
| `calc_ibs` | `(df) -> float \| None` | 內部強度 `(Close-Low)/(High-Low)` |
| `calc_volume_ratio` | `(df, period=5) -> float \| None` | 量比 = 今日量 / N 日均量 |
| `calc_kd` | `(df, period=9) -> tuple[float, float] \| (None, None)` | KD 隨機指標（EMA 平滑） |
| `calc_bollinger` | `(df, window=20, mult=2) -> dict \| None` | 布林通道（鍵：`upper/lower/ma/bw/bw_mean/price/near_upper`） |
| `calc_vcp` | `(df, n_swings=3) -> dict \| None` | Volatility Contraction Pattern |
| `calc_ma_series` / `calc_bollinger_width_series` / `calc_kd_series` | series 版（供 picker 類篩選器） | 逐日序列 |
| `kd_cross_state` / `analyze_kd_state` | `(df, period=9)` | KD 交叉／狀態判讀 |

**呼叫端**：`src/ui/tabs/tab_stock.py`（個股深度分析）、`src/ui/tabs/stock_grp_sections/section_batch_fetcher.py`（比較排行）、`src/compute/notify/technical_snapshot.py`、`src/compute/strategy/stock_research_facts.py`。

---

#### `src/compute/scoring/scoring_helpers.py`

**設計原則**：純評分函式，**零 Streamlit / 零 session state 依賴**；因子配分讀 L0 SSOT `shared/health_score_factors.py`。

| 函式 | 簽名 | 用途 |
|---|---|---|
| `calc_fundamental_score` | `(qtr_df, yearly_df, avg_div) -> dict` | 基本面四維評分（獲利 / 成長 / 股利 / 估值，各 0-3 分） |
| `calc_health_score` | `(df, rsi, ibs, vr, k_val, d_val, bb) -> tuple[int, dict]` | 綜合健康度評分 0-100（6 因子，配分見 `shared/health_score_factors.HEALTH_SCORE_FACTORS`，合計 100） |
| `health_grade` | `(score) -> tuple[str, str, str, str]` | 分數 → (等級標籤, 顏色 hex, css class, emoji) |

**呼叫端**：`src/ui/tabs/tab_stock.py`、`src/ui/tabs/stock_sections/section_health_score.py`、`src/ui/tabs/stock_grp_sections/section_batch_fetcher.py`、`src/ui/render/app_render.py`。

---

#### `src/ui/render/ui_widgets.py`（UI 層純 HTML 字串生成器）

**設計原則**：純 HTML 字串生成器，**零 Streamlit / 零 session state 依賴**，呼叫端用 `st.markdown(..., unsafe_allow_html=True)` 渲染。

| 函式 / 常數 | 用途 |
|---|---|
| `explain_box(term, simple_explain, detail='')` | 術語說明框 |
| `traffic_light(value, good_cond, bad_cond, ...)` | 紅綠燈指示器 |
| `beginner_kpi(title, value, plain_meaning, ...)` | 初學者 KPI 卡 |
| `show_term_help(term)` | 術語對照表查詢 |
| `kpi(title, value, sub='', color, border)` | 一般 KPI 卡 |
| `strategy_box(icon, strategy, logic)` | 策略邏輯框（舊名 `teacher_box` 為過渡 alias，定義於 ui_widgets.py 檔尾） |
| `strategy_conclusion(strategy, indicator_val, conclusion, ...)` | 策略結論（自動配色）；舊名 alias 保留 |
| `STRATEGY_VALUATION` / `STRATEGY_FINANCIAL` / `STRATEGY_TECHNICAL` + `_to_strategy(strategy)` | 策略代號常數（`策略1`/`策略2`/`策略3`）→ icon。caller 直接傳代號，不再有人名字典 |
| `signal_box(label, color, desc='')` | 訊號方塊 |
| `cond_badge(ok, label)` | 條件徽章（tab_macro 五維點火列） |
| `strategy_label(strategy)` / `STRATEGY_SCOPE` / `STRATEGY_LABELS` | 策略代號 → 顯示字串 SSOT |
| `BREADTH_*` / `breadth_kpi_title` | 市場廣度名詞 SSOT |
| `TERM_EXPLAIN: dict` | 15 個術語白話對照（含由 `BREADTH_TERMS` 生成的廣度 5 條） |

---

#### ETF 三層分檔（etf_fetch / etf_calc / etf_render）與 `etf_dashboard.py` shim

etf_dashboard.py 為 re-export shim，內部 helper 下沉到 3 個按職責分離的子模組。etf_tab_* 可含函式內 late import 以避循環。

| 模組 | 角色 | 依賴 |
|---|---|---|
| `src/data/etf/etf_fetch.py`（L1） | 純 I/O：價格 / 配息 / 基本資訊 / 費用率（SITCA→元大(主動式)→yfinance；缺失回 None 不補 0）/ NAV（FinMind→goodinfo→TWSE→yfinance，另有 FinMind 過舊資料兜底）/ 類股漲跌 / 新聞 | streamlit + pandas + yfinance + `shared.*` / `src.config` / `src.data.proxy` / `src.data.core.provenance`（不依賴 compute／ui 層） |
| `src/compute/etf/etf_calc.py`（L2） | 純算：殖利率 / 總報酬 / 折溢價 G1-G3 守門員 / 風險指標 (TE/MDD/CAGR/Sharpe/Beta) / VCP / 同儕排名 / 持股重疊與 weakness / `_compute_etf_warroom_row` | `src.data.etf`（etf_fetch）、`etf_helpers`、`shared.*` |
| `src/ui/render/etf_render.py`（UI） | Streamlit/Plotly UI：MACRO_ALLOC 配置橫幅 / 走勢圖 / BIAS / 投組 vs 基準 / 效率前緣 / 類股熱力圖 / `_strategy_conclusion` / `_check_sector_exposure` | `src.services.etf_sector_service`（新聞／類股）、`src.services.ai_structured_summary`、`shared.*`（不直接依賴 etf_fetch） |
| `src/ui/etf/etf_dashboard.py` | Public API shim — re-export 50 個 symbol + 3 個 tab 入口（render_etf_single / render_etf_portfolio / render_etf_ai） | `src.data.etf`、`src.compute.etf`、`src.ui.render`、3 個 etf_tab_*.py |

**依賴方向**：

```
   etf_fetch  (葉節點 / 純 I/O)
       ↑
   etf_calc   (依賴 etf_fetch)
       ↑
   etf_render (UI；經 services 取新聞／類股，不依賴 etf_fetch)

 etf_dashboard.py  (re-export shim：彙整三層與 3 個 etf_tab_*)
       ↑
 下游（app 等）經 `src.ui.etf` 取用
```

**關鍵設計決策**：
- `_compute_etf_warroom_row` 雖混 fetch + calc，仍歸 `etf_calc`（calc 可依賴 fetch，反向不可）
- `_safe_float` / `_NAV_MIN` / `_NAV_MAX` 留 `etf_fetch`（NAV 解析配套）
- `_fetch_sector_returns` 留 `etf_fetch`（雖含 st.warning，但本質仍是 I/O）
- `_strategy_conclusion` 為薄殼，內部對 `ui_widgets.strategy_conclusion` 採 late import（SSOT 收斂，簽名不變）

#### 停利停損面板 K 線圖（`src/ui/tabs/stock_sections/section_when_buy_sell.py`）

**位置**：`src/ui/tabs/stock_sections/section_when_buy_sell.py`（停利停損面板之後的「關鍵價位 K 線圖」區塊）。

**結構**：
- Plotly subplots 2 rows（價 78% / 量 22% 共享 x 軸）
- 近 180 個交易日，MA20 (粉紅) + MA100 (青)
- 9 條固定 add_hline 水平線＋1 條條件性加碼點（每條有顏色 + 虛線樣式 + 左上角價位標籤；百分比標籤由 `STOP_PROFIT_T1_PCT`／`STOP_PROFIT_T2_PCT`／`STOP_LOSS_DEFAULT_PCT`／`HARD_STOP_LOSS_PCT` 插值）：

| 線 | 來源變數 | 顏色 | 樣式 |
|---|---|---|---|
| 停利 2 | `tp2_p` | #58a6ff | dash |
| 停利 1 | `tp1_p` | TRAFFIC_GREEN | dash |
| 壓力 (20D high) | `hi20_p` | #f0883e | dot |
| 初步目標（1:1對稱） | `_target1` | #2ea043 | dashdot |
| 5MA 停利 | `_ma5` | #FFD700 | solid |
| 支撐 (20D low) | `lo20_p` | #1f6feb | dot |
| 月線停損 | `_sl_ma20` | #8b949e | dot |
| 停損 | `sl_p` | TRAFFIC_RED | dash |
| 硬停損 | `_sl_hard` | #a40e26 | dashdot |
| 加碼點（條件性） | `_add_pt` | #a371f7 | dashdot |

**邊界處理**：try/except 包覆；`_add_pt` 用 `locals().get()` 防 NameError；MA 欄位缺失即時 rolling 補算；y ≤ 0 時不畫線。

#### `src/ui/tabs/tab_helpers.py` 跨 tab 共用純函式

| 函式 | 用途 |
|------|------|
| `parse_cash_flow_ratio(value, threshold, strict)` | 現金流量比率解析 |
| `format_condition_emoji(value)` | 條件值 → emoji |
| `safe_get(value)` | NaN 過濾 |
| `safe_ma(df, n)` | 安全取 MA |

**依賴方向**：

```
tab_helpers.py  (葉節點 / 純 Python + pandas，零 streamlit / plotly)
       ↑
tab_stock.py / tab_macro.py / stock_sections/* / stock_grp_sections/*  (module-level import)
```

**設計原則**：
- 零 Streamlit / Plotly：可被任何模組安全引用
- 防呆優先：對 None / NaN / 缺欄位皆有 fallback path
- 顯式參數：`strict=True/False` 取代隱式 bool 位置參數
- 對應測試：`tests/test_tab_helpers.py`

#### `macro_helpers.calc_traffic_light` / `tab_helpers.final_recommendation` / B 項 1Q fallback

| 函式 | 位置 |
|---|---|
| `calc_traffic_light(mkt_info, jingqi_info, cl_data, li_latest, *, health_defense_threshold=None, bull_min_score=None)` | `src/compute/macro/macro_helpers.py` |
| `final_recommendation(row, score_map)` | `src/ui/tabs/tab_helpers.py` |

**`macro_helpers.py` 設計**：獨立模組（非併入 `tab_helpers.py`），避免跨 tab 共用層引入 tab_macro 專屬決策邏輯；零 Streamlit/Plotly 依賴，僅用 stdlib + pandas。

**`src/services/financial_health_engine._no_ai_survival` B 項分支策略**（另有 `_cf_gap`＝現金流量表缺 → `NA_NO_CASHFLOW`／N/A 分支，優先於 1Q 估算）：

| `b_item_5y.status` | b_val | b_display | b_st | 適用情境 |
|---|---|---|---|---|
| `"ok"` | 5y 實際值 | `"127.3%（5年實際）"` | Pass/Fail | 正常 production（tab_stock/tab_stock_grp 預填） |
| `"insufficient_data"` | None | `"N/A（上市未滿5年）"` | Fail | 新上市股票 |
| `"error"` | None | `"N/A（5年歷史資料未取得）"` | N/A | API 失敗（保守標 N/A 不單季推估） |
| **缺 key** | **1Q 估算** | **`"XX.X%(1Q估)"`** | **Pass/Fail** | **unit test / legacy 呼叫端** |

公式：`b_val = OCF / (capex + max(inv-inv_p, 0) + div) × 100`；`b_denom ≤ 0` → display `"N/A"`、status N/A。

#### `src/compute/etf/etf_helpers.py` ETF 共用純函式

| 函式 | 位置 |
|---|---|
| `auto_role(tk)` + `_CORE_TICKERS` | `src/compute/etf/etf_helpers.py` |

**`etf_helpers.py` 設計**：零 Streamlit/Plotly 依賴；`_CORE_TICKERS` 改用 `frozenset` 防呆（測試實證 `.add()` raise AttributeError）。`auto_role` 為 public module API（無 underscore），與 `tab_helpers` 慣例一致；etf_tab_portfolio 於頂層 import（無循環風險）。

#### `macro_helpers.{rp_ts, rp_entry, rp_scalar}` data_registry 三函式

| 函式 | 位置 |
|---|---|
| `rp_ts(df)` | `src/compute/macro/macro_helpers.py` |
| `rp_entry(df, cat, freq)` | `src/compute/macro/macro_helpers.py` |
| `rp_scalar(val, cat, freq, proxy_date)` | `src/compute/macro/macro_helpers.py` |

**設計理念**：
- `_QE_MAP`（季度標籤映射）由原 closure scope 提至 `macro_helpers.py` 模組級私有常數，方便 unit test 直接驗證 Q1-Q4 對應。
- `rp_scalar` 的 `proxy_date` 改為**顯式參數**（原 closure capture `_proxy_rp`）— 純函式化的關鍵，移除對 `st.session_state.cl_ts` 的隱式依賴；單元測試可傳任意日期字串驗證行為。
- `rp_ts`／`rp_entry`／`rp_scalar` 為 public API（無 underscore prefix），與 `calc_traffic_light` 同一模組並列。
- `rp_ts` 內 pandas import 改為 macro_helpers.py 頂部 `import pandas as pd`（與既有 `calc_traffic_light` 的 duck-typing 風格不同 — 因為 `rp_ts` 必須用 `pd.to_datetime` / `pd.Timestamp` / `pd.isna` API）。

**呼叫端**：`src/services/macro_registry_patch.py`、`src/ui/tabs/macro/section_mid.py`；`proxy_date` 由呼叫端（`_proxy_rp`）顯式傳入 `rp_scalar`，不再隱式讀 `st.session_state.cl_ts`。

#### `ui_widgets.cond_badge` 條件徽章函式

**位置**：`src/ui/render/ui_widgets.py`；呼叫端：`src/ui/tabs/macro/section_mid.py`（五維點火條件列）。

**設計理念**：
- `cond_badge` 為 public API（無 underscore prefix），與 `ui_widgets` 其他函式（`explain_box` / `traffic_light` / `kpi` / `signal_box` ...）並列。
- 配色語意：`True` → `TRAFFIC_GREEN`（達成）；`False` → `#484f58` 灰（未達成）。利用 `f'{c}22'` 的 hex `+22` alpha 製造背景淡色 + 邊框 / 文字深色的對比。
- 真值判斷：直接用 Python `if ok else`，0 / None / '' 自動視為 False（與呼叫端 `_ring1_pass`、`_cA`-`_cG` 等 boolean / int / None 變數混用相容）。

`tests/test_ui_widgets.py` 含去識別化守衛：`ui_widgets.py` 原始碼與渲染輸出不得出現人名。

**依賴規則**：
- tab_*.py 不得 `from app import …`（production 現為 0 處；helper 已下沉至 L0–L5 模組）
**四個 TAB 的呼叫端模式**（app.py 內 late import ＋ `_render_tab_isolated` 隔離，任一例外不白屏全站，§1 Fail Loud）：

```python
# app.py（呼叫端，摘要）
with tab_stock:
    from src.ui.tabs import render_tab_stock
    _render_tab_isolated(render_tab_stock, '個股')
```

（其餘 tab_macro／tab_stock_grp／tab_edu 同型，函式名見 `src/ui/tabs/__init__.py`）

---

#### `src/compute/scoring/scoring_engine.py`

---

**`score_single_stock(df, stock_id='', stock_name='', **kwargs)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `df: DataFrame` — 個股 OHLCV；`stock_id / stock_name: str`；`kwargs`：`foreign_buy / trust_buy / dealer_buy`、`revenue_df: DataFrame`、`regime: str`（預設 `'neutral'`）、`short_ratio: float`、`inst_consec_buy: int` |
| 輸出 | `dict` — 完整評分結果（見下表） |
| 副作用 | 無外部 I/O；`calc_trend_score` 會在傳入的 `df` 上補 `MA5/MA20/MA60/MA120` 欄 |

輸出 dict 結構：

| 鍵 | 型別 | 說明 |
|----|------|------|
| `total` | `float` | 綜合總分 0–100 |
| `trend` | `float` | 趨勢分 0–100 |
| `momentum` | `float` | 動能分 0–100 |
| `chip` | `float` | 籌碼分 0–100 |
| `volume` | `float` | 量價分 0–100 |
| `risk` | `float` | 風險分 0–100（分越高風險越低）（NV：未驗證） |
| `grade` | `str` | 評級 `'A'/'B'/'C'`（門檻 `MULTIFACTOR_GRADE_A_MIN/B_MIN`） |
| `momentum_signal` | `bool` | 動能訊號（`momentum_signal(df)`） |
| `vcp_atr_pass / vcp_atr_label` | `bool / str` | VCP 收縮濾網結果（見 `check_vcp_atr_filter`） |
| `regime / squeeze_bonus / squeeze_label` | `str / 數值 / str` | 傳入市場狀態與軋空加分 |

---

**`calc_trend_score(df)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `df: DataFrame` — 需含 `close`（≥60 筆；`MA120` 不足時該項不計分） |
| 輸出 | `float` — 趨勢分 0–100 |
| 邏輯摘要 | 5 項條件各 20 分（價>MA5、價>MA20、價>MA60、MA20>MA60、MA60>MA120），全中=100；資料不足回 0 |

---

**`check_vcp_atr_filter(df)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `df: DataFrame` — 需含 `close`，建議含 `high / low`（≥25 筆） |
| 輸出 | `dict` — `{ 'pass': bool, 'atr5': float\|None, 'atr20': float\|None, 'label': str }` |
| 說明 | `pass`＝ATR5 < ATR20 × `VCP_ATR_CONTRACTION_RATIO`（0.8）；ATR 此處刻意用當根 high−low range 而非 True Range（門檻依此校準） |

---

**`calc_atr_stop(df, entry_price, multiplier)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `df: DataFrame`；`entry_price: float`；`multiplier: float`（預設 `ATR_STOP_MULTIPLIER`＝1.5，`shared/signal_thresholds.py`） |
| 輸出 | `dict` — `{ 'stop_loss': float, 'atr': float\|None, 'stop_pct': float, 'method': str, 'error': str\|None }` |
| 說明 | `stop_loss = entry_price - multiplier × ATR14`；`stop_pct`：停損距離佔進場價百分比；資料不足或計算失敗時降級為固定 8%（`method='fixed_8pct'`），例外時以 `error` 欄位揭露 |

---

#### `src/compute/strategy/v4_strategy_engine.py`

---

**`V4StrategyEngine.check_macro_veto()`**

| 項目 | 說明 |
|------|------|
| 輸入 | 無（使用 `self.macro` dict 的 `vix`／`foreign_futures`） |
| 輸出 | `dict` — `{ 'status', 'level', 'color', 'max_position', 'msg', 'vix', 'futures', 'unknown' }`；`status` 四態：🔴 紅燈／🟡 黃燈／🟢 綠燈／⬜ 無法判定（任一輸入未取得且未觸發紅黃；`max_position=None`，不以預設值代替） |
| 燈號邏輯 | 🔴 紅燈（VIX>25 或外資期貨淨空單 ≥20,000 口）→ max_position=20；🟡 黃燈（VIX>20 或淨空單 ≥10,000 口）→ 50；🟢 綠燈（兩項皆取得且未觸發）→ 100；⬜ 無法判定（有輸入未取得）→ None。門檻見 `shared/signal_thresholds.py` 的 `VIX_*_RISK_THRESHOLD`／`FOREIGN_FUTURES_*_RISK_THRESHOLD_LOTS` |

---

**`V4StrategyEngine.calc_relative_chips(days)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `days: int` — 計算週期（預設 5） |
| 輸出 | `dict` — `{ 'foreign_ratio', 'trust_ratio', 'signal', 'msg', 'consecutive' }` |
| 說明 | `foreign_ratio` = 外資近 N 日淨買超 ÷ `shares_total` × 100（%）；`signal` 為文字燈號（外本比>0.5% 或投本比>0.3% 強勢集中；< −0.5%／< −0.3% 渙散；否則中性）；缺 `foreign_net/trust_net` 欄時 ratio 為 None |

---

#### `src/compute/strategy/v5_modules.py`

---

**`calc_relative_strength(df_stock, df_market, periods)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `df_stock / df_market: DataFrame`（需含 `close`）；`periods: tuple[int, ...]`（預設 `(20, 60, 120)`） |
| 輸出 | `dict` — `{ 'rs_scores': {period: float\|None}, 'signal': str, 'color': str, 'avg_rs': float\|None, 'avg_stock_ret': float\|None, 'avg_market_ret': float\|None, 'msg': str }` |
| 說明 | `rs_N = (個股 N 日報酬 − 大盤 N 日報酬) ÷ 大盤 N 日日報酬 σ(%)`；大盤 σ 不可用時該週期為 `None`（§1：不以 0.0 代替）；`avg_rs` 為可用週期平均，依 `RS_SIGMA_*` 門檻分 4 檔 `signal` |

---

**`analyze_fundamental_leading(cl_now, cl_prev, capex_now, capex_prev, equity)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `cl_now / cl_prev: float\|None` — 本期／去年同期合約負債；`capex_now / capex_prev: float\|None` — 本期／去年同期資本支出（`capex_prev` 現未參與計算）；`equity: float\|None` — 股本（元） |
| 輸出 | `dict` — `{ 'signal': str, 'color': str, 'msg': str, 'cl_yoy': float\|None, 'capex_ratio': float\|None }` |
| 說明 | 合約負債 YoY 與資本支出／股本（%）同時超過 SSOT 門檻（`CONTRACT_LIABILITY_YOY_GROWTH_THRESHOLD_PCT`、`CAPEX_TO_EQUITY_RATIO_THRESHOLD_PCT`）→ `signal='🔴 龍多股'`（門檻實值未逐一核對：NV） |

---

### 4.3 L3 策略層

#### `src/services/market_strategy.py`

---

**`market_regime(index_close, ma60, ma120, foreign_buy, ad_ratio=None, ma60_prev=None, ma120_prev=None, vol_today=0, avg_vol_20=1, m1b_m2_gap=None, m1b_m2_prev=None, ma60_above_3d=False, …)`**（其餘為 3 日確認／斜率／代理旗標等選填參數，見原始碼）

| 項目 | 說明 |
|------|------|
| 輸入 | `foreign_buy`：外資現貨淨買超（元，正買負賣；`None`＝未取得，與 `0` 持平語意不同）；`ad_ratio`：市場廣度（0–100%，`None`＝不計分）；`*_3d`／`*_rising`／`*_falling`／`*_is_proxy` 為 bool 旗標 |
| 輸出 | `dict`（mkt_info） — 見下表 |
| 副作用 | 無（缺選填腿時僅 stderr 記錄）；呼叫方負責寫入 `session_state['mkt_info']` |

輸出 dict 完整欄位：

| 鍵 | 型別 | 說明 |
|----|------|------|
| `regime` | `str` | `'bull' / 'neutral' / 'bear'`（由 MA120 連 3 日站上＋上彎／連 3 日跌破＋下彎判定，其餘為 neutral） |
| `score` | `float` | 加權得分（MA60/MA120 各 1＋0.5 斜率、外資 1、市場廣度 1、M1B-M2 選填腿） |
| `max_score` | `float` | 依實際可評腿數浮動（基礎 4.0，廣度＋1，M1B-M2 腿啟用＋1） |
| `label` | `str` | UI 顯示標籤（含 emoji） |
| `signals` | `list[str]` | 觸發的加分條件文字清單 |
| `bullrun` | `bool` | 瘋牛濾網（成交量>均量×`BULLRUN_VOL_THRESHOLD`；量資料缺失則 False） |
| `missing_factors / score_partial` | `list[str] / bool` | 缺席的選填腿與是否部分評分 |
| `m1b_m2_gap` | `float\|None` | 回傳（可能被代理旗標清為 None） |

---

**`portfolio_exposure(regime)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `regime: str` — `'bull' / 'neutral' / 'bear'`（未知值回 neutral 的曝險） |
| 輸出 | `float` — 建議股票曝險比例（bull 0.80／neutral 0.50／bear 0.20，見 `src/config/config.py` `EXPOSURE_*`） |
| 副作用 | 無 |

---

#### `src/compute/risk/risk_control.py`

---

**`RiskController.position_size(price, weight)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `price: float`（股價）；`weight: float\|None`（佔 `portfolio_value` 比例，0–1；省略＝單股上限 `MAX_POSITION_PER_STOCK`） |
| 輸出 | `dict` — `{ 'allocated': float, 'shares': int, 'lots': int, 'actual_cost': float }`（`shares` 以 1000 股為單位取整） |
| 限制 | 預設以 `MAX_POSITION_PER_STOCK`（10%）為單檔配置；`weight` 由呼叫端傳入時不另截斷；`max_stock_budget` 屬性（`portfolio_value × target_exposure`）不參與本函式計算 |

---

**`RiskController.check_exit(stock_id, buy_price, current_price, atr=None)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `stock_id: str`；`buy_price / current_price: float`；`atr: float\|None`（優先於 `self.atr`）；峰值由實例內 `_peak_prices[stock_id]` 追蹤 |
| 輸出 | `dict` — `{ 'exit_type': 'stop_loss'\|'trailing'\|'hold', 'action': str, 'pnl_pct': float, 'stop_price': float, 'peak_price': float }` |
| 邏輯 | 先檢查停損（ATR 動態：買價 − ATR×1.5；ATR 缺失時降級為固定 −8%）→ 再檢查追蹤停利（峰值曾達買價 +3%，且現價 ≤ 峰值 ×(1−7%)）→ 否則 hold |

---

**`trailing_stop_trigger(buy_price, peak_price, current_price, trail_pct, min_profit_pct)`**

| 項目 | 說明 |
|------|------|
| 輸入 | `buy_price / peak_price / current_price: float`；`trail_pct: float\|None`（預設 None＝`TRAILING_STOP_PCT`＝0.07）；`min_profit_pct: float`（預設 `0.03`） |
| 輸出 | `bool` — `True` 表示觸發追蹤停利，應賣出 |
| 條件 | `current_price ≤ peak_price × (1 - trail_pct)` 且 `peak_price ≥ buy_price × (1 + min_profit_pct)` |

---

### 4.4 L5 AI 層

Gemini 呼叫現集中於 `src/services/app_ai_service.py`（`gemini_call(prompt, max_tokens=2048)`、`generate_ai_comment(data)`）；UI 層經此入口取得回應，不直接連線。
### 4.5 總經燈號／AI 呼叫／資料登錄協調函式（分屬 L2／L3／L5）

---

**`calc_traffic_light(mkt_info, jingqi_info, cl_data, li_latest, *, health_defense_threshold=None, bull_min_score=None)`**（`src/compute/macro/macro_helpers.py`，L2；燈色與 regime 由 `shared/regime_arbiter.arbitrate_regime()` 仲裁，本函式只備料並貼文案）

| 項目 | 說明 |
|------|------|
| 輸入 | `mkt_info: dict`（`market_regime()` 輸出）；`jingqi_info: dict`（旌旗均值）；`cl_data: dict`（籌碼資料，含 `inst`／`adl`）；各參數皆可為 None（三者全空才回 None）；`li_latest: DataFrame \| None` |
| 輸出 | `dict \| None` — `None` 表示 `mkt_info`／`jingqi_info`／`cl_data` 三來源全空；否則見下表 |
| 保守優先 | 外資期貨防禦訊號成立，或 `health` 低於 `HEALTH_DEFENSE_THRESHOLD`（預設 35，載自 `macro_thresholds.json`）→ 強制紅燈（覆蓋趨勢面 regime）；`health` 為 None → ⬜ 未評估，不判燈 |

輸出 dict 欄位：

| 鍵 | 型別 | 說明 |
|----|------|------|
| `regime` | `str` | 趨勢面輸入（原樣取自 `mkt_info['regime']`，可為 caution）；**不是結論**，多空判斷一律用 `effective_regime`（bull/neutral/bear/unknown） |
| `icon / color / label` | `str` | 顯示用（🔴/🟡/🟢/⬜ + 十六進位色 + 操作標籤；依仲裁 `source` 取文案） |
| `action / sub` | `str` | 主要操作建議與補充說明 |
| `health` | `float` | 綜合健康度 0–100，`float \| None`（`jqavg×HEALTH_WEIGHT_JQ(0.6) + score_pct×HEALTH_WEIGHT_SCORE(0.4)`，另加 `HEALTH_FNET_BONUS`（目前 0）；旌旗缺席或兩腿皆缺 → `None`，不補值、不重新歸一） |
| `defense` | `bool` | 外資期貨防禦訊號是否成立（health 低於門檻的紅燈不算） |
| `conf` | `int` | 資料信心指數 0–100%（5 項來源各 20%，僅顯示用；可用性判斷改看 `conf_groups`） |
| `conf_groups / missing_sources` | `dict[str,bool] / list[str]` | 各獨立故障域是否至少一項存活（擋燈 gate 依據）／缺項來源清單 |
| `effective_regime / light / regime_source` | `str` | 同一次仲裁的結論／燈號／生效分支 |
| `health_partial / health_unavailable_reason` | — | health 部分可用旗標／不可用原因（`'breadth'` 或 None） |
| `score / jqavg / leek / fnet / fk / fut_net` | — | 中間指標（可能為 None） |
| `frozen_cols / fut_net_frozen` | — | 值凍結降級標記 |

---

**`_render_traffic_light(placeholder, tl, mkt_info=None, *, requested=None)`**（`src/ui/tabs/macro/handlers.py`）

| 項目 | 說明 |
|------|------|
| 輸入 | `placeholder: st.empty`；`tl: dict \| None`；`mkt_info: dict \| None`（選填，用於顯示評分/信號）；`requested: bool \| None`（keyword-only，使用者是否實際按過更新；None 時讀 `chips_loaded`／`cl_ts`） |
| 輸出 | `None`（渲染至 placeholder） |
| 副作用 | 渲染：`tl is None`→等待卡；`conf_groups` 擋燈（^TWII 域全滅／兩獨立域皆失效／health 兩腿皆缺）→「資料不足」卡（逐項列缺項）；否則主燈號卡（燈號＋信號 badges＋評分／加權指數／建議持股＋綜合健康度）→ 短期戰術訊號說明 caption → 缺項時 `st.warning` |
| 合併邏輯 | `mkt_info` 提供的原始 regime 資訊整合顯示，以 `tl` 的保守信號為主 |

---

**`gemini_call(prompt, max_tokens=2048)`**（`src/services/app_ai_service.py`，L3；多把 key 金鑰池 round-robin，429／403 換 key）

| 項目 | 說明 |
|------|------|
| 輸入 | `prompt: str`；`max_tokens: int`（預設 2048） |
| 輸出 | `str` — Gemini 回傳文字；失敗時回傳 `'⚠️ ...'` |
| Fallback 順序 | `gemini-2.5-flash-lite` → `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-2.0-flash-lite` |
| 副作用 | 失敗時 `print(f'[Gemini/{model}] ...')` 寫入 Cloud log（400／403／429／其他 HTTP 與例外各一行） |

---

**`_reg_add(_reg_new, _rname, _rdf, category=CAT_TW_MARKET, frequency='daily')`**（`src/services/data_registry_scanner.py`）

| 項目 | 說明 |
|------|------|
| 輸入 | `_rname: str` — registry 鍵名（如 `'[先行指標] PCR'`）；`_rdf: DataFrame` — 資料本體（僅讀取最新時間戳，不儲存）；`_reg_new: dict` — 本輪掃描累積的 registry；`category: str` — `shared/data_categories.py` 的 `CAT_*` 標籤；`frequency: str` — 更新頻率（`'daily'`／`'weekly'`／`'monthly'`／`'quarterly'`／`'yearly'`） |
| 輸出 | `None` |
| 副作用 | 寫入 `_reg_new[_rname]`（格式 `{ 'last_updated': str, 'rows': int, 'category': str, 'frequency': str }`），掃描結束由 `scan_and_write_data_registry` 設為 `st.session_state['data_registry']`；`_rdf` 非 DataFrame 或為空時不寫入 |
| 時間戳邏輯 | 先取 DatetimeIndex 最大值；否則依欄序找 `_date`（`YYYYMMDD` 解析）或 date／datetime／timestamp／日期／quarter／period 欄；解析失敗時 `last_updated='N/A'` |

---

**`_reg_missing(_reg_new, _rname, category=CAT_TW_MARKET, frequency='daily')`**

| 項目 | 說明 |
|------|------|
| 輸入 | `_reg_new: dict`；`_rname: str`；`category: str`；`frequency: str` |
| 輸出 | `None` |
| 副作用 | 寫入 `_reg_new[_rname]`，格式：`{ 'last_updated': 'N/A', 'rows': 0, 'category': str, 'frequency': str, 'missing': True }` |
| 用途 | API 未回傳資料時呼叫，確保診斷面板始終顯示 ⚫ 缺失而非隱藏項目 |

---

### 4.6 資料健診核心（`src/ui/pages/health_inspector.py`）

---

**`render_data_health_raw()`**（資料健診儀表板 — Raw Data 嚴格版）

| 項目 | 說明 |
|------|------|
| 位置 | `src/ui/pages/health_inspector.py`（經 `src.ui.pages` 轉發匯出）|
| 輸入 | 無（從 `st.session_state` 與各模組已抓的資料中組裝）|
| 輸出 | `None`（全部渲染至 Streamlit UI） |
| 原則 | 只顯示「從網路 API 直接抓取的第一手原始資料」；嚴禁均線 / RSI / 乖離率 / AI 評分等任何計算值；PMI 失敗時，`fetch_tw_pmi` 回 `_err_pmi`（逐源錯誤根因），由健診頁列入「⚠️ 資料異常清單」；現為 7 源並行（以 `macro_core.PMI_SOURCE_REGISTRY` 為準） |
| 欄位 | `資料名稱 / 頻率 / 來源 / 端點 / Proxy / 最後更新 / 日期 / 狀態（🟢🟡🔴⚪🔵）`|
| 呼叫端 | `app.py`「資料診斷」頁的「🔧 進階診斷」expander 內（勾選 `_diag_adv_on` 後才執行） |
| **私募 ETF 判別** | ETF 身分在無可靠正向證據時一律「未知」，不由 AUM／費用率／NAV 三缺推斷私募；三缺（非海外、非主動式）顯示 🔴＋「ETF 類型無法確認；資料未取得不代表私募。」；NAV 列只採 payload 可信日期（過期／日期不明不綠）；台股主動式有失敗證據（`_err_expense／_err_nav／_err_aum`）才紅；句子單一來源 `shared/etf_missing_text.py`；`data_coverage.py` 讀 `_err_nav`，有值時 ETF 覆蓋燈降級 |
| **批次分析空 K 線** | `section_batch_fetcher._fetch_single_t3`（`src/ui/tabs/stock_grp_sections/`）當 yfinance + FinMind 雙源皆空時，於 result 帶入 `error` 訊息（供 `_fetch_err` 顯示），且**跳過 4hr 快取**避免短期持續空轉|
| **ETF 持股探測** | ETF Raw Data expander 內「🏃 ETF 持股探測」：對每檔 ETF 呼叫 `fetch_etf_holdings`（`src/data/etf/etf_fetch.py`，yfinance `funds_data` → 台灣 Yahoo `/holding`，無其他備援），有資料→`{ticker} 持股 = N 檔`，無→「yfinance／台灣 Yahoo 均未取得可用成分股資料」（兩態，`FREQ_STATIC`）；另有「🗑️ 清快取重試」按鈕 |

---

### 4.7 雲端儲存（Cloud Storage — Google Sheet 持股組合）

契約見 SPEC.md §8；Secrets 對照見 §2.4。

```
UI 層（app.py 側欄「🔐 Google 帳號」／page_me／portfolio_manager／portfolio_binder）
  → gsheet_portfolio（is_configured／list_portfolios／load_portfolio／save_portfolio／delete_portfolio；
                      _build_client 只走 OAuth，否則 LoginRequiredError）
  → oauth_state（_resolve_oauth_cfg／_get_oauth_client／handle_oauth_callback；nonce 由 oauth_nonce_store 把關）
  → infra/oauth（純 HTTP，零 streamlit）
SA 僅供排程 gsheet_sa_reader
```

**`gsheet_portfolio.py`** — 持股組合儲存（純 OAuth）

| 項目 | 說明 |
|------|------|
| Schema | 單一 worksheet `portfolios`：`name | ticker | lots | avg_price | updated_at` |
| 多組命名 | 同 worksheet 多列共用，以 `name` 欄分組 |
| `is_configured()` | `_oauth_active()`（OAuth 已登入且有 Sheet ID 才為 True；不再因 SA secrets 存在而回 True）|
| `_oauth_active()` | OAuth Client 已設 + `session_state['gsheet_tokens']` 存在 + 有 sheet id |
| `_get_active_sheet_id()` | 優先 `session_state['portfolio_sheet_id']`（使用者輸入）→ 退 `st.secrets['portfolio_sheet_id']` |
| `_build_client()` | 僅 `oauth_state._get_oauth_client()`；未登入／逾時／client 建不起來一律 `LoginRequiredError`（fail closed，無 SA fallback） |
| `_ws()` | 只開不建（分頁不存在 → `SheetWorksheetMissingError`；寫入端經 `_ws_for_write` 才建立）；每次重新建立（OAuth token 可能 refresh，**不可** `st.cache_resource` 化）|
| 寫入策略 | `save_portfolio` 先 `get_all_values` 並驗表頭 → 保留「編輯器載不進來」的列（含他組合）→ 經 `_write_whole_sheet` 以單一 `ws.update` 寫入（表頭＋保留列＋新列；中途失敗 Sheet 不變）→ `clear_read_cache()`；`delete_portfolio` 同法 |

> 📌 **安全設計（SEC-3／SEC-2）**：網頁端不以 Service Account 讀寫 Sheet（避免匿名訪客借 SA 身分讀到任意 Sheet）。
> 現行：`is_configured()` ＝ `_oauth_active()`；`_build_client()` 只走 OAuth，否則 `LoginRequiredError`（fail closed）；SA 只留給排程 `gsheet_sa_reader`。
> OAuth callback 由新 L1 `src/data/portfolio/oauth_nonce_store.py`（server 端一次性 nonce，綁 `_streamlit_xsrf` cookie 雜湊；常數 `shared/oauth_csrf_policy.py`）把關，見 `docs/OAUTH_SETUP.md`。

**`oauth_state.py`**（`src/data/portfolio/`，L1）— OAuth 設定解析 + gspread client + callback handler + 登入狀態／Sheet 綁定／靜默恢復／登出

| 函式 | 說明 |
|------|------|
| `_resolve_oauth_cfg()` | 優先 `st.secrets['google_oauth']`（須含 `client_id／client_secret／redirect_uri`）；缺則讀 `st.session_state['custom_oauth_cfg']`（目前無程式寫入，實務上＝未設定→回 None）|
| `_get_oauth_client()` | 從 `session_state['gsheet_tokens']` 建 gspread client，順便 `ensure_fresh_tokens` refresh |
| `handle_oauth_callback()` | URL `?code=...` → 驗 `state`（`oauth_nonce_store.consume` ＋ 瀏覽器綁定；失敗且嚴格模式即拒絕）→ `exchange_code_for_tokens` → 寫 `session_state['gsheet_tokens']`／`['gsheet_email']` → `query_params.clear()` + `st.rerun()`；另處理 `?error=` 與靜默恢復登入記號；`app.py` 在 `set_page_config` 後依序呼叫 `handle_oauth_callback()`、`maybe_silent_reauth()`、`sync_silent_marker()` |

**`infra/oauth.py`** — 純 HTTP OAuth 2.0 flow（零 streamlit 依賴）

| 函式 | 說明 |
|------|------|
| `build_authorize_url(client_id, redirect_uri, state="", scopes=None, prompt=None)` | Google OAuth consent URL（`GOOGLE_OAUTH_SCOPES`：spreadsheets、drive.file、drive.metadata.readonly、openid、userinfo.email；離線存取＋強制 consent 以取得 refresh_token）|
| `exchange_code_for_tokens(code, client_id, client_secret, redirect_uri)` | `code` → `{access_token, refresh_token, expires_at, ...}` dict |
| `refresh_access_token(refresh_token, client_id, client_secret)` | 用 refresh token 換新 access token |
| `build_credentials_from_tokens(tokens, client_id, client_secret)` | dict → `google.oauth2.credentials.Credentials` |
| `is_token_expired(tokens, leeway_sec=60)` / `ensure_fresh_tokens(...)` | 過期前 60 秒自動 refresh |
| `OAuthError` | 統一例外類別（HTTP 非 200 / JSON 缺欄）|

**Sidebar Google 帳號區（app.py）**：已登入顯示 `🟢 已登入：{email}` + `🚪 登出` + Sheet ID／URL 輸入框；OAuth Client 已設未登入顯示 `🔐 用 Google 登入` link_button；未設定顯示 `⚙️ OAuth 尚未設定 — 需於部署端 secrets.toml 設定 [google_oauth]`（無 SA 模式）。

---
