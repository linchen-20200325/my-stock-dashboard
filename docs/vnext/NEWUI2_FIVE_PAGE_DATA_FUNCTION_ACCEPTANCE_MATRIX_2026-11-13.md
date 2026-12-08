# New UI2 五頁資料／功能／驗收矩陣（索引）

## 檔頭

- **是什麼**：把五頁的「頁 → view → VM builder → 現況接線 → 驗收測試 → 阻擋 Gate」索引在一處，供驗收與接手使用。內容一律指向既有 SSOT 的檔名、節或編號，**不複製**其內文。
- **不是什麼**：不是授權（不解除任何 Gate／HOLD）；不新增資料欄位、來源、接線、API、cron、Secrets、版面；不是 QA PASS；不是產品目標（產品目標以 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` 為準，五頁版型以 `docs/vnext/NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` 為準）。
- **事實基準**：`origin/main` `042acbf5`。本文「現況」逐項由讀碼與 `grep` 得到；切換或驗收當下須重取。
- **標註**：**FACT**＝本次讀檔、`grep`、`git` 或執行測試直接確認；**INFERENCE**＝由事實推論；**INHERITED**＝轉述既有證據文件、本次未重核；**NOT VERIFIED（NV）**＝未驗，不得當前提。引用一律「檔:符號」，不引行號。
- **既有證據文件（皆在 `docs/vnext/`；內部正確性＝INHERITED，需要時另做非作者複核）**：欄位級 `NEWUI2_FIVE_PAGE_DATA_CONTRACT_AUDIT_2026-11-12.md`（AUD；M-／T-／H-／U-／D-、X-、§6 Gate 表）；能力級 `NEWUI2_CAPMAP_3COL_2026-11-10.md`（CAPMAP；MK-／TG-／HD-／ME-／DT-／SY-）；`NEWUI2_MARKET_DATA_CONTRACT_VALIDATION_2026-11-12.md`（MKT）；`PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT_2026-11-11.md`（LIC §2）。

## 0. 基準事實

| 項 | 結論 | 標籤與查證 |
|---|---|---|
| 入口與頁序 | 入口 `app_ui2.py` → `src/ui2/shell/app.py`；五頁 id 順序 `p4_market, p4_target, p4_hold, p4_me, p4_data`，顯示名取自 `shared/ui2_contract/pages.py::PAGE_LABELS`（💼 持有、🗂 資料與設定為 UI2 自有覆寫） | FACT；守衛 `tests/test_ui2_guards.py::test_only_five_pages` |
| 資料來源軸 | 只有 Real 一條：`real_feed.read_real_snapshot` → `real_canonical.get_real_page_vm`；沒有示意（FAKE）場景，`src/services/ui2/preview_feed.py` 不存在；唯一場景值 `SCENARIO_REAL` | FACT；`src/ui2/shell/app.py` 檔頭說明 |
| VM builder | `real_canonical.get_real_page_vm`：市場頁 `market_vm.build_market_page_vm`，其餘頁 `skeleton_vm.build_skeleton_page_vm`；持有頁經 `holdings_vm.apply_holdings`／`get_holdings_page_vm` 承接個人持股唯讀接入（旗標預設關，見 `docs/vnext/NEWUI2_CUTOVER_ROLLBACK_RUNBOOK_2026-11-22.md` §8.1） | FACT |
| 正式 app 不引用 UI2 | `app.py` 對 `ui2` 引用 0；守衛 `tests/test_ui2_registration_and_boot.py::test_production_app_does_not_reference_ui2` | FACT |
| 新鮮度欄位 | `shared/ui2_contract/models.py::FreshnessInfo` 只有 `as_of`、`source` 兩欄；PIT／release_date、幣別於 `src/services/ui2`、`shared/ui2_contract`、`src/ui2` 的 VM 契約層無欄位；儲存層 `fetched_at` 不在 VM 契約內（`src/ui2/components/html.py` 的 `fetched_at` 為資料頁顯示用文字列） | FACT；是否把這些欄位變成正式契約＝新設計決策，須 Data Contract Gate，本文不新增 |
| Canonical／Shadow | repo 沒有「每 Dataset 的 Canonical／Shadow 屬性」；本文「接線」欄只據 `real_feed.py` 三個 reader（`_read_twii`、`_read_twii_kbar`、`_read_regime`）與 `holdings_vm` 分類 | FACT |
| 授權 | 沒有任何 Dataset 已核授權：FinMind A 層部分核實、C 層（本專案已取得授權）未核；TWSE／TPEX／MOPS／CBC／Yahoo 未核；data.gov.tw A 層部分、B／C 未核；FRED 不在 LIC 表內。`DG-LIC` HOLD，AI 不下結論 | INHERITED（LIC §2） |
| 資料語意對映 | Digest `DataStatus` 六值與 UI2 `FieldState` 五值**無核准對映**；UI2 資料語意恰五態（DEC-124） | FACT；`docs/BACKLOG.md` `FUI-FOUR-STATE-MAP`（不在本文新增對映規則） |
| 文件守衛釘住的標題 | `tests/test_ui2_active_contract_docs.py` 現釘住現行 Active Contract 標題（`## §2 五頁與每頁優先順序`、`## §5 🗂 資料與設定 → 資料健康度` 等；舊四頁標題已隨 #1460 全文取代移除）；另該檔 `PENDING_UI_CORRECTION_TESTS` 仍登記仍斷言舊 presentation 的測試，狀態以 BACKLOG 為準 | FACT（main 09e37c49 實查）；`docs/BACKLOG.md` `NUI2-TESTS-PENDING-UI-CORRECTION`（只查證、未改） |
| 驗收測試 | 本表引用的 43 個具名測試函式皆存在；於 `042acbf5` 實跑：153 passed、2 deselected（`ui2_browser` 道，`pytest.ini` 預設 `-m "not slow and not ui2_browser"` 不跑） | FACT（本次執行） |

