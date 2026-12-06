# PROJECT_RULES 熱讀區去重第三批歷史分冊（歷史分冊；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`PROJECT_RULES.md`（main `31ed7ab7`）§9.0、§16.2、§31.2 自主 merge 條、§40·§2.1 融資餘額句，及 `docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md` §2／§3 本文，逐字搬入；STK-GOV-HOT-DEDUP-3（AI2 派工；依 #1199 c7457673285 (B) 表 #1 Merge Gate、#4 Model／Effort、#6 派工與 c7459421600）。
> **定位**：歷史證據。現行唯一本文：Merge Gate＝第 10 節第一條；Model／Effort 停手＝第 18 節；Effort 分級＝9.1；測試範圍＝第 17 節。本分冊內的「現行」「唯一」等字樣皆為搬移前原文。
> **逐字核對**：每段 BEGIN／END 註解之間＝搬移前對應段（`git show 31ed7ab7:<src>`）；段內不改一字，每段附 sha256。

## 索引（錨點）

- [`h3-s31-2-merge`](#h3-s31-2-merge)：§31.2｜自主 merge 條件（DEC-147）
- [`h3-s9-0-gate`](#h3-s9-0-gate)：§9.0｜強制 Model／Effort Gate 本文（DEC-073 六步、現行註、高於所需、正式例外）
- [`h3-s16-2-escalation`](#h3-s16-2-escalation)：§16.2｜中途風險升高亦同＋正式例外（客戶第 13 節）
- [`h3-s40-margin`](#h3-s40-margin)：§40·§2.1｜TW 融資餘額舊優先序句
- [`h3-policy-s2`](#h3-policy-s2)：MODEL_EFFORT_POLICY §2｜雙向切換：任何變更都必須停手等待（含固定格式）
- [`h3-policy-s3`](#h3-policy-s3)：MODEL_EFFORT_POLICY §3｜只在完整階段邊界重評
- [`h3-gap-L239`](#h3-gap-L239)：第 10 節｜第 239 行就地改寫前原文（補件）
- [`h3-gap-L243`](#h3-gap-L243)：第 10 節｜第 243 行就地改寫前原文（補件）
- [`h3-gap-L416`](#h3-gap-L416)：18.1 核心規則｜第 416 行就地改寫前原文（補件）
- [`h3-gap-L425`](#h3-gap-L425)：18.2 安全停點與禁止頻繁切換｜第 425 行就地改寫前原文（補件）
- [`h3-gap-L439`](#h3-gap-L439)：18.3 固定回報格式｜第 439 行就地改寫前原文（補件）
- [`h3-gap-L978`](#h3-gap-L978)：36.6 五線動態平行｜第 978 行就地改寫前原文（補件）
- [`h3-gap-L1120`](#h3-gap-L1120)：37.9 永久 Token 節流與防無效循環規則｜第 1120 行就地改寫前原文（補件）

<a id="h3-s31-2-merge"></a>
## §31.2｜自主 merge 條件（DEC-147）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=849-849 sha256=740fcb4d9e1a324a078a535e11ce9d3c928837d2e79795ed7b033ef53fcf6401 -->
- **自主 merge**＝第 10 節三項（獨立稽核無必修、CI 綠、範圍相符）＋**本決策新增（收緊）**：最新 head 原生 CI 綠含 `ui2-browser-gate`、mergeable、無未解 thread、前後查 main SHA、以 GitHub merged 狀態為證據、squash；禁 force push／admin bypass／繞過 branch protection；施工與獨立 QA 必須分離。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-s9-0-gate"></a>
## §9.0｜強制 Model／Effort Gate 本文（DEC-073 六步、現行註、高於所需、正式例外）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=181-191 sha256=e2d5b0c28b7d200ae36b91926a17deb00fa97f884661a603ed2a4408abc14478 -->
- 每個「下一完整工作階段／Batch」開始前的判斷義務（所需模型／能力等級、Minimum Sufficient Effort）、判斷時點（階段邊界）、不得中斷切換的時機與安全停點：見第 18.1、18.2 節。
- **不足時強制停手**（客戶原文六步，逐字）：若「目前模型／Effort」低於下一工作所需：
  1. 立即停手。
  2. 不得硬做。
  3. 不得自行假設模型或 Effort 已切換。
  4. 不得自行降低問題複雜度以繞過 Gate。
  5. 必須向客戶回報：建議模型／能力等級；建議 Effort；為什麼目前設定不足；切換後準備執行的工作。
  6. 等客戶確認已切換後才能繼續。
  - **現行註（c7439171240，2026-12-05；上方原文未改）**：本項屬「必須由客戶本人在該會話平台操作」（切換 Model／Effort），由該會話直接提出，屬 c7439171240 的「平台強制指定會話」；其餘需客戶裁示事項經 GPT 一次提出（先查已答）。
- **高於所需時（歷史引文；方向已由第 18 節／DEC-084 取代）**：客戶原文「反過來，如果現有能力高於工作所需，不需要為了形式要求客戶降級；遵守 Minimum Sufficient Effort 即可。」（DEC-073）—— **現行**：建議配置與目前不同，無論升級或降級，一律停手（第 18.1、18.4 節）。
- **正式例外**：本 Gate 是第 3 節 Silent Autonomous Cruise 的正式例外（客戶原文「即使其他工作應靜默自主執行，遇到 Model / Effort 不足仍必須停下通知客戶。」）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-s16-2-escalation"></a>
## §16.2｜中途風險升高亦同＋正式例外（客戶第 13 節）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=355-356 sha256=7e65af631f9753aa7d71496ba25f9ad982b63fe7df09fc4dc8a2917a96d51084 -->
- **中途風險升高亦同**（客戶原文「中途風險升高亦同。」）：工作進行中發現風險／複雜度升高到超出目前模型或 Effort 時，同樣適用 9.0 停手規則 —— 先到最近安全停點（第 6 節）再停手回報，⛔ 不得以「已經開始了」為由用不足能力繼續推進。
- 客戶原文：「這是 Silent Autonomous Cruise 的正式例外。」（與 9.0 同向）
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-s40-margin"></a>
## §40·§2.1｜TW 融資餘額舊優先序句

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=1809-1809 sha256=c1a363e9ea1be815c6e46e0c27ea8bfdfdfa33a4f6772ff2273db990f3155e8c -->
- **TW 融資餘額**：TWSE 主 → HiStock → Wearn（evidence: `data_registry.py`）
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-policy-s2"></a>
## MODEL_EFFORT_POLICY §2｜雙向切換：任何變更都必須停手等待（含固定格式）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=31ed7ab7 lines=173-208 sha256=b1138ef6c30b44eeb8104f8c02fa73adf5a5908f52bb1689ed8c4f9d60b10fa9 -->
在每個完整工作階段邊界做一次 Model／Effort Check：

- **目前模型＝建議模型，且目前投入程度＝建議投入程度** → 維持 Silent Autonomous Cruise，直接繼續，不回報 Check 結果。
- **任一項不同** → 到最近安全停點後**立即停手**，不得開始下一完整階段。

此規則不分方向，全部適用：

- Haiku → Sonnet／Opus／Fable：停手。
- Opus／Fable → Sonnet／Haiku：停手。
- 低 → 中／高／超高／最高：停手。
- 高／超高／最高 → 中／低：停手。
- 模型不變、只改投入程度：停手。
- 投入程度不變、只改模型：停手。
- 模型與投入程度同時改：停手。

停手後：

1. 告知客戶「下一階段、目前模型、建議模型、目前投入程度、建議投入程度、原因」。
2. **不得自行假設客戶已切換。**
3. **不得繼續下一完整階段。**
4. 等客戶手動修改設定。
5. 客戶明確回覆「改好了」後才可繼續。
6. 若客戶只改了其中一項，而另一項仍與建議不同，維持停手。

固定格式：

```text
⏸️ 建議切換模型／投入程度，已停手
下一階段：___
目前模型：___
建議模型：___
目前投入程度：___
建議投入程度：___
原因：___
請修改完成後回覆「改好了」。
```
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-policy-s3"></a>
## MODEL_EFFORT_POLICY §3｜只在完整階段邊界重評

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=31ed7ab7 lines=212-229 sha256=afc8f7fc7040b466018115f569a82a6c637ce555e96a5a7f1661247ff085e3bc -->
至少在以下時點重評：

1. 新 Batch／下一完整工作階段開始前。
2. 客戶完成 Decision Gate 裁示、正式施工前。
3. 一個高風險子批完成，準備進入不同性質的下一階段時。
4. 工作風險／複雜度實質改變，且已到 Safe Checkpoint 時。
5. 實作／驗證完成，準備轉為單純文件／收尾工作時。

以下**不是**新的完整階段，不應因此頻繁切換：

- 等 CI／workflow。
- 等 QA／audit。
- commit／push。
- PR 開啟。
- 同一不可分割原子工作內的小步驟。
- 同一修復流程中的短暫狀態。

不得為了省一點模型額度，把一個完整 Batch 人為切成大量小段，導致反覆重讀 context、增加 token 消耗。**節省原則是降低不必要的模型／投入程度，不是增加切換次數。**
<!-- ARCHIVE_VERBATIM:END -->

<!-- 補件（STK-PHASE1-VERBATIM-GAP-G；AI2 依 D1 M1 c7466870221）：下列各段為該批 PR 就地改寫之單行原文，逐字取自 base commit，原未入冊。 -->

<a id="h3-gap-L239"></a>
## 第 10 節｜第 239 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=239-239 sha256=a79db0ddd705707a707f23454013912f04a4cbf73dbdbe3816741106a71988e0 -->
- merge PR 屬常設授權（DEC-004）；前置條件不得省：獨立稽核無必修、CI 綠、改動範圍與派工相符。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L243"></a>
## 第 10 節｜第 243 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=243-243 sha256=29d5c749aa4ff5b5ff5f0af65cdb6d5ba0a61995028ec700c6cf6cf685dcc148 -->
- **PR 規範與 merge 後同步（原 PROCESS §4 PR 規範）**：請直接 merge PR；merge 依現行 Merge Gate（本檔第 10 節、第 31.2 節；merge 常設授權僅涵蓋 merge 本身，界線見本檔第 38 節），具名 Gate 不降（c7431817051）；merge 後現況同步依五檔 SSOT（HANDOFF／BACKLOG／DECISIONS／PROJECT_STATE），並同步 `ARCHITECTURE.md`、`SPEC.md`。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L416"></a>
## 18.1 核心規則｜第 416 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=416-416 sha256=c100d510580c0d14c24294385df6bc27b0f4b6fd795d1ee08069d31e1747d446 -->
- **不一致（無論升級或降級）** → **必須停手**，通知客戶建議切到哪個模型／Effort，然後**等待客戶手動修改並回覆「改好了」後才能繼續下一階段**。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L425"></a>
## 18.2 安全停點與禁止頻繁切換｜第 425 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=425-425 sha256=292b8565340d670a0cb27c7f825eb57f97ae46d4c7efbaa44568c4b3464df90b -->
- 一旦完整子批／原子工作單元完成、風險性質改變、或進入下一完整階段，就重新做雙向 Check。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L439"></a>
## 18.3 固定回報格式｜第 439 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=439-439 sha256=d2023956cd3292e7362b864e3f4ce9d5cacaf553cfde9c622a0f4b9f06423235 -->
- 通知後**不得自行假設已切換**、不得繼續下一階段、不得把問題縮小來繞過 Gate。
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L978"></a>
## 36.6 五線動態平行｜第 978 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=978-978 sha256=43f5457860ed436456e58da88efe34770c2861e69397c5cbbba874645c6ef9b0 -->
- **五線動態平行**（c7439336751）：最多五條獨立產品實作線，不是固定五個部門、不強制填滿；等 CI／QA／PR／授權／部署只代表**該線**等待，其他無依賴合法 READY 在容量允許時補位；每個寫入範圍唯一 Writer。唯讀研究／CI 監看／非作者 QA 不占線；寫入型工作一律納入 AI2 容量管理，不得偽裝成唯讀。（寫入隔離與序列化細則見本檔第 37 節；本檔第 3 節「一批最多 3 個緊密相關項目」是批次項目數，不是實作線數。）
<!-- ARCHIVE_VERBATIM:END -->

<a id="h3-gap-L1120"></a>
## 37.9 永久 Token 節流與防無效循環規則｜第 1120 行就地改寫前原文（補件）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=31ed7ab7 lines=1120-1120 sha256=f15e196c68804b01805938028ef615457db311acedac96868cec2666cd452666 -->
對照（編修指標，非客戶原文）：上列第 2 條「同 `PROCESS.md` §5」＝本節 37.8；第 4 條「§-2 規則 1／2／5」＝本節 37.2；第 12 條「§1」＝本檔第 40 節 §1（Fail Loud）；第 5 條與本檔第 9.1、17 節（Minimum Sufficient Effort）同向，**不降低**第 9.0 節 Model／Effort Gate（DEC-073）；第 7 條與第 17 節同向。
<!-- ARCHIVE_VERBATIM:END -->
