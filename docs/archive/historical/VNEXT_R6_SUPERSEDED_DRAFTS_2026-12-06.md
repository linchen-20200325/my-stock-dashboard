# docs/vnext 已被 R6 整份取代之草案分冊（歷史分冊；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`docs/vnext/` 下兩份檔（整檔）與一份檔的一段，依 STK-GOV-VNEXT-CLASS-1（AI2 派工；口徑 #1199 c7457724761）自 main `4bd4461a` **逐字**搬入；原位改留指標（含 sha256）。
> **定位**：歷史證據。現行目標＝CURRENT_TARGET R6（[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)）／`docs/DECISIONS.md` DEC-236；現行契約＝`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`（含 §13）。本分冊內的「現行」「推薦」「Dark-only」「批次授權」等字樣皆為**搬移前原文**，不再是現行規則；其所列批次（D1～I5）**一律未授權**，現行授權只以 DECISIONS／BACKLOG／#1199 為準。
> **逐字核對**：每段 `BEGIN-VERBATIM`／`END-VERBATIM` 註解之間＝原檔位元組（`git show 4bd4461a:docs/vnext/<檔名>`）；段內不改一字；sha256 為原檔整檔位元組雜湊（`tests/test_vnext_archive_volume.py` 逐段重算）。
> **搬移判準**（三條全成立才搬）：①整份被 R6 取代；②無任何 consumer（tests／src／scripts／守衛）引用；③無未結義務（無具名 Gate 本文、無安全回歸條款）。

## 索引
- `NEWUI2_BLUEPRINT_TO_CLAUDE_BUILD_HANDOFF_2026-11-06.md`｜7611 bytes／50 行｜sha256 `bc6db01d186f61241174503a0c66a32f567b410809b438a0bf3c48ec4034bd9c`
- `NEWUI2_LEGACY_REUSE_REPLANNED_FIVE_PAGE_BLUEPRINT_2026-11-06.md`｜7195 bytes／41 行｜sha256 `32fd0bd1b997acd975268ddbf39ae0fbc750392f1f42ce5ce2185150bd0236dc`
- `ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE_2026-11-06.md#s3-s4-L31-L50`｜（段級；原檔 §3『三方案』＋§4『每頁入口職責』）｜2536 bytes／20 行｜sha256 `396e6741844098e4167fc3064c2dc5064dd6de49646de38500b8ae4b5a8357f2`

## NEWUI2_BLUEPRINT_TO_CLAUDE_BUILD_HANDOFF_2026-11-06.md

<!-- BEGIN-VERBATIM NEWUI2_BLUEPRINT_TO_CLAUDE_BUILD_HANDOFF_2026-11-06.md sha256=bc6db01d186f61241174503a0c66a32f567b410809b438a0bf3c48ec4034bd9c -->
> **歷史／適用性引言（2026-11-07 抽出）**：本檔自 Draft PR #1030（head 1e5afee1） 原內容抽出保存（來源分支 `docs/newui2-data-page-trend-onebrain-pdf-20261106`），抽出日期 2026-11-07。
> 此為歷史草案／研究材料，**不是現行施工依據**；現行方向以 DEC-142／DEC-146 與 `NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md` 為準。
> 補註：基準為舊 main，大半已過時；以 DEC-146 Gate 文件與 #1051 快照為準。

# New UI2｜設計 → Claude Code 分批施工交接（2026-11-06）

> **本檔為設計與執行交接清單，不等於已核准所有 Layout、來源或 OneBrain runtime。** 客戶指示：「目前就先這樣規劃，後續藍圖寫入、讓專案 AI 寫 code 的陸續工作交給 ChatGPT。」ChatGPT 負責藍圖／規格治理、獨立驗收與 Claude Code 的分批施工提示；Claude Code 負責 New UI2 產品施工。**不能藉此委派自行越過既有 Gate。**
>
> 基準 main `343f0e0e`（2026-11-06 查核）。目前 Draft：#1022 統一藍圖、#1027 W-11、#1029 市場/標的線框、#1030 本批擴充；#1023/#1025 是另一組資料架構工作，優先避免共同檔案及契約衝突。#1028 已合併（W-11 presentation-only）。開工前必須重新檢查最新 main／Open-Draft PR／diff／CI／branches，以下 SHA 與編號不是永遠最新。

## 一、已確立的產品方向（仍需依最新正式 DEC 逐項核對）

