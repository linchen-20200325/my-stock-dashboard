# HANDOFF 熱讀減量歷史分冊（2026-12-06；⛔ 非 handoff、非接手點、非現況）

> **來源**：`docs/HANDOFF.md`（main `4bd4461a`）四個區塊逐字搬入（STK-GOV-STATE-HOT-1，AI2 派工；取代制）；段內未改一字。相對指涉（「上方」「本 PR」「待入 main」等）一律指搬移前的 HANDOFF，**不再是現行定義**。
> **區塊**：`h1-index`（原 L10–L139，前次歷史搬移的「原行範圍→分冊起始行」與各 `##` 標題索引；其所指歷史本體＝`HANDOFF_HISTORY_2026-11-12.md`）；`h2-1125-a`（原 L144–L155，2026-11-25 接手點之說明、快照、已入庫 PR 表）；`h3-1125-gov`（原 L158，DEC-226 當時「待入 main」句）；`h4-1125-tail`（原 L168–L170，舊新對話第一步、舊 Model／Effort、舊停止條件）。
> **未搬（仍在 HANDOFF 原位）**：2026-11-25 段的 HOLD 清單、NOT VERIFIED、尚未入庫 PR 清單、DEC-224／225 Gate 句、下一個唯一安全工作點（含「新文案／D7／C3 仍未裁」）。

