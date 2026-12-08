# VN1-STORE 憑證設定規格（System Risk Cap 系統歷史 Sheet：寫入端／讀取端身分）

> **性質**：憑證與權限邊界規格。**不是 production 寫入核准、不是每日排程核准。** `shared/risk_cap_history_policy.PRODUCTION_WRITE_APPROVED` 現況為 `False`。
> **依據**：`docs/DECISIONS.md` DEC-063／064（G1／G2／G3）、DEC-065（權限測試例外）、DEC-066（首次人工寫入有條件核准、Daily Schedule NOT APPROVED、Fail-Stop）、DEC-070。待辦與重開條件見 `docs/BACKLOG.md`（`VN1-PG-*`、`VN1-STORE-PROD`、`VN1-G3-FU-1`）。
> **誠實揭露**：GCP／GitHub 設定端（WIF condition、Environment、Sheet 分享、SA key 數量、Streamlit secrets 內容）全為客戶回報或總管轉述，repo 內無測試可驗；本檔是這些設定的唯一書面紀錄。run 號與 PASS 結論沿用 DECISIONS／BACKLOG 記載，未於本次重查。
> ⛔ 任何 key、`private_key`、完整 JSON、Sheet ID 不得進入對話、issue、PR、commit、log。

---

## 1. 客戶裁示摘要（原文見 DEC-064）

| 項目 | 裁示 | 落點 |
|---|---|---|
| G1 寫入端 | GitHub OIDC ＋ Workload Identity Federation（WIF）；專用 `risk-cap-writer` SA；**禁止建立 writer JSON key** | 第 2、4 節 |
| G2 讀取端 | 獨立 `risk-cap-reader` SA ＋ 唯讀 JSON key；只讀 System Risk Cap 專用 Sheet；不與 writer 共用身分 | 第 2、4 節 |
| G3 既有 `GCP_SERVICE_ACCOUNT_JSON` | 只核准調查，不核准修改（不輸出 secret、不刪除／輪換／替換、不改每日持股推播） | 第 7 節、`VN1-G3-FU-1` |
| 共同原則 | 兩支 SA 不得取得個人持股 Sheet；不得沿用 fund-nav；與 holdings Sheet 完全隔離；上線前反向權限測試；正式每日寫入未核准 | 第 3、5 節 |

## 2. 架構

```
【寫入端（GitHub Actions，無 key）】
 job（main、指定 workflow 檔、Environment production-risk-cap、workflow_dispatch）
   │ 1. GitHub OIDC ID token（job 層 id-token: write）
   ▼
 Google STS：WIF pool `stock-dashboard-github` / provider `github-actions`
   │ 2. issuer＝https://token.actions.githubusercontent.com；attribute-condition 六條（8.7）
   ▼
 IAM Credentials：以 principalSet（attribute.repository_id）impersonate `risk-cap-writer`
   │ 3. writer SA 上只有一條 roles/iam.workloadIdentityUser；無專案層 role
   ▼
 短效 token，scope＝https://www.googleapis.com/auth/spreadsheets
   │ 4. 只對 System Risk Cap Sheet 有「編輯者」（Sheet 分享）
   ▼
 System Risk Cap Sheet（工作表 `risk_cap_daily`）

【讀取端（Streamlit Cloud，唯讀 key）】
 Streamlit secrets `[risk_cap_history_reader]`（scope spreadsheets.readonly）→ 只對該 Sheet 有「檢視者」

【隔離】個人持股 Sheet：兩支新 SA 皆不被分享；不沿用 GCP_SERVICE_ACCOUNT_JSON／[gcp_service_account]／fund-nav。
```

專案 ID `mystock20260823`、專案編號 `847745640234`；pool／provider／SA email 見 `.github/workflows/risk_cap_history_poc.yml` 與 `shared/risk_cap_history_policy.py`（`WRITER_SA_EMAIL`、`READER_SA_EMAIL`），皆非 secret。

**不變式**
- writer 沒有任何 key；GitHub 端不放任何 Google 金鑰。
- 兩支 SA 無專案層 IAM role；對 Sheet 的權限只靠 Sheet 分享。
- scope 最小：writer 只開 `spreadsheets`（不開任何 Drive scope，含 `drive.file`）；reader 只開 `spreadsheets.readonly`。
- reader 與 writer 完全分開：兩支 SA、兩種憑證機制（WIF vs key）、兩種 Sheet 角色。
- 用數字 ID 而非名稱（名稱可被重用）。

### 2.1 GitHub repository 識別值（公開）

| 值 | 內容 |
|---|---|
| `REPO_ID`（repository_id） | `1241930464` |
| `OWNER_ID`（repository_owner_id） | `285537060`（owner `linchen-20200325`） |

