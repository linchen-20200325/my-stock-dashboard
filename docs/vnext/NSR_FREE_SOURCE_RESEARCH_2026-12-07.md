# NSR 合法免費來源研究（研究≠接入；草稿，未經 G1／D1）

> - **授權出處**：`docs/BACKLOG.md` 5.1.9.C L673 既定 next action「研究可用正式來源、單位、發布延遲、PIT（第 40 節 §7）後附推薦方案送客戶；研究結論不得直接接入 production」＋GPT #1199 c7469004640「合法免費來源研究」（AI2 派工，P1 單檔寫入）。
> - **本檔不是**：接入授權、權利裁定（授權條款原文只**摘出處與原文句**，是否合法使用交 G1）、付費建議、fetcher／src／Secrets／UI 變更。研究結論**不得**直接接入 production；換來源／新來源仍走 Decision Gate。
> - **證據標籤**：**FACT-F**＝本次實際讀取頁面原文（WebFetch）；**FACT-S**＝搜尋結果摘要（第二手、未見頁面原文，需 G1／複驗回頭讀原頁）；**FACT-R**＝讀本 repo；**NV**＝未驗，不推測。
> - **缺值語意**：missing≠0、missing≠neutral、proxy≠real data；本檔所有「未取得」＝⬜ 無法判定，不補值。

## 0. 研究執行限制（先看）

本次會話網路只放行少數主機。**實際可讀**：`data.gov.tw`（含 license 頁）、`openapi.twse.com.tw`（僅 Swagger 殼，無端點清單）、`www.twse.com.tw`。**無法讀取（DNS／proxy 403，本檔不推測其內容）**：`fred.stlouisfed.org`、`www.federalreserve.gov`、`home.treasury.gov`、`fiscaldata.treasury.gov`、`opendata.tdcc.com.tw`、`openapi.tdcc.com.tw`、`www.tpex.org.tw`、`www.sitca.org.tw`。因此 §1～§3（美債系列）的來源屬性只有 FACT-S，授權條款**原文未讀到**；§4（TDCC）部分 FACT-F；§5（ETF）多為 NV。逐項失敗原因（WebFetch 子代理＋本機 curl，2026-12-07；皆 NV，不推測內容）：

| URL／主機 | 結果 | 原因（原文摘要） |
|---|---|---|
| `fred.stlouisfed.org`（`/series/DGS2`、`/series/DFII10`、`T10Y2Y`、`T10Y3M`、`/docs/api/terms_of_use.html`、`/legal/terms_of_use.html`） | NOT FETCHED | WebFetch：DNS 解析失敗（`getaddrinfo ENOTFOUND`，工具稱＝主機不在會話允許網域）；curl：`CONNECT tunnel failed, response 403` |
| `www.federalreserve.gov/releases/h15/` | NOT FETCHED | WebFetch：DNS 解析失敗 |
| `home.treasury.gov`（Par Yield／Real Yield／interest-rate-statistics） | NOT FETCHED | WebFetch：DNS 解析失敗；curl：proxy 403 |
| `fiscaldata.treasury.gov/api-documentation/` | NOT FETCHED | WebFetch：DNS 解析失敗 |
| `opendata.tdcc.com.tw/getOD.ashx?id=1-5`、`openapi.tdcc.com.tw` | NOT FETCHED | WebFetch：DNS 解析失敗；curl：proxy 403 |
| `www.tpex.org.tw/openapi/`、`www.sitca.org.tw` | NOT FETCHED | WebFetch：DNS 解析失敗 |
| `openapi.twse.com.tw/` | 讀到但無用（本輪） | HTTP 200，內文僅「Swagger UI」，端點清單為動態載入；G1 另讀 `/v1/swagger.json` 得 143 path（見 §5） |
| `data.gov.tw/en/datasets/search?qs=ETF` | NOT FETCHED | HTTP 500（伺服器錯誤，未重試） |
| `www.twse.com.tw/zh/ETFortune/dividendCalendar` | 未讀 | 本輪未對該 URL 發請求（首頁 FACT-F 已讀；`www.twse.com.tw` 可達） |

