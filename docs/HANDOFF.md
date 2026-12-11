# HANDOFF — 現行交接（my-stock-dashboard）

> 只寫現行接手點。啟動入口與讀序：`PROJECT_RULES.md` 第 36 節；股票 Cloud 應用入口見 `docs/PROJECT_STATE.md`（app_ui2.py）。未結義務：`docs/BACKLOG.md`。裁示與取代鏈：`docs/DECISIONS.md`（#1199 為原始留言）。仍有效的產品與架構知識：`docs/PROJECT_STATE.md`。本檔不是 QA PASS，不授權 Ready／merge／deploy，不解除任何 Gate。main、規則指紋、PR 狀態一律 LIVE 重查（`gh api`）。

## Resume Checkpoint（`PROJECT_RULES.md` 20.2 的 15 欄；撰寫時間見第 15 欄）

| # | 欄位 | 內容 |
|---|---|---|
| 1 | latest verified main SHA | 以 LIVE 為準（`gh api repos/linchen-20200325/my-stock-dashboard/branches/main`；規則指紋＝最後修改 `CLAUDE.md`／`PROJECT_RULES.md` 的 main commit，`git log -1 -- CLAUDE.md PROJECT_RULES.md`），不寫死 SHA |
| 2 | current working branch | 以 LIVE 為準（`gh api "repos/linchen-20200325/my-stock-dashboard/pulls?state=open&per_page=100"`），不寫死分支 |
| 3 | current PR | 現行施工及責任人依 AI2 最新有效工作池、BACKLOG 與 LIVE PR；具名 HOLD 見本檔下節；觸控依本次定案；R7 最終驗收依原證據。 |
| 4 | current task / batch | 現行工作按 AI2 工作池；施工 PR 以 LIVE 為準（重查：`gh api "repos/linchen-20200325/my-stock-dashboard/pulls?state=open&per_page=100" --jq '.[]|"\(.number) \(.title)"'`）；有具名 Gate 的 HOLD 見下節。`UI_VISUAL_FIDELITY_GATE`（C1）與 vnext 現行義務層掃描（A1）仍按原 Gate 並行驗收（位置：`PROJECT_RULES.md`、`docs/DECISIONS.md`；重跑 `git grep -l UI_VISUAL_FIDELITY_GATE`）；非承重者不延後產品工作。產品工作依 #1199 AI2 最新工作池續行 |
| 5 | completed in this batch | 已合併以 main／LIVE 為準（`gh api` 重查） |
| 6 | exact current stopping point | 施工 PR 以 LIVE 為準（重查指令見第 4 欄）；#1199 留言／本文整頓見 BACKLOG `GOV-ONESHOT-CONSOLIDATION`（舊瘦身列 `ISSUE1199-SLIM`）、公開資料權利稽核待裁見 `I1144-LIC-THREE-QUESTIONS`；XV-M3：S1–S4e、S4g 已合併，S4f #1573 關閉不重開，S5／S4h 暫不合併；R7-S10-COPY 未結義務見 BACKLOG 該列完整未結項（不簡化為單一項）；待證據或裁示項見 BACKLOG：`DH-357-DIV-FIELD`（BACKLOG）修法待欄位證據＋原金融 Gate、全 NaN 是否另立碼待 GPT、`DH-LI-OI-FALLBACK-A` 仍 B（A 待本人 Gate） |
| 7 | next single action | 依本人 c7588144851（DEC-247）一次性整頓：LIVE 核裁示→收口在途 PR→依原池補位；R3 封存與 BACKLOG 單一權威已合（#1680 37895a0a、#1682 f56c5403）；#1199 本文已精簡（2026-12-10 精簡版，AI2 LIVE 核 12/11 04:27Z，前文封存為 ISSUE_1199_BODY_BEFORE_SLIM_2026-12-10.md）；GPT 最終獨立驗收未完成（全案履約待驗）；WAIT 即補位、不全員等待；DH-INST-FILL0 剩餘依原列與金融 Gate，不重做已合併旗標 |
| 8 | tests / CI 已完成 | 以各 PR 的 LIVE CI 為準；本檔不記本機測試數字 |
| 9 | tests / CI 尚未完成 | 非作者驗收（O1／D1，守衛類加 G1）；GPT 讀 main 全文驗收（未取得前不宣告文件整理完成） |
| 10 | unresolved true Stop Gates | 見「HOLD 與具名 Gate」 |
| 11 | uncommitted / unpushed work | 撰寫時無已知未推送變更（各角色自報層級；以 LIVE 為準）；額度安全存檔回執未獨立核＝NV |
| 12 | relevant evidence location | #1199 c7499557643（R18 真取代口徑）；各 PR 描述（①–⑤） |
| 13 | recommended Model | Sonnet 5.5（本批文件改寫；治理語意高風險時由 AI2 另裁） |
| 14 | recommended Effort | Medium |
| 15 | last checkpoint timestamp | 以 LIVE 為準（不寫死時間戳） |

