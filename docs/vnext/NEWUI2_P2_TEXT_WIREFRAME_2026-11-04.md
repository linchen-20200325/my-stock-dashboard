# New UI2 P2 文字線框（📊 市場：Primary 誠實空槽＋SPEC 行；現行義務）

- **狀態**：P2 已施工（客戶 DEC-133／(19)：G-1＝A、G-2＝B、G-3＝A；實作補記見 `docs/BACKLOG.md` §5.1.26「P2 完成補記」）。本檔**不授權任何實作**，不是新 Decision、不是第二套產品憲法、不是 Real Feed／OneBrain／Digest／歷史序列接線授權；只保存 P2 仍有效的呈現與驗收義務。
- **效力順序（衝突時）**：客戶原文（DEC-081／117／119／122／127／128～133 fence）＞ 現行產品目標 `NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`（R7，§2 為準）＞ `NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`（AC）＞ 本檔。
- **順序已被後續裁示取代的部分**：P2 當時的「今日主要風險 → OneBrain → Primary 槽 → 指標卡」中，**OneBrain 位置**已由 DEC-157 改為「Primary → 核心指標卡 → OneBrain」，R7 §2 另規定頁底全寬單一 OneBrain 槽；本檔不再描述 OneBrain 位置，以 DEC-157／R7 為準。
- ⚠ 單組撰寫、待總管複驗；全稱句的驗證方式逐處標明；「未驗」見文末。

**P2 範圍（客戶 (18) 二，僅兩項）**：① OneBrain 位置調整（已由 DEC-157 後續取代，見上）；② 台股 Primary 主圖區塊＋短 SPEC 的**誠實空槽**（沒有正式歷史圖表資料時**不繪製假走勢線**）。**要求保留**：已核准的市場頁首屏順序與主 CTA；市場狀態、Risk Cap、是否需要行動、今日主要風險；既有圖表、卡片與資訊層級；導覽與桌機原有布局。

---

## 1. 「今日主要風險／是否需要行動」排序依據（客戶特別要求；仍有效）

### 1.1 逐字引用

| 來源 | 排序（逐字） |
|---|---|
| **Active Contract §3.1**（表頭「應有（順序依 Wireframes §2.1／§2.2 與 DEC-127；`KEEP`）」） | 「頁首 → 🚀 更新今日戰情 CTA（含不可用原因）→ 今日結論（逐字）→ 市場目前狀態（五態；⛔ 偏多／中性／偏空）／Risk Cap（`⬜ 無法判定`）／今日主要風險（L1；退化句逐字）→ **是否需要行動** →…」（其後 OneBrain／Primary／指標卡的相對順序以 DEC-157、R7 §2 為準，本欄不引） |
| **Wireframes §2.1 手機**（ASCII） | …「Risk Cap ⬜ 無法判定」→「**是否需要行動** … ② 不用滑」→（第一屏底）→「**今日主要風險**（L1，緊接，⛔ 插隊）← Q3-3；退化句逐字（DEC-117 Q6）」→…（其後相對順序以 DEC-157、R7 §2 為準，本欄不引） |
| **Wireframes §2.2 桌機**（ASCII） | 「┌市場目前狀態┐┌Risk Cap┐┌**今日主要風險**┐」→「**是否需要行動** …」→…（其後相對順序以 DEC-157、R7 §2 為準，本欄不引）；並註：「桌機三 tile 排法沿用 DEC-117 Q1／Q5 桌機部分（仍有效）；手機依 Q3=A：『今日主要風險』移到第一屏後、緊接、⛔ 插隊（supersede map S10／S11）。」 |
| **DEC-117 Q1**（客戶，桌機） | 「桌機採 3 個核心狀態 tile：市場位階／建議總持股水位／今日主要風險」（手機 2＋1 部分已被 DEC-122 Q3=A 取代，只限手機） |
| **DEC-117 Q5**（客戶） | 「頁首 → 更新 CTA → 今日結論 → 3 個核心狀態 → ⚡需要處理 → AI／資料狀態 → Primary Visual」 |
| **DEC-117 Q6**（客戶） | 主要風險外露層採縮短行；「未評估不等於安全／資料不足／無法判定／尚未載入／真錯誤」退化／護欄句逐字外露（只管**內容**，不管順序） |
| **DEC-117 Q7**（客戶） | 手機第一屏優先順序：「今日結論 > 核心狀態 > 是否需行動 > Primary Visual」 |
| **DEC-122 Q3=A**（客戶，手機） | 手機第一屏不用滑：「市場目前狀態／Risk Cap／是否需要行動／主 Update CTA」；「『今日主要風險』緊接第一屏之後，仍屬 L1，不得被 L2／L3 插隊」；正式 supersede DEC-117 Q1 手機 2＋1 |
| **DEC-127**（客戶） | 「頁首 → 🚀 更新今日戰情 CTA → 今日結論 → 3 個核心狀態 tile」；四問是資訊需求，不代表 DOM 須固定 ①→④；「frozen visual contract 優先決定此頁 CTA 位置」 |
| **W-10 / Wireframes §9**（客戶 Q3 核准） | 「⚡ N」為 transitional contract，來源／範圍須標明；不改順序 |
| **Execution Spec §2 第 2 點**（AI 撰寫附件） | 「…→ 是否需行動（W-10…）→ 今日主要風險；**維持 DEC-127 已核准手機首屏順序與例外**。」 |
| **現行程式**（驗證：AppTest DOM 序＋`src/ui2/shell/css.py` 的 L1 grid 規則） | 手機＝CTA→結論→狀態→Risk Cap→**是否需要行動**→下一步→**今日主要風險**；桌機＝CTA→結論→**三 tile（含今日主要風險）**→是否需要行動→下一步 |

