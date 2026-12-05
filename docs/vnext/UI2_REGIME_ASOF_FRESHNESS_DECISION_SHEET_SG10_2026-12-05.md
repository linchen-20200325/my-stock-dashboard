# SG-10 決策單：市場位階資料日（regime as_of）與新鮮度規則

> **文件性質**：決策單。**單組撰寫、經兩輪非作者 QA（第一輪 PASS-with-edits；第二輪 PASS-with-edits，已依意見修正；第二輪僅措辭修正，未再審）、非授權、不構成施工。**
> 本文只整理事實與選項，供 AI 總管／GPT 產品總管裁示；**不改任何 src／shared／tests／DEC／BACKLOG／PROJECT_STATE**，不新增資料來源，不連網取數。
> 日期 2026-12-05；基準 `origin/main` 0923d45b（唯讀工作樹，僅本檔為未追蹤新檔）。
> 文中所有數字（行數以外的計數、鍵數、測試數、命中數）標「量測日 2026-12-05，可能漂移」，用 §8 指令現場重量。
> 引用一律寫「檔案：符號」，不寫行號。
> 永久規則（本文全程適用）：**零假資料、missing 不等於 0、proxy 不等於 real**；絕不以 `cl_ts`、`fetched_at`、`macro_state.json` 的 `timestamp`、`risk_cap_state.json` 的 `timestamp`（經 `RiskCapDisclosure.snapshot_ts` 對外）頂替資料日（SG-10 禁 `cl_ts`、DEC-205 禁 `fetched_at` 作資料日；`timestamp`／`snapshot_ts` 兩項為本單依同一精神的延伸，非原文）。

---

## §0 一句話結論與決策需求

**結論**：位階的資料日最晚在 L2 `build_warroom_summary`（13 鍵、無日期）已不存在（更早在 §1 第 2、4、6、7 步已分別丟失），之後 `get_macro_state`（9 個基本鍵）、`RegimeFact`（5 欄）都沒有承接欄位；而且現行 `BREADTH_PROXY_SCORING_ENABLED=False` 使 health 恆為 None、位階恆為「尚未載入」或「未評估／資料不足」，**目前沒有任何有值的位階可以標日期**（INFERENCE，僅驗 `jingqi_info` 兩個寫入點；依現行旗標與程式路徑，Cloud 舊 pickle 快取未驗）。

**既有裁示（本單未讀原文）**：`docs/HANDOFF.md` 2026-11-23 段記載總管已裁 D1=A、**D2=D（現階段不顯示，維持「⬜ 資料日未提供」；位階一旦有值須重新請示）**、D3=A，裁示紀錄在 #1199 comment 7091332355，**尚未寫入 `DECISIONS.md`**；留言原文本單未讀（NV），以下僅轉述 HANDOFF 的記載。故**本單不重問 D2=D**，只處理「D2=D 之後、位階首次有值時」的口徑與新鮮度規則，供屆時（須重新請示）使用。**撰寫組推薦（供 AI 總管審）**：位階首次有值時以 E＋F1 為起點（見 §3、§4、§6）；該口徑仍須各自過 SG-10 擴契約 Gate，本文不授權。

| 項目 | 內容 |
|---|---|
| 要誰決定 | AI 總管、GPT 產品總管（SG-10 屬 NEWUI2_REAL_FEED_MAPPING §6 的 Stop Gate：擴既有 service 契約＝新資料定義；SG-10 原文：擴契約須客戶 Gate（Migration §3-7）；AUTONOMY-V1 之後是否改由總管裁定，本文不代判） |
| 要決定什麼 | (1)（D 已裁）位階首次有值後改選哪個口徑：A／C／E（B 不採）；(2) 若將來有日期，新鮮度規則用哪一套既有常數（F1／F2／F3／F4）；(3) 觸發條件：何時重新開本題（建議：位階首次出現 `is_loaded=True` 且有值） |
| 決策期限 | 無（現階段選 D 不需任何程式或文件之外的動作） |
| 若維持 D（HANDOFF 記載已裁） | 不動契約、不動程式、不動測試；只需在 BACKLOG 由總管登記重啟條件（本文不寫 BACKLOG） |
| 若選 A／B／C／E | 須另案：擴 `get_macro_state` 契約＋`RegimeFact`＋新鮮度判定＋多組測試與證據重跑（§5）；另需 DG-PIT（B＋X 射程內）、逐腿 DG-LIC、`I1144-WIRING-GATE`（若涉及接線）；C 另需 UI 草稿先行（CLAUDE.md §-1.5 v3 §03-2 ①） |

與既有文件的關係：`docs/vnext/UI2_REGIME_PRODUCT_DEFINITION_DECISION_REQUEST_2026-11-22.md` §3.2 已列 A／B／C／D 四選項並推薦 D；本單**沿用其 A–D 字母與語意**，新增候選 E，並補上「各步驟資料日是否攜帶」的逐步查證、新鮮度規則候選與受影響測試清單。請示文 §3.2 原「條件式後備」為 **A**（月頻腿參與時再考慮 C）；本單改推 **E＋F1** 的理由：現行腿集合實際固定（廣度代理不計分、M1B 停用，見 §2 備註 A），A 的「參與集合會浮動」難點在現況下可由規則固定（E）取代。客戶是否已回覆該請示：repo 內未找到直接回覆；HANDOFF 記載總管已裁 D2=D（見上，原文 NV）。

