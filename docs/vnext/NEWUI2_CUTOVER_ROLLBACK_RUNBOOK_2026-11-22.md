# New UI2 切換與回退操作手冊（Runbook；docs-only）

## 檔頭

- **目的**：New UI2 切換前核對、停止條件、回退路徑、恢復後確認與 #1199 回存格式的現行操作依據，供 `NUI2-CUTOVER`／`NUI2-ROLLBACK` 批使用；並載明 UI2 查一檔旗標的停用與回退。
- **適用範圍**：Streamlit 入口 `app.py`（Legacy New UI nav4 預設／Old UI `?legacy=1`）與 `app_ui2.py`（New UI2 Preview）之間的切換與回退。
- **位階**：依 `CLAUDE.md` 入口 → `PROJECT_RULES.md`；切換條件以 `docs/vnext/NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md`（下稱 **MC**）§1／§2 為準；產品目標以 `docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md`（R7）為準。
- **事實基準**：`origin/main` `042acbf5`（#1447）。本文所有「現況」皆以該 SHA 以 `git`／`grep` 實查；切換當下須重取，不得沿用本文的 SHA。
- **性質**：操作手冊，**不是切換授權、不是 QA PASS、不是「可切換」**。不改 runtime／Cloud／Secrets／OAuth，不刪碼。

## 狀態聲明

| 項目 | 狀態 |
|---|---|
| Cloud 部署 SHA／Main file／entrypoint 映射 | **NOT VERIFIED**（repo 內無 Cloud 設定頁證據，僅客戶轉述） |
| R1～R4 實機回退演練 | **NOT RUN** |
| slow lane（`pr-check.yml` job `slow-tests`，第 53 行） | `continue-on-error: true`；紅燈不擋 merge，須人工核對，不得以「CI 通過」代替 |
| `?ui=1` 回退入口、G11 路由毒化守衛 | **未實作**（`app.py` 無 UI2 路由；`tests/` 無 G11 路由守衛） |
| production 預設 VM 0 個 capability marker 的 runtime 斷言 | **未實作**；僅有 `tests/test_ui2_guards.py` 的 `CAPABILITY_MARKER_ALLOWLIST` 靜態白名單；BACKLOG `NUI2-CAPABILITY-MARKER-CUTOVER-ZERO` 規定切換前清零 |
| System Action Aggregator | L0 `shared/system_action_contract.py`、L3 `src/services/system_action_aggregator.py` 已在 main，**未接任何 consumer**；M-A3／M-A4 未完成，UI2 動作欄仍為 `⬜ 尚未提供` |
| 保留之 Gate | `NUI2-CUTOVER`、`NUI2-ROLLBACK`（皆 open）、C1～C7、`?ui=1`、G11、P2、#1237（NAS，Draft／HOLD）、#1107、真持股／登入／Sheet、OneBrain 正式接線 |

## 1. 入口現況（事實）

| # | 現況 | 查證 |
|---|---|---|
| 1 | `app.py` 預設＝Legacy New UI（nav4）；`?legacy=1`＝Old UI（`?legacy=0` 清除，只認 `'1'`／`'0'`，旗標存 `session_state['_nav4_legacy']`） | `git grep -n _nav4_resolve_legacy -- app.py` |
| 2 | `app.py` 沒有任何 UI2 路由（無 `ui2`、無 `?ui=`） | `git grep -c -i ui2 -- app.py` 為 0 命中 |
| 3 | UI2 只從獨立入口 `app_ui2.py` 進入，一律 Real-data Preview；`app_ui2.py` 與 `src/ui2` 無小寫 `legacy` 路由字樣（不區分大小寫的命中僅為「不得 import Legacy UI」守衛註解） | `git grep -n 'legacy' -- app_ui2.py src/ui2` |
| 4 | 網址參數對 UI2 只有白名單 `theme`（`dark`／`light`，僅外觀）；其餘 query 不影響畫面 | `src/ui2/shell/app.py::run` 說明 |
| 5 | UI2 畫面無部署 commit 或版本字串，無法自證部署版本 | `git grep -n -E 'GIT_SHA\|APP_VERSION\|build_id' -- src/ui2 app_ui2.py` 空 |
| 6 | Cloud App 是否有 Main file＝`app.py` 的正式 App、owner、部署 commit | **NOT VERIFIED**；客戶轉述見 `docs/vnext/UI2_NO_DATA_ROOT_CAUSE_NAS_AND_DPE6_CLOUD_EVIDENCE_2026-11-13.md` §1（無日期、無 commit、無 owner） |