已用 WebSearch 補第二手摘要（FACT-S）；同 URL 重試預期同樣失敗，未重試。
**建議（RECOMMENDATION）**：第二輪是否放行上列主機由 AI2／客戶決定（環境網路設定，本切片不變更）；放行前本檔各 NV 不得被當事實引用。

## 1. NSR-US2Y（美國 2 年期公債殖利率）

| 項目 | 內容 |
|---|---|
| 現況（FACT-R） | repo 已有 FRED 取數（`fetch_fred`、`FRED_API_KEY`；`src/compute/risk/risk_radar.py:270` 取 `DGS10`；`src/compute/risk/reconcile.py` 以 FRED `DGS10` 對 Yahoo `^TNX`）。`DGS2` 無 production fetcher（BACKLOG L662；教學頁宣稱 `DGS2`）。 |
| 官方來源（優先） | H.15 Selected Interest Rates（Board of Governors of the Federal Reserve System；FACT-S：FRED 頁標示 Source＝Board of Governors，Release＝H.15，Units＝Percent，Frequency＝Daily）。美國財政部 Daily Treasury Par Yield Curve 為另一官方發布者（**NV**：本次無法讀 `home.treasury.gov`）。 |
| 端點／發布者 | 候選 A：FRED 系列 `DGS2`（FACT-S：標題「Market Yield on U.S. Treasury Securities at 2-Year Constant Maturity, Quoted on an Investment Basis」；FRED API 需註冊取 key，FACT-S）。候選 B：Fed H.15 資料下載（**NV**）。候選 C：Treasury Par Yield Curve CSV/XML（**NV**）。 |
| 單位 | 百分比（FACT-S，FRED Units＝Percent）；`reconcile.py` 註解「% 單位，例如 4.25」（FACT-R）。 |
| 發布頻率／延遲 | 日頻（FACT-S）；實際發布時點／延遲**NV**（需讀 H.15 發布時程）。 |
| PIT／修訂 | **NV**：本次未讀到 H.15／FRED 對修訂的說明；FRED 對有 vintage 的系列另有 ALFRED（FACT-S 見搜尋結果提到 alfred 站），`DGS2` 是否保留歷史 vintage **NV**。未確認前不得宣稱 PIT-safe；as-of 以我方取數時間戳記錄（資料層 provenance）。 |
| 授權條款出處 | FRED API Terms：`https://fred.stlouisfed.org/docs/api/terms_of_use.html`；FRED Legal：`https://fred.stlouisfed.org/legal/terms_of_use.html`（兩頁**本次均未能讀取**）。FACT-S（搜尋摘要，非原文）：FRED 免費使用；部分系列由第三方擁有、非個人使用須向資料擁有者取得許可；2024 年條款新增禁止以 API「store, cache, or archive FRED content」或提供儲存副本予第三方，並禁止批量下載。**G1 須讀原文核證**：上述「快取／儲存」限制與本專案「資料層 Acquire→Store→Provenance」及既有快取是否衝突，`DGS2` 是否帶第三方版權標示。 |
| 費用 | FRED：免費（FACT-S，需註冊 key）。Fed／Treasury：**NV**。 |
| 維護風險 | 低～中：既有 FRED 取數路徑可重用（FACT-R）；風險在條款（快取限制）與 key 管理（Secrets，本切片不加）。 |
| 整合複雜度 | 低（若沿用 `fetch_fred`）；若改官方 H.15／Treasury 直取＝新來源，須 Gate。 |
| 資料語意風險 | 缺值→⬜ 無法判定，不得補 0 或沿用 `DGS10`；FRED 空值（休市日）與「真 0」須可區分；`DGS2` 與 Yahoo `^IRX`／`^FVX` 等**不得**當 proxy 冒充（proxy≠real）。 |
| **RECOMMENDATION** | 以 `DGS2`（H.15 經 FRED）為首選候選，**前提是 G1 核證 FRED API 條款與既有快取／儲存做法相容**；替代：Treasury Par Yield Curve（官方直取，**NV**，條款待讀）。不建議以 Yahoo 類 proxy 取代。 |

