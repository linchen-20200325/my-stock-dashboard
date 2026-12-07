# HANDOFF 熱讀減量歷史分冊（2026-12-06；⛔ 非 handoff、非接手點、非現況）

> **來源**：`docs/HANDOFF.md`（main `4bd4461a`）四個區塊逐字搬入（STK-GOV-STATE-HOT-1，AI2 派工；取代制）；段內未改一字。相對指涉（「上方」「本 PR」「待入 main」等）一律指搬移前的 HANDOFF，**不再是現行定義**。
> **區塊**：`h1-index`（原 L10–L139，前次歷史搬移的「原行範圍→分冊起始行」與各 `##` 標題索引；其所指歷史本體＝`HANDOFF_HISTORY_2026-11-12.md`）；`h2-1125-a`（原 L144–L155，2026-11-25 接手點之說明、快照、已入庫 PR 表）；`h3-1125-gov`（原 L158，DEC-226 當時「待入 main」句）；`h4-1125-tail`（原 L168–L170，舊新對話第一步、舊 Model／Effort、舊停止條件）。
> **後續（同日第二次搬入）**：`h5-1125-rest`（HANDOFF 於 h1–h4 搬移後的 L14–L26，即 2026-11-25 段其餘全部）、`h6-1205-checkpoint`（同狀態下 L28–L39，2026-12-05／12-06 接手點全段）整段逐字搬入；HOLD／Gate／NV 已逐項帶入 HANDOFF 新「現行接手點」段。⛔ 其中 PR 清單與「現行接手＝c7448937783」等皆為**搬移前過期現況**。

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

## `h5-1125-rest`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a(+本分支 h1–h4 搬移後) id=h5-1125-rest lines=14-26 sha256=102ed694cb719bad6186c7212095c5f58726adea1fa70049b803ed68948d26d0 -->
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
<!-- ARCHIVE_VERBATIM:END id=h5-1125-rest -->

## `h6-1205-checkpoint`

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=4bd4461a(+本分支 h1–h4 搬移後) id=h6-1205-checkpoint lines=28-39 sha256=5675ea2d940619c1517fd5a02ff86cee0a9582ce2bf26cf431807b71344b7351 -->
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
<!-- ARCHIVE_VERBATIM:END id=h6-1205-checkpoint -->


## 2026-12-06 追加搬入（STK-PHASE1-VERBATIM-GAP-C）

> #1371 重寫前的原 L8「路徑索引」句逐字（來源 commit 07055f84＝#1371 base，`docs/HANDOFF.md` L8；⛔ 非現況，僅供追溯）。

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=07055f84 id=h0-index-sentence-orig-L8 line=8 sha256=29652e1d08698f5735a6a0d47e98e566f3c1b158cc46898973afa21021cb517a -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；以逐字搬移為主；其中 4 段與 `docs/BACKLOG.md` 逐字相同者改為單行去重指標，實質去重毛 6,006 B／淨 4,803 B，其餘為搬移非去重）**：原 L7–L16、L32–L89、L102–L114、L162–L1723（main `e55d33f1`）已逐字搬至 `docs/archive/historical/HANDOFF_HISTORY_2026-11-12.md` 檔尾「2026-12-06 追加搬入」。**現行接手點仍在本檔末尾**（「2026-11-25 最新接手點」＋「2026-12-05 最新接手點」）；舊 `## 0. 短版交接`、2026-11-09 快照、DEC-103／DEC-126 必讀規則提示、2026-11-10～12-05 前各 Safe Handoff 皆在分冊（規則本文以 `PROJECT_RULES.md` 為準）。
<!-- ARCHIVE_VERBATIM:END id=h0-index-sentence-orig-L8 -->

## 2026-12-07 追加搬入（STK-HANDOFF-PHASE2；階段 1→2 取代）

> 下列兩行為 `docs/HANDOFF.md`「現行接手點」段於階段 1 的撰寫時狀態與階段句（來源 main 6f7b0315 L16、L19）；⛔ 非現況，現況見 HANDOFF 現行段。

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=6f7b0315 id=h7-phase1-stage-lines lines=16,19 sha256=34a0e336dfa60c26fa699827b4df5a37bd37d99a224326a8bc5a28dce97425f9 -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-06）`gh api` 實查（FACT）：main `31ed7ab7`、規則指紋 `31ed7ab7`；之後以 LIVE 為準。
- **現行接手留言**：#1199 AI2 c7459421600（`PHASE1-1206-R1` 工作線；其後以 #1199 最新 `AI2｜` 指示為準）。階段：**階段 1 治理收口進行中**；產品施工待階段 1 驗收後；歷史 PR／分支／Actions 清理延後到正式交付後（客戶 c7459079324，以 #1199 為準）。
<!-- ARCHIVE_VERBATIM:END id=h7-phase1-stage-lines -->

## 2026-12-07 追加搬入（STK-HANDOFF-SYNC-1207；撰寫時 main 3c467e2e→54ce941f 取代）

> 下列為 `docs/HANDOFF.md`「現行接手點」段先前的撰寫時狀態句（L16）與線表（L20–L27）；來源 main 54ce941f；⛔ 非現況，現況見 HANDOFF 現行段。

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=54ce941f id=h8-state-lines-1207 lines=16,20-27 sha256=465246024f61c9d361ae7158867a63d0d6366ece56119fd5ad5b6d4a6d5a770b -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 AI2 派工與 GPT c7467912202）：main `3c467e2e`、規則指紋 `ac8ea4b7`；之後以 LIVE 為準。階段 1 舊句已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h7-phase1-stage-lines`（sha256 `34a0e336dfa60c26fa699827b4df5a37bd37d99a224326a8bc5a28dce97425f9`）。
- **線表（撰寫時；PR／驗收狀態以 LIVE 為準）**：
  | 線 | 負責 | 項目 | 狀態（撰寫時） |
  |---|---|---|---|
  | A1 | A1 | `R2-M7-CROSSPAGE-TESTS` | 寫入中 |
  | P1 | P1 | #1377 線框 | 驗收中 |
  | B1 | B1 | #1378 覆蓋清單（已合併）→ `R2-FOURAXIS-PURE` | ACTIVE（寫入 `src/compute/health/` 新檔＋tests 新檔） |
  | DATACONTRACT | AI2→GPT | `DATACONTRACT-CHIPS-TTL-LABEL`（BACKLOG 登記列） | **WAIT**：修法需改 95 個守衛 digest／還原鏈；GPT 指示「勿無授權改守衛」；責任 AI2→GPT；不得自行改守衛 |
  | HOLD 不變 | — | #1311、#1313、#1237、#1307 | 見下方 Open PR 與 HOLD 行 |
<!-- ARCHIVE_VERBATIM:END id=h8-state-lines-1207 -->

## 2026-12-07 追加搬入（STK-HANDOFF-SYNC-1207B；撰寫時 main 54ce941f→a11a4b35 取代）

> 下列為 `docs/HANDOFF.md`「現行接手點」段先前的四行（撰寫時狀態句、在途、待 GPT／本人、下一個唯一安全接手點；原行號 16,21,22,28）；來源 main a11a4b35；⛔ 非現況，現況見 HANDOFF 現行段。

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=a11a4b35 id=h9-state-lines-1207b lines=16,21,22,28 sha256=c54213b79de0f6e4d89ab00bba246f93ed2cf022f507fd8a96fc1f8ef57fc2ea -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 AI2 派工；PR 狀態以 `gh api` 實查）：main `54ce941f`、規則指紋 `aa635605`；之後以 LIVE 為準。前版撰寫時狀態句與線表已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h8-state-lines-1207`（sha256 `465246024f61c9d361ae7158867a63d0d6366ece56119fd5ad5b6d4a6d5a770b`）。
- **在途（撰寫時 draft，狀態以 LIVE 為準）**：#1390（R2 清單 C13 consumer 補列）、#1392（NSR 研究 §7 改述為 G1 已核證範圍）。
- **待 GPT／本人**：視覺 V 清單（含 V13）；`NSR-HOSTS`（#1199 c7469889761）；`RIGHTS-TWSTHR-CHIP`（#1199 c7469951777；BACKLOG 已登記）。**WAIT**：`DATACONTRACT-CHIPS-TTL-LABEL`（修法需改 95 個守衛 digest／還原鏈；GPT 指示「勿無授權改守衛」；責任 AI2→GPT）。**HOLD 不變**：#1311、#1313、#1237、#1307（見下方 Open PR 與 HOLD 行）。
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；本檔不指定產品施工項。
<!-- ARCHIVE_VERBATIM:END id=h9-state-lines-1207b -->

## 2026-12-07 追加搬入（STK-HANDOFF-SYNC-1207C；撰寫時 main a11a4b35→85fcb16d 取代）

> 下列為 `docs/HANDOFF.md`「現行接手點」段先前的四行（撰寫時狀態句、Current Task、待 GPT／本人、下一個唯一安全接手點），逐字搬入。

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=85fcb16d id=h10-state-lines-1207c lines=16,22,23,29 sha256=37b86d295add5984ea9be09b91cf958d9d056036ae6d5d61e55dd8f28a52ca86 -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 GPT c7471250225、客戶核准 c7471280909、AI2 線表 c7471366896；PR 狀態以 `gh api` 實查）：main `a11a4b35`、規則指紋 `aa635605`；之後以 LIVE 為準。前版撰寫時狀態句、在途行、待 GPT／本人行與下一接手點行已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h9-state-lines-1207b`（sha256 `c54213b79de0f6e4d89ab00bba246f93ed2cf022f507fd8a96fc1f8ef57fc2ea`）。
- **Current Task（階段 2 五線；AI2 線表 c7471366896，撰寫時；狀態以 LIVE 為準）**：P1 `R6-UI-S0`（#1394 Active Contract §14 amendment）→ S1 導覽殼＋主題 → S2；B1 `R2-FOURAXIS-DENOM`（四軸①母集；不定門檻、不接 UI）；G1 DEC-237 登錄客戶視覺核准；`OB-ASSEMBLER-G1-TESTS`（AI2 本次派工所列，未見於 c7471366896）；唯讀支援：A1 `ONEBRAIN-STAGEF-PREREQ`、D1 `FOURAXIS-23-NAMED-RULING`、G1 `G-PUSH-HOLDINGS-PATH`；O1 驗收佇列。
- **待 GPT／本人**：②③＋Stage F 合併裁示包（GPT）；`RIGHTS-TWSTHR-CHIP`（c7469951777；GPT c7470593539／c7471250225：不新增／擴大／外傳／升格，不列全線等待；官方替代接入＝換來源 Gate〔本人〕）；`NSR-HOSTS`（c7469889761；GPT 判非必要、維持 NV）。**WAIT**：`DATACONTRACT-CHIPS-TTL-LABEL`（修法需改 95 個守衛 digest／還原鏈；GPT 指示「勿無授權改守衛」；責任 AI2→GPT）。**HOLD 不變**：#1311、#1313、#1237、#1307（見下方 Open PR 與 HOLD 行）。
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；C1 目前無獨立寫入項，待命，恢復＝本批合併後 HANDOFF 同步；本檔不指定產品施工項。
<!-- ARCHIVE_VERBATIM:END id=h10-state-lines-1207c -->

## 2026-12-07 追加搬入（C-WORK-REPL-2；撰寫時 main 0bb30c45 取代）

> 下列為 Old UI First §1（L7、L19）、`docs/DECISIONS.md` 檔頭 L3 與 `docs/HANDOFF.md`「現行接手點」四行取代前的原文，逐字搬入。

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/OLD_UI_FIRST_ADAPTATION_GATE_2026-11-08.md base=0bb30c45 id=w1-oldui-s1-l7 lines=7 sha256=7df0e23c38a8090d96f328613281e390cebcec2ca71634ec17375d29f92be55e -->
每當**開始規劃新 UI2 頁面或重大功能擴充**，先依序執行五步驟。這是「先設計、後施工」的前置流程，並非要求每次重新核准已通過的 Layout。現行五頁 📊市場／🎯標的／💼持股／👤我的／🗂資料、Dark-only、Mobile-first、頂部兩列導覽已核准，**直接沿用**；只有新布局、欄位增減、分頁動線或新商業語意才啟動相應 Wireframe／Decision Gate。既有純修 bug、無頁面／能力設計變更的最小修正，按原有治理 Gate 走，不強迫製造新線框。
<!-- ARCHIVE_VERBATIM:END id=w1-oldui-s1-l7 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/OLD_UI_FIRST_ADAPTATION_GATE_2026-11-08.md base=0bb30c45 id=w1-oldui-s1-l19 lines=19 sha256=e6d7a9b0221fe817af340e8016638a377eef71683850e0a80022706a16cf8eb8 -->
- **設計與互動**：舊版資訊分組、圖表、使用者操作順序與重要例外；依已核准五頁契約重新組織，避免功能流失，不恢復 Drawer／rail／JS_V4。
<!-- ARCHIVE_VERBATIM:END id=w1-oldui-s1-l19 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/DECISIONS.md base=0bb30c45 id=w1-decisions-head-l3 lines=3 sha256=ff251bba413be897b0a3e4eaef5168e32045a10d5308957d82ab30e0e668cde8 -->
> **位階**：本檔受 `PROJECT_RULES.md` 第 0 節約束。`CLAUDE.md`（資料完整性憲法，自稱最高準則）與 `PROCESS.md` **凌駕本檔**；本檔**不修改、不重新解釋**兩者任何一條。本檔條目與兩者牴觸時，以 `CLAUDE.md` 為準，並把牴觸登記到 `docs/BACKLOG.md` 第 4 節。
<!-- ARCHIVE_VERBATIM:END id=w1-decisions-head-l3 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=HANDOFF.md base=0bb30c45 id=h11-state-lines-1207d lines=16,22,23,29 sha256=284d11714fe3c010985f241774c71bb39db423adfe03fe286642e516a083fe74 -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 GPT c7471670126、客戶核准 c7471280909／c7471691237、AI2 c7472619787／c7472916942／c7473164837；PR 狀態以 `gh api` 實查）：main `b5e271a4`、規則指紋 `aa635605`；之後以 LIVE 為準。前版撰寫時狀態句、Current Task、待 GPT／本人與下一接手點行已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h10-state-lines-1207c`（sha256 `37b86d295add5984ea9be09b91cf958d9d056036ae6d5d61e55dd8f28a52ca86`）。
- **Current Task（階段 2 五線；AI2 R8 c7472916942，撰寫時；狀態以 LIVE 為準）**：UI（P1）：S0 #1394、S1 #1406 已 merged，**S2 待開**；OneBrain（A1）：#1404（S3-a 頁底移位）→#1407（S3-b 單一 OneBrain 槽，頁底維持「⬜ 此功能尚未開放」占位）在途；四軸（B1）：#1401 已 merged；#1403（②③ scoped）→#1405（registry→calendar 對照，僅 FACT 的 ^VIX）依序跟 main，`ratio_out_of_range` 排後；測試：#1410（持股洩漏負控補強）在途（#1409 已修偶發 `0050` 誤判）；權利（G1）無依賴件，待命；驗收＝O1＋D1 非作者；未合併不得標交付。
- **待 GPT／本人**：**暗色持久記憶**（客戶核准 c7471280909 ③「明亮預設、可切換暗色並記憶」；#1406 現為 Streamlit session 內記憶、重新整理回明亮；AI2 推薦 A＝網址參數 `?theme=dark`，待 GPT 判定，c7473164837）；**Stage F**（GPT c7471670126 不採 G-F5(c)；AI2 推薦 **B0 維持 HOLD**，c7472619787，不需客戶回覆即維持現狀）；②③＋Stage F 合併裁示包（GPT）；`RIGHTS-TWSTHR-CHIP`（c7469951777；GPT c7470593539／c7471250225：不新增／擴大／外傳／升格；官方替代接入＝換來源 Gate〔本人〕）；`NSR-HOSTS`（c7469889761；GPT 判非必要、維持 NV）。**已核（FACT）**：具名守衛僅限 R6-UI S1–S3 直接相依的跟隨式更新（客戶 c7471691237：F=A，斷言強度不降、雙非作者驗收；導覽文案「📊 市場」「🎯 標的」「💼 持有」「👤 我的」「🗂 資料與設定」）；不放行任何原保留 Gate。**WAIT**：`DATACONTRACT-CHIPS-TTL-LABEL`（修法需改 95 個守衛 digest／還原鏈；責任 AI2→GPT）。**HOLD 不變**：#1311、#1313、#1237、#1307（見下方 Open PR 與 HOLD 行）。
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；C1 目前無獨立寫入項，待命，恢復＝S1 之後 S2／S3／四軸（#1403／#1405）合併後 HANDOFF 取代同步；本檔不指定產品施工項。
<!-- ARCHIVE_VERBATIM:END id=h11-state-lines-1207d -->

## 2026-12-07 追加搬入（C-WORK-REPL-3；Active Presentation Contract 現況句取代前原文，base bb7887c4）