## 2. 切換前核對（缺任一＝停止）

| 類 | 核對項 | 提供者 | 現況 |
|---|---|---|---|
| 版本 | GitHub main SHA／切換 PR merge SHA | AI | main 可取；切換 PR 不存在 |
| 入口 | 每個 Cloud App 的網址、Repository（含 owner）、Branch、Main file、部署觸發 | 客戶／Cloud 管理員（貼設定頁，**不貼 Secrets**） | NOT VERIFIED |
| 部署 | 最近成功部署 commit 與時間 | 客戶／Cloud 管理員 | NOT VERIFIED |
| 證據 | C1～C6 各自 PR／報告＋獨立 QA | AI 彙整、獨立 QA | 依 MC §1.1 與 `docs/BACKLOG.md` `NUI2-CUTOVER` 列；本文不重評各關 |
| 守衛 | G11 路由毒化（毒化 UI2 後 `?ui=1`／`?legacy=1` 仍完整載入） | AI（切換 PR） | 未實作 |
| 守衛 | production 預設 VM 0 個 capability marker 的 runtime 斷言 | AI（切換 PR） | 未實作 |
| 回退 | `?ui=1` | AI（切換 PR） | 未實作 |
| 回退 | R1～R4 演練紀錄 | 客戶＋Cloud 管理員＋AI | NOT RUN |

## 3. 切換條件與停止條件

**切換條件（MC §1.1 C7）**：C1～C6 皆有 PR／報告證據＋獨立 QA；一次 PR 切換 `app.py` 預設；切換前 G11 路由毒化測試綠；前置必含 `NUI2-AGGREGATOR-IMPL`＋M-A3＋M-A4 完成（否則持股頁動作能力消失）。另 MC §7：production 預設 VM 須 0 個 `⬜ 尚未提供`；MC §1：不得先刪程式，切換後另進 Removal Gate（條件見 `NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md` §4；該檔節號變動時，本處同步更新）。

**驗收對象**：R7 §2 的五頁與導覽（市場／標的／持有／我的／資料與設定；桌機左導覽、手機上方五格）。

**停止條件（任一成立即不切；已切則依第 4 節回退）**：
1. C1～C7 或 MC §1.2 任一前置缺證據或無獨立 QA。
2. 部署 SHA 不可證（第 1 節第 6 項為 NOT VERIFIED）。
3. 回退未演練（R1～R4 無紀錄）。
4. G11 不存在或非綠；或切換 PR 的 slow lane 未綠。slow lane 為 informational，須在該 head 的 PR Check run 逐 step 核對 `Run AppTest (slow lane)` 的 conclusion（例如 `gh api repos/<owner>/<repo>/actions/runs/<run_id>/jobs`），不得以整體 run 成功代替。
5. 切換方式不是「一次 PR 切 `app.py` 預設」（例如把正式 App 的 Main file 改指 `app_ui2.py`）→ 停，另送客戶 Gate。這是保守規則（INFERENCE，非 MC 原文）：該方式繞過 `?ui=1`／`?legacy=1`。

## 4. 回退：誰執行、怎麼退