## 現行階段

日常調度依 PROJECT_RULES 36.6 五級優先序與動態五線；P0 文件真取代（W-GOV、W-SSOT、W-PROD）已合併，R18 殘餘已全數合併，現行工作見第 4 欄。第五階段（歷史 PR／分支／Actions 清理）延後到正式交付後（客戶 c7459079324）。其後以 #1199 最新 `AI2｜` 指示為準。

現行正式產品目標＝R7（客戶核准 c7479212103；載體 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`）；R7 是目標層，不放行任何原保留 Gate。客戶已核准 R6 UI 視覺方向（c7471280909）與 #1422 主題網址、#1426 四個 session 鍵（c7480537551）；兩者實作皆已合併（#1435、#1438），產品驗收未完成（`R7-THEME-URL-1422`、`R7-RETURN-KEYS-1426`）。

客戶 2026-12-07 裁示存證（#1199 c7498997731）：核准 #1447 Copy Gate 字樣；核准 S1 方案 X（僅限 S1，限三組具名守衛更新）；DEDUP-CODE-A1 暫不重做並結案（AI2 c7499050672、D1 c7499174632）。

## 開啟中的 PR

開啟中 PR 以 GitHub LIVE 為準（`gh api 'repos/linchen-20200325/my-stock-dashboard/pulls?state=open&per_page=100'`），本檔不逐項記 QA／CI 進度。僅記有具名 Gate 的 HOLD PR 與一項取代關係：

| PR | Gate |
|---|---|
| #1311 | M5 台灣 PMI；HOLD：權利缺口 6100 |
| #1313 | O-1b 官方大盤開高低收；HOLD：NV，2026-12-07 首跑讀回與 dry-run 證據（`RR1206-PORT-1313`） |
| #1237 | NAS fail-closed；HOLD merge／部署（`RR1206-CARD-3`） |
| #1307 | O-1a 大盤當日資料；維持 open、標 superseded；平台拒關；不列客戶待辦 |

#1431（R7-U1 IA 線框稿）已關閉，由 #1447 承接（c7499557643；D1 核證客戶 c7486662701 九點全由 #1447 承接，留言 7578875859）。

## 待裁與待驗（責任人）

- **Stage F**：B0 維持實際 caller HOLD，不以僅 TWII 代完整母集（GPT c7473634846）；缺口、分母、合法來源沿原解阻。
- **58 原因碼＋19 標籤與空狀態文案**：對照表 `docs/vnext/R7_REASON_CODE_COPY_MAP_2026-12-07.md`；58＋19 依 R7 §10 及 c7479834491 的產品 Copy 裁定，已核範圍不重問；實作、驗收與未結義務（L15 單位等）見 BACKLOG `R7-S10-COPY`／`R7-S10-VALUED-SEGMENT`，未驗不稱完成。本人核准原件與 GPT 審查分列，不升格候選。
- **P0 治理修正**：P0 治理原已驗部分保留；現行管理與驗收方法＝#1199 c7506186266，具名未結義務按原 BACKLOG／PR；治理取代讀法（資訊類型→權威位置、真正取代式修正、五級優先序、資料層持續整理）以 PROJECT_RULES 對應節為準（出處＝客戶 #1199 c7572755395、DEC-243；舊 UI 停用＝DEC-246）；歷史裁示僅定點追溯，不作開工入口。
- **R7 §10 待查證項**：`R7-S10-*`、`R7-ALERT-HYSTERESIS-PARAMS`、`R7-DEGRADE-L1L2-POPULATION`、`R6-PAGENAME-INPAGE-OPEN`（owner 依各列，見 `docs/BACKLOG.md`）。
- **軸級聚合**：`FOURAXIS-AXIS-AGGREGATION-OPEN`。四軸目前無 production producer，四軸值全為未知／資料未取得，不得視為已交付能力（GPT c7482775146）。
- **`DATACONTRACT-CHIPS-TTL-LABEL`**：WAIT；修法需改 95 個守衛 digest／還原鏈（責任 AI2→GPT）。
- **`RIGHTS-TWSTHR-CHIP`**：不新增、不擴大、不外傳、不升格；官方替代接入屬換來源 Gate（本人）。
- **已實作未驗證（產品驗收未完成；合併不等於產品完成）**：S1 #1406 左導覽、S2 #1412 頁名、S3 #1404／#1407 頁底單一 OneBrain 槽（手機實機觸控 NV）；#1425 新標的未點擊零 AI 呼叫守衛（守衛屬測試層，runtime 實測另核）；四軸純計算層／payload／VM（#1381／#1383／#1400／#1401／#1403／#1413／#1416）——限定：四軸限制見上方軸級聚合項。#1422 主題網址與 #1426 跨頁返回的實作已合併，驗收同樣未完成（見上節）。
- **BACKLOG 待裁指標（不展開）**：全 NaN close：現況同合法空表灰態且不顯真值（#1548 釘選），是否另立碼待 GPT（`NUI2-TWII-ALLNAN-CLOSE`）；`DH-LI-OI-FALLBACK-A` 仍為 B，A 須先前置比較與本人 Gate；R7-S10-COPY 未結義務見 BACKLOG 該列。
- **A1–A8 預解阻安排**：`A-PREUNBLOCK-SIX`（安排非結果）。

## HOLD 與具名 Gate（皆未解除）

- **HOLD**：v1.1（Catalyst Radar／Signal Log）；#1237 NAS；Cloud（#1107；被動更新僅限客戶已授權的 PR，不授權主動 deploy／Reboot／production 切換）與 Cloud 部署／runtime；真持股；Sheet／OAuth；Secrets；正式 LINE；付費 AI／Provider／production caller；未核准來源／公式；歷史快照寫入／比較 producer；AI 快取寫入／排程；DEC-185 三支停用 workflows（`update_macro_history`、`update_sector_flow`、`update_macro_forward_test`）；`export_db.yml`；FinMind／Yahoo 衍生值公開顯示與保存；公開 Copy 為客戶保留；桌機 grid（平台拒絕）；R1～R4（NOT RUN）。
- **具名 Gate**：`DG-LIC`／`DG-PIT`／`DG-COV`／`DG-SCOPE`、`I1144-WIRING-GATE`；Level／Delta Strip 新文案與正式 AI 功能仍須另過 Copy／Contract Gate（DEC-225；一般 Copy／Visual 核准人依本人 2026-12-11 授權＝GPT，見 DEC-251 與管理公版 c7506186266 第2點；本人保留項不變）；行內證據／反證 BLK-1～7（`UI2-INLINE-EVIDENCE-BLK-1-7`）未裁，不得自行開工。
- **持股本人操作**：R-02（DEC-230）已由 DEC-233 收口；剩客戶本人操作：10 步已一次提出，之後只需客戶回報步驟 1（部署版本）與步驟 8（畫面狀態字樣）（出處 DEC-233＋#1199 c7448983423；不再重提；AI 不索取、不接收任何 Secrets）。操作步驟文件：`docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md`（W-PROD 改寫為現行操作文件後，本條改指該文件）。Cloud 部署版本 NV，不由 AI 代驗。

## NOT VERIFIED

Streamlit Cloud 實際追蹤分支與是否被動更新、runtime 畫面；手機實機觸控；`NSR-HOSTS`（c7469889761；GPT 判非必要，維持 NV）；Real 場景資料新鮮度（沙箱快取）；branch protection（API 403）；`data_cache/metadata.json` 僅自述資料集最後更新，不是現行健康證明；TWSE 官方日資料首跑讀回（排程讀回 2026-12-08，結果以 #1199 為準）。

## 下一個唯一安全接手點

重做 LIVE GitHub Verification Gate → 依 #1199 AI2 最新工作池留言續行（`39.1`／`36.13`；局部阻塞不是全域停止）→ 按實際產品依賴核承重正文與具名計畫。vnext 現行義務層掃描（A1）與 `UI_VISUAL_FIDELITY_GATE`（C1）按原 Gate 並行驗收，不是產品工作的前置條件；無依賴的合法 READY 不等待。

## 停止條件

超出上述範圍、需動 HOLD 項或解鎖任一 Gate 即停該項（其他無依賴合法任務照行，`36.13`／`37.9` 第 9 點）。Ready／merge 依 `PROJECT_RULES.md` 第 10 節常設授權與 `38.4` A-6／`36.4`（QA／G 角色不 merge；外露字樣與具名守衛變更須客戶核准並雙非作者驗收）。零假資料、missing≠0、proxy≠real 全數適用。
