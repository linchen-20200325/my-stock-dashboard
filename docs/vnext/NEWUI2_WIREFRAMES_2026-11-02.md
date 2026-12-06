# New UI2 四頁 Textual Wireframe（Mobile-first）

> 📌 **2026-12-06 R6 錨點註記（STK-R6-INTEG；DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準）；append-only，下文一字未動）**：本檔所述四頁線框與手機底部四格（W-1）為**歷史／回歸基線描述**，不是現行產品目標；現行目標＝CURRENT_TARGET R6（[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)）的共同五頁（市場／標的／持有／我的／資料與設定）。R6 取代式整併見 [Active Presentation Contract §13](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md)。R6 是目標層：**不放行任何 Gate、不宣稱 UI 已變更**。

> **⚠ 歷史線框，非施工腳本；僅未被取代的版面條文仍有效（2026-11-04 文件整理）**：新 UI2 應從 [`NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`](NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md) 取得四頁乾淨施工順序，再以 [`NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md) 核對正式語意。**被取代範圍（舊 L2/L3 展開、工程診斷、資料中心分流、桌機左側只有 4 項）已退出 Active，範圍以下方 DEC-128／DEC-129 橫幅為準**；其餘版面條文（順序、CTA 位置、tile、W-1～W-11、DEC-127、W-4，及 §1／§6／§9）仍有效，與 Active Contract 衝突時以 Active Contract 為準。不可引用本檔被取代段落當作現行規則。歷史線框保留作 DEC 追溯／原先版面決策比對（append-only/freeze），不因其存在恢復失效呈現。


> ⛔ **SUPERSEDED / HISTORICAL — NOT ACTIVE（部分；DEC-128，客戶 2026-11-03）**：本檔下列範圍**已不是現行規則**——§0.1 三層定義；§2.1／§2.2 的 `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）`；§3.1 `▸ 完整 6 欄表／跨季趨勢（L3）`／`▸ 產業趨勢（L2）` 的 L2／L3 標籤；§3.2 `L1 摘要／▸ L2 明細`、`▸ 完整分析（L3）`；§3.3；§4.1／§4.2 `▸ L2：…rule IDs…`／`▸ L3：原始明細`；§5.1／§5.2 `▸ L2／L3：Digest raw snapshot、Registry 明細、工程診斷`（S30；ASCII 線框的其餘版面〔順序、CTA 位置、tile、W-1～W-11、DEC-127、W-4〕仍有效；ASCII 區塊內不加刪除線以免破壞版面，一律以本橫幅與各節橫幅為準）。**現行唯一有效讀法**＝`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` 與 `docs/DECISIONS.md` DEC-128；與本檔衝突時以該文件為準。**本檔其餘條文仍有效**；舊文一字未刪（歷史證據）；⛔ 不得依本檔被取代的範圍施工。（有意識的政策變更，不是漏刪；決策者 **客戶**（DEC-128）。）

- **狀態**：**客戶核准（Q3，2026-11-02；逐字見 DEC-123「客戶裁示 Q1～Q4」）**，附 W-4／W-5／W-9／W-10／W-11 條件（**§9**，與本檔他處衝突時以 §9 為準）；隨 #997 獨立稽核＋合併凍結。⛔ UI2 頁面 code 仍須待 Architecture 凍結並經 🟡 Model／Effort Change Gate。（2026-11-02 客戶裁示 Q1～Q4 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-123 裁示）；原文刪除線保留）<br>原文：~~**待客戶核准**（2026-11-02 獨立稽核 PASS with fixes 後改版：F3 ⚡ N 來源＝W-10、F5 W-5 計入範圍、F6 持股桌機對齊 Freeze＝W-11；客戶 (5)-13「four-page wireframe approved」；`CLAUDE.md` v3 §03-2 ① 草稿先行——**核准前 ⛔ 寫任何 UI2 頁面 code**）。隨 `docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md` 一併送審。~~
- **日期**：2026-11-02　**基準**：工作樹＝PR #996 head `139e315b`；`origin/main`＝`c1e10a62`（撰寫組 `git fetch` 實查；以當下為準）。
- **決策來源**：客戶 2026-11-02 裁示 (5)（逐字見 `docs/DECISIONS.md` DEC-123）：(5)-7 四頁 IA 固定、(5)-8 簡化 UI 不簡化 Decision Context、(5)-9 Mobile-first 第一屏四問「**禁止先做 desktop 再縮手機**」。**語意一律取自 `docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md`（下稱 Freeze）**，本檔只畫版面、不新增投資語意。
- **畫法**：每頁**先手機 390×844**（第一屏可用高約 791px＝844 扣底部導覽 53px；Freeze §16），**再桌機 1440×900**。桌機是手機順序的**放寬**（多欄並排），⛔ 由桌機縮成手機。
- **標記**：〔Fz §n〕＝Freeze 條號；**W-n**＝送客戶核准的版面點（§7）；**AI 總管暫定**＝版面提案、客戶可推翻。
- ⚠️ **揭露（`CLAUDE.md` §-2 規則 6）**：單組撰寫；**px 全部未實測**（UI2 尚無程式）；各頁實作批第一步以當時 main＋UI2 harness 實測，放不下時依 Freeze §16.5（縮字句 → 合併成一行 → 仍不行停在 Decision Gate；⛔ 自行把必要項移出第一屏）。

---

## §0 共通約定

### §0.1 層級

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：L1／L2（摺疊）／L3（展開）三層定義中的 L2／L3 頁內摺疊層。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


- **L1**＝結論與狀態（第一眼）；**L2**＝為什麼、反證、freshness、source（第二眼，摺疊）；**L3**＝raw table、完整明細、工程診斷（需要時才展開）〔Fz §2.0〕。**L1 ≠ 第一屏**：L1 可延伸到第一屏下方，但第一屏必須放得下該頁「不用滑」項目。
- **每張資料卡四欄**：value／short state／as_of／source〔Fz §9〕；⛔ 共用假的全域更新時間；頁首按鈕時間只能標「按更新時間」。

### §0.2 狀態呈現（全站同一套；語意取 Fz §5、§4）

| 態 | L1 字樣 | 色 | 何時 |
|---|---|---|---|
| 冷啟動（未按更新） | `⬜ 尚未載入 · 按 🚀 更新` | 灰 | session 尚無資料（idle；`CLAUDE.md` §1.A 第 4 點：未點擊＝灰色說明，⛔ 紅） |
| Missing | `⬜ 資料未取得`／`⬜ 資料未備` | 灰 | 應有但沒拿到／來源未發布、歷史不足、不適用 |
| Stale | `⚠ 過期 N 天`／`⚠ 可能已過期` | 琥珀 | 有資料但超過 freshness tolerance |
| Unavailable | `🔴 來源目前不可用`＋一句原因（L2 保留 `🔴 取得失敗` 子原因） | 紅（系統真錯誤） | 來源壞了 |
| Not evaluated | `⬜ 尚未評估`（子原因 `⬜ 尚未定義`／`⬜ 尚未核准／無法判定`~~；客戶逐字 `⬜ 未評估／資料不足` 保留~~） | 灰 | 規則未跑／未定義／未核准 |
| 無法判定（判定結果，非資料語意；DEC-124） | `⬜ 無法判定`（Risk Cap）／客戶逐字 `⬜ 未評估／資料不足`（DEC-074／075，字樣保留） | 灰 | 已進入判定，但必要輸入 Missing／Unavailable／Invalid／insufficient；⛔ 等同 Not evaluated；⛔ safe／無需調整／可加碼（2026-11-02 Semantic Correction Gate 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-124）；原文刪除線保留） |
| 功能尚未提供 | `⛔ 未接線`／`⬜ 尚未提供` | 灰 | 能力未做（≠ Unavailable，Fz §5.3）；📌 DEC-124：Capability／Implementation Availability State（Preview-only、與資料語意正交），⛔ 稱第 6 個資料語意態（2026-11-02 Semantic Correction Gate 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-124）；原文刪除線保留） |
| Danger（確定性違規） | `🔴 Risk Cap 超限 · 禁止新增曝險` | 紅＋**違規專用文字** | 只在 Q1 數值 Gate 啟用後才可能出現 |

永遠：missing ≠ 0；missing ≠ HOLD；missing ≠ neutral；unavailable ≠ safe；not evaluated ≠ safe〔Fz §5.1〕。紅色兩義（真錯誤 vs 確定性違規）**文字必須不同**〔Fz §4.1〕。

### §0.3 Chip

- Positive（✅ 綠）＝真正正向的 deterministic state；Warning（⚠ 琥珀）；Danger（🔴＋違規文字）；**Neutral／Info（ℹ／無符號、細外框）＝類型、產業、計數、估值口徑、資料來源**〔Fz §4〕。⛔ 用 `guard_chip` 類警告元件表示半導體、3 項、PE、股票〔客戶原句〕。
- `✅ 可讀`（資料狀態）與 Positive 投資狀態文字必須可區分〔Fz §4.3〕。

### §0.4 導覽（W-1，AI 總管暫定）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-129 S36，部分）：本節「桌機：左側欄 4 項…UI2 只重做元件，不改導覽結構」中**桌機左側只有 4 項**的部分已被取代——桌機左側 Navigation Rail 改為「Product／Logo → Login／Auth Status（compact Account Area）→ 📊🎯💼👤」（Account Area 不算第五頁、不增第五個主導航；Authentication State 須來自正式 auth contract、⛔ 由 URL／query 猜）。**手機底部固定四格、四頁固定、Audit／標的雙模式不是導覽項全部維持。** 現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §2.5 與 `docs/DECISIONS.md` DEC-129。


- 四頁固定：📊 市場／🎯 標的／💼 持股／👤 我的〔客戶 (5)-7〕；⛔ 第五頁。
- 手機：**底部固定列 4 格**（約 53px，計入第一屏扣除）；桌機：**左側欄 4 項**——沿用現行四頁導覽的外觀習慣（DEC-097 已核准形態），UI2 只重做元件，不改導覽結構。
- Audit 是 👤 我的頁內區塊、標的雙模式是 🎯 頁內切換，⛔ 變成導覽項。
- 📌 **2026-11-03 實作註記（append；本節原文一字未改）**：W-1 已於 New UI2 Batch 2 落地（手機底部固定四格 53px／桌機左側欄 176px／固定四頁；Streamlit 1.56.0 與 1.59.2 皆於 Chromium 量測通過）。證據與限制見 `docs/PROJECT_STATE.md` §54、BACKLOG §5.1.22；**這是實作，不是 W-1 amendment**（版面結構未變）。

---

## §1 第一屏四問對照表（客戶 (5)-9 × Freeze §0.1.6／§16「不用滑」）

| 頁 | ① 現在狀態 | ② 是否需要行動 | ③ 下一步 | ④ 主 CTA | 「不用滑」必要項（Fz） |
|---|---|---|---|---|---|
| 📊 市場 | 今日結論（一句，DEC-081 Q2-1 逐字）＋**市場目前狀態**（市場位階五態） | **⚡ N 項需處理／今日無需調整／⬜ 尚未評估**（來源見 **W-10**：System Action Aggregator（~~系統動作彙整層~~）建好前＝既有 ⚡ 語意〔`_market_blocks.render_alerts_block`：關鍵警示＋allocation conflicts〕或 `⬜ 尚未提供`；建好後＝彙整層跨頁 ⚡ N；⛔ 由位階推導） | N>0 →「看今日需處理 › 💼 持股」；冷啟動 →「按 🚀 更新」 | **🚀 更新今日戰情** | 市場目前狀態、Risk Cap、是否需要行動、主 Update CTA〔Fz §0.1.6〕 |
| 🎯 標的 | 模式＋精選摘要（資料日、產業 Top 5、候選 N／完整 M）或查詢摘要（代碼 名稱 判型） | **本頁不產生持股動作**（動作權威＝💼 System Action）；Risk Cap 狀態 1 行（⬜／🔴 時「候選僅供研究」） | 精選：「選一檔 › 🔍 查看此檔」；查一檔：往下看 6 維 | **[查詢]**（查一檔）／**[查看全部候選]**（精選） | mode、search、查詢摘要〔Fz §16.2〕 |
| 💼 持股 | 組合狀態 1 行（N 檔、資料日、判得出 N／M） | **今日需處理 N（加 · 換 · 減 · 暫停加碼）／今日無需調整／⬜ N 檔尚未評估**（Q2=A；計入範圍依 **W-5**：~~推薦~~ 客戶核准 A＝加／換／減＋暫停加碼計入，巡航／續抱／高溢價／🟡 留意只顯示分布；數字由System Action Aggregator（~~系統動作彙整層~~）產出） | 「看清單 ›」展開今日需處理 | **🚀 更新持股戰情**（沿用現行持股頁更新入口與字樣） | portfolio status、Risk Cap、是否需要處理〔Fz §16.3〕 |
| 👤 我的 | 連線狀態（Google／Sheet 末 6 碼／組合／觀察清單） | 連線異常才顯示（例：`⬜ 尚未登入`、`🔴 Sheet 讀取失敗`） | 依異常指路（登入／重新綁定） | **[Google 登入]**（未登入時）／**[切換 Sheet]**（已登入時） | connection state、primary management actions〔Fz §16.4〕 |

> Risk Cap 在**每頁**都只有兩種外露：`⬜ 無法判定`（Q1 數值 Gate 前恆為此）或 `🔴 Risk Cap 超限 · 禁止新增曝險`（數值 Gate 啟用後才可能）。⛔ 顯示曝險 %、⛔ 用持股市值合計或 session 總資金當分母〔Fz §0.1.4〕。

---

## §2 📊 市場（頁責任：「現在市場環境如何？風險多大？目前可以多積極？」〔Fz §2.1〕）

### §2.1 手機 390×844（先）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：下方線框的 `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 三行（含「標題逐字不改（DEC-117 Q2）」「指標危險度指路句保留」）**不得施工**；內容 MIGRATE→資料健康度／Evidence。其餘版面（含 DEC-127 CTA 順序）維持。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌──────────────────────────────┐ y≈0
│ 📊 市場              [🚀 更新] │ ← ④ 主 Update CTA（不用滑）
│ 按更新時間 11:02（非資料日）    │   ⬜ 尚未載入時：灰字「按 🚀 更新」
│ 今日結論：<一句，逐字>          │ ← ① DEC-081 Q2-1／DEC-109「必須在第一屏」
├──────────────────────────────┤
│ 市場目前狀態  ⟨多頭｜震盪｜轉守｜ │ ← ① 不用滑；五態字樣不變（DEC-105 2A）
│               空頭｜未評估⟩    │   ⛔ 映射偏多／中性／偏空
│ ℹ 資料日 10/31 · 來源 macro    │   field-level（缺 → ⬜ 資料日未提供）
├──────────────────────────────┤
│ Risk Cap  ⬜ 無法判定           │ ← 不用滑；Q1=A：數值未啟用前恆 ⬜
│           （上限數值尚未核准）  │   ⛔ 顯示 %；🔴 只在數值 Gate 後
├──────────────────────────────┤
│ 是否需要行動                    │ ← ② 不用滑
│ ⚡ 2 項需處理 › 看 💼 持股       │ ← ③ 下一步（N>0 才出現連結）
│                                │   ⚠ 此為彙整層建好後樣子；建好前
│                                │   顯示現行 ⚡ 列（W-10）
│  或「今日無需調整」              │   只在 0 個正式動作且 0 個未評估
│  或「⬜ 尚未評估（N 項判不出）」  │   ⛔ 判不出寫成無需調整
├──────────── 第一屏底（≈791）───┤
│ 今日主要風險（L1，緊接，⛔ 插隊）│ ← Q3-3；退化句逐字（DEC-117 Q6）
│ 🤖 OneBrain Outlook ⬜ 尚未提供 │   Stage G 前
│   ｜資料狀態 ✅ 14／16 可讀     │   coverage chip（⛔ 寫成 confidence）
│ Primary：台股主圖（約 220px）   │   加權＋MA「參考線」＋護欄句（逐字）
│ 核心指標卡（2 欄堆疊）           │   台股｜VIX｜US10Y｜利差｜DXY｜PMI/景氣
│  每卡：值 · 短狀態 · as_of · 源  │
│ 國際 small multiples（2×3）     │   DJI NASDAQ SOX DXY Yield
│ VIX＋既有門檻帶                 │   只引既有 SSOT 門檻，⛔ 新門檻
│ Macro mini／sparkline           │
│ 圖 C 大盤 EPS×PE：研究框架，未啟用│   Research Gate（Fz §11）
│ ▸ 為什麼（L2）：位階理由、五桶、 │
│   反證、資料新鮮度、來源         │
│ ▸ 指標明細（16 項）（L3）        │   標題逐字不改（DEC-117 Q2）；
│ ▸ 原始資料表／工程診斷（L3）     │   「指標危險度」指路句保留
└──────────────────────────────┘
```

### §2.2 桌機 1440×900（手機順序的放寬）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：下方線框的 `▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 三行（含「標題逐字不改（DEC-117 Q2）」「指標危險度指路句保留」）**不得施工**；內容 MIGRATE→資料健康度／Evidence。其餘版面（含 DEC-127 CTA 順序）維持。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌─────────────────────────────────────────────────────────────────────┐
│ 📊 市場  現在市場環境如何？風險多大？目前可以多積極？   [🚀 更新今日戰情] │
│ 今日結論：<一句，逐字>                                     按更新時間 … │
│ ┌市場目前狀態──────┐┌Risk Cap──────────┐┌今日主要風險──────────────┐ │
│ │ 震盪  ℹ 10/31     ││ ⬜ 無法判定       ││ <逐字退化句或前 N 項>     │ │
│ └──────────────────┘└──────────────────┘└──────────────────────────┘ │
│ 是否需要行動：⚡ 2 項需處理 › 看 💼 持股 ｜ 今日無需調整 ｜ ⬜ 尚未評估   │
│ 🤖 OneBrain Outlook ⬜ 尚未提供 ｜ 資料狀態 ✅ 14／16 可讀               │
│ ┌Primary：台股主圖＋MA 參考線（上緣入第一屏）───────────────────────────┐│
└─────────────────────────────────────────────────────────────────────┘
  ↓ 核心指標卡列（6 張一列）→ 國際 small multiples（1×5）→ VIX＋門檻帶 → Macro mini
  ↓ 圖 C Research → ▸ 為什麼（L2）→ ▸ 指標明細（16 項）／原始表／診斷（L3）
```

- ⚠ **⚡ 列（手機與桌機）**：上圖「⚡ N 項需處理／今日無需調整／⬜ 尚未評估」是**System Action Aggregator（~~系統動作彙整層~~）建好後**的樣子；**建好前顯示現行 ⚡ 列**（`_market_blocks.render_alerts_block`：關鍵警示＋allocation conflicts，文字照舊），或依 W-10 備選顯示 `⬜ 尚未提供`。
- 桌機三 tile 排法沿用 DEC-117 Q1／Q5 桌機部分（仍有效）；手機依 Q3=A：「今日主要風險」移到第一屏後、緊接、⛔ 插隊（supersede map S10／S11）。
- **W-10（⚡ N 來源）**：**System Action Aggregator（~~系統動作彙整層~~）（Architecture Gate §4.5，G3′）建好前**，「是否需要行動」**維持既有 ⚡ 語意**——`_market_blocks.render_alerts_block` 的內容（關鍵警示＋`allocation` conflicts，文字照舊；DEC-117／118 已核准行為）；**或**（備選）顯示 `⬜ 尚未提供`。**建好後**改讀彙整層的跨頁 ⚡ N（與 💼「今日需處理」同源、同計入範圍 W-5），既有關鍵警示與配置衝突移入 ⚡ 列 L2 明細（不刪）。推薦：建好前維持既有、建好後同源。⛔ 由市場位階推導。 📌 **客戶已核准（Q3，2026-11-02）**：W-10＝transitional contract、W-11＝依 Freeze（備選不採用）、W-5＝A；核准條件以 **§9** 為準（2026-11-02 #997 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正〕；原文刪除線保留）。
- **W-2**：手機第一屏若放不下「今日結論＋四必要項」，依 Fz §0.1.6 第 5 點：**任一項都不得自行移出，交 Decision Gate**。

---

## §3 🎯 標的（頁責任：「A. 系統替我找；B. 我指定一檔研究。必須明確切開。」〔Fz §2.2〕）

### §3.1 手機 390×844（先）——市場精選模式（預設）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`▸ 選股條件`、`▸ 產業趨勢 ⬜ 尚未建置（L2）`、`▸ 完整 6 欄表／跨季趨勢（L3）` 的 L2／L3 標籤不得施工；選股條件一行摘要、查看全部候選／CSV／查看此檔（使用者功能）維持；產業趨勢⬜ 改為短一行 limitation。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌──────────────────────────────┐
│ 🎯 標的                        │
│ ⟦ 市場精選 ⟧ ⟨ 即時查一檔 ⟩     │ ← mode（不用滑）；膠囊式（DEC-115 D8=B；
│                                │   floor 未驗則退回 A）
│ 🔍 [ 代碼／名稱 ______ ] [查詢] │ ← search（不用滑）；兩模式都外露（Fz §3.1-2）
│   名稱搜尋尚未提供，請輸入代碼  │   FUI-NAME-SEARCH 前的誠實提示
├──────────────────────────────┤
│ 精選摘要                        │ ← ① 查詢摘要（不用滑）
│ 資料日 10/31 · 產業 Top 5 ·     │
│ 候選 10／完整 50 檔             │   Top 10 只是切片（DEC-121 Q2；N=50 不變）
│ 市場位階 震盪 · Risk Cap ⬜ 無法判定│ ← ② 一行 context（同一份 market context）
│  （🔴 時：候選僅供研究）         │   ⛔ 任何「加碼」字樣
├──────────── 第一屏底 ──────────┤
│ 產業機會 Top 5（橫條）           │ ← Primary；依「近 5 日法人累計淨流入」
│  每列：產業(ℹ) 值 · 資料日       │   Missing ⛔ 補 0（DEC-121 Q1）
│ 候選 Top 10（精簡列）            │   代碼 名稱 類型(ℹ) 分數/狀態 · as_of
│  [查看全部候選 ›] [CSV]          │
│  每列 › 🔍 查看此檔（進 workspace）│ ← ③ 下一步
│ ▸ 選股條件（收合＋一行摘要）     │   DEC-121 Q2
│ ▸ 產業趨勢 ⬜ 尚未建置（L2）     │   DEC-092 Q5
│ ▸ 完整 6 欄表／跨季趨勢（L3）    │
└──────────────────────────────┘
```

### §3.2 手機 390×844（先）——即時查一檔模式（送出查詢後；精選自動收合）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`基本面（L1 摘要／▸ L2 明細）`、`▸ 完整分析（L3）` 的 L2／L3 摺疊不得施工；L1 摘要改精簡 chart-first 卡。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌──────────────────────────────┐
│ 🎯 標的                        │
│ ⟨ 市場精選 ⟩ ⟦ 即時查一檔 ⟧     │ ← 自動切換；精選收合（Fz §3.1-2）
│ 🔍 [ 2330 ] [查詢]             │
├──────────────────────────────┤
│ 2330 台積電  ℹ股票  ℹ半導體     │ ← 查詢摘要 Header（Neutral/Info chip）
│ 現價 … · 資料日 10/31 · 來源 TWSE│
│ 6 維 Snapshot（3×2 小格）        │ ← state＋短句，⛔ 大段 prose
│ 基本面 ✅… │ 估值 …           │
│ 籌碼 …    │ 趨勢 ⬜ 尚未定義  │   DEC-092 Q2
│ 產業 ⬜ 尚未定義│ 市場環境 震盪 │   同一份 market context
├──────────── 第一屏底 ──────────┤
│ Primary Price Chart             │
│ 基本面（L1 摘要／▸ L2 明細）     │
│ 估值：Current PE · PB            │ ← Fz §10；L2 外露 EPS basis／source／
│   Historical 區間圖（純歷史）    │   as_of、PE multiple、PE source／policy、
│   Forward ⬜ 資料未備（無 Forward│   calculation；EPS 標 TTM（唯一可得）
│   EPS 資料源）                   │   ⛔「EPS 45 × PE 24」不標時間軸
│   Scenario ⬜ 尚未核准           │
│ 籌碼（近 20 日＋爆量）           │
│ 產業 ⬜ ／ 風險 ⬜ 個股風險指標尚未提供│
│ 🤖 研究解釋 ⬜ 尚未提供          │   Stage G；⛔「買進 30%」類
│ [加入觀察（尚未提供）] disabled  │   Fz §3.3；⛔ 臨時寫入邏輯
│ ▸ 完整分析（L3）                 │
└──────────────────────────────┘
```

- **Session 隔離**〔Fz §3.2〕：查一檔＝session-only；⛔ 自動加入持股／觀察／candidate pool、改 strategy、寫 Sheet、改 Risk Cap、改 ranking。
- 「市場精選」內 › 🔍 查看此檔 ＝ 進入同一個 workspace（DEC-107 2A 仍有效）。

### §3.3 桌機 1440×900

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`↓ L2：基本面 → 估值 → …` 的 L2 標籤不得施工；順序（基本面→估值→籌碼→產業→風險→研究解釋）維持為精簡卡序。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌─────────────────────────────────────────────────────────────────────┐
│ 🎯 標的  系統替我找／我指定一檔研究                                      │
│ ⟦ 市場精選 ⟧ ⟨ 即時查一檔 ⟩     🔍 [ 代碼／名稱 ________ ] [查詢]        │
│ 精選摘要：資料日 · 產業 Top 5 · 候選 10／完整 50 ｜ 市場位階 · Risk Cap ⬜ │
│ ┌產業機會 Top 5（橫條，Primary）──────┐┌候選 Top 10（表）＋查看全部＋CSV──┐│
│ └─────────────────────────────────────┘└─────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
  查一檔模式：Header → 6 維（6 格一列）→ Primary Price Chart（左 2/3）＋估值摘要（右 1/3）
  ↓ L2：基本面 → 估值（§10）→ 籌碼 → 產業 → 風險 → 🤖 研究解釋 → 加入觀察（disabled）
```

- **W-3**：搜尋框兩模式都外露、送出即切換並收合精選（Fz §3.1-2 AI 總管暫定）。**W-4**：市場 context 一行（位階＋Risk Cap）放在標的頁第一屏（AI 總管暫定；理由：客戶 §38 Risk Cap blocked 時任何頁不得出現 unrestricted Add，標的頁須看得到封鎖狀態）。

---

## §4 💼 持股（頁責任：Phase 6 最重要頁；第一屏先看到 Portfolio Risk Cap、目前曝險、System Action State、今日需處理〔Fz §2.3〕）

### §4.1 手機 390×844（先）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`▸ L2：基本面、風險、籌碼、證據、rule IDs…`、`▸ L3：原始明細` 不得施工；evidence／rule IDs→Decision Digest／Evidence；原始明細→backend。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌──────────────────────────────┐
│ 💼 持股              [🚀 更新] │ ← ④ 主 CTA（沿用現行持股頁更新入口）
│ 組合：<名稱> · 12 檔 · 資料日 10/31│ ← ① portfolio status（不用滑）
│ 判得出 10／12（2 檔 ⬜ 尚未評估）│   coverage，⛔ 寫成可信度／機率
├──────────────────────────────┤
│ Risk Cap  ⬜ 無法判定           │ ← 不用滑；Q1=A
│ 目前曝險  ⬜ 資料未備（無現金／  │   ⛔ 自行發明分母／現金／總資產
│           總資產來源）          │
├──────────────────────────────┤
│ 今日需處理 3（加 1 · 換 1 · 減 0 │ ← ② 不用滑（Q2=A）；計入範圍 W-5
│   · 暫停加碼 1）                 │   推薦 A：暫停加碼（正式行動 id）計入
│  留 7（分布：巡航／續抱／高溢價／│   其餘「留」只顯示分布
│   🟡 留意，不計入需處理）        │
│  ＋「⬜ 2 檔尚未評估」           │   判不出另列，⛔ 算進「留」或「無需調整」
│  或「今日無需調整」              │   只在計入組皆 0 且 0 個未評估
│ › 看清單                        │ ← ③ 下一步
├──────────── 第一屏底 ──────────┤
│ 今日需處理清單（L1；分支原名）   │
│  加：0050 加碼 ⚠ Risk Cap 無法判定│ ← Q1-4：加碼列必標；⛔ 當作無上限
│  換：2xxx 🔴 換出                │   swap_level 原名
│  減：（強制停利／分批停利／汰弱）│   ⛔「減碼 1/2」「全出」
│ 建議持股（市場端上限）：xx～yy%  │ ← DEC-051／PQ-C6-3 已核准，維持（Q1-7）
│  缺有效上限 → 建議持股：無法判定 │   risk_cap_gate 字串逐字
│ 🤖 OneBrain 持股摘要 ⬜ 尚未提供 │   Stage G；⛔ 現行 Gemini 直呼路徑
│ Holdings 精簡表（4 欄）          │   代碼｜名稱｜報酬｜System Action
│  ▸ 每列展開：比例 成本 現價 策略 │   外幣列 ⛔ 與 TWD 加總（DEC-101(1)）
│ Overview：產業曝險／集中度圖     │   performance／benchmark ⬜ 資料未備
│ ▸ L2：基本面、風險、籌碼、證據、 │   兩套刻度揭露（P1R-P6-WF-TWO-SCALES）
│   rule IDs、80/20、停利、換股、  │
│   VaR／壓測／配息               │
│ ▸ L3：原始明細                   │
└──────────────────────────────┘
```

### §4.2 桌機 1440×900（**對齊 Freeze §16.3 已拍板線框＝W-11 推薦**）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`↓ … ▸ L2 明細 → ▸ L3 原始` 不得施工（同 §4.1）。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌─────────────────────────────────────────────────────────────────────┐
│ 💼 持股  組合：<名稱> · 12 檔 · 資料日 10/31 · 判得出 10／12   [🚀 更新] │
│ ┌Portfolio Risk Cap┐┌目前曝險──────────┐┌組合狀態──────────────────────┐ │
│ │ ⬜ 無法判定       ││ ⬜ 資料未備       ││ 12 檔 · 判得出 10／12          │ │
│ └──────────────────┘└──────────────────┘└──────────────────────────────┘ │
│ 今日需處理 3（加 1·換 1·減 0·暫停加碼 1）｜留 7（分布）｜⬜ 2 檔尚未評估 › │
│ 🤖 OneBrain 持股摘要 ⬜ 尚未提供（Stage G）                               │
│ ┌Primary：產業曝險／集中度圖────────────────┐┌建議持股（⑤，已核准區間）──┐│
│ │                                           ││ xx～yy%（缺上限→無法判定）││
└─────────────────────────────────────────────────────────────────────┘
  ↓ 今日需處理清單（分支原名；加碼列標「Risk Cap 無法判定」）
  ↓ Holdings Table（L1 八欄：代碼 名稱 持股比例 成本 現價 報酬 策略(⬜ 未分類) System Action）
  ↓ performance／benchmark（⬜ 資料未備）→ ▸ L2 明細 → ▸ L3 原始
```

- **W-11（持股桌機第一屏）**：**推薦對齊 Freeze §16.3**——第一屏＝三格（Risk Cap／目前曝險／組合狀態）＋今日需處理一行＋OneBrain 槽＋Primary 圖與 ⑤ 已核准建議持股區間，Holdings Table 在第一屏下方。**備選（待客戶核准才採用）**：Holdings Table 優先放第一屏、Primary 圖下移。 📌 **客戶已核准（Q3，2026-11-02）**：W-10＝transitional contract、W-11＝依 Freeze（備選不採用）、W-5＝A；核准條件以 **§9** 為準（2026-11-02 #997 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正〕；原文刪除線保留）。

- **W-5**：「加／留／換／減」分組外觀**與計入範圍**（Fz §0.1.5-2：分組為總管提案；分支名原名照寫）。**請客戶確認哪幾組計入「今日需處理」**：「留」組＝巡航、🟢 續抱、**暫停加碼**、高溢價、🟡 留意。**A（推薦）**：「加／換／減」＋**暫停加碼**計入「今日需處理」（理由：暫停加碼是 `RULE_ID_ALLOWLIST` 的正式行動 id `pause_add`〔`dividend_station.ACTION_PAUSE_ADD`〕）；巡航／續抱／高溢價／🟡 留意只做分布。**B**：只計「加／換／減」（則只有暫停加碼或 🟡 留意的日子，會顯示「今日無需調整」）。兩者皆：「今日無需調整」只在計入組皆 0 且 0 個未評估時出現。建議分組（沿 Fz §20 Q2 A 題文，**⛔ 讀成新規則**）：加＝加碼；留＝巡航、🟢 續抱、暫停加碼、高溢價、🟡 留意；換＝🔴 換出；減＝強制停利（>+3σ）、分批停利（>+2σ）、汰弱；⚪ 資料不足＝`⬜ 尚未評估`。 📌 **客戶已核准（Q3，2026-11-02）**：W-10＝transitional contract、W-11＝依 Freeze（備選不採用）、W-5＝A；核准條件以 **§9** 為準（2026-11-02 #997 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正〕；原文刪除線保留）。
- **W-6**：Holdings Table 手機 4 欄＋展開、桌機八欄〔客戶 §22〕；DEC-089 G6=A ~~其餘欄下沉 L2~~（supersede map S12）。 ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S43）：「下沉 L2」的頁內落點已取代→其餘欄屬 Evidence／使用者分析精簡卡，見 Active Contract §3.3。

---

## §5 👤 我的（頁責任：設定＋管理＋追溯〔Fz §2.4〕）

### §5.1 手機 390×844（先）

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：`▸ L2／L3：Digest raw snapshot、Registry 明細、工程診斷` 不得施工；Data Freshness／System Information／raw／工程診斷→👤 資料健康度（Level 1／2／3）；Audit 入口（Digest Viewer L1、Rule Registry 唯讀）維持為稽核面（預設收合；Active，DEC-130 (b)；~~⚠ PROVISIONAL~~ 已升格）。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌──────────────────────────────┐
│ 👤 我的                        │
│ 連線狀態                        │ ← ① connection state（不用滑）
│  Google ✅ 已登入（帳號遮罩）    │   未登入：⬜ 尚未登入
│  Sheet …a1b2c3（末 6 碼）✅     │   讀取失敗：🔴 Sheet 讀取失敗＋原因
│  組合：<名稱> · 觀察清單：<名稱> │
├──────────────────────────────┤
│ [切換 Sheet] [選組合] [選觀察清單]│ ← ④ primary management actions（不用滑）
│ [Google 登出]                   │   未登入時主 CTA＝[Google 登入]
├──────────── 第一屏底 ──────────┤
│ ── 一般設定 ──                  │
│  Strategy ⬜ 尚未提供            │   依既有正式能力（Fz §2.4）
│  Notifications ⬜ 尚未提供       │
│  Display preference ⬜ 尚未提供  │
│ ── Audit ──                     │
│ ▸ Decision Digest               │ ← L1 human-readable；Stage F 前
│   ⬜ 尚未提供（待 Headless Digest）│   ⬜；⛔ 顯示 key／secret／token
│ ▸ Rule Registry（唯讀）          │   只列 RULE_ID_ALLOWLIST 6 id；
│   Rule ID · 參數 · 現值 · 版本 · │   version／effective_from 缺 →
│   生效日 · 決策／來源            │   ⬜ 資料未備；⛔ slider／編輯／儲存
│ ▸ Data Freshness                │   每來源：資料日 · 狀態 · 來源
│ ▸ System Information            │   版本、部署、資料健康（唯讀）
│ ▸ L2／L3：Digest raw snapshot、 │   過 scrub_secrets；Sheet ID 只末 6 碼
│   Registry 明細、工程診斷        │
└──────────────────────────────┘
```

### §5.2 桌機 1440×900

> ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128 S30）：同 §5.1；桌機兩欄版面維持。現行見 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`。本節其餘（不含上述範圍）仍有效。


```
┌─────────────────────────────────────────────────────────────────────┐
│ 👤 我的                                                                │
│ 連線狀態：Google ✅ ｜ Sheet …a1b2c3 ✅ ｜ 組合 <名稱> ｜ 觀察清單 <名稱>  │
│ [切換 Sheet] [選組合] [選觀察清單] [Google 登出]                         │
│ ┌一般設定──────────────────┐┌Audit────────────────────────────────────┐│
│ │ Strategy ⬜ …             ││ ▸ Decision Digest   ▸ Rule Registry       ││
│ │ Notifications ⬜ …        ││ ▸ Data Freshness    ▸ System Information  ││
│ └──────────────────────────┘└─────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
```

- **W-7**：Audit 四入口放我的頁第一屏下方（L1 入口、內容 L2）。**W-8**：Digest Viewer L1 範例句型 `VIX 32.4　<rule id 或空>　→ 高波動狀態`；**無 Registry id 者不顯示 id 欄**（`R-VIX-02` 類 id 不存在，⛔ 編造；Fz §12.2）。

---

## §6 各頁狀態矩陣（冷啟動／Missing／Stale／Unavailable／Not evaluated）

| 頁 | 冷啟動 | Missing | Stale | Unavailable | Not evaluated |
|---|---|---|---|---|---|
| 📊 市場 | 今日結論與位階 `⬜ 尚未載入 · 按 🚀 更新`；Risk Cap `⬜ 無法判定`；是否行動 `⬜ 尚未評估`；圖槽灰底說明（⛔ 紅） | 個別指標卡 `⬜ 資料未取得`；位階缺 Required Core → `⬜ 未評估`；主要風險冷啟動不出列（既有語意） | 指標卡 `⚠ 過期 N 天`，as_of 照實標 | 指標卡 `🔴 來源目前不可用`＋原因；**部分失敗的真錯誤外露在今日結論正下方**（DEC-118 問題 2=D1，仍有效） | 趨勢／產業 `⬜ 尚未定義`；OneBrain `🤖 ⬜ 尚未提供` |
| 🎯 標的 | 精選：`⬜ 尚未載入 · 按 [載入精選]`（沿用現行 gate）；查一檔：只有搜尋框 | 候選欄 `⬜ 資料未取得`（⛔ 補 0、⛔ 視為最強／最弱）；估值資料日 `⬜ 資料日未提供` | 精選摘要資料日標 `⚠ 可能已過期` | 掃描源失敗 `🔴 來源目前不可用`（「掃失敗不假報 0」） | 6 維：趨勢／產業 `⬜ 尚未定義`；Forward `⬜ 資料未備`；Scenario `⬜ 尚未核准` |
| 💼 持股 | `⬜ 尚未載入 · 按 🚀 更新`；未登入 → 指向 👤 我的登入 | 個別持股缺值 → 該列 `⬜ 資料未取得`，**⛔ 當續抱**（missing ≠ HOLD）；曝險 `⬜ 資料未備` | 報價 `⚠ 過期 N 天` | Sheet／報價源 `🔴 來源目前不可用` | 判不出的檔數另列 `⬜ N 檔尚未評估`，**⛔ 算進「今日無需調整」**（Q2-4） |
| 👤 我的 | 連線狀態先畫（不需更新）；Audit 內容 `⬜ 尚未載入` | Registry version／effective_from `⬜ 資料未備` | Data Freshness 逐來源標 `⚠` | `🔴 Sheet 讀取失敗`／`🔴 來源目前不可用` | Digest Viewer `⬜ 尚未提供（待 Headless Digest）` |

---

## §7 ~~送客戶核准的版面點~~ 版面點（W-1～W-11；~~送客戶時重點列 W-4、W-5、W-9、W-10、W-11~~ **客戶已核准，Q3**；W-4／W-5／W-9／W-10／W-11 的核准條件見 §9）（2026-11-02 客戶裁示 Q1～Q4 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-123 裁示）；原文刪除線保留）

| # | 點 | 推薦 | 依據 |
|---|---|---|---|
| W-1 | 導覽：手機底部 4 格、~~桌機左側欄 4 項~~ ⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-129 S36）：桌機左側 Navigation Rail＝Product／Logo → Login／Auth Status（compact Account Area）→ 四頁；手機四格不變（沿用現行形態） | 沿用 | DEC-097；(5)-7 |
| W-2 | 市場手機第一屏：今日結論＋市場目前狀態＋Risk Cap＋是否需要行動＋主 CTA；今日主要風險緊接其後 | 照 Q3=A；放不下交 Gate | Fz §0.1.6 |
| W-3 | 標的搜尋框兩模式都外露；送出即切換並收合精選 | 照 Fz §3.1-2 | AI 總管暫定 |
| W-4 | 標的頁第一屏一行市場 context（位階＋Risk Cap） | 加 | 客戶 §38 |
| W-5 | 持股「加／留／換／減」分組外觀、分組歸屬、**計入「今日需處理」的範圍** | **客戶選 A**：加／換／減＋暫停加碼計入；巡航／續抱／高溢價／🟡 留意只顯示分布（~~B：只計加／換／減~~） | Fz §0.1.5-2／-3（分組＝總管提案） |
| W-6 | Holdings Table 手機 4 欄＋展開、桌機八欄 | 照 | 客戶 §22；S12 |
| W-7 | Audit 四入口在我的頁第一屏下方 | 照 | 客戶 §25 |
| W-8 | Digest Viewer 無 Registry id 時不顯示 id 欄 | 照 | Fz §12.2 |
| W-10 | 市場頁「⚡ N 項需處理」來源 | 彙整層建好前維持既有 ⚡ 語意（關鍵警示＋allocation conflicts）；建好後改讀彙整層跨頁 ⚡ N（備選：建好前 `⬜ 尚未提供`） | Fz §0.1.6；G3′ |
| W-11 | 💼 持股桌機第一屏 | 對齊 Freeze §16.3（Primary 圖＋⑤ 區間在第一屏，表在下）；備選：表優先 | Fz §16.3 |
| W-9 | 覆蓋度標籤改名：市場「信心度」→「資料齊備度」、持股「訊號可信度」→「可判定覆蓋度」 | 改名（不改數字與語意） | Fz §7；`FUI-CONFIDENCE-LABEL-RENAME` |

---

## §8 未驗與限制

- 單組撰寫；**px 全部未實測**；UI2 尚無程式、無 harness（`NUI2-VF-HARNESS`）；手機市場頁第一屏能否放下五項未知（Phase 4 舊版實量：⚡ 頂端 loaded y1016 > 791，夾具，僅參考）。
- 名稱搜尋（`FUI-NAME-SEARCH`）、加入觀察 CTA 啟用（ME-P2／HI-5）、Strategy／Notifications／Display preference 皆**未提供**，線框以誠實 ⬜ 呈現。
- 本檔不新增任何投資語意；與 Freeze 有出入時以 Freeze 為準，與客戶原文有出入時以原文為準。

## §9 客戶裁示 Q3（2026-11-02）落點（**與本檔他處衝突時以本節為準**）

> 出處：客戶 2026-11-02 裁示 Q3「四頁 wireframe 核准」（逐字見 DEC-123）。〔客戶 Q3〕＝客戶原文要點。

- **四頁線框：客戶核准。** W-1～W-3、W-6～W-8 照 §7 推薦核准。
- **W-4（🎯 標的頁 context row）**：核准，但**只能是輕量 context row／chip**〔客戶 Q3〕，⛔ 搶過：**查一檔**、**標的基本面**、**valuation／company-first research**；⛔ 把市場技術訊號變成單一股票的主要判斷。→ 落實：一行、Neutral／Info chip 外觀、字級小於查詢摘要，置於查詢摘要**之下**；查一檔模式中 6 維 Snapshot 的「市場環境」維**不得排在第一格、不得以 Warning／Danger 色調主導**（AI 總管暫定）。
- **W-5（今日需處理計入範圍）**：**A**。「今日需處理」包含 **加、換、減、暫停加碼**；「暫停加碼」本身是正式 action code，⛔ 顯示成「今日無需調整」〔客戶 Q3〕。**🟡 留意若只是資訊狀態、沒有正式 action code，仍不得自行升格成 portfolio action**〔客戶 Q3〕（只在「留」分布出現）。計數由 **System Action Aggregator** 產出（Architecture Gate §4.6）；**Aggregator 實作前，§4 示意中的計數一律呈現 `⬜ 尚未提供（待 System Action Aggregator）`**，VM ⛔ 自行加總。
- **W-9（覆蓋度標籤）**：核准，使用「**可判定覆蓋度**」；⛔ 使用「訊號可信度」（避免被誤讀成 calibrated confidence／probability）〔客戶 Q3〕。市場頁「信心度」→「資料齊備度」隨 W-9 一併核准。
- **W-10（📊 市場 ⚡ N）**：核准作為 **transitional contract**〔客戶 Q3〕。**System Action Aggregator 完成以前**，市場頁沿用的舊警示（`_market_blocks.render_alerts_block`：關鍵警示＋allocation conflicts）必須：
  1. 清楚標 **source／scope**（例：`ℹ 來源：關鍵警示＋配置衝突（市場層）· 非系統動作`）；
  2. ⛔ 假裝是新的 System Action State（不得用「System Action」「今日需處理」字樣命名）；
  3. ⛔ 形成第二套 Action Authority（不得輸出加碼／減碼等持股動作字樣）；
  4. 與 💼 持股頁衝突時 **⛔ 自行選一邊**——兩邊**並列揭露**（並列揭露的做法＝AI 總管暫定，客戶可推翻）（例：「市場警示：⚡ 2 項｜持股頁今日需處理：⬜ 尚未提供」），並在 L2 說明兩者來源不同。
  **Aggregator 完成後，市場與持股必須改成同一 canonical action source**〔客戶 Q3〕（Architecture Gate §4.6.9 M-A4）。§2 示意中「⚡ N 項需處理／今日無需調整／⬜ 尚未評估」即 Aggregator 完成後的樣子。
- **W-11（💼 持股桌機）**：核准；依 Freeze：**圖表、建議持股區間、後續表格**〔客戶 Q3〕（§4.2 版面）。**建議持股區間不得被誤寫成已啟用的 Portfolio Risk Cap；兩者語意維持分離**〔客戶 Q3〕→ 落實：~~建議持股卡標題固定「建議持股（市場端上限，DEC-051／PQ-C6-3）」~~ 建議持股卡標題**沿用現行已核准字樣「建議持股水位（市場端）」**（`page_hold.build_position_cap_card` 的 label；卡面⛔ 放 DEC 編號）（AI 總管暫定，客戶可推翻）（2026-11-02 #997 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正〕；原文刪除線保留）；⛔ 用「Portfolio Risk Cap」「已啟用上限」等字樣；Portfolio Risk Cap tile 在 Q1 數值 Gate 前恆 `⬜ 無法判定`，兩者 ⛔ 互相引用或並排成同一指標。

## §10 實作註記（2026-11-03，New UI2 Batch 3；append-only；本檔 §0～§9 原文一字未改）

- **📊 市場**（§2.1／§2.2）：今日結論已落地為第一屏首列（FAKE 示意句，DEC-081 Q2-1 句型）；今日主要風險已落地為 L1、緊接第一屏四問之後（手機堆疊、桌機三 tile 同列）；退化句 DEC-117 Q6 逐字。「⚡ N 項需處理」欄位仍為 capability `⬜ 尚未提供（待 System Action Aggregator）`（W-10 不變）。
- **🎯 標的**（§3.1～§3.3）：模式切換（膠囊 radio）→ 搜尋框＋搜尋 CTA → 查詢摘要／W-4 context 行 → 當前模式內容；搜尋為 disabled 示意、查一檔為 FAKE 結果＋6 維 Snapshot；加入觀察 disabled。**§3.2 手機線框的「Primary Price Chart／基本面／估值／籌碼／產業／風險／研究解釋」區塊未做**（僅 L2 占位，`NUI2-TARGET-SEARCH-FUNCTIONAL`）。排序偏差：搜尋列（＝④ 主 CTA 錨點）置於 ① 查詢摘要**之上**（線框 §3.1 的 mode→search→摘要順序），故標的頁的「④」編號標籤不顯示。
- **👤 我的**（§5.1／§5.2）：三態＋動作列＋依狀態主 CTA；FAKE skeleton，無 OAuth。Wireframes §5.1 例示的 `⬜ 尚未登入` 字面**未採用**（見 `NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW`）。
- 以上為實作，**不是 W-1～W-11 的 amendment**（版面結構未變）。證據與限制見 `docs/PROJECT_STATE.md` §56、BACKLOG §5.1.24。

- 📌 **2026-11-03 DEC-127 補註（append；§0～§9 與本節上文原文一字未改）**：📊 市場頁「更新 CTA 排第一屏最後」是 implementation deviation，已**依本檔 §2.1／§2.2 與 DEC-117 Q5 修正**為 頁首→🚀 更新今日戰情 CTA→今日結論→（手機：①狀態／Risk Cap／②／③；桌機：3 tile→②→③）；今日主要風險仍緊接其後。客戶明示：**不是規格衝突、不改本檔條文**；四問（§1）是資訊需求，不代表 DOM 須按 ①→④ 排列。實作＝`first_screen_html(cta_first=True)`（只用於市場頁；持股／我的維持原序）＋CSS grid 列序；CTA 列原因句與按鈕同列、不再顯示「④」編號標籤（資訊不刪）。桌機 CTA 為結論之上的獨立緊湊列，與線框『頁首列右側』非逐像素等同（`NUI2-MARKET-CTA-DESKTOP-PLACEMENT`）。**W-4**：客戶 2026-11-03 確認目前 Neutral／Info 實作符合 §9 W-4 條件、不再待覆核（`NUI2-TARGET-W4-RED-ON-UNAVAILABLE` 收斂；valuation／基本面區塊落地後須重驗）。證據 `docs/vnext/newui2_batch3b/`。（有意識的補註，不是漏刪；決策者 客戶〔DEC-127〕）
