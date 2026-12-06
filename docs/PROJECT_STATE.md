# PROJECT_STATE — 目前仍有效的專案知識（my-stock-dashboard）

> **定位**：ChatGPT 與 Claude 共用、「**目前仍有效**」且下一個沒有舊聊天記憶的 AI 必須知道的專案知識（客戶 2026-10-22 裁示，`docs/DECISIONS.md` DEC-068；分工見 `PROJECT_RULES.md` §0.3、§15）。
> **原則**：本檔「**保存專案知識，不保存聊天紀錄**」。
> **不是什麼**：不是 BACKLOG（未完成工作只在 `docs/BACKLOG.md`）、不是 HANDOFF（current／blocker／next safe point 只在 `docs/HANDOFF.md`）、**不取代 DECISIONS**（正式裁示只在 `docs/DECISIONS.md`）。本檔只做摘要＋出處；與出處不一致時**以出處為準**。
> **優先序**：本檔的狀態快照**低於** GitHub 實況與 `docs/HANDOFF.md`（`PROJECT_RULES.md` §15）。
> **量測**：~~2026-10-22；量測時 `origin/main`＝`d3a3e676`（cron tip；最後非 cron 合併＝#898 `1d9e6c1c`）~~ ~~2026-10-22T18:57Z；量測時 `origin/main`＝`7f58a25a`（#901，最後非 cron 合併；撰寫組 `git fetch` 實查）~~ ~~2026-10-22T20:41Z；量測時 `origin/main`＝`08272e5`（#902，最後非 cron 合併；撰寫組 `git fetch origin main` 實查）（2026-10-22 更新，有意識的變更，不是漏刪，決策者 AI 總管（事實更正））。~~ **現行**：2026-10-29；量測時 `origin/main`＝`978ecedc`（cron；最後非 cron 合併＝#969 `71587857`）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留）。cron 會推進 tip，引用前重查；各節舊量測值為歷史。
> **標示**：「Approved」＝有 DEC 或硬規則出處；「Candidate／Decision Gate」＝未核准；「GitHub 無定義來源」＝不得推測，待客戶提供或研究後經 Decision Gate。
> ⚠️ 本檔由單一撰寫組撰寫（`PROJECT_RULES.md` 第 37 節 37.3（原 §-2 規則 6））；各段結論以所附出處為準。⛔ 本檔不含任何 secret、credential、private key。

## 1. North Star／產品定位

- 產品方向「投資決策 OS／Investment Inbox」—— **只核准方向，不是實作授權**（DEC-056）。客戶接手提示另稱「Decision-first Investment OS」；撰寫組讀法（非客戶明示）：兩者指同一方向。
- North Star 客戶原文：「每天替使用者過濾市場噪音，只把真正需要做決定的事情送到面前；每個結論都可以一路追溯到正式規則與客觀資料。」（`docs/vnext/VNEXT_PRODUCT_BLUEPRINT.md` §1）
- 反北極星：「不要把專案做成：更多資料＋更多指標＋更多卡片＋更多 Gate＋更多 AI 文字」（同上）。
- Blueprint 是方向承載者，不帶 Decision 效力、不是施工授權（DEC-057；`PROJECT_RULES.md` §0.3）。

## 2. 產品階段與 roadmap

- 路線 vNext 0.9 → 1.0 → 2.0 → 3.0（Blueprint §20）。~~**目前階段＝vNext 1.0**（DEC-062；`docs/HANDOFF.md` §1）。~~ **現行（2026-10-29）**：新 UI 主線為 D2.5（DEC-091／092）→ 四頁 UI-M／UI-T 已合併 → **DEC-109 Phase 1 SSOT Reset／Contract Freeze**，其後 Phase 2～7（見 §48）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留）。
- 1.0 已裁示範圍：DEC-062 Q1～Q5（全文見 `docs/vnext/VNEXT_1_0_DECISION_GATES.md`）。
- 1.0 建議批次現況（`VNEXT_1_0_DECISION_GATES.md` §6；建議不是授權）：`1.0-B1` 安全地基完成（#877）；`1.0-B2` 靜默恢復登入程式已合併（#879），待客戶正式網站驗收（`B2-FU-1`）；`1.0-B3` 保存方式研究完成（#881）→ 延伸為 `VN1-STORE` 主線（DEC-063～066）；~~`1.0-B4` 線框送審**未開始**。~~（1.0-B4 線框已由 D2.5 線框 `docs/vnext/d25_wireframes/` 與 DEC-092 核准取代）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留）
- Roadmap 每一批都要客戶指派（DEC-015、DEC-006）；已完成批次不得重做。
- 📌 2026-10-22（DEC-071，append-only）：客戶確認第一個主頁改以「大盤／市場趨勢」為核心、導航後續改名（候選非 final）；與 DEC-062 Q1「今天頁」送審範圍及 DEC-057「首頁不是 Dashboard」的關係**待 Decision Gate**（BACKLOG `VN1-MT-HOME`／`VN1-MT-NAV`）；`1.0-B4` 線框仍未開始。見 §22。

## 3. Data ≠ AI reasoning（Approved）

- 資料層只負責取得、驗證、標準化、缺值狀態；AI 只讀已驗證資料，不得生成客觀資料、猜缺值、自成 primary source、把推論寫回資料、偷改公式／權重／rule（DEC-027；`PROJECT_RULES.md` §13 D3／D4）。
- 四層責任邊界：① Data → ② Rule → ③ Decision → ④ AI 解釋（Blueprint §3）。強 Action 不得只靠生成式 AI（DEC-054）。
- 相關硬規則：missing ≠ 0（D5）、unavailable ≠ neutral（D6）、not evaluated ≠ safe（D7）、provenance／as-of／freshness 必須真實（D8）、no fake precision（D10）。

## 4. Risk Cap v2 現行架構（**原碼為準**）

> 以下為 2026-10-22 對照原碼的**概要**，不是規格；數值以 `src/services/macro_state_locker.py::calculate_system_state` 與其模組常數為準。正式架構文件缺口已登記 `docs/BACKLOG.md` `AUD-C23`。改任何公式／門檻屬 Decision Gate（`PROJECT_RULES.md` §4 #1）。

- **規則版本**：`shared/risk_cap_policy.py::RISK_CAP_RULESET_VERSION`＝`risk_cap.v2`（M1B−M2 腿停用後的版本，DEC-049）。
- **基準**：score 從 60 起算；缺的輸入整條不算（不加不扣、不代預設值）。
- **計分項**：VIX（高檔扣分、低檔加分）、台灣 PMI 當期水位（收縮扣分、擴張加分）、BIAS240（高乖離須伴隨 VIX 偏高或 PMI 收縮才扣分；深度負乖離加分）、PCR（標準比值刻度；偏高扣分、偏低加分）。M1B−M2 資金項**已停用、不計分、不算缺值**（`shared/signal_thresholds.py::M1B_M2_LEG_ENABLED`＝False；DEC-049；D14）。
- **初始曝險**：分數四捨五入到 10 的倍數、夾在 0～100。
- **三大硬否決（只會往下壓上限）**：薩姆規則觸發 → 上限 20；PMI 當期與前月皆低於 48 → 上限 40；外資期貨淨空（TX 當量口）低於 −35,000 **且**加權指數跌破 MA5 → 上限 30（常數見 `macro_state_locker` 模組頂端 `MACRO_VETO_*`）。
- **等級**：上限 ≥70 多頭／安全；≥40 震盪／警告；其餘空頭／危險（`MACRO_EXPOSURE_*_MIN_PCT`）。
- **全缺 fail-safe**：所有啟用中的數值輸入全缺且薩姆未觸發 → 回「系統異常」預設狀態，不給投資結論（DEC-041）。
- **Required Core**：VIX、PMI 當期、PMI 前月、外資期貨、指數是否跌破 MA5（`shared/risk_cap_policy.py::REQUIRED_CORE_INPUTS`；DEC-048）。任一無法評估 → 本輪不產生新上限。
- **沿用**：可沿用 7 天內最近一次有效快照（`shared/staleness.py::MACRO_VERDICT_MAX_AGE_DAYS`），超過 → 建議持股「無法判定」；不得因缺資料放寬風控（DEC-044、DEC-048；D13）。
- **揭露**：Optional 缺項須揭露（DEC-051）；新 UI 使用獨立快照檔（DEC-052）。

## 5. Risk Cap History／System Risk Cap Sheet（現況）

- 保存方式：系統專用 Google Sheet（DEC-063）；Git repo 不得當 production datastore（DEC-062 Q4）。紀錄 schema 版本 `shared/risk_cap_history_policy.py::HISTORY_SCHEMA_VERSION`（`risk_cap_history.v1`）。
- **現況：Sheet 沒有任何正式列**（DEC-066 狀態補註三）。今天頁維持「從今天開始記錄」，不得製造不存在的歷史比較（DEC-062 Q4）。
- 舊 `macro_state.json` 只在 Streamlit Cloud ephemeral 磁碟（`AUD-C12`，仍 open）。
- 研究與 PoC 的待決設計項：`docs/vnext/VN1_STORE_RESEARCH.md` §8.4（12 項，BACKLOG 有指標列）。

## 6. Writer／Reader／WIF／Environment（現行架構與已完成驗證）

- **Writer**：GitHub Actions workflow 的 `production-write` mode，只在 `main`、人工 `workflow_dispatch`；以 WIF 換短期憑證、**無 JSON key**（DEC-064 G1）。寫入 job 在任何 auth 之前先檢查核准旗標（#890）；依賴 hash 鎖定、共用 concurrency（#891）。單一 writer，⛔ 第二 writer、distributed lock（DEC-066 D）。
- **Reader**：L3 `src/services/risk_cap_history_reader_service.read_history`，唯讀身分只放 Streamlit secrets（DEC-064 G2）；空表真連線 smoke **PASS**（`docs/vnext/VN1_STORE_CREDENTIAL_SPEC.md` 8.10）；**有資料狀態未驗**（`VN1-PG-READBACK`）；**沒有任何 UI 呼叫端**（畫面顯示歷史須先過線框 Gate，DEC-003）。
- **Environment／WIF**（DEC-066 C）：Step 1 客戶建立 Environment `production-risk-cap`；Step 2 workflow 只有 `production_write` 引用它（#894）；Step 3 客戶收緊 WIF attribute condition（加 environment 與 `workflow_dispatch` 條件），反向驗證 run 39589906182 預期失敗 PASS。
- **已完成驗證**：規格第 5 節 P1／P2／R1～R5 全部 PASS（規格 5.4，DEC-064 補註）。⚠️ **正向換 token 未實測**；WIF describe 原文不在 repo。設定細節以規格為準。

## 7. production-write 真實歷史與目前 Gate

- **production-write 從未執行**；System Risk Cap Sheet 無首筆正式紀錄（DEC-066 狀態補註三）。
- 經過：#896 一次性開旗標（DEC-066 A）→ 同日 dry-run run 39755679219（2026-10-22 17:28 台北，main `e7e580c`）`VALID`、上限 30%（紅線三）但判 **Fail-Stop**：VIX 為美股未開盤的暫定日線、veto 判定未留痕 → 客戶裁示 B 關窗 → #897（`c2824c8f`）旗標改回 False。前兩次 dry-run：39608164307（10-21）、39695843255（10-22 早上，^TWII 少一根造成跨日配對，客戶不接受）。
- **目前 Gate**：`shared/risk_cap_history_policy.py::PRODUCTION_WRITE_APPROVED`＝False。重開前須先完成並驗證 `VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY`，再走**新的**旗標 Gate（DEC-066 補註三）。**Daily Schedule NOT APPROVED**（DEC-066 F），⛔ 新增 `schedule:`；且現行 WIF `workflow_dispatch` 條件會擋 schedule。
- 失敗政策 FAIL-STOP：禁止自動刪列／rollback／覆寫／盲目 retry（DEC-066 E）。
- 📌 2026-10-22（DEC-070）：三項 MUST 的**資料語意已裁示** —— Risk Cap 每日代表時點採「盤後版」：正式語意「盤後且 D 日必要台股資料均已正式可得」；台股輸入以同一錨定交易日 D 為原則、外資期貨與 MA5 屬同一台股交易日；VIX 只用判斷時點已完成收盤、不造成 look-ahead 的資料；PMI 資料月規則不變；Yahoo 缺 ^TWII 必要 K 棒 → Fail-Stop／無法評估並明示（⛔ 不以前一交易日頂替、暫不新增或替換來源）。**台北 16:00＝保守執行時間／Candidate，未固化**。⛔ 三項**仍未實作**；重開仍須實作＋驗證＋新的旗標 Gate；DEC-070 不是實作授權、不是重開授權。

## 8. OAuth／Sheet Picker／multi-Sheet

- **已完成**：`SEC-2` OAuth state 綁瀏覽器一次性 nonce、`SEC-3` 匿名不得經 service account 讀持股 Sheet（#877；DEC-062 Q3＝A）；`1.0-B2` 重新整理後以 Google `prompt=none` 靜默恢復登入、不保存 Google 憑證（#879；DEC-062 Q2＝B；機制與安全閥見 `docs/OAUTH_SETUP.md`）。
- **待驗**：正式網站真實登入驗收 `B1-FU-2`／`B2-FU-1`（客戶動作）；驗不過依 Q2 退回 A。
- **Sheet 選擇（Sheet Picker）**：屬 1.0 已核准範圍（DEC-062 Q1＝B：晶片彈窗與「我的」頁），但 `1.0-B4` 線框**未送審、未開始**；線框拍板前不寫 UI code（DEC-003）。加 Google Picker API key、改 OAuth scope 屬 credentials Gate（Blueprint §7.7）。已知缺口：換第二本 Sheet 不生效（`B2-FU-2`）、URL `?sheet=` 信任模型（`B2-FU-3`）。
- **multi-Sheet 方向**：客戶 2026-10-19 接手提示原話（聊天，未入 DECISIONS；**方向，不是裁示**）：同一 Google 帳號可以有多本 Sheet；未來須能選、切換、管理多個有權限的 Sheet；Sheet 成為 current 是因使用者經正式 UI 明確選擇，不得把 URL 參數當成授權；沿用既有 OAuth infrastructure。**細節（UI 流程、資料模型、權限模型）：GitHub 無定義來源；不得推測；待客戶提供或研究後經 Decision Gate。**

## 9. 已完成的重要安全治理

- `SEC-1` 持股讀取快取依使用者隔離（#870）；`SEC-2`／`SEC-3`（#877）。
- `VN1-STORE` 身分分離：writer 無 key（WIF）、reader 唯讀且只在 Streamlit secrets（DEC-064）；一次性測試 secret 已清除（DEC-065）；Actions 以完整 SHA 釘版（#886）；writer 依賴 hash 鎖定（#891）。
- 文件 secret scrub 守衛：`tests/test_sec_s3_batch_s3.py`、`tests/test_sec_s4_batch_s4.py` 掃所有追蹤的 md 段落。
- 回報、log、PR、issue 不得貼出任何金鑰內容或 secret 值（`docs/vnext/VN1_STORE_CREDENTIAL_SPEC.md` 第 4 節開頭）。

## 10. 已知資料時點、freshness、PIT 問題

- 原則（Approved）：No Look-ahead（DEC-039；D9）；觀測日＝真正所屬交易日（DEC-028）；cache 存活 ≠ 資料新鮮（DEC-029；D8）；FRED 用 release_date（`PROJECT_RULES.md` 第 40 節 §2.3）。
- **VIX 暫定日線**：傍晚台北時間的 VIX 標當日日期，但美股尚未收盤 ⇒ 是盤前／未收盤暫定值；現行 freshness 只看日期標籤無法區分（`VN1-PG-VIX-ASOF`）。
- **^TWII 早上少一根**：yfinance 偶發缺最新 K 棒，`dropna` 不 log（`VN1-PG-L-TWII-DROPNA-LOG`）；導致 MA5 與外資期貨跨日配對（`VN1-PG-PIT-CONSISTENCY`）。
- **veto 未留痕**：log 未留外資期貨口數、MA5 判定、veto_flags（`VN1-PG-VETO-TRACE`）。
- ~~**互鎖結論**（2026-10-22 總管分析，AI 研究結論、單組、非客戶裁示）：傍晚跑 → VIX 必為暫定日線；早上跑 → ^TWII 可能少一根 ⇒ **不改程式就沒有任何時段能完整通過 Gate**。三項 MUST 必須一起研究。~~
  **現行**（2026-10-22 更正，有意識的變更，不是漏刪，決策者 AI 總管（研究更正）；**AI 研究結論、四組研究＋總管抽查原碼，非客戶裁示**）：「不改程式仍沒有時段能完整通過」**大致成立**，但**原因更正**為：(1) VIX 問題來自「取最後一根 bar」的選值方式，**不是** VIX 與 ^TWII 結構互斥；改成依日期／收盤完成度選值即與執行時刻無關；(2) ^TWII 缺棒是**獨立**問題，依 DEC-070 Q2 應 Fail-Stop；(3) 根本缺口＝沒有跨輸入日期一致性檢查、沒有「已收盤／已發布」時刻概念。研究證據見 10.1。
- 欄位：`fetched_at` 只在 `fetch_fred` 落地（`PROJECT_RULES.md` 第 40 節 §2.2 S-PROV-1）。**`published_at`／`available_at` 欄位契約：GitHub 無定義來源；不得推測；待客戶提供或研究後經 Decision Gate**（概念見 `VN1-PG-VIX-ASOF`）。〔2026-12-06 實況更正（有意識的更新，不是漏刪；決策者 C1，依 AI2 STK-GOV-STATE-HOT-1 轉派；FACT＝本組 `git grep` 於 main 4bd4461a 重驗，B1 c7459539458 為線索）：**「只在 `fetch_fred`」不成立**——`src/data/macro/macro_core.py` 的 `fetch_fred`（L455 `out["fetched_at"]`）與 `fetch_yf_close`（L579 `s.attrs["fetched_at"]`＝UTC ISO）皆寫 `fetched_at`；另 `src/data/core/data_loader.py`（L61／L78／L319）於 FinMind 路徑寫 `fetched_at`，`src/compute/risk/risk_radar.py` L172 以 `attrs.setdefault` 補寫。NV：各來源 `fetched_at` 是否一路保留到 UI2 顯示未驗；`fetched_at` 是抓取時間、不是 PIT 可得時間證據〕
- 交易日曆：無第三方 trading calendar（`PROJECT_RULES.md` 第 40 節 §4.5）；平日國定假日異常 K 棒（`AUD-C13`）。**期貨結算日規則：GitHub 無定義來源；不得推測**（候選 `VN1-C-CALENDAR`）。


### 10.1 研究結論摘要（2026-10-22；`VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY`）

> **AI 研究結論（四組研究＋總管抽查原碼；總管轉述，撰寫組未重跑），非客戶裁示。** 客戶裁示只有 DEC-070 的語意部分。證據等級：〔repo 事實〕＝讀 main 原碼（HEAD `7f58a25a`）；〔外部摘要級，未讀原文〕＝WebSearch 摘要，沙箱無法讀原文（URL 為真）；〔二手〕＝非官方網站；〔未驗證〕＝沒有實測；〔推論〕＝由前述證據推得。剩餘待辦只在 BACKLOG（5.1.4 `VN1-PG-*`）。

**VIX 取數與 freshness**
- 〔repo 事實〕`src/data/macro/macro_snapshot.py::fetch_vix_block` 以 `yf.download('^VIX', period='3mo', interval='1d')` 取數；`_vd` 只留日期（bar 時刻與時區被切掉）；回傳的 `fetched_at` 在 `src/compute/macro/dated_inputs.py::extract_vix` → `shared/dated_value.py::DatedValue`（無 fetched_at 欄）時被丟掉。
- 〔repo 事實〕`shared/freshness_policy.py` 的 VIX 為 `DailyPolicy(calendar="weekday")`；`assess_daily` 只比「資料日期 vs 台北日期」相差平日數 ≤3，沒有收盤時刻比較 ⇒ 當日暫定 bar 判 FRESH。
- 〔repo 事實〕以正式 `assess_daily` 重現：MA5@10-20／評估日 10-22 → FRESH；期貨@10-21 → FRESH；VIX@10-22／評估日 10-22 → FRESH ⇒ 兩次 Fail-Stop 案例在現行判定下**都會通過**。
- 〔Actions log，總管轉述〕run 39755679219 log：runner yfinance 1.7.0；抓取時刻 2026-10-22T09:29:58Z（05:29:58 EDT）已得 `^VIX` 10-22 bar 18.4。
- 〔外部摘要級，未讀原文〕Cboe VIX：一般時段約 09:30–16:15 ET；自 2016-04 起美東約 03:00（另有 03:15 之說）–09:25 ET 也發布 VIX 指數值；20:15–03:00 ET 不發布（SR-CBOE-2024-031）。Cboe 官方「日收盤值」定義時點**查不到原文**。〔推論〕05:28 ET 那根是 GTH 盤中暫定值。
- 〔原始碼已讀：yfinance 1.7.0〕`utils.fix_Yahoo_returning_live_separate` 不濾除當日 live bar；日線無盤前過濾；issue #2353：當日 live 列存在與否取決於 period 參數；issue #2704：`^VIX` info 欄位曾回錯值（不可當判據）。
- 〔tzdata 計算〕美國 2026-11-01 結束夏令時間；VIX 16:15 ET＝台北 04:15（夏令）／05:15（標準）（16:15 ET 收盤時刻本身為〔外部摘要級〕，只有換算是 tzdata 計算）；GTH 03:00 ET＝台北 15:00（夏令）／16:00（標準）。

**veto 留痕**
- 〔repo 事實〕`src/services/macro_state_locker.py::calculate_system_state` 已計算 `veto_flags`（opt-in；呼叫鏈：`src/services/macro_engine_inputs.py::run_rule_engine` 帶 `include_veto_flags=True` 呼叫引擎，`run_rule_engine` 的唯一呼叫者為 `src/services/risk_cap_apply.py`）；VALID 寫快照時含 `veto_flags`、`red_lines`、`input_detail`（值／status／as_of）；但 `src/services/risk_cap_history_service.py::build_record` 不讀這些欄位。
- 〔repo 事實〕workflow `.github/workflows/risk_cap_history_poc.yml` 的 record JSON 保留天數：dry-run 14 天、`production_write_compute` 7 天；兩者都只上傳 record JSON，快照未上傳；無頭執行時步驟 detail 不印。**完全未保存**：MA5 數值與加權指數收盤（`dated_inputs.extract_ma5` 只存 bool）、否決前曝險值、各計分項分數。
- 〔repo 事實〕`shared/risk_cap_history_policy.py::HISTORY_COLUMNS` 20 欄、`HISTORY_SCHEMA_VERSION`＝`risk_cap_history.v1`；`input_asof` 只有日期無時刻；`snapshot_timestamp` 為台北 naive；無每項輸入的 fetched_at／available_at。`tests/test_batch_z65.py` 釘死 `veto_flags` 鍵集合 ⇒ trace 須另開鍵；讀端逐字比對表頭 ⇒ 改 schema 時寫端與網站須同版部署。

**PIT／跨輸入一致性**
- 〔repo 事實，單組 grep〕全 repo 無跨輸入日期一致性檢查；MA5＝`src/services/market_strategy.py::get_market_assessment` 取 yfinance 最後 5 列 rolling mean，不對照交易日曆；`src/data/daily/daily_data_fetchers.py` 的 `dropna(subset=['close'])` 不 log 筆數。
- 〔repo 事實〕台股交易日曆已存在（`src/data/stock/twse_holiday_fetcher.py`、`shared/trading_days.py`、`src/services/trading_calendar_service.py`；不含颱風臨時休市、只拿當年表）；無美股交易日曆。
- 〔外部摘要級，未讀原文〕TWSE 收盤 13:30，暫緩收盤至 13:33。〔二手：CMoney／HiStock〕期交所 13:45 收盤商品（含 TX）未平倉約 15:00 後揭示（2021-12 新制），官方原文未找到。〔外部摘要級，官方 Q&A〕夜盤交易量與未平倉併入次一交易日。⇒ 台北 16:00 只是**保守執行時間／Candidate**（DEC-070；驗證見 `VN1-PG-CUTOFF-VERIFY`）。
- 〔未驗證〕Yahoo 實測全部未做（沙箱 proxy CONNECT 403）；Yahoo 早上缺 ^TWII 只有 1 次觀測（run 39695843255）。未驗證項清單見 `VN1-PG-YAHOO-PROBE`；其他技術缺口見 `VN1-PG-L-PIT-GAPS`。

**技術方案候選**（研究建議、非客戶裁示、未實作；實作批仍須客戶指派）
- VIX：總管推薦「取美東日期早於 D 的最後一根」（前一個已收盤美股交易日）—— ⚠️ 這是符合 DEC-070 語意的**一種候選實作**，**不是客戶裁示**；替代為美東牆鐘＋收盤 cutoff、Yahoo metadata（未實測，只能當交叉檢查）。
- VETO-TRACE：推薦混合方案 C（歷史紀錄新增精簡 trace 欄位、schema 只增不改；完整快照另上傳 artifact；非 VALID 列也帶 trace）。
- PIT：錨定 D 依證交所日曆；台股輸入 as_of＝D（以資料日期驗證）〔客戶原文為「台股輸入以同一錨定交易日 D 為原則」（「為原則」）；Required Core（外資期貨、MA5）同日已裁示，Optional 台股輸入（PCR、BIAS240）例外範圍待實作批定〕；MA5 五根對得上交易日曆、缺一根＝無法評估；MA5／BIAS240 共用同一次 ^TWII 抓取；`dropna` log 筆數。
- 細節與剩餘待辦：BACKLOG `VN1-PG-VIX-ASOF`／`VN1-PG-VETO-TRACE`／`VN1-PG-PIT-CONSISTENCY`。

## 11. Market Regime／Market State 的定位

- 現行 `market_regime`（多頭／震盪／空頭）是 Risk Cap 引擎依上限分級的**輸出**（§4），不是獨立模型；`macro_state_locker.normalize_regime` 做中→英正規化。
- Regime 作為 Context（非 Core）：`VN-23`，Research Candidate；Context 升 Core／hard veto 須客戶裁示（DEC-009；D18）。
- 「Market State」：**GitHub 無定義來源**；Regime／State／Conflict Resolver 的統整為候選 `VN1-C-REGIME-RESOLVER`。
- 📌 2026-10-22（append-only）：市場位階／指標危險度／Risk Cap／台股趨勢四概念分開、同名不同義 regime 的對照見 §22.3（客戶要求不合併、不建綜合分數；DEC-071）。

## 12. 決策層候選構想（**一律 Candidate／Decision Gate，未核准**）

