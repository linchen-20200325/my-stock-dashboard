# 📡 數據中轉站：my-stock-dashboard 模組使用說明（現行版）

> **性質**：資料來源與模組入口的現況說明，**不是決策來源**（決策只在 `docs/DECISIONS.md`；未結事項只在 `docs/BACKLOG.md`）。
> 簽名與欄位以原始碼為準，引用前請重查；本文未實際 import 或執行各模組。

## ⚙️ 環境與金鑰

- 依賴以 `requirements.txt` 為準（含 streamlit>=1.56.0,<1.60.0、pandas、numpy、plotly、pyarrow、yfinance、requests、beautifulsoup4、lxml、feedparser、gspread、pandera 等）；FinMind SDK 不在其中，FinMind 走 REST `finmind_get`。
- 金鑰（`st.secrets` 或環境變數）：`FINMIND_TOKEN`（備用名 `FM_TOKEN`）、`GEMINI_API_KEY`。Proxy：優先單一 `PROXY_URL`；舊式 `PROXY_HOST`／`PROXY_PORT`／`PROXY_USER`／`PROXY_PASS` 仍被 `src/data/stock/tw_stock_data_fetcher.py` 讀取。範本見 `.streamlit/secrets.toml.example`（與根目錄 `secrets.toml.example` 內容不同）。**不得貼 Secrets 值。**

## 模組入口（現行 import 路徑；根目錄已無舊式單檔模組）

| 領域 | 現行入口 | 重點（以原始碼為準） |
|---|---|---|
| 總經狀態鎖 | `src.services.macro_state_locker`：`calculate_system_state(macro_numbers, *, include_veto_flags=False)`、`MacroStateLocker(llm_client=None, state_file_path=…)`（`lock_system_state_only(system_state)`、`execute_and_lock(system_state, news_list, macro_context="")`）、`load_macro_state(state_file_path="macro_state.json")` | 輸入鍵為 `BIAS240_pct`、`VIX_Index`、`ISM_PMI_or_OECD_CLI`、`PMI_Prev_Month`、`M1B_YoY_pct`、`M2_YoY_pct`、`PCR`、`Futures_Net_Short`、`Sahm_Rule_Triggered`、`Index_Below_MA5`；缺值不計分並回報 `missing_inputs`（不代入預設值）；M1B／M2 腿目前停用（`M1B_M2_LEG_ENABLED` 為 False，回報 `disabled_inputs`）。`market_regime` 回中文（多頭／震盪／空頭），英文需 `normalize_regime()`；時間欄位為 `timestamp`；缺 key 時 `exposure_limit_pct` 回 None（不是 0）。 |
| 大盤評估 | `src.services.market_strategy`：`market_regime(…)`、`get_market_assessment(df_index, foreign_net, m1b_m2_gap, m1b_m2_prev, …)` | 回傳含 `regime`、`score`、`max_score`、`exposure`、`exposure_pct`、`label`、`index_price`、`index_as_of`；`portfolio_exposure` 定義於 `src/compute/risk/risk_control.py`。 |
| 先行指標 | `src.data.macro.leading_indicators`：`build_leading_fast(days=7, token="")`、`finmind_get(dataset, data_id, start_ymd, end_ymd, token="")`、`taifex_pcr(start_ymd, end_ymd)` | 純 FinMind，無 TAIFEX 爬蟲；欄名含「外資／投信／自營／外資大小／外(選)」等中文欄。 |
| 個股資料 | `src.data.core`：`StockDataLoader().get_combined_data(stock_id, days, use_adjusted=True, *, strict=False)` → `(df, err, stock_name)`；`get_monthly_revenue(stock_id)`、`get_quarterly_data(stock_id)`、`get_quarterly_bs_cf`；`src.data.core.financial_statements_fetcher.fetch_financial_statements(stock_id, token="", *, failed=None)`（失敗回 `{"error": …}`）；`src.data.stock.tw_stock_data_fetcher.fetch_tw_financials(stock_id, is_finance=False)` | `get_combined_data` 的 df **不含**均線欄（均線由 UI／圖表層計算）；法人欄為 `外資／投信／自營商／主力合計`；月營收欄為 `revenue`、`yoy`（無 `mom`）。`is_finance` 以代碼前綴 28／58 判定。 |
| 量化評分 | `src.compute.scoring`：`score_single_stock(df, stock_id='', stock_name='', **kwargs)`、`calc_trend_score`、`calc_chip_score`、`calc_momentum_score`、`calc_quality_score`、`calc_forward_momentum_score(quarterly_df, bs_cf_df, is_finance)`、`calc_leading_indicators_detail(rev_df, qtr_df, bs_cf_df)`、`check_vcp_atr_filter`、`calc_atr_stop(df, entry_price, multiplier=…)`、`calc_rr_ratio(entry_price, stop_loss, target_price=None)`、`calculate_position_size(total_capital_twd, entry_price, atr_value, max_risk_pct=…)` | `score_single_stock` 回傳鍵：`stock_id／stock_name／trend／momentum／chip／volume／risk／total／grade／momentum_signal／regime／squeeze_bonus／squeeze_label／vcp_atr_pass／vcp_atr_label`；月營收評分為 `scoring_engine.calc_revenue_yoy_score`；基本面評分另在 `src.compute.scoring.scoring_helpers.calc_fundamental_score(qtr_df, yearly_df, avg_div)`（有 production 呼叫端，另有 `calc_health_score`、`health_grade`）；`calc_atr_stop` 在 scoring、不在 risk_control。 |
| 風控 | `src.compute.risk.risk_control`（`from src.compute.risk import RiskController`）：`RiskController(portfolio_value=1_000_000, regime='neutral', atr=None)`、`position_size(price, weight=None)`、`check_exit(stock_id, buy_price, current_price, atr=None)`、`trailing_stop_trigger(buy_price, peak_price, current_price, trail_pct=None, min_profit_pct=0.03)`、`update_drawdown`、`full_report` | `full_report` 的 positions 需 `buy_price／current_price／lots`；回傳鍵 `total_cost／total_value／total_pnl／total_pnl_pct／drawdown／exit_alerts／positions／can_add／target_exposure`。 |
| AI（Gemini） | `src/services/ai_fetcher.py::post_gemini`、`src/services/app_ai_service.py`、`src/services/ai_structured_summary.py` | 舊 `ai_engine.py` 已整檔刪除，不再提供。AI 只讀已取得、可追溯的資料，不得自行創造缺失資料。 |

**使用規範**：缺值顯式標示（missing≠0、proxy≠real）；外部 API 失敗不入快取、需退避；新增資料來源須先過 Decision Gate（`PROJECT_RULES.md`），本文件不授權任何新來源。

## 資料源註冊表

**唯一權威＝`src/data/core/data_registry.py::DATA_REGISTRY`**（純宣告式 list[dict]；欄位：`category／name／source／endpoint／identifier／frequency／requires_key／usage／state_key／pingable／ping_url`）。本文不複製明細、不維護筆數或分類計數；要列出請直接讀該檔，例如：

```bash
python3 -I -c "import ast,sys; t=ast.parse(open('src/data/core/data_registry.py',encoding='utf-8').read()); [print(len(ast.literal_eval(n.value))) for n in t.body if isinstance(n,(ast.Assign,ast.AnnAssign)) and getattr(getattr(n,'target',None) or n.targets[0],'id','')=='DATA_REGISTRY']"
```

端點例（以 registry 為準）：OTC 三大法人＝`/www/zh-tw/insti/dailyTrade`。
