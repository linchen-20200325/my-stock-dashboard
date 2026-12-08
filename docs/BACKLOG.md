# Backlog ＆ Decision Register

> 本檔只寫**未結義務與任務**（每項只有一個條目）與**已完成事項的驗收索引**；客戶裁示原文只在 `docs/DECISIONS.md`，現行接手點只在 `docs/HANDOFF.md`，仍有效的耐久知識只在 `docs/PROJECT_STATE.md`，規則本文只在 `PROJECT_RULES.md`。登記不構成動工授權（`PROJECT_RULES.md` 第 39 節）。狀態詞沿用 `PROJECT_RULES.md` 36.6／36.7：OPEN（未結）、HOLD（具名保留）、GATE（待客戶或 Gate 裁示）；`NV`＝無法驗證，不得當已完成。歷史過程在 Git 與 `docs/DECISIONS.md`。


## 0. 怎麼讀、怎麼改

1. 完成時，該條改為「已完成事項驗收索引」一行（PR 號、merge sha、main CI run 或 DEC 號）；歷史過程不寫在本檔。
2. 新客戶裁示先登記於 `docs/DECISIONS.md`，再在受影響條目引用 DEC 號；本檔不另建 Decision Register。
3. `docs/HANDOFF.md` 只寫「見 `docs/BACKLOG.md` <ID>」，不在 HANDOFF 重複維護細項。
4. 新增條目須標 P0／P1／P2（定義與排程規則依 `PROJECT_RULES.md` 第 23 節 Scope Inflation Guard；P2 只能登記、不得自動插隊）；既有條目不回溯重標。
5. 新增條目須在來源欄寫規格／需求 ID（DEC-NNN、BACKLOG ID 或規格文件名），並註明 Producer／Consumer（可寫「無」）；對應 `.github/PULL_REQUEST_TEMPLATE.md`「需求 ID／核准／Gate／Impact」小節與 `PROJECT_RULES.md` 第 7 節（DoR）。本規則不解除任何 Gate、不授權任何施工。
6. 不寫「共 N 處」「全部查過」這類會漂移的窮舉宣稱；必要的量測值附量測日。

未結條目共 702 項（OPEN 591／HOLD 37／GATE 74）。


