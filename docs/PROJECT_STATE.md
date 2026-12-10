# PROJECT_STATE — 仍有效的專案知識（my-stock-dashboard）

> 只寫仍有效、會影響下一個 AI 判斷的耐久知識與產品實際狀態。未結義務與任務只在 `docs/BACKLOG.md`（本檔只引 ID）；現行接手點只在 `docs/HANDOFF.md`；裁示與取代鏈只在 `docs/DECISIONS.md`；規則本文只在 `PROJECT_RULES.md`（本檔不複製）。本檔不授權施工、merge、deploy，不解除任何 Gate。
> 狀態分三格寫：**已實作未驗證**、**已驗收**、**待查證（NV）**。PR 合併不等於產品完成。與 GitHub 實況不一致時以 GitHub 為準。
> 量測：基準不寫死 SHA 與規則指紋：以 `git log -1 -- CLAUDE.md PROJECT_RULES.md` 的 LIVE 為準（`PROJECT_RULES.md` 36.1）；main 會被資料 cron 與其他 PR 推進，引用前重查。本檔不含任何 secret。

## 1. 產品方向與現行目標

- 方向：投資決策 OS（Decision-first）。North Star：每天過濾市場噪音，只把真正需要做決定的事送到面前，每個結論可追溯到正式規則與客觀資料。反北極星：更多資料、指標、卡片、Gate、AI 文字。方向不是實作授權（DEC-056、DEC-057；Blueprint 為方向載體）。
- 現行正式產品目標＝R7：`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`（客戶核准 #1199 c7479212103）。R7 是目標層，不放行任何原保留 Gate。呈現契約入口：`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`；治理與呈現規則見 `PROJECT_RULES.md` 第 19、24、30 節。
- 路線 V1.0／V1.1／V2.0 的能力分界以 R7 §1 為準。V1.0 不延後安全、資料可靠性、必要證據完整性與原 Gate。
- 底層能力完整、前台極簡（DEC-072）：同一能力多頁引用只有一處 SSOT 計算，其餘頁只做呈現。
- 四個概念分開、不合併、不建綜合分數：市場位階、指標危險度、Risk Cap、台股趨勢（DEC-071；`PROJECT_RULES.md` 第 28 節）。「台股趨勢／國際趨勢」至今無核准定義：`shared/decision_digest.py` 內 `tw_trend`、`intl_trend` 仍為 `NOT_DEFINED`（`VN1-MT-TREND-DEF`）。
- 歷史泡沫案例只作研究比較，不成為 production 門檻；市場趨勢研究基準與維度清單見 `docs/vnext/MARKET_TREND_RESEARCH_BASELINE_2026-11-03.md`（Research Framework，非 Approved 規則；`PROJECT_RULES.md` 第 28 節）。

## 2. 資料與 AI 的邊界

- 資料層只負責取得、驗證、標準化、缺值狀態；AI 只讀已驗證資料，不生成客觀資料、不猜缺值、不回寫、不改公式／權重／rule（DEC-027；`PROJECT_RULES.md` 第 13 節 D3～D10）。強 Action 不得只靠生成式 AI（DEC-054）。
- 硬規則：missing≠0、unavailable≠neutral、not evaluated≠safe、proxy≠real data、provenance／as-of／freshness 必須真實、no fake precision。
- 零分母或未定母集一律「無法判定」，不顯示 0%、100%、0/0（R7 §3）。

## 3. Risk Cap v2（原碼為準，已實作）

