# Phase 1 Supersede Map（取代關係索引；§2 逐列判讀、§4 程式碼內客戶裁示盤點）

- **狀態**：現行（取代關係索引）。2026-12-08 W-PROD 全文真取代：只留仍有效的判讀與義務；Phase 1 當時 PR 的處置敘述（原 §3 過期指令處置、§4 清理結果、§5 #970 處置、§7 改判經過）已失效或已落地，移除，其仍有效結論併入 §3 與 §2／§4。
- **日期**：2026-10-29 建立；2026-12-08 全文真取代。
- **決策來源**：「舊記錄／規格整理分 A／B／C／D」「被取代者明確標 `SUPERSEDED BY <new DEC>`」「不要為了乾淨破壞 audit trail」「#970 盤點後決定」＝**客戶 2026-10-29（`docs/DECISIONS.md` DEC-109 一、二十八，逐字）**；各條目的取代判讀＝**AI 總管內部決定（DEC-110）**。
- **上位**：`CLAUDE.md`（入口）→ `PROJECT_RULES.md`（位階見第 25 節）＋`docs/governance/*` → 最新有效 DEC → 本檔。
- **讀法邊界**：§2 是 **2026-10-29 當時**的判讀，`docs/DECISIONS.md` 各條頭 📌 引用的是 §2（14 處），故 §2 編號不變。其後的再取代（四頁 IA → 五頁 DEC-142／DEC-146、DEC-122 Stage 重整等）**以 DECISIONS 各條頭 📌 的最新鏈與 `PROJECT_RULES.md` 第 25.1 節為準**，本檔不重列。
- ⚠️ **揭露（`PROJECT_RULES.md` 第 37 節 37.3 規則 6）**：取代判讀以單組調查 Inv-5 為底＋獨立稽核組勘誤；§4 為 grep、**非窮舉**。DECISIONS 落標欄已於 2026-12-08 逐列回讀 `docs/DECISIONS.md` 實證（見各列「落標位置」）。

---

## §1 位階

規範軸與事實軸全文＝`PROJECT_RULES.md` 第 25 節（25.1 規範軸、25.2 事實軸、25.3 兩軸不牴觸）；本檔不重抄。

## §2 Supersede 表

