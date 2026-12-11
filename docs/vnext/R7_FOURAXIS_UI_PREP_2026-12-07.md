# R7 四軸 UI 準備稿（VM 合格性、具名文案逐列映射、render-only 最小切片草案）

> **草稿—待 D1 核、非生效規則。** 本檔只含事實查證、映射與設計草案；**不是授權、不是放行、不改任何 Gate**。
> 純文件：未改任何 code／守衛／測試／文案字串；未取任何資料（全程離線）；未新擬任何客戶文案。
> 基準：origin/main `add02313e8615e613a69d41b256872fbc4778b01`（#1426；2026-12-07）。單一作者；**未經第二組獨立複驗**（見 §0.3）。
> **修訂（2026-12-07，同日第二版）**：已依 GPT c7482775146（對 Q1–Q12 的產品讀法／工程分流）與 AI2（總管）裁示修訂，摘要與逐項處置見 **§4「依 c7482775146 修訂」**；§1–§3 原文事實不動（僅 §2.7 一處行號更正，見該處）。c7482775146 的 Q4／Q7／其餘新文案為**產品候選、非正式核准**；本稿仍**不新擬任何客戶文案**。
> 讀法標記：**FACT**＝本組讀檔或實跑所得（檔:行已在基準 SHA 讀過）；**INFERENCE**＝由 FACT 推得、未獨立驗證；**OPEN**＝需 GPT／客戶／D1 回答。

## 0. 摘要與限制

### 0.1 結論（先講）
1. **VM 對 §1.4 所列各項不變量在本次實跑情境下全數成立**：四軸固定 ①②③④ 並列、無總分／總燈／加權鍵、狀態只見 DEC-124 五態＋`undeterminable`、None 一律顯示「⬜ 無法判定」而 0 顯示「0」、②在權利未核下恆 fail-closed。本組**未找到違反上述不變量的輸入**（輸入集合有限，不是窮舉）。
2. **但發現數項「渲染時會誤導」的語意風險**（§1.5，皆為 FACT 值＋INFERENCE 影響）：最重的曾是 ③ 逐項「資料日」與逐列「來源」**不是該項自己的**（現況已更正：D1／D2 逐列 `as_of`／`source` 只讀該列自己的欄位，缺＝「未取得」標示，payload 層已透傳；見 §1.5 D1／D2）；其次是 ① 的列代號為 `registry:N` 而候選名稱（`CandidateStatus.name`）在 VM 被丟棄。
3. **生產路徑今日全軸無法判定**：`get_four_axis_page_vm()` 在無任何 producer 時四軸皆 `undeterminable`；全 repo 無 `src/ui2`／`app_ui2.py` 對 `four_axis_*` 的引用，也無非測試的 `segments`／`correctness_records`／`freshness_items` 呼叫端（§1.2、§1.5-D11）。故任何 render 切片**今日只能呈現「無法判定＋原因」**，這是正確行為，不是缺陷。（新鮮度判定的現行共同口徑與來源參數見 `docs/vnext/R7_DATASET_DATE_CONTRACT_DRAFT_2026-12-07.md` §5／§7；本處不複製正文）
4. **文案：58 原因碼＋19 標籤已與 #1418 PR 本文逐列一致（與 main 目前字串逐字相同）**；GPT c7479834491 取代 22 條原因碼＋8 條標籤（§2）；其餘 36 原因碼＋11 標籤「原稿接受」。另有 **11 類 VM 會外露但不在 58+19 內的字串／欄位**（§2.6），本稿**只列不擬**。
5. `four_axis_vm.py` **目前確實引用** `TEXT_RISK_CAP_UNDETERMINABLE`（5 處，§2.7）；GPT c7482285495 與 O-GAP-AUDIT-b 皆稱「不可借用 Risk Cap 專用語意」，此為 **OPEN**（§3.6-Q1），本稿不裁決。
6. **render-only 最小切片**建議走「注入式獨立呈現區塊」而非把四軸塞進 `PageVM`／`FieldVM`（§3.1 理由：FieldVM 對「非值狀態帶值」會 raise，①的缺漏數列無法表達）；該路線需 **G4B 第五個精確 import 例外**（受保護守衛，須客戶例外裁示）；第 2／3 層（逐列明細）另需 `SHOWN_FOLDS`／`P3_ALLOWED_EXPANDER_TITLES` 擴白名單（亦須客戶例外），故建議切片先只做**第 1 層摘要**（§3.2）。

### 0.2 本稿不做的事
- 不改 `four_axis_vm.py` 的任何字串；不翻 `draft` 旗標；不新擬 GPT 未審的字串（§2.6 僅列）。
- 不宣稱任何 UI 已變更、不宣稱 Copy Gate 已過、不宣稱 D1／O1 已核。
- 不查／不碰權利（RIGHTS）、公式、分母口徑、取數 Gate；R7 §3「未核軸級聚合維持無法判定」原樣保留。

### 0.3 未驗證／未能執行（誠實揭露）
- **未經第二組獨立複驗**；§1 的輸出是本組在本機離線自跑（`PYTHONPATH=. python3 …`，Python 環境見 §1.1）。
- **未用任何真實取得的資料**：全 repo 目前無 producer；「Real-shaped」＝走生產入口函式、讀本機 repo 內的 R2 清單檔與 `DATA_REGISTRY`，**不是**真實抓取結果。所有其他情境為手造 fixture。
- **未跑真實 TWSE 休市表**：③ 的 `twse` 情境僅用測試同款的「空休市曆」`CalendarSets`（`closed=∅`），**不代表真實交易日曆下的落後天數**。
- **未開瀏覽器／未跑 AppTest／未量任何畫面**；§3 的守衛影響為「讀測試原文」的推論，未逐一對草案切片實跑。
- 本機 `python3 -m pytest`（基準 SHA，未改任何檔）：`tests/test_four_axis_vm.py`＋`tests/test_four_axis_page_service.py`＋`tests/test_ui2_guards.py` → **808 passed**（指令與結果見 §1.1）。其他受影響的 AppTest／viewport 測試**未跑**。
- GitHub 留言僅以 REST 讀取；PR #1418 目前是否已合併**未查**（GraphQL 在本環境不可用）。#1418 PR 本文表與 main 目前的 `REASON_TEXT`／`LABEL_TEXT` 字串**逐字一致**（FACT，§2.1 程式比對），故文案基準以「#1418 原稿＝main 現況」並用。

---

## 1. VM 合格性（實跑輸出）

### 1.1 方法與環境（FACT）
- 入口：`src/services/four_axis_page_service.py::get_four_axis_page_vm`（:17）＝ `get_four_axis_status_supply`（`src/services/four_axis_data_health_service.py:191`）→ `.to_plain_dict()` → `build_four_axis_vm`（`src/services/ui2/four_axis_vm.py:564`）。
- 指令（repo 根）：`PYTHONPATH=. python3 <本機暫存腳本>`；腳本只 import 本 repo 模組、不連網。附帶「`No module named FinMind`」警告為既有 import 副作用，與本題無關。
- 守衛基線：`PYTHONPATH=. python3 -m pytest tests/test_four_axis_vm.py tests/test_four_axis_page_service.py tests/test_ui2_guards.py -q -p no:cacheprovider` → `808 passed`（基準 SHA，未改檔）。

### 1.2 情境分類：Real-shaped vs FIXTURE
| 代號 | 類別 | 輸入 | 說明 |
|---|---|---|---|
| S1 | **Real-shaped（生產入口、無 producer）** | `get_four_axis_page_vm()` 全預設 | 讀本機 R2 清單檔＋`DATA_REGISTRY`（76 筆）；`segments`／`correctness_records`／`freshness_items` 皆 None＝今日生產現況 |
| S2 | FIXTURE | ③：`^VIX` 經 `calendar_kind_for_registry_identifier("^VIX")`＝`weekday`，無 TWSE 休市表 | 映射函式今日**無非測試呼叫端**（§1.5-D11） |
| S3 | FIXTURE（Real-shaped 形狀） | ③：`^TWII`（映射→None）、`pcRatio`（calendar_kind=None） | 示範「日曆未映射」＝`calendar_unavailable` |
| S3b／S3c | FIXTURE | ③：`twse` 無休市表／用測試同款空休市曆 | 含 monthly（範圍外） |
| S4 | FIXTURE | ②：兩筆紀錄（一筆五欄齊、一筆缺欄＋NaN 值） | 權利 fail-closed 實測 |
| S5～S5f | FIXTURE | ④：3/4 有值、None、段數不齊、矛盾段、全未採用 0/4、非序列字串 | 含 digest 覆蓋各類 |
| S6～S7f | FIXTURE | ①：已知好值、無效分母（None／0／-1／True／超額／已取得 None／空 id）、容器錯、無分母、重複 id、真 0 | 經 `build_four_axis_status_payload` |
| S8 | FIXTURE | 壞 payload：None／`[]`／`{}`／str／缺 axes／壞 axes | VM 不 raise |
> **FAKE（`tests/fixtures/ui2_fake*` 的 FAKE 場景）本稿未使用。** 「FIXTURE」＝本組手造於腳本內、與 `tests/test_four_axis_vm.py` 同風格的輸入；**不是**真實資料。

### 1.3 實跑輸出（逐軸；`state`＝`AxisVM.summary.state`、`counts` 為 `CountVM.text`）
> 格式：`軸 | state | headline | scope`；`counts`／`reasons`（原因碼）／`rows`（列數與前 2 列：`列代號 狀態 狀態字樣 cells reasons`）。①在 S1 有 76 列，僅列前 2 列。以下為腳本實際輸出（僅刪去與該情境無關的軸）。