## 2. NSR-YIELD-SPREADS（殖利率利差：10Y-2Y、10Y-3M 等；依賴 NSR-US2Y）

| 項目 | 內容 |
|---|---|
| 現況 | `PROJECT_RULES.md` 第 40 節 §3.2 有範圍定義（BACKLOG L663）；repo 內 10Y-3M 僅作內部用（BACKLOG L1278，MKT-RB-YCURVE）。 |
| 來源 | 候選 A（**我方計算**）：同一來源同一日 `DGS10 − DGS2`、`DGS10 − DTB3`（H.15 日頻；FACT-S 僅證實 `DGS2`。FACT-R 更正：repo 內 `DGS10` 有 production 取數（`src/compute/risk/risk_radar.py:270`），`DTB3` 全 repo **0 命中**（先前草稿稱「repo 既用名」為錯，已更正）；3 個月腿僅見教學頁 `src/ui/tabs/tab_edu.py:356` 列 `DGS3MO`（未見 production 取數），10Y-3M 的 production 3 個月腿系列／來源＝**NV**；`DGS3MO`／`DTB3` 之 H.15 屬性與差異亦 **NV**）。候選 B：FRED 預算系列 `T10Y2Y`／`T10Y3M`（**NV**：本次無法讀頁，不確認是否由 FRED 計算、來源標示為何、與我方計算是否一致）。 |
| 單位／頻率 | 百分點（利差）；日頻（隨兩腿）。 |
| PIT／修訂 | 隨兩腿；**NV**。 |
| 授權 | 同 §1；若選候選 B，另須讀 `T10Y2Y`／`T10Y3M` 各頁版權標示（**NV**）。 |
| 費用／維護／複雜度 | 免費（隨 FRED）；維護低；整合複雜度低（純計算，屬資料層）。 |
| 資料語意風險 | 任一腿缺值或日期不齊 → 利差⬜ 無法判定（不得以 0、前值或另一天補）；兩腿日期對齊規則須明定；利差為**衍生值**，provenance 須標「derived: A−B」及兩腿 source／日期；不得與 Market Trend 等語意合併成單一燈。 |
| **RECOMMENDATION** | 候選 A（我方由兩腿計算）優於候選 B：來源單一、可追溯、不新增來源；依賴 NSR-US2Y 先過。候選 B 僅作對帳（**NV**）。 |

## 3. NSR-TIPS（實質利率／TIPS）

| 項目 | 內容 |
|---|---|
| 現況（FACT-R） | repo 查無（BACKLOG L665）。 |
| 官方來源 | H.15（Fed；FACT-S：FRED `DFII10`＝「Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity, Quoted on an Investment Basis, Inflation-Indexed」，Source＝Board of Governors、Release＝H.15、Daily、Percent）；月頻 `FII10` 亦存在（FACT-S）。Treasury Daily Real Yield Curve 為另一官方來源（**NV**）。 |
| 單位／頻率 | 百分比；日頻（`DFII10`）。 |
| 延遲／PIT | **NV**（同 §1）。 |
| 授權／費用 | 同 §1（FRED 條款**原文未讀**）；免費（FACT-S）。 |
| 維護／複雜度 | 低（沿用 FRED 路徑）。 |
| 資料語意風險 | 實質利率（TIPS 市場殖利率）≠ 名目殖利率扣通膨預期的近似；**不得**以 `DGS10 − 某通膨指標` 之類 proxy 冒充 TIPS 實質利率（proxy≠real）；負值為真值，不得當缺值；缺值⬜。 |
| **RECOMMENDATION** | `DFII10`（10Y，H.15 經 FRED）為首選，條件同 §1（G1）；若客戶需 5Y／30Y 另列（**NV**，本次未驗其他期別系列）。替代：Treasury 實質殖利率曲線（官方直取，**NV**）。 |