| # | 條目 | 衝突點 | 標記 | DECISIONS 落標（2026-12-08 實查位置） |
|---|---|---|---|---|
| 1 | DEC-017（IA v2 五頁＋鐵律） | IA 已被 DEC-092 Q6／DEC-097 四頁取代；鐵律 4「空狀態三要素」的**呈現位置**與預設下沉衝突 | IA：SUPERSEDED BY DEC-097；鐵律 4 呈現：部分取代 BY DEC-109（內容保留；DEC-109 七明確點名）；葉1 ②「兩套刻度常駐非摺疊」：**維持有效**（DEC-109 未點名），改否＝Phase 6 線框待客戶拍板（契約 §22 W7） | ✅ DEC-017 條頭 📌 |
| 2 | DEC-018（舊 7 頁籤第一排、新版走側欄） | DEC-097(2)／DEC-098 已預設四頁、舊版走 `?legacy=1` | SUPERSEDED BY DEC-097（DEC-020 不變） | ✅ DEC-018 條頭 📌 |
| 3 | DEC-021（寫入功能在「💼 我的持股 › 組合設定」） | DEC-083 Q1 明確點名「換一本／建新 Sheet」移「👤 我的」 | **只縮到 DEC-083 Q1 明確點名處**：換一本／建新 Sheet 的位置 → SUPERSEDED BY DEC-083（Q1 明確）；**CRUD 編輯區位置維持 DEC-021**，待 `ME-P2` Gate | ✅ DEC-021 條頭 📌 |
| 4 | DEC-071 第 4 點（導航改名、候選非 final）／第 6 點（保留「大盤」字樣） | 四個標籤已由 DEC-091 §二／DEC-097 逐字定案為「📊 市場」 | 第 4 點：SUPERSEDED BY DEC-092／097；第 6 點：部分取代（導航標籤；頁內「大盤合理區間」等用語仍有效；INFERENCE，客戶可推翻） | ✅ DEC-071 條頭 📌 |
| 5 | DEC-072（📊 大盤／🎯 標的／⚡ 行動／🛡️ 持股＋輔助入口） | 已被 DEC-091／092 四頁取代 | SUPERSEDED BY DEC-092（頁面結構）；「底層能力完整，前台流程極簡」原則**仍有效** | ✅ DEC-072 條頭 📌 |
| 6 | DEC-073（Model／Effort Gate） | 正文已寫被 DEC-084 部分取代，條頭與 §5 未標 | 部分取代 BY DEC-084（「高於所需不需降級」一句） | ✅ DEC-073 條頭 📌＋第 5 節 |
| 7 | DEC-076 §6（⚡ 行動、🩺 資料中心、「憑什麼」作為獨立頁） | DEC-091 §二 改為各頁能力 | 部分取代 BY DEC-092；§4.1、§7 漸進揭露、§8 語意界線**仍有效** | ✅ DEC-076 條頭 📌 |
| 8 | DEC-081 Q1／Q4 分流目的地（⚡ 行動、🩺 資料中心、🛡️ 持股） | 頁面 IA 已改四頁 | 部分取代 BY DEC-092；Q2-1 結論句**內容**仍有效，**位置**依 DEC-109（第一屏）；Q2-2 措辭逐字仍有效 | ✅ DEC-081 條頭 📌 |
| 9 | DEC-083 Q1「側欄新增獨立 👤 我的」 | 現為 nav4 頁 | 措辭部分取代 BY DEC-097；「唯一設定入口」與 E 段（Google 側欄暫時保留）**仍有效** → 兩入口並存（R14） | ✅ DEC-083 條頭 📌 |
| 10 | DEC-091 §四「市場狀態：🟢偏多／🟡中性／🔴偏空／⬜無法判定」 | DEC-105 2A「不得映射成偏多／中性／偏空」 | 部分取代 BY DEC-105（同一取代亦適用 A 規格 §4.1.1 表格與 `d25_wireframes/index.html` 圖例與 `market.html` 首屏圖例；**HTML 不改**，A 規格加註） | ✅ DEC-091 條頭 📌 |
| 11 | DEC-091(d)／§九「One AI Brain 固定五段輸出」＋A 規格 §5＋`ai_summary.html` | DEC-109 二十一新輸出格式（市場一句／持股一句／標的機會一句／主要風險 1～3／本期行動 ≤3） | 呈現格式部分取代 BY DEC-109（R12）；分類資料保留；經 DEC-092 設計核准承接者一併 | ✅ DEC-091 條頭 📌；DEC-092 設計核准承接者另見  |
| 12 | DEC-091 §一「禁止：大量三要素文字卡＋工程說明＋資料來源＋門檻＋診斷全部同層」 vs 2026-09-24／09-25 程式碼註解裁示「三要素要在卡面上看得到」「卡面三列短句」 | **兩者有張力且從未調和**（前者禁三要素文字同層外露，後者要求三要素上卡面） | DEC-109「資訊保留、預設下沉」**同時調和兩者**：三要素內容保留（滿足 09-24／09-25 的「不得消失、不得只剩 hover」）、位置下沉到 L3（滿足 DEC-091 §一 禁令）。09-24／09-25 的**位置**部分取代 BY DEC-109 | ✅ DEC-109 取代鏈；DEC-111、DEC-112 補登為歷史條目 |
| 13 | DEC-099（NAV-1 過渡切換方案 A） | 已由 DEC-107／PR #968 執行完畢 | 標「已執行完畢」（不算 superseded） | ✅ DEC-099 條頭 📌（已執行完畢） |
| 14 | DEC-105 1A（結論句放在 Hero 與 ⚡ 之間） | 新契約要求第一屏 1 句主要判讀 | 位置部分取代 BY DEC-109（相對順序可維持，但須進第一屏；客戶原文出處＝同日前序指示「今日結論必須在第一屏可見」、DEC-108 ①）；2A、3A、第 4 點**仍有效**（第 4 點指危險度指路句維持；改 chip 與否＝Phase 4 線框待拍板，契約 §22 W2）；第 5 點「Hero 4 欄」＝DEC-105 原意的 **P2 偏離，維持**；與 `CLAUDE.md` v3 §00「固定 3 欄」的牴觸登 `CV1-DR-12`（W9）；**現況（2026-12-08 實查）：`CV1-DR-12` 已由客戶 DEC-117 Q1=B 裁示（桌機 3 核心狀態 tile、手機 2＋1），見 `docs/BACKLOG.md` `CV1-DR-12`；其中「手機 2＋1」（限 📊 市場頁手機）已被 DEC-122 Q3=A 正式取代（手機第一屏＝市場狀態＋Risk Cap＋是否需要行動＋主 Update CTA；見 DEC-122、DEC-109 條頭 📌「十一手機位置依 Q3=A」）** | ✅ DEC-105 條頭 📌；DEC-117 |
| 15 | DEC-107 1A 版面順序／UIT 線框「▾ 選股條件（預設展開）」／4A 候選表全表外露 | Top-N First、候選提前 | **4A 候選表全表外露**：部分取代 BY DEC-109（十二 Top-N First 明確點名）。**選股條件預設狀態**：現行讀法＝預設收合（Q38＝GPT c7581270667 採 (i)；精確指標＝DEC-130 (b)），保留可操作展開、已選條件必要摘要與返回篩選，手機無橫向捲動；**1A 頁面順序**：維持有效（DEC-109 未點名）；DEC-107 資料、操作、語意邊界**仍有效** | ✅ DEC-107 條頭 📌 |
| 16 | DEC-108（十項視覺原則＋凍結＋線框待核准） | 客戶 DEC-109 一：⛔ 依 #970／DEC-108 往下施工；#970 只作歷史輸入 | 部分取代 BY DEC-109：十項原則**仍有效**（由契約具體化；③ 讀為主圖外露但縮小，R2）；線框 5 題撤回；凍結解除條件改為「Phase 1 契約合併後依 Phase 2→7 推進，每個 UI phase 過 Visual Fidelity Gate」 | ✅ DEC-108 條頭 📌 |
| 17 | 客戶 2026-09-24「三要素要在卡面上看得到」（`page_today.py` 約 L2933） | 與預設下沉直接衝突 | 部分取代 BY DEC-109（只換位置，內容不刪） | ✅ DEC-111 補登 |
| 18 | 客戶 2026-09-25「v2 卡面三列短句」（`page_find.py` 約 L769；`page_hold`／`page_inspect`／`page_why` 同構） | 第一屏列數與 Visual Budget 衝突 | 列數：部分取代 BY DEC-109；K1「卡面句須為 Note 原文子字串」**仍有效** | ✅ DEC-112 補登 |
| 19 | 客戶 2026-09-25「⛔ 不得只剩 hover」（`page_find.py` 約 L774／L2098／L2134） | 不衝突 | **仍有效**，升格寫進契約並延伸到手機（必須可點開） | ✅ DEC-112 補登 |
| 20 | 客戶 2026-09-25「16 燈卡三列出處收進 ▸ 詳細」（`page_today.py` 約 L3014）、「(b) 純 CSS 開關」（約 L3019） | 機制同向；標籤字樣 | 機制與「▸ 詳細」字樣**仍有效**（`markup.FOLD_SUMMARY_TEXT` 註解自陳「客戶核可線框逐字『▸ 詳細』」）；DEC-109 五的新字樣只明確點名主圖下方 → 卡片摺疊換字與否＝各頁線框待客戶拍板（契約 §22 W3；R7 總管 2026-10-29 改判） | ✅ DEC-112 補登 |
| 21 | PR #970 線框草稿 A.4／Q2「大圖只在 L2」「首屏只 sparkline」、Q2-B「首屏完全不放圖」 | 與「1 Primary Visual 在第一屏、主圖外露 compact」衝突 | SUPERSEDED BY DEC-109（R2）；5 題撤回 | ✅ DEC-109 取代鏈；草稿檔已不在 repo（#970 closed、未合併） |
| 22 | PR #970 線框 A.7「🟢偏多／🟡中性／🔴偏空」 | 違 DEC-105 2A；🔴 重用為失敗態以外 | 不採用 | ✅ DEC-109 取代鏈；草稿檔已不在 repo |
| 23 | PR #970 線框 B.1 第一屏 4 tile＋3 風險 chip＋5 桶 chip＋需處理 chip＋5 mini 圖 | 超出 Visual Budget（3～5） | 不採用；以契約 §2 為準 | ✅ DEC-109 取代鏈；草稿檔已不在 repo |
| 24 | PR #970 線框 B.3 ② 價格資料時間移頁首 chip | 違 DEC-102 Q3「沿用 E17」 | 更正回 E17（契約 §16） | ✅ DEC-109 取代鏈；草稿檔已不在 repo |
| 25 | 原 `CLAUDE.md` §-1.5.D v3 §00（現 `PROJECT_RULES.md` 第 38 節 38.2）「固定 3 欄自適應網格」 vs DEC-091 §四「3～4」／現行 Hero 4 欄 | 憲法層級；⛔ 以 DEC 重新解釋 CLAUDE.md | **不改憲法層文字、不在 DECISIONS 另作讀法**；牴觸登 BACKLOG `CV1-DR-12`、列 Phase 4 線框待拍板點 **W9**。**現況（2026-12-08 實查）：已裁示，DEC-117 Q1=B（客戶明示「固定 3 欄」是桌機核心狀態網格要求、手機依可讀性自適應；規則文字 `PROJECT_RULES.md` 第 38 節 38.2 不改）** | ✅ `docs/BACKLOG.md`（`CV1-DR-12` 已裁示）；DEC-117 |
| 26 | A 規格 §2.5「`src/ui_v2/tokens.py` 是視覺 SSOT」 vs DEC-092 核准 mockup | 兩來源色值不同 | R15：blueprint＝驗收基準、tokens＝實作來源，衝突 blueprint 為準；**tokens 內客戶裁示色值維持有效**，改否＝Phase 3 草稿待客戶拍板（契約 §14.2、§22 W1）；**現況：R15 與 D1b 調整見 DEC-110、DEC-115；New UI2 色票唯一定義＝`NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2，不再以本列為準** | ✅ DEC-110 R15；DEC-115 |
| 27 | 原 `PROJECT_RULES.md` §11「新 UI 另讀 `VNEXT_PRODUCT_BLUEPRINT.md`」 | Blueprint（產品方向文件）不是新 UI 的**視覺**SSOT | 原處標註現行：產品方向相關工作仍讀 Blueprint；新 UI 視覺依本 phase 契約與 blueprint mockup（兩者區分見 `PROJECT_RULES.md` §25.1） | ✅ `PROJECT_RULES.md` 第 0 節文件地圖之 Blueprint 指標（DEC-057，保留）＋第 25.1 節 |
| 28 | `PROJECT_RULES.md` §19.11「衝突時以較嚴者為準」 | 呈現上「較嚴」無定義 | 補呈現讀法（資料／投資／安全照舊取嚴；呈現以 Visual SSOT 為準） | ✅ `PROJECT_RULES.md` 第 19 節呈現讀法＋第 25.3 節 |
| 29 | 原 `PROCESS.md` §1「每次任務只讀 STATE.md」 vs `PROJECT_RULES.md` §15 五檔讀序 | 上位憲法層已過期指令 | **本 phase 不改 `PROCESS.md`**；登 `CV1-DR-04`。**現況（2026-12-08 實查）：已調和——`PROCESS.md` 已併入 `PROJECT_RULES.md` 並不再存在，讀序現行＝第 36.3 節（GitHub-first 五步），`STATE.md` 只作歷史／相容來源；`CV1-DR-04` 於 `docs/BACKLOG.md` 已結案** | ✅ `PROJECT_RULES.md` 第 25.3 節「已調和（CV1-DR-04）」；`docs/BACKLOG.md` |
| — | 仍有效、與新契約同向 | DEC-091 §一（三層資訊）、DEC-092 Q2／Q3／Q5、DEC-097、DEC-101／102、DEC-085／`PROJECT_RULES.md` 第 19 節（呈現與決策邏輯分離）；其中 DEC-097 的四頁 IA 已被五頁（DEC-142／DEC-146）再取代，以 DECISIONS 最新 📌 為準 | 仍有效（IA 例外如左） | — |

## §3 Phase 1 當時處置之現況（取代原 §3～§5、§7）

| 項目 | 現況（2026-12-08 實查） | 落點 |
|---|---|---|
| `VN1-MT-NAV`／`VN1-MT-HOME`／`VN1-MT-IA`、`BP-DR-01`（原標 blocked-on-customer） | 已標 superseded：Gate 題已由 DEC-081／091／092／097 回答（四頁 IA 其後再由五頁 DEC-142／DEC-146 取代）；剩客戶實機驗收者另指 `NAV1-CLOUD-MOBILE-VERIFY` | `docs/BACKLOG.md` 各 ID 列（`BP-DR-01` 列自述依本檔 §3） |
| 舊 HANDOFF／PROJECT_STATE／BACKLOG 過期指令處置 | 已於 Phase 1 PR 合併落地；其後 HANDOFF／PROJECT_STATE 已由 W-SSOT 全文真取代，現行狀態以該二檔為準 | `docs/HANDOFF.md`、`docs/PROJECT_STATE.md` |
| 舊 Stage D 排程 superseded、客戶核准能力項目維持 open | 仍有效 | `docs/BACKLOG.md` `P1R-STAGE-D-CARRYOVER` |
| `UIM-*` ID 前綴撞名（新 ID 一律用 `P1R-`／不用 `UIM-`） | 仍有效 | `docs/BACKLOG.md` `P1R-UIM-PREFIX-COLLISION` |
| #970 冷啟動偏差量測（只剩 PR #970 commit `06a7a3e5` 的 git 歷史；已關閉、未合併） | 仍有效；Phase 3 Gate 前須重量 | `docs/BACKLOG.md` `P1R-COLD-START-BASELINE` |
| 根目錄 D 類候選舊文件（已搬 `docs/archive/historical/`） | 仍待判斷 | `docs/BACKLOG.md` `P1R-ROOT-LEGACY-DOCS` |
| #970 線框草稿 | PR #970 **closed、未合併**（2026-12-08 以 GitHub 實查）；草稿檔不在 repo。客戶 DEC-109 一：「不得直接把 #970 當新的 production baseline」仍有效；DEC-108 客戶裁示已保留於 DECISIONS 並標部分取代 BY DEC-109；被吸收／不吸收項目見 §2 第 16、21～24 列與 DEC-109 取代鏈 | `docs/DECISIONS.md` DEC-108、DEC-109（含其「取代關係」段） |
| 「客戶 DEC 的呈現裁示只有在 DEC-109 或同日前序指示明確點名處才被取代，其餘一律維持＋列入該頁 phase 線框待拍板」 | 仍有效（原 §7 總管改判） | `PROJECT_RULES.md` 第 25.3 節；`docs/DECISIONS.md` DEC-110「同原則複查」 |
| Presentation Contract §22 待拍板點 W1～W9 之逐項現況 | **NV**：本檔不逐項重判；以 `PRESENTATION_CONTRACT_vNext_2026-10-29.md` §22 與其後各頁線框裁示（DEC-115／DEC-117 起）為準；W9 見 §2 第 25 列 | 該契約、DECISIONS |

## §4 程式碼內客戶裁示盤點（2026-09-22～26；grep `src/ui/views`、`src/ui_v2`，**非窮舉**）及新地位

| 日期 | 出處（約 L，僅參考） | 內容要點 | 新地位 |
|---|---|---|---|
| 2026-09-22 | `src/ui_v2/page_today.py` 約 L125～L278（「裁示 B 覆寫線框 3/2/1」、U-1） | 今天頁密度階／卡數 | 舊今天頁（legacy 可達）；仍有效於該頁；新四頁依契約 |
| 2026-09-22 | `src/ui_v2/tokens.py` 約 L88、L134（CTA 主色 `#1f6feb`／light `#044cb6`） | 色值客戶拍板 | **仍有效**；R15 收斂時不得默默覆寫（契約 §14.2） |
| 2026-09-21 | `src/ui_v2/tokens.py`（`--sig-neutral`／`-bg`） | 色值客戶裁示 | 同上 |
| 2026-09-23 | `page_today.py` 約 L43、`page_why.py` 約 L59（D-3(a) `UI_EMPTY` 分三態）；`page_why.py` 約 L2535（D-4(a)）；`markup.py` 約 L351、L373、L388 | 狀態語意與卡 CSS | 狀態語意**仍有效**（Missing 契約同向）；CSS 細節依契約可演進 |
| 2026-09-24 | `page_today.py` 約 L2683／L2689（三張同版）、L2764／L2775（一次整頁卡化）、L2847（退回截尾）、**L2933（三要素要在卡面上看得到）**、L2977、L3300、L3384（一行→2～3 列）、L3611、L3788；`markup.py` 約 L267、L309 | 卡面形態 | **L2933 三要素位置：部分取代 BY DEC-109**（補登 DEC 歷史條目）；其餘卡面形態裁示屬 legacy 今天頁，新頁依契約；「不截尾、不改寫原文」精神**仍有效** |
| 2026-09-25 | `page_find.py` 約 L360、L769（裁示 2：三列短句）、**L774／L2098／L2134（不得只剩 hover）**、L2045；`page_hold.py` 約 L393、L4782；`page_inspect.py` 約 L301、L2566；`page_why.py` 約 L337、L2605；`page_today.py` 約 L3014、L3019、L3518；`markup.py` 約 L412、L586（「▸ 詳細」逐字）、L693、L697、L733；`src/ui_v2/blocks.py` 約 L1；`src/ui_v2/page_{find,hold,inspect,why}.py` 檔頭（裁示 1、3） | 三列短句、K1、不得只剩 hover、摺疊、登記處 | 三列上卡面：**部分取代 BY DEC-109**；K1、不得只剩 hover、摺疊機制：**仍有效**（補登 DEC 歷史條目）；摺疊標籤依 R7 |
| 2026-09-26 | `src/ui_v2/components.py` 約 L207、L248、L267、L272（徽章 #11）；`src/ui_v2/page_today.py` 約 L514、L528、L554；`page_hold.py` 約 L2880、L3016；`markup.py` 約 L713（a11y） | 徽章封閉集第 11 種、失敗≠沒結果、a11y | **仍有效**（BADGES 封閉集、R8 metadata chip 另族） |

