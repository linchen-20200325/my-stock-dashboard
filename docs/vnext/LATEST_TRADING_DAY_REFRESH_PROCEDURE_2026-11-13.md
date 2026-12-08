# 台股資料更新程序與現況（現行版）

> **性質**：證據＋程序說明，**不是決策來源**（決策只在 `docs/DECISIONS.md`；未結事項只在 `docs/BACKLOG.md`）。檔名保留 `2026-11-13` 僅為既有引用路徑不斷，內容為現行版。
> **現況數值（資料最後日、列數、workflow 啟停、PR 狀態）不在本文維護**：定義唯一在 `docs/PROJECT_STATE.md` 與 GitHub LIVE；本文只留不隨時間變動的機制、判讀與查證方式。行號會漂移，本文一律引用「檔案＋符號」。

## 1. 查證方式與穩定判讀

| 要查什麼 | 怎麼查（唯讀） |
|---|---|
| main 三資料集最後日、列數 | `git show origin/main:data_cache/twii_ohlcv.parquet`（同法讀 `finmind_inst`、`finmind_margin`）；`git show origin/main:data_cache/metadata.json` 看各資料集 `last_updated`、`last_error`、`fetch_outcome`（metadata 只自述資料集更新，**不是現行健康證明**） |
| workflow 啟停與最近 run | `gh api repos/{owner}/{repo}/actions/workflows` 看 `state`；`gh api …/actions/workflows/{id}/runs` 看最近 schedule run |
| #1124／#1125／#1126 | 皆 closed、未合併（客戶方案 B，2026-11-15）；分支 `auto/data-macro-history` 為舊 cron 產物；不解除 DEC-175／179／183／185／187 的限制 |
| 台股卡是否過期 | `as_of`＝parquet `date` 最大值；`age_days > 7`（`shared/staleness.py` `STALE_DAYS_DAILY`）即標過期 |

穩定判讀（不隨日期變）：
- 舊三支 cron（`update_macro_history`、`update_sector_flow`、`update_macro_forward_test`）為 `disabled_manually`；恢復條件 DEC-185 **未裁示**；DEC-231 明文「舊三支不恢復，以新窄排程取代」。`update_forward_test`、`recalibrate_macro` 為另外兩支，不在此列。
- 官方 TWSE 管線（DEC-231／DEC-238）：`publish_official_twse_daily.yml` 的 **schedule 觸發＝真跑**（cron `23 9 * * 1-5`，UTC 09:23＝台北 17:23，平日；無 dry_run），僅手動 `workflow_dispatch` 的 `dry_run` 預設 `true`；已有開啟中資料 PR 則不取數（fail closed）。`update_official_twse_cache.yml` 僅手動。`merge_official_twse_data_pr.yml` 為窄範圍自動合併，job 層 `MERGE_LIVE` 為 `'false'` 時只記 would-merge、不實際合併。寫入範圍僅 `data_cache/official/`。UI2 `real_feed` **尚未**接官方鏈。官方鏈取證回讀見 #1199 c7480646644。
- Cloud 部署版本 NOT VERIFIED（DEC-233）；Cloud 更新需客戶手動 Reboot（客戶陳述）。

## 2. 舊 macro-history 發布鏈機制（FACT；目前 workflow 停用，供重新啟用或比對時使用）

