# 📡 數據中轉站：my-stock-dashboard 模組使用說明（現行版）

> **性質**：資料來源與模組入口的現況說明，**不是決策來源**（決策只在 `docs/DECISIONS.md`；未結事項只在 `docs/BACKLOG.md`）。
> **核對基準**：`origin/main`＝`519bb214`（2026-12-08），以 `git ls-files`／原始碼閱讀核對；**未實際 import 或執行各模組，未連網**。簽名與欄位以原始碼為準，引用前請重查。
> **單組撰寫**＋一組獨立唯讀查證；未經非作者 QA。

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
| 量化評分 | `src.compute.scoring`：`score_single_stock(df, stock_id='', stock_name='', **kwargs)`、`calc_trend_score`、`calc_chip_score`、`calc_momentum_score`、`calc_quality_score`、`calc_forward_momentum_score(quarterly_df, bs_cf_df, is_finance)`、`calc_leading_indicators_detail(rev_df, qtr_df, bs_cf_df)`、`check_vcp_atr_filter`、`calc_atr_stop(df, entry_price, multiplier=…)`、`calc_rr_ratio(entry_price, stop_loss, target_price=None)`、`calculate_position_size(total_capital_twd, entry_price, atr_value, max_risk_pct=…)` | `score_single_stock` 回傳鍵：`stock_id／stock_name／trend／momentum／chip／volume／risk／total／grade／momentum_signal／regime／squeeze_bonus／squeeze_label／vcp_atr_pass／vcp_atr_label`；月營收評分為 `calc_revenue_yoy_score`（無 `calc_fundamental_score`）；`calc_atr_stop` 在 scoring、不在 risk_control。 |
| 風控 | `src.compute.risk.risk_control`（`from src.compute.risk import RiskController`）：`RiskController(portfolio_value=1_000_000, regime='neutral', atr=None)`、`position_size(price, weight=None)`、`check_exit(stock_id, buy_price, current_price, atr=None)`、`trailing_stop_trigger(buy_price, peak_price, current_price, trail_pct=None, min_profit_pct=0.03)`、`update_drawdown`、`full_report` | `full_report` 的 positions 需 `buy_price／current_price／lots`；回傳鍵 `total_cost／total_value／total_pnl／total_pnl_pct／drawdown／exit_alerts／positions／can_add／target_exposure`。 |
| AI（Gemini） | `src/services/ai_fetcher.py::post_gemini`、`src/services/app_ai_service.py`、`src/services/ai_structured_summary.py` | 舊 `ai_engine.py` 已整檔刪除，不再提供。AI 只讀已取得、可追溯的資料，不得自行創造缺失資料。 |

**使用規範**：缺值顯式標示（missing≠0、proxy≠real）；外部 API 失敗不入快取、需退避；新增資料來源須先過 Decision Gate（`PROJECT_RULES.md`），本文件不授權任何新來源。

## 附錄：第一手資料源中央註冊表（`src/data/core/data_registry.py::DATA_REGISTRY`）

> 本附錄由 `DATA_REGISTRY` 逐筆機械重產生（量測日 2026-12-08，`origin/main` `519bb214`）；逐筆事實仍以該檔為準。
> 總計 **76** 個資料端點 ｜ 有狀態連動（`state_key`）**35** ｜ 可即時測試（`pingable`）**14** ｜ 需 API Key（`requires_key`）**21**


### 分類統計

| 類別 | 端點數 |
|---|---|
| 🌍 美國總經 | 2 |
| 🇹🇼 台灣總經 | 16 |
| 🌐 國際金融 | 8 |
| 🇹🇼 台股大盤 | 8 |
| 💰 籌碼 | 12 |
| 🏢 個股財報 | 12 |
| 🇨🇳 中國總經 | 5 |
| 🏦 ETF / 基金 | 4 |
| 📰 新聞 RSS | 4 |
| 🔄 三方備援 | 4 |
| 🤖 AI 服務 | 1 |


### 完整端點列表


#### 🌍 美國總經

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 美國核心 CPI 年增率 | FRED | `CPILFESL` | `fred.stlouisfed.org/graph/fredgraph.csv` | monthly | FRED_API_KEY | `macro_info.us_core_cpi.date` | 通膨判讀、Fed 升降息預測 |
| BLS CPI 備援 | BLS | `CUUR0000SA0` | `api.bls.gov/publicAPI/v2/timeseries/data` | monthly | — | — | FRED CPI 失敗時的備援來源 |