```text
▶ S1 REAL-shaped: production (no producers) get_four_axis_page_vm()
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['denominator_missing', 'acquired_missing', 'axis_aggregate_rule_undefined']
    rows: 76
      · registry:0 undeterminable ⬜ 無法判定 cells=['⬜ 無法判定', '⬜ 無法判定', '⬜ 無法判定'] reasons=['denominator_missing', 'acquired_missing']
      · registry:1 undeterminable ⬜ 無法判定 cells=['⬜ 無法判定', '⬜ 無法判定', '⬜ 無法判定'] reasons=['denominator_missing', 'acquired_missing']
② correctness | state=undeterminable | headline=僅結構檢查 | scope=structural_only
    counts: complete_count=⬜ 無法判定 incomplete_count=⬜ 無法判定
    reasons: ['rights_unverified', 'records_missing']
    rows: 0
③ freshness | state=undeterminable | headline=新鮮：⬜ 無法判定；過期：⬜ 無法判定；範圍外：⬜ 無法判定 | scope=daily_trading_day_only
    counts: fresh_count=⬜ 無法判定 stale_count=⬜ 無法判定 out_of_scope_count=⬜ 無法判定 complete_count=⬜ 無法判定 incomplete_count=⬜ 無法判定
    reasons: ['as_of_missing']
    rows: 0
④ onebrain_completeness | state=undeterminable | headline=有值段數：⬜ 無法判定；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=⬜ 無法判定 segment_count=4
    reasons: ['digest_coverage_missing', 'counts_missing']
    rows: 4
      · evidence_read_status not_evaluated ⬜ 尚未評估 cells=[] reasons=[]
      · batch_completion not_evaluated ⬜ 尚未評估 cells=[] reasons=[]

▶ S2 FIXTURE: freshness ^VIX mapped (weekday calendar), no TWSE calendar
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
③ freshness | state=undeterminable | headline=新鮮：1；過期：1；範圍外：0 | scope=daily_trading_day_only
    counts: fresh_count=1 stale_count=1 out_of_scope_count=0 complete_count=2 incomplete_count=0
    reasons: ['axis_aggregate_rule_undefined']
    rows: 2
      · ^VIX ok None cells=['1 weekday'] reasons=[]
      · ^VIX_old stale ⚠ 過期 cells=['11 weekday'] reasons=[]

▶ S3 REAL-shaped: unmapped calendar (^TWII/pcRatio→None)
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
③ freshness | state=undeterminable | headline=新鮮：⬜ 無法判定；過期：⬜ 無法判定；範圍外：0 | scope=daily_trading_day_only
    counts: fresh_count=⬜ 無法判定 stale_count=⬜ 無法判定 out_of_scope_count=0 complete_count=0 incomplete_count=2
    reasons: ['axis_aggregate_rule_undefined']
    rows: 2
      · ^TWII undeterminable ⬜ 無法判定 cells=['⬜ 無法判定'] reasons=['calendar_unavailable']
      · pcRatio undeterminable ⬜ 無法判定 cells=['⬜ 無法判定'] reasons=['calendar_unavailable']

▶ S3b FIXTURE: twse w/o calendar (calendar=None) → calendar_unavailable
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
③ freshness | state=undeterminable | headline=新鮮：⬜ 無法判定；過期：⬜ 無法判定；範圍外：1 | scope=daily_trading_day_only
    counts: fresh_count=⬜ 無法判定 stale_count=⬜ 無法判定 out_of_scope_count=1 complete_count=0 incomplete_count=3
    reasons: ['axis_aggregate_rule_undefined']
    rows: 4
      · a undeterminable ⬜ 無法判定 cells=['⬜ 無法判定'] reasons=['calendar_unavailable']
      · b undeterminable ⬜ 無法判定 cells=['⬜ 無法判定'] reasons=['calendar_unavailable']

▶ S3c FIXTURE (test CAL, empty closed): fresh/stale/out-of-scope
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
③ freshness | state=undeterminable | headline=新鮮：2；過期：1；範圍外：1 | scope=daily_trading_day_only
    counts: fresh_count=2 stale_count=1 out_of_scope_count=1 complete_count=3 incomplete_count=0
    reasons: ['axis_aggregate_rule_undefined']
    rows: 4
      · a ok None cells=['1 trading_day'] reasons=[]
      · b stale ⚠ 過期 cells=['11 trading_day'] reasons=[]

▶ S4 FIXTURE: ② records (rights fail-closed)
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
② correctness | state=undeterminable | headline=僅結構檢查 | scope=structural_only
    counts: complete_count=0 incomplete_count=2
    reasons: ['rights_unverified']
    rows: 2
      · r1 undeterminable ⬜ 無法判定 cells=['-'] reasons=['rights_unverified']
      · r2 undeterminable ⬜ 無法判定 cells=['as_of,unit,currency,rights_status'] reasons=['rights_unverified', 'field_missing', 'value_not_finite']

▶ S5 FIXTURE: ④ digest segments 3/4 valued
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：3；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=3 segment_count=4
    reasons: ['axis_aggregate_rule_undefined']
    rows: 8
      · market ok None cells=['1'] reasons=[]
      · risk_cap missing ⬜ 資料未取得 cells=['0'] reasons=['not_loaded']

▶ S5b ④ segments None→missing
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：⬜ 無法判定；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=⬜ 無法判定 segment_count=4
    reasons: ['digest_coverage_missing', 'counts_missing']
    rows: 4
      · evidence_read_status not_evaluated ⬜ 尚未評估 cells=[] reasons=[]
      · batch_completion not_evaluated ⬜ 尚未評估 cells=[] reasons=[]

▶ S5c ④ bad segments: wrong count
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：⬜ 無法判定；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=⬜ 無法判定 segment_count=4
    reasons: ['segments_incomplete', 'counts_missing']
    rows: 4
      · evidence_read_status not_evaluated ⬜ 尚未評估 cells=[] reasons=[]
      · batch_completion not_evaluated ⬜ 尚未評估 cells=[] reasons=[]

▶ S5d ④ contradictory used+withheld / invalid reason / used not bool
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：⬜ 無法判定；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=⬜ 無法判定 segment_count=4
    reasons: ['segment_invalid', 'counts_missing']
    rows: 8
      · evidence_read_status not_evaluated ⬜ 尚未評估 cells=[] reasons=[]
      · batch_completion not_evaluated ⬜ 尚未評估 cells=[] reasons=[]

▶ S5e ④ all not valued 0/4
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：0；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=0 segment_count=4
    reasons: ['axis_aggregate_rule_undefined']
    rows: 8
      · market missing ⬜ 資料未取得 cells=['0'] reasons=['not_loaded']
      · risk_cap missing ⬜ 資料未取得 cells=['0'] reasons=['not_loaded']

▶ S5f ④ str segments (invalid container)
provenance gaps=['as_of_not_provided', 'measured_commit_not_provided'] as_of=None commit=None
④ onebrain_completeness | state=undeterminable | headline=有值段數：⬜ 無法判定；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=⬜ 無法判定 segment_count=4
    reasons: ['digest_coverage_invalid', 'counts_missing']
    rows: 4
      · evidence_read_status not_evaluated ⬜ 尚未評估 cells=[] reasons=[]
      · batch_completion not_evaluated ⬜ 尚未評估 cells=[] reasons=[]

▶ S6 FIXTURE ①: known-good 5/3, 2/2
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：2 | scope=None
    counts: denominator_count=7 acquired_count=5 missing_count=2
    reasons: ['axis_aggregate_rule_undefined']
    rows: 2
      · src_a missing ⬜ 資料未取得 cells=['5', '3', '2'] reasons=[]
      · src_b ok None cells=['2', '2', '0'] reasons=[]
④ onebrain_completeness | state=undeterminable | headline=有值段數：4；總段數：4 | scope=segment_valued_ratio_only
    counts: valued_segment_count=4 segment_count=4
    reasons: ['axis_aggregate_rule_undefined']
    rows: 8
      · market ok None cells=['1'] reasons=[]
      · risk_cap ok None cells=['1'] reasons=[]

▶ S7 ① invalid denominators: None/0/-1/True/exceeds/acquired None/str
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['denominator_missing', 'acquired_missing', 'denominator_zero', 'denominator_invalid', 'acquired_exceeds_denominator', 'invalid_source_id', 'axis_aggregate_rule_undefined']
    rows: 7
      · a undeterminable ⬜ 無法判定 cells=['⬜ 無法判定', '⬜ 無法判定', '⬜ 無法判定'] reasons=['denominator_missing', 'acquired_missing']
      · b undeterminable ⬜ 無法判定 cells=['0', '⬜ 無法判定', '⬜ 無法判定'] reasons=['denominator_zero', 'acquired_missing']

▶ S7b ① acquired container invalid / None
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['acquired_container_invalid', 'axis_aggregate_rule_undefined']
    rows: 1
      · a undeterminable ⬜ 無法判定 cells=['3', '⬜ 無法判定', '⬜ 無法判定'] reasons=['acquired_container_invalid']

▶ S7c ① acquired None (production shape)
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['acquired_missing', 'axis_aggregate_rule_undefined']
    rows: 1
      · a undeterminable ⬜ 無法判定 cells=['3', '⬜ 無法判定', '⬜ 無法判定'] reasons=['acquired_missing']

▶ S7d ① no denominators
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['no_denominators']
    rows: 0

▶ S7e ① duplicate source id
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：⬜ 無法判定 | scope=None
    counts: denominator_count=⬜ 無法判定 acquired_count=⬜ 無法判定 missing_count=⬜ 無法判定
    reasons: ['duplicate_source_id', 'axis_aggregate_rule_undefined']
    rows: 2
      · a undeterminable ⬜ 無法判定 cells=['3', '⬜ 無法判定', '⬜ 無法判定'] reasons=['duplicate_source_id']
      · a undeterminable ⬜ 無法判定 cells=['3', '⬜ 無法判定', '⬜ 無法判定'] reasons=['duplicate_source_id']

▶ S7f ① true zero acquired 0/3
provenance gaps=[] as_of='2026-12-07' commit='abc'
① acquisition | state=undeterminable | headline=缺漏數：3 | scope=None
    counts: denominator_count=3 acquired_count=0 missing_count=3
    reasons: ['axis_aggregate_rule_undefined']
    rows: 1
      · a missing ⬜ 資料未取得 cells=['3', '0', '3'] reasons=[]

▶ S8 malformed payload: None
provenance gaps=[] as_of=None commit=None
① acquisition | state=undeterminable | headline=⬜ 無法判定 | scope=None
    counts: (none)
    reasons: ['payload_invalid']
    rows: 0
② correctness | state=undeterminable | headline=⬜ 無法判定 | scope=structural_only
    counts: (none)
    reasons: ['rights_unverified', 'payload_invalid']
    rows: 0
③ freshness | state=undeterminable | headline=⬜ 無法判定 | scope=daily_trading_day_only
    counts: (none)
    reasons: ['payload_invalid']
    rows: 0
④ onebrain_completeness | state=undeterminable | headline=⬜ 無法判定 | scope=segment_valued_ratio_only
    counts: (none)
    reasons: ['payload_invalid']
    rows: 0

▶ S8 malformed payload: axes only empty
provenance gaps=[] as_of=None commit=None
① acquisition | state=undeterminable | headline=⬜ 無法判定 | scope=None
    counts: (none)
    reasons: ['axis_missing']
    rows: 0
② correctness | state=undeterminable | headline=⬜ 無法判定 | scope=structural_only
    counts: (none)
    reasons: ['rights_unverified', 'axis_missing']
    rows: 0
③ freshness | state=undeterminable | headline=⬜ 無法判定 | scope=daily_trading_day_only
    counts: (none)
    reasons: ['axis_missing']
    rows: 0
④ onebrain_completeness | state=undeterminable | headline=⬜ 無法判定 | scope=segment_valued_ratio_only
    counts: (none)
    reasons: ['axis_missing']
    rows: 0
```

補充事實（S1 同次執行）：母集 `registry_total=76`、`r2_row_total=61`、`candidate_count=76`、`exclusion_count=15`（`outside_registry` 13、`not_a_data_source` 1、`no_registry_reference` 1；全部只在 payload 的 `denominator_universe`，**VM 不帶**，見 D3）。`RIGHTS_VERIFIED_SOURCE_AVAILABLE=False`（`src/compute/health/four_axis_data_health.py:82`，用於 :313）。

另跑一組「逐列資料日／來源」對照（FIXTURE；`as_of="2026-12-07"`、一項 `^VIX` 資料日 2026-12-04）：
```text
③ 列 ^VIX  state=ok  RowVM.as_of=2026-12-07  as_of_text=2026-12-07  source=docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md  cells=['1 weekday']
① 列 registry:0  as_of_text=2026-12-07  source_text=docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md
```
（該項自己的資料日 2026-12-04 沒有出現在任何 VM 欄位；詳 D1。）

### 1.4 不變量檢查（對 §1.3 全部情境）
| 不變量 | 結果 | 依據 |
|---|---|---|
| 四軸固定 ①②③④、並列 | ✅ 每個情境皆 4 軸、`order` 1..4；壞 payload 亦回完整四軸 | S1～S8；`AXIS_ORDER` `four_axis_vm.py:37` |
| 無總分／總燈／加權鍵 | ✅ 全情境 `to_plain_dict()` 遞迴鍵集合與 `{score,total_score,overall,weighted,weight,composite,light,grade}` 無交集 | 腳本逐情境輸出 `any total-score key: False`；`FourAxisVM` 僅 `axes/provenance/copy_is_draft`（:238-242） |
| 無第 6 態（DEC-124 五態＋`undeterminable`） | ✅ 觀測到的 `state` 值只有 `ok／missing／stale／not_evaluated／undeterminable`；本稿情境未見 `unavailable`（compute 端目前只產生 `OK`／`STALE` 的 `field_state`；VM 路徑上 `unavailable` 只有在上游輸入帶該值時才可能出現，未測） | 腳本逐情境 `states:`；`_FIELD_STATE_BY_VALUE`（:264） |
| missing ≠ 0 | ✅ None→`⬜ 無法判定`（S1 全 None；S7 各無效分母）；真 0 顯示「0」（S7f：`acquired_count=0`、`missing_count=3`；S5e：`valued_segment_count=0`）；payload 層 `ratio` 在分母未定時為 None、真 0 為 0.0（另跑 4 組：分母 None→`None`、分母 0→`None`、3/4→`0.75`、0/4→`0.0`）；VM 本身**不帶 ratio 欄**（`grep ratio four_axis_vm.py` 只命中檔頭 docstring、scope 常數名與原因碼 `ratio_out_of_range` 的文案） | S1／S5e／S7／S7f；`_count()` :275-277（bool 不當 int） |
| 靜態骨架不冒充完整 | ✅ 生產入口（S1）四軸皆 `undeterminable`＋原因；④ 的「總段數：4」是常數 4（`total_count=len(SEGMENTS)`），與「有值段數：⬜ 無法判定」並列，不是 0/4 | S1；`four_axis_data_health.py:481` `_undetermined_onebrain`（`total_count=len(SEGMENTS)`） |
| ② 恆 fail-closed | ✅ S4：五欄齊的 `r1` 仍為 `undeterminable`＋`rights_unverified`；`complete_count=0`；輸出無「正確」「通過」（測試 `TestAxis2NoClaim` 亦守） | `four_axis_vm.py:453`（②每列強制 UNDET）；:438 |
| 壞輸入不 raise | ✅ S8：None／`[]`／`{}`／str／缺 axes／壞 axes 皆回四軸＋`payload_invalid`／`axis_missing`／`axis_invalid` | `build_four_axis_vm` :564-597 |
| ③ 日曆：`^VIX` 映射 vs 未映射 | ✅ 映射→`weekday` 可判（S2：`^VIX` 落後 1 weekday＝fresh、`^VIX_old` 落後 11＝stale）；未映射／無出處→`calendar_unavailable`＋`incomplete_count`，不推定（S3：`^TWII`、`pcRatio`）；`twse` 無休市表同樣 `calendar_unavailable`（S3b） | `registry_calendar_map.py`（僅登 `^VIX`）；`_assess_fresh_item` `four_axis_data_health.py:387` |
| ④ digest 覆蓋各類 | ✅ None→`digest_coverage_missing`；段數不齊→`segments_incomplete`；矛盾段→`segment_invalid`＋逐段 `segment_problems` 列；全未採用 0/4→`有值段數：0`（真 0）；字串容器→`digest_coverage_invalid` | S5b～S5f |
| 軸級聚合 | ✅ 四軸的 `summary.state` 在**所有**情境皆 `undeterminable`；可量測時另附 `axis_aggregate_rule_undefined`（S2／S5／S6／S7f）— 與 R7 §3「未核軸級聚合維持無法判定」一致 | `_axis_level` :361-368 |

### 1.5 發現（皆為「渲染時需處理」；未發現違反 §1.4 不變量）
> 嚴重度只是撰寫者排序，非裁決。**D1、D2 建議在任何 render 前由 GPT／D1 判定處置方式**。

