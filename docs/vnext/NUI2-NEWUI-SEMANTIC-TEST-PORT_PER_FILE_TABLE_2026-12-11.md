# NUI2-NEWUI-SEMANTIC-TEST-PORT 逐檔判讀表（2026-12-11；A1；唯讀盤點）

> 目的：Legacy New UI（`src/ui/views/*`、`src/ui_v2/*`；Old UI tabs／etf／pages／render 不在內）退場前，逐檔判定其測試是否為「呈現語意守衛」及 UI2 是否已有對應。**僅 tests／docs，零 src 變動。** 判讀結論為作者（A1＋5 個判讀子代理）自跑、人工逐檔讀 docstring／測試名／assert，**未經第二組驗證**；QA 須非作者。
> 取代 BACKLOG `NUI2-NEWUI-SEMANTIC-TEST-PORT` 內「待產逐檔清單」；狀態更新由 C1 依本表原位登錄（本檔不寫 BACKLOG）。

## 1. 口徑與計算式（origin/main 合併後實測）
- A 類＝測試以 AST 判定 `import`／`from` 直接引用 `src.ui.views`、`src.ui_v2`：**127 檔／16831 筆**（`pytest --collect-only -q -m ''`，含參數化）。
- B 類＝無上述 import、但以路徑字串讀 Legacy 原始碼（regex `src/ui/views|src/ui_v2` 路徑字串＋AST 人工核對）：**26 檔／1303 筆**（含 `test_ui2_batch3.py`、`test_ui2_ux_cold_copy_dec208.py` 兩個 UI2 測試檔，其中各有讀 Legacy `_market_blocks.py` 原文的斷言）。
- 合計：127 + 26 = **153 檔**／16831 + 1303 = **18134 筆**。與先前口徑差：A1 前次 128／26（同法、不同 main 版本）、D1 AST 126／32（B 含「僅提及」）；本次差異來源＝main 版本不同＋B 類是否納入「僅在黑名單字串裡提及 `src.ui_v2`」的守衛（如 `test_ui2_guards.py`、`test_four_axis_page_service.py`、`test_decision_digest_*`、`test_sector_flow_fact_service.py`、`test_stock_local_lookup_service.py`、`test_official_twse_freshness.py`；此 9 檔僅禁止 import 的黑名單，屬 C 類〔非 Legacy 專屬、不屬移植範圍〕，**不計入**）。「約 130」的口徑＝檔數不成立（筆數遠大於 130）。
- 重現：`inv.py`（AST 掃 `tests/**/test_*.py`）；判讀表列數＝153＝A＋B，逐檔無遺漏（已程式比對）。

## 2. 判定定義
- **P**＝呈現語意守衛、UI2 尚無對應 → 需移植。**C**＝UI2 已有測試覆蓋（全部寫出 `檔::測試名`，已程式驗證測試名存在）。**N**＝不移植（Legacy 實作細節／compute 或 service 層守衛／Legacy 專屬版面或 widget key／UI2 無對應面／還原鏈 sha 守衛／spec 紅燈檔）。

