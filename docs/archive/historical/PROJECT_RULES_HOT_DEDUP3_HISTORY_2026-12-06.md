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