| # | 發現 | 類別 | 證據 |
|---|---|---|---|
| **D1** | **逐列 `as_of`／`source` 只讀該項自己的欄位（現況；原「取頁級 provenance」敘述已過期）**：`_row()`（`four_axis_vm.py:364-376`）逐列 `as_of`／`source` 只取該項 payload 的 `as_of`／`source`，缺＝「未取得」標示，**不以頁級 provenance（量測日、R2 清單路徑）頂替**；`prov` 僅為簽章相容、函式不讀。 | FACT（現碼） | §1.3 末段；`four_axis_vm.py:364-376` |
| **D2** | **③ 逐項資料日已於 payload 層透傳（現況；原「payload 層即丟失」敘述已過期）**：`FreshnessItemStatus` 現有 `as_of`／`source` 欄位（`four_axis_status_payload.py:98-107`，預設 None）。 | FACT（現碼） | `src/compute/health/four_axis_status_payload.py:98-107` |
| **D3** | **① 列代號是機器碼 `registry:N`，名稱被丟棄**：payload 的 `denominator_universe.candidates[i].name`（例：`registry:0`＝「美國核心 CPI 年增率」）與 `exclusions`、母集 `totals` 都**不進 VM**（`four_axis_vm.py` 全檔無 `universe`）。`expected_count_status='no_reliable_field'` 也不進 VM。 | FACT | `grep universe four_axis_vm.py` 無命中；S1 附註 |
| **D4** | **三處「未審字串」直接外露**（§2.6）：`lag_unit` 原碼（`weekday`／`trading_day`）接在落後數後（`1 weekday`，:479-481）；② 明細格 `missing_fields` 的 label 是**程式碼字面 `"missing_fields"`**、值是以逗號串接的欄位原名（`as_of,unit,currency,rights_status`）或 `-`（:450-451）；列代號含 ④ 的 `evidence_read_status` 等 4 個未涵蓋子項英文碼與四段名 `market/risk_cap/holdings/actions`。 | FACT | S1／S4；`four_axis_vm.py:450,479-481` |
| **D5** | **未知原因碼原樣外露**：`ReasonVM.text=None`＋`code` 為上游任意字串（S5d：`withheld_reason="bogus"` → `ReasonVM(code='bogus', text=None)` 進入列 `reasons`）。VM 註解要求呈現層「只顯示碼、⛔ 自編說明」，但「顯示上游任意碼本身」是否可接受＝OPEN。 | FACT／OPEN | `_reason_vm` :308-310；S5d |
| **D6** | **② 把「權利未核」放在軸內**：② 每列、整軸皆帶 `rights_unverified`，軸標題為「結構檢查（權利未核）」；R7 §3 寫「權利逐源獨立，不入四軸、不推定已核」。VM 目前同時做到「不推定已核」，但「權利不入四軸」與「②帶權利原因碼」的關係未見裁示。 | INFERENCE／OPEN | R7 §3；`four_axis_vm.py:143,438`；`four_axis_data_health.py:313` |
| **D7** | **同一標籤鍵在 ②③ 語意不同**：`complete_count`／`incomplete_count` 在 ③ ＝已判（FRESH/STALE）／判不出；在 ② ＝「結構齊備」／其餘（而 ② 因權利恆未核，`complete_count` 實務恆 0，S4 為 `0／2`）。GPT 取代標籤「已判定」「無法判定」套用到 ②，會讀成「0 筆已判定、2 筆無法判定」，但這兩筆其實都被檢查過。 | INFERENCE／OPEN | `four_axis_data_health.py:322-`（②計數）；:409-（③計數）；`LABEL_TEXT` 兩軸共用鍵 |
| **D8** | **④ 逐段 `FieldState` 對映粗**：所有「未採用」段（含 `stale`、`pit_violation`、`partial`、`not_loaded`）一律 `FieldState.MISSING`＝狀態字樣「⬜ 資料未取得」，原因字樣另顯（例：`not_loaded`「尚未載入」）→ 同列出現「資料未取得」＋「尚未載入」。`TEXT_NOT_LOADED`（"⬜ 尚未載入"，屬 `not_evaluated` 表）存在但未用於此。 | FACT／INFERENCE | `four_axis_vm.py:517`；`text.py` `ALLOWED_STATUS_PREFIXES` |
| **D9** | **無「正常」字樣**：`FieldState.OK` 的 `status_text=None`（`_STATUS_TEXT`，`four_axis_vm.py:164-165`）；R6 線框 §3.3 寫的「可用／部分缺值／過期／錯誤」中，「可用」「部分缺值」在 VM／既有 L1 字樣表**都不存在**。第 1 層的軸級 state 又恆為 `undeterminable`，所以第 1 層**永遠沒有「好」的字樣可顯示**（符合 R7，但 render 不得自創）。 | FACT／OPEN | `_STATUS_TEXT`；R6 線框 §3.3（`NEWUI2_R6_NAV_THEME_TEXT_WIREFRAME_2026-12-06.md`） |
| **D10** | **① 軸合計跨來源直接相加**（S6：分母 7＝5＋2；已取得 5；缺漏 2）。payload 設計為「全有或全無」且不算比例；但「7」是否有跨來源單位一致性保證，未見文件。顯示為「分母：7」前請 GPT／D1 確認口徑。 | INFERENCE／OPEN | `four_axis_status_payload.py:_acquisition_status`（`reliable` 與 `sum(...)`） |
| **D11** | **目前無任何生產呼叫端**：`git grep` 於 `app*.py`、`src/ui2`、`src/ui` 對 `four_axis` 0 命中；`get_four_axis_status_supply` 的非測試引用僅 `four_axis_page_service.py`；`calendar_kind_for_registry_identifier` 僅定義處＋測試；`REASON_THRESHOLD_NOT_DECIDED` 僅常數與 `__all__`（`REASON_TEXT["threshold_not_decided"]` 為不會被產生的碼）。 | FACT | `git grep`（基準 SHA） |
| **D12** | **`threshold_not_decided`「門檻尚未核定」含 `ENGINEERING_VOCAB` 字樣「門檻」**（`tests/test_ui2_p1_human_text.py:47`）；該碼目前不會被產生（D11），但若日後出現且該頁在掃描範圍內會被判紅。另 `_NUMBERED_RX=[①②③④⑤]`（同檔 :53）禁止人類文字出現圈號，故軸標題**不得**以 ①②③④ 前綴呈現。 | FACT／INFERENCE | 同上 |


---

## 2. 具名文案逐列映射（只映射、不新擬）

### 2.1 來源與判讀規則
| 來源 ID | 內容 | 本稿用法 |
|---|---|---|
| **#1418-R1…R58／L1…L19** | PR #1418 本文 §5「REASON_TEXT／LABEL_TEXT 全部 draft 文案對照表」58＋19 列（順序與 `REASON_TEXT`／`LABEL_TEXT` 字典順序相同） | 「現行字串」欄；本組以程式逐列比對 PR 本文與 main：**58＋19 全部逐字相同、無缺列、無多列**（FACT） |
| **c7479834491**（GPT） | 「#1418 PR本文58原因＋19標籤已逐列審讀：未列改寫者產品語意接受原稿；下列取代為白話且不改機器碼…」＋空狀態 Q1–9 | 「GPT 取代」欄：**逐字抄錄**（22 原因＋8 標籤）；未列者＝原稿接受 |
| **c7480644972**（客戶） | A3：「核准已審查的四軸、空狀態、返回與跳轉文案，依各案具名已審原稿及GPT差額逐列映射，未審新文案不在範圍；保留機器語意、非作者複核與其他原Gate」 | 授權範圍＝**逐列映射已審者**；本檔不擴張 |
| **c7481495406／c7482285495**（GPT） | D-1：c7479834491＋A3 已涵蓋四軸已審 58＋19 及既有軸名，不能再以「整包 Copy 未裁」停工；原具名契約／第二組逐列對映／實測仍須核；「勿借 Risk Cap 專用語意、先驗合格 VM」 | 限制條件 |
> **狀態欄統一註記**：GPT c7479834491 自述「是 GPT 產品 Copy 審查；原具名客戶 Copy／凍結契約如要求另核仍保留；D／O 第二組逐列對映、原 Gate 後才移 draft／接 render；不是上線放行」。故下表**每一列**的狀態都是「待 D/O 第二組逐列對映」；`DraftText.draft` 旗標與 `copy_is_draft` **目前仍為 True**，且 `tests/test_four_axis_vm.py::TestCopyDraft`（:505-510）釘住 True——翻旗標需連同測試一起改，不在本稿範圍。
> **GPT 加註的兩條限制（非 render 字串）**：「②結構檢查不等於內容正確或權利已核」「④有值比例不等於 OneBrain 完整證據或可用」；以及「無分母／0 分母不顯 0%／100%」。GPT 未給這兩句的**逐字呈現字串**，本稿**不擬**（列入 §2.6-#8）。

### 2.2 原因碼 R1–R58（58 列）
> 原因碼會出現在 `AxisVM.reasons`、`RowVM.reasons`、`ProvenanceVM.gaps`（僅 `as_of_not_provided`／`measured_commit_not_provided`）。「本次觀測」＝§1.3 情境代號（`—`＝本次情境未觸發，僅靜態對照；**不代表不可達**）。

| # | 原因碼 | 現行字串（main＝#1418 原稿） | GPT 取代字串（c7479834491） | 來源 ID | 狀態 | 本次觀測 |
|---|---|---|---|---|---|---|
| R1 | `threshold_not_decided` | 門檻尚未核定 | （無；原稿接受） | #1418-R1 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R2 | `no_denominators` | 沒有任何分母 | 尚未定義應取得的資料項目 | #1418-R2 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S7d |
| R3 | `invalid_denominator_object` | 分母物件格式不符 | 應取得項目資料格式不符 | #1418-R3 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R4 | `invalid_source_id` | 來源代號格式不符 | （無；原稿接受） | #1418-R4 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S7 |
| R5 | `duplicate_source_id` | 來源代號重複 | （無；原稿接受） | #1418-R5 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S7e |
| R6 | `denominator_missing` | 分母缺漏 | 應取得項目數未知 | #1418-R6 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f、S7 |
| R7 | `denominator_zero` | 分母為 0，比例無意義 | 應取得項目數為0，無法計算比例 | #1418-R7 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S7 |
| R8 | `denominator_invalid` | 分母格式不符 | 應取得項目數格式不符 | #1418-R8 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S7 |
| R9 | `acquired_missing` | 已取得數缺漏 | 已取得項目數未知 | #1418-R9 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f、S7、S7c |
| R10 | `acquired_invalid` | 已取得數格式不符 | 已取得項目數格式不符 | #1418-R10 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R11 | `acquired_exceeds_denominator` | 已取得數超過分母 | 已取得項目數超過應取得項目數 | #1418-R11 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S7 |
| R12 | `acquired_container_invalid` | 已取得數容器格式不符 | 已取得項目資料格式不符 | #1418-R12 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S7b |
| R13 | `digest_coverage_missing` | 分析覆蓋資料缺漏 | 分析覆蓋紀錄缺漏 | #1418-R13 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5b、S7、S7b、S7c、S7d、S7e、S7f |
| R14 | `digest_coverage_invalid` | 分析覆蓋資料格式不符 | （無；原稿接受） | #1418-R14 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5f |
| R15 | `segments_incomplete` | 分段資料不齊 | （無；原稿接受） | #1418-R15 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5c |
| R16 | `segment_invalid` | 分段資料自相矛盾或格式不符 | （無；原稿接受） | #1418-R16 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5d |
| R17 | `records_missing` | 沒有逐筆紀錄 | （無；原稿接受） | #1418-R17 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S5、S5b、S5c、S5d、S5e、S5f、S6、S7、S7b、S7c、S7d、S7e、S7f |
| R18 | `field_missing` | 必要欄位缺漏 | （無；原稿接受） | #1418-R18 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S4 |
| R19 | `rights_unverified` | 權利尚未核定，不放行 | （無；原稿接受） | #1418-R19 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f、S6、S7、S7b、S7c、S7d、S7e、S7f、S8 |
| R20 | `value_not_finite` | 數值不是有限數 | 數值無效（非有限數） | #1418-R20 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S4 |
| R21 | `frequency_out_of_scope` | 非日頻，不在本軸範圍 | 非日頻資料，不在本次檢查範圍 | #1418-R21 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S3b、S3c |
| R22 | `as_of_missing` | 缺資料日 | （無；原稿接受） | #1418-R22 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S4、S5、S5b、S5c、S5d、S5e、S5f、S6、S7、S7b、S7c、S7d、S7e、S7f |
| R23 | `calendar_unavailable` | 交易日曆不可用 | （無；原稿接受） | #1418-R23 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S3、S3b |
| R24 | `lag_unknown_calendar` | 休市表有缺口，落後天數不明 | （無；原稿接受） | #1418-R24 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R25 | `as_of_invalid` | 資料日格式不符或晚於評估日 | （無；原稿接受） | #1418-R25 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R26 | `ratio_out_of_range` | 比例超出合理範圍 | （無；原稿接受） | #1418-R26 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R27 | `registry_missing` | 登記清單缺漏 | （無；原稿接受） | #1418-R27 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R28 | `inventory_missing` | 盤點清單缺漏 | （無；原稿接受） | #1418-R28 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R29 | `duplicate_row_id` | 盤點列代號重複 | （無；原稿接受） | #1418-R29 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R30 | `r2_inventory_unreadable` | 盤點檔無法讀取 | （無；原稿接受） | #1418-R30 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R31 | `r2_section_missing` | 盤點檔缺少必要章節 | （無；原稿接受） | #1418-R31 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R32 | `r2_row_malformed` | 盤點列格式不符 | （無；原稿接受） | #1418-R32 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R33 | `r2_declared_totals_missing` | 盤點檔缺少自述總數 | 盤點檔未記載總數 | #1418-R33 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R34 | `r2_row_count_mismatch` | 盤點列數與自述不符 | 盤點列數與記載總數不符 | #1418-R34 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R35 | `r2_row_ids_mismatch` | 盤點列代號與自述不符 | 盤點列代號與記載清單不符 | #1418-R35 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R36 | `registry_count_mismatch` | 登記數與盤點自述不符 | 登記數與盤點記載總數不符 | #1418-R36 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R37 | `as_of_not_provided` | 呼叫端未提供資料日 | （無；原稿接受） | #1418-R37 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f |
| R38 | `measured_commit_not_provided` | 呼叫端未提供量測版本 | （無；原稿接受） | #1418-R38 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f |
| R39 | `used_not_bool` | 段落使用旗標不是布林值 | 段落使用標記格式不符 | #1418-R39 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S5d |
| R40 | `used_with_withheld_reason` | 段落同時標示使用與拒用 | （無；原稿接受） | #1418-R40 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5d |
| R41 | `withheld_reason_missing` | 段落缺拒用原因 | 缺少未採用原因 | #1418-R41 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S5d |
| R42 | `withheld_reason_invalid` | 段落拒用原因不在已知集合 | 未採用原因無法辨識 | #1418-R42 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S5d |
| R43 | `no_stamp` | 缺資料戳記 | （無；原稿接受） | #1418-R43 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R44 | `stale` | 資料過期 | （無；原稿接受） | #1418-R44 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5d |
| R45 | `fetch_failed` | 取得失敗 | （無；原稿接受） | #1418-R45 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R46 | `undetermined` | 無法判定 | （無；原稿接受） | #1418-R46 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R47 | `pit_violation` | 違反時點規則 | 資料不符合分析時點要求 | #1418-R47 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R48 | `not_loaded` | 尚未載入 | （無；原稿接受） | #1418-R48 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S5、S5e |
| R49 | `partial` | 僅部分取得 | （無；原稿接受） | #1418-R49 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R50 | `payload_invalid` | 四軸資料結構不符，無法讀取 | （無；原稿接受） | #1418-R50 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S8 |
| R51 | `axis_missing` | 缺少此軸資料 | （無；原稿接受） | #1418-R51 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S8 |
| R52 | `axis_invalid` | 此軸資料結構不符 | （無；原稿接受） | #1418-R52 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S8 |
| R53 | `judgement_invalid` | 判定欄位缺漏或格式不符 | （無；原稿接受） | #1418-R53 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R54 | `reasons_missing` | 無法判定但未附原因 | （無；原稿接受） | #1418-R54 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R55 | `counts_missing` | 計數缺漏或格式不符 | （無；原稿接受） | #1418-R55 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5b、S5c、S5d、S5f、S7、S7b、S7c、S7d、S7e、S7f |
| R56 | `item_invalid` | 明細列格式不符 | （無；原稿接受） | #1418-R56 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 | — |
| R57 | `scope_unexpected` | 射程標示缺漏或與預期不符 | 檢查範圍缺漏或不符 | #1418-R57 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | — |
| R58 | `axis_aggregate_rule_undefined` | 本軸整體判定口徑尚未核定，僅列各項狀態 | 整體判定規則尚未核定，僅顯示各項狀態 | #1418-R58 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 | S1、S2、S3、S3b、S3c、S4、S5、S5b、S5c、S5d、S5e、S5f、S6、S7、S7b、S7c、S7e、S7f |

