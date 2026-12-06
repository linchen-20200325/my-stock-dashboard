# CLAUDE.md 歷史分冊（2026-11-12 搬入；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`CLAUDE.md`（main `16a93a4e`，完整 SHA `16a93a4ee7673fd21c0f07a1f2d32a1ad5ed8dc8`）原 L1074–L1114，共 1 個連續區段（§0「填寫紀錄」標題行之下的引言與步驟 1～4）；**逐字、依原順序**行切片搬入，未改字、未重排、未摘要。**搬移日**：2026-11-12。**依據**：客戶 DEC-173 Q4「CLAUDE.md 僅允許真正失效的純歷史內容歸檔；重複補註可在不改變規範效力下收斂為指向。永久規則、現行補註、客戶原文、規範位階及必要上下文一律保留。」與 Q6（逐字搬至 repo 內正式歷史分冊、保留 Git 歷史與可還原路徑）。**未搬**：§0 標題行；§-1.5.C 全節（含「**掃描方法**」條列：`CLAUDE.md` §-1.5.G 引言宣告 §-1.5.C「一字未刪未改、全部仍然有效」，依總管從嚴裁定留主檔）；§-1.5.G 全節（含「方法（三步）」「掃描結果（據實）」：盲點 1「牴觸只有上述 5 處」以掃描結果為直接上下文，依 Q4「必要上下文一律保留」與總管從嚴裁定留主檔）；§8.2.A.2「已確認死碼 → 已移除（v19.181 detox）」小段（「**保留** `src/data/macro/macro_cache_reader.py`」句與移除紀錄同一行，整行留主檔；其餘僅剩粗體小標，單獨搬走會使該行失去上下文，故整段不搬），以及其餘全部條文。
> **定位**：本檔為歷史分冊，非現行規則、非 SSOT、非接手點；現行規則與其位階一律以 `CLAUDE.md`（含各節標題、刪除線、補註、客戶原文 fence）、`PROCESS.md`、`docs/DECISIONS.md` 為準。文中「本節」「本輪」「上述」「本次」「見 §…」「下一欄」等相對指涉，一律指搬移前的 `CLAUDE.md`。
> **還原**：每段以 `CLAUDE_HISTORY_SEGMENT` 註解夾住、標原行號；取該段 BEGIN 註解後的一個空行之後、END 註解前的一個空行之前的行（即原行，依原行號順序），替換主檔對應 `CLAUDE_HISTORY_INDEX` 區塊（BEGIN 註解行至 END 註解行，含兩端；區塊上標 `lines=` 原行號），即逐位元組還原；或 `git show 16a93a4e:CLAUDE.md`。

<a id="claude-hist-0"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=CLAUDE.md base=16a93a4e lines=1074-1114 -->

> Bootstrap 流程全 4 步完成,§0 已從「BOOTSTRAP 紀錄」改名為「填寫紀錄」。
> 完整收尾證據按時序記錄如下。

**步驟 1｜探查專案** — 已完成,三組並行 Explore agent 掃描,涵蓋：
- meta-docs（README/STATE/ARCHITECTURE/SPEC/DATASTATION/STRATEGY_MANUAL/MACRO_CALIBRATION）
- 27 個外部資料來源 endpoint + 單位 + 發布延遲 + 修正風險
- 14 類門檻常數 + 10 大單位陷阱 + TTL 對照表 + 時區/日曆使用

**步驟 2｜填寫待填欄位** — 已完成,以下節次依現有 code 證據填妥（每條附 `file:line`）：
- §2.1 SSOT 5-Tier 27 來源權威分級
- §2.3 Point-in-Time 各源發布延遲 + 修正風險表
- §2.4 Freshness max_age 對照（依 `shared/ttls.py` + macro_core 常數）
- §3.1 Schema 主要 DataFrame 表（待議：是否導入 pandera）
- §3.2 範圍 / 合理性檢查（依 `MACRO_THRESHOLDS` + 領域知識）
- §3.3 反捏造 — 14 類 magic number 盤點（含 SSOT vs inline 標記）
- §3.4 Benford 適用性判斷
- §4.1 8 大單位陷阱
- §4.2 不變量斷言
- §4.4 Welford 適用性判斷
- §4.5 時序對齊（**無**第三方 trading calendar lib）
- §4.6 領域邊界（9 種 TW 股市特有狀態）
- §8 架構先行 — 7 層分層 + 5 條硬規則 + 3 處灰色地帶（v3 增補,evidence: ARCHITECTURE.md §1-§7 + SPEC.md §5）