## 4. NSR-TDCC（集保戶股權分散）

| 項目 | 內容 |
|---|---|
| 現況（FACT-R） | `src/services/data_registry_scanner.py:337` 註解「籌碼集中度(TDCC 集保股權分散,週五更 → weekly 門檻 7/30 日)」；舊 UI 有「集保大戶」（BACKLOG L668）。FACT-R：現行集保取數為**第三方網站爬取**——`src/ui/tabs/chip_radar.py:3,108` 與 `src/data/stock/chip_concentration_fetcher.py:8,54`（`TWSTHR_URL = https://norway.twsthr.info/StockHolders.aspx?stock={ticker}`，註解稱「集保戶股權分散表，每週更新」、經 proxy 並隨機 User-Agent 防爬）。**這不是官方來源**；改用官方（data.gov.tw／TDCC）＝**換來源，屬客戶 Gate**，本檔僅研究、不接入。 |
| 官方來源（FACT-F，`https://data.gov.tw/en/datasets/11452`） | 資料集「Shareholder Ownership Dispersion Table」（集保戶股權分散表）；Agency「Securities and Futures Bureau, Financial Supervisory Commission, Executive Yuan, R.O.C.」；資料由臺灣集中保管結算所（TDCC）提供；CSV 連結 `https://opendata.tdcc.com.tw/getOD.ashx?id=1-5`（**本次該主機不可達，連結未驗**）；OAS API 文件 `https://openapi.tdcc.com.tw/tdcc-opendata-api-docs`（**未讀**）。 |
| 單位／欄位 | 依持股張數級距之人數、股數、占集保庫存比（FACT-S，搜尋摘要）；欄位名稱本次頁面抽取為空（**NV**）。 |
| 發布頻率 | **來源互相矛盾（須複驗）**：頁面抽取（FACT-F，WebFetch 讀英文頁 `/en/datasets/11452`）寫「Every 1 month」、Updated time 2026-12-01 09:36、Publish date 2015-02-10；**G1 另讀中文頁 `/dataset/11452`（G-NSR-RIGHTS c7469916927，FACT-F）：詮釋資料更新時間＝2026-06-26 15:00、更新頻率＝每 1 月、未見 2026-12-01 09:36**——兩值因語系／讀取時點不同並列、**不裁**；資料實際最新一期只有 CSV 端點可證＝NV；搜尋摘要（FACT-S）寫「每 7 天」、最後更新 2026-03-01；repo 註解為週頻（FACT-R：`data_registry_scanner.py:337` 與上列 `chip_radar.py`／`chip_concentration_fetcher.py` 之「每週更新」；**後兩者的出處是第三方網站自述，不是 TDCC／官方證據**）。**本檔不裁**；發布頻率與延遲以 TDCC 官方 API 文件／實測為準（**NV**）。 |
| PIT／修訂 | **NV**：是否只提供最新一期、有無歷史／修訂未知；若僅最新期，歷史 PIT 只能靠我方每期存快照（資料層 provenance），且回補不可得 → 歷史缺值⬜，不得補。 |
| 授權條款原文（FACT-F，`https://data.gov.tw/license`，政府資料開放授權條款第 1 版） | 2.1「perpetual, worldwide, non-exclusive, irrevocable, royalty-free copyright license」，得重製、散布、編輯、改作「for any purpose」；2.2「User can sublicense the copyrights which he/she is granted through 2.1. to others.」；3.2「When User makes use of the Open Data and its Derivative Work, he/she must make an explicit notice of statement as attribution requested …」「If User fails to comply with the attribution requirement, the rights granted under this License shall be deemed to have been void ab initio.」；5.1 提供機關得停止提供全部或部分開放資料、使用者不得請求賠償；4.2 與 CC BY 4.0 相容；7.1 準據法為中華民國法律。**OGDL 條款全文與資料集頁**無 API key、rate limit、快取條款（FACT-F；限定此兩處）；**TDCC 取得端點（`opendata.tdcc.com.tw`）與 TDCC 站台本身的使用條款＝NV**。**權利結論（照 G1 c7469916927，不放行）**：授權為 OGDL 第 1 版，**必須顯名**（3.2；年份／版本號資料集頁未載，不得自編）；取得端點條款 NV；DEC-231 僅涵蓋 11672／11755、**不涵蓋 TDCC**；DG-LIC 對 TDCC 逐資料集未登錄 → **不可放行**。**是否構成可用權利交 G1。** |
| 費用 | 免費（FACT-F：Charge＝free）。 |
| 維護風險 | 中：來源可停供（5.1）；頻率矛盾；欄位／端點穩定性未驗。 |
| 整合複雜度 | 低～中（CSV／OpenAPI；歷史需自存）。 |
| 資料語意風險 | 級距人數與股數**非**「大戶買超」訊號（解讀屬投資邏輯，另走 Audit→Gate）；週期內無更新≠無變化；缺期⬜；不得以 Yahoo／其他來源推估補（proxy≠real）。 |
| **RECOMMENDATION** | 以 data.gov.tw 之 TDCC 開放資料（OGDL 1.0，免費，頁面無 key／快取限制）為首選候選；**接入前**：(1) 讀 TDCC OpenAPI 文件確認欄位、頻率、是否有歷史；(2) 履行第 3.2 條署名；(3) 自建每期快照以保 PIT。替代：TDCC 官網查詢頁（`https://www.tdcc.com.tw/portal/zh/smWeb/qryStock`，**未讀**，且自動化擷取可能違反網站條款，**NV**，不建議）。 |