| 項 | 行為（`.github/workflows/update_macro_history.yml`、`scripts/update_macro_history.py`、`scripts/publish_data_pr.py`） |
|---|---|
| 觸發與輸入 | `cron '0 9 * * *'`（含週末）＋`workflow_dispatch`；inputs 僅 `bootstrap`（預設 'false'）、`years`、`dry_run`；無起訖日／force／job 選擇。只有字面 `'true'` 才生效。 |
| 權限 | `contents: write`＋`pull-requests: write`；**無** `actions: write`；token＝`GITHUB_TOKEN`；concurrency group `data-publish-macro-history`、`cancel-in-progress: false`；無 `timeout-minutes`。 |
| 增量 | `start＝main 最後日＋1`，抓 [start, today]（today＝runner 主機日，Actions 為 UTC），腳本層只追加不覆寫；腳本一律 `return 0`，失敗只寫 metadata `last_error` 與 PR body。 |
| volume | `volume==0 且 high>low` 設 NaN（`fetch_twii` 內 sanity）。**成交量不可當完整性判準**；UI2 不讀 volume。 |
| 無收盤後檢查 | 無「收盤後才抓」檢查；早抓的 K 棒不會被覆寫，讀取端以 `fetched_at` 早於該日台北 17:00 判 `INCOMPLETE_BAR`（`shared/twii_ohlc_contract.py` `TWII_BAR_TRUSTED_AFTER_TAIPEI_HOUR=17`；該檔自述 `fetched_at` 不是 PIT 可得時間證據）。 |
| 寫入範圍 | `metadata.json`、twii／inst／margin／m1m2／tw_pmi parquet、`macro_last_good/`；與 sector-flow、forward-test 不重疊。 |
| 發布 | 固定分支 `auto/data-macro-history`；一般 push；`_guard` 禁 force／`+refspec`／rebase／`reset --hard`／`gh workflow`／`gh pr merge`／動 protection；分支已存在則 `checkout -B origin/<branch>`＋`merge --no-edit origin/main`（衝突 abort exit 1）；PR `--base main`、非 draft。**無自動合併**。 |
| union（fail-closed） | 舊非 null 而新為 null／缺欄、或兩邊非 null 但不同 → `PublishError` exit 1；舊 null→新值採新；揮發欄（`VOLATILE_JSON_KEYS`、`VOLATILE_PARQUET_COLS`）取舊值，僅揮發欄變動時還原工作樹、不開 PR。 |
| 來源 | twii＝Yahoo `^TWII` chart（`source`＝`Yahoo:^TWII:chart`）；inst／margin＝FinMind 直連；Fetch 步驟注入 `PROXY_URL`、`FINMIND_TOKEN`、`NAS_BASE_URL`、`NAS_API_KEY`（只列名稱；secrets 是否有值 NOT VERIFIED）。缺 `PROXY_URL` 靜默直連；缺 `FINMIND_TOKEN` 跳過 inst／margin 並寫 `last_error`，皆不使 job fail。 |
| CI 觸發 | 發布腳本刻意不 dispatch pr-check（`GITHUB_TOKEN` 產生的事件不觸發 required checks）；需有權限者於同 head 觸發。`merge_official_twse_data_pr.yml` 為與之相反的窄例外（含 `actions: write`、dispatch `pr-check.yml` 並輪詢），僅限 `auto/data-official-twse` 與 `data_cache/official/` 白名單。 |

## 3. 手動觸發行為（僅說明；任何觸發須客戶授權，AI 不代做）

| 輸入 | 行為與風險 |
|---|---|
| `dry_run=true` | 照常連外取數，只跑 detect／classify 與 `git ls-remote`，不 commit／push／PR；綠燈**不能**推出真實執行不會 `PublishError`。 |
| 全預設 | 真實發布：commit／push／開或更新 PR、重寫 PR body；main 不前進。若來源對已入庫日期給不同值或新值為空，之後每次排程皆紅，須關 PR 並刪分支（**不可逆**，`PROJECT_RULES.md` 不可逆操作條款）。早於收盤後執行可能鎖入未完成 K 棒。 |
| `bootstrap=true` | 整檔覆寫、改寫全歷史 `fetched_at`；**禁止用於「更新到最新日」**（`docs/DECISIONS.md` DEC-180／DEC-182）；隱性重建（`finmind_m1m2` sanity 不過、既有檔讀取失敗）亦會重抓。 |

目前舊 workflow 為停用狀態，上列三種觸發須先重新啟用（客戶權限）。

## 4. 「最新有效交易日」判準