**計數核對（FACT）**：GPT 取代 22 條原因碼（`no_denominators`、`invalid_denominator_object`、`denominator_missing`、`denominator_zero`、`denominator_invalid`、`acquired_missing`、`acquired_invalid`、`acquired_exceeds_denominator`、`acquired_container_invalid`、`digest_coverage_missing`、`value_not_finite`、`frequency_out_of_scope`、`r2_declared_totals_missing`、`r2_row_count_mismatch`、`r2_row_ids_mismatch`、`registry_count_mismatch`、`used_not_bool`、`withheld_reason_missing`、`withheld_reason_invalid`、`pit_violation`、`scope_unexpected`、`axis_aggregate_rule_undefined`）；原稿接受 36 條。

### 2.3 標籤 L1–L19（19 列）
> 標籤鍵含四個軸標題（L1–L4）、十二個計數／欄位標籤、三個 scope 說明。

| # | 標籤鍵 | 現行字串（main＝#1418 原稿） | GPT 取代字串（c7479834491） | 來源 ID | 狀態 |
|---|---|---|---|---|---|
| L1 | `acquisition` | 取得完整度 | （無；原稿接受） | #1418-L1 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L2 | `correctness` | 結構檢查（權利未核） | （無；原稿接受） | #1418-L2 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L3 | `freshness` | 新鮮度（日頻） | （無；原稿接受） | #1418-L3 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L4 | `onebrain_completeness` | OneBrain 分析完整度 | （無；原稿接受） | #1418-L4 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L5 | `denominator_count` | 分母 | 應取得項目數 | #1418-L5 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L6 | `acquired_count` | 已取得 | （無；原稿接受） | #1418-L6 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L7 | `missing_count` | 缺漏數 | （無；原稿接受） | #1418-L7 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L8 | `complete_count` | 已判 | 已判定 | #1418-L8 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L9 | `incomplete_count` | 判不出 | 無法判定 | #1418-L9 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L10 | `out_of_scope_count` | 範圍外 | （無；原稿接受） | #1418-L10 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L11 | `fresh_count` | 新鮮 | 符合時效 | #1418-L11 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L12 | `stale_count` | 過期 | （無；原稿接受） | #1418-L12 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L13 | `valued_segment_count` | 有值段數 | 有資料值段數 | #1418-L13 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L14 | `segment_count` | 總段數 | （無；原稿接受） | #1418-L14 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L15 | `lag` | 落後 | 落後時間（須帶原合法單位） | #1418-L15 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L16 | `valued` | 有值 | 有資料值 | #1418-L16 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |
| L17 | `structural_only` | 僅結構檢查 | （無；原稿接受） | #1418-L17 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L18 | `daily_trading_day_only` | 僅日頻交易日 | （無；原稿接受） | #1418-L18 ＋ c7479834491（統括接受） | 原稿接受；待 D/O 第二組逐列對映 |
| L19 | `segment_valued_ratio_only` | 僅各段有值比例 | 僅計算有資料值的段落比例 | #1418-L19 ＋ c7479834491 | GPT 取代；待 D/O 第二組逐列對映 |

### 2.4 既有軸名（位置與對照）
| 位置 | ① | ② | ③ | ④ |
|---|---|---|---|---|
| `four_axis_vm.py:142-145`（`LABEL_TEXT`，L1–L4；現行＝#1418 原稿） | 取得完整度 | 結構檢查（權利未核） | 新鮮度（日頻） | OneBrain 分析完整度 |
| R6 線框 §3.3 第 113 行／H 列、`docs/DECISIONS.md` DEC-236 對照（第 11899 行）、repo 內 agent 規格檔 | 取得完整度 | **正確性** | 新鮮度 | OneBrain 分析完整度 |
| R7 §3 | 取得完整度 | 正確性 | 新鮮度 | **分析完整度**（無「OneBrain」前綴） |
- FACT：VM 的 ② 標題、③ 標題與文件軸名**不完全相同**（②＝「結構檢查（權利未核）」vs「正確性」；③ 多「（日頻）」）。
- GPT c7481495406 稱「已審 58＋19 及既有軸名」已涵蓋；但 c7479834491 對 L2 `correctness`（②標題）**無取代**（＝原稿接受），因此「既有軸名」指 VM 標題還是文件軸名＝ **OPEN（Q7）**。本稿不替它擇一。
- 軸的機器碼（`acquisition`／`correctness`／`freshness`／`onebrain_completeness`）不外露，僅為鍵。

### 2.5 GPT 取代字串之間／與原稿之間的一致性觀察（INFERENCE；供 GPT 取捨，非裁決）
| # | 觀察 | 涉及列 |
|---|---|---|
| a | 原因用「已取得**項目數**」「應取得**項目數**」，但標籤 `acquired_count` 維持原稿「已取得」（`denominator_count` 才改為「應取得項目數」）；同一列計數的兩個格欄標籤詞彙不成對 | R9–R12、L5／L6 |
| b | 「無法判定」同時是：狀態字樣（⬜ 無法判定，既有常數）、`incomplete_count` 標籤（GPT 新）、`undetermined` 原因碼文案（原稿）、`reasons_missing`「無法判定但未附原因」。三者可能同列／同區塊出現（§1.3 S1 的 ② 區：狀態＝⬜ 無法判定、計數標籤＝無法判定） | L9、R46、R54 |
| c | 「拒用」（`used_with_withheld_reason`「段落同時標示使用與拒用」，原稿）對「未採用」（`withheld_reason_missing`／`withheld_reason_invalid`，GPT）；「分段資料」（`segments_incomplete`／`segment_invalid`，原稿）對「段落」（GPT） | R39–R42、R15–R16 |
| d | `denominator_missing` 另被 ④ 的 0/0 路徑重用（`four_axis_vm.py:539-540`）；GPT 文案寫「應取得**項目**數未知」，④ 的單位是**段**。該路徑今日不可達（`total_count` 恆為 4），屬潛在語意落差 | R6 |
| e | `lag`「落後時間（須帶原合法單位）」：現行 VM 外露的是原碼 `weekday`／`trading_day`（D4），**沒有任何已審的單位顯示字串**；GPT 未供 | L15 |
| f | `valued`「有資料值」現在的值是 `1`／`0`（`four_axis_vm.py:518-519`）而非文字，且標籤描述的是「是否」；呈現成「有資料值：1」之可讀性未驗 | L16 |
| g | ② 與 ③ 共用 `complete_count`／`incomplete_count` 標籤鍵（D7） | L8、L9 |

### 2.6 VM 會外露、但不在 58＋19 內的字串／欄位（**只列、不擬；未審**）
> 「現行形態」是 VM 實際輸出；是否需要新文案、是否可直接以機器碼呈現，**皆為 OPEN**。以下 11 類之外，另有「既有 L1 凍結常數」（§2.6-X）不算新字串。
| # | 類別 | 現行形態（FACT） | 備註 |
|---|---|---|---|
| 1 | ① 列代號 | `registry:0`…`registry:75`（`CandidateStatus.source_id`）；VM 不帶名稱（D3） | 名稱存在於 payload（例：`registry:0`＝美國核心 CPI 年增率），未入 VM |
| 2 | ④ 四段名與四個未涵蓋子項代號 | `market`／`risk_cap`／`holdings`／`actions`；`evidence_read_status`／`batch_completion`／`counter_evidence_coverage`／`analysis_version_validity`（子項狀態字樣用既有「⬜ 尚未評估」） | 無任何中文顯示名 |
| 3 | ② 明細格 | label 為程式字面 `missing_fields`；值為逗號串接欄名（`as_of,unit,currency,rights_status`）或 `-`（`four_axis_vm.py:450-451`） | 欄名五個：`source／as_of／unit／currency／rights_status` |
| 4 | ③ 落後單位 | `{n} {lag_unit}`，單位原碼 `weekday`／`trading_day`（`:479-481`） | 見 §2.5-e |
| 5 | headline 組字格式 | `{標籤}：{文字}`，以「；」連接（`_headline` :323-324） | 格式本身未審 |
| 6 | provenance 欄名 | 資料日／來源／量測版本在 VM 無 label；值：`as_of`、`source`（R2 檔路徑）、`measured_commit`（sha 原樣） | `provenance.gaps` 的兩個碼有文案（R37、R38） |
| 7 | 逐列「資料日」「來源」欄名 | 值取自既有常數 `TEXT_ASOF_MISSING`／`TEXT_MISSING_NOT_FETCHED` 或頁級值（D1） | 欄名無；且語意有 D1 問題 |
| 8 | GPT 兩條限制句與 0 分母呈現 | c7479834491 只給限制語意：「②結構檢查不等於內容正確或權利已核」「④有值比例不等於 OneBrain 完整證據或可用」「無分母／0 分母不顯 0%／100%」 | **無逐字呈現字串**；本稿不擬 |
| 9 | 軸級「正常／部分缺值」字樣 | R6 線框提及「可用／部分缺值／過期／錯誤」；VM 的 `OK` 無狀態字樣（D9），既有 L1 表也無「可用」「部分缺值」 | 不得自創 |
| 10 | 區塊層級文案 | 四軸區塊標題、說明句、第 2／3 層標題、空狀態文案：**皆無** | 另與 `data_page.py:19-22` 現行「完整資料健康度尚未開放」衝突（§3.6-Q4） |
| 11 | 未知原因碼的呈現 | `ReasonVM(code=<任意字串>, text=None)`（D5；例：`bogus`） | 「只顯示碼」是否可接受＝OPEN |
**§2.6-X 既有 L1 凍結常數（VM 使用；非新字串）**：`TEXT_MISSING_NOT_FETCHED`「⬜ 資料未取得」、`ALLOWED_STATUS_PREFIXES["stale"][0]`「⚠ 過期」、`TEXT_UNAVAILABLE`「🔴 來源目前不可用」、`TEXT_NOT_EVALUATED`「⬜ 尚未評估」、`TEXT_ASOF_MISSING`「⬜ 資料日未提供」、`TEXT_RISK_CAP_UNDETERMINABLE`「⬜ 無法判定」（`four_axis_vm.py:26-29,164-171`；`shared/ui2_contract/text.py`）。