## `h1-index`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a id=h1-index lines=10-139 sha256=a0eb10d7c1cd5799a7d4ba656ff38b95f7cda9a21c6fcc772e3a1df74d14334d -->
  - 原行範圍→分冊起始行（依原順序）：
    - 原 L7–L16 → 分冊 L1378–L1387
    - 原 L32–L89 → 分冊 L1393–L1450
    - 原 L102–L114 → 分冊 L1456–L1468
    - 原 L162–L1723 → 分冊 L1474–L3021
  - 原 L162–L1723 內各 `##` 段標題（節錄；刪除線與標記略去，原文以分冊為準）：
    - 原 L162 → 分冊 L1474：最新接手點（2026-11-10 晚，Issue #1121；只追加）
    - 原 L176 → 分冊 L1488：最新接手點（2026-11-11，Issue #1127 P-4；只追加）
    - 原 L217 → 分冊 L1529：最新接手點（2026-11-11，Issue #1136；只追加）
    - 原 L225 → 分冊 L1537：最新接手點（2026-11-11，Issue #1138；只追加；不改既有段落；依據 Issue #1138 轉錄，非客戶逐字、非 QA P
    - 原 L238 → 分冊 L1550：最新接手點（2026-11-11，Issue #1140；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-164
    - 原 L250 → 分冊 L1562：最新接手點（2026-11-11，Issue #1144 舊對話收尾；只追加；不改既有段落；依據 `docs/DECISIONS.md` D
    - 原 L305 → 分冊 L1617：最新接手點｜Issue #1144 執行完畢後（2026-11-11；只追加；依據 DEC-166；本 docs PR 號：#1147）
    - 原 L318 → 分冊 L1630：最新接手點（2026-11-11，Issue #1144 後續「同意 B」；只追加；不改既有段落；依據 `docs/DECISIONS.md
    - 原 L329 → 分冊 L1641：最新接手點（2026-11-11，Issue #1144 B8「NAS 中繼站備援」；只追加；不改既有段落；依據 `docs/DECISIO
    - 原 L338 → 分冊 L1650：最新接手點（2026-11-11，Issue #1144 後續「Coverage 母體收斂＋官方條款證據」；只追加；不改既有段落；依據 `d
    - 原 L353 → 分冊 L1665：最新接手點（2026-11-11，Issue #1144 後續「CI 環境最小修復」；只追加；不改既有段落；依據 `docs/DECISIO
    - 原 L368 → 分冊 L1680：最新接手點（2026-11-11，Issue #1144 後續「公開 Repository 資料曝露／來源授權／儲存架構唯讀稽核」；只追加；
    - 原 L382 → 分冊 L1694：最新接手點（2026-11-12，文件重整 3C 收尾；只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-172／
    - 原 L438 → 分冊 L1750：2026-11-12 Batch 1 完成接手點（只追加；不改既有段落；依據 `docs/DECISIONS.md` DEC-174 及其結
    - 原 L474 → 分冊 L1786：2026-11-12｜DEC-175 最新安全接手點（新增優先序；舊段保留為歷史；非 QA PASS）
    - 原 L509 → 分冊 L1821：2026-11-12｜Batch 3 同步後最新接手點（只追加；依據 `docs/DECISIONS.md` DEC-176；非 QA PA
    - 原 L601 → 分冊 L1913：2026-11-12｜六處差異收尾後最新接手點（只追加；非 QA PASS；本段為現行有效接手點〔已被檔尾 2026-11-12「DEC-1
    - 原 L710 → 分冊 L2022：2026-11-12｜DEC-177 登錄後（現行有效接手點〔已被檔尾 2026-11-13「UI 實作前調查與裁示單提交後最新接手點」取代
    - 原 L770 → 分冊 L2082：2026-11-13｜UI 實作前調查與裁示單提交後最新接手點（現行有效接手點〔已被檔尾 2026-11-13「Agents 批次後最新接手
    - 原 L859 → 分冊 L2171：2026-11-13｜Agents 批次後最新接手點（現行有效接手點〔已被檔尾「#1178 合併後狀態更新」段取代為現況；15 欄僅作欄位模
    - 原 L1506 → 分冊 L2818（去重指標行；原文逐字同 `docs/BACKLOG.md`（main `e55d33f1`）第 2850 行）：2026-11-17 Issue #1202 UI2 降級回歸測試結果（append-only；自跑，未經第二組驗證）
    - 原 L1513 → 分冊 L2820（去重指標行；原文逐字同 `docs/BACKLOG.md`（main `e55d33f1`）第 2857 行）：2026-11-17 Issue #1204 G1 Real feed 全域讀取例外 → 五頁安全降級（append-only；自跑，未經第
    - 原 L1520 → 分冊 L2823（去重指標行；原文逐字同 `docs/BACKLOG.md`（main `e55d33f1`）第 2864 行）：2026-11-17 Issue #1202 future `as_of`（候選 1）實作結果（append-only；自跑，未經第二組驗證
    - 原 L1527 → 分冊 L2825：2026-11-17 Issue #1208 ETF 經理人換手策略完整移除（append-only；自跑，未經第二組驗證）
    - 原 L1534 → 分冊 L2832：2026-11-17 Issue #1208 PR2｜MoneyDJ 全入口零請求止血（append-only；自跑，未經第二組驗證）
    - 原 L1541 → 分冊 L2839：2026-11-17 Issue #1208 PR2｜文案依 ChatGPT 定稿回修（append-only）
    - 原 L1546 → 分冊 L2844：2026-11-17 Issue #1208 PR2｜ChatGPT 簽核（PR #1210 留言 6963995185）
    - 原 L1549 → 分冊 L2847：2026-11-18 DEC-177 首屏方案 C｜合併 main 後複驗（append-only）
    - 原 L1554 → 分冊 L2852：2026-11-18 C1 TWII 來源字串（append-only；非 QA PASS）
    - 原 L1561 → 分冊 L2859：2026-11-18 融資來源字樣中性化（DEC-193；append-only）
    - 原 L1564 → 分冊 L2862：2026-11-18 `_likely_private` 移除（DEC-194；append-only）
    - 原 L1569 → 分冊 L2867：2026-11-18 New UI2 a11y 三項最小修（DEC-197；append-only；非 QA PASS）
    - 原 L1574 → 分冊 L2872：2026-11-18｜C 線 OneBrain OB-1 離線鷹架（DEC-195；只追加；非 QA PASS）
    - 原 L1579 → 分冊 L2877：2026-11-18 舊 UI ETF 診斷三項最小安全修復（DEC-196；append-only）
    - 原 L1586 → 分冊 L2884：2026-11-18 OneBrain NOTE-1 隔離（DEC-199；append-only）
    - 原 L1590 → 分冊 L2888：2026-11-18 B 線 New UI2 五頁離線可用收斂（DEC-200；append-only；非 QA PASS）
    - 原 L1594 → 分冊 L2892：2026-11-19 B 線 N2 未來資料日日 K meta 修正（DEC-201；append-only；非 QA PASS）
    - 原 L1598 → 分冊 L2896：2026-11-19 B 線 docs：UI2 N1／O1／O2 處置（DEC-202；append-only；非 QA PASS）
    - 原 L1602 → 分冊 L2900：2026-11-19 B 線：標的即時查一檔視覺原型（DEC-203；append-only；非 QA PASS）
    - 原 L1607 → 分冊 L2905：2026-11-19 B 線：標的即時查一檔原型 V2 視覺候選（DEC-204；append-only；非 QA PASS）
    - 原 L1610 → 分冊 L2908：2026-11-19 B 線 docs：查一檔 MVP 決議入庫＋L3 契約候選（DEC-205；append-only；非 QA PASS
    - 原 L1614 → 分冊 L2912：2026-11-19 B 線 tests-only：UI2 安全降級現況回歸守衛（DEC-206；append-only；非 QA PASS
    - 原 L1618 → 分冊 L2916：2026-11-19 B 線 bugfix：UI2 D1＋G-5 最小修補（DEC-207；append-only；非 QA PASS）
    - 原 L1622 → 分冊 L2920：2026-11-20 B 線 UX：UI2 U-1／G-3／UX-1＋G-1(b)（DEC-208；append-only；非 QA PAS
    - 原 L1628 → 分冊 L2926：2026-11-20 B 線 UI：UI2 W3-P1「各項明細」（DEC-209；append-only；非 QA PASS）
    - 原 L1635 → 分冊 L2933：2026-11-20 W3-P1／C-OB-USABLE 合併後閉環（純文件 PR；DEC-210；append-only；非 QA PAS
    - 原 L1642 → 分冊 L2940：2026-11-20 C-OB-UI-FAKE-A1（FAKE 靜態規則摘要節錄）＋B-PREVIEW-VERSION-DEFER（DEC-
    - 原 L1648 → 分冊 L2946：2026-11-20 B-UI2-STALE-COPY-1（DEC-214；append-only；非 QA PASS）
    - 原 L1652 → 分冊 L2950：2026-11-21 Resume Checkpoint 2026-11-21（append-only；非 QA PASS；單組撰寫，待兩組
    - 原 L1675 → 分冊 L2973：2026-11-21 Resume Checkpoint 2026-11-21（第二段）（append-only；非 QA PASS；單組撰
    - 原 L1693 → 分冊 L2991：2026-11-23 Resume Checkpoint（最新接手點）（永久交接；append-only；非 QA PASS；單組撰寫，待非