### 1.2 判斷

- **差異的實質**：只有一處、且只在**手機**。Active Contract §3.1 把「市場目前狀態／Risk Cap／今日主要風險」寫成**同一格（以斜線連接）並排在「是否需要行動」之前**——這正是**桌機三 tile 排法**（Wireframes §2.2、DEC-117 Q1 桌機）；套到手機就與 Wireframes §2.1／DEC-122 Q3=A（手機：是否需要行動在前、今日主要風險緊接其後）相反。桌機沒有差異。
- **哪個是客戶已核准的視覺契約**：Wireframes §2.1／§2.2 經客戶 Q3「四頁 wireframe 核准」（DEC-123；Wireframes §9），手機順序另由客戶 DEC-122 Q3=A、DEC-127 裁示明確；三者皆為客戶原文依據。Active Contract 是 AI 撰寫的整理文件，其檔頭自述「**本文件不是新的客戶裁示**」，§3.1 表頭又自述「順序依 Wireframes §2.1／§2.2 與 DEC-127」——即它**委託**排序給 Wireframes，不是另立一套；§12 第 3 點也規定與客戶原文不一致時以原文為準。
- **現行實作與已核准契約一致**（§1.1 末列）；Active Contract §3.1 該格不是客戶裁示，不得因整理而變更頁面責任。

### 1.3 結論

> **以 Wireframes §2.1（手機）／§2.2（桌機）＋DEC-122 Q3=A＋DEC-127＋DEC-117 Q1／Q5 桌機部分為準。無兩處客戶原文互相矛盾，故不列為待客戶裁示。**（單組判斷）
> 手機：頁首 → CTA → 今日結論 → 市場目前狀態 → Risk Cap → 是否需要行動 → 下一步 → 今日主要風險（緊接，⛔ 被插隊）；桌機：…→ 三 tile（狀態／Risk Cap／今日主要風險）→ 是否需要行動 → 下一步。其後 Primary／指標卡／OneBrain 的相對順序以 DEC-157 與 R7 §2 為準。
> 頁面責任不變；P2 不改上述任何既有順序。

---