自行複查：`https://api.github.com/repos/linchen-20200325/my-stock-dashboard` 的 `id` 與 `owner.id`。

## 3. 共同權限原則

| 原則 | 落實 | 驗證 |
|---|---|---|
| 兩支 SA 不得取得個人持股 Sheet 權限 | 只分享到 System Risk Cap Sheet | 5.2 R1、R2；C6 |
| 不得沿用 fund-nav | 兩支 SA 新建；不使用 fund-nav 任何 SA、key、pool／provider | C4 |
| 與 holdings Sheet 完全隔離 | 獨立 Sheet；Sheet ID 用獨立 secret `RISK_CAP_HISTORY_SHEET_ID` | R1、R2 |
| 上線前反向權限測試 | R1～R5（已通過，5.4） | 第 5 節 |
| 正式每日寫入未核准 | `PRODUCTION_WRITE_APPROVED=False`；禁 `schedule:` | 8.9、8.11.5 |

不論 `GCP_SERVICE_ACCOUNT_JSON` 是什麼，本規格一律不碰：不修改／刪除／輪換／停用 fund-nav、不影響每日持股推播、不把它當 Risk Cap writer 或 reader。

---

## 4. 設定步驟（客戶於 Google Cloud Shell 執行；已完成，供重建與稽核）

> ⛔ 整個過程不要把 key 內容、`private_key`、完整 JSON 貼到聊天、AI、issue、PR 或 commit。

### 步驟 0｜確認專案（顯示名稱 ≠ 專案 ID）

```bash
gcloud projects list --format="table(projectId,name,projectNumber)"
export PROJECT_ID="mystock20260823"
export PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"
export REPO_ID="1241930464"; export OWNER_ID="285537060"
export REPO_FULL="linchen-20200325/my-stock-dashboard"
export WRITER_SA="risk-cap-writer@${PROJECT_ID}.iam.gserviceaccount.com"
export READER_SA="risk-cap-reader@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud config set project "$PROJECT_ID"
```

Cloud Shell 重連後 `export` 變數會消失，需重跑。不得使用 fund-dashboard／fund-nav 所在專案。

### 步驟 1｜啟用 API

```bash
gcloud services enable iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com sheets.googleapis.com cloudresourcemanager.googleapis.com
```

### 步驟 2｜建立兩支 service account（不給任何角色）

```bash
gcloud iam service-accounts create risk-cap-writer --display-name="System Risk Cap writer (GitHub OIDC/WIF, no key)"
gcloud iam service-accounts create risk-cap-reader --display-name="System Risk Cap reader (read-only)"
```

⛔ 不執行任何 `gcloud projects add-iam-policy-binding … serviceAccount:risk-cap-…`。

### 步驟 3｜WIF pool 與 GitHub OIDC provider

現行名稱：pool `stock-dashboard-github`、provider `github-actions`。attribute mapping 5 項：`google.subject=assertion.sub`、`attribute.repository_id`、`attribute.repository_owner_id`、`attribute.ref`、`attribute.workflow_ref`（各對應同名 assertion）。attribute condition 現行六條見 8.7。

- **workflow 檔名變更須同步更新 condition**（否則新 workflow 被拒；安全方向的失敗）：
  ```bash
  gcloud iam workload-identity-pools providers update-oidc github-actions \
    --location=global --workload-identity-pool=stock-dashboard-github \
    --attribute-condition="<完整新條件，以修改前 describe 原文為底>"
  ```
- provider 完整資源名稱（寫在 workflow，非 secret）：
  `gcloud iam workload-identity-pools providers describe github-actions --location=global --workload-identity-pool=stock-dashboard-github --format="value(name)"`

### 步驟 4｜只在 writer SA 綁定 workloadIdentityUser

```bash
gcloud iam service-accounts add-iam-policy-binding "$WRITER_SA" \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/stock-dashboard-github/attribute.repository_id/${REPO_ID}"
```

只做在 writer；reader 上不綁（reader 不得被 GitHub 冒用）。principalSet 以 `repository_id` 為 pool 範圍，因此同 pool 另開 provider 無法收口（8.7）。

### 步驟 5｜只為 reader 建 JSON key

⛔ 絕不對 writer 執行 `keys create`（G1）。

```bash
gcloud iam service-accounts keys create "$HOME/risk-cap-reader-key.json" --iam-account="$READER_SA"
```

轉成 Streamlit secrets TOML 片段，只在自己的畫面顯示後貼到步驟 8；貼完立即刪檔：

```bash
shred -u "$HOME/risk-cap-reader-key.json" 2>/dev/null || rm -f "$HOME/risk-cap-reader-key.json"
```

