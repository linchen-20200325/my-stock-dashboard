# HANDOFF — 現行交接（my-stock-dashboard）

<!-- GOVERNANCE_SYNC_V1_2026_12_05:BEGIN -->
> **Claude 角色唯一現行啟動入口與讀序見 `PROJECT_RULES.md` 第 36 節**（本檔不另列讀序）。以下 CURRENT_RESUME_SNAPSHOT 為 2026-11-09 歷史快照，最新狀態以 LIVE GitHub 與 #1199 為準。
<!-- GOVERNANCE_SYNC_V1_2026_12_05:END -->

<!-- HANDOFF_HISTORY_INDEX:BEGIN lines=7-16,32-89,102-114,162-1723 archive=docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；以逐字搬移為主；其中 4 段與 `docs/BACKLOG.md` 逐字相同者改為單行去重指標，實質去重毛 6,006 B／淨 4,803 B，其餘為搬移非去重）**：原 L7–L16、L32–L89、L102–L114、L162–L1723（main `e55d33f1`）已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` 檔尾「2026-12-06 追加搬入」。**現行接手點仍在本檔末尾**（「2026-11-25 最新接手點」＋「2026-12-05 最新接手點」）；舊 `## 0. 短版交接`、2026-11-09 快照、DEC-103／DEC-126 必讀規則提示、2026-11-10～12-05 前各 Safe Handoff 皆在分冊（規則本文以 `PROJECT_RULES.md` 為準）。
  - 📌 **歷史註記（2026-12-06；GPT #1199 c7454119349、AI2 轉達）**：分冊內原 L63「unresolved true Stop Gates」列所列 `CV1-DR-04` 為搬移前語句；**已調和**（讀序由 #1338 調和，無新增本人問題），現況見 `docs/BACKLOG.md` `CV1-DR-04` 列（merge 後同步義務另核，有則保留）。分冊內原 L247／L252 的舊讀序（`CLAUDE.md` §-2…→ `PROCESS.md`）與「最終回報 ≤5 行」皆為歷史，**不得當現行規則**；現行以 `PROJECT_RULES.md` 為準。
  - 📦 **逐段標題索引已搬出（2026-12-06；STK-GOV-STATE-HOT-1；純搬移）**：原 L10–L139（「原行範圍→分冊起始行」與各 `##` 標題索引）逐字搬至 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h1-index`（sha256 `a0eb10d7c1cd5799a7d4ba656ff38b95f7cda9a21c6fcc772e3a1df74d14334d`）；索引所指歷史本體仍在 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。
<!-- HANDOFF_HISTORY_INDEX:END -->


## 2026-11-25 最新接手點（Resume Checkpoint；永久交接；append-only；非 QA PASS；單組撰寫，待非作者 QA；隨 PR #1274 提出，#1274 合併前不得稱已入 main）
- 📦 **2026-11-25 段已搬出部分（2026-12-06；STK-GOV-STATE-HOT-1；純搬移）**：說明／快照／已入庫 PR 表（#1276、#1277、#1279、#1275、#1273、#1280；皆已入 main）→ `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` `h2-1125-a`（sha256 `ea5f6af686c220106351903b2ccda8fd78ec6cf80aaf18d412b1650bcb113403`）；DEC-226「待入 main」句→ `h3-1125-gov`（`4bafab7c6bb0f1128dc1e11867a410da3d17ee5501f28b7d7d6d217e04add14b`）；舊新對話第一步／Model／停止條件→ `h4-1125-tail`（`6e6138aad3cd4c366f8324d56cf27a80e9b1adf95bd13c342f479c4dedd5a4d2`）。下列 DEC-224／225、尚未入庫 PR、HOLD、NOT VERIFIED、下一個唯一安全工作點**仍有效、留原位**；現行讀序以 `PROJECT_RULES.md` 第 36 節為準。

- **DEC-224／225 已生效於 main**：DEC-224 於 #1276（`98d01686`）；DEC-225 於 #1275（`b2221236`）。DEC-225 要點（僅事實，不擴權）：FORMAL／UNDETERMINABLE 逐功能依原 DEC 前置條件；Level 0～2 僅呈現／投影層，不新增 Enum／DataStatus／信心分數；Level 1＝核心價格證據有效且輔助證據不足時的研究參考，非第三正式結果；台股指數日 K 屬事實顯示；O-2「正式判定成立≠正式產品已部署可用」不授權 Stage F／新 caller；**Level／Delta Strip 新文案、正式 AI 功能仍須另過 Copy／Contract Gate**。
- **尚未入庫、仍 Draft 的 PR（均未 Ready／merge；head 為撰寫時 `gh api` 實查）**：
  - #1268 head `826cc9e6`（C：OneBrain 持股 FAKE Stage2 A1 tests-only；客戶 7147969987 接受 SF1 可捲讀密度**僅限隔離 FAKE 預覽**，**不授權 Ready／merge 或正式接線**）。
  - #1278 head `a863b747`（G-F4 K2 `decision_digest.v2` tests-only 原型；Draft，非 merge 授權）。
  - #1237 head `c406fb5f`（NAS 中繼站 fail-closed 安全補丁候選；**HOLD merge／部署**）。
  - #1274 head `e3de13ef` ＋本批（本 PR；Draft）：HANDOFF／BACKLOG／PROJECT_STATE／PROJECT_RULES／DECISIONS 治理同步；**待非作者 QA 與總管 Ready／merge 裁示**。
  - #1268、#1278、#1237 於撰寫時皆 `behind` main（`gh api pulls/<n>.mergeable_state`；#1274 已 non-force 同步、非 behind）；合併前須 non-force 同步並只驗新增差額。
- **HOLD 清單（皆未解除）**：v1.1（Catalyst Radar／Signal Log）；#1237 NAS；Cloud（#1107，被動更新僅限客戶已授權的 PR；不授權主動 deploy／Reboot／production 切換）；真持股；Sheet／OAuth；Secrets；正式 LINE；付費 AI／production Provider／caller；未核准來源／公式；歷史快照寫入／比較 producer；AI 快取寫入／排程；DEC-185 三支停用 workflows（`update_macro_history`、`update_sector_flow`、`update_macro_forward_test`）；DG-LIC／DG-PIT／DG-COV／DG-SCOPE、I1144-WIRING-GATE 維持原狀。
- **NOT VERIFIED**：Streamlit Cloud 實際追蹤分支／是否被動更新／runtime 畫面；手機實機觸控；CI Python 3.11 vs 沙箱 3.13（CI 已覆蓋）；Real 場景為沙箱快取（日 K 2026-11-09、位階未載入）；branch protection（API 403）；#1277 main push CI 本段未重核；專案 AI O 是否已被實際啟用。
- **下一個唯一安全工作點**：**總管規劃下一批**（B 待命，僅在有具名授權且不依賴 DEC-225 Level 新文案／C3／D7 的差額時才以隔離 worktree 施工）。本 PR（#1274）由總管依既有 Gate 決定非作者 QA 與 Ready／merge；任何人不得自行 Ready／merge。**行內證據／反證 BLK-1～7**（B 7148021302：Real 無證據欄位、Digest v1 無反證、新文案／D7／C3 未裁、台股抓取時間等資料承載需授權、位階無資料日、首屏 109.0／160 餘裕、「預設展開」vs Contract §3）與**新文案／D7／C3 仍未裁**——不得自行開工。

## 2026-12-05 最新接手點（只追加；只寫現況＋下一個唯一安全接手點；單組撰寫，待非作者 QA；不是 QA PASS，不是任何 Gate 放行）

> 📌 2026-12-05 註記（有意識的更新，不是漏刪；決策者：治理 writer〔事實更新〕；既有段落一字未改）：上方「2026-11-25 最新接手點」寫「隨 #1274 提出、合併前不得稱已入 main」——**#1274 已於 2026-11-27 合併（`cb11dedb`）**，該段降為歷史；其「尚未入庫、仍 Draft 的 PR」清單中 **#1268、#1278 已 closed／未合併**（2026-11-28），其餘見下。本段與 `docs/BACKLOG.md`「2026-12-05｜治理文件事實欄補登」互為索引，**逐 PR 清單只放 BACKLOG，不在此重抄**。

- **現行接手點（2026-12-06 更新，STK-R6-INTEG；只追加，下方 2026-12-05 條目原文保留為歷史）**：**R6 整併中**（#1358 DEC-236、#1360 PROJECT_RULES／agents、#1361 BACKLOG／HANDOFF 已合併；#1359 docs/vnext 與 STK-RELEASE-REVIEW-1206 的 BACKLOG 落盤 PR 進行中；依據 #1199 c7455170503、c7457287353）→ **整併驗收（O1 非作者）與 GPT 核對完成後，恢復產品交付五線**。本檔不指定任何產品施工項，也不授權任何 Gate 放行；R6 列為「未定」的數值與保留裁示一律維持未定（清單見 `docs/BACKLOG.md` D.1）。
- **現行接手**：最新接手＝#1199 最後一則以「AI2｜接續卡」開頭的留言（現為 c7448937783；治理指紋 ec4cdc13）；main／PR／CI 一律 LIVE。持股本人操作見 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md` §4（10 步，以該檔為準）；**R-02（DEC-230 正式生效）已由 DEC-233 收口（治理面齊備；Cloud 部署版本 NV＝§4 步驟 1）；10 步已由 AI2 於 2026-12-06 一次提出給客戶**（出處：#1199 c7448983423；G1 c7448974779）。
- **本批文件範圍**：HANDOFF／PROJECT_STATE／BACKLOG 事實欄補登；Runbook／Gap Matrix 只追加「事實欄現況」附註（不改結論欄）；**`docs/DECISIONS.md` 本批未碰**（#1313／#1315 的 DEC 候選另案）。
- **M1–M7**：定義只在 #1199 c7235695147（BACKLOG 補登表 D 已錄）；**完成度以 #1199 最新有效 CURRENT 為準，本檔不判定**。〔2026-12-06 註記：R6 後的差額與現有守衛對映見 `docs/BACKLOG.md`「D.1」（P1 c7455159828 §2／D1 c7455139913 §6）；c7235695147 與 c7216090383 **不同文**（前者自述取代後者）。〕
- **HOLD／NOT VERIFIED（皆未被本段解除）**：同「2026-11-25 最新接手點」HOLD 清單，並維持：Cloud 部署／runtime（NOT VERIFIED）；R1～R4（NOT RUN）；DEC-185 三支停用 workflows；FinMind／Yahoo 衍生值公開顯示與保存；`export_db.yml`；真持股／OAuth／Sheet／Secrets；正式 LINE；付費 AI／Provider／production caller；#1237；公開 Copy 為客戶保留。`data_cache/metadata.json` 僅自述資料集最後更新（見 BACKLOG 補登表尾註），**不是現行健康證明**。
- **下一個唯一安全接手點**：**重做 LIVE GitHub Verification Gate**（main SHA、Open／Draft PR 的 head／base、同 head 原生 CI 五項、review threads、#1199 最新有效指示），再依 #1199 最新有效派工續行；**本檔不指定任何產品施工項，也不授權任何 Ready／merge／deploy**。本文件 PR 由非作者 QA 驗收後，Ready／merge 由總管依既有 Gate 裁決。
- **新對話第一步**：依 `PROJECT_RULES.md` 第 36 節（Claude 角色唯一現行啟動入口）；並重做 LIVE GitHub Verification Gate（main SHA、Open／Draft PR head／base、同 head 原生 CI、review threads、#1199 最新有效指示）。
- **停止條件與不得做**：超出上述、需動 HOLD 項、需解鎖任一 Gate、需 Ready／merge 即停手；本段不是 QA PASS；零假資料、missing≠0、proxy≠real 全數適用。