## 3. 統計與結論
- **P＝1、C＝15、N＝137**（共 153）。
- 已移植（#1691，`tests/test_ui2_hold_semantic_port.py`）：xv_h1ext／xv_h3 fx／allocation_ssot／universal_claims 的 UI2 面（在 C 列以該檔測試名標示）。
- **唯一 P：`tests/test_v2_card_blank_line_guard.py`**（值含空白行時 `st.markdown` 的 HTML 區塊中斷、文字漏到卡外）。UI2 同樣以 `st.markdown(unsafe_allow_html=True)` 輸出，**實測缺口成立**：`src/ui2/components/html.py::field_row_html` 對值含 `\n\n`、`\r\n\r\n`、`\r\r`、`\n  \n` 四型皆輸出含空白行的 HTML（`<span class="ui2-row__value">A\n\nB</span>` 原樣、未處理；A1 於 origin/main 實測，QA 請複驗）；UI2 無對應測試或防護。Sheet 原值（代號欄等）可能帶此字元。**修復需動 `src/ui2/components/html.py`（DEC-137 source_hash）→ 不在本切片；建議另派（先出紅燈證據測試與修法，過 QA）。** 依 §39 此為「有實際重現」的缺口，登記待 AI2 裁示，非本檔自行動工。
- **退場前須處理（不是移植、是退場作業）**：①`tests/test_ui2_batch3.py::test_dec117_q6_sentences_are_verbatim_with_legacy_source`、`tests/test_ui2_ux_cold_copy_dec208.py::test_g1_global_constant_and_legacy_source_are_verbatim_untouched`、`tests/test_ui2_market_conclusion_canonical.py` 的 `_legacy_clause` helper 都讀 Legacy 原文／函式 → Legacy 刪除前須改為字面凍結（寫死期望值）；②`tests/test_no_fake_in_product.py`、`tests/test_guard_ai_egress_closed_list.py` 為全 repo 守衛，退場時須同步剪 allowlist／`_OLD_UI` 清單；③還原鏈 sha 守衛（d1／p4／uim 等）隨 Legacy 檔案刪除一併退役。
- **待複核（判定為 N／部分 C，語意邊界未逐條比對；供 QA 抽查）**：`test_batch_z46`（UI2 只覆蓋 nan 不外露半邊）、`test_batch_z49`（僅非有限值面）、`test_page_market`（趨勢兩卡「尚未定義」未查證）、`test_v2_silent_fail_b11_hold_misc`（僅 Q1-r2 被覆蓋）、`test_p04_hold_view`（requested 不從資料反推、未按不取數兩類，UI2 無同型）、`test_batch_z54`、`test_market_blocks`（UI2 主要風險目前「尚未開放」，接線後需補 P）、`test_p4_1_market_first_screen`、`test_v2_silent_fail_b1`、`test_p03_inspect_view`、`test_p4_2_market_charts`、`test_sec_r_batch_p4`、`test_uia_01_02_07_data_state`（UI2 danger 接線後需對應「部分資料不得說全綠」測試）、`tests/ui_v2/test_today_fold_no_truncate.py`（日後 UI2 加摺疊要補）。

