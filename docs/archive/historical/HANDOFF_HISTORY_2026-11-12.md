# HANDOFF 歷史分冊（2026-11-12 搬入；⛔ 非 handoff、非接手點、非現況）

> **來源**：`docs/HANDOFF.md`（main `a2374b5a`）原 L13–L123、L178–L297、L327–L1400，共三段，**逐字、依原順序**以行切片搬入，未改字、未重排。**搬移日**：2026-11-12。**依據**：客戶 DEC-173 Q1「HANDOFF 歷史段逐字遷入歷史分冊，主檔保留最新有效交接及路徑索引。」與 Q6（逐字搬至 repo 內正式歷史分冊、保留 Git 歷史與可還原路徑）。
> **定位**：本檔只存歷史，**不是**第二份 handoff（`PROJECT_RULES.md` §20.1）；現行接手點、Resume Checkpoint 與仍有效的必讀規則留在 `docs/HANDOFF.md`。文中「本檔最末」「上方」「第 0 節」等相對指涉，一律指搬移前的 `docs/HANDOFF.md`。
> **還原**：各段以 `HANDOFF_HISTORY_SEGMENT` 註解夾住、標原行號；把每段 BEGIN 註解與其後一個空行之後、END 註解之前的行，放回主檔對應 `HANDOFF_HISTORY_INDEX` 區塊（BEGIN 至 END 及其後一個空行）的位置，即逐位元組還原；或 `git show a2374b5a:docs/HANDOFF.md`。

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=a2374b5a lines=13-123 -->

<!-- HANDOFF_ACTIVE_GATE:BEGIN -->
## 先讀這裡｜GitHub Resume Gate（2026-11-07；由 #1047 引入，合併後仍須重新 Gate）

> **唯一用途：** 在長對話／換 Claude 或 ChatGPT session 時，先建立「哪裡能查事實」的**現況入口**。這一段是 `docs/HANDOFF.md` 內的可更新索引，**不是第二套 SSOT、不是永久狀態宣告**。本段**最後更新時**的 main = `9ca5441ec129043747a00b87b56597982cdb4a46`（#1051 merge；更早的建立基準為 `63d55bad`＝#1049）。**下次必須先查 LIVE GitHub**：main 完整 SHA／latest commits+diff、所有 Open/Draft PR head/base/diff/CI/mergeability、required QA/review threads、相關 branch。任何不一致先標記 STALE、修正再派工。**不可只信本段、Handoff 其他歷史章節、聊天摘要或 PR 自述。** 〔已更新（#1055，`5bd4a7ea`）：main 已前進至 `5bd4a7ea`（#1047／#1052／#1053／#1055 已合併）；現行狀態見本檔最末「Safe Handoff（2026-11-07 晚｜New UI2 Batch 3…）」。本段其餘為當時記錄。〕
>
> **更新註記（2026-11-07 晚）**：本入口原寫於 PR #1047（尚未合併）。#1047 已併入最新 main 並改寫過期敘述；**若 #1047 仍未合併，新對話須明確讀 [#1047 的最新 PR head](https://github.com/linchen-20200325/my-stock-dashboard/pull/1047) `docs/HANDOFF.md` 開頭，確認 head／原生 CI 後才可引用**；合併後以 main 為準。其他衝突分支不能取代已合併 main。每次提交都會觸發新的 head CI，舊 head 的 CI 結果**不可沿用**。

### 0. 狀態誤判防止表（每次接手必跑，不可只讀 PR 標題）

> 2026-11-07 使用者指出：對話交接把「頁面已實作」與「新五頁導航未施工」混為一談。**本次重新讀 main 程式核對**，以可執行檔案/路由/真實資料 caller 優先，文件僅說明意圖。此處記錄的是**當時驗證結果**（程式事實取自 `63d55bad` 時點；其後 main 只新增文件與 #1049 的 Python 修復，未改 UI2 路由），不是未來永遠有效的事實。

| 問題 | 先查 live 證據 | 目前可證實的結論（程式事實量測於 main `63d55bad...`；最新 main 見上） | 必須避免的錯誤 |
|---|---|---|---|
| 「頁面完成了嗎？」 | `shared/ui2_contract/pages.py::PAGE_IDS` + `src/ui2/views/__init__.py::VIEWS` + `src/ui2/shell/app.py` | **四頁 Preview 可路由〔已更新（#1055，`5bd4a7ea`）：現為五頁＋頂部兩列導覽，🗂資料頁為 Capability 空殼；原文保留為當時記錄〕**；不等於四頁所有功能/視覺都已完成；W-11 只有第一批 | 只看「線框 Draft」就回答「四頁還沒做」；或把空槽算正式功能 |
| 「五頁與頂部導覽完成了嗎？」 | 同上 + `src/ui2/shell/css.py` 的 `ui2_nav` media rules | **未完成（程式）**；目前手機 Drawer、桌機 rail；方向已由 DEC-146 核准、工程未施工；第五頁僅有文件（#1030 提案、DEC-146＋Gate 文件的核准方向） | 把新方向或 CI 綠的 docs PR 當已部署 〔已更新（2026-11-07 晚，#1055 合併 main `5bd4a7ea`）：**程式已完成**——五頁＋頂部兩列導覽已在 main，Drawer／rail／JS_V4 已退役；見本檔最末 Safe Handoff（Batch 3）。上列文字保留為當時記錄，有意識的更新，不是漏刪〕 |
| 「資料/登入/AI 已接上嗎？」 | `src/services/ui2/real_feed.py`、`src/ui2/shell/app.py` 的 FAKE/Real Preview 分支、實際 OAuth/Sheet/Digest caller + tests | FAKE 預設，Real Preview 有限；不可宣稱完整正式接線 | 有 VM、帳戶占位、OneBrain 卡片就宣稱可用 |
| 「工程修好了嗎？」 | main commit/merged PR + 對應測試/CI；Issue 狀態 | #1049 merged、#1044 closed；cron 資料發布路徑 #1035/#1036/#1037/#1042 merged（真實發布端到端 **NOT VERIFIED**）；#1038 PIT FAIL 仍 Draft、禁止合併（與 cron 發布路徑**獨立**） | 把舊 BACKLOG 的 OPEN 或舊 HANDOFF 的 next action 當新任務 |
| 「可以合併嗎？」 | PR **最新 head** 的 CI/QA、非作者 QA、threads、mergeability、main diff | #1045/#1046 已合併（#1045=`848fd977`、#1046=`08bf2b68`）；#1047 為本文件所屬 PR，合併前仍須最新 head CI＋非作者 QA；#1048 提案已被 DEC-146＋Gate 文件承接（見 §2） | 用作者自驗、舊 head CI、草稿 PR 的綠燈代替 Gate |

**交接格式固定為「可驗證已完成／部分完成／僅規格候選／阻塞／下一個安全動作」五欄**；每項要有 `path::symbol` 或 PR/commit + `main/head SHA`，否則標 `UNVERIFIED`。新對話應先回答「目前哪四頁已在 Code、第五頁為何未完成」，再規劃新 UI，**不得重新設計或重派已合併的四頁**。任何 checkpoint SHA/PR 狀態變動後，上表僅是歷史，必須重新 Gate。不要宣稱能監控剩餘 token 百分比；當出現重複查找、互相矛盾、摘要截斷，先保存 GitHub checkpoint，再主動提供完整新對話提示語。

### 1. 四種不同層次，不得再混淆

| 層次 | 2026-11-07 查證事實（隨 main 改動需重驗） | 憑據 |
|---|---|---|
| **已合併程式** | New UI2 **四個 Preview 頁面** 📊市場／🎯標的／💼持股／👤我的，路由和 VIEWS 均為四頁；手機 ☰ Drawer + JS_V4、桌機固定 rail；不是五頁頂部導覽。| `shared/ui2_contract/pages.py` 的 `PAGE_IDS`、`src/ui2/views/__init__.py::VIEWS`、`src/ui2/shell/app.py::_render_nav`、`src/ui2/shell/css.py`；已合併 PR #998/#1000/#1001/#1019/#1020 〔已更新（2026-11-07 晚，#1055 合併 main `5bd4a7ea`）：**程式已完成**——五頁＋頂部兩列導覽已在 main，Drawer／rail／JS_V4 已退役；見本檔最末 Safe Handoff（Batch 3）。上列文字保留為當時記錄，有意識的更新，不是漏刪〕 |
| **已合併部分完成** | 💼 持股 W-11 **批一版面／欄名／誠實空槽**已合併，不等於持股資料、Risk Cap、Action、正式 Auth/Sheet 接線完成；📊 OneBrain Outlook 仍是未啟用呈現槽，不等於 production OneBrain。 | #1028、`src/ui2/views/hold.py`、`src/ui2/views/market.py` |
| **正式資料／能力接線** | `app_ui2` 當前是 **FAKE 預設**的 Preview；Real-data Preview 唯讀且有限，不是完整 production；正式 OAuth/Active Sheet、資料健康總覽、完整 Evidence→Digest coverage 尚未據此驗證。**已有 UI VM/空槽 ≠ 完整資料能力**。 | `src/ui2/shell/app.py`、`src/services/ui2/real_feed.py`、`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` |
| **新版目標／待施工** | 使用者後來要求 **📊市場／🎯標的／💼持股／👤我的／🗂資料五頁**、**桌機和手機頂部五頁導航**、頂部 Active Sheet、右上帳號、Dark-only。**客戶已於 DEC-146（#1050，main）核准「五頁頂部兩列導覽」視覺方向、不做臨時 B0 五頁抽屜**；但第五頁與頂部導覽**程式尚未進 main、工程未施工、像素／真機驗收未通過**（Gate 文件 `docs/vnext/NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md`）。不得把文件草稿的圖當已實作。 | DEC-146、Gate 文件（#1050）、#1030（使用者方向提案，仍 open）、#1045（DEC-141～145，已合併） 〔已更新（2026-11-07 晚，#1055 合併 main `5bd4a7ea`）：**程式已完成**——五頁＋頂部兩列導覽已在 main，Drawer／rail／JS_V4 已退役；見本檔最末 Safe Handoff（Batch 3）。上列文字保留為當時記錄，有意識的更新，不是漏刪〕 |

**設計衝突處理：** 2026-11-02～04 的四頁抽屜／左 rail 文件，是**現行 Preview 回歸基準／歷史產品版型**；2026-11-06 之後五頁頂部導覽是**後續設計目標**，不是已實作。先以最新客戶裁示＋正式 DEC 與 Active Contract 對照，再通過 Visual Gate 才能改 Code。**#1029** 舊市場／標的線框已關閉且未合併；不能把其 drawer/rail 純文字畫面當五頁施工依據。 〔已更新（#1055）：頂部五頁導覽已進 main；四頁抽屜／rail 文件現僅為歷史，並將由 BACKLOG `NUI2-DOCS-SUPERSEDE-DRAWER-SERIES` 標示被 DEC-146＋#1055 取代（尚未標示）。〕

### 2. 當下 GitHub 物件清單（**時點快照，永遠須重取**；更新於 main `9ca5441e`） 〔已更新（#1055，`5bd4a7ea`）：main 已前進至 `5bd4a7ea`（#1047／#1052／#1053／#1055 已合併）；現行狀態見本檔最末「Safe Handoff（2026-11-07 晚｜New UI2 Batch 3…）」。本段其餘為當時記錄。〕

| 物件 | 這次查到的狀態 | 不能誤判為 |
|---|---|---|
| **#1049／#1044** | #1049 squash **merged** main `63d55badad8dea1b4de767afbd20d31314d46be8`；Issue #1044 **closed**，pandas object float 精確驗證已交付 | **不得再次派 #1044**；不等於 #1038 PIT 或並行 append 無鎖已修 |
| **#1045** | **已合併**（squash `848fd977`），DEC-141～145 已在 main | 仍待合併 |
| **#1046** | **已合併**（squash `08bf2b68`），舊四頁／抽屜規格適用性註記 | 現行程式已換五頁 |
| **#1047** | **本文件所屬 PR**，Ready；每次更新後 **head 必然變動，須動態讀 GitHub**，最新 CI／非作者 QA 待重新查；改 BACKLOG／HANDOFF／PROJECT_STATE 三檔 | 本段已在 main 或上一個 head CI 可沿用 |
| **#1048** | 仍 open（Draft）之 390／1440 頂部五頁**文字候選**；其提案已被 **DEC-146＋Gate 文件（#1050）承接並取代**，不再是待裁示項 | 把 #1048 當現行施工依據，或以其 CI success 當 Visual Fidelity PASS |
| **#1050** | **已合併**（squash `67a7cea5`）：DEC-146＋五頁頂部 Gate 文件 | UI 已施工或像素／真機驗收已通過 |
| **#1051** | **已合併**（squash `9ca5441e`）：`docs/handoff/stock_github_checkpoint_2026-11-07.md` 快照；**歷史量測時點（取證 main=`08bf2b68`），不是第二套 SSOT** | 該快照內的 PR 狀態仍為最新 |
| **#1027／#1030／#1034** | 舊版設計／治理 Draft，與共享 BACKLOG/HANDOFF/DECISIONS/PROJECT_RULES 有重疊或衝突；**各自獨特檔未核銷**（#1027 為 Draft；其獨有文件已由 #1053 保存，可依 DEC-147 條件關閉） | 直接依舊 head 合併、刪除或視為正式施工 SSOT |
| **#1038** | 資料 PR Draft（open），**PIT FAIL**：2026-11-05 觀測列之 captured_at = 11/07，部分來源 as_of = 11/06；目前**NO MERGE** | CI 綠＝當時已可用的投資訊號／合法回測 |
| **#1041／#1042／#1043** | 已合併：讀取 Fail-Closed、Parquet 原子寫入、遺留隱藏 `.tmp` ignore 防護 | 三項仍待第一次施工 |
| **#1035／#1036／#1037／#1042** | cron 資料發布路徑相關 PR **均已合併**；**真實發布端到端結果 NOT VERIFIED**（只驗了 PR 合併事實，未驗排程實跑產出）；與 #1038 PIT 阻塞**獨立**，不可互相替代 | 發布已端到端驗證，或 #1038 因此可合併 |
| **main CI** | 更新時未對最新 main 逐一查 post-merge workflow run（`63d55bad` 當輪亦曾**未找到**對應 run）；#1049 的 PR head 五項 CI success。 | 把 PR head CI success 寫成 main post-merge success |

### 3. 唯一安全接手工作與分工（2026-11-07 晚更新；舊版「補 QA 合併 #1045/#1046」「三案比較」已完成或失效）

1. **ChatGPT（非 Code）**：先重新取 GitHub Gate。#1045／#1046 已合併；**#1047（本文件）** 合併前須最新 head CI＋非作者 QA，不得以作者自驗代替。再逐檔核銷舊 Draft：#1030／#1027 獨有文件已由 #1053（`71ac2889`）保存、可依 DEC-147 條件關閉；#1034 的 PROJECT_RULES §0.4／§32／§33 抽取與重編號尚未做；#1048 已被 DEC-146＋Gate 文件承接、可關閉；不要增加重複收斂 PR。 〔已更新（#1055，`5bd4a7ea`）：main 已前進至 `5bd4a7ea`（#1047／#1052／#1053／#1055 已合併）；現行狀態見本檔最末「Safe Handoff（2026-11-07 晚｜New UI2 Batch 3…）」。本段其餘為當時記錄。〕
2. **產品視覺決策已完成**：DEC-146 核准「五頁頂部兩列導覽」方向、**不做臨時 B0 五頁抽屜**；三案比較已不需要。手機 390 的 existing stale/unavailable first-screen nav margin 最低 **162.5px**（距 ≥160px 約 2.5px）仍是施工風險，須以真瀏覽器量測證實不退化；不得放寬門檻或刪 JS_V4／focus／a11y／viewport regression。 〔已更新（#1055，`5bd4a7ea`）：162.5px 風險已以真 Chromium 量測解除——FAKE unavailable 最小首屏餘裕 169.4px、Real 175.8px（見最末 Batch 3 Safe Handoff）；JS_V4 已依零 JS 守衛＋原生鍵盤測試等價取代而退役，非「擅刪」。〕
3. **Claude Code（只做真 Code）**：**五頁 UI2 工程尚未啟動**。施工須依 #1050 已入 main 的 Gate 文件（`docs/vnext/NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md`）最小批、同批交付完整可測的頂部導覽、未通過安全 Gate 不得合併；與 ChatGPT 文件 PR 勿改同檔。#1049／#1044 已結束、不可重做。（**DEC-147 分工更新已由 #1052（`d709d87b`）合併生效**：Claude Code 負責 CODE 施工、獨立 QA、CI、PR Merge、Branch 清理（有條件，DEC-012）、正式治理文件同步；ChatGPT 負責產品規劃／UI-UX／架構／投資語意／需求／Decision Gate。） 〔已更新（#1055，`5bd4a7ea`）：**五頁 UI2 工程已完成並合併**；本點「尚未啟動」為當時記錄、已過期；下一個唯一安全動作見最末 Batch 3 Safe Handoff。〕
4. **資料及金融語意**：#1038 因 PIT 不合格**禁止合併**（獨立於 cron 發布路徑）；cron 發布路徑 #1035／#1036／#1037／#1042 雖已合併，**真實發布端到端仍 NOT VERIFIED**。完整 Evidence→Decision Digest、正式 Risk Cap／System Action／Auth/Sheet/source/Schema 與缺資料不得填 0 等守衛不因 UI 頁數修改而降低；未驗必標 `NOT VERIFIED`／無法判定。

### 4. 新對話最低成本恢復程序（不讀千行歷史、不依賴聊天）

先讀 **`CLAUDE.md` §-2／§-1.5、`PROCESS.md`、`PROJECT_RULES.md` §1／8／15／23／29／31／32** → 直接讀**本檔最前的本段** → 即時查 main/Open-Draft PR/CI/diff（上表僅索引），必要時讀 PR #1047 等 open PR 的**最新 head**（#1045/#1046/#1050/#1051 已在 main） → 對照 `docs/DECISIONS.md`（正式裁示）、`docs/BACKLOG.md`（未完成）、`docs/PROJECT_STATE.md`（穩定知識）和 New UI2 Active Contract；**只讀與本批有關的段落**，不要讓 250 KB 歷史 HANDOFF 或單一聊天摘要覆蓋程式事實。

**硬停止**：同檔競爭、CI 失敗、非作者 QA 缺、未核准新 Layout/Auth/Source/Schema/投資公式/Risk Cap、不可逆操作；不能將 'pending' 轉為 'done'。**對話超長前先在已有 HANDOFF 頂部此區更新已驗快照／在原 PR 存 Remote checkpoint，再給可複製新對話提示語**。歷史尾部各段是**當時記錄**，任何先前『唯一下一步』都不具有現行優先權。

<!-- HANDOFF_ACTIVE_GATE:END -->

## 最新接手點（2026-11-08｜#1057／#1054／#1059／#1060／~~#1062～#1069~~ #1062～#1072 已合併（#1070 docs、#1071 DEC-150、#1072 Batch A）；#1034／#1038 狀態；就地更新）

> 時點快照，下次接手仍須先重新 GitHub Gate。本段為已驗證事實，未擴寫。

- **#1057 已合併**（main `2ad57f5`）：PROJECT_RULES §0.4 核銷（#1034 部分）。**#1034 維持 Draft、不直接合併**。
- **#1034 殘餘待辦**：(1) DEC-143／144／145 文末仍寫「落盤 #1034／合併前未生效」過期字樣，依 DECISIONS 既有訂正慣例另批；(2) #1034 的 §32（三方案）／§33（巡檢靜默）與 main 現有 §32 撞號，且 main 約第 1038 行已有「3 方案回報」條，須逐句比對後再以 §33／§34 保存；(3) PROJECT_RULES §31 補註「進 main 前屬本 docs PR 待合併」為舊文。
- **#1054**（`auto/data-macro-history`）：~~CI 全綠，**尚未合併**。~~（過期，2026-11-08 更新：**已 squash 合併**，main `a6deab8`，原生 CI 全綠；稽核結論 PASS〔僅檔案語意〕。）已驗：twii_ohlcv 只有 2026-11-06 最後一列 fetched_at 改變、OHLC 值相同、無 OHLC 違規、日期單調唯一，volume 有 34 筆 NaN（既有）；metadata 兩個 FinMind 項 last_error 改為「抓取結果為空」（11-07 週六，無法區分休市與故障）；tw_pmi.json 只換 fetched_at／cached_at，資料實停在 2026-10-01 且 `is_proxy:true`。~~**待查**：下游是否把 fetched_at 當資料新鮮度（違反 missing≠fresh）。~~（已查：未被當資料新鮮度。）**未宣稱發布端到端成功；真實發布端到端與 Cloud 部署仍 NOT VERIFIED，不因合併改為已驗證。**
- **#1038**：維持 **Draft／NO MERGE**。PIT 阻塞：缺逐列來源發布時間；新列 date=11-05 但 inst／li 腿 as_of=11-06；有 `date_source=backfill_from_captured_at` 回填列；需 Decision Gate、逐列來源證據、`load_signals` 壞檔 fail-closed、非作者 QA。
- **#1059 已合併**（BACKLOG 稽核結論與 D1/D2/D3 登記）。
- **D2 已修並合併 #1060**（main `a7ae283`）：`compute_cache_staleness` 對 `as_of>today` 回 `is_stale=True`；6 個新測試、突變驗證、還原鏈（`tests/test_d2_staleness_revert_chain.py` 並接入 p4 鏈）、非作者 QA 兩輪、CI 全綠。**D2 後續（另案）**：(a) 檔頭「`load_tw_pmi_history` 未接線」過期註解被 z40／z63／c1 revert-pair 測試釘死，改註解須同步其還原鏈；(b) `_leg_series`（`load_extreme_risk_legs`）對未來日期同型缺陷未修；(c) 畫面端 `age_days` 負值顯示「距今 -3 天」為外觀問題。
- ~~**D1／D3＝提案，待客戶直接確認**：ChatGPT 建議裁示（D1 以來源觀測日判板塊資金潮汐新鮮度，cron `updated_at` 不可冒充資料日；D3 空抓取分 `NO_NEW_DATA`／`FETCH_FAILED`／`UNDETERMINED` 並要求判定證據）**不是客戶逐字裁示**。正式施工（改資料契約／新鮮度門檻／新增狀態 enum）暫停。~~（2026-11-08 已被取代：客戶已直接核准；有意識的更新，不是漏刪；決策者 客戶）
- **D1／D3＝客戶已於 2026-11-08 核准（DEC-148）**：D1 以可信實際來源觀測日判新鮮度（cron 時間／`fetched_at`／`cached_at`／`metadata.updated_at` 不得冒充資料日；保留 `SECTOR_FLOW_STALE_MAX_CALENDAR_DAYS`）；D3 採 `NO_NEW_DATA`／`FETCH_FAILED`／`UNDETERMINED` 三態（與 freshness 分離）。未授權新來源／改門檻／投資公式／Risk Cap／OneBrain runtime／正式 UI Layout。
- ~~**下一個唯一安全工作**：D1／D3 **唯讀盤點**（呼叫端、來源日期與時間戳欄位、現有狀態 enum），等客戶確認語意；不改程式。~~（2026-11-08 已被取代：客戶已核准 D1／D3；有意識的更新，不是漏刪；決策者 客戶）
~~**下一個唯一安全工作（現行）**：Batch A（D1）→ Batch B（D3）→ Batch C（`fin_trend_score`／`shortage_screener` 資料資格唯讀稽核，不改正式分數）；D1／D3 分開工程 PR；各批 GitHub Gate → 最小施工 → targeted tests → 非作者獨立 QA → 最新 head 原生 CI → squash merge → 文件同步；涉及正式公式／權重／排名資格／Risk Cap 變更須停止走 Decision Gate（DEC-148／DEC-147）。~~（2026-11-08 已被取代：D1 已合併、D3 B1 進行中、Batch C 稽核完成；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））
- **已合併 #1062（DEC-148）、#1063（D1，main `178615e`）**：板塊資金新鮮度改取 `metadata.last_updated` 觀測日，cron `updated_at` 不再冒充資料日，門檻 4 日不變；舊版 `tab_sector_flow.py` 未動（仍顯示執行時間標籤，改動須客戶核准並更新 z60 指紋，待辦）。
- ~~**進行中 #1064（D3 B1，Draft，CI 進行中，勿視為已合併）**~~（2026-11-08 已更新：#1064 已 squash 合併，main `1b337cf`，原生 CI 全綠；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）） **#1064（D3 B1）已合併**。B1 合併後**已知缺口（照 PR #1064 描述，皆屬 B2）**：(1) `FETCH_FAILED` 時 `last_error` 仍寫「抓取結果為空」標記、`calibrate_health_weights.check_inputs_fresh` 仍放行；(2) 例外與缺 token 路徑無 `fetch_outcome`；(3) reader／UI（`macro_cache_reader`、`real_canonical`、`_market_blocks`）仍把空抓取顯示為「上游最近一次抓取失敗」。**發布端到端仍 NOT VERIFIED。** D3 B2（consumer／UI：`macro_cache_reader`、`real_canonical`、`_market_blocks`、`calibrate_health_weights.check_inputs_fresh` 對 `FETCH_FAILED` 不放行）~~待辦~~（2026-11-08 已更新：#1067 已合併，main `fb37488`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））。
- **Batch C 稽核已完成（唯讀，未改任何正式分數；單組 grep、未經第二組驗證，詳見 BACKLOG「NUI2-DATA-D1D3C」段（標題『…稽核結論登記』））**：`fin_trend_score` 缺值回 0.0 仍進加權；單股 Tab（`section_strategy_conclusion.py`）與 AI prompt（`tab_stock.py`）無 `is_trend_scorable` guard；`shortage_screener` 缺值記 0 分、無 coverage 門檻、`to_row()` 缺值與真 0 不可分。（2026-11-08 更新：上述缺口已由 #1067／#1068／#1069 處理，見下方本段末；原文為稽核當時記錄。）
- ~~**下一個唯一安全工作（現行）**：#1064 合併後 B2 設計（先盤點 consumer、提最小方案與負測）~~（2026-11-08 已更新：#1064 已 squash 合併，main `1b337cf`，原生 CI 全綠；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））~~**下一個唯一安全工作（現行）**：B2 設計（先盤點 consumer、提最小方案與負測；若需改下游契約走新 Decision Gate）；其後排序 Batch C「純技術錯誤」修復（單股 Tab／AI prompt 套用既有 `is_trend_scorable`；`to_row` additive 欄位須先查 forward_test 凍結 schema）。**需客戶裁示**：Batch C 涉及公式／權重／排名資格的項目（半缺不重配權、空快照算證據、無 coverage 門檻、全缺仍入榜）。~~（2026-11-08 已被取代：客戶第二直接裁示 DEC-149 核准財報／缺貨方向；有意識的更新，不是漏刪；決策者 客戶）
- **客戶第二直接裁示（2026-11-08，DEC-149）**：財報 `fin_trend_score` **維持月營收 65%／季財報 35% 原始權重、不重配**，必要資料不足不得產生正式雙頻率綜合評級，兩腿足夠且合法時維持現有計算；缺貨排名採**至少兩項有效、獨立證據**的資格方向，**四項全缺排除正式排名但保留可回查的「無法評估」診斷**；證據不完整的強缺貨訊號**先研究降級或封頂**，正式門檻須經歷史案例與負測驗證。**尚未裁定**：具體封頂級別／分數（「研究降級或封頂」**不得解讀為已核准封頂分數**）、有效／獨立定義細節（若無法由既有正式定義判定）、資料充分門檻例外、新計分權重、重大排序策略。未授權 Risk Cap／投資門檻／新資料來源／UI2 Layout·Auth·Sheet·OneBrain runtime／付費不可逆；D1／D3 仍受 DEC-148 拘束。
- ~~**下一個唯一安全工作（現行，DEC-149）**：**D3 B2 消費端一致性**（先盤點 consumer、提最小方案與負測）；其後依序 **財報缺值資格修復**（優先重用 `is_trend_scorable`，不改正式公式與權重）→ **缺貨資格 Gate**（Phase 3A 證據與歷史案例比較；Phase 3B 僅限已核准的安全修正）。每批獨立 PR＋非作者 QA＋最新 head 原生 CI＋squash merge＋文件同步；涉及未裁定項（封頂分數、新權重、門檻例外等）須停止走 Decision Gate。本裁示目前僅 docs，三批均未施工。~~（2026-11-08 已被取代：三批已 squash 合併：#1067（D3 B2，main `fb37488`）、#1068（財報缺值資格，main `db82a20`）、#1069（缺貨 Phase 3B，main `234c5f4`），皆最新 head 原生 CI 全綠、各有非作者 QA；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））
- **DEC-149 三批已全部合併（2026-11-08；皆最新 head 原生 CI 全綠、各有非作者 QA；發布端到端仍 NOT VERIFIED）**：(a) **#1067（D3 B2，main `fb37488`）**：新 L0 `shared/upstream_state.py`；`check_inputs_fresh` 只放行無問題或 `NO_NEW_DATA` 且仍檢查 freshness。⚠️ 營運注意：已提交 metadata 的 finmind_inst／margin／m1m2／tw_pmi 標記無 `fetch_outcome` → 判 `UNDETERMINED`，`calibrate_health_weights`（每季 1 日 UTC 10:00 workflow）會被擋，直到下次 Update Macro History 寫入 `fetch_outcome`。(b) **#1068（財報缺值資格，main `db82a20`）**：單股 Tab／AI prompt 資格走 `scorability`，不可評分不顯示『中性 +0.00』；65/35 公式權重未動；空 dict 快照不算季證據；z60 指紋依 docstring 更新。(c) **#1069（缺貨 Phase 3B，main `234c5f4`）**：`n_signals_ok`／`c1_ok`～`c4_ok`／`miss_reason` additive；四項全缺重用 `TIER_INSUFFICIENT` 不進正式排名，`include_na=True` 可查診斷；分數與 `n_ok>0` 的 tier 零變動（6000 檔隨機對照）。（#1065、#1066〔DEC-149〕亦已 squash 合併。）
- ~~**待客戶裁示（詳見 BACKLOG `NUI2-FIN-CHANGE-QUALIFICATION`／`NUI2-SHORTAGE-VERIFIED-EVIDENCE` 列，不新增 ID）**~~（2026-11-08 部分被 DEC-150 取代：(1)～(6) 方向已核准，(3)(4) 具體定義與固定封頂、(7) 仍待驗證；舊字保留，有意識的更新，不是漏刪；決策者 客戶）：~~(1) 財報單腿是否屬『必要資料不足』（現況保留該腿原分數、不重配、註明非完整評級）~~（已由 DEC-150 取代：客戶已核准方向）；~~(2) 空 dict 規則使部分舊判可評分列變不可評分，影響組合 Tab ⚪ 計數與排序（方向保守）~~（已由 DEC-150 取代：客戶已核准方向）；~~(3) 缺貨『至少兩項有效獨立』正式定義（資料集級或欄位級）與是否施工——僅影響『不明顯』尾端，⚠️ 單組 180 組合枚舉＋讀碼，未經第二組複驗~~（見 DEC-150：方向已核准；具體准入條件／有效獨立正式定義仍待驗證、須停手）；~~(4) 強缺貨封頂級別／分數（研究候選，非建議分數）~~（見 DEC-150：方向已核准；固定封頂仍未核准、須停手）；~~(5) C4 valid 壓縮 None 疑義（計分語意）~~（已由 DEC-150 取代：客戶已核准方向，見 DEC-150）；~~(6) 『無法評估』檔數僅 CLI `include_na=True` 可查，L3 scan meta／UI 未顯示（需 UI 範圍裁示）~~（已由 DEC-150 取代：客戶已核准方向，見 DEC-150）；(7) 歷史案例 NOT VERIFIED（`picks.parquet` 僅 5 期 100 列，無缺貨分數與結果報酬）。 📌 **2026-11-08 更新（DEC-150）**：(1)(2)(5)(6) 客戶已核准方向、(3)(4) 方向已核准但具體准入條件／固定封頂仍待，(7) 仍 NOT VERIFIED；見下方客戶第三直接裁示；有意識的更新，不是漏刪；決策者 客戶；DEC-150。
- **其他待辦（建議級，無客戶指派不動，§-1）**：舊版 `tab_sector_flow.py` 仍顯示執行時間標籤（改須客戶核准並更新 z60 指紋）；財報建議項（補『最新一對空、前一對有效』邊緣測試、組合 Tab 警語文案微調、`fin_health_diff` 例外退回舊判定小漏洞）；D2 後續（檔頭過期註解、`_leg_series` 同型未來日期缺陷、`age_days` 負值顯示）；`macro_cache_reader` B2 後 calibrate 營運注意。
- **客戶第三直接裁示（2026-11-08，DEC-150）**：上列待裁示 (1)(2)(5)(6) 及 (3)(4) 的**方向**已核准——財報缺任一必要腿不產正式綜合評級（65/35 不變、不重配；合法分項可顯示並明示非完整評級；資料完整且真 0 仍為中性；單股／組合／AI 資格一致）；接受空快照資料資格修正造成的排序／計數變化（留前後差異證據）；缺貨證據資格方向＝資料品質＋不同經濟機制＋日期／來源雙重驗證，具體准入條件先驗證；強缺貨缺證據留研究清單、不立即訂固定封頂；C4 缺月份不得認連續加速（`[20,None,40]` 不算連續加速，亦不得未驗證就當負成長）；在既有相關畫面揭露無法評估檔數（不新增獨立頁；分母與互斥分類須先定義；未取得分母不得顯示 0；不得繞過 Layout Gate）。**仍待驗證／須停手**：有效／獨立證據正式定義與證據矩陣、獨立性權重或相關係數門檻、固定封頂（含『3 項有效＝降為中度』）、C4 月份日期契約（producer 無可信月分識別須先提最小資料契約方案）、有效月營收／有效季財報的期間與完整度門檻、揭露分母與分類、歷史案例（NOT VERIFIED）；新權重／數值閾值／新來源／正式 Layout／Risk Cap／OneBrain runtime／OAuth·Sheet 均未授權。~~DEC-150 目前僅 docs，尚未施工。~~（2026-11-08 已更新：Batch A 已合併 #1072，其餘批次見下；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））
- **營運驗證（不新增 ID）**：`calibrate_health_weights` 在下次 Update Macro History 寫入 `fetch_outcome` 前會被 #1067 的 `check_inputs_fresh` 擋下；排程 `'0 10 1 1,4,7,10 *'`（UTC）＝**下次 2027-01-01 UTC 10:00**。改以無寫入的 dry-run／fixture 驗證，**不改排程**（詳見 BACKLOG D3 B2 列後『營運驗證』段）。
~~**下一個唯一安全工作（現行，2026-11-08）**：**等客戶裁示上列項目**；在此之前可做的唯讀工作僅限盤點。#1038 維持 **Draft／PIT NO MERGE**；#1034 維持 **Draft**；三個歷史分支保留。~~（2026-11-08 已被取代：客戶第三直接裁示 DEC-150 已核准上列項目的方向；有意識的更新，不是漏刪；決策者 客戶；DEC-150）
~~**下一個唯一安全工作（現行，2026-11-08，DEC-150）**：**Batch A 財報缺腿一致性**（先重新 GitHub Gate；單股／組合／AI 資格一致、缺任一必要腿不產正式綜合評級、合法分項可顯示並明示非完整評級、65/35 與公式不動；未核准數值或重大公式變更須停手）；其後 Batch B1 C4 連續月份 → B2／B3 缺貨證據資格與研究分流 → C 畫面揭露。每批獨立 PR＋非作者 QA＋最新 head 原生 CI＋squash merge＋文件同步（DEC-147）。#1038 維持 **Draft／PIT NO MERGE**；#1034 維持 **Draft**；三個歷史分支保留。~~（2026-11-08 已更新：Batch A 已合併 #1072（main `438dd7b`）；B1 調查結論＝停手進 Decision Gate；B2／B3 研究完成（唯讀）；Batch C 阻塞；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-150）
- **DEC-150 本批結果（2026-11-08；已驗事實，詳見 BACKLOG『NUI2-DATA-D1D3C』段『DEC-150 本批結果』(1)~(6)；不新增 ID）**：
  - **Batch A 已合併 #1072（main `438dd7b`）**：`is_trend_scorable` OR→AND，缺任一必要腿不產正式綜合評級（單股橫幅／組合主表與逐檔細節 expander／AI prompt 三處 parity；兩腿完整時 `trend_prompt_line` 逐字不變；真 0 完整仍中性）；公式／65-35／`TREND_MIN_*` 未動；`fin_trend_score.py` 僅 `except` 內加 `diff_failed` 旗標（**新增的保守資格判定，待客戶確認**）；合成 fixture 可評分 12/14→9/14→2/14（非績效）；被改既有測試預期值依裁示翻轉。月腿有效門檻 `TREND_MIN_REVENUE_MONTHS=1` 而公式用近 3 月，既有定義未動，建議客戶確認是否提高。
  - **Batch B1（C4 缺月）＝停手，進 Decision Gate**：`compute_yoy_mom` 取 df 最後 3 列、輸出無月份鍵，fetcher 對缺月 `dropna`，`None`≠該月缺失；`[20,30,40]`／`[20,None,40]`／`[20,30,None]`／`[None,30,40]` 全得 20 分。最小資料契約方案（`yoy_months`＋`yoy_last3_contiguous`，additive）與客戶四問 (a)~(d) 見 BACKLOG；**未施工**。
  - **Batch B2／B3 研究（唯讀，未改程式）**：證據矩陣、三方案量化（A 失去 0 強 0 中 15 不明顯；B 6 中 33 不明顯；C 19 中 79 不明顯；479 組合成行為層枚舉，非績效）、研究清單選項 (1)(2)(3) 與必須停手項見 BACKLOG。⚠️ 單組讀碼＋合成枚舉，未經第二組複驗；歷史報酬 NOT VERIFIED。總管推薦 A 為底，待客戶裁示。
  - **Batch C 阻塞（未施工）**：分母與分類未穩定（依賴上列裁示）、UI Gate 須先出線框；分母建議＝正式可排名＋研究候選＋無法評估（互斥），未取得分母不得顯示 0。
  - **營運 dry-run（無寫入）**：`calibrate_health_weights` 已提交 metadata 下 `finmind_inst`／`finmind_m1m2` 因缺 `fetch_outcome` 判 `UNDETERMINED` 被擋，`twii_ohlcv` 放行；三態矩陣與自然恢復皆驗證；持續阻塞屬保守擋下、不是閘門 bug。下次排程 2027-01-01 UTC 10:00；UMH 走資料分支＋PR（不自動合併），須人工合併當日資料 PR 才讓 main metadata 帶 `fetch_outcome`；calibrate 的 Commit proposal 直接 `git push` 可能被 branch protection 擋（未驗證實況）。不動閘門；調整時序／改開 PR／放寬 `UNDETERMINED` 需客戶裁示（不建議放寬）。
~~- **下一個唯一安全工作（現行，2026-11-08，DEC-150）**：**等客戶裁示**——財報月腿有效門檻是否提高與 `diff_failed` 保守判定確認；C4 資料契約 (a)~(d)；缺貨『有效＝c_ok 資料存在』確認（A 案）、獨立性定義、研究清單選項 (1)(2)(3)、`cl_na` 區分『無科目』與『未公布』、新鮮度閘；Batch C 畫面揭露分母與線框；calibrate 時序／push 流程。**其間可做的僅限唯讀盤點**；B1／B2／B3／C 均不施工。#1038 維持 **Draft／PIT NO MERGE**；#1034 維持 **Draft**；三個歷史分支保留。下個 session 先重新 GitHub Gate。~~（2026-11-08 已被部分取代：客戶第四直接裁示 DEC-151 核准 C4 方向；有意識的更新，不是漏刪；決策者 客戶；DEC-151）
- **客戶第四直接裁示（2026-11-08，DEC-151；僅 docs，尚未施工）**：C4 採**最近三個完整且已達可信公告時點的日曆月**、**可信月份鍵**（不從列表位置推測）、**保留缺值位置與缺值原因**（固定三個位置）；不連續／不可驗證／連續性證據不足不得發『逐月加速』；有可信部分月份證據可沿用既有『部分達標』規則（須符合原有條件）；無充分證據標資料不足、不能用 0 假裝已評分；不得自創月份、公告日期、營收、基期或 YoY。五項（連續性／各月真實觀測／去年同月基期／YoY 可合法計算／公告時點）分開判定；不得用 `fetched_at` 當公告日、不得用目前日期推斷已發布；公告日期證據無法驗證標『日期資格 NOT VERIFIED』並阻擋強連續訊號，需新來源或新口徑即停手進 Decision Gate。未授權：新權重／新數值閾值／改 C1～C3／固定強缺貨封頂／新獨立性公式／Risk Cap／OneBrain runtime／新來源·API／新 UI Layout／改正式排程或繞過資料發布 Gate／改動 PIT 或覆寫歷史紀錄。BACKLOG『NUI2-DATA-D1D3C』段 B1 的 (a)~(d) 已就地更新。
~~**下一個唯一安全工作（現行，2026-11-08，DEC-151）**：**C4 Batch A 月份契約**（先重新 GitHub Gate；producer additive 欄位，預設推薦方案 B：月營收計算層傳遞可信月份與缺值證據、C4 驗證；負測含 `[20,30,40]`／`[20,None,40]`／`[20,30,None]`／`[None,30,40]`／缺整列月份）→ Batch B C4 評分修復 → Batch C 整合驗收；每批獨立 PR＋非作者 QA（作者≠QA）＋最新 head 原生 CI＋squash merge＋文件同步（DEC-147）。**仍待驗證**：公告時點證據。其餘 DEC-150 待裁示項（財報月腿門檻／`diff_failed`、缺貨 A 案確認·獨立性定義·研究清單選項·`cl_na`·新鮮度閘、畫面揭露分母與線框、calibrate 時序）不變，B2／B3 與畫面揭露 Batch C 均不施工。#1038 維持 **Draft／PIT NO MERGE**；#1034 維持 **Draft**；三個歷史分支保留。下個 session 先重新 GitHub Gate。~~（2026-11-08 已更新：Batch A 已 squash 合併 #1075〔`228e976`〕、Batch B 已 squash 合併 #1076〔`556b335`〕，兩者最新 head 原生 CI 全綠、各有非作者 QA；Batch C 整合驗證進行中，見 DEC-152；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-152）
- **最新接手點（現行，2026-11-08，DEC-152）**：main `556b335`；**#1075（C4 Batch A，`228e976`）、#1076（C4 Batch B，`556b335`）已合併**（原生 CI 全綠、非作者 QA）。~~**進行中／下一個唯一安全接手點**：**C4-D（plumbing）**——以既有 `revenue_year`／`revenue_month` 傳遞可信月份鍵（全市場批次路徑最小 schema 擴充、回溯相容，不信任 `date`、不憑空補月份）與 **Batch C 整合驗證**（進行中，結果待補）；最多三項安全工作同時進行，先重新 GitHub Gate。~~（2026-11-08 已被下一則『接手點更新（DEC-152；Batch C 完成、C4-D 實作完成待 QA）』取代：Batch C 已完成，C4-D 已實作待 QA；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-152）**重要**：全市場 STRONG 暫為 0 僅是 fail-closed 過渡，真實資料驗證前**不得宣稱已恢復**（合成 3000 檔 seed 20261108：STRONG 963→0，不代表真實比例）。**C4-D-real＝blocked**：需合法 FinMind token 環境取少量真實樣本確認欄位語意／日期完整性／公告時點資格；本環境無 token，FinMind 官方欄位證據僅客戶轉述、NOT VERIFIED；是否授權 `request_credential` 待客戶決定。**開啟 PR**：#1038 維持 **Draft／PIT NO MERGE**；#1034 維持 **Draft**；三個歷史分支保留。**客戶裁示（DEC-152）**：半邊批次失敗維持現況、不另開市場隔離施工。**禁止**：新權重／門檻／封頂分數／新排名例外、改 C1～C3、新獨立性公式、Risk Cap、OneBrain runtime、新來源／API、UI 版面、改排程、PIT 改動、虛構公告日。**待客戶事項（原樣保留未決）**：財報月腿門檻／`diff_failed`、缺貨『有效＝c_ok』確認·獨立性定義·研究清單選項·`cl_na`·新鮮度閘、畫面揭露分母與線框、calibrate 時序、是否授權取 FinMind 樣本。
- **接手點更新（2026-11-08，DEC-152；Batch C 完成、C4-D 實作完成待 QA）**：Batch C 整合驗證（唯讀、單組、無第二組、沙箱無 FinMind）已完成，結論與 7 項發現見 BACKLOG `NUI2-C4` 補註。~~**C4-D 已實作（commit `a958849`，branch `c4d-local`，與本文件同一 PR），尚未經非作者 QA／CI／merge，不得視為已合併。**~~（2026-11-08 已更新：C4-D 非作者 QA 通過（無必修），待 PR／CI／merge；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-152）**C4-D 已實作（`a958849`，`c4d-local`）且非作者 QA 通過（無必修；7 突變轉紅、1 存活已補測試），~~待 PR／CI／merge，不得視為已合併。~~（2026-11-08 已更新：C4-D 已由 #1077 squash 合併（main `c5846b7`）；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；#1077）****下一個唯一安全接手點**：C4-D 合併後，等客戶裁示 (1) 取 FinMind 真實樣本的 token／取樣方式（是否授權 `request_credential`），(2) 發現 #1「缺貨缺值在綜合排序／徽章被當 0」（Decision Gate，AI 不得自改）。**不得宣稱全市場 STRONG 已恢復**（`BATCH_SOURCE_MONTH_KEY_VERIFIED=False`，STRONG 恆 0）。#1038 仍 Draft／PIT NO MERGE；#1034 仍 Draft。
- ~~**Decision Gate 候選（待客戶裁示，AI 不自改）**~~（2026-11-08 已於 DEC-153 裁示（方向 B），見 NUI2-DEC153；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-153）：C4-D 後單股『date≠ym、ym 齊全』由 FAIL_CLOSED(0 分) 變最高 STEADY(12)／PARTIAL（仍無 STRONG），STEADY 連續性建立在未驗證 ym；QA 建議 `verified=False` 時最多 PARTIAL，但會同時改動既有 date-only 行為。護欄靠 caller 傳 `source_month_key_verified`（預設 True）、非結構性阻擋。詳見 BACKLOG `NUI2-C4`。
- 狀態：三個歷史分支保留；#1038 維持 **Draft／NO MERGE**；#1034 維持 **Draft**。
- 三個歷史分支全部保留（見 BACKLOG `NUI2-BRANCH-RETENTION-1107`）。


> **用途**：~~只寫「現在在哪、最近完成、blocker／Decision Required、下一安全接手點」，並指向其他三檔。~~ 短版交接：只寫 current active work、blocker、next safe point、必要的 main／PR／CI 狀態，並指向其他四檔（2026-10-22 更新，有意識的變更，不是漏刪，決策者 客戶；DEC-068）。**不是完成證明**（`PROJECT_RULES.md` 第 1.3 節）；接手時先依第 5 節重查 GitHub。
> 本檔由 Constitution v1.0 治理 PR #864 建立（DEC-016）；~~本版隨 DEC-054（`CV1-DR-01` 裁示）治理 PR 一起合併（分支 `claude/stock-cv1-dr01`）。~~ ~~本版隨 `CV1-FU-01`（S1-6 合規指南對齊 DEC-054）PR 一起合併（分支 `claude/stock-cv1-fu01`；2026-10-16 更新）。~~ ~~**本版由對話收尾同步 PR 更新**（分支 `claude/stock-close-sync`；2026-10-17，客戶 2026-10-17T01:31Z「對話結束完整性檢查」；純文件同步）。最後一個功能／治理合併為 #866；本同步 PR 合併後 main 會前進，cron 亦會推進 tip —— **main tip 以 GitHub 為準**。~~ ~~**本版隨 #868（VN-00 Blueprint 批）合併**（分支 `claude/investment-inbox-product-design-m1lu7v`；2026-10-17，DEC-057；文件批，無產品 code）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~ ~~**本版隨 `BP-ERR-01` 第 4 輪文件修正 PR 合併**（同分支名，已重置到 main `f7c60cae` 後重做；2026-10-17，客戶授權，DEC-058；文件批，無產品 code）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~ ~~**本版隨 vNext 0.9 第一安全修復批（`SEC-1`）＋治理同步（DEC-060、`BP-ERR-01` 結案）PR 合併**（同分支名，已重置到 main `15bc173e` 後重做；2026-10-17，客戶授權）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~ ~~**本版隨 #870 後的收尾同步 PR 合併**（同分支名，基於 main `7b803b4f`；2026-10-18；docs-only：`SEC-1` 結案登記、DEC-059／DEC-060 狀態補證據）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#871 已合併，`d3425a91`；2026-10-18 更新）~~**本版隨 vNext 0.9 第二批地基修復 PR 合併**（同分支名 `claude/investment-inbox-product-design-m1lu7v`，基於 main `d3425a91`；2026-10-18，客戶指派；產品 code commit `98118b3f`、`a6e500b2` ＋本文件同步）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#872 已合併，`c41ee3fb`；2026-10-18 更新）~~**本版隨 #872 後的收尾同步 PR 合併**（同分支名，基於 main `c41ee3fb`；2026-10-18；docs-only：`UIA-01`／`UIA-02`／`UIA-07` 結案登記）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#873 已合併，`6e71ec60`；其後 #874 `5cec364e` 合併 DEC-061）~~**本版隨 vNext 1.0 Decision Gate 收斂批 PR 合併**（同分支名，基於 main `5cec364e`；2026-10-18，客戶指派；docs-only，研究整理、不施工）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#875 已合併，其後 #876～#878；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版隨 `1.0-B2` 登入持續性 PR 合併**（同分支名 `claude/investment-inbox-product-design-m1lu7v`，基於 main `4a576b19`；2026-10-19；產品 code commits `23596359`、`1d169927`、`e7c2cba7`、`efd3d369` ＋本文件同步）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#879 已合併；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版隨 `1.0-B2` 收尾同步 docs PR 合併**（同分支名，基於 main `cef52c2e`；2026-10-19；docs-only）；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#880 已合併，`4ce2930b`；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版隨 `1.0-B3` `VN1-STORE` 研究 docs 批**（同分支名，基於 main `4ce2930b`；2026-10-19；docs-only，只研究、不實作）；PR 未開；合併後 main SHA 以 GitHub 為準。~~（#881 已合併，`8c4722f4`；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版隨 `VN1-STORE` 最小 PoC PR 合併**（同分支名 `claude/investment-inbox-product-design-m1lu7v`，基於 main `8c4722f4`；2026-10-19，DEC-063 授權；PoC code commits `f236507f`、`3edc0872` ＋文件 `402220d8` ＋本複稽核文件修正）；PR 待開；合併後 main SHA 以 GitHub 為準，cron 亦會推進 tip。~~（#882 已合併，`a45c7405`；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版為 `VN1-STORE` PoC 收尾同步**（同分支名，基於 main `a45c7405`；2026-10-19；docs-only；未開 PR）。~~（#883 已合併，`72a970a6`；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版為 `VN1-STORE` 憑證規格 docs 批**（同分支名，基於 main `72a970a6`；2026-10-19；docs-only，DEC-064）；合併後 main SHA 以 GitHub 為準。~~（#884 已合併，`a6eaf72c`；2026-10-19 更新，有意識的變更，不是漏刪）~~**本版為 `VN1-STORE` 客戶 GCP 手動設定回報＋驗證結果＋G3 調查結果的事實同步 docs 批**（分支 `claude/jolly-mccarthy-sonbl8`，基於 main `a6a2819c`；2026-10-19；docs-only，無 code／workflow／政策變更）；合併後 main SHA 以 GitHub 為準。~~（其後 #886～#889 已合併；2026-10-20 更新，有意識的變更，不是漏刪）~~**本版隨 `VN1-STORE` Production Wiring 批一起合併**（分支 `claude/jolly-mccarthy-sonbl8`，基於 main `3f4bfbc7`；2026-10-20；code commits `67701562`、`ef905cf0`＋本文件同步）；合併後 main SHA 以 GitHub 為準。~~（#890 已合併，`56904662`；2026-10-20 更新，有意識的變更，不是漏刪）~~**本版隨 `VN1-STORE` Pre-Hardening 批**（分支 `claude/jolly-mccarthy-sonbl8`，重置到 main `56904662` 後重做；2026-10-20；code＋本文件同步；未開 PR）；合併後 main SHA 以 GitHub 為準。~~（#891 已合併，`49009687`；2026-10-20 更新，有意識的變更，不是漏刪）~~**本版隨 `VN1-STORE` 空白分頁讀取修正**（分支 `claude/jolly-mccarthy-sonbl8`，重置到 main `49009687` 後重做；2026-10-20；code＋本文件同步；未開 PR）；合併後 main SHA 以 GitHub 為準。~~（#892 已合併，`35f67c0c`；2026-10-20 更新，有意識的變更，不是漏刪）~~**本版為 `VN1-STORE` Production Gate 盤點與客戶裁示固化（DEC-066）＋#892／reader smoke 同步**（分支 `claude/jolly-mccarthy-sonbl8`，重置到 main `574ac784` 後重做；2026-10-20；docs-only＋workflow 一行註解，零行為變更；未開 PR）；合併後 main SHA 以 GitHub 為準。~~（#893 已合併，`8995729d`；2026-10-21 更新，有意識的變更，不是漏刪）**本版隨 `VN1-STORE` Environment wiring 批**（DEC-066 C Step 2；分支 `claude/jolly-mccarthy-sonbl8`，重置到 main `8995729d` 後重做；2026-10-21；workflow 一行 `environment:`＋註解、測試守衛、本文件同步；~~未開 PR~~ PR #894（2026-10-21 更新，有意識的變更，不是漏刪））；合併後 main SHA 以 GitHub 為準。
> **完整歷史**：分支 `claude/stock-dashboard-handoff-g9dtm0` 的 `HANDOFF.md`（`1510f3f0`，約 5150 行；**未刪除**；其 current-state 行寫 main＝`fa26914b`，已過期、不含 #863）。本檔不搬歷史。

<!-- HANDOFF_HISTORY_SEGMENT:END lines=13-123 -->

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=a2374b5a lines=178-297 -->

> ### 📌 2026-10-30 站殼間距 D7=B 施工補註（~~現行；**與上表衝突處以本段為準**~~ 已過時：D7=B 已隨 **#981 合併**（main `15071a47`），現行見下方 DEC-117 段（2026-10-30 有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕，依客戶 D7=B 裁示 DEC-116；上表各欄原文保留）
>
> | 欄位 | 現行 |
> |---|---|
> | current task／batch | **Phase 3 站殼間距 D7=B 已施工（本地 commit，未 push／未開 PR，待總管複驗＋獨立 QA）**；Phase 3 其餘步驟 1～5 已處理 |
> | completed in this batch | `shell_nav4.py::_CSS_TEMPLATE` +2 規則（padding-top 72px＋隱藏 style-only 空容器）；`test_nav1_shell_nav4.py::TestCss` 守衛調整＋3 新守衛（8 mutation 全紅）；`tools/phase3_measure/measure_shell_fix.js`／`measure_jump.js`；前後截圖 `docs/vnext/phase3_shell/`；DEC-116；Measurement §8、Migration Plan §18、Gate §8、PROJECT_STATE、BACKLOG（`P2R-P3-SHELL-SPACING-CUSTOMER-DECISION` 結案、新增 `P2R-P3-SHELL-FLOOR-156-158`） |
> | 實測結論（單組、Streamlit 1.59.2） | 四頁 H2／第一可見內容 y 一律 135.19（原 223.19／207.19）；`?legacy=1` 量測全同、DOM 不含新規則；規則剝除回原值；無新增 layout jump；**未觸發退回方案 C** |
> | tests／CI | 本機：`test_nav1_shell_nav4`／`test_batch_z60`／`test_boot_import_smoke`／`test_nav1_app_routing`／`tests/ui_v2`／`test_uim_revert_chain`／`test_c3_layering_guard` 合計 1234 passed、1 skipped；全量 fast lane（`pytest -q`，預設 not slow，施工後、docs 補寫前跑）35656 passed／0 failed／46 skipped／185 deselected，984 s；docs 補寫後另跑讀治理文件的 4 檔 2940 passed。**CI（Fast checks／Slow tests）尚未跑（未開 PR），以 `gh api` 實查為準**；slow lane 未跑 |
> | 未驗 | 1.56～1.58；真資料載入態；實機／Streamlit Cloud／Safari／Firefox；Visual Fidelity Gate 判定（待獨立 QA）；客戶實機點驗 |
> | unresolved true Stop Gates | **無新 Gate**；既有 open 客戶項不變（見上表） |
> | **下一個唯一安全接手點** | ~~**Phase 4 步驟 0**：以當時 main 重測，出 **📊 市場頁文字線框**（W2、W3、W9）送客戶拍板；**客戶拍板前不得寫 Phase 4 UI code**。（先處理本批的 QA 複驗／PR／CI，再進 Phase 4）~~（已完成：見下方 📌 2026-10-30 Phase 4 步驟 0 補註；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕） |

> ### 📌 2026-10-30 Phase 4 步驟 0 完成補註（~~現行；**與上表衝突處以本段為準**~~ 已由下一段「DEC-117 客戶裁示落盤補註」取代（2026-10-30 有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；上表各欄原文保留）
>
> | 欄位 | 現行 |
> |---|---|
> | current task／batch | **Phase 4 步驟 0 已完成（docs-only，`src/`、`tests/`、`app.py` 0 diff；已 push 至分支 `ccr-c8ef17de-9tw7yt`，PR 待開（QA 修正後開）；main 尚無此接手點，接手點在該分支／後續 PR）**：📊 市場頁現況重測＋能力盤點＋文字線框＋客戶決策表 |
> | completed in this batch | `docs/vnext/PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md`（rev1）；`docs/vnext/phase4_market/baseline/`（量測腳本 `measure_market.js`＋原始 JSON＋第一屏／全頁縮圖）；`docs/vnext/phase4_market/wireframe_preview/`（`compact.py` 真產出的靜態示意＋Q1 三案高度量測）；Migration Plan §19；BACKLOG 狀態與新登 P2；PROJECT_STATE §48 |
> | 實測結論（單組、夾具、Streamlit 1.59.2） | 全頁高 5575／7966；結論句頂端相對 H2 +942／+1802（上限 +200／+260）；第一屏 0 張圖；6 張 350px 原生圖；Hero 桌 641／手機 1402；hover-only 1～2 處；`z60 _BASE_DIGEST` 不涵蓋 views／ui_v2；`page_market.py` 受兩條還原鏈、`_market_blocks.py`／`_ui_kit.py` 無 sha 鏈 |
> | tests／CI | 相關守衛子集本機 1348 passed／1 skipped（單組，不等於 CI）；本批無 production 變更，無需 CI |
> | 未驗 | 真資料態、真冷啟動、floor 1.56（本頁）、手機實機、Streamlit Cloud；線框 §4.5 px 為靜態示意；鏈守衛覆蓋為 regex 粗掃；全部單組、未經第二組驗證 |
> | unresolved true Stop Gates | **客戶決策：Q1～Q8**（見線框 §6；含 W2、W3、W9／`CV1-DR-12`）；既有 open 客戶項不變 |
> | **下一個唯一安全接手點** | **等客戶就 `docs/vnext/PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md` §6 決策表（Q1～Q8）拍板。** 拍板前**禁止**：⛔ 任何 Phase 4 UI code（`page_market.py`、`_market_blocks.py`、`_ui_kit.py`／`compact.py` 的頁面掛載、`app.py`、Phase 4 tests 改寫）；⛔ 把線框「AI 總管推薦」當成已核准；⛔ 提前做 Phase 5～7、W4～W8；⛔ 動 `page_today.py`；⛔ 提高 Streamlit floor。客戶不裁示的題依各題「不裁示預設」（多為維持現況，Phase 4 該區塊不開工）。拍板後：寫 DEC（客戶裁示）→ 同步契約／Plan／BACKLOG → 依 Plan §19.4 與線框 §7.4 施工；動工前 `git fetch` 重確認 main 與鏈守衛；Model×Effort 依 DEC-084／106 開工前核對。 |

> ### 📌 2026-10-30 DEC-117 客戶裁示落盤補註（~~現行；**與上表及上一段衝突處以本段為準**~~ 已由下一段「Phase 4 P4-1 施工後補註」取代（2026-10-30 有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）；有意識的更新，不是漏刪；決策者 客戶（DEC-117）＋AI 總管〔事實更新〕；上表與上一段各欄原文保留）
>
> | 欄位 | 現行 |
> |---|---|
> | main／PR | `origin/main`＝`1af374fb`（#982 Phase 4 步驟 0 線框已合併；上一段「PR 待開」已過時）。本批＝DEC-117 落盤（含 QA 修正），**docs-only**，分支 `ccr-c8ef17de-9tw7yt`；**本批隨 PR 合併；main 以 `git fetch` 為準**（本表不記錄 push／PR 狀態，以 GitHub 實查為準） |
> | current task／batch | **Phase 4 步驟 1 施工（📊 市場頁）——客戶已核准線框（DEC-117：Q1=B／Q2=A′／Q3=A／Q4=P-B／Q5=B／Q6=A／Q7=A／Q8 全 A＋補充裁示），尚未開工**。本批只做 Durable Memory 落盤：DEC-117（含逐字客戶原文、整理表、supersede 表；DEC-091／DEC-105／DEC-109／DEC-110 條頭 📌、§5 取代鏈）、線框（狀態已核准、§4 標題、§6 各題裁示、**§10 施工驗收條件**）、契約（§3／§12.1／§15／§16／§19／§22 就地加註）、Gate（A2／A11／KPI 欄數／§8 mobile exception）、Migration Plan **§20**（施工計畫）、PROJECT_STATE、BACKLOG |
> | 已核准順序（Q5=B，客戶原文） | 頁首 → 更新 CTA → 今日結論 → 3 個核心狀態 → ⚡需要處理 → AI／資料狀態 → Primary Visual（取代 DEC-105 1A 在市場頁的舊相對順序） |
> | **必讀（依序）** | ① `docs/DECISIONS.md` **DEC-117**（客戶原文 fence＋supersede 表）→ ② 線框 `docs/vnext/PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md` **§10**（施工驗收條件 C1～C8、N1～N7；§10.6 U1～U6 總管判定）→ ③ `docs/vnext/PRESENTATION_MIGRATION_PLAN_2026-10-29.md` **§20**（PR 切分 P4-1／P4-2／P4-3、還原鏈頭節在 P4-1 末步、Model×Effort）→ ④ `docs/governance/UI_VISUAL_FIDELITY_GATE.md` **§8**（Q7 mobile exception：§5 第 2 列、三條件） |
> | 已完成／風險 | **已完成**：DEC-117 落盤＋兩組獨立 QA（無 BLOCKER）＋QA 修正（Q8a 對 DEC-091 §四 圖C／DEC-092 的部分取代補登、C6-3 真錯誤字串更正、U1～U6 總管判定、Plan §20.3 鏈頭節改 P4-1 末步）。**風險**：手機第一屏要同時放下結論＋3 tile＋⚡ bar（C1-10）尚未實量，頁首動作列實高未驗（C1-11）——若不改核准結構做不到，須附推薦方案送客戶；鏈頭節接 `uim_revert_for` 開頭為推論、施工時實跑確認；P4-1／P4-2 為中間批，Gate 未過、Stage 不得標 complete |
> | unresolved true Stop Gates | **Model×Effort 切換**：客戶同意頁面組裝用 **Opus 5.5＋High**，並指示「先停在安全 checkpoint，通知我切換；我回覆「改好了」後再施工」。~~線框 §10.6 未決 U1～U6 交總管判定（是否需再請示由總管判）。~~ U1～U6 已由總管判定（線框 §10.6；有意識的更新，不是漏刪；決策者 AI 總管〔內部自決〕）；僅 C1-10／C1-11 實量後若不改核准結構做不到，才附推薦方案送客戶。既有 open 客戶項不變 |
> | **下一個唯一安全接手點** | **等客戶回覆「改好了」（確認已切換 Opus 5.5＋High）後，才開始寫 Phase 4 UI code（Migration Plan §20 P4-1 第一屏）。** 線框 §10.6 U1～U6 **已由總管判定**（內部自決，已轉成 §10 驗收條件），不再是待決事項。 開工時：`git fetch` 重確認 main → 重跑鏈守衛（`test_uim_revert_chain`／`test_nav1_revert_chain`／`test_xvext_revert_chain`）、z60 → 依線框 §10 驗收條件逐條施工＋守衛。機械式工作（測試改寫／mutation／截圖量測）若可安全降回 Sonnet 5.5＋Medium，**須在完整安全 checkpoint 通知客戶後**才降 |
> | 禁止事項 | ⛔ 客戶回覆「改好了」前任何 `src/`、`tests/`、`app.py`、`requirements.txt` 變更；⛔ 把 §10.6 未決疑點自行定案為客戶面決定；⛔ 新資料源／公式／門檻／TTL／投資語意；⛔ Risk Cap 數字、EPS×PE production、台股／國際趨勢正式定義（維持 `⬜ 尚未定義`）；⛔ 動 `page_today.py`、`PAGE_LABELS`／導覽殼／legacy；⛔ 更新鈕改字（`UIM-UPDATE-BUTTON-WORDING` 另案）；⛔ 新增指路 chip（Q2）；⛔ 主圖切換列（Q4）；⛔ 刪除任何外露資訊（Q8：只能下沉）；⛔ 動舊還原鏈表／舊基底 sha；⛔ 提前做 Phase 5～7、W4～W8；⛔ 提高 Streamlit floor；⛔ 改 `CLAUDE.md`（Q1「固定 3 欄」客戶解釋記於 DEC-117） |
> | 未驗 | 本批 docs-only；線框 §4.5 px 為靜態示意；真資料態、真冷啟動、floor 1.56（本頁）、手機實機、Streamlit Cloud 皆未驗；DEC-117 整理表／supersede 表／§10 為單組產出，待兩組獨立 QA |

> ### 📌 2026-10-30 Phase 4 P4-1 施工後補註（現行；**與上表及上兩段衝突處以本段為準**；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；上表與上兩段各欄原文保留）
>
> | 欄位 | 現行 |
> |---|---|
> | main／PR | 開工時 `origin/main`＝`7484c57b`（#983 DEC-117 落盤）。P4-1 在分支 `ccr-c8ef17de-9tw7yt` 本地 commit，**未 push、未開 PR**（等兩組獨立 QA 對抗複驗＋總管判斷下方兩點）；main 以 `git fetch` 為準 |
> | current task／batch | **Phase 4 P4-1（📊 市場頁第一屏）實作完成、待 QA**：頁首主 CTA（「更新選項」收 radio＋長說明）→ 今日結論（逐字、前移）→ 3 核心狀態 tile（桌機 3 欄、手機 2＋1）→ ⚡ 一行 bar＋同一「🔍 查看依據」內完整清單 → AI／資料狀態 → 圖區（未動，P4-2）；P4 還原鏈頭節 `tests/test_p4_revert_chain.py`（接 `uim_revert_for` 開頭）。逐條狀態＝線框 **§10.7**；PR 描述五段＝`docs/vnext/phase4_market/p4_1/PR_NOTES.md` |
> | 已完成／風險 | 線框 §10 P4-1 條目除 C1-10 外皆有守衛且綠；17 項 mutation 全部轉紅。**風險／未過**：① **C1-10 ❌**：手機 390×844 第一屏放不下 ⚡ bar（loaded 頂端 y1016、cold y900；可用高 791），不改核准結構做不到；② **C1-9 與 2026-09-24 客戶裁示衝突**：更新報告有失敗時，真錯誤（`st.error`）依舊裁示留在收合區外，落在 CTA 與結論之間，partial 態手機結論被推出第一屏；③ 中間批，Visual Fidelity Gate 未判（P4-3） |
> | unresolved true Stop Gates | **待總管判斷（實作組停在這裡，未自行改結構）**：上欄 ①②，推薦方案見 PR_NOTES「停下來請總管判斷」。其餘 Gate 不變 |
> | **下一個唯一安全接手點** | **總管就 C1-10／C1-9 判定（必要時附推薦方案送客戶）＋兩組獨立 QA 複驗 P4-1 → push／開 PR／CI 綠 → 才開始 P4-2（圖區）。** 中間批：Stage 不得標 complete、BACKLOG 不得結案 |
> | 禁止事項 | 沿用上一段；另：⛔ 在 C1-10／C1-9 判定前自行改核准結構（例：手機把 ⚡ 移到 tile 前、把報告真錯誤收進摺疊）；⛔ P4-2 以新基底重產還原組（必須沿用 `7484c57b`） |
> | DEC-118 後（2026-10-30） | 客戶裁示問題 1=A（手機 ⚡ mobile exception：緊接 3 核心狀態、不得插隊）／問題 2=D1（更新真錯誤外露、放今日結論正下方）＋Customer Decision Gate 輸出硬限制，已落盤（DEC-118、PROJECT_RULES 第 2／3／21.2 節、Gate §8、線框 §10）。main 一律以 `git fetch` 後的 `origin/main` 為準（本分支已 merge 當時 tip）。C1-10 新條件守衛已落地。**D1 實作停點（實作組未動結構、未改 `page_today.py`）**：① `page_today._render_refresh_report` 一次畫完「真錯誤 `st.error`」與「預設收合的報告 expander」，沒有可單獨呼叫的 API；要把真錯誤放到今日結論下方、報告標題留在 CTA 下方，只能 (X) 改 `page_today.py`（拆成兩支、今天頁輸出逐字不變，但受多條還原鏈守衛且 DEC-081 Q1=C「驗收前不改」）、(Y) 在 `page_market` 複寫約 90 行報告渲染（第二套、需逐字 parity 測試防漂移）、或 (Z) 只在「報告有真錯誤」時把整份既有報告（真錯誤＋收合標題）改畫在今日結論正下方（零複寫，但 X3／X10「頁首更新鈕下方」指路句在該態不準）；② 即使 D1 落地，partial 態真錯誤區塊在手機約 330px 高，放在結論下方會把位階｜水位列推出第一屏（結論底 ≈632＋330 ≈ 960 > 可用 791），與 DEC-118 理由 1「第一屏優先維持今日結論＋核心狀態」互相牽制。 **下一唯一安全接手點＝總管就 X／Y／Z 與 partial 態取捨判定（必要時依輸出硬限制送客戶）→ 實作 D1 → 全量測試 → QA → PR。** |
| QA 第二輪後（2026-10-31） | 兩組獨立 QA 無 BLOCKER；已修：DEC-118 送審題幹附錄（客戶知情依據）、Gate §8 條件② 但書、Z fallback（非現行型別／判斷拋錯／原位渲染拋錯一律移到結論下方）、`WATER_REPORT_DISCLOSURE` 位置詞改用 X3／X10 既有片段、CSS 白名單加嚴、degraded 2 紅 1 黃夾具；M31～M38 必紅；Fast 35748／slow 183 passed、0 failed。新登 P2：`P1R-P4-SPEED-HINT-HEADER-WORD`、`P1R-P4-RISK-TILE-FIRST-SCREEN`（送審 A 寫「第一屏含風險卡」，實量手機風險卡只露上半）。main 以 `git fetch` 後的 `origin/main` 為準。**下一唯一安全接手點不變：QA 複驗 → push／PR／CI → P4-2。** |
| D1 實作後（2026-10-30／31） | **DEC-118 D1 已實作（總管判定 Z，2026-10-30）**：報告含真錯誤時整份既有報告畫在今日結論正下方（真錯誤外露、緊接結論），否則照舊在 CTA 下方；C1-9 嚴格化、D1 partial、C1-10（⚡ 緊接 tile）守衛＋M26～M30 必紅；還原鏈以基底 `7484c57b` 重產；手機今日結論四態皆在第一屏內（partial 449～568），partial 態 3 tile 被下推（客戶知情接受）；Fast 35737／slow 183 passed、0 failed；floor 1.56.0 市場頁 AppTest 321 passed。逐條＝線框 §10.7.3。 main 以 `git fetch` 後的 `origin/main` 為準。**下一唯一安全接手點＝兩組獨立 QA 複驗 P4-1 全批 → push／開 PR／CI 綠 → 才開始 P4-2。**（上一列「D1 停點」已解除；有意識的更新，不是漏刪；決策者 AI 總管） |
| P4-2 實作後（2026-10-31） | **P4-2（圖區）已實作並本地 commit（未 push、未開 PR；中間批，Gate 未判）**：Primary 圖 A（原生圖＋MA 參考線＋y 軸＋圖例，高 220，緊接 AI 行）→ 國際 5 系列 small multiples（無數字、無切換列）→ 圖 D compact → 圖 C 一行；四張圖各恰一個「▸ 為什麼／來源／限制／去哪補」；`compact.py` 只加性；還原鏈同基底 `7484c57b` 重產；守衛 `tests/test_p4_2_market_charts.py`＋24 項 mutation 全轉紅；其他頁與 `?legacy=1` 逐字相同（8 組）。逐條＝線框 §10.8；五段＝`docs/vnext/phase4_market/p4_2/PR_NOTES.md`。**下一唯一安全接手點＝兩組獨立 QA 複驗 P4-2 → push／PR／CI → P4-3 正式 Gate。** ⚠️ 單組產出，未經第二組驗證。 |
| P4-3 Gate 後（2026-10-31） | **P4-1 #984、P4-2 #985 已合併（main `228b9fa9`；上列「未 push、未開 PR」為撰寫當時狀態，已過期）。P4-3 正式 Visual Fidelity Gate 初判＝❌ FAIL（單組、非實作組；Gate §4 的獨立 QA 組與總管複驗尚未做）；Stage 維持「未完成」，BACKLOG `P1R-PHASE4-MARKET` 維持 open，⛔ 不得標 complete。** ❌：**A5**（桌機全頁 3061／blueprint 1517＝2.018×）、**A6**（手機 Primary 圖高 220 > 契約 ≤140）、**A8**（外露 >32 字非客戶原句 3 塊）；🟡 A4、A10、A11、V3 共 4 項觸發「🟡≥4 視為 ❌」；PASS 14 項；Q7／DEC-118 例外條件實測成立。證據＝`docs/vnext/phase4_market/p4_3/GATE_REPORT.md`（`src/`、`tests/` 0 diff；零資料語意證明 (a)～(g) ✅；978 項相關測試於 HEAD 綠；其他頁與 `?legacy=1` 前後 8 組逐字相同；floor 1.56.0 結論相同）。**需客戶裁示（≤3 題，每題附 AI 總管推薦；由總管依輸出硬限制送出）**：**題 1** 桌機頁面長度（3061px＝blueprint 2.02×，主因是你核准保留的 11 個 L2 摺疊列＋頁尾 670px）：A 接受並記為已知例外／B 合併 L2 摺疊列（動結構，需線框）／C 收進單一摺疊——**推薦 A**；**題 2** 手機主圖高度（220px，契約上限 140px；140 需手機專用圖）：A 接受 220／B 手機專用 140px／C 折衷約 180px——**推薦 A**；**題 3** 四項輕微偏離（手機卡高 1.30× 與風險卡 98～114 字、手機結論句 +269～+379、手機三卡區塊 462px、第一屏 chip 6 個）是否接受為已知合理偏離——A 接受／B 逐項壓到上限（會動 DEC-117 已核准內容）／C 部分接受——**推薦 A**。**內部可修（不需客戶）**：P4-4 小修批＝A8 縮短 3 塊 AI 自寫句＋F1 手機圖例被裁（不改核准結構）。**下一個唯一安全接手點＝總管複驗本 Gate 報告並派獨立 QA 複驗 → 內部 P4-4 小修批（A8、F1）→ 送客戶 3 題 → 重判 Gate；Gate PASS＋CI 綠後才可標 Phase 4 complete。** **Phase 4 完成後的下一步＝Phase 5（🎯 標的頁）步驟 0：以當時 main 重測、出文字線框（W3～W6）送客戶拍板，拍板前不寫 UI code——本批與 Gate 通過前不開始。** ⚠️ 全部為單組產出；未驗：真資料、手機實機、Streamlit Cloud、1.57～1.58；CI 以 GitHub 實查為準（撰寫時 `228b9fa9`：Slow success、Fast in_progress）。 |
| P4-4 內部小修後（2026-10-31） | **P4-4（內部小修批，本地 commit，未 push、未開 PR；單組、未經第二組驗證）**：① **A8 已修**＝外露層 3 塊 AI 自寫句縮到 ≤32 字（頁首狀態列 42→26、AI／資料狀態行 44→23、圖 C 一行 50→28），**原整句逐字下沉**（頁首與 AI 行 → 「資料來源與完整度」展開區；圖 C → 摺疊「為什麼」）；loaded 態非客戶原句 >32 字 DOM 量測＝**0 塊**（狀態列算／不算 metadata 兩種計法皆 0）。② **F3 已補守衛** `tests/test_p4_4_market_exposed_text.py`（9 項，外露層句長＋白名單＋Primary 圖高現況 220 釘死；A6 的 140 **不釘**）；9 項 mutation 全轉紅。③ **F1 未修（停點）**：`st.line_chart` 圖例單行 5 項、手機只見約 2 項，無圖例參數、CSS 受守衛禁止；要修須換 `st.vega_lite_chart`／`st.altair_chart`（換圖元件，超出能力邊界），方案與影響見 `p4_3/GATE_REPORT.md` §14。④ **A5、A6、四項 🟡 未動**，仍等客戶裁示（題 1～3，見上列）；Gate 判定仍為初判 ❌（A8 已解，A5／A6／🟡≥4 仍在）。⑤ 還原鏈 `page_market.py` 同基底 `7484c57b` 第 2、4 組新寫法已更新（sha `59c9801b…` 不變）；`page_today`／`app`／services／compute／data／shared／requirements 0 diff。證據：`docs/vnext/phase4_market/p4_4/`＋`p4_3/GATE_REPORT.md` §14。 |
| P4-4 QA 複驗後補批（2026-10-31） | 獨立 QA：P4-4 程式 0 缺陷、Gate ❌ 同意。補批（新增 commit，未 push）：① 守衛白名單改精確比對＋HTML／表格／Warning／Error 納入，M10／M11／M14b／M15 mutation 全轉紅；② `GATE_REPORT.md` §15 更正（A2→🟡、A10 實量值、A11 理由、V3→✅、🟡 合計仍 4 項、FAIL 主因 A6、A5 量法敏感 1.87～1.90×、A8 殘留態、F1 QA 評估）。A5／A6／圖高／F1 仍未動。 |
| P4-5 客戶裁示落盤＋F1 修正（2026-10-31；本地 commit，未 push、未開 PR；單組、未經第二組驗證） | **客戶 DEC-119**：題 1=A（手機 Primary 維持約 220px，改自訂圖表讓 5 項圖例可見；DEC-117 Q4「保留正式原生圖」澄清為保留完整主圖的資料與視覺語意、不綁死 `st.line_chart`；契約 Q3 手機 ≤140px 於市場頁為客戶例外）／題 2=A（桌機全頁 2.02× 登記為已知輕微偏差，不得展開頁尾重構）。**F1 已修**：圖 A 改 `st.vega_lite_chart` 自訂 spec（`_market_blocks.render_twii_chart`），圖高仍 220，指數線／MA 水平參考線／y 軸／5 項圖例全保留，圖例短名＋「最新值，參考」限定語移到圖例標題（完整系列名逐字留在資料與 tooltip）；390×844 圖例 5 項右緣最大 291.9px／圖寬 326px、不遮圖、無水平捲動；第一屏與全頁高對 P4-4 逐欄 0 差異、其他頁 8 組逐字相同；守衛改寫為 vega spec 語意守衛（不降強度），15 項 mutation 全轉紅；floor 1.56.0 同結果。**Gate 重判仍 ❌（僅 🟡≥4 合計規則：A2／A4／A10／A11；單項 ❌＝0）**；需客戶 1 題（四項輕微偏離是否接受，推薦 A）；⛔ 未宣稱 Stage complete（CI／獨立 QA 複驗未做）。證據 `docs/vnext/phase4_market/p4_5/`＋`p4_3/GATE_REPORT.md` §16。 |
| P4-3 Gate 收尾客戶裁示 DEC-120（2026-10-31；docs-only；已隨 PR #987 合併 `f42ce0e6`） | **客戶「選 A」**：📊 市場頁 A2／A4／A10／A11 四項 🟡 接受為已知合理偏離，不因「🟡≥4 視為 ❌」升格（⛔ 僅市場頁，他頁不繼承）。~~**Phase 4 狀態＝Gate PASS（DEC-120），待 CI 綠＋獨立 QA 複驗＋merge**（尚未 merge、未結案；BACKLOG `P1R-PHASE4-MARKET` 維持 open 至 merge）。~~ **Phase 4 已結案：PR #987 已 squash 合併為 `f42ce0e6`（Fast＋Slow CI 綠、獨立 QA 複驗通過、DEC-120 Gate PASS）；BACKLOG `P1R-PHASE4-MARKET` 已關閉（DEC-119／DEC-120）。**（2026-10-31 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；依據：PR #987 squash 合併 `f42ce0e6`，Fast＋Slow CI 綠、獨立 QA 複驗通過）。證據 `p4_3/GATE_REPORT.md` §17、Gate §8、DECISIONS DEC-120。~~**下一個唯一安全接手點**：先完成 PR #987 的 CI 綠與獨立 QA 複驗並 merge；之後 **Phase 5（🎯 標的頁）步驟 0**~~ **下一個唯一安全接手點＝Phase 5（🎯 標的頁）步驟 0**——以當時 main 重新量測、出 W3–W6 文字線框＋Customer Decision Gate；⛔ 客戶核准前禁止寫任何 Phase 5 UI code；⛔ 不繼承 DEC-120 例外。 📌 2026-10-31：Phase 5 步驟 0 已完成（見下一列；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）），本句「下一個唯一安全接手點」已被下一列取代。 |
| Phase 5 步驟 0（🎯 標的頁；2026-10-31；docs-only；分支 `ccr-c8ef17de-9tw7yt` 一般 push，未開 PR；單組、未經第二組驗證） | **現況重測**（夾具＋真本地板塊快取，main `0369285b`）：全頁高 5084／7149（夾具）、7240／14051（42 產業）＝blueprint 2.2～4.4×，候選區標題在真資料下落在第 4／11 屏，產業表 42 列全量外露且每列重複 Missing；**能力盤點** T-01～T-52（舊能力只下沉不刪）；**文字線框** `docs/vnext/PHASE5_TARGET_PAGE_WIREFRAME_2026-10-31.md`（含 §10 驗收條件草案 C／N）；**Customer Decision Gate 3 題**（Q1 產業區 Top 5 形式＋排序鍵〔風險已提升：觸及排序規則，建議 Opus 審視〕、Q2＝W4＋W5、Q3＝W3＋W6，皆附 AI 推薦）；客戶訊息草稿 `docs/vnext/phase5_target/p5_0/CUSTOMER_GATE_DRAFT.md`（≤12 行）；量測 JSON／截圖 `docs/vnext/phase5_target/p5_0/`。BACKLOG 新增 `P1R-P5-INDUSTRY-SORT-KEY`／`P1R-P5-FIXTURE-TOPN`／`P1R-P5-CHART-HEIGHT`（scope 外，未動）。**無新 DEC**（客戶尚未裁示）。`waiting_for_customer＝true`（待 Q1～Q3）。**下一個唯一安全接手點＝等客戶裁示 Q1～Q3**；⛔ 客戶核准前禁寫任何 Phase 5 UI code；裁示後依 DEC-117 先例落新 DEC、回寫契約 §12.2／§22／Plan／Gate，再施工。⚠️ 未驗：真資料態、真冷啟動、手機實機、Streamlit Cloud、floor 1.56；預估高度／Gate 判定皆為推論。 |
| QA 修正輪（2026-10-30） | 兩組獨立 QA 無 BLOCKER；已修：C6-3 真錯誤原因外露（位階 tile／⚡ failed）、手機位階摺疊溢出、CSS 屬性白名單、degraded 守衛、狀態列拆分 fail loud、語意守衛；還原鏈以同一基底重產。**C1-10、partial 態結論被擠出手機第一屏：總管送客戶裁示中，實作組未動結構**。逐條＝線框 §10.7.1、PR_NOTES 第六段 |
| 未驗 | floor 1.56.0 已以獨立 venv 跑 AppTest（293 passed）與瀏覽器量測（同序）；1.57～1.58 未驗；真資料態、真冷啟動（harness cold 的 L3 仍是假資料）、手機實機、Streamlit Cloud、Safari／Firefox 未驗；本批全部為實作組單組產出，未經第二組驗證 |

### 📌 Resume Checkpoint（DEC-086）— ⛔ HISTORICAL（2026-10-29 起由上方「Resume Checkpoint 索引」取代；本表與其下各補註、「現行短版」段、§1～§6 均為歷史，原文保留不刪；有意識的更新，不是漏刪，決策者 客戶（DEC-109 二十八 B）＋AI 總管（事實更新））

| 欄位 | ~~內容（2026-10-26T13:18:33Z；DEC-089 Stage C 核准落盤後 checkpoint 更新，執行組自檢，未獨立重驗）~~ ~~內容（2026-10-26T14:09:33Z；#940 合併後、D0 實證報告 docs-only PR 撰寫中 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（2026-10-26T14:53:39Z；#941 合併後、D1 導覽殼線框草稿＋三輪獨立 QA 後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（DEC-090 D1 線框核准落盤後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~內容（D2 導覽殼實作 commit 後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（D2 啟動事故守衛補強後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（DEC-091 D2.5 改道落盤後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~內容（DEC-092 Design Gate 裁示落盤後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~內容（RS-1 研究完成後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（AB-0 Decision Digest 契約實作 commit 後、PR 開立前 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（AB-0 已合併 #949、AB-1 WIP 交接 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（AB-1 已合併 #951 後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（NAV-1 實作完成後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（NAV-1 已合併 #957 後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~內容（Cross-View 稽核＋安全小修 commit 後、PR 開立前 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 內容（DEC-101 實作已合併 #961 後 checkpoint 更新，執行組自檢，未獨立重驗）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
|---|---|
| latest verified main SHA | ~~`334fcbe3`~~ ~~`96206a96`（開 PR 前 Open PR 0、#941 為本 PR；main 仍為此值；#940 已合併；`git rev-parse --short origin/main` 於 2026-10-26 實查，**以 GitHub 實查為準**；cron 可能再推進 tip）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`75f9c3c7`（#941 已合併；`git rev-parse --short origin/main` 實查，以 GitHub 實查為準）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`385463a6`（#942 已合併；本批基準 `385463a`，以 GitHub 實查為準）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~`a4ab3450`（#944 D2 殼與 #945 啟動守衛已合併；本批基準，以 GitHub 實查為準；cron 可能再推進 tip）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`a985eb20`（本批基準；以 GitHub 實查為準；cron 可能再推進 tip）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~`dab24d8c`（#948 RS-1 已合併；`git rev-parse --short origin/main` 於 2026-10-27T08:34Z 實查；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`894b2f49`（#949 AB-0 Decision Digest 契約已合併，CI 綠；`git rev-parse --short origin/main` 實查；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`6a4c0628`（#951 AB-1 已合併 squash，CI 綠 run 1775；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`bec53da0`（本分支 base；AB-1 已合併 #951 `6a4c0628`，其後 cron 已推進 tip；`git rev-parse --short origin/main` 於 2026-10-27 實查，以 GitHub 實查為準）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`919ab5d`（#954 AB-2a 狀態同步 docs-only 已合併；本分支 base；`git rev-parse --short origin/main` 於 2026-10-28 實查，以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`d97afec9`（AB-4r PR #955 squash 合併結果；本分支 base＝origin/main；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`42092bf`（NAV-1 分支 base；`git log` 實查，以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`5ff860b3`（NAV-1 PR #957 squash 合併結果；本分支＝origin/main；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`739fa361`（本分支 base；`git fetch origin main` 後 `git rev-parse` 於 2026-10-28 實查；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`c6ad4567`（xview PR #959 squash 合併結果；本分支＝origin/main；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`2e97482c`（DEC-101 實作 PR #961 squash 合併結果；本分支＝origin/main；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`1e603094`（DEC-101 收尾 docs PR #962；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`6bdd9af6`（DEC-102 實作 PR #963 squash 合併結果；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ `3dad82e0`（UI-M PR #965 squash 合併結果；`git fetch origin main` 後實查；以 GitHub 實查為準，cron 可能再推進 tip）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| current working branch | ~~`docs/dec-089-stage-c-approval`~~ ~~`ccr-fa5b6ded-9rhvoj`（已對齊 origin/main `96206a96`）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（已 merge origin/main `75f9c3c7`）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（已重置為 origin/main `385463a`）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~`ccr-fa5b6ded-9rhvoj`（code HEAD `f413c52`，含 D2 導覽殼實作；未 push）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（＝main `a4ab3450`；本批僅 docs 工作樹變更，未 commit、未 push）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（＝main `a985eb20`；本批僅 docs 工作樹變更，未 commit、未 push）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~`ccr-fa5b6ded-9rhvoj`（基於 main `dab24d8c`；AB-0 code commits `8f85bee9`→`2184d015`→`e005e98c`；本次 docs 同步在工作樹、未 commit；是否已 push 以 GitHub 為準）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（HEAD `82bdda3e`＝以 `git merge -s ours origin/ccr-fa5b6ded-9rhvoj` 對齊遠端舊 AB-0 歷史，樹＝main `894b2f49`，未 force push；本次 docs 同步在工作樹、未 commit；另有 4 個 AB-1 WIP 檔 untracked）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（HEAD `07cd93c`；AB-1 實作 commits `3784a25`、`07cd93c`＋本 docs 同步 commit；未 push；遠端以 GitHub 實查為準）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（已重設到 origin/main `6a4c0628`；本次 docs 同步僅本地 commit、未 push）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（HEAD `8e7cfc7`，AB-2a 實作 commits `949d824`→`9e129d3`→`8eb90c3`→`8e7cfc7`＋本 docs 同步 commit；未 push，遠端以 GitHub 實查為準）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（已重設到 origin/main `5c9b2750`＝含 AB-2a PR #953 squash；本次 docs 同步僅本地 commit、未 push）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（base origin/main `919ab5d`；~~ ~~AB-4r commits `c2c3486`、`eb87591`＋本 docs 同步 commit；本地、未 push~~ ~~AB-4r commits `c2c3486`、`eb87591`、`1870472`（第三組複驗回修）＋docs 同步 commits；本地、未 push（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：`1870472` 回修）），遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（自 origin/main `d97afec9` 起，含 AB-4r 收尾 docs-only commit；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（自 origin/main `42092bf` 起，領先 5 commits，含 NAV-1 實作 `071fd0ac`／`e4ce1a14`；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（已對齊 origin/main `5ff860b3`；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（自 origin/main `739fa361` 起，含 xview 稽核報告＋安全小修＋QA 回修＋本 docs 同步 commits；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（自 origin/main `c6ad4567` 起，僅含本收尾 docs-only commit；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-fa5b6ded-9rhvoj`（自 origin/main `2e97482c` 起，僅含本收尾 docs-only commit；遠端以 GitHub 實查為準）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`ccr-6eace3b6-0gglrs`（基準 `1e603094`；DEC-102 實作＋QA 回修＋docs 同步；遠端以 GitHub 實查為準）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ `ccr-6eace3b6-0gglrs`（基準 `3dad82e0`；本 UI-M 合併後狀態同步 docs-only；遠端以 GitHub 實查為準）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| current PR | ~~待開 Draft PR（docs-only）~~ ~~Open PR 0（2026-10-26 實查）；D0 實證報告 docs-only PR 待開（Draft）~~ ~~開 PR 前 Open PR 0（2026-10-26 實查）；**#941（Draft）為本 PR**（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~待開 Draft（D1 線框 docs-only）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~#942（D1 線框）已合併；DEC-090 落盤 docs-only PR 待開 Draft（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~D2 殼實作 PR 待開（含 code，非 docs-only）；待 CI；待客戶驗收（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~#944（D2 殼）、#945（啟動守衛）已合併；本批 D2.5 docs-only PR 待開（由總管統一提交）；Open PR 數本批未實查，以 GitHub 為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本批 DEC-092 落盤 docs-only PR 待開（由總管統一提交）；Open PR 數本批未實查，以 GitHub 為準（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~AB-0 PR 待開（含 code：`shared/decision_digest.py`＋契約測試＋docs 同步，由總管提交）；Open PR 數本批未實查，以 GitHub 為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~交接當下 **無 open PR**；後續由總管開：(1) 本 docs 同步 PR；(2) 其合併後另開 `WIP(AB-1)` **Draft PR**（存放 WIP 草稿，⛔ 不得照原樣 merge）；Open PR 清單以 GitHub 實查為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**PR #951**（依總管轉述；branch `ccr-fa5b6ded-9rhvoj`）：AB-1 Digest Builder 實作＋本 docs 同步；**待 CI → ready → merge，尚未 merge**；Open PR 清單以 GitHub 實查為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待新開本 docs-only PR）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a PR 待開（含 code；號碼待開）；Open PR 清單以 GitHub 實查為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待新開本 docs-only PR）；AB-2a 已合併 #953（squash，main `5c9b2750`）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r PR **待開**（含 code；號碼待開）；開後 waiting CI；Open PR 清單以 GitHub 實查為準（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待新開本 AB-4r 收尾 docs-only PR）；AB-4r 已合併 #955（squash，main `d97afec9`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 PR **待開**（含 code；號碼待開）；開後 waiting CI；Open PR 清單以 GitHub 實查為準（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待本 docs-only PR）；NAV-1 已合併 #957（squash，main `5ff860b3`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview PR **待開**（含 code；號碼待開）；開後 waiting CI；Open PR 清單以 GitHub 實查為準（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待本收尾 docs-only PR）；xview 已合併 #959（squash，main `c6ad4567`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Open PR 0（待本收尾 docs-only PR）；DEC-101 實作已合併 #961（squash，main `2e97482c`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~PR #963（DEC-102 實作，待 CI／合併）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~PR #963 已合併（squash，main `6bdd9af6`）；本 DEC-102 狀態同步 docs-only PR（號碼以 GitHub 實查為準）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~#963、#964 已合併；UI-M 實作 PR #965（`ccr-6eace3b6-0gglrs`，客戶 DEC-105 裁示後待合併）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 無（UI-M 實作已合併 PR #965，main `3dad82e0`）；本狀態同步 docs-only PR 另列（號碼以 GitHub 實查為準）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| current task／batch | ~~落盤 DEC-089（New UI Stage C 核准）與 Stage D 批次規劃（`docs/BACKLOG.md` `NEWUI-STAGE-D-*`，docs-only）~~ ~~`NEWUI-STAGE-D0-EVIDENCE`：D0 實證報告 docs-only PR（`docs/vnext/NEWUI_STAGE_D0_EVIDENCE_2026-10-26.md`；同步 BACKLOG／HANDOFF／PROJECT_STATE；⛔ 0 code／0 測試）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`NEWUI-STAGE-D1-SHELL-WIREFRAME`：D1 導覽殼線框（`docs/vnext/NEWUI_D1_SHELL_WIREFRAME_2026-10-26.md`；同步 BACKLOG／HANDOFF／PROJECT_STATE；⛔ 0 code／0 測試）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`NEWUI-STAGE-D2-SHELL-IMPL`（已獲線框核准可開工；本批僅落盤 DEC-090，docs-only，0 code／0 測試）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~`NEWUI-STAGE-D2-SHELL-IMPL`：實作完成（commit `f413c52` 含 QA 回修），PR 待開／待 CI／待客戶驗收；本次僅同步 docs（BACKLOG／HANDOFF／PROJECT_STATE §44），0 code／0 測試變更（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`NEWUI-STAGE-D2-BOOT-INCIDENT`：Cloud 啟動 ImportError 事故；本批只補啟動守衛 `tests/test_boot_import_smoke.py` ＋ 登記（BACKLOG／HANDOFF／PROJECT_STATE §44）；根因**未確認**；不改 UI／app.py／shared 行為（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`NEWUI-STAGE-D25-SIMPLE-UI-ONE-BRAIN`：DEC-091 落盤（DECISIONS／BACKLOG／PROJECT_STATE §44／HANDOFF，docs-only）；D2.5 規劃文件（`docs/vnext/NEWUI_D25_A／B／C_*`、`d25_wireframes/`）由別組產出；0 code／0 測試；停在 Customer Design Gate。`NEWUI-STAGE-D2-BOOT-INCIDENT` 仍 open（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~`NEWUI-STAGE-D25-SIMPLE-UI-ONE-BRAIN`：D2.5 Design Gate 已裁示（DEC-092）並落盤（DECISIONS／BACKLOG／PROJECT_STATE §44／HANDOFF，docs-only）；進入實作批次規劃；0 code／0 測試（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~`DEC092-INDUSTRY-TREND-RS1`：RS-1 產業趨勢研究完成（docs-only；報告 `docs/vnext/NEWUI_D25_RS1_INDUSTRY_TREND_RESEARCH_REPORT_2026-10-27.md`，待客戶閱讀）；0 code／0 測試（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`DEC092-DECISION-DIGEST-CONTRACT`（AB-0）：Decision Digest L0 契約＋契約測試已實作，**PR 待開／待 CI／merge**；不接 AI／UI、不取數、不碰 `app.py`／`shared/ia_nav.py`；內部設計選擇 DEC-093；與 C §4 差異 C §11（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`AB1-BUILDER`：AB-1 Digest Builder **進行中**——兩組獨立唯讀調查完成、總管設計已定案並落盤 `docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md`、實作組 WIP 草稿已寫（**未驗證**）；AB-0（`DEC092-DECISION-DIGEST-CONTRACT`）已合併 #949，BACKLOG 已移入已結案（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`AB1-BUILDER`：AB-1 Digest Builder **implementation complete／waiting CI（未 merge，非 done）**——`shared/decision_digest_rules.py`（L0）＋`src/services/decision_digest_builder.py`（L3）＋兩個測試檔；DEC-094 已落盤（AI 總管內部）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`AB1-BUILDER`：AB-1 Digest Builder **已合併 PR #951（squash，main `6a4c0628`，CI 綠 run 1775）**；`AB1-RULE-ID-ALLOWLIST` 隨之 done／merged；production 在 AB-4r 前仍不可達（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`AB2A-GROUNDING-VALIDATOR`：AB-2a Grounding／Validator＋規則式摘要 **implementation complete／waiting CI／待 merge（非 done）**——L0 `decision_digest_{terms,validator,grounding}.py`＋L3 `decision_digest_summary.py`＋測試；DEC-095 已落盤（AI 總管內部）；不接 AI／UI、未改 AB-0／AB-1（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`AB2A-GROUNDING-VALIDATOR`：AB-2a Grounding／Validator＋規則式摘要 **已合併 PR #953（squash，main `5c9b2750`，CI 綠；Fast checks 與 Slow tests 皆 success）**；done／merged；production 無 caller（AB-4r 前不可達）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`DEC092-STRATEGY-CLASS-CONTRACT`／AB-4r 策略分類唯讀契約（PLAN §5 序 5）：**implementation complete／waiting CI，PR 待開，非 done、尚未合併**——L0 `shared/strategy_class_schema.py`＋L1 `src/data/portfolio/strategy_class_reader.py`＋`gsheet_portfolio.read_worksheet_values`（加法式）＋2 測試檔；DEC-096 已落盤（AI 總管內部）；不寫入、不接 builder、未改 AB-0／AB-1／AB-2a（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r 收尾 docs-only 同步（DEC-096 狀態／BACKLOG／PROJECT_STATE／HANDOFF；AB-4r 已合併 #955）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 四頁導覽殼替換（PLAN §5 序 6）：**implementation complete／waiting CI／待客戶裁示標的頁葉選擇，非 done、尚未合併**；規格 `docs/vnext/NEWUI_D25_NAV1_SPEC_2026-10-28.md`；DEC-098（AI 總管內部）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 收尾 docs-only 同步（DEC-098 狀態／BACKLOG／PROJECT_STATE／HANDOFF；NAV-1 已合併 #957；客戶已裁示 DEC-099）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`CROSS-VIEW-DATA-CONSISTENCY-AUDIT` 稽核＋本批安全小修 S1～S5（DEC-100，AI 總管內部）：**implementation complete／PR 待開／waiting CI，非 done、尚未合併**；報告 `docs/vnext/NEWUI_D25_XVIEW_AUDIT_2026-10-28.md`（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview 收尾 docs-only 同步（DEC-100 狀態／BACKLOG／PROJECT_STATE／HANDOFF；xview 已合併 #959）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**DEC-101 實作中**：`XV-H1-EXT`（missing ≠ HOLD；含 Z51／Z52 舊語意與測試同步修正）／`XV-H3`（外幣先排除並列出）／`XV-C05`（策略分類 key 大小寫，接摘要前完成並驗證）／`XV-H2-EXT`＋`XV-M1`（刷新清除範圍）／`XV-V1`（後綴大小寫）；`XV-ASOF` 線框草稿 docs-only 已產出、待客戶確認（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-101）~~ ~~**DEC-101 實作**（`XV-H1-EXT`／`XV-H3`／`XV-C05`／`XV-H2-EXT`＋`XV-M1`／`XV-V1`）：**implementation complete／PR 待開／waiting CI，未合併**；三組獨立 QA（A 對抗、B 語意、C 複驗兩輪）已回修；細節見 DEC-101 實作紀錄、稽核報告 §8（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~收尾 docs-only（DEC-101 實作 #961 合併後狀態同步：DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**DEC-102 四項實作中**（`XV-ASOF` 依已核准線框＋三項小修 `XV-OLDUI-FX-REASON`／`XV-LINE-VIX-LINE`／`XV-FX-ROW-ACTION`）；前置 docs-only 落盤（DEC-102／DEC-103）（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-102／DEC-103）~~ ~~**DEC-102 四項已實作**（`XV-ASOF`＋`XV-OLDUI-FX-REASON`／`XV-LINE-VIX-LINE`／`XV-FX-ROW-ACTION`），PR #963 待合併；細節見 DEC-102 實作紀錄（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**DEC-102 四項已實作並已合併**（PR #963，main `6bdd9af6`）；本批＝合併後狀態同步（DECISIONS／BACKLOG／HANDOFF／PROJECT_STATE，docs-only）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-M（📊 市場頁）已實作＋三組 QA＋客戶裁示（DEC-105），待合併（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-M（📊 市場頁）已完成並已合併（PR #965，main `3dad82e0`）；本批＝合併後狀態同步（docs-only）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ **UI-CORRECTION-WIREFRAME**（docs-only）：新 UI 視覺修正線框草稿 `docs/vnext/NEWUI_D25_UI_CORRECTION_WIREFRAME_2026-10-29.md`（📌 2026-10-29 已自本分支移除；原貌只保存在 PR #970 commit `06a7a3e5`）＋DEC-108 落盤；PR 待 CI／合併（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-108 視覺修正批次）；上一值刪除線保留） |
| completed in this batch | ~~DEC-089 落盤（DECISIONS／PROJECT_STATE §44／BACKLOG／HANDOFF／Stage B 草稿檔頭狀態）；前批：Stage B 設計草稿＋DEC-088（#938 已合併）~~ ~~DEC-089 落盤已合併為 #940（`96206a96`）；本批：D0 實證報告已撰寫（四組唯讀 agent 產出＋總管抽驗，**尚未經獨立 QA**）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0 實證報告（#941 已合併 main `75f9c3c7`）；D1 線框草稿＋三輪獨立 QA（修正已套用）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0 實證報告（#941）；D1 線框（#942 已合併 main `385463a6`）；DEC-090 落盤（DECISIONS／BACKLOG／HANDOFF／PROJECT_STATE §44）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~D0 實證報告（#941）；D1 線框（#942）；DEC-090 落盤；D2 導覽殼實作＋QA 回修（`f413c52`，未 push）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0 實證報告（#941）；D1 線框（#942）；DEC-090 落盤；D2 殼（#944 已合併）；啟動守衛（#945 已合併）；DEC-091 落盤（本批，待 PR）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0 實證報告（#941）；D1 線框（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091 落盤；**DEC-092 落盤（本批，待 PR）**（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；**AB-0 契約實作（`e005e98c`，兩輪獨立 QA 已修正；最終獨立複驗見 PR）＋docs 同步（C §11／DEC-093／BACKLOG／PROJECT_STATE §44／HANDOFF）（本批，待 PR）**（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；**AB-0 契約＋契約測試＋docs（#949，main `894b2f49`）**；AB-1：調查＋設計規格落盤（`docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md`）；實作 WIP 草稿（untracked 4 檔，1,415 行，未驗證）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；AB-0（#949，main `894b2f49`）；**AB-1 實作完成（PR #951 待 CI／merge）**：實作者自列突變 98/98 killed，兩組獨立 QA（對抗式＋語意）已跑並回修（`07cd93c`），**QA 後未重跑突變**；DEC-094／BACKLOG／PROJECT_STATE／HANDOFF 同步（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；AB-0（#949，main `894b2f49`）；**AB-1 Digest Builder 已合併（#951，squash main `6a4c0628`，CI 綠 run 1775）**（實作者自列突變 98/98、兩組獨立 QA 已跑並回修，QA 後未重跑突變）；DEC-094／BACKLOG／PROJECT_STATE／HANDOFF 狀態同步（本批，待 docs-only PR）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；AB-0（#949，`894b2f49`）；AB-1（#951，`6a4c0628`）；**AB-2a 實作完成（PR 待開／待 CI／待 merge）**：突變 356（348 killed／8 等價／0 倖存，實作者自列）、QA 紅隊三輪另自行設計突變；主防線經 QA 後改為句型白名單；DEC-095／BACKLOG／PROJECT_STATE／HANDOFF 同步（本批）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；AB-0（#949，`894b2f49`）；AB-1（#951，`6a4c0628`）；**AB-2a 已合併（#953，squash main `5c9b2750`，CI 綠）**：突變 356（348 killed／8 等價／0 倖存，實作者自列）、QA 紅隊三輪另自行設計突變；主防線經 QA 後改為句型白名單；DEC-095／BACKLOG／PROJECT_STATE／HANDOFF 同步（本批）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D0（#941）；D1（#942）；DEC-090；D2 殼（#944）；啟動守衛（#945）；DEC-091；DEC-092（#947）；RS-1（#948）；AB-0（#949，`894b2f49`）；AB-1（#951，`6a4c0628`）；AB-2a（#953，`5c9b2750`；狀態同步 #954）；~~~~**AB-4r 實作＋QA 完成（PR 待開／待 CI／待 merge）**~~ ~~**AB-4r 實作＋QA 完成，已合併 #955**（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））：~~~~兩組獨立 QA（QA-A、QA-B）＋一組回修複驗；突變由實作者自列（第一輪 35 全紅；回修後 48 中 47 套用全紅，M9 由 N11／N12 取代）；~~ ~~兩組獨立 QA（QA-A、QA-B）＋第三組複驗（第一輪回修 6 項 PASS；第二輪回修 `1870472` 複驗進行中）；突變由實作者自列（第一輪 35 全紅；現行 58 中 57 套用全紅，M9 由 N11／N12 取代）；（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：`1870472` 回修））DEC-096／BACKLOG／PROJECT_STATE／HANDOFF 同步（本批）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；**AB-4r 已合併 PR #955（squash，main `d97afec9`，CI 綠；Fast checks 與 Slow tests 皆 success，head `935df34`）**；~~~~AB-4r 收尾 docs-only 同步（本批）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**NAV-1 已合併 PR #957（squash，main `5ff860b3`；Fast checks 與 Slow tests 皆 success，head `3f3c0b5d`）**；第三組兩輪回修複驗皆 PASS（無 BLOCKER／MAJOR；總管轉述）；客戶裁示 DEC-099（標的頁過渡切換方案 A）；**實機點驗待客戶，非 done-verified**（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~稽核報告（A／B／C＋V）；安全小修 S1 `188c20e7`／S2 `96880543`／S3 `7dbfaf4b`／S4 `8bc93e8e`／S5 `99e10bc6`；守衛同步 `3c1a7550`；QA 回修 `183dbdc3`；稽核報告 `73e60339`；修正 QA 1 MAJOR＋2 MINOR 已回修；DEC-100／BACKLOG §5.1.14（20 列）／PROJECT_STATE／HANDOFF 同步（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**xview（`CROSS-VIEW-DATA-CONSISTENCY-AUDIT` 稽核＋安全小修 S1～S5，DEC-100）已合併 PR #959（squash，main `c6ad4567`；Fast checks 與 Slow tests 皆 success，head `7a233144`）**；稽核報告（A／B／C＋V）；S1 `188c20e7`／S2 `96880543`／S3 `7dbfaf4b`／S4 `8bc93e8e`／S5 `99e10bc6`；守衛同步 `3c1a7550`；QA 回修 `183dbdc3`；稽核報告 `73e60339`（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**DEC-101 實作（`XV-H1-EXT`／`XV-H3`／`XV-C05`／`XV-H2-EXT`＋`XV-M1`／`XV-V1`；`XV-WATCHLIST-SCOPE` 部分處理）已合併 PR #961（squash，main `2e97482c`，CI 綠：Fast checks／Slow tests 皆 success，head `5783a59e`）**；細節見 DEC-101 實作紀錄；前批 xview #959 已合併（main `c6ad4567`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ DEC-102 四項實作＋ASOF 獨立 QA 兩輪回修（第二輪 0 BLOCKER／0 MAJOR）＋AI 總結 prompt 同步（QA M1）＋docs 同步（DECISIONS DEC-102 實作紀錄／BACKLOG／HANDOFF／PROJECT_STATE）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| exact current stopping point | ~~Stage C 已核准並落盤；**waiting_for_customer＝false**；尚未開始 Stage D（D0 實證檢查未開工）；PR 待開~~ ~~Stage C 已核准並合併；**waiting_for_customer＝false**；D0 實證報告已撰寫、兩組獨立 QA 修正已套用、PR #941 Draft 待 CI／Auto-Ship；Stage D 其餘批未開工（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~等待客戶核准 D1 線框；**waiting_for_customer＝true**；Stage D 其餘批未開工（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D1 線框已核准並落盤（DEC-090）；**waiting_for_customer＝false**；D2 可開工但尚未開工；Stage D 其餘批未開工（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~D2 已實作待合併／客戶驗收（Old→New 對等、手機與橫排視覺實機驗證**未做**；第一層為直排 radio，線框示意橫排，需客戶實機看後確認）；Stage D 其餘批未開工（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**waiting_for_customer＝true**：需客戶提供 Streamlit Cloud 完整 traceback，或回報 Reboot app 後是否恢復；D3～D5 凍結直到 D2 重新驗收；根因未確認（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**waiting_for_customer＝true（兩項）**：(1) 🔴 Customer Design Gate——客戶對 D2.5 設計文件的裁示；(2) D2 Cloud 啟動事故——客戶提供 Streamlit Cloud 完整 traceback 或回報 Reboot app 結果；D3～D5 凍結（待 D2.5 Design Gate 且待 D2 重新驗收）；根因未確認；D2 已合併 main，仍待客戶實機驗收（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~**waiting_for_customer＝false**（Design Gate 已裁示，DEC-092）；D2.5 設計裁示已落盤，進入實作批次規劃；Boot incident＝實機已恢復、根因未確認（boot smoke guard 保留）；尚未開始任何實作批次；本批 docs 未 commit／push（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~RS-1 研究完成；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 需客戶同意才開（BACKLOG `DEC092-RS2-CANDIDATES`）；AB-0 須客戶切換模型後才開工；本批 docs 未 commit／push（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-0 實作完成、停在 **PR 待開／待 CI／merge**；**waiting_for_customer＝false**（無 Stop Gate）；最終獨立複驗結果見 PR（本表不宣稱已通過）；RS-2 仍需客戶同意才開（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1 實作中途，**客戶指示停止本 session 以交接**（「請不要再繼續 AB-1 實作」）；WIP 草稿從未完整跑過測試／突變檢查／QA；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意才開（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1 實作與 QA 回修完成，docs 已同步，**等 PR #951 CI**；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意才開（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1 已合併（#951）；停在 **本 docs-only 同步 PR 待開**；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意才開（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a 實作完成，停在 **PR 待開／待 CI／待 merge**；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意才開；AB-2b 為 Decision Gate、不可自行開始（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a 已合併（#953）；停在 **本 docs-only 同步 PR 待開**；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意才開；AB-2b 為 Decision Gate、AB-4w 為 HI-5 Gate，不可自行開始（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r 實作與 QA 回修完成、docs 已同步（本地 commit）；停在 **AB-4r PR 待開／waiting CI**；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意；AB-2b（Decision Gate）、AB-4w（HI-5 Gate）不可自行開始（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r 已合併（#955，main `d97afec9`）；僅剩本 AB-4r 收尾 docs-only PR；**waiting_for_customer＝false**（無 Stop Gate）；RS-2 仍需客戶同意；AB-2b（Decision Gate）、AB-4w（HI-5 Gate）不可自行開始（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 實作完成、停在 **NAV-1 PR 待開／waiting CI**；第三組回修複驗進行中（勿視為已通過）；**客戶實機點驗為 NAV-1 驗收必要條件**（見 BACKLOG `NAV1-CLOUD-MOBILE-VERIFY`）；標的頁葉選擇待客戶裁示（`NAV1-TARGET-LEAF-SELECTOR`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 已合併 #957，停在本 docs-only 同步 PR（待開／待 CI）；**waiting_for_customer＝false**（無 Stop Gate）；**客戶實機點驗為 NAV-1 驗收必要條件、待客戶**（見 BACKLOG `NAV1-CLOUD-MOBILE-VERIFY`）；標的頁葉選擇客戶已裁示 A（DEC-099）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~稽核與安全小修完成，停在 **xview PR 待開／waiting CI**；**waiting_for_customer＝true（僅限下一接手點的三項客戶 Gate：`XV-H3`／`XV-H1-EXT`／`XV-ASOF`）**；內部技術 Gate 項可於客戶裁示前做（需 §-1 觸發／派工）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview 已合併 #959，停在本收尾 docs-only PR（待開／待 CI）；**waiting_for_customer＝true（僅限下一接手點的三項客戶 Gate：`XV-H3`／`XV-H1-EXT`／`XV-ASOF`）**；內部技術 Gate 項可於客戶裁示前做（需 §-1 觸發／派工）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-101 已落盤（docs-only）；實作組於 `ccr-fa5b6ded-9rhvoj` 進行中（未合併、未 CI）；**waiting_for_customer＝true（僅限 `XV-ASOF` 線框 Q1～Q3）**；其餘項不需等客戶（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-101）~~ ~~DEC-101 實作完成於 `ccr-fa5b6ded-9rhvoj`（HEAD `c882a299`＋本 docs commit），停在 **PR 待開／waiting CI**；**waiting_for_customer＝true（`XV-ASOF` 線框 Q1～Q3、`XV-OLDUI-FX-REASON`、`XV-LINE-VIX-LINE`）**（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-101 實作已合併 #961（main `2e97482c`）；停在收尾 docs-only PR；**waiting_for_customer＝true（`XV-ASOF` 線框 Q1～Q3、`XV-OLDUI-FX-REASON`、`XV-LINE-VIX-LINE`、`XV-FX-ROW-ACTION`）**（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~客戶已裁示 DEC-102 四項（**waiting_for_customer＝false**）；Scope Inflation Guard 入治理（DEC-103，`PROJECT_RULES.md` 第 23 節）；停在落盤 docs commit 後、四項實作前（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-102／DEC-103）~~ ~~DEC-102 已實作、PR #963 待 CI／合併（**waiting_for_customer＝false**）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-102 已合併（PR #963，main `6bdd9af6`）；狀態同步 docs-only PR 待 CI／合併；UI-M 未開工（**waiting_for_customer＝true**：UI-M 開工前需客戶切換 Model×Effort）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-M 已完成待合併（PR #965）；**waiting_for_customer＝true**：下一頁開工前需客戶切換 Model×Effort（DEC-084）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-M 已完成並合併（PR #965，main `3dad82e0`）；**waiting_for_customer＝true**：等客戶切換 Model×Effort（DEC-084）後才開 UI-T；客戶實機驗收（NAV1／ASOF／UI-M 項目）仍待（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-T 進行中（已完成落差盤點，停在 UI-T 文字線框草稿待客戶確認，`docs/vnext/NEWUI_D25_UIT_WIREFRAME_2026-10-29.md`）；**waiting_for_customer＝true（僅限 UI-T 線框確認；未回覆＝不核准、不動工）**；Model×Effort 已符合（Sonnet 5.5／Medium），不需客戶切換（DEC-106）；客戶實機驗收（NAV1／ASOF／UI-M 項目）仍待（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-106 治理偏差更正）；上一值保留）~~ ~~停在 **UI 視覺修正線框待客戶核准**（DEC-108）；**waiting_for_customer＝true（僅限此線框 §客戶待確認 5 題；未回覆＝不核准、不動工）**；**暫停 UI-H 其餘與 UI-ME 的正式視覺實作**；UI-T 已合併（#968）、客戶實機驗收（NAV1／ASOF／UI-M／UI-T 項目）仍待（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-108 視覺修正批次）；上一值刪除線保留）~~ **現行**：見上方「Resume Checkpoint 索引」exact current stopping point（`waiting_for_customer＝false`）（2026-10-29 有意識的更新，不是漏刪；決策者 客戶（DEC-109 一）；上一值刪除線保留） |
| next single action | ~~PR CI 綠燈→Auto-Ship→開新對話（依 DEC-088，context 已長）→新 session 先做 GitHub Verification Gate→從 D0（`NEWUI-STAGE-D0-EVIDENCE`）實證檢查開始（Model×Effort Check：Sonnet 5.5／Medium 為建議起點，依 DEC-084 重判）~~ ~~獨立 QA 複驗 D0 報告→開 Draft PR→CI 綠燈→Auto-Ship；~~ ~~（QA 已完成、PR #941 已開）#941 CI 綠燈→Auto-Ship；之後進 D1（導覽殼線框，**需客戶核准線框後**才可寫殼 UI code）；D3／D4／D5 可獨立於殼，但各自須先做 DEC-084 Model×Effort Check 並依報告第 9 節處理前置條件（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~客戶回覆後依回覆進 D2（須先做 DEC-084 Model×Effort 重判；D2 會碰 `tests/test_ia_v2_sidebar_nav.py` 逐字斷言，見 D0 報告 §5.3／§9）；未回覆＝不核准、不動工（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-090 PR CI 綠燈→Auto-Ship；之後進 D2（`NEWUI-STAGE-D2-SHELL-IMPL`）：先做 DEC-084 Model×Effort 重判，擴充 `tests/test_ia_v2_sidebar_nav.py`（逐字斷言，見 D0 報告 §5.3／§9），獨立 QA（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~唯一安全工作點＝D2 PR 合併（CI 綠燈）後，等客戶實機驗收殼；D3／D4／D5 可獨立進行，但各須先做 DEC-084 Model×Effort 重判；D6～D9 依賴殼（待 D2 驗收）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~客戶提供 Cloud 完整 traceback 或 Reboot 結果後再判斷；在此之前不動 D3～D5、不改 app.py／shared/ia_nav.py（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~唯一安全工作＝**等客戶對 D2.5 設計文件的裁示**（及 Cloud traceback／Reboot 結果）；⛔ 不得進 production UI code、不改 app.py／shared/ia_nav.py、不動 D3～D9、不刪舊 UI（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~唯一安全工作＝依 DEC-084 判定**第一個實作批次**（以 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 建議順序為準；任何批次須過 boot import smoke；批次需新 Customer Gate 者先停）；⛔ 不得一次開大批 product code、不刪舊 UI、不碰 HI-1～HI-6、不新增 API／MCP／外部來源、Sheet 寫入面（HI-5）須先符合 writer 治理（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））。**唯一明確：先做 RS-1（docs-only，Sonnet 5.5＋Medium，可立即執行）；AB-0 待客戶切 Opus 後才開工，不並列**~~ ~~唯一安全工作點＝**AB-0 Decision Digest 契約**，依 MODEL_EFFORT_POLICY 需 **Opus＋Medium**，**須客戶切換模型後才開工**（目前模型 Sonnet 5.5，不得自行開工）；RS-2 需客戶同意才開，不並列；⛔ 不得進 product code、不碰 HI-1～HI-6、不新增 API／MCP／外部來源（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-0 PR 開立 → CI 綠 → merge（依既有 Auto-Ship；merge 者把 BACKLOG `DEC092-DECISION-DIGEST-CONTRACT` 移入已結案）；之後下一個安全工作點＝**AB-1 Digest Builder**（PLAN §5 序 3：**Sonnet＋Medium**，Rule 3 一般 wiring；開工前依 DEC-084 Rule 8 重判，配置不同須在 Safe Checkpoint 停手等客戶「改好了」）；AB-1 規劃時一併處理 BACKLOG `AB1-RULE-ID-ALLOWLIST`／`AB1-RESTORE-DROPPED-FIELDS`／`AB-PORTFOLIO-ID-SEQUENCING`；⛔ 不碰 HI-1～HI-6、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**接手 AB-1**：讀本 HANDOFF＋`docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md` → 讀 WIP Draft PR 的 4 個檔 → 對照規格 B 節審查／補完 → 跑測試與突變檢查 → 兩組獨立 QA（對抗式＋語意）→ CI → merge → DEC-094／BACKLOG／PROJECT_STATE／HANDOFF 同步。⛔ 不碰 HI-1～HI-6、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`、不定義 `portfolio_id` 來源。若碰到 Risk Cap 讀取語意、新增來源或需規則語意 → 停手重判。**驗證 WIP 的步驟**：(1) `gh pr list --state open`（或 GitHub open PR 清單）找 `WIP(AB-1)` Draft PR；(2) 讀該 PR；(3) `git fetch origin && git diff origin/main...origin/ccr-fa5b6ded-9rhvoj --stat` 確認只動 4 個新檔；以 GitHub 實況為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**PR #951 CI 綠 → ready for review → merge（依既有 Auto-Ship；merge 者把 BACKLOG `AB1-BUILDER`／`AB1-RULE-ID-ALLOWLIST` 移入「3. 已結案」並附 PR／merge sha／main CI）**；之後下一個安全工作點＝依 BACKLOG／`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 順序（序 4 為 AB-2a，**但開工前須先讀該規格並依 DEC-084 Rule 8 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測**）。⛔ 不碰 HI-1～HI-6、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`、不定義 `portfolio_id` 來源（AB-4r）、不自行決定個股路徑／`flag_take_profit` 排位（`AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK` 等客戶）；碰 Risk Cap 讀取語意、新增來源或需規則語意 → 停手重判（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**開本 docs-only 同步 PR（Open PR 0，CI 綠→merge，依既有 Auto-Ship）**；其後下一個安全工作點＝依 BACKLOG／`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 順序（序 4 為 AB-2a，**但開工前須先讀該規格並依 DEC-084 Rule 8 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測**）。⛔ 不碰 HI-1～HI-6、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`、不定義 `portfolio_id` 來源（AB-4r）、不自行決定個股路徑／`flag_take_profit` 排位（`AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK` 等客戶）；碰 Risk Cap 讀取語意、新增來源或需規則語意 → 停手重判（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~開 AB-2a PR（Open PR 以 GitHub 實查為準，CI 綠→merge，依既有 Auto-Ship）；merge 後下一個安全工作點＝依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 順序（序 5 AB-4r 策略分類唯讀契約，PLAN 建議 Opus＋Medium；序 6 NAV-1 須先處理與 `ia_nav` 的風險）。**開工前須先讀該規格並依 DEC-084 Rule 8 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不確定就依 PLAN §5 順序並先讀規格，不得臆測**。⛔ **不可自行做**：AB-2b（新 AI 出口，Decision Gate）、AB-4w（HI-5 High Gate）、AB-5／AB-6（依賴 NAV-1）、RS-2（待客戶同意）、HI-1～HI-6、Risk Cap 數值顯示放行（`RC-VISIBILITY`）、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`、不自行定義 `portfolio_id` 來源（AB-4r 才定義）、不自行決定個股路徑／`flag_take_profit` 排位（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a 已合併（#953）；先開本 docs-only 同步 PR（Open PR 以 GitHub 實查為準，CI 綠→merge，依既有 Auto-Ship）；之後下一個安全工作點＝依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 順序（序 5 AB-4r 策略分類唯讀契約，PLAN 建議 Opus＋Medium；序 6 NAV-1 須先處理與 `ia_nav` 的風險）。**開工前須先讀該規格並依 DEC-084 Rule 8 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不確定就依 PLAN §5 順序並先讀規格，不得臆測**。⛔ **不可自行做**：AB-2b（新 AI 出口，Decision Gate）、AB-4w（HI-5 High Gate）、AB-5／AB-6（依賴 NAV-1）、RS-2（待客戶同意）、HI-1～HI-6、Risk Cap 數值顯示放行（`RC-VISIBILITY`）、不新增 API／MCP／外部來源、不改 `app.py`／`shared/ia_nav.py`、不自行定義 `portfolio_id` 來源（AB-4r 才定義）、不自行決定個股路徑／`flag_take_profit` 排位（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~開 AB-4r PR → CI 綠 → merge（依既有 Auto-Ship）。~~ ~~AB-4r 已合併（#955，main `d97afec9`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。**AB-4r 合併後** → 依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 下一序＝**序 6 NAV-1 四頁導覽殼替換（UI）**：PLAN 建議 **Sonnet＋Medium 起判**，因 Cloud 啟動行為沙箱無法重現、開工重判（Rule 5 可能升 **Opus＋Medium**）；開工前須先處理 PLAN §8.2 五項風險（boot incident 同模組、必過 boot import smoke 並擴充新 import、客戶實機點驗、舊 UI 與預設入口不變、一次一檔），且偏離 wireframe 須先出草稿；📌 **NAV-1 須納入 DEC-097**（客戶 2026-10-28：手機底部固定 4 按鈕；舊 UI 從一般使用者預設畫面／導航隱藏但不刪、不破壞 rollback、不等於通過 Old UI Removal Gate；BACKLOG `NAV1-DEC097-REQS`；與 PLAN「N2 頂端控制列」是否衝突待 NAV-1 規劃查證）（2026-10-28 append）。**開工前須依 DEC-084 Rule 8 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測**。⛔ **仍待客戶、不得自行啟動**：AB-2b（新 AI 出口，Decision Gate）、AB-4w（HI-5 High Gate）、RS-2（待客戶同意）、HI-1～HI-6、EPS×PE（High Gate）、台股／國際趨勢正式定義（High Gate）、舊 UI Removal Gate（舊 UI 不可刪）、D2 boot 根因（未確認）；AB-4r 接線（`AB4R-WIRE-BUILDER`）亦不預設於序 6 前開工（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 PR 合併後 → `CROSS-VIEW-DATA-CONSISTENCY-AUDIT`（開工前依 DEC-084 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測）。⛔ **仍待客戶、不得自行啟動**：AB-2b（Decision Gate）、AB-4w（HI-5 High Gate）、RS-2（待客戶同意）、HI-1～HI-6、EPS×PE、台股／國際趨勢正式定義、舊 UI Removal Gate（舊 UI 不可刪；NAV-1 不構成通過）、D2 boot 根因（未確認）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`CROSS-VIEW-DATA-CONSISTENCY-AUDIT`（NAV-1 已合併，可啟動；開工前依 DEC-084 重判 Model×Effort，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測）。⛔ **仍待客戶 Gate、不得自行啟動**：AB-2b（Decision Gate）、AB-4w（HI-5 High Gate）、RS-2（待客戶同意）、HI-1～HI-6、EPS×PE、台股／國際趨勢正式定義、舊 UI Removal Gate（舊 UI 不可刪；NAV-1 不構成通過）、D2 boot 根因（未確認）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~開 xview PR → CI 綠 → merge（依既有 Auto-Ship）；**下一接手點＝待客戶裁示 `XV-H3`（美股與台股直接相加：推薦先排除並標紅列出）／`XV-H1-EXT`（部分失敗／燈全⚪／無現價時是否仍說「續抱」）／`XV-ASOF`（價格 as_of／來源顯示＝欄位增減須先線框；stale 價是否計入）**，請示須附推薦方案。客戶裁示前可做的內部技術 Gate 排序建議（各須 §8＋獨立 QA＋DEC-084 重判）：① `XV-C05` 必在 `AB4R-WIRE-BUILDER` 前；② `XV-H2-EXT`＋`XV-M1`（HIGH 行為面，同批）；③ MED 依序 `XV-X1`、`XV-C02`、`XV-C01`、`XV-C13`、`XV-M3`（需部署端實測）、`XV-M5`、`XV-M4`（資料語意，範圍附推薦方案）、`XV-C03`／`XV-C04`（定加權規則／改涵蓋範圍時轉問客戶）。⛔ **仍待客戶 Gate、不得自行啟動（不變）**：AB-2b、AB-4w、RS-2、HI-1～HI-6、EPS×PE、台股／國際趨勢正式定義、舊 UI Removal Gate（舊 UI 不可刪）、D2 boot 根因（未確認）、NAV1 實機點驗（`NAV1-CLOUD-MOBILE-VERIFY`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**待客戶裁示 `XV-H3`（美股與台股直接相加：推薦先排除並標紅列出）／`XV-H1-EXT`（部分失敗／燈全⚪／無現價時是否仍說「續抱」）／`XV-ASOF`（價格 as_of／來源顯示＝欄位增減須先線框；stale 價是否計入）**，請示須附推薦方案。客戶裁示前可先做內部技術 Gate，順序：① `XV-C05`（必在 `AB4R-WIRE-BUILDER` 前）→ ② `XV-H2-EXT`＋`XV-M1`（同批）→ ③ MED 項（`XV-X1`、`XV-C02`、`XV-C01`、`XV-C13`、`XV-M3`、`XV-M5`、`XV-M4`、`XV-C03`／`XV-C04`）；各項開工前依 DEC-084 重判 Model×Effort，並走 §8＋獨立 QA。⛔ 其餘待客戶 Gate 不變（見 unresolved true Stop Gates 列）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~實作組完成 DEC-101 實作項 → 獨立 QA（含突變）→ PR／CI → Auto-Ship；同時等客戶回覆~~ ~~開 DEC-101 實作 PR → CI 綠燈 → Auto-Ship（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；同時等客戶回覆 `XV-OLDUI-FX-REASON`（推薦 B）／`XV-LINE-VIX-LINE`（推薦資料不足時只陳述 VIX 事實）與 `XV-ASOF` 線框（`docs/vnext/NEWUI_D25_XVIEW_ASOF_WIREFRAME_2026-10-28.md` §8：「Q1 A｜Q2 A｜Q3 A」或指定修改），確認後才做 L3 非顯示鍵＋UI；⛔ 外幣換算（`FX-CANONICAL-GATE`）、canonical identity／schema／新 provider／公式／投資語意變更須另停 Gate；基金稽核在姊妹 repo（`FUND-REPO-XVIEW-AUDIT`）（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-101）~~ ~~待客戶裁示 `XV-ASOF` 線框 Q1～Q3（`docs/vnext/NEWUI_D25_XVIEW_ASOF_WIREFRAME_2026-10-28.md` §8）、`XV-OLDUI-FX-REASON`（推薦 B）、`XV-LINE-VIX-LINE`（推薦資料不足時只陳述 VIX 事實）、`XV-FX-ROW-ACTION`（推薦保留結論＋加註「停利未判：外幣」）；其後內部技術 Gate 候選（`XV-X1` 等，開工前依 DEC-084 重判）；`FUND-REPO-XVIEW-AUDIT` 未開始；⛔ 外幣換算（`FX-CANONICAL-GATE`）、canonical identity／schema／新 provider／公式／投資語意變更須另停 Gate（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-102 四項實作（ASOF＋三項小修，開工前依 DEC-084 重判 Model×Effort）→ 獨立 QA → PR → CI；完成後依主線優先序繼續「四頁完成 → One AI Brain / Decision Digest 接線 → 資料一致與必要護欄 → 實機驗收」（`PROJECT_RULES.md` 第 23 節）；⛔ 不建立新 Stage；新發現依第 23 節分 P0／P1／P2，P2 只登記（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-102／DEC-103）~~ ~~PR #963 CI 綠→合併→狀態同步；之後依主線優先序「四頁完成 → One AI Brain／Decision Digest 接線 → 資料一致與必要護欄 → 實機驗收」，唯一下一步＝**UI-M（📊 市場頁內容）**——`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7「UI-M／UI-T／UI-H／UI-ME 四頁內容（UI）」（前置 NAV-1 已合併 #957、Cross-View 稽核已完成 #959；一批一頁、列序第一＝UI-M；依 A 規格與 wireframe 落地、缺值一律 ⬜、不夾帶 HI；與 wireframe 一致時不需新 Customer Gate）；**開工前依 DEC-084 重判 Model×Effort**（計畫建議 Sonnet＋Medium）。⚠️ 「列序第一＝下一頁」為實作組讀法（計畫表未明寫四頁先後），單組（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~UI-M（📊 市場頁內容）；開工前依 DEC-084 重判 Model×Effort（計畫表建議 Sonnet＋Medium），需等客戶切換（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~下一個主線 P1：`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7 剩餘頁（UI-T 🎯 標的 → UI-H 💼 持股 → UI-ME 👤 我的，一批一頁）與序 8（AB-5／AB-6）。**唯一下一步＝UI-T**（含驗收條件 `UI-T-ACCEPT-NAV1-TRANSITION`：移除 NAV-1 過渡切換）；**開工前依 DEC-084 重判 Model×Effort、等客戶切換**。⚠️ 「UI-T 排在 UI-H 之前」為撰寫組依計畫表列序（UI-M／UI-T／UI-H／UI-ME）與 UI-H 需 AB-4r 的讀法，單組、未經第二組驗證；計畫表本身未明寫四頁先後（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**建議下一步（依計畫表列序）＝UI-T**（🎯 標的頁；含驗收條件 `UI-T-ACCEPT-NAV1-TRANSITION`：移除 NAV-1 過渡切換）；**開工前客戶可改序**，且須依 DEC-084 重判 Model×Effort、~~（2026-10-29 刪除線配對修正：PR #970 加入此值時漏劃本段，造成與下一值同時呈現；有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） ~~等客戶切換~~ ~~（現況已符合則靜默繼續，不等客戶切換，DEC-106）。後續：UI-H 💼 持股 → UI-ME 👤 我的（一批一頁）與序 8（AB-5／AB-6）。⚠️ 「UI-T 排在 UI-H 之前」為單組讀法（計畫表 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7 未明寫四頁先後；依列序 UI-M／UI-T／UI-H／UI-ME 與 UI-H 需 AB-4r），未經第二組驗證（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~客戶核准修正版線框後，依線框 §E 順序施工（E0 全站殼層→E1 📊→E2 🎯→E3 💼＝UI-H→E4 UI-ME；每批獨立 QA 對照 §D 守恆表；開工前依 DEC-084／DEC-106 比對 Model×Effort）；客戶未回覆前不得進 UI code（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-108 視覺修正批次）；上一值刪除線保留）~~ **現行**：見上方「Resume Checkpoint 索引」next single action（2026-10-29 有意識的更新，不是漏刪；決策者 客戶（DEC-109 一）；上一值刪除線保留） |
| tests／CI 已完成 | ~~#938 Fast checks／Slow tests 綠燈；#940 已合併；D0 期間沙箱實跑 `test_p04_hold_view`＋`test_p04_hold_v2_cards`＝1435 passed、`test_ia_v2_sidebar_nav`＋`test_c3_layering_guard`＝41 passed（均未改 code）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；#941 Fast checks／Slow tests success（已合併 main `75f9c3c7`）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；AB-0（`e005e98c`）執行組沙箱實跑：契約測試 353 passed、fast lane 31,186 passed／62 skipped（CI 未跑）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~#938 Fast checks／Slow tests 綠燈；#940 已合併；D0 期間沙箱實跑 `test_p04_hold_view`＋`test_p04_hold_v2_cards`＝1435 passed、`test_ia_v2_sidebar_nav`＋`test_c3_layering_guard`＝41 passed（均未改 code）；#941 Fast checks／Slow tests success（已合併 main `75f9c3c7`）；**AB-0 #949 已合併，PR CI 綠（總管轉述，run id 未查）**；AB-0 執行組沙箱：契約測試 353 passed、fast lane 31,186 passed／62 skipped（1 項需 `markdown_it`、沙箱未安裝而 deselect）、突變 77/77 killed（執行組自跑）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**AB-1 沙箱（Python 3.13，實作者回報，未獨立重跑）**：突變 98/98 killed（實作者自列）；兩組獨立 QA 已跑，結論見 PR #951／DEC-094；AB-0 #949 已合併（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**AB-1 #951 PR CI 綠（run 1775，總管轉述）、已合併**；AB-1 沙箱（Python 3.13，實作者回報，未獨立重跑）：突變 98/98 killed（實作者自列）；AB-0 #949 已合併（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a **沙箱（Python 3.13，實作者回報，未獨立重跑）**：突變 356 個＝348 killed／8 等價（逐一論證）／0 倖存（實作者自列）；QA 紅隊三輪另自行設計突變（共約 170 個，總管轉述）；AB-1 #951 已合併（CI 綠 run 1775，總管轉述）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a **沙箱（Python 3.13，實作者回報，未獨立重跑）**：突變 356 個＝348 killed／8 等價（逐一論證）／0 倖存（實作者自列）；QA 紅隊三輪另自行設計突變（共約 170 個，總管轉述）；**AB-2a #953 已合併，CI 綠（Fast checks 與 Slow tests 皆 success）**；PR #953 CI 首輪紅燈兩項：(1) AB-2a 測試 `test_a8` 的 Python 3.11 `ValueError`／3.13 `TypeError` 差異（已修）；(2) `test_c1_observability::test_old_rows_unchanged_after_append` 與 cron 資料耦合（main `aacdb9e` 起 base 即紅，非 AB-2a 引入；只改該測試，一併併入 #953）。規格檔仍寫「回修版未經第二組獨立複驗」與實況一致，第四輪小修只經實作者自驗。AB-1 #951 已合併（CI 綠 run 1775，總管轉述）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ AB-4r **沙箱（Python 3.13，實作組回報，未獨立重跑）**：突變清單由實作者自列——~~第一輪 35 個全紅；回修後 48 個中 47 個套用全紅，M9 由 N11／N12 取代；兩組獨立 QA＋一組回修複驗（總管轉述）。~~ ~~第一輪 35 個全紅；現行 58 個中 57 個套用全紅，M9 由 N11／N12 取代；兩組獨立 QA＋第三組複驗（第一輪回修 6 項 PASS；第二輪回修 `1870472` 複驗進行中）（總管轉述）。（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：`1870472` 回修））撰寫組沙箱無 pytest，未重跑。前批：AB-2a #953 CI 綠（Fast checks 與 Slow tests 皆 success）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r #955 Fast checks／Slow tests（AppTest, informational）皆 success（head `935df34`）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 **沙箱（實作組回報，未獨立重跑）**：突變 40 項（M1–M26＋N1–N14）全轉紅，清單由實作者自列；QA-A／QA-B 已完成、第三組回修複驗進行中（總管轉述）；CI 未跑（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 PR #957：Fast checks 與 Slow tests 皆 success（head `3f3c0b5d`，總管於 GitHub 實查）；突變 40 項由實作者自列、未獨立複跑；QA-A／QA-B 完成、第三組兩輪回修複驗皆 PASS（總管轉述）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview：沙箱單元測試與突變（實作者與 QA 各自自列，未獨立複跑；總管轉述）；修正 QA 1 MAJOR＋2 MINOR 已回修（回修後未再經第二組複驗）；撰寫組未重跑（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview PR #959：Fast checks 與 Slow tests 皆 success（head `7a233144`，總管於 GitHub 實查）；沙箱單元測試與突變由實作者與 QA 各自自列、未獨立複跑；修正 QA 1 MAJOR＋2 MINOR 已回修（回修後未再經第二組複驗）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ DEC-101 實作 PR #961：Fast checks 與 Slow tests 皆 success（head `5783a59e`，總管於 GitHub 實查）；沙箱 fast lane 32325 passed／1 環境失敗（z59）為總管轉述、未獨立複跑（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| tests／CI 尚未完成 | ~~本 docs-only PR 的 CI（PR 尚未開）~~ ~~D0 docs-only PR #941（Draft）的 CI（以 GitHub 實查為準）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D1 docs-only PR（待開 Draft）的 CI（開 PR 後以 GitHub 實查為準）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~DEC-090 docs-only PR（待開 Draft）的 CI（開 PR 後以 GitHub 實查為準）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~D2 殼實作 PR 的 CI（PR 未開）；Streamlit 1.56 floor 未實跑（沙箱 1.59.2）；手機／橫排視覺實機驗證未做（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本批 D2.5 docs-only PR 的 CI（PR 待開，開後以 GitHub 實查為準）；Streamlit 1.56 floor 未實跑（沙箱 1.59.2）；手機／橫排視覺實機驗證未做；D2 Cloud 啟動事故根因未確認（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本批 DEC-092 docs-only PR 的 CI（PR 待開，開後以 GitHub 實查為準）；Streamlit 1.56 floor 未實跑（沙箱 1.59.2）；D2 Cloud 啟動事故根因未確認（實機已恢復）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~AB-0 PR 的 CI（PR 待開；開後以 GitHub 實查為準）；執行組沙箱：契約測試 353 passed、fast lane 31,186 passed／62 skipped（1 項需 `markdown_it`、沙箱未安裝而 deselect，該項待 CI 實跑）、突變 77/77 killed（執行組自跑）；AB-0 最終獨立複驗（見 PR）；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**AB-1 WIP 從未完整跑過測試、突變檢查、獨立 QA**；AB-1 的 CI 未跑；沙箱缺 `markdown_it`（fast lane 須 deselect 1 項，待 CI 實跑）；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**PR #951 的 CI 未跑完／未確認**（CI 為 Python 3.11，沙箱為 3.13，3.11 未實跑）；QA 回修後**未重跑**突變；沙箱缺 `markdown_it`（fast lane 須 deselect 1 項，待 CI 實跑）；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**QA 回修後突變未重跑**（CI 綠不涵蓋突變）；沙箱缺 `markdown_it`（fast lane 須 deselect 1 項）；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**AB-2a 的 PR 與 CI 未開／未跑**（CI 為 Python 3.11，沙箱為 3.13，3.11 未實跑；Unicode `Cn` 判定依版本，舊環境可能過度拒收）；沙箱缺 `markdown_it`（fast lane 須 deselect 1 項，待 CI 實跑）；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-2a #953 CI 已綠；本 docs-only 同步 PR 的 CI 尚未開跑；Unicode `Cn` 判定依 Python 版本屬 fail-closed 設計（不會漏擋）；沙箱 Python 3.13 與 CI 3.11 不同、突變仍為實作者自列；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**AB-4r PR 未開、CI 未跑**（CI Python 3.11，沙箱 3.13，3.11 未實跑）；突變為實作者自列、未獨立複跑；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 AB-4r 收尾 docs-only PR 的 CI；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1 PR 的 CI（未開）；第三組回修複驗；Cloud 冷啟動與手機實機未驗；~~ ~~本 docs-only PR 的 CI；**客戶實機點驗（Cloud 冷啟動與手機實機）未完成**；Streamlit 1.56 floor 未實跑（沙箱 1.59.2）；D2 Cloud 啟動事故根因未確認（實機已恢復，boot smoke guard 保留）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~xview PR 的 CI（未開）；Cloud 未驗（快取／冷卻行為僅讀碼＋單元測試）；部署端網路未驗；**客戶實機點驗（NAV1）未完成**；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本收尾 docs-only PR 的 CI；~~ ~~DEC-101 實作 PR 的 CI（PR 待開）；Streamlit Cloud／真 LINE／真 AI／客戶 Sheet 有無外幣未驗（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；**客戶實機點驗（NAV1，`NAV1-CLOUD-MOBILE-VERIFY`）未完成**；Cloud 未驗（快取／冷卻行為僅讀碼＋單元測試）；部署端網路未驗；Streamlit 1.56 floor 未實跑；D2 Cloud 啟動事故根因未確認（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本收尾 docs-only PR 的 CI；**客戶實機點驗（NAV1，`NAV1-CLOUD-MOBILE-VERIFY`）未完成**；Streamlit Cloud／真 LINE／真 AI／客戶 Sheet 有無外幣未驗（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~PR #963 的 CI~~ ~~#963 CI 綠（Fast／Slow 皆 success，run 40806741940；總管實查）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；**待客戶實機點驗**：NAV1（`NAV1-CLOUD-MOBILE-VERIFY`）＋**XV-ASOF**（盤中行為：盤中是否出現當日未收盤 K、字樣是否仍為「盤中或收盤未確認」；部署時區；Streamlit Cloud 快取下 `attrs["price_src"]` 是否保留（掉了會顯示「來源：⬜ 未提供」）；手機排版：🔬 P1／P2／葉2 表頭與 💼 ① E17／⑤ 小字換行）；真 LINE／真 AI 未驗（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ UI-M #965 已合併；**待客戶實機點驗（UI-M）**：Streamlit Cloud 冷啟動；手機排版；Streamlit 1.56 floor（沙箱僅 1.59.2 驗）；圖 A／B 載入後一次畫 4 張是否偏重（若偏重屬版面異動須先草稿）；更新報告展開後是否列 Risk Cap 寫檔值（現行行為）；指標危險度指路句是否清楚。其餘仍待：NAV1（`NAV1-CLOUD-MOBILE-VERIFY`）與 XV-ASOF 實機點驗、真 LINE／真 AI 未驗（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| unresolved true Stop Gates | ~~無現行 Stop Gate（Stage C 已核准）；下一個客戶 Gate＝D1 導覽殼線框（G1＝C）完成後需客戶核准線框；HI-1～HI-6 另走 High Gate；輕量確認 Q1～Q4 未回覆＝維持現況／暫行~~ ~~🔴 D1 導覽殼線框核准 Gate：stop reason＝G1＝C 的殼線框須客戶核准才可寫殼 UI code；waiting_for_customer＝true；exact customer action＝依線框 §1.1／§1.4 回覆格式；exact resume condition＝客戶回覆；未回覆＝不核准、不動工。HI-1～HI-6 另走 High Gate；輕量確認 Q1～Q4 未回覆＝維持現況／暫行（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無現行客戶 Stop Gate（D1 線框已核准，DEC-090）；HI-1～HI-6 另走 High Gate；輕量確認 Q1～Q4 未回覆＝維持現況／暫行（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~🔴 D2 啟動事故：stop reason＝Cloud 啟動 ImportError 根因未確認、缺 Cloud traceback；waiting_for_customer＝true；exact customer action＝提供 Cloud 完整 traceback 或回報 Reboot app 後是否恢復；exact resume condition＝客戶回覆；未回覆＝D3～D5 維持凍結（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~🔴 Customer Design Gate（DEC-091）：stop reason＝D2.5 設計規格須客戶核准才可進實作；waiting_for_customer＝true；exact customer action＝裁示 D2.5 設計文件（含 D2 殼處置、批次重排等少量問題，見設計文件）；exact resume condition＝客戶回覆；未回覆＝不核准、不動工。🔴 D2 啟動事故（同前）：未回覆＝D3～D5 維持凍結。HI-1～HI-6 另走 High Gate（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~無現行客戶 Stop Gate（Customer Design Gate 已裁示，DEC-092）；Boot incident 根因未確認但實機已恢復（非 Stop Gate，保留 boot smoke guard）；後續另走 Gate 者：台股／國際趨勢正式定義（High）、EPS×PE（High）、Risk Cap 正式核准、策略分類 Sheet 寫入面（HI-5）、產業趨勢新來源（Customer Gate）；HI-1～HI-6 未核准（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~無現行客戶 Stop Gate；**客戶待辦不變**：RS-2 需客戶同意才開（`DEC092-RS2-CANDIDATES`）；AB-2b（新 AI 出口，Decision Gate）與 AB-4w（策略分類寫入面，HI-5 High Gate）需各自 Gate；Boot incident 根因未確認但實機已恢復（非 Stop Gate，boot smoke guard 保留）；舊 UI Removal Gate 有效；另走 Gate 者：台股／國際趨勢正式定義（High）、EPS×PE（High）、Risk Cap 正式核准、產業趨勢新來源（Customer Gate）；HI-1～HI-6 未核准（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無現行客戶 Stop Gate；**客戶待辦不變**：RS-2 需客戶同意才開（`DEC092-RS2-CANDIDATES`）；AB-2b（新 AI 出口，Decision Gate）與 AB-4w（策略分類寫入面，HI-5 High Gate）需各自 Gate；Boot incident 根因未確認但實機已恢復（非 Stop Gate）；舊 UI Removal Gate 有效（舊 UI 不可刪）；另走 Gate 者：台股／國際趨勢正式定義（High）、EPS×PE 研究框架（High）、Risk Cap 正式核准、產業趨勢新來源（Customer Gate）；趨勢＝⬜ 尚未定義、產業趨勢 AI 不判斷；HI-1～HI-6 未核准（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無現行客戶 Stop Gate；**客戶待辦不變**：RS-2 需客戶同意才開（`DEC092-RS2-CANDIDATES`）；AB-2b（新 AI 出口，Decision Gate）與 AB-4w（策略分類寫入面，HI-5 High Gate）需各自 Gate；Risk Cap 正式核准／`RC-VISIBILITY` 未核准（AB-2a 因此不顯示 Risk Cap 數值）；Boot incident 根因未確認但實機已恢復（非 Stop Gate）；舊 UI Removal Gate 有效（舊 UI 不可刪）；另走 Gate 者：台股／國際趨勢正式定義（High）、EPS×PE 研究框架（High）、產業趨勢新來源（Customer Gate）；HI-1～HI-6 未核准（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無現行客戶 Stop Gate；**客戶待辦不變**：RS-2 需客戶同意（`DEC092-RS2-CANDIDATES`）；AB-2b（Decision Gate）與 AB-4w（HI-5 High Gate；送 Gate 時須先以商業語言告知 Sheet 會多 `strategy_class` 分頁，`AB4R-HI5-NOTICE`）需各自 Gate；Risk Cap 正式核准／`RC-VISIBILITY` 未核准；Boot incident 根因未確認但實機已恢復（非 Stop Gate）；舊 UI Removal Gate 有效；台股／國際趨勢正式定義（High）、EPS×PE（High）、產業趨勢新來源（Customer Gate）；HI-1～HI-6 未核准（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~新增客戶 Gate：`XV-H3`／`XV-H1-EXT`／`XV-ASOF`（待客戶裁示，附推薦方案）；其餘客戶待辦不變：RS-2、AB-2b、AB-4w（`AB4R-HI5-NOTICE`）、`RC-VISIBILITY`、舊 UI Removal Gate、台股／國際趨勢正式定義、EPS×PE、產業趨勢新來源、HI-1～HI-6、NAV1 實機點驗；Boot incident 根因未確認（非 Stop Gate）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`XV-H3`／`XV-H1-EXT` 已裁示（DEC-101）；🔴 `XV-ASOF` 線框待客戶確認（未回覆＝不核准、不動工）；🔴 新增 `XV-OLDUI-FX-REASON`（推薦 B）、`XV-LINE-VIX-LINE`（推薦資料不足時只陳述 VIX 事實）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））； 🔴 新增 `XV-FX-ROW-ACTION`（推薦保留結論＋加註「停利未判：外幣」，不改 ⬜）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；`FUND-REPO-XVIEW-AUDIT` 未開始；新增 `FX-CANONICAL-GATE`（未開始）；其餘客戶待辦不變：RS-2、AB-2b、AB-4w（`AB4R-HI5-NOTICE`）、`RC-VISIBILITY`、舊 UI Removal Gate、台股／國際趨勢正式定義、EPS×PE、產業趨勢新來源、HI-1～HI-6、NAV1 實機點驗；過期價是否計入市值／損益／停利（報告 G4）未裁示；Boot incident 根因未確認（非 Stop Gate）（2026-10-28 有意識的更新，不是漏刪，決策者 客戶；DEC-101）~~ ~~DEC-102 四項已裁示並實作；仍待客戶：過期價是否計入市值／損益／停利（報告 G4）、`XV-OLDUI-AI-CARD-HOLD`（舊 UI 凍結，客戶 Gate）、`FX-CANONICAL-GATE`、`FUND-REPO-XVIEW-AUDIT`、RS-2、AB-2b、AB-4w、`RC-VISIBILITY`、舊 UI Removal Gate、台股／國際趨勢正式定義、EPS×PE、產業趨勢新來源、HI-1～HI-6、NAV1／ASOF 實機點驗（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~🔴 **UI-CORRECTION-WIREFRAME 線框待客戶核准**（DEC-108；stop reason＝版面／資訊階層異動須先草稿，CLAUDE.md §-1.5.D v3 §03-2 ①；exact customer action＝回覆「1 A｜2 A｜…」；exact resume condition＝客戶回覆；未回覆＝不核准、不動工、UI-H 其餘與 UI-ME 視覺實作暫停）；其餘客戶待辦不變（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-108 視覺修正批次）；上一值刪除線保留）~~ **現行**：見上方「Resume Checkpoint 索引」unresolved true Stop Gates（`UI-CORRECTION-WIREFRAME` 已 superseded BY DEC-109）（2026-10-29 有意識的更新，不是漏刪；決策者 客戶（DEC-109 一）；上一值刪除線保留） |
| uncommitted／unpushed work | ~~無~~ ~~本批 docs 變更尚未 commit／push（待獨立 QA 後由總管處理）~~ ~~已 commit／push（commit `358acba`，PR #941 Draft）；兩組獨立 QA 後的修正（D0 報告／PROJECT_STATE／HANDOFF／BACKLOG）已套用於工作樹，**尚未 commit**（由總管處理）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~D1 線框與 docs 同步（BACKLOG／HANDOFF／PROJECT_STATE）已有 WIP commit `676ec53`；其後的三輪 QA 修正與本次同步尚未 commit（由總管處理）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無（#942 已合併）；DEC-090 落盤變更已 commit、未 push（由總管處理）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~D2 code commit `f413c52` 與本 docs commit 皆已 commit、**未 push**（由總管處理）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本批 docs 變更（DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF）未 commit、未 push（由總管統一提交）；另有別組產出之 untracked `docs/vnext/NEWUI_D25_*.md`、`docs/vnext/d25_wireframes/`（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本批 docs 變更（DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF）未 commit、未 push（由總管統一提交）；另有別組產出之其他 docs 變更（`docs/vnext/*`）（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~AB-0 code 已 commit（`e005e98c`）；本次 docs 同步（C §11、DECISIONS DEC-093、BACKLOG、PROJECT_STATE §44、HANDOFF）未 commit、未 push（由總管提交）；工作樹另有他組對 `shared/decision_digest.py`／契約測試的未 commit 修改（最終複驗中）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~工作樹：本次 docs 同步（HANDOFF／BACKLOG／PROJECT_STATE／`docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md`）未 commit（由總管提交）；**4 個 untracked AB-1 WIP 檔**（`shared/decision_digest_rules.py`、`src/services/decision_digest_builder.py`、`tests/test_decision_digest_rules.py`、`tests/test_decision_digest_builder.py`，共 1,415 行）＝**不可信草稿**，將於本 docs PR 合併後以 `WIP(AB-1)` 標示的 Draft PR 存於 branch `ccr-fa5b6ded-9rhvoj`；**以 GitHub 實況為準**（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 docs 同步在本地 commit、**未 push**（由總管處理）；AB-1 實作 commits 是否已在遠端以 GitHub 實查為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 docs 同步在本地 commit、**未 push**（由總管處理）；AB-1 實作已於遠端合併為 #951（squash `6a4c0628`）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 docs 同步在本地 commit、**未 push**（由總管處理）；AB-2a 實作 commits（`949d824`、`9e129d3`、`8eb90c3`、`8e7cfc7`）在本地分支，是否已在遠端以 GitHub 實查為準（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 docs 同步在本地 commit、**未 push**（由總管處理）；AB-2a 實作已於遠端合併為 #953（squash `5c9b2750`）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-4r 實作 commits `c2c3486`、`eb87591` 與本 docs 同步 commit 均在本地分支~~ ~~AB-4r 實作 commits `c2c3486`、`eb87591`、`1870472` 與 docs 同步 commits 均在本地分支（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：`1870472` 回修））、**未 push**（由總管處理）；遠端以 GitHub 實查為準（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無（本 docs-only commit 已 push）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~本 docs 同步 commit 隨 NAV-1 分支 push；NAV-1 實作 commits 是否已在遠端以 GitHub 實查為準（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無（本 docs-only commit 提交後即 push）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無（本 docs-only commit 提交後即 push）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~無（本 docs-only commit 提交後即 push）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 無（本 docs-only commit 提交後即 push）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| relevant evidence location | `docs/DECISIONS.md` DEC-089（逐字裁示）、`docs/BACKLOG.md` `NEWUI-STAGE-D-*`、`docs/vnext/NEWUI_STAGE_B_DRAFT_2026-10-26.md`（B9.4／B9.8）、PR #938／#940；**新增 `docs/vnext/NEWUI_STAGE_D0_EVIDENCE_2026-10-26.md`（D0 實證報告，含 Stage B 草稿更正清單 E1～E7、E10（E8／E9 經 QA 移出））**；~~**新增 `docs/vnext/NEWUI_D1_SHELL_WIREFRAME_2026-10-26.md`（D1 導覽殼線框草稿，待客戶核准）**（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**`docs/vnext/NEWUI_D1_SHELL_WIREFRAME_2026-10-26.md`（D1 導覽殼線框，已核准，見 DEC-090）**（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~**`docs/DECISIONS.md` DEC-091（逐字客戶指示）、`docs/vnext/NEWUI_D25_A_FOUR_PAGE_SPEC_2026-10-27.md`、`NEWUI_D25_B_COVERAGE_2026-10-27.md`、`NEWUI_D25_C_AI_BRAIN_DATA_2026-10-27.md`、`docs/vnext/d25_wireframes/`（待客戶 Design Gate）**（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））~~ ~~**`docs/DECISIONS.md` DEC-092（逐字客戶裁示）、DEC-091；`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5／§6、`NEWUI_D25_A／B／C_*`、`docs/vnext/d25_wireframes/`；`docs/BACKLOG.md` `DEC092-*`**（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~**`shared/decision_digest.py`、`tests/test_decision_digest_contract.py`；`docs/DECISIONS.md` DEC-093（AI 總管內部）、DEC-092；`docs/vnext/NEWUI_D25_C_AI_BRAIN_DATA_2026-10-27.md` §11；`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5；`docs/BACKLOG.md` `DEC092-DECISION-DIGEST-CONTRACT`、`AB1-*`、`AB-PORTFOLIO-ID-SEQUENCING`、`AB0-*`**（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**`docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md`（AB-1 調查結論＋已定案設計）；`shared/decision_digest.py`、`tests/test_decision_digest_contract.py`（已合併 #949）；`docs/DECISIONS.md` DEC-093（AI 總管內部）、DEC-092；`docs/vnext/NEWUI_D25_C_AI_BRAIN_DATA_2026-10-27.md` §11；`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5；`docs/BACKLOG.md` `AB1-BUILDER`、`AB1B-EXPOSE-AS-OF-AND-WRAPPER`、`AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK`、`AB1-RULE-ID-ALLOWLIST`、`AB-PORTFOLIO-ID-SEQUENCING`、`AB0-*`；WIP 草稿＝`WIP(AB-1)` Draft PR（branch `ccr-fa5b6ded-9rhvoj`）**（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**`docs/DECISIONS.md` DEC-094（AB-1 內部決策）**；`shared/decision_digest_rules.py`、`src/services/decision_digest_builder.py`、`tests/test_decision_digest_rules.py`、`tests/test_decision_digest_builder.py`（PR #951）；`docs/vnext/NEWUI_D25_AB1_BUILDER_SPEC_2026-10-27.md`；`docs/BACKLOG.md` `AB1-BUILDER`、`AB1B-*`、`AB1-SNAPSHOT-TS-FORMAT-SSOT`、`AB1-PERCENT-DOMAIN-CONSTANT`、`AB1-ACTION-TEXT-AI-WORDING`（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**`docs/DECISIONS.md` DEC-095（AB-2a 內部決策）**；`shared/decision_digest_{terms,validator,grounding}.py`、`src/services/decision_digest_summary.py`、`tests/test_decision_digest_{validator,grounding,round2,summary}.py`、`tests/decision_digest_factory.py`；`docs/vnext/NEWUI_D25_AB2A_SPEC_2026-10-27.md`（§7 內部決定、§8 突變、§9 殘留）；`docs/BACKLOG.md` `AB2A-GROUNDING-VALIDATOR`、`AB1-ACTION-TEXT-RULE-BINDING`、`AB2A-*`、`AB2B-INTERFACE-NOTES`（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~**`docs/DECISIONS.md` DEC-096（AB-4r 內部決策）**；`docs/vnext/NEWUI_D25_AB4R_SPEC_2026-10-27.md`（§3 pid、§3.1 候選、§5 解析、§7 限制）；`shared/strategy_class_schema.py`、`src/data/portfolio/strategy_class_reader.py`、`src/data/portfolio/gsheet_portfolio.py`（`read_worksheet_values`）、`tests/test_strategy_class_{schema,reader}.py`；`docs/BACKLOG.md` `DEC092-STRATEGY-CLASS-CONTRACT`、`AB-PORTFOLIO-ID-SEQUENCING`、`AB4R-*`、`AB2A-COMMENT-DRIFT`（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~`docs/vnext/NEWUI_D25_NAV1_SPEC_2026-10-28.md`（NAV-1 規格＋交付記錄）；`docs/DECISIONS.md` DEC-098／DEC-097；`docs/BACKLOG.md` `NAV1-*`；`shared/ia_nav4.py`、`src/ui/views/shell_nav4.py`、`tests/test_nav1_*.py`（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ `docs/vnext/NEWUI_D25_XVIEW_AUDIT_2026-10-28.md`（稽核報告＋「本批安全小修處置結果」節）；`docs/DECISIONS.md` DEC-100；`docs/BACKLOG.md` §5.1.14 `XV-*`；`tests/test_xview_*.py`（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| recommended Model | ~~Sonnet 5.5~~ ~~依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5：RS-1（docs-only）Sonnet 5.5＋Medium、可立即執行；AB-0（Digest 契約）依 MODEL_EFFORT_POLICY 建議 Opus＋Medium，需客戶切換模型後才開工（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（依 D25 計畫 §5））~~ ~~AB-0＝Opus（待客戶切換模型；Sonnet 5.5 不得自行開工）；RS-2 無（待客戶同意）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1＝Sonnet（PLAN §5；開工前 DEC-084 重判）；RS-2 無（待客戶同意）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Sonnet 5.5（PLAN §5 序 3／Rule 3 一般 wiring；開工前依 DEC-084 Rule 8 重判，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；只有碰 Risk Cap 讀取語意、新增來源或需規則語意才升級＝停手重判）；RS-2 無（待客戶同意）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Sonnet 5.5（AB-2a 開工前須依 DEC-084 Rule 8 重判，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測；碰 Risk Cap 讀取語意、新增來源或需規則語意＝停手重判）；RS-2 無（待客戶同意）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~Sonnet 5.5（AB-4r 依 PLAN §5 序 5 建議 **Opus**＋Medium；開工前須依 DEC-084 Rule 8 重判，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測；碰 Risk Cap 讀取語意、新增來源或需規則語意＝停手重判）；RS-2 無（待客戶同意）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~下一批 NAV-1（PLAN §5 序 6）＝**Sonnet 起判**（可能升 Opus，Rule 5「correctness 難以局部驗證」）；開工前須依 DEC-084 Rule 8 重判，配置不同須在 Safe Checkpoint 停手等客戶「改好了」；不得臆測。AB-4r 本批（Opus＋Medium）已完成實作（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~下一批 `CROSS-VIEW-DATA-CONSISTENCY-AUDIT`：INFERENCE Opus＋Medium 起判（跨頁資料語意，單組推論）；開工前依 DEC-084 重判（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 客戶 Gate 項：無（等客戶）；內部技術 Gate 項各自開工前依 DEC-084 重判（INFERENCE：`XV-C05`／`XV-H2-EXT` 等跨層快取／鍵語意＝Opus＋Medium 起判，單組推論）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| recommended Effort | ~~Medium~~ ~~見上列（RS-1＝Medium；AB-0＝Medium，待客戶切 Opus）~~ ~~AB-0＝Medium（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1＝Medium（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~AB-1＝Medium（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~待 AB-2a 規格讀完後依 DEC-084 重判（原 AB-1＝Medium，已完成）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~待下一批規格讀完後依 DEC-084 重判（PLAN §5：AB-4r＝Medium；AB-2a 已完成＝Medium）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~NAV-1＝Medium（PLAN §5 序 6；開工重判）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~CROSS-VIEW 稽核＝Medium 起判（開工重判）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ Medium 起判（各項開工重判）（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| last checkpoint timestamp | ~~2026-10-26T13:18:33Z~~ ~~2026-10-26T14:09:33Z~~ ~~2026-10-26T14:16:38Z（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-26T14:53:17Z（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-26T15:30:26Z（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））~~ ~~2026-10-26T18:08:18Z（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T00:24:32Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T04:49:08Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T08:10:00Z（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））~~ ~~2026-10-27T06:12:21Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T08:34:57Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T10:22:05Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T12:13:11Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T12:36:32Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-27T18:21:55Z（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T00:18:43Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T04:40:09Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T12:23:47Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T12:46:40Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T13:53:39Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ ~~2026-10-28T19:30:19Z（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 2026-10-29（DEC-102 實作收尾）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |

~~🟡／🔴 停手時另須同步填寫（DEC-087）：stop reason＝Stage C 正式客戶 Gate；waiting_for_customer＝true；exact customer action＝回覆 G1～G7 選項字母＋線框套件「核准／退回／指定修改處」＋結構性確認表「全同意」或「推翻 D-xx」（Q1～Q4 可選）；exact resume condition＝客戶回覆；未回覆＝維持現況／暫行，不視為核准。~~ 已由 DEC-089 取代：Stage C 已核准，waiting_for_customer＝false；Stage D 的 D1 導覽殼線框完成後才再需客戶核准（stop reason 屆時為「線框核准 Gate」）（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-089 Stage C 核准））

~~🟡／🔴 現行（D1 線框核准 Gate，DEC-087）：stop reason＝G1＝C 導覽殼線框須客戶核准才可寫殼 UI code；waiting_for_customer＝true；exact customer action＝依線框 §1.1／§1.4 回覆格式（形式字母＋線框核准／退回／指定修改處＋各項要／不要）；exact resume condition＝客戶回覆；未回覆＝不核准、不動工。（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））~~ 現行（DEC-090）：D1 線框已由客戶核准，waiting_for_customer＝false；無現行客戶 Stop Gate；HI-1～HI-6 另走 High Gate。（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-090 D1 線框核准））

~~🔴 現行（DEC-091）：兩項 Stop Gate 並存且皆 waiting_for_customer＝true——(1) Customer Design Gate：D2.5 設計文件待客戶裁示；(2) D2 Cloud 啟動事故：待 Cloud traceback／Reboot 結果。唯一安全工作＝等待；不得進 production UI code。（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-091 改道 D2.5））（上一段「D1 線框已核准，waiting_for_customer＝false」已過時。）~~ 現行（DEC-092）：Customer Design Gate 已裁示，waiting_for_customer＝false；無現行客戶 Stop Gate；Boot incident 實機已恢復、根因未確認（boot smoke guard 保留）；HI-1～HI-6 另走 High Gate。（2026-10-27 有意識的更新，不是漏刪，決策者 客戶（DEC-092 Design Gate 裁示））

📌 **下一接手點補註（2026-10-28，客戶指示，決策者＝客戶）**：新增正式驗收節點 `CROSS-VIEW-DATA-CONSISTENCY-AUDIT`（見 `docs/BACKLOG.md`）——**排在 NAV-1 完成後、UI-M／UI-T／UI-H／UI-ME 大量接資料前**；稽核性質（Audit First），不夾帶進 NAV-1 實作；發現需改投資規則／資料語意時走 Decision Gate。

📌 **NAV-1 接手補註（2026-10-28，AI 總管事實更新）**：NAV-1 實作完成（`docs/vnext/NEWUI_D25_NAV1_SPEC_2026-10-28.md`；DEC-098），~~**PR 待開／waiting CI／待客戶裁示標的頁葉選擇，非 done**。~~（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） **已合併 PR #957（squash，main `5ff860b3`，CI 綠）；標的頁葉選擇客戶已裁示 A（DEC-099）；實機點驗待客戶，非 done-verified。****客戶實機點驗為 NAV-1 驗收必要條件**（見 `docs/BACKLOG.md` `NAV1-CLOUD-MOBILE-VERIFY`）。NAV-1 合併後的下一接手點＝`CROSS-VIEW-DATA-CONSISTENCY-AUDIT`；仍待客戶 Gate 者（AB-2b、AB-4w、RS-2、HI-1～HI-6、EPS×PE、正式趨勢定義、舊 UI Removal Gate、D2 boot 根因）不得自行啟動。

📌 **NAV-1 客戶裁示補註＋Resume Checkpoint 同步（2026-10-28，決策者＝客戶，DEC-099；以下覆蓋上一則補註中「待客戶裁示標的頁葉選擇」一語，上一則原文保留）**：current PR＝**#957**；客戶已裁示標的頁葉選擇方案 A（過渡保留；UI-T 須整合為單一 🎯 標的頁並移除此切換；非最終設計、非新增正式 IA；不得改功能語意或新增投資規則）。~~**NAV-1 狀態＝待 PR #957 合併；客戶裁示已取得（僅此一項偏離）**，非 done；~~（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） **NAV-1 狀態＝已合併 PR #957；客戶裁示已取得（僅此一項偏離）**，非 done-verified；客戶實機點驗仍為驗收必要條件。**下一接手點＝~~NAV-1 合併後~~ NAV-1 已合併 → `CROSS-VIEW-DATA-CONSISTENCY-AUDIT`；開工前依 DEC-084 重判 Model×Effort。** 其餘待客戶 Gate 項不變。

📌 **Cross-View 稽核接手補註（2026-10-28，AI 總管事實更新）**：`CROSS-VIEW-DATA-CONSISTENCY-AUDIT` 稽核完成（`docs/vnext/NEWUI_D25_XVIEW_AUDIT_2026-10-28.md`），本批安全小修 S1～S5 隨 xview PR（DEC-100，AI 總管內部；~~**PR 待開／waiting CI，非 done**~~ **已合併 PR #959（squash，main `c6ad4567`；CI Fast checks 與 Slow tests 皆 success，head `7a233144`）**（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）））。下一接手點＝**待客戶裁示 `XV-H3`／`XV-H1-EXT`／`XV-ASOF`**；裁示前可做內部技術 Gate 項（`XV-C05` 必在 `AB4R-WIRE-BUILDER` 前，其餘 HIGH→MED，見 Resume Checkpoint next single action）。其餘待客戶 Gate 清單不變。

📌 **DEC-101 接手補註（2026-10-28，決策者＝客戶；以下覆蓋上一則「下一接手點＝待客戶裁示 `XV-H3`／`XV-H1-EXT`／`XV-ASOF`」一語，上一則原文保留）**：客戶三項皆選 A（DEC-101）。current task＝**DEC-101 實作中**（`XV-H1-EXT`／`XV-H3`／`XV-C05`／`XV-H2-EXT`＋`XV-M1`／`XV-V1`）；`XV-ASOF` 線框草稿 `docs/vnext/NEWUI_D25_XVIEW_ASOF_WIREFRAME_2026-10-28.md` 待客戶確認（Q1～Q3，附推薦）。下一接手點＝實作項 QA／PR／CI；客戶確認線框後做 `XV-ASOF` L3 非顯示鍵＋UI。⛔ 本 repo 稽核不涵蓋基金（`FUND-REPO-XVIEW-AUDIT`）；外幣換算另開 `FX-CANONICAL-GATE`。

📌 **DEC-101 實作完成補註（2026-10-28，決策者 AI 總管（事實更新）；上一則原文保留）**：DEC-101 實作項（`XV-H1-EXT`／`XV-H3`／`XV-C05`／`XV-H2-EXT`＋`XV-M1`／`XV-V1`）~~**implementation complete／PR 待開／waiting CI，未合併**（DEC-101 實作紀錄；稽核報告 §8）。**下一接手點**＝開 PR → CI → Auto-Ship。~~ **已合併 PR #961（squash，main `2e97482c`，CI 綠：Fast checks／Slow tests 皆 success，head `5783a59e`）**；下一接手點＝見上方 Resume Checkpoint「next single action」（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。**待客戶**：`XV-ASOF` 線框 Q1～Q3、`XV-OLDUI-FX-REASON`（推薦 B）、`XV-LINE-VIX-LINE`（推薦資料不足時只陳述 VIX 事實、不附行動句）；其他仍待客戶 Gate 不變；`FUND-REPO-XVIEW-AUDIT` 未開始。⚠️ docs-only 撰寫組單組撰寫，未經第二組驗。

📌 **DEC-101 第四輪回修補註（2026-10-28，決策者 AI 總管（事實更新）；上一則原文保留）**：第四輪回修 `9c26106d`／`e4742494`／`303c9703` 完成；複驗 C 三輪最終 0 BLOCKER／0 MAJOR／3 MINOR（登記 LOW）；fast lane 32325 passed／1 環境失敗（z59）。~~狀態＝**PR 待開／waiting CI，未合併**；下一接手點＝開 PR → CI → Auto-Ship。~~ **已合併 PR #961（squash，main `2e97482c`，CI 綠：Fast checks／Slow tests 皆 success，head `5783a59e`）**；下一接手點＝見上方 Resume Checkpoint「next single action」（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。**待客戶裁示**＝`XV-ASOF` 線框 Q1～Q3、`XV-OLDUI-FX-REASON`（推薦 B）、`XV-LINE-VIX-LINE`（推薦資料不足時只陳述 VIX 事實）、`XV-FX-ROW-ACTION`（推薦保留結論＋加註「停利未判：外幣」，不改 ⬜）。⚠️ docs-only 撰寫組單組撰寫，未經第二組驗。

📌 **DEC-102／DEC-103 接手補註（2026-10-28，決策者＝客戶；以下覆蓋上一則「待客戶裁示 `XV-ASOF` 線框 Q1～Q3、`XV-OLDUI-FX-REASON`、`XV-LINE-VIX-LINE`、`XV-FX-ROW-ACTION`」一語，上一則原文保留）**：客戶裁示 DEC-102 —— `XV-ASOF` 線框 Q1 A／Q2 A／Q3 A（已核准、可實作）、`XV-OLDUI-FX-REASON`＝B（只修舊 UI 外幣錯誤原因句一處）、`XV-LINE-VIX-LINE`＝同意、`XV-FX-ROW-ACTION`＝同意；「過期價是否計入市值／損益／停利」仍 open。**目前主線**＝DEC-102 四項實作中（ASOF＋三項小修）；**下一安全工作點**＝完成後依主線優先序繼續（四頁完成 → One AI Brain / Decision Digest 接線 → 資料一致與必要護欄 → 實機驗收）。⛔ 不建立新 Stage。⚠️ docs-only 撰寫組單組撰寫，未經第二組驗。

📌 **DEC-102 實作完成補註（2026-10-29，決策者 AI 總管（事實更新）；上一則原文保留）**：DEC-102 四項已實作（~~PR #963 待合併~~ 已合併 PR #963，main `6bdd9af6`（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；DEC-102 實作紀錄）。待客戶實機點驗新增 **XV-ASOF**：盤中行為、部署時區、Cloud 快取下 `attrs["price_src"]`、手機排版（見 Resume Checkpoint「tests／CI 尚未完成」）。下一安全工作點＝**UI-M（📊 市場頁內容）**——`docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7「UI-M／UI-T／UI-H／UI-ME 四頁內容（UI）」（前置 NAV-1 已合併 #957、Cross-View 稽核已完成 #959；一批一頁、列序第一＝UI-M；依 A 規格與 wireframe 落地、缺值一律 ⬜、不夾帶 HI；與 wireframe 一致時不需新 Customer Gate）；**開工前依 DEC-084 重判 Model×Effort**（計畫建議 Sonnet＋Medium）。⚠️ 「列序第一＝下一頁」為實作組讀法（計畫表未明寫四頁先後），單組。

📌 **UI-M 完成補註（2026-10-29，決策者 AI 總管（事實更新）；上一則原文保留）**：📊 市場頁（UI-M）已實作，客戶裁示見 DEC-105（1A 結論句位置／2A 市場位階五態／3A 指標危險度降階＋首屏指路句），實作紀錄見 DEC-105；~~PR #965 待合併~~ 已合併（PR #965，main `3dad82e0`）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）），非 done-verified（待客戶實機點驗，含手機版面與圖 A／B 預設直接畫的載入體感）。文件漂移修正：上方「#963 CI 尚未完成」類字樣已不成立 —— #963 CI 綠（Fast／Slow 皆 success，run 40806741940），已合併（main `6bdd9af6`）；#964 狀態同步亦已合併。

📌 **UI-T 完成補註＋Resume Checkpoint 同步（2026-10-29，決策者 AI 總管（事實更新）；上一則原文保留）**：🎯 標的頁（UI-T）已實作於分支 `uit-impl`（基準 `4521fc39`），客戶線框五題 1A／2A／3A／4A／5A 見 DEC-107，實作紀錄見 DEC-107；~~**PR #968**（合併後 main SHA 由總管同步）~~ **已合併（PR #968，main `9ec555e7`）**（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；非 done-verified。~~`waiting_for_customer`＝true（UI-T 線框待確認）~~ **`waiting_for_customer`＝false**（僅 `UIT-S9-NO-POINTER`〔S9 不放舊畫面指路，遵 DEC-097〕為**非阻擋**待客戶一句話確認，總管推薦同意）。~~下一步＝UI-T~~ **下一步＝** 依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7 剩餘頁：**UI-H（💼 持股；前置 AB-4r 已合併）→ UI-ME**，再序 8（AB-5／AB-6）。**Model×Effort**：開工前依 DEC-084／DEC-106 比對「目前實際設定」與「下一 Stage 最低需求」，**符合就靜默繼續，不要求客戶重複切換**。**待客戶實機點驗（UI-T，補入 `UIT-CLOUD-MOBILE-VERIFY`）**：(1) Cloud 冷啟動；(2) 手機產業矩陣卡片列與 768px 斷點邊界；(3) Streamlit 1.56 floor（`st.form` 內的進階選項 expander）；(4)「載入板塊地圖」「🔍 查看此檔」流程；(5) 各區「此結果載入於 HH:MM」提示與重新載入。（原「#963 CI 尚未完成」字樣已於 UI-M 補註修正，本次複查已無殘留。）

📌 **UI-T 合併後 Resume Checkpoint 同步（2026-10-29，決策者 AI 總管（事實更新）；上一則原文保留）**：~~latest verified main SHA＝`4521fc39`（UI-T 分支基準）~~ **latest verified main SHA＝`9ec555e7`**（UI-T PR #968 squash 合併結果；以 GitHub 實查為準，cron 可能再推進 tip）；~~current PR＝#968（UI-T，待合併）~~ **current PR＝無**（本狀態同步 docs-only PR 另列）；~~exact current stopping point＝UI-T 已實作待合併~~ **exact current stopping point＝UI-T 已完成並合併（PR #968，main `9ec555e7`）**；**`waiting_for_customer`＝false**（僅 `UIT-S9-NO-POINTER` 為非阻擋一句話確認，總管推薦同意；客戶實機驗收 NAV-1／XV-ASOF／UI-M／UI-T 仍待，非 done-verified）；~~next single action＝UI-T~~ **next single action＝UI-H（💼 持股；前置 AB-4r 已合併），依 `docs/vnext/NEWUI_D25_PLAN_2026-10-27.md` §5 序 7**；開工前依 DEC-084／DEC-106 先比對「目前實際 Model×Effort」與「下一 Stage 最低需求」，**符合就靜默繼續，不要求客戶重複切換**。

此為 DEC-086 Resume Checkpoint：**GitHub 操作事實優先於本表；不一致時修正本表**。
只記目前狀態，不複製 BACKLOG／DECISIONS；本表不取代下方「現行短版」段（DEC-085 段仍是唯一現行短版標記）。
DEC-086 規則已於 main，本表已落地。

- 📌 **AB-1 Digest Builder 實作完成，~~待 PR #951 CI／merge~~ 已合併 PR #951（squash `6a4c0628`，CI 綠 run 1775）（2026-10-27；append-only；實作者自列突變 98/98、兩組獨立 QA 已跑但 QA 後未重跑突變；Python 3.13 沙箱，CI 3.11 未實跑）**：細節見 `docs/DECISIONS.md` DEC-094、BACKLOG `AB1-BUILDER`。**production 在 AB-4r 前不可達**（AB-0 尚無「actions AVAILABLE 且 0 筆」產生路徑；`portfolio_id` 無來源）。~~**尚未 merge，不得寫成已合併。**~~ **已合併（2026-10-27 實查，squash `6a4c0628`，CI 綠 run 1775）。** 本條取代上方「AB-1 Digest Builder 進行中（WIP 未驗證）」之現況描述（該條為歷史，不刪）。
- ~~📌 **AB-2a Grounding／Validator＋規則式摘要實作完成，待 PR／CI／merge（2026-10-27；append-only；implementation complete／waiting CI，不是 done；PR 號待開）**：細節見 `docs/DECISIONS.md` DEC-095、BACKLOG `AB2A-GROUNDING-VALIDATOR`。主防線已由黑名單改為句型白名單（兩組獨立 QA 實測 bypass 後）；INVALID 整份不保留（單組，待覆核）；Risk Cap 不顯示數值（放行屬 `RC-VISIBILITY`）；VALID 現行不可達；`SummaryResult` 僅 `rule_only`。**揭露**：突變 356（348 killed／8 等價／0 倖存）由實作者自列；沙箱 Python 3.13、CI 3.11 未實跑；承重判斷單組。**production 無 caller**。**AB-2b 的「AI 只能選句型＋填 slot」僅是建議，待 AB-2b Decision Gate。**~~ 📌 **AB-2a 已合併  PR #953（squash，main `5c9b2750`，CI 綠；Fast checks 與 Slow tests 皆 success）（2026-10-27 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））**：細節見 `docs/DECISIONS.md` DEC-095、BACKLOG `AB2A-GROUNDING-VALIDATOR`。PR #953 CI 首輪紅燈兩項：(1) AB-2a 測試 `test_a8` 的 Python 3.11 `ValueError`／3.13 `TypeError` 差異（已修）；(2) `test_c1_observability::test_old_rows_unchanged_after_append` 與 cron 資料耦合（main `aacdb9e` 起 base 即紅，非 AB-2a 引入；只改該測試，一併併入 #953）。規格檔仍寫「回修版未經第二組獨立複驗」與實況一致，第四輪小修只經實作者自驗。原揭露（突變 356 為實作者自列、承重判斷單組、production 無 caller）仍有效。**AB-2b 的「AI 只能選句型＋填 slot」僅是建議，待 AB-2b Decision Gate。**

- 📌 **AB-4r 策略分類唯讀契約實作完成，待 PR／CI／merge（2026-10-28；append-only；implementation complete／waiting CI，不是 done；PR 號待開）**：細節見 `docs/DECISIONS.md` DEC-096、BACKLOG `DEC092-STRATEGY-CLASS-CONTRACT`。`portfolio_id`＝`pfv1-`＋sha256(sanitize_sheet_id＋NUL＋組合名.strip()) 前 20 hex；策略存同 Sheet 獨立分頁 `strategy_class`；不寫入、~~不接 builder（接線＝`AB4R-WIRE-BUILDER`，必改 AB-1）。**揭露**：兩組獨立 QA＋一組回修複驗；~~ 不接 builder（接線＝`AB4R-WIRE-BUILDER`，必改 AB-1；依 C §7.2 (8)，手動建的分頁不得在 AB-4w 核准上線前生效）。**揭露**：兩組獨立 QA＋第三組複驗（第二輪回修 `1870472` 複驗進行中）；（2026-10-28 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：`1870472` 回修））突變清單由實作者自列；CI 未跑。**尚未 merge，不得寫成已合併。**

<!-- HANDOFF_HISTORY_SEGMENT:END lines=178-297 -->

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=a2374b5a lines=327-1400 -->

| 項目 | 現況 |
|---|---|
| current active work | ~~#901（本治理 PR：新增 `docs/PROJECT_STATE.md`、`PROJECT_RULES.md` 第 0.3／15 節 Context Loss Check、DEC-068／069、BACKLOG／HANDOFF 補漏；純文件）合併後：無進行中功能／治理工作；是否有新工作以 GitHub 實查為準~~ #901 已合併（`7f58a25a`）。**本 docs-only PR**（分支 `ccr-8d5a141e-3fdtwt`；DEC-070 落盤：DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF，客戶 2026-10-22 授權；⛔ 未改 code／workflow／`PROJECT_RULES.md`）合併後：無進行中工作；是否有新工作以 GitHub 實查為準（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））<br>📌 2026-10-22（append-only）：上句 DEC-070 docs-only PR 已合併為 #902（`08272e5`；撰寫組 `git log` 實查）。**本輪 docs-only PR**（分支 `ccr-310717b7-37xwl6`；DEC-071 新 UI 方向＋大盤／市場趨勢研究框架落盤：DECISIONS／PROJECT_STATE §22／BACKLOG 5.1.6／本檔；⛔ 未改 code／`PROJECT_RULES.md`）合併後：無進行中工作<br>📌 2026-10-23（append-only）：上句 DEC-071 docs-only PR 已合併為 #904（`d07bcfe9`），其後盤點落盤 #905（`1bfca551`）。**本輪 docs-only 工作**（分支 `ccr-310717b7-37xwl6`；DEC-072 產品方向＋Data Health Audit 落盤：DECISIONS／PROJECT_STATE §24／§25／BACKLOG 5.1.7／`docs/vnext/DATA_HEALTH_AUDIT_2026-10-23.md`／本檔；⛔ 未改 code／UI／threshold／`PROJECT_RULES.md`／`CLAUDE.md`）；是否已開 PR／合併以 GitHub 實查為準<br>📌 2026-10-23（DEC-073／DEC-074，append-only）：**本輪 docs-only 工作**（分支 `ccr-310717b7-37xwl6`）：DEC-073（Model／Effort Gate）落盤 `PROJECT_RULES.md` 第 3／9／15 節；DEC-074（Breadth Gate 裁 B）落盤 DECISIONS／BACKLOG 5.1.7／PROJECT_STATE §25／§26／本檔；⛔ 未改 code／UI／threshold／`CLAUDE.md`；是否已開 PR／合併以 GitHub 實查為準<br>📌 2026-10-23（DEC-075，append-only）：客戶裁示 D-1＝(a)、**指派批 A＋加掛批 1'**（`docs/DECISIONS.md` DEC-075；DR-2026-10-23-3）。current active work 自此改為：**Data Health 批 A（DEC-074 B 落地＋`DH-TWII-MA200`；High）＋批 1'（`DH-FOREIGN-FILL0`／`DH-EXPORT-LABEL`／ISM 教學 key）已指派、未開始實作**（本對話僅完成規劃與裁示落盤：0 行程式、0 實作 commit；#908 合併後為下一批；開工前已依 DEC-073 Gate 自判，總管判目前模型足夠 —— 總管自判，撰寫組無法查證）。本 docs-only 登記（分支 `ccr-310717b7-37xwl6`）⛔ 未改 code<br>📌 2026-10-23 第四則（批 A＋1'，append-only）：上一則「批 A＋批 1' 已指派、未開始實作」自本日起不成立 —— **批 A＋1' 已於分支 `ccr-310717b7-37xwl6` 實作完成、待 PR #910 合併**（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新：批 A＋1' 已於分支實作））。現行見下方「📌 2026-10-23 批 A＋1' 安全段落收尾」段 |
| blocker | ~~無待客戶裁示的 blocker；production-write 受 `VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY` 阻擋（`PRODUCTION_WRITE_APPROVED`＝`False`）；Daily Schedule NOT APPROVED（DEC-066 F）~~ production-write 仍受 `VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY` 阻擋，但**語意已裁示（DEC-070）**，剩**實作＋驗證**（再走新的旗標 Gate）；`PRODUCTION_WRITE_APPROVED`＝`False`；Daily Schedule NOT APPROVED（DEC-066 F）；台北 16:00 未固化（Candidate，`VN1-PG-CUTOFF-VERIFY`）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 客戶（DEC-070））<br>📌 2026-10-22（DEC-071，append-only）：新 UI 主頁核心改「大盤／市場趨勢」、導航後續改名 ⇒ `1.0-B4` 線框的主頁／導航部分待客戶裁示 `VN1-MT-HOME`（與 DEC-057、DEC-062 Q1 今天頁的關係）／`VN1-MT-NAV`；「台股趨勢」「國際趨勢」無定義（`VN1-MT-TREND-DEF`）<br>📌 2026-10-23（DEC-072／Data Health，append-only）：上述不變。新增：**下一 Decision Gate＝`DH-GATE-BREADTH`**（代理 ADL／旌旗計分本身已不符 DEC-062 Q5「代理值只顯示、不計分」；待裁示的是移除後健康分 → 位階／建議持股姿態帶怎麼辦：(A) 重新歸一為只含大盤評分並揭露「廣度未評估」，(B) 判「未評估」不給結論；總管推薦 A，需另批重新校準或揭露未校準）；DEC-072 新導航方向的線框仍待送審（`VN1-MT-NAV`／`VN1-MT-HOME`／`BP-DR-01`）<br>📌 2026-10-23（DEC-074，append-only）：**`DH-GATE-BREADTH` 已裁 B**，自待裁 Decision Gate 移除（代理廣度不計分；受影響健康分 →「⬜ 未評估／資料不足」；不改 0.6／0.4、不重新正規化）；⛔ 實作仍待客戶指派。其餘 blocker 不變<br>📌 2026-10-23 第二則（DR-2026-10-23-3，append-only）：上述不變。**下一 Decision Gate＝`DH-GATE-REGIME-FALLBACK`**（D-1：健康分因缺真實廣度而 ⬜ 時，市場位階是否也一併 ⬜，還是退 `macro_state.json` 規則引擎位階；總管推薦 (a) 一併 ⬜；送題文見 `docs/vnext/DATA_HEALTH_REPAIR_PLAN_2026-10-23.md` 第 1.5 節、`docs/BACKLOG.md` 5.1.7）。DEC-074 B 落地＝該計畫**批 A**（含 `DH-TWII-MA200` 併入；Effort High），**待 D-1 裁示＋客戶指派**；⛔ 計畫為提案、非 Approved、非動工授權<br>📌 2026-10-23 第三則（DEC-075，append-only）：**D-1 已裁 (a)**（位階一併 ⬜、不得靜默 fallback 規則引擎位階；(b) 不採用），自待裁 Decision Gate 移除；**批 A＋1' 已指派、未開始實作（0 行程式、0 實作 commit）**（上一則「待 D-1 裁示＋客戶指派」「非動工授權」自本日起對批 A＋1' 不再成立，有意識的變更，不是漏刪，決策者 客戶）。**批 2 暫不併 VN1-PG**：邊界待批 A＋1' 完成、獨立 QA、CI、main verification 後重評（屆時再送裁示）。其餘 blocker（production-write 三項實作未授權、Daily Schedule NOT APPROVED、`VN1-MT-HOME`／`VN1-MT-NAV`／`VN1-MT-TREND-DEF`）不變。⛔ 畫面結構異動仍受 DEC-003 線框 gate |
| next safe point | ~~新對話依 `PROJECT_RULES.md` 第 15 節啟動 → **只研究並提方案** `VN1-PG-VIX-ASOF` → `VN1-PG-VETO-TRACE` → `VN1-PG-PIT-CONSISTENCY`（開始前依 Minimum Sufficient Effort 判斷 Effort）。⛔ 不實作、不開旗標、不 production-write、不開 schedule；⛔ 不開始 Sheet Picker、Market Direction v2 或下一 Batch~~ 研究已完成、語意已裁示（DEC-070；研究摘要 `docs/PROJECT_STATE.md` 10.1）。新對話依 `PROJECT_RULES.md` 第 15 節啟動 → ~~**等客戶指派「VN1-PG 三項實作批」**~~（已過時：DEC-077 改為「C2／VN1-PG 另開 Decision Gate」，現況見本節「C2 Gate 研究後」段（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管））（⛔ 目前**未授權實作**；實作前依 Minimum Sufficient Effort 判斷 Effort）。⛔ 不 production-write、不開旗標、不開 schedule、不新增資料來源；⛔ 不開始 Sheet Picker、Market Direction v2 或下一 Batch（2026-10-22 更新，有意識的變更，不是漏刪，決策者 客戶（DEC-070））<br>📌 2026-10-22（DEC-071，append-only）：上述不變；另有可送客戶的 Decision Gate `VN1-MT-HOME`／`VN1-MT-NAV`／`VN1-MT-TREND-DEF`（送題須附總管推薦方案；`docs/BACKLOG.md` 5.1.6）。⛔ 不開始大盤頁線框或 UI 實作、⛔ 不改刪舊 UI、⛔ 研究框架不得當 production rule（`docs/PROJECT_STATE.md` §22）<br>📌 2026-10-23（append-only）：上述不變。下一 Decision Gate＝`DH-GATE-BREADTH`（送題附總管推薦）；Data Health「可自行修復」批（`docs/BACKLOG.md` 5.1.7 `DH-*`）**待客戶指派**，⛔ 未指派不動工；資料中心／全站狀態列只是規格草案（`DH-DATA-CENTER`，須先出線框，DEC-003）<br>📌 2026-10-23（DEC-073／DEC-074，append-only）：下一階段＝**等客戶指派 Data Health 修復批**（5.1.7 `DH-*`；含 DEC-074 B 的實作）；⛔ 未指派不動工。開始前**必須先執行 DEC-073 Gate**（`PROJECT_RULES.md` 第 9.0 節）；建議（撰寫組依 9.1 判斷，僅供參考、開始前重判）：DEC-074 B 實作涉健康分／位階語意 → **High＋高能力模型**；只做 off-by-one／標示類 `DH-*` → Medium。本輪禁止事項：⛔ 不修 🔴、⛔ 不新增資料來源、⛔ 不改 Risk Cap／位階公式／健康分權重／UI、⛔ 不刪舊 UI、⛔ 不處理其他 Decision Gate<br>📌 2026-10-23 第二則（DR-2026-10-23-3，append-only）：上述不變。三組唯讀踩點／稽核已收斂為 `docs/vnext/DATA_HEALTH_REPAIR_PLAN_2026-10-23.md`（提案）。**下一 Decision Gate＝`DH-GATE-REGIME-FALLBACK`**（D-1，送題附推薦 (a)）；**批 A 待 D-1 裁示＋客戶指派**（範圍題見該檔第 3 節：只做批 A／批 1' 可選加掛／批 2 是否併 `VN1-PG-*`）。下一階段建議（撰寫組依 9.1 判斷，僅供參考、開始前依 DEC-073 重判）：**批 A＝High＋高能力模型**；批 1'＝Medium。⛔ 未指派不動工；⛔ 裁示 D-1 前不得實作 `get_macro_state` 改法<br>📌 2026-10-23 第三則（DEC-075，append-only）：上一則「未指派不動工」「裁示 D-1 前不得實作 `get_macro_state` 改法」自本日起**對批 A＋1' 不再成立**（有意識的變更，不是漏刪，決策者 客戶，DEC-075）。next safe point＝**批 A 已指派、未開工**：新對話 GitHub-first 確認 main（#908 merge 後）→ 執行 DEC-073 Gate（批 A High／高能力模型）→ 批 A 實作（計畫 `docs/vnext/DATA_HEALTH_REPAIR_PLAN_2026-10-23.md` §1，D-1=(a)）→ 批 1'（Medium）→ 獨立 QA → CI → main verification → 收尾同步，**再**重評批 2／VN1-PG 邊界送裁示。⛔ 批 2～4、`DH-LAMP-STALE`、VN1-PG 三項實作批**未授權**；⛔ 計畫 1.6「需線框」項先出線框（DEC-003）；⛔ 不新增資料來源、不改投資公式／權重；⛔ 不改刪舊 UI（DEC-019）；⛔ 不 production-write、不開旗標、不開 schedule<br>📌 2026-10-23 第四則（批 A＋1'，append-only）：上一則「批 A 已指派、未開工」與其後實作順序自本日起不成立（批 A＋1' 已實作、待 PR #910 合併）（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新：批 A＋1' 已於分支實作））。現行唯一 Next Safe Action 見下方「📌 2026-10-23 批 A＋1' 安全段落收尾」段 |
| main | **以 GitHub 實查為準**。~~量測 2026-10-22T15:00Z：`origin/main`＝`d3a3e676`（cron tip）；最後非 cron 合併＝#898 `1d9e6c1c`~~ ~~量測 2026-10-22T18:57Z：`origin/main`＝`7f58a25a`（#901，最後非 cron 合併；撰寫組 `git fetch` 實查）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））~~ 量測 2026-10-22T20:41Z：`origin/main`＝`08272e5`（#902，最後非 cron 合併；撰寫組 `git fetch origin main` 實查）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））。⚠️ cron 會推進 tip，引用前重查<br>📌 2026-10-23（append-only）：量測 `origin/main`＝`1bfca551`（#905，最後非 cron 合併；撰寫組 `git fetch origin main` 實查） |
| open／draft PR | 以 GitHub 實查為準。#900（HANDOFF 過期補正）已**關閉、未合併**，其內容已併入 #901。📌 2026-10-22T18:57Z 撰寫組 GitHub REST 實查：open PR 0 筆（本 docs-only PR 開立前）；#901 已合併 |
| CI | #902 main push PR Check run 39843563872 success（head `08272e5`；撰寫組 GitHub REST 實查，2026-10-22T20:41Z）；#901 main push PR Check run 39809370034 success（head `7f58a25a`；撰寫組 GitHub REST 實查，2026-10-22T18:57Z）；#898 main push PR Check run 39795464289 success；#899 run 39786386895 success；#897 run 39766338814 success（撰寫組 GitHub REST 實查） |

### 📌 2026-10-23 安全收尾（append-only；客戶要求本對話進入安全收尾模式；~~**本段為現行短版，與上表衝突處以本段為準**~~ 已由下方「批 A＋1' 安全段落收尾」段取代（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新：批 A＋1' 已於分支實作）））

| 項目 | 現況（2026-10-23 收尾時） |
|---|---|
| main SHA | ~~**#908 merge 後以 GitHub 為準**（接手先 `git fetch origin main`；cron 會推進 tip）~~ （已過時，見下一段） |
| Open PR | ~~**#908**（docs-only；head `712ac86e`；DEC-074 B 落地計畫提案＋D-1 送題）＋ **本 docs-only PR**（DEC-075 裁示落盤：DECISIONS／BACKLOG／HANDOFF／PROJECT_STATE §27／計畫檔頭；分支見本 PR）；是否已合併以 GitHub 實查為準~~ （已過時，見下一段） |
| CI | ~~本對話未實跑任何測試；#908 與本 PR 的 PR Check 狀態**以 GitHub 實查為準**（撰寫組未查）~~ （已過時，見下一段） |
| Current Task | ~~**Data Health 批 A**（DEC-074 B 落地＋`DH-TWII-MA200`；D-1＝(a)）—— **已指派（DEC-075）、未開工**；批 1'（`DH-FOREIGN-FILL0`／`DH-EXPORT-LABEL`／ISM 教學 key）同批加掛、未開工~~ （已過時，見下一段） |
| 已完成到的安全段落 | ~~**規劃＋裁示落盤**：計畫 `docs/vnext/DATA_HEALTH_REPAIR_PLAN_2026-10-23.md`（#908）＋ DEC-075 登記（本 PR）。⛔ **0 行程式、0 實作 commit**；尚缺＝整批實作＋獨立 QA＋CI＋main verification。⛔ 不得把未完成寫成完成~~ （已過時，見下一段） |
| Next Safe Action | ~~**新對話**：GitHub-first 確認 main（#908＋本 PR 是否已 merge）→ 執行 DEC-073 Gate（`PROJECT_RULES.md` 第 9.0 節）→ 批 A 實作（計畫 §1，D-1=(a)：`get_macro_state` health None 時不退檔案位階、位階→未評估、`is_loaded=False`）→ 批 1' → 獨立 QA → CI → main verification → 收尾同步 → 再重評批 2／VN1-PG 邊界送裁示~~ （已過時，見下一段） |
| 下一階段 Model／Effort | ~~**高能力模型＋High（批 A）**；**Medium（批 1'；與批 A 同批時以 High 為準）**。DEC-073：模型／Effort 不足 → 立即停手、回報客戶，不得硬做~~ （已過時，見下一段） |
| 禁止事項 | ⛔ 批 2～4、`DH-LAMP-STALE`、VN1-PG 三項實作批未授權；⛔ 計畫 1.6「需線框」項先出線框（DEC-003）；⛔ 不新增資料來源、不改投資公式／權重（DEC-074／DEC-075）；⛔ 不改刪舊 UI（DEC-019）；⛔ 不 production-write、不開旗標、不開 schedule（DEC-066） |

### 📌 2026-10-23 批 A＋1' 安全段落收尾（append-only；~~**本段為現行短版，與上表及上一段衝突處以本段為準**~~ 已過時，見下方「GitHub 交接 Freeze 版」（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新：#910 新增 `c8e30d84` 等 commit、進入 Freeze）））

| 項目 | 現況（2026-10-23，批 A＋1' 實作後） |
|---|---|
| main SHA | PR #910 squash 合併 commit（合併後見 main 歷史）（本批 PR 合併後替換；接手先 `git fetch origin main`，cron 會推進 tip） |
| PR | `#910`（批 A＋1'；分支 `ccr-310717b7-37xwl6`，commits `1f4f5b19`、`7ef52869`、`ee4bde01`、`04a9bc2e`，base＝main `b9ed892d`）；撰寫時**尚未開 PR、尚未合併**；📌 2026-10-23 更新（append-only，上句一字未改）：PR #910 已開、尚未合併 |
| CI／QA | CI：合併條件：PR #910 CI 綠（結果見 PR checks）（本機測試為 Python 3.13、CI 為 Python 3.11，以 CI 結果為準）。QA：三輪獨立 QA（QA-1／QA-2／QA-3）＋回修已完成；~~第四輪複驗進行中~~ QA-1～QA-5 獨立複驗，QA-5 判定可合併（見 PR #910）；QA-5 後補的 SHOULD-1 測試 commit 為實作組自跑、未經第二組驗證（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管）（⛔ 總管確認前不得寫「QA 通過」） |
| 目前任務 | **批 A＋1' 安全段落收尾**（DEC-074 B 落地＋DEC-075 D-1(a)＋`DH-TWII-MA200`＋批 1' 三項） |
| 已達安全段落 | **實作完成、待 PR #910 合併**：代理廣度只顯示不計分（`BREADTH_PROXY_SCORING_ENABLED=False`）；健康分因缺正式 breadth 未評估時健康分／位階 ⬜、`is_loaded=False`、不退 `macro_state.json`~~（含 ^TWII 全滅）~~ ~~（**限 warroom 存在的路徑**，含該路徑下的 ^TWII 全滅；**冷啟動／warroom 不存在路徑未完成（見 `DH-REGIME-NOWARROOM`）**）~~（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（QA-4 M-1：D-1(a) 只完成 warroom 存在的路徑））（**代理廣度不計分時涵蓋 warroom 存在與不存在兩條路徑**：含 ^TWII 全滅、冷啟動未載入、warroom 被移除；`DH-REGIME-NOWARROOM` 併入本 PR）（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（依兩組獨立調查裁定冷啟動屬 DEC-075 D-1(a) 射程；客戶 2026-10-23 指示不得只登 BACKLOG 延後））（⚠️ 實作組自述、待 QA 複驗（`CLAUDE.md` §-2 規則 6））；新 UI 廣度未評估文案依本輪有無代理值給屬實的句子（QA-4 S-1，本 PR）；MA200 不足回 None＋`ma200_status`；外資缺值不補 0；出口燈正名；ISM 教學對映改台灣 PMI；總經前進式驗證 `ruleset_hash` 納入旗標、schema 2→3。尚缺＝PR 合併＋main CI＋main verification（2026-10-24 註：已成立，見下方 DEC-077 段；有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。客戶可見行為變更見 `docs/PROJECT_STATE.md` §28 |
| 未完成項 | 見 `docs/BACKLOG.md` 5.1.8：~~`DH-REGIME-NOWARROOM`~~（本 PR #910 修正（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（依兩組獨立調查裁定冷啟動屬 DEC-075 D-1(a) 射程；客戶 2026-10-23 指示不得只登 BACKLOG 延後）））、`DH-STATUSBAR-AI-SNAPSHOT-WORDING`、`DH-NOWR-COPY-RESIDUAL`（2026-10-23 新增登記）、`DH-CALIB-CRON`（**期限 2027-01-01 前**）、~~`DH-BREADTH-COPY-NOPROXY`~~ `DH-BREADTH-COPY-NOPROXY`（新 UI 本 PR 修正；殘留僅凍結舊 UI 的 F3 擋燈「可一鍵更新」文案，只登記不改）（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（QA-4 S-1））、`DH-RISKCAP-OLDFILE-NONRVRC`、`DH-TEST-Z8-ALLOC-NARROW`（2026-10-23 QA-4 新增登記）、`DH-JINGQI-STALE-SESSION`、`DH-REFRESH-HEALTH-NAN`（2026-10-23 QA-5 新增登記）、`DH-FIND-UNEVAL-NOTE`、`DH-OLDUI-PROXY-LABELS`、`DH-NONE-TO-ZERO-RENDER`、`DH-FT-SCHEMA-ASOF`、`DH-MKTSCORE-DENOM`、`DH-EXPORT-LABEL-READING`、`DH-M1B-COVERAGE`；批 2／VN1-PG 未開始 |
| **唯一 Next Safe Action** | ~~**處理 `DH-REGIME-NOWARROOM`**（D-1(a) 殘留：warroom 不存在路徑——冷啟動未載入、或 `calc_traffic_light` 三源全空回 None——位階也須 ⬜、`is_loaded=False`，不得回規則引擎位階）。**其後順序**：完成並經獨立 QA／CI 後 → 重評批 2／VN1-PG 邊界並送客戶裁示（DEC-075 第 4 點）。另有硬期限：`DH-CALIB-CRON` 須在 **2027-01-01**（下次季度校準排程）前修正或暫停~~ **重評批 2／VN1-PG 邊界並送客戶裁示**（DEC-075 第 4 點；前提：PR #910 合併＋獨立 QA＋main CI＋main verification）。**硬期限**：`DH-CALIB-CRON` 須在 **2027-01-01** 前修正或暫停（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（依兩組獨立調查裁定冷啟動屬 DEC-075 D-1(a) 射程；客戶 2026-10-23 指示不得只登 BACKLOG 延後）） |
| 下一階段 Model／Effort | **High（高能力模型，Effort high）**。理由：觸及位階 SSOT（`get_macro_state`）與多個消費端（AI 評分、🎯 找標的頁濾網、持股頁位階／姿態帶）、需突變測試與多組獨立 QA。DEC-073：模型／Effort 不足 → 立即停手、回報客戶，不得硬做 |
| 禁止事項 | 同上一段（續有效）：⛔ 批 2～4、`DH-LAMP-STALE`、VN1-PG 三項實作批未授權；⛔ 畫面結構異動先出文字線框（DEC-003）；⛔ 不新增資料來源、不改投資公式／權重、不重新歸一化（DEC-074／DEC-075）；⛔ 不改刪舊 UI（DEC-019）；⛔ 不 production-write、不開旗標、不開 schedule（DEC-066） |

### 📌 2026-10-23 GitHub 交接 Freeze 版（append-only；~~**本段為現行短版，與上表及上兩段衝突處以本段為準**~~ 已過時，見下方「#910 合併後」段；本段「禁止事項」兩列與「Production」列**效力不變**，由新段沿用（2026-10-24 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新）））

> 客戶 2026-10-23 Freeze 指示：AI 額度預計 2026-10-24 00:00（台北）取消；下一個 AI 只讀 GitHub 接手。本段**只放實況與唯一接手點**；耐久狀態見 `docs/PROJECT_STATE.md` §29，待辦見 `docs/BACKLOG.md`，裁示見 `docs/DECISIONS.md`，規則見 `PROJECT_RULES.md`。⚠️ 下表 GitHub 實況為總管 2026-10-23 23:08（台北）`git fetch`／GitHub API 實查轉述，撰寫組未重查；**GitHub 實況 > 本檔**，接手先重查。

| 項目 | 現況（Freeze 撰寫時） |
|---|---|
| GitHub 實況 | `origin/main`＝`397398a2`（cron tip；`b9ed892d` 後只多 2 個 cron 資料 commit，無程式變更；cron 會推進）。**Open PR 只有 #910**（非 draft；無其他 open／draft PR）。#910 head 分支 `ccr-310717b7-37xwl6`，**HEAD＝見 PR #910 最新 commit**（Freeze 文件 commit 推上後會前進）；**`c8e30d84` 為最後一個產品碼 commit**（冷啟動 `DH-REGIME-NOWARROOM`）。#910 與 main 試合併無衝突（`git merge-tree`）。⚠️ #910 PR 描述若仍寫「限 warroom 存在路徑」「冷啟動未完成」＝**已過期**，以 commits 與本段為準 |
| Current Task | **#910 收尾**（批 A＋1'＋冷啟動修正）：QA-1～QA-5 完成（QA-5 對 `3003bb3c` 判可合併）；~~**QA-6 對 `c8e30d84` 獨立複驗進行中（結果未知）**；`c8e30d84` CI 進行中~~ **QA-6 對 `c8e30d84` 判不可合併（2 MUST）**：MUST-1 🛡️ 持股頁卡④（冷啟動、缺真實廣度兩支）與卡⑤（缺真實廣度那支）在 v2 卡面畫成紅卡「這一格畫不出來」（`page_hold.V2_SHORT_ROWS` 摘錄對不上新原文 ⇒ KeyError）；MUST-2 AI 個股評分被擋的字串（`ai_qa_service._regime_blocked_error`）在冷啟動仍附不實救法「按一鍵更新…再問一次」。**兩項已於 QA-6 之後的修正 commit 處理（實作組自述、待獨立 QA-7 複驗＋CI）**；QA-6 的 SHOULD（S-1～S-4 文件／揭露）同一 commit 處理（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（QA-6 判不可合併後修正）） |
| 阻塞 | **無需客戶裁示的阻塞**。若 QA-6 判出 MUST ⇒ 該 MUST 即為阻塞（在 #910 修） |
| 合併條件 | QA-6 判可合併 ＋ CI 綠 ＋ 無衝突。⛔ **不得為交接強行合併**；條件不成立就保持 Open PR |
| QA-6 報告位置 | PR #910 描述／留言（總管會補）。⛔ scratchpad 不在 GitHub，**不得引用 scratchpad 路徑作為接手依據** |
| **唯一 Next Safe Action** | 📌 QA-6 已判 MUST 且已在 #910 修（見上「Current Task」），下句的「QA-6」自此讀作「**QA-7**（對修正 commit 的獨立複驗）」（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（QA-6 判不可合併後修正））。讀 PR #910 最新 QA-6 報告與 CI → 若可合併且 CI 綠 → squash merge（`expectedHeadSha` 用**完整 SHA**）→ 驗證 main CI → 回填 HANDOFF／BACKLOG 的 merge SHA；若 QA-6 有 MUST → 在 #910 修、重跑獨立 QA 與 CI |
| 之後順序（依序，不並列） | 1. 重評批 2／VN1-PG 邊界並送客戶裁示（DEC-075 第 4 點；送題附總管推薦）（📌 須開**新對話**、先過 `PROJECT_RULES.md` 第 9.0 節 Model／Effort Gate；屬**送題，不是施工**（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實修正）））。2. 硬期限：`DH-CALIB-CRON` 須在 **2027-01-01** 前修正或暫停。其餘待辦見 BACKLOG，⛔ 未指派不動工 |
| **接手必讀** | ① 先跑 `PROJECT_RULES.md` 的 Model／Effort Gate（第 9.0 節，DEC-073）：#910 收尾＝**Medium 以上**；若需改 L3 語意＝**High**；不足 ⇒ STOP、告知客戶建議 Model／Effort 與理由、等確認切換。② 再讀五個 SSOT：`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、本檔、`docs/PROJECT_STATE.md`（§29 為 Freeze 總覽） |
| 禁止事項 | ⛔ ~~客戶 23:00 後清單~~ 客戶 Freeze 禁止清單（自 2026-10-23 Freeze 起持續有效，見下列「禁止事項（自 2026-10-23 Freeze 起持續有效…）」列）（2026-10-23 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實修正））：新 Batch、VN1-PG、新的大型研究、改投資公式／權重／門檻、刪舊 UI、刪 branch、不可逆清理；⛔ 新增資料來源；⛔ 開 production write（`PRODUCTION_WRITE_APPROVED=False`，`shared/risk_cap_history_policy.py`）、開旗標、開 schedule（DEC-066）。⛔ 刪舊 UI（DEC-019／020；刪除前提見 PROJECT_STATE §29.1）。⛔ 刪 branch（遠端 8 條（量測日 2026-10-23）；最後再一次清，不可逆） |
| QA-6 報告缺席時（2026-10-23 補列；append-only） | PR #910 上（描述／留言）**找不到 QA-6 對 `c8e30d84` 的判定** ⇒ **視為未通過**。處置：派**獨立** QA 組，對接手當時 PR #910 HEAD 相對 `f3dd098c` 的**產品碼差異**重做複驗（實作者不得自驗，`CLAUDE.md` §-2 規則 4）；⛔ 不得自行合併、不得以「CI 綠」代替 QA 判定 |
| 禁止事項（自 2026-10-23 Freeze 起持續有效，直到客戶新指派）（2026-10-23 補列；append-only） | ⛔ 新 Batch／⛔ VN1-PG／⛔ 大型研究／⛔ 改投資公式、權重、門檻／⛔ 刪舊 UI／⛔ 刪 branch／⛔ 開 `PRODUCTION_WRITE_APPROVED`／⛔ 開 Daily Schedule／⛔ 不可逆清理／⛔ 新資料來源。⚠️ 客戶原文「23:00 後」指 Freeze **生效起點**，**不是只限 2026-10-23 當晚**：隔日、換對話、換 AI 一律持續有效，直到客戶新指派解除。依據：`docs/DECISIONS.md` DEC-076、`PROJECT_RULES.md` 第 16 節。 |
| Production（2026-10-23 補列；append-only） | `PRODUCTION_WRITE_APPROVED=False`（`shared/risk_cap_history_policy.py`）；Daily Schedule **NOT APPROVED**（DEC-066 F）；細節（含 `schedule:` workflow 列舉）見 `docs/PROJECT_STATE.md` §29.5。⛔ 交接／Freeze／文件同步／CI 修復一律不得改動 |
| 若只看 main（2026-10-23 補列；append-only） | ~~main 版本檔 §0 停在 #908 時期（寫「批 A 已指派（DEC-075）、未開工」）＝**已過期**。#910 未合併前，以 PR #910 分支（`ccr-310717b7-37xwl6`）上的五個 SSOT（`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、本檔、`docs/PROJECT_STATE.md`）為準；**批 A＋1' 已在 #910 實作**，⛔ 不得重新施工~~ #910 已合併（merge `066f461e`），**main 即為現行**；批 A＋1'＋冷啟動修正已在 main，⛔ 不得重新施工（2026-10-24 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |

### 📌 2026-10-24 #910 合併後（append-only；~~**本段為現行短版，與上表及上三段衝突處以本段為準**~~ 已過時，見下方「DEC-077 裁示後」段；本段「禁止事項」「Production」兩列**效力不變**，由新段沿用（2026-10-24 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新：客戶 2026-10-24 裁示 DEC-077）））

> PR #910 已於 2026-10-24 squash 合併進 main。下表 GitHub 實況為總管實查轉述，撰寫組只以 `git fetch origin main` 確認 main tip 為 `066f461e`；**GitHub 實況 > 本檔**，接手先重查。耐久狀態見 `docs/PROJECT_STATE.md` §28／§29，待辦見 `docs/BACKLOG.md`（§F 為索引），裁示見 `docs/DECISIONS.md`，規則見 `PROJECT_RULES.md`。

| 項目 | 現況（#910 合併後） |
|---|---|
| main | `066f461e`（完整 `066f461ec716abbc40a3830baf2c686415cd4ecf`；含 #910）。cron 會推進 tip，**以 GitHub 為準** |
| #910 | 已 squash 合併（merge `066f461e`）；PR 最後 head＝**最後產品碼 commit `9714d0b3`**（不是 `c8e30d84`；`9714d0b3` 修 QA-6 MUST-1 持股頁卡④⑤ v2 紅卡、MUST-2 AI 評分冷啟動不實救法）。QA：QA-6 對 `c8e30d84` 判不可合併（2 MUST）→ QA-7 對 `9714d0b3` 判**可合併**（0 MUST）；`9714d0b3` CI Fast＋Slow success；mergeable clean。完整 QA-6／QA-7 判定見 PR #910 留言 |
| open PR | 無（#910 已合併）。總管將另開本文件同步 PR —— **本文件 PR 見 GitHub** |
| main 驗證 | ~~merge 後 main CI **以 GitHub Actions 為準**（撰寫組未查）~~ **已成立**：main `066f461e` PR Check run 39995254045 success；`649f739` run 39999485112 success（依 `PROJECT_RULES.md` 第 7 節；總管 GitHub Actions API 實查＋撰寫組 `gh api` 獨立複查）（2026-10-24 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| Current Task | **無進行中實作** |
| **唯一 Next Safe Action** | **開新對話**，先依 `PROJECT_RULES.md` 第 9.0 節跑 Model／Effort Gate，再重評 Data Health 批 2／VN1-PG 邊界並送客戶裁示（DEC-075 第 4 點；附總管推薦方案）—— **送題，不施工** |
| 硬期限 | `DH-CALIB-CRON` 須在 **2027-01-01** 前修正或暫停（BACKLOG 5.1.8） |
| 待客戶裁示 | `DEC076-CONFIRM` 兩項（①指標危險度口徑；②⚡ 行動例示射程）、批 2／VN1-PG 邊界（重評後送題）、`DH-BADGE-RERUN-SEMANTICS`（QA-7 S-1 徽章語意，視覺規格）、`DH-EXPORT-LABEL-READING`（出口燈名業務驗收）等 —— 完整清單見 `docs/BACKLOG.md` §F「Decision Gates」列 |
| 禁止事項 | 沿用上方 Freeze 版「禁止事項（自 2026-10-23 Freeze 起持續有效，直到客戶新指派）」列，**效力不變**（唯「新 Batch」對 C1 解除，見下段 DEC-077；2026-10-24 補註，有意識的更新，不是漏刪，決策者 客戶）：⛔ 新 Batch／VN1-PG／大型研究／改投資公式、權重、門檻／刪舊 UI／刪 branch／開 `PRODUCTION_WRITE_APPROVED`／開 Daily Schedule／不可逆清理／新資料來源 |
| Production | 沿用上方 Freeze 版「Production」列：`PRODUCTION_WRITE_APPROVED=False`；Daily Schedule **NOT APPROVED**（DEC-066 F）；細節見 `docs/PROJECT_STATE.md` §29.5 |
| 若只看 main | #910 已合併，**main 即為現行** |
| 接手必讀 | 同 Freeze 版：先跑 `PROJECT_RULES.md` 第 9.0 節 Model／Effort Gate（重評送題＝High），再讀五個 SSOT |

### 📌 2026-10-24 DEC-077 裁示後（append-only；~~**本段為現行短版，與上表及上四段衝突處以本段為準**~~ 已過時，見下方「C1 合併後」段；本段「禁止事項」「Production」「硬期限」三列**效力不變**，由新段沿用（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：C1 #913 已合併）））

> 客戶 2026-10-24 裁示 **DEC-077**（批 2 × VN1-PG 邊界：採方案 C）。下表 GitHub 實況：撰寫組 `git log` 確認分支基於 main `649f7393`（#911），並以 `gh api` 複查下列兩個 main CI run；**GitHub 實況 > 本檔**，接手先重查（cron 會推進 main tip）。研究摘要見 `docs/PROJECT_STATE.md` §30（AI 研究結論、非客戶裁示）；拆分明細見 `docs/BACKLOG.md` **5.1.10**；裁示全文見 `docs/DECISIONS.md` DEC-077。

| 項目 | 現況（DEC-077 裁示後） |
|---|---|
| main | `649f7393`（#911，五 SSOT 事實同步；其前 `066f461e`＝#910）。cron 會推進 tip，**以 GitHub 為準** |
| main 驗證 | **已成立**：`066f461e` PR Check run 39995254045 success；`649f739` run 39999485112 success（`PROJECT_RULES.md` 第 7 節）。⚠️ 未驗：squash 後 main 樹是否等同 `9714d0b3` |
| open PR | 撰寫時 0 筆（總管實查）；本 SSOT 落盤 PR 由總管開立 —— **以 GitHub 為準** |
| Current Task | **① SSOT 落盤 PR**（DEC-077＋研究結論＋main verification 文件更正；docs-only）→ **② C1 實作批**（DEC-077 已指派、~~**未開工**~~ **已完成並合併 #913（merge `37cf87e6`）**（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：C1 #913 已合併）））：`DH-C1-NA-DROP-LOG`、`DH-C1-PCR-SRC`、`DH-C1-FWD-LEG-ASOF`（BACKLOG 5.1.10） |
| **唯一 Next Safe Action** | ~~SSOT 落盤 PR 合併後開始 **C1**~~（已過時：①② 皆已完成，見下方「C1 合併後」段（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：C1 #913 已合併）））：先過 `PROJECT_RULES.md` 第 9.0 節 Model／Effort Gate（**建議 Opus 5.5／Medium**；客戶建議，仍須依實際工作判斷；跨入 PIT／Risk Cap／投資語意 ⇒ 升級並停下詢問）→ 唯讀盤點已完成（BACKLOG `DH-C1-NA-DROP-LOG` 盤點結果）；實作時再複核 → 實作 → 針對性測試 → 完整 CI → **before／after 零投資輸出變更驗證**（Risk Cap 數字、市場位階、指標危險度、16 燈、健康分、scoring、threshold、weight、freshness／fallback／proxy eligibility、PIT 判斷、投資語意皆不變；任一做不到 ⇒ **立即停下送 Decision Gate**）→ 獨立 QA → PR 合併 → main 驗證 → 五 SSOT 同步 → **停下回報，⛔ 不自動進 C2**（回報：C1 實際完成內容、PR／main SHA、CI／QA、是否確認零投資輸出變更、新發現、C2 前仍需裁示事項） |
| 下一階段 Model／Effort | **C1：Opus 5.5／Medium**（DEC-077 客戶建議；`PROJECT_RULES.md` 第 15 節第 6 點：建議只是參考，新對話須重新判斷，不得假設已切換） |
| 待客戶裁示 | `DEC076-CONFIRM` ①（指標危險度口徑；**C1′ 等它**）②（⚡ 行動例示射程）；**C2 Decision Gate**（VN1-PG「Risk Cap 輸入有效性批」）；**`PROXY-SEMANTICS`**（BIAS240／PCR／台灣 PMI proxy／estimated 資料契約與計分資格；C2 開工前一次裁示；⛔ 不得先立通則）；**`RC-VISIBILITY`**（PIT／C2 後的 UI Decision Gate；目前不恢復顯示）；**`CV1-DR-11`**（`PROJECT_RULES.md` 16.1／DEC-062 Q5 與 DEC-077 3B 的未調和衝突，C2 前併 `PROXY-SEMANTICS` 裁示）；`DH-BADGE-RERUN-SEMANTICS`；`DH-EXPORT-LABEL-READING` 等 —— 完整清單見 `docs/BACKLOG.md` §F「Decision Gates」列 |
| 禁止事項 | 沿用 Freeze 版「禁止事項（自 2026-10-23 Freeze 起持續有效，直到客戶新指派）」列，**唯「新 Batch」對 C1 解除**（DEC-077）：⛔ C1′／C2／VN1-PG 仍禁止；⛔ 大型研究／改投資公式、權重、門檻／刪舊 UI／刪 branch／不可逆清理／新資料來源；⛔ C1′ 或 C2 不得混入 C1 PR；⛔ 研究發現各列（`DH-FUT-FROZEN-MISMATCH`、`DH-EXPORT-FRESHNESS`、schema 文件衝突等）本輪不順手修 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（`shared/risk_cap_history_policy.py`，撰寫組 2026-10-24 grep 實查）；Daily Schedule **NOT APPROVED**（DEC-066 F）；⛔ 不開排程、不做任何 production write；細節見 `docs/PROJECT_STATE.md` §29.5 |
| 硬期限 | `DH-CALIB-CRON` 須在 **2027-01-01** 前修正或暫停（BACKLOG 5.1.8） |
| 回報模式 | 維持 Silent Autonomous Cruise：中間安全工作不逐步回報；只在命中停手條件、需要客戶裁示、或 C1 整批完成時回報（DEC-077 第 5 點） |
| 接手必讀 | 先跑 `PROJECT_RULES.md` 第 9.0 節 Model／Effort Gate，再讀五個 SSOT（`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、本檔、`docs/PROJECT_STATE.md`）；上位 `CLAUDE.md` 同樣須讀 |

### 📌 2026-10-24 C1 合併後（append-only；~~**本段為現行短版，與上表及上五段衝突處以本段為準**~~ 已由下方「C2 Gate 研究後」段取代（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管））

> DEC-077 的 **C1 已合併**（PR #913，squash merge `37cf87e6`）。**停下等客戶裁示 —— 下一步不是自動做 C2**（DEC-077 第 5 點）。下表 GitHub 實況：撰寫組以 `git log`（分支已重置到 main `37cf87e6`）與 `gh api repos/:owner/:repo/pulls/913`（`merged=true`、`merge_commit_sha`、`head.sha`）確認；CI／QA 為總管查證後轉述；**GitHub 實況 > 本檔**，接手先重查（cron 會推進 main tip）。執行紀錄見 `docs/DECISIONS.md` DEC-077「執行紀錄」；結案與新登記見 `docs/BACKLOG.md` 5.1.10；耐久狀態見 `docs/PROJECT_STATE.md` §30.9。

| 項目 | 現況（C1 合併後） |
|---|---|
| main | ~~`37cf87e6`（完整 `37cf87e6103a72cac45d812fc633ab641f9a6b7b`；#913 C1 squash merge；其前 `1c8c1415`＝#912）。~~ 已過時：main 現為 `f48b30bf`（#915 DEC-079），其前 `92d86f72`（#914 DEC-078＋C1 SSOT 同步）、`37cf87e6`（#913 C1）（撰寫組 `git log` 實查，量測日 2026-10-24）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管）。cron 會推進 tip，**以 GitHub 為準** |
| #913（C1） | 已 squash 合併（https://github.com/linchen-20200325/my-stock-dashboard/pull/913）；PR head `29cd7f3e`。PR CI：PR head 29cd7f3e：Fast checks（job 120785311814）success、Slow tests AppTest（job 120788338331）success；run 40064619133。QA：四輪、共五組獨立 QA（A／B／C／D／E）；最終 head 29cd7f3e（只改測試與 docstring）由總管讀 diff＋PR CI 驗證，未再派獨立 QA |
| main 驗證 | main CI：main push run 40066433398（PR Check）conclusion=success；Fast job 120790571734 success（05:29:19→05:41:31Z）、Slow job 120792951874 success（05:41:34→05:59:31Z）。⚠️ 依 `PROJECT_RULES.md` 第 7 節，~~**main verification（main SHA＋main CI conclusion）在結論回填前不成立**~~ main verification **已成立**（main SHA `37cf87e6`＋main CI success）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管，事實回填） |
| open PR | ~~本 C1 後五 SSOT 同步 PR（docs-only）由總管開立 —— **以 GitHub 為準**~~ 已過時：該 SSOT 同步已併入 #914 並合併（`92d86f72`）；#915（DEC-079）亦已合併（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管） —— **以 GitHub 為準** |
| Current Task | **無進行中實作**。C1 三項（`DH-C1-NA-DROP-LOG`、`DH-C1-PCR-SRC`、`DH-C1-FWD-LEG-ASOF`）全部 done（BACKLOG 5.1.10） |
| C1 結果摘要 | 零投資輸出變更：before／after（還原鏈到 `1c8c1415`）＋四輪五組獨立 QA 驗證下游全部相同；已知、接受的唯一差異＝`src/ui/tabs/tab_macro.py` 約 :463 stdout log「有效欄=N」多 1（只影響 log，`DH-TAB-MACRO-LOG-COUNT`）。⚠️「11 處即全部 production ^TWII／VIX `dropna`」＝兩組盤點交叉，非形式化窮舉。限制（未實測）：Streamlit Cloud、GH Actions cron、Windows cp950 未實機跑；外部 API 用 mock |
| **唯一 Next Safe Action** | 依序：**(i)** ✅ **已完成**：確認並回填 main CI run 40066433398 結論（success）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管，事實回填）；原文：確認並回填 main CI run 40066433398 結論（五 SSOT 佔位句）；**(ii)** ~~合併本 SSOT PR。~~ ✅ 已完成（併入 #914 合併，`92d86f72`（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管））。⚠️ main CI 若失敗 ⇒ 依 `PROJECT_RULES.md` 16.4 **停手**（CI／QA 真實失敗且下一修法未授權 → 停手請示），C1 各列 done 不成立。**(iii)** 之後才是 **停下等客戶裁示**：依 DEC-077 第 5 點向客戶回報 C1 結果（實際完成內容、PR／main SHA、CI／QA、是否確認零投資輸出變更、新發現、C2 前仍需裁示事項）。⛔ **不自動進 C2**；⛔ C1′ 仍等 DEC-076 ①；任何送題須附總管推薦方案 —— **送題，不施工** |
| 待客戶裁示 | `DEC076-CONFIRM` ①（指標危險度口徑；**C1′ 等它**）②（⚡ 行動例示射程）；**`PROXY-SEMANTICS`**（BIAS240／PCR／台灣 PMI 一起研究、一起裁示；⛔ 不得先立通則）；**`CV1-DR-11`**（`PROJECT_RULES.md` 16.1／DEC-062 Q5 vs DEC-077 3B，C2 前併 `PROXY-SEMANTICS`）；**C2 Decision Gate**（VN1-PG「Risk Cap 輸入有效性批」）；**`RC-VISIBILITY`**（C2 後的 UI Decision Gate；目前不恢復顯示）；另 `DH-BADGE-RERUN-SEMANTICS`、`DH-EXPORT-LABEL-READING` 等 —— 完整清單見 `docs/BACKLOG.md` §F「Decision Gates」列 |
| 新發現（只登記、未施工） | `DH-RS-PREP-DROPNA`、`DH-NONUTF8-PRINT`、`DH-LI-ASOF-SEMANTICS`、`DH-TAB-MACRO-LOG-COUNT`（BACKLOG 5.1.10） |
| 下一階段 Model／Effort | 下一階段＝客戶裁示後的送題研究（`PROXY-SEMANTICS`／C2 Gate），**不施工**：建議 **High**（⚠️ 撰寫組依 Context Loss Check F 項補列、AI 總管確認（理由：C2 Decision Gate 涉 proxy／estimated 資料契約與計分資格等投資語意）；**非客戶建議**）。依 `PROJECT_RULES.md` 第 15 節第 6 點：建議只是參考，新對話須依第 9.0 節重新判斷，不得假設已切換 |
| 禁止事項 | 沿用「DEC-077 裁示後」段「禁止事項」列，**效力不變**：C1 已完成；⛔ C1′／C2／VN1-PG 仍禁止；⛔ 大型研究／改投資公式、權重、門檻／刪舊 UI／刪 branch／不可逆清理／新資料來源；⛔ 研究發現各列與本次新登記各列本輪不順手修 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（`shared/risk_cap_history_policy.py`，撰寫組 2026-10-24 grep 實查）**未動**；Daily Schedule **NOT APPROVED**（DEC-066 F）。既有帳本 cron 合併後預期會（程式路徑讀碼成立；GH Actions cron 未實機驗證）把四欄 `*_as_of` 寫進 `data_cache/macro_forward_test/signals.parquet` —— **既有寫入多了四欄，不是新的 production write**；細節見 `docs/PROJECT_STATE.md` §29.5 |
| 硬期限 | `DH-CALIB-CRON` 須在 **2027-01-01** 前修正或暫停（BACKLOG 5.1.8） |
| 回報模式 | 維持 Silent Autonomous Cruise；C1 整批完成＝DEC-077 第 5 點的回報時點 |
| 接手必讀 | 先跑 `PROJECT_RULES.md` 第 9.0 節 Model／Effort Gate，再讀五個 SSOT（`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、本檔、`docs/PROJECT_STATE.md`）；上位 `CLAUDE.md` 同樣須讀 |

> 📌 2026-10-24 **DEC-078**（客戶裁示，append-only）：(A) 小批次採 Minimum Sufficient Effort／targeted tests 優先（Risk Cap／投資語意／資料有效性／proxy／PIT／投資公式／L3 仍 High＋完整 QA；required checks 不取消，見 `PROJECT_RULES.md` 第 17 節）；(B) CI Fast／Slow 平行開始（`pr-check.yml` 移除 `slow-tests` 的 `needs`；Fast 仍 blocking、Slow 仍 informational）。本 PR：`claude/gracious-hypatia-1cjuh8`（docs＋workflow，~~PR 號待開立回填~~ PR #914（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管，事實回填））。📌 #914 已合併（`92d86f72`）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管）。

> 📌 2026-10-24 **DEC-079**（客戶裁示，append-only）：額度／context 預判不足時不等歸零，提前執行 Handoff Save Check 與 Context Loss Check（預判性 Safe Checkpoint）；規則見 `PROJECT_RULES.md` 第 11 節、第 15 節第 7 點；裁示全文 `docs/DECISIONS.md` DEC-079。已合併為 #915（`f48b30bf`）（撰寫組 `git log` 實查）。

### 📌 2026-10-24 C2 Gate 研究後（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已由下方「C2 裁示後」段取代；本段「Production」列**效力不變**，由新段沿用（2026-10-24 有意識的更新，不是漏刪，決策者 客戶；DEC-080））

> `PROXY-SEMANTICS`／C2 Decision Gate **研究完成（docs-only，不實作）**。本段只放 pointer：Gate 全文 `docs/vnext/VNEXT_1_0_DECISION_GATES.md` §7；新登記 `docs/BACKLOG.md` 5.1.11；耐久摘要 `docs/PROJECT_STATE.md` §31。**GitHub 實況 > 本檔**，接手先重查。

| 項目 | 現況 |
|---|---|
| main | `f48b30bf`（#915 DEC-079）；其前 `92d86f72`（#914）、`37cf87e6`（#913 C1）（撰寫組 `git log` 實查，量測日 2026-10-24）；cron 會推進 tip，**以 GitHub 為準** |
| 本批 | 分支 `claude/gracious-hypatia-1cjuh8` 上的 docs-only commit（C2 Gate 研究落盤；未開 PR，是否開 PR 由總管決定）；⛔ 未改 code／tests／workflow／data |
| Current Task | **無進行中實作** |
| **current blocker** | ~~**等客戶裁示 C2 Decision Gate**~~ 已裁示（DEC-080），見下方「C2 裁示後」段（2026-10-24 有意識的更新，不是漏刪，決策者 客戶；DEC-080）（原文：Gate §7.4 六題：資料身分規則方案、BIAS240 估算、PCR 法人估算、PMI 轉載／沿用快照、7 天沿用揭露、C2a／C2b 拆段）；`DEC076-CONFIRM` ①② 仍未裁示（與 16 燈處置相關）；`CV1-DR-11` 隨第 1 題；`RC-VISIBILITY` 在 C2 後） |
| **next safe point** | ~~客戶裁示後，依裁示開 **C2a**（shadow：只記錄 provenance／eligibility／as_of、不改計分；以客戶對 Gate §7.4 第 6 題的裁示為準）。⛔ 裁示前不施工~~ 已過時，見下方「C2 裁示後」段（2026-10-24 有意識的更新，不是漏刪，決策者 客戶；DEC-080） |
| 下一階段 Model／Effort | **高能力模型／Effort High**（C2 涉 proxy／estimated eligibility、PIT、Risk Cap 投資語意，`PROJECT_RULES.md` 第 17 節／DEC-078 A-2 仍 High＋完整 QA；建議只是參考，新對話須依第 9.0 節重新判斷，不得假設已切換） |
| 禁止事項 | 見 Gate §7.5：C1′、C2 實作（含 C2a）、VN1-PG production write、Risk Cap 公式／門檻／權重、`is_proxy` 語意修正、新增或替換 production source、`RC-VISIBILITY` UI 改動（需線框）；其餘沿用「C1 合併後」段禁止事項 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（未動）；Daily Schedule NOT APPROVED（DEC-066 F） |

### 📌 2026-10-24 C2 裁示後（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已過時，見下方「2026-10-24 Safe Checkpoint」段；本段「禁止事項」「Production」兩列**效力不變**，由新段沿用（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管））

> 客戶 2026-10-24 已裁示 C2 Decision Gate（**DEC-080**，逐字全文在 `docs/DECISIONS.md`）。本段只放 pointer：Gate 標記 `docs/vnext/VNEXT_1_0_DECISION_GATES.md` §7.4／7.7；施工列 `docs/BACKLOG.md` 5.1.10 **C2a**／**C2b**；耐久摘要 `docs/PROJECT_STATE.md` §31 末條。**GitHub 實況 > 本檔**，接手先重查。

| 項目 | 現況 |
|---|---|
| main | `e813c5f0`（#916 C2 Gate 研究落盤）；其前 `f48b30bf`（#915）（撰寫組 `git fetch`＋`git log` 實查，量測日 2026-10-24）；cron 會推進 tip，**以 GitHub 為準** |
| 本批 | 分支 `claude/gracious-hypatia-1cjuh8` 上的 docs-only commit（DEC-080 落盤；未開 PR，是否開 PR 由總管決定）；⛔ 未改 code／tests／workflow／data |
| **current active work** | **C2a**（資料契約 observability／contract implementation：記 provenance、freshness、as_of、eligibility；建立 policy table／schema）—— **已指派、尚未開工**；⛔ **零投資輸出變更**（不得改任何 Risk Cap 分數、門檻、權重或投資輸出），須以 before／after 證明 |
| **current blocker** | **無**（C2a 依客戶「完成 GitHub Verification Gate 後，再開始 C2a」指派；總管確認 Freeze「新 Batch」對 C2a 解除（客戶原文見 DEC-080 來源欄；『Freeze 解除』為總管讀法））。`DH-PMI-PUBLICATION-WINDOW-SPEC`：總管判定現有規則不構成正式定義；C2a 記為 `undetermined_pending_spec`、不自定數字；規格提案於 C2a 觀測後隨 C2b Gate 送客戶 —— **不是 C2a blocker** |
| **next safe point** | C2a 合併 ＋ main CI 綠 ＋ 取得實際觀測結果 → 總管送 **C2b Decision Gate**（附推薦方案）。⛔ C2b 未經客戶另行裁示不得開始 scoring 行為修改 |
| 下一階段 Model／Effort | **高能力模型／Effort High**（客戶建議；C2a 屬資料有效性／proxy·estimated eligibility／freshness，`PROJECT_RULES.md` 第 17 節／DEC-078 A-2 仍 High＋完整相關 QA；建議只是參考，新對話須依第 9.0 節重新判斷，不得假設已切換） |
| 禁止事項 | C2a ⛔ 清單見 `docs/BACKLOG.md` 5.1.10 **C2a** 列（改 Risk Cap scoring／threshold／weight／公式／Required Core 數量、production write、Daily Schedule、`RC-VISIBILITY` 正式 UI、開始 C2b、開始 C1′、順手處理 DEC-076 ①②）；Gate §7.5 現行範圍註；其餘沿用「C1 合併後」段禁止事項 |
| 仍待客戶 | `DEC076-CONFIRM` ①②（**維持 pending、與 C2 分開**；C1′ 等 ①）；`RC-VISIBILITY` 揭露線框（DEC-080 第 5 點，先線框／文字草稿）；C2b（C2a 後送）；完整清單見 `docs/BACKLOG.md` §F「Decision Gates」列 |
| Production | 沿用上段：`PRODUCTION_WRITE_APPROVED=False`（未動）；Daily Schedule NOT APPROVED（DEC-066 F） |

### 📌 current handoff（2026-10-24 Safe Checkpoint）（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已過時，見下方「2026-10-24 C2a-2 後」段；本段「禁止事項／Production」列**效力不變**，由新段沿用（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管））

> 依 DEC-079 預判性 Safe Checkpoint（`PROJECT_RULES.md` 第 6、11、15 節）落盤；客戶指示「不得開始 C2a-2」並進入交接。⛔ **新對話必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點），不得因本段內容假定 GitHub 狀態**；本段只是導引，不是事實來源。待辦細節只在 `docs/BACKLOG.md`（§F 索引＋5.1.10 C2a-1／C2a-2／C2b 列）；接手操作規則見 `docs/PROJECT_STATE.md` §32。

| 項目 | 現況（量測 2026-10-24，撰寫組 `git fetch`＋`gh api` 實查，會過期） |
|---|---|
| main | `74dc891d`（#918 C2a-1）；其前 `f9c76087`（#917 DEC-080 落盤）、`e813c5f0`（#916 C2 Gate 研究）、`f48b30bf`（#915）、`92d86f72`（#914）、`37cf87e6`（#913 C1）。cron 會推進 tip，**以 GitHub 為準** |
| Open PR | 0 |
| main CI | main push run 40085401541（PR Check，for `74dc891d`）success |
| 完成到哪 | **C2a-1 已完成、未接線**（#918：新增 `shared/input_provenance_policy.py`、`src/compute/macro/input_provenance.py`、`tests/test_c2a_input_provenance.py`，另改 `tests/test_c1_observability.py` 白名單；產品碼零引用、零投資輸出變更；兩組獨立稽核＋修正輪）。**C2a-2 尚未開始** —— 草稿曾在前一對話容器本機實作並經兩組稽核，但**從未提交 GitHub、已遺失**，⛔ 不得假定存在 |
| current active work | **無**（停在 checkpoint） |
| blocker／Decision Required | 無客戶 blocker。仍待：C2b Decision Gate（待 C2a-2 觀測）；`DH-PMI-PUBLICATION-WINDOW-SPEC`（規格待提，隨 C2b）；`DEC076-CONFIRM` ①②（pending；C1′ 等 ①）；`RC-VISIBILITY`（待線框）—— 清單見 BACKLOG §F |
| **唯一 Next Safe Action** | 新對話先做 GitHub Verification Gate（確認 main／Open PR／CI）→ 依 DEC-080 **重新實作 C2a-2**，帶入 BACKLOG 5.1.10 C2a-2 列的六點稽核發現；High Effort |
| 下一階段 Model／Effort | **高能力模型／Effort High**（C2a-2 屬 Risk Cap 資料有效性／freshness，第 17 節仍 High＋完整 QA）；建議只是參考，新對話須依第 9.0 節重新判斷，不得假設已切換 |
| 禁止事項／Production | 沿用「C2 裁示後」段，效力不變；`PRODUCTION_WRITE_APPROVED=False`（撰寫組 2026-10-24 grep 實查）、Daily Schedule NOT APPROVED（DEC-066 F） |

### 📌 current handoff（2026-10-24 C2a-2 後）（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已過時，見下方「2026-10-24 大盤 Gate 後」段；本段「Production」列**效力不變**，由新段沿用（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）））

> C2a-2 已依 DEC-080 實作（PR #920）；客戶 2026-10-24 指示「完成 C2a-2 後停手，不自動進 C2b。」⛔ **接手必須重新做 GitHub Verification Gate**（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）；本段只是導引、不是事實來源。待辦細節只在 `docs/BACKLOG.md`（§F 索引＋5.1.10 C2a-2 列＋5.1.12）；狀態摘要 `docs/PROJECT_STATE.md` §33。

| 項目 | 現況（量測 2026-10-24 21:47 台北，撰寫組 `git fetch`＋`gh api` 實查，會過期） |
|---|---|
| main | tip `03a75994`（cron：板塊資金泡泡圖每日增量）；最後非 cron commit＝`0a78f308`（#919 Safe Checkpoint）。cron 會推進 tip，**以 GitHub 為準** |
| Open PR | ~~#920（C2a-2；base main；撰寫時 open、未合併、mergeable clean）~~ #920 **已合併**（merge `ea176b8d`，2026-10-24T14:31:57Z；`gh api` 實查）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| CI | PR #920 `981e2f69`：Fast checks（job 120883293627）success、Slow tests（job 120883293857）success；~~QA 修正 commit 的 CI 撰寫時未查（見 PR #920）~~ QA 修正 commit `dc2fa365`（PR head）：Fast checks（job 120893028983）、Slow tests（job 120893029189）於 22:11 台北 `gh api` 實查為 **in_progress**（結果未知；PR mergeable_state＝unstable，CI 未完成所致）—— 以 GitHub 為準（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| 完成到哪 | **C2a-2 實作完成**：寫檔分支附加觀測欄 `input_provenance_shadow`（`c2a-shadow-1`），零投資輸出變更；獨立 QA 兩組判可合併（總管轉述）；**合併待總管執行並於合併後驗證 main CI**（本段撰寫時未合併）。C2a-1（#918）已完成。**C2b 未開始** |
| working tree／stash／worktree | ~~**撰寫時（21:47 台北）**：branch `claude/determined-euler-32xqjn`＠`981e2f69`；未提交修改：`shared/na_drop_log.py`、`src/services/risk_cap_apply.py`、`tests/test_batch_z65.py`、`tests/test_c2a_risk_cap_shadow.py`（另一實作 agent 的 QA 修正，進行中、尚未提交）＋本批四份 docs；~~ **現況（22:11 台北，撰寫組 `git status` 實查）**：上列 QA 修正已提交為 `dc2fa365`（`shared/na_drop_log.py` 僅新增公開別名 `safe_print`，純別名）、docs 已提交為 `2d31f9fc`；branch＠`dc2fa365`，`git status` 乾淨（本修正輪 docs 提交前）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；`git stash list` 空；`git worktree list` 只有主 worktree。⚠️ 另一 agent 可能仍在提交，以 GitHub／`git status` 實查為準。（舊 UI 壓測 `stash@{0}` 只在原容器，本容器不存在，DEC-019） |
| current active work | C2a-2 QA 修正提交＋合併（總管負責）；合併後停手 |
| blocker／Decision Required | C2b Decision Gate（待真實寫檔輪次觀測結果）；`DH-PMI-PUBLICATION-WINDOW-SPEC`（規格待提，隨 C2b）；`DEC076-CONFIRM` ①②（pending；C1′ 等 ①）；`RC-VISIBILITY`（待線框）；5.1.12 三項治理缺口（只登記）—— 清單見 BACKLOG §F |
| **唯一 Next Safe Action** | 確認 #920 合併＋main CI 綠 → 取得**真實寫檔輪次**的 `input_provenance_shadow` 觀測結果 → 準備 C2b Decision Gate 送客戶（附推薦方案）；⛔ 不得開始 C2b |
| 下一階段 Model／Effort | **高能力模型／Effort High**（C2b Gate 屬 Risk Cap 計分資格／freshness，第 17 節 High）；建議只是參考，須依第 9.0 節重新判斷，不得假設已切換 |
| 禁止事項 | C2b（計分行為修改）、C1′、DEC-076 ①②、Risk Cap 公式／門檻／權重／Required Core 數量、`RISK_CAP_RULESET_VERSION` 升版、`is_proxy` 翻轉、production write、Daily Schedule、`RC-VISIBILITY` 正式 UI、新增或替換 production source；其餘沿用「C2 裁示後」段 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（撰寫組 2026-10-24 grep `shared/risk_cap_history_policy.py` 實查，未動）；Daily Schedule NOT APPROVED（DEC-066 F） |

### 📌 current handoff（2026-10-24 大盤 Gate 後）（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已過時，見下方「2026-10-25 大盤頁實作批」段；本段「Production」列**效力不變**，由新段沿用（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）））

> C2a-2 已合併；客戶指示 C2a-2 後停手、不自動進 C2b。目前在 📊 大盤頁 Decision Gate：草稿已備妥、**未核准**。⛔ 接手必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）；本段只是導引。待辦細節在 `docs/BACKLOG.md`（`VN1-MT-IA`／`VN1-MT-HOME`／`UIM-*`／`UIM-MKTGATE-DOC-DRIFT`）；狀態摘要 `docs/PROJECT_STATE.md` §34。

| 項目 | 現況（量測 2026-10-25 00:05 台北，撰寫組 `git fetch`＋`gh api` 實查，會過期） |
|---|---|
| main | `ea176b8d`（#920 C2a-2 squash merge，2026-10-24T14:31:57Z）；cron 會推進 tip，**以 GitHub 為準** |
| Open PR | 0（`gh api pulls?state=open` 空） |
| main CI | `ea176b8d` Fast checks（job 120898574713）success、Slow tests（job 120898574513）success |
| 完成到哪 | **C2a-2 done**（#920；觀測欄 `input_provenance_shadow`，零投資輸出變更）。**C2b 暫停**：等真實寫檔輪次的觀測結果後再備 C2b Decision Gate（⛔ 不得開始 C2b） |
| current task | **📊 大盤頁 Decision Gate 已備妥**：`docs/vnext/MARKET_PAGE_DECISION_GATE_2026-10-24.md`（~~v2~~ v3（commit `ab8b8342`；另一 agent 正在做 v3.1 措辭修正）；已完成**三輪獨立複驗**（第三輪結論：剩餘項皆為措辭，修正中）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；舊→新覆蓋矩陣、文字線框、可施工 W1～W13、卡住 G*、裁示題 Q1～Q4）。⛔ **未核准**；矩陣「沒有遺漏」**仍未證明**~~（三次皆單組），v2 修訂未經第二輪複驗（該檔附錄 C）~~（每輪皆單組；見該檔附錄 C）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| working tree／stash／worktree | ~~2026-10-25 00:04 台北：branch `claude/determined-euler-32xqjn`＠`1f4540a1`（＝main `ea176b8d`＋2 個 commit：`6da53f5e`、`1f4540a1`，新增上列 Gate 檔，尚未開 PR）；`git status`（00:06 台北）未提交：本批三份 docs＋Gate 檔本身（另一 agent 編輯中）；~~ **2026-10-25 00:11 台北**：branch `claude/determined-euler-32xqjn`＠`ab8b8342`（＝main `ea176b8d`＋4 個 docs commit：`6da53f5e`、`1f4540a1`、`c3b3fd7e`、`ab8b8342`）；總管將以 PR 合併此 branch（00:11 實查尚無 open PR）；`git status` 在本批 docs 編修前乾淨（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；`git stash list` 空；`git worktree list` 只有主 worktree。⚠️ 另一 agent 仍在編輯 Gate 檔，以 `git status` 實查為準 |
| blocker／Decision Required | **客戶裁示 Q1～Q4**（Gate 檔 §6）；C2b Decision Gate（待觀測）；`DH-PMI-PUBLICATION-WINDOW-SPEC`；`DEC076-CONFIRM` ①②；`RC-VISIBILITY`（線框）；`UIM-MKTGATE-DOC-DRIFT`（只登記） |
| **唯一 Next Safe Action** | ~~等客戶裁示 Q1～Q4 → 裁示後開 **大盤頁實作批**（Gate 檔 §4 的 W* 清單；先過 9.0 Gate）~~ Gate 已送客戶（2026-10-25）→ 等客戶裁示 Q1～Q4 → 大盤頁實作批（Gate 檔 §4 的 W* 清單；先過 9.0 Gate）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）） |
| 下一階段 Model／Effort | 實作批：**高能力模型／Medium～High**（UI 接線 Medium；凡碰 Risk Cap 顯示的部分 High）；建議只是參考，須依第 9.0 節重新判斷，不得假設已切換 |
| 禁止事項 | 線框核准前寫 UI code；恢復 Risk Cap 顯示（`RC-VISIBILITY`）；C2b；改公式／門檻／權重；新增或替換資料來源；刪舊 UI；其餘沿用「C2a-2 後」「C2 裁示後」段 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（撰寫組 2026-10-25 grep `shared/risk_cap_history_policy.py:216` 實查，未動）；Daily Schedule NOT APPROVED（DEC-066 F） |

### 📌 current handoff（2026-10-25 大盤頁實作批）（append-only；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 現行以本段末「📌 2026-10-25 #922 合併後」為準（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管））

> 客戶已裁示大盤 Gate（DEC-081，2026-10-25）；📊 大盤頁已在分支實作完成，**等獨立 QA 與客戶驗收**。⛔ 接手必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）；本段只是導引。待辦在 `docs/BACKLOG.md` 5.1.13（`UIX-*`，含新增 `UIX-MKT-*`）；狀態摘要 `docs/PROJECT_STATE.md` §36。

| 項目 | 現況（量測 2026-10-25 10:00 台北，撰寫組 `git`＋`gh api` 實查，會過期） |
|---|---|
| main | `5e2e6e23`（#921 大盤 Gate 文件，squash merge）；Fast checks／Slow tests／export 皆 success；cron 會推進 tip，**以 GitHub 為準** |
| 本分支 | `claude/determined-euler-32xqjn` @ `6dad38cb`＝main `5e2e6e23`＋2 個 commit：`500028a0`（DEC-081 落盤，docs）、`6dad38cb`（大盤頁實作）；origin 同名分支也在 `6dad38cb`。**尚未開 PR**（`gh api pulls?state=open` 為 0）；`6dad38cb` 在 GitHub 上**查不到 check run** ⇒ CI 尚未驗證 |
| 本批完成 | 📊 大盤頁 `src/ui/views/page_market.py`（L5）＋`shared/market_conclusion.py`（L0 結論句組字）＋`tests/test_page_market.py`（commit 訊息自述 43 fast＋2 slow）；導覽「📊 大盤」排第一；「🚦 今天」頁零改動、兩頁並存。Gate 檔 W1～W9、X1～X11 已做（X11 只放指路到 📖 憑什麼 › AI 問答）。全站互動覆蓋矩陣初稿 `docs/vnext/INTERACTION_COVERAGE_MATRIX_2026-10-25.md`；Gate 檔 §3「新UI」欄已依實作更新＋附錄 D 施工結果 |
| 本批沒做 | 全球資金流向、全球風險雷達 9 項（V-RADAR-1）、外資連續天數、熱錢三角（計算住舊 UI）、櫃買（總管轉述：無 fetcher）、跨頁狀態列；更新鈕字樣仍是「🚀 更新今日戰情」（與線框「🚀 更新大盤資料」不同）。均已登記 `UIX-MKT-*` |
| 刻意不做（規格擋住） | 中國拖累、融券、拐點、Risk-on／off、雙速合議、新聞／門檻類接線、舊結論句 S01～S14、三欄摘要、Risk Cap 獨立數字 |
| ⚠️ 揭露 | 大盤頁直接呼叫 `page_today` 的底線函式（`_load_allocation`、`_render_one`、`_render_update_form` 等），因為 `page_today.py` 被還原鏈守衛釘住、今天頁驗收前不改；今天頁退場前要先把這些函式搬到共用位置（`UIX-MKT-TODAY-COUPLING`）。本批的 docs 與矩陣由單一撰寫組產出，**沒有第二組驗過**；大盤頁沒有在 Streamlit 實機看過（撰寫組） |
| working tree／stash／worktree | 撰寫組編修前（10:00 台北）`git status` 乾淨；本批 docs 編修後未提交：`docs/vnext/INTERACTION_COVERAGE_MATRIX_2026-10-25.md`（新）、`docs/vnext/MARKET_PAGE_DECISION_GATE_2026-10-24.md`、`docs/BACKLOG.md`、`docs/HANDOFF.md`、`docs/PROJECT_STATE.md`；`git stash list` 空；`git worktree list` 只有主 worktree |
| blocker／Decision Required | **客戶驗收 📊 大盤頁**；C2b Decision Gate（待觀測）；`DEC076-CONFIRM` ①②；`RC-VISIBILITY`；`VN1-MT-TREND-DEF`；`DH-PMI-PUBLICATION-WINDOW-SPEC` |
| **唯一 Next Safe Action** | ~~總管：提交本批 docs → 開 PR → 等 CI 綠 → 派**獨立 QA** 驗大盤頁與互動矩陣 → 交**客戶驗收 📊 大盤頁**（互動清單見矩陣 §4.1）→ 客戶指派下一頁。總管推薦下一頁：**👤 我的（Sheet SSOT，`UIX-ME-SHEET-SSOT`）**，起點是矩陣 §7.4 提案；⚠️ 屬 **High**（Sheet 寫入、Google OAuth、權限模型），且須先出線框~~ 見下方「📌 QA 回修後」（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| 下一階段 Model／Effort | 👤 我的：**高能力模型／High**（含 OAuth 與 Sheet 寫入）；只做唯讀綁定的部分可評估 Medium。建議只是參考，須依第 9.0 節重新判斷，不得假設已切換 |
| 禁止事項 | 未經客戶驗收就刪「🚦 今天」頁或任何舊 UI；刪舊 Sheet CRUD；未經核准接任何 Sheet 寫入（`create_new_sheet`／`save_*`／`delete_*`／`add_to_stock_watchlist`／`freeze_current_picks`／`rename_sheet`）；未出線框就新增控制項（含「帶入我的持股」）；開始 C2b；顯示 Risk Cap 獨立數字；改公式／門檻／權重／scoring eligibility；自行定義趨勢；新增或替換資料來源；為了承接而改 `page_today.py`；其餘沿用前段 |
| Production | `PRODUCTION_WRITE_APPROVED=False`（撰寫組 2026-10-25 grep `shared/risk_cap_history_policy.py:216` 實查，未動）；Daily Schedule NOT APPROVED（DEC-066 F） |

📌 **2026-10-25 QA 回修後**（append-only）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管）；本段「唯一 Next Safe Action」以此為準，上表其餘列除下列更新外照舊：

| 項目 | 現況（量測 2026-10-25，撰寫組 `git`＋`gh api` REST 實查，會過期） |
|---|---|
| 狀態 | ~~📊 大盤頁**實作＋QA 回修完成**：分支 `claude/determined-euler-32xqjn`，QA 回修 commit `ad09a04d`（內容見 Gate 檔附錄 D.5）；PR #922 open（draft），head `ad09a04d` 時 Fast checks／Slow tests 皆 in_progress（本 docs commit 推上後 head 會再前進）~~ #922 已合併，見下方「📌 2026-10-25 #922 合併後」（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| 測試 | 實作組自跑：全 fast 30119 passed／28 skipped／0 failed；全 slow 122 passed／5 skipped／0 failed ——**實作組數字**，~~獨立複驗進行中~~ 獨立 QA-A 已於 `ad09a04d` 複驗（見下段）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| 新登記（QA 非阻擋項） | BACKLOG 5.1.13 `UIX-MKT-REPORT-PUSHDOWN`、`UIX-MKT-TWO-LIGHTS`、`UIX-MKT-ENTRY-BUTTONS`、`UIX-MKT-BADGE-RERUN`、`UIX-MKT-X1-WORDING`（既有 `UIX-MKT-UPDATE-LABEL`、`UIX-MKT-STATUSBAR`、`UIX-HOLD-DEADEND` 涵蓋其餘） |
| **唯一 Next Safe Action** | ~~最終 head 的 CI 綠 → merge PR #922 → **客戶驗收 📊 大盤頁**（互動清單見矩陣 §4.1）→ 客戶指派下一頁。總管推薦下一頁：**👤 我的**（Sheet SSOT，`UIX-ME-SHEET-SSOT`，起點矩陣 §7.4 提案），**High** effort（Sheet SSOT／Google OAuth），且須先出線框~~ 見下方「📌 2026-10-25 #922 合併後」（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| 明確未變 | **舊 UI 未刪**（「🚦 今天」頁與舊分頁仍在）；**C2b 未開始**；`PRODUCTION_WRITE_APPROVED=False` **未變**（`shared/risk_cap_history_policy.py:216` 實查）；禁止事項列照舊 |
| #923 與 👤 我的草稿 | **PR #923 已合併**（SSOT 同步＋DEC-082 先草稿、後施工），main＝`c9d8419a`；**👤 我的 Stage A 唯讀盤點＋Stage B 設計草稿完成**：`docs/vnext/ME_PAGE_DRAFT_2026-10-25.md`，等客戶 Stage C 裁示 **Q1～Q8**（題目見草稿 §7）：Q1 👤 我的放哪？／Q2 第一期做多少？／Q3「讀取時會改你的 Sheet」這個修正排在哪一批？／Q4 Sheet 身分怎麼顯示？／Q5 登出代表什麼？／Q6 組合和觀察清單要不要能放在不同本 Sheet？／Q7 要不要能選 🛡️／🎯 分析「哪一本組合／哪一份觀察清單」？。草稿中確認的程式端發現已登記 `docs/BACKLOG.md` 5.1.13（`BUG-SHEET-PUBLINK`、`BUG-SHEET-READWRITE`（High）、`UIX-ME-DEADENDS`、`BUG-SHEET-TITLE-SWALLOW`），皆未開始、待客戶裁示（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |

📌 **2026-10-25 #922 合併後**（append-only）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管）；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已由下方「📌 2026-10-25 👤 我的 Stage C 已裁示（DEC-083）」段取代；本段「明確未變」列**效力不變**，由新段沿用（2026-10-25 有意識的更新，不是漏刪，決策者 客戶；DEC-083）：

| 項目 | 現況（2026-10-25 AI 總管 GitHub 實查、撰寫組 `git log origin/main` 複查，會過期） |
|---|---|
| 狀態 | **📊 大盤頁正式實作已完成**：PR #922 已合併（squash），main＝`286e007548fe8aee9d09e0d594063d4f77110884`；Open PR＝0；main CI「PR Check（pytest fast＋AppTest slow）」在 `286e0075` completed success |
| QA | 獨立 QA-A 於 `ad09a04d` 複驗判**可合併**（fast 30119 passed／28 skipped／0 failed）；PR head `88ccb364` 與 main `286e0075` CI 皆綠 |
| **唯一 Next Safe Action** | ~~**客戶驗收 📊 大盤頁**（互動清單見矩陣 §4.1）。之後下一頁一律依 **DEC-082「先草稿、後施工」**：Stage A 唯讀盤點 → Stage B 新版設計草稿 → Stage C 客戶裁示 Gate（草稿完成必須停手）→ 客戶核准後才 Stage D 實作~~ ~~**客戶驗收 📊 大盤頁**（互動清單見矩陣 §4.1）**＋裁示 👤 我的 Q1～Q8**（`docs/vnext/ME_PAGE_DRAFT_2026-10-25.md` §7）；⛔ 客戶核准草稿前**不得進 Stage D**。DEC-082 流程（Stage A → B → C 停手 → 客戶核准才 D）不變（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管）~~ 已過時：客戶已裁示 Q1～Q8（DEC-083），見下方「📌 2026-10-25 👤 我的 Stage C 已裁示（DEC-083）」（2026-10-25 有意識的更新，不是漏刪，決策者 客戶；DEC-083） |
| 目前規劃中的工作 | ~~**👤 我的：只做草稿（Stage A／B），不實作**~~ **👤 我的 Stage A 盤點＋Stage B 草稿已完成**（`docs/vnext/ME_PAGE_DRAFT_2026-10-25.md`），~~**停在 Stage C 等客戶裁示**~~ Stage C 已裁示（DEC-083，見下方新段）（2026-10-25 有意識的更新，不是漏刪，決策者 客戶；DEC-083）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管）；⛔ 客戶核准草稿前不得寫正式頁面、改 navigation、刪舊 UI、替換既有操作流程、開始 OAuth／Sheet write wiring、新增新的正式投資判斷 |
| 明確未變 | **舊 UI 未刪**（「🚦 今天」頁與舊分頁仍在）；**C2b 未開始**；`PRODUCTION_WRITE_APPROVED=False`；**`RC-VISIBILITY` 未完成**；禁止事項列照舊 |

📌 **2026-10-25 👤 我的 Stage C 已裁示（DEC-083）**（append-only）（2026-10-25 有意識的更新，不是漏刪，決策者 客戶；DEC-083）；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已由下方「📌 2026-10-25 👤 我的 P1 待合併（PR #927）」段取代；本段「明確未變」「禁止事項（DEC-083 G 段）」「P2」三列**效力不變**，由新段沿用（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））：

> 客戶 2026-10-25 對 👤 我的 Stage C 完整裁示：**Q1～Q8 全採 A**，另含 Sheet Safety 修復批（B1～B5）、P1 Stage D 條件、dead-end 修正、舊 UI Removal Gate、大盤頁、禁止事項、施工順序（A～H 段）。全文逐字見 `docs/DECISIONS.md` **DEC-083**；待辦見 `docs/BACKLOG.md` 5.1.13（`BUG-SHEET-READWRITE`、`BUG-SHEET-PUBLINK`、`SHEET-SAFETY-B4-SINGLE-WRITER`、`SHEET-SAFETY-B5-CACHE`、`ME-P1`、`ME-P2` 等）；摘要 `docs/PROJECT_STATE.md` §37。⛔ 接手必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）。

| 項目 | 現況（2026-10-25 撰寫組 `git fetch`＋`gh api` REST 實查，會過期） |
|---|---|
| main | `bb521d0298a7965e0764ddefd7439399f2a9d548`（#924 👤 我的 Stage A／B 草稿）；Fast checks／Slow tests 皆 completed success；Open PR＝0；cron 會推進 tip，**以 GitHub 為準** |
| 狀態 | 👤 我的草稿 `docs/vnext/ME_PAGE_DRAFT_2026-10-25.md` **已裁示 DEC-083**；~~本次落盤（DEC-083＋SSOT 同步）在分支 `claude/determined-euler-32xqjn`，**docs only、未開 PR**~~ 落盤已由 #925 合併；Sheet Safety 批~~在 PR #926（待 CI／合併）~~ PR #926 已合併（`55601f42`）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| **施工順序（DEC-083 H 段）** | **1** 落盤本次完整 Stage C 裁示（本 commit）→ **2** Sheet Safety 修復批（B1～B5，High）→ **3** 獨立 QA → **4** CI／merge／main verification → **5** 👤 我的 P1（Stage D）→ **6** P1 獨立 QA → **7** CI／merge／main verification → **8** 停手回報 → **9** ⛔ 不自行進 P2 |
| **唯一 Next Safe Action** | ~~步驟 1 合入 main 後 → **步驟 2：Sheet Safety 修復批**（高能力模型／High；Silent Autonomous Cruise）：B1 read 真正唯讀（`BUG-SHEET-READWRITE`）、B2 `forward_test_picks` 讀取零寫入（**無法安全分離 → 停手送 Decision Gate**）、B3 單一 Sheet ID parser（`BUG-SHEET-PUBLINK`）、B4 單一綁定寫入契約（`SHEET-SAFETY-B4-SINGLE-WRITER`）、B5 只失效本人快取（`SHEET-SAFETY-B5-CACHE`；**做不到安全 per-user invalidation → 先研究並送 Gate**，⛔ 不得用全域 `.clear()` 假裝完成）。⛔ Sheet Safety 批 QA／CI／merge／main verification 全部完成前**不得開始 👤 我的 P1**~~ **步驟 1 done**（#925 已合併，main `7739a6aa`）；**步驟 2～3 done**，~~待 CI／合併~~ 步驟 4 done（PR #926 已合併 `55601f42`）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））：Sheet Safety 修復批 B1～B5 在 PR #926（分支 `claude/determined-euler-32xqjn` @ `344f2a1c`），兩組獨立 QA 各一輪回修後皆判「可合併」。~~**下一步**：#926 CI 綠 → merge → main verification → **👤 我的 P1 Stage D**（`ME-P1`）~~ 已過時，見下方「📌 2026-10-25 👤 我的 P1 待合併（PR #927）」（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；殘留項見 `docs/BACKLOG.md` 5.1.13 `SHEET-GLOBAL-CLEARS` 等 11 列（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管） |
| 👤 我的 P1 範圍（`ME-P1`） | 側欄獨立「👤 我的」（Q1）；登入／登出／重新登入、Sheet URL／ID、Drive 清單、明確選擇／切換、重新讀取、active Sheet／portfolio／watchlist（Q2）；顯示「Sheet 名稱＋ID 末 6 碼」（Q4）；登出全清含 silent marker、不得自動恢復（Q5）；組合與觀察清單同一本、legacy 不一致時白話警示＋使用者明確重選（Q6）；全站共用 active portfolio／watchlist、不得再用「名稱排序第一本」（Q7）；**唯一本自動綁取消**（C 段）；完成後依 D 段修 dead-end（Sheet／登入／切換 → 👤 我的；CRUD → 「目前請切回舊版 → 📁 組合管理；新版 CRUD 會在下一階段處理。」） |
| P2（`ME-P2`） | 建立／rename／刪 Sheet、組合／觀察清單／持股列 CRUD —— **未授權**，須另開 Stage A／B／C Gate（DEC-082）；P2 完成前保留舊「📁 組合管理」 |
| 明確未變 | **📊 大盤頁仍等待客戶實際 UI 驗收**（F 段；不阻止本次落盤與 Sheet Safety 批）；**舊 UI 全部保留**：🚦 今天（大盤頁驗收前不得刪）、📁 組合管理、側欄 Google、Sheet CRUD、legacy controls —— 刪除須走 E 段 Removal Gate（capability inventory → Old→New mapping → implementation → interaction coverage → regression → customer verification → Removal Decision Gate）；**C2b 未開始**；`PRODUCTION_WRITE_APPROVED=False`（撰寫組 2026-10-25 grep `shared/risk_cap_history_policy.py:216` 實查，未動）；Daily Schedule NOT APPROVED（DEC-066 F）；`RC-VISIBILITY` 未完成 |
| 禁止事項（DEC-083 G 段） | 不開始 C2b；不改 Risk Cap；不顯示 Risk Cap 正式數字；不翻 `PRODUCTION_WRITE_APPROVED`；不新增 production source；不修改投資公式／門檻／權重；不動不可重建歷史；不因 read 自動 write；不因 missing 自動建立資料；不因 schema mismatch 自動修資料；其餘沿用前段 |
| 下一階段 Model／Effort | 客戶指定：高能力模型／**High**（H 段）；新對話仍須依 `PROJECT_RULES.md` 第 9.0 節重新判斷，不得假設已切換 |
| ⚠️ 揭露 | 本段與 DEC-083 摘要由單一撰寫組產出，**沒有第二組驗過**（`CLAUDE.md` §-2 規則 6）；`BUG-SHEET-TITLE-SWALLOW` 排入 P1 前置為撰寫組讀法（客戶原文未逐字點名） |

📌 **2026-10-25 👤 我的 P1 待合併（PR #927）**（append-only）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已由下方「📌 2026-10-25 👤 我的 P1 已合併（PR #927）—— 停手等客戶」段取代（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））：

> ⛔ 接手必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）。狀態摘要 `docs/PROJECT_STATE.md` §38；待辦 `docs/BACKLOG.md` 5.1.13 `ME-P1` 與 `NAV-PERSIST` 起 11 列。

| 項目 | 現況（2026-10-25 撰寫組 `git fetch`＋`gh api` REST 實查，會過期） |
|---|---|
| main | `22c1b1e1`（cron tip；最後非 cron 合併＝#926 Sheet Safety 批 `55601f42`）；**以 GitHub 為準** |
| **Current Task** | **PR #927「👤 我的 P1」待合併**：分支 `claude/determined-euler-32xqjn` ~~@ `4e8c0876`~~ head 已前進（撰寫組再查時 `075e8da7`；仍會前進，**以 GitHub 為準**）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））（本 docs commit 推上後 head 會前進），draft；撰寫組查時 head CI in_progress。合併後 → main verification → **停手回報客戶**（DEC-083 H 段步驟 7～8） |
| **Next Safe Point** | **等客戶裁示**。⛔ **不開始 P2**（`ME-P2`，DEC-083 H.9：不自行進 P2，須另開 Stage A／B／C）；⛔ **不刪舊 UI**（DEC-083 E 段：🚦 今天、📁 組合管理、側欄 Google、Sheet CRUD、legacy controls 全部保留） |
| 待客戶 | ① **📊 大盤頁 UI 驗收**（DEC-083 F 段）；② `SHEET-LOGOUT-SECRETS-DEFAULT`（舊 UI 登出後仍讀部署預設 Sheet 是否可接受）；③ `ME-UI-STRINGS-REVIEW`（👤 我的與 dead-end 改寫句措辭）；④ 覆核 AI 總管的 P1 實作選擇（列於 `docs/DECISIONS.md` DEC-083 下方 PR #927 註：👤 我的排最後、沒選定就不分析、選定只活在 session、部署預設不當 active、🚦 只有部署預設時顯示「尚未綁定」、🔍 持股標示改讀選定、新版側欄只顯示末 6 碼＋空白貼 ID 框）—— **這些是 AI 總管選擇，不是客戶裁示** |
| 沿用 | 上一段「明確未變」「禁止事項（DEC-083 G 段）」「P2」三列照舊有效 |
| ⚠️ 揭露 | 本段由單一撰寫組產出，**沒有第二組驗過**（`CLAUDE.md` §-2 規則 6）；👤 我的未在 Streamlit 實機看過（撰寫組） |

📌 **2026-10-25 👤 我的 P1 已合併（PR #927）—— 停手等客戶**（append-only）（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；~~**本段為現行短版，與上表及上各段衝突處以本段為準**~~ 已由下方「📌 2026-10-26 DEC-085」段取代；本段表格內容（待客戶、Next Safe Point 等）**效力不變**，由新段沿用（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））：

> ⛔ 接手必須重新做 GitHub Verification Gate（`PROJECT_RULES.md` 第 2 節、第 15 節第 3 點）。狀態摘要 `docs/PROJECT_STATE.md` §38；待辦 `docs/BACKLOG.md` 5.1.13。

| 項目 | 現況（2026-10-25 撰寫組 `git fetch` 實查，會過期） |
|---|---|
| main | `ab705fbf`（PR #927 squash merge）；cron 會推進 tip，**以 GitHub 為準** |
| **Current Task** | **👤 我的 P1 已完成並合併**（DEC-083 H 段步驟 5～7）。**已停手**（步驟 8），等客戶審閱回報並裁示 |
| **Next Safe Point** | **等客戶**。⛔ **不開始 P2**（`ME-P2`，DEC-083 H.9）；⛔ **不刪舊 UI**（DEC-083 E 段） |
| 待客戶 | ① **📊 大盤頁 UI 驗收**（F 段）；② `SHEET-LOGOUT-SECRETS-DEFAULT`；③ `ME-UI-STRINGS-REVIEW`；④ 覆核 AI 總管 P1 實作選擇（`docs/DECISIONS.md` DEC-083 下方 PR #927 註，**不是客戶裁示**）；⑤ 是否指派 **P2**（須另開 Stage A／B／C，DEC-082） |
| 沿用 | 上兩段「明確未變」「禁止事項（DEC-083 G 段）」「P2」三列照舊有效 |
| ⚠️ 揭露 | 本段由單一撰寫組產出，**沒有第二組驗過**（`CLAUDE.md` §-2 規則 6） |

📌 **2026-10-26 DEC-085 長期 UI 治理已生效（~~待 PR 合併~~ #931 已合併，main `15cd8fff`）**（append-only）；**本段為現行短版，與上表及上各段衝突處以本段為準**：

| 項目 | 現況 |
|---|---|
| 規則落點 | `PROJECT_RULES.md` 第 19 節；原文與關係 `docs/DECISIONS.md` DEC-085；摘要 `docs/PROJECT_STATE.md` §39 |
| 對進行中工作的影響 | 本條不改變進行中工作的 Gate：~~Stage B／C／D 仍須客戶 Gate（DEC-082）~~（已更正：DEC-082 的正式客戶 Gate 在 Stage C；2026-10-26 有意識的更正，不是漏刪，決策者 AI 總管）；⛔ 不開 P2、⛔ 不刪舊 UI、⛔ 不改 nav（本段不記載任何 Stage 的進度） |
| 沿用 | 上一段「待客戶」「Next Safe Point」「禁止事項」照舊有效 |

📌 **2026-10-26 新 UI Stage A 事實盤點（v2 重做）狀態**（append-only）；**本段為與上方「2026-10-26 DEC-085 長期 UI 治理已生效」段並列的 Stage A v2 狀態段（非第二個現行短版標記；DEC-085 段為唯一現行短版標記，本段不取代它、不降級它）**；兩段衝突處，DEC-085 治理規則優先：

| 項目 | 現況（2026-10-26，docs-only；**以 GitHub 為準**） |
|---|---|
| 舊 Stage A PR #931 | ~~待 PR 合併~~ **已合併**（main `15cd8fff`）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。注意：PR #931 是 DEC-085 長期 UI 治理落盤批（`PROJECT_RULES.md` 第 19 節），不是 Stage A 盤點本身 |
| 舊分支 `docs/newui-stage-a-inventory`（`6666a26c`，基於 `4e6bf8ee`） | **未動的候選材料**：不合併、不修改；其盤點內容由 v2 重新套用並修正稽核發現 |
| 新分支 `docs/newui-stage-a-v2`（main `15cd8fff` 起） | ~~**Stage A 事實盤點重做中**，Draft PR #932~~ **已完成並合併**（PR #932 squash，main `c6cba930`）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：#932 已合併 c6cba930））。只改 `docs/**`，0 行程式、0 測試變更；盤點採 DEC-085 §19.6 四種 Coverage 狀態，責任名（📊／🎯／⚡／🛡️／👤／🩺）只當盤點範圍標籤，不等於現行 nav 或既有 view |
| **Next Safe Point（本輪工作安全停點）** | ~~Stage A v2 完成並由總管複驗後，**在進入 Stage B 前停手**。~~ **Stage A v2 已完成（#932 已合併）；本批已停手，等待客戶指派 Stage B**（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：#932 已合併 c6cba930））。⚠️ 這是**本輪工作安全停點／總管流程（非 DEC-082 條文）**；~~Stage B 須先過客戶裁示（DEC-082）~~ 已更正：DEC-082 的正式客戶 Gate 在 **Stage C**（Stage B 草稿完成後停手等裁示）（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更正）） |
| 下一階段 Model／Effort | Stage B 草稿＝Medium＋Sonnet 等級可行；若涉及 IA 責任對映或投資語意，再依 DEC-084 重判（新對話仍須依 `PROJECT_RULES.md` 第 9.0 節重跑 Gate，建議只是參考） |
| 禁止事項 | ~~⛔ 仍不進 Stage B（本輪）~~（2026-10-26 有意識的更新，不是漏刪：該句僅指當時那一輪；Stage B 草稿已完成，見下方 Stage B 狀態段；決策者＝客戶〔指派 Stage B〕）、⛔ 不做 P2（`ME-P2`）、⛔ 不刪舊 UI、~~⛔ 不開 Stage D~~（2026-10-26 有意識的更新，不是漏刪：Stage C 已核准〔DEC-089〕；Stage D 尚未開始，開始前須先做 D0 實證檢查與 DEC-084 Model×Effort Check；導覽殼須先出線框並經客戶核准；HI-1～HI-6 不在範圍）／⛔ 不改 nav、⛔ 不新增或改定義任何投資語意；待辦見 `docs/BACKLOG.md` `NEWUI-STAGE-A-GAPS`（Stage B 前置 decision-notes，不構成動工授權） |
| ⚠️ 揭露 | 本段由單一撰寫組產出，**沒有第二組驗過**（`CLAUDE.md` §-2 規則 6）；PR 狀態為撰寫當下已知事實，會過期 |

📌 **2026-10-26 New UI Stage B 草稿狀態**（append-only）；**本段是與上方 DEC-085 段、Stage A v2 段並列的狀態段，不是第二個現行短版標記（DEC-085 段仍是唯一現行短版標記，本段不取代它、不降級它）**；衝突處，DEC-085 治理規則優先：

| 項目 | 現況（2026-10-26，docs-only；**以 GitHub 為準**） |
|---|---|
| Stage B 狀態 | **已完成草稿**：`docs/vnext/NEWUI_STAGE_B_DRAFT_2026-10-26.md`（B0～B9，另 B10 為三組獨立 QA 修正紀錄）；~~分支 `docs/newui-stage-b-draft`，PR 待開（Draft）。~~ **#938 已合併（main `0ee86551`）；Stage C 已呈現**（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新：#938 已合併））。B10 修正後**尚未再經獨立複驗** |
| Stage C | ~~**待客戶**~~ **Stage C 已核准（DEC-089）：G1 C／G2 X／G3 B／G4 B／G5 B／G6 A／G7 B＋線框套件核准＋確認表全同意；核准不涵蓋 HI-1～HI-6**（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-089 Stage C 核准））。~~（舊文：**待客戶**：Stage C 才是 DEC-082 的**正式客戶 Gate**，尚未呈現→已呈現（2026-10-26 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））。客戶需回覆 **G1～G7**（G1 導覽架構／G2 🎯 找＋查同頁或兩頁／G3 ⚡ 行動／G4 🩺 資料中心／G5 可點跨頁跳轉／G6 🛡️ 逐檔表／G7 High 待開事項是否另開）＋**線框套件整體核准／退回**＋「⚑／結構性自決項確認表」逐項同意／推翻；輕量確認 Q1～Q4；**沉默不視為同意**，未回覆＝維持現況／暫行）~~ |
| 不授權施工 | ⛔ 本草稿**不授權任何施工**（Stage C 核准後仍須先過 Stage D 前置檢查；導覽殼須先出線框並經客戶核准；HI-1～HI-6 未核准施工）：0 程式碼、0 測試、0 nav 變更、不刪舊 UI、不開 P2、Stage D 尚未開始（開始前須先做 D0 實證檢查與 DEC-084 Model×Effort Check）、不改投資公式／門檻／Risk Cap／趨勢或估值定義、不新增資料來源或 Action 語彙；High 待開清單 HI-1～HI-6 **未決** |
| Next Safe Point | ~~PR CI 綠燈 → Auto-Ship → 向客戶呈現 Stage C~~ 已完成（#938 已合併、Stage C 已呈現）；~~現在等客戶回覆~~ 客戶已裁示（DEC-089）：下一步＝本 docs-only PR CI 綠燈→Auto-Ship→新對話從 `NEWUI-STAGE-D0-EVIDENCE` 開始（2026-10-26 有意識的更新，不是漏刪，決策者 客戶（DEC-089）／AI 總管）；待辦見 `docs/BACKLOG.md` `NEWUI-STAGE-B-DRAFT`，摘要見 `docs/PROJECT_STATE.md` §43 |
| ⚠️ 揭露 | 草稿由單組撰寫、整併一組、QA 三組複驗後逐項修正；程式碼層級宣稱除標 `FACT` 者外為 `INFERENCE`；本段與 PR 狀態為撰寫當下已知事實，會過期 |

## 以下為歷史紀錄與細節（非現況快照；現況以第 0 節與 GitHub 為準）

> 2026-10-22 起，第 1～6 節保留為歷史與細節（DEC-068；舊文字一律不刪）。第 1 節表格是 2026-10-22 早先的快照，下列幾格已就地以刪除線更正。

## 1. 現況（~~量測：2026-10-22，`origin/main`＝`e7e580cc`（cron tip；最後功能合併 #896 `3be26f9b`；實作組 `git log` 實查）~~ 量測：2026-10-22T15:00Z，`origin/main`＝`d3a3e676`（cron tip；最後非 cron 合併＝#898 `1d9e6c1c`；撰寫組 `git fetch` 實查）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））；~~量測：2026-10-21，`origin/main`＝`6c2fd324`（#895；實作組 `git log` 實查）~~）

> 本節為現況快照，每版整表替換（不逐格加刪除線；沿用 #867 作法），歷史見第 2 節與 git history。

| 項目 | 現況 |
|---|---|
| 目前階段 | 目前階段：vNext 1.0（路線 0.9→1.0→2.0→3.0，見 `docs/vnext/VNEXT_PRODUCT_BLUEPRINT.md` §20）；已完成批次不得重做。 |
| 最後一個功能／治理合併（非 cron、不含本版） | ~~`f50d4ee0`（#899；pandas 3.1.0 測試修正，只改測試）~~ `1d9e6c1c`（#898；docs：Handoff Save Check、DEC-067／`PROJECT_RULES.md` 第 15 節、BACKLOG 盤點）；其前 `f50d4ee0`（#899）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正）） ~~`3be26f9b`（#896；Step 4 子步驟 1 開旗標 PR）；其前 `6c2fd324`（#895）~~ ~~`6c2fd324`（#895；DEC-066 C Step 3 完成登記，docs only）；其前 `17e8ee44`（#894）~~ |
| main tip | ~~量測時 tip＝`f50d4ee0`（#899）~~ 量測時 tip＝`d3a3e676`（cron；最後非 cron＝#898 `1d9e6c1c`）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））（~~`e7e580cc`~~、~~`6c2fd324`~~）；cron 會持續推進 tip，引用前重查 |
| active work | 📌 2026-10-22 #897 已合併（`c2824c8f`，關窗完成、旗標 `False`）；現無進行中工作，接手點見第 4 節 3x。~~📌 2026-10-22 **本批**：DEC-066 Step 4 **Fail-Stop 關窗 PR**（客戶裁示 B；分支 `claude/jolly-mccarthy-sonbl8`，base `origin/main`＝`e7e580cc`）：`PRODUCTION_WRITE_APPROVED` → `False`＋政策測試改回＋文件同步；⛔ `.github/`／`scripts/`／`src/` 零 diff。~~ ~~**本批**：DEC-066 Step 4 **子步驟 1＝開旗標 PR**（分支 `claude/jolly-mccarthy-sonbl8`；客戶 2026-10-21 核准）：`PRODUCTION_WRITE_APPROVED` → `True`＋政策測試同步（拒絕路徑測試改 monkeypatch 回 `False`）＋文件同步。⛔ 未改 workflow（`.github/` 零 diff）／WIF／IAM／Environment；⛔ 無 `schedule:`；⚠️ production-write **尚未執行**~~（以上兩段舊文字皆為有意識的變更，不是漏刪） |
| GitHub Environment | 客戶已建立 `production-risk-cap`（Step 1 ✅；設定見規格 8.11.2 末段） |
| workflow environment wiring | Step 2 ✅（#894 已合併）：只有 `production_write` 引用 Environment |
| WIF provider condition | **Step 3 ✅**（2026-10-21 客戶於 Cloud Shell `update-oidc` 只傳 `--attribute-condition`；客戶回報＋總管轉述）：既有四條保留＋`assertion.environment=='production-risk-cap'`＋`assertion.event_name=='workflow_dispatch'`；attribute mapping 5 項完全保留、state ACTIVE。修改後 describe 由客戶確認與總管提供字串一致（撰寫組未見 describe 原文）。反向驗證：run 39589906182（`mode=wif-auth-only`、main、event `workflow_dispatch`、head `17e8ee44`、conclusion failure、2026-10-21 11:09Z；撰寫組 GitHub API 實查） —— `google-github-actions/auth` 在產生 federated token 階段失敗、其他 job 未執行 ⇒ **預期反向結果 PASS**（STS 回應原文撰寫組未見） |
| 正向驗證 | ⚠️ **未實測**：`production_write` 能否在新 condition 下換到 token，首次正向驗證將發生在首次人工 production write（Step 4） |
| 權限測試 job | `wif_auth_only`、`permission_test_writer`（P1／R1）在新 condition 下取不到 writer token（P1 實質退役；10-20 PASS 證據仍有效）；R4／R5 預期仍被拒，但已無法隔離 ref／workflow_ref 變因 |
| `VN1-STORE` reader | 後端 production readiness 完成（空表 PASS，規格 8.10）；⛔ 有資料狀態未驗（`VN1-PG-READBACK`）；⛔ 無 UI 呼叫端 |
| Production Gate | DEC-066：Step 1～3 ✅；Step 4 **Fail-Stop**（2026-10-22，run 39755679219）：一次性窗口關閉、~~本 PR 合併後旗標回 `False`~~ #897（`c2824c8f`）已合併，旗標 `False`（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））；⛔ production-write **從未執行**、System Risk Cap Sheet 無首筆正式紀錄 ~~DEC-066：首次人工 production-write 有條件核准；Step 1～3 ✅；Step 4 子步驟 1（開旗標 PR，flag=`True`）進行中 —— 本 PR 合併後 main 旗標為 `True`；⛔ first production write **未執行**~~ |
| 下一 Gate | **下一完整工作階段先處理 VIX／Point-in-Time 資料時點問題**（`VN1-PG-VIX-ASOF`、`VN1-PG-VETO-TRACE`、`VN1-PG-PIT-CONSISTENCY`；只登記、未實作；開始前依 Minimum Sufficient Effort 規則重新判斷 Effort）→ 修正並驗證後才走**新的**旗標 Gate（新 PR 開旗標＋同日 dry-run 等） ~~開旗標 PR 合併＋main CI 綠 → **當天** dry-run `VALID` → production-write（Environment 人工核准）→ readback → ⛔ **不論結果，下一個 PR 立即改回 `False`**（規格 8.11.4 Runbook；`VN1-PG-FIRST`）~~ |
| Daily Schedule | **NOT APPROVED**（DEC-066 F；`VN1-PG-SCHED`）；⚠️ 新 condition 的 `event_name=='workflow_dispatch'` 會擋 `schedule`，排程設計須一併改 WIF |
| 並行待辦 | `B1-FU-2`／`B2-FU-1` 正式網站登入驗收仍待客戶；G3 遷移另案（`VN1-G3-FU-1`）；workflow／scripts／tests 過期註解同步（`VN1-PG-L-STALE-COMMENTS`，候選） |
| ⚠️ 過期值 | 上一版「下一 Gate＝客戶提供 WIF describe 原文」「Step 3 前 Environment 只擋 `production_write`」已不成立；~~「`PRODUCTION_WRITE_APPROVED` 仍 `False`」自本 PR 合併起不成立（程式內同義過期註解列 `VN1-PG-L-STALE-COMMENTS`，本 PR 未改）~~（2026-10-22：關窗 PR 合併後旗標又為 `False`，該句重新成立）；「下一 Gate＝當天 dry-run → production-write」已不成立（Fail-Stop） |

## 2. 最近完成（皆已合併、main CI success）

> #893～#899 未逐列補入下表，見第 4 節 3t～3x；#898（`1d9e6c1c`，Handoff Save Check＋DEC-067）見第 0 節（2026-10-22 補註）。

| PR | merge sha | 內容 |
|---|---|---|
| #892 | `35f67c0c` | `VN1-STORE` 空白分頁讀取修正：gspread 6.2.1 對空白分頁回 `[[]]`，L1 `normalize_sheet_values` 只把 `[]`／`[[]]` 視為空（schema 守衛未放寬）；獨立 QA 0 MUST-FIX、突變測試轉紅；PR Fast＋Slow success、main push run 39428438762 success（總管查證） |
| #891 | `49009687` | `VN1-STORE` Pre-Hardening：寫入依賴 hash 鎖定、共用 concurrency group、寫前檢查／寫後讀回驗證程式、log-only reader smoke、Environment／WIF 設計提案；PR Check run 39411171816 success（撰寫組 GitHub API 實查，見 BACKLOG `VN1-STORE`） |
| #890 | `56904662` | `VN1-STORE` Production Wiring：L3 reader 讀取服務（無 UI 呼叫端）＋workflow `production-write` mode（閘門在任何 auth 之前，`PRODUCTION_WRITE_APPROVED=False` ⇒ 恆紅）；main CI PR Check run 39389812753 success（2026-10-20 撰寫組 `gh run view` 實查） |
| #884 | `a6eaf72c` | `VN1-STORE` 憑證設定規格（`docs/vnext/VN1_STORE_CREDENTIAL_SPEC.md`）＋DEC-064 憑證裁示登記（docs-only；未改 code／workflow）；main CI PR Check run 39265077027 success（2026-10-19 撰寫組 GitHub API 實查） |
| #883 | `72a970a6` | `VN1-STORE` PoC 收尾同步（docs-only）；main CI 撰寫組未查 |
| #882 | `a45c7405` | `VN1-STORE` 最小 PoC：排程環境計算每日風險上限＋系統歷史紀錄 schema／冪等／比較（不寫 production；DEC-063）；main CI run 39234825821 success（Fast＋Slow；總管轉述）；⚠️ Actions 環境實跑待客戶手動觸發 |
| #881 | `8c4722f4` | `1.0-B3` `VN1-STORE` 保存方式研究（docs-only） |
| #879 | `cef52c2e` | `1.0-B2` 登入持續性：重新整理後以 Google `prompt=none` 靜默恢復登入（⛔ 不保存 Google 憑證；DEC-062 Q2＝B）；main CI run 39203796408 success（Fast＋Slow；總管轉述）；⚠️ 待客戶正式網站驗收（`B2-FU-1`），驗不過退回 A |
| #878 | `4a576b19` | `1.0-B1` 收尾同步（`SEC-2`／`SEC-3` 結案登記、HANDOFF 現況至 `a9ba83c1`；docs-only）；main CI run 39138959174 success（2026-10-19 撰寫組 `gh run list` 實查） |
| #877 | `a9ba83c1` | `1.0-B1` 安全地基：`SEC-3` 關閉匿名經 Service Account 讀 Sheet、`SEC-2` OAuth state 綁瀏覽器一次性 nonce（DEC-062；兩項已結案）；main CI run 39132620519 success（Fast＋Slow；總管轉述）；⚠️ Streamlit Cloud 真實登入未實測（`B1-FU-2`） |
| #876 | `87afe5ae` | DEC-062：登記 `VN1-Q1`～`Q5` 裁示＋production SA 檢查（unknown）＋`VN1-STORE` 研究項＋建議小批次（docs-only）；main CI run 39121214945 success（2026-10-18 撰寫組 `gh run list` 實查） |
| #875 | `3192ef11` | vNext 1.0 Decision Gate 收斂（`BP-DR-01`～`21` → `VN1-Q1`～`Q5`；DR-2026-10-18-2；docs-only）；main CI run 39114405647 success（2026-10-18 撰寫組 `gh run list` 實查） |
| #874 | `5cec364e` | DEC-061：每個階段邊界強制內部 Effort Check、High → Medium／Low 主動降級提醒（`PROJECT_RULES.md` 9.2；docs-only）；main CI run 39107408166 success（2026-10-18 總管 GitHub 實查） |
| #873 | `6e71ec60` | #872 收尾同步（`UIA-01`／`02`／`07` 結案登記、HANDOFF 現況至 `c41ee3fb`；docs-only）；main CI 撰寫組未查 |
| #872 | `c41ee3fb` | vNext 0.9 第二批地基修復：`UIA-01`（部分資料不再顯示五桶全綠／運作中，燈色未改）、`UIA-02`（回 0 列不再顯示運作中）、`UIA-07`（更新失敗不再顯示尚未載入）＋治理同步；三列已移入 `docs/BACKLOG.md`「3. 已結案」；main CI run 39098902005 success（Fast＋Slow；2026-10-18 總管 GitHub 實查） |
| #871 | `d3425a91` | #870 收尾同步（`SEC-1` 結案登記、HANDOFF 現況至 `7b803b4f`、DEC-059／DEC-060 狀態補證據；docs-only）；main CI run 39086819330 success（2026-10-18 撰寫組 `gh run list` 實查） |
| #870 | `7b803b4f` | vNext 0.9 第一安全修復批：`SEC-1` 持股 Google Sheet 讀取快取依使用者身分隔離（已結案）＋DEC-060 回報格式治理同步＋`BP-ERR-01` 結案登記；main CI run 39042558728 success（2026-10-18 總管 GitHub 實查） |
| #869 | `15bc173e` | `BP-ERR-01` 第 4 輪文件修正（DEC-058，已結案）＋永久治理：Minimum Sufficient Effort、Effort 雙向提醒、靜默自主巡航（DEC-059）（docs-only）；main CI run 39019586971 success（2026-10-17 Actions API 實測） |
| #868 | `f7c60cae` | VN-00：vNext Product Blueprint＋新 UI 實機 Audit＋治理四檔同步（DEC-057；docs-only）；main CI run 39000890158 success（2026-10-17 check-runs API 實測） |
| #867 | `312c7fee` | 對話收尾同步（HANDOFF 現況至 #866、結案證據、`CV1-RC-07`）＋DEC-056 產品方向登記、BACKLOG 第 5 節 `VN-00`～`VN-36`（docs-only）；main CI run 38995150529 success（2026-10-17 實測） |
| #866 | `2647a0fd` | DEC-055：`CV1-FU-01` 結案，S1-6 合規指南與 `AI_QA_DISCLOSURE` 對齊 DEC-054（治理／規格文件、`wf_page_why.js` 線框、`AI_QA_DISCLOSURE` 字串）；新增 `CV1-FU-05`、`CV1-FU-06`；main CI run 38980399324 success（2026-10-17 實測） |
| #865 | `f91dfb56` | DEC-054：裁示 `CV1-DR-01`，方向性 Action 有條件允許、部分取代 DEC-022（治理文件）；main CI run 38939311066 success（2026-10-17 REST API 實測） |
| #864 | `66fee4e8` | Project AI Constitution v1.0 治理文件（`PROJECT_RULES.md`、`docs/DECISIONS.md`、`docs/BACKLOG.md`、本檔）；main CI run 38921405387 success |
| #863 | `f0a6c474` | BACKLOG：AUD-C21／PQ-C6-3 結案登記（docs-only） |
| #862 | `fa26914b` | 新 UI 獨立 Risk Cap 快照檔＋卡面揭露資料完整性（DR-2026-10-16-4／5；DEC-051、DEC-052） |
| #861 | `3dfad58d` | BACKLOG：AUD-C6／C7 結案登記（docs-only） |
| #860 | `ef7cf41c` | 停用 M1B−M2 腿＋Required Core 閘門（DR-2026-10-16-1／2；DEC-048、DEC-049） |
| #859 | `8b8f9e1e` | `revenue_yoy` 改單季對去年同季單季（DR-2026-10-16-3；DEC-050） |

各 PR 的 main CI run 編號見 `docs/BACKLOG.md`「3. 已結案」（#869 所含 `BP-ERR-01`、#870 所含 `SEC-1`、#872 所含 `UIA-01`／`UIA-02`／`UIA-07`、#877 所含 `SEC-2`／`SEC-3` 已列入「3. 已結案」；其餘 #864～#869 非 Backlog「3. 已結案」項，run 編號寫在上表）。

## 3. Blocker／Decision Required（只列指標，細節見 BACKLOG）

- **PQ-C4-2**：prescreen「三率三升」累計 vs 單季（`docs/BACKLOG.md` §1.1、`AUD-C4-3UP`）—— 待客戶裁示。
- **PQ-C3-1**：舊／新 UI 加碼措辭與計數說明（`docs/BACKLOG.md` §1.1、`AUD-C3-FU`）—— 待客戶裁示。
- ~~**CV1-DR-01**（高）~~：**已裁示**（2026-10-16，DEC-054；`docs/BACKLOG.md` DR-2026-10-16-6）—— 不再是 blocker。後續一致性項（只列指標）：~~`CV1-FU-01`（S1-6 合規指南未同步）~~（2026-10-16 改版結案，DEC-055／DR-2026-10-16-7；#866）、`CV1-FU-02`（再平衡射程，待裁示）、`CV1-FU-03`（待確認題）、`CV1-FU-04`（Thesis 等無正式規格）、`CV1-FU-05`（AI 轉述正式 Action／通用免責，Action Layer 設計批）、`CV1-FU-06`（`persona.py`「請給出明確的動作」，既有產品 code 衝突，本批未改）—— 見 `docs/BACKLOG.md` 第 4.1 節。
- 其餘 Constitution 遷移時未升格的項目：`docs/BACKLOG.md` 第 4 節（`CV1-DR-*`、`CV1-RC-*`）。
- **舊待辦與「等你答」**：handoff 分支 `HANDOFF.md@1510f3f0` §3（1）、§4（91）、§5（42）、§6 等你答（25 題）及不佔列註，尚未遷入、仍以該檔為權威 —— 見 `docs/BACKLOG.md` `BL-MIGRATE-1` 補註。
- 2026-10-17 收尾同步補登：`CV1-RC-07`（客戶 MSG 1 §18 推播三類警報方向、§26 最終產品原則；原只在聊天）—— Research Candidate，不構成動工授權。
- 2026-10-17 產品方向登記（客戶 MSG 14，2026-10-17T01:52Z）：新 UI 方向「投資決策 OS／Investment Inbox」→ `docs/DECISIONS.md` DEC-056；方向項目 `docs/BACKLOG.md` 第 5 節（`VN-00`～`VN-36`）。**只核准方向、不是實作授權**；本登記隨收尾同步 PR #867 一起合併（同分支 `claude/stock-close-sync`）。最後合併仍為 #866（`2647a0fd`）。
- 2026-10-17 `CV1-DR-10` 已裁示（DEC-060：完整證據留 PR、一般完成回報 ≤5 行、裁示題只留裁示所需資訊）—— 不再是 blocker。
- 2026-10-17 VN-00 Blueprint 批（DEC-057）：**待客戶裁示 `BP-DR-01`～`BP-DR-21`**（見 `docs/BACKLOG.md` 第 5.1.2 節；推薦方案見 Blueprint 第 23 節）。
- **（2026-10-18）vNext 1.0 Decision Gate 收斂**：`BP-DR-01`～`21` 等收斂為 **5 題 `VN1-Q1`～`VN1-Q5`，待客戶裁示** —— 見 `docs/vnext/VNEXT_1_0_DECISION_GATES.md`、`docs/BACKLOG.md` 5.1.2、DR-2026-10-18-2。BP-DR 各列狀態不變（延後 2.0 等為建議）。
- ~~⚠️ **`SEC-1`（高，隱私）**：持股讀取快取不分使用者 —— 見 `docs/BACKLOG.md` 第 5.1.1 節；修法單一、不需裁示，但須客戶指派批次（本批禁止施工）。另 `SEC-2`（`BP-DR-18`）、P0 bug `UIA-01`／`UIA-02`／`UIA-07`／`UIA-14` 同節。~~（2026-10-17 更新）⚠️ **`SEC-1`**：客戶已授權 vNext 0.9 第一安全修復批，**本版 PR 修復**，合併且 main CI 綠後結案 —— 見 `docs/BACKLOG.md` 第 5.1.1 節。`SEC-2`（`BP-DR-18`）、P0 bug `UIA-01`／`UIA-02`／`UIA-07`／`UIA-14` 仍 open（另批）。修復批安全稽核殘留：`SEC-3`（SA 模式匿名讀分享 Sheet，待 `BP-DR-06`）、`SEC-1-FU`（撤銷授權後自身快取 TTL 內仍命中、`clear_read_cache` 清全體；已知限制）—— 見同節。（2026-10-18 更新：`SEC-1` **已結案** —— #870、`7b803b4f`、main CI run 39042558728，移入 `docs/BACKLOG.md`「3. 已結案」，不再是 blocker。仍 open 的指標：`SEC-2`（待 `BP-DR-18`）、`SEC-3`（待 `BP-DR-06`）、`SEC-1-FU`（已知限制）、P0 bug `UIA-01`／`UIA-02`／`UIA-07`／`UIA-14`（須客戶指派批次）、`BP-DR-01`～`BP-DR-21` 待裁示。）
- ~~⚠️ **`BP-ERR-01`**：Blueprint §8.9 Desktop 線框各桶分母錯誤、§29.3 自查宣稱不成立；依 DEC-010 回修上限未修，待客戶決定是否允許第 4 輪修正 —— 見 `docs/BACKLOG.md` 第 5.1.1 節（另 `BP-ERR-02` 已知限制）。施工時以 `shared/macro_buckets.py::BUCKET_DANGER_SPECS` 為準。~~（2026-10-17 更新）**`BP-ERR-01`**：客戶 2026-10-17 授權第 4 輪最小必要文件修正（DEC-058／DR-2026-10-17-3），**本批處理**（本版所隨 PR）；~~不再是 blocker。~~ 本 PR 修正，合併後生效（2026-10-17 更正，V4 SF-1）。`BP-ERR-02` 第 2、4 項仍 open —— 見 `docs/BACKLOG.md` 第 5.1.1 節。施工時仍以 `shared/macro_buckets.py::BUCKET_DANGER_SPECS` 為準。（2026-10-17 更新：已結案 —— #869、`15bc173e`、main CI run 39019586971，移入 `docs/BACKLOG.md`「3. 已結案」）
- ~~（2026-10-18 新增）**vNext 0.9 第二批地基修復進行中**：`UIA-01`／`UIA-02`／`UIA-07` → `in-progress`（本批 PR，未合併）；`UIA-14` 仍 open（不在本批）。本批後續：`UIA-FU-1`（失敗被說成未載入，另批）、`UIA-FU-2`（待 `BP-DR-16`，新增徽章屬視覺規格）、`UIA-FU-3`（取數監控殘留；「哪些來源回空＝失敗」屬資料語意，待裁示）、`UIA-FU-4`（待 `BP-DR-19`）—— 見 `docs/BACKLOG.md` 第 5.1.1 節。`UIA-01` (b) 燈色語意仍待 `BP-DR-19`，本批未改燈色。~~（2026-10-18 更新：#872 已合併，`UIA-01`／`02`／`07` 已結案；有意識的變更，不是漏刪）**仍 open／待裁示的指標**：`SEC-2`（待 `BP-DR-18`）、`SEC-3`（待 `BP-DR-06`）、`SEC-1-FU`（已知限制）、`UIA-14` 及其他 UIA 項（`UIA-P1P2`）、`UIA-FU-1`（另批）、`UIA-FU-2`（待 `BP-DR-16`）、`UIA-FU-3`（資料語意部分待裁示）、`UIA-FU-4`（待 `BP-DR-19`）、`BP-DR-01`～`BP-DR-21` —— 見 `docs/BACKLOG.md` 第 5.1.1～5.1.3 節。
- ~~（2026-10-18）**`1.0-B1` 進行中**（`SEC-2`／`SEC-3` → `in-progress`，本批 PR 未合併）。~~ （2026-10-18 更新）**`1.0-B1` 完成**（#877、`a9ba83c1`、run 39132620519；`SEC-2`／`SEC-3` 已結案）。後續（只列指標，見 `docs/BACKLOG.md` 5.1.1）：`B1-FU-1`（未登入時舊 UI 誤導文案；舊 UI 凍結 DEC-019）、`B1-FU-2`（`SEC-2` Streamlit Cloud 實測：需客戶登入一次、查 log reason codes；屬 `1.0-B2`）、`B1-FU-3`（cookie 綁定殘留風險；建議客戶自 Streamlit secrets 移除 `[gcp_service_account]`）；`SEC-1-FU` 仍 open。
- ~~（2026-10-19）**`1.0-B2` 進行中**~~（2026-10-19 更新，有意識的變更，不是漏刪）**`1.0-B2` 程式已合併**（#879、`cef52c2e`、main CI run 39203796408 success（Fast＋Slow；總管轉述））；**待客戶正式網站驗收（`B2-FU-1`）**，驗不過退回 A（secrets `oauth_silent_reauth=false` 可先關閉）；`B2-FU-1`～`5` 仍 open。原文：（2026-10-19）**`1.0-B2` 進行中**（`VN1-Q2`；本批 PR 待開／未合併；第 3 輪依 DR-2026-10-19-1；⛔ 不得自行進入第四輪，再需修改同一批檔案須停下請客戶裁示）。後續（只列指標，見 `docs/BACKLOG.md` 5.1.1）：`B2-FU-1`（Streamlit Cloud＋真瀏覽器實測：客戶動作，非裁示；與 `B1-FU-2` 相關）、`B2-FU-2`（📁 組合管理／就地綁定換第二本 Sheet 不生效；既有問題、舊 UI 凍結 DEC-019）、`B2-FU-3`（`?sheet=` 網址信任模型：登入前未消毒寫入 session；既有問題）、`B2-FU-4`（安全閥下 MAC 不符分支 `_ok` 閘門無測試）、`B2-FU-5`（NIT 合集）。
- （2026-10-20）**`VN1-STORE` Production Gate 已裁示 DEC-066**（DR-2026-10-20-3）：首次人工寫入有條件核准；~~**下一 Gate＝客戶手動建立 Environment `production-risk-cap`**（DEC-066 C Step 1）~~（2026-10-21：Step 1 客戶已完成、Step 2 workflow wiring ~~本 PR~~ PR #894（合併後完成）；~~**下一 Gate＝客戶提供 WIF provider 現行完整 describe 原文**（Step 3）~~；有意識的變更，不是漏刪）〔2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正）：Step 3 已於 2026-10-21 完成（客戶提供 describe 並收緊 condition、反向驗證 run 39589906182）；Step 4 於 2026-10-22 Fail-Stop、旗標已回 `False`；現行下一步見第 0 節〕；Daily Schedule NOT APPROVED —— 見 `docs/BACKLOG.md` 1.1 `VN1-STORE-PROD`、5.1.4 `VN1-PG-*`。
- 供客戶知悉：`AUD-C28`（「必要與選用訊號皆已評估」與薩姆從未評估並存）。

## 4. 下一安全接手點

1. ~~DEC-054 治理 PR：evidence audit → PR → CI → merge → main verification（客戶 2026-10-16T16:26Z 指示）。~~（#865 已合併）~~`CV1-FU-01` 批（DEC-055）：evidence audit → PR → CI → merge → main verification（客戶 2026-10-16T22:15Z 指示）。~~（#866 已合併，2026-10-17 更新）~~**目前無進行中工作**；新對話先依第 5 節重查 GitHub，再**等待客戶指示下一批**。~~（2026-10-17 更新）~~**VN-00 Blueprint 批**：#868 → CI → merge → main verification；合併後**停在安全點**（本版隨 #868 合併；讀到本檔時若 #868 已合併，即處於此安全點）。⛔ 客戶原文「不要開始 vNext 1.0 implementation。」「完成後停止，不開始施工。」（DEC-057）~~（#868 已合併，2026-10-17 更新）**`BP-ERR-01` 第 4 輪文件修正批**（DEC-058）：PR → CI → merge → main verification → 收尾同步補登 BACKLOG（PR 號／merge sha／main CI，`BP-ERR-01` 移入「3. 已結案」）；之後**停在安全點**（讀到本檔時若本版 PR 已合併，即處於此安全點）。⛔ 客戶原文「不開始 vNext 1.0 implementation。」（DEC-058）、「不要開始 vNext 1.0 implementation。」（DEC-057）
2. ~~**停在安全點**（2026-10-17 收尾；客戶原文「不開始下一個 Batch」）。~~ ~~下一批須客戶指派。Blueprint 建議第一批（**只是建議**，DEC-015）：`BP-B0a`（`SEC-1` 安全修復）、`BP-B0b`（`UIA-01` (a)／`UIA-02`／`UIA-14` 假綠燈類 bug）—— 見 Blueprint 第 26 節。⛔ 客戶原文「不要自行開始 CV1-DR-02 或產品功能 Batch。」（2026-10-16T22:15Z 重申：不開始 CV1-DR-02、不開始產品 Action Layer）；⛔ **DEC-054、DEC-056、DEC-057 都不是實作授權**（DEC-015、DEC-002、DEC-009）。~~（2026-10-17 更新）本版 PR（`SEC-1` 安全修復＋治理同步）合併並完成 main verification 後**停在安全點**；客戶原文「完成後依 Silent Autonomous Cruise 規則精簡回報，不開始下一個 Batch。」下一批（例：`BP-B0b` 假綠燈）須客戶指派。（2026-10-18 更新：#870 已合併、main CI run 39042558728 success，**現處於此安全點**。）
~~3. （2026-10-18 新增）**下一安全接手點**：vNext 0.9 其餘項目（`UIA-01`／`UIA-02`／`UIA-07`／`UIA-14` 等 P0 bug、`SEC-2` 待 `BP-DR-18`、`SEC-3` 待 `BP-DR-06`）**須客戶指派**；⛔ 不自行開始（DEC-057「不要開始 vNext 1.0 implementation。」）。~~（2026-10-18 更新：客戶已指派第二批地基修復，`UIA-01`／`02`／`07` 本批施工；有意識的變更，不是漏刪）
3a. ~~（2026-10-18）**本批**：開立本批 PR → CI → merge → main verification → **收尾同步**（`UIA-01`／`02`／`07` 移入 `docs/BACKLOG.md`「3. 已結案」並附 PR 號＋merge sha＋main CI run；本檔現況改至新 main）→ **停在安全點**。其餘 vNext 0.9 項目（`UIA-14`、`UIA-FU-1`～`4`、`SEC-2` 待 `BP-DR-18`、`SEC-3` 待 `BP-DR-06`）**須客戶指派**；⛔ 不開始 vNext 1.0（DEC-057「不要開始 vNext 1.0 implementation。」）。~~（2026-10-18 更新：#872 已合併、main CI run 39098902005 success；有意識的變更，不是漏刪）
3b. ~~（2026-10-18）**現處於安全點**：本版收尾同步 PR 合併後即停。下一批（例：`UIA-14`、`UIA-FU-1`）**須客戶指派**；需裁示者（`UIA-FU-2`／`UIA-FU-4`／`SEC-2`／`SEC-3`、`BP-DR-*`）待客戶裁示；⛔ 不開始 vNext 1.0（DEC-057「不要開始 vNext 1.0 implementation。」）。~~（2026-10-18 更新：客戶已指派 vNext 1.0 Decision Gate 收斂批，現況見 3c；有意識的變更，不是漏刪）
3c. （2026-10-18）**現處於安全點，等待客戶裁示 `VN1-Q1`～`VN1-Q5`**（`docs/vnext/VNEXT_1_0_DECISION_GATES.md`）。裁示後施工仍須客戶指派批次；`VN1-Q1` 未裁示前不得寫任何 1.0 UI code（DEC-003）；⛔ 不開始 vNext 1.0（DEC-057）。
3d. （2026-10-18）裁示已登記（DEC-062）；**下一安全接手點＝`1.0-B1`**（安全地基 SEC-2／SEC-3；先依最新 repo／依賴／風險確認最小安全批次），開工前依 `PROJECT_RULES.md` 9.2 Effort Check，需 High 則先停下提醒客戶切換。建議批次見 `docs/vnext/VNEXT_1_0_DECISION_GATES.md` 第 6 節（建議，不是授權）。3c 由本項接續。（2026-10-18：3d 由 3e 接續 —— `1.0-B1` 已開工）
3e. ~~（2026-10-18）**本批 `1.0-B1`**：開立 PR → CI → merge → main verification → **收尾同步**（`SEC-2`／`SEC-3` 移入 `docs/BACKLOG.md`「3. 已結案」並附 PR 號＋merge sha＋main CI run；本檔現況改至新 main）→ 下一批 **`1.0-B2`**（登入持續性 PoC，含 `B1-FU-2` 實測），開工前依 `PROJECT_RULES.md` 9.2 Effort Check（預期 High → 先提醒客戶切換）。~~（#877 已合併，收尾同步即本版）
3f. ~~（2026-10-18）**現處於安全點，無進行中工作**。下一安全接手點＝`1.0-B2` 登入持續性 PoC（只存一次性驗證碼、不存 Google 憑證）＋Streamlit Cloud 實測（`B1-FU-2`）［High］，**未開始**；開工前依 `PROJECT_RULES.md` 9.2 Effort Check，需 High 先停下提醒客戶。⚠️ 未驗證：Streamlit Cloud 真實登入未實測（`B1-FU-2`，屬 `1.0-B2`）；production SA 是否存在仍 unknown；production `[google_oauth]` 是否設定 unknown。已請客戶做一次 production Google 登入；若被拒，救援閥門為 Streamlit secrets `oauth_csrf_enforce = false`；建議自 Streamlit secrets 移除 `[gcp_service_account]`。~~（2026-10-19 更新：`1.0-B2` 已開工，見 3g；有意識的變更，不是漏刪）
3g. ~~（2026-10-19）**本批 `1.0-B2`**：開立 PR → CI → merge → main verification → **收尾同步**（`VN1-Q2`／DEC-062 狀態、gates 第 6 節補 PR 號＋merge sha＋main CI run；本檔現況改至新 main）。⛔ 第 3 輪後不得自行進入第四輪；若仍需修改同一批檔案，先停下請客戶裁示（DR-2026-10-19-1）。合併後待客戶於 Streamlit Cloud 以真瀏覽器實測（`B2-FU-1`，依 `docs/OAUTH_SETUP.md` 驗收清單；結果決定 `VN1-Q2`「不可可靠實作則退回 A」）。下一批建議 `1.0-B3`（`VN1-STORE` 研究，Medium），開工前依 `PROJECT_RULES.md` 9.2 Effort Check。~~（#879 已合併、收尾同步即本版；2026-10-19 更新，有意識的變更，不是漏刪）
3h. ~~（2026-10-19）**現處於安全點，無進行中程式工作**。下一步：客戶於正式網站驗收 `B1-FU-2`／`B2-FU-1`（驗不過依裁示退回 A）；下一建議批 `1.0-B3` `VN1-STORE` 研究［Medium］**未開始**，開工前須 Effort Check（建議，不是授權）。~~（2026-10-19 更新：`1.0-B3` 研究已完成，見 3i；有意識的變更，不是漏刪）
3i. ~~（2026-10-19）**`1.0-B3` 研究完成，現處於安全點，等待客戶裁示 `VN1-STORE` 保存位置**（DEC-009；推薦與裁示題見 `docs/vnext/VN1_STORE_RESEARCH.md` 第 5、6 節）。裁示前今天頁維持「從今天開始記錄」、不得製造不存在的歷史；裁示後實作仍須客戶指派批次並先做無頭寫入 PoC。並行待辦：客戶於正式網站驗收 `B1-FU-2`／`B2-FU-1`。下一建議批 `1.0-B4` 線框送審（建議，不是授權；開工前 Effort Check）。~~（2026-10-19 更新：客戶已裁示 DEC-063，最小 PoC 已做，見 3j；有意識的變更，不是漏刪）
3j. （2026-10-19）**`VN1-STORE` 最小 PoC 完成、待開 PR**（DEC-063；DR-2026-10-19-2）：下一步 PR → CI → merge → 合併後手動觸發 PoC workflow 驗證 Actions 環境 → 送客戶「建立系統歷史 Sheet／寫入帳號／唯讀帳號」精簡步驟。⛔ production 排程寫入未核准；涉及新憑證或權限依 DEC-009 停下；今天頁維持「從今天開始記錄」、不得製造不存在的歷史比較。未決設計項見 `docs/vnext/VN1_STORE_RESEARCH.md` 8.4。並行待辦：客戶於正式網站驗收 `B1-FU-2`／`B2-FU-1`。
3k. （2026-10-19）#882 已合併（`a45c7405`、run 39234825821），3j 由本項接續。**無進行中程式工作**；下一步全為客戶動作：手動觸發 `risk_cap_history_poc` workflow 並回報、建立系統歷史 Sheet（`risk_cap_daily`）、兩個新帳號（writer 編輯者／reader 檢視者，皆只對該 Sheet）、~~GitHub secrets `RISK_CAP_HISTORY_WRITER_SA_JSON`＋`RISK_CAP_HISTORY_SHEET_ID`（reader 金鑰留待 Streamlit secrets）~~（2026-10-19 由 3l／DEC-064 取代，有意識的變更，不是漏刪：`RISK_CAP_HISTORY_WRITER_SA_JSON` 退役不建立，只新增 `RISK_CAP_HISTORY_SHEET_ID`；reader key 只放 Streamlit secrets）；之後我們驗證 reader 讀不到持股 Sheet、再送 production 寫入核准題（⛔ 未核准，DEC-063）。並行：`B1-FU-2`／`B2-FU-1` 正式網站登入驗收。下一建議批 `1.0-B4` 依 Q1-B 線框送審**未開始**，開工前須 Effort Check（建議，不是授權）。
3l. （2026-10-19）#883 已合併（`72a970a6`），3k 由本項接續；PoC Actions dry-run 客戶回報 run 39249934107 success。憑證裁示 DEC-064（G1／G2 核准、G3 只調查）。**新對話**：先重讀 `PROJECT_RULES.md`／`docs/BACKLOG.md`／`docs/DECISIONS.md`／本檔並依第 5 節重查 GitHub；⛔ 不開始 production 寫入。**第一個安全工作＝等待客戶依 `docs/vnext/VN1_STORE_CREDENTIAL_SPEC.md` 完成手動設定**，之後執行規格第 5 節反向權限驗證（測試寫入前先送客戶確認範圍）。G3 調查（是否為 fund-nav、使用處、跨專案／過權風險；遷移另案）待客戶回報持股 Sheet 共用清單中的 SA email／專案 ID。並行：`B1-FU-2`／`B2-FU-1`。
3m. （2026-10-19）#884 已合併（`a6eaf72c`、PR Check run 39265077027 success），3l 由本項接續；客戶回報 G1／G2 手動設定**已完成**（客戶回報，非 repo 查證），G3 唯讀調查**已完成**。**無進行中程式工作**。下一步：(1) 客戶回覆 `VN1-STORE` 待確認項 (a)～(f)（見 `docs/BACKLOG.md` `VN1-STORE`）；(2) 之後執行規格第 5 節反向權限驗證（P1／P2／R1～R5 未執行；測試寫入前先送客戶確認範圍）；(3) 程式接線另批 —— 候選「`VN1-STORE` WIF auth-only wiring」**未指派／未核准**（建議，不是授權；開工前依 `PROJECT_RULES.md` 9.2 Effort Check）；reader 端 UI 顯示須先過線框 gate；(4) G3 遷移另案、待客戶決定（`VN1-G3-FU-1`）。⛔ production 寫入未核准。並行：`B1-FU-2`／`B2-FU-1`。
3n. （2026-10-20）#886 已合併（`2c693a20`），3m 由本項接續；WIF auth-only run 39336051675 PASS；客戶確認 (a)～(f) PASS。**無進行中工作**。待客戶 Decision Gate：是否指派下一 `VN1-STORE` 批（Sheet 接線＋規格第 5 節 P1／R* 權限測試；需分享 writer 給 Sheet、新增 `RISK_CAP_HISTORY_SHEET_ID`）—— 未指派，不構成授權。正式寫入前另需 hash-pin pip、GitHub environment＋required reviewers＋WIF environment claim、WIF `event_name` condition（已記錄、未做）；Node 20 deprecation 警告屬日後 pin bump、不阻擋。⛔ production 寫入未核准。並行：`B1-FU-2`／`B2-FU-1`。
3o. （2026-10-20）#888 已合併（`c01b74b9`），3n 由本項接續；規格第 5 節 P1／P2／R1～R5 全部 PASS、憑證／權限邊界 Gate 正式關閉（DEC-065 測試例外已清理）。**無進行中工作**。下一 Decision Gate（未指派、不構成授權）：是否開始 production writer／reader 接線批與 production 寫入核准。⛔ production 寫入未核准。
3p. （2026-10-20）**`VN1-STORE` Production Wiring 批**（DR-2026-10-20-2），3o 由本項接續：分支 `claude/jolly-mccarthy-sonbl8`（`67701562`、`ef905cf0`＋文件同步）→ 總管開 PR → CI → merge → main verification → 收尾同步。合併後**停在安全點**：production 每日寫入**未核准**；下一 Decision Gate＝是否處理 `VN1-STORE-PROD` 前置清單（hash-pin、Environment＋reviewers＋WIF 條件、首次實跑計畫、audience、artifact 重跑、UI 線框、schedule 核准）—— **未指派、不構成授權**。⛔ 不得翻 `PRODUCTION_WRITE_APPROVED`（DEC-009）。
3q. （2026-10-20）#890 已合併（`56904662`、run 39389812753），3p 由本項接續。**`VN1-STORE` Pre-Hardening 批**（分支 `claude/jolly-mccarthy-sonbl8`）→ 總管開 PR → CI → merge → main verification → 收尾同步。合併後**停在安全點**：下一步全是客戶人工 Gate（建立 environment → 合併 `environment:` 行 → 更新 WIF 條件 → 反向測試；reader smoke 開旗標看一次 log），順序見規格 8.6；production 每日寫入與每日排程**未核准、未送題**（規格 8.9）。
3r. （2026-10-20）#891 已合併（`49009687`、run 39411171816），3q 由本項接續。**空白分頁讀取修正批**（分支 `claude/jolly-mccarthy-sonbl8`）→ 總管開 PR → CI → merge → 請客戶再開一次 smoke 旗標回報 log（預期 `read_status=EMPTY header_state=ABSENT data_rows=0 compare_status=START_RECORDING`；看完關旗標）。其餘同 3q：客戶人工 Gate、production 寫入與排程**未核准、未送題**。
3s. （2026-10-20）#892 已合併（`35f67c0c`、main push run 39428438762），3r 由本項接續；reader 空表 smoke **PASS**、smoke 旗標已刪（3r 所述「請客戶再開一次 smoke」已完成）。客戶 Production Gate 裁示 **DEC-066**。本 docs 批 → 總管開 PR → CI → merge。合併後**停在安全點**：下一步＝**客戶手動建立 Environment `production-risk-cap`**（DEC-066 C Step 1，設定見規格 8.11）並回報；之後依序 workflow `environment:` 批（`VN1-PG-WIRE`）→ 客戶提供 WIF describe 原文後強化 condition（`VN1-PG-WIF`）→ 首次人工寫入（`VN1-PG-FIRST`，Runbook 規格 8.11）。⛔ 不得跳步、⛔ 不得先引用不存在的 Environment、⛔ 不得新增 `schedule:`。
3t. （2026-10-21）#893 已合併（`8995729d`），3s 由本項接續；客戶已建立 Environment `production-risk-cap`（DEC-066 C Step 1 完成，設定見第 1 節）。**本批＝Environment wiring**（DEC-066 C Step 2；分支 `claude/jolly-mccarthy-sonbl8`）→ ~~總管開 PR~~ PR #894（2026-10-21 更新，有意識的變更，不是漏刪） → CI → merge。合併後**停在安全點**：下一步＝**客戶提供 GCP WIF provider 現行完整 describe 原文**（Step 3；`VN1-PG-WIF`）→ 比對原始 condition 後才改（加 `environment`、`event_name`）→ 實測無 environment 的 job 被 STS 拒 → 首次人工寫入（Step 4，`VN1-PG-FIRST`）。⛔ WIF hardening、first production write、Daily Schedule 皆**未完成**；⛔ 不得翻 `PRODUCTION_WRITE_APPROVED`、⛔ 不得新增 `schedule:`。
3u. （2026-10-21）#894 已合併（`17e8ee44`），3t 由本項接續；客戶已完成 WIF hardening＋反向驗證（DEC-066 C Step 3 ✅；run 39589906182（`mode=wif-auth-only`、main、event `workflow_dispatch`、head `17e8ee44`、conclusion failure、2026-10-21 11:09Z；撰寫組 GitHub API 實查））。本 docs 批 → 總管開 PR → CI → merge。合併後**停在安全點**：下一步＝Step 4 首次人工 production write 準備（**尚未開始**；開旗標 PR、當天 dry-run VALID 等，依規格 8.11.4 Runbook）。⛔ `PRODUCTION_WRITE_APPROVED` 仍 `False`；⛔ Daily Schedule 未核准。
3v. （2026-10-21）#895 已合併（`6c2fd324`），3u 由本項接續；客戶核准 DEC-066 Step 4 子步驟 1。**本批＝開旗標 PR**（分支 `claude/jolly-mccarthy-sonbl8`；`PRODUCTION_WRITE_APPROVED` → `True`＋政策測試同步＋文件同步）→ 總管開 PR → CI → merge。合併後：**當天** dry-run `VALID` 才觸發 production-write（規格 8.11.4）。⛔ production-write **尚未執行**；⛔ 首次寫入嘗試後不論結果，**下一個 PR 必須立即改回 `False`**；改回前不得有第二次寫入嘗試；⛔ 不得新增 `schedule:`。
3w. （2026-10-22）#896 已合併（`3be26f9b`），3v 由本項接續。Step 4 同日 dry-run（run 39755679219，main `e7e580c`，17:28 台北）判 **Fail-Stop**（VIX 盤前暫定日線無法與收盤區分；veto 判定未留痕；證據見 DECISIONS DEC-066 狀態補註三）；客戶裁示 B。**本批＝關窗 PR**（分支 `claude/jolly-mccarthy-sonbl8`；旗標 → `False`＋政策測試改回＋文件同步）→ 總管開 PR → CI → merge。⛔ production-write **從未執行**；⛔ Daily Schedule NOT APPROVED；⛔ 不得新增 `schedule:`。合併後**停在安全點**：下一完整工作階段先處理 VIX／Point-in-Time 資料時點問題（`VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY`），開始前依 Minimum Sufficient Effort 規則重新判斷 Effort；修正驗證後才走新的旗標 Gate。
3x. （2026-10-22）#897 已合併（`c2824c8f`），3w 由本項接續；`PRODUCTION_WRITE_APPROVED`＝`False`、System Risk Cap Sheet **無正式列**、Daily Schedule NOT APPROVED。Handoff Save Check 盤點已補 `VN1-PG-L-TEST-NITS`、`VN1-PG-L-TWII-DROPNA-LOG`、5.1.5 Decision Gate 候選（C）。**新對話接手點**：先做 `VN1-PG-VIX-ASOF`→`VN1-PG-VETO-TRACE`→`VN1-PG-PIT-CONSISTENCY` 的研究與方案（只研究，不實作、不開旗標），開始前依 Minimum Sufficient Effort 判斷 Effort。另：pandas 3.1.0 使 `tests/test_batch_z2_nonfinite.py` 4 案例失敗（測試依賴舊版 object mean 行為，被測程式無誤），客戶裁示方案 A，以 #899（`f50d4ee0`）只改測試修正；⛔ 未改 production code／requirements，未鎖 pandas。
4. BACKLOG 各列的 next action **不構成動工授權**；有客戶指派或實際 bug 觸發才動（`CLAUDE.md` §-1）。

## 5. 新對話 takeover

1. `git fetch origin`；`git log -1 --format='%H %P' origin/main` 與本檔第 1 節比對；不一致 → 以 GitHub 為準，先更新本檔。
2. 查 open PR 與 main 最新非 cron commit 的 check-run `conclusion`。
3. ~~依序讀：`CLAUDE.md` → `PROJECT_RULES.md` → 本檔 → `docs/BACKLOG.md` → `docs/DECISIONS.md`；~~ 啟動程序與讀檔清單以 `PROJECT_RULES.md` 第 15 節為準（含 `docs/PROJECT_STATE.md`；2026-10-22 更新，有意識的變更，不是漏刪，決策者 客戶；DEC-068）；做新 UI／產品方向相關工作時另讀 `docs/vnext/VNEXT_PRODUCT_BLUEPRINT.md`（DEC-056 第 4 點、DEC-057）；舊脈絡查 handoff 分支 `HANDOFF.md`（只讀）。
4. 確認 working tree 乾淨；⛔ 不還原舊 UI 壓測 `stash@{0}`（DEC-019）。
5. 不要求客戶重講已落盤資訊（`PROJECT_RULES.md` 第 11 節）。
6. 推理強度（Minimum Sufficient Effort、雙向提醒）與靜默自主巡航為永久規則：見 `PROJECT_RULES.md` 第 9 節、第 3 節（DEC-059；回報格式 DEC-060）；本檔不複製規則。
7. 每個階段邊界（含「merge＋main verification → 收尾同步」）強制內部 Effort Check、雙向提醒：見 `PROJECT_RULES.md` 9.2（DEC-061）；本檔不複製規則。

## 6. 本檔沒查證的部分

- ~~open PR＝0、CI conclusion 為 2026-10-17 量測當下快照；本收尾同步 PR 開立後 open PR 至少為 1。~~~~（2026-10-17 更新）main CI（run 38995150529）為 VN-00 批撰寫組量測當下快照；#868 開立後、合併前 open PR 至少為 1。~~~~（2026-10-17 更新）main CI（run 39000890158）為 `BP-ERR-01` 文件修正組量測當下快照；本版 PR 開立後、合併前 open PR 至少為 1。~~~~（2026-10-18 更新）main＝`7b803b4f`、main CI run 39042558728 success、open PR＝0 為總管 GitHub 實查之 2026-10-18 快照（收尾撰寫組未重查）；本版 PR 開立後、合併前 open PR 至少為 1。~~~~（2026-10-18 第二批更新）main＝`d3425a91`、main CI run 39086819330 success、open PR＝0 為本版撰寫組 2026-10-18T04:09Z 實查快照（單組）；本批 PR 開立後、合併前 open PR 至少為 1。~~（2026-10-18 收尾更新）main＝`c41ee3fb`、main CI run 39098902005 success 為總管 GitHub 實查（撰寫組未重查）；本版 PR 開立後、合併前 open PR 至少為 1。
- ~~`BP-ERR-01` 第 4 輪修正（各桶分母讀碼、其他寫死分母處的核對）為文件修正組單組結論，未再派複驗，未經第二組驗證。~~（2026-10-17 更新）`BP-ERR-01` 第 4 輪修正經 V4 獨立複驗（2026-10-17，PASS-WITH-FIXES，0 MUST-FIX），驗證組數 2；「其他寫死分母處已核對」仍非窮舉宣稱。
- VN-00 批：`SEC-*`／`UIA-*` 的重現**未在真實部署**（Streamlit Cloud＋真 Google 登入）實測；`UIA-14` 根因未查；Blueprint 的 BP-DR 推薦方案為總管推薦、未經客戶確認。
- ~~「cron commit 只動 `data_cache/**`」只對 `f0a6c474..82e19dbd` 實測（`git diff --name-only`），不宣稱未來 cron 亦然。~~（2026-10-16 更新：該量測屬上一版快照；本版未重測 cron 改動範圍）
- `CV1-FU-*` 的衝突掃描為單組 `git grep`，「其他地方無衝突」未經第二組驗證（`CV1-FU-01` 批的全 repo 掃描同為單組）。
- ~~#865 的 main CI run 38939311066 success 為總管轉述，撰寫組未重查。~~（2026-10-17：收尾同步撰寫組以 REST API 重查，head `f91dfb56`、conclusion `success`）
- 「客戶訊息中未入檔的長效指示只有 `CV1-RC-07` 兩段」為收尾同步撰寫組單組掃描（本 session 客戶訊息逐則與四檔比對；MSG 4、8 為 AI 摘要，不作來源），未經第二組驗證。
- `SEC-1` 修復批（#870 已合併）：重現與 regression tests 以 mock／單元測試進行，**未在真實部署**（Streamlit Cloud＋真 Google 登入、多使用者）實測。
- ~~第二批地基修復（本批，未合併）：修復驗證（實作組＋獨立語意稽核 PASS-WITH-FIXES 0 MUST＋Desktop／Mobile QA）為總管轉述，撰寫組未重查；`UIA-FU-1`～`4` 為單組發現、未經第二組驗；重現與測試以單元測試進行，**未在真實部署**（Streamlit Cloud）實測。~~（2026-10-18 更新：#872 已合併）第二批地基修復（#872）：修復驗證（實作組＋獨立語意稽核 PASS-WITH-FIXES 0 MUST＋Desktop／Mobile QA 兩輪 PASS）、merge sha 與 main CI run 39098902005 皆為總管轉述，撰寫組未重查；`UIA-FU-1`～`4` 為單組發現、未經第二組驗；`UIA-02`／`UIA-07` 等**未在 Streamlit Cloud＋真實資料**實測。
- vNext 1.0 Decision Gate 收斂（本版）：兩組分析分群一致為總管轉述，撰寫組未重查；VN1-Q2 B 案可行性、Streamlit cookie 限制、`AUD-C12` 保存方式、production 是否設定系統帳號、DEC-037／049／051／044 是否適用彙總燈皆**未驗證**；未在 Streamlit Cloud 實測。#874 merge sha 與 main CI run 39107408166 為總管轉述，撰寫組未重查。
- `1.0-B1`（本批，未合併）：修法內容、commits、驗證結果（實作組＋SA1 PASS-WITH-FIXES → 修正 → 複驗 PASS；SA2 PASS-WITH-FIXES 0 MUST；fast lane 28568 passed／0 failed）皆為總管轉述，撰寫組未重查 code 與測試。**未驗證**：Streamlit Cloud cookie 轉送／單一程序／重啟（若不成立，登入會被拒 → `oauth_csrf_enforce` 閥門）；production 是否設定 `[google_oauth]`（未設則 web 持股只顯示登入狀態，符合 Q3＝A）；production SA 是否存在仍 unknown。`B1-FU-1`～`3` 為總管轉述、1 組。
- `1.0-B2`（本批，未合併）：修法內容、四個 commits 的說明、三輪稽核結論、客戶第 3 輪核准與「不得進入第四輪」原文、`B2-FU-1`～`5` 皆為總管轉述（`B2-FU-*` 依 2026-10-19 獨立稽核），撰寫組未重查 code 與測試。**未驗證**：Streamlit Cloud iframe 最上層轉跳、`replaceState` 後上一頁、Google `prompt=none` 實際回應（含無 `refresh_token`、多帳號）、約 1 小時逾時灰卡（`B2-FU-1`）。
- `VN1-STORE` 憑證規格（本版）：gcloud 指令未在真實專案實跑；repo／owner 數字 ID（`1241930464`／`285537060`）為撰寫組 GitHub MCP 單次查得；PoC run 39249934107 結果為客戶回報、撰寫組未重查；`GCP_SERVICE_ACCOUNT_JSON` 是否為 fund-nav **未查證**。
- `VN1-STORE` 憑證規格（上一則）的 2026-10-19 更新（有意識的變更，不是漏刪）：PoC run 39249934107 的 **conclusion**＝success 與 #884 main CI run 39265077027 success 已由本版撰寫組 GitHub API 實查；log 內 VALID／30 等內容仍未重查；repo／owner 數字 ID 為本版總管 GitHub API 再查（撰寫組另見 owner id `285537060` 出現在 run 39265077027 的 actor 欄）。
- 本版（客戶 GCP 手動設定回報同步）：GCP 設定內容（專案、WIF pool／provider、mapping／condition、兩支 SA、Sheet 分享、Streamlit secrets）**全部為客戶回報**，撰寫組無 GCP 存取、未查證；「設定與 DEC-064／規格一致」與待確認項 (a)～(f) 為總管單組判讀，未經第二組驗證；程式接線未實作為撰寫組 repo 實查（main `a6a2819c`，單組 `grep`）；G3 調查為單組唯讀調查（使用處以 `grep` 實查，非窮舉宣稱），`GCP_SERVICE_ACCOUNT_JSON` 內容＝fund-nav SA 為**推論、未證實**（GitHub secrets 不可讀）。
- 本版（2026-10-20 權限測試同步）：P1～R5 結果為總管自 Actions log 查證、撰寫組未重查 log；清理動作（secret／key／分支刪除）與 Viewer ACL 為客戶回報；DEC-065 內容為總管轉交、非逐字。
- 本版（2026-10-20 Production Wiring 同步）：兩組 QA 對 `67701562` 0 MUST-FIX 與 DR-2026-10-20-2 指派內容為總管轉述、非客戶原文；reader／writer 行為只以單元測試＋假物件驗證，Google API、gspread＋external_account 憑證、Streamlit secrets **均未實際連線**；Streamlit secrets 內容為客戶回報；本機 Python 3.13、CI 3.11（未在 3.11 本機重跑）；前置清單為總管彙整、非窮舉宣稱。
- 本版（2026-10-20 Pre-Hardening）：寫前檢查／寫後驗證、reader smoke、hash 鎖定安裝**都沒有在真實環境跑過**（單元測試＋假物件＋本機乾淨 venv）；Environment／WIF 條件是設計提案（第二組覆核意見經總管轉述、非逐字）；「CEL error ⇒ GCP 拒絕」官方文件未取得、待實測；Pre-Hardening 指派內容為總管轉述、非客戶原文。
- 本版（2026-10-20 DEC-066／#892 同步）：DEC-066 內容為客戶提示語經總管轉交之要點整理、**非逐字**；Production Gate 盤點（四組唯讀稽核）、#892 CI 結論、reader smoke 結果、smoke 旗標刪除、open PR 0 皆為總管轉述／客戶回報，撰寫組只以 `git log` 核對 main 與 bot commit 範圍；Environment 現存與否 UNKNOWN；WIF 現行 condition repo 內無逐字原文。
- 本版（2026-10-21 Step 4 子步驟 1 開旗標 PR）：「客戶 2026-10-21 核准」為總管轉述、非客戶原文；本 PR 的測試結果為實作組本機（Python 3.13，非 CI 3.11）實跑，PR CI 結論未在本檔記錄；production-write 未執行、WIF 正向換 token 仍未實測。
- 本版（2026-10-22 Step 4 Fail-Stop 關窗 PR）：dry-run 數值與「客戶裁示 B」為總管轉述 Actions log 與客戶指示，實作組未重查 log；測試結果為實作組本機實跑，PR CI 結論未在本檔記錄。
- 本檔由單一撰寫組撰寫，待第二組獨立 audit（`CLAUDE.md` §-2 規則 6）。

- **Safe Handoff（2026-10-31，quota-safe pause）**：live main `265040d9`（以新對話 `git fetch` 實查為準）；open PR：本檔所屬同步 PR 以外無已知 open PR（需實查）。Phase 4 已完成；Phase 5 停在「裁示已定（DEC-121）、UI 尚未開始」；OneBrain OB-0 已完成架構治理落盤。**下一唯一 safe action**：重跑 GitHub Verification Gate → 依 `docs/vnext/PHASE5_TARGET_PAGE_WIREFRAME_2026-10-31.md` 與 DEC-121 開始 Phase 5 UI 第一個 PR。**Resume 建議**：Sonnet 5.5＋Medium；Q1 若觸及領域語意才升 Opus 5.5＋High。⛔ 客戶明示 resume 前不開始 UI code。細節見 `docs/HANDOFF_QUOTA_CHECKPOINT_2026-10-31.md`。

- ~~**Safe Handoff（2026-11-01，Phase 5 PR3 實作完成）**~~（**已過期**：PR3 已合併 #994 `4e4aa5e`；現行見本檔最末「Safe Handoff（2026-11-02，Final UI Contract Freeze）」；2026-11-02 有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；本條原文保留）：PR1 #992、PR2 #993 已合併；PR3（🎯 第三區單一股票＋進階分析＋治理同步）實作於分支 `ccr-a0b4e085-ijdaio`，**本地、未 commit／未 push／未開 PR**（`git status` 實查）。**Phase 5 未結案**：本批已含 A8（freshness chip 化、`PICK_NOTE` 縮句）與 A2 手機間距修正；自評 Visual Fidelity Gate＝❌0／🟡3（A5 桌機、A4、A10），單組、夾具量測，證據＝`docs/vnext/phase5_target/p5_3/GATE_REPORT.md`。**下一唯一 safe action**：commit／PR 本批 → 獨立 QA 複驗 → 客戶／總管對三項 🟡 是否接受裁示。**Phase 5 Gate 通過後，下一個唯一安全工作＝Phase 6 持股頁，且僅待客戶／總管啟動，⛔ 不要自行開工。** 本批沒驗到：真資料態、手機實機、Streamlit Cloud、真冷啟動。

- ~~**Safe Handoff（2026-11-02，Final UI Contract Freeze；現行）**~~（**已過期**：草案已合併 #995、客戶已裁示 Q1～Q3；現行見本檔最末「Safe Handoff（2026-11-02 更新：Freeze 已拍板）」（2026-11-02 客戶裁示 Q1～Q3 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-122 裁示）＋AI 總管〔事實更新〕；原文刪除線保留））（SESSION_CONTINUITY C1 欄位；有意識的更新，不是漏刪；決策者 客戶（DEC-122）＋AI 總管〔事實更新〕）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state（撰寫時實查） | `origin/main`＝`ce8422d`（cron；最後非 cron 合併＝#994 `4e4aa5e`；2026-11-02 `git fetch origin main`）。⚠️ cron 會推進 main，接手時**以當下 `git fetch` 為準**（DEC-118）。open PR／遠端分支以 GitHub 實查為準（撰寫組未查 GitHub API）。 |
| current Stage／exact safe stopping point | **Final UI Contract Freeze（docs-only）已落盤**於工作分支（本批：契約＋capability map＋supersede map＋DEC-122＋舊 DEC／契約 📌＋BACKLOG／PROJECT_STATE／HANDOFF 同步）；已過一輪獨立稽核並補正（新增 Q3 等）；**待 commit／PR／CI／merge**，合併前 Freeze 不算正式完成（客戶裁示第 3 點）。**狀態＝客戶指示 A 生效；Freeze 內容待客戶拍板（含 Q1～Q3），不是 Approved。** **Stage A 未開始。** Phase 5 PR1～PR3 已合併（#992～#994），自評 Gate ❌0／🟡3 由 Stage C 承接（總管內部，不送題）。 |
| customer decisions not yet canonically indexed | 無（客戶 2026-11-02 指示全文＋裁示 A 已逐字入 DEC-122）。 |
| 待客戶裁示（Decision Gate） | **Freeze 整體拍板**＋**Q1** Risk Cap 閘門（曝險分母／數值啟用／兩頁區間顯示；推薦 A）、**Q2** 持股動作詞彙（推薦 A）、**Q3** 📊 市場頁手機第一屏（推薦 A）——題文見 `docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md` §20、BACKLOG §1.1 `FUI-Q1-RISKCAP-GATE`／`FUI-Q2-ACTION-VOCAB`／`FUI-Q3-MARKET-MOBILE`。 |
| known limitations／blockers | Freeze 文件單組撰寫、未經第二組驗證（`FUI-FREEZE-SECOND-AUDIT`）；capability map critical 7 列＝Stage J 第 6 條不成立；未跑 runtime／真資料／手機實機。 |
| **下一個唯一安全工作** | **客戶拍板 Freeze＋裁示 Q1～Q3 之後的 Stage A（Shared Presentation Foundation）**：先重做 GitHub Verification Gate，再依契約 §17.4 A-1（≤3 項）開工。**⛔ 拍板與裁示前不得開工 Stage A**，也 ⛔ 動任何 `src/`、`tests/`、`shared/`、`app.py`、`requirements.txt`。（Freeze PR 的 commit／PR／CI／merge 屬本批收尾，不是下一個工作。） |
| required Model×Effort for resume | Stage A＝**Sonnet 5.5＋Medium**（客戶 §0 表；四態 L0 語意層若需改動才升 Opus 5.5＋High）；Freeze 收尾文件同步＝Sonnet 5.5＋Low／Medium。依 DEC-084／106：已符合即靜默繼續。 |
| 正式文件索引 | 契約 `docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md`；能力對照 `docs/vnext/FINAL_UI_CAPABILITY_MAP_2026-11-02.md`；取代關係 `docs/vnext/FINAL_UI_SUPERSEDE_MAP_2026-11-02.md`；決策 `docs/DECISIONS.md` DEC-122；待辦 `docs/BACKLOG.md` §5.1.17；知識 `docs/PROJECT_STATE.md` §49。 |
| 禁止事項（摘要） | ⛔ 一邊改 UI、一邊提前接 LLM、一邊重構資料層（客戶 §2）；⛔ 新增 Risk Cap 百分比顯示面與公式／門檻變更（待 Q1＋RC Gate；持股頁⑤已核准區間維持）；⛔ 改市場頁手機 ⚡ 位置（待 Q3）；⛔「減碼 1/2」「全出」（待 Q2＋DEC-053）；⛔ 新資料源（含 Forward EPS）；⛔ 提前刪舊 UI（DEC-019／020）；⛔ 在 Headless Digest 合格前開始 OneBrain runtime。 |

- ~~**Safe Handoff（2026-11-02 更新：Freeze 已拍板；現行）**~~（**已過期**：客戶 2026-11-02 New UI2 裁示〔DEC-123〕停止原 Stage A；「下一個唯一安全工作＝切換 Model×Effort 後開 Stage A-1」失效；現行見本檔最末「Safe Handoff（2026-11-02 New UI2）」；有意識的更新，不是漏刪；決策者 客戶（DEC-123）；原文保留）（SESSION_CONTINUITY C1 欄位；有意識的更新，不是漏刪；決策者 客戶（DEC-122 裁示）＋AI 總管〔事實更新〕）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state（撰寫時實查） | `origin/main`＝`c1e10a6`（PR #995 Freeze 草案合併點；2026-11-02 `git fetch` 實查；工作分支 `ccr-a0b4e085-ijdaio` 開工時與 origin/main 對齊、工作樹乾淨）。⚠️ cron 會推進 main，接手以當下 `git fetch` 為準（DEC-118）。open PR 以 GitHub 實查為準。 |
| current Stage／exact safe stopping point | **Final UI Contract Freeze：客戶已拍板（Q1=A／Q2=A／Q3=A，2026-11-02）**。裁示收斂批（DEC-122 裁示段逐字、契約 §0.1 條文化、supersede map S10／S11 正式取代、capability map §3.1、BACKLOG／PROJECT_STATE／HANDOFF）已落盤於分支，**待 commit／PR／CI／merge**。~~**Freeze 獨立驗收尚未做**；~~ **Freeze 獨立驗收兩輪已 PASS（第一輪 PASS with fixes F1～F6、第二輪 PASS；單組驗收）**；**Stage A 未開始。** |
| customer decisions not yet canonically indexed | 無（Q1～Q3 裁示全文已逐字入 DEC-122「客戶裁示 Q1～Q3」段；DR-2026-11-02-2）。 |
| 待客戶裁示 | 無即時待裁題。後續另開：`FUI-RC-NUMERIC-GATE`（Risk Cap 數值啟用／曝險分母／現金總資產來源）、`FUI-PROPORTIONAL-ACTION-RULES`（比例 Action 正式規則）——都未送題、不阻塞 Stage A。 |
| known limitations／blockers | Freeze 三文件與收斂批皆單組撰寫，待 `FUI-FREEZE-SECOND-AUDIT`；capability map critical 7 列；手機市場頁第一屏能否放下四項未實測。 |
| **下一個唯一安全工作** | ~~**Freeze 獨立驗收（`FUI-FREEZE-SECOND-AUDIT`，含必要 QA）→ PASS 後才開 Stage A（Shared Presentation Foundation）**：開工前重做 GitHub Verification Gate，依契約 §17.4 A-1（≤3 項）。⛔ 驗收前不得開工 Stage A，~~ **待客戶切換 Model×Effort（Opus 5.5＋High → Sonnet 5.5＋Medium）後開 Stage A-1（≤3 項）**：Freeze 獨立驗收兩輪已 PASS（`FUI-FREEZE-SECOND-AUDIT` done）；**依客戶指示先停下通知客戶切換 Model×Effort，客戶修改後才開工**；開工前重做 GitHub Verification Gate，依契約 §17.4 A-1（≤3 項）（2026-11-02 Freeze 獨立驗收第二輪 PASS 後同步；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留）。⛔ 客戶切換前不得開工 Stage A，也 ⛔ 動任何 `src/`、`tests/`、`shared/`、`app.py`、`requirements.txt`。（收斂批的 commit／PR／CI／merge 屬本批收尾。） |
| required Model×Effort for resume | Freeze 獨立驗收＝依驗收性質（語意／supersede 完整性稽核建議 Opus 5.5＋High）；**Stage A 建議 Sonnet 5.5＋Medium**（四態 L0 語意層若需改動才升 Opus 5.5＋High）。依客戶 2026-11-02 指示：判斷 Model／Effort 不足或需切換 → **立即停下通知客戶、等客戶修改後才能繼續，不得自行切換**。 |
| 正式文件索引 | 契約 `docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md`（§0.1 客戶拍板與永久要求）；能力對照 `docs/vnext/FINAL_UI_CAPABILITY_MAP_2026-11-02.md`（§3.1）；取代關係 `docs/vnext/FINAL_UI_SUPERSEDE_MAP_2026-11-02.md`（S10／S11 正式取代）；決策 `docs/DECISIONS.md` DEC-122；待辦 `docs/BACKLOG.md` §5.1.17；知識 `docs/PROJECT_STATE.md` §49。 |
| session 紀錄落點（F6） | repo **沒有** `SESSION_LOG` 檔；依 `docs/governance/SESSION_CONTINUITY_RULES_2026-10-31.md` C1，session 紀錄＝本檔 Safe Handoff 區塊（`PROJECT_RULES.md` 第 20 節 Resume Checkpoint 同處）。根目錄 `STATE.md` 現為 cron 自動更新，**不作 session log**。 |
| Model×Effort 切換（建議 2） | 現行 Opus 5.5＋High → **Stage A 建議 Sonnet 5.5＋Medium**；**依客戶 2026-11-02 指示，切換前須停下通知客戶（說明建議與原因），客戶修改後才開工**，⛔ 自行切換後繼續施工。 |
| 禁止事項（摘要） | ⛔ 跳過 Freeze 驗收開 Stage A；⛔ 發明曝險分母／現金／總資產／替代值；⛔ 新增 Risk Cap 百分比顯示面（持股頁已核准區間維持）；⛔「減碼 1/2」「全出」映射或產生；⛔ 資料不足算成「今日無需調整」；⛔ 一邊改 UI、一邊提前接 LLM、一邊重構資料層；⛔ 新資料源；⛔ 提前刪舊 UI；⛔ Headless Digest 合格前開始 OneBrain runtime。 |

- ~~**Safe Handoff（2026-11-02 New UI2；現行）**~~（**已過期**：客戶已裁示 Q1～Q4、#996 已合併、本 Gate 已落盤 #997；本段「Gate 只存在工作樹」「GitHub 舊接手點仍寫開 Stage A-1」兩則警語**已解除**；現行見本檔最末「Safe Handoff（2026-11-02 New UI2 Architecture 客戶核准）」（2026-11-02 客戶裁示 Q1～Q4 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-123 裁示）＋AI 總管〔事實更新〕；原文刪除線保留））（SESSION_CONTINUITY C1 欄位；session 紀錄落點同 DEC-122 F6；決策者 客戶（DEC-123）＋AI 總管〔事實更新〕）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state（撰寫時實查） | `origin/main`＝`c1e10a62`（#995；撰寫組 2026-11-02 `git fetch origin main` 實查）。工作樹＝PR #996 head `139e315b`（Freeze 收斂＋獨立驗收 PASS；**未合併**；客戶指示 #996 維持現狀）。本批 Architecture Gate 文件**只存在工作樹**，**尚未 commit／PR／落盤 GitHub**——受「只能推指定分支」權限限制，且疊進 #996 會擴大其範圍（客戶已禁止）；待客戶確認 #996 可合併（`NUI2-G4-MERGE-996`）後，以新 PR 落盤（同一指定分支，重設到新 main）。依 DEC-122「沒寫入 GitHub 的新規格，不視為正式完成」，**目前尚非正式文件**；新對話若工作樹已遺失，須依 DEC-123（同樣未落盤）與本段重建——⚠️ 本段本身也在同一工作樹，**同樣未落盤**。 ⛔ **在 #996 合併、本 Gate 以新 PR 落盤之前，GitHub 上的舊接手點（#996 版 HANDOFF「Safe Handoff（2026-11-02 更新：Freeze 已拍板）」）仍寫「待客戶切換 Model×Effort 後開 Stage A-1」——不得依其開工**（客戶 DEC-123 已停止原 Stage A）。 📌 **上述兩則警語已解除**（#996 已合併 main＝`acd1648c`；本 Gate 已落盤 commit `6d30dcea`／Draft PR #997）（2026-11-02 客戶裁示 Q1～Q4 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-123 裁示）＋AI 總管〔事實更新〕）。⚠️ cron 會推進 main，接手以當下 `git fetch` 為準（DEC-118）；open PR 以 GitHub 實查為準。 |
| current Stage／exact safe stopping point | **New UI2 Architecture Gate（docs-only）草案完成，獨立稽核 PASS with fixes（2026-11-02，單組）已改寫，待客戶裁示**。原 Stage A **暫停／被取代**（DEC-123）。0 production code。 |
| customer decisions not yet canonically indexed | 無（客戶 2026-11-02 (5) 裁示全文已逐字入 DEC-123；DR-2026-11-02-3）。 |
| 待客戶裁示 | 送客戶四題：**G1** Preview 方式（推薦 A）；**G3′** System Action Aggregator（~~系統動作彙整層~~）（推薦 A′；請客戶確認不算新增 runtime）；**四頁線框核准**（W-4、W-5 計入範圍〔推薦 A：加／換／減＋暫停加碼計入；B：只計加／換／減〕、W-9、W-10 ⚡ N 來源、W-11 持股桌機〔推薦對齊 Freeze〕）；**G2** Cutover（推薦 A）＋**#996 可否現在合併**（推薦：可）。題文見 `docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md` §11；BACKLOG §1.1 `NUI2-G1-PREVIEW`、`NUI2-G3-SYSTEM-ACTION-SUMMARY`、`NUI2-WIREFRAME-APPROVAL`、`NUI2-G2-CUTOVER`、`NUI2-G4-MERGE-996`。 |
| known limitations／blockers | Architecture Gate 三文件單組撰寫，待 `NUI2-ARCH-SECOND-AUDIT`；System Action State 不存在、Digest 0 caller（G3′ 決定是否先建彙整層、UI2 與 Stage F 先後）；LINE 第二套大腦（登記 `NUI2-LINE-SECOND-BRAIN`，不改 LINE production）；未實機驗 OAuth 轉跳行為。 |
| **下一個唯一安全工作** | **客戶裁示 G1、G3′、G2＋#996 合併確認，並核准四頁線框 → #996 合併 → 本 Gate 以新 PR 落盤 → 依裁示收斂（＋裁示後覆核）→ 凍結 Architecture**；客戶 (5)-13 七項完成條件全部成立後，才發「🟡 Model / Effort Change Gate：New UI2 architecture 已凍結，後續 presentation implementation 可切 Claude Sonnet 5.5 + Medium。」並**立即停手**；之後才可依 Model×Effort Gate 進 implementation，**⛔ 自行開始**。⛔ 開原 Stage A（含 CI 綠燈後）；⛔ 動 `src/`、`tests/`、`shared/`、`app.py`、`requirements.txt`、`tools/`、`scripts/`、`.github/`；⛔ 擴大 #996。 |
| required Model×Effort for resume | Architecture Gate 收斂與第二組稽核＝**Opus 5.5＋High**（客戶 (5)-12）；Architecture 凍結後 presentation 實作＝Sonnet 5.5＋Medium；PORT `risk_cap_gate`、System Action Aggregator（~~系統動作彙整層~~）（G3′=A′）、持股 VM、Stage F／G＝Opus 5.5＋High。判斷需切換 → **立即停下通知客戶（建議 Model、Effort、原因），等客戶修改後才繼續，⛔ 自行切換**。 |
| 正式文件索引 | Architecture Gate `docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md`；Reuse Matrix `docs/vnext/NEWUI2_REUSE_MATRIX_2026-11-02.md`；線框 `docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md`；Freeze（semantic input）`docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md`；決策 `docs/DECISIONS.md` DEC-123（＋DEC-122）；待辦 `docs/BACKLOG.md` §5.1.18（＋§5.1.17）；知識 `docs/PROJECT_STATE.md` §50。 |
| session 紀錄落點 | repo **沒有** `SESSION_LOG` 檔；依 `docs/governance/SESSION_CONTINUITY_RULES_2026-10-31.md` C1，session 紀錄＝本檔 Safe Handoff 區塊（同 DEC-122 F6）。根目錄 `STATE.md` 為 cron 自動更新，**不作 session log**。 |
| 禁止事項（摘要） | ⛔ 開始原 Stage A；⛔ G3′ 裁示前建System Action Aggregator（~~系統動作彙整層~~）；⛔ 修改 production UI；⛔ 擴大或丟棄 #996；⛔ 刪除 Legacy New UI／Old UI；⛔ 新增 Risk Cap runtime／OneBrain runtime；⛔ 重寫既有 data／services／rules；⛔ 修改 LINE production；⛔ 第五個主要頁面；⛔ 先做 desktop 再縮手機；⛔ UI 自己創造正式投資規則；⛔ 重新發明 Freeze 已定之投資語意；⛔ Headless Digest 合格前開始 OneBrain runtime。 |

- **Safe Handoff（2026-11-02 New UI2 Architecture 客戶核准；現行）**（SESSION_CONTINUITY C1 欄位；session 紀錄落點同 DEC-122 F6；決策者 客戶（DEC-123 裁示）＋AI 總管〔事實更新〕）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | `main`＝`acd1648c`（#996 合併點；總管實查）。New UI2 Architecture Gate 草案＝commit `6d30dcea`，**Draft PR #997**（分支 `ccr-a0b4e085-ijdaio`，對齊新 main）；~~本裁示整合批（docs-only）寫入同分支工作樹，**commit／push 由總管處理**。~~ 裁示整合批＝commit `b6878ab4`（已 push）；#997 獨立稽核 PASS with fixes 的修正批寫入同分支，**其 commit 後的 head SHA 由總管 commit 後補記**（以 GitHub 實查為準）📌 修正批＝commit `8683ce58`；第二輪 PASS 後的收尾批 head SHA 由下一位補記（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留）（2026-11-02 #997 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正〕；原文刪除線保留）。⚠️ cron 會推進 main，接手以當下 `git fetch` 為準（DEC-118）。 |
| current Stage／exact safe stopping point | **New UI2 Architecture：客戶已核准（Q1～Q4，2026-11-02）**；~~**待 #997 獨立稽核＋合併後凍結**~~ **#997 獨立稽核兩輪完成（第一輪 PASS with fixes → 第二輪 PASS）；**#997 合併即凍結**（merge SHA 由下一位補記）**（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留）。原 Stage A 暫停／被取代。0 production code。 |
| customer decisions not yet canonically indexed | 無（客戶 (6) 裁示全文已逐字入 DEC-123「客戶裁示 Q1～Q4」段；DR-2026-11-02-4）——**以 #997 合併後為準**。 |
| 待客戶裁示 | 無即時待裁題。後續另開：System Action Aggregator **implementation Gate**（`NUI2-AGGREGATOR-IMPL`）、`FUI-RC-NUMERIC-GATE`、`FUI-PROPORTIONAL-ACTION-RULES`、LINE／UI canonical action convergence（`NUI2-LINE-UI-ACTION-CONVERGENCE`）。Preview App／Secrets／OAuth 網址＝需要時才發 🟡 Manual Action Gate（`NUI2-PREVIEW-APP-MANUAL`），⛔ 提前要求。 |
| known limitations／blockers | 裁示整合批單組撰寫，待 #997 獨立稽核（`NUI2-ARCH-SECOND-AUDIT`）；System Action State／Aggregator 尚無程式（實作前 UI2 動作欄位 `⬜ 尚未提供`）；Digest 0 caller；LINE 第二套權威登記中；未實機驗 OAuth 轉跳。 📌 #997 獨立稽核兩輪已完成（PASS with fixes → PASS）（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留） |
| **下一個唯一安全工作** | ~~**#997 獨立稽核（非撰寫組；Opus 5.5＋High）→ 修正 → 合併 → New UI2 Architecture 凍結**；凍結後發「🟡 Model / Effort Change Gate：New UI2 architecture 已凍結，後續 presentation implementation 可切 Claude Sonnet 5.5 + Medium。」並**立即停手**；**⛔ 自行開始 implementation**（含 Aggregator，另須 implementation Gate）。Architecture 凍結前**不得降模型**。~~ **#997 合併即 New UI2 Architecture 凍結**（merge SHA 由下一位補記）；凍結後**下一個唯一安全工作**＝發 🟡 Model／Effort Change Gate，**客戶切換 Model×Effort 至 Sonnet 5.5＋Medium** 後，經 **implementation Gate** 開第一個 New UI2 批次（建議先 `NUI2-GUARD-REGISTRATION`／View Model boundary（`NUI2-VM-BOUNDARY`）／Preview 入口骨架（`NUI2-PREVIEW`），≤3 項，fake／snapshot 資料）；**未經客戶切換與 Gate 不得開始 implementation**；System Action Aggregator 實作另需 implementation Gate（`NUI2-AGGREGATOR-IMPL`）。⛔ 自行開始 implementation（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留） |
| required Model×Effort for resume | ~~**Opus 5.5＋High**（客戶：Architecture Gate 尚未正式凍結，不得降模型）；判斷需切換 → 先停手通知客戶，等客戶修改後再繼續。~~ **#997 合併（凍結）前維持 Opus 5.5＋High**；凍結後發 🟡 Model／Effort Change Gate，**客戶切換至 Sonnet 5.5＋Medium** 後才開第一個 presentation 批；System Action Aggregator、Risk Cap／Action Authority、Digest、OneBrain 等語意批仍 Opus 5.5＋High；判斷需切換 → 先停手通知客戶（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留） |
| 正式文件索引 | Architecture Gate（§4.6 Aggregator 契約、§7.3 Q1、§8.3 Q4）、Reuse Matrix、Wireframes（§9 Q3 條件）、Migration／Cutover Contract、Audit／Acceptance Checklist（皆 `docs/vnext/NEWUI2_*_2026-11-02.md`）；`PROJECT_RULES.md` 第 27 節（永久收尾 Gate）；`docs/DECISIONS.md` DEC-123；`docs/BACKLOG.md` §5.1.18、§5.1.19；`docs/PROJECT_STATE.md` §51。 |
| session 紀錄落點 | repo **沒有** `SESSION_LOG` 檔；session 紀錄＝本檔 Safe Handoff 區塊（同 DEC-122 F6；`docs/governance/SESSION_CONTINUITY_RULES_2026-10-31.md` C1）。 |
| 永久收尾 Gate | 每批完成前檢查新的 Rule／Decision／Audit finding／Limitation／Backlog／Migration debt，同步 GitHub 正式文件後才能宣告完成（`PROJECT_RULES.md` 第 27 節；Audit Checklist §13）。 |
| 禁止事項（摘要） | ⛔ 自行開始 implementation；⛔ 實作 System Action Aggregator（未經 implementation Gate）；⛔ 提前要求客戶建 Preview App；⛔ 為 Preview 建第二套 pipeline；⛔ 修改 production UI、`app.py`、LINE production；⛔ 刪 Legacy New UI／Old UI；⛔ 新增 Risk Cap runtime／OneBrain runtime；⛔ 重寫既有 data／services／rules；⛔ Architecture 凍結前降模型。 |

- ~~**Safe Handoff（2026-11-02 New UI2 Batch 1 完成；現行）**~~（**已過期**：#998 已合併並由客戶 (8) 整體接受；本段「第 6 態 `NOT_PROVIDED`／Risk Cap 歸類待覆核」已由 DEC-124 裁示處理；現行見本檔最末「Safe Handoff（2026-11-02 New UI2 Semantic Correction Gate）」（2026-11-02 Semantic Correction Gate 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-124）＋AI 總管〔事實更新〕；原文刪除線保留））（SESSION_CONTINUITY C1 欄位；決策者 客戶 (7)＋AI 總管〔事實〕；**實作組單組產出，待總管複驗**）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`ebb093be`（#997 合併點；實作組 `git fetch` 實查；cron 會推進 tip，以當下實查為準）。本批變更在分支 `ccr-a0b4e085-ijdaio` 工作樹，**commit／push／PR 由總管處理**（實作組未 commit）。 |
| current Stage／exact safe stopping point | **New UI2 Batch 1 實作完成（待總管複驗、PR、CI）**：① c3 層／import guard 登記＋G1／G2／G4／G5／G9／G10 守衛 ② VM boundary 骨架（L0 `shared/ui2_contract/`、L3 `src/services/ui2/`）③ Preview 入口骨架（`app_ui2.py`＋`src/ui2/`）。資料全為 **FAKE**；**未實作** System Action Aggregator／Risk Cap runtime／Digest／OneBrain；`app.py` 等 0 diff。 |
| 待客戶裁示 | **無即時待裁題**。`NUI2-PREVIEW-APP-MANUAL` 仍 blocked，**未發** Manual Action Gate（客戶：需要時才通知）；實作組判斷 Preview 要部署到 Streamlit Cloud 時才需要。 |
| known limitations／blockers | 見 `docs/PROJECT_STATE.md` §52「限制」與 BACKLOG §5.1.20：導覽與已核准 W-1 有落差、第一屏未量測 y、`src/services/__init__.py` eager import、第 6 態 `NOT_PROVIDED`／Risk Cap 歸類待覆核、截圖腳本不在 repo、未實機。 |
| **下一個唯一安全工作** | 總管複驗 Batch 1（獨立 QA；重點：`tests/test_ui2_*.py` 的 teeth、G2 允許清單、`git diff --stat` 0 diff 清單）→ PR／CI → 合併。**之後**（仍須客戶 implementation Gate，⛔ 自行開始）：下一個 presentation 批＝市場頁 UI2 第一屏（依線框 §2；`NUI2-PREVIEW-MOBILE-MEASURE`／`NUI2-NAV-W1-FIDELITY` 先決策殼形態）；System Action Aggregator、Risk Cap、Digest、OneBrain 屬 Opus 5.5＋High 批。 |
| required Model×Effort for resume | 純 presentation（元件／版面／CSS）＝Sonnet 5.5＋Medium；Aggregator／Risk Cap／Action Authority／Digest／OneBrain／資料語意＝Opus 5.5＋High；判斷需切換 → 先停手通知客戶，⛔ 自行切換。 |
| 正式文件索引 | 規格 `docs/vnext/NEWUI2_*_2026-11-02.md`；待辦 `docs/BACKLOG.md` §5.1.18～§5.1.20；知識 `docs/PROJECT_STATE.md` §52；債務 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §6；證據 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §14、`docs/vnext/newui2_batch1/`（截圖，FAKE）。 |
| 如何本機看 Preview | `streamlit run app_ui2.py`（入口在 repo 根；不影響 `app.py`）。floor 驗證用 `streamlit==1.56.0` venv 跑 `tests/test_ui2_*.py`。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule／Decision＝無；Audit finding／Limitation／Backlog／Migration debt 已寫入上列 GitHub 正式文件。 |
| 禁止事項（摘要） | ⛔ 修改 `app.py`／加 `?ui=2`／切 production default；⛔ 刪／改 Legacy New UI 與 Old UI；⛔ 實作 System Action Aggregator（未經 implementation Gate）；⛔ 在 VM 或 UI2 聚合動作、創造投資規則；⛔ 為 Preview 建第二套 data pipeline；⛔ 提前要求客戶建 Preview App；⛔ 用 `guard_chip` 承載中性資訊；⛔ 把 Batch 1 截圖當 Visual Fidelity Gate 通過；⛔ 修改 LINE production。 |

- **Safe Handoff（2026-11-02 New UI2 Semantic Correction Gate；~~現行~~ 已由下方 Batch 2 段接手，內容仍有效作歷史）**（2026-11-03 New UI2 Batch 2 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留）（SESSION_CONTINUITY C1 欄位；決策者 客戶 (8)〔DEC-124〕＋AI 總管〔事實〕；**實作組單組產出，待總管複驗**）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`57b361ab`（含 #998 New UI2 Batch 1；實作組 `git status` 實查分支 `ccr-a0b4e085-ijdaio` 與之一致；cron 會推進 tip，以當下 `git fetch` 為準）。~~本批變更在工作樹，**commit／push／PR 由總管處理**（實作組未 commit）。~~ **實作＝commit `64e6fe2c`（已 push）**；獨立稽核 PASS with fixes 的修正批在同分支工作樹，SHA 由總管 commit 後補記（2026-11-02 DEC-124 獨立稽核 PASS with fixes 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔稽核修正／事實更新〕；原文刪除線保留）。 |
| current Stage／exact safe stopping point | **New UI2 Semantic Correction Gate（DEC-124）語意修正完成，待驗收**（總管複驗＋獨立 QA＋客戶驗收）：① FieldState／capability 語意邊界（選項 A）② Risk Cap `⬜ 無法判定`＝Unable to Determine（≠ Not Evaluated）③ 守衛＋GitHub 文件同步。0 investment semantic change；未新增 Risk Cap 規則或數值；#998 未回退。 |
| 待客戶裁示 | **無即時待裁題**。可推翻的 AI 總管暫定：選項 A、Aggregator O1 第五類 `undeterminable`；待第二組覆核：DEC-074／075 字樣歸類（`NUI2-DATA-SHORT-CLASSIFICATION-REVIEW`）、`⬜ 尚未核准／無法判定` 混合字樣（`NUI2-NOT-APPROVED-LITERAL-REVIEW`）。 |
| known limitations／blockers | 見 `docs/PROJECT_STATE.md` §53「限制」與 BACKLOG §5.1.21：capability marker Preview-only 以檔案允許清單強制（非 runtime）；Old UI／Legacy New UI 字樣語意未盤點（範圍外）；導覽仍為 temporary implementation gap（**不是 W-1 amendment**，下一個 presentation batch 修）。 |
| **下一個唯一安全工作** | 總管複驗 DEC-124 批（獨立 QA；重點：`tests/test_ui2_guards.py` DEC-124 段 teeth、既有斷言 6 處改寫未放寬、`git diff --stat` 0 diff 清單）→ PR／CI → 客戶驗收。**驗收通過後**：若下一批只剩 navigation／cards／layout／responsive／fake-data presentation，回報「🟡 Model / Effort Change Gate：語意修正完成，可切 Claude Sonnet 5.5 + Medium。」並**停手**，等客戶切 Model（客戶 (8)-7）；⛔ 自行開始下一批。 |
| required Model×Effort for resume | 本 Gate＝Opus 5.5＋High（客戶 (8) 建議）；驗收後純 presentation 批＝Sonnet 5.5＋Medium（待客戶切換）；Aggregator／Risk Cap／Action Authority／Digest／OneBrain／資料語意＝Opus 5.5＋High。判斷需切換 → 先停手通知客戶，⛔ 自行切換。 |
| 正式文件索引 | 決策 `docs/DECISIONS.md` DEC-124；規格 `docs/vnext/FINAL_UI_CONTRACT_FREEZE_2026-11-02.md` §5.1 📌、`docs/vnext/NEWUI2_ARCHITECTURE_GATE_2026-11-02.md` §4.6.6／§9.2；規則 `PROJECT_RULES.md` §19.8 📌；待辦 `docs/BACKLOG.md` §5.1.21；知識 `docs/PROJECT_STATE.md` §53；債務 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §7；證據 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §15。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule＝有（§19.8 加註）；新 Decision＝有（DEC-124）；Audit finding／Limitation／Backlog／Migration debt 已寫入上列 GitHub 正式文件（落盤以總管 commit／push 為準）。 |
| 驗證（稽核修正批；實作組實測，單組） | 目標測試（`tests/test_ui2_*.py`、`test_uim_market_page.py`、`test_c3_layering_guard`、`test_zz_test_portability`、`test_views_no_unverified_universal_claims`）387 passed；`streamlit==1.56.0` venv（ui2＋uim_market_page）339 passed；**全 repo 序列 `-m "not slow"`：36265 passed、0 failed、46 skipped**；修正批 mutation 4 項（混合字樣放回 UI2 NE 表、無法判定字樣併入 NE 表、拔掉方向夾具改讀 live、夾具 PMI 改持平）全紅後已還原；bisect 以 worktree 實跑 `6b814b0d`／`e5be97a6`。 |
| 禁止事項（摘要） | ⛔ navigation 實作、real data wiring、Aggregator、Risk Cap runtime、Digest、OneBrain、LINE（客戶 (8)-5）；⛔ 修改已凍結 W-1；⛔ 把 `⬜ 尚未提供` 稱為資料語意態；⛔ 合併 Not Evaluated 與 Unable to Determine；⛔ 新增 Risk Cap 規則或數值；⛔ 回退 #998；其餘沿 Batch 1 段禁止事項。 |

- **Safe Handoff（2026-11-03 New UI2 Batch 2：W-1 導覽／共用元件三軸呈現／Mobile-first 第一屏＋viewport 量測；現行）**（SESSION_CONTINUITY C1 欄位；決策者 客戶 (9)；**實作組單組產出，待總管複驗**）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`830e8ad3`（含 #998 Batch 1、#999 DEC-124；實作組 `git status` 實查分支 `ccr-a0b4e085-ijdaio` 與之一致；cron 會推進 tip，以當下 `git fetch` 為準）。本批變更在工作樹，**commit／push／PR 由總管處理**（實作組未 commit、未 push）。 |
| current Stage／exact safe stopping point | **New UI2 Batch 2 實作完成（待總管複驗＋獨立 QA＋客戶驗收）**：① W-1 導覽保真（手機底部固定四格／桌機左側；`temporary implementation gap` 收斂）② 共用元件三軸呈現（文字＋樣式雙載體）③ Mobile-first 第一屏＋可重現 viewport 量測（48 態，Streamlit 1.59.2／1.56.0 各 48/48 通過；FAKE 資料）。0 投資語意；未碰 Aggregator／Risk Cap runtime／Digest／OneBrain／LINE／real-data／production default。 |
| 待客戶裁示 | **無即時待裁題**。需客戶知悉：凍結線框第一屏的「今日結論」「mode 切換＋搜尋」等**本批未做**（`NUI2-WIREFRAME-FIRST-SCREEN-EXTRAS`，屬 Stage B／C）；導覽自帶深色底（Light theme 不一致，`NUI2-NAV-THEME-LIGHT`）。 |
| known limitations／blockers | 見 `docs/PROJECT_STATE.md` §54「限制」與 BACKLOG §5.1.22：量測為 FAKE 字串、Chromium headless 兩個 viewport；真機／Safari／iOS 安全區／螢幕閱讀器未測；CI slow lane 是否具 Chromium 未確認；導覽 CSS 依賴 `.st-key-*` 與 `:has()`。 |
| **下一個唯一安全工作** | 總管複驗 Batch 2（獨立 QA；重點：`tests/test_ui2_batch2.py` 判定器 teeth、`tests/ui2_viewport/measure_viewport.py` 門檻出處、`git diff --name-only HEAD -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 為空、手機截圖目視）→ PR／CI → 客戶驗收。**驗收通過後**：下一批依 Stage 順序（B 市場頁 Final UI）；若涉及 System Action Aggregator／Risk Cap／Action Authority／Decision Digest／OneBrain／新資料語意／投資規則（含「今日結論」若需新資料語意）→ 停手回報建議 Claude Opus 5.5＋High，等客戶切換；⛔ 自行開始下一批。 |
| required Model×Effort for resume | 純 presentation（版面／元件／CSS／文件）＝Sonnet 5.5＋Medium；Aggregator／Risk Cap／Action Authority／Digest／OneBrain／資料語意＝Opus 5.5＋High。判斷需切換 → 先停手通知客戶，⛔ 自行切換。 |
| 正式文件索引 | 待辦 `docs/BACKLOG.md` §5.1.22（並更新 `NUI2-NAV-W1-FIDELITY`／`NUI2-PREVIEW-MOBILE-MEASURE`／`NUI2-VF-UI2-SUPPORT`／`NUI2-COMPONENT-GAP`）；知識 `docs/PROJECT_STATE.md` §54；驗收 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §16；債務 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §8；線框註記 `docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md` §0.4；量測證據 `docs/vnext/newui2_batch2/`；重跑 `python -m tests.ui2_viewport.measure_viewport --out <dir>`。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule＝無；新 Decision＝無（實作選擇屬 `CLAUDE.md` v3 §03-1 內部自決）；Audit finding／Limitation／Backlog／Migration debt／Acceptance item 已寫入上列 GitHub 正式文件（落盤以總管 commit／push 為準）。 |
| 驗證（實作組實測，單組） | `tests/test_ui2_batch2.py` 94 passed＋1 slow（真瀏覽器，另跑 PASS）；`tests/test_ui2_*.py`＋`test_c3_layering_guard`＋`test_zz_test_portability`＋`test_views_no_unverified_universal_claims` 綠；`streamlit==1.56.0` venv（`/tmp/v156`；ui2＋c3）435 passed；**全 repo 序列（無 xdist）`python -m pytest tests -q -p no:cacheprovider -m "not slow"`：36359 passed、0 failed、46 skipped、186 deselected（20 分 35 秒）**；viewport 量測 1.59.2／1.56.0 各 48/48；mutation 10 項（見 `docs/PROJECT_STATE.md` §54）全紅後已還原；`git diff --name-only HEAD -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 實查為空。⚠️ 全 repo 序列是在 HANDOFF／PROJECT_STATE 末段文件編修**之前**跑完，之後只改文件文字；文件相關守衛（`test_zz_test_portability`、`test_views_no_unverified_universal_claims`、`test_ui2_*`）已於編修後重跑。 |
| 禁止事項（摘要） | ⛔ 修改 `app.py`／加 `?ui=2`／切 production default；⛔ 刪／改 Legacy New UI 與 Old UI；⛔ 實作 System Action Aggregator／Risk Cap 規則數值 runtime／Decision Digest／OneBrain／LINE／real-data wiring；⛔ 把 `⬜ 尚未提供` 稱為資料語意態；⛔ 合併 Not Evaluated 與 Unable to Determine；⛔ 以「第一屏四問通過量測」宣稱線框第一屏全部落地；⛔ 動 `tools/`（量測腳本在 `tests/ui2_viewport/`）；其餘沿 Batch 1／DEC-124 段禁止事項。 |

- **Safe Handoff（2026-11-03 Historical Context Loss Check＋GitHub SSOT 補落盤：客戶 (10) A 節；現行；文件組單組、待總管複驗）**（SESSION_CONTINUITY C1 欄位；決策者 客戶 (10) A；與上方 Batch 2 段並存，Batch 2 內容仍有效）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`e5f9a0d7`（#1000 `a726b05e` 之後僅純資料 bot commit；分支 `ccr-a0b4e085-ijdaio` 與之一致，`git status` 實查）。本批變更在工作樹，**commit／push／PR 由總管處理**（文件組未 commit）。 |
| current Stage／exact safe stopping point | **(10) A 段完成**：A1 台股／A2 國際 Research Baseline、A3 兩主軸、A4 中性命名永久規則、A5 落盤；**B 段（New UI2 Batch 3）尚未開始**。 |
| 待客戶裁示 | **無阻擋 B 段的 Decision Gate**。疑點（可平行等待，不擋 Batch 3）：`MKT-RB-AXES-INDUSTRY-READING`、`MKT-RB-NAMING-SCOPE`、`MKT-RB-NAMING-EPONYM`（見 DEC-125 疑點）。 |
| **下一個唯一安全工作** | 總管複驗 A 段（獨立一組核對 `docs/vnext/MARKET_TREND_RESEARCH_BASELINE_2026-11-03.md` §2／§3／§5 與 BACKLOG §5.1.23 `MKT-RB-INTL-CONTRACT-INVENTORY`；`git diff --name-only HEAD -- src tests shared app.py requirements.txt tools scripts .github` 為空）→ PR／CI → 繼續客戶 (10) B 段 New UI2 Batch 3（📊 今日結論＋今日主要風險／🎯 模式切換＋搜尋＋fake／👤 signed-out／in／unavailable skeleton；純 presentation，Sonnet 5.5＋Medium）。 |
| required Model×Effort for resume | Batch 3 純 presentation＝Sonnet 5.5＋Medium；涉及 Aggregator／Risk Cap／Action Authority／Digest／OneBrain／新資料語意／新 source／新公式／real-data mapping／正式趨勢演算法＝停手回報 `🟡 Model / Effort Change Gate`（Opus 5.5＋High）。 |
| 正式文件索引 | 規則 `PROJECT_RULES.md` 第 28 節；決策 `docs/DECISIONS.md` DEC-125；規格 `docs/vnext/MARKET_TREND_RESEARCH_BASELINE_2026-11-03.md`；待辦 `docs/BACKLOG.md` §5.1.23；狀態 `docs/PROJECT_STATE.md` §55。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule／Decision／Backlog／Limitation 已寫入上列 GitHub 正式文件（落盤以總管 commit／push 為準）。 |
| 禁止事項（摘要） | ⛔ 自行核准 EPS source／PE multiple／growth assumption；⛔ 新增 production formula；⛔ 由 EPS×PE 產生買賣 action；⛔ 自行組成國際趨勢多空公式／scoring／Risk Cap rule／System Action／probability；⛔ 新增第三、第四套市場主軸；⛔ 在 UI／rule id 使用老師／個人姓名；⛔ Aggregator／Risk Cap／Action Authority／Digest／OneBrain／LINE／real-data／production default runtime；⛔ 刪 Old UI／Legacy New UI；⛔ 巡邏式清理命名債（`CLAUDE.md` §-1）。 |

- **Safe Handoff（2026-11-03 New UI2 Batch 3：📊 今日結論＋今日主要風險／🎯 雙模式＋搜尋＋查一檔 FAKE／👤 帳戶 skeleton；現行；實作組單組、待總管複驗）**（SESSION_CONTINUITY C1 欄位；決策者 客戶 (10) B～F；與上方 Batch 2、(10) A 段並存，其內容仍有效）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`e5f9a0d7`（#1000 `a726b05e` 之後僅純資料 bot commit；分支 `ccr-a0b4e085-ijdaio` 含 A 段 docs `f683e0d9`；cron 會推進 tip，以當下 `git fetch` 為準）。本批變更在工作樹，**commit／push／PR 由總管處理**（實作組未 commit）。 |
| current Stage／exact safe stopping point | **New UI2 Batch 3 實作完成（待總管複驗＋獨立 QA＋客戶驗收）**：① 📊 今日結論（第一屏首列）＋今日主要風險（L1 緊接、桌機三 tile、DEC-117 Q6 退化句逐字）② 🎯 雙模式（不同時展開）＋搜尋框／搜尋 CTA（disabled 示意）＋fake ticker／fake result＋W-4 context 行＋加入觀察 disabled ③ 👤 signed-out／signed-in／unavailable＋帳戶／登入切換 skeleton（FAKE、無 OAuth／Sheet）。**全為 FAKE；0 投資語意。** |
| 待客戶裁示 | **無即時待裁題**。需客戶／總管知悉的單組解讀（登記待覆核）：冷啟動今日主要風險「不出列」解讀（`NUI2-COLD-MAIN-RISK-READING`）；「尚未登入」歸類（`NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW`）；W-4 與紅色兩義在 Unavailable 場景的交會（`NUI2-TARGET-W4-RED-ON-UNAVAILABLE`）；今日結論句為 FAKE 示意句（DEC-081 Q2-1 只有規則、無逐字句；`NUI2-CONCLUSION-REAL-FEED`）。 |
| known limitations／blockers | 見 `docs/PROJECT_STATE.md` §56「限制」與 BACKLOG §5.1.24：FAKE 字串量測（手機今日主要風險 bottom 最大 772 vs 導覽上緣 791，真資料只會更長）；Chromium headless 兩 viewport；搜尋為 disabled 示意（W-3／名稱搜尋／真查詢未做）；桌機三 tile 依賴 `display:contents`；真機／Safari／螢幕閱讀器未測；本 repo 無 `SESSION_LOG` 檔。 |
| **下一個唯一安全工作** | 總管複驗 Batch 3（獨立 QA；重點：`tests/test_ui2_batch3.py` 的 AST 守衛與判定器 teeth、`tests/ui2_viewport/measure_viewport.py` 新增 6 條門檻出處、`git diff --name-only HEAD -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 與 `shared`（非 `ui2_contract`）為空、手機截圖 `docs/vnext/newui2_batch3/mobile_*.png` 目視）。通過後的下一批待客戶 (11) 指示；候選＝💼 持股頁第一屏（Freeze §16.3；動作欄仍待 Aggregator）。 |
| required Model×Effort for resume | 純 presentation（版面／元件／CSS／文件）＝Sonnet 5.5＋Medium；Aggregator／Risk Cap／Action Authority／Digest／OneBrain／新資料語意／新 source／新公式／real-data mapping／真 Google OAuth／正式台股國際趨勢演算法＝停手回報 `🟡 Model / Effort Change Gate`（Opus 5.5＋High）。 |
| 正式文件索引 | 待辦 `docs/BACKLOG.md` §5.1.24（並更新 `NUI2-WIREFRAME-FIRST-SCREEN-EXTRAS`）；狀態 `docs/PROJECT_STATE.md` §56；驗收 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §17；債務 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §9；線框註記 `docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md` §10；證據 `docs/vnext/newui2_batch3/`。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule＝無；新 Decision＝無；Audit finding／Limitation／Backlog／Migration debt／Acceptance item 已寫入上列 GitHub 正式文件（落盤以總管 commit／push 為準）。 |
| 驗證（實作組實測，單組） | `tests/test_ui2_batch3.py` 180 passed；`tests/test_ui2_*.py`＋`test_c3_layering_guard` 於 Streamlit 1.59.2 與 1.56.0 皆綠；viewport 量測 1.59.2 與 1.56.0 各 64/64；mutation 12 項轉紅後還原；全量序列 `pytest tests -m "not slow"` 與 slow 真瀏覽器結果見 PROJECT_STATE §56／總管複驗。 |
| 禁止事項（摘要） | ⛔ 修改 `app.py`／加 `?ui=2`／切 production default；⛔ 刪／改 Legacy New UI 與 Old UI；⛔ 實作 System Action Aggregator／Risk Cap 規則數值 runtime／Action Authority／Decision Digest／OneBrain／LINE／real-data wiring／真 OAuth／Sheet 讀寫；⛔ 由結論／位階推導多空或動作；⛔ 把 `⬜ 尚未提供` 稱為資料語意態；⛔ 合併 Not Evaluated 與 Unable to Determine；⛔ UI2 出現人名字樣（PROJECT_RULES §28）；⛔ 自行切換 Model／Effort。 |

- **Batch 3 QA 修正補記（2026-11-03；append）**：F2／F3／F4／F5 已修、F1 與三個觀察項已登記（見 PROJECT_STATE §56 補、BACKLOG §5.1.24 末、Audit Checklist §17 補）。下一個唯一安全工作不變（總管複驗）；**`NUI2-MARKET-REFRESH-CTA-ORDER` 需總管／客戶判定**。

- **DEC-127 小型 presentation correction 補記（2026-11-03；append；現行接手點仍以本檔最末 Safe Handoff 表為準，本補記更新其中三格）**：
  - **已完成**（見 PROJECT_STATE §57、BACKLOG §5.1.24 DEC-127 補、Checklist §18、DECISIONS DEC-127）：市場更新 CTA 依 frozen contract 移到今日結論之前（`NUI2-MARKET-REFRESH-CTA-ORDER` fixed）；W-4 收斂為 accepted／implemented（`NUI2-TARGET-W4-RED-ON-UNAVAILABLE`）；手機底部導覽餘裕 2.5px→42px（A＋B，不縮字不刪資訊；`NUI2-MAIN-RISK-NAV-MARGIN` mitigated）。證據 `docs/vnext/newui2_batch3b/`（1.59.2 與 1.56.0 各 70/70）。
  - ~~**待客戶裁示**：`NUI2-TARGET-W4-RED-ON-UNAVAILABLE`、`NUI2-MARKET-REFRESH-CTA-ORDER` 需總管／客戶判定~~ → **已裁示，無即時待裁題**（其餘單組解讀 `NUI2-COLD-MAIN-RISK-READING`、`NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW`、`NUI2-CONCLUSION-REAL-FEED` 仍待覆核；有意識的更新，不是漏刪；決策者 客戶〔DEC-127〕）。
  - **下一個唯一安全工作**：總管複驗本批（獨立 QA；重點：`tests/test_ui2_batch3.py` §9、`tests/ui2_viewport/measure_viewport.py` 三條新判定與 `scroll_end_bottom` 量測修正、`git diff --name-only origin/main -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 與 `shared`（非 `ui2_contract`）為空、`docs/vnext/newui2_batch3b/mobile_p4_market_*.png` 目視）。通過後下一批待客戶指示（候選仍為 💼 持股頁第一屏；動作欄仍待 Aggregator）。
  - **仍禁止（不變）**：System Action Aggregator／Risk Cap runtime／Action Authority／Decision Digest／OneBrain／real-data wiring／真 OAuth／Sheet 寫入／LINE／切 production default／新公式／門檻／source／刪 Old UI 與 Legacy New UI／UI2 人名字樣（§28）；自行切換 Model／Effort。
  - **仍未驗（不得宣稱已驗）**：iOS safe-area、Safari／Firefox／真機／螢幕閱讀器、真資料字串長度（BACKLOG `NUI2-NAV-SAFEAREA-IOS-UNVERIFIED`／`NUI2-VIEWPORT-NON-CHROMIUM-UNVERIFIED`／`NUI2-VIEWPORT-FAKE-ONLY`）。

- **Safe Handoff（2026-11-03 New UI2 NUI2-REAL-FEED A 批：A1 mapping／A2 最小 read-only real feed／A3 real-data shadow acceptance；~~現行~~ **歷史快照**〔現行接手點已是本檔最末 DEC-128 Safe Handoff；有意識的更新，不是漏刪〕；實作組單組、待總管複驗）**（SESSION_CONTINUITY C1 欄位；決策者 客戶 (11)；上方 Batch 3／DEC-127 段內容仍有效）：

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`ade8181e`（#1002）；分支 `ccr-a0b4e085-ijdaio`；本批由實作組 commit；~~（**未 push、未開 PR**；push／PR 由總管）~~ ~~**`70c4969b` 已 push 至遠端分支、待開 PR**；兩組獨立 QA（無 P0）的修正為同分支另一 commit（未 push）~~ **已 push 至 `origin/ccr-a0b4e085-ijdaio`、待開 PR**（最新 commit 以 `git log origin/ccr-a0b4e085-ijdaio` 為準；本檔不寫死 commit 推送狀態）（📌 2026-11-03 複驗後更新；有意識的更新，不是漏刪；決策者 AI 總管〔依獨立複驗〕；原文刪除線保留）。cron 會推進 main tip，以當下 `git fetch` 為準。 |
| current Stage／exact safe stopping point | **NUI2-REAL-FEED A 批實作完成（待總管複驗＋獨立 QA＋客戶驗收）**。Real-data Preview（Preview 控制「資料來源」切換；**預設仍 FAKE**；非 production default）**只接 2 個事實**：台股加權指數、市場位階（三處＋L2 同一次呼叫）。其餘欄位 ⬜＋原因；Risk Cap 恆 `⬜ 無法判定`；動作欄恆待 Aggregator；💼／👤 全 capability（C 擋）。 |
| Fake→Real 邊界 | Existing canonical services（`market_twii_view_service.get_twii_trend_view`、`allocation_service.get_macro_regime(strict=True, require_valid_risk_cap=True)`）→ `src/services/ui2/real_feed.py`（唯一 I/O；G2F）→ `real_canonical.py`（純）→ 既有 VM builder → `src/ui2`。詳 `docs/vnext/NEWUI2_REAL_FEED_MAPPING_2026-11-03.md` §2。 |
| 仍缺（為什麼是 ⬜） | 市場核心事實（16 燈 readiness、五桶、VIX／US10Y／DXY、危險度、主要風險、結論子句）只存在 🚀 更新後的 session 且編排住在 Legacy UI 層（需 PORT；Preview 🚀＝SG-01）；利差／PMI／候選因子無 canonical 定義（SG-02～04）；💼／👤 需 OAuth／Sheet（C）；OneBrain／Digest（Stage F／G）。位階在現行正式規則下恆 ⬜（`BREADTH_PROXY_SCORING_ENABLED=False`＋Preview 不跑更新鏈）。 |
| 待客戶裁示 | **無即時待裁題**。Stop Gate 候選（本批未觸發）登記於 mapping §6／BACKLOG §5.1.25；需客戶時才送：SG-01 Preview 🚀 是否觸發更新鏈（推薦維持冷啟動）、SG-02 利差定義、SG-03 PMI／景氣、SG-04 候選因子。可推翻的內部判準：`is_stale=None`→Stale、位階 L1 短句＋L2 完整說明。 |
| known limitations／blockers | shadow ≠ Migration Contract C5；Preview Cloud 狀態檔存在性未驗（R2）；錯誤字串未經 scrub（UI2 守衛擋 `secrets` 識別字）；手機市場頁餘裕 27.8px（薄）；真值為量測日快照；iOS／Safari／真機未測；兩份盤點與整合皆單組。 |
| **下一個唯一安全工作** | 總管複驗本批（獨立 QA；重點：`tests/test_ui2_real_feed.py` no-write／跨頁／strict 端到端、`tests/test_ui2_guards.py` G2F／G9 teeth、mapping §1 差異裁定、`git diff --name-only origin/main -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 為空、`docs/vnext/newui2_realfeed/mobile_*.png` 目視）。通過後下一批待客戶指示；**候選**＝PORT 批（`NUI2-PORT-READINESS-L3` 等；但 Preview 仍受 SG-01 限制恆冷）或 session-free 小項（`NUI2-REALFEED-NEXT-SESSIONFREE`）。 |
| 仍禁 | ⛔ Aggregator／Risk Cap 規則與數值啟用／Action Authority／Digest／OneBrain runtime／LINE production／OAuth write path／Sheet write／portfolio／watchlist／strategy 寫入／production default 切換／刪 Old UI 與 Legacy New UI／新公式／新門檻／新 source／AI 產生 canonical data；⛔ UI2 呼叫 `refresh_macro_now`／`get_allocation`／`get_account`／`build_login_url`／`get_holdings`；⛔ 整包傳 `st.session_state`；⛔ 用 `cl_ts` 頂替位階 as_of；⛔ 宣稱 C5 通過；⛔ 自行切換 Model／Effort。 |
| required Model×Effort for resume | 複驗＝Opus 5.5＋High（資料語意／real-data mapping）；純 presentation 才可 Sonnet 5.5＋Medium。 |
| 正式文件索引 | mapping `docs/vnext/NEWUI2_REAL_FEED_MAPPING_2026-11-03.md`；待辦 `docs/BACKLOG.md` §5.1.25（並更新 `NUI2-REAL-FEED` 列）；狀態 `docs/PROJECT_STATE.md` §58；驗收 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §19；債務 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §10；證據 `docs/vnext/newui2_realfeed/`；重跑 `python -m tests.ui2_viewport.measure_viewport --feed real --shots all --out <dir>`。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Rule＝無；新 Decision＝無（無新客戶裁示）；Audit finding／Limitation／Backlog／Migration debt／Acceptance item 已寫入上列正式文件（落盤以總管 push 為準）。 |

- **NUI2-REAL-FEED A 批 QA 修正補記（2026-11-03；append；現行接手點仍以上方 Safe Handoff 表為準，本補記更新其中三格）**：
  - **已完成**：兩組獨立 QA（`70c4969b`，無 P0）必修 1～5 與 P3 6～10（見 mapping §11、PROJECT_STATE §58 補、BACKLOG §5.1.25 末、Audit §19 第 10 項）。`NUI2-REALFEED-ERROR-SCRUB` closed。
  - **下一個唯一安全工作**：總管複驗 QA 修正 commit → push → 開 PR（含兩個 commit）→ CI。重點：白名單不變量 §9、錯誤字串 §10、G2F／G9 新 teeth、契約違反讀取期隔離（可推翻判準 `NUI2-REALFEED-CONTRACT-ISOLATION-RULE`）。
  - **仍未驗**：Preview Cloud 狀態檔（R2）；import 期 eager 鏈連 proxy（FAKE 亦同，`NUI2-SERVICES-INIT-EAGER`）；ROOT 外檔案寫入監看（`NUI2-REALFEED-FINGERPRINT-SCOPE`）；iOS／Safari／真機。
- **獨立複驗最後一輪補記（2026-11-03；append）**：複驗（`756ed846`）無 P0／P1；P2-1／P2-3／P3-2／P3-4 已修（mapping §12、PROJECT_STATE §58 補、Audit §19 第 11 項）。依 `PROJECT_RULES.md` §29 不再擴充靜態守衛，已知限制登記 `NUI2-GUARD-STATIC-LIMITS`。**下一個唯一安全工作**：總管複驗本輪 → push → 開 PR → CI。


- **Safe Handoff（2026-11-03 Presentation Compression ≠ Information Loss／DEC-128 落盤＋Active Rule Supersede Cleanup；現行；實作組單組、待總管複驗）**

> ⛔ **新 session 先讀**：`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`＋`docs/DECISIONS.md` DEC-128，再讀本表。**禁止依舊 Wireframes／Freeze／Presentation Contract 內的 L2／L3 expander（`▸ 為什麼（L2）`／`▸ 指標明細（16 項）（L3）`／`▸ 原始資料表／工程診斷（L3）` 等）施工**——它們已標 `SUPERSEDED / HISTORICAL — NOT ACTIVE`。

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`74435cab`（#1003）；分支 `ccr-a0b4e085-ijdaio`；本批由實作組 commit（**未 push、未開 PR**；push／PR 由總管）。cron 會推進 tip，以當下 `git fetch` 為準。 |
| current Stage／exact safe stopping point | **DEC-128＋Active Contract＋Supersede Cleanup 已落盤（docs＋`tests/test_ui2_active_contract_docs.py`；待總管複驗＋獨立稽核）**。**UI 程式與既有測試尚未改**：現行 Preview 仍有舊 L2／L3 expander 等（implementation deviation，見 Active Contract §9）。 |
| 待客戶裁示／確認 | **無即時 Gate**。~~PROVISIONAL 待客戶覆核（可推翻）：(a) 資料健康度 Level 1 符號為面內別名；(b) 稽核面／選股條件與查看全部／指標危險度指路／一行資料狀態入口；(c) Preview 控制 `?ui2_dev=1`。~~ 📌 **(a)(b)(c) 已由客戶 2026-11-03 (15)／DEC-130 升為正式 Active**（(a) 有條件同意：Data State 五態與 Capability 兩軸分離）；Re-open 格式 `Re-open DEC-128 (x)：改為 …` 仍可用於日後推翻。 |
| known limitations／blockers | 取代清單單組、未經第二組獨立稽核；AppTest query_params 於 1.56／1.59 未驗；資料健康度欄位 `retrieved_at`／`source health`／`proxy／estimated` canonical 多半缺（`NUI2-DATA-HEALTH-FIELD-GAPS`）；Digest 補 data health 區塊需另案 Opus High Gate（`NUI2-DIGEST-DATAHEALTH-XREF`）。 |
| **下一個唯一安全工作** | ① 總管複驗本批（派**獨立一組**做 `NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT`：grep 全 repo 找仍描述舊 L2／L3 為現行規格的殘留；反向掃描豁免句）→ push → 開 PR → CI。② 之後依 BACKLOG §5.1.26 的 UI correction 批（建議序 P1→P3→P6→P2→P4→P5；每批 ≤3 項；新版面先出文字線框）。 |
| required Model×Effort for resume | **P1／P2／P3／P4／P6 的純 presentation＝Sonnet 5.5＋Medium**；**P5（💼 第一屏，涉 Risk Cap／動作呈現語意）與圖表接真資料、資料健康度新增欄位、Digest data health 區塊＝Opus 5.5＋High**。 |
| 正式文件索引 | DEC-128（`docs/DECISIONS.md`）；`PROJECT_RULES.md` 第 30 節；Active Contract `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`；Supersede Map S21～S35；待辦 `docs/BACKLOG.md` §5.1.26；狀態 `docs/PROJECT_STATE.md` §59；驗收 Audit Checklist §20（**未自勾**）；測試 `tests/test_ui2_active_contract_docs.py`。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Decision＝DEC-128；新 Rule＝第 30 節；Audit finding／Limitation／Backlog／Migration debt／Acceptance item 已寫入上列 GitHub 文件。 |
| DEC-129 追加（客戶 (14)） | 桌機左側 Account Area（BACKLOG P7；`NUI2-AUTH-CONTRACT-GATE` 屬 Opus 5.5＋High）；舊斷言 5 處已改寫、`tests/test_ui2_contract_teeth_pending.py` 的 7 個 **strict xfail**：UI 批修好時它們會 XPASS 轉紅，**必須移除對應 xfail**（不得 skip）。 |
| 禁止事項（摘要） | ⛔ 依舊 L2／L3 expander 施工；⛔ 為配合現行 UI 改 Active Contract；⛔ 刪 canonical／VM `sections`／RuleIDs／provenance 等（UI 移除 ≠ 刪資料）；⛔ 用 xfail／skip 隱藏仍斷言舊 presentation 的測試；⛔ 降低資料／語意安全守衛；⛔ 改 Decision Digest schema／Risk Cap／System Action／新資料 contract／公式／門檻／source；⛔ OneBrain／Digest runtime；⛔ 切 production default；⛔ 刪 Old UI／Legacy New UI。 |

- **獨立稽核（`ca6209c8`）增補補記（2026-11-03；append）**：P2／P3 已修（見 PROJECT_STATE §59 末條、DEC-128 §七、BACKLOG §5.1.26 `NUI2-COMMENT-DOCSTRING-SYNC`）；現行 Safe Handoff 表不變（上一個 DEC-128 Safe Handoff 表）。**下一個唯一安全工作**不變：總管複驗→push→PR→CI，之後 UI correction 批。

- **DEC-130 補記（2026-11-03；append；現行 Safe Handoff 表不變，僅更新其「待客戶裁示」格）**：客戶 (15) 覆核 PROVISIONAL (a)(b)(c) 全部升 Active（(a) 有條件同意：**Data State 只有五態；`⬜ 尚未接線` 是 Capability 軸、不是 Data State；同列拆 `狀態(Data State)`／`接線(Capability)` 兩欄**；(b) 稽核面預設收合、🎯 使用者功能維持精簡不做資料牆；(c) `?ui2_dev=1` 開發面、**不得與 auth state 混用、不能當登入證據**）。落盤：DEC-130、Active Contract §5.1、PROJECT_STATE §60、Audit Checklist §21、新守衛（`check_axis_separation`／`check_ui2_dev_not_auth`）與 strict xfail `T_new_8`（P6）／`T_new_9`（P1）。**下一個唯一安全工作不變**（獨立複驗 `NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT` 客戶明示後補、不阻擋；UI correction 依 P1～P7，純 presentation＝Sonnet 5.5＋Medium，碰 auth contract／Digest schema／Risk Cap／System Action／新 canonical data contract 即 STOP → Opus 5.5＋High）。

- **Safe Handoff（2026-11-03 New UI2 UI Correction P1：Preview 控制 → `?ui2_dev=1`／去工程字樣與題號／標題與過時註解同步；現行；實作組單組、待總管複驗）**（SESSION_CONTINUITY C1 欄位；決策者 客戶 (16)；上方 DEC-128／DEC-130 Safe Handoff 的內容仍有效，本表更新其「下一個唯一安全工作」與「現況」）

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 基準 `origin/main`＝`13632c1e`（#1005 DEC-130 已含）；分支 `ccr-a0b4e085-ijdaio`；本批由實作組 commit（**未 push、未開 PR**；push／PR 由總管）。cron 會推進 tip，以當下 `git fetch` 為準。 |
| current Stage／exact safe stopping point | **P1 完成（待總管複驗＋獨立 QA＋客戶驗收）**：Preview 控制只在 `?ui2_dev=1` 開發面；四頁使用者畫面無具名工程詞彙／題號／重複標籤；標題外顯「（L2）」「（L3）」拿掉；`NUI2-COMMENT-DOCSTRING-SYNC` 結案；`T_new_2`／`T_new_5`／`T_new_9` 畢業。**舊 L2／L3 摺疊區塊仍在（P3 才移除）；P2／P3／P4／P5／P6／P7 未動。** |
| 待客戶裁示 | **無即時 Gate**。需客戶知悉：新使用者文案措辭為實作組擬稿（`NUI2-P1-DETAIL-COPY-REVIEW`）；L0 位階說明因含 DEC 編號／檔名而在 Human UI 不畫、只留一句原因（`NUI2-P1-L0-EXPLAIN-WITHHELD`，P6 決定完整說明去處）。撰寫組暫定四項（Level 1／2 預設展開或收合、Level 3 遮罩嚴於客戶原文、`⛔` 顏色、🎯 跨季趨勢是否保留）**維持 Pending**，未升格。 |
| known limitations／blockers | Cloud 上 Deploy／⋮ 隱藏未驗；Safari／Firefox／iOS／真機／螢幕閱讀器未測；詞彙掃描非窮舉語意稽核；單組、未經獨立 QA；紅色錯誤句仍含例外型別名（`NUI2-P1-ERROR-TYPE-NAMES`）；🎯 Real 查詢摘要重複（`NUI2-P1-REAL-LOOKUP-SUMMARY-DUP`）。詳見 BACKLOG §5.1.26「P1 完成補記」。 |
| **下一個唯一安全工作** | ① 總管複驗本批（獨立 QA；重點：`tests/test_ui2_p1_human_text.py` 詞彙清單與 teeth、`html.shown()` 只放行 L0 常數的斷言、`check_ui2_dev_not_auth` 與 T_new_9、`git diff --name-only origin/main -- app.py requirements.txt tools scripts .github src/ui src/ui_v2 src/data src/compute` 為空且 `shared` 只動 `ui2_contract`、`docs/vnext/newui2_p1/` 截圖目視）→ push → 開 PR → CI。② 之後依 BACKLOG §5.1.26 建議序下一批＝**P3**（移除各頁 L2／L3 expander＋測試同步；**移除前須在 PR 證明 VM `sections`／canonical／L0 常數逐字未動 [T-new-4]；T_new_1／1b 屆時移除 xfail**）；P2 為替代（OneBrain 位置＋Primary 圖 SPEC placeholder）。 |
| required Model×Effort for resume | P3／P2／P4／P6 純 presentation＝Sonnet 5.5＋Medium；P5（涉 Risk Cap／System Action 呈現語意）、圖表接真資料、資料健康度新增欄位、Digest data health＝Opus 5.5＋High。 |
| 正式文件索引 | 待辦 `docs/BACKLOG.md` §5.1.26「P1 完成補記」；狀態 `docs/PROJECT_STATE.md` §61；驗收 `docs/vnext/NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md` §22（**未自勾**）；規格 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`；證據 `docs/vnext/newui2_p1/`；重跑 `python -m tests.ui2_viewport.measure_viewport --out <dir> [--feed real] [--python /tmp/v156/bin/python]`（腳本自動以 `?ui2_dev=1` 開頁）。 |
| #1006 施工附件 | `de5f272e`（docs-only）已合併：`docs/vnext/NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`＝Active Contract 的人類可讀施工附件（非第二套 SSOT）；下一批施工時**與 Active Contract 並讀**。CI 綠／獨立 QA 結論（P1-1 以 S1 勘誤；S2～S11 已套用於 `aaa9ea30`）為總管轉達。附件未複述的細節（W-9／W-2／W-5／W-6／W-8／冷啟動灰色說明／DEC-081・DEC-117 Q6 逐字約束／👤 E13～E17）仍以 Active Contract＋Wireframes 未被取代部分為準；附件 §8.3 P7 排序以 BACKLOG 為準；§3.1 vs Wireframes §2.1 風險順序不一致待 P2 前判定（BACKLOG §5.1.26 三個新 ID）。 |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Decision＝無；新 Rule＝無；Audit finding／Limitation／Backlog（5 個新 ID）／Acceptance item 已寫入上列 GitHub 正式文件（落盤以總管 commit／push 為準）。 |
| 仍禁止（不變） | ⛔ 依舊 L2／L3 expander 施工；⛔ 刪 canonical／VM `sections`／RuleIDs／provenance（UI 移除 ≠ 刪資料）；⛔ 用 xfail／skip 隱藏仍斷言舊 presentation 的測試；⛔ 降低資料／語意安全守衛；⛔ 改 auth／OAuth 本體、Decision Digest schema、Risk Cap、System Action、新資料 contract／公式／門檻／source；⛔ 把 `ui2_dev`（或任何 URL／query）當登入／授權證據；⛔ OneBrain／Digest runtime；⛔ 切 production default；⛔ 刪 Old UI／Legacy New UI；⛔ 把 `.streamlit/config.toml` 改成隱藏工具列（會影響 Legacy app；cutover Gate）；⛔ 自行切換 Model／Effort；⛔ 擴張至 P2～P7（每批 ≤3 項）。 |

- **P1 QA 修正補記（2026-11-03；append；現行 Safe Handoff 表不變，僅更新其「known limitations」與驗證）**：兩組獨立 QA（無 P0／P1）之 P2／P3 已修或登記（BACKLOG §5.1.26「P1 QA 修正補記」、PROJECT_STATE §61 末條）：三軸文案、錯誤型別名不上畫面（`NUI2-P1-ERROR-TYPE-NAMES` 結案）、FAKE microtag／詞彙擴充、雙箭頭、來源 chip 換行、`REGIME_SEE_WHY` 前提測試、`shown()` 警告；`NUI2-P1-REAL-LOOKUP-SUMMARY-DUP` 查證為 P1 前既有。**下一個唯一安全工作不變**（總管複驗→push→PR→CI；之後 P3）。`NUI2-P1-L0-EXPLAIN-WITHHELD` 維持 P6 決定；撰寫組暫定四項維持 Pending。

- **#1007 記錄與 Safe Handoff 更新（2026-11-04；docs-only；append；docs 組單組、待總管複驗）**：PR #1007（ChatGPT 撰寫，docs-only 1 檔 `docs/vnext/NEWUI2_UI_DATA_EVIDENCE_MAPPING_PLAN_2026-11-04.md`）經總管獨立 QA（無 P0；1 個 P1＝台股歷史主圖／MA 事實錯誤；9 項 P2）以 12 項最小文字勘誤（`c4b31a63`）修正，CI 綠，squash merge `6cb588d7`。**不是新客戶 Decision、不是 Real Feed 授權、不是施工授權**；只有 TWII 最新收盤與 Regime 位階是已接 Real Feed。未驗限制：QA 未執行 service runtime 驗證、未窮舉 caller。勘誤時發現舊 mapping H3＝「目前曝險」非「建議持股水位」（新列編號「—」）。

- **Safe Handoff（2026-11-04 #1007 記錄＋下一批候選；現行；docs 組單組、待總管複驗）**（決策者 客戶；本表**取代**上方 P1 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 分支 `ccr-a0b4e085-ijdaio`（含 P1 程式、#1006 `de5f272e`、#1007 `6cb588d7` 的 merge）；P1 PR 尚待總管複驗→push→PR→CI（以 GitHub 實況為準） |
| current Stage／exact safe stopping point | P1 完成（待複驗／獨立 QA／客戶驗收）；#1007 計畫已合併為**接線規劃附件**（非授權）；P2～P7 未動 |
| 待客戶裁示 | **從下方候選 A／B／C 中選一批**（或指定其他批次或否決）；撰寫組暫定四項（Level 1／2 預設展開或收合、Level 3 遮罩嚴於客戶原文、`⛔` 顏色、🎯 跨季趨勢是否保留）**維持 Pending**，未升格 |
| known limitations／blockers | 同 P1 表；另：#1007 計畫未經 runtime 驗證、未窮舉 caller；`NUI2-PLAN1007-P3-T1B-TENSION`（P3 的「VM sections 不動」與 T_new_1b 字面衝突）待處置；`NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER` 須在 P2 前判定；`NUI2-AUTH-CONTRACT-GATE` 未通過 |
| **下一個唯一安全工作** | **P1 PR 合併後，待客戶從 BACKLOG §5.1.26 末「下一批候選（供客戶選擇；非授權）」A（P3 移除 L2／L3 expander）／B（P2①② OneBrain 位置＋主圖空槽 SPEC）／C（P7 桌機 Account Area 殼，須先出文字線框）中選一批。客戶未選定前不動工、不替客戶選。** 選定後：總管先處置該批前置（A＝T-new-1b 張力；B＝風險順序不一致；C＝文字線框），再派工；每批 ≤3 項、獨立 QA |
| required Model×Effort for resume | A／B／C 純 presentation＝Sonnet 5.5＋Medium；接真資料、改 VM schema／`level` 語意、auth 狀態、Risk Cap／System Action、資料健康度新增欄位＝STOP → Opus 5.5＋High／Gate |
| 正式文件索引 | 候選與新 ID：`docs/BACKLOG.md` §5.1.26 末「#1007 記錄與下一批候選」；狀態 `docs/PROJECT_STATE.md` §61 末條；計畫 `docs/vnext/NEWUI2_UI_DATA_EVIDENCE_MAPPING_PLAN_2026-11-04.md`；施工附件 `docs/vnext/NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`；規格 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`；驗收 Audit Checklist §22（**未自勾**） |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Decision＝無；新 Rule＝無；Backlog＝3 個新 ID（`NUI2-PLAN1007-CAPMAP-UNCOVERED`／`-METADATA-NO-L3`／`-P3-T1B-TENSION`）已寫入 BACKLOG；Audit Checklist 無新自勾項 |
| 仍禁止（不變） | 同上方 P1 表「仍禁止」全部維持（⛔ 依舊 L2／L3 expander 施工；⛔ 刪 canonical／VM `sections`／RuleIDs／provenance；⛔ 以 xfail／skip 隱藏舊測試；⛔ 降低守衛；⛔ 改 auth／Digest schema／Risk Cap／System Action／新 contract／公式／門檻／source；⛔ `ui2_dev`／URL 當登入證據；⛔ OneBrain／Digest runtime；⛔ 切 production default；⛔ 刪 Old UI／Legacy；⛔ 改 `.streamlit/config.toml`；⛔ 自行切換 Model／Effort；⛔ 一批超過 3 項）；另：⛔ 把 #1007 計畫當 Real Feed 授權；⛔ 替客戶選定候選 |

- **Safe Handoff（2026-11-03 P3 完成；現行；實作組單組、待獨立 QA）**（決策者 客戶；本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位（C1） | 內容 |
|---|---|
| current Stage／exact safe stopping point | P3 已實作並 commit（待獨立 QA／push／PR／CI）；P2／P6／P7 未動 |
| 已做 | DEC-131：A2；T_new_1b 規格錯誤修正；四頁 Human UI 不渲染 L2／L3 evidence expander（保留 🎯 選股條件、👤 Digest／Registry 稽核入口）；evidence-preservation baseline；strict xfail 10→4；L0 位階完整說明過渡期限制已記錄 |
| **下一個唯一安全工作** | P3 PR 合併後，**待客戶從 P2（OneBrain 位置＋主圖槽＋SPEC 行）／P6（資料健康度；須先出文字線框）／P7（桌機 Account Area 殼；須先出文字線框）選一批**；客戶未選定不動工、不替客戶選。每批 ≤3 項、獨立 QA |
| 過渡期限制 | 📊 位階完整說明 Human UI 不渲染（只見 `REGIME_SEE_WHY`）；~~完整說明留 VM／Digest~~ 📌 QA 更正（2026-11-04；過度宣稱已更正，有意識的更正，不是漏刪；決策者 AI 總管〔QA 修正〕）：**保留於 VM**（`regime_arbiter.*_EXPLAIN` 逐字常數與 VM `why` 等 sections）；**Decision Digest 是否涵蓋未驗**（實測 Digest builder 不含位階完整說明、指標明細、lookup 基本面／估值；`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY`），未來 OneBrain 批須先核對 Digest 缺欄，P6 承接（`NUI2-P1-L0-EXPLAIN-WITHHELD`） |
| 待客戶判斷（非阻塞） | `NUI2-P3-FRESH-SYSINFO-HIDDEN`、`NUI2-P3-FULL-TABLE-HIDDEN`；撰寫組暫定四項維持 Pending |
| known limitations | Digest 內容是否涵蓋全部 UI evidence 未驗；固定 snapshot 僅 AppTest；Chromium 單瀏覽器；Safari／真機／Cloud 未驗 |
| 正式文件索引 | `docs/DECISIONS.md` DEC-131；`docs/BACKLOG.md` §5.1.26「P3 完成補記」；`docs/PROJECT_STATE.md` §62；Audit Checklist §23（**未自勾**）；證據 `docs/vnext/newui2_p3/` |
| 仍禁止（不變） | 同上方「仍禁止」全部維持；另 ⛔ 刪 VM sections／canonical；⛔ 以 skip／xfail 隱藏；⛔ 改 Digest schema／Risk Cap／System Action／OAuth／資料層 |
- **P3 QA 修正補記（2026-11-04；append；上方 P3 Safe Handoff 表的「下一個唯一安全工作」不變）**：內文雜湊指紋＋baseline sha256 釘值（重產流程見 BACKLOG）、RuleID 現況鎖定、Digest 過度宣稱已更正（過渡期＝保留於 VM；Digest 涵蓋未驗）、`_evaluate_p3` 缺鍵判紅。新 ID：`NUI2-P3-CONDITIONS-TITLE-PAREN`、`NUI2-P3-DIGEST-DYNAMIC-IMPORT-BLIND`。


- **Safe Handoff（2026-11-04 DEC-132：兩灰區裁定落盤＋P2 文字線框交付；現行；docs 組單組、待總管複驗）**（決策者 客戶；本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位（C1） | 內容 |
|---|---|
| live GitHub state | 分支 `ccr-a0b4e085-ijdaio`，基準 `origin/main` `cac19304`（#1009 P3 已合併）；本批 docs-only commit 未 push、未開 PR（push／PR 由總管）；以當下 `git fetch` 為準 |
| current Stage／exact safe stopping point | DEC-132 已落盤；P2 文字線框 `docs/vnext/NEWUI2_P2_TEXT_WIREFRAME_2026-11-04.md` 已交付，**待客戶驗收**；P2 程式**未動**；P6／P7 未動 |
| 待客戶裁示 | 驗收 P2 線框（含一併確認排序結論：以 Wireframes／DEC-122 Q3=A／DEC-127 為準，單組判斷）；**3 點**：G-1 空槽高度（推薦 A 內容高度）、G-2 SPEC 欄位（推薦 B 省略頻率欄；手寫「日頻」須明示同意）、G-3 手機指標卡下移（推薦 A 接受；施工須手機 stale／unavailable 導覽餘裕 ≥160px，不達停手回報） |
| **下一個唯一安全工作** | **客戶驗收 P2 文字線框。驗收通過前不得實作**；通過後才由總管派 P2 施工（Sonnet 5.5＋Medium，範圍僅 ①OneBrain 位置 ②台股 Primary 誠實空槽＋SPEC；驗收依線框 §F） |
| Pending／設計候選清單（同步） | 撰寫組暫定三項**仍 Pending**：資料健康度 Level 1／2 預設展開或收合、Level 3 遮罩嚴於客戶原文、`⛔ 來源不可用` 顏色。「🎯 跨季趨勢使用者功能」＝**設計候選**（客戶 (18)：暫不恢復舊 L3 expander；資料來源／EPS 口徑／版型另行驗證）——**不是核准功能**。👤 Data Freshness／System Information＝客戶裁示維持隱藏，由 P6 承接 |
| known limitations／blockers | Digest evidence coverage 缺口維持登記（`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY`；**VM 保存≠Digest 已有**，不得宣稱 OneBrain 可讀完整資料）；線框無 px 實測；單組撰寫；`get_twii_trend_view(n)` 序列與 MA 本批不接（`NUI2-TWII-TWO-PATHS` 待擇一） |
| required Model×Effort for resume | P2 施工＝Sonnet 5.5＋Medium；若需歷史序列／MA／改 VM schema／空槽顯示非 `⬜ 尚未提供` 的數值＝STOP → Opus 5.5＋High／Gate |
| 正式文件索引 | `docs/DECISIONS.md` DEC-132；`docs/vnext/NEWUI2_P2_TEXT_WIREFRAME_2026-11-04.md`；`docs/BACKLOG.md` §5.1.26「DEC-132 落盤與 P2…補記」；`docs/PROJECT_STATE.md` §63；Audit Checklist §24（**未自勾**） |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Decision＝DEC-132；新 Rule＝文件措辭規則（DEC-132 §三）；Backlog 既有 ID 更新；Audit §24 新節 |
| 仍禁止（不變） | 同上方各 Safe Handoff「仍禁止」全部維持；另 ⛔ 未經客戶驗收線框即實作 P2；⛔ 歷史序列／MA／假走勢線；⛔ 把設計候選當核准功能；⛔ 宣稱 OneBrain 可讀完整資料；⛔ 改 Risk Cap／System Action／Digest schema／OAuth |


- **Safe Handoff（2026-11-04 DEC-133：P2 施工完成；現行；施工組單組、待獨立 QA）**（決策者 客戶；本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位（C1） | 內容 |
|---|---|
| current Stage／exact safe stopping point | P2 已實作並 commit（待獨立 QA／push／PR／CI）；P6／P7 未動 |
| 已做 | DEC-133：客戶 (19) 逐字落盤；OneBrain Outlook 移至核准位置；台股 Primary 空槽＋SPEC 行（`SPEC｜最新收盤參考｜<來源>｜資料日 <as_of>｜缺值不補`，省略頻率欄）；Active Contract §3.1 最小勘誤；T_new_6 畢業（strict xfail 4→3）；viewport 判定器新增順序與導覽餘裕 ≥160px 檢查 |
| **下一個唯一安全工作** | P2 PR 合併後，**待客戶從 P6（資料健康度；須先出文字線框）／P7（桌機 Account Area 殼；須先出文字線框）選一批**；客戶未選定不動工、不替客戶選。每批 ≤3 項、獨立 QA |
| Pending／設計候選清單（同步） | 撰寫組暫定三項**仍 Pending**：資料健康度 Level 1／2 預設展開或收合、Level 3 遮罩嚴於客戶原文、`⛔ 來源不可用` 顏色；「🎯 跨季趨勢使用者功能」＝**設計候選**（非核准功能）；歷史序列／MA／`NUI2-TWII-TWO-PATHS` 待擇一（接線批，須客戶授權、STOP→Opus 5.5＋High／Gate）；👤 Data Freshness／System Information 由 P6 承接 |
| known limitations／blockers | 手機 stale／unavailable 導覽餘裕僅 162.5px（門檻 160px）：**任何會增高手機首屏上方的新元素須先停手回報**；手機指標卡在第一屏下方（G-3 已接受）；SPEC 只引用 TWII 最新收盤來源／資料日，**不代表歷史序列已接**；OneBrain 仍 `⬜ 尚未提供`（Digest 涵蓋未驗，`NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY` 維持 open）；Chromium 單瀏覽器，Safari／真機／Cloud 未驗 |
| required Model×Effort for resume | P6／P7 純 presentation＝Sonnet 5.5＋Medium；接真資料、改 VM schema／`level` 語意、auth 狀態、Risk Cap／System Action、資料健康度新增欄位＝STOP → Opus 5.5＋High／Gate |
| 正式文件索引 | `docs/DECISIONS.md` DEC-133；`docs/BACKLOG.md` §5.1.26「P2 完成補記」；`docs/PROJECT_STATE.md` §64；Audit Checklist §25（**未自勾**）；線框 `docs/vnext/NEWUI2_P2_TEXT_WIREFRAME_2026-11-04.md`（已通過）；證據 `docs/vnext/newui2_p2/` |
| 永久收尾 Gate | 已檢查（`PROJECT_RULES.md` 第 27 節）：新 Decision＝DEC-133；新 Rule＝無；Backlog＝既有 ID 結案＋限制記錄；Audit §25 新節 |
| 仍禁止（不變） | 同上方各 Safe Handoff「仍禁止」全部維持；另 ⛔ 歷史序列／MA／假走勢線；⛔ 空槽顯示非 `⬜ 尚未提供` 的數值；⛔ SPEC 寫「日頻」或未標「最新收盤參考」；⛔ 把設計候選當核准功能；⛔ 宣稱主圖已有歷史資料或 OneBrain 可讀完整資料；⛔ 改 Risk Cap／System Action／Digest schema／OAuth；⛔ 以 skip／xfail 隱藏守衛 |

- **Safe Handoff（2026-11-04 P6／手機抽屜文字線框交付；現行；docs 組單組撰寫＋一組獨立 QA、待總管複驗）**（本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位 | 內容 |
|---|---|
| **下一個唯一安全工作** | 等 ChatGPT 獨立審查兩份線框＋客戶回答待裁示項（P6 H-11／H-12；抽屜 J-2／3／4／6／8／9／10；H-11 與 J-6 同一題）。**不得自行開 P6 或導覽（抽屜）程式批次**；客戶未核准不動工 |
| 未動 | P7（桌機 Account Area 殼）、`NUI2-AUTH-CONTRACT-GATE`（Opus 5.5＋High）均未動 |
| 正式文件索引 | `docs/vnext/NEWUI2_P6_DATA_HEALTH_TEXT_WIREFRAME_2026-11-04.md`；`docs/vnext/NEWUI2_MOBILE_DRAWER_TEXT_WIREFRAME_2026-11-04.md`；`docs/BACKLOG.md` §5.1.26 末「P6 資料健康度＋手機抽屜 文字線框登記」；`docs/PROJECT_STATE.md` §65；Audit Checklist §26（**未自勾**） |
| 未驗 | iOS／Android 真機、Streamlit Cloud Manage app、VoiceOver／TalkBack |
| 仍禁止（不變） | 同上方各 Safe Handoff「仍禁止」全部維持；另 ⛔ 把撰寫組推薦（抽屜 C 案）當客戶裁示；⛔ 宣稱客戶已核准線框 |

- **Safe Handoff（2026-11-04 抽屜施工前驗證入庫；現行；docs 組單組撰寫＋一組獨立複驗、待總管複驗）**（本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位 | 內容 |
|---|---|
| **下一個唯一安全工作** | 等 ChatGPT 審查驗證結果＋客戶／治理對「新 JS Gate」與 J-6 字樣裁示。**不得自開抽屜／P6 程式批次**；未核准不動工 |
| 未動 | P7、`NUI2-AUTH-CONTRACT-GATE`（Opus 5.5＋High）均未動；零程式碼、零測試變更；DEC 圍欄不動 |
| 正式文件索引 | `docs/vnext/NEWUI2_MOBILE_DRAWER_PREIMPLEMENTATION_VERIFICATION_2026-11-04.md`；證據 `docs/vnext/newui2_drawer_preimpl/`；`docs/BACKLOG.md` 末「手機抽屜施工前驗證入庫」；`docs/PROJECT_STATE.md` §66；Audit Checklist 未自勾 |
| 未驗 | iOS／Android 真機、Cloud Manage app、VoiceOver／TalkBack、Firefox／WebKit、Cloud CSP 對 st.html JS |
| 仍禁止（不變） | 同上方各 Safe Handoff「仍禁止」全部維持；另 ⛔ 把驗證推薦（C+JS）當客戶／治理裁示；⛔ 宣稱已解決 Manage app 遮擋；⛔ 施工 PR 只刪守衛 |

- **Safe Handoff（2026-11-04 抽屜統一施工規格／JS 安全設計／測試與驗收規格入庫；現行；docs 組單組撰寫、待獨立 QA）**（本表**取代**上方 Safe Handoff 表的「下一個唯一安全工作」格，其餘格內容仍有效）

| 欄位 | 內容 |
|---|---|
| **下一個唯一安全工作** | 等 **ChatGPT／客戶**裁示：① 新 JS Gate（`NUI2-DRAWER-NEW-JS-GATE`）；② 抽屜線框驗收；③ 本輪治理採用項是否落成 DEC；④ J 表客戶可答項（J-2／3／4／6／8／9／10；H-11 與 J-6 同一題）；⑤ 治理核准 CI 瀏覽器 lane 後由 **user 在 GitHub 設定 required check**（`NUI2-DRAWER-CI-BROWSER-LANE`）。**不得自開抽屜／P6 程式批；不得改 workflow** |
| 本輪治理採用（記錄） | inert 精準範圍、點當前頁收合、C+JS 首選候選（**正式 JS 未核准**）、J-6 採 B「⬜ 尚未提供」歸 Capability 軸、☰ top:0/left:0/44px 占既有頂部保留帶（餘裕 ≥160px，基準距線 791；52px／8px 配置不可用）。**來源＝治理方向，非客戶視覺驗收，DEC 尚未落盤** |
| 未動 | P7（桌機 Account Area 殼）、`NUI2-AUTH-CONTRACT-GATE`（Opus 5.5＋High）；零程式碼、零測試、零 workflow 變更；DEC 圍欄與 Active Contract 不動 |
| 正式文件索引 | `docs/vnext/NEWUI2_MOBILE_DRAWER_UNIFIED_BUILD_SPEC_2026-11-04.md`、`…JS_SAFETY_DESIGN_2026-11-04.md`、`…TEST_AND_ACCEPTANCE_SPEC_2026-11-04.md`；`docs/BACKLOG.md` 末「手機抽屜統一施工規格…登記」；`docs/PROJECT_STATE.md` §67；Audit Checklist §27（**未自勾**） |
| 未驗 | iOS／Android 真機、Cloud Manage app、CSP、VoiceOver／TalkBack、Firefox／WebKit、Actions runner 耗時；瀏覽器數字為研究組單組 Chromium 結果 |
| 仍禁止（不變） | 同上方各 Safe Handoff「仍禁止」全部維持；另 ⛔ 把候選 JS 當已核准或放進任何可執行檔；⛔ 把治理採用當客戶視覺驗收或 DEC；⛔ 宣稱已解決 Manage app 遮擋；⛔ 施工 PR 只刪守衛；⛔ 52px／8px ☰ 配置 |


- **Safe Handoff（2026-11-04 手機抽屜施工批；現行；實作組單組、獨立 QA 待做）**（本表**取代**上方抽屜相關 Safe Handoff 的「下一個唯一安全工作」）

| 欄位 | 內容 |
|---|---|
| **下一個唯一安全工作** | ① 獨立 QA 複驗本批 draft PR（JS 安全 Gate、守衛改寫等價性、變異）；② **user 在 GitHub 將 `ui2-browser-gate` 設為 required check**（Settings → Branches → Branch protection rules → main → Require status checks；未設定前 required **未生效**，總管停在 PR、不合併）；③ 客戶／使用者確認 390 收合／展開與 1440 截圖（`docs/vnext/newui2_drawer_impl/`）。之後才是四頁視覺施工（DEC-135／136）接手點 |
| 已完成 | 抽屜殼、JS_V4（`src/ui2/shell/drawer_js.py`）、守衛、`ui2_browser` lane、CI jobs、證據重生（見 PROJECT_STATE §68） |
| 未通過／限制 | L-1 `section.stMain` 焦點停靠、L-2、L-3、L-5、L-6、L-8；✕ 關閉鈕未加（S-14） |
| 未驗（待真機／平台） | iOS Safari、Android 真機、Streamlit Cloud（含 Manage app）、CSP、VoiceOver、TalkBack、Firefox、WebKit、不支援 inert 瀏覽器 |
| 仍禁止 | 把本批當客戶視覺驗收；改 JS 原文而不重過 Gate（雜湊會紅）；加第二處 `unsafe_allow_javascript`；讓抽屜讀 `ui2_account`／query；開 P6／P7／OAuth |

- **Safe Handoff 補註（2026-11-05；只追加）**：T09 flake＝測試等待條件問題，已修並以壓力重跑驗證（`docs/vnext/newui2_drawer_impl/T09_FLAKE_ANALYSIS.md`）；JS 呼叫改精確計數守衛（oauth_state `maybe_silent_reauth` 1＋drawer_js `render_drawer_script` 1＝src/ 內 2，相對核准清單增加 0；既有探針腳本 `tools/phase3_verify/appttest_floor156.py` 的 2 處字串引用明列）。PR #1019 仍 draft、不合併；`ui2-browser-gate` 仍待 user 設 required。


- **Safe Handoff 補註（2026-11-05；NUI2-VISUAL-BATCH1；只追加）**：draft PR `ui2/visual-batch1`（不合併）：chip 文字色對比修正＋💼 持股桌機首屏重排（W-11）；證據 `docs/vnext/newui2_visual_batch1/`。獨立 QA 待做（重點：手機 💼 版面像素不變、📊 手機 unavailable 導覽餘裕 162.5／stale 181.6 不退化、`git diff` 不含 `drawer_js.py`／`tests/test_ui2_drawer_js_guard.py`）。仍禁止：A2／A3／B／C 類、JS、資料來源、公式、Risk Cap、OneBrain、OAuth；把本批當客戶視覺驗收或 pixel parity。未驗：真機、Streamlit Cloud、iOS、Light theme、Real feed 視覺、1.56／1.59 以外版本。

## 補註（2026-11-05｜#1020 視覺完善 Batch 1 獨立 QA）
- 獨立 QA 通過（0 FAIL）、待合併（PR #1020 仍為 draft，合併由客戶決定）。局部修正、非整頁完成。
- DEC-138：維持 **Dark-only**，不新增 Light；Light 若可達且 chip 對比不合格須停手。
- **未完成（仍 open，不得關閉）**：W-11 Primary 圖／⑤ 建議持股區間／持股表／「組合名稱·資料日」行；A2 判 B 未動；P3 守衛缺口與未驗項目見 BACKLOG `NUI2-VISUAL-BATCH1`。
- 下一個安全工作：💼 完整 W-11 與 🎯 精選的線框草稿（**須先出草稿並取得裁示**才可寫 UI code）。

## 補註（2026-11-05｜💼 W-11 批 1 版面空槽，ui2/hold-w11-batch1）
- 依 DEC-141（客戶 Q1~Q8）施工：組合狀態行＋今日需處理單行、Primary／建議持股水位空槽、持股表欄名＋原因。**presentation-only，未接任何資料**。
- **W-11 未完成**：版面空槽已施工，待獨立 QA；正式資料接線（Auth／來源／Aggregator／Risk Cap）未做，也未授權。
- 新守衛與證據見 BACKLOG `NUI2-HOLD-W11-BATCH1`；`viewport_measurements*.json` 已依 source_hash 重生。Draft PR，不合併。

## 補註（2026-11-07｜P0-FWD-STORE-FAILCLOSED：總經前進式驗證帳本讀取失敗改 fail-closed）
- 舊行為：帳本存在但讀取失敗 → 當空帳本 → `append_signals` 可能覆寫整本凍結帳本。現行：丟 `LedgerReadError`，不寫入任何位元組；cron 腳本（未改動）因例外未捕捉而退出碼 1＋traceback，workflow 紅燈。檔不存在（首次建檔）與合法 0 列 parquet 仍視為空帳本。
- 守衛與證據：`tests/test_macro_fwd_test_store_fail_closed.py`；BACKLOG `P0-FWD-STORE-FAILCLOSED`。**獨立 QA 待做。**
- **未解**：寫入非原子（中途失敗可能留半檔），已列後續 BACKLOG。若 cron 因此紅燈：先人工檢查／自 git 史還原 `data_cache/macro_forward_test/signals.parquet`，**不要**刪檔讓它重建（會丟歷史）。
- 未動：Parquet 資料、Schema、日期語意、公式、Risk Cap；#1038 維持 Draft。
- 補修（2026-11-07）：空帳本判定改 `len(df)==0`，畸形表（有列零欄／None）fail-closed；見 BACKLOG `P0-FWD-STORE-FAILCLOSED`。

## 補註（2026-11-07｜P0-FWD-STORE-ATOMIC-WRITE：帳本寫入改原子）
- `append_signals` 現為「同目錄暫存檔＋fsync＋讀回驗證＋`os.replace`」；任何失敗正式檔不變、tmp 清除、丟 `LedgerWriteError`。`FAILCLOSED` 段的「寫入非原子」已由此處理。證據與突變見 BACKLOG `P0-FWD-STORE-ATOMIC-WRITE`。**獨立 QA 待做。**
- **殘留／注意**：被 SIGKILL 時可能留下 `data_cache/macro_forward_test/.signals.parquet.*.tmp`，**目前會被 publish helper 當未追蹤檔納入 data PR**（後續 BACKLOG 建議忽略 dotfile tmp）；若見到請直接刪除該 tmp，**不要**動 `signals.parquet`。並行 append 無鎖。
- 未動：Parquet 資料、Schema、日期語意、公式、Risk Cap、`scripts/*`、workflow。
- QA 回修（2026-11-07）：讀回驗證改精確比較（`check_exact=True`＋型別層，禁微小漂移）；既有帳本唯讀時於建 tmp 前拒寫（`LedgerWriteError`）。若 cron 因「型別改變」類驗證失敗而紅燈＝新列欄位型別與既有列不一致，**不要放寬驗證**，先修寫入端型別。詳見 BACKLOG `P0-FWD-STORE-ATOMIC-WRITE`。

## 2026-11-07｜GitHub 獨立治理可恢復接手點（本段優先於上方歷史 Handoff）

> **快照**：建立本文檔案時 main `76abd16039e52b90079eb5e17d88641747f00897`；主分支隨時會變，下次先重新查 SHA／Open-Draft PR head/diff／CI/QA／branches。**本補註 PR 尚未合併，不能把它當 main 完成事實。**

| 範圍 | 本次已驗事實／唯一安全接續 |
|---|---|
| 已入 main | #1041 Fail-Closed、#1042 Parquet 原子寫入、#1043 忽略孤兒 hidden `.tmp`、#1031 Research Evidence 草案、#1033 supersession/data-gap 稽核；舊 Handoff「原子寫入尚未修」「暫存檔不受 ignore」屬歷史，**不能再當最新** |
| 開放中的工程與資料 | #1044（Claude Code Python exact object-float 修復，Issue OPEN，沒有驗到對應 PR）；#1038（PIT FAIL，Draft，不得合併） |
| 本輪文件收斂 | #1045（DEC-141～145 從 Draft 逐字收斂）**已合併**（`848fd977`）；#1046（PROJECT_RULES + 兩份導航契約 2026-11-06 新五頁方向註記）**已合併**（`08bf2b68`）；〔更新註記：上述原寫「CI/QA pending」已過期〕；本 docs PR（#1047）只更新有效知識、Backlog 與本接手點 |
| 舊 Draft 未結案 | #1027 W-11 線框及三份共享治理檔；#1030 五頁藍圖／PDF／六領域研究與共有 docs；#1034 專案記憶/資料資格 docs，三份都有與新 main 的治理檔差異，須**逐檔核銷**，不可直接舊 base merge 也不可因部分遷移便關閉 |
| 正式產品方向 | 五頁（📊市場／🎯標的／💼持股／👤我的／🗂資料）＋桌手機頂部導航/Active Sheet/右上帳號/Dark-only；六領域協調 OneBrain＋全域反證，Human UI 簡潔／完整 Digest 分離；**目前 runtime 仍非五頁，正式 Layout/Auth/JS/Schema/AI 接線另待 Gate** |
| **下一個唯一安全動作（ChatGPT）** | 〔更新註記：#1045／#1046 已合併，此格前半過期〕#1047 合併 Gate 後，對 #1034 的 `PROJECT_RULES §0.4`、其餘 #1030／#1027 獨立文件逐一核銷（#1027 為 Draft，獨有文件已由 #1053 保存、可依 DEC-147 條件關閉；#1034 抽取尚未做），依 scope guard 優先五頁 Layout Gate，禁止把技術債當主線 |
| **下一個唯一安全動作（Claude Code）** | 依 Issue #1044 只改 `src/data/macro/macro_fwd_test_store.py` + targeted tests，跑必要 CI／QA，提交獨立 PR，不自行 merge；若 #1044 不可重現，只提交可驗證反證，勿憑空修改 |

**停止條件**：任何新 Layout、Risk Cap／投資公式／Source、Sheet OAuth/credential、不可逆寫入、OneBrain schema/runtime、正式資料發布 PIT 變更；及新 CI／QA 失敗、同檔競爭。每批完成→重新 GitHub Gate→推薦下一個最小安全 batch，非阻擋 P2 不自動開 Stage。建議 Claude #1044：Sonnet 5.5／High；ChatGPT Docs：Medium 與 targeted docs check，完整 required CI 仍不可跳過。

## 2026-11-07 17:10 後續更正｜#1049 已合併（優先於上一個 checkpoint；其後再被本檔最前入口更新取代，見末尾「晚間更新註記」）

- **最新已實查 main SHA**：`63d55badad8dea1b4de767afbd20d31314d46be8`（#1049 squash）；`PR #1049` 已 merged，**Issue #1044 已 closed**。上方較早快照所寫「#1044 OPEN／Claude 下一步 #1044」是當時事實，**現在已過期、不得重派**。#1049 合併後此 SHA 的 main workflow 目前未見 run，不宣稱 main CI success；#1049 原 head 的五個 PR CI jobs success。
- **當前 docs 續接**：#1045／#1046／#1047 各自 head CI success，但仍缺 repo 規定的**非作者 QA**，不得自行合併；#1048 390／1440 五頁頂部導覽**仍 Draft／僅候選方案**，CI success 不是 Visual Fidelity PASS。#1027／#1030／#1034 舊 Draft 仍需 unique docs 核銷，#1038 PIT FAIL 仍不合併。
- **風險提示**：#1048 若採雙列頂部導覽，現有手機 stale／unavailable 的 nav_margin 最低 162.5px、距 ≥160px 門檻只有 2.5px；要以真正 390px 瀏覽器測量證實不退化，不能降測試門檻或直接撤 JS_V4 安全守衛。
- **下一步分工**：ChatGPT 優先讓 #1045～1047 取得真正非作者 QA、完成 GitHub 合併 Gate；產品方依既有 Visual Gate 確認五頁導航可施工的候選版型後，Claude Code 才做 UI Code。**此 HANDOFF 補註不是新 layout 核准，也不是新 Code 工作。**

> **晚間更新註記（#1047 隨後更新）**：上段「#1045／#1046／#1047 各自 head CI success、缺非作者 QA」「#1048 僅 Draft 候選」「下一步分工」**已過期**——#1045（`848fd977`）、#1046（`08bf2b68`）已合併；DEC-146＋Gate 文件（#1050，`67a7cea5`）已核准五頁頂部兩列方向並承接 #1048；#1051（`9ca5441e`）快照 `docs/handoff/stock_github_checkpoint_2026-11-07.md` 為歷史量測時點（非第二套 SSOT）。現行下一步見本檔最前 §3。

## Safe Handoff（2026-11-07 晚｜New UI2 Batch 3 五頁頂部導覽已合併；現行，取代本檔先前「五頁工程未施工」之敘述）

> 本段由正式治理文件同步（docs-only）撰寫。**FACT** 來自 #1055 的合併事實與 QA／CI 回報；**INFERENCE／RECOMMENDATION** 另行標示。下次接手仍須先重新 GitHub Gate；本段不是永久狀態宣告。

| 欄位 | 內容 |
|---|---|
| **可驗證已完成（FACT）** | PR #1055 squash 合併，main `5bd4a7ea`（head `da2dfb34`）：New UI2 為**五頁**（📊市場／🎯標的／💼持股／👤我的／🗂資料）＋頂部**兩列導覽**；第一列＝Active Sheet｜FAKE/Real 標示｜帳號（固定「⬜ 尚未提供」占位，**不是登入**）；🗂資料頁僅 Capability「尚未提供」空殼；Drawer／rail／☰／`_WRAP_TAGS`／JS_V4（`src/ui2/shell/drawer_js.py`）已退役，以 `src/ui2` 零 JS 守衛＋真 Chromium 原生 radiogroup 鍵盤測試取代；UI2 五頁登錄於 `shared/ui2_contract/pages.py`，`shared/ia_nav4` 未動。獨立 QA（非作者）與原生 CI 五項（Fast、Slow、ui2-browser 1.56.0／1.59.2、ui2-browser-gate）於 head `da2dfb34` 全綠。Chromium 153 實測 390×844 最小首屏餘裕 **169.4px**（FAKE unavailable，舊 162.5）、Real **175.8px**，Streamlit 1.56.0／1.59.2 同值；4 份 viewport JSON `source_hash` 6ab8f9cf… 已重生。 |
| **部分完成** | 🗂資料頁只有空殼（Capability「尚未提供」），無資料健康度內容；帳號區只是占位；FAKE 預設、Real Preview 有限（沿用）；手機第一列為兩行（40px），線框為一行；手機 Real 補充說明（「僅台股與市場位階為真資料」）仍隱藏（沿用既有行為）。 |
| **僅規格候選** | 「FAKE/Real 標示併入第一列」是 **ChatGPT 對 DEC-146 的最小版面修正建議（方案 A），非使用者逐字裁示**；獨立 QA 判定其在 DEC-146 授權內、未觸發 Gate STOP 條件（INFERENCE：此判定為 QA 解讀，若使用者另有意見以使用者為準）。 |
| **阻塞／NOT VERIFIED** | iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset 皆 **NOT VERIFIED**（只有 Chromium 153 headless 量測）。#1038 PIT FAIL 仍 Draft、**禁止合併**；cron 資料發布路徑真實端到端 NOT VERIFIED。QA 之 SHOULD-FIX 已登入 BACKLOG（`NUI2-TOPNAV-*`，見該檔）。 |
| **下一個唯一安全動作** | **#1034 治理段落抽取**（docs-only，從 main 另開分支，只搬該 19 行）：PROJECT_RULES §0.4 維持（§0.4 目前僅在 #1034，main 的 PROJECT_RULES 只有 §0.1–0.3）；原 §32「三方案 Gate」改編 **§33**、原 §33「巡檢靜默」改編 **§34**（main 的 §32＝對話風險預警，不動）；移除「合併前未生效」字句；並訂正 main 內 DEC-143／144／145 仍寫「落盤：#1034 … 合併前不視為 main 生效」之字樣（DECISIONS.md 的訂正須依該檔既有訂正慣例另批，**本同步批未動 DECISIONS.md／PROJECT_RULES.md**）。 |

**分支處置（依裁示，FACT 以裁示為準）**：三個歷史分支 `docs/newui2-data-page-trend-onebrain-pdf-20261106`、`docs/newui2-hold-w11-draft-20261105`、`docs/newui2-top-five-nav-wireframe-gate-20261107` **暫時全部保留、不建 archive tag**（環境代理亦擋 ref 寫入）；`data`、`v2`、`claude/stock-dashboard-handoff-g9dtm0` **必留**。

**RECOMMENDATION**：不得把 Chromium headless 的綠燈寫成真機／無障礙已驗；任何降低 160px 首屏門檻、`p2_nav_margin_160`、或移除零 JS／原生鍵盤守衛的改動都須先走 Gate。（已查 CLAUDE.md 對 drawer／☰／抽屜／JS_V4／rail 命中 0，無需處理，原先擬登之待辦已撤銷。）


## 2026-11-08｜DEC-153 客戶新裁示接手點（合併本 docs PR 後生效；GitHub 實況優先）

> **先重新 GitHub Verification Gate**：main SHA、Open/Draft PR head/diff、CI／非作者 QA、branches。舊段「C4-D 待合併」已因 #1077 squash 入 main 而過期；保留歷史段不刪改。完整裁示見 `docs/DECISIONS.md` DEC-153，正式待辦見 BACKLOG `NUI2-DEC153`／`NUI2-C4`。

| 欄位 | 最新接手事實／安全方向 |
|---|---|
| 已完成 | main `c5846b770bdc176954edad486f92fe93e61e73c7`，#1075／#1076／#1077 已合併；#1077 head `a708b001` 原生 CI Run 42474547644 success（時點快照） |
| Open PR | #1038 PIT Draft **NO MERGE**；#1034 治理 Draft 待核銷；本 DEC-153 文件批新 PR 未完成前不得寫成已合併 |
| FinMind | 優先安全查看已有 Secrets（**不得揭露內容**）；無合法可用憑證則 C4-D-real 保持 blocked；年月欄位與公告時點真實驗證 NOT VERIFIED |
| C4 未驗證月份鍵 | 客戶選 B：未驗證時不得 STEADY／STRONG，**僅於原有 PARTIAL 條件合法成立時最高 5 分**；不存在有效證據仍 fail-closed；需獨立 PR／負測／QA／最新 head CI |
| 缺值→綜合排名／徽章 | 客戶選 B：將分數與資格拆開、先做三案比較和影響量化。無既有明確授權時**不擅改正式 composite／percentile／通知／forward_test 排名資格** |
| 下一步 | Claude Code 先確認本 DEC-153 docs PR 合併 Gate，然後 A（安全來源預檢與下游負測研究）→ B（C4 未驗證上限）→ C（缺值資格矩陣及 Decision Gate）。每批作者≠QA、最新 head CI、squash merge 和文件同步 |
| 不可動 | 新權重／門檻／固定封頂、PIT、Risk Cap、OneBrain runtime／Layout、資料發布、#1038、保留分支、非必要憑證／費用；真實部署未驗不得稱 PASS |


## 2026-11-08｜DEC-153 執行結果接手點（AI 總管事實更新；GitHub 實況優先；上一節原文保留）

> 以下為 AI 整理，非客戶裁示。完整內容見 BACKLOG `NUI2-DEC153` 執行結果補註與 DECISIONS DEC-153 ③。

| 欄位 | 內容 |
|---|---|
| GitHub 事實 | ~~main `35c08d2`；Batch B 在待開 PR，待 PR／CI／merge，尚未合併~~（2026-11-08 已更新：Batch B（C4-E）已由 #1079 squash 合併，main `b01db69`，head `d02811d` 最新 head 原生 CI 全綠、非作者 QA 通過；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；#1079）現行：main `b01db69`；#1075～#1079 已 merge；Batch B（C4 未驗證月份鍵上限）已由 #1079 squash 合併；#1038 Draft **NO MERGE**；#1034 Draft 待核銷 |
| Batch A | C4-D-real **BLOCKED**：無 token、無真實／錄製樣本；FinMind 欄位語意 **NOT VERIFIED**；`BATCH_SOURCE_MONTH_KEY_VERIFIED` 維持 False，全市場 STRONG 維持 0，**不得宣稱恢復** |
| Batch C | 唯讀研究（單組、合成資料）：推薦 A 先行（只診斷／文案／追溯）、B 的資格規則進 Decision Gate；不建議任何數值門檻 |
| **下一個唯一安全接手點** | ~~Batch B PR 合併後，等客戶對以下裁示：（舊列）~~（2026-11-08 已更新：Batch B（C4-E）已由 #1079 squash 合併，main `b01db69`，head `d02811d` 最新 head 原生 CI 全綠、非作者 QA 通過；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；#1079）~~現行：**等客戶裁示**：(1) C4 未驗證且有效值全部＞門檻時給 5 分或 0 分的詮釋（副作用：全市場批次 C4 最高 5、失去區分力）；(2) C4-D-real 取樣授權路徑 A（客戶自取貼回）／B（一次性 workflow_dispatch 探針）／C（既有 probe 加一項）／D（`request_credential`）；(3) 缺貨缺值 Gate G1／G2／G3 與凍結 cohort 版本標記；(4) 候選池視窗與 C4 目標月視窗不一致、`SHORTAGE_VERSION` 未版本化。**重申**：不得宣稱全市場 STRONG 恢復（`BATCH_SOURCE_MONTH_KEY_VERIFIED` 仍 False）；#1038 PIT Draft **NO MERGE**；#1034 治理 Draft 待核銷。~~（2026-11-08 已更新：已由 DEC-154 裁示（C4 保留 5 分，含全高值，missing 不保底）；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154） |
| 不可動 | 依 DEC-153 不變：新權重／門檻／固定封頂、PIT、Risk Cap、OneBrain runtime／Layout、資料發布、#1038、保留分支 |


## Safe Handoff｜DEC-154 2026-11-08 客戶四項續行核准（~~此 docs PR 合併後為現行~~（2026-11-08 已更新：此 docs PR 即 #1082，已 squash 合併 `412d15b`；後續 #1083、#1084 亦已合併，main `476529d`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154），GitHub 實況優先）

> **最優先重新 GitHub Gate**；此前「等待客戶 C4 5 vs 0／FinMind A-B-C-D／G1-G2-G3／候選視窗」已由本次客戶回覆「同意」更新。正式核准邊界見 DECISIONS DEC-154；未完工程見 BACKLOG `NUI2-DEC154`。

| 項目 | 事實與唯一安全工作 |
|---|---|
| 時點 main | ~~`72bc5caf542cf5333c8b8153b9c5d649c634da86`（#1081 已合併；下一次重新實查）~~（2026-11-08 已更新：此 docs PR 即 #1082，已 squash 合併 `412d15b`；後續 #1083、#1084 亦已合併，main `476529d`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154） 現行 main `476529d` |
| PR | ~~#1080 closed 未 merge；#1038 PIT Draft **NO MERGE**；#1034 舊治理 Draft 待核銷；本 DEC-154 文件 PR 尚未合併前不得宣稱 main 生效~~（2026-11-08 已更新：此 docs PR 即 #1082，已 squash 合併 `412d15b`；後續 #1083、#1084 亦已合併，main `476529d`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154） 現行：#1038 PIT Draft **NO MERGE**；#1034 待核銷 |
| C4 | DEC-153 未驗證月份鍵最高 5；客戶同意保留 #1079 既有全高值、具合法有效觀測時給 5 行為；沒有有效證據不得硬給 5，也不開未驗證 STRONG／STEADY |
| FinMind | 核准新建一次性、手動、唯讀 `workflow_dispatch` 探針；不改正式 cron／push／通知，優先使用現有安全 Secrets；無合法憑證即停止執行；真實日期語意、公告時點、PIT **NOT VERIFIED** |
| G1 | 可做原始分數＋資格診斷與文案追溯、負測；**正式 composite／percentile／排名／權重與 Risk Cap 不變**；G2／G3 研究候選未獲施工授權 |
| 候選視窗及 SHORTAGE_VERSION | 候選池視窗先做唯讀可重現研究；版本標記先設計不寫入凍結歷史或新 Schema |
| 下一步 | ~~Gate 合併 DEC-154 docs → FinMind 探針最小安全 PR → G1 最小診斷 PR → 候選視窗研究及版本設計（最多 3 安全項／批）~~（2026-11-08 已更新：此 docs PR 即 #1082，已 squash 合併 `412d15b`；後續 #1083、#1084 亦已合併，main `476529d`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154） 現行見下方「DEC-154 執行結果接手點」 |
| 停手 | 新來源／付費／憑證洩漏、正式排名或投資公式、PIT／凍結 cohort、Risk Cap、UI2 Layout／OneBrain runtime、#1038、保留分支；作者≠QA，最新 head 原生 CI，squash merge，文件同步 |


## 2026-11-08｜DEC-154 執行結果接手點（AI 總管事實更新；GitHub 實況優先；上文原文保留）

> AI 整理，非客戶裁示。完整內容見 DECISIONS DEC-154 ③、BACKLOG `NUI2-DEC154` 執行結果補註。

| 欄位 | 內容 |
|---|---|
| GitHub 事實 | main `476529d`；#1082（`412d15b`）、#1083（G1，`b6a20b6`）、#1084（探針，`476529d`）已合併，原生 CI 全綠、非作者 QA 通過；#1038 **NO MERGE**；#1034 待核銷；歷史分支保留 |
| 探針 | **合併≠執行；尚未執行**（`run_workflow` 403）。secret 是否存在、方案能否取 `TaiwanStockMonthRevenue` 仍 NOT VERIFIED |
| **下一個唯一安全接手點** | **等客戶**：在 GitHub Actions 頁手動 Run `probe_finmind_monthrev`（預設輸入即可）或授權其他合法取樣途徑，並裁示 G2／G3 與 n_ok=1～3 是否進正式百分位、候選池視窗是否改目標月、`SHORTAGE_VERSION` 位置與升版。跑完只讀日誌，**不得據此翻 `BATCH_SOURCE_MONTH_KEY_VERIFIED`**；**不得宣稱全市場 STRONG 恢復**（恢復條件＝真實樣本驗證＋客戶裁示） |
| 不可動 | 依 DEC-153／154 不變：新權重／門檻／固定封頂、PIT、Risk Cap、OneBrain runtime／Layout、資料發布、#1038、保留分支 |

### 2026-11-09 接手點補註｜#1088 已合併（DEC-155；只追加）

- 現行 main `da97d193cbbf30e187dc60b2d724e146622fa88d`；**Open PR 0**；#1038 closed 未合併（PIT FAIL 證據保留）。
- #1088（自動資料 PR，macro-history 2026-11-08）已於 2026-11-09T08:49:58Z squash 合併；原生 CI run 42580786108 五項 success；非作者 QA：parquet 4912 列 x 8 欄、僅 2026-11-06 列 `fetched_at` 一格不同。metadata：finmind_inst／margin／m1m2＝`NO_NEW_DATA`，tw_pmi＝`UNDETERMINED`（proxy 62.5 不得成為正式訊號）。
- 治理：ChatGPT 獨立裁示（一次性、窄、非客戶逐字）允許選項 A；不授權覆寫 OHLCV／歷史／帳本／schema／公式／Risk Cap，不擴大寫入豁免。詳見 DEC-155。
- `calibrate_health_weights` 的 `check_inputs_fresh` 可能仍因 tw_pmi UNDETERMINED 阻擋（NOT VERIFIED）。發布端到端仍 NOT VERIFIED。
- 下次接手仍須先重新 GitHub Gate。

## 2026-11-09｜New UI2 TWII 日 K 設計決策接手點（DEC-156，客戶明確核准；僅 docs）

| 項目 | 接手事實／限制 |
|---|---|
| GitHub 基準 | 寫本決策前 main `466cbf52a2e94efa7f8fc5f3e92c490901ebaa88`、Open PR 0；#1097 squash merged（3 份 docs/HTML FAKE）；交接時**必須重查**，本行不可當最新事實 |
| 已核准 | **日 K：當日 close>open 紅／<open 綠／==open 灰十字線**；手機**預設 20 根**；**約 220px 圖高**（仍受 390×844 首屏與無溢出驗收限制）；資料路線方向＝Yahoo 既有 TWII OHLC parquet 唯讀優先；具體 adapter／L3 形式、G2F 如何處理均**未定**（見 SPEC 三方案，施工前 Gate 仍阻擋） |
| 舊研究 | #1096 的 P1 收盤折線已被此決策取代，僅歷史；#1097 HTML 為 FAKE 視覺草稿，不代表正式部署驗收 |
| 尚未施工 | 新版 UI2 仍無正式日 K；`macro_v2_service.get_twii_ohlc` 有 OHLC 無 freshness，`market_twii_view_service.get_twii_trend_view` 有 freshness 但僅 close，G2F 不能偷繞 |
| 安全限制 | 僅本次 docs-only 同步；**正式 UI2/Feed/Schema/Test 接線需客戶另行明確授權**，不動 Risk Cap、OneBrain、OAuth、Sheet、排程、資料發布；FinMind 僅研究 |
| 下一步 | docs-only PR：非作者 QA＋latest-head 五項 CI 全綠後安全合併；**暫停功能 PR**。規格 `docs/vnext/NEWUI2_MARKET_TWII_KBAR_ABA_DECISION_SPEC_2026-11-09.md`；核對 DECISIONS DEC-156、BACKLOG 最新追加 |

### 2026-11-09 接手點補註｜Issue #1099 PR-1 #1100 已合併、PR-2 施工中（只追加；PR-2＝merge pending QA/CI）

| 項目 | 接手事實／限制 |
|---|---|
| PR-1 | #1100 已合併 → main `e5a429c`：TWII 日 K OHLC 唯讀 fail-closed 契約（L0 契約＋L1 `load_twii_ohlc`＋L3 `with_ohlc=True` 加性欄位；預設路徑不變）。QA：https://github.com/linchen-20200325/my-stock-dashboard/pull/1100#issuecomment-6746374501 |
| PR-2 | 分支 `feat/ui2-twii-kbar-market-20261109`（自 `e5a429c`）：Real-data Preview 📊 主圖改畫日 K（取代空槽內容）；FAKE 軸仍誠實空槽。**merge pending QA/CI**；尚未開 PR（由 AI 總管開立與定稿） |
| 不可動 | G2F 禁用清單／G2／G4／G9 守衛（G2F 白名單僅本 PR 明列 +1 `twii_kbar_fact_of`，獨立審查 pending）、`TWII_CARD_DAYS=1`、其他頁、Risk Cap、OneBrain、OAuth／Sheet、資料發布、FinMind；252 根切換／縮放／MA／量未核准 |
| 證據 | viewport 證據 JSON（newui2_realfeed、newui2_batch3b）因 `src/ui2` 變更重產；部署端（Streamlit Cloud）實況 NOT VERIFIED |
| G2F 白名單 | `G2F_IMPORT_ALLOWLIST["src.services.ui2.real_canonical"]` **+1 名稱** `twii_kbar_fact_of`（模組級純函式；⛔ I/O／時鐘／session／producer）。必要性：feed 只能自 real_canonical 取具名名稱，否則建不出日 K 事實；`.open` 開盤價欄位讀取留在 G2 照掃的 real_canonical，G2F 禁用清單未為此 false positive 修改。先前 `RealFeedSnapshot.kbar_fact_of` 作法已依 AI 總管裁示撤回。**獨立審查 pending** |

### 2026-11-09 接手點補註｜Issue #1099 PR-1 #1100＋PR-2 #1101 皆已合併（只追加；取代上一則「PR-2 施工中／merge pending QA/CI」）

> 本則**取代**上一則補註（標題「PR-2 施工中…merge pending QA/CI」）中的 PR-2 狀態列與「獨立審查 pending」字樣；上一則原文一字未改、保留為歷史。

| 項目 | 接手事實／限制 |
|---|---|
| PR-1 | #1100 squash 合併 → main `e5a429c`（head `2a65065`；CI run 42659311284 success）。QA：https://github.com/linchen-20200325/my-stock-dashboard/pull/1100#issuecomment-6746374501 |
| PR-2 | #1101 squash 合併 → main `31acbe878be2d3a055307d1e090d65c13f6f6fc0`（head `5203f9f`）。CI run 42677530800：Fast checks、ui2-browser 1.56.0、ui2-browser 1.59.2、ui2-browser-gate、Slow tests 全 success。非作者 QA **PASS**：https://github.com/linchen-20200325/my-stock-dashboard/pull/1101#issuecomment-6749470261 |
| G2F 白名單 | `twii_kbar_fact_of` +1 名稱經非作者 QA **獨立審查**：判定為合理的最小必要變更，**非放寬守衛**（上一則「獨立審查 pending」已解除） |
| QA 量測 | 突變 17 個：16 killed＋1 equivalent；head 層級瀏覽器重量測 390×844 與 1440×900 皆 scrollWidth＝viewport、20 根 K 棒、svg 220px |
| 已記錄、未修（nits） | (a) commit 進 repo 的 viewport JSON `meta.git_sha`＝`e5a429c`（於 base 工作樹量測；QA 於 head 重量測結果相符）；(b) 卡片與主圖為兩次 parquet 讀取，兩次之間若有 cron 寫入或跨午夜 → 會出現一次紅色「不一致」畫面（fail-closed，非造假）；(c) 外觀：錯誤句「台股日 K暫時無法讀取」缺分隔字元。三項已登 BACKLOG 低優先，**未授權施工**（§-1） |
| 未驗證 | Streamlit Cloud 部署端實況 **NOT VERIFIED**；平盤（灰十字）K 棒在目前真實 20 列中未出現，僅單元測試覆蓋 |
| 範圍 | Issue #1099 範圍（PR-1＋PR-2）**已完成**；#1099 底下**無其他授權工作** |
| **下一個唯一安全接手點** | **#1099 下無進行中任務；等客戶指示**。先前待客戶事項不變：國際趨勢相關裁示（見 BACKLOG「NUI2 市場頁施工前準備」(2)～(5)：US10Y 口徑、VIX 已收盤 bar、利差定義、TW PMI 與景氣燈號取捨）。下次接手仍須先重新 GitHub Gate |

### 2026-11-10 接手點補註｜資料 PR #1104／#1103 已合併、#1105 已關閉未合併（只追加；取代「Issue #1099 …皆已合併」補註中的「下一個唯一安全接手點」之後續資料面狀態）

> 上一則補註原文一字未改、保留為歷史；本則只追加資料 PR 面的新事實（2026-11-10 台北，由 AI 總管自 GitHub 查證）。

| 項目 | 接手事實／限制 |
|---|---|
| #1104（sector-flow 2026-11-09） | squash 合併 → main `fb41096d84fdcc6779245ca3d2473ffb4b42ab96`（head `c758658dfffefcea9cb415ea63ee4e32fd43ad43`）；CI run 42722511687 五項 success；QA PASS https://github.com/linchen-20200325/my-stock-dashboard/pull/1104#issuecomment-6755592121 |
| #1103（macro-history 2026-11-09） | squash 合併 → main `4432d5a78bdc4fd10df1c77a37b824e5f54ae51b`（head `d2455679eb3c68260127ddfeea5f4687aa999f5f`）；CI run 42722497312 五項 success；QA PASS https://github.com/linchen-20200325/my-stock-dashboard/pull/1103#issuecomment-6755593793 |
| 合併方式 | 兩者 mergeable_state 為 `behind`，但 main 期間新增 commit 觸及的檔案互不重疊；原生 CI 已由 user 重新觸發（先前 run 為 `action_required`，因 bot 建立的 PR）；以 expectedHeadSha 釘住 head 合併 |
| 合併後驗證 | main 相對 `8ba4de1` 的 diff＝恰好預期的 9 個 `data_cache` 檔；main 列數：twii_ohlcv 4913、finmind_inst 4939、finmind_margin 4939（末日皆 2026-11-09）、sector_flow daily_net 1716（末日 2026-11-09）。證據：0 列被移除、重疊 key 0 格變動；`bubble_latest` 自 `daily_net` 重算差 0.0；coverage 46/46；`tw_pmi` 62.5 維持 `is_proxy=true`；`finmind_m1m2` NO_NEW_DATA 與 `tw_pmi` UNDETERMINED 已誠實揭露 |
| #1105（macro-forward-test，2026-11-06 列） | **2026-11-09T23:41Z 關閉、未合併**，依 owner／ChatGPT 治理裁示留言 https://github.com/linchen-20200325/my-stock-dashboard/pull/1105#issuecomment-6754457744：PIT 不接受（`captured_at` 晚於 `observation_date` 4 天、`published_at` n/a）；未授權改寫歷史或 PIT 豁免；日後補列須另設 PIT 契約設計＋來源證據 Gate |
| `auto/data-macro-forward-test` 分支 | tip `d7ad23143ea67f5471ee75bff82cc095fd364932`（含 #1038 head `9e7014c70a2fcda42d4bb14e2a044e6ec4b4057e`，列 2026-11-05 captured 2026-11-07 00:56+08；`d7ad231` 列 2026-11-06 captured 2026-11-10 04:04+08）；3 個 commit 皆 github-actions[bot]；對 main 的 diff＝僅 `data_cache/macro_forward_test/signals.parquet`（47→49 列）。這兩列無法由後續 cron 誠實重現（cron 抓最新 bar 日期，無法回頭以當日視角重抓 11-05／11-06），視為**非 PIT 有效**，僅留 SHA 作證據（亦可由 `refs/pull/1038/head`、`refs/pull/1105/head` 取得）。詳見 `docs/evidence/2026-11-07_pr1038_macro_forward_pit_review.md` 末段追加 |
| 分支刪除 | **本 docs PR 合併後**刪除該分支（依 owner 裁示與 user 明確指示）；SHA 為長期紀錄。刪除尚未執行（此刻仍存在） |
| 下次 cron | 自 main 起算：main 的 `macro_forward_test/signals.parquet` 末日仍為 2026-11-03 |
| 未驗證／限制 | (a) TWII 2026-11-09 收盤（較 11-06 +4.94%，約 2.7σ）無第二獨立來源：**NOT VERIFIED**（已標示、未改值）；(b) `foreign_buy` 單位無文件：**NOT VERIFIED**；(c) sector_flow 2026-10-23／10-26 無列原因 **NOT VERIFIED**（既有）；(d) Streamlit Cloud 部署端 **NOT VERIFIED** |
| **下一個唯一安全接手點** | **無進行中授權工作；等客戶指示**。先前待客戶事項不變（見上一則補註）。下次接手仍須先重新 GitHub Gate |

### 2026-11-10 接手點補註｜Issue #1108 市場頁順序 B（只追加；DEC-157）

| 項目 | 接手事實／限制 |
|---|---|
| 目前任務 | `feat/ui2-market-order-b-20261110`：`src/ui2/views/market.py` 順序改為 Primary（日 K／空槽）→ 核心指標卡 → OneBrain；測試與 viewport 證據同步。**未開 PR、未合併**（等總管指示、獨立 QA、同一 head 五項原生 CI）。 |
| 授權來源 | 客戶 Cloud 截圖回饋＋「繼續」，ChatGPT 轉達 B 為優先方向（Issue #1108）；**repo 無客戶逐字點選 B**。DEC-133 G-3 的 OneBrain 位置由 DEC-157 有意識取代（其餘 DEC-133 不變、原文未改）。 |
| 未動 | feed、K 棒契約／20 根／紅綠灰／220px、Risk Cap、OneBrain 模型、其它頁、cron／secrets／OAuth／Sheet、G2／G2F／G4／G9。 |
| 未驗證 | Streamlit Cloud 線上實況 NOT VERIFIED；#1107 Cloud 驗收仍 PARTIAL，不因本項關閉。 |
| **下一個唯一安全接手點** | 本分支 push 後：獨立 QA（含突變）→ 同一 head 五項原生 CI → 依 Auto-Ship Gate；合併後再同步 PROJECT_STATE。 |

### 2026-11-10 合併後同步補註｜Issue #1108 順序 B 已合併（只追加；取代上一則補註中「未開 PR、未合併」「待獨立 QA／五項原生 CI」「本分支 push 後」之文字）

| 項目 | 事實／限制 |
|---|---|
| 合併 | PR #1109（Issue #1108 方向 B，DEC-157）已 squash-merge → main `81db06377b43688df49c9daf5594faea2b5e6b01`（PR head `30920e90bec746d7db6a4d7e2f302e57e67390e2`）。 |
| CI | run 42760415674，五項檢查全 success。 |
| 獨立 QA | 非作者 QA PASS：https://github.com/linchen-20200325/my-stock-dashboard/pull/1109#issuecomment-6759911632 ——4 個突變皆被抓出；完整 fast lane 38480 passed／0 failed；browser lane 41 passed；harness FAKE 82/82、Real 13/13（PR 與 main 皆然）；順序 risk < primary < cards < OneBrain；首屏底緣與 main 相同；scrollWidth＝viewport。 |
| Issue 狀態 | #1108 留待客戶自行關閉；#1107 Cloud 驗收仍 PARTIAL，**不因本項關閉**。 |
| 未驗證／限制 | (a) OneBrain 缺席情境在真實瀏覽器 **NOT VERIFIED**（僅單元測試＋突變）；(b) Streamlit Cloud 線上實況 **NOT VERIFIED**（需客戶重看三張 Cloud 截圖）；(c) QA 未自行執行 Streamlit 1.56.0（以 CI 該腿 success 為據）。 |
| 登記為低優先 BACKLOG | 見 `docs/BACKLOG.md` 同日補註（舊順序文件待註記、DEC-157 決策者欄位釐清、證據 JSON `meta.git_sha`）；皆非授權工作。 |
| **下一個唯一安全接手點** | **無進行中授權工作；等客戶指示**。客戶需重看 #1107／#1108 的 Cloud 截圖以確認順序 B 線上實況。下次接手仍須先重新 GitHub Gate。 |

### 2026-11-10 接手點補註｜Issue #1110 Secrets／API 唯讀驗證：研究證據已落盤（只追加；docs-only，非授權、非新決策）

| 項目 | 事實／限制 |
|---|---|
| 產物 | `docs/vnext/ISSUE1110_DATA_AVAILABILITY_MATRIX_2026-11-10.md`（基準 main `db04dac`；Issue https://github.com/linchen-20200325/my-stock-dashboard/issues/1110 ）。只讀 code 與已 commit 資料，未連網、未讀任何憑證值；文中只出現 Secret **名稱**。 |
| 發現 1 | New UI2 的真實 feed 只讀追蹤的台股 parquet 與 session／本機位階狀態檔，**不使用任何 Secret**；客戶在 Cloud 新增 Secrets 不會讓 UI2 多出 VIX／US10Y／DXY／PMI／OneBrain。 |
| 發現 2 | 舊 UI 資料來源矩陣：VIX、DXY、利差、PMI 目前維持「未提供」最安全；US10Y 的最小可行路徑為單一 FRED DGS10（需客戶先選口徑）。DXY 舊備援鏈可能落到 UUP（ETF）且回傳無來源標籤；台灣 PMI 現存值為 proxy 旗標＋`UNDETERMINED`。 |
| 發現 3（資安，未修） | 舊 UI `api_diagnostic.py` 顯示 Secret 前後 4 字元＋長度並列出全部 Secret 名；`app.py` 側欄在特定組合下可能印出整段 `PROXY_URL`。**不要截圖這兩處。** 修正需客戶授權（涉及舊 UI）。 |
| 現況 | 本項為 docs-only 研究紀錄；未動 code／資料／測試／Secrets；Streamlit Cloud 線上實況（Secret 是否載入、API 是否可達與認證、資料日）全部 **NOT VERIFIED**。#1107 仍 PARTIAL，不因本項關閉。 |
| **下一個唯一安全接手點** | **無已授權的施工；等客戶就 D1–D6 裁示**（US10Y 口徑、VIX、利差定義與新取數、PMI vs 景氣燈號、是否新增落地 cron、是否授權移除舊診斷頁部分金鑰顯示）。若要關閉 NOT VERIFIED，請 Cloud 管理員提供一張只含「布林／HTTP 狀態／資料日」的表（無 Key、無尾碼、無 Secrets 截圖）。下次接手仍須先重新 GitHub Gate。 |

### 2026-11-10 接手點補註｜Issue #1113 舊診斷頁／側欄資安最小修補（只追加；客戶 D6 授權，見 DECISIONS 2026-11-10 紀錄）
| 項目 | 內容 |
|---|---|
| 目前任務 | 分支 `fix/legacy-diagnostic-secret-display-20261110`：`src/ui/pages/api_diagnostic.py` 與 `app.py` 側欄 Proxy 區塊改為「只顯示狀態、不顯示任何值」。**未動**請求語意（端點／參數／標頭／timeout／`verify=False`）、資料來源、Secrets、New UI2、其他頁。 |
| 畫面（前→後） | Key 表：`Key｜使用來源｜實際值（遮罩 前4…後4 (len=N)）｜os.environ 同步` → `Key｜狀態（已設定／未設定／解析失敗）｜使用來源（st.secrets／os.environ／none）`；移除「Secrets keys 數」與「已偵測到的 secrets keys」；Proxy 警告不再含 URL 片段；探測結果 `HTTP <code> <本文80字>`／`<例外型別>: <原文>` → `HTTP <整數>`／`HTTP <整數>（固定類別）`／固定類別（逾時／連線失敗／代理錯誤／認證失敗(401/403)／伺服器錯誤(5xx)／其他）；側欄 `🔒 host:port` → `🔒 Proxy 已設定`，燈號文字 `Proxy ✅ 已設定`／`Proxy — 未設定`。 |
| NOT VERIFIED | Streamlit Cloud 上 Secrets 是否載入、各 API 實際認證結果；沙箱無憑證、未連網。 |
| 未處理（另列） | `verify=False`（請求語意，授權範圍外，可能需獨立 Gate）；`proxy_helper.get_proxy_config` 於 secrets 讀取失敗時將例外原文印到 stderr（來源模組不在授權範圍；本頁以 stderr 導向丟棄擋住）。 |
| 下一個唯一安全接手點 | 等本分支獨立 QA／CI 與 PR 流程；D1–D5 仍**未授權**，無其他已授權施工。下次接手仍須先重新 GitHub Gate。 |

> 📌 **2026-11-10 追記（只追加；Issue #1113 獨立資安 QA 回修）**：QA 指出診斷頁 `_get_proxy_config_quiet` 的 `contextlib.redirect_stderr` 在多 session 並行下會讓 `sys.stderr` 永久停在緩衝上（M1，已示範）。回修：以模組層 `threading.Lock` 序列化「換→呼叫→還原」，`finally` 還原當初存下的物件；`get_proxy_config` 丟例外時頁面只顯示固定文字、不外洩原文；無任何 secrets 檔時未設定的 key 改顯「未設定」。**殘留（據實）**：鎖管不到行程內他人對 `sys.stderr` 的交換，且視窗內他執行緒的 stderr 輸出會被一併丟棄（視窗僅含單次 `get_proxy_config` 呼叫）。

### 2026-11-10 接手點補註｜PR #1114（Issue #1113，D6）已合併（只追加；取代上方「實作完成、待獨立 QA／CI」的待定措辭）
| 項目 | 內容 |
|---|---|
| 合併事實 | PR #1114 已 squash-merge → main `da675689e5010795bc87f5a56d3136ff1747d1cf`（head `04317f81965341db200b0855215bc0eb19ace3dd`）。同 head 五項 CI 全 success（run 42786020284）。 |
| 非作者資安 QA | 第一輪 **FAIL**（一項 must-fix）：診斷頁 `contextlib.redirect_stderr` 會交換全域 `sys.stderr`，多 session 並行下有競態（QA 已重現）。回修：模組層 `threading.Lock` 序列化「換→呼叫→還原」、`finally` 還原存下的物件、失敗路徑只顯示固定文字。**delta QA PASS**：https://github.com/linchen-20200325/my-stock-dashboard/pull/1114#issuecomment-6763597615 |
| 測試 | fast lane 38536 passed／0 failed；browser lane 41 passed。 |
| 殘留（未修；D6 授權範圍外，皆需客戶授權才可動） | (1) `tab_macro.py` 仍顯示 FinMind token 長度；(2) `proxy_helper.get_proxy_config` 將例外原文印到 stderr（僅診斷頁擋住；鎖只序列化本函式的交換，該呼叫視窗內他執行緒的 stderr 會一併被吞）；(3) `health_inspector.py` 的 proxy 測試訊息（經 scrub 處理）；(4) 診斷探測使用 `verify=False`；(5) urllib3 DEBUG 日誌可能帶出 FRED query string（既有問題，非顯示面）。 |
| NOT VERIFIED | Streamlit Cloud 真實 Secrets 載入、API 認證、真實多 session 並行；舊側欄洩漏是否曾在 production 發生。 |
| 其他 | D1–D5 仍**未授權**、等客戶裁示；#1107 Cloud 驗收仍 **PARTIAL**；Issues #1110／#1113／#1108 保持開啟，由客戶決定是否關閉。不要截圖任何含 Secret 樣貌的畫面。 |
| **下一個唯一安全接手點** | **無已授權的施工。** 等客戶：(a) 裁示 D1–D5；(b) 決定上列殘留資安項是否授權後續批次。下次接手仍須先重新 GitHub Gate。 |


> 📌 **2026-11-10 追記（只追加）｜Issue #1116**：ETF 經理人週更 workflow 已改走資料 PR（`auto/data-etf-managers`，`scripts/publish_data_pr.py --job etf-managers`），取代被 GH006 擋下的裸 `git push`；範圍僅限該 workflow 發布步驟＋helper 一個路徑鍵登記＋`tests/test_etf_managers_data_pr.py`＋本類文件。**執行期效果 NOT VERIFIED**——要等一次真實排程（下次 2026-11-16 週一 20:00 UTC）實際開出 PR；手動 workflow_dispatch 結果不可當 PR required-check 證據。首個 PR 需有權限者 Close→Reopen／Update branch 觸發 required check 後人工合併，不得繞過。


> 📌 **2026-11-10 追記（只追加；取代上方 Issue #1116 追記中「合併前／待 QA」的措辭）｜PR #1117 已合併**：

| 項目 | 內容 |
|---|---|
| 合併事實 | PR #1117（Issue #1116 ETF 經理人 GH006 最小修補）已 squash-merge → main `aa69d99e8674da17c23e1153aa677551b5837704`（head `2cb2fb7ea8f8d276cee42ec9e91c22f23fcf9a80`）。同 head 五項 CI 全 success（run 42810373018）。 |
| 非作者 QA | **PASS**：https://github.com/linchen-20200325/my-stock-dashboard/pull/1117#issuecomment-6767043147 （7 項突變皆被測試抓到；fast lane 38576 passed／0 failed；browser lane 41 passed；以 workflow 實際安裝的 pip 套件建 clean venv，helper 可正常 import）。 |
| 變更內容 | `update_etf_managers.yml` 改以 `scripts/publish_data_pr.py --job etf-managers` 發布（分支 `auto/data-etf-managers` ＋ PR；不直推 main；job 權限 contents＋pull-requests write；concurrency；fetch-depth 0）。helper registry 新增 `src/data/etf/etf_managers.json` → 揮發鍵 `{updated_at, last_seen, tenure_days}`。 |
| NOT VERIFIED（客戶待辦） | (1) 尚無任何一次真實 Actions 發布；下次排程 **2026-11-16（週一）20:00 UTC**；手動 dispatch 不等於 PR required-check 證據。(2) 倉庫設定「Allow GitHub Actions to create and approve pull requests」QA 提示可能未勾選，**需 repo admin 確認**；未勾選時 `gh pr create` 會大聲失敗、job 轉紅（分支仍已推送）。(3) GITHUB_TOKEN 建立的 PR 是否會觸發 ui2-browser-gate 未證實；PR 內文已指示有權限者以 Close→Reopen 或 Update branch 觸發，不繞過。 |
| 已知限制（nits，未改） | 第二週未合併時覆寫會丟失中間的歷史躍遷並重蓋 `detected_at`；持續失敗的 ticker 因 `last_seen` 被忽略而不可見；workflow 守衛測試為文字／regex 型。 |
| 其他直推 workflow | `update_forward_test`（下次 2026-12-02）、`update_fundamentals`（2026-11-21）、`calibrate_health_weights`（2027-01）、`update_health_history`（cron 已停用）**未變更**，很可能遇到同樣的 GH006；**不在 Issue #1116 授權內**，建議另案取得客戶授權。`recalibrate_macro` 2026-10-01 排程失敗原因未解釋（NOT VERIFIED）。 |
| **下一個唯一安全接手點** | **無已授權的施工。** 2026-11-16 20:00 UTC 該次排程發生後，查驗 Actions run 結果與 `auto/data-etf-managers` PR 是否出現；D1–D5 仍**未授權**。下次接手仍須先重新 GitHub Gate。 |


> 📌 **2026-11-10 更正（只追加；取代上方「需 repo admin 確認『Allow GitHub Actions to create and approve pull requests』」的客戶待辦）**：依 repo 擁有者在 PR #1118 留言（https://github.com/linchen-20200325/my-stock-dashboard/pull/1118 ，comment_id 6767308916，「GitHub 獨立覆核」）所附 Settings → Actions → General → Workflow permissions 截圖：該設定**已勾選**（原本即為此狀態，擁有者未更動），預設權限為「Read repository contents and packages permissions」（與 YAML job 層級 `contents: write` ＋ `pull-requests: write` 不矛盾）。**此為擁有者自述，截圖未存入 repo，非 repo／CI 獨立驗證。** 客戶**不再需要**確認此設定，上方該項待辦已被取代。**仍為 NOT VERIFIED**：(a) 真實 Actions job 以 GITHUB_TOKEN 成功建立資料 PR（首次排程 2026-11-16 週一 20:00 UTC；手動 dispatch 不算 PR required-check 證據）；(b) 該 PR 是否自動觸發 ui2-browser-gate（否則由有權限者 Close→Reopen／Update branch，不得繞過）。⚠️「設定已啟用」**不是**端到端成功的證據。


> 📌 **2026-11-10 session-end handoff snapshot（只追加；彙整上方各日期追記，不取代、不改寫任何既有行；新對話請從這一節開始讀，再跳到各追記看細節）**：本節回答 CLAUDE.md §35 十問。所有事實皆已合併於 main 並記錄在上方分散追記，此處僅整理。

| 問題 | 內容 |
|---|---|
| 1. 現在在哪裡 | 本 session 結束於 2026-11-10；Open PR 0；分支僅 `ccr-*`、`claude/stock-dashboard-handoff-*`、`data`、`docs/newui2-*`（3 條）、`docs/stock-github-memory-governance-sync-20261106`、`v2`、`main`（`auto/data-macro-forward-test` 已由客戶刪除）。 |
| 2. main 是什麼 | 撰寫時 main = `48d7c28f672010e026339d08c2ca5279f13d0777`（docs: #1118）。新對話必須重新核對，不得沿用本值。 |
| 3. 已完成（皆已合併、同 head 五項 CI 綠、非作者 QA） | Issue #1099 台股日 K（#1100 PR-1 契約 `e5a429c`、#1101 PR-2 圖表 `31acbe8`，DEC-156）；Issue #1108 市場頁順序 B（#1109 → `81db063`，DEC-157）；資料 PR #1103／#1104 已合併；#1105 **未合併即關閉**（PIT 不接受；2026-11-05／06 forward-test 列僅作 SHA 證據 `9e7014c`／`d7ad231`；分支已由客戶刪除）；Issue #1110 資料可得性研究（#1112，`docs/vnext/ISSUE1110_DATA_AVAILABILITY_MATRIX_2026-11-10.md`）；Issue #1113 D6 資安顯示修補（#1114 → `da67568`）；Issue #1116 ETF 經理人 GH006 修補（#1117 → `aa69d99`；文件 #1118 → `48d7c28`）。 |
| 4. 未完成／NOT VERIFIED | (a) ETF 經理人 `auto/data-etf-managers` 的**真實 Actions 發布仍 NOT VERIFIED**：下次排程 **2026-11-16（週一）20:00 UTC**；手動 dispatch 不是 required-check 證據；GITHUB_TOKEN 建立的 PR 是否會觸發 `ui2-browser-gate` 尚未驗證，若未觸發由有權限的人類 Close→Reopen 或 Update branch，**不得繞過保護**。倉庫設定「Allow GitHub Actions to create and approve pull requests」依擁有者回報**已勾選**（螢幕截圖不在 repo），**不得再列為待客戶確認**，也**不得宣稱為端到端證明**。(b) Streamlit Cloud 真實執行（Secrets 載入、API 認證、部署分支／commit、線上資料日）NOT VERIFIED。(c) New UI2 真實資料接線僅 TWII＋regime；VIX／US10Y／DXY／利差／PMI／OneBrain／持股／我的 未提供（可登陸的唯讀 adapter 候選：finmind_inst／margin、sector_flow、fundamentals、metadata.json）。(d) #1107 Cloud 驗收 **PARTIAL**（未關閉）。(e) `recalibrate_macro` 2026-10-01 失敗原因未解釋。 |
| 5. 目前任務 | Issue #1119（https://github.com/linchen-20200325/my-stock-dashboard/issues/1119）：19 個 workflow 瘦身的**唯讀深度稽核**。盤點已完成（Issue 本文＋留言 6768254813）：保留核心 12（pr-check、update_macro_history、update_sector_flow、update_etf_managers、update_fundamentals、export_db、push_holdings_daily、push_weekly_report、update_forward_test、update_macro_forward_test、calibrate_health_weights、recalibrate_macro）；排程停用但可手動 3（push_daily_signals、push_watchlist_signals、update_health_history，優先清理**候選**）；手動研究 2（probe_finmind_monthrev、probe_tw_sources）；資安閘 2（risk_cap_history_poc、risk_cap_wif_negative_r5）。 |
| 6. 下一個唯一安全接手點 | 繼續 Issue #1119 的**唯讀**稽核（**尚未開始施工**）：逐 workflow 最近 3 次 run、消費者（scripts／docs／其他 workflow／tests）、完整引用矩陣，再做 A（停用但保留 YAML）／B（移除確認不需要的 YAML 並同步相依測試）／C（合併手動診斷）比較，並產出給客戶的「可安全移除**候選**清單」。授權狀態：**僅盤點與提案**；不得刪除或停用任何 workflow、不得改排程、不得刪除執行歷史、不得動 Secrets／分支保護。候選**絕不**寫成已核准工作。注意：刪 YAML 未必清掉 Actions UI 歷史項目，驗收須區分「檔案不在 main」與「UI 清單消失」。 |
| 7. 待客戶裁示（皆未授權） | D1 US10Y 口徑（AI 建議 FRED DGS10＋as-of）；D2 VIX（建議在「已完成 bar 規則」前保持空）；D3 利差定義／新抓取（建議保持空）；D4 PMI vs 景氣燈號（建議保持空或標 proxy／UNDETERMINED）；D5 新增每日落地 cron（建議不授權）；殘留資安項（`tab_macro.py` FinMind token 長度顯示、診斷探測 `verify=False`、`proxy_helper` stderr 例外輸出、`health_inspector` proxy 訊息、urllib3 DEBUG 查詢字串日誌）需另行授權；其他直推 main 的 workflow（`update_fundamentals` 下次 2026-11-21、`update_forward_test` 2026-12-02、`calibrate_health_weights` 2027-01；`update_health_history` cron 已停用）很可能同樣遇到 GH006，**未授權、不得施工**。客戶可自行決定關閉的開放 Issues：#1099、#1107、#1108、#1110、#1113、#1116、#1119。 |
| 8. AI 不得在無新授權下做的事 | 刪除／停用 workflow、改排程／Secrets／分支保護、碰 Risk Cap／OneBrain／投資公式、接線 D1–D5 資料源、新增 cron、在缺少獨立 QA 與同 head 五項 CI 時合併資料 PR、動 `risk_cap_history_poc`／`risk_cap_wif_negative_r5`（WIF 屬性條件綁定 workflow_ref，未經明確風險接受絕不刪）、放寬「無重複排程」守衛（`tests/test_push_holdings_daily.py::test_redundant_push_workflows_schedule_disabled`）。 |
| 9. 風險 | 刪 workflow 會連動相依測試（`test_probe_finmind_monthrev.py`、`test_vn1_*`、`test_push_holdings_daily.py`）與 `scripts/probe_tw_sources.py` 的 push 觸發；GH006 類失敗尚有其他直推 workflow 潛伏；以上 NOT VERIFIED 項不得被當成已驗證引用。 |
| 10. 先讀什麼 | 先做完整 GitHub Verification Gate（main、Open PR、head、diff、CI、分支、討論串），再讀 Issue #1119 本文與留言 6768254813，接著讀本節、`docs/BACKLOG.md` 與 `docs/DECISIONS.md` 尾端的 2026-11-10 追記，最後讀 `PROJECT_RULES.md`。 |


> 📌 **2026-11-10 更正（只追加；取代上方 session-end handoff snapshot 的第 5 列「目前任務」與第 6 列「下一個唯一安全接手點」，以及第 4／7／8 列中與之矛盾的措辭）**：客戶裁示（原話：「Action等儀表板好了 刪死碼時候再一起刪除」，見 https://github.com/linchen-20200325/my-stock-dashboard/issues/1119#issuecomment-6768487486，亦轉述於 PR #1120 留言 6768496987）。

| 項目 | 內容 |
|---|---|
| Issue #1119 狀態 | **HOLD（暫停）**。待新儀表板（UI2）正式完成／切換、死碼 Removal Gate 開始時才重啟；屆時把 19 個 workflow 盤點與相依測試併入該批次，並**對當時的 main 重新驗證**（舊盤點**不是**刪除許可）。 |
| 現在禁止 | 不再做稽核、不開清理 PR、不刪除／停用／合併任何 workflow；19 個 YAML 維持現狀。不受影響：已知故障或資安問題的獨立修補（但不得繞過既有授權流程）。 |
| **新的唯一接手點（取代第 6 列）** | 新對話第一步＝完整 GitHub Verification Gate（main、Open／Draft PR、head／diff、CI／QA、review threads、分支）。之後才可挑選 New UI2 開發 backlog 與**尚未授權**的 Decision Gates（D1–D5、殘留資安項、其他直推 main 的 GH006 workflow）——每一項動工前仍須客戶明確授權。 |
| 施工狀態 | **目前沒有任何已授權的施工任務。** #1119 不再是「單一立即接手點」。 |
| 持續進行（既有規則下） | 監看 ETF 經理人首次排程發布（2026-11-16 20:00 UTC，**NOT VERIFIED**）與資料發布／安全監看。 |
| 不授權 | 本裁示不授權 D1–D5，也不授權任何新施工。 |


> 📌 **2026-11-10 更正之二（只追加；獨立 QA 對 PR #1120 的 must-fix／nits，取代上方 snapshot 對應措辭）**：
>
> | 項目 | 更正 |
> |---|---|
> | 開放 Issues | **#1099 已於 2026-11-09T23:05Z 關閉（completed）**，不屬待客戶決定關閉者。仍開啟、等客戶自行決定是否關閉的是 **#1107、#1108、#1110、#1113、#1116、#1119**（#1119＝HOLD）。取代 snapshot 第 7 列的清單。 |
> | 第 1 列「Open PR 0」 | 為撰寫當時、**本 PR（#1120）自己尚未開出前**的數字，即「除 #1120 外為 0」；分支清單也**漏列本 PR 自己的分支 `docs/session-end-handoff-20261110`**。新對話仍須重新核對。 |
> | SHA `9e7014c` | git 可確認該 commit 存在（2026-11-06，標題「總經燈號落地：2026-11-05」）；它是否即 2026-11-05 forward-test 列的證據 commit，**依先前證據，未重新驗證**。`d7ad231`（2026-11-09，標題「總經燈號落地：2026-11-06」）可於 git 確認存在。 |

<!-- HANDOFF_HISTORY_SEGMENT:END lines=327-1400 -->


<!-- HANDOFF_SEGMENT:START STK-DOC-PATCH-6 -->
## STK-DOC-PATCH-6 被取代原文逐字存檔（2026-12-06；取代制；現行見 `docs/HANDOFF.md` 檔尾「2026-12-05 最新接手點」第一條）

### 原「現行接手」條（#1340 合併時內容）

- **現行接手**：最新 AI2 接續卡 #1199 c7447378136 及其後 AI2 留言；main／PR／CI 一律 LIVE；持股本人操作見 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md` §4（10 步，以該檔為準）（草稿；依該檔前提提出）。 [分冊 L237–L238](archive/historical/CLAUDE_HISTORY_2026-11-12.md#claude-hist-u5-11)

### 第 d 點更正（AI2 c7448937783 第 2 節「R-02 收口中」為誤記；R-02 已由 DEC-233 收口，G1 c7448974779）——被取代原句逐字

- **UI2doc L4**

  > - **草稿、僅 repo 內、尚不得外送或提出給客戶。** 提出時機＝**R-02（DEC-230 正式生效）收口後**，由 AI2 依 GPT c7433773302 的要求「只提一次最窄本人操作」。

- **UI2doc L21**

  | R-02 | DEC-230 正式生效（最新有效規格／授權／差額追平） | 原治理 writer 收口；三要素實際範圍見差額清單 G-01 | **差額**（未生效） | DEC-230 `docs/DECISIONS.md` L11454、L11456 |

- **UI2doc L56**

  - **仍須注意**：此裁示解除的是**旗標授權**與**地點**，不解除 R-02（DEC-230 正式生效）、DEC-227 六項 HOLD、DG-*、P3-LENS-SCOPE 對 **Lens 接線**的限制（見 §1）。

- **UI2doc L58**

  ## 4. 本人操作（商業語言版；**草稿，R-02 收口前不得提出**）

- **UI2doc L60**

  > **草稿、僅 repo 內。** 提出時機＝R-02 收口後，由 AI2 **一次**提出（GPT c7433773302）。下列已用客戶看得懂的商業語言重寫（專案憲法 §-1.5 請示規範：商業語言＋推薦方案＋具體原因）。

- **UI2doc L64**

  **提出前提（只剩一項）**：R-02——DEC-230 正式生效（含由 G 新增的 DEC 記錄）收口。其餘前置（R-07、R-08）已由你本人裁示解除。

- **GAP §0.1 N-1/N-2 列**

  | N-1／N-2（DEC-230「真 OAuth／真 Sheet／Cloud 未准許」與 DEC-227「不得接真持股」） | **窄範圍取代（AI2 裁定 c7436635501）**：僅 ① 客戶本人單一帳號（`owner_email`）② 唯讀三 scope ③ 只讀 `portfolios!A:E` ④ 上述 Cloud App ⑤ `enabled` 由客戶本人自開；**範圍外照舊** | DECISIONS 的正式記錄＝**待 G 新 DEC**（只追加）；在其落地前，DEC-230 L11506–11508 **文字**仍寫未准許——本檔不改它 |

- **GAP §0.1 仍未解除列**

  | **仍未解除** | R-02（DEC-230 正式生效三要素，G-01／06／07／08、DEC 文字面）、DEC-227 六項 HOLD（列名 NV）、DG-LIC／PIT／COV／SCOPE、I1144-WIRING-GATE、NO-MAIL（維持）、真資料內容正確性／PIT／授權 | 本次裁示**未**解除這些；R-02 由原治理 writer／G 收口 |
<!-- HANDOFF_SEGMENT:END STK-DOC-PATCH-6 -->

---

## 2026-12-06 追加搬入（STK-MEM-DEDUP；HANDOFF 現行化；取代制）

> **來源與依據**：`docs/HANDOFF.md`（main `e55d33f1`）原 L7–L16、L32–L89、L102–L114、L162–L1723，共四段，**逐字、依原順序**以行切片搬入，未改字、未重排。**搬移日**：2026-12-06。**依據**：AI2 派工 STK-MEM-DEDUP（客戶優先序 #1199 c7451812043；DEC-173 Q4／Q6 禁刪條件仍有效，AI2 裁示 c7451725701）。**主檔保留**：標題與入口指標、既有三個 `HANDOFF_HISTORY_INDEX` 區塊、原檔尾「2026-11-25 最新接手點」與「2026-12-05 最新接手點」（現行；其 HOLD 清單被 12-05 段引用，故一併保留）。
> **搬移不是去重**：本段是整段搬移，**實質去重量＝0 位元組**；主檔縮小是因為移到本分冊。分冊內「本檔最末」「上方」「第 0 節」等相對指涉，一律指搬移前的 `docs/HANDOFF.md`。
> **還原**：各段以 `HANDOFF_HISTORY_SEGMENT` 註解夾住、標原行號；取 BEGIN 註解後一個空行之後、END 註解前一個空行之前的行，依原行號插回主檔，即逐位元組還原；或 `git show e55d33f1:docs/HANDOFF.md`。
> **現行規則位階**：本分冊內的「現行」「必讀」「CLAUDE.md §…」「PROCESS.md」等字樣均為搬入前原文；現行規則以 `PROJECT_RULES.md` 為準，舊稱謂換算見該檔 38.7 與 `CLAUDE.md` 對照表。

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=e55d33f1 lines=7-16 -->

<!-- CURRENT_RESUME_SNAPSHOT_2026_11_09:BEGIN -->
> **歷史快照（2026-11-09）**。現行派工與狀態查 #1199、即時 main／PR／CI 及檔尾最新接手點。當時 main `f4d6e6a44aeb27b21921e6fa3316f97fbf581623`（#1091 docs-only merge），**Open PR 0**。#1088 macro-history 已合併 `da97d193cbbf30e187dc60b2d724e146622fa88d`，最新 head 原生 CI 5 success、非作者 QA 4912×8 逐列：OHLCV／date／source／NaN 零變更；僅 2026-11-06 列的可變 `fetched_at` 由 11/07 更新為 11/08。一次性窄範圍准許見 **DEC-155**（ChatGPT 裁示，非客戶逐字）。#1038 已 **closed／未合併**，PIT FAIL 證據保留；#1090／#1091 已合併。舊文中「#1038 仍 Draft/open」及「New UI2 只有四頁／五頁未施工」均為歷史時點，不可當現況。
>
> **現行產品區分**：New UI2 已有 📊市場／🎯標的／💼持股／👤我的／🗂資料五頁＋頂部兩列導覽（#1055），但預設仍為 FAKE Preview；資料頁、登入／Sheet、OneBrain 未因導航完成而具備正式接線。新頁或重大功能先依 `PROJECT_RULES.md` Old UI First 五步驟。
>
> **2026-11-09 唯讀校準確認**：`scripts/calibrate_health_weights.py::check_inputs_fresh` 的 `_REQUIRED_DATASETS` 只有 `twii_ohlcv`／`finmind_inst`／`finmind_m1m2`，**不含** `tw_pmi`；因此 `tw_pmi.fetch_outcome=UNDETERMINED` 不能被宣稱為此函式「直接」阻擋的原因。main 的必要 dataset metadata 為 `twii_ohlcv.last_updated=2026-11-06`（無錯），另兩項 `fetch_outcome=NO_NEW_DATA`；其當下 freshness 是否通過及實際季校準結果 **NOT VERIFIED**，需唯讀依現行 `shared/staleness.py` 評估，不放寬門檻或執行校準寫入。真實 cron 發布端到端仍 **NOT VERIFIED**。DEC-155 後果句與 11-09 檔尾補註中對 tw_pmi 的同一推論已由上述必要資料集更正。
>
> **安全下一步**：每次先做 LIVE GitHub Verification Gate；五頁 UI2 HTML 設計須舊 UI 功能盤點、三方案與使用者 Visual Gate，不擅動正式資料／公式／Risk Cap；季校準只做無寫入測試。下方 2026-11-07 的 Active Gate 與大段舊快照**原文保留為歷史**，若與本段不一致，仍以 LIVE GitHub／現行程式／DEC 為準。
<!-- CURRENT_RESUME_SNAPSHOT_2026_11_09:END -->


<!-- HANDOFF_HISTORY_SEGMENT:END lines=7-16 -->

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=e55d33f1 lines=32-89 -->

## 0. 短版交接（現行，2026-10-22）

> 📌 **2026-11-12 REORG3C-REF-SYNC（舊標題與歷史原文不改）**：本節的「現行，2026-10-22」僅為當時命名與分工規則，不代表其下 2026-10／11 舊接手快照仍有效；新對話請先即時驗證 GitHub，再讀**本檔最末尾**最新有效 Safe Handoff／Resume Checkpoint，並核對正式 DECISIONS／BACKLOG／PROJECT_STATE。早期 Safe Handoff 已部分逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`，其餘保留段亦是時點紀錄；依 DEC-172 D2、DEC-173 Q1／Q6 與客戶 REORG3C-REF-SYNC 授權。

> 依客戶 2026-10-22 裁示（DEC-068），本檔改為**短版交接**：只保存 current active work、blocker、next safe point、必要的 main／PR／CI 狀態。完整專案知識見 `docs/PROJECT_STATE.md`；未完成工作見 `docs/BACKLOG.md`；新對話啟動入口與讀序見 `PROJECT_RULES.md` 第 36 節（第 15 節是入口之後的程序本文）。**現況以本節與 GitHub 為準。**

> 2026-11-02 的 Freeze、Architecture、Semantic Correction 歷次交接在歷史分冊；裁示依 DEC-122～124。#997 稽核 m3 對 #996 逐字紀錄的更正可查[此版原文](https://github.com/linchen-20200325/my-stock-dashboard/blob/282983fa869a2dbd25f0401cf0338667dcc7545d/docs/HANDOFF.md#L34-L38)。下表既有必讀規則仍適用。

> 2026-11-03 的 Batch 2 接手稿亦已歸入歷史分冊。

> 📌 **2026-11-03 presentation 規格入口（DEC-128，append）**：**先讀 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` 與 `docs/DECISIONS.md` DEC-128**——它們是 New UI2 presentation 的唯一有效讀法（四頁 Human UI 不顯示完整 L2／L3、完整診斷集中 👤 資料健康度、UI VM ≠ Decision Digest）；⛔ 依舊 Wireframes L2／L3 expander 施工。

> 📌 **新永久規則（2026-11-03，DEC-126）**：**多元解法與最小成本決策規則**＝`PROJECT_RULES.md` **第 29 節**。一句話：遇到問題先在內部比較 ≥3 個方案、選 Minimum Sufficient Path，不得在同一路徑原地試錯或用更高模型／更多 Token 掩蓋錯誤路徑；僅 6 種情形才回報客戶 3 方案（須附推薦）。**啟動入口見 `PROJECT_RULES.md` 第 36 節；第 29 節是入口之後的程序本文**（原文逐字見 `docs/DECISIONS.md` DEC-126）。本段僅為索引，非規格 SSOT。

### 📌 Resume Checkpoint 索引（歷史；原標「現行」，啟動讀序現行見 `PROJECT_RULES.md` 第 36 節；2026-10-29 Phase 1 SSOT Reset／Contract Freeze；DEC-086 欄位＋DEC-109 索引要求）

> 2026-10-29 歷史 Resume Checkpoint（REORG3C-REF-SYNC）。當前 15 欄接手紀錄從檔尾查，下一步依 #1199、即時 main／PR／CI 及已核准裁示確認。

> **HANDOFF 只是索引，不是規格 SSOT**（客戶 DEC-109 二十六）；本節只指向正式文件。**GitHub 操作事實優先於本節；不一致時修正本節**（`PROJECT_RULES.md` 第 20 節、第 25 節事實軸）。本節以下全部內容為 **historical**——⚠️ **例外**：舊段中仍有效的**必讀規則不屬 historical**，例如「⛔ 禁止事件回音」、Hard Output Gate（DEC-104）、DEC-106（Model×Effort 不重複要求切換）、Scope Inflation Guard（DEC-103）；其效力以 `docs/DECISIONS.md` 各條為準，不因所在段落被標 historical 而失效。

| 欄位 | 內容（2026-10-29） |
|---|---|
| latest verified main SHA | **`3bbdaf0f`＝Phase 1 合併點**（PR #971 squash；撰寫時 `git fetch origin` 實查 main＝`3bbdaf0fa704501633b90ccd7675c2c1413c4ef9`）。⚠️ 之後 cron 會推進 tip，**一律以 `git fetch origin` 實查為準**，不引用本欄當前值。<br>~~**本 PR 合併後的 main**（以 `git fetch origin main` 實查為準；cron 會推進 tip）。PR base＝`978ecedc`（cron；parent＝#969 `71587857`，最後非 cron 合併）~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留） |
| current working branch | 交接後可為**任何新分支**。`ccr-6eace3b6-0gglrs` 在撰寫時已等於 main `3bbdaf0f`（僅加本 Safe Handoff docs commit，一般 push）；新 session 以 `git fetch` 實查為準。<br>~~`ccr-6eace3b6-0gglrs`（撰寫時基準 `55739129`＝`978ecedc`＋#970 commit `06a7a3e5` 的 merge；其上為 Phase 1 docs commits；一般 push，未 force）~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留） |
| current PR | **無**（Open PR 0；2026-10-29 以 GitHub REST 實查，**以 GitHub 實查為準**）。Phase 1＝**PR #971 已 squash 合併**（merge `3bbdaf0f`；Fast checks／Slow tests 皆 success）；**#970 已關閉為 superseded、未合併**，原貌只在 commit `06a7a3e5`，**不在 main 歷史**。<br>~~**head=`ccr-6eace3b6-0gglrs` 的 open PR（取代 #970）**（號碼以 GitHub 實查為準；以 **squash merge** 合併，`06a7a3e5` 不進 main 歷史）；**#970＝superseded，由總管關閉**（留言指向 commit `06a7a3e5`；#970 原貌只保存在該 commit）~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留） |
| current task／batch | Phase 1 已合併 #971（DEC-109／110）。Phase 2 完成步驟 0、1、2＋4、5，步驟 3 已取消。Migration Plan §12–15 保留實測基準 64fdeae、獨立 QA、mutation、已知缺口與零資料語意證明。<br>📌 **2026-10-30（Phase 3 步驟 0，有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：~~**Phase 3 步驟 0 完成（docs-only；`src/`、`tests/` 0 diff；未 commit）——「Phase 3 共用視覺元件」文字線框草稿＋客戶裁示表已產出，待客戶拍板。**~~（已被下方 📌 2026-10-30 客戶裁示取代；原文保留） 文件＝`docs/vnext/PHASE3_SHARED_COMPONENTS_WIREFRAME_2026-10-30.md`（現況實測、11 項元件線框〔桌機 1440×900／手機 390×844、冷啟動／已載入〕、與 W1～W9 關係、驗收與守衛計畫、未驗）。📌 **rev2（2026-10-30，有意識的更新，不是漏刪；決策者 AI 總管（內部））**：~~rev1 的裁示題 D1～D9~~（已被取代）依兩組獨立 QA（QA-B 合規、QA-A 事實）修訂為**七題：D1a（客戶裁示色：CTA、中性灰藍；light 中性值為 AI 暫選可推翻）、D1b（非客戶色與圓角的收斂時程：Phase 3 全站一次〔R15 原時程〕vs 延到 Phase 4～6 逐頁〔＝調整 R15 時程〕）、D3（chip 三族外觀；護欄虛線與既有虛線語意衝突，推薦實線粗框）、D5（迷你線與小倍數是否顯示數字）、D6（冷啟動次要圖空槽是否縮小）、D8（切換鈕樣式；舊頁程式註解記載的偏好〔註解標為 2026-08-27，無對應 DEC〕，新四頁請裁示）、D10（圖 A chip 6 顆：來源進摺疊／兩護欄合併／6 顆）**；D2 併入 D1b，D4、D9 移除（契約與內部自決已定），**D7（站殼間距）改為內部先量測、量到真值後才另送客戶**。📌 **rev3（2026-10-30，有意識的更新，不是漏刪；決策者 AI 總管（內部））**：依複審修訂——裁示表題幹與選項去除內部代號（出處移文末腳註）、D1b 題幹明寫「不回應＝R15 改為逐頁收斂」並引 DEC-109 二十四、D6 補「調整契約冷啟動字面」註記與 B 方案冷啟動線框、D8 改述為舊頁程式註解記載的偏好、tile 內允許一顆窗口 chip 並補 chip 合計上限、「不等距」改放摺疊「限制」段、補 D10 (b) 已載入線框與合併護欄 chip 的 kind 規則；題號與七題不變。修訂版未再經下一輪驗證。~~**拍板前不寫任何 UI code。**~~（已被取代）<br>📌 **2026-10-30（客戶裁示後，DEC-115）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新），依客戶 2026-10-30 裁示 DEC-115）**：**客戶已就 Phase 3 線框 §6 七題裁示：D1a=A／D1b=B／D3=A／D5=A／D6=B／D8=B／D10=(a)＋七項補充邊界**（`docs/DECISIONS.md` DEC-115；線框檔已改為『已核准』並新增 §6『裁示結果』；與裁示相左的草案內容就地標『未採用』）。契約 §4／§6／§8-4／§11／§14／§19／§22 已就地加註（D6 調整 §8-4 冷啟動字面、D1b 調整 R15 時程、D10(a) 調整圖 A chip 配額）。~~**current task＝Phase 3 步驟 1：新純字串模組 `src/ui_v2/compact.py`＋tokens 加性新增＋golden／mutation**（施工拆分與每步 DoD＝Migration Plan **§16**）。本批為 docs-only 落盤（`src/`、`tests/` 0 diff）；步驟 1 尚未開始。~~（已被下方 📌 2026-10-30 Phase 3 完成取代；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；原文保留）<br>📌 **2026-10-30（Phase 3 完成，待站殼裁示；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：**Phase 3 步驟 1～5 已處理**：步驟 1＝`src/ui_v2/compact.py`（#979 已合併）；步驟 2（`_ui_kit` 薄封裝）**判定不需要、未做**（compact 純字串已足；掛頁時由 Phase 4 以最小薄封裝處理，受鏈／z60 屆時以當時 main 重測；已登 BACKLOG）；步驟 3 站殼量測完成、**AI 總管判定屬整體 layout 變更 → 待客戶裁示（D7）**；步驟 4 D8=B 在 floor 1.56.0（及 1.59.2）成立（5 條硬性約束；`st.html` 剝 svg）；步驟 5 預覽與 Gate 元件層自評完成。本輪（工作樹、**未 commit**）另含 compact.py／test_compact.py 修正（`non-scaling-stroke`、孤立點 r=2.5、`TopN.more_chip()` 等）。結果＝Migration Plan **§17**。**Phase 3 唯一未結＝站殼間距客戶裁示（D7）**；本批不新增 DEC（裁示尚未發生）。 |
| completed in this batch | Phase 1（已合併 #971）：新文件 7 份＋baseline 截圖 15 張＋`tools/visual_fidelity/`；DECISIONS（DEC-109 逐字、DEC-110、DEC-111／112 補登、14 條舊 DEC 條頭標記、DEC-108 客戶原文補登、§5 取代鏈）；PROJECT_RULES 第 24～26 節＋第 7／11／19.11 節補註；PR 模板 Visual Fidelity 段；BACKLOG §5.1.16＋過期列更正；PROJECT_STATE §48；本索引；移除 #970 線框檔＋15 png；0 產品程式變更。本 Safe Handoff 追加：DEC-113／114、Migration Plan §11 預備實測、GOV-CHATTER 第二次復發紀錄（docs-only）。<br>📌 2026-10-30：Phase 2 步驟 0 實測寫回 Migration Plan §12（append-only；3 組單組實測＋總管自驗 ①②④，未經第二輪 QA）；BACKLOG 登 2 項 P2；0 產品程式／tests 變更。<br>📌 2026-10-30（步驟 5 與收尾）：Migration Plan §15（M1～M13 判定：M5／M6／M13 實跑必紅、M10 部分適用實跑、步驟 1 的 spark／fold_label mutation 重跑，共 18 個 mutation 無存活；其餘 N/A 待 Phase 3／`CV1-DR-12`）；零資料語意證明 a～g 以 main `59201e2` 對 `64fdeae` 實測；全套 fast lane 35366 passed／0 failed／46 skipped／185 deselected（slow）；docs-only。 |
| exact current stopping point | 歷史批次的 Phase 2 已收尾，Phase 3 七題見 DEC-115；站殼量測若屬整體 layout 變更，仍有獨立客戶 Gate。階段結果與限制見上方 current task／batch。 |
| next single action | Phase 1／2 的待合併、待開工與舊執行順序已結束。#970 已關閉、#971 合併；還原鏈、p02～p05 測試範圍、T1～T26、H 系列 caller、M11／M12 待 CV1-DR-12 與其他未覆蓋項見 Migration Plan §11–15。Phase 2 的模型／努力值依 DEC-113，啟動核對依 DEC-084／106。<br>📌 **2026-10-30（Phase 2 完成後）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：~~**下一唯一安全接手點＝Phase 3 步驟 0：重測 main、盤點 Shared Visual Components 規格並出文字線框草稿（含 W 點、版面差異、總管推薦）送客戶拍板；拍板前不寫 UI code~~（已完成：線框草稿已產出；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；現行見本欄末 📌 2026-10-30（Phase 3 步驟 0 完成後））（**Phase 3 以較嚴者為準：不論共用元件是否掛頁，寫 UI code 前先出文字線框供客戶拍板**）。**先讀 Migration Plan **§15**（含 15.1 的 N/A 待 Phase 3 mutation 清單、15.3 截圖 Gate 須恢復、`P1R-SPARK-TRUSTED-HTML`、`.blk-chips*` 尚無 CSS）；動工前 `git fetch` 重確認 main。Model×Effort：Phase 3 起判 Opus 5.5＋High，進入明確機械式實作後切 Sonnet 5.5＋Medium（依 Plan §1 與 DEC-084／DEC-106 開工前核對實際設定；DEC-113 對 Phase 2 的 Sonnet 5.5＋Medium 已隨 Phase 2 結束）。<br>📌 **2026-10-30（Phase 3 步驟 0 完成後）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：~~**下一唯一安全接手點＝等客戶就 `docs/vnext/PHASE3_SHARED_COMPONENTS_WIREFRAME_2026-10-30.md` §6 裁示表（rev2 七題：D1a、D1b、D3、D5、D6、D8、D10）拍板；拍板後才進 Phase 3 步驟 1：新元件模組 `src/ui_v2/compact.py`（純字串、無 streamlit）實作＋`compact_css()`（與 `page_css()` 分開）＋`_ui_kit` 薄封裝／`Basis` 合併。** 拍板前**不寫 UI code**；客戶不裁示者一律維持現況（各題「不裁示預設」見該檔 §6；D3 無現況可維持）。站殼間距（原 D7）**先做內部量測（步驟 1 前置工作項，無需客戶）**，量到真值後才另送客戶；若核准須獨立 PR＋全 Gate（Gate §5），且 `app.py` 受 z60 守衛。動工前 `git fetch` 重確認 main；先在 floor 1.56 wheel 實跑 `st.segmented_control` 等 API（`P1R-FLOOR-156-API`），Model×Effort 依 Plan §1 與 DEC-084／DEC-106 開工前核對。~~（已被取代：客戶已裁示，見下一句 📌）<br>📌 **2026-10-30（客戶裁示後，DEC-115）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新），依客戶 2026-10-30 裁示 DEC-115）**：~~**下一唯一安全接手點＝Phase 3 步驟 1：新純字串模組 `src/ui_v2/compact.py`（無 streamlit）實作＋`tokens.py` 加性新增（不改既有值，今天頁 `page_css()` byte-identical）＋golden／mutation（M1～M4、M7～M10、M14～M20）**~~（已被下方 📌 2026-10-30 取代；原文保留）<br>📌 **2026-10-30（Phase 3 完成後；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：**下一唯一安全接手點＝Phase 4 步驟 0**：`git fetch` 以**當時 main** 重測（`_ui_kit.py` 是否受還原鏈／z60、`TestStreamlitFloorCompatibility`、Phase 3 工作樹內容是否已合併），並出 **📊 市場頁文字線框（W2、W3、W9）送客戶拍板**——寫任何 UI code 前必須先拍板。**並行待辦（不阻擋 Phase 4 線框）**：站殼間距（D7）客戶裁示——AI 總管推薦方案 R（見量測報告 §5），裁示前 `app.py`／`shell_nav4.py` 0 行改動。；其後步驟 2（`_ui_kit` 薄封裝，若需要且不動受鏈檔）→ 3（站殼間距只量測）→ 4（D8 切換鈕 floor 1.56 獨立 venv 實跑）→ 5（離線靜態預覽）——**完整拆分與每步 DoD＝Migration Plan §16**。動工前：`git fetch` 重確認 main；以當時 main 重測 `_ui_kit.py` 是否受還原鏈／z60 守衛；**客戶授權依已核准範圍靜默施工**，Sonnet 5.5＋Medium 若符合最低必要設定直接繼續（核對實際設定，不重複要求切換，DEC-084／106）；僅在真正 Customer Decision Gate、Model×Effort 必須切換、需客戶手動操作、完整 Phase 3 完成、context 不安全時停手。**邊界**：D1a／D1b 不改任何既有色值；D3 護欄實線粗框、不得第四套視覺語言；D5 迷你圖不顯示數字；D6 Primary 同高、Secondary 缺資料縮一行且不隱藏 Missing；D8 膠囊先實跑 1.56、不成立退回 A 不請示、不升 floor；D10 兩護欄各自獨立、來源進摺疊；站殼先量測、屬整體 layout 變更才送客戶；W2～W9 維持原 Gate。<br>📌 **2026-10-30（Phase 4 步驟 0 完成後；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））**：~~上一個 📌「下一唯一安全接手點＝Phase 4 步驟 0（重測、出線框）」~~已完成（線框草稿已產出，docs-only）；**現行：下一唯一安全接手點＝等客戶就 `docs/vnext/PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30.md` §6 決策表（Q1～Q8：W9／`CV1-DR-12`、W2、W3、主圖形態、結論句位置、風險卡縮短行、手機第一屏）拍板**；拍板前**禁止**任何 Phase 4 UI code、動 `page_today.py`、提前做 Phase 5～7、提高 floor；Phase 3 結案（獨立 QA、PR CI、客戶實機點驗）仍待，不因本批改變。<br>📌 **2026-10-30（DEC-117 客戶裁示後；有意識的更新，不是漏刪；決策者 客戶（DEC-117）＋AI 總管〔事實更新〕）**：上句「等客戶拍板」已完成（Q1～Q8 已裁示）。**現行：下一唯一安全接手點＝等客戶回覆「改好了」（確認 Opus 5.5＋High 已切換）後，才開始 Phase 4 步驟 1 UI code（Migration Plan §20 P4-1）**；細節與禁止事項見第 0 節「📌 2026-10-30 DEC-117 客戶裁示落盤補註」。<br>📌 **2026-10-30（P4-1 實作後；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）**：客戶已回覆「改好了」，P4-1 已在分支本地完成（未 push）；**現行下一唯一安全接手點**見第 0 節「📌 2026-10-30 Phase 4 P4-1 施工後補註」（總管判定 C1-10／C1-9 ＋兩組 QA → PR → 才開 P4-2）。<br>📌 **2026-10-31（P4-2 圖區實作後；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）**：P4-2（📊 市場頁圖區：Primary 圖 A＋國際 small multiples＋圖 D compact＋圖 C 一行＋四段摺疊）已在分支 `ccr-c8ef17de-9tw7yt` 本地 commit（基底＝P4-1 main `4c1546b5`；未 push、未開 PR；中間批，Gate 未判）；逐條狀態＝線框 §10.8，PR 五段＝`docs/vnext/phase4_market/p4_2/PR_NOTES.md`。~~**現行下一唯一安全接手點＝P4-3（正式 Visual Fidelity Gate，Migration Plan §20）**~~（已被 📌 2026-10-31 P4-3 Gate 後取代：Gate 初判 ❌ FAIL；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；見第 0 節「P4-3 Gate 後」列）：先兩組獨立 QA 複驗 P4-2 全批 → push／開 PR／CI 綠，再以 P4-2 量測（`p4_2/_measure_p4_2*.json`）判 Gate；登記待 Gate 呈現：圖 D 手機容器 723px、Primary 手機在第一屏下方（Q7 例外）、手機圖例單行被裁（`P1R-P4-PRIMARY-LEGEND-MOBILE`，P4-1 既有）。⛔ 不得在 P4-3 前標 Stage complete／結案 BACKLOG。⚠️ 全部為實作組單組產出，未經第二組驗證。 |
| tests／CI 已完成 | **PR #971 CI 雙綠**：Fast checks／Slow tests 皆 success（`3bbdaf0f` check-runs，2026-10-29 `gh api` 實查）。Phase 1 撰寫組沙箱實跑（歷史，單組）：base＝32688 passed／1 failed（已知環境失敗 `test_batch_z59` markdown_it）；本批＝32686 passed／3 failed——另兩項（`test_ui_state_model`、`test_vix_honesty`）失敗訊息指向工作目錄內未追蹤的 `.claude/worktrees/agent-*/` 副本，非本批改動。本 Safe Handoff 為 docs-only，另跑讀治理文件的測試（結果見 commit／回報）。<br>📌 2026-10-30（步驟 5）：全套 fast lane（`pytest tests`，預設 not slow）35366 passed／0 failed／46 skipped／185 deselected，938.9 s；main `59201e2` 的 Fast checks／Slow tests 以 `gh api` 實查皆 success；18 個臨時 mutation 全被抓到（`src/` 已還原）。 |
| tests／CI 尚未完成 | ~~Phase 2 尚未開始~~（已被 📌 2026-10-30 取代：步驟 0 已完成，~~步驟 1～5 尚未開始~~（已被取代：步驟 1、2＋4、5 已完成，步驟 3 已取消））（無待驗施工）；客戶實機點驗（NAV1／XV-ASOF／UI-M／UI-T）仍待。<br>~~本 PR 的 GitHub CI（Fast checks／Slow tests）；客戶實機點驗（NAV1／XV-ASOF／UI-M／UI-T）仍待~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留）<br>📌 2026-10-30（步驟 5 與收尾）：slow lane（AppTest）本次沙箱未跑；1440／390 截圖 Gate 未做（Phase 2 以 byte golden＋QA 差分替代，限制見 Plan §15.3）；手機與 Streamlit Cloud 未驗；客戶實機點驗仍待。 |
| unresolved true Stop Gates | **無新 Gate**。既有 open 客戶項（不變）：過期價是否計入市值／損益／停利（XV 報告 G4）、`XV-OLDUI-AI-CARD-HOLD`、`FX-CANONICAL-GATE`、`FUND-REPO-XVIEW-AUDIT`、RS-2、AB-2b（`BP-DR-20`）、AB-4w（HI-5）、`RC-VISIBILITY`、舊 UI Removal Gate、台股／國際趨勢正式定義、EPS×PE、產業趨勢新來源、HI-1～HI-6、`CV1-DR-04`（`PROCESS.md` §1 vs 五檔讀序）、`UIT-S9-NO-POINTER`（非阻擋一句話）、客戶實機點驗；未來 Gate（本 phase 不問）：`P1R-GOOGLE-LOGIN-SIDEBAR-GATE`、`CV1-DR-12`（`CLAUDE.md` v3 §00「固定 3 欄」vs KPI／Hero 4 欄；Phase 4 線框 W9）；各 UI phase 線框待客戶拍板點 W1～W9（Presentation Contract §22；Phase 3～7 寫 UI code 前一律先出文字線框；含 **Phase 5「選股條件預設展開 vs 收合」`P1R-P5-WF-SCREEN-COND`**——DEC-107 預設展開維持有效，總管 2026-10-29 改判 R3）<br>📌 **2026-10-30（DEC-115）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新），依客戶 2026-10-30 裁示 DEC-115）**：Phase 3 線框七題（D1a、D1b、D3、D5、D6、D8、D10）**已全部裁示，不再是待客戶項**；仍成立的未來 Gate：站殼間距內部量測後若屬整體 layout 變更〔Migration Plan §16 步驟 3〕；W2～W9 維持原 Gate、不提前處理。 |
| uncommitted／unpushed work | ~~**無**（Safe Handoff commit 一般 push 後工作樹乾淨；以 `git status`／`git fetch` 實查為準）~~已被 📌 2026-10-30 取代（有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；已被 📌 2026-10-30 取代，原文保留）。現行：**本批 Phase 2 收尾 docs（Migration Plan §15、HANDOFF、PROJECT_STATE）於 PR 前尚未 commit（工作樹有 docs diff，`src/`、`tests/` 0 diff）；PR merge 後為「無」**（以 `git status`／`git fetch` 實查為準）<br>~~無（Phase 1 commits 提交後一般 push）~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留） |
| relevant evidence location | 見下方「新文件索引」；客戶原文＝`docs/DECISIONS.md` DEC-109（含同日前序 PCM 指示附錄）；#970 歷史＝**只在** PR #970 commit `06a7a3e5`（squash 後不進 main 歷史；冷啟動量測亦只在該處 → `P1R-COLD-START-BASELINE`） |
| recommended Model | **Phase 2＝Sonnet 5.5**（客戶 2026-10-29 於 Phase 1 後的最新指示，見 DEC-113）。📌 2026-10-30：**Phase 2 已結束，DEC-113 對 Phase 2 之降級（Sonnet 5.5＋Medium）隨之結束；Phase 3 依 Plan §1 與 DEC-084／DEC-106 開工時核對實際設定。**（有意識的註記，不是漏刪；決策者 AI 總管（事實更新））兩者並列、**以最新客戶指示為準**：~~DEC-110 R19／客戶 DEC-109 三十二原記載 Phase 2＝Opus 5.5~~（被 DEC-113 降級；R19 原文未改）。**只有**碰投資語意、Risk Cap、資料契約、重大架構衝突或其他 High Gate 才升回 **Opus 5.5**。Phase 3 起視情況（明確機械式 UI implementation 用 Sonnet 5.5；線框與規格判斷 Opus 5.5）；Phase 7＝**Opus 5.5**。 |
| recommended Effort | **Phase 2＝Medium**（最新客戶指示，DEC-113）；~~High（R19 原記載）~~；升 Opus 時配 **High**；Phase 7＝**High**。 |
| 殘留風險 | Phase 1 文件皆單組撰寫、未經第二組驗證：見 `docs/PROJECT_STATE.md` §48「限制」、Presentation Contract §21、Decision Digest Contract §2.1；量化上限為依 blueprint 的建議值；手機實機、Streamlit Cloud、1.56 floor 未驗 |
| last checkpoint timestamp | 2026-10-29（Phase 1 已合併；Safe Handoff／Session Close 完成）<br>~~2026-10-29（Phase 1 撰寫完成；第二輪 QA 修正後）~~（2026-10-29 Safe Handoff 有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；上一值刪除線保留）<br>~~📌 2026-10-30（Phase 2 步驟 0 完成，待本 PR merge）~~（已被取代，見下一句）<br>2026-10-30（Phase 2 步驟 5 與收尾完成）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新））。<br>2026-10-30（Phase 3 步驟 0 客戶裁示落盤，DEC-115；docs-only）（有意識的更新，不是漏刪；決策者 AI 總管（事實更新），依客戶 2026-10-30 裁示 DEC-115）。 |
| **新 UI 規則核心（必讀；精簡索引，全文見出處）** | 規範全文＝`docs/vnext/PRESENTATION_CONTRACT_vNext_2026-10-29.md`（含 §22）、`docs/governance/UI_VISUAL_FIDELITY_GATE.md`、`PROJECT_RULES.md` 第 24～26 節、客戶原文 `docs/DECISIONS.md` DEC-109。要點（逐條保留）：<br>• **簡化 UI 不簡化判斷**（Presentation Simplification must never reduce AI Decision Context）<br>• **圖表 > 數字 > 短句 > 長文字**（Visual Priority ≠ Visual Quantity）<br>• **每頁 Visual Budget**：1 Primary＋≤2–3 Secondary<br>• **第一屏五問**（契約 §3；出處為準）<br>• **L1／L2／L3 三層**資訊（第一屏／展開／明細）<br>• **Missing 不得偽裝 0／中性／HOLD／安全**（`CLAUDE.md` §1；DEC-101）<br>• **Data View ≠ Decision Context ≠ AI Output**<br>• **One AI Brain, Many Data Views**（`docs/vnext/ONE_AI_BRAIN_BOUNDARY_vNext_2026-10-29.md`）<br>• **UI Stage 必須 CI 綠＋Visual Fidelity PASS**；**desktop＋390px mobile 驗收**<br>• **W1～W9 未拍板項不得自行決定**：見 Presentation Contract §22、BACKLOG `P1R-P3-WF-CUSTOMER-COLORS`／`P1R-P4-WF-POINTS`／`P1R-WF-FOLD-LABEL`／`P1R-P5-WF-SCREEN-COND`／`P1R-P5-WF-POINTS`／`P1R-P6-WF-TWO-SCALES`／`P1R-P7-WF-CHANGE-RANK`、`CV1-DR-12`（W9） |
| 本對話 Phase 2 預備實測（**未完成、單組、未經第二組驗證**） | 前一對話在 Phase 2 步驟 0 做了 H1～H35＋T1～T26 的預備實測（AST 窮舉＋抽查；未跑 pytest），濃縮存於 `docs/vnext/PRESENTATION_MIGRATION_PLAN_2026-10-29.md` **§11**。⚠️ 只當線索，**下一個 session 必須以當時 main 重測**；不是 Phase 2 實作，~~也不構成步驟 0 完成~~（已被 📌 2026-10-30 取代：步驟 0 已於 2026-10-30 完成，見 Migration Plan §12）。BACKLOG 去處＝`P1R-PHASE2-HELPER-TEST-MIGRATION` |

**必讀順序**：→ 現行見 `PROJECT_RULES.md` 第 36 節（Claude 角色唯一現行啟動入口）；原 2026-10-29 順序（`git fetch` 實查 GitHub → `CLAUDE.md` → `PROCESS.md` → `PROJECT_RULES.md` → `docs/DECISIONS.md` → 正式契約 → `docs/PROJECT_STATE.md` → `docs/BACKLOG.md`）降為歷史，不再另列。

**禁止事項（摘要；以出處原文為準）**：⛔ 依 #970／DEC-108 線框或較早 Presentation／Wireframe 規則施工（DEC-109 一）；⛔ 把 #970 當 production baseline；⛔ **不得在 Decision Digest contract 未凍結前直接開始寫新的 LLM prompt／glue**（客戶原文 DEC-109 三十一）——本批已凍結最低概念契約，但 **v2 schema（A1～A7）定案前不寫新 prompt／glue**；⛔ 每個 UI phase 未出文字線框、未經客戶拍板前寫 UI code（`CLAUDE.md` v3 §03-2 ①）；⛔ 新資料源／投資公式／趨勢公式／Risk Cap 算法／EPS×PE production rule／投資語意變更（DEC-109 三十）；⛔ 自行增刪頂層頁（DEC-109 十）；⛔ 改 `CLAUDE.md`／`PROCESS.md`（無授權）；⛔ 改刪舊 UI（DEC-019／020）；⛔ 過程訊息（Hard Output Gate，DEC-104）；⛔ force push。

**新文件索引**：
- Presentation Contract＋Visual SSOT：`docs/vnext/PRESENTATION_CONTRACT_vNext_2026-10-29.md`
- Visual Fidelity Gate：`docs/governance/UI_VISUAL_FIDELITY_GATE.md`（工具 `tools/visual_fidelity/`）
- Visual gap audit（baseline）：`docs/vnext/visual_fidelity/phase1_baseline/VISUAL_GAP_AUDIT_2026-10-29.md`
- Decision Digest Contract：`docs/vnext/DECISION_DIGEST_CONTRACT_vNext_2026-10-29.md`
- One AI Brain Boundary：`docs/vnext/ONE_AI_BRAIN_BOUNDARY_vNext_2026-10-29.md`
- Supersede Map（含 #970 處置、清理 A／B／C／D、刪除 vs 保留、程式碼內客戶裁示盤點）：`docs/vnext/PHASE1_SUPERSEDE_MAP_2026-10-29.md`
- Migration Plan（Phase 2→7）：`docs/vnext/PRESENTATION_MIGRATION_PLAN_2026-10-29.md`
- 治理：`PROJECT_RULES.md` 第 24～26 節；`.github/PULL_REQUEST_TEMPLATE.md`「Visual Fidelity Gate」段
- 現況知識：`docs/PROJECT_STATE.md` §48；未完成工作：`docs/BACKLOG.md` §5.1.16

⚠️ 揭露（`CLAUDE.md` §-2 規則 6）：本索引由 Phase 1 撰寫組單組撰寫，未經第二組驗證；「無新 Gate」「既有 open 客戶項」清單依 BACKLOG／舊 Checkpoint 轉錄，非窮舉。


<!-- HANDOFF_HISTORY_SEGMENT:END lines=32-89 -->

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=e55d33f1 lines=102-114 -->

### 📌 出聲例外與 Model×Effort（已併入單一本文）

- 出聲例外唯一本文在 `PROJECT_RULES.md` 第 3 節（現行＝#1199 c7439171240：全角色靜默，階段完成不出聲）；Model×Effort「已符合 → 靜默繼續，不符才停」本文見 `docs/DECISIONS.md` DEC-106（重申 DEC-084，`PROJECT_RULES.md` 第 18 節）。原 2026-10-28／10-29 的「禁止事件回音」「Hard Output Gate」「Model×Effort 靜默」重述段已於 2026-12-05 取代制移除（內容不減：本文仍在上述兩節，歷史在 git 與 `docs/DECISIONS.md` DEC-104／106）。

### 📌 必讀規則：Scope Inflation Guard（客戶 2026-10-28，DEC-103；append-only）

- 開任何 Stage 前先讀 `PROJECT_RULES.md` **第 23 節**：新發現分 P0／P1／P2；P0 可插隊、P1 依主線排程、**P2 只能登記不得插隊**；不阻擋主線者只進 BACKLOG、不開新 Stage；不取代既有安全 Gate（以該節原文為準）。

**交接治理教訓（2026-10-27，AI 總管；單組，未獨立驗證）**：
- `PROJECT_RULES.md` 第 37 節（原 `CLAUDE.md` §-2）：依 37.9 第 4 條（原 §-2.T 第 4 條），簡單任務總管直接施工、複雜任務才派子代理（原「所有寫入都派子代理」已收斂）；規則 3／6 複驗不變，總管自己複驗回報；子代理也會錯、過度自信（AB-1 WIP 即為未驗證草稿）。
- 沙箱缺 `markdown_it`：fast lane 須 deselect 1 項（待 CI 實跑）。
- 推送只用一般 push（不 force；分類器會拒絕 force）；遠端分支可能在 squash merge 後殘留舊歷史 → 以 `git merge -s ours origin/<branch>` 對齊，不用 force。


<!-- HANDOFF_HISTORY_SEGMENT:END lines=102-114 -->

<!-- HANDOFF_HISTORY_SEGMENT:BEGIN src=docs/HANDOFF.md base=e55d33f1 lines=162-1723 -->

## 最新接手點（2026-11-10 晚，Issue #1121；只追加）

- **基準**：main `f4d86b4f`（`f4d86b4f9b45832cb784895342cecd5f9305c48b`）。cron 會推進 main，接手前先做 LIVE GitHub Verification Gate。
- **本批**：docs-only PR（**PR #1122，Draft；合併後補一行結果**）。內容＝三份新文件 `docs/vnext/NEWUI2_CAPMAP_3COL_2026-11-10.md`、`docs/vnext/NEWUI2_CUTOVER_GAP_MATRIX_2026-11-10.md`、`docs/vnext/NEWUI2_EPS_AND_DIGEST_ONEBRAIN_RESEARCH_2026-11-10.md`，加上 DECISIONS（DEC-158）／BACKLOG／本檔的純追加。三份文件皆單組產出、未經第二組獨立複驗；客戶裁示為轉錄，非逐字、非 QA PASS。
- **不可動項**：D1 僅定 FRED `DGS10` 口徑，不得實作 adapter／來源／排程／UI 接線；VIX、利差、PMI 維持空槽；不新增 cron；EPS 僅唯讀研究；Digest F／OneBrain G 暫列切換前置，OneBrain runtime 不動；#1119 HOLD；不 cutover、不刪碼。ETF Managers 2026-11-16 20:00 UTC 真實 Actions PR 與 Cloud UI2 仍 **NOT VERIFIED**。
- **下一個唯一安全工作**：等 QA／合併後，由客戶裁示下一階段；無裁示前不動工（`CLAUDE.md` §-1）。
- **舊快照說明**：前段快照（如 2026-11-09 的「Open PR 0」、#1038 Draft 等）已被本段取代，**僅為歷史紀錄，未刪除**。

### Issue #1121 合併後同步（2026-11-10）
- PR #1122 已 squash 合併，main `e43482188145b9dc4d75786dd32c151013f41a09`；取代前一段「PR #1122 Draft」措辭。同 head `4945c9d1` 原生 CI 5 項全 success（pytest fast、AppTest slow、ui2-browser 1.56.0／1.59.2、gate）；非作者獨立 QA PASS（14 項抽查，3 項 minor 措辭已修於 `4945c9d1`）；mergeable clean、0 未解決討論串。
- 仍 **NOT VERIFIED**：Cloud UI2、真機、ETF Managers 2026-11-16 20:00 UTC 真實 Actions PR。
- **下一個唯一安全工作**：等客戶裁示（EPS Gate E-0~E-6、Digest F／G 方案 P-1~P-4、D1 實作授權）；#1119 HOLD。


## 最新接手點（2026-11-11，Issue #1127 P-4；只追加）

- **基準**：main `5f98154c`（`5f98154c5bf4c4df3279855298e7778427420403`，Issue #1127 授權時的 main）。cron 會推進 main，接手前先做 LIVE GitHub Verification Gate。
- **本批**：P-4 S7/S8 程式＋文件同步的 PR（**PR 號待補**；分支 `ccr-588f897e-7wzywe`；原版 `7cfeb31d`，獨立 QA 共三輪皆發現問題並回修：第一、二輪 `571302e1`／`95bcf809`，第三輪 `50da5574`／`8dc1ddf0`）。授權範圍轉錄自 Issue #1127（非逐字）；設計決定見 `docs/DECISIONS.md` DEC-159（採側車、不升 Digest v2；設計決定為 AI 總管內部技術決策，非客戶裁示）。
- **第三輪重點（DEC-159 第 3、4 點）**：builder 每個站內掃描列必歸入互斥窮盡分類（分割恆等式 `rows_total == 候選 + non_action + not_held + excluded_invalid + unrecognized + unmatched + non_mapping`；`duplicate_rows` 為疊加計數）。`DigestCoverage` 欄位：`station_rows_unmatched`（由 `actions_unmatched_dropped` 更名，未發布）、`station_non_mapping_rows`、`holdings_non_mapping_rows`、`unrecognized_action_code_rows`、`duplicate_station_ticker_rows`、`holdings_without_station_row`、`digest_holdings_available`／`digest_actions_available`。`is_complete` 要求九個計數全 0＋兩旗標 True＋四段 used，**不判斷新鮮度**。
- **新檔／改動清單**：
  - 新增 `shared/decision_digest_coverage.py`（L0；`DigestCoverage`，`digest_coverage.v1`，尚未發布、三輪回修皆無升版）
  - 新增 `src/services/decision_digest_assembly.py`（L3；`assemble_digest`、`AssembledDigest`，建構時交叉驗證 coverage 與 digest）
  - 修改 `src/services/decision_digest_builder.py`（純加性：`plan_action_selection`、`ActionSelectionPlan`、共用掃描 `_scan_action_rows`／`_ScanResult`；24000 組隨機輸入與舊版逐位元相同）
  - 新增 `tests/test_decision_digest_coverage.py`、`tests/test_decision_digest_assembly.py`（合計 364 條）
  - 文件純追加：`docs/DECISIONS.md`（DEC-159）、`docs/BACKLOG.md`、本檔
- **測試狀態（據實）**：作者自跑 1361 passed（digest 相關＋c3 分層）。**獨立 QA 第四輪與原生 CI 結果待補**；三輪 QA 皆為發現問題非 PASS；尚未合併，不得寫成已通過。
- **不可動項**：Open 資料 PR **#1124（macro-history）、#1125（sector-flow）、#1126（macro-forward-test）禁止順手合併／改寫／rebase**（#1126 歷史曾有 PIT 失敗契約，須獨立驗證）；**#1119 維持 HOLD**；Digest v1 凍結契約（`SCHEMA_VERSION`／`MAX_ACTIONS`／列舉／既有 `shared/decision_digest*.py`）不得動；不建 production caller；不碰舊 UI、正式路由、Actions、Secrets、Risk Cap、D1～D5、EPS、OneBrain。
- **已知限制**：裸 `DecisionDigest` v1 仍無 omitted 欄位，完整性只在 coverage 側車；嵌入 Digest 屬未來 v2 Decision Gate。`AssembledDigest` 不防惡意偽造（total／omitted／excluded／unmatched 等在 digest 看不到）；零行動／`station_rows=[]` 一律 `is_complete=False`（v1 無法區分「沒事做」與「判不出來」，需 Digest v2）；證據被拒用時 `station_rows` 列層級型別錯誤不 fail loud；ticker 精確字串比對；`held` 缺失視為 not_held（與 builder 既有行為相同）；premium／cruise 在 builder 內為字串複本（有一致性測試）；risk_cap 舊快照仍 complete、`as_of` 如實揭露（`is_complete` 不判斷新鮮度）；無 production caller。側車的 `excluded_invalid_rows` 與契約 §6 A7、`segments` 與 A6／A1 語意部分重疊，A6／A7 仍未完成，不得形成第二個 SSOT。P-4 完成 ≠ Stage F／C1～C7 通過；Cloud UI2、ETF Managers 2026-11-16 20:00 UTC 首次排程、資料 PR #1124～#1126 PIT 皆 **NOT VERIFIED**。
- **下一個唯一安全工作**：等客戶裁示（P-1 其餘、v2 嵌入式 coverage 的 Decision Gate）；無裁示前不動工（`CLAUDE.md` §-1）。

- **2026-11-11｜P-4 合併後更新（只追加；以本段取代上一批「PR 號待補／獨立 QA 第四輪與原生 CI 待補／尚未合併」舊句之效力——有意識的更新，舊句保留不改）**：PR **#1128 已 squash 合併**，main `720ccbed420da1e7c6066d81c20ce71698f4bf1d`（head `05d2733c`）；同 head 原生 CI 5 項全 success（Fast pytest、AppTest slow、ui2-browser 1.56.0／1.59.2、gate），mergeability clean、0 未解決討論串。獨立非作者 QA 共四輪（前三輪發現問題並回修；第四輪 PASS：約 7 萬組 oracle、3 萬組新舊 builder 逐位元比對、25 突變 0 存活，無 blocker／major）。
- **據實揭露**：最後一個 commit（`tests/test_d3e_mrev_fail_cache.py` 的 `frozen_now` 補釘 `tw_now`，6 行，日期相依測試缺陷，2026-11-11 起 main 紅燈；`TEST-DATE-DEP-1` 已登記）僅由作者端驗證＋突變，**未另送獨立 QA**。
- **仍 NOT VERIFIED**：Cloud UI2、真機、ETF Managers 2026-11-16 20:00 UTC 首次真實 Actions PR、資料 PR #1124～#1126（PIT）。P-4 完成 ≠ Stage F ≠ C1～C7 通過；`assemble_digest` 無 production caller。#1119 維持 HOLD。
- **下一個唯一安全工作**：等客戶裁示（P-1 其餘、v2 嵌入式 coverage Decision Gate、EPS Gate、D1 實作授權）；無裁示前不動工（`CLAUDE.md` §-1）。

- **最新接手點（2026-11-11，Issue #1130；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-160 轉錄，非客戶逐字、非 QA PASS）**：
  - **基準**：main `8df4797d898f7002ff6c55a3fa6c3b2371a93720`；**本批 PR 號待補**。本批為 docs-only 研究：新增 `docs/vnext/STAGE_F_HEADLESS_INPUT_AND_STALE_SEMANTICS_2026-11-11.md`（headless 輸入／授權矩陣、A2 stale 語意、Digest v2 B＋M1 方向、Gate G-F1～G-F6）；單組撰寫，未經第二組複驗。
  - **不可動項**：Open 資料 PR **#1124／#1125／#1126** 禁止順手合併／改寫／rebase；**#1119 維持 HOLD**；OneBrain、EPS、D1～D5、UI2 切換、舊 UI 刪除一律未授權；Digest v1 凍結契約未動、無 production caller。
  - **仍 NOT VERIFIED**：Cloud UI2、真機、ETF Managers 2026-11-16 20:00 UTC 首次真實 Actions PR、資料 PR #1124～#1126（PIT）。P-4 完成 ≠ Stage F ≠ C1～C7 通過。
  - **`TEST-DATE-DEP-1` 結果（作者端驗證，獨立 QA 待補；細節見 `docs/DECISIONS.md` DEC-160「裁示 4 執行結果補記」）**：測試端 +8／-1 於 `tests/test_c1_observability.py`（`os.utime` 對齊 pickle mtime）＋新增 `tests/test_date_dep_boundaries.py`（51 測試：公告延遲＝次月 11 日、當日／前一日、跨月含 2028-02-29、跨年；`no_real_clock` 證明只用注入 `as_of`；窄範圍時鐘模擬 2026-12-15／2027-01-15 皆綠）；未改正式程式。⚠️ **更正**：先前（Issue #1127 研究留言、先前 QA）稱 `TestPcrSource::test_old_pickle_returned_as_is` 於 2026-12-01 起轉紅——複查在真實時鐘與多種偽裝至 2026-11-11～2027-01-15 皆通過，**無真實日期相依**；紅燈最可能來自只偽裝 `time.time`、檔案 mtime 仍為真實時間的不一致偽裝（推測，未核對當時偽裝）；`os.utime` 僅為防禦性加固。已確認的日期相依測試只有 `test_d3e_mrev_fail_cache`（#1128 已補釘；`frozen_now` 只釘 `as_of`＝2026-09-28，延遲常數突變 0／9／11／12 使邊界測試紅 26／19／20／20 項、契約 grace 0→7 紅 7 項）。**NOT VERIFIED**：真正 libfaketime／freezegun（環境無）、未掃全 repo、其他測試檔日期相依未掃、單組驗證。
  - **下一個唯一安全工作**：等客戶裁示 G-F1～G-F6；無裁示前不動工（`CLAUDE.md` §-1）。

- **最新接手點（2026-11-11，Issue #1132；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-161 轉錄，非客戶逐字、非 QA PASS）**：
  - **基準**：main `3cf13a02`；**本批 PR 號待補**。本批為 docs-only：新增 `docs/vnext/STAGE_F_GF1_HEADLESS_MARKET_CONTRACT_2026-11-11.md`（G-F1 方案 A：契約矩陣、缺口、對前份研究的二次核對更正、下一階段三方案）；兩位獨立 agent 二次核對，仍屬 agent 產出、未經人工複驗。
  - **更正（追加，舊段不改）**：上一段「Issue #1130」接手點寫「本批 PR 號待補」；實際 PR 為 **#1131**，已於 main `3cf13a02` squash 合併（同 head `07ad5909` 原生 CI 5 項 success，兩位獨立 QA PASS）。
  - **不可動項**：資料 PR #1124／#1125／#1126（PIT）；#1119 HOLD；D1～D5；OneBrain；Risk Cap；廣度旗標 `BREADTH_PROXY_SCORING_ENABLED`；runtime 接線；P-1／Digest v2／production caller。
  - **仍 NOT VERIFIED**：各上游授權／再散布、Cloud UI2、真機、ETF Managers 2026-11-16 20:00 UTC 首次排程。完成本批 ≠ Stage F ≠ C1～C7 通過。
  - **下一個唯一安全工作**：等客戶裁示（方案 2 前置問題、G-F2～G-F6）；無裁示前不動工（`CLAUDE.md` §-1）。

- **最新接手點（2026-11-11，Issue #1134；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-162 轉錄，非客戶逐字、非 QA PASS）**：
  - **基準**：main `a6155dde`；**本批 PR 號待補**。本批為 docs-only：新增 `docs/vnext/NEWUI2_MARKET_CHIPS_OLD_UI_FIRST_MAPPING_2026-11-11.md`（三大法人／融資／板塊資金的 Old → Legacy New → UI2 能力對照、接線提案、A1／A2／A3 比較）；DECISIONS 追加 DEC-162；BACKLOG 追加。未改任何程式或測試。
  - **更正（追加，舊段不改）**：上一段「Issue #1132」接手點寫「本批 PR 號待補」；實際 PR 為 **#1133**，已於 main `a6155dde` squash 合併（同 head `90c33509` 原生 CI 5 項 success；兩輪獨立 QA：第一輪 FAIL 已修，第二位複驗 PASS）。
  - **不可動項**：資料 PR #1124～#1126（PIT）；#1119 HOLD；D1～D5；OneBrain；Risk Cap；廣度旗標；runtime 接線；P-1／v2／caller；UI2 切換。
  - **下一個唯一安全工作**：等客戶裁示（線框位置、inst 僅外資、正負值色彩語意是否沿用（現碼負值紅）、是否納融資）；無裁示前不動工（`CLAUDE.md` §-1）。

## 最新接手點（2026-11-11，Issue #1136；只追加）

- **基準**：main `5eef8863`。cron 會推進 main，接手前先做 LIVE GitHub Verification Gate。
- **本批**：docs-only 文字線框草案 PR（**PR 號待補**；分支 `ccr-588f897e-7wzywe`）。授權範圍轉錄自 Issue #1136（非逐字）；見 `docs/DECISIONS.md` DEC-163、`docs/vnext/NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md`（草案，待客戶正式拍板；**不是經驗證畫面，真機／Cloud 未驗**）。
- **更正（追加，舊段不改）**：上一段「Issue #1134」接手點寫「本批 PR 號待補」；實際 PR 為 **#1135**，已於 main `5eef8863` squash 合併（同 head `ba99bca5` 原生 CI 5 項 success、獨立 QA PASS）。
- **不可動項**：資料 PR #1124～#1126（PIT）；#1119 HOLD；D1～D5；OneBrain；Risk Cap；廣度旗標；runtime 接線；P-1／v2／caller；UI2 切換；A2 步驟 2 程式施工。
- **下一個唯一安全工作**：等客戶對線框正式拍板（G-1～G-10）；無裁示前不動工（`CLAUDE.md` §-1）。

## 最新接手點（2026-11-11，Issue #1138；只追加；不改既有段落；依據 Issue #1138 轉錄，非客戶逐字、非 QA PASS）

- **基準**：main `838f667a`（#1137 squash 合併後）。cron 會推進 main，接手前先做 LIVE GitHub Verification Gate。
- **本批**：Issue #1138 雙線 tests-only／docs 追加的 PR（**PR 號待補**；分支 `ccr-588f897e-7wzywe`）。獨立 QA 與原生 CI：**待補**（NOT VERIFIED，不得寫成已通過）。
- **兩條線各自的 tests-only 檔（FACT，收集數已實測；production 0 改動）**：
  - Digest 不變性線：`tests/test_decision_digest_invariants_guard.py`（31 測試；C1 UI 狀態不變性、C2 全域 0 production caller〔Gate 開啟時須同步更新〕、C3 L0 動態 import 閉包）。
  - UI2 市場頁渲染線：`tests/test_ui2_market_render_guards_extra.py`（27 測試；無值卡片 blank＋『—』、真 0 vs missing、核心卡 id 多／少／顛倒／重複、kbar 狀態禁詞）。
- **production 發現**：審計發現的設計限制／疑似缺陷（a～i）已登記 `docs/BACKLOG.md`『Issue #1138 雙線結果』，**均未修、均待 Gate**，不屬 tests-only。審計為單組，未經第二組驗證。
- **#1137 已合併事實（FACT）**：squash 於 main `838f667a`；同 head `277292ea` 原生 CI 5 項 success。
- **不可動項**：資料 PR #1124～#1126（PIT）；#1119 HOLD；D1～D5；Digest v2／Stage G；舊 UI。
- **NOT VERIFIED**：瀏覽器／viewport 測試（沙箱無 Playwright）；`DataStatus` 六態與 schema candidate 五態措辭不一致未裁決。
- **下一個唯一安全工作**：等客戶對 G 表（見 Issue #1138 留言）裁示；無裁示前不動工（`CLAUDE.md` §-1）。

## 最新接手點（2026-11-11，Issue #1140；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-164 轉錄，非客戶逐字、非 QA PASS）

- **現在做到哪**：Issue #1140 三批完成——批 1 #1141（C1 價格≤0 一致拒用、C2 未來 `as_of` 不顯示負天數；main `907322aa0af9570fdcca9a496ffdc83e275bfdd3`）；批 2 #1142（融資＋板塊唯讀 L3 service，不接 UI；`1e5542a8`）；批 3 本 docs PR（Digest regime/light 相容性 Gate 研究＋DEC-164＋BACKLOG＋本段）。
- **main SHA**：#1141 合併為 `907322aa`、#1142 合併為 `1e5542a8`；本 docs PR 合併後的 SHA 以 GitHub main 為準。cron 會推進 main，接手前先做 LIVE GitHub Verification Gate。
- **Current Task**：無進行中施工。G-1～G-10 已裁（DEC-164）；兩個 L3 已有但**未接任何 UI**。
- **下一個唯一安全接手點**：**等待客戶裁示，無裁示則停手**（`CLAUDE.md` §-1）。需裁示項：
  1. **Digest A2 實作與否**（`DG-DIGEST-A2`）：見 `docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md` §9；AI 推薦 A2（**非客戶裁示**）。
  2. **UI2 市場頁「市場資金與籌碼」runtime 接線 Gate**（需新 Gate，含 G-F2～G-F6；**外資 L3 另案**；最低覆蓋率門檻 `I1140-COVERAGE-MIN` 待裁示）。
- **禁止事項**：不接 UI2 feed／section runtime、不上線、不做外資 L3、不改資料來源；不改 Digest v1 凍結檔、不升 v2、不建 production caller／OneBrain；不改位階／燈號／公式／PIT、Risk Cap、D1–D5、EPS、登入／OAuth／Sheet、舊 UI；不動 Actions／cron／Secrets；#1119 HOLD；#1124～#1126 禁止順手合併／改寫／rebase（#1126 PIT 未驗）；不得把 AI 推薦寫成客戶裁示。
- **先讀哪些 SSOT**：`CLAUDE.md`（§-2、§-1.5、§-1、§1）→ `PROCESS.md` → `docs/DECISIONS.md` DEC-164（並回看 DEC-157／DEC-160～163）→ `docs/BACKLOG.md`『Issue #1140』段（`I1140-*` 缺口）→ `docs/vnext/NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md`（G 表原題）→ `docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md`。
- **仍 NOT VERIFIED**：Cloud UI2、真機、Playwright／瀏覽器、資料來源授權／PIT、ETF Managers 2026-11-16 20:00 UTC 首次排程。

## 最新接手點（2026-11-11，Issue #1144 舊對話收尾；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-165 轉錄，非客戶逐字、非 QA PASS）

> 📌 **歷史快照（2026-12-05 標註）**：本段含「可直接貼用」接手提示語、舊讀序與「最終回報 ≤5 行」，皆為 2026-11-11 當時語句；**不得當現行**。現行讀序＝`PROJECT_RULES.md` 第 36 節（c7439095791）；階段完成不出聲、不另發最終回報（c7439171240）。

> **更正過期狀態**：上方「最新接手點（2026-11-11，Issue #1140）」第 1 項「Digest A2 實作與否（`DG-DIGEST-A2`）等待客戶裁示」**已過期**——客戶已於 Issue #1144 裁示**同意方案 A（A2）**，見 DEC-165。該段原文保留不改（歷史）。UI2「市場資金與籌碼」runtime 接線**仍未授權**。

- **現在做到哪（FACT，GitHub main）**：PR #1141（`907322aa0af9570fdcca9a496ffdc83e275bfdd3`）、#1142（`1e5542a87cdc0006a6535b34457f8b59a85f6baa`）、#1143（`7060cafe618ab93b0afd3d871397aec2071b2034`）均已合併。本交接 docs PR 合併後的 SHA **以 GitHub main 為準**，接手時 LIVE 重查，不得把本文任何 SHA 當最新。
- **Current Task**：**無進行中施工。**A2 builder 與 UI2 前置 Gate 研究皆為「已授權、尚未施工」。
- **下一個唯一安全接手點**：依 Issue #1144，先做 LIVE GitHub Verification Gate，再 ① **A 線**：Digest builder A2（`I1144-A2-IMPL`；Sonnet 5.5、Effort High、靜默巡航）；② **B 線**：UI2 runtime 前置 Gate 研究（`I1144-UI2-PREGATE`；docs-only）。兩線各自獨立 PR。
- **仍需客戶裁示（AI 不得代決）**：最低 coverage 門檻（`I1140-COVERAGE-MIN`）；`G-F2～G-F6`；UI2 runtime 接線 Gate；A3 配對一致性（`I1144-DG-A3`）；`market.health` 0–100 範圍（`I1144-DG-HEALTH`）；外資 L3。
- **不得自行做**：A3、health 範圍、改 `shared/decision_digest*.py` 凍結檔／`normalize_regime`／`get_macro_state`／Risk Cap；改 `real_feed.py`／VM／views／allowlist；接 UI／上線；外資 L3；新來源／API／排程；Digest v2、OneBrain runtime／provider、production caller；公式／燈號／D1–D5／EPS／廣度；OAuth／Sheet／舊 UI／正式路由；碰 #1119（HOLD）或 #1124～#1126；把 AI 推薦或授權寫成「已完成」。
- **先讀 SSOT 順序**：`CLAUDE.md`（§-2、§-1.5、§-1、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（第 32 節）→ `docs/DECISIONS.md` DEC-165、DEC-164（回看 DEC-157／160～163）→ `docs/BACKLOG.md`『Issue #1144』『Issue #1140』→ `docs/HANDOFF.md` 本段 → `docs/PROJECT_STATE.md` §70.6 → GitHub Issue #1144 → `docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md` → UI2／OneBrain 契約（`docs/vnext/DECISION_DIGEST_CONTRACT_vNext_2026-10-29.md`、`docs/vnext/ONE_AI_BRAIN_BOUNDARY_vNext_2026-10-29.md`、`docs/vnext/NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md`）。
- **研究文件有效讀法**：`docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md` §7.1／§9 的「等客戶裁示／本批不實作」已被 DEC-165 取代（客戶同意方案 A；A3 與 `market.health` 範圍除外）；研究文原文不改。
- **仍 NOT VERIFIED**：Streamlit Cloud UI2、iOS／Android 真機、Playwright／瀏覽器 viewport、TWSE／TPEX／FinMind 再散布授權、parquet `release_date`／PIT、ETF Managers 2026-11-16 20:00 UTC 首次排程、#1126 PIT。

### 舊對話已保存／未保存清單（本段撰寫時；FACT 除另標）

| 類別 | 內容 |
|---|---|
| **已保存（GitHub）** | main 上 #1141／#1142／#1143；Issue #1144（客戶裁示永久紀錄）；本 PR（DEC-165＋BACKLOG＋HANDOFF＋PROJECT_STATE；合併前仍只在 PR head） |
| **本地未推 commit** | 無；本交接 PR head 已 push（接手時以 GitHub 實況為準） |
| **未保存／未做** | A2 builder 實作、UI2 前置 Gate 研究文件（皆已授權、未施工） |
| **遠端 branches（全部保留，不刪）** | `auto/data-macro-forward-test`、`auto/data-macro-history`、`auto/data-sector-flow`（對應 open PR #1126／#1124／#1125）、`ccr-ed362375-uplnw7`、`claude/stock-dashboard-handoff-g9dtm0`、`data`、`docs/newui2-data-page-trend-onebrain-pdf-20261106`、`docs/newui2-hold-w11-draft-20261105`、`docs/newui2-top-five-nav-wireframe-gate-20261107`、`docs/stock-github-memory-governance-sync-20261106`、`v2` |
| **另有本 PR head** | `ccr-588f897e-7wzywe`（本交接 PR 的 head branch）；合併後由總管另判，**不在 cleanup 候選內** |
| **cleanup 候選** | 以上除 `main`／`data`／`v2`／`auto/data-*` 外的 handoff／docs branch 為**候選**；**皆未經核查是否可清理，僅列候選，待客戶授權；不是刪除授權**（`PROJECT_RULES.md` 分支清理規則：branch 清單屬狀態） |

📌 2026-11-14：本表已過期，以 DEC-186 與本檔檔尾「📌 決策閉環 Batch 1 後最新接手點」為準（有意識的更新，不是漏刪；上列各行一字未改；決策者 AI 總管〔事實更新〕）。

### GPT 新對話接手提示語（可直接貼用）

```
你是 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）的治理／驗收端（GPT）。你沒有舊聊天記憶，不得依賴 ChatGPT Memory。
1. 先重新做 GitHub Verification Gate：main 最新 SHA、Open/Draft PR（head、diff）、CI/QA 狀態、branches。GitHub 實況 > HANDOFF > PROJECT_STATE > 記憶；不得把任何文件內的 SHA 當成最新。若 main 尚無 DEC-165，改讀 Issue #1144 本文與 open docs PR（#1145）head 上的 DECISIONS／HANDOFF，並以 Issue 為準。
2. 再讀：CLAUDE.md、PROCESS.md、PROJECT_RULES.md（含第 32 節）、docs/DECISIONS.md（DEC-164、DEC-165）、docs/BACKLOG.md（Issue #1144／#1140 段）、docs/HANDOFF.md（Issue #1144 段）、docs/PROJECT_STATE.md（§70.6）、Issue #1144、docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md、以及相關 Active UI2／OneBrain 契約。
3. 分工：你負責治理、需求釐清、驗收與文件審查；Claude Code 負責實作與測試。嚴格分工，不自己動手寫 production code。
4. 已授權（尚未完成）：Digest builder A2（僅 decision_digest_builder.py::_market_section 白名單驗證＋反例測試）；UI2 runtime 接線「前置 Gate」唯讀研究。未授權：A3、market.health 範圍、UI2 接線／上線、外資 L3、Digest v2、OneBrain runtime/provider、production caller、公式/燈號/Risk Cap/D1–D5/EPS/廣度、OAuth/Sheet、舊 UI、#1119（HOLD）、#1124～#1126。最低 coverage 門檻與 G-F2～G-F6 仍待客戶裁示，不得代決。
5. 驗收時區分 FACT／INFERENCE／RECOMMENDATION，區分「已授權／已完成／NOT VERIFIED」；Cloud、真機、Playwright 未測一律 NOT VERIFIED。不把授權寫成完成。
6. 最終回報 ≤5 行（需客戶裁示時可超過，但只保留裁示所需資訊）。
```

### Claude Code 新對話接手提示語（可直接貼用）

```
你是 my-stock-dashboard 的 Claude Code 實作端（建議 Claude Sonnet 5.5；Digest 語意／跨域稽核 Effort High，純文件 Medium；靜默自主巡航）。無舊 session 記憶。
1. 動工前先 LIVE GitHub Verification Gate：git fetch；確認 main SHA、Open/Draft PR（#1124/#1125/#1126 不得碰）、branches、CI。GitHub 實況優先，不把文件內 SHA 當最新。若 main 尚無 DEC-165，改讀 Issue #1144 本文與 open docs PR（#1145）head 上的 DECISIONS／HANDOFF，並以 Issue 為準。
2. 讀：CLAUDE.md（§-2 派工與獨立複驗、§-1.5、§-1、§1）、PROCESS.md、PROJECT_RULES.md（第 9.0 Model/Effort Gate、第 32 節）、docs/DECISIONS.md（DEC-164/165）、docs/BACKLOG.md（Issue #1144/#1140）、docs/HANDOFF.md（Issue #1144 段）、docs/PROJECT_STATE.md（§70.6）、Issue #1144、docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md §7.1/§7.2、Decision Digest 與 OneBrain 契約。
3. 任務 A（Digest A2，已授權）：僅改 src/services/decision_digest_builder.py::_market_section；白名單由 shared/regime_arbiter.py::REGIME_LIGHT 推導 _VALID_REGIMES/_VALID_LIGHTS；strip().lower() 比對、合法 Fact.text 逐字保留；名單外非空值→INVALID；placeholder／is_loaded=False／無 stamp 維持 MISSING；加反例/正例/大小寫空白/fail-closed/等式 SSOT/mutation 測試。不做 A3、不夾帶 market.health 範圍。若會破壞合法值契約或原型 0 測試轉紅不成立→先停止並上報。
4. 任務 B（UI2 前置 Gate，已授權、docs-only）：唯讀查核 coverage／PIT／資料授權／缺口／G-F2～G-F6／I1140-* 阻塞等，產出研究文件與 3 方案比較；不改 real_feed.py／VM／views／allowlist／程式／測試；最低 coverage 門檻不得自設；缺 release_date 或找不到官方授權原文→NOT VERIFIED。
5. 禁止：改 shared/decision_digest*.py 凍結檔、normalize_regime、get_macro_state、Risk Cap、公式/燈號/D1–D5/EPS/廣度；Digest v2、OneBrain runtime、production caller；接 UI／上線／外資 L3／新來源/API/排程；OAuth/Sheet/舊 UI；#1119/#1124～#1126。
6. 流程：每線獨立 branch/PR；實作與驗收分離（非作者 QA）；同 head 原生 CI 全綠、mergeable clean、0 unresolved 才合併；合併後重查 main。context 不安全時依第 32 節先落盤再換對話。最終回報 ≤5 行；未驗證項明說。
```


---

## 最新接手點｜Issue #1144 執行完畢後（2026-11-11；只追加；依據 DEC-166；本 docs PR 號：#1147）

> **更正**：前段『Issue #1144 接手點』所寫「A2／研究已授權、尚未施工」**已過期**——A2 已完成（PR #1146，main `d4f7b3f6a64d177b7ee0953dc22563adf59120e4`），B 線研究文件已產出（`docs/vnext/UI2_RUNTIME_PREGATE_RESEARCH_2026-11-11.md`，獨立 QA PASS）。前段其餘內容（含完整 GPT／Claude Code 提示語）保留不改。

- **Current Task**：無。
- **下一個唯一安全接手點**：等客戶就 DEC-166 所列 Gate（最低 coverage、G-F2～G-F6、`WIRING-GATE`、A3、health 範圍、外資 L3）裁示；**無裁示即停手**（CLAUDE.md §-1）。AI 推薦方案 B 僅 RECOMMENDATION。
- **未授權**：UI2 runtime 接線、A3、health 範圍、外資 L3、Digest v2、OneBrain、production caller；#1119 HOLD、#1124～#1126 不碰。
- **NOT VERIFIED**：上游授權、PIT、Cloud、真機、Playwright、真實 macro_state。

**Claude Code 一行式接手**：先 LIVE GitHub Verification Gate，讀 DEC-166／DEC-165 與本段；無客戶新裁示不動工；完整提示語見前段『Issue #1144 接手點』，不重貼。
**GPT 一行式接手**：先 LIVE GitHub 驗證，區分已完成／已授權／未授權／NOT VERIFIED，等客戶裁 DEC-166 Gate；完整提示語見前段，不重貼。


## 最新接手點（2026-11-11，Issue #1144 後續「同意 B」；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-167）

- **更正前段**：前段『Issue #1144 接手點』與 DEC-166 結尾「等客戶裁 DEC-166 Gate」中的方案選擇，**客戶已裁示「同意 B」**（唯讀證據補強、不接線）；其餘 Gate 仍未裁。
- **已完成**：補充證據文件 `docs/vnext/UI2_RUNTIME_PREGATE_EVIDENCE_SUPPLEMENT_2026-11-11.md`（docs-only；PR #1148）。
- **停點**：`WIRING-GATE`。**不得**改程式／allowlist／real_feed／VM／views；**不得**自設 coverage 百分比；方案 A／C 僅未來候選，非施工授權。
- **待客戶**：`DG-COV`、`DG-PIT`、`DG-LIC`、`DG-SCOPE`、接線授權。**不要把 Digest／OneBrain 的 Gate（G-F2、G-F6、A3、health）當成市場頁前提。**
- **NOT VERIFIED**：上游授權（TWSE／TPEX 全部；FinMind 僅 README 三句）、PIT 發布日、休市表、Cloud、真機、Playwright。證據單組、未經獨立複驗。

**一行式接手**：先 LIVE GitHub Verification Gate，讀 DEC-167／DEC-166 與補充文件；無客戶新裁示不動工。


## 最新接手點（2026-11-11，Issue #1144 B8「NAS 中繼站備援」；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-168）

- **客戶指示 B8**：「如果連不上線，記得要用 NAS 中繼站，可以參考舊 UI 的方式。」僅授權唯讀查證，**不授權**改網路架構／Secrets／NAS Server／端點／認證／排程，不得自建第二套 Proxy。
- **已完成**：補充文件 §9（PR 號：#1149）。本環境 NAS 連線資訊**全未設定**（NAS_BASE_URL／NAS_RELAY_URL／NAS_API_KEY／NAS_PROXY_URL／PROXY_URL＝False）；沙箱 `HTTPS_PROXY` 是 agent proxy，不是 NAS，勿冒充。Direct 失敗、NAS 未測試、官方 GitHub 成功（僅 FinMind README）。
- **授權結論無變動**；`DG-LIC` 維持 NOT VERIFIED。**停點仍是 `WIRING-GATE`。**
- **待客戶**：貼條款原文／放行沙箱網域／提供已配置 NAS 的環境並授權唯讀 GET，三擇一或另議；以及 DG-COV／DG-PIT／DG-SCOPE。
- **一行式接手**：先 LIVE GitHub Verification Gate，讀 DEC-168／DEC-167 與補充文件 §9；無客戶新裁示不動工。


## 最新接手點（2026-11-11，Issue #1144 後續「Coverage 母體收斂＋官方條款證據」；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-169；本 docs PR 號：#1149）

> **更正前段**：前段（DEC-166／167／168 接手點）寫「等客戶裁 Gate」仍有效；本段補述客戶已授權的**第二批 docs-only 查證**已完成，Gate 一個都沒有關閉。**新的 GPT／Claude Code 接手點以本段為準。**

- **客戶原文**：「同意先收斂 Coverage 母體並補上 TWSE、TPEX、FinMind 官方條款證據。僅授權 docs-only 查證與 GitHub SSOT 更新；其餘 Gate 保持 HOLD。」
- **已完成**：補充文件 `docs/vnext/UI2_RUNTIME_PREGATE_EVIDENCE_SUPPLEMENT_2026-11-11.md` §10（母體收斂）、§11（授權矩陣）、§12（抽查降級＋殘餘阻塞＋下一步）。只追加，§1～§9 未動。
- **要點**：41 板塊＝窗口標籤聯集；3 偶發標籤窗口內僅 7 股日；個股／金額／市值覆蓋皆算不出（`net_amt_yi` 是法人淨買賣超，非成交金額）；RECOMMENDATION 暫不改母體、日後至少 COV-A 強制揭露、候選 COV-C、不選 COV-B。FinMind PARTIALLY VERIFIED（官方 GitHub Pages 原文，**≠TWSE／TPEX 條款**，其稱對外再散布須自行取得原資料機關授權）；TWSE／TPEX／data.gov.tw 官方站沙箱不可連，**維持 NOT VERIFIED**。
- **停點**：`WIRING-GATE`。**不得**改程式／資料／Actions／Secrets／`data_cache`／allowlist／real_feed／VM／views；**不得**自設 coverage 百分比或採用新母體；**不得**據此宣稱已取得再散布授權、已驗證 PIT、已同意接線。repo 公開與 `data_cache` 落地面（含 `industry_raw.json`）只陳述事實，**不做法律結論**，待客戶／法律專業判斷。
- **待客戶**：覆蓋口徑與偶發標籤處理（DG-COV）、是否商業／是否公開／原始列落地（DG-LIC）、時間語意（DG-PIT）、範圍（DG-SCOPE）、接線授權；解封條款查證的方式見補充文件 §12.4（貼條款原文／放行網域／提供已配置 NAS 環境並授權唯讀 GET／法務判斷）。
- **NOT VERIFIED**：TWSE／TPEX／data.gov.tw 授權、OGDL 原頁、FinMind 方案等級與官網即時版本、PIT 發布日、3 偶發標籤個股成因、Cloud／真機／Playwright。證據單組、未經第二組獨立複驗。

**Claude Code 一行式接手**：先 LIVE GitHub Verification Gate（git fetch；確認 main、Open PR、CI；#1119／#1124～#1126 不碰），讀 DEC-169／168／167 與補充文件 §10～§12；無客戶新裁示不動工。
**GPT 一行式接手**：先 LIVE GitHub 驗證，區分已完成／已授權／未授權／NOT VERIFIED，等客戶就 DEC-169 所列 Gate 裁示；不自設門檻、不把網路可達或條款存在當授權；完整提示語見前段，不重貼。


## 最新接手點（2026-11-11，Issue #1144 後續「CI 環境最小修復」；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-170；本 docs PR 號：#1151）

> **更正前段**：前段（含 DEC-169 接手點與更早段落）若寫「#1149 被 CI 環境阻塞／`ui2-browser` 因 apt 無法安裝 Chromium 而紅」——**已過期**。客戶已裁示「同意優先採 A，失敗再評估 B」並授權獨立最小修復；方案 A 經 CI 實證失效，方案 B（Playwright 官方容器，tag＋digest 固定）已由 PR #1150 完成並合併（main `96cb7614`）；#1149 內容未改，Update branch 後原生 CI 五項全綠並合併（main `d8d74ccd`）。**新的 GPT／Claude Code 接手點以本段為準；前段完整提示語保留不改、仍可沿用。**

- **客戶原文**：「同意優先採 A，失敗再評估 B。授權專案 AI 獨立進行最小 CI workflow 安裝環境修復，另開 PR，保留全部 Browser required checks 與測試門檻，不碰 #1149 內容或業務程式。」
- **已完成（CI 環境修復，已授權且已完成）**：`pr-check.yml` 的 `ui2-browser` 改在固定 digest 的 Playwright 容器內執行；全部 Browser 守衛保留；無 `continue-on-error`／`|| true`／skip／降門檻／新 Secret；未改 tests／production；獨立 QA PASS。
- **維護注意**：容器映像升級時 image tag、digest、`playwright==` pip pin 須一併更新；不得改用 `latest`；不得降低 Browser 守衛。
- **停點不變**：`WIRING-GATE`。Coverage 母體新算法／最低門檻（`DG-COV`）、PIT 正式語意（`DG-PIT`）、資料再散布最終授權（`DG-LIC`）、`DG-SCOPE`、UI2 接線、Digest A3／`market.health`／外資 L3 **全部仍 HOLD／未授權**；CI 修復**不構成**其中任何一項的核准。
- **待客戶**：就 Coverage 門檻／母體口徑與資料授權風險裁示；無裁示即停手。
- **NOT VERIFIED**：修復只證明在當日 runner 可執行；runner Ubuntu 來源 DNS 故障根因（GitHub 或 Canonical 端）未查明；Streamlit Cloud／真機未驗；`ui2-browser-gate` 是否為 required check（設定面）本工作階段無權限查證。

**Claude Code 一行式接手**：先 LIVE GitHub Verification Gate（git fetch；確認 main、Open PR、CI；#1119／#1124～#1126 不碰），讀 DEC-170／169／168 與本段；CI 已修復、#1149 已合併，勿重做；無客戶新裁示不動工；完整提示語見前段『Issue #1144 接手點』，不重貼。
**GPT 一行式接手**：先 LIVE GitHub 驗證，區分已完成（CI 環境修復 #1150）／已授權／未授權／NOT VERIFIED，等客戶就 `DG-COV`／`DG-LIC` 裁示；不自設門檻、不把 CI 綠燈或網路可達當授權；完整提示語見前段，不重貼。


## 最新接手點（2026-11-11，Issue #1144 後續「公開 Repository 資料曝露／來源授權／儲存架構唯讀稽核」；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-171；本 docs PR 號：#1152）

> **更正前段**：前段（DEC-169／170 接手點）寫「等客戶就 Coverage／授權風險裁示」仍有效；本段補述：客戶已裁示「同意方案 B」（先唯讀稽核，再決定是否修改資料保存方式），**授權風險審計已完成**，現在**等客戶裁示儲存方案**。**新的 GPT／Claude Code 接手點以本段為準。**

- **客戶原文**：「客戶已同意方案 B：先執行公開 Repository 的資料曝露、來源授權與儲存架構唯讀稽核，再決定是否修改資料保存方式。」
- **已完成**：研究文件 `docs/vnext/PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md`（docs-only）。要點：`data_cache` 29 檔／個股級 15 檔；僅 FinMind 條款原文 PARTIALLY VERIFIED，其餘來源 NOT VERIFIED，repo 內無授權證據；Git 歷史 1,036 blob／約 80 MB、停止追蹤不減歷史；`industry_raw.json` FinMind 列僅 3 欄（更正「全部原始列」）；無可確認的 Secret／個資事件；三方案比較與分階段候選（標明不可逆階段）。
- **停點**：`WIRING-GATE`。**不得**遷移、刪檔（含 `industry_raw.json`）、改寫歷史、改 repo 可見性、改 workflow／Secrets／儲存／網路；**不得**據此宣稱已授權或已違規；不自設門檻。
- **待客戶**：研究文件 §7（商業？公開？是否可保留個股級來源列？是否授權另案提出階段 1 最小方案？如何取得條款原文？）；其餘 `DG-COV`／`DG-PIT`／`DG-SCOPE`／接線授權仍 HOLD。
- **NOT VERIFIED**：TWSE／TPEX／MOPS／data.gov.tw／央行／Yahoo 條款、FinMind 方案等級與是否商業、Streamlit Cloud 設定、UI 來源標示、歷史 Secret 掃描窮盡性；證據單組、未經第二組獨立複驗。

**Claude Code 一行式接手**：先 LIVE GitHub Verification Gate（git fetch；確認 main、Open PR、CI；#1119／#1124～#1126 不碰），讀 DEC-171／170 與研究文件 §0、§5、§7；稽核已完成，勿重做；無客戶新裁示不動工、不遷移任何資料。
**GPT 一行式接手**：先 LIVE GitHub 驗證，區分已完成（唯讀稽核）／已授權／未授權（遷移、刪檔、改歷史、改可見性）／NOT VERIFIED，等客戶裁示儲存方案與授權三問；不自設門檻、不把公開或可取得當授權；完整提示語見前段，不重貼。


## 最新接手點（2026-11-12，文件重整 3C 收尾；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-172／DEC-173；非 QA PASS）

> ~~**本段取代前面各「最新接手點」的現況效力**~~〔📌 現況效力已由檔尾「2026-11-12 Batch 1 完成接手點」接手：本段 Resume Checkpoint 的 current PR（#1160）、working branch、next single action 等皆已過期，不得當最新（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）。本段對**更早**各段的取代關係仍成立，不因此恢復更早各段〕（前段原文保留為歷史，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄）

| 欄位 | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | `cb3b698a828a797a45d2082c27636bc3a7331f09`（#1159 合併點；2026-11-12 `git fetch origin main` 實查；cron 會推進 main，一律重查） |
| current working branch | `docs/reorg-3c-closure-20261112`（本收尾 docs PR 的 head；合併後可為任何新分支） |
| current PR | 本收尾 docs PR **#1160**〔PR 號補記：有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕〕（Draft；以 GitHub 上 head＝上列分支的 PR 為準）；其餘 Open PR 只有資料 PR #1124／#1125／#1126（不碰） |
| current task / batch | 文件重整 3C（DEC-173 Q1～Q4、Q6）SSOT 收尾：HANDOFF 檔頭過期標示＋本段＋BACKLOG 後續待辦登記 |
| completed in this batch | 見下方「完成項」表（#1153～#1159 全已合併）；本收尾 PR 本身尚未合併 |
| exact current stopping point | 本收尾 PR 已推送、Draft；待非作者獨立 QA 與同 head 原生 CI |
| next single action | 本收尾 PR：非作者 QA＋同 head CI 綠＋mergeable clean 後合併；**合併後無客戶新指派即停手**（`CLAUDE.md` §-1）；若客戶授權，首選 `REORG3C-REF-SYNC`（BACKLOG 檔尾） |
| tests / CI 已完成 | #1153～#1159 各 head 原生 CI 五項 success（2026-11-12 REST check-runs 實查）；本 PR 作者端跑讀 HANDOFF／BACKLOG 的測試（結果見 PR 描述） |
| tests / CI 尚未完成 | 本 PR 的非作者獨立 QA、同 head 原生 CI |
| unresolved true Stop Gates | Q5（`REORG3C-Q5-GATE`）；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6（全部 HOLD） |
| 是否存在 uncommitted / unpushed work | 否（本 PR 推送後；以 `git status`／GitHub 實查為準） |
| relevant evidence location | `docs/DECISIONS.md` DEC-172／DEC-173；`docs/archive/historical/*_HISTORY_2026-11-12.md`；BACKLOG 檔尾「文件重整 3C 收尾」段；各 PR 頁 |
| recommended Model | Claude Sonnet 5.5（純文件；AI 總管建議，非客戶裁示） |
| recommended Effort | Medium（純文件；涉規範位階判斷時升 High） |
| last checkpoint timestamp | 2026-11-12（UTC 約 07:00） |

### 完成項（FACT：merge SHA 與 CI 為 2026-11-12 GitHub REST 實查）

| PR | 內容 | merge SHA | 同 head 原生 CI | 非作者 QA |
|---|---|---|---|---|
| #1153 | D1–D5 就地取代註記 | `e5a8ec05` | 5 項 success | 總管轉述 PASS；GitHub 上無 QA 紀錄 → NOT VERIFIED |
| #1154 | scratchpad 3 檔 → `docs/archive/historical/` | `a2374b5a` | 5 項 success | 同上 NOT VERIFIED |
| #1155 | DEC-172／DEC-173 登錄 | `a2926c8e` | 5 項 success | 同上 NOT VERIFIED |
| #1156 | Q1 HANDOFF 歷史段逐字歸檔 | `16a93a4e` | 5 項 success | 同上 NOT VERIFIED |
| #1157 | Q2 PROJECT_STATE 7 節 | `8988da08` | 5 項 success | 同上 NOT VERIFIED |
| #1158 | Q3 BACKLOG 已結案段＋附錄 B | `e51aa30e` | 5 項 success | 同上 NOT VERIFIED |
| #1159 | Q4 CLAUDE.md §0 填寫紀錄 | `cb3b698a` | 5 項 success | PR review 有獨立唯讀 QA 留言（判 PASS） |

### 量測結果（總管轉述；harness `subagent_tokens` 單次樣本，含系統提示與多輪累計，**非檔案 token**；本組未重測）

- 新 Agent 接手：HANDOFF 222,993／9 次工具 → 206,526／5 次（-7.4%；新讀者讀完全檔，舊讀者僅讀約 24%）；PROJECT_STATE（首版）224,859／13 → 315,683／18（**上升**；新讀者改讀全檔，收益僅在有效知識比例）；BACKLOG 232,943／32 → 205,531／12（-11.8%）；CLAUDE.md 未做 agent 實測。
- 估算檔案 token（CJK×1＋其餘÷4）：HANDOFF 162.1k→26.1k、PROJECT_STATE 101.1k→96.3k、BACKLOG 317.2k→302.2k、CLAUDE.md 58.1k→57.8k（-0.6%）。
- 限制：單次樣本、無對照重複、讀取策略不同；不得當成穩定成效或 Q5 的實測結論。

### 未完成／HOLD／待客戶

- **未執行**：Q5（DEC-173：不得拆分 `CLAUDE.md` §-1.5 判定本文）；DEC-173 範圍外的 `docs/DECISIONS.md`／`PROCESS.md`／`PROJECT_RULES.md`／`STATE.md` 等其他文件歸檔 —— 均需客戶另行裁示（`REORG3C-Q5-GATE`）。
- **待客戶裁示（2026-11-12 補列；有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕；附推薦者為 AI 推薦，非客戶裁示）**：
  1. `I1144-DATA-STORAGE-DECISION`（DEC-171；`docs/vnext/PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md` §7）：是否修改資料保存方式（儲存方案），以及授權三問——本專案是否商業、是否公開對外、公開 repo 保留個股級來源列是否可接受（`I1144-LIC-THREE-QUESTIONS`）。
  2. `REORG3C-REF-SYNC` 的授權與範圍確認：是否授權引用同步；改 `PROJECT_RULES.md`／`docs/DECISIONS.md` 是否在 DEC-173 範圍內。
  3. Q5（DEC-173 原文）：「Q5＝暫不執行：不得拆分 CLAUDE §-1.5 判定本文，先實測 Q4 的 Token 成效與 Agent 遵循能力。」——是否及何時重議。
- **已知後續（登記於 BACKLOG 檔尾，皆未動工）**：`REORG3C-REF-SYNC`、`REORG3C-DEC092-L309-MOVE`、`REORG3C-DLF1S8-ROW`、`REORG3C-SEC3-HEADER`。
- **HOLD／不碰**：#1124～#1126（資料 PR）、#1119；UI2／OneBrain／資料 Gates（同上表 Stop Gates）。
- **禁止**：無客戶指派不動工；不合併／改寫／rebase #1124～#1126；不把 AI 推薦寫成客戶裁示；不把歸檔讀成刪除授權（DEC-173 Q6）；不刪客戶原文、DEC、hash 證據或有效規範。
- **先讀 SSOT**：`CLAUDE.md` → `PROCESS.md` → `PROJECT_RULES.md`（§15、§20）→ `docs/DECISIONS.md` DEC-173／DEC-172（回看 DEC-171）→ `docs/BACKLOG.md` 檔尾「文件重整 3C 收尾」段 → 本段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。
- **仍 NOT VERIFIED**：#1153～#1158 的非作者 QA（GitHub 上無紀錄）；Cloud UI2、真機、Playwright；ETF Managers 2026-11-16 20:00 UTC 首次排程。本段單組撰寫，未經第二組驗證。


## 2026-11-12 Batch 1 完成接手點（只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-174 及其結果指標；非 QA PASS）

> 本段取代上方「最新接手點（2026-11-12，文件重整 3C 收尾）」的現況效力（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate。**不另建第二份 handoff**（`PROJECT_RULES.md` §20.1）。

| 欄位（§20.2） | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | ~~`68e56ff0`（#1165 合併點；2026-11-12 `git rev-parse origin/main` 實查；cron 與其他 PR 會推進 main，一律重查）~~ 【已被檔尾「2026-11-12｜DEC-175 最新安全接手點」取代；2026-11-12 Delta 修正，有意識的更正，不是漏刪；決策者 AI 總管〔事實更新，依獨立 QA 項目 1〕】 |
| current working branch | `docs/batch1-ssot-closure-20261112`（本收尾 docs PR 的 head；合併後可為任何新分支） |
| current PR | ~~本收尾 docs PR **#1167**（Draft；以 GitHub 上 head＝上列分支者為準）；其餘 Open PR：#1164（REORG3C 歸檔，Draft，不碰）、資料 PR #1124／#1125／#1126（HOLD，不碰）~~ 【已被檔尾「2026-11-12｜DEC-175 最新安全接手點」取代；2026-11-12 Delta 修正，有意識的更正，不是漏刪；決策者 AI 總管〔事實更新，依獨立 QA 項目 1〕】（#1167 已合併為 `6241ad3b`） |
| current task / batch | DEC-174 方案 B Batch 1 SSOT 收尾：DECISIONS 結果指標＋BACKLOG 後續待辦登記＋本段 |
| completed in this batch | A1／C1（#1165，兩份稽核文件）、DEC-174 登錄（#1166）；B1 結論＝未發現契約內可重現缺陷，故無 UI 修復 PR；本收尾 PR 本身尚未合併 |
| exact current stopping point | 本收尾 PR 已推送、Draft；待非作者獨立 QA 與同 head 原生 CI |
| next single action | 本收尾 PR：非作者 QA＋同 head CI 綠＋mergeable clean 後合併；**合併後無客戶新指派即停手**（`CLAUDE.md` §-1）；下一批候選見下，皆須客戶指派 【2026-11-12 Delta 修正註記，有意識的更正，不是漏刪；決策者 AI 總管〔事實更新，依 Delta QA N1〕：本欄為 #1167 當時的下一步。DEC-175（客戶 2026-11-12）~~**是否構成開工指派，待客戶確認；確認前維持 `CLAUDE.md` §-1 與「無客戶指派不動工」**~~ 【已由 DEC-176(c) 回答（客戶 2026-11-12，經派工訊息轉錄）：DEC-175 不是無條件施工授權、不解除 `CLAUDE.md` §-1 等既有 Gate；既有明確核准的工作不必重新請示；2026-11-12，有意識的更新，不是漏刪；決策者 客戶〔DEC-176(c)〕＋AI 總管〔事實更新〕】；原句不加刪除線、不視為被 DEC-175 取代（本註記不新增授權）】 |
| tests / CI 已完成 | 作者端 `tests/test_sec_s3_batch_s3.py`、`tests/test_sec_s4_batch_s4.py`、`tests/test_ui2_active_contract_docs.py` 及其餘讀此三檔的測試（結果見 PR 描述）；#1165 同 head 五項原生 CI 全綠（轉述自 PR 描述，本組未重查） |
| tests / CI 尚未完成 | 本 PR 的非作者獨立 QA、同 head 原生 CI；兩份稽核文件的第二組獨立複驗 |
| unresolved true Stop Gates | #1119 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`（全部未動） |
| 是否存在 uncommitted / unpushed work | 否（本 PR 推送後；以 `git status`／GitHub 實查為準） |
| relevant evidence location | `docs/vnext/NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md`（§0、§7、§11）、`docs/vnext/NEWUI2_MARKET_DATA_CONTRACT_VALIDATION_2026-11-12.md`（§0、§7、§10）；`docs/DECISIONS.md` DEC-174 結果指標；BACKLOG 檔尾「方案 B Batch 1 收尾」段（`DEC174-*`） |
| recommended Model | Claude Sonnet 5.5（純文件；AI 總管建議，非客戶裁示） |
| recommended Effort | ~~Medium（純文件；獨立複驗或涉規範位階判斷時升 High）~~ 【已被檔尾「2026-11-12｜DEC-175 最新安全接手點」取代；2026-11-12 Delta 修正，有意識的更正，不是漏刪；決策者 AI 總管〔事實更新，依獨立 QA 項目 1〕】（現行值只維護於檔尾新段一處，不在此重複） |
| last checkpoint timestamp | 2026-11-12 11:42 UTC（`date -u` 實查，為 QA 修正 commit 前最後查核時間；不早於 PR 推送時間） |

- **完成項（指標；merge SHA 取自 `git log origin/main`，CI／QA 見各 PR 頁，本組未逐項重查）**：#1153～#1159（3C Q1～Q4、DEC-172／173 登錄；見上一段）；#1160 `ced0232b`（3C 收尾）；#1161～#1163（REF-SYNC 與 BACKLOG 表頭，`755aee87`／`f57e7c77`／`7eb48d6c`）；#1166 `dae78eea`（DEC-174 登錄）；#1165 `68e56ff0`（Batch 1 兩份稽核文件）。
- **Batch 1 結論**：(1) 預設路徑只到 FAKE，REAL 軸帶真值僅台股卡與日 K，位階已接線但 UI2 獨立 session 目前恆未載入；(2) 「市場資金與籌碼」不在 UI2 VM，融資／板塊 L3 引用數為 0，外資無 L3；(3) 口徑問題：`finmind_inst` 同欄兩種 `source` 標籤、板塊外資分項與 FinMind 外資同日不等、stale 4 日 vs 7 日；(4) 台股卡資料日停在 2026-11-09，疑與資料 PR #1124～#1126 未合併有關（INFERENCE）；(5) B1：未發現契約內可重現缺陷，其餘為 Visual Gate 候選／文案漂移／守衛缺口，皆已登記 BACKLOG `DEC174-*`，皆非授權。
- **仍 HOLD／NOT VERIFIED**：上表 Stop Gates 全部；兩份文件的第二組複驗、PIT、授權原文、cron 成功率、Cloud UI2、真機、Real 軸瀏覽器量測、ETF Managers 2026-11-16 20:00 UTC 首次排程。
- **需客戶裁示**：(1) 是否處置資料 PR #1124～#1126（BACKLOG `DEC174-DATA-PR-1124-1126-DISPOSITION`；AI 推薦：本批與下一批皆不處置，先做唯讀 PIT 與 cron 成功率檢查）；(2) VG1／VG2 的**文字線框**（Visual Gate 候選，草稿先行，客戶拍板前不寫 UI code）；「只接 2 項真資料」文案漂移（`DEC174-COPY-DRIFT-2ITEMS`）**先確認類別**——開發面文案屬內部自決，產品畫面才需文字線框，不預設請客戶為它出線框；(3) Q5 沿用 DEC-173：暫不執行，是否及何時重議；(4) 既有 `I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`。
- **下一批施工候選（最多 3 項；照五頁稽核 §11 原文，皆為 RECOMMENDATION，非授權，不得自動跨越 Decision Gate）**：
  1. 獨立複驗兩份文件（派第二組非作者重做關鍵 FACT 與 CAPMAP 對帳，含部署端位階實況）——不需客戶裁示（仍須客戶指派）；稽核推薦先做。
  2. 把「接線前須客戶裁示」整理成商業語言的一頁決策單（DG-SCOPE／DG-COV／DG-PIT／DG-LIC 四問＋AI 推薦）——需客戶看；不解除 `I1144-WIRING-GATE`。
  3. （需客戶先裁示，未裁示則不計入該批）🗂 資料頁新鮮度總覽的文字線框草稿——稽核暫不推薦自動啟動。
- **禁止**：無客戶指派不動工；不碰、不合併、不改寫、不 rebase #1124～#1126、#1164；#1119 維持 HOLD；完整 HOLD 清單見 `docs/DECISIONS.md` DEC-174；不把 AI 推薦寫成客戶裁示；不把稽核分類（READY／BLOCKED）讀成 Gate 解除或資料可用；不把歸檔讀成刪除授權（DEC-173 Q6）。
- **先讀 SSOT**：`CLAUDE.md` → `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§23）→ `docs/DECISIONS.md` DEC-174（含結果指標）／DEC-173 → `docs/BACKLOG.md` 檔尾「方案 B Batch 1 收尾」段 → 兩份稽核文件 → 本段。
- **其餘 open 的 `REORG3C-*`**：見 BACKLOG 檔尾 3C 收尾段——`REORG3C-REF-SYNC`（P1）、`REORG3C-DLF1S8-ROW`、`REORG3C-SEC3-HEADER`（BACKLOG 該段列為 open）；#1164（Draft）＝`REORG3C-DEC092-L309-MOVE` 的搬移實作；`REORG3C-Q5-GATE` 待客戶。Q5 相關 Token 量測為單次樣本，不得當統計結論。本段單組撰寫，未經第二組驗證。



## 2026-11-12｜DEC-175 最新安全接手點（新增優先序；舊段保留為歷史；非 QA PASS）
> 客戶最新裁示：先處理股票 **UI2＋現有資料層／資料契約**，Actions 清理延後到最後 Old UI／死碼清理階段。正式裁示在 `docs/DECISIONS.md` DEC-175；本段是快照而非 GitHub SSOT。開始前必做 Live GitHub Verification Gate。**不另建第二份 handoff**（`PROJECT_RULES.md` §20.1）。
> 本段取代上方「Batch 1 完成接手點」的現況效力（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）；該段被取代的句子已在原處加刪除線並註明。**「無客戶指派不動工」不在被取代之列**~~（DEC-175 是否構成開工指派待客戶確認；確認前維持 `CLAUDE.md` §-1）~~ 【已由 DEC-176(c) 回答（客戶 2026-11-12，經派工訊息轉錄）：DEC-175 不是無條件施工授權、不解除 `CLAUDE.md` §-1 等既有 Gate；既有明確核准的工作不必重新請示；2026-11-12，有意識的更新，不是漏刪；決策者 客戶〔DEC-176(c)〕＋AI 總管〔事實更新〕】。

> 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】：下表凡以刪除線標示的欄位（main SHA、分支、PR、task、停點、下一步、tests／CI、Model／Effort、timestamp）皆已過期（#1168 已合併為 `169b74ed`，main 已前進至 `76ed4b7b`，Open PR 清單已變）；未加刪除線的列（Stop Gates、uncommitted、evidence location）仍可參考，但一律以檔尾新段為準。

| 欄位（§20.2） | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | ~~`2a1623e8ab9a09af6cb006956dbdfd2e326fd887`（#1171 合併點，2026-11-12T14:16:09Z；GitHub REST 實查，FACT）；其前為 `aa98de4c`（#1169）、`6241ad3b`（#1167）。main 會被其他 PR／cron 推進，一律重查~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| current working branch | ~~`docs/dec175-ui-data-priority-continuity-20261112`（已 merge `aa98de4c` 與 `2a1623e8` 進分支，皆無衝突；merge 非 rebase）~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| current PR | ~~**#1168**（Draft；docs-only）。其餘 Open PR：#1164（REORG3C 歸檔，Draft）、#1170（docs 對帳，Draft）、資料 PR #1124／#1125／#1126（HOLD）——皆不碰。#1119 不在 Open PR 清單，僅為 HOLD 項目名稱。#1171（CI 修復，2026-11-12T13:48:24Z 建立）已於 2026-11-12T14:16:09Z 合併為 `2a1623e8`（GitHub REST 實查，FACT），已併入本分支；其修正是否有效 NOT VERIFIED~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| current task / batch | ~~DEC-175 續接規範登錄（DECISIONS／PROJECT_RULES／BACKLOG／HANDOFF 四檔）＋依獨立 QA 的 8 項文字修正（客戶「方案 A」授權（來源：經派工訊息轉錄；repo 與 PR 留言內無原文；與 PR #1168 留言 6824799769 的「方案 A」〔CI 最小環境修復〕是**兩件不同的授權**，不得混讀））＋Delta QA 後 N1～N6 追加修正~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| completed in this batch | ~~DEC-175 四檔追加（原 head `4c1a7354`）；QA 8 項文字修正已套用；merge main 進分支~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| exact current stopping point | ~~Delta QA（單組，轉述自派工訊息）判定 8 項大致落實、PASS with fixes；N1～N6 追加修正 commit 已推送；待再次 Delta QA 與同 head 原生 CI；維持 Draft，未合併、未轉 ready~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| next single action | ~~非作者 Delta QA 核對 8 項修正 → 同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean → 依現行 Auto-Ship Gate 判斷。CI 紅燈屬環境類（見下）者，修復走獨立 PR（#1171，已合併為 `2a1623e8`；有效性 NOT VERIFIED），不在本 PR。**DEC-175 是否構成開工指派待客戶確認；確認前維持 `CLAUDE.md` §-1 與無客戶指派不動工**~~ 【已由 DEC-176(c) 回答（客戶 2026-11-12，經派工訊息轉錄）：DEC-175 不是無條件施工授權、不解除 `CLAUDE.md` §-1 等既有 Gate；既有明確核准的工作不必重新請示；2026-11-12，有意識的更新，不是漏刪；決策者 客戶〔DEC-176(c)〕＋AI 總管〔事實更新〕】 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| tests / CI 已完成 | ~~作者端本機：`tests/test_sec_s3_batch_s3.py`、`tests/test_sec_s4_batch_s4.py`、`tests/test_ui2_active_contract_docs.py` 及讀這四檔的其餘測試（結果見 PR 描述）；`scrub_secrets`／`scrub_prose_secrets` 對四檔零改寫；DEC-175 fence sha256 重算相符。單組非作者 QA（舊 head `4c1a7354`）已完成，判定 PASS with fixes（內容層）~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| tests / CI 尚未完成 | ~~修正後的 Delta QA；**修正後新 head** 的原生 CI 五項（舊 head `4c1a7354` run 43216473677：`ui2-browser` 1.56.0／1.59.2 與 gate 為 exit 127 環境類失敗，轉述自 PR 留言、本組未重查 job log）；fence 與客戶原訊息的逐字一致性~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD（PIT／cron 先唯讀）；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate（全部未動；DEC-175 未解除任何一項） |
| 是否存在 uncommitted / unpushed work | 否（推送後；以 `git status`／GitHub 實查為準） |
| relevant evidence location | `docs/DECISIONS.md` DEC-175（含 fence＋sha256、AI 整理分節、QA 軌跡）；`docs/BACKLOG.md` 檔尾「DEC-175」段（`DEC175-*`）；`PROJECT_RULES.md` 檔尾 DEC-175 索引；單組 QA 報告僅存於上一輪派工輸出，repo 內無，8 項已逐項記於 PR 描述；#1169 新增三份 `docs/vnext/` 文件（見下） |
| recommended Model | ~~Claude Sonnet 5.5（純文件；AI 總管建議，非客戶裁示）~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |
| recommended Effort | ~~High（涉規範位階與 Gate 文字判斷；AI 總管建議，非客戶裁示；**現行值只維護於此處**）~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 〔📌 更正（有意識的更正，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）：此處劃線只表示「現行值改維護於檔尾新段」，**不是**被 Medium 取代；該 High 與客戶最新派工訊息（Effort：High）一致，檔尾新段現行值亦為 High。〕 |
| last checkpoint timestamp | ~~2026-11-12 14:17 UTC（`date -u` 實查；追加修正 commit 前；前一版 13:50 UTC）~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】 |

- **PROJECT_STATE 未更新**：本批只新增優先序／續接索引，無新增有效架構知識，故未動 `docs/PROJECT_STATE.md`（`PROJECT_RULES.md` §0.3 五檔分工的有意識省略，非遺漏）。
- **FACT（main 現況，僅陳述存在，非授權）**：#1169（`aa98de4c`）於 `docs/vnext/` 新增三份文件——`NEWUI2_INDEPENDENT_REVERIFICATION_2026-11-12.md`、`DATA_WIRING_GATE_DECISION_SHEET_2026-11-12.md`、`DAILY_DATA_PR_PIT_CRON_INVESTIGATION_2026-11-12.md`。本 PR **未複核其內容**；它們不解除任何 Gate、不構成接線／資料 PR 處置授權；是否取代前段「下一批施工候選 1／2」**NOT VERIFIED**，由客戶／下一批 QA 判定。
- **已完成（前序）**：DEC-174 Batch 1，#1165 五頁稽核與市場資料契約、#1166 DEC-174、#1167 結果／BACKLOG／HANDOFF 收尾。尚缺外部／第二組獨立事實複驗，不可把 PR QA 等同於所有外部實測。
- **當前主線**：沿用 DEC-174「UI＋資料契約雙軌」，每批最多三項；先核查資料來源→快取→L3→Canonical→UI2 的既有讀取路徑、PIT／新鮮度／coverage／資料狀態，再做已核准範圍內 UI 安全改善。新 layout／文案／欄位／動線變更仍須文字線框及裁示。
- **資料 PR 處置**：#1124～#1126 保持 HOLD；唯讀 PIT／cron 先查證，AI 推薦暫不處置不是客戶的新決策。資料來源授權與 WIRING Gate、資料儲存架構及 #1119 等原 HOLD 均不變。〔📌 已被超前（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）：唯讀 PIT／cron 查證已由 #1169（`aa98de4c`）與 #1172（`57885e6e`）完成；外部對帳／處置仍待客戶裁示，#1124～#1126 維持 HOLD（DEC-176(a)）。〕
- **CI（環境類，登記於 BACKLOG `DEC175-CI-UI2BROWSER-EXIT127-RECUR`）**：客戶 2026-11-12 以「方案 A」（PR #1168 留言 6824799769，CI 最小環境修復；**與上述 8 項文字修正的授權是不同的兩件事**）授權在獨立分支／獨立 PR 做最小 CI 環境修復；獨立 PR #1171（2026-11-12T13:48:24Z 建立）已於 2026-11-12T14:16:09Z 合併為 `2a1623e8`（GitHub REST 實查，FACT）；該 PR 描述稱失敗為 runner image 分流（預建 pip 26.3 失敗／26.2.2 成功，轉述自 #1171 描述，本組未重查日誌）〔📌 2026-11-12 更正（有意識的更正，不是漏刪；決策者 AI 總管〔事實更新〕）：「image 分流」推測**不成立**——失敗 job 131230664848 的 image 是 `20261111.127.1`，非 370.1；目前僅知預建 pip 26.3 與失敗共變（INFERENCE）；詳見 DEC-176(b)〕；**#1171 的修正是否有效 NOT VERIFIED**（#1171 描述自陳：其 CI 綠不構成驗證，須至少一個 cell 落在預建 pip 26.3 並成功）〔📌 2026-11-12 後續（有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕）：#1171 修正生效後已有至少 2 個預建 pip 26.3 的 1.59.2 cell 成功（其一 run 43232020099 job 131229652524 為 #1171 PR 自身 CI〔合併前〕，其一 run 43235464794 job 131241682819 為合併後；兩 job 的預建 pip 版本本組未逐一讀到，NOT VERIFIED），但樣本少、非證明，**有效性仍 NOT VERIFIED**；現況見檔尾「Batch 3 同步後最新接手點」〕。不得降低 matrix／gate／測試數量／no-skip。本 PR 不含 workflow 變更。
- **仍 NOT VERIFIED**：PIT、cron 成功率〔📌 已被 #1169／#1172 超前（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）：唯讀查證已完成，但 PIT 仍未驗、外部對帳／處置仍待客戶〕、來源授權原文、Cloud／真機／Real 軸量測及資料能否供正式決策；下列兩項**來源僅在客戶／派工對話，repo 內無出處**（本組 2026-11-12 `git grep` docs／PROJECT_RULES.md 0 命中），不得當 repo 內可追溯事實：「V1 CSV 只盤點，不刪」（Actions Runs／Artifacts 盤點）、「11/10 與 11/11 市場交易日核查」。
- **暫緩**：GitHub Actions Runs／Artifacts 清理與舊 UI／死碼清理（DEC-175「這」＝Actions 清理，與「CSV 候選」皆為 **INFERENCE、來源僅派工對話**，可參 Issue #1119 留言 6768487486／6822675191 作脈絡，**未證實等同**），放到安全 cutover／rollback 驗收後；Runs／Artifacts 刪除屆時仍須客戶逐批明示授權（不可逆，`CLAUDE.md` §-1.5.D §03-2 ②），Old UI／死碼受 Old UI Removal Gate 與 DEC-173 Q6 拘束。
- ~~**下一安全動作**：依委派治理先做非作者獨立 QA 與來源契約決策材料，不在 HOLD 未解除時接線；每批同步既有 DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF，避免跨對話失憶。此段不是獨立施工授權。~~ 【已被檔尾「2026-11-12｜Batch 3 同步後最新接手點」取代；2026-11-12，有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕】（該段所列「來源契約決策材料」已由 #1169／#1172／#1173 產出）


## 2026-11-12｜Batch 3 同步後最新接手點（只追加；依據 `docs/DECISIONS.md` DEC-176；非 QA PASS；~~**本段為現行有效接手點**~~〔已被檔尾 2026-11-12「六處差異收尾後最新接手點」取代（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）〕）

> 本段取代上方「DEC-175 最新安全接手點」的現況效力（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）；該段被取代的欄位已在原處加刪除線並註明。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate。**不另建第二份 handoff**（`PROJECT_RULES.md` §20.1）。本段不重複 BACKLOG／DECISIONS 全文，細項見指標。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄）

| 欄位（§20.2） | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | `76ed4b7bb486f1fd3db51c0df09d09f15a93f797`（#1173 合併點；2026-11-12 `git fetch origin main` 與 GitHub MCP 取回 main 提交紀錄，FACT；cron 與其他 PR 會推進 main，一律重查） |
| current working branch | `docs/ssot-sync-batch3-20261112`（本同步 docs PR 的 head；合併後可為任何新分支） |
| current PR | 本同步 docs PR **#1174**〔PR 號補記：有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕〕（Draft；以 GitHub 上 head＝上列分支者為準）。其餘 Open PR：#1164（REORG3C 歸檔，Draft）、資料 PR #1124／#1125／#1126（HOLD；head `fc447def`／`1efb178a`／`428258b3`；check runs 0、pr-check 為 `action_required`）——皆不碰。#1119 不在 Open PR 清單，僅為 HOLD 項目名稱 |
| current task / batch | **無進行中的客戶批次**；僅有本同步 PR＝客戶 2026-11-12 派工三項安全工作之 ① GitHub SSOT 結果同步（②＝#1173、③＝#1172 已合併；見 DEC-176(c)）。本批做完即停止擴張並回報 |
| completed in this batch | 見下方「已完成」表（#1165～#1173 全已合併）；本同步 PR 本身尚未合併 |
| exact current stopping point | 本同步 PR 已推送、Draft；待非作者獨立 QA 與同 head 原生 CI。**未做**：任何 UI／資料／workflow 變更 |
| next single action | 本同步 PR：非作者 QA＋同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean 後依 Auto-Ship Gate 判斷（作者不自行合併）。**合併後無客戶新裁示即停手，只做被動觀察**（見下「唯一安全下一步」） |
| tests / CI 已完成 | 作者端本機：`tests/test_sec_s3_batch_s3.py`、`tests/test_sec_s4_batch_s4.py`、`tests/test_ui2_active_contract_docs.py` 及 grep 命中這五檔的守衛測試（結果見 PR 描述）；`scrub_secrets`／`scrub_prose_secrets` 對新增文字零改寫；DEC-173／174／175／176 fence sha256 重算（既有三者未變）。各已合併 PR 的 QA／CI 見下表（轉述，未逐 PR 重讀 check runs） |
| tests / CI 尚未完成 | 本 PR 的非作者獨立 QA、同 head 原生 CI；DEC-176(a)(b)(c) 與客戶原訊息的逐字一致性 |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD（客戶 DEC-176(a) 方案 A；非合併授權）；#1164 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate、預設 UI 切換（全部未動；DEC-175／DEC-176 未解除任何一項） |
| 是否存在 uncommitted / unpushed work | 否（本 PR 推送後；以 `git status`／GitHub 實查為準） |
| relevant evidence location | `docs/DECISIONS.md` DEC-176（含兩個 fence＋sha256）／DEC-175；`docs/BACKLOG.md` 檔尾「DEC-176 結果同步」（`DEC176-*`）；`docs/PROJECT_STATE.md` §70.13；`docs/vnext/` 的 #1169（三份）、#1172、#1173、#1170 文件；`PROJECT_RULES.md` 檔尾 DEC-175 索引後的 DEC-176(c) 釐清 |
| recommended Model | Claude Sonnet 5.5（客戶最新派工訊息指定；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| recommended Effort | High（客戶最新派工訊息指定〔「CI 修復＋#1168／#1170…續工」與「DEC-175 權限釐清與下一批」兩則皆寫 Effort：High〕；經派工訊息轉錄，逐字 NOT VERIFIED）；Mode：靜默自主巡航（客戶派工訊息指定；轉錄，NOT VERIFIED）。**現行值只維護於此處**。〔更正（有意識的更正，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）：本欄初稿曾寫「Medium」，與客戶派工訊息相反，已改；初稿原字未保留於本欄，更正紀錄在此。〕 |
| last checkpoint timestamp | 2026-11-12T16:07:07Z（`date -u` 實查；PR 推送前最後查核） |

### 已完成（FACT：merge SHA 取自 2026-11-12 main 提交紀錄；QA／CI 為合併提交訊息與派工訊息自述，**本組未逐 PR 重讀 review／check runs**）

| PR | 內容 | merge SHA | 非作者 QA | 同 head 原生 CI |
|---|---|---|---|---|
| #1165 | 五頁／市場資料契約稽核（2 份 docs） | `68e56ff0` | 兩組 PASS（PR 描述自述） | 最終 head `9ef6b81a` 五項全綠（自述） |
| #1166 | DEC-174 登錄 | `dae78eea` | 獨立 QA 微修三條（提交訊息） | 全綠（派工訊息） |
| #1167 | Batch 1 SSOT 收尾 | `6241ad3b` | 獨立 QA 修正（提交訊息） | 全綠（派工訊息） |
| #1169 | A 獨立複驗／B 資料接線決策單／C 資料 PR PIT-cron 調查（3 份 docs） | `aa98de4c` | 兩組 ＋修正後複驗皆 PASS | 同 head 五項全綠 |
| #1171 | CI：`ui2-browser` 容器 job `pip`→`python -m pip` | `2a1623e8` | PASS with fixes（已補）；最後一次僅註解字句補修由總管看 diff 確認（**未經第二組**） | 同 head 五項全綠；**修正有效性 NOT VERIFIED** |
| #1168 | DEC-175 登錄 | `169b74ed` | 獨立 QA ＋兩輪 Delta PASS with fixes | 同 head `ba3532ae` 五項全綠 |
| #1170 | 5 Issues × 6 PR 決策追溯對帳（單檔 docs） | `40d21c7f` | 獨立 QA ＋三輪 Delta PASS | 同 head `c3da97cb` 五項全綠 |
| #1172 | 資料 PR 證據缺口 G-01～G-17／決策順序 DPE-1～DPE-7 | `57885e6e` | 獨立 QA ＋Delta PASS | 同 head `35bfc002` 五項全綠 |
| #1173 | 🗂 資料新鮮度總覽三方案文字線框 A／B／C（AI 推薦 A，展開層沿用 B；候選 C-1～C-17） | `76ed4b7b` | 獨立 QA ＋Delta PASS with fixes（小缺已記 BACKLOG） | 同 head `8140a952` 五項全綠 |

**CI 證據更正（#1171）**：FACT——#1171 描述所列 6 個失敗 run 為預建 pip 26.3 後 bare `pip` exit 127、成功 26/26 為預建 26.2.2（#1171 描述自述，本組未全驗）；本組另重讀失敗 job 131230664848（run 43232345078，不在該 6 個 run 內＝第 7 個失敗樣本，即 ≥7）；#1171 修正生效後至少 2 個預建 pip 26.3 的 1.59.2 cell 成功：run 43232020099（job 131229652524，head `abc0ec38`）是 **#1171 PR 自身**的 CI（合併前）、run 43235464794（job 131241682819，#1170 分支，14:16Z 之後）才是**合併後**；兩 job 的預建 pip 版本，#1170 對帳底稿記為 26.3（轉述），本組因日誌代理限制未逐一讀到（**NOT VERIFIED**）；其後 #1172／#1173 head CI 全綠但**未逐 cell 讀 pip 版本，不得宣稱走過失敗路徑**。~~先前「runner image 分流」推測~~ 已被反證（失敗 job 131230664848 的 image 是 `20261111.127.1`，非 370.1；有意識的更正，不是漏刪）。**NOT VERIFIED**：偶發故障是否完全消失，需後續樣本。**取代**上段過期的 `pip exit 127`「待修／有效性」敘述。

### blocking issues

**無工程阻塞。** 全部下一步都卡在**待客戶裁示**（見下表）；沒有裁示時預設維持 HOLD、不動工。

### 唯一安全下一步

本同步 PR 合併後：**無客戶新裁示 → 停手，只做被動觀察**（看後續 PR 的 `ui2-browser` cell 有無再出 exit 127；看 #1124～#1126 是否仍 open）。**若客戶回覆** DPE／DG／wireframe 任一裁示，再**依該裁示範圍**辦理，且仍須 `CLAUDE.md` §-1、文字線框 Gate（UI 新 layout／欄位／文案）、非作者 QA、同 head CI。DEC-175／DEC-176 不是施工授權（DEC-176(c)）。

### 待客戶裁示清單（最少題數；附推薦者為 AI 推薦＝RECOMMENDATION，非客戶裁示；沒答的項目視為維持 HOLD）

1. **資料 PR #1124～#1126**（`DEC176-DATA-PR-EVIDENCE-DECISIONS`）：若考慮日後放行，**最少答 2 題＝DPE-3**（外部對帳是否牽涉資料來源使用條款；答「先確認條款」即算答）、**DPE-6**（貼 Streamlit Cloud 設定頁的 Repository／Branch／Main file，不貼 secrets）；本輪完全不考慮放行則可都不答。處置（合併／關閉）本身仍須客戶另行裁示——DEC-176(a) 只定「維持 HOLD」。
2. **🗂 資料新鮮度總覽文字線框**（白話：選 A／B／C 這類**版面方案**，不是資料裁示；`DEC176-FRESHNESS-WIREFRAME-PICK`）：選 A／B／C（AI 推薦 A）；並裁示 **C-16**、**C-17**、文件 §10 的 **①⑥⑦**。一鍵回覆格式見 `NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` §7.2。
3. **「完整資料健康度改派 🗂」上報點**（`DEC176-HEALTH-ESCALATION-1`，即上項 §10 ①）：撰寫組未找到明確改派裁示，不自行折衷。
4. **接線前決策單**（`DEC176-GATE-SHEET-CUSTOMER`）：`DATA_WIRING_GATE_DECISION_SHEET_2026-11-12.md` 的 `DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`／`I1144-WIRING-GATE`；不答＝維持 HOLD。
5. 既有：`I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`（DEC-171）；Q5（DEC-173：是否及何時重議）。

### 禁止事項

無客戶指派不動工；不合併／關閉／rebase／改寫 #1124～#1126、#1164；不改舊 UI、不切預設 UI、不解除任何 Gate、不提前做 Actions Runs／Artifacts／死碼清理（刪除不可逆，屆時須客戶逐批明示）；不新增 API／MCP／fetcher／cron／Secrets／workflow 變更（降低 matrix／no-skip／gate 一律禁止）；不把 AI 推薦（含「推薦 A」）寫成客戶裁示；不把 CI 綠燈說成 Cloud／資料來源已驗證；每批最多三項、寫入序列化；不把 DEC-175／DEC-176 讀成開工指派。

### 先讀 SSOT 順序

`CLAUDE.md`（§-2、§-1.5.D、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§23；檔尾 DEC-175 索引與 DEC-176(c) 釐清）→ `docs/DECISIONS.md` DEC-176／DEC-175／DEC-174 → `docs/BACKLOG.md` 檔尾「DEC-176 結果同步」→ `docs/PROJECT_STATE.md` §70.13 → 本段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。

### 風險

(1) DEC-176 fence 與客戶原訊息的逐字一致性 NOT VERIFIED，(a) 連逐字都沒有；(2) 各 PR 的 QA／CI 數字為轉述；(3) #1171 修正有效性 NOT VERIFIED，且 Fast／Slow job 的 bare `pip` 在預建 pip 26.3 image 上無樣本；(4) 資料 PR 長期不處理：台股卡持續落後，且若來源回補已入庫日期且值不同，發布腳本會中止、workflow 每日轉紅（#1169 調查 §5.1 方案 A 的風險，尚未發生）；(5) 11-21 `update_fundamentals` 直推 main 預期被保護擋下（INFERENCE）；(6) 本同步 PR 單組撰寫，未經第二組獨立複驗。

### 下一批候選（最多 3 項；僅候選，非授權；啟動仍須客戶指派，`CLAUDE.md` §-1）

1. **docs 微批**：處理 BACKLOG `DEC176-GAP-*` 八項小缺口——**不需客戶裁示**，但**仍需客戶下達指派**（DEC-176(c)：既有明確核准的工作不必重新請示，新工作仍需指派）；屬補丁，無指派不動。
2. **等待客戶對 wireframe／DG／DPE 的回覆**——**需客戶裁示**；回覆前不施工。
3. **CI 偶發被動觀察**（`DEC176-CI-1171-VALIDITY`）——**不需客戶裁示**；再出現 exit 127 才評估。

### 新對話接手提示語（可直接貼入新對話）

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA、Open／Draft PR（head／base／CI／review）；2. 讀 docs/DECISIONS.md 最新 DEC（目前 DEC-176）；3. 讀 docs/HANDOFF.md 檔尾最新「接手點」段（十五欄 Resume Checkpoint）；4. 再讀 CLAUDE.md（§-2、§-1.5.D、§1）、PROCESS.md、PROJECT_RULES.md（§20）。
不得把舊 HANDOFF 段落或聊天摘要當最新事實；舊段已過期的敘述以刪除線標示。HANDOFF 不是完成證明。
HOLD／禁止（全部未解除）：#1124～#1126 資料 PR（不合併／關閉／rebase）、#1164、#1119；DG-COV／DG-PIT／DG-LIC／DG-SCOPE、I1144-WIRING-GATE、G-F2～G-F6、Digest A3、market.health、外資 L3、Q5；不改舊 UI、不切預設 UI、不提前清理 Actions Runs／Artifacts／死碼；不新增 API／cron／Secrets；不降低 CI matrix／no-skip／ui2-browser-gate。
權限邊界：DEC-175 與 DEC-176 都不是無條件 UI／資料施工授權，不解除 CLAUDE.md §-1、文字線框 Gate、資料接線 Gate、獨立 QA、CI；既有明確核准的工作可依已批准範圍繼續，不必重新請示。
新 UI layout／欄位／文案先出文字線框等客戶拍板；每批最多三項；作者不自行合併，須非作者獨立 QA＋同 head 五項原生 CI。
AI 推薦（如「推薦 A」）不是客戶裁示；FACT／INFERENCE／NOT VERIFIED 要分開寫；CI 綠不等於 Cloud／資料來源已驗證。
未合併 PR（以最新 GitHub 為準，head 會變）：#1164 `6fddc582`（Draft）、#1124 `fc447def`、#1125 `1efb178a`、#1126 `428258b3`——全部不碰。
Model／Mode／Effort（客戶最新派工訊息指定，經轉錄、逐字 NOT VERIFIED；PROJECT_RULES 第 9 節）：Claude Sonnet 5.5／Mode：靜默自主巡航／Effort：High；現行值只以 HANDOFF 最新 Resume Checkpoint 為準。
沒有客戶新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```

- **仍 NOT VERIFIED**：PIT、cron 成功率（台股缺 11-11 原因）、來源授權原文、Cloud／真機／Real 軸量測、Streamlit Cloud 追蹤分支、部署端市場位階實況、「V1 CSV」來源、ETF Managers 2026-11-16 20:00 UTC 首次排程、DEC-175／DEC-176 fence 逐字一致性。本段單組撰寫，未經第二組驗證。


## 2026-11-12｜六處差異收尾後最新接手點（只追加；非 QA PASS；~~本段為現行有效接手點~~〔已被檔尾 2026-11-12「DEC-177 登錄後」短段取代（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）〕）

> **取代關係**：本段取代上方「2026-11-12｜Batch 3 同步後最新接手點」（`docs/HANDOFF.md` 第 517 行起，撰寫時 main `85c65dfc` 的行號，僅供定位）的現況效力（有意識的更新，不是漏刪；2026-11-12；決策者 AI 總管〔事實更新〕）。**該段（含其 Resume Checkpoint 表 `:525`～`:539` 各欄的「Draft／待 QA／待合併」敘述、時間戳 `2026-11-12T16:07:07Z`、main 欄 `76ed4b7b`、分支 `docs/ssot-sync-batch3-20261112`、current PR 欄「#1174（Draft）」、「已完成」表缺 #1174）皆為 #1174 合併前的時點快照，已過期**；該段標題中的「本段為現行有效接手點」已就地以刪除線標示（同一行內、原文保留）。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate。**不另建第二份 handoff**（`PROJECT_RULES.md` §20.1）。本段不重複 BACKLOG／DECISIONS 全文，細項見指標。 **另：標題的「六」為派工用詞，與下方處置表的列數無對應。**
> **單組聲明**：本段與本 PR 的四檔同步為**單組作者撰寫，未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；不得被引用為「已 QA PASS」。**不是授權**；不解除任何 Gate／HOLD。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄；欄位名稱與上方 `:523` 表頭一致）

| 欄位（§20.2） | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | `85c65dfcfc95abd34b9da3762fb2499200edc336`（#1174 squash 合併點；2026-11-12 `git fetch origin main` 實查，FACT；cron 與其他 PR 會推進 main，**一律重查**） |
| current working branch | `claude/stock-dashboard-handoff-sync-ulwq8s`（本同步 docs PR 的 head；合併後可為任何新分支） |
| current PR | 本 PR（號碼以 GitHub 為準；head＝上列分支者）。其餘 Open PR（各 PR 最後更新／fetched_at 約 2026-11-12 17:29–17:45Z 的**時點快照**，讀取時間以本段 checkpoint 為準，base 皆為 main `85c65dfc`〔#1164 除外，其 base 為 `7eb48d6c`〕，**cron 會推進，一律重查**）：**#1164**（REORG3C 歸檔，**Draft**，mergeable_state=`behind`，head `6fddc582`，base `7eb48d6c`）；資料 PR **#1124** head `3cd3f525c345327ef9f90b71b28f2e262202d5dd`（派工訊息所述 5 commits、PR 自述 fetched_at 17:29:27Z、check runs 0〔本組 MCP 重讀 0〕）、**#1125** head `cf4739c525052f38410d991eec24da83966f4738`（fetched_at 17:41:57Z）、**#1126** head `1654ae6096c31157417c0fe2731bb214d4a2b077`——三者皆 open、非 draft、mergeable_state=blocked（派工訊息所述）、**HOLD，皆不碰**。#1119 不在 Open PR 清單，僅為 HOLD 項目名稱 |
| current task / batch | **無進行中的客戶批次**；僅有本同步 PR＝總管派工的 docs-only 收尾（三個 Item：① #1169 複驗結論同步、② 76ed4b7b push CI 紅燈證據記錄、③ 其餘交接差異同步）。做完即停止擴張並回報 |
| completed in this batch | 見下方「已完成」表；本同步 PR 本身尚未合併 |
| exact current stopping point | 本 PR 三個 commit 已推送（作者不建立 PR，由總管建立）；待非作者獨立 QA 與同 head 原生 CI。**未做**：任何 UI／資料／workflow／測試變更；#1165 兩份文件的勘誤回寫；D6 測試修復 |
| next single action | 本 PR：非作者 QA＋同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean 後依 Auto-Ship Gate 判斷（作者不自行合併）。**合併後無客戶新裁示即停手，只做被動觀察**（見「唯一安全下一步」） |
| tests / CI 已完成 | 作者端本機：grep 命中這四檔（`HANDOFF`／`BACKLOG`／`DECISIONS`／`PROJECT_STATE`／`PROJECT_RULES`）的守衛測試與 `tests/test_sec_*` 系列等 17 檔實跑，結果見 PR 描述（作者端自查，**非 QA**）。各已合併 PR 的 QA／CI 見「已完成」表（轉述，未逐 PR 重讀 check runs） |
| tests / CI 尚未完成 | 本 PR 的非作者獨立 QA、同 head 原生 CI；#1169 複驗內事實的再驗；D6 紅燈的 CI 當次實例直接驗證 |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD（客戶 DEC-176(a) 方案 A；非合併授權）；#1164 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate、預設 UI 切換（全部未動；本 PR 未解除任何一項）。**VG1／VG2 是 Visual Gate 候選，不是 Stop Gate**，但列入待客戶裁示清單 |
| 是否存在 uncommitted / unpushed work | 否（本 PR 推送後；以 `git status`／GitHub 實查為準） |
| relevant evidence location | `docs/DECISIONS.md` 檔尾兩小節「DEC-174／DEC-176 後續註記：#1169 獨立複驗結論的有效讀法」「後續註記：76ed4b7b push CI 紅燈證據」；`docs/BACKLOG.md` 檔尾（#1169 勘誤指標、`DEC176-REVERIFY-R1R5-CANDIDATES`、`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`、REORG3C 進度追加、`DEC176-DPE7-1119-CHECKPOINT`、`DEC176-VG1-VG2-PENDING-TRACK`）；`docs/PROJECT_STATE.md` §70.14；`docs/vnext/NEWUI2_INDEPENDENT_REVERIFICATION_2026-11-12.md`、`NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md`、`DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md`、`DAILY_DATA_PR_PIT_CRON_INVESTIGATION_2026-11-12.md` |
| recommended Model | Claude Sonnet 5.5（沿用上段所載客戶派工訊息指定；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| recommended Effort | High；Mode：靜默自主巡航（沿用上段所載客戶派工訊息指定；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| last checkpoint timestamp | 2026-11-12T22:01:33Z（`date -u` 實查；PR 推送前最後查核） |

### 已完成（FACT 除另註；QA／CI 為合併提交訊息與派工訊息自述，**本組未逐 PR 重讀 check runs**）

| PR／commit | 內容 | merge／commit SHA | 非作者 QA | 同 head 原生 CI |
|---|---|---|---|---|
| #1165～#1173 | 見上方「Batch 3 同步後最新接手點」段的「已完成」表（含 #1173 `76ed4b7b`） | 見該表 | 見該表 | 見該表 |
| #1174 | DEC-176 登錄與五檔同步（Batch 3 SSOT 同步） | `85c65dfc`（head `e589be3b`；GitHub MCP 重讀：2026-11-12T17:02:54Z squash 合併，FACT） | 獨立 QA ＋兩輪 Delta PASS（提交訊息自述） | 同 head `e589be3b` 五項全綠（提交訊息自述）；main push run 43265246088 success（本組 MCP 重讀 run 層級） |
| 本 PR commit 1 | #1169 複驗結論有效讀法：DECISIONS 小節、BACKLOG 勘誤指標＋`DEC176-REVERIFY-R1R5-CANDIDATES`、PROJECT_STATE §70.14.1 | `0e2bf37d`（分支上；squash 後以 main 為準） | 未做（本 PR 待 QA） | 未做 |
| 本 PR commit 2 | 76ed4b7b push CI 紅燈證據：DECISIONS 小節、BACKLOG `DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`、PROJECT_STATE §70.14.2 | `22e313c9`（同上） | 未做 | 未做 |
| 本 PR commit 3 | 其餘交接差異同步（本段、BACKLOG 進度追加與新列、PROJECT_STATE §70.14.3） | 本段所在 commit（SHA 以 `git log` 為準） | 未做 | 未做 |

### 六處差異處置表（「①②③」＝本批三個 Item；「a～g」＝Item 3 內的七個子項；**此對映為撰寫組的解讀，總管若另有定義請更正**）

| 項 | 差異 | 處置 | 狀態 |
|---|---|---|---|
| ① | #1169 複驗結論未同步到 DECISIONS／BACKLOG／PROJECT_STATE | 檔尾追加有效讀法與勘誤指標（E-1～E-13、R1～R5、B1、N-1 部分推翻）；#1165 兩份文件本身**不改** | 已記錄（單組；未經 QA）。#1165 文件回寫勘誤＝待總管／客戶 |
| ② | main push `76ed4b7b` PR Check 紅燈 | 記錄證據與口徑（高度可能為測試偵測器非決定性缺陷，**未直接驗證**），不修 | 已記錄；修測試＝待客戶另案授權 |
| ③ | 其餘交接差異 | 見下 a～g | 見下 |
| a | 資料 PR 最新 head 與 HANDOFF 舊 head（`fc447def`／`1efb178a`／`428258b3`）不一致；三個資料 PR 各「3 個提交」（`DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md` §1 第 1 點約第 21 行、資料 PR 現況表約第 37 行；行號為撰寫時 main `85c65dfc`，僅供定位）已過期（現 5 commits，派工訊息所述） | 本段 Resume Checkpoint 記時點快照；`docs/vnext/` 文件已標「開工時實取」屬時點快照，**不改** | 已記錄（時點快照，cron 會推進） |
| b | HANDOFF 檔尾段停在 #1174 合併前；BACKLOG 背景段與 PROJECT_STATE 基準停在 `76ed4b7b` | 本段取代；舊段標題以刪除線標示；BACKLOG／PROJECT_STATE 以檔尾追加更新基準 | 已修（以追加方式） |
| c | REORG3C 三列（`REORG3C-REF-SYNC`／`REORG3C-SEC3-HEADER`／`REORG3C-DEC092-L309-MOVE`）進度未記 | BACKLOG 檔尾追加進度註記（不改原列）；REF-SYNC 剩餘舊引用是否已處理 | 已記錄；**剩餘舊引用 NOT VERIFIED** |
| d | PROJECT_STATE §70.13 基準 main 過期一個 commit | §70.14.3 追加基準更新（#1174 docs-only，未改 §70.13 所述 UI2／資料層事實） | 已記錄 |
| e | DPE-7 的 11-19 提早決定檢查點只在 `docs/vnext/` 文件，BACKLOG／HANDOFF 十五欄沒有 | BACKLOG 新列 `DEC176-DPE7-1119-CHECKPOINT`；本段待客戶裁示清單列入 | 已記錄（11-19 是 AI 推薦的檢查點，**非客戶裁示**；不答＝維持 A） |
| f | VG1／VG2 未列入待客戶裁示清單 | BACKLOG 新列 `DEC176-VG1-VG2-PENDING-TRACK`；本段待客戶裁示清單列入 | 已記錄 |
| g | 使用者點名仍待客戶正式選擇的項目（🗂 A／B／C、C-16、C-17、§10 ①⑥⑦） | 本段待客戶裁示清單如實列出（已讀 `NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` 確認各編號所指） | 已記錄；**AI 推薦 A ≠ 客戶核准** |

### blocking issues

**無工程阻塞。** 所有施工類下一步都卡在**待客戶裁示**（見下表）；沒有裁示時預設維持 HOLD、不動工。

### 唯一安全下一步

本同步 PR 合併後：**無客戶新裁示 → 停手，只做被動觀察**（看後續 PR 的 `ui2-browser` cell 有無再出 exit 127；看 main push CI 有無再出 D6 紅燈〔紅燈時先看失敗片段是否在元素 ID 內，**rerun 通過不等於已修**〕；看 #1124～#1126 是否仍 open；11-21 `update_fundamentals` 的實際結果）。**若客戶回覆**任一裁示，再**依該裁示範圍**辦理，且仍須 `CLAUDE.md` §-1、文字線框 Gate（UI 新 layout／欄位／文案）、非作者 QA、同 head CI。DEC-175／DEC-176 不是施工授權（DEC-176(c)）。

### 待客戶裁示清單（附推薦者為 AI 推薦＝RECOMMENDATION，非客戶裁示；沒答的項目視為維持 HOLD）

1. **🗂 資料新鮮度總覽 A／B／C**（`DEC176-FRESHNESS-WIREFRAME-PICK`）：選 A／B／C／A首屏＋B展開層／其他。**AI 推薦 A（展開層沿用 B）＝RECOMMENDATION，不是客戶核准**。出處：`NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md`（#1173）§0、§7；一鍵回覆格式 §7.2。
2. **C-16**（B 案列順序：依 §1.2 固定清單順序，或改依 `data_categories` 分類 SSOT）、**C-17**（C 案「未載入」放進「需要注意」或另設「尚未檢查」區）。出處：同文件 §9 候選總表。
3. 同文件 **§10 ①**（完整資料健康度落點：👤 我的 或 🗂；撰寫組未找到明確改派裁示，不自行折衷；`DEC176-HEALTH-ESCALATION-1`）、**⑥**（方案 A 的 Level 1 逐項狀態在預設收合明細內：(a) 接受 A／(b) 明細預設展開／(c) 改採 B；AI 推薦 (a)）、**⑦**（本草案與 HANDOFF／五頁稽核 §11「需客戶先裁示」的張力，含是否占用 DEC-174「每批最多三項」名額）。§10 另有 ②③④⑤，非使用者本次點名項，本清單不展開。
4. **VG1／VG2**（`DEC174-VG1-FAKE-REAL-LOOK`／`DEC174-VG2-FAKE-ACCOUNT-CONFLICT`，P2、blocked-on-customer，追蹤 `DEC176-VG1-VG2-PENDING-TRACK`）：FAKE／Real 標示樣式、FAKE 👤 預設帳戶態衝突。Visual Gate 候選（不是 Stop Gate）；先文字線框＋推薦理由，客戶拍板前不寫 UI code。複驗 R4 併入 VG1。
5. **資料 PR #1124～#1126**（`DEC176-DATA-PR-EVIDENCE-DECISIONS`）：若考慮日後放行，最少答 **DPE-3**（外部對帳是否牽涉資料來源使用條款）、**DPE-6**（貼 Streamlit Cloud 設定頁的 Repository／Branch／Main file，不貼 secrets）；本輪完全不考慮放行則可都不答。處置（合併／關閉）本身仍須客戶另行裁示。
6. **DPE-7 的 11-19 檢查點**（`DEC176-DPE7-1119-CHECKPOINT`）：11-21 的 `update_fundamentals` 仍裸推 main、預期被分支保護擋下（INFERENCE）；`docs/vnext/DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md` DPE-7 現推薦 A（不處理、11-21 觀察），「11-19 前若客戶希望 11-21 的財報更新進 main，再改選 B（設計稿）」。**11-19 是 AI 推薦的提早決定檢查點，不是客戶裁示；不答＝維持 A（觀察）。**
7. **接線前決策單**（`DEC176-GATE-SHEET-CUSTOMER`）：`DATA_WIRING_GATE_DECISION_SHEET_2026-11-12.md` 的 `DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`／`I1144-WIRING-GATE`；不答＝維持 HOLD。
8. **`DEC174-B1-INDEP-QA` 需總管／客戶指派**：#1169 複驗是單組產出，是否視為「非作者獨立 QA」由總管裁定；若要真正的非作者獨立 QA（含 R1～R5 渲染重現的再驗），啟動需客戶指派（DEC-174 每批最多三項）。連帶：**#1165 兩份文件是否回寫勘誤附註**、複驗 E-10（`READY` 標示）／E-13（Digest 查法）的處置，待總管／客戶。
9. **D6 測試偵測器缺陷是否修**（`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`，P2）：需客戶另案授權才可修測試；方向＝掃描前正規化 `$$ID-<32hex>`，不得放寬禁字集。
10. 既有：`I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`（DEC-171）；Q5（DEC-173：是否及何時重議，`REORG3C-Q5-GATE`）。

### 禁止事項

無客戶指派不動工。**#1124～#1126 維持 HOLD：不合併、不關閉、不 rebase**；**#1164 不擅自處置**（不 rebase、不評論、不動 branch）；**不清理 `.claude/worktrees/`**（含一個有 5 個 staged changes 的舊 worktree——該 worktree 不在本容器，**未從此處驗證**）；不刪來源未確認的遠端分支；不改舊 UI、不切預設 UI；不改 UI／資料來源／DB 結構／cron／Secrets／OneBrain／Risk Cap／投資公式；**不解除 `DG-SCOPE`／`DG-LIC`／`DG-PIT`／`DG-COV` 或 `I1144-WIRING-GATE`**；**不執行 Actions 歷史清理**（Runs／Artifacts 刪除不可逆，屆時須客戶逐批明示）與死碼清理；不新增 API／MCP／fetcher／cron／Secrets／workflow 變更（降低 matrix／no-skip／`ui2-browser-gate` 一律禁止）；不改 `CLAUDE.md`／`PROCESS.md`／`PROJECT_RULES.md`；不把 AI 推薦（含「推薦 A」「11-19 檢查點」）寫成客戶裁示；不把 CI 綠燈說成 Cloud／資料來源已驗證；不把 DEC-175／DEC-176 讀成開工指派；每批最多三項、寫入序列化。

### 先讀 SSOT 順序

`CLAUDE.md`（§-2、§-1.5.D、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§23）→ `docs/DECISIONS.md`（DEC-176／DEC-175／DEC-174 與檔尾兩小節）→ `docs/BACKLOG.md` 檔尾（由「DEC-176 結果同步」起往下）→ `docs/PROJECT_STATE.md` §70.13～§70.14 → 本段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。

### 風險

(1) 本 PR 單組作者撰寫，未經非作者獨立 QA；(2) #1169 複驗內事實（含紅隊渲染重現）未被再次重驗，且 #1165 兩份文件仍含被修正措辭（本批不改）；(3) D6 紅燈機制為兩組調查一致的推論，**CI 當次實例未直接驗證**，且「其他測試是否有同類缺陷」未掃——每個跑到該測試檔的 pytest 行程（PR CI 與 main push 的 fast lane 都會跑到該檔）約有 0.54～0.63% 機率再出紅燈（機率為調查組估算，兩組自算一致，本組未重算），rerun 通過不等於已修；(4) concurrency `cancel-in-progress: true` 使連續 push 的前一個 push run 可能被取消，push CI 不一定完整；(5) #1171 修正有效性仍 NOT VERIFIED；(6) 資料 PR 長期不處理：台股卡持續落後；11-21 `update_fundamentals` 直推 main 預期被保護擋下（INFERENCE）；(7) 資料 PR head 為各 PR 最後更新／fetched_at 約 17:29–17:45Z 的時點快照（讀取時間以本段 checkpoint 為準），cron 會推進，一律重查；(8) DEC-176 fence 與客戶原訊息逐字一致性 NOT VERIFIED。

### 下一批候選（最多 3 項；僅候選，**需客戶指派，非授權**；啟動仍須客戶指派，`CLAUDE.md` §-1）

> 方向：回到 **UI 與資料契約雙軌**（DEC-174／DEC-175），每批最多三項。

1. **等待客戶對 wireframe／DG／DPE／VG 的回覆**（上方清單 1～7）——需客戶裁示；回覆前不施工。
2. **docs 微批**：BACKLOG `DEC176-GAP-*` 八項小缺口＋#1165 兩份文件勘誤附註回寫（若客戶／總管同意）——不需新裁示，但需客戶下達指派。
3. **被動觀察**（`DEC176-CI-1171-VALIDITY`、`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`、11-21 `update_fundamentals`）——不需客戶裁示；再出現才評估。

### 新對話接手提示語（可直接貼入新對話）

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA、Open／Draft PR（head／base／CI／review）；2. 讀 docs/DECISIONS.md 最新 DEC（目前 DEC-176，檔尾另有兩則只追加後續註記）；3. 讀 docs/HANDOFF.md 檔尾最新「接手點」段（十五欄 Resume Checkpoint；以標題「六處差異收尾後最新接手點」為準，其上各 2026-11-12 接手點段為過期時點快照）；4. 再讀 CLAUDE.md（§-2、§-1.5.D、§1）、PROCESS.md、PROJECT_RULES.md（§20）。
不得把舊 HANDOFF 段落或聊天摘要當最新事實；舊段已過期的敘述以刪除線標示。HANDOFF 不是完成證明。
HOLD／禁止（全部未解除）：#1124～#1126 資料 PR（不合併／關閉／rebase）、#1164（不擅自處置）、#1119；DG-COV／DG-PIT／DG-LIC／DG-SCOPE、I1144-WIRING-GATE、G-F2～G-F6、Digest A3、market.health、外資 L3、Q5；不改舊 UI、不切預設 UI、不清理 .claude/worktrees/、不提前清理 Actions Runs／Artifacts／死碼；不新增 API／cron／Secrets；不降低 CI matrix／no-skip／ui2-browser-gate。
權限邊界：DEC-175 與 DEC-176 都不是無條件 UI／資料施工授權，不解除 CLAUDE.md §-1、文字線框 Gate、資料接線 Gate、獨立 QA、CI；既有明確核准的工作可依已批准範圍繼續，不必重新請示。
新 UI layout／欄位／文案先出文字線框等客戶拍板；每批最多三項；作者不自行合併，須非作者獨立 QA＋同 head 五項原生 CI。
AI 推薦（如「推薦 A」「DPE-7 11-19 檢查點」）不是客戶裁示；FACT／INFERENCE／NOT VERIFIED 要分開寫；CI 綠不等於 Cloud／資料來源已驗證；#1169 複驗是單組產出，不等於 DEC174-B1-INDEP-QA 結案；D6 紅燈「高度可能為測試偵測器非決定性缺陷」未被直接驗證，不得記為已證實的偶發誤報，rerun 通過不等於已修。
未合併 PR 的 head 是各 PR 最後更新／fetched_at 約 2026-11-12 17:29–17:45Z 的時點快照（讀取時間以本段 checkpoint 為準），cron 會推進，一律以最新 GitHub 為準：#1164 6fddc582（Draft）、#1124 3cd3f525、#1125 cf4739c5、#1126 1654ae60——全部不碰。
Model／Mode／Effort（客戶派工訊息指定，經轉錄、逐字 NOT VERIFIED；PROJECT_RULES 第 9 節）：Claude Sonnet 5.5／Mode：靜默自主巡航／Effort：High；現行值只以 HANDOFF 檔尾最新 Resume Checkpoint 為準。
沒有客戶新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```

- **仍 NOT VERIFIED**：PIT、cron 成功率（台股缺 11-11 原因）、來源授權原文、Cloud／真機／Real 軸量測、Streamlit Cloud 追蹤分支、部署端市場位階實況、D6 紅燈 CI 當次實例、REORG3C-REF-SYNC 剩餘舊引用、`.claude/worktrees/` 舊 worktree 內容、DEC-175／DEC-176 fence 逐字一致性。本段單組撰寫，未經第二組驗證。


## 2026-11-12｜DEC-177 登錄後（~~現行有效接手點~~〔已被檔尾 2026-11-13「UI 實作前調查與裁示單提交後最新接手點」取代（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕；只追加；非 QA PASS；15 欄 Resume Checkpoint 於下方）

> 本段取代上方「六處差異收尾後最新接手點」的現況效力（該段標題已就地以刪除線標示；有意識的更新，不是漏刪）。15 欄 Resume Checkpoint 見本段下方「Resume Checkpoint」表（`PROJECT_RULES.md` §20.2）；細項見 `docs/DECISIONS.md` DEC-177、`docs/BACKLOG.md` 檔尾「DEC-177 登記」、`PROJECT_RULES.md` 第 33 節。GitHub 實況優先於本段；接手前先做 LIVE GitHub Verification Gate（`PROJECT_RULES.md` 第 32 節）。**單組撰寫；本段所在 PR（#1176）兩組非作者 QA 已回報 PASS with fixes，修正於後續 commit，QA 複驗與同 head 原生 CI 仍待完成。不是授權。**
> **PROJECT_RULES 落點**：本 PR 修改 `PROJECT_RULES.md` 的落點為撰寫組依該檔為永久規則 SSOT 的角色所選，客戶訊息二.1 只要求「以獨立 docs PR 記錄…預防性交接制度」，未逐字點名檔案；#1175 時期 HANDOFF 的「不改 `PROJECT_RULES.md`」為該批範圍限制，不適用本批。
> **新對話接手提示語改指本段**：上一段「六處差異收尾後最新接手點」內「新對話接手提示語」中「以標題『六處差異收尾後最新接手點』為準」的指引**已過期**，改指本段（標題「DEC-177 登錄後」）；新提示語見本段末。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄；欄位名稱與次序與上方「六處差異收尾後最新接手點」表頭一致）

| 欄位（§20.2） | 內容（2026-11-12） |
|---|---|
| latest verified main SHA | `880bc17c784ad8ec2ac674bf52f8b98929786304`（#1175 squash 合併點；2026-11-12 `git fetch origin main` 實查，FACT；cron 與其他 PR 會推進 main，**一律重查**） |
| current working branch | `claude/stock-dashboard-handoff-sync-ulwq8s`（本 docs PR 的 head；合併後可為任何新分支） |
| current PR | **#1176**（本 docs PR「A」，head＝上列分支；非 Draft 與否以 GitHub 為準）。其餘 Open PR（2026-11-12 GitHub MCP 實查，時點快照）：**#1164**（Draft，head `6fddc582`，HOLD）；資料 PR **#1124**（head `3cd3f525`）、**#1125**（head `cf4739c5`）、**#1126**（head `1654ae60`），皆 HOLD；cron 會推進，一律重查 |
| current task / batch | 客戶 2026-11-12「UI 主線恢復與預防性交接制度」（DEC-177）本批三項：① 獨立 docs PR（本 PR）；② 最小 UI 第一版實作（尚未開始）；③ 非作者 QA／同 head CI／手機首屏與缺值語意驗收＋收尾同步（尚未開始）。依序進行，不得多組同時寫同一治理文件 |
| completed in this batch | DEC-177 登錄（DECISIONS）、`PROJECT_RULES.md` 第 33 節、BACKLOG 三列、本段；見下方「已完成」表。本 PR 尚未合併 |
| exact current stopping point | 本 PR 已推送，兩組非作者 QA 回報 PASS with fixes，修正 commit 已推送；待 QA 複驗與同 head 五項原生 CI。**未做**：任何 UI／資料／workflow／測試變更；最小 UI 第一版的前置調查（`SHOWN_FOLDS`／UI 契約／測試 allowlist 是否需突破） |
| next single action | 本 PR：QA 複驗＋同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean 後依 Auto-Ship Gate 判斷（作者不自行合併）。**合併後**：調查確認 `DEC177-UI-DATA-FRESHNESS-OVERVIEW-V1` 是否需要突破白名單／契約／allowlist；結論出來前不寫 UI code。無客戶新裁示則不做其他事 |
| tests / CI 已完成 | #1175 已合併，其 main push CI run 43325022430（event=push、head `880bc17c`）conclusion＝success（2026-11-12 GitHub MCP 重讀 run 層級，FACT；未逐 job 展開）。本 PR 作者端：grep 命中四份治理文件名稱的 6 個測試檔（`test_batch_z60`、`test_p02_find_v2_cards`、`test_p04_hold_v2_cards`、`test_ui2_active_contract_docs`、`test_ui2_contract_teeth_pending`、`test_ui2_p1_human_text`）實跑 3232 passed、6 skipped、1 deselected、3 xfailed（作者端自查，**非 QA**；修正 commit 後已重跑，結果見 PR 描述／後續回報） |
| tests / CI 尚未完成 | 本 PR 的非作者 QA 複驗、同 head 五項原生 CI；D6 紅燈偶發機率（約 0.5～0.6%）依舊存在，rerun 通過不等於已修；最小 UI 實作的 QA／CI（尚未開始） |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD；#1164 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate、預設 UI 切換（全部未動；本 PR 未解除任何一項）。VG1／VG2 是 Visual Gate 候選，不是 Stop Gate |
| 是否存在 uncommitted / unpushed work | 以 `git status` 實查為準：撰寫本段時，修正內容於本 commit 提交並推送後為「否」（若讀到此段時分支落後或有新 commit，請重查） |
| relevant evidence location | `docs/DECISIONS.md` DEC-177（檔尾）；`PROJECT_RULES.md` 第 33 節；`docs/BACKLOG.md` 檔尾「DEC-177 登記」；`docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md`；`docs/vnext/DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md`；`docs/vnext/DATA_WIRING_GATE_DECISION_SHEET_2026-11-12.md`；歷史接手點 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` |
| recommended Model | Sonnet 5.5（依客戶本次訊息；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| recommended Effort | High；Mode：靜默自主巡航（依客戶本次訊息；**現行值只維護於此處**） |
| last checkpoint timestamp | 2026-11-12T23:47:13Z（`date -u` 實查；本 commit 撰寫時） |

### 已完成（FACT 除另註）

| PR／commit | 內容 | merge／commit SHA | 非作者 QA | 同 head 原生 CI |
|---|---|---|---|---|
| #1175 | 六處交接差異收尾（#1169 複驗有效讀法、76ed4b7b CI 紅燈證據、HANDOFF／BACKLOG／PROJECT_STATE 基準同步） | `880bc17c`（main） | 獨立 QA 兩組＋Delta（提交訊息自述） | 同 head `6e4dfc16` 五項全綠（提交訊息自述）；main push run 43325022430 success（本組 MCP 重讀 run 層級） |
| #1176（本 PR，commit `57d3bfdc` 及其後修正 commit） | DEC-177 登錄、`PROJECT_RULES.md` 第 33 節、BACKLOG 三列、HANDOFF 本段 | 未合併 | 兩組非作者 QA 回報 PASS with fixes（總管轉述）；修正後複驗待做 | 待同 head 五項原生 CI |
| DEC-177 | 客戶 2026-11-12 UI 主線恢復與預防性交接制度裁示轉錄（fence sha256 `8b059bb5…`） | 隨 #1176 | 同上 | 同上 |

### 摘要與待辦（補充；與上表並讀）

- **main**：`880bc17c`（#1175 squash；2026-11-12 本組 `git fetch origin main` 實查；**時點快照，會漂移，一律重查**）。DEC-177 所在 docs PR 合併後 main 會前進。
- **Open PR（2026-11-12 GitHub MCP 實查，時點快照）**：#1164（Draft，REORG3C DEC092 歸檔，head `6fddc582`，HOLD）；#1124／#1125／#1126（每日資料 PR，head 各自推進，HOLD）。
- **本批三項狀態（客戶 2026-11-12 DEC-177「二」）**：① 獨立 docs PR（記錄 UI 方向、授權邊界、預防性交接制度）＝**本 PR（A），待非作者 QA 與同 head 五項原生 CI，未合併**；② 最小 UI 第一版實作＝**尚未開始**；③ 非作者 QA／同 head CI／手機首屏與缺值語意驗收＋同步收尾＝**尚未開始**。
- **已裁示（DEC-177）**：🗂 資料新鮮度總覽採 **A 首屏＋B 展開明細**（八項固定清單與既有順序；首屏顯示已接入／尚未接線／五態計數含 0；明細預設收合；只用既有資料日與距今天數、不新增 `fetched_at`／`published_at`；保留授權與發布時點「未知／未評估」說明；保留手機首屏四問與主 CTA；完整資料健康度仍在 👤 我的、不搬入口；C-16 採既有固定順序、C-17 不適用；§10 ⑥ 採 (a)；§10 ⑦ 確認為本次明確派工）。允許依核准線框做**最小 UI 第一版實作**，**不解除**資料接線、來源授權、PIT、Coverage、Old UI Removal、正式切換 Gate。**預防性交接制度**已登錄 `PROJECT_RULES.md` 第 33 節（「更早核准紀錄」NOT FOUND，依本次客戶訊息登錄）。
- **仍 HOLD**：#1124～#1126、#1164、#1119；`DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`、`I1144-WIRING-GATE`；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察）、**11-19 檢查點**保留；Old UI、正式 UI 切換、資料庫重建、新 API／來源、Actions 清理；不清理 `.claude/worktrees/`。
- **待客戶裁示（A／B／C、C-16／C-17、§10 ⑥⑦ 已裁示，不再列；以下為仍待項，附推薦者為 AI 推薦＝RECOMMENDATION，非裁示；沒答＝維持 HOLD）**：(1) **`DEC177-SHOWN-FOLDS-QUESTION`**（條件式：UI 調查若確認第一版需新增 `SHOWN_FOLDS` 條目／UI 契約／測試 allowlist，須先提精確範圍與最小修改方案；**尚未確認是否需要**）；(2) **DPE-7**：客戶已定維持 A（觀察）；11-19 為保留之檢查點，僅在客戶想讓 11-21 財報進 main 時才需另答（`DEC176-DPE7-1119-CHECKPOINT`），不屬「仍待裁示」；(3) **VG1／VG2**（`DEC174-VG1-FAKE-REAL-LOOK`／`DEC174-VG2-FAKE-ACCOUNT-CONFLICT`）；(4) **DPE-3／DPE-6**（若日後考慮放行 #1124～#1126；`DEC176-DATA-PR-EVIDENCE-DECISIONS`）；(5) 接線前決策單 `DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`／`I1144-WIRING-GATE`（`DEC176-GATE-SHEET-CUSTOMER`）；(6) `DEC174-B1-INDEP-QA` 判定與 #1165 勘誤附註回寫；(7) D6 偵測器是否修（`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`，客戶已定為「另批提案」）；(8) `I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`、Q5（`REORG3C-Q5-GATE`）。（此清單由 HANDOFF 前一段「待客戶裁示清單」扣除已裁示項目整理，**單組核對，非窮舉宣稱**；`DEC176-HEALTH-ESCALATION-1` 的結案與否由總管判定。）
- **下一個唯一安全動作**（AI 排序，沿客戶「依序進行」；客戶原文允許在不突破 Gate 的範圍直接最小實作，是否有此範圍由調查決定）：本 docs PR 通過非作者 QA、同 head 五項原生 CI 並合併後，由**調查**確認 `DEC177-UI-DATA-FRESHNESS-OVERVIEW-V1` 第一版是否需要突破 `SHOWN_FOLDS`／UI 契約／測試 allowlist。**調查結論出來之前不得寫 UI code。** 不需要突破 → 依核准線框做最小實作；需要 → 停在安全點、提裁示單。
- **先讀 SSOT 順序**：`CLAUDE.md`（§-2、§-1.5.D、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§32、§33）→ `docs/DECISIONS.md`（DEC-177、DEC-176、DEC-174）→ `docs/BACKLOG.md` 檔尾（「DEC-177 登記」）→ `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md`（§1.2、§2、§3、§4、§8、§9、§10）→ `docs/PROJECT_STATE.md` §70.13～§70.14（收尾 PR 才會更新 PROJECT_STATE）→ 本段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。
- **NOT VERIFIED**：DEC-177 fence 與客戶原訊息的逐字一致性；預防性交接制度更早核准紀錄；`SHOWN_FOLDS` 是否必須新增條目；#1124～#1126 之 PIT／cron／授權；其餘同上一段。

### 新對話接手提示語（可直接貼入新對話；改指本段）

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA、Open／Draft PR（head／base／CI／review；含 #1176 是否已合併）；2. 讀 docs/DECISIONS.md 最新 DEC（目前 DEC-177，其上 DEC-176／175／174）；3. 讀 docs/HANDOFF.md 檔尾最新接手點段（標題「DEC-177 登錄後」，含十五欄 Resume Checkpoint；上一段「六處差異收尾後最新接手點」及其內舊提示語已過期，不要照舊提示語行事）；4. 再讀 CLAUDE.md（§-2、§-1.5.D、§1）、PROCESS.md、PROJECT_RULES.md（§20、§32、§33）。
客戶已裁示：🗂 資料新鮮度總覽採 A 首屏＋B 展開明細（DEC-177），允許依核准線框做最小 UI 第一版實作，但不解除資料接線、來源授權、PIT、Coverage、Old UI Removal、正式切換 Gate。若第一版需突破 SHOWN_FOLDS 白名單、UI 契約、測試 allowlist，先提精確範圍與最小修改方案、等客戶另行裁示，不得自行放寬；調查結論出來前不寫 UI code；不以 placeholder 冒充真資料。
HOLD／禁止（全部未解除）：#1124～#1126、#1164、#1119；DG-SCOPE／DG-COV／DG-PIT／DG-LIC、I1144-WIRING-GATE；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察），11 月 19 日為保留檢查點；Old UI、正式 UI 切換、資料庫重建、新 API／來源、Actions 清理；不清理 .claude/worktrees/。
每批最多三項；未授權的新工作不得自行啟動；作者不自行合併，須非作者獨立 QA＋同 head 五項原生 CI。預防性交接制度見 PROJECT_RULES 第 33 節：每批結束檢查交接風險，約三批或長篇 QA／CI、重大決策變動時優先安排安全交接；先寫入 GitHub 並驗證，才結束舊對話；Agent 進度回報最小化。
AI 推薦不是客戶裁示；FACT／INFERENCE／NOT VERIFIED 要分開寫；CI 綠不等於 Cloud／資料來源已驗證。
Model／Mode／Effort：Sonnet 5.5／Mode：靜默自主巡航／Effort：High（客戶訊息指定，經轉錄；現行值只以 HANDOFF 檔尾最新 Resume Checkpoint 為準）。
沒有客戶新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```


## 2026-11-13｜UI 實作前調查與裁示單提交後最新接手點（~~現行有效接手點~~〔已被檔尾 2026-11-13「Agents 批次後最新接手點」取代（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕；只追加；非 QA PASS）

> **取代關係**：本段取代上方「2026-11-12｜DEC-177 登錄後」段的現況效力（該段標題已就地以刪除線標示；有意識的更新，不是漏刪）。**該段內的「新對話接手提示語」已過期，改指本段末的提示語**。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate（`PROJECT_RULES.md` 第 32 節）。不另建第二份 handoff（`PROJECT_RULES.md` §20.1）。
> **單組聲明**：本段與本 PR 為**作者單組撰寫，未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；裁示單內的事實來自三組單組調查，作者另自行重核檔案行號並重跑複本實驗。**不是授權**；不解除任何 Gate／HOLD。AI 推薦（含決策單內全部「總管推薦」）一律是 RECOMMENDATION，不是客戶裁示。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄；欄位名稱與次序與上方 2026-11-12 各段表頭一致）

| 欄位（§20.2） | 內容（2026-11-13） |
|---|---|
| latest verified main SHA | `093b323d5f88ce5a1b590948fd7ebbb007131be6`（#1176 squash 合併點；2026-11-13 `git fetch origin main` 實查，FACT；cron 與其他 PR 會推進 main，**一律重查**） |
| current working branch | `claude/stock-dashboard-handoff-sync-ulwq8s`（本 docs PR「B」的 head；#1176 合併後遠端同名分支已刪除，本 PR 為重新推送；合併後可為任何新分支） |
| current PR | **#1177**＝本 docs PR「B」（head＝上列分支者）。其餘 Open PR（2026-11-13 GitHub MCP 實查，時點快照）：**#1164**（Draft，head `6fddc582`，HOLD）；資料 PR **#1124**（head `3cd3f525`）、**#1125**（head `cf4739c5`）、**#1126**（head `1654ae60`），皆 HOLD，cron 會推進，一律重查 |
| current task / batch | 客戶 2026-11-12 DEC-177 本批三項：① 獨立 docs PR＝**完成（#1176 已合併）**；② 最小 UI 第一版實作＝**停在安全點**（未改 `src/`、`tests/`；已提交裁示單 Q1～Q7）；③ 非作者 QA／同 head CI／手機首屏與缺值語意驗收＋同步＝本 PR 為其 docs 同步部分，UI 驗收部分隨 ② 未開始。依序進行，不得多組同時寫同一治理文件 |
| completed in this batch | #1176（DEC-177 登錄、`PROJECT_RULES.md` 第 33 節、BACKLOG 三列、HANDOFF 15 欄段）；本 PR：裁示單 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`、DECISIONS 檔尾後續註記、BACKLOG 檔尾追加、PROJECT_STATE §70.15、本段。見下方「已完成」表 |
| exact current stopping point | 實作前調查完成、裁示單已提交；**等客戶回覆 Q1～Q7**。本 PR 待非作者獨立 QA 與同 head 五項原生 CI。**未做**：任何 UI／資料／workflow／測試變更；`SHOWN_FOLDS`、`WIRED_PATHS`、詞彙守衛、viewport 證據、P3 基準一律未動 |
| next single action | 本 PR：非作者 QA＋同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean 後依 Auto-Ship Gate 判斷（作者不自行合併）。**合併後依第 33 節安全交接**；客戶回覆 Q1～Q7 前不寫 UI code（見下方「下一個唯一安全動作」） |
| tests / CI 已完成 | #1176 同 head `1af7976a` 五項原生 CI 全綠（總管訊息與 #1176 合併提交訊息自述，作者未逐項重讀 check runs）；#1175 main push CI run 43325022430 success（2026-11-13 GitHub MCP 重讀 run 層級）。本 PR 作者端：17 個 `tests/test_ui2_*.py` 基準 1705 passed、3 xfailed、41 deselected（複本實驗用；repo 工作樹未動）；grep 命中治理文件名稱的 6 個測試檔（`test_batch_z60`、`test_p02_find_v2_cards`、`test_p04_hold_v2_cards`、`test_ui2_active_contract_docs`、`test_ui2_contract_teeth_pending`、`test_ui2_p1_human_text`）作者端實跑 3232 passed、6 skipped、1 deselected、3 xfailed（作者端自查，**非 QA**；非作者 QA-B 另實跑 16 檔 `test_sec_*` 等 4651 passed；`test_batch_z59` 在缺 `markdown_it` 的 venv 為環境失敗、裝 markdown-it-py 後全綠〔QA-B 實跑，總管轉述〕；作者的 venv 同樣缺 `markdown_it`，該失敗與本 PR 無關） |
| tests / CI 尚未完成 | #1176 合併後 main push CI run 43334257638（head `093b323d`）撰寫時為 in_progress（2026-11-13 MCP 查），結果 **NOT VERIFIED**；本 PR 的非作者 QA 與同 head 五項原生 CI；D6 測試（`tests/test_d6_diagnostic_no_secret_display.py`）有已知約 0.54～0.63%（每個跑到該檔的 pytest 行程）的非決定性紅燈機率，rerun 通過不等於已修；最小 UI 實作的 QA／CI（尚未開始） |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD；#1164 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate、預設 UI 切換（全部未動；本 PR 未解除任何一項）。Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）是**實作 Gate**（blocked-on-customer）；VG1／VG2 是 Visual Gate 候選，不是 Stop Gate |
| 是否存在 uncommitted / unpushed work | 以 `git status`／GitHub 實查為準：本段撰寫時尚未提交；本 PR 推送後預期為「否」（若讀到此段時分支落後或有新 commit，請重查） |
| relevant evidence location | `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`（裁示單；§5 複本實驗、§6.1 工程對照）；`docs/DECISIONS.md` DEC-177 與檔尾「DEC-177 後續註記：實作前調查結果」；`docs/BACKLOG.md` 檔尾「2026-11-13｜DEC-177 實作前調查與裁示單提交」；`docs/PROJECT_STATE.md` §70.15；`PROJECT_RULES.md` 第 33 節；線框 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md`；歷史接手點 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` |
| recommended Model | Sonnet 5.5（依客戶 2026-11-12 訊息；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| recommended Effort | High；Mode：靜默自主巡航（依客戶 2026-11-12 訊息；**現行值只維護於此處**） |
| last checkpoint timestamp | 2026-11-13T00:19:50Z（`date -u` 實查；本段撰寫時） |

### 已完成（FACT 除另註）

| PR／commit | 內容 | merge／commit SHA | 非作者 QA | 同 head 原生 CI |
|---|---|---|---|---|
| #1175 | 六處交接差異收尾 | `880bc17c`（main） | 獨立 QA 兩組＋Delta（提交訊息自述） | 同 head `6e4dfc16` 五項全綠（提交訊息自述）；main push run 43325022430 success（2026-11-13 MCP 重讀 run 層級） |
| #1176 | DEC-177 登錄（fence sha256 `8b059bb5…eae053`）、`PROJECT_RULES.md` 第 33 節、BACKLOG 三列、HANDOFF 15 欄段 | `093b323d`（2026-11-13T00:05:39Z squash；GitHub MCP 重讀 PR 狀態 merged，FACT） | 兩組非作者 QA 首輪 PASS with fixes（已修於 `1af7976a`）＋兩組 Delta PASS（PR 描述與合併提交訊息自述；作者未重讀 review 紀錄） | 同 head `1af7976a` 五項原生 CI 全綠、review threads 0（PR 描述與合併提交訊息自述）；其 main push run 43334257638 撰寫時 in_progress，**NOT VERIFIED** |
| 本 PR「B」 | 裁示單（Q1～Q7）、DECISIONS 後續註記、BACKLOG 追加列、PROJECT_STATE §70.15、本段 | 未合併 | 待 | 待 |

### 本批三項狀態

1. **獨立 docs PR（登錄 UI 方向、授權邊界、預防性交接制度）＝完成**（#1176 `093b323d`）。
2. **最小 UI 第一版實作＝停在安全點**：實作前調查發現完整「A 首屏＋B 收合明細」在不放寬既有守衛下做不出來（複本實驗：只追加無資料骨架〔方案 X〕全綠但無新鮮度資訊，**總管不建議**；多一列帶台股資料日〔方案 Y〕19 個測試紅，皆為「只有白名單欄位可帶資料」守衛）。**未改任何 `src/`、`tests/`**，已提交裁示單（Q1～Q7）。
3. **非作者 QA／同 head CI／手機首屏與缺值語意驗收＋同步**：docs 同步部分＝本 PR；UI 驗收部分待 ② 有實作後才有對象，**尚未開始**。

### 待客戶裁示（附推薦者為 AI 推薦＝RECOMMENDATION，非客戶裁示；沒答的項目視為維持 HOLD／現狀）

**A. 新增：🗂 資料新鮮度總覽實作裁示單（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）Q1～Q7**（可一行回覆「全部照總管推薦」；範本見裁示單 §0.1）：Q1 是否允許 🗂 頁出現帶真值的欄位（推薦 A 允許：在自動檢查的允許清單新增計數欄位〔階段 2 再加台股／位階兩列〕，並附反向驗證）；Q2 「尚未接線」字樣（推薦 B 改用既有「尚未提供」）；Q3 第一屏三問與舊區塊文字自相矛盾（推薦 A 有意識改寫，裁示單附擬議文案）；Q4 狀態符號（線框 ✅◷◇⛔ vs 現行全站字樣；**推薦 B 沿用現行全站字樣**——2026-11-13 修訂，原推薦 A：作者重現確認這組符號放進狀態欄位會被 `FieldVM`／`ALLOWED_STATUS_PREFIXES` 拒絕，A 的明細列需改共用契約）；Q5 規格缺口（推薦 A）；Q6 收合明細（推薦 C 分兩階段，先做 A 首屏）；Q7 線框文案候選 C-2／C-4 照線框原文（Q4＝B 時 C-4 的「正常」改為「資料日在規則內」，總管草擬待核可），C-7／C-8 階段 2 才定，C-9 不顯示。
**B. 仍待（前段清單扣除已裁示項目；單組核對，非窮舉宣稱）**：(1) **VG1／VG2**（`DEC174-VG1-FAKE-REAL-LOOK`／`DEC174-VG2-FAKE-ACCOUNT-CONFLICT`，Visual Gate 候選，先文字線框＋推薦理由）；(2) **DPE-3／DPE-6**（若日後考慮放行 #1124～#1126；`DEC176-DATA-PR-EVIDENCE-DECISIONS`；處置本身仍須另行裁示）；(3) 接線前決策單 `DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`／`I1144-WIRING-GATE`（`DEC176-GATE-SHEET-CUSTOMER`）；(4) `DEC174-B1-INDEP-QA` 判定與 #1165 兩份文件勘誤附註回寫、複驗 E-10／E-13 的處置；(5) `I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`（DEC-171）；Q5（DEC-173，`REORG3C-Q5-GATE`）是否及何時重議。
**C. 已有客戶定論、不列為待裁示**：DPE-7 **維持 A（觀察）**，保留 **11 月 19 日檢查點**（`DEC176-DPE7-1119-CHECKPOINT`；僅在客戶想讓 11-21 `update_fundamentals` 財報進 main 時才需另答）；D6 偵測器程式修復＝**另批提案**（`DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`，客戶未授權修測試前不動）。

### 仍 HOLD

#1124～#1126（不合併／關閉／rebase）、#1164（不擅自處置）、#1119；`DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`、`I1144-WIRING-GATE`；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察）＋11-19 檢查點保留；Old UI、正式 UI 切換、資料庫重建、新 API／來源、Actions 清理（Runs／Artifacts 刪除不可逆，屆時須客戶逐批明示）；不清理 `.claude/worktrees/`（含一個有 staged changes 的舊 worktree——不在本容器，**未從此處驗證**）；不改 `CLAUDE.md`／`PROCESS.md`；不降低 CI matrix／no-skip／`ui2-browser-gate`；不把 AI 推薦寫成客戶裁示；不把 DEC-175／DEC-176／DEC-177 讀成無條件開工指派。

### 風險

(1) 本 PR 與裁示單單組撰寫，未經非作者獨立 QA；(2) 裁示單事實來自三組單組調查，作者重核了檔案行號並重跑 X、Y 與收合區三個複本實驗，但**未重跑組 V 的 15 檔子集基準**；(3) 部署端位階是否恆 unloaded、viewport 證據能否重生（本沙箱無 Python Playwright）、真瀏覽器 390／1440 實際畫面均 NOT VERIFIED；(4) 階段 1 不動 `src/ui2/**` 是推測，實作時若需動即停手回報；(5) D6 測試約 0.54～0.63% 非決定性紅燈機率仍在，紅燈時先看失敗片段是否在元素 ID 內；(6) `concurrency: cancel-in-progress` 使連續 push 的前一個 push run 可能被取消；(7) 資料 PR 長期不處理：台股卡持續落後（自 2026-11-09）；11-21 `update_fundamentals` 直推 main 預期被保護擋下（INFERENCE）；(8) 未合併 PR head 為 2026-11-13 查詢時點快照，cron 會推進。

### 交接風險檢查（`PROJECT_RULES.md` 第 33 節）

本對話已累積多批（#1175、#1176、本 PR）、長篇 QA／CI 往返與重大決策變動（DEC-177、實作停在安全點、7 題裁示單）→ 依第 33 節「累積約三批或出現長篇 QA／CI、重大決策變動時優先安排安全交接」，**建議在本 PR 合併後安全交接**：先確認本 PR 內容已進 main 並驗證 main push CI、本段與裁示單已在 GitHub，**然後**才結束舊對話，再依 GitHub 最後狀態使用下方提示語開新對話。此為 AI 建議，不是硬性規則；不承諾能讀取剩餘上下文 Token。

### 下一個唯一安全動作

**客戶回覆 Q1～Q7 前不寫 UI code。** 客戶回覆後的第一步：依回覆範圍，以**獨立 PR**做階段 1（A 首屏；預期只動 `src/services/ui2/data_page.py`、`real_canonical.py` 與測試，不動 `src/ui2/**`），遵守寫入序列化、一次一模組、每個放寬附突變測試且不得全域放寬、非作者 QA、同 head 五項原生 CI；若實作中發現需動 `src/ui2/**`（會使 4 份 viewport 證據過期）或超出客戶回覆的範圍，**立即停手回報**。客戶無回覆時：停手，只做被動觀察。

### 先讀 SSOT 順序

`CLAUDE.md`（§-2、§-1.5.D、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§32、§33）→ `docs/DECISIONS.md`（DEC-177 與檔尾「DEC-177 後續註記」、DEC-176、DEC-174）→ **裁示單** `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md` → `docs/BACKLOG.md` 檔尾 → 線框 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` → `docs/PROJECT_STATE.md` §70.13～§70.15 → 本段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。

### #1176 已知 Low 級瑕疵更正註記（有意識的更正，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕；上方各段原文不改）

1. 上一段「六處差異收尾後最新接手點」標題上的取代註記稱「DEC-177 登錄後**短段**」——實際上該段是**完整接手點段**（含 15 欄 Resume Checkpoint、已完成表與新對話接手提示語），不是短段。
2. 「DEC-177 登錄後」段 Checkpoint「tests / CI 尚未完成」欄把 D6 機率寫成「約 0.5～0.6%」——以 **0.54～0.63%（每個跑到該檔的 pytest 行程）** 為準（出處：DECISIONS 檔尾 `76ed4b7b` 小節，調查組估算）。
3. `PROJECT_RULES.md` 33.2 開頭註記稱「『風險提前觸發』出自客戶訊息二.1 與四」——更正：「風險提前觸發」字樣**只出現在客戶訊息二.1**（制度摘要）；第四節原文是「每批結束檢查交接風險；累積約三批或出現長篇 QA／CI、重大決策變動時，優先安排安全交接」，並無該詞。（`PROJECT_RULES.md` 本批不改，僅在此更正。）
4. 「DEC-177 登錄後」段待裁示清單把 DPE-7 的 11-19 檢查點放在列表中（位置與「不屬仍待裁示」的說法拉扯）——更正：DPE-7 **客戶已定維持 A（觀察）**，11-19 僅為保留檢查點，**不屬待裁示**；本段已移至「已有客戶定論」。
5. **本 PR（#1177）初稿的 Q4 前提錯誤已於修正 commit 更正**：初稿曾寫「五態符號 ✅◷◇⛔ 用在 🗂 不會使測試紅、程式內無守衛」——不正確（`FieldVM`／`ALLOWED_STATUS_PREFIXES` 會拒絕這組符號作為狀態欄位字樣；僅純文字可行），Q4 總管推薦因而由 A 改為 B（見裁示單 Q4、§5）。

### 新對話接手提示語（可直接貼入新對話；改指本段）

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA、Open／Draft PR（head／base／CI／review；含本批 docs PR「B」〔裁示單那一個〕是否已合併）；2. 讀 docs/DECISIONS.md 最新 DEC（目前 DEC-177，檔尾另有「DEC-177 後續註記：實作前調查結果」，其上 DEC-176／175／174）；3. 讀 docs/HANDOFF.md 檔尾最新接手點段（標題「2026-11-13｜UI 實作前調查與裁示單提交後最新接手點」，含十五欄 Resume Checkpoint；其上各 2026-11-12 接手點段及其內舊提示語已過期，不要照舊提示語行事）；4. 讀裁示單 docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md；5. 再讀 CLAUDE.md（§-2、§-1.5.D、§1）、PROCESS.md、PROJECT_RULES.md（§20、§32、§33）。
狀態：客戶已裁示 🗂 資料新鮮度總覽採 A 首屏＋B 展開明細（DEC-177），允許最小 UI 第一版實作但不解除任何 Gate；實作前調查發現須先裁示 Q1～Q7（裁示單；可一行回覆「全部照總管推薦」，範本見裁示單 §0.1）。客戶回覆前不得寫 UI code，不得改 SHOWN_FOLDS／WIRED_PATHS／詞彙守衛／viewport 證據／P3 基準。回覆後第一步＝依回覆範圍以獨立 PR 做階段 1（預期只動 src/services/ui2/* 與測試，不動 src/ui2/**；若需動 src/ui2/** 立即停手回報）；每個放寬附突變測試、不得全域放寬；非作者 QA＋同 head 五項原生 CI；作者不自行合併。
HOLD／禁止（全部未解除）：#1124～#1126 資料 PR（不合併／關閉／rebase）、#1164、#1119；DG-SCOPE／DG-COV／DG-PIT／DG-LIC、I1144-WIRING-GATE；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察），11 月 19 日為保留檢查點；Old UI、正式 UI 切換、資料庫重建、新 API／來源、Actions 清理；不清理 .claude/worktrees/；不降低 CI matrix／no-skip／ui2-browser-gate。
每批最多三項；未授權的新工作不得自行啟動；Agent 進度回報最小化（僅阻塞、需客戶裁示、重大里程碑才報告；其餘依既有靜默巡航規則〔整批完成、Model×Effort 需切換、context 不安全等〕）；預防性交接見 PROJECT_RULES 第 33 節。AI 推薦（含裁示單全部「總管推薦」）不是客戶裁示；FACT／INFERENCE／NOT VERIFIED 要分開寫；CI 綠不等於 Cloud／資料來源已驗證。
未合併 PR 的 head 為 2026-11-13 查詢時點快照，一律以最新 GitHub 為準：#1164 6fddc582（Draft）、#1124 3cd3f525、#1125 cf4739c5、#1126 1654ae60——全部不碰。
Model／Mode／Effort：Sonnet 5.5／Mode：靜默自主巡航／Effort：High（客戶訊息指定，經轉錄；現行值只以 HANDOFF 檔尾最新 Resume Checkpoint 為準）。
沒有客戶新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```

- **仍 NOT VERIFIED**：DEC-177 fence 與客戶原訊息逐字一致性；預防性交接制度更早核准紀錄；部署端位階是否恆 unloaded；viewport 證據重生可行性；真瀏覽器 390／1440；#1176 合併後 main push CI（run 43334257638）結果；裁示單 §6.1 與調查事實的單組性。本段單組撰寫，未經第二組驗證。


## 2026-11-13｜Agents 批次後最新接手點（~~現行有效接手點~~〔已被檔尾「#1178 合併後狀態更新」段取代為現況；15 欄僅作欄位模板，下列欄位現況以檔尾新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕；只追加；非 QA PASS）

> **取代關係**：本段取代上方「2026-11-13｜UI 實作前調查與裁示單提交後最新接手點」段的現況效力（該段標題已就地以刪除線標示；有意識的更新，不是漏刪）。**該段末的「新對話接手提示語」已過期，改指本段末的提示語**。GitHub 操作事實優先於本段；接手前先做 LIVE GitHub Verification Gate（`PROJECT_RULES.md` 第 32 節）。不另建第二份 handoff（`PROJECT_RULES.md` §20.1）。
> **單組聲明**：本段與本 PR 為**作者單組撰寫，未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）。**不是授權**；不解除任何 Gate／HOLD。AI 推薦一律是 RECOMMENDATION，不是客戶裁示。

### Resume Checkpoint（`PROJECT_RULES.md` §20.2 十五欄）

| 欄位（§20.2） | 內容（2026-11-13） |
|---|---|
| latest verified main SHA | `63da9515c2f35549aa943a2728e287168632cdb0`（#1177 squash 合併點；2026-11-13 作者 `git fetch origin main` 實查，FACT；cron 與其他 PR 會推進 main，**一律重查**） |
| current working branch | `claude/stock-dashboard-handoff-sync-ulwq8s`（本批 Agents PR 的 head；#1177 合併後遠端同名分支已刪，本批為重新推送；合併後可為任何新分支） |
| current PR | **#1178**（Draft；以 GitHub 為準，head SHA 隨修正 commit 推進）。其餘 Open PR 本批**未重查**，沿用前段時點快照：**#1164**（Draft，head `6fddc582`，HOLD）；資料 PR **#1124**（`3cd3f525`）、**#1125**（`cf4739c5`）、**#1126**（`1654ae60`），皆 HOLD，cron 會推進，一律重查 |
| current task / batch | 客戶 2026-11-13「專業 AI Agent＋六項品質補強」（DEC-178）：**Agents 批次（`DEC178-AGENTS-BATCH-A`）＝本 PR**（三項：三個 Agent 檔＋守衛測試、`PROJECT_RULES.md` 第 34 節路由、DEC-178／BACKLOG／PROJECT_STATE／HANDOFF 同步）。品質補強 Quality Batch 1～3 **尚未開始** |
| completed in this batch | 見下方「已完成」表。本 PR 內容：`.claude/agents/stock-data-integrity.md`、`stock-ui-ux.md`、`stock-independent-qa.md`；`tests/test_agent_definitions_guard.py`（含突變測試）；`PROJECT_RULES.md` 第 34 節；DEC-178（fence sha256 `3479c09d…b473`）；BACKLOG 檔尾 `DEC178-*` 七列；PROJECT_STATE §70.16；本段 |
| exact current stopping point | 本 PR 已推送、待非作者多組獨立 QA 與同 head 五項原生 CI。**未做**：任何 `src/`、`scripts/`、`.github/`、`.claude/settings*`、`CLAUDE.md`、`PROCESS.md`、資料變更；Agent 實際載入驗證（須新對話） |
| next single action | **本 PR 合併後**：新對話以零記憶方式啟動 → **先 `/agents`（及 `/doctor`）驗證三個 Agent 是否被載入**，結果寫回 BACKLOG `DEC178-AGENT-LOAD-VERIFY` → 再開工 **Quality Batch 1（①②③，`DEC178-QUALITY-BATCH-1`）**。若執行者無法使用互動式 `/agents`（無頭環境），改以 `.claude/agents/` 檔案＋守衛測試為證並標 NOT VERIFIED 載入。本 PR 本身：非作者 QA＋同 head 五項原生 CI 全綠＋review threads＝0＋mergeable clean 後依 Merge Gate 判斷（作者不自行合併） |
| tests / CI 已完成 | 作者端實跑（venv，會漂移）：`tests/test_agent_definitions_guard.py` 48 passed（含 37 個突變測試類測試；修正 commit 後）；grep 命中治理文件名稱的 6 個測試檔＋`test_ui2_active_contract_docs`＋`tests/test_sec_*`＋`test_c3_layering_guard`＋`test_resample_audit`＋新守衛，合計 **4729 passed、6 skipped、13 deselected、3 xfailed**（修正 commit 後重跑；修正前為 4712）（含本段 HANDOFF 變更後的完整重跑）。**作者自查，非 QA** |
| tests / CI 尚未完成 | 本 PR 的非作者多組 QA 與同 head 五項原生 CI；#1177 合併後 main push CI 結果本批**未重查（NOT VERIFIED）**；D6 測試（`tests/test_d6_diagnostic_no_secret_display.py`）有已知約 0.54～0.63% 非決定性紅燈機率，rerun 通過不等於已修；三個 Agent 的實際載入（NOT VERIFIED） |
| unresolved true Stop Gates | #1119 HOLD；#1124～#1126 HOLD；#1164 HOLD；`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、G-F2～G-F6、`REORG3C-Q5-GATE`、Old UI Removal Gate、預設 UI 切換（全部未動）。🗂 資料新鮮度總覽 Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）仍 blocked-on-customer，**本批未回答其中任何一題** |
| 是否存在 uncommitted / unpushed work | 以 `git status`／GitHub 實查為準：本段寫入時作者工作樹有待提交變更；推送後預期為「否」（若讀到此段時分支落後或有新 commit，請重查） |
| relevant evidence location | `.claude/agents/`（三檔）；`tests/test_agent_definitions_guard.py`；`PROJECT_RULES.md` 第 34 節；`docs/DECISIONS.md` DEC-178（客戶原文 fence）；`docs/BACKLOG.md` 檔尾「2026-11-13｜DEC-178 登記」；`docs/PROJECT_STATE.md` §70.16；客戶訊息逐字見 DEC-178 fence；🗂 裁示單 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`；歷史接手點 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` |
| recommended Model | Sonnet 5.5（依客戶 2026-11-13 訊息，不可用則選目前高可靠程式模型；經派工訊息轉錄，逐字 NOT VERIFIED；**現行值只維護於此處**） |
| recommended Effort | High；Mode：靜默自主巡航（依客戶 2026-11-13 訊息；**現行值只維護於此處**） |
| last checkpoint timestamp | 2026-11-13T01:27:20Z（`date -u` 實查；本段撰寫時） |

### 已完成（FACT 除另註）

| PR／commit | 內容 | merge／commit SHA | 非作者 QA | 同 head 原生 CI |
|---|---|---|---|---|
| #1175 | 六處交接差異收尾 | `880bc17c`（main） | 見前段（自述） | 見前段（自述） |
| #1176 | DEC-177 登錄、`PROJECT_RULES.md` 第 33 節、BACKLOG 三列、HANDOFF 15 欄段 | `093b323d`（main） | 兩組＋Delta（前段自述） | 同 head `1af7976a` 五項全綠（前段自述） |
| #1177 | 🗂 資料新鮮度總覽實作前調查與裁示單（Q1～Q7）、DECISIONS／BACKLOG／PROJECT_STATE／HANDOFF 同步 | `63da9515`（main；作者 `git fetch` 實查 main 頂端 commit 為此 SHA，FACT） | 派工訊息稱已完成（本組未重讀 review 紀錄，NOT VERIFIED） | 派工訊息稱已完成（本組未重讀 check runs，NOT VERIFIED） |
| 本 PR（Agents 批次） | 三個 Agent 入庫、守衛測試、第 34 節、DEC-178 等同步 | 未合併 | 待 | 待 |

### 本批三項狀態

1. **三個 Agent 檔＋守衛測試**＝已撰寫並於作者端靜態驗證通過；**實際載入 NOT VERIFIED**（須新對話 `/agents`、`/doctor`）。
2. **最小任務路由規則**＝`PROJECT_RULES.md` 第 34 節（只追加）。
3. **DEC-178／BACKLOG／PROJECT_STATE／HANDOFF 同步**＝本 PR。
**品質補強三批尚未開始**：Quality Batch 1（①現有覆蓋與缺口稽核、②DoR／DoD、③五頁資料／功能／驗收矩陣）→ Batch 2（④E2E／Golden／Mutation、⑤最小 PR Impact Check、⑥Production 健康度五軸）→ Batch 3（⑦Agent 路由整合、⑧Token 與返工基準、⑨零記憶接手測試）；順序、前置與限制見 DEC-178 與 BACKLOG `DEC178-QUALITY-BATCH-1`～`3`。

### 待客戶裁示

🗂 資料新鮮度總覽 **Q1～Q7** 仍待客戶回覆（見裁示單與前段「待客戶裁示」A～C，**不在此重複細節**）；回覆前不寫 UI code。`DEC178-AGENT-BASH-READONLY-ENFORCEMENT`（是否在 settings 層機械強制 Bash 唯讀）屬客戶另行裁示事項，**非阻塞**；沉默＝維持現狀。

### 仍 HOLD（客戶 2026-11-13 訊息第五節＋既有）

#1124～#1126（不合併／關閉／rebase）、#1164、#1119（不處置）；`DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`、`I1144-WIRING-GATE`、OneBrain／New UI2 資料接線 Gate；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察），11 月 19 日檢查點保留；不修改投資公式、Risk Cap、System Action；不新增未授權 API／來源／cron／Secrets；不擅改 UI 布局、`SHOWN_FOLDS`、UI 契約與測試 allowlist；不把 missing 填 0；Old UI、正式 UI 切換、資料庫重建、Actions 清理；不清理 `.claude/worktrees/`；不降低 CI／QA／Merge Gate；第二批候選 Agent（Investment Logic、OneBrain、GitHub Auditor）未授權、不建立。

### 風險

(1) 本 PR 單組撰寫，未經非作者獨立 QA；(2) Agent frontmatter 格式：2026-11-13 QA-A 已以官方 sub-agents 文件核對（frontmatter 欄位、tools／disallowedTools 語法、MCP 命名、未知欄位被靜默忽略；單組；回傳被截斷尾段 NOT VERIFIED），實際載入仍 NOT VERIFIED；無法辨識的欄位會被靜默忽略，故以守衛測試擋拼錯；(3) Bash 唯讀僅為指示性約束；(4) 三檔實際載入與路由效果 NOT VERIFIED；(5) MCP 工具名在其他環境是否存在，官方未明載；(6) D6 測試約 0.54～0.63% 非決定性紅燈機率；(7) 未合併 PR head 為時點快照，cron 會推進；(8) Agent 預設不全數**派工**；三個 `description` 常駐父層 context，三檔合計很短，但實際 Token 成本未量測（NOT VERIFIED，屬 Quality Batch 3 ⑧）。

### 交接風險檢查（`PROJECT_RULES.md` 第 33 節）

本對話已累積多批（#1175、#1176、#1177、本批 Agents）、長篇 QA／CI 往返與重大決策變動（DEC-177、DEC-178）→ 依第 33 節「累積約三批或出現長篇 QA／CI、重大決策變動時優先安排安全交接」，**建議在本 PR 合併後安全交接**：先確認本 PR 內容已進 main 並驗證 main push CI、本段已在 GitHub，**然後**才結束舊對話，再依 GitHub 最後狀態使用下方提示語開新對話。此為 AI 建議，不是硬性規則；不承諾能讀取剩餘上下文 Token。

### Low 級備忘（指標；不重述）

PROJECT_STATE §70.15 與 🗂 裁示單已更正的 Q4 前提（五態符號 ✅◷◇⛔ 放進狀態欄位會被 `FieldVM`／`ALLOWED_STATUS_PREFIXES` 拒絕，Q4 總管推薦因而由 A 改為 B）：見上一接手點段「#1176 已知 Low 級瑕疵更正註記」第 5 點與裁示單 Q4、§5；本批未再改動。

### 下一個唯一安全動作

**本 PR 合併後**，新對話零記憶啟動，先驗證三個 Agent 是否被載入（`/agents`，必要時 `/doctor`），再開工 Quality Batch 1（①②③）。載入失敗或與定義不符：停手回報，不自行改權限或 settings。客戶回覆 🗂 Q1～Q7 前不寫 UI code。無新指派時：停手，只做被動觀察。

### 先讀 SSOT 順序

`CLAUDE.md`（§-2、§-1、§-1.5、§1）→ `PROCESS.md` → `PROJECT_RULES.md`（§15、§20、§32、§33、**§34**）→ `docs/DECISIONS.md`（**DEC-178** 與客戶原文 fence；其上 DEC-177 及其後續註記、DEC-176、DEC-174）→ `docs/BACKLOG.md` 檔尾 `DEC178-*` → `.claude/agents/`（三檔）→ `docs/PROJECT_STATE.md` §70.13～§70.16 → 本段；🗂 裁示單與線框見上一接手點段；歷史接手點見 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`。

### 新對話接手提示語（可直接貼入新對話；改指本段）

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA、Open／Draft PR（head／base／CI／review；含本批 Agents PR 是否已合併）；2. 讀 docs/DECISIONS.md 最新 DEC（目前 DEC-178，含客戶 2026-11-13 原文 fence；其上 DEC-177 及其後續註記）；3. 讀 docs/HANDOFF.md 檔尾最新接手點段（標題「2026-11-13｜Agents 批次後最新接手點」，含十五欄 Resume Checkpoint；其上各接手點段及其內舊提示語已過期，不要照舊提示語行事）；4. 讀 docs/BACKLOG.md 檔尾 DEC178-* 七列；5. 再讀 CLAUDE.md（§-2、§-1、§-1.5）、PROCESS.md、PROJECT_RULES.md（§20、§32、§33、§34）。
狀態：客戶已核准兩項工作（DEC-178）：(1) 三個按需專業 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節；三者皆無 Write／Edit／NotebookEdit／Agent 工具，QA 另有 GitHub 讀取類 MCP 工具；Bash 唯讀僅為指示性約束；「按需」不改 CLAUDE.md §-2 每次任務都派工與多組獨立稽核）；(2) 六項品質補強，分三批、每批最多三項、依序進行：Batch 1＝①現有覆蓋與缺口稽核（REUSE／GAP／BLOCKED／NOT VERIFIED）、②Definition of Ready／Done 最小補強、③New UI2 五頁資料／功能／驗收矩陣；Batch 2＝④E2E／Golden／Mutation Tests（只補真正缺口，不放寬 PIT／Risk Cap／資料完整性）、⑤最小 PR Impact Check、⑥Production 健康度五軸（CI／資料更新／資料有效／正式 UI 接線／投資決策與通知可用；缺證據標 NOT VERIFIED）；Batch 3＝⑦Agent 路由整合、⑧Token 與返工基準（真實量測／估算／NOT VERIFIED 分開，禁止 bytes 冒充 Token；是 REORG3C-Q5-GATE 的前置證據、不構成 Q5 重議）、⑨零記憶接手測試。每批：GitHub-first、非作者多組獨立 QA、同最新 head 五項原生 CI、review threads 與 Merge Gate 核實、合格才 merge、GitHub 留證後才進下一批。
唯一 NEXT：確認 Agents PR 已合併後，先以 /agents（必要時 /doctor）驗證三個 Agent 是否被載入並把結果寫回 BACKLOG DEC178-AGENT-LOAD-VERIFY；載入失敗就停手回報，不自行改權限或 settings；若無法使用互動式 /agents（無頭環境），改以 .claude/agents/ 檔案＋守衛測試為證並標 NOT VERIFIED 載入。然後開工 Quality Batch 1。不要重做已完成工作（#1175～#1177、Agents 批次）。
HOLD／禁止（全部未解除）：#1124～#1126 資料 PR（不合併／關閉／rebase）、#1164、#1119；DG-SCOPE／DG-COV／DG-PIT／DG-LIC、I1144-WIRING-GATE；OneBrain／New UI2 資料接線 Gate；🗂 資料新鮮度總覽 Q1～Q7 仍待客戶回覆（回覆前不寫 UI code，不改 SHOWN_FOLDS／WIRED_PATHS／詞彙守衛／viewport 證據／P3 基準）；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察），11 月 19 日為保留檢查點；不修改投資公式／Risk Cap／System Action；不新增未授權 API／來源／cron／Secrets；不把 missing 填 0（unavailable ≠ neutral、not evaluated ≠ safe、FAKE Preview ≠ 正式接線）；Old UI、正式 UI 切換、資料庫重建、Actions 清理；不清理 .claude/worktrees/；不降低 CI／QA／Merge Gate；第二批候選 Agent（Investment Logic、OneBrain、GitHub Auditor）不建立。
需客戶裁示時：提出 A／B／C 三方案比較（正確性、風險、速度、Token）、推薦方案、最小變更範圍後停手。靜默自主巡航：只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報；累積約三批或長篇 QA／CI 時依 PROJECT_RULES 第 33 節主動安排安全交接（先存 GitHub、驗證、再換對話）。FACT／INFERENCE／NOT VERIFIED 分開寫；CI 綠不等於 Cloud／資料來源已驗證。
時點快照警語：本段與提示語內的 SHA／PR head 皆為 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 PR head（#1164 6fddc582、#1124 3cd3f525、#1125 cf4739c5、#1126 1654ae60）cron 會推進，全部不碰。
Model／Mode／Effort：Sonnet 5.5（不可用則選目前高可靠程式模型）／Mode：靜默自主巡航／Effort：High（客戶訊息指定，經轉錄；現行值只以 HANDOFF 檔尾最新 Resume Checkpoint 為準）。
沒有新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```

- **仍 NOT VERIFIED**：DEC-178 fence 與客戶原訊息逐字一致性；三個 Agent 的實際載入與路由效果；Bash 唯讀 settings 層是否強制；#1177 的非作者 QA／CI 細節與 #1177 合併後 main push CI；Agent frontmatter 格式官方文件（單組轉述）。本段單組撰寫，未經第二組驗證。


### ~~📌 狀態更新（2026-11-13，#1178 合併後；更新上一段 15 欄中已過期的欄位，其餘欄位仍有效）~~〔已被檔尾「📌 Quality Batch 1 完成後最新接手點」段取代為現況；本段正文一字未動，其「本段是檔尾唯一現況段」「Quality Batch 1～3 尚未開始」等描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「Agents 批次後最新接手點」段除**標題行就地加刪除線**（「現行有效接手點」→ 已被本段取代為現況）外，內文**一字未動**；其中「current PR ＝ #1178（Draft）」「本 PR 未合併」「待非作者 QA」等描述，自本段起以本段為準（時點快照，一律以 GitHub 重查）。**本段是檔尾唯一現況段**；上一段 15 欄僅作欄位模板，逐欄現況見下表。**單組聲明**：本段為作者單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。

**〇、上一段 15 欄逐欄現況（本段開頭明列；欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| 狀態 | 欄位 | 說明 |
|---|---|---|
| **已過期（以本段為準）** | latest verified main SHA | 上段 `63da9515` → 本段 `c56afd45`（見一） |
| 已過期 | current working branch | 上段為 #1178 的 head 分支；#1178 已合併，本同步 PR 使用同名新推送分支（以 GitHub 為準） |
| 已過期 | current PR | 上段 #1178（Draft）→ 已合併；本批無開啟中的功能 PR（見一） |
| 已過期 | completed in this batch／exact current stopping point | 上段「待非作者 QA／同 head CI」已完成並合併（轉述自 PR 描述，細節 NOT VERIFIED）；已完成表補 #1178（見一） |
| 已過期 | next single action 的**前置條件** | 上段「本 PR 合併後…」：條件已成立；動作本身實質不變，另補前置查核（見五） |
| 已過期 | tests／CI 已完成／尚未完成、uncommitted work、last checkpoint timestamp | 皆為 #1178 合併前時點快照；現況見一與 BACKLOG `DEC178-PUSH-CI-C56AFD45` |
| **仍有效** | unresolved true Stop Gates | 全部未解除（含 🗂 Q1～Q7 仍待客戶回覆） |
| 仍有效 | relevant evidence location | `.claude/agents/`、守衛測試、第 34 節、DEC-178 等位置不變 |
| 仍有效 | recommended Model／Effort（含 Mode） | Sonnet 5.5／High／靜默自主巡航（現行值仍只以檔尾最新 Resume Checkpoint 為準） |
| 仍有效 | current task／batch 中的 Quality Batch 1～3 | 尚未開始；順序、前置與限制見 DEC-178 與 BACKLOG |
| 仍有效（其餘各節） | 客戶授權（DEC-178）、仍 HOLD、Gate、禁止事項、風險；上段提示語中的**規則部分**（HOLD／禁止、靜默回報、FACT／INFERENCE／NOT VERIFIED、Token 基準、時點快照警語） | 內容仍有效；提示語中「確認 Agents PR 已合併」「唯一 NEXT 前置」等**時點部分**已過期，改用下方第七節提示語 |

**一、已核對事實（FACT；作者 2026-11-13 02:13Z 起以 `git`／`gh api` REST 實查，會漂移）**

| 項目 | 內容 |
|---|---|
| latest verified main SHA | `c56afd454dec77985df053d8a9909193d86364fb`（#1178 squash 合併點；`git fetch origin main` 實查）。取代上段 `63da9515`；cron 與其他 PR 會推進 main，**一律重查** |
| #1178 | `merged ＝ true`，`merged_at ＝ 2026-11-13T02:12:15Z`，`merge_commit_sha` ＝ 上列 SHA；PR head 為 `1eba9383…`（`gh api repos/…/pulls/1178` 實查）。PR 描述所載（**轉述、本組未重讀 check runs 與 QA 紀錄，NOT VERIFIED**）：同 head 五項原生 CI success；review threads 0（`…/pulls/1178/ccr/review_threads` 回 `[]`，FACT）；非作者獨立 QA 兩組首輪 PASS with fixes → 兩組 Delta QA PASS，QA 摘要見 PR #1178 描述 |
| 已合併序列 | #1175 `880bc17c`、#1176 `093b323d`、#1177 `63da9515`、#1178 `c56afd45`（`git log origin/main` 實查） |
| current PR | **本批無開啟中的功能 PR**；本同步 PR 另計，號碼以 GitHub 為準 |
| Open PR（`gh api …/pulls?state=open`） | **#1164**（Draft，`6fddc582`）；**#1124**（`3cd3f525`）、**#1125**（`cf4739c5`）、**#1126**（`1654ae60`）。head 為時點快照，cron 會推進，全部 HOLD、不碰 |
| #1178 合併後 main push CI | `PR Check（pytest fast + AppTest slow）` run **43350471209**（event ＝ push，head ＝ `c56afd45`）：撰寫時 **`in_progress`**（`gh api …/actions/runs/43350471209`），**尚無結論；NOT VERIFIED，接手者重查**。同 commit 其他 workflow 是否另有 run，本組僅以 `gh run list --commit` 查得上述一筆 |

**二、Agent 載入的初步證據（FACT，單次觀察，由總管自 harness 訊息取得並轉述給本組；本組未獨立重現）**

2026-11-13 在 #1178 head `1eba9383` 檢出後，總管本 session 的 Agent 工具可用類型清單新增 `stock-data-integrity`、`stock-independent-qa`、`stock-ui-ux` 三項，附帶的 description 與 tools 清單與 `.claude/agents/*.md` 檔案內容一致（`stock-independent-qa` 含 10 個 `mcp__github__` 讀取類工具；三者皆 Read、Grep、Glob、Bash）。

- **FACT（單次觀察）**：harness 從工作樹讀到並登錄了三個 Agent 定義。
- **INFERENCE**：frontmatter 格式至少被 harness 解析成功（否則不會列出）。
- **尚未證明（NOT VERIFIED）**：`/agents`／`/doctor` 是否無警告；自動路由（Claude 依 description 自動委派）是否正確；Write／Edit 是否實際不可用（未實測呼叫）；新對話零記憶下是否仍載入；description 常駐 Token 成本。這些留給 Quality Batch 3 的 ⑦（Agent 路由整合）與 ⑨（零記憶接手測試）。
- 單次觀察不等於載入驗證完成；不得據此宣稱 `DEC178-AGENT-LOAD-VERIFY` 已結案。

**三、低嚴重度備忘（兩組 Delta QA 提出、**未再推 commit**；登記於 BACKLOG `DEC178-AGENT-LOW-NOTES`，P3、不阻塞）**

- **E1**：`PROJECT_RULES.md` 第 34 節路由表第 1 列以 #1124～#1126（HOLD）為例，只寫「HOLD 中，僅限資料面查證」；「不是處置授權」**只出現在** `.claude/agents/stock-data-integrity.md` Trigger 段（`git grep -n "不是處置授權" -- PROJECT_RULES.md .claude/agents` 實查，FACT）。可在第 34 節路由表補「不得因此合併、關閉或 rebase」，或兩處皆改泛稱。
- **E2**：路由表第 2 列（UI 設計）與第 4 列（UI 版面變更→Stop Gate）邊界可再加註「UI Agent 可做唯讀審查，決定權在客戶」。
- **E3**：守衛測試 `tests/test_agent_definitions_guard.py` 的 `_content_checks` 只檢查章節標題與少數固定字串，Forbidden 段內容被刪（例如移除 gh／curl 寫入禁令）不會紅；flow list 解析為最小子集（不支援跨行或含逗號引號字串，會被拒＝偏嚴）。

**四、`DEC178-AGENT-LOAD-VERIFY` 狀態更新**：改為「**部分**：harness 已列出三 Agent（FACT，單次觀察）；`/agents`／`/doctor`／自動路由仍 NOT VERIFIED」。BACKLOG 原列未改，以追加註記更新。

**五、唯一 NEXT 實質不變，補充前置查核**：新對話零記憶啟動 → 重新驗證 GitHub（含 main 最新 SHA 與 run `43350471209` 結論；**查核 run 結論是作者／總管自加的謹慎措施，非客戶指示**）→ 驗證三 Agent 在新對話被載入並能自動選擇（Quality Batch 3 工作項 ⑦⑨ 的前置觀察；`/agents`／`/doctor` 無法使用時以檔案＋守衛測試為證並標 NOT VERIFIED）→ Quality Batch 1（①②③）。🗂 資料新鮮度總覽 **Q1～Q7** 仍待客戶裁示（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）；回覆前不寫 UI code。載入失敗或與定義不符：停手回報，不自行改權限或 settings。無新指派時：停手，只做被動觀察。

**五之一、待客戶裁示（對照上方各接手點段「待客戶裁示」與 BACKLOG 逐項如實列；非窮舉宣稱〔單組核對〕；附推薦者為 AI 推薦＝RECOMMENDATION，非客戶裁示；沒答的項目視為維持 HOLD／現狀）**

1. 🗂 資料新鮮度總覽 **Q1～Q7**（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`；裁示單 `docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`；可一行回覆「全部照總管推薦」，範本見裁示單 §0.1；回覆前不寫 UI code）。
2. **VG1／VG2**（`DEC174-VG1-FAKE-REAL-LOOK`、`DEC174-VG2-FAKE-ACCOUNT-CONFLICT`；追蹤項 `DEC176-VG1-VG2-PENDING-TRACK`；Visual Gate 候選，先文字線框＋推薦理由，客戶拍板前不寫 UI code）。
3. **DPE-3／DPE-6**（若日後考慮放行 #1124～#1126；`DEC176-DATA-PR-EVIDENCE-DECISIONS`；處置本身仍須另行裁示）。
4. 接線前決策單 `DG-SCOPE`／`DG-COV`／`DG-PIT`／`DG-LIC`／`I1144-WIRING-GATE`（`DEC176-GATE-SHEET-CUSTOMER`）。
5. `DEC174-B1-INDEP-QA` 判定與 #1165 兩份文件勘誤附註回寫、複驗 E-10／E-13 的處置。
6. `I1144-DATA-STORAGE-DECISION`／`I1144-LIC-THREE-QUESTIONS`（DEC-171）；Q5（DEC-173，`REORG3C-Q5-GATE`）是否及何時重議。
7. `DEC178-AGENT-BASH-READONLY-ENFORCEMENT`（是否在 settings 層機械強制 Bash 唯讀；客戶另行裁示事項，**非阻塞**，沉默＝維持現狀）。
- **已有客戶定論、不列為待裁示**：DPE-7 **維持 A（觀察）**，11 月 19 日為保留檢查點（`DEC176-DPE7-1119-CHECKPOINT`；僅在客戶想讓 11-21 財報進 main 時才需另答）；D6 偵測器程式修復＝另批提案（客戶未授權修測試前不動）。

**五之二、風險（精簡）**：(1) D6 偵測器測試（`tests/test_d6_diagnostic_no_secret_display.py`）有非決定性紅燈，約 0.54～0.63%／每個跑到該檔的 pytest 行程（調查組估算）；rerun 通過不等於已修；(2) 三 Agent 的 Bash「唯讀」僅為指示性約束，非機械強制；(3) Agent 載入證據只有單次觀察（總管自 harness 訊息取得，本組未重現）；(4) 三個 description 常駐父層 context 的 Token 成本未量測（NOT VERIFIED，屬 Quality Batch 3 ⑧）；(5) 未合併 HOLD PR 的 head 為時點快照，cron 會推進；(6) main push CI 尚無結論（見一）。

**六、交接風險檢查結論（`PROJECT_RULES.md` 第 33 節）重申**：本對話已累積四批（#1175～#1178）與多輪長篇 QA／CI，**建議在本同步 PR 合併後結束舊對話**：先確認本同步 PR 已進 main、main push CI 有結論、本段已在 GitHub，**然後**才換對話。此為 AI 建議，不是硬性規則；不承諾能讀取剩餘上下文 Token。

**七、更新後的新對話接手提示語（可直接貼入新對話；取代上段提示語；改指本段與上段 15 欄）**

```
你接手 my-stock-dashboard（GitHub: linchen-20200325/my-stock-dashboard）。先做 GitHub-first 重核，不要信聊天摘要：
1. 取回 main 最新 SHA（時點快照：#1178 squash 為 c56afd45，之後必已推進）、Open／Draft PR（head／base／CI／review；含本「#1178 合併後狀態同步」docs PR 是否已合併）、main push CI 結論（run 43350471209 撰寫時 in_progress，需重查；查核是作者自加的謹慎措施，非客戶指示）。
2. 依下列單一有序清單閱讀：(1) CLAUDE.md（§-2、§-1、§-1.5）→ (2) PROCESS.md → (3) PROJECT_RULES.md（§15、§20、§32、§33、§34）→ (4) docs/DECISIONS.md（DEC-178，含客戶 2026-11-13 原文 fence；其上 DEC-177 及後續註記）→ (5) docs/BACKLOG.md 檔尾 DEC178-* 各列（含 DEC178-AGENT-LOW-NOTES、DEC178-PUSH-CI-C56AFD45 與 DEC178-AGENT-LOAD-VERIFY 的追加註記）→ (6) docs/HANDOFF.md 檔尾最末「📌 狀態更新（2026-11-13，#1178 合併後）」小段（現況以它為準），並以其上「2026-11-13｜Agents 批次後最新接手點」段的十五欄為欄位模板（逐欄現況見新段「〇」表；較早各接手點段及其內舊提示語已過期，不要照舊提示語行事）→ (7) docs/vnext 的 🗂 資料新鮮度總覽裁示單（NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md）。
狀態：客戶 DEC-178 正式裁示位於 docs/DECISIONS.md（含客戶原文 fence，逐字一致性 NOT VERIFIED）。核心：(1) 三個按需專業 Agent 已入庫（#1178 已合併）；(2) 六項品質補強分三批依序進行，每批最多三項、寫入序列化、非作者多組獨立 QA、同最新 head 五項原生 CI、review threads 與 Merge Gate 核實、合格才 merge、GitHub 留證後才進下一批：Quality Batch 1＝①現有覆蓋與缺口稽核（REUSE／GAP／BLOCKED／NOT VERIFIED）②Definition of Ready／Done 最小補強③New UI2 五頁資料／功能／驗收矩陣；Batch 2＝④E2E／Golden／Mutation Tests（只補真正缺口，不放寬 PIT／Risk Cap／資料完整性）⑤最小 PR Impact Check⑥Production 健康度五軸（缺證據標 NOT VERIFIED）；Batch 3＝⑦Agent 路由整合⑧Token 與返工基準⑨零記憶接手測試。
三個 Agent 位置與用法：.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節；按需使用，只用於挑選專家，不免除 CLAUDE.md §-2 每次任務都派工與多組獨立稽核；三者皆無 Write／Edit／NotebookEdit／Agent 工具，QA 另有 GitHub 讀取類 MCP 工具；Bash 唯讀僅為指示性約束（非機械強制）。載入證據目前僅「單次觀察：harness 列出三 Agent」，/agents、/doctor、自動路由仍 NOT VERIFIED。
唯一 NEXT（實質不變，補充前置查核）：新對話零記憶啟動 → 重新驗證 GitHub → 驗證三 Agent 在新對話被載入並能自動選擇（工作項 ⑦⑨ 的前置觀察；無法使用互動式 /agents 時以 .claude/agents/ 檔案＋守衛測試為證並標 NOT VERIFIED）→ 再開工 Quality Batch 1（①②③）。載入失敗就停手回報，不自行改權限或 settings。不要重做已完成工作（#1175～#1178 與本狀態同步）。
靜默回報規則：靜默自主巡航，只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報；累積約三批或長篇 QA／CI 時依 PROJECT_RULES 第 33 節主動安排安全交接（先存 GitHub、驗證、再換對話）。需客戶裁示時：提出 A／B／C 三方案比較（正確性、風險、速度、Token）、推薦方案、最小變更範圍後停手。FACT／INFERENCE／NOT VERIFIED 分開寫；CI 綠不等於 Cloud／資料來源已驗證。
HOLD／禁止（全部未解除）：#1124～#1126 資料 PR（不合併／關閉／rebase）、#1164、#1119；DG-SCOPE／DG-COV／DG-PIT／DG-LIC、I1144-WIRING-GATE；OneBrain／New UI2 資料接線 Gate；🗂 資料新鮮度總覽 Q1～Q7 仍待客戶回覆（回覆前不寫 UI code，不改 SHOWN_FOLDS／WIRED_PATHS／詞彙守衛／viewport 證據／P3 基準）；D6 偵測器程式修復（另批提案）；DPE-7 維持 A（觀察），11 月 19 日為保留檢查點；不修改投資公式／Risk Cap／System Action；不新增未授權 API／來源／cron／Secrets；不把 missing 填 0（unavailable ≠ neutral、not evaluated ≠ safe、FAKE Preview ≠ 正式接線）；Old UI、正式 UI 切換、資料庫重建、Actions 清理；不清理 .claude/worktrees/；不動 .claude/settings*；不突破 SHOWN_FOLDS、UI 契約與測試 allowlist；不降低 CI／QA／Merge Gate；第二批候選 Agent（Investment Logic、OneBrain、GitHub Auditor）不建立。
Token 基準（Batch 3 ⑧）：必須區分真實量測、估算與 NOT VERIFIED，禁止用 bytes 冒充 Token；單次樣本不得冒充基準，亦不構成 REORG3C-Q5-GATE／DEC-173 Q5 重議。
時點快照警語：本提示語內所有 SHA／PR head／run id 皆為 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 PR head（#1164 6fddc582、#1124 3cd3f525、#1125 cf4739c5、#1126 1654ae60）cron 會推進，全部不碰。
Model／Mode／Effort：Sonnet 5.5（不可用則選目前高可靠程式模型）／Mode：靜默自主巡航／Effort：High（客戶訊息指定，經轉錄；現行值只以 HANDOFF 檔尾最新 Resume Checkpoint 為準）。
待客戶裁示（逐項如實列，AI 推薦不是客戶裁示）：🗂 Q1～Q7（DEC177-FRESHNESS-IMPL-DECISION-SHEET 與裁示單）；VG1／VG2（DEC174-VG1-FAKE-REAL-LOOK、DEC174-VG2-FAKE-ACCOUNT-CONFLICT、DEC176-VG1-VG2-PENDING-TRACK）；DPE-3／DPE-6（DEC176-DATA-PR-EVIDENCE-DECISIONS）；接線前決策單 DG-SCOPE／DG-COV／DG-PIT／DG-LIC／I1144-WIRING-GATE（DEC176-GATE-SHEET-CUSTOMER）；DEC174-B1-INDEP-QA 判定與 #1165 勘誤附註回寫、E-10／E-13 複驗處置；I1144-DATA-STORAGE-DECISION／I1144-LIC-THREE-QUESTIONS（DEC-171）；Q5（REORG3C-Q5-GATE）是否及何時重議；DEC178-AGENT-BASH-READONLY-ENFORCEMENT（非阻塞，沉默＝維持現狀）。已有定論、不列待裁示：DPE-7 維持 A（11-19 檢查點僅在客戶想讓 11-21 財報進 main 時才需另答）；D6 偵測器程式修復＝另批提案。
沒有新指派時：停手，只做被動觀察，並回報目前狀態與待客戶裁示清單。
```

- **仍 NOT VERIFIED**：run `43350471209` 的結論；#1178 同 head 五項原生 CI 與兩組 Delta QA 的細節（轉述自 PR 描述，本組未重讀）；三 Agent 的 `/agents`／`/doctor`／自動路由／唯讀實測；新對話零記憶載入；DEC-178 fence 與客戶原訊息逐字一致性。本段單組撰寫，未經第二組驗證。


### 📌 存檔完整性補註（交接最後驗收，2026-11-13；補充「#1178 合併後狀態更新」現況段，不是新的現況段，不自稱現行）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方各段**一字未動**。本補註依「交接最後驗收」獨立 QA（回報 PASS with fixes）所指缺漏追加；**作者單組撰寫，未經非作者獨立 QA；不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為作者 2026-11-13 約 02:49Z 以 `git`／`gh api` REST 實查，會漂移，一律重查。

1. **一律以「#1178 合併後狀態更新」現況段＋本補註為準**：上方「Agents 批次後最新接手點」段正文仍含「current PR ＝ #1178（Draft）」「待非作者 QA」等已過期描述，不改；補點名：現況段〇表未列 **PROJECT_STATE §70.16**（內含「本 PR 合併後才算進 main」等 #1178 合併前措辭）同為已過期，現況以 PROJECT_STATE 檔尾 §70.17 與本補註為準。
2. **Agents 批次已完成（FACT，`gh api …/pulls/{n}` 實查）**：#1177 `63da9515`、#1178 `c56afd45`（merged_at 2026-11-13T02:12:15Z）、#1179 `c00ed542`（merged_at 2026-11-13T02:36:05Z，main 現為此 SHA）。兩組非作者 QA＋Delta、同 head 五項原生 CI success 為 PR 描述轉述（本組未重讀，NOT VERIFIED）。
3. **CI 更新**：#1178 push CI run `43350471209` 已 `completed／success`（head `c56afd45`；上方現況段寫的 `in_progress`／待重查已過期）。#1179 push CI run `43353310836`（head `c00ed542`）：撰寫時（2026-11-13 約 02:50Z）`status ＝ in_progress`、`conclusion ＝ null`（`gh api …/actions/runs/43353310836`，FACT）；**尚無結論，NOT VERIFIED，接手者重查**；不得假稱全綠。
4. **「先驗證三個 Agent 被載入才開工 Quality Batch 1」是總管自加的謹慎前置，不在客戶原文**：客戶把載入驗證放在工作項 ⑦⑨（Batch 3）；DEC-178 fence 寫「#1177 合併完成且無其他真正阻塞時，直接進入以下已核准工作，不需要再次請示客戶」（`docs/DECISIONS.md` DEC-178 fence，FACT）。因此：新對話若發現 Agent **未載入**，處置是**停手並回報**，**不是**「需客戶授權才能開工」；**Quality Batch 1 的啟動不需客戶再次指派**（DEC-178 已授權），但仍受所有 Gate／HOLD、單批最多三項、寫入序列化、非作者獨立 QA 與 Merge Gate 約束。此措施與 BACKLOG `DEC178-AGENT-LOAD-VERIFY`「併入 ⑨」不完全同調，以本條說明為準。
5. **仍 NOT VERIFIED 補列（現況段清單缺漏）**：(a) Bash 唯讀在 settings 層是否機械強制（`DEC178-AGENT-BASH-READONLY-ENFORCEMENT`；本批未動 `.claude/settings*`）；(b) 官方 sub-agents 文件尾段被截斷（QA-A 讀了前 100000／116972 字元），格式核對為單組、尾段未讀；(c) viewport 證據重生可行性（本沙箱無 Python Playwright）；(d) 部署端位階是否恆 `unloaded`（FACT 僅限 UI2 獨立 session 沙箱）。
6. **`#1119` 性質**：`gh api repos/…/issues/1119`（REST）回 Issue（`pull_request` 欄位無），標題「[唯讀盤點] GitHub Actions 19 個 workflow 精簡與安全移除候選」，state ＝ open，建立 2026-11-10；**不是 PR**。提示語 HOLD 清單中的「#1124～#1126、#1164、#1119」是 PR 與 Issue 混列，#1119 為 Issue（BACKLOG `WORKFLOW-SLIM-AUDIT-1` 維持 HOLD）。
7. **新對話提示語的 HOLD／Gate 清單少列（現況段第七節提示語）**：除其所列外，尚有 `I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3（另案）、`G-F2`～`G-F6`、`REORG3C-Q5-GATE`（以上 ID 作者以 `git grep` 確認存在於 BACKLOG／DECISIONS）仍待裁示或 HOLD，**皆未因任何批次解除**。完整 HOLD／Gate 清單見 BACKLOG 檔尾「DEC-178 後續」段末「以上皆不暗示任何 Gate 已解除…」blockquote（B:2537 一帶，行號會漂移）。
8. **`DEC174-B1-INDEP-QA` 補字眼**：現況段五之一第 5 項該列屬「**需客戶指派（非裁示）**」——BACKLOG 該列：內部 QA（`CLAUDE.md` §-2 規則 4）、不需客戶裁示、無前置 Gate，但啟動仍須客戶指派（§-1 無指派不主動動工）；指派前維持不動工。
9. **本補註的 NOT VERIFIED**：#1179 的 QA／CI 細節（轉述）；第 3 項 run `43353310836` 的最終結論（見該項）；上述 REST 結果撰寫時點快照。作者單組撰寫，**未經第二組驗證**。


### ~~📌 Quality Batch 1 完成後最新接手點（2026-11-13，#1181 合併後；取代上方「📌 狀態更新（2026-11-13，#1178 合併後…）」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 Quality Batch 2 完成後最新接手點」段取代為現況；本段正文一字未動，其「唯一 NEXT＝Quality Batch 2」「#1182 未合併」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「狀態更新（#1178 合併後）」段除**標題行就地加刪除線**外，內文**一字未動**；「存檔完整性補註」段仍為其補充（不自稱現行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為作者 2026-11-13 約 05:00Z 以 `git`／`gh api` REST 實查（時點快照，會漂移，一律重查）。**精簡原則**：HOLD／Stop Gate 與待客戶裁示不在此重抄，指向既有段落。

**一、主要欄位**

| 欄位 | 內容 |
|---|---|
| latest verified main SHA | `8170876bc6c581e9bc3a2ac5390606935100ff59`（#1181 squash，2026-11-13T04:58:04Z）。取代上段 `c56afd45`／補註 `c00ed542`；cron 會推進，一律重查 |
| PR | **#1181**（Quality Batch 1 ①②③）`merged ＝ true`，PR head `ba1e12239bcbaf0a336c86f1bb9eb3f01d68c604`；本批無開啟中的功能 PR（本同步 PR 另計）。Open PR 仍為 #1164（Draft，`6fddc582`）、#1124（`3cd3f525`）、#1125（`cf4739c5`）、#1126（`1654ae60`），皆 HOLD、不碰（head 為時點快照） |
| CI | PR head `ba1e1223` 同 head 五項原生 check runs 皆 `completed／success`（Fast checks、Slow tests、ui2-browser 1.56.0／1.59.2、ui2-browser-gate；本組 `gh api` 實查）；review threads `[]`（本組實查）。**合併後 main push CI** run `43368890041`（head `8170876b`）：撰寫時 **`in_progress`、無結論；NOT VERIFIED，接手者重查**，不得假稱全綠（若非 success，先判斷是否 D6 已知非決定性紅燈，rerun 通過不等於已修） |
| QA | 非作者兩組（證據準確性、治理金融語意）首輪 PASS with fixes（0 High）→ 修正後 Delta PASS。**總管轉述，本組未重讀 QA 原文，NOT VERIFIED** |
| 六項狀態 | ① DONE；② DONE（DoR／Producer-Consumer **最小入口**；機械強制 GAP：無測試強制 PR 範本欄位）；③ DONE（索引矩陣；Production 完成 0 欄位；`fetched_at`／PIT／`currency`／Canonical｜Shadow 在 UI2 VM 契約層 NOT AVAILABLE）；④⑤⑥ 尚未開始（Batch 2）；⑦⑧⑨ 尚未開始（Batch 3） |
| 唯一 NEXT | **Quality Batch 2（④E2E／Golden／Mutation、⑤最小 PR Impact Check、⑥Production 健康度五軸）**，以 `docs/vnext/QUALITY_BATCH1_COVERAGE_GAP_AUDIT_2026-11-13.md` §3 缺口清單為前提（**RECOMMENDATION，非客戶裁示**）。啟動**不需**客戶再次指派（DEC-178 fence）；仍受 Gate／HOLD、單批最多三項、寫入序列化、非作者獨立 QA、Merge Gate 約束。**啟動前置（三項缺一不可）**：(a) **#1182（本同步 PR）已合併進 main**；(b) **合併後 main push CI 有結論且為 `success`**，並核實 **#1181 的 run `43368890041`（head `8170876b`）結論**（撰寫時 `in_progress`，NOT VERIFIED；無結論或非 success＝停手回報，不啟動）；(c) **新對話先查 #1182 狀態**——**未合併時，先走 QA→CI→Merge Gate，不開 Batch 2**。依據：DEC-178 客戶原文第六節第 8 點「同步 GitHub 留證後才進下一批」（`docs/DECISIONS.md` 約 9023 行，本組親驗；fence 逐字一致性 NOT VERIFIED）與 `PROJECT_RULES.md` 第 27 節；(b) 的 `success` 要求是作者自加謹慎措施，非客戶原文 |
| HOLD／Stop Gate | **全部未解除**；**以「存檔完整性補註」第 7 項＋BACKLOG 檔尾「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準**（第 7 項所載的 `I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3、`G-F2`～`G-F6`、`REORG3C-Q5-GATE` 本組 `grep` 確認存在於 BACKLOG／DECISIONS），另併讀 PROJECT_RULES 第 4 節，不在此重抄 |
| 待客戶裁示 | 見上方「狀態更新（#1178 合併後）」段「五之一」清單（Q1～Q7、VG1／VG2、DPE-3／DPE-6、接線前決策單、DEC174-B1-INDEP-QA、I1144 兩項與 Q5、Bash 唯讀 settings）；本批**新增**：Active Contract「四頁」vs 守衛舊標題僅記錄，放寬守衛須客戶裁示（BACKLOG `DEC178-QB1-ACTIVE-CONTRACT-FOUR-PAGES`）。附推薦者為 RECOMMENDATION；沒答＝維持 HOLD／現狀 |
| 過期事實 | 新增備忘 `DEC178-QB1-AUD-HEAD-STALE`：AUD（`NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md`）記載的 #1124 head `fc447def` 已落後，AUD 過期但原文不改；#1124～#1126 仍 HOLD。P3 備忘 `DEC178-QB1-FOLLOWUP-NOTES`（F1～F3，Delta QA 可選小建議，不阻塞）見 BACKLOG |
| 已完成不得重做 | #1175～#1181 皆已合併，不得重做：#1175 `880bc17c`、#1176 `093b323d`、#1177 `63da9515`、#1178 `c56afd45`、#1179 `c00ed542`、#1180 `5b180ea`、#1181 `8170876`（`git log origin/main` 本組實查，FACT）。Quality Batch 1 ①②③ 已完成；#1182 為本同步 PR，狀態以 GitHub 為準 |
| 資料與完成度指標 | missing 不填 0、unavailable ≠ neutral（`PROJECT_RULES.md` 第 13 節 D5／D6）；Preview（FAKE／REAL shadow）完成 ≠ Production 完成、CI 綠 ≠ Production 有效（`PROJECT_RULES.md` 第 7 節 2026-11-13 補註 (b)）；任何缺證據標 NOT VERIFIED，不以「看起來合理」補值 |

**二、Agent 載入觀察（更新；FACT＝單次 session 觀察，由總管轉述，本組未獨立重現）**：本批總管 session 的 Agent 工具清單**直接列出**三個專業 Agent（`stock-data-integrity`、`stock-ui-ux`、`stock-independent-qa`），且**已成功派工使用過**〔**FACT（總管轉述，本組未重現）**；實際派工次數、角度與成效本組無法核對〕（以各種角度執行 Quality Batch 1 的調查與非作者 QA）。這比上段「僅列出」多了「實際派工可用」一層。**仍 NOT VERIFIED**：`/agents`、`/doctor` 是否無警告；自動路由（依 description 自動委派）是否正確；Write／Edit 是否實際不可用（未實測呼叫）；新對話零記憶下是否仍載入；description 常駐 Token 成本。單次觀察不等於載入驗證完成，`DEC178-AGENT-LOAD-VERIFY` 仍併入 Batch 3 ⑦⑨，不得據此結案。

**三、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：本提示語取代「狀態更新（#1178 合併後）」第七節提示語及更早各段提示語；**後者已過期，不得照舊提示語行事**。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：#1181 squash 為 8170876b，之後必已推進）、Open／Draft PR（head／base／CI／review）、#1182（本記憶同步 docs PR）是否已合併、main push CI 結論（#1181 的 run 43368890041 撰寫時 in_progress；查核是作者自加的謹慎措施，非客戶指示）。
2. 當時依據：docs/DECISIONS.md DEC-178（含客戶原文 fence，逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC178-* 各列（含 DEC178-QB2-PREREQ-MET）→ docs/HANDOFF.md 檔尾「📌 Quality Batch 1 完成後最新接手點」段，與其上「📌 存檔完整性補註」段。
3. 唯一 NEXT＝Quality Batch 2（④E2E／Golden／Mutation Tests、⑤最小 PR Impact Check、⑥Production 健康度五軸），以 docs/vnext/QUALITY_BATCH1_COVERAGE_GAP_AUDIT_2026-11-13.md §3 缺口清單為前提（RECOMMENDATION，非客戶裁示）。啟動不需客戶再次指派（DEC-178 fence），但前置缺一不可：(a) #1182 已合併進 main；(b) 合併後 main push CI 有結論且 success（含核實 #1181 的 run 43368890041）；(c) 新對話先查 #1182——未合併時先走 QA→CI→Merge Gate，不開 Batch 2。依據：DEC-178 客戶原文「同步 GitHub 留證後才進下一批」與 PROJECT_RULES 第 27 節。每批最多三項、寫入序列化、非作者多組獨立 QA、同最新 head 五項原生 CI success、review threads 與 Merge Gate 核實後才 merge。
4. 已完成不得重做：#1175 880bc17c、#1176 093b323d、#1177 63da9515、#1178 c56afd45、#1179 c00ed542、#1180 5b180ea、#1181 8170876（Quality Batch 1 ①②③ 已完成）；#1182 為本同步 PR，以 GitHub 為準。
5. HOLD／待客戶裁示（全部未解除，不在此重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」。含 #1124～#1126、#1164、#1119（Issue）、DG-*／I1144-*、G-F2～G-F6、REORG3C-Q5-GATE、🗂 Q1～Q7、VG1／VG2、DPE-*、DEC178-AGENT-BASH-READONLY-ENFORCEMENT、D6 偵測器程式修復（另批提案）。沒答＝維持 HOLD／現狀。
6. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）：按需用於挑選專家，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核；三者無 Write／Edit／NotebookEdit／Agent 工具（QA 另有 GitHub 讀取類 MCP 工具）；Bash 唯讀僅為指示性約束，非機械強制；其輸出不是授權、不是 HOLD 項的處置決定，不能取代客戶裁示。載入證據僅單次觀察，/agents、/doctor、自動路由仍 NOT VERIFIED。
7. 原則：missing 不填 0（unavailable ≠ neutral、not evaluated ≠ safe；PROJECT_RULES 第 13 節 D5／D6）；FAKE Preview ≠ Production（PROJECT_RULES 第 7 節 2026-11-13 補註 (b)）；CI 綠 ≠ Production 有效；FACT／INFERENCE／NOT VERIFIED 分開寫，單組結論不寫成已驗證。
8. 靜默回報：靜默自主巡航，只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報；累積約三批或長篇 QA／CI 時依 PROJECT_RULES 第 33 節主動安排安全交接（先存 GitHub、驗證、再換對話）。需客戶裁示時：A／B／C 三方案（正確性、風險、速度、Token）、推薦方案、最小變更範圍後停手。
9. Model／Mode／Effort 建議：Sonnet 5.5（不可用則選目前高可靠程式模型）／靜默自主巡航／Effort High（建議值；現行值以 HANDOFF 檔尾最新 Resume Checkpoint 為準）。
10. 停手條件：#1182 未合併、或 push CI 無結論／非 success；Agent 載入失敗或與定義不符（不自行改權限或 settings）；需動 HOLD／Gate 項、投資公式／Risk Cap／System Action、未授權 API／來源／cron／Secrets、Old UI／正式 UI 切換、.claude/settings*、.claude/worktrees/；關鍵前置證據 NOT VERIFIED 而無法確認。沒有新指派時：只做被動觀察，回報目前狀態與待客戶裁示清單。
11. 時點警語：本提示語內所有 SHA／run id／PR head 皆 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。
```

**四、仍 NOT VERIFIED**：run `43368890041` 結論；#1181 兩組非作者 QA 與合併前 mergeable 狀態（轉述）；稽核／矩陣文件中的所有「測試 PASS」；Agent 的 `/agents`／`/doctor`／自動路由／唯讀實測；Bash 唯讀 settings 層是否強制；新對話零記憶載入。本段單組撰寫，未經第二組驗證。


### ~~📌 Quality Batch 2 完成後最新接手點（2026-11-13，#1183 合併後；取代上方「📌 Quality Batch 1 完成後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 Quality Batch 3 完成後最新接手點」段取代為現況；本段正文一字未動，其「唯一 NEXT＝Quality Batch 3」「Batch 3 尚未開始」「run 43381887332 in_progress」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「Quality Batch 1 完成後最新接手點」段除**標題行就地加刪除線**外，內文**一字未動**；「存檔完整性補註」段仍為補充（不自稱現行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為作者 2026-11-13 約 06:55Z 以 `git`／`gh api` REST 實查（時點快照，會漂移，一律重查）。**精簡原則**：不重抄歷史；HOLD／待客戶裁示指向既有段落。

**一、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `ee1973f3496b3a173c8c5a37d5fcb814bd33f00c`（#1183 squash，2026-11-13T06:53:55Z；PR head `e2cccc5bf0befe1c7ff6c99c42b9303ed9c82714`）。取代上段 `8170876b`／`25e1930d`；cron 會推進，一律重查 |
| 2 | current working branch | 本同步 PR #1184 的分支 `ccr-6ca9d77e-90ji2g`（以 GitHub 為準；撰寫時分支內容與 main 相同再追加本批三檔） |
| 3 | current PR | #1183 已合併；本批無開啟中的功能 PR，本同步 PR 另計（號碼以 GitHub 為準）。Open PR 仍為 #1164（Draft，`6fddc582`）、#1124（`3cd3f525`）、#1125（`cf4739c5`）、#1126（`1654ae60`），皆 HOLD、不碰（head 為時點快照） |
| 4 | current task／batch | DEC-178 Quality Batch 2（④⑤⑥）**已完成**；下一批＝Batch 3（⑦⑧⑨），尚未開始 |
| 5 | completed in this batch | ④⑤⑥ 全 DONE 並入 main（見二）；已合併序列 #1175～#1183（`880bc17c`、`093b323d`、`63da9515`、`c56afd45`、`c00ed542`、`5b180ea`、`8170876`、`25e1930d`、`ee1973f3`；`git log origin/main` 實查），**不得重做** |
| 6 | exact current stopping point | Batch 2 已合併；本同步 PR（BACKLOG＋PROJECT_STATE §70.19＋HANDOFF）待 QA→CI→Merge Gate；合併後 main push CI 無結論 |
| 7 | next single action | **唯一 NEXT＝Quality Batch 3**，啟動前置見下方第三節提示語第 3 點與 BACKLOG `DEC178-QB3-PREREQ`；前置未成立時只做被動觀察與回報 |
| 8 | tests／CI 已完成 | #1183 PR head `e2cccc5b` 同 head 五項原生 check runs 皆 success（run `43379220541`，`gh api` 2026-11-13 重取，FACT）；review threads `[]`（實查，FACT）；#1181 push CI run `43368890041`、#1182 push CI run `43372553225` 皆 success（本組實查，FACT） |
| 9 | tests／CI 尚未完成 | 合併後 main push CI：run `43381887332`（head `ee1973f3`）撰寫時 `in_progress`、無結論，**NOT VERIFIED，接手者重查**，不得假稱全綠（若非 success，先判斷是否 D6 已知非決定性紅燈，rerun 通過不等於已修）；本同步 PR 的 QA 與 CI 未做 |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節 |
| 11 | uncommitted／unpushed work | 本組不 commit；以 PR #1184 為準（見 GitHub） |
| 12 | relevant evidence location | `docs/vnext/PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`；`tests/test_push_weekly_report_main.py`、`tests/test_pick_chain_to_line_contract.py`；`PROJECT_RULES.md` 第 7 節 ⑤ 補註；`docs/vnext/QUALITY_BATCH1_COVERAGE_GAP_AUDIT_2026-11-13.md`；BACKLOG 檔尾「Quality Batch 2 完成同步」；PROJECT_STATE §70.19；DECISIONS DEC-178 |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（含靜默自主巡航 Mode）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-13 約 06:55Z（作者實查時點） |

**二、Batch 2 結果（FACT 除另註；`git show --stat ee1973f` ＝ 6 檔 +729／−1，無生產碼變更）**

| 項 | 狀態 | 要點與限制 |
|---|---|---|
| ④ E2E／Golden／Mutation | DONE（**離線契約，非 Production E2E**） | 新增 `test_push_weekly_report_main.py`（週報 `main()`）15 筆＋`test_pick_chain_to_line_contract.py`（選股→換股池→LINE 訊息接縫，合成資料）14 筆，共 29（`pytest --collect-only` 實查）；mutation 反向驗證為轉述，本組未重跑。不證明 LINE 實送／Secrets／排程實跑。Digest 段與 UI2 REAL 刻意不新增（Digest 0 production caller；UI2 已有 `WIRED_PATHS` 守衛；總管轉述） |
| ⑤ 最小 PR Impact Check | DONE（最小入口，**無機械強制**） | PR 範本新增「測試應重跑」「正式文件引用需同步」；`PROJECT_RULES.md` 第 7 節 ⑤ 補註對照表（CI 仍全跑，不縮減） |
| ⑥ Production 健康度五軸 | DONE（定義＋時點快照） | 軸1 CI OK（僅限 CI）；**軸2 資料是否更新＝main 層面 FAIL／邊界**（讀法 A 落後 4＝FAIL，讀法 B 落後 3＝邊界）：資料停在 2026-11-09，**共同事實＝cron 皆 success 但發布 PR #1124～#1126 未併入**；**DPE-3／DPE-6 待客戶裁示、DPE-7 已定維持 A（觀察），11-19 為保留檢查點；AI 不處置**；軸3 警示；軸4 未接線屬實、部署端 NOT VERIFIED；軸5 警示、送達／Secrets NOT VERIFIED。逐軸數字本組未重取 |
| QA／CI | 轉述 | 非作者三組（測試品質／文件證據與五軸判讀／Delta）首輪 PASS with fixes 已修；合併前 mergeable clean 為總管轉述，本組未重讀，NOT VERIFIED（同 head 五項 CI success 已實查，FACT） |

**三、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代上段及更早各段提示語；後者已過期，不得照舊提示語行事。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：#1183 squash 為 ee1973f3，之後必已推進）、Open／Draft PR（head／base／CI／review）、本記憶同步 docs PR 是否已合併、main push CI 結論（#1183 合併點的 run 43381887332 撰寫時 in_progress；查核是作者自加謹慎措施，非客戶指示）。
2. 當時依據：docs/PROJECT_STATE.md（§70.19）→ docs/DECISIONS.md DEC-178（客戶原文 fence，逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC178-* 各列（含 DEC178-QB3-PREREQ）→ docs/HANDOFF.md 檔尾「📌 Quality Batch 2 完成後最新接手點」段，與其上「📌 存檔完整性補註」段。
3. 唯一 NEXT＝Quality Batch 3（⑦Agent 路由整合、⑧Token 與返工基準、⑨零記憶接手測試）；授權沿用 DEC-178，不需客戶再次指派。前置：(a) 本同步 PR 已合併進 main；(b) 合併後 main push CI 有結論且 success（含 run 43381887332）；(c) 建議（RECOMMENDATION，非客戶裁示）在新對話開始——⑨ 需零記憶情境才有意義。⑧ 須區分 MEASURED／ESTIMATED／NOT VERIFIED，禁止 bytes 冒充 Token，單次樣本不得冒充基準，不構成 REORG3C-Q5-GATE 重議。每批最多三項、寫入序列化、非作者多組獨立 QA、同最新 head 五項原生 CI success、review threads 與 Merge Gate 核實後才 merge。
4. 已完成不得重做：#1175～#1183（880bc17c、093b323d、63da9515、c56afd45、c00ed542、5b180ea、8170876、25e1930d、ee1973f3）；Quality Batch 1（①②③）與 Batch 2（④⑤⑥）皆已完成；本同步 PR 以 GitHub 為準。
5. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」（該段標題雖有刪除線，其「五之一」待客戶裁示清單與 HOLD 指標仍有效）。含 #1124～#1126、#1164、#1119（Issue）、DG-*／I1144-*、G-F2～G-F6、REORG3C-Q5-GATE、Q1～Q7、VG1／VG2、DPE-*、DEC178-AGENT-BASH-READONLY-ENFORCEMENT、D6 偵測器程式修復。沒答＝維持 HOLD／現狀。
6. 已知事實：五軸快照軸2 為 FAIL／邊界（讀法 A 落後 4＝FAIL、讀法 B 落後 3＝邊界；共同事實＝資料停在 2026-11-09、發布 PR #1124～#1126 未併入）；DPE-3／DPE-6 待客戶裁示，DPE-7 已定維持 A（觀察），11-19 為保留檢查點；AI 不處置、不碰這三個 PR。
7. 原則：missing 不填 0（unavailable ≠ neutral；PROJECT_RULES 第 13 節 D5／D6）；Preview（FAKE／REAL shadow）≠ Production；CI 綠 ≠ Production 有效；離線契約測試 ≠ Production E2E；FACT／INFERENCE／NOT VERIFIED 分開寫，單組結論不寫成已驗證。mutation 一律在 scratchpad 副本做，不改正式檔。
8. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）：按需挑選專家，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核；無 Write／Edit／NotebookEdit／Agent 工具；Bash 唯讀僅指示性約束；輸出不是授權、不能取代客戶裁示。/agents、/doctor、自動路由仍 NOT VERIFIED。
9. 靜默回報：只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報；長篇 QA／CI 累積時依 PROJECT_RULES 第 33 節安排安全交接。需客戶裁示時：A／B／C 方案、推薦方案、最小變更範圍後停手。
10. Model／Effort 建議：Sonnet 5.5／High／靜默自主巡航。
11. 停手：同步 PR 未合併或 push CI 無結論／非 success；Agent 載入失敗（不自行改權限）；需動 HOLD／Gate 項、投資公式／Risk Cap、未授權 API／cron／Secrets、Old UI／正式 UI 切換、.claude/settings*；關鍵前置證據 NOT VERIFIED 而無法確認。無新指派時只做被動觀察並回報狀態。時點警語：所有 SHA／run id／PR head 皆時點快照，一律以最新 GitHub 為準。
```

**四、已知風險（精簡）**：(1) 軸2 資料停滯為已知事實，持續到客戶裁示；(2) ④⑤ 皆無機械強制／非 Production 證據，不可讀成 Production 有效；(3) 倖存 mutation、`push_daily/watchlist_signals.main()` 無離線測試、mutation 須用 scratchpad 副本（BACKLOG `DEC178-QB2-*` 三列，P3）；(4) Agent 載入／路由仍 NOT VERIFIED，留給 Batch 3 ⑦⑨。

**五、仍 NOT VERIFIED**：run `43381887332` 結論；#1183 三組非作者 QA、合併前 mergeable（轉述）；mutation 驗證結果（未重跑）；五軸快照逐軸數字（未重取）；Streamlit Cloud 部署、Secrets、LINE 實送、branch protection；DEC-178 fence 逐字一致性；Agent 的 `/agents`／`/doctor`／自動路由／唯讀實測。本段單組撰寫，未經第二組驗證。


### ~~📌 Quality Batch 3 完成後最新接手點（2026-11-13，#1185 合併後；取代上方「📌 Quality Batch 2 完成後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 資料優先裁示後最新接手點」段取代為現況；本段正文一字未動，其「無工程類 NEXT／#1186 若仍開啟」「run 43407464215 in_progress」「等客戶對 DPE-3／DPE-6 的裁示」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「Quality Batch 2 完成後最新接手點」段除**標題行就地加刪除線**外，內文**一字未動**；「存檔完整性補註」段仍為補充（不自稱現行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為總管提供之 GitHub 實查結果（2026-11-13，時點快照，會漂移，一律重查）；本組未另行重取者標 NOT VERIFIED。**精簡原則**：不重抄歷史與證據表格；Batch 3 細節以 `docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md` 為準；HOLD／待客戶裁示指向既有段落。
>
> **找到本段的方法**：本段為 `###` 層級，`grep '^## '` 找不到；請用 `grep -n '^###' docs/HANDOFF.md` 或搜尋『最新接手點』，現行段＝檔尾最後一個標題含『最新接手點』且**未被刪除線**者。HANDOFF 檔頭的「2026-11-09 快照」已過期，勿據以行事（BACKLOG `DEC178-QB3-HANDOFF-HYGIENE`）。

**一、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `37bfa5d72c67cff6e5d5581d6d22d63c92061f12`（#1185 squash，2026-11-13；PR head `1960423a9dbd51f979a127089ecfd7e0756e4380`；GitHub 實查 `merged ＝ true`，總管提供）。取代上段 `ee1973f3`；cron 會推進，一律重查 |
| 2 | current working branch | 本同步 PR #1186 的分支 `ccr-272ad6f9-6xbh1n`（**時點值，不可據以操作**：合併後分支可能被刪除或重用；一律以 GitHub 上 PR #1186 的 head 為準；撰寫時內容等同 main `37bfa5d7` 再追加本批三檔） |
| 3 | current PR | #1185 已合併；本批無開啟中的功能 PR，本同步 PR 為 #1186。Open PR 仍只有 #1164（Draft）、#1124、#1125、#1126（不含本同步 PR #1186），皆 HOLD、未動；#1119 為 Issue（head 為時點快照，一律重查） |
| 4 | current task／batch | DEC-178 Quality Batch 3（⑦⑧⑨）**merged-with-residuals（⑦ PARTIAL、⑧ 基準 NOT VERIFIED、⑨ PASS 附限制）**（已合併；殘留 NOT VERIFIED 已登記）；無下一批工程類任務 |
| 5 | completed in this batch | ⑦ PARTIAL、⑧ 部分 MEASURED／基準 NOT VERIFIED、⑨ PASS（附限制）（見二）；已合併序列 #1175～#1185（`880bc17c`、`093b323d`、`63da9515`、`c56afd45`、`c00ed542`、`5b180ea`、`8170876`、`25e1930d`、`ee1973f3`、`ae402ce8`、`37bfa5d7`），**不得重做** |
| 6 | exact current stopping point | Batch 3 已合併；本同步 PR #1186（BACKLOG＋PROJECT_STATE §70.20＋HANDOFF）待 QA→CI→Merge Gate；合併後 main push CI 無結論。#1186（本同步 PR）若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續，不是新工作，不屬提示語第 11 點的「停手」；是否合併依 `PROCESS.md` §4／`PROJECT_RULES.md` §31.2 的條件（同最新 head 原生 CI 綠含 ui2-browser-gate、無未解 thread、非作者 QA 無必修、前後查 main SHA）；#1186 已合併後，才適用「無工程類 NEXT／停手被動觀察」。 |
| 7 | next single action | **無工程類 NEXT**（BACKLOG `DEC178-NEXT-AFTER-QB3`，指標列，非待辦工作）：#1186（本同步 PR）若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續，不是新工作，不屬提示語第 11 點的「停手」；是否合併依 `PROCESS.md` §4／`PROJECT_RULES.md` §31.2 的條件（同最新 head 原生 CI 綠含 ui2-browser-gate、無未解 thread、非作者 QA 無必修、前後查 main SHA）；#1186 已合併後，才適用「無工程類 NEXT／停手被動觀察」。#1186 合併後：停手與被動觀察；等客戶對「🗂 資料新鮮度總覽」Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）與 DPE-3／DPE-6 的裁示；2026-11-19 DPE-7 檢查點（維持 A，**不是自動放行**）。`DEC178-QB3-*` P3 候選需客戶或總管另行指派，**不是授權** |
| 8 | tests／CI 已完成 | #1185 head `1960423a` 同 head 五項原生 CI success（run `43404903462`：ui2-browser 1.56.0／1.59.2、Fast checks、Slow tests、ui2-browser-gate；總管提供，本組未另重取）；review threads 0；上一個 main push CI run `43384735241`（head `ae402ce8`）success |
| 9 | tests／CI 尚未完成 | 合併後 main push CI：run `43407464215`（head `37bfa5d7`）撰寫時 `in_progress`、無結論，**NOT VERIFIED**，不得假稱全綠。重查 main push CI（run `43407464215` 及 #1186 合併後新 SHA 的 push run，兩個都要查）後只回報；若要寫回文件，須開 docs-only PR 並經非作者 QA；不另立 NEXT。（若非 success，先判斷是否 D6 已知非決定性紅燈，rerun 通過不等於已修）；本同步 PR 的 QA 與 CI 未做；Batch 3 最終文字更正（head `1960423a`）未另派 QA（BACKLOG `DEC178-QB3-LAST-EDIT-NO-QA`） |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節 |
| 11 | uncommitted／unpushed work | 無 uncommitted／unpushed work（以 PR #1186 的 head 為準） |
| 12 | relevant evidence location | `docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md`；`docs/vnext/PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`；`PROJECT_RULES.md` 第 34 節；BACKLOG 檔尾「Quality Batch 3 完成同步」；PROJECT_STATE §70.20；DECISIONS DEC-178 |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（含靜默自主巡航 Mode）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-13（#1185 合併後；精確時刻 NOT VERIFIED，以 GitHub 為準） |

**二、Batch 3 結果（摘要；細節與限制以證據文件為準）**

| 項 | 狀態 | 要點與限制 |
|---|---|---|
| ⑦ Agent 路由整合 | **PARTIAL** | harness 列出三 Agent，工具集與 frontmatter 一致；手動指定 PASS ×3；工具面權限 PASS（自報清單）／呼叫被拒 NOT VERIFIED；Bash 唯讀強制 NOT VERIFIED（repo 無 `.claude/settings*`）；**自動路由、`/agents`、`/doctor` NOT VERIFIED**；文字盲測整體 PARTIAL（V1 寬鬆 6/8、嚴格 5/8；V2 寬鬆 8/8 有天花板效應）。本批未改 Agent 檔或 §34 |
| ⑧ Token 與返工基準 | **部分 MEASURED／基準 NOT VERIFIED** | transcript 解析器取得 subagent 用量與首次 call context（`stock-*` 約 9.7～10.4 萬、`general-purpose` 約 15.5～16.0 萬；n 小、非受控）；description 常駐成本 ESTIMATED；返工 14 PR 表不可比，不宣稱改善；有／無 Agent 的 Token 基準 NOT VERIFIED（無歷史 transcript、無對照組）。**不構成 `REORG3C-Q5-GATE` 重議** |
| ⑨ 零記憶接手測試 | **PASS（附限制）** | ⑨-A（有提示語 12 項）、⑨-B（無提示語 Q1～Q9）皆 PASS；限制＝同 session 子 agent、題目有引導性、判定者為出題者、n=1；真正冷啟動 CLI／換模型／`/agents` NOT VERIFIED |
| 非作者 QA（轉述，QA 原文本組未重讀，NOT VERIFIED） | 流程如實登記 | 初稿 2 組（事實準確性 FAIL 輕度／治理越權 PASS with fixes）→ 修訂 → Delta 2 組（PASS／PASS）→ 第二輪修訂 → Delta 3（PASS with fixes，2 項 Low）→ **最終文字更正僅由總管核對 diff，未再另派 QA** |

**六項品質補強總狀態**：①～⑥ DONE；⑦ PARTIAL；⑧ 部分 MEASURED／基準 NOT VERIFIED；⑨ PASS（附限制）。視為 merged-with-residuals（⑦ PARTIAL、⑧ 基準 NOT VERIFIED、⑨ PASS 附限制）；殘留 NOT VERIFIED 已登記，**不得讀成六項全部完全驗證**。

**三、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代 Batch 2 段及更早各段提示語；後者已過期，不得照舊提示語行事。

> **RECOMMENDATION（建議，非客戶裁示）：本對話已累積多批長篇 QA／CI，依 `PROJECT_RULES.md` 第 33 節，建議更換新對話接手。**

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：#1185 squash 為 37bfa5d7，之後必已推進）、Open／Draft PR（head／base／CI／review）、本記憶同步 docs PR #1186 是否已合併、main push CI 結論（#1185 合併點的 run 43407464215 撰寫時 in_progress，NOT VERIFIED；查核是作者自加謹慎措施，非客戶指示）。重查 main push CI（run 43407464215 及 #1186 合併後新 SHA 的 push run，兩個都要查）後只回報；若要寫回文件，須開 docs-only PR 並經非作者 QA；不另立 NEXT。
2. 當時依據：docs/PROJECT_STATE.md（§70.20）→ docs/DECISIONS.md DEC-178（客戶原文 fence，逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC178-* 各列（含 DEC178-NEXT-AFTER-QB3）→ docs/HANDOFF.md 檔尾「📌 Quality Batch 3 完成後最新接手點」段，與其上「📌 存檔完整性補註」段。
3. 目前無工程類 NEXT（BACKLOG DEC178-NEXT-AFTER-QB3，指標列，非待辦工作）。#1186（本同步 PR）若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續，不是新工作，不屬提示語第 11 點的「停手」；是否合併依 PROCESS.md §4／PROJECT_RULES.md §31.2 的條件（同最新 head 原生 CI 綠含 ui2-browser-gate、無未解 thread、非作者 QA 無必修、前後查 main SHA）；#1186 已合併後，才適用「無工程類 NEXT／停手被動觀察」。grep「唯一 NEXT」時，舊列 DEC178-QB3-PREREQ 已被取代，以 DEC178-NEXT-AFTER-QB3 為準。#1186 合併後：停手與被動觀察，等待客戶對「🗂 資料新鮮度總覽」Q1～Q7（DEC177-FRESHNESS-IMPL-DECISION-SHEET）與 DPE-3／DPE-6 的裁示；2026-11-19 為 DPE-7 保留檢查點（維持 A 觀察，不是自動放行）。DEC178-QB3-* 為 P3 候選，需客戶或總管另行指派，不是授權；無新指派時只做被動觀察並回報狀態，不主動找事做（CLAUDE.md §-1）。
4. 六項品質補強已完成，不得重做：#1175～#1185（880bc17c、093b323d、63da9515、c56afd45、c00ed542、5b180ea、8170876、25e1930d、ee1973f3、ae402ce8、37bfa5d7）。①～⑥ DONE；Batch 3 為 merged-with-residuals（⑦ PARTIAL、⑧ 基準 NOT VERIFIED、⑨ PASS 附限制）（⑦ PARTIAL；⑧ 部分 MEASURED／基準 NOT VERIFIED；⑨ PASS 附限制）。細節見 docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md。本同步 PR 為 #1186，其狀態以 GitHub 為準。
5. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」（該段標題雖有刪除線，其「五之一」待客戶裁示清單與 HOLD 指標仍有效）。含 #1124～#1126、#1164、#1119（Issue）、DG-*／I1144-*、G-F2～G-F6、REORG3C-Q5-GATE、Q1～Q7、VG1／VG2、DPE-*、DEC178-AGENT-BASH-READONLY-ENFORCEMENT、D6 偵測器程式修復。沒答＝維持 HOLD／現狀。本批沒有新客戶裁示。
6. 已知事實：資料停在 2026-11-09（data_cache/metadata.json 的 twii_ohlcv／finmind_inst／finmind_margin last_updated 皆 2026-11-09）；五軸快照軸2 為 FAIL／邊界，共同事實＝發布 PR #1124～#1126 未併入；DPE-3／DPE-6 待客戶裁示，DPE-7 已定維持 A（觀察）；AI 不處置、不碰這三個 PR。#1124 分支 twii_ohlcv 與調查文件「缺 11-11」不一致為 NOT VERIFIED，未處置，不要自行追查（待 DPE 裁示）。
7. 原則：missing 不填 0（unavailable ≠ neutral；PROJECT_RULES 第 13 節 D5／D6）；Preview（FAKE／REAL shadow）≠ Production；CI 綠 ≠ Production 有效；離線契約測試 ≠ Production E2E；FACT／INFERENCE／NOT VERIFIED 分開寫，單組結論不寫成已驗證。mutation 一律在 scratchpad 副本做，不改正式檔。
8. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）：按需挑選專家，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核；無 Write／Edit／NotebookEdit／Agent 工具；Bash 唯讀僅指示性約束；輸出不是授權、不能取代客戶裁示。載入＝harness 清單一致（單次觀察）；手動指定 PASS；/agents、/doctor、自動路由、工具呼叫被拒、Bash 唯讀強制仍 NOT VERIFIED，需客戶端人工；載入失敗則停手回報，不自行改權限。
9. 靜默回報：只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報；長篇 QA／CI 累積時依 PROJECT_RULES 第 33 節安排安全交接（建議，非客戶裁示：本對話已累積多批長篇 QA／CI，建議更換新對話）。需客戶裁示時：A／B／C 方案、推薦方案、最小變更範圍後停手。
10. Model／Effort 建議：Sonnet 5.5／High／靜默自主巡航。
11. 停手（#1186 若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續，不屬本點的「停手」，見第 3 點條件句）：push CI 結論為非 success（僅「無結論」時只回報，見第 1 點）；Agent 載入失敗（不自行改權限）；需動 HOLD／Gate 項、投資公式／Risk Cap、未授權 API／cron／Secrets、Old UI／正式 UI 切換、.claude/settings*；關鍵前置證據 NOT VERIFIED 而無法確認。時點警語：所有 SHA／run id／PR head 皆 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。
```

**四、已知風險（精簡）**：(1) 軸2 資料停滯為已知事實，持續到客戶裁示；(2) ⑦ 自動路由／`/agents`／`/doctor`／呼叫被拒／Bash 強制皆 NOT VERIFIED，⑧ 基準 NOT VERIFIED（n 小、非受控），⑨ 為同 session 子 agent、出題者即判定者、n=1，三者皆不可讀成完全驗證；(3) HANDOFF 檔頭過期快照仍易誤導冷啟動接手者（`DEC178-QB3-HANDOFF-HYGIENE`，P3 未處置）；(4) Batch 3 最終文字更正未另派 QA（`DEC178-QB3-LAST-EDIT-NO-QA`）；(5) 沿用 Batch 2 的 P3 備忘（`DEC178-QB2-*` 三列）。

**五、仍 NOT VERIFIED**：run `43407464215` 結論；本組未重讀的非作者 QA 原文與各輪結論（轉述）；`/agents`／`/doctor`／自動路由／呼叫被拒／Bash 唯讀強制；有／無 Agent 的 Token 基準；真正冷啟動 CLI／換模型；#1124 分支 `twii_ohlcv` 與調查文件不一致是否僅為時點差異；五軸快照逐軸數字（未重取）；Streamlit Cloud 部署、Secrets、LINE 實送、branch protection；DEC-178 fence 逐字一致性。本段單組撰寫，未經第二組驗證。

### ~~📌 資料優先裁示後最新接手點（2026-11-13，DEC-179；取代上方「📌 Quality Batch 3 完成後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 DPE-6 補登與 UI2/NAS 稽核後最新接手點」段取代為現況；本段正文一字未動，其「DPE-6 等客戶貼設定值」「唯一 NEXT」「提示語」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「Quality Batch 3 完成後最新接手點」段除**標題行就地加刪除線**外，內文**一字未動**；「存檔完整性補註」段仍為補充（不自稱現行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）。**精簡原則**：不重抄歷史；HOLD／待客戶裁示指向既有段落；細節以 `docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md` 為準。
>
> **找到本段的方法**：本段為 `###` 層級，`grep '^## '` 找不到；請用 `grep -n '^###' docs/HANDOFF.md` 或搜尋『最新接手點』，現行段＝檔尾最後一個標題含『最新接手點』且**未被刪除線**者。HANDOFF 檔頭的「2026-11-09 快照」已過期，勿據以行事（BACKLOG `DEC178-QB3-HANDOFF-HYGIENE`，P3，客戶已明示暫不施工）。

**一、本批在做什麼（一句話）**：客戶 2026-11-13 的「資料優先」正式裁示（經派工訊息轉錄，逐字一致性 NOT VERIFIED）已登錄為 DEC-179：整體策略方案 A；**DPE-3＝D**（先確認外部對帳涉及的來源使用條款）；**DPE-6＝B**（客戶貼 Streamlit Cloud 設定，不含 Secrets）；#1124～#1126 維持 HOLD；DPE-7 維持 A（觀察）；🗂 Q1～Q7 與六項 `DEC178-QB3-*` P3 候選暫不施工。**方案代號不得混淆**：DPE-3＝D 不是 DPE-3 的 B，不授權任何對帳施工，也不是 UI 決策單的 Q1＝A；DPE-6＝B 不含 C、D。

**二、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `df844b900520533f2e69d6edffe117478dc57547`（#1186 squash；`git log` 實查，**2026-11-13 快照**）。**以最新 GitHub 為準**；本批 docs PR 合併後 main 會前進；cron 與其他 PR 也會推進，一律重查 |
| 2 | current working branch | 本批 docs PR 分支 `ccr-5c18058f-e9dj06`（**時點值，不可據以操作**：合併後分支可能被刪除或重用；一律以 GitHub 上本批 PR 的 head 為準） |
| 3 | current PR | 本批 docs-only PR（號碼以 GitHub 為準）。Open PR 仍為 #1164（Draft）、#1124、#1125、#1126，皆 HOLD、未動；#1119 為 Issue（各 head 不在此重列，cron 會推進，一律重查） |
| 4 | current task／batch | DEC-179 裁示登錄＋DPE-3 條款確認準備＋DPE-6 Cloud 設定證據（三項，docs-only，只追加） |
| 5 | completed in this batch | DECISIONS DEC-179；BACKLOG 檔尾「DEC-179 資料優先裁示登錄」段；HANDOFF 本段；PROJECT_STATE §70.21；證據文件 `docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md`。**已完成不得重做**：Quality Batch 1～3（#1175～#1186） |
| 6 | exact current stopping point | 本批 PR 待非作者 QA→同 head 五項原生 CI→Merge Gate。合併後：**停在 Decision／Input Gate**，等客戶補件 |
| 7 | next single action | **唯一 NEXT＝等待客戶提供**：(i) **DPE-6** 的 Streamlit Cloud 設定值（Repository／Branch／Main file path／部署觸發方式；**不含 Secrets**；範本見證據文件 §2.5）；(ii) **DPE-3** 的條款原文、法務意見，或可連外環境／網域放行的授權（僅條款頁唯讀 GET；範本見證據文件 §1.7）。**不得自行推進 DPE-4／DPE-5，不得合併資料 PR**。DPE-4（三個資料 PR 的處置方向）與 DPE-5（`ui2-browser-gate` 如何在同一個 head 上執行、如何進 main）的定義見 GAPS 文件 `docs/vnext/DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md` 的 §4.0 依賴順序表（約 L218-229）與 DPE-4／DPE-5 節；DPE-4 依賴 DPE-1～3 的結果、DPE-5 依賴 DPE-4；**皆未裁示**。**提醒**：`grep` 「唯一 NEXT」會先命中 BACKLOG 舊列 `DEC178-NEXT-AFTER-QB3`（約 L2664），其「等待客戶對 DPE-3／DPE-6 裁示」已過期，以本段為準。其中 (ii) 的「網域放行」為 AI 提出的選項，不是客戶裁示 |
| 8 | tests／CI 已完成 | #1186 main push CI run `43413653601`：五項 `success`（**總管提供的 GitHub 實查結果，2026-11-13；本組未連網重取**）。**CI success ≠ 資料已更新 ≠ Production 有效** |
| 9 | tests／CI 尚未完成 | 本批 PR 的非作者 QA 與同 head CI 尚未做（結果由總管於 PR 補記） |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節 |
| 11 | uncommitted／unpushed work | 無（以本批 PR 的 head 為準） |
| 12 | relevant evidence location | `docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md`；`docs/vnext/DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md`（DPE-3／DPE-6／G-13）；`docs/vnext/DATA_WIRING_GATE_DECISION_SHEET_2026-11-12.md`（DG-LIC）；`docs/vnext/PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`；DECISIONS DEC-179；BACKLOG 檔尾 DEC-179 段；PROJECT_STATE §70.21 |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（含靜默自主巡航 Mode）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-13（精確時刻 NOT VERIFIED，以 GitHub 為準） |

**三、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代 Quality Batch 3 段及更早各段提示語；後者已過期，不得照舊提示語行事。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：#1186 squash 為 df844b9，之後必已推進；本批 docs PR 合併後也會前進）、Open／Draft PR（head／base／CI／review）、本批 docs PR 是否已合併、main push CI 結論。以最新 GitHub 為準。
2. 當時依據：docs/DECISIONS.md DEC-176／DEC-177／DEC-178／DEC-179（DEC-179 為客戶 2026-11-13 資料優先裁示，fence 逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC-179 段（含 DEC179-DPE3-TERMS-CONFIRM、DEC179-DPE6-CLOUD-CONFIG-INPUT）→ docs/PROJECT_STATE.md §70.21 → docs/HANDOFF.md 檔尾「📌 資料優先裁示後最新接手點」段 → docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md。
3. 唯一 NEXT＝等待客戶提供：(i) DPE-6 的 Streamlit Cloud 設定值（每個 app 的 App 網址、Repository、Branch、Main file path、部署觸發、查看日期、目前狀態；不含 Secrets）；(ii) DPE-3 的資料來源條款原文／法務意見／可連外環境或網域放行授權（後兩者為 AI 提出的選項，不是客戶裁示）。注意 grep「唯一 NEXT」會先命中 BACKLOG 舊列 DEC178-NEXT-AFTER-QB3（約 L2664），其「等待客戶對 DPE-3／DPE-6 裁示」已過期，以本段為準；DPE-4／DPE-5 見 GAPS 文件對應節，皆未裁示，不得自行推進。本批 docs PR 若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續；合併後停手與被動觀察，不主動找事做（CLAUDE.md §-1）。
4. 方案代號不得混淆：DPE-3＝D（先確認來源條款）不是 DPE-3 的 B（唯讀對帳），不授權任何對帳施工，也不是 UI 決策單的 Q1＝A；DPE-6＝B（客戶貼設定）不含 C（日後比對 Cloud 畫面資料日）與 D。「聽你的建議」只涵蓋客戶訊息列舉的 7 項，不外推到 DPE-1／2／4／5、VG1／VG2、D6、Q5 等任何未列項目（它們仍待客戶裁示）。
5. 禁止清單：不得執行任何外部對帳、連網抓取、登入第三方、儲存外部資料、動 data_cache；不得宣稱 DG-LIC 已解除；不得宣稱部署正在追蹤 main（無實際 Cloud 設定證據）；不得要求或顯示 Secrets／API Key／Token／密碼；不得修改 Streamlit Cloud 設定、部署分支、正式入口或環境變數；不得合併／關閉／rebase #1124～#1126、不處置 #1164、不清理 #1119、不修改或刪除不明 worktree；不得自行推進 DPE-4／DPE-5；不得施工 🗂 Q1～Q7 的 UI 或六項 DEC178-QB3-* P3 候選；不得動 PIT／Canonical／Shadow／資料來源契約、投資公式／Risk Cap／System Action、OneBrain 正式接線、Old UI、SHOWN_FOLDS／UI 契約／測試 allowlist、.claude/settings*；不得新增 API／cron／Secrets。
6. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」（該段標題雖有刪除線，其「五之一」待客戶裁示清單與 HOLD 指標仍有效）。DPE-7 維持 A（觀察），2026-11-19 是保留檢查點，不是自動放行。
7. 已知事實：資料停在 2026-11-09（承 Quality Batch 3 段，本批無新證據）；Production 五軸維持 PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md 既有判讀；repo 內沒有任何實際 Streamlit Cloud 設定紀錄（證據文件 §2）；條款原文僅 FinMind 有 PARTIALLY VERIFIED，其餘來源零頁（證據文件 §1）。
8. 原則：missing 不填 0（unavailable ≠ neutral、not evaluated ≠ safe）；Preview（FAKE／REAL shadow）≠ Production；CI 綠 ≠ 資料已更新 ≠ Production 有效；FACT／INFERENCE／NOT VERIFIED 分開寫，單組結論不寫成已驗證；資料層與 AI 分析層分離。
9. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）：按需挑選專家，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核；輸出不是授權、不能取代客戶裁示。
10. 需客戶裁示時：A／B／C 方案（正確性、風險、速度、Token）、推薦方案、最小變更範圍後停手。靜默自主巡航：只在真正阻塞、客戶 Decision Gate、重大里程碑或整批完成時回報。Model／Effort 建議：Sonnet 5.5／High。
11. 時點警語：所有 SHA／run id／PR head 皆 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。
```

**四、已知風險（精簡）**：(1) 軸2 資料停滯為已知事實，持續到客戶裁示與補件；(2) DPE-3＝D 的條款確認完全依賴客戶或法務，AI 無法自行取得原文（沙箱對官方站台被拒、NAS 未配置）；(3) DPE-6 無客戶設定值前，「部署是否追蹤 main」無從判定，且有 2026-08 建議手動改 Branch 且未見改回記錄的旁證；(4) 證據文件的行號為時點快照，會漂移；(5) 本批 AI 整理與證據為單組撰寫，QA 結果以 PR 為準；(6) 沿用 Quality Batch 3 段的殘留 NOT VERIFIED 與 `DEC178-QB3-*` P3 備忘。

**五、仍 NOT VERIFIED**：DEC-179 fence 與客戶原訊息的逐字一致性；客戶「聽你的建議」原始回覆（repo 內無）；「資料優先方案 A」提案全文（repo 內無）；各來源（TWSE／TPEX／Yahoo／MOPS／央行／FRED／TAIFEX）條款原文；FinMind 官網即時版與方案等級；Streamlit Cloud 的 Repository／Branch／Main file path／部署觸發方式；Cloud 是一個還是兩個 app；#1186 main push CI run `43413653601` 結論（總管轉述，本組未重取）；GitHub Issue #1107 原文與 Deployments／Environments；NAS 中繼實際配置。本段單組撰寫，未經第二組驗證。

### ~~📌 DPE-6 補登與 UI2/NAS 稽核後最新接手點（2026-11-13，DEC-180；取代上方「📌 資料優先裁示後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 資料更新程序規劃後最新接手點」段取代為現況；本段正文一字未動，其「唯一 NEXT＝等客戶補件」「main push CI run 43425164513」「提示語」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「資料優先裁示後最新接手點」段除**標題行就地加刪除線**外，內文**一字未動**；「存檔完整性補註」段仍為補充（不自稱現行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）。**精簡原則**：不重抄歷史；細節以 `docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md` 為準。
>
> **找到本段的方法**：本段為 `###` 層級，`grep '^## '` 找不到；請用 `grep -n '^###' docs/HANDOFF.md` 或搜尋『最新接手點』，現行段＝檔尾最後一個標題含『最新接手點』且**未被刪除線**者。**提醒**：`grep`「唯一 NEXT」會先命中較早的段落與 BACKLOG 舊列（如 `DEC178-NEXT-AFTER-QB3`），以檔尾未被刪除線者為準。HANDOFF 檔頭的「2026-11-09 快照」已過期，勿據以行事。

**一、本批在做什麼（一句話）**：客戶 2026-11-13 補登 DPE-6 的 Cloud 啟動日誌資訊，並要求唯讀稽核「New UI2 抓不到資料，是否沒有使用 NAS 中繼站」。已登錄為 DEC-180：客戶新資訊**分三級**（客戶陳述／日誌觀測〔原文不在 repo、經轉述〕／NOT VERIFIED）；稽核結論＝**New UI2 沒用 NAS 是設計（守衛 G2F 強制），不是漏接**；畫面缺資料的主因是預設 FAKE cold ＋ 絕大多數欄位尚未接線 ＋ 位階狀態檔在 Cloud 不存在（INFERENCE，未實機驗）；資料落後（main 停 11-09）是次要且不顯示成空白（11-17 起轉過期，屆時需重評；時點註記：僅 2026-11-13 成立；2026-11-17 起 age_days＝8 將轉為過期；UI2 實際 as_of 來自 parquet 最後一列〔未直接讀，沙箱無 pyarrow〕，此處用 metadata 自陳值）。**本批只登錄與唯讀稽核，不施工、不解除任何 Gate。**

**二、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `587e1944f546df142fb134578b3f64887b451026`（#1187 squash；`git rev-parse origin/main` 實查，**2026-11-13 快照**）。**以最新 GitHub 為準**；本批 docs PR 合併後會前進，cron 與其他 PR 也會推進，一律重查 |
| 2 | current working branch | 本批 docs PR 分支 `ccr-5c18058f-e9dj06`（**時點值，不可據以操作**：合併後分支可能被刪除或重用；一律以 GitHub 上本批 PR 的 head 為準） |
| 3 | current PR | 本 PR＝#1188（時點值；合併後以 GitHub 為準）。本批 docs-only PR。Open PR 仍為 #1164（Draft）、#1124、#1125、#1126，皆 HOLD、未動；#1119 為 Issue（各 head 不在此重列，cron 會推進，一律重查） |
| 4 | current task／batch | DEC-180 登錄＋新增證據文件＋BACKLOG／HANDOFF／PROJECT_STATE §70.22 同步（docs-only，只追加） |
| 5 | completed in this batch | DECISIONS DEC-180；BACKLOG 檔尾「DEC-180」段（含 `DEC180-*` 五列）；HANDOFF 本段；PROJECT_STATE §70.22；證據文件 `docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md`。**已完成不得重做**：Quality Batch 1～3；DEC-179 登錄（#1187） |
| 6 | exact current stopping point | 本批 PR 待非作者 QA→同 head 五項原生 CI→Merge Gate。合併後：**停在 Decision／Input Gate**，等客戶補件與裁示 |
| 7 | next single action | **唯一 NEXT＝停在 Decision／Input Gate，等待客戶**：(i) 回答證據文件 §13 的最小資訊（Cloud 頂部標示〔FAKE／Real〕與台股資料日、repo owner 與部署 commit 前 7 碼、舊 app 現況、選填的 Secrets 名稱「是／否」表；**全部排除 Secrets**）；(ii) DPE-3 的條款原文／法務意見／網域放行授權（後兩者為 AI 提出的選項，不是客戶裁示）；(iii) 各 Gate 裁示（`DG-LIC`、`I1144-WIRING-GATE`、DPE-1／2／4／5、UI 草稿 Gate、🗂 Q1～Q7、位階狀態檔發布方式）。**不得自行推進 DPE-4／DPE-5，不得 merge #1124～#1126，不得改 `app.py`／`app_ui2.py`／NAS／Proxy／Secrets**。DPE-4／DPE-5 定義見 GAPS 文件 `docs/vnext/DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md` §4.0 與 DPE-4／DPE-5 節 |
| 8 | tests／CI 已完成 | main push CI run `43425164513`（head_sha＝587e194） completed／success（**總管 2026-11-13 查；本組未連網重取**）。**CI success ≠ 資料已更新 ≠ Production 有效**；本批未執行任何測試／程式（唯讀稽核），測試存在≠通過 |
| 9 | tests／CI 尚未完成 | 本批 PR 的非作者 QA 與同 head CI 尚未做（結果由總管於 PR 補記） |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節 |
| 11 | uncommitted／unpushed work | 無（以本批 PR 的 head 為準） |
| 12 | relevant evidence location | `docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md`；`docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md`（其 §2.3 的更新讀法在 DEC-180 與新證據文件 §1，該文件原文不改）；DECISIONS DEC-179／DEC-180；BACKLOG 檔尾 DEC-180 段；PROJECT_STATE §70.22 |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（含靜默自主巡航 Mode）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-13（精確時刻 NOT VERIFIED，以 GitHub 為準） |

**三、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代 DEC-179 段及更早各段提示語；後者已過期，不得照舊提示語行事。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：#1187 squash 為 587e194，之後必已推進；本批 docs PR 合併後也會前進）、Open／Draft PR（head／base／CI／review）、本批 docs PR 是否已合併、main push CI 結論。以最新 GitHub 為準。
2. 當時依據：docs/DECISIONS.md DEC-179／DEC-180（客戶 2026-11-13 訊息轉錄，fence 逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC-180 段（含 DEC180-* 五列）→ docs/PROJECT_STATE.md §70.22 → docs/HANDOFF.md 檔尾「📌 DPE-6 補登與 UI2/NAS 稽核後最新接手點」段 → docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md。
3. 唯一 NEXT＝停在 Decision／Input Gate，等待客戶：(i) 回答證據文件 §13 的最小資訊（排除 Secrets）；(ii) DPE-3 條款資料；(iii) 各 Gate 裁示。本批 docs PR 若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續；合併後停手與被動觀察，不主動找事做（CLAUDE.md §-1）。不得自行推進 DPE-4／DPE-5，不得 merge #1124～#1126。
4. 已知結論（單組稽核，待 QA）：New UI2 沒用 NAS 是設計並有守衛 G2F 強制，不是漏接；UI2 缺資料的主因＝預設 FAKE cold ＋ 絕大多數欄位尚未接線 ＋ 位階狀態檔在 Cloud 不存在（INFERENCE，未實機驗）；main 資料停在 2026-11-09 是次要原因（時點註記：僅 2026-11-13 成立；2026-11-17 起 age_days＝8 將轉為過期；UI2 實際 as_of 來自 parquet 最後一列〔未直接讀，沙箱無 pyarrow〕，此處用 metadata 自陳值）。「資料未抓到／資料尚未發布／尚未接線／部署版本未更新」四類不得混為一談。
5. DPE-6 分級：客戶陳述（網址、需手動 Reboot）≠ 日誌觀測（Repository＝my-stock-dashboard、Branch＝main、Main file＝app_ui2.py、Python 3.14.10、Streamlit 1.59.2；原文不在 repo、日期未給、無 commit／owner）≠ NOT VERIFIED。仍缺 Cloud 設定頁證據。不得宣稱部署追蹤 main 最新提交，不得宣稱 Cloud 自動部署或不自動部署。
6. 禁止清單：不得執行任何外部對帳、連網抓取、外部 API 探測、資料回補、登入第三方、動 data_cache；不得宣稱 DG-LIC／WIRING-GATE 已解除；不得要求或顯示 Secrets／API Key／Token／密碼／含帳密 URL；不得修改 NAS／Proxy／Secrets、Streamlit Cloud 設定、app.py、app_ui2.py、正式資料接線、UI、資料契約或 allowlist；不得合併／關閉／rebase #1124～#1126、不處置 #1164、不清理 #1119、不修改或刪除不明 worktree；不得施工 🗂 Q1～Q7 的 UI 或 DEC178-QB3-*／DEC180-* Candidate 列（皆未授權）；不得動投資公式／Risk Cap／System Action、OneBrain 正式接線、Old UI、SHOWN_FOLDS／UI 契約／測試 allowlist、.claude/settings*；不得新增 API／cron／Secrets。
7. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」（該段標題雖有刪除線，其「五之一」待客戶裁示清單與 HOLD 指標仍有效）。DPE-7 維持 A（觀察），2026-11-19 是保留檢查點，不是自動放行。
8. 原則：missing 不填 0（unavailable ≠ neutral、not evaluated ≠ safe）；Preview（FAKE／REAL shadow）≠ Production；CI 綠 ≠ 資料已更新 ≠ Production 有效；FACT／INFERENCE／NOT VERIFIED 分開寫，單組結論不寫成已驗證；資料層與 AI 分析層分離。
9. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）：按需挑選專家，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核；輸出不是授權。
10. 需客戶裁示時：A／B／C 方案（正確性、風險、速度、Token）、推薦方案、最小變更範圍後停手。靜默自主巡航。Model／Effort 建議：Sonnet 5.5／High。
11. 時點警語：所有 SHA／run id／PR head 皆 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。
```

**四、已知風險（精簡）**：(1) 資料停在 2026-11-09 持續到客戶裁示與補件；(2) 部署版本在畫面上不可辨識（無版本標記），「舊部署」與「新部署但資料舊」無法區分，需客戶提供 §13 資訊；(3) 日誌觀測無法在 repo 複驗；(4) 稽核皆單組、唯讀、未執行任何測試／程式，行號為時點快照；(5) 沿用 DEC-179 段的 DPE-3 條款 BLOCKED 與 `DEC178-QB3-*` P3 備忘。

**五、仍 NOT VERIFIED**：DEC-180 fence 與客戶原訊息的逐字一致性；Cloud 啟動日誌原文、日期、commit、owner；客戶畫面頂部標示與實際版本；Cloud 是否自動部署；Cloud Secrets 內容（含 NAS 配置）；GitHub 端 secret 是否有值；舊 app（前綴 `namd8rh9b8s…`）現況；main push CI run `43425164513`（head_sha＝587e194） 結論（總管轉述，本組未重取）；parquet 最後一列日期；相關測試是否通過；GitHub Issue #1107／#1108 與 Deployments／Environments。本段單組撰寫，未經第二組驗證。

### ~~📌 資料更新程序規劃後最新接手點（2026-11-13，DEC-181／DEC-182；取代上方「📌 DPE-6 補登與 UI2/NAS 稽核後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 #1124 發布 Gate 裁示後最新接手點」段取代為現況；本段正文一字未動，其「唯一 NEXT＝停在 Decision／Input Gate，等客戶回覆（證據文件 §10 範本）」「AI 唯一可做＝S0 唯讀檢核」「提示語」「main 138e081」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** 上方「DPE-6 補登與 UI2/NAS 稽核後最新接手點」段除**標題行就地加刪除線**外，內文**一字未動**。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）。**精簡原則**：不重抄歷史；細節以 `docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md` 為準。
>
> **找到本段的方法**：本段為 `###` 層級，用 `grep -n '^###' docs/HANDOFF.md` 或搜尋『最新接手點』，現行段＝檔尾最後一個標題含『最新接手點』且**未被刪除線**者。**提醒**：`grep`「唯一 NEXT」會先命中較早的段落與 BACKLOG 舊列，以檔尾未被刪除線者為準。HANDOFF 檔頭的「2026-11-09 快照」已過期，勿據以行事。

**一、本批在做什麼（一句話）**：客戶 2026-11-13 要求規劃「台股資料安全更新到最新有效交易日」，並補上 Cloud 畫面實測（口述）；再送「恢復正常 CI 工作流程」訊息，澄清 Actions 可正常執行。已登錄為 **DEC-181**（授權轉錄、客戶 Cloud 實測與程式碼推論**分欄**、稽核結論摘要、更新程序）與 **DEC-182**（Actions 可用性澄清；**已授權步驟 vs 仍待核准事項**的分界）。結論：Cloud 目前所見＝main 的 **2026-11-09**（41,661.70，與客戶口述吻合）；repo 內最新價格完整日 **11-11 只在 #1124 分支**；理論上限 11-12 但無列；**推薦路徑＝等下一輪 schedule 後在同一 head 走既有路徑**（RECOMMENDATION）；11-17 起 UI2 台股卡轉過期警示。**本批只登錄與規劃，不觸發任何抓取、不解除任何 Gate。**

**二、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `138e081bbec24f5b20f1301c1da634d4ab8d9551`（#1188 squash；`git rev-parse origin/main` 實查，**2026-11-13 快照**）。以最新 GitHub 為準；本批 docs PR 合併後與 cron 都會推進，一律重查 |
| 2 | current working branch | 本批 docs PR 分支（**時點值，不可據以操作**；一律以 GitHub 上本批 PR 的 head 為準） |
| 3 | current PR | 本批 docs-only PR（**PR 號以 GitHub 為準**）。Open PR 仍為 #1164（Draft）、#1124、#1125、#1126，皆 HOLD、未動（各 head 不在此重列，cron 會推進，一律重查；時點：#1124 `3cd3f525`、#1125 `cf4739c5`、#1126 `1654ae60`） |
| 4 | current task／batch | DEC-181／DEC-182 登錄＋新增證據文件＋BACKLOG／HANDOFF／PROJECT_STATE §70.23 同步（docs-only，只追加） |
| 5 | completed in this batch | DECISIONS DEC-181／DEC-182；BACKLOG 檔尾「DEC-181／DEC-182」段（含 `DEC181-*` 四列）；HANDOFF 本段；PROJECT_STATE §70.23；`docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md`。**已完成不得重做**：DEC-180 稽核；Quality Batch 1～3；DEC-179 登錄 |
| 6 | exact current stopping point | 本批 PR 待非作者 QA→同 head 原生 CI→Merge Gate。合併後：**停在 Decision／Input Gate** |
| 7 | next single action | **唯一 NEXT＝停在 Decision／Input Gate：等客戶回覆**（證據文件 §10 範本：DPE-4＝B 僅 #1124？DPE-3／DG-LIC 與 DG-PIT 取捨；對 inst 11-11／11-12 可疑值整包進 main 的態度；DPE-5 由客戶於同 head 觸發；merge 須客戶明示；是否授權客戶端手動 dispatch；Cloud 手動 Reboot 後回報畫面資料日）。**AI 唯一可做＝S0 唯讀檢核**（下一輪 schedule 後重查 `auto/data-macro-history`：11-12 列、OHLC、`fetched_at`、inst／margin、metadata、PR 狀態，產出「head SHA＋資料檢核表」；**不連外抓資料**），以及文件與交接同步、非作者唯讀審閱 #1124 diff（head 漂移時重做）。**不得觸發任何抓取／bootstrap／回補，不得自行推進 DPE-4／DPE-5，不得 merge／close／rebase #1124～#1126**。**提醒**：`grep`「唯一 NEXT」會先命中較早的段落，以檔尾未被刪除線者為準 |
| 8 | tests／CI 已完成 | main push CI run `43437741216`（head_sha＝138e081）completed／success；#1188 head `a18b4815` 的 pull_request run `43434257213` 五項 success（**皆總管 2026-11-13 查；本組未連網重取**）。**CI success ≠ 資料已更新 ≠ Production 有效**；本批未執行任何測試／程式（唯讀稽核），測試存在≠通過 |
| 9 | tests／CI 尚未完成 | 本批 PR 的非作者 QA 與同 head CI 尚未做（結果由總管於 PR 補記） |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節 |
| 11 | uncommitted／unpushed work | 無（以本批 PR 的 head 為準） |
| 12 | relevant evidence location | `docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md`；`docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md`；DECISIONS DEC-179／DEC-180／DEC-181／DEC-182；BACKLOG 檔尾 DEC-181／DEC-182 段；PROJECT_STATE §70.23 |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（含靜默自主巡航 Mode）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-13（精確時刻 NOT VERIFIED，以 GitHub 為準） |

**三、客戶 Cloud 實測（口述）與程式碼推論——分開**：口述（repo 內不可驗）＝預設 FAKE；切 Real-data Preview 成功；台股 41,661.70／資料日 2026-11-09；日 K 正常；其他指標多數尚未接線；啟動日誌顯示 main／app_ui2.py；需手動 Reboot；採納資料優先架構方案 A（方向性，非 Gate 授權）。推論＝`origin/main` 的 `twii_ohlcv.parquet` 最後一列 11-09、close 41661.699219 **吻合**（弱旁證，**不證明**部署 commit 或自動部署）。仍 NOT VERIFIED：Cloud 實際部署 commit、舊 App 現況、NAS Secrets、repo owner。

**四、「已授權」與「待核准」**（DEC-182）：**視為已授權（AI 解讀，非客戶逐項點名；依據見證據文件 §8 註）**＝S0 唯讀檢核、文件與交接同步、非作者唯讀審閱 #1124 diff。**待核准**＝DPE-4＝B（僅 #1124）、DPE-3／DG-LIC 與 DG-PIT 取捨、DPE-5、merge 明示、Cloud Reboot 後回報、是否整包接受 inst 可疑值、是否授權客戶端手動 dispatch。**禁止**＝觸發抓取／bootstrap／回補、直推 main、關 PR＋刪分支重建、讓 UI2 呼叫 NAS／L1。Actions 可用性：客戶已澄清（客戶陳述），不再列為阻擋，不得因「帳務」停工；若 CI 因平台原因無法啟動，保留證據、勿反覆重跑。

**五、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代 DEC-180 段及更早各段提示語；後者已過期。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：138e081；本批 docs PR 合併後必已推進）、Open／Draft PR（head／base／CI／review）、本批 docs PR 是否已合併、main push CI 結論。以最新 GitHub 為準。
2. 當時依據：docs/DECISIONS.md DEC-179～DEC-182（客戶 2026-11-13 訊息轉錄，fence 逐字一致性 NOT VERIFIED）→ docs/BACKLOG.md 檔尾 DEC-181／DEC-182 段 → docs/PROJECT_STATE.md §70.23 → docs/HANDOFF.md 檔尾「📌 資料更新程序規劃後最新接手點」段 → docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md。
3. 唯一 NEXT＝停在 Decision／Input Gate，等待客戶回覆（證據文件 §10）。AI 唯一可做：S0 唯讀檢核（下一輪 schedule 後重查 auto/data-macro-history，不連外抓資料）、文件與交接同步、非作者唯讀審閱 #1124 diff（head 漂移時重做）。不得觸發任何抓取／bootstrap／回補；不得自行推進 DPE-4／DPE-5；不得 merge／close／rebase #1124～#1126。
4. 已知結論（單組稽核，待 QA）：Cloud 目前所見＝main 的 2026-11-09；repo 內最新價格完整日 11-11 只在 #1124 分支；理論上限 11-12 但無列；2026-11-17 起 UI2 台股卡 age_days＝8 轉過期警示；推薦路徑＝等下一輪 schedule 後在同一 head 走既有路徑（RECOMMENDATION，未授權）。inst 外資 11-11／11-12 值可疑（NOT VERIFIED）。
5. 客戶 Cloud 實測是口述，與程式碼推論分開記錄；不得宣稱部署追蹤 main 最新提交，不得宣稱 Cloud 自動部署或不自動部署；Cloud 設定頁證據仍缺。
6. 禁止清單：不得外部對帳、連網抓取、外部 API 探測、資料回補；不得宣稱 DG-LIC／DG-PIT／WIRING-GATE 已解除；不得要求或顯示 Secrets／API Key／Token／密碼／含帳密 URL；不得修改 NAS／Proxy／Secrets、Cloud 設定、Branch Protection、Actions 設定、app.py、app_ui2.py、資料接線、UI、資料契約或 allowlist；不得讓 UI2 直接呼叫 NAS 或 L1 抓取程式；不得處置 #1164、清理 #1119；不得施工 DEC178-QB3-*／DEC180-*／DEC181-* Candidate 列；不得新增 API／cron／Secrets。
7. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」。DPE-7 維持 A（觀察），2026-11-19 是保留檢查點，不是自動放行。
8. 原則：missing 不填 0；Preview ≠ Production；CI 綠 ≠ 資料已更新 ≠ Production 有效；FACT／INFERENCE／NOT VERIFIED 分開寫，客戶口述不升級；單組結論不寫成已驗證；資料層與 AI 分析層分離。若 CI 因平台原因無法啟動，保留證據、勿反覆重跑；不因「帳務」停工（客戶已澄清，DEC-182）。
9. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）按需挑選，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核。
10. 時點警語：所有 SHA／run id／PR head 皆 2026-11-13 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。靜默自主巡航；Model／Effort 建議：Sonnet 5.5／High。
```

**六、已知風險（精簡）**：(1) 資料停在 11-09 持續到客戶裁示；(2) #1124 head 只在有實質新資料時前進（僅揮發欄位變動時發布腳本不開 PR；週末無新交易日預期不 commit，INFERENCE 未實測），但 CI→審閱→合併仍須在同一 head 內完成；main 前進後 #1124 會 behind、需 Update branch＝head 變動（可先行 S1 縮短窗口）；(3) 11-12 台股列可能再缺席（原因 NOT VERIFIED）；(4) inst 11-11／11-12 可疑值隨 #1124 整包進 main；(5) 稽核皆單組、唯讀、未執行任何測試／程式，行號為時點快照；(6) 沿用前段的 DPE-3 條款 BLOCKED 與 P3 備忘。

**七、仍 NOT VERIFIED**：DEC-181／DEC-182 fence 與客戶原訊息的逐字一致性；客戶 Cloud 實測（口述）；Cloud 部署 commit、日誌日期、repo owner、是否自動部署、Cloud Secrets；CI run id 與結論（總管轉述）；Repository 公開狀態與 Actions 設定（客戶陳述）；11-10～11-12 是否為交易日；11-12 台股缺列原因；inst 11-11／11-12 真值；相關測試是否通過。本段單組撰寫，未經第二組驗證。

### ~~📌 #1124 發布 Gate 裁示後最新接手點（2026-11-14，DEC-183；取代上方「📌 資料更新程序規劃後最新接手點」成為現況段；只追加；非 QA PASS；非授權）~~〔已被檔尾「📌 決策閉環 Batch 1 後最新接手點」段取代為現況；本段正文一字未動，其「唯一 NEXT＝客戶操作 DPE-5」「#1124 head check runs＝0／唯一 run 43469025728 action_required」「main d607acb8」等時點描述自新段起以新段為準（有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕）〕

> **有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕。** 上方「資料更新程序規劃後最新接手點」段除**標題行就地加刪除線並附指向本段註記**外，內文**一字未動**（這是本批唯一的刪除行）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；**不是 QA PASS，不是授權**，不解除任何 Gate／HOLD。事實為 `git` 本地實查與 GitHub 唯讀讀取（2026-11-14 約 08:00～08:30 台北，時點快照，會漂移，一律重查）。**精簡原則**：不重抄歷史；細節以 `docs/DECISIONS.md` DEC-183 為準。
>
> **找到本段的方法**：本段為 `###` 層級，用 `grep -n '^###' docs/HANDOFF.md` 或搜尋『最新接手點』，現行段＝檔尾最後一個標題含『最新接手點』且**未被刪除線**者。**提醒**：`grep`「唯一 NEXT」會先命中較早的段落與 BACKLOG 舊列，以檔尾未被刪除線者為準。HANDOFF 檔頭的「2026-11-09 快照」已過期，勿據以行事。行號僅為時點快照，以搜尋 ID 為準；#1164（draft）若先合併，BACKLOG 行號約位移 37 行；本批與 #1164 無 hunk 重疊。

**一、本批在做什麼（一句話）**：客戶 2026-11-14 以「**有條件授權，不是全面解除 HOLD**」裁示 #1124 的發布 Gate 與歷史規則保存，已登錄為 **DEC-183**。結論：**#1124 僅進技術放行評估**（#1125、#1126 維持 HOLD；#1124 合併 HOLD 未解除）；**DPE-5 同 head 原生 CI 由客戶本人操作**（AI 不代做）；**DG-LIC／DPE-3 與 DG-PIT 不解除**（FinMind、Yahoo Finance 兩份官方頁都含不得再散布類聲明）；已做最小外部對帳（twii 收盤 11-09～11-12、inst 外資 11-11／11-13 與證交所公開頁逐日對照相符；11-12／11-10 外資官方值未取得；證交所對本組部分請求回安全封鎖頁，原因 NOT VERIFIED）；Batch 1 規則補登（#1119 Run 30 天保留方向＋例外＋不改全域 retention＋不可逆刪除逐批核准〔**不授權刪除任何 Run／Artifact／YAML**〕；#1138 工作優先序；#1110 GitHub canonical 資料優先唯讀重用）。**本批只登錄與唯讀核實，不觸發任何抓取／CI、不解除任何 Gate。**

**二、Resume Checkpoint 15 欄逐欄現況（欄位名稱沿用 `PROJECT_RULES.md` §20.2）**

| # | 欄位 | 現況或指向 |
|---|---|---|
| 1 | latest verified main SHA | `d607acb8dd51c80e5316f525f22817b80e3a09f9`（#1189 squash；`git rev-parse origin/main` 與 GitHub 讀取，**2026-11-14 快照**）。以最新 GitHub 為準；本批 docs PR 合併後與 cron 都會推進，一律重查 |
| 2 | current working branch | 本批 docs PR 分支（**時點值，不可據以操作**；一律以 GitHub 上本批 PR 的 head 為準） |
| 3 | current PR | 本批 docs-only PR **#1190**（時點值，以 GitHub 為準）。Open PR 仍為 #1164（Draft，維持 Draft）、#1124（head `f87866ed`）、#1125（head `1d2d2531`）、#1126（head `f8ee08ba`），皆 HOLD、未動（head 為 2026-11-14 快照，cron 會推進，一律重查） |
| 4 | current task／batch | DEC-183 登錄＋BACKLOG／HANDOFF／PROJECT_STATE §70.24 同步。本批 PR #1190 含三個 docs-only commit：Commit 1＝Batch 1（#1119／#1138／#1110）＋#1124 核實；Commit 2＝Batch 2 最小追溯補強（DEC-183 後續註記 Z1／Z2、BACKLOG #1107 驗收帳與 #1042 Candidate）；Commit 3＝#1190 非作者 QA 修正（TL;DR、DPE-5 客戶照做版、引文與歸屬精確化）（皆只追加） |
| 5 | completed in this batch | DECISIONS DEC-183（fence 逐字＋sha256）；BACKLOG 檔尾「DEC-183」段（含 `DEC183-1124-RELEASE-GATES`、`RUN-RETENTION-30D-HOLD`、`UI2-1138-PRIORITY-RULE`、`DATA-REUSE-GITHUB-CANONICAL-RULE`）；HANDOFF 本段；PROJECT_STATE §70.24。**已完成不得重做**：DEC-181／DEC-182 登錄；DEC-180 稽核；#1124 最新資料層核實與官方對帳（見 DEC-183 (二)；head 漂移時才重做）|
| 6 | exact current stopping point | 本批 PR 待非作者 QA→同 head 原生 CI→Merge Gate（依客戶「准許合併核准範圍的最小文件 PR」與既有 Auto-Ship 條件）。合併後：**停在 Decision／Input Gate** |
| 7 | next single action | **唯一 NEXT＝客戶操作 DPE-5**：在 PR #1124 頁確認最新 head SHA、避開排程時段（建議白天）、優先評估 Close→Reopen（**保留分支，不得刪分支**）、回報「**head SHA＋run id**」；**同時等客戶對 DG-LIC／DPE-3 與 DG-PIT 的裁示**（CI 全綠不會解除它們）。**AI 在客戶回報前只能做唯讀檢核與文件**；**不得代操作、不得觸發任何抓取／bootstrap／回補、不得 merge／close／reopen／rebase／update branch #1124～#1126**。最小步驟與風險見 DEC-183 (三)。**順序註記**：若本批 docs PR（#1190）尚未合併，AI 先完成本 PR 的 QA／CI／Merge Gate；之後 NEXT 才是客戶操作 DPE-5。**提醒**：`grep`「唯一 NEXT」會先命中較早的段落，以檔尾未被刪除線者為準 |
| 8 | tests／CI 已完成 | main push CI run `43447327744`（head_sha＝`d607acb8`）completed／success（GitHub 讀取）。**CI success ≠ 資料已更新 ≠ Production 有效**；本批 Commit 1 自檢已跑 `tests/test_ui2_active_contract_docs.py` 與 `tests/test_agent_definitions_guard.py`（`--noconftest`，結果由總管於 PR 補記，非 CI 取代）|
| 9 | tests／CI 尚未完成 | 本批 PR 的非作者 QA 與同 head 原生 CI 尚未做（結果由總管於 PR 補記）。**#1124 head `f87866ed` 的 check runs＝0**（唯一已見 run `43469025728` 為 `action_required`），同 head 原生 CI 待客戶 DPE-5 操作 |
| 10 | unresolved true Stop Gates | **全部未解除**；以「存檔完整性補註」第 7 項＋BACKLOG「DEC-178 Quality Batch 1 完成同步」段末 blockquote＋「狀態更新（#1178 合併後）」段「五之一」三處取聯集為準，不在此重抄；另併讀 PROJECT_RULES 第 4 節。特別是 `DG-LIC`／DPE-3、`DG-PIT`、#1124 合併、Merge／Cloud Reboot |
| 11 | uncommitted／unpushed work | 已 push；本批 PR #1190（時點值，以 GitHub 為準；head 以 GitHub 為準） |
| 12 | relevant evidence location | `docs/DECISIONS.md` DEC-183（含 #1124 核實、官方對帳表、兩份授權頁面逐字關鍵句、DPE-5 步驟、Batch 1 Coverage）；BACKLOG 檔尾 DEC-183 段；PROJECT_STATE §70.24；`docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md`（承接）。官方頁面抓取全文只存 session scratchpad，**未進 repo** |
| 13 | recommended Model | Sonnet 5.5（不可用則選目前高可靠程式模型）；現行值只以本表為準 |
| 14 | recommended Effort | High（純文件校驗可降 Medium）；建議值 |
| 15 | last checkpoint timestamp | 2026-11-14（精確時刻 NOT VERIFIED，以 GitHub 為準）|

**三、「已授權」與「待核准／維持不授權」**（DEC-183 (一)）：**已授權（限字面範圍）**＝DPE-4 僅 #1124 進技術放行評估；DPE-5 進入同 head 原生 CI 驗證（**由客戶本人操作**）；唯讀查核公開官方頁面；docs-only 規則補登（Batch 1 A／B／C、Batch 2、#1042 Candidate）；合併「核准範圍的最小文件 PR」（須全部既有條件成立，**不含 #1124～#1126、#1164**）。**維持不授權／HOLD**＝#1125、#1126、#1124 合併；`DG-LIC`／DPE-3；`DG-PIT`；Merge／Cloud Reboot；AI 代操作 CI；刪分支；繞過 required checks／改 branch protection；新增 API／付費來源／cron／下載／回填；刪除任何 Run／Artifact／YAML；變更全域 retention；改 publisher／PR 模板；關閉五個 Issues。`DG-SCOPE`／`DG-COV`／`WIRING-GATE` 本次不涉及 UI 接線，**但原有適用範圍不變，未宣告解除**。

**四、新對話接手提示語（歷史指令，現行接手見 #1199 封存卡）**：取代 DEC-181／DEC-182 段及更早各段提示語；後者已過期。

```
此稿只供回查當時的 Gate 與證據。
1. 取回 main 最新 SHA（時點快照：d607acb8；本批 docs PR 合併後必已推進）、Open／Draft PR（head／base／CI／review）、本批 docs PR 是否已合併、main push CI 結論。以最新 GitHub 為準。
2. 當時依據：docs/DECISIONS.md DEC-179～DEC-183（客戶訊息轉錄，fence 逐字一致性 NOT VERIFIED；DEC-183 為客戶 2026-11-14 有條件裁示）→ docs/BACKLOG.md 檔尾 DEC-183 段 → docs/PROJECT_STATE.md §70.24 → docs/HANDOFF.md 檔尾「📌 #1124 發布 Gate 裁示後最新接手點」段。
3. 唯一 NEXT＝客戶操作 DPE-5（在 #1124 確認最新 head SHA、避開排程時段、優先評估 Close→Reopen 且保留分支，回報 head SHA＋run id），同時等客戶對 DG-LIC／DPE-3 與 DG-PIT 的裁示。AI 在客戶回報前只能做唯讀檢核與文件；不得代操作；不得觸發任何抓取／bootstrap／回補；不得 merge／close／reopen／rebase／update branch #1124～#1126；不得處置 #1164（維持 Draft）。
4. 已知結論（單組檢核，待 QA）：#1124 資料層內部一致，且 twii 收盤 11-09～11-12、inst 外資 11-11／11-13 已與證交所公開頁逐日對照相符（11-12／11-10 外資官方值未取得；volume 語意、margin 真值、交易日曆 NOT VERIFIED）；發布層 NOT VERIFIED（head check runs＝0、action_required）；DG-LIC／DPE-3 與 DG-PIT 未解除（fetched_at≠published_at；FinMind／Yahoo 官方頁含不得再散布類聲明）。這不等於「資料已驗證完整」，也不是合併理由。
5. 禁止清單：不得連網抓取資料、新增 API／付費來源／cron／下載／回填；不得宣稱 DG-LIC／DG-PIT／WIRING-GATE 已解除或 PIT 已通過；不得要求或顯示 Secrets／API Key／Token／密碼／含帳密 URL；不得修改 NAS／Proxy／Secrets、Cloud 設定、Branch Protection、Actions 設定、全域 retention、app.py、app_ui2.py、資料接線、UI、資料契約或 allowlist；不得刪除任何 Run／Artifact／YAML／分支；不得照做 #1124～#1126 自動 PR body 的「關閉 PR 並刪分支」指示（不是客戶授權；見 Batch 2 註記與 PROJECT_RULES §4 #8）；不得讓 UI2 直接呼叫 NAS 或 L1 抓取程式；不得關閉 #1119／#1138／#1116／#1110／#1107。
6. HOLD／待客戶裁示（全部未解除，不重抄；取聯集）：HANDOFF「存檔完整性補註」第 7 項＋BACKLOG「Quality Batch 1 完成同步」段末 blockquote＋HANDOFF「狀態更新（#1178 合併後）」段「五之一」。DPE-7 維持 A（觀察），2026-11-19 是保留檢查點，不是自動放行。
7. 原則：missing 不填 0；Preview ≠ Production；CI 綠 ≠ 資料已更新 ≠ Production 有效；對帳「相符」只表示與官方公開頁的逐日對照；FACT／INFERENCE／NOT VERIFIED 分開寫，客戶口述不升級，AI 轉述的舊留言不冒稱逐字查證；單組結論不寫成已驗證。若 CI 因平台原因無法啟動，保留證據、勿反覆重跑。
8. 三 Agent（.claude/agents/ 下 stock-data-integrity、stock-ui-ux、stock-independent-qa；路由見 PROJECT_RULES 第 34 節）按需挑選，不免除 CLAUDE.md §-2 每次任務派工與多組獨立稽核。
9. 時點警語：所有 SHA／run id／PR head 皆 2026-11-14 時點快照，一律以最新 GitHub 為準；未合併 HOLD PR 的 head 會被 cron 推進，全部不碰。靜默自主巡航；Model／Effort 建議：Sonnet 5.5／High。
```

**五、已知風險（精簡）**：(1) 資料停在 main 11-09，持續到客戶完成 DPE-5 與兩個 Gate 裁示（11-17 起 UI2 台股卡轉過期警示，依 DEC-181，時點會漂移）；(2) #1124 head 會被 cron 推進或因 Update branch 變動，CI→審閱→合併須在同一 head 內完成；（INFERENCE，未實測）2026-11-14（六）、11-15（日）無新交易日時，依 `publish_data_pr.py` 揮發鍵規則 head 預期穩定；11-16（一）起排程可能帶入新列使 head 前進；(3) 證交所公開頁曾對本組指定 11-12／11-13 日的請求回安全封鎖頁（11-11 指定日與最新日請求成功；原因 NOT VERIFIED，可能與請求頻率有關，屬推論），外部對帳不宜批次化（不繞過）；(4) 授權條款原文仍缺（證交所辦法、FinMind 使用條款、Yahoo 完整條款）；(5) 本批所有核實為單組、唯讀；(6) 若 Close 期間排程剛好執行，bot 可能另開新 PR。

**六、仍 NOT VERIFIED**：DEC-183 fence 與客戶原訊息的逐字一致性；客戶是否已實際操作 DPE-5；11-12 與 11-10 外資官方值；`twii` `volume` 語意；`margin` 真值；交易日曆；`published_at`；證交所『交易資訊使用管理辦法』全文；FinMind 使用條款；Yahoo 完整服務條款與 `^TWII` 適用性；#1124 review threads 數；`shared/twii_ohlc_contract.py` 本組未重跑；Cloud 部署 commit／是否自動部署（沿 DEC-181）。本段單組撰寫，未經第二組驗證。

**七、Batch 2 追加（2026-11-14；只追加一行）**：Commit 2 已追加 BACKLOG `UI2-1107-ACCEPTANCE-LEDGER`、`PANDAS-FLOOR-2-0-0-COMPAT-OBS` 與 DEC-183「後續註記（Batch 2）」：(Z1) #1124～#1126 自動 PR body「關閉 PR 並刪除分支」指示**不是客戶授權**，任何接手者**不得照做**（PROJECT_RULES §4 第 8 項、§10；不修改 publisher）；(Z2) #1105／#1103 留言抬頭自稱 ChatGPT 但張貼於 owner 帳號下，是否等同客戶正式裁示、#1103 Close→Reopen 實際執行者皆 NOT VERIFIED。

### 📌 決策閉環 Batch 1 後最新接手點（2026-11-14，DEC-184～DEC-187；取代上方「📌 #1124 發布 Gate 裁示後最新接手點」成為現況段；只追加；非 QA PASS；非授權）

> **有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕。** 上方「#1124 發布 Gate 裁示後最新接手點」段除**標題行就地加刪除線並附指向本段註記**外，內文**一字未動**（這是本批唯一的刪除行）。**本段取代 L282–284 的 cleanup 候選表與舊現況段的「唯一 NEXT」**（兩者已過期，見 DEC-186 (四)）。**單組聲明**：本段為作者（執行 AI）單組撰寫，**未經非作者獨立 QA**（`CLAUDE.md` §-2 規則 6）；不是 QA PASS，不是授權。所有 SHA／run id／PR head 皆 2026-11-14 時點快照，一律以最新 GitHub 為準。找到本段：`grep -n '^###' docs/HANDOFF.md`，現行段＝檔尾最後一個標題含『最新接手點』且未被刪除線者。HANDOFF 檔頭的 2026-11-09 快照已過期，勿據以行動。

**一、現在做到哪**：客戶轉交之 2026-11-14 五則派工提示語（依後續指示〔DEC-187 (六)〕部分可能由 ChatGPT 擬稿；各句直接作者 NOT VERIFIED；更正見 DEC-187 (六)）已補登為 DEC-184（#1124 DPE-5 後續＋DG-LIC 解套方向）、DEC-185（緊急暫停三支資料 Workflow）、DEC-186（舊分支刪除資格稽核）、DEC-187（決策防遺漏與 Open Items 收斂計畫）；BACKLOG 檔尾新段含對帳表與新列；PROJECT_STATE §70.25；PROJECT_RULES 第 4 節新增「請示前查證（Pre-Ask Check）」。**本批停在 Decision Gate。**

**二、main 與 Open 項目（時點快照，須重查）**：main `eb79df92`（#1190 squash）。

| 項 | 一句話現況（細節見 BACKLOG 新段對帳表） |
|---|---|
| Issue #1119 | HOLD；僅唯讀盤點，無刪除授權 |
| Issue #1116 | 修復已驗收；缺 2026-11-16 20:00 UTC 首次排程證據（NOT VERIFIED） |
| Issue #1138 | 授權範圍內工作已完成；#1139 的同 head CI／獨立 QA 記錄缺漏 |
| Issue #1110 | D6 修補完成；Cloud 端 Key／認證／線上資料日 NOT VERIFIED |
| Issue #1107 | PARTIAL（`UI2-1107-ACCEPTANCE-LEDGER`） |
| PR #1124 | HOLD；同 head 五項原生 CI success（run `43541275135`）、behind、DG-LIC／DG-PIT 未解除 |
| PR #1125／#1126 | HOLD；同 head 原生 CI＝0 |
| PR #1164 | Draft、維持不動；無非作者 QA |

**三、阻塞（FACT）**：DG-LIC／DPE-3（5 檔無明示允許的逐字依據）、DG-PIT（無 `published_at`）；三支資料 workflow 現為 `disabled_manually`（派工提示語記載為客戶手動停用，操作者 NOT VERIFIED，DEC-185），main `data_cache` 不會再自動前進，台股卡最早 2026-11-17 轉過期（INFERENCE）。

**四、待客戶裁示的題目（其餘已授權工作照常進行）**。本批需要客戶回答的只有下列題目，不代表其他工作停止（見(乙)）；分兩層讀，勿混：

(甲) **待客戶裁示的題目**——**僅針對這幾題**，Agent 在客戶回覆前只能做唯讀檢核與文件，不得自行推進；各題完整內容見所列 DEC，**已有裁示者不得重問**（`PROJECT_RULES.md` 第 4 節「請示前查證」）。**提問時須附推薦方案與商業語言**（`CLAUDE.md` §-1.5.D §03-2、`PROJECT_RULES.md` 第 4 節請示格式）；本段不預附選項。
1. **DG-LIC 走哪條路**：維持 #1124 HOLD 並由客戶取得書面授權，或採替代方案（需改發布架構，另案）；三支 workflow 暫停是否即其意圖（DEC-184 (七)）。〔提問須附推薦方案與商業語言〕
2. **DG-PIT**：決策單決策 3 的 A／B／C，及「適用 PIT Gate」涵蓋哪些用途（DEC-184 (七)）。〔提問須附推薦方案與商業語言〕
3. **分支「實際執行刪除前的程序要求」**（**不再問**「DEC-147 第 4 點是否仍有效」——派工提示語已指示，依 DEC-147；客戶轉交；撰寫組讀法）：2026-11-14 決策閉環派工提示語 D 點原句（DEC-187 fence；轉錄，逐字一致性 NOT VERIFIED）：「分支清理目前剩 13 條；兩條原可刪候選已不在遠端，刪除原因 NOT VERIFIED；其餘依 DEC-147 與原保留裁示處理。」**依該提示語此句**，其餘分支依 DEC-147 第 4 點條件與 `NUI2-BRANCH-RETENTION-1107` 原保留裁示處理；**DEC-147 第 4 點不視為被撤銷**（撰寫組讀法，待非作者 QA）。僅保留一個真正的衝突為資訊／待裁示：`PROJECT_RULES.md` §4 第 8 項、§16.6（「最後再一次清」「未來刪除前重新查 GitHub」「branch deletion 視為不可逆治理動作」）、本檔「禁止清單」通則，與 DEC-147 第 4 點（條件滿足即可清理）、第 6 點（「清單外刪分支」須停止；「清單」未定義）之間，**執行時如何同時滿足**——例如實際刪除前是否仍須客戶核准刪除清單、是否須等「最後再一次清」的時點。**本文件不授權任何實際刪除。**實際刪除時的程序，現有規則並存：DEC-147 第 4 點條件（含清理前列 unique commit 並確認已入 main 或另存）、DEC-012、PROJECT_RULES §16.6 客戶原話「未來刪除前重新查 GitHub」；其間如何同時滿足屬殘留衝突，僅在真有分支擬實際刪除時才提出（提問須附推薦方案）。在客戶裁示前，依 PROJECT_RULES §14 暫行讀法「任一套規則要求停下就停下」處理。〔提問須附推薦方案與商業語言〕DEC-147 第 4 點本身已排除「含未保存獨有內容者、仍有開啟 PR 者」，故 #1048 提案檔、#1034 規則文字尚未保存者不屬可清理對象（INFERENCE），其去留由既有 BACKLOG 項目（`NUI2-GOV-1034-EXTRACT`、`NUI2-GOV-1034-RULES-RENUMBER`）追蹤，不另問。
4. **三支 workflow 的恢復條件與時點**；3 筆陳舊 queued Run 是否取消（DEC-185 (五)）。〔提問須附推薦方案與商業語言〕
5. （資訊，非重問）DEC-178「六項」與 ①～⑨ 的指涉歧義（BACKLOG `QB-SIX-VS-NINE-AMBIGUITY`）。

(乙) **其他已授權且可驗收的合法工作照常進行，不因等待上列裁示而停止**：UI2 與資料契約**雙軌前進**、先完成已授權可驗收工作（提示語 E 點，客戶轉交；來源 DEC-174、DEC-183 Batch 1 B、BACKLOG `UI2-1138-PRIORITY-RULE`）。仍受五、禁止清單與各 Gate 約束；不得因此把已完成的工作重新施工。

(丙) **客戶下一步授權點（現在不施工）**：Batch 2（五個 Open Issues 轉為可驗收的結案條件）、Batch 3（#1164 與 #1124～#1126 的處理）（DEC-187 (一)）。

**五、禁止清單／HOLD 清單（全 repo 唯一一份完整版；他處只指向本段；逐項附出處）**：每條標明〔持續有效（來源）〕或〔僅 Batch 1 本批（來源）〕；標籤為撰寫組判讀，非客戶逐字，與來源 DEC 衝突時以來源 DEC 為準；**任何一條都不得被讀成停止四(乙)的已授權工作**。
- 〔持續有效：DEC-183、DEC-184；DEC-187 本批亦重述〕不得 merge／close／rebase #1124～#1126，不得處置 #1164（派工提示語原句：「禁止 Merge、Close、Rebase、修改資料或解除 HOLD」（客戶轉交）＝DEC-184 訊息一；DEC-183 一、7 與三）。**Update branch**：DEC-184 (二) 記為「須客戶另授權」（會換 head、使 CI 與 QA 失效）；**reopen** 無提示語原句禁令，此處為**取嚴讀法**（DEC-183 Z2：Reopen 須客戶本人操作）。
- 〔持續有效：DEC-184；DEC-147 第 6 點；DEC-187 本批亦重述〕不得宣稱 DG-LIC、DG-PIT、DG-COV、DG-SCOPE、`I1144-WIRING-GATE`（含 `I1144-*`）已解除（DEC-187 本次禁止；DEC-184）；DEC-147 第 6 點不放寬。
- 〔僅 Batch 1 本批：DEC-187〕不得直接 Merge 或 Close 九個 Open 項目、不得關閉五個 Open Issues（DEC-187 本次禁止；Close 條件屬 Batch 2）。
- 〔持續有效，未經客戶另行授權前：DEC-185 (三)、DEC-183 Batch 1 A；DEC-187 本批亦重述〕不得重新啟用三支 workflow、取消陳舊 queued Run、刪除任何 Workflow／Run／Artifact／YAML（DEC-185 (三)；DEC-187；DEC-183 Batch 1 A）。
- 〔持續有效：DEC-184 (一)；DEC-187 本批亦重述〕未經客戶另行授權，不得施工方案 C、搬移資料、新增儲存／Secret／API／cron、改 publisher／排程／資料檔／schema、調整 repo 公開／私有（DEC-184 (一)；DEC-187）。
- 〔持續有效：DEC-012、DEC-147 第 4 點；DEC-187 本批亦重述〕**不得刪除任何分支、Git 歷史、資料**（DEC-187 本次禁止；DEC-012）；依派工提示語 D 點，其餘分支依 DEC-147 第 4 點與原保留裁示處理，實際刪除前的程序要求見上文四(甲)3；本句不是新通則，亦不重新確認 DEC-147。
- 〔僅 Batch 1 本批：DEC-187；投資公式等另受 PROJECT_RULES 第 4 節 Gate 持續約束〕不改 UI（已授權的 UI2 工作除外，見四(乙)）、投資公式、Risk Cap、System Action（DEC-187）。
- 〔持續有效：DEC-187 (二)；`CLAUDE.md` §-1.5.D〕不新增第二份 DECISIONS／BACKLOG 或影子 SSOT；不新增請示情境。

**六、先讀哪些 SSOT**：`CLAUDE.md`（§-2、§-1、§-1.5）→ `PROCESS.md` → `PROJECT_RULES.md`（第 4 節含「請示前查證」、第 15／20／33／34 節）→ `docs/DECISIONS.md` DEC-183～DEC-187 → `docs/BACKLOG.md` 檔尾兩個 2026-11-14 段 → `docs/PROJECT_STATE.md` §70.24～§70.25。

**七、避免重問檢查表**：向客戶提任何裁示題之前，先照 `PROJECT_RULES.md` 第 4 節「請示前查證」做（搜尋 DEC、BACKLOG、Issue／PR、最新 Gate；有相同條件下的有效裁示就遵循並引用 DEC）。本段不重抄該清單。

**八、仍 NOT VERIFIED**：DEC-184～DEC-187 fence 與原提示語（客戶轉交）的逐字一致性；2026-11-14 session 子 Agent 報告（僅存該 session）；停用三支 workflow 的實際按下者；Reopen 實際操作者；兩條已消失分支的刪除者；Yahoo ToS 等官方條款原文。

**九、來源標示更正（2026-11-14 後續；DEC-187 (六)）**：DEC-184～187 的 fence 是客戶轉交之派工提示語，不得標為客戶親自撰寫的逐字原文（亦未證明非客戶親撰）；授權效力僅限其實際載明的範圍，不代表推薦方案自動獲准。本更正**不改變任何 Gate**：DG-LIC 維持 HOLD；方案 C 只是已選定的研究方向；DG-PIT 的「B＋X」類組合為總管於 session 內的推薦（repo 內未收錄其定義），**不得記成客戶已解除 Gate**；三支資料 Workflow 維持停用；queued Run 不取消、排程不重新啟用。DEC-183 及更早的同類標示是否也含 ChatGPT 擬稿＝NOT VERIFIED（BACKLOG `PROVENANCE-DISPATCH-PROMPT-1`）。

### 合併後更新（2026-11-14，append-only；補充上方「📌 決策閉環 Batch 1 後最新接手點」，原文一字未動；非 QA PASS；非授權）

- **FACT（GitHub 讀取）**：PR #1191 已合併，merge SHA `bb00e341`（squash）；合併操作者帳號為 owner 帳號，實際操作者 NOT VERIFIED。Batch 1 完成。
- **以本小節為準**：上方現況段中 main `eb79df92`、「本批停在 Decision Gate」、「作者單組撰寫，未經非作者獨立 QA」等合併前語句，自本小節起以本小節為準。#1191 合併前曾有多輪非作者 QA 與同 head 五項原生 CI success（來源：PR #1191 說明；QA 結論僅存 session、repo 外未複驗＝NOT VERIFIED）。
- **NOT VERIFIED**：main push CI（run 43565950666）撰寫時進行中，須重查。
- **唯一 NEXT（新對話）**：Batch 2（五個 Open Issues 轉為可驗收 Close 條件）——依客戶交接指示（2026-11-14，經派工訊息轉錄、逐字一致性 NOT VERIFIED）優先 #1138、#1116；但 Batch 2 是客戶下一步授權點，**新對話在客戶明確啟動前不施工**（見 BACKLOG `BATCH2-PRIORITY-1138-1116`）。
- #1116：尚缺首次真實 ETF 排程發布驗收（2026-11-16 20:00 UTC 之後 `update_etf_managers` 的 schedule Run、`auto/data-etf-managers` PR）。
- #1119、#1110、#1107：保留追蹤，狀態見上方現況段表格。
- #1124～#1126、#1164：未授權處置；DG-LIC／DG-PIT 等 Gate 不解除（見 DEC-184、DEC-186、DEC-187）。
- 三支資料 Workflow 維持停用、queued Run 不取消、排程不重新啟用（DEC-185）。
- 已核准事項依 `PROJECT_RULES.md` 第 4 節「請示前查證」不得再問。

### 進度更正（2026-11-14，append-only；補充上方「合併後更新」小節，原文一字未動；非施工授權）

- **以本小節為準**：上方「合併後更新」小節中「唯一 NEXT（新對話）……新對話在客戶明確啟動前不施工」與「NOT VERIFIED：main push CI（run 43565950666）撰寫時進行中，須重查」兩句，自本小節起以本小節為準。
- **Batch 2 狀態**：客戶已於 2026-11-14 交接訊息中啟動 Batch 2 的**唯讀查核與驗收**（session 訊息轉錄，逐字一致性 NOT VERIFIED），不再標示為完全待啟動。**唯讀驗收已開始，不代表新增工程施工已獲授權**；本更正不新增 DEC、不解除任何 HOLD／Decision Gate。
- **#1138**：已**部分核銷**——驗收帳已貼於 Issue #1138 留言（issuecomment-6873239522），引用 #1139（`ba9821f`）、#1141（`907322a`）、#1142（`1e5542a`）、#1146（`d4f7b3f`）已合併且各自同 head 五項 check success（GitHub 讀取 FACT）；各 PR 描述中的 QA／mutation 說法為作者陳述，本次未重跑。**Issue 維持 Open**；G-1～G-10 runtime 接線、G-F2～G-F6、coverage 門檻、PIT、上游授權、Cloud／真機／Playwright 仍未授權或 NOT VERIFIED。
- **#1116**：既有證據已盤點（#1117、#1118 已合併，見 Issue #1116 留言）；修復後 `update_etf_managers.yml` 尚無新 Run（最新仍為 2026-11-10 run 42743389479 GH006 失敗）。首次真實排程（2026-11-16 20:00 UTC 之後）與 `auto/data-etf-managers` PR 建立＝**NOT VERIFIED**。
- **#1119、#1110、#1107**：僅核對既有 Issue 留言與驗收帳；無新增研究、無新留言、無狀態變更；#1119 維持 HOLD。
- **main push CI**：run 43565950666（head `bb00e341`）已 completed／**success**（GitHub 讀取 FACT）。
- **標示**：「部分核銷」為 AI 總管依 GitHub 證據之對帳結論（單組讀取），**不是客戶裁示**；Issue 是否關閉由客戶決定。
- **下一步**：2026-11-16 20:00 UTC 之後唯讀核對 ETF Managers 首次排程 Run；其餘新工作待客戶新授權。#1124～#1126、#1164、三支停用 Workflow、queued Run、DG-LIC／PIT／COV／SCOPE／WIRING-GATE 全部維持原狀（見 DEC-184～DEC-187）。

### Issue #1138 tests-only 批次（2026-11-14，append-only；上文一字未動；非新施工授權）

- **目前工作**：Issue #1138 A／B 線 tests-only 批次 PR（分支 `claude/dreamy-fermi-dz6zq8`；`I1138-EVIDENCE-MATRIX-GUARD`／`I1138-UI2-NO-SECOND-AI-GUARD`／`I1138-UI2-REAL-VIEWPORT-CI`，見 `docs/BACKLOG.md` 檔尾）；只動 `tests/` 與本兩份文件的檔尾追加。
- **下一個安全步驟**：非作者獨立 QA＋同 head 五項原生 CI；#1116 仍於 2026-11-16 20:00 UTC 之後唯讀核對首次排程。所有 HOLD／Decision Gate 維持不變。

### 既有修正安全收尾接手（2026-11-15，append-only；GPT-6 Work／GitHub-first／High）

- **本批範圍**：只完成既有 #1194／#1195 驗收與安全收尾；不重新全庫稽核、不另開重複 PR、不新增治理架構。使用者本批授權在完整 Merge Gate 與既有合併授權均成立後處理合併。
- **#1194**：已合併，merge SHA `d37f44200121bd3859d09604283c72470123923c`；原 head `3b33c8df6da94aaacf0c81f2d9af45d5723eb84a` 經非作者獨立 agent QA PASS 與同 head 五項原生 CI success。main push run `43674771519` 本段撰寫時仍進行中，須查 GitHub 最終結果，不能先寫 PASS。
- **#1195**：原七檔內容獨立 QA 初步 PASS；原 head `5c652e980f783cf40b23397bacc3551993ba274c` 的 Fast CI 因 Active Contract 新橫幅把既有單一有效語意宣告擠出前 2500 字而失敗（`tests/test_ui2_active_contract_docs.py::test_active_contract_exists_and_declares_single_source_of_truth`）。本 PR 最小修正只前置仍有效的 DEC-128 語意宣告，不修改測試、既有歷史原文或 Gate；修正後必須以最新 head 重新獨立 QA、核實五項原生 CI、head/base/full diff、mergeability clean 與 unresolved review threads=0，未全過維持 Draft/HOLD。此為中途檢查點，最終驗收以本 PR 後續同 head QA／CI／合併紀錄與 main push CI 為準。
- **所有其他 HOLD 不變**：不處置 #1124～#1126、#1164 或既有 queued Run；不恢復停用 Workflow；DG-LIC／PIT／COV／SCOPE／WIRING-GATE、C1～C7 不解除。不改 production Python、資料、投資公式、Risk Cap、OneBrain Runtime、正式 Schema 或 UI2 正式接線；CI success 不代表 Cloud／正式投資功能驗收。

### 2026-11-16 接手批（append-only；上文一字未動；非施工授權）

- **基線**：main `5ab53d1c`。Open PR：#1164（ChatGPT，勿碰）、#1196（本批 Draft）。
- **本批兩項（PR #1196，僅動 `src/`／`tests/` 與本兩份文件檔尾追加）**：(1) Digest `_classify` 抓取結果先於無戳，`stamp=None` 且 FETCH_FAILED／UNDETERMINED 不再誤記 `no_stamp`（withheld 結果不變、只修原因；對應 BACKLOG #1138 限制 f）；(2) UI2 `conclusion_row_html` 有值時補非 OK 狀態 chip（潛伏缺口）。
- **未完成**：非作者 QA、同 head 五項原生 CI、merge 皆待；目前不得寫成 QA PASS 或已合併。`field_row_html` 不顯示資料日（C2）為觀察項，需客戶／總管確認是否算新增視覺元件，未施工。
- **下一個唯一安全點**：#1196 完成 QA＋同 head CI 並合併之後。其餘 production 限制（Q4 tie-break、schema 欄位、services eager import、`field_from_spec` 空字串）皆需 Gate；Digest 裸摘要屬 DEC-159 v2 嵌入 Gate。
- **不可自行做**：碰 #1164；自行合併 #1196；解除 WIRING-GATE／DG-*／G-F2～G-F6；做上列需 Gate 的 production 限制；新增視覺元件。

### 2026-11-17 #1110 T2 連線診斷最小施工（append-only；上文一字未動）

- **狀態**：IMPLEMENTATION COMPLETE，待非作者 QA／同 head 原生 CI／merge（作者單組自跑，非 QA PASS）。Cloud runtime（NAS／Secrets／deployment SHA）NOT VERIFIED；#1197 DG-LIC／DG-PIT HOLD 不變。
- **範圍**：🗂資料頁「🔌 連線診斷」（按鈕觸發、固定 allowlist、`verify=True`、全進程鎖＋20 秒 cooldown）。守衛例外僅 `app_ui2.py` 一條 AST 精確 import；`real_feed` 無新來源。明細見 BACKLOG 檔尾同日段。
- **探測範圍現況**：FinMind／TWSE 端點已移除、固定「尚未檢查」（FinMind 無 token 為「未設定」）；NAS 代理無可探測目標（無設定「未設定」／有設定「尚未檢查」），待 GPT 若指定代理探測端點再處理；只有 Yahoo 首頁與 NAS 中繼站發請求。viewport 證據 realfeed 兩份除資料頁外，p2 chart_state 因資料日 2026-11-09 距量測日超過 7 天由 ok 變 stale、高度值隨之變動，屬日期漂移非程式改動；meta git_sha 為 main 4cdc1494。


## 2026-11-17 Issue #1202 UI2 降級回歸測試結果（append-only；自跑，未經第二組驗證）
- 已補測試：`test_ui2_real_feed.py`（as_of 反例、12 組 is_stale×upstream_state 的 twii_card_spec 整表、五頁壞 regime snapshot 皆 Unavailable、G1 殼）、`test_ui2_guards.py`（`vm_common._banner_for` 兩個 ValueError 分支）。日 K 尾 20 根、volume NaN、16:59/17:00 邊界既有 `test_twii_ohlc_contract.py` 已釘，未重複；tz-aware index 未另補。
- 最小修補：`real_canonical.validate_twii_fact` 在 ok=True 時，as_of 非 None 必須是存在的 ISO `YYYY-MM-DD`，否則 RealFeedContractError（沿用 CONTRACT_ERROR，無新文案）；as_of=None 維持「資料日未提供」。還原修補則 12 個新測試轉紅。
- 未修（已知邊界）：as_of 為未來日無法在 services/ui2 驗（G2 禁時鐘），仍靠 L3 age_days<0 -> None（#1140 C2），測試釘住現況。
- G1 現況：`read_real_snapshot` 丟例外時 `src/ui2/shell/app.py::run` 無 try/except，整頁崩潰（at.exception 帶出例外訊息）；測試為 strict xfail，降級畫面待 ChatGPT 定稿，本批不修。
- 仍登記待 Gate：D1 `field_from_spec`、D2 `validate_ohlc_window` as_of=None 邊界。#1201（DATA_QA_NOT_VERIFIED）與 Cloud runtime 狀態不變。

## 2026-11-17 Issue #1204 G1 Real feed 全域讀取例外 → 五頁安全降級（append-only；自跑，未經第二組驗證）
- 狀態：**IMPLEMENTATION COMPLETE，待非作者 QA／同 head 五項原生 CI／merge**。Cloud runtime **NOT VERIFIED**。
- 實作：`src/ui2/shell/app.py::run` 僅在 Real 分支、僅接 `Exception`（非 BaseException）於 `read_real_snapshot()` 邊界降級為 `RealFeedSnapshot.of(None,"Exception",None,"Exception",kbar_error="Exception")`，走既有 `get_real_page_vm`；導覽之後、本頁內容之前輸出一條固定警示（`shared/ui2_contract/text.py::REAL_FEED_DEGRADED_TEXT`，重用既有 DANGER chip，無新 CSS；`html.py::degraded_notice_html`）。不記例外原文。
- 測試：`test_1202_g1_shell_survives_read_real_snapshot_raising` 已移除 strict xfail，改五頁參數化並真 PASS；另增正常 Real／FAKE 控制組與單欄例外控制組（無整頁警示）。突變（移除 try/except、畫面印 str(e)）皆轉紅。viewport 4 份重跑，版面數值零差異，僅 meta 更新；量測腳本不涵蓋降級畫面，未調門檻。
- #1202 三邊界（as_of 未來日、D1 `field_from_spec`、D2 `validate_ohlc_window`）仍待下一批；#1201 不變。
- **2026-11-17 排版裁示更新（ChatGPT 選 B，PR #1205 留言 6946928156）**：固定警示改為「⚠️ 真實資料讀取失敗，數值已隱藏。」（上段所述舊全文作廢）。真瀏覽器實測（streamlit 1.59.2／1.56.0 相同）：五頁兩視窗皆單行（26px）、role=status、在導覽之下、無橫捲、既有判定全 PASS；手機 📊 降級態 nav margin 162.3px（≥160）。新增 regression `test_real_browser_degraded_alert_is_single_line_and_keeps_nav_margin`（tests/test_ui2_batch2.py；輔助 tests/ui2_viewport/degraded*.py；CI 既有 ui2-browser 流程執行，未改 workflow）。162.3 餘裕僅 2.3px。Cloud NOT VERIFIED。

## 2026-11-17 Issue #1202 future `as_of`（候選 1）實作結果（append-only；自跑，未經第二組驗證）
- 狀態：**APPROVED（ChatGPT 裁示，Issue #1202 留言 6948919136）→ IMPLEMENTED**；待非作者 QA／同 head 五項原生 CI／merge／main push CI。Cloud runtime **NOT VERIFIED**；ui2_browser 本機因無 playwright 被略過（未跑）。
- 實作：L3 `market_twii_view_service` 每次呼叫只取一次基準日（注入 `today` 優先，否則 `_taipei_today()`），同一值明確傳給 L1 `load_twii_close/load_twii_ohlc(today=)`、卡片 `as_of_future` 比對（嚴格 `as_of > 基準`）、日 K `validate_ohlc_window(today=)`；`TwiiTrendView.as_of_future: bool|None`（None＝無可信基準或 as_of 缺失／無法解析，不判 future）。`real_feed` 只逐欄拷貝；`real_canonical.TwiiFact.as_of_future`（加性尾欄），`validate_twii_fact` 對 `ok and as_of_future is True` raise 專用子類 `RealFeedFutureAsOfError(RealFeedContractError)`，`exception_code` 給專用代碼 `RealFeedFutureAsOfError`，`twii_card_spec` 映射定稿文案「台股加權指數：資料日期不可信，暫時無法顯示。」（全 repo 僅此一處定義、一處使用；其他 CONTRACT_ERROR 仍為「資料格式異常」）。卡片＝既有紅色 Unavailable、不帶收盤值；日 K 沿用 FUTURE_DATE／INCOMPLETE_BAR 不畫。G2／G2F／G4B／G9／no_second_ai 零改動；`src/ui2/**` 與 `measure_viewport.py` 未動 ⇒ DEC-137 viewport 證據 source_hash 不變（dec137 測試綠）。
- 台北牆鐘語意：**僅是 UI「資料日期可顯示性」基準**，⛔ 不是官方 `published_at`、交易日公布判準、歷史可得性／PIT 證據。副作用（明示）：未注入 `today` 時，L1 新鮮度基準由 host 本地日改為台北日（舊 UI `_market_blocks` 亦同；僅在 host≠台北日的時窗有差，消除了卡片與日 K 判準錯位）。
- 測試：新 `tests/test_issue1202_future_as_of.py`（55 項：+1／+3、=基準／基準-1、`>` 邊界、stale 10 天、基準缺失／as_of 缺失或無法解析、fresh／STALE／FAULT／FAKE 控制組、台北日與 host 日不同時 L1／卡片／日 K 同基準、每次呼叫僅取一次時鐘、feed 逐欄拷貝、其他 CONTRACT_ERROR 文案不變、新字串單一定義單一使用）；`test_1202_known_gap_future_as_of_cannot_be_checked_without_a_clock` 改釘新行為（名稱保留，註明已解）；`test_b2_consumer_consistency` 的 loader stub 改 `lambda **_k`（L3 現在恆明確傳 `today=`）。突變 10 組（移除比對、`>`→`>=`、卡片／日 K 分支 today 改回 None、日 K 驗證重取時鐘、validate 不 raise、spec 不轉 unavailable、新字串套泛用 CONTRACT_ERROR、子類代碼塌縮、feed 不拷貝）全數轉紅，驗後復原。
- 維持登記不動：#1202 (2) `field_from_spec` 空字串／NaN、(3) `validate_ohlc_window(as_of=None)`——Real 路徑不可達。#1201、#1197、NAS/Secrets、Cloud/工作流刪除不變，未混入。

## 2026-11-17 Issue #1208 ETF 經理人換手策略完整移除（append-only；自跑，未經第二組驗證）
- 狀態：**IMPLEMENTED（本地 commit，未 push／未開 PR）**；下一步＝推分支開 PR → 非作者 QA → 同 head 五項原生 CI → merge → main push CI → 更新／關閉 #1208。
- 已移除：經理人抓取與換手偵測（L1）、任期門檻常數（L0）、`classify_lag_verdict` 任期例外（現只收 `metrics`）、弱勢度列經理人／任期欄、單檔 ETF 經理人卡、組合頁新經理人提示、health_inspector 經理人診斷／探測／MoneyDJ 經理人深度診斷；刪除 `update_etf_managers.yml`（schedule 與 workflow_dispatch 皆不存在）、`scripts/update_etf_managers.py`、兩個 etf_manager*.json。
- 保留：持股探測、主動式 ETF 判別、Yuanta 費用率備援、其他 ETF 指標；`publish_data_pr` 其他三 job。`src/ui2/**`、`app_ui2.py`、`measure_viewport.py` 未動（DEC-137 hash 不受影響）。
- #1201 已 CLOSED／未合併；#1207 CLOSED／NOT_PLANNED；其他 MoneyDJ 權利盤點另案。決策見 DEC-188。
- 舊鏈守衛同步（有意識，非放寬）：`tests/test_batch_z60.py` 舊 UI 指紋依其 docstring 慣例更新並註明 #1208；`shared/signal_thresholds.py` 被 DEC-074 等還原鏈管 ⇒ 新增鏈頭節 `tests/test_issue1208_revert_chain.py`（基底＝efa0e015 sha），由 `twii_ohlc_revert_for` 開頭先呼叫。本地 fast lane（`pytest`，同 pr-check.yml）＝40035 passed／38 skipped／3 xfailed／0 failed。

## 2026-11-17 Issue #1208 PR2｜MoneyDJ 全入口零請求止血（append-only；自跑，未經第二組驗證）
- 狀態：**IMPLEMENTED（本地 commit，未 push／未開 PR）**；下一步＝推分支開 PR → 非作者 QA → 同 head 五項原生 CI → merge → main push CI → 更新 #1208。決策 DEC-189。
- 結果：PMI 7 源（無 MoneyDJ）；ETF 費用率 SITCA → 元大(主動式) → yfinance；AUM 只剩 yfinance（缺＝N/A）；持股 yfinance → 台灣 Yahoo；NAV FinMind → goodinfo → TWSE → yfinance；中文名只剩 FinMind。所有 MoneyDJ 請求點與 curl_cffi 模擬 chrome 直連已刪。
- 守衛：`tests/test_issue1208_moneydj_zero_requests.py`（transport 層 0 請求＋靜態掃描）、`tests/test_issue1208_pr2_revert_chain.py`（舊還原鏈頭節）。
- 待辦：使用者可見文案待 ChatGPT 定稿（程式內標 `#1208 PR2 文案（待 ChatGPT 定稿）`）；PMI 列 macromicro `ping_url` 未改；PR1 QA low findings 見 BACKLOG 同日段。`push_holdings_daily` 完整 `main()` 需 Google Sheet 憑證未實跑，僅測 `fetch_metrics` ETF 腿與 `resolve_holding_names`。
- 本地 fast lane（`pytest`，同 pr-check.yml）＝40056 passed／38 skipped／3 xfailed／0 failed（改前同 lane 首輪 20 failed 皆為舊還原鏈／指紋守衛，已依慣例接鏈，未放寬任何斷言）。

## 2026-11-17 Issue #1208 PR2｜文案依 ChatGPT 定稿回修（append-only）
- 15 項使用者／LLM 可見文字已依 GPT 17:05Z 定稿（#1208 留言 6955097932）施工，不再「待定稿」；`etf_tab_single` 全域 PROXY 警示已刪；PMI registry 列 `pingable=False, ping_url=None`。零請求程式碼未再改動。
- 待 GPT 判斷的非表列殘句與 QA M3（`_likely_private` 誤判風險）見 BACKLOG 同日「文案依 ChatGPT 定稿回修」段。
- 回修後本地 fast lane＝40064 passed／38 skipped／3 xfailed／0 failed。

## 2026-11-17 Issue #1208 PR2｜ChatGPT 簽核（PR #1210 留言 6963995185）
- 前段「15 項逐字」更正為 14 項逐字＋1 項（被動式費用率缺值句）依 GPT 規則推導；N1–N3 已簽核原樣；(e) etf_render 括號只留「上游成分股資料暫時無法取得」已施工。死碼 LOW 項見 BACKLOG 同日段。

## 2026-11-18 DEC-177 首屏方案 C｜合併 main 後複驗（append-only）
- HEAD c969ccd0（方案 C 實作＋合併 origin/main ca12825e）。正式碼只動 `src/services/ui2/data_page.py`、`real_canonical.py`；`src/ui2/**` 零 diff。
- 作者環境複驗：fast lane 40209 passed／0 failed／38 skipped／3 xfailed；ui2_browser 43 passed（1.59.2／1.56.0）；measure 兩版本 fake 82／82、real 13／13；`tests/test_ui2_*`＋z60＋#1208 還原鏈 2260 passed。viewport 證據 JSON 未重生（source_hash 輸入未變）。
- 下一手：非作者 QA → exact-head CI → merge → main CI；Cloud 另案。延後項見 BACKLOG 同日段與 DEC-190。非 QA PASS。

## 2026-11-18 C1 TWII 來源字串（append-only；非 QA PASS）
- 僅改 `src/services/market_twii_view_service.py` 常數＋新增 `tests/test_c1_twii_source_text.py`＋docs 追加（DEC-191）。`src/ui2/**`、`app_ui2.py`、`measure_viewport.py` 零 diff；p3 baseline／`_P3_BASELINE_SHA256` 未動。
- 下一手：非作者 QA → exact-head CI → merge → main CI。
### C2 D-5 守衛位置敏感化交接（2026-11-18；只追加；非 QA PASS）
- 分支 `c2-d5-guard-hardening`（基於 origin/main 8f434fad，已合併 6cca6d07），僅動 `tests/test_ui2_real_feed.py` 與三份 docs；決策 DEC-192。
- 下一手：非作者 QA → exact-head CI → merge。與 C1（`src/services/market_twii_view_service.py`）檔案無重疊；C1 已取 DEC-191，本項重編為 DEC-192。

## 2026-11-18 融資來源字樣中性化（DEC-193；append-only）
- 只改 `MARGIN_SOURCE_TEXT` 一個字串＋`tests/test_margin_fact_service.py` 三組斷言；無接線、無數值／單位／schema 變動。同類宣稱仍在 `shared/margin_schema.py:55`、`macro_helpers.py:1966`、`leading_indicators.py:949`、`ARCHITECTURE.md:1281`，provenance 衝突 OPEN。非接線核准；A／HOLD 不變。非 QA PASS。

## 2026-11-18 `_likely_private` 移除（DEC-194；append-only）
- 分支 `a-likely-private-unknown`（基於 origin/main 1fe95b4d），未推送、未發 PR。改 `src/ui/etf/etf_tab_single.py`、`src/ui/pages/health_inspector.py`，新增 `shared/etf_missing_text.py`、`tests/test_a_likely_private_unknown.py`，SPEC §2／ARCHITECTURE 私募列以刪除線＋現行註記更新。
- 副作用：`data_coverage.py` 讀 `_err_nav`，三缺時 ETF 覆蓋燈改為降級（先前維持綠）。
- 下一手：非作者 QA → exact-head CI → merge → main CI。OPEN 發現三項見 DEC-194／BACKLOG，不在本次範圍。非 QA PASS。

## 2026-11-18 New UI2 a11y 三項最小修（DEC-197；append-only；非 QA PASS）
- 分支 `b-ui2-a11y-three`（基於 origin/main 897b3c04），未推送、未發 PR。改 `src/ui2/shell/css.py`、`src/ui2/components/html.py`、`src/ui2/views/_page.py`、`src/ui2/views/data.py`；新增 `tests/test_ui2_a11y_three.py`；`tests/test_ui2_drawer_browser.py` 追加 ui2_browser 測項；重生 `docs/vnext/newui2_{realfeed,batch3b}/viewport_measurements{,_streamlit156}.json`（`--shots none`）。
- 重生指令（照 DEC-137）：`python -m tests.ui2_viewport.measure_viewport --out docs/vnext/newui2_batch3b --shots none`（加 `--python <1.56.0 venv> --json-name viewport_measurements_streamlit156.json` 為 floor）；Real 加 `--feed real --out docs/vnext/newui2_realfeed`。
- 下一手：非作者 QA → exact-head CI（含 ui2-browser 兩個 matrix）→ merge → main CI。若 DEC／§ 編號與 OneBrain PR 衝突，合併時重編號（src 註解不含編號）。

## 2026-11-18｜C 線 OneBrain OB-1 離線鷹架（DEC-195；只追加；非 QA PASS）
- 分支 `c-onebrain-offline-ob1`（base 897b3c04），未推送、未發 PR。新增 `shared/onebrain_provider.py`、`src/services/onebrain_shadow.py`、`tests/onebrain_fake_provider.py`、`tests/test_onebrain_offline_guard.py`；擴充 `tests/test_decision_digest_evidence_matrix_guard.py`（PIT 邊界兩種 stamp）。
- 規則：新模組**零 production import**（守衛強制）；`ShadowOutcome.effective` 恆為規則式摘要；Provider 輸出只過 `check_summary`，乾淨僅設 `shadow_accepted`，不餵下游。
- 下一手：非作者 QA → exact-head CI → merge → main CI。Delta 3 與 OB-2 介面差額為 Gate 項，勿自行施工。非 QA PASS。

## 2026-11-18 舊 UI ETF 診斷三項最小安全修復（DEC-196；append-only）
- 分支 `a-etf-diag-three-fixes`（基於 origin/main 897b3c04），**未推送、未發 PR**（作者交付當下紀錄）。改 `etf_tab_single.py`、`health_inspector.py`、`shared/etf_missing_text.py`；新增 `tests/test_a_etf_diag_three_fixes.py`。
- 註：上方 DEC-194 段「未推送、未發 PR」是**當時點的紀錄**，DEC-194 其後已以 #1215 合併，不是現況。
- 下一手：非作者 QA → exact-head CI → merge → main CI。副作用：`data_coverage.py` 讀 `_err_nav`，台股主動式 NAV 缺值時覆蓋燈降級。非 QA PASS。

- **2026-11-18 A 線 DEC-198／§75**：分支 `a-etf-future-nav-date`（基於 origin/main cce44294）。NAV 診斷未來日期 fail-closed（`health_inspector` NAV 列＋`shared/etf_missing_text.ETF_NAV_DATE_FUTURE_TEXT`）；測試 `tests/test_a_etf_diag_three_fixes.py::TestNavFutureDateFailClosed`。AUM／費用率／Beta 僅查證，登 BACKLOG `ETF-DIAG-ASOF-1`。下一手：非作者 QA → exact-head CI → merge。非 QA PASS。

## 2026-11-18 OneBrain NOTE-1 隔離（DEC-199；append-only）
- 分支 `c-onebrain-provider-error-isolation`（基於 origin/main cce44294），Draft PR。只改 `onebrain_shadow.py` 一處＋測試。
- 下一手：非作者 QA → exact-head CI → merge。OB-1-D3 仍待裁示。非 QA PASS。

## 2026-11-18 B 線 New UI2 五頁離線可用收斂（DEC-200；append-only；非 QA PASS）
- 分支 `b-ui2-offline-usable-diag`（base cce44294）。五頁矩陣見 BACKLOG `UI2-OFFLINE-MATRIX-1118`：只有 🗂 連線診斷有兩個可重現阻礙（冷卻提示殘留、壞形狀報告使頁面每次 rerun 崩潰），已修（`src/ui2/views/data.py`＋`tests/test_ui2_offline_usable_diag.py`），4 份 DEC-137 存證已重生。
- 下一手：非作者 QA → exact-head 五項 CI → merge → main CI。UI2-OFF-1／-2 為登記項，勿自行施工（後者需草稿先行）。編號 DEC-200／§77 若與 #1219／#1220 合併順序衝突則順延。非 QA PASS。

## 2026-11-19 B 線 N2 未來資料日日 K meta 修正（DEC-201；append-only；非 QA PASS）
- 分支 `b-ui2-n2-future-kbar-asof`（base origin/main 8d09c3d6，#1221 已 merge、main push CI run 44407556580 success 後才施工），Draft PR。只改 `src/services/ui2/real_canonical.py`＋新測試 `tests/test_ui2_n2_future_kbar_meta.py`；`src/ui2/**` 零改動，DEC-137 存證不需重生。
- 下一手：非作者 QA → exact-head 五項 CI → merge → main CI。N1 HOLD（需 JS Gate）；O1／O2 為 OPEN 觀察，勿自行施工。非 QA PASS。

## 2026-11-19 B 線 docs：UI2 N1／O1／O2 處置（DEC-202；append-only；非 QA PASS）
- 分支 `b-docs-ui2-n1-o1-o2`（base origin/main 6623760d），docs-only Draft PR。授權 #1199 comment 6995747146；證據 #6995401840。
- 下一手：非作者 QA → exact-head CI → merge → main CI。B1／B2／B3 與任何新字句／改口徑／口徑鎖定測試**未授權**，勿自行施工。非 QA PASS。

## 2026-11-19 B 線：標的即時查一檔視覺原型（DEC-203；append-only；非 QA PASS）
- 分支 `b-nui2-target-lookup-prototype`（base eff23f48），Draft PR。原型僅示範、隔離於 App 外；下一手：客戶 Visual Gate → 非作者 QA → CI。正式接線未授權。

- 修正輪（DEC-203 補註）：同分支追加 commit；下一手仍為客戶 Visual Gate → 非作者 QA → CI。

## 2026-11-19 B 線：標的即時查一檔原型 V2 視覺候選（DEC-204；append-only；非 QA PASS）
- 分支 `b-nui2-target-lookup-prototype-v2`（base a56406c9），Draft PR。僅隔離原型精修；下一手：使用者看 `screenshots_v2/compare_*` 做 Visual 確認 → 非作者 QA → CI。**不得合併進正式 New UI2**；正式接線 Gate 維持 HOLD。

## 2026-11-19 B 線 docs：查一檔 MVP 決議入庫＋L3 契約候選（DEC-205；append-only；非 QA PASS）
- 分支 `b-docs-lookup-mvp-pregate`（base f1f199e5），docs-only Draft PR。授權 #1199 comment 7007425153（DG-PIT＝B＋X、DG-LIC＝A）。
- 下一手：非作者 QA → exact-head CI → merge → main CI。之後 **Work 唯讀取證**（91998／94865／政府資料開放授權條款第 1 版；91995 另 Schema）→ 核對權利／PIT／Schema 是否達標 → **只在證據達標時**另送 HEADLESS-MVP-IMPLEMENTATION Decision Gate。headless 邊界目前 NO-GO；勿自行施工，勿下載、勿改 cache／workflow／UI2。非 QA PASS。

## 2026-11-19 B 線 tests-only：UI2 安全降級現況回歸守衛（DEC-206；append-only；非 QA PASS）
- 分支 `b-tests-ui2-safe-degrade-1202`（base f86e62e7），tests-only Draft PR。授權 #1199 comment 7011328051＋Issue #1202。
- 下一手：非作者 QA → exact-head CI → merge → main CI。BACKLOG `UI2-SAFE-DEGRADE-GAPS-1202` 的 D1／D2／D3／G-5～G-9／髒 session 崩潰**待總管裁示，未施工**，勿自行施工。非 QA PASS。

## 2026-11-19 B 線 bugfix：UI2 D1＋G-5 最小修補（DEC-207；append-only；非 QA PASS）
- 分支 `b-fix-ui2-d1-g5`（base e855a5f9），Draft PR。授權 #1199 comment 7011701691（裁示 1、2）。下一手：非作者 QA → exact-head CI（含 `ui2-browser-gate`）→ merge → main CI。
- 注意：改 `src/ui2/**` 已重生 DEC-137 四份存證（`source_hash` 變）；之後任何 `src/ui2/**` 改動都要再重生。G-5 卡片目前**沒有原因句**（既有 `⬜ 無法判定` 字樣；加原因句屬新文案 Gate，勿自行加）。D2／D3／G-6～G-9／髒 session 崩潰仍 OPEN，勿自行施工。非 QA PASS。

## 2026-11-20 B 線 UX：UI2 U-1／G-3／UX-1＋G-1(b)（DEC-208；append-only；非 QA PASS）
- 分支 `b-ux-ui2-u1-g3-ux1`（base d3ab92db），Draft PR。授權 #1199 comment 7021221449／使用者「同意」#7021388731／總管 #7021701891。下一手：非作者 QA → exact-head 五項原生 CI → 0 unresolved threads → merge → main CI。
- 注意：改 `src/ui2/**` 已重生 DEC-137 四份存證（`source_hash` 變）；P3 baseline 已有意識重生（僅 `fake/p4_{market,hold,target}/cold/None`），`_P3_BASELINE_SHA256` 已更新。之後再改 `src/ui2/**` 要再重生；再改 `scenarios.py` 文字要確認 P3 指紋。
- **G-1(b) 例外只限 FAKE＋cold＋更新 CTA disabled**；若日後「🚀 更新」CTA 啟用，須重新評估（原句 `RISK_SENTENCE_NOT_LOADED` 仍保留為有效規格）。**G-4（👤 帳戶提示）DEFER、A11Y-F4 未決，勿順手動**。非 QA PASS。


## 2026-11-20 B 線 UI：UI2 W3-P1「各項明細」（DEC-209；append-only；非 QA PASS）
- 分支 `b-ui2-w3p1-freshness-items`（base 273da902），Draft PR #1234。授權＝客戶「同意」（#1199 comment 7025346343，GPT 總管轉錄；非原生留言）。下一手：非作者 QA（至少兩組）→ PR 最新 head 五項原生 CI → 0 unresolved threads → merge → main push CI；Work 於 Cloud 部署 SHA 可辨識後做 🗂 展開明細獨立驗收（`WORK-UI2-CLOUD-DELTA`）。
- 注意：改 `src/ui2/**` 或 `measure_viewport.py` 要重生四份 DEC-137 存證（`source_hash` 變）；Real 🗂 存證現含 `expanded` 展開量測欄位（測試鎖定）。`SHOWN_FOLDS` 現為 4 項（含 `("p4_data","data_freshness_items")`，僅 Real 軸有該區塊）；`WIRED_PATHS` 對 🗂 為首屏 4＋明細 2 個精確 tuple（索引 0＝twii、6＝regime）。**兩處皆為客戶特定例外**，勿以此為由放寬其他頁／其他 section／wildcard。
- 未接六項（外資、融資、M1B／M2、PMI、板塊、基本面）仍是既有 `⬜ 尚未提供`；接線屬 `I1144-WIRING-GATE`／DG-*，本 PR 不碰。
- **Active Work Ledger**：見 #1199 Active Work Ledger v1（總管另貼 comment）；本檔與 BACKLOG 新登記 ID：`B-UI2-W3P1`、`C-OB-USABLE`、`A-FIX-CONTINUITY`、`WORK-UI2-CLOUD-DELTA`、`WORK-OB-USABILITY-DELTA` 與三個殘留項 `UI2-RESID-NAN-DUP-NAT-GATE`、`LEGACY-MACROV2-TWII-DUP-DATE`、`LEGACY-CHART-A-GREY-WORDING`（後三者**待 Decision Gate，未施工，不得宣稱已修**）。詳見 BACKLOG 2026-11-20 Active Work Ledger 登記段。


## 2026-11-20 W3-P1／C-OB-USABLE 合併後閉環（純文件 PR；DEC-210；append-only；非 QA PASS）
- 現況（依總管派工訊息）：main＝`52b628e6214732a5fdfaa49ff65570f702ba2390`（#1234 W3-P1，三組非作者 QA PASS、五項 CI run 44650159846 success；#1234 main push CI 待確認，結案證據見 #1199，本檔不宣稱結果）；前一個合併為 `401bcd4f`（#1233 C-OB-USABLE，兩組非作者 QA PASS、main push run 44647887409 success）。本分支 `b-docs-w3p1-closure-followup` 是純文件 Draft PR（無 `src/`／`tests/`／viewport JSON／fixture 變更）。Open PR 狀態以 GitHub 實查為準（寫稿時除本 PR 外為 0）。
- Active Work Ledger v1 見 #1199（總管另貼；本檔不編 comment id）。
- **下一步**：(1) **Work**：`WORK-UI2-CLOUD-DELTA`——對可辨識的新部署版本唯讀驗 🗂 Real 八項收合明細、FAKE 無外洩、two-wire／six-unwired、位階互斥狀態／日期、390／1440 展開／首屏；部署 SHA 不可辨識＝NV，不宣 PASS。(2) **C 線**：下一個最小 Gate（推論，非授權）＝客戶核准「rule-only 摘要掛入 UI2 FAKE feed」＋UI 線框草稿＋登記 `ALLOWED_CALLERS`；`WORK-OB-USABILITY-DELTA` 仍 NOT TESTABLE AT RUNTIME。(3) **A 線**：#1199 comment 7014878496 的**五項**殘留（見 BACKLOG 2026-11-20 閉環補登段；1 NaN＋重複混合列／NaT、2 重複＋未來日優先序、3 legacy 圖 A 用詞＋`macro_v2_service.get_twii_ohlc` 不偵測重複日、4 #1230 規格小修訂、5 D2／D3／G-6～G-9）全部待 Decision Gate，未施工。
- 注意：DEC-209 的 `last_content_bottom` −56 說明已更正（頁面總高 +56，1698→1754，UX QA 以 DOM 實量、作者未自行重量；捲到底座標位移，非版面變矮）；調整「各項明細」位置（`UI2-DATA-ITEMS-POSITION-1`）屬版面異動，須線框草稿先行，待決策不施工。


## 2026-11-20 C-OB-UI-FAKE-A1（FAKE 靜態規則摘要節錄）＋B-PREVIEW-VERSION-DEFER（DEC-211；append-only；非 QA PASS）
- 現況：Draft PR 分支 `c-onebrain-fake-audit-excerpt`（base main `535c1484`）。👤 FAKE「Audit：Decision Digest」收合區顯示固定靜態規則摘要節錄（非 runtime、無 caller、非投資建議）；Real 空槽不變；`ALLOWED_CALLERS=∅`、Stage F／G 關閉。P3 baseline 與 `_P3_BASELINE_SHA256` 已在本 PR 重產（僅 `fake/p4_me/*` 的 digest 區塊）；DEC-137 `source_hash` 不變。
- **B 線版本列＝DEFER**（#1199 comment 7033108095）：見 BACKLOG `B-PREVIEW-VERSION-DEFER`；Work 只用功能指紋判版本，不得冒充精確 SHA。
- **下一步**：(1) 兩組非作者 QA、exact-head 五項原生 CI、merge、main push CI；(2) **Work OneBrain**：合併且部署可辨識後，對新 FAKE Audit 畫面驗**一次**差額（不重跑 #1233 CLI）；(3) 真 runtime caller（Stage F）仍須另開單一 caller 的 Gate，本批未開。
- 殘留（待評估，不施工）：節錄句 OK 態內含 ⬜、第二個新字串、示意聲明無視覺強調、OB-1-D3／stale 區分缺口；詳見 DEC-211。

## 2026-11-20 B-UI2-STALE-COPY-1（DEC-214；append-only；非 QA PASS）
- 現況：Draft PR 分支 `b-ui2-stale-copy-1`（base main `5ea2f5fc`）。方案 B（#1199 comment 7040889025）：台股卡／日 K 不再外露 L1 `stale_reason`。P3 baseline 與 `_P3_BASELINE_SHA256` 已在本 PR 重產（僅 `real/p4_market/stale`）；DEC-137 `source_hash` 不變，Real viewport 兩份已重產（FAKE 兩份未動）。
- **下一步**：兩組非作者 QA（一組驗技術詞從 Real 原始輸入到 UI 消失＋測試殺突變；一組驗 baseline／viewport／a11y、範圍與治理）、exact-head 五項原生 CI、0 unresolved threads、merge、main push CI；Cloud 部署畫面仍 `NOT VERIFIED`。

## 2026-11-21 Resume Checkpoint 2026-11-21（append-only；非 QA PASS；單組撰寫，待兩組非作者 QA）
- **說明**：本檔先前檔尾多條（例如 2026-11-20 B-UI2-STALE-COPY-1「Draft PR 分支」）為「Draft／非 QA PASS」歷史快照，**現況以本段與 GitHub 為準**；舊段不改。
- **main**：`a862fae404c8ec9f21e8f9b4bc579a6f1d232c2e`（`git log origin/main` 實證為 #1245／DEC-218 之合併 commit）。
- **截至 main a862fae 時點，Open PR 僅 #1237（不含本同步 PR #1246）**：Draft／HOLD（head `c406fb5fe3c2c4d2f9a88140c5296615534ee1f9`，base `3163e49d` 已落後 main）；未授權 merge／部署／Secrets。（head SHA 與「截至 main a862fae 時點 Open PR 僅 #1237」取自任務交付資訊，本機 git 無該物件，**NOT VERIFIED by git**；base `3163e49d` 為 #1236 合併 commit，git 可驗。）
- **main push CI**：run 44851080530（PR Check）對 `a862fae` 的 5 個 job——Fast、Slow、ui2-browser 1.56.0、ui2-browser 1.59.2、ui2-browser-gate——皆 success；另 run 44852544168（export_db schedule）的 export job 亦 success（兩者分開，export 不併入「五項」）（取自交付資訊；本沙箱未重查 Actions，**NOT VERIFIED by 本段作者**）。前 run 44848246050（對 `cc9da756`）之 1.56.0 Install dependencies 步驟 pip `IncompleteRead` 瞬斷 → **B-UI2-CI156-DEPENDENCY-TRIAGE-1 RESOLVED／NO CHANGE**，未開 PR、未改檔（#1199 comment 7055607034）。
- **已合併證據表**（PR→merge SHA→DEC；SHA 與 PR 號以 `git log origin/main --oneline` 逐項核對）：

| PR | merge SHA | DEC／備註 |
|---|---|---|
| #1239 | `685db89` | DEC-213 |
| #1240 | `b522ecf` | DEC-214 |
| #1241 | `c7be5eb` | DEC-215 |
| #1242 | `85a194f` | G-X2 docs＋tests；DECISIONS.md 無對應新 DEC |
| #1243 | `2cc632f` | DEC-216 |
| #1244 | `cc9da75` | DEC-217 |
| #1245 | `a862fae` | DEC-218 |

- **客戶裁示 G-X1**：#1199 comment 7055751465。Q1＝僅 L1 純加性計數＋合成資料測試；Q2＝延後。**不是 OneBrain 整體解除 HOLD**。下一個已授權唯一任務：**C-OB-GX1-L1-ADDITIVE-TALLY-1**，Owner＝新 Claude C Session，**本 session 不做**。
- **舊 session 最終交接 comment id**：GPT 總管 7055347173；Claude B 7055770915；Claude C 7055776334（取自交付資訊，未逐一重讀）。
- **仍 HOLD／NOT VERIFIED**：#1237 NAS；#1107 Cloud deployed SHA 與 390／1280px；TWII DG-LIC／DG-PIT；TWII 資料停在 2026-11-09；OneBrain `NOT READY`（0 production caller）；Stage F／G；Digest v2；G-F2；私人 Sheet；統一可評分資格判準；SA 0050→50 與靜默空集合（D-1／D-2）。
- **下一個唯一安全接手點**：新 Claude C Session 以 C-OB-GX1-L1-ADDITIVE-TALLY-1 為唯一任務，範圍限客戶 G-X1 裁示（L1 純加性計數＋合成資料測試）；開工前先重讀 #1199 comment 7055751465 與 `docs/DECISIONS.md` DEC-218。
- **停止條件**：任務超出上述範圍、需動 #1237／部署／Secrets／真資料、或需任一 HOLD 項解鎖，即停手回報；不得將本段當 QA PASS。

## 2026-11-21 Resume Checkpoint 2026-11-21（第二段）（append-only；非 QA PASS；單組撰寫，待兩組非作者 QA；任務 B-SSOT-POST1248-1251-SYNC-1，授權 #1199 comment 7058201887）
- **說明**：上一段「Resume Checkpoint 2026-11-21」（main `a862fae`）為**歷史快照**，現況以本段與 GitHub 為準；舊段不改。
- **main**：`bff4a626630992284a7098e347648f808037310d`（#1251；`git fetch` 後 `origin/main` 實證，未再前進）。
- **Open PR（`gh api pulls?state=open` 實查）**：僅 **#1247**（A，Draft，head `e40faf7f`，base 仍 `5963cc46`，落後 main）與 **#1237**（NAS，Draft／HOLD，head `c406fb5f`，base `3163e49d` 已落後）。#1251 已合併，不列為開放。#1247 未合併、不得寫成完成。
- **已合併證據表**（PR→merge SHA→main push CI，`gh api` check-runs 實查）：

| PR | merge SHA | DEC／任務 | main push CI |
|---|---|---|---|
| #1248 | `5963cc46` | DEC-220（B-UI2-REAL-HOLDINGS-EXPECTATION-COPY-1；一處 Real 文案；viewport 存證已重產；Cloud 畫面 NOT VERIFIED） | run 44866087366 五項 success |
| #1249 | `40abe505` | DEC-219（C-OB-GX1-L1-ADDITIVE-TALLY-1；L1 純加性計數；dormant、0 production caller；非 completeness PASS） | run 44863884140 五項 success |
| #1250 | `702918c0` | DEC-221（B-UI2-PUBLIC-TICKER-CONTRACT-MINSLICE-1；離線代號選取契約；無 production caller） | run 44869410722 五項 success |
| #1251 | `bff4a626` | 無 DEC（C-OB-L1-DIGEST-ELIGIBILITY-HEADLESS-QA-1；tests-only） | run 44871350535 五項 success（核實於 2026-11-21，gh api check-runs；run completed／success） |

- **DEC 號**：DEC-219＝C #1249、DEC-220＝B #1248（自原 219 有意識改號）、DEC-221＝B #1250。結案 comment：B 7057937922（#1248／#1250）；C 7057201818＋GPT 接收 7057317293（#1249）；#1251 C 結案留言 NOT VERIFIED，引用 GPT 7058201887。
- **仍 HOLD／NOT VERIFIED（皆不變）**：#1237 NAS；#1107 Cloud deployed SHA 與 390／1280px；TWII DG-LIC／DG-PIT；OneBrain `NOT READY`；Stage F／G；Digest v2；G-F2；私人 Sheet；G-X1 Q2 延後；I1144-WIRING-GATE；Real 查股與跨頁 production wiring（使用者仍不能在 Real 查股）；#1119 workflow 清理 HOLD；C1／C2 HOLD。
- **下一步唯一任務**：**待總管裁示**。#1199 7057937922 記有「可先做」候選：「單檔公開行情 Fact／VM 契約＋合成測試」——**僅為候選，非已授權**；任何 Real 接線須客戶明示批准。
- **停止條件**：超出上述、動 #1237／部署／Secrets／真資料、或需解除任一 HOLD 即停手；不得將本段當 QA PASS。

## 2026-11-23 Resume Checkpoint（最新接手點）（永久交接；append-only；非 QA PASS；單組撰寫，待非作者 QA）
- **說明**：本段取代 2026-11-21 第二段為現行接手點；舊段保留為歷史，一字未改。以下為**存檔當時快照，新對話須重核**（見最後「新對話第一步」）。
- **快照**：main `913dd759eea50bc915206ebad0a2217385d8041e`（2026-11-23T19:49+08；#1271 合併 SHA `34f682b353f87dbc23ced27b13e011765f8f434a` 之上多一個 docs-only 直推 commit，新增 `docs/vnext/READ_FIRST_UI2_ONEBRAIN_VERSION_AND_DEC_DRAFT_2026-11-23.md`；直推是否合乎 DEC-172（PROCESS.md §4 D1）由總管認定，本文不作先例）。913dd759 的 main push CI：**NOT VERIFIED（存檔時未核）**。
- **已合併（不得重做）**：#1267 UI2 baseline；#1269 `5116fd07…`（run 45044587008）；#1270 `e6d21a7f…`（run 45089840569）；#1271 `34f682b3…`（run 45092322986）——main push 五項＋Slow AppTest step success。
- **Open Draft PR（均未 Ready／merge）**：
  - #1273 head `8acb2af79677eae73802eefc2abb6c41d828d376`（C1：台股明細「新鮮度未判定」逐字 `TEXT_STALE_UNKNOWN`）；兩組非作者 QA PASS；同 head CI run 45107779198 五項 success；0 threads；base `34f682b3` 已落後 main 一個 docs-only commit；**待 Work 獨立 QA 與總管 Ready／merge 裁示**。
  - #1272 head `14f86b8d5d12bc15662b477323ee5e41d1bdd4e9`（B 手機 Real 揭露）；Work 判功能 Must-Fix 0、UX Gate 待裁；run 45103613194 五項 success。
  - #1268 head `711142ce38c5cdae07144ae164a72a3bb0f9df6a`（OneBrain 持股 FAKE Stage2 A1 tests-only）；兩組以上非作者 QA PASS；run 45106136896 五項 success；Q3-8 真瀏覽器 provenance Work **NOT VERIFIED**，待 A2 證據包授權。
  - #1237 NAS security HOLD（base `3163e49d` 落後）。
- **版本與正式性**：

| 項目 | 現況 |
|---|---|
| 現行正式／實際運作 | repo 最新 main＋各現行有效 DEC／Contract |
| New UI2 目前定位 | Preview 入口（`streamlit run app_ui2.py`；非 production default；一般入口預設 **Real-data Preview**〔`app_ui2.py` 第 25–27 行播種 `ui2_feed=real`〕；FAKE 僅經 `?ui2_dev=1` 開發面切換）；Real 只接台股卡／日 K／位階橋接（位階通常無值），其餘「尚未提供」 |
| 有效讀法 | `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`＋DEC-128 及後續有效修正案 |
| 產品目標版本 v1.0 | 薄 UI＋厚 Digest＋Topic Lenses＋What Changed；**DEC DRAFT，未經 #1199 正式核准** |
| 未來候選 v1.1 | Catalyst Radar＋Signal Log；**HOLD** |
| 視覺設計稿 | 優先讀使用者 2026-11-23 上傳的 `stock_newui2_onebrain_design_review_v2.html`（SHA-256 `efaa95f8da9f13d5fffc63ca4d0a57172fbc3eb9069ffabbe4a33d06e91538ae`，**不在 repo**；檔名 v2＝視覺稿版本，非產品 v2）；舊視覺稿僅歷史 |
| 指引文件 | `docs/vnext/READ_FIRST_UI2_ONEBRAIN_VERSION_AND_DEC_DRAFT_2026-11-23.md`（DRAFT，非施工授權） |

- **總管已裁示**（裁示紀錄＝使用者 2026-11-23 派工訊息與 #1199 comment 7091332355／7099424817；comment 7090430256 為**推薦來源（非裁示）**；**尚未寫入 `DECISIONS.md`，不得冒充 DEC 編號**；待總管指派 DEC 號）：D1=A（長期缺值容忍度：接受現狀，位階長期顯示「⬜ 尚未載入」，不改畫面字句）、D2=D（將來 as_of 規則：現階段不顯示，維持「⬜ 資料日未提供」；位階一旦有值須重新請示，見 7091332355）、D3=A（Cloud state 取得架構：接受長期未載入、維持現狀，無新 Gate、不動 Contract）——含義依 `docs/vnext/UI2_REGIME_PRODUCT_DEFINITION_DECISION_REQUEST_2026-11-22.md` §3.1–3.3 選項表，裁示原文見 7091332355；橫幅／位階卡／資料頁「已接入 2 項」另案文案 Gate（未授權改字）；G-F1=YES 僅唯讀 Gate 研究；C1 授權與「重用既有 `TEXT_STALE_UNKNOWN` 不算新文案」=Y（限逐字、既有相同語意）。
- **G-F1 結論與解除條件**：見 #1199 comment 7091332355（階段 3 之前沒有任何一步能讓位階有值；最近解除條件＝DG-LIC 對證交所／櫃買取證範圍授權確認）。
- **永久 HOLD**：NAS #1237、Cloud／production cutover、Auth／OAuth／Sheet／Secrets、真持股、付費或正式 OneBrain Provider／production caller、DG-LIC／PIT／COV／SCOPE（FinMind、TWII）、I1144-WIRING-GATE、DEC-185／187 workflows、producer、正式市場位階／公式、LINE 真推播。
- **下一個唯一最高優先任務**：完成 #1273／#1272／#1268 的 Work 獨立 QA 與總管 Ready／merge 裁示（逐案，依 #1199 closure ledger；不得自行 Ready／merge）。其後依 #1199 comment 7099424817 的 A／B／C／Work 分工（A 盤點既有已核准規則→v1.0 MVP ruleset 候選與必要新 Gate；B 今日變化摘要文字線框；C Digest→短摘要投影契約；Work 獨立 QA），先盤點／線框／契約、不施工。
- **已知過期／矛盾處**：本檔 2026-11-21 第二段所稱「下一步＝待總管裁示」已過期；PR #1273 描述內「尚待兩組 QA／CI」已過期（以 #1199 7091332355 為準）；BACKLOG `UI2-DATA-ITEMS-STALE-UNKNOWN` 在 #1273 合併前仍為「待評估」，實際已有 Draft #1273。
- （歷史，現行見 `PROJECT_RULES.md` 第 36 節）**新對話第一步**：重做 LIVE GitHub Verification Gate（main SHA、Open PR head／base、CI、threads、#1199 最新留言），先讀 `PROJECT_RULES.md`（含第 15、29 節）、READ_FIRST 檔、#1199 最新留言、`docs/DECISIONS.md` 最新 DEC、本段。
- **永久交接錨點**：見 #1199 最新「A 永久交接」留言（總管於本分支合併前另貼）；合併後以 #1199 實際留言 7100246540 為準。
- **建議 Model／Effort**：Sonnet 5.5／Medium（遇架構或權限衝突升 High，仍不得越 Gate）。
- **停止條件與不得做**：超出範圍、需動 HOLD 項、需解鎖任一 Gate 即停手；本段不是 QA PASS。


<!-- HANDOFF_HISTORY_SEGMENT:END lines=162-1723 -->

