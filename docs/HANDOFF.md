# HANDOFF — 現行交接（my-stock-dashboard）

<!-- GOVERNANCE_SYNC_V1_2026_12_05:BEGIN -->
> **Claude 角色唯一現行啟動入口與讀序見 `PROJECT_RULES.md` 第 36 節**（本檔不另列讀序）。以下 CURRENT_RESUME_SNAPSHOT 為 2026-11-09 歷史快照，最新狀態以 LIVE GitHub 與 #1199 為準。
<!-- GOVERNANCE_SYNC_V1_2026_12_05:END -->

<!-- HANDOFF_HISTORY_INDEX:BEGIN lines=7-16,32-89,102-114,162-1723 archive=docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；以逐字搬移為主；其中 4 段與 `docs/BACKLOG.md` 逐字相同者改為單行去重指標，實質去重毛 6,006 B／淨 4,803 B，其餘為搬移非去重）**：原 L7–L16、L32–L89、L102–L114、L162–L1723（main `e55d33f1`）已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` 檔尾「2026-12-06 追加搬入」。**現行接手點在本檔末尾「現行接手點（2026-12-06 重寫）」段**（原「2026-11-25 最新接手點」「2026-12-05 最新接手點」兩段已逐字入 `HANDOFF_HOT1_2026-12-06.md`）；舊 `## 0. 短版交接`、2026-11-09 快照、DEC-103／DEC-126 必讀規則提示、2026-11-10～12-05 前各 Safe Handoff 皆在分冊（規則本文以 `PROJECT_RULES.md` 為準）。
  - 📌 **歷史註記（2026-12-06；GPT #1199 c7454119349、AI2 轉達）**：分冊內原 L63「unresolved true Stop Gates」列所列 `CV1-DR-04` 為搬移前語句；**已調和**（讀序由 #1338 調和，無新增本人問題），現況見 `docs/BACKLOG.md` `CV1-DR-04` 列（merge 後同步義務另核，有則保留）。分冊內原 L247／L252 的舊讀序（`CLAUDE.md` §-2…→ `PROCESS.md`）與「最終回報 ≤5 行」皆為歷史，**不得當現行規則**；現行以 `PROJECT_RULES.md` 為準。
  - 📦 **逐段標題索引已搬出（2026-12-06；STK-GOV-STATE-HOT-1；純搬移）**：原 L10–L139（「原行範圍→分冊起始行」與各 `##` 標題索引）逐字搬至 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h1-index`（sha256 `a0eb10d7c1cd5799a7d4ba656ff38b95f7cda9a21c6fcc772e3a1df74d14334d`）；索引所指歷史本體仍在 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。
<!-- HANDOFF_HISTORY_INDEX:END -->


## 現行接手點（2026-12-06 重寫；STK-GOV-STATE-HOT-1；取代原「2026-11-25 最新接手點」「2026-12-05 最新接手點」兩段，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h5-1125-rest`〔sha256 `102ed694cb719bad6186c7212095c5f58726adea1fa70049b803ed68948d26d0`〕、`h6-1205-checkpoint`〔sha256 `5675ea2d940619c1517fd5a02ff86cee0a9582ce2bf26cf431807b71344b7351`〕）

> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 AI2 派工與 GPT c7467912202）：main `3c467e2e`、規則指紋 `ac8ea4b7`；之後以 LIVE 為準。階段 1 舊句已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h7-phase1-stage-lines`（sha256 `34a0e336dfa60c26fa699827b4df5a37bd37d99a224326a8bc5a28dce97425f9`）。

- **LIVE 驗證步驟**：依 `PROJECT_RULES.md` 第 36 節（唯一現行啟動入口與讀序）；重做 GitHub Verification Gate——main SHA 與 `PROJECT_RULES.md` 治理指紋、Open／Draft PR 的 head／base、同 head 原生 CI、review threads、#1199 最新有效指示。
- **現行接手留言／階段**：**階段＝2（產品五線）**；階段 1 治理範圍已驗收 PASS（GPT #1199 c7467912202）。其餘出處：c7467363680、P1 c7466848341；其後以 #1199 最新 `AI2｜` 指示為準。**第五階段（歷史 PR／分支／Actions 清理）延後到正式交付後**（客戶 c7459079324）。
- **線表（撰寫時；PR／驗收狀態以 LIVE 為準）**：
  | 線 | 負責 | 項目 | 狀態（撰寫時） |
  |---|---|---|---|
  | A1 | A1 | `R2-M7-CROSSPAGE-TESTS` | 寫入中 |
  | P1 | P1 | #1377 線框 | 驗收中 |
  | B1 | B1 | #1378 覆蓋清單（已合併）→ `R2-FOURAXIS-PURE` | ACTIVE（寫入 `src/compute/health/` 新檔＋tests 新檔） |
  | DATACONTRACT | AI2→GPT | `DATACONTRACT-CHIPS-TTL-LABEL`（BACKLOG 登記列） | **WAIT**：修法需改 95 個守衛 digest／還原鏈；GPT 指示「勿無授權改守衛」；責任 AI2→GPT；不得自行改守衛 |
  | HOLD 不變 | — | #1311、#1313、#1237、#1307 | 見下方 Open PR 與 HOLD 行 |
- **Open PR**：**一律 LIVE 為準**（`gh api 'repos/linchen-20200325/my-stock-dashboard/pulls?state=open&per_page=100'`），本檔不列清單。HOLD 中且有具名 Gate 的 PR 與其 Gate：#1311（M5 台灣 PMI；僅權利缺口 6100 HOLD）、#1313（O-1b；待 2026-12-07 dry-run，`RR1206-PORT-1313`）、#1237（NAS fail-closed；**HOLD merge／部署**；`RR1206-CARD-3`）、#1307（維持 open、標 superseded；平台拒關；不列客戶待辦）。逐 PR 細節只放 `docs/BACKLOG.md`（含「STK-RELEASE-REVIEW-1206 落盤」）。
- **HOLD（皆未解除）**：v1.1（Catalyst Radar／Signal Log）；#1237 NAS；Cloud（#1107，被動更新僅限客戶已授權的 PR；不授權主動 deploy／Reboot／production 切換）與 Cloud 部署／runtime（NOT VERIFIED）；真持股；Sheet／OAuth；Secrets；正式 LINE；付費 AI／Provider／production caller；未核准來源／公式；歷史快照寫入／比較 producer；AI 快取寫入／排程；DEC-185 三支停用 workflows（`update_macro_history`、`update_sector_flow`、`update_macro_forward_test`）；`export_db.yml`；FinMind／Yahoo 衍生值公開顯示與保存；公開 Copy 為客戶保留；R1～R4（NOT RUN）。
- **具名 Gate（皆未解除）**：`DG-LIC`／`DG-PIT`／`DG-COV`／`DG-SCOPE`、`I1144-WIRING-GATE`；Level／Delta Strip 新文案與正式 AI 功能仍須另過 Copy／Contract Gate（DEC-225）；新文案／D7／C3 仍未裁，行內證據／反證 BLK-1～7 見 BACKLOG `UI2-INLINE-EVIDENCE-BLK-1-7`——不得自行開工。M1–M7 定義只在 #1199 c7235695147；R6 後差額見 BACKLOG D.1；完成度以 #1199 最新有效 CURRENT 為準，本檔不判定。
- **持股本人操作（R-02／DEC-233）**：R-02（DEC-230 正式生效）已由 DEC-233 收口（治理面齊備；Cloud 部署版本 NV）；10 步操作以 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md` §4 為準。
- **NOT VERIFIED**：Streamlit Cloud 實際追蹤分支／是否被動更新／runtime 畫面；手機實機觸控；Real 場景資料新鮮度（沙箱快取）；branch protection（API 403）；`data_cache/metadata.json` 僅自述資料集最後更新，**不是現行健康證明**。
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；本檔不指定產品施工項。
- **停止條件與不得做**：超出上述、需動 HOLD 項、需解鎖任一 Gate、需 Ready／merge 即停手；零假資料、missing≠0、proxy≠real 全數適用。