key 只放 Streamlit secrets；不放 GitHub secrets、本機、信件、對話。若被組織政策 `iam.disableServiceAccountKeyCreation` 擋下：停下回報，不得自行關閉政策（DEC-009）。

### 步驟 6｜System Risk Cap Sheet 與分享

1. 以客戶帳號新建獨立試算表（`System Risk Cap History`）；第一個工作表改名 `risk_cap_daily`（大小寫一致）。
2. 共用：writer SA＝編輯者；reader SA＝檢視者；取消「通知使用者」；「一般存取權」維持「限制」。
3. Sheet ID 取自網址 `/d/` 與 `/edit` 之間。
4. ⛔ 不把兩支 SA 分享到個人持股 Sheet，也不在個人持股 Sheet 加此工作表。

### 步驟 7｜GitHub 設定

repo secret 只新增 `RISK_CAP_HISTORY_SHEET_ID`（Sheet ID）。WIF provider 資源名與 writer SA email 直接寫在 workflow。`RISK_CAP_HISTORY_WRITER_SA_JSON` 已退役、全 repo 不得再出現（守衛 `TestRetiredWriterKeyName`）。⛔ 不修改既有 `GCP_SERVICE_ACCOUNT_JSON`（G3）。

### 步驟 8｜Streamlit secrets（reader）

在現有內容之後追加（不改既有段落；名稱必須與 `[gcp_service_account]` 不同）：

```toml
risk_cap_history_sheet_id = "<步驟 6 的 Sheet ID>"

[risk_cap_history_reader]
# ← 貼上步驟 5 轉出的整段（type / project_id / private_key_id / private_key / client_email / …）
```

程式常數：`READER_SECRETS_TABLE='risk_cap_history_reader'`、`READER_SHEET_ID_SECRET_KEY='risk_cap_history_sheet_id'`（`shared/risk_cap_history_policy.py`）；讀取端 L3 `src/services/risk_cap_history_reader_service.py` 只讀這兩個名稱，無環境變數退路。客戶回報已貼；實際內容未查證。目前沒有任何畫面呼叫讀取服務（畫面接線須先過線框，DEC-003 ①），只有 `app.py` 一行 smoke hook（8.5）。

---

## 5. 最小權限驗證

### 5.1 正向測試

| ID | 測試 | 預期 |
|---|---|---|
| P1 | main、允許的 workflow 內經 WIF 取 writer token，對 `risk_cap_daily` append 測試列（測後清除） | 成功 |
| P2 | reader key、scope `spreadsheets.readonly` 讀 Sheet | 成功 |

### 5.2 反向測試（失敗才是通過）

| ID | 測試 | 預期 |
|---|---|---|
| R1 | writer token 讀個人持股 Sheet（只發唯讀 GET，永不對持股 Sheet 發改變內容的請求） | 403 或 404 |
| R2 | reader key 讀個人持股 Sheet | 403 或 404 |
| R3 | reader key 對 System Risk Cap Sheet 寫入 | 403（檢視者＋readonly scope） |
| R4 | 非 main 分支觸發同一 workflow 換 token | STS 拒絕 |
| R5 | 另一 workflow 檔（main 上）換 token | STS 拒絕（`workflow_ref` 不符） |

任何 2xx 都算失敗：立刻停下、移除該分享並回報。R4／R5 檔不得叫 `risk_cap_history_poc.yml`。

**WIF hardening（8.7）後**：R4／R5 的 job 沒有 environment，仍預期被拒，但無法再隔離 ref／workflow_ref 變因（被拒也可能只因缺 `environment` claim）；P1（`permission_test_writer`）實質退役（`VN1-PG-L-PTEST`）。10-20 的 PASS 證據在當時條件下仍有效。

### 5.3 設定檢查（Cloud Shell，唯讀）

| ID | 指令 | 預期 |
|---|---|---|
| C1 | `gcloud iam service-accounts keys list --iam-account="$WRITER_SA" --managed-by=user` | 空 |
| C2 | 同上，`$READER_SA` | 恰好 1 把 |
| C3 | `gcloud projects get-iam-policy "$PROJECT_ID" --flatten="bindings[].members" --filter="bindings.members:risk-cap-" --format="table(bindings.role,bindings.members)"` | 空 |
| C4 | `gcloud iam service-accounts get-iam-policy "$WRITER_SA"`／`"$READER_SA"` | writer 只有步驟 4 那一條；reader 無綁定；無 fund-nav 成員 |
| C5 | `gcloud iam workload-identity-pools providers describe github-actions --location=global --workload-identity-pool=stock-dashboard-github --format="value(attributeCondition)"` | 與 8.7 六條一致 |
| C6 | 人工：個人持股 Sheet「共用」清單 | 不含兩支 risk-cap SA |
| C7 | 人工：System Risk Cap Sheet「一般存取權」 | 限制 |

