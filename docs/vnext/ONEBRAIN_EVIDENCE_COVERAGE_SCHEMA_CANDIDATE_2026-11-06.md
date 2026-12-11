# OneBrain Evidence Coverage / Digest 正反證契約草案（2026-11-06）

> **CANDIDATE / DESIGN GATE / 未核准 schema 或 runtime 施工**。設計主責 ChatGPT；Claude Code 負責程式可行性、原始 schema 對照、測試與審查。依 DEC-128、DEC-136、#1030 DEC-142 草案及 DEC-143 客戶要求。相關實務證據：#1033 的《SUPERSESSION_AND_DATA_GAP_AUDIT》§G～I。這不是把來自基金專案的公式搬進台股。
> **證據契約唯一正文（AI2 2026-12-10 指定；定位不等於核可，CANDIDATE／DESIGN GATE 狀態不升級）**：公式與契約語意以本檔為準；R7 §6（L56–58）為範圍與分域之權威、不在此複寫；`shared/decision_digest.py` 之 docstring 為實作註記、不另立契約；`ONEBRAIN_TOPIC_LENS_CONTRACT_V0_2026-12-04.md` 只留指標。

## 一、責任邊界（不可互換）

`Canonical Source Data → Deterministic Validity/Calculation → Risk Cap / System Action Authority（既有唯一正式判定） → Complete Evidence（候選索引層） → [Decision Digest（完整可追溯） + Human UI ViewModel（精簡顯示）] → OneBrain 六領域唯讀分析 → Global Reviewer（只讀解釋，不回寫正式判定）`

- **Source Data**：來源只負責取用、清理、標準化、可追溯與時間同步；L0/L2 原有核准公式不改。
- **Evidence Registry**：此層在 repo 內尚無已確認 production 實作；不等於 `RULE_ID_ALLOWLIST`。可先做 immutable `EvidenceSnapshot`＋stable `evidence_id` 規格，不預設必須新建資料庫或跨 repo schema。
- **Decision Digest**：既有 builder/schema/validator 仍需 production caller；不可宣稱現有完整 Digest 已讀取正反證。新增欄位需獨立 versioning、migration、compatibility 和 security Gate。
- **OneBrain**：只讀核准 Evidence，不自連新來源、不改寫/發明事實、不決定風控豁免、不寫回。Global Reviewer 必須根據來源 evidence ID 比對反證，而非僅讓 LLM 對文字自我肯定。
- **Action**：Risk Cap、唯一動作權威仍由 deterministic 決策邏輯決定，AI 語言建議不可視為交易指令。

## 二、Evidence Registry 每一筆最小候選欄位

| 欄位 | 說明與限制 |
|---|---|
| `evidence_id`, `schema_version` | stable 唯一 ID、版本；防重、跨頁 trace |
| `domain`, `subject_type`, `subject_id` | market/chips/financial/industry/holdings/data_audit；市場／股票／產業／組合等 |
| `metric_id`, `value`, `unit`, `period_kind` | canonical 語意、數值含 true 0、單位及 point/quarter/TTM/forward 等 |
| `observation_date`, `period_start`, `period_end`, `fetched_at` | 完整分離資料日、期間與拉取時刻，避免錯期；timestamp 帶 timezone |
| `source_id`, `source_locator`, `source_tier`, `source_version` | 一手/第三方/推論；URL/文件/發布日期，不保存 secret |
| `data_status`, `reason_code`, `coverage`, `freshness` | `data_status` 僅沿用現行五態 OK / Missing / Stale / Unavailable / Not Evaluated；`proxy`／`not_verified`／`not_applicable` 不得新增成第六態，須依正式契約另以 capability、source qualification、reason_code 或適用性欄位揭露。不得用 missing→0/neutral/safe |
| `calc_rule_id`, `calc_version`, `assumptions`, `dependencies` | 取樣/衍生/公式版本、時間對齊和依賴證據 ID；保留受限性 |
| `claim_id`, `claim_status`, `supports_claim` | 已確認事實／有限代理／研究假設，並標對正反結論的證據支持方向 |
| `contradicts_evidence_ids`, `limitation_codes` | 反證／限制來源，不能以缺資料當反證為 0 |
| `lineage_hash`, `snapshot_as_of` | stable fingerprint，區分 cache/新鮮度和重跑；不包含憑證與隱私 |

**實作前必須以現有 model/schema 做欄位表對照**，避免 duplicate storage、超額 token、與已 frozen VM/Digest contract 衝突。

## 三、Coverage Manifest 與分包策略

