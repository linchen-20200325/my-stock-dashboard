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

## 2026-12-07 追加：STK-RULE-REPLACE-1207 取代前原文（客戶核准 c7469103078；GPT c7469004640；AI2 派工）

> 下列為 `PROJECT_RULES.md`（main `23231087`）被取代之整行逐字（⛔ 非現行規則）；現行本文見該檔對應節。

## 9.2 Effort 主動提醒｜首段「一律停手」句｜第 197 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=197-197 sha256=e1010f22667fa6d6bdb0d163f77ea8961804659da0fa3ccc2cf341855059c18e -->
- 現行規則本文＝**第 18 節**（DEC-084；DEC-061 強制 Effort Check 三題＝第 18.1 節三項判斷）：建議配置與目前不同（含高於所需）一律停手，回報格式見第 18.3 節。下列客戶追加原文與範例僅作歷史引文，方向以第 18 節為準。
<!-- ARCHIVE_VERBATIM:END -->

## 18.1 核心規則｜「不一致（無論升級或降級）」句｜第 405 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=405-405 sha256=5c64942d71c94c1980a629df27ae3cb50ede128a1aede835633f699ae897339b -->
- **不一致（無論升級或降級）** → **必須停手**，通知客戶建議切到哪個模型／Effort，然後**等待客戶手動修改並回覆「改好了」後才能繼續下一階段**。不足時另依 DEC-073：不得硬做、不得自行假設已切換、不得降低問題複雜度繞過 Gate；**工作進行中發現風險／複雜度升高到超出目前設定亦同**——先到最近安全停點（第 6 節）停手回報，⛔ 不得以「已經開始了」為由用不足能力繼續推進（原句見 分冊（HOT-DEDUP-3） 錨點 `h3-s9-0-gate`、`h3-s16-2-escalation`）。
<!-- ARCHIVE_VERBATIM:END -->

## 18.1 核心規則｜雙向涵蓋句｜第 406 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=406-406 sha256=7ba3b831c9b0da483d6e597dd999b0fe2ce3e5dec594ce3e425cf3d5278fd157 -->
- 這個雙向停手規則涵蓋：Low → Medium／High、Medium → High、High → Medium／Low、Medium → Low，以及需要切換模型／模式的情況。
<!-- ARCHIVE_VERBATIM:END -->

## 18.1 核心規則｜「目的」句｜第 407 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=407-407 sha256=c9a8823a9fc3cb88332f1d94440a9c73a3d7c7c67a668f0c4ee722880f9448a4 -->
- 目的：落實 Minimum Sufficient Effort，避免不必要的 High／較高能力模型 token／額度消耗；不得因「目前設定也做得動」而繼續用明顯高於下一階段所需的設定。
<!-- ARCHIVE_VERBATIM:END -->

## 18.4 與既有規則的關係｜「恢復並加嚴」句｜第 435 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=435-435 sha256=c2767b4ee91e96a42b380083e2af895302a6914cd65b98d3ad5e8510ce34d93c -->
- **恢復並加嚴 DEC-059／DEC-061 的雙向提醒方向**：不只是「提醒可以降」，而是**升級／降級都必須在安全停點停手，等客戶完成切換後再繼續**。
<!-- ARCHIVE_VERBATIM:END -->