| 構想 | 現況與出處 |
|---|---|
| Shadow Mode | **程序要求已裁示**：正式加減碼比例須經「資料驗證 → 規則設計 → 回測／Shadow Mode → 客戶裁示」（DEC-053；D17）；Required Core 分類非永久、日後以校準／Shadow 證據回客戶裁示（DEC-048）。**Shadow Mode 本身的實作與結構＝Candidate**（`VN-31`；Blueprint §19） |
| Counterfactual evaluation | Candidate（`VN1-C-COUNTERFACTUAL`） |
| Hysteresis／persistence／cooldown | Candidate（`VN1-C-HYSTERESIS`） |
| Calendar context | Candidate（`VN1-C-CALENDAR`） |
| Data Quality SLO | Candidate（`VN1-C-DQ-SLO`） |
| Market Decision Snapshot | Candidate（`VN1-C-DECISION-SNAPSHOT`；相鄰 `VN-27` Decision Log） |
| Conflict Resolver | Candidate（`VN1-C-REGIME-RESOLVER`；相鄰 `AUD-C10` 方向相反無仲裁） |
| No-Action Zone | Candidate（`VN1-C-NO-ACTION`） |
| Action Engine | **邊界已裁示**：方向性 Action 有條件允許（DEC-054），但不是實作授權；`VN-09`／`VN-10` 是 DEC-056 的方向登記，引擎規格與狀態轉移規則仍待 Decision Gate（DEC-056 第 3 點；Blueprint §16） |

- **候選構想之間的關係（只是候選構想的關係，不是已定架構）**：Blueprint 的概念稿把 Shadow 結果與正式結果放在同一個 Decision Log 結構比較（Blueprint §19）；Counterfactual 與 Decision Review（`VN-29`）、前進式驗證（`PROJECT_RULES.md` 第 40 節 §2.3）相鄰；Conflict Resolver 處理 Regime 與其他訊號方向相反（`AUD-C10`）；No-Action Zone 併 Action 規格批評估。彼此的順序與介面**未定**。

## 13. Rule／Parameter versioning

- 已存在：`RISK_CAP_RULESET_VERSION`（`risk_cap.v2`）、`HISTORY_SCHEMA_VERSION`（`risk_cap_history.v1`）、`shared/fundamental_prescreen_thresholds.py::PRESCREEN_VERSION`；停用訊號保留歷史版本、不改寫歷史 Decision（DEC-049）；凍結 cohort 不改寫、方法版本切換須保留（DEC-050；D15）。
- 規則、資料、Thesis 的整體版本化：`VN-30`（open）。**參數（門檻）版本化的正式規則：GitHub 無定義來源。**

## 14. Derived dataset persistence 原則

- 可重建（程式＋外部源可重產）vs 不可重建（凍結快照、使用者資產）的刪除界線：`PROJECT_RULES.md` 第 39 節 39.3（原 §-1.5.F 判定 3(5)）。`data_cache/forward_test/picks.parquet` 屬不可重建，GC 不得碰。
- Git repo 不當 production datastore（DEC-062 Q4）；系統歷史放系統 Sheet（DEC-063）；新 UI Risk Cap 獨立快照（DEC-052）。
- derived datasets 持久化 inventory：Candidate（`VN1-C-DERIVED-INVENTORY`）。

## 15. 自動資料來源 vs Proxy（代理值）

- **已有出處的部分**：代理值只顯示、不計分；停用項明示停用；沒有資料來源不得宣稱通過（DEC-062 Q5）。M1B 代理值只顯示不計分、裁決設有效期限（DEC-037；期限值未查）。官方只缺外資時不跨來源拼 FinMind（DEC-035；D16）。多源依權威分級與 fallback 順序取第一命中、禁止平均（`PROJECT_RULES.md` 第 40 節 §2.1）。新增或替換 production 來源屬 Decision Gate（`PROJECT_RULES.md` §4 #3）。
- ~~更廣的「自動來源 vs Proxy」原則：**GitHub 無定義來源；不得推測。**~~（注意：此處 Proxy 指代理值，不是 NAS 網路 proxy。）（2026-10-24 有意識的更新，不是漏刪，決策者 AI 總管（事實更正：B 組治理文件盤點指出本句已過時））
  **現行**：GitHub **已有**出處 —— `PROJECT_RULES.md` 16.1「proxy ≠ real data」（客戶 2026-10-23 Freeze §9 首句；後半句「代理值不得以正式資料的身分顯示或計分」屬撰寫組整理，Freeze §9 全文未入庫）、本檔 §29.3；客戶 2026-10-10〈資料品質、資料來源與公式正確性治理規則〉§六禁止「把 fallback 資料偽裝成主來源」（C 類，handoff 分支 `HANDOFF.md@1510f3f0:563-580`；main 落點 DEC-008 為摘要）。⚠️ 但 BIAS240 估算、PCR 法人估算、台灣 PMI 標記值「算不算代理值」及能否計分，**仍待** `PROXY-SEMANTICS` 裁示（DEC-077 3B；`docs/BACKLOG.md` `CV1-DR-11`；本檔 §31）。

## 16. cleanup／dead code／old UI 治理

- GC 是任務的收尾義務，不是找任務的理由；本次改動造成的孤兒才在本次清（`PROJECT_RULES.md` 第 39 節 39.3（原 §-1.5.F 判定 3）；§-1）。
- New UI 是唯一主線；舊 UI 凍結、實體刪除屬不可逆操作，須客戶裁示（DEC-019、DEC-020；D1／D2）。死碼登記不動工（`PROJECT_RULES.md` §5；`PROJECT_RULES.md` 第 41 節 §8.2.A.2）。

## 17. 重要限制

- **workflow 須客戶手動觸發**：從 claude.ai 整合以 API dispatch workflow 會得到 403（DEC-063 狀態補註「代理觸發 403」），所有 run（dry-run、wif-auth-only、權限測試、production-write）都由客戶手動觸發。
- **pandas 3.1**：只修了測試（#899，`tests/test_batch_z2_nonfinite.py`）；`requirements.txt` 宣告 `pandas>=2.0.0,<4.0.0`，未排除 3.x；production 程式在 3.1 下的相容性**未稽核**（BACKLOG Candidate）。
- 沙箱跑不到 Streamlit Cloud 與真 Google 登入；部署端結果以客戶回報為準（`docs/HANDOFF.md` §6）。
- main 會被每日 cron 資料 commit 推進（`PROJECT_RULES.md` §2）。
- Claude Code session 內 `gh` 的 GraphQL 呼叫回 403，須改用 REST（2026-10-22 單一 session 觀察，可能隨環境變動，使用前重測）。

## 18. App-ready 方向（**研究方向，非已核准 refactor**）

- 客戶 2026-10-19 接手提示 §16 原話要點：「目前不替換 Streamlit。」保留 Python data／rules engine；長期 layering「資料層 → Rule／Decision Engine → API-ready → Streamlit／未來 App」；「PWA / Web App 優先於 Flutter / React Native / native。」未來安全點做「App-ready architecture audit」，「只 audit / research，不代表已核准 refactor」；「不得拿此方向中斷目前 1.0 工作」。
- BACKLOG 指標：`VN1-C-APP-READY-AUDIT`（Candidate）。

## 19. 已核准 vs Candidate／Decision Gate 的界線

- **Approved**：`docs/DECISIONS.md` 狀態「生效」的 DEC；`PROJECT_RULES.md` §13 D1～D19；`CLAUDE.md`。
- **Candidate／Decision Gate**：BACKLOG §4（`CV1-DR-*`／`CV1-RC-*`）、§5（`VN-*`）、5.1.5（`VN1-C-*`）、Blueprint 線框與 `BP-DR-*`。
- 登記不構成動工授權（`PROJECT_RULES.md` 第 39 節（原 §-1）；DEC-002）；DEC-054／056／057 都不是實作授權。須停下問客戶的事項見 `PROJECT_RULES.md` §4。

## 20. GitHub 無定義來源（不得推測；待客戶提供或研究後經 Decision Gate）

- Market Direction v2（`VN1-C-MD-V2-AUDIT` 只有標題）。
- valuation／breadth／positioning／crowding 訊號的定位（Core／Context／不採用）。
- `published_at`／`available_at` 欄位契約。
  📌 2026-10-22 註：DEC-070 只裁示**語意**（盤後且 D 日必要台股資料均已正式可得；VIX 只用已完成收盤資料），**未定欄位契約**；本條仍成立。
- multi-Sheet 細節（UI 流程、資料模型、權限模型）。
- 期貨結算日規則。
- 「自動來源 vs Proxy」更廣原則；「Market State」定義；參數（門檻）版本化規則。
- 「台股趨勢」「國際趨勢」定義（2026-10-22 新增，append-only；DEC-071 第 5 點只定兩主軸名稱；本輪寫入前全 repo grep 0 命中；⛔ 不得與市場位階／指標危險度／Risk Cap 合併、不得成綜合分數；`VN1-MT-TREND-DEF`；見 §22）。
- 真實市場廣度（漲跌家數）的正式來源與可達性（2026-10-23 新增，append-only）：`daily_data_fetchers.fetch_adl` 註解稱 TWSE MI_INDEX 永久停用，但 sector_flow cron 2026-10-22 仍讀到 MI_INDEX，矛盾未查清；代理 ADL／旌旗是否續計分屬 Decision Gate `DH-GATE-BREADTH`（見 §25）。
- 資料健康狀態的判定規則與全站狀態列「N 項需處理」的計數口徑（2026-10-23 新增，append-only）：`docs/vnext/DATA_HEALTH_AUDIT_2026-10-23.md` 第 6、7 節只是**草案**；四類狀態的客戶原文定義見該檔第 2 節；`DH-DATA-CENTER`。

## 21. 治理入口（只列指標）

- 新對話啟動、優先序、Handoff Save Check、Context Loss Check：`PROJECT_RULES.md` §15（DEC-067、DEC-068）。
- 靜默自主巡航與回報格式：`PROJECT_RULES.md` §3（DEC-059、DEC-060）；客戶回報語言：DEC-069。
- Minimum Sufficient Effort 與階段邊界 Effort Check：`PROJECT_RULES.md` §9（DEC-059、DEC-061）。
- 額度／context 預判不足時的提前落盤（預判性 Safe Checkpoint）：`PROJECT_RULES.md` §11（DEC-079）。
- Scope Inflation Guard（新發現分 P0／P1／P2，P2 只登記不插隊、不因此開新 Stage）：`PROJECT_RULES.md` §23（DEC-103，客戶 2026-10-28；append-only）。

## 22. 大盤／市場趨勢研究框架與 repo 對照（Research Framework，非 Approved）

> 2026-10-22 新增（客戶同日訊息；DEC-071）。量測：`origin/main`＝`08272e5`（#902；撰寫組 `git log` 實查），cron 會推進 tip，引用前重查。剩餘待辦只在 BACKLOG 5.1.6（`VN1-MT-*`）。

### 22.1 客戶 UI 方向（已確認；出處 DEC-071，本節只摘要）

- 新 UI 視覺方向維持；舊 UI 既有功能與判讀邏輯是新版重要參考、不因簡化而大量刪除；第一個主頁改以「大盤／市場趨勢」為核心（不再以「今天」）；導航後續重新命名（候選非 final）；市場趨勢研究只保留兩主軸：台股趨勢、國際趨勢；「大盤」字樣必須明確保留。
- ⛔ 不是動工授權、不取代 DEC-003 線框 gate、不授權修改或刪除舊 UI（DEC-019／020）。與 DEC-057「首頁不是 Dashboard」、DEC-062 Q1 今天頁的張力**未解決**（`VN1-MT-HOME`）；客戶用詞「今天／找標的／我的持股／我的」與 repo 現存兩套名稱（DEC-017 五頁、DEC-062 四格送審範圍）都不完全相同（`VN1-MT-NAV`）。

### 22.2 研究框架（**Research Framework，非 Approved、非 production rule**）

> 出處：客戶訊息 2026-10-22，經總管轉交；總管已逐字比對客戶訊息（撰寫組未見原件）。
> ⚠️ **以下是客戶提供的蕭碧燕老師資料，只保存研究框架**。repo 查無任何相關 Decision ⇒ 一律**不是** Approved production rule。客戶原文逐字：「以上屬 Research Framework；除非 repo 已有正式 Decision，否則不得寫成 Approved production rule。」
> ⛔ 客戶原文逐字：「不要建立新的綜合分數。」「尤其不要把：「市場位階」「指標危險度」「Risk Cap」「台股趨勢」四者合併成同一概念。」（見 22.3）。⛔ 歷史泡沫案例的數字**不得**成為門檻或 production threshold（客戶原文：「歷史泡沫案例只作研究比較，不直接變成永久 production threshold。」）。任何一項要變成正式判斷依據，須經 Decision Gate（DEC-009；`PROJECT_RULES.md` §4）。

**台股**（客戶原文逐條）
- 短期修正與長期趨勢應分開閱讀。
- 使用「EPS × PE」建立台股加權指數的情境估值矩陣。
- EPS × PE 是大盤估值方法之一，不代表完整的市場趨勢判斷。
- 外資籌碼是台股趨勢的重要觀察面向。
- AI／CSP 資本支出可透過台灣供應鏈企業獲利與 EPS 預期影響台股；同時也要保留資本支出過高、現金流下降的反面風險。

**國際**（客戶原文逐條）
- 研究框架會同時觀察長天期公債殖利率與景氣領先指標。
- 重點不只是絕對數值，也包括兩者的方向。
- 歷史泡沫案例只作研究比較，不直接變成永久 production threshold。
- 國際景氣／利率環境可透過企業投資、AI/CSP CAPEX、台灣企業獲利與 EPS 影響台股。

### 22.3 四個概念分開（客戶原文「尤其不要把：「市場位階」「指標危險度」「Risk Cap」「台股趨勢」四者合併成同一概念。」；現況以程式為準）

| 概念 | repo 現況（`檔案::符號`） | 問的是什麼 |
|---|---|---|
| **市場位階** | `src/services/allocation_service.py::get_macro_regime`（包 `macro_state_locker.get_macro_state`；仲裁 `shared/regime_arbiter.py::arbitrate_regime`；標籤 `shared/allocation_decision.py::REGIME_LABEL`） | 多空（SPEC.md §16.5） |
| **指標危險度** | 16 盞燈 `shared/macro_buckets.py::BUCKET_DANGER_SPECS`；`src/ui/tabs/tab_macro_v2.py::overall_verdict`（worst-of、不含多空） | 指標有多危險（不含方向）；與位階**並列**，SPEC §16.5「不平均、不取 worst、不合成第三顆燈」 |
| **Risk Cap** | `src/services/macro_state_locker.py::calculate_system_state`（risk_cap.v2；§4） | 建議持股上限 |
| **台股趨勢** | **無定義**（本輪寫入前全 repo 0 命中；`VN1-MT-TREND-DEF`）；原料候選（未定義前只是候選）＝`src/services/market_strategy.py::get_market_assessment`（MA5/60/120/200、MA120 斜率 → `mkt_info`）；⛔ `classify_long_term_regime` 同名不同義、易混淆，未經客戶定義不得當台股趨勢原料 | 待客戶定義 |

- **同名不同義的 regime（易混淆）**：`src/compute/macro/macro_helpers.py::classify_long_term_regime`（12M 長期位階，舊 UI；⛔ 未經客戶定義不得當台股趨勢原料）；`calculate_system_state` 輸出的 `market_regime`（Risk Cap 上限分級，§11）；另舊版 `src/ui/tabs/macro/section_cross_ai.py` 有自判的「目前總經位階」（獨立 QA 已讀原碼確認 `render_section_cross_ai` 渲染「① 目前總經位階」）。皆**不是**「市場位階」SSOT。
- ⚠️ `src/data/macro/leading_indicators.py` 是**籌碼先行指標**（期貨／PCR 等），**不是景氣領先指標**。

> 📌 **2026-11-03 DEC-125 後註（append-only；§22 上文一字未改）**：客戶 2026-11-03 (10) A1／A2 再確認並擴充台股／國際維度清單（台股新增融資／市場擁擠度／回撤與市場風險／市場廣度；國際新增殖利率曲線／PMI／Inflation／Fed／Real Yield／VIX／Credit Spread／USD／Major Equity Markets），正式 Research Baseline 見 `docs/vnext/MARKET_TREND_RESEARCH_BASELINE_2026-11-03.md`（與本節 22.2 取聯集，不取代）；規則見 `PROJECT_RULES.md` 第 28 節。

### 22.4 研究框架 → repo 對照（簡表）

| 研究框架 | repo 現有資料／規則 | 舊 UI | 新 UI | 缺口／分類（BACKLOG） |
|---|---|---|---|---|
| 短期修正 vs 長期趨勢 | `get_market_assessment`（均線、MA120 斜率）；`classify_long_term_regime`（12M，同名不同義、易混淆） | `get_market_assessment` 有；長期位階 `classify_long_term_regime` 只間接餵雙速合議卡（`section_long_term.py` 檔頭：UI 已移，保留 `_lt`） | 經 `macro_refresh_service` STEP_MARKET 間接用 `mkt_info`；長期位階未接 | 部分存在／已存在但新版漏接／需要 Decision Gate（切法未定義）→ `VN1-MT-TREND-DEF`、`VN1-MT-LEGACY-GAP` |
| EPS×PE 大盤情境估值 | 大盤層級不存在；EPS、本益比只在個股層；`risk_radar.synthesize_dual_verdict` 的 `valuation_level` 參數無人產生 | 無 | 無 | 缺資料／Research Candidate（大盤 EPS／PE 來源未定；新資料源＝Decision Gate）→ `VN1-MT-VALUATION` |
| 外資籌碼 | 現貨 `foreign_net` 燈、期貨 `fut_net` 燈（`leading_indicators.finmind_fut_oi`；Risk Cap 紅線三（外資期貨淨口＋跌破 MA5）的輸入之一）、`tw_macro.fetch_foreign_consecutive_days`、hot_money | 有 | 只經燈與 Risk Cap 間接；連買／hot_money／明細未接 | 已存在可重用（燈）／已存在但新版漏接 → `VN1-MT-LEGACY-GAP`、`VN1-MT-IA` |
| AI／CSP capex 傳導（含 capex 過高、現金流下降的反面風險） | 大盤層級不存在；`capex_intensity` 只在個股層；Blueprint `BP-RC-07`（AI CapEx 下修情境）、`BP-RC-08`（產業雷達 CapEx） | 無（大盤層） | 無 | Research Candidate／缺資料 → `VN1-MT-CAPEX-EPS` |
| 長天期公債殖利率：水位 | 16 燈 `us10y`（FRED DGS10 單點）；30Y 不存在 | 有（另 `risk_radar._signal_yield_10y_shock` 單日 bp 衝擊） | 有（16 燈） | 已存在可重用／缺資料（30Y）→ `VN1-MT-YIELD-CLI` |
| 長天期公債殖利率：方向 | 方向列刻意 mode none（`shared/lamp_direction_thresholds.py`；不混源 ^TNX）；中長期方向計算不存在 | ^TNX 走勢小圖（`section_long.py`，`cl_data['intl']`）＋`risk_radar._signal_yield_10y_shock` 單日 bp 衝擊 | 無 | Research Candidate／已存在但新版漏接（^TNX 走勢；與 DGS10 燈值不同源，⛔ 不得混源）／需要 Decision Gate（改方向規則或取數源）→ `VN1-MT-YIELD-CLI` |
| 景氣領先指標：水位與方向 | `tw_macro.py::fetch_ndc_leading_index`（mom／smooth6m／inflection／trend）；`shared/fred_series.py::FRED_CHN_OECD_CLI`（只中國、只水位）；美國／全球 CLI 不存在（`data_registry.py` 雖把 `HG=F` 標為「全球景氣領先指標」，但無 fetcher 抓取） | NDC（`section_state`）、中國 CLI 有 | 未接；相鄰：16 燈 `ism_pmi`（顯示名台灣 PMI）、`ndc_signal`（含方向列，`page_today.py::_session_ndc_series`）；兩者不等於景氣領先指標 | 已存在但新版漏接（NDC）／缺資料（美國／全球 CLI）→ `VN1-MT-YIELD-CLI`、`VN1-MT-LEGACY-GAP` |
| 殖利率×領先指標方向組合；歷史泡沫比較 | 不存在 | 無 | 無 | Research Candidate（案例只作研究比較，⛔ 不成門檻）→ `VN1-MT-YIELD-CLI` |
| 國際景氣／利率 → 企業投資 → 台股 EPS | 不存在（大盤 EPS 不存在） | 無 | 無 | Research Candidate／缺資料 → `VN1-MT-CAPEX-EPS`、`VN1-MT-VALUATION` |
| 定位：市場位階 | 22.3 | 有 | 有（位階卡） | 已存在可重用；⛔ 不與其他三者合併 → `VN1-MT-TREND-DEF` |
| 定位：指標危險度 | 22.3 | 有 | 有（危險度卡） | 已存在可重用；⛔ 不與其他三者合併 → `VN1-MT-TREND-DEF` |
| 定位：Risk Cap | 22.3、§4 | 有 | 有（建議持股卡） | 已存在可重用；⛔ 不與其他三者合併 → `VN1-MT-TREND-DEF` |
| 定位：台股趨勢／國際趨勢 | 無定義 | — | — | 需要 Decision Gate → `VN1-MT-TREND-DEF`；版面 → `VN1-MT-IA`（DEC-003） |

### 22.5 揭露（`PROJECT_RULES.md` 第 37 節 37.3（原 §-2 規則 6））

- 本節 mapping 由**兩組唯讀盤點＋總管抽查**（總管轉述）、撰寫組彙整並抽查部分符號（`PAGE_LABELS`、`fetch_ndc_leading_index`、`FRED_CHN_OECD_CLI`、`us10y` 方向列、「台股趨勢」0 命中、新 UI `src/ui/views/page_today.py` 只在註解提到 `classify_long_term_regime`）。
- 「不存在」「0 命中」「未接」類全稱句為 **grep 結果**，**未經第三組驗證**；只能當待驗事項，⛔ 不得作為實作批的前提（實作前須重查）。

## 23. 舊 UI＋既有引擎能力盤點（2026-10-23，對照新 UI）

> 2026-10-23 新增（總管指派「盤點結果接受、先落盤」；非客戶新裁示、⛔ 不是動工授權）。量測 2026-10-23：`origin/main`＝`d07bcfe9`（#904），cron 會推進 tip，引用前重查。剩餘待辦只在 BACKLOG 5.1.6（`VN1-MT-LEGACY-GAP`、`VN1-MT-SSOT-*`）。⚠️ 未窮舉、未經第三組驗證（見 23.5）。

### 23.1 能力總表

| 領域 | 已有能力與真正計算來源 | 新 UI 狀態 |
|---|---|---|
| 大盤綜合判讀 | 位階 `shared/regime_arbiter.arbitrate_regime` → `allocation_service.get_macro_regime`；16 燈 `shared/macro_buckets.BUCKET_DANGER_SPECS`；五桶 `macro_helpers.compute_five_bucket_summary`；總經健康分 `calc_traffic_light`（旌旗 0.6＋大盤評分 0.4） | 已接 |
| 指數技術趨勢 | `services/market_strategy.get_market_assessment`（MA5/60/120/200、連 3 日確認、MA120 斜率、量比、market_score）；指數 K 線 `macro_v2_service.get_twii_ohlc`；BIAS240 | `get_market_assessment` 只經 `mkt_info` 當輸入、畫面未呈現；K 線未接；BIAS240 已接 |
| 廣度 | `daily_data_fetchers.fetch_adl`（^TWII 推估，`is_proxy=True`）；真實家數 `tw_macro.fetch_twse_breadth`；旌旗 | ADL 推估已接；真實家數只舊 UI；旌旗已接 |
| 外資 | 現貨燈 `foreign_net`、期貨燈 `fut_net`；連續天數 `tw_macro.fetch_foreign_consecutive_days`；熱錢（計算在 L5 `src/ui/tabs/hot_money.py`） | 兩燈已接；連續天數、熱錢未接 |
| 融資融券／散戶／PCR | 融資燈；融券、韭菜、投信／自營、PCR 數值 | 融資燈已接；其餘未接（PCR 僅 Risk Cap Optional） |
| 總經單燈 | VIX、台灣 PMI、美國核心 CPI、10Y、DXY、出口、NDC 燈號；M1B/M2 | 已接；M1B/M2 顯示不計分（腿停用） |
| 景氣領先 | NDC 領先 `tw_macro.fetch_ndc_leading_index`；中國 CLI 與中國 regime（`tw_macro.fetch_china_macro`、`classify_china_regime`） | 未接 |
| 國際 | 總經指南針 `macro_core.fetch_macro_compass`；全球風險雷達 `risk_radar.detect_risk_radar`（9 燈）；跨資產資金流 `compute/macro/flow_engine`；國際指數 `daily_checklist.INTL_MAP/TECH_MAP`（資料經 refresh 抓進） | 表格未呈現 |
| Risk Cap | `calculate_system_state`＋三條 Hard Veto；`get_allocation` | 已接 |
| 個股選股（page_find） | `fundamental_screener_service.get_ranked_picks/build_trend_map`、shortage、rs_leader、pe_low、空頭濾網、sector_flow、sector_heatmap | 已接 |
| 個股判讀（page_inspect） | 財報體檢、357、20 日籌碼＋異常值、ETF 折溢價／配息／同儕／品質 | 已接；⚠️「健康度」卡是財報體檢分，與舊 UI 技術健康 6 因子 `scoring_helpers.calc_health_score` **同名不同義** |
| 個股技術與策略 | 6 因子技術健康、RSI、KD（`fetch_metrics` 已算 `kd_state`；持股評估 `assess_stock` 有讀，`page_inspect` 畫面未呈現）、MACD、量比、VPOC、VCP、布林／squeeze、軋空、RS 分數、多因子評級 `score_single_stock`、統一判決、乖離過熱、型態目標價、15 項深篩（L5 `tab_stock_picker._check_*`，舊 UI 多檔比較仍用）、出場訊號、風報比／部位 | 未接（page_why AI 問答工具可間接呼叫 `get_stock_score`／`get_risk_plan`／`get_financial_health`） |
| 個股籌碼明細 | 集保大戶、個股融資融券、V4 相對籌碼 | 未接 |
| ETF | 配息站、壓測、VaR、配息現金流；7 維評分、留／觀察／換、智慧選 ETF、效率前緣、重疊度、股債一致性、ETF 明細七段 | 前四項已接；其餘未接 |
| 持股風控 | 燈牆、80/20、停利、換股；風險貢獻、產業集中度、組合限額／停損；觀察清單 | 燈牆／80/20／停利／換股已接；風險貢獻、集中度、組合限額／停損未接；觀察清單讀取已接、寫入未接 |
| 訊號推播（不在 UI） | 持股每日推播、週報；每日選股、觀察清單推播 | 前兩者有排程；後兩者排程已停（只看 yml） |
| 歷史快照 | macro_history、sector_flow、`risk_cap_state.json`、校準；前進式驗證 `picks.parquet`；總經前進式驗證；Risk Cap History Sheet | 前四者已接；`picks.parquet` 未接；總經前進式驗證只寫不讀；History Sheet 只 PoC |

- **名詞**：`src/ui_v2/` 是新 UI 引用的版面契約／卡面函式庫（`app_today.py`、`render.py` 為獨立預覽原型），**不是另一套 UI**。「v2」有三種指涉：`tab_macro_v2.py`（舊 UI 總經分頁）／`src/ui_v2/`（卡面函式庫）／IA v2 `src/ui/views/`（新 UI View 層）。