---

## §1 現行位階計算鏈與「資料日是否攜帶」

事實來源均為讀碼（量測日 2026-12-05）。「攜帶」指該步驟的輸出裡有一個代表資料日的欄位。

| # | 步驟（檔案：符號） | 輸入資料日在哪 | 輸出是否攜帶資料日 | 備註 |
|---|---|---|---|---|
| 1 | `src/services/market_strategy.py`：`market_regime`／結果 `index_as_of` | `^TWII` 日 K 最後一筆日期 | **攜帶**（`result['index_as_of']`，經 `shared.dated_value.iso_date_or_none`） | 只代表大盤指數腿；存在 session 的 `mkt_info` |
| 2 | `src/services/market_assessment_apply.py`（大盤分組裝） | 外資現貨淨額取自 `cl_data['inst']`，日期是 `cl_data['inst_date']` | **丟失**：大盤分已含外資現貨腿，但 `index_as_of` 只描述指數 K 線，不描述外資腿 | 見 §2 備註 B |
| 3 | `src/services/macro_fetch_orchestrator.py`：`fetch_macro_bundle` → `cl_data` | `inst_date`（字串或 None） | 攜帶，但只在 session 的 `cl_data` | `inst_date` 可由前次 `prev_cl_data` 沿用 |
| 4 | `src/services/jingqi_calc.py` → `jingqi_info`（8 鍵） | `src/data/daily/daily_data_fetchers.py：fetch_adl` 內部以日期為列鍵 | **丟失**：`jingqi_info` 無日期鍵；`fetch_adl` 的列只標 `is_proxy`，沒有 `is_proxy=False` 的分支 | proxy 不等於 real；`shared/macro_provenance.py：jingqi_for_scoring` 對代理回 None。另有 `src/ui/tabs/macro/section_short.py` 的單日上漲佔比備援也寫入 `jingqi_info`（同為 `is_proxy=True`、無日期鍵） |
| 5 | `src/data/macro/leading_indicators.py`（先行指標） → `li_latest` | 取數時有交易日（函式內 `_date`） | 逐欄日期是否保留未核對（NOT VERIFIED）；列級日期 `li_latest.iloc[-1]['_date']` 已被 `leg_as_of_from_inputs` 使用 | 外資期貨淨額另有「值凍結」偵測，凍結即降為 None |
| 6 | `src/compute/macro/macro_helpers.py：calc_traffic_light(mkt_info, jingqi_info, cl_data, li_latest)` | 四個輸入各自的日期（如上） | **丟失**：回傳 dict（color／icon／label／…／regime／effective_regime／light／regime_source）無任何日期鍵 | docstring 列出的回傳鍵不含日期 |
| 7 | `shared/regime_arbiter.py：arbitrate_regime(trend_regime, market_score, health, futures_net_lots, …)` | 無日期參數 | **丟失**（簽名本身無日期） | 唯一仲裁點；回傳 `RegimeVerdict`（含 source 分支識別碼） |
| 8 | `src/compute/macro/warroom_summary.py：build_warroom_summary(tl, mkt_info)` | 只收到 `tl` 與 `mkt_info` | **丟失**：`WARROOM_SUMMARY_KEYS` 共 13 鍵，無日期；docstring 明寫「不含時間戳」 | 這是**日期可被補回的最後一個仍看得到 `mkt_info.index_as_of` 的位置**，但看不到 `cl_data.inst_date` |
| 9 | `src/services/warroom_apply.py：compute_and_store_warroom_summary` | session | 丟失（寫入 session，無時間戳） | Legacy 寫入端；UI2 Preview 不呼叫它（G2F 禁名） |
| 10 | `src/services/macro_state_locker.py：get_macro_state` | 讀 `warroom_summary` 或 `macro_state.json` | **丟失**：`_out` 基本 9 鍵（regime／light／source／trend_regime／health／defense／exposure_limit_pct／traffic_light／is_loaded），可選 `risk_cap_disclosure`、`file_error` | `macro_state_is_expired` 只用 `timestamp`（寫檔時間），不是資料日 |
| 11 | `src/services/allocation_service.py：get_macro_regime` | 轉呼叫 `get_macro_state`，讀 `st.session_state.get('warroom_summary')` | 丟失 | 全站唯一位階橋樑 |
| 12 | `src/services/ui2/real_feed.py：_read_regime` | — | 丟失：建 `RegimeFact`（regime／light／source／is_loaded／has_file_error，5 欄） | feed 不 import 時鐘（G2F 禁 datetime／time） |
| 13 | `src/services/ui2/real_canonical.py：regime_spec`／`REGIME_ASOF_NOTE` | — | 固定 `as_of: None`，文案「資料日未提供（市場位階未提供資料日）」 | 與 DEC-202 O2、DEC-190 延後項同向 |