C1～C4、C6、C7 無自動測試，靠人工；修改 condition 前須取完整 describe 原文（C5 的 `--format` 只印 `attributeCondition`，不足以做完整備份）。

### 5.4 執行結果（2026-10-20，main `c01b74b9`；總管自 Actions log 查證）

| ID | 結果 | run／job | 觀測 |
|---|---|---|---|
| P1 | PASS | 39372770704／`permission_test_writer` | WIF 身分 `risk-cap-writer`；append→readback→delete→verify_gone ok |
| R1 | PASS | 39372770704 | 兩個持股 Sheet 讀取 → 403 |
| P2 | PASS | 39373289602／`permission_test_reader` | metadata 200、values 200、rows＝0 |
| R2 | PASS | 39373289602 | 兩個持股 Sheet → 403 |
| R3 | PASS | 39373289602 | append → 403 `ACCESS_TOKEN_SCOPE_INSUFFICIENT` |
| R4 | PASS | 39374189381／`wif_negative_r4`（暫時分支，已刪） | STS `400 unauthorized_client`，attribute condition 拒絕 |
| R5 | PASS | 39374562365／`risk_cap_wif_negative_r5.yml` | 同 R4 |

限制：(1) R3 只證 readonly scope，Viewer ACL 靠人工 C7；(2) P2 時表為空，不證既有歷史可讀；(3) R1 只測 GET；(4) 一次性測試 secret `RISK_CAP_READER_TEST_SA_JSON` 與測試 key 已清理（客戶回報；全檔只准出現在 poc workflow 的 `permission_test_reader` job，該 job 在 secret 已刪時拒絕執行）；(5) 測試 harness 保留供重現；(6) 全部 PASS 不是 production 授權。

---

## 6. workflow／code 現況清單

1. `id-token: write` 只在 job 層（`wif_auth_only`、`permission_test_writer`、`wif_negative_r4`、`production_write`，共 4 個）；頂層只有 `contents: read`；dry-run／reader／compute 無 id-token（守衛 `assert_workflow_guards`、`assert_gate_guards`）。
2. action 全部完整 40 字元 SHA 釘版＋`# vX.Y.Z` 註解：`google-github-actions/auth` v3.0.0 `7c6bc770dae815cd3e89ee6cdf493a5fab2cc093`、checkout v4.3.1 `34e114876b0b11c390a56381ad16ebd13914f8d5`、setup-python v5.6.0 `a26af69be951a213d495a4c3e4e4022e16d87065`（另 upload-artifact v4.6.2、download-artifact v4.3.0）。checkout `persist-credentials: false`。
3. `.gitignore` 含 `gha-creds-*.json`。
4. 寫入前置檢查查 WIF `external_account` 憑證檔（`load_writer_credentials_or_refuse`）；第一步仍是閘門 `PRODUCTION_WRITE_APPROVED`。writer 憑證只收 `external_account`、reader 只收 `service_account`。
5. 正式 workflow 若換檔名，須先依步驟 3 更新 attribute condition。
6. 碰 Sheet 的 job 共用字面 group `risk-cap-history-sheet-write`（8.3）。
7. 驗證計畫已執行（5.4）。
8. `PRODUCTION_WRITE_APPROVED` 只能在客戶另裁示後改為 `True`（DEC-066 A：一次性窗口，獨立 PR；首次嘗試後不論成敗立即以獨立 PR 改回 `False`）。窗口已於 2026-10-22 Fail-Stop 關閉，旗標現為 `False`。
9. 只准 `workflow_dispatch`；任何 VN1 workflow 禁 `schedule:`／cron。

---

## 7. 未決／未驗證