數值與常數以 `src/services/macro_state_locker.py::calculate_system_state` 與其模組常數為準；改任何公式／門檻屬 Decision Gate（`PROJECT_RULES.md` 第 4 節）。
- 規則版本 `shared/risk_cap_policy.py::RISK_CAP_RULESET_VERSION`＝`risk_cap.v2`；分數自 60 起算，缺的輸入整條不算（不加不扣、不代預設）。
- 計分項：VIX、台灣 PMI 當期水位、BIAS240（須伴隨 VIX 偏高或 PMI 收縮才扣分；深度負乖離加分）、PCR。M1B−M2 資金項已停用、不計分、不算缺值（`shared/signal_thresholds.py::M1B_M2_LEG_ENABLED`＝False；DEC-049）。
- 初始曝險＝分數四捨五入到 10 的倍數、夾 0～100。三大硬否決只往下壓：薩姆規則觸發→上限 20；PMI 當期與前月皆低於 48→上限 40；外資期貨淨空（TX 當量口）低於 −35,000 且加權指數跌破 MA5→上限 30（`MACRO_VETO_*`）。等級：上限 ≥70 多頭、≥40 震盪、其餘空頭（`MACRO_EXPOSURE_*_MIN_PCT`）。
- 全缺 fail-safe：啟用中的數值輸入全缺且薩姆未觸發→「系統異常」預設，不給投資結論（DEC-041）。
- Required Core：VIX、PMI 當期、PMI 前月、外資期貨、指數是否跌破 MA5（`REQUIRED_CORE_INPUTS`；DEC-048），任一無法評估→本輪不產生新上限。可沿用 7 天內最近一次有效快照（`shared/staleness.py::MACRO_VERDICT_MAX_AGE_DAYS`），超過→持股「無法判定」；不得因缺資料放寬風控。Optional 缺項須揭露（DEC-051）；新 UI 用獨立快照檔（DEC-052）。
- 市場廣度代理值不計分（`BREADTH_PROXY_SCORING_ENABLED`＝False）；正式廣度來源未核准，狀態 NOT EVALUATED（`DH-GATE-BREADTH`）。

## 4. Risk Cap 歷史與寫入 Gate

- 保存方式：系統專用 Google Sheet（DEC-063），Git repo 不當 production datastore（DEC-062 Q4）；schema `risk_cap_history.v1`。Sheet 目前沒有任何正式列；畫面維持「從今天開始記錄」，不得製造歷史比較。舊 `macro_state.json` 只在 Streamlit Cloud ephemeral 磁碟（`AUD-C12`）。
- Writer：GitHub Actions `risk_cap_history_poc.yml` 的 `production-write` mode，只限 main、人工 `workflow_dispatch`，WIF 短期憑證、無 JSON key，寫入前先檢查核准旗標；單一 writer，禁第二 writer、distributed lock（DEC-064、DEC-066）。Environment `production-risk-cap` 與 WIF 條件已收緊，規格第 5 節 P1／P2／R1～R5 已驗收通過；正向換 token 未實測。
- Reader：L3 `risk_cap_history_reader_service.read_history`，唯讀身分只放 Streamlit secrets；空表真連線 smoke 通過；有資料狀態未驗（`VN1-PG-READBACK`）；無 UI 呼叫端（`app.py` 僅掛旗標式 smoke）。
- **目前 Gate**：`shared/risk_cap_history_policy.py::PRODUCTION_WRITE_APPROVED`＝False；production-write 從未成功寫入（Actions 該 workflow 最後一次 run＝2026-10-22，皆 dry-run／驗證）；每日排程未核准（DEC-066 F），禁新增 `schedule:`；失敗政策 FAIL-STOP，禁自動刪列、rollback、覆寫、盲目 retry。
- 重開前須先完成並驗證 `VN1-PG-VIX-ASOF`、`VN1-PG-VETO-TRACE`、`VN1-PG-PIT-CONSISTENCY`（三項語意已由 DEC-070 裁示，三項皆未實作），再走新的旗標 Gate。DEC-070 語意：每日代表時點「盤後且 D 日必要台股資料均已正式可得」；台股輸入以同一錨定交易日 D 為原則；VIX 只用判斷時點已完成收盤的資料；Yahoo 缺 `^TWII` 必要 K 棒→Fail-Stop，不以前一交易日頂替。台北 16:00 只是保守執行時間（Candidate）。
- 現況缺口（原碼）：`fetch_vix_block` 仍取 `^VIX` 3 個月日線最後一根，日期標籤無法區分未收盤暫定值；全 repo 無跨輸入日期一致性檢查；`build_record` 不讀 `veto_flags`、MA5 數值未保存。細節與待辦見上列 BACKLOG ID 與 `VN1-PG-CUTOFF-VERIFY`、`VN1-PG-YAHOO-PROBE`、`VN1-PG-L-PIT-GAPS`。
- 限制：Actions workflow 須客戶手動觸發（代理 API dispatch 回 403）；Claude Code 內 `gh` GraphQL 回 403，改用 REST。

## 5. 資料層、時點與資料權利