另有一條「時間戳」旁路，**不是資料日、不得頂替**：`src/compute/macro/macro_session_patch.py` 把 `cl_ts` 設為更新當下的 `now_str`；`macro_state.json` 的 `timestamp`、`risk_cap_state.json` 的 `timestamp`（經 `RiskCapDisclosure.snapshot_ts` 對外）均為寫檔／快照時間。

另有一個**容易誤借的日期欄**：`risk_cap_state.json` 另載 `input_asof`（`src/services/risk_cap_apply.py` 的快照附帶欄位，`risk_cap_history_service` 也記錄），那是**風險上限引擎各輸入**的資料日，**不是位階各腿的資料日**；若要借用須另案定義，本文不採。

**FACT 小結**：資料日在第 2、4、6、7、8 步分別丟失；要在 UI2 看見位階資料日，**至少要擴第 8、10、11、12 四處的契約**（§5），並且要先定義第 2 步那種「合成分數裡有多少腿、各腿幾號日期」的口徑（§2、§3）。

---

## §2 各輸入腿的真實資料日

位階結論由 `arbitrate_regime` 的四個輸入決定：`trend_regime`、`market_score`、`health`、`futures_net_lots`。下表列出每一條實際或潛在參與的腿。

| 腿 | 進入位階的路徑 | 資料日真正出處 | 頻率 | 日期目前住在哪 | 目前是否可能有值 |
|---|---|---|---|---|---|
| 大盤指數腿（趨勢面、`market_score` 主體） | `market_regime` → `mkt_info['regime']`、`['score']` | `index_as_of`（`^TWII` 最後一根 K 的日期） | 日頻 | session `mkt_info` | 取數成功時有；失敗／過期／MA120 不足時 `get_market_assessment` 整包回 None |
| 外資現貨腿（已嵌入 `market_score`） | `market_assessment_apply`：`foreign_net` 取自 `cl_data['inst']` | `inst_date`；⚠️ `inst` 為空時 `inst_date` 可能是**請求日而非資料日**（見 `macro_forward_test.leg_as_of_from_inputs` 註解），故只有 `inst` 非空時才可當資料日 | 日頻 | session `cl_data` | 有；`is_net_observed` 為假時視為缺值 |
| 市場廣度 `ad_ratio`（`df_adl` 末列） | `market_regime` 的選填腿（`+1` 分母） | `df_adl` 末列日期 | 日頻 | session `df_adl` | **僅非代理才計分；現恆不計分**（`fetch_adl` 只產出代理列，DEC-074 B） |
| 廣度腿（`health` 的 60% 權重，`HEALTH_WEIGHT_JQ=0.6`） | `jingqi_info['avg']` → `jingqi_for_scoring` | `fetch_adl` 各列的日期鍵（未帶出 `jingqi_info`） | 日頻 | 只在 `fetch_adl` 的 df 內 | **恆 None**：`BREADTH_PROXY_SCORING_ENABLED=False` 且 `fetch_adl` 只產出 `is_proxy=True` 的列 → health 恆 None |
| 外資期貨淨口數（只在仲裁分支 1 起作用） | `li_latest` 的外資大小欄 → `futures_net_lots` | 先行指標取數交易日（逐欄是否保留 NOT VERIFIED） | 日頻 | session `li_latest` | 值凍結即降為 None |
| 景氣／M1B-M2 腿 | `market_regime` 的 `m1b_m2` 選用腿 | 月頻公布日 | 月頻 | — | **停用**：`M1B_M2_LEG_ENABLED=False` |
| 外資加分（`HEALTH_FNET_BONUS`） | health 公式 | — | — | — | 值為 0，無貢獻 |

**備註 A（腿集合機制上會浮動）**：`market_regime` 的 `max_score` 機制上隨選用腿浮動（固定 4 項，加廣度腿與 M1B 腿各 +1；M1B 停用時最多 5；`calc_traffic_light` 內以 `_mkt.get('max_score') or 4.0` 正規化）。**現行旗標下 `ad_ratio` 為代理不計分、M1B 停用，`max_score` 恆為 4**（量測日 2026-12-05，讀 `src/services/market_strategy.py` 的 `_max` 邏輯與旗標）。「哪幾條腿參與當日結論」在旗標改變後會變，所以「位階資料日」不是單純加一欄，而是先要定義**參與集合**；E 的固定核心集即為現行旗標下的固定集合，且須註明外資腿僅在 `inst` 非空時 `inst_date` 才算資料日。這與請示文 §3.2 的前提一致。
**備註 B（單一 `index_as_of` 會高估）**：大盤分已含外資現貨腿，其日期是 `inst_date` 而非 `index_as_of`。若只用 `index_as_of` 代表位階，會在外資資料較舊時宣稱比實際更新。
**備註 C（目前無腿可指）**：health 恆 None → `arbitrate_regime` 走 `UNLOADED_VERDICT`／`UNEVALUATED_BREADTH_VERDICT`，source 為 `unloaded` 或 `unevaluated:breadth_unavailable`，`is_loaded` 對外為 False。**今天沒有「位階有值」的情形**（INFERENCE，依現行旗標與程式路徑；僅驗 `jingqi_calc.py` 與 `section_short.py` 兩個 `jingqi_info` 寫入點，Cloud 舊 pickle 快取未驗），任何日期口徑都無實際資料可驗證。
**備註 D（每腿權利與 PIT 狀態）**：各腿資料日的來源權利（DG-LIC）與 PIT 狀態（DG-PIT）需逐腿確認；本文不判定。