<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=bb7887c4 id=w3-active-l61 lines=61 sha256=e43e0075c7155aa6366831ab967122c46a92c365160972db4c058b3531601501 -->
> 📌 **R6（2026-12-06；DEC-236；見 §13.1 #2～#3）**：桌機現行（DEC-146）為頂端兩列導覽、不留左 rail；R6 目標改為**桌機固定左導覽五頁＋頂列頁名／資料日期／狀態／帳號**、手機**上方五格**（取代 DEC-146 第二列橫滑）。**目前 main 實作仍是頂端兩列**（手機 drawer 已退役、零 JS；R6 稱「股票現行 drawer」為現況描述過時，事實更正見 §13 開頭）。本節 Account Area 規則（⛔ 顯示 secret／credential、⛔ 從 URL 猜登入、Auth State 只來自正式 auth contract）**保留**。
<!-- ARCHIVE_VERBATIM:END id=w3-active-l61 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=bb7887c4 id=w3-active-l322 lines=322 sha256=094b59b9eabd3ad4800a74b4297e77f61e786cea9823552e497c46b255bc4318 -->
> **事實更正（c7455170503 第 1 點）**：R6 稱「股票現行 drawer」——現況是 UI2 手機 drawer 已退役、零 JS，現為頂端兩列導覽（`tests/test_ui2_drawer_js_guard.py::test_drawer_js_is_fully_retired`）。這只是 R6 對現況的描述過時；R6 的**目標**「手機上方五格」不受影響。
<!-- ARCHIVE_VERBATIM:END id=w3-active-l322 -->

## 2026-12-07 追加搬入（C-WORK-REPL-3；PROJECT_RULES L3 限定語與 BACKLOG M7 列取代前原文，base bb7887c4）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bb7887c4 id=w3-rules-l3-nit lines=3 sha256=ace930ca70c495a4797fe37cac9b9f3b2f83bdc8a39b596318c12d254f70e585 -->
> **New UI2 正式產品目標**見 [R6 核准原件](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931) 與 `docs/DECISIONS.md` DEC-236：五頁＝📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；桌機固定左導覽、手機上方五格（避免橫捲）、明亮主題預設並可選暗色；完整資料健康集中在「資料與設定」（四軸＝取得完整度／正確性／新鮮度／OneBrain 分析完整度，加法於既有兩軸）；各投資頁頁底單一頁級 OneBrain 分析、資料與設定頁無投資 AI。導覽、主題、頁底 OneBrain 與集中資料健康依 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §13–14；視覺依[客戶核准](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471280909)；導覽文案與直接相依的跟隨式守衛範圍依[客戶核准](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471691237)。實作狀態依對應功能在 main 的程式、原生 CI 與適用的實測紀錄查證，本段**是產品目標，不是施工授權**；R6 核准原件的「未定」項（頁名程式識別碼、明暗切換機制、五格版型、頁底字數上限、色票對比驗收口徑等）不得擅填，後續客戶核准已明定者除外（導覽文案 c7471691237、視覺 c7471280909）。Data State、缺值、來源／PIT、Risk Cap、System Action 與 Digest/Evidence 安全契約不變；登入／Sheet、JS_V4 替換、路由及瀏覽器／a11y 守衛、DEC-138(2) 對比停手條件及 DEC-236「不放行」清單沿用各自授權邊界。 原 2026-11-06（Dark-only／頂部兩列）與 2026-12-06 R6 兩橫幅已於本處取代（原文逐字存於 `docs/archive/historical/PROJECT_RULES_HOT_DEDUP3_HISTORY_2026-12-06.md` 「L3」小節區塊，sha256 `784bf38a3db3592407623909e0445e59a9bddb91b113dd5a2d4348f40cc2c9d1`）（原文逐字存於 `docs/archive/historical/PROJECT_RULES_HOT_DEDUP3_HISTORY_2026-12-06.md` 「L12」小節區塊，sha256 `9aa726915dcdc1dee4926984039a1e442588e407600bf82e4d8a3f3db7c89928`）。
<!-- ARCHIVE_VERBATIM:END id=w3-rules-l3-nit -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=bb7887c4 id=w3-backlog-m7-l3308 lines=3308 sha256=e0aa1cf7290bb264e0d211ea2d2dd1787c707536656a49c8d8e77ca93efb5aa1 -->
| M7 端到端 | 加驗缺漏／過期／錯誤／截斷／跨頁一致性／恢復；「完整必要資料未具備不得宣稱整體可靠」 | Cloud 部署版本 NV；正式切換另授權 | **NV**：未找到跨頁一致性專測（只見單頁測試）；截斷／恢復情境 NV |
<!-- ARCHIVE_VERBATIM:END id=w3-backlog-m7-l3308 -->

## 2026-12-07 追加搬入（C-WORK-REPL-3b；有限自主裁決授權整合前原文，base bb7887c4）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bb7887c4 id=w3b-rules-b2a lines=1207 sha256=1066a1bc2688e8c5e2fa74a030dc129d90285aa2db802d9fc0c635f07347047b -->
- **內部自決區。** v3 §03-1 的內部自決四類（資料庫結構與搬遷排程、代碼與資料修復、框架與效能優化、品管與 CI 守衛）一律內部拍板，嚴禁向客戶拋出選擇題；「目錄如何動態拆分、資料夾如何命名、先搬哪個模組、過期代碼何時刪除」明文屬內部自決。「缺失值處理」屬內部自決，但第 40 節 §1 Fail Loud 未被鬆動：自決的是「怎麼處理」（顯式標註／raise／帶 `is_imputed` 旗標），不是「可以自己決定填一個值」。
<!-- ARCHIVE_VERBATIM:END id=w3b-rules-b2a -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=bb7887c4 id=w3b-rules-b2b lines=1457 sha256=6a3a00491a1a248a46de1ebe6e3df5e85eb8f08a9b0ec635967ae3e3cb0dee03 -->
- **B2｜內部自決區**：四類——**資料庫結構與搬遷排程**／**代碼與資料修復**／**框架與效能優化**／**品管與 CI 守衛**。新增的第一類最重要：「目錄如何動態拆分、資料夾如何命名、先搬哪個模組、過期代碼何時刪除」**明文內部自決**，一律不准問客戶，連做成選擇題丟過去都不行。「缺失值處理」屬內部自決，但**第 40 節 §1 Fail Loud 未被鬆動**——自決的是**怎麼處理**（顯式標註／raise／帶 `is_imputed` 旗標），**不是**「可以自己決定填一個值」。
<!-- ARCHIVE_VERBATIM:END id=w3b-rules-b2b -->

<!-- ARCHIVE_VERBATIM:BEGIN src=CLAUDE.md base=bb7887c4 id=w3b-claude-row lines=18 sha256=178e13be5b5d4cd7f1f9417a9dfe24232977bf7f8de354b2eaa6b18c749439bf -->
| 客戶交付模式、請示邊界、UI 草稿先行 | 第 38 節 |
<!-- ARCHIVE_VERBATIM:END id=w3b-claude-row -->