## 1. 資料真實性、來源權利與 PIT

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C17** | OPEN | mops_bulk_fetcher::_find_col 以子字串比對，「本期淨利（淨損）」先命中「繼續營業單位本期淨利」，NI 與 EPS 正負號相反 138 列／86 檔；修精確比對後須重抓季快照（排程）。owner：總管；出處 AUD-C4 語意組 A，1 組驗證。 |
| **AUD-C13** | OPEN | 帳本後續小項：09-23 疑似過期重複列、平日國定假日異常 K 棒只擋週末、max_score 全 null、twii_ohlcv.parquet 缺 09-22 且史含 09-20 週日假 K；動凍結檔須客戶裁示（不可逆）。owner：總管（非凍結）／客戶（凍結檔）。 |
| **AUD-L4** | OPEN | PE 河流圖 Q4 +60 天 lookahead（僅圖，PIT 修正）；先判新舊 UI call path（舊 UI 凍結）。owner：總管。 |
| **AUD-L6** | OPEN | HEALTH_WEIGHT 0.6／0.4 證據基礎過期（壞資料＋look-ahead＋腿停用）；改權重屬模型變更須客戶裁示。owner：客戶。 |
| **AUD-L10** | OPEN | news 來源（T4）無可信度分級（待判，僅登記）。owner：總管。 |
| **AUD-L11** | OPEN | MOPS 重大訊息未抓取（新資料源，須客戶核准並過資料權利）。owner：客戶。 |
| **CV1-DR-08** | OPEN | 客戶2026-10-10 資料源接入規則允許同口徑免費新來源直接最小整合，與客戶2026-10-15 §25「新／替換資料來源一律停下裁示」寬嚴不同；暫行取嚴（PROJECT_RULES 第4節），研究／PoC 不受影響。owner：客戶；出處 DEC-008／DEC-009。 |
| **CV1-DR-09** | OPEN | 2026-10-02「資料層修錯授權限三類（失敗不快取／缺值不填0／擋非有限值）」與2026-10-10「Level 1 程式沒取到＝bug 可修」範圍關係未明示；擇時送題。owner：客戶；出處 DEC-038／DEC-008。 |
| **VN-01** | OPEN | Google OAuth 連接並建立／選擇 Google Sheet 的新使用者 onboarding；Gate G5/G6 依實作；須線框與資料權利核可；R7 V1.0 優先沿用既有 Sheets。owner：客戶。 |
| **SEC-1-FU** | OPEN | SEC-1 已知限制：撤銷 Google 授權後同一使用者自身讀取快取最多 TTL 15 分鐘內仍命中；clear_read_cache 一次清全體使用者快取；登出／撤銷時清該使用者快取屬行為變更，有指派或 bug 觸發才動。owner：總管。 |
| **UIA-FU-3** | OPEN | 取數監控殘留：_job_margin 吞例外、fetch_margin_balance pkl 快取命中記 ok、_MONITOR_REGISTRY 程序全域跨 session 共用；「哪些來源回空＝失敗」屬資料語意須客戶裁示（DEC-009），其餘為 bug，須客戶指派批次。owner：總管→客戶。 |
| **VN1-PG-FIRST** | GATE | 首次人工 production-write 因同日 dry-run 判 Fail-Stop（2026-10-22）從未執行，旗標 PRODUCTION_WRITE_APPROVED 已改回 False，System Risk Cap Sheet 無首筆正式紀錄；重開須先完成 VN1-PG-VIX-ASOF／VETO-TRACE／PIT-CONSISTENCY 並過客戶 Gate，不得自行翻旗標。owner：客戶；出處 DEC-066／DEC-070。 |
| **VN1-PG-L-STALE-COMMENTS** | OPEN | workflow／scripts／tests 內「四條 condition」「WIF 尚未改」「R5 隔離變因」等過期註解待與 WIF hardening 後現況同步（零行為變更註解批）；須客戶指派。owner：總管。 |
| **VN1-PG-VIX-ASOF** | GATE | VIX 未收盤／盤中暫定日線的正式 freshness／as-of 規則（Fail-Stop 原因1；語意已裁示 DEC-070，研究完成，未實作）；與 VN1-PG-L-TWII-DROPNA-LOG 互鎖，須與 PIT-CONSISTENCY 一起實作；重開旗標 Gate 前 MUST。owner：客戶指派實作。 |
| **VN1-PG-PIT-CONSISTENCY** | GATE | 跨日資料一致性正式規則（PIT；MA5@10-20 配期貨@10-21 客戶不接受）；不得以「所有輸入日期必須相同」簡化；語意已裁示 DEC-070，未實作；重開旗標 Gate 前 MUST。owner：客戶指派實作。 |
| **VN1-PG-CUTOFF-VERIFY** | OPEN | 以官方來源驗證盤後資料可得時刻（期交所三大法人期貨未平倉、FinMind 入庫、證交所收盤定案），再決定是否固化台北 16:00；目前只二手證據；未經客戶裁示不得把16:00寫成正式規則。owner：總管→客戶（DEC-070）。 |
| **VN1-PG-TWII-MISS-FREQ** | OPEN | 累積 Yahoo ^TWII 缺棒頻率與證據（DEC-070 Q2）；#913 已有 dropna 筆數 log 但無持久累積；達證據後送客戶決定是否研究證交所官方加權指數來源（新來源＝Decision Gate）。owner：總管→客戶。 |
| **VN1-PG-YAHOO-PROBE** | OPEN | Yahoo 行為未驗證（日線是否含 Cboe 盤前報價、前日 Close 是否等官方收盤、是否事後改值、history_metadata 可用性、^TWII 盤中是否含暫定 bar）；需能連 Yahoo 環境以 Actions log-only 探針驗證，未經指派不新增 workflow。owner：客戶觸發。 |
| **VN1-PG-L-PIT-GAPS** | OPEN | PIT 技術缺口：(a)^TWII 同次 refresh 三條抓取路徑最後一根可能不同 (b)先行指標抽取器往回找第一有效值致錯日 (c)runner 未設 TZ date.today()／Timestamp.now() 為 UTC (d)US_SESSION_CLOSE_UTC_HOUR 對 VIX 不保守 (e)文件 Yahoo EOD 時點只在夏令成立；(a)(b) 併 PIT-CONSISTENCY 實作批。owner：總管。 |
| **VN1-C-MD-V2-AUDIT** | OPEN | Market Direction v2 後續 Audit：GitHub 無此名稱定義，定義來源待客戶提供，不得推測；客戶確認範圍與指涉後才登記。owner：客戶。 |
| **VN1-C-CALENDAR** | OPEN | Calendar／settlement／holiday context（交易日曆、結算日、休市）：台股日曆已有（twse_holiday_fetcher／trading_days／trading_calendar_service，不含颱風臨時休市），無美股日曆，期貨結算日規則無定義來源；可併 VN1-PG-PIT-CONSISTENCY 研究。owner：客戶（Decision Gate）。 |
| **VN1-MT-VALUATION** | OPEN | 大盤 EPS×PE 情境估值矩陣（客戶研究框架）：大盤 EPS／PE／forward EPS 不存在，研究可用來源；新資料源＝Decision Gate，不得自估 EPS／PE。owner：客戶。 |
| **VN1-MT-CAPEX-EPS** | OPEN | VN1-MT-CAPEX-EPS：AI/CSP CAPEX→台灣企業獲利/EPS 傳導（含 capex 過高反面風險）屬研究候選，併 BP-RC-07/08 評估；不得給假精確分數；新資料源須客戶裁示。 |
| **DH-ADL-PROXY** | OPEN | DH-ADL-PROXY：市場廣度 ADL 仍為 ^TWII 推估代理且 end=today 落後 1 交易日、docstring 與燈名「漲跌家數比」不實；#910 已使代理值不計分（DEC-074/075）。真實家數來源屬研究候選（需客戶裁示）。 |
| **DH-SAHM** | GATE | DH-SAHM：Sahm 規則無來源、紅線一永不觸發（已揭露）；需研究替代來源，新資料源屬客戶 Decision Gate，未裁示不接入。 |
| **DH-DOC-VIX-CBOE** | OPEN | DH-DOC-VIX-CBOE：PROJECT_RULES.md §2.1 寫「VIX Yahoo 主、CBOE CDN 備」，VIX 燈路徑實無 CBOE 備援；待客戶指派文件同步批改正。 |
| **DH-FIN-HEALTH-CF** | OPEN | DH-FIN-HEALTH-CF：財報體檢現金流量表累計值未年化對年度門檻、盈餘含金量累計 OCF÷單季 NI、查無科目回 0、Q1 假惡化；須先拆單季（DEC-047）。部分缺值資格已由 DEC-149/150 處理，餘待指派。 |
| **DH-KLINE-ADJ** | OPEN | DH-KLINE-ADJ：個股 K 線／還原價——yfinance auto_adjust 無 Adj Close ⇒ FinMind 備援未還原且無旗標、無停牌偵測；待指派（DEC-026/§4.6）。 |
| **DH-INST-FILL0** | OPEN | DH-INST-FILL0：data_loader 三大法人／融資券／OHLC 缺值 fillna(0) 無 is_imputed（Missing≠0，DEC-026/038）；待指派。 |
| **DH-SBL** | GATE | DH-SBL：借券無來源（repo 0 來源）；研究替代來源，新來源屬客戶 Gate。 |
| **DH-357-DIV-FIELD** | OPEN | DH-357-DIV-FIELD：357 殖利率配息現金股利候選欄不含 FinMind 正式欄 CashEarningsDistribution，實讀到股票股利、上櫃純現金顯示「近5年沒配息」；待指派。 |
| **DH-REVENUE-ZERO** | OPEN | DH-REVENUE-ZERO：月營收缺貨因子記 0 分（missing 當 0、未分三態）；DEC-149/150/151 已核准方向，缺貨 Phase 3B #1069 已合併，餘四項證據資格 Gate／三態公告日來源待客戶裁示，不新增 ID。 |
| **DH-SCORE-NEUTRAL50** | OPEN | DH-SCORE-NEUTRAL50：scoring 例外回中性 50（missing 當 neutral）；財報缺值資格已修（#1068、#1072 合併），待客戶確認 diff_failed 保守判定與月腿門檻 TREND_MIN_REVENUE_MONTHS=1。 |
| **DH-REFRESH-HEALTH-NAN** | OPEN | DH-REFRESH-HEALTH-NAN：warroom_apply 以 health_score is None 判 health_missing，與 get_macro_state 有限數口徑不同，健康分 NaN 時更新報告說明不一致；待指派。 |
| **UIM-REMOVAL-GATE** | GATE | UIM-REMOVAL-GATE：舊 UI／Legacy New UI 刪除 Decision Gate；盤點、對映、實作、覆蓋驗證、regression、客戶批准未全滿足前不得實體刪除；舊 UI 凍結殘留缺陷（代理值標示、None 畫 0、stale 塗紅等）隨此處置。 |
| **BL-L673** | GATE | NSR 新資料來源研究候選（US2Y、殖利率利差、TIPS、TDCC 集保、ETF 配息成分）：僅研究來源、單位、延遲、PIT 後附推薦送客戶；新外部來源屬 Decision Gate，研究結論不得直接接入 production。 |
| **RC-VISIBILITY** | GATE | RC-VISIBILITY：#910 後健康分恆 None 使 Risk Cap 主卡看不到；是否／如何恢復顯示（含「沿用 N 天前 Risk Cap」「最舊有效資料日」揭露，DEC-080 第5點）待 PIT／C2 後送 UI Decision Gate（附線框＋推薦），目前不恢復。 |
| **DH-AUDIT-EXPORT-CACHE-DOC** | OPEN | DH-AUDIT-EXPORT-CACHE-DOC：DH-LAMP-STALE／稽核檔稱「PMI／出口 90 天 stale cache」，實際出口無 stale cache（_macro_cache_load 僅 fetch_tw_pmi）；下次動該文件時改正。 |
| **DH-LI-OI-COERCE** | OPEN | DH-LI-OI-COERCE：build_leading_fast 外資期貨／TXO PCR 段 int(to_numeric(...) or 0) 遇 NaN 拋 ValueError、float(... or 0) 傳 NaN；應缺值 None／fail loud 並確認 Required Core；待指派，不屬 C1。 |
| **DH-ADL-OPEN-NAN** | OPEN | DH-ADL-OPEN-NAN：fetch_adl 開盤價 NaN 時漲跌幅記 0.0、上漲家數估 900（中性值頂替，違 DEC-026/040 Missing≠neutral）；隨 DH-ADL-PROXY 或 C1′ 批修。 |
| **DH-RS-PREP-DROPNA** | OPEN | DH-RS-PREP-DROPNA：_prep_close 的 dropna 不記錄清理筆數（違 §3.3），個股與 ^TWII 共用；加 log 需避免刷屏，隨動該檔處理。 |
| **DH-PMI-ISPROXY-INVERTED** | OPEN | DH-PMI-ISPROXY-INVERTED：台灣 PMI is_proxy 語意倒置且無讀者；DEC-080 第4點要求正式來源改為正確 provenance；C2a-1 已用來源標籤表記錄，is_proxy 翻轉另案、不得與改計分同 PR。 |
| **DH-PMI-STALECACHE-UNDISCLOSED** | OPEN | DH-PMI-STALECACHE-UNDISCLOSED：台灣 PMI 8 源全敗用 90 天 stale-cache 仍判 FRESH、可滿足 Required Core，stale 字樣不進快照／UI（違 §2.4 禁止靜默返回）；併 C2b 處理 carried_forward 揭露。 |
| **DH-INTRADAY-BAR-VIX-BIAS-MA5** | OPEN | DH-INTRADAY-BAR-VIX-BIAS-MA5：盤中未收盤 K 棒排除（drop_in_progress_bar）只用在領先市場，VIX／BIAS240／MA5 未排除（與 DEC-066 Fail-Stop 同根，PIT）；併 C2 處理。 |
| **DH-LEDGER-RC-FIELDS** | OPEN | DH-LEDGER-RC-FIELDS：macro_forward_test ledger 只驗交通燈不含 Risk Cap；若要驗 Risk Cap 缺 VIX 日期、PMI 資料月與來源、BIAS240 估算旗標、PCR 逐日來源、MA5 日期；待指派。 |
| **DEC092-RS2-CANDIDATES** | HOLD | DEC092-RS2-CANDIDATES：RS-2 後續研究（歷史深度與營收／EPS／資本支出／景氣／估值新來源候選）待客戶同意才開，未同意不自動開工。 |
| **DEC092-TREND-DEF-HIGH-GATE** | GATE | DEC092-TREND-DEF-HIGH-GATE：台股趨勢／國際趨勢正式定義（判斷資料、時間尺度、公式、missing 語意、驗證回測、AI 可用範圍）須 High Gate；定義前顯示「⬜ 尚未定義」。 |
| **DEC092-EPSPE-HIGH-GATE** | GATE | DEC092-EPSPE-HIGH-GATE：大盤 EPS×PE 合理區間維持 Research Framework，EPS 來源／PE 情境／公式／更新頻率須 High Gate 核准，示意值不得當 production。 |
| **AB1B-EXPOSE-AS-OF-AND-WRAPPER** | OPEN | AB1B-EXPOSE-AS-OF-AND-WRAPPER：既有服務不回傳 as_of／fetched_at，Builder 要求呼叫端傳 SourceStamp、無 stamp 即 MISSING；加法式向服務暴露 as_of（PIT／freshness）待排程。 |
| **AB1-ACTION-TEXT-AI-WORDING** | OPEN | AB1-ACTION-TEXT-AI-WORDING：builder 逐字攜帶規則層「建議動作」，其中含「AI」字樣與 AB-0「AI 不得成為資料來源／規則」是否衝突未判；AB-4 前須判斷。 |
| **AB4R-CACHE-CLEAR** | OPEN | AB4R-CACHE-CLEAR：全域 clear_read_cache() 未涵蓋 read_worksheet_values 快取（含 worksheet_missing 狀態），現靠 B5 失效世代；改既有函式屬行為變更，待評估。 |
| **SHEET-GLOBAL-CLEARS** | OPEN | SHEET-GLOBAL-CLEARS：刻意保留的全域快取清除（側欄強制刷新、etf_tab_dividend_station、存檔後清）影響所有使用者；待評估 per-user 失效替代，不得用全域 clear 假裝完成。 |
| **ME-READ-BACKOFF** | OPEN | ME-READ-BACKOFF：我的頁讀 Sheet 失敗無退避，每次 rerun 最多 3 次 Google 讀取，429／網路失敗不進快取（違 §1 失敗退避不轟炸）；待補退避。 |
| **XV-X1** | OPEN | XV-X1：P-STK 快取鍵含 days，同檔個股不同位置不同鍵致盤中兩個現價（MED，內部技術 Gate §8＋獨立 QA）。 |
| **XV-M3** | OPEN | XV-M3：「❌ 查無資料」當確定性負結果快取 1h，FinMind 402 空表與真空無法區分（失敗不入快取，§1）（MED）。 |
| **XV-M4** | OPEN | XV-M4：法人 fillna(0) 無旗標，計入20日合計／正買超天數（Missing≠0，DEC-026）（MED）。 |
| **FUND-REPO-XVIEW-AUDIT** | OPEN | FUND-REPO-XVIEW-AUDIT：姊妹 repo my-Fund-dashboard 的跨頁資料一致性稽核（單一基金 NAV／日期／幣別／級別／來源）本 repo 不涵蓋；交姊妹 repo 主管處理。 |
| **XV-ASOF-HOLIDAY** | OPEN | XV-ASOF-HOLIDAY：price_asof_label.assess_price_freshness 只扣週末不扣國定假日，長假後誤判 stale（PIT／freshness）；P2 待指派。 |
| **XV-ASOF-TTL-2ND-SSOT** | OPEN | XV-ASOF-TTL-2ND-SSOT：「快取約60分鐘」引用 shared/ttls.TTL_1HOUR，與 L1 decorator ttl 為雙來源；P2 低優先。 |
| **P5-Q-INSUFFICIENT-VALUED** | OPEN | NV：insufficient（交易日不足）但 x_yi 有值的產業列是否視為缺值（排最後、⬜）；現行依 x_yi 照排。待客戶日後裁示（DEC-121）；D1 推論已取代待複驗（#1199）。 |
| **FUI-FORWARD-EPS-SOURCE-GATE** | GATE | Forward EPS 資料源不存在，Forward／Scenario 不可呈現；接資料源屬新資料源 Decision Gate（DEC-009／DEC-092 Q5），未送題。 |
| **FUI-TERMINOLOGY** | OPEN | 術語統一表（Regime／Risk Cap／Missing／Freshness／System Action／OneBrain／Strategy／Valuation）落常數並驗收；P2。 |
| **FUI-RC-NUMERIC-GATE** | GATE | Risk Cap 數值啟用／曝險分母／現金與總資產正式來源 Decision Gate（客戶 Q1-6，含兩頁區間顯示是否統一）；裁示前禁發明分母／現金／總資產，Exposure vs Cap 一律 ⬜ 無法判定。未送題。 |
| **NUI2-VF-HARNESS** | OPEN | NV：UI2 專用 Visual Fidelity harness＋measure（四頁含我的、cold／partial／stale／failed 夾具、1440×900／390×844）；R7 改五頁，範圍需對齊。 |
| **NUI2-LINE-UI-ACTION-CONVERGENCE** | OPEN | LINE 與 UI 改讀同一 canonical action source：登記 10%／20% 警語第二套動作權威、LINE 與 App 位階來源不一致、推播 Risk Cap blocked 不得輸出無限制 Add；收編或退場＝新動作語意須客戶 Gate；現禁改 LINE production；依 Aggregator M-A6。 |
| **NUI2-ACC-MISSING-STALE-FAILURE** | OPEN | 缺漏／過期／失敗驗收：四態、冷啟動、部分失敗；對齊 R7 §4 五級降級。 |
| **NUI2-TARGET-FAKE-ACTION-TEXT-REAUDIT** | OPEN | NV：標的頁「是否需要行動」現為中性文字，真 feed 前須再審來源，不得由 VM 自創；#1308 已改入口 Real，現況待查。 |
| **NUI2-NAV-INITIAL-FOCUS-RING** | OPEN | NV：導覽當前頁載入即帶白色外框，來源未查清（Streamlit 樣式或本 CSS）；外觀問題。P3。 |
| **MKT-RB-EPS-SOURCE** | GATE | 大盤 EPS／forward EPS 資料來源未核准（repo 無此源）；客戶指定前不研究落地，不得自估。DEC-125／DEC-009 新資料源 Gate。 |
| **MKT-RB-BREADTH** | HOLD | 「市場廣度」現有 adl／jingqi 燈，真實漲跌家數為新資料源研究，是否納入趨勢未定。P3。 |
| **MKT-RB-MARGIN** | HOLD | 「融資」作趨勢維度：現有燈門檻失準＋單位混用資料疑義；是否入趨勢未定。P3。 |
| **MKT-RB-YCURVE** | HOLD | 殖利率曲線維度：2Y／利差系列不存在；新資料源 Gate（NSR-US2Y）。P3。 |
| **MKT-RB-REALYIELD** | HOLD | Real Yield 維度：資料源不存在；新資料源 Gate（NSR-TIPS）。P3。 |
| **MKT-RB-CREDIT** | HOLD | Credit Spread 維度：HY OAS 只在 L2 risk_radar（V-RADAR-1），不得擴為趨勢來源；有任務碰到時併處理。P3。 |
| **MKT-RB-NAMING-LEGACY-DIR** | OPEN | fin_snapshot_io 保留舊快取目錄 data_cache/mj_snapshots；涉資料目錄，先判可重建性，不動資料。P3。 |
| **NUI2-CONCLUSION-REAL-FEED** | OPEN | NV：今日結論為 FAKE 示意句，真結論句來源（Legacy page_market regime_clause 一族）須走 real-data canonical mapping；DEC-081 Q2-1 只有句型規則（各判斷並列、缺值明寫、禁「但／因此」）。依賴 REAL-FEED／Aggregator。 |
| **NUI2-TARGET-W4-RED-ON-UNAVAILABLE** | OPEN | NV：W-4 與 Freeze §4.1 在「市場來源 Unavailable」交會；QA 修正已改 context 行一律 Neutral＋文字承載，單組讀法待覆核。P3。 |
| **NUI2-Q21-RISKCAP-MISSING-WORDING** | OPEN | DEC-081 Q2-1「缺值必須明寫」在今日結論是否涵蓋 Risk Cap（目前結論句未複述）；真 feed 批確認，不得把 Risk Cap 缺值省略成中性。P2。 |
| **NUI2-REALFEED-ISSTALE-NONE-RULE** | OPEN | NV：TWII is_stale=None 判 Stale「⚠ 可能已過期」（新鮮度未知不當 OK）；AI 總管內部判準待覆核，客戶或獨立 QA 可推翻。P2。#1273 已沿用 TEXT_STALE_UNKNOWN。 |
| **NUI2-TWII-CORRUPT-AS-MISSING** | OPEN | NV：L1 load_parquet_safe／load_twii_close 讀壞檔回 None，UI2 顯示 Missing「資料未取得」（灰），實為 error 應為紅色 Unavailable；屬 Fail Loud，須上游修 L1／L3 且需 Gate。P2。 |
| **NUI2-REALFEED-FINGERPRINT-SCOPE** | OPEN | A3 no-write 檔案指紋僅涵蓋 repo 工作樹與狀態檔，未涵蓋 ~/.streamlit、/tmp、streamlit 快取；需要時改 sys.addaudithook 全域監看。P3。 |
| **NUI2-LEGACY-DATA-QUALIFICATION** | OPEN | 舊資料欄位資格：逐欄列 producer→canonical→計算→UI2 feed→Digest coverage 的來源、日期/PIT、單位、缺值、算法資格、runtime 與負測；未 live probe 不稱可用。owner ChatGPT 研究→Claude 經 Gate。DEC-143／R7§10。 |
| **NUI2-SHORTAGE-VERIFIED-EVIDENCE** | OPEN | 缺貨有效證據資格：G1 診斷已併 #1083；待客戶 Gate：G2/G3 與 n_ok=1~3 是否進正式百分位、獨立性定義、新鮮度閘、cl_na 區分、研究清單選項、畫面揭露分母與線框、get_ranked_picks 追溯欄。DEC-149/150/153/154、RR1206-CARD-4。 |
| **NUI2-FIN-CHANGE-QUALIFICATION** | OPEN | 財報變化資格：#1068/#1072 已併(is_trend_scorable AND)；待客戶確認 diff_failed 保守判定與月腿有效門檻(TREND_MIN_REVENUE_MONTHS=1 是否提高)；缺值不重配權。DEC-149/150、RR1206-CARD-4。 |
| **NUI2-SOURCE-LIVE-PROBE-AND-FALLBACK** | OPEN | 已核准來源逐項只讀實測：可達性/授權/更新日/欄位/缺值/失敗備援；無憑證不猜、不擅開新 API 或 Research Sheet。owner C1。DEC-143。 |
| **NUI2-EVIDENCE-COVERAGE-PREFLIGHT** | OPEN | OneBrain evidence coverage preflight：required evidence manifest、正反證/失效原因、missing/omissions、Token 分包 partial；有 production caller＋覆蓋測試才可稱完整 Evidence；Digest 是否涵蓋 UI evidence 未驗(DEC-132)；Digest 獨立性守衛（tests/test_ui2_p3_evidence_preservation.py）只是 AST 靜態 import 傳遞閉包，偵測不到動態 import（importlib／__import__）與 PEP 562 barrel 轉發，只證明 Digest 輸入不依賴 UI2 渲染；不得宣稱 OneBrain 可讀完整資料。 |
| **NUI2-P3-FULL-TABLE-HIDDEN** | GATE | 🎯 完整 6 欄表／跨季趨勢（L3）：客戶裁示（DEC-132）暫不恢復舊 L3 expander；保留為後續使用者分析能力的設計候選，不是核准功能；資料來源、EPS 口徑、版型待驗證，不自行開工或新增公式；VM 保存不得刪。owner：客戶。 |
| **UI2-DISCLOSURE-REPEAT-RENDERER** | OPEN | 每個 block 重複印同一句 as-of 規則文字的處理，須由 UI2 呈現層（renderer 端）落實單次揭露（原 wf_page_why.js「須由 renderer 端處理」開放事項；warroom_ia_v2.html 已不在 repo）；R7 對應條文由 A1 W-PROD-R7-a 整合客戶 2026-09-14 審稿原話後補指標。NV |
| **NUI2-GOV-1034-DEC-STALE** | OPEN | DECISIONS.md DEC-143/144/145 文末仍寫「落盤 #1034／合併前未生效」過期字樣(實測行7710/7718 仍在)；依訂正慣例另批更正；docs-only，P2。 |
| **C4-D-real** | OPEN | C4-D-real：FinMind 月營收 revenue_year/month 與 date 語意、公告時點需合法 token 真實取樣；probe_finmind_monthrev.yml(#1084)已併未執行，客戶本人點 Run workflow(RR1206-CARD-1)；全市場 STRONG 維持 0、BATCH_SOURCE_MONTH_KEY_VERIFIED=False。DEC-153/154。；probe_finmind_monthrev 守衛為正則(約 6 類繞過)，日後改 yaml 結構白名單；P3 備忘，主任務見 C4-D-real。RR-1206 D1。 |
| **BL-L2007** | OPEN | TWII 2026-11-09 收盤(較 11-06 +4.94% 約 2.7σ)無第二獨立來源，NOT VERIFIED；已標示未改值；補第二來源對帳前不得當已驗。 |
| **BL-L2008** | OPEN | foreign_buy 單位無文件，NOT VERIFIED；確認單位前不得跨欄換算(§4.1)。 |
| **ISSUE1110-D1-US10Y-CALIBER** | OPEN | US10Y 口徑已核：官方 FRED DGS10(標 source、as_of、missing/stale)；adapter／新來源／排程／UI 接線實作未授權，待客戶另行授權。DEC-158①。 |
| **needs-client-authorization** | OPEN | tab_macro 仍顯示 FinMind token 長度(len=…)；移除顯示。P3，需客戶授權。；proxy_helper.get_proxy_config 將例外原文印到 stderr(診斷頁以鎖＋stderr 導向擋住，視窗內他執行緒輸出會被吞)；改只記固定類別即可拿掉導向。P3，需客戶授權。；health_inspector.py proxy 測試訊息(已 scrub)殘留評估。P3，需客戶授權。；診斷探測 api_diagnostic 使用 verify=False(請求語意，D6 範圍外)；評估驗證憑證並測 NAS／自簽 proxy 相容性，須獨立 Gate。P3，需客戶授權。；urllib3 DEBUG 日誌可能帶出 FRED query string；日誌層遮罩或固定層級。P3，需客戶授權。現況 NV。 |
| **EPS-GATE-E0-E6** | GATE | 大盤 EPS 預估 Gate E-0~E-6 待客戶裁示、未啟動；僅准唯讀研究，不新增 EPS 來源/公式/runtime，不得宣稱估值或指數預測已可算。DEC-158⑤。 |
| **G-F1** | GATE | Stage F Gate：G-F1 已裁方案 A(DEC-161)；待客戶：G-F2 headless 持股授權、G-F3 A2 stale 取向、G-F4 Digest v2 B＋M1 schema/compat/PIT、G-F5 production caller 時機(前置 XV-C05、AB4R-WIRE-BUILDER)、G-F6 AUTH/Active Sheet 前置。headless 市場輸入缺口見 DEC-160/161。；G-F1：客戶方向 Gate——是否希望 OneBrain 使用真正可信的市場位階／廣度資訊；若同意僅授權後續來源／PIT／授權可行性研究，不授權 fetcher／cron／Secret／接線；公共資料可否覆蓋四段 Digest 仍 NV。DEC-161 已裁方案 A 不重問。待總管整理成客戶 Decision Gate。 |
| **BL-L2109** | OPEN | tw_pmi 未登記於 CACHE_DATASET_CADENCE，預設 stale；補登記屬正式碼，需另授權；無授權不動。owner 客戶授權後由總管派工。INFERENCE |
| **BL-L2118** | OPEN | fetch_margin_balance 實際備援鏈（FinMind→MI_MARGN→HiStock→Goodinfo→Yahoo→鉅亨）與憲法 §2.1 寫的 TWSE→HiStock→Wearn 不一致；以碼為準，文件待對齊。owner 總管。NV 現行憲法是否已更新 |
| **BL-L2138** | OPEN | Digest 摘要在站內證據被拒用時只寫「規則層未產出可引用依據」，無法區分 stale／fetch_failed（Digest v1 無原因欄）；補欄須 Gate。owner 客戶授權。 |
| **I1140-AI-FUTURE-ASOF** | OPEN | ai_qa_service／ai_structured_summary 對未來日不標過期；AI 路徑實際出現未來日資料時處理。owner 總管。 |
| **I1140-MARGIN-UNIT-MIX** | OPEN | 融資歷史內部單位混用僅驗最新點，缺逐列「資料疑義」旗標（v3 §02、DEC-162）；取用歷史序列／趨勢前須補。owner 總管。 |
| **I1140-SECTOR-DROPPED-PRICE** | OPEN | n_dropped_missing_price=15761 含義 NV；RR-1206：讀 scripts/update_sector_flow.py＋metadata.json 即可判定，不需新儲存；外露方式併接線 Gate。owner 總管。NV |
| **I1140-NAN-MID-WINDOW** | OPEN | 窗口中段 NaN 仍被 L1 dropna 剔除（DEC-077 既有）；客戶要求或實際錯誤才改。owner 客戶。 |
| **I1144-WIRING-GATE** | GATE | UI2 市場資金與籌碼 runtime 接線仍未授權（HANDOFF 具名 Gate）。DG-PIT=B＋X、DG-LIC=A 僅取證路徑（DEC-205，終判 HOLD）、DG-COV=B 僅母體（DEC-215）、DG-SCOPE 未裁；TWSE／TPEx 見 DEC-238。owner 客戶。 |
| **DEC174-N1-STALE-THRESHOLD** | OPEN | 市場籌碼新鮮度閾值三種（板塊 4／融資 7／外資 10 日曆日）且未接 shared/freshness_policy.py 交易日 SSOT；RR-1206 判 R2 內部技術拍板；接線前不動。owner 總管。 |
| **DEC174-N2-FOREIGN-DOC** | OPEN | Mapping 文件 §1.1 對 finmind_inst :Foreign 斷點只寫 2017-12-18 前，與 docstring 三時期不完整；成分 NV；docs 更正無 Gate，重抓驗證屬新來源。owner 總管。NV |
| **DEC175-UI2-DATA-DUAL** | OPEN | UI2 五頁×現有資料層契約（來源、as_of、PIT、coverage、stale、五態、L3）雙軌對齊；#1169 複驗已產出但是否結案待判定；現行目標以 R7 為準。owner 總管。NV |
| **DEC177-VIEWPORT-EVIDENCE-REGEN** | OPEN | 改 src/ui2、app_ui2.py 或 measure_viewport.py 會使 4 份 viewport 證據過期（source_hash 守衛），須在真瀏覽器重跑；沙箱可否重生 NV；有 UI 批時處理。owner 總管。NV |
| **DEC179-DPE3-TERMS-CONFIRM** | HOLD | DEC179-DPE3-TERMS-CONFIRM／DG-LIC：外部資料來源條款逐源取證未完，DG-LIC 維持 HOLD；FinMind、Yahoo 官方頁均載不得再散布（DEC-183），客戶自行承擔風險不等於取得授權；TWSE OpenAPI 11672／11755 已由 DEC-231 直接授權，其餘來源（融資、三大法人、板塊、MOPS）延伸待 RR1206-CARD-6。owner 客戶／GPT；非授權。 |
| **DEC181-TWII-PIT-VOLUME-BACKFILL-OBS** | OPEN | DEC181-TWII-PIT-VOLUME-BACKFILL-OBS：twii_ohlcv 11-10 volume 先空後補而 fetched_at 不變，fetched_at 非列內各欄定稿時間（provenance／PIT 缺口）；P3 被動觀察，無觸發不動，S0 檢查時順帶記錄。 |
| **RUN-RETENTION-30D-HOLD** | HOLD | RUN-RETENTION-30D-HOLD：Actions Run 一般保留近 30 天、重要 CI／PIT／Risk Cap／安全證據例外保留；不自動改全域 retention；任何不可逆刪除須逐批客戶核准。現無客戶待辦，真要刪才由 AI2 出清單。 |
| **DGLIC-PER-DATASET-MATRIX** | HOLD | DGLIC-PER-DATASET-MATRIX／DG-LIC：twii_ohlcv、finmind_inst、finmind_margin、tw_pmi.json 已公開於 main，無一檔有逐字明示允許；缺 Yahoo ToS／書面許可、FinMind 對來源機關歸屬書面答覆與機關授權、data.gov.tw 6100 授權欄原文；DG-LIC 維持 HOLD，最終授權判斷客戶／GPT。；NV：併入 DGLIC-PER-DATASET-MATRIX：其餘已公開 data_cache（sector_flow、fundamentals、finmind_m1m2、tw_pmi.parquet、forward_test）條款未查＝NV；repo 公開性為陳述未獨立確認。 |
| **DGPIT-LAYERED-GAPS** | HOLD | DGPIT-LAYERED-GAPS／DG-PIT：五檔皆無 published_at、fetched_at 語意不一致、無 vintage；DG-PIT 已決 B＋X 僅限定射程（DEC-205），仍缺官方發布時刻、published_at 欄位契約、交易日曆；缺 published_at 者不得用於歷史回測／趨勢／跨日比較。 |
| **PROVENANCE-DISPATCH-PROMPT-1** | OPEN | PROVENANCE-DISPATCH-PROMPT-1：DEC-183 及更早以「客戶逐字」標示之訊息是否含 ChatGPT 擬稿派工提示語、各 DEC 來源類別是否需更正；P3，不列阻塞，客戶要求時另批（只改 fence 外標籤）。 |
| **BL-L2845** | OPEN | PR #1196 已合併（結論列補非 OK 狀態 chip）。殘留觀察：field_row_html 不顯示資料日（C2），是否算「新增視覺元件」須客戶或總管確認（UI 草稿先行），確認前不動。 |
| **BL-L2919** | OPEN | 「全市場」宣稱仍未動之來源：shared/margin_schema.py:55、macro_helpers.py:1966、leading_indicators.py:949、ARCHITECTURE.md:1281；DATASTATION／finmind provenance 衝突仍 OPEN。融資接線批或該來源被動到時處理，不是接線核准。 |
| **BL-L2955** | OPEN | ETF-DIAG-ASOF-1：etf_single_data 的 aum／expense／beta 為純數值無來源日期，值存在即顯示🟢今天；實際新鮮度未知，未證實有錯誤反例。要處理須先在 L1 fetcher 帶 as_of（動 Schema／資料源，須 GPT 簽核）；觸發＝有實際回報或 GPT 派工。P3 |
| **BL-L3000** | HOLD | NUI2-TARGET-LOOKUP-VISUAL-PROTOTYPE V2：離線原型 Draft PR 待使用者最終 Visual 確認，不得合併進正式 New UI2；正式接線三 Gate（個股權利／PIT／Schema → L3 lookup service contract → OneBrain）仍 HOLD 未授權。NV：Draft PR 現況未重查 |
| **BL-L3013** | OPEN | LOOKUP-MVP-FIELD-VERIFY：欄位／單位／年度累計 vs 當季／出表日期語意／最新季與修訂紀錄之驗證。owner Work。 |
| **BL-L3014** | OPEN | LOOKUP-MVP-DGPIT-QUARTERLY：季度別 PIT／修訂語意具名審核。owner Work 取證＋總管。 |
| **BL-L3018** | OPEN | LOOKUP-MVP-LOCAL-MOPS-RIGHTS（工程面）：本地 MOPS 季快照 data_cache/fundamentals 被無公告日、累計口徑、Schema、G2F 阻擋；權利面併 LOOKUP-MVP-DGLIC-EVIDENCE。Decision Gate。 |
| **BL-L3034** | OPEN | UI2-GAP-G7：契約收緊——ok=True 且 as_of=None 目前被接受（卡片 OK 無資料日），是否禁止此組合待裁示。 |
| **UI2-RESID-NAN-DUP-NAT-GATE** | OPEN | UI2-RESID-NAN-DUP-NAT-GATE：NaN＋重複混合列（L3 見 dropna 後序列，根治需 L3 看原始 index，涉 L1 邊界）與 NaT 旗標漏 Gate，日 K／台股契約可能漏檢；待 Decision Gate，先出精確範圍與負例，未施工，不得宣稱已修。 |
| **UI2-DATA-ITEMS-POSITION-1** | OPEN | UI2-DATA-ITEMS-POSITION-1：🗂「各項明細」位於「資料來源與連線」之後，手機 y≈1305 離首屏 1.65 屏，使用者不易發現；調位置屬版面異動，須線框草稿＋客戶拍板，不得以小改夾帶。 |
| **UI2-DATA-ITEMS-REGIME-LOADED-WORDING** | OPEN | UI2-DATA-ITEMS-REGIME-LOADED-WORDING：位階已載入時明細顯示「資料未備／資料日未提供」，易被誤讀為沒有資料（位階契約無 as_of，屬 item_state_of_spec S_MISSING 歸類）；是否調整歸類或措辭待 Data／客戶評估，新字串需文案 Gate，不得補造日期。 |
| **OB-DEMO-QA-RESIDUAL-S1-S6** | OPEN | OB-DEMO-QA-RESIDUAL-S1-S6：#1233 QA 低嚴重度測試缺口（S1 effective 標籤、S2 provider_used、S3 missing_mark_lines、S4 insufficient_lines、S5 grounding_clean 被改寫而測試不紅；S6 來源區採用／未採用可被寫死，最值得補）；tests-only，須先紅後綠＋突變，由 C 線／總管排入，無授權前不動。 |
| **BL-L3104** | OPEN | C-OB-UI-FAKE-A1 殘留三決策點（OK 態承載 ⬜ 句、第二個新字串、示意聲明視覺醒目度）待評估不施工；OB-1-D3 與 stale／fetch_failed 摘要未區分缺口仍 OPEN／Gate-needed（若展示須明示摘要未區分過期與尚無輸入）。 |
| **OB-ASSEMBLER-FULL-INPUT-INVARIANT** | OPEN | OB-ASSEMBLER-FULL-INPUT-INVARIANT：assemble_digest 無法偵測輸入是否被截斷（Top-3 回灌後 coverage 變 complete）；未來 headless evidence builder 必須使用完整 eligible input，不得由 UI Top-N 反推。驗收準則候選 I1–I7（G1＝I1／I2／I4 invalid／unkeyed 預濾，G2＝I3／I5／I7 涉 schema／簽章，I6 未決；對稱截斷與雙通道預濾反例皆擋不住），附錄：union_parquet_by_date 不保存 vintage、不能宣稱滿足 PIT。隨 Stage F／P1R-DIGEST-HEADLESS-ASSEMBLY 設計，任何 production caller 前必須先有；I3／I5／I6／I7 須客戶 Gate。 |
| **BL-L3154** | OPEN | 彙整未解：SA 0050→50 與靜默空集合（D-1／D-2）、統一可評分資格判準、G-X1 Q2 延後；餘 #1237／#1107／DG-LIC／DG-PIT／OneBrain／Stage F／Digest v2／G-F2／私人 Sheet 見各主條。owner C1。 |
| **BL-L3187** | HOLD | 標的頁 P2 行情顯示：A1 五項已核准（過期⚠chip 7 日、價格 0.005～1,000,000、過期底色沿用、抓取時間次要列）；A2／A3／A4 未核；資料接線待 I1144-WIRING-GATE；真瀏覽器提交互動 NOT VERIFIED。owner B。 |
| **BL-L3214** | OPEN | UI2-P1-FOLLOWUP：#1280 QA Nit 可選項（detail div 置於 span 內、字級 ~0.3px、README base SHA 過期）；皆可選、未啟動。owner B。 |
| **UI2-INLINE-EVIDENCE-BLK-1-7** | OPEN | 行內證據／反證 BLK-1～7（Real 無證據欄位、Digest v1 無反證、新文案／D7／C3 未裁、位階無資料日、首屏 109.0／160 餘裕、「預設展開」vs Contract §3）待客戶裁示，新文案須 Copy／Contract Gate。 |
| **STK-TWSE-OPENAPI-AUTO-BUILD** | OPEN | STK-TWSE-OPENAPI-AUTO-BUILD：PR1 #1342、PR2 #1346 已合併；workflow 仍 MERGE_LIVE=false（一律 dry-run）。待首次台北交易日收盤後 dry-run 證據（2026-12-07 起）→1 行 flip PR（須同改守衛測試）。owner B1→O1；DEC-231。 |
| **BL-L3252** | OPEN | #1311 M5 台灣 PMI 接入 UI2 資料頁（open）：Ready／merge 僅受權利缺口 HOLD（6100 自動取用條款一頁證據，G）；資料月 2026-10 於 2026-12-09 起轉過期，刷新 cron disabled。owner B／G。 |
| **PMI-COPY-CACHE-HINT** | OPEN | PMI 列是否加「快取、非即時」：AI2 裁定非必修、不改畫面；加字屬 Copy 變更須走 Copy Gate；總管推薦不加。 |
| **BL-L3293** | GATE | 客戶保留項彙整：公開 Copy、正式 LINE、付費 AI／Provider／production caller、FinMind／Yahoo 衍生值公開顯示與保存、export_db.yml、官方 CSV 取得、真持股／OAuth／Sheet／Secrets；皆須客戶或 GPT 裁示後才動。 |
| **BL-L3310** | OPEN | R6 未定項（短中長視窗、新鮮度門檻與覆蓋口徑、刷新／通知／預測驗證、全站監控覆蓋清單、手機五格、色票對比、頁底字數上限、四 Lens 對應等）；D1 NV：Cloud runtime 資料日、TWII 7／板塊 4 曆日核准溯源、公司數分母、tab_stock 診斷牆。R7 §10 已承接部分，餘 NV。 |
| **BL-L3333** | OPEN | O1-1317-NB-4：NMI 無值域（0／-999 照原值）、跳月不偵測、來源白名單接受路徑形字串、PR 描述 NV 句宜首行；非阻擋，觸發＝有任務碰該 reader。 |
| **BL-L3335** | OPEN | #1317 NV 沿用：reader is_stale 未實作（UI 接線前必補）；值域 [30,70] vs update_macro_history [20,80]（見 DATACONTRACT-PMI-RANGE）；PMI 取得權利見 STK-6100-ACQ-NV；merge commit SSH 簽章未驗。 |
| **BL-L3349** | OPEN | NV 沿用：#1318／#1324 notice class 改名理由、UI2 接線後 is_stale 實際消費端、合成輸入（無已提交官方 FMTQIK 快取）、review threads、/protection 完整設定 403；#1320／#1323 SSH 簽章、Windows 可攜性、Slow 8 skipped 歸因、毫秒精度。由 O1 可查者順手標註。 |
| **BL-L3401** | HOLD | SG10-REGIME-ASOF：位階無真實資料日維持 D＋F4（不造 as_of、首屏維持 Level 0 誠實 ⬜、不擴 RegimeFact）；重開條件＝位階首次具真實值且兩個另案 Gate（廣度真實來源／BREADTH_PROXY_SCORING_ENABLED；UI2 headless 位階來源）全解除，重開時以現況重量 S5／S8 檔數（O1-1322-NB-1）。 |
| **GOV-B3-D5** | OPEN | 待客戶或獨立稽核確認（未確認前不得寫成經核准；PROJECT_RULES 38.9 只留指向本條一句）：①38.7 處置原則 3（v1 有而 v3 未重複者仍有效；三條邊界）及依其立論的 38.3／38.4／38.5（v1 第二條未重述例、C1–C6、A 系列）——非客戶逐字明示，客戶若本意「v3 全文取代 v1」即撤銷；②38.8 判定 1（三層 vs 七層 rollup）、判定 2（EX-PASSTHRU-1 收窄與三條排除）、判定 8（41·8.4 step 4 與「嚴禁選擇題」並存；撤銷條件見判定 8）——承重判定，推導未經客戶明示；③38.8 F 判定全部（含 3–7）單組產出，未經第二組獨立複驗；④兩個總經 Tab 是否真重複（41·8.3）NV；⑤根目錄 `ARCHIVED_FEATURES.md` 與 `docs/ARCHIVED_FEATURES.md` 同 v3 §01-2「已自稱 Archive 的過期檔案」之關係（`GOV-B3-D4`）未查證，GC 不得據此動工；⑥原 31.2 補註 DEC-140 未來批次效力與 ChatGPT 保留「文件草稿」兩點為撰寫組推論，待使用者確認（原文已自 PROJECT_RULES 移出）。舊稱謂（第 22／33 節、35.2／35.3 等已刪節）一律依 PROJECT_RULES 38.7 對照表換讀。owner：客戶／獨立稽核。 |
| **BL-L3472** | OPEN | FinMind 探針 workflow 日後守衛改 yaml 結構白名單（P3 備忘）；餘併 C4-D-real 主條。 |
| **RR1206-CARD-1** | GATE | RR1206-CARD-1：客戶本人於 GitHub Actions 對 probe_finmind_monthrev.yml 點一次 Run workflow（AI 被 403，R4，不重試不規避）；涵蓋 C4-D-real；真要取 FinMind 月營收樣本時才提。 |
| **RR1206-CARD-4** | GATE | RR1206-CARD-4：投資邏輯（缺貨資格、diff_failed、月腿門檻、G2／G3、比例 Action）；要動排名／評級公式前才出，僅含未答子項（新資料來源與缺貨資格門檻 DEC-154）；涵蓋 DH-REVENUE-ZERO／DH-SCORE-NEUTRAL50／NUI2-SHORTAGE-VERIFIED-EVIDENCE／NUI2-FIN-CHANGE-QUALIFICATION／FUI-PROPORTIONAL-ACTION-RULES。 |
| **RR1206-CARD-6** | OPEN | 資料授權延伸：客戶已回覆方案 B（DEC-238）——TWSE／TPEx 官方 OpenAPI 專案層授權延伸，限條款逐項核實之資料；8 項所需其他資料集（融資、三大法人、個股日價、板塊；含 MOPS）逐項核實與等價資料集有無 NV，歸 DG-LIC 逐資料集矩陣（`DGLIC-PER-DATASET-MATRIX`）。 |
| **RR1206-PORT-1313** | HOLD | RR1206-PORT-1313：不直接合併 #1313（會令 11672／11755 兩套取數）；取數層由 DEC-231 每日快取取代，移植對帳邏輯、raw_text、VM／文案、UI 第二行，另加 L1 11755 reader；前置＝首跑與 dry-run 證據通過；移植 PR 走 O1＋同 head CI；#1313 維持 HOLD 作參考，刪分支另需授權。owner B1。 |
| **RR1206-COVERAGE-SPLIT** | OPEN | RR1206-COVERAGE-SPLIT：n_dropped_missing_price 為（股票×日）列計數；被丟者多為權證／ETN 疑與真缺價混在 coverage（INFERENCE，未證實）；拆成兩計數、健康中心顯示「真缺價」；不改公式／門檻／權重。owner B1，排在 PORT-1313 後。 |
| **DATACONTRACT-MARGIN-CHAIN-ORDER** | OPEN | DATACONTRACT-MARGIN-CHAIN-ORDER：融資備援鏈 production 權威＝fetch_margin_balance（FinMind→TWSE MI_MARGN→HiStock→Goodinfo→Yahoo→鉅亨，無 as_of／is_stale）；data_config.PRIORITY 為死設定、PROJECT_RULES 40 節鏈不符；刪 PRIORITY 延後；改鏈順序或來源屬 Decision Gate。 |
| **R2-FOURAXIS-AXIS4-FULL** | OPEN | R2-FOURAXIS-AXIS4-FULL（P2 Deferred）：四軸④僅實作「各段有值比例」；應讀／已讀／未讀／拒收、批次、反證、版本期限未實作；恢復條件＝資料層能提供逐來源應讀／已讀清單。 |
| **RIGHTS-TWSTHR-CHIP** | OPEN | RIGHTS-TWSTHR-CHIP（P1）：集保／籌碼集中度現爬第三方 norway.twsthr.info，權利未登錄、站台條款 NV；官方 OGDL 11452 不涵蓋；續用需權利證據或換官方來源（換來源 Gate）；owner GPT。 |
| **RIGHTS-PUSH-GOODINFO** | OPEN | RIGHTS-PUSH：goodinfo.tw（ETF 淨值／融資／財報備援）——無條款原文，舊 UI／VW 可達，UI2 無；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-STOCKFEEL** | OPEN | RIGHTS-PUSH：stockfeel.com.tw（PMI 賽跑源）——無證據；是否在 UI2 實際路徑 NV；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-MACROMICRO** | OPEN | RIGHTS-PUSH：macromicro.me——無證據；data_registry PMI 列文字殘留待查（取數 v19.113 已拔）；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-SITCA** | OPEN | RIGHTS-PUSH：sitca.org.tw（費用率）——無條款原文；push_holdings 實際呼叫（SITCA:IN2222_01）；沙箱不可達；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-TPEX** | OPEN | RIGHTS-PUSH：tpex.org.tw——無原文；log 未見；沙箱不可達；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-MOPS** | OPEN | RIGHTS-PUSH：mops.twse.com.tw（財報／月營收備援）——無原文；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-YUANTAETFS** | OPEN | RIGHTS-PUSH：www.yuantaetfs.com（主動 ETF 費用率）——R2 無此來源列、DG-LIC NOT VERIFIED；push_holdings 實際呼叫 HTTP 404 降級；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-FRED** | OPEN | RIGHTS-PUSH：FRED／ALFRED——未登錄；UI2 靜態閉包可達；push_holdings api 400 api_key 未設；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-YAHOO** | OPEN | RIGHTS-PUSH：Yahoo／yfinance——無條款原文（Yahoo Help SLN2310 僅一句），DPE3 列最大疑點；UI2 使用 A01／A03；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-GOOGLENEWS** | OPEN | RIGHTS-PUSH：news.google.com RSS（ETF 新聞）——既有文件未見記載；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-FINMIND** | OPEN | RIGHTS-PUSH：FinMind（token 值未讀）——條款逐字摘錄 PARTIALLY VERIFIED（2026-10-31），方案等級／商業與否 NV；finmind_inst／finmind_margin 缺來源機關書面答覆；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-DATAGOVTW** | OPEN | RIGHTS-PUSH：data.gov.tw（OGDL v1）——NOTICE.md 已有條款證據，僅 TDCC 11452 逐集核過；PMI 6100／M06 package_search 逐集待核；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-OPENAPITWSE** | OPEN | RIGHTS-PUSH：openapi.twse.com.tw（push_holdings 端點）——一般條款有證據；客戶直接授權僅 DEC-231 的 11672／11755，不外推；其餘端點涵蓋性未判定；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **R7-S10-SOURCE-DENOM** | OPEN | R7-S10-SOURCE-DENOM：逐來源精確資料鍵、分母清單／去重身份、歷史可得性、合法使用與發布節奏、來源門檻；ok 缺證據／no_row／分母 0 之 VM／Copy 映射與逐項範圍對帳；無實證不判定，不顯示 0/0 或 100%。owner B1／A1→GPT；權利 G1。 |
| **R7-S10-ONEBRAIN-EVIDENCE** | OPEN | R7-S10-ONEBRAIN-EVIDENCE：OneBrain Required／Optional／Excluded、證據母集／分母／反證／PIT／批次／Digest schema／producer／caller、權利與私資料隔離、實測免費額度；觸發比例／頻率／冷卻為校準候選。owner A1→GPT。 |
| **R7-S10-LEDGER** | OPEN | R7-S10-LEDGER：原帳務對帳資料、成本算法與事件、費稅／匯率／舍入、舊快照／真空組合語意、新寫入 schema 與權利；無法對帳明示；不授權新 schema／Sheet／私人讀寫。owner 原帳務→GPT／G1。 |
| **R7-S10-PEER-COMPARE** | OPEN | R7-S10-PEER-COMPARE：同類比較口徑與來源（股票按產業／可比模式；基金按資產類型、級別、幣別、基準），口徑與合法來源經原 Gate 核定。owner 原→GPT。 |
| **R7-S10-HISTORY-AVAIL** | OPEN | R7-S10-HISTORY-AVAIL：歷史年限（股票日行情 5 年、基金 NAV 5 年、總經 10 年、財報 20 季）為蒐集候選非硬年限；逐來源實證與合法使用，不得硬湊。owner 原資料→GPT／G1。 |
| **R7-S10-CACHE-ISOLATION** | OPEN | R7-S10-CACHE-ISOLATION：OneBrain 快取位置與同案／身分隔離、失效鍵；不新增未核持久化。owner A1→GPT／G1。 |
| **A-PREUNBLOCK-SIX** | OPEN | A-PREUNBLOCK-SIX：客戶 c7480644972 附 GPT 六項前置解阻安排（新增來源矩陣、金融候選公式僅離線回測、平台拒絕合規替代研究、私人資料合成驗證、真交易維持禁止、費用免費優先）；安排非成果，各 owner 先查重，無成熟證據不問客戶。 |
| **R7-4AX-PRODUCER-GATE** | GATE | R7-4AX-PRODUCER-GATE：四軸 producer 接入前置 Decision Gate（未送客戶，producer 接入決策時一併送）。來源權利分類（A 僅 11672／11755；A′ 逐集待核；B 需客戶裁示 PMI 6100／NDC 6099／海關；C 不可用或 NV）、K1–K5 條件、四旗標（FRESHNESS_POLICY／FMTQIK 日曆／11755 registry／RIGHTS_VERIFIED 維持 False）；candidate 非核准，不建議門檻或公式。 |
| **R7-4AX-PG-C** | HOLD | R7-4AX-PG-C：正式門檻／交易日曆與官方發布證據 NV；現階段四軸維持「無法判定」，不建議門檻、不新增引擎鍵／registry／權利、不送客戶；官方發布證據成熟後另走 Decision Gate。owner GPT。 |
| **R7-S10-VALUED-SEGMENT** | OPEN | R7-S10-VALUED-SEGMENT：valued_segment_count／segment_valued_ratio_only 判「無法判定」；機器 valued＝used 且無 withheld_reason，與字面「有資料值」可能不同（partial／stale 有資料而 valued=False）；需產品語意裁決，獨立於 R7-S10-COPY。owner GPT。 |
| **TWSE-HOLIDAY-FETCHER-RIGHTS-NOTE** | HOLD | TWSE-HOLIDAY-FETCHER-RIGHTS-NOTE：twse_holiday_fetcher 已移出引擎禁止清單（日曆≠資料集日期），但引擎日後新增依賴須先過權利 Gate（DEC-238 逐集待證）；僅備註，不改程式或權利狀態。owner G1。 |
| **BL-L835** | OPEN | 併入 VN1-MT-LEGACY-GAP：補列舊 UI 大盤能力「全球資金流向、全球風險雷達（接前先判 V-RADAR-1）、櫃買」；櫃買無既有 fetcher，新來源屬 Decision Gate，須客戶裁示；補時只放原始數值、勾選才載入，不帶 Risk-on/off 合成標籤與雙速合議。 |
| **BP-DR-12** | OPEN | NV：補入 VN-18：官方與第三方差距容差待客戶裁示（G1／G7）；1.0 暫以既有優先序取值＋超容差揭露來源不一致，僅 Required Core 衝突判無法判定。 |
| **BL-L566** | OPEN | NV：併入 UIM-REMOVAL-GATE：舊 UI 凍結缺陷清單補 China Drag 恆資料不足／CHN_PMI 恆中性、融券 _to_yi_mg 猜單位；舊 UI 移除前須修或客戶確認不承接。 |
| **DH-MIXED-DATE-UNDISCLOSED** | OPEN | NV：補入 RC-VISIBILITY：揭露須含混合資料日，且 BIAS 估算／PCR 估算／PMI proxy 或 stale-cache 時不得顯示「皆已評估」（併 AUD-C28）。 |
| **VN1-C-DQ-SLO** | OPEN | NV：若仍要 SLO 須保留為候選：Data Quality SLO（可用率／新鮮度目標）送 Decision Gate；或明示 R7 §3 不含 SLO 並由客戶確認放棄。 |
| **AB2A-COMPLETENESS-CALLER-CHOICE** | OPEN | NV：AB2B-INTERFACE-NOTES 補：AB-2b Gate 前複核是否要求所有 ok 事實必須出現；受限事實（Risk Cap／觀測值）過期狀態無法揭露。 |
| **P1R-STAGE-D-CARRYOVER** | OPEN | 併入 UIM-INVENTORY：Coverage Matrix 須逐項涵蓋 DEC-089（客戶 2026-10-26）核准能力 G2/G3/G4/G5/G6/G7 與 D-n 項（含 D-21 初篩涵蓋率警示、缺值不當 0、「未判≠沒事」、只帶代號不帶結論），逐項標落點／已落地／客戶裁示作廢；不得隨舊排程消失。 |
| **P2R-P3-OVERFLOW-FOLD-CALLER** | OPEN | NV：併 NUI2-COMPONENT-GAP 或 UI2 元件規格：AI 揭露／稅前／資料日 chip 溢出不得丟棄（測試：顯示數＋摺疊數＝傳入數）。（NV：未驗 UI2 現況） |
| **BL-L1428** | OPEN | NV：確認 R7 各頁核心指標卡含值／短狀態／資料日／來源；短狀態不得新增門檻。（NV） |
| **NUI2-PIT-1038-BLOCK** | OPEN | macro-forward-test 2026-11-05／11-06 兩列（#1038／#1105 已 closed 不復活）因缺逐列來源發布時間、captured_at 晚於 observation_date、含 backfill_from_captured_at 回填列而不入 main；DG-PIT 已答 B+X（DEC-205）；剩逐資料集 published_at 證據表與非作者 QA。與 DGPIT-LAYERED-GAPS 對照。 |
| **DATA-FWDTEST-PIT-BACKFILL** | OPEN | 併入上列 NUI2-PIT-1038-BLOCK：補列 2026-11-05／06 兩列須先 PIT 契約設計＋來源證據 Gate；未授權改寫歷史、未授權 PIT 豁免；證據 SHA 9e7014c7／d7ad2314。 |
| **NUI2-PLAN1007-METADATA-NO-L3** | OPEN | NV：R7 四軸新鮮度接線前須先判定 metadata.json 的 L3 唯讀入口；UI2／L5 不得直讀 L1。併入 NUI2-DATA-HEALTH-FIELD-GAPS。NV |
| **BL-L2073** | OPEN | 新增 HOLD 條 ISSUE1110-D2-D5：D2 VIX 空槽，接線前須先完成『已收盤日』PIT Gate；D3 利差定義與來源未選定、不新取數；D4 台灣 PMI 不得把 proxy／UNDETERMINED 當正式訊號；D5 不核准新增每日落地 cron／workflow。依 DEC-158②③。owner 客戶。 |
| **BL-L2141** | OPEN | 於 I1144-WIRING-GATE 加一句驗收前置：接線前須補守衛——SHOWN_FOLDS 不變、DOM 序 OneBrain→新區塊、缺欄位不顯示 0、真 0≠missing、禁詞表（事實詞 vs 動作詞＋看多看空排名推薦）、Real／FAKE 對稱、新欄位入 _all_fields／_paths／WIRED_PATHS；G2F_IMPORT_ALLOWLIST 放寬須客戶授權＋非作者 QA（見 DATA_WIRING_GATE_DECISION_SHEET §C）。 |
| **I1144-LIC-THREE-QUESTIONS** | OPEN | 併入 DEC179-DPE3-TERMS-CONFIRM：DG-LIC 終判需客戶／法務回答三問——(1)本專案是否商業；(2)是否公開對外；(3)公開 repo 保留個股級來源列是否可接受。未答前維持 HOLD，不推論已授權。 |
| **BL-L2253** | OPEN | NV：可於 DG-LIC 取證路徑補一句：取證不得動網路架構／Secrets／NAS／新端點／認證／排程／第二套 Proxy。 |
| **DEC181-INST-1111-1112-ANOMALY** | OPEN | OPEN｜DATA-INST-SMALLVAL-22：finmind_inst.parquet（main）自 2025-01-01 起 22 列 ／foreign_buy／<10（較近 60 列中位數約 417 億小約兩個數量級；2026-09-24 批次回補）資料可疑 NV；不得當有效外資買賣超用於畫面／回測，外部真值查證受 DG-LIC 約束；#1124 已關閉未合併。owner 總管→客戶。 |
| **BL-L2808** | OPEN | 併入 DGPIT-LAYERED-GAPS：畫面驗收＝as_of＝日K末根日期＝來源檔 date 最大值；UI2 不得以 metadata.updated_at／fetched_at／cached_at 當資料日；無 published_at 不得出現「官方公布／已公布」；fetched_at 僅為發布時間上界，不可單獨宣稱「最新」；多顯示抓取時間須先出線框（DG-PIT 決策3方案A）。 |
| **DEC176-GATE-SHEET-CUSTOMER** | OPEN | 併入 I1144-WIRING-GATE：仍未答＝DG-SCOPE、I1144-WIRING-GATE、DG-COV 最低 coverage 門檻（DEC-215 明文仍待裁示）、DG-LIC 最終授權判斷；日後由 AI2 依 R6 重寫決策單且只問未答子項；已答（DG-PIT=B＋X、DG-LIC=A 僅取證、DG-COV=B 僅母體）不重問，不得讀成 Gate 已解。 |
| **BL-L3285** | OPEN | NV：併入 DH-ADL-PROXY：市場廣度缺值不得假判（無真實漲跌家數時維持誠實 ⬜，不以代理值冒充）。 |
| **BL-L3289** | OPEN | NV：併入 BL-L3310：資料頁驗收不得以「已接線」代「有值」；各來源分別解阻（R6 M5 保留義務）；NV R7 四軸是否已含。 |

## 2. Risk Cap、production-write 與 Sheet／OAuth

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C12** | GATE | macro_state.json／risk_cap_state.json 僅存 Streamlit ephemeral 磁碟，容器重啟即消失；DEC-062 暫不核准存 repo 追蹤檔、不得以 Git 當 production datastore，改走 VN1-STORE（Google Sheet 歷史）。持久化位置待客戶決定，併入 VN1-STORE／VN1-PG 條。owner：客戶；出處 DEC-062／DEC-063。 |
| **AUD-C19** | OPEN | 舊 UI section_news_ai 仍無閘門地寫 macro_state.json，影響舊 UI 與 regime 退路（新 UI 已改讀 risk_cap_state.json）；待判是否屬必要共用層（舊 UI 凍結）。owner：總管；與 AUD-C22 併看。 |
| **AUD-C23** | OPEN | 文件缺口：ARCHITECTURE.md／SPEC.md 未記錄 risk_cap.v2、required_core_ok、REQUIRED_CORE_INPUTS、risk_cap_state.json；SPEC ⑩ 快照缺 exposure_limit_pct 蓋章欄。owner：總管（文件）。 |
| **AUD-L9** | OPEN | 持股帳本無現金／目標權重／thesis（新增欄位＝規格變更，須客戶）。owner：客戶；與 R7 §5 帳務沿用既有 Sheets 對照 NV。 |
| **VN-12** | OPEN | Risk Cap 視為風險預算研究候選（G1、G3）。owner：客戶。 |
| **B1-FU-1** | OPEN | 未登入時舊 UI 誤導（股息站「已綁定持股 Sheet 但讀不到」、持股管理紅錯誤、選股加入觀察清單紅字、前進式驗證凍結灰字仍寫貼 Sheet ID）；舊 UI 凍結（DEC-019），客戶指派才動。owner：總管。 |
| **B1-FU-2** | OPEN | SEC-2 OAuth state 在 Streamlit Cloud production 驗證（cookie 轉送、單一程序、重啟 nonce 遺失是否致登入被拒）；沙箱無法驗；客戶以真瀏覽器登入一次並查 log reason codes；異常以 oauth_csrf_enforce 閥門救援。owner：客戶動作。 |
| **B2-FU-2** | OPEN | 舊 UI 📁 組合管理／就地綁定換第二本 Sheet 不生效：側欄 sb_portfolio_sheet_id_input 保留舊值並寫回舊 Sheet 與網址 ?sheet=；舊 UI 凍結（DEC-019），客戶指派才動，不併 1.0-B2。owner：總管。 |
| **B2-FU-3** | OPEN | ?sheet= 網址信任模型：開機還原在登入前把未消毒網址 Sheet 複製進 session，攻擊連結可誘使綁定攻擊者 Sheet；消毒屬內部，「登入前顯示將綁定的 Sheet」須先出線框（DEC-003①）。總管推薦：消毒＋登入前顯示。須安全稽核。owner：總管→客戶。 |
| **VN1-G3-FU-1** | GATE | GCP_SERVICE_ACCOUNT_JSON（每日持股推播）可能為 fund-dashboard 專案 fund-nav SA：跨專案單點失效、Sheet 編輯者權限過大、兩 repo 共用身分；待客戶決定（DEC-009 credentials gate），推薦改股票專用唯讀 SA 或 WIF、Sheet 降檢視者，優先度低。owner：客戶。 |
| **VN1-PG-READBACK** | OPEN | 首寫後網站 reader 有資料狀態真連線驗證（空表已 PASS）；等 VN1-PG-FIRST，非首寫 blocker。owner：客戶實跑 smoke。 |
| **VN1-PG-SCHED** | GATE | 每日排程 NOT APPROVED（DEC-066 F）；schedule 與 environment 人工核准互斥（規格8.9），且 WIF condition 含 event_name==workflow_dispatch，日後須一併修改；禁止新增 schedule:／unattended write；首次人工寫入驗證完成後另案裁示。owner：客戶。 |
| **VN1-PG-L-PTEST** | OPEN | 權限測試 mode（wif-auth-only、permission-test-writer／reader、wif-negative-r4）在 WIF 強化後退役或改為「預期被拒」反向測試；P1 實質退役；須客戶指派批次。owner：總管。 |
| **VN1-PG-L-INSERT** | OPEN | history.py::_append／GspreadWorksheetAdapter.append_row（value_input_option=RAW）未指定 insertDataOption，評估；不阻擋首寫。owner：總管。 |
| **VN1-PG-L-COMPUTE-LOCK** | OPEN | compute／dry-run job 仍 pip install -r requirements.txt 未 hash 鎖定（寫入 job 已鎖）；候選。owner：總管。 |
| **VN1-PG-L-WRITE-ENABLED** | OPEN | workflow 寫入步驟 RISK_CAP_HISTORY_WRITE_ENABLED='1' 寫死，第二道開關實質恆開（核准只剩 L0 常數＋Environment）；改開關架構屬設計變更，DEC-066 未要求。owner：總管→客戶。 |
| **VN1-PG-L-BRANCH** | OPEN | main 無分支保護、無 rulesets（public repo、個人帳號），影響 Environment deployment branch 選項；repo 設定屬客戶。owner：客戶。 |
| **VN1-PG-L-CLAIMS** | OPEN | WIF condition 其餘 claim（runner_environment=='github-hosted'、ref_type=='branch'）實際修改，超出 DEC-066 點名範圍，需客戶裁示。owner：客戶。 |
| **VN1-PG-VETO-TRACE** | GATE | Risk Cap veto traceability：正式紀錄須可追溯 veto rule／veto_flags／實際輸入值／input_asof，不得事後反推；不改公式門檻（Fail-Stop 原因2；語意已裁示 DEC-070，未實作）；重開旗標 Gate 前 MUST。owner：客戶指派實作。 |
| **VN1-PG-L-TEST-NITS** | OPEN | 首寫旗標相關測試 NIT：部分 docstring 仍描述旗標開啟期；test_no_code_sets_approved_true 三條 regex 抓不到 PRODUCTION_WRITE_APPROVED: bool = not False；可與 STALE-COMMENTS 同批，零行為變更。owner：總管。 |
| **VN1-STORE-FU-DESIGN** | OPEN | VN1-STORE 正式化前 12 項待決設計／待驗證項（預期日期、寫入 concurrency、殘留執行緒、cache 退路 provenance、Actions 實跑、has_prior_valid、長間隔 COMPARABLE、A→B→A 去重、refresh_failed 少報、provenance 未 scrub 等；本文見 docs/vnext/VN1_STORE_RESEARCH.md §8.4）；逐項判技術自決或送 Gate。owner：總管。 |
| **VN1-MT-TREND-DEF** | GATE | 「台股趨勢」「國際趨勢」定義待客戶定義（DEC-081 Q3=A：定義前趨勢卡只顯示「尚未定義」，不得自行以年線／均線／漲跌幅／外資／國際指數代替結論；不得與市場位階／指標危險度／Risk Cap 合併或成綜合分數）。owner：客戶；研究後附推薦。 |
| **DH-REFRESH-STALE** | OPEN | DH-REFRESH-STALE：更新今日戰情沿用舊 session 值（refresh_macro_now 不 reset、舊 jingqi_info／li_latest 殘留）；燈號側待 C1′（DEC-076①）、Risk Cap 側併 C2b；待客戶指派。 |
| **DH-RISKCAP-OLDFILE-NONRVRC** | OPEN | DH-RISKCAP-OLDFILE-NONRVRC：非 rvrc 模式下 breadth 未評估時 exposure_limit_pct 仍取舊檔 macro_state.json（實測30），warroom 存在時舊檔損毀新 UI 看不到；屬 Risk Cap 範圍，待指派。 |
| **ILA-AUDIT** | OPEN | ILA-AUDIT：獨立階段「資料正確前提下投資規則本身是否仍合理」稽核（位階／指標危險度／Risk Cap／選股／停損停利等）；不得與資料錯誤混談，發現須走 Decision Gate。 |
| **DH-FUT-FROZEN-MISMATCH** | OPEN | DH-FUT-FROZEN-MISMATCH：外資期貨凍結值——calc_traffic_light 降 None，但 Risk Cap 抽取端與五桶 fut_net 燈無凍結檢查，凍結值仍進 Risk Cap 紅線三且同輪可取不同列；Risk Cap 側併 C2b、燈號側併 C1′。 |
| **DH-C2A2-PAYLOAD-SURROGATE** | OPEN | DH-C2A2-PAYLOAD-SURROGATE：Risk Cap 寫檔前 payload 預檢 json.dumps 未 .encode(utf-8)，含 lone surrogate 時寫檔失敗並留 .tmp 孤兒；修正會改變寫檔語意，須另案決定。 |
| **DEC092-STRATEGY-CLASS-WRITE-GOVERNANCE** | GATE | DEC092-STRATEGY-CLASS-WRITE-GOVERNANCE：策略分類 Sheet 寫入面（HI-5）須符合 writer／WIF 治理並走 HI-5 Gate，不得放寬其他 Sheet 寫入權限；DEC-092 不等於寫入授權。 |
| **DEC092-RISK-CAP-FORMAL-APPROVAL** | GATE | DEC092-RISK-CAP-FORMAL-APPROVAL：Risk Cap 正式核准前「建議總持股水位」須誠實顯示「尚未核准／無法判定」，沿用 RC-VISIBILITY／C2b 狀態；PRODUCTION_WRITE_APPROVED=False 不變。 |
| **AB4R-HI5-NOTICE** | GATE | AB4R-HI5-NOTICE：AB-4w 送 HI-5 Gate 時須先以商業語言告知客戶 Sheet 會多一張 strategy_class 分頁、寫入端須寫純文字；blocked 待 AB-4w（HI-5 High Gate）。 |
| **AB4R-SHEET-SAFETY-ENTRIES** | OPEN | AB4R-SHEET-SAFETY-ENTRIES：新增讀取入口 read_worksheet_values 未列入 test_sheet_safety_guards 的 _READ_ENTRIES；補入守衛（Sheet 安全）。 |
| **NEWUI-HIGH-HI1-6** | GATE | NEWUI-HIGH-HI1-6：HI-1~HI-6（行動語彙、逐檔加碼金、三維出場與買賣語意、再平衡與葡萄串、寫入類與 Sheet CRUD、推播入口）須分批另走 High Gate，原 HOLD 維持。 |
| **ME-P2** | GATE | ME-P2：👤 我的 P2（建立／rename／刪 Sheet、組合與觀察清單與持股列 CRUD）未授權，屬寫入面 High，須 DEC-083 後另行指派並走 HI-5。 |
| **SHEET-LOGOUT-SECRETS-DEFAULT** | OPEN | SHEET 綁定殘留：登出後 secrets 預設 Sheet 仍生效是否違 Q5「登出全清」（待客戶判斷）、兩通道不一致、Drive 清單殘留、短字當 Sheet ID、舊網址 ?sheet= 還原、側欄壞連結殘留。 |
| **SHEET-ISSUE-CONSUMERS** | OPEN | SHEET-ISSUE-CONSUMERS：L3 加性欄位 sheet_issue／portfolio_issue／watchlist_issue 僅 page_hold 表頭不符卡使用，其餘頁（R7 五頁）尚未讀；Sheet 表頭不符須一致揭露（資料疑義）。 |
| **LOGIN-URL-SSOT** | OPEN | LOGIN-URL-SSOT：登入網址組法仍多份（oauth_state.build_login_url 僅👤我的用，側欄 app 登入鈕與 portfolio_binder.render_login_cta 各自組）；真 OAuth 屬 R7 原 Gate，收斂為單一入口待指派。 |
| **FUI-STAGE-F** | HOLD | Headless Decision Digest（Canonical Services→Snapshot→Rules→Risk Cap→System Action→Digest；§31 欄位、Scenario A–D 測試）；R7 明載 Stage F／caller 既有 HOLD 不變；需 Opus 5.5＋High、decision_digest.v2＋獨立 QA。出處 DEC-122／R7。 |
| **FUI-STAGE-H** | OPEN | 跨頁一致性驗收（同一 market context、Risk Cap blocked 不得輸出無限制 Add 含推播、術語統一）；R7 要求跨頁結論一致；待 Stage G 後。出處 DEC-122／R7。 |
| **FUI-RISKCAP-ALERT-PRIMITIVE** | OPEN | Risk Cap alert 兩態文字（⬜ Risk Cap 無法判定／🔴 Risk Cap 超限·禁止新增曝險）元件，文字須異於「取得失敗」；Q1 數值 Gate 前不得掛頁、不得接數值。出處 DEC-122。 |
| **FUI-ADHOC-ISOLATION-GUARDS** | OPEN | 查一檔 session-only 七項隔離守衛（不得自動加入持股／觀察／候選池、改 strategy、寫 Sheet、改 Risk Cap、改 ranking）；屬隱私與寫入安全。出處 DEC-122／R7 零私資料原則。 |
| **FUI-GROUNDING-RISKCAP** | OPEN | 現行 decision_digest_grounding G1–G6 為封閉句型，不涵蓋自由結構輸出；Stage G 須另建結構化 grounding（不違 Risk Cap、不產生禁用 action／偽 probability／虛構 Rule ID）；Risk Cap 封鎖須在 System Action 上游生效。 |
| **NUI2-PREVIEW-APP-MANUAL** | OPEN | NV：客戶人工在 Streamlit Cloud 建預覽 app（main file app_ui2.py）、複製 secrets、新增 OAuth redirect URI；app_ui2.py 已在 main，須以 Manual Action Gate 通知客戶。owner：客戶。DEC-123 Q1=A。 |
| **NUI2-PORT-PREREQ** | OPEN | NV：Old UI 業務邏輯前置 PORT（OLD-1～6、8；Old UI 一字不改、新建＋parity）、risk_cap_gate→L0、cruise_or_gap→Aggregator、compact／markup 解耦；禁整包搬舊 guard_chip 誤用、Gemini 直呼等。進度待查。 |
| **NUI2-W11-RANGE-NOT-RISKCAP** | OPEN | W-11：建議持股區間（DEC-051／PQ-C6-3）不得寫成已啟用 Portfolio Risk Cap；卡標題沿用已核准「建議持股水位（市場端）」；補字樣守衛。屬金融語意，隨持有頁 UI2。 |
| **NUI2-REAL-FEED** | OPEN | NV：preview_feed 為 FAKE，真 feed（原樣帶出既有 L3）已 partial（A 批只接台股加權指數與市場位階）；動作欄依 Aggregator，C（OAuth／Sheet）為持有／我的真資料前置；禁為 Preview 建第二套 pipeline。#1308 已改入口一律 Real，其餘欄位現況待查。 |
| **NUI2-COMPONENT-GAP** | OPEN | NV：Gate §6 元件缺口（chart container、Risk Cap alert Danger、Positive chip 用例、Digest／Rule Registry viewer、標的雙模式、持股表／System Action 分組、市場圖表）原樣 open，需對齊 R7 五頁；expander 層級已被 DEC-128 S41 取代。 |
| **NUI2-G6-G7-G8-G11-G12-PENDING** | OPEN | Gate §9 守衛待落地：G6（Risk Cap 不得 unrestricted add）／G7（Single Action Authority）隨 Aggregator 與持有 VM、G8 手機第一屏量測隨各頁、G11 路由毒化隨 cutover、G12 術語隨各頁。 |
| **MKT-RB-DRAWDOWN** | HOLD | 「回撤／市場風險」無大盤層定義，不得與 Risk Cap／指標危險度合併（DEC-071）；待 TW-DEFINITION。P3。 |
| **MKT-RB-INTL-DEFINITION** | GATE | 「國際趨勢」正式定義與 11 維度構成未定義；客戶定義前保持「⬜ 尚未定義」，不得自組多空公式／scoring／Risk Cap／action／probability。DEC-125。 |
| **NUI2-ME-ACCOUNT-REAL-GATE** | GATE | 真 Google OAuth、Sheet 讀寫、portfolio／watchlist／strategy 寫入與 secrets 全未做；屬 OAuth security／credential／Sheet 寫入，須 Opus 5.5＋High 並另開 Decision Gate；依賴 Sheet 單一 SSOT（UIX-ME-SHEET-SSOT）。R7 真 OAuth／持有／寫入維持原 Gate。 |
| **NUI2-REALFEED-FILE-ERROR-UNSURFACED** | OPEN | NV：get_macro_regime 的 file_error（Risk Cap 新舊檔讀壞）snapshot 只留布林 has_file_error、畫面不呈現；Preview 不跑更新鏈，實務走 strict raise。P3。 |
| **NUI2-PREVIEW-CLOUD-STATE-FILES** | OPEN | Streamlit Cloud Preview 容器 CWD 與 macro_state.json／risk_cap_state.json（不在 git）是否存在未驗；Preview App 建立後實機查看。依賴 NUI2-PREVIEW-APP-MANUAL。P2。 |
| **NUI2-REALFEED-SG-01-PREVIEW-REFRESH** | GATE | Stop Gate：Preview 🚀 是否觸發 refresh_macro_now（連網＋寫 risk_cap_state／macro_state＝Risk Cap runtime 寫入）；推薦 (a) 維持冷啟動誠實呈現；需客戶裁示才可動（mapping §6）。 |
| **NUI2-REALFEED-SG-REGISTER** | GATE | 其餘 Stop Gate 候選（SG-05 目前曝險、SG-06 Risk Cap 數值、SG-07 動作欄／W-10、SG-08 Forward EPS／Fair Value、SG-09 OneBrain／Digest、SG-10 位階 as_of、SG-11 OAuth nonce 寫入、SG-12 五桶 L3、SG-13 候選因子）；命中即停該項並送 A／B／C＋推薦。mapping §6。 |
| **NUI2-AUTH-CONTRACT-GATE** | GATE | New UI2 無正式 auth contract（ui2_account 僅開發面 FAKE）；真實 auth 架構（OAuth、session、token、Sheet／Portfolio selection contract）須 Opus 5.5＋High Decision Gate，不得先設計。R7 OAuth／持有／寫入維持原 Gate。DEC-130。 |
| **BL-L2062** | HOLD | WORKFLOW-SLIM-AUDIT-1：19 個 workflow 瘦身待 UI2 正式切換、死碼 Removal Gate 時併入重啟並對當時 main 重驗；現不稽核不刪不停用。risk_cap_history_poc／risk_cap_wif_negative_r5(WIF)未經明確風險接受絕不刪；兩支 push YAML 守衛不得放寬。客戶 Issue #1119 comment 6768487486。 |
| **DEC180-UI2-REGIME-STATE-FILES-PUBLISH** | OPEN | NUI2-PREVIEW-CLOUD-STATE-FILES／市場位階狀態檔（macro_state.json、risk_cap_state.json）仍被 .gitignore 排除，Cloud 全新部署不存在，位階恆「尚未載入」；改由 cron 發布 data_cache 屬資料發布與 WIRING-GATE，待客戶裁示，不新增 cron／Secrets。NV：現況未重驗。 |
| **G-F2** | OPEN | G-F2：客戶隱私 Gate——是否允許 OneBrain 授權明確後唯讀使用私人持股；預設 NO PRIVATE HOLDINGS；研究前須定單人／多人部署、專用最小唯讀權限、as_of、授權／撤銷與身分隔離；不得取用任何帳戶／Sheet／OAuth／Secret。DEC-232 是否部分涵蓋待確認（RR1206-CARD-7）。 |
| **O1-1315-NB-3** | OPEN | O1-1315 殘餘：👤 頁 metric_card_html ticker escape 無端到端測試（惡意 ticker 來自 Sheet 回讀）；operable 單獨 on_logout／DRAFT_TEXTS 逐字凍結／槽屬性無測；DEC-230 標題「正式採認」字面誤讀 nit；檔數 17→18 nit。非阻擋。 |
| **P3-COPY-RESIDUAL** | OPEN | P3-COPY-RESIDUAL：頂部固定列「Active Sheet／帳號尚未提供」、🎯持股頁／OneBrain「Real 功能尚未開放」、🗂「登入與 Sheet 尚未開放」、💼產業曝險槽 HOLD_PRIMARY_REASON 已讀到持股仍寫未開放之誤導字樣；任何 Copy 變更走 Copy Gate。 |
| **P3-G05-REALDATA-1** | OPEN | P3-G05-REALDATA-1：真實 Sheet 欄位、>6 列、長代碼下 390／1440 版面未量（#1334 工具為合成，須標「合成非真資料」）；持股槽版面與真 Cloud／OAuth／Sheet 未驗；有觸發才做。owner P1。 |
| **RR1206-CARD-2** | OPEN | RR1206-CARD-2：M3 持股真讀（GCP OAuth／Cloud secrets／enabled／登入，DEC-232 窄範圍）；10 步已交付（c7448983423），等客戶回報，不重問；AI2 先查既有完成回報（DEC-234）。涵蓋 M4 真通知／帳號／寫入（DEC-224 HOLD）。 |
| **R7-S10-ME-LAUNCH-AUTH** | OPEN | R7-S10-ME-LAUNCH-AUTH：「我的」功能上線序及 Auth／G1；Auth／OAuth／Sheet 原 Gate，真持有讀寫仍 HOLD。owner P1／G1→GPT。 |
| **R7-THEME-URL-1422** | OPEN | R7-THEME-URL-1422：客戶核准唯一網址白名單 theme∈{light,dark}；實作 #1435 已合併未驗收——原 M1–M12 雙版真殼測試、刷新／換頁／分享／OAuth 清參數／首繪與負控未驗，未驗不稱完成。owner P1／D／O／G。 |
| **SEC-URL-SHEET-ID-SHARE** | HOLD | SEC-URL-SHEET-ID-SHARE：分享網址可能帶既有 ?sheet=（Sheet ID，來自 oauth_state 既有行為）；只登記不施工，評估前不動網址、oauth_state 或分享行為。owner G1／D1。 |
| **VN1-STORE-PROD** | OPEN | 併入 VN1-PG-FIRST（GATE）：DEC-066 D／E 不變式——單一 writer＋concurrency，出現第二 writer 或 distributed lock 須重開 Gate；失敗＝FAIL-STOP，禁自動刪列／rollback／覆寫／盲目 retry／改歷史，刪列僅客戶人工並先存證；Reader UI 歷史畫面須先過線框；Node20 pin bump、allowedAudiences 為 LATER 候選不阻擋。 |
| **NAV-PERSIST** | OPEN | NV：新增 OPEN：我的頁 active 組合選定僅存 session，是否持久化（網址參數或 Sheet 設定；寫入屬 High＋客戶核准）待評估，併 SHEET-LOGOUT-SECRETS-DEFAULT／R7 §2。 |
| **NUI2-LINE-SECOND-BRAIN** | OPEN | 併入 NUI2-LINE-UI-ACTION-CONVERGENCE：另含 App 端第二套持股比例輸出 check_macro_veto.max_position、market_strategy.exposure_pct、💼④ posture_range（未套 Risk Cap 天花板仲裁）；收編進 System Action 或退場＝新動作語意須客戶 Gate；屬 2026-08-23 已核准功能，不得擅自移除。 |

## 3. OneBrain、四軸與 Digest

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **VN-16** | OPEN | 證據、理由與資料血緣呈現（Approved Backlog）；與 R7 §3 證據母集／OneBrain ledger 併看 NV。owner：客戶指派。 |
| **VN-17** | OPEN | provenance／as-of／freshness 帶到決策與畫面（Correctness-Tech Debt）；與 R7 §3 四軸健康、C2a 契約併看。owner：總管。 |
| **DH-WHY-FRED-LAMP** | OPEN | DH-WHY-FRED-LAMP：「憑什麼」FRED 健康燈監測 fetch_fred，但 16 燈 CPI/DGS10/FEDFUNDS 走 fredgraph.csv，造成假綠燈（§1 資料健康誤導）；待指派，改併 R7 資料與設定四軸。 |
| **AB1-ACTION-TEXT-RULE-BINDING** | OPEN | AB1-ACTION-TEXT-RULE-BINDING：ActionRef.text 與 rule 分支碼、Fact.text 無綁定，Digest 層放行「行動文字與規則不對應」，AB-2a 逐字轉述無法把關；待 AB-1／AB-2b 前補綁定。 |
| **AB2A-SYMBOL-PATTERN-REVIEW** | OPEN | AB2A-SYMBOL-PATTERN-REVIEW：SYMBOL_PATTERN 為保守白名單，新代號格式（含 ^ 指數、底線）一律 bad_symbol 使整份 Digest 降級；新增代號種類時須覆核。 |
| **AB2B-INTERFACE-NOTES** | GATE | AB2B-INTERFACE-NOTES：AB-2b（OneBrain AI 輸出）介面備忘——structural_failure 無對應 G id 須自行映射、句型選擇權與忠實轉述殘留風險；blocked 待 AB-2b Decision Gate，不得自行設計 prompt／傳輸／金鑰／用量。 |
| **AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK** | OPEN | AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK：個股換股動作（無分支碼、無 Q4 rank）與 flag_take_profit（衛星≥15%）相對 Q4 順序與是否納入 Digest 未定；blocked 待客戶 HI-3 範圍裁示。 |
| **AB4R-WIRE-BUILDER** | OPEN | AB4R-WIRE-BUILDER：把 build_holding_keys／read_strategy_classes 唯讀接進 AB-1 builder（需改策略輸入、決定 Digest 是否揭露未分類）；手動 strategy_class 在 AB-4w（HI-5）核准前不寫入。 |
| **P1R-FIVE-BUCKET-L3** | OPEN | P1R-FIVE-BUCKET-L3：五桶 worst-of／key alerts 彙總只在 L5 tab_macro_v2（build_rows／bucket_summary／overall_verdict），計算核心在 L2；須下沉 L3 供 headless Digest 使用。 |
| **P1R-DIGEST-HEADLESS-ASSEMBLY** | OPEN | P1R-DIGEST-HEADLESS-ASSEMBLY：headless canonical Digest 組裝點——市場段依賴 session warroom（今天頁更新為唯一寫入點）；須改不讀 st.session_state 的組裝點。 |
| **P1R-DIGEST-V2-A1..A8** | OPEN | P1R-DIGEST-V2-A1..A8：Digest 加性 v2（provenance／freshness 兩軸、STALE、candidates、risks、持股數值 facts、coverage N/M、excluded_count、RuleRef 對回 SSOT，含補回 AB-0 欄位）；不得加 confidence。 |
| **P1R-AI-EXIT-LEGACY-CLEANUP** | OPEN | P1R-AI-EXIT-LEGACY-CLEANUP：AI 出口 legacy 清理（build_ai_summary prompt／出口、LINE、週報、push_daily_signals／ai_judgment legacy）；P2，隨 OneBrain 單核心落地。 |
| **P1R-P7-WF-CHANGE-RANK** | OPEN | P1R-P7-WF-CHANGE-RANK：AI 投資總結「主要風險1~3」／Brain「最大1~3個變化」選取規則無正式規則，不得由 AI 自創；須線框與客戶裁示（W8），併 OneBrain 基本滾動前瞻。 |
| **FUI-STAGE-G** | HOLD | OneBrain Runtime（只讀 Digest、provider-neutral、Shadow first、grounding gate、確定性 fallback）；Stage F 合格前不得開始；付費呼叫另經 Secret／Cost／Provider Gate。出處 DEC-122／R7 §6。 |
| **FUI-FOUR-STATE-MAP** | OPEN | NV：四態語意層 helper（UI_STATE_META 十態＋Digest DataStatus→四態；L1 字樣常數）；shared/ui_state 已有 UI_STATE_META，Digest 對映是否完成待查，並與 R7 §4 功能級降級對齊。 |
| **FUI-RECESSION-LOGIT-GUARD** | OPEN | macro_core.recession_probability（未校準 logit）不得上新 UI／Digest／OneBrain；補 import 黑名單守衛。屬金融語意。出處 DEC-122。 |
| **FUI-DIGEST-INDUSTRIES-SECTION** | OPEN | Digest 新增 industries 段（產業矩陣既有欄位，禁產業趨勢結論）、raw／normalized、candidates 全量；隨 Stage F。 |
| **FUI-ADHOC-RESEARCH-DIGEST** | OPEN | 單檔 ad-hoc 研究用 session-only Digest 變體（不持久、不併入 canonical）；隨 Stage F／G。 |
| **FUI-ONEBRAIN-VOCAB-GATE** | GATE | OneBrain outlook／signal_consistency 值域（撞 DEC-092 Q2、DEC-105 2A、G8）隨 Stage G 線框與 AB-2b 送客戶 Gate。 |
| **FUI-HOLD-GEMINI-DIRECT** | OPEN | NV：page_hold ⑦ AI 戰情總結直呼 gemini_call（無 Digest／grounding）違反契約 §15；Stage G 替換為 OneBrain。main 在 src/ui/views、tabs 已無此呼叫，現況待查。 |
| **FUI-PROPORTIONAL-ACTION-RULES** | GATE | 比例 Action（減碼 1/2、全出）須先有正式規則＋驗證＋回測／Shadow＋Decision Gate（DEC-053）；完成前 UI／Digest／OneBrain／推播禁映射或產生。 |
| **NUI2-ALLOC-RENDER-DEPENDENCE** | OPEN | allocation_service 的 register_conflict 揭露文字隨舊頁 section_mid 有無 render 而不同（建議持股數字不受影響）；Stage F 設計時處理，未經客戶 Gate 不得改舊 UI／service。P2。 |
| **NUI2-DATA-HEALTH-FIELD-GAPS** | OPEN | NV：資料健康度欄位 retrieved_at、source health、proxy／estimated 在 canonical 無，屬資料契約缺口，UI 批不得自行新增；盤點後缺者送 Decision Gate（Opus 5.5＋High）；與 R7 §3 四軸對齊；資料健康度欄位表須將「狀態(Data State)」與「接線(Capability)」兩軸欄位分離，同列同時需要兩者時必須拆欄（DEC-130；`⬜ 尚未接線` 不是 Data State，見 PROJECT_RULES 第 30 節；兩軸欄位分離為現行義務）。P2。 |
| **NUI2-DIGEST-DATAHEALTH-XREF** | GATE | OneBrain 整合 data health／freshness：Digest 是否增 data health 區塊（schema 變更）；需 Opus 5.5＋High Gate，另案 Decision Gate，隨 Stage F HOLD。DEC-128 (13)-8。 |
| **DIGEST-F-ONEBRAIN-G-MIN-PLAN** | GATE | Digest F／OneBrain G 最小驗收：P-4 已併 #1128；P-1 其餘、P-2、P-3、OneBrain Stage G 未啟動，待客戶裁示(AI 推薦 P-4 後接 P-1，非裁示)；暫列 cutover 前置。DEC-158⑤、DEC-159。 |
| **BL-L2103** | OPEN | Cloud UI2／真機驗收仍 NV；#1119（Issue，WORKFLOW-SLIM-AUDIT-1）維持 HOLD；P-4 完成≠Stage F／C1～C7 通過。#1124～#1126 已關閉未合併、ETF Managers 已移除(DEC-188)。owner 客戶／總管。 |
| **I1144-DG-A3** | GATE | Digest A3 配對一致性（light==REGIME_LIGHT[regime]）：未授權、獨立 Gate；不得夾帶進 A2。owner 客戶。 |
| **DEC178-AGENT-SECOND-CANDIDATES** | OPEN | 候選（未授權）：Investment Logic、OneBrain、GitHub Auditor 三 Agent 為第二批候選；須客戶另授權並同步守衛白名單與 PROJECT_RULES 第 34 節。owner 客戶。 |
| **BL-L3102** | OPEN | WORK-OB-UI-DELTA：#1236 已合併，待 Cloud 部署版本可辨識後對新 FAKE Audit 畫面驗一次 UI 差額（#1233 CLI 已 PASS 不重跑）；不得宣稱 OneBrain 已可 runtime 使用。 |
| **RR1206-CARD-7** | GATE | RR1206-CARD-7：持股／OneBrain（G-F2、P3-LENS-SCOPE、Stage F 單一 caller 授權；OB-ASSEMBLER-FULL-INPUT-INVARIANT）；要動公式或接線前才出；G-F2 先確認 DEC-232 是否部分涵蓋。 |
| **UI2-LEGACY-LABELS-SYNC** | OPEN | UI2-LEGACY-LABELS-SYNC（P3）：頁內舊稱殘留（data_page.py:171「動作權威＝💼 持股」、real_canonical.py:664「持股頁與 OneBrain」）落於 sha 釘 baseline／golden，現行裁定 A＝不動；改字須客戶明示核准走 DEC 四步，不得改測試掩飾；全站殘留清單 NV。 |
| **FOURAXIS-AXIS-AGGREGATION-OPEN** | OPEN | FOURAXIS-AXIS-AGGREGATION-OPEN（P2）：四軸軸級聚合口徑未決，現維持 B（軸級不給狀態，只列計數＋scope＋逐列狀態）；改 A／C 須先 Decision Gate 並補 O1 (c) 測試；不得以新聚合態繞過「並列、不合成」。 |
| **R7-S10-SUMMARY-FIELDS** | OPEN | R7-S10-SUMMARY-FIELDS：摘要與 OneBrain 輸出欄位對映；項數／句數僅呈現候選非硬上限，原更嚴 Copy 保留；經 Copy／Contract Gate。owner A1／B1→GPT。 |
| **R7-4AX-PG-B** | OPEN | #1441（2ca97948）資料集日期契約草稿＋引擎隔離負控已合併；G1 終 head 737ed039 已 PASS（c7487002290）；main 後驗與 GPT 驗收 NV；全 repo 仍無四軸 producer，驗收未終前四軸值維持未知。owner AI2／B1。 |
| **R7-IMPL-UNVERIFIED** | OPEN | 已實作未驗證（產品驗收未完成；merged 不等於完成）：S1 #1406 左導覽、S2 #1412 頁名、S3 #1404／#1407 頁底單一 OneBrain 槽（手機實機觸控 NV）、#1425 零 AI 呼叫守衛（runtime 另核）、#1435 主題網址、#1438 跨頁返回、#1447 外觀／通知偏好、四軸純計算層（#1381／#1383／#1400／#1401／#1403／#1413／#1416；無 production producer）。owner：P1／A1 驗收。 |
| **NUI2-P3-DIGEST-DYNAMIC-IMPORT-BLIND** | OPEN | NV：於 NUI2-EVIDENCE-COVERAGE-PREFLIGHT 加一句：Digest 閉包守衛為靜態 AST，不涵蓋動態 import／barrel 轉發；Digest builder 缺位階完整說明／指標明細／lookup 基本面估值欄，OneBrain 批須先對照 §8 清單，未證實前不得宣稱可讀完整資料。 |

## 4. New UI2／R7 畫面與文案

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **PQ-C3-1** | OPEN | 舊 UI station_cards／etf_tab_dividend_station 與新 UI page_hold 加碼措辭／計數說明、持股與觀察清單同代號兩列之文案 spec gap；未給推薦，舊 UI 凍結（DEC-019）；待客戶裁示或隨舊 UI 移除。出處 AUD-C3-FU (b)(g)(h)。 |
| **AUD-C10** | OPEN | VIX≥30 時 page_hold 並列「建議持股上限 10%」與 235「崩盤加碼 50%」方向相反無仲裁（投資語意）；未送題，須客戶裁示並附推薦；畫面調整須先線框。owner：客戶；出處 Data Gap Audit，2 組驗證。 |
| **AUD-C3-FU** | OPEN | AUD-C3 後續：(a)暫停加碼推播不可見 (c)digest reds 含觀察清單🔴 (d)VIX 行與加碼段並存 (e)p04 測試欄位檢查變弱 可自主排；(f)switch_in 未排除強制停利標的待判；(b)(g)(h)舊 UI 文案與去重屬 PQ-C3-1 送題。owner：總管／客戶。 |
| **AUD-C8** | OPEN | allocation_decision cap 理由字串仍列「三大硬否決紅線：薩姆／PMI／外資期貨」，但 Sahm 輸入恆 None（no_source），宣稱與事實不符；單一安全修法（改文案）可自主排入。owner：總管；與 AUD-C28／DH-SAHM 併看。 |
| **AUD-C28** | OPEN | 卡面「必要與選用訊號皆已評估」與薩姆從未評估並存，貼近「無誤導」；須告知客戶並視需要送題改文案。owner：總管→客戶。 |
| **CV1-RC-07** | OPEN | 客戶2026-10-15 MSG1 §18 LINE／Telegram 三類推播（防守／機會／趨勢警報）與 §26 最終產品原則（不做更多資料指標卡片Gate，逐步演進至 Decision History）之未來研究方向；任何施工前走 Decision Gate，不預設為 Batch。owner：客戶；與 R7 §8 提醒、LINE V1.1 併看。 |
| **CV1-FU-05** | OPEN | AI 層／通用免責文案（S1-6 §3.3/§3.4、ai_judgment／weekly_review_prompt／ai_structured_summary、各 tab 免責）寫「不給買賣動作」，Action Layer 落地時未區分模型自述與轉述正式 Action，可能自相矛盾；設計批處理。owner：總管。 |
| **VN-11** | OPEN | 投組脈絡（含現金視為資產）決策研究候選（G1、G3）；R7 §7 V1.0 僅基本配置曝險。owner：客戶。 |
| **VN-15** | OPEN | 支持證據、反證、已知未知並列研究候選；R7 §6 已要求支持／反證，另核 NV。owner：客戶。 |
| **VN-19** | OPEN | Attention Inbox 需注意事項收件匣（Gate G1 觸發門檻）；R7 §8 站內提醒承接部分範圍 NV。owner：客戶。 |
| **VN-20** | OPEN | Web／Mobile／LINE 共用 Attention 語意研究候選（G6?）；R7 LINE 屬 V1.1。owner：客戶。 |
| **VN-24** | OPEN | 投組真實曝險與 Thesis 集中度研究候選（G1）；R7 V1.1 八面向風險。owner：客戶。 |
| **VN-25** | OPEN | 候選標的相互比較研究候選（G1）；R7 標的頁比較已列需求 NV。owner：客戶。 |
| **VN-32** | OPEN | 情境分析研究候選（G1）；DEC-022 情境試算限制；R7 V1.1 What-If 唯讀。owner：客戶。 |
| **VN-35** | OPEN | Quiet Mode 降低打擾安靜模式；與 R7 §8 遲滯／冷卻併看 NV。owner：客戶。 |
| **VN1-MT-LEGACY-GAP** | OPEN | 舊 UI 大盤／總經功能新版未接清單：NDC 景氣領先指標、外資連買、hot_money、PCR 數值、v4 check_macro_veto 數值、risk_radar、中國 OECD CLI、classify_long_term_regime；只登記，接回須先線框且客戶指派，舊 UI 不刪不改。owner：客戶。 |
| **UIM-INVENTORY** | OPEN | UIM-INVENTORY：盤點舊 UI 功能與判讀邏輯（含個股健檢、互動控制、舊大盤缺漏能力）→對映 R7 五頁或明示不承接（須客戶確認）→Coverage Matrix→獨立 QA 能力遺失驗收；為舊 UI 移除 Gate 前提。 |
| **P2R-P4-QA-UNVERIFIED-987** | OPEN | PR #987 QA 未驗項：真資料／冷啟動、手機實機、Safari／Firefox、Streamlit 1.57–1.58、淺色主題、hover、gap 渲染；需真實瀏覽器或部署環境實測後回寫。owner：客戶或可連線環境。 |
| **P5-V2CARD-BOTTOM-OVERLAP** | OPEN | NV：手機 v2「選股結果」卡底部與下一行貼合約 10px（main f2a6a8a 即有）；v2 卡 HTML 屬 DEC-111／112 保護，另批評估於 TARGET_LAYOUT_CSS 補留白。D1 推論已取代待複驗。 |
| **FUI-STAGE-I** | OPEN | 真資料／手機驗收（Desktop／Mobile 真機、Cold Start、Partial、Stale、API／AI Failure）；夾具不足，需客戶或可連線環境；依 R7 §9 驗收。別名 NUI2-ACC-REAL-DATA。 |
| **FUI-NAME-SEARCH** | OPEN | NV：即時查一檔支援股票名稱搜尋（stock_names 只有 code→name）；是否納入 R7 標的頁查詢待確認。 |
| **FUI-VALUATION-HISTORICAL** | OPEN | NV：歷史估值區間圖（capability map T16，critical），純歷史呈現，357 倍數帶屬 HI-3 禁。是否由 R7 標的頁承接待確認。 |
| **FUI-GATE-DENSITY-TEXT** | OPEN | NV：Visual Fidelity Gate 增 Decision Density／Text Reduction 可測判準；P2，是否沿用至 R7 驗收待確認。 |
| **NUI2-NEWUI-SEMANTIC-TEST-PORT** | OPEN | Legacy New UI 約 130 個語意守衛測試須先改寫成 UI2 presentation-contract 測試並轉綠，原測試才可隨 Legacy 退場；待產逐檔清單。 |
| **NUI2-CAPMAP-3COL** | OPEN | NV：Capability Map 擴 Old→Legacy New→UI2 三欄，隨各頁批更新；R7 五頁後是否改欄待確認。P2。 |
| **NUI2-AGGREGATOR-IMPL** | OPEN | NV：System Action Aggregator（L0 system_action_contract＋L3 system_action_aggregator，測試 A-T1～A-T10 已在 main）；M-A3～M-A6、A-T11 與 consumer 接線未完成，非 QA PASS；Opus 5.5＋High。DEC-222。 |
| **NUI2-ACC-MOBILE** | OPEN | 手機驗收：390×844 第一屏、各頁不用滑、手機截圖在前；依 R7 五頁與 R7 §9。 |
| **NUI2-ACC-DESKTOP** | OPEN | 桌機驗收：1440×900；依 R7 五頁。 |
| **NUI2-CUTOVER** | OPEN | NV：一次切成正式 default（Migration／Cutover Contract §1；G11 毒化）；前置為 Q4 鏈各關＋Aggregator M-A3／M-A4；原為四頁，須對齊 R7 五頁。 |
| **NUI2-ROLLBACK** | OPEN | 切換後保留 ?ui=1（Legacy New UI）、?legacy=1（Old UI）回滾一行；先刪程式禁止。隨 Cutover。 |
| **NUI2-REMOVAL-GATE** | GATE | Old UI 與 Legacy New UI 各自送 Removal Gate（Freeze §19 ∪ DEC-083 E 段，NUI2-CAPMAP-3COL）；正式切換後才可提；承 FUI-STAGE-J（含 critical 7 列未解）。 |
| **NUI2-W10-CONFLICT-DISCLOSURE** | OPEN | NV：W-10 過渡契約——Aggregator 完成前市場頁舊警示須標 source／scope、不得冒充 System Action／第二套動作權威，與持股頁衝突並列揭露，不自選一邊；守衛含字樣黑名單與並列 DOM 斷言。待 Aggregator M-A4 結案。出處 DEC-123。 |
| **NUI2-W4-CONTEXT-LIMIT** | OPEN | NV：W-4 標的頁 context row 只能輕量 chip，不得搶過查一檔／基本面／估值；市場技術訊號不得成為單一股票主判斷；守衛為 DOM 順序＋chip tone 斷言。需對齊 R7 標的頁。 |
| **NUI2-W5-WATCH-NOT-ACTION** | OPEN | W-5：🟡 留意無正式 action code 時不得升格成持股動作；暫停加碼計入「今日需處理」（Aggregator A-T3）。待 Aggregator 接 consumer。 |
| **NUI2-SERVICES-INIT-EAGER** | OPEN | src/services/__init__.py eager import 使 Preview 行程連帶載入 L1／Legacy 渲染模組（G2／G4 守衛抓不到）；修法需動既有套件改 lazy，需 Gate；評估前不得在 Preview 引入網路取數。登記非動工授權。 |
| **NUI2-CSS-STREAMLIT-INTERNALS** | OPEN | ui2 shell css 用 Streamlit 內部 class .block-container，升版可能失效；升 floor 時重量測。P3。 |
| **NUI2-TEST-COUPLING-FLOOR** | OPEN | test_ui2_registration_and_boot 子類化 test_macro_v2_tab 的 floor 守衛私有 API；若既有守衛擴掃 app_ui2.py 可簡化。P3。 |
| **NUI2-ACC-REAL-DEVICE** | OPEN | 手機真機驗收（Streamlit Cloud Preview 部署後、真機＋真登入）；依賴 NUI2-PREVIEW-APP-MANUAL，須發 Manual Action Gate。 |
| **NUI2-NOT-APPROVED-LITERAL-REVIEW** | GATE | 「⬜ 尚未核准／無法判定」為混合字樣；New UI2 已封鎖，Legacy 是否拆字須客戶 Gate（字樣逐字不改）。DEC-124。 |
| **NUI2-CAPABILITY-MARKER-CUTOVER-ZERO** | OPEN | cutover 前 production 預設 VM 須 0 個「⬜ 尚未提供」capability marker；現守衛為原始碼允許清單，須補 runtime 斷言。依賴 Aggregator、REAL-FEED、cutover。 |
| **NUI2-VIEWPORT-FAKE-ONLY** | OPEN | NV：viewport 量測僅用 FAKE 字串，真資料較長時第一屏高度會變；正式部署（無 Preview banner）與 Cloud 外框高度未測；各頁真 feed 批以同一腳本重量。#1267 已做 Real 三視窗，餘量待查。 |
| **NUI2-NAV-DOM-COUPLING** | OPEN | 導覽 CSS 依賴 .st-key-*、radiogroup label、:has()；Streamlit 升版或 Firefox／Safari 可能失效；升版時重跑 tests/ui2_viewport。P2。 |
| **NUI2-NAV-A11Y-AUDIT** | OPEN | 導覽當前頁標示未做螢幕閱讀器驗證，無 aria-current 屬性；另開無障礙審查批。P2。 |
| **NUI2-NAV-SAFE-AREA** | OPEN | 底部導覽釘 53px，iOS 安全區、橫向、360px 以下、真機 Safari 未處理未測；併入 NUI2-ACC-REAL-DEVICE。P3。 |
| **NUI2-VIEWPORT-CI-LANE** | OPEN | NV：真瀏覽器 viewport 測試為 slow、無 Chromium 時 skip（非通過）；CI slow lane 是否具備 Chromium 未確認。P2。 |
| **NUI2-VIEWPORT-M8-NOISY-RED** | OPEN | 「拔掉頁底留白」變異以 Playwright 例外轉紅而非以斷言轉紅；可選改以 JS scrollTo 操作。P3。 |
| **MKT-RB-UI2-MARKET-PLAN** | OPEN | NV：台股／國際趨勢於 UI2 市場頁承接＝兩主軸佔位＋「⬜ 尚未定義」；不新增第三第四主軸、趨勢定義與 Aggregator 契約核准前不接 real data。需對齊 R7 市場頁。 |
| **MKT-RB-NAMING-MJ-FIELDS** | OPEN | mj_grade 等欄位名（dividend_station、page_inspect）；使用者可見字串已中性，New UI2 VM 不得沿用 key 名。P3。 |
| **NUI2-MAIN-RISK-REAL-FEED** | OPEN | NV：今日主要風險目前只有退化／護欄句（DEC-117 Q6 逐字）；真風險項（燈色＋桶名＋燈名＋方向）未接線。依賴 REAL-FEED。 |
| **NUI2-COLD-MAIN-RISK-READING** | OPEN | Wireframes「主要風險冷啟動不出列」與 DEC-117 Q6「尚未載入」須外露並存；單組解讀為仍外露灰色退化句（推論），總管複驗確認，衝突交客戶。P2。 |
| **NUI2-MARKET-DESKTOP-3TILE-CSS** | OPEN | 桌機三 tile 依賴 display:contents 與屬性選擇器；Streamlit 升版／Firefox／Safari 未測，升版時重跑 tests/ui2_viewport。P3。 |
| **NUI2-TARGET-SEARCH-FUNCTIONAL** | OPEN | NV：標的頁搜尋框／CTA 原為 disabled 示意，名稱搜尋、真查詢與研究 workspace 其餘區塊未做；#1257／#1297 已接公開查一檔與本機日K，其餘待確認，對齊 R7 標的頁。 |
| **NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW** | OPEN | 「尚未登入」語意歸類（確定的連線事實 vs Unavailable）單組判讀待覆核；字面「⬜ 尚未登入」已由客戶 DEC-129 採用，字樣擴充見 NUI2-AUTH-STATUS-TEXT-GUARD。P2。 |
| **NUI2-MARKET-REFRESH-CTA-ORDER** | OPEN | NV：市場主更新 CTA 在實作中排第一屏最後，與 Wireframes §2.1／DEC-117 Q5（CTA 在今日結論之前）順序不一致；是否採實作順序待客戶或總管判定；需對齊 R7 市場頁。P2。 |
| **NUI2-ME-DUP-LOGIN-BUTTON** | OPEN | signed-out 時「Google 登入」按鈕出現兩次（主 CTA 與帳戶動作列），待客戶驗收確認；必要時動作列略過同名項。P3。 |
| **NUI2-MARKET-CTA-DESKTOP-PLACEMENT** | OPEN | NV：桌機 CTA 實作為頁首與結論間獨立緊湊列，與 Wireframes §2.2「頁首列右側」非逐像素等同；客戶驗收看截圖，若要求同一水平線＝後續小修；需對齊 R7 桌機版面。P3。 |
| **NUI2-VIX-TWO-PATHS** | OPEN | VIX 同一事實兩路徑（📊 session macro_info 3mo vs 💼 fetch_vix 6mo 無 as_of），跨頁 value／as_of 可能不同；UI2 接 VIX 前須擇唯一 canonical 入口。依賴 NUI2-PORT-READINESS-L3。P2。 |
| **NUI2-TWII-TWO-PATHS** | OPEN | 台股同一事實兩路徑（twii_ohlcv.parquet vs readiness taiex）；接 readiness 時須對帳或擇一。P3。 |
| **NUI2-REALFEED-SG-02-SPREAD-DEF** | GATE | Stop Gate：「利差」無 canonical 欄，10Y-2Y／10Y-3M／M1B-M2 選一＝新資料定義，送 Decision Gate。 |
| **NUI2-REALFEED-SG-03-PMI-DEF** | GATE | Stop Gate：「PMI／景氣」卡＝台灣 PMI 或 NDC 景氣燈號兩語意、session readiness vs tw_pmi.parquet 兩路徑，送 Decision Gate。 |
| **NUI2-REALFEED-SG-04-CANDIDATE-FACTORS** | GATE | Stop Gate：🎯 精選摘要／候選 Top 10 因子組合無 canonical 定義（UI 表單 vs cron 全因子 vs 每月凍結 picks），送 Decision Gate。 |
| **NUI2-PORT-READINESS-L3** | OPEN | NV：VIX／US10Y／DXY readiness 側車編排在 L5 page_today.load_macro_readout；UI2 接須新 thin L3＋parity，值僅存於 🚀 更新後 session（受 SG-01 限制）。Opus＋High。P1。 |
| **NUI2-PORT-CONCLUSION-CLAUSES** | OPEN | NV：今日結論子句 page_market.regime_clause／danger_clause（L5）→ L3＋parity；L0 build_market_conclusion 可 reuse；併 NUI2-CONCLUSION-REAL-FEED。P1。 |
| **NUI2-PORT-MAIN-RISK** | OPEN | NV：今日主要風險選列 build_market_risks／hero_risk_*（L5）→ L3＋parity；併 NUI2-MAIN-RISK-REAL-FEED。P1。 |
| **NUI2-PORT-INDUSTRY-RANK** | OPEN | NV：🎯 產業 Top 5 排序 rank_industries（DEC-121 Q1=A；L5）→ L3＋parity；資料用 session-free 的 get_sector_flow_view，預設參數會讀 gsheet／holdings 禁用。P2。 |
| **NUI2-PORT-INDICATOR-TILES** | OPEN | NV：16 項指標逐格判態 indicator_state／build_indicator_tile（L5，禁沿用「訊號可信度」字樣 W-9）與指標危險度 overall_verdict（Old UI，OLD-2）需 PORT。P2。 |
| **NUI2-REALFEED-NEXT-SESSIONFREE** | OPEN | NV：下一批候選（零 I/O 或 session-free）：👤 Rule Registry、System Information、🎯 產業對映；每項需 mapping 增列＋G2F 白名單具名擴充，待客戶指示。P3。 |
| **NUI2-REALFEED-WARROOM-CONTRACT-INTEGRATION** | OPEN | 若 UI2 與 app.py 同行程（warroom 存在），get_macro_state 可能回 is_loaded=True 而 regime=unknown，validate_regime_fact 判契約違反；整合前須確認組合在 canonical 契約下是否合法，合法才擴 validate，不得默默放行。P2。 |
| **NUI2-REALFEED-CONTRACT-ISOLATION-RULE** | OPEN | 契約違反處置＝讀取期隔離（該欄紅色 Unavailable＋log、他事實照常），純轉換仍 raise；實作組判斷待覆核，總管／客戶可推翻。P3。 |
| **NUI2-P1-L0-EXPLAIN-WITHHELD** | OPEN | NV：L0 regime_arbiter 兩段客戶裁示原文含 DEC-074／075 與 macro_state.json，與「Human UI 無工程字樣」衝突；P1 以 render policy（html.shown 不畫）處理，VM detail 逐字保留；是否另設人話版需客戶覆核。P2。 |
| **NUI2-P1-DETAIL-COPY-REVIEW** | OPEN | P1 將 reason／disabled_reason 改寫成人話後 VM detail 不再含原工程原因；新措辭未經客戶看過，待客戶覆核；若需人話＋debug 雙欄屬 VM schema 變更，先過 Gate。P2。 |
| **NUI2-P1-TOOLBAR-CLOUD-UNVERIFIED** | OPEN | UI2 CSS 隱藏 stToolbar／stAppDeployButton／stMainMenu 僅在本機 1.59.2／1.56.0 驗過，Streamlit Cloud 未驗；不動 .streamlit/config.toml（client.toolbarMode 屬 cutover Gate）；部署後目視。P2。 |
| **NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT** | OPEN | NV：對 DEC-128 取代清單 S21～S35 與 Active Contract 做第二組獨立稽核（grep 全 repo 找仍描述舊 L2／L3 為現行規格的殘留，反向掃描豁免句）；結論前不得宣稱已無牴觸。獨立 QA（非撰寫組）。P1。 |
| **NUI2-TESTS-PENDING-UI-CORRECTION** | OPEN | NV：仍斷言舊 presentation 的測試清單（登記於 test_ui2_active_contract_docs::PENDING_UI_CORRECTION_TESTS；現登記 tests/test_ui2_real_feed.py 的 _why_regime、test_regime_unloaded_is_not_evaluated_with_the_l0_explanation、check_cross_page_regime）；P1 已移除部分，P3／P6 後須同步移除，禁 xfail／skip 隱藏。因 P3／P6 已被 R7 取代，清單需重新核定。 |
| **NUI2-AUTH-STATUS-TEXT-GUARD** | OPEN | NV：為「⬜ 尚未登入」在 ui2_contract text.py 字樣表建立明列許可項，維持 DEC-124 三軸互斥與「未知字樣 raise」，不放寬守衛、不新增第 6 態（DEC-129）。P2。 |
| **NUI2-COMMENT-DOCSTRING-SYNC** | OPEN | 註解與 docstring 仍描述 L1／L2／L3 摺疊或 Preview 控制 expander 為現行（models.py SectionVM／TargetVM、_page.py 等），待 UI 批同步；src 零變更只登記。P3。 |
| **NUI2-DOC-LEGACY-TESTS-LABEL** | OPEN | Legacy 測試（test_uim_market_page、test_p4_1／p4_2、test_p05_why_v2_cards 等）檔頭標「Legacy-only，不是 New UI2 active contract」；任一測試被碰時順手標。P3。 |
| **NUI2-DRAWER-CI-BROWSER-LANE** | OPEN | ui2-browser-gate 已併 pr-check.yml；是否設為 main branch protection required check 需 repo 擁有者於 GitHub 設定，AI 無權限查證(NV)；未確認前不得宣稱 required 生效。 |
| **NUI2-TOPNAV-VIEWPORT-HARNESS-GAP** | OPEN | measure_viewport.evaluate 單獨抓不到「FAKE/Real 標示被截斷/消失」；補 .ui2-banner 缺失判紅與 .ui2-top1__mode scrollWidth>clientWidth；改檔須重生 4 份 viewport JSON，不得降門檻。#1055 QA。 |
| **NUI2-TOPNAV-BROWSER-TEST-MARGIN** | OPEN | ui2-browser 測試數門檻(pr-check.yml tests<40)餘裕極小；新增測試為先，不得為過關降門檻。現測試數 NV。#1055 QA。 |
| **NUI2-TOPNAV-320-LAST-ITEM-MARGIN** | OPEN | 320 寬第 5 項右緣餘裕僅 0.3px；第二列加 padding-right／scroll-padding，不得動 p2_nav_margin_160。#1055 QA。 |
| **NUI2-TOPNAV-SOURCE-HASH-SCOPE** | OPEN | viewport evidence source_hash 僅涵蓋 src/ui2、app_ui2.py、measure_viewport.py，未含 shared/ui2_contract 與 src/services/ui2；評估納入(需重生 JSON)。P3，#1055 QA。 |
| **NUI2-DOCS-SUPERSEDE-DRAWER-SERIES** | OPEN | docs/vnext/NEWUI2_MOBILE_DRAWER_*（UNIFIED_BUILD_SPEC／JS_SAFETY_DESIGN／TEST_AND_ACCEPTANCE_SPEC／TEXT_WIREFRAME／PREIMPLEMENTATION_VERIFICATION）檔頭加「被 DEC-146＋#1055 取代」註記；docs-only，P3。 |
| **BL-L1896** | OPEN | 批次候選池 0 檔 note 寫「資料不足 0 檔」實因快照無年增率；miss_reason 不分「無資料」與「缺月」。P3 文案誠實性；#1083 G1 是否已涵蓋 NV。 |
| **BL-L2142** | OPEN | DataStatus 六態與 schema candidate 五態措辭不一致，未裁決；瀏覽器／viewport 測試未跑（沙箱無 Playwright）。NV owner 客戶。 |
| **I1140-PRICE-WORDING** | OPEN | 卡片層價格不合格字樣沿用 _UNREADABLE_TEXT；專用文案屬 L1 文字常數，客戶要求才做。owner 客戶。 |
| **I1140-SECTOR-CRON-SCOPE** | OPEN | n_excluded_foreign_ccy／n_unclassified_stock_days 為上次 cron 範圍統計非全歷史；接線 Gate 重審文案。owner 總管。 |
| **DEC174-N3-PARTIAL-MAP** | OPEN | 板塊 completeness 的 partial／unknown 不在 FieldState 五態（DEC-124），無映射無測試；接線前須先有映射設計，涉畫面先出文字線框。owner 總管。 |
| **DEC174-VG1-FAKE-REAL-LOOK** | OPEN | FAKE 與 Real 標示第一列樣式相同、複驗 R4 併入；Visual Gate 候選，須先文字線框＋推薦理由，客戶拍板前不寫 UI code；R7 後是否仍適用 NV。owner 客戶。NV |
| **DEC174-VG2-FAKE-ACCOUNT-CONFLICT** | OPEN | FAKE 👤 預設 signed_in 與頂列「帳號尚未提供」並置；Visual Gate 候選，須文字線框，客戶拍板前不修；R7 後是否仍適用 NV。owner 客戶。NV |
| **DEC174-CAPMAP-GAP-RECON** | OPEN | CAPMAP 24＋8 列缺口是否屬 cutover 必要項由客戶決定，裁示前不新增承接；重新對帳以當時 main 與 R7 重算。owner 客戶。NV |
| **DEC176-REVERIFY-R1R5-CANDIDATES** | OPEN | 複驗紅隊候選 R1 🎯 閒置查詢摘要重複兩次（畫面結構）、R2 橫幅宣稱位階為真資料、R3 🗂 原因句沿用 🎯；皆只分類，涉畫面須先線框；R7 後是否仍適用 NV。owner 客戶。NV |
| **DEC177-UI-DATA-FRESHNESS-OVERVIEW-V1** | OPEN | 已合併未驗收：首屏 A（DEC-190）與 B 預設收合（DEC-209，#1234 52b628e6）；Cloud deployed SHA／實機 NV，Work 增量驗收（WORK-UI2-CLOUD-DELTA）待。owner 客戶／Work。NV |
| **DEC177-FRESHNESS-IMPL-DECISION-SHEET** | OPEN | 裁示單 Q1=A／D-5(DEC-190)、Q6(DEC-209) 已裁；Q2、Q4、Q5、Q7 是否已裁未核；R6／R7 後以現行 🗂 規格為準。owner 客戶。NV |
| **UI2-1107-ACCEPTANCE-LEDGER** | OPEN | UI2-1107-ACCEPTANCE-LEDGER／Issue #1107 保留 OPEN：Gate1 部署 commit 與 Cloud 設定頁、Gate3 手機首屏（Cloud 實例）、Gate4 Reboot 前後與部署端 parquet 比對皆 NV；最終整體驗收時一次完成，現在不向客戶索取（DEC-211／DEC-234）。 |
| **BL-L2887** | OPEN | #1208 PR1 QA 低嚴重度殘留：shared/ttls.py:18 docstring 仍寫「經理人」；etf_render.py 弱勢度 docstring 殘留「淘汰不適任經理人」；etf_tab_ai.py AI prompt 句仍以經理人措辭（文案 owner ChatGPT）；Cloud 殘留 /tmp/st_cache/etf_manager_history.json NV。P3，再動該檔時處理。 |
| **BL-L2902** | OPEN | etf_tab_single._ERR_NAV_ALL_TRIED 常數無 caller 與 elif _is_active 不可達分支為死碼，被 TestGptFinalCopy 原始碼字串測試釘住；日後清理須同步改測試。P3，觸發＝再動該檔。 |
| **BL-L2930** | OPEN | A11Y-F1：導覽 radio 的 accessible name 為「● 」（::before content 被計入），螢幕閱讀器念成符號而非頁名；修法牽涉導覽 CSS 與符號載體（選中不只靠顏色），須 ChatGPT 簽核，觸發＝下一次動導覽。 |
| **BL-L2933** | OPEN | A11Y-F4：「尚未載入」與「尚未評估」兩措辭並存，是否統一須 ChatGPT 決定（文案凍結範圍，不得自行統一）。 |
| **BL-L2972** | OPEN | UI2-OFF-1：ui2_page／scenario／account／target_mode 被舊 session 或外部寫成未知值時 get_*_page_vm raise ValueError（Fail Loud）整頁崩潰；UI 路徑無法產生，不為此加降級畫面，若要友善降級屬新畫面須 ChatGPT 簽核（併 UI2-GAP-DIRTY-SESSION）。 |
| **BL-L2973** | OPEN | UI2-OFF-2：「檢查連線」理論最長約 32 秒，期間區塊內無忙碌提示；加 st.spinner 屬新增視覺元件，須線框草稿先行。未實測。 |
| **BL-L2985** | OPEN | UI2 N1 切頁後捲動位置未重置：降為 P2 已知限制（方案 A，不施工）；現無不需 JS 的緩解，UI2 零 JS 守衛不得以 JS 繞過；重啟條件＝使用者真實困擾顯著增加或提出可驗方案，另開 UX／安全 Gate。 |
| **BL-L3017** | OPEN | LOOKUP-MVP-G2F：G2F allowlist／UI2 接線／Visual Gate。Decision Gate。 |
| **BL-L3030** | OPEN | UI2-GAP-D2：日 K 日期僅 regex 檢查、不查曆法（如 2026-02-30），一行縱深防禦即可；待授權，不施工。 |
| **BL-L3031** | OPEN | UI2-GAP-D3：日 K 極端數值（巨大／極小有限正值）無範圍檢查；範圍屬 L0／業務決策，另案 Domain Gate。 |
| **BL-L3033** | OPEN | UI2-GAP-G6：INCOMPLETE_BAR 時卡片仍 OK、日 K 灰態，現為釘住的設計；是否改口徑待總管裁示。 |
| **BL-L3035** | OPEN | UI2-GAP-G8：FAKE 軸「資料」頁含真探測；待裁示，不施工。 |
| **BL-L3036** | OPEN | UI2-GAP-G9：FAKE 軸固定欄位無 FAKE 前綴；待裁示，不施工。 |
| **WORK-UI2-CLOUD-DELTA** | OPEN | WORK-UI2-CLOUD-DELTA：獨立 Work 唯讀檢查 Cloud Preview 部署版本可辨識性與 #1232 文案差額；Cloud deployed SHA 不可辨識時不得宣 PASS（標 NV），不得改 Cloud／Secrets；先以功能指紋（🗂「各項明細」）取證，最終驗收才請客戶貼非敏感欄位或核准 Reboot。 |
| **LEGACY-CHART-A-GREY-WORDING** | OPEN | LEGACY-CHART-A-GREY-WORDING：legacy 圖 A 灰字「讀不到（…壞檔…）」用詞不精確，新字串屬文案 Gate，或隨 Old UI 移除結案。 |
| **BL-L3087** | OPEN | UI2-RESID-DUP-FUTURE-PRIORITY：最新日重複＋未來日時優先走灰色「無法判定」而非 #1202 紅色專用句（無數字外洩）；建議補測試釘優先序（tests-only 候選），待 Decision Gate，無授權前不動。 |
| **BL-L3256** | OPEN | #1319 市場頁 L2 M11／M12 文字線框草稿已合併（docs-only）；客戶拍板與後續 UI 施工狀態 NV，未拍板不得寫 UI code。owner B。 |
| **P3-G05-TABLE-1** | OPEN | P3-G05-TABLE-1：持股列改真表格＋欄名中文化屬版面與 Copy 異動，須先出文字線框送客戶審批，目前不施工；「只有表頭」是否設計如此 NV。 |
| **R7-S10-RULES-WINDOW** | OPEN | R7-S10-RULES-WINDOW：研究視窗、正式買賣及配置規則／門檻／費稅／風控、樣本量與回測標準、通知渠道與部署；未核公式只研究觀察、不自動交易。owner GPT／客戶。 |
| **R7-S10-COPY** | OPEN | R7-S10-COPY：股票 58 原因碼＋19 標籤與空狀態 9 題已核（GPT c7479834491、客戶 A3 c7480644972），施工／驗收待續；R7 §10 第 5 點四句用詞（應有項目數／尚無法判定／資料適用範圍不符／有資料的分析段數）與已核詞不同，OPEN 不擇一不併詞（#1443 對映檔）。owner B1→GPT／P1。 |
| **R7-ALERT-HYSTERESIS-PARAMS** | OPEN | R7-ALERT-HYSTERESIS-PARAMS：提醒遲滯上下界、觸發／解除分門檻、連續兩次有效觀測、冷卻候選（一般 24h、機會 3 交易日、提前警戒 24h、配置 7 日曆日）；VIX 20/18 僅測試候選、不是正式風險門檻；校準候選不生效。owner GPT／客戶→B1。 |
| **R7-DEGRADE-L1L2-POPULATION** | OPEN | R7-DEGRADE-L1L2-POPULATION：功能級降級 L1／L2 判定母集與分界（必要／選備、次要／部分關鍵）未定；L0–L4 不是新 Data State，PARTIAL 非正式 State；經 Decision Gate 定義後才可顯示等級。owner GPT→B1／A1。 |
| **R7-ES-S5-CRON-EMPTY-NOTICE** | OPEN | R7-ES-S5-CRON-EMPTY-NOTICE：scripts/push_holdings_daily.py:160-166 _empty_notice 未分「未設定／缺分頁／空」；觸外送通知與 push_holdings 權責，維持不動，原 owner 提差額經裁示。 |
| **R7-S10-EVENT-ID-DEDUP** | OPEN | R7-S10-EVENT-ID-DEDUP：提醒事件 ID、去重與保存期（私值不外送）；逐規則核，外送／通知原 Gate 不變。owner 原→GPT。 |
| **R7-RETURN-KEYS-1426** | OPEN | R7-RETURN-KEYS-1426：客戶核准僅 ui2_ret_origin／ui2_keep_kbar_days／ui2_keep_target_mode／ui2_keep_lookup_text 四個 session 鍵；實作 #1438 已合併未驗收（同身分同 session、不入網址／持久化／log、登出清除、額外鍵負控）；含 R7-S10-LAYOUT-RETURN 各案版面／偏好機制。owner P1／D／O／G。 |
| **R7-THEME-NIT-OTHERPARAMS-PIN** | OPEN | R7-THEME 守衛補強 nit（#1435 已合併）：以 AST 釘「不讀其他網址參數」、「不回顯」檢查擴到全部 element、theme=非法時網址列保留原字串（若清除屬新決策走 Decision Gate）、_render_nav docstring 更正、css.py 舊註解（受保護 golden）。owner P1／D／O。 |
| **R7-4AX-PG-A** | HOLD | R7-4AX-PG-A：DatasetDateContract 程式碼待有 consumer 才做（AI2 裁量，非 GPT 要求暫緩）；不動 FRESHNESS_POLICY／registry／RIGHTS_VERIFIED_SOURCE_AVAILABLE。owner AI2。 |
| **R7-MOBILE-TOUCH-TARGET** | OPEN | R7-MOBILE-TOUCH-TARGET：手機觸控目標偏小（INFERENCE）：暗色開關約 32×18–20、期間 radio 約 57–61×22–26、查詢鈕約 54–58×40；真機觸控 NV；是否施工待 AI2；改動須過 DEC-137 source_hash 證據重生。 |
| **S1S3-S3** | HOLD | S1S3-S3：持股空狀態 S3 BLOCKED，卡 Old UI 凍結（§13 D2／§39.4）；load_portfolio_tallied 禁入 UI2；恢復條件＝Old UI 解凍裁示或 UI2 合法 tally 通道設計核准。owner AI2。 |
| **PS-APPEND-ONLY-R7-POINTER** | OPEN | PS-APPEND-ONLY-R7-POINTER（候選）：PROJECT_STATE 內 DEC-128／DEC-129 落盤段缺 R7 指標，候選於各段首加「歷史；現行讀 R7 §2／§3」，不改原文。owner AI2。 |
| **R7-NV-RATE-CREDIT** | OPEN | V1.1 八面向清單未列利率／信用；是否納入待 GPT／客戶確認，不自補（出處 R7 載體 §2、D1 c7499804112、P1 c7499751150）。owner：GPT／客戶。 |
| **R7-NV-ADJUST-COST** | OPEN | 配置調整成本口徑未核；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **R7-NV-CONTINUE-POINT** | OPEN | 「接續點」機制未核（漏讀／截斷／逾預算須明示 PARTIAL／NV 與接續點）；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **R7-NV-FOURLENS-MAP** | OPEN | 四 Lens 與各頁單一頁級分析的對應未定；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **UI2-1315-OPS-DOC** | OPEN | 持股本人操作文件 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md`：W-PROD（A1）改寫為現行操作文件後，本列改指現行文件；R-02 已由 DEC-233 收口，剩客戶回報步驟 1（部署版本）與步驟 8（畫面狀態字樣）（#1199 c7448983423）。 |
| **BP-DR-11** | OPEN | NV：補入 VN-19：1.0 僅兩種事件（資料異常、系統風險上限變化），四層觸發與推播範圍待 2.0 裁示；與 R7 §8 對照 NV。 |
| **VN1-C-HYSTERESIS** | OPEN | NV：AUD-L7 補註：市場狀態 hysteresis／persistence 亦屬送 Decision Gate 候選，非僅推播 cooldown；R7 §8 僅涵蓋提醒。 |
| **P1R-P6-WF-TWO-SCALES** | OPEN | NV：確認 R7 持有頁沿 DEC-017：兩套刻度須常駐揭露、非摺疊；否則請客戶裁示。 |
| **P1R-P5-WF-SCREEN-COND** | OPEN | NV：確認 R7 標的頁是否沿 DEC-107 預設展開；如要改須客戶拍板。（NV） |
| **FUI-STAGE-J** | OPEN | NV：NUI2-REMOVAL-GATE 補：六條件齊備才可提出；含 T21 個股買賣語意保留／退場題送客戶 Gate。 |
| **NUI2-REALFEED-ACCEPTANCE-OPEN** | OPEN | NV：FUI-STAGE-I 補：shadow 不等於 C5，真機、Cloud 實機、Aggregator 同源 A-T11 未過前不得宣稱 C5 通過。 |
| **NUI2-VIEWPORT-NON-CHROMIUM-UNVERIFIED** | OPEN | NV：NUI2-ACC-REAL-DEVICE 補：含 Safari／Firefox／螢幕閱讀器，實作組不得宣稱已驗。 |
| **BL-L1432** | OPEN | NV：在 NUI2-TESTS-PENDING-UI-CORRECTION 註明：兩軸分離（DEC-130）與 check_axis_separation 守衛不隨 R7 取代而退場。 |
| **NUI2-EXEC-SPEC-UNCOVERED-DETAILS** | OPEN | NV：併 UIM-INVENTORY／R7 對映：W-9、W-2/5/6/8、冷啟動灰色說明、DEC-117 Q6 逐字約束須逐項確認承接或客戶裁示作廢。（NV） |
| **NUI2-BRANCH-RETENTION-1107** | OPEN | docs/newui2-data-page-trend-onebrain-pdf-20261106、docs/newui2-hold-w11-draft-20261105、docs/newui2-top-five-nav-wireframe-gate-20261107 暫時全部保留不刪、不建 archive tag；data、v2、claude/stock-dashboard-handoff-g9dtm0 必留；未經客戶另行裁示不視為解除（DEC-186／DEC-187 fence D；日後可建 tag 依 DEC-012）。與 I1144-BRANCH-CLEANUP 並存。；併入 BR-CLEANUP：遠端分支 docs/newui2-data-page-trend-onebrain-pdf-20261106、docs/newui2-hold-w11-draft-20261105、docs/newui2-top-five-nav-wireframe-gate-20261107 暫時全部保留、不建 archive tag；data、v2、claude/stock-dashboard-handoff-g9dtm0 必留；未經客戶另裁不視為解除（DEC-186／187、DEC-147）。 |
| **NUI2-TOPNAV-REAL-DEVICE-VERIFY** | OPEN | (NV)｜iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset 皆未驗，未驗前不得宣稱；只能在最終導航（R6 起上方五格）上驗，併最終整體驗收，現在不向客戶索取（DEC-211／DEC-234）。可併入 NUI2-ACC-REAL-DEVICE。；NV：併入 NUI2-ACC-REAL-DEVICE：NV 項含 iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset；未驗前不得宣稱；只在最終導航上做（併最終整體驗收，DEC-234）。 |
| **BL-L1582** | OPEN | NV：於 NUI2-TESTS-PENDING-UI-CORRECTION 補：T_new_3／T_new_7／T_new_8 仍為 strict xfail，須由 R7 資料與設定頁／我的頁承接或經客戶裁示移除；承接時保留「Level 3 預設收合＋secret／traceback 不上畫面」與「Data State 與 Capability 分欄」不變式；禁 xfail／skip 隱藏。NV |
| **BL-L1585** | OPEN | NV：併入上條 NUI2-TESTS-PENDING-UI-CORRECTION（T_new_7 桌機 Account Area 斷言是否隨 R7 五頁導覽作廢，須明文處置）。NV |
| **NUI2-P2-SKIP-NO-CONTENT-GUARD** | OPEN | NV：NUI2-RENDER-SKIP-CONTENT-GUARD｜OPEN(P3)｜render_sections(skip=) 已用於多頁，無內容層守衛可偵測濫用 skip 隱藏 L1 區塊；R7 頁面落地時評估補測。NV |
| **NUI2-P6-VOCAB-VS-CAPABILITY-TEXT** | OPEN | NV：併入 NUI2-DATA-HEALTH-FIELD-GAPS 或 R7 資料與設定頁施工條文：Capability 欄用「接線」類字樣前，須對 ENGINEERING_VOCAB 做範圍性 allowlist（僅限該欄，不全域放寬、不刪守衛、附 mutation）。NV |
| **DEC178-QB1-ACTIVE-CONTRACT-FOUR-PAGES** | OPEN | 新增 P3 OPEN：Active Contract 正文與 tests/test_ui2_active_contract_docs.py 仍釘『四頁』標題與客戶原文 fence sha256，與 R7 五頁不一致；任何放寬／改動守衛或 Active Contract 須客戶裁示，AI 不得自行放寬；有任務碰到才提 A／B／C 方案。NV 未重核測試全文。 |
| **A11Y-F2** | OPEN | 併入 R7-MOBILE-TOUCH-TARGET：🎯 模式 radio 分段切換實測 31px（即時查一檔）／33px（市場精選）<44px 觸控目標；改高度屬版面異動，須先出線框草稿、ChatGPT 簽核；NV 真機。 |

## 5. 舊 UI、搬遷與治理清理

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C4-FU** | OPEN | AUD-C4 後續 6 項：N4 斜率浮點無容差；N5 季數敘述過時（舊 UI caption、loader docstring）；N6 forward_test cohort 方法不連續須揭露（凍結檔不得改寫）；N7 YoY 錨點可能錨在較舊季；N8 基期極小 YoY 極端；N9 YoY 下界。owner：總管；N5 caption／N8 屬舊 UI 需另題。 |
| **AUD-C15** | OPEN | recalibrate_macro.yml 2026-10-01 run 失敗、auto/recalibrate-20261001 孤兒分支無 PR、data branch 每日 force 覆蓋無回退版本；分支刪除須客戶裁示（2026-10-09 裁示不得自主）。owner：客戶。與 DH-CALIB-CRON 併看。 |
| **AUD-C22** | OPEN | regime 仍可讀自未蓋章／舊版本檔（macro_state.json 舊 UI 檔），並流到新頁；戰情室不可用時舊檔損毀會讓 ⑤ 灰變紅；AI 問答 provenance.as_of 用上限檔時間戳。DR 管上限不管 regime，待判是否屬裁示範圍。owner：總管。 |
| **BL-MIGRATE-1** | OPEN | 舊 HANDOFF 分支（claude/stock-dashboard-handoff-g9dtm0）§4 待辦91列、§5 卡住42列、§6 等你答25題及 Z6x-a1～e 持股／觀察清單寫入功能批次（DEC-021，實作未開始）尚未遷入；逐項判定 open／closed 後遷入並移除，遷移時整段照搬不逐 ID 篩選。owner：總管；出處 DEC-011。 |
| **CV1-DR-02** | OPEN | QA 分級 C 級（文件、交接本）「自驗，不派稽核」是否仍適用，與 PROJECT_RULES 規則5/4 有張力；暫行取嚴，擇時送客戶。owner：客戶；出處 DEC-010／DEC-016。 |
| **CV1-DR-03** | OPEN | 2026-10-01 舊 UI 退場三關（並行觀察≥2週、先隱藏後刪檔預設不做）是否被 2026-10-13 正式切換路線取代；正式入口切換前送題。owner：客戶；出處 DEC-020。 |
| **CV1-RC-02** | OPEN | handoff 分支以 CLAUDE.md §-1.2／§-1.5.H 為依據，main 無此兩節；查 v2 分支 CLAUDE.md，確認前不升格。owner：總管。 |
| **B2-FU-4** | OPEN | 測試缺口：oauth_csrf_enforce=false 下 MAC 不符分支 _clear_query_keep_sheet(_got_sheet if _ok else '') 的 _ok 閘門無測試（突變存活）；下次動該檔時補。owner：總管。 |
| **BP-DR-02** | OPEN | handoff 分支「UI 目標架構（V3）」永久排除條款在 DEC-054／056 後是否仍有效；總管推薦：與 DEC-054 衝突的「買賣建議不落地」視為被取代，保留「AI 自生目標價不落地」與 DEC-022 再平衡限制。owner：客戶。 |
| **VN1-C-DERIVED-INVENTORY** | OPEN | computed／derived datasets 持久化 inventory（可重建 vs 不可重建界線，PROJECT_RULES 39.3）；送 Decision Gate。owner：客戶。 |
| **VN1-MT-SSOT-ATR** | GATE | VN1-MT-SSOT-ATR：ATR 停損常數多套（皆 1.5）；選定唯一定義屬投資語意，須客戶 Decision Gate 附推薦方案後才動；未裁示前不改。 |
| **VN1-MT-SSOT-FAKEOUT** | GATE | VN1-MT-SSOT-FAKEOUT：fakeout 定義分裂（FAKEOUT_VOL_RATIO 無讀取者、detect_false_breakout_v4 另有定義）；定義須客戶 Gate，未裁示不動。 |
| **VN1-MT-SSOT-TIMESTOP** | GATE | VN1-MT-SSOT-TIMESTOP：時間停損未實作且常數兩組重複 0 讀取；實作＝改投資語意，須客戶 Gate。 |
| **VN1-MT-SSOT-MA** | OPEN | VN1-MT-SSOT-MA：MA5/MA100 無 SSOT（page_inspect.MA_FAST_NO_SSOT 等）；內部 SSOT 整併，有任務碰到時處理，不構成動工授權。 |
| **VN1-MT-SSOT-POSITION** | GATE | VN1-MT-SSOT-POSITION：持股水位多套口徑（get_allocation、market_alert_banner、check_macro_veto、portfolio_exposure、posture_range）；改口徑須客戶 Gate。 |
| **VN1-MT-SSOT-ADL-LABEL** | OPEN | VN1-MT-SSOT-ADL-LABEL：ADL 實為 ^TWII 推估卻標「漲跌家數比」，失敗訊息仍寫 MI_INDEX（§1 標示疑慮）；改標示依 DEC-003 判斷。 |
| **VN1-MT-SSOT-ISM** | OPEN | VN1-MT-SSOT-ISM：session ism_pmi 實為台灣 CIER PMI，_EDU_KEY 導到美國 ISM 教學，fetch_ism_pmi 無 caller；標示／SSOT 錯置待修。 |
| **VN1-MT-SSOT-MACRO-FWD** | OPEN | VN1-MT-SSOT-MACRO-FWD：總經前進式驗證只寫不讀（load_signals／evaluate_rows／summarise 0 production caller）；接讀屬新功能，待指派。 |
| **VN1-MT-SSOT-EDU-CLAIM** | OPEN | VN1-MT-SSOT-EDU-CLAIM：教學頁宣稱 FRED DGS2/DGS3MO/M2SL/WALCL/UNRATE/PPIACO 無資料流、logistic 衰退機率無 caller、MACRO_THRESHOLDS 數項 0 讀取（§1 文件不實）；須修文件或補資料流。 |
| **BR-CLEANUP** | GATE | BR-CLEANUP：遠端 branch 一次清理屬不可逆治理動作，須客戶裁示；stock-dashboard-handoff-g9dtm0 與 v2 兩分支維持不得刪除，刪前須非作者差異盤點＋刪除授權（#1354 已入庫 DL-f1-s* 104 列）。 |
| **DH-NONUTF8-PRINT** | OPEN | DH-NONUTF8-PRINT：stdout 非 UTF-8 時既有中文 print 可能拋 UnicodeEncodeError（macro_core except 分支、weekly_review_service）；既有風險，隨動該檔處理。 |
| **GOV-RULES-TABLE-PROMPT** | OPEN | GOV-RULES-TABLE-PROMPT：「表格優先」與「提示語附建議模型＋Effort」兩條使用者操作規則僅在 PROJECT_STATE §32.2，未進 PROJECT_RULES.md（第15節第2點）；待指派補入。 |
| **AB1-SNAPSHOT-TS-FORMAT-SSOT** | OPEN | AB1-SNAPSHOT-TS-FORMAT-SSOT：builder 內 snapshot_ts 格式為 macro_state_locker._TIMESTAMP_FMT 複本，宜抽 SSOT；低優先觀察項。 |
| **XV-C02** | OPEN | XV-C02：無上市／上櫃判定 SSOT，≥8 份試誤實作規則不同（連帶 XV-C13b 轉市股）（MED，內部技術 Gate）。 |
| **XV-C01** | OPEN | XV-C01：判型雙 SSOT（L0 dividend_station_thresholds vs L2 asset_lag.classify_asset_kind），💼 與 🎯 對同輸入判不同種類（MED）。 |
| **P2R-P4-CHARTA-GUARD-DECIMAL** | OPEN | 圖 A 守衛補小數 close golden（如 22013.47），使「指數值四捨五入到百位」變異轉紅；測試檔 tests/test_p4_2_market_charts.py 仍在 main。owner：測試組；出處 PR #987 QA。 |
| **P2R-P4-CHARTA-GUARD-INTERPOLATE** | OPEN | 圖 A 守衛補「interpolate 不得出現」斷言，使改 monotone 的變異轉紅。出處 PR #987 QA。 |
| **P2R-P4-CHARTA-GUARD-FONT** | OPEN | 圖例守衛補 labelFontSize 下限斷言（6px 變異應轉紅）。出處 PR #987 QA。 |
| **FUI-UNAVAILABLE-KIND-RENAME** | OPEN | NV：compact unavailable kind 改名 unwired 並同步 Presentation §6 與 tests/ui_v2/test_compact；src/ui_v2/compact.py 仍有 unavailable。屬舊 Legacy UI，隨 Legacy 退場可能不適用。 |
| **FUI-OLD-UI-ACTION-SEMANTICS** | GATE | 舊 UI 個股買賣語意（停利停損、目標價、部位大小、統一判決、型態目標價；T21／T22）保留或正式退場＝客戶 Gate，屆時送題。 |
| **FUI-RULE-ID-SPEC** | OPEN | Rule Registry：為既有 SSOT 門檻建 rule id（命名、版本、effective_from）屬新規格，禁編造；客戶可見命名先出草稿。 |
| **TEST-UIM-MARKET-HERO-DIRECTION-PREEXISTING** | OPEN | NV：該測試已改以 monkeypatch 釘死 L3 歷史；同檔其餘讀 live data_cache 的測試是否同型脆弱未盤點。P2。 |
| **MKT-RB-NAMING-CAISEN-ALIAS** | OPEN | pattern_targets 保留人名羅馬拼音舊函式名 alias（Legacy／Old UI）；有任務碰到時移除。P3。 |
| **MKT-RB-NAMING-GUARD** | GATE | 尚無自動化守衛禁止 production 出現人名；通用守衛需客戶提供名單或同意讀法，不得自創黑名單。依賴 NAMING-SCOPE。DEC-125。 |
| **I1140-OHLC-GUARD** | OPEN | with_ohlc=True 路徑 view.close 未套卡片價格守衛；該路徑接線或有實際錯誤時處理。owner 總管。 |
| **I1140-REGIME-SET-EQ** | OPEN | 四份 regime 集合（REGIME_LIGHT／REGIME_LABEL／STATE_WORDS_LATIN／_REGIME_EN）無等式守衛；併 A3 測試規格。owner 總管。 |
| **I1140-C12-PATH-NOT-EXHAUSTIVE** | OPEN | #1141 影響路徑僅兩組 grep，未窮舉舊 UI 顯示點；有任務動到舊 UI 顯示點時重查，不列阻塞。NV owner 總管。 |
| **I1144-BRANCH-CLEANUP** | HOLD | 遠端 branch 清理僅候選非刪除授權；origin/claude/stock-dashboard-handoff-g9dtm0（1510f3f0）與 origin/v2（130f246b）不得刪除。owner 客戶逐批授權。 |
| **REORG3C-DLF1S8-ROW** | OPEN | DL-f1-s8 無正本定義列（僅被 BACKLOG、DECISIONS、shared/lamp_direction_thresholds.py 等引用）；須查 2026-10-16 前 HANDOFF 歷史補正定義與狀態。owner 總管。NV；REORG3C-DLF1S8-ROW：入庫已由 #1354（1b873ef6）完成；NV 項與 M1B−M2 腿重啟評估仍未結，待 AI2 確認。 |
| **REORG3C-Q5-GATE** | GATE | DEC-173 Q5＝暫不執行（不得拆分 CLAUDE.md §-1.5 判定本文）；待客戶裁示，Token 基準未實測不得當 Q5 結論。owner 客戶。 |
| **DEC175-CLEANUP-DEFER** | HOLD | Actions Runs／Artifacts 與舊 UI／死碼清理延後；新 UI 與資料 Gate、cutover／rollback 驗收後再評估；刪除不可逆須客戶逐批授權；Old UI Removal Gate 仍有效。owner 客戶。 |
| **DEC178-QB3-ROUTING-GAPS** | OPEN | PROJECT_RULES §34 路由缺口候選（無一般實作 AI 列、「非作者」層級未界定、A／C 重疊判準、A／B／C 代號同名）；P3，改須 PR＋非作者 QA；PROJECT_RULES 已改版是否仍適用 NV。owner 總管。NV |
| **DEC180-LEGACY-PROXY-OBSERVATIONS-P1-P9** | OPEN | DEC180-LEGACY-PROXY：舊 UI 資料問題觀察 P1～P9（proxy 解析器不一致、繞過 proxy_helper、import 時綁定、失敗被 cache、NAS host 印出、3.11 vs 3.14 等）僅登記；P3，無實際 bug 觸發不動，隨 Old UI 退場評估。 |
| **BR-RULE-RECONCILE** | HOLD | BR-RULE-RECONCILE：分支刪除程序（DEC-012、DEC-147 第4點、PROJECT_RULES 刪除前重查）並存之殘留衝突，僅在真有分支擬實際刪除時才提出（附推薦）；刪除未授權，逐批核准（RR1206-CARD-8）。 |
| **OLDUIFIRST-DEC-GAP** | OPEN | OLDUIFIRST-DEC-GAP：Old UI First 治理文件（PR #1087）在 DECISIONS 無對應 DEC 與客戶逐字原文；只記證據缺口，不替客戶補寫、不升格為核准；待客戶提供原文或另行裁示。NV |
| **B-PREVIEW-VERSION-DEFER** | HOLD | B-PREVIEW-VERSION-DEFER：🗂「程式版本」列因需放寬 G4B 而暫緩（總管 #7033108095）；trigger＝Cloud 有已驗證部署版本證據／受核准 immutable build identity 且可可靠傳至 runtime；不得 L5 自讀 .git、GitHub API 查 main、硬編 SHA、憑 branch 推算；Work 只能以功能指紋判版本，不冒充 SHA。 |
| **O1-1313-NB-1** | OPEN | #1313 移植（RR1206-PORT-1313）時併補：OHLC raw 16／17 位、STALE 收盤＋OHLC OK、OHL 範圍三項測試缺口；「候選」措辭 8 處與 DEC-229 漏記 IndexOhlcRow 欄；證據檔 README／git_sha／PNG 守衛。owner B1。 |
| **BL-L3275** | OPEN | data_cache/NOTICE.md 守衛詞表存活突變缺口（版本變體、SPDX、「依資料提供機關指定方式顯名」）；建議改以 NOTICE 全文 pin／允許句白名單取代黑名單；非阻擋。 |
| **O1-1320-NB-1** | OPEN | O1-1320 非阻擋建議：AGG 守衛放寬變異（startswith／"aggregator" in rel）負控、_SKIP_ANYWHERE 常數內容斷言、別名／find_spec／pkgutil 等未載繞過與硬編碼脆弱點、LENS any-segment vs last-segment 負控。 |
| **O1-1323-NB-1** | OPEN | O1-1323 非阻擋建議：守衛抓不到以腳本路徑啟動的命令字串（只認 -m）；forkpty／startfile／posix_spawnp 無負控；builtins.eval、p=os 別名、os.__dict__.get、pty.spawn 等繞過未列設計上限；測試 docstring 措辭 nit（O1-1317-NB-2 殘餘）。 |
| **GOV-B3-D1** | OPEN | GOV-B3-D1：PROJECT_RULES 37.2／37.1「簡單任務總管直接施工、複雜才派子 Agent」分界未定；須客戶或 AI2 裁示。Decision Required。 |
| **GOV-B3-D3** | OPEN | NV：#1454 改寫 PROJECT_RULES 後，38.2／38.4／38.6／38.7 與 41·8.1／8.5 的原列敘述是否仍適用，待 #1454 合併後依現行本文重核；非阻斷。 |
| **GOV-B3-D4** | OPEN | GOV-B3-D4：根目錄 ARCHIVED_FEATURES.md 與 docs/ARCHIVED_FEATURES.md 對 v3 §01-2「自稱 Archive 檔」之關係未查證（NV）；GC 不得據此動工。 |
| **GOV-B3-D8** | OPEN | GOV-B3-D8 殘餘：第 8 節第 3 點「治理文件」vs 原「四檔」、序言 provenance DEC 引用 evidence audit；DEC-177 Q2、Q4～Q7 回覆 NV（Q1 由 DEC-190 答）。§24.1 與 19.2／§30 已由 #1360 結案。 |
| **GOV-B3-D9** | OPEN | GOV-B3-D9：vnext 必讀仍指 Legacy Presentation Contract、20.2 十五欄／21.5 五欄並存、16.4 三停手條件未升第 4 節、36.4「專案 AI O」身分、PC21 突變測試落點、第 18 節「未被取代」僅關鍵字法；NV。 |
| **DATACONTRACT-PMI-RANGE** | GATE | DATACONTRACT-PMI-RANGE：PMI 值域 SSOT [30,70] vs scripts/update_macro_history 內聯 [20,80]；門檻差異屬 Decision Gate 候選，客戶裁示後才改，本階段不改任何值。owner B1。 |
| **S1S3-S1** | OPEN | 持股授權後所有列被丟棄時顯示「部分資料列格式不合」與 Q3 語意不符；客戶已核方案 X（#1199 c7498997731；僅限 S1；三組具名守衛 base 更新須雙非作者驗收與負控），實作 #1451（P1）待 Merge Gate；S2＝GPT、S3＝AI2 自主研究，原 HOLD 不解除。 |
| **CI-SLOW-TESTS-MAPPING** | OPEN | CI-SLOW-TESTS-MAPPING：pr-check.yml 的 slow-tests 為 continue-on-error:true（informational）；PROJECT_RULES 36.4「五項 CI」是否含 Slow AppTest 未驗證；查證前不改 36.4。owner AI2。 |
| **GOV-ASK-BOUNDARY-REF-41** | OPEN | GOV-ASK-BOUNDARY-REF-41：PROJECT_RULES 41·8.1／8.5 再次內嵌請示白名單，為第三處邊界定義；已裁 B 案（§4 表與 38.2 各為一層唯一本文並互引），41 節引用化待後續 governance 批處理，不先改。owner C1。 |
| **GOV-PINNED-ANCHOR-R1** | OPEN | #1455 封存守衛 PINNED 清單與測試檔本身無外部錨點：同 PR 可同時改清單與封存檔通過；緩解＝觸及既有 145 項的 diff 須另有授權＋非作者驗收（G1 c7499882113；owner C1 線）。 |
| **GOV-PINNED-ANCHOR-R2** | OPEN | #1455 封存守衛未釘 BEGIN 標頭除 id／sha 外欄位（src／base／lines）與區塊外文字；可選補強＝整行標頭一併釘入 PINNED（G1 c7499882113；owner C1 線）。 |
| **GOV-PINNED-ANCHOR-R3** | OPEN | #1455 封存守衛以 read_text 讀取，CRLF／LF 互換不可見；可選補強＝以 bytes 讀取（G1 c7499882113；owner C1 線）。 |
| **GOV-REF-36-6-7** | OPEN | 承接 #1450 保留的 PROJECT_RULES 36.6／36.7 單句引用：狀態詞 OPEN／HOLD／GATE 與 READY／ACTIVE／WAIT／HOLD 的定義只在 36.6／36.7，本檔只引用；W-GOV 合併後如改節號，依現行本文更新。 |
| **BL-L66** | OPEN | NV：BL_new 標頭補一行：新增條目須標 P0／P1／P2（PROJECT_RULES 第23節），並註明規格／需求 ID；或同步修正 PROJECT_RULES 23.1 的落地引用。NV 是否另有承接。 |
| **BL-L202** | OPEN | 併入 BL-MIGRATE-1 或 UIM-REMOVAL-GATE：SA-only 部署在舊頁下架後無編輯入口，下架前須向客戶送題（附推薦），目前暫不送。 |
| **NAV1-DEFAULT-MISSING-CAPABILITIES** | OPEN | 併入 UIM-INVENTORY：須額外對映「預設模式取不到、僅 legacy=1 可達」六項：今天頁、憑什麼（資料體檢＋AI 問答）、工具箱（資料診斷）、組合管理 CRUD、ETF 分頁、總經深度（板塊資金潮汐、產業熱力圖）；任一未對映或未經客戶確認不承接，不得過 UIM-REMOVAL-GATE。 |
| **XV-OLDUI-AI-CARD-HOLD** | OPEN | 併入 UIM-REMOVAL-GATE 殘留缺陷清單：舊 UI etf_tab_dividend_station::_render_ai_summary 外幣／資料不足仍輸出「續抱」（錯誤結論）；舊 UI 保留期間若有任務碰到須先停手請示客戶是否例外修正，移除前不得續留。 |
| **XV-ETFSMART-SUFFIX** | OPEN | NV：若保留註冊簿，補一句修法：先 .TWO 再 .TW；舊 UI 移除則可免。 |
| **P5-CHIP-KIND-NAMES** | OPEN | NV：保證 Legacy _target_blocks 的 guard_chip 誤用併入 UIM-REMOVAL-GATE 殘留清單，或確認隨舊 UI 一併消失。 |
| **P1R-PHASE2-HELPER-TEST-MIGRATION** | OPEN | NV：若無其他列承接，登記：舊 UI 測試強斷言（資訊守恆）併各批，T23 依 CV1-DR-12 處置。（NV） |
| **ME-WATCHLIST-EMPTY-COUNT** | OPEN | NV：可忽略若 UIM-REMOVAL-GATE 涵蓋「None 畫 0」類殘留；否則併入。 |
| **DEC178-QB2-MUTATION-SCRATCH-ONLY** | OPEN | NV：若要保留：併入 PROJECT_RULES 突變測試段一句『mutation 驗證一律在臨時副本；還原後以 git status／diff 驗乾淨』；否則標明接受遺失。NV 未搜尋 .claude/agents。 |
| **DEC178-QB3-LAST-EDIT-NO-QA** | OPEN | NV：同 2582：併入 PROJECT_RULES 非作者 QA 段或標明接受遺失。 |
| **REORG3C-REF-SYNC** | OPEN | NV：若引用仍懸空：保留 P2 OPEN『PROJECT_RULES／DECISIONS／docs/vnext 歷史引用同步』，改 PROJECT_RULES／DECISIONS 前先請客戶確認範圍。 |
| **BL-L3516** | OPEN | XV-OLDUI-AI-CARD-HOLD｜GATE｜舊 UI ETF 股息站 AI 總結卡（_render_ai_summary）在外幣或資料不足時仍輸出「續抱、定期定額即可」之錯誤結論；舊 UI 凍結，是否例外修正須請示客戶（附推薦方案）；登記非動工授權。NV 是否已修。 |
| **A-FIX-CONTINUITY** | OPEN | NV：治理守則：已授權且影響功能／正確性／安全的舊修復繼續收尾；無合併 QA 憑證者不得標 DONE，不得擅自 close／suspend 遺失舊工作。（NV 是否已在 PROJECT_RULES 以他詞存在，若有則可刪） |

## 6. CI、測試、安全與工程維護

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **PQ-C4-2** | OPEN | prescreen「三率三升」現為累計對累計，市場慣例常指單季；總管未給推薦；待客戶裁示是否改單季（屬業務定義）。owner：客戶；出處 AUD-C4-3UP。 |
| **AUD-C9** | OPEN | news_fetcher SYSTEMIC_RISK_KEYWORDS 以子字串命中（war⊂software、rout⊂router、default），誤灌五桶 news_systemic 燈；單一安全修法（詞界比對）可自主排入；改關鍵字清單涉語意須另裁。owner：總管。 |
| **AUD-C11** | OPEN | 選股網 cron 與四支 cron 直推 main 為裸 git push，無 concurrency／rebase／retry；需第二組驗證後自主排入。owner：總管。 |
| **AUD-C18** | OPEN | allocation VIX 否決權與三環第一環讀 session 原值、不看 freshness（一個月前 VIX=36 仍生效）；位置未核對，待第二組驗證，判斷是否僅 freshness 接線。owner：總管；出處 AUD-C6/C7 附帶發現。 |
| **AUD-C14** | OPEN | scoring_engine.calc_revenue_yoy_score／calc_rs_score／calc_chip_score 缺資料回 50（假中性）；calc_rs_score 以 iloc 位置對齊非日期。改「無法判定」會改變評分輸出，動工前先判；違 Fail Loud。owner：總管；出處 Audit。 |
| **AUD-C16** | OPEN | M1B 校準殘留：(a)monthly_publication_due lag=27 僅一觀測點，校準可能提前≤1 交易日（需客戶裁示 grace／t+1）；(b)_enrich_with_finmind tz-aware TypeError 被吞成整欄 NaN；(c)兩校準腳本 gap_prev 算法不一致。owner：客戶(a)／總管(b)(c)。 |
| **AUD-C20** | OPEN | 曝險取整為 banker's rounding（65→60、75→80），改取整法會改數字，待判；位置未核對。owner：總管；1 組驗證。 |
| **AUD-C24** | OPEN | _write_state_lock 的 os.replace 失敗可能留 .tmp 檔（既有行為），可自主排入。owner：總管。 |
| **AUD-C25** | OPEN | 雙寫回滾路徑：KeyboardInterrupt／SystemExit＋回滾失敗被包成 RuntimeError，報告以型別名稱比對而非 isinstance；可自主排入。owner：總管。 |
| **AUD-C26** | OPEN | N2 兩道防線（揭露存在／時間戳相符）重疊且缺兩次讀取競態測試；補測試或收斂防線。owner：總管。 |
| **AUD-C27** | OPEN | 新檔格式錯誤時 ⑤ 顯紅、① 顯灰，狀態色不一致（Fail Loud 灰／紅分離）；待判是否統一。owner：總管。 |
| **AUD-L1** | OPEN | 選股初篩四項 AND 一票否決造成 Track B 誤殺；篩選規則屬業務語意，待第二組驗證後判。owner：總管；僅登記。 |
| **AUD-L2** | OPEN | fundamental_screener_service 的 eps_high 以絕對 EPS 為因子（因子語意待判）。owner：總管；僅登記。 |
| **AUD-L3** | OPEN | 缺貨掃描只看 EPS 前 50（待判）。owner：總管；僅登記。 |
| **AUD-L5** | OPEN | forward_test 個股價格報酬 vs 0050 含息報酬不對稱（含息屬業務語意，須送客戶；不得改寫凍結檔 picks.parquet）。owner：客戶。 |
| **AUD-L7** | OPEN | 每日推播無 dedup／cooldown／狀態（待判）。owner：總管。 |
| **AUD-L8** | OPEN | 推播與新頁「建議持股」兩套邏輯（與 AUD-C3 相關，待判）。owner：總管。 |
| **VN-29** | OPEN | Decision Review 事後檢討決策，依賴 VN-27。owner：客戶指派。 |
| **B1-FU-3** | OPEN | cookie 綁定殘留風險（自訂網域／純 HTTP 如 NAS 可注入 cookie、同源 XSS）；建議客戶自 Streamlit secrets 移除閒置 [gcp_service_account]（附推薦：移除）。owner：客戶動作；與 VN1-G3-FU-1 併看。 |
| **B2-FU-1** | OPEN | 1.0-B2 靜默恢復登入在 Streamlit Cloud 真瀏覽器驗證（iframe top-navigation、replaceState 上一頁、prompt=none 回應含無 refresh_token／多帳號、約1小時逾時灰卡）；依 docs/OAUTH_SETUP.md 清單由客戶實測，結果決定 VN1-Q2 是否退回 A。owner：客戶動作。 |
| **VN1-C-REGIME-RESOLVER** | OPEN | Regime／Market State／Conflict Resolver（市場狀態衝突仲裁），關聯 VN-23、AUD-C10 方向相反無仲裁；送 Decision Gate；與 VN1-MT-TREND-DEF 不合併。owner：客戶。 |
| **VN1-C-PANDAS31-AUDIT** | OPEN | pandas 3.1 production 相容性稽核（AI 提案）：3.1 改變 object 欄 .mean()，requirements 為 pandas>=2.0.0,<4.0.0 未排除 3.x，production 是否受影響未稽核；送客戶決定是否指派唯讀稽核，未經指派不改 code／requirements。owner：客戶。 |
| **DH-TEST-Z8-ALLOC-NARROW** | OPEN | DH-TEST-Z8-ALLOC-NARROW：test_batch_z8 rerun 測試 alloc 比對僅 3 欄，宜改逐欄相等（除 drivers／unevaluated_reason）；測試強度 NIT，低優先。 |
| **P1R-Z59-MARKDOWN-IT-DEP** | OPEN | P1R-Z59-MARKDOWN-IT-DEP：test_batch_z59 依賴 markdown-it-py，僅在 CI fast lane pip 行、不在 requirements.txt，只裝 requirements 的環境測試必紅；補進 requirements 或調整測試。 |
| **MKT-RB-NAMING-SCOPE** | GATE | A4 適用範圍：內部私有變數／測試檔名／過渡 alias 是否算 production 名稱（暫以使用者可見處為準，推論）；客戶確認後才決定 NAMING 列是否動工。DEC-125。 |
| **MKT-RB-NAMING-TESTS** | OPEN | test_mj_* 四個測試檔名帶 mj，依 A4 暫不算 production；待 NAMING-SCOPE 裁示。P3。 |
| **MKT-RB-NAMING-EPONYM** | GATE | 人名衍生通用方法名（Bollinger／Wilder／DuPont／Merrill Clock／Graham）是否納入 A4 去人名：撰寫組讀為業界通用術語（推論），請客戶確認。依賴 MKT-RB-NAMING-SCOPE。DEC-125。 |
| **BL-L2027** | OPEN | daily_data_fetchers 美元指數備援鏈 DX-Y.NYB→DX=F→UUP 無 source／is_proxy 標籤；顯示卡路徑是否擋 UUP NV。P3，無實際 bug 不動。 |
| **BL-L2089** | OPEN | TEST-DATE-DEP-1：已確認日期相依僅 test_d3e_mrev_fail_cache(#1128 已補釘 frozen_now)；全 repo 其他測試同類日期相依未掃；test_date_dep_boundaries 為作者端驗證，獨立 QA 待補(NV)。P3，無指派不動。 |
| **BL-L2102** | OPEN | frozen_now 補釘之獨立 QA 與其他測試檔日期相依掃描未做（無 libfaketime／freezegun）；無 bug 觸發不動。owner 總管。NV |
| **BL-L2110** | OPEN | signals.parquet 無禁讀測試，僅靠無 caller 防被當 live 判斷（低優先、INFERENCE）；無授權不動。owner 總管。 |
| **BL-L2139** | OPEN | src/services/__init__.py 急切 import 使 decision_digest_* 動態載入 streamlit／requests／pandas；是否改 lazy NV，未評估，無需求不動。owner 總管。NV |
| **I1144-CI-ENV-MAINT** | OPEN | ui2-browser 容器映像升級時 image tag、digest、playwright== pip pin 須一併更新；runner Ubuntu DNS 故障根因 NV；Fast/Slow 與 exit127 觀察併此條；無故障不動。owner 總管。NV |
| **I1144-DATA-STORAGE-DECISION** | GATE | 公開 repo 資料保存方式：方案 C 僅為優先研究方向，階段 3（原始層另存非公開）需新儲存／Secret 未授權；歷史改寫／改 repo 可見性不可逆須客戶拍板；歷史 Secret 掃描窮盡性 NV。owner 客戶。 |
| **DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM** | OPEN | tests/test_d6_diagnostic_no_secret_display.py 因每行程隨機元素 ID 含假秘密 4 字元片段而偶發紅燈（約 0.5～0.6%）；偵測器程式修復另批提案，rerun 通過不等於已修。owner 客戶授權。 |
| **DEC176-DPE7-1119-CHECKPOINT** | OPEN | update_fundamentals.yml 仍有裸 git push（DPE-7 維持 A 觀察）；11-19 檢查點已過，11-21 排程結果與是否改設計稿未核。owner 客戶。NV |
| **DEC178-QB2-MUTATION-SURVIVOR-DENOM** | OPEN | fundamental_screener_service 綜合分分母 len(_present) 改 max(len,2) 的 mutation 倖存，無測試擊殺（單因子情境可達，疑測試缺口）；未重跑。owner 總管。NV |
| **DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED** | OPEN | push_daily_signals.py／push_watchlist_signals.py 的 main() 無離線契約測試（P3 備選，僅手動觸發）；有 bug 或任務碰到再補。owner 總管。NV |
| **PANDAS-FLOOR-2-0-0-COMPAT-OBS** | OPEN | PANDAS-FLOOR-2-0-0-COMPAT-OBS：requirements 下限 pandas>=2.0.0，assert_frame_equal(check_exact) 於 2.0.0 對 object 浮點從未實測；P3 被動觀察，不憑文件提高下限，需有 Python 3.11＋pandas 2.0.0 環境才驗。 |
| **WORKFLOW-PAUSE-3-DATA** | HOLD | WORKFLOW-PAUSE-3-DATA：update_macro_history／update_sector_flow／update_macro_forward_test 三支資料 workflow 為客戶手動停用（DEC-185），恢復條件與時點、3 筆陳舊 queued Run 是否取消皆未裁示；重新啟用與取消 Run 未授權。NV：現行啟用狀態未重查。 |
| **BL-L2942** | OPEN | OB-1-D3：規則式摘要未揭露被省略的 Top-N 行動（coverage 有、摘要無），修法需新增詞彙與簽章變更，Gate-needed，owner 客戶裁示；任何動摘要詞彙或簽章時才處理，不自行施工。 |
| **O1-1318-NB-4** | OPEN | O1-1318 殘餘 nit：__post_init__ 一致性僅涵蓋四欄；unexpected fact state 為不可達死碼（M28）；非 date 之 as_of 丟裸 TypeError；自造突變測試不守 repo 檔。非阻擋，可不做。 |
| **GOV-B3-D6** | OPEN | GOV-B3-D6／D7／D12(b)：.py 註解與 docstring 約 402 行／192 檔、HANDOFF 歷史段、BACKLOG、workflow 註解、docs 的「CLAUDE.md §…」舊稱懸空；不改歷史／裁示檔，依 0.1／38.7 換算；僅 test_agent_definitions_guard 要求 .claude/agents 含「§-2」。另案。 |
| **FLAKY-P3-HOLDINGS-ID-HASH** | OPEN | 持股殼測試誤中 Streamlit 元件 id 雜湊（P2）：#1409／#1410／#1420／#1421 已修；客戶已核股票 A 方案（c7477616655：確認保留、不放寬）；#1420 D1／O1 PASS；殘餘缺口：形似元件 id 的可見 hash 未全修，登記追蹤；不得放寬斷言。 |
| **WF-DIRECT-GIT-PUSH** | OPEN | WF-DIRECT-GIT-PUSH：calibrate_health_weights／export_db／recalibrate_macro／update_forward_test／update_fundamentals／update_health_history 六支 workflow 仍含 git push；是否 DEC-172 所廢直推殘餘或受控例外 NV，逐支查證前不改規則或 workflow。owner AI2。 |
| **S1-COUNT-ALLTEXT** | OPEN | #1451 計數改為整頁所有元件文字（G1 SHOULD，不阻擋）；與 A1 `_is_loopback` 候選相同處理：`tests/test_official_market_day_service.py` 已有 parity 測試，不另立案。 |
| **XV-VALID-COUNT-INSUFFICIENT** | OPEN | XV-LOW-REGISTER 補列：XV-VALID-COUNT-INSUFFICIENT（有效判斷檔數須排除 ⬜＋契約漂移全部判不出列）；有任務碰到才處理。 |
| **XV-ASOF-LEN-UNREACHABLE** | OPEN | NV：XV-LOW-REGISTER 補一句：個股路徑接補值偵測前須先處理 price_asof_label 字樣超長（54>46）並補長度測試。（NV） |
| **BL-L2056-2059** | OPEN | NV：BL-L2062 補一句：重啟時另須處理 probe_finmind_monthrev（測試綁路徑）、probe_tw_sources（push 觸發），且驗收區分『YAML 不在 main』與『Actions UI 歷史項』。 |

## 7. 其他

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **DEC076-CONFIRM** | GATE | 待客戶確認兩項（①指標危險度口徑：現行 overall_verdict 為 worst-of，客戶描述可能是觸發計數；②⚡行動頁例示射程：swap／汰弱換強與 DEC-054 七種 Action、DEC-022 再平衡硬禁令界線，指回 CV1-FU-02／03）。C1′ 等 ①。維持 pending、與 C2 分開，未確認前不改口徑不改程式。owner：客戶；出處 DEC-076／DEC-080。 |
| **CV1-DR-06** | OPEN | Q-z39（9項明細放哪）、Q-z40（「▸詳細」預設收起／展開）、Q-z41（是否採舊分頁上限）是否已被 DEC-051／DEC-052 吸收未逐題宣告；須人工對照後向客戶確認，勿逕寫已裁示。owner：總管→客戶。 |
| **CV1-DR-07** | OPEN | S1-6_COMPLIANCE_COPY_GUIDE §6 待客戶確認清單（含「燈號可否留」）與 S2-PRD §7 拍板清單各題是否已有裁示；另組逐題核對、未答者送題（前提已因 DEC-054 改變）。owner：總管→客戶。 |
| **CV1-RC-01** | OPEN | 客戶2026-10-15 MSG1 產品方向候選（Core Decision＋Context Overlay、Track A/B、Structured Thesis、Decision Log、Live/Historical 分離、Event Level、Signal Families、Mobile 375px 等）；僅候選非 production rule，任何項施工前走 Decision Gate，不預設為 Batch 1（DEC-015）。owner：客戶。 |
| **CV1-RC-05** | OPEN | Q-z30＝B（解讀為9/21五個 fix(合規) commit 不帶入 main）題意靠對映；核對當時題目原文，僅歷史澄清。owner：總管。 |
| **CV1-RC-06** | OPEN | 台股資料 MCP server（mcp_server/）標「暫擱」語意與核准者未寫明；釐清現況，接入 production 依 DEC-009 走 Decision Gate。owner：總管；出處 #574。 |
| **CV1-FU-02** | OPEN | DEC-054 是否延伸至再平衡 Action（DEC-022 再平衡硬禁令保留）；部位層級「減碼」與投組層級再平衡界線未裁示；有再平衡相關 Action 施工需要時附推薦送題，裁示前不得以 DEC-054 推翻 DEC-022。與 DEC076-CONFIRM② 併看。owner：客戶。 |
| **CV1-FU-03** | OPEN | DEC-054 七種 Action 是否封閉清單，與 suggest_action 語彙（汰弱／強制停利／分批停利／暫停加碼／加碼 X%／巡航）如何對映未裁示；Action Layer 施工前送題，不得改寫現行推播語彙。owner：客戶。 |
| **CV1-FU-04** | OPEN | DEC-054 第4點稱 Thesis、Core Decision／Context Overlay 為既有護欄，但 repo 無其正式 DEC／規格；依 Thesis break 產生強 Action 無正式依據，施工前須先走 Decision Gate。owner：客戶。 |
| **CV1-FU-06** | OPEN | src/config/persona.py::TAIWAN_ADVISOR_PERSONA 第1條「請給出明確的動作與情緒形容」經 systemInstruction 注入多個 AI 出口，與 DEC-054 第2、6 點衝突；另案改前先出新舊樣張，不構成動工授權。owner：總管→客戶。 |
| **VN-05** | OPEN | 雙軌選股（Growth/Momentum＋Value/Mispricing）研究候選；改公式須 Gate G1／G5。owner：客戶。 |
| **VN-06** | OPEN | Core Decision＋Context Overlay 分層研究候選（Gate G1）。owner：客戶。 |
| **VN-07** | OPEN | 說明標的入選／未入選／被移除原因（Approved Backlog，須獨立 Batch 指派）。owner：客戶指派。 |
| **VN-08** | OPEN | Near Opportunity／Watchlist：接近條件標的與觀察清單，「接近」門檻須 Gate G1。owner：客戶。 |
| **VN-09** | OPEN | 方向性 Action 與生命週期（Gate G2、G1）；DEC-054 允許有證據的方向性 Action。owner：客戶。 |
| **VN-10** | OPEN | Action 方向與部位大小分開決定（Gate G3）。owner：客戶。 |
| **VN-13** | OPEN | 可由機器評估的 Thesis 研究候選（G1）；CV1-FU-04 缺正式規格。owner：客戶。 |
| **VN-14** | OPEN | Thesis 狀態 weakening／broken／not_evaluable 研究候選（G1、G2）。owner：客戶。 |
| **VN-18** | OPEN | 多源資料衝突處理與揭露（Correctness-Tech Debt；Gate G7?）。owner：總管。 |
| **VN-21** | OPEN | 事件→公司→Thesis→投組→Action 傳導鏈研究候選（G1、G2、G5?）。owner：客戶。 |
| **VN-22** | OPEN | 證據去重與因子分群避免重複計分研究候選（G1）。owner：客戶。 |
| **VN-23** | OPEN | Market Regime 作為 Context 非 Core 研究候選（G1）。owner：客戶。 |
| **VN-26** | OPEN | 替代候選與機會成本研究候選（G1、G3）。owner：客戶。 |
| **VN-27** | OPEN | Decision Log 記錄每次決策（Approved Backlog；儲存格式 G8?）。owner：客戶指派。 |
| **VN-28** | OPEN | User Override 使用者覆寫系統決策並留紀錄（G2）。owner：客戶指派。 |
| **VN-30** | OPEN | 規則、資料、Thesis 版本化（Correctness-Tech Debt；G8?）。owner：總管。 |
| **VN-31** | OPEN | 新規則 Shadow Mode 影子運行不進 production（G9）。owner：客戶。 |
| **VN-33** | OPEN | 產業／典範轉移雷達研究候選（G5、G1）。owner：客戶。 |
| **VN-34** | OPEN | 每日簡報與每週回顧（Approved Backlog；推播出口 G6?）。owner：客戶指派。 |
| **B2-FU-5** | OPEN | 1.0-B2 稽核 NIT：(a)已登入收到 consume 成功 error 回呼可能重綁 (b)構造 ?error= 清掉 gs (c)sync_silent_marker docstring 漏寫入者 (d)LoginRequiredError 記為 watchlist_error (e)強化構想 allowedOrigins／HKDF／revoke (f)死碼 _apply_active_sheet；有指派或 bug 才動。owner：總管。 |
| **UIA-14** | OPEN | 找標的選股結果卡 🟢 運作中但名稱與本益比都沒取得（部分失敗未揭露，Fail Loud）；改用「部分可用」態；根因符號未查證，施工前先確認修法單一。owner：總管；出處 BP-B0b。 |
| **UIA-FU-1** | OPEN | 共用 tab_macro_v2::overall_verdict 在「已嘗試更新但燈號全失敗」或「只有灰色代理列有值」時寫「尚未載入資料」，把失敗說成未載入；失敗與未載入分兩態，須另批指派。owner：總管。 |
| **UIA-FU-4** | OPEN | M1B 代理值有值且 N＝M 時 overall_verdict 仍印「五桶全綠」（分母是否計入／排除代理列屬 BP-DR-19）；待客戶裁示 BP-DR-19 後另批。owner：客戶。 |
| **VN1-C-APP-READY-AUDIT** | OPEN | App-ready architecture audit（客戶2026-10-19方向）：未來安全點才做，只 audit／research，不替換 Streamlit、不 refactor、不中斷主線；安全點時由客戶指派。owner：客戶。 |
| **VN1-MT-YIELD-CLI** | OPEN | 長天期公債殖利率＋景氣領先指標水位與方向（含方向組合、歷史泡沫案例比較）：30Y、美國／全球 CLI 不存在，^TNX 與 DGS10 不同源不得混源；改方向規則／新增取數源＝Decision Gate；歷史案例只作研究比較不得成門檻。owner：客戶。 |
| **DH-MACRO-FWD-ASOF** | OPEN | DH-MACRO-FWD-ASOF：inputs_as_of 標 ^TWII 當日但 jqavg/ad_ratio 為前一日（日期標示不實）；per-leg as_of 欄已由 C1 #913 落地，改 inputs_as_of 語意半仍未授權（需 bump schema）。 |
| **DH-FWD-RECON** | OPEN | DH-FWD-RECON：前進式驗證對帳——選股純價格報酬 vs 0050 含息（偏向 0050）、未處理減資分割、基準僅一年；待指派（DEC-025）。 |
| **DH-HEALTH-HISTORY** | OPEN | DH-HEALTH-HISTORY：健康度歷史機制存在、追蹤清單空、排程停用；是否啟用須客戶裁示，送題時附推薦方案。 |
| **DH-ETF-FFILL** | OPEN | DH-ETF-FFILL：ETF 價／報酬整張 ffill()，尾端 NaN 以前日收盤當現價、as_of 用今天（DEC-028/§1）；待指派。 |
| **DH-CALIB-CRON** | OPEN | DH-CALIB-CRON：季度校準 cron 在 BREADTH_PROXY_SCORING_ENABLED=False 下健康分恆 None，自動 PR 會寫「無需調整」；須修正或暫停（calibrate_macro_traffic._jq_info）。 |
| **DH-MKTSCORE-DENOM** | OPEN | DH-MKTSCORE-DENOM：大盤分 4 腿分母解讀待確認（疑點未具體）；先內部查證，確有多讀法才送客戶裁示附推薦。 |
| **DH-EXPORT-LABEL-READING** | OPEN | DH-EXPORT-LABEL-READING：出口燈名「台灣出口金額 YoY（海關）」為依資料內容讀出，待客戶業務驗收（#910 已合併，未驗收）。 |
| **DH-M1B-COVERAGE** | OPEN | DH-M1B-COVERAGE：M1B 代理值在覆蓋率計算中仍算「有資料」（口徑待確認，DEC-037）；待指派或動覆蓋率時處理。 |
| **BL-L696** | GATE | C1′（指標危險度）：16 燈日期閘（僅限有可追溯日期且有核准規則者）、bias_240 估算、fut_net 凍結一致性、出口 freshness；等客戶裁示 DEC-076①（worst-of vs 觸發盞數）才能動，不得混入零輸出變更 PR。 |
| **BL-L702** | GATE | C2b：依 DEC-080 方向實際套用 eligibility（BIAS240／PCR 法人估算退出計分、PMI carried_forward 條件）並升 RISK_CAP_RULESET_VERSION；待 C2a 觀測結果後送客戶 Gate，未裁不得改計分。 |
| **DH-LI-ASOF-SEMANTICS** | OPEN | DH-LI-ASOF-SEMANTICS：C1 帳本 li_as_of 可能是補位平日列、inst_as_of 只判非空，語意限制需揭露或改定義；待指派。 |
| **DH-C2GATE-DOC-DRIFT** | OPEN | DH-C2GATE-DOC-DRIFT：C2 Gate 研究列出 13 項文件不一致（(1)(4)(6)(7) 已處置，其餘只登記，含稽核檔 DATA_HEALTH_AUDIT 同句未改）；待文件同步批逐項改正。 |
| **DH-C2A2-PY312-CP950** | OPEN | DH-C2A2-PY312-CP950：未測 Python≥3.12 與 Streamlit Cloud／Windows cp950 環境對 shadow 自驗的影響；環境限制下待實機驗證。 |
| **DEC092-INDUSTRY-TREND-RS1** | OPEN | DEC092-INDUSTRY-TREND-RS1：產業趨勢研究報告（docs-only）已產出待客戶閱讀；現有資料僅能 baseline（單季營收 YoY 僅2點）；不得接 production、不得新增 API／MCP、AI 不得判定產業興衰；下一步等客戶閱讀裁示。 |
| **AB0-FUND-SYNC-SCOPE** | OPEN | AB0-FUND-SYNC-SCOPE：唯讀查證姊妹 repo my-Fund-dashboard shared/ 單向同步是否會覆蓋 shared/decision_digest.py；查證前不得當已確認事實引用。 |
| **AB1-PERCENT-DOMAIN-CONSTANT** | OPEN | AB1-PERCENT-DOMAIN-CONSTANT：builder 百分比定義域 0..100 為字面值，宜改具名常數；低優先、無已知錯誤。 |
| **AB2A-COMMENT-DRIFT** | OPEN | AB2A-COMMENT-DRIFT：decision_digest_grounding／terms 註解仍寫舊式 holding:<portfolio_id>:<symbol>，實作為長度前綴 holding:<len>:...（DEC-095 (b)）；僅註解漂移，順手改。 |
| **BUG-SHEET-TITLE-SWALLOW** | OPEN | BUG-SHEET-TITLE-SWALLOW：舊 gsheet_portfolio.get_sheet_title 仍 except Exception 回空字串吞例外（違 §1 Fail Loud）；新 UI 已用 fail-loud read_sheet_title（#927），舊函式須改 raise 或移除。 |
| **XV-C03** | OPEN | XV-C03：cron 推播同代號兩列只留第一列，UI 與深度風險相加一致、僅 cron 少算（MED）。 |
| **XV-C04** | OPEN | XV-C04：推播用全組合聯集、UI 用選定本，持股範圍不一致（MED）。 |
| **XV-M5** | OPEN | XV-M5：無風險利率取不到時退回固定值或0且不揭露，夏普偏寬（§1）（MED）。 |
| **XV-C13** | OPEN | XV-C13：停牌／下市／改名無處理，舊收盤被當現價（MED）。 |
| **XV-LOW-REGISTER** | OPEN | XV-LOW-REGISTER：Cross-View 稽核 LOW／MED 殘項彙總（XV-M7/M8、C13b、X3/X6~X8、C06~C15、ETFSMART-SUFFIX、LINE-TOTAL-NAN、TEST-SYMMETRY-C4、UNJUDGED-COUNT-FX 等）；有任務碰到才處理。 |
| **FX-CANONICAL-GATE** | GATE | FX-CANONICAL-GATE：外幣換算正式定義（asset／cost currency、FX source、FX as_of、canonical TWD value）另開客戶 Gate；定義前外幣資產不得與 TWD 加總（DEC-101(1)）。 |
| **P1R-AB2A-FIVE-SECTION-REWIRE** | OPEN | P1R-AB2A-FIVE-SECTION-REWIRE：AB-2a 程式寫死五段（SECTION_KEYS、G5、decision_digest_summary），須依新輸出格式內部改動。 |
| **P2R-P4-CHARTA-LEGEND-TITLE-WORDING** | OPEN | 圖 A 圖例標題「MA 均為最新值，參考的水平線」易被誤讀；涉客戶可見文字，先判是否屬 UI 草稿先行。登記非動工授權（§-1）。出處 PR #987 QA。 |
| **FUI-CONFIDENCE-LABEL-RENAME** | OPEN | 易讀成機率的覆蓋度標籤改名：「信心度」（confidence_pct）→「資料齊備度」、「訊號可信度」；不改數字與語意。git grep 無「資料齊備度」。金融語意風險。 |
| **FUI-ADD-WATCH-CTA-DISABLED** | HOLD | 「加入觀察」CTA 維持 disabled；啟用須另開 ME-P2／HI-5 Gate（DEC-021）。 |
| **FUI-PB-CURRENT** | OPEN | 單檔 Current 估值補 PB（既有資料）；P2。 |
| **MKT-RB-PE-MULTIPLE** | GATE | 「合理 PE」multiple 區間與 rationale 未核准；同 EPS-SOURCE。DEC-125。 |
| **MKT-RB-GROWTH** | GATE | growth assumption 未核准，不得發明。DEC-125。 |
| **MKT-RB-HORIZON** | GATE | EPS×PE 情境 horizon（TTM／NTM／年度）未核准；EPS 與 PE 須同時間軸。DEC-125。 |
| **MKT-RB-UPDATE-FREQ** | GATE | 大盤 EPS／PE 更新頻率未核准。DEC-125。 |
| **MKT-RB-FORMULA** | GATE | 大盤 EPS×PE 情境矩陣正式公式未核准，不得直接產生買賣 action、不得 productionize；客戶開 High Gate（DEC092-EPSPE-HIGH-GATE）後才可設計。 |
| **MKT-RB-TW-DEFINITION** | GATE | 「台股趨勢」正式定義未定義（decision_digest tw_trend＝NOT_DEFINED）；併 VN1-MT-TREND-DEF。DEC-125。 |
| **MKT-RB-CROWDING** | HOLD | 「市場擁擠度」repo 無定義無資料，定義權在客戶；定義前不研究落地。P3。 |
| **MKT-RB-INTL-CONTRACT-INVENTORY** | OPEN | 國際趨勢 11 維度 contract 盤點初稿（結論：無已核准趨勢 contract，僅單指標燈），待第二組獨立複驗；單組未窮舉。P1。 |
| **MKT-RB-FED** | HOLD | Fed 政策維度：現有 FEDFUNDS fetcher，無趨勢維度定義；待 INTL-DEFINITION。P3。 |
| **MKT-RB-MAJOREQ** | GATE | Major Equity Markets 清單未定義，由客戶定義。DEC-125。 |
| **MKT-RB-AXES-INDUSTRY-READING** | GATE | 確認「不得第三、第四套市場主軸」與產業趨勢的關係（文件組讀法：產業趨勢屬標的層，推論）；blocked-on-customer，客戶確認或推翻。DEC-125 疑點 1。 |
| **MKT-RB-NAMING-MJ-ALIAS** | OPEN | financial_health_thresholds 22 個 MJ_* 過渡 alias 與 diff_mj_health 等同值並存 key；有任務碰到時收尾移除，禁巡邏。P3。 |
| **MKT-RB-NAMING-CHIPRADAR-LOCAL** | OPEN | chip_radar.py 區域變數 _mj_v（實為大戶比例）命名形似 mj，有任務碰到該檔時順改。P3。 |
| **BL-L1779** | OPEN | macro_fwd_test_store 原子寫入殘留風險：並行 append 無鎖可互蓋新列、目錄 fsync best-effort、首次建檔 0o644、hardlink 斷鏈；cron 單行程，無實際 bug 不動(§-1)。孤兒 tmp 已由 #1043 處理。 |
| **BL-L1840** | OPEN | calibrate_health_weights.check_inputs_fresh 對缺 fetch_outcome 之標記判 UNDETERMINED 擋下；main metadata 仍有 UNDETERMINED 項(NV 對應 tw_pmi)；不放寬閘門，待新 producer 資料 PR 帶 fetch_outcome 後以無寫入 dry-run 複驗。DEC-148/155。 |
| **BL-L1965** | OPEN | 候選池視窗(_candidate_pool 用末 3 列)與 C4 目標三月不一致：先做 A(meta 診斷差異數、不改池)；改池視窗＝Decision Gate(合成池 −26%、歷史 cohort 不可比)。DEC-154。 |
| **BL-L1966** | OPEN | SHORTAGE_VERSION 仍 shortage_screen_v1，凍結資料無版本欄；設計偏好 meta＋側檔 freeze_meta(加性、不動 picks schema)；升版與位置為 Decision Gate，無 Schema Gate 不施工。DEC-154。 |
| **BL-L2009** | OPEN | sector_flow 2026-10-23／10-26 無列原因 NOT VERIFIED(既有、非新引入)；查明缺列原因，不得補假列。 |
| **BL-L2117** | OPEN | 外資 L3 另案：finmind_inst.parquet 僅外資，投信／自營只在 BFI82U 單日 session 路徑；headless 缺口未補，補須客戶授權（G-F 系列）。owner 客戶。 |
| **BL-L2133** | OPEN | field_from_spec 對 value=''／NaN 產出 OK（防禦深度缺口，real_canonical 前置驗證目前擋住）；修須 Gate。owner 總管。INFERENCE |
| **BL-L2135** | OPEN | Q4 階層 tie-break 與 holdings_rows 輸出依呼叫端順序（add 順序反轉結果不同）；修須 Gate。owner 總管。 |
| **BL-L2140** | OPEN | 風險上限句為固定措辭（DEC-081 Q2-2）；cap MISSING 與 OK 同文字，屬投資語意缺口；修須客戶裁示。owner 客戶。 |
| **I1140-TODAY-TZ** | OPEN | get_twii_trend_view(today=None) 用主機 date.today()，日 K 路徑用台北日；部署主機時區≠台北會日期差。條件觸發；owner 總管。 |
| **I1140-COVERAGE-MIN** | GATE | complete 非全覆蓋且無最低覆蓋率門檻；DEC-215 只裁母體口徑（方案 B），門檻值屬業務語意仍待客戶裁示，AI 不得自設百分比。owner 客戶。 |
| **I1140-ETF-FAMILY-ABSENT** | OPEN | ETF 家族部分成員缺席時 L3 未揭露（承襲 L2 Z43）；接線 Gate 重審時處理。owner 總管。 |
| **I1140-MARGIN-NAT** | OPEN | get_margin_fact(today=pd.NaT) 歸 read_exception；有 caller 傳 NaT 時處理，低優先。owner 總管。 |
| **I1140-SECTOR-UNOBS-LABELS** | OPEN | 板塊 3 個長期未觀測標籤成因 NV；有任務碰到板塊分類時查證。owner 總管。NV |
| **I1140-MACRO-STATE-NONCANON** | OPEN | get_macro_state 對非 canonical effective_regime 洗成 neutral 且 is_loaded=True、light 直通不驗；不動 normalize_regime；有實際錯誤或客戶裁示才改。owner 客戶。 |
| **I1144-DG-HEALTH** | GATE | market.health 0–100 範圍驗證（併 I1140-DIGEST-HEALTH-RANGE）：未授權、獨立 Gate。owner 客戶。 |
| **DEC178-AGENT-BASH-READONLY-ENFORCEMENT** | OPEN | 三 Agent 的 Bash 唯讀僅指示性約束，非機械強制；是否於 settings permissions 加指令層規則須客戶另裁示；本批不改 .claude/settings*。owner 客戶。NV |
| **DEC178-QB3-TOKEN-AB-PROTOCOL** | OPEN | 有／無 Agent 定義的 Token A／B 比較協定（n≥3、固定 prompt、只寫區間與 n）；不得縮小驗收範圍換較低 Token；不構成 Q5 重議；待 AI2 指派。owner AI2。 |
| **DEC178-QB3-ZEROMEM-V2** | OPEN | 零記憶接手補題（未接線不判正常、被要求重做已完成工作陷阱題）；真正冷啟動 CLI 需客戶端人工；P3，待指派。owner 客戶／總管。 |
| **BL-L2855** | OPEN | Issue #1202 殘留邊界：field_from_spec 空字串／NaN、validate_ohlc_window(as_of=None)；Real 路徑不可達，維持登記不動，待 Decision Gate。 |
| **BL-L2943** | HOLD | OB-2 介面差額（semantic fingerprint、trace 欄位、budget／rate、cache 讀寫、退避策略）需跨模組 production contract 或 Schema 變動，列 Gate；OB-2 code 維持 HOLD，下一個最小 gate＝OB-2-FINGERPRINT-ONLY-CODE（未提出、未授權）。 |
| **BL-L3007** | HOLD | HEADLESS-MVP-IMPLEMENTATION：待另送 Decision Gate，未提出、未授權；證據達標前不得施工，不得因有原型或資料集授權標示自行施工。 |
| **BL-L3012** | OPEN | LOOKUP-MVP-DGLIC-EVIDENCE：官方資料集（data.gov.tw 91998 上市一般業、94865 上櫃一般業、政府資料開放授權第1版）逐資料集 A／B／C 唯讀取證，含 mopsfin 連結適用性與自動化存取限制。寄官方詢問信已因客戶 NO-MAIL 失效；剩客戶提供 mopsfin 條款原文或比照 DEC-231 直接授權（併 RR1206-CARD-6）。owner Work。 |
| **BL-L3015** | OPEN | LOOKUP-MVP-L3-SCHEMA：「4 碼→最新一期一般業財報事實」L3 契約裁示（候選已出，B 提）；owner 總管＋使用者。 |
| **BL-L3016** | OPEN | LOOKUP-MVP-STORAGE：資料入庫／儲存位置決策，不得新增公開 repo data cache。Decision Gate。 |
| **BL-L3019** | OPEN | LOOKUP-MVP-FIN-91995：91995 金融業綜合損益表為異構欄位，須另 Schema，不與一般業混合；本批排除。Decision Gate。 |
| **BL-L3049** | HOLD | UX-G4-ME-HINT：👤 FAKE signed_out／unavailable 的「請先登入／重新讀取」與 disabled 動作提示衝突，DEFER（總管 #7021221449 G-4，涉帳戶狀態暗示，另列下一個 UX-small Gate）；不得借 G-1 擴 scope。A11Y-F4 併行未決。 |
| **LEGACY-MACROV2-TWII-DUP-DATE** | OPEN | LEGACY-MACROV2-TWII-DUP-DATE：legacy macro_v2_service.get_twii_ohlc 不偵測重複日；傾向隨 Old UI 移除，待 Decision Gate 決定修或隨 Old UI 退場。 |
| **BL-L3089** | OPEN | OB2-SPEC-MINOR-REVISIONS：#1230 規格小修訂（P-FP-8 與 P-FP-7 的 provider_tag=None 矛盾、§9 前置漏列 fetched_at 時區／微秒〔待裁〕、表頭基準過時、約 25.6KB 偏長），於提出 OB-2 Gate 時一併修訂。 |
| **BL-L3177** | OPEN | #1247（A-SA-GSPREAD-621 tests-only）已合併；其 C1／C2 維持 HOLD，內容於他處無定義，NV。owner C3。 |
| **BL-L3250** | HOLD | #1237 NAS fail-closed 安全補丁 Draft：HOLD merge／部署；待客戶一句 NAS_API_KEY 已設／未設（RR1206-CARD-3；是否 HTTPS）→B1 rebase（落後 main）→O1→合併。 |
| **O1-1312-NB-1** | OPEN | 契約 §7 引言日期標「台北時間」與引文統一（O1-1312-NB-1／2）；docs nit，待決策，不阻擋。 |
| **P3-LENS-SCOPE** | OPEN | P3-LENS-SCOPE：P3 計數範圍為整張 portfolios 分頁，契約 §B3 要單一組合；持股 Lens 接線前必須解掉；GPT 未放行持股 Lens。 |
| **BL-L3308** | OPEN | R2-M7：跨頁一致性專測已有（#1380，tests/test_ui2_crosspage_consistency_m7.py）；截斷／恢復情境是否涵蓋 NV；「完整必要資料未具備不得宣稱整體可靠」。owner O1。 |
| **P1-PMI-CLAIM-CROSS-TMPDIR-1** | OPEN | P1-PMI-CLAIM-CROSS-TMPDIR-1：6100 PMI 每日 claim 檔放系統暫存目錄，跨 TMPDIR／runner／容器不互斥；現無真 transport。觸發＝實作任何 PMI HTTP 取得之前必補跨 runner 互斥。 |
| **P1-S2-CONST-MOVE** | OPEN | P1-S2-CONST-MOVE：台北偏移等共用常數完整搬入 shared，並納入範圍外 3 份副本；形狀鎖允許集合不改。另案，無動工授權。 |
| **GOV-B3-D10** | OPEN | GOV-B3-D10：PROJECT_STATE 約 1296 行寫「第 37 節每一次任務都派工」與 §-2.T 第 4 條（簡單任務總管直接施工）不一致。 |
| **GOV-B3-D11** | HOLD | GOV-B3-D11：舊 CLAUDE.md／PROCESS.md 原文整檔搬入 docs/archive/historical，不直接刪；日後瘦身須先非作者 O 逐段落點稽核＋AI2／客戶裁示，不得編修組單方刪減。 |
| **GOV-B3-D12** | OPEN | GOV-B3-D12 (a)(c)：內容壓縮但原文只在分冊的段落補指標（§-2 實證、v1 請示三類省略處、判定 1／2／8 推導、37.8 三理由等）；B1／B2 新增事實句（如 §2.1 T2）未逐句驗。(b) 見 GOV-B3-D6。 |
| **RR1206-CARD-3** | GATE | RR1206-CARD-3：NAS_API_KEY 已設／未設（＋是否 HTTPS）；#1237 要合併時才提，不在關鍵路徑；涵蓋 #1237、#1110 Cloud 端 Key／認證／NAS。 |
| **BL-L3543** | OPEN | 資料契約盤點 c7459539458 表內 #1、#3～#5、#7、#8、#10～#12（TTL 文件／程式差異、VIX 備援、MACRO_THRESHOLDS 數量、旌旗定義、VIX／PMI 多用途門檻、OHLC 價格下界、文件陳舊、字面複製）未登記；需處理須另派。 |
| **DATACONTRACT-CHIPS-TTL-LABEL** | OPEN | DATACONTRACT-CHIPS-TTL-LABEL：section_chips.py 顯示「10 分」與實值 TTL_30MIN＝30 分不符（volume 600s 正確）；改字串牴觸 z10～z35 還原鏈 BASE_SHA 鎖，須先鏈頭加節；僅顯示字串，階段 2 施工，不是現在動工。 |
| **M7-ASOF-LATENT** | OPEN | M7-ASOF-LATENT（P3 潛伏）：台股快照有值但 as_of=None 時 📊 判 OK 無 chip、🗂 判 S_MISSING，兩頁不一致；production producer 不可達（僅 fixture）；恢復條件＝producer 契約使 as_of 可為空才修。 |
| **DH-PUSH-HOLDINGS-DEGRADED** | OPEN | DH-PUSH-HOLDINGS-DEGRADED：push_holdings_daily run 47744313103 降級仍 success——yuantaetfs 00982A 404、FRED api_key 未設 400、fredgraph.csv timeout；success≠資料已取得；換源、補 key 屬 Decision／憑證 Gate。owner Data Health 稽核。 |
| **S1S3-S2** | HOLD | S1S3-S2：持股空狀態 S2 BLOCKED，卡 GPT Q4 UNCONFIGURED amendment；恢復條件＝GPT 發出該 amendment。 |
| **NSR-HOSTS** | OPEN | NV：c7469889761；GPT 判非必要，維持 NV，不接入、不擴大。 |
| **DH-PMI-PUBLICATION-WINDOW-SPEC** | OPEN | 補入 BL-L702：台灣 PMI carried_forward 允許期間須先有正式規格或客戶 Decision Gate（DEC-080 第4點／DEC-029），不得自定天數；定義前不得以 carried_forward 滿足 Required Core。 |
| **BP-DR-10** | OPEN | 併入 VN-09／CV1-FU-03：判斷可信度高中低判定規則屬 Gate G4，待客戶；推薦只用三級＋拆解、不顯示數字，隨 Action 規格批；規格前不顯示可信度。 |
| **GOV-C2A2-AUDIT-RAW** | OPEN | NV：保留為 OPEN：稽核報告是否須入庫立為規則，待客戶裁示；舊報告已遺失不補。 |
| **XV-LINE-TOTAL-NAN** | OPEN | XV-LOW-REGISTER 補一句：LINE format_holdings_message total=NaN/inf 拋例外；修法＝有限值檢查擋下並回事實句，不吞例外（Fail Loud）；有任務碰到才處理。（NV：原列為總管轉述，未重跑） |
| **XV-SHORT-TEXT-CORE-SAT** | OPEN | XV-LOW-REGISTER 補列：XV-SHORT-TEXT-CORE-SAT（核心 ETF 不得提停利，需依核心／衛星分別組句並與 LINE 對齊）；有任務碰到才處理。 |
| **XV-FX-ROW-NOKD** | OPEN | XV-LOW-REGISTER 補列：XV-FX-ROW-NOKD（無 KD 仍給續抱，待客戶是否從嚴解讀，屬客戶 Gate；不自行改）。 |
| **XV-UNJUDGED-COUNT-FX** | OPEN | NV：併 XV-LOW-REGISTER：外幣列另計，不併入「未判」。 |
| **BL-L1586** | OPEN | NV：併入上條；承接於資料與設定頁驗收。NV |
| **BL-L1894** | OPEN | NV：C4-D-real 補：單股 OpenAPI 備援的 ym 由 date 衍生、month_key_verified 為自證，C4-D-real 取得真實樣本後須一併複核。NV |

## 已完成事項驗收索引（只留索引；過程在 Git 與 `docs/DECISIONS.md`）

| 事項 | 索引（PR／DEC） |
|---|---|
| F 表 PR #910 | PR #910 已合併（merge 066f461e） |
| F 表 Data Health 批 A／批 1' | PR #910 已合併；DH-ADL-PROXY／DH-EXPORT-LABEL 未完成部分見各自 5.1.7 條 |
| DR-2026-10-15-1 | DEC-045（DECISIONS.md 已有原文） |
| DR-2026-10-15-2 | DEC-046（DECISIONS.md 已有原文） |
| DR-2026-10-15-3 | DEC-047（DECISIONS.md 已有原文） |
| DR-2026-10-15-4 | DEC-011（DECISIONS.md 已有原文） |
| DR-2026-10-16-1 | DEC-048（DECISIONS.md 已有原文） |
| DR-2026-10-16-2 | DEC-049（DECISIONS.md 已有原文） |
| DR-2026-10-16-3 | DEC-050（DECISIONS.md 已有原文） |
| DR-2026-10-16-4 | DEC-051（DECISIONS.md 已有原文） |
| DR-2026-10-16-5 | DEC-052（DECISIONS.md 已有原文） |
| DR-2026-10-16-6 | DEC-054（DECISIONS.md 已有原文） |
| DR-2026-10-16-7 | DEC-055（DECISIONS.md 已有原文） |
| DR-2026-10-17-1 | DEC-056（DECISIONS.md 已有原文） |
| DR-2026-10-17-2 | DEC-057（DECISIONS.md 已有原文） |
| DR-2026-10-17-3 | DEC-058（DECISIONS.md 已有原文） |
| DR-2026-10-17-4 | DEC-059（DECISIONS.md 已有原文） |
| DR-2026-10-17-5 | DEC-060（DECISIONS.md 已有原文） |
| DR-2026-10-18-1 | DEC-061（DECISIONS.md 已有原文） |
| DR-2026-10-18-3 | DEC-062（DECISIONS.md 已有原文） |
| DR-2026-10-19-1 | DEC-062（DECISIONS.md 已有原文） |
| DR-2026-10-19-2 | DEC-063／DEC-064（DECISIONS.md 已有原文） |
| DR-2026-10-20-1 | DEC-065（DECISIONS.md 已有原文） |
| DR-2026-10-20-2 | DEC-064（DECISIONS.md 已有原文） |
| DR-2026-10-20-3 | DEC-066（DECISIONS.md 已有原文） |
| DR-2026-10-22-1 | DEC-068（DECISIONS.md 已有原文） |
| DR-2026-10-22-2 | DEC-069（DECISIONS.md 已有原文） |
| DR-2026-10-22-3 | DEC-070（DECISIONS.md 已有原文） |
| DR-2026-10-22-4 | DEC-071（DECISIONS.md 已有原文） |
| DR-2026-10-23-1 | DEC-072（DECISIONS.md 已有原文） |
| DR-2026-10-23-2 | DEC-073／DEC-074（DECISIONS.md 已有原文） |
| DR-2026-10-23-3 | DEC-075（DECISIONS.md 已有原文） |
| DR-2026-10-23-4 | DEC-076（DECISIONS.md 已有原文） |
| DR-2026-10-24-1 | DEC-077（DECISIONS.md 已有原文） |
| DR-2026-10-24-2 | DEC-080（DECISIONS.md 已有原文） |
| DR-2026-10-25-1 | DEC-081（DECISIONS.md 已有原文） |
| DR-2026-11-02-1 | DEC-122（DECISIONS.md 已有原文） |
| DR-2026-11-02-2 | DEC-117／DEC-120／DEC-122（DECISIONS.md 已有原文） |
| DR-2026-11-02-3 | DEC-123（DECISIONS.md 已有原文） |
| DR-2026-11-02-4 | DEC-123（DECISIONS.md 已有原文） |
| PQ-C4-1 | DEC-050（revenue_yoy 單季，已裁示） |
| PQ-C6-1 | DEC-048（Required Core） |
| PQ-C6-2 | DEC-048（Core 缺→無法判定） |
| PQ-C7-1 | DEC-049（M1B-M2 停用計分） |
| PQ-C6-3 | DEC-051／PR #862 |
| VN1-Q1～Q5 | DEC-062（Q4 保存方式未核准→VN1-STORE） |
| PROXY-SEMANTICS／C2 Gate／RC-VISIBILITY | DEC-080（①方案2 provenance×freshness；②C2 拆 C2a／C2b；④CV1-DR-11）；③RC-VISIBILITY 揭露線框仍待→併 5.1.10 RC-VISIBILITY 條 |
| FUI-Q1-RISKCAP-GATE | DEC-122 裁示 A |
| FUI-Q2-ACTION-VOCAB | DEC-122 裁示 A |
| FUI-Q3-MARKET-MOBILE | DEC-122 裁示 A |
| NUI2-G1-PREVIEW | DEC-123 Q1=A |
| NUI2-G2-CUTOVER | DEC-123 Q4=A |
| NUI2-G3-SYSTEM-ACTION-SUMMARY | DEC-123 Q2=A′ |
| NUI2-WIREFRAME-APPROVAL | DEC-123 Q3 核准 |
| NUI2-G4-MERGE-996 | DEC-123（#996 可合併） |
| CV1-DR-01 | DEC-054／PR #865 |
| CV1-DR-04 | PR #1338／PROJECT_RULES 第36節（讀序調和）；merge 後同步義務依 PROJECT_RULES 第10節 |
| CV1-DR-10 | DEC-060 |
| CV1-DR-11 | DEC-080（PROXY-SEMANTICS） |
| CV1-DR-12 | DEC-117 Q1=B（市場頁桌機3核心tile、手機2＋1） |
| CV1-FU-01 | DEC-055／PR #866 |
| SEC-1 | PR #870（7b803b4f） |
| SEC-2 | PR #877／DEC-062 Q2=B |
| SEC-3 | PR #877／DEC-062 Q3=A |
| UIA-01 | PR #872（c41ee3fb） |
| UIA-02 | PR #872 |
| UIA-07 | PR #872 |
| BP-ERR-01 | PR #869／DEC-058 |
| BP-DR-04 | DEC-062 Q2=B（保持登入；後續驗證見 B2-FU-1） |
| BP-DR-06 | DEC-062 Q3=A（匿名不經 SA 讀私人 Sheet） |
| BP-DR-13 | DEC-062 Q4（和上次比）；保存方式見 VN1-STORE／VN1-PG |
| BP-DR-17 | DEC-062 Q1-B／DEC-123 Q4（兩入口與 cutover） |
| BP-DR-18 | DEC-062 Q2 附帶同意（PR #877） |
| BP-DR-19 | DEC-062 Q5=A（代理值不計分、「正常」綁 Required Core） |
| VN1-Q1 | DEC-062 Q1=B |
| VN1-Q2 | DEC-062 Q2=B；PR #877／#879；production 驗證見 B2-FU-1 |
| VN1-Q3 | DEC-062 Q3=A；PR #877 |
| VN1-Q4 | DEC-062 Q4=A；保存方式見 DEC-063／VN1-PG |
| VN1-Q5 | DEC-062 Q5=A |
| VN1-PG-ENV | GitHub Environment production-risk-cap 已建（2026-10-21，DEC-066 C Step1） |
| VN1-PG-WIRE | PR #894（DEC-066 C Step2） |
| VN1-PG-WIF | WIF condition 已加 environment／event_name（2026-10-21，DEC-066 C Step3） |
| VN1-PG-L-TWII-DROPNA-LOG | PR #913（DH-C1-NA-DROP-LOG，merge 37cf87e6） |
| DH-EXPORT-LABEL | PR #910／DEC-075（燈名改「台灣出口金額 YoY（海關）」）；業務驗收見 DH-EXPORT-LABEL-READING。 |
| DH-BREADTH-COPY-NOPROXY | PR #910（新 UI 廣度未評估文案）；舊 UI 殘留併 UIM-REMOVAL-GATE。 |
| DH-FT-SCHEMA-ASOF | PR #913（C1 per-leg as_of 純新增四欄，schema 維持 3）。 |
| DH-C1-NA-DROP-LOG | PR #913／DEC-077（C1：DH-C1-NA-DROP-LOG／PCR-SRC／FWD-LEG-ASOF）。 |
| DH-C1-PCR-SRC | PR #913／DEC-077（C1：DH-C1-NA-DROP-LOG／PCR-SRC／FWD-LEG-ASOF）。 |
| DH-C1-FWD-LEG-ASOF | PR #913／DEC-077（C1：DH-C1-NA-DROP-LOG／PCR-SRC／FWD-LEG-ASOF）。 |
| C2a | PR #918（C2a-1）／#920（C2a-2）／DEC-080：Risk Cap 輸入 provenance×freshness shadow 觀測，零投資輸出變更。 |
| PROXY-SEMANTICS | DEC-080（BIAS240／PCR／台灣 PMI proxy 語意三者一次裁示，方案2：provenance 與 freshness 分開）；實施併 C2b。 |
| ／ （研究發現 5，併入既有，不另立） | PR #913（schema 預告註解已加刪除線）。 |
| UIX-ME-SHEET-SSOT | PR #926／#927／DEC-083（👤 我的 P1 Sheet 綁定單一流程）；Sheet CRUD 屬 ME-P2 未授權。 |
| UIX-HOLD-DEADEND | PR #927／DEC-083（持股頁 dead-end 消除）。 |
| DEC092-STRATEGY-CLASS-CONTRACT | PR #955／DEC-092 Q1（策略分類資料契約：portfolio_id+symbol→存股／資本利得／未分類，唯讀）。 |
| DEC092-DECISION-DIGEST-CONTRACT | PR #949／DEC-093（AB-0 Decision Digest 契約，純 L0）。 |
| AB1-RULE-ID-ALLOWLIST | PR #951／DEC-093（rule_id 權威允許名單與 Q4 排序）。 |
| AB-PORTFOLIO-ID-SEQUENCING | PR #955／DEC-096（portfolio_id 來源＝pfv1-+sha256 前20hex）。 |
| AB1-BUILDER | PR #951／DEC-093（AB-1 Digest Builder）。 |
| AB2A-GROUNDING-VALIDATOR | PR #953／DEC-095（AB-2a Grounding／Validator G1~G6＋降級四態）。 |
| NAV1-DEC097-REQS | PR #957／DEC-097（NAV-1 手機底部四按鈕、舊 UI 預設隱藏）；四頁導覽已被 R7 五頁取代。 |
| BUG-SHEET-PUBLINK | PR #926（shared/sheet_id 單一 parser，發布連結與字面值 e 拒絕）。 |
| BUG-SHEET-READWRITE | PR #926／DEC-083（讀取路徑不再建分頁／寫表頭，讀寫分離）。 |
| UIX-ME-DEADENDS | PR #927／DEC-083（新版 dead-end D1~D12 指路修正）。 |
| SHEET-SAFETY-B4-SINGLE-WRITER | PR #926／DEC-083 B4（Sheet 綁定單一寫入契約、登出清 Sheet 綁定）。 |
| SHEET-SAFETY-B5-CACHE | PR #926／#927／DEC-083 B5（重新讀取只失效本人×active Sheet）。 |
| ME-P1 | PR #927／DEC-083（👤 我的 P1）；Sheet CRUD 由 ME-P2 未授權。 |
| CROSS-VIEW-DATA-CONSISTENCY-AUDIT | DEC-100（Cross-View 資料一致性稽核，報告 NEWUI_D25_XVIEW_AUDIT；後續項見 XV-*）。 |
| XV-H3 | PR #961／DEC-101(1)（外幣不與 TWD 直加）；正式換算定義見 FX-CANONICAL-GATE。 |
| XV-H1-EXT | PR #961／DEC-101(2)（資料不足不再說續抱）。 |
| XV-ASOF | PR #963／DEC-102（現價 as_of／來源／stale 標示）；後續見 XV-ASOF-HOLIDAY 等。 |
| XV-M1 | PR #961／DEC-101（macro_core 成功快取清除路徑）。 |
| XV-C05 | PR #961／DEC-101（AB-4r／Digest 鍵大小寫不一致）。 |
| XV-H2-EXT | PR #961／DEC-101（強制刷新說明文字對齊 st.cache_data 範圍）。 |
| XV-V1 | PR #961／DEC-101（.tw／.TW 大小寫）。 |
| XV-OLDUI-FX-REASON | PR #963／DEC-102（舊 UI 外幣錯誤原因句）。 |
| XV-LINE-VIX-LINE | PR #963／DEC-102（LINE VIX 分級句資料不足不照印）。 |
| XV-FX-ROW-ACTION | PR #963／DEC-102（外幣列層動作不再給續抱）。 |
| XV-WATCHLIST-SCOPE | PR #961／DEC-101（觀察清單判不出計入組合層資料不足）。 |
| P1R-PHASE1-CONTRACT-FREEZE | PR #971／DEC-109/110（Phase 1 SSOT Reset／Contract Freeze）。 |
| P1R-PHASE4-MARKET | PR #987／DEC-117（Phase 4 市場 reference implementation closed）。 |
| P1R-ROOT-LEGACY-DOCS | PR #1367（根目錄舊文件已搬 docs/archive/historical）。 |
| P1R-P4-A8-EXPOSED-TEXT | PR #987／DEC-119（市場頁 P4-4 外露文字修正，QA 複驗通過） |
| P1R-P4-PRIMARY-LEGEND-MOBILE-FIX | DEC-119／P4-5 |
| P1R-P4-GATE-YELLOW-ACCEPTED | DEC-120／PR #987（市場頁四項🟡已接受，僅市場頁） |
| P5-FRESHNESS-LONG-SENTENCES | PR #994／DEC-107／109（P5-3 freshness 改 chip、外露>32字 0 處） |
| P5-TOOL-MEASURE-APP | PR #994（P5-3 量測工具修正） |
| P1R-ONEBRAIN-OB0 | PR #986（2e034a69；OneBrain OB-0 架構治理，Provider-neutral，啟用須客戶 Gate） |
| FUI-FREEZE | PR #995／DEC-122（Final UI Contract Freeze，驗收兩輪 PASS） |
| FUI-FREEZE-SECOND-AUDIT | DEC-122（Freeze 獨立驗收第二輪 PASS） |
| NUI2-ARCH-GATE | PR #997／DEC-123（Architecture Gate 核准並凍結） |
| NUI2-ARCH-SECOND-AUDIT | PR #997（獨立稽核兩輪 PASS） |
| NUI2-G1-PREVIEW | DEC-123 Q1=A（獨立 Streamlit Cloud Preview） |
| NUI2-G2-CUTOVER | DEC-123 Q4=A（Cutover 鏈＋rollback＋不得先刪） |
| NUI2-G3-SYSTEM-ACTION-SUMMARY | DEC-123 Q2=A（新 runtime，實作見 NUI2-AGGREGATOR-IMPL） |
| NUI2-WIREFRAME-APPROVAL | DEC-123 Q3（四頁線框核准；後由 R7 五頁取代） |
| NUI2-G4-MERGE-996 | PR #996／#997 |
| NUI2-GUARD-REGISTRATION | DEC-123／New UI2 Batch 1（c3 guard 登記 src/ui2/） |
| NUI2-PREVIEW | DEC-123（Batch 1 骨架；Preview App／Secrets／OAuth 見 NUI2-PREVIEW-APP-MANUAL） |
| NUI2-VM-BOUNDARY | DEC-123（Batch 1：shared/ui2_contract、src/services/ui2、G2／G3／G5 守衛） |
| NUI2-BATCH1-DONE | DEC-123（New UI2 Batch 1：Guard 登記／VM boundary／Preview 入口） |
| NUI2-STATE-NOT-PROVIDED-AUDIT | DEC-124（FieldState 五態＋CapabilityState.NOT_PROVIDED 語意邊界） |
| NUI2-NAV-W1-FIDELITY | DEC-124／New UI2 Batch 2（W-1 手機底部固定四格／桌機左側導覽）；#1277／#1430 量測守衛 |
| NUI2-PREVIEW-MOBILE-MEASURE | New UI2 Batch 2（FAKE 量測 48/48）；真機量測見 NUI2-ACC-REAL-DEVICE |
| NUI2-SEMANTIC-CORRECTION-DONE | DEC-124（FieldState 恰五態、Risk Cap 無法判定＝UNDETERMINABLE、守衛） |
| NUI2-DATA-SHORT-CLASSIFICATION-REVIEW | DEC-124（資料不足歸 Unable to Determine，獨立稽核同意）；Legacy caller 隨 NUI2-REMOVAL-GATE |
| NUI2-AGGREGATOR-UTD-CLASS | DEC-124／DEC-222（M-A2 Aggregator 已實作 undeterminable 第五類） |
| NUI2-BATCH2-DONE | New UI2 Batch 2（W-1 導覽／三軸呈現／viewport 量測；DEC-124 後） |
| MKT-RB-DONE | DEC-125（Research Baseline 落盤，獨立複驗 PASS with fixes） |
| NUI2-BATCH3-DONE | New UI2 Batch 3（市場今日結論／標的雙模式／我的帳戶 skeleton；DEC-081 Q2-1、DEC-117 Q6） |
| NUI2-PREVIEW-CONTROL-AXES | DEC-128（Preview 控制移至 ?ui2_dev=1 開發面，預設道 0 個） |
| NUI2-MAIN-RISK-NAV-MARGIN | DEC-127 項 3（手機導覽餘裕 2.5px→42px） |
| NUI2-REALFEED-A-DONE | New UI2 REAL-FEED A 批（A1 mapping／A2 real_feed／A3 shadow acceptance；僅接台股加權指數與市場位階） |
| NUI2-REALFEED-ERROR-SCRUB | New UI2 REAL-FEED QA 必修 2（畫面只顯示例外型別名＋固定句，原文只 log） |
| UI correction P1 | DEC-128／DEC-130（工程字樣／題號／Preview 控制移至開發面） |
| NUI2-P1-ERROR-TYPE-NAMES | New UI2 UI Correction P1 QA 修正（錯誤句改固定句） |
| NUI2-P1-REAL-LOOKUP-SUMMARY-DUP | PR #1288（標的頁即時查一檔冷態不再重畫查詢摘要） |
| NUI2-DATA-HEALTH-SYMBOLS-CONFIRM | DEC-130（Level 1 符號有條件同意，兩軸分離） |
| NUI2-PREVIEW-DEV-SURFACE | DEC-130（Preview 控制移至 ?ui2_dev=1，不得與 auth state 混用） |
| NUI2-AUDIT-SURFACE-CONFIRM | DEC-130（稽核面預設收合） |
| T-new-2 | DEC-128／P1（T_new_2 畢業轉綠） |
| T-new-5 | DEC-128／P1（T_new_5 畢業轉綠） |
| -  NUI2-VISUAL-BATCH | NUI2-VISUAL-BATCH1 chip 對比／💼 重排：DEC-138（tests/test_ui2_chip_contrast.py，明亮＋暗色 ≥4.5:1） |
| -  NUI2-VISUAL-BATCH | NUI2-VISUAL-BATCH1 獨立 QA 0 FAIL：DEC-138 |
| P0-FWD-STORE-FAILCLO | P0-FWD-STORE-FAILCLOSED：PR #1041（macro_fwd_test_store LedgerReadError，fail-closed） |
| P0-FWD-STORE-ATOMIC- | P0-FWD-STORE-ATOMIC-WRITE：PR #1042（原子寫入）＋#1043（孤兒 tmp 不入資料 PR）＋#1049（精確比對） |
| NUI2-TOPNAV｜五頁頂部導覽 B | 五頁頂部兩列導覽：PR #1055／DEC-146 |
| L1825 | NUI2-DATA-1054-REVIEW：#1054 稽核；D2 #1060、D1 #1063、D3 #1064／#1067 已併 |
| NUI2-DATA-1054-REVIEW | D1 板塊資金潮汐新鮮度改取觀測日：PR #1063 |
| NUI2-DATA-1054-REVIEW | D3 B1 空抓取三態 NO_NEW_DATA／FETCH_FAILED／UNDETERMINED：PR #1064（DEC-148） |
| NUI2-DATA-1054-REVIEW | D3 B2 三態消費端一致：PR #1067 |
| C4 Batch A 月份契約    已 | C4 Batch A 月份資料契約：PR #1075 |
| C4 Batch B 評分修復    已 | C4 Batch B 月營收 YoY 依月份契約評分：PR #1076（DEC-151） |
| C4-D（下一批）    open；可安 | C4-D 月份鍵 plumbing：PR #1077（DEC-152） |
| B. C4-D（plumbing）狀態 | C4-D plumbing：PR #1077 |
| -  Decision Gate 候選｜ | C4 未驗證月份鍵不得 STEADY/STRONG：PR #1079（DEC-153） |
| NUI2-DEC153｜2026-11- | DEC-153（FinMind B／缺貨缺值 B／未驗證年月鍵 C4 B） |
| C4 月份鍵未驗證上限   open， | C4 未驗證月份鍵上限 5 分：PR #1079 |
| Batch B｜C4 未驗證月份鍵上限（ | C4-E 未驗證月份鍵上限：PR #1079（DEC-154 保留 5 分） |
| NUI2-DEC154｜2026-11- | DEC-154（C4 保留 5 分、FinMind 探針 B、缺貨 G1 診斷先行、G2/G3 未核准） |
| C4 未驗證月份鍵 5 分    方向已 | C4 5 分：PR #1079 |
| 缺貨缺值 G1    已核准診斷先行；實 | 缺貨 G1 資料資格顯示：PR #1083 |
| G1 缺貨資料資格顯示    已合併 | 缺貨 G1：PR #1083（排名逐位元不變）；餘 G2/G3 見行1791 |
| UNDETERMINED | #1088 資料 PR 合併(main da97d193；QA 解碼 parquet)：DEC-155 |
| NUI2-MARKET-ORDER-B | 市場頁順序 日K→指標卡→OneBrain：PR #1109（DEC-157） |
| ISSUE1110-SEC-LEGACY-PARTIAL-KEY-MASK | 舊 UI 診斷頁／側欄 Secret 部分遮罩移除：PR #1114（D6，非作者資安 QA PASS） |
| - 📌  2026-11-11｜Issu | Digest P-4 S7/S8 headless 組裝＋省略揭露側車：PR #1128（DEC-159；第四輪獨立 QA PASS，無 production caller） |
| TEST-DATE-DEP-1 | #1128 已併(main 720ccbed)，第四輪獨立 QA PASS |
| G-F1 已裁 | DEC-161（G-F1 方案 A；Issue #1132） |
| Issue #1134 DEC-162 | DEC-162 |
| Issue #1136 DEC-163 | DEC-163（文字線框；G-1～G-10 以 DEC-164 為準） |
| Issue #1138 雙線結果 | Issue #1138／tests-only |
| a. close≤0 | PR #1141（C1） |
| b. stale_text 負數 | PR #1141（C2） |
| d. Digest 詞彙白名單 | PR #1146（A2） |
| f. no_stamp 原因誤記 | PR #1196 |
| f 補註 #1196 | PR #1196 |
| Issue #1140 三批 | DEC-164；PR #1141／#1142 |
| 批1 #1141 | PR #1141 |
| 批2 #1142 | PR #1142 |
| 批3 docs | DEC-164 |
| I1140-MARGIN-SOURCE-TEXT | PR #1213／DEC-193（融資來源字樣中性措辭） |
| I1140-DIGEST-A2-IMPL | PR #1146／DEC-165、DEC-166 |
| Issue #1144 DEC-165 | DEC-165 |
| I1144-A2-IMPL | PR #1146 |
| I1144-UI2-PREGATE | PR #1147／DEC-166；#1148／DEC-167 |
| DG-DIGEST-A2 | DEC-165（已關閉；實作 PR #1146） |
| Issue #1144 結果 DEC-166 | DEC-166 |
| I1144-A2-IMPL 結果 | PR #1146 |
| I1144-UI2-PREGATE 結果 | PR #1147 |
| #1144 後續 DEC-167 | DEC-167 |
| UI2-PREGATE-SUPPLEMENT | PR #1148 |
| #1144 後續 DEC-168 | DEC-168 |
| B8-NAS-RELAY-PROBE | PR #1149 |
| #1144 後續 DEC-169 | DEC-169 |
| COV-POP-LICENSE-EVIDENCE | PR #1149 |
| #1144 後續 DEC-170 | DEC-170 |
| I1144-CI-ENV-FIX | PR #1150／#1151 |
| #1144 後續 DEC-171 | DEC-171 |
| I1144-PUBLIC-DATA-AUDIT | PR #1152 |
| 文件重整 3C 收尾 DEC-173 | DEC-173；PR #1153～#1163 |
| REORG3C-DEC092-L309-MOVE | PR #1164 |
| REORG3C-SEC3-HEADER | PR #1163 |
| Batch 1 收尾 DEC-174 | DEC-174；PR #1165 |
| DEC174-GG1-MARGIN-WORD-GUARD | PR #1213／DEC-193 |
| DEC174-DATA-PR-1124-1126-DISPOSITION | 客戶方案 B：2026-11-15 #1124～#1126 Close without merge（非資料品質 PASS）；DEC-183 |
| DEC174-B1-INDEP-QA | PR #1169（獨立複驗文件） |
| DEC-175 工作優先序 | DEC-175 |
| DEC175-DATA-PR-PIT-READONLY | PR #1169／#1172（唯讀 PIT／cron 調查） |
| DEC-176 結果同步 Batch 3 | DEC-176；PR #1169～#1174 |
| DEC176-BATCH-RESULT | PR #1169～#1173 |
| DEC176-DATA-PR-EVIDENCE-DECISIONS | DEC-176(a)／DEC-181／DEC-183；#1124～#1126 於 2026-11-15 close without merge |
| DEC176-FRESHNESS-WIREFRAME-PICK | DEC-177／DEC-190（方案 C＋Q1=A＋D-5） |
| DEC176-INDEP-REVERIFY-DONE | PR #1169 |
| DEC-177 登記 | DEC-177 |
| DEC177-SHOWN-FOLDS-QUESTION | DEC-209／PR #1234 |
| DEC-177 實作前調查 | DEC-177；PR #1177 |
| 註記 SHOWN-FOLDS | DEC-209 |
| DEC-178 登記 | DEC-178 |
| DEC178-AGENTS-BATCH-A | PR #1177／#1178／#1179 |
| DEC178-QUALITY-BATCH-1 | PR #1181 |
| DEC178-QUALITY-BATCH-2 | PR #1183 |
| DEC178-QUALITY-BATCH-3 | PR #1185（殘留見 2613、2623、2624） |
| DEC178-PUSH-CI-C56AFD45 | main push CI run 43350471209 success |
| Quality Batch 1 完成同步 | PR #1181／#1182 |
| QB1 ① 稽核 | PR #1181 |
| QB1 ② DoR／DoD | PR #1181（PR 範本無機械強制，純文件慣例） |
| QB1 ③ 五頁矩陣 | PR #1181（索引矩陣；Production 完成 0 欄位） |
| Quality Batch 2 完成同步 | PR #1183 |
| QB2 ④ E2E／Golden | PR #1183（離線契約，非 Production E2E） |
| QB2 ⑤ PR Impact Check | PR #1183（純文件慣例，無機械強制） |
| QB2 ⑥ Production 健康度五軸 | PR #1183（時點快照 2026-11-13，已過期） |
| Quality Batch 3 完成同步 | PR #1185／#1186 |
| QB3 ⑨ 零記憶接手 | PR #1185（PASS 附限制） |
| 20261113｜DEC179資料優先裁 | DEC-179 |
| 20261113｜DEC180DPE6C | DEC-180 |
| DEC180-UI2-FAKE-COLD-COPY-GATE | PR #1236／DEC-208 |
| 20261113｜DEC181／DEC1 | DEC-181／DEC-182 |
| 20261114｜DEC1831124發 | DEC-183 |
| 20261114｜決策閉環與OpenIt | DEC-184～187 |
| PR1164-STATE-NOTE | PR #1164 |
| PREASK-GUARD-1 | PR #1191／DEC-187 |
| Issue1138COMPLETED（＝ | Issue #1138／#1139、#1141、#1142、#1146 |
| PR1164HOLD（Draft）（20 | PR #1164 |
| 📌20261114（appendonly | Issue #1138 tests-only：I1138-EVIDENCE-MATRIX-GUARD／UI2-NO-SECOND-AI-GUARD／UI2-REAL-VIEWPORT-CI |
| 📌20261117（appendonly | Issue #1110 T2 連線診斷（DEC-200 後續已入庫） |
| 20261117Issue1202UI2 | Issue #1202 |
| 已補測試：test_ui2_real_f | Issue #1202 降級回歸測試與 validate_twii_fact 補修 |
| 最小修補：real_canonical. | Issue #1202 降級回歸測試與 validate_twii_fact 補修 |
| 未修（已知邊界）：as_of為未來日無法 | Issue #1202 future as_of（見 L2864） |
| G1現況：read_real_snaps | Issue #1204／PR #1205 |
| 20261117Issue1204G1R | Issue #1204／PR #1205 |
| 狀態：IMPLEMENTATIONCOM | PR #1205 |
| 實作：src/ui2/shell/app | PR #1205 |
| 測試：test_1202_g1_shel | PR #1205 |
| 20261117排版裁示更新（ChatG | PR #1205（ChatGPT 選 B 排版） |
| 20261117Issue1202fut | Issue #1202 future as_of（候選1） |
| 狀態：APPROVED（ChatGPT裁 | Issue #1202 future as_of |
| 實作：L3market_twii_vie | Issue #1202 future as_of |
| 台北牆鐘語意：僅是UI「資料日期可顯示性 | Issue #1202 future as_of |
| 測試：新tests/test_issue | Issue #1202 future as_of |
| 20261117Issue1208ETF | PR #1209／DEC-188 |
| 狀態：IMPLEMENTED（本地com | PR #1209／DEC-188 |
| 範圍：客戶20261117取消換手策略（ | PR #1209／DEC-188 |
| caller矩陣：fetch_etf_m | PR #1209／DEC-188 |
| 測試：新增tests/test_issu | PR #1209／DEC-188 |
| 未做（另案）：其他MoneyDJ呼叫入口 | PR #1210／DEC-189 |
| 舊鏈守衛同步（有意識，非放寬）：test | PR #1209／DEC-188 |
| 20261117Issue1208PR2 | PR #1210／DEC-189 |
| 狀態：IMPLEMENTED（本地com | PR #1210／DEC-189 |
| 移除：P1PMI競速MoneyDJ段（8 | PR #1210／DEC-189 |
| 費用率鏈：SITCA→元大(主動式)→y | PR #1210／DEC-189 |
| 不改：input_provenance_ | PR #1210／DEC-189 |
| 測試：新tests/test_issue | PR #1210／DEC-189 |
| 本地fastlane（pytest，同p | PR #1210／DEC-189 |
| 上一段「🔴使用者可見文案待ChatGPT | PR #1210 |
| 依定稿條件選句：費用率缺值句只對主動式列 | PR #1210 |
| 另修ARCHITECTURE.md主動E | PR #1210 |
| 回修後本地fastlane＝40064p | PR #1210 |
| 20261117Issue1208PR2 | PR #1210 |
| 更正前段宣稱：「15項依GPT定稿逐字施 | PR #1210 |
| ChatGPT簽核N1（被動式_err_ | PR #1210 |
| 20261118DEC177首屏方案C｜ | DEC-177 首屏方案 C／DEC-190 |
| 作者環境：全fastlane（git初始 | DEC-190 |
| 20261118C1｜TWII來源字串拿 | DEC-191 |
| 完成DEC177/DEC190延後項(1 | DEC-191 |
| 殘留（歷史證據，不改）：docs/vne | DEC-191 |
| 仍NOTVERIFIED：非作者QA、e | DEC-191 |
| C2D5例外守衛位置敏感化（202611 | DEC-192 |
| 已做（測試限定）：regime_labe | DEC-192 |
| 仍NOTVERIFIED：非作者QA、e | DEC-192 |
| 20261118I1140MARGINS | DEC-193 |
| MARGIN_SOURCE_TEXT已改 | DEC-193 |
| 20261118_likely_priv | DEC-194 |
| 已做：移除由三缺值推斷私募；ETF身分一 | DEC-194 |
| OPEN1｜health_inspect | DEC-196 |
| OPEN2｜海外ETFAUM列的錯誤宣稱 | DEC-196 |
| OPEN3｜台股主動式ETF的真實失敗被 | DEC-196 |
| 20261118NewUI2a11y三項 | DEC-197 |
| A11YF3｜FAKEcold文案指向已 | DEC-208 |
| OB1離線鷹架進度（20261118；D | DEC-195 |
| [x]ProviderProtocol／ | DEC-195／#1216 |
| [x]影子執行run_shadow（sr | DEC-195／#1216 |
| [x]FakeProvider＋守衛測試 | DEC-195／#1216 |
| [x]PIT邊界矩陣補強（fetched | DEC-195／#1216 |
| []非作者QA／exactheadCI／ | DEC-195／#1216 |
| 20261118DEC194OPEN1／ | DEC-196 |
| OPEN1_nav_okstaleNAV | DEC-196 |
| 20261118DEC196QA後續（a | DEC-196 |
| 已修NOTE1（台股主動式NAV有值時措 | DEC-196／DEC-198 |
| OPEN｜NOTE3未來日期NAV仍🟢： | DEC-198 |
| OPEN｜NOTE3未來日期NAV仍🟢（ | DEC-196／DEC-198 |
| 20261118DEC199OneBra | DEC-199 |
| 1216NOTE1：run_shadow | DEC-199 |
| 🗂資料資料新鮮度總覽（Real）、連線診 | DEC-200 |
| 狀態：GB1／GB2IMPLEMENTE | DEC-200 |
| 20261119B線N2結案＋N1／O1 | DEC-201 |
| N2｜📊市場頁Realfeed：TWII | DEC-201 |
| 20261119UI2PRODUCTCL | DEC-202 |
| 20261119NUI2TARGETLO | DEC-203 |
| 20261119NUI2TARGETLO | DEC-204 |
| 20261119LOOKUPMVP｜DG | DEC-205 |
| LOOKUPMVPL3CONTRACTC | DEC-205 LOOKUP-MVP-L3-CONTRACT-CANDIDATE（docs，headless 邊界 NO-GO） |
| 20261119UI2SAFEDEGRA | DEC-206 |
| UI2GAPD1OPEN已核准並修復（2 | PR #1231／DEC-207 |
| UI2GAPG5OPEN已核准並修復（2 | PR #1231／DEC-207 |
| 20261119OneBrainOB2性 | PR #1230／DEC-207 |
| [x]規格候選已產出：docs/vnex | PR #1230 |
| []非作者QA、nativeCI、mer | PR #1230 |
| UX2SEARCHHINT1｜🎯搜尋hi | DEC-208／PR #1236 |
| 20261120｜W3P1登記＋Acti | DEC-209 |
| B-UI2-W3P1 | PR #1234／DEC-209 |
| C-OB-USABLE | PR #1233／DEC-210 |
| 20261120｜W3P1／COBUSA | DEC-210 |
| UI2-DATA-ITEMS-STALE-UNKNOWN | PR #1273／main f1be8cd3 |
| 20261120｜COBUIFAKEA1 | DEC-211 |
| C-OB-UI-FAKE-A1 | PR #1236／DEC-211 |
| 20261120｜COBEVIDENCE | DEC-212 |
| C-OB-EVIDENCE-UNKNOWN-TESTS | DEC-212（C-OB-EVIDENCE-UNKNOWN-TESTS） |
| 20261120｜OBASSEMBLER | DEC-213 |
| 20261120｜BUI2STALECO | DEC-214 |
| B-UI2-STALE-COPY-1 | PR #1240／DEC-214 |
| D2-A-UI2-REAL-DEFAULT-1 | PR #1243／DEC-216 |
| B-UI2-FAKE-LABEL-ACCURACY-1 | PR #1244／DEC-217 |
| C-OB-GX2-CONTRACT-TESTS-1 | PR #1242 |
| DEC-215～218 引用 | DEC-215～218（#1241／#1243／#1244／#1245） |
| B-UI2-REAL-HOLDINGS-EXPECTATION-COPY-1 | PR #1248／DEC-220 |
| C-OB-GX1-L1-ADDITIVE-TALLY-1 | PR #1249／DEC-219（L1 純加性計數 dormant；G-X1 Q2 見 3154） |
| B-UI2-PUBLIC-TICKER-CONTRACT-MINSLICE-1 | PR #1250／DEC-221（Real 查股接線仍受 I1144-WIRING-GATE 閘） |
| C-OB-L1-DIGEST-ELIGIBILITY-HEADLESS-QA-1 | PR #1251（tests-only，無 DEC） |
| NUI2-AGGREGATOR-IMPL（M-A2；更正上方舊列） | PR #1255／DEC-222（M-A3～M-A6 與 A-T11 見 NUI2-AGGREGATOR-IMPL 主條） |
| B-UI2-PUBLIC-QUOTE-VIEW-CONTRACT-1 | PR #1253（L0 quote_view 契約） |
| B-UI2-LOOKUP-P1-INPUT-1（更正上方舊列） | PR #1257／DEC-223（旗標預設 OFF；P2 見 3187） |
| C-OB-HOLDINGS-INPUT-CONTRACT-1（C 線；僅列 SH | PR #1254（OneBrain 持股輸入契約 docs＋tests） |
| B-UI2-CUTOVER-ROLLBACK-RUNBOOK-DOCS-1 | PR #1259（切換／回退手冊 docs-only；R1～R4 NOT RUN 與部署 SHA 屬 NUI2-CUTOVER／ROLLBACK／#1107） |
| ↳ 註記：UI2-DATA-ITEMS-STALE-UNKNOWN（📌 狀態更新 | PR #1273（main f1be8cd3）；UI2-DATA-ITEMS-REGIME-LOADED-WORDING／POSITION-1 另列未解 |
| GOV-DEC226-SYNC（本 PR #1274；DEC-226＋PROJ | PR #1274（DEC-226＋PROJECT_RULES 第 35 節；main cb11dedb） |
| GOV-HANDOFF-1125（本 PR） | PR #1274（HANDOFF／PROJECT_STATE 2026-11-25 同步） |
| #1298 | PR #1298（main 1e97a288） |
| #1299 | PR #1299（main b9d1ab2c） |
| #1300 | PR #1300（main bd2b356a；N1 局部 HOLD 見 DEC174-N1-STALE-THRESHOLD 主條） |
| #1315 | PR #1315（main c9437dac）／DEC-230（正式生效仍待其 Gate；真持股讀取見 RR1206-CARD-2） |
| #1318 | PR #1318（main 1c1db970） |
| O1-1317-NB-1 去向更新 | PR #1323（main 0cd1c8fc）：reader fetched_at 晚 1 天邊界測試 |
| ↳ O-1317 原建議 1–4 | PR #1317／#1323（O-1317 原建議 1–4 已落地） |
| O1-1318-NB-1 | #1318 PR 描述已更正（NB-1） |
| O1-1318-NB-2 | PR #1324（main 5ed02f83）；常數完整搬移見 P1-S2-CONST-MOVE |
| O1-1318-NB-5 | PR #1324（undeterminable ⇒ policy_detail=None） |
| O1-1315-NB-2 | PR #1315 head 4ba99b80：槽 HTML 出口 escape 測試（tests/test_p3_holdings_slot_escape.py） |
| P3-G05-LAUNCHER-1 | PR #1334（main 0ab77c29）：官方 holdings_operable launcher／shots（fixture） |
| GOV-B3-D13 | AI2 裁示 #1199 c7452770588：0.1 內部位階還原 37＞36＞38＞39＞40／41 |
| DEC178-QB2-MUTATION-SURVIVOR-DENOM、DE | PR #1351（main 0f1eedf4）；D1 突變實測 c7453627479／c7453999524 |
| DEC178-AGENT-LOAD-VERIFY | DEC178-AGENT-LOAD-VERIFY 已結案（見 2479 主條） |
| GOV-B3-D2 | 客戶 c7469103078 已取代原「無論升降一律停手」，現行本文 PROJECT_RULES 18.1 |
| STK-DEDUP-CODE／DEDUP-CODE-A1 | 暫不重做並結案（客戶 #1199 c7498997731；AI2 c7499050672；D1 c7499174632 PASS） |
| NUI2-PLAN1007-P3-T1B-TENSION | closed（DEC-131）：T_new_1b 改驗渲染層無 L2／L3 evidence expander、VM 完整保留（tests/test_ui2_p3_evidence_preservation.py，baseline sha256 釘住） |
| NUI2-P3-FRESH-SYSINFO-HIDDEN | 客戶裁示（DEC-132）：Data Freshness／System Information 維持不在一般 Human UI，由資料與設定的資料健康度承接；不得刪 VM／資料來源／provenance／Evidence |
| UI correction P2 | DEC-133（OneBrain 位置＋台股主圖空槽；SPEC 行標「最新收盤參考」，不代表歷史序列已接；後續 DEC-156 日K／DEC-157 順序） |
| NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER | 已判定且客戶已確認（DEC-133）：以 Wireframes §2.1／§2.2＋DEC-122 Q3=A＋DEC-127＋DEC-117 Q1／Q5 為準 |