---

## §3 as_of 候選定義（A–E）

字母 A–D 沿用請示文 §3.2；**E 為本單新增**。

| 候選 | 定義 | 優點 | 缺點／風險 | 需先定義的前提 | 後續 Gate |
|---|---|---|---|---|---|
| **A** 參與腿最早日 | 位階資料日＝實際參與當日結論的各腿資料日的最小值；任一腿缺日則整體不顯示（fail-closed） | 不高估新鮮度；與 CLAUDE.md §1 同向 | 「參與集合」機制上會浮動（§2 備註 A）；若有月頻腿參與，最早日幾乎恆為數週前；單一舊腿拖低整體 | 參與集合的判定規則（誰來判、何時判） | SG-10、DG-PIT、逐腿 DG-LIC、`I1144-WIRING-GATE` |
| **B** 參與腿最晚日 | 各腿資料日的最大值 | 看起來最新 | **高估新鮮度**，舊腿被新腿掩蓋；等同為舊資料背書 | — | **不推薦**（違反不造日期、寧可保守） |
| **C** 各腿並列 | 不合成單一日期，逐腿列出資料日 | 最誠實、可稽核；符合 DG-PIT「只顯示最新值的資料日」 | 版面異動，須先出文字線框草稿；與 🗂 第一屏單一資料日計數口徑如何對映待另定；畫面變重 | 各腿日期的來源與權利逐腿確認；版面草稿 | SG-10、DG-PIT、逐腿 DG-LIC、UI 草稿先行 |
| **D** 不顯示 | 即使位階日後有值，也維持「⬜ 資料日未提供」；🗂 仍計「資料未備」 | 不動契約、不新增文案；與現狀、DEC-202 O2 一致 | 位階有值時使用者無從判斷新舊；請示文 §3.2 D 列（引 DEC-202 O2 精神）：「多頭」等顯示不構成已確認資料日期 | 無 | 無；但 DEC-190 延後項要求位階一旦有資料日須重審「載入→資料未備」歸類 |
| **E** 固定核心腿集最早日（新增） | 事先**寫死**一組日頻核心腿（候選：大盤指數腿 `index_as_of`＋外資現貨腿 `inst_date`，廣度腿與期貨腿在其有「非代理、帶日期」的來源後才可納入），位階資料日＝該固定集合的最小值；集合內任一腿缺日則整體 fail-closed；集合外的腿不參與日期，並在揭露列註明「未納入」 | 把 A 的「參與集合會浮動」換成「集合由規則固定」，消除最難定義的一塊；不高估 | 集合是一個**新資料定義**，必須有人拍板且須能隨權重規則變動而同步；集合外的腿（如期貨腿在分支 1 起決定性作用時）會讓日期低估「結論所依資料」的舊度或漏標；月頻腿不在集合內時，宣稱的是「日頻核心腿的日期」而非「整個結論的日期」 | 固定集合的成員、與 `arbitrate_regime` 分支的對映、集合與 `HEALTH_WEIGHT_*`／`max_score` 的同步機制 | 同 A；另須在契約文字載明「僅代表固定核心腿」 |

**共通限制**（不論選哪個）：不得造日期；不得以 `cl_ts`／`fetched_at`／`timestamp`／`snapshot_ts`（`RiskCapDisclosure` 欄位，來自 state 的 `timestamp`）頂替；不得以 `signals.parquet` 的 per-leg 純觀測欄（`shared/macro_forward_test_schema.py`，`src/compute/macro/macro_forward_test.py：leg_as_of_from_inputs` 產出）做新鮮度判斷（其 schema 註解禁止）；不得以過去的 forward-test 快照代替 live 位階（DEC-161）；任何帶日期的選項都要擴既有 service 契約，屬 SG-10。

---

## §4 新鮮度規則候選（只重用既有常數，不新增數字）

前提：位階若有日期，才談得到新鮮度；`build_market_lens` 已預留 `regime_as_of` 與 `regime_is_stale` 兩個選填參數，只有 `regime_is_stale is False` 且資料日為合法 ISO 日期時才可能 Level 2（Level 1 目前擱置：`EMITTABLE_LEVELS={0,2}`；目前無 production caller）。