**步驟 3｜回溯稽核** — 已完成,違憲清單分高/中/低三級;以下 W 系列 + S-H 系列 PR 逐一收斂：
- W1（v18.241 群 A/B/C）：14 處 SSOT 抽出 + EX-CACHE-1/EX-L0-1/EX-AI-1 例外登記（EX-AI-1 v18.399 已退役）
- W3a/W3b（#253）：4 處 inline magic SSOT 抽出 + 收斂 §3.3 表
- W4（#252）：刪死碼 get_nas_proxy 群
- W5-1（#254）：data_loader 5 處 except:pass 收窄 + log
- W5-2（#255）：9 處 except/empty 補 log + 註解
- W5-3（#256）：tw_stock_data_fetcher 加註 §8.2.A EX-CACHE-1+EX-L0-1 例外
- S-H1/H3/H4/H5/H6（#257）：Stock §8.2 5 項違憲全結案
  - S-H4：merrill_clock fetch_pmi_history 下沉 tw_macro（L2→L1 重構）
  - S-H1：data_loader 死碼 safe_fetch_strict 刪除
  - S-H3：etf_fetch 4 處 st.error/warning/session_state → print + module-level dict + accessor
  - S-H5/H6：app.py + etf_dashboard 直呼 L1 → EX-PASSTHRU-1 例外登記（類比 Fund F-H6）

**步驟 4｜收尾** — 已完成。
- §3.3 反捏造 ❌ 0 項（原 14 類 magic number 全 SSOT 化）
- §8.2 高項違憲 0 項（S-H1/H3/H4 真重構；S-H5/H6 EX-PASSTHRU-1 例外登記）
- §8.2.A 例外清單：EX-L0-1 / EX-CACHE-1 / EX-PASSTHRU-1 / EX-OAUTH-1(v18.431 補登)(EX-AI-1 + EX-RENDER-1 已退役)
- 證據：全部 commit history + PR description 保留於 origin/main。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=1074-1114 -->


---

## 2026-12-05 追加搬入（STK-RULE-UNBLOCK-3；取代制）

> **來源與依據**：AI2 派工 STK-RULE-UNBLOCK-3（#1199 c7440566301、c7440766371）；取代制——失效／被取代的現行條文在主檔直接改成現行文字，舊文字**逐字**搬入本分冊（比照 DEC-173 Q4／Q6）。**base**：main `7006ed1a`（原行號指該 base 的 `CLAUDE.md`／`PROCESS.md`）。本節追加段含 `PROCESS.md` 原文，因 `PROCESS.md` 無獨立歷史分冊，併於此。⛔ 非現行規則、非 SSOT、非接手點；文中「本節」「上述」等相對指涉，一律指搬移前的原檔。

<a id="claude-hist-u3-1"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=CLAUDE.md base=7006ed1a lines=12-26 -->

## Governance Sync V1.0｜2026-12-05（換窗必讀索引；STK-GOV-SYNC-V1）

> 索引不是規範本文：**逐則讀原文，不可只看本摘要**。原文皆在 #1199（`https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-<ID>`）。**本小節不覆蓋產品藍圖、金融語意、資料權利、安全與既有 Gate；與 §-2.T 併讀。**