#### 🇹🇼 台灣總經

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 台灣製造業 PMI (CIER) | CIER-EN／政府資料開放平臺／NDC／CIER 首頁／StockFeel／鉅亨／CIER cid8（7 源並行） | `cier-pmi` | `cier.edu.tw/en/eco (首選) / data.gov.tw/api/v2/rest/dataset/6100 / index.ndc.gov.tw / cier.edu.tw (首頁) / stockfeel.com.tw / news.cnyes.com / cier.edu.tw/news/list?cid=8` | monthly | — | `macro_info.ism_pmi.date` | 台灣製造業景氣領先指標 (>50 擴張，CIER 中華經濟研究院每月第一個工作日公布；v18.142 確認首源為 data.gov.tw dataset 6100) |
| M1B / M2 貨幣供給 | CBC | `ms1.json` | `cpx.cbc.gov.tw/API/DataAPI/Get?FileName=EF15M01` | monthly | — | `m1b_m2_info.m1b_yoy` | 資金動能（M1B-M2 黃金交叉） |
| 央行貨幣供給 API | CBC | `cpx-api` | `cpx.cbc.gov.tw/API/DataAPI/Get` | monthly | — | — | CBC 官方 API 備援 |
| NDC 景氣燈號（FinMind 官方鏡像） | FinMind | `TaiwanBusinessIndicator` | `api.finmindtrade.com/api/v4/data?dataset=TaiwanBusinessIndicator` | monthly | FINMIND_TOKEN | `macro_info.ndc_signal.score` | 景氣對策信號分數+燈號+領先指標(國發會官方鏡像,月後數日更新;v19.85 首選) |
| NDC 景氣燈號（StockFeel） | StockFeel | `NDC_signal_v2` | `stockfeel.com.tw/景氣對策信號-景氣指標-編制-國發會` | monthly | — | — | 台灣景氣綜合分數（45 分制;⚠️ 文章更新落後 1~2 月,fallback 用） |
| NDC 景氣燈號（MacroMicro） | MacroMicro | `NDC_signal_v2_fallback` | `macromicro.me/collections/10/tw-monitoring-indicators-relative` | monthly | — | — | NDC 雙源 fallback |
| 財政部出口統計 | MOF | `trade-csv` | `service.mof.gov.tw/public/Data/statistic/trade` | monthly | — | `macro_info.tw_export.yoy` | 台灣月出口金額 |
| MOF 出口 API | MOF | `trade-api` | `mof.gov.tw/API/statistics/trade/total` | monthly | — | — | 財政部出口備援 |
| FRED 台灣出口 備援 | FRED | `XTEXVA01TWM664S` | `fred.stlouisfed.org/graph/fredgraph.csv` | monthly | — | — | MOF 失敗時的台灣出口備援（v18.142：原 VALEXPTWM052N IMF 餵慢 13 月 → 改 OECD MEI 落後 2-3 月） |
| data.gov.tw 海關進出口 | data.gov.tw | `dataset/6053` | `data.gov.tw/api/v2/rest/dataset/6053` | monthly | — | — | v18.142 新增：MOF 海關進出口貿易統計 CSV 直接讀（出口 YoY 主源） |
| IMF M1B 備援 | IMF | `IMF-M1B` | `imf.org/external/datamapper/api/v1/MABMM301/TW` | monthly | — | — | CBC 失敗時的 M1B 備援 |
| 政府開放資料 | data.gov.tw | `package_search` | `data.gov.tw/api/3/action/package_search` | event | — | — | 通用備援查詢 |
| TW CPI 年增率 | FinMind | `TaiwanCPI_YoY` | `api.finmindtrade.com/api/v4/data?dataset=TaiwanMacroEconomics（⚠️ dataset 不存在）` | monthly | FINMIND_TOKEN | `macro_info.tw_cpi_yoy.value` | TW 通膨 YoY(判讀央行升降息週期)⚠️ v19.85:來源 dataset 不存在,現況恆無資料,待新源 |
| TW 失業率 | FinMind | `TaiwanUnemployment` | `api.finmindtrade.com/api/v4/data?dataset=TaiwanMacroEconomics（⚠️ dataset 不存在）` | monthly | FINMIND_TOKEN | `macro_info.tw_unemp.value` | TW 勞動市場熱度 ⚠️ v19.85:來源 dataset 不存在,現況恆無資料,待新源 |
| CBC 重貼現率 | FRED | `INTDSRTWM193N` | `fred.stlouisfed.org/series/INTDSRTWM193N` | monthly | FRED_API_KEY | `macro_info.cbc_rate.value` | CBC 政策利率(% level,判讀升降息週期),v18.270 新增 |
| USDTWD 匯率 | Yahoo | `TWD=X` | `query1.finance.yahoo.com/v8/finance/chart/TWD=X` | daily | — | `macro_info.usdtwd.value` | USD/TWD 收盤(數字大=台幣貶,影響外資進出),v18.270 新增 |