| 候選 | 規則（全部是既有常數／函式） | 單位與口徑 | 適用性判斷 | 限制 |
|---|---|---|---|---|
| **F1** DEC-029 日頻計分輸入規則 | `shared/freshness_policy.py：assess_daily`，上限 `DAILY_MAX_LAG_TRADING_DAYS=3`（落後超過 3 個交易日＝未評估、不計分）；DEC-029 為客戶 Q-z37=A | **交易日**；需 L3 提供 `CalendarSets`，基準日（today）由 L3 傳入 | 對「各腿的日頻輸入」最貼近：該檔 docstring 明寫計分輸入的 freshness 以 `FRESHNESS_POLICY` 為準 | 位階是「合成結論」還是「計分輸入」的分類屬判斷（INFERENCE）；時鐘只能在 L3（見下）；DEC-029 列舉的日頻輸入（VIX、BIAS240、PCR、外資期貨、加權指數／MA5）**不含外資現貨**，E＋F1 套到外資現貨腿屬範圍延伸，須客戶／總管確認 |
| **既有 inline 閘** | `market_strategy.get_market_assessment` 的 `_days_old > 7`（**曆日**：末筆超過 7 個自然日整份評估回 None） | 曆日，**現行已生效**，與 F1／F2 並存 | `shared/freshness_policy.py` 檔頭已點名「接線批須決定它與判定的關係」；本單不代決 | 依現行程式路徑推論（INFERENCE，未驗所有 `market_regime` 呼叫端），位階若有值應已通過此閘（指數末筆 ≤ 7 曆日），F1 的 3 交易日是更嚴的第二道；兩者關係須在接線批定 |
| **F2** 顯示用日曆日門檻 | `shared/staleness.py：STALE_DAYS_DAILY=7`（曆日），UI2 台股卡片經 `src/data/macro/macro_cache_reader.py：compute_cache_staleness` 使用 | **曆日**，顯示用 | 較寬鬆；該檔註解的日頻範疇含「大盤 regime」；與 TWII 卡片口徑一致 | 與 F1 並存會有兩套天數；DEC-029 註明計分輸入以 F1 為準 |
| **F3** 裁決有效期 | `shared/staleness.py：MACRO_VERDICT_MAX_AGE_DAYS`（值等於 `STALE_DAYS_DAILY`）＋`macro_state_locker.py：macro_state_is_expired` | 曆日，**以 `timestamp`（寫檔時間）為基準** | **不適用於資料日**：套用它＝以 `timestamp` 頂替資料日，違反 DEC-205／SG-10 | 本單列出只為明確排除 |
| **F4** 不判新鮮度 | `regime_is_stale` 恆 None；只呈現資料日（若有） | — | 與現狀一致；Lens 維持 Level 0（缺新鮮度＝⬜ 無法判定） | 位階有日期時使用者無「是否過期」提示 |
| **F5** 月頻腿 | `shared/freshness_policy.py：assess_monthly`＋`shared/staleness.py：MACRO_PUBLICATION_LAG_DAYS`（發布期非客戶核定，見限制欄） | 月＋發布延遲 | **現行位階鏈沒有月頻腿**（M1B-M2 停用）；僅在將來有月頻腿參與時才相關 | 台灣 PMI 的發布期無客戶核定之正式定義（DEC-080 第 4 點＋總管 2026-10-24 判定：lag 1 天／緩衝 7 天皆 AI 依程式填寫）；`m1b_m2` 的 27 天為單一觀測點實測（`staleness.py` 註解）；皆不是行事曆（CLAUDE.md §2.3 CBC 列已有更正先例） |

**時鐘落點（硬限制，FACT）**：G2（VM 層，含 `real_canonical`）禁時鐘與 I/O；G2F 對 `real_feed` 以精確 import 白名單加禁名（`datetime`、`time`）加禁屬性（`now`、`today` 等）。故「今天是哪一天」「落後幾個交易日」**只能在 L3 service 計算**，`real_feed` 只拷貝結果；台股卡片即是如此（`src/services/market_twii_view_service.py` 在 L3 取單一台北基準日，feed 只拷貝 `is_stale`／`as_of_future`）。位階若要有 `is_stale`，同樣必須由 L3（例如 `get_macro_regime` 一側或新的 L3 薄函式）算好再交給 feed。

---

## §5 最小欄位差額與受影響測試（只描述，不實作）

### 5.1 若採 A／B／C／E 其一，最小欄位差額（描述）

| 層 | 位置 | 最小變動 | 備註 |
|---|---|---|---|
| L2 | `warroom_summary.py：WARROOM_SUMMARY_KEYS`／`build_warroom_summary` | 新增一個日期鍵（13 → 14）；但此處只看得到 `mkt_info.index_as_of`，看不到 `cl_data.inst_date` 與 adl／先行指標日期 | 要承載 E 或 A，需要把更多腿的日期傳進來，簽名也要擴（`build_warroom_summary(tl, mkt_info)` 現只收兩參數） |
| L3 | `warroom_apply.py：compute_and_store_warroom_summary` | 在組裝時由 session 取各腿日期，交給上列函式 | Legacy 寫入端；UI2 Preview 不呼叫它 |
| L3 | `macro_state_locker.py：get_macro_state` 的 `_out` | 基本鍵 9 → 10（日期）；若要新鮮度，再加 1 個 `is_stale`（三態：True／False／None） | 時鐘只能在這一側或更上游 L3 |
| L3 | `allocation_service.py：get_macro_regime` | 透傳新鍵 | — |
| UI2 feed | `real_feed.py：_read_regime` | 以 `d.get(...)` 拷貝；`RegimeFact` 5 欄 → 6～7 欄 | `has_file_error` 為預設值欄位，新增欄位也應給預設值以免打破既有 14 處建構 |
| UI2 canonical | `real_canonical.py：RegimeFact`／`validate_regime_fact`／`regime_spec`／`REGIME_ASOF_NOTE`／`_regime_item_spec` | 驗 ISO 日期；`regime_spec` 的 `as_of` 由固定 None 改為取值；`_regime_item_spec` 目前只接受 not_evaluated／undeterminable／missing／unavailable 四態，其餘（含 in_rule、stale）一律 raise ValueError，需重定義 | 不得新增 Enum／DataStatus／FieldState／信心分數（DEC-225 第 2 點） |
| Lens | `market_lens.py：build_market_lens` | 呼叫端現行恆傳 None；若位階有日期，改由 snapshot 取值傳入 | 契約 §5 步驟 3–5 各自有 Gate |