| 項目 | 現況 |
|---|---|
| G3 調查 | `GCP_SERVICE_ACCOUNT_JSON` 是否為 fund-nav SA（客戶推測）；使用處（單組 grep，非窮舉）：`.github/workflows/push_holdings_daily.yml`、`scripts/push_holdings_daily.py`（經 `src/data/portfolio/gsheet_sa_reader.py`，scope `spreadsheets.readonly`）、手動診斷腳本 `scripts/diagnose_etf_total_return_fix.py`。判定所屬專案：客戶開個人持股 Sheet →「共用」，看 `*@<專案ID>.iam.gserviceaccount.com` 那列（只回報 email／專案 ID）。⛔ 禁止修改／刪除／輪換／停用既有 key。追蹤：`VN1-G3-FU-1` |
| `drive.file` | 不使用（守衛 `test_writer_scopes_only_two_values`） |
| quota project | 未實測（預期計在 SA 所屬專案） |
| STS／IAM Credentials 費用 | 未查證；不得當事實引用 |
| Streamlit Cloud 無 workload identity | 文件中找不到，非官方否定；故 reader 用 key |
| `google.subject` 長度 | 推論低於 127 bytes，未實測 |
| WIF 正向換 token（`production_write`） | 從未實測（首寫 Fail-Stop）；是首寫 Gate 的前置事實 |
| 8.7 未驗證四項 | claim 缺席時 STS 回應字樣；Environment 核准後 claim 不變；SA 綁定逐字內容；`production_write` 正向換 token |
| `allowedAudiences` | 客戶唯讀確認未執行（8.2） |
| Environment secret 搬遷 | `RISK_CAP_HISTORY_SHEET_ID` 是否移到 Environment 層：另行確認，不在 DEC-066 範圍 |
| Node 20 action pin bump | 屬日後 pin bump，不阻擋 |
| Daily Schedule | NOT APPROVED（8.9、8.11.5） |
| 驗收紀錄 | WIF auth-only run 39336051675（impersonated `risk-cap-writer`、scope 僅 `userinfo.email`、未讀寫 Sheet）；dry-run run 39249934107（客戶回報）；#890 Production Wiring（main `56904662`，reader L3 `read_history`、writer `production-write` mode）；#892 空表修正（8.10） |

---

## 8. 寫入鏈設計與 Production Gate

### 8.1 寫入依賴 hash 鎖定

L1 儲存端在 `src/data/risk_cap/history.py`；新套件 `__init__` 只有 docstring（不做 barrel／re-export，避免 eager 載入 pandas／streamlit）。鎖定檔 `requirements-risk-cap-writer.txt`（輸入 `.in`：gspread／google-auth／requests）；15 個套件全部 `==` 釘版＋sha256（含 gspread 6.2.1、google-auth 2.60.0、requests 2.34.2），無 pandas／numpy／streamlit。重現：`uv pip compile requirements-risk-cap-writer.in --generate-hashes --python-version 3.11 --python-platform x86_64-unknown-linux-gnu --exclude-newer 2026-10-06 -o requirements-risk-cap-writer.txt`。寫入 job：`pip install --require-hashes --no-deps -r requirements-risk-cap-writer.txt`；compute job 裝完整 `requirements.txt`。守衛 `tests/test_vn1_prehardening.py`。限制：未在 GitHub runner 實跑過寫入 job 的安裝。

### 8.2 WIF audience

`google-github-actions/auth` v3.0.0 預設 audience＝`https://iam.googleapis.com/` ＋ provider 完整資源名（原始碼行號為外部資訊，未重驗）。本 repo workflow 無 `audience:` 輸入。客戶唯讀確認（預期輸出空＝只接受預設 aud；**尚未執行**）：

```bash
gcloud iam workload-identity-pools providers describe github-actions \
  --location=global --workload-identity-pool=stock-dashboard-github \
  --format="value(oidc.allowedAudiences)"
```

### 8.3 併發

`wif_auth_only`、`permission_test_writer`、`permission_test_reader`、`production_write` 共用字面 job 層 group `risk-cap-history-sheet-write`（`cancel-in-progress: false`）；workflow 層 group `risk-cap-history-poc` 不同名。同一 group 最多一個執行中＋一個 pending，新 pending 取代舊 pending（被取消者什麼都不寫，fail-closed）。「讀全表再追加」非原子；DEC-066 D：單一 workflow writer＋concurrency，不加 distributed lock、不新增第二 writer，出現第二 writer 重開 Decision Gate。Environment 只准 `production_write` 掛 `production-risk-cap`（`assert_environment_guards`）。

### 8.4 首次寫入驗證鏈（`scripts/risk_cap_history_poc.py --write`）

順序：閘門 → 紀錄檔合 schema → 寫前檢查（唯讀 token）→ `upsert_record` → 寫後讀回驗證。

- 寫入的是 compute job 真算出的那一列（與 dry-run 同一支腳本），不寫測試列。
- 寫前檢查（全列出、不短路）：表空或第一列逐字等於 schema 表頭；無第二列表頭／超長列；無 `PERMISSION_TEST…` 殘留（去頭尾空白、不分大小寫）；同（record_date, ruleset_version）無任何一列；`record_date`＝寫入當下台北日期；規則／schema 版本＝現行；`GITHUB_RUN_ID`＝紀錄 run_id。
- 寫後驗證：表頭在第一列且唯一；run_id＋record_date 相符的列恰好一列；逐欄等於紀錄。
- exit code：2 閘門／憑證拒絕、3 同日衝突、4 寫前檢查不過（什麼都沒寫）、5 寫後驗證不過（可能已寫入）、1 契約破損／I/O。
- artifact 完整性：compute 輸出 sha256；寫入 job 在任何 auth 之前 `sha256sum --check --strict`，不一致或空值即紅燈。
- DEC-066 E：自動刪列／rollback／覆寫／盲目 retry 永久禁止；需刪無效列只能由客戶在 Sheets UI 人工執行、刪前存證（守衛 `assert_no_auto_recovery`）。
- 證據：run id、artifact sha256、`precheck:` 與 `verify:` 兩行 JSON。
- 守衛 `tests/test_vn1_first_write_verify.py`。