#### 🌐 國際金融

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 道瓊工業指數 | yfinance | `^DJI` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 美股大盤代表指數 |
| S&P 500 | yfinance | `^GSPC` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 美股大盤指標 |
| 那斯達克 | yfinance | `^IXIC` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 科技股指標 |
| 費城半導體 SOX | yfinance | `^SOX` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 半導體景氣領先（與台股高度連動） |
| 美元指數 DXY | yfinance | `DX-Y.NYB` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 美元強弱、外資流向判讀 |
| 美債 10Y 殖利率 | yfinance | `^TNX` | `query1.finance.yahoo.com` | daily | — | `cl_data.intl` | 長天期利率、市場避險情緒 |
| VIX 恐慌指數 | yfinance | `^VIX` | `query1.finance.yahoo.com` | daily | — | `macro_info.vix.current` | 市場恐慌程度（>30 警戒） |
| 銅博士 | yfinance | `HG=F` | `query1.finance.yahoo.com` | daily | — | — | 全球景氣領先指標 |

#### 🇹🇼 台股大盤

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 加權指數 OHLCV | yfinance | `^TWII` | `query1.finance.yahoo.com` | daily | — | `cl_data.tw` | 台股大盤主指數 |
| 櫃買指數 OHLCV | yfinance | `^TWOII` | `query1.finance.yahoo.com` | daily | — | `cl_data.tw` | OTC 市場指數 |
| 大盤成交統計 | TWSE OpenAPI | `FMTQIK` | `/v1/exchangeReport/FMTQIK` | daily | — | — | 每日成交量、成交筆數 |
| 個股本益比/殖利率/PBR | TWSE OpenAPI | `BWIBBU_d` | `/v1/exchangeReport/BWIBBU_d` | daily | — | — | 🔭 選股網的殖利率 / 本益比 / PBR 篩選資料源 |
| 個股日均價 | TWSE OpenAPI | `STOCK_DAY_AVG_ALL` | `/v1/exchangeReport/STOCK_DAY_AVG_ALL` | daily | — | — | 全市場個股日均價 |
| 上市公司基本資料 | TWSE OpenAPI | `t187ap03_L` | `/v1/opendata/t187ap03_L` | event | — | — | 公司名稱、產業類別查詢 |
| 漲跌家數 ADL | yfinance ^TWII 估算(主)+精確源覆蓋 | `MI_INDEX` | `^TWII 反推(is_proxy=True) / MI_INDEX 逐日精確覆蓋` | daily | — | `cl_data.adl` | 市場廣度（旌旗指數計算用）⚠️ v19.85 正名:主值為 ^TWII 漲跌幅反推的估算家數(fetch_adl 帶 is_proxy 旗標),非真實統計;精確值抓到才逐日覆蓋 |
| 除權息預告 | TWSE | `TWT49U` | `/rwd/zh/exRight/TWT49U` | event | — | — | 除權息日期查詢 |