**頭號阻礙（FACT）**：UI2 Preview 的位階取自 session `warroom_summary`，而 session 的位階輸入（大盤分、廣度、外資、先行指標）只在 Legacy 更新流程之後才存在；DEC-161 明確不授權以 `macro_state.json` 冒充 headless 來源。所以**即使欄位擴好，在沒有 headless 來源前，UI2 Preview 的位階仍是 `unloaded`，日期欄仍是 None**（INFERENCE：由 DEC-161 與 `_read_regime` 讀 session 推得）。

### 5.2 受影響測試與守衛（讀碼推論、未實跑，NV）

| 測試／守衛 | 為何受影響 | 備註 |
|---|---|---|
| `tests/test_batch_z60.py` | 釘 `WARROOM_SUMMARY_KEYS` 鍵序與長度（斷言長度 13、鍵序相同）；另有 `TestOldFilesUntouched`（`_BASE_COUNT=91`、`_BASE_DIGEST`，涵蓋 Legacy UI 目錄與 `app.py`）：只在動到該目錄檔案時才紅 | 讀碼推論、未實跑（NV） |
| `tests/test_ui2_real_feed.py` | 含 `RegimeFact` 欄位集合斷言與 `WIRED_PATHS`；`RegimeFact` 欄位變動會牽動 | 讀碼推論、未實跑（NV） |
| `tests/test_ui2_data_freshness_overview.py`、`tests/test_ui2_data_freshness_items_w3p1.py` | 後者含「不補造 regime.as_of」「regime 帶 as_of」牙齒項；位階口徑改變須同步改測試語意 | 讀碼推論、未實跑（NV） |
| `tests/test_ui2_market_wired_status.py` | `BASE_HASHES` 共 130 筆 VM 雜湊（量測日 2026-12-05），輸出有變的 snapshot×頁面組合會紅，需重算（新增欄位給預設 None 且 VM 輸出不變則雜湊不變） | 讀碼推論、未實跑（NV） |
| `tests/test_ui2_market_lens.py` | 含 `regime_as_of`／`regime_is_stale` 的 Level 判定 | 讀碼推論、未實跑（NV） |
| `tests/test_ui2_guards.py` G2／G2F | 若時鐘或日期運算誤放 VM／feed 會紅；G2F 白名單若要新增名稱須走過審流程 | 讀碼推論、未實跑（NV） |
| `tests/ui2_viewport/measure_viewport.py` 的 `source_files`／`source_hash` 與 DEC-137 四份存證 | `source_files` 只含 `src/ui2/**/*.py`＋`app_ui2.py`＋量測腳本，**不含** `src/services/ui2/**`、`shared/ui2_contract/**`：只動 services／shared 時 hash 不變、既有存證仍判新鮮，但內嵌文字可能已過時，須人工判定是否重跑；動到 `src/ui2/**` 才使 hash 改變，須依文件程序重跑存證 | 讀碼推論、未實跑（NV） |
| 引用 `get_macro_state`／`get_macro_regime` 的測試（44 檔，量測日 2026-12-05） | 契約鍵增加時，凡斷言精確鍵集合者會紅；是否有精確鍵集合斷言未逐檔核對 | 讀碼推論、未實跑（NV） |

---

## §6 AI 推薦、理由與替代方案

**推薦（非裁示）**：

1. **現階段維持 D**（HANDOFF 記載總管已裁 D2=D，原文 NV）：維持「⬜ 資料日未提供」，不動契約；新鮮度選 **F4**（不判）。
2. **預先建議（非裁示）重啟條件與起點**：位階**首次出現 `is_loaded=True` 且有值**時，重新開本題；屆時以 **E（固定核心腿集最早日，fail-closed）＋F1（DEC-029 的 3 個交易日，逐腿判、任一腿未過即整體不新鮮）** 為起點，**而非 A**。
3. 無論選什麼，**B 不採**，**F3 不採**，**任何以 `cl_ts`／`fetched_at`／`timestamp`／`snapshot_ts`（`RiskCapDisclosure` 欄位，來自 state 的 `timestamp`）頂替資料日一律不採**。

**理由**：