## 1. 五頁總表

| 頁 | page_id | view（`src/ui2/views/`） | 現行規格依據 | 歷史／證據（僅供追溯，非依據） | 欄位／能力索引 | 核准 DEC（`docs/DECISIONS.md`） |
|---|---|---|---|---|---|---|
| 📊 市場 | `p4_market` | `market.py` | R7 §2；Active Contract | `PHASE4_MARKET_PAGE_WIREFRAME_2026-10-30`；`NEWUI2_MARKET_TWII_CHART_WIRING_VISUAL_SPEC_2026-11-09`；MKT | AUD §2.1 M-01～M-23；CAPMAP MK-01～25 | DEC-117、DEC-133、DEC-156、DEC-157；資金籌碼僅草案，`I1144-WIRING-GATE` HOLD |
| 🎯 標的 | `p4_target` | `target.py` | R7 §2；Active Contract | `PHASE5_TARGET_PAGE_WIREFRAME_2026-10-31`；`NEWUI2_TARGET_READONLY_CONTRACT_AUDIT_2026-11-09` | AUD §2.2 T-01～T-14；CAPMAP TG-01～31 | DEC-121（雙模式）；資料接線皆 HOLD |
| 💼 持有 | `p4_hold` | `hold.py`（不呼叫 `render_cards`）、`_holdings_controls.py` | R7 §2、§5；Active Contract | `NEWUI2_HOLD_READONLY_CONTRACT_AUDIT_2026-11-09` | AUD §2.3 H-01～H-09；CAPMAP HD-01～16 | DEC-141（版面／空槽）；真持股／登入／Sheet 未授權 |
| 👤 我的 | `p4_me` | `me.py` | R7 §2；Active Contract | — | AUD §2.4 U-01～U-07；CAPMAP ME-01～14 | DEC-083；真 OAuth／Sheet 未授權（`NUI2-ME-ACCOUNT-REAL-GATE`、`NUI2-AUTH-CONTRACT-GATE`） |
| 🗂 資料與設定 | `p4_data` | `data.py` | R7 §2、§3；Active Contract | `NEWUI2_DATA_FRESHNESS_OVERVIEW_IMPLEMENTATION_DECISION_SHEET_2026-11-13`；`NEWUI2_P6_DATA_HEALTH_TEXT_WIREFRAME_2026-11-04` | AUD §2.5 D-01、D-02；CAPMAP DT-01～06 | DEC-142、DEC-146、DEC-177（允許最小實作但不解除 Gate） |
| 跨頁 | — | `src/ui2/shell/app.py` | R7 §2；Active Contract；`NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07`；`docs/governance/UI_VISUAL_FIDELITY_GATE.md` | — | CAPMAP SY-01～08；AUD §7 | DEC-124（資料語意恰五態）、DEC-146 |