1. 五頁：📊 市場／🎯 標的／💼 持股／👤 我的／🗂 資料。**獨立資料頁**集中來源健康總表與抓不到的清單；其他投資頁只保留判讀必需的缺值/日期/來源，不放完整診斷牆。
2. 💼 產業曝險/集中度對**個股與 ETF**皆適用；直接持股分類與 ETF 成分股 Look-through 分開，若成分權重來源/日期不足，不得假冒完整穿透曝險；正式計算與來源另 Gate。
3. 財報體檢：第一版 `financial_health_engine.py`、`shared/financial_health_thresholds.py`、`fin_trend_score.py`、`fin_health_diff.py` 既有財務能力保留。🎯 個股頁只顯示最重要財務安全/獲利/趨勢/警示；完整證據給獨立、headless Digest，不改既有財務公式或門檻，不用姓名命名功能。
4. 📊 前夜美股（SOX/IXIC/SPX/DJI 等）＋外資/散戶籌碼；整合 PDF 的**研究方法**而非當下價格。美股最近完整收盤與下一台股交易日需正確對齊，不能因一個市場下跌就預言台股必跌。
5. OneBrain 所有回覆**白話文**；分頁專家入口（市場／標的／持股／資料；👤 設定優先）、加總結 OneBrain。每頁可做 scoped evidence 分析，最終總結需回查同一個 Evidence Ledger 的來源和反證；不是把各 AI 文章再丟給第二個 AI 讓錯誤放大。
6. 前瞻顯示 **短期／中期／長期**，不是「3／6／9 個月」固定時間。時間窗精確界線、推理/模型規則未核准前不可自造百分比、期望報酬或買賣結論。
7. **資料/AI 嚴格隔離**：OneBrain 禁止自行連外、爬取、搜尋新聞、呼叫未授權 API，不能直接讀 UI Session/DOM 或回寫資料；所有資料只能由治理核准的資料層 adapter 提供，並經驗證標準化後成為可追溯 Evidence/Digest。缺資料則部分分析／無法判定。
8. **Token 防遺漏**：Required Evidence Manifest、各域引用報告、分批/按需 internal read-only retrieval、負面證據保留、確定性 coverage Gate、快取的資料版本與時效核對；不得 silent truncate。Digest semantic completeness 與 UI compression 分軌 QA。
9. Dark-only（DEC-138）；手機現有 ☰/JS_V4與 390×844 ≥160px 守衛不可退化。💼 W-11 已核准手機序：⑤市場端水位 → OneBrain → 產業集中度 Primary → 持股表；不得復活過時 W-11 排列。

## 二、分批優先順序及授權邊界

| 批次 | 工作 | 允許的安全範圍 | 必要 Gate / 驗收 |
|---|---|---|---|
| D1 | 統一藍圖收斂與 PR 衝突處理 | docs-only；對帳 #1022/#1027/#1029/#1030 與已核准 DEC；舊文字 append-only 註明 superseded | 確認最新主線、獨立 QA、文件一致，未核准 Layout 仍 PROPOSED |
| D2 | 五頁＋每頁 OneBrain 入口視覺線框 | 390/1440 HTML／文字線框、頁責任、空槽與元件位置；不動產品 src | 使用者視覺核准；手機 nav 第五項、a11y與抽屜安全 Gate |
| D3 | 財報 L1 精簡與籌碼/持股分類資料血緣 | read-only producer→canonical→VM→Digest coverage 及重用矩陣；不自建新門檻 | 資料契約/缺值/單位/時效/測試證據；不得觸 Work A 正在改的資料檔 |
| I1 | 已核准布局的小批 New UI2 presentation 實作 | 每批 ≤3 項，專用 Claude branch/PR；沿用正式資料可用性空槽 | 390／1440 實測、Visual Fidelity、獨立 QA、完整 CI；不含 Auth/新來源 |
| I2 | 五頁資料健康度的資料契約與顯示 | 共用單一可追溯 health source，移去「資料」頁，不複製二套真相 | 新導航/資料 Schema/權限 Gate；不能誤判 Source Health＝Market Safety |
| I3 | OneBrain 輸入證據覆蓋稽核 | read-only end-to-end lineage 與 deterministic Coverage Matrix | 無新 API/欄位、無 LLM 上線前可先稽核 |
| I4 | OneBrain scoped analysis/global summary runtime | **未授權實作**，先出架構與安全驗證計畫 | High Gate：Digest schema、內部 evidence store、Source allowlist、無外連能力、Token/成本、分域 cache、正反證、模型/權限測試 |
| I5 | ETF 穿透/新聞訂單/預測定義/實際投資動作 | **未授權實作**，需分別 Source/Domain/Risk Gate | 同步時間/資產曝險分母/事件查證/模型 OOS/正式 Risk Cap/Single Action Authority |