## 5. NSR-ETF-DIST-COMP（ETF 配息／成分）

| 項目 | 內容 |
|---|---|
| 現況（FACT-R） | 相鄰 `DH-357-DIV-FIELD`（個股配息欄位）、`fetch_etf_holdings`（L1）；口徑與正式來源未查證（BACKLOG L669）。 |
| 官方候選（皆**未驗端點**） | TWSE e添富「配息資訊」頁 `/zh/ETFortune/dividendCalendar`（FACT-F 見選單；頁面本身未讀）；TWSE OpenAPI `https://openapi.twse.com.tw/`（本輪 WebFetch 僅得 Swagger UI 殼；**G1 讀 `openapi.twse.com.tw/v1/swagger.json`（FACT-F，G-NSR-RIGHTS c7469916927）：143 個 path，ETF 相關僅 `/ETFReport/ETFRank`（定期定額交易戶數統計排行月報表）與 `/opendata/t187ap47_L`（基金基本資料彙總表），無 ETF 配息／成分端點**）；TPEx OpenAPI、SITCA（投信投顧公會）、各投信官網＝**NV**（主機不可達）。 |
| 單位／頻率／延遲／PIT | **NV**。配息涉除息日／發放日／基準日多日期，口徑須逐欄確認。 |
| 授權條款原文（FACT-F，`https://www.twse.com.tw/zh/ETFortune/` 使用條款頁 `/zh/terms/use.html`，小標題〈下載軟體或資料〉〈智慧財產權〉；條款頁文字無編號，先前「第 6 項」為版面序，已改引小標題） | 禁止「透過包括但不限於自動化裝置、指令碼、自動程式、蜘蛛程式、爬蟲程式或擷取程式等方式」下載軟體或資料（除非 TWSE 同意）；同條款稱 TWSE 已授權政府資料開放平臺向公眾提供其資料；引用或重製須明確標示來源。頁尾「Copyright © 2023 TWSE. All rights reserved.」。**含意（INFERENCE，非裁定）**：不得爬 e添富網頁；應走 data.gov.tw／TWSE OpenAPI 等官方開放管道。**交 G1。** |
| 費用 | 官方開放資料：免費（若屬 data.gov.tw 資料集則 OGDL 1.0，見 §4；個別資料集須逐一確認，**NV**）。 |
| 維護風險 | **NV**：無可判定的官方端點（見上），端點穩定性、欄位口徑變動、來源可停供（OGDL 5.1 若屬 data.gov.tw 資料集）皆未驗；既有 `fetch_etf_holdings` 的來源與維護狀態亦未查證。 |
| 整合複雜度 | **NV**：未有可接端點，無從評估；配息涉除息日／發放日／基準日多日期口徑、成分涉基準日快照與比重加總，口徑對齊成本待端點確定後才能估。 |
| 資料語意風險 | 配息≠含息報酬；ETF 成分為某基準日快照，非即時；成分比重加總≠100% 時不得正規化補齊；成分缺→⬜；`fetch_etf_holdings`（既有 L1，來源待查）不得因本研究被視為已驗。 |
| **RECOMMENDATION** | 本輪**不足以推薦單一來源**（端點全 NV）。建議：(1) 放行 `openapi.twse.com.tw` 端點清單、`www.tpex.org.tw`、`www.sitca.org.tw` 後做第二輪；(2) 優先尋找 data.gov.tw 上由 TWSE／TPEx 發布的 ETF 配息／成分資料集（本次 `data.gov.tw` 搜尋頁回 HTTP 500，未得結果）；(3) 禁止爬 e添富網頁。 |