- `required_evidence_manifest` 描述 **所需資料類別/最低時效/必要來源/計算資格**，不是一張 UI Top-N 清單；按頁 scoped domain 讀取。
- `read_manifest` 應逐筆列 `required`、`available`、`read`、`excluded`、`unavailable_reason`、`omitted_count`、`omitted_ids_or_pagination_cursor`、`coverage_status`。
- `coverage_status` 建議 `COMPLETE | PARTIAL | UNAVAILABLE | INVALID`；每個域也須帶完整性，**不能用 AI 自評的「我看完」代替 deterministic Gate**。
- **分包可回查**：Token budget 超限時依 evidence_id/頁面游標分批讀取、暫存 fingerprint，所有 required 全讀完才能 Complete；真的讀不完標 PARTIAL，明確列仍未讀的來源與風險，不得 silent truncate。
- 候選 `MAX_ACTIONS=3` 僅可視為**畫面/動作展示上限**的研究議題；現有 builder 若真的在 Digest 形成前截掉候選，則需要 `total_action_candidates`, `shown_action_candidates`, `omitted_count`, `omitted_reason`, `omitted_manifest_ref` 等揭露或另建完整 evidence ledger。**不要未核准就把 MAX_ACTIONS 由 3 調大**；要另外檢查其為安全限制還是 UI 呈現限制。
- 以最低 token 策略做 `Decision Digest` 索引及精簡聚合，異常可按 evidence_id 拉回，並以 deterministic coverage 驗證完整性。

## 四、資料有效性與模型降級（不是更改正式分數）

| 情境 | 候選資料狀態 | 可顯示／不可宣稱 |
|---|---|---|
| 月營收或季報未取到 | MISSING/INSUFFICIENT | 顯示缺資料與哪些腿；不能導出中性／穩定／無缺貨 |
| 缺貨四腿只部分可用 | PARTIAL/PROXY | 可保留**疑似供需足跡研究**，不能說已證實缺貨或大訂單、也不能有正式動作 |
| 財報單季/累計無法對齊 | INVALID_PERIOD | 暫停相關比率及跨期結論；先驗證 source period，無法判定 |
| ADL 指數估算當廣度 | PROXY | 顯示代理性，正式 Risk Cap 資格須已有核准條文 |
| Digest builder 的候選截斷 | PARTIAL + OMITTED | 不向 OneBrain 宣稱讀到完整證據；保留省略來源和再讀路徑 |
| 沒有 Evidence Registry 或 production caller | NOT_IMPLEMENTED | UI「尚未提供」、不得假冒空的 Complete Digest |

## 五、正反證與產業實例

- **「疑似缺貨」研究 claim**：財務足跡（合約負債、毛利率、存貨天數、營收）是間接 evidence；反證如產能擴張後庫存回升、毛利壓縮、訂單取消、公司否認等需官方/可核對來源。缺反證來源標 `NOT_EVALUATED`，不可視為「沒有反證」。
- **大單**：單獨標示 `official_disclosure / management_guidance / broker_forecast / rumor` 和 `verified / unverified / contradicted`；財報發生值與未來訂單不可混在同一 measurement。
- **財報跨期**：月/季有效期間、缺腿與財會差異須可追溯；混合比率不得憑空轉年化。
- **大盤 EPS×PE**：若無大盤 forward EPS 的正式來源，研究情境只能保留 `assumptions`、來源、期別、估值倍數和完整性狀態，不能提供正式價位。

## 六、Gate 與下一步

1. ChatGPT 完成 **Existing Registry/Digest mapping + schema diff**，先檢查 repo 是否已有可重用的 class/adapter，避免建新真相表。
2. Claude Code 只讀驗證 `MAX_ACTIONS` truncation 位置、缺值/反證/資料日 coverage 和 version migration 相容性，回傳可重現證據及 3 種實作比較（完整性/速度/Token）。
3. 需客戶授權新 schema/模型語意/production caller/資料來源/Token 成本後，另開 High effort 工程 PR，targeted + full QA + mutation + CI。任何正式 Risk Cap／唯一行動權威都不在本 Draft 施工範圍。

**仍未完成**：真實資料 API live probe、FinMind 現金流口徑核對、production Evidence Registry、Digest 接線、正反證校驗與全域 OneBrain 實際運行。


## 七、2026-11-07 草案一致性修正（不是新 Schema 核准）

- 修正原研究箭頭讓 Global Reviewer 看似可把 AI 輸出再送進 Risk Cap／System Action Authority 的誤讀；正式風控與唯一操作權威必須先由確定性邏輯決定，AI 只讀並解釋。
- 候選 `data_status` 遵守現行五態；代理、未驗證、適用性與接線能力不得偷換成新狀態。其精確欄位仍需 Existing Registry/Digest mapping、Decision Gate、獨立 QA；本 PR 不授權 production 變更。