## 2. 資料接線現況（FACT，讀 `real_canonical` 與 `real_feed`）

| 事實／區塊 | 接線 | 阻擋（ID，皆存在於 `docs/BACKLOG.md`） |
|---|---|---|
| 台股卡 `twii`、20 根日 K、市場位階 | **已接線（Real，唯讀）**，經 `real_feed` 三個 reader | 位階的 `NUI2-REALFEED-WARROOM-CONTRACT-INTEGRATION`、`NUI2-PREVIEW-CLOUD-STATE-FILES`；Cloud 實值 NV |
| Risk Cap | 固定「無法判定」（`real_canonical._risk_cap_row`），不讀任何 producer | `RC-VISIBILITY`、DEC-141 Q5 |
| VIX／US10Y／利差／DXY／PMI 卡、結論、主要風險、OneBrain | 未提供（`⬜ 尚未提供`） | `NUI2-VIX-TWO-PATHS`、`VN1-PG-VIX-ASOF`、`NUI2-AGGREGATOR-IMPL`、`NUI2-PORT-CONCLUSION-CLAUSES`、`NUI2-PORT-MAIN-RISK`、`NUI2-CONCLUSION-REAL-FEED`、`FUI-STAGE-G` |
| 融資、板塊資金、外資、三大法人、成交量（市場「資金與籌碼」） | 不在 VM；L3 存在但 UI2 無 caller | `I1144-WIRING-GATE`、DG-SCOPE（`I1144-UI2-PREGATE`）、DG-COV（`I1140-COVERAGE-MIN`）、DG-PIT、DG-LIC（`I1144-LIC-THREE-QUESTIONS`）；外資 L3 另案 |
| 🎯 精選 Top5／Top10／選股條件／查一檔結果 | 未提供；查一檔輸入為旗標預設關的獨立路徑 | `NUI2-REALFEED-SG-04-CANDIDATE-FACTORS`、`NUI2-PORT-INDUSTRY-RANK`、`I1144-DATA-STORAGE-DECISION`、`FUI-STAGE-G` |
| 💼 持股清單／組合／曝險 | 預設未提供；個人持股唯讀接入為旗標預設關、`holdings_vm` 承接，開啟屬真持股／登入／Sheet Gate | `NUI2-ME-ACCOUNT-REAL-GATE`、`NUI2-AUTH-CONTRACT-GATE`、`RC-VISIBILITY` |
| 👤 帳戶／Sheet／組合／觀察清單／Digest／Rule Registry | 未提供（`account=None`） | `NUI2-AUTH-CONTRACT-GATE`、`FUI-STAGE-F` |
| 🗂 新鮮度總覽、資料與設定 | 資料頁帶台股卡與位階兩項新鮮度，其餘固定空殼；一般設定集中於本頁（外觀偏好、通知偏好；#1447） | DEC-177 Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`） |

資料日停滯與每日資料 PR（#1124～#1126）的現況不在本文維護；以 `docs/BACKLOG.md` 與 GitHub 實況為準。

## 3. 功能與驗收矩陣

**完成層級定義**：**已接線（Real，唯讀）**＝經 `real_feed` 讀真資料，仍是 Preview，非 production default；**未提供**＝畫面為 `⬜ 尚未提供` 或固定占位；**守衛**＝契約或結構測試。**已驗收＝無**：本表「驗收測試」欄僅為守衛／單元層證據；非作者 QA、客戶驗收、真機／Cloud 皆 NV（見 §5），不得據此宣稱已驗收。**Production 完成欄位數＝0**：`app.py` 預設路由尚未切換（見 §0；`NUI2-CUTOVER` open）。