## 36.6 五線動態平行｜AI2 重算句｜第 967 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=967-967 sha256=5abad21f4147c0a480854dd3a11a4a665e38f58a5373c6b390514c38e439fff8 -->
- **五線動態平行**（c7439336751）：最多五條獨立產品實作線，不是固定五個部門、不強制填滿；等 CI／QA／PR／授權／部署只代表**該線**等待，其他無依賴合法 READY 在容量允許時補位；每個寫入範圍唯一 Writer。唯讀研究／CI 監看／非作者 QA 不占線；寫入型工作一律納入 AI2 容量管理，不得偽裝成唯讀。**階段與重算線**（客戶 2026-12-06 14:53Z 原文逐字轉錄於 c7459879860；清理優先序＝c7459079324；GPT c7458978713；AI2 重算 c7459421600）：階段順序＝階段 1 完成治理、規範、分類、去重、歷史保全及正式驗收 → 階段 2 驗收成立後自主恢復新版產品五線平行施工 → 階段 3 完成 UI、OneBrain、真實資料、資料健康度及金融契約驗收 → 階段 4 正式產品交付及上線驗收 → 階段 5 產品交付完成後，才處理非必要舊 PR、分支、Actions、快取及歷史儲存空間清理（優先序裁示，非刪除授權；屆時先查依賴、權利、證據與原具名刪除授權，未核不刪）。**不得提前執行第五階段，也不得在前一階段正式驗收完成後等待客戶再次啟動。**客戶 c7459879860 逐字：「已完成任務立即釋放容量，驗收失敗退回原責任人，阻塞解除即恢復原任務。」AI2 於工作完成、阻塞、退回、CI 結束或切換階段時，依治理優先、單 writer 與原 Gate 重算 READY／ACTIVE／WAIT／HOLD／唯讀支援；某線無法補位時須寫**原因＋owner＋恢復條件**；**不得為填滿五線而新增工作**、不提前解禁產品、不重派；局部 CI／平台 HOLD 不阻無依賴的合法工作。（寫入隔離與序列化細則見本檔第 37 節；本檔第 3 節「一批最多 3 個緊密相關項目」是批次項目數，不是實作線數。）
<!-- ARCHIVE_VERBATIM:END -->

## 36.7 資源參考｜80／15／5 句｜第 971 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=971-971 sha256=8c7f94c289411e611f55b7a316997aca70a28f4713618f6c40a1f1c86b878613 -->
- **資源參考（非強制配額，c7439346657、c7439336751）**：團隊 **80% 產品交付／15% 必要解阻整合驗收／5% 一般管理與歷史整理**；95％＝產品＋必要工作合計；普通清理最多約 5%，可為 0%；Work **70／25／5** 只在客戶另行指派的額外專項內有效。安全、權利、資料正確性、正式驗收不得省略。
<!-- ARCHIVE_VERBATIM:END -->

## 36.7 資源參考｜「現行派工優先序（暫時）」條（已由 c7467912202 階段 1 PASS 解除；整條刪除，不留雙重優先序）｜第 972 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=972-972 sha256=e197b360d96d2fbf76ac5ad6ba6ff587ff6f87b8028721381911f0ff9215ff02 -->
- **現行派工優先序（暫時；與上條永久產品目標分開，不改產品藍圖）**：客戶 2026-12-06 優先序裁示 c7451812043（客戶原話「那先處理這問題，產品晚點做」，GPT 轉記）＝新功能派工暫緩、深度去重與解阻優先；在途產品任務由原 writer 安全收口或保留可恢復 checkpoint，必要 CI、安全維護、資料完整性義務不取消；恢復產品優先的條件由 GPT 核對。c7452801739 第 4 點同向（不再硬套舊 80／15／5）。上條 80／15／5 與 36.8 產品交付優先仍為永久產品目標，不因本條失效。
<!-- ARCHIVE_VERBATIM:END -->

## 36.8 R6 正式產品目標讀法｜末句指標｜第 978 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=978-978 sha256=e0b2ff65c5ced9c30a366858bbc2d8a99c412f8550ea7be09bda8b183b6e2d2f -->
- **R6 正式產品目標讀法**（客戶核准 CURRENT_TARGET R6，c7454799931；DEC-236）：上兩條所稱「New UI2 五頁」現行目標為📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；股票保全 OneBrain 四 Lens（大盤、產業前瞻、持股健檢、反方風險）與市場／持股 Delta，各投資頁頁底單一頁級分析。R6 是產品目標、**不放行任何 Gate**；整理驗收達成後恢復產品優先的條件由 GPT 核對（現行暫時派工序見 36.7）。
<!-- ARCHIVE_VERBATIM:END -->

## 36.13 自主｜上拋句｜第 1001 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=1001-1001 sha256=d6c909729c3ec8581f318d2a6f65d5ac22c04241e387fee8da12ead11ff21e85 -->
- **自主**（c7431817051、c7439063434）：AI2 在原授權內閉環解阻，已答不重問等查重規則見 36.14「查重先於索取」；`GPT_NEEDED`／`CUSTOMER_NEEDED` 舊標籤只用於定位，局部 HOLD 不擋其他 READY；具名保留 Gate 不降，上拋途徑 AI2→GPT→客戶，先查已答。（具名保留 Gate 表見本檔第 4 節。）
<!-- ARCHIVE_VERBATIM:END -->