## 2. P2 現行呈現義務：台股 Primary 誠實空槽＋一行 SPEC

| 項 | 義務 | 條文依據 |
|---|---|---|
| 空槽高度 | 依內容高度（標題＋一行說明＋SPEC 行），**不**預留 220px 灰框（避免把「尚未提供」畫成載入中的圖） | DEC-133 G-1＝A |
| 標題 | 「🇹🇼 台股趨勢」（DEC-117 Q4 原詞；「Primary」為內部詞，不上畫面） | DEC-117 Q4 |
| 空槽文案 | Capability 字樣 `⬜ 尚未提供`（`TEXT_NOT_PROVIDED`）＋既有原因句家族「此項目尚未開放」；**灰底說明，⛔ 紅**；⛔ 不繪製假走勢線／假 sparkline／假 MA；⛔ 以 `⬜ 資料未取得` 冒充（那是資料語意）；⛔ 新造字樣 | Wireframes §6；DEC-124 |
| SPEC 行格式 | `SPEC｜最新收盤參考｜<來源>｜資料日 <日期>｜缺值不補`（實作 `src/ui2/components/html.py:spec_line_text`）；**省略頻率欄**，⛔ 手寫「日頻」 | DEC-133 G-2＝B；AC §4 |
| SPEC 欄位值 | **只取 TWII 卡既有 `freshness`**：`<來源>`＝`freshness.source`（`TWII_SOURCE_TEXT`＝「本地加權指數歷史快取（來源 Yahoo）」，定義於 `src/services/market_twii_view_service.py`〔DEC-191 已拿掉「，每日更新」；⛔ 寫死頻率〕，⛔ 改寫成 TWSE）；`<日期>`＝`freshness.as_of`（ISO 原樣；缺 → `⬜ 資料日未提供`，⛔ 補今天）；來源缺值＝整欄省略、不自創字樣 | DEC-133 G-2＝B |
| 最新收盤參考 | SPEC 描述的是槽將使用的正式來源／資料日，**不代表歷史序列已接**；SPEC 行不得出現「近 N 日」「MA」等區間／指標欄位；TWII 最新收盤值≠歷史圖表資料，不得讓使用者誤以為主圖已有正式歷史序列 | 客戶 (18) 三；DEC-133 |
| TWII 卡 Missing／Unavailable | SPEC 依卡原樣（缺 → `⬜ 資料日未提供`）；槽本體仍是 `⬜ 尚未提供`；不因卡 Unavailable 把槽改紅（槽是 Capability，與資料語意態正交） | DEC-124／DEC-130 |
| 手機指標卡垂直位置 | 手機上指標卡位置會下移，客戶已接受（G-3＝A）；導覽餘裕維持 ≥160px 驗收門檻，未達即停止、不擅自改設計；⛔ 宣稱「第一屏不增不減」 | DEC-133 G-3＝A；DEC-127 |
| 不含（P2 不做） | 歷史序列、MA 參考線、y 軸、圖例、護欄句（真圖才有）；國際 small multiples／VIX 門檻帶／Macro mini／圖 C 空槽；micro-tag 統一；coverage chip | 客戶 (18) 二 |

**保留清單**：首屏順序、主 CTA、四問內容（市場目前狀態／Risk Cap `⬜ 無法判定`／是否需要行動／今日主要風險含 DEC-117 Q6 退化句與 W-10 transitional）、既有指標卡內容與樣式、導覽——P2 皆未動；Single Action Authority／Risk Cap／System Action／Digest／OAuth 未動。

---

## 3. 驗收準則與施工邊界（仍有效）

