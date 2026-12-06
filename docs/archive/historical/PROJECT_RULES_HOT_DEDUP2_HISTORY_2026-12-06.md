# PROJECT_RULES 熱讀區去重第二批歷史分冊（歷史分冊；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`PROJECT_RULES.md`（main `01dc5424`）§4 請示前查證、§11 預判性觸發、§22、§33 本文逐字搬入；STK-GOV-HOT-DEDUP-2（AI2 派工；依 #1199 c7457673285 (B) 表 #2 換窗／換對話、#3 查重先於索取）。
> **定位**：歷史證據。現行唯一本文：換窗觸發＝`PROJECT_RULES.md` 第 36.11 節、換窗機制＝第 32 節、查重先於索取＝第 36.14 節。本分冊內的「現行」「並存」「本守衛」等字樣皆為搬移前原文。
> **逐字核對**：每段 BEGIN／END 註解之間＝搬移前對應段（`git show 01dc5424:PROJECT_RULES.md`）；段內不改一字，每段附 sha256。

## 索引（錨點）

- [`h2-s4-preask`](#h2-s4-preask)：§4｜請示前查證（Pre-Ask Check；DEC-187 逐字引文、性質、不放寬、撰寫組澄清 1–4）
- [`h2-s11-dec079`](#h2-s11-dec079)：§11｜預判性觸發（Quota／Context Loss Safe Checkpoint；DEC-079）
- [`h2-s22-body`](#h2-s22-body)：§22｜Proactive Conversation Handoff 段落本文
- [`h2-s33-body`](#h2-s33-body)：§33｜預防性交接制度（DEC-177）段落本文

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