**時點與新鮮度（已實作；規則本文見 `PROJECT_RULES.md` 第 40 節）**
- 原則：No Look-ahead；觀測日＝真正所屬交易日；cache 存活≠資料新鮮；FRED 用 release_date；平日國定假日異常 K 棒（`AUD-C13`）；期貨結算日規則無定義來源。
- 資料層無統一的 `published_at`／`available_at` 欄位契約（無定義來源，須客戶提供或經 Decision Gate）；`fetched_at` 是抓取時間，不是 PIT 可得時間證據，歷史列多為一次 bootstrap 蓋章，不得用於歷史回測或跨日比較。`data_cache/metadata.json` 頂層 `updated_at` 是 cron 執行時刻，不是資料觀測日。
- 過期門檻並存四套，尚未統一（`DEC174-N1-STALE-THRESHOLD`，屬客戶 Gate）：`shared/freshness_policy.py::DAILY_MAX_LAG_TRADING_DAYS`＝3 個交易日（客戶核准的引擎計分輸入規則；UI2 目前不引用）；`shared/staleness.py::STALE_DAYS_DAILY`＝7 曆日（顯示用）；`SECTOR_FLOW_STALE_MAX_CALENDAR_DAYS`＝4 曆日；`EXTREME_STALE_MAX_CALENDAR_DAYS`＝10 曆日（外資極端風險腿）。

**資料現況（`data_cache/metadata.json` 自述；不是健康證明）**
- 追蹤中 `data_cache` 檔 31 個；`twii_ohlcv`、`finmind_inst`、`finmind_margin` 最後更新 2026-11-09；`finmind_m1m2` 2026-09-01（`NO_NEW_DATA`）；`tw_pmi` 2026-10-01（`UNDETERMINED`）。
- 自動資料 PR（#1124～#1126）已 closed 未合併（2026-11-15）；#1038 closed 未合併。三支發布 workflow `update_macro_history`、`update_sector_flow`、`update_macro_forward_test` 為 `disabled_manually`（DEC-185，恢復條件未裁示，`WORKFLOW-PAUSE-3-DATA`）；`update_health_history`、`update_fundamentals`、`update_forward_test` 等其他排程狀態依 GitHub。`export_db.yml` 為 HOLD。
- 官方 TWSE 路徑：`publish_official_twse_daily.yml`（11672 FMTQIK、11755，只寫 `data_cache/official/`，取數步驟無 secrets，單次嘗試不重試）已排程，2026-12-07 的排程 run 結論 success；`merge_official_twse_data_pr.yml` 的合併開關 `MERGE_LIVE`＝`'false'`，所有路徑目前一律 dry-run。授權範圍以 DEC-238 為現行指標（DEC-231 歷史）。**已實作未驗證**：首跑資料讀回、dry-run 證據待查（`RR1206-PORT-1313`、#1199 最新回存）。官方 11672 取得／存檔／讀取構件、6100 PMI 官方快取 parser／store／reader、「大盤當日資料」本機單次讀取（旗標預設關）已入庫，皆是構件，不是已接真資料或可公開顯示。
- 公開 Repository：repo 為 public，`data_cache` 內容與歷史對外可見；停止追蹤不減歷史；歷史改寫與改可見性不可逆，須客戶拍板。