## 八、2026-12-10 現況與已定口徑（P1 供稿，C1 落字；只寫現況與已定口徑，不寫新設計；基準 origin/main f3b4084；出處＝R7 §3 L43–48、§6 L56–58、GPT c7574516879 Q5(c)／Q12、AI2 2026-12-10 13:53Z 裁定；行號會漂移，引用前現場重讀）

程式端衍生函式將由 P1 另案 PR（零 caller）落地，屆時回報檔名再補引用；本節不依賴該 PR。

### 8.1 狀態碼現況（四套並存，不新增或替代 `DataStatus` 值，R7 L48）

1. `shared/decision_digest.py`：`DataStatus` 6 值＝ok／stale／missing／proxy／failed／invalid；`MissingReason` 8 值＝no_input／fetch_failed／not_enough_history／not_applicable／contract_drift／no_variation／not_defined／not_wired；`MISS_CODE_TO_REASON` 只對映 station 的 6 個 `MISS_*`（not_defined／not_wired 為 Digest 定義狀態，無 station 來源碼）。
2. `shared/freshness_policy.py`：`FreshnessStatus` 4 值＝fresh／stale／missing／undetermined。
3. `shared/decision_digest_coverage.py`：`WITHHELD_*`＝no_stamp／stale／fetch_failed／undetermined。
4. R7 L45 三分＝未通過／尚無法判定／不適用（另加「全部必要檢查通過才算通過」）。

### 8.2 映射規則（已定口徑；衍生、非新值）

優先序：①明確「不適用」（`missing_reason`＝not_applicable 且 status∈{missing, failed}）；②未通過：status＝invalid／proxy／stale、`missing_reason`＝contract_drift、freshness＝stale；③尚無法判定：其餘缺值原因（no_input／fetch_failed／not_enough_history／no_variation／not_defined／not_wired）、freshness＝missing／undetermined／未提供、型別不符或組合矛盾。僅 (ok, fresh, 無缺值原因) 為「未見異議」，**不等於通過**（單位、範圍、對帳等其他必要檢查未含）。「PIT 未證」「權利未核」目前**無狀態碼**，只能由 sidecar 逐面向 tri-state 承載（#1657 候選）。

### 8.3 版本欄位現況

`rule_version`＝`RuleRef.rule_version`＋`shared/decision_digest_rules.py` 允許名單；Digest `schema_version` 為常數；sidecar `data_version`＝Optional[str]（候選，格式與來源未定）；`digest_identity`＝sha256(`Digest.to_dict()`)（只涵蓋 Digest 內容）。**缺口**：模型版本、輸出版本無欄位（R7 L58 快取依證據／規則／模型與輸出版本）；R7 L56 禁新增 schema／欄位，故現僅記缺口。

### 8.4 四時間定義（R7 L44）

資料日（as_of）＝`Provenance.as_of`（資料歸屬日，台北業務日）；取得＝`Provenance.fetched_at`（tz-aware）；評估＝`DecisionDigest.generated_at`（UTC，Digest 層一個）；**發布日無欄位**；as_of 為觀測日或歸屬日未區分。缺＝NV，不補、不以讀取或產生時間代入（Q7）。順序檢查現況：`Provenance` 只檢 as_of ≤ fetched_at 台北日。

### 8.5 有效期限（已定口徑；AI2 13:53Z 親核 R7 L45／Q5(c)）

有效期限＝下一應有正式發布時點之前（來源日曆）；逐來源依正式發布／交易日曆及既有已核門檻，不自造 lag；TTL、距今、發布→取得延遲分列、不作判準；無已核日曆或門檻＝「尚無法判定」。現況：日頻有已核門檻（客戶 Q-z37=A：落後 > 3 個交易日＝已過期，`shared/freshness_policy.py` `DAILY_MAX_LAG_TRADING_DAYS`）；月頻 lag 來源 `MACRO_PUBLICATION_LAG_DAYS` 是否為正式日曆＝R7_S10 Q6 未核，視同未核→尚無法判定。digest 家族（`shared/decision_digest*`、continuation）0 個有效期欄位。

### 8.6 失效連動現況

Digest 內容變更→`digest_identity` 變→continuation 追溯與 sidecar 綁定（`verify_binding`）為 False（內容驅動失效已有）；**時間驅動失效無**（無時鐘輸入，到期不使 sidecar 或追溯失效）。

### 8.7 其他現況

R／O／E：sidecar scope（R／O／E／UNCLASSIFIED，預設 UNCLASSIFIED；#1657 已合併〔main 6fa98b4d〕，契約仍為候選）；母集表與 evidence_id 命名＝G-5（#1663）候選。反證：sidecar `counter_evidence` 可表達，producer 僅 risk_cap。已讀／未讀：sidecar `read_state`＋`unread_reason`，`is_fully_evaluated` fail-closed。