**角色**：客戶決定是否切換、回退、進 Removal Gate，未另指派時也執行 Cloud 操作；Cloud 管理員（身分 NOT VERIFIED，預設＝客戶）負責 Reboot、重新部署、改 Main file、確認部署 commit；**AI 只準備 revert PR、彙整證據、回存，不操作 Cloud、不改 Secrets／OAuth、不刪碼**（PR 依 `PROJECT_RULES.md` 第 10 節 Merge Gate：非作者 QA＋同 head CI）。

| 級 | 路徑 | 狀態 | 依據與限制 |
|---|---|---|---|
| R1 | Old UI：`?legacy=1`（`?legacy=0` 清除） | 已實作、已測（測試層）、未實機 | `app.py::_nav4_resolve_legacy` 0 import、耐 OAuth callback 清 query；測試 `tests/test_nav1_app_routing.py`（`TestLegacyMode`、`TestLegacyPathRunsNoNav4Code`）。守的是 nav4，不是 UI2；只在 Main file＝`app.py` 的 App 有效，`app_ui2.py` App 加 `?legacy=1` 無作用 |
| R2 | Legacy New UI：`?ui=1` | 未實作 | MC §2 暫定；切換前 Legacy New UI 即 `app.py` 預設 |
| R3 | G11 毒化守衛 | 未實作 | MC §2、§6；切換 PR 必備；是守衛，不是回退級別 |
| R4-a | revert 切換 PR（`app.py` 預設一行切回） | 未實作（尚無切換 PR） | AI 開 revert PR → fast lane 綠＋人工核 slow lane＋非作者 QA → merge（條件依 `PROJECT_RULES.md` 第 10 節 Merge Gate；驗收職責依第 36.4 節）→ Cloud 管理員 Reboot（需手動屬客戶陳述，未實測）→ 第 5 節確認。涉及 production／Cloud 的回退操作屬客戶本人或客戶授權者的操作，AI 不得自行執行。UI2 不寫投資狀態、session key 限 `ui2_` 前綴，預期無殘留（INFERENCE，未實測） |
| R4-b | Cloud 端指回舊 Main file／舊 App 網址／Reboot 至舊 commit | 未實作（repo 外，無程序紀錄） | 前提是知道舊 App 設定與舊 commit（現況 NOT VERIFIED）；最快但不留 repo 證據，事後須補第 5 節 |

**OAuth 揭露**（MC §2，未實機）：切換後登入回呼落地即預設入口，帶 `?ui=1`／`?legacy=1` 者登入後可能回到 UI2；R1 的 session 旗標設計可緩解，Cloud 實機 NOT VERIFIED。

## 5. 原入口恢復後的確認與證據

### 5.1 通用確認項

| 確認項 | 應留證據 | 由誰 |
|---|---|---|
| 正式網址（不加參數）呈現預期 UI；`?legacy=1` 呈現 Old UI | 兩張截圖（遮蔽 NAS 網址／主機名） | 客戶 |
| 部署 commit（依路徑不同，見 5.2） | Manage app 的 commit 前 7 碼＋時間；AI 附 `git rev-parse origin/main` | Cloud 管理員＋AI |
| 資料日與回退前一致或更新 | 截圖或文字 | 客戶 |
| 持股頁動作欄、OAuth 登入態、側欄連線狀態正常 | 截圖；異常逐項列出 | 客戶 |
| UI2 未寫入 Sheet／投資狀態 | 讀碼依據 MC §2；實機 NOT VERIFIED 須明寫 | AI |

### 5.2 逐路徑確認表