### 8.5 網站 reader smoke（log-only、畫面零變化）

`app.py` 開機呼叫一次 `run_smoke_if_flagged()`（只准一行 import＋一行無參數呼叫）；只有 Streamlit secrets 頂層 `risk_cap_history_smoke = true`（TOML 布林，恰好 `True`）才跑，每行程一次；繞過快取；逾時 `SHEETS_HTTP_TIMEOUT_S=(5.0,10.0)`，逾時歸 `API_ERROR`。印一行 `[risk_cap_history_smoke] read_status=… identity_ok=… header_state=ABSENT|MATCH|MISMATCH|NOT_READ data_rows=… latest_record_date=… latest_run_id=… latest_row_sha256=… compare_status=…`；不印儲存格值、Sheet ID、例外原文；smoke 自身 bug 只印例外類別名、不讓網站掛掉。

客戶步驟：(1) Secrets 頂層加 `risk_cap_history_smoke = true` 並儲存；(2) 開一次網站；(3) Manage app → Logs 找該行回報；(4) 看完改回 `false` 或刪除。守衛 `tests/test_vn1_reader_smoke.py`。

reader 讀取：只快取成功讀取；`CONTENT_SUSPECT` 判定為全表範圍（任一 VALID 列上限值非有限數字 ⇒ 整次不回傳），不新增範圍門檻；VALID 列缺上限值不補 0。

### 8.6 GitHub Environment `production-risk-cap`

客戶 2026-10-21 實際設定（畫面逐項確認、總管轉述；未見原件）：

| 設定 | 實際值 |
|---|---|
| 名稱 | `production-risk-cap` |
| Required reviewers | `linchen-20200325`（客戶本人、唯一） |
| Prevent self-review | OFF（唯一 reviewer 即觸發者，開了永遠無法核准） |
| Wait timer | OFF |
| Allow administrators to bypass | OFF |
| Deployment branches and tags | Selected：allowed branch `main`；allowed tags 0（不選 Protected branches only：main 無分支保護，會讓所有分支可部署） |
| Environment secrets／variables | 0／0（`RISK_CAP_HISTORY_SHEET_ID` 仍在 repo 層） |

- **誠實定位**：Gate 是「刻意多按一次」，唯一 reviewer＝觸發者，不是職責分離，也防不了帳號被盜；它擋的是誤觸發與「沒有 environment 的 job 換到 writer token」（配合 8.7）。
- Environment 必須先建好才能被 workflow 引用（引用不存在的 Environment 會自動建立無保護者）。
- 掛上後 `production_write` 的 OIDC `sub` 變為 `repo:linchen-20200325/my-stock-dashboard:environment:production-risk-cap`，並多 `environment` claim；condition 不比對 sub、principalSet 綁 `repository_id`、`google.subject` 對映仍成立 —— 依官方文件推論，未實測（正向換 token 從未跑過）。
- 反向驗證 run 39589906182（`wif-auth-only`，main，被拒 ⇒ 預期結果；STS 回應原文未見）。
- 掛 Environment 後，等待核准中的 run 會佔住 workflow 層 concurrency group（最長 30 天），不打算核准的 run 須立刻 Reject／Cancel。
- main 目前無分支保護／rulesets（`VN1-PG-L-BRANCH`）；repo public、個人帳號。

### 8.7 WIF attribute condition（現行）

2026-10-21 客戶於 Cloud Shell 只傳 `--attribute-condition` 更新（project `mystock20260823`）。現行條件：

```
assertion.repository_id=='1241930464' && assertion.repository_owner_id=='285537060' && assertion.ref=='refs/heads/main' && assertion.workflow_ref=='linchen-20200325/my-stock-dashboard/.github/workflows/risk_cap_history_poc.yml@refs/heads/main' && assertion.environment=='production-risk-cap' && assertion.event_name=='workflow_dispatch'
```

mapping 5 項不變、state ACTIVE；修改後 describe 由客戶確認一致，本檔作者未見 describe 原文；repo 內無測試鎖此字串。

