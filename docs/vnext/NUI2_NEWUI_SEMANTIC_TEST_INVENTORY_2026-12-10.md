# NUI2-NEWUI-SEMANTIC-TEST-PORT：Legacy New UI 相關測試逐檔盤點（唯讀，2026-12-10）

> **性質**：唯讀盤點（A1 依 AI2 派工，交 C1 整合）。**未改任何測試、未改 src、未判定退場、未做 UI2 對應改寫**；不是 Removal Gate 決定。
> **範圍**：Legacy New UI＝`src/ui/views/*`（page_find／hold／inspect／market／me／target／today／why、shell_nav／shell_nav4、_market_blocks／_target_blocks／_ui_kit、risk_cap_gate）＋`src/ui_v2/*`（DEC-122/123 後的 Legacy New UI／Reuse Candidate）。Old UI（`src/ui/tabs|etf|pages|render`）不在本表。
> **基準**：origin/main 現讀（本文件所在 PR 的 base）；測試筆數＝`pytest --collect-only -m ''` 的收集數（含參數化展開）。

## 先講結論與限制（FACT／INFERENCE 分開）

- FACT：測試檔中直接 import／載入 Legacy New UI 模組者 **128 檔、17502 筆**（A 類）；以路徑字串讀原始碼者 **26 檔、1498 筆**（B 類）；僅泛掃或提及者 13 檔、1793 筆（C 類，非 Legacy 專屬，不列入移植範圍）。
- FACT：BACKLOG 寫「約 130 個語意守衛測試」；本盤點的 A 類**檔數**為 128，與該數字同量級，但**筆數遠大於 130**（含大量參數化與非語意的行為測試）。BACKLOG 的「130」疑為檔數或另一種口徑，**口徑未釐清（NV，需 C1／總管確認）**。
- FACT：UI2（`src/ui2`、`app_ui2.py`、`src/services/ui2`、`shared`）**不 import** Legacy New UI（`src/ui2/__init__.py` Architecture Gate §9 G4；本次 grep 證實）；唯一 production caller 是 `app.py`（?ui=1 新 UI 路徑，lazy import）。
- FACT：下表「類型」是以檔案內容做的**機械啟發式**（含 `AppTest`→AppTest／行為；含 `ast.parse`／`read_text`／`inspect.getsource`→原始碼掃描；其餘→單元／呼叫），**不是**人工判讀；「語意守衛」與否、能否改寫成 UI2 presentation-contract 測試，**未判定**。
- INFERENCE：實際「須先改寫並轉綠」的子集應是 A／B 類中守衛**呈現語意**（文案、位階、缺值、Risk Cap、動作用詞等）者；單純測 Legacy 版面／Streamlit 呼叫的測試可隨 Legacy 退場直接刪。此切分需逐檔人工判讀＋對 UI2 既有守衛比對，**本盤點未做**。

## 統計

| 類型（機械啟發式） | 檔數（A＋B） |
|---|---|
| 原始碼掃描 | 90 |
| AppTest/行為 | 38 |
| 單元/呼叫 | 26 |

| 目標模組（A＋B 類中被引用的檔數） | 檔數 |
|---|---|
| `views.page_hold` | 67 |
| `views.page_today` | 50 |
| `views.page_find` | 33 |
| `views.page_inspect` | 28 |
| `views.page_why` | 24 |
| `views._ui_kit` | 13 |
| `views.page_market` | 12 |
| `views._market_blocks` | 11 |
| `views._target_blocks` | 7 |
| `ui_v2.tokens` | 5 |
| `views.risk_cap_gate` | 5 |
| `views.shell_nav4` | 5 |
| `views.page_me` | 5 |
| `ui_v2.components` | 3 |
| `ui_v2.markup` | 3 |
| `ui_v2.compact` | 2 |
| `ui_v2.page_today` | 2 |
| `ui_v2.render` | 2 |
| `views.page_target` | 1 |
| `views.shell_nav` | 1 |
| `ui_v2.blocks` | 1 |
| `ui_v2.x` | 1 |
| `views.page_` | 1 |
| `views.page_does_not_exist` | 1 |

## A 類：直接 import Legacy New UI 模組（128 檔）