| # | 頁 | 功能（→AUD／CAPMAP） | 驗收測試（`tests/` 內 檔::符號；本次執行通過） | 完成層級 |
|---|---|---|---|---|
| F01 | 📊 | 頂列固定占位 →M-01 | `test_ui2_batch2.py::test_w1_top_row_is_fixed_placeholder_not_login` | 未提供（刻意占位） |
| F02 | 📊 | 台股卡 →M-10／M-22／M-23；MK-03 | `test_ui2_real_feed.py::test_twii_states_are_mapped_without_inventing_values`、`::test_twii_unknown_freshness_is_never_ok`、`::test_twii_broken_contract_is_loud_and_isolated`、`::test_twii_parquet_is_the_real_local_cache_and_feed_reads_it_without_hardcoding` | 已接線；READY 不代表新鮮 |
| F03 | 📊 | 20 根日 K →M-09；MK-04 | `test_ui2_twii_kbar.py::test_every_contract_violation_makes_only_the_chart_red`、`::test_card_and_chart_must_be_the_same_snapshot_or_the_chart_is_red` | 已接線 |
| F04 | 📊🎯 | 市場位階 →M-05／M-17a／T-04／T-11；MK-02、TG-30 | `test_ui2_real_feed.py::test_regime_unloaded_is_not_evaluated_with_the_l0_explanation`、`::test_regime_is_identical_across_pages`；`test_ui2_batch3.py::test_target_market_regime_follows_the_same_market_context` | 已接線；無位階狀態檔時恆「尚未載入」；Cloud NV |
| F05 | 📊🎯💼 | Risk Cap／行動欄 →M-06／M-07／T-05a／T-05b／H-03／H-04 | `test_ui2_real_feed.py::test_regime_fact_never_carries_risk_cap_fields`、`::test_risk_cap_stays_undeterminable_even_if_the_contract_returns_a_cap`、`::test_risk_cap_and_action_fields_are_identical_across_pages_and_feeds` | 未提供（固定「無法判定」） |
| F06 | 📊 | 結論／主要風險／OneBrain →M-04／M-08／M-16 | `test_ui2_batch3.py::test_conclusion_has_no_direction_causality_or_action`、`::test_main_risk_never_says_safe_or_no_risk_and_never_lists_items`；`test_ui2_p2_primary_slot.py::test_onebrain_content_is_unchanged_only_its_position_moves` | 未提供 |
| F07 | 📊 | VIX／US10Y／利差／DXY／PMI 卡 →M-11～M-15；MK-09～13 | `test_ui2_real_feed.py::test_every_unwired_real_field_states_its_reason` | 未提供 |
| F08 | 📊 | 資金與籌碼 →M-18～M-21c；MK-19 | UI2 側無測試（不在 VM）。L3 側：`test_margin_fact_service.py::test_stale_boundary_7_days_not_stale_8_days_stale`、`::test_scope_guard_not_wired_to_ui_or_real_feed`；`test_sector_flow_fact_service.py::test_real_data_cache_once`、`::test_no_market_wide_or_forbidden_fields` | 資料層存在，UI2 完成＝0（BLOCKED） |
| F09 | 🎯 | 雙模式切換 →T-01；TG-01 | `test_ui2_batch3.py::test_modes_are_never_fully_expanded_together` | 結構已有 |
| F10 | 🎯 | 搜尋框／CTA／加入觀察 →T-02／T-12；TG-02、TG-10 | `test_ui2_batch3.py::test_search_box_and_cta_present_in_both_modes_and_not_actionable`、`::test_lookup_writes_only_ui2_prefixed_session_state` | 未提供（disabled；輸入旗標預設關） |
| F11 | 🎯 | 精選 Top5／Top10／條件／完整表 →T-03～T-08／T-13；TG-05、07、08 | `test_ui2_p3_evidence_preservation.py::test_render_policy_guard_has_teeth`（條件 fold 在 `SHOWN_FOLDS`）；`test_ui2_real_feed.py::test_every_unwired_real_field_states_its_reason` | 未提供 |
| F12 | 🎯 | 查一檔結果／snapshot →T-09a～d／T-10／T-14；TG-04、14、15、18 | `test_ui2_real_feed.py::test_every_unwired_real_field_states_its_reason`（未提供原因）；`test_ui2_lookup_p1.py`（輸入旗標關閉時畫面守衛） | 未提供（`queried=False`） |
| F13 | 💼 | W-11 版面／組合狀態／第一屏／持股表骨架 →H-01～H-09；HD-01～04、10、11 | `test_ui2_hold_w11_batch1.py::test_hold_layout_contract_all_states`、`::test_mutations_action_row`、`::test_mutations_body`、`::test_css_geometry_contract`、`::test_vm_still_carries_next_step_and_holdings_card`；`test_ui2_hold_header.py::test_anchors_and_cta_preserved` | 預設未提供；個人持股唯讀接入旗標預設關 |
| F14 | 👤 | 連線狀態／帳戶動作／4 卡 →U-01～U-03；ME-01～04 | `test_ui2_batch3.py::test_me_three_account_states_have_the_right_primary_cta_and_disabled_actions`、`::test_me_signed_out_signed_in_unavailable_semantics_and_axes`；`test_ui2_real_feed.py::test_real_me_page_does_not_pretend_to_know_the_account` | 未提供（`account=None`） |
| F15 | 🗂 | 一般設定（外觀偏好／通知偏好）→U-04；ME-05～07 | `test_ui2_settings_ia.py`（#1447；IA、文案字面、剔除器與對抗測試）；另 `test_ui2_real_feed.py::test_every_unwired_real_field_states_its_reason` 泛掃 | 外觀偏好說明已有（暗色開關、導覽收合）；通知偏好「此項目尚未開放」 |
| F16 | 👤 | Digest Viewer／Rule Registry 收合 →U-05／U-06；ME-08、09 | `src/ui2/views/_page.py::SHOWN_FOLDS`（白名單）＋`test_ui2_p3_evidence_preservation.py::test_render_policy_guard_has_teeth`；`test_ui2_contract_teeth_pending.py::test_me_page_audit_surface_exception_does_not_allow_evidence_expanders` | 未提供 |
| F17 | 🗂 | 資料頁空殼與新鮮度 →D-01／D-02；DT-01～06 | `test_ui2_drawer_browser.py::test_data_page_is_honest_not_wired_shell`（`ui2_browser`，預設不跑）；`test_ui2_guards.py` 掃描清單含 `src/services/ui2/data_page.py` | 部分已有（台股卡與位階兩項新鮮度）；其餘未提供 |
| F18 | 跨頁 | 五頁導覽 →SY-01 | `test_ui2_guards.py::test_only_five_pages`；`test_ui2_registration_and_boot.py::test_nav_has_exactly_the_five_pages`；`test_ui2_contract_teeth_pending.py::test_nav_is_exactly_five_pages_account_area_is_not_a_sixth` | 守衛 |
| F19 | 跨頁 | 資料語意恰五態 →SY-04 | `test_ui2_guards.py::test_dec124_data_semantics_are_exactly_the_five` | 守衛 |
| F20 | 跨頁 | 正式 app 不引用 UI2 | `test_ui2_registration_and_boot.py::test_production_app_does_not_reference_ui2` | 守衛（Production＝0） |
| F21 | 跨頁 | Real 軸只放行已接線欄位 →SY-07 | `test_ui2_real_feed.py::test_only_wired_fields_carry_data_across_injected_combinations`（`WIRED_PATHS`）；`test_ui2_guards.py::G2F_IMPORT_ALLOWLIST`（allowlist 變更須客戶另裁） | 守衛 |
| F22 | 跨頁 | 版面／viewport／真瀏覽器 →SY-08 | `test_ui2_batch2.py::test_real_browser_viewport_acceptance`；`tests/ui2_viewport/measure_viewport.py`＋`docs/vnext/newui2_batch{2,3,3b}/viewport_measurements*.json`；`test_ui2_drawer_browser.py`、`test_ui2_drawer_js_guard.py` | 量測證據依 DEC-137；真機／Safari／Cloud NV |
| F23 | 跨頁 | 主題網址白名單（theme∈light／dark，僅外觀） | `test_ui2_theme_url.py`；狀態與範圍見 `docs/BACKLOG.md` `R7-THEME-URL-1422` | 守衛（狀態以 BACKLOG 為準） |
| F24 | 跨頁 | 跨頁返回四個具名 session 鍵 | `test_ui2_r7_return_filter.py`；狀態與範圍見 `docs/BACKLOG.md` `R7-RETURN-KEYS-1426` | 守衛（狀態以 BACKLOG 為準） |