至少同時滿足：① 是交易日（repo 無靜態休市表，`tests/fixtures/twse_holiday_schedule_115_synthetic.json` 為合成資料；權威曆 NOT VERIFIED）；② 來源已發布（Yahoo EOD 約翌日 04:00 台北；TWSE 17:00 後可信）；③ 通過 UI2 日 K 契約（上節）；④ OHLC 有效且 `high ≥ max(open,close)`、`low ≤ min(open,close)`、日期唯一遞增；⑤ 價格自洽**不等於**真實（外部真值對帳未做）。Risk Cap 語境另依 DEC-070 Q2：缺 `^TWII` 必要 K 棒要 Fail-Stop，不以前一交易日頂替。

## 5. UI2 對純資料檔更新的行為

- 路徑：`real_feed._read_twii` → `market_twii_view_service.get_twii_trend_view` → `load_twii_close` → `compute_cache_staleness`；`as_of` 取 parquet `date` 欄最大值（非 metadata）。
- `age_days`：`get_twii_trend_view` 每次呼叫只取一次台北今日（Issue #1202）並傳入；`compute_cache_staleness` 未傳 `today` 時才退回主機日。`age_days > 7` 才 `is_stale`。Cloud 上是否生效 NOT VERIFIED。
- 日 K：任一根不合格 → 整張日 K 降級為灰色字樣，卡片不受影響；期間切換 20／60 日（預設 20）。
- 純資料更新不需改 code／測試／守衛（INFERENCE，未執行）：viewport 證據 `source_hash` 涵蓋 `src/ui2/**/*.py`、`app_ui2.py`、`tests/ui2_viewport/measure_viewport.py`，不含 `data_cache`。

## 6. 仍有效的義務、Gate 與禁止路徑

| 項 | 現況（出處以 `docs/DECISIONS.md`／`docs/BACKLOG.md` 為準） |
|---|---|
| DG-LIC／DPE-3 | HOLD。DEC-205（DG-LIC＝A）：先查官方原始資料集頁與條款原文、逐資料集三層證據，不得以客戶承擔風險取代授權。DEC-231／DEC-238 僅對 TWSE／TPEx 官方 OpenAPI 給專案層授權；Yahoo、FinMind 不在其內。 |
| DG-PIT／DG-COV／DG-SCOPE／`I1144-WIRING-GATE` | 未解除。DG-PIT＝B＋X（DEC-205，僅唯讀取證）；DG-COV＝DEC-215 方案 B（母體口徑，不解鎖其他 Gate）。 |
| DEC-156 A | 不核准新 live API、cron、publisher 或第二個 writer；窄例外僅 DEC-231／DEC-238 的官方 TWSE／TPEx 管線。 |
| 外資可疑值 | inst 2026-11-11／11-12（−7.66、−6.85 億）NOT VERIFIED，未進 main；追蹤：BACKLOG `DEC181-INST-1111-1112-ANOMALY`。 |
| DPE-6／DPE-7 | Cloud 設定頁證據待客戶提供（否則 NV）；DPE-7 11-19 檢查點後結果無法驗證。 |
| 禁止路徑 | 直推 main（branch protection）；關 PR＋刪分支重建（不可逆）；只含 twii 的新發布流程（DEC-156 A）；bootstrap／回補；讓 New UI2 呼叫 NAS 或 L1 抓取程式；AI 自行觸發任何抓取、bootstrap、回補、手動 `workflow_dispatch`。 |

## 7. 本文件不構成授權

不授權觸發任何抓取／bootstrap／回補／手動 dispatch；不授權合併、關閉、rebase 任何 PR；不解除任何 Gate／HOLD；不授權修改 NAS／Proxy／Secrets、Branch Protection、Actions 設定、`app.py`／`app_ui2.py`、資料契約或 UI；不得被引用為「部署追蹤 main」「Cloud 自動部署」「已 QA PASS」「資料已更新」。

## 8. NOT VERIFIED

secrets 有無值、Actions 核准設定、branch protection、停用 workflow 的時點與依據、Cloud 實際部署 commit、外部行情（Yahoo／證交所）對帳、交易日曆權威來源、純資料更新是否不需改測試（未執行）。