### 2.7 `TEXT_RISK_CAP_UNDETERMINABLE`：不可借用 vs 現況（FACT）
- **`four_axis_vm.py` 目前引用它**：:28（import）、:170（`_STATUS_TEXT[UNDETERMINABLE]`＝所有 `undeterminable` 狀態字樣）、:316（`_count_vm`：None 計數文字）、:357（`_fail_closed_axis` 的 headline）、:480（③ 落後 None 文字）；檔頭 docstring :12 亦寫明。測試亦斷言此字串（`tests/test_four_axis_vm.py:95,97,142,171,241,269,410`）。
- 該常數在 L0 的定位：`shared/ui2_contract/text.py:35-38`（~~34-38~~ 2026-12-07 修訂版行號更正：註解起於 :35，:34 為段落標題註解；「Risk Cap 在 Q1 數值 Gate 前恆「無法判定」…語意歸類＝Unable to Determine…亦為一般「無法判定」的預設字樣」）；同檔 :82-84 `JUDGEMENT_STATUS_PREFIXES["undeterminable"]` 只收 `(TEXT_RISK_CAP_UNDETERMINABLE, TEXT_NOT_EVALUATED_DATA_SHORT)` 兩個字樣；另一個含「無法判定」尾綴的混合字樣 `TEXT_NOT_APPROVED`（:28-30 註）被明文 ⛔ 使用。**兩條註解並存**，與 O-GAP-AUDIT-b 讀法一致。
- 其他 L3 VM 已把它當一般「無法判定」使用：`src/services/ui2/vm_common.py:28,70`。
- GPT c7482285495：「勿借 Risk Cap 專用語意」；AI2 c7481998555／O1 c7482032352：「不可直接當四軸字樣借用…不作可借用判定」。
- **本稿結論**：現況＝**已經在引用**；是否接受「既有 L0 一般預設字樣」讀法、或需新常數／L0 判定字樣表修改（受保護契約）＝ **OPEN（Q1）**。本稿**不新擬任何取代字串**，也不建議在 render 前先改。


---

## 3. render-only 最小切片草案（**不是授權**）

> 本節是設計草案，供 GPT／客戶／D1／O1 取捨。**任何一項都不放行 Gate、不取代 Copy Gate、不宣稱 UI 已變更。**

### 3.1 位置與路線
**位置（FACT／依文件）**：
- 頁面＝「🗂 資料與設定」`P4_DATA`（`shared/ui2_contract/pages.py:13`）。R7（`docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md` §2 第 24 行）：「資料與設定：唯一全站四軸、完整明細、取數及分析紀錄、通知/外觀偏好、進階診斷」；第 23 行：「資料與設定無投資AI」。R6 線框 §3.3：第一層＝四軸摘要（每軸狀態詞＋缺漏數）、第二層＝覆蓋與逐來源明細、第三層＝進階診斷預設收合。
- A2（客戶 c7480644972）：四投資頁頁底全寬唯一 OneBrain 槽；**設定頁無投資 AI**；靜態槽不等於 AI 接線 → 本切片**不在資料頁放任何 OneBrain 槽／按鈕／AI 呼叫**（`src/ui2/views/data.py` 只 import `_md／render_cards／render_sections／render_title`，不呼叫 `render_page_bottom_slot`）。
- 現行資料頁順序（`data.py:105-110`）：標題 → 第一屏（`first_screen_html`）→ 連線診斷（`render_diag`）→ 卡片 → 區塊（含白名單 `data_freshness_items`）。四軸摘要建議插在「第一屏之後」（R6 把它放在第一層）；確切位置＝OPEN（Q4）。

**路線選擇（INFERENCE，理由為讀碼）**：
| 路線 | 作法 | 評估 |
|---|---|---|
| A 塞進 `PageVM`／`FieldVM` | 把 `FourAxisVM` 轉成 `FieldVM` 區塊 | ❌ `FieldVM` 對「非值狀態帶值」會 raise（`tests/test_ui2_guards.py::test_non_value_states_reject_a_value`：MISSING 帶 value 即 ValueError），而 ① 的「缺漏 2」列既是 `missing` 又有數值；且會動 Evidence baseline／`SHOWN_FOLDS`。不建議 |
| **B 注入式獨立呈現區塊（建議）** | 新 view 函式只吃 `FourAxisVM`；殼層以**新增的末位可選參數**（預設 None＝與現況逐位元相同，同 `holdings` 先例）傳給資料頁；`app_ui2.py` 注入 | ✅ 不動 `PageVM`；先例＝連線診斷（`diag_check`）與持股（`holdings`）。**代價**：`app_ui2.py` 需 import `src.services.four_axis_page_service.get_four_axis_page_vm`，而 G4B 只放行四個精確 pair（`tests/test_ui2_guards.py:385-391`）→ **須第五個精確 pair＝受保護守衛變更，需客戶例外裁示（同第四 pair 先例）** |
| C 殼層／view 直接 import page service | — | ❌ 違反 G4b（`src/ui2` 只准 `src.services.ui2`） |
| D 把 page service 放進 `src/services/ui2/` | — | ❌ G2（VM 純度）禁 `pathlib`／`open`／`src.data`；`four_axis_data_health_service.py` 讀 R2 檔與 `DATA_REGISTRY` |

### 3.2 切片 D-1a（建議的最小面）：只做第 1 層摘要
- 呈現：四個軸區塊，**固定 ①②③④ 順序（以位置表達，不加圈號，見 D12）**；每軸只顯示 `AxisVM.title`、`summary.status_text`（既有 L1 字樣）、`summary.headline`、`scope_text`、`reasons[*].text`（已審字串）；**不顯示** ratio、百分比、總分、總燈、逐列明細。
- 不做：第 2／3 層（逐來源／逐項列）、取數與分析紀錄、通知／外觀偏好搬移（另案 U-1／#1431）、任何新文案、任何 OneBrain 槽。
- 前置（缺一不可）：
  - **P-1** D／O 第二組完成 §2 的逐列對映，並由 Copy Gate 認定 render 可用之字串（c7479834491：「D/O 第二組逐列對映、原 Gate 後才移 draft／接 render」）；
  - **P-2** §3.6 的 Q1（Risk Cap 字樣）、Q2（D1／D2 逐列資料日／來源）、Q4（第一屏文案衝突）、Q5（G4B 第五 pair）有答案；
  - **P-3** 若要顯示 §2.6 任一未審類別（列代號、單位、`missing_fields` 等），需另有已審字串或決定「不顯示」。
- 預期會動的檔（INFERENCE，未實作驗證）：`src/ui2/views/data.py`（`render` 增末位可選參數並呼叫新區塊）；新檔 `src/ui2/views/four_axis.py`（或同層）；`src/ui2/shell/app.py`（`run` 增末位可選參數，只傳給資料頁；現為 `VIEWS[page](vm, diag_check=diag_check)`，:93）；`app_ui2.py`（注入；:106-109）；`src/ui2/components/css.py`（若需樣式）；`tests/test_ui2_guards.py`（G4B 第五 pair＋teeth 負控）；新增 render 測試。**不動** `four_axis_vm.py`／compute／`four_axis_*_service.py`（除非 Q2／Q3 決定修 payload／VM，則另案）。

### 3.3 會受影響的既有守衛（逐項為「讀測試原文」所得；**未對草案實跑**）
| 守衛／測試 | 位置（FACT） | 對本切片的影響（INFERENCE） |
|---|---|---|
| **G4B 精確例外** | `tests/test_ui2_guards.py:385-391`（字典）、:401-（`check_l5_service_reads`）、:434-（「恰四條」斷言）、後續 teeth 參數列 | 路線 B 必須把 `("src.services.four_axis_page_service","get_four_axis_page_vm")` 加為第五 pair，並改「恰四條」斷言與 teeth 負控 → **受保護守衛變更，需客戶例外** |
| **G2 VM 純度** | `tests/test_ui2_guards.py:109-176`；`PURE_VM_FILES`（L0＋`src/services/ui2/`） | `four_axis_vm.py` 已通過（基準 808 passed）；本切片不改它則不受影響；若加 L3 轉接檔須維持純度 |
| **G9 producer／session key** | `tests/test_ui2_guards.py:525-` | 新 view 不得呼叫 `*_apply`／producer、不得讀寫非 `ui2_` 前綴 key；只收 VM 即合規 |
| **`SHOWN_FOLDS` 四方釘** | `src/ui2/views/_page.py:54-`；`tests/test_ui2_p3_evidence_preservation.py:51,411`、`tests/test_ui2_digest_excerpt_parity.py:229`、`tests/test_ui2_data_freshness_items_w3p1.py:478-480`、`tests/test_ui2_market_wired_status.py:563` | 第 1 層不需動；第 2／3 層若用 expander＋`SHOWN_FOLDS` → 四處測試皆紅，須客戶例外（GPT c7481495406：「擴白名單非純補強」） |
| **允許 expander 標題（資料頁）** | `tests/ui2_viewport/measure_viewport.py:666-672` `P3_ALLOWED_EXPANDER_TITLES["p4_data"]={"各項明細"}`；`tests/test_ui2_data_freshness_items_w3p1.py:481` | 資料頁任何**新 expander**（含不走 `PageVM` 的）在 viewport 量測會被判「不在白名單」→ 需同步例外 |
| **P3 evidence baseline** | `tests/fixtures/ui2_p3_evidence_baseline.json`；sha 釘在 `tests/test_ui2_active_contract_docs.py:726` | 路線 B 不動 `PageVM` → 預期不受影響（未實跑） |
| **人類文字詞彙掃描** | `tests/test_ui2_p1_human_text.py:39-53,91-97`（`ENGINEERING_VOCAB`、`_NUMBERED_RX=[①②③④⑤]`） | 區塊文字不得含圈號（D12）；任何含「門檻」「契約」「Gate」等字的字串不得外露（`threshold_not_decided` 字串含「門檻」，但目前不會被產生） |
| **第一屏文案釘** | `src/services/ui2/data_page.py:19-22`（「完整資料健康度尚未開放…」）；被 `tests/test_ui2_real_feed.py`、`test_ui2_data_freshness_items_w3p1.py`、`test_ui2_connection_diag_view.py`、`tests/fixtures/ui2_scenarios.py` 引用 | 顯示四軸後，第一屏「完整資料健康度尚未開放」與頁面並存會自相矛盾；改它＝動被釘字串，需 Copy Gate＋同步測試（Q4） |
| **`holdings=None` 逐位元相同模式** | `tests/test_p3_holdings_shell.py`（檔頭：`holdings=None`／未設定態與「沒有這個功能」畫面逐位元相同；其他三頁不變） | 新參數採同樣「預設 None＝現況」模式；該測試以 kwargs 呼叫 `run`，末位新增參數預期不影響（未實跑） |
| **四軸 VM 測試** | `tests/test_four_axis_vm.py`（`TestCopyDraft` :505-510 釘 `draft is True`；`TestAxis2NoClaim` 禁「正確」「通過」；`TestNoSixthState`） | 本切片不改 VM 字串則不動；若採 GPT 取代字串並翻 `draft`，測試需同步（另案、需 Copy Gate） |
| 其他未讀／未跑 | 連線診斷 view 測試、viewport 量測（390／320）、AppTest 資料頁 DOM 順序 | **未讀完、未跑**；任何插入點變動前必須實跑 |

### 3.4 保持不變（本切片不碰）
- 四軸診斷與判定（`four_axis_data_health.py`、`four_axis_status_payload.py`、`four_axis_denominator_universe.py`）、分母母集口徑、權利 fail-closed（`RIGHTS_VERIFIED_SOURCE_AVAILABLE=False`）、`registry_calendar_map.py`（僅 `^VIX`）。
- 取數 Gate／真取數 HOLD／額度／權利：不新增任何取數、不新增 producer、不呼叫投資 AI、不寫 session（除既有 `ui2_` UI 偏好）。
- 現有資料頁區塊（連線診斷、資料新鮮度總覽、各項明細）及其文案與白名單。
- R7 §3 的口徑：「未核軸級聚合維持無法判定，計數與明細保留；四軸獨立、無平均總分／總綠燈；不新增／替代既有 Data State／Capability 列舉」。

### 3.5 生產現況下切片會長什麼樣（FACT 推得，無新資料）
依 §1.3-S1：四軸皆「⬜ 無法判定」；① headline「缺漏數：⬜ 無法判定」、原因＝分母缺／已取得缺／軸級口徑未核；② 僅結構檢查＋權利未核＋無逐筆紀錄；③ 無逐項資料日；④ 有值段數未知、總段數 4。此為**正確且誠實**的呈現；切片**不得**為了「看起來有內容」而補值或轉成比例。

### 3.6 OPEN 問題（給 GPT／客戶／D1）
| # | 問題 | 為何卡住 |
|---|---|---|
| **Q1**（處置見 §4.1） | `TEXT_RISK_CAP_UNDETERMINABLE` 現已被 `four_axis_vm` 引用（5 處）：是否接受「L0 一般預設字樣」讀法，或需新字樣／修改 `JUDGEMENT_STATUS_PREFIXES`（受保護契約）？ | c7482285495／O1 皆稱不可借用；`text.py` 兩條註解並存 |
| **Q2** | D1／D2：逐列「資料日」「來源」現為頁級值／分母來源檔。render 應（a）不顯示逐列資料日／來源欄、或（b）先修 payload 帶逐項資料日（compute／payload 變更）？ | 否則誤導；修 payload 不屬 render-only |
| **Q3** | ① 列是否要顯示 R2 候選名稱（VM 需帶 `CandidateStatus.name`）？76 列的呈現層級（只摘要，或第 2 層）？ | 現為 `registry:N` |
| **Q4** | 四軸區塊位置（第一屏後？連線診斷前／後？）；與 `data_page.py:19-22`「完整資料健康度尚未開放…」及「資料新鮮度總覽」的並存／取代方式 | 文案被測試釘；R7「唯一全站四軸」 |
| **Q5** | 路線 B 的 G4B 第五 pair（`app_ui2.py` → `four_axis_page_service.get_four_axis_page_vm`）是否列入客戶例外裁示？有無不動 G4B 的替代 | 受保護守衛 |
| **Q6** | 第 2／3 層（逐列明細、進階診斷）是否用 expander？標題字串（新文案）與 `SHOWN_FOLDS`／`P3_ALLOWED_EXPANDER_TITLES["p4_data"]` 擴充 | 客戶例外＋新文案 |
| **Q7** | ② 的標題採「結構檢查（權利未核）」或「正確性」？「權利未核」放在軸內 vs R7「權利逐源獨立，不入四軸」（D6） | §2.4／D6 |
| **Q8** | `complete_count`／`incomplete_count` 在 ② ③ 的標籤是否分開（D7）；`acquired_count` 標籤是否隨「已取得項目數」調整（§2.5-a）；① 軸合計（D10）口徑 | 語意／詞彙一致 |
| **Q9** | 未知原因碼（D5）顯示方式；`lag` 單位顯示字串（§2.5-e、§2.6-#4）；`valued` 顯示（§2.5-f） | 無已審字串 |
| **Q10** | 軸級「正常」類字樣（D9）：R6 線框提及「可用／部分缺值」，VM／L1 無；render 是否只顯示「⬜ 無法判定」＋計數？ | 不得自創 |
| **Q11** | ④ 逐段狀態字樣（D8：未採用一律「資料未取得」）是否接受？ | 與原因字樣並列時語意不順 |
| **Q12** | `draft` 旗標與 `TestCopyDraft` 的處置（何時翻、由誰核、測試同步方式） | 測試釘 `draft is True` |