## 4. 缺口與阻擋（只引 ID，不解除）

| 缺口 | 證據索引 | 阻擋（ID） |
|---|---|---|
| 市場「資金與籌碼」不在 VM／畫面 | AUD M-18～M-21c | `I1144-WIRING-GATE`、DG-SCOPE／DG-COV／DG-PIT／DG-LIC（別名定義 AUD §6.0）、外資 L3 另案 |
| 5 張核心卡中除台股卡外皆未提供 | AUD M-11～M-15 | `NUI2-VIX-TWO-PATHS`、`VN1-PG-VIX-ASOF`、DEC-155 |
| 結論／主要風險／OneBrain／行動欄 | AUD M-04／M-07／M-08／M-16／T-05b／H-04 | `NUI2-AGGREGATOR-IMPL`、`NUI2-PORT-CONCLUSION-CLAUSES`、`NUI2-PORT-MAIN-RISK`、`NUI2-CONCLUSION-REAL-FEED`、`FUI-STAGE-G` |
| 🎯 精選／查一檔／搜尋 | AUD T-02～T-11 | `NUI2-REALFEED-SG-04-CANDIDATE-FACTORS`、`NUI2-PORT-INDUSTRY-RANK`、`I1144-DATA-STORAGE-DECISION` |
| 💼 資料路徑 | AUD H-01～H-09 | `NUI2-ME-ACCOUNT-REAL-GATE`、`NUI2-AUTH-CONTRACT-GATE`、`RC-VISIBILITY` |
| 👤 真登入／Sheet／Rule Registry | AUD U-01～U-07 | `NUI2-AUTH-CONTRACT-GATE`、`FUI-STAGE-F` |
| 🗂 帶真值的新鮮度總覽 | AUD D-01／D-02 | DEC-177 Q1～Q7（`DEC177-FRESHNESS-IMPL-DECISION-SHEET`）；`G2F_IMPORT_ALLOWLIST`／`WIRED_PATHS` 變更須客戶另裁 |
| R7 四軸（取得完整度／正確性／新鮮度／分析完整度）producer 不存在 | R7 §3 | `R7-4AX-PRODUCER-GATE`、`R7-4AX-PG-A`、`R7-4AX-PG-B`、`R7-4AX-PG-C`（未實作） |
| Cutover | `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §1.1／§1.2；RUNBOOK | `NUI2-CUTOVER`、`NUI2-REMOVAL-GATE` |
| Real 軸真瀏覽器量測、真機 | AUD §7.4 | `NUI2-ACC-REAL-DEVICE`、`NUI2-PREVIEW-CLOUD-STATE-FILES` |

## 5. 未驗清單（NV）

1. `ui2_browser` 道測試的結果（預設不跑；`ui2-browser-gate` 是否為 required check 未驗）。
2. Streamlit Cloud 部署實況：位階實值、狀態檔是否存在、正式 UI 是否接線。
3. 授權原文與 C 層：FinMind／TWSE／TPEX／MOPS／data.gov.tw／CBC／Yahoo／FRED。
4. parquet 內容與各資料集當前資料日（本文不維護）。
5. AUD／CAPMAP／MKT／LIC 各列內部正確性（本文只確認編號與少數引用存在）。
6. 「UI2 實際消費的事實只有三個」與「融資、板塊兩個 L3 無 UI2 caller」為 `grep` 全稱句，待非作者複核。