## 37.1 角色分工｜AI 總管列｜第 1025 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=1025-1025 sha256=5b9fabf222d884444e4792acd98ef26e84836c70a81d5621ca3726cd807908c6 -->
| **AI 總管**（主對話） | 拆任務、定規格、派工、**複驗回報**、對 user 負責；簡單任務直接施工 | 複雜任務的實作（派給執行 AI） |
<!-- ARCHIVE_VERBATIM:END -->


## 2026-12-07 追加（二）：STK-RULE-REPLACE-1207 D1 掃描定點（#1199 c7469299157）取代前原文

> 同上：整行逐字；PROJECT_RULES 行號＝main `23231087`，MODEL_EFFORT_POLICY 行號＝同 commit 該檔（⛔ 非現行）。

## §3 第 2 點 (b)（原第 1 點 (b)）｜PROJECT_RULES.md 第 91 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=91-91 sha256=f5c45f674ae1b4e269fa37efe1d61c76b5e1f356d9c699c672a27a09026c674f -->
2. **只有下列情況可主動出聲**：(a) 🔴 真正需要客戶裁示——超出既有授權且不可替代者，經 GPT 一次提出、先查已答（第 36.14 節「查重先於索取」；已有正式 DEC 不重問，DEC-013／187）、一次只提最小必要問題；(b) 🟡 Model／Effort 必須切換且尚未通知（第 9.0 節、第 18 節；DEC-073／084）；(c) 🟡 需客戶本人操作；(d) 🟡 換窗條件成立且需客戶本人開新對話（第 36.11 節為唯一落點）。**保留項**（不是新增出聲理由）：依法或平台必須通知／確認者，與緊急安全／權利／資料風險（按原 Gate 立即停受影響線；由 GPT 或平台強制指定會話一次提出）。階段／批次完成、CI／QA／PR 狀態、例行阻塞一律不出聲；真實錯誤或 GitHub 狀態衝突若需客戶裁示或本人操作，落入 (a)／(c)，否則內部處理。
<!-- ARCHIVE_VERBATIM:END -->

## 21.2 🟡 例句｜PROJECT_RULES.md 第 594 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=594-594 sha256=81cde85dca3d5ba83138b05a62c0df18f902302e009710121113883c89f08bb3 -->
- **🟡 需要你回覆**：後續因「需要客戶做一個明確動作」而停住時必用（例：Model／Effort 需切換、需檔案／憑證／實機結果、需完成外部操作、需回覆固定確認語）。必須同時告知三要素：① 為什麼停 ② 要做什麼 ③ 做完後精確回覆什麼。例：「🟡 需要你回覆 ／ 請切換為 Sonnet + Medium，完成後只要回覆『改好了』。」禁止只說「我先停在這裡」。
<!-- ARCHIVE_VERBATIM:END -->

## 21.3 禁止無提示停手｜Gate 句｜PROJECT_RULES.md 第 604 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=604-604 sha256=a5904ef909bbc357e0deb21e9c2f3b66e9f0a577b74da3da56851180b5dbb16f -->
- Model × Effort Gate 觸發後不標 🟡；
<!-- ARCHIVE_VERBATIM:END -->

## 37.5 並行與隔離｜五線句｜PROJECT_RULES.md 第 1064 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=1064-1064 sha256=e1ffd711eda12e3901cd3d39587eb30c80e4de588a9c3b0a02e7462484bd7022 -->
- **並行與隔離**：唯讀探索可拆分並共享 API Context Cache。AI2 依已授權工作池重算獨立 READY，最多五條獨立產品實作線（c7439336751，取代原三線數字，其餘條件不變；唯讀研究／CI 監看／非作者 QA 不占線，寫入型工作一律納入 AI2 容量管理；五線動態平行本文見本檔第 36 節），每個寫入範圍僅一名具名唯一 writer、依原授權寫入，隔離檔界，具名特例從其原件；同一條線／同一 PR 內寫入仍序列化、一次一檔，共用副作用逐步驗證。等待 CI、QA 或 merge 的依賴只約束該線。[平行施工原裁示](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7426940726)
<!-- ARCHIVE_VERBATIM:END -->