| 項 | R1 `?legacy=1` | R4-a revert 切換 PR | R4-b Cloud 端指回舊 Main file／舊 App |
|---|---|---|---|
| 適用前提 | Main file＝`app.py` 的 App；該 App 是否存在＝NOT VERIFIED | 已有「切換 `app.py` 預設」的 merge PR；**現況不存在，無可 revert 對象** | 知道舊 App／舊 Main file／舊 Branch 設定；現況 NOT VERIFIED |
| 操作者與參數 | 使用者／客戶於網址加 `?legacy=1`；清除用 `?legacy=0`（空值亂值維持現旗標）；無 Cloud 操作 | AI 開 `git revert <切換 merge SHA>` PR（非作者 QA＋同 head CI＋branch protection）；merge 後由 Cloud 管理員 Reboot | Cloud 管理員於設定改 Main file／Branch，或改用舊 App 網址 |
| 預期入口 | Old UI（舊 7 頁籤）；`?legacy=0` 回預設 Legacy New UI 四頁 nav4 | `app.py` 預設回切換前行為＝Legacy New UI nav4（INFERENCE）；`?legacy=1` 仍為 Old UI（MC §2 規定保留） | 取決於恢復到哪個 Main file：`app.py`→同左；`app_ui2.py`→New UI2 Preview（Real-data、唯讀）。實際指向 NOT VERIFIED |
| 目標 SHA | 無 SHA 變更；核「原 `app.py` 部署 commit」，來源＝Cloud 管理員 | revert PR 的 merge SHA＝回退後 `main` SHA；另記被 revert 的切換 merge SHA | 舊 App 的 Main file／Branch 與其最近成功部署 commit（含時間）；不假設等於 `main` SHA |
| 確認證據 | 無參數入口與 `?legacy=1` 入口截圖；部署 commit 前 7 碼＋時間；資料日 | 同左，加 revert PR 號與 merge SHA；部署 commit 前 7 碼須＝merge SHA 前 7 碼（看不到則 NOT VERIFIED） | Cloud 設定頁（遮蔽 Secrets）Repository／Branch／Main file；部署 commit；入口截圖；資料日；事後 #1199 回存 |
| 狀態 | 已實作、已測（測試層）、未實機；演練 NOT RUN | 未實作；演練 NOT RUN | 未實作；演練 NOT RUN |

### 5.3 #1199 回存格式（⛔ 不得含 Secrets、API Key、Token、密碼）

```
【UI2 回退回存】日期時間（台北）：…
觸發原因：…（停止條件第 _ 項／實機異常）
回退級別：R1／R4-a／R4-b（R2 未實作不可選；R3 為守衛、非回退級別）；執行者：…
GitHub main SHA：…；revert PR：#…（無則寫「無」）
Cloud App 網址前綴：…；Main file：…；部署 commit 前 7 碼：…（看不到寫 NOT VERIFIED）
資料日：…；截圖：入口／?legacy=1／持股頁
未驗項目：…
```

## 6. 最重要缺口（未解除前不得切換）

| # | 缺口 | owner | 解阻證據 |
|---|---|---|---|
| 1 | 部署真相不可證：Cloud 設定頁（owner／Main file／部署 commit）只有轉述，且不確定是否仍有 `app.py` 正式 App；UI2 畫面無版本字串 | 客戶／Cloud 管理員 | 各 App 設定頁四欄（Repository＋owner、Branch、Main file path、網址前綴）＋最近成功部署 commit 前 7 碼與時間；⛔ 不含 Secrets |
| 2 | 回退程式路徑未建：`?ui=1`、UI2 版 G11、可 revert 的切換 PR 皆未實作；R1 只在 `app.py` App 有效；slow lane 不擋 merge | `NUI2-CUTOVER` 批（需授權） | 切換 PR＋G11 綠＋非作者 QA |
| 3 | 前置與演練全缺：Aggregator 未接 consumer（M-A3／M-A4 未做）；R1～R4 全 NOT RUN；Cloud Reboot 未實測 | 客戶＋Cloud 管理員＋AI | 演練紀錄依第 5.3 節回存 |

未取得上列證據前，R1／R4-a／R4-b 的 SHA 映射全標 NOT VERIFIED，R1～R4 演練全標 NOT RUN，不得宣稱已驗。

## 7. 未解 Gate 一覽