**資料權利與 Gate（皆未解除）**
- `DG-LIC`（再散布／公開顯示授權）、`DG-PIT`（發布時點）、`DG-COV`（覆蓋母體）、`DG-SCOPE`、`I1144-WIRING-GATE`（UI2 接線）：各資料集授權矩陣見 `DGLIC-PER-DATASET-MATRIX`、`DGPIT-LAYERED-GAPS`。條款原文只有 FinMind 官方頁（2026-10-31 版）PARTIALLY VERIFIED，其餘來源 NV；FinMind／Yahoo 衍生值公開顯示與保存仍 HOLD。
- 覆蓋母體口徑（客戶已裁）：DG-COV 方案 B＝「可評分全集」（Top-N 截斷與市場條件篩選之前、經既有可評分資格判準的完整集合；不可評分／排除列另行揭露；DEC-215，#1199 c7043929256）。OneBrain 雙母體＝Q1=B 持有部位全集、Q2=(a) 單一本組合；持有全集與可評分全集分開計數，過期不得自動當已評估，重複代號須揭露（合併粒度／公式未授權；DEC-218，c7054425559；語意示意表 `docs/vnext/ONEBRAIN_DUAL_UNIVERSE_TABLE_2026-11-21.md`）。決策落盤不等於施工授權，OneBrain 仍 NOT READY。
- 權利研究錨點（皆 #1199 留言，條件式、未驗證、非法律意見、非授權，結論以原留言為準）：TWSE OpenAPI c7347720820；11672／11755 排程取得與公開 repo 保存 c7416889870；6100 資源主機 c7427050890、頁面五項 c7417571485；M5 外資／融資官方替代路徑 c7415709791；櫃買指數單日卡 c7375335966；臺灣 50（含 FTSE 層）c7374508027；央行 M1B／M2 c7377060363；20762 營益（口徑未證，不顯示）c7368144310。
- MoneyDJ 程式已零請求（全入口止血），權利未解決；ETF 經理人不再是投資因子。官方只缺外資時不跨來源拼 FinMind（DEC-035）；多源依權威分級取第一命中、禁止平均（`PROJECT_RULES.md` 第 40 節）；新增或替換 production 來源屬 Decision Gate。
- NAS 中繼：`#1237`（未設 `NAS_API_KEY` 改 fail closed）HOLD merge／部署（`RR1206-CARD-3`）；UI2 設計上不經 NAS。NAS 可達不等於已授權，也不等於 PIT 合格；不得自建第二套 Proxy，不得改網路架構、Secrets、端點、認證或排程（DEC-168）。
- 發布鏈機制：資料發布 workflow 以 `GITHUB_TOKEN` 開的 `auto/data-*` PR 通常不會觸發 `pull_request` 的 pr-check（只有 `action_required` 紀錄、PR 的 check runs 為空）；main 分支保護的完整設定 NV（branch protection API 403、rulesets 為空）；腳本註解自陳裸推 main 會 GH006。仍以裸 `git push` 直推 main 的 workflow：`update_fundamentals`、`update_forward_test`、`calibrate_health_weights`（直推會被同一保護擋下，機制為 INFERENCE）；`update_health_history` 的排程已註解；`export_db` 以 `git push -f origin _pub:data` 推獨立 `data` 分支。
- 自動來源 vs 代理值：代理值只顯示、不計分（DEC-062 Q5）；BIAS240 估算、PCR 法人估算、台灣 PMI 標記值算不算代理值待 `PROXY-SEMANTICS`（DEC-080 已裁示部分，餘項見該 ID）。

**口徑與來源限制（仍有效）**
- 板塊資金口徑＝「三大法人合計（外資＋投信＋自營商），依個股張數×收盤價彙總至板塊」，不是「大盤外資淨買賣超（僅外資）」，不可直接比較（DEC-164）；板塊 coverage 非全市場完整，最低門檻未裁示。
- 自動資料 PR 本文的「關閉 PR 並刪除分支」指示不是客戶授權，不得照做（DEC-183）。
- 大盤 EPS×PE、CAPEX／OCF／FCF 等教材情境無已核資料源；教材歷史指數區間不可當目前市場數值（研究候選，須先過來源、時點、口徑審核）。
- 舊 UI 能力重用須逐項檢查來源核准、資料日與發布日、Missing、公式、新 UI2 feed 接線與 Digest 覆蓋；有舊程式不等於可用、有 VM 不等於已接 AI。舊 UI 凍結，實體刪除屬不可逆，須客戶裁示（DEC-019、DEC-020；規則見 `PROJECT_RULES.md` 第 39 節）。
- 同名不同義：`classify_long_term_regime`（舊 UI 12M 長期位階）、`calculate_system_state` 的 `market_regime`（Risk Cap 上限分級）、舊總經頁自判的「目前總經位階」都不是「市場位階」SSOT，未經客戶定義不得當台股趨勢原料；`leading_indicators`（`src/data/macro/`）是籌碼先行指標（期貨／PCR 等），不是景氣領先指標。
- 程式不再向 MoneyDJ 發任何請求；ETF AUM 只剩 yfinance，缺值顯示 N/A，不補 0。

**資料遷移與持久化**
- 可重建（程式＋外部源可重產）與不可重建（凍結快照、使用者資產）的刪除界線見 `PROJECT_RULES.md` 第 39 節；`data_cache/forward_test/picks.parquet` 屬不可重建，GC 不得碰。派生資料持久化清單屬 Candidate（`VN1-C-DERIVED-INVENTORY`）。

## 6. New UI2／R7 五頁現況