- **讀取次序**：索引 c7437782067 → HOT／HANDOFF r16 `c7409177475` → `c7437386712`（O 優先驗收）→ `c7437441352`（產品交付優先）→ `c7437657106`（資源比例、三線〔已由 c7439336751 改五線〕、Work 第二階段）→ `c7437737655`（Work 日常職責移交）→ 最新差額 `c7439095791` → `c7431817051`／`c7439063434`（自主）→ `c7439171240`（靜默）→ `c7439336751`（五線）→ `c7438873523`（GPT 產品驗收）→ `c7438995074`（Work）→ `c7439246741`（V2 游標：股票未擴用）→ `c7439346657`／`c7439366988`（本輪收斂）。讀序內各留言的「三線」數字一律依 c7439336751 讀作五線（其餘條件不變）。**本小節是全部 Claude 角色唯一現行啟動入口**；HANDOFF／PROJECT_RULES 的啟動段只指向這裡，不另列讀序。
- **驗收**：股票例行非作者驗收、整合驗收優先由 **O1-stock**（AI2 指定；AI2 owner 紀錄 #1199 c7439557296，GPT 督導 c7438135827）負責（O 不適任或為作者時，AI2 另指派合格非作者）；**作者≠驗收**，原 Gate 要求特定外部／雙組／Cloud E2E 能力而 Claude 無法合法滿足時標 HOLD／NV 並升級 GPT，不以自驗替代。
- **Work 日常職責已移交**：CI 監看／失敗分類／根因／工程稽核／日常 QA 整合驗收／研究證據整理＝**D1-stock**（AI2 裁定；AI2 owner 紀錄 #1199 c7439557296，GPT 督導 c7438135827）。GitHub Actions 執行 CI；**AI 監看≠CI PASS**。D1／O1 均不得驗自己寫的東西。
- **ChatGPT Work 僅額外專項**：Work 無固定任務、不是固定依賴，額度未恢復不得阻塞施工；第二輪候選已交件並已由 #1333 合併；第三輪 WAIT-QUOTA＋前置等待（c7438995074），不取消、不改派、不假稱執行。
- **五線動態平行（c7439336751，取代原三線上限的數字，其餘條件不變）**：最多五條獨立產品實作線，不是固定五個部門、不強制填滿；等 CI／QA／PR／授權／部署只代表**該線**等待，其他無依賴合法 READY 在容量允許時補位；每個寫入範圍唯一 Writer。唯讀研究／CI 監看／非作者 QA 不占線；寫入型工作一律納入 AI2 容量管理，不得偽裝成唯讀。
- **資源參考（非強制配額，c7439346657 第 4 點、c7439336751 第 3 點）**：團隊 **80% 產品交付／15% 必要解阻整合驗收／5% 一般管理與歷史整理**；95％＝產品＋必要工作合計；普通清理最多約 5%，可為 0%；Work **70／25／5** 只在客戶另行指派的額外專項內有效。安全、權利、資料正確性、正式驗收不得省略。
- **產品交付優先**：派工與排序以 New UI2 五頁、OneBrain 四 Lens、M1–M7、合法真資料、正式 Cloud 的實際交付為第一優先；局部 HOLD 不凍結其他合法 READY。
- **跨專案溝通（不經客戶傳話）**：僅確有依賴時，向基金唯一 SSOT（`my-Fund-dashboard` #1296）追加 `<!-- XPROJECT-RELAY:V1 -->`（唯一 message_id、來源精確留言／HEAD、核實事實、最小請求、責任角色與 Gate）；對方以 `<!-- XPROJECT-ACK:V1 -->` 回 ACCEPT／INFO／HOLD／NV＋證據；**按 message_id 去重、無差額不留言、不越權喚醒對方、不傳敏感資料、不混用金融規則、不替對方裁決**。
- **窗口**：GPT＝客戶唯一窗口與產品總管；Claude 總管＝工程規劃、派工、施工、CI 監看。超出原授權、金融語意、權利、安全、費用、部署或正式 Gate 的保留事項仍升級 GPT／客戶。
- **靜默與自主**：靜默（c7439171240）——客戶未主動查詢且無真正需本人回答／操作的問題時，聊天不輸出進度、計畫、完成、CI／QA／PR 狀態、ACK 或「繼續執行」，必要證據照原 SSOT／PR 規則回存；工程真正要提問先找 AI2。自主（c7431817051／c7439063434）——AI2 在原授權內閉環解阻，已答的不重問，`GPT_NEEDED`／`CUSTOMER_NEEDED` 舊標籤只用於定位，局部 HOLD 不擋其他 READY；具名保留 Gate 不降，上拋途徑 AI2→GPT→客戶，先查已答。
- **回報**：讀回以原 SSOT 收件／施工／驗收紀錄為證；ACK≠履約；沒有實際提交就標 NV；聊天依 c7439171240 靜默。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=12-26 -->