- 未採用 `runner_environment`、`ref_type`（不在 DEC-066 點名範圍；`VN1-PG-L-CLAIMS`）。
- 取捨：只靠 Environment 不改 WIF 無效（STS 仍發 token 給無 environment 的 job）；同 pool 另開 provider 無效（principalSet 綁 pool 範圍，舊 provider 仍可冒用）；另開 pool 可行但目前不必要。
- 後果：無 environment 的 job（`wif_auth_only`、`permission_test_writer`、R4、R5）一律被 STS 拒；R4 不再單獨測分支條件。
- CEL：缺席 claim 為 error，`&&` 下只會 false 或 error、不會 true；「GCP 視為拒絕」官方文件未取得，已由反向驗證 run 實證被拒，字樣未見。

### 8.8 前置清單現況（對照 `docs/BACKLOG.md`）

| 項目 | 現況 |
|---|---|
| write job 依賴 hash-pin | ✅（8.1） |
| Environment＋WIF environment／event_name | ✅（8.6、8.7） |
| 首次實跑驗證計畫 | 程式已備（8.4）；**從未實跑**（2026-10-22 Fail-Stop） |
| WIF audience | 實跑證據成立；allowedAudiences 待客戶唯讀確認（8.2） |
| artifact 沿用舊 run | 已加 sha256 完整性比對；沿用同一 run artifact 行為不變 |
| 畫面顯示歷史 | 未動，須先過線框（DEC-003 ①） |
| 每日 schedule | NOT APPROVED（8.9） |
| reader 真連線 | 空表 PASS（8.10）；有資料狀態待首寫後（`VN1-PG-READBACK`，非首寫 blocker） |
| 併發 | 共用 group；非原子限制客戶已接受（DEC-066 D） |
| 失敗政策 | FAIL-STOP（DEC-066 E，8.11.4） |

### 8.9 每日排程 vs Environment（DEC-066 F：NOT APPROVED、延後另案）

掛了 required reviewer 的 Environment 對 `schedule` 觸發 run 也要人工核准（每天停下，最長 30 天失效），且 WIF `event_name=='workflow_dispatch'` 也必須同步放行 `schedule`。首次人工寫入與每日排程是兩個獨立 Gate；Production Write 授權 ≠ Daily Schedule 授權；禁止新增 `schedule:`（守衛 `test_no_schedule_in_any_vn1_workflow`）。排程設計、Environment 分流、unattended write 待首次人工寫入驗證完成後另案裁示（`VN1-PG-SCHED`）。

### 8.10 reader 空表 smoke 與修正

客戶於 Streamlit Cloud 實跑 smoke：首次判 `SCHEMA_MISMATCH`（gspread `get_all_values` 對空表回 `[[]]`，舊 L1 只把 `[]` 當空表；外部程式行號未重驗）。修正 #892（merge `35f67c0c`）：`src/data/risk_cap/history.py::normalize_sheet_values` 單一真相源，**只**把 `[]`／`[[]]` 收斂成空表；`[[""]]`、第 1 列空白但下面有資料仍判 MISMATCH（schema 守衛不放寬）；守衛 `tests/test_vn1_empty_sheet_normalization.py`。客戶指示：修程式，不用手動輸入表頭掩蓋。修正後 smoke（客戶實跑、總管轉述；未見 log）：`read_status=EMPTY identity_ok=True header_state=ABSENT data_rows=0 … compare_status=START_RECORDING` ⇒ PASS；客戶已刪 smoke 旗標。結論：reader 後端空表狀態真連線完成；**不是**「有資料的 reader 已驗證」。

### 8.11 Production Gate

**裁示**：DEC-066（A 一次性旗標窗口／B 保留真實紀錄不刪／C Environment＋WIF 為首寫前 MUST／D 單一 writer／E FAIL-STOP／F 排程不核准）。客戶否決了「首寫先跳過 Environment」，後人不得引用主張 Environment 可省略。

#### 8.11.1 現況

- 寫入鏈具備（8.1～8.4）；正式路徑**沒有** delete／rollback；同鍵已有任何一列即 exit 4。
- workflow 寫入步驟寫死 `RISK_CAP_HISTORY_WRITE_ENABLED: '1'` ⇒ 核准實質只剩 L0 常數＋Environment（`VN1-PG-L-WRITE-ENABLED`）。
- `PRODUCTION_WRITE_APPROVED=False`；Step 1～3 完成；**Step 4 於 2026-10-22 Fail-Stop**：同日 dry-run run 39755679219（main `e7e580c`）`status=VALID`、`exposure_limit_pct=30`，但 VIX 盤前暫定日線無法與收盤區分、veto 判定（Futures_Net_Short 口數、MA5、veto_flags）未留痕 ⇒ 當天不寫；production-write 從未執行；Sheet 無首筆紀錄。
- 重開前須先完成 `VN1-PG-VIX-ASOF`、`VN1-PG-VETO-TRACE`、`VN1-PG-PIT-CONSISTENCY`，再走新的旗標 Gate（PR＋同日 dry-run）。