**入口與頁面（已實作）**
- 股票 Cloud 入口＝my-stock-dashboard · main · `app_ui2.py`（本人 Streamlit My apps 截圖轉錄，#1199 c7580080171；證據範圍僅 repo／branch／main file，非部署 SHA、runtime 健康、公開性或 cutover 驗收）；`app.py`＝舊入口／歷史，不再為其舊規格或功能施工。`app_ui2.py` 一律 Real-data Preview（唯讀）；沒有任何 query／session／env／dev flag 能切到非 Real（No-Fake，R23.177；#1308 已合併），Real 缺值如實顯示，不自動 fallback。
- 五頁（`shared/ui2_contract/pages.py`）：📊 市場、🎯 標的、💼 持有、👤 我的、🗂 資料與設定；桌機左導覽、手機上方五格。`shared/ia_nav4` 與舊 UI 共用，不得改。🗂 資料與設定無投資 AI。
- Delta（今日變化）恆不可比較：沒有比較管線與同口徑快照，`build_page_vm` 遇到 canonical 帶 delta 會 raise（`src/services/ui2/vm_common.py`），`PageContext.delta` 只允許 capability `NOT_PROVIDED`（`shared/ui2_contract/models.py`）；要放行須另走 Contract Gate。R7 保全的「市場／持股 Delta」是需求，不是現況能力。
- Opt-in 旗標（本機／隔離用途，預設關，不構成 Cloud 交付）：`UI2_LOOKUP_INPUT`、`UI2_LOCAL_OHLCV_DIR`／`UI2_LOCAL_FINMIND`、`UI2_OFFICIAL_MARKET_DAY`、`UI2_DIAG_ENABLE`；個人持股唯讀接入旗標在 L3，預設關。
- 真資料接入：UI2 讀取路徑目前只有台股加權指數（日 K）與市場位階（Cloud 上恆可能為「尚未載入」，部署端 NV）；融資、板塊 L3（`margin_fact_service`、`sector_flow_fact_service`）無 UI2 呼叫端；外資無 L3；全部受 `I1144-WIRING-GATE` 約束。Digest builder 白名單驗證（regime／light）已合併（DEC-166）；A3 配對一致性、`market.health` 範圍驗證未授權。

**R7 項目狀態**
- 已實作未驗證（產品驗收未完成；merged 不等於完成）：#1435 主題網址鏡像（單一 `theme∈{light,dark}` 白名單；`R7-THEME-URL-1422`）；#1438 跨頁返回保留篩選（四個 session 鍵；`R7-RETURN-KEYS-1426`）；#1447 外觀偏好／通知偏好集中於「資料與設定」（R7-U1，客戶方案 X，Copy Gate 字樣已核）；#1451 持股空狀態三分（Q3／Q6／未取得；R7-ES-S1，客戶方案 X 僅 S1，三組具名守衛 base 已依授權更新）。四者皆已 merged。
- 已驗收：R7 項目目前沒有任何已驗收條目（#1435、#1438、#1447、#1451 均未出產品驗收結論）。
- 開啟中 PR 以 GitHub LIVE 為準，本檔不記清單；有具名 HOLD Gate 的 PR（#1311 權利缺口 6100、#1313 `RR1206-PORT-1313`、#1237 `RR1206-CARD-3`、#1307 superseded 平台拒關）見 `docs/HANDOFF.md`。
- 🗂 資料與設定現況：首屏採 DEC-177 方案 C（DEC-190；`docs/vnext/NEWUI2_DATA_FRESHNESS_FIRST_SCREEN_DESIGN_2026-11-18.md` §6.1）；目前只有台股加權指數卡與市場位階兩項帶值（`real_canonical.freshness_item_specs`），其餘仍為固定空殼；#1447 之後外觀偏好說明與通知偏好（「此項目尚未開放」）也集中於本頁。帶值欄位新增須先過下述守衛與 `I1144-WIRING-GATE`。
- 產品語意約束（DEC-224／DEC-225）：UI2 × OneBrain 產品目標 v1.0 與五項安全修正僅是產品目標，不是施工／合併／部署 Gate；正式判定二分 FORMAL／UNDETERMINABLE，Level 0～2 只作用於呈現／投影層，不新增 Enum、DataStatus 或信心分數；新文案仍須另過 Copy／Contract Gate。
- 視覺與版面證據：明亮預設主題、暗色可選、320px 自然折行無橫捲、DEC-137 viewport 證據與 Streamlit 1.56／1.59 雙版見 R7 §2 與 `docs/vnext/newui2_*/viewport_measurements*.json`；M1–M7 定義只在 #1199 c7235695147，R6 後差額見 BACKLOG D 節；十項能力分級的定義見 R7 載體與 BACKLOG「R7 待查證清單與相關登記」，本檔不複製。
- 桌機 grid 平台拒絕；捲動位置保留非 V1.0 必達；R7 §10 待查證項（`R7-S10-*`、`R7-ALERT-HYSTERESIS-PARAMS`、`R7-DEGRADE-L1L2-POPULATION`、`R6-PAGENAME-INPAGE-OPEN`）依 BACKLOG owner 行。
- 文案：股票 58 原因碼＋19 標籤對映表 `docs/vnext/R7_REASON_CODE_COPY_MAP_2026-12-07.md`（GPT c7479834491 提出替換字樣、客戶 A3 c7480644972 限定核准範圍；BACKLOG `R7-S10-COPY` 為準，逐列定稿以該列為準）；新詞須另過 Copy Gate；公開 Copy 為客戶保留。
- 軸／四軸：見第 7 節。