1. **T_new_6**：`tests/test_ui2_contract_teeth_pending.py::test_T_new_6_main_chart_has_short_spec_line` 已畢業（`GRADUATED_TEETH`，不得再掛 xfail／skip）。加強守衛：(a) `SPEC｜` 行 DOM 位置符合現行順序；(b) SPEC 的 `<來源>`／`<資料日>` 與 TWII 卡 `freshness` **字面相等**；(c) 空槽 0 個 `svg／polyline／canvas／vega` 且含 `⬜ 尚未提供`。
2. **順序守衛**：`ui2-m-l1`（CTA→結論→…→今日主要風險）之後不得被 L2／L3 或 expander 插隊；`OneBrain Outlook` 只出現一次。
3. **第一屏必要項不得退化（W-2）**：手機 390px 第一屏＝今日結論＋狀態＋Risk Cap＋是否需要行動＋主 CTA，今日主要風險緊接其後；W-2 與第一屏四問表**未列指標卡**為必要項（單組讀法）。
4. **截圖**：真實 390px／1440px 截圖（📊 × FAKE 冷啟動／已載入／Unavailable／Stale＋Real），不只依 DOM；目視確認空槽無走勢線、灰底非紅、SPEC 可換行、不橫向捲動。
5. **實作形態**：以既有常數於 `src/ui2/views/market.py` 組空槽、SPEC 取自 TWII 卡 `freshness`；VM／canonical／scenarios／baseline 不為此變更（內部技術決策，不需客戶裁示）。
6. **mutation（施工時必附，實測轉紅後還原）**：拿掉 SPEC 行 → T_new_6 紅；空槽畫入 `<svg>`／`<polyline>` → 無假圖守衛紅；SPEC 來源改寫死 `TWSE` → 與卡 freshness 相等測試紅。
7. **Model×Effort**：純 presentation 可 Sonnet 5.5＋Medium（依 `PROJECT_RULES.md` 第 18 節，不足才停手）。**STOP → Opus＋High／Gate 的觸發**：需改 `get_twii_trend_view` 呼叫期數、新增任何序列／MA、改 VM schema，或在空槽顯示任何非 `⬜ 尚未提供` 的數值。
8. **仍禁止**：歷史序列／MA／假圖；新增 Human UI expander；把 OneBrain 槽寫成「已可讀完整資料」；一批超過兩項。

---

## 4. 資料位置對照（對 #1007 計畫與 REAL_FEED_MAPPING）

分類沿用 #1007 計畫 §1（A 已接／B 已有 service 未接／C PORT／D Data Gap／E 正式限制）；Stop Gate 沿 REAL_FEED_MAPPING §6。