> **§3.6 各 Q 於 2026-12-07 修訂版的處置**：GPT c7482775146 已逐題給產品讀法／工程分流，逐題對應與 FACT 見 §4；上表問題原文保留，不重寫。

### 3.7 這份草稿的未驗證項（再列一次）
- 未經第二組複驗；§1 輸出為本組單次本機離線自跑；無真實資料、無真實休市表、無瀏覽器／AppTest／viewport。
- §3.3 的守衛影響為讀測試原文推論，未對任何草案實作實跑。
- #1418 是否已合併、主 CI 現況、c7482285495 之後是否有新裁示：**未查**。
- 「全 repo 無 `four_axis` 引用」「`threshold_not_decided` 不會被產生」「`calendar_kind_for_registry_identifier` 無非測試呼叫端」均為 `git grep -- '*.py'` 單次結果（不含 `.md`、`.yml`、動態呼叫），**不宣稱窮舉**。


---

## 4. 依 c7482775146 修訂（2026-12-07 第二版；GPT 產品讀法＋AI2 總管裁示）

> 性質：仍為**草稿—待 D1 核、非生效規則**。c7482775146 自述為「既有 R7/A3 產品語意與前置準備答覆，非新 Copy 核准或守衛／接線放行」；本節只記**事實查證與準備清單**，不翻 `draft`、不改守衛、不新擬字串。
> 基準：改稿時 worktree HEAD `c5e399a2`（#1432 head）；本節新增 FACT 皆於該 worktree 讀檔／離線實跑（`PYTHONPATH=. python3 -I …`，不連網）。

### 4.0 本輪最重要的三句（先講）
1. **四軸目前無 producer，不當交付**：生產入口 `get_four_axis_page_vm()` 在無 producer 下四軸皆「無法判定」；任何「已顯示四軸」都只是誠實的全未知，**不得**當成功能交付或資料健康證明（§4.9 grep 證據）。
2. **GPT 的假設有三處與程式事實不符或需修正**（§4.11 彙整）：①第一層 headline 現為「缺漏數」而非「已取得項目數」（Q8）；②「未採用」目前被映成「⬜ 資料未取得」且 `partial`／`stale` 等原因其實是「證據在、但未完整採用」（Q11）；③「工作日」與 code 自述的「平日」語意不同（Q9）。
3. **逐項真 provenance 目前幾乎全數丟失**（§4.2）：①②③④ 的逐項資料日／來源在 payload 層即被丟棄或僅頁級值，故第一階段**不得**顯逐列資料日與來源（GPT Q2 同向）。

### 4.1 Q1：「無法判定」是一般判定狀態（AI2 裁示：由 D1 核適用性；有語意衝突才提精確 amendment）
- **FACT（L0 原文；逐行讀自 `shared/ui2_contract/text.py`，未改動受保護 L0）**：
  - :35 `#: Risk Cap 在 Q1 數值 Gate 前恆「無法判定」（Freeze §0.1.4 第 3 點；逐字）。⛔ 此處不判定任何數值。`
  - :36 `#: 語意歸類＝Unable to Determine（必要輸入「目前曝險」無正式來源）；⛔ 等同 Not evaluated（DEC-124）。`
  - :37 `#: 亦為一般「無法判定」的預設字樣。無法判定 ≠ safe／neutral／no action／無需調整／可加碼。`
  - :38 `TEXT_RISK_CAP_UNDETERMINABLE = "⬜ 無法判定"`
  - :82–84 `JUDGEMENT_STATUS_PREFIXES["undeterminable"] = (TEXT_RISK_CAP_UNDETERMINABLE, TEXT_NOT_EVALUATED_DATA_SHORT)`（只收這兩個字樣）。
  - 他處 L3 VM 已作一般用途：`src/services/ui2/vm_common.py:28,70`。
- **判讀（INFERENCE）**：:37 的「亦為一般『無法判定』的預設字樣」是**程式註解**（非客戶逐字契約條文），文字上支持「一般預設字樣」讀法；與 GPT c7482775146 Q1（四軸「無法判定」是一般判定狀態，不承接 Risk Cap 金融語意）同向。**但**註解 :36 把字樣的「語意歸類」寫成 Risk Cap 的「目前曝險無正式來源」，四軸沿用時語意是否一致，由 D1 核；**未發現必須 amendment 的衝突（本組讀到的範圍）**。
- **處置**：由 **D1 核適用性**；**有語意衝突才提精確 amendment**（單字樣、不動 `JUDGEMENT_STATUS_PREFIXES` 結構）。本稿**不動受保護 L0**、不建議新常數。
- 未驗：「:37 是否為客戶核定語意」＝未查（只讀到程式註解，未回查 DEC-124／Freeze 原文）。

### 4.2 Q2：第一階段不顯逐列資料日與來源；逐項真 provenance 合法映射缺漏清單
**GPT 讀法**：不可把頁級日期／分母檔冒充逐列資料日／來源；首階段不顯誤導性逐列欄；另由 B1 核逐項真 provenance 的合法映射，未取得明示缺漏，後續明細不得省略真來源義務。與 §1.5-D1／D2 一致。

**缺漏清單（FACT：逐段讀碼；「輸入有／payload 無」指資料在輸入結構存在、但往下游被丟棄）**

| 軸 | 逐項資料日 | 逐項來源 | 證據（檔:行） | 缺漏／說明 |
|---|---|---|---|---|
| ① 取得完整度 | 無 | 登記項 `source`（提供者名，如 FRED）存在於 `DenominatorCandidate`，**未進 payload**；payload 只有 `source_id/name/expected_count/expected_count_status` | `src/compute/health/four_axis_denominator_universe.py:69-80`（`DenominatorCandidate` 欄位含 `source`／`identifier`／`frequency`／`source_ref`）；`src/compute/health/four_axis_status_payload.py:161-165`（`CandidateStatus` 四欄） | 逐項資料日：**缺（無取得數來源）**；逐項來源：registry 有、payload 丟；`source_ref` 是 R2 清單檔（分母來源），**不是**資料來源 |
| ② 結構檢查 | 輸入有（`CorrectnessRecord.as_of`） | 輸入有（`CorrectnessRecord.source`） | `src/compute/health/four_axis_data_health.py:269-278`；payload `CorrectnessItemStatus` 僅 `record_id/scope/checked/judgement/missing_fields/reasons`（`four_axis_status_payload.py:86-92`） | 輸入層有、payload 丟；且今日無任何傳入者（§4.9） |
| ③ 新鮮度 | 輸入有（`FreshnessInput.as_of`） | 無（輸入無 source 欄） | `src/compute/health/four_axis_data_health.py:337-343`；`FreshnessItemStatus` 無 `as_of`（`four_axis_status_payload.py:96-103`） | 資料日：輸入有、payload 丟（即 D2）；來源：**缺** |
| ④ 分析完整度 | 無（`SegmentInput` 只有 `segment/used/withheld_reason`） | 無 | `src/compute/health/four_axis_data_health.py:487-491` | 上游 Digest 側車 `SegmentEvidence` **有** `source`／`as_of`（`shared/decision_digest_coverage.py:70-85`），但轉入 `SegmentInput` 時未帶；`SegmentStatus` 亦無（`four_axis_status_payload.py:118-122`） |
| 頁級（四軸共用） | `provenance.as_of`＝呼叫端傳入量測日 | `provenance.source`＝R2 清單檔路徑 | `src/services/four_axis_data_health_service.py:216-221`（`PayloadProvenance(as_of=…, source=R2_INVENTORY_RELPATH, …)`） | 這是**量測基準**，不是逐項資料日／來源（D1） |

- **「未取得」明示缺漏**（供日後明細層使用，**不擬字串**）：①逐項資料日、③逐項來源、④逐項資料日與來源、①②④ 的逐項來源在 payload 層皆為「未取得」。映射需 compute／payload 變更（不屬 render-only）→ 由 B1 核可行性與權利；本稿**不建議**在 render 前以頁級值代填。
- 權利：無機器可讀逐源權利欄（`src/compute/health/four_axis_data_health.py:79-82` `RIGHTS_VERIFIED_SOURCE_AVAILABLE = False`），故任何逐源顯示的權利狀態一律「未核」。
- 未驗：「Digest 側車在生產是否真產出 `source`／`as_of`」＝未查（只讀型別定義）。

### 4.3 Q3：76 列使用可讀名稱；名稱與映射由 B1 核權利；置第 2 層，首層只摘要
- **GPT 讀法**：使用者明細用合法核定的可讀名稱，不顯示 `registry:N`；76 列放第 2 層按需，第一層只摘要，不擴母集；名稱／映射由 B1 自決並核權利。
- **FACT（合法可讀名稱來源是否存在）**：
  - `DATA_REGISTRY` 的 `name` 欄在檔頭自述為「資料中文名稱」（`src/data/core/data_registry.py:16`），76 筆（量測：ast 解析 76 項，見附錄 A）。
  - payload 已帶 `name`：`denominator_universe.candidates[i] = {source_id, name, expected_count, expected_count_status}`（離線實跑：`registry:9` → `VIX 恐慌指數`）；VM 不帶（D3）。故**名稱來源在 repo 內存在**；缺的是 VM 欄位與「顯示是否合規」的核定。
  - R2 清單另有各列 `label`（`InventoryRow.label`，`four_axis_denominator_universe.py:58-65`）；R2 檔「權利狀態」欄為**既有文件的文字轉錄、不裁決**，多為「無原文」／NV（`docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md` §1 讀表說明）。
  - 權利／使用核定：**無機器可讀欄**（`four_axis_data_health.py:79-82`）→ 全部「未核（NV）」；名稱本身能否外顯給使用者屬 B1 核。
- **附錄 A** 為 76 列「registry 序號 → 候選可讀名稱 → 檔:行 → 權利」草表（**僅映射草稿；名稱逐字取自 registry、未改寫、未新擬**；registry 無來源者本稿一律不編名稱——本次 76 筆皆有 `name`，無空缺）。
- 已知名稱風險（FACT）：`個股法人買賣超` 出現兩次（registry:20 TWSE、:36 FinMind）→ 單用名稱無法區分，區分字需另核；registry:17 的 `source` 註明含估算；registry:63 的 `identifier` 為彙總描述。
- 未驗：registry 名稱是否「清晰不誤導」的產品判斷（例：「前五大留倉」是否可單獨顯示）＝未審。

### 4.4 Q4：四軸摘要位置（產品候選詞，非核准）
- GPT 候選（原樣轉錄，**僅產品候選詞**）：四軸摘要置首屏內或緊接首屏、在低頻連線診斷前，保留必要缺漏可見；候選說明「目前顯示四項資料健康檢查；尚未取得或無法判定的資料會明確標示。」依真實接線情境修正；原 Copy／首屏釘與線框 Gate 保留；新舊新鮮度區只保留有區別的資訊、不刪證據，先線框。
- FACT（與 §3.3 一致，未變）：現行資料頁順序為標題 → 第一屏 → 連線診斷 → 卡片 → 區塊（`src/ui2/views/data.py:105-110`）；首屏文案「完整資料健康度尚未開放…」被測試釘（`src/services/ui2/data_page.py:19-22`），與新功能並存會自相矛盾（§3.3、§3.6-Q4）。
- 處置：**待線框**（UI 版面變更＝先出線框草稿等客戶拍板）；本稿不擬說明句、不改首屏字串。

### 4.5 Q5／Q6：列為「待集中例外」（本輪未被詢問）
- **Q5（G4B 第五 pair）**：GPT 讀法＝第五 pair 未放行；AI2 先核有無合法既有注入界面且不改守衛路徑；若無，才提精確 pair＋無 I/O 副作用／權利邊界／其他 import 負控＋同 head 獨立證據，再集中客戶例外，不用替代角色繞。本稿 §3.1／§3.3 的路線 B 描述仍有效，**不再推進**。
- **Q6（第 2／3 層 expander＋白名單）**：GPT 讀法＝第 2 層按需、第 3 層預設收合；具名實作草稿及 expander 白名單仍原 Gate；不暴露內部或私人資料；第 2／3 層待裁不阻擋無關摘要前置。
- 兩者均在「**待集中例外**」清單（本輪不向客戶單獨請示，成熟後集中）；§3.2 的 D-1a（只做第 1 層摘要）不依賴 Q6。