#### 💰 籌碼

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 三大法人現貨買賣超 | TWSE | `BFI82U` | `/rwd/zh/fund/BFI82U` | daily | — | `cl_data.inst` | 外資/投信/自營買賣超（核心籌碼指標） |
| 個股法人買賣超 | TWSE | `T86` | `/fund/T86` | daily | — | — | 個股級法人籌碼 |
| 融資餘額 | TWSE | `MI_MARGN` | `/rwd/zh/marginTrading/MI_MARGN` | daily | — | `cl_data.margin` | 散戶情緒指標（>2500 億過熱） |
| OTC 主板每日報價 | TPEX OpenAPI | `tpex_mainboard` | `/openapi/v1/tpex_mainboard_daily_close_quotes` | daily | — | — | 櫃買市場全市場報價 |
| OTC 三大法人 | TPEX | `insti_dailyTrade` | `/www/zh-tw/insti/dailyTrade` | daily | — | — | 櫃買法人籌碼 |
| 外資期貨留倉 | TAIFEX | `largeTraderFutQry` | `/cht/3/largeTraderFutQryTbl` | daily | — | `li_latest` | 外資期貨多空（先行指標） |
| 期貨契約日資料 | TAIFEX | `futContractsDate` | `/cht/3/futContractsDate` | daily | — | — | 期貨未平倉、結算日 |
| 期貨日盤行情 | TAIFEX | `futDailyMarketReport` | `/cht/3/futDailyMarketReport` | daily | — | — | 期貨成交、未平倉 |
| 選擇權契約日資料 | TAIFEX | `callsAndPutsDate` | `/cht/3/callsAndPutsDate` | daily | — | — | 選擇權成交、未平倉 |
| PCR Put/Call Ratio | TAIFEX | `pcRatio` | `/cht/3/pcRatio` | daily | — | — | 選擇權多空情緒（>1 偏空） |
| 前五大留倉 | TAIFEX | `前五大留倉` | `/cht/3/largeTraderFutQryTbl` | daily | — | — | 前五大主力期貨多空（最強領先籌碼） |
| 前十大留倉 | TAIFEX | `前十大留倉` | `/cht/3/largeTraderFutQryTbl` | daily | — | — | 前十大主力期貨多空（含反向 ETF 避險） |

#### 🏢 個股財報

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 個股 K線 OHLCV | FinMind | `TaiwanStockPrice` | `api.finmindtrade.com` | daily | FINMIND_TOKEN | `t2_data.df` | 個股日線資料（含成交量） |
| 月營收 | FinMind | `TaiwanStockMonthRevenue` | `api.finmindtrade.com` | monthly | FINMIND_TOKEN | `t2_data.rev` | 每月 10 日公布的營收 |
| 季財報（IS） | FinMind | `TaiwanStockFinancialStatement` | `api.finmindtrade.com` | quarterly | FINMIND_TOKEN | `t2_data.qtr` | EPS / 毛利率 / 營業利益率 |
| 季資產負債表 | FinMind | `TaiwanStockBalanceSheet` | `api.finmindtrade.com` | quarterly | FINMIND_TOKEN | `t2_data.qtr_extra` | 存貨 / 合約負債 / 總負債 |
| 季現金流量表 | FinMind | `TaiwanStockCashFlowsStatement` | `api.finmindtrade.com` | quarterly | FINMIND_TOKEN | — | CapEx 資本支出 / FCF 自由現金流 |
| 個股法人買賣超 | FinMind | `TaiwanStockInstitutionalInvestorsBuySell` | `api.finmindtrade.com` | daily | FINMIND_TOKEN | — | 個股級三大法人買賣超 |
| 三大法人合計 | FinMind | `TaiwanStockTotalInstitutionalInvestors` | `api.finmindtrade.com` | daily | FINMIND_TOKEN | — | 大盤總計法人買賣 |
| 配息歷史 | FinMind | `TaiwanStockDividend` | `api.finmindtrade.com` | yearly | FINMIND_TOKEN | `t2_data.yearly` | 歷年現金/股票股利 |
| 公司基本資料 | FinMind | `TaiwanStockInfo` | `api.finmindtrade.com` | event | FINMIND_TOKEN | — | 產業分類、上市日期 |
| MOPS 財報 備援 | MOPS | `ajax_t164sb03` | `mops.twse.com.tw/mops/web/ajax_t164sb03` | quarterly | — | — | FinMind 失敗時的財報備援 |
| MOPS 月營收彙總 備援 | MOPS | `t21sc03` | `mops.twse.com.tw/nas/t21/sii/t21sc03_*.html` | monthly | — | — | 全市場月營收彙總 |
| Goodinfo 財報 備援 | Goodinfo | `StockFinDetail` | `goodinfo.tw/tw/StockFinDetail.asp` | quarterly | — | — | IFRS 命名異常時的備援 |

