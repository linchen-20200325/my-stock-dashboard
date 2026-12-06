# PROJECT_RULES 熱讀區去重第二批歷史分冊（歷史分冊；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`PROJECT_RULES.md`（main `01dc5424`）§4 請示前查證、§11 預判性觸發、§22、§33 本文逐字搬入；STK-GOV-HOT-DEDUP-2（AI2 派工；依 #1199 c7457673285 (B) 表 #2 換窗／換對話、#3 查重先於索取）。
> **定位**：歷史證據。現行唯一本文：換窗觸發＝`PROJECT_RULES.md` 第 36.11 節、換窗機制＝第 32 節、查重先於索取＝第 36.14 節。本分冊內的「現行」「並存」「本守衛」等字樣皆為搬移前原文。
> **逐字核對**：每段 BEGIN／END 註解之間＝搬移前對應段（`git show 01dc5424:PROJECT_RULES.md`）；段內不改一字，每段附 sha256。

## 索引（錨點）

- [`h2-s4-preask`](#h2-s4-preask)：§4｜請示前查證（Pre-Ask Check；DEC-187 逐字引文、性質、不放寬、撰寫組澄清 1–4）
- [`h2-s11-dec079`](#h2-s11-dec079)：§11｜預判性觸發（Quota／Context Loss Safe Checkpoint；DEC-079）
- [`h2-s22-body`](#h2-s22-body)：§22｜Proactive Conversation Handoff 段落本文
- [`h2-s33-body`](#h2-s33-body)：§33｜預防性交接制度（DEC-177）段落本文
- [`h2-gap-L91`](#h2-gap-L91)：第 3 節｜第 91 行就地改寫前原文（補件）
- [`h2-gap-L597`](#h2-gap-L597)：20.7 中斷後不得因失憶重做｜第 597 行就地改寫前原文（補件）
- [`h2-gap-L1034`](#h2-gap-L1034)：36.14 記憶分工、checkpoint 與查重先於索取｜第 1034 行就地改寫前原文（補件）
- [`h2-gap-L1080`](#h2-gap-L1080)：37.4 三步法與逐條分流｜第 1080 行就地改寫前原文（補件）
- [`h2-gap-L1232`](#h2-gap-L1232)：38.2 v3 現行版本與請示封閉列舉｜第 1232 行就地改寫前原文（補件）
- [`h2-gap-L1235`](#h2-gap-L1235)：38.2 v3 現行版本與請示封閉列舉｜第 1235 行就地改寫前原文（補件）

<a id="h2-s4-preask"></a>
## §4｜請示前查證（Pre-Ask Check；DEC-187 逐字引文、性質、不放寬、撰寫組澄清 1–4）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=124-134 sha256=f53855d0008b0fe5d33db41b99f053ce90d9257acb74f04929825f3297715e7c -->
**請示前查證（Pre-Ask Check；客戶轉交之 2026-11-14 派工提示語，DEC-187；強化 DEC-009 末句、DEC-013、DEC-014 的「不重問」，與之並存、不取代）**：

- **客戶轉交提示語中的原則（逐字引自 DEC-187 fence；提示語部分可能由 ChatGPT 擬稿，經客戶轉交／採用；親撰與否 NOT VERIFIED；經派工訊息轉錄，逐字一致性 NOT VERIFIED）**：「再次向客戶請示前，先搜尋既有 DEC、BACKLOG、Issue／PR 與最新 Gate；若已有相同條件下的有效裁示，直接遵循並引用 DEC，不得重複詢問。只有新條件使原裁示不適用、出現真正衝突或正式 Gate 缺失，才能再次請示。」「這是執行規則補強，不允許自行放寬高風險 Gate。」
- **性質與效力來源**：本守衛是「限縮 AI 重複請示的行為規則」，不放寬任何 Gate，因此生效（限縮類）；其約束力來源以 DEC-187 為準（授權效力僅限該提示語實際載明的範圍），不得外推為客戶逐句核准。
- **不允許自行放寬高風險 Gate**：本段只決定「已被裁示的事能不能再問」，不鬆動任何 Stop／Decision Gate。
- **撰寫組澄清（非客戶逐字；待客戶確認範圍；只縮小適用、不放寬任何 Gate）**：
  1. **不新增請示情境**：本段只限制「已落在本節表與第 38 節 38.2（原 §-1.5.D）§03-2 範圍內」的事項能否**重複**詢問；第 38 節 38.2 的封閉列舉不變，也不得被讀成第三種請示情境。
  2. **「有效裁示」不含**：AI 推薦、研究候選、PROPOSED、已 SUPERSEDED 的條目、授權範圍僅限規則保存的條目。經轉錄的 DEC 只依其**自身授權範圍**適用，不得外推（例：DEC-184 的方案 C〔指稽核文件 `docs/vnext/PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md` §5 的方案 C，見 DEC-184〕僅為研究方向，不是施工授權）。
  3. **下列 Gate 不因本段放寬**：DG-LIC、DG-PIT、DG-COV、DG-SCOPE、I1144-WIRING-GATE、DEC-147 第 6 點。
  4. **事實更新不等於 Gate 解除**：CI 綠、QA 通過、head 或 base 變更等事實更新，**不等於** Gate 解除；head 變更使舊 QA／CI 不沿用，視為新條件。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-s11-dec079"></a>
## §11｜預判性觸發（Quota／Context Loss Safe Checkpoint；DEC-079）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=263-270 sha256=a092c2b01cd32350d4af57c4db38643c9b51c40d72aae509221581d2d03dd11b -->
- **預判性觸發（Quota／Context Loss Safe Checkpoint）**（2026-10-24 新增，客戶正式裁示，DEC-079；本條為追加，不取代上列各條）：
  - **觸發條件**：AI 判斷剩餘額度、context、session 壽命或對話容量**可能不足以安全完成「下一個完整工作階段」**時即觸發；⛔ 不得等到額度歸零、context 被截斷或 session 強制結束才處理交接。
  - **動作**：先到最近的 Safe Checkpoint（第 6 節），執行第 15 節 Handoff Save Check 與 Context Loss Check（引用，不複製清單），把已形成的重要資訊落盤到 GitHub。與第 15 節現有清單的**差額**只有：(1) 範圍擴及「已形成但尚未落盤」的新客戶裁示、已確認研究結論、新發現、風險（新發現依第 12 節）；(2) 同步記錄 main SHA、Open PR、CI 狀態、working tree／未提交內容／worktree／stash、current active work、blocker、下一個唯一 safe point（第 6 節與 HANDOFF 已有欄位，未提交內容無法落盤時須在 HANDOFF 明記其位置與風險）。下一階段建議模型／Effort 已在第 15 節 F 項與第 6 點，不另寫。
  - **順序**：GitHub 紀錄完成**之後**才換對話／換額度。
  - **導引不是事實來源**：聊天摘要、AI 記憶、handoff prompt 只能作導引，不得成為唯一事實來源（與第 15 節第 3 點優先序同向）。
  - **目標**：即使原對話突然不可用，新 AI 只靠 GitHub 即可重建正確狀態並繼續。
  - ⚠️ 「預判」為 AI 自判，無法客觀查證；邊界不清時取嚴（寧可提早落盤）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-s22-body"></a>
## §22｜Proactive Conversation Handoff 段落本文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=653-653 sha256=eef6143f6d8d51528a2048f293d1141be14923ffa340265d2118bd74f64c12dc -->
換窗**觸發條件**唯一落點＝第 36.11 節（c7439095791、c7439171240）；換窗**機制**（Save Gate、先落盤再宣告可換對話、可直接複製的新對話提示語）見第 32 節；客戶逐字原文（含固定首句「🟡 需要你回覆：建議換新對話。」、「接手提示語只做入口」）見 `docs/DECISIONS.md` DEC-088。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-s33-body"></a>
## §33｜預防性交接制度（DEC-177）段落本文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=892-892 sha256=0d4195d2bdd4798a062d003aee7af2bdc8836c53b679f46451c262c8f0244a0e -->
- 換窗觸發唯一落點＝第 36.11 節（c7439095791：僅上下文失效、反覆誤用已核規則或工具會話不可恢復才換窗，其餘原地接續）；交接機制＝第 32 節（每批結束檢查交接風險：第 1 點；先落盤→驗證→才結束舊對話→再產生提示語、順序不得調換：第 5、6 點；不承諾可量測 Token：本節前言與第 1 點）；進度回報最小化與不得無聲停手＝第 3 節第 1～2 點、第 21 節、第 36.12 節；每批最多三項為批次項目數、不是實作線數（第 3 節；實作線上限見第 36.6 節五線），未授權的新工作不得自行啟動＝第 39.1 節。DEC-177 原文見 `docs/DECISIONS.md`。
<!-- ARCHIVE_VERBATIM:END -->

<!-- 補件（STK-PHASE1-VERBATIM-GAP-G；AI2 依 D1 M1 c7466870221）：下列各段為該批 PR 就地改寫之單行原文，逐字取自 base commit，原未入冊。 -->

<a id="h2-gap-L91"></a>
## 第 3 節｜第 91 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=91-91 sha256=e7214e9941d3397b3a84e9d9836ea411081112f819dd41c9740a8aacf58a1876 -->
2. **只有下列情況可主動出聲**：(a) 🔴 真正需要客戶裁示——超出既有授權且不可替代者，經 GPT 一次提出、先查已答（第 4 節「請示前查證」；已有正式 DEC 不重問，DEC-013／187）、一次只提最小必要問題；(b) 🟡 Model／Effort 必須切換且尚未通知（第 9.0 節、第 18 節；DEC-073／084）；(c) 🟡 需客戶本人操作；(d) 🟡 換窗條件成立且需客戶本人開新對話（第 36.11 節為唯一落點）。**保留項**（不是新增出聲理由）：依法或平台必須通知／確認者，與緊急安全／權利／資料風險（按原 Gate 立即停受影響線；由 GPT 或平台強制指定會話一次提出）。階段／批次完成、CI／QA／PR 狀態、例行阻塞一律不出聲；真實錯誤或 GitHub 狀態衝突若需客戶裁示或本人操作，落入 (a)／(c)，否則內部處理。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-gap-L597"></a>
## 20.7 中斷後不得因失憶重做｜第 597 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=597-597 sha256=03ceee951e82d6ee63123c5a8e1917035c218e55babb50af3175870596d412f6 -->
「重問已有正式 DEC 的問題」的細則（DEC-187）見第 4 節「請示前查證（Pre-Ask Check）」；有效裁示的範圍與不放寬高風險 Gate 以該小節為準。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-gap-L1034"></a>
## 36.14 記憶分工、checkpoint 與查重先於索取｜第 1034 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=1034-1034 sha256=677e225c62272cb695f1c5f8bdf299b0e656230ea8a1aee52056cf69c25b7387 -->
- **查重先於索取**（客戶 2026-12-06 核准，c7440766371、c7447869344）：詢問、派工、重驗或要求本人操作前，依問題 ID／別名、原決策／版本、既有設定／授權／交接／驗收定點查證；已答不重問、已設定不重設、已提供不重索、已驗收不無差額重驗、已完成不重派；歷史證據找不到＝AI 查證待辦／NV，不直接列為客戶待辦；優先重用既有設定、取數引擎與合法授權；歷史核准不擴至新範圍或新版本；不讀存 Secrets／個資、不代本人授權、不繞平台拒絕；既有紀錄的適用範圍、時效、撤回及版本必核；僅在實質變更、原證據不足且合法替代均不可行、已到不可替代本人操作之原 Gate 時，才一次提出精確最小差額（詳 DEC-234、c7440766371）。（本檔第 4 節「請示前查證」保留 DEC-187 逐字引文與不放寬高風險 Gate；本檔第 37 節 Token 節流第 3 條「派工前先查既有成果」與本條同族：本條偏詢問客戶／索取，第 37 節偏派工。）
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-gap-L1080"></a>
## 37.4 三步法與逐條分流｜第 1080 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=1080-1080 sha256=5326abb01d438fab0f7f215e20b8bb78d84e911d3ce85fd634acc95c29a43926 -->
- **逐條分流**：AI2 先按問題 ID／別名、有效答覆及精確版本查證。原契約內可逆工程由 AI2 裁決及安排，Plan 仍須獨立 QA 核准才可實作；實作者不得驗收自己，調查與稽核依 37.3 規則 3、4、6 多角度獨立複驗。適用的既有裁示可直接接續。[自主裁決與具名 Gate](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7431817051)；AI2 對原授權內工程問題負閉環解阻責任、已答不重上拋（c7439063434；查重規則見本檔第 36 節「記憶分工」）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-gap-L1232"></a>
## 38.2 v3 現行版本與請示封閉列舉｜第 1232 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=1232-1232 sha256=ba5e1cce25b5a88be7e333495968b0d8ab2500d42cba79f64137fe1c1f421227 -->
- **與第 4 節表的關係。** 第 4 節「必須停下問客戶」表與上列兩類屬不同層次，不作子集改寫，也不改變兩者任一方的語意；第 4 節「請示前查證（Pre-Ask Check）」的撰寫組澄清已寫明此封閉列舉不變，且該段不新增請示情境。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h2-gap-L1235"></a>
## 38.2 v3 現行版本與請示封閉列舉｜第 1235 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=01dc5424 lines=1235-1235 sha256=07a1d06adff40c526c47a8536df6bfbc024818fcf13a984831b3dc252bbf0c76 -->
- **「客戶」的現行窗口。** v3 中「客戶審查／請示客戶」的請示，現行依第 36 節窗口條款（GPT＝客戶唯一窗口；上拋途徑 AI2→GPT→客戶，先查已答、一次只提最小必要問題）與第 3 節「出聲例外」提出，不改請示範圍。
<!-- ARCHIVE_VERBATIM:END -->