## 6. 總表（含是否可進下一步）

| 候選 | 首選來源 | 免費 | 授權原文已讀 | 主要未決 | 下一步（均需客戶／G1） |
|---|---|---|---|---|---|
| NSR-US2Y | FRED `DGS2`（H.15） | 是（FACT-S） | 否 | FRED 快取／儲存條款、延遲、PIT | G1 讀原文；放行 FRED／Fed／Treasury 主機做第二輪 |
| NSR-YIELD-SPREADS | 我方計算（兩腿） | 隨腿 | 否 | 腿的日期對齊、依賴 US2Y | 隨 US2Y |
| NSR-TIPS | FRED `DFII10`（H.15） | 是（FACT-S） | 否 | 同 US2Y；其他期別 | 隨 US2Y |
| NSR-TDCC | data.gov.tw／TDCC 開放資料 | 是（FACT-F） | **是**（OGDL 1.0） | 頻率矛盾、有無歷史、端點可達性 | 讀 TDCC OpenAPI；署名；快照策略 |
| NSR-ETF-DIST-COMP | 未定 | NV | 部分（TWSE 條款） | 官方端點全 NV | 第二輪研究（需放行主機） |

## 7. 揭露

- **核證範圍（G1，唯讀、只核證不放行）**：`#1199 c7469916927`（G-NSR-RIGHTS）與 `c7469951347`（G-NSR-RIGHTS-R2，五項差額已落實）。**已核證**：NSR-TDCC 的條款層證據（data.gov.tw 資料集頁＋政府資料開放授權條款第 1 版全文，署名義務 3.2）、TWSE 使用條款對自動化下載之限制、TWSE OpenAPI `swagger.json` 無 ETF 配息／成分端點。**仍為 NV、未核證**：FRED／Federal Reserve／Treasury 之授權條款（本會話與 G1 沙箱皆不可達，FRED 條款摘要僅 FACT-S 搜尋摘要）、TDCC 取得端點站台條款、TPEx／SITCA／投信官網。
- **本檔不得作為授權依據**：不是權利裁定、不是取得／存放／顯示授權、不是接入授權；FRED／Fed／Treasury 相關內容（NSR-US2Y／YIELD-SPREADS／TIPS）的授權一律 **NV**，不得以本檔引文當條款原文；TDCC 條款層無禁止字句亦不等於可放行（取得端點條款 NV、DEC-231 不涵蓋 TDCC、DG-LIC 逐資料集未登錄）。
- 本檔經 G1 權利核證與 D1 非作者 QA（D-QA-1388）；以上核證範圍外之內容仍為單組撰寫。
- FACT-S 條目取自搜尋結果摘要，**可能不準**；後續須回讀原頁。
- 未改任何 src／tests／workflow／Secrets；未呼叫任何付費服務；未寫 fetcher。
- 本檔不放行任何 Gate；所有 HOLD 不變。