### 8.8 財報體檢 B 項八類原因碼 × 四套狀態碼（候選；#1677 main 70a36a92，旗標 `FH_B_UNKNOWN_NOT_EVALUATED` 預設 False；P1 唯讀對映，AI2 轉錄）

只寫映射與例外，**不新增狀態值**（沿 8.1／8.2）。「正確性軸」指 8.2② 未通過／8.2③ 尚無法判定；B 項評等仍為「未評估 N/A」——**正確性軸≠評估結果，兩軸分報**。

| # | 原因碼（`B_Unknown_Cause`） | `DataStatus`／`MissingReason`、`WITHHELD_*` | R7 L45 三分 |
|---|---|---|---|
| 1 | `insufficient_history` | missing／not_enough_history | 尚無法判定 |
| 2 | `history_api_failure` | failed／fetch_failed；WITHHELD_fetch_failed | 尚無法判定 |
| 3 | `ok_no_valid_ratio` | invalid | 正確性軸依 8.2②＝未通過；B 項評等仍未評估 N/A（兩軸分報） |
| 4 | `required_field_missing`（含 numerator_missing／capex_missing／inventory_partial_missing） | missing／no_input | 尚無法判定 |
| 5 | `basis_unproven` | **無狀態碼**（8.2 末句；sidecar tri-state #1657 候選）→**缺口列**，禁止借用 not_defined | 尚無法判定（無專屬狀態碼，缺口列） |
| 6 | `invalid_denominator` | **無對應 MissingReason**（no_variation 語意不同，不標 invalid）→**缺口列** | 尚無法判定（R7 §3：零分母不顯示 0/0／0%／100%） |
| 7 | `precision_insufficient` | DataStatus 無對應；`WITHHELD_undetermined`；不映 contract_drift | 尚無法判定；**8.2② 例外**（AI2 裁，既有規則解釋、非新語意；出處＝工作池 c7568940926 段【21:02Z P1 契約輸入收件／precision_insufficient 裁】）：依據 Q30(i)「B 證據不足＝未評估 N/A」；舊快取缺 additive `ratio_raw` 是判定精度不足、值未被證錯，映 contract_drift 會產生「未通過」而與 Q30 衝突 |
| 8 | `status_unrecognized` | DataStatus 無對應；`WITHHELD_undetermined`（依 8.2③） | 尚無法判定 |

附：真 0（值存在＝0）＝ok，與上列八碼嚴格分開。八碼不影響新鮮度軸；`freshness_axis`（#1665）另判，兩軸皆須取用。

**細碼映射（候選；AI2 22:06Z 裁；引擎映射由 B1 FH-B5Y PR 落地，未合前為候選）**：不新增八碼，細碼併入既有原因碼，狀態碼沿上表。

| 細碼 | 併入原因碼 | 備註 |
|---|---|---|
| `inventory_year_missing`、`capex_missing` | `required_field_missing`（列 4） | 缺一年表＝N/A |
| `inventory_source_mixed`、`inventory_sign_unproven`、`inventory_coverage_unproven`、`inventory_applicability_unproven`（後兩者 #1683 P1 差額 c7605462361；以 #1683 最終 head 為準） | `basis_unproven`（列 5，缺口列沿用） | 不借用 not_defined |
| `duplicate_conflict` | `status_unrecognized`（列 8；8.2③） | 尚無法判定 |
| `capex_sign_unproven`、`dividend_sign_unproven`、`inventory_sign_unproven`（B1 #1683 候選細碼名；以合併版為準） | `basis_unproven` N/A | 不盲 `abs`；`financial_health_engine.py` cause 映射同此 |

**④ OneBrain 分析完整度缺口列**：內部原因碼採 `onebrain_population_unverified`（AI2 一般工程裁，命名層；狀態＝候選、零 caller、未接線；母集未核即④顯「無法判定」，方向＝GPT c7581270667 S3）；客戶可見僅沿用既有「無法判定」字樣，不新增 Copy；現況事實見 BACKLOG R7-S10-ONEBRAIN-EVIDENCE 列。

K13（GPT c7581270667 留言段【本輪具名問題收口與產品續行｜12/11】 取代 AI2 22:06Z）：6 年末資產負債表齊全但無存貨列**不自動證明 0**；須科目適用性及完整資產負債表列覆蓋有證才可為真 0（ok，與缺值分列），缺列／口徑不明＝N/A；缺一年表＝N/A。與 #1683 測試名之對齊＝NV（待其新 head）。