<a id="claude-hist-u3-2"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROCESS.md base=7006ed1a lines=8-10 -->

- **冷熱資料分離**：專案根目錄必須維持極簡 `STATE.md`。每次任務**僅限讀取此檔與目錄結構**來理解專案目標，嚴禁要求使用者重複解釋。
    - 📌 **2026-11-12 取代註記 D2（本條原文一字未刪未改；有意識的政策變更，不是漏刪；決策者 客戶）**：「每次任務**僅限讀取此檔**（`STATE.md`）與目錄結構」**不再是唯一接手方式**。現行查核順序（GitHub-first＋五檔 SSOT）：① 即時 GitHub main／Open PR／Issue／CI／branches → ② 現行高位階治理（`CLAUDE.md`、本檔、`PROJECT_RULES.md`）與相關正式契約 → ③ 五檔 SSOT（`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、`docs/HANDOFF.md`、`docs/PROJECT_STATE.md`）中與本任務相關的最新有效部分 → ④ 最新 handoff → ⑤ 必要時才查歷史與原始 Decision。`STATE.md` **保留**作歷史／相容來源，**不得刪除**；「嚴禁要求使用者重複解釋」**仍有效**。兩邊理由：舊條（單一極簡檔接手）省 token、免客戶重複解釋，理由仍成立；被權衡掉是因為 `STATE.md` 已不是現況唯一來源，GitHub 實況與五檔 SSOT 才是（見 `PROJECT_RULES.md` 第 15 節、第 25 節；原 `CV1-DR-04` 未調和衝突由本裁示解決）。來源：客戶 2026-11-12 正式裁示（客戶回覆「我同意」；內容轉錄自總派工 §六）；DECISIONS 正式登錄：DEC-172（#1152 合併後補登）。
- 📌 **2026-12-05 註記（入口唯一化，c7439095791）**：本 §1 與 D2 查核順序是入口之後的事實查核序；Claude 角色啟動入口＝`CLAUDE.md` Governance Sync。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=8-10 -->

<a id="claude-hist-u3-3"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROCESS.md base=7006ed1a lines=12-15 -->

- **主動壓縮**：階段任務完成時，主動提醒我執行 `/compact` 指令，保留核心決策並清理無用推理鏈。
    - 📌 **2026-12-05 取代註記（本條原文一字未改；有意識的政策變更，不是漏刪；決策者 客戶；c7439171240、c7439095791）**：階段完成**不再主動對客戶輸出**，`/compact` 提醒隨之取消；上下文失效、反覆誤用已核規則或工具會話不可恢復時，才依交接機制換窗，其餘原地接續。
    - ✅ **與 `CLAUDE.md §-1.5` 第二條「嚴禁打擾客戶」正交，本條未動（2026-08-27 判定）**：提醒執行 `/compact` **不是請示** —— 沒有把任何技術決策外包給客戶，而是**只有客戶按得到的操作**的交班通知，性質同 `CLAUDE.md §-1.5.A-7` 的「這項沒實測到，客戶請看哪裡判讀」。**但**不得夾帶技術問題搭便車：提醒就只是提醒。
    - 📌 **2026-10-17 補註（本條原文一字未刪未改；有意識的政策變更，不是漏刪；決策者客戶，DEC-060）**：~~`/compact` 提醒併入完整階段完成時的 ≤5 行完成回報內（一句即可），不另起一則訊息，也不構成 `PROJECT_RULES.md` 第 3 節三種打斷情況之外的第四種。~~ → 現行見 c7439171240：不另發完成回報，`/compact` 提醒隨之取消（見上一則取代註）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=12-15 -->

<a id="claude-hist-u3-4"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROCESS.md base=7006ed1a lines=40-41 -->

- **PR 規範**：請直接 merge PR + 存檔 (STATE.md) 與同步 ARCHITECTURE.md、SPEC.md。
    - 📌 **2026-12-05 現行註（本條原文未改）**：merge 依現行 Merge Gate（見 `PROJECT_RULES.md` 第 10 節、第 31.2 節；`CLAUDE.md` §-1.5.A-6），具名 Gate 不降（c7431817051）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=40-41 -->

---

## 2026-12-05 追加搬入（STK-RULE-UNBLOCK-4；取代制）

> **來源與依據**：AI2 派工 STK-RULE-UNBLOCK-4（#1199 c7439346657／c7439366988／c7440766371；#1338 收斂 CV1-DR-04）；取代制——現行條文在主檔直接改成現行文字，舊文字**逐字**搬入本分冊。**base**：main `40f844b7`（原行號指該 base 的 `PROJECT_RULES.md`／`CLAUDE.md`／`docs/BACKLOG.md`）。純歷史紀錄，非現行規則；已被取代之原文不得當現行依據。

<a id="claude-hist-u4-1"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROJECT_RULES.md base=40f844b7 lines=1046-1047 -->

- ⚠️ **已知未調和**：`PROCESS.md` §1「每次任務只讀 STATE.md」與第 15 節五檔讀序衝突（`CV1-DR-04`，未裁示）。本節**不改 `PROCESS.md`**；在客戶裁示前，新 session 依第 15 節五檔清單＋`CLAUDE.md` Governance Sync 入口，`STATE.md` 只作歷史參考（撰寫組讀法，單組）。
  - 📌 **2026-11-12 補註（上句原文一字未刪未改）**：上句所稱「未裁示」已由客戶 2026-11-12 **D2** 裁示解決——`PROCESS.md` §1 已加取代註記，讀序見下方索引。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=1046-1047 -->

<a id="claude-hist-u4-2"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROJECT_RULES.md base=40f844b7 lines=1051 -->

> - **D2 讀序（GitHub-first＋五檔 SSOT；現行＝事實查核優先序，Claude 啟動入口見 `CLAUDE.md` Governance Sync，c7439095791）**：① 即時 GitHub main／Open PR／Issue／CI／branches → ② 現行高位階治理（`CLAUDE.md`、`PROCESS.md`、本檔）與相關正式契約 → ③ 五檔 SSOT 中與本任務相關的最新有效部分 → ④ 最新 handoff → ⑤ 必要時才查歷史與原始 Decision。`STATE.md` 保留作歷史／相容來源，不得刪除（`PROCESS.md` §1 取代註記）。與第 15 節第 3 點、第 25.2 節事實軸同向。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=1051 -->

<a id="claude-hist-u4-3"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROJECT_RULES.md base=40f844b7 lines=102 -->

- **回報格式（正式；DEC-060）**：「完整技術／稽核證據留在 PR。」「對客戶的一般完成回報原則 ≤5 行。」「若真正需要客戶裁示，可超過 5 行，但只保留完成裁示所需資訊。」落地方式：`CLAUDE.md` §-1.5 v1 第三條「自我審核」五段、第四條／v3 §04 三段式交付報告（含 §-1.5.F 判定 6 清理項目逐檔列出）、`PROCESS.md` §4 四段報告 —— **仍必須完整產出**，寫在 **PR 描述**；~~對客戶的完成回報是其 ≤5 行摘要＋PR 連結；`PROCESS.md` §1 的 /compact 提醒併入完成回報的 ≤5 行內。~~ → 現行見 c7439171240：不另發完成回報，完整證據在 PR；`PROCESS.md` §1 的 /compact 提醒落在 PR／SSOT。`CLAUDE.md`、`PROCESS.md` 已依客戶授權同步加註，三檔間不再有回報格式張力（撰寫組判讀，GB 稽核複核，2026-10-17）。⛔ 揭露義務不減（下方限定第 4 條）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=102 -->

<a id="claude-hist-u4-4"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROJECT_RULES.md base=40f844b7 lines=228 -->

  6. 若 context 已不安全：先完成安全交接落盤；`/compact` 後仍有規則漂移或狀態不確定，就回報「🟡 建議換新對話」。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=228 -->

<a id="claude-hist-u4-5"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=CLAUDE.md base=40f844b7 lines=24 -->

| AI2 | §-2、§-1.5.A-6、§-1.5.F 判定 3／8、`PROCESS.md` §3、`PROJECT_RULES.md` 第 10 節／第 31.2 節、`docs/DECISIONS.md`、#1199 最新 |

<!-- CLAUDE_HISTORY_SEGMENT:END lines=24 -->

<a id="claude-hist-u4-6"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/BACKLOG.md base=40f844b7 lines=3429 -->

| **P3-G05-LAUNCHER-1** | C1-G05 c7437685339；AI2 裁定（DEC-233 G-05） | 官方 viewport launcher（`wired_status_launcher`／`measure_viewport`）不支援 `HoldingsPanel` 注入（`app_ui2` 以旗標 `run_holdings_readonly`、預設關），operable 版面目前只能以 scratchpad launcher 在 fixture 下量測 | 待辦（非阻擋） |

<!-- CLAUDE_HISTORY_SEGMENT:END lines=3429 -->

---

## 2026-12-05 追加搬入（STK-DOC-PATCH-5；取代制）

> **來源與依據**：AI2 派工 STK-DOC-PATCH-5（Work c7447597632「仍需修正」2、3；GPT c7447638525；O-1339 c7443237905 非阻斷建議）；取代制——被換掉的現行文字**逐字**搬入本分冊。**base**：main `e66f7d94`（原行號指該 base）。純歷史紀錄，非現行規則。

<a id="claude-hist-u5-1"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=.claude/agents/stock-data-integrity.md base=e66f7d94 lines=47 -->

`CLAUDE.md` §1、§6、§-1.5.F 判定 3；`PROJECT_RULES.md` 第 4 節（Stop／Decision Gate）、第 13 節（Investment Domain Constitution）；`docs/DECISIONS.md` 最新 DEC；`docs/HANDOFF.md` 檔尾 Resume Checkpoint。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=47 -->

<a id="claude-hist-u5-2"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/BACKLOG.md base=e66f7d94 lines=279 -->

| **CV1-DR-04** | Decision Required | 低 | PR-f1：`PROCESS.md` §4「merge 後存檔 STATE.md」與登記本（HANDOFF、現又有 `docs/BACKLOG.md`、`docs/HANDOFF.md`）的關係 | `PROCESS.md@f0a6c474:47`；`H:2625`；DEC-004 | blocked-on-customer（舊題，已在 handoff 分支 §5／§6） | 隨 BL-MIGRATE-1 遷移時併入；不另重送（DEC-013） |

<!-- CLAUDE_HISTORY_SEGMENT:END lines=279 -->

<a id="claude-hist-u5-3"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/BACKLOG.md base=e66f7d94 lines=4 -->

> `HANDOFF.md`（分支 `claude/stock-dashboard-handoff-g9dtm0`）只留 **current state／active work／next step／major blocker & decision**，

<!-- CLAUDE_HISTORY_SEGMENT:END lines=4 -->

<a id="claude-hist-u5-4"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=CLAUDE.md base=e66f7d94 lines=17 -->

- **共用必讀底線（全部 Claude 角色）**：本小節＋§-2.T＋§1＋自己角色在下表列的條款。新會話、規則版本變更、有疑義或涉安全／授權時，重讀 #1199 適用原件，不能用摘要代替授權；版本未變且上下文有效時不重複讀全文（c7440766371）。平台自動注入的 CLAUDE.md 是會話啟動時的版本；在途會話收到派工單所附治理指紋（最後修改 `CLAUDE.md`／`PROCESS.md`／`PROJECT_RULES.md` 的 main commit）與本地不同時，先 `git fetch`，並從 origin/main 重讀本小節與自己角色條款，不依注入舊版行事（c7440766371：規則指紋與程式 HEAD 分開記、版本變更時重讀）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=17 -->

<a id="claude-hist-u5-5"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROJECT_RULES.md base=e66f7d94 lines=102 -->

- **回報格式（現行；c7439171240 取代 DEC-060「≤5 行摘要＋PR 連結」之長度原則）**：完整技術／稽核證據留在 PR。落地方式：`CLAUDE.md` §-1.5 v1 第三條「自我審核」五段、第四條／v3 §04 三段式交付報告（含 §-1.5.F 判定 6 清理項目逐檔列出）、`PROCESS.md` §4 四段報告 —— **仍必須完整產出**，寫在 **PR 描述**；不另發完成回報，`PROCESS.md` §1 的 /compact 提醒不對客戶輸出（見現行 `PROCESS.md` §1「換窗與壓縮」）；真正需要客戶裁示時只保留完成裁示所需資訊。⛔ 揭露義務不減（下方限定第 4 條）。原行（含 DEC-060 引文與 2026-10-17 讀法）逐字存 [分冊 L133–L133](docs/archive/historical/CLAUDE_HISTORY_2026-11-12.md#claude-hist-u4-3)

<!-- CLAUDE_HISTORY_SEGMENT:END lines=102 -->

<a id="claude-hist-u5-6"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=CLAUDE.md base=e66f7d94 lines=45 -->

- **自主**（c7431817051、c7439063434）：AI2 在原授權內閉環解阻，已答的不重問；`GPT_NEEDED`／`CUSTOMER_NEEDED` 舊標籤只用於定位，局部 HOLD 不擋其他 READY；具名保留 Gate 不降，上拋途徑 AI2→GPT→客戶，先查已答。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=45 -->

<a id="claude-hist-u5-7"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=PROCESS.md base=e66f7d94 lines=21 -->

- **逐條分流**：AI2 先按問題 ID／別名、有效答覆及精確版本查證。原契約內可逆工程由 AI2 裁決及安排，Plan 仍須獨立 QA 核准才可實作；實作者不得驗收自己，調查與稽核依 §-2 規則 3、4、6 多角度獨立複驗。適用的既有裁示可直接接續。[自主裁決與具名 Gate](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7431817051)；AI2 對原授權內工程問題負閉環解阻責任、已答不重上拋（c7439063434）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=21 -->

<a id="claude-hist-u5-8"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/BACKLOG.md base=e66f7d94 lines=3270 -->

| #1309 | `25a88f0b` | No-Fake S4：舊 UI 假持股列／後備 2330／無來源示意數字＋校準腳本取消合成 fallback |

<!-- CLAUDE_HISTORY_SEGMENT:END lines=3270 -->

<a id="claude-hist-u5-9"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/BACKLOG.md base=e66f7d94 lines=3350 -->

| ↳ NV 沿用 | c7430378584；c7431168966 | notice class 改名理由未查到（PR 說明建議補一句）；UI2 接線後呈現與 `is_stale` 實際消費端未驗；#1324 的 ①② 輸入為合成資料（repo 無已提交官方 FMTQIK 快取）；review threads／branch protection 未查 | NV（維持） |

<!-- CLAUDE_HISTORY_SEGMENT:END lines=3350 -->

<a id="claude-hist-u5-10"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/PROJECT_STATE.md base=e66f7d94 lines=1616 -->

- **Preview 被動更新**：僅限客戶已授權之 PR（#1279 Cloud Gate A＝7148847917；#1273／#1280＝7151544405）；不授權主動 deploy／Reboot／production 切換；**Streamlit Cloud 實際追蹤分支／是否被動更新／runtime 畫面＝NOT VERIFIED**（branch protection API 403；手機實機未測）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=1616 -->

<a id="claude-hist-u5-11"></a>
<!-- CLAUDE_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=e66f7d94 lines=1757-1758 -->

- **現況（FACT；`gh api`／`git` 實查，撰寫時 2026-12-05）**：`origin/main`＝`0923d45b7a9d0e8283f2b9432698b5227e2eac28`（#1317）。2026-11-25 之後已合併 PR＝#1274、#1282～#1317（#1284／#1307／#1309／#1311／#1313／#1315 不在其中，其中 #1307／#1309／#1311／#1313／#1315 為 open Draft）；逐筆 merge SHA 見 BACKLOG 補登表 A。**main 會前進；0923d45b 以後一律以 GitHub 為準。**
- **撰寫時仍 open（皆 Draft、皆未合併）**：#1237（NAS 安全補丁；HOLD merge／部署）、#1307、#1309、#1311、#1313、#1315、#1318、#1319（head 與用途見 BACKLOG 補登表 B；head 為時點快照）。

<!-- CLAUDE_HISTORY_SEGMENT:END lines=1757-1758 -->