## 20 checkpoint 觸發點｜PROJECT_RULES.md 第 545 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=23231087 lines=545-545 sha256=fc2482cb8661aba9079fb38a2f975b8502b8fe079aa1a649c187cf5032bc2d8b -->
除第 15 節 Handoff Save Check／Context Loss Check 外，在 meaningful safe checkpoint 更新：實作小批完成、commit 完成、PR 建立、稽核／review 完成、PR 合併、Model／Effort 切換前、下一完整工作階段開始前、長工作即將跨 session／conversation。避免為極小操作製造文件 commit；優先跟著目前合法 feature／docs branch 一起保存。
<!-- ARCHIVE_VERBATIM:END -->

## 一句執行原則｜docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md 第 168 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=23231087 lines=168-168 sha256=476295a2ecfb83f974da36119b095470a5c2e628cf0009c8547fd1e6788aa7e4 -->
每批從 **Haiku + Low** 開始判斷；只有工作本身證明需要更高能力時才逐級升級；只要建議 Model 或 Effort 與目前不同，就停手讓客戶切換。
<!-- ARCHIVE_VERBATIM:END -->

## §2 標題｜docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md 第 171 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=23231087 lines=171-171 sha256=e76acf1f404f4949b2e4998e1b5cdfc13921fad0a7ae410c3715b93653994503 -->
## 2. 雙向切換：任何變更都必須停手等待
<!-- ARCHIVE_VERBATIM:END -->

## §4 部分取代 DEC-073｜docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md 第 182 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=23231087 lines=182-182 sha256=038a25c6aec3ea9f0bfcfb4d2aeabb43228426c1b40a1e7049c08162d96fe241 -->
- **部分取代 DEC-073** 中「目前能力高於所需時，可以不提醒降級並保持靜默直接工作」的方向：自 DEC-084 起，只要下一完整階段的建議模型或投入程度不同，無論升級或降級都必須停手等待客戶修改。
<!-- ARCHIVE_VERBATIM:END -->

## §4 加嚴 DEC-059／061｜docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md 第 183 行取代前原文

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=23231087 lines=183-183 sha256=8fdf32a3160bca7b28f4a397567ee7d9b47192f399d2425c17392eb3f4994b59 -->
- **加嚴 DEC-059／DEC-061**：由「雙向提醒」提升為「雙向停手＋等待客戶改好」。
<!-- ARCHIVE_VERBATIM:END -->


## 2026-12-07 C-WORK-REPL-1 首批取代｜PROJECT_RULES.md（base bbdb2b4e）檔頭三橫幅與 §41 V-FT-STORE-1 列取代前原文

### L3｜2026-11-06 客戶後續產品方向橫幅

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bbdb2b4e lines=3-3 sha256=784bf38a3db3592407623909e0445e59a9bddb91b113dd5a2d4348f40cc2c9d1 -->
> 📌 **2026-11-06 客戶後續產品方向（見 DEC-142 原 Draft #1030／收斂 PR #1045）**：New UI2 下版目標採 **📊市場／🎯標的／💼持股／👤我的／🗂資料五頁**、桌機與手機頂部五頁導覽（手機可橫滑）、頂部 Active Sheet、右上帳號、Dark-only；**不再以 §30 四頁、👤我的完整資料健康度、桌機左 rail 或手機 ☰ Drawer 的舊版型作下一輪施工指令**。本檔舊條文保留作歷史與現行程式安全回歸基線；**新 Layout、登入／Sheet、JS_V4 替換、路由及瀏覽器／a11y 守衛須另有經核准的 390/1440 視覺契約與安全 Gate 才可改碼**。保留 Data State、缺值、來源/PIT、Risk Cap、System Action 與 Digest/Evidence 安全契約；此註不授權任何新程式施工。
<!-- ARCHIVE_VERBATIM:END -->