#### 8.11.2 正式順序（不得跳步、不得調換）

| Step | 誰 | 內容 | 狀態 |
|---|---|---|---|
| 1 | 客戶 | 建 Environment（8.6）；BACKLOG `VN1-PG-ENV` | ✅ 2026-10-21 |
| 2 | 開發批 | `production_write` 加 `environment: production-risk-cap`＋守衛；`VN1-PG-WIRE` | ✅ PR #894（merge `17e8ee44`） |
| 3 | 客戶＋比對 | 取 WIF provider 完整 describe 原文 → 確認原條件 → 才修改（不得猜測現行 condition；UI 與盤點不同則停下回報）；`VN1-PG-WIF` | ✅ 2026-10-21（8.7） |
| 4 | 開發批＋客戶 | 開旗標 PR → 當天 dry-run → production-write → readback → 立即改回 `False` 的 PR；`VN1-PG-FIRST` | ⛔ blocked（Fail-Stop，8.11.1） |

#### 8.11.3 首次寫入 Runbook（重開 Gate 後使用）

**寫入前核對（任一不符 ⇒ 當天不寫）**
1. Step 1～3 已完成；開旗標 PR（`True`＋政策測試同步）已合併、main CI 綠。
2. 當天先在 main 跑 `mode=dry-run`：`status=VALID`、`exposure_limit_pct` 等必要輸出正常；非 VALID ⇒ 當天不觸發（DEC-066 B）。
3. 避開台北時間 23:30–00:30（寫前檢查要求 `record_date`＝當下台北日期；Environment 核准拖過午夜同樣 exit 4 ⇒ 觸發後即時核准）。
4. Actions 頁確認無其他 `risk_cap_history_poc` run 在執行或等待中；不打算核准的 run 立刻 Reject／Cancel。

**觸發**：Actions → `risk_cap_history_poc` → Run workflow → branch `main` → `mode=production-write` → 停在 Environment 等待核准 → 客戶本人核准。

**預期 log（全部符合才算成功）**：① 閘門 `production 寫入核准旗標為 True`；② `record artifact sha256=<x>` 與 `sha256sum --check --strict` 印 `OK`；③ `precheck:` JSON `ok: true`、`failures: []`、`header_state: ABSENT`、`data_rows: 0`；④ `寫入結果：APPENDED`；⑤ `verify:` JSON `ok: true`、`matches: 1`、`mismatched_columns: []`；⑥ `precheck.record_sha256`＝`verify.record_sha256`＝`verify.readback_sha256`；⑦ 最後一行 `寫入並讀回驗證通過`、job exit 0。

**寫入後核對（人工）**
1. Sheet `risk_cap_daily` 恰好 2 列 × 20 欄（表頭＋1 筆；欄序＝`HISTORY_COLUMNS`）。
2. `record_date`＝當天台北日期；`status`、`exposure_limit_pct` 與本次 compute 紀錄一致；與當天 dry-run 不同時照實記錄、不改。
3. `run_id`＝本次 run id；`git_sha`＝本次 main head。
4. 表內無 `PERMISSION_TEST` 殘留。
5. 存證據：run id／URL、兩個 job 完整 log、record artifact（retention 7 天，當天下載）、Sheet 截圖（勿露出網址列 Sheet ID）。
6. 立即以獨立 PR 把 `PRODUCTION_WRITE_APPROVED` 改回 `False`（DEC-066 A；核對與存證可並行，但下一個改 code 的動作一定是它）。
7. 之後網站 reader 有資料 smoke（`VN1-PG-READBACK`；預期 `read_status=OK header_state=MATCH data_rows=1`、`latest_row_sha256`＝`verify.readback_sha256`）。

**失敗處置（FAIL-STOP）**

| 情況 | 處置 |
|---|---|
| exit 4（寫前檢查擋，什麼都沒寫） | 維持原狀、當天不再重跑；保留 log；改回 `False` 的 PR 照開 |
| exit 1／3／5（I/O、同日衝突、寫後驗證不過；可能已寫入） | 改回 `False` 的 PR 照開；保留完整 logs／evidence、人工檢查 Sheet、停下等客戶裁示；⛔ 自動刪列／rollback／覆寫／盲目 retry |
| exit 2、Environment 被拒、逾時、取消、腳本前的 step 失敗 | 改回 `False` 的 PR 照開；保留證據、停下回報、不重試（撰寫組讀法，非新裁示） |
| 留下非 VALID 列（不可抗力） | 保留、不刪、不覆寫、當天不重寫（DEC-066 B） |

需刪無效列只能由客戶在 Sheets UI 人工執行並先存證；production 程式永久不得新增自動刪列功能。

#### 8.11.4 Daily Schedule：NOT APPROVED（DEC-066 F）

見 8.9。