### 4.6 Q7：軸名「正確性」＋限定語（產品候選詞，非核准）
- GPT 候選（原樣轉錄）：正式軸名「正確性」，另清楚限定「目前僅檢查資料結構，未證實內容正確」；權利逐源獨立、不算四軸分數；未核權利可限制資料使用、不能顯示正確／通過；既有 `TestAxis2NoClaim` 保護不能直接改，名稱與判定聲明區分需具名草稿／負控及原 Gate。
- **FACT（與候選詞直接相撞的守衛）**：`tests/test_four_axis_vm.py:35` `FORBIDDEN_WORDS = ("正確", "通過")`；`TestAxis2NoClaim`（:275 起）斷言 ② 軸整段序列化內容、`LABEL_TEXT[AXIS_CORRECTNESS]`、`LABEL_TEXT[SCOPE_STRUCTURAL_ONLY]`、四個②原因碼文字皆不含該二詞。⇒ 「正確性」或「…未證實內容正確」若放在 ② 軸的 VM 字串內，**會讓該測試轉紅**；若改放呈現層而不進 VM，則需另核（受 P3 人類文字／其他守衛）。這與 GPT「不能直接改」同向。
- 處置：待具名草稿＋負控＋原 Gate；本稿**不改** `LABEL_TEXT`、不改測試。
- 與 D6／§3.6-Q7 的關係：GPT 讀法＝權利不入四軸分數、逐源獨立；VM 目前 ② 仍帶 `rights_unverified`（§1.5-D6）——是否保留為原因碼，待 D1。

### 4.7 Q8：①②③ 計數按實際意義分列；① 候選「已取得項目數」
- GPT 候選（僅產品候選詞）：①「已取得項目數」；0／未知不顯比率，不改機器碼或母集，不創聚合規則；②③ 計數按實際意義分列，不把已判定當正確／新鮮。
- **FACT（本輪離線小實跑；`assess_four_axis_data_health` → `build_four_axis_status_payload` → `build_four_axis_vm`；FIXTURE，非真實取得資料）**：

| 輸入（分母／已取得） | ① headline | counts（分母／已取得／缺漏數） | 列 cells | 有無比率 |
|---|---|---|---|---|
| 3／0 | `缺漏數：3` | 3／0／3 | `['3','0','3']` | 無（VM 無 ratio 欄；序列化結果不含 `ratio`） |
| 3／None | `缺漏數：⬜ 無法判定` | ⬜／⬜／⬜ | `['3','⬜ 無法判定','⬜ 無法判定']` | 無 |
| None／0 | `缺漏數：⬜ 無法判定` | ⬜／⬜／⬜ | `['⬜ 無法判定','0','⬜ 無法判定']` | 無 |
| 0／0 | `缺漏數：⬜ 無法判定` | ⬜／⬜／⬜ | `['0','0','⬜ 無法判定']` | 無 |

  - 真 0 顯示「0」、未知顯示「⬜ 無法判定」；**VM 沒有任何比率欄**，0／未知時「不顯比率」目前成立（FACT）。
  - 生產入口（無 producer）：分母 `expected_count` 恆 None（`expected_count_status='no_reliable_field'`，`four_axis_denominator_universe.py` 檔頭「expected_count 不編造」）；已取得數固定傳 `None`（`src/services/four_axis_data_health_service.py:212-214` 註解「目前無可靠來源 → None（不補 0）」）→ ① 今日**不可能出現任何數值**，皆「⬜ 無法判定」。
- **缺口（與 GPT 假設的差異）**：① 第一層 headline 現為「缺漏數：…」（`src/services/ui2/four_axis_vm.py:467` `_headline([missing])`），**不是**「已取得項目數」；`acquired_count` 的標籤現為原稿「已取得」（L6，GPT 未取代）。GPT 候選「已取得項目數」＝新詞，不在 58＋19 內；若第一層要以它為主，需改 VM headline 組成（VM 變更、非 render-only）。
- 另 D7 仍成立：② ③ 共用 `complete_count`／`incomplete_count` 鍵（§1.5-D7）；GPT 讀法＝按實際意義分列。

### 4.8 Q9／Q10／Q11：機器語意 FACT 與候選詞適用性
**Q9（未知原因、`weekday`／`trading_day` 單位、有值標示）**
- 未知原因：GPT 讀法＝顯「原因尚未辨識」候選，不外露任意 code／原值（§1.5-D5：目前 `ReasonVM(code=<任意字串>, text=None)`）。**候選詞僅為產品候選**；是否改變 VM 輸出（現行會帶 code 原值）＝VM 變更。
- **`lag_unit` 值的實際定義（FACT）**：
  - `weekday`（`shared/freshness_policy.py:127`）：`count_weekdays_after(as_of, today)`＝(as_of, today] 內**週一至週五**的天數，**不看任何休市表、不扣國定假日**（`shared/trading_days.py:161-168`）；程式自己的說明為「落後 {n} 個平日（上限 {max_lag}；美股以平日計，不扣美國假日）」（`shared/freshness_policy.py:264-268`）。目前只有 `^VIX` 映射為 `weekday`（`src/compute/health/registry_calendar_map.py`）。
  - `trading_day`（`shared/freshness_policy.py:126`）：(as_of, today] 內**台股交易日數**，依 `CalendarSets` 休市表（`shared/trading_days.py:134-`）。休市表有缺口時走區間法：**FRESH 取上界（「落後至多」）、STALE 取下界（「落後至少」）**（`shared/freshness_policy.py:277-285`、`FreshnessVerdict` docstring :196-197）；此時 VM 顯示的 `lag` 是**界線值、非精確值**，而 VM 只顯示數字＋單位原碼，**沒有「至多／至少」標示**（`src/services/ui2/four_axis_vm.py:479-481`）。
  - `period`（`shared/freshness_policy.py:128`）：月頻，③ 不評估（`frequency_out_of_scope`）。
- **候選詞適用性**：GPT 候選「交易日」→ 與 `trading_day`（台股交易日）**語意相符**，但須附帶上界／下界缺口的處理（NV：是否要標「至多／至少」）；GPT 候選「工作日」→ 與 `weekday` 的實際語意（**週一至週五，不扣假日**；程式自稱「平日」）**不完全相符**（「工作日」通常暗示已扣假日）→ **NV／待 D/B 核；程式自己的用詞是「平日」**。本稿不選詞。
- 「有值標示是／否僅在確證時」：④ 逐列 `valued` 現為 `1`／`0`（`four_axis_vm.py:518-519`，§2.5-f）；`valued=False` 一律映成 `FieldState.MISSING`（見 Q11）。確證條件＝`used is True` 且無 `withheld_reason`（`src/compute/health/four_axis_data_health.py:494-499`），`not_evaluated` 的子項（uncovered）不可顯示為「否」（未評估≠否）。
**Q10（軸級狀態）**：沿已核合法狀態映射；`_axis_level`（`four_axis_vm.py:361-368` 一帶）使四軸 `summary.state` 在所有已測情境皆 `undeterminable`；無軸級核定不稱正常／可用；只於缺證顯「無法判定」，不硬填全軸（與 D9 同向，無新增事實）。
**Q11（「未採用」≠資料未取得）**
- **「未採用」(withheld) 的機器語意（FACT）**：`SegmentEvidence.used=False` 且必有 `withheld_reason`∈ 七值封閉集（`shared/decision_digest_coverage.py:59-66`；四軸端自宣同集 `src/compute/health/four_axis_data_health.py:92-94`）：
  - `no_stamp`：沒有證據，或證據沒有日期戳（:59）；
  - `stale`：freshness 判為過期（:60）——證據**存在**；
  - `fetch_failed`：上游抓取明確失敗（:61）；
  - `undetermined`：新鮮度／抓取結果無法判定，保守不採用（:62）；
  - `pit_violation`：as_of／fetched_at 時序違反（:63）——證據存在但違規；
  - `not_loaded`：證據可用，但上游這一段根本沒載入／沒提供（:64）；
  - `partial`：證據可用，但只有一部分事實可用（:65）。
  - 檔頭第 5 點：`used` 的語意是「該段證據**完整**採用」，被拒用或只採到一部分（partial）都是 False（`decision_digest_coverage.py:35`）。
- **與現行 VM 的差距（FACT，同 D8）**：`valued=False` 一律映成 `FieldState.MISSING` → 狀態字樣「⬜ 資料未取得」（`four_axis_vm.py:517`、`_STATUS_TEXT` :164-171），即使原因是 `stale`／`partial`／`pit_violation`（證據存在）。這與 GPT「未採用≠資料未取得」**相反**；故 GPT 要求「不改 Data State／Capability 列舉、依原因分列」在現行 VM **無法僅靠 render 達成**（需 VM 狀態映射調整＋Copy／負控）。
- **候選詞適用性**：「未採用」作**原因文字**時語意相符（`used=False`）；作**狀態字樣**不相符（會把 `stale`／`partial` 說成未取得，或反之）。GPT 讀法本即「候選『未採用』只作原因文字」；其他分列用語（例如區分 `fetch_failed` 與 `not_loaded`）＝NV。
- 未驗：七個原因值各自的使用者可懂說法＝未擬、未審。

### 4.9 「四軸目前無 producer，不當交付」——grep 證據（FACT，含限制）
- **指令（repo 根、基準＝本 worktree HEAD `c5e399a2`）**：
  1. `git grep -nE "get_four_axis_page_vm|get_four_axis_status_supply|build_four_axis_vm|build_four_axis_status_payload" -- '*.py' ':!tests'` 去除 `def`／`__all__`／定義檔自身後，**非測試的呼叫端為 0**：命中僅 `four_axis_data_health_service.py`（`get_four_axis_status_supply` 內部呼叫 `build_four_axis_status_payload`，:216）與各檔 `__all__`／定義；**無任何 `app*.py`／`src/ui2`／`src/ui` 的呼叫**。
  2. `git grep -nE "four_axis|FourAxis" -- '*.py' ':!tests' ':!src/compute/health' ':!src/services/four_axis*' ':!src/services/ui2/four_axis_vm.py'` → **0 命中**（退出碼 1 為無命中）。
  3. `git grep -nE "correctness_records|freshness_items" -- '*.py' ':!tests'`（去 four_axis 檔）→ 只剩 `src/services/ui2/data_page.py:53` 與 `src/ui2/views/_page.py:60` 的**既有字串鍵 `data_freshness_items`**（與四軸無關的另一區塊鍵名）。
- **意義**：`segments`／`correctness_records`／`freshness_items` 三個 producer 輸入在非測試程式碼內**沒有任何呼叫端會傳**；生產入口四軸皆「無法判定」。**全未知／無 producer 的畫面不得當作交付或「資料已檢查」的證明。**
- **限制（不宣稱窮舉）**：僅 `-- '*.py'`；不含 `.md`／`.yml`／workflow／腳本以外的啟動檔；動態呼叫（`getattr`、字串組裝 import）看不到；本組未跑 CI／部署。

### 4.10 Q12：逐列「draft → final」翻譯清單（只列、不翻、不擬字串）
> GPT：AI2 安排 D/O 逐列核 c7479834491＋客戶 A3 及新候選清單、適用原 Copy／凍結 Gate 後，才能按**精確範圍**翻 `draft` 並同步守衛；**禁止整包先翻**。

- **現況（FACT）**：`REASON_TEXT` 58 條＋`LABEL_TEXT` 19 條在 `src/services/ui2/four_axis_vm.py` 皆以 `_d(...)` 建立（`draft=True`）；`tests/test_four_axis_vm.py::TestCopyDraft`（:505-510）釘 `draft is True`、`FourAxisVM.copy_is_draft`。**目前 77 條全部仍為 draft。**
- **清單 A：改採 GPT 字串後翻 final（原因 22）**（逐列「現行→GPT 取代」見 §2.2）：R2、R3、R6、R7、R8、R9、R10、R11、R12、R13、R20、R21、R33、R34、R35、R36、R39、R41、R42、R47、R57、R58。
- **清單 B：維持原稿、僅翻 final（原因 36）**：R1、R4、R5、R14、R15、R16、R17、R18、R19、R22、R23、R24、R25、R26、R27、R28、R29、R30、R31、R32、R37、R38、R40、R43、R44、R45、R46、R48、R49、R50、R51、R52、R53、R54、R55、R56（共 36；見 §2.2「（無；原稿接受）」）。
- **清單 C：標籤改採 GPT 字串（8）**：L5、L8、L9、L11、L13、L15、L16、L19。
- **清單 D：標籤維持原稿（11）**：L1、L2、L3、L4、L6、L7、L10、L12、L14、L17、L18。
- **清單 E：「D/O 逐列核對」須先過、不得機械翻的列（與 GPT 取代字串／語意相關，FACT 於上文）**：
  - R6（④ 0/0 路徑重用，§2.5-d）、L15（單位顯示，§2.5-e／§4.8）、L16（`valued` 1／0，§2.5-f）、L8／L9（②③共用鍵，D7）、L2（②標題 vs 「正確性」，§4.6）、R1（含「門檻」，D12）、R42／R41（「未採用」詞與狀態字樣的關係，§4.8）。
  - 以上列於清單 A–D 的歸屬不變，另需**額外**核對；本稿**不給最終字串**。
- **守衛同步（FACT，翻 `draft` 的連動面）**：`TestCopyDraft`、`TestAxis2NoClaim`（`FORBIDDEN_WORDS`）、`tests/test_ui2_p1_human_text.py` 的 `ENGINEERING_VOCAB`／圈號規則（D12）；任何翻轉需同批更新並實跑，**不得整包先翻**。
- **不在 58＋19 內、仍無已審字串的外露類別**：§2.6 的 11 類（列代號名稱、④ 四段名、②明細格欄名、單位顯示、區塊標題／空狀態、未知原因碼、兩條限制句等）；GPT 本輪對 Q4／Q7 給的是**產品候選詞**，不等同已審字串。