## 4. 逐檔表
| 檔 | A/B | 測試數 | 判定 | UI2 對應（C 必填；P 填建議面） | 理由 |
|---|---|---|---|---|---|
| tests/test_asof_revert_chain.py | B | 3 | N | — | 還原鏈 sha 守衛（治理／repo 結構），非呈現 |
| tests/test_b2_consumer_consistency.py | A | 74 | C | tests/test_ui2_real_feed.py::test_1202_twii_card_spec_full_table_stale_by_upstream；tests/test_ui2_fetch_state_map.py::test_no_new_data_is_not_a_failure_text、::test_upstream_never_changes_state_whatever_its_value | 空抓取三態在 UI2 已整表釘住；其餘屬 shared/service 閘門 |
| tests/test_b2_consumer_revert_chain.py | B | 5 | N | — | 還原鏈 sha 守衛，只釘 Legacy _market_blocks／macro_cache_reader 原始碼 |
| tests/test_b7c_m1b_proxy_mark.py | A | 17 | N | - | 今天頁 m1b 燈代理標註；UI2 無今天頁／m1b 燈 |
| tests/test_batch_c21.py | A | 144 | N | - | Risk Cap 快照檔/揭露為 service+Legacy 卡面；UI2 Risk Cap 恆「無法判定」不顯示 |
| tests/test_batch_z36.py | A | 183 | N | — | L2/L3 缺值語意與 Legacy 持股卡；UI2 無該面 |
| tests/test_batch_z39.py | A | 109 | N | — | 板塊泡泡圖 NaN／TPEx 為 L1/L2＋Legacy render，UI2 無此面 |
| tests/test_batch_z4.py | A | 505 | N | — | NDC 門檻 L0 常數＋Legacy v1/v2 燈牆；UI2 無 NDC 面 |
| tests/test_batch_z46.py | A | 51 | C（待複核） | tests/test_ui2_quote_view_contract.py::test_bad_close_is_missing_never_zero；tests/test_p3_holdings_policy.py::test_row_rejects_zero_negative_nonfinite_and_non_numbers | nan 不印成 live 值：UI2 報價／持股已守；ETF 溢價卡無對應面 |
| tests/test_batch_z47.py | A | 34 | N | - | Legacy page_inspect 籌碼卡與 L3 _num；UI2 籌碼為「未提供」無此面 |
| tests/test_batch_z48.py | A | 83 | N | — | Legacy 持股 VaR 卡與籌碼文案；UI2 無 VaR 面 |
| tests/test_batch_z49.py | A | 232 | C | tests/test_p3_holdings_counts.py::test_non_finite_rows_are_never_displayed_but_are_counted_as_dropped；tests/test_ui2_quote_view_contract.py::test_bad_close_is_missing_never_zero | nan/inf 不顯示不補值已覆蓋；停利/估值/壓測卡 UI2 無 |
| tests/test_batch_z50.py | A | 1373 | N | — | Legacy 持股燈牆 health_c／3-3-3 NaN；UI2 持股頁無此兩卡 |
| tests/test_batch_z51.py | A | 761 | N | - | 235 加碼燈 compute＋Legacy 持股戰情室；UI2 無此面 |
| tests/test_batch_z52.py | A | 199 | N | - | Legacy page_hold VIX 卡與 ⑦AI 輸入；UI2 無對應面（NaN/inf 另見 real_feed） |
| tests/test_batch_z53.py | A | 251 | N | — | Legacy ④換股卡／健檢資料異常；UI2 無換股卡 |
| tests/test_batch_z54.py | A | 54 | N | —（相近語意：tests/test_p3_holdings_unconfigured_vs_error.py） | Legacy 今天頁 Sheet/校準/登記表卡接線，UI2 無對應面（待複核：Sheet 灰/紅分離已有 p3 holdings 測試） |
| tests/test_batch_z55.py | A | 42 | N | — | 憑什麼頁六因子＋L2 golden 配分；UI2 無憑什麼頁 |
| tests/test_batch_z56.py | A | 124 | N | - | AI 問答／雙算法對帳；UI2 無此面（no_second_ai） |
| tests/test_batch_z57.py | A | 38 | N | - | Legacy page_why 對帳卡灰態/session key SSOT；UI2 無對帳卡 |
| tests/test_batch_z58.py | A | 120 | N | — | Legacy 健檢 B／換股卡；UI2 無對應面 |
| tests/test_batch_z59.py | A | 45 | N | — | markdown-it CI 依賴＋Legacy 今天頁狀態列交易日格 |
| tests/test_batch_z6.py | A | 335 | N | — | Legacy 作戰室外資期貨片段；UI2 無作戰室 |
| tests/test_batch_z60.py | A | 155 | N | - | warroom_summary compute／service 層，非 UI 呈現 |
| tests/test_batch_z62.py | B | 444 | N | - | L1/L2/L3 compute 抽取器與日期欄；非 UI 層，且讀 Legacy 原文切片 golden |
| tests/test_batch_z65.py | A | 70 | N | — | refresh 寫 macro_state 引擎／服務層；非 UI |
| tests/test_batch_z66b.py | A | 65 | N | — | Required Core 寫端閘門/讀端戳記屬 L0/L2/L3；UI2 Risk Cap 恆無法判定已有守衛 |
| tests/test_c2a_risk_cap_shadow.py | B | 70 | N | — | service 層 risk_cap 寫檔 shadow 欄＋還原鏈，非 UI |
| tests/test_c3_layering_guard.py | B | 30 | N | - | 全 repo 分層守衛；UI2 已有 test_ui2_guards G2/G4，退場時另清白名單 |
| tests/test_d1_revert_chain.py | B | 4 | N | - | 純還原鏈（Legacy page_find sha），隨 Legacy 退場刪除 |
| tests/test_d1_sector_flow_observation_date.py | A | 21 | N | — | 板塊資金潮汐觀測日；UI2 無板塊面（reader 屬 L1） |
| tests/test_d2_shell_revert_chain.py | B | 3 | N | — | 還原鏈 sha 守衛，綁 Legacy page_hold 原始碼 |
| tests/test_d3c_backoff_d2f5.py | A | 83 | N | — | L1 抓取失敗退避／快取守衛，非呈現層 |
| tests/test_d3e_mrev_fail_cache.py | A | 129 | N | - | L1 月營收失敗快取，資料層非 UI |
| tests/test_d4_wording.py | A | 51 | N | - | 燈號門檻出處/compute 字句與 Legacy tab/頁；UI2 無對應面（非 UI2 呈現） |
| tests/test_dec074_breadth_gate.py | A | 91 | N | — | 廣度代理不計分屬 L2/L3 計分閘；UI2 僅有 test_ui2_p1_human_text.py::test_regime_see_why_premise_breadth_proxy_scoring_is_off 前提守衛 |
| tests/test_dec074_revert_chain.py | B | 2 | N | — | 還原鏈 sha 守衛，綁 Legacy 檔案 |
| tests/test_dh_regime_nowarroom.py | A | 77 | N | (參考)tests/test_ui2_market_conclusion_canonical.py::test_unloaded_parity_with_legacy_both_flag_states | L3 get_macro_state／AI 閘門契約；UI2 冷啟動位階另有測試 |
| tests/test_financial_health_missing_data.py | A | 112 | N | - | 財報體質 engine（compute）；UI2 無財報面 |
| tests/test_guard_ai_egress_closed_list.py | B | 14 | N | - | 全 repo 隱私 AST 守衛（已含 app_ui2）；保留，僅剪 _OLD_UI 清單 |
| tests/test_guard_external_host_closed_list.py | B | 17 | N | — | 全 repo AST 治理封閉清單；退場時僅需同步清單 |
| tests/test_ia_nav_shell.py | A | 40 | N | —（UI2 導覽另有 tests/test_ui2_registration_and_boot.py::test_nav_has_exactly_the_five_pages） | Legacy 六方向導覽樹與佔位頁，UI2 為五頁另有守衛 |
| tests/test_issue1140_price_asof_safety.py | A | 85 | C | tests/test_issue1140_price_asof_safety.py::test_validate_twii_fact_rejects_nonpositive_or_nonfinite_close；::test_card_spec_for_bad_close_fails_loud_instead_of_rendering_a_value；::test_ui2_contract_rejects_negative_age_fact（Legacy 對照：::test_chart_a_chips_for_future_asof_have_no_negative_days 可N） | 主體已是 UI2 守衛（validate_twii_fact／卡片）；僅 1 測碰 Legacy _market_blocks |
| tests/test_lamp_direction.py | A | 164 | N | - | 今天頁 16 燈變化方向；UI2 無對應面 |
| tests/test_lamp_foreign_net_wiring.py | A | 49 | N | - | foreign_net 單位換算屬 compute 層；僅 1 處 import Legacy page_today |
| tests/test_margin_fact_service.py | B | 101 | N | — | 融資事實 L3 服務層守衛，非 UI |
| tests/test_market_blocks.py | A | 73 | N | —（相近：tests/test_ui2_batch3.py::test_main_risk_never_says_safe_or_no_risk_and_never_lists_items） | Legacy 風險桶選取/方向詞；UI2 主要風險尚未開放（待複核：UI2 接線後需補 P） |
| tests/test_me_p1_deadends.py | A | 61 | N | — | Legacy 新版頁面指路『切回舊版』語意，UI2 不適用 |
| tests/test_me_p1_revert_chain.py | B | 3 | N | - | sha256 還原鏈機制，Legacy 實作細節 |
| tests/test_nav1_default_mode_text.py | A | 33 | N | - | Legacy 預設/legacy 模式旗標與 page_me/hold/market 文字，Legacy 專屬 |
| tests/test_nav1_ia_nav4.py | B | 43 | N | — | shared/ia_nav4 L0 與 Legacy 導覽 key；UI2 另有導覽測 |
| tests/test_nav1_revert_chain.py | B | 3 | N | — | 還原鏈 sha 守衛，綁 Legacy page_hold/market/me |
| tests/test_nav1_shell_nav4.py | A | 42 | N | — | Legacy shell_nav4 導覽 widget／CSS，UI2 有自己導覽 |
| tests/test_nfa_nonfinite_gray.py | A | 588 | N | - | L0 classify_danger 非有限→灰（L0 守衛）；Legacy 五桶／今天頁 |
| tests/test_no_fake_in_product.py | B | 42 | N | - | 全產品樹 No-Fake AST 守衛；保留，退場時須同步刪 page_today allowlist 條目 |
| tests/test_no_fake_loader_references_s4.py | B | 65 | N | — | 產品樹動態載入掃描，已涵蓋 UI2；僅刪 Legacy 白名單列 |
| tests/test_p01_macro_refresh.py | A | 172 | N | — | 今天頁原地重抓編排與 golden；UI2 更新 CTA 為 disabled，無此面 |
| tests/test_p01_today_summary_risk.py | A | 51 | N | — | Legacy 今天頁三欄摘要風險格；UI2 danger 尚未接線 |
| tests/test_p01_today_view.py | A | 76 | N | - | Legacy 今天頁 view；UI2 無今天頁，失敗獨立性屬 Legacy 版面 |
| tests/test_p02_find_v2_cards.py | A | 260 | N | - | Legacy 找標的 v2 卡面/短句表；UI2 無此卡面機制 |
| tests/test_p02_find_view.py | A | 69 | N | — | Legacy 找標的頁（板塊／因子／估值）；UI2 無對應面 |
| tests/test_p03_inspect_v2_cards.py | A | 1127 | N | — | Legacy v2 卡面登記/短句摘錄契約，UI2 無卡片登記機制 |
| tests/test_p03_inspect_view.py | A | 143 | N | (參考)tests/test_ui2_local_lookup_result.py::test_all_missing_cells_use_missing_text_never_zero；::test_only_fetch_failed_is_danger | Legacy 查一檔頁（估值／籌碼卡）；核心缺值≠0已有 UI2 對應（待複核） |
| tests/test_p04_hold_allocation_ssot_claim.py | A | 14 | C | tests/test_ui2_hold_semantic_port.py::test_no_universal_claims_on_screen；::test_market_level_slot_never_carries_a_number_and_says_not_a_limit | 「全站唯一」全稱句與持股水位槽已移植 |
| tests/test_p04_hold_v2_cards.py | A | 2618 | N | - | Legacy 持股 v2 卡面登記/短句/摺疊 id；UI2 有自己的 hold 版面 |
| tests/test_p04_hold_view.py | A | 245 | C | test_p3_holdings_empty_state_three_cases.py::test_vm_keeps_the_three_cases_and_partial_drop_distinct；test_p3_holdings_guards.py::test_l1_has_no_forbidden_surface；test_ui2_hold_semantic_port.py::test_missing_is_never_zero | 只讀／三態不混已有對應；戰情室、深度、AI 摘要無 UI2 面。待複核 |
| tests/test_p05_why_v2_cards.py | A | 917 | N | — | Legacy 憑什麼頁 v2 卡面契約，UI2 無此頁/機制 |
| tests/test_p05_why_view.py | A | 153 | N | — | Legacy 憑什麼頁（分層 AST／資料體檢牆）；UI2 無此頁 |
| tests/test_p0x_view_mount_claims.py | B | 34 | N | - | Legacy app.py 掛載形態與檔頭敘述 |
| tests/test_p2_step1_shared_optional_params.py | A | 69 | N | - | Legacy ui_v2.markup/_ui_kit 預設輸出 golden，實作細節 |
| tests/test_p3_holdings_b2_allowlist_teeth.py | B | 9 | N | — | 驗 B2 allowlist 含 Legacy page_hold；隨退場改寫 |
| tests/test_p4_1_market_first_screen.py | A | 88 | N | —（相近：tests/test_ui2_batch3.py::test_main_risk_directly_follows_first_screen_block_in_one_l1_container） | Legacy 📊 區塊順序/手機2+1/AppTest 元素樹版面（待複核：UI2 已有順序守衛） |
| tests/test_p4_2_market_charts.py | A | 66 | N | — | Legacy 市場頁四圖摺疊四段；UI2 市場頁版面不同（待複核） |
| tests/test_p4_4_market_exposed_text.py | A | 10 | N | - | Legacy 市場頁句長 ≤32 與圖高 220 釘死，版面專屬 |
| tests/test_p4_revert_chain.py | B | 4 | N | - | 純還原鏈（Legacy page_market sha），隨 Legacy 退場刪除 |
| tests/test_p5_1_target_industry.py | A | 56 | N | — | Legacy 產業 Top5 橫條與 ui_v2.compact；UI2 無產業面 |
| tests/test_p5_2_target_candidates.py | A | 33 | N | — | 候選 Top10＋CSV 全量為 Legacy 選股頁，UI2 標的頁無對應面 |
| tests/test_p5_3_target_single.py | A | 36 | N | — | Legacy 標的頁單一股票摘要卡／chip；UI2 查詢頁無對應面 |
| tests/test_page_market.py | A | 80 | C（待複核） | tests/test_ui2_market_conclusion_canonical.py::test_every_state_sentence_has_five_clauses_in_order；::test_missing_regime_is_stated_in_sentence_and_flagged_never_neutral；tests/test_ui2_real_feed.py::test_risk_cap_stays_undeterminable_even_if_the_contract_returns_a_cap | 結論句分句／缺值照寫／Risk Cap 不讀數已覆蓋；趨勢兩卡無對照 |
| tests/test_page_me.py | A | 62 | N | - | Legacy Sheet 選本/OAuth 卡；UI2 Sheet ID 釘死無選本（見 test_p3_holdings_sheet_id_pinned） |
| tests/test_qa4_s1_breadth_copy.py | A | 25 | N | — | Legacy 今日／持股頁廣度文案；UI2 無廣度面 |
| tests/test_sec_r12_r11_prose_scrub.py | A | 313 | N | — | L0 散文清洗單元＋Legacy page_why/tab_ai_chat；UI2 零 AI（僅 4 測試碰 Legacy，L0 單元可留） |
| tests/test_sec_r_batch_p4.py | A | 40 | N | (參考)tests/test_ui2_guards.py::test_html_escapes_dynamic_text | scrub_secrets／page_why 為主；escape 面 UI2 已有（待複核） |
| tests/test_sec_s2_scrub_gaps.py | A | 47 | N | - | shared.secret_scrub 層測試，非 UI 呈現 |
| tests/test_sec_s3_0928.py | A | 127 | N | - | shared.secret_scrub 層守衛；僅 page_why QA 一處 Legacy，UI2 無 AI QA |
| tests/test_sheet_safety_l3_binding.py | A | 16 | N | — | L3 binding 嚴格讀取為主；其 UI 態另見 test_ui2_hold_semantic_port.py::test_missing_is_never_zero |
| tests/test_sheet_safety_qa_fixes.py | A | 25 | N | — | Legacy 側欄貼 ID／Drive 選 Sheet 綁定；UI2 Sheet ID 固定 |
| tests/test_sheet_safety_revert_chain.py | B | 2 | N | — | 還原鏈 sha 守衛 Legacy page_hold.py |
| tests/test_system_action_aggregator_contract.py | A | 52 | N | - | L0/L3 契約純度 AST，非 UI |
| tests/test_ui2_batch3.py | B | 314 | N | - | 本身是 UI2 測試；僅 test_dec117_q6_sentences_are_verbatim_with_legacy_source 讀 Legacy，退場時改字面凍結（非移植，見備註） |
| tests/test_ui2_market_conclusion_canonical.py | A | 21 | N | — | 本身即 UI2 測；僅 _legacy_clause parity 須改凍結期望值。待複核 |
| tests/test_ui2_ux_cold_copy_dec208.py | B | 66 | C | 本身即 UI2 測試（tests/test_ui2_ux_cold_copy_dec208.py::test_r1_fake_cold_page_has_no_update_lure 等）；僅 test_g1_global_constant_and_legacy_source_are_verbatim_untouched 的第 156 行讀 Legacy 原始碼，退場時需刪該斷言 | 無需移植；退場前改一行 |
| tests/test_uia_01_02_07_data_state.py | A | 64 | N | — | Legacy 五桶全綠／危險度部分資料；UI2 danger 未接線（待複核） |
| tests/test_uim_market_page.py | A | 24 | C | tests/test_ui2_guards.py::test_red_is_only_for_unavailable_never_for_unloaded；tests/test_ui2_acc_degrade_matrix.py::test_x3_cold_start_vm_every_page_has_no_values | 冷啟動灰非紅、無值不畫數字；其餘為 Legacy 圖 A/B/D |
| tests/test_uim_revert_chain.py | B | 3 | N | - | 純還原鏈（Legacy page_market sha），隨 Legacy 退場刪除 |
| tests/test_uit_target_page.py | A | 96 | N | — | Legacy 標的單頁編排／widget key；UI2 另有 test_ui2_local_lookup_result.py 等 |
| tests/test_uit_target_page_qa.py | A | 45 | N | — | Legacy 選股矩陣新鮮度/籌碼失敗格/估值失敗市場，UI2 無對應面 |
| tests/test_v2_b9f_half_pe_wording.py | A | 11 | N | — | Legacy 找標的 facts 文案子句刪除，UI2 無此頁 |
| tests/test_v2_batch_h2_0928.py | A | 18 | N | - | Legacy 持股戰情室指引文字（H1-f5/6/7） |
| tests/test_v2_batch_h3_1001.py | A | 14 | N | - | Legacy page_hold/etf 歸因子句；UI2 持股另有 test_p3_holdings_* |
| tests/test_v2_batch_p1_1001.py | A | 7 | N | — | Legacy 持股戰情室文字（_split_facts）；UI2 無此面 |
| tests/test_v2_batch_sd.py | A | 4 | N | — | Legacy 字串純刪，以原始碼字面斷言 |
| tests/test_v2_batch_w3_wf2.py | A | 8 | N | — | Legacy 查一檔估值灰卡 why/where 文案，UI2 無此卡 |
| tests/test_v2_batch_w_0928.py | A | 23 | N | - | Legacy 持股／今天頁文字指引 |
| tests/test_v2_card_blank_line_guard.py | A | 56 | P | 說謊：值含空白行(\n\n/\r\n\r\n/\r\r)使 st.markdown 的 HTML 區塊中斷、字漏卡外。建議面：src/ui2/components/html.py 的 metric_card_html/field_row_html/empty_state_html 與 views/_page.py::_md 餵含空白行 VM 字串，斷言送出字串無空白行；rg 未見 UI2 同型測試 | UI2 同用 st.markdown(unsafe_allow_html)，escape 不處理空白行；無對應守衛 |
| tests/test_v2_client_words_0927.py | A | 10 | N | — | Legacy 持股／找標的卡面客戶句；UI2 無該卡 |
| tests/test_v2_easy3_fake_stuck.py | A | 12 | N | — | Legacy page_hold/page_find 文案修正 |
| tests/test_v2_find_inspect_p23.py | A | 17 | N | — | Legacy 找標的／查一檔 repr 與 where 文案 |
| tests/test_v2_hold_p1a.py | A | 21 | N | - | Legacy 持股頁灰卡／來源歸因文案 |
| tests/test_v2_hold_p1a_f.py | A | 11 | N | - | Legacy page_hold 錯誤歸因字句，Legacy 專屬 |
| tests/test_v2_hold_p1c.py | A | 21 | N | — | 持股頁 macro_state／stress／配息失敗態；UI2 無此卡 |
| tests/test_v2_sa2f2_data_health_pointers.py | A | 41 | N | — | Legacy「資料體檢」指路常數；UI2 src 零此指路字樣 |
| tests/test_v2_sa2f4_spec_flag_where.py | A | 7 | N | — | Legacy 憑什麼頁規格標記卡 where 文案 |
| tests/test_v2_sa2f7_clean_reason.py | A | 31 | N | - | Legacy 憑什麼頁 _clean_reason；UI2 無此頁 |
| tests/test_v2_sa5_source_label.py | A | 6 | N | - | Legacy page_today/page_why 欄名「門檻出處」；UI2 無此欄 |
| tests/test_v2_sec2_scrub_pages.py | A | 134 | N | — | Legacy 四頁 scrub_secrets 出口；UI2 不畫例外原文（見 test_ui2_p1_human_text.py::test_error_type_names_never_reach_the_screen） |
| tests/test_v2_silent_fail_b1.py | A | 16 | N | —（相近：tests/test_p3_holdings_empty_state_three_cases.py） | Legacy 找標的/停利卡失敗≠0；UI2 無此二卡（待複核） |
| tests/test_v2_silent_fail_b10_sheet.py | A | 27 | C | tests/test_p3_holdings_missing_fields.py::test_l1_missing_cells_are_none_not_zero_nor_one_and_rows_are_not_dropped；tests/test_p3_holdings_empty_state_three_cases.py::test_all_rows_invalid_says_q3_with_n_taken_from_rows_seen；tests/test_p3_holdings_counts.py::test_blank_cells_are_missing_values_not_zero | UI2 持股已有『空白格＝缺值非0、非空 Sheet』守衛 |
| tests/test_v2_silent_fail_b11_hold_misc.py | A | 247 | C（待複核） | tests/test_p3_holdings_unconfigured_vs_error.py::test_unexpected_secrets_exception_is_not_swallowed_and_fails_closed_without_leaking | 僅 Q1-r2（壞 secrets≠未綁定）已覆蓋；Q1-r3/r5/Q2-r1 為 Legacy 專屬 |
| tests/test_v2_silent_fail_b12_b6.py | A | 20 | N | - | Legacy 卡失敗畫成空（L1 strict+L5）；UI2 對應見 real_feed 壞檔轉 Unavailable |
| tests/test_v2_silent_fail_b13_q5r2.py | A | 32 | N | — | Legacy 查一檔失敗≠沒有；UI2 無該卡 |
| tests/test_v2_silent_fail_b2.py | A | 65 | N | — | Legacy 換股卡；L3 strict 測試屬 service 層 |
| tests/test_v2_silent_fail_b3.py | A | 32 | N | — | Legacy 配息卡＋L1 fetch_etf_dividends 快取退避，UI2 無配息面 |
| tests/test_v2_silent_fail_b4.py | A | 23 | N | - | Legacy 衛星停利卡；UI2 持股只顯 Sheet 原值，無停利 |
| tests/test_v2_silent_fail_b5_find.py | A | 130 | N | - | Legacy 找標的選股結果卡失敗≠0 檔；UI2 無此頁 |
| tests/test_v2_silent_fail_b5_vix.py | A | 44 | N | — | Legacy 持股 VIX 卡；UI2 無此卡 |
| tests/test_v2_silent_fail_b5_why.py | A | 137 | N | — | AI 問答卡被擋≠空回答；UI2 零 AI，L3 部分屬 service 層 |
| tests/test_v2_silent_fail_b6_inspect.py | A | 110 | N | — | Legacy 查一檔各卡失敗≠沒有；L1/L3 為主，UI2 無對應卡 |
| tests/test_v2_silent_fail_b7_binding.py | A | 69 | C | tests/test_p3_holdings_unconfigured_vs_error.py::test_unexpected_secrets_exception_is_not_swallowed_and_fails_closed_without_leaking；tests/test_p3_holdings_empty_state_three_cases.py（三情況互不混淆） | 讀失敗≠未綁定：UI2 fail-closed 與空狀態三分已守 |
| tests/test_v2_silent_fail_b8_alloc.py | A | 38 | N | - | Legacy 持股 80/20、核心衛星卡；UI2 無此二卡 |
| tests/test_v2_silent_fail_b9_deep.py | A | 68 | N | — | Legacy 持股深度三格；UI2 無此面 |
| tests/test_v2_valid_empty_registry.py | A | 15 | N | — | Legacy V2_VALID_EMPTY_SPEC 登記處完整性 |
| tests/test_v2_why_sa2f12_unknown_status_scrub.py | A | 50 | N | — | Legacy 憑什麼葉2 Note glyph 洗淨，UI2 無此元件 |
| tests/test_v2_why_sa2f13_none_reason.py | A | 8 | N | - | Legacy 憑什麼頁 None→"None"；UI2 無此面 |
| tests/test_v2_words_reuse_b9_b6.py | A | 10 | N | - | Legacy 找標的補字重用；UI2 無此頁 |
| tests/test_views_no_unused_imports.py | B | 4 | N | — | pyflakes 守 src/ui/views，隨 Legacy 刪除 |
| tests/test_views_no_unverified_universal_claims.py | B | 15 | C | tests/test_ui2_hold_semantic_port.py::test_no_universal_claims_in_ui2_string_literals；::test_no_universal_claims_on_screen | UI2 已改嚴格禁止全稱句（原始碼＋渲染） |
| tests/test_vn1_b2_silent_reauth.py | A | 108 | N | — | OAuth 靜默重登 L1／Legacy app.py；UI2 禁 OAuth 呼叫 |
| tests/test_xv_asof.py | A | 48 | N | - | Legacy 價格旁資料時間標示；UI2 無對應面（報價 stale 已另有 test_ui2_quote_view_contract::test_stale_shows_last_close） |
| tests/test_xv_complete_data_parity.py | A | 5 | N | - | Legacy 戰情 prompt/LINE 與基底 byte 比對（revert chain） |
| tests/test_xv_h1ext_missing_not_hold.py | A | 37 | C | test_ui2_hold_semantic_port.py::test_no_verdict_or_safe_conclusion_in_any_state | UI 面已移植（missing≠持有）；列／LINE 為服務層，N。待複核 |
| tests/test_xv_h3_fx_not_summed.py | A | 46 | C | tests/test_ui2_hold_semantic_port.py::test_only_raw_sheet_values_no_sum_no_currency | UI2 只顯示原值，無加總無幣別，已覆蓋 |
| tests/test_xvext_revert_chain.py | B | 3 | N | — | 還原鏈 sha 守衛 Legacy 檔 |
| tests/test_xview_v5_batch_stock_failed.py | A | 5 | N | - | Legacy 🔬 批次表；UI2 無此面 |
| tests/ui_v2/test_block_registry.py | A | 26 | N | - | Legacy ui_v2.blocks 密度階登記處，實作細節 |
| tests/ui_v2/test_compact.py | A | 287 | N | — | Legacy ui_v2.compact 元件守衛，非 UI2 |
| tests/ui_v2/test_components.py | A | 82 | N | — | 純 spec 紅燈檔，Legacy ui_v2 元件契約 |
| tests/ui_v2/test_lamp_card_fold.py | A | 71 | N | — | Legacy ui_v2 純 CSS blk-fold 燈卡摺疊，UI2 無此 widget |
| tests/ui_v2/test_markup.py | A | 185 | N | - | ui_v2 markup 純規格紅燈檔 |
| tests/ui_v2/test_render.py | A | 4 | N | - | Legacy ui_v2.render 規格（AppTest），Legacy 專屬 |
| tests/ui_v2/test_today_fold_no_truncate.py | A | 2 | N | — | Legacy 16 燈卡摺疊不截斷；UI2 無此元件。待複核 |
| tests/ui_v2/test_today_page.py | A | 169 | N | — | 純 spec 紅燈檔，Legacy ui_v2 今天頁契約 |
| tests/ui_v2/test_tokens.py | A | 160 | N | (參考)tests/test_ui2_chip_contrast.py、tests/test_ui2_light_secondary_contrast.py | Legacy ui_v2 token 規格；UI2 對比度另有 chip/light_secondary 測試 |
