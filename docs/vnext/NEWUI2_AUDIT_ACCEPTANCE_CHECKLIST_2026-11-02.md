# New UI2 Audit／Acceptance Checklist（現行驗收清單）

- **位階**：現行驗收清單。依序服從 `CLAUDE.md`（入口）→ `PROJECT_RULES.md` → `docs/DECISIONS.md` → 現行產品目標 [`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`](NEWUI2_CURRENT_TARGET_R7_2026-12-07.md)（以下稱 **R7**，唯一現行產品目標）→ 本檔。呈現語意依 [`NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md)（以下稱 **AC**，R7 之下的呈現契約）。本檔不新增規則、不新增產品目標；與上列文件衝突時以上列為準。
- **用途**：每一個 New UI2 相關 PR（含 docs、契約、PORT、頁面、Aggregator、cutover）在宣告完成前，由**非實作者**的獨立 QA 逐項勾選；不適用的項目寫「N/A＋理由」，⛔ 留白。完整稽核證據寫進 PR 描述，**本檔一律保持未勾選**（勾選記錄屬各 PR，不屬本檔）。
- **現行驗收對象**：R7 §2 的五頁（市場／標的／持有／我的／資料與設定）；桌機左導覽、手機上方五格（320px 自然折行、無水平捲動）、明亮預設。「四頁」「手機底部四格」是舊口徑，不是現行驗收對象。
- **出處縮寫**：〔R7 §n〕＝R7；〔AC §n〕＝AC；〔MC §n〕＝`NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md`；〔DEC-n〕＝`docs/DECISIONS.md`；〔PR 第 n 節〕＝`PROJECT_RULES.md`。歷史文件（Freeze、Wireframes、Architecture Gate 等）只作能力與邏輯參照，不是驗收依據；其內舊口徑不得被當成要求。
- 條目來源：標〔DEC-n〕者為客戶裁示；未標者為整理自上列現行文件的驗收問法，客戶可推翻。

---

## §1 每批 PR 驗收六問〔DEC-122 §45；`.github/PULL_REQUEST_TEMPLATE.md` 引用本節〕

- [ ] **What changed?**
- [ ] **What did NOT change?**
- [ ] **Which contract?**（R7／AC 條號；DEC 編號；Aggregator 契約版本）
- [ ] **What tests?**（含 mutation：拔掉守衛必轉紅）
- [ ] **Any semantic change?**（只是 UI → 必須明示 **No investment semantic change**）
- [ ] **Any missing capability?**（對照能力盤點；能力消失＝⛔，除非經客戶 Gate）

## §2 測試守衛 G1～G12（測試守衛編號，與 Decision Gate 無關）

- [ ] G1 層登記：`src/ui2/` 進 c3 `_PATH_LAYERS`／`_MODULE_LAYERS`；`app_ui2.py` 進 `_SCAN_FILES`（L6）；meta 測試「每檔層別非 None」
- [ ] G2 VM 純度：⛔ import `streamlit`／`src.ui*`／`src.data*`／`requests`；⛔ `session_state`；⛔ 聚合動作（Real feed 檔以具名 `FEED_FILES` 扣除，另有 G2F）
- [ ] G3 Presentation Slice independence：Top5／Top10／collapsed／never-rendered 四情境 `context` 逐欄相等
- [ ] G4 UI2 獨立性：⛔ import Legacy New UI／Old UI／`app`；`src.ui_v2` 只走明列允許清單
- [ ] G5 資料語意恰五態：VM 欄位狀態 ∈ {ok, missing, stale, unavailable, not_evaluated}；⛔ 映射 0／中性／續抱／safe
- [ ] G5′ 三軸語意邊界〔DEC-124〕：資料語意**恰五態**（OK／Missing／Stale／Unavailable／Not Evaluated）；`⬜ 尚未提供`＝capability state（Preview-only、`state` 為 None、⛔ 第 6 資料態、只在允許清單檔出現）；Unable to Determine（`⬜ 無法判定`、`⬜ 未評估／資料不足`）≠ Not Evaluated（不同值、不同字樣、不同表）；三者互斥、⛔ 帶值
- [ ] G6 Risk Cap 不得 unrestricted add（表格驅動）
- [ ] G7 Single Action Authority：動作字串 ⊆ deterministic 原名；⛔「減碼 1/2」「全出」
- [ ] G8 手機第一屏量測（390×844）；桌機 1440×900
- [ ] G9 Producer 禁令：⛔ `*_apply`、`gemini_call`、`post_gemini`、`build_ai_summary`、`run_agent`；⛔ 寫非 `ui2_` 前綴 session key（R7 §10 已核准的跨頁返回四 key 與 `theme` 白名單依其具名 Gate 與 BACKLOG 條目，不自行擴張）
- [ ] G10 入口 boot smoke＋floor 守衛涵蓋 `app_ui2.py`
- [ ] G11 路由毒化（cutover 批）：毒化 UI2 → `?ui=1`、`?legacy=1` 仍完整載入
- [ ] G12 術語：顯示字樣取已核准字樣表；⛔ 偏多／中性／偏空
- [ ] G2F／G9 加性守衛（Real feed）：AST 守衛為 defense-in-depth、**非窮舉**；主要 no-write 證明＝runtime session 紀錄器＋socket guard＋檔案指紋（見 §16）

## §3 五頁第一屏〔R7 §2；AC §3；先手機 390×844、後桌機 1440×900〕

R7 §2：每投資頁首屏摘要→核心圖表→詳細資料→頁底白話分析（頁底單一 OneBrain 槽）；「資料與設定」無投資 AI，唯一全站四軸與完整明細（首屏摘要及覆蓋範圍→完整逐項可篩選清單→進階診斷預設收合）。各頁「應有／不應有」逐頁要素以 AC §3 為準，本節不重抄。

| 頁 | 現在狀態 | 是否需要行動 | 下一步 | 主 CTA（或 N/A＋理由） | 首屏必要項（依 R7 §2／AC §3） |
|---|---|---|---|---|---|
| 市場 | [ ] | [ ] | [ ] | [ ] | [ ] |
| 標的 | [ ] | [ ] | [ ] | [ ] | [ ] |
| 持有 | [ ] | [ ] | [ ] | [ ] | [ ] |
| 我的 | [ ] | [ ] | [ ] | [ ] | [ ] |
| 資料與設定 | [ ] N/A（無投資判斷）；改驗首屏摘要與覆蓋範圍 | [ ] | [ ] | [ ] | [ ] |

- [ ] **先手機、再桌機**〔客戶 (5)-9〕：PR 附手機截圖在前
- [ ] 手機：頂部五格、320px 自然折行、無水平捲動、內容單欄；桌機：左導覽固定；明亮為預設，暗色／刷新偏好屬「資料與設定」
- [ ] Visual Fidelity：已核准視覺條款（AC §14）逐條對照；**Decision Density**（⛔ 第一屏 20 張 cards、大表、工程文字、raw JSON）＋**Text Reduction**（結論 → 圖 → 細節）
- [ ] 台股慣例紅漲綠跌平盤灰（DEC-156）；顏色不是唯一資訊，狀態一律配文字
- [ ] 手機底部／頂部導覽餘裕：量測口徑以各批 `viewport_measurements*.json` 與判定器 `tests/ui2_viewport/measure_viewport.py::THRESHOLDS` 為準；餘裕不退化（不縮字、不刪資訊）

## §4 資料語意與缺值〔DEC-124；`PROJECT_RULES.md` 第 40 節 §1〕

- [ ] Missing＝`⬜ 資料未取得`；Stale＝`⚠ 過期 N 天`；Unavailable＝`🔴 來源目前不可用`＋原因；Not Evaluated＝`⬜ 尚未評估`——四者不混用
- [ ] missing ≠ 0；missing ≠ HOLD；missing ≠ neutral；unavailable ≠ safe；not evaluated ≠ safe；proxy ≠ real
- [ ] Not Evaluated（規則／計算尚未執行或不在本次範圍）與 Unable to Determine（已進入判定、必要輸入 Missing／Unavailable／Invalid／insufficient）**分開呈現、⛔ 合併**；無法判定 ≠ safe／neutral／no action／無需調整／可加碼
- [ ] `⬜ 尚未提供` 只表示功能尚未實作／接線（capability），⛔ 寫成資料品質態或「第 6 個資料語意態」；Capability 欄位原因句不含「資料未備／資料未取得／尚無資料」、Missing 欄位不含「尚未開放／尚未提供」
- [ ] 零分母或未定母集不顯示 0%、100%、0/0，一律「無法判定」；真 0 須有證據〔R7 §3〕
- [ ] 冷啟動＝灰色說明（⛔ 紅）；紅色兩義文字不同（真錯誤 vs `🔴 Risk Cap 超限 · 禁止新增曝險`）
- [ ] 每卡 value／state／as_of／source；⛔ 共用全域更新時間；缺 as_of → `⬜ 資料日未提供`
- [ ] 畫面無例外型別名（`\w+(Error|Exception)`）、無工程字樣詞彙；錯誤原文只進 log、不上畫面、不進 snapshot

## §5 Risk Cap〔Q1=A of DEC-122〕

- [ ] 目前曝險或有效上限任一不足 → `⬜ 無法判定`；⛔ 等同 NOT_EVALUATED；⛔ 渲染成 OK／綠／safe／「今日無需調整」；⛔ 帶值；⛔ 新增 Risk Cap 規則或數值
- [ ] 無法判定時加碼類 ⛔ 以無上限呈現；加碼列標「Risk Cap 無法判定」
- [ ] ⛔ 自行發明曝險分母／現金／總資產／替代值
- [ ] ⛔ 新增 Risk Cap 百分比顯示面；建議持股區間 ⛔ 寫成已啟用 Portfolio Risk Cap

## §6 Single Action Authority〔客戶 (5)-8；R7 §7〕

- [ ] 動作只來自 System Action State（Aggregator 實作前：既有正式分支原名，或 `⬜ 尚未提供`）；分支原名照寫，「加／留／換／減」只是排版
- [ ] 「今日無需調整」只在計入組皆 0 且 0 未評估、0 不可得
- [ ] ⛔「減碼 1/2」「全出」；⛔ UI 自己創造正式投資規則；⛔ OneBrain／AI 產生 action〔R7 §7：已核確定性規則是唯一正式 Action／Risk Cap 來源，OneBrain 只解釋〕
- [ ] Aggregator 完成前，市場頁舊警示標 source／scope、⛔ 冒充 System Action State、⛔ 第二套 Action Authority；與持有頁衝突時並列揭露（⛔ 自行選一邊）

## §7 System Action Aggregator 禁止清單〔Q2；客戶原文逐字〕

- [ ] 新增投資規則
- [ ] 新門檻
- [ ] 新比例
- [ ] AI action
- [ ] 改寫既有 deterministic result
- [ ] 覆寫 Risk Cap
- [ ] 自行決定減碼 1/2／全出
- [ ] portfolio write
- [ ] Sheet write

（每項須勾「未發生」並附證據；任一發生 ⛔ 合併。）另：
- [ ] 屬新 runtime component：**implementation Gate 已由客戶核准**才可有實作 PR〔Q2〕
- [ ] Aggregator 測試 A-T1～A-T10 全綠；市場與持有同一 canonical action source（A-T11）

## §8 Preview 成本控制〔Q1，客戶原文〕

- [ ] 架構／UI 驗收優先使用 fake／snapshot／view-model scenario
- [ ] 真實外部資料只在 real-data acceptance 或必要人工驗收時使用
- [ ] ⛔ 為 Preview 建第二套 data／service／source pipeline
- [ ] Preview 與 production 讀相同 canonical services／contracts
- [ ] 人工建 Preview App／Secrets／OAuth 網址：需要時才發 🟡 Manual Action Gate，⛔ 提前要求

## §9 Real-data／Missing／Stale／Failure〔MC §1.1 C4／C5〕

- [ ] Desktop 真資料、Mobile 真機／正式 viewport（非只夾具）
- [ ] Cold Start（無 cache）、Partial Data、Stale、API Failure、AI Failure（provider fail；AI-off 或失敗仍可用確定性功能〔R7 §2〕）
- [ ] 以上皆安全顯示 deterministic output；部分失敗真錯誤外露；截圖 ⛔ 含真實持股／Sheet ID／金鑰

## §10 Cross-page consistency〔R7 §2、§6；MC §1.1 C6〕

- [ ] 五頁使用同一份 market context（不同結論須有明確不同 as_of）；跨頁同證據版本結論一致，差異須說明
- [ ] Risk Cap blocked／無法判定 → 任何頁、OneBrain ⛔ unrestricted Add
- [ ] 術語統一（Regime、Risk Cap、Missing、Freshness、System Action、OneBrain、Strategy、Valuation）
- [ ] 跨頁返回：V1.0 必達「保留原篩選條件」；「保留捲動位置」非 V1.0 必達〔R7 §1〕
- [ ] LINE 與 UI 收斂（另批、另 Gate；未收斂前登記差異，⛔ 宣稱一致）

## §11 Cutover／Rollback〔Q4；MC §1、§2〕

- [ ] Cutover 鏈各步皆有證據（依 MC §1；一次切成 default，⛔ 逐頁切 production）
- [ ] Legacy New UI（`?ui=1`）與 Old UI（`?legacy=1`）rollback path 保留且可載入（G11）
- [ ] ⛔ 先刪程式
- [ ] 回滾一行可行；UI2 無投資狀態殘留
- [ ] production 預設 VM 中 capability marker（`⬜ 尚未提供`）**0 個**（Preview-only implementation state；BACKLOG `NUI2-CAPABILITY-MARKER-CUTOVER-ZERO`）〔DEC-124〕

## §12 Removal Gate 條件〔MC §4〕

- [ ] 對象分開：Old UI、Legacy New UI 各自送 Gate
- [ ] 五頁能力 coverage、mobile acceptance、real data acceptance、audit coverage、user final acceptance、capability map（三欄）無 critical gap
- [ ] capability inventory → mapping → implementation → interaction coverage → regression → customer verification → Removal Decision Gate
- [ ] New UI 語意測試已 PORT 到 UI2（`NUI2-NEWUI-SEMANTIC-TEST-PORT`）
- [ ] 客戶 Removal Decision Gate 裁示

## §13 永久收尾 Gate〔客戶 2026-11-02 原文；`PROJECT_RULES.md` 第 27 節〕

- [ ] 「每一批完成前，必須檢查是否出現新的 Rule / Decision / Audit finding / Limitation / Backlog / Migration debt；若有，必須同步 GitHub 正式文件後才能宣告該批完成。」
- [ ] 逐類回答（有／無；有則寫落點）：Rule → `PROJECT_RULES.md`；Decision → `docs/DECISIONS.md`；Audit finding／Backlog／Migration debt → `docs/BACKLOG.md`（Migration debt 另見 MC §5）；Limitation → 正式 spec「未驗與限制」＋`docs/PROJECT_STATE.md`
- [ ] `docs/PROJECT_STATE.md`、`docs/HANDOFF.md`（現行接手點）已同步
- [ ] 「沒有寫進 GitHub的項目，不視為可靠專案狀態。」——scratchpad、聊天、PR 描述、HANDOFF 一句話、AI memory **不算**落盤〔客戶 (6)〕

---

## §14 資料四軸與功能級降級〔R7 §3、§4〕

- [ ] 四軸（取得完整度／正確性／新鮮度／分析完整度）獨立、**無平均總分／總綠燈**；未核軸級聚合維持無法判定；計數與明細保留，不新增／替代既有 Data State／Capability 列舉
- [ ] 需求母集／合法可用母集／實際取得／分析合格證據四者不混用；已定義但無合法來源仍列需求缺口，不因缺漏縮分母
- [ ] 資料／發布／取得／評估時間分開；無週期／門檻不判新舊，⛔ 用新 fetch 把舊資料變新
- [ ] 功能級降級 L0～L4（R7 §4）為功能層用語、**非新增資料狀態列舉**；原金融 fail-closed 與真全域 Stop 不變；⛔ 以百分比決定放行
- [ ] 空狀態區分未設定／讀取失敗／確證空組合／部分缺漏；⛔ 將 None 映成空清單；個人影響項無持有證據時明示、不捏造
- [ ] 權利逐源獨立、不入四軸、不推定已核；R7 §10 待查證項不得當成已放行

## §15 OneBrain、Digest 與 Projection 邊界〔R7 §6；AC §7、§8；DEC-128、DEC-132〕

- [ ] OneBrain 只讀資料層提供的合法證據；⛔ 自行取數／上網／寫資料／改規則；AI 不得創造缺失資料
- [ ] 每結論可追溯 ID、版本、日期／限制；缺額度則 PARTIAL／NV；⛔ 靜默截斷
- [ ] 標的頁新查詢無有效快取：先呈現確定性數據／圖表，OneBrain 由使用者**手動點擊**才觸發；瀏覽／翻頁／跨頁跳轉／搜尋不自動呼叫〔R7 §6〕
- [ ] Digest evidence coverage 缺口維持 open；全部文件無「OneBrain 可讀完整資料」「evidence 已在 Digest」「Digest 已涵蓋」宣稱〔DEC-132 §三；`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY`、`NUI2-P3-DIGEST-DYNAMIC-IMPORT-BLIND`〕
- [ ] Projection：`PageVM`／`context.sections`／lookup sections evidence 完整保留（baseline 比對綠；mutation 轉紅）；UI 移除不得刪的清單見 AC §8；`git diff` 顯示不動 `src/services`／`shared`（除該批授權範圍）
- [ ] 各頁頁底只有單一 OneBrain 槽；「資料與設定」無投資 AI；舊 UI 完整驗收前不刪

## §16 Real feed（只接已核事實）與 no-write 證明〔MC §10；BACKLOG `NUI2-REALFEED-ACCEPTANCE-OPEN`〕

- [ ] Real 模式只接已核准的少數事實（台股加權指數卡、市場位階，同一次呼叫）；其餘欄位＝`⬜ 尚未提供`＋原因（⛔ FAKE 值／補 0／中性）；Risk Cap 恆 `⬜ 無法判定`；動作欄恆待 Aggregator；持有／我的頁不呼叫 `get_holdings`／`get_account`／`build_login_url`
- [ ] 語意映射（AI 總管內部判準，可推翻）：台股例外／failed→Unavailable、`ok=False`→Missing、stale→`⚠ 過期 N 天`、`is_stale=None`→`⚠ 可能已過期`；位階 unloaded→`⬜ 尚未載入`、缺真實廣度→`⬜ 未評估／資料不足`（Unable to Determine）、讀壞→Unavailable（strict）
- [ ] Real 可辨識（產品入口無 FAKE 模式）：Real 單行標示 `Real-data Preview（非正式 production default）`（手機不附說明）；`scenario_id="real"` 不在 `SCENARIO_IDS`；Real 任何字串 ⛔ `FAKE`、FAKE source 必 `FAKE`（雙向）；預設 feed＝Real（D2=A；R23.177）
- [ ] no-write proof：(1) AST G2F＋mutation；(2) AppTest runtime 紀錄器：Real 模式各頁＋查一檔期間 session 寫入只限明列 key；(3) 工作樹全檔 mtime＋size，及 `data_cache/**`、`macro_state.json`、`risk_cap_state.json` sha256＋mtime 前後相同（另人工 `git status --porcelain`）
- [ ] 白名單不變量：只有明列落點與契約固定欄可帶資料，跑在多種注入組合（`tests/test_ui2_real_feed.py`）；錯誤原文只進 log
- [ ] viewport（Real 模式）：390×844／1440×900 各頁＋查一檔＋手機市場壓力態，Streamlit 1.59.2 與 1.56.0 各一輪（口徑：Real 固定 snapshot＝九態〔loaded／unloaded／unevaluated／stale／stale_unknown／missing／upstream_error／unavailable／contract_error〕供 AppTest 與渲染層；viewport 量測的 Real 態＝活 Real feed 的量測態，兩種口徑勿混）
- [ ] ⛔ **不得勾選為 C5 通過**：shadow 驗收不等於 C5；真機、Cloud、AI Failure、各頁真資料全通**仍未驗**〔`NUI2-REALFEED-ACCEPTANCE-OPEN`〕

## §17 Preview 控制、開發面與帳戶〔AC §6；DEC-129、DEC-130〕

- [ ] 預設道（無旗標）0 個 Preview 控制（0 selectbox、0「Preview 控制」expander、0 sidebar）；`?ui2_dev=1` 不出現任何控制（不影響畫面），不放 sidebar、不增導航、不曝光 secret；預設值＝Real（FAKE／cold／signed_in 僅在 `tests/fixtures/`）；session key 僅 `ui2_` 前綴
- [ ] **`ui2_dev` 只控制開發面是否顯示，不得當登入證據**；產品內容在 dev／非 dev 逐字相同；`check_ui2_dev_not_auth` 綠；URL／query 不猜登入；`ui2_account`≠auth contract
- [ ] 真 OAuth／Sheet／持有／寫入仍屬原 Gate；我的頁無 OAuth／Sheet／secrets／`src.data`（AST／import 守衛含注入）
- [ ] Deploy／⋮ 以 UI2 CSS 隱藏（Cloud 未驗須誠實揭露）；`.streamlit/config.toml` 未動

## §18 資料健康度與 Data State 兩軸〔AC §5、§5.1；DEC-124、DEC-130；R7 §2〕

- [ ] 完整資料診斷只有一個集中處（現行＝「資料與設定」頁；R7 §2）；其他頁不再各自展開完整診斷
- [ ] Data State 五態與 Capability 兩軸分離：四對映（✅→OK、◷→Stale、◇→Missing、⛔→Unavailable）；`⬜ 尚未接線／尚未提供` 明寫「不是 Data State」；Not Evaluated 不併入 `⬜`；表格每列兩個分離欄位；新守衛 `check_axis_separation` 對真檔 0 違規、對注入違規轉紅
- [ ] 稽核面預設收合；🎯 選股條件精簡、完整 rule detail 不上主頁、全部候選／CSV 次層、不做成資料牆〔DEC-130 (b)〕
- [ ] 第一屏不放完整 evidence expander（整頁 0 個完整 evidence expander；稽核面入口為明列例外）〔DEC-128；AC §3〕；L0 位階完整說明過渡期限制已記錄、VM `位階說明` 逐字保留

## §19 DEC-127 小型 presentation correction（客戶已裁示，現行有效）

- [ ] 市場頁更新 CTA 順序：頁首→更新 CTA→今日結論→其後各項，今日主要風險仍緊接其後；四問內容、VM 語意、System Action／Risk Cap 欄位未變；判定器 `market_cta_before_conclusion`
- [ ] W-4 context row（客戶已接受 Neutral／Info；不再待覆核）：輕量一行 chip、字級小於查詢摘要、在搜尋與查詢摘要之下、『市場環境』不排第一格、無方向／買賣字樣、與市場頁位階同源
- [ ] 手機導覽餘裕：「今日主要風險之後第一區塊距導覽上緣」≥ 1 行行高；壓力態（L1 文字 1.5×）捲到底後內容不被導覽遮住、無水平捲動；不縮字、不刪資訊
- [ ] 仍未驗（誠實保留，⛔ 不得宣稱已驗）：iOS safe-area（`NUI2-NAV-SAFEAREA-IOS-UNVERIFIED`）、Safari／Firefox／真機／螢幕閱讀器（`NUI2-VIEWPORT-NON-CHROMIUM-UNVERIFIED`）、真資料字串長度（`NUI2-VIEWPORT-FAKE-ONLY`）

## §20 DEC-128／DEC-130／DEC-132 落盤驗收（現行有效的裁示驗收）

- [ ] DEC-128／DEC-129／DEC-130／DEC-132／DEC-133 fence 與客戶原文逐字一致（sha256 釘於 `tests/test_ui2_active_contract_docs.py`）；舊 DEC 原文一字未改
- [ ] 凡取代關係以 `docs/DECISIONS.md` 與 AC §10 取代對照表為準；已被取代的舊讀法不得重新當成現行要求（反向掃描：免／不必／例外／直接做／摺疊／expander／下沉）
- [ ] DEC-132：`NUI2-P3-FRESH-SYSINFO-HIDDEN`＝客戶裁示（維持隱藏、資料健康度承接）；VM／資料來源／provenance／Evidence 未刪
- [ ] 🎯 跨季趨勢＝設計候選／仍 Pending／非核准功能；未恢復 L3 expander；未新增公式
- [ ] 歷史序列／MA 不得宣稱已接；台股 Primary 空槽為 Capability（`⬜ 尚未提供`），依內容高度、無假走勢、不隨 TWII 卡 Data State 變色〔DEC-133〕
- [ ] SPEC 列：`SPEC｜最新收盤參考｜<來源>｜資料日 <as_of>｜缺值不補`；來源／資料日與 TWII 卡 freshness 逐字一致；不寫「日頻」；缺資料日不顯示任何日期〔DEC-133〕
- [ ] OneBrain 位置：手機＝今日主要風險之後、Primary 空槽之前、指標卡之前；桌機＝是否需要行動／下一步之後、單行；內容不變、只動位置〔DEC-133；R7 §2 另規定頁底單一 OneBrain 槽，兩者衝突時以 R7 為準，不自行裁示〕
- [ ] 未宣稱 Cloud／Safari／真機已驗；未宣稱獨立 QA 完成

## §21 手機抽屜與資料健康度線框驗收（客戶／治理判斷項仍待裁示者不得自勾）

- [ ] 線框／規格文件檔頭標明狀態（已過獨立 QA／待客戶審查／不授權施工）；未宣稱客戶已核准
- [ ] 抽屜 JS（JS Gate）：候選 JS 未出現於任何 `.py`／`.js`／`.html`／workflow；JS 安全設計文件的 JS_V3 全文自 code block 取出、規範化後 sha256 ＝ `24050f1b81c4fed6441d8dad082c90ab0b94ce10d032f42ce36524842e606cd3`；正式 JS 須另經客戶核准
- [ ] 統一施工規格的過期條文對照表涵蓋既有衝突項；舊文未刪，舊檔僅追加註記
- [ ] P6 H-11 與抽屜 J-6 為同一題、固定占位規則與備案措辭一致；`NUI2-P6-VOCAB-VS-CAPABILITY-TEXT`、`NUI2-P6-WIREFRAME-CUSTOMER-DECISIONS`、`NUI2-AUTH-STATUS-TEXT-GUARD` 已登記
- [ ] 本批 diff 僅含 `docs/`；DEC 圍欄文字與 AC 一字未動；未宣稱 iOS／Android 真機、Cloud、CSP、VoiceOver／TalkBack、Firefox／WebKit 已驗
- [ ] 客戶／治理判斷項：JS Gate；線框驗收；DEC 落盤；CI required check（user 在 GitHub 設定）

## §22 UI2 測試與呈現不變量（自歷史批次驗收併入的現行有效項）

- [ ] **strict xfail／GRADUATED_TEETH**：`tests/test_ui2_contract_teeth_pending.py` 的 `T_new_*` strict xfail 皆為新 UI 行為斷言（非現有安全測試）；某項真正修好時**必須**轉為一般測試並移除 xfail（`GRADUATED_TEETH` 守衛綠）；⛔ 新增 xfail／skip；⛔ 降低既有資料／語意安全守衛
- [ ] **兩個 Streamlit 版本**：floor 1.56.0 與現行 1.59.2 的 UI2 測試皆綠、viewport 量測全部態皆過
- [ ] **無人名字樣**：`src/ui2`、`src/services/ui2`、`shared/ui2_contract`、`app_ui2.py` 原始碼與渲染 VM 無人名（`PROJECT_RULES.md` 第 28 節）
- [ ] **範圍 diff**：除該批授權範圍外，`git diff --name-only origin/main -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 為空；`shared` 只動 `ui2_contract`；`src/services` 只動 `ui2/`；未碰 Risk Cap／System Action／Digest／OAuth／資料來源；未刪 VM 欄位／canonical／provenance
- [ ] **今日結論**：各判斷獨立並列（「；」）、缺值／Stale／Unavailable／未評估明寫；⛔「但／因此」；⛔ 方向（多頭／空頭／偏多／偏空…）與動作字樣；VM 原樣帶出、⛔ 由位階／指標推導；FAKE 示意句明標 `FAKE 示意結論`
- [ ] **今日主要風險**：退化／護欄句與 Legacy 原始碼逐字一致（`未評估不等於安全`／`無法判定`／`尚未載入`／真錯誤）；冷啟動灰（⛔ 紅）、真錯誤才紅；⛔ 風險項／「無風險」「安全」字樣〔Freeze §0.1.6-3；DEC-117 Q6〕
- [ ] **標的頁雙模式與搜尋（Preview 期）**：頂部恰兩項（市場精選／即時查一檔）、恰一項當前（符號＋粗體＋邊框，⛔ 只靠顏色）；不同時完整展開（DOM 只有一個 `data-ui2-mode-content`）；兩模式內容都在 `PageVM.context`、切換只改 slice；搜尋框＋CTA 為 disabled 示意（⛔ 真查詢／`<input>`／`<form>`）；fake ticker 標 FAKE 且無真實代號樣式；加入觀察 CTA 恆 disabled；session-only：只寫 `ui2_` 前綴 key（AppTest＋AST 守衛）、⛔ 持股／觀察／候選池／strategy／Sheet；⛔ 買賣判斷字樣；查一檔 cold 只有搜尋框＋灰色說明
- [ ] **我的頁三態（Preview 期）**：signed-out／signed-in／unavailable 各有狀態標示、動作列（全 disabled）與依狀態的主 CTA；連線事實全在資料語意軸；「尚未登入」是否屬資料語意軸之何態，待覆核（`NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW`），本檔不作驗收禁令
- [ ] **三軸不混層**：今日主要風險／結論／查一檔 Snapshot／帳戶卡的 `layer` 與字樣表一致；Unable to Determine ≠ Not Evaluated；capability 不帶 state〔DEC-124〕
- [ ] **工程字樣與題號**：使用者畫面（FAKE 各場景×兩模式×各帳戶態、Real 各 snapshot）無 `ENGINEERING_VOCAB` 詞彙、無 `L1～L6`、無可見題號；`data-ui2-q`／`data-ui2-qname`／aria 結構保留；OneBrain 標題與列標籤只出現一次；FAKE 來源／資料日為「FAKE 示意資料／FAKE 示意」（FAKE 前綴保留）；無「冷啟動」「占位」「FAKE·scenario」「FAKE-ASOF」；⛔ 宣稱「已無工程字樣」為窮舉語意稽核（詞彙清單掃描非窮舉）
- [ ] **P3 evidence baseline**：baseline 指紋含 detail／value_text／status_text 雜湊，被偷換的 mutation 轉紅；baseline 檔 sha256 已釘；`_evaluate_p3` 缺鍵判紅；RuleID 現況鎖定（VM 尚無 RuleID 欄位）
- [ ] **手機導覽餘裕**：FAKE stale／unavailable 最窄態 `p2_nav_margin_160` ≥160px（歷史實測 162.5px）；不達則停手回報，⛔ 改門檻
- [ ] **其他**：`BREADTH_PROXY_SCORING_ENABLED` 前提測試綠；`html.shown()` 對未知治理參照句 print 警告；capability 字樣表未新增字樣（`TEXT_NOT_PROVIDED_AGGREGATOR` 仍以 `⬜ 尚未提供` 開頭）；L0 `regime_arbiter` 說明常數逐字未改

## §23 各批驗收證據的落點（指標，不重抄；本節不構成驗收項）

| 批次 | 證據落點 |
|---|---|
| Batch 1～3（骨架、三軸、四問量測、各頁 FAKE） | `docs/vnext/newui2_batch1/`、`newui2_batch2/`、`newui2_batch3/`、`newui2_batch3b/` 的 `viewport_measurements*.json` 與截圖；測試 `tests/test_ui2_registration_and_boot.py`、`test_ui2_guards.py`、`test_ui2_batch2.py`、`test_ui2_batch3.py`；重跑 `python -m tests.ui2_viewport.measure_viewport --out <dir>` |
| DEC-124 Semantic Correction | `shared/ui2_contract/{models,text}.py`、`src/ui2/components/html.py`、`tests/test_ui2_guards.py`「DEC-124」段 |
| REAL-FEED A | `docs/vnext/NEWUI2_REAL_FEED_MAPPING_2026-11-03.md`、`docs/vnext/newui2_realfeed/`、`tests/test_ui2_real_feed.py` |
| DEC-128／130／132／133 與 UI Correction P1／P2／P3 | `docs/DECISIONS.md`、AC、`docs/vnext/newui2_p1/`、`tests/test_ui2_active_contract_docs.py`、`tests/test_ui2_contract_teeth_pending.py` |
| P6／手機抽屜線框與規格 | `docs/vnext/NEWUI2_P6_DATA_HEALTH_TEXT_WIREFRAME_2026-11-04.md`、`docs/vnext/NEWUI2_MOBILE_DRAWER_TEXT_WIREFRAME_2026-11-04.md` 及其規格／JS 安全設計文件 |

各項實作與驗收的現況（已核准／已實作／已驗收／待查證）以 `docs/BACKLOG.md` 與 `docs/HANDOFF.md` 為準；PR 合併≠實機交付≠產品驗收。
