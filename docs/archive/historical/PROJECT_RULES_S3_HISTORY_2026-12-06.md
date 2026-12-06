# PROJECT_RULES 第 3 節歷史分冊（歷史分冊；⛔ 非現行規則、非 SSOT、非接手點）

> **來源**：`PROJECT_RULES.md` 第 3 節（main `f3445e63` 的 L88–L225）逐字搬入；STK-GOV-S3-TRUE-REPLACE（AI2 派工；依 #1199 c7457476743、c7457633530 Q1）把第 3 節改成約 20 行的唯一現行本文，本分冊保全其餘條文。
> **定位**：歷史證據。現行規則唯一本文＝`PROJECT_RULES.md` 第 3 節。本分冊內的「現行」「取代」「整批完成再一次回報」「🟢 整個 Stage 已完整完成」等字樣，皆為**搬移前原文**，**不再是可執行定義**；客戶原文 fence 供追溯。
> **逐字核對**：每段 BEGIN／END 註解之間＝搬移前 `PROJECT_RULES.md` 對應行（`git show f3445e63:PROJECT_RULES.md`）；段內不改一字。兩個客戶原文 fence 另附內容 sha256（Hard Output Gate、DEC-118），與搬移前一致。

## 索引（錨點）

- [`s3-h01-dec059`](#s3-h01-dec059)：L88｜DEC-059／DEC-007／DEC-006 靜默自主巡航規則原句（含「最多 3 個緊密相關項目為一批」）
- [`s3-h02-1017`](#s3-h02-1017)：L89｜客戶 2026-10-17 禁止為「報進度」而輸出清單（逐項）
- [`s3-h03-1020`](#s3-h03-1020)：L90｜客戶 2026-10-20 補充禁回報清單（含已失效的「直到整個 Batch 完成再一次回報」）
- [`s3-h04-cruise-1205`](#s3-h04-cruise-1205)：L92–L98｜靜默三子句與出聲例外（c7439171240／c7440566301 當時分條本文）
- [`s3-h05-disclosure-report`](#s3-h05-disclosure-report)：L99–L105｜靜默與揭露義務並存、回報格式、限定 1–4
- [`s3-h06-1028-echo`](#s3-h06-1028-echo)：L107–L113｜禁止事件回音（客戶 2026-10-28）
- [`s3-h07-1028-zero`](#s3-h07-1028-zero)：L115–L119｜零過程訊息（客戶 2026-10-28 第二次指示）
- [`s3-h08-hog-head`](#s3-h08-hog-head)：L121–L123｜Hard Output Gate 小節標題與收錄說明（DEC-104）
- [`s3-h09-hog-fence`](#s3-h09-hog-fence)：L125–L167｜Hard Output Gate 客戶原文 fence（逐字）
- [`s3-h10-hog-note`](#s3-h10-hog-note)：L169–L171｜Hard Output Gate 現行註（第 4 類已取消）與 2026-10-29 澄清
- [`s3-h11-dec118-head`](#s3-h11-dec118-head)：L173–L175｜Customer Decision Gate 輸出硬限制小節標題（DEC-118）
- [`s3-h12-dec118-fence`](#s3-h12-dec118-fence)：L177–L211｜DEC-118 客戶原文 fence（逐字）
- [`s3-h13-dec118-note`](#s3-h13-dec118-note)：L213–L215｜DEC-118 併用說明與現行註（c7439171240）
- [`s3-h14-compact`](#s3-h14-compact)：L217–L225｜Context Lifecycle／/compact 規則 7 點與撰寫組讀法

<a id="s3-h01-dec059"></a>
## L88｜DEC-059／DEC-007／DEC-006 靜默自主巡航規則原句（含「最多 3 個緊密相關項目為一批」）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=88-88 sha256=1f49dc33ed0411a9a61f7c39b4eb595e718ac3ba7ca2518e9f43cb105bdfd8cc -->
- **規則（現行；DEC-059 強化 DEC-007／DEC-006）**：預設採**靜默自主巡航**。在既有授權範圍內，可自行完成：研究 → 實作 → tests → independent audit／review → 修正 → push → PR → CI → 修 CI → merge → main verification → `docs/BACKLOG.md`／`docs/HANDOFF.md`／`docs/DECISIONS.md` 必要同步。安全工作以**最多 3 個緊密相關項目**為一批，避免 scope creep。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h02-1017"></a>
## L89｜客戶 2026-10-17 禁止為「報進度」而輸出清單（逐項）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=89-89 sha256=0cdd5a963e1f535830c1d85bdee26da2c02e8f8e2d598b56ca20c70e9ba801a1 -->
- **禁止為了「報進度」而輸出**（客戶 2026-10-17 原文清單，逐項）：已開始／已派工／正在研究／正在修改／已 commit／已 push／PR 已開／等 CI／某一個 CI 已綠／等另一個 CI／正在 audit／audit 尚未完成／稍後再看／subscribed／monitoring／沒有新資訊／重複上一則狀態／workflow 還在跑。這些狀態由專案 AI 自己處理。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h03-1020"></a>
## L90｜客戶 2026-10-20 補充禁回報清單（含已失效的「直到整個 Batch 完成再一次回報」）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=90-90 sha256=88f0ef85a3402f50465ad75860637dde244b082fa3925066c9e291d0298541fe -->
- 📌 **2026-10-20 客戶補充禁回報清單**（append-only；客戶訊息 2026-10-20T07:23Z 原文逐項；與上一條重疊者照列、取聯集）：「agent 已派出／正在跑／等待 agent」「CI 正在跑／等待 CI」「QA 正在複驗／等待 QA」「notification／subscription 狀態」「commit 已 push」「draft PR 已開」「第幾輪回修正在進行」「0 MUST-FIX / NIT 等尚未形成 Decision Gate 的中間結果」「「接下來我會……」」「任何單純狀態更新」。客戶同訊息：「這些全部在背景自行處理。」「如果只是 NIT、文件補漏、既有規格內的小修，請自行處理後繼續，直到整個 Batch 完成再一次回報。」（本條只補禁回報項目；可打斷情況仍以下一條為準）
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h04-cruise-1205"></a>
## L92–L98｜靜默三子句與出聲例外（c7439171240／c7440566301 當時分條本文）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=92-98 sha256=2fae93e1562317551e06c2ec2cab907bb6efede274d9fef86cca0f56db4bbc09 -->
- **靜默三子句（本節為全檔唯一本文；現行＝#1199 c7439171240、c7440566301）**：平台強制工具卡不可控，**可控文字一律不輸出**；不發可見的 ACK、完成報告、進度、計畫、等待、CI／QA／PR 狀態，也不發「不需回覆」「繼續執行」訊息；必要證據寫原 SSOT／PR 或內部通道（send_message）。（第 36.12 節僅留指標）
- **出聲例外（本節為全檔唯一本文；現行＝#1199 c7439171240，取代 DEC-059／DEC-060／DEC-104 中允許主動輸出一般進度、階段／里程碑完成、CI／QA／PR／派工狀態、例行阻塞、接續確認的出聲例外）**：客戶未主動查詢且無真正需本人回答／操作的問題時，聊天不輸出；必要證據照舊回存 SSOT／PR。只有下列情況可以主動打斷客戶：
  1. **完整階段完成**：**不出聲**（c7439171240）；完整證據留 PR／SSOT，客戶主動查詢時依實證簡答（仍帶揭露義務）。
  2. **真正需要客戶裁示或本人平台操作**（c7439171240：超出既有授權且不可替代者；工程問題先找 AI2，上拋途徑 AI2→GPT→客戶，先查已答、一次只提最小必要問題）：即第 4 節「必須停下問客戶」表（客戶 2026-10-17 清單的逐項對映見該表下方註）；已經有正式 DEC 的問題不得重新詢問（DEC-013）。可超過 5 行，但只保留完成裁示所需資訊（DEC-060）。
     - 📌 2026-11-14（DEC-187，append-only）：「已有正式 DEC 的問題不得重新詢問」的細則（請示前須先查證、僅三種情形可再請示、不放寬高風險 Gate）見第 4 節「請示前查證（Pre-Ask Check）」。
  3. **需要切換 Model／Effort**：依第 9.0 節強制 Gate 與第 18 節（DEC-084）雙向停手 Gate，在安全停點通知客戶。📌 **目前模型／Effort 低於下一工作所需**時，依第 9.0 節強制 Gate **必須停手**通知客戶（DEC-073）—— 這是本節靜默巡航的**正式例外**（客戶原文「這是 "Silent Autonomous Cruise" 的正式例外：即使其他工作應靜默自主執行，遇到 Model / Effort 不足仍必須停下通知客戶。」）；高於所需時依第 18 節（DEC-084）處理。每個階段邊界（含「merge＋main verification → 收尾同步」）都要先做 Effort Check（DEC-061；規則本文見第 9 節與第 18 節）。
  4. **保留項（c7439171240；不因靜默而取消，不是新增出聲理由）**：依法或平台必須通知／確認者仍遵守，不隱瞞真正必要事項；緊急安全／權利／資料風險按原 Gate 立即停受影響線並處理；上拋給客戶時由 GPT（或平台強制指定會話）一次提出。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h05-disclosure-report"></a>
## L99–L105｜靜默與揭露義務並存、回報格式、限定 1–4

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=99-105 sha256=6b687256788399d07eea659c596d34eb37b879e26859e5ce36897bc0235a45f5 -->
- ⚠️ **靜默與揭露義務並存**（c7439171240 取代原「原則 ≤5 行」的完成回報長度原則）：不另發完成回報，但**不豁免**下方限定第 4 條 —— 未經第二組驗證的全稱句、沒實測的部分仍須標明，落點為 PR 描述／SSOT（客戶主動查詢時的簡答亦同）。第 38 節 38.5（原 `CLAUDE.md` §-1.5 v1 第三條「代碼產出後自我審核五段呈現」、§-1.5 第四條／v3 §04 三段式交付報告；清理項目逐檔列出見 38.8 判定 6，原 §-1.5.F 判定 6），以及第 36.11 節（原 `PROCESS.md` §1 /compact 提醒）、第 37.7 節（原 `PROCESS.md` §4 四段報告）仍須產出，落點見下一條「回報格式」。
- **回報格式（現行；依 c7439171240；DEC-060「≤5 行摘要＋PR 連結」之長度原則不再適用）**：完整技術／稽核證據留在 PR。落地方式：第 38 節 38.5（原 `CLAUDE.md` §-1.5 v1 第三條「自我審核」五段、第四條／v3 §04 三段式交付報告；含 38.8 判定 6 清理項目逐檔列出）、第 37.7 節（原 `PROCESS.md` §4 四段報告）—— **仍必須完整產出**，寫在 **PR 描述**；不另發完成回報，原 `PROCESS.md` §1 的 /compact 提醒不對客戶輸出（見現行第 36.11 節「換窗與壓縮」）；真正需要客戶裁示時只保留完成裁示所需資訊。⛔ 揭露義務不減（下方限定第 4 條）。
- **限定（缺一不可）**：
  1. 巡航限已指派或已核准範圍（DEC-002）；AI2 依第 37 節 37.4～37.6（原 `PROCESS.md` §3）接續其中的獨立 READY。不得創造新需求或自行開新功能 Batch（DEC-006、DEC-015）。
  2. 巡航擴大的是「不必問客戶」，**不是「不必派工」**（DEC-001）；簡單任務由總管直接施工、複雜任務才派子 Agent，**衝突時以第 37 節 37.9 第 4 條為準**（本條不重述）。
  3. 本批外的新發現**只登記、不夾帶**（第 12 節）。
  4. 精簡回報**不得吃掉揭露義務**：未經第二組驗證的全稱句、沒實測的部分，照寫（第 37 節 37.3 規則 6、第 38 節 38.5 A-7；原 §-2 規則 6、§-1.5.A-7）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h06-1028-echo"></a>
## L107–L113｜禁止事件回音（客戶 2026-10-28）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=107-113 sha256=59a8f9078d2adfaa8751ee9b69e73c5e7966478a2ff4f79d24590bb530648938 -->
- 📌 **禁止事件回音（客戶 2026-10-28 指示；決策者＝客戶；append-only，不改上文）**（來源：客戶 2026-10-28 指示，經總管轉交之要點；DEC 編號未另配）：
  1. **不再有最終回報**：階段完成不出聲（c7439171240）。
  2. ready／merge／CI／workflow／subscription 等事件，若只是確認既有結果，**一律靜默**。
  3. 不得回覆「只是通知」「沒有新事項」「與上一則一致」；**不得重複下一步、不得重複 Model×Effort**。
  4. **沒有新的客戶行動需求就保持沉默。**
  5. **只在以下情況出聲**：(a) 真正需要客戶裁示；(b) Model×Effort 需切換且尚未通知；(c) 需客戶手動操作；(d) 已取消（c7439171240；整批完成不出聲）；(e) context／token 不安全需交接；(f) 真實錯誤或 GitHub 狀態衝突（現行限需本人處置或緊急安全／權利／資料風險者，其餘內部處理；c7439171240）。
  - 與上文關係（撰寫組讀法，單組）：本條**收緊**上方「三種可打斷情況」與禁止清單（同向、取嚴）；(b) 的「尚未通知」限定與第 18 節 DEC-084 切換通知同向——已通知過的切換不得重複；(e)、(f) 與第 11 節（Context Lifecycle）、第 21 節（No Silent Stop）既有規則併讀。上方限定第 4 條揭露義務**不因本條減少**（揭露落點＝PR 描述／SSOT，客戶主動查詢時的簡答亦同；c7439171240）。`docs/HANDOFF.md` Resume Checkpoint 附近有同義顯著提醒。**現行讀法（收斂 (e)(f) 的歧義，不改上方客戶原文；c7439095791、c7439171240）**：(e)「context／token 不安全需交接」只在換窗條件成立（上下文失效、反覆誤用已核規則、工具會話不可恢復；唯一落點第 36.11 節）**且**需客戶本人在該會話平台開新對話時才出聲（第 32 節現行段）；一般「預判性落盤」（第 11 節 DEC-079）不出聲。(f) 以本條原括號「限需本人處置或緊急安全／權利／資料風險者」為準。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h07-1028-zero"></a>
## L115–L119｜零過程訊息（客戶 2026-10-28 第二次指示）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=115-119 sha256=c5f8834991e1ecfbbaa579f2c44439bfdadb2bb586d794b686763b2b178c384e -->
- 📌 **零過程訊息（客戶 2026-10-28 第二次指示；決策者＝客戶；append-only，不改上文，收緊上一條「禁止事件回音」）**（來源：客戶 2026-10-28 指示，經總管轉交之要點）：**Process chatter = governance violation.**
  1. **只允許下列 4 種出聲情況**（另適用第 3 節出聲例外第 4 點保留項，不受本條壓縮；c7439171240）：🔴 真正需要客戶裁示；🟡 Model×Effort 需切換且尚未通知；🟡 需客戶手動操作；🟡 context／token 不安全需換新對話交接。
  2. **其餘一律不輸出**，包括：commit、push、PR open、CI running／green、QA／mutation／agent 進度、文件同步中、retry、merge ready、merge／subscription 通知、「收到／已交給某組」、下一步預告、同時跑幾件事。
  3. **Stage 完成標準（c7439171240 後不再作為出聲條件，僅作內部閉環／交接完整性檢查）**：實作、測試、mutation／必要驗證、獨立 QA、修正、CI 綠、PR 已合併、`docs/DECISIONS.md`／`docs/BACKLOG.md`／`docs/PROJECT_STATE.md`／`docs/HANDOFF.md` 已同步、工作樹／交接乾淨。
  - 與上一條關係（撰寫組讀法，單組）：上一條 (f)「真實錯誤或 GitHub 狀態衝突」不在本條 4 種之內；本條較嚴，依「衝突取較嚴者」以本條為準 —— 真實錯誤若需客戶裁示或手動操作，落入本條 🔴／🟡；否則內部處理、不出聲。上方限定第 4 條揭露義務仍在，落點為 PR 描述／SSOT（客戶主動查詢時的簡答亦同；c7439171240）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h08-hog-head"></a>
## L121–L123｜Hard Output Gate 小節標題與收錄說明（DEC-104）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=121-123 sha256=8ca8cdb91bf9d589a92d2fe01a4febc92e971419bf360651bdcf9ddac965b0fa -->
- 📌 **小節：Hard Output Gate（客戶 2026-10-29，DEC-104）**

> 2026-10-29 新增（append-only；決策者＝**客戶**；不改上文，收緊上一條「零過程訊息」）。下方 code fence 內為**客戶原文逐字收錄**，不得改寫；原文以此處為準（`docs/DECISIONS.md` DEC-104 只作摘要與指向）。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h09-hog-fence"></a>
## L125–L167｜Hard Output Gate 客戶原文 fence（逐字）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=125-167 sha256=b8d3967eac0a8a8262378e9ad23c9e93743876d24602399b5e51b5cdd26c1c7b fence_sha256=94ba2a656a4ae1ef001ebfc60dadb74be6dd7b113b67143f4732debf0f3abe6a -->
```
Hard Output Gate

在任何 user-visible 訊息送出前，必須先判斷：

只有以下 5 類可以輸出：

1. 🔴 真正需要客戶裁示
2. 🟡 Model × Effort 必須切換，且尚未通知
3. 🟡 需要客戶手動操作
4. 🟢 整個 Stage 已完整完成
5. 🟡 context/token 已不安全，需要換新對話交接

若不屬於以上 5 類：
不得輸出任何 user-visible 訊息。

特別禁止：

- 「還在進行中」
- 「已 push」
- 「PR 已開」
- 「review／QA／mutation 正在跑」
- 「還沒完成」
- 「之後完成再回報」
- 「我會等全部完成後再回報」
- 「local／remote 已同步」
- 「下一步正在做什麼」

即使訊息內容是在說「我會保持安靜」，它本身仍然是 process chatter，也不得輸出。

Pre-send self-check

每次準備輸出前，先內部問：

"Does the customer need to act now, switch model/effort now, perform a manual action now, receive a fully completed Stage report now, or switch conversation now?"

若答案全部為否：
SILENT。

不得用「簡短進度」取代靜默。
不得用英文進度句。
不得用重複通知證明你仍在工作。
```
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h10-hog-note"></a>
## L169–L171｜Hard Output Gate 現行註（第 4 類已取消）與 2026-10-29 澄清

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=169-171 sha256=1c9a6603907acbf1573bc0847d6ba2727935b1c2e2faf4f81c543d40ea120167 -->
> **現行（c7439171240）**：Hard Output Gate 第 4 類（🟢 整個 Stage 已完整完成）已取消，其餘四類保留；fence 原文不動。本小節與上一條「零過程訊息」併用、衝突取較嚴者。

> 📌 **2026-10-29 澄清（append-only；決策者＝客戶，2026-10-29 第二次指正、重申本 Gate；經總管轉交之要點，非逐字；不新增規則編號；上方原文一字未改；偏差紀錄見 `docs/BACKLOG.md` `GOV-CHATTER-2026-10-29`）**：(a) **不得以「🟢 不需要你回覆」等標記包裝過程訊息** —— 不需要客戶回覆的過程，本就不輸出；「我會繼續處理」同屬上方禁句「之後完成再回報」一族，不輸出。第 21.2 節（DEC-087）「🟢 不需要你回覆」字面所列「純進度資訊」「（我會自行繼續）」用法，自本 Gate 起不構成輸出理由（衝突取較嚴者；第 21.2 節原文未改）。(b) **harness 的進度提示（如「使用者久未收到訊息」）、停止鉤子、背景任務／PR 事件通知，都不構成輸出理由**；輸出前仍只看上方五類。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h11-dec118-head"></a>
## L173–L175｜Customer Decision Gate 輸出硬限制小節標題（DEC-118）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=173-175 sha256=1538559a09a8fc58c83737f74b0eac600692176a374039b4da1f4bced031d47c -->
- 📌 **小節：Customer Decision Gate 輸出硬限制（客戶 2026-10-30，DEC-118；append-only，不改上文，收緊上方 Hard Output Gate 第 1 類「🔴 真正需要客戶裁示」的輸出形式）**

> 下方 code fence 為**客戶原文逐字**（同 `docs/DECISIONS.md` DEC-118 fence 的對應段），不得改寫。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h12-dec118-fence"></a>
## L177–L211｜DEC-118 客戶原文 fence（逐字）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=177-211 sha256=9baaa90667551166a432cfea6a2a8b0fba7963a829e88707a037fbf653dd7dc3 fence_sha256=624bf9d1b02bf3485a5de968cc9832885582cf0e3a46bf6de7fb427831d1d4e2 -->
```
Customer Decision Gate 輸出硬限制

當真的需要我裁示時，只能輸出：
1. 第一行："🔴 需要你裁示"
2. 一句話說明「衝突是什麼」
3. 最多 2～3 題決策
4. 每題只保留：
   - A／B／C 選項
   - 每個選項最多一句差異
   - AI 推薦
5. 最後一行告訴我「請回覆 A／B／C」

總長原則 ≤12 行。

禁止在客戶訊息中輸出：
- QA 過程
- 測試數量
- 分支狀態
- 尚未開 PR
- 已 push
- 哪些內部修正正在做
- 哪些檔案 0 diff
- CI 等待狀態
- 多段像素表
- 內部實驗過程
- 「我接下來會…」
- 重複說同一個阻塞

這些全部寫進 PR／DEC／STATE／HANDOFF，不要倒給客戶。

只有當某個數值本身直接影響客戶選 A/B/C 時，才可保留該數值，而且只留最少必要值。

Hard Output Gate 不只判斷「能不能說」，還要判斷「最少要說多少」。
```
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h13-dec118-note"></a>
## L213–L215｜DEC-118 併用說明與現行註（c7439171240）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=213-215 sha256=8fb2e58381d03afb1be9973e0620239385e9e033fb592c1f3b695adc5741dd90 -->
> 與上方 Pre-send self-check 併用、衝突取較嚴者。內部細節（QA、測試數、分支／PR／CI、像素表、實驗過程）一律寫入 PR／DEC／STATE／HANDOFF。

- 📌 **現行註（c7439171240，2026-12-05；原文未改）**：上列 DEC-118 輸出格式（含 ≤12 行）**保留，但只適用於合法出聲時**；真正需客戶裁示的事項經 GPT 一次提出（先查已答），工程角色不直接向客戶出聲。
<!-- ARCHIVE_VERBATIM:END -->

<a id="s3-h14-compact"></a>
## L217–L225｜Context Lifecycle／/compact 規則 7 點與撰寫組讀法

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f3445e63 lines=217-225 sha256=c7c324aabdc35c48b8d7934f7aa71442b701bfff31c3e7dd77cfc5eb2b568c01 -->
- 📌 **Context Lifecycle／/compact 規則（客戶 2026-10-28 指示；決策者＝客戶；append-only，不改上文）**（來源：客戶 2026-10-28 指示，經總管轉交之要點，非逐字全文）：目標＝減少 token 浪費，但**不得因壓縮遺失專案狀態**。
  1. 在**安全 checkpoint** 可主動使用 `/compact`，**不需每次先詢問客戶**。
  2. 建議觸發時機：一個 Stage 完整結束且正式文件已落盤後；context 明顯變長、重複內容增加；出現語言漂移、規則遺漏、重複回報等 context 污染跡象；準備進入下一個大型 Stage 前。
  3. **不固定高頻 `/compact`**；仍有大量未落盤 WIP 時，不得為省 token 草率壓縮。
  4. `/compact` 前先確認重要內容已進 repo：`docs/DECISIONS.md`、`docs/BACKLOG.md`、`docs/PROJECT_STATE.md`、`docs/HANDOFF.md`／Resume Checkpoint、必要正式 spec。
  5. **GitHub／repo 為 SSOT；compact summary 不得成為新的 SSOT。**
  6. 若 context 已不安全：先完成安全交接落盤；`/compact` 後仍有規則漂移或狀態不確定，換窗依第 36.11 節（原 `PROCESS.md` §1「換窗與壓縮」與 Governance Sync「窗口與換窗」）條件（上下文失效、反覆誤用已核規則、工具會話不可恢復；c7439095791）；客戶溝通經 GPT 一次提出，平台強制操作才由該會話提出（c7439171240、c7439366988）。
  7. `/compact` 本身屬內部維護，**不向客戶回報**「正在 compact／compact 完成」；與上一條「零過程訊息」併存，同樣不得作為過程訊息輸出。
  - 與既有條文關係（撰寫組讀法，單組、未經第二組驗證）：與第 11 節（Context Lifecycle）、第 15／20 節（Handoff Save Check／Resume Checkpoint）、第 22 節（已併入第 36.11 節與第 32 節；Proactive Conversation Handoff，DEC-088）**併讀、取較嚴者**。第 22 節觸發條件不變（context 仍健康時不得為形式要求換對話）；本條只補「可在安全 checkpoint 自行 `/compact`」，**不取代**第 22 節的換新對話交接。
<!-- ARCHIVE_VERBATIM:END -->