### 23.2 舊能力 → 新四頁候選 mapping

> ⚠️ 新四頁「📊 大盤趨勢／🎯 標的雷達／⚡ 交易行動／🛡️ 持股防護」是**客戶候選、非最終導航裁示**；DEC-017 五頁仍生效（`VN1-MT-NAV`）。⛔ 不是動工授權；版面變動須先出線框（DEC-003）。

| 候選頁 | 舊能力 |
|---|---|
| 📊 大盤趨勢 | 位階、危險度、Risk Cap（三張並列不合併）、指數技術趨勢、K 線、廣度、外資、融資融券、韭菜、PCR、NDC 領先、國際指數、指南針、風險雷達、資金流、板塊潮汐 |
| 🎯 標的雷達 | 選股網、熱力圖、個股技術／籌碼／估值／財報、ETF 7 維與智慧選、深篩 |
| ⚡ 交易行動 | 出場訊號、風報比／部位、型態目標價、換股、停利、80/20 |
| 🛡️ 持股防護 | 燈牆、壓測、VaR、配息現金流、風險貢獻、集中度、組合限額；Risk Cap 天花板僅 presentation |
| 無位置 | 憑什麼（教學、資料體檢、AI 問答）、「我的」頁 |

- **原則**：同一能力多頁引用時只有**一處 SSOT 計算**，其餘頁只做 presentation，⛔ 不得複製第二套。

### 23.3 真正缺口三類

1. **已有未接**：見 BACKLOG `VN1-MT-LEGACY-GAP`（23.1「未接」各列）。
2. **部分存在需整理**：見 BACKLOG 5.1.6 `VN1-MT-SSOT-*` 各條（ATR 停損、fakeout、時間停損、MA5/MA100、持股水位、ADL 標示、ISM PMI 錯置、總經前進式驗證、文件／教學無資料流）。
3. **真正沒有**：大盤 EPS×PE、大盤 forward EPS、大盤本益比、AI／CSP CAPEX、TIPS（`calc_real_rate` 是政策利率−CPI、非 TIPS，且無 production caller）、美 2Y／10Y−2Y／10Y−3M、30Y、台灣／美國／全球 OECD CLI、借券、Sahm 資料 → 一律 **Research Candidate／缺資料**，⛔ 不得升格 Approved。

### 23.4 台股趨勢／國際趨勢現有原料

| 主軸 | 已有資料 | 已有規則 | 缺資料 | 缺定義 |
|---|---|---|---|---|
| 台股 | ^TWII 多年日線、BIAS240、廣度（推估＋真實）、旌旗、外資現貨／期貨、融資融券、PCR、USDTWD、NDC 燈號／領先、台灣 PMI、出口、板塊潮汐 | `market_strategy`、位階仲裁、16 燈門檻 | 大盤 EPS×PE、forward EPS、CAPEX | 台股趨勢本身（`VN1-MT-TREND-DEF`） |
| 國際 | ^GSPC／^DJI／^IXIC／^SOX、科技權值股、VIX／VIX3M、FRED DGS10 與 ^TNX（⛔ 不同源不得混源）、DXY、美核心 CPI、Fed Funds、HY OAS、MOVE、區域／跨資產 ETF、中國 CLI | 風險雷達、`flow_engine` z-score、10Y／DXY 燈 | 2Y／利差、30Y、TIPS、美／全球 CLI、美 ISM（`macro_core.fetch_ism_pmi` 有 fetcher 無 caller） | 國際趨勢本身、殖利率×領先方向規則 |

- ⛔ 四概念（市場位階／指標危險度／Risk Cap／台股趨勢）**分離、不得合併、不建綜合分數**（§22.3；DEC-071）。

### 23.5 揭露（`PROJECT_RULES.md` 第 37 節 37.3（原 §-2 規則 6））

- 方法：四組唯讀盤點＋兩組獨立稽核讀原碼抽驗後修正（總管轉述）；撰寫組只彙整，**未逐項重查**。
- **未窮舉**：「已接／未接」以 grep `src/ui/views` 為準，**未追動態 import**；「0 讀取」「無 caller」「無 fetcher」類全稱句為 grep 結果。
- 第二輪修正**未經第三組驗證** ⇒ 本節只能當待驗事項，⛔ 不得作為實作批的前提（實作前須重查）。

## 24. 產品方向：底層完整、前台極簡（DEC-072）

> 2026-10-23 新增（客戶同日訊息；裁示全文與「與其他 DEC 的關係」只在 `docs/DECISIONS.md` DEC-072，本節只摘要）。剩餘待辦見 BACKLOG 5.1.6（`VN1-MT-NAV`、`VN1-MT-HOME`）、5.1.2 `BP-DR-01`、5.1.7 `DH-DATA-CENTER`。

- 客戶原文：「目前方向是「底層能力完整，前台流程極簡」。」狀態＝產品方向（**暫定**）；⛔ 未核准線框、⛔ 非動工授權。
- 投資主流程暫定四頁（各頁回答一個問題，客戶原文）：
  - 📊 大盤 —「現在適合承擔多少風險？」台股趨勢、國際趨勢、Risk Cap、重要警示；首屏先給結論與少數關鍵原因，詳細指標 progressive disclosure。
  - 🎯 標的 —「現在有哪些值得看的？」「找標的＋查一檔」整合為同一主頁，點選標的直接進同一流程的詳細健檢；底層能力保留、不製造大量頁面層級。
  - ⚡ 行動 —「現在有什麼需要處理？」僅盤點既有 deterministic action 能力；不新增未核准的買賣語意、加減碼比例或新投資規則。
  - 🛡️ 持股 —「我的投資組合健康嗎？」持股健檢、曝險、集中度、風險、壓測等。