| 槽／欄位 | 現有 VM 欄位（檔案:符號） | canonical service | 分類 | Stop Gate／備註 |
|---|---|---|---|---|
| OneBrain 槽（標題＋`⬜ 尚未提供`） | `PageVM.context.sections` key `onebrain`（`tests/fixtures/ui2_scenarios.py` 的 `_sections_market`；`src/services/ui2/real_canonical.py` 的 `_market`） | 無（Stage G，產品碼 0 檔） | **E**（能力未核准）；內容原樣（`⬜ 尚未提供`）；位置依 DEC-157／R7 §2（頁底全寬單一槽） | SG-09；不碰 Digest／OneBrain runtime |
| OneBrain「資料狀態」coverage chip | **無** | 需 Digest evidence coverage | **D／E**（缺資料＋需新契約） | SG-09；`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY` 維持 open；**P2 不加** |
| Primary 槽標題＋`⬜ 尚未提供`＋原因句 | **無對應 VM 欄**（Capability 標記，非資料） | 無 | 純 presentation 空槽 | 實作形態見 §3 第 5 點；不新增資料來源 |
| SPEC 資料日 | `CardVM(card_id="twii").field.freshness.as_of`（`html.freshness_html`）；來源鏈 `twii_card_spec` ← `TwiiFact.as_of` ← `TwiiTrendView.as_of` | `market_twii_view_service.get_twii_trend_view`（`:68`；新鮮度取自 `load_twii_close().attrs`） | **A 已接** | 缺 → `⬜ 資料日未提供`；⛔ 補今天 |
| SPEC 來源 | `…field.freshness.source` ← `TwiiFact.source` ← `TWII_SOURCE_TEXT`（`market_twii_view_service.py`） | 同上 | **A 已接** | 內容為「本地加權指數歷史快取（來源 Yahoo）」，非 TWSE |
| SPEC 頻率 | **無欄位** | service 註解「parquet 每一列就是一個交易日」（DEC-191 已刻意拿掉來源字串的「每日更新」，不得以之佐證頻率） | D（無正式欄，僅註解） | **P2 省略頻率欄**；手寫「日頻」須客戶明示同意（G-2）；不新增來源 |
| SPEC 來源缺值字樣 | 卡 `freshness.source=None`（FAKE 冷啟動） | — | D（無既有字樣） | 不自創；依 DEC-133 G-2＝B 整欄省略 |
| SPEC 日期格式 | 卡 `freshness.as_of`＝ISO `YYYY-MM-DD` | `_iso()` | A | 原樣帶出（ISO，不轉 MM/DD） |
| SPEC「缺值不補」 | 政策字樣（Active Contract §4），非資料 | — | 政策字樣 | 與 §1 Fail Loud 同向；不產生數值 |
| **歷史序列 xs／close** | `TwiiFact.close`（目前長度 1） | `get_twii_trend_view(n)` **已能回 n 日 xs/close**（`TwiiTrendView.xs/close`）；UI2 `src/services/ui2/real_feed.py` 的 `TWII_CARD_DAYS = 1`只呼叫 n=1 | **B 已有 service 未接** | **P2 不接**：改 n、或把序列放進 VM＝接線批（依 #1007 §7／REAL_FEED_MAPPING；`NUI2-TWII-TWO-PATHS` 須先擇一：`twii_ohlcv.parquet` vs readiness `taiex`）；**TWII 最新收盤值≠歷史圖表資料**（客戶 (18) 三） |
| **MA（MA5／60／120／200）** | **無** | Legacy 圖 A 的 MA 是 `market_strategy.get_market_assessment` 算好、經 session `mkt_info` 傳入的**最新純量**水平參考線，非滾動序列（`src/ui/views/_market_blocks.py` 圖 A 註解）；來源在 session，未 PORT | **C PORT** | **P2不接、不自造滾動算法**；若要新增滾動 MA＝新公式（SG-14，Opus High／Gate） |
| y 軸／圖例／護欄句 | 無 | 隨真圖 | 隨接線批 | 同上 |

**邊界（逐字落實客戶 (18) 三）**：不新增資料來源、MA 公式或圖表判斷；不改 Risk Cap、System Action、Digest schema、OAuth；不以 UI ViewModel 取代完整 Decision Digest。**VM 保存≠Digest 已有**：OneBrain 槽只是位置調整的誠實佔位，**不是** Digest／OneBrain 可讀完整資料的證據。
**未驗（據實）**：「`get_twii_trend_view(n)` 能回 n 日序列」依讀碼（`market_twii_view_service.get_twii_trend_view`）與 #1007 計畫；P2 **未**對實際 parquet 做 n>1 runtime 驗證（也不該，因 P2 不接）。「MA 來源在 session」依讀碼 `_market_blocks.py` 註解與 #1007 QA 勘誤；未窮舉其他 caller。
---

## 5. 限制與未驗（據實）

- 單組撰寫，未經第二組獨立複驗；§1.3 判斷（Active Contract §3.1 為桌機三 tile 的扁平轉述）為讀條文所得，結論僅是「以客戶已核准者為準」，未新增決定。
- 空槽尺寸、SPEC 單行是否撐破以真瀏覽器截圖為準；本檔無 px 實測。
- 全稱句「P2 不改任何既有順序／內容」＝依 `market.py` 讀碼與 §2 設計，以 §3 的守衛驗證；本檔不可當作已驗證。
- `get_twii_trend_view(n)` 能回 n 日序列依讀碼（`market_twii_view_service.get_twii_trend_view`）；未對實際 parquet 做 n>1 runtime 驗證。
- Safari／Firefox／真機／Cloud 未驗。