## 2026-12-07 追加搬入（C-WORK-REPL-4＋R7；base f6ada574）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f6ada574 id=w4-rules-l3 lines=3 sha256=5f3577244c9e2174b120165a7324a39b5df608146b3d9d687eab9a4b06eb6a04 -->
> **New UI2 正式產品目標**見 [R6 核准原件](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931) 與 `docs/DECISIONS.md` DEC-236：五頁＝📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；桌機固定左導覽、手機上方五格（避免橫捲）、明亮主題預設並可選暗色；完整資料健康集中在「資料與設定」（四軸＝取得完整度／正確性／新鮮度／OneBrain 分析完整度，加法於既有兩軸）；各投資頁頁底單一頁級 OneBrain 分析、資料與設定頁無投資 AI。導覽、主題、頁底 OneBrain 與集中資料健康依 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §13–14；視覺依[客戶核准](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471280909)；導覽文案與直接相依的跟隨式守衛範圍依[客戶核准](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7471691237)。實作狀態依對應功能在 main 的程式、原生 CI 與適用的實測紀錄查證，本段**是產品目標，不是施工授權**；R6 核准原件的「未定」項（頁名程式識別碼、明暗切換機制、五格版型、頁底字數上限、色票對比驗收口徑等）不得擅填，後續客戶核准已明定者除外，**僅限其實際明定項目**（導覽文案 c7471691237；視覺方向 c7471280909）；視覺細節（細部欄寬、字數、圖示／選中樣式、切換位置、色票、版位）由工程依方向細化，不得冒稱客戶逐字核准；對比不合格不得上線（逐字沿 c7471280909）。Data State、缺值、來源／PIT、Risk Cap、System Action 與 Digest/Evidence 安全契約不變；登入／Sheet、JS_V4 替換、路由及瀏覽器／a11y 守衛、DEC-138(2) 對比停手條件及 DEC-236「不放行」清單沿用各自授權邊界。 原 2026-11-06（Dark-only／頂部兩列）與 2026-12-06 R6 兩橫幅已於本處取代（原文逐字存於：`docs/archive/historical/PROJECT_RULES_HOT_DEDUP3_HISTORY_2026-12-06.md`「L3」小節區塊，sha256 `784bf38a3db3592407623909e0445e59a9bddb91b113dd5a2d4348f40cc2c9d1`、「L12」小節區塊，sha256 `9aa726915dcdc1dee4926984039a1e442588e407600bf82e4d8a3f3db7c89928`；`docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w3-rules-l3-nit`（本句原文），sha256 `ace930ca70c495a4797fe37cac9b9f3b2f83bdc8a39b596318c12d254f70e585`）
<!-- ARCHIVE_VERBATIM:END id=w4-rules-l3 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f6ada574 id=w4-rules-r6-read lines=977 sha256=535f46afb4413336229f9790d8206b25763c57a3dffdb71e71add378cabdf0e2 -->
- **R6 正式產品目標讀法**（客戶核准 CURRENT_TARGET R6，c7454799931；DEC-236）：上兩條所稱「New UI2 五頁」現行目標為📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；股票保全 OneBrain 四 Lens（大盤、產業前瞻、持股健檢、反方風險）與市場／持股 Delta，各投資頁頁底單一頁級分析。R6 是產品目標、**不放行任何 Gate**；整理驗收達成後恢復產品優先的條件由 GPT 核對（階段 1 已於 GPT c7467912202 驗收 PASS；階段 2 起依 36.6、36.7）。
<!-- ARCHIVE_VERBATIM:END id=w4-rules-r6-read -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w4-v10-hdr lines=10 sha256=c166c92229107d1cb2c0667368f03f7e7478056927aed5c24a858fb67fc98362 -->
> 決策者 客戶〔CURRENT_TARGET R6，[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)〕；整併裁示 AI2〔c7455170503〕；採用與取代鏈見 `docs/DECISIONS.md` DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準）。R6 取代 R5 及舊草案中與 R6 衝突的產品目標與「等待再確認藍圖」讀法。本規格仍是**股票案 v1.0 產品規格基準**；**R6 是目標、不放行任何 Gate，不宣稱 UI 已變更**，第十一章 HOLD 清單不變。現行 Active presentation contract 唯一入口＝[`NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md)（含 §13 R6 層）。
<!-- ARCHIVE_VERBATIM:END id=w4-v10-hdr -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w4-v10-r32 lines=19 sha256=d3d76550c1e632646ca599f0ed7ae9fe2e99014e10dd90c51f106c9b14fcfd3c -->
| 3.2 :42 | What-If 在 🎯標的（唯讀記憶體、合成輸入、禁止寫 Sheet／下單） | What-If 列於「持有」（配置穿透、重疊／集中度、替代標的）；標的新增同類比較 | 取代（位置）；唯讀／不寫／不下單**保留**；是否兩頁皆有＝**未定**；同類比較在股票案的定義＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w4-v10-r32 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w4-v10-r6c lines=23 sha256=d50532f3fc659973fb3062531095cae9be1a6f30ea0bb173776a878844154c29 -->
| 第六章 :67 | 「不增加新的正式狀態列舉」；Level 0–2 | 缺值／過期／衝突／未核權利／未接線／未評估分列 | 補充（潛在衝突）：「衝突」「未核權利」若需新列舉須先過 DEC-124／FieldVM Gate＝**未定**；Level 0–2 與四軸對應＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w4-v10-r6c -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w4-v10-r83 lines=25 sha256=409064ac5f62a93b35bd2766997415f465e61ca4041f5792a78cdc5713549254 -->
| 第八章 :83 | 首屏 Text Budget（≤3 句且<100 字）；證據「預設展開」 | 頁底頁級分析：先核心結論，再條件／反證／來源**按需** | 取代（「預設展開」與「按需」衝突；展開方式須原 Active Contract／線框 Gate）；字數預算在頁底是否沿用＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w4-v10-r83 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w4-v10-r35 lines=22 sha256=97d2acc55a67b7b192cd9712b3270ede125de4e44c613be0274d4d33f274d86c -->
| 3.5 :51 | 固定八項「資料可得性／新鮮度」 | 資料與設定：全站唯一總覽；四軸（取得完整度／正確性／新鮮度／OneBrain 分析完整度）；三層 UI；逐來源明細；不呼叫投資 AI | 補充：八項為最低集、不是全站母集；覆蓋清單「待盤點」＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w4-v10-r35 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_V1_0_ACTIVE_PRESENTATION_CONTRACT_DELTA_2026-11-24.md base=f6ada574 id=w4-delta-l5 lines=5 sha256=7007f640172a5ca5588c70e46def8e707666e4b5447938ccbef19bfe02a53e78 -->
> 📌 **2026-12-06 R6 讀法（STK-R6-INTEG；append-only，下表與下文一字未動；決策者 客戶〔[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)〕；DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準））**：本檔仍是 DIFF、**不是契約覆寫**；R6 取代 R5 及舊草案中與 R6 衝突的產品目標，**不放行任何 Gate、不宣稱 UI 已變更**。對下表的影響：①「五頁與 390 首屏」「OneBrain 首屏」列：R6 的 OneBrain 位置為**各投資頁主功能下方、桌機頁底全寬**（先核心結論、再按需展開），取代下表「OneBrain 移首屏／證據預設展開」的新目標；頁名目標為市場／標的／持有／我的／資料與設定；桌機左導覽、手機上方五格、明亮預設屬 R6 目標層，**須經原 amendment 程序**；「不擅動 navigation」的**現行**邊界在 amendment 落地前仍有效。②「🎯 What-If」列：R6 將 What-If 列於「持有」，是否兩頁皆有＝**未定**。③「Level 0–2」「Delta Strip」「欄位語意」「Cache／開頁」「LINE 與 v1.1」列：無衝突，R6 補充見 Active Presentation Contract §13 與 V1.0 規格文首〈R6 對映〉。④下方 Owner／Gate 的 A／B／C／Work 分工為 11-24 快照＝歷史錨點；R6 後為五線動態平行（單 writer）。現行 Active presentation contract＝[`NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`](NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md)。
<!-- ARCHIVE_VERBATIM:END id=w4-delta-l5 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w4-active-l318 lines=318 sha256=b40241618b27921e4e302aec5481f61ae945fcfacac8b3da73e6bbdf4ae7fece -->
> **來源與地位**：CURRENT_TARGET R6（客戶核准，[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)）取代 R5（[c7216114645](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7216114645)）及舊草案中與 R6 衝突的產品目標與「等待再確認藍圖」讀法；整併裁示 AI2 [c7455170503](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7455170503)；P1 對映表 [c7455159828](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7455159828)；採用與取代鏈＝`docs/DECISIONS.md` DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準）。
<!-- ARCHIVE_VERBATIM:END id=w4-active-l318 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w4-active-r4 lines=333 sha256=539fa8d9f5bd495c7ea4799e637be6ce5826b54957b76ff2f66481f125ee0a7b -->
| 4 | §3.3 💼 持股 | 「持有」：成本、報酬、配置、健檢；配置穿透、重疊／集中度、替代標的、What-If | **補充**；What-If 原列 🎯標的（V1.0 規格 3.2），R6 列於「持有」，是否兩頁皆有＝**未定**；唯讀記憶體、不寫 Sheet、不下單；真持股／OAuth／Sheet HOLD 不變 |
<!-- ARCHIVE_VERBATIM:END id=w4-active-r4 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w4-active-l350 lines=350 sha256=dafccb8bd4160fb1c91a94d96400673da4eb36ebac480659a70904c0de26eecc -->
短中長精確視窗（沿股票 DEC-142，不是固定 3/6/9 月；精確視窗另核）；新鮮度門檻與覆蓋口徑；刷新頻率、通知途徑、預測驗證門檻；全站監控覆蓋清單（待盤點）；What-If 落點（標的或持有或兩者）；通知設定與稽核入口落點；四 Lens 與「每頁單一頁級分析」的對應；頁底 OneBrain 字數預算；「持有」頁的程式識別碼是否更名（`PAGE_IDS` 與頁名標籤分開）；資料與設定頁的設定項目清單；C-tier 前瞻研究兩份互相取代（`NEWUI2_C_TIER_RESEARCH_SCOPE…` vs `…FORWARD_RESEARCH_VALIDATION_PLAN…`）R6 未指明沿用哪份，具體研究切片（C-R1～R4）**不視為已重啟**，依原 Gate 另行派工（c7455170503 第 3 點）。
<!-- ARCHIVE_VERBATIM:END id=w4-active-l350 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w4-active-l91 lines=91 sha256=9e766d6dcb1464382afe3e56283316c458e7f1c8a4888ef28b3ce4aa5badc775 -->
> 📌 **R6（見 §13.1 #4）**：R6 頁名定為「持有」（成本、報酬、配置、健檢；配置穿透、重疊／集中度、替代標的、What-If）。What-If 原列 🎯標的（V1.0 規格 3.2），R6 列於「持有」，是否兩頁皆有＝**未定**。唯讀記憶體、不寫 Sheet、不下單；真持股／OAuth／Sheet HOLD 不變。
<!-- ARCHIVE_VERBATIM:END id=w4-active-l91 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=f6ada574 id=w4-backlog-l3310 lines=3310 sha256=c646b7348de74b3941e9c3d8832aac224b4078a8f03389fc361a41d98c84b388 -->
**R6 明說「未定」（表中不填，保持未定；P1 §3 原列）**：短中長精確視窗；新鮮度門檻與覆蓋口徑；刷新頻率／通知途徑／預測驗證門檻；全站監控覆蓋清單（待盤點）；手機五格落地方式；色票對比驗收口徑與明暗切換機制；頁底 OneBrain 字數上限；四 Lens 與頁級分析對應；What-If 落點；通知設定／稽核入口落點；「持有」頁程式識別碼；資料與設定頁的設定項目；基金 F5（非本 repo）。
<!-- ARCHIVE_VERBATIM:END id=w4-backlog-l3310 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=f6ada574 id=w4-handoff-l16 lines=16 sha256=e6ad37627af27db6ba8eb7741e3a1a86063bad9ca2a61c25fb32b98ce7afe1bc -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 GPT c7473634846、c7473882310、AI2 c7472916942／c7472619787；PR 狀態以 `gh api` 實查）：main `0bb30c45`、規則指紋 `aa635605`；之後以 LIVE 為準。前版撰寫時狀態句、Current Task、待 GPT／本人與下一接手點行已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h11-state-lines-1207d`（sha256 `284d11714fe3c010985f241774c71bb39db423adfe03fe286642e516a083fe74`）。
<!-- ARCHIVE_VERBATIM:END id=w4-handoff-l16 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=f6ada574 id=w4-handoff-l22 lines=22 sha256=1c1f3f0f9eb5b37e434378c6a1f1737f0b94ebcf52d0c858b3a71042bc7c39af -->
- **Current Task（階段 2 五線；AI2 R8 c7472916942，撰寫時；狀態以 LIVE 為準）**：UI（P1）：S0 #1394、S1 #1406 已 merged；**S2 #1412**（導覽頁名＝持有／資料與設定）在途；OneBrain（A1）：#1404（S3-a）已 merged；**#1407**（S3-b 單一 OneBrain 槽，頁底維持「⬜ 此功能尚未開放」占位）在途；四軸（B1）：#1401、#1403、#1405 已 merged；**#1413**（四軸狀態 View Model，B-FOURAXIS-VM-S1）在途，`ratio_out_of_range` 排後；測試：#1409（修偶發 `0050` 誤判）、#1410（持股洩漏負控補強）已 merged；文件（C1／Work 專項，GPT c7473882310 P0）：**#1414**（C-WORK-REPL-1 首批：PROJECT_RULES 檔頭、§41）、C-WORK-REPL-2（Old UI First §1、DECISIONS 檔頭、本檔）在途；權利（G1）無依賴件，待命；驗收＝O1＋D1 非作者；未合併不得標交付。
<!-- ARCHIVE_VERBATIM:END id=w4-handoff-l22 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=f6ada574 id=w4-handoff-l30 lines=29 sha256=cb35119a0fa335e72ae8f454c258f4d65a3cd23e060109663547f4abe694bf2a -->
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；C1 目前在做 C-WORK-REPL-1／2（文件取代專項，GPT c7473882310），之後待命，恢復＝S2／S3／四軸 VM（#1412／#1407／#1413）與文件專項合併後 HANDOFF 取代同步；本檔不指定產品施工項。
<!-- ARCHIVE_VERBATIM:END id=w4-handoff-l30 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=f6ada574 id=w4-backlog-flaky lines=3606 sha256=8252dc2b38c537b81f9a8a10abe9d7866cc7089bfc460baea3db2471502ac85e -->
| **FLAKY-P3-HOLDINGS-ID-HASH** | **FACT**（AI2 轉述）：#1401 head `bb4495c5` run `47754008871`，Fast 唯一失敗 `tests/test_p3_holdings_shell.py::test_logged_out_screen_has_no_holdings_value_zero_or_count`，`AssertionError ('p4_hold','0050')`；`'0050'` 出現於 Streamlit 元件 id 雜湊字串（`$$ID-…-ui2_nav`）內；同 head 本機單跑 1 passed；main `3539d859` 綠；平台 rerun 403。測試斷言為 `bad not in text`（子字串比對，`bad` 含 `"0050"`；測試檔 L170），`text` 取自 `proto` 字串化（L160），故元件 id 雜湊含 `0050` 即會誤判。**INFERENCE**：疑為雜湊碰撞，非持股資料外洩；斷言對元件 id 雜湊不穩健。**NV**：實際 proto 失敗字串全文、是否為具名守衛（是否屬 Gate 保護測試）、他處同型斷言（如 L199 `0050`、`2330`）是否同樣易碎。 | **已由 #1409（`6688d34c`）修測試；#1410 補負控待合；GPT 確認待 c7474263104**（**P2**） | TBD | #1409 以精確格式 `$$ID-<32hex>-<key>` 剔除元件 id 後再比對，既有檢查項不減（O1 c7474253170、GPT c7474263104 事後確認待）；若 GPT 判屬須客戶裁示之守衛則回復並送裁；**不得放寬斷言**；需 D1／O1 非作者驗收；不是施工授權。 |
<!-- ARCHIVE_VERBATIM:END id=w4-backlog-flaky -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w5-active-r10 lines=339 sha256=e7c1932e52bc9c98fef5c2ba43c37ac7d3b4ab48af142b37a45f6e509d2c7bbe -->
| 10 | §7 `🤖 OneBrain Outlook`（位置：今日主要風險之後、Primary 圖之前；DEC-157 同序）；歷史草案「資料頁也有分析此頁」 | 各投資頁主功能下方單一頁級分析（桌機頁底全寬；先核心結論，再條件／反證／來源按需）；不建每頁獨立 AI；設定／資料頁無投資 AI | **取代（位置）**＋**取代（資料頁 AI 入口）**；§7「不得創造 canonical data／覆寫 Risk Cap／System Action／建立第二套 action authority」「讀完整 Digest」**保留**；AI-off 仍須可用。頁底字數預算（V1.0 規格「≤3 句、<100 字」）是否沿用＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w5-active-r10 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w5-active-l379 lines=379 sha256=5abd2670e0ef2280f3b2071c1ac1e4eea46fbfb15310bca8373f214183ce06aa -->
| — | 延續：R6 五頁名稱（市場／標的／持有／我的／資料與設定）、8＋4 格線、頁首資料日期／狀態／帳號、各頁必要健康入口 | 〔客戶〕不重問 | 頁名顯示字落地若需改 `shared/ui2_contract/pages.py` 與其守衛（`tests/test_ui2_registration_and_boot.py` 等），屬 `src/ui2/shell/**` 以外的寫入，須 AI2 另核寫入範圍；`shared/ia_nav4.PAGE4_LABELS`（Legacy 共用）不得動 |
<!-- ARCHIVE_VERBATIM:END id=w5-active-l379 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md base=f6ada574 id=w5-v10-r31 lines=17 sha256=b20646f86fe9ff7df450ec6843738784b377c657b342da636b107f82404b019a -->
| 3.1 :37,:39 | 目標首屏③OneBrain 四主題膠囊；日 K／核心指標卡次序（DEC-157） | 各投資頁主功能下方單一頁級分析，桌機頁底全寬，先核心結論再按需展開；市場首屏短摘要（今日變化、關鍵風險／觀察、可用性） | 取代（OneBrain 位置：首屏→頁底）；DEC-157 順序與 R6 同向＝保留；Delta Strip 保留；「首屏」稱呼是否仍適用＝**未定** |
<!-- ARCHIVE_VERBATIM:END id=w5-v10-r31 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=f6ada574 id=w5-handoff-l24 lines=23 sha256=68caf882a20222333c009449e7f4a6fd2ce8b79dabfa2ec688c03fadab471e10 -->
- **待 GPT／本人**：**暗色持久記憶**（客戶核准 c7471280909 ③「明亮預設、可切換暗色並記憶」；#1406 現為 Streamlit session 內記憶、重新整理回明亮；GPT c7473634846：session 記憶可作 S1 中間切片，但**不算已滿足**刷新後偏好記憶、不得選 C 結案；A＝網址純 UI 偏好提案可先按既有安全範圍做設計差額〔不得從 URL 猜帳號／寫私資料〕，新增儲存／依賴／路由若觸具名 Gate 才送最小裁決；不授權新機制上線）；**Stage F**：GPT c7473634846 採 **B0 維持實際 caller HOLD**，不以僅 TWII 代完整母集；缺口／分母／合法來源沿原解阻；②③＋Stage F 合併裁示包（GPT）；`RIGHTS-TWSTHR-CHIP`（c7469951777；GPT c7470593539／c7471250225：不新增／擴大／外傳／升格；官方替代接入＝換來源 Gate〔本人〕）；`NSR-HOSTS`（c7469889761；GPT 判非必要、維持 NV）。**已核（FACT）**：具名守衛僅限 R6-UI S1–S3 直接相依的跟隨式更新（客戶 c7471691237：F=A，斷言強度不降、雙非作者驗收；導覽文案「📊 市場」「🎯 標的」「💼 持有」「👤 我的」「🗂 資料與設定」）；不放行任何原保留 Gate。**WAIT**：`DATACONTRACT-CHIPS-TTL-LABEL`（修法需改 95 個守衛 digest／還原鏈；責任 AI2→GPT）。**HOLD 不變**：#1311、#1313、#1237、#1307（見下方 Open PR 與 HOLD 行）。
<!-- ARCHIVE_VERBATIM:END id=w5-handoff-l24 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f6ada574 id=w6-rules-l981 lines=981 sha256=e4f975d878a1f87dd037af71ee966debeb473eb2f9146a064204aa7e91395482 -->
- **V2 游標**（c7439246741）：基金 V2 雙軌游標限縮試行；股票維持既有游標／CORE／DEC-GATE／RECONCILE／WAKE 與靜默規則，**未擴用**，待基金試行驗證後另行確認。（有條件的未結義務：基金試行驗證後另行確認前，不擴用。）
<!-- ARCHIVE_VERBATIM:END id=w6-rules-l981 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=f6ada574 id=w6-rules-l982 lines=982 sha256=c6b342aafb1157869e8a43e5b85bae4019a9027fa8aaeb2655cf10f0236520d3 -->
- **兩件事分開讀（不互相證明）**：①基金 V2 雙軌游標的**舊限縮試行**（c7439246741；股票未擴用，待基金試行驗證後另行確認——上條原義不變）；②c7452801739（客戶 2026-12-06 核准「GPT 排程雙軌解阻取代制」，客戶原話「聽你的建議」）＝**股票獨立經客戶核准**的 GPT 執行機制，**不是**舊基金試行的 PASS，也不是自動擴用舊試行。原游標 c7414915167、RECONCILE 禁 WAKE、pending／last_wake 與具名 Gate 不變。
<!-- ARCHIVE_VERBATIM:END id=w6-rules-l982 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=f6ada574 id=w7-active-l190 lines=190 sha256=db756593e37684571ef4c46a21acda1e010afd435b297547373f9d51f9a4ba2f -->
> 📌 **R6（2026-12-06；DEC-236；見 §13.1 #10）**：R6 目標＝各投資頁**主功能下方**單一頁級 OneBrain 分析（桌機頁底全寬；先核心結論，再條件／反證／來源按需），**不建每頁獨立 AI**；**設定／資料頁無投資 AI**。本節現行位置（今日主要風險之後、Primary 圖之前；DEC-157）仍是現行契約，R6 位置須經原 Active Contract／線框 Gate 與 amendment 才落地，**不得以本註直接改 UI**。本節「不得創造 canonical data／覆寫 Risk Cap／System Action／建立第二套 action authority」「讀完整 Decision Digest」**保留**。
<!-- ARCHIVE_VERBATIM:END id=w7-active-l190 -->

## 2026-12-07 追加搬入（C-P0-DOCS-R7-CLOSE；base ed8ed105）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1647 lines=1647 sha256=ebe2550a56a0ec261f811134fbfb5be0c5931eeef50d777ec3239e6975796433 -->
**標準 default 回應**:user 沒明確指派時 → **停手等指令**,不主動找事。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1647 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1649 lines=1649 sha256=38c0d3a5e3857de66c9d42da5f21017e496fda93b7b49868f0c7965c19a82891 -->
📌 現行讀法（AI2，2026-12-05）：「指派」含客戶／GPT 已授權工作池內的合法 READY 項（依第 36 節 Governance Sync V1.0 與第 37 節 Token 節流第 9 條）；BACKLOG／CLAUDE.md 待議標籤本身不構成觸發（上列禁止的提議模式不變）。接續順序見第 37 節（原 PROCESS §3）。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1649 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1653 lines=1653 sha256=32f07931e211190f3830465f72e2a2d30df98b0bf89f1cf60e8f990dc8e5ec58 -->
- **客戶交付模式的內部閉環不是找事授權**：第 38 節（原 §-1.5）第一條的觸發句是「**每當客戶提出任務時**，AI 總管必須自動在內部跑完以下完整生命週期」，前置條件是「客戶提出任務」——它是**接單後的執行規範**，**不是**「自己找事做」的授權。本閘門「動不動工」**完全保留**：內部閉環在「允許動工的觸發」成立之後才啟動；user 沒指派時，標準 default 仍是**停手等指令**，不得以「虛擬公司要跑完整生命週期」為由主動開新工。理由：第一條的動詞是「跑完**這個任務**的生命週期」，不是「巡邏找任務」；內部自決區列的全是「**修**」，語意上都掛在一件已存在的任務底下；若讀成「授權主動開工」，會架空上列五條禁止的提議模式，而 user 2026-06-24 的指示未被撤銷。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1653 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1130 lines=1130 sha256=575a5b7b1c1621c785629809aff97d1968dff00c3636eca616b289a2e8ee675d -->
- v1 第一條的前置條件是「每當客戶提出任務時」——本節是接單後的執行規範，不是「自己找事做」的授權。第 39 節的「動不動工」閘門完全保留：內部閉環在第 39 節「允許動工的觸發」成立之後才啟動；user 沒指派時，standard default 仍是停手等指令，不得以「虛擬公司要跑完整生命週期」為由主動開新工。「任務」「指派」在現行治理下的涵蓋範圍（含客戶／GPT 已授權工作池內的合法 READY 項）以第 39 節為準。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1130 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1670 lines=1670 sha256=8ab187884d1418620d1475ab90539582ea22dbd9afb5ea19156279c29e5dcf46 -->
user 沒指派、沒有實際 bug／測試錯誤 → **停手等指令**。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1670 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1407 lines=1407 sha256=5bc029dd4997ce1580d82c7615bfd50c8096e20be3bc03a5c1f276e767faa186 -->
| 主動找事做（沒有任務、沒有 bug 觸發） | **不做**（停手等指令） | 第 39 節＋38.1（A-2） |
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1407 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1418 lines=1418 sha256=5400dcff9bf65809f4358e7a3f6c2f7e4129541470f9175e7effd6aff71a3d83 -->
| 「全站掃一輪孤兒檔／重複取數」這件事本身 | **不做**（巡邏型工作，停手等指令） | 第 39 節（GC 判定 3(2)） |
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1418 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l1664 lines=1664 sha256=30bbab0f35875c36f2176116abf3c12bf0293e880ff8a34268ed106624b57a67 -->
**張力是真的**：v3 §01-2 用的是「**必須自動執行清理**」，39.1 用的是「**user 沒明確指派時 → 停手等指令**」。兩者照字面同時執行，會得到「一邊要我主動清、一邊要我不要主動」。**判定如下，(1)–(4) 四條缺一不可。**
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l1664 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=ed8ed105 id=w8-rules-l97 lines=95 sha256=bd4a464ee31aa67f984616ce4ade7b43036de02b7bfa8615ba3f4c714140c622 -->
7. **限定**：只在已指派或已核准範圍巡航（DEC-002、DEC-006、DEC-015）；擴大的是「不必問客戶」、不是「不必派工」（DEC-001；衝突以第 37.9 節為準）；本批外新發現只登記、不夾帶（第 12 節）。
<!-- ARCHIVE_VERBATIM:END id=w8-rules-l97 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l8 lines=8 sha256=871f3b94cd77f12394885d720fc7f94804d1e8d882aae3ae7fceda4b7a98e02e -->
股票應有分類：全球市場（台美指數/成交量/波動率/匯率）、總經（利率/通膨/就業/PMI/貨幣供給）、市場籌碼（外資/投信/自營商/融資券）、產業（分類/報酬/資金/需求）、行情（OHLCV/歷史/除權息）、基本面（營收/獲利/財報/現金流/負債/估值）、持有（數量/成本/交易/報酬/配置）、決策證據（訊號/正反證/風控）；產品分類不取代 DEC-209 既有八項/適用監控範圍。保留四 Lens、六領域原架構與 DEC-156 紅漲綠跌平盤灰。Sheets portfolios 原 name/ticker/lots/avg_price/updated_at，真 OAuth/持有/寫入、零持有契約仍原Gate；#1418 58+19 Copy 待逐列裁；#1422 URL方案仍設計未核上線；桌機grid平台拒絕、Stage F/caller、#1311/#1313/#1307/#1237 既有 HOLD不變。原 R6 UI c7471280909、有限授權 c7477616655、統一 c7477857810、記憶核證 c7477799623；原V1.0及Active Contract屬在途C1單writer，本文不直接修改其受保護原文。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l8 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l23 lines=23 sha256=4c156d53673d3fbd7f090346433f9ac6b6199c47e09d717ddba0986f7b342c3e -->
五頁市場／標的／持有／我的／資料與設定；桌機左導覽、核心圖表8欄＋重點4欄、頁底兩欄之後全寬單一 OneBrain 槽；手機上方五格、320px自然折行無橫捲、內容單欄。明亮預設、暗色與刷新偏好分列，兩案沿各自已核色票及安全限制，不強制同碼。每投資頁首屏摘要、核心圖表、詳細資料、頁底白話分析；資料與設定無投資AI。現行ID不因改名而遷移。標的同類比較按產業/可比商業模式（股票）或資產類型、級別、幣別、基準（基金）。市場/持有/我的的標的可跳標的頁；提醒跳對應分析，健康警示跳資料與設定明細。**V1.0 必達返回原頁保留原篩選條件；捲動位置非 V1.0 必達，有餘裕再做**。不把私人資料/帳號/交易放網址，導航、持久化仍依原 Gate。三層資訊：首屏摘要固定、完整明細按需展開、進階脫敏診斷預設收合；重要缺漏/風險不藏第三層。雙版/viewport/可及性及非色彩辨識依原驗收。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l23 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l27 lines=27 sha256=d60e1469c699dc97de44bab53340f559ead1807a8ee7425f11c72a4fda204e98 -->
應有資料產品清單按各案下列分類；獨立需求母集與來源台帳、合法可用母集、實際取得、分析合格證據四者不可混用。逐項唯一識別（標的/級別/資料面向/觀測窗/頻率及必要欄），同需求多來源只計一次，來源健康分列。已定義但無合法來源仍列需求缺口，不因缺漏縮分母；不得因此觸發未核取數。未定母集/分母0不可計比例、不可顯示0/0或100%；真0須有證據。取得完整度=實際取得的必要項目/已定義的應有項目；ok缺來源/日期等證據者可列取得但另列證據缺漏及不可用，缺狀態列獨立揭露，非0或成功；可供分析項目數另列。既有未裁定VM數值口徑先維持，不以本目標越過公式/文案 Gate。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l27 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l40 lines=40 sha256=72c5602787abce35d4685a3281460fbfbc1b9ad5800c6b0cc8249304ef596bdd -->
每案唯一核心，資料層提供合法證據ledger→分域包（總經、市場、產業/資產、標的、持有、反方風險）→分批/快取/增量→統一跨域核對→各頁輸出；不自行上網/取數/寫資料或改規則。每投資頁白話：目前變化、為何、短中長展望、支持/反證、本人影響、替代與風險、下一步、重新評估時點及條件。摘要預設最多五項、每項1–2句（不覆寫原更嚴的適用文字契約），明細與證據可展開；每結論追溯ID、版本、日期/限制。跨頁同證據版本結論一致；不同時間窗/條件造成差異須說明，正式風控優先，不以AI覆寫。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l40 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l53 lines=53 sha256=d580590522759b9efab9610ef457a52b6cc26d0cd5a4dd1f54d9462317992c5b -->
歷史蒐集目標股票日行情5年以上、基金NAV5年或成立至今、總經10年以上、財報20季或合法可得範圍，非硬湊資料或新取數權利。正式規則必要的PIT/發布時點、樣本外與滾動驗證不得延後；保留原判斷及資料版本、不使用未來資料、不事後改寫。逐規則方向正確率、漏報/誤報、預警提前時間、報酬/回撤/成本/適用基準/跨景氣穩定性；未核金融門檻、績效標準及樣本量不自造。完整回測介面V1.1、進階V2.0。必要測試：缺漏/空狀態/權利fail-closed、UI Top-N不截證據、跨頁一致/篩選返回、新標的未點擊零AI呼叫、快取隔離/失效、累積變動、提醒遲滯/升級、帳務對帳與事件、兩主題/適用viewport/非色彩/真機NV、原非作者O/D/P/G及exact-head CI、main後驗、正式上線獨立驗收。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l53 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l60 lines=60 sha256=06740936af827e332a0727f762b90efe49c5c803a805bf31d5321c20396e50b9 -->
- 白話文案逐列（股票58原因碼+19標籤，基金原Copy及八原因/衝突等），新詞需原Copy Gate；「應有項目數」「尚無法判定」「資料適用範圍不符」「有資料的分析段數」等不得改變機器語意，不把有值當已完成分析。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l60 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md base=ed8ed105 id=w8-r7-l61 lines=61 sha256=d141735756cfa6e70f9080432c326b76cc589333927c380248783ca9e43e9005 -->
- 各案實際版面/偏好機制、跨頁返回篩選的最小安全實作及實測；捲動位置非必達。保留已核主題方向與各案獨立具名Gate。
<!-- ARCHIVE_VERBATIM:END id=w8-r7-l61 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=ed8ed105 id=w8-active-r12 lines=341 sha256=ad002e20f485c5054744f96004730019296a0ef7692073b83aef233046c5beca -->
| 12 | 本檔「Dark-only」相關條文（第 7 行等）與 DEC-138／142 | 明亮預設（#F5F7FA／#FFFFFF／#172B45…）、可選暗色；台股紅漲 #C62828、綠跌 #15803D；警戒 #B45309、錯誤 #B91C1C、未知 #64748B；不以色彩單獨傳意 | **取代（主題目標）**；DEC-138 (2)「Light 若可達且對比不合格須停手」**保留為驗收條件**；明暗切換機制、對比驗收（R6 原文：色票／對比／既有 K 棒語意須依原適用視覺契約驗收及合法修訂；「依 WCAG 4.5:1」為 AI2 裁示 c7455170503 第 4 點的內部決定，非客戶核准的 R6 原文）屬一般工程細節，實作時決定並寫 PR；K 棒色（DEC-156）依 R6 色票透過 DEC-236 取代鏈落地、DEC-156 原文保留 |
<!-- ARCHIVE_VERBATIM:END id=w8-active-r12 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=ed8ed105 id=w8-backlog-l3636 lines=3636 sha256=45d72e44a3c4f8b182a1a91fd1bad03ac3cac4b83061a098ee2f4d3644cf8790 -->
| **R7-S10-COPY** | 白話文案：股票 58 原因碼＋19 標籤與空狀態 9 題**已核**（GPT c7479834491；客戶 A3 c7480644972：未列改寫者用原稿、列改寫者用 GPT 版），#1418 對照表不再待裁；仍待：基金原 Copy／八原因／衝突、未審新詞需原 Copy Gate；「應有項目數」「尚無法判定」「資料適用範圍不符」「有資料的分析段數」不得改變機器語意，不把有值當已完成分析（R7 §10 第 5 點）。文案核准不等於版面驗收。 | **已核範圍；施工／驗收待續** | B1→GPT／P1 | 第二組逐列對映、具名契約與實測仍須核；有合法可信 VM 才按核准映射呈現，缺證才顯示無法判定；未核聚合維持無法判定 |
<!-- ARCHIVE_VERBATIM:END id=w8-backlog-l3636 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=ed8ed105 id=w8-handoff-l24 lines=24 sha256=0b6d7b4310c22ee3e313bfebb9340848e8a1f19acbb98821e2ba4c9e434a4b08 -->
- **待 GPT／本人**：**暗色持久記憶**（客戶核准 c7471280909 ③；#1406 現為 Streamlit session 內記憶、重新整理回明亮，**尚不算已滿足**）：客戶已於 c7480537551 核准單一 theme 網址白名單（僅外觀；非法／重複值回明亮、不回顯；不含帳號／持股／交易／OAuth／其他偏好），**實作與驗收未完成**（BACKLOG `R7-THEME-URL-1422`）；**Stage F**：GPT c7473634846 採 **B0 維持實際 caller HOLD**，不以僅 TWII 代完整母集；缺口／分母／合法來源沿原解阻；②③＋Stage F 合併裁示包（GPT）；`RIGHTS-TWSTHR-CHIP`（c7469951777；GPT c7470593539／c7471250225：不新增／擴大／外傳／升格；官方替代接入＝換來源 Gate〔本人〕）；`NSR-HOSTS`（c7469889761；GPT 判非必要、維持 NV）。**已核（FACT）**：具名守衛僅限 R6-UI S1–S3 直接相依的跟隨式更新（客戶 c7471691237：F=A，斷言強度不降、雙非作者驗收；導覽文案「📊 市場」「🎯 標的」「💼 持有」「👤 我的」「🗂 資料與設定」）；不放行任何原保留 Gate。**WAIT**：`DATACONTRACT-CHIPS-TTL-LABEL`（修法需改 95 個守衛 digest／還原鏈；責任 AI2→GPT）。**HOLD 不變**：#1311、#1313、#1237、#1307（見下方 Open PR 與 HOLD 行）。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w5-handoff-l24`，sha256 `68caf882a20222333c009449e7f4a6fd2ce8b79dabfa2ec688c03fadab471e10`）
<!-- ARCHIVE_VERBATIM:END id=w8-handoff-l24 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=ed8ed105 id=w8-handoff-l16 lines=16 sha256=86d2c626bd3e8ef65f68ed67d5b426bd4ddfc446cb3f2f028744c209617c64f9 -->
> 本段只寫現況與下一個唯一安全接手點；不是 QA PASS，不授權任何 Ready／merge／deploy，不解除任何 Gate。**main／規則指紋／PR 狀態一律 LIVE 重查**；下列為**撰寫時**（2026-12-07）狀態（FACT，出處 #1199 GPT c7473634846、c7473882310、c7477857810、c7479212103、AI2 c7472916942／c7472619787、c7479384266；PR 狀態以 `gh api` 實查）：main `add02313`、規則指紋 `1f5145e6`；之後以 LIVE 為準。本行撰寫時狀態句前版原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l16`（sha256 `e6ad37627af27db6ba8eb7741e3a1a86063bad9ca2a61c25fb32b98ce7afe1bc`）。前版撰寫時狀態句、Current Task、待 GPT／本人與下一接手點行已取代，原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `h11-state-lines-1207d`（sha256 `284d11714fe3c010985f241774c71bb39db423adfe03fe286642e516a083fe74`）。
<!-- ARCHIVE_VERBATIM:END id=w8-handoff-l16 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=ed8ed105 id=w8-handoff-l23 lines=23 sha256=84fb008fbfb848c66fefbfe5357e2a55357aed60d672e653dab5a9cf9c783a45 -->
- **Current Task（階段 2 五線；撰寫時；狀態以 LIVE 為準；前版原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l22`，sha256 `1c1f3f0f9eb5b37e434378c6a1f1737f0b94ebcf52d0c858b3a71042bc7c39af`）**：UI（P1）：S0 #1394、S1 #1406、S2 #1412、S3-b #1407 已 merged；#1422（明暗主題設計核證稿）、#1423（A-CONTRAST-FIX）、#1425（新標的零 AI 呼叫守衛）、#1426（跨頁返回設計稿）、#1427（OneBrain 持有輸入守衛 R7-ES-S4）已 merged；#1429（R7 §10 獨立分母盤點草稿）、#1430（320／390 無橫捲量測守衛）、#1431（通知／外觀偏好 IA 線框稿）撰寫時為 open draft；客戶已核准 #1422 單一 theme 網址白名單與 #1426 四個 session 鍵（c7480537551），**實作與驗收未完成**，見 BACKLOG `R7-THEME-URL-1422`、`R7-RETURN-KEYS-1426`；OneBrain（A1）：#1404 已 merged；四軸（B1）：#1413、#1416、#1418 已 merged，軸級聚合規則未決見 BACKLOG `FOURAXIS-AXIS-AGGREGATION-OPEN`；測試：#1409、#1410、#1417、#1420、#1421 已 merged；文件（C1／Work 專項 P0）：C-WORK-REPL-1／2／3（#1414／#1415／#1419）已 merged，**REPL-4＋R7＋C-SYNC-1207D＋C-1428-FIX 併批**（#1428；GPT c7480496477、c7480714433、c7481495406 差額已原處整合）；權利（G1）待命；驗收＝O1＋D1 非作者；未合併不得標交付。
<!-- ARCHIVE_VERBATIM:END id=w8-handoff-l23 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=ed8ed105 id=w8-handoff-l30 lines=30 sha256=e9041e2a3dff921bcbacf3fce1ac0bfb943932f448c432cfeed5a784b22486f9 -->
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；C1 目前在做 #1428（REPL-4＋R7＋C-SYNC-1207D＋C-1428-FIX；文件取代專項，GPT c7473882310／c7477857810／c7480714433；R7 c7479212103），之後待命，恢復＝在途產品 PR（#1429／#1430／#1431 等）合併後 HANDOFF 取代同步；本檔不指定產品施工項。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l30`，sha256 `cb35119a0fa335e72ae8f454c258f4d65a3cd23e060109663547f4abe694bf2a`）
<!-- ARCHIVE_VERBATIM:END id=w8-handoff-l30 -->

## 2026-12-07 追加搬入（C-P0-R2；base eac2e765）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l1642 lines=1642 sha256=a0a1f418d777eff01079845fa78a40ee4741af7f0ac5eaf4955bc44f9d28d242 -->
**允許動工的觸發**:
- ✅ user 主動要求新功能 / bug fix
- ✅ 跑測試 / 使用時遇到實際錯誤
- ✅ 既有功能維護(security / 依賴升級必要)
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l1642 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l1647 lines=1647 sha256=7bea4d3eb21733fb12b620015412bfce48bc86064c600b5f6d76e25e39adee30 -->
**標準 default 回應（單一現行讀法，取代舊「user 沒明確指派 → 停手等指令」與 2026-12-05 現行讀法）**：**沒有合法任務時才停手等指令**。「合法任務」僅限：(a) user 主動指派；(b) 客戶／GPT 已授權工作池內的 READY 項，及 AI2 依該池下達的派工（第 36 節、37.9）；(c) 實際 bug／測試錯誤觸發；(d) 必要維護（security／依賴升級）。已授權工作池與 AI2 派工**可續行，不必逐項再請示**；池內沒有合法任務才停手。BACKLOG／CLAUDE.md 待議標籤、未授權新工、巡邏型工作一律不是任務；上列五條禁止的提議模式與本節 Gate **不降低**。（舊句已取代，逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-rules-l1647`，sha256 `ebe2550a56a0ec261f811134fbfb5be0c5931eeef50d777ec3239e6975796433`）
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l1647 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l801 lines=801 sha256=1906d8553cecf5fd471359ce4685afd9958403aca77484f4662cdf46bde2fc6f -->
2. **五頁正式 Human UI 與優先順序**：正式主頁為 📊 市場、🎯 標的、💼 持股、👤 我的、🗂 資料（DEC-142／DEC-146：頂部五頁導覽；頁數上限已由 DEC-135 取代，不再是硬上限；再新增頁須獨立任務＋線框＋資料契約＋核准）。每頁優先順序：①狀態／結論 ②是否需注意／正式 Action State ③主要圖表 ④關鍵 evidence ⑤必要數字 ⑥簡短 source／as_of／limitation。（四問是資訊需求，不要求 DOM 逐字 1→2→3→4；DEC-127 不變。）
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l801 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l802 lines=802 sha256=1c8cc7ab59c16f1d11217b64957199f9e58af14d0940e6c1884abe394adb6aaf -->
3. **一般投資頁（📊 市場、🎯 標的、💼 持股、👤 我的）不得再顯示完整 L2／L3**：「為什麼」完整 evidence expander、指標完整清單、raw data、完整 provenance、engineering／provider diagnostic、raw JSON、debug dump、大量 Missing 清單、開發者資訊——若用途主要是 OneBrain input／Audit／engineering，從四個投資頁的 Human Presentation 移除。**「從 UI 移除」≠ 刪除資料**。**⛔ 不得因此刪**：adapter、canonical data、deterministic result、health result、provenance、source、as_of、retrieved_at、freshness、Missing／Stale／Unavailable、tests、RuleIDs、Risk Cap evidence、System Action evidence、Decision Context、未來 Decision Digest input、OneBrain 未來需要的 evidence。機制：只改 views 的 render policy，**不改** VM `sections`／canonical（見 Active Contract §8）。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l802 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l804 lines=804 sha256=3cb93d7e0c96d297756f61ddf79091704893da160186be5866179c989ec31678 -->
5. **資料健康度與分層**：完整資料診斷集中至 🗂 資料頁·資料健康度（DEC-142 取代原 👤 我的承載；涵蓋台股大盤、國際市場、VIX、利率／殖利率／利差、DXY、PMI／景氣、市場廣度、產業、法人／籌碼／融資、個股價格、基本面、估值、持股／portfolio、Risk Cap inputs、System Action inputs、Sheet／settings、其他正式 canonical sources；🗂 頁真資料健康度欄位／分母／來源須各自 Gate，欠缺資料只能顯示誠實未接線／無法判定，DEC-146）。三層：**Level 1** 使用者可讀摘要（`✅ 正常`／`◷ 可能過期`／`◇ 資料未備`／`⛔ 來源不可用`／`⬜ 尚未接線`）；**Level 2** 來源／日期／provenance／freshness；**Level 3** developer diagnostics，預設收合。**⛔ 不得一般曝光**：API key、secret、env var 名、raw exception、traceback、module path、credential detail、internal stack。**Active（DEC-130，客戶 (15)(a) 有條件同意）**：Level 1 符號僅為資料健康度面的**別名**，**只有四個對映 Data State**（`✅`→OK、`◷`→Stale、`◇`→Missing、`⛔`→Unavailable）；**Data State 仍只有五態（OK／Missing／Stale／Unavailable／Not Evaluated），不得新增第六態，Not Evaluated 保留原有正式語意（另以既有字樣呈現，不併入 `⬜`）**；**`⬜ 尚未接線` 不是 Data State，屬 Capability／Implementation Availability 軸，⛔ 映射成 Not Evaluated／Missing／Unavailable／任何第六態**；同一列同時需要兩者時**必須拆成不同欄位**（`狀態(Data State)`／`接線(Capability)`），⛔ 混成單一 status。不改全站 DEC-124／Freeze §5 字樣與其 guard；`⛔` 在該面以「來源不可用」為準、**不外溢**（Freeze §5.3 舊義不變）。稽核面（Audit／Digest Viewer／Rule Registry）保留在 👤、**預設收合、不搶主 UI**；🎯 的選股條件／查看全部候選／CSV／查看此檔為使用者功能，須維持精簡（選股條件只顯示人類可讀版本、完整 rule detail 不上主頁、全部候選／CSV 次層、不得做成資料牆）。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l804 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l808 lines=808 sha256=85c2f43b38908f32ad452dc76662c1392a2b92a4d6c6a1f2a660d20d77b79d4d -->
9. **桌機 Account Area 與導覽（客戶 (14)，DEC-129；導覽版型由 DEC-142／DEC-146 取代）**：Account Area＝compact Login／Auth Status，現行置於頂部導覽（第一列 Active Sheet／右上帳號、第二列五頁，手機可橫向捲動（ChatGPT 設計解讀，非客戶逐字；DEC-146）；原桌機左側 Navigation Rail 與手機 ☰ Drawer 不再作新版正式呈現）；未登入「登入」＋「⬜ 尚未登入」，已登入「✅ 已登入」＋必要使用者識別＋登出入口；不算主頁、不增主導航項、⛔ 顯示 secret／credential、⛔ 從 URL／query 猜登入狀態；Authentication State 必須來自正式 auth contract（`ui2_account` 帳戶場景只是開發面 FAKE）。auth 架構本體屬 Opus 5.5＋High Gate。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l808 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l811 lines=811 sha256=b335871f4f958f7d62a467b9a7e609e899aa2103cc412856b59942bac7849a17 -->
- 📌 **2026-12-06 R6 對映註記（DEC-236；本節舊文保留，不改；產品目標改讀，不是施工授權）**：(1) 第 2 點頁名「💼 持股」「🗂 資料」→目標「💼 持有」「🗂 資料與設定」（程式識別碼是否更名＝未定）；(2) 第 3 點「一般投資頁（📊 市場、🎯 標的、💼 持股、👤 我的）」之完整 L2／L3 不顯示原則不變；(3) 第 5 點完整資料診斷落點：「🗂 資料頁·資料健康度」→「資料與設定」**唯一**全站完整健康（DEC-142 已取代 👤 我的承載；DEC-236 另取代 DEC-177 的「完整資料健康度仍在 👤 我的」取向），各頁僅留數值旁必要來源／日期／缺值與健康入口；分層沿用 Level 1／2／3，新增**四軸**（取得完整度／正確性／新鮮度／OneBrain 分析完整度，加法於 Data State／Capability 兩軸，兩軸既有契約保留；「衝突」「未核權利」若需新列舉須過 DEC-124／FieldVM Gate）；(4) 第 7 點 OneBrain 位置：各投資頁主功能下方單一頁級分析（桌機頁底全寬），資料與設定頁**不呼叫投資 AI**；完整 Decision Digest 讀取原則不變；(5) 第 9 點導覽：桌機固定左導覽五頁、手機上方五格（取代頂部兩列／橫滑目標）；登入／Account Area 版型依其後修訂契約；(6) 第 5 點「稽核面（Audit／Digest Viewer／Rule Registry）保留在 👤」（GOV-B3-D8 audit-surface 子點）：**完整資料健康只在「資料與設定」**（DEC-236；不再掛 👤 我的）；稽核面本身（Audit／Digest Viewer／Rule Registry）的新落點 R6 未寫＝**未定（NV）**，本註記不移動它、舊文保留。以上皆須經原 amendment 程序與具名 Gate；舊 tests／guards 動到被釘文字時，同 PR 以標註方式修守衛、不得放寬。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l811 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l1000 lines=1000 sha256=88c2b5f057561cdbc9378e277adb19a18eace2ac301bea8a1131ca0054aed0b6 -->
- **自主**（c7431817051、c7439063434）：AI2 在原授權內閉環解阻，已答不重問等查重規則見 36.14「查重先於索取」；`GPT_NEEDED`／`CUSTOMER_NEEDED` 舊標籤只用於定位，局部 HOLD 不擋其他 READY；具名保留 Gate 不降。**問題路由**（客戶核准 c7469103078）：一般工程／CI／測試／派工／原授權修正歸 AI2；規範矛盾、產品方向／驗收、原保留裁決歸 GPT；G 只做權利證據核證、不自行放行；具名本人 Gate／不可替代操作由 AI2→GPT 集中最小差額交本人；已答查原文直接承接、不再問。**等待分流**：區分等 AI2／GPT／本人／QA・CI・依賴／平台・證據；每筆保留原 ID、真正責任人、精確問題與證據、可獨立續行範圍、恢復點；GPT 只在原保留範圍裁決，不成逐 PR 必等批准。（具名保留 Gate 表見本檔第 4 節。）
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l1000 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l97 lines=95 sha256=f1d6f7416a6ebe297320647d1ee022ff89beeacecf3327387e3ae2eba04aa3ff -->
7. **限定**：只在已指派或已核准範圍巡航（「已指派」含客戶／GPT 已授權工作池內的 READY 項與 AI2 派工，定義見 39.1 default 回應；DEC-002、DEC-006、DEC-015）（逐字舊句存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-rules-l97`，sha256 `bd4a464ee31aa67f984616ce4ade7b43036de02b7bfa8615ba3f4c714140c622`）；擴大的是「不必問客戶」、不是「不必派工」（DEC-001；衝突以第 37.9 節為準）；本批外新發現只登記、不夾帶（第 12 節）。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l97 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l965 lines=975 sha256=e719e39fd2daeb833ca6e842edcaf58d861bc65919e7384a8cb96427b36a37ed -->
- **產品交付優先**（c7437441352）：派工與排序以 New UI2 五頁、OneBrain 四 Lens、M1–M7、合法真資料、正式 Cloud 的實際交付為第一優先；局部 HOLD 不凍結其他合法 READY。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l965 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l840 lines=840 sha256=b36ff78ff3e0459b29953b0b3208ab6d250578505fe85bc0f5d8160a2064e992 -->
- **仍須停止並請使用者裁示**：新 Layout／欄位／動線、付費、權限、不可逆操作、新資料來源／公式／Risk Cap／OneBrain 正式行為、文件無法證明已核准的範圍（現行 c7431817051：先查已答與原核准藍圖，有疑義局部 HOLD、其他 READY 續行，上拋途徑 AI2→GPT→客戶）；#1038 PIT 阻塞見 BACKLOG `NUI2-PIT-1038-BLOCK`。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l840 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l827 lines=837 sha256=7eb6bc8edc6bfe555c0d090e636d798cda95598aff0070efd950d6eedd1716cb -->
- **其餘第 31 節仍有效**；DEC-001、DEC-004、DEC-009、第 10 節（原 `PROCESS.md` §4）、第 37 節（原 `CLAUDE.md` §-2）不受影響。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l827 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l967 lines=976 sha256=84031ef405887277292b7f30c74d13e9276bf6685ceb55856edf88b86f6c4a24 -->
- **GPT 產品方向驗收**（c7438873523）：GPT 對 New UI2 五頁、OneBrain 四 Lens、Real Data First、正式 Cloud 主動做產品方向驗收；不取代非作者 O 或原具名獨立／真值／權利／金融語意／Cloud／merge Gate，不新增逐 PR 必等批准。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l967 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l1053 lines=1063 sha256=8ed3d2e46680a63a2ee0b1b3fca370f2eb87e3bb9d43c90fb50aa6bfb9c0d6d5 -->
- **並行與隔離**：唯讀探索可拆分並共享 API Context Cache。AI2 依已授權工作池重算獨立 READY，最多五條獨立產品實作線（c7439336751，取代原三線數字，其餘條件不變；唯讀研究／CI 監看／非作者 QA 不占線，寫入型工作一律納入 AI2 容量管理；五線動態平行與動態支援池（依 c7469103078）本文見本檔第 36.6／36.7 節），每個寫入範圍僅一名具名唯一 writer、依原授權寫入，隔離檔界，具名特例從其原件；同一條線／同一 PR 內寫入仍序列化、一次一檔，共用副作用逐步驗證。等待 CI、QA 或 merge 的依賴只約束該線。[平行施工原裁示](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7426940726)
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l1053 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-ui-ux.md base=eac2e765 id=w10-agent-ux-l22 lines=22 sha256=0c7c276628f3ed9071e4a6c477fc955a3920a2ae4e617276bddbe9e327864751 -->
UI 設計、五頁契約、手機首屏（四問＋主 CTA）、互動一致性、Old UI First 功能對照、390／1280／1440 驗收（R6；DEC-236）。
<!-- ARCHIVE_VERBATIM:END id=w10-agent-ux-l22 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-ui-ux.md base=eac2e765 id=w10-agent-ux-l33 lines=33 sha256=a6004264fbf70da5ed48252baae0fc6590774e636d13237e700c0083d06132d2 -->
- 把資料健康四軸（取得完整度／正確性／新鮮度／OneBrain 分析完整度；DEC-236）合併成單一燈號或分數、把取數成功當資料可用或已分析；在「資料與設定」頁加入投資 AI；
<!-- ARCHIVE_VERBATIM:END id=w10-agent-ux-l33 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-ui-ux.md base=eac2e765 id=w10-agent-ux-l38 lines=38 sha256=b556239b91e7f2ae28a993a3ad0e0149ef43df7ec2a385e1d300e69d9d0f14d1 -->
- UI 差異（現況 vs 已核准規格）、改善範圍、390／1280／1440 驗收項、回歸測試清單、風險。驗收須測**缺漏、過期、錯誤、截斷、跨頁一致性、恢復**（R6；缺一項標 NOT VERIFIED，不得宣稱整體可靠）。
<!-- ARCHIVE_VERBATIM:END id=w10-agent-ux-l38 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-data-integrity.md base=eac2e765 id=w10-agent-di-l32 lines=32 sha256=11330236c2a9de69194cd26badf7bdf0b2650116be08de8261bb01958e4825ad -->
- 把資料健康壓成單一結論：**四軸**（取得完整度／正確性／新鮮度／OneBrain 分析完整度；R6、DEC-236）與缺值／過期／衝突／未核權利／未接線／未評估須分列；取數成功≠資料可用≠已分析；
<!-- ARCHIVE_VERBATIM:END id=w10-agent-di-l32 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-independent-qa.md base=eac2e765 id=w10-agent-qa-l49 lines=49 sha256=885e428e08393d890099b025e8688c9e1f388b1bf6907aa44fff969688328469 -->
- 涉及 UI／資料健康的驗收口徑須測**缺漏、過期、錯誤、截斷、跨頁一致性、恢復**，並以四軸（取得完整度／正確性／新鮮度／OneBrain 分析完整度）分列（R6、DEC-236）；完整必要資料未具備不得判整體可靠；未測項標 NOT VERIFIED。
<!-- ARCHIVE_VERBATIM:END id=w10-agent-qa-l49 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w10-rules-l19-2 lines=452 sha256=a8d8dbbdfc0097c613e26c36bb6d0017df2872085770881492cd95c9f10ca2d8 -->
客戶列的責任方向（**不等於現行程式 nav 命名**；命名與導航落地屬後續 IA Decision Gate，本節不決定對映、不改 nav）：

- 📊 大盤：市場狀態、大盤、台股趨勢、國際趨勢與必要風險脈絡。
- 🎯 標的：尋找、篩選、探索值得進一步研究的標的。
- ⚡ 行動：把既有資料與規則轉成「目前需要注意／處理什麼」。
- 🛡️ 持股：持股、組合、觀察清單、風險與持續追蹤。
- 👤 我的：登入、Sheet 綁定、個人設定、目前使用中的組合／觀察清單。
- 🩺 資料中心：資料來源、資料健康、freshness、缺值與可用性。
  - 📌 **MIGRATE BY DEC-128（S23；2026-11-03 有意識的更新，不是漏刪；決策者 客戶）**：「資料中心」不是第五頁（DEC-092），其責任方向（資料來源、資料健康、freshness、缺值與可用性）的落點＝**👤 我的·資料健康度**（第 30 節第 5 點）；四個投資頁只留 micro-tag 與一行狀態入口。
  - 📌 **2026-11-04 pointer（append；有意識的更新，不是漏刪；決策者 客戶〔DEC-135〕；本行不改上文任何字句）**：頁數上限部分由 DEC-135 取代；不代表已新增頁；新增頁須獨立任務＋線框＋資料契約＋核准。
  - 📌 **2026-12-06 R6 pointer（append；有意識的更新，不是漏刪；依據 客戶核准 R6（#1199 c7454799931；DEC-236）；撰寫 G1，非客戶親筆；本行不改上文任何字句）**：目標五頁＝📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；上列責任方向清單為歷史讀法（五頁命名、「行動」頁等與現行目標不同）；「資料中心」責任方向的落點＝**資料與設定**（取代上方 MIGRATE BY DEC-128 的「👤 我的·資料健康度」落點）。頁名程式識別碼與導航落地屬原 IA／amendment Gate（未定），不是施工授權。
<!-- ARCHIVE_VERBATIM:END id=w10-rules-l19-2 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1195 lines=1205 sha256=282f93a27fd2385849c5737cdd4d719c4b093258beb906485c8ad22ccdcc18a0 -->
- **與第 4 節表的關係。** 第 4 節「必須停下問客戶」表與上列兩類屬不同層次，不作子集改寫，也不改變兩者任一方的語意；第 36.14 節（自第 4 節 Pre-Ask Check 併入）已寫明此封閉列舉不變，且不新增請示情境。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1195 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1453 lines=1463 sha256=36dfeff20904e38e1b22b8200617a4fdcaf2fafa1706759aed0bb08a63ff3cf7 -->
- **B1｜請示場景**：兩類——**①UI/UX 介面草稿審批**（任何版面佈局／欄位增減／分頁動線異動）；**②商業需求衝突與不可逆操作**（業務邏輯互斥、核心付費資料源永久失效的替代方案、刪除正式生產資料庫）。「唯一允許…僅此 2 種」是**封閉列舉，比 v1 更嚴 —— 不得在 ①② 之外自創第三種請示場景**。兩個方向同時發生：**放寬觸發門檻→擴大涵蓋**（①不再要求有取捨）；**收緊**（沒有永久失效、只是實作上怎麼取數，**不再是**請示事項，落回內部自決）。但第 41 節 8.4 step 4 的 scope gate 不因此失效，理由見 38.8 判定 8。關鍵依據：v1 舊第二款「核心功能與視覺規格取捨」被拆成兩半——視覺規格升格為①，核心功能取捨具體化為「核心付費資料源永久失效的替代方案」併入②。本檔第 4 節表所列「必須停下問客戶」各類與此兩類屬不同層次，**不作子集改寫**（本檔第 4 節已寫「封閉列舉不變」）。（封閉列舉的完整規範見 38.5。）
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1453 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1120 lines=1130 sha256=860a240ce5e99e03e0cb5a3c956a8f32d2a54e89116ca843e3409f1a52ca3fa2 -->
- v1 第一條的前置條件是「每當客戶提出任務時」——本節是接單後的執行規範，不是「自己找事做」的授權。第 39 節的「動不動工」閘門完全保留：內部閉環在第 39 節「允許動工的觸發」成立之後才啟動；沒有合法任務時（定義見 39.1 default 回應）仍須停手，不得以「虛擬公司要跑完整生命週期」為由主動開新工（逐字舊句存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-rules-l1130`，sha256 `575a5b7b1c1621c785629809aff97d1968dff00c3636eca616b289a2e8ee675d`）。「任務」「指派」在現行治理下的涵蓋範圍（含客戶／GPT 已授權工作池內的合法 READY 項）以第 39 節為準。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1120 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1645 lines=1653 sha256=fb19616f0cd9807fbd0e15a5005efff2e2dccaa8e245b50cf9a8005bc0a8bb8a -->
- **客戶交付模式的內部閉環不是找事授權**：第 38 節（原 §-1.5）第一條的觸發句是「**每當客戶提出任務時**，AI 總管必須自動在內部跑完以下完整生命週期」，前置條件是「客戶提出任務」——它是**接單後的執行規範**，**不是**「自己找事做」的授權。本閘門「動不動工」**完全保留**：內部閉環在「允許動工的觸發」成立之後才啟動；沒有合法任務時（定義見 39.1 default 回應）仍須停手，不得以「虛擬公司要跑完整生命週期」為由主動開新工（逐字舊句存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-rules-l1653`，sha256 `32f07931e211190f3830465f72e2a2d30df98b0bf89f1cf60e8f990dc8e5ec58`）。理由：第一條的動詞是「跑完**這個任務**的生命週期」，不是「巡邏找任務」；內部自決區列的全是「**修**」，語意上都掛在一件已存在的任務底下；若讀成「授權主動開工」，會架空上列五條禁止的提議模式，而 user 2026-06-24 的指示未被撤銷。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1645 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1071 lines=1081 sha256=ab8f559debaf0604d39a17871f4abc3eead165bcc9699c3641029e2dc1717a72 -->
- 針對同一個報錯，若連續重試 2 次未果，**立即停機**。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1071 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l1077 lines=1087 sha256=f6a413f696a3a9434827e4c38fd78f4b8838f20e2efe38b0cb3ed5cfcb99cf14 -->
- **計數跟著錯誤走，不跟著 agent 走（派工制連帶）**：換一組 subagent 重試**不重置**計數，同一個報錯的重試次數由總管跨 subagent 累計（只有總管看得到全局，subagent 不知道別人試過）；達門檻時停的是**整件事**，不是那一組 agent。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l1077 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l320 lines=320 sha256=725ab9d182fb8bf8f54051b6c3e13529808aaa645b0cbf6cfe83af99979c2c7c -->
6. **Model／Effort Gate 納入啟動與交接**（2026-10-23 新增，DEC-073；客戶原文「並納入 Context Loss Check／交接規則，確保新 Claude 對話也會自動讀到，不再依賴客戶每次提醒。」）：(1) 新對話完成第 3 點啟動程序後、以及每個下一完整階段／Batch 開始前，**必須執行第 9.0 節強制 Model／Effort Gate**；(2) `docs/HANDOFF.md` 須記錄**下一階段建議模型／能力等級與建議 Effort**（Context Loss Check F 項；填法＝記實際配置與能力證據，非僅寫預設；偏離核准預設時附理由，見第 18 節）；(3) HANDOFF 記錄的建議只是參考，新對話仍須依實際工作重新判斷，不得當成已切換的證明（客戶原文第 3 步「不得自行假設模型或 Effort 已切換」）。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l320 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l180 lines=180 sha256=7cab7eddd27591a79283bd05f51bee31379f900144c6a75576f3379b40ae3e24 -->
- **指標**：本 Gate 的停手規則唯一本文＝第 18 節（18.1 判斷義務與階段邊界、18.2 安全停點、18.3 固定回報格式）；Effort 分級＝9.1、測試範圍＝第 17 節。不足時強制停手、不得硬做、不得假設已切換、不得降低問題複雜度繞過、回報建議模型／Effort／原因／切換後工作、等客戶確認已切換才繼續——要點已併入 18.1／18.3；DEC-073 六步逐字、現行註、高於所需引文與正式例外原句見 分冊（HOT-DEDUP-3） 錨點 `h3-s9-0-gate`。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l180 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l433 lines=433 sha256=ce3284003e1bd7f06c906b1c5c15d6917a245c6fb97e879502e538eafd77b37c -->
- **部分取代 DEC-073**：只取代其「高於所需時不需為形式要求降級、保持靜默直接工作」這一方向；DEC-073 的不足時強制停手、每階段必判模型／Effort、不得假設已切換等規則繼續有效。
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l433 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l809 lines=819 sha256=f0e3f876abd2a86116871e6b585bdc92e7f5e1b2220ba1b05b4c971ebb577fdc -->
| 產品規劃、UI／UX 設計、線框、規格、架構、投資語意、需求、Decision Gate 與文件草稿（「文件草稿」為撰寫組推論，待使用者確認） | ChatGPT | 新 Layout／欄位／動線仍需客戶核准；文件 PR 仍走 GitHub Gate／CI／QA |
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l809 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w11-rules-l810 lines=820 sha256=70b4a62a364526f42e4964c6a45d377134096b132e4a9459dc7dc8f2894c6322 -->
| GitHub 狀態、Diff、PR／CI／QA 複驗、PR Merge、Branch 清理與正式治理文件同步（DEC-147） | Claude Code（獨立 QA 組＋PR Merge） | GitHub 實況優先，PR 不得繞過 required check；施工與獨立 QA 必須分離，不同角色的 QA 不得以自述取代；自主 merge 與 Branch 清理條件見 31.2 |
<!-- ARCHIVE_VERBATIM:END id=w11-rules-l810 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=.claude/agents/stock-ui-ux.md base=eac2e765 id=w11-agent-ui-ux-l42 lines=42 sha256=9768bbdf22e16d53f4314cbfc9fa8cb9d9434e82d539cb1d0acf4e9f369c036b -->
需要突破 Visual Gate、`SHOWN_FOLDS`、UI 契約或測試 allowlist 時**停手**，提出精確範圍與最小修改方案，等客戶另行裁示，不得自行放寬。
<!-- ARCHIVE_VERBATIM:END id=w11-agent-ui-ux-l42 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=eac2e765 id=w11-handoff-l4 lines=4 sha256=461f86313822eb70f6be1d2a658db914245ab83e9fa14e42e422ee9a64b84e82 -->
> **Claude 角色唯一現行啟動入口與讀序見 `PROJECT_RULES.md` 第 36 節**（本檔不另列讀序）。以下 CURRENT_RESUME_SNAPSHOT 為 2026-11-09 歷史快照，最新狀態以 LIVE GitHub 與 #1199 為準。
<!-- ARCHIVE_VERBATIM:END id=w11-handoff-l4 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=eac2e765 id=w11-handoff-l47 lines=47 sha256=c8b7c3342133fd204aeb7360f05e76eaae9342e49574e8caa6d9bf39e57f7b32 -->
- **停止條件與不得做**：超出上述、需動 HOLD 項、需解鎖任一 Gate、需 Ready／merge 即停手；零假資料、missing≠0、proxy≠real 全數適用。
<!-- ARCHIVE_VERBATIM:END id=w11-handoff-l47 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w11-ps-l360 lines=360 sha256=dad2ab62d3e589103e1a1226deae5bf838db62e05112fba846e64cbc0be2280f -->
> 2026-10-23 新增。規則本文只在 `PROJECT_RULES.md` 第 9.0 節（另見第 3、15 節）；客戶原文全文只在 `docs/DECISIONS.md` DEC-073。本節只是摘要，⛔ 不是規範來源。
<!-- ARCHIVE_VERBATIM:END id=w11-ps-l360 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w11-ps-l207 lines=206 sha256=b0bcb2228fc08dd662d3b39a93519d8dff479264016a9499110c0bc1d3a9584c -->
- Minimum Sufficient Effort 與階段邊界 Effort Check：`PROJECT_RULES.md` §9（DEC-059、DEC-061）。
<!-- ARCHIVE_VERBATIM:END id=w11-ps-l207 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w11-ps-l731 lines=731 sha256=109c705ee1ca741565d9e9087b94750fd246e62b7bd635ca3333ad8cede1b2c1 -->
- **Agent 定義不是授權、不是第二份 SSOT**：不解除任何 Gate／HOLD；與 `CLAUDE.md`／`PROJECT_RULES.md` 衝突時以後者為準；「按需」＝挑哪個 Agent（預設不全數**派工**；三個 description 常駐父層 context，成本未量測，NOT VERIFIED，併入工作項 ⑧），**不改** `PROJECT_RULES.md` 第 37 節（原 §-2）「每一次任務都派工」與多組獨立稽核要求〔指向（2026-12-06；有意識的更新，不是漏刪；GOV-B3-D10，AI2 裁示 #1199 c7453156560）：「每一次任務都派工」之簡單／複雜分界以 `PROJECT_RULES.md` 第 37 節為準（含 37.9 第 4 條：簡單任務總管可直接施工）；本句原文不改〕。第二批候選（Investment Logic、OneBrain、GitHub Auditor）未建立、未授權。
<!-- ARCHIVE_VERBATIM:END id=w11-ps-l731 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w11-ps-l409 lines=409 sha256=1e7d785978efe8b98510f95a45c52e1a4b6d78c01e99716bc9f4e5064055f251 -->
- 規則：任何 user-visible 回覆首行標 🟢／🟡／🔴；🟡 必須說明為何停、要做什麼、精確回覆什麼；🔴 必須列問題、選項、總管推薦與客戶只需回覆的內容；禁止無提示停手；可自動恢復的外部等待（CI／audit／check_suite）屬 🟢。
<!-- ARCHIVE_VERBATIM:END id=w11-ps-l409 -->

## 2026-12-07 追加搬入（C-BL-1435-NIT＋C-BL-4AX-PRODUCER-GATE；base c422c0b0）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=c422c0b0 id=w9-backlog-l3650 lines=3650 sha256=337ac919b140a692ed0265ebc561e0973c8f3694651814d34575d72970099f72 -->
| **R7-RETURN-KEYS-1426** | 客戶核准（c7480537551 ②）：僅 `ui2_ret_origin`、`ui2_keep_kbar_days`、`ui2_keep_target_mode`、`ui2_keep_lookup_text` 四個具名 session 鍵（D 須對照實碼逐鍵確認；不允許前綴白名單）；`ALLOWED_UI2_WRITES` 與 `session_write_log==[]` 第二斷言之限定 amendment，其餘守衛不放寬。#1426 設計稿已合併；**實作與驗收未完成**。 | **核准待實作** | P1／D／O／G | 同身分同 session、不入網址／持久化／log／外送／共享快取、登出／撤權／身份切換清除；真殼與合成負控；任何額外鍵或非法值負控必紅 |
<!-- ARCHIVE_VERBATIM:END id=w9-backlog-l3650 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l9-2-example lines=199 sha256=108d761605d46b4d44132220f1687c4f69d95d60337bfa696362749bb9174269 -->
```
⏸️ 建議切換推理強度
下一階段：一般文件同步
建議 Effort：Low
原因：工作機械性且規格明確，目前 High 無必要。
切換完成後請回覆「改好了」。
```
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l9-2-example -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l9-3-format lines=211 sha256=fe5205f48761238c874da8ad7770a5d4850971cacf0b8fe5372c9402725db893 -->
```
⏸️ 建議切換模式
下一階段：___
建議模型：___
建議模式：___
Effort：Low / Medium / High
原因：___
切換完成後請只回覆「改好了」。
```

然後停止。
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l9-3-format -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l9-3-intro lines=209 sha256=498aa508b0a97e04a7cce210f000d9a448d9b45d83e18abf5c25d49a82129b71 -->
**若同時需要切換模型或模式**，先到安全停點，改用 DEC-014 原格式（客戶 2026-10-16 原文格式；一般回報格式與停手規則見第 18.3 節），其中 Effort 欄依 9.1 判定：
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l9-3-intro -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/governance/MODEL_EFFORT_POLICY_2026-10-25.md base=eac2e765 id=w12-policy-rule10 lines=137 sha256=61111958c71b746061c4866a83f4c49ca9fe38e8d93e00df6f714e174900e14b -->
重新判斷後，若 **Model 不同，或 Effort 不同**（不論升級或降級）：

1. 立即在安全 checkpoint 停手；
2. 告知客戶建議的新 Model + Effort，並說明一句原因；
3. 等客戶手動調整並回覆「改好了」；
4. 才開始下一完整工作階段。

相同則不回報，直接維持 Silent Autonomous Cruise。
<!-- ARCHIVE_VERBATIM:END id=w12-policy-rule10 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=eac2e765 id=w12-backlog-l119 lines=119 sha256=b267397ddeede656e9bac5f31e07190f8504e4190c0a5f138431c93a63460297 -->
| **DR-2026-10-23-2**（Model／Effort Gate；Breadth Gate 裁示） | 2026-10-23 | (1) 模型／Effort 是否固定、不足時怎麼辦？（客戶主動提出）(2) `DH-GATE-BREADTH`：移除代理廣度後健康分怎麼辦？（總管送題，推薦 A） | (1) 客戶原文摘錄（逐字全文見 DEC-073）：「專案 AI 不得再依固定模型或固定 Effort 工作。」「若「目前模型／Effort」低於下一工作所需：1. 立即停手。」「這是 "Silent Autonomous Cruise" 的正式例外」「如果現有能力高於工作所需，不需要為了形式要求客戶降級」(2) 客戶原文摘錄（逐字全文見 DEC-074）：「客戶不同意為了維持健康分而立即重新設計 0.6／0.4 權重。」「推估的漲跌家數／proxy breadth 不得計分。」「受 breadth 影響且無法依既有正式規則可靠計算的健康分 → "⬜ 未評估／資料不足"」＝選 B，A 不採用。⛔ (2) 非實作授權 | `PROJECT_RULES.md` 第 3／9／15 節；5.1.7 `DH-GATE-BREADTH`／`DH-ADL-PROXY`／`DH-JINGQI-HEALTH`；`docs/DECISIONS.md` DEC-073、DEC-074 |
<!-- ARCHIVE_VERBATIM:END id=w12-backlog-l119 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w12-ps-l26-body lines=363 sha256=5ee521fed5795be4676a3c196d943bfd04bef356984ae53202d60c3c4b76c8b3 -->
- 目前設定**低於**所需 → 立即停手、不硬做、不假設已切換、不降低問題複雜度繞過；回報建議模型／Effort、不足原因、切換後工作，等客戶確認已切換。這是 Silent Autonomous Cruise 的正式例外。
- 目前設定**高於**所需 → 不需為形式要求降級（修訂 DEC-059／DEC-061 的降級主動提醒）。
<!-- ARCHIVE_VERBATIM:END id=w12-ps-l26-body -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l214 lines=230 sha256=86c680fe6f21f942a609ea9229b6e265056918a5f7cb2b1bf9ecd7cd978bb386 -->
- ⛔ **既有遠端分支刪除不得自主執行**，須客戶核准清單（DEC-012）。`main`、`data`、`v2`、`auto/recalibrate-20261001`、`claude/stock-dashboard-handoff-g9dtm0` 保留；handoff 分支是否已滿足「安全遷移」未裁示（`CV1-DR-05`）。
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l214 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l813 lines=839 sha256=f5a768d07cedb696509894bf3b0ea7407eb609aa585f1ffef414785bf34b962a -->
- **Branch 清理**為使用者對 DEC-012 的有條件授權，單一條件：僅在確認無其他使用者或工作流程依賴、且獨有內容已保存（已入 main 或另存）後才清理；「已 merge」不是免查理由；清理前須列 unique commit 並確認已入 main 或另存。第 10 節「既有遠端分支刪除不得自主執行」一條，改以此條件為準。不得清理 `main`、`data`、`v2`、`auto/recalibrate-20261001`、`claude/stock-dashboard-handoff-g9dtm0`、含未保存內容或仍有開啟 PR 者。
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l813 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l781 lines=807 sha256=c40c623dae29c598c66ceabfc68a510da960c3b3b1b27a3286426a22bd2fb337 -->
8. **Active SSOT 只留一套**：New UI2 presentation 的現行有效讀法**只有** `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` 與 DEC-128；`PROJECT_RULES.md`、New UI2 Architecture、Wireframes、Presentation Contract、tests／guards 不得同時存在兩套互相矛盾的有效規則。因 append-only 保留的舊條文必須明確標 `SUPERSEDED / HISTORICAL — NOT ACTIVE` 並指向最新 DEC／Contract（不得要求新 session 猜哪段較新）；`docs/DECISIONS.md` 維持 append-only（只加 📌 superseded 關係，不改舊客戶原文）。仍強制舊 presentation 的測試是**待更新的舊 contract test**（登記於 `tests/test_ui2_active_contract_docs.py::PENDING_UI_CORRECTION_TESTS` 與 `docs/BACKLOG.md` §5.1.26），**⛔ 不得為了讓舊測試通過而保留錯誤 UI，也⛔ 不得降低真正的資料／語意安全守衛**。Preview 控制屬開發／測試專用面，不屬 production presentation contract（**Active，DEC-130 (c)**：`?ui2_dev=1` 或等價 developer-only surface；一般使用者不顯示、不放 sidebar、不增正式導航、production 不依賴、不曝光 secret／credential／raw developer diagnostics；**`ui2_dev` query parameter 只能控制 developer preview surface，不得與正式 auth state 混用、不能被當成登入證據**）。
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l781 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l1 lines=1 sha256=781a88d2209fb74deff03791ba7f48c0402722f11efb9e032f6a8fba1fdcaf04 -->
# New UI2 Active Presentation Contract（現行唯一有效的 presentation contract；2026-11-03）
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l1 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l3 lines=3 sha256=202ced502e568951effa73874e97e7dc053d23059a4e1c13b46ae412bd442d17 -->
> 📌 **2026-11-15 GitHub 現況適用性更正（僅事實／優先序，不更改客戶原文或設計 Gate）**：原檔 2026-11-06／07 橫幅所述「等待文件 PR 合併」「目前四頁 runtime」「尚未實作五頁」，乃當時的時點快照；**目前 main 已有 `shared/ui2_contract/pages.py::PAGE_IDS` 五頁與 `src/ui2/shell/app.py` 頂部兩列導覽的 New UI2 Preview 實作**（非正式 production cutover）。現行**五頁布局／🗂資料頁／頂部導覽**一律依較新 DEC-142／DEC-146 及 `NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md`；本檔下方四頁硬上限、Drawer、rail、👤我的承載完整資料健康度、手機底部四格等條文僅作歷史／安全回歸基線，**不可作新施工指令**。本檔仍有效的 Presentation Compression≠Information Loss、Missing、Risk Cap、Evidence/Digest 等語意依 DEC-128 繼續適用；上述仍有效語意與其他文件衝突時，以本文件與 DEC-128 為準。不得依舊 L2／L3 expander 條文施工。🗂資料頁仍是未接線的誠實空殼；Cloud、正式 Auth／Sheet／來源、OneBrain、完整 C1～C7 驗收均**未因此通過**。不得因實作已出現而倒改已核准設計契約。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l3 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l7 lines=7 sha256=c65f2abbb17281b70664fd2ba37d3521e8ca3331358c4093d0a89250bb21ee58 -->
> 📌 **2026-11-07 新客戶 DEC-146（待本 docs PR 合併進 main）— 下一版五頁頂部導覽方向已核准**：以 [五頁核准視覺方向與安全 Gate](NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md) 為後續施工邊界：第一列 Active Sheet/帳號、第二列五頁（手機可橫滑）、🗂資料第五，不做臨時五頁 Drawer B0；現行四頁＋Drawer/rail 仍是**目前 code 的安全回歸基準**，而非下一版施工目標。此註只就新布局方向取代下方四頁硬上限/舊抽屜呈現要求；**既有 Missing/Risk Cap/Digest/JS_V4/a11y/viewport 等守衛依舊有效，真瀏覽器與 CI/QA 未過不得合併工程 PR**。未核准正式 Auth/Sheet/source/schema/公式/OneBrain runtime。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l7 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l14 lines=14 sha256=e6b967c150da19fcd79d46fedfce48d8311d217a67cea138c0dacf367056b11e -->
> 📌 **2026-11-04 較新客戶導航裁示（DEC-134）**：手機由「固定底部四格為唯一導航」改為「☰ 可收合左側抽屜四頁導航＋Google 登入入口」（正式細節待線框 Gate），桌機固定左 rail 不變。此較新裁示取代本檔與歷史 Wireframes 內**手機固定底部四格的定位／呈現規則**；四頁資訊架構仍然只有四頁。詳見 [NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md](NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md)。原文歷史保留、不因舊文仍在而恢復底部四格。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l14 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l44 lines=44 sha256=7321e65a7886634f843344880fd59e67d3c4120c42dcff89747daa2705e3e75d -->
正式主頁只有四個：**1. 📊 市場　2. 🎯 標的　3. 💼 持股　4. 👤 我的**（不得新增第五頁／第五導覽項）。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l44 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l63 lines=63 sha256=c43aca1ebe23bd7ff2f7614dd4a6c6bd2975c7cfca8f508024f29cc6a93817c4 -->
- **桌機（1440）結構**：Product／Logo → Login／Auth Status（compact Account Area）→ 📊 市場 → 🎯 標的 → 💼 持股 → 👤 我的。~~**手機仍固定底部四格**，登入主要由 👤 我的承接~~ 📌 已由 DEC-134 取代（手機＝☰ 左側抽屜；登入入口於抽屜，細節待線框 Gate；原文保留）（Wireframes §0.4 手機部分、DEC-127 導覽餘裕不變）。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l63 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l193 lines=193 sha256=ffca872a9aabcdac2e299641a8313c22ad12e73a6b6814e7e4fa14c50f0973d9 -->
- 未啟用前（Stage G 前）＝ `🤖 OneBrain Outlook ⬜ 尚未提供`＋資料狀態 coverage chip（⛔ 寫成 confidence）。位置依 Wireframes §2.1／§2.2（今日主要風險之後、Primary 圖之前）。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l193 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=eac2e765 id=w12-ac-l233 lines=233 sha256=3ab5a5dc97d8c244c34257198124b8ab0c72c017a11071474c71fb2207655b3d -->
- 📊 缺 Primary 圖／VIX／國際圖槽（只能先放 honest `⬜` 槽）；🤖 OneBrain 槽位置偏後。🎯 缺「查看全部候選」入口。💼 CTA 位置偏後、缺持股表／建議水位卡；桌機 W-11 三 tile 未實作。👤 重複連線卡／CTA、桌機兩欄未實作。
<!-- ARCHIVE_VERBATIM:END id=w12-ac-l233 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-l115 lines=115 sha256=0757438a4212bc26a46cccb6c430b3b52ae5a1360cab01a07146dad32a8b3142 -->
| 10 | 業務邏輯互斥；有多個合理方向且有產品意義；blocker（現行 c7439063434：原授權內 blocker 由 AI2 閉環解阻；兩輪熔斷後 HOLD／NV＋最小必要例外經 GPT 上拋，授權有疑義局部 HOLD、其他 READY 續行） | DEC-003、DEC-009、c7439063434 |
<!-- ARCHIVE_VERBATIM:END id=w12-rules-l115 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w12-rules-37-9-9 lines=1103 sha256=efc523ad038510d59fd065d831dc041d79c5659da3cb862011d7c542068557a6 -->
9. 局部 HOLD → 切換其他可交付任務；所有合法任務都受阻 → 立即停止，不空轉。
<!-- ARCHIVE_VERBATIM:END id=w12-rules-37-9-9 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=eac2e765 id=w12-ps-l533 lines=534 sha256=8343ff4c10a6fe89ed97e706e80f7c940c2c3d4dcabc6b48a54f6308d00a1066 -->
- **五頁目標**：📊市場／🎯標的／💼持股／👤我的／🗂資料。手機與桌機**頂部五頁導覽**（手機可橫滑）、頂部 Active Sheet 選擇與右上帳號、Dark-only、Mobile-first；完整資料來源健康度集中🗂資料。四頁、桌機左 rail、手機 Drawer、健康度牆留👤我的屬**舊版面歷史**；現行已寫的 JS_V4／安全守衛不得無等價 Gate 擅刪。〔已更新（2026-11-07 晚，#1055 `5bd4a7ea`）：五頁頂部導覽已在 main，JS_V4 已以零 JS 守衛＋原生鍵盤測試等價取代而退役，見 §70.4。〕文件適用性註記 PR #1046 已合併（`08bf2b68`）。
<!-- ARCHIVE_VERBATIM:END id=w12-ps-l533 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md (main@1c06ee03 現行行) base=eac2e765 id=w12-handoff-l46 lines=46 sha256=e97d0157d20e3c269f7672a1fc2e452b79b40035a0366805883352c4bd3bfd8b -->
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；#1428 已合併；C1 目前在做 C-P0-DOCS-R7-CLOSE（文件取代專項，GPT c7483450798、c7483501759），之後待命，恢復＝在途產品 PR（#1429／#1430／#1431 等）合併後 HANDOFF 取代同步；（本行舊句逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-handoff-l30`，sha256 `e9041e2a3dff921bcbacf3fce1ac0bfb943932f448c432cfeed5a784b22486f9`）本檔不指定產品施工項。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l30`，sha256 `cb35119a0fa335e72ae8f454c258f4d65a3cd23e060109663547f4abe694bf2a`）
<!-- ARCHIVE_VERBATIM:END id=w12-handoff-l46 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=eac2e765 id=w13-rules-l19-2-tail lines=506 sha256=b683f0f3398d106da09a32ce7c3fba2355fae1aac0efda648b80dd795b56fb5b -->
- ⛔ 本節不授權任何施工：不開 P2、不刪舊 UI、不改 nav、不改投資規則。
<!-- ARCHIVE_VERBATIM:END id=w13-rules-l19-2-tail -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md (PR #1444 中間版 d47d0c6a／cc23c242 L436；未曾進入 main) base=PR1444-intermediate id=w14-rules-l19-2-p1 lines=436 sha256=91098b37531fffab7d9cf3cb2d725b472caa3b399ad17d5b2bf06f1eed053e55 -->
客戶列的責任方向已由現行目標取代：**現行五頁、頁面責任與導航＝R7 載體 §2**（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`；客戶核准 #1199 c7479212103）。舊六頁責任方向清單、「資料中心→我的·資料健康度」舊落點與 DEC-128／DEC-135／R6 疊註已移出現行正文，逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w10-rules-l19-2`（sha256 `a8d8dbbdfc0097c613e26c36bb6d0017df2872085770881492cd95c9f10ca2d8`）；歷史取代鏈 DEC-128／DEC-135／DEC-236 見 `docs/DECISIONS.md`。頁名程式識別碼與導航落地屬原 IA／amendment Gate（未定）；本節不是新增 UI 規格，也不授權任何施工（含 #1431 X 方案）。
<!-- ARCHIVE_VERBATIM:END id=w14-rules-l19-2-p1 -->

## 2026-12-07 追加搬入（C-P0-R3；base 66f15d50）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l3 lines=3 sha256=345f529f6cccd0eeffb2de7a4cf990b185d17ca0c9e83124655dde6498db88c9 -->
> 📌 **2026-11-15 GitHub 現況適用性更正（僅事實／優先序，不更改客戶原文或設計 Gate）**：原檔 2026-11-06／07 橫幅所述「等待文件 PR 合併」「目前四頁 runtime」「尚未實作五頁」，乃當時的時點快照；**（2026-11-15 時點快照；現行實作與產品目標讀 R7 §2）**。現行**五頁布局／🗂資料頁／導覽**依 R7 §2（DEC-142／DEC-146 為歷史）；本檔下方四頁硬上限、Drawer、rail、👤我的承載完整資料健康度、手機底部四格等條文僅作歷史／安全回歸基線，**不可作新施工指令**。本檔仍有效的 Presentation Compression≠Information Loss、Missing、Risk Cap、Evidence/Digest 等語意依 DEC-128 繼續適用；上述仍有效語意與其他文件衝突時，以本文件與 DEC-128 為準。不得依舊 L2／L3 expander 條文施工。🗂資料頁仍是未接線的誠實空殼；Cloud、正式 Auth／Sheet／來源、OneBrain、完整 C1～C7 驗收均**未因此通過**。不得因實作已出現而倒改已核准設計契約。
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l3 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l7 lines=7 sha256=c6a0245c9f57a4377f924de659c0af63641bdf56084d2ef5edad18348a176954 -->
> 📌 **2026-11-07 新客戶 DEC-146（待本 docs PR 合併進 main）— 下一版五頁頂部導覽方向已核准**：以 [五頁核准視覺方向與安全 Gate](NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md) 為後續施工邊界：第一列 Active Sheet/帳號、第二列五頁（歷史；現行桌機左導覽、手機上方五格不橫捲，見 R7 §2）、🗂資料第五，不做臨時五頁 Drawer B0；現行四頁＋Drawer/rail 仍是**目前 code 的安全回歸基準**，而非下一版施工目標。此註只就新布局方向取代下方四頁硬上限/舊抽屜呈現要求；**既有 Missing/Risk Cap/Digest/JS_V4/a11y/viewport 等守衛依舊有效，真瀏覽器與 CI/QA 未過不得合併工程 PR**。未核准正式 Auth/Sheet/source/schema/公式/OneBrain runtime。
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l7 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l14 lines=14 sha256=8b0fe89de6637a236c3bfcd2b9e547a0337ff897ff074cfc7a02abe02b036099 -->
> 📌 **2026-11-04 較新客戶導航裁示（DEC-134）**：（歷史；手機 Drawer 已退役，現行手機＝上方五格，見 R7 §2）手機由「固定底部四格為唯一導航」改為「☰ 可收合左側抽屜四頁導航＋Google 登入入口」，桌機固定左 rail 不變。此較新裁示取代本檔與歷史 Wireframes 內**手機固定底部四格的定位／呈現規則**；四頁資訊架構仍然只有四頁。詳見 [NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md](NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md)。原文歷史保留、不因舊文仍在而恢復底部四格。
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l14 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l44 lines=44 sha256=265f546226903574a3df966657dee56605119fb165c8e2ade2265637a35df290 -->
正式主頁只有四個：**1. 📊 市場　2. 🎯 標的　3. 💼 持股　4. 👤 我的**（不得新增第五頁／第五導覽項）。（歷史；現行五頁目標＝R7 §2，頁數上限已由 DEC-135 取代）（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ac-l44`，sha256 `7321e65a7886634f843344880fd59e67d3c4120c42dcff89747daa2705e3e75d`）
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l44 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l63 lines=63 sha256=fd87f2a26029fe9e9b75bd2b1bd14c567e7c8d1d02f0139b54e3a598727ff1b1 -->
- **桌機（1440）結構**：Product／Logo → Login／Auth Status（compact Account Area）→ 📊 市場 → 🎯 標的 → 💼 持股 → 👤 我的。~~**手機仍固定底部四格**，登入主要由 👤 我的承接~~ 📌 已由 DEC-134 取代（手機＝☰ 左側抽屜；登入入口於抽屜，細節待線框 Gate；原文保留）（Wireframes §0.4 手機部分、DEC-127 導覽餘裕不變）。（歷史；桌機現行＝固定左導覽，手機＝上方五格，見 R7 §2）（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ac-l63`，sha256 `c43aca1ebe23bd7ff2f7614dd4a6c6bd2975c7cfca8f508024f29cc6a93817c4`）
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l63 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l193 lines=193 sha256=a1eb0904b4982cdab227cb10d4dcc2f0db25120f63e85f7055d33e8e5263176d -->
- 未啟用前（Stage G 前）＝ `🤖 OneBrain Outlook ⬜ 尚未提供`＋資料狀態 coverage chip（⛔ 寫成 confidence）。位置依 Wireframes §2.1／§2.2（今日主要風險之後、Primary 圖之前）。（歷史；現行位置＝R7 §2／§6：各投資頁頁底全寬唯一槽）（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ac-l193`，sha256 `ffca872a9aabcdac2e299641a8313c22ad12e73a6b6814e7e4fa14c50f0973d9`）
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l193 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=66f15d50 id=w15-ac-l233 lines=233 sha256=7c5b820b14d6325df9dc77b6b814a1595b619539f2947b1c7fa47386810962ac -->
- 📊 缺 Primary 圖／VIX／國際圖槽（只能先放 honest `⬜` 槽）；🤖 OneBrain 槽位置偏後（§9 落差快照；位置判準現行讀 R7 §2／§6）。（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ac-l233`，sha256 `3ab5a5dc97d8c244c34257198124b8ab0c72c017a11071474c71fb2207655b3d`）🎯 缺「查看全部候選」入口。💼 CTA 位置偏後、缺持股表／建議水位卡；桌機 W-11 三 tile 未實作。👤 重複連線卡／CTA、桌機兩欄未實作。
<!-- ARCHIVE_VERBATIM:END id=w15-ac-l233 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=66f15d50 id=w15-ps-l533 lines=533 sha256=7915038c8c0c978e32e8749b12a0d1148ef633400ceb089ecab3d7c1da7378cd -->
- **五頁目標**（R7 頁名：📊市場／🎯標的／💼持有／👤我的／🗂資料與設定；本行下列「💼持股」「🗂資料」為舊頁名）：現行導覽／主題／頁責任依 R7 載體 §2（桌機固定左導覽、手機上方五格不橫捲、明亮預設可選暗色；舊「頂部五頁導覽／手機橫滑／Dark-only」為歷史）、Mobile-first；（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-ps-l533`，sha256 `8343ff4c10a6fe89ed97e706e80f7c940c2c3d4dcabc6b48a54f6308d00a1066`）完整資料來源健康度集中🗂資料。四頁、手機 Drawer、健康度牆留👤我的屬**舊版面歷史**（桌機左導覽現行已回歸，見 R7 §2）；現行已寫的 JS_V4／安全守衛不得無等價 Gate 擅刪。〔已更新（2026-11-07 晚，#1055 `5bd4a7ea`）：五頁頂部導覽已在 main，JS_V4 已以零 JS 守衛＋原生鍵盤測試等價取代而退役，見 §70.4。〕文件適用性註記 PR #1046 已合併（`08bf2b68`）。
<!-- ARCHIVE_VERBATIM:END id=w15-ps-l533 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=66f15d50 id=w15-rules-l778 lines=778 sha256=b3f5b902c48ecac0784af9baf599d995e0c188962f62ed36fc5048728fb4e271 -->
5. **資料健康度與分層**：完整資料診斷集中至「資料與設定」（R7 §2／§3 唯一全站完整健康；舊落點 DEC-142／DEC-236 取代鏈為歷史（舊文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w10-rules-l804`，sha256 `3cb93d7e0c96d297756f61ddf79091704893da160186be5866179c989ec31678`）；涵蓋台股大盤、國際市場、VIX、利率／殖利率／利差、DXY、PMI／景氣、市場廣度、產業、法人／籌碼／融資、個股價格、基本面、估值、持股／portfolio、Risk Cap inputs、System Action inputs、Sheet／settings、其他正式 canonical sources；資料與設定頁真資料健康度欄位／分母／來源須各自 Gate，欠缺資料只能顯示誠實未接線／無法判定，DEC-146）。三層：**Level 1** 使用者可讀摘要（`✅ 正常`／`◷ 可能過期`／`◇ 資料未備`／`⛔ 來源不可用`／`⬜ 尚未接線`）；**Level 2** 來源／日期／provenance／freshness；**Level 3** developer diagnostics，預設收合。**⛔ 不得一般曝光**：API key、secret、env var 名、raw exception、traceback、module path、credential detail、internal stack。**Active（DEC-130，客戶 (15)(a) 有條件同意）**：Level 1 符號僅為資料健康度面的**別名**，**只有四個對映 Data State**（`✅`→OK、`◷`→Stale、`◇`→Missing、`⛔`→Unavailable）；**Data State 仍只有五態（OK／Missing／Stale／Unavailable／Not Evaluated），不得新增第六態，Not Evaluated 保留原有正式語意（另以既有字樣呈現，不併入 `⬜`）**；**`⬜ 尚未接線` 不是 Data State，屬 Capability／Implementation Availability 軸，⛔ 映射成 Not Evaluated／Missing／Unavailable／任何第六態**；同一列同時需要兩者時**必須拆成不同欄位**（`狀態(Data State)`／`接線(Capability)`），⛔ 混成單一 status。不改全站 DEC-124／Freeze §5 字樣與其 guard；`⛔` 在該面以「來源不可用」為準、**不外溢**（Freeze §5.3 舊義不變）。稽核面（Audit／Digest Viewer／Rule Registry）保留在 👤、**預設收合、不搶主 UI**；🎯 的選股條件／查看全部候選／CSV／查看此檔為使用者功能，須維持精簡（選股條件只顯示人類可讀版本、完整 rule detail 不上主頁、全部候選／CSV 次層、不得做成資料牆）。
<!-- ARCHIVE_VERBATIM:END id=w15-rules-l778 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=66f15d50 id=w15-rules-l936 lines=936 sha256=c09e3b54ec307f9aa0116c68cf1c2e1e75ce2fd5258c1f3eace055378be8c450 -->
- **Work 日常職責**（c7437737655）：CI 監看／失敗分類／根因／工程稽核／日常 QA 整合驗收／研究證據整理＝**D1-stock**（AI2 裁定；owner 紀錄 c7439557296，GPT 督導 c7438135827）。GitHub Actions 執行 CI；**AI 監看≠CI PASS**。D1／O1 均不得驗自己寫的東西。
<!-- ARCHIVE_VERBATIM:END id=w15-rules-l936 -->

## 2026-12-07 追加搬入（C-P0-R3 修正輪；base 33ea2829＝#1448 中間版，未曾進入 main）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=33ea2829 id=w15-ps-l533b lines=533 sha256=06654a8a749d33bd7d1f5dc92df0d56958d050b8c4c73a45fe96fd8747a86b0e -->
- **五頁目標**（現行＝R7 頁名：📊市場／🎯標的／💼持有／👤我的／🗂資料與設定）：導覽／主題／頁責任依 R7 載體 §2（桌機固定左導覽、手機上方五格不橫捲、明亮預設可選暗色）、Mobile-first；完整資料來源健康度集中🗂資料與設定。舊四頁／手機 Drawer／健康度牆留👤我的／頂部五頁導覽（手機可橫滑）／Dark-only 屬舊版面歷史，不得作現行；現行已寫的 JS_V4／安全守衛不得無等價 Gate 擅刪。〔已更新（2026-11-07 晚，#1055 `5bd4a7ea`）：五頁頂部導覽已在 main，JS_V4 已以零 JS 守衛＋原生鍵盤測試等價取代而退役，見 §70.4。〕文件適用性註記 PR #1046 已合併（`08bf2b68`）。（較早封存 `w12-ps-l533`＝8343ff4c10a6fe89ed97e706e80f7c940c2c3d4dcabc6b48a54f6308d00a1066；舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ps-l533`，sha256 `7915038c8c0c978e32e8749b12a0d1148ef633400ceb089ecab3d7c1da7378cd`）
<!-- ARCHIVE_VERBATIM:END id=w15-ps-l533b -->

## 2026-12-07 追加搬入（C-P0-R3 修正輪 2；base 85bc03aa＝#1448 中間版，未曾進入 main）

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=85bc03aa id=w15-rules-l2313b lines=2313 sha256=9bb644461472cdda6cafae92d96eb9f68ef2469dcf02b9bee4e35078bab1eb18 -->
核准後**一次只寫 / 改一個模組**（序列化單位＝同一條線內逐模組，依 37.5；跨線並行依 36.6）,每完成一個跑本檔第 40 節·§6 自審。本句與下句「已核准的架構」中的「核准」，讀作「**經內部核准**」；**唯有**落在客戶請示白名單者（v3 兩類封閉列舉＋41·8.4 step 4 的重構範圍；刪生產資料與正式下架舊功能仍須請示，見 38.4 A-6）才是**客戶核准**。兩種讀法都不得省略「一次只寫 / 改一個模組」與 §6 自審 —— 換的是核准者，不是紀律。
<!-- ARCHIVE_VERBATIM:END id=w15-rules-l2313b -->

<!-- ARCHIVE_VERBATIM:BEGIN src=PROJECT_RULES.md base=66f15d50 id=w15-rules-l1054 lines=1040 sha256=f22f3eb86e1994081962b50c1ed8b461790621602886ac2e8253c0fe45296a3f -->
- **多 Agent 派工防撞與序列化取嚴併讀（編修組判定，非客戶明示，沿用至被推翻）**：v3 §00 總管職責「多 Agent 派工防撞」與上列「同一條線／同一 PR 內寫入仍序列化、一次一檔」**取嚴併讀** —— 「防撞邊界由總管拍板」講**誰劃界**，序列化講**界怎麼劃**，兩條不互相取代。
<!-- ARCHIVE_VERBATIM:END id=w15-rules-l1054 -->

## 2026-12-07 追加搬入（C-SYNC-1207E；base 4df45fb5）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=4df45fb5 id=w16-handoff-l23 lines=23 sha256=d328157f820ac4f19f4a3328a1ff1b241b2d930e82f424c77dfbd502b4408321 -->
- **Current Task（階段 2 五線；撰寫時；狀態以 LIVE 為準；前版原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l22`，sha256 `1c1f3f0f9eb5b37e434378c6a1f1737f0b94ebcf52d0c858b3a71042bc7c39af`）**：UI（P1）：S0 #1394、S1 #1406、S2 #1412、S3-b #1407 已 merged；#1422（明暗主題設計核證稿）、#1423（A-CONTRAST-FIX）、#1425（新標的零 AI 呼叫守衛）、#1426（跨頁返回設計稿）、#1427（OneBrain 持有輸入守衛 R7-ES-S4）已 merged；#1429（R7 §10 獨立分母盤點草稿）、#1430（320／390 無橫捲量測守衛）、#1431（通知／外觀偏好 IA 線框稿）撰寫時為 open draft；客戶已核准 #1422 單一 theme 網址白名單與 #1426 四個 session 鍵（c7480537551），**實作與驗收未完成**，見 BACKLOG `R7-THEME-URL-1422`、`R7-RETURN-KEYS-1426`；OneBrain（A1）：#1404 已 merged；四軸（B1）：#1413、#1416、#1418 已 merged，軸級聚合規則未決見 BACKLOG `FOURAXIS-AXIS-AGGREGATION-OPEN`；測試：#1409、#1410、#1417、#1420、#1421 已 merged；文件（C1／Work 專項 P0）：C-WORK-REPL-1／2／3（#1414／#1415／#1419）已 merged，REPL-4＋R7＋C-SYNC-1207D＋C-1428-FIX 併批已合併（#1428，main `ed8ed105`）；**C-P0-DOCS-R7-CLOSE** 進行中（§39 單一現行正文、R7 載體差額、HANDOFF 分類；GPT c7483450798、c7483501759）；（本行舊句逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-handoff-l23`，sha256 `84fb008fbfb848c66fefbfe5357e2a55357aed60d672e653dab5a9cf9c783a45`）權利（G1）待命；驗收＝O1＋D1 非作者；未合併不得標交付。
<!-- ARCHIVE_VERBATIM:END id=w16-handoff-l23 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/HANDOFF.md base=4df45fb5 id=w16-handoff-l46 lines=46 sha256=3e09fada9b53d28c98c16d07b4f73cbe01043916e17bf6b7abc6085e7e8373a8 -->
- **下一個唯一安全接手點**：重做 LIVE GitHub Verification Gate，再依 #1199 最新有效派工續行；#1428 已合併；C1 目前在做 C-P0-DOCS-R7-CLOSE（文件取代專項，GPT c7483450798、c7483501759），之後接續已授權池 READY（依 39.1／36.13；局部阻塞≠全域停止；在途產品 PR 合併後的 HANDOFF 取代同步屬池內項）（本行改動前原文逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w12-handoff-l46`，sha256 `e97d0157d20e3c269f7672a1fc2e452b79b40035a0366805883352c4bd3bfd8b`）；（本行舊句逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w8-handoff-l30`，sha256 `e9041e2a3dff921bcbacf3fce1ac0bfb943932f448c432cfeed5a784b22486f9`）本檔不指定產品施工項。（本行改動前原文逐字存於 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w4-handoff-l30`，sha256 `cb35119a0fa335e72ae8f454c258f4d65a3cd23e060109663547f4abe694bf2a`）
<!-- ARCHIVE_VERBATIM:END id=w16-handoff-l46 -->

## 2026-12-07 追加搬入（C-P0-R4；base fe03bcc3）

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l5 lines=5 sha256=24605243d46995b09e76eeab72b92a5b3a83444b1a8c990e91c4dcfdc392d3ef -->
> 📌 **2026-12-06 CURRENT_TARGET R6 取代式整併（STK-R6-INTEG；append-only，下方原文一字未動；有意識的整併，不是漏刪；決策者 客戶〔R6 核准，[#1199 c7454799931](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7454799931)〕；整併裁示 AI2〔c7455170503〕；採用與取代鏈見 `docs/DECISIONS.md` DEC-236（已合併，見 `docs/DECISIONS.md`；取代鏈以該條為準））**：R6 取代 R5〔c7216114645〕及舊草案中與 R6 衝突的**產品目標**與「等待再確認藍圖」讀法。R6 的共同五頁目標＝**市場／標的／持有／我的／資料與設定**；各投資頁主功能下方單一頁級 OneBrain；設定／資料頁無投資 AI；全站資料健康唯一集中於「資料與設定」（四軸＋三層 UI）；明亮預設主題；桌機固定左導覽；手機上方五格。**R6 是目標層：不是已發行產品、不放行任何 Gate**（資料權利、Auth、Provider、部署、金融公式、通知皆不變），**不宣稱既有 UI 已變更**。本檔 §1～§12 繼續作為**現行契約與回歸基線**，R6 差額一律見 **§13「R6 取代式整併層」**；§2／§2.5／§3.3／§3.4／§5／§7 的標題與正文**保留不動**（被守衛釘住），僅在節內加 📌 指向 §13。仍然只有這一套 Active SSOT，不並存第二份。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l5 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l9 lines=9 sha256=3eb119495f91e1d1e506d545259d55f7cefad8f48165b16dab47b5251dab4bbb -->
> 📌 **適用性更新（客戶 2026-11-06 五頁方向；來源 #1030，正式裁示收斂 #1045）**：本文件仍記錄**目前四頁 UI2 runtime 與舊版面回歸基線**，但其「正式主頁只能四頁／健康度只在👤我的／桌機左 rail／手機 Drawer」的**產品布局目標已被較新的五頁頂部導覽方向取代，僅在該呈現射程標 `SUPERSEDED FOR NEXT DESIGN`**。目標：📊市場、🎯標的、💼持股、👤我的、🗂資料；完整來源健康度集中資料頁、投資頁保留必要 source/as_of/缺值；頂部 Active Sheet 與右上帳號。**尚未獲准直接改 Layout、OAuth/Sheet、路由、JS、正式資料或 OneBrain Runtime**；正式新五頁可施工 Contract、390/1440 真機/視覺及等價安全/a11y 測試未完成前，此文件已批准的投資語意、Missing、Risk Cap、Digest、Dark-only 與目前安全回歸要求繼續有效。不要把此註當「已實作五頁」。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l9 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l16 lines=16 sha256=18f200f19a535df333f9a27ce0893970530099d6b05100968f459c476c777cb8 -->
> 📌 **2026-11-04 較新客戶裁示（DEC-135，視覺參考及頁面彈性）**：以客戶提供四面板設計參考作為後續視覺基準；**四頁為目前核心，不再是永久硬上限**。本檔出現「不得新增第五頁」等條文，僅其**頁數上限部分**被較新裁示取代。新增主頁或次層頁須先論證獨立使用者任務、比較方案、提供正式線框與資料契約，未指定立即增加任何頁。見 [NEWUI2_VISUAL_REFERENCE_AND_PAGE_EXPANSION_2026-11-04.md](NEWUI2_VISUAL_REFERENCE_AND_PAGE_EXPANSION_2026-11-04.md)。附圖中的數值與投資訊號均非正式證據。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l16 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l17 lines=18 sha256=ae61a37cd42b58dfb3861211a9582426d4e349198f92dec868fe581e17cf9ac8 -->
> **現行四頁逐區塊施工附件（乾淨、無舊 expander 施工句）**：[`NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`](NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md)。施工時讀**本 Active Contract＋該附件**；2026-11-02 舊 Wireframes 只作歷史／不衝突細節的查核，**不可直接當新 UI2 的施工腳本**。附件不是新的客戶 Decision，所有 Pending／Gate 仍有效。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l17 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l29 lines=29 sha256=1879003716a6f6010ef3abe0cf27f726f255a22166637979cb0368bbb529a409 -->
> - **範圍**：只管 New UI2（`src/ui2/**`、`src/services/ui2/**`、`shared/ui2_contract/**`、`app_ui2.py`）的**四個正式投資頁** Human Presentation 與其周邊（資料健康度、Preview 控制、OneBrain Outlook 區塊、projection 邊界）。Old UI／Legacy New UI 不在範圍（凍結，不刪不改）。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l29 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-s12-2 lines=310 sha256=576282b26bfe9be036bf4282e8b5f061852f9c35d24cb1888443e21966ecc2bb -->
2. 要施工 UI：只依本文件與 `docs/BACKLOG.md` §5.1.26 的 P1～P7（每批 ≤3 項）；逐區塊施工另見附件 `NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md`；舊文件的 L2／L3 `▸` 行一律不照做。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-s12-2 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-s12-5 lines=314 sha256=5745e99a32167d0809ebd0250655dcfb9790246ed90183e007f49993bcab6962 -->
5. **R6 目標層（2026-12-06）**：產品目標的最新讀法見 **§13**（取代 R5 及舊草案中與 R6 衝突的目標；不放行 Gate、不宣稱 UI 已變更）。§1～§12 仍是現行契約與回歸基線；兩層衝突時，**目標層以 R6 為準、現行 runtime 事實與守衛以 §1～§12 與 main 為準**，直到實作 PR 經原 amendment 程序落地。
<!-- ARCHIVE_VERBATIM:END id=w16-ac-s12-5 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/PROJECT_STATE.md base=fe03bcc3 id=w16-ps-h704 lines=548 sha256=eaf72c6e1c06a38a04ab77aa128c57407f392ea1855dfa9b0918f1765ad4736f -->
### 70.4 New UI2 現況更新｜五頁＋頂部兩列導覽已在 main（2026-11-07 晚；#1055 squash `5bd4a7ea`，head `da2dfb34`）
<!-- ARCHIVE_VERBATIM:END id=w16-ps-h704 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/BACKLOG.md base=fe03bcc3 id=w16-bl-d1 lines=3296 sha256=9bb508e2c6d5e5c3e6ac2483d93ccf1e5cf251dc570f269bbeeb776bda0be8e2 -->
#### D.1 R6 差額與現有守衛對映（2026-12-06｜STK-R6-INTEG｜只追加；沿用 M1–M7 編號；不改上表定義）
<!-- ARCHIVE_VERBATIM:END id=w16-bl-d1 -->

<!-- ARCHIVE_VERBATIM:BEGIN src=docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md base=fe03bcc3 id=w16-ac-l3 lines=3 sha256=e50c46689233a3139ff5b8ca24474d784d5a3fcd077d5288b1918d6f1d1c9647 -->
> 📌 **現行讀法（C-P0-R3 取代式整併）**：現行產品目標與五頁布局／🗂資料與設定頁／導覽＝R7（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2、§3）。本檔仍有效者為 Presentation Compression≠Information Loss、Missing、Risk Cap、Evidence/Digest 等語意（依 DEC-128；與其他文件衝突時以本文件與 DEC-128 為準，R7 另有規定者除外）；本檔下方四頁硬上限、Drawer、rail、👤我的承載完整資料健康度、手機底部四格等條文僅作歷史／安全回歸基線，**不可作新施工指令**，亦不得依舊 L2／L3 expander 條文施工。🗂資料頁、Cloud、正式 Auth／Sheet／來源、OneBrain、完整 C1～C7 驗收的現況以 HANDOFF／PROJECT_STATE 為準，不因本檔而視為通過。（舊行逐字存 `docs/archive/historical/HANDOFF_HOT1_2026-12-06.md` 區塊 `w15-ac-l3`，sha256 `345f529f6cccd0eeffb2de7a4cf990b185d17ca0c9e83124655dde6498db88c9`）
<!-- ARCHIVE_VERBATIM:END id=w16-ac-l3 -->
