# FIN-HEALTH S2 計畫（P1，待 AI2 核；本檔為計畫，不含施工）

> 狀態：**PLAN／未施工**。依據＝GPT #1199 c7574516879 Q2／Q3；派工＝AI2「P1-FH-S2 計畫先行」。baseline＝main `3c11ab60` 之後（S1 #1616／#1627 已合併）。
> 誠實揭露：以下「已實證」皆為本機讀碼／合成重現（作者自跑，未經第二組驗證）；「NV」＝需另行取證。**不觸發 MOPS／update_fundamentals 重抓，不連外。**

## 0. GPT 裁示逐條 → 本計畫切片

| GPT 裁示 | 切片 | 狀態 |
|---|---|---|
| R-1 權益缺或無法合法推算→未評估；真 0 依原公式 | S2-a | 可施工（待核） |
| R-2 每級顯示「已評估／應評估」；缺決定級必要模組→整體 N/A；不得因缺項提高評級或給換出建議 | S2-b（含 consumer 前置修正） | 可施工（待核；必要模組定義見 §3，**請 AI2 核定**） |
| Q3 FH-DIFF-MODULE-KEYCASE 先做隔離測試，待 Q2 口徑與負控合格再接預警 | S2-c（tests-only） | 可施工（待核） |
| Q2 TTM 對年度門檻、TTM OCF／TTM NI；YTD 實證成立後單季化；口徑未證／不足連續四季＝未評估；不改 100-100-10、10% 等數值 | S2-d | **阻於 YTD 實證（NV）**，見 §5 |

## 1. 全呼叫鏈（AST／grep 實證）
```
fetch_financial_statements → _fetch_financial_statements_compute   src/data/core/financial_statements_fetcher.py
  └─ fin dict（含 prev_period_data；S1 已使 capex／現金股利／固定資產／長期投資／存貨前期 = None|0|值）
analyze_financial_health(api_key="", …)   src/services/financial_health_engine.py:1403（api_key 空＝純規則）
  ├─ _no_ai_survival(:554)  _no_ai_operating(:677)  _no_ai_profitability(:740)
  ├─ _no_ai_financial_structure(:865)  _no_ai_solvency(:938)  _no_ai_advanced_diagnostic(:994)
  └─ 結果鍵為**小寫** survival_module…（見 §6）
no_ai_overall_verdict(fin_data, fh_result)   :1075   11 項 checks → valid(≠N/A) → score_pct／fail_items → grade A+/A/B+/B/C/F | N/A
```

## 2. consumer 清單（分層；UI2＝0）
| 層 | consumer（檔:行） | 取用 | 備註 |
|---|---|---|---|
| **UI2** | 無（src/ui2、app_ui2、services/ui2 import 可達集 0 命中） | — | 本線不改 UI2 |
| 生產非 UI（LINE／排程） | `src/services/dividend_station_service.py:702-707`（`scripts/push_holdings_daily.py` cron UTC22:30 ← get_station_rows） | `grade`／`score_pct`／`fail_items`→`assess_stock`→C/F＝🔴建議換出 | **主要風險面** |
| 生產非 UI（MCP） | `mcp_server/server.py:207-211` stock_health | grade 原樣回傳 | |
| 生產非 UI（compute） | `fin_trend_score.py:291-304`（快照 bootstrap）、`fin_health_diff.py`、`fin_snapshot_io.py`、`unified_verdict.fundamental_grade_to_state:66`（未知→None） | 快照／趨勢 | §6 key 大小寫盲 |
| Legacy New UI（`src/ui/views/*`） | `page_inspect.py:1310` | 體檢頁 | 不屬 DEC-019 舊 UI；本計畫不改，列為受益者 |
| 舊 UI（`src/ui/tabs|etf|pages`，DEC-019 凍結） | `tab_stock.py:1057,1471`、`tab_stock_grp.py`、`tab_stock_picker.py`、`stock_grp_sections/section_financial_health.py`、`stock_sections/section_strategy_conclusion.py`、`pages/health_inspector.py` | 同 | 不改；欄位為**純新增**，不破壞既有鍵 |