| # | 理由 | 依據 |
|---|---|---|
| 1 | 今天沒有「有值的位階」，為不存在的資料預先鎖死日期口徑無從驗證 | §2 備註 C；請示文 §3.2 理由 (1) |
| 2 | A 的難點是「參與集合會浮動」，E 把它換成「由規則固定」，是最小的新定義，且不高估 | §2 備註 A、B |
| 3 | 位階有值前，一旦現在就加欄位，會動 4 個 L3／feed 契約點、數十個測試與 130 筆雜湊，卻得到恆為 None 的欄位 | §5.1、§5.2 |
| 4 | F1 是客戶已裁示（DEC-029）的日頻計分輸入規則，且為交易日口徑；F2 是顯示用、較寬，若兩套並存會讓同一位階出現兩種「過期」 | §4 |
| 5 | 時鐘只能在 L3：任何新鮮度方案都要由 L3 算好再傳 feed，不得在 VM／feed 讀日期 | G2／G2F |
| 6 | DEC-202 O2 只涵蓋「有值無日期」；本單不重問該判定，只處理它之後的口徑 | 請示文 §1.1 |

**替代方案**：

| 替代 | 何時較佳 | 代價 |
|---|---|---|
| A（最早日，浮動集合） | 客戶要求「真正參與當日結論的腿」逐日精確，且願意先定義參與判定規則 | 規則難定、月頻腿加入後長期過舊 |
| C（並列） | 將來有月頻腿或腿很多，單一日期必然誤導 | 版面異動須先出草稿；與 🗂 計數口徑需另定 |
| F2 取代 F1 | 只做顯示、不當決策依據、想與台股卡片口徑一致 | 與 DEC-029 的計分輸入規則出現第二套天數 |
| 先做 headless 來源再談日期 | 客戶真的需要 UI2 Preview 位階有值 | 這是 G-F2 以後的獨立題，不在本單範圍 |

---

## §7 與既有 Gate 的邊界

| Gate／決議 | 與本單的關係 | 本單的邊界 |
|---|---|---|
| NEWUI2_REAL_FEED_MAPPING §6 **SG-10** | 本單正是 SG-10 的決策材料；擴契約＝改既有 service＝新資料定義 | 不擴任何契約；選 D 時 SG-10 不解除也不需解除 |
| DEC-205（DG-PIT＝B＋X、DG-LIC＝A） | 只允許顯示最新值的資料日；`fetched_at` 僅內部稽核；不得用缺 `published_at` 的資料做歷史序列／比較／回測 | 本單所有候選都只顯示「最新值的資料日」；DG-LIC 逐腿 HOLD 不因本單解除；DEC-205 明載不授權 `src/ui2/**`／`real_feed`／G2F 白名單接線 |
| DEC-190 延後項 | 位階契約無 `as_of`，若日後新增，「載入→資料未備」歸類須重審 | 若選 A／B／C／E，重審是必做前置；選 D 不觸發 |
| DEC-202 O2 | 有值無日期＝歸資料未備，非缺陷，維持現狀 | 不重問；DEC-202 同時載明新增揭露字句、改計數口徑、口徑鎖定測試未授權 |
| DEC-161（G-F1 方案 A） | 不以 session 的 `macro_state.json` 或推播 SA 冒充 headless 來源；位階輸入只在 session | 本單不提 headless 來源方案；§5.1 頭號阻礙據此 |
| DEC-224 第 2、3 點 | Level 0–2 僅為呈現層；比較須「同來源、同口徑、日期有效」，無有效日期 ⇒ 不比較 | 缺日期＝Level 0／「⬜ 無法判定」，與 `build_market_lens` 現行判準一致；該判準是 AI 總管內部判準，可推翻（契約 §5 自述） |
| DEC-225 第 2 點 | 不新增 Enum／DataStatus／FieldState／信心分數；stale、PIT 不合格、未來日、歧義日不得成為 Level 1 內容 | 新鮮度只用既有常數與三態 bool，不新增狀態型別 |
| DEC-080 第 4 點＋總管 2026-10-24 判定 | 台灣 PMI 的發布期無客戶核定之正式定義（不得自行發明；lag 1 天／緩衝 7 天皆 AI 依程式填寫） | F5 僅列為將來有月頻腿時的參考，現不適用；`m1b_m2` 27 天為單一觀測點實測 |
| DEC-074 B | 代理廣度不計分 → health 恆 None | 本單前提（§2 備註 C）；本單不討論重新啟用代理廣度 |
| ONEBRAIN_TOPIC_LENS_CONTRACT §5 步驟 3–5 | 位階資料日／新鮮度、版面、Provider 各自 Gate | 本單只處理步驟 3 的決策材料 |
| `I1144-WIRING-GATE` | UI2 市場頁 runtime 接線仍未授權 | 本單不涉及接線 |
| 治理：UI 草稿先行（CLAUDE.md §-1.5 v3 §03-2 ①） | 任何版面、欄位增減、分頁動線異動須先出文字線框 | 候選 C（並列）會異動版面；A／B／E 若新增可見欄位亦同；本單不產出線框 |
| 治理：獨立複驗（CLAUDE.md §-2 規則 3、4、6） | 全稱句須獨立組驗證 | 本單單組撰寫、經兩輪非作者 QA（第一輪 PASS-with-edits；第二輪 PASS-with-edits，已依意見修正；第二輪僅措辭修正，未再審），見 §8 與結語 |