**Stop conditions**：新增/變更 Layout、不可逆操作、Auth、寫入、投資公式、Risk Cap、System Action、外部來源或資料契約、Digest schema、JS_V4、CI/QA 真錯誤、與 Claude/Work A 活躍工作相衝突，均依既有治理停手裁示，不自行繞過。

## 三、Claude Code 施工提示／合併治理

- ChatGPT 準備每批可複製的 Claude prompt，附 Model＋Effort；低風險 presentation/docs → Sonnet / Medium；跨資料源/Digest/安全/風控 → High（必要時 Opus）。
- **每次產出下一批提示前重新獨立查 GitHub Verification Gate**，HANDOFF/PROJECT_STATE 不能替代 main SHA/PR/diff/CI。
- ChatGPT Work 的 docs/資料清理支線與 Claude App 實作必須分工，遇衝突 Claude 優先；不直接推 main、不刪除他人歷史 branch。
- 每批 ≤3 項安全改動，獨立 PR，保留原有功能及完整 Evidence，先測試/獨立 QA/CI 再依治理合併。
- 完成的決策、未完成、差異與下一接手點同步現有 `docs/DECISIONS.md`、`docs/BACKLOG.md`、`docs/HANDOFF.md`，而非創建平行永久狀態檔。
- **自動持續跨時段執行不是本次對話的能力承諾**：本檔確保下一個 Claude 或 ChatGPT session 可接手；任何未完成工作不因本回覆被宣稱已做。

## 四、當前交接位置
- #1030 是設計追加 Draft，**不是已合併正式施工契約**；其設計檔可供檢閱，需避免直接 rebase 未經 QA 的分支而覆蓋 #1029/#1027 的 BACKLOG append。
- 本批文件與 #1030 新增設計互相引用；HTML 草稿仍是獨立 artifact，不代表 Streamlit 實作。
- 客戶目前表示「先依此規劃」，即規劃方向收斂；不能把所有細節（第五頁像素、各 AI 按鈕位置、正式資料與模型權限）自動視為施工批准。
<!-- END-VERBATIM NEWUI2_BLUEPRINT_TO_CLAUDE_BUILD_HANDOFF_2026-11-06.md -->

## NEWUI2_LEGACY_REUSE_REPLANNED_FIVE_PAGE_BLUEPRINT_2026-11-06.md

<!-- BEGIN-VERBATIM NEWUI2_LEGACY_REUSE_REPLANNED_FIVE_PAGE_BLUEPRINT_2026-11-06.md sha256=32fd0bd1b997acd975268ddbf39ae0fbc750392f1f42ce5ce2185150bd0236dc -->
> **歷史／適用性引言（2026-11-07 抽出）**：本檔自 Draft PR #1030（head 1e5afee1） 原內容抽出保存（來源分支 `docs/newui2-data-page-trend-onebrain-pdf-20261106`），抽出日期 2026-11-07。
> 此為歷史草案／研究材料，**不是現行施工依據**；現行方向以 DEC-142／DEC-146 與 `NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md` 為準。