### L10｜2026-11-08 Old UI First 橫幅

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bbdb2b4e lines=10-10 sha256=8c1c7dd31278be9622f87b4037203c9fed1d997a60bf2bc983a46a922771fddd -->
> 📌 **2026-11-08 客戶核准｜New UI2 五步驟規劃前置 Gate（Old UI First）**：每次**啟動新頁面或重大功能規劃**，先 ① 確認頁面目標與已核准規格 → ② 盤點舊 UI 的設計、功能及共用資料層（包含 API／公式／例外／備援／互動）→ ③ 比較保留／改善／捨棄及至少三種可行方案的正確性、風險、速度、Token → ④ 設計符合當前 New UI2 架構的方案 → ⑤ 授權後施工、非作者 QA、最新 head CI、Merge、驗收與 GitHub 紀錄。**已核准**的五頁、Dark-only、Mobile-first、頂部兩列導覽**不重審**；新布局、欄位／動線、資料契約或投資決策語意仍走既有客戶 Gate。舊 UI 為參考而非直接照搬；不得用舊資料可抓到推論今日有效或 PIT 合格。**完整執行流程及具體舊程式入口**見 `docs/governance/OLD_UI_FIRST_ADAPTATION_GATE_2026-11-08.md`（PR #1087，已合併於 main `5eb3ee9`，現行適用）。本索引不授權任何新來源、PIT、Risk Cap、公式、排名、OneBrain runtime 或 Layout 的實作變更。
<!-- ARCHIVE_VERBATIM:END -->

### L12｜2026-12-06 R6 更新橫幅

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bbdb2b4e lines=12-12 sha256=9aa726915dcdc1dee4926984039a1e442588e407600bf82e4d8a3f3db7c89928 -->
> 📌 **2026-12-06 R6 更新（客戶核准 CURRENT_TARGET R6，#1199 c7454799931；採用與取代鏈＝`docs/DECISIONS.md` DEC-236；舊文保留，不改）**：上方橫幅的「持股／資料」頁名、「手機可橫滑」「頂部兩列導覽」「Dark-only」及本段「Dark-only、頂部兩列導覽不重審」，其**產品目標**依 DEC-236 改讀為——五頁＝📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；桌機固定左導覽；手機上方五格（避免橫捲）；明亮主題預設、可選暗色；完整資料健康集中在「資料與設定」（四軸＝取得完整度／正確性／新鮮度／OneBrain 分析完整度，加法於既有兩軸）；各投資頁頁底單一頁級 OneBrain 分析、資料與設定頁無投資 AI。Mobile-first、五步驟 Old UI First、Data State／缺值／來源／PIT／Risk Cap／System Action／Digest 安全契約**不變**。**這是產品目標，不是施工授權**：現行程式仍為頂端兩列、Dark-only（`test_drawer_js_is_fully_retired`），實作須依原 amendment 程序與全部具名 Gate（DEC-236「不放行」清單；DEC-138(2) Light 對比停手條件）；「未定」項（頁名程式識別碼、明暗切換機制、五格版型、頁底字數上限、色票對比驗收口徑等）不得擅填。
<!-- ARCHIVE_VERBATIM:END -->

### L2263｜§41 待修表 V-FT-STORE-1 整列

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bbdb2b4e lines=2263-2263 sha256=5d3a70dee90cbd1300835b0fca218237bf52b6fcd10f7d472783fa48986ba4f2 -->
| ~~**V-FT-STORE-1**~~ **已結案（#1355，STK-DEDUP-CODE S2；2026-12-06）** | ~~`src/data/portfolio/forward_test_store.py` — `from src.compute.screener.forward_test import PICK_SNAPSHOT_HEADERS`~~ | L1 不得 import L2 | 只為取一個 schema 常數。修法:`PICK_SNAPSHOT_HEADERS` 下沉 `shared/forward_test_thresholds.py`(L0),L1+L2 都從 L0 取 → 反向消除。**低風險、高 ROI**。c3：`_KNOWN_VIOLATIONS` R5 已登錄。v3 三層粒度看不到此項 → 依 41·8.2 原判定不變；**現況**：6 欄表頭已下沉 L0 `shared/forward_test_thresholds.py::FT_PICK_SNAPSHOT_HEADERS`（唯一來源），`forward_test_store` 改從 L0 取，c3 `_KNOWN_VIOLATIONS` 該條已移除；守衛＝c3 規則 5 反向守衛＋`tests/test_ft_pick_headers_ssot.py`。上列原文保留作歷史 |
<!-- ARCHIVE_VERBATIM:END -->