---

## §8 FACT／INFERENCE／NV 彙總與掃描指令

### 8.1 彙總

| 類別 | 項目 |
|---|---|
| **FACT**（讀碼或指令可重現） | 位階鏈各步驟攜帶／丟失資料日的情形（§1）；`WARROOM_SUMMARY_KEYS` 13 鍵、`get_macro_state` `_out` 基本 9 鍵、`RegimeFact` 5 欄且無 as_of；`arbitrate_regime` 簽名無日期參數；`BREADTH_PROXY_SCORING_ENABLED=False`、`M1B_M2_LEG_ENABLED=False`、`HEALTH_FNET_BONUS=0`；`fetch_adl` 只產出 `is_proxy=True` 的列；`DAILY_MAX_LAG_TRADING_DAYS=3`、`STALE_DAYS_DAILY=7`、`MACRO_VERDICT_MAX_AGE_DAYS` 等於 `STALE_DAYS_DAILY`；G2F 禁 `datetime`／`time`／`now`／`today`；`build_market_lens` 的兩個選填參數與 `EMITTABLE_LEVELS={0,2}`；`BASE_HASHES` 130 筆；`RegimeFact(` 建構共 14 處（含測試）；`test_batch_z60.py` 釘 13 鍵 |
| **INFERENCE**（由事實推得，未獨立驗證） | 現階段位階恆無值，故任何日期口徑無實值可驗；位階屬「合成結論」或「計分輸入」的分類；欄位擴好後 UI2 Preview 仍因無 headless 來源而恆 None；E 的固定集合成員為候選而非定案；§5.2 各測試「會紅」的推斷 |
| **NV**（NOT VERIFIED） | #1199 comment 7091332355 原文未讀（D2=D 僅據 HANDOFF 轉述）；客戶是否已直接回覆請示文 §3.2（repo 內未找到）；本次未跑 pytest；先行指標 `li_latest` 逐欄是否保留日期；`jingqi_info` 之外是否另有保存 adl 日期的 session 鍵；§5.2 全部測試未實跑；44 個引用 `get_macro_state`／`get_macro_regime` 的測試中有無精確鍵集合斷言；各腿 DG-LIC／DG-PIT 狀態未核對；`cl_ts` 18 個引用檔未逐檔判讀；DEC-177 Q5 指涉哪一題未查（請示文 §1.2 已列候選，本單不引用） |

### 8.2 掃描指令（自 repo 根目錄執行，皆唯讀；命中數量測日 2026-12-05，可能漂移）

| # | 指令 | 驗證目的 | 量測結果 |
|---|---|---|---|
| S1 | `git grep -n "RegimeFact(" -- src tests scripts app.py app_ui2.py \| wc -l` | `RegimeFact` 建構點數 | 14（分布 8 個檔，含 `real_feed.py` 1 處） |
| S2 | `grep -rn "regime_as_of" src shared tests scripts app.py app_ui2.py --include=*.py \| wc -l` | 位階日期參數的使用範圍 | 20（僅 `market_lens.py` 與 `test_ui2_market_lens.py`） |
| S3 | `python3 -c "from src.compute.macro.warroom_summary import WARROOM_SUMMARY_KEYS as K;print(len(K))"` | 戰情摘要鍵數 | 13 |
| S4 | `git grep -ln "index_as_of" -- src shared \| wc -l` | `index_as_of` 出現檔數 | 7 |
| S5 | `git grep -ln "assess_daily" -- src shared` | `assess_daily` 是否已有 production 呼叫端 | 2 檔：`shared/freshness_policy.py`、`shared/price_asof_label.py` |
| S6 | `git grep -ln "cl_ts" -- src shared \| wc -l` | `cl_ts` 的使用面（須確認無人拿它當資料日） | 18 檔（本單未逐檔判讀用途，僅確認 `macro_session_patch.py` 寫入 `now_str`） |
| S7 | `git grep -ln "macro_state_is_expired" -- src shared \| wc -l` | 裁決有效期的使用面 | 6 |
| S8 | `git grep -ln "DAILY_MAX_LAG_TRADING_DAYS" -- src shared tests \| wc -l` | F1 常數的使用面 | 7 |
| S9 | `git grep -ln "get_macro_state\|get_macro_regime" -- tests \| wc -l` | 契約變動的測試波及面 | 44 |
| S10 | 於 `tests/test_ui2_market_wired_status.py` 取 `BASE_HASHES` 區塊，以正規式計 `"<名稱>\|<頁>": "<hex>"` 項數 | VM 雜湊筆數 | 130 |
| S11 | `grep -n "^import\|^from" src/services/ui2/real_feed.py` | 確認 feed 無時鐘 import | 僅 `__future__` 與 `real_canonical`（函式內延遲 import 兩個 L3 service） |

---

本決策單經兩輪非作者 QA（第一輪 PASS-with-edits；第二輪 PASS-with-edits，已依意見修正；第二輪僅措辭修正，未再審）；任何「已查證」字樣僅限於本文列出的檔案與指令範圍。