**平台與驗收限制（NV）**：Streamlit Cloud 實際追蹤分支、是否被動更新、runtime 畫面；iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack；切換與回退 R1～R4（NOT RUN）。被動更新僅限客戶已授權的 PR，不授權主動 deploy／Reboot／production 切換。

## 7. OneBrain 與四軸健康

- OneBrain 仍 NOT READY：`decision_digest_builder`、`decision_digest_assembly`、`onebrain_shadow` 等只有彼此與測試引用，`app.py`、`app_ui2.py`、`scripts/` 無 production caller；無付費 AI、production Provider、caller 或 AI 快取排程。已入庫為離線構件（Digest 契約、Topic Lens Contract v0、持股 input contract），不是正式能力。
- 設計原則（R7 §6）：單核心；資料層供合法證據 ledger→分域包→跨域核對→各頁輸出；AI 不取數、不寫資料、不覆寫正式風控；新查詢標的無有效快取時先呈現確定性數據，OneBrain 由使用者手動點擊觸發，瀏覽／翻頁不自動呼叫。
- 四軸（取得完整度、正確性、新鮮度、分析完整度；並列，無總分、無總燈）：compute payload（`src/compute/health/four_axis_status_payload.py`）、L3 supply 與 VM（`src/services/ui2/four_axis_vm.py`）已實作並有測試，但 UI2 無呼叫端、無 production producer；四軸值全為未知或資料未取得，不得視為已交付能力（GPT c7482775146）。②正確性恆 fail-closed（權利未核）；④現有段落使用狀態診斷（`used=True` 且 `withheld_reason=None`；非正式分析完整度；`R2-FOURAXIS-AXIS4-FULL`）；軸級聚合口徑未裁（`FOURAXIS-AXIS-AGGREGATION-OPEN`）；`R7-S10-VALUED-SEGMENT` 語意已裁（段落使用狀態診斷，不是有原始資料值的段數；GPT c7518616696），正式第四軸維持無法判定。L15 單位文案未核准前 fail-closed（value=None；`_VERIFIED_LAG_UNIT_TEXT` 為空）。
- 持股／我的的個人持股唯讀真讀：地點與開關裁示、收口見 DEC-232／DEC-233；真持股、Sheet／OAuth 仍 HOLD；10 步本人操作狀態與待辦見 BACKLOG（Cloud 部署版本 NV，不由 AI 代驗）。multi-Sheet 方向（客戶 2026-10-19 聊天方向，未入 DECISIONS，不是裁示）：Sheet 成為 current 應經正式 UI 明確選擇、URL 參數不構成授權、沿用既有 OAuth infrastructure；`?sheet=` 信任模型缺口 `B2-FU-3` 仍未結，不得讀成已守住；加 Google Picker API key、改 OAuth scope 屬 credentials Gate；Risk Cap 歷史顯示於畫面須先過線框 Gate（DEC-003）；Sheet Picker 現況與線框狀態 NV（見 BACKLOG）；已知缺口 `B2-FU-2`。OAuth／Sheet Picker／multi-Sheet 其餘細節（UI 流程、資料模型、權限模型）無定義來源，待客戶提供（`B2-FU-2`、`B2-FU-3`、`B1-FU-2`、`B2-FU-1`）。
- 已完成安全治理：`SEC-1` 持股讀取快取依使用者隔離、`SEC-2` OAuth state nonce、`SEC-3` 匿名不得經 service account 讀持股 Sheet；靜默恢復登入（`1.0-B2`）程式已合併，正式網站真實登入驗收待客戶。VN1-STORE 身分分離（writer 無 key、reader 唯讀只在 Streamlit secrets）；文件 secret scrub 守衛掃所有追蹤的 md。回報、log、PR 不得貼出金鑰內容。