| # | 測試檔 | 筆數 | 類型 | 目標模組 | 同檔亦引用 UI2 | 檔頭首句 |
|---|---|---|---|---|---|---|
| 1 | `tests/test_p04_hold_v2_cards.py` | 2618 | AppTest/行為 | `views._ui_kit`, `views.page_hold`, `views.page_today` | 否 | 「💼 我的持股」23 張卡改走 v2 卡面（同找標的頁 `8f3f869`；客戶 2026-09-25 裁示 1~4 ＋ K1）的守衛。 |
| 2 | `tests/test_batch_z50.py` | 1373 | 原始碼掃描 | `views.page_hold` | 否 | 批 Z50 —— 新 UI 持股頁燈牆的健檢C 與 3-3-3：數值異常（NaN／±inf）防呆（沿用批 Z49 客戶裁示）。 |
| 3 | `tests/test_p03_inspect_v2_cards.py` | 1127 | AppTest/行為 | `views._ui_kit`, `views.page_hold`, `views.page_inspect`, `views.page_today` | 否 | 「🔬 查一檔」14 張卡改走 v2 卡面（同「💼 我的持股」頁 `57b5993`、「🔍 找標的」頁 `8f3f869`； |
| 4 | `tests/test_p05_why_v2_cards.py` | 917 | AppTest/行為 | `views._ui_kit`, `views.page_hold`, `views.page_inspect`, `views.page_today`, `views.page_why` | 否 | 「📖 憑什麼」的卡改走 v2 卡面（同「🔬 查一檔」頁、「💼 我的持股」頁 `57b5993`、 |
| 5 | `tests/test_batch_z51.py` | 761 | 原始碼掃描 | `views.page_hold` | 否 | 批 Z51 —— 235 加碼燈：輸入資料異常（NaN／±inf／轉不成數字）→ 整盞不下結論（沿用批 Z49／Z50 客戶裁示）。 |
| 6 | `tests/test_ui2_guards.py` | 685 | 原始碼掃描 | `ui_v2.compact`, `ui_v2.components`, `ui_v2.markup`, `ui_v2.tokens`, `views.page_market`, `views.page_today` | 是 | New UI2 守衛（NUI2-GUARD-REGISTRATION／NUI2-VM-BOUNDARY；Architecture Gate §9 G1～G5、G9）。 |
| 7 | `tests/test_nfa_nonfinite_gray.py` | 588 | 單元/呼叫 | `views.page_today` | 否 | tests/test_nfa_nonfinite_gray.py — 批 NF-a：非有限值（NaN / ±inf）一律灰燈。 |
| 8 | `tests/test_batch_z4.py` | 505 | AppTest/行為 | `views.page_today`, `views.page_why` | 否 | 批 Z4（2026-10-05）—— R9 ＋ D4-n2 釘子。 |
| 9 | `tests/test_batch_z6.py` | 335 | 單元/呼叫 | `views.page_today` | 否 | 批 Z6（2026-10-05）—— C7-n9 ＋ Z3-n10 ＋ Z4-n1 釘子（基底 origin/main `84c1ca4`）。 |
| 10 | `tests/test_sec_r12_r11_prose_scrub.py` | 313 | AppTest/行為 | `views.page_why` | 否 | SEC-r12／SEC-r11（2026-09-28）：問答散文走「散文版」清洗；v1 🧬 AI 問答頁籤補齊清洗。 |
| 11 | `tests/ui_v2/test_compact.py` | 287 | 原始碼掃描 | `ui_v2.compact`, `views._market_blocks`, `views._target_blocks`, `views.page_find` | 否 | Phase 3 步驟 1：`src/ui_v2/compact.py` 守衛。 |
| 12 | `tests/test_p02_find_v2_cards.py` | 260 | 原始碼掃描 | `views.page_find`, `views.page_today` | 否 | 「🔍 找標的」4 張卡改走 v2 卡面（客戶 2026-09-25 裁示 1~4）的守衛。 |
| 13 | `tests/test_batch_z53.py` | 251 | 原始碼掃描 | `views.page_hold`, `views.page_inspect` | 否 | 批 Z53 —— 新 UI 三處資料異常（沿用批 Z49 客戶裁示 B）。 |
| 14 | `tests/test_v2_silent_fail_b11_hold_misc.py` | 247 | 原始碼掃描 | `views.page_hold` | 否 | 批次 11：「💼 我的持股」四件雜項（Q1-r2 ／ Q1-r3 ／ Q1-r5 ／ Q2-r1）。 |
| 15 | `tests/test_p04_hold_view.py` | 245 | AppTest/行為 | `views._ui_kit`, `views.page_hold` | 否 | tests/test_p04_hold_view.py — 頁 4 守衛（IA v2「💼 我的持股」）。 |
| 16 | `tests/test_batch_z49.py` | 232 | 原始碼掃描 | `views.page_hold`, `views.page_inspect` | 否 | 批 Z49 —— 數值資料異常（NaN／±inf／轉不成數字）的同一批防呆（客戶 2026-10-13 裁示 B）。 |
| 17 | `tests/test_batch_z52.py` | 199 | 原始碼掃描 | `views.page_hold` | 否 | 批 Z52 —— 新 UI 持股頁：VIX 卡與 ⑦ AI 輸入的資料異常（沿用批 Z49 客戶裁示 B）。 |
| 18 | `tests/ui_v2/test_markup.py` | 185 | AppTest/行為 | `ui_v2.markup`, `ui_v2.tokens` | 否 | WRT 渲染層測試組｜test-first 契約 D：純字串標記層（`src/ui_v2/markup.py`） |
| 19 | `tests/test_batch_z36.py` | 183 | 原始碼掃描 | `views.page_hold` | 否 | 批 Z36 —— 客戶 2026-10-10 裁示 Q-z18＝A、Q-z19＝A、Q-z20＝A（基底 origin/main `0ef68f93`）。 |
| 20 | `tests/test_p01_macro_refresh.py` | 172 | AppTest/行為 | `views.page_today` | 否 | tests/test_p01_macro_refresh.py — T3-1「頁1 原地重抓」的守衛（2026-09-09）。 |
| 21 | `tests/ui_v2/test_today_page.py` | 169 | 單元/呼叫 | `ui_v2.components`, `ui_v2.page_today`, `ui_v2.tokens`, `views._ui_kit` | 否 | WT 測試組｜test-first 契約 C：「🚦 今天」頁（`src/ui_v2/page_today.py`） |
| 22 | `tests/test_lamp_direction.py` | 164 | 原始碼掃描 | `views.page_today` | 否 | 燈卡「變化方向」列（2026-09-24）。 |
| 23 | `tests/ui_v2/test_tokens.py` | 160 | 單元/呼叫 | `ui_v2.tokens` | 否 | WT 測試組｜test-first 契約 A：設計 token（`src/ui_v2/tokens.py`） |
| 24 | `tests/test_batch_z60.py` | 155 | 原始碼掃描 | `views.page_today` | 否 | 批 Z60（2026-10-14）—— RA-1：新 UI 平行路徑自己組 `warroom_summary`（舊檔零改動、計算零複製）。 |
| 25 | `tests/test_p05_why_view.py` | 153 | AppTest/行為 | `views._ui_kit`, `views.page_why` | 否 | tests/test_p05_why_view.py — FE-14 的頁 5 守衛（IA v2「📖 憑什麼」）。 |
| 26 | `tests/test_batch_c21.py` | 144 | 原始碼掃描 | `views.page_hold`, `views.page_today`, `views.page_why`, `views.risk_cap_gate` | 否 | AUD-C21 ＋ PQ-C6-3 —— 新 UI 自己的系統風險上限快照檔 ＋ 卡面資料完整性揭露（客戶 2026-10-16 裁示）。 |
| 27 | `tests/test_p03_inspect_view.py` | 143 | AppTest/行為 | `views._ui_kit`, `views.page_find`, `views.page_inspect`, `views.page_today` | 否 | tests/test_p03_inspect_view.py — FE-10 的頁 3 守衛（IA v2「🔬 查一檔」）。 |
| 28 | `tests/test_v2_silent_fail_b5_why.py` | 137 | 原始碼掃描 | `views.page_why` | 否 | 批次 5：「📖 憑什麼」AI 問答卡 `why.qa` —— 「回覆被擋／格式壞掉」與「模型真的沒話說」必須分得開。 |
| 29 | `tests/test_v2_sec2_scrub_pages.py` | 134 | 原始碼掃描 | `views.page_find`, `views.page_inspect`, `views.page_today`, `views.page_why` | 否 | SEC-2：今天／找標的／查一檔／憑什麼 四頁，把例外原文畫上畫面的出口一律先過 `scrub_secrets`。 |
| 30 | `tests/test_v2_silent_fail_b5_find.py` | 130 | 原始碼掃描 | `views.page_find` | 否 | 批次 5（2026-09-26）：「🔎 找標的」選股結果卡 —— 取數失敗不得再被畫成「選股已完成、0 檔」。 |
| 31 | `tests/test_d3e_mrev_fail_cache.py` | 129 | 原始碼掃描 | `views.page_find` | 否 | 批 D3e（2026-09-28）：月營收抓取鏈的失敗快取（CLAUDE.md §1.A-3「只快取成功結果；失敗時退避，不連續轟炸來源」）。 |
| 32 | `tests/test_sec_s3_0928.py` | 127 | 原始碼掃描 | `views.page_why` | 否 | SEC 批次 S3（2026-09-28）：S2-f3 ／ S2-f2（a）（b）（c）＋ 批 S QA 意見 N1／N2／N5。 |
| 33 | `tests/test_batch_z56.py` | 124 | AppTest/行為 | `views.page_why` | 否 | 批 Z56 —— 新 UI「📖 憑什麼」兩項（客戶 2026-10-13 裁示 B：數值資料異常 → 不下結論）。 |
| 34 | `tests/test_batch_z58.py` | 120 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | 批 Z58：三項修正錯誤（客戶 2026-10-13 裁示 B 的延伸；正常路徑逐字不變）。 |
| 35 | `tests/test_financial_health_missing_data.py` | 112 | 單元/呼叫 | `views.page_inspect` | 否 | P0 回歸守衛：**半份財報不得產出結論**（CLAUDE.md §1 Fail Loud, Never Fake）。 |
| 36 | `tests/test_v2_silent_fail_b6_inspect.py` | 110 | 原始碼掃描 | `views.page_inspect` | 否 | 批次 6：「🔬 查一檔」—— 抓取失敗 ≠ 真的沒有（客戶 2026-09-26：本批放行「失敗被當成沒結果」的所有卡）。 |
| 37 | `tests/test_batch_z39.py` | 109 | AppTest/行為 | `views.page_find` | 否 | 批 Z39：板塊資金泡泡圖缺值不再補 0、TPEx 診斷與「目前僅含上市資料」資料驅動提示。 |
| 38 | `tests/test_vn1_b2_silent_reauth.py` | 108 | AppTest/行為 | `views.page_hold` | 否 | vNext 1.0-B2 迴歸:重新整理後靜默恢復 Google 登入(prompt=none,不保存任何 Google 憑證;DEC-062 Q2)。 |
| 39 | `tests/test_uit_target_page.py` | 96 | AppTest/行為 | `views._target_blocks`, `views.page_find`, `views.page_inspect`, `views.page_target`, `views.shell_nav4` | 否 | tests/test_uit_target_page.py — UI-T（🎯 標的單一頁，2026-10-29）守衛。 |
| 40 | `tests/test_dec074_breadth_gate.py` | 91 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | DEC-074 B／DEC-075 批 A（客戶 2026-10-23）—— 代理廣度不計分、健康分／位階未評估、MA200 不以現價頂替。 |
| 41 | `tests/test_p4_1_market_first_screen.py` | 88 | AppTest/行為 | `views._market_blocks`, `views._ui_kit`, `views.page_market`, `views.page_today` | 否 | tests/test_p4_1_market_first_screen.py — Phase 4 P4-1：📊 市場頁第一屏（客戶 DEC-117 已核准線框）。 |
| 42 | `tests/test_issue1140_price_asof_safety.py` | 85 | 單元/呼叫 | `views._market_blocks` | 是 | tests/test_issue1140_price_asof_safety.py — Issue #1140 章節 C：兩項獨立安全修復的回歸防護。 |
| 43 | `tests/test_batch_z48.py` | 83 | 原始碼掃描 | `views.page_hold`, `views.page_inspect` | 否 | 批 Z48 —— 新 UI 持股頁 VaR 卡：歷史收盤價含 0／負值／NaN／±inf ⇒ **整張不計算**。 |
| 44 | `tests/test_d3c_backoff_d2f5.py` | 83 | 原始碼掃描 | `views.page_find` | 否 | 資料層修錯 D2-f5（2026-09-28，CLAUDE.md §1.A-3「只快取成功結果；失敗時退避，不連續轟炸來源」）。 |
| 45 | `tests/ui_v2/test_components.py` | 82 | 原始碼掃描 | `ui_v2.components`, `views._ui_kit` | 否 | WT 測試組｜test-first 契約 B：元件（`src/ui_v2/components.py`） |
| 46 | `tests/test_page_market.py` | 80 | AppTest/行為 | `views._market_blocks`, `views.page_market`, `views.page_today`, `views.page_why`, `views.risk_cap_gate` | 否 | tests/test_page_market.py — 「📊 大盤」頁（`src/ui/views/page_market.py`）守衛。 |
| 47 | `tests/test_dh_regime_nowarroom.py` | 77 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | DH-REGIME-NOWARROOM（2026-10-23，PR #910）—— warroom **不存在**時位階不得退 `macro_state.json` 規則引擎位階。 |
| 48 | `tests/test_p01_today_view.py` | 76 | AppTest/行為 | `views._ui_kit`, `views.page_today` | 否 | tests/test_p01_today_view.py — FE-4 修復組的**回歸釘子**（IA v2 第 1 頁 view）。 |
| 49 | `tests/test_b2_consumer_consistency.py` | 74 | 單元/呼叫 | `views._market_blocks` | 否 | tests/test_b2_consumer_consistency.py — D3 B2（DEC-148）空抓取三態：消費端一致性。 |
| 50 | `tests/test_market_blocks.py` | 73 | 原始碼掃描 | `views._market_blocks` | 否 | tests/test_market_blocks.py — UI-M：`src/ui/views/_market_blocks.py` 的純函式與結構守衛。 |
| 51 | `tests/ui_v2/test_lamp_card_fold.py` | 71 | 單元/呼叫 | `views.page_today` | 否 | 16 盞燈卡（`detail.*`）的「▸ 詳細」摺疊區（客戶 2026-09-25 核可線框）。 |
| 52 | `tests/test_batch_z65.py` | 70 | 原始碼掃描 | `views.page_hold`, `views.page_today`, `views.risk_cap_gate` | 否 | 批 Z65 — F5：新 UI「🚀 更新今日戰情」自動計算系統風險上限並寫入 `macro_state.json`。 |
| 53 | `tests/test_p02_find_view.py` | 69 | AppTest/行為 | `views._ui_kit`, `views.page_find`, `views.page_today` | 否 | tests/test_p02_find_view.py — FE-9 的**第一支**頁 2 守衛（IA v2「🔍 找標的」）。 |
| 54 | `tests/test_p2_step1_shared_optional_params.py` | 69 | AppTest/行為 | `ui_v2.markup`, `views._ui_kit` | 否 | Phase 2 步驟 1 守衛：共用層「可選參數」——預設輸出逐 byte 不變，新參數行為受測。 |
| 55 | `tests/test_v2_silent_fail_b7_binding.py` | 69 | 原始碼掃描 | `views.page_hold`, `views.page_me`, `views.page_today` | 否 | 批次 7：「💼 我的持股」綁定狀態 —— 「讀失敗」不得畫成「你還沒有綁定持股 Sheet」（灰「有效的結果」）。 |
| 56 | `tests/test_v2_silent_fail_b9_deep.py` | 68 | 原始碼掃描 | `views.page_hold` | 否 | Q3：「💼 我的持股」⑥ 深度分析三格 —— 壓力測試 `hold.deep.stress`／VaR `hold.deep.var`／ |
| 57 | `tests/test_p4_2_market_charts.py` | 66 | AppTest/行為 | `views._market_blocks`, `views.page_market`, `views.page_today` | 否 | tests/test_p4_2_market_charts.py — Phase 4 P4-2：📊 市場頁圖區（客戶 DEC-117 Q4=P-B／Q3=A／Q8a 已核准線框）。 |
| 58 | `tests/test_batch_z66b.py` | 65 | 原始碼掃描 | `views.page_hold`, `views.page_today`, `views.page_why`, `views.risk_cap_gate` | 否 | 批 Z66b —— 系統風險上限 Q1：Required Core 閘門 ＋ 新 UI 只認有效快照（客戶 2026-10-16 裁示）。 |
| 59 | `tests/test_v2_silent_fail_b2.py` | 65 | 原始碼掃描 | `views.page_hold` | 否 | 批次 2：「💼 我的持股」換股卡 `hold.switch` —— 「取數失敗」與「真的沒有建議」必須分得開。 |
| 60 | `tests/test_uia_01_02_07_data_state.py` | 64 | 原始碼掃描 | `views.page_today`, `views.page_why` | 否 | UIA-01 / UIA-02 / UIA-07 —— 三個 P0 資料狀態正確性修正的回歸測試（2026-10-18）。 |
| 61 | `tests/test_page_me.py` | 62 | AppTest/行為 | `views.page_me` | 否 | 👤 我的 P1（DEC-083）—— L5 `src/ui/views/page_me.py`。 |
| 62 | `tests/test_me_p1_deadends.py` | 61 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | 👤 我的 P1（DEC-083 D 段）—— 新版頁面的 dead-end 指路、Q7 選定在 💼／🔍 的落點、導航掛載。 |
| 63 | `tests/test_p5_1_target_industry.py` | 56 | AppTest/行為 | `views._target_blocks`, `views.page_find` | 否 | tests/test_p5_1_target_industry.py — Phase 5 PR1（🎯 標的頁第一區「產業機會」Primary）守衛。 |
| 64 | `tests/test_v2_card_blank_line_guard.py` | 56 | 單元/呼叫 | `views._ui_kit`, `views.page_find`, `views.page_hold`, `views.page_inspect`, `views.page_today`, `views.page_why` | 否 | v2 卡面「空白行」守衛（2026-09-26，獨立 QA 抓到、實跑重現）。 |
| 65 | `tests/test_batch_z54.py` | 54 | AppTest/行為 | `views.page_hold`, `views.page_today`, `views.page_why` | 否 | 批 Z54：新 UI 三張「⛔ 未接線」卡接上真實資料的守衛。 |
| 66 | `tests/test_system_action_aggregator_contract.py` | 52 | 原始碼掃描 | `views.risk_cap_gate` | 否 | System Action Aggregator：L0 契約欄位／frozen／輸入驗證＋A-T1 純度（M-A2；Architecture Gate §4.6）。 |
| 67 | `tests/test_batch_z46.py` | 51 | 原始碼掃描 | `views.page_hold`, `views.page_inspect` | 否 | 批 Z46 —— 新 UI `src/ui/views/page_inspect.py::_num` 擋非有限值（NaN／±inf）。 |
| 68 | `tests/test_d4_wording.py` | 51 | 原始碼掃描 | `views.page_inspect`, `views.page_why` | 否 | 批 D4（客戶 2026-10-02 審核字句擬稿 `wording_draft_d4_final.md`）—— 逐字守衛。 |
| 69 | `tests/test_p01_today_summary_risk.py` | 51 | AppTest/行為 | `ui_v2.page_today`, `views.page_today` | 否 | 葉1 ③ 三欄摘要「風險」格接上指標危險度（2026-09-26）。 |
| 70 | `tests/test_v2_why_sa2f12_unknown_status_scrub.py` | 50 | 單元/呼叫 | `views.page_why` | 否 | SA2-f12（2026-10-01）：「📖 憑什麼」葉2 來源卡的 unknown-status 分支，`Note.now` 裡的狀態字面值須先洗 glyph。 |
| 71 | `tests/test_lamp_foreign_net_wiring.py` | 49 | 原始碼掃描 | `views.page_market`, `views.page_today` | 否 | `foreign_net`（外資現貨淨買賣）燈接線守衛（2026-09-27）。 |
| 72 | `tests/test_xv_asof.py` | 48 | 單元/呼叫 | `views.page_hold`, `views.page_inspect` | 否 | XV-ASOF：價格旁的「資料時間＋來源」（客戶 2026-10-28 確認線框 Q1＝A、Q2＝A、Q3＝A，DEC-102）。 |
| 73 | `tests/test_sec_s2_scrub_gaps.py` | 47 | 原始碼掃描 | `views.page_why` | 否 | SEC 批次 S2（2026-09-27）：SEC-r1 / SEC-r2-f1 / SEC-r10 / SEC-r7-f1。 |
| 74 | `tests/test_xv_h3_fx_not_summed.py` | 46 | 單元/呼叫 | `views.page_hold` | 否 | XV-H3（客戶 2026-10-28 裁示 A）：外幣資產不得直接與 TWD 加總。 |
| 75 | `tests/test_batch_z59.py` | 45 | 原始碼掃描 | `views.page_today` | 否 | 批 Z59：① markdown-it-py 補進依賴（客戶 Q-z33＝A）② 「🚦 今天」狀態列「交易日」格接線（Q-z31）。 |
| 76 | `tests/test_uit_target_page_qa.py` | 45 | AppTest/行為 | `views._target_blocks`, `views.page_find`, `views.page_inspect` | 否 | tests/test_uit_target_page_qa.py — UI-T 三組獨立 QA 回修（2026-10-29）的守衛。 |
| 77 | `tests/test_v2_silent_fail_b5_vix.py` | 44 | 原始碼掃描 | `views.page_hold` | 否 | 批次 5：「💼 我的持股」VIX 卡 `hold.vix` —— 「抓不到」不得畫成灰卡「這是一個有效的結果」。 |
| 78 | `tests/test_batch_z55.py` | 42 | AppTest/行為 | `views.page_hold`, `views.page_inspect`, `views.page_why` | 否 | 批 Z55：「📖 憑什麼」六因子卡接線（L0 配分 SSOT）＋ 兩張卡過期理由更正 ＋ 三句冒稱線框的 fact 刪除。 |
| 79 | `tests/test_nav1_shell_nav4.py` | 42 | AppTest/行為 | `ui_v2.tokens`, `views.shell_nav4` | 否 | tests/test_nav1_shell_nav4.py — NAV-1 L5 `src/ui/views/shell_nav4.py` 守衛（fast lane）。 |
| 80 | `tests/test_v2_sa2f2_data_health_pointers.py` | 41 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_inspect` | 否 | SA-r2-f2（2026-09-27）：v2 頁的「去哪補」⛔ 不得指向資料體檢看**不到**的鏈。 |
| 81 | `tests/test_ia_nav_shell.py` | 40 | AppTest/行為 | `views.page_hold`, `views.shell_nav` | 否 | tests/test_ia_nav_shell.py — D2 導覽殼（DEC-089 G1＝C／DEC-090 形式 (b)）的守衛。 |
| 82 | `tests/test_sec_r_batch_p4.py` | 40 | 單元/呼叫 | `views.page_today`, `views.page_why` | 否 | SEC-r 批次 P4（2026-09-27）：SEC-r2 / SEC-r3 / SEC-r7 / SEC-r9。 |
| 83 | `tests/test_batch_z57.py` | 38 | 原始碼掃描 | `views.page_why` | 否 | 批 Z57 —— 批 Z56（#843）獨立 QA 三條低嚴重度觀察的內部自修（修正錯誤，非改設計）。 |
| 84 | `tests/test_v2_silent_fail_b8_alloc.py` | 38 | 原始碼掃描 | `views.page_hold` | 否 | Q2：「💼 我的持股」⑤ 80/20 `hold.alloc_split` ＋ ⑥ 核心／衛星 `hold.deep.core_satellite` |
| 85 | `tests/test_xv_h1ext_missing_not_hold.py` | 37 | 單元/呼叫 | `views.page_hold` | 否 | XV-H1-EXT（客戶 2026-10-28 裁示 A）：missing ≠ HOLD；unavailable ≠ safe。 |
| 86 | `tests/test_p5_3_target_single.py` | 36 | 原始碼掃描 | `views._target_blocks`, `views.page_find`, `views.page_inspect` | 否 | tests/test_p5_3_target_single.py — Phase 5 PR3（🎯 標的頁第三區「單一股票」）守衛。 |
| 87 | `tests/test_batch_z47.py` | 34 | 原始碼掃描 | `views.page_inspect` | 否 | 批 Z47 —— 新 UI 查一檔頁「籌碼」卡擋非有限值（NaN／±inf）。 |
| 88 | `tests/test_nav1_default_mode_text.py` | 33 | AppTest/行為 | `views.page_hold`, `views.page_market`, `views.page_me`, `views.shell_nav4` | 否 | tests/test_nav1_default_mode_text.py — NAV-1 回修（QA MAJOR-1）：預設（新四頁）模式的**頁內文字**不得含死路／legacy |
| 89 | `tests/test_p5_2_target_candidates.py` | 33 | 原始碼掃描 | `views._target_blocks`, `views.page_find` | 否 | tests/test_p5_2_target_candidates.py — Phase 5 PR2（🎯 標的頁第二區「候選標的」）守衛。 |
| 90 | `tests/test_v2_silent_fail_b13_q5r2.py` | 32 | 單元/呼叫 | `views.page_inspect` | 否 | Q5-r2（2026-09-27）：「🔬 查一檔」殘項 —— 抓取失敗 ≠ 真的沒有（Q5 #703 的延續）。 |
| 91 | `tests/test_v2_silent_fail_b3.py` | 32 | 原始碼掃描 | `views.page_hold` | 否 | 批次 3：「💼 我的持股」配息卡 `hold.deep.dividend_cash` —— 「抓不到配息」與「真的沒配息」必須分得開。 |
| 92 | `tests/test_v2_sa2f7_clean_reason.py` | 31 | AppTest/行為 | `views.page_why` | 否 | SA2-f7／SA2-f8（2026-09-29）：「📖 憑什麼」頁 `_clean_reason()` 洗掉狀態符號後的揭露句 ⛔ 不得再指向「下方對照表」。 |
| 93 | `tests/test_v2_silent_fail_b10_sheet.py` | 27 | 原始碼掃描 | `views.page_hold` | 否 | Q4：「💼 我的持股」`EMPTY_SHEET_NOW`「Sheet 綁好了，但裡面還沒有任何一列持股」—— |
| 94 | `tests/ui_v2/test_block_registry.py` | 26 | 單元/呼叫 | `ui_v2.blocks` | 否 | `src/ui_v2/blocks.py` —— 「依 block 查密度階」登記處（客戶 2026-09-25 裁示 1）。 |
| 95 | `tests/test_qa4_s1_breadth_copy.py` | 25 | 原始碼掃描 | `views.page_hold`, `views.page_today` | 否 | QA-4 S-1（2026-10-23）：「缺真實市場廣度 ⇒ 未評估」的新 UI 文案，在兩種情境各講屬實的那一句。 |
| 96 | `tests/test_sheet_safety_qa_fixes.py` | 25 | AppTest/行為 | `views.page_hold` | 否 | Sheet Safety 批 QA 回修（PR #926 兩組獨立 QA，2026-10-25）。 |
| 97 | `tests/test_uim_market_page.py` | 24 | AppTest/行為 | `views._market_blocks`, `views.page_market`, `views.page_today` | 否 | tests/test_uim_market_page.py — UI-M：📊 市場頁整頁（AppTest）＋與 UI-M 之前（d0482441）的保留區塊 parity。 |
| 98 | `tests/test_v2_batch_w_0928.py` | 23 | 原始碼掃描 | `views.page_hold`, `views.page_today` | 否 | 批 W（2026-09-28）持股頁／今天頁文字指引修正的守衛：H1-f1／H1-f3／H1-f4／SA2-f1。 |
| 99 | `tests/test_v2_silent_fail_b4.py` | 23 | 原始碼掃描 | `views.page_hold` | 否 | 批次 4：「💼 我的持股」衛星停利卡 `hold.take_profit` —— 「現價抓不到」與「沒達停利」必須分得開。 |
| 100 | `tests/test_d1_sector_flow_observation_date.py` | 21 | 原始碼掃描 | `views._target_blocks`, `views.page_find` | 否 | tests/test_d1_sector_flow_observation_date.py — D1(客戶 2026-11-08 核准,DEC-148): |
| 101 | `tests/test_v2_hold_p1a.py` | 21 | 單元/呼叫 | `views.page_hold` | 否 | 「💼 我的持股」P1a 四項守衛（Q1-r4／Q3-r6／Q4-r2／SEC-r4①）。 |
| 102 | `tests/test_v2_hold_p1c.py` | 21 | 原始碼掃描 | `views.page_hold` | 否 | 批 P1c：持股頁兩條「失敗被讀成沒結果」—— B6-r4、Q3-r3。 |
| 103 | `tests/test_v2_silent_fail_b12_b6.py` | 20 | 原始碼掃描 | `views.page_find`, `views.page_hold` | 否 | B6 總括列：「標記矛盾」逐卡修上游 —— 失敗不得畫成「沒結果」。 |
| 104 | `tests/test_v2_batch_h2_0928.py` | 18 | 原始碼掃描 | `views.page_hold` | 否 | 批 H2（2026-09-28）v1「💼 我的持股戰情室」文字指引修正的守衛：H1-f5／H1-f6／H1-f7。 |
| 105 | `tests/test_b7c_m1b_proxy_mark.py` | 17 | 原始碼掃描 | `views.page_today` | 否 | tests/test_b7c_m1b_proxy_mark.py — B7c：v2 今天頁 m1b 燈在「退到代理層」時要標明。 |
| 106 | `tests/test_v2_find_inspect_p23.py` | 17 | 原始碼掃描 | `views.page_find`, `views.page_inspect` | 否 | 找標的／查一檔四處小修（E3-r2、E3-r3、SA-r2、SA-r5②）—— 只刪不加（K1）。 |
| 107 | `tests/test_sheet_safety_l3_binding.py` | 16 | 單元/呼叫 | `views.page_hold` | 否 | Sheet Safety 批 B1（DEC-083）— L3 `portfolio_binding_service` / `holdings_service` 的嚴格讀取。 |
| 108 | `tests/test_v2_silent_fail_b1.py` | 16 | 原始碼掃描 | `views.page_find`, `views.page_hold` | 否 | 批次 1：「取數失敗」與「結果真的是 0」必須分得開（客戶 2026-09-26 裁示）。 |
| 109 | `tests/test_v2_valid_empty_registry.py` | 15 | 單元/呼叫 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | #11「▨ 無資料」登記處的守衛（客戶 2026-09-26 新增徽章 #11）。 |
| 110 | `tests/test_p04_hold_allocation_ssot_claim.py` | 14 | 原始碼掃描 | `views.page_hold` | 否 | tests/test_p04_hold_allocation_ssot_claim.py — 頁 4 的「持股水位 SSOT」宣稱守衛。 |
| 111 | `tests/test_v2_batch_h3_1001.py` | 14 | 原始碼掃描 | `views.page_hold` | 否 | 批 H3（2026-10-01）持股戰情室「算不出來」歸因修正的守衛：H1-f8／H1-f9／H1-f10。 |
| 112 | `tests/test_v2_easy3_fake_stuck.py` | 12 | 單元/呼叫 | `views.page_find`, `views.page_hold` | 否 | 三處「假卡住／假說明」文案（B9 ⑤、B9 ⑧、Q4-r1）—— 只刪不加（K1）。 |
| 113 | `tests/test_v2_b9f_half_pe_wording.py` | 11 | 單元/呼叫 | `views.page_find` | 否 | 批 B9f（B9 ⑨-f1，2026-10-01）：估值只少上市或上櫃半邊時，facts 那一列純刪 |
| 114 | `tests/test_v2_hold_p1a_f.py` | 11 | 單元/呼叫 | `views.page_hold` | 否 | 「💼 我的持股」P1a 後續三項守衛（Q1-r4-f1／P1a-f1／P1a-f2／P1a-f3）。 |
| 115 | `tests/test_p4_4_market_exposed_text.py` | 10 | AppTest/行為 | `views._market_blocks`, `views.page_market`, `views.page_today` | 否 | tests/test_p4_4_market_exposed_text.py — Phase 4 P4-4（📊 市場頁，內部小修批）：外露層句長守衛＋Primary 圖高現況釘死。 |
| 116 | `tests/test_v2_client_words_0927.py` | 10 | 單元/呼叫 | `views.page_find`, `views.page_hold`, `views.page_inspect` | 否 | 客戶 2026-09-27 逐字提供的四句（B9 ⑪／Q2-r3／SA-r3／E3-r1）。 |
| 117 | `tests/test_v2_words_reuse_b9_b6.py` | 10 | 單元/呼叫 | `views.page_find` | 否 | 客戶 2026-09-27 裁示「補字 8：套現有字樣照做」—— B9 ⑨（D11）與 B6-r1。 |
| 118 | `tests/test_v2_batch_w3_wf2.py` | 8 | 原始碼掃描 | `views.page_inspect` | 否 | 批 W3：W-f2 —— 查一檔估值灰卡「無股價**且**無配息源」時 why／where 指向一致。 |
| 119 | `tests/test_v2_why_sa2f13_none_reason.py` | 8 | 單元/呼叫 | `views.page_find`, `views.page_hold`, `views.page_inspect`, `views.page_today`, `views.page_why` | 否 | SA2-f13（2026-10-01）：`None` 不得被印成字面「None」。 |
| 120 | `tests/test_boot_import_smoke.py` | 7 | AppTest/行為 | `views.shell_nav4` | 否 | tests/test_boot_import_smoke.py — production boot/import smoke（NEWUI-STAGE-D2-BOOT-INCIDEN |
| 121 | `tests/test_v2_batch_p1_1001.py` | 7 | 原始碼掃描 | `views.page_hold` | 否 | 批 P1（2026-10-01）持股戰情室文字與測試缺口的守衛：H1-f11／H1-f12／H1-f14。 |
| 122 | `tests/test_v2_sa2f4_spec_flag_where.py` | 7 | AppTest/行為 | `views.page_why` | 否 | SA2-f4（2026-09-28）：「📖 憑什麼」頁 L0 規格標記卡的「去哪補」⛔ 不得再指向「下方的門檻對照表」。 |
| 123 | `tests/test_v2_sa5_source_label.py` | 6 | 原始碼掃描 | `views.page_today`, `views.page_why` | 否 | 批 SA5（B5-f1）：📖 憑什麼頁「值從哪來」對 `DangerSpec.source` 是**欄名錯** —— 那一欄實為**門檻出處**。 |
| 124 | `tests/test_xv_complete_data_parity.py` | 5 | 原始碼掃描 | `views.page_hold` | 否 | 複驗 C：資料完整情境下，戰情表列、⑦ AI prompt、LINE 正文、① 巡航句與 `f3d77703`（本批開工前）**逐字相同**。 |
| 125 | `tests/test_xview_v5_batch_stock_failed.py` | 5 | 單元/呼叫 | `views.page_inspect` | 否 | xview V5：🔬 葉2 批次表 —— 個股「日線抓取失敗」與「查無資料」不得同顯示「—」。 |
| 126 | `tests/test_v2_batch_sd.py` | 4 | 原始碼掃描 | `views.page_inspect` | 否 | 批 SD（2026-10-01）：畫面字樣的純刪（K1：只刪不改，剩下的句子原文一字未動）。 |
| 127 | `tests/ui_v2/test_render.py` | 4 | AppTest/行為 | `ui_v2.render` | 否 | WRT 渲染層測試組｜test-first 契約 E：Streamlit 渲染層（`src/ui_v2/render.py`） |
| 128 | `tests/ui_v2/test_today_fold_no_truncate.py` | 2 | 原始碼掃描 | `views.page_today` | 否 | SA2-f14（2026-10-01）：今天頁 16 張燈卡「▸ 詳細」摺疊區 ⛔ 不截斷（`fold_truncate=False`）， |

## B 類：以路徑字串讀 Legacy 原始碼（26 檔）

| # | 測試檔 | 筆數 | 類型 | 目標模組 | 同檔亦引用 UI2 | 檔頭首句 |
|---|---|---|---|---|---|---|
| 1 | `tests/test_batch_z62.py` | 444 | 原始碼掃描 | `views.page_today` | 否 | 批 Z62 — freshness F2：輸入補上可追溯日期 ＋ L2 純抽取器（⛔ 仍不接線）。 |
| 2 | `tests/test_ui2_batch3.py` | 305 | AppTest/行為 | — | 是 | New UI2 Batch 3（presentation）：📊 今日結論＋今日主要風險、🎯 雙模式＋搜尋＋查一檔 FAKE、👤 帳戶 skeleton。 |
| 3 | `tests/test_sector_flow_fact_service.py` | 149 | 原始碼掃描 | — | 是 | tests/test_sector_flow_fact_service.py — 板塊事實(唯讀 L3)單元測試(Issue #1140 §B／G-3／G-10). |
| 4 | `tests/test_margin_fact_service.py` | 101 | 原始碼掃描 | `ui_v2.x` | 是 | tests/test_margin_fact_service.py — 融資事實 L3 唯讀層（Issue #1140 §B）。 |
| 5 | `tests/test_official_twse_freshness.py` | 86 | 原始碼掃描 | — | 是 | tests/test_official_twse_freshness.py — L3 `official_twse_freshness`（官方 FMTQIK 快取事實的新鮮度判定） |
| 6 | `tests/test_c2a_risk_cap_shadow.py` | 70 | 原始碼掃描 | `views.page_hold` | 否 | C2a-2（DEC-080，客戶 2026-10-24）—— Risk Cap 寫檔分支附加 `input_provenance_shadow` 觀測欄（⛔ 零投資輸出變更）。 |
| 7 | `tests/test_ui2_ux_cold_copy_dec208.py` | 66 | AppTest/行為 | — | 是 | tests/test_ui2_ux_cold_copy_dec208.py — DEC-208：disabled 更新／搜尋的「誘導字樣」回歸守衛（UX-1 非凍結部分＋UX-2  |
| 8 | `tests/test_no_fake_loader_references_s4.py` | 65 | 原始碼掃描 | `views.page_today` | 是 | 【No-Fake S4-c】產品程式的「動態載入原語」與「指向 tests 目錄的路徑構造」守衛（補 `test_no_fake_in_product.py` 的盲區）。 |
| 9 | `tests/test_nav1_ia_nav4.py` | 43 | 原始碼掃描 | `views.page_hold`, `views.page_market`, `views.page_me`, `views.shell_nav4` | 否 | tests/test_nav1_ia_nav4.py — NAV-1 L0 `shared/ia_nav4.py` 守衛（fast lane；純函式，不跑 Streamlit）。 |
| 10 | `tests/test_no_fake_in_product.py` | 42 | 原始碼掃描 | `views.page_today` | 是 | 【No-Fake 產品隔離守衛】產品程式（`src/**`、`shared/**`、`scripts/**`、`infra/**`、`mcp_server/**`、`app.py` |
| 11 | `tests/test_p0x_view_mount_claims.py` | 34 | 原始碼掃描 | `views.page_`, `views.page_does_not_exist` | 否 | IA v2 五頁「檔案裡描述自己怎麼被掛載」的敘述守衛（跨五頁，故用 `p0x`）。 |
| 12 | `tests/test_c3_layering_guard.py` | 30 | 原始碼掃描 | `ui_v2.render` | 是 | C3 — CLAUDE.md §8.2 五條分層硬規則的機器化守衛。 |
| 13 | `tests/test_views_no_unverified_universal_claims.py` | 15 | 原始碼掃描 | `views.page_hold`, `views.page_today` | 否 | `src/ui/views/**` 的**通用**全稱句守衛 —— 未經驗證的「全站唯一」一律紅燈。 |
| 14 | `tests/test_p3_holdings_b2_allowlist_teeth.py` | 9 | 原始碼掃描 | `views.page_hold` | 否 | P3 唯讀持股 —— B2 守衛（`test_v2_silent_fail_b10_sheet.py::TestExistingCallersUnchanged::test_c_n |
| 15 | `tests/test_b2_consumer_revert_chain.py` | 5 | 原始碼掃描 | `views._market_blocks` | 否 | tests/test_b2_consumer_revert_chain.py — D3 B2(空抓取三態消費端一致性,DEC-148)對 |
| 16 | `tests/test_d1_revert_chain.py` | 4 | 原始碼掃描 | `views.page_find` | 否 | tests/test_d1_revert_chain.py — D1(板塊資金潮汐新鮮度改取可信觀測日,客戶 2026-11-08 核准 DEC-148)對 |
| 17 | `tests/test_p4_revert_chain.py` | 4 | 原始碼掃描 | `views.page_find`, `views.page_market` | 否 | tests/test_p4_revert_chain.py — Phase 4 P4-1（📊 市場頁第一屏，2026-10-30，客戶 DEC-117）的還原鏈新頭節。 |
| 18 | `tests/test_views_no_unused_imports.py` | 4 | 原始碼掃描 | `views.page_inspect` | 否 | tests/test_views_no_unused_imports.py — SA-r6：`src/ui/views/` 未用 import 的 CI 守衛。 |
| 19 | `tests/test_asof_revert_chain.py` | 3 | 原始碼掃描 | `views.page_hold`, `views.page_inspect` | 否 | tests/test_asof_revert_chain.py — XV-ASOF（價格資料時間＋來源，DEC-102，2026-10-28）的還原鏈新頭節。 |
| 20 | `tests/test_d2_shell_revert_chain.py` | 3 | 原始碼掃描 | `views.page_hold` | 否 | tests/test_d2_shell_revert_chain.py — D2 導覽殼（DEC-089 G1＝C／DEC-090）對 `src/ui/views/page_hol |
| 21 | `tests/test_me_p1_revert_chain.py` | 3 | 原始碼掃描 | `views.page_find`, `views.page_hold`, `views.page_today` | 否 | 👤 我的 P1（DEC-083，2026-10-25）—— 舊批次「還原鏈」的最新一節。 |
| 22 | `tests/test_nav1_revert_chain.py` | 3 | 原始碼掃描 | `views.page_hold`, `views.page_market`, `views.page_me` | 否 | tests/test_nav1_revert_chain.py — NAV-1 回修（QA MAJOR-1）對 `page_hold.py`／`page_me.py`／`page_ |
| 23 | `tests/test_uim_revert_chain.py` | 3 | 原始碼掃描 | `views._market_blocks`, `views.page_market`, `views.page_today` | 否 | tests/test_uim_revert_chain.py — UI-M（📊 市場頁落地，2026-10-29）的還原鏈新頭節。 |
| 24 | `tests/test_xvext_revert_chain.py` | 3 | 原始碼掃描 | `views.page_hold` | 否 | tests/test_xvext_revert_chain.py — XV 客戶裁示批（XV-H1-EXT／XV-H3／XV-H2-EXT／XV-M1，2026-10-28）的還原 |
| 25 | `tests/test_dec074_revert_chain.py` | 2 | 原始碼掃描 | `views.page_hold`, `views.page_today` | 否 | DEC-074 B／DEC-075 批 A＋批 1'（客戶 2026-10-23）—— 舊批次「還原鏈」的最新一節。 |
| 26 | `tests/test_sheet_safety_revert_chain.py` | 2 | 原始碼掃描 | `views.page_hold` | 否 | Sheet Safety 批 QA 回修（N-2，2026-10-25）—— 舊批次「還原鏈」的最新一節。 |

## C 類（僅供查證，不屬移植範圍）：泛掃或僅提及（13 檔）

| # | 測試檔 | 筆數 | 類型 | 目標模組 | 同檔亦引用 UI2 | 檔頭首句 |
|---|---|---|---|---|---|---|
| 1 | `tests/test_stock_local_lookup_service.py` | 825 | 原始碼掃描 | — | 是 | L3 `src/services/stock_local_lookup_service.run_local_lookup` 的離線測試（P-M2g；GitHub #1199 R23 |
| 2 | `tests/test_decision_digest_assembly.py` | 176 | 原始碼掃描 | — | 是 | Issue #1127 P-4（S7 headless 組裝＋S8 省略揭露）— `src/services/decision_digest_assembly.py` 測試（fas |
| 3 | `tests/test_decision_digest_builder.py` | 152 | 原始碼掃描 | — | 否 | AB-1 Decision Digest Builder 測試（fast lane）。 |
| 4 | `tests/test_ui2_finmind_local_event_lookup.py` | 134 | AppTest/行為 | — | 是 | 本機 FinMind 帳號查一檔 — L5 事件式單次取數＋app_ui2 接線（階段 2；#1199 R23.136／R23.137）。 |
| 5 | `tests/test_ui2_no_second_ai_guard.py` | 134 | 原始碼掃描 | — | 是 | Issue #1138 B 線（tests-only）— New UI2 「不得有第二個 AI／自帶網路通道」守衛（fast lane）。 |
| 6 | `tests/test_ui2_m2_lookup_integration.py` | 122 | AppTest/行為 | — | 是 | M2「本機日K檔查一檔」整合測試：真 `run_local_lookup_with_research_evidence`（L3）＋真 L5 邊界（views/target.py）＋ |
| 7 | `tests/test_ui2_official_market_day_view.py` | 99 | AppTest/行為 | — | 是 | tests/test_ui2_official_market_day_view.py — 📊「大盤當日資料」區塊（R23.162 客戶核准 O-1a）的 L5／L6 與端到端整合。 |
| 8 | `tests/test_ui2_drawer_js_guard.py` | 54 | 原始碼掃描 | — | 是 | New UI2 JS 退役守衛（fast lane；純 AST／文字，不需瀏覽器）—— DEC-146。 |
| 9 | `tests/test_nav1_app_routing.py` | 44 | AppTest/行為 | `views.page_find`, `views.page_hold`, `views.page_inspect`, `views.page_market`, `views.page_me`, `views.page_target`, `views.page_today`, `views.page_why`, `views.shell_nav4` | 否 | tests/test_nav1_app_routing.py — NAV-1 `app.py` 路由守衛（靜態 fast ＋ 行為 slow）。 |
| 10 | `tests/test_ia_v2_sidebar_nav.py` | 20 | AppTest/行為 | `views.page_find`, `views.page_hold`, `views.page_inspect`, `views.page_market`, `views.page_me`, `views.page_today`, `views.page_why`, `views.shell_nav` | 否 | tests/test_ia_v2_sidebar_nav.py — FE-35 側欄導覽守衛（客戶 2026-09-08 拍板方案 A）。 |
| 11 | `tests/test_ui2_connection_diag_view.py` | 15 | AppTest/行為 | — | 是 | 🗂 資料頁「🔌 連線診斷」view（#1110 D-T2）：AppTest；mock requests＋socket guard，不連外。 |
| 12 | `tests/test_four_axis_page_service.py` | 13 | 原始碼掃描 | — | 是 | B-FOURAXIS-L3-S2：四軸頁 L3 串接 `get_four_axis_page_vm` ＝ supply → plain dict → VM（端到端、純串接）。 |
| 13 | `tests/test_ui2_no_fake_display_s1.py` | 5 | AppTest/行為 | — | 是 | No-Fake（R23.177）S1：產品畫面層沒有任何 FAKE 專用顯示碼——負控（原有 FAKE 顯示測試的反轉／補強）。 |

## 重現方式

1. 以 regex 掃 `tests/**/*.py`：`src.ui.views`／`src.ui_v2`／`ui/views`／`page_*`／`shell_nav*` 命中者為候選（169 檔，其中 `test_*.py` 167 檔）。
2. A＝含 `from|import src.ui.views|src.ui_v2`；B＝無 import 但含 `src/ui/views`、`src/ui_v2` 路徑字串；C＝其餘。
3. 筆數＝`python -m pytest --collect-only -q -m '' <候選檔>`。
4. 類型／目標模組為檔案內容的機械啟發式。

## 未涵蓋／NV

- 哪些測試實際守衛「呈現語意」而須先移植、哪些可直接隨 Legacy 退場：未逐檔判讀（NV）。
- 與 UI2 既有守衛的一對一對應：未做（NV）；「同檔亦引用 UI2」僅表示該檔文字提到 UI2，不代表已移植。
- Legacy 退場時序：屬 Removal Gate／客戶決定，本表不預設。
- 可能漏掉以動態路徑（`importlib` 變數、`glob` 組字串）載入 Legacy 模組者。