<!-- HANDOFF_HISTORY_INDEX:END -->

<!-- HANDOFF_HISTORY_INDEX:BEGIN lines=13-123 archive=docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q1；只搬不改）**：原 L13–L123 已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`（分冊 L9–L119）。現行最新接手段仍在**本檔末尾**（原樣保留）。
  - 原 L14–L75 `HANDOFF_ACTIVE_GATE`（2026-11-07 GitHub Resume Gate；含「### 0. 狀態誤判防止表」「### 4. 新對話最低成本恢復程序」）、原 L77–L122 2026-11-08 最新接手點。
  - 各段標題（節錄；刪除線內文與 markdown 標記略去，原文以分冊為準）：
    - 原 L14 → 分冊 L10：先讀這裡｜GitHub Resume Gate（2026-11-07；由 #1047 引入，…
    - 原 L20 → 分冊 L16：0. 狀態誤判防止表（每次接手必跑，不可只讀 PR 標題）
    - 原 L34 → 分冊 L30：1. 四種不同層次，不得再混淆
    - 原 L45 → 分冊 L41：2. 當下 GitHub 物件清單（時點快照，永遠須重取；更新於 main 9ca5441e…
    - 原 L62 → 分冊 L58：3. 唯一安全接手工作與分工（2026-11-07 晚更新；舊版「補 QA 合併 #1045…
    - 原 L69 → 分冊 L65：4. 新對話最低成本恢復程序（不讀千行歷史、不依賴聊天）
    - 原 L77 → 分冊 L73：最新接手點（2026-11-08｜#1057／#1054／#1059／#1060／ #106…
<!-- HANDOFF_HISTORY_INDEX:END -->

- #1121 以前的 Safe Handoff 多數逐字收於 [歷史分冊](archive/historical/HANDOFF_HISTORY_2026-11-12.md)，三個 HANDOFF_HISTORY_INDEX 列原行對照。#1160 獨立 QA 確認主檔也保留部分快照、DEC-126、必讀規則與治理教訓。當前接手以 #1199、即時 GitHub 與檔尾最新段落為準。 〔2026-12-06 更正（有意識的更新，不是漏刪；O-1350 MUST-FIX）：本句所稱「保留」之段落（原 L124–L176 以外之舊 §0 段、必讀規則四條、交接治理教訓、部分快照／DEC-126 等）已隨 STK-MEM-DEDUP 逐字搬入分冊，現位置見上方 `HANDOFF_HISTORY_INDEX`；本檔現僅保留 2026-11-25／2026-12-05 兩段接手點與索引。〕

<!-- HANDOFF_HISTORY_INDEX:BEGIN lines=178-297 archive=docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q1；只搬不改）**：原 L178–L297 已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`（分冊 L124–L243）。
  - **「HANDOFF 第 0 節」（`PROJECT_RULES.md` §15-5F／§15-6／§20 等引用）的新位置**：本檔 `## 0.` 標題、前言指標與「Resume Checkpoint 索引」（15 欄，原 L124–L176）**原位保留**；其下必讀規則四條＋交接治理教訓（原 L298–L325）**原位保留**；第 0 節其餘舊段（原 L178–L297、原 L327–L642）在分冊。 〔2026-12-06 更正（有意識的更新，不是漏刪；O-1350 MUST-FIX）：本句所稱「保留」之段落（原 L124–L176 以外之舊 §0 段、必讀規則四條、交接治理教訓、部分快照／DEC-126 等）已隨 STK-MEM-DEDUP 逐字搬入分冊，現位置見上方 `HANDOFF_HISTORY_INDEX`；本檔現僅保留 2026-11-25／2026-12-05 兩段接手點與索引。〕
  - 原 L178–L237 2026-10-30／31 補註表（D7=B、Phase 4 步驟 0、DEC-117、P4-1 以後）；原 L239–L291「Resume Checkpoint（DEC-086）— ⛔ HISTORICAL」；原 L293–L296 AB-1／AB-2a／AB-4r 條目。
  - 各段標題（節錄；刪除線內文與 markdown 標記略去，原文以分冊為準）：
    - 原 L178 → 分冊 L124：📌 2026-10-30 站殼間距 D7=B 施工補註（ 已過時：D7=B 已隨 #981 …
    - 原 L190 → 分冊 L136：📌 2026-10-30 Phase 4 步驟 0 完成補註（ 已由下一段「DEC-117 …
    - 原 L202 → 分冊 L148：📌 2026-10-30 DEC-117 客戶裁示落盤補註（ 已由下一段「Phase 4 P…
    - 原 L216 → 分冊 L162：📌 2026-10-30 Phase 4 P4-1 施工後補註（現行；與上表及上兩段衝突處以…
    - 原 L239 → 分冊 L185：📌 Resume Checkpoint（DEC-086）— ⛔ HISTORICAL（202…