### 4.11 與先前草稿／GPT 假設的矛盾與修正（FACT 彙整）
| # | 內容 | 性質 |
|---|---|---|
| 1 | ① 第一層 headline＝「缺漏數」，非「已取得項目數」；GPT 候選為新詞，需 VM headline 變更（§4.7） | 與 GPT Q8 假設不符 |
| 2 | 「未採用」現被映成「⬜ 資料未取得」；`partial`／`stale`／`pit_violation` 的證據其實存在（§4.8）；「不改列舉、依原因分列」無法僅靠 render | 與 GPT Q11 假設不符 |
| 3 | `weekday`＝週一至週五不扣假日（程式自稱「平日」），GPT 候選「工作日」語意不完全相符；`trading_day` 區間法時顯示的是上／下界（§4.8） | 候選詞適用性風險 |
| 4 | 逐項 provenance：② 輸入有 source／as_of、③ 輸入有 as_of、④ 上游側車有 source／as_of，**全在 payload 層被丟**；①的逐項來源在 payload 丟（§4.2）。先前 §1.5-D2 只講到 ③ | 擴充先前 D2 |
| 5 | `text.py` 引用行號：註解為 :35–38（§2.7 原寫 :34-38，已於該行更正） | 先前稿行號小誤 |
| 6 | `TestAxis2NoClaim` 的 `FORBIDDEN_WORDS=("正確","通過")` 與 GPT 候選軸名「正確性」及限定語直接相撞（§4.6） | 守衛衝突，非矛盾；需具名草稿＋負控 |
| 7 | ① 今日不可能有數值：分母 `expected_count` 恆 None、已取得數固定 None（§4.7） | 補強先前 D3／S1 |

### 4.12 AI2／D1／O1 後續核對清單（本稿不處理）
1. Q1：D1 核「一般預設字樣」適用性；回查 DEC-124／Freeze 原文（本組未查）。
2. Q2：B1 核逐項 provenance 合法映射（需 payload／VM 變更）。
3. Q3：B1 對附錄 A 逐項核名稱外顯權利與區分字（含重複名稱）；R2 `label` 與 registry `name` 是否一致未比對。
4. Q8／Q11：VM headline／狀態映射變更是否在「render-only」範圍外（本稿判讀：是）。
5. Q9：D／B 核 `weekday`／`trading_day` 單位用語；上／下界標示需求。
6. Q5／Q6：待集中例外。
7. Q12：D/O 逐列核＋精確範圍翻 `draft`＋守衛同步。
8. 本節全部為單一作者草稿，**未經第二組獨立複驗**；§4.8 七個 `withheld_reason` 與 `weekday`／`trading_day` 語意為讀碼所得，**未對真實資料實跑**。

---

## 附錄 A：76 個登記項「可讀名稱候選」草表（草稿；不是核定）
> 來源：`src/data/core/data_registry.py` 的 `DATA_REGISTRY`（本組以 ast 解析取 `name`／`frequency`／dict 起始行；`registry:N`＝0 起算序號，與 ① 列代號 `registry:N` 一致）。名稱**逐字取自 registry**，未改寫、未新擬。「權利／使用核定」＝無機器可讀欄（`src/compute/health/four_axis_data_health.py:79-82`）→ 一律「未核（NV）」；R2 清單的權利欄為文字轉錄（不裁決）。行號為 dict 起始行（量測日 2026-12-07；會隨 registry 改動漂移，使用前請現場重跑）。

| registry 序號 | 候選可讀名稱（registry `name`） | 來源（檔:行） | 頻率 | 權利／使用核定 | 備註 |
|---|---|---|---|---|---|
| registry:0 | 美國核心 CPI 年增率 | `src/data/core/data_registry.py:72` | monthly | 未核（NV） |  |
| registry:1 | 台灣製造業 PMI (CIER) | `src/data/core/data_registry.py:80` | monthly | 未核（NV） |  |
| registry:2 | BLS CPI 備援 | `src/data/core/data_registry.py:86` | monthly | 未核（NV） |  |
| registry:3 | 道瓊工業指數 | `src/data/core/data_registry.py:95` | daily | 未核（NV） |  |
| registry:4 | S&P 500 | `src/data/core/data_registry.py:100` | daily | 未核（NV） |  |
| registry:5 | 那斯達克 | `src/data/core/data_registry.py:105` | daily | 未核（NV） |  |
| registry:6 | 費城半導體 SOX | `src/data/core/data_registry.py:110` | daily | 未核（NV） |  |
| registry:7 | 美元指數 DXY | `src/data/core/data_registry.py:115` | daily | 未核（NV） |  |
| registry:8 | 美債 10Y 殖利率 | `src/data/core/data_registry.py:120` | daily | 未核（NV） |  |
| registry:9 | VIX 恐慌指數 | `src/data/core/data_registry.py:125` | daily | 未核（NV） |  |
| registry:10 | 銅博士 | `src/data/core/data_registry.py:130` | daily | 未核（NV） |  |
| registry:11 | 加權指數 OHLCV | `src/data/core/data_registry.py:139` | daily | 未核（NV） |  |
| registry:12 | 櫃買指數 OHLCV | `src/data/core/data_registry.py:145` | daily | 未核（NV） |  |
| registry:13 | 大盤成交統計 | `src/data/core/data_registry.py:150` | daily | 未核（NV） |  |
| registry:14 | 個股本益比/殖利率/PBR | `src/data/core/data_registry.py:156` | daily | 未核（NV） |  |
| registry:15 | 個股日均價 | `src/data/core/data_registry.py:164` | daily | 未核（NV） |  |
| registry:16 | 上市公司基本資料 | `src/data/core/data_registry.py:169` | event | 未核（NV） |  |
| registry:17 | 漲跌家數 ADL | `src/data/core/data_registry.py:174` | daily | 未核（NV） | `source` 註明為估算＋精確源覆蓋（見 R2 A12）；名稱不得外顯為精確源（NV） |
| registry:18 | 除權息預告 | `src/data/core/data_registry.py:180` | event | 未核（NV） |  |
| registry:19 | 三大法人現貨買賣超 | `src/data/core/data_registry.py:189` | daily | 未核（NV） |  |
| registry:20 | 個股法人買賣超 | `src/data/core/data_registry.py:194` | daily | 未核（NV） | 名稱與他列重複（registry:20／:36），單用名稱無法區分，區分字 NV |
| registry:21 | 融資餘額 | `src/data/core/data_registry.py:199` | daily | 未核（NV） |  |
| registry:22 | OTC 主板每日報價 | `src/data/core/data_registry.py:204` | daily | 未核（NV） |  |
| registry:23 | OTC 三大法人 | `src/data/core/data_registry.py:210` | daily | 未核（NV） |  |
| registry:24 | 外資期貨留倉 | `src/data/core/data_registry.py:216` | daily | 未核（NV） |  |
| registry:25 | 期貨契約日資料 | `src/data/core/data_registry.py:221` | daily | 未核（NV） |  |
| registry:26 | 期貨日盤行情 | `src/data/core/data_registry.py:226` | daily | 未核（NV） |  |
| registry:27 | 選擇權契約日資料 | `src/data/core/data_registry.py:231` | daily | 未核（NV） |  |
| registry:28 | PCR Put/Call Ratio | `src/data/core/data_registry.py:236` | daily | 未核（NV） |  |
| registry:29 | 前五大留倉 | `src/data/core/data_registry.py:242` | daily | 未核（NV） |  |
| registry:30 | 前十大留倉 | `src/data/core/data_registry.py:247` | daily | 未核（NV） |  |
| registry:31 | 個股 K線 OHLCV | `src/data/core/data_registry.py:256` | daily | 未核（NV） |  |
| registry:32 | 月營收 | `src/data/core/data_registry.py:261` | monthly | 未核（NV） |  |
| registry:33 | 季財報（IS） | `src/data/core/data_registry.py:266` | quarterly | 未核（NV） |  |
| registry:34 | 季資產負債表 | `src/data/core/data_registry.py:271` | quarterly | 未核（NV） |  |
| registry:35 | 季現金流量表 | `src/data/core/data_registry.py:276` | quarterly | 未核（NV） |  |
| registry:36 | 個股法人買賣超 | `src/data/core/data_registry.py:281` | daily | 未核（NV） | 名稱與他列重複（registry:20／:36），單用名稱無法區分，區分字 NV |
| registry:37 | 三大法人合計 | `src/data/core/data_registry.py:287` | daily | 未核（NV） |  |
| registry:38 | 配息歷史 | `src/data/core/data_registry.py:293` | yearly | 未核（NV） |  |
| registry:39 | 公司基本資料 | `src/data/core/data_registry.py:298` | event | 未核（NV） |  |
| registry:40 | MOPS 財報 備援 | `src/data/core/data_registry.py:304` | quarterly | 未核（NV） |  |
| registry:41 | MOPS 月營收彙總 備援 | `src/data/core/data_registry.py:310` | monthly | 未核（NV） |  |
| registry:42 | Goodinfo 財報 備援 | `src/data/core/data_registry.py:316` | quarterly | 未核（NV） |  |
| registry:43 | M1B / M2 貨幣供給 | `src/data/core/data_registry.py:335` | monthly | 未核（NV） |  |
| registry:44 | 央行貨幣供給 API | `src/data/core/data_registry.py:341` | monthly | 未核（NV） |  |
| registry:45 | NDC 景氣燈號（FinMind 官方鏡像） | `src/data/core/data_registry.py:349` | monthly | 未核（NV） |  |
| registry:46 | NDC 景氣燈號（StockFeel） | `src/data/core/data_registry.py:355` | monthly | 未核（NV） |  |
| registry:47 | NDC 景氣燈號（官方 data.gov.tw 6099） | `src/data/core/data_registry.py:361` | monthly | 未核（NV） | #1518（f5df0fa8）後該登錄列就地換源名；行號為基準快照，現為 :362 |
| registry:48 | 財政部出口統計 | `src/data/core/data_registry.py:367` | monthly | 未核（NV） |  |
| registry:49 | MOF 出口 API | `src/data/core/data_registry.py:373` | monthly | 未核（NV） |  |
| registry:50 | FRED 台灣出口 備援 | `src/data/core/data_registry.py:378` | monthly | 未核（NV） |  |
| registry:51 | data.gov.tw 海關進出口 | `src/data/core/data_registry.py:384` | monthly | 未核（NV） |  |
| registry:52 | IMF M1B 備援 | `src/data/core/data_registry.py:390` | monthly | 未核（NV） |  |
| registry:53 | 政府開放資料 | `src/data/core/data_registry.py:396` | event | 未核（NV） |  |
| registry:54 | TW CPI 年增率 | `src/data/core/data_registry.py:406` | monthly | 未核（NV） |  |
| registry:55 | TW 失業率 | `src/data/core/data_registry.py:412` | monthly | 未核（NV） |  |
| registry:56 | CBC 重貼現率 | `src/data/core/data_registry.py:418` | monthly | 未核（NV） |  |
| registry:57 | USDTWD 匯率 | `src/data/core/data_registry.py:425` | daily | 未核（NV） |  |
| registry:58 | 中國 OECD 領先指標 | `src/data/core/data_registry.py:436` | monthly | 未核（NV） |  |
| registry:59 | 中國商業信心(PMI proxy) | `src/data/core/data_registry.py:443` | monthly | 未核（NV） |  |
| registry:60 | 中國 CPI 年增率 | `src/data/core/data_registry.py:450` | monthly | 未核（NV） |  |
| registry:61 | 中國 M2 廣義貨幣 | `src/data/core/data_registry.py:457` | monthly | 未核（NV） |  |
| registry:62 | USDCNY 匯率 | `src/data/core/data_registry.py:464` | daily | 未核（NV） |  |
| registry:63 | ETF K線 OHLCV | `src/data/core/data_registry.py:475` | daily | 未核（NV） | `identifier` 為彙總描述，非單一序列 |
| registry:64 | ETF 規模/Beta/費用率 | `src/data/core/data_registry.py:480` | daily | 未核（NV） |  |
| registry:65 | ETF NAV 淨值 | `src/data/core/data_registry.py:485` | daily | 未核（NV） |  |
| registry:66 | TWSE ETF API | `src/data/core/data_registry.py:491` | daily | 未核（NV） |  |
| registry:67 | Google News (中文) | `src/data/core/data_registry.py:502` | event | 未核（NV） |  |
| registry:68 | Google News (英文) | `src/data/core/data_registry.py:507` | event | 未核（NV） |  |
| registry:69 | CNBC 新聞 | `src/data/core/data_registry.py:517` | event | 未核（NV） |  |
| registry:70 | Yahoo Finance 新聞 | `src/data/core/data_registry.py:523` | event | 未核（NV） |  |
| registry:71 | HiStock 融資餘額 | `src/data/core/data_registry.py:533` | daily | 未核（NV） |  |
| registry:72 | Goodinfo 融資餘額 | `src/data/core/data_registry.py:538` | daily | 未核（NV） |  |
| registry:73 | TWSE rwd dayMargin | `src/data/core/data_registry.py:544` | daily | 未核（NV） |  |
| registry:74 | Wearn 早期資料 | `src/data/core/data_registry.py:549` | daily | 未核（NV） |  |
| registry:75 | Google Gemini | `src/data/core/data_registry.py:558` | event | 未核（NV） |  |