### 2.1 前置缺陷（已實證，R-2 會放大）
`dividend_station_service.py:704` 把 `grade="N/A"` 原樣傳入 `assess_stock`；而 `shared/dividend_station_thresholds.py:81` `STOCK_HEALTH_GRADES=("A+","A","B+","B","C","F")` 不含 "N/A"，`dividend_station.py:868-881` 於是把**既有 P0 Data_Gap 產生的 N/A** 判成 `miss_reason=contract_drift`，文案「財報評等「N/A」不在已知分級內（上游契約漂移,請回報）」（合成實測：mj_grade="N/A" → swap_action 即此句；mj_grade=None → no_input「財報資料不足」）。⚠ 判燈同為 ⚪、**不會**變 🔴換出，但病因標錯（程式 bug 訊號 vs 資料不足）。R-2 讓 N/A 更常出現，須先修：以 `grade=="N/A"` → 視同 None（no_input），**零新字串**（沿用既有「財報資料不足」句）。→ 併入 S2-b 為第一個 commit，紅綠成對。

## 3. R-2 必要模組清單（出處＝程式內既有規格，不自定權重）
出處：`no_ai_overall_verdict` 的 `checks`（:1103-1115，11 項）與其註解（:1135-1160，P0／P0-B：「**gate 必須設在整張表在不在**」）。現況：損益表缺／資產負債表缺 → 整體 N/A（已守衛，我合成實測：總資產=0→N/A、營收=0→N/A、OCF=0→**不 N/A**）。
**缺口＝第三張表（現金流量表）沒有同型 gate**：OCF=0 → 100-100-10 三項與盈餘含金量變 N/A → 僅少評，grade 由 B+→**A+**（合成實測：BASE 合成公司，原 B+ 的 1 個 Fail 項被吃掉）。
決定級模組（出現在 checks 者）：survival（氣長／收現／100-100-10）、profitability（毛利／本業／ROE）、financial_structure（負債／以長支長）、solvency（流動比率）、advanced_diagnostic（盈餘含金量／雙高）；operating **不在 checks，非決定級**。
選項（**請 AI2 裁**）：
- **R2-b（P1 推薦）**：沿用既有「三表 gate」原則補第三張：現金流量表整張沒回來（OCF 缺且 capex／現金股利等 CF 欄皆缺）→ 整體 N/A；另加揭露 `evaluated_count`／`applicable_count`（=11，含「金融特許」等**規格內** N/A 另計 `n_a_by_spec`），comment 顯示「已評估 n／應評估 11」。不改任何門檻／權重／評級演算法。
- R2-c：單點 N/A 也不得抬級——以「全部缺項視為 Fail 的下界級」與「現算級」比較，區間跨級→N/A。無權重但會使金融業等**規格內 N/A** 多數轉 N/A（須先排除規格內 N/A）；影響面大、需量測（NV：需 FinMind 線上抽樣，未授權）。
- R2-a（逐模組全 N/A 才 N/A）：**不建議**——抓不到 OCF=0 例子（survival 內 Cash_Ratio／DSO 仍有值）。

## 4. R-1（S2-a）實作點（`eq` 讀取 :872，判斷 :894）
- L1 `financial_statements_fetcher.py:373`（及 `_pp_equity :608`）`equity=_v(…)` 查無回 0 → 改 `_v_opt`（S1 同手法）；輸出 `股東權益(千)`＝None|0|值；`:380/385/525/610` 既有 `assets−liab` 回推（合法推算）保留且只在 equity **缺**時觸發。
- L3 `financial_structure`（:865-904）：`eq` 用 `_read` 三態；缺→先試「總資產−總負債」（兩者皆非缺）→ 仍缺 → `lt_st="N/A"`、`lt_val="N/A (股東權益缺漏)"`（新字串須過 Copy 檢視；沿用 `NA_FIELD_ABSENT` 若字義吻合，**零新字串優先**）；真 0 → 原公式不變。
- 合成基準（已實測）：eq=0 且非流動負債 1.2M、固定資產 1.5M → lt_ratio=80% Fail → grade B+→C（假 Fail）。
- 影響：只會把「缺→假 Fail」改為 N/A；**會讓部分 C→較高級（放寬方向）**，故先出前後表並由 AI2／O1 驗，非 A-6。

