# 舊 UI 取數技術參考 — 新頁面資料能力治理規則（DEC-246 後現行定位；檔名沿用 Old UI First 以免全倉引用漂移）

> 現行讀法（客戶 #1199 c7579959506；DEC-246，2026-12-10）：舊 UI **僅停用舊頁面與舊規格**；現行權威與合法共用取數引擎（取數、NAS 中繼、快取、Google Sheets、金融計算、排程）可依現行權威與授權邊界合法重用，不是「僅唯讀技術參考」；2026-11-08 原指示中「先參考舊 UI 頁面設計、功能與操作流程」之部分不再適用。本檔不構成新產品功能、來源、公式、布局或正式投資訊號的施工授權。如與上位 `PROJECT_RULES.md`（第 36～41 節）或較新正式 Decision 衝突，依既有位階處理。

## 1. 現行適用範圍（客戶 #1199 c7579959506 取代原五步驟之舊頁面對照部分）

舊 UI 已停用。自本節起：

- 舊 UI（`src/ui/tabs|etf|pages|render`）**僅停用舊頁面與舊規格**；現行權威與合法共用取數引擎（取數、NAS 中繼、快取、Google Sheets、金融計算、排程）可依現行權威與授權邊界合法重用，不是「僅唯讀技術參考」；舊 UI 的規則、規格、頁面設計、功能、互動、文案與測試鎖定語意，**不再是設計或施工依據**，亦不再要求「舊頁面／功能 → 新 UI2 → 保留／改善／捨棄」對照、三方案比較或舊頁面對照 Evidence Matrix（原 §1 步驟 2～3 之舊頁面對照部分、原 §4 矩陣之舊頁面欄位，已移出現行適用；歷史原文見 git 歷史）。
- 新頁面／重大功能依 R7 與 Active Contract 設計：先確認目標與已核准規格（查最新 main、Open/Draft PR 與有效契約，避免重做）；新設計才送 Wireframe／Decision Gate；獲授權後施工 → 非作者獨立 QA → 最新 head 原生 CI → 合併 → 驗收。未通過 Gate 不得推進正式環境，不將 CI 綠等同真實資料或部署驗收。
- 獨立成立之金融／安全契約及有現行消費者之共用函式，依現行權威核驗，不因舊 UI 停用而撤銷。舊 UI 實體刪除之凍結鏈不變（第 13 節 D2、16.5）。

## 2. 取數技術參考如何現行化（禁止機械複製）

取數涉及資料時，追到實際 caller → L3 service → L1 fetcher → source／fallback → schema／tests，並核：

- **來源與網路**：API endpoint、dataset、參數、合法權限／憑證引用（不讀出秘密）、quota、Proxy／NAS／Session、HTTP／JSON status 判讀、Retry、timeout、冷卻、快取及 fallback；不得為了 DRY 破壞舊版曾有效的不同路由／錯誤處理。
- **語意與資格**：欄位、單位、月季歸屬、公告／觀測／抓取時間、provenance、as_of、freshness、PIT、missing、schema；**程式存在 ≠ 今天實測成功，曾抓到資料 ≠ 能直接作正式投資證據**。
- **新架構接線**：經驗證的 L1／L3 canonical service 優先；必要時使用薄唯讀 adapter → UI2 Evidence／VM／Decision Digest，不讓新 UI2 import `app.py` 或舊 render；AI 不自行取數或寫回。

可先查 `app.py`、`src/ui/tabs/`、`src/data/`、`src/services/`、`shared/` 及 tests 之取數實作，但不是全量清單。未驗證資料需明示 NOT VERIFIED，不得用 0、中性、安全或已驗證補洞。

## 3. 已發現的具體舊能力（實碼入口，非當日可用性證明）

| 需求 | 先檢查 | 現行化注意事項 |
|---|---|---|
| 月營收 | `src/ui/tabs/tab_stock.py`、`src/compute/health/fin_trend_score.py`、`src/data/stock/monthly_revenue_fetcher.py`、`src/data/core/finmind_client.py` | FinMind 及 TWSE/TPEx OpenAPI fallback 已存在；OpenAPI 只給最新月份快照，不可當完整多月歷史。收入單位、月份鍵與 PIT 必重驗 |
| 其他 FinMind 資料 | `src/data/core/finmind_client.py` 的保留例外／舊 caller | 部分呼叫依賴 Proxy Session、重試與不同 status 規則，不能機械改用 plain requests |
| 季財報／缺貨 | `src/data/stock/quarterly_financials_fetcher.py`、`src/services/shortage_screener_service.py` | 缺會計科目保留 None，不能當 0；公告日、資料資格與 PIT 另驗 |
| New UI2 真資料橋接 | `src/services/ui2/real_feed.py`、`src/services/ui2/real_canonical.py` | 既有 feed 讀取範圍有限；舊 UI 已有 ≠ 新五頁正式接線 |

## 4. 最小三方案比較與核准門檻（僅適用取數實作路徑選擇）

| 方案 | 正確性／風險 | 速度與 Token | 適用 |
|---|---|---|---|
| A. 重用已有 L1/L3 資料能力 | 通常最低（仍須驗證） | 通常最快最省 | 預設優先 |
| B. 保持舊來源行為，增加最小唯讀 adapter 對齊 UI2 canonical 契約 | 中低（需比對資料及例外 parity） | 中 | 舊能力有效、介面不合 |
| C. 重新設計 fetcher／新增 API／更換來源 | 風險與成本最高 | 較慢、Token 高 | A/B 證明不足、且通過 Decision Gate |

交付前留下最小證據：頁面任務／已核准設計契約／Wireframe 或 Decision Gate（如適用）／`main SHA`／取數路徑及 symbol／正式 source／實測與否／欄位・單位・日期・PIT・freshness／fallback 等價性／UI2 接線狀態／Evidence 覆蓋／A-B-C 決策／targeted tests／非作者 QA／最新 head 原生 CI。未實測者明示 **NOT VERIFIED**，不要憑程式存在推斷成功。

## 5. 硬性邊界

- 本規則增加「新頁面／重大功能啟動時先查已核准規格與取數技術參考，再依現行契約設計、授權施工與驗收」的義務；**不**授權新來源、API 付費、實際部署、修改正式公式、權重、百分位、候選資格、Risk Cap、OneBrain runtime、PIT、歷史凍結資料或 UI layout。
- Missing ≠ 0、unavailable ≠ neutral、not evaluated ≠ safe；缺 token、無現時觀測、非等價 fallback、未驗公告時點等均不得冒充有效證據。
- 若 A/B/C 涉及客戶 Gate，停在研究與提案；資料與 AI 推理分離，不得 AI 自行抓取或回寫正式資料。
- 舊 PR／Issue 狀態（#1038、#1034、#1085）不構成開工、復活舊 PR 或合併授權；PIT／授權缺口以最新 DEC 與 Gate 為準；任何時候都須重新查 GitHub。
- 與其他治理文件的引用索引、DEC 編號／五檔同步依既有變更流程另做精確更新，避免同檔競爭；不可把本檔當第二套進度 SSOT。