#### 🇨🇳 中國總經

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| 中國 OECD 領先指標 | FRED | `CHNLOLITONOSTSAM` | `fred.stlouisfed.org/series/CHNLOLITONOSTSAM` | monthly | FRED_API_KEY | `macro_info.chn_cli.value` | OECD 中國綜合領先指標(PMI 替代,trend=100;月後 ~60 天),v18.271 新增 |
| 中國商業信心(PMI proxy) | FRED | `BSCICP03CNM665S` | `fred.stlouisfed.org/series/BSCICP03CNM665S` | monthly | FRED_API_KEY | `macro_info.chn_pmi.value` | OECD 中國商業信心(對稱 US BSCICP02;月後 ~60 天),v18.271 新增 |
| 中國 CPI 年增率 | FRED | `CPALTT01CNM659N` | `fred.stlouisfed.org/series/CPALTT01CNM659N` | monthly | FRED_API_KEY | `macro_info.chn_cpi.value` | OECD 中國 CPI YoY(% YoY,月後 ~30 天),v18.271 新增 |
| 中國 M2 廣義貨幣 | FRED | `MABMM301CNM189S` | `fred.stlouisfed.org/series/MABMM301CNM189S` | monthly | FRED_API_KEY | `macro_info.chn_m2.value` | M2 廣義貨幣(信貸脈衝 proxy;月後 ~30 天),v18.271 新增 |
| USDCNY 匯率 | FRED | `DEXCHUS` | `fred.stlouisfed.org/series/DEXCHUS` | daily | FRED_API_KEY | `macro_info.usdcny.value` | CNY/USD 日匯率(已在 Fund 端 FX 換匯生產驗證),v18.271 新增 |

#### 🏦 ETF / 基金

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| ETF K線 OHLCV | yfinance | `(各 ETF .TW)` | `query1.finance.yahoo.com` | daily | — | `etf_single_data.price_df` | ETF 日線資料 (auto_adjust=True) |
| ETF 規模/Beta/費用率 | yfinance | `Ticker.info` | `query1.finance.yahoo.com` | daily | — | `etf_single_data.aum` | ETF AUM、Beta、Expense Ratio |
| ETF NAV 淨值 | FinMind | `TaiwanETFNetAssetValue` | `api.finmindtrade.com` | daily | FINMIND_TOKEN | `etf_single_data.premium` | ETF 折溢價計算 |
| TWSE ETF API | TWSE OpenAPI | `ETF/v1` | `/v1/ETF/{op_id}` | daily | — | — | ETF NAV 備援 |

#### 📰 新聞 RSS

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| Google News (中文) | Google News | `gnews-tw` | `news.google.com/rss/search` | event | — | — | 個股/總經中文新聞 |
| Google News (英文) | Google News | `gnews-en` | `news.google.com/rss/search` | event | — | — | 國際財經新聞 |
| CNBC 新聞 | CNBC | `cnbc-rss` | `search.cnbc.com/rs/search/combinedcms/view.xml` | event | — | — | 美股/國際新聞 |
| Yahoo Finance 新聞 | Yahoo Finance | `yahoo-finance-rss` | `finance.yahoo.com/news/rssindex` | event | — | — | 美股相關新聞 |

#### 🔄 三方備援

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| HiStock 融資餘額 | HiStock | `margin.aspx` | `histock.tw/stock/margin.aspx` | daily | — | — | 融資餘額第 3 段備援 |
| Goodinfo 融資餘額 | Goodinfo | `goodinfo-margin` | `goodinfo.tw/tw/ShowMarginChart.asp` | daily | — | — | 融資餘額第 4 段備援（v10.55.0 新增） |
| TWSE rwd dayMargin | TWSE | `dayMargin` | `/rwd/zh/marginTrading/dayMargin` | daily | — | — | 融資餘額第 5 段備援（v10.55.0 新增） |
| Wearn 早期資料 | Wearn | `wearn-margin` | `stock.wearn.com/margin.asp` | daily | — | — | 多層備援的最後一線 |

#### 🤖 AI 服務

| 名稱 | 來源 | 識別 | 端點 | 頻率 | API Key | 狀態連動 | 用途 |
|---|---|---|---|---|---|---|---|
| Google Gemini | Google | `gemini-2.5-flash` | `generativelanguage.googleapis.com/v1beta` | event | GEMINI_API_KEY | — | AI 整合報告、總經摘要 |