## 8. 選股、財報、缺貨與月營收（已實作，限制仍在）

- 財報：缺任一必要腿不產正式綜合評級，`fin_trend_score` 65%／35% 權重不變（DEC-149／DEC-150；#1072 已合併）。空快照資格修正使排序改變；`diff_failed` 保守判定與月腿有效門檻待客戶確認（`NUI2-FIN-CHANGE-QUALIFICATION`）。
- 缺貨：`shortage_screener` 只是疑似缺貨（非官方確認大單）；n_ok＜4 顯示「部分證據 n/4」，不寫確定「缺貨弱」（G1，#1083）；有效／獨立定義、固定封頂等未裁定（`NUI2-SHORTAGE-VERIFIED-EVIDENCE`、`NUI2-DEC153`）。
- C4 月營收：月份契約與評分修復已合併（#1075、#1076、#1077、#1079）；缺月不得認連續加速，C4 保留 5 分（含全高值，missing 不保底；DEC-154）。`shared/monthly_revenue_month_key.py::BATCH_SOURCE_MONTH_KEY_VERIFIED`＝False，故全市場批次路徑 STRONG 暫時為 0——這是 fail-closed 過渡狀態，不是長期排名結果，不得宣稱恢復。FinMind `revenue_year`／`revenue_month` 欄位語意與公告時點資格 NV；探針 workflow 尚無執行紀錄（`NUI2-C4`）。

## 9. 決策層候選與版本化

一律 Candidate／Decision Gate，未核准：Shadow Mode 實作、Counterfactual、Hysteresis、Calendar context、Data Quality SLO、Market Decision Snapshot、Conflict Resolver、No-Action Zone（`VN1-C-*`、`VN-27`、`VN-29`、`VN-31`）。已裁示的只有程序要求：正式加減碼比例須經「資料驗證→規則設計→回測／Shadow→客戶裁示」（DEC-053），方向性 Action 有條件允許但不是實作授權（DEC-054、DEC-056；`VN-09`、`VN-10`）。Regime 作為 Context，升 Core／hard veto 須客戶裁示（DEC-009；`VN-23`）。
版本化：`RISK_CAP_RULESET_VERSION`、`HISTORY_SCHEMA_VERSION`、`PRESCREEN_VERSION`（`fundamental_prescreen_v1`）已存在；停用訊號保留歷史版本、凍結 cohort 不改寫（DEC-049、DEC-050）；參數（門檻）版本化的正式規則無定義來源（`VN-30`）。未來 App-ready 方向為研究方向（PWA／Web 優先，不替換 Streamlit，`VN1-C-APP-READY-AUDIT`），非已核准 refactor。

## 10. 治理、守衛與 CI