- 程式碼註解引用的 `UI_COMPONENTS.md`、`wf_page_today.js`、`docs/v2/spec/UI_TOKENS.md` 等規格檔：撰寫組於本分支工作樹 `find` 0 命中（FACT，2026-10-29；`docs/v2/spec/` 只有 `S1-6_COMPLIANCE_COPY_GUIDE.md`）——這些 2026-09-2x 裁示的規格原文**不在本 repo**，只剩程式碼註解轉述；歷史分支是否仍有未查（shallow clone）。
### 4.1 2026-09-27 客戶逐字句與 2026-09-21 裁示（補列；grep，非窮舉）

| 日期 | 出處（約 L，僅參考） | 內容要點 | 新地位 |
|---|---|---|---|
| 2026-09-27 | `src/ui/views/page_find.py` 約 L700（B9 ⑪ 估值／RS／跨季轉強三因子紅卡「去哪補」）；同檔約 L1284、L1990（「套現有字樣照做」） | 客戶逐字句 | **逐字維持**；位置依 DEC-109 進 L3（查看依據／詳細），不刪不改字 |
| 2026-09-27 | `src/ui/views/page_hold.py` 約 L1955（E3-r1 配息卡只有觀察清單時「去哪補」）、約 L2038（Q2-r3 `NO_PRICE_WHY` 客戶逐字句） | 客戶逐字句 | 同上：**逐字維持，位置進 L3** |
| 2026-09-27 | `src/ui/views/page_inspect.py` 約 L534（SA-r3 估值灰卡「無股價」「去哪補」） | 客戶逐字句 | 同上：**逐字維持，位置進 L3** |
| 2026-09-21 | `src/ui_v2/tokens.py`（`--sig-neutral` `#8fa3b8`；背景 `#26313d` 採用） | 客戶色值裁示 | **仍有效**（見上表 09-21 列；R15 收斂不得默默覆寫）；同日 `ui_v2`／`page_today` 其餘條目為 AI 總管決定，非客戶裁示 |

- 補登：2026-09-24、2026-09-25 兩則已補登為 `docs/DECISIONS.md` 歷史條目（「補登，來源＝程式碼註解」），見 DEC-109 取代鏈。其餘日期只在本表登記。