# New UI2｜以第一版有效能力重整五頁藍圖（2026-11-06）
> 客戶本輪要求「重新規劃，如果建議保留的部分是……」，句尾未完整，但上下文是要求把前一輪 Old UI reuse audit 的推薦項納入 New UI2。此文為**保守暫定設計提案**，待使用者進一步修正；不得把未說完的話推定為額外授權。Main basis `343f0e0e`、本 PR #1030 最新 Legacy Reuse Audit；開工前重驗 GitHub。Docs-only，不動 production/RuleIDs/Schema/舊 UI。
## 1. 最小三路線
|方案|速度與 Token|風險|裁定|
|---|---|---|---|
| A 整搬舊 UI/Prompt|初期快，但冗長|舊式過度行動、缺資料誤判|不採|
| B 全部重寫|最慢且昂貴|公式漂移、資料/AI 耦合|不採|
| C **重用 L0/L1/L2 確定性核心＋headless Evidence＋極簡 UI2 projection**|較快、可逐項驗|需要 lineage audit|推薦|
## 2. 五頁一覽
|頁|L1 畫面|完整 AI evidence|不准誤搬|
|---|---|---|---|
|📊市場|市場位階與已核准 Risk Cap、台股/國際兩軸、前夜美股、外資籌碼、短/中/長研究摘要|16 指標、ADL、景氣/利率/匯率、外資/投信/融資/期貨、多市場共振與反證|舊 SOX×DXY 的「重壓／減碼」語句、未核准台股/國際趨勢結論|
|🎯標的|市場精選/查一檔雙模式、公司財務安全、獲利品質、營收趨勢、估值、籌碼、產業機會|FH_* 體檢項、歷史現金流、月營收×季報（legacy 65/35）、改善/惡化、集保散戶人數/大戶比例、價值/成長候選及所有反證|散戶人數≠散戶持股比例；財務完整度不足不得高評級；65/35 非新交易規則|
|💼持股|目前持有、單檔/產業直接曝險、集中度、OneBrain 持股摘要、必要警示|持股各公司財務/法人/重大事件、ETF 穿透證據、重疊與風險上限|ETF 成分資料不足時不得報出完整穿透集中度；不可另算 Risk Cap|
|👤我的|帳戶、Sheet、通知、設定、權限|設定/稽核資訊；不暴露 secrets|不複製資料健康牆/不產生交易指令|
|🗂資料|全站來源健康度／失敗／過期／未接線總表及可追溯細節|Capability/Data State 和 Evidence coverage diagnostics|網路刷新與寫入需另 Gate；不能缺值補零|
## 3. 財報精簡不丟證據
保留 `financial_health_engine` 確定性結果、`financial_health_thresholds`、`fin_trend_score`、`fin_health_diff`，UI 只呈現財務安全、獲利、營運改善/惡化及重要風險。原始明細、N/A/期限/錯誤及反證必保存在 approved canonical/Evidence，OneBrain 與總結可按 scope 讀取。Old AI prompt 不能作唯一計算真相。
## 4. OneBrain 總架構
四個主要 page-specific AI 入口 + 一個 global reviewer（👤我的優先 deterministic 輔助）。相同 headless Complete Evidence Ledger，required manifest/內部只讀索引、分批 evidence pack、可檢驗 coverage、負面證據強制保留、快取版本和日期驗證。**AI 不自行抓外部數據**。各 AI 都輸出白話：目前怎麼了／為何重要／支持與反證／有何不知道／接下來觀察什麼。只輸出短、中、長，而非固定 3/6/9 月。正式單一行動權威及 Risk Cap 不由模型取代。
## 5. 第一版能力三種承接等級
A **優先重用既有算好的來源**：財報 FH/跨期、三大法人、已存在國際序列、Risk Cap/Regime、missing/freshness；
B **整理後再接**：集保籌碼、產業熱力與資金流、跨季選股及 forward test、ETF 成分穿透、歷史新聞/事件；
C **研究候選不得啟用**：大盤 EPS×PE（缺正式 index forward EPS）、缺貨/大訂單的未核實敘事、正式短中長預測公式、舊 UI 自行下單與武斷多空文案。
## 6. 施工順序及停手
1. 綜合 #1022/#1027/#1029/#1030 的視覺提案、五頁導航與資料頁，把時效與資料問題先設計為正確 disabled/unknown 狀態；取得客戶視覺核准。
2. Claude Code 分 1~3 項安全批次完成 approved presentation-only，保持 390/1440/a11y 和現有 W-11 手機順序；避免衝突 Work A 所有正在改動的資料契約。
3. 獨立 lineage/Gate 稽核 producer→canonical→Domain→Digest→LLM→Page；按 A/B/C 層級逐個接線。未過 High Gate 不改 AI runtime/LLM tools/訊號門檻/新來源。
4. 獨立 QA／CI／合併後同步正式治理文件，不能把此暫定設計文件視為已經 merge 或 production 已實作。

## 7. 2026-11-06 最新 OneBrain 架構（取代舊「每頁一個獨立 AI」與泛泛總結文字）
- 使用者提供基金專案的**架構參考**：唯一 Canonical Data → 可追溯 Evidence Registry 與確定性 Domain 計算 → UI ViewModel 與 Decision Digest **雙投影** → **同一 OneBrain 協調六個領域分析單元** → 全域整合/反證檢查 → 所有使用者可見的白話文分析。**只借架構，不搬基金 NAV、配息、同類基金、換檔等專用公式或資料**。
- 台股六個領域分析單元：①市場趨勢（台股/國際/景氣）；②籌碼資金（外資/投信/融資/集保）；③財報品質（EPS/營收/OCF/FCF/財務體檢）；④產業前景（AI/CSP/訂單/產業供需，僅 approved research context）；⑤持股風險（直接/ETF 穿透/集中度/公司事件）；⑥資料稽核（完整性/新鮮度/缺失/矛盾）。這是**任務分域**，不是六個不連動 AI，也不是強制每次跑六次 LLM。
- 四個主要分析分頁可有自己的 scoped OneBrain 入口；👤我的優先登入/設定/稽核；另設全域總結 OneBrain 交叉比對領域報告並回查 evidence IDs、正反證、資料日期和 coverage manifest；總結不能只對 AI 文字做二次潤稿。
- 所有 OneBrain 報告均用**白話文**：一句話現況→短/中/長→支持與反證→無法確認之處→下一步追蹤；歷史研判和預測不得冒充已發生事實。**短/中/長不等於固定 3/6/9 個月**。
- 只有已核准 adapters 取得外部資料，OneBrain 本體**無任意網路搜尋、新 API、資料寫入權限**。完整 headless evidence 不從 UI 卡片/Top-N 萃取；token 限制以分批、內部只讀回查、manifest + deterministic coverage gate 解決，不能 silent truncation。
- 舊規則衝突：main 的四頁上限、👤我的內建完整資料健康度、桌機左 rail、手機抽屜 JS_V4 的**呈現布局**，將由使用者最近核准的五頁＋頂部導航/Sheet/右上帳號取代。真正刪除程式/JS_V4/guard 或改 auth，必須另行完成正式 DEC/Active Contract/路由/瀏覽器 QA；**歷史決策原文與安全守衛不得直接刪除**。
- 新 UI2 **Dark-only**；基金截圖僅供導覽與 OneBrain 佈局參考，禁止將基金領域決策搬到股票專案。
<!-- END-VERBATIM NEWUI2_LEGACY_REUSE_REPLANNED_FIVE_PAGE_BLUEPRINT_2026-11-06.md -->

## ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE_2026-11-06.md#s3-s4-L31-L50

<!-- BEGIN-VERBATIM ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE_2026-11-06.md#s3-s4-L31-L50 sha256=396e6741844098e4167fc3064c2dc5064dd6de49646de38500b8ae4b5a8357f2 -->
## 3. 三方案（Token × 正確性 × 速度）

| 方案 | 原理 | 缺陷/效益 | 結論 |
|---|---|---|---|
| A 每頁一套完全獨立 AI＋獨立資料輸入 | 每頁自做 prompts / 新聞讀取 / 財務來源 | 重複資料、費 Token、跨頁衝突與多套 Action Authority | 不採 |
| B 全站共用一個一次性超長 prompt | 一次裝全部 evidence | 超 context、lost-in-the-middle、低價值資料擠掉反證 | 不採 |
| **C 共用 Evidence Ledger + per-page scoped analysis + on-demand global synthesis** | 5 頁各有獨立提問入口，視需要讀取自己域的資料包；Global 用同一份 ledger 補足其他關鍵域 | Token 可控，保持獨立責任與全域結論 | **推薦（設計）** |

## 4. 每頁入口職責（只做入口設計，不承諾每次都呼叫 LLM）
| 頁 | 可見入口 | 最小 domain pack | 跨域必要情境 |
|---|---|---|---|
| 📊 市場 | 「🤖 分析市場」 | 台股與國際序列、前夜美股、法人籌碼、宏觀研究 | 遇重要持股／產業風險可檢索完整已核准證據 |
| 🎯 標的 | 「🤖 深度研究此檔」 | 財務體檢、營收、EPS、估值、籌碼、已核准新聞／訂單 | 需同步讀大盤及該產業，不能用局部價格圖代替 |
| 💼 持股 | 「🤖 分析持股風險」 | Portfolio + ETF 穿透可得度、持股財報及負面事件 | 需全市場風險 Context 與公司來源 |
| 👤 我的 | 「🤖 說明設定／稽核」候選 | 已核准設定、決策證據與覆蓋報告 | 不展示憑證、不可執行登入與寫入 |
| 🗂 資料 | 「🤖 解釋資料缺口」候選 | capability、data state、freshness、失敗原因與 lineage | 不自行 retry/fetch/new API；診斷非投資動作 |

- 預設**用於使用者當頁上下文**，而不是 UI 所見的 Top N：依核准的內部 evidence ID 對全部 relevant facts 檢索。跨域需求由同一 planner 提出 typed 的 internal-only read。問題要求「全站短中長」、「持股對市場」時切到 global integration，並對 Required Evidence Matrix 作 deterministic coverage gate。
- 出於成本，必要時用純計算／模板而非 LLM（例如資料頁缺欄清單）、snapshot/content-hash + as_of cache 和 delta analysis。**不以「每頁 1 顆入口」代表必須每次開頁發 1 次昂貴推理**。
- OneBrain runtime 應禁止網際網路搜尋與所有未核准外部取數工具；所有 approved news/data 只能由 AI 外的資料層接入。無法取得就明確 partial/unavailable。
<!-- END-VERBATIM ONEBRAIN_PAGE_ENTRY_AND_FINANCIAL_HEALTH_REUSE_2026-11-06.md#s3-s4-L31-L50 -->