## 5. Q2 TTM／YTD（S2-d）——阻於實證
- 已實證（讀碼）：CF 為累計值 vs 年度門檻 `FH_CASHFLOW_RATIO_MIN_PCT=100`、`FH_CASH_REINVEST_MIN_PCT=10`；盈餘含金量＝累計 OCF÷單季 NI。
- **YTD 口徑證據現況＝NV**：repo 內**沒有**任何 FinMind `TaiwanStockCashFlowsStatement` 的真實多季快取或 fixture（grep 全 repo：僅合成測試與程式碼引用；`data_cache/fundamentals` 為 MOPS t163sb04 損益／資產負債，**無現金流量**）。故「只用既有快取離線對帳原始四季」**目前不可行**。
- 取證路徑（皆需 AI2／GPT 授權，本計畫不做）：(1) 授權 FinMind 對 ≥3 檔（含 12 月結與非 12 月結各 1）一次性取 8 季 CF，離線比對「Q2≈Q1+Q2單季？」「Q4＝全年？」判 YTD 口徑；(2) 官方文件／MOPS 財報原文比對。證據進 PR 前不算實證。
- 設計（待證後）：`Q1 原值；Q2–Q4＝同會計年度相鄰累計差；禁跨年度相減、禁不同修訂版本硬拼`；TTM＝連續四季單季和，不足連續四季→未評估；TTM NI 非正／零分母→不可判（沿用既有契約）；⛔不動 100／100／10 與其他門檻。
- **fail-closed 預設**：口徑未證前，CF 累計相關三項（Cash_Flow_Ratio／Cash_Reinvestment／Earnings_Quality）是否一律「未評估」？此為行為變更（現況照算但口徑有誤）——**請 AI2／GPT 裁：S2-d 在證據前先 fail-closed，或維持現狀直到證據**。P1 傾向 fail-closed（符合 GPT「口徑未證＝未評估」字面），並附前後表。

## 6. Q3 FH-DIFF-MODULE-KEYCASE（S2-c，tests-only）
- 已實證：`fin_health_diff._FH_MODULES`（:139-146）為大寫 `Survival_Module…`；`analyze_financial_health` 輸出小寫 `survival_module…`；`_walk_statuses`（:153）對真實輸出只看到 TopLevel 三燈，模組級指標全盲 → `diff_fin_health` 趨勢（is_breakdown／is_turnaround，`assess_stock` B3 預警）對模組級惡化無感（我先前「Q1 假惡化進 trend_verdict」的懷疑因此被推翻：不是假惡化，是根本看不到）。
- 隔離測試（**不改接線**）：(1) 特徵化：真實 fh 輸出 → `_walk_statuses` 鍵集合僅 `TopLevel`（釘住現況）；(2) 目標行為以 `xfail(strict=True)` 表達（修接線時自動轉綠要求移除 xfail）；(3) 大寫合成輸入正向對照。待 Q2 口徑＋負控合格再另派接線。

## 7. 負控與驗證矩陣（每項紅綠成對＋突變）
| 項 | 負控／突變 |
|---|---|
| 2.1 N/A→no_input | 還原 → 「契約漂移」文案測試轉紅；grade="Z"（真漂移）仍走 contract_drift（負控） |
| R-1 | eq 缺→N/A；eq 真 0→原公式；eq 缺但 assets＆liab 皆有→合法推算值；突變：`_v_opt`→`_v` 轉紅 |
| R-2b | 現金流量表整張缺→整體 N/A（現 A+ 例轉 N/A）；CF 表在、僅 capex 缺→不 N/A（S1 行為不變）；金融特許 N/A 不計入缺項；突變：移除 gate 轉紅；既有 BASE→B+ 不變 |
| 揭露欄位 | `evaluated_count`／`applicable_count` 純新增；既有鍵與型別全不變（舊 UI 不破壞） |
| Q3 | 特徵化＋xfail(strict) |
| 全域 | 前後表：14＋新增情境 grade／fail_items／換出；`tests/test_batch_z40.py`、相關 589 既有測試、全套與主線基線比對 |

## 8. 回滾與切片
- PR 切片（各自獨立可 revert，皆 Draft、QA＝O1）：**S2-b0**（2.1 N/A→no_input，小）→ **S2-a**（R-1）→ **S2-b**（R-2b＋揭露）→ **S2-c**（Q3 tests-only）→ **S2-d**（YTD／TTM，待證）。
- 回滾：每片 `git revert`；新增輸出鍵皆 additive；無資料遷移；`fin_snapshot_io` 已落地快照不受影響（舊快照缺新鍵＝既有讀法）。
- 未動：門檻、公式、權重、grade 閾值、UI 版面／文案（新增字串另走 Copy Gate）。

## 9. 待 AI2 裁示點
1. R-2 必要模組定義：R2-b（P1 推薦）／R2-c／R2-a。2. S2-d 在 YTD 證據前是否 fail-closed。3. YTD 取證授權（FinMind 一次性取樣）由誰核。4. S2-b0（N/A→no_input）可否先行獨立 PR。5. R-1 新字串 vs 沿用 `NA_FIELD_ABSENT`。