<!-- HANDOFF_HISTORY_INDEX:END -->

<!-- HANDOFF_HISTORY_INDEX:BEGIN lines=327-1400 archive=docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q1；只搬不改）**：原 L327–L1400 已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md`（分冊 L248–L1321）。
  - 含：原 L327–L335 2026-10-22 短版狀態表；原 L336–L642 2026-10-23～10-25 append 段；原 L643 起「以下為歷史紀錄」與 §1–§6（§6 內含 2026-11-02～11-04 各 Safe Handoff 條目，DEC-124～DEC-133，原 L1031、L1047 等）；原 L1108 起 11-05～11-10 補註與接手點。
  - 各段標題（節錄；刪除線內文與 markdown 標記略去，原文以分冊為準）：
    - 原 L336 → 分冊 L257：📌 2026-10-23 安全收尾（append-only；客戶要求本對話進入安全收尾模式；…
    - 原 L349 → 分冊 L270：📌 2026-10-23 批 A＋1' 安全段落收尾（append-only； 已過時，見下…
    - 原 L363 → 分冊 L284：📌 2026-10-23 GitHub 交接 Freeze 版（append-only； 已…
    - 原 L383 → 分冊 L304：📌 2026-10-24 #910 合併後（append-only； 已過時，見下方「DEC…
    - 原 L402 → 分冊 L323：📌 2026-10-24 DEC-077 裁示後（append-only； 已過時，見下方「…
    - 原 L421 → 分冊 L342：📌 2026-10-24 C1 合併後（append-only； 已由下方「C2 Gate …
    - 原 L447 → 分冊 L368：📌 2026-10-24 C2 Gate 研究後（append-only； 已由下方「C2 …
    - 原 L462 → 分冊 L383：📌 2026-10-24 C2 裁示後（append-only； 已過時，見下方「2026-…
    - 原 L478 → 分冊 L399：📌 current handoff（2026-10-24 Safe Checkpoint）（…
    - 原 L494 → 分冊 L415：📌 current handoff（2026-10-24 C2a-2 後）（append-o…
    - 原 L512 → 分冊 L433：📌 current handoff（2026-10-24 大盤 Gate 後）（append…
    - 原 L530 → 分冊 L451：📌 current handoff（2026-10-25 大盤頁實作批）（append-on…
    - 原 L643 → 分冊 L564：以下為歷史紀錄與細節（非現況快照；現況以第 0 節與 GitHub 為準）
    - 原 L647 → 分冊 L568：1. 現況（ 量測：2026-10-22T15:00Z，origin/main＝d3a3e6…
    - 原 L669 → 分冊 L590：2. 最近完成（皆已合併、main CI success）
    - 原 L706 → 分冊 L627：3. Blocker／Decision Required（只列指標，細節見 BACKLOG）
    - 原 L726 → 分冊 L647：4. 下一安全接手點
    - 原 L757 → 分冊 L678：5. 新對話 takeover
    - 原 L767 → 分冊 L688：6. 本檔沒查證的部分
    - 原 L1108 → 分冊 L1029：補註（2026-11-05｜#1020 視覺完善 Batch 1 獨立 QA）
    - 原 L1114 → 分冊 L1035：補註（2026-11-05｜💼 W-11 批 1 版面空槽，ui2/hold-w11-bat…
    - 原 L1119 → 分冊 L1040：補註（2026-11-07｜P0-FWD-STORE-FAILCLOSED：總經前進式驗證帳…
    - 原 L1126 → 分冊 L1047：補註（2026-11-07｜P0-FWD-STORE-ATOMIC-WRITE：帳本寫入改原…
    - 原 L1132 → 分冊 L1053：2026-11-07｜GitHub 獨立治理可恢復接手點（本段優先於上方歷史 Handoff…
    - 原 L1148 → 分冊 L1069：2026-11-07 17:10 後續更正｜#1049 已合併（優先於上一個 checkpo…
    - 原 L1157 → 分冊 L1078：Safe Handoff（2026-11-07 晚｜New UI2 Batch 3 五頁頂部…
    - 原 L1174 → 分冊 L1095：2026-11-08｜DEC-153 客戶新裁示接手點（合併本 docs PR 後生效；Gi…
    - 原 L1189 → 分冊 L1110：2026-11-08｜DEC-153 執行結果接手點（AI 總管事實更新；GitHub 實況…
    - 原 L1202 → 分冊 L1123：Safe Handoff｜DEC-154 2026-11-08 客戶四項續行核准（（2026…
    - 原 L1218 → 分冊 L1139：2026-11-08｜DEC-154 執行結果接手點（AI 總管事實更新；GitHub 實況…
    - 原 L1229 → 分冊 L1150：2026-11-09 接手點補註｜#1088 已合併（DEC-155；只追加）
    - 原 L1237 → 分冊 L1158：2026-11-09｜New UI2 TWII 日 K 設計決策接手點（DEC-156，客戶…
    - 原 L1248 → 分冊 L1169：2026-11-09 接手點補註｜Issue #1099 PR-1 #1100 已合併、PR…
    - 原 L1258 → 分冊 L1179：2026-11-09 接手點補註｜Issue #1099 PR-1 #1100＋PR-2 #…
    - 原 L1273 → 分冊 L1194：2026-11-10 接手點補註｜資料 PR #1104／#1103 已合併、#1105 已…
    - 原 L1290 → 分冊 L1211：2026-11-10 接手點補註｜Issue #1108 市場頁順序 B（只追加；DEC-1…
    - 原 L1300 → 分冊 L1221：2026-11-10 合併後同步補註｜Issue #1108 順序 B 已合併（只追加；取代…
    - 原 L1312 → 分冊 L1233：2026-11-10 接手點補註｜Issue #1110 Secrets／API 唯讀驗證：…
    - 原 L1323 → 分冊 L1244：2026-11-10 接手點補註｜Issue #1113 舊診斷頁／側欄資安最小修補（只追加…
    - 原 L1334 → 分冊 L1255：2026-11-10 接手點補註｜PR #1114（Issue #1113，D6）已合併（只…
<!-- ARCHIVE_VERBATIM:END id=h1-index -->

## `h2-1125-a`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a id=h2-1125-a lines=144-155 sha256=ea5f6af686c220106351903b2ccda8fd78ec6cf80aaf18d412b1650bcb113403 -->
- **說明**：本段為 2026-11-25 現行接手點；上方「2026-11-23 Resume Checkpoint（最新接手點）」段標題中的「最新接手點」字樣**自本日起降為歷史**（📌 有意識的降級註記，不是漏刪；決策者：治理 writer，依 `PROJECT_RULES.md` 第 15 節／第 33 節交接制度；該段一字未改，其內容為 2026-11-23 快照，**已多處過期，以本段與 GitHub 為準**）。以下為**存檔當時快照，新對話須重核**。
- **快照**：main `2fd0773e120d27f2093078dae67404eded333fc5`（2026-11-25；#1280 squash）。⚠️ 撰寫時已 `git merge origin/main` 進本分支（non-force）；若 main 已前進，以 GitHub live 為準。
- **本輪已入庫（皆 squash 入 main；不得重做）**：

| PR | main merge SHA | 內容 | main push CI／#1199 回存證據 |
|---|---|---|---|
| #1276 | `98d01686` | DEC-224：UI2 × OneBrain 產品目標 v1.0＋五項安全修正（docs；僅產品目標，非施工 Gate） | 客戶核准紀錄 7110182570；回存 7110952486 |
| #1277 | `7cb16001` | Real 📊 390 導覽餘裕 ≥109.0px 回歸守衛＋DEC-137 四份 JSON 重產 | （本段未重核 CI） |
| #1279 | `8d6e50be` | 📊／💼 今日變化 Delta Strip（BELOW；恆「不可比較」） | run 45520913196 五項＋Slow step success；B 回存 7149294747；客戶裁示 7147969987／Cloud Gate A 7148847917 |
| #1275 | `b2221236` | **DEC-225**：正式判定二分 FORMAL／UNDETERMINABLE（含 P01、READ_FIRST 第 27 行更正） | run 45526124917 五項＋Slow step success；A 回存 7150179168 |
| #1273 | `f1be8cd3` | C1：台股資料明細「新鮮度未判定」逐字沿用 `TEXT_STALE_UNKNOWN` | run 45538954409 五項＋Slow step success；A 回存 7152187882；客戶裁示 7151544405 |
| #1280 | `2fd0773e` | P-1：🎯 context 行／💼 今日需處理 補畫既有 detail（`snapshot_html` 不納入） | run 45555206606 五項＋Slow step success；B 回存 7154447230；Work 驗收 7153155541；B 自派 QA 7152832319 |
<!-- ARCHIVE_VERBATIM:END id=h2-1125-a -->

## `h3-1125-gov`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a id=h3-1125-gov lines=158-158 sha256=4bafab7c6bb0f1128dc1e11867a410da3d17ee5501f28b7d7d6d217e04add14b -->
- **新增治理（本 PR；待入 main）**：**DEC-226**＋`PROJECT_RULES.md` 第 35 節——總管派工提示語「精簡一鍵複製格式」（7148182082）、專案 AI O＝Work 專用條件式備援獨立 QA（7148133320；承 7148028894）、Hard Output Gate 索引（已有 DEC-104／DEC-118，不重複新增；本輪指示來源＝客戶派工卡，#1199 無逐字）。**僅工作流程／輸出格式，不授權任何產品碼或解除 HOLD**；入 main 前標「文件同步待完成」。
<!-- ARCHIVE_VERBATIM:END id=h3-1125-gov -->

## `h4-1125-tail`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a id=h4-1125-tail lines=168-170 sha256=6e6138aad3cd4c366f8324d56cf27a80e9b1adf95bd13c342f479c4dedd5a4d2 -->
- （歷史，現行見 `PROJECT_RULES.md` 第 36 節）**新對話第一步（應先讀的 SSOT）**：重做 LIVE GitHub Verification Gate（main SHA、Open／Draft PR head／base、五項 CI、threads、#1199 最新留言）；讀 `PROJECT_RULES.md`（第 15、31.2、33、34、**35** 節）、`docs/DECISIONS.md` 最新 DEC（DEC-224／225／**226**）、`docs/vnext/READ_FIRST_UI2_ONEBRAIN_VERSION_AND_DEC_DRAFT_2026-11-23.md`（第 27 行已由 #1275 更正）、`docs/BACKLOG.md` 與 `docs/PROJECT_STATE.md` 本日段、#1199 最新留言（尤其 7147969987、7148028894、7148133320、7148182082、7154447230）；最新總管派工以 #1199 為準。
- **建議 Model／Effort**：Sonnet 5.5／Medium（遇架構或權限衝突升 High，仍不得越 Gate）。
- **停止條件與不得做**：超出上述、需動 HOLD 項、需解鎖任一 Gate、需 Ready／merge 本 PR 即停手；本段不是 QA PASS。
<!-- ARCHIVE_VERBATIM:END id=h4-1125-tail -->