`NUI2-CUTOVER`（open）、`NUI2-ROLLBACK`（open，前置＝`NUI2-CUTOVER`）、C1～C7、G11、`?ui=1`、M-A3／M-A4／M-A5／M-A6、P2（A2 來源權利／A3 I1144-DG-SCOPE 接線／A4 收盤口徑）、#1237（NAS，Draft／HOLD）、#1107、真持股／登入／Sheet、OneBrain 正式接線。**本文件對以上任何一項皆無授權效力。**

## 8. UI2 旗標與停用回退

### 8.1 旗標清單（`app_ui2.py`；Cloud 實際狀態 NOT VERIFIED）

| 旗標 | 讀取 | 判讀 | 預設 | 作用 |
|---|---|---|---|---|
| `ui2_lookup_input`／`UI2_LOOKUP_INPUT` | `_read_lookup_flag`：先 `st.secrets`，否則環境變數；讀取失敗＝該來源不存在，不會因失敗而開啟 | 字串 `'1'`／`'true'`（大小寫不拘、去首尾空白）才開 | 關 | 標的頁頂端查一檔輸入（`st.form`，`ui2_` 前綴）；僅驗證代號格式，不接資料、不顯示價格 |
| `ui2_diag_enabled`／`UI2_DIAG_ENABLE` | `_read_diag_flag`：同上順序 | 同上 | 關 | 資料頁連線診斷 |
| `UI2_OFFICIAL_MARKET_DAY` | `_read_market_day_opt_in`：只讀環境變數 | 精確 `"1"` | 關 | 大盤當日資料（單次明示按鈕；本機隔離例外）。Streamlit 載入 `secrets.toml` 時頂層純量鍵會提升為同名環境變數，故 secrets 頂層同名鍵等同設環境變數；Streamlit Cloud 實際行為 NV |
| `UI2_LOCAL_OHLCV_DIR`、`UI2_LOCAL_FINMIND` | `_read_local_ohlcv_opt_in`：只讀環境變數 | 前者去空白後非空；後者精確 `"1"` | 關 | 本機日 K 查詢 opt-in（僅本機；不轉傳憑證） |
| secrets 區段 `[ui2_holdings_readonly]` | L3 `src/services/ui2_holdings_readonly_service.py` 每次呼叫自行判斷；`app_ui2.py` 不讀 secrets | 區段缺／`enabled` 非開／欄位不合法＝未設定態 | 關 | 個人持股唯讀接入（P3）；開啟屬真持股／登入／Sheet Gate，本文不授權 |

開關只經參數注入 L5（`src/ui2/shell/app.py::run`）；L5 不讀 secrets／環境。repo 內 `.streamlit/`、`.github/`、`requirements.txt` 皆未設定上述任一旗標。

### 8.2 停用與回退（以 `ui2_lookup_input` 為例）

- 回退＝關閉旗標，不需改 code：移除（或設為非 `'1'`／`'true'`）Cloud Secrets 的 `ui2_lookup_input` 與環境變數 `UI2_LOOKUP_INPUT`，Reboot／重新部署使其生效（Reboot 需求屬客戶陳述，未實測）。這是 Cloud 管理員操作，AI 不改 Secrets。
- 旗標關閉時的畫面由 `tests/test_ui2_lookup_p1.py` 對照 `tests/fixtures/ui2_lookup_p1_flag_off_golden.json` 守衛（測試層證據，**非 Cloud 實機驗證**）。其餘旗標關閉後的回退證據本文未逐一驗證（NV）。
- ⛔ 不得在任何正式環境啟用旗標；開啟旗標本身需另行裁示（真報價屬 P2，HOLD）。

## 9. 限制與揭露

- 本文為文件整理，未經 Cloud 實機驗證；所有「現況」為 `origin/main` `042acbf5` 的讀碼與 `grep` 結果。
- 未重評：C1～C7 各關最新狀態（以 MC 與 BACKLOG 為準）、Cloud 任何設定、旗標 ON 時的完整行為。
- 文件落地不等於切換授權、不等於可切換。