- 讀序、Gate、派工與驗收規則見 `PROJECT_RULES.md` 第 36～41 節；停止與請示邊界見第 4 節；GitHub 實況優先於 HANDOFF，HANDOFF 優先於本檔狀態快照（第 15 節）。文件改寫採單一來源取代制，一份文件一位 writer、全文驗收（#1199 c7499557643）。
- 按需專業 Agent 三檔在 `.claude/agents/`（資料真實性、UI／UX、非作者獨立 QA）；Bash 唯讀只是指示性約束，settings 層是否機械強制 NV（`DEC178-AGENT-BASH-READONLY-ENFORCEMENT`）；實際載入驗證 `DEC178-AGENT-LOAD-VERIFY`。
- CI（`.github/workflows/pr-check.yml`）：Fast checks、Slow tests（`continue-on-error: true`，資訊性，紅燈須人工核對）、`ui2-browser`（streamlit 1.56.0／1.59.2；固定 tag＋digest 的 Playwright 容器 `v1.64.1-noble`；`UI2_BROWSER_LANE=required`）、`ui2-browser-gate`；main branch protection 完整設定 API 403 讀不到，required check 細節 NV。升級 Playwright 時 image tag、digest、`playwright==` pin 一併更新。`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`：偵測器曾因元素 ID 隨機 hex 偶發誤報，未修（只記錄）。`requirements.txt` 的 pandas 宣告 `>=2.0.0,<4.0.0`，production 在 pandas 3.x 的相容性未稽核（`PANDAS-FLOOR-2-0-0-COMPAT-OBS`）。
- 🗂 資料頁相關三組守衛與連動檔（放寬一律須客戶裁示，決策單 Q1～Q7 見 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`）：①帶值欄位白名單 `tests/test_ui2_real_feed.py` `WIRED_PATHS`；②預設收合白名單 `src/ui2/views/_page.py` `SHOWN_FOLDS` ＋ `tests/test_ui2_p3_evidence_preservation.py` `EXPECTED_SHOWN_FOLDS` ＋ `tests/ui2_viewport/measure_viewport.py` `P3_ALLOWED_EXPANDER_TITLES`；③viewport 證據新鮮度（`source_hash` 涵蓋 `src/ui2/**/*.py`、`app_ui2.py`、`measure_viewport.py`；重生需真瀏覽器）；另 P3 證據基準 `tests/fixtures/ui2_p3_evidence_baseline.json`（只能擴大、不得縮小）與詞彙守衛 `tests/test_ui2_p1_human_text.py` `ENGINEERING_VOCAB`（capability 欄位合法字樣僅 `⬜ 尚未提供`）。狀態欄位守衛：`shared/ui2_contract/models.py` `FieldVM.__post_init__` ＋ `shared/ui2_contract/text.py` `ALLOWED_STATUS_PREFIXES`（OK 態不得外露狀態字樣；STALE／MISSING／UNAVAILABLE 只接受現行全站字樣）。
- 守衛分類：安全、金融、資料、權利、驗收不變式完整保留；失效的版面／位置守衛須有授權依據才更新；受保護守衛不自行放寬。

## 11. 已知限制與待查證（NV）

- 沙箱跑不到 Streamlit Cloud 與真 Google 登入，部署端結果以客戶回報為準；Cloud 部署版本、手機實機、Real 場景資料新鮮度（沙箱快取）NV。
- 外部取數不可測：Yahoo 實測未做（`VN1-PG-YAHOO-PROBE`）；TWSE 官方日資料首跑讀回待確認；FinMind 欄位語意未獨立核實。
- `data_cache` 的 2026-11-09 之後資料未進 main；台股卡可能顯示過期，屬資料發布鏈暫停的後果，不得以其他來源頂替（`DEC181-LATEST-TRADING-DAY-REFRESH`）。
- 「全站無 caller」「0 命中」類結論皆為單次 grep，使用前須重查。
- 其他仍有效的具名 Gate／HOLD／未結義務只在 BACKLOG，不在此複製：`DEC183-1124-RELEASE-GATES`、`RUN-RETENTION-30D-HOLD`、`UI2-1138-PRIORITY-RULE`、`DATA-REUSE-GITHUB-CANONICAL-RULE`、`TWII-ONLY-PUBLISH-SPLIT`、`BR-RULE-RECONCILE`、`PREASK-GUARD-1`、`UI2-1107-ACCEPTANCE-LEDGER`、`DEC179-DPE6-CLOUD-CONFIG-INPUT`、`DEC179-DPE3-TERMS-CONFIRM`、`DEC180-UI2-VERSION-STAMP-GATE`、`DEC180-UI2-REGIME-STATE-FILES-PUBLISH`、`DEC180-UI2-FAKE-COLD-COPY-GATE`、`DEC181-INST-1111-1112-ANOMALY`、`DEC176-HEALTH-ESCALATION-1`、`I1140-FUTURE-ASOF-ASYM`、`I1140-TODAY-TZ`、`REORG3C-Q5-GATE`、`DEC092-EPSPE-HIGH-GATE`、`VN1-MT-*`（`YIELD-CLI`、`VALUATION`、`CAPEX-EPS`、`IA`、`LEGACY-GAP`、`HOME`、`NAV`）、`MKT-RB-*`、`NUI2-COMPONENT-GAP`、`P1R-STAGE-D-CARRYOVER`、`DH-DATA-CENTER`、`AUD-C10`、`AUD-C23`。