- 輔助入口：👤 我的（帳戶／設定）；🩺 資料中心（資料維護與健康狀態，不屬主要投資流程）。「憑什麼」轉為各頁 contextual explainability，不作主要導航。主 UI 只放簡單全站狀態（例「🩺 資料健康：🟡｜3 項需處理」），點擊才進資料中心（規格草案見 §25）。
- ~~**現行仍照舊**：DEC-017 五頁（`shared/ia_nav.py::PAGE_LABELS`）在新線框經 DEC-003 拍板前仍為現行實作依據；DEC-062 Q1 四格送審範圍待依新方向調整（原條不刪）；~~ **現行（2026-10-29）**：四主導航 📊 市場／🎯 標的／💼 持股／👤 我的（DEC-091 §二／DEC-092／DEC-097；`shared/ia_nav4.PAGE4_LABELS`）為預設；DEC-017 五頁與本節「⚡ 行動、🩺 資料中心」頁面結構已被取代（`docs/vnext/PHASE1_SUPERSEDE_MAP_2026-10-29.md` §2）；「底層能力完整，前台流程極簡」原則仍有效（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留）；舊 UI 不改不刪（DEC-019／020）。
- ⛔ 第 1 點同列「台股趨勢、國際趨勢、Risk Cap」不代表合併；四概念分開（§22.3）。「台股趨勢」「國際趨勢」仍無定義（§20、`VN1-MT-TREND-DEF`）。
- §23.2 的候選頁名（📊 大盤趨勢／🎯 標的雷達／⚡ 交易行動／🛡️ 持股防護）是盤點時的候選；客戶較新用詞見本節，仍非 final（`VN1-MT-NAV`）。

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=353-369 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L353–L369（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L120–L136）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L353–L369 → [分冊 L120–L136](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 25. Data Health Audit 摘要（2026-10-23）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 26. Minimum Sufficient Model／Effort Gate（DEC-073，2026-10-23）

> 2026-10-23 新增。規則本文只在 `PROJECT_RULES.md` 第 9.0 節（另見第 3、15 節）；客戶原文全文只在 `docs/DECISIONS.md` DEC-073。本節只是摘要，⛔ 不是規範來源。

- 每個下一完整工作階段／Batch 開始前，必判**模型／能力等級＋Minimum Sufficient Effort**（Low／Medium／High；分級見 9.1）。
- 目前設定**低於**所需 → 立即停手、不硬做、不假設已切換、不降低問題複雜度繞過；回報建議模型／Effort、不足原因、切換後工作，等客戶確認已切換。這是 Silent Autonomous Cruise 的正式例外。
- 目前設定**高於**所需 → 不需為形式要求降級（修訂 DEC-059／DEC-061 的降級主動提醒）。
- 新對話啟動與每階段前都執行 Gate；`docs/HANDOFF.md` 第 0 節記錄下一階段建議模型／Effort（僅供參考，須重新判斷）。

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=379-612 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L379–L612（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L142–L375）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L379–L393 → [分冊 L142–L156](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 27. Data Health 修復計畫提案（2026-10-23；DEC-074 B 落地＋其餘 🔴 分批）
  - 原 L394–L422 → [分冊 L157–L185](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 28. Data Health 批 A＋1' 實作完成（2026-10-23；~~待 PR 合併~~ 已合併 #910，merge `066f461e`（2026-10-24 更新，有意識的更新，不是漏刪，決策者 AI 總管（事實更新）））
  - 原 L423–L482 → [分冊 L186–L245](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 29. 2026-10-23 GitHub 交接 Freeze 耐久狀態
  - 原 L483–L547 → [分冊 L246–L310](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 30. Data Health 批 2 × VN1-PG 邊界研究結論（2026-10-24；AI 研究結論、非客戶裁示；四組獨立＋紅隊）
  - 原 L548–L561 → [分冊 L311–L324](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 31. `PROXY-SEMANTICS`／C2 Decision Gate 研究摘要（2026-10-24，~~待裁示~~ **已裁示 DEC-080**（2026-10-24 有意識的更新，不是漏刪，決策者 客戶；DEC-080））
  - 原 L562–L593 → [分冊 L325–L356](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 32. 2026-10-24 Safe Checkpoint：current-valid knowledge 核對與 AI 總管接手須知（append-only）
  - 原 L594–L612 → [分冊 L357–L375](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 33. C2a-2 接線觀測（2026-10-24；append-only）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=613-621 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L613–L621 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L10–L18）。本處原為下列 1 節（標題逐字）：
  - 原 L613–L621 → [分冊 L10–L18](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-34)：## 34. 📊 大盤頁 Decision Gate 草稿（2026-10-24；append-only；~~**非 Approved**~~ **Q1～Q4 已裁示 DEC-081**（2026-10-25 有意識的更新，不是漏刪，決策者 客戶；DEC-081））
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=618-672 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L618–L672（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L381–L435）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L618–L631 → [分冊 L381–L394](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 35. 📊 大盤頁裁示與「互動控制完整性」完工條件（DEC-081，客戶 2026-10-25；append-only；**Approved**）
  - 原 L632–L644 → [分冊 L395–L407](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 36. 📊 大盤頁實作批與互動覆蓋矩陣初稿（2026-10-25；append-only；**實作完成、~~未驗收~~ 已合併 #922、待客戶驗收**（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管））
  - 原 L645–L656 → [分冊 L408–L419](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 37. 👤 我的 Stage C 裁示（DEC-083，客戶 2026-10-25；append-only；**Approved**）
  - 原 L657–L672 → [分冊 L420–L435](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 38. 👤 我的 P1（Stage D）實作狀態（PR #927，~~**待合併**~~ **已合併 `ab705fbf`**（2026-10-25 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））；2026-10-25；append-only）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 39. Long-lived UI × Sustainable Logic（DEC-085，客戶 2026-10-26；append-only；Approved）

- 客戶 2026-10-26 立永久治理規則 10 條：UI 穩定／資料來源可替換、頁面責任長期穩定、SSOT、規則模組化、AI 可替換、能力守恆（Old→New Coverage）、Data Contract 優先、Missing 語意永久一致、Presentation 與 Decision Logic 分離、可演進不凍結。
- 六頁（📊 大盤／🎯 標的／⚡ 行動／🛡️ 持股／👤 我的／🩺 資料中心）是**責任方向，不等於現行 nav 命名**；命名與導航落地屬後續 IA Decision Gate。
- 規則落點 `PROJECT_RULES.md` 第 19 節；逐字原文與關係見 `docs/DECISIONS.md` DEC-085。
- 不新增功能需求、不改投資公式／門檻／權重／Risk Cap、不改資料來源、**不授權任何 implementation**；與 DEC-019／020／081／082／083 同向、不放寬。
- ⚠️ 單一撰寫組產出，無第二組驗過。

## 40. Quota-safe Resume Checkpoint（DEC-086，客戶 2026-10-26；append-only；Approved）

- 規則：額度／對話／連線／session／context 中斷後，新 session 只靠 GitHub 即可接續；`docs/HANDOFF.md` 為熱狀態，維持極短 Resume Checkpoint（15 欄），不建立 `SESSION_STATE`／`RESUME_STATE`／第二份 handoff。
- `docs/PROJECT_STATE.md`（DEC-068）必須保留；GitHub 操作事實優先於 HANDOFF／聊天記憶；80%／90% 額度門檻是操作門檻、不是產品邏輯。
- 規則落點 `PROJECT_RULES.md` 第 20 節；逐字原文與關係見 `docs/DECISIONS.md` DEC-086。
- 強化 DEC-067／068／079；不取代 DEC-084 與 Silent Autonomous Cruise；不降低任何 Gate；不改產品 code／投資語意。
- ⚠️ 單一撰寫組產出，無第二組驗過。

## 41. No Silent Stop／禁止無提示停手（DEC-087，客戶 2026-10-26；append-only；Approved）

- 規則：任何 user-visible 回覆首行標 🟢／🟡／🔴；🟡 必須說明為何停、要做什麼、精確回覆什麼；🔴 必須列問題、選項、總管推薦與客戶只需回覆的內容；禁止無提示停手；可自動恢復的外部等待（CI／audit／check_suite）屬 🟢。
- 因 🟡／🔴 停手時，Resume Checkpoint 同步記 stop reason／waiting_for_customer／exact customer action／exact resume condition／next single action（第 21 節）。
- 規則落點 `PROJECT_RULES.md` 第 21 節；逐字原文與關係見 `docs/DECISIONS.md` DEC-087。
- 強化 DEC-067／068／079／086；同向 DEC-084；不取代 Silent Autonomous Cruise；不降低任何 Gate；不改產品 code／投資語意。
- ⚠️ 單一撰寫組產出，無第二組驗過。

## 42. Proactive Conversation Handoff／主動建議換新對話（DEC-088，客戶 2026-10-26；append-only；Approved）

- 規則：當 context／token／quota／session 狀態不適合安全繼續下一完整工作階段時，依序完成 Safe Checkpoint → 更新 HANDOFF／Resume Checkpoint → 確認 branch／PR／CI／next single action 可恢復 → 主動回覆「🟡 需要你回覆：建議換新對話。」＋簡短原因＋可直接貼上的接手提示語。
- 禁止 checkpoint 後默默停住、禁止要求客戶重新解釋做到哪裡；接手提示語只做入口，新 session 仍以 GitHub Verification Gate 與 GitHub SSOT 為準；context 仍健康時不得為形式頻繁要求換對話。
- 規則落點 `PROJECT_RULES.md` 第 22 節；逐字原文與關係見 `docs/DECISIONS.md` DEC-088。
- 強化 DEC-086／087／067／068／079；不取代 DEC-084；不建立第二套狀態 SSOT；不降低任何 Gate；不改產品 code／投資語意。
- ⚠️ 單一撰寫組產出，無第二組驗過。

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=709-717 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L709–L717 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L24–L32）。本處原為下列 1 節（標題逐字）：
  - 原 L709–L717 → [分冊 L24–L32](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-43)：## 43. 新 UI Stage B 設計草稿（DEC-082 Stage B；2026-10-26；append-only；~~**草稿，待 Stage C 客戶 Gate**~~ **historical：已由 DEC-089 核准，其六向 IA 再被 DEC-091／092 四頁取代**（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留））
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=710-757 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L710–L757（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L441–L488）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L710–L740 → [分冊 L441–L471](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 44. New UI Stage C 核准（DEC-089，客戶 2026-10-26；append-only；~~Approved~~ **部分 historical：G1（六向導覽）與 Stage D 排程已被 DEC-091／092（D2.5 四頁）與 DEC-109 Phase 2～7 取代；G2／G5／G6／G7 與 7 項補充執行條件仍有效**（承接清單 BACKLOG `P1R-STAGE-D-CARRYOVER`）；本節內的 D2.5／AB／NAV-1／XV 補註為當時進度紀錄，現況見 §45～§48（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新）；上一值刪除線保留））
  - 原 L741–L748 → [分冊 L472–L479](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 45. UI-M 📊 市場頁完成~~待合併~~已合併（PR #965，main `3dad82e0`）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））（DEC-105，客戶 2026-10-29；append-only）
  - 原 L749–L757 → [分冊 L480–L488](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 46. UI-T 🎯 標的頁整合（找標的＋查一檔）~~已實作，PR #968~~ 已合併（PR #968，main `9ec555e7`）（2026-10-29 有意識的更新，不是漏刪，決策者 AI 總管（事實更新））（DEC-107，客戶 2026-10-29；append-only）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=766-773 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L766–L773 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L38–L45）。本處原為下列 1 節（標題逐字）：
  - 原 L766–L773 → [分冊 L38–L45](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-47)：## 47. UI-CORRECTION 新 UI 視覺修正線框草稿（DEC-108，客戶 2026-10-29；append-only；**SUPERSEDED BY DEC-109**（2026-10-29 有意識的更新，不是漏刪，決策者 客戶（DEC-109）；上一值刪除線保留））
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=763-873 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L763–L873（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L494–L604）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L763–L806 → [分冊 L494–L537](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 48. Phase 1 SSOT Reset／Contract Freeze（DEC-109 客戶／DEC-110 總管內部，2026-10-29；append-only）
  - 原 L807–L841 → [分冊 L538–L572](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 49. Final UI Contract Freeze（DEC-122，客戶 2026-11-02；append-only；~~**客戶指示 A 生效；Freeze 內容待客戶拍板（含 Q1～Q3）——不是 Approved**~~ **Freeze 已由客戶拍板（Q1=A／Q2=A／Q3=A，2026-11-02）；Stage A 待 Freeze 獨立驗收 PASS**（2026-11-02 客戶裁示 Q1～Q3 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-122 裁示）＋AI 總管〔事實更新〕；原文刪除線保留））
  - 原 L842–L861 → [分冊 L573–L592](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 50. New UI2 Greenfield Presentation Layer（DEC-123，客戶 2026-11-02；append-only；**客戶裁示生效**；~~Architecture Gate 草案待客戶裁示（G1、G3′、四頁線框、G2＋#996 合併確認）——不是 Approved 架構；目前只存在工作樹、尚未落盤 GitHub~~ **Architecture Gate 已由客戶裁示 Q1～Q4 核准；已落盤 #997；待 #997 獨立稽核＋合併後凍結（現況見 §51）**（2026-11-02 客戶裁示 Q1～Q4 後更新；有意識的更新，不是漏刪；決策者 客戶（DEC-123 裁示）＋AI 總管〔事實更新〕；原文刪除線保留））
  - 原 L862–L873 → [分冊 L593–L604](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 51. New UI2 Architecture Gate 客戶裁示 Q1～Q4（DEC-123，客戶 2026-11-02；append-only；**客戶核准**；~~待 #997 獨立稽核＋合併後凍結——尚未凍結~~ **#997 獨立稽核兩輪完成（第一輪 PASS with fixes → 第二輪 PASS）；**#997 合併即凍結**（merge SHA 由下一位補記）**（2026-11-02 #997 獨立稽核第二輪 PASS 後更新；有意識的更新，不是漏刪；決策者 AI 總管〔事實更新〕；原文刪除線保留））
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=885-901 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L885–L901 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L51–L67）。本處原為下列 1 節（標題逐字）：
  - 原 L885–L901 → [分冊 L51–L67](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-52)：## 52. New UI2 Batch 1：Guard 登記／VM boundary 骨架／Preview 入口骨架（2026-11-02；append-only；實作組單組、待總管複驗）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=879-892 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L879–L892（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L610–L623）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L879–L892 → [分冊 L610–L623](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 53. New UI2 Semantic Correction Gate（DEC-124，客戶 2026-11-02 (8)；append-only；實作組單組、待總管複驗）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=916-928 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L916–L928 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L73–L85）。本處原為下列 1 節（標題逐字）：
  - 原 L916–L928 → [分冊 L73–L85](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-54)：## 54. New UI2 Batch 2（W-1 導覽保真／共用元件三軸呈現／Mobile-first 第一屏＋viewport 量測；2026-11-03；append-only；實作組單組、待總管複驗）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 55. 市場趨勢 Research Baseline 落盤＋中性命名永久規則（DEC-125，客戶 2026-11-03 (10) A 節；2026-11-03；append-only；文件組單組、待總管複驗）

- **依據**：客戶 (10) A1～A5（逐字見 `docs/DECISIONS.md` DEC-125）。基準 `origin/main`＝`e5f9a0d7`（=#1000 `a726b05e` 之後僅一個純資料 bot commit，`src/data/etf/etf_managers.json`；分支 `ccr-a0b4e085-ijdaio`）。
- **做了什麼（docs/governance only；0 production 變更）**：① 新增 `docs/vnext/MARKET_TREND_RESEARCH_BASELINE_2026-11-03.md`（台股 6 維度、國際 11 維度、定位、「不得自行」清單、Pending、現況盤點、與 Freeze §11 關係、A3 兩主軸規格）；② `PROJECT_RULES.md` 第 28 節（中性命名＋兩主軸＋Baseline 永久語意）；③ DEC-125（A 節逐字）；④ BACKLOG §5.1.23 `MKT-RB-*`；⑤ 本節與 HANDOFF Safe Handoff。
- **已存在且只 cross-reference（未建第二份）**：DEC-071、PROJECT_STATE §22、DEC-091(g)／092、Freeze §11、`DEC092-EPSPE-HIGH-GATE`、`VN1-MT-*`、`NSR-*`。
- **現況（FACT，單組）**：repo **沒有**任何已核准的台股趨勢／國際趨勢 validated deterministic contract（`tw_trend`／`intl_trend`＝`NOT_DEFINED`）；相鄰既有正式概念＝市場位階、指標危險度（16 燈）、Risk Cap、持股層 Rule ID 允許名單（皆非趨勢）。大盤 EPS／PE／forward EPS 資料源不存在。
- **A4 命名盤點（grep＋讀檔，未窮舉）**：使用者可見字串未發現老師／個人姓名；識別字層有 v19.174 去識別化遺留（22 個 `MJ_*` alias、`mj_*` 欄位、`*caisen*` 函式 alias、4 個 `tests/test_mj_*.py`、舊快取目錄常數）；**New UI2 範圍 0 命中**。皆只登記（`MKT-RB-NAMING-*`），未改 code。
- **未驗與限制**：文件組單組；盤點非窮舉；§1.1 三定位詞釋義、A3 與產業趨勢的關係、A4 適用範圍皆 INFERENCE，已列疑點待客戶確認（DEC-125 疑點；`MKT-RB-AXES-INDUSTRY-READING`／`MKT-RB-NAMING-SCOPE`／`MKT-RB-NAMING-EPONYM`）。
- **§27 檢查**：新 Rule＝`PROJECT_RULES.md` 第 28 節；新 Decision＝DEC-125；Audit finding／Backlog／Limitation＝BACKLOG §5.1.23 與上列；Migration debt＝無新增（命名債登記於 BACKLOG）；Acceptance item＝待總管複驗 A1～A4 對照。
- **未碰（硬限制）**：`src/`、`tests/`、`shared/`、`app.py`、`requirements.txt`、`tools/`、`scripts/`、`.github/`。

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=909-970 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L909–L970（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L629–L690）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L909–L926 → [分冊 L629–L646](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 56. New UI2 Batch 3（📊 今日結論＋今日主要風險／🎯 雙模式＋搜尋＋查一檔 FAKE／👤 帳戶 skeleton；2026-11-03；append-only；實作組單組、待總管複驗）
  - 原 L927–L940 → [分冊 L647–L660](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 57. New UI2 小型 presentation correction（DEC-127，客戶 2026-11-03「#1001 整體接受」；2026-11-03；append-only；實作組單組、待總管複驗）
  - 原 L941–L970 → [分冊 L661–L690](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 58. New UI2 NUI2-REAL-FEED A 批（A1 Canonical Read Path Mapping／A2 最小 read-only real feed adapter／A3 real-data shadow acceptance；客戶 2026-11-03 (11)；2026-11-03；append-only；實作組單組、待總管複驗）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 59. Presentation Compression ≠ Information Loss（DEC-128）落盤＋Active Rule Supersede Cleanup（客戶 2026-11-03 (13)；2026-11-03；append-only；實作組單組、待總管複驗）

- **依據**：客戶 2026-11-03 指示 (13)（Sonnet 5.5＋Medium；≤3 項；本批以 governance／contract cleanup 為主）。基準 `origin/main`＝`74435cab`（#1003）。逐字見 `docs/DECISIONS.md` DEC-128。
- **一句話**：New UI2 四頁 Human UI 不再顯示完整 L2／L3（為什麼、指標明細、原始資料、provenance、工程／provider 診斷、raw JSON、debug、大量 Missing 清單）；**從 UI 移除 ≠ 刪資料**；完整診斷集中 👤 我的·資料健康度（三層）；Human UI ViewModel ≠ Decision Digest（OneBrain）Context 雙 projection；**現行唯一有效 presentation contract＝`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`**。
- **做了什麼（docs＋測試清理；0 行 `src/`／`shared/`／`app.py` 變更；DEC-129 後 5 處「保護已失效 presentation」的舊斷言已改寫，見 BACKLOG §5.1.26）**：
  - **新 DEC-128**（客戶原文逐字 fence；取代範圍表 S21～S35；不被取代清單；PROVISIONAL (a)～(d)〔📌 (a)(b)(c) 已由 DEC-130 升為正式 Active，見 §60〕）；DEC-072／076／081／091／105／109／111／112／117／122 條頭加 `📌 SUPERSEDED IN PART BY DEC-128`（原文不動）。
  - **`PROJECT_RULES.md` 新第 30 節**（8 點）；§24.2「第一屏三層答不出＝FAIL」加刪除線＋📌；§19.2、§24.1 加 📌。
  - **新 Active Contract 單一入口**`docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md`（四頁優先順序、各頁應有／不應有、Chart-first＋SPEC、資料健康度三層與禁曝險清單、Preview 控制去向、OneBrain Outlook、projection 邊界與保留清單、取代對照表 §10）。
  - **Supersede Cleanup**：Freeze、Wireframes、Presentation Contract、Capability Map、Architecture Gate、Migration／Cutover、Audit Checklist、Reuse Matrix、Real Feed Mapping、Visual Fidelity Gate、ME Page Draft、Digest Contract、OneBrain Architecture 加 `⛔ SUPERSEDED / HISTORICAL — NOT ACTIVE（DEC-128…）`（部分）橫幅或 📌 補註；Supersede Map 續編 S21～S35；BACKLOG 舊 🩺 資料中心列加 📌。**舊文一字未刪。**
  - **測試**：新增 `tests/test_ui2_active_contract_docs.py`（docs-consistency：Active Contract／DEC-128／橫幅／舊 DEC 原句未被改／待更新測試登記常數；**mutation 11 項實測轉紅後還原**〔M1 Wireframes 橫幅字樣拿掉、M2 Freeze 橫幅不指向 Active Contract、M3 DEC-128 fence 關鍵句被改、M4 PROVISIONAL 標示拿掉、M5 舊 DEC-091 Level 3 原句被改、M6 DEC-117 條頭 📌 拿掉、M7 Active Contract 頂端宣告拿掉、M8 PROJECT_RULES §24.2 刪除線拿掉、M9 登記的待改測試被改名、M10 登記測試被 xfail、M11 Supersede Map S25 列拿掉〕）。
  - **後續**：BACKLOG §5.1.26（UI correction P1～P6、T-new-1～6、測試改動清單、資料健康度欄位表、PROVISIONAL 待確認、未驗）；HANDOFF 新 Safe Handoff；Audit Checklist §20（未自勾）。
- **現況（誠實揭露）**：📌 **2026-11-03 P1 已修其中三項（工程字樣、題號鷹架、Preview 控制 expander；見 §61）；舊 L2／L3 expander 仍在（P3）**。〔原文：**現行 Preview 仍有舊 L2／L3 expander、工程字樣、題號鷹架、Preview 控制 expander**〕——那是 implementation deviation，由 UI correction 批修；既有測試仍斷言舊 presentation（清單在測試檔 `PENDING_UI_CORRECTION_TESTS`），**不得用 xfail／skip 隱藏**。
- ~~**PROVISIONAL（AI 總管暫定、客戶可推翻）**：(a) 資料健康度 Level 1 符號 ✅◷◇⛔⬜ 為面內別名、不新增第 6 態、不改全站字樣；(b) 稽核面保留在 👤 等灰色地帶；(c) Preview 控制 `?ui2_dev=1`。~~ 📌 **已由客戶 2026-11-03 (15)／DEC-130 升為正式 Active**（見 §60）；(a) 為有條件同意（Data State 五態與 Capability 兩軸分離）。
- **限制**：取代範圍「只有 S21～S35」與 Active Contract 皆單組撰寫、**未經第二組獨立稽核**（`NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT`）；兩份 Gap Audit 皆單組、非窮舉；未驗 FAKE 非 loaded 場景、Safari／iOS／Cloud。
- **未碰（硬限制）**：Decision Digest schema、Risk Cap、System Action semantics、新資料 contract／source／公式／threshold、OneBrain／Digest runtime、real-data 擴大、production default、Old UI／Legacy New UI。`git diff --name-only origin/main` 只含 `docs/`、`PROJECT_RULES.md`、`tests/test_ui2_active_contract_docs.py`。
- **§27 檢查**：新 Decision＝DEC-128；新 Rule＝PROJECT_RULES 第 30 節；Audit finding／Limitation／Backlog／Migration debt／Acceptance item 已寫入 BACKLOG §5.1.26、Active Contract §9～§11、Audit Checklist §20、本節、HANDOFF。
- **📌 DEC-129 追加（客戶 (14)，同批；優先於 (13) 衝突處）**：①桌機左側 Navigation Rail 加 compact Account Area（Login／Auth Status；`⬜ 尚未登入`／`✅ 已登入`；不算第五頁；手機仍四格；狀態須來自正式 auth contract——目前**沒有**，`ui2_account` 只是開發面 FAKE）；②Active interpretation 11 點置於 Active Contract 開頭；③tests／guards 清理：5 個舊斷言改寫（不強制舊 presentation）、新增 `tests/test_ui2_contract_teeth_pending.py`（7 個 strict xfail teeth＋4 個現綠 teeth）；mutation：strict 翻紅 T_new_5／6／7 實測；docs 一致性測試另有 11＋項 mutation。「OneBrain 只能讀 UI slice」字面實查 0 命中（Freeze 現行寫法本就是「只讀完整 Digest」）。**未碰** auth 架構本體／Digest schema／Risk Cap／System Action／新資料 contract／source／公式／threshold。
- **📌 獨立稽核（`ca6209c8`，無 P0／P1）後增補（P2／P3 已修；仍 docs＋tests、src 零變更）**：Architecture Gate G3「context＝將來 Digest」更正（S38）；Visual Fidelity Gate A8／V11（S39）；Presentation Contract §12.2／§12.3／§9 判準 (a)（S40）；DEC-123 A-3／Gate §6.1／`NUI2-COMPONENT-GAP`「expander 層級」（S41）；DEC-092／108／101 「收合到查看依據」通則（S42，條頭 📌）；Wireframes W-1 桌機 4 項／W-6 下沉 L2、Freeze §5.1／§5.3「留 L2」（S43）；Legacy 時代再 5 份加橫幅（S44）；PROJECT_RULES §24.1 blueprint HTML 補註；HANDOFF REAL-FEED A 段標「歷史快照」；Active Contract 的 Level 預設展開／收合與「Level 3 只准遮罩後診斷代碼」標 PROVISIONAL；S32 與 PROVISIONAL (b)①〔📌 現已 Active，DEC-130〕的張力用語消除（📊🎯💼 整頁 0 個完整 evidence expander，👤 稽核面為明列例外）；`NUI2-COMMENT-DOCSTRING-SYNC` 登記 src 過時註解（待 UI 批改）；batch3 測試改名。**新牙**：strict xfail 逐 decorator AST 驗證（strict=True＋reason 含 DEC-128）、DEC-128／129 fence 整段 sha256 釘住、章節橫幅逐節配對；mutation 6 項＋既有 16 項實測轉紅。DEC-128 §七 為增補取代範圍（S38～S44）。


<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=991-1078 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L991–L1078（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L696–L783）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L991–L999 → [分冊 L696–L704](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 60. DEC-130：客戶覆核 PROVISIONAL (a)(b)(c) 升為正式 Active（客戶 2026-11-03 (15)；2026-11-03；append-only；實作組單組、待總管複驗）
  - 原 L1000–L1017 → [分冊 L705–L722](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 61. New UI2 UI Correction P1（Preview 控制 → `?ui2_dev=1`／去工程字樣與題號／標題與過時註解同步；客戶 2026-11-03 (16)；2026-11-03；append-only；實作組單組、待總管複驗）
  - 原 L1018–L1028 → [分冊 L723–L733](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 62. New UI2 UI Correction P3（Human UI 不渲染 L2／L3 evidence expander；T_new_1b 規格錯誤修正；客戶 2026-11-03 (17)／DEC-131；2026-11-03；append-only；實作組單組、待獨立 QA）
  - 原 L1029–L1035 → [分冊 L734–L740](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 63. DEC-132：客戶覆核 (18)——#1009 兩灰區裁定落盤＋P2「文字線框先行」交付（客戶 2026-11-04；2026-11-04；docs-only；append-only；docs 組單組、待總管複驗）
  - 原 L1036–L1044 → [分冊 L741–L749](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 64. New UI2 UI Correction P2（OneBrain 位置＋台股 Primary 空槽＋SPEC；客戶 2026-11-04 (19)／DEC-133；2026-11-04；append-only；施工組單組、待獨立 QA）
  - 原 L1045–L1052 → [分冊 L750–L757](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 65. New UI2 P6 資料健康度／手機抽屜 文字線框（2026-11-04；docs-only；append-only；單組撰寫＋一組獨立 QA）
  - 原 L1053–L1060 → [分冊 L758–L765](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 66. New UI2 手機抽屜施工前驗證（2026-11-04；docs-only；append-only；單組撰寫＋一組獨立複驗）
  - 原 L1061–L1069 → [分冊 L766–L774](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 67. New UI2 手機抽屜統一施工規格／JS 安全設計／測試與驗收規格（2026-11-04；docs-only；append-only；單組撰寫＋待獨立 QA）
  - 原 L1070–L1078 → [分冊 L775–L783](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 68. New UI2 手機抽屜施工（2026-11-04；DEC-137；實作組單組；獨立 QA 待做）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=1110-1116 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L1110–L1116 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L91–L97）。本處原為下列 1 節（標題逐字）：
  - 原 L1110–L1116 → [分冊 L91–L97](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-69)：## 69. New UI2 視覺完善 Batch 1（2026-11-05；presentation-only；實作組單組；獨立 QA 待做）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=1084-1088 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L1084–L1088（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L789–L793）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L1084–L1088 → [分冊 L789–L793](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 補註（2026-11-05｜#1020 視覺完善 Batch 1）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=1122-1124 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-11-12，DEC-173 Q2；只搬不改）**：原 L1122–L1124 已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L103–L105）。本處原為下列 1 節（標題逐字）：
  - 原 L1122–L1124 → [分冊 L103–L105](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md#ps-hist-69-note2)：## 補註（2026-11-05｜💼 W-11 批 1 版面空槽）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 70. New UI2 有效專案知識與第一版資料資格（2026-11-07 checkpoint；GitHub 最新為準）

> 本節是**目前有效的專案知識索引**，不是逐字聊天、第二套 Decision，也不是授權直接施工；與未合併 Draft 不一致時先核對最新 GitHub。原始依據：使用者五頁與 OneBrain 方向（DEC-142，已為 main 正式 DEC；#1030 為原提案 PR，仍 open）；GitHub 記憶及資料資格（DEC-143，已為 main 正式 DEC；#1034 為原提案 PR，仍 open）；已入 main 的 #1031 研究提案、#1033 資料缺口及 supersession 稽核。DEC-141～145 的正式收斂 PR #1045 已合併（`848fd977`）；後續 DEC-146（#1050，`67a7cea5`）核准五頁頂部兩列導覽方向（工程未施工，見 `docs/vnext/NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md`）；#1051（`9ca5441e`）`docs/handoff/stock_github_checkpoint_2026-11-07.md` 為歷史量測時點快照，非第二套 SSOT。cron 資料發布路徑 #1035／#1036／#1037／#1042 已合併，真實發布端到端 NOT VERIFIED，與 #1038 PIT 阻塞（禁合併）獨立。DEC-147 分工更新已由 #1052（`d709d87b`）合併生效；#1030／#1027 的獨有文件已由 #1053（`71ac2889`）保存，#1030、#1027 可依 DEC-147 條件關閉；#1034 的 PROJECT_RULES §0.4／§32／§33 抽取與重編號**尚未做**；#1048 已被 DEC-146＋Gate 文件承接，可關閉。

### 70.1 對下一版仍有效的產品方向
- **五頁目標**：📊市場／🎯標的／💼持股／👤我的／🗂資料。手機與桌機**頂部五頁導覽**（手機可橫滑）、頂部 Active Sheet 選擇與右上帳號、Dark-only、Mobile-first；完整資料來源健康度集中🗂資料。四頁、桌機左 rail、手機 Drawer、健康度牆留👤我的屬**舊版面歷史**；現行已寫的 JS_V4／安全守衛不得無等價 Gate 擅刪。〔已更新（2026-11-07 晚，#1055 `5bd4a7ea`）：五頁頂部導覽已在 main，JS_V4 已以零 JS 守衛＋原生鍵盤測試等價取代而退役，見 §70.4。〕文件適用性註記 PR #1046 已合併（`08bf2b68`）。
- **OneBrain**：同一核准 canonical/Evidence 基礎→確定性 Domain／Risk Cap／Single Action Authority→Human ViewModel 精簡呈現與完整 Decision Digest 分離→按需協調六研究領域（市場、籌碼、財報、產業、持股、資料稽核）及全域正反證複核；白話短／中／長不固定月份。AI **不自行取數、不回寫、不繞過正式動作權威**；VM 存在不代表 Digest 已涵蓋，現階段仍不能宣稱 production OneBrain 完成。
- **研究候選（非正式行情／訊號）**：2026/10 教材中的大盤 EPS×PE 情境、疑似產業缺貨／大型訂單、AI/CSP CAPEX／OCF／FCF、外資融資與國際利率；需先審核來源、發布時點、EPS/PE 口徑、真實觀察與推論、反證及資格，才可設計研究 Sheet（另走 Schema/權限 Gate）。教材歷史指數區間不可當目前市場數值。
- **Old UI 能力重用 Gate**：財報體檢／跨期變化、月營收、法人與集保、總經與國際、ETF/持股曝險、疑似缺貨及資料診斷，逐項檢查「來源核准／可達性／資料日與發布日／Missing／公式與期間／新 UI2 feed 接線／Digest 覆蓋」。有舊程式≠可用、有 VM≠已接 AI、有來源缺口≠官方無資料。細節見 main `docs/vnext/NEWUI2_SUPERSESSION_AND_DATA_GAP_AUDIT_2026-11-06.md`。

### 70.2 稽核發現與完成限制
- `shortage_screener` 四種財務足跡僅是**疑似缺貨**，非官方確認大單；收入缺值曾見分項 0 及其他項仍 rankable。 `fin_trend_score` 月／季缺腿有 0→中性風險，`fin_health_diff` 與現金流單季／累計口徑仍須獨立負測試。這些是**待複驗稽核線索**，不是本批核准修改投資公式。
  📌 **2026-11-08 更新（DEC-149）**：客戶已核准方向——`fin_trend_score` 維持 65%／35% 原始權重不重配、必要資料不足不產正式綜合評級；缺貨排名採至少兩項有效獨立證據資格、四項全缺排除正式排名並保留「無法評估」診斷、證據不完整的強缺貨訊號先研究降級或封頂（具體封頂分數、有效／獨立定義細節、新權重等尚未裁定）；施工分批見 BACKLOG／HANDOFF，~~目前僅 docs、未施工~~（2026-11-08 已更新：三批已 squash 合併：#1067（D3 B2，main `fb37488`）、#1068（財報缺值資格，main `db82a20`）、#1069（缺貨 Phase 3B，main `234c5f4`），皆最新 head 原生 CI 全綠、各有非作者 QA，發布端到端仍 NOT VERIFIED；~~餘項待客戶裁示~~（部分已由 DEC-150 取代：財報缺腿、空快照、C4 缺月、無法評估檔數揭露、缺貨證據資格與研究分流的方向已核准；缺貨有效／獨立定義、固定封頂、揭露分母分類、歷史案例等其餘仍待驗證；有意識的更新，不是漏刪；決策者 客戶），見 BACKLOG `NUI2-FIN-CHANGE-QUALIFICATION`／`NUI2-SHORTAGE-VERIFIED-EVIDENCE`；有意識的更新，不是漏刪；決策者 AI 總管（事實更新））。 📌 **2026-11-08 追加（DEC-150，客戶第三直接裁示，~~僅 docs、尚未施工~~〔2026-11-08 已更新：Batch A 已合併 #1072，見下句；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）〕）**：財報缺任一必要腿不產正式綜合評級（65/35 不變）、接受空快照資格修正造成的排序變化、缺貨證據資格方向＝資料品質＋不同經濟機制＋日期／來源雙重驗證（具體准入條件先驗證）、強缺貨缺證據留研究清單不立即訂固定封頂、C4 缺月不得認連續加速、在既有相關畫面揭露無法評估檔數；有效／獨立定義、固定封頂、C4 月份日期契約、揭露分母與分類仍待驗證或裁示，施工分批 Batch A→B1→B2／B3→C，見 DECISIONS／BACKLOG／HANDOFF。 📌 **2026-11-08 追加（DEC-150 本批結果）**：Batch A 已合併 #1072（main `438dd7b`，缺任一必要腿不產正式綜合評級，65/35 與公式未動；`diff_failed` 保守判定與月腿有效門檻待客戶確認）；Batch B1（C4 缺月）調查結論＝停手進 Decision Gate、B2／B3 研究（單組讀碼＋合成枚舉，未經第二組複驗，歷史報酬 NOT VERIFIED）與 Batch C（分母與線框未定）均未施工，~~下一步等客戶裁示~~（已由 DEC-151 更新：客戶 2026-11-08 已核准 C4 方向，下一個唯一安全工作＝C4 Batch A 月份契約；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-151），詳見 BACKLOG『NUI2-DATA-D1D3C』段『DEC-150 本批結果』與 HANDOFF 最新接手點；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）。 📌 **2026-11-08 追加（DEC-151，客戶第四直接裁示，僅 docs）**：C4 採最近三個完整且已達可信公告時點的日曆月、可信月份鍵、保留缺值位置；不連續不得判逐月加速，可依既有部分達標規則評分但不得虛構證據；公告時點證據仍待驗證（無法驗證標『日期資格 NOT VERIFIED』）；施工分批 Batch A 月份契約→B C4 評分修復→C 整合驗收，見 DECISIONS DEC-151／BACKLOG／HANDOFF；有意識的更新，不是漏刪；決策者 客戶。
- 第一版到 UI2 的真實 API 成功率、資料流、source/as_of、授權與完整 Digest coverage **未實測完成**；勿把 `NOT_VERIFIED` 或 `N0~N4` 稽核分組升格為正式 Data State 第六態。
- 已落 main 的 #1041 帳本 Fail-Closed、#1042 Parquet 原子寫入與 #1043 孤兒暫存檔 ignore，是資料保存安全修復；**#1038 仍因 PIT（2026-11-05 資料列引用較晚的 as_of）不得合併**。pandas 舊版 object 浮點精確比對已由 #1049 合併（Issue #1044 closed）。讀到 BACKLOG/HANDOFF 舊段「非原子／孤兒 tmp 未 ignore」時，以 GitHub 真實合併證據為準。

### 70.3 使用方法
- 下一個 session **先重新 GitHub Verification Gate**（main、Open/Draft PR head/diff、CI/QA、branches），再參照 DECISIONS、BACKLOG、HANDOFF；舊文件原文保留歷史，不把歷史 next action 當今日工作。
- 新五頁 Layout、Auth/Sheet、JS 安全遷移、正式 Evidence Schema／OneBrain runtime、來源/金融公式/Risk Cap 均須各自 Gate；**本節不代表已核准施工**。

### 70.4 New UI2 現況更新｜五頁＋頂部兩列導覽已在 main（2026-11-07 晚；#1055 squash `5bd4a7ea`，head `da2dfb34`）

> 本小節只更新「現況」，不改 §70.1～70.3 歷史敘述；**FACT／INFERENCE／RECOMMENDATION** 分開寫。與 GitHub 最新不一致時以 GitHub 為準。

**FACT（來自 #1055 合併事實與獨立 QA／原生 CI 回報）**
- 五頁 Preview：📊市場／🎯標的／💼持股／👤我的／🗂資料，頂部兩列導覽；UI2 自有五頁登錄於 `shared/ui2_contract/pages.py`，`shared/ia_nav4` 未動。
- 第一列＝Active Sheet｜FAKE/Real 標示｜帳號；帳號固定為「⬜ 尚未提供」占位，**不是登入**，不代表 OAuth／Active Sheet 已接線。🗂資料頁僅 Capability「尚未提供」空殼。
- Drawer／rail／☰／`_WRAP_TAGS`／JS_V4（`src/ui2/shell/drawer_js.py`）已退役；改由 `src/ui2` 零 JS 守衛＋真 Chromium 原生 radiogroup 鍵盤測試守住。
- 量測（Chromium 153，390×844 最小首屏餘裕）：FAKE unavailable **169.4px**（舊 162.5px）、Real **175.8px**；Streamlit 1.56.0／1.59.2 同值。4 份 viewport JSON `source_hash` 6ab8f9cf… 已重生。
- 獨立 QA（非作者）＋原生 CI 五項（Fast、Slow、ui2-browser 1.56.0／1.59.2、ui2-browser-gate）於 head `da2dfb34` 全綠。
- 客戶可見差異：手機第一列為兩行（40px），線框為一行；手機 Real 補充說明（「僅台股與市場位階為真資料」）仍隱藏（沿用既有行為）。

**INFERENCE**
- 「FAKE/Real 標示併入第一列」是 **ChatGPT 對 DEC-146 的最小版面修正建議（方案 A），非使用者逐字裁示**；QA 判定在 DEC-146 授權內、未觸發 Gate STOP 條件。此為 QA 解讀，使用者可另行推翻。

**NOT VERIFIED**
- iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset。上列量測僅 Chromium headless，不得外推。

**RECOMMENDATION／後續**：QA SHOULD-FIX 與文件待辦見 BACKLOG `NUI2-TOPNAV-*`、`NUI2-DOCS-SUPERSEDE-DRAWER-SERIES`。下一個唯一安全動作見 HANDOFF 最末 Safe Handoff（#1034 治理段落抽取）。


### 70.5 C4 月營收月份契約現況（2026-11-08；DEC-151／DEC-152；以 GitHub 為準）

- **FACT**：C4 月份資料契約（#1075，`228e976`）與評分修復（#1076，`556b335`）已在 main，各有非作者 QA 與最新 head 原生 CI 全綠。缺月／不連續不再被壓縮成「連續加速」。
- **現況限制**：全市場批次路徑尚未傳遞可信月份鍵，故**全市場 STRONG 暫時為 0**——這是 fail-closed 過渡狀態（客戶 DEC-152 裁示 3），**不是長期正確排名結果**。合成 3000 檔（seed 20261108，不代表真實比例）顯示 STRONG 963→0、前 50 名換 10 檔（單股路徑換 1 檔）。半邊批次失敗標整池 FAIL_CLOSED 為既有行為，客戶裁示維持。
- **NOT VERIFIED**：FinMind `TaiwanStockMonthRevenue` 之 `revenue_year`／`revenue_month` 欄位語意與「`date` 可能不同於營收所屬月」僅為客戶轉述（ChatGPT 查閱官方文件），本 repo 沙箱無法連 FinMind、未獨立核實；公告時點資格未驗證；真實資料恢復情形未驗證。
- **RECOMMENDATION／後續**：C4-D（以既有欄位傳遞可信月份鍵、回溯相容）→ C4-D-real（需合法 token 環境，blocked）；Batch C 整合驗證進行中。詳見 BACKLOG `NUI2-C4`、HANDOFF 最新接手點、DECISIONS DEC-152。未授權新權重／門檻／封頂／新排名例外。

- **2026-11-08 補（Batch C／C4-D）**：Batch C 唯讀驗證（單組、無第二組、沙箱無 FinMind）未發現缺月被當連續加速的路徑；但下游 `fundamental_screener_service` 把缺貨缺值當 0 分入綜合排序／徽章~~（Decision Gate 候選，需客戶裁示，未修）~~（2026-11-08 已於 DEC-153 裁示（方向 B），見 NUI2-DEC153；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-153）（具體資格規則仍待 Gate）。C4-D（批次長表帶 revenue_year／month、`BATCH_SOURCE_MONTH_KEY_VERIFIED=False`）已實作於 `c4d-local`（`a958849`），~~**尚未 QA／合併**~~（2026-11-08 已更新：C4-D 非作者 QA 通過（無必修），待 PR／CI／merge；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-152）~~**非作者 QA 通過（無必修），待 PR／CI／merge，尚未合併**~~（2026-11-08 已更新：C4-D 已由 #1077 squash 合併（main `c5846b7`）；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；#1077）；另有 Decision Gate 候選：單股『date≠ym、ym 齊全』由 FAIL_CLOSED 變最高 STEADY／PARTIAL（連續性建立在未驗證 ym 上），須客戶裁示，AI 不自改；全市場 STRONG 仍恆 0，不得宣稱恢復。細節見 BACKLOG `NUI2-C4`。

- **2026-11-08 補（DEC-153 執行結果；AI 總管事實更新，非客戶裁示）**：GitHub 為準 ~~main `35c08d2`，#1075～#1078 已 merge，~~ ~~現行 main `b01db69`，#1075～#1079 已 merge，~~（已更新：main `476529d`，#1075～#1084 部分已合併，見本檔下一則；有意識的更新，不是漏刪）#1038 Draft NO MERGE，#1034 Draft 待核銷。**Batch A**：FinMind 真實取樣 **BLOCKED**（無 token、無真實／錄製樣本；欄位語意 NOT VERIFIED；全市場 STRONG 仍恆 0，不得宣稱恢復）。**Batch B**：C4 未驗證月份鍵上限~~實作完成＋非作者 QA 通過（commit `93904d0`＋`964f717`），**待 PR／CI／merge，尚未合併**~~（2026-11-08 已更新：Batch B（C4-E）已由 #1079 squash 合併，main `b01db69`，head `d02811d` 最新 head 原生 CI 全綠、非作者 QA 通過；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；#1079）**已合併 #1079**；~~待客戶確認詮釋點（5 分 vs 0 分）。~~（2026-11-08 已更新：已由 DEC-154 裁示（C4 保留 5 分，含全高值，missing 不保底）；有意識的更新，不是漏刪；決策者 AI 總管（事實更新）；DEC-154）**Batch C**：缺貨缺值唯讀研究（單組、合成資料），推薦 A 先行、資格規則進 Decision Gate、不建議數值門檻。詳見 BACKLOG `NUI2-DEC153`、HANDOFF 最新接手點、DECISIONS DEC-153 ③。

- **2026-11-08 補（DEC-154 執行結果；AI 總管事實更新，非客戶裁示）**：GitHub 為準 main `476529d`；#1082（`412d15b`）、#1083（G1，`b6a20b6`）、#1084（FinMind 唯讀探針，`476529d`）已合併，皆原生 CI 全綠、有非作者 QA；#1038 NO MERGE、#1034 待核銷。**G1**：缺貨 n_ok＜4 不再寫確定「缺貨弱」而顯示「部分證據 n/4」，排名／百分位／composite／權重逐位元不變。**探針合併≠執行，尚未執行**（`run_workflow` 403），FinMind 欄位語意與方案可取性仍 NOT VERIFIED，不得翻 `BATCH_SOURCE_MONTH_KEY_VERIFIED`，全市場 STRONG 仍恆 0、不得宣稱恢復。候選視窗研究與 `SHORTAGE_VERSION` 設計（皆未施工）見 DECISIONS DEC-154 ③。


### 70.6 Issue #1140／#1144 後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-164／DEC-165 轉錄，非客戶逐字、非 QA PASS）

> 依 `PROJECT_RULES.md` §0.3／§15／§32：只收「目前仍有效且會影響下一個 AI 判斷」的知識；待辦在 BACKLOG、current／next safe point 在 HANDOFF、正式裁示在 DECISIONS。本檔檔首「量測」行屬 2026-10-29 歷史值（cron 會推進 main）；本節以 GitHub 實況為準，**不在此寫最新 main SHA**。

**FACT（main，各 PR 已合併）**

- 新增兩支**唯讀 L3** service：`src/services/margin_fact_service.py`（融資）、`src/services/sector_flow_fact_service.py`（板塊資金；#1142，`1e5542a87cdc0006a6535b34457f8b59a85f6baa`）。實查：**目前除自身與測試外無 production caller、未接任何 UI**（本節撰寫時以 grep `margin_fact_service|sector_flow_fact_service` 對 `*.py` 檢視；窮舉性單組，NOT VERIFIED 第二組）。外資 L3 **不存在**（另案）。
- 新增 L1 純讀函式 `src/data/sector_flow/reader.py::read_sector_daily_net_latest`（讀 `daily_net.parquet`）與 `read_sector_flow_cron_coverage`；新常數檔 `shared/sector_flow_fact_thresholds.py`（舊常數檔被 `test_batch_z42` sha256 釘住，故另立新檔）。
- 安全修復（#1141，`907322aa0af9570fdcca9a496ffdc83e275bfdd3`）：價格≤0 於卡片與日 K 一致拒用；未來 `as_of` 不再顯示負過期天數（卡片層與日 K 處理**不對稱**，已登記 `I1140-FUTURE-ASOF-ASYM`）。
- 板塊口徑（G-10，DEC-164）：「三大法人合計（外資＋投信＋自營商），依個股張數×收盤價彙總至板塊」，**與「大盤外資淨買賣超（僅外資）」不同、不可直接比較**。#1142 實測 coverage：板塊 41、觀測 38、未觀測 3（**非全市場完整覆蓋**；最低 coverage 門檻**未裁示**）。
- Digest regime／light 缺口（研究文件 `docs/vnext/DIGEST_REGIME_LIGHT_COMPAT_GATE_2026-11-11.md`）：`decision_digest_builder.py::_market_section` 對 `market.regime`／`market.light` 無白名單，非空垃圾值可被當合法 `Fact`；`get_macro_state` 會把非 canonical regime 洗成 `neutral` 且 `is_loaded=True`；`market.health` 僅檢查有限數、無 0–100 範圍。

**授權狀態（Approved ≠ 已完成）**

| 項目 | 狀態 | 出處 |
|---|---|---|
| Digest builder A2（白名單驗證＋反例測試，不改凍結 Schema） | **已授權（客戶同意方案 A）、尚未實作** | DEC-165；Issue #1144 |
| UI2 runtime 接線**前置 Gate**（唯讀研究：coverage／PIT／授權／缺口） | **已授權、尚未施工**（docs-only） | DEC-165 |
| Digest A3 配對一致性、`market.health` 範圍驗證 | **未授權，獨立 Gate** | DEC-165 三 |
| UI2 市場頁「市場資金與籌碼」runtime 接線／上線 | **仍未授權**，需新 Gate（含 G-F2～G-F6、coverage 門檻） | DEC-164 G-9；DEC-165 |

**限制與 NOT VERIFIED**：TWSE／TPEX／FinMind 再散布授權原文、parquet 缺 `release_date` 的 PIT、Streamlit Cloud、iOS／Android 真機、Playwright／viewport、ETF Managers 2026-11-16 20:00 UTC 首次排程、#1126 PIT 皆**未驗**。#1119 維持 HOLD；#1124～#1126 未處置。

**出處**：`docs/DECISIONS.md` DEC-164、DEC-165；`docs/BACKLOG.md`『Issue #1140』『Issue #1144』；`docs/HANDOFF.md` Issue #1144 接手點。與出處不一致時**以出處為準**。


### 70.7 A2 已上線後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-166，非客戶逐字）

- **FACT**：Digest builder A2 已在 main（PR #1146，`d4f7b3f6a64d177b7ee0953dc22563adf59120e4`）：`_market_section` 對 `market.regime`／`market.light` 以由 `REGIME_LIGHT` 推導的白名單驗證，名單外非空值判 `INVALID`；凍結 Schema 未動。更正 §70.6 表中「A2 已授權、尚未實作」→ 已完成。
- **FACT**：UI2 runtime 接線前置 Gate 研究文件已產出（`docs/vnext/UI2_RUNTIME_PREGATE_RESEARCH_2026-11-11.md`），內含 DG-COV／DG-PIT／DG-LIC／DG-SCOPE／WIRING-GATE；AI 推薦方案 B 為 RECOMMENDATION，非裁示。
- **仍未授權**：UI2 runtime 接線、A3、`market.health` 範圍、外資 L3；最低 coverage 與 G-F2～G-F6 待客戶裁示。
- **NOT VERIFIED**：上游授權、PIT `release_date`、Cloud、真機、Playwright、真實 macro_state。
- **出處**：DEC-166；BACKLOG『Issue #1144 結果』；HANDOFF 最新接手點。不一致時以出處為準。


### 70.8 「同意 B」後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-167，非客戶逐字）

- **FACT**：客戶裁示「同意 B」＝UI2「市場資金與籌碼」先做唯讀證據補強、不進正式 runtime 接線；補充文件 `docs/vnext/UI2_RUNTIME_PREGATE_EVIDENCE_SUPPLEMENT_2026-11-11.md` 已產出（PR 號：#1148）。
- **FACT（抽查實跑）**：板塊 41／38／3 為窗口標籤聯集，未觀測 3 者為單檔偶發標籤；現有資料算不出個股覆蓋率；`n_dropped_missing_price` 僅最近一次 cron；三資料集無 `release_date`；融資 `fetched_at` 99.5% 為 bootstrap 批值。
- **仍未授權**：UI2 runtime 接線（停在 WIRING-GATE）、A3、health 範圍、外資 L3、方案 A／C 施工、任何 coverage 門檻值。
- **待裁示**：DG-COV、DG-PIT、DG-LIC、DG-SCOPE、WIRING-GATE。
- **NOT VERIFIED**：TWSE／TPEX 授權（全部）、FinMind 官網條款、OGDL 原文、PIT 發布日、休市表、Cloud／真機／Playwright。
- **出處**：DEC-167；BACKLOG『Issue #1144 後續』；補充文件。不一致時以出處為準。


### 70.9 B8「NAS 中繼站備援」後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-168，非客戶逐字）

- **FACT**：客戶新增 B8——官方網站直連不通時，參考舊 UI 的 NAS 中繼方式查證；不授權改網路架構／Secrets／NAS Server／端點／認證／排程，不得自建第二套 Proxy。
- **FACT（本批實測）**：Direct 失敗（沙箱 agent proxy 對官方網域 CONNECT 403）；本環境 NAS 連線資訊與 Squid 設定皆未配置，故 NAS 路徑未測試；官方 GitHub raw 成功（僅 FinMind README）。補充文件 §9 記錄契約與安全限制（`/proxy` 無主機白名單、僅 SSRF 私網封鎖、`X-API-Key` 認證、範例 scheme 為 HTTP）。
- **授權結論無變動**：TWSE／TPEX／OGDL 原文與 FinMind 官網條款仍 NOT VERIFIED；DG-LIC 維持 NOT VERIFIED。NAS 可達≠已授權≠PIT 合格。
- **仍未授權**：UI2 runtime 接線（停在 WIRING-GATE）、網路架構變更、第二套 Proxy。
- **出處**：DEC-168；補充文件 §9；BACKLOG『Issue #1144 後續｜B8』。PR 號：#1149。不一致時以出處為準。


### 70.10 Coverage 母體收斂與官方條款證據後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-169，非客戶逐字）

- **FACT**：客戶授權 docs-only 的 Coverage 母體收斂與 TWSE／TPEX／FinMind 官方條款證據補查；補充文件新增 §10～§12（PR 號：#1149）。其餘 Gate 保持 HOLD，**未關閉任何 Gate**。
- **FACT（抽查實跑）**：現行母體＝窗口標籤聯集 41；3 偶發標籤窗口內 7 股日（全 37 日 15 股日）；僅板塊標籤覆蓋可算，個股／金額／市值覆蓋 NOT VERIFIED；歷史列用回補當下的產業對映（非各日 PIT）。
- **RECOMMENDATION（非裁示）**：暫不改母體；日後揭露至少 COV-A 強制揭露；候選 COV-C「標註不剔除」；不選 COV-B。**未設任何 coverage 百分比。**
- **授權證據**：FinMind PARTIALLY VERIFIED（官方 GitHub Pages 原文，版本日期 2026-10-31；≠TWSE／TPEX 條款；Apache-2.0 只管 SDK）；TWSE／TPEX／data.gov.tw NOT VERIFIED；OGDL 僅 SPDX 轉錄本。repo 公開、`data_cache` 追蹤 29 檔（含 `industry_raw.json`）僅陳述事實，須客戶／法律專業判斷。
- **仍未授權**：UI2 runtime 接線（停在 WIRING-GATE）、新母體、門檻值、任何程式／資料／`data_cache` 變更、刪檔。
- **NOT VERIFIED**：TWSE／TPEX 授權原文、PIT 發布日、3 偶發標籤個股成因、UI 來源標示是否顯示、Cloud／真機／Playwright；證據單組、未經第二組獨立複驗。
- **出處**：DEC-169；補充文件 §10～§12；BACKLOG『Issue #1144 後續｜Coverage 母體收斂』。PR 號：#1149。不一致時以出處為準。


### 70.11 CI 環境最小修復後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-170，非客戶逐字）

- **FACT**：客戶裁示「同意優先採 A，失敗再評估 B」並授權獨立最小 CI workflow 安裝環境修復。#1149 的 `ui2-browser` 因 runner apt／DNS 無法裝 Chromium 依賴而失敗；方案 A 經 CI 實證失效（三個 Ubuntu 來源 host 皆 DNS 失敗）；方案 B＝`ui2-browser` job 改在固定 tag＋digest 的 `mcr.microsoft.com/playwright:v1.64.1-noble` 容器內執行，已由 PR #1150 合併（main `96cb7614`）。#1149 內容未改，Update branch 後原生 CI 五項全綠並合併（main `d8d74ccd`）。
- **FACT（守衛未降）**：matrix 兩版本、`UI2_BROWSER_LANE=required`、junit tests≥40／skipped=0、evidence artifact、`ui2-browser-gate` 全保留；無 `continue-on-error`／`|| true`／skip／降門檻／新 Secret；未改 tests／production；獨立 QA PASS。
- **維護**：升級 Playwright 時 image tag、digest、`playwright==` pin 一併更新；不得用 `latest`。
- **仍未授權／HOLD**：UI2 runtime 接線（停在 WIRING-GATE）、Coverage 母體新算法與最低門檻、PIT 正式語意、資料再散布最終授權、Digest A3／`market.health`／外資 L3。CI 修復不構成上述任何核准。
- **NOT VERIFIED**：僅證明當日 runner 可執行；runner Ubuntu 來源 DNS 故障根因未查明；Streamlit Cloud／真機未驗；`ui2-browser-gate` 是否為 branch protection required check（設定面，本工作階段無權限）。
- **出處**：DEC-170；BACKLOG『Issue #1144 後續｜CI 環境最小修復完成』。docs PR 號：#1151。不一致時以出處為準。


### 70.12 公開 Repository 資料曝露、來源授權與儲存架構唯讀稽核後的有效專案知識（2026-11-11；只追加；不改既有節；依據 DEC-171，非客戶逐字）

- **FACT**：客戶裁示「同意方案 B」並授權 docs-only 唯讀稽核（本 docs PR 號：#1152）。repo 公開；`data_cache` 追蹤 29 檔（約 2.30 MB），個股級 15 檔；Git 歷史 `data_cache` 1,036 個相異 blob（約 80.0 MB）散在各分支與 1,133 個 PR head，停止追蹤不減歷史；網站讀 repo checkout 內 `data_cache`。
- **授權證據**：條款原文僅 FinMind（官方 GitHub Pages，2026-10-31 版）PARTIALLY VERIFIED，其餘來源 NOT VERIFIED，repo 內無授權證據；A（原文）／B（適用）／C（已取得授權）分開；**未下法律定論**。
- **更正**：`industry_raw.json` 的 FinMind 列僅 `date`／`industry_category`／`type` 三欄、官方列僅四欄，非「全部原始列」。
- **安全**：無可確認 Secret／個人資料事件（regex 範圍；非專業掃描器；PR-only 物件未掃）。
- **RECOMMENDATION（非裁示）**：先取得授權書面答案；若降低曝露面，優先評估可逆的方案 C 第一階段；歷史改寫與改 repo 可見性不可逆，須客戶拍板。
- **仍未授權／HOLD**：遷移、刪檔、改歷史、改可見性、改 workflow／Secrets／儲存、UI2 runtime 接線（停在 WIRING-GATE）、Coverage 母體變更與門檻、PIT、`DG-LIC` 最終判斷、Digest A3／`market.health`／外資 L3／OneBrain runtime。
- **NOT VERIFIED**：其餘來源條款、FinMind 方案等級與是否商業、Streamlit Cloud 設定、UI 來源標示、歷史 Secret 掃描窮盡性、第二組獨立複驗。
- **出處**：DEC-171；研究文件 `docs/vnext/PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md`；BACKLOG『Issue #1144 後續｜公開 Repository 資料曝露…』。PR 號：#1152。不一致時以出處為準。


### 70.13 Batch 1～3 後的 UI2 與資料層有效知識（2026-11-12；只追加；不改既有節；依據 DEC-174／DEC-175／DEC-176，非客戶逐字；量測值標日期、會過期）

> 本節只記**目前有效的架構與資料層知識**，每條附出處（文件／DEC）與標籤（FACT＝本組讀碼／讀檔／GitHub 取回；INFERENCE＝推論）。**不是授權**；不解除任何 Gate；數字與狀態以 GitHub 最新為準（出處文件為稽核證據，單組產出，其全稱句只當待驗事項）。基準 main `76ed4b7b`（2026-11-12）。

- **UI2 實際接入真資料 2／8（FACT；量測日 2026-11-12；單組盤點）**：以「🗂 固定清單 8 項」（**為 #1173 文字線框的候選清單，未經客戶核准**）計，UI2 讀取路徑已接 **2 項**＝台股加權指數（📊 台股卡＋20 根日 K，同一份 `data_cache/twii_ohlcv.parquet`）與市場位階（讀取路徑已接，但 UI2 獨立 session 沙箱內恆為「⬜ 尚未載入」；**部署端 NOT VERIFIED**）。其餘 6 項（外資、融資、M1B／M2、台灣 PMI、板塊資金流、基本面季報）UI2 無讀取路徑。**預設路徑（無 `?ui2_dev=1`）只到 FAKE，0 個真值。** 出處：`docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` §1.2；`NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md` §0（結論 1～3）。位階恆未載入的因果鏈（讀碼）：`allocation_service.get_macro_regime` 讀 `st.session_state['warroom_summary']`，寫入點只在 Legacy，UI2 三目錄 0 寫入。
- **融資／板塊 L3（#1142）UI2 0 呼叫端（FACT；`git grep margin_fact_service|sector_flow_fact_service` 對 `src/ui2`、`src/services/ui2`、`shared/ui2_contract` ＝ 0 命中，2026-11-12）**；大盤外資**無** L3（`finmind_inst` 無專屬 L3）。「市場資金與籌碼」區塊不在 UI2 VM 契約內。接線仍停在 `I1144-WIRING-GATE`。出處：五頁稽核 §0-4；DEC-174 結果指標。
- **🗂 資料頁是固定空殼（FACT）**：`src/ui2/views/data.py::render` 的內容來自 `src/services/ui2/data_page.py::data_page_canonical`，FAKE 與 Real 兩軸共用同一份；`real_canonical._data` **不讀 snapshot**；`data_overview` 區塊只有三欄（來源健康度、資料日、Active Sheet 連線），全為 `⬜ 尚未提供`。畫面上沒有任何總覽新鮮度的位置。出處：資料新鮮度總覽文字線框 §1.1（#1173，待客戶拍板，**候選未核准**）。
- **資料層沒有 `published_at`（FACT）**：資料檔（parquet／JSON）只有觀測日（`date`）與抓取時間（`fetched_at`／`cached_at`／`updated_at`）；來源發布時間不存在，發布 PR 本文一律寫「n/a（來源未提供）」（`scripts/publish_data_pr.py`）。**`data_cache/metadata.json` 的頂層 `updated_at` 是 cron 執行時刻**（每次執行必變，發布腳本把它列為揮發欄），**不是資料觀測日**，不得頂替。`fetched_at` 是**列首次寫入時間**（後續「舊 null→新有值」補值不改該列 `fetched_at`，#1169 調查 §2.1 FACT），且是日 K「是否已收盤（台北 17:00 後）」判斷的輸入（`shared/twii_ohlc_contract.py` 契約註解自陳**不是**歷史 PIT 可得時間證據）。出處：`DAILY_DATA_PR_PIT_CRON_INVESTIGATION_2026-11-12.md`；`NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12.md` §1.3。
- **三套新鮮度規則並存，尚未統一（FACT；稽核登記為 N-1／`DEC174-N1-STALE-THRESHOLD`）**：(1) `shared/freshness_policy.py::assess_daily`——客戶 2026-10-14 核准的引擎計分輸入規則，落後 > `DAILY_MAX_LAG_TRADING_DAYS`＝**3 個交易日**才過期；休市表取不到時依上界／下界判定（上界 ≤ 3 → FRESH、下界 > 3 → STALE、否則 UNDETERMINED），**`git grep assess_daily` 顯示尚未接到 UI2 的 stale 判定**；(2) `shared/staleness.py::STALE_DAYS_DAILY`＝**7 曆日**（顯示用，經 `macro_cache_reader.compute_cache_staleness`，套用於台股指數／外資／融資）；(3) `shared/sector_flow_thresholds.py::SECTOR_FLOW_STALE_MAX_CALENDAR_DAYS`＝**4 曆日**（板塊）；另有極端風險兩腿 `shared/signal_thresholds.py::EXTREME_STALE_MAX_CALENDAR_DAYS`＝**10 曆日**（現行唯一讀 `finmind_inst` 的 consumer）。同一資料日會在不同日子「翻面」；基準日也不一致（台股卡用主機 `date.today()`，板塊／融資用台北今日，`I1140-TODAY-TZ`）。是否統一屬客戶 Gate，**未裁示**。出處：資料新鮮度文字線框 §1.4；`shared/freshness_policy.py` 模組註解表。〔2026-12-06 實況註記（有意識的更新，不是漏刪；決策者 C1，依 AI2 STK-GOV-STATE-HOT-1 轉派；FACT＝本組 `git grep` 於 main 4bd4461a）：「尚未接到 UI2 的 stale 判定」**僅就直接引用成立**——UI2 檔案（`app_ui2.py`、`src/ui2/**`、`src/services/ui2/**`、`shared/ui2_contract/**`、`src/services/ui2_holdings_readonly_service.py`）對 `freshness_policy`／`price_asof_label`／`official_twse_freshness`／`dated_inputs`／`macro_cache_reader` 的直接 import 為 0。**但 `assess_daily` 並非無人使用**：`shared/price_asof_label.py` L106 呼叫之，其呼叫者含舊 UI（`src/ui/views/page_hold.py`、`_target_blocks.py`、`page_inspect.py`）與 `src/services/dividend_station_service.py`；總經計分輸入路徑 `src/compute/macro/dated_inputs.py`、`input_provenance` 亦引用 `freshness_policy`；`src/services/official_twse_freshness.py` L117 委派 `assess_daily(calendar_kind="twse")`，但**其在 `*.py`（不含 tests）內無 production 呼叫點**（動態匯入未查）。NV：經由其他服務的間接（transitive）進入 UI2 路徑；`official_twse_freshness` 是否屬 UI2 stale 判定（B1 稱有用，本組僅證其無呼叫點，故未定）〕
- **每日資料發布鏈（FACT；讀 workflow／腳本）**：`update_macro_history`（cron 09:00 UTC）、`update_sector_flow`（09:30）、`update_macro_forward_test`（09:40 週一～五）、`update_etf_managers`（週一 20:00）→ `scripts/publish_data_pr.py` → 推 `auto/data-<job>` 分支並以 `GITHUB_TOKEN` 開／更新 PR；**不自動合併**。**INFERENCE（機制）**：`GITHUB_TOKEN` 建立的 push／PR 事件通常不觸發 `pull_request` workflow，所以這些資料 PR 的檢查不會自動跑。**FACT（轉述自 #1172 文件，本組未獨立驗證）**：#1124～#1126 每個 head 都只有結論為 `action_required` 的 pr-check run 紀錄，PR 的 check runs 為空（0）。main 分支保護要求 `ui2-browser-gate`，裸推 main 會 GH006（腳本註解自陳）。**仍以裸 `git push` 直推的 workflow**：`update_fundamentals`（下次排程 11/21，INFERENCE：直推會被同一保護擋下）、`update_forward_test`（每月 2 日）、`calibrate_health_weights`（1／4／7／10 月 1 日）；`update_health_history` 排程已停用（檔內 `schedule` 已註解）；`export_db` 以 `git push -f origin _pub:data` 推獨立 `data` 分支。**因此**主分支上的 `data_cache/` 僅在人工合併資料 PR 後前進：台股卡資料日停在 **2026-11-09**（量測日 2026-11-12）的**最可能**原因是 #1124～#1126 未合併（**INFERENCE，信心高**；排程自 11-09～11-11 皆成功，FACT 轉述 #1169 調查）；台股在分支上缺 11-11 的原因 **NOT VERIFIED**。出處：`DAILY_DATA_PR_PIT_CRON_INVESTIGATION_2026-11-12.md` §1；`DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md`（#1172，證據缺口 G-01～G-17）。#1124～#1126 目前 HOLD（客戶 DEC-176(a) 方案 A）。
- **CI 結構（FACT；`.github/workflows/pr-check.yml`）**：`pr-check` 共 **5 項**原生檢查——`Fast checks`、`Slow tests`（`continue-on-error`，資訊性）、`ui2-browser (streamlit 1.56.0)`、`ui2-browser (streamlit 1.59.2)`、`ui2-browser-gate`。`ui2-browser` 在固定 tag＋digest 的 Playwright 容器（`mcr.microsoft.com/playwright:v1.64.1-noble`）內執行，junit tests ≥ 40 且 skipped = 0（`UI2_BROWSER_LANE=required`）；**#1171（`2a1623e8`）起該容器 job 一律用 `python -m pip`**（原因：預建 pip 26.3 下 bare `pip` 在容器內 exit 127；失敗 job 131230664848 日誌重讀為證）。**修正有效性仍 NOT VERIFIED**（偶發故障是否完全消失需後續樣本）；`Fast checks`／`Slow tests` 直接跑在 runner、仍有 bare `pip install`，在預建 pip 26.3 image 上無樣本。出處：DEC-170、DEC-176(b)；BACKLOG `DEC176-CI-1171-VALIDITY`。
- **DEC-175／DEC-176 權限邊界（FACT：客戶釐清已落盤）**：DEC-175 是已生效的工作優先序、資料架構與交接治理決策，**不是**無條件的 UI／資料施工授權，不解除 `PROJECT_RULES.md` 第 39 節（原 §-1）、文字線框 Gate、資料接線 Gate、獨立 QA、CI 或其他既有治理；既有明確核准的工作可依已批准範圍繼續。出處：DEC-176(c)（經派工訊息轉錄，逐字一致性 NOT VERIFIED）。
- **仍未授權／HOLD／NOT VERIFIED**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、G-F2～G-F6、Digest A3、`market.health`、外資 L3、#1124～#1126、#1164、#1119、Old UI／預設 UI 切換；Cloud UI2／真機、部署端位階實況、Streamlit Cloud 追蹤分支、外部來源對帳。
- **出處**：DEC-174（含結果指標）、DEC-175、DEC-176；`docs/vnext/` 的 #1165／#1169／#1172／#1173 文件；BACKLOG 檔尾「DEC-176 結果同步」。PR 號：本同步 PR 見 HANDOFF 檔尾。不一致時以出處為準。


### 70.14 後續註記（2026-11-12；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> 本節為 §70.13 的**勘誤與基準更新**。§70.13 上文一字未改；與本節衝突處，以本節「有效讀法」為準。依據：DECISIONS「DEC-174／DEC-176 後續註記：#1169 獨立複驗結論的有效讀法」；`docs/vnext/NEWUI2_INDEPENDENT_REVERIFICATION_2026-11-12.md`（單組複驗文件）。引用行號皆為撰寫時 main `85c65dfc` 的行號，僅供定位。

#### 70.14.1 #1169 複驗結論對 §70.13 的有效讀法

- **新鮮度規則：外資門檻的有效讀法（複驗 E-1；FACT，讀碼）**：§70.13「三套新鮮度規則並存」條（撰寫時第 1244 行）把 `shared/staleness.py::STALE_DAYS_DAILY`＝7 曆日描述為「套用於台股指數／外資／融資」，與同一條後段「極端風險兩腿 `EXTREME_STALE_MAX_CALENDAR_DAYS`＝10 曆日（現行唯一讀 `finmind_inst` 的 consumer）」**自相矛盾**。有效讀法：**外資 `finmind_inst` 的現行 consumer 走 10 日曆日門檻**（複驗文件自述，單組）（`macro_cache_reader.load_extreme_risk_legs`），不經 7 日規則；7 日對 `finmind_inst` 只被校準腳本使用；7 日對台股指數與融資的適用，沿 §70.13 原述（複驗僅就外資更正，台股指數／融資部分未重驗）。因此過期門檻共**三種**（板塊 4／日頻顯示 7／極端風險 10），另有客戶核准的交易日 SSOT `shared/freshness_policy.py`（`DAILY_MAX_LAG_TRADING_DAYS`＝3，**尚未接到 UI2 stale 判定**）；「若日後接 L3 外資會落在 7 日」屬假想，門檻另行決定。另（複驗 E-2）「無交易日曆」過度絕對：repo 有交易日曆服務與休市表抓取，只是這幾條 stale 判定未接。
- **N-1 部分推翻（複驗 E-7；FACT）**：§70.13 稱此不一致「登記為 N-1／`DEC174-N1-STALE-THRESHOLD`」——該登記仍成立，但 N-1 原論述漏引 `shared/freshness_policy.py`（兩份 #1165 文件對它的引用數為 0）；且複驗自身的反向勘誤 R-A 指出：紅隊原句「`assess_daily` 無行事曆會是 UNDETERMINED」錯誤，實測在 11-09／今日 11-12 情境為 FRESH（落後 3 個交易日）。§70.13 此條中對 `assess_daily` 休市表取不到的描述（上界 ≤ 3 → FRESH、下界 > 3 → STALE、否則 UNDETERMINED）與此一致，不需更正。是否統一各規則屬客戶 Gate，**未裁示**。
- **B1 有效讀法**：**未證明違反已核准契約，但不能說「無」**；紅隊找到 R1～R5 **候選**（只分類，不修、不授權 UI 施工；涉及畫面結構須先文字線框＋客戶拍板；R4 併入 VG1；R5 為環境依賴非缺陷）。§70.13 的「UI2 實際接入真資料 2／8」「🗂 資料頁固定空殼」等條，複驗未推翻（核心事實獨立重現，0 個被整體推翻（複驗文件自述，單組）；紅隊盤點非盲測、單組）。
- **仍須注意**：複驗文件是**單組產出**，不等於 `DEC174-B1-INDEP-QA` 結案；其內事實未被再次重驗；#1165 兩份文件仍含被修正措辭、本批不改（是否回寫勘誤附註另待總管／客戶決定）。出處：BACKLOG「#1169 獨立複驗結論的勘誤指標」。

#### 70.14.2 76ed4b7b push CI 紅燈（指標；不重複全文）

- **FACT**：main push `76ed4b7b` 的 PR Check run 43253404141 failure，9 個失敗全在 `tests/test_d6_diagnostic_no_secret_display.py`；同 head PR CI 與最新 main push `85c65dfc` 皆 success。**高度可能為測試偵測器的非決定性缺陷（元素 ID 隨機 hex 命中合成假秘密片段），但 CI 當次實例未被直接驗證 → 不記為「已證實的偶發誤報」。** 只記錄、不修；未經客戶新授權不改測試、不放寬 CI Gate。證據與口徑見 DECISIONS「後續註記：76ed4b7b push CI 紅燈證據」；追蹤 BACKLOG `DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM`。與 §70.13 的 `ui2-browser` pip exit 127（#1171）是**不同事項**。

#### 70.14.3 §70.13 基準更新（2026-11-12；Open PR 清單為時點快照）

- **基準 main**：§70.13 檔頭寫「基準 main `76ed4b7b`」（撰寫時第 1238 行）已過期一個 commit——#1174（DEC-176 登錄與五檔同步）於 2026-11-12T17:02:54Z squash 合併為 main **`85c65dfc`**（head `e589be3b`；GitHub MCP 重讀，FACT）。#1174 為 docs-only，**未改 §70.13 所述 UI2／資料層事實**（§70.13 各條仍沿用，除 §70.14.1 所列勘誤）。main 以 `git fetch origin main` 實查為準，cron 與其他 PR 會推進，一律重查。
- **Open PR（各 PR 最後更新／fetched_at 約 2026-11-12 17:29–17:45Z 的時點快照，讀取時間以 HANDOFF 檔尾 checkpoint 為準；cron 會推進，一律重查）**：#1164（REORG3C 歸檔，Draft，base `7eb48d6c`，head `6fddc582`）；資料 PR #1124（head `3cd3f525`）、#1125（head `cf4739c5`）、#1126（head `1654ae60`）——皆 open、HOLD，base 皆為 main `85c65dfc`。§70.13 HOLD 清單（#1124～#1126、#1164 等）與實況一致，未變。#1124 的 commit 數已由「各 3 個提交」（`DAILY_DATA_PR_EVIDENCE_GAPS_AND_DECISION_ORDER_2026-11-12.md` §1 第 1 點約第 21 行、資料 PR 現況表約第 37 行）增為 5（派工訊息所述，本組未重讀 commit 列表）——與資料 PR 隨 cron 持續推進一致（INFERENCE），不構成任何處置授權。
- **出處**：HANDOFF 檔尾「六處差異收尾後最新接手點」；BACKLOG 檔尾「六處差異收尾」段。本節單組撰寫，未經非作者獨立 QA。

### 70.15 DEC-177 後 🗂 資料頁現況與三組守衛連動（2026-11-13；只追加；不改既有節；依據 DEC-177 與其後續註記、`docs/vnext/NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13.md`；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> 只記**目前有效的事實**；基準 main `093b323d`（#1176 squash，2026-11-13；時點快照）。客戶已裁示「🗂 資料新鮮度總覽＝A 首屏＋B 展開明細」並允許最小 UI 第一版實作（DEC-177），但**不解除任何 Gate**；實作前調查發現須先裁示 7 題（決策單 Q1～Q7），故**尚未有任何 UI／測試變更**。以下 FACT＝作者 2026-11-13 讀碼／複本實測；全稱句只當待驗事項。

- **🗂 資料頁今日仍是固定空殼（FACT）**：`src/services/ui2/data_page.py::data_page_canonical` 為 FAKE／Real 兩軸共用的固定內容，只有 `data_overview` 一個 L1 區塊（3 欄皆 capability `⬜ 尚未提供`）；`src/services/ui2/real_canonical.py::_data()` 不吃 snapshot。第一屏四問與舊區塊文字明寫「資料健康度尚未開放；這裡不顯示任何來源狀態與資料日」。
- **八項固定清單的接入現況＝2／8（FACT；單組盤點，量測日 2026-11-12／13）**：台股加權指數（有資料日＋距今天數，唯一）、市場位階（`as_of=None`；UI2 獨立 session 沙箱恆為 `source=unloaded`，部署端 NOT VERIFIED）；其餘 6 項 UI2 無讀取路徑，接上屬「接線」，受 `I1144-WIRING-GATE`／`DG-SCOPE`／`DG-LIC`／`DG-PIT`（板塊另 `DG-COV`）約束，本批不碰。清單順序以線框 §1.2 為準（線框 §2.4 示意把位階排第 2，為內部不一致，INFERENCE）。
- **三組守衛與連動檔案（FACT；各守衛的放寬都需客戶裁示，見決策單）**：
  1. **帶值欄位白名單**：`tests/test_ui2_real_feed.py` `WIRED_PATHS`（2 頁 5 條路徑，🗂 不在內）；🗂 任何帶 value／source／as_of 的欄位使 19 個測試紅（複本實測）。
  2. **預設收合白名單**：`src/ui2/views/_page.py` `SHOWN_FOLDS`（3 項，🗂 無）；連動 `tests/test_ui2_p3_evidence_preservation.py` `EXPECTED_SHOWN_FOLDS`、`tests/ui2_viewport/measure_viewport.py` `P3_ALLOWED_EXPANDER_TITLES["p4_data"]`；新增 1 條＋1 個 L2 區塊使 21 個測試紅（含 5 個 viewport 證據過期）。
  3. **viewport 證據新鮮度**：`source_hash` 涵蓋 `src/ui2/**/*.py`＋`app_ui2.py`＋`measure_viewport.py`；4 份證據 JSON（`docs/vnext/newui2_realfeed/`、`newui2_batch3b/` 各 2 份）；只改 `src/services/ui2/*` 不觸發（複本實測）。重生需真瀏覽器，本沙箱無 Python Playwright（NOT VERIFIED）。
  4. **P3 證據基準**：`tests/fixtures/ui2_p3_evidence_baseline.json`＋雜湊釘 `tests/test_ui2_active_contract_docs.py` `_P3_BASELINE_SHA256`；改第一屏／舊區塊文案須重生基準（規則：只能擴大、不得縮小）。
  5. **詞彙守衛**：`tests/test_ui2_p1_human_text.py` `ENGINEERING_VOCAB` 含「接線」「尚未接線」；capability 欄位合法字樣僅 `⬜ 尚未提供`（`shared/ui2_contract/text.py`）。
- **五態符號 ✅ ◷ ◇ ⛔（FACT；2026-11-13 更正）**：這組符號**作為「狀態字樣」只存在於文件**（`tones.py` 的 `✅` 是色調晶片符號，另一回事），程式內無別名常數；**但**狀態欄位有守衛——`shared/ui2_contract/models.py` `FieldVM.__post_init__`＋`shared/ui2_contract/text.py` `ALLOWED_STATUS_PREFIXES`：OK 態不得外露狀態字樣（帶 `✅ 正常` 會 raise），STALE／MISSING／UNAVAILABLE 只接受現行全站字樣（`⚠ 過期`／`⬜ 資料未備`…／`🔴 來源目前不可用`），帶 `◷`／`◇`／`⛔` 版本全 raise（作者以 Python 重現）；符號放在純文字 `value_text` 可建立並渲染（複本實測，現有自動檢查全綠）。DEC-128 (a) 寫「僅用於 👤 我的·資料健康度面…不改 `text.py` 與其 guard」，已由 DEC-130 升為 Active，DEC-130 (a) 客戶原文未重述「僅 👤」；用於 🗂 的適用範圍待客戶裁示（決策單 Q4，總管推薦 B＝沿用現行全站字樣；RECOMMENDATION）。本節初稿曾寫「無守衛、不使測試紅」，已更正。
- **基準線（FACT；作者 2026-11-13 於 venv、Streamlit 1.59.2 實跑，會漂移）**：17 個 `tests/test_ui2_*.py` 檔 1705 passed、3 xfailed、41 deselected。
- **仍 HOLD／未授權**：同 DEC-177「仍 HOLD」與 HANDOFF 檔尾。出處：DECISIONS 檔尾「DEC-177 後續註記：實作前調查結果」；BACKLOG 檔尾「2026-11-13｜DEC-177 實作前調查與裁示單提交」；HANDOFF 檔尾最新接手點。本節單組撰寫，未經非作者獨立 QA。

### 70.16 專業 Agent 層現況與權限邊界（2026-11-13；只追加；不改既有節；依據 DEC-178 與 `PROJECT_RULES.md` 第 34 節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> 只記**目前有效的事實**；基準 main `63da9515`（#1177 squash，2026-11-13；時點快照）。以下 FACT＝作者本批讀檔／實跑；全稱句只當待驗事項。

- **三個按需專業 Agent 已入庫（本 PR 合併後才算進 main；FACT：檔案存在於本 PR 分支）**：`.claude/agents/stock-data-integrity.md`（資料真實性；Write／Edit 工具不可用）、`stock-ui-ux.md`（New UI2 五頁／Mobile-first；Write／Edit 工具不可用；實作須客戶正式授權，DEC-177 Q1～Q7 回覆前不寫 UI code，授權後由總管另派一般實作 AI 並以其 Forbidden／Escalation 為約束。⚠️ 硬性無寫入工具是撰寫組對客戶「預設唯讀；實作依正式授權」的解讀，比客戶字面更保守）、`stock-independent-qa.md`（非作者獨立 QA；Write／Edit 工具不可用，Bash 唯讀為指示性約束）。角色與 Output 格式只維護於這三檔，**本節與 `PROJECT_RULES.md` 第 34 節不複製其內容**。
- **權限邊界（FACT；靜態）**：frontmatter 只用 `name`、`description`、`tools`、`disallowedTools`（`model` 等省略＝繼承）；三者 `tools` 皆不含 Write／Edit／NotebookEdit／Agent，並於 `disallowedTools` 明列；只有 QA 列 GitHub **讀取類** MCP 工具（pull_request_read、list_pull_requests、get_commit、list_commits、get_file_contents、actions_get、actions_list、get_job_logs、get_check_run、list_branches），不含 merge／update／review 寫入／留言／觸發 workflow 等寫入工具；不設 `permissionMode`。守衛：`tests/test_agent_definitions_guard.py`（欄位白名單、權限、七節標題、目錄只准三檔、突變測試）。
- **Bash 唯讀只是指示性約束（FACT＋限制）**：Claude Code 無法在 agent 層限制特定 Bash 指令，三檔內文以 Forbidden 明文禁止寫檔／git 寫入／`gh`·`curl` 寫入／重跑 workflow，**非機械強制**；settings 層是否強制 NOT VERIFIED（BACKLOG `DEC178-AGENT-BASH-READONLY-ENFORCEMENT`；本批未動 `.claude/settings*`）。
- **Agent 定義不是授權、不是第二份 SSOT**：不解除任何 Gate／HOLD；與 `CLAUDE.md`／`PROJECT_RULES.md` 衝突時以後者為準；「按需」＝挑哪個 Agent（預設不全數**派工**；三個 description 常駐父層 context，成本未量測，NOT VERIFIED，併入工作項 ⑧），**不改** `PROJECT_RULES.md` 第 37 節（原 §-2）「每一次任務都派工」與多組獨立稽核要求〔指向（2026-12-06；有意識的更新，不是漏刪；GOV-B3-D10，AI2 裁示 #1199 c7453156560）：「每一次任務都派工」之簡單／複雜分界以 `PROJECT_RULES.md` 第 37 節為準（含 37.9 第 4 條：簡單任務總管可直接施工）；本句原文不改〕。第二批候選（Investment Logic、OneBrain、GitHub Auditor）未建立、未授權。
- **NOT VERIFIED**：三檔在 Claude Code 的實際載入（`/agents`、`/doctor`；須新對話，BACKLOG `DEC178-AGENT-LOAD-VERIFY`）；frontmatter 格式：2026-11-13 QA-A 已以官方 sub-agents 文件核對（frontmatter 欄位、tools／disallowedTools 語法、MCP 命名、未知欄位被靜默忽略；單組；回傳被截斷尾段 NOT VERIFIED），實際載入仍 NOT VERIFIED；路由規則的實際效果（Quality Batch 3 ⑦）。
- **後續**：品質補強分三批（BACKLOG `DEC178-QUALITY-BATCH-1`～`3`），順序與內容見 DEC-178。出處：`docs/DECISIONS.md` DEC-178；`docs/BACKLOG.md` 檔尾「2026-11-13｜DEC-178 登記」；`docs/HANDOFF.md` 檔尾最新接手點。

### 70.17 §70.16 事實更新：#1178／#1179 已合併（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16 原文**一字未動**，其「本 PR 合併後才算進 main；FACT：檔案存在於本 PR 分支」**已過期**：#1178 於 2026-11-13T02:12:15Z squash 合併為 `c56afd45`，#1179 於 02:36:05Z 合併為 `c00ed542`（`gh api …/pulls/{n}` 實查，FACT）；三個 Agent 檔現位於 main，最新 main 為 `c00ed542`（時點快照，一律重查）。
- #1178 push CI run `43350471209` 已 `completed／success`；#1179 push CI run `43353310836`（head `c00ed542`）：撰寫時（2026-11-13 約 02:50Z）`status ＝ in_progress`、`conclusion ＝ null`（`gh api …/actions/runs/43353310836`，FACT）；**尚無結論，NOT VERIFIED，接手者重查**；不得假稱全綠。
- §70.16 其餘內容（權限邊界、NOT VERIFIED）仍有效；NOT VERIFIED 補列：Bash 唯讀 settings 層是否機械強制、官方 sub-agents 文件尾段被截斷、viewport 證據重生可行性、部署端位階是否恆 `unloaded`。
- 出處：HANDOFF 檔尾「存檔完整性補註」；BACKLOG 檔尾「DEC-178 存檔完整性補註」。本節單組撰寫，未經非作者獨立 QA。

### 70.18 DEC-178 Quality Batch 1 完成後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16／§70.17 原文**一字未動**；其「Quality Batch 1～3 尚未開始」相關描述，自本節起 Batch 1 部分以本節為準。事實為作者 2026-11-13 約 05:00Z 以 `git`／`gh api` REST 實查（時點快照，會漂移）。

- **main（FACT）**：`8170876bc6c581e9bc3a2ac5390606935100ff59`＝#1181 squash 合併點（2026-11-13T04:58:04Z；PR head `ba1e1223`）。cron 與其他 PR 會推進 main，一律重查。
- **Quality Batch 1 ①②③ 已完成並入 main（FACT：檔案存在、`git diff 5b180ea 8170876 --stat` ＝ 5 檔 +349／−0）**：① `docs/vnext/QUALITY_BATCH1_COVERAGE_GAP_AUDIT_2026-11-13.md`（九個工作項 REUSE／PARTIAL／GAP／BLOCKED／NOT VERIFIED 稽核；§3 優先序是 RECOMMENDATION，非客戶裁示）；② `.github/PULL_REQUEST_TEMPLATE.md`「需求 ID／核准／Gate／Impact」小節＋`PROJECT_RULES.md` 第 7 節 2026-11-13 補註（DoR 最小定義、Preview 完成≠Production 完成、「不適用／無視為已填」）＋`docs/BACKLOG.md` §0.3 規則 7；③ `docs/vnext/NEWUI2_FIVE_PAGE_DATA_FUNCTION_ACCEPTANCE_MATRIX_2026-11-13.md`（索引矩陣，只連結既有 SSOT）。
- **有效知識與限制（承接上述文件，不重述內容）**：(a) ② 為**文件慣例**，無測試／CI 強制 PR 範本欄位（機械強制仍是 GAP）；(b) ③ 矩陣中 **Production 完成 0 欄位**，`fetched_at`／PIT／`currency`／Canonical｜Shadow 在 UI2 VM 契約層 **NOT AVAILABLE**；(c) 所有「測試 PASS」仍 NOT VERIFIED（稽核與矩陣均未跑測試／瀏覽器）。
- **驗證狀態**：PR head 同 head 五項原生 CI `completed／success`（本組實查）；非作者 QA 兩組首輪 PASS with fixes（0 High）→ Delta PASS 為**總管轉述，本組未重讀，NOT VERIFIED**。合併後 main push CI run `43368890041`（head `8170876b`）：撰寫時 `in_progress`、無結論，**NOT VERIFIED，接手者重查**；不得假稱全綠。
- **六項狀態**：①②③ DONE；④⑤⑥ 尚未開始（Quality Batch 2）；⑦⑧⑨ 尚未開始（Batch 3，前置未成立）。**唯一 NEXT＝Quality Batch 2（④⑤⑥）**，以稽核文件 §3 缺口清單為前提（RECOMMENDATION，非裁示）；啟動不需客戶再次指派，Gate／HOLD 全未解除。**啟動前置**：(a) #1182（本同步 PR）已合併進 main；(b) 合併後 main push CI 有結論且為 `success`（#1181 的 run `43368890041` 結論亦須核實；`success` 為作者自加謹慎措施，非客戶原文）；(c) 新對話先查 #1182 狀態——未合併時先走 QA→CI→Merge Gate，不開 Batch 2。依據 DEC-178 客戶原文「同步 GitHub 留證後才進下一批」與 `PROJECT_RULES.md` 第 27 節；細節見 BACKLOG `DEC178-QB2-PREREQ-MET`。
- **過期事實提醒**：`NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md` 記載的 #1124 head 已落後（現 #1124 `3cd3f525`、#1125 `cf4739c5`、#1126 `1654ae60`），仍 HOLD、不碰；Active Contract 正文「四頁」與守衛釘住舊標題不一致僅記錄，放寬守衛須客戶裁示。登記見 BACKLOG `DEC178-QB1-*`。
- **仍 HOLD／未授權**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、DEC-177 Q1～Q7、`REORG3C-Q5-GATE`、#1124～#1126、#1164、#1119（Issue）、D6 偵測器程式修復、DPE-7（維持 A）、Old UI／正式 UI 切換。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『DEC-178 Quality Batch 1 完成同步』段末 blockquote」取聯集為準**（本行不窮舉）；第 7 項所載而本行未列者：`I1144-DATA-STORAGE-DECISION`、`I1144-DG-A3`、`I1144-DG-HEALTH`、外資 L3（另案）、`G-F2`～`G-F6`，亦全未解除（ID 本組以 `grep` 確認存在於 BACKLOG／DECISIONS，FACT）；`REORG3C-Q5-GATE` 已列於上。HANDOFF 檔尾現況段「五之一」待客戶裁示清單併讀。
- 出處：BACKLOG 檔尾「2026-11-13｜DEC-178 Quality Batch 1 完成同步」；HANDOFF 檔尾「📌 Quality Batch 1 完成後最新接手點」。本段涉及的 BACKLOG ID：`DEC178-QUALITY-BATCH-1`（原列）、`DEC178-QUALITY-BATCH-2`（原列）、`DEC178-QB1-FOLLOWUP-NOTES`、`DEC178-QB1-AUD-HEAD-STALE`、`DEC178-QB1-ACTIVE-CONTRACT-FOUR-PAGES`、`DEC178-QB2-PREREQ-MET`（Batch 2 啟動前置）。本節單組撰寫，未經非作者獨立 QA。

### 70.19 DEC-178 Quality Batch 2 完成後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16～§70.18 原文**一字未動**；其「Quality Batch 2 尚未開始」「唯一 NEXT＝Quality Batch 2」相關描述，自本節起以本節為準。事實為作者 2026-11-13 約 06:55Z 以 `git`／`gh api` REST 實查（時點快照，會漂移）。

- **main（FACT）**：`ee1973f3496b3a173c8c5a37d5fcb814bd33f00c`＝#1183 squash 合併點（2026-11-13T06:53:55Z；PR head `e2cccc5b`）。cron 與其他 PR 會推進 main，一律重查。已合併序列：#1175 `880bc17c`、#1176 `093b323d`、#1177 `63da9515`、#1178 `c56afd45`、#1179 `c00ed542`、#1180 `5b180ea`、#1181 `8170876`、#1182 `25e1930d`、#1183 `ee1973f3`（`git log origin/main` 實查）。
- **Quality Batch 2 ④⑤⑥ 已完成並入 main（FACT：`git show --stat ee1973f` ＝ 6 檔 +729／−1，無生產碼變更）**：④ 新增 `tests/test_push_weekly_report_main.py`（週報 `main()` 離線契約）與 `tests/test_pick_chain_to_line_contract.py`（選股→換股池→LINE 訊息接縫，合成資料），`pytest --collect-only` 共 29 筆（15＋14，本組實查），含 mutation 反向驗證（轉述，未重跑）；⑤ PR 範本新增「測試應重跑」「正式文件引用需同步」＋`PROJECT_RULES.md` 第 7 節 ⑤ 補註（變更類型→至少重跑測試對照表；CI 仍全跑；**無機械強制**）；⑥ `docs/vnext/PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`（五軸分開證據來源與判讀規則＋時點快照）。
- **限制（必讀）**：(a) ④ 是**離線契約，不是 Production E2E**，不證明 LINE 實送、Secrets 有效或排程實跑；Digest 段與 UI2 REAL 未新增（Digest 無非 digest 家族 production caller；UI2 已有 `WIRED_PATHS` 守衛；總管轉述）；(b) ⑤ 範本欄位與對照表為自律慣例，PR 範本未被測試釘住、branch protection NOT VERIFIED；(c) ⑥ 快照時點 origin/main ＝ `25e1930d`，數字會漂移，引用須重跑該文件 §6 指令。
- **⑥ 五軸快照結論（摘自該文件，本組未逐軸重取，NOT VERIFIED）**：軸1 CI **OK（僅限 CI）**；軸2 資料是否更新 **main 層面 FAIL／邊界**（讀法 A 落後 4＝FAIL，讀法 B 落後 3＝邊界）——`data_cache` 停在 2026-11-09；**共同事實（FACT）＝cron 皆 success 但發布 PR #1124～#1126 未併入**；**處置：DPE-3／DPE-6 待客戶裁示；DPE-7 已定維持 A（觀察），11-19 為保留檢查點（見 BACKLOG `DEC176-DPE7-1119-CHECKPOINT`）；AI 不處置**；軸3 **警示**；軸4 正式 UI「未接線」屬實，部署端 NOT VERIFIED；軸5 **警示**，送達／Secrets NOT VERIFIED。
- **驗證狀態**：PR head `e2cccc5b` 同 head 五項原生 check runs 皆 `completed／success`（run `43379220541`，`gh api` 2026-11-13 重取，**FACT**）、review threads 0（`GET …/pulls/1183/ccr/review_threads` 回 `[]`，**FACT**）；合併前 mergeable clean、非作者 QA 三組首輪 PASS with fixes 已修——皆**總管轉述／PR 描述，本組未重讀，NOT VERIFIED**。前批 push CI：#1181 run `43368890041`、#1182 run `43372553225` 皆 `completed／success`（本組實查，FACT）。**合併後 main push CI**：run `43381887332`（head `ee1973f3`）撰寫時 `in_progress`、無結論，**NOT VERIFIED，接手者重查**；不得假稱全綠。
- **六項狀態**：①～⑥ DONE；⑦⑧⑨ 尚未開始（Batch 3）。**唯一 NEXT＝Quality Batch 3（⑦Agent 路由整合、⑧Token 與返工基準、⑨零記憶接手測試）**，啟動不需客戶再次指派（DEC-178 fence），Gate／HOLD 全未解除。**前置**：(a) 本同步 PR 已合併進 main；(b) 合併後 main push CI 有結論且 `success`（`success` 為作者自加謹慎措施，非客戶原文）；(c) **建議（RECOMMENDATION，非客戶裁示）在新對話開始**——⑨ 需無本對話記憶情境才有意義，且本對話已累積兩批長篇 QA／CI（`PROJECT_RULES.md` 第 33 節）。⑧ 須區分 MEASURED／ESTIMATED／NOT VERIFIED，禁止 bytes 冒充 Token，單次樣本不得冒充基準，不構成 `REORG3C-Q5-GATE` 重議。⑦ 前置觀察僅為單次 session 觀察（轉述），`/agents`、`/doctor`、自動路由仍 NOT VERIFIED。
- **仍 HOLD／未授權**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、DEC-177 Q1～Q7、`REORG3C-Q5-GATE`、#1124～#1126、#1164、#1119（Issue）、D6 偵測器程式修復、DPE-7（維持 A）、Old UI／正式 UI 切換。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：BACKLOG 檔尾「2026-11-13｜DEC-178 Quality Batch 2 完成同步」；HANDOFF 檔尾「📌 Quality Batch 2 完成後最新接手點」。本段涉及的 BACKLOG ID：`DEC178-QUALITY-BATCH-2`（原列）、`DEC178-QB2-PREREQ-MET`、`DEC178-QB2-MUTATION-SURVIVOR-DENOM`、`DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED`、`DEC178-QB2-MUTATION-SCRATCH-ONLY`、`DEC178-QB3-PREREQ`。本節單組撰寫，未經非作者獨立 QA。

### 70.20 DEC-178 Quality Batch 3 完成後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16～§70.19 原文**一字未動**；其「唯一 NEXT＝Quality Batch 3」「⑦⑧⑨ 尚未開始」相關描述，自本節起以本節為準。事實為總管提供之 GitHub 實查結果（2026-11-13，時點快照，會漂移，一律重查）；本節只摘要，細節以 `docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md` 為準。

- **main（FACT，總管提供）**：`37bfa5d72c67cff6e5d5581d6d22d63c92061f12`＝#1185 squash 合併點（2026-11-13；PR head `1960423a9dbd51f979a127089ecfd7e0756e4380`；GitHub 實查 `merged ＝ true`）。範圍＝1 檔 `docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md`、+451 行（docs-only，無生產碼、無 Agent 檔、無 `.claude/settings*` 變更）。已合併序列 #1175～#1185：`880bc17c`、`093b323d`、`63da9515`、`c56afd45`、`c00ed542`、`5b180ea`、`8170876`、`25e1930d`、`ee1973f3`、`ae402ce8`、`37bfa5d7`。cron 與其他 PR 會推進 main，一律重查。
- **Quality Batch 3 ⑦⑧⑨ 已合併入 main（merged-with-residuals（⑦ PARTIAL、⑧ 基準 NOT VERIFIED、⑨ PASS 附限制）；殘留 NOT VERIFIED 已登記）**：⑦ **PARTIAL**（harness 列出三 Agent，工具集與 frontmatter 一致；手動指定 PASS ×3；工具面權限 PASS〔自報清單〕、呼叫被拒 NOT VERIFIED；Bash 唯讀強制 NOT VERIFIED；自動路由 NOT VERIFIED；`/agents`、`/doctor` NOT VERIFIED；文字盲測整體 PARTIAL，V1 寬鬆 6/8、嚴格 5/8，V2 寬鬆 8/8 有天花板效應）；⑧ **部分 MEASURED／基準 NOT VERIFIED**（transcript 解析器取得 subagent 用量與首次 call context：`stock-*` 約 9.7～10.4 萬、`general-purpose` 約 15.5～16.0 萬，n 小非受控；description 常駐成本 ESTIMATED；返工 14 PR 表不可比，不宣稱改善；有／無 Agent 的 Token 基準 NOT VERIFIED，無歷史 transcript、無對照組）；⑨ **PASS（附限制）**（⑨-A 有提示語 12 項、⑨-B 無提示語 Q1～Q9；限制＝同 session 子 agent、題目有引導性、判定者為出題者、n=1；真正冷啟動 CLI／換模型／`/agents` NOT VERIFIED）。
- **六項品質補強總狀態**：①～⑥ DONE（#1181、#1183）；⑦ PARTIAL；⑧ 部分 MEASURED／基準 NOT VERIFIED；⑨ PASS（附限制）。**Batch 3 視為 merged-with-residuals（⑦ PARTIAL、⑧ 基準 NOT VERIFIED、⑨ PASS 附限制）**；殘留 NOT VERIFIED 已登記，不得讀成六項全部完全驗證。**⑧ 不構成 `REORG3C-Q5-GATE`／DEC-173 Q5 重議**；本批未修改任何 Agent 檔或 `PROJECT_RULES.md` §34。
- **驗證狀態（總管提供，本組未另重取；非作者 QA 原文本組未重讀，NOT VERIFIED）**：同 head `1960423a` 五項原生 CI 皆 `success`（run `43404903462`：ui2-browser 1.56.0／1.59.2、Fast checks、Slow tests、ui2-browser-gate）；review threads 0。非作者獨立 QA：初稿 2 組（事實準確性 FAIL 輕度／治理越權 PASS with fixes）→ 修訂 → Delta 2 組（缺陷複驗 PASS／全新閱讀 內容 PASS）→ 第二輪修訂 → Delta 3（PASS with fixes，2 項 Low）→ **最終文字更正（head `1960423a`）僅由總管核對 diff，未再另派 QA**（如實登記；見 BACKLOG `DEC178-QB3-LAST-EDIT-NO-QA`）。**合併後 main push CI**：run `43407464215`（head `37bfa5d7`）撰寫時 `in_progress`，**NOT VERIFIED**，不得假稱全綠。重查 main push CI（run `43407464215` 及 #1186 合併後新 SHA 的 push run，兩個都要查）後只回報；若要寫回文件，須開 docs-only PR 並經非作者 QA；不另立 NEXT。上一個 main push CI：run `43384735241`（head `ae402ce8`）`success`。
- **Production 五軸剩餘風險（沿用 §70.19 與 `PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`，本節不重算、逐軸數字 NOT VERIFIED）**：軸1 CI **OK（僅限 CI）**；軸2 資料是否更新 **資料仍停在 2026-11-09**（`data_cache/metadata.json` 的 `twii_ohlcv`／`finmind_inst`／`finmind_margin` `last_updated` 皆 `2026-11-09`，本批兩名 QA 與總管獨立核對屬實），發布 PR #1124～#1126 未併入；DPE-3／DPE-6 待客戶裁示，DPE-7 已定維持 A（觀察），2026-11-19 為保留檢查點，**不是自動放行**，AI 不處置；軸3 **警示**；軸4 正式 UI「未接線」屬實，部署端 NOT VERIFIED；軸5 **警示**，送達／Secrets NOT VERIFIED。Batch 3 為 docs-only，**對五軸零影響**。
- **本批發現／浪費**：總管曾多派一個無作用的 Explore 等待 agent（證據文件 §3.2）；最終文字更正未另派 QA；HANDOFF 檔頭「2026-11-09 快照」仍易誤導冷啟動接手者，現況段為 `###` 層級；#1124 分支 `twii_ohlcv`＝11-11 與調查文件寫「缺 11-11」不一致（NOT VERIFIED，未處置，待 DPE-3／DPE-6 裁示）。已登記為 BACKLOG `DEC178-QB3-*` P3 候選（需客戶或總管另行指派，**不是授權**）。
- **唯一 NEXT**：**無工程類 NEXT**（BACKLOG `DEC178-NEXT-AFTER-QB3`，指標列，非待辦工作）。#1186（本同步 PR）若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續，不是新工作，不屬提示語第 11 點的「停手」；是否合併依 `PROJECT_RULES.md` 第 10 節（原 `PROCESS.md` §4）／§31.2 的條件（同最新 head 原生 CI 綠含 ui2-browser-gate、無未解 thread、非作者 QA 無必修、前後查 main SHA）；#1186 已合併後，才適用「無工程類 NEXT／停手被動觀察」。grep「唯一 NEXT」時，舊列 `DEC178-QB3-PREREQ` 已被取代，以 `DEC178-NEXT-AFTER-QB3` 為準。#1186 合併後：停手與被動觀察；等待客戶對「🗂 資料新鮮度總覽」Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）與 DPE-3／DPE-6 的裁示；2026-11-19 DPE-7 檢查點。**本批沒有新客戶裁示，沒有解除任何 Gate／HOLD。** 〔歷史註記（2026-12-06；有意識的更新，不是漏刪；GPT #1199 c7454119349，AI2 轉達）：本條「唯一 NEXT／無工程類 NEXT」為 2026-11-13 當時時點語句，**不是現行狀態，不得讀成全案停工**；現行下一步與未結工作以 `docs/HANDOFF.md`（現行接手點）與 `docs/BACKLOG.md` 為準。〕
- **Open PR（總管提供）**：仍只有 #1164（Draft）、#1124、#1125、#1126（不含本同步 PR #1186），皆 HOLD、未動；#1119 為 Issue。
- **仍 HOLD／未授權**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-WIRING-GATE`、DEC-177 Q1～Q7、`REORG3C-Q5-GATE`、#1124～#1126、#1164、#1119（Issue）、D6 偵測器程式修復、DPE-7（維持 A）、`DEC178-AGENT-BASH-READONLY-ENFORCEMENT`、Old UI／正式 UI 切換。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：`docs/vnext/QUALITY_BATCH3_AGENT_TOKEN_ZEROMEMORY_EVIDENCE_2026-11-13.md`；BACKLOG 檔尾「2026-11-13｜DEC-178 Quality Batch 3 完成同步」；HANDOFF 檔尾「📌 Quality Batch 3 完成後最新接手點」。本段涉及的 BACKLOG ID：`DEC178-QUALITY-BATCH-3`（原列）、`DEC178-QB3-PREREQ`、`DEC178-AGENT-LOAD-VERIFY`、`DEC178-QB3-ROUTING-GAPS`、`DEC178-QB3-HANDOFF-HYGIENE`、`DEC178-QB3-TOKEN-AB-PROTOCOL`、`DEC178-QB3-ZEROMEM-V2`、`DEC178-QB3-1124-TWII-1111`、`DEC178-QB3-LAST-EDIT-NO-QA`、`DEC178-NEXT-AFTER-QB3`。本節單組撰寫，未經非作者獨立 QA。

### 70.21 DEC-179 資料優先裁示登錄後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16～§70.20 原文**一字未動**；其「唯一 NEXT＝無工程類 NEXT／等客戶對 DPE-3／DPE-6 的裁示」相關描述，自本節起以本節為準（DPE-3／DPE-6 已有裁示，見下）。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）；細節以 `docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md` 為準，本節只摘要。

- **main（FACT，`git log` 實查）**：本分支基底 `df844b900520533f2e69d6edffe117478dc57547`（#1186 squash）。**以最新 GitHub 為準**；本批 docs PR 合併後 main 會前進，cron 與其他 PR 亦會推進。
- **客戶裁示已登錄（DEC-179；來源類別 D，經派工訊息轉錄，逐字一致性 NOT VERIFIED；客戶「聽你的建議」原始回覆 repo 內無）**：整體策略方案 A（資料優先）；**DPE-3＝D**（先確認外部對帳涉及的資料來源使用條款，確認後才重新考慮是否授權小範圍唯讀對帳——**不是 DPE-3 的 B，不授權任何對帳施工，也不是 UI 決策單的 Q1＝A**）；**DPE-6＝B**（客戶貼 Streamlit Cloud 設定頁的 Repository／Branch／Main file path／部署觸發方式，**不含 Secrets**；**不含 C、D**）；#1124～#1126 維持 HOLD（#1164、#1119 同）；DPE-7 維持 A（觀察），2026-11-19 為保留檢查點、**不是自動合併授權**；🗂 Q1～Q7 暫不裁示、不施工 UI；六項 `DEC178-QB3-*` P3 候選暫不施工。「聽你的建議」**僅限上列 1～7 項，不外推**到 DPE-1／2／4／5、VG1／VG2、D6、Q5 等未列項目（仍待客戶裁示）。
- **DPE-3 條款缺口（摘要；證據文件 §1）**：外部對帳涉及 Yahoo `^TWII`、FinMind 外資／融資、TWSE rwd／openapi、TPEX、交易日曆；**僅 FinMind 條款有 PARTIALLY VERIFIED 原文**（2026-10-31 版，官網即時頁／方案等級／是否商業／另行契約 NOT VERIFIED）；TWSE（含『交易資訊使用管理辦法』）、TPEX、Yahoo、MOPS、央行、FRED、TAIFEX 皆零官方原文。**`DG-LIC` 維持 HOLD、未解除**（DPE-3 問「唯讀對帳」，`DG-LIC` 問「呈現／再散布」，概念不同；即使唯讀對帳條款被確認，`DG-LIC` 其餘部分不因此解除）。狀態＝**BLOCKED／NOT VERIFIED**，等客戶或法務。
- **DPE-6 Cloud 設定缺口（摘要；證據文件 §2）**：repo 內相關線索（§2.2 #1～#12）**無一屬性質 iv（實際 Cloud 設定紀錄）**；Repository／Branch／Main file path／部署觸發方式四欄**全部 NOT VERIFIED**；**不得宣稱部署正在追蹤 main**。狀態＝**Input Gate（等客戶貼設定）**。稽核盲點：GitHub Issue #1107 原文、Deployments／Environments 未檢視；本地淺層複製 50 commit。
- **Production 五軸**：**本批無新證據，維持 `PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md` 既有判讀**（逐軸數字本節未重取）。CI 軸：#1186 main push CI run `43413653601` 五項 `success`（**總管提供之 GitHub 實查結果，2026-11-13；本組未連網重取**）——**CI success ≠ 資料已更新 ≠ Production 有效**。資料軸：`data_cache` 仍停在 2026-11-09（承 §70.20，本批未重取）。
- **唯一 NEXT**：**無工程類 NEXT。** 停在 Decision／Input Gate，**等待客戶提供**：(i) DPE-6 的 Cloud 設定值；(ii) DPE-3 的條款原文／法務意見／可連外環境或網域放行授權（後兩者為 AI 提出的選項，不是客戶裁示）。**不得自行推進 DPE-4／DPE-5，不得合併資料 PR。** 本批 docs PR 若仍開啟，其 QA→CI→Merge Gate 是既有任務的延續。 〔歷史註記（2026-12-06；有意識的更新，不是漏刪；GPT #1199 c7454119349，AI2 轉達）：本條「唯一 NEXT／無工程類 NEXT」為 2026-11-13 當時時點語句，**不是現行狀態，不得讀成全案停工**；現行下一步與未結工作以 `docs/HANDOFF.md`（現行接手點）與 `docs/BACKLOG.md` 為準。〕
- **仍 HOLD／未授權（本批一個都沒解除）**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-*`、G-F2～G-F6、外資 L3、`REORG3C-Q5-GATE`、D6 偵測器程式修復、Old UI 移除、OneBrain 正式接線、投資公式／Risk Cap／System Action、新增 API／cron／Secrets、`.claude/settings*`、`SHOWN_FOLDS`／UI 契約／測試 allowlist、#1124～#1126、#1164、#1119（Issue）、DPE-7（維持 A）、DEC-177 Q1～Q7。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：DECISIONS DEC-179；BACKLOG 檔尾「2026-11-13｜DEC-179 資料優先裁示登錄」段；HANDOFF 檔尾「📌 資料優先裁示後最新接手點」；`docs/vnext/DPE3_TERMS_AND_DPE6_CLOUD_CONFIG_EVIDENCE_2026-11-13.md`。本段涉及的 BACKLOG ID：`DEC179-DPE3-TERMS-CONFIRM`、`DEC179-DPE6-CLOUD-CONFIG-INPUT`、`DEC176-DATA-PR-EVIDENCE-DECISIONS`、`DEC178-NEXT-AFTER-QB3`。本節單組撰寫，未經非作者獨立 QA。

### 70.22 DEC-180 DPE-6 補登與 UI2／NAS 稽核後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16～§70.21 原文**一字未動**；其「DPE-6 等客戶貼設定值」「唯一 NEXT」相關描述，自本節起以本節為準。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）；細節以 `docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md` 為準，本節只摘要。

- **main（FACT，`git rev-parse origin/main` 實查）**：`587e1944f546df142fb134578b3f64887b451026`（#1187 squash）。**以最新 GitHub 為準**；本批 docs PR 合併後 main 會前進。
- **客戶新資訊已登錄（DEC-180；來源類別 D，經派工訊息轉錄，逐字一致性 NOT VERIFIED）**：分三級——**客戶陳述**（Cloud App 網址；「部署更新需手動 Reboot／重新部署」）／**日誌觀測**（Cloud 啟動日誌：Repository＝`my-stock-dashboard`、Branch＝`main`、Main file＝`app_ui2.py`、Python 3.14.10、Streamlit 1.59.2；**原文不在 repo、經轉述、日期未給、無 commit SHA 與 repo owner**）／**NOT VERIFIED**（owner 可能 fork、部署 commit、日誌日期、該 app 是否即畫面所見、Cloud Secrets 是否配 NAS、Cloud 是否自動部署、畫面實際版本）。DPE-6 四欄位更新讀法見 DEC-180 (二)：**仍無 Cloud 設定頁證據**；**仍不得宣稱部署追蹤 main 最新提交，亦不得宣稱 Cloud 自動部署或不自動部署**。
- **唯讀稽核結論（單組，待 QA；FACT／INFERENCE／NOT VERIFIED 見證據文件 §2）**：A 預設 FAKE＝FACT（程式碼層）；B Real Feed 不連網＝FACT（UI2 呼叫路徑，守衛 G2F）——**New UI2 不用 NAS 是設計，不是漏接**；C NAS 未配置致舊 UI 部分失敗＝NOT VERIFIED（repo 內「NAS 未設」紀錄屬 AI 沙箱，不可外推）；D 資料 PR HOLD 致 main 過期＝分層（main 停 2026-11-09＝FACT，原因＝INFERENCE，「畫面完全沒資料」不成立（時點註記：僅 2026-11-13 成立；2026-11-17 起 age_days＝8 將轉為過期；UI2 實際 as_of 來自 parquet 最後一列〔未直接讀，沙箱無 pyarrow〕，此處用 metadata 自陳值））；E Cloud 未重新部署致版本落後＝NOT VERIFIED（畫面無版本標記）。畫面缺資料的最可能直接原因（INFERENCE，未實機驗）：預設 FAKE cold ＋ 絕大多數欄位尚未接線 ＋ 位階狀態檔在 Cloud 不存在。四類原因（資料未抓到／資料尚未發布／尚未接線／部署版本未更新）不得混為一談。
- **建議架構（RECOMMENDATION，非裁示；皆未授權）**：方案 A（總管推薦）＝維持 UI2 無網路架構，先解資料發布，逐欄位走 WIRING-GATE 接線，位階狀態檔改由 cron 發布，UI2 加「版本＋資料日」小標（需線框草稿 Gate）；**前置 Gate**：②外資／融資／板塊接線除 `I1144-WIRING-GATE` 外，另受 `DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE` 阻塞；③位階狀態檔改由 cron 發布涉及新增發布流程＝「新增 API／cron／Secrets」類 HOLD，需另行裁示，且單獨**不保證**位階顯示（位階還需 session `warroom_summary` 來源，且 `BREADTH_PROXY_SCORING_ENABLED=False` 時仍可能是灰「尚缺市場廣度」，需另案裁示）；B（UI2 直接呼叫 L1 fetcher／NAS）不建議（A 與 B 呈現的資料同樣受 `DG-LIC` 約束；B 的額外問題是 Cloud 執行期自動化存取與需放寬 G2F 守衛）；C（只改文案／標示）可併入 A 的草稿。
- **Production 五軸**：**本批無新證據，維持 `PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md` 既有判讀**。CI 軸：main push CI run `43425164513`（head_sha＝587e194） completed／success（**總管 2026-11-13 查；本組未連網重取**）——**CI success ≠ 資料已更新 ≠ Production 有效**。資料軸：`data_cache` 仍停在 2026-11-09（本組以 `git show origin/main:data_cache/metadata.json` 讀得 `updated_at` 與各項 `last_updated`；parquet 最後一列日期未直接讀）。
- **唯一 NEXT**：**無工程類 NEXT。** 停在 Decision／Input Gate，**等待客戶**：(i) 證據文件 §13 的最小資訊（排除 Secrets）；(ii) DPE-3 條款資料；(iii) 各 Gate 裁示。**不得自行推進 DPE-4／DPE-5，不得 merge #1124～#1126，不得改 `app.py`／`app_ui2.py`／NAS／Proxy／Secrets。** 〔歷史註記（2026-12-06；有意識的更新，不是漏刪；GPT #1199 c7454119349，AI2 轉達）：本條「唯一 NEXT／無工程類 NEXT」為 2026-11-13 當時時點語句，**不是現行狀態，不得讀成全案停工**；現行下一步與未結工作以 `docs/HANDOFF.md`（現行接手點）與 `docs/BACKLOG.md` 為準。〕
- **仍 HOLD／未授權（本批一個都沒解除）**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-*`（含 `I1144-WIRING-GATE`）、G-F2～G-F6、外資 L3、`REORG3C-Q5-GATE`、D6 偵測器程式修復、Old UI 移除、OneBrain 正式接線、投資公式／Risk Cap／System Action、新增 API／cron／Secrets、`.claude/settings*`、`SHOWN_FOLDS`／UI 契約／測試 allowlist、#1124～#1126、#1164、#1119（Issue）、DPE-7（維持 A）、DEC-177 Q1～Q7、DEC-178 `QB3-*` 與 DEC-180 `DEC180-*` Candidate 列。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：DECISIONS DEC-180；BACKLOG 檔尾「2026-11-13｜DEC-180」段；HANDOFF 檔尾「📌 DPE-6 補登與 UI2/NAS 稽核後最新接手點」；`docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md`。本段涉及的 BACKLOG ID：`DEC180-UI2-NO-DATA-ROOT-CAUSE`、`DEC180-UI2-FAKE-COLD-COPY-GATE`、`DEC180-UI2-VERSION-STAMP-GATE`、`DEC180-UI2-REGIME-STATE-FILES-PUBLISH`、`DEC180-LEGACY-PROXY-OBSERVATIONS-P1-P9`、`DEC179-DPE6-CLOUD-CONFIG-INPUT`、`DEC179-DPE3-TERMS-CONFIRM`。本節單組撰寫，未經非作者獨立 QA。

### 70.23 DEC-181／DEC-182 資料更新程序規劃與恢復 CI 續工後專案狀態（2026-11-13；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-13；決策者 AI 總管〔事實更新〕。** §70.16～§70.22 原文**一字未動**；其「唯一 NEXT」相關描述，自本節起以本節為準。事實為 `git` 本地實查與總管提供之 GitHub 結果（2026-11-13，時點快照，會漂移，一律重查）；細節以 `docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md` 為準，本節只摘要。

- **main（FACT，`git rev-parse origin/main` 實查）**：`138e081bbec24f5b20f1301c1da634d4ab8d9551`（#1188 squash）。**以最新 GitHub 為準**；本批 docs PR 合併後 main 會前進。
- **客戶 Cloud 實測（口述；repo 內不可驗）與程式碼推論分開**：口述＝預設 FAKE；切 Real-data Preview 成功；台股 41,661.70／資料日 2026-11-09；日 K 正常；其他指標多數尚未接線；Cloud 啟動日誌顯示 main／app_ui2.py；需手動 Reboot；採納資料優先架構方案 A（方向性，非 Gate 授權）。推論＝與 `origin/main` 的 `twii_ohlcv.parquet` 最後一列（11-09、close 41661.699219）吻合，為弱旁證，**不證明**部署 commit、**不證明**自動部署。Cloud 實際部署 commit、舊 App 現況、NAS Secrets、repo owner 仍 NOT VERIFIED；**仍無 Cloud 設定頁證據**。
- **Production 五軸**：**本批無新證據，維持既有判讀**（`PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`）。CI 軸補記：main push CI run `43437741216`（head_sha＝138e081）completed／success；#1188 head `a18b4815` 的 pull_request run `43434257213` 五項 success（**皆總管 2026-11-13 查；本組未連網重取**）。**CI success ≠ 資料已更新 ≠ Production 有效。**
- **資料軸（FACT）**：main 台股停在 **2026-11-09**；repo 內已存在的最新價格完整日 **2026-11-11**，只在 #1124 分支（未進 main）；inst／margin 分支到 11-12；11-12 台股列任何 ref 皆無；inst 外資 11-11／11-12 可疑（NOT VERIFIED）；11-10～11-12 是否交易日 NOT VERIFIED。**台股卡時點**：2026-11-17 起 UI2 `age_days`＝8 轉過期警示（若合併 as_of 11-11 的資料，推遲到 11-19）。
- **更新程序（RECOMMENDATION，未授權執行）**：不手動 dispatch、不 bootstrap；等下一輪 schedule 後在同一 head 走既有路徑（S0 AI 唯讀檢核→S1 客戶裁示→S2 客戶於同 head 觸發 CI→S3 非作者唯讀審閱→S4 客戶明示 merge→S5 客戶手動 Reboot→S6 核對資料日）。**視為已授權（AI 解讀，非客戶逐項點名）僅**：S0、文件與交接同步、非作者唯讀審閱 #1124 diff；其餘待核准或禁止（DEC-182 (五)）。
- **Actions 可用性**：客戶已澄清公開 Repository、Actions 可正常執行（客戶陳述；DEC-182）；不再列為阻擋事項，不得因「帳務」停工；若 CI 因平台原因無法啟動，保留證據、勿反覆重跑。
- **唯一 NEXT**：**停在 Decision／Input Gate，等待客戶**（回覆範本見證據文件 §10）。AI 唯一可做＝S0 唯讀檢核、文件與交接同步、非作者唯讀審閱 #1124 diff。**不得觸發任何抓取／bootstrap／回補，不得自行推進 DPE-4／DPE-5，不得 merge／close／rebase #1124～#1126，不得改 `app.py`／`app_ui2.py`／NAS／Proxy／Secrets。**
- **仍 HOLD／未授權（本批一個都沒解除）**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-*`（含 `I1144-WIRING-GATE`）、G-F2～G-F6、外資 L3、`REORG3C-Q5-GATE`、D6 偵測器程式修復、Old UI 移除、OneBrain 正式接線、投資公式／Risk Cap／System Action、新增 API／cron／Secrets、`.claude/settings*`、`SHOWN_FOLDS`／UI 契約／測試 allowlist、#1124～#1126、#1164、#1119（Issue）、DPE-7（維持 A）、DEC-177 Q1～Q7、DEC-178 `QB3-*`、DEC-180 `DEC180-*` 與 DEC-181 `DEC181-*` Candidate 列。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：DECISIONS DEC-181、DEC-182；BACKLOG 檔尾「2026-11-13｜DEC-181／DEC-182」段；HANDOFF 檔尾「📌 資料更新程序規劃後最新接手點」；`docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md`。本段涉及的 BACKLOG ID：`DEC181-LATEST-TRADING-DAY-REFRESH`、`DEC181-TWII-PIT-VOLUME-BACKFILL-OBS`、`DEC181-INST-1111-1112-ANOMALY`、`DEC181-ACTIONS-AVAILABILITY`、`DEC180-UI2-NO-DATA-ROOT-CAUSE`、`DEC179-DPE6-CLOUD-CONFIG-INPUT`。本節單組撰寫，未經非作者獨立 QA。

### 70.24 DEC-183 #1124 發布 Gate 有條件裁示與 Batch 1 規則補登後專案狀態（2026-11-14；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕。** §70.16～§70.23 原文**一字未動**；其「唯一 NEXT」相關描述，自本節起以本節為準。事實為 `git` 本地實查與 GitHub 唯讀讀取（2026-11-14 約 08:00～08:30 台北，時點快照，會漂移，一律重查）；細節以 `docs/DECISIONS.md` DEC-183 為準，本節只摘要。

- **main（FACT，`git rev-parse origin/main` 實查）**：`d607acb8dd51c80e5316f525f22817b80e3a09f9`（#1189 squash）。**以最新 GitHub 為準**；本批 docs PR 合併後 main 會前進。
- **客戶裁示已登錄（DEC-183；來源類別 D，經派工訊息轉錄，逐字一致性 NOT VERIFIED）**：客戶明示「**這是有條件授權，不是全面解除 HOLD**」。**已授權（限字面範圍）**＝DPE-4 僅 #1124 進技術放行評估（#1125、#1126 維持 HOLD；#1124 合併 HOLD 未解除）；DPE-5 進入同 head 原生 CI 驗證（**由客戶本人操作**，AI 不代做、不刪分支、不繞過 required checks、不改 branch protection）；唯讀查核公開官方頁面；docs-only 規則補登。**維持不授權／HOLD**＝`DG-LIC`／DPE-3、`DG-PIT`、Merge／Cloud Reboot；`DG-SCOPE`／`DG-COV`／`WIRING-GATE` 本次不涉及 UI 接線但範圍不變。
- **#1124 最新核實（單組；DEC-183 (二)）**：head `f87866ed`；check runs＝0；唯一已見 run `43469025728`＝`action_required`；`mergeable_state`＝blocked。資料層：5 檔、重疊列零差異、twii 到 11-12、inst／margin 到 11-13；與證交所公開頁**逐日對照**：twii 收盤 11-09～11-12 相符、inst 外資 11-11 與 11-13 逐位相符；11-12／11-10 外資官方值**未取得**（證交所對本組指定 11-12／11-13 日的請求回安全封鎖頁〔11-11 指定日與最新日請求成功〕，原因 NOT VERIFIED（可能與請求頻率有關，屬推論），已停止重試）；`volume` 非證交所成交股數（比值非常數，語意 NOT VERIFIED）；margin 未對帳。**這不是「資料已驗證完整」**，PIT 與授權 Gate 不受影響（`fetched_at`≠`published_at`；FinMind／Yahoo 官方頁均含不得再散布類聲明）。
- **Batch 1 規則補登（僅規則保存，不授權任何施工／刪除）**：#1119 Run 以最近 30 天為一般保留**方向**、例外保留、不自動變更全域 retention、不可逆刪除須逐批核准（**不授權刪除任何 Run／Artifact／YAML**）；#1138 工作優先序（先收尾已授權且可驗收的既有工作，再繼續優化 UI；不取消雙軌；受外部條件阻塞的 HOLD 可保留追蹤）；#1110 GitHub canonical 資料 UI2 優先唯讀重用（不授權新增 API／cron／adapter／接線）。
- **Production 五軸**：**本批無新證據，維持既有判讀**（`PRODUCTION_HEALTH_FIVE_AXIS_SNAPSHOT_2026-11-13.md`）。CI 軸補記：main push CI run `43447327744`（head_sha＝`d607acb8`）completed／success（GitHub 讀取）。**CI success ≠ 資料已更新 ≠ Production 有效。**
- **資料軸（承 §70.23，本批無新增 main 資料）**：main 台股仍停在 2026-11-09；最新價格完整日 11-12 只在 #1124 分支。2026-11-17 起 UI2 台股卡 `age_days`＝8 轉過期警示（依 DEC-181，時點會漂移）。
- **唯一 NEXT**：**客戶操作 DPE-5**（確認 #1124 最新 head SHA、避開排程、優先評估 Close→Reopen 且保留分支、回報 head SHA＋run id），**同時等客戶對 DG-LIC／DPE-3 與 DG-PIT 的裁示**。AI 在客戶回報前只能做唯讀檢核與文件；**不得觸發任何抓取／bootstrap／回補，不得 merge／close／reopen／rebase／update branch #1124～#1126，不得處置 #1164（維持 Draft），不得關閉五個 Issues，不得改 `app.py`／`app_ui2.py`／NAS／Proxy／Secrets。**
- **仍 HOLD／未授權（本批一個都沒解除）**：`DG-COV`／`DG-PIT`／`DG-LIC`／`DG-SCOPE`、`I1144-*`（含 `I1144-WIRING-GATE`）、G-F2～G-F6、外資 L3、`REORG3C-Q5-GATE`、D6 偵測器程式修復、Old UI 移除、OneBrain 正式接線、投資公式／Risk Cap／System Action、新增 API／cron／Secrets、`.claude/settings*`、`SHOWN_FOLDS`／UI 契約／測試 allowlist、#1124～#1126、#1164、#1119／#1138／#1116／#1110／#1107（Issues，暫不關閉）、DPE-7（維持 A）、DEC-177 Q1～Q7、DEC-178 `QB3-*`、DEC-180 `DEC180-*`、DEC-181 `DEC181-*` Candidate 列。**HOLD 以「HANDOFF『存檔完整性補註』第 7 項」＋「BACKLOG『Quality Batch 1 完成同步』段末 blockquote」＋「HANDOFF『狀態更新（#1178 合併後）』段『五之一』」取聯集為準**（本行不窮舉；§70.18 所列補充 ID 同樣有效）。
- 出處：DECISIONS DEC-183；BACKLOG 檔尾「2026-11-14｜DEC-183」段；HANDOFF 檔尾「📌 #1124 發布 Gate 裁示後最新接手點」。本段涉及的 BACKLOG ID：`DEC183-1124-RELEASE-GATES`、`RUN-RETENTION-30D-HOLD`、`UI2-1138-PRIORITY-RULE`、`DATA-REUSE-GITHUB-CANONICAL-RULE`、`DEC181-LATEST-TRADING-DAY-REFRESH`、`DEC179-DPE3-TERMS-CONFIRM`。本節單組撰寫，未經非作者獨立 QA。
- **Batch 2 追加（2026-11-14；只追加一行）**：DEC-183「後續註記（Batch 2）」與 BACKLOG `UI2-1107-ACCEPTANCE-LEDGER`、`PANDAS-FLOOR-2-0-0-COMPAT-OBS` 已追加；自動資料 PR body 的「關閉 PR 並刪除分支」指示**不是客戶授權、不得照做**；#1105／#1103 留言出處與 #1103 Close→Reopen 執行者 NOT VERIFIED。

### 70.25 決策閉環 Batch 1 後專案狀態（2026-11-14；DEC-184～DEC-187；只追加；不改既有節；非授權；非 QA PASS；單組撰寫，未經非作者獨立 QA）

> **有意識的更新，不是漏刪；2026-11-14；決策者 AI 總管〔事實更新〕。** §70.16～§70.24 原文**一字未動**；其中與下列衝突的描述（例：§70.24 的「#1124 head check runs＝0／action_required／blocked／唯一 NEXT＝客戶操作 DPE-5」；run id 等快照見 DEC-184 (二)）自本節起以本節為準（**SUPERSEDED 僅限事實描述**；DEC-183 客戶裁示不變）。事實取自 2026-11-14 session 唯讀稽核與總管 GitHub 直讀（時點快照，會漂移，一律重查）；細節以 `docs/DECISIONS.md` DEC-184～DEC-187 為準，本節只存長期有效知識，不重抄事實包。**來源標示**：DEC-184～187 為客戶轉交之派工提示語（依後續指示〔DEC-187 (六)〕部分可能由 ChatGPT 擬稿；親撰與擬稿成分 NOT VERIFIED），授權效力僅限其實際載明範圍，不代表推薦方案自動獲准；更正見 DEC-187 (六)。

- **三支資料發布 workflow 現為 `disabled_manually`**（`update_macro_history.yml`、`update_sector_flow.yml`、`update_macro_forward_test.yml`；派工提示語記載為客戶手動停用，誰按下 NOT VERIFIED；DEC-185）。連帶影響（INFERENCE）：#1124～#1126 head 凍結、main `data_cache` 不再自動前進（台股卡最早 2026-11-17 轉過期）、停用中的 workflow 無法手動 dispatch。這**不是**刪 YAML／刪 Run／retention 變更，也**不是** #1119 的「已停排程三支」。恢復條件與 3 筆陳舊 queued Run 的處置：**未裁示**。
- **#1124**：DPE-5 後同 head 五項原生 CI 全 success、review threads＝0、mergeable_state＝behind；非作者資料層 QA＝PASS（限資料層，結果僅存 session）。**資料層合格≠PIT 合格≠授權放行**；DG-LIC／DPE-3、DG-PIT 未解除，**仍 HOLD**。head／run id 等時點快照見 DEC-184 (二)，一律重查，此處不抄。
- **授權／PIT 缺口一句話**：5 個檔無任何一檔有「明示允許」公開存放的逐字依據（其中 4 檔〔twii_ohlcv、finmind_inst、finmind_margin、metadata.json〕自 2026-06 起、`macro_last_good/tw_pmi.json` 在該路徑自 2026-07-13 起即在 main 上，為既有狀態、非已放行；repo 公開性為派工提示語陳述、工具無法獨立確認＝NOT VERIFIED）；歷史列無 `published_at`、fetched_at 約 99.4% 為一次 bootstrap 蓋章，故不得用於歷史回測／跨日比較。完整矩陣與三層缺口見 BACKLOG `DGLIC-PER-DATASET-MATRIX`／`DGPIT-LAYERED-GAPS`（結論見 DEC-184 (三)(四)）。
- **方案 C**＝依派工提示語（客戶轉交）選定的**優先研究方向**，指稽核文件 `PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md` §5 的方案 C；**不是施工授權，不解除任何 Gate**；與提示語訊息二自列 A／B／C 等同名不同義（DEC-184 (六)）。台股卡最小工程路徑 `TWII-ONLY-PUBLISH-SPLIT` 僅為 PROPOSED，前置＝Yahoo `^TWII` 的書面答案。
- **分支**：遠端分支現況清單見 DEC-186 (三)（2026-11-14 時點快照，須重查，不含本 docs PR 分支）；七條舊分支的唯讀稽核結果見 DEC-186 (二)（ulwq8s、6ca9d77e 已不在遠端，刪除者 NOT VERIFIED）。派工提示語（客戶轉交）2026-11-14 指示「其餘依 DEC-147 與原保留裁示處理」（DEC-187 fence D 點，轉錄）：DEC-147 第 4 點不視為被撤銷，**不再是待裁示**；僅殘留「實際執行刪除前的程序要求」（DEC-186 (四)(五)、BACKLOG `BR-RULE-RECONCILE`）。**本次未授權任何實際刪除**。
- **防重問守衛**：再次請示客戶前須先查證既有 DEC／BACKLOG／Issue／PR／最新 Gate，詳見 `PROJECT_RULES.md` 第 4 節「請示前查證」（DEC-187）；不新增請示情境、不放寬任何高風險 Gate。
- **仍 HOLD／未授權**：本批一個都沒解除。完整禁止／HOLD 清單只在 `docs/HANDOFF.md` 檔尾「📌 決策閉環 Batch 1 後最新接手點」五、（以及 DEC-183／DEC-184／DEC-186），此處不重抄。
- 出處：DECISIONS DEC-184～DEC-187；BACKLOG 檔尾「2026-11-14｜決策閉環與 Open Items 對帳（Batch 1）」（`WORKFLOW-PAUSE-3-DATA`、`DGLIC-PER-DATASET-MATRIX`、`DGPIT-LAYERED-GAPS`、`TWII-ONLY-PUBLISH-SPLIT`、`BR-RULE-RECONCILE`、`PREASK-GUARD-1` 等）；HANDOFF 檔尾「📌 決策閉環 Batch 1 後最新接手點」。本節單組撰寫，未經非作者獨立 QA。

### 70.26 Issue #1208 ETF 經理人換手策略移除後狀態（2026-11-17；只追加；不改既有節；非 QA PASS；單組撰寫，未經非作者獨立 QA）

- **ETF**：經理人不再是投資因子。單檔 ETF 頁不顯示經理人／任期／換手／新任；弱勢度燈號只看價格績效（相同指標＝相同結論）；不再有每週 MoneyDJ 經理人抓取 workflow 或經理人資料 PR。其餘 ETF 指標（價格、配息、AUM、Beta、費用率、持股、品質評等）不變。
- **狀態**：本地已實作待 PR／QA／CI／merge；決策 DEC-188；細節見 BACKLOG／HANDOFF 2026-11-17 #1208 段、`docs/ARCHIVED_FEATURES.md`。其他 MoneyDJ 來源權利仍未核准、另案追蹤。

### 70.27 Issue #1208 PR2 MoneyDJ 全入口零請求止血後狀態（2026-11-17；只追加；不改既有節；非 QA PASS；單組撰寫，未經非作者獨立 QA）

- **資料來源**：程式不再向 MoneyDJ 發任何請求（PMI、ETF 費用率／AUM／持股／淨值／中文名、AI 問答、舊 UI 診斷）。PMI 剩 7 源；AUM 只剩 yfinance，缺則 N/A；ETF 品質評等的 AUM 涵蓋率可能下降（不補 0）。
- **權利**：屬止血，MoneyDJ 權利未解決；其餘替代來源權利（DG-LIC）NOT VERIFIED。使用者可見文案待 ChatGPT 定稿。
- **狀態**：本地已實作待 PR／QA／CI／merge；決策 DEC-189；細節見 BACKLOG／HANDOFF 2026-11-17 #1208 PR2 段。

### 70.28 Issue #1208 PR2 文案定稿後狀態（2026-11-17；只追加；非 QA PASS；單組撰寫）
- 70.27「使用者可見文案待 ChatGPT 定稿」已解除：依 GPT 17:05Z 定稿（#1208 留言 6955097932）完成；單檔 ETF 頁不再有全域 PROXY 警示，缺值句只列實際嘗試過的來源。台灣 PMI 健康探測（退役 macromicro）已停用，PMI 新鮮度仍依實際資料日判定。

### 70.29 Issue #1208 PR2 ChatGPT 簽核後（2026-11-17；只追加；非 QA PASS）
- 70.28「15 項依定稿完成」更正：14 項逐字＋被動式費用率缺值句依 GPT 規則推導；N1–N3 與 etf_render 成分股缺值句已由 ChatGPT 於 PR #1210 留言 6963995185 簽核。

### 70.30 DEC-177 首屏方案 C 合併 main 後狀態（2026-11-18；只追加；非 QA PASS；單組作者環境）
- 🗂 資料頁首屏採方案 C（`first/context_rows` 四列），決策 DEC-190；細節見 `docs/vnext/NEWUI2_DATA_FRESHNESS_FIRST_SCREEN_DESIGN_2026-11-18.md` §6.1。
- 作者環境：fast lane 40209 passed／0 failed；ui2_browser 43 passed（streamlit 1.59.2／1.56.0）。**NOT VERIFIED**：非作者 QA、exact-head CI、main CI、Cloud。

### 70.31 C1 TWII 來源字串拿掉「，每日更新」（2026-11-18；只追加；非 QA PASS；單組作者環境）
- `TWII_SOURCE_TEXT`＝「本地加權指數歷史快取（來源 Yahoo）」，決策 DEC-191。**NOT VERIFIED**：非作者 QA、exact-head CI、main CI、Cloud。

### 70.32 C2 D-5 例外守衛位置敏感化（2026-11-18；只追加；非 QA PASS；單組作者環境）
- `regime_label_residue` 的 D-5 例外只作用於資料頁第 4 個 ctx 列 value 一次，其餘位置／重複／其他頁一律判違規；決策 DEC-192；正式碼零 diff。**NOT VERIFIED**：非作者 QA、exact-head CI、main CI。

### 70.33 融資來源字樣中性化後狀態（2026-11-18；只追加；非 QA PASS；單組作者環境）
- `MARGIN_SOURCE_TEXT`＝「本地融資餘額歷史快取（市場範圍與來源待確認）」，決策 DEC-193。不代表接線核准；DG-LIC／DG-PIT／DG-COV／I1144-WIRING-GATE 不變，實際運作 A／HOLD。其餘「全市場」來源與 DATASTATION／finmind provenance 衝突仍 OPEN（見 BACKLOG 同日段）。

<!-- PROJECT_STATE_HISTORY_INDEX:BEGIN lines=1446-1612 base=e55d33f1 archive=docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md -->
- 📦 **路徑索引（2026-12-06，STK-MEM-DEDUP；只搬不改，不是去重）**：原 L1446–L1612（main `e55d33f1`）已逐字搬至 `docs/archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md`（分冊 L799–L965）。還原法見分冊 2026-12-06 追加段說明或 `git show e55d33f1:docs/PROJECT_STATE.md`。本處原含下列各節（標題逐字，刪除線標記保留）：
  - 原 L1446–L1451 → [分冊 L799–L804](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 71. ETF 身分「未知」：移除 `_likely_private`（2026-11-18；DEC-194；只追加；非 QA PASS；單組作者環境）
  - 原 L1452–L1458 → [分冊 L805–L811](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 74. New UI2 a11y 三項最小修（2026-11-18；DEC-197；只追加；非 QA PASS；單組作者環境）
  - 原 L1459–L1469 → [分冊 L812–L822](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 72. OneBrain OB-1 完全離線鷹架＋PIT 邊界測試（2026-11-18；DEC-195；只追加；非 QA PASS；單組作者環境）
  - 原 L1470–L1475 → [分冊 L823–L828](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 73. 舊 UI ETF 診斷三項最小安全修復（2026-11-18；DEC-196；只追加；非 QA PASS；單組作者環境）
  - 原 L1476–L1479 → [分冊 L829–L832](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 76. OneBrain run_shadow 讀取 ProviderError.kind 隔離（2026-11-18；DEC-199；只追加；非 QA PASS；單組作者環境）
  - 原 L1480–L1484 → [分冊 L833–L837](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 75. ETF NAV 診斷未來日期 fail-closed（2026-11-18；DEC-198；只追加；非 QA PASS；單組作者環境）
  - 原 L1485–L1489 → [分冊 L838–L842](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 77. New UI2 五頁「離線可用」收斂：🗂 連線診斷兩項最小修（2026-11-18；DEC-200；只追加；非 QA PASS；單組作者環境）
  - 原 L1490–L1494 → [分冊 L843–L847](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 78. New UI2 📊 市場頁：TWII 未來資料日時日 K meta 不帶不可信日期（2026-11-19；DEC-201；只追加；非 QA PASS；單組作者環境）
  - 原 L1495–L1498 → [分冊 L848–L851](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 79. New UI2 產品收斂：N1／O1／O2 處置登記（2026-11-19；DEC-202；只追加；docs-only；非 QA PASS；單組作者環境）
  - 原 L1499–L1504 → [分冊 L852–L857](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 80. New UI2 標的「即時查一檔」隔離視覺原型（2026-11-19；DEC-203；只追加；非 QA PASS；單組作者環境）
  - 原 L1505–L1508 → [分冊 L858–L861](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 81. New UI2 標的「即時查一檔」原型 V2 視覺候選（2026-11-19；DEC-204；只追加；非 QA PASS；單組作者環境）
  - 原 L1509–L1514 → [分冊 L862–L867](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 82. 查一檔 MVP 決議入庫與 L3 契約候選（2026-11-19；DEC-205；只追加；docs-only；非 QA PASS；單組作者環境）
  - 原 L1515–L1519 → [分冊 L868–L872](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 83. Issue #1202 後續：UI2 安全降級現況回歸守衛（2026-11-19；DEC-206；只追加；tests-only；非 QA PASS；單組作者環境）
  - 原 L1520–L1524 → [分冊 L873–L877](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 84. UI2 D1 日 K y 軸負刻度＋G-5 最新日重複卡片 fail-closed 最小修補（2026-11-19；DEC-207；只追加；非 QA PASS；單組作者環境）
  - 原 L1525–L1531 → [分冊 L878–L884](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 85. UI2 UX-1／UX-2：disabled「更新／搜尋」誘導字樣清除＋G-1(b) 單一情境例外（2026-11-20；DEC-208；只追加；非 QA PASS；單組作者環境）
  - 原 L1532–L1540 → [分冊 L885–L893](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 86. UI2 W3-P1：🗂 Real-data Preview 預設收合「各項明細」（2026-11-20；DEC-209；只追加；非 QA PASS；單組作者環境）
  - 原 L1541–L1551 → [分冊 L894–L904](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 87. W3-P1／C-OB-USABLE 合併後閉環補登（純文件；2026-11-20；DEC-210；只追加；非 QA PASS）
  - 原 L1552–L1560 → [分冊 L905–L913](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 88. C-OB-UI-FAKE-A1：👤 FAKE「Audit：Decision Digest」靜態規則摘要節錄（2026-11-20；DEC-211；只追加；非 QA PASS；單組作者環境）
  - 原 L1561–L1564 → [分冊 L914–L917](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 2026-11-20 B-UI2-STALE-COPY-1（DEC-214；append-only；非 QA PASS）
  - 原 L1565–L1569 → [分冊 L918–L922](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 2026-11-20 DG-COV 客戶裁示方案 B「可評分全集」登記（DEC-215；docs-only；只追加；非 QA PASS）
  - 原 L1570–L1574 → [分冊 L923–L927](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 2026-11-21 OneBrain 雙母體客戶裁示 Q1=B、Q2=(a) 登記（DEC-218；docs-only；只追加；非 QA PASS）
  - 原 L1575–L1596 → [分冊 L928–L949](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 2026-11-21 已合併決策與實際狀態索引（DEC-213～218；只追加；非 QA PASS；單組撰寫，待兩組非作者 QA）
  - 原 L1597–L1612 → [分冊 L950–L965](archive/historical/PROJECT_STATE_HISTORY_2026-11-12.md)：## 2026-11-21 DEC-219／220／221 與 #1248～#1251 索引（append-only；非 QA PASS；單組撰寫，待兩組非作者 QA；任務 B-SSOT-POST1248-1251-SYNC-1）
<!-- PROJECT_STATE_HISTORY_INDEX:END -->

## 2026-11-25 New UI2／OneBrain 現況更新（DEC-224／225 已入 main；只追加；非 QA PASS；單組撰寫；隨 PR #1274 提出，合併前不得稱已入 main）
- **已生效於 main**：DEC-224（UI2 × OneBrain 產品目標 v1.0＋五項安全修正；#1276 `98d01686`；僅產品目標，非施工／合併／部署 Gate）；DEC-225（正式判定二分 FORMAL／UNDETERMINABLE；#1275 `b2221236`；Level 0～2 僅呈現／投影層，不新增 Enum／DataStatus／信心分數；新文案仍須另過 Copy／Contract Gate）。
- **已入 main 的 UI2 功能**（main `2fd0773e`，皆 push CI 五項＋Slow step success，見 #1199 回存 7149294747／7150179168／7152187882／7154447230）：#1279 📊／💼 今日變化 Delta Strip（BELOW；恆「不可比較」）；#1273 台股明細「新鮮度未判定」逐字沿用 `TEXT_STALE_UNKNOWN`；#1280 P-1 🎯 context 行／💼 今日需處理補畫既有 detail（`snapshot_html` 不納入）。
- **Preview 被動更新**：僅限客戶已授權之 PR（#1279 Cloud Gate A＝7148847917；#1273／#1280＝7151544405）；不授權主動 deploy／Reboot／production 切換；**Streamlit Cloud 實際追蹤分支／是否被動更新／runtime 畫面＝NOT VERIFIED**（main protected；required check 僅 ui2-browser-gate（app 15368）；enforcement non_admins；rulesets 空；/protection 完整設定 403 讀不到＝review 細節 NV（c7075351789、c7435474504，2026-12-05 重查一致）；手機實機未測）。 [分冊 L230–L230](archive/historical/CLAUDE_HISTORY_2026-11-12.md#claude-hist-u5-10)
- **仍 HOLD**：v1.1、#1237 NAS、Cloud、真持股、Sheet／OAuth、Secrets、正式 LINE、付費 AI／production Provider／caller、未核准來源／公式、歷史快照寫入／比較 producer、DEC-185 三支停用 workflows。OneBrain 仍 `NOT READY`；#1268（FAKE 隔離）、#1278（tests-only 原型）、#1237 仍 Draft。
- **治理（待入 main）**：DEC-226／`PROJECT_RULES.md` 第 35 節（派工提示語精簡一鍵複製格式、專案 AI O 備援獨立 QA、Hard Output Gate 索引）；僅工作流程。
- 本段為知識摘要，**不是規範或裁示來源**；以 `docs/DECISIONS.md`、`docs/HANDOFF.md` 與 GitHub live 為準。

## 2026-12-05 事實更新（只追加；既有段落一字未改；單組撰寫，待非作者 QA；非 QA PASS；知識摘要，不是規範或裁示來源）

> 📌 2026-12-05 註記（有意識的更新，不是漏刪；決策者：治理 writer〔事實更新〕）：上方「2026-11-25 New UI2／OneBrain 現況更新」標題與內文寫「隨 PR #1274 提出，合併前不得稱已入 main」——**#1274 已於 2026-11-27 合併（`cb11dedb`）**，DEC-224／225／226 已在 main。該段「預設仍為 FAKE Preview」「尚未入庫 #1268／#1278」等敘述降為歷史：**#1268、#1278 已 closed／未合併（2026-11-28）**；FAKE 預設已由 No-Fake（#1308）取代（見下）。逐 PR 的 merge SHA 見 `docs/BACKLOG.md`「2026-12-05｜治理文件事實欄補登」表 A。

- **基準**：`origin/main`＝`0923d45b7a9d0e8283f2b9432698b5227e2eac28`（#1317；2026-12-05T02:05Z）。本檔狀態快照**低於** GitHub 實況與 `docs/HANDOFF.md`（`PROJECT_RULES.md` §15）；main 前進後以 GitHub 為準。
- **UI2 Preview 入口（FACT；讀 `app_ui2.py` 檔頭）**：`app_ui2.py` 一律以 Real-data Preview（唯讀）呈現；檔頭自述**沒有任何 query／session／env／dev flag 能切到非 Real**（`?ui2_dev=1`、`?feed=fake`、舊 session 殘留的 `ui2_feed` 一律不影響畫面；殘留值在殼進入前被正規化為 Real）。`app.py` 不引用 `app_ui2.py`、無 UI2 路由（grep 實查；`app_ui2.py` 為 Preview 入口，不是 production default）。測試夾具位於 `tests/fixtures/`；「產品程式不得 import／讀取夾具」為規則（R23.177），**合規證據以 #1308 與其守衛測試為準，本檔未重驗**。
- **opt-in 旗標（FACT；旗標名與預設描述取自 `app_ui2.py` 各函式說明，實際行為以程式為準）**：`UI2_LOOKUP_INPUT`（標的頁股票代號輸入，預設關）；`UI2_LOCAL_OHLCV_DIR`（本機日 K 檔目錄）與 `UI2_LOCAL_FINMIND`（本人 FinMind 帳號模式；精確 `"1"`）；`UI2_OFFICIAL_MARKET_DAY`（「大盤當日資料」單次明示按鈕，預設關、精確 `"1"`；DEC-181 本機隔離單次取數例外僅此切片）；`UI2_DIAG_ENABLE`（資料頁連線診斷，預設關）。**皆為本機／隔離用途，不構成 Cloud 交付或公開放行。**
- **已入庫的官方資料構件（FACT；依 PR 標題與 merge 狀態，細節以 PR 為準）**：TWSE 官方 OpenAPI 嚴格單次取數＋解析 L1 基礎件（#1306）與「大盤當日資料」caller（#1310）；官方 11672 FMTQIK 取得→存檔→讀取 producer／store／fact（#1314；dispatch-only、零 GET、不含 UI2 接線）；6100 PMI 官方快取 parser／store／producer／reader（#1317；無 HTTP）與其顯名 NOTICE（#1316）；OneBrain Topic Lens Contract v0＋大盤 Lens 隔離構件（#1312；零 caller）。**這些是構件入庫，不是「已接真資料」或「已可公開顯示」**；接線與公開呈現仍受各 Gate 約束。
- **資料快取現況（FACT；僅 `data_cache/metadata.json` 自述）**：`twii_ohlcv`／`finmind_inst`／`finmind_margin` 最後更新 2026-11-09；`finmind_m1m2` 2026-09-01（`fetch_outcome=NO_NEW_DATA`）；`tw_pmi` 2026-10-01（`fetch_outcome=UNDETERMINED`）。**這是檔內自述，不是現行健康證明**；DEC-185 三支 workflows 仍停用。
- **權利研究錨點（G；皆為 #1199 留言，條件式／未驗證，非法律意見，不是授權）**：TWSE OpenAPI 條款與資料集對應 c7347720820；11672／11755 排程取得與公開 repo 保存／公開呈現的條件式判定 c7416889870；6100 資源主機與自動化取得 c7427050890（國發會條款原文讀不到＝NV）；6100 頁面五項 c7417571485；M5 外資／融資官方替代路徑（無新合法路徑）c7415709791；11391 櫃買指數單日卡 c7375335966；11670 臺灣 50（含 FTSE 層，HOLD）c7374508027；央行 M1B／M2 c7377060363；20762 營益（口徑未證，不顯示）c7368144310。**各結論以原留言為準；無一為 PASS。**
- **CI 事實（FACT；`.github/workflows/pr-check.yml`）**：`slow-tests` job 仍為 `continue-on-error: true`（informational；紅燈不擋 merge，須人工核對）。
- **仍 HOLD／NOT VERIFIED（不變）**：Cloud 實際入口／部署／secrets（NOT VERIFIED）；切換與回退 R1～R4（NOT RUN）；FinMind／Yahoo 衍生值公開顯示與保存；`export_db.yml`；真持股／OAuth／Sheet／Secrets；正式 LINE；付費 AI／Provider／production caller；#1237 NAS（HOLD merge／部署）；公開 Copy 為客戶保留。
- 本段為知識摘要，**不是規範或裁示來源**；以 `docs/DECISIONS.md`、`docs/HANDOFF.md` 與 GitHub live 為準。
