# Backlog ＆ Decision Register

> 本檔只寫**未結義務與任務**（每項只有一個條目）與**已完成事項的驗收索引**；客戶裁示原文只在 `docs/DECISIONS.md`，現行接手點只在 `docs/HANDOFF.md`，仍有效的耐久知識只在 `docs/PROJECT_STATE.md`，規則本文只在 `PROJECT_RULES.md`。登記不構成動工授權（`PROJECT_RULES.md` 第 39 節）。狀態詞沿用 `PROJECT_RULES.md` 36.6：OPEN（未結）、HOLD（具名保留）、GATE（待客戶或 Gate 裁示）；`NV`＝無法驗證，不得當已完成。歷史過程在 Git 與 `docs/DECISIONS.md`。


## 0. 怎麼讀、怎麼改

### 0.3 更新規則

1. 完成時，該條改為「已完成事項驗收索引」一行（PR 號、merge sha、main CI run 或 DEC 號）；歷史過程不寫在本檔。
2. 新客戶裁示先登記於 `docs/DECISIONS.md`，再在受影響條目引用 DEC 號；本檔不另建 Decision Register。
3. `docs/HANDOFF.md` 只寫「見 `docs/BACKLOG.md` <ID>」，不在 HANDOFF 重複維護細項。
4. 新增條目須在來源欄寫規格／需求 ID（DEC-NNN、BACKLOG ID 或規格文件名），並註明 Producer／Consumer（可寫「無」）；對應 `.github/PULL_REQUEST_TEMPLATE.md`「需求 ID／核准／Gate／Impact」小節。
5. 不寫「共 N 處」「全部查過」這類會漂移的窮舉宣稱與計數；必要的量測值附量測日。
6. 新增條目須標 P0／P1／P2（定義與排程規則依 `PROJECT_RULES.md` 第 23 節 Scope Inflation Guard；P2 只能登記、不得自動插隊）；既有條目不回溯重標。

## 1. 資料真實性、來源權利與 PIT

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C17** | OPEN | mops_bulk_fetcher::_find_col 以子字串比對，「本期淨利（淨損）」先命中「繼續營業單位本期淨利」，NI 與 EPS 正負號相反 138 列／86 檔；修精確比對後須重抓季快照（排程）。owner：總管；出處 AUD-C4 語意組 A，1 組驗證。程式碼修正已合併 #1591（main 6e051fb2）；既有季快照仍為修前值，重抓＝具名 Gate AUD-C17-REFETCH（MOPS 權利 NV／DG-LIC，未裁前不觸發；#1199 c7568215860；owner AI2；恢復條件＝DG-LIC 對 MOPS 公開快照之處置裁示）；GPT 答 AUD-C17-REFETCH（#1199 c7553553115 各段，AI2 2026-12-10 轉）：Q1 維持 HOLD；Q2 只做合法離線契約與可得證據，不重試 403、不新授權；Q3 不重抓、不新增、不刪舊快照，不以 NI／EPS 異號本身當錯值，以已證受影響範圍為界提出最小隔離候選（G1 進行中，未交付）；GPT c7574516879 Q4：C0＋C3 候選同意——C3 僅在既有授權的不可逆凍結出口阻止經具名證據判定未核之候選、明記原因／恢復條件，不改歷史凍結、不以異號等同錯值、不改排名或整批拉黑；觸及凍結／規則保留 Gate 仍 HOLD；G1 出計畫。Q13（題目 #1199 c7572586166；GPT c7574799386 已答）：C3 唯一既有授權不可逆出口＝`.github/workflows/update_forward_test.yml`（每月 cron）→ `scripts/update_forward_test_freeze.py:main`（L0 具名清單＋純函式過濾接在 :101 之後、:106 之前，不改 workflow／cron／歷史 cohort）；GPT 答：(a) 接受候選凍結集合不足 top_n 時不遞補，須保序、揭露實際樣本數／排除原因，空集合不造空成功或偽造績效；(b) 不採 138 列／86 檔異號症狀集直接當隔離名單——只有原季別／資料版本及實際錯誤或未核口徑可追溯、且與該次候選選擇／凍結實際承重依賴相連者可列，39 檔依賴證據也不自動全放入，G1 逐項核範圍與解除條件，不以合法異號當錯；排序母體本身無法證明有效時，不能僅排除候選後宣稱其餘排名合格，本次凍結不可判、按原契約停該出口；(c) 私人 Sheet 手動入口同樣不得把未核證據作正式凍結，但不授權讀寫私人 Sheet、變更共用簽名或凍結 UI，先做離線純守衛與精確影響清查，依原私人／凍結 Gate 另審；(d) 先同意離線名單／純函式／負控候選，接入正式 cron 腳本會改公開不可逆產出，原正式排程／公開資料／金融／凍結具名 Gate 仍須核，不得以 Q4 候選或此答自行合併、觸發或部署；(e) 只自下個合格 cohort 生效，不回補舊 cohort、不用事後價格回填，保留原始證據、名單版本、凍結時間與候選身份。 啟用前置現況與缺口（G1 00:28Z 離線核證，基準 main 771b4513，AI2 轉錄；只記現況＋缺口，不改碼；2／3／5 之裁定已答：②＝Q34、③＝Q32、⑤＝Q33，方向見下，正式門檻與啟用仍屬本人 Gate）：①權利——參 BL-L3018、`DEC179-DPE3-TERMS-CONFIRM`、`DGLIC-PER-DATASET-MATRIX`；程式公開 log 僅原因碼＋計數（`scripts/update_forward_test_freeze.py:62,105`），旗標預設關（`:127`）；缺口＝MOPS 衍生事實對外權利裁示（本人 Gate）②滾季——`shared/c17_quarantine_manifest.json` 僅 4 列（1599@115Q2；1776／2401／8050@114Q2），候選外季別→ValueError（`:96-101`）、`:158-170` return 1（fail-closed 成立）；缺口＝滾季後每月 cron 必 exit 1 至人工更新，無滾季更新流程／責任人／告警（Q34 已答，見下）③他季排序——`_c17_candidates` 只帶本期＋去年同季（`:65-86`），排序單季化需同年前一季與去年同季前一季（`cross_quarter_trends.py:42-44、:110-114、:136-139`）；缺口＝前一季錯值不在 manifest 比對範圍，是否擴 manifest 已答（Q32，見下）④部分阻擋留證——manifest 僅 (stock_id, season)，逐列證據（原季別／資料版本／實錯口徑／承重依賴）只在 #1199 c7572586166／c7574799386、未入 repo；`c17_quarantine.py:30` 已註「僅已知可見子集」⑤cohort 下界——actual_n==0→exit 0＋warning 不凍結（`:172-176`），無 min_n／比例下界（Q33 已答方向：須最低可用性門檻，數值屬本人 Gate）。 Q32 forward_test 排序依賴表（P1 離線擾動實測，基準 main 771b4513；已同步 P1 整合版 c7610161822＋G1 非作者核證 c7610204411〔無 MUST，不複製正文〕：已證污染路徑只有 net_income→net_margin→pass_three_rise，R2／R3 整列污染屬保守上界、其餘欄位待 AUD-C17-REFETCH；NV：drop_duplicates 靠列序、依賴窗口隨 cron 漂移；缺口＝被排序讀入但不在 candidates 的 4 季，屬揭露層、POPULATION_CAVEAT 已含；候選、未改任何 repo／manifest／workflow／旗標）：規則——R1 存活池只讀 latest.json 的 current＝(roc_year,season) 與 prev＝同 season 前一年，current 缺該股→不在池、prev 缺→非存活；R2 eps_high 僅 current 季 YTD 累計 EPS（AUD-C4 不單季化）；R3 trend 讀全部可得季：gm／om／debt 斜率每個有值季皆為資料點（點數＜3→NaN），gm／om 單季值＝本季累計−同年前一季累計，故隔離 (s,q) 會連帶污染同年 (s,q+1)；revenue_yoy 錨點＝該股營收非 NaN 最大季序 A，依賴列＝{A,A−4}＋各自 season≥2 時的前一季；R4 pe_low 為當日 TWSE／TPEx 本益比、內含 EPS 季別口徑 NV；R5 shortage 為 FinMind 即時序列、不在 data_cache 快照、不受 manifest 覆蓋＝NV（掃描 survivors 前 `SHORTAGE_DEEP_SCAN_MAX`＝50 檔，`shortage_screen_thresholds.py:103`）；R6 rs_leader 價格報酬 σ、不讀季快照（survivors 前 `RS_SCAN_MAX`＝400 檔，`rs_screen_thresholds.py:26`）。manifest 四檔實測——1599@115Q2（＝current）：prescreen 全欄＋trend 皆受影響；1776／2401／8050@114Q2（＝prev）：prescreen 只經 pass_three_rise→survivor，trend 的 gm／om／debt 斜率、favorable、revenue_yoy（A−4 端）受影響並連帶污染 114Q3 單季值；其餘季列（114Q1／114Q3／114Q4／115Q1）非 manifest 但仍影響四檔 trend 斜率，revenue_yoy 只依賴 114Q1／114Q2／115Q1／115Q2；現行 `_c17_candidates` 只帶 {current,prev}＝{115Q2,114Q2}，manifest 四列恰在其內，換季後舊季不在集合→fail-closed，與「未證依賴＝不凍結」一致。排名語意揭露——(a) 百分位在 371 檔全存活池計、隔離發生在 head(top_n) 之後，被隔離股的（可能錯）值已參與他股百分位且隔離後不重算；k 檔被隔離最多使他股每因子分差 ≈k/N×100 點，N＝該因子母體：全存活池因子 N≈371（k=4→≈1.08 點）；shortage 因子母體上限 50（`SHORTAGE_DEEP_SCAN_MAX`），單因子 Δ≤4/50＝8.0 點（同母體）／4/46＝8.7 點（移出），5 因子綜合上界≈2.6 點（＝(4×1.09＋8.7)/5，再 round 1 位；因子缺值時分母變小、上界依「有值因子」重算，不可套 2.6；G1 01:43Z 核對、O1 01:44Z 推導一致；最壞情形＝同批 k 檔污染全部因子）；僅綜合分差≤上界之鄰近名次可能改名次，方向 NV；另有**成員效應**（不受百分位上界約束）：污染股佔前 50 名額→第 51 名缺 shortage 分／涵蓋門檻 drop；(b) 不遞補→凍結 n 可＜R（設定 top_n；見 Q33；現行 log 的 requested_n 實為 N0）；(c) shortage／rs 掃描對象（survivors 前 `SHORTAGE_DEEP_SCAN_MAX`＝50／`RS_SCAN_MAX`＝400 檔）依 eps 由大到小，受污染者佔名額會改變因子覆蓋（`_cov_bits` 已揭露覆蓋但不含此原因）；(d) 歷史 5 個 cohort（2026-07-22…11-02，各 20 檔）實測不含此四檔，無需改寫，但是否受其他未知污染股影響 NV（manifest 自述「僅已知可見子集」）。另（O1 01:44Z）：`_apply_bear_market_filter`（`fundamental_screener_service.py:566-571` 呼叫、`:574` 起定義）在 regime∈THROTTLE_VETO_REGIMES 時於 head 後過濾、不遞補→凍結 n＜R、分數不重算，且不在 RS 掃描範圍（survivors＞`RS_SCAN_MAX`＝400 之尾端）者在 bear／caution 下一律剔除——現池 371＜400 未觸發，屬隱性邊界；NV：regime 過濾之成員效應、FinMind 版本欄位（FETCHED／row fetched_at／source）逐欄；R4 PE 季別口徑；R5 FinMind 季序列是否受同類 C17 問題；季快照版本欄位只有 row fetched_at／source、無獨立版本號；rs／shortage 視窗天數。原規則「截取後隔離、不遞補、不改排序、歷史 cohort 不重寫」不變。 Q33 計數拆分（P1 讀碼，基準 main 771b4513；候選，數字門檻仍由 AI2／本人 Gate）：`_apply_bear_market_filter`——regime∈THROTTLE_VETO_REGIMES 且 rs_rows 非空時，_beat＝rs_rows 中「贏過大盤」代碼，df 僅留 _beat，在 head(top_n) 之後過濾、不遞補（_dropped 寫入 note）；regime 非防禦態不過濾，防禦態但無 RS 不過濾＋警語；regime 是否由 freeze 腳本傳入、實際值＝NV（待 O1／D1 確認呼叫鏈）。計數五段：R（設定 top_n）→n_h（composite＋drop_unscored 後 head(R)，濾網前；＜R 原因＝有分檔不足）→N0（濾網後；n_h−N0＝bear 剔除數）→N1（C17 隔離後；N0−N1＝C17 排除數）→N2（本次新增列；冪等重跑為 0）→N3＝n_valid（`reconcile_forward_test`，`forward_test.py:185-219`；enough_sample 依 n_valid≥`FORWARD_TEST_MIN_COHORT_PICKS`＝3）。S1 限定語：N1＝N2＋miss 僅在「該 cohort 首次凍結、代碼無重複」成立；同 cohort 重跑（先前 miss 補到價、或同日排名變動新碼追加）cohort 列數可＞R（凍結端無上限、無 min_n），故實際凍結 n 一律記 cohort 累計列數、N2 只記本次新增。比率：c_bear＝N0/n_h；c_c17＝N1/N0；c_tot＝N2/R（僅首次凍結成立；亦可 N1/R）；覆蓋率分母＝目標數 R（≥10 且 ≥75%）為本人包 c7603745451 C2 推薦，待本人 Gate；GPT 03:13Z 原意：不得以隔離前小母集令覆蓋率虛高，須同時檢查目標覆蓋與有效數 N3；c_c17（N1/N0）僅作逐段歸因診斷，不作覆蓋率判準；低於門檻者只作非正式診斷保存（原權利／保存 Gate 內），不進正式 cohort 績效與 3-3-3 等比較、不得冒成功；正式凍結與留證形式＝本人 Gate；集中／排除偏誤不以數量代證（GPT c7581270667 03:13Z）；歸因：R−n_h＝資料不足、n_h−N0＝市場狀態、N0−N1＝C17、N1−N2＝miss／既存。門檻判定對象須明訂分子分母：入庫／攝入側最小樣本對「最終入庫 N1（或 N2）」判（影響入庫完整性）；績效統計側（SE、n_eff）之 n＝有效檔數 N3（見下，非 R、非 N1）；「相對涵蓋率」之分子分母口徑依上列分母＝R 推薦（待本人 Gate）；c_c17 僅作 C17 段歸因診斷，且不得把 bear 濾網剔除（策略設計之正常篩選）與資料不足混入同一分母，否則 bear 期 cohort 會被誤判為資料污染而 skip；兩類排除原因分列揭露：①策略性排除（bear 濾網，非隨機、與「贏過大盤」相關，屬設計）②資料品質排除（C17）。統計影響：bear 濾網為非隨機選擇，偏差屬 pick 定義的一部分；偏差式 (k/n)(Ē_excl−X_kept) 只對 C17 的 k 套用；n 遞減使 SE/σ＝√{[1+(n−1)ρ̄]/n} 上升（ρ̄＝共同成對相關、假設同質、等權平均；n＝有效檔數＝N3，非 R、非 N1），bear 期 ρ̄ 是否較高（贏家同質）NV，不臆測。S2 相鄰 cohort 重疊：非單調——相鄰重疊檔數 16／20、13–15／20，08-02→09-02＝3／20（最低），不得讀成隨時間單調遞減，K_eff 僅反映平均重疊；K_eff＝K/[1＋(K−1)·ω·ρ̄_pair]，K＝cohort 數（5）、ρ̄_pair＝0.370（成對重疊比例均值）、ω＝重疊報酬相關權重；驗算：ω＝1→5/(1＋4×0.37)＝5/2.48≈2.016、ω＝0.5→5/(1＋4×0.185)＝5/1.74≈2.874（D1 重現一致）。 Q34 manifest 版本化（AI2 裁，一般工程；G1 規格草案；B1 實作中）：現況缺口——現行只檢「manifest 季超出候選季」、不檢「當期未被宣告涵蓋」（反向覆蓋不查），空 manifest＝no-op 放行，季滾動時 exit 1 僅為殘留舊列巧合；定案（G1 規格全文（G1 提案＋AI2 一般工程裁決補裁；B1 實作中，尚未定案），基準 771b4513，唯讀提案；#1686 已合 4bc2e52e；#1683 d83e54d5 未合；其後新 PR 向 AI2 請示）——現況：manifest 根鍵僅 _comment／version／entries，version 不驗且無 consumer，覆蓋檢查單向（manifest 季別∉候選季別集合→ValueError→main return 1）；①schema_version＝2，全必填、嚴格型別、未知鍵拒：schema_version int＝2；manifest_version `type is int`（bool 拒）且≥1 單調遞增（v1 的 version 視為 1 且 legacy）；effective_quarters list[str] `^\d{3}Q[1-4]$`，**恰一季＝當期**（不含 prev；多季／空→exit 1，既有 S1 守衛不改；季滾動＝人工整份換新）；generated_at UTC aware `YYYY-MM-DDTHH:MMZ`；basis＝`PR#NNNN` 或 7–40 hex；reviewed_by 角色代號非空；entries 5 鍵不變；載入期不變量：entries[].season∈{當期, 去年同季}，否則 ManifestError；②fail-closed：`_apply_c17_quarantine` 取得 _cands 後加 cur＝roc+Q+season，cur∉effective→raise ValueError（main 既有 except→return 1 接住，不改 main、無新通知／排程；`:96-101` 保留作縱深）；manifest_version＜floor→ManifestError，floor＝程式常數 `C17_MIN_MANIFEST_VERSION`（變更經 PR＋審查，不放 manifest 自證）；v1 檔無 effective→覆蓋必失敗 exit 1；entries＝[] 且 effective 含當期＝合法空宣告；不遞補、不自動產生或 bump；ok＝False 的 exit 0 路徑不變；generated_at 為 UTC（`utcoffset()==0`）且≤執行當下（AI2 補裁，撤回「早於首次凍結」，不改 schema、不設天數間距）；已審空名單＝合法 no-op；schema_version＝2 才收；reviewed_by 只存角色碼、公開 log 只通用碼；換季後首次凍結在人工更新前必 exit 1（刻意）；D1 實證現況缺口：version 完全不驗、空 manifest 放行、當期無宣告仍放行；effective_quarters 人工逐季宣告、不得程式導出、缺當期→raise；③季滾動前清單（人工，無排程）：取新季 meta 並確認 prev＝roc−1→逐檔列須隔離者（AUD-C17-REFETCH，舊列被修後值取代才移除，逐列對 release_condition）→更新 manifest（version＋1、effective 加新當期、generated_at、basis、reviewed_by）→同 PR bump floor→離線驗證（`tests/test_c17_quarantine.py`、`tests/test_update_forward_test_freeze*.py`；乾跑三情境：當期∈effective 過／∉ raise／version＜floor raise）→PR 評論只列 (stock_id, season) 差異→當季未審完則不補列不放寬、維持 exit 1，由 AI2 回報 owner；④測試 12＋3 突變＋回歸：A 覆蓋（命中被擋保序／空 entries 全過／多季 effective→exit 1）、B 缺季（當期∉effective 空 entries→raise 且 return 1／∉effective 且含舊列→raise／entries.season 越界→ManifestError）、C 版本（＜floor／v1 檔→exit 1／manifest_version 非 int、bool、float、負、0）、D 畸形（effective 空、重複、格式錯、非 list／generated_at 缺、錯、晚於執行當下、非 UTC、basis／reviewed_by 缺／未知鍵、schema≠2）、E 突變（拿掉 cur∈effective→B 兩案紅、拿掉 floor→C 一案紅、放寬不變量→B 越界案紅）、F 旗標預設關→freeze 輸出與 main 位元相同、公開 log 仍只含通用原因碼＋筆數；不涉資料權利、不解任何 HOLD。 C17 啟用前置狀態表（G1 03:09Z，唯讀；基準 main cb15ae4b；C17 三檔 `shared/c17_quarantine.py`／manifest／`scripts/update_forward_test_freeze.py` 自 771b4513 無變動；`.github` 無任何 workflow 傳 `--c17-quarantine`＝旗標預設關、未啟用）：①權利（修後值重取與資料來源可用）＝**未滿足（HOLD）**：隔離名單 4 列 release_condition＝AUD-C17-REFETCH 完成並以修後值取代，MOPS `_find_col` 修補 #1591（main 6e051fb2），DEC-183 FinMind／Yahoo＝P，DG-LIC／BL-L3018 HOLD；剩餘依賴＝本人裁 AUD-C17-REFETCH 與權利 HOLD、FinMind 條款 NV（Disclaimer 有載授權範圍、使用條款本身未讀、官方頁受平台代理限制不再試）②滾季＝**部分**：單向 fail-closed（`update_forward_test_freeze.py:65-86`／`:88-101`／`:158-170`），反向不查、空 manifest＝no-op，碰巧擋舊列非「新季未審」；剩餘依賴＝B1 Q34 PR（尚未開）③排序範圍＝**部分（已揭露、未消除；母體無法離線證明）**：manifest 鍵僅 (stock_id, season)，POPULATION_CAVEAT「排序母體有效性無法證明」每次 log 輸出；剩餘依賴＝本人／GPT 對「揭露即足夠 vs 須重算」之裁示，R4／R5 NV④部分阻擋留證＝**部分**：公開 log 只輸出「股號@季別：C17_UNVERIFIED_SNAPSHOT」＋requested_n／actual_n／excluded 計數（#1679 G1 核過），`QuarantineResult.excluded`＝(stock_id, season, reason)；無逐列證據檔、無不可改寫稽核留存；是否須落地逐列證據（路徑、保存期、格式）＝本人／AI2 裁，不得貼取數內部細節入公開 log⑤生效下界＝**未滿足**：`QuarantineResult.ok`＝actual_n＞0 才成功；actual_n＝0→exit 0＋`::warning::`（刻意不凍結），無最小 N 下限（actual_n＝1 仍凍結）；門檻候選（n≥10 且隔離後／原定目標≥75% 雙候選）驗證已由本人 2026-12-11 具名核准（S02，DEC-252；範圍＝P1／B1 只驗兩候選、各階段實際數、產業集中、缺價／代表性限制；未達標僅離線診斷，不凍結正式資料、不改 C17 旗標或正式績效）；正式門檻選定與啟用仍屬本人 Gate（未核前 C17 旗標維持 off），不由 G1／B1 自訂。Q34 manifest 操作說明（依 #1693 head 1040b105，未合，以合併後碼為準；G1 c7618780349、O1 c7618785154）：快照目錄新增季別時，須先更新 manifest `covered_quarters`，再開 `--c17-quarantine`，否則 fail-closed 不凍結；`covered_quarters`／`effective_quarters`／`basis`／`reviewed_by` 屬人工宣告（`reviewed_by` 為角色碼，非身分驗證），程式只驗形狀與覆蓋，另有 `generated_at` 不早於宣告當期季初（UTC）檢查（1040b105 新增；C1 已對該 head 讀碼核 `shared/c17_quarantine.py` 的 covered／effective／reviewed_by 驗證與 `scripts/update_forward_test_freeze.py` 的反向覆蓋檢查）；版本欄為 (source, updated_at)、非真 vintage（AI2 裁，池 11:37Z；P1 c7619010224 核）。總結：五前置無一「已滿足」；#2 有工單（Q34）、#1／#5 屬本人 Gate、#3／#4 揭露已有而是否足夠待裁；啟用旗標前不得宣稱 C17 已隔離完成，現況產出不變（flag off）。 |
| **AUD-C13** | OPEN | 帳本後續小項：09-23 疑似過期重複列、平日國定假日異常 K 棒只擋週末、max_score 全 null、twii_ohlcv.parquet 缺 09-22 且史含 09-20 週日假 K；動凍結檔須客戶裁示（不可逆）。owner：總管（非凍結）／客戶（凍結檔）。 |
| **AUD-L4** | OPEN | 排除（DEC-019，僅舊 UI 使用；A1 判定）：PE 河流圖 Q4「季末 +60 天」約前視 30 天（僅圖，PIT）；呼叫鏈 app.py:956 → tab_stock.py:953 → section_357_valuation._render_pe_river（L304–345）。恢復條件＝UI2 要用時，改直接取 `shared/staleness.py` 的法定期限 SSOT。owner：總管。 |
| **AUD-L6** | OPEN | HEALTH_WEIGHT 0.6／0.4 證據基礎過期（壞資料＋look-ahead＋腿停用）；改權重屬模型變更須客戶裁示。owner：客戶。 |
| **AUD-L10** | OPEN | news 來源（T4）無可信度分級（待判，僅登記）。owner：總管。 |
| **AUD-L11** | OPEN | MOPS 重大訊息未抓取（新資料源，須客戶核准並過資料權利）。owner：客戶。 |
| **CV1-DR-08** | OPEN | 客戶2026-10-10 資料源接入規則允許同口徑免費新來源直接最小整合，與客戶2026-10-15 §25「新／替換資料來源一律停下裁示」寬嚴不同；暫行取嚴（PROJECT_RULES 第4節），研究／PoC 不受影響。owner：客戶；出處 DEC-008／DEC-009。 |
| **CV1-DR-09** | OPEN | 2026-10-02「資料層修錯授權限三類（失敗不快取／缺值不填0／擋非有限值）」與2026-10-10「Level 1 程式沒取到＝bug 可修」範圍關係未明示；擇時送題。owner：客戶；出處 DEC-038／DEC-008。 |
| **VN-01** | OPEN | Google OAuth 連接並建立／選擇 Google Sheet 的新使用者 onboarding；Gate G5/G6 依實作；須線框與資料權利核可；R7 V1.0 優先沿用既有 Sheets。owner：客戶。 |
| **SEC-1-FU** | OPEN | SEC-1 已知限制：撤銷 Google 授權後同一使用者自身讀取快取最多 TTL 15 分鐘內仍命中；clear_read_cache 一次清全體使用者快取；登出／撤銷時清該使用者快取屬行為變更，有指派或 bug 觸發才動。owner：總管。 |
| **UIA-FU-3** | OPEN | 取數監控殘留：_job_margin 吞例外、fetch_margin_balance pkl 快取命中記 ok、_MONITOR_REGISTRY 程序全域跨 session 共用；「哪些來源回空＝失敗」屬資料語意須客戶裁示（DEC-009），其餘為 bug，須客戶指派批次。owner：總管→客戶。 |
| **VN1-PG-FIRST** | GATE | 首次人工 production-write 因同日 dry-run 判 Fail-Stop（2026-10-22）從未執行，旗標 PRODUCTION_WRITE_APPROVED 已改回 False，System Risk Cap Sheet 無首筆正式紀錄；重開須先完成 VN1-PG-VIX-ASOF／VETO-TRACE／PIT-CONSISTENCY 並過客戶 Gate，不得自行翻旗標。owner：客戶；出處 DEC-066／DEC-070。；【併入自 VN1-STORE-PROD（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 VN1-PG-FIRST（GATE）：DEC-066 D／E 不變式——單一 writer＋concurrency，出現第二 writer 或 distributed lock 須重開 Gate；失敗＝FAIL-STOP，禁自動刪列／rollback／覆寫／盲目 retry／改歷史，刪列僅客戶人工並先存證；Reader UI 歷史畫面須先過線框；Node20 pin bump、allowedAudiences 為 LATER 候選不阻擋。 |
| **VN1-PG-L-STALE-COMMENTS** | OPEN | workflow／scripts／tests 內「四條 condition」「WIF 尚未改」「R5 隔離變因」等過期註解待與 WIF hardening 後現況同步（零行為變更註解批）；須客戶指派。owner：總管。 |
| **VN1-PG-VIX-ASOF** | GATE | VIX 未收盤／盤中暫定日線的正式 freshness／as-of 規則（Fail-Stop 原因1；語意已裁示 DEC-070，研究完成，未實作）；與 VN1-PG-L-TWII-DROPNA-LOG 互鎖，須與 PIT-CONSISTENCY 一起實作；重開旗標 Gate 前 MUST。owner：客戶指派實作。VIX 多路徑對 ±inf 之呈現分歧見 NUI2-VIX-TWO-PATHS（收斂歸 Q6 Phase 1）。 |
| **VN1-PG-PIT-CONSISTENCY** | GATE | 跨日資料一致性正式規則（PIT；MA5@10-20 配期貨@10-21 客戶不接受）；不得以「所有輸入日期必須相同」簡化；語意已裁示 DEC-070，未實作；重開旗標 Gate 前 MUST。owner：客戶指派實作。 |
| **VN1-PG-CUTOFF-VERIFY** | OPEN | 以官方來源驗證盤後資料可得時刻（期交所三大法人期貨未平倉、FinMind 入庫、證交所收盤定案），再決定是否固化台北 16:00；目前只二手證據；未經客戶裁示不得把16:00寫成正式規則。owner：總管→客戶（DEC-070）。 |
| **VN1-PG-TWII-MISS-FREQ** | OPEN | 累積 Yahoo ^TWII 缺棒頻率與證據（DEC-070 Q2）；#913 已有 dropna 筆數 log 但無持久累積；達證據後送客戶決定是否研究證交所官方加權指數來源（新來源＝Decision Gate）。owner：總管→客戶。 |
| **VN1-PG-YAHOO-PROBE** | OPEN | Yahoo 行為未驗證（日線是否含 Cboe 盤前報價、前日 Close 是否等官方收盤、是否事後改值、history_metadata 可用性、^TWII 盤中是否含暫定 bar）；需能連 Yahoo 環境以 Actions log-only 探針驗證，未經指派不新增 workflow。owner：客戶觸發。 |
| **VN1-PG-L-PIT-GAPS** | OPEN | PIT 技術缺口：(a)^TWII 同次 refresh 三條抓取路徑最後一根可能不同 (b)先行指標抽取器往回找第一有效值致錯日 (c)已結案（P1）：落在窗內的 cron 有 3 個——export_db 已由 #1596 修、push_holdings 已由 #1594 修、weekly_report 本來就用台北時區；update_macro_history 與 sector_flow 僅於手動 dispatch 落入窗內才有問題，屬假設，依 §39 排除 (d)（B1）常數 US_SESSION_CLOSE_UTC_HOUR 沒有用在 VIX；VIX 路徑（risk_radar.py:116-124、macro_snapshot.fetch_vix_block、dividend_station_service:549）沒有判斷「進行中的 K 棒」，併入 VN1-PG-VIX-ASOF Gate；新 UI2 沒有 VIX consumer（real_canonical.py:623 not_provided） (e)文件 Yahoo EOD 時點只在夏令成立（見 PROJECT_RULES 修正批）；(a)(b) 併 PIT-CONSISTENCY 實作批。owner：總管。 |
| **VN1-PG-L-E-OLDUI-EDU** | OPEN | `src/ui/tabs/tab_edu.py:367`「Yahoo 1hr / EOD 翌日 04:00 TW」只在夏令成立（VN1-PG-L-PIT-GAPS (e) 同類殘留）；`src/ui/tabs/tab_edu.py` 屬 Old UI，凍結（DEC-019），只登記不改。owner AI2；恢復條件＝UI2 出現同類教學文案時，沿用 PROJECT_RULES 4.5 節 Yahoo EOD 時點寫法（美東 16:00／VIX 16:15 換算，夏令≈翌日 04:00 TW、冬令≈05:00 TW，以美東時區換算；依賴 #1605 合併，合併前該寫法尚未在 main）。 |
| **OLDUI-EDU-B-THRESHOLD-WORDING** | OPEN | 已知不一致（工作池 16:41Z）：舊 UI `src/ui/tabs/tab_edu.py:748` 現金流量允當比率以常數 FH_CASHFLOW_ADEQUACY_MIN_PCT 渲染「≥」，#1671 已合 14d2633c（c7594522949），引擎嚴格 >100 並用未捨入 ratio_raw（`financial_health_engine.py:624／648`，依本人裁示 c7588905546）；舊 UI tab_edu.py:748 以常數仍渲染「≥」＝僅文案不一致（凍結，PROJECT_RULES 第 13 節 D2／39.4），不改；UI2 出現同類教學文案時以嚴格 > 為準。owner AI2。 |
| **HEALTH-FULLY-EVALUATED-DISCLOSURE** | OPEN | 追蹤項（G1 SHOULD，#1671）：健檢碼未揭露 fully_evaluated=False，且 n_evaluated 計的是「已評估」數；屬文案揭露缺口，須過 Copy Gate（一般揭露文案由 GPT 核，依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；本列僅記錄，不改程式。錨點：`src/compute/notify/watchlist_triggers.py:148`（`fully_evaluated`）、`:328`（`n_evaluated` 以 `evaluated` 計）、`src/compute/notify/watchlist_message.py:93／:130`（「監控 N 檔」文案）；出處＝#1671 G1 SHOULD。owner A1／G1。 |
| **FH-B5Y-FETCHER-MISSING-AS-ZERO** | OPEN | 5 年現金流 fetcher 把「別名完全無列」與「有列加總為 0」混為 0.0：`src/data/stock/tw_stock_data_fetcher.py` `_fetch_5_years_cash_flow_body` 內 `_sum(aliases)`（:683-690，空集回 0.0 於 :690）；capex／inv_inc／div 以 0.0 進分母 `denom_5y`（:727），部分缺時無守衛→比率偏高可能偽 Pass；`ocf_5y == 0`（:699 fuzzy 前、:730 判 insufficient_data）→insufficient_data 亦混真 0 與缺。AI2 裁（對齊 1Q 既有語意）：OCF absent→insufficient_data（label 分缺失／為 0）；CapEx absent→不可判定；存貨前期 absent 且當期有值→不可判定、兩期皆 absent→0；現金股利 absent→維持查無＝0（引擎既有保留項，不改判）。SPEC「真 0≠查無」目前僅 1Q 路徑成立，5 年 fetcher 待本項。owner B1，排 A-6 後。出處＝工作池【18:40Z #1677 QA 收件／返工】與【18:41Z #1677 翻旗標前置 MUST／FH-B5Y 裁】；D1 #1677 QA c7596469190 SHOULD④。 |
| **FH-B-UNKNOWN-FLAG-FLIP-PRECONDITIONS** | GATE | 旗標 `FH_B_UNKNOWN_NOT_EVALUATED`（`financial_health_engine.py:479`，預設 False）翻 True 前置（未全滿足不得翻；出處＝#1677 收尾 c7600096201；基準 main 06cf7cbe；相關引擎／fetcher／UI 檔與 70a36a92 無差異、行號同）：(1) 舊 UI 吞例外 MUST-1——`section_financial_health.py:82-85`、`tab_stock.py:1046-1050`（DEC-019 凍結，`except Exception: pass` 使 `b_item_5y` 嘗試後 key 缺→落 1Q）；(2) consumer 清冊（P1／C1 讀碼 FACT；`b_item_5y` 全 repo 僅 `tab_stock.py:1048`、`section_financial_health.py:83` 兩處寫入，皆舊 UI；`data_registry_scanner.py:368`、`health_inspector.py:993` 僅讀）：①`tab_stock.py:1188-1204` 紅框（併第 3 項）②`tab_stock.py:1192`／`section_financial_health.py:369` `parse_cash_flow_ratio` 含 "N/A"→None→⚪ ③`section_financial_health.py:339-385` N/A→TRAFFIC_NEUTRAL 灰 ④`tab_stock.py:1470-1512` 總評 cap＝min(開,關)，不升級 ⑤`section_financial_health.py:91-94,:163` 同封頂 grade→`fundamental_grade` ⑥`unified_verdict.py:66-81` None／未知 grade→None，不升級 ⑦`dividend_station_service.py:741-770`＋`src/compute/etf/dividend_station.py`（見 2a）⑧`fin_health_diff.py:34-78` `_score("N/A")`→None＝跳過比較（N/A 與舊 Fail 快照不可比，已知；`FH-DIFF-MODULE-KEYCASE` 不動）⑨`fin_trend_score.py:291/304`、`fin_snapshot_io.py:65-125` 加法鍵 `B_Status`／`B_Unknown_Cause`，讀寫無嚴格 schema，相容 ⑩`page_inspect.py:1309-1335` 只讀 `profitability_module`，不受影響 ⑪`tab_stock_picker.py:704-715` 只讀 `Debt_Ratio`；`tab_stock_grp.py:361-372`、`section_strategy_conclusion.py:223-234` 僅傳 callback，不受影響 ⑫UI2（`app_ui2.py`／`src/ui2`／`src/services/ui2`）對引擎 0 引用；(2a) `dividend_station`：`_fetch_stock_metrics`（`dividend_station_service.py` def :672；:751-754 在其內）僅取 grade／score_pct／headline／fail_items，未帶出 `unevaluated_items`／`b_unknown_cap`；旗標開後「🔴 建議換出」（`dividend_station.py:898/:906`，C／F）可在 `fail_items` 為空時出現＝無因換出——翻旗標前須帶出並顯示未評估原因（Q30(i)「分列原因」），不得出無因換出（幅度 NV；`dividend_station` 因 `b_item_5y` 恆空，僅單季鏈三碼〔basis_unproven／required_field_missing／invalid_denominator〕＋cap 可達）；是否止於 🟡 屬推薦語意變更，現不裁，旗標 Gate 準備時再上拋；(3) `tab_stock.py:1189`（`_r1102.get('Status','Fail')` 預設紅，B 為 N/A 時 100-100-10 方框塗紅）處置二選一，留旗標 Gate 裁：(a) 舊 UI 於生產不可達則接受（DEC-246；FACT 前提＝待 owner 確認部署入口：`app.py:957-964` 仍掛載、`app_ui2.py:22` 不得引 Legacy、`PROJECT_RULES.md:1982` 股票 Cloud 入口＝`app_ui2.py`）／(b) D2 例外修；(4) `FH-B5Y-FETCHER-MISSING-AS-ZERO`；(5) 候選字樣（`B_UNKNOWN_HEADLINE`／`B_UNKNOWN_INSIGHT`／cap 揭露，見 SPEC §13.2）本人 Copy Gate；(6) 本人翻旗標 Gate。owner AI2；正式評級／文案／推播切換屬本人 Gate。 |
| **UI2-NARROW320-NAV-MARGIN** | GATE | A1 #1613 證據（git_sha 9f58bafc）：320px 窄寬導覽餘裕低於 160px——stale 134.4、unavailable 96.0；原因＝窄寬折行（A1 DOM 量測，未獨立複驗）；R7 §2 明列 320 無橫捲（已 PASS）；D1 核證原件（唯讀；AI2 採用）：DEC-133（`docs/DECISIONS.md` 客戶原文 fence L7570–7573）門檻句「導覽餘裕維持既有 ≥160px 的驗收門檻；未達就停止，不擅自更改設計」只寫「手機」，明文無寬度例外；唯一寬度字樣 390／1440 為驗收截圖尺寸。依 GPT c7574516879 Q8 不得自行豁免：320 屬局部 Copy／版面 Gate 缺口（320 量測 stale 134.4、unavailable 96.0；390 起既有 160 不動；320 無橫捲已 PASS）；320 是否屬「手機」量測點無明文＝NV，恢復條件＝客戶原訊息或 GPT 裁示。不修不豁免。owner A1。GPT Q8 已裁：無寬度例外→局部 Copy／版面 Gate；A1 草稿（分支 draft/ui2-narrow320-nav-margin @6e5baa04，僅 `docs/vnext/newui2_narrow320_draft/`，不開 PR、未動 src／tests／門檻）：候選 A（純 CSS，僅 <360px；320 stale 134.4→193.4、unavailable 96.0→174.2；390 五頁截圖逐位相同；AI2 推薦）／候選 B（A＋結論行高 1.45→1.3＋chip 上緣 2px；改讀感）；c7572586166 Q23：GPT 已選 A（c7582809812），本人核 A 前不合併；採用後須重量 DEC-137 4 份＋opt-in 2 份＋narrow320 2 份並經非作者 QA。`tests/ui2_viewport/measure_viewport.py:150` 規則文字寫「FAKE 與 Real」與 MARKET_CHIPS mapping（160 不含 Real，Real 走 `p2_real_nav_margin_109`）不一致：文件側已對齊；程式字串（動它會連動 opt-in 工具 sha）併入下一個合法 src/ui2／量測 PR（最可能 Q23），不另派。#1662（Draft，A1，head 38db998e）：僅 <360px CSS +10 行；320 導覽餘裕 193.4／174.2／240.5 ≥160；DEC-137×4＋opt-in×2＋narrow320×2 已重量；D1 全 PR QA 中（含對比守衛未被縮排繞過之負控）；本人核 A 前不合併（出處＝工作池 c7568940926） |
| **UI2-CONTRAST-GUARD-MEDIA-BLIND** | OPEN | 潛在、非現行（§39 記池，待實際違規才動）：UI2 對比守衛僅讀行首規則，`@media` 內縮排規則不可見（D1 #1662 QA c7587018113 N-1 實驗：縮排違規置於 `@media` 內，守衛仍綠）；現況未知有違規。owner A1、QA D1；恢復條件＝發現 `@media` 內實際對比違規，或下一次改動該守衛時同 PR 擴為 CSS 解析。N-2（非 DEC-137 必要集之舊證據 JSON hash 不符）＝歷史證據，不登記。 |
| **OLDUI-PORTFOLIO-GATES-MISSING0** | OPEN | `src/compute/etf/portfolio_gates.py:331` None→0 造成假偏離；`src/compute/etf/portfolio_coherence.py:45/92` 缺市值排除仍當完整。唯一 import／呼叫＝Old UI `src/ui/etf/etf_tab_portfolio.py:428`（portfolio_gates import）／`:434`（evaluate_rebalance_gate 呼叫）／`:457`（portfolio_coherence import）／`:460`（assess_stock_bond 呼叫）（DEC-019 凍結，只登記不改）；`src/ui/views/page_hold.py:178／3213–3214` 僅註解與字串提及、非呼叫；UI2 不 import；恢復條件＝UI2 重用這兩支時先修。owner AI2。 |
| **GEMINI-KEY-LEAST-PRIVILEGE** | OPEN | 別名 WF-GEMINI-SECRET-SURFACE（AI2 08:56Z 派工同義，單調加嚴候選，不另立列）；腳本側移除 `GEMINI_API_KEY` 讀取可於日後碰該檔時順做，workflow 變更屬本人／GPT 權責。出處：G1 #1630 QA 殘餘 4(a)；P2；屬 workflow／排程 Gate，不施工。#1630 後 `.github/workflows/push_holdings_daily.yml:68`、`push_weekly_report.yml:54` 仍注入 `secrets.GEMINI_API_KEY`，程式已不使用（`scripts/push_weekly_report.py:172` 讀 env 傳 api_key 無作用）；最小權限應移除 env 注入。Producer／Consumer：無（workflow 設定）。owner：本人（workflow Gate）；恢復條件＝本人核准改 workflow。#1630 合併後補 sha。 |
| **OHLCV-BADVAL-PANDAS-CLASSIFY** | OPEN | 出處：P1 #1628 本文（NV，本批未複驗）；P2。`finmind_client` 建 DataFrame 時 pandas ≤3.0.x 對超大整數 OverflowError，壞值歸 fetch_failed（3.1.2 歸 invalid_data）；non-strict 路徑對確定壞值重試 retries 次各 sleep(1)。金融正確性不受影響（無 0、無假值）；改 L1 共用 client 行為屬另評。Producer／Consumer：L1 finmind_client／其下游 OHLCV 讀者。owner AI2；恢復條件＝有任務動 finmind_client 或觀察到實際重試成本。#1628 已合併（main 92de7082）。 |
| **PRIV-ACTIONS-LOG** | OPEN | 出處：c7572586166 Q22（G1 日誌稽核，AI2 親核）；①級隱私。公開 repo 之 push_holdings_daily run 48247936194（12-09）日誌含逐檔代碼／名稱標籤與「持股 N 檔、觀察 N 檔」，未見金額／股數／成本；push_weekly_report.py 日誌亦印觀察清單代號。修補＝#1650 已合併（main fc13d012；A1，入口層遮罩 stdout／stderr，不改 workflow／secrets；A-6）；live 生效＝LIVE-VERIFY-1630-1650。既有歷史 run 日誌是否刪除屬本人／平台權責（AI2 無權、平台拒 DELETE）：AI2 推薦遮罩 PR 合併後由本人於 GitHub 介面刪該二 workflow 歷史 run，或明示接受現狀；待本人。owner A1→G1。Producer：push 腳本 stdout；Consumer：公開 Actions 日誌讀者。；歷史日誌處置前，不得稱公開 Actions 日誌無私值（GPT c7581270667 §5） |
| **DH-SITCA-READHTML** | OPEN | 原稱 PR-A（B1→D1）：read_html 改 StringIO×4＋AST 守衛、yuanta 斷路器、後綴完全比對。關聯 RIGHTS-PUSH-SITCA／RIGHTS-PUSH-YUANTAETFS／DH-PUSH-HOLDINGS-DEGRADED；不解除權利 Gate。#1653 已合併（main ebec186f；斷路器置 `shared/endpoint_breaker.py` 供 MACRO 共用；費用率修復致 etf_quality 星等變動已揭露；D1 PASS c7581826666）；live 命中＝NV，待下個 cron 日誌（出處＝工作池 c7568940926） |
| **DH-MACRO-FETCH-BREAKER** | OPEN | 原稱 PR-B（B1→O1）：data.gov.tw 404／FinMind 400 斷路器（FRED 無 key 略過已撤出本 PR，改由 LIVE-RF-DEFAULT-UNDISCLOSED 追蹤）。關聯 DH-PUSH-HOLDINGS-DEGRADED（FRED api_key 未設 400）；不放行任何真取數 HOLD。#1654（Draft，head d74d0d48；斷路器單一實作）：#1653 已合併（ebec186f），B1 merge main 解 3 檔衝突；O1 淨差額 PASS（c7587207375，驗於 c4b7c20f；13 檔與原 PASS 逐檔 md5 同、2 還原鏈測試為衝突解且負控紅；501 passed），原 O1 差額 PASS @ef91e3f9（c7582490978）＋AI2 自核（c7582510566）；O1 merge-delta 驗 head d74d0d48（c7588436378，AI2 轉錄）；測試檔頭 docstring NIT 已收口；CI 5/5 即合（出處＝工作池 c7568940926） |
| **EXPORT-TECH-NAN0** | OPEN | 出處：c7572586166 Q21 補證（G1／P1）：`stock_technical` 發布前 volume／法人欄 NaN→0 補值（Missing≠0 風險）；修法方向＝寫 None（不補 0）。恢復條件＝Q21 本人裁示後（export_db 暫停或縮表則無輸出面；併 Q21 (a′) 逐表評估，見 Q21-EXPORT-RIGHTS-STOP）；非權利題。owner B1。 |
| **FIN-UNIT-OCF** | HOLD | 失去必要性（DEC-246／c7579959506；正式取代，非施工完成）；恢復條件＝live 輸出面（mcp／LINE／ui2／services）新增 `ocf_value` 顯示、或舊 UI 重啟：`ocf_yi` 營運現金流單位顯示錯值之 consumer 僅已停用舊 UI（mcp／LINE 不輸出 `ocf_value`；AI2 live 核），僅撤銷 `ocf_value` 顯示面義務；舊 UI 同族單位標籤（tab_stock_picker／health_inspector／tab_stock）一併不再施工。FIN-HEALTH 單位口徑義務不外溢，仍依 DH-FIN-HEALTH-CF。 |
| **ETF-AUM-CCY** | OPEN | 潛在、非現行（§39 記池，待實際錯值才動）：`dividend_station`→`score_aum` 對外幣計價 ETF 規模錯判，但目前無 live 輸出面。owner B1（暫定）；觸發條件＝UI2／推播讀 `_detail["ETF品質"]`，或 AUM 評分入快照時，先以 `is_confirmed_twd_ticker` 閘；錨點 `dividend_station_service:910-911／480-497`、`etf_tab_dividend_station:432`（依 AI2／O1 轉記，我未重核）。 |
| **DATE-HOST-TODAY** | OPEN | 潛在、非現行（§39 記池，待實際錯值才動）：staleness 預設用 host 日期而非台北日期（`app.py:1422`、`macro_snapshot:324／366`、`ai_qa_service:709`、`update_fundamentals_snapshot:163` 繞過 Taipei date）；MCP 側 #1649（Draft）M2 採台北日期。owner B1（暫定）；觸發條件＝live 面（cron／LINE／MCP／ui2／services）之 stale／fresh 判定因 host 日期與台北日期不同日而輸出實際錯誤值；錨點行號 NV（取自交接記錄，未重核）。 |
| **QUARTER-SSOT-DUAL** | OPEN | 潛在、非現行（§39 記池，待實際錯值才動）：`latest_published_quarter` 與 `current_finmind_yyyymm` 每年有約 53 天不一致（P1／B1 稽核）；目前無錯值。owner B1（暫定）；觸發條件＝live 面同時消費兩者，於不一致窗口輸出不同季別之實際錯值；錨點 NV（未核）。 |
| **AI-QA-ETF-AUM** | HOLD | 失去必要性（DEC-246；非 DONE）：`ai_qa_service`→`etf_quality` AUM 已證不可達（D1 唯讀查證、AI2 採納）——`update_fundamentals_snapshot.py` import 閉包不含 `ai_qa`／`etf_quality`；`ai_qa_service` 唯一入口 `src/ui/tabs/tab_ai_chat.py`＝舊 UI；`app_ui2`／`mcp_server`／`scripts` 皆不可達；不寫 `data_cache`／`stock.db`／`data` 分支。恢復條件＝live（cron／LINE／MCP／ui2／services）新增對 `ai_qa_service` 或 `etf_quality` AUM 之消費，或舊 UI 重啟。關聯 ETF-AUM-CCY（維持潛在列）。 |
| **Q18-EGRESS-ENTRIES-OLDUI** | HOLD | 失去必要性（DEC-246；非 DONE；G1 判定＝甲，c7568940926）：Q18 自列未封外送點（`financial_health_engine:280`、`fin_trend_score:291`、`macro_state_locker`、`page_hold` ⑦／`build_ai_summary`；另 `ai_qa` run_agent、`sidebar_health`、`api_diagnostic`）——UI2 對 LLM 引用 0、live caller 皆 `api_key=""`、`page_hold` live 路徑僅 `app.py` 引入；另 `tools/visual_fidelity/harness_app.py` 為測試工具。`fin_trend_score:291` FinMind token 誤作 Gemini key＝潛在（§39，不派）。適用條件：僅對已核 UI2 靜態 caller 範圍判斷（c7580080171）；實際 Cloud 部署 NV，未證只跑 app_ui2；若另跑 app.py 或 live 新增 consumer 即恢復核證、全數重評；不解除原隱私義務，不擴張實際部署授權或刪除；「page_hold live 路徑僅 app.py 引入」為已核靜態 caller 事實，與「實際部署未證只跑 app_ui2」範圍不同，並存不互引。owner G1。 |
| **ETF-CALC-MISSING0-M1-M2** | HOLD | 失去必要性（DEC-246；非 DONE；G1 判定＝甲，工作池「具名不派」）：`etf_calc` M-1／M-2 缺值→0 之 consumer 僅已停用舊 UI；恢復＝Cloud 另跑 app.py 或 live 新增 consumer。owner B1（暫定）。 |
| **ETF-YIELD-CALIBRE-SSOT** | GATE | ETF／殖利率口徑 SSOT（UI2 接線前須 GPT 定；出處＝A1／B1 稽核，經 AI2 轉記，我未重核程式）：ETF 溢價警示門檻未 SSOT（LINE 1.5% vs `etf_calc` 1.0%）；ETF 一年報酬起算錨點兩種口徑；「殖利率／配息率」同一概念名稱不一、三種口徑。未定前不接 UI2；不新增公式。owner B1→GPT。 |
| **ETF-T12-PREMIUM-FETCH-FOLLOWUPS** | OPEN | ETF 折溢價官方腿待辦（O1 01:47Z 唯讀、D1 核中；行號基準 main 771b4513，C1 已核錨）：T12-f `fetch_etf_official_premium`（`src/data/etf/etf_fetch.py:974-975`，`@st.cache_data(ttl=TTL_15MIN)`）失敗回 None 亦被快取 15 分，與 `fetch_etf_nav_history` 的 XV-M3-S4g 冷卻設計（`:1102` 起）不一致（可用性問題，非造假）；修時須區分「連線失敗」與「確定性無值（無代號／非交易時段）」——二者現同回 None，暫時失敗應拋 `_CachedFailure` 不入快取；#1690（T12-f，Draft 待合後生效）確定性無值範圍限：非台股代號／未設代理／台北週末且有該代號列、欄位結構完整而值空；其餘暫時性不快取（一般 180s、找不到代號 900s 冷卻）；恢復條件：來源提供回應總數／版本／明示無資料標記，或接上交易日曆（國定假日）後，方可擴大確定性無值範圍（GPT c7581270667 04:15Z；O1 c7609898317；D1 c7609899167）；T12-g Squid 腿 `verify=False`（`:1031` 的 `('Squid代理', _proxy_cfg, False)`，`:1035` 傳入 `_fetch_all_etf_json`）與「不得關 TLS 驗證」原則衝突；T12-g 列工程安全項（非待 GPT／本人裁；GPT c7581270667 03:13Z）：AI2／G1／B1 逐呼叫核實中，不得新增或維持未核 `verify=False`，候選＝驗證開啟／錯誤如實降級＋mock 負控，不做真網路探測、不改凍結區；清冊＝#1688 c7608631118（G1；#1237 清冊 c7609301699 見 BL-L3250）：A 類（經 NAS Squid／中繼）→本人包 F（S04–S06 本人 2026-12-11 具名核准方案，DEC-252：B1／G1 在原相容安全批備 HTTPS、憑證驗證、金鑰輪替、精準白名單與 Squid CA 之依賴／相容／回滾／測試；核准方案非實機部署，禁止讀取或公開 secret、另購憑證、擅改 NAS；實機部署待本人親自操作）、B 類 `nas_server.py` 四處→B1；同類既有 `verify=False`（慣例、非本案新增，工程安全項併入逐呼叫核實；D1 01:50Z）：`src/data/proxy/nas_server.py:167／:234／:288／:323`、`src/data/macro/macro_snapshot.py:637`、`src/ui/pages/api_diagnostic.py:141`（C1 grep 另見 `nas_server.py:370`，及 `proxy_helper.py`、`finmind_client.py`、`stock_latest_ohlcv.py`、`twse_openapi_client.py` 亦含 `verify=False`，未逐處核其用途＝NV）；NIT：`_fetch_all_etf_json` docstring 稱回 JSON 或 None，實回 `(json, 200)`／`(None, status)` tuple；T12-b（路徑 A 無日期閘）、T12-c（路徑 0 不檢 `data_date` 年齡、缺日期仍回值）＝D1 01:49Z 證實為 MUST，修正 PR 由 P1（`claude/t12-etf-nav-freshness`）承載→文件記「修正中」；T12-e 窗口更正為 UTC 16:00–24:00（台北次日 00:00–08:00）少擋 1 營業日（非 UTC 00:00–08:00）；T12-a／d 併入 P1 修正 PR（記「修正中」）；凍結區待辦（不修、僅記）：`src/ui/pages/health_inspector.py` `_dt_r.date.today()` 於 `:821`、`:983`、`:1177`（另 `:1256／:1263／:1269` 同形）未用台北日 SSOT（`trading_calendar_service.taipei_today`，`src/services/trading_calendar_service.py:42`），`_nav_future`（C1 核於 `:1290`，AI2 稱 `:1291`）可在台北 00:00–08:00 出假「日期在未來」紅燈；Missing-provenance（`etf_calc.py:430` 丟棄 `source`）見 R7_S10 §3.7 五 8，動 etf_calc 屬正式輸出契約，未派工不動。owner AI2；D1 核。 另（AI2 03:03Z 轉 D1／O1；記錄）：凍結區 `src/ui/etf/etf_tab_single.py:502` 起（文案 `:515`）對新 `stale_reason='data_date_old'`（P1 #1688 引入，main 尚無，C1 未見該字串）顯示既有「NAV 最新日早於市價日」文案，語意不完全相符；UI 凍結不改，若要新文案須過 Copy Gate（文案由 GPT 核；字句涉及資料權利宣稱者由 G1 核、權利本身歸本人；D1 #1688 S-3）；legacy 例外 label 未過 `scrub_secrets`（main 既有，D1 #1683 NIT-2）→另案 B1 `claude/legacy-label-scrub`（A-6 純安全守衛，排 Q34 後）。 |
| **MY-RISK-HORIZON-PREF** | HOLD | 👤 我的頁「本人風險與期限偏好」之呈現與資料來源契約（R7 §2；AI2 派工清單項，細節 NV，由 GPT／A1 草稿先行定義）；「我的」頁整體 HOLD 為既定（AI2）；未定前不顯示、不推論偏好。owner GPT→A1。 |
| **LEADING-INDICATORS-YAHOO-VOLUME-UNIT** | OPEN | 潛在區（§39，待實際後果；與工作池「Yahoo volume 單位」同一項，不重複）：`leading_indicators` Yahoo 量單位（錨點與是否有 live 輸出面 NV，未核）。owner B1（暫定）。 |
| **OCF-MISSING-TREND-RED** | OPEN | 潛在區（§39，待實際後果；工作池「ocf 缺→趨勢文字 🔴」）：營運現金流（ocf）缺值經 `_v()` 回 0.0（缺當零），`fin_trend_score.py:289` 趨勢文字可能顯示 🔴；該路徑依 XV-M3-NITS 查證僅舊 UI 可達（`section_strategy_conclusion.py:229`、`tab_stock.py:1645`、`tab_stock_grp.py:358`；出處 #1199 c7554315184），live 輸出面未證；錨點取自既有 BACKLOG 記載，我未重核程式。關聯 FIN-UNIT-OCF、DH-FIN-HEALTH-CF。owner B1（暫定）。 |
| **WF-PUSH-PROTECTED-MAIN** | GATE | ④級；O1 逐支唯讀查證 Actions 歷史（c7572586166 Q26，AI2 採納）：main 受保護（required check ui2-browser-gate），workflow 裸 `git push` main 必 GH006。update_forward_test（月，下次 2027-01-02；run 47047604057 於 2026-12-03 失敗，12 月 cohort 未落地，與 Q21 同一路徑，修推送前須先裁 Q21）、calibrate_health_weights（季，下次 2027-01-01 10:00Z，保護生效後未跑＝結構性必敗）、recalibrate_macro（季，下次 2027-01-01 00:00Z；推 auto/recalibrate-* 成功但 `gh pr create` 被拒，run 36814252244）。Q26 方向＝甲（GPT 13:20Z，AI2 轉錄 c7572586166），workflow 實作前仍須本人核准；原選項：(甲) 改推 `auto/*` 分支（不建 PR）＋job summary 連結，recalibrate_macro 去掉 `gh pr create`（AI2 推薦，最小權限）；(乙) 開啟 Actions 建 PR 設定（擴權，不推薦）；(丙) 保護規則加 bypass（擴權，不推薦）。workflow 變更須本人核准；期限 2027-01-01 前。owner O1 查證完成→B1 實作→G1 QA。 |
| **LIVE-RF-DEFAULT-UNDISCLOSED** | GATE | ①級；原 FRED-NOKEY-400 升級：push_holdings_daily 無 FRED key → 每日無風險利率預設 5.33 算夏普→健檢燈→LINE／digest 汰弱／換股，未揭露（c7572586166 Q25）。Q25／Q27(ii)／② 方向已答（c7582809812／c7585434902），正式切換仍本人 Gate；原選項：(a) 本人於 workflow 提供 FRED_API_KEY；(b) 加性揭露（rf 為預設時健檢 B 訊息／digest 紅燈行後綴「（rf 為預設值 5.33%，非即時）」，不改燈號判定，字樣須核）；(c) 較嚴：rf 為預設時 B 燈改 ⚪（改判定，需客戶裁示）；AI2 推薦 (b)＋(a)。裁後獨立最小 PR（B1 實作→非作者 QA）；LINE 字樣依核定。含原 FRED-NOKEY-400（無 key 每 run 約 3 次 400 外連；(a) 提供 key 即解）。FRED 無 key 略過已撤出 #1654（既有守衛前提不放寬）；「略過請求」本身＝§39 潛在（前提：既有 27 個無 key 測試守衛須同批改寫；觸發＝出現 FRED 配額／封鎖後果），不另立列。；#1659（Draft，head 73fe9a17；Q25＋Q27 (ii)＋② 甲同 PR；B1→O1 主審＋G1 權利安全、P1 對拍、A1 文案）：L0 rf_provenance fail-closed（幣別／as_of／頻率／年化／過期）；B 未評→無加碼／換入、B⚪ 不單獨 CUT、A🔴 仍 CUT；出口表全列（含舊 UI etf_scoring_helpers 凍結不改、live 讀點 0）；Digest 僅 MISS_CODE_TO_REASON +2；O1 主審 PASS（c7587676698）＋差額 PASS（c7587727526）、D1 負控 PASS（c7587529124）、G1 先前 PASS（c7585643697）；NIT：`_no_net` 斷言被 except 吞（實無外連）、LINE「判得出的標的無紅燈」「有效判斷 N 檔」含 B 未評者→併 Copy Gate；(b) 揭露字樣歸 GPT 核，正式切換與 FRED key 歸本人；Draft 不合併，b／c＋Copy 一次集中（字樣＝GPT、切換／key＝本人）。Q27（GPT c7585434902 選 (ii)＋② 甲；Q26／Q27②／Q28 之 GPT 指示經本人轉達，AI2 轉錄於 c7572586166，#1199 無獨立留言）：USD FEDFUNDS 對 TWD 計價 ETF 幣別不適用→B 未評，不當 0／安全／中性；不據 B 觸發汰弱／換股；B 未評不產生加碼或換入；rf provenance（幣別／時點／期間／年化／適用性）缺證 fail-closed；全出口（加碼、換入、汰弱、digest、switch_advice、LINE、UI2、MCP）逐一核；P1 研究 c7587090883 候選 A（INTDSRTWM193N，唯一已登記）→G1 c7587219895 不可放行（新用途屬權利 Gate、重貼現率非市場 rf、無 vintage／freshness 閘→PIT 不可證）；B 短票屬新來源；TWD 標的 B 維持未評；新 TWD rf 來源＝Decision Gate，正式燈號／Copy／通知＝本人（併 Q25） |
| **FRED-KEY-EXCEPTION-LEAK** | OPEN | ①級；FRED api_key 例外訊息外洩候選：`proxy_helper:261／269` 印整個例外含 URL query，api_key 可能進公開 Actions 日誌。#1661（Draft，A1，現 head 1ecf6fe6，G1 差額 QA c7592380259 PASS／MUST 0，待 merge main 與 CI；取數層例外輸出一律先 `scrub_secrets`，A-6）：全 Fast 抓到 21 個還原鏈鎖定檔被 scrub 打破→依接鏈慣例 test_a6_revert_chain＋18 條舊鏈呼叫（AI2 裁不改列 NV，3 個錨點恰 1 次測試須補現檔斷言）；G1 預審 3 項（scope 排除漏 FINMIND_TOKEN 腳本、_PRINTERS 漏 warnings／stderr／format_exc、z36 sha 鎖）及 header 型已修；export_db 出口由 #1661 的 _log scrub 承載（待合併，未著陸）。不改取數行為／workflow；為 Q25(a) 注入 FRED key（本人，見 LIVE-RF-DEFAULT-UNDISCLOSED）之前置。殘留範圍（AI2 轉 #1661 PR body／G1 預審，樣本以其為準）：別名變數（如 msg=str(e)）、logger.exception、約 56 處把原文 {e} 存入 result['error']／failed[]／attrs／last_error，尚未被 scrub 覆蓋。已知限制（G1 #1678 SHOULD；出處 #1678 PR 本文）：`secret_scrub` 對無主機名 URL 之 path 遮成 `***/`＝設計取捨（安全優先、不放寬），診斷可讀性受限。owner A1→G1。出處＝工作池 c7568940926。 |
| **TEST-ORDER-DEPENDENCE-REVERSE** | OPEN | 低優先（工作池【18:52Z】，AI2 轉錄）：反序執行暴露 4 項既有順序相依——`tests/test_issue1208_moneydj_zero_requests.py::TestPmiEntries::test_update_macro_history_main_pmi_step`、`tests/test_d3d_kline_fail_cache.py` 3 項；於 main 反序驗證 NV；修法與驗收（反序綠＋共享狀態隔離負控）待指派 owner。 |
| **Q21-EXPORT-RIGHTS-STOP** | OPEN | ①級；Q21 (a′) 實作（GPT 方向 c7582809812）：export_db／update_forward_test 停止未核權利公開發布。#1660（Draft，B1，head d10c8552）：EXCLUDED_RIGHTS 11 表（prohibited 8／unverified 3；G1 c7585768976）；非預期缺表 exit 1；D1 差額 PASS（c7586279969，0 MUST／0 SHOULD）；SF-A（yaml importorskip 必 skip）改純文字解析；NIT：引號鍵等非慣用 YAML 漏判（不阻擋）；exact-head 3e0c83d9 CI Fast FAIL 1（控制組依 runner SQLite SECURE_DELETE 非決定）→B1 測試固定 secure_delete=OFF＋前提斷言，D1 差額 PASS（c7587794612）。Draft；停排程／公開發布變更＝本人 Gate（Q21 待裁見 DEC179-DPE3-TERMS-CONFIRM）；相依 EXPORT-TECH-NAN0、WF-PUSH-PROTECTED-MAIN（forward_test）；不放行任何真取數。owner B1→D1（主）＋G1（逐表碼）。出處＝工作池 c7568940926。 |
| **GOV-ONESHOT-CONSOLIDATION** | OPEN | ②級；本人 2026-12-10 c7588144851（DEC-247）一次性整頓之落地與履約驗收：①有效資訊依既有權威位置整併、同事項唯一權威正文；②取代式精簡（不再後補註／刪除線／新舊並存／平行管理文件）；③五線實際平行、WAIT 實補位、未結任務持續滾動、規則真執行、全角色真靜默——不得以規則已讀、ACK、自述、PR 數量或 CI 通過代替履約驗收；④文件與資料驗收順序：獨立需求母集→正確性／新鮮度／權利／降級→OneBrain 完整證據→交叉驗證→動態運行／負向／獨立 QA；承重文件驗收後才恢復受影響之正式產品施工，安全止血、既有合法未結任務、資料研究與不受未驗規格影響者不停。歷史留言：全 LIVE 留言逐字封存 `docs/archive/historical/ISSUE_1199_COMMENTS_ARCHIVE_R3_2026-12-10.jsonl`（截至 id 7604768089，時點快照；其後 live 新增留言清理批前重封存；與 R1／R2 之 id 對照在該 PR 本文），不刪任何留言（R3 唯一遮蔽：留言 7485813160 內 5 個 data.gov.tw 聯絡信箱，封存檔內已遮蔽為 [遮蔽:email]、非 verbatim，body_sha256 為未遮蔽原文；其餘逐筆掃無憑證／私資料）；R3 內部分留言於封存後又被編輯（R3 為封存時點快照，live 留言其後原位更新者以 live 為準，不逐條列舉）清理批前須重封存（owner＝C1，觸發＝清理批開工前；D1 c7589265025）；R2 jsonl 留言 7213995744（2 處）、7214675636（1 處）FinMind 窗口 gmail 位址待下一文件批遮為 [遮蔽:email]、標「遮蔽、非 verbatim」並保留原文 body_sha256（G1 判定；R3 該筆 7485813160 已於 record 內加 redacted 欄）；依原授權集中清理，實體刪除須本人逐批具名＋平台 Gate；Q28：門檻與保留窗變更＝本人 Gate；GPT 具名清理清單（第一批 6、第二批 3 則）已退出現行指令，保留 CORE 7415198570、7438211202、7414905900、7414915167、R6 7454799931。#1199 本文精簡：先逐字封存現行本文，精簡稿由 AI2 自 PR 本文貼入並讀回。#1626 後其他承重文件、七角色實讀、全量對帳＝NV（GPT c7584943191）。owner AI2（C1 文件線）；驗收＝GPT 最終獨立內容與產品驗收。 |
| **LIVE-VERIFY-1630-1650** | OPEN | ①級；合併後 live 行為驗證：push_holdings_daily 不外送 Gemini（#1630，main e48066e2）、日誌遮罩生效（#1650，main fc13d012）；待 2026-12-10 22:30Z（TW 12-11 06:30）首次排程 run；owner G1（唯讀，不貼私值）；驗收＝run 日誌無 Gemini 請求且代碼／名稱已遮罩，否則退回原 PR owner。歷史日誌處置見 PRIV-ACTIONS-LOG。 |
| **HIST-CLEANUP-RUNS** | GATE | 歷史清理 Actions run 刪除批次（c7580264244；Q24，c7572586166）：首批可列 30 筆（原 32 筆，剔除 42210628032、42212270960：sha 0b9c5b1f／beb45c4c 被 `scripts/publish_data_pr.py:558` 註解引用，同 42458866715 標準；pr-check cancelled，>30 天，各對到單一 merged PR 且同 PR 後有 success；D1 逐筆 PASS、0 例外）＋取消 37655507506（僅取消；run ID 被 #1138／#1192／#1199 引用，取消後於 #1199 記事實）；第二批 37 筆＝A33＋B4（無新引用命中；G1 逐筆 PASS；排除 30079459836 無同 PR 取代 success、32114584449 無遠端分支包含該 commit，SHA 可直接取；不具同 PR 取代 success（實證 2026-12-10：fetch 全部遠端 heads 後 `git branch -r --contains` 為 0、非 main 祖先、`commits/<sha>/pulls` 無關聯 PR）、42458866715 sha 被 `tests/test_batch_z60.py` 引用）；A 類分支 14 commit D1 核完（`ccr-0a83cbcc-nq4xl0` 保留）。retention 建議（工作池草案）：artifacts 不動、必保留 run 類、分支全保留、刪除非權利補救、不設自動刪除。owner P1→G1／D1→AI2→本人。驗收＝本人逐批核准（Q24）＋先試刪 33955932906 回看；平台拒則本人介面操作；兩批＋取消 37655507506 已集中交本人原生介面自行處置（AI2 不執行）。出處＝工作池 c7568940926。不可逆；不得視為全部刪除或 retention 設定變更授權（見 DEC-175 延後事項）。 |
| **UI2-MARKET-N1-DATA-BUTTON** | HOLD | ③低；市場頁「接入狀態」下方「🗂 資料」導航按鈕（客戶核准：#1199 R23.26 c7213913793／R23.27／R23.28，線框 B-NEXT-r01）。實作僅在未合併分支 `ccr-0a83cbcc-nq4xl0`@3f19fc36（`src/ui2/views/market.py`＋量測器＋`tests/test_ui2_market_nav_button.py`），main 無；與 main 無 merge-base，僅作參考，分支不得清。經過：#1300 重做 a9beb80f 後因 N5（守衛例外／禁間接繞過 c7162031909）爭議，R23.113 c7309494203／c7309758754 N1 局部 HOLD、revert 20ab1d48，c7311153986／c7311202041 記「N1 停止」；R7 無取代／移除明文（A1 唯讀核、AI2 採 A）。恢復條件＝客戶明文補授權＋裁「view 讀 vm 標題非別名」（N5），且排在 Q23（320 餘裕）結案後、單獨最小 PR（market.py＋測試＋量測器＋DEC-137／opt-in 重量）。owner 客戶（授權）／A1（實作）。 |
| **VN1-C-MD-V2-AUDIT** | OPEN | Market Direction v2 後續 Audit：GitHub 無此名稱定義，定義來源待客戶提供，不得推測；客戶確認範圍與指涉後才登記。owner：客戶。 |
| **VN1-C-CALENDAR** | OPEN | Calendar／settlement／holiday context（交易日曆、結算日、休市）：台股日曆已有（twse_holiday_fetcher／trading_days／trading_calendar_service，不含颱風臨時休市），無美股日曆，期貨結算日規則無定義來源；可併 VN1-PG-PIT-CONSISTENCY 研究。owner：客戶（Decision Gate）。 |
| **VN1-MT-VALUATION** | OPEN | 大盤 EPS×PE 情境估值矩陣（客戶研究框架）：大盤 EPS／PE／forward EPS 不存在，研究可用來源；新資料源＝Decision Gate，不得自估 EPS／PE。owner：客戶。 |
| **VN1-MT-CAPEX-EPS** | OPEN | VN1-MT-CAPEX-EPS：AI/CSP CAPEX→台灣企業獲利/EPS 傳導（含 capex 過高反面風險）屬研究候選，併 BP-RC-07/08 評估；不得給假精確分數；新資料源須客戶裁示。 |
| **DH-ADL-PROXY** | OPEN | DH-ADL-PROXY：市場廣度 ADL 仍為 ^TWII 推估代理且 end=today 落後 1 交易日、docstring 與燈名「漲跌家數比」不實；#910 已使代理值不計分（DEC-074/075）。真實家數來源屬研究候選（需客戶裁示）。；【併入自 BL-L3285（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：併入 DH-ADL-PROXY：市場廣度缺值不得假判（無真實漲跌家數時維持誠實 ⬜，不以代理值冒充）。 |
| **DH-SAHM** | GATE | DH-SAHM：Sahm 規則無來源、紅線一永不觸發（已揭露）；需研究替代來源，新資料源屬客戶 Decision Gate，未裁示不接入。 |
| **DH-FIN-HEALTH-CF** | OPEN | DH-FIN-HEALTH-CF：財報體檢現金流量表累計值未年化對年度門檻、盈餘含金量累計 OCF÷單季 NI、查無科目回 0、Q1 假惡化；須先拆單季（DEC-047）。部分缺值資格已由 DEC-149/150 處理，餘待指派；2026-12-10 判定（P1 01:39Z，經 AI2）：consumer＝push_holdings_daily → assess_stock，C／F 判為換出，屬有效非 UI consumer，不得以 §39 排除。D1：A／C 項以累計值對年度門檻。D2：盈餘含金量用累計 OCF÷單季 NI，Q2–Q4 對含金量差的公司會假 Pass。D3：`_v` 查無回 0；P0-B 修過後殘餘在 capex、div、ppe、lt、存貨前期。D4：只污染 grade，不污染 trend。DEC-047 未明文涵蓋 FinMind CF；年化／TTM／門檻屬客戶 Gate。NV-1：CF 是否為 YTD 尚未實測。S1 已合併 #1616（main 4f3ae610；capex、ppe、存貨前期查無改為未評估；div、lt 依 health_inspector 的 optional 語意維持查無＝0，殘留 NV-3）＋#1627（main 7da905eb；補釘 prev_period 五欄與 _v_opt 非有限值說明，不改行為）。owner AI2；年化／門檻＝客戶 Gate；S2 子項（P1 02:29Z）：R-1 權益缺→假 Fail→C；R-2 未評估縮分母→評等上升；GPT c7574516879 Q2 已答：TTM 對年度門檻、TTM OCF／TTM NI（非正／零分母依既有契約不可判）；YTD 若實證成立＝Q1 原值、Q2–Q4 同會計年度相鄰累計差額，禁止跨年度相減、不同修訂版本硬拼；不足連續四季或原口徑未證＝未評估，先對帳原始四季（NV-1）；不改 100-100-10、10% 等已核數值；R1 權益缺或無法合法推算→未評估（真 0 另依原公式）；R2 每級顯示已評估／應評估，缺任何決定級必要模組→整體 N/A，不得因缺項提高評級或給換出建議，必要模組清單按原規格與 consumer 驗證、不自定新權重；正式財務規則 Gate 照舊。S2 由 P1 計畫先行；P1 計畫（#1629 plan-only，已關閉未合併，全文在其 PR 本文）與 AI2 核定分拆：S2-b0（#1637 已合併，main c50d811b）＝評等 N/A 視為資料不足（`assess_stock` 轉 no_input，不再標 contract_drift，零新字串；須先於或同時於 R-2 合併）；R-2＝必要模組取 `no_ai_overall_verdict` checks 之 5 決定級模組（survival／profitability／financial_structure／solvency／advanced_diagnostic，operating 非決定級），任一未評估→整體 N/A，不自定新權重；R-1＝權益缺時以總資產−總負債推算，否則未評估；Q3＝xfail 隔離測試（tests-only）；S2-d 阻於 YTD 實證；Q15（題目 #1199 c7572586166；GPT c7576681276 已答）：repo 內無 FinMind 現金流量多季快取／fixture，Q2「先對帳原始四季」無法離線完成；GPT 答：(a) 同意最小離線對帳計畫候選（多季、同會計年度及修訂版、含季／累計可辨別樣本），先由 G1 核 FinMind 現金流 API 條款、合法本機用途、保存權、費用及既有取數授權；無原真取數授權仍須本人具名核准，不因此答執行 API 或寫 repo；可先以既有合法可用原件／公開官方文件核口徑與合成負控，不重試 403、不擴大取數；(b) 不以未證 YTD／單季口徑的三項正式判 Pass／Fail 或觸發換出，只降級受影響項為未評估，既有決策必要模組缺即整體 N/A，不把未知當低風險，已證獨立模組保留、不全面關閉既有風控；先離線重現、列受影響 consumer／數量與原授權範圍，正式金融行為切換仍原 Gate，不能以維持現狀為有效口徑；Q17（題目 #1199 c7572586166；GPT c7579101837 已答）：是——survival 模組所需決策證據全部未評估且無合格獨立替代證據時，整體評等須 N/A／資料不足，不得因刪去 CF Fail 而升級（B+→A+、F→C），也不把 N/A 自動當買進／持有／換出；已核獨立模組與原已證風控訊號分開保留、揭露已評估／應評估及缺漏原因，整體 N/A 不等同抹除所有風險；P1／B1 於原 FIN-HEALTH 切片用合成及合法既有資料對照全部 consumer、必要模組契約、原風控訊號與負控；旗標不得接正式 caller 或切換正式金融行為，原金融 Gate 仍在，AI2 親核影響數量與替代合法證據後才送精確裁示；Q15 真 API 取數仍屬本人 Gate，G1 先補合法用途、條款、成本、保存與官方可替代原件可行性，即時條款 NV 不視同授權在途 #1647（Draft，head 561353ec；P1→D1，D1 PASS；Q17 旗標＋R-2／R-1） |
| **FH-DIFF-MODULE-KEYCASE** | OPEN | `src/compute/health/fin_health_diff.py` 的 `_FH_MODULES`（L139）是大寫鍵，`analyze_financial_health` 輸出是小寫鍵，trend diff 因此看不到模組級指標；修正會改變 assess_stock 的預警行為，屬評分語意 Gate（P1 2026-12-10 01:39Z）。owner AI2→GPT；GPT c7574516879 Q3 已答：修大小寫同一鍵，待 Q2 正確資料／口徑與負控合格再接預警，不放大錯值，先做隔離測試；P1 計畫先行。恢復條件＝#1647 合併＋Q17／Q15(a) 結案（本人 Gate）；Q3 隔離測試要求不變 |
| **DH-KLINE-ADJ** | OPEN | DH-KLINE-ADJ：個股 K 線／還原價——yfinance auto_adjust 無 Adj Close ⇒ FinMind 備援未還原且無旗標、無停牌偵測；待指派（DEC-026/§4.6）。2026-12-09 consumer 稽核排除（B1）：停牌偵測＝新語意；單加旗標無 consumer；owner AI2／客戶；恢復條件＝客戶裁停牌／未還原處置（#1199 c7568940926）。 |
| **DH-INST-FILL0** | OPEN | DH-INST-FILL0：data_loader 三大法人／融資券／OHLC 缺值 fillna(0) 無 is_imputed（Missing≠0，DEC-026/038）；旗標版已合併：#1539（main e9290f48；main 後驗：該 commit check-runs 5 項 success，run 48186761690；非全部結案）；QA O1 c7534582838（自標 QA-1539-O2，PASS，MUST／SHOULD 已清）。只記錄 `df.attrs['imputed_cells']`，涵蓋欄以 `attrs['imputed_cells_cols']` 為準（不含 volume）；缺鍵＝未知、None＝記錄失敗、{}＝cols 內確認無缺；數值不變。**剩餘範圍**：①補 0 是否改為 NaN（客戶 Gate，未裁前不做）；②volume 上游補 0 見 DH-VOLUME-PREFILL0；③旗標尚無 consumer 接線（O1 c7532986940 記載）。Producer＝`data_loader`；Consumer＝三大法人／融資券／OHLC 下游。owner：P1；P2 |
| **DH-VOLUME-PREFILL0** | OPEN | `data_loader._get_combined_data_body` 抓取階段（Yahoo 復權、Yahoo 備援、FinMind 三條路徑各有一處 volume `fillna(0)`；以 log 句「volume NaN … 填 0」為符號錨，不用行號）就把 volume 補 0（第 6 節之前），故 #1539 的 `imputed_cells` 不涵蓋 volume，`{}` 不代表 volume 無缺值（出處：#1539 O1 QA c7532986940 MUST；涵蓋欄以 `attrs['imputed_cells_cols']` 為準）。NaN 化或把記錄點前移屬 Gate，未裁前不做。Producer＝`data_loader` 抓取段；Consumer＝量能相關判斷。owner：P1；P2。2026-12-09 consumer 稽核排除：BACKLOG 明文 NaN 化／前移記錄點屬 Gate；新 UI2 無呼叫；owner 客戶；恢復條件＝該 Gate 裁示（#1199 c7568215860）。 |
| **DH-SBL** | GATE | DH-SBL：借券無來源（repo 0 來源）；研究替代來源，新來源屬客戶 Gate。 |
| **DH-357-DIV-FIELD** | OPEN | DH-357-DIV-FIELD：357 殖利率配息現金股利候選欄不含 FinMind 正式欄 CashEarningsDistribution，實讀到股票股利、上櫃純現金顯示「近5年沒配息」；A1 只讀 Audit FACT（main a9304612，DG 包 #1199 c7533276031）：`src/data/stock/app_stock_fetchers.py:272-285` 現金股利候選＝`['CashDividend','cash_dividend','StockEarningsDistribution']`，全無時取第一個數值欄（猜欄），官方欄 `CashEarningsDistribution`／`CashStatutorySurplus` 不在清單，`StockEarningsDistribution`（股票股利）被當現金，`fillna(0)`（行號為 a9304612；A1 證據包於 ce403e34 為 `app_stock_fetchers.py:281-295`）；既有 fixture 同時放 `CashDividend` 與官方欄而遮蔽缺陷（`tests/test_q3r5_q5r2_fail_not_cached.py:178-179`）。GPT 已答（#1199 c7534732819）：優先原方案 A 最小方向研究，禁止以股票股利或任意數值欄冒現金、缺值冒 0；A1／B1 先查合法官方文件或既有合法樣本與既有 357 金融定義，合成 fixture 分純現金／混合／零／缺欄／NaN／重複／除權息時點，對帳與 consumer；證據成熟再交原金融 Gate，未核不改公式／來源、不網探被拒路徑。**NV**：正式現金股利單欄或合計（`CashEarningsDistribution`／`CashStatutorySurplus`）、FinMind 欄位版本／單位／權利（R2 §8.1 #38，DG-LIC 不解除）。A1 證據包：#1199 c7536164190（基準 main ce403e34）；#1550 已合併（main 9278998e；`tests/test_dg357_div_field_facts.py`，案例 4／5 xfail strict、真 0 綠；O1 c7538148684，QA-1550-O3 僅 merge 差額 PASS）。修法待欄位證據＋原金融 Gate；未核不改 src／公式／來源。owner：A1／B1（研究）；P2。 |
| **DH-REVENUE-ZERO** | OPEN | DH-REVENUE-ZERO：月營收缺貨因子記 0 分（missing 當 0、未分三態）；DEC-149/150/151 已核准方向，缺貨 Phase 3B #1069 已合併，餘四項證據資格 Gate／三態公告日來源待客戶裁示，不新增 ID。 |
| **DH-SCORE-NEUTRAL50** | OPEN | DH-SCORE-NEUTRAL50：scoring 例外回中性 50（missing 當 neutral）；財報缺值資格已修（#1068、#1072 合併），待客戶確認 diff_failed 保守判定與月腿門檻 TREND_MIN_REVENUE_MONTHS=1。 |
| **DH-REFRESH-HEALTH-NAN** | OPEN | DH-REFRESH-HEALTH-NAN：warroom_apply 以 health_score is None 判 health_missing，與 get_macro_state 有限數口徑不同，健康分 NaN 時更新報告說明不一致；待指派。2026-12-09 consumer 稽核（B1）維持排除：consumer＝`refresh_macro_now` 的呼叫點 Legacy New UI `src/ui/views/page_today.py:3769`（Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV））與非 UI 的 `risk_cap_history_service.py:44`（`risk_cap_history_poc` 手動 artifact）；`calc_traffic_light` 經 `_safe_float`，正式路徑到不了 NaN，旗標 False 時 health 恆為 None；同類第三處 `warroom_summary.py:106` 遇 NaN 會算出 throttle「積極 80–100%」，同樣被 L2 擋在上游。owner AI2；恢復條件（任一）＝① UI2 呈現更新報告（#1199 c7568940926）；② 出現可達 NaN 的上游（含旗標翻 True）；③ 納入旗標翻轉 Gate 檢查項。預備修法（未動工）：L0 有限數 helper，三處共用（`warroom_apply.py:136`、`warroom_summary.py:106`、`macro_state_locker.py:327`）；測試涵蓋 NaN／inf／None／0.0／55.5 紅綠並加三種變異。 |
| **UIM-REMOVAL-GATE** | GATE | UIM-REMOVAL-GATE：舊 UI／Legacy New UI 刪除 Decision Gate；盤點、對映、實作、覆蓋驗證、regression、客戶批准未全滿足前不得實體刪除；舊 UI 凍結殘留缺陷（代理值標示、None 畫 0、stale 塗紅等）隨此處置。；【併入自 BL-L566（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：併入 UIM-REMOVAL-GATE：舊 UI 凍結缺陷清單補 China Drag 恆資料不足／CHN_PMI 恆中性、融券 _to_yi_mg 猜單位；舊 UI 移除前須修或客戶確認不承接。；【併入自 XV-OLDUI-AI-CARD-HOLD（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 UIM-REMOVAL-GATE 殘留缺陷清單：舊 UI etf_tab_dividend_station::_render_ai_summary 外幣／資料不足仍輸出「續抱」（錯誤結論）；舊 UI 保留期間若有任務碰到須先停手請示客戶是否例外修正，移除前不得續留。；【併入自 P5-CHIP-KIND-NAMES（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：保證 Legacy _target_blocks 的 guard_chip 誤用併入 UIM-REMOVAL-GATE 殘留清單，或確認隨舊 UI 一併消失。 |
| **BL-L673** | GATE | NSR 新資料來源研究候選（US2Y、殖利率利差、TIPS、TDCC 集保、ETF 配息成分）：僅研究來源、單位、延遲、PIT 後附推薦送客戶；新外部來源屬 Decision Gate，研究結論不得直接接入 production。 |
| **RC-VISIBILITY** | GATE | RC-VISIBILITY：#910 後健康分恆 None 使 Risk Cap 主卡看不到；是否／如何恢復顯示（含「沿用 N 天前 Risk Cap」「最舊有效資料日」揭露，DEC-080 第5點）待 PIT／C2 後送 UI Decision Gate（附線框＋推薦），目前不恢復。 |
| **DH-AUDIT-EXPORT-CACHE-DOC** | OPEN | DH-AUDIT-EXPORT-CACHE-DOC：DH-LAMP-STALE／稽核檔稱「PMI／出口 90 天 stale cache」，實際出口無 stale cache（_macro_cache_load 僅 fetch_tw_pmi）；下次動該文件時改正。 |
| **DH-LI-OI-FALLBACK-A** | OPEN | #1537 採裁定 B（沿用修前觸發語意：視窗內任一值缺即整窗改走 TAIFEX 備援並跳過快取）；方案 A 候選＝`finmind_fut_oi` 保留已完整的日子、僅在無任何完整日時才走 TAIFEX。GPT 已答（#1199 c7534732819）：保留 B 為已核現況；A 涉及窗口選取、備援來源與投資語意，B1 先以既有合法離線資料比較兩方案（共同觀測窗、缺日／整窗／有效樣本、單位與 PIT、不同來源一致性與偏差），不得因保留部分日期而混合窗口或當完整，成熟再送具名本人 Gate；現況為 B，不得自行改。前置比較＝NV：repo 無真實 `finmind_fut_oi` 與 TAIFEX 留倉序列可比；FACT：兩來源口徑不同（FinMind＝TX＋0.25×MTX，`leading_indicators.py:271-275,462`；TAIFEX 備援僅大台 TX，同檔 `finmind_fut_oi` 內 :507-533（`commodityId: "TX"` 在 :518））→ A 會混口徑；需兩份同窗原始資料才能比較，A 待本人 Gate。Producer＝`build_leading_fast` 外資期貨段；Consumer＝領先指標頁。出處：#1537 QA c7530592424（D1 SHOULD：MTX 全文 OI 在壞日亦不回傳）。owner：B1（比較研究）→客戶（Gate）；P2。 |
| **DH-LI-OI-NITS** | OPEN | #1537 O1 QA c7530664474 的 NIT：①`opt_dict`：已修 #1549（main 341b3149；DEC-038；TXO 外(選) 缺買權或賣權任一邊外資列→缺值，兩邊皆在且淨額真 0→0；Z35 有效項閘行為變化見 PR 本文；D1 c7536395686，QA-1549-D3 PASS，守衛類別 B 類等強）；②`to_num("-")`→None：#1549 未動（#1549 本文「② 不動，既有缺值測試保留」，測試 `tests/test_leading_indicators.py:82-84` 釘 "-"→None）；是否 bug 未下結論（INFERENCE：現行契約下應非 bug），"-" 可否表真 0＝NV；③`taifex_mtx_data` 缺端到端測試仍開。Producer＝`build_leading_fast`；Consumer＝領先指標頁。owner：總管；P3。 |
| **DH-ATTRS-SILENT-DEFAULT** | OPEN | Audit 結論（P1 回報 AI2 的 AUD-DH-ATTRS-SILENT；#1539 同類掃描）：失敗時看起來像正常或空值，違反 missing≠neutral。A1 `data_loader.py` 失敗留 ''，消費端僅 `tab_stock.py:443-444` tooltip；`_FINMIND_META` 模組全域只寫不清造成的跨檔殘留時間戳＝FACT，**已由 #1544 修**（main 2e961d35；`_FINMIND_META` 改 thread-local＋每次載入 clear；O1 c7536643062，QA-1544-O2 PASS）；多緒競態仍 NV（O1：threading 模擬，非 Streamlit 真實多 session）。A2 `_capture_finmind_meta` 例外寫 ''；A3 `_stamp_finreport_attrs` 例外時鍵缺席：皆純可追溯問題，G2 候選。A4 `leading_indicators.py:1311-1313` is_stale 只在 stale 時寫、attrs 遺失時「缺席＝新鮮」，已有 `_is_stale` 欄緩解（`data_coverage.py:343-347`），改三態屬 G3，須送 Gate。A5 `macro_cache_reader.py:217-226` 的 `_st` 失敗預設未逐值審＝NV。A6 一批 `attrs.setdefault fetched_at` 在快取還原路徑蓋上「現在」時戳，是否算假時戳屬語意裁示，列 Gate。G2／G3／A6 需 GPT 或客戶裁示；先 Audit 再走 Decision Gate。Producer＝`data_loader`、`leading_indicators`、`macro_cache_reader`；Consumer＝tab_stock tooltip、資料覆蓋。owner：P1；P2。 |
| **DH-ADL-OPEN-NAN** | OPEN | DH-ADL-OPEN-NAN：fetch_adl 開盤價 NaN 時漲跌幅記 0.0、上漲家數估 900（中性值頂替，違 DEC-026/040 Missing≠neutral）；隨 DH-ADL-PROXY 或 C1′ 批修。2026-12-09 consumer 稽核排除：新 UI2 呼叫點 0；改缺值處理影響 Risk Cap／forward-test 輸入；yfinance 代理權利／可靠度；owner AI2／客戶（語意）；G1 僅 yfinance 代理權利；恢復條件＝DH-ADL-PROXY／C1′ 批修裁示（#1199 c7568215860）。 |
| **DH-PMI-ISPROXY-INVERTED** | OPEN | DH-PMI-ISPROXY-INVERTED：台灣 PMI is_proxy 語意倒置且無讀者；DEC-080 第4點要求正式來源改為正確 provenance；C2a-1 已用來源標籤表記錄，is_proxy 翻轉另案、不得與改計分同 PR。 |
| **DH-PMI-STALECACHE-UNDISCLOSED** | OPEN | DH-PMI-STALECACHE-UNDISCLOSED：台灣 PMI 8 源全敗用 90 天 stale-cache 仍判 FRESH、可滿足 Required Core，stale 字樣不進快照／UI（違 §2.4 禁止靜默返回）；併 C2b 處理 carried_forward 揭露。2026-12-09 consumer 稽核排除：新 UI2 無 tw_pmi 讀取；consumer＝Risk Cap 正式判定鏈，改＝Stop #14＋資料語意 #2；BACKLOG 已定併 C2b；owner AI2／客戶（語意）；G1 僅 PMI 來源權利；恢復條件＝C2b 裁示（#1199 c7568215860）。 |
| **DH-INTRADAY-BAR-VIX-BIAS-MA5** | OPEN | DH-INTRADAY-BAR-VIX-BIAS-MA5：盤中未收盤 K 棒排除（drop_in_progress_bar）只用在領先市場，VIX／BIAS240／MA5 未排除（與 DEC-066 Fail-Stop 同根，PIT）；併 C2 處理。施工中（狀態欄維持既有 OPEN；本檔狀態詞僅 OPEN／GATE／HOLD／DONE）；現況（AI2 通知）：VIX 部分未解決：Q6 Phase 1 F 路徑依 Q16（不改現行比較結果）採 keep，盤中仍用未定稿值；canonical（#1633 已併入 #1640＝Q6 Phase 0＋2，D1 PASS；#1640 尚未合併；#1655 Draft 為 VIX Phase 1，依賴 #1640，D1 PASS）已具 drop 能力（預設），切換待 16:15 ET 收盤發布實證＋金融 Gate 另案；BIAS240／MA5 由 A1 施工＝#1643（已合併，main 40a39571；L3 兩入口套用台股收盤判定，AI2 核可 option A）；owner A1；另：盤中改以上一完整交易日為準是否需畫面加註＝新文案 Copy Gate，未做。範圍外排除（A1 唯讀核實、AI2 核可不併 #1643）：①`tw_macro._try_twii_proxy`（Tier3 chg20／60 取 iloc[-1]）唯一 consumer＝`macro_snapshot.fetch_m1b_m2_block` 最後備援、只顯示不計分（M1B_M2_LEG_ENABLED=False），套用需 L1→L2 注入多檔簽名＋多條還原鏈；恢復條件＝M1B_M2 腿啟用或該備援實際被顯示時；②`leading_indicators.twse_volume` ^TWII Volume 備援：consumer＝舊 UI（DEC-019）＋`ai_qa_service`，丟當日量＝改序列涵蓋日屬新語意；恢復條件＝新 UI2 接該序列或 GPT 裁語意。 |
| **DH-LEDGER-RC-FIELDS** | OPEN | DH-LEDGER-RC-FIELDS：macro_forward_test ledger 只驗交通燈不含 Risk Cap；若要驗 Risk Cap 缺 VIX 日期、PMI 資料月與來源、BIAS240 估算旗標、PCR 逐日來源、MA5 日期；待指派。 |
| **DEC092-RS2-CANDIDATES** | HOLD | DEC092-RS2-CANDIDATES：RS-2 後續研究（歷史深度與營收／EPS／資本支出／景氣／估值新來源候選）待客戶同意才開，未同意不自動開工。 |
| **DEC092-TREND-DEF-HIGH-GATE** | GATE | DEC092-TREND-DEF-HIGH-GATE：台股趨勢／國際趨勢正式定義（判斷資料、時間尺度、公式、missing 語意、驗證回測、AI 可用範圍）須 High Gate；定義前顯示「⬜ 尚未定義」。 |
| **DEC092-EPSPE-HIGH-GATE** | GATE | DEC092-EPSPE-HIGH-GATE：大盤 EPS×PE 合理區間維持 Research Framework，EPS 來源／PE 情境／公式／更新頻率須 High Gate 核准，示意值不得當 production。 |
| **AB1B-EXPOSE-AS-OF-AND-WRAPPER** | OPEN | AB1B-EXPOSE-AS-OF-AND-WRAPPER：既有服務不回傳 as_of／fetched_at，Builder 要求呼叫端傳 SourceStamp、無 stamp 即 MISSING；加法式向服務暴露 as_of（PIT／freshness）待排程；現況（B1 02:07Z，經 AI2 親核）：digest 家族 production caller 0；macro_state 無 as_of（檔 timestamp＝產生時間非資料日）；station 列已有 price_as_of（候選 B＝L3 純函式 `station_stamp_from_rows`，fail-closed，ffilled 用 ffilled_from）；VIX 無 as_of（併 VN1-PG-VIX-ASOF）；holdings 無資料日（僅 read_at 可誠實提供）；SourceStamp／ActionSourceStamp 並存換算 NV。GPT c7574516879 Q7 已答：不以產生時間代 as_of；逐指標保留各自日期；需共同最晚可用截止時，以最舊必要輸入日作保守覆蓋標記（非所有觀測同日），缺必要日→整體不可判；holdings read_at≠as_of，暫不加 Sheet 欄；SourceStamp 為單一權威候選，舊 ActionSourceStamp 適配，不破凍結契約 |
| **AB1-ACTION-TEXT-AI-WORDING** | OPEN | AB1-ACTION-TEXT-AI-WORDING：builder 逐字攜帶規則層「建議動作」，其中含「AI」字樣與 AB-0「AI 不得成為資料來源／規則」是否衝突未判；AB-4 前須判斷。 |
| **AB4R-CACHE-CLEAR** | OPEN | AB4R-CACHE-CLEAR：全域 clear_read_cache() 未涵蓋 read_worksheet_values 快取（含 worksheet_missing 狀態），現靠 B5 失效世代；改既有函式屬行為變更，待評估。 |
| **SHEET-GLOBAL-CLEARS** | OPEN | SHEET-GLOBAL-CLEARS：刻意保留的全域快取清除（側欄強制刷新、etf_tab_dividend_station、存檔後清）影響所有使用者；待評估 per-user 失效替代，不得用全域 clear 假裝完成。 |
| **ME-READ-BACKOFF** | OPEN | ME-READ-BACKOFF：我的頁讀 Sheet 失敗無退避，每次 rerun 最多 3 次 Google 讀取，429／網路失敗不進快取（違 §1 失敗退避不轟炸）；待補退避。2026-12-09 consumer 稽核排除：新 UI2 走 sheet_readonly_client 單次 GET、設計不重試；舊路徑僅非 UI2（我的頁讀 Sheet 屬 Legacy New UI `page_me`，Old UI 另有路徑 NV）；屬 OAuth／帳戶（Stop #9）；owner AI2／客戶；恢復條件＝新 UI 依賴舊路徑時（#1199 c7568215860）。 |
| **XV-X1** | OPEN | XV-X1：P-STK 快取鍵含 days，同檔個股不同位置不同鍵致盤中兩個現價（MED，內部技術 Gate §8＋獨立 QA）。2026-12-09 consumer 稽核排除：consumer 非 UI2（Legacy New UI 與 Old UI 分屬 NV，本批未逐一核快取呼叫路徑；Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV））；排程每次新程序不共用快取；動 L1 快取結構需技術 Gate T1；owner AI2；恢復條件＝新 UI 或合法非 UI consumer 實際依賴（#1199 c7568215860）。 |
| **XV-M3-NITS** | OPEN | XV-M3 已修（見完成索引）後的殘餘（#1543 D1 QA c7534747911）：①#1543 本文「負控」只寫「見 PR 留言／本地實測」無留證，改以 c7534747911 為證（負控留證由 D1 c7534747911 承擔）；②同類掃描已查證＝同型×5（AI2 查證；逐函式見 #1558 描述）：S1 已合併（#1558，main 3ea15aee；`fetch_industry_category`／`fetch_bps_from_finmind`／`fetch_bps` 失敗不入快取＋180 秒退避，回傳值／TTL 不變；O1 c7544721026 PASS）；S2 已合併（#1563，main cccd779e；`get_quarterly_data` 失敗不入快取 TTL_3DAY＋退避）、S3 在途（#1564，月營收＋外層 `fetch_revenue`／`fetch_quarterly`；現況以 LIVE `gh api` 為準）；O1 SHOULD＝`cooldown.success()` 須有測試守，NIT＝跨緒自動化測試與「解析類例外亦當抓取失敗」註記，均留 S2／S3；③已知限制：Yahoo 腿回空不拋（yfinance 吞錯），FinMind 200＋空＋Yahoo 空仍無法與上游真缺資料分開；FinMind SDK 路徑回空無失敗訊號（production 已無 SDK，`requirements.txt` L84-86）；④G1 QA c7535583173 NIT：`PRICE_FETCH_FAILED_ATTR`（值 `price_fetch_failed`）與 `src/data/etf/etf_fetch.py:337` 同名常數（值 `fetch_failed`）同名不同值，目前無檔案同時匯入兩者，日後易混（建議改名或註明）；⑤`_combined_inst_fail_cooldown`（`data_loader.py`）上限 64 鍵，長時間故障且單輪掃描超過 64 檔時最舊鍵被逐出而可再重打（仍受每輪一次限制，屬既有機制限制，不阻擋）。⑥`get_quarterly_data` 金融股路徑呼叫 `get_monthly_revenue`，月營收當下失敗時季報可能以退化營收代理算出並被當成功快取 3 天：O1 於 2026-12-09 獨立重現成立（修前既有；2881 月營收失敗→是否金融股 False／營收取財報值；#1199 外 PR 留言 c7548689121）；修復＝S5 方案 A（僅不快取、值不變）。⑦S4 佇列（O1 2026-12-09 獨立重現 A1–A7）：S4a A2 share_capital→S4b A1 5y cash flow（`fetch_5_years_cash_flow`）→S4c A6 fetch_quarterly_extra→S4d A7 financial_statements→S4e A4 chip／dividends→S4f A3 pbratio（修在 L1）→S4g A5 foreign_flow／etf nav／peer；S5 金融股降級旗標；A3（#1573 已關；DEC-019：消費者僅舊 UI，修法 head 1adace0f 待例外裁示）；S4h 全失敗燈綠＝DEC-019 例外待裁；Legacy `fetch_share_capital` 失敗 0.0 與無資料同值（P1 INFERENCE，影響 Legacy tab_stock 龍頭預警）；foreign 失敗回空時 err「無資料回傳(可能為非交易日區間)」對失敗不誠實（O1，修前即如此）；新聞來源 `data_registry` 未登錄中央社／經濟日報（G1）；本地範式、單 writer B1、O1 驗。Producer＝`data_loader`／FinMind 抓取；Consumer＝個股頁價格腿。財報部分失敗旗標（`fetch_financial_statements` 需傳 `failed=`）未傳者：mcp_server stock_health→PR #1584 修（已合併，main e2297617）；`ai_qa_service.py:358`（僅舊 UI 可達，DEC-019 不動）與 `fin_trend_score.py:289`（僅舊 UI 可達：`section_strategy_conclusion.py:229`、`tab_stock.py:1645`、`tab_stock_grp.py:358`，DEC-019 不動）為具名缺口，缺值經 `_v()` 回 0.0（缺當零；出處 #1199 c7554315184）；非 UI consumer 核證（c7554315184）：①已由 #1584 修、②⑤無影響、③股利路徑 dead、④ETF NV（owner G1）。owner：總管；P3。⑧ S5（#1572 已關，c7580545906）與 S4h（#1576 已關，c7580546590）＝失去必要性（HOLD 語意、非 DONE；出處 DEC-246／c7579959506＋O1 c7548689121）：缺陷仍在 code，consumer 僅已停用舊 UI；恢復條件＝live 新增 `get_quarterly_data`／`fetch_stock_news`／`fetch_macro_news` caller 時重評；branch 保留；其餘 S4a–S4g、新聞來源登錄、③④⑤、`ai_qa_service.py:358`／`fin_trend_score.py:289` 不連帶 |
| **XV-M4** | OPEN | XV-M4：法人 fillna(0) 無旗標，計入20日合計／正買超天數（Missing≠0，DEC-026）（MED）。2026-12-09 consumer 稽核排除：揭露已由 #1539 完成；剩餘＝20 日窗降級語意（資料語意 #2）；owner 客戶；恢復條件＝DH-INST-FILL0 剩餘①裁示（#1199 c7568215860）。 |
| **FUND-REPO-XVIEW-AUDIT** | OPEN | FUND-REPO-XVIEW-AUDIT：姊妹 repo my-Fund-dashboard 的跨頁資料一致性稽核（單一基金 NAV／日期／幣別／級別／來源）本 repo 不涵蓋；交姊妹 repo 主管處理。 |
| **XV-ASOF-HOLIDAY** | OPEN | XV-ASOF-HOLIDAY：price_asof_label.assess_price_freshness 只扣週末不扣國定假日，長假後誤判 stale（PIT／freshness）；P2 待指派。2026-12-09 consumer 稽核排除：新 UI2 不引用 assess_price_freshness（自有 stale_text）；「只扣週末」為 DEC-029／102 明文偏嚴設計，改＝動 freshness SSOT／交易日曆來源；owner AI2／客戶（語意）；G1 僅日曆來源權利；恢復條件＝客戶裁示交易日曆來源（#1199 c7568215860）。NIT（#1596）：`_taipei_today()` 與既有 `_now_tw_date()`（`_TW_TZ`）並存兩個時區來源，待 SSOT 收斂；#1594（push_holdings 極端風險兩腿）／#1596（export_db macro_tw_pmi）基準日已改台北今日。 |
| **XV-ASOF-TTL-2ND-SSOT** | OPEN | XV-ASOF-TTL-2ND-SSOT：「快取約60分鐘」引用 shared/ttls.TTL_1HOUR，與 L1 decorator ttl 為雙來源；P2 低優先。2026-12-09 consumer 稽核排除（B1）：P2 純重構、無缺陷後果；owner AI2；恢復條件＝日後動該檔順手（#1199 c7568940926）。 |
| **P5-Q-INSUFFICIENT-VALUED** | OPEN | NV：insufficient（交易日不足）但 x_yi 有值的產業列是否視為缺值（排最後、⬜）；現行依 x_yi 照排。待客戶日後裁示（DEC-121）；D1 推論已取代待複驗（#1199）。 |
| **FUI-FORWARD-EPS-SOURCE-GATE** | GATE | Forward EPS 資料源不存在，Forward／Scenario 不可呈現；接資料源屬新資料源 Decision Gate（DEC-009／DEC-092 Q5），未送題。 |
| **FUI-TERMINOLOGY** | OPEN | 術語統一表（Regime／Risk Cap／Missing／Freshness／System Action／OneBrain／Strategy／Valuation）落常數並驗收；P2。 |
| **FUI-RC-NUMERIC-GATE** | GATE | Risk Cap 數值啟用／曝險分母／現金與總資產正式來源 Decision Gate（客戶 Q1-6，含兩頁區間顯示是否統一）；裁示前禁發明分母／現金／總資產，Exposure vs Cap 一律 ⬜ 無法判定。未送題。 |
| **NUI2-VF-HARNESS** | OPEN | NV：UI2 專用 Visual Fidelity harness＋measure（四頁含我的、cold／partial／stale／failed 夾具、1440×900／390×844）；R7 改五頁，範圍需對齊；現況（A1 02:03Z，經 AI2 親核）：五頁×六態×390／1440／1280 FAKE 120 筆；Real 19 筆；缺口 G1 不在 CI、G2 無主題、G5 桌機 OneBrain 頁底 HOLD、G6 無像素基準 NV、G7 僅 Chromium（G3 無 320＝S-A 已補量測、G4 Real 夾具未對齊五頁＝S-B 已補五態）。切片：S-A 320＝#1613（main c2ea87ba）、S-B Real 五態＝#1615（main 24fad5eb）、S-C 覆蓋矩陣守衛＝#1611（main e14b8795）均已合併；R2 重複揭露量測＝#1622（已合併，main 1e62d691；UI2-DISCLOSURE-REPEAT-RENDERER 指標：「⬜ 資料日未提供」市場頁 5–6 次、我的 4、標的 2、持有 0、資料頁 2，75 格多印 144；壓到幾次＝產品／Copy Gate，核准人＝GPT（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；Visual Fidelity 獨立 QA 不變）。GPT c7574516879 Q8 已答：不新增像素基準；320 無橫捲、390 起既有 160px 門檻不動；WCAG AA 普通文字 4.5:1／大字與必要非文字 3:1 僅為候選量測，非新增 CI Gate、不新增 job（workflow 仍本人／平台 Gate） |
| **NUI2-LINE-UI-ACTION-CONVERGENCE** | OPEN | LINE 與 UI 改讀同一 canonical action source：登記 10%／20% 警語第二套動作權威、LINE 與 App 位階來源不一致、推播 Risk Cap blocked 不得輸出無限制 Add；收編或退場＝新動作語意須客戶 Gate；現禁改 LINE production；依 Aggregator M-A6。；【併入自 NUI2-LINE-SECOND-BRAIN（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 NUI2-LINE-UI-ACTION-CONVERGENCE：另含 App 端第二套持股比例輸出 check_macro_veto.max_position、market_strategy.exposure_pct、💼④ posture_range（未套 Risk Cap 天花板仲裁）；收編進 System Action 或退場＝新動作語意須客戶 Gate；屬 2026-08-23 已核准功能，不得擅自移除。 |
| **NUI2-ACC-MISSING-STALE-FAILURE** | OPEN | 缺漏／過期／失敗驗收：四態、冷啟動、部分失敗；對齊 R7 §4 五級降級。#1552 已合併 tests-only 現況釘（main 81efe14b；`tests/test_ui2_acc_degrade_matrix.py` 58 passed；src 0 改；D1 c7537234870 PASS）。剩餘：L0–L4 等級（`R7-DEGRADE-L1L2-POPULATION` Gate；`git grep -nE "degrade_level|DegradeLevel" -- src shared app_ui2.py` → 0＝FACT）、持有／我的空狀態四分真資料（Path C／FUI-RC-NUMERIC-GATE）、Visual harness（見 #1552 本文 ④）；FACT-D：panel 已設定個人持股時走 `get_holdings_page_vm`（`src/ui2/shell/app.py`，else 分支，約 L116；#1552 本文寫 :112，以符號名為準），本釘只驗預設路徑 `get_real_page_vm`，前者未涵蓋（真持股 HOLD）。 |
| **NUI2-TARGET-FAKE-ACTION-TEXT-REAUDIT** | OPEN | NV：標的頁「是否需要行動」現為中性文字，真 feed 前須再審來源，不得由 VM 自創；#1308 已改入口 Real，現況待查。 |
| **NUI2-NAV-INITIAL-FOCUS-RING** | OPEN | NV：導覽當前頁載入即帶白色外框，來源未查清（Streamlit 樣式或本 CSS）；外觀問題。P3。修正（#1681）依賴 Streamlit 1.59 react-aria 之 `data-focused`／`data-focus-visible` 屬性（實作細節）；Streamlit 升版須重跑 #1681 真瀏覽器 9 例＋golden（G1 #1681 SHOULD）。 |
| **MKT-RB-EPS-SOURCE** | GATE | 大盤 EPS／forward EPS 資料來源未核准（repo 無此源）；客戶指定前不研究落地，不得自估。DEC-125／DEC-009 新資料源 Gate。 |
| **MKT-RB-BREADTH** | HOLD | 「市場廣度」現有 adl／jingqi 燈，真實漲跌家數為新資料源研究，是否納入趨勢未定。P3。 |
| **MKT-RB-MARGIN** | HOLD | 「融資」作趨勢維度：現有燈門檻失準＋單位混用資料疑義；是否入趨勢未定。P3。 |
| **MKT-RB-YCURVE** | HOLD | 殖利率曲線維度：2Y／利差系列不存在；新資料源 Gate（NSR-US2Y）。P3。 |
| **MKT-RB-REALYIELD** | HOLD | Real Yield 維度：資料源不存在；新資料源 Gate（NSR-TIPS）。P3。 |
| **MKT-RB-CREDIT** | HOLD | Credit Spread 維度：HY OAS 只在 L2 risk_radar（V-RADAR-1），不得擴為趨勢來源；有任務碰到時併處理。P3。 |
| **MKT-RB-NAMING-LEGACY-DIR** | OPEN | fin_snapshot_io 保留舊快取目錄 data_cache/mj_snapshots；涉資料目錄，先判可重建性，不動資料。P3。 |
| **NUI2-CONCLUSION-REAL-FEED** | OPEN | NV：今日結論為 FAKE 示意句，真結論句來源（Legacy page_market regime_clause 一族）須走 real-data canonical mapping；DEC-081 Q2-1 只有句型規則（各判斷並列、缺值明寫、禁「但／因此」）。依賴 REAL-FEED／Aggregator。 |
| **NUI2-TARGET-W4-RED-ON-UNAVAILABLE** | OPEN | NV：W-4 與 Freeze §4.1 在「市場來源 Unavailable」交會；QA 修正已改 context 行一律 Neutral＋文字承載，單組讀法待覆核。P3。 |
| **NUI2-Q21-RISKCAP-MISSING-WORDING** | OPEN | DEC-081 Q2-1「缺值必須明寫」在今日結論是否涵蓋 Risk Cap（目前結論句未複述）；真 feed 批確認，不得把 Risk Cap 缺值省略成中性。P2。 |
| **NUI2-REALFEED-ISSTALE-NONE-RULE** | OPEN | NV：TWII is_stale=None 判 Stale「⚠ 可能已過期」（新鮮度未知不當 OK）；AI 總管內部判準待覆核，客戶或獨立 QA 可推翻。P2。#1273 已沿用 TEXT_STALE_UNKNOWN。 |
| **NUI2-TWII-ALLNAN-CLOSE** | OPEN | TWII 日 K 檔 close 欄全 NaN（`load_twii_close` dropna 後為空、無 `read_status`）歸類紅／灰／另立碼：DEC-241 未涵蓋；GPT 已答（#1199 c7534732819）：合法 schema 但無任何有效觀測與結構／讀取錯誤不同，不另擴紅狀態授權。#1548（main d8239387，tests-only）以合成負控釘選現況：全 NaN close 與合法空表在 L3→UI2 同灰態（`card`／`kbar` 逐鍵相等）、不顯真值（D1 c7536201857，QA-1548-D PASS）；L1 無 `read_status`（全 NaN）與 `empty`（合法空表）的差異＝FACT。「全 NaN 是否屬同一合法空結果、是否另立碼」仍待 GPT（B1 INFERENCE，非結論）；現況維持灰（修改前即如此），`test_all_nan_close_is_unclassified_and_stays_gray_as_before` 只釘現況。Producer＝`load_twii_close`；Consumer＝`market_twii_view_service.py`→UI2 TWII 卡。出處：O1 QA c7530201352 SHOULD-1。owner：GPT／客戶；P2。 |
| **NUI2-REALFEED-FINGERPRINT-SCOPE** | OPEN | A3 no-write 檔案指紋僅涵蓋 repo 工作樹與狀態檔，未涵蓋 ~/.streamlit、/tmp、streamlit 快取；需要時改 sys.addaudithook 全域監看。P3。 |
| **NUI2-LEGACY-DATA-QUALIFICATION** | OPEN | 舊資料欄位資格：逐欄列 producer→canonical→計算→UI2 feed→Digest coverage 的來源、日期/PIT、單位、缺值、算法資格、runtime 與負測；未 live probe 不稱可用。owner ChatGPT 研究→Claude 經 Gate。DEC-143／R7§10。 |
| **NUI2-SHORTAGE-VERIFIED-EVIDENCE** | OPEN | 缺貨有效證據資格：G1 診斷已併 #1083；待客戶 Gate：G2/G3 與 n_ok=1~3 是否進正式百分位、獨立性定義、新鮮度閘、cl_na 區分、研究清單選項、畫面揭露分母與線框、get_ranked_picks 追溯欄。DEC-149/150/153/154、RR1206-CARD-4。 |
| **NUI2-FIN-CHANGE-QUALIFICATION** | OPEN | 財報變化資格：#1068/#1072 已併(is_trend_scorable AND)；待客戶確認 diff_failed 保守判定與月腿有效門檻(TREND_MIN_REVENUE_MONTHS=1 是否提高)；缺值不重配權。DEC-149/150、RR1206-CARD-4。 |
| **NUI2-SOURCE-LIVE-PROBE-AND-FALLBACK** | OPEN | 已核准來源逐項只讀實測：可達性/授權/更新日/欄位/缺值/失敗備援；無憑證不猜、不擅開新 API 或 Research Sheet。owner C1。DEC-143。 |
| **NUI2-EVIDENCE-COVERAGE-PREFLIGHT** | OPEN | OneBrain evidence coverage preflight：required evidence manifest、正反證/失效原因、missing/omissions、Token 分包 partial；有 production caller＋覆蓋測試才可稱完整 Evidence；Digest 是否涵蓋 UI evidence 未驗(DEC-132)；Digest 獨立性守衛（tests/test_ui2_p3_evidence_preservation.py）只是 AST 靜態 import 傳遞閉包，偵測不到動態 import（importlib／__import__）與 PEP 562 barrel 轉發，只證明 Digest 輸入不依賴 UI2 渲染；不得宣稱 OneBrain 可讀完整資料。Digest 守衛已補動態匯入／PEP 562 掃描＝B1 #1642（在途 Draft）；殘餘 getattr／exec／spec_from_file_location 仍未涵蓋。 |
| **NUI2-P3-FULL-TABLE-HIDDEN** | GATE | 🎯 完整 6 欄表／跨季趨勢（L3）：客戶裁示（DEC-132）暫不恢復舊 L3 expander；保留為後續使用者分析能力的設計候選，不是核准功能；資料來源、EPS 口徑、版型待驗證，不自行開工或新增公式；VM 保存不得刪。owner：客戶。 |
| **UI2-DISCLOSURE-REPEAT-RENDERER** | OPEN | 每個 block 重複印同一句 as-of 規則文字的處理，須由 UI2 呈現層（renderer 端）落實單次揭露（原 wf_page_why.js「須由 renderer 端處理」開放事項；warroom_ia_v2.html 已不在 repo）；R7 對應條文由 A1 W-PROD-R7-a 整合客戶 2026-09-14 審稿原話後補指標。A1 #1622（已合併 main 1e62d691，唯讀量測兄弟工具）量測：「⬜ 資料日未提供」市場頁 5–6 次、我的 4、標的 2、持有 0、資料頁 2；75 格 as-of 多印 144；壓到幾次＝產品／Copy Gate；renderer 改法由 GPT 核准（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；Visual Fidelity 獨立 QA 不變。#1622 整條路徑負控 CI 兩條 lane 皆不執行（`pr-check.yml` L151 lane 僅三檔），僅本機 required 實測；納入 lane 需改 workflow＝本人 Gate。NV |
| **C4-D-real** | OPEN | C4-D-real：FinMind 月營收 revenue_year/month 與 date 語意、公告時點需合法 token 真實取樣；probe_finmind_monthrev.yml(#1084)已併未執行，客戶本人點 Run workflow(RR1206-CARD-1)；全市場 STRONG 維持 0、BATCH_SOURCE_MONTH_KEY_VERIFIED=False。DEC-153/154。；probe_finmind_monthrev 守衛為正則(約 6 類繞過)，日後改 yaml 結構白名單；P3 備忘，主任務見 C4-D-real。RR-1206 D1。 |
| **BL-L2007** | OPEN | TWII 2026-11-09 收盤(較 11-06 +4.94% 約 2.7σ)無第二獨立來源，NOT VERIFIED；已標示未改值；補第二來源對帳前不得當已驗。 |
| **BL-L2008** | OPEN | foreign_buy 單位無文件，NOT VERIFIED；確認單位前不得跨欄換算(§4.1)。 |
| **ISSUE1110-D1-US10Y-CALIBER** | OPEN | US10Y 口徑已核：官方 FRED DGS10(標 source、as_of、missing/stale)；adapter／新來源／排程／UI 接線實作未授權，待客戶另行授權。DEC-158①。 |
| **needs-client-authorization** | OPEN | tab_macro 仍顯示 FinMind token 長度(len=…)；移除顯示。P3，需客戶授權。；proxy_helper.get_proxy_config 將例外原文印到 stderr(診斷頁以鎖＋stderr 導向擋住，視窗內他執行緒輸出會被吞)；改只記固定類別即可拿掉導向。P3，需客戶授權。；health_inspector.py proxy 測試訊息(已 scrub)殘留評估。P3，需客戶授權。；診斷探測 api_diagnostic 使用 verify=False(請求語意，D6 範圍外)；評估驗證憑證並測 NAS／自簽 proxy 相容性，須獨立 Gate。P3，需客戶授權。；urllib3 DEBUG 日誌可能帶出 FRED query string；日誌層遮罩或固定層級。P3，需客戶授權。現況 NV。 |
| **EPS-GATE-E0-E6** | GATE | 大盤 EPS 預估 Gate E-0~E-6 待客戶裁示、未啟動；僅准唯讀研究，不新增 EPS 來源/公式/runtime，不得宣稱估值或指數預測已可算。DEC-158⑤。 |
| **G-F1** | GATE | Stage F Gate：G-F1 已裁方案 A(DEC-161)；待客戶：G-F2 headless 持股授權、G-F3 A2 stale 取向、G-F4 Digest v2 B＋M1 schema/compat/PIT、G-F5 production caller 時機(前置 XV-C05、AB4R-WIRE-BUILDER)、G-F6 AUTH/Active Sheet 前置。headless 市場輸入缺口見 DEC-160/161。；G-F1：客戶方向 Gate——是否希望 OneBrain 使用真正可信的市場位階／廣度資訊；若同意僅授權後續來源／PIT／授權可行性研究，不授權 fetcher／cron／Secret／接線；公共資料可否覆蓋四段 Digest 仍 NV。DEC-161 已裁方案 A 不重問。待總管整理成客戶 Decision Gate。 |
| **BL-L2109** | OPEN | tw_pmi 未登記於 CACHE_DATASET_CADENCE，預設 stale；補登記屬正式碼，需另授權；無授權不動。owner 客戶授權後由總管派工。INFERENCE |
| **BL-L2138** | OPEN | Digest 摘要在站內證據被拒用時只寫「規則層未產出可引用依據」，無法區分 stale／fetch_failed（Digest v1 無原因欄）；補欄須 Gate。owner 客戶授權。 |
| **I1140-AI-FUTURE-ASOF** | OPEN | ai_qa_service／ai_structured_summary 對未來日不標過期；AI 路徑實際出現未來日資料時處理。owner 總管。 |
| **I1140-MARGIN-UNIT-MIX** | OPEN | 融資歷史內部單位混用僅驗最新點，缺逐列「資料疑義」旗標（v3 §02、DEC-162）；取用歷史序列／趨勢前須補。owner 總管。 |
| **I1140-SECTOR-DROPPED-PRICE** | OPEN | n_dropped_missing_price=15761 含義已判（P1）：單位是「股票×日」，只涵蓋最近一次抓取的那天；丟棄發生在 sector_flow.py L184-192 的 inner join，條件是沒有有效收盤價；推論（上下界）至少 94% 屬 ticker_sector 母體外（例如權證、ETN）；目前沒有 consumer 顯示這個數字，依 §39 不施工；恢復條件＝出現顯示 coverage 的 consumer，屆時以 industry_map 拆成 in_universe／non_universe；不需新儲存。owner 總管。 |
| **I1140-NAN-MID-WINDOW** | OPEN | 窗口中段 NaN 仍被 L1 dropna 剔除（DEC-077 既有）；客戶要求或實際錯誤才改。owner 客戶。 |
| **I1144-WIRING-GATE** | GATE | UI2 市場資金與籌碼 runtime 接線仍未授權（HANDOFF 具名 Gate）。DG-PIT=B＋X、DG-LIC=A 僅取證路徑（DEC-205，終判 HOLD）、DG-COV=B 僅母體（DEC-215）、DG-SCOPE 未裁；TWSE／TPEx 見 DEC-238。owner 客戶。；【併入自 DEC176-GATE-SHEET-CUSTOMER（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】原狀態 OPEN（本列非 Gate 義務；目標列 I1144-WIRING-GATE 之 Gate 不適用於本條）：併入 I1144-WIRING-GATE：仍未答＝DG-SCOPE、I1144-WIRING-GATE、DG-COV 最低 coverage 門檻（DEC-215 明文仍待裁示）、DG-LIC 最終授權判斷；日後由 AI2 依 R6 重寫決策單且只問未答子項；已答（DG-PIT=B＋X、DG-LIC=A 僅取證、DG-COV=B 僅母體）不重問，不得讀成 Gate 已解。 |
| **CAPFLOW-WF-APPROVAL-REPLACE** | OPEN | P1：客戶核准（#1199 c7514147633；DEC-239，已登記；`docs/vnext/NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11.md` 已於 #1513 就地取代為「部分核准」）：G-1 區塊名稱與說明、G-3 B 方案（固定排序完整列出、不截斷、不推薦排名、不新增摘要聚合；板塊金額為既有衍生估算，不稱來源直接淨額）、G-5「資料未取得」、G-10 三大法人合計口徑與僅外資區分、OneBrain 沿既核 R7 §2／A2 頁底（G-11 非本次新核，僅不重問）。G-2／G-4／G-6／G-7／G-8 沿 DEC-164（#1140，2026-11-11）原裁示不變更（重跑 `git grep -n "^### DEC-164" -- docs/DECISIONS.md`）；DEC-164 的 G-1 位置、G-3、G-5 由 DEC-239 取代對應項；線框其餘呈現規格仍含 Dark-only、手機四格／頂部導覽，與 R7 §2 不一致，見 `WF-R7-READ-BEFORE-IMPL`。G-9 正式接線施工未授權，被資料權利 HOLD 擋住：`DEC179-DPE3-TERMS-CONFIRM`、`DGLIC-PER-DATASET-MATRIX`、`RIGHTS-PUSH-FINMIND`（外資／融資現為 FinMind 快取，現行授權索引＝DEC-238〔逐集待核，非自動接線授權〕；DEC-231 為歷史）。FACT：融資 `src/services/margin_fact_service.py::get_margin_fact`、板塊 `src/services/sector_flow_fact_service.py::get_sector_flow_fact` 已存在、0 production caller（`git grep -n "get_margin_fact\|get_sector_flow_fact" -- src app.py shared | grep -v "margin_fact_service.py\|sector_flow_fact_service.py"` 0 命中）；外資（僅外資）無 fact service，須新 L3 讀取端並揭露 foreign_buy 口徑隨時點變動；接線須同步改寫各自守衛為「只准指定 feed」，不得刪守衛，且 `views/market.py` 渲染順序須調整為本區塊在頁底 OneBrain 槽之前。來源：AI2 c7513605639／c7513705945。不是 FinMind／MacroMicro 權利、新資料來源、四軸 producer、門檻、部署或任何 HOLD 的解鎖。owner 客戶／GPT。 |
| **DEC174-N1-STALE-THRESHOLD** | OPEN | 市場籌碼新鮮度閾值三種（板塊 4／融資 7／外資 10 日曆日）且未接 shared/freshness_policy.py 交易日 SSOT；RR-1206 判 R2 內部技術拍板；接線前不動。owner 總管。 |
| **DEC175-UI2-DATA-DUAL** | OPEN | UI2 五頁×現有資料層契約（來源、as_of、PIT、coverage、stale、五態、L3）雙軌對齊；#1169 複驗已產出但是否結案待判定；現行目標以 R7 為準。owner 總管。NV |
| **DEC177-VIEWPORT-EVIDENCE-REGEN** | OPEN | 改 src/ui2、app_ui2.py 或 measure_viewport.py 會使 4 份 viewport 證據過期（source_hash 守衛），須在真瀏覽器重跑；沙箱可否重生 NV；有 UI 批時處理。owner 總管。NV |
| **DEC179-DPE3-TERMS-CONFIRM** | HOLD | DEC179-DPE3-TERMS-CONFIRM／DG-LIC：外部資料來源條款逐源取證未完，DG-LIC 維持 HOLD；FinMind、Yahoo 官方頁均載不得再散布（DEC-183），客戶自行承擔風險不等於取得授權；TWSE／TPEx 官方 OpenAPI 專案層授權延伸之現行權威＝DEC-238（僅 openapi，限逐項核實之資料集；DEC-231 為歷史，11672／11755 為其原授權範圍），其餘來源（融資、三大法人、板塊、MOPS）延伸待 RR1206-CARD-6。G1 公開資料權利稽核事實（#1199 c7551795483；全部＝來源再散布證據 NV，處置待 GPT／客戶，DG-LIC HOLD 不降）：repo public；`export_db.yml` 每日 21:00 UTC force-push `stock.db` 到公開分支 `data`；`update_forward_test`／`update_fundamentals` 直推 main；main 已追蹤 `industry_raw.json`、`twii_ohlcv.parquet`、`finmind_*`、fundamentals parquet；已 disabled 但仍存在的 `auto/*` 分支；未處置、未停任何排程、未刪檔。owner 客戶／GPT；非授權。KEEP（P1 判定；#1199 c7054889840，2026-11-21）：TWII 替代行情來源 NO QUALIFIED SOURCE（公開 repo 用途）——TEJ Y9999、FinMind、Yahoo 之授權／留存／PIT 皆 NOT VERIFIED；唯一下一 Gate＝客戶是否選「僅私人、TEJ Y9999」作授權範圍核對。c7572586166 Q21 待本人裁：export_db 每日公開再散布 FinMind／Yahoo 衍生表（含 update_forward_test 同型路徑）；AI2 推薦 (a′)＝暫停公開發布並以 excluded_rights 明示；AI2 不停排程、不改 workflow／保護規則；補證（P1／G1）：stock.db 十一張表無一可標「已取得」，stock_technical 實跑走 Yahoo 還原 K；程式若從清單刪表不會 Fail-Loud（source_health 只迭代 result），選 (a)／(b) 皆需同 PR 新增 excluded_rights 狀態；data 分支舊 commit 是否被下游持有 NV；下游他 repo 影響面 NV；未核再散布不得稱合規（GPT c7581270667 §5）；【併入自 I1144-LIC-THREE-QUESTIONS（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】原狀態 OPEN（非 Gate）：併入 DEC179-DPE3-TERMS-CONFIRM：DG-LIC 終判需客戶／法務回答三問——(1)本專案是否商業；(2)是否公開對外；(3)公開 repo 保留個股級來源列是否可接受。未答前維持 HOLD，不推論已授權。公開資料稽核事實見 `DEC179-DPE3-TERMS-CONFIRM`（c7551795483）；建議（非裁示）：三問未答前不新增排程資料進公開 repo；是否暫停 `export_db`／`data` 分支公開與直推待 GPT／客戶裁。export_db 公開再散布處置見 c7572586166 Q21（待本人）。 |
| **DEC181-TWII-PIT-VOLUME-BACKFILL-OBS** | OPEN | DEC181-TWII-PIT-VOLUME-BACKFILL-OBS：twii_ohlcv 11-10 volume 先空後補而 fetched_at 不變，fetched_at 非列內各欄定稿時間（provenance／PIT 缺口）；P3 被動觀察，無觸發不動，S0 檢查時順帶記錄。 |
| **RUN-RETENTION-30D-HOLD** | HOLD | RUN-RETENTION-30D-HOLD：Actions Run 一般保留近 30 天、重要 CI／PIT／Risk Cap／安全證據例外保留；不自動改全域 retention；任何不可逆刪除須逐批客戶核准。一般保留原則不變；批次刪除核准（Q24，待本人）見 HIST-CLEANUP-RUNS。 |
| **DGLIC-PER-DATASET-MATRIX** | HOLD | DGLIC-PER-DATASET-MATRIX／DG-LIC：twii_ohlcv、finmind_inst、finmind_margin、tw_pmi.json 已公開於 main，無一檔有逐字明示允許；缺 Yahoo ToS／書面許可、FinMind 對來源機關歸屬書面答覆與機關授權；data.gov.tw 6100：授權欄已由 G 單組讀頁（c7417571485，FACT＝政府資料開放授權條款-第1版）、自動取得判定＝條件式（偏允許）＋NV（c7427050890，國發會／ws.ndc.gov.tw 機關條款原文未讀）、tw_pmi.parquet 逐列來源未證（HOLD）、獨立複驗缺；DG-LIC 維持 HOLD，最終授權判斷客戶／GPT。；NV：併入 DGLIC-PER-DATASET-MATRIX：其餘已公開 data_cache（sector_flow、fundamentals、finmind_m1m2、tw_pmi.parquet、forward_test）條款未查＝NV；repo 公開性：2026-12-09 G1 以 GitHub API 實讀 visibility=public（private=false）。 |
| **DGPIT-LAYERED-GAPS** | HOLD | DGPIT-LAYERED-GAPS／DG-PIT：五檔皆無 published_at、fetched_at 語意不一致、無 vintage；DG-PIT 已決 B＋X 僅限定射程（DEC-205），仍缺官方發布時刻、published_at 欄位契約、交易日曆；缺 published_at 者不得用於歷史回測／趨勢／跨日比較。；【併入自 BL-L2808（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】原狀態 OPEN（非 Gate）：併入 DGPIT-LAYERED-GAPS：畫面驗收＝as_of＝日K末根日期＝來源檔 date 最大值；UI2 不得以 metadata.updated_at／fetched_at／cached_at 當資料日；無 published_at 不得出現「官方公布／已公布」；fetched_at 僅為發布時間上界，不可單獨宣稱「最新」；多顯示抓取時間須先出線框（DG-PIT 決策3方案A）。 |
| **PROVENANCE-DISPATCH-PROMPT-1** | OPEN | PROVENANCE-DISPATCH-PROMPT-1：DEC-183 及更早以「客戶逐字」標示之訊息是否含 ChatGPT 擬稿派工提示語、各 DEC 來源類別是否需更正；P3，不列阻塞，客戶要求時另批（只改 fence 外標籤）。 |
| **BL-L2845** | OPEN | PR #1196 已合併（結論列補非 OK 狀態 chip）。殘留觀察：field_row_html 不顯示資料日（C2），是否算「新增視覺元件」須客戶或總管確認（UI 草稿先行），確認前不動。 |
| **BL-L2919** | OPEN | 「全市場」宣稱仍未動之來源：shared/margin_schema.py:55、macro_helpers.py:1966、leading_indicators.py:949、ARCHITECTURE.md:1281；DATASTATION／finmind provenance 衝突仍 OPEN。融資接線批或該來源被動到時處理，不是接線核准。 |
| **BL-L2955** | OPEN | ETF-DIAG-ASOF-1：etf_single_data 的 aum／expense／beta 為純數值無來源日期，值存在即顯示🟢今天；實際新鮮度未知，未證實有錯誤反例。要處理須先在 L1 fetcher 帶 as_of（動 Schema／資料源，須 GPT 簽核）；觸發＝有實際回報或 GPT 派工。P3 |
| **BL-L3000** | HOLD | NUI2-TARGET-LOOKUP-VISUAL-PROTOTYPE V2：離線原型 Draft PR 待使用者最終 Visual 確認，不得合併進正式 New UI2；正式接線三 Gate（個股權利／PIT／Schema → L3 lookup service contract → OneBrain）仍 HOLD 未授權。NV：Draft PR 現況未重查 |
| **BL-L3013** | OPEN | LOOKUP-MVP-FIELD-VERIFY：欄位／單位／年度累計 vs 當季／出表日期語意／最新季與修訂紀錄之驗證。owner P1（B1 協助；Work 交接 c7581270667 15:56Z）。進度（出處＝【P1 BL-L3013／L3014 對帳證據（16:40Z 回報原文摘錄，AI2 轉錄）】（工作池 c7568940926））：P1 離線對本地 data_cache/fundamentals 12 檔（約 14k 列）核得——單位：損益／資產欄＝千元、eps＝元；累計口徑：損益欄為年初至今累計；資產負債恆等式偏差>1 者 0 列；異常 revenue≤0 共 15 列、gross_profit>revenue 共 2 列（屬 docstring 限制(3)(5)）。出表日期語意與最新季／修訂紀錄之餘項仍待。 |
| **BL-L3014** | OPEN | LOOKUP-MVP-DGPIT-QUARTERLY：季度別 PIT／修訂語意具名審核。owner B1 取證＋P1 語意（Work 交接 c7581270667 15:56Z）。結論（出處＝【P1 BL-L3013／L3014 對帳證據（16:40Z 回報原文摘錄，AI2 轉錄）】（工作池 c7568940926））：本地 MOPS 季快照之 PIT 無法證明——114Q1–Q4 四季全在 2026-07-05 02:13–02:33Z 一次回補抓取（fetched_at＝回補取得時間、非發布時間）、無公告日欄、無 vintage／revision 序號、同季重跑冪等覆蓋舊值不留故修訂不可追溯；僅可作當前快照，不得用於歷史回測或「當時可得」主張。與 BL-L3018 併案處理（兩 ID 保留）；fetched_at／補抓日升為欄位屬 Schema 變更，須 GPT 簽核，本列不動。 |
| **BL-L3018** | OPEN | LOOKUP-MVP-LOCAL-MOPS-RIGHTS（工程面）：本地 MOPS 季快照 data_cache/fundamentals 被無公告日、累計口徑、Schema、G2F 阻擋；權利面併 LOOKUP-MVP-DGLIC-EVIDENCE。與 BL-L3014（PIT 結論）併案，兩 ID 保留。Decision Gate。 |
| **BL-L3034** | OPEN | UI2-GAP-G7：契約收緊——ok=True 且 as_of=None 目前被接受（卡片 OK 無資料日），是否禁止此組合待裁示。 |
| **UI2-RESID-NAN-DUP-NAT-GATE** | OPEN | UI2-RESID-NAN-DUP-NAT-GATE：NaN＋重複混合列（L3 見 dropna 後序列，根治需 L3 看原始 index，涉 L1 邊界）與 NaT 旗標漏 Gate，日 K／台股契約可能漏檢；待 Decision Gate，先出精確範圍與負例，未施工，不得宣稱已修。 |
| **UI2-DATA-ITEMS-POSITION-1** | OPEN | UI2-DATA-ITEMS-POSITION-1：🗂「各項明細」位於「資料來源與連線」之後，手機 y≈1305 離首屏 1.65 屏，使用者不易發現；調位置屬版面異動，須線框草稿＋核准人拍板（依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人），不得以小改夾帶。 |
| **UI2-DATA-ITEMS-REGIME-LOADED-WORDING** | OPEN | UI2-DATA-ITEMS-REGIME-LOADED-WORDING：位階已載入時明細顯示「資料未備／資料日未提供」，易被誤讀為沒有資料（位階契約無 as_of，屬 item_state_of_spec S_MISSING 歸類）；是否調整歸類或措辭待 Data／客戶評估，新字串需文案 Gate，不得補造日期。 |
| **BL-L3104** | OPEN | C-OB-UI-FAKE-A1 殘留三決策點（OK 態承載 ⬜ 句、第二個新字串、示意聲明視覺醒目度）待評估不施工；OB-1-D3 與 stale／fetch_failed 摘要未區分缺口仍 OPEN／Gate-needed（若展示須明示摘要未區分過期與尚無輸入）。 |
| **OB-ASSEMBLER-FULL-INPUT-INVARIANT** | OPEN | OB-ASSEMBLER-FULL-INPUT-INVARIANT：assemble_digest 無法偵測輸入是否被截斷（Top-3 回灌後 coverage 變 complete）；未來 headless evidence builder 必須使用完整 eligible input，不得由 UI Top-N 反推。驗收準則候選 I1–I7（G1＝I1／I2／I4 invalid／unkeyed 預濾，G2＝I3／I5／I7 涉 schema／簽章，I6 未決；對稱截斷與雙通道預濾反例皆擋不住），附錄：union_parquet_by_date 不保存 vintage、不能宣稱滿足 PIT。隨 Stage F／P1R-DIGEST-HEADLESS-ASSEMBLY 設計，任何 production caller 前必須先有；I3／I5／I6／I7 須客戶 Gate。 |
| **BL-L3154** | OPEN | 彙整未解：SA 0050→50 與靜默空集合（D-1／D-2）、統一可評分資格判準、G-X1 Q2 延後；餘 #1237／#1107／DG-LIC／DG-PIT／OneBrain／Stage F／Digest v2／G-F2／私人 Sheet 見各主條。owner C1。 |
| **BL-L3187** | HOLD | 標的頁 P2 行情顯示：A1 五項已核准（過期⚠chip 7 日、價格 0.005～1,000,000、過期底色沿用、抓取時間次要列）；A2／A3／A4 未核；資料接線待 I1144-WIRING-GATE；真瀏覽器提交互動 NOT VERIFIED。owner B。 |
| **BL-L3214** | OPEN | UI2-P1-FOLLOWUP：#1280 QA Nit 可選項（detail div 置於 span 內、字級 ~0.3px、README base SHA 過期）；皆可選、未啟動。owner B。 |
| **UI2-INLINE-EVIDENCE-BLK-1-7** | OPEN | 行內證據／反證 BLK-1～7（Real 無證據欄位、Digest v1 無反證、新文案／D7／C3 未裁、位階無資料日、首屏 109.0／160 餘裕、「預設展開」vs Contract §3）待客戶裁示，新文案須 Copy／Contract Gate。 |
| **STK-TWSE-OPENAPI-AUTO-BUILD** | OPEN | STK-TWSE-OPENAPI-AUTO-BUILD：PR1 #1342、PR2 #1346 已合併；合併 workflow（`merge_official_twse_data_pr.yml:47`）`MERGE_LIVE:'false'`（一律 dry-run）；取數 workflow `publish_official_twse_daily.yml` 的 schedule 觸發為真跑（`:82` DRY_RUN＝schedule 時 'false'、`:85-86` 空 ARGS、`:9` 註解），只是 helper 判定 not_yet_published、未打 API（B1 核對，程式行號 B1 實讀）。flip 前置兩段（O1 c7609994339）：①發布 workflow 的 schedule run 實際 attempted=True 並開出資料 PR（迄今 4 次 run 皆 no-op＝NV，B1 c7609962908）；②合併 workflow 對該資料 PR 以 MERGE_LIVE=false 跑 dry-run 成功；兩段證據齊備後→1 行 flip PR（須同改守衛測試；flip 判斷屬 O1／本人）。異常：合併 workflow（id 442713677）runs 總數 0；D1 唯讀診斷 c7610057055：名稱、types、branches、檔案在 default branch 的時間皆符合，repo 層 event=workflow_run 亦為 0，判定為事件未派發，成因在檔案外（Actions 設定 API 403，無法讀），候選 diff 無；S08 本人 2026-12-11 具名核准方案 B（DEC-252）：一次合法手動取數，由本人於原 Actions 入口、台北交易日 17:30 後且原已核發布條件具備時執行，僅 DEC-231 兩端點各至多 1 GET、原帳本／去重／資料日／權利守衛；先查 Actions General；禁止變更 workflow、額外補抓、自動合併，MERGE_LIVE=false；資料 PR 與發布另核；未證當日發布不猜不取；現為待本人親自操作。catch_up 資料契約（Q35＝GPT c7581270667【12/11 Q35與平台請示收口】採 (i)）：不擴成 N 營業日自動回補，已漏營業日如實列「資料未備／缺口」；目標日只取最近一個依台北時區、已核官方營業曆與發布條件可證應發布之營業日，休市／發布／帳本狀態未證則不猜不取；維持每 producer 每日最多 1 GET、日期與來源身分、帳本 fail-closed、原權利、不重複入庫；歷史補數另案（B1 先列缺口、合法來源、請求預算、去重、對帳、回滾，未核前不真取不改 workflow）；承接 B1 修營業曆條件，QA 為 O1／G1／D1，workflow 接線仍屬本人 Gate（c7603745451 G 項）。owner B1→O1；DEC-231（歷史）／DEC-238（現行權威）。 |
| **STK-TWSE-CRON-DELAY-PLAN** | OPEN | P2（非緊急）：`publish_official_twse_daily`（workflow id 442579800，cron `23 9 * * 1-5`）至 2026-12-10 共 4 次 run（47940297504／48165421568／48437762250／48700616575，皆 schedule／success／no-op／attempted=False；B1 c7609962908）；首次 47940297504（2026-12-07T23:02:20Z，success，無變更 no-op：log L625／L626 `status=not_yet_published taipei_day=2026-12-08 attempted=False wrote_cache=False`、L642「無實質變更…不開 PR」，非 fail-closed）；12-07 UTC 09:23 的排程 run 不存在、12-08 UTC 09:23 後至 12:11Z 仍無 run、`auto/data-official*` 分支與官方 TWSE 資料 PR 皆無（FACT，B1 留言 #1199 c7513724627、c7516347555；2026-12-08T12:11Z 時點快照＝runs 仍 1 筆，其後增至 4 次，見上）。成因＝GitHub 排程延遲跨台北午夜（B1 實測，當日 UTC 09:23 排程：12-07→23:02〔約 13.6h〕、12-08→21:27〔約 12.1h〕、12-09→次日 00:13〔約 14.8h〕、12-10→次日 02:45〔約 17.4h〕；延遲不固定，12-09／12-10 延到次日；目前是延遲、不是略過，原「延遲或略過」之略過未見證據）：目標日機制＝FACT（4 次 log 的 taipei_day 皆等於執行日，且皆在台北 05:27–10:45 尚未發布；程式行號沿用原文、B1 未重驗）：目標日以「執行當下」的台北日期算（`src/services/official_twse_cache_producer.py` 第 172～175 行、第 225～230 行；`official_twse_mi5mins_cache_producer.py` 第 278～283 行），故延遲跨日會漏抓前一交易日。影響面（INFERENCE，`git grep -n "official_twse_cache\|data_cache/official" -- src app.py shared` 僅見 producer／store／fact service；`src/services/official_market_day_service.py` 第 8、12、43 行寫明每次重驗、無快取、不寫快取檔）：官方 TWSE 快取目前無 UI 消費者，漏抓對現行畫面零影響。補抓方案 A 的風險（FACT，B1）：DEC-238 逐資料集條件「每日每資料集最多一次」（`grep -n "每日每資料集最多一次" docs/DECISIONS.md`）、帳本 `clock_regressed` 閘門（兩個 producer 各自的 `STATUS_CLOCK_REGRESSED`）；官方回傳形狀 repo 內無實樣＝NV。處置＝待讀取層接線時一併設計，不送裁示、不改 workflow、不 dispatch、不補寫資料。5 項 check／mergeable_state／fail-closed 原因無可讀＝`RR1206-PORT-1313` NV。重跑：`gh api repos/linchen-20200325/my-stock-dashboard/actions/workflows/442579800/runs`、`gh api repos/linchen-20200325/my-stock-dashboard/actions/jobs/147051745465/logs`。owner B1。 |
| **BL-L3252** | OPEN | #1311 M5 台灣 PMI 接入 UI2 資料頁（open）：Ready／merge 僅受權利缺口 HOLD（6100 自動取用條款一頁證據，G）；資料月 2026-10 於 2026-12-09 起轉過期，刷新 cron disabled；資料快照時效過期≠接入義務失效：權利未證、刷新停用，舊草稿不 READY，保留資料缺口與恢復點（GPT c7581270667 03:39Z）。owner B／G。Q40 現況／目標分欄：現況＝A 管線（代理、停在 2026-10 metadata）；目標＝B 官方嚴格解析（單一切換）；兩者同一資料集，不同時顯示競爭正式值。現況（2026-12-10 唯讀核對）：#1311 open Draft、mergeable_state=dirty（落後 main）；權利缺口未解，維持；不列關閉候選 |
| **PMI-COPY-CACHE-HINT** | OPEN | PMI 列是否加「快取、非即時」：AI2 裁定非必修、不改畫面；加字屬 Copy 變更須走 Copy Gate（核准人＝GPT（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人））；總管推薦不加。 |
| **BL-L3293** | GATE | 客戶保留項彙整：公開 Copy、正式 LINE、付費 AI／Provider／production caller、FinMind／Yahoo 衍生值公開顯示與保存、export_db.yml、官方 CSV 取得、真持股／OAuth／Sheet／Secrets；皆須客戶或 GPT 裁示後才動。export_db 公開再散布處置見 c7572586166 Q21（待本人；全文見 DEC179-DPE3-TERMS-CONFIRM 列）。 |
| **BL-L3310** | OPEN | R6 未定項（短中長視窗、新鮮度門檻與覆蓋口徑、刷新／通知／預測驗證、全站監控覆蓋清單、手機五格、色票對比、頁底字數上限、四 Lens 對應等）；D1 NV：Cloud runtime 資料日、TWII 7／板塊 4 曆日核准溯源、公司數分母、tab_stock 診斷牆。R7 §10 已承接部分，餘 NV。；【併入自 BL-L3289（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：併入 BL-L3310：資料頁驗收不得以「已接線」代「有值」；各來源分別解阻（R6 M5 保留義務）；NV R7 四軸是否已含。 |
| **BL-L3333** | OPEN | O1-1317-NB-4：NMI 無值域（0／-999 照原值）、跳月不偵測、來源白名單接受路徑形字串、PR 描述 NV 句宜首行；非阻擋，觸發＝有任務碰該 reader。 |
| **BL-L3335** | OPEN | #1317 NV 沿用：reader is_stale 未實作（UI 接線前必補）；值域 [30,70] vs update_macro_history [20,80]（見 DATACONTRACT-PMI-RANGE）；PMI 取得權利見 STK-6100-ACQ-NV；merge commit SSH 簽章未驗。 |
| **BL-L3349** | OPEN | NV 沿用：#1318／#1324 notice class 改名理由、UI2 接線後 is_stale 實際消費端、合成輸入（無已提交官方 FMTQIK 快取）、review threads、/protection 完整設定 403；#1320／#1323 SSH 簽章、Windows 可攜性、Slow 8 skipped 歸因、毫秒精度。由 O1 可查者順手標註。 |
| **SG10-REGIME-ASOF** | HOLD | SG10-REGIME-ASOF：位階無真實資料日維持 D＋F4（不造 as_of、首屏維持 Level 0 誠實 ⬜、不擴 RegimeFact）；重開條件＝位階首次具真實值且兩個另案 Gate（廣度真實來源／BREADTH_PROXY_SCORING_ENABLED；UI2 headless 位階來源）全解除，重開時以現況重量 S5／S8 檔數（O1-1322-NB-1）。 |
| **GOV-B3-D5** | OPEN | 待客戶或獨立稽核確認（未確認前不得寫成經核准；PROJECT_RULES 38.8 只留指向本條一句）：①38.8 判定 1（三層 vs 七層 rollup）、判定 2（EX-PASSTHRU-1 收窄與三條排除）、判定 8（41·8.4 step 4 與「嚴禁選擇題」並存；撤銷條件見判定 8）——承重判定，推導未經客戶明示；②38.8 F 判定全部（含 3–7）單組產出，未經第二組獨立複驗；③兩個總經 Tab 是否真重複（41·8.3）NV；④根目錄 `ARCHIVED_FEATURES.md` 與 `docs/ARCHIVED_FEATURES.md` 同 v3 §01-2「已自稱 Archive 的過期檔案」之關係（`GOV-B3-D4`）未查證，GC 不得據此動工；⑤原 31.2 補註 DEC-140 未來批次效力與 ChatGPT 保留「文件草稿」兩點為撰寫組推論，待使用者確認（原文已自 PROJECT_RULES 移出）。舊稱謂（第 22／33 節、35.2／35.3 等已刪節）一律依 PROJECT_RULES 38.7 對照表換讀。owner：客戶／獨立稽核。 |
| **BL-L3472** | OPEN | FinMind 探針 workflow 日後守衛改 yaml 結構白名單（P3 備忘）；餘併 C4-D-real 主條。 |
| **RR1206-CARD-1** | GATE | RR1206-CARD-1：客戶本人於 GitHub Actions 對 probe_finmind_monthrev.yml 點一次 Run workflow（AI 被 403，R4，不重試不規避）；涵蓋 C4-D-real；真要取 FinMind 月營收樣本時才提。 |
| **RR1206-CARD-4** | GATE | RR1206-CARD-4：投資邏輯（缺貨資格、diff_failed、月腿門檻、G2／G3、比例 Action）；要動排名／評級公式前才出，僅含未答子項（新資料來源與缺貨資格門檻 DEC-154）；涵蓋 DH-REVENUE-ZERO／DH-SCORE-NEUTRAL50／NUI2-SHORTAGE-VERIFIED-EVIDENCE／NUI2-FIN-CHANGE-QUALIFICATION／FUI-PROPORTIONAL-ACTION-RULES。 |
| **RR1206-CARD-6** | OPEN | 資料授權延伸：客戶已回覆方案 B（DEC-238）——TWSE／TPEx 官方 OpenAPI 專案層授權延伸，限條款逐項核實之資料；8 項所需其他資料集（融資、三大法人、個股日價、板塊；含 MOPS）逐項核實與等價資料集有無 NV，歸 DG-LIC 逐資料集矩陣（`DGLIC-PER-DATASET-MATRIX`）。 |
| **RR1206-PORT-1313** | HOLD | RR1206-PORT-1313：不直接合併 #1313（會令 11672／11755 兩套取數）；取數層由 DEC-231 每日快取取代，移植對帳邏輯、raw_text、VM／文案、UI 第二行，另加 L1 11755 reader；前置＝首跑與 dry-run 證據通過；移植 PR 走 O1＋同 head CI；#1313 維持 HOLD 作參考，刪分支另需授權。owner B1。現況（2026-12-10 唯讀核對）：#1313 open Draft、dirty；#1307 已標 superseded、平台拒關；差額由 main 現存 official_market_day_service／twse_market_day／DEC-231 承接（逐義務對等 NV）；#1313 作移植參考保留，不因關 PR 流失未結義務；移植時併補 O1-1313-NB-1（見該列，O1 c7609301586） |
| **RR1206-COVERAGE-SPLIT** | OPEN | RR1206-COVERAGE-SPLIT：n_dropped_missing_price 為（股票×日）列計數、只涵蓋最近一次抓取的那天；丟棄＝sector_flow.py L184-192 inner join（無有效收盤價）；推論（上下界）至少 94% 屬 ticker_sector 母體外（權證、ETN 等）、與真缺價混在 coverage（P1）；目前無 consumer 顯示，依 §39 不施工；恢復條件＝出現顯示 coverage 的 consumer，屆時以 industry_map 拆成 in_universe／non_universe 兩計數、健康中心顯示「真缺價」；不改公式／門檻／權重。owner B1，排在 PORT-1313 後。 |
| **DATACONTRACT-MARGIN-CHAIN-ORDER** | OPEN | DATACONTRACT-MARGIN-CHAIN-ORDER：融資備援鏈 production 權威＝fetch_margin_balance（FinMind→TWSE MI_MARGN→HiStock→Goodinfo→Yahoo→鉅亨，無 as_of／is_stale）；data_config.PRIORITY 為死設定；PROJECT_RULES 40·§2.1 已改指 fetch_margin_balance（L1608）；刪 PRIORITY 延後；改鏈順序或來源屬 Decision Gate。 |
| **DATA-REGISTRY-AUTHORITY-FIELDS** | OPEN | `src/data/core/data_registry.py` 缺權利、權威儲存位置、單位／幣別／觀測期間、歷史深度、保存期限五欄（#1199 c7572755395 §6.2 的資料權威定義要求）；不改 schema，待 R7-S10-SOURCE-DENOM 與 GPT 裁示欄位落點。另 E5：`scratchpad/vix_honesty.md` 被 git 追蹤（a34d380b，唯一引用在 archive HANDOFF_HISTORY），列第五級（非必要歷史整理）候選，**不處置**。GPT c7574516879 Q5(f)：registry 依實際來源標示、不假標官方（與 R7-S10-SOURCE-DENOM NV-D1 同源）。owner AI2→GPT。 |
| **R2-FOURAXIS-AXIS4-FULL** | OPEN | R2-FOURAXIS-AXIS4-FULL（P2 Deferred）：四軸④現有段落使用狀態診斷（`used=True` 且 `withheld_reason=None`；**非**正式分析完整度）；正式必要證據母集、應讀／已讀／未讀／拒收、批次、反證、版本期限及正式 producer 尚待核，正式第四軸維持無法判定；恢復條件＝資料層能依原 Gate 提供獨立應分析合格證據母集及實際分析證據。依據：GPT #1199 c7519011302。 |
| **RIGHTS-TWSTHR-CHIP** | OPEN | RIGHTS-TWSTHR-CHIP（P1）：集保／籌碼集中度現爬第三方 norway.twsthr.info，權利未登錄、站台條款 NV；官方 OGDL 11452 不涵蓋；續用需權利證據或換官方來源（換來源 Gate）；owner GPT。 |
| **RIGHTS-PUSH-GOODINFO** | OPEN | RIGHTS-PUSH：goodinfo.tw（ETF 淨值／融資／財報備援）——無條款原文，舊 UI／VW 可達，UI2 無；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-STOCKFEEL** | OPEN | RIGHTS-PUSH：stockfeel.com.tw（PMI 賽跑源）——無證據；是否在 UI2 實際路徑 NV；另涵蓋 `macro_snapshot.fetch_ndc_block` 的 StockFeel 層（main 既有；#1518 未新增、未擴大，依 AI2 裁定、G1 留言 c7518946150；權利仍 HOLD／無證據，不施工）；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **MACROMICRO-WORDING-GUARD-SCOPE** | OPEN | P3（G1 NIT，#1525 留言 c7525037278；#1525 本體已完成，見完成索引 `MACROMICRO-WORDING-GUARD-TABEDU`）：(a) `tests/test_w_macromicro_failclosed.py::_WORDING_FILES` 為手列 9 個非測試檔，建議改掃 `src／shared／scripts` 全樹 `*.py`，避免日後新增檔漏網（G1 已把同一 AST 掃描跑過全樹＝0 命中）；(b) docstring 豁免僅限各 Module／FunctionDef／ClassDef 的第一條 docstring，若日後某模組以 `st.markdown(__doc__)` 顯示 docstring 會漏網，現行 9 檔無此用法。原文以 c7525037278 為準。不施工。Producer＝#1525 字樣守衛 `_WORDING_FILES`；Consumer＝RIGHTS-PUSH-MACROMICRO 後續字樣回流防護。owner B1。 |
| **RIGHTS-PUSH-MACROMICRO** | OPEN | RIGHTS-PUSH：macromicro.me——無權利證據。取數路徑已於 #1518（main f5df0fa8；G1 PASS #1518 留言 c7518946150；前則 c7518932512 為 CONDITIONAL）移出全站：`src/data/macro/macro_snapshot.py::fetch_ndc_block` 刪方案 B（MacroMicro 末層）、`src/data/macro/macro_core.py::fetch_ism_pmi` 刪方案 3，fail-closed（缺值不補 0、不以舊值頂替）；`data_registry.py` 原 NDC（MacroMicro）登錄列就地換成「NDC 景氣燈號（官方 data.gov.tw 6099）」（列數維持）。重跑：`git grep -n -i macromicro -- src shared scripts app.py app_ui2.py .github`（餘註解／說明字樣，無取數）；`git grep -n -i macromicro -- data_cache`＝0（`git ls-tree -r --name-only origin/main data_cache` 31 檔，唯讀核對）。**NV**：遠端持久層（Streamlit Cloud／NAS 等）是否曾存過 `source=MacroMicro` 資料；舊資料是否須處置＝權利／保存 Gate，不由本列代裁。#1518 合併後 main 後驗：push 到 f5df0fa8 的 PR Check run 48078725169＝全 success（`gh api "repos/linchen-20200325/my-stock-dashboard/actions/runs?head_sha=f5df0fa82a9b0e7ea8c1d1ebfb65543dae4ac18e"`；同 SHA 較早的 run 48078614968 為 cancelled，已被取代）。權利仍 HOLD／無證據，**不准新增、復接或擴權**，不換來源；遠端持久層是否存過該來源，須依原合法權限另行查證（NV）；FinMind／StockFeel 既有路徑權利各自依原 `RIGHTS-PUSH-FINMIND`／`RIGHTS-PUSH-STOCKFEEL` 列，不因 #1518 放行。依據：GPT #1199 c7519812758 第 1 點。不寫成全部權利驗收完成。owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-SITCA** | OPEN | RIGHTS-PUSH：sitca.org.tw（費用率）——無條款原文；push_holdings 實際呼叫（SITCA:IN2222_01）；沙箱不可達；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-TPEX** | OPEN | RIGHTS-PUSH：tpex.org.tw——無原文；log 未見；沙箱不可達；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-MOPS** | OPEN | RIGHTS-PUSH：mops.twse.com.tw（財報／月營收備援）——無原文；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-YUANTAETFS** | OPEN | RIGHTS-PUSH：www.yuantaetfs.com（主動 ETF 費用率）——R2 無此來源列、DG-LIC NOT VERIFIED；push_holdings 實際呼叫 HTTP 404 降級；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-FRED** | OPEN | RIGHTS-PUSH：FRED／ALFRED——未登錄；UI2 靜態閉包可達；push_holdings api 400 api_key 未設；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 僅記錄（FRED 權利 HOLD 下不修不查；B1 讀碼 FACT-風險，GPT c7581270667 21:45Z）：M1B／M2 FRED 層 `macro_snapshot` 以 `sort_order='asc'`＋`limit=36` 取該序列最舊 36 筆（docstring 自承）→ `value[-1]` 為舊資料、多半被過期閘拒用；實際起訖與落後期數 NV。 |
| **RIGHTS-PUSH-YAHOO** | OPEN | RIGHTS-PUSH：Yahoo／yfinance——無條款原文（Yahoo Help SLN2310 僅一句），DPE3 列最大疑點；UI2 使用 A01／A03；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-GOOGLENEWS** | OPEN | RIGHTS-PUSH：news.google.com RSS（ETF 新聞）——既有文件未見記載；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner G1／GPT（分工：G1 核權利證據、GPT 裁示）；missing≠0、proxy≠real。fail-closed 修補＝失去必要性（出處 c7579959506＋O1 live 鏈，AI2 轉記）：RSS 取數僅 `etf_fetch.py:110-111`、`news_fetcher.py:91/94`，consumer 皆舊 UI；`news_systemic` 唯一寫入者 `section_news_ai.py`、live 讀取端 OUT_OF_REACH；`macro_state_locker.execute_and_lock` 0 production caller；權利列本體保留 OPEN，恢復條件＝live（cron／LINE／MCP／ui2／services）新增對 `etf_fetch._fetch_news_for` 或 `src.data.news.*` 之呼叫、或舊 UI 重啟；`data_registry` 未登錄中央社／經濟日報獨立保留。GPT c7579908438 Q19 已答：不把未核權利之 Google News RSS 視為正式可用、可展示或可外送 LLM 之來源，不採預設同意 cookie／換 IP 規避，不重試受拒來源；候選降級為使用者主動開啟之普通搜尋連結（不自動抓取、不嵌入標題、不帶私人資料／追蹤資訊），連結用途權利 NV 則不提供；若核准，僅單一標的頁、不由持股清單生成、noreferrer、僅 q／hl／gl／ceid 參數、純點擊。#1646 防擴張；不重試受拒來源、不換 IP／cookie 仍為約束 |
| **RIGHTS-PUSH-FINMIND** | OPEN | RIGHTS-PUSH：FinMind（token 值未讀）——條款逐字摘錄 PARTIALLY VERIFIED（2026-10-31），方案等級／商業與否 NV；finmind_inst／finmind_margin 缺來源機關書面答覆；另涵蓋 `macro_snapshot.fetch_ndc_block` 的 FinMind `TaiwanBusinessIndicator` 層（main 既有；#1518 未新增、未擴大，依 AI2 裁定、G1 留言 c7518946150；權利仍 HOLD／無證據，不施工）；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-DATAGOVTW** | OPEN | RIGHTS-PUSH：data.gov.tw（OGDL v1）——NOTICE.md 已有條款證據，僅 TDCC 11452 逐集核過；PMI 6100／M06 package_search 逐集待核；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **RIGHTS-PUSH-OPENAPITWSE** | OPEN | RIGHTS-PUSH：openapi.twse.com.tw（push_holdings 端點）——一般條款有證據；現行權威＝DEC-238（TWSE／TPEx 官方 OpenAPI 專案層延伸，限逐項核實之資料集；DEC-231 為歷史，原授權僅 11672／11755）；不外推至 openapi 以外，其餘端點涵蓋性未判定；逐列走權利 Gate，續用需權利證據或改官方來源（換來源 Gate）；owner GPT；missing≠0、proxy≠real。 |
| **R7-S10-SOURCE-DENOM** | OPEN | R7-S10-SOURCE-DENOM：逐來源精確資料鍵、分母清單／去重身份、歷史可得性、合法使用與發布節奏、來源門檻；ok 缺證據／no_row／分母 0 之 VM／Copy 映射與逐項範圍對帳；無實證不判定，不顯示 0/0 或 100%。owner B1／A1→GPT；權利 G1；進度（B1 02:04／02:05Z、G1 02:06Z，經 AI2 親核）：8 項中 twii／regime 已接線、餘 6 ⬜；VM 已防 0/0、100%；缺口＝來源→狀態接線＋fetch_outcome 映射。P0 分母身份實測：twii 4913 列／foreign 4939／margin 4939／m1b_m2 239 月／pmi 172 月／sector 37 日×49 板塊／fundamentals 6 季（sii≈1080、otc≈891 互斥）；三套 metadata 形狀不同需三 adapter（NV-D4 結）；fetch_outcome 三值＋錯誤路徑只有 last_error 無 outcome（NV-D6 結）；去重鍵草案：個股 (market,stock_id,roc_year,season)、總經 (registry_id,as_of)、sector (date,sector)，跨來源指標語意去重待 GPT／D1。權利面：8 來源無一「已核可顯示」——twii HOLD（Yahoo 無原文、DEC-183）、foreign／margin HOLD（FinMind PARTIALLY＋DG-LIC）、m1b_m2 NV（CBC 無原文）、pmi 6100 段 NV（OGDL 第二組未讀）其餘 HOLD、sector HOLD（T86 網站報表不在 DEC-238 內）、regime NV（繼承最嚴輸入）、fundamental HOLD（MOPS）。NV-D1：registry 列 TWSE #19/#20/#21，實際寫入為 FinMind＝出處標示與實際不符，不得以 TWSE 顯名背書。NV-D2：114Q1 前回補＝HOLD。GPT c7574516879 Q5 已答：(a/b) 不作「狀態必然非再散布」法律推定；可先顯示本系統自身產生且不揭露受限內容的取得／權利／缺漏狀態，資料日若衍生自受限 payload 須 G1 逐用途核證；NO_NEW_DATA 非失敗、UNDETERMINED 非 fresh；A3（m1b_m2）／A4（pmi）沿已核 policy 及合格證據做隔離映射，未核來源／真接線不放行（A3／A4 隔離映射之 READY 於 B1 序列＝AI2 派工，非 GPT 裁定）。(c) 逐來源依正式下一應有發布、交易／公布日曆及既有門檻，不自造 lag；無核門檻＝無法判定。(d) 八項僅局部，按 R7 需求母集逐類擴充，來源與需求分開，缺合法來源仍是需求缺口，私人母集不因此獲准。(e) 20 季為蒐集目標，合法可得範圍及實際 6 季／37 日如實呈現，必要規則自身歷史門檻不降。(f) 正確性必要檢查全部合格才算該項通過，新鮮度依已核發布日曆逐項、不可判獨立，分析完整度＝已實際完成的必要合格證據／本次應分析合格證據，另列未讀、拒收、缺原始資料；未核聚合維持 NV，四軸不平均現況（G1 2026-12-10 10:41Z 逐用途核證；用途＝資料頁只顯示取得狀態＋資料月；出處＝工作池 c7568940926）：Gate GPT Q5 已答（c7574516879）；真接線 HOLD——m1b_m2（CBC EF15M01）NV（零條款原文）、pmi（6100）NV／不可放行（OGDL 顯名句／自動取用／第二組讀頁／逐列可證性 NV）；兩工作流 DEC-185 disabled、pmi 資料月 2026-10 過期；`fetch_state_map` 維持 0 consumer；恢復＝CBC 條款原文＋6100 第二組讀頁原文＋工作流恢復（本人）。NV-D1（registry TWSE 顯名 vs FinMind 實寫）目前無 live 輸出（四軸鏈 0 caller），守衛隨真接線 PR 加。另註：取得數 > 預期數（acquired>expected）須如實揭露、不截斷歸一；B1 NV 研究（AI2 轉錄；R7 L56 不新增 schema 欄位，故僅事實登記、不加欄；registry 選填欄位擴充暫不准，待證據契約正文定位後再議）：①`DATA_REGISTRY` 76 列僅 11 欄，無單位／幣別、as_of 語意、新鮮度鍵、降級層級、權利引用欄；②22 筆 monthly 中 7 筆有 state_key 卻無 `MACRO_PUBLICATION_LAG_DAYS` 鍵（TaiwanCPI_YoY、TaiwanUnemployment、INTDSRTWM193N、CHNLOLITONOSTSAM、BSCICP03CNM665S、CPALTT01CNM659N、MABMM301CNM189S；CHN 系列 usage 文字寫「月後~60天」僅文字無碼）→新鮮度「門檻未登錄」（診斷頁顯示 ⬜、不假新鮮）；③`FRESHNESS_POLICY` 僅 9 個引擎輸入鍵（VIX_Index／BIAS240_pct／PCR／Futures_Net_Short／Index_Below_MA5／ISM_PMI_or_OECD_CLI／PMI_Prev_Month／M1B_YoY_pct／M2_YoY_pct），其餘 daily 列（FMTQIK、T86、BFI82U…）無對應鍵（R7-4AX-PRODUCER-GATE 已記 FMTQIK）；④FEDFUNDS、DBnomics 程式在用但 registry 未列（AI2 裁：不入 registry，維持 76 列；僅以文字處理，已原位補入 PROJECT_RULES 第 40 節·§2.1 T1/T2 表後一句）；逐欄需求身份去重表未落實＝NV（O1 c7590157688 S1）：owner＝B1（資料身份／日期權利映射）＋P1（證據分域）、C1（正式契約）、AI2 親核；Work 交接 c7581270667 15:56Z：餘項 owner＝B1／G1／P1，原 ID 與恢復點不變；恢復條件＝每一盤點項拆成 {標的,級別,面向,觀測窗,頻率,必要欄} 並列需求→來源／producer 映射，M24（3 序列）、M26（7 序列）、M06／M25（多來源）以需求為單位計，#1663 已合併（d09d6861）；逐欄需求身份去重表未落實仍為剩餘義務（NV）；權利／可得性補位（G1 23:53Z，AI2 轉錄；只記不改碼）：①CBC EF15M01＝NV（根因＝平台 proxy 拒絕，DECISIONS L12016／#1199 c7483044196 §一；保存／展示／再散布皆 NV；剩餘依賴＝CBC 條款原文）②data.gov.tw 6100＝NV（DECISIONS L8273／L8330「沙箱不可連、零頁原文」，不再試；剩餘依賴＝OGDL 原頁＋6100 第二組頁＋逐列可證性）③FinMind 條款＝NV（G1 唯讀一次被本環境權限拒絕，記為 L12016 同類證據，不重試）；既有 L9994 Disclaimer（2026-10-31 版）：不含再散布／轉售／鏡像、對外須取原機關授權、TWSE 資訊依交易資訊使用管理辦法並標示原機關；逐用途：保存 NV／展示 僅受限且須標示（DEC-183，不外推）／再散布 不可用／「合法免費替代」NV；DG-LIC／Yahoo／FRED HOLD 不變；B1 S2 差額核對＝0（B1 03:07Z，AI2 轉錄）：§3.7 六組判定與 E1–E9 之 30 個檔:行點逐點命中；剩餘（CBC／data.gov.tw／FinMind-Yahoo 替代／歷史缺口）因站台被拒不再試＝NV，無新增差額；R／O／E 仍候選、expected_count＝None。P1 S2 母集差額（#1199 c7619050274，基準 main acefc454，離線唯讀，全為候選、待 Q42，不改分級結論）：M06（10Y 殖利率）R 無 A 級碼證（Risk Cap 兩清單皆無 DGS10，唯一消費 `risk_radar._signal_yield_10y_shock` 見舊 UI 路徑），降 O 或加註「僅舊 UI 雷達消費、非 Risk Cap」待裁；T12–T15／T19↔E1–E9 對映候選（T12→E3、T13→E2、T14→E6、T15→E4、T19→E9；E1、E5、E8 的 ^GSPC 為母集新增；是否取代 T12–T15 待裁）；E8 `^GSPC` 不在 `INTL_MAP`、非 M24，列獨立需求候選（NV，待裁）；E7 rf 與 M13 同序列只計一次，rf 缺值時 `etf_calc` 退 fallback 5.33，證據層須揭露「rf＝fallback」（沿 XV-M5；客戶可見字樣進 Copy Gate）；§3.7 ETF 錨點漂移以函式名為準（`calc_avg_volume_20d`、`calc_tracking_error`、`calc_sharpe`、`calc_beta`、`auto_detect_benchmark`、`_auto_bench_for_etf`、`fetch_etf_price`、`fetch_etf_dividends`、`fetch_etf_holdings`、`_fetch_peer_ranks`、`ensure_etf_rf_injected` 行號已漂）；M23／T16／T21 無碼證＝NV、不補；E1＝R 與 E2–E9＝O 皆無碼證（B）。 |
| **R7-S10-ONEBRAIN-EVIDENCE** | OPEN | R7-S10-ONEBRAIN-EVIDENCE：OneBrain Required／Optional／Excluded、證據母集／分母／反證／PIT／批次／Digest schema／producer／caller、權利與私資料隔離、實測免費額度；觸發比例／頻率／冷卻為校準候選。owner A1→GPT；現況（P1 02:29Z，經 AI2；含 SUMMARY-FIELDS 欄位缺口）：production caller 0；Digest v1 有 fact_id／evidence_refs／rule_version／Provenance，缺反證／限制、資料版本、權利、分析接續；MAX_ACTIONS=3 截斷原只記數量（coverage 側車）、被截 id 不可回查，已由 G-2（#1648）補追溯與接續游標，其餘欠證仍在；三套藍圖鏈；SourceStamp 與 ActionSourceStamp 並存；NV 母集 manifest、holdings／macro PIT、批次無程式；GPT c7574516879 Q12 已答：同意既有 v1 外的受控證據擴充候選（sidecar 須證明不是第二個 Digest／台帳，同一身份／版本／完整性／失效聯動，凍結 schema 原 Gate）；`MAX_ACTIONS` 僅為顯示限制（不得刪必要證據或改正式風控），必要分析全集不得截斷，保留被截 ID／可回查／接續游標、反證、限制、版本、權利、Required／Optional／Excluded 及未讀原因，不另造平行分析核心；R7 §6 正式分域為權威，七段工作流為分析順序，Digest 五段是投影而非分析範圍；5 項／每項 1–2 句為呈現候選、非硬上限；正式外露層依適用已核文字契約，不截必要證據；母集由 B1 資料身份／日期權利映射、P1 證據分域、C1 正式契約、AI2 親核，不從已讀或 UI 反推；缺持股 as_of 不可假造、私資料未授權不讀；原 caller=0／HOLD 維持，合法離線切片可推；G-2＝#1648 已合併（cfcc65eb；行動截斷追溯＋接續游標，純函式、零 production caller；僅更新截斷追溯／續接證據）；G-1＝#1657 已合併（main 6fa98b4d；證據限制側車，零 production caller；G1 PASS c7585056729、D1 差額 PASS c7585370400；G-1 已合子義務＝證據限制側車純函式，正式 caller、schema 凍結 Gate、權利與免費額度仍為剩餘義務，原 Gate 維持）；G-4 #1664 已由 #1665 承載、#1665 head 570a9e57 已合 e9d432b5，O1/D1 既有 QA 及 14d2633c main run 48604542738 後驗按原證據記（摘要欄位集與字元計數口徑驗證器；純函式、fail-closed、零 production caller）；僅離線候選、正式 caller/schema/權利/母集及最終驗收仍未結；G-5＝候選 manifest 已落（#1663，`docs/vnext/R7_S10_DENOMINATOR_INVENTORY_2026-12-07.md` §3.5；R／O／E 證據由 B1／P1 提供（GPT S2／S6）、待 GPT 最終驗收；契約落地（本批）：R7_S10 §3.5 R／O／E 候選欄（A 有碼證／B 規則推導＝候選、B 級待證）、§3.7 M08／M11 與 M31／T26 判定、ONEBRAIN_EVIDENCE §8.8（B 項八原因碼 × 四套狀態碼；缺口列 basis_unproven／invalid_denominator；precision_insufficient＝§8.2② 例外；兩軸分報）；M08 已定義為美債 10Y−2Y，正式資料尚未提供，M31/T26 同核心不同投影，實際 canonical/producer/來源待證（GPT c7581270667））；AB1B 候選 B＝#1658 已合併（f3b40844）。G-1／G-4／G-5、母集 manifest、PIT、版本／有效期、R／O／E、正式 schema／caller／HOLD、來源權利、免費額度逐項保留原 ID 與 Gate；不引用舊 UI AI 規則；缺必要證據不可正式結論（GPT c7581270667 §3）；以實際 diff／QA 證明子項、不以合併結整項；#1659 Q25／Q27／② 方向已答，正式金融／Copy／通知仍本人 Gate；#1665 證據態純函式（正確性軸 `map_to_r7_state`／新鮮度軸 `freshness_axis` 分離，依 R7 四軸獨立＋GPT Q5(f)，AI2 依既有規則裁、非新語意；D1 PASS c7588823864 僅限舊 head 之局部准入／正確性分離；S11 跨時區與 #1664→#1665 整併依新 head 570a9e57 之 QA 更新：O1 c7591681664、D1 c7591525484／c7591680490 PASS；已合 e9d432b5）未接線；接線 PR 驗收須含「兩軸皆取用」（單用正確性軸時 STALE 會顯示 no_objection）；④ OneBrain 分析完整度現況（P1 唯讀盤點 03:38Z，基準 main cb15ae4b；方向＝GPT c7581270667 S3「④正式軸仍為 OneBrain 分析完整度；母集未核即顯無法判定；段落採用比例僅獨立診斷、不改成正式④分母」，此為現況／風險／未接線事實，非新規格）：①現碼分母＝Digest 版面 4 段常數 `SEGMENTS`（`src/compute/health/four_axis_data_health.py:90`；`total_count=len(SEGMENTS)` `:502`／`:559`；scope＝`segment_valued_ratio_only`），非 R7 §6 六域證據母集；②`src/compute/health/four_axis_status_payload.py:279`／`:284` `_onebrain_status` 把④段落比例填入與①同名之 AxisCounts 欄（denominator_count 等），下游若沿①語意讀＝把段落比例誤讀為取得完整度（風險面；VM 目前僅取 valued_segment_count／segment_count 兩鍵）；③`onebrain_population_unverified` 現碼與文件皆無，原因碼命名與入 §8.8 缺口列待核；④側車 `decision_digest_evidence_sidecar.py:185` `is_fully_evaluated` 之「完整」僅相對於呼叫端傳入 notes，與證據母集對帳鍵（G-5）未建，不得併入④分子／判定；⑤全鏈 production caller＝0（`four_axis_data_health_service.py` 自述無 production producer；`get_four_axis_page_vm` 僅定義），接線前置不動 HOLD；四段不獨立＝O1 讀碼核實（main cac839c8；`decision_digest_assembly.py:352-357`，holdings 與 actions 共用 station_state `:345-349`、market 與 risk_cap 共用 macro_usable `:313`／`:333-342`）；未涵蓋 4 子項 `four_axis_data_health.py:102-107` 皆 not_implemented；NV 保留：VM 是否斷言 ratio 不上燈號、R7 §6 六域↔Digest 四段對應表缺（列為缺口，不自造對應）；落實 S3 方向之工程改動記為 P1 離線候選（零 caller），不寫成正式規格 |
| **R7-S10-LEDGER** | OPEN | R7-S10-LEDGER：原帳務對帳資料、成本算法與事件、費稅／匯率／舍入、舊快照／真空組合語意、新寫入 schema 與權利；無法對帳明示；不授權新 schema／Sheet／私人讀寫。owner 原帳務→GPT／G1；現況（B1 2026-12-10 02:19Z，碼錨，經 AI2 親核）：Sheet portfolios 表頭 name／ticker／lots／avg_price／updated_at（`gsheet_portfolio.py:107`），讀入只取 ticker／lots／avg_price，updated_at 讀入即丟；快照模型（無事件流／FIFO），avg_price＝使用者自填；損益＝毛損益（無手續費／證交稅），row 損益%＝round((現價/均價−1)×100,1)（`dividend_station_service.py:519–522`），組合 pnl_pct＝(value/cost−1)×100（`compute_portfolio_totals` :1248–1302）；非台股→fx_excluded→totals／allocation 整體 None（`compute_portfolio_totals` :1273、`compute_allocation_split` :1314），不換匯；NaN／inf→KEY_INVALID_INPUTS 整體不算（Z49／Z52）；唯一對帳＝`portfolio_deep_service._reconcile`（:499，只對市值）。重複代號（G1 02:25Z 非作者重現，更正 B1「確定錯值」定性）：金額層級加總＝分批正確總額，但檔數雙計；LINE `push_holdings_daily._build_entries` 以 normalize_ticker 去重、後列靜默丟棄（低估、無提示）；戰情表 `etf_tab_dividend_station._load_holdings_from_portfolio`（`src/ui/etf/etf_tab_dividend_station.py:721`） 與 UI2 `holdings_service:289–300` 不去重且不正規化 .TW 後綴（2330＋2330.TW 雙計）；大小寫兩讀端已 upper（不擴大）；`onebrain_holdings_adapter` duplicate_tickers→None（計數是否漏後綴變體 NV）。LINE 快照時點無揭露（L10(c)）。NV N1–N5；GPT c7574516879 Q11 已答（owner A1）：重複代號不可判是分批或誤植，正規化身份後辨識衝突／重複，暫不無聲丟列、不得任意加總／去重，受影響總額／檔數／行動降級，合法獨立資料保留；現有均價快照保留、不反推交易；毛損益明示未含費稅；updated_at 非交易／估值 as_of，未證不採；外幣不做未核換算，明示排除／缺漏，不把部分當全體；降級文字沿用 Z49 既有句「張數／均價資料異常，無法計算，不下結論」，合法分批買入時語意不精確，與「引導使用者在 Sheet 修正」同屬 Copy Gate（成本算法、語意設計與文案歸 GPT（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；私人讀寫、新 schema、權利及正式金融行為切換歸本人），不在 A1 #1636（施工中，G1 私資料面 PASS）處理；#1636 另移除修前 `read_holdings` 會把新舊均價印入 Actions log 之私資料面缺口；守衛依 A-6 派 |
| **R7-S10-PEER-COMPARE** | OPEN | R7-S10-PEER-COMPARE：同類比較口徑與來源（股票按產業／可比模式；基金按資產類型、級別、幣別、基準），口徑與合法來源經原 Gate 核定。owner 原→GPT；現況（B1，經 AI2 親核）：僅 ETF 同儕（`etf_categories.ETF_PEER_GROUPS` 手維護 → `compute_etf_peer_ranking` → `dividend_station_service._fetch_peer_ranks:912`，PEER_MIN_GROUP_SIZE）；股票只對基準（`watchlist_health_service`，週報）；產業分類兩路（`ticker_sector.json` bulk 官方優先 vs `fetch_industry_category` 單檔 FinMind 無官方優先）；基金同類 0 實作。NV V1–V4；GPT c7574516879 Q11 已答：先統一分類入口（官方具合法權利／生效版本／身份，歷史 PIT）；同類比較以 R7 同產業／可比商業模式與同窗口徑，ETF 需資產／基準／幣別可比；本期不新增未驗股票排名，統計／清單精確候選按原 Gate |
| **R7-S10-HISTORY-AVAIL** | OPEN | R7-S10-HISTORY-AVAIL：歷史年限（股票日行情 5 年、基金 NAV 5 年、總經 10 年、財報 20 季）為蒐集候選非硬年限；逐來源實證與合法使用，不得硬湊。owner 原資料→GPT／G1。 |
| **R7-S10-CACHE-ISOLATION** | OPEN | R7-S10-CACHE-ISOLATION：OneBrain 快取位置與同案／身分隔離、失效鍵；不新增未核持久化。owner A1→GPT／G1；進度：G-A／G-B＝#1618（main 933776c2）、G-C＝#1620（main 36d8e971）已合併（tests-only 守衛）；GPT c7574516879 Q1：不認定現有 Gemini 私資料外送已授權（持有代號、動作、比率、capital、自由文字及組合衍生皆可能私人），推薦 b——沿既有規則式輸出與 fail-closed，外送須本人具名授權、供應商條款及最小欄位／用途核證，不自行改 workflow／secrets，保留非 AI 功能，公開資料分析亦須核來源／AI 權利；A1 施工＝#1630 已合併（main e48066e2；live＝LIVE-VERIFY-1630-1650）；Q14（題目 #1199 c7572586166；GPT c7574799386 已答、本人具名例外 c7574834793／DEC-244）：主動點按不等同對第三方外送的知情具名同意，組合身份與私人衍生資訊仍適用 Q1，不准新外送；本人核准具名最小隱私安全修補，僅解除 DEC-019 舊 UI 凍結對兩個已證入口的施工限制——`section_portfolio_summary`（tab_stock_grp:80）→`exit_signals.judge_news_sentiment`、`section_ai_portfolio`（:79）→組合 prompt：AI2 先核 exact caller、檔界與最小 diff，優先本地阻止未授權外送，保留可合法執行的非 AI 功能與原版面，不授權送出私人資料、不以按鈕視為同意、不猜私欄、不擴至其他舊 UI 功能（PROJECT_RULES 第 13 節 D2 由 #1626 替換）；Legacy New UI page_hold ⑦「AI 戰情總結」`dividend_station_service.build_ai_summary` 非本次擴權，依其原獨立邊界與 Copy Gate 核實，不接受會誘導再次外送的錯誤訊息，必要安全提示須提出精確字樣供原 Copy 權責核證（選項 A 字樣待核）；未驗證修復前不得宣稱已阻止所有外送；原 HOLD 僅解除本次具名施工限制，其餘 Gate（workflow／secrets／外部供應商設定／部署）維持；Q18（題目 #1199 c7572586166；GPT c7579101837 已答）：公開股票代號／新聞不等於使用者查詢行為本身已授權外送；單一代號若與使用者／session／account／自由文字／組合或可識別上下文連結，須按私人查詢資訊處理，不能以自動觸發、按鈕或既有程式推定同意；單股頁（舊 UI，自動觸發）`section_when_buy_sell.py:169` judge_news_sentiment、`tab_stock.py:276／:1052／:1798` _fetch_stock_news、`:1057` 財報體檢：G1 核精確 payload、header／識別與保存用途、觸發方式及既有授權，A1／B1 核各 caller 及本地規則式／公開資料替代，AI2 集中證據與最小修補建議；未證不宣稱安全或授權，不新增外送、不得擴張本人 c7574834793 兩入口例外；確需改其他凍結舊 UI 或外部服務／正式權限者送本人具名 Gate；ai_qa_service 私欄缺口 G1 判不成立`UI2_ONEBRAIN_FULL_PRODUCT_SPEC` 快取失效鍵段已加註「以 R7 §6 為準」（同案／身分隔離、輸出版本維度）；程式鍵維度：A1 查證＋G1 抽核 PASS（main 6faec030，靜態；UI2 live 無 OneBrain／AI 結果快取、無跨使用者命中；執行期枚舉＝NV）；剩餘＝接線 PR 同 PR 負控驗鍵維度（real caller HOLD） |
| **A-PREUNBLOCK-SIX** | OPEN | A-PREUNBLOCK-SIX：客戶 c7480644972 附 GPT 六項前置解阻安排（新增來源矩陣、金融候選公式僅離線回測、平台拒絕合規替代研究、私人資料合成驗證、真交易維持禁止、費用免費優先）；安排非成果，各 owner 先查重，無成熟證據不問客戶。 |
| **R7-4AX-PRODUCER-GATE** | GATE | R7-4AX-PRODUCER-GATE：四軸 producer 接入前置 Decision Gate。來源權利分類（A 僅 11672／11755；A′ 逐集待核；B 需客戶裁示 PMI 6100／NDC 6099／海關；C 不可用或 NV）、K1–K5 條件、四旗標（FRESHNESS_POLICY／FMTQIK 日曆／11755 registry／RIGHTS_VERIFIED 維持 False）；candidate 非核准，不建議門檻或公式。決策包已送 GPT（AI2 #1199 c7513605639，更正 c7513636471、c7513654078）；GPT 已具名裁決（c7513929179 第 5 點）：方案 A 無可驗正式輸出；乙僅離線最小轉接設計研究、非 production READY（assess_official_close_freshness 用 L0 assess_daily 與 3 交易日，引擎門檻不得自動升格為正式資料集新鮮度；須核該資料集適用原核准、已落地合格 fact、交易日曆、as_of、映射與缺值負控、K1–K5、來源白名單，未核一律無法判定）；四旗標與 A′／B 權利、顯名、頻率、本人裁示條件不變；11755 讀端另按既有具名 Gate／工作池，不新增權限；B 類待成熟證據才送本人。現況（FACT，D1 查核，重跑指令）：方案 A（只接 A 類）在不動任何 Gate 下沒有一格能出值——①`shared/freshness_policy.py` 無 FMTQIK／11672／11755 鍵（`git grep -nEi "fmtqik|mi5mins|11755|11672" -- shared/freshness_policy.py` 0 命中）⇒ ③新鮮度為無法判定；②正確性：`src/compute/health/four_axis_data_health.py:82` `RIGHTS_VERIFIED_SOURCE_AVAILABLE = False` ⇒ 每筆一律 `REASON_RIGHTS_UNVERIFIED`＋`UNDETERMINABLE`（A 類亦然）；③11755 讀取端不存在（`git grep -nEi "mi5mins|11755" -- src shared` 僅見 producer 檔），新增讀取端會觸 `tests/test_twse_openapi_no_production_caller.py`（除兩個 L1 檔本身與那一個核准 caller〔`src/services/official_market_day_service.py`〕外，任何 production 檔不得引用）；④四軸 VM 零呼叫端（`git grep -n "get_four_axis_page_vm" -- src shared compute scripts` 僅定義檔）。讓 ③ 出值僅兩條且皆過 Gate：甲新增 FMTQIK 專屬 FRESHNESS_POLICY 項（動旗標，GPT／客戶）；乙改接既有 `src/services/official_twse_freshness.py::assess_official_close_freshness` 寫轉接層（新碼，須審是否自造語意，GPT 判；AI2 推薦乙，非裁示）。恢復點：維持 GATE、不施工；乙僅離線研究；B 類是否顯示待成熟證據後才送本人（原兩題已由 c7513929179 答覆，不重問）。K2 白名單落點 `src/services/ui2/four_axis_vm.py:350`、`:598` 或 `four_axis_data_health.py:268 _prov_str` 之前。已知：台灣 PMI 資料月 2026-10 於 2026-12-09 轉過期，須如實標示。四軸須分列「取得但證據缺漏」「不可用」「可供分析」三類，不得合併為單一綠／灰（R7 §3；無平均總分）；S4 前置條件候選（G1，AI2 指示併入；基準 main 771b4513；候選非核准）：四軸 producer 接入前，來源字串不得以自由字串直上畫面——事實：`src/services/ui2/four_axis_vm.py:228` `source_text`、`:371` `src = _str(it.get("source"))` 把 producer 傳入字串直接當「來源」顯示，註解自承「無既有資料來源識別碼集合可供 L3 引用（見 PR 缺口）⇒ 只擋空值」；目前四軸 producer＝0 caller，無現行客戶可見影響。候選前置：①先有「來源識別碼→權利狀態」封閉白名單（單一真相源；識別碼≠顯示字串）②未核來源（FRED／CBC／data.gov.tw 6100／FinMind／Yahoo／TWSE 11549 逐集待核者）一律走既有 rights_unverified 顯示邊界（#1669 已驗該邊界獨立生效且拒收）③白名單外識別碼 fail-closed（不顯示來源字串、不宣稱授權）④來源顯示字串須走 Copy Gate；關聯 M1（`stock_research_evidence.py:146／:149`「OGDL 第1版」授權宣稱，11549 逐集核證未閉合；改字候選原入本人包 c7603745451；本人 2026-12-11 授權（DEC-251）後由 GPT 已核待工程驗收：11549 採預覽四(c)推薦兩句，來源證明不足不得顯為官方直接下載／已授權〔GPT c7581270667 具名答案〕；本地草稿未推；11549 逐集核證與外部資料權利仍屬本人保留）。11549 來源標示：顯示 label 依 GPT 定稿 c7604768089 四(c) 去除未核授權宣稱（使用者提交檔版「授權條款待核」）；資料層 ATTRIBUTION 與其不一致，見 `11549-ATTRIBUTION-CLAIM-DRIFT`。11755（TWSE MI_5MINS_HIST）：本人 2026-12-11 核准來源登記升級及限定啟用（DEC-254；載體 #1199 c7618182683，本人 GitHub 收據 NV，AI2 轉錄）——僅限已核證的 CSV 網址、全系統每日收盤後最多一次實際 GET、不重試、完整顯名、不落地、不進公開資料庫，所有前置條件及驗收通過後才可開啟；現況＝已核准、未施工、未開啟，11755 registry 旗標與 RIGHTS_VERIFIED 在前置與驗收通過前維持 False；GPT L1／L2 設計（精確 CSV 取代 11755 專屬 OpenAPI JSON caller、記憶體 only、最小非公開帳本、與基金共用全系統額度）見 DEC-254；其他原 Gate 不變、不新增費用。出處：G1 New UI2 來源／權利文案普查（交 D1 非作者核） |
| **R7-4AX-PG-C** | HOLD | R7-4AX-PG-C：正式門檻／交易日曆與官方發布證據 NV；現階段四軸維持「無法判定」，不建議門檻、不新增引擎鍵／registry／權利、不送客戶；官方發布證據成熟後另走 Decision Gate。owner GPT。 |
| **R7-S10-VALUED-SEGMENT** | OPEN | R7-S10-VALUED-SEGMENT：`segment_valued_ratio_only` 僅為既有段落使用狀態診斷：`valued_segment_count` 計入 `used=True` 且 `withheld_reason=None` 的段；分母為既有合法有效四段輸入的段數。它**不是**有原始資料值的段數、**不是**必要證據已讀／應讀比例、**不是**分析完整度。輸入缺失／矛盾／不合契約仍為無法判定；未核正式 producer 及證據母集，正式第四軸維持無法判定。既有計算及 reason 不變，正式完整度另依 R7 §3、`R2-FOURAXIS-AXIS4-FULL`、原 B 軸級聚合及具名 Gate；獨立於 `R7-S10-COPY`。依據：GPT #1199 c7518616696（產品語意裁決，限文件及既有量測，不新增公式／欄位／權限）。owner GPT。 |
| **TWSE-HOLIDAY-FETCHER-RIGHTS-NOTE** | HOLD | TWSE-HOLIDAY-FETCHER-RIGHTS-NOTE：twse_holiday_fetcher 已移出引擎禁止清單（日曆≠資料集日期），但引擎日後新增依賴須先過權利 Gate（DEC-238 逐集待證）；僅備註，不改程式或權利狀態。owner G1。 |
| **BP-DR-12** | OPEN | NV：補入 VN-18：官方與第三方差距容差待客戶裁示（G1／G7）；1.0 暫以既有優先序取值＋超容差揭露來源不一致，僅 Required Core 衝突判無法判定。 |
| **DH-MIXED-DATE-UNDISCLOSED** | OPEN | NV：補入 RC-VISIBILITY：揭露須含混合資料日，且 BIAS 估算／PCR 估算／PMI proxy 或 stale-cache 時不得顯示「皆已評估」（併 AUD-C28）。 |
| **VN1-C-DQ-SLO** | OPEN | NV：若仍要 SLO 須保留為候選：Data Quality SLO（可用率／新鮮度目標）送 Decision Gate；或明示 R7 §3 不含 SLO 並由客戶確認放棄。 |
| **AB2A-COMPLETENESS-CALLER-CHOICE** | OPEN | NV：AB2B-INTERFACE-NOTES 補：AB-2b Gate 前複核是否要求所有 ok 事實必須出現；受限事實（Risk Cap／觀測值）過期狀態無法揭露。 |
| **P2R-P3-OVERFLOW-FOLD-CALLER** | OPEN | NV：併 NUI2-COMPONENT-GAP 或 UI2 元件規格：AI 揭露／稅前／資料日 chip 溢出不得丟棄（測試：顯示數＋摺疊數＝傳入數）。（NV：未驗 UI2 現況） |
| **BL-L1428** | OPEN | NV：確認 R7 各頁核心指標卡含值／短狀態／資料日／來源；短狀態不得新增門檻。（NV） |
| **NUI2-PIT-1038-BLOCK** | OPEN | macro-forward-test 2026-11-05／11-06 兩列（#1038／#1105 已 closed 不復活）因缺逐列來源發布時間、captured_at 晚於 observation_date、含 backfill_from_captured_at 回填列而不入 main；DG-PIT 已答 B+X（DEC-205）；剩逐資料集 published_at 證據表與非作者 QA。與 DGPIT-LAYERED-GAPS 對照。；【併入自 DATA-FWDTEST-PIT-BACKFILL（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入上列 NUI2-PIT-1038-BLOCK：補列 2026-11-05／06 兩列須先 PIT 契約設計＋來源證據 Gate；未授權改寫歷史、未授權 PIT 豁免；證據 SHA 9e7014c7／d7ad2314。 |
| **BL-L2073** | OPEN | 新增 HOLD 條 ISSUE1110-D2-D5：D2 VIX 空槽，接線前須先完成『已收盤日』PIT Gate；D3 利差定義與來源未選定、不新取數；D4 台灣 PMI 不得把 proxy／UNDETERMINED 當正式訊號；D5 不核准新增每日落地 cron／workflow。依 DEC-158②③。owner 客戶。 |
| **BL-L2141** | OPEN | 於 I1144-WIRING-GATE 加一句驗收前置：接線前須補守衛——SHOWN_FOLDS 不變、DOM 序 OneBrain→新區塊、缺欄位不顯示 0、真 0≠missing、禁詞表（事實詞 vs 動作詞＋看多看空排名推薦）、Real／FAKE 對稱、新欄位入 _all_fields／_paths／WIRED_PATHS；G2F_IMPORT_ALLOWLIST 放寬須客戶授權＋非作者 QA（見 DATA_WIRING_GATE_DECISION_SHEET §C）。 |
| **ISSUE1199-SLIM** | OPEN | #1199 舊留言安全瘦身（使用者 2026-12-09 授權，規則見 PROJECT_RULES §36.14）：已逐字封存 #1579（含 #1199 本文 R6→R7 前原文）；已刪：第一輪 885、第二輪 18（c7567786822）、第三輪 69（c7568319227，D1 讀回 PASS）、第四輪 28（c7569845849；live 1332→1304，D1 讀回 PASS）；第五輪 6 則（c7570671340，D1 讀回 PASS）；第六輪 6 則已刪（c7571460386，D1 讀回 PASS）；7209828557＝具名保留（現行長期自主合併授權的原始證據，DEC-226 已錄客戶原句）；其刪除曾被平台權限分類器拒絕，依拒絕範圍維持 HOLD，恢復條件＝使用者允許（c7572755395 §5：不重試、不轉用其他工具或角色、不以編輯清空代替被拒刪除；不涉刪除的結果整合、去重與引用核證續行；不新增 DELETE 允許規則＝GPT c7553553115〔答 c7571460386〕／c7572363747）；本輪後續刪除批次暫停；待落地才能刪：7439171240＋7440566301（成對）、c7426940726、c7439246741、P 類三則；具名保留例外（全文過長或屬 HOLD 草稿，不入權威檔，留 LIVE）：7040365182（草稿）、7102589585／7104763408（Digest v2）、7078031563／7056181864（矩陣）、6964112717（平行 Gate）；B1／D1 判定未落地而暫留：客戶逐字句未搬進 DECISIONS 的 13 則、P 類 3 則、K 類 5 則；未達近 500；保留項＝有效裁示／取代鏈／未結義務／受保護原文／近 500 引用（第一輪 168 錨點餘 150 在 live；第四輪經 D1 逐則核放行 18，見 c7569845849）；Work 報告 18 待再判；#1199 本文連結被寫入層破壞（如 R7 錨點成 `#issuecomment-7479212103`），本文「暫緩新產品功能施工」句與現行施工不一致；兩者均待網頁還原／原位更正（NV；owner AI2→GPT／客戶）；公開資料稽核待裁（見 `I1144-LIC-THREE-QUESTIONS`）。owner AI2；具名保留（D1／AI2 2026-12-10）：c7572755395（客戶逐字唯一落點，建立逐字落點前 KEEP、不進刪除批） |
| **BL-L2253** | OPEN | NV：可於 DG-LIC 取證路徑補一句：取證不得動網路架構／Secrets／NAS／新端點／認證／排程／第二套 Proxy。 |
| **DEC181-INST-1111-1112-ANOMALY** | OPEN | OPEN｜DATA-INST-SMALLVAL-22：finmind_inst.parquet（main）自 2025-01-01 起 22 列 ／foreign_buy／<10（較近 60 列中位數約 417 億小約兩個數量級；2026-09-24 批次回補）資料可疑 NV；不得當有效外資買賣超用於畫面／回測，外部真值查證受 DG-LIC 約束；#1124 已關閉未合併。owner 總管→客戶。 |

## 2. Risk Cap、production-write 與 Sheet／OAuth

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C12** | GATE | macro_state.json／risk_cap_state.json 僅存 Streamlit ephemeral 磁碟，容器重啟即消失；DEC-062 暫不核准存 repo 追蹤檔、不得以 Git 當 production datastore，改走 VN1-STORE（Google Sheet 歷史）。持久化位置待客戶決定，併入 VN1-STORE／VN1-PG 條。owner：客戶；出處 DEC-062／DEC-063。 |
| **AUD-C19** | OPEN | 排除（潛在問題；B1）：Old UI 寫入點 `section_news_ai:441`（`src/ui/tabs`）依 DEC-019 不動；Legacy New UI 寫入點 `page_today:208`（`src/ui/views`）Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV）；UI2 的第 3 順位在 BREADTH_PROXY_SCORING_ENABLED=False 時不可達，翻成 True 才會生效，翻轉屬客戶 Gate；旗標翻轉 Gate（ISSUE1132-GF1-DEC161，BACKLOG L795）的檢查項加一句：翻旗標前先決定第 3 順位對 UI2 的去留。owner：總管；與 AUD-C22 併看。 |
| **AUD-L9** | OPEN | 持股帳本無現金／目標權重／thesis（新增欄位＝規格變更，須客戶）。owner：客戶；與 R7 §5 帳務沿用既有 Sheets 對照 NV。 |
| **VN-12** | OPEN | Risk Cap 視為風險預算研究候選（G1、G3）。owner：客戶。 |
| **B1-FU-1** | OPEN | 未登入時舊 UI 誤導（股息站「已綁定持股 Sheet 但讀不到」、持股管理紅錯誤、選股加入觀察清單紅字、前進式驗證凍結灰字仍寫貼 Sheet ID）；舊 UI 凍結（DEC-019），客戶指派才動。owner：總管。 |
| **B1-FU-2** | OPEN | SEC-2 OAuth state 在 Streamlit Cloud production 驗證（cookie 轉送、單一程序、重啟 nonce 遺失是否致登入被拒）；沙箱無法驗；客戶以真瀏覽器登入一次並查 log reason codes；異常以 oauth_csrf_enforce 閥門救援。owner：客戶動作。 |
| **B2-FU-2** | OPEN | 舊 UI 📁 組合管理／就地綁定換第二本 Sheet 不生效：側欄 sb_portfolio_sheet_id_input 保留舊值並寫回舊 Sheet 與網址 ?sheet=；舊 UI 凍結（DEC-019），客戶指派才動，不併 1.0-B2。owner：總管。 |
| **B2-FU-3** | OPEN | ?sheet= 網址信任模型：開機還原在登入前把未消毒網址 Sheet 複製進 session，攻擊連結可誘使綁定攻擊者 Sheet；消毒屬內部，「登入前顯示將綁定的 Sheet」須先出線框（DEC-003①）。總管推薦：消毒＋登入前顯示。須安全稽核。owner：總管→客戶。 |
| **VN1-G3-FU-1** | GATE | GCP_SERVICE_ACCOUNT_JSON（每日持股推播）可能為 fund-dashboard 專案 fund-nav SA：跨專案單點失效、Sheet 編輯者權限過大、兩 repo 共用身分；待客戶決定（DEC-009 credentials gate），推薦改股票專用唯讀 SA 或 WIF、Sheet 降檢視者，優先度低。owner：客戶。 |
| **VN1-PG-READBACK** | OPEN | 首寫後網站 reader 有資料狀態真連線驗證（空表已 PASS）；等 VN1-PG-FIRST，非首寫 blocker。owner：客戶實跑 smoke。 |
| **VN1-PG-SCHED** | GATE | 每日排程 NOT APPROVED（DEC-066 F）；schedule 與 environment 人工核准互斥（規格8.9），且 WIF condition 含 event_name==workflow_dispatch，日後須一併修改；禁止新增 schedule:／unattended write；首次人工寫入驗證完成後另案裁示。owner：客戶。 |
| **VN1-PG-L-PTEST** | OPEN | 權限測試 mode（wif-auth-only、permission-test-writer／reader、wif-negative-r4）在 WIF 強化後退役或改為「預期被拒」反向測試；P1 實質退役；須客戶指派批次。owner：總管。 |
| **VN1-PG-L-INSERT** | OPEN | history.py::_append／GspreadWorksheetAdapter.append_row（value_input_option=RAW）未指定 insertDataOption，評估；不阻擋首寫。owner：總管。 |
| **VN1-PG-L-COMPUTE-LOCK** | OPEN | compute／dry-run job 仍 pip install -r requirements.txt 未 hash 鎖定（寫入 job 已鎖）；候選。owner：總管。 |
| **VN1-PG-L-WRITE-ENABLED** | OPEN | workflow 寫入步驟 RISK_CAP_HISTORY_WRITE_ENABLED='1' 寫死，第二道開關實質恆開（核准只剩 L0 常數＋Environment）；改開關架構屬設計變更，DEC-066 未要求。owner：總管→客戶。 |
| **VN1-PG-L-BRANCH** | OPEN | main 無分支保護、無 rulesets（public repo、個人帳號），影響 Environment deployment branch 選項；repo 設定屬客戶。owner：客戶。 |
| **VN1-PG-L-CLAIMS** | OPEN | WIF condition 其餘 claim（runner_environment=='github-hosted'、ref_type=='branch'）實際修改，超出 DEC-066 點名範圍，需客戶裁示。owner：客戶。 |
| **VN1-PG-VETO-TRACE** | GATE | Risk Cap veto traceability：正式紀錄須可追溯 veto rule／veto_flags／實際輸入值／input_asof，不得事後反推；不改公式門檻（Fail-Stop 原因2；語意已裁示 DEC-070，未實作）；重開旗標 Gate 前 MUST。owner：客戶指派實作。 |
| **VN1-PG-L-TEST-NITS** | OPEN | 首寫旗標相關測試 NIT：部分 docstring 仍描述旗標開啟期；test_no_code_sets_approved_true 三條 regex 抓不到 PRODUCTION_WRITE_APPROVED: bool = not False；可與 STALE-COMMENTS 同批，零行為變更。owner：總管。 |
| **VN1-STORE-FU-DESIGN** | OPEN | VN1-STORE 正式化前 12 項待決設計／待驗證項（預期日期、寫入 concurrency、殘留執行緒、cache 退路 provenance、Actions 實跑、has_prior_valid、長間隔 COMPARABLE、A→B→A 去重、refresh_failed 少報、provenance 未 scrub 等；本文見 docs/vnext/VN1_STORE_RESEARCH.md §8.4）；逐項判技術自決或送 Gate。owner：總管。 |
| **VN1-MT-TREND-DEF** | GATE | 「台股趨勢」「國際趨勢」定義待客戶定義（DEC-081 Q3=A：定義前趨勢卡只顯示「尚未定義」，不得自行以年線／均線／漲跌幅／外資／國際指數代替結論；不得與市場位階／指標危險度／Risk Cap 合併或成綜合分數）。owner：客戶；研究後附推薦。 |
| **DH-REFRESH-STALE** | OPEN | DH-REFRESH-STALE：更新今日戰情沿用舊 session 值（refresh_macro_now 不 reset、舊 jingqi_info／li_latest 殘留）；燈號側待 C1′（DEC-076①）、Risk Cap 側併 C2b；待客戶指派。 |
| **DH-RISKCAP-OLDFILE-NONRVRC** | OPEN | DH-RISKCAP-OLDFILE-NONRVRC（B1 判定）：只有 rvrc=False 時（Old UI `src/ui/tabs/tab_ai_chat.py:147` 呼叫 `run_agent` 未傳旗標 → `ai_qa_service:252`）才會取舊檔 macro_state.json 的 exposure_limit_pct 上限，這是 DEC-075 刻意留的邊界；UI2 走 rvrc 路徑，exposure 由 risk_cap_state.json 覆蓋且不進 snapshot（real_canonical.py:34/166），所以 UI2 不受影響；「warroom 存在時舊檔損毀，新 UI 看不到」是 AUD-C21 B1 的設計；若要把非 rvrc 改成 None，屬 Risk Cap 數值語意與 DEC-019，需客戶 Gate。附註：UI2 在沒有 warroom 且舊檔損毀時會顯示「市場位階讀取失敗」，屬 AUD-C22，另案處理。 |
| **ILA-AUDIT** | OPEN | ILA-AUDIT：獨立階段「資料正確前提下投資規則本身是否仍合理」稽核（位階／指標危險度／Risk Cap／選股／停損停利等）；不得與資料錯誤混談，發現須走 Decision Gate。 |
| **DH-FUT-FROZEN-MISMATCH** | OPEN | DH-FUT-FROZEN-MISMATCH：外資期貨凍結值——calc_traffic_light 降 None，但 Risk Cap 抽取端與五桶 fut_net 燈無凍結檢查，凍結值仍進 Risk Cap 紅線三且同輪可取不同列；Risk Cap 側併 C2b、燈號側併 C1′。 |
| **DEC092-STRATEGY-CLASS-WRITE-GOVERNANCE** | GATE | DEC092-STRATEGY-CLASS-WRITE-GOVERNANCE：策略分類 Sheet 寫入面（HI-5）須符合 writer／WIF 治理並走 HI-5 Gate，不得放寬其他 Sheet 寫入權限；DEC-092 不等於寫入授權。 |
| **DEC092-RISK-CAP-FORMAL-APPROVAL** | GATE | DEC092-RISK-CAP-FORMAL-APPROVAL：Risk Cap 正式核准前「建議總持股水位」須誠實顯示「尚未核准／無法判定」，沿用 RC-VISIBILITY／C2b 狀態；PRODUCTION_WRITE_APPROVED=False 不變。 |
| **AB4R-HI5-NOTICE** | GATE | AB4R-HI5-NOTICE：AB-4w 送 HI-5 Gate 時須先以商業語言告知客戶 Sheet 會多一張 strategy_class 分頁、寫入端須寫純文字；blocked 待 AB-4w（HI-5 High Gate）。 |
| **NEWUI-HIGH-HI1-6** | GATE | NEWUI-HIGH-HI1-6：HI-1~HI-6（行動語彙、逐檔加碼金、三維出場與買賣語意、再平衡與葡萄串、寫入類與 Sheet CRUD、推播入口）須分批另走 High Gate，原 HOLD 維持。 |
| **ME-P2** | GATE | ME-P2：👤 我的 P2（建立／rename／刪 Sheet、組合與觀察清單與持股列 CRUD）未授權，屬寫入面 High，須 DEC-083 後另行指派並走 HI-5。 |
| **SHEET-LOGOUT-SECRETS-DEFAULT** | OPEN | SHEET 綁定殘留：登出後 secrets 預設 Sheet 仍生效是否違 Q5「登出全清」（待客戶判斷）、兩通道不一致、Drive 清單殘留、短字當 Sheet ID、舊網址 ?sheet= 還原、側欄壞連結殘留。 |
| **SHEET-ISSUE-CONSUMERS** | OPEN | SHEET-ISSUE-CONSUMERS（P1）：New UI2 已用 L1 reason code 一致揭露，持有頁沒有缺口；sheet_issue／portfolio_issue／watchlist_issue 三欄的 consumer＝Legacy New UI（`page_find`／`page_hold`／`page_me`）與 Old UI（`src/ui/tabs/portfolio_status_bar.py`），UI2 不用；Old UI 部分依 DEC-019 排除、Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV）；剩下的問題＝資料與設定頁的 active_sheet 是靜態敘述，與持有頁敘述不一致，待 GPT 裁範圍。 |
| **LOGIN-URL-SSOT** | OPEN | LOGIN-URL-SSOT：登入網址組法仍多份（oauth_state.build_login_url 僅👤我的用，側欄 app 登入鈕與 portfolio_binder.render_login_cta 各自組）；真 OAuth 屬 R7 原 Gate，收斂為單一入口待指派。 |
| **FUI-STAGE-F** | HOLD | Headless Decision Digest（Canonical Services→Snapshot→Rules→Risk Cap→System Action→Digest；§31 欄位、Scenario A–D 測試）；R7 明載 Stage F／caller 既有 HOLD 不變；需 Opus 5.5＋High、decision_digest.v2＋獨立 QA。出處 DEC-122／R7。 |
| **FUI-STAGE-H** | OPEN | 跨頁一致性驗收（同一 market context、Risk Cap blocked 不得輸出無限制 Add 含推播、術語統一）；R7 要求跨頁結論一致；待 Stage G 後。出處 DEC-122／R7。 |
| **FUI-RISKCAP-ALERT-PRIMITIVE** | OPEN | Risk Cap alert 兩態文字（⬜ Risk Cap 無法判定／🔴 Risk Cap 超限·禁止新增曝險）元件，文字須異於「取得失敗」；Q1 數值 Gate 前不得掛頁、不得接數值。出處 DEC-122。 |
| **FUI-GROUNDING-RISKCAP** | OPEN | 現行 decision_digest_grounding G1–G6 為封閉句型，不涵蓋自由結構輸出；Stage G 須另建結構化 grounding（不違 Risk Cap、不產生禁用 action／偽 probability／虛構 Rule ID）；Risk Cap 封鎖須在 System Action 上游生效。 |
| **NUI2-PREVIEW-APP-MANUAL** | OPEN | 部分被 #1199 c7580080171 取代：本人截圖轉錄已證 Streamlit Cloud 有 my-stock-dashboard · main · app_ui2.py 之 app（證據範圍僅 repo／branch／main file，不含部署 SHA、runtime 健康、公開性）；「建 app」不再待客戶。仍 NV：secrets 複製、OAuth redirect URI（不重問客戶，依查重先於索取由 AI2 查證）。DEC-123 Q1=A。 |
| **NUI2-PORT-PREREQ** | OPEN | NV：Old UI 業務邏輯前置 PORT（OLD-1～6、8；Old UI 一字不改、新建＋parity）、risk_cap_gate→L0、cruise_or_gap→Aggregator、compact／markup 解耦；禁整包搬舊 guard_chip 誤用、Gemini 直呼等。進度待查。 |
| **NUI2-REAL-FEED** | OPEN | NV：preview_feed 為 FAKE，真 feed（原樣帶出既有 L3）已 partial（A 批只接台股加權指數與市場位階）；動作欄依 Aggregator，C（OAuth／Sheet）為持有／我的真資料前置；禁為 Preview 建第二套 pipeline。#1308 已改入口一律 Real，其餘欄位現況待查。 |
| **NUI2-COMPONENT-GAP** | OPEN | NV：Gate §6 元件缺口（chart container、Risk Cap alert Danger、Positive chip 用例、Digest／Rule Registry viewer、標的雙模式、持股表／System Action 分組、市場圖表）原樣 open，需對齊 R7 五頁；expander 層級已被 DEC-128 S41 取代。 |
| **NUI2-G6-G7-G8-G11-G12-PENDING** | OPEN | Gate §9 守衛待落地：G6（Risk Cap 不得 unrestricted add）／G7（Single Action Authority）隨 Aggregator 與持有 VM、G8 手機第一屏量測隨各頁、G11 路由毒化隨 cutover、G12 術語隨各頁。 |
| **MKT-RB-DRAWDOWN** | HOLD | 「回撤／市場風險」無大盤層定義，不得與 Risk Cap／指標危險度合併（DEC-071）；待 TW-DEFINITION。P3。 |
| **MKT-RB-INTL-DEFINITION** | GATE | 「國際趨勢」正式定義與 11 維度構成未定義；客戶定義前保持「⬜ 尚未定義」，不得自組多空公式／scoring／Risk Cap／action／probability。DEC-125。 |
| **NUI2-ME-ACCOUNT-REAL-GATE** | GATE | 真 Google OAuth、Sheet 讀寫、portfolio／watchlist／strategy 寫入與 secrets 全未做；屬 OAuth security／credential／Sheet 寫入，須 Opus 5.5＋High 並另開 Decision Gate；依賴 Sheet 單一 SSOT（UIX-ME-SHEET-SSOT）。R7 真 OAuth／持有／寫入維持原 Gate。 |
| **NUI2-REALFEED-FILE-ERROR-UNSURFACED** | OPEN | NV：get_macro_regime 的 file_error（Risk Cap 新舊檔讀壞）snapshot 只留布林 has_file_error、畫面不呈現；Preview 不跑更新鏈，實務走 strict raise。P3。 |
| **NUI2-PREVIEW-CLOUD-STATE-FILES** | OPEN | Streamlit Cloud Preview 容器 CWD 與 macro_state.json／risk_cap_state.json（不在 git）是否存在未驗；Preview App 建立後實機查看。依賴 NUI2-PREVIEW-APP-MANUAL。P2。 |
| **NUI2-REALFEED-SG-01-PREVIEW-REFRESH** | GATE | Stop Gate：Preview 🚀 是否觸發 refresh_macro_now（連網＋寫 risk_cap_state／macro_state＝Risk Cap runtime 寫入）；推薦 (a) 維持冷啟動誠實呈現；需客戶裁示才可動（mapping §6）。 |
| **NUI2-REALFEED-SG-REGISTER** | GATE | 其餘 Stop Gate 候選（SG-05 目前曝險、SG-06 Risk Cap 數值、SG-07 動作欄／W-10、SG-08 Forward EPS／Fair Value、SG-09 OneBrain／Digest、SG-10 位階 as_of、SG-11 OAuth nonce 寫入、SG-12 五桶 L3、SG-13 候選因子）；命中即停該項並送 A／B／C＋推薦。mapping §6。 |
| **NUI2-AUTH-CONTRACT-GATE** | GATE | New UI2 無正式 auth contract（ui2_account 僅開發面 FAKE）；真實 auth 架構（OAuth、session、token、Sheet／Portfolio selection contract）須 Opus 5.5＋High Decision Gate，不得先設計。R7 OAuth／持有／寫入維持原 Gate。DEC-130。 |
| **BL-L2062** | HOLD | WORKFLOW-SLIM-AUDIT-1：19 個 workflow 瘦身待 UI2 正式切換、死碼 Removal Gate 時併入重啟並對當時 main 重驗；現不稽核不刪不停用。risk_cap_history_poc／risk_cap_wif_negative_r5(WIF)未經明確風險接受絕不刪；兩支 push YAML 守衛不得放寬。客戶 Issue #1119 comment 6768487486。 |
| **DEC180-UI2-REGIME-STATE-FILES-PUBLISH** | OPEN | NUI2-PREVIEW-CLOUD-STATE-FILES／市場位階狀態檔（macro_state.json、risk_cap_state.json）仍被 .gitignore 排除，Cloud 全新部署不存在，位階恆「尚未載入」；改由 cron 發布 data_cache 屬資料發布與 WIRING-GATE，待客戶裁示，不新增 cron／Secrets。NV：現況未重驗。 |
| **G-F2** | OPEN | G-F2：客戶隱私 Gate——是否允許 OneBrain 授權明確後唯讀使用私人持股；預設 NO PRIVATE HOLDINGS；研究前須定單人／多人部署、專用最小唯讀權限、as_of、授權／撤銷與身分隔離；不得取用任何帳戶／Sheet／OAuth／Secret。DEC-232 是否部分涵蓋待確認（RR1206-CARD-7）。 |
| **O1-1315-NB-3** | OPEN | O1-1315 殘餘：👤 頁 metric_card_html ticker escape 無端到端測試（惡意 ticker 來自 Sheet 回讀）；operable 單獨 on_logout／DRAFT_TEXTS 逐字凍結／槽屬性無測；DEC-230 標題「正式採認」字面誤讀 nit；檔數 17→18 nit。非阻擋。 |
| **P3-COPY-RESIDUAL** | OPEN | P3-COPY-RESIDUAL：頂部固定列「Active Sheet／帳號尚未提供」、🎯持股頁／OneBrain「Real 功能尚未開放」、🗂「登入與 Sheet 尚未開放」、💼產業曝險槽 HOLD_PRIMARY_REASON 已讀到持股仍寫未開放之誤導字樣；任何 Copy 變更走 Copy Gate（核准人＝GPT（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人））。GPT c7574516879 Q9／A1-Q9（AI2 轉述）：資料頁 `data_overview.active_sheet` 只接既有 Sheet 狀態（同源 `_spec`，零新字串）；頂部狀態列「Active Sheet ⬜ 尚未提供」固定占位（`src/ui2/components/html.py` L717）本案不動，與頁內「已連線（唯讀）」並存（👤 頁既有同型先例），另案處理（動五頁共用元件＋證據重產＋Copy Gate）。 |
| **P3-G05-REALDATA-1** | OPEN | P3-G05-REALDATA-1：真實 Sheet 欄位、>6 列、長代碼下 390／1440 版面未量（#1334 工具為合成，須標「合成非真資料」）；持股槽版面與真 Cloud／OAuth／Sheet 未驗；有觸發才做。owner P1。 |
| **RR1206-CARD-2** | OPEN | RR1206-CARD-2：M3 持股真讀（GCP OAuth／Cloud secrets／enabled／登入，DEC-232 窄範圍）；10 步已交付（c7448983423），等客戶回報，不重問；AI2 先查既有完成回報（DEC-234）。涵蓋 M4 真通知／帳號／寫入（DEC-224 HOLD）。 |
| **R7-S10-ME-LAUNCH-AUTH** | OPEN | R7-S10-ME-LAUNCH-AUTH：「我的」功能上線序及 Auth／G1；Auth／OAuth／Sheet 原 Gate，真持有讀寫仍 HOLD。owner P1／G1→GPT。 |
| **ME-WF-5-4-PARTIAL-SIGNOFF** | OPEN | P1：👤我的頁第一批文字線框（`docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md` §5.4 候選池＋綜合決策，#1509，main ca863ced）客戶已部分簽核（#1199 c7516073050；DEC-240，已登記；§5.4 已於 #1513 就地取代為「部分核准」，守衛 `tests/test_ui2_active_contract_docs.py::ME_WF_PHRASES` 同步改錨並加舊讀法負控），核准範圍僅版位與七項原則（見 DEC-240）。保留原 Gate、不放行：候選生成、詳細篩選／欄位、資格判準（公開研究母集、DEC-215 可評分全集、DEC-218 持有全集、私人清單不得直接等同）、金融公式、Copy、auth（`NUI2-AUTH-CONTRACT-GATE`）、提醒與稽核細節（`R7-ALERT-HYSTERESIS-PARAMS`）、資料權利、正式資料與 AI 接線、桌機具名 HOLD、部署；不是 UI 施工授權。線框圖內欄名與標題仍為示意、欄位未核（`sed -n '352p;376p' docs/vnext/NEWUI2_WIREFRAMES_2026-11-02.md`）。owner AI2（原線框 owner）。 |
| **R7-THEME-URL-1422** | OPEN | R7-THEME-URL-1422：客戶核准唯一網址白名單 theme∈{light,dark}；實作 #1435 已合併未驗收。已覆蓋（#1505／#1510，main 98bbb000）：`tests/test_ui2_theme_url.py` 59 項（含 M12 突變負控、AST 只讀寫 theme 鍵）與 ui2-browser 的 M8 首繪色序列 old→new、左導覽 64px 兩主題（重跑 `python -m pytest -q tests/test_ui2_theme_url.py`；`UI2_BROWSER_LANE=required python -m pytest tests/test_ui2_drawer_browser.py -m ui2_browser -k "m8 or left_nav"`）。未驗＝手機實機、Streamlit Cloud 部署版首繪（本機／CI 為 Chromium headless）、刷新／換頁／OAuth 清參數的真機行為；M8 判準不對明亮色下判斷、不宣稱無閃爍（該缺陷已由 #1515 修，見完成索引 `R7-THEME-DARK-FIRSTPAINT-FLASH`）。M12④ 限制：拿掉冪等判斷以不變量覆蓋。來源：O1 留言 #1199 c7514671919。owner P1／D／O／G。 |
| **THEME-CONFIG-BASE-DARK-FIRSTPAINT** | GATE | P1：`.streamlit/config.toml` 第 1～6 行 `[theme]` 區塊 `base = "dark"`、`backgroundColor = "#0e1117"`（FACT，重跑 `sed -n 1,7p .streamlit/config.toml`）；R7 §2 預設為明亮，明亮預設用戶首繪先暗後亮（INFERENCE，P1 根因計畫、AI2 派工 C-BL-BATCH-1208 轉述；實機未驗＝NV）。全域 theme 設定屬 Decision Gate：不施工、不改 `.streamlit/config.toml`，需客戶／GPT 裁示方向後另派。鎖定檢查（FACT）：`git grep -n "\.streamlit" -- tests scripts .github` 命中僅為測試在臨時目錄自寫 config.toml 與 secrets 路徑字串，無測試讀取或鎖定 repo 的 [theme] 值；同檔 `toolbarMode` 屬 `NUI2-P1-TOOLBAR-CLOUD-UNVERIFIED` 的 cutover Gate，不併入。Producer／Consumer 無。owner 客戶／GPT。 |
| **SEC-URL-SHEET-ID-SHARE** | HOLD | SEC-URL-SHEET-ID-SHARE：分享網址可能帶既有 ?sheet=（Sheet ID，來自 oauth_state 既有行為）；只登記不施工，評估前不動網址、oauth_state 或分享行為。owner G1／D1。 |
| **NAV-PERSIST** | OPEN | NV：新增 OPEN：我的頁 active 組合選定僅存 session，是否持久化（網址參數或 Sheet 設定；寫入屬 High＋客戶核准）待評估，併 SHEET-LOGOUT-SECRETS-DEFAULT／R7 §2。 |

## 3. OneBrain、四軸與 Digest

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **VN-16** | OPEN | 證據、理由與資料血緣呈現（Approved Backlog）；與 R7 §3 證據母集／OneBrain ledger 併看 NV。owner：客戶指派。 |
| **VN-17** | OPEN | provenance／as-of／freshness 帶到決策與畫面（Correctness-Tech Debt）；與 R7 §3 四軸健康、C2a 契約併看。owner：總管。 |
| **DH-WHY-FRED-LAMP** | OPEN | DH-WHY-FRED-LAMP：「憑什麼」FRED 健康燈監測 fetch_fred，但 16 燈 CPI/DGS10/FEDFUNDS 走 fredgraph.csv，造成假綠燈（§1 資料健康誤導）；待指派，改併 R7 資料與設定四軸；現況（B1 02:06Z，經 AI2 親核）：UI2 consumer 0；假綠燈在 Legacy New UI `page_why:651`（Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV）；非 DEC-019）；CPI／DGS10／FEDFUNDS 實走 `macro_snapshot` fetch_*_block Tier0 fredgraph.csv，`fetch_fred` 另供 risk_radar／tw_macro；Gate＝8 項擴充（FRED 類）＋FRESHNESS_POLICY 新 key；恢復條件＝GPT 核擴充／UI2 us10y 接線（`real_canonical:624`）／非 UI consumer 顯示健康；恢復第一步＝fetch_*_block 回傳標準化命中路徑欄＋紅測試（fetch_fred 綠、fredgraph 失敗⇒不得綠） |
| **AB1-ACTION-TEXT-RULE-BINDING** | OPEN | AB1-ACTION-TEXT-RULE-BINDING：ActionRef.text 與 rule 分支碼、Fact.text 無綁定，Digest 層放行「行動文字與規則不對應」，AB-2a 逐字轉述無法把關；待 AB-1／AB-2b 前補綁定。 |
| **AB2A-SYMBOL-PATTERN-REVIEW** | OPEN | AB2A-SYMBOL-PATTERN-REVIEW：SYMBOL_PATTERN 為保守白名單，新代號格式（含 ^ 指數、底線）一律 bad_symbol 使整份 Digest 降級；新增代號種類時須覆核。 |
| **AB2B-INTERFACE-NOTES** | GATE | AB2B-INTERFACE-NOTES：AB-2b（OneBrain AI 輸出）介面備忘——structural_failure 無對應 G id 須自行映射、句型選擇權與忠實轉述殘留風險；blocked 待 AB-2b Decision Gate，不得自行設計 prompt／傳輸／金鑰／用量。 |
| **AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK** | OPEN | AB1-STOCK-PATH-AND-TAKE-PROFIT-RANK：個股換股動作（無分支碼、無 Q4 rank）與 flag_take_profit（衛星≥15%）相對 Q4 順序與是否納入 Digest 未定；blocked 待客戶 HI-3 範圍裁示。 |
| **AB4R-WIRE-BUILDER** | OPEN | AB4R-WIRE-BUILDER：把 build_holding_keys／read_strategy_classes 唯讀接進 AB-1 builder（需改策略輸入、決定 Digest 是否揭露未分類）；手動 strategy_class 在 AB-4w（HI-5）核准前不寫入。 |
| **P1R-FIVE-BUCKET-L3** | OPEN | P1R-FIVE-BUCKET-L3：五桶 worst-of／key alerts 彙總只在 L5 tab_macro_v2（build_rows／bucket_summary／overall_verdict），計算核心在 L2；須下沉 L3 供 headless Digest 使用。 |
| **P1R-DIGEST-HEADLESS-ASSEMBLY** | OPEN | P1R-DIGEST-HEADLESS-ASSEMBLY：headless canonical Digest 組裝點——市場段依賴 session warroom（今天頁更新為唯一寫入點）；須改不讀 st.session_state 的組裝點。 |
| **P1R-DIGEST-V2-A1..A8** | OPEN | P1R-DIGEST-V2-A1..A8：Digest 加性 v2（provenance／freshness 兩軸、STALE、candidates、risks、持股數值 facts、coverage N/M、excluded_count、RuleRef 對回 SSOT，含補回 AB-0 欄位）；不得加 confidence。 |
| **P1R-AI-EXIT-LEGACY-CLEANUP** | OPEN | P1R-AI-EXIT-LEGACY-CLEANUP：AI 出口 legacy 清理（build_ai_summary prompt／出口、LINE、週報、push_daily_signals／ai_judgment legacy）；P2，隨 OneBrain 單核心落地。 |
| **P1R-P7-WF-CHANGE-RANK** | OPEN | P1R-P7-WF-CHANGE-RANK：AI 投資總結「主要風險1~3」／Brain「最大1~3個變化」選取規則無正式規則，不得由 AI 自創；須線框與客戶裁示（W8），併 OneBrain 基本滾動前瞻。 |
| **FUI-STAGE-G** | HOLD | OneBrain Runtime（只讀 Digest、provider-neutral、Shadow first、grounding gate、確定性 fallback）；Stage F 合格前不得開始；付費呼叫另經 Secret／Cost／Provider Gate。出處 DEC-122／R7 §6。P1 下游稽核（#1199 c7617868561，main acefc454，零改碼）：#1698 的 release／basis 新狀態目前不流入 OneBrain／digest（生產 caller 0），相鄰邊界皆 fail-safe（非 FreshnessStatus／DataStatus 型別回 undetermined，OK 須 applicability_checked 才 no_block），無現行 bug；未來接線風險＝RELEASE_DUE／NOT_YET_PUBLISHED 被映成 MISSING 而丟失「已到期未取得／尚未到期」語意、digest 的 MissingReason 無對應值、各處 UNDETERMINED 詞彙大小寫不一。接線前置候選（非現行施工，OneBrain real caller HOLD 解除時才適用）：C-1 單一映射表 `ReleaseState → (DataStatus|None, freshness axis, MissingReason|None, reason 文字)` 明列四狀態、禁預設分支、窮舉測試；C-2 區分「已到期未取得／尚未到期」須新增 MissingReason（動 shared 契約，待 GPT 裁）或以 source_states 旁帶、reason 原樣透傳；C-3 負向對照（RELEASE_DUE／UNDETERMINED 輸入不得計分、不得 no_block）；C-4 舊 UI「本季」說明入 UI2／Copy Gate 清單（UI2 用「年初至今累計」）。 |
| **FUI-FOUR-STATE-MAP** | OPEN | NV：四態語意層 helper（UI_STATE_META 十態＋Digest DataStatus→四態；L1 字樣常數）；shared/ui_state 已有 UI_STATE_META，Digest 對映是否完成待查，並與 R7 §4 功能級降級對齊。 |
| **FUI-DIGEST-INDUSTRIES-SECTION** | OPEN | Digest 新增 industries 段（產業矩陣既有欄位，禁產業趨勢結論）、raw／normalized、candidates 全量；隨 Stage F。 |
| **FUI-ADHOC-RESEARCH-DIGEST** | OPEN | 單檔 ad-hoc 研究用 session-only Digest 變體（不持久、不併入 canonical）；隨 Stage F／G。 |
| **FUI-ONEBRAIN-VOCAB-GATE** | GATE | OneBrain outlook／signal_consistency 值域（撞 DEC-092 Q2、DEC-105 2A、G8）隨 Stage G 線框與 AB-2b 送客戶 Gate。 |
| **FUI-HOLD-GEMINI-DIRECT** | OPEN | NV：page_hold ⑦ AI 戰情總結直呼 gemini_call（無 Digest／grounding）違反契約 §15；Stage G 替換為 OneBrain。main 在 src/ui/views、tabs 已無此呼叫，現況待查。 |
| **FUI-PROPORTIONAL-ACTION-RULES** | GATE | 比例 Action（減碼 1/2、全出）須先有正式規則＋驗證＋回測／Shadow＋Decision Gate（DEC-053）；完成前 UI／Digest／OneBrain／推播禁映射或產生。 |
| **NUI2-ALLOC-RENDER-DEPENDENCE** | OPEN | allocation_service 的 register_conflict 揭露文字隨舊頁 section_mid 有無 render 而不同（建議持股數字不受影響）；Stage F 設計時處理，未經客戶 Gate 不得改舊 UI／service。P2。 |
| **NUI2-DATA-HEALTH-FIELD-GAPS** | OPEN | NV：資料健康度欄位 retrieved_at、source health、proxy／estimated 在 canonical 無，屬資料契約缺口，UI 批不得自行新增；盤點後缺者送 Decision Gate（Opus 5.5＋High）；與 R7 §3 四軸對齊；資料健康度欄位表須將「狀態(Data State)」與「接線(Capability)」兩軸欄位分離，同列同時需要兩者時必須拆欄（DEC-130；`⬜ 尚未接線` 不是 Data State，見 PROJECT_RULES 第 30 節；兩軸欄位分離為現行義務）。P2。；【併入自 NUI2-PLAN1007-METADATA-NO-L3（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：R7 四軸新鮮度接線前須先判定 metadata.json 的 L3 唯讀入口；UI2／L5 不得直讀 L1。併入 NUI2-DATA-HEALTH-FIELD-GAPS。NV |
| **NUI2-DIGEST-DATAHEALTH-XREF** | GATE | OneBrain 整合 data health／freshness：Digest 是否增 data health 區塊（schema 變更）；需 Opus 5.5＋High Gate，另案 Decision Gate，隨 Stage F HOLD。DEC-128 (13)-8。 |
| **DIGEST-F-ONEBRAIN-G-MIN-PLAN** | GATE | Digest F／OneBrain G 最小驗收：P-4 已併 #1128；P-1 其餘、P-2、P-3、OneBrain Stage G 未啟動，待客戶裁示(AI 推薦 P-4 後接 P-1，非裁示)；暫列 cutover 前置。DEC-158⑤、DEC-159。 |
| **BL-L2103** | OPEN | Cloud UI2／真機驗收仍 NV；WORKFLOW-SLIM-AUDIT-1 的 HOLD 屬 BL-L2062（Issue #1119 已關閉）；P-4 完成≠Stage F／C1～C7 通過。#1124～#1126 已關閉未合併、ETF Managers 已移除(DEC-188)。owner 客戶／總管。 |
| **I1144-DG-A3** | GATE | Digest A3 配對一致性（light==REGIME_LIGHT[regime]）：未授權、獨立 Gate；不得夾帶進 A2。owner 客戶。 |
| **DEC178-AGENT-SECOND-CANDIDATES** | OPEN | 候選（未授權）：Investment Logic、OneBrain、GitHub Auditor 三 Agent 為第二批候選；須客戶另授權並同步守衛白名單與 PROJECT_RULES 第 34 節。owner 客戶。 |
| **BL-L3102** | OPEN | WORK-OB-UI-DELTA：前提已失效——FAKE Audit 摘要僅存在 tests/fixtures/ui2_scenarios.py，依 R23.177 No-Fake 產品殼只有 Real，Audit expander 為 ⬜ 空殼；改為「Real 殼 Audit＝⬜ 空殼，依 R23.177 對帳；Cloud／實機 NV」（AI2 pool 16:45Z，O1 交接驗收）；原 #1233 CLI 已 PASS 不重跑；owner O1／D1 唯讀驗收（Work 交接 c7581270667 15:56Z）；Cloud deployed SHA 不可辨識＝NV，不得宣 PASS；不得宣稱 OneBrain 已可 runtime 使用。 |
| **RR1206-CARD-7** | GATE | RR1206-CARD-7：持股／OneBrain（G-F2、P3-LENS-SCOPE、Stage F 單一 caller 授權；OB-ASSEMBLER-FULL-INPUT-INVARIANT）；要動公式或接線前才出；G-F2 先確認 DEC-232 是否部分涵蓋。 |
| **UI2-LEGACY-LABELS-SYNC** | OPEN | UI2-LEGACY-LABELS-SYNC（P3）：頁內舊稱殘留（data_page.py:171「動作權威＝💼 持股」、real_canonical.py:664「持股頁與 OneBrain」）落於 sha 釘 baseline／golden，現行裁定 A＝不動；改字須客戶明示核准走 DEC 四步，不得改測試掩飾；全站殘留清單 NV。 |
| **FOURAXIS-AXIS-AGGREGATION-OPEN** | OPEN | FOURAXIS-AXIS-AGGREGATION-OPEN（P2）：四軸軸級聚合口徑未決，現維持 B（軸級不給狀態，只列計數＋scope＋逐列狀態）；改 A／C 須先 Decision Gate 並補 O1 (c) 測試；不得以新聚合態繞過「並列、不合成」。 |
| **R7-S10-SUMMARY-FIELDS** | OPEN | R7-S10-SUMMARY-FIELDS：摘要與 OneBrain 輸出欄位對映；項數／句數僅呈現候選非硬上限，原更嚴 Copy 保留；經 Copy／Contract Gate。owner A1／B1→GPT。 |
| **R7-4AX-PG-B** | OPEN | #1441（2ca97948）資料集日期契約草稿＋引擎隔離負控已合併；G1 終 head 737ed039 已 PASS（c7487002290）；main 後驗與 GPT 驗收 NV；全 repo 仍無四軸 producer，驗收未終前四軸值維持未知。契約檔現況：共同口徑（候選 C）、Q36 發布節奏列與 §7 來源參數表已依 GPT c7581270667 為現行；B1 c7612270074 工程建議（候選、未裁示、不入契約正文）：①取數預算紀錄納入契約（現僅 TWSE 兩端點有帳本硬界線）；②快照 write-once 並以抓取時間標記、不假設數值不變。owner AI2／B1。 |
| **R7-IMPL-UNVERIFIED** | OPEN | P1：已實作未驗收（merged 不等於完成）：S1 #1406 左導覽、S2 #1412 頁名、S3 #1404／#1407 頁底單一 OneBrain 槽（手機實機觸控 NV）、#1435 主題網址（見 `R7-THEME-URL-1422`）、#1438 跨頁返回（見 `R7-RETURN-KEYS-1426`）、#1447 外觀／通知偏好、四軸純計算層（#1381／#1383／#1400／#1401／#1403／#1413／#1416；無 production producer）。P1 實跑驗收（2026-12-09，基準 R7 dd6fb3f5；Streamlit 1.59.2＋Chromium，browser lane 189 passed（另 1 failed＝T17 版本斷言缺 UI2_EXPECT_STREAMLIT 環境變數，非產品；T17 已帶 UI2_EXPECT_STREAMLIT 雙版重跑：1.59.2／1.56.0 各 190 passed／0 failed〔#1199 c7568485645〕；仍 NV＝Safari／Firefox／iOS／手機實機觸控；GPT 最終產品驗收未做）＋AppTest／單元 420 passed）：S1 #1406、S2 #1412、S3 #1404／#1407、#1435、#1438、#1447 六項 PASS、無產品差額；NV＝手機實機觸控、Safari／Firefox／iOS、THEME-CONFIG base=dark 首繪；GPT 最終產品驗收未做（出處 #1199 AI2 回存）。#1425 零 AI 呼叫守衛：`tests/test_ui2_r7_nav_names_and_zero_onebrain_runtime.py`（#1507＋#1511＋#1512＋#1524，main 82ec70e3；重跑 `python -m pytest -q tests/test_ui2_r7_nav_names_and_zero_onebrain_runtime.py`，本機 38 passed）已覆蓋 R7 §6「點擊前零呼叫＋瀏覽／翻頁／跨頁跳轉／搜尋不自動呼叫」，網路層 15 層攔截（原 8 層：Session.request／Session.send／HTTPAdapter.send／urllib3 urlopen／urllib3 connect／urlopen／http.client／getaddrinfo；#1524 新增 7 層：urllib3 PoolManager.urlopen／HTTPSConnection.connect、OpenerDirector.open、socket.connect／connect_ex、gethostbyname／gethostbyname_ex；`_LAYER_LABELS`＝`_OLD8_LABELS`＋`_GAP5_LABELS`，`git grep -n -E "_OLD8_LABELS|_GAP5_LABELS" -- tests`）＋AI SDK 載入偵測＋3 個可重跑突變；15 層負控皆斷言「該層自己」的事件前綴（G1 R2 逐層刪該層 setattr，15 層各有對應負控轉紅，還原後整檔 38 passed；PASS＝#1524 留言 c7525332147，head dcbb5735；G1 自跑，本批僅重跑 38 passed）。未覆蓋＝①「有效快取可展示；重複查詢／重新分析先核版本，無實質差異沿用」（R7 L58）**語意尚未實作（NV），不是缺測試**：UI2 路徑無 AI 結果快取、無版本鍵比對或沿用分支（A1 只讀查證；重跑 `git grep -n -i -E "gemini|anthropic|call_ai|ai_service|generate_content" -- src/ui2 app_ui2.py src/services/ui2` 與 `git grep -n -i -E "version|hash|digest_id" -- src/services/ui2/four_axis_vm.py` 皆 0 命中，本批已重跑）；OneBrain 槽僅 VM 靜態渲染（`src/services/ui2/four_axis_vm.py::_onebrain`）；實作須經原 caller、權利、額度 Gate（Stage F／caller HOLD），不得自行解鎖；現行測試能釘住的只有「重複查詢零 AI 呼叫」；②點擊後行為與「原 caller／權利／額度 Gate」（Stage F／caller 仍 HOLD，NV）；③`st.expander` 展開（AppTest 不能觸發）：OneBrain 槽無 expander＝不適用；SHOWN_FOLDS 展開不觸發 rerun 測試在 #1578；④手機實機觸控；⑤剩餘未攔截面（#1524 後）：(a) curl-cffi 走 C 層，15 層皆攔不到——`requirements.txt` 列 `curl-cffi`（`grep -n curl-cffi requirements.txt`），`src／shared／app_ui2.py` 無直接 import（`git grep -n -E "import curl_cffi|from curl_cffi" -- src shared app_ui2.py` 0 命中，僅註解／docstring 提及）；C 層是否真攔不到屬 G1 INFERENCE，本批未實測；(b) IP 直連只比對主機名、不命中（NIT）；(c) httpx／aiohttp 未安裝、`src` 無 import（`git grep -n -E "^\s*(import|from) (httpx|aiohttp)" -- src shared app_ui2.py` 0 命中），僅做載入偵測：`AI_SDKS` 清單含 httpx、**不含** aiohttp（`sed -n 223p` 該測試檔），而檔頭 docstring 第 20 行寫成兩者皆由 AI_SDKS 守住，與清單不符＝本批發現的 NIT，未改測試。測試強度待改善（O1 SHOULD，不阻擋）：`AI_SDKS` 以頂層名比對含 `google`，日後載入 `google.auth` 會誤紅；「未預載」案在同程序已載入 `anthropic` 時會紅。來源：O1 留言 #1199 c7515292876（#1511）、c7516395529（#1512）、G1 c7525332147（#1524 R2）；覆蓋範圍以 O1 逐項核對為準。owner：P1／A1 驗收。 |
| **NUI2-P3-DIGEST-DYNAMIC-IMPORT-BLIND** | OPEN | NV：於 NUI2-EVIDENCE-COVERAGE-PREFLIGHT 加一句：Digest 閉包守衛為靜態 AST，不涵蓋動態 import／barrel 轉發；Digest builder 缺位階完整說明／指標明細／lookup 基本面估值欄，OneBrain 批須先對照 §8 清單，未證實前不得宣稱可讀完整資料。 |

## 4. New UI2／R7 畫面與文案

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **PQ-C3-1** | OPEN | 舊 UI station_cards／etf_tab_dividend_station 與新 UI page_hold 加碼措辭／計數說明、持股與觀察清單同代號兩列之文案 spec gap；未給推薦，舊 UI 凍結（DEC-019）；待客戶裁示或隨舊 UI 移除。出處 AUD-C3-FU (b)(g)(h)。 |
| **AUD-C10** | OPEN | VIX≥30 時 page_hold 並列「建議持股上限 10%」與 235「崩盤加碼 50%」方向相反無仲裁（投資語意）；未送題，須客戶裁示並附推薦；畫面調整須先線框。owner：客戶；出處 Data Gap Audit，2 組驗證。 |
| **AUD-C3-FU** | OPEN | AUD-C3 後續：(a)暫停加碼推播不可見 (c)digest reds 含觀察清單🔴 (d)VIX 行與加碼段並存 (e)p04 測試欄位檢查變弱 可自主排；(f)switch_in 未排除強制停利標的待判；(b)(g)(h)舊 UI 文案與去重屬 PQ-C3-1 送題。owner：總管／客戶。 |
| **AUD-C8** | OPEN | allocation_decision cap 理由字串仍列「三大硬否決紅線：薩姆／PMI／外資期貨」，但 Sahm 輸入恆 None（no_source），宣稱與事實不符；單一安全修法（改文案）可自主排入。owner：總管；與 AUD-C28／DH-SAHM 併看。2026-12-09 consumer 稽核排除（P1）：SYSTEM_RISK_CAP_BASIS 字串僅經 AllocationDecision.drivers／Cap.reason 至 Legacy New UI（`page_today`／`page_hold`）與 Old UI（`section_traffic_light`／`section_cross_ai`），新 UI2 僅取 REGIME_LABEL／get_macro_regime，非 UI 輸出 0；且 tests/test_d4_wording.py 逐字釘住；Old UI 部分依 DEC-019 排除、Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV）；owner 總管；恢復條件＝客戶解除舊 UI 凍結或新 UI 引用 drivers。 |
| **AUD-C28** | OPEN | 卡面「必要與選用訊號皆已評估」與薩姆從未評估並存，貼近「無誤導」；須告知客戶並視需要送題改文案。owner：總管→客戶。 |
| **CV1-RC-07** | OPEN | 客戶2026-10-15 MSG1 §18 LINE／Telegram 三類推播（防守／機會／趨勢警報）與 §26 最終產品原則（不做更多資料指標卡片Gate，逐步演進至 Decision History）之未來研究方向；任何施工前走 Decision Gate，不預設為 Batch。owner：客戶；與 R7 §8 提醒、LINE V1.1 併看。 |
| **CV1-FU-05** | OPEN | AI 層／通用免責文案（S1-6 §3.3/§3.4、ai_judgment／weekly_review_prompt／ai_structured_summary、各 tab 免責）寫「不給買賣動作」，Action Layer 落地時未區分模型自述與轉述正式 Action，可能自相矛盾；設計批處理。owner：總管。 |
| **VN-11** | OPEN | 投組脈絡（含現金視為資產）決策研究候選（G1、G3）；R7 §7 V1.0 僅基本配置曝險。owner：客戶。 |
| **VN-15** | OPEN | 支持證據、反證、已知未知並列研究候選；R7 §6 已要求支持／反證，另核 NV。owner：客戶。 |
| **VN-19** | OPEN | Attention Inbox 需注意事項收件匣（Gate G1 觸發門檻）；R7 §8 站內提醒承接部分範圍 NV。owner：客戶。 |
| **VN-20** | OPEN | Web／Mobile／LINE 共用 Attention 語意研究候選（G6?）；R7 LINE 屬 V1.1。owner：客戶。 |
| **VN-24** | OPEN | 投組真實曝險與 Thesis 集中度研究候選（G1）；R7 V1.1 八面向風險。owner：客戶。 |
| **VN-25** | OPEN | 候選標的相互比較研究候選（G1）；R7 標的頁比較已列需求 NV。owner：客戶。 |
| **VN-32** | OPEN | 情境分析研究候選（G1）；DEC-022 情境試算限制；R7 V1.1 What-If 唯讀。owner：客戶。 |
| **VN-35** | OPEN | Quiet Mode 降低打擾安靜模式；與 R7 §8 遲滯／冷卻併看 NV。owner：客戶。 |
| **VN1-MT-LEGACY-GAP** | OPEN | 舊 UI 大盤／總經功能新版未接清單：NDC 景氣領先指標、外資連買、hot_money、PCR 數值、v4 check_macro_veto 數值、risk_radar、中國 OECD CLI、classify_long_term_regime；只登記，接回須先線框且客戶指派，舊 UI 不刪不改。owner：客戶。；【併入自 BL-L835（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 VN1-MT-LEGACY-GAP：補列舊 UI 大盤能力「全球資金流向、全球風險雷達（接前先判 V-RADAR-1）、櫃買」；櫃買無既有 fetcher，新來源屬 Decision Gate，須客戶裁示；補時只放原始數值、勾選才載入，不帶 Risk-on/off 合成標籤與雙速合議。 |
| **UIM-INVENTORY** | OPEN | UIM-INVENTORY：盤點舊 UI 功能與判讀邏輯（含個股健檢、互動控制、舊大盤缺漏能力）→對映 R7 五頁或明示不承接（須客戶確認）→Coverage Matrix→獨立 QA 能力遺失驗收；為舊 UI 移除 Gate 前提。；【併入自 P1R-STAGE-D-CARRYOVER（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 UIM-INVENTORY：Coverage Matrix 須逐項涵蓋 DEC-089（客戶 2026-10-26）核准能力 G2/G3/G4/G5/G6/G7 與 D-n 項（含 D-21 初篩涵蓋率警示、缺值不當 0、「未判≠沒事」、只帶代號不帶結論），逐項標落點／已落地／客戶裁示作廢；不得隨舊排程消失。；【併入自 NAV1-DEFAULT-MISSING-CAPABILITIES（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 UIM-INVENTORY：須額外對映「預設模式取不到、僅 legacy=1 可達」六項：今天頁、憑什麼（資料體檢＋AI 問答）、工具箱（資料診斷）、組合管理 CRUD、ETF 分頁、總經深度（板塊資金潮汐、產業熱力圖）；任一未對映或未經客戶確認不承接，不得過 UIM-REMOVAL-GATE。 |
| **P2R-P4-QA-UNVERIFIED-987** | OPEN | PR #987 QA 未驗項：真資料／冷啟動、手機實機、Safari／Firefox、Streamlit 1.57–1.58、淺色主題、hover、gap 渲染；需真實瀏覽器或部署環境實測後回寫。owner：客戶或可連線環境。 |
| **P5-V2CARD-BOTTOM-OVERLAP** | OPEN | NV：手機 v2「選股結果」卡底部與下一行貼合約 10px（main f2a6a8a 即有）；v2 卡 HTML 屬 DEC-111／112 保護，另批評估於 TARGET_LAYOUT_CSS 補留白。D1 推論已取代待複驗。 |
| **FUI-STAGE-I** | OPEN | 真資料／手機驗收（Desktop／Mobile 真機、Cold Start、Partial、Stale、API／AI Failure）；夾具不足，需客戶或可連線環境；依 R7 §9 驗收。別名 NUI2-ACC-REAL-DATA。 |
| **FUI-NAME-SEARCH** | OPEN | NV：即時查一檔支援股票名稱搜尋（stock_names 只有 code→name）；是否納入 R7 標的頁查詢待確認。 |
| **FUI-VALUATION-HISTORICAL** | OPEN | NV：歷史估值區間圖（capability map T16，critical），純歷史呈現，357 倍數帶屬 HI-3 禁。是否由 R7 標的頁承接待確認。 |
| **FUI-GATE-DENSITY-TEXT** | OPEN | NV：Visual Fidelity Gate 增 Decision Density／Text Reduction 可測判準；P2，是否沿用至 R7 驗收待確認。 |
| **NUI2-NEWUI-SEMANTIC-TEST-PORT** | OPEN | Legacy New UI 約 130 個語意守衛測試須先改寫成 UI2 presentation-contract 測試並轉綠，原測試才可隨 Legacy 退場；逐檔表已產（`docs/vnext/NUI2-NEWUI-SEMANTIC-TEST-PORT_PER_FILE_TABLE_2026-12-11.md`，已隨 #1691 併入 main（80b5c143）；A1）：A 127 檔／16,831 筆＋B 26 檔／1,303 筆＝153 檔／18,134 筆（本口徑取代下方早先盤點之檔數／筆數）；P=1（card_blank_line_guard→UI2 `field_row_html` 空白行缺口，實測成立，已於 #1691 修並合併：`src/ui2/components/html.py` 空白行收合，`tests/test_ui2_field_row_blank_lines.py`、`tests/test_ui2_html_blank_lines_all.py`）／C=15／N=137；第一切片 #1691（page_hold 語意守衛，已合）；第二／三群（page_today／page_find）UI2 已覆蓋、零新增；退場前須處理：三檔讀 Legacy 原文改字面凍結、兩全 repo 守衛剪清單；待複核 14 檔見表§3。早先盤點（A1，origin/main，2026-12-10，唯讀）：Legacy New UI＝`src/ui/views/*`＋`src/ui_v2/*`（Old UI tabs／etf／pages／render 不在內）；A 類（測試直接 import 這兩處）128 檔／17,502 筆（`pytest --collect-only -m ''`，含參數化）；B 類（無 import、以路徑字串讀 Legacy 原始碼）26 檔／1,498 筆；C 類（泛掃或僅提及）13 檔，非 Legacy 專屬、不屬移植範圍。A＋B 154 檔機械啟發式分類：原始碼掃描 90、AppTest／行為 38、單元／呼叫 26；被引用最多：page_hold 67、page_today 50、page_find 33、page_inspect 28、page_why 24。UI2（`src/ui2`、`src/services/ui2`、`shared`、`app_ui2.py`）不 import Legacy（Architecture Gate §9 G4，grep 證實）；Legacy 唯一 production caller＝`app.py` 的 `?ui=1`（lazy import）。NV：哪些真是呈現語意守衛須先移植、與 UI2 守衛的一對一對應均未做（分類為機械啟發式、非人工判讀）；「約 130」口徑（檔數 128？）待 AI2／GPT 確認，筆數遠大於 130。重現：以 import 與路徑字串兩條 regex 掃 `tests/**/test_*.py`（簡化 grep 版得 127／24，以 python 版為準；腳本見 A1 回報）。計數口徑差異：A1 128／26 vs D1 AST 126／32，NV，待口徑統一。 |
| **NUI2-CAPMAP-3COL** | OPEN | NV：Capability Map 擴 Old→Legacy New→UI2 三欄，隨各頁批更新；R7 五頁後是否改欄待確認。P2。 |
| **NUI2-AGGREGATOR-IMPL** | OPEN | NV：System Action Aggregator（L0 system_action_contract＋L3 system_action_aggregator，測試 A-T1～A-T10 已在 main）；M-A3～M-A6、A-T11 與 consumer 接線未完成，非 QA PASS；Opus 5.5＋High。DEC-222。 |
| **NUI2-ACC-MOBILE** | OPEN | 手機驗收：390×844 第一屏摘要、主圖明細與頁底分析（R7 §2；不得解讀為整頁無垂直捲動）、手機截圖在前；依 R7 五頁與 R7 §9（GPT c7553553115）；保留獨立具名驗收。 |
| **NUI2-ACC-DESKTOP** | OPEN | 桌機驗收：1440×900；依 R7 五頁。 |
| **NUI2-CUTOVER** | OPEN | NV：一次切成正式 default（Migration／Cutover Contract §1；G11 毒化）；前置為 Q4 鏈各關＋Aggregator M-A3／M-A4；原為四頁，須對齊 R7 五頁。 |
| **NUI2-ROLLBACK** | OPEN | 切換後保留 ?ui=1（Legacy New UI）、?legacy=1（Old UI）回滾一行；先刪程式禁止。隨 Cutover。 |
| **NUI2-REMOVAL-GATE** | GATE | Old UI 與 Legacy New UI 各自送 Removal Gate（Freeze §19 ∪ DEC-083 E 段，NUI2-CAPMAP-3COL）；正式切換後才可提；承 FUI-STAGE-J（含 critical 7 列未解）。 |
| **NUI2-W10-CONFLICT-DISCLOSURE** | OPEN | NV：W-10 過渡契約——Aggregator 完成前市場頁舊警示須標 source／scope、不得冒充 System Action／第二套動作權威，與持股頁衝突並列揭露，不自選一邊；守衛含字樣黑名單與並列 DOM 斷言。待 Aggregator M-A4 結案。出處 DEC-123。 |
| **NUI2-W4-CONTEXT-LIMIT** | OPEN | NV：W-4 標的頁 context row 只能輕量 chip，不得搶過查一檔／基本面／估值；市場技術訊號不得成為單一股票主判斷；守衛為 DOM 順序＋chip tone 斷言。需對齊 R7 標的頁。 |
| **NUI2-W5-WATCH-NOT-ACTION** | OPEN | W-5：🟡 留意無正式 action code 時不得升格成持股動作；暫停加碼計入「今日需處理」（Aggregator A-T3）。待 Aggregator 接 consumer。 |
| **NUI2-SERVICES-INIT-EAGER** | OPEN | src/services/__init__.py eager import 使 Preview 行程連帶載入 L1／Legacy 渲染模組（G2／G4 守衛抓不到）；修法需動既有套件改 lazy，需 Gate；評估前不得在 Preview 引入網路取數。登記非動工授權。 |
| **NUI2-CSS-STREAMLIT-INTERNALS** | OPEN | ui2 shell css 用 Streamlit 內部 class .block-container，升版可能失效；升 floor 時重量測。P3。 |
| **NUI2-TEST-COUPLING-FLOOR** | OPEN | test_ui2_registration_and_boot 子類化 test_macro_v2_tab 的 floor 守衛私有 API；若既有守衛擴掃 app_ui2.py 可簡化。P3。 |
| **NUI2-ACC-REAL-DEVICE** | OPEN | 手機真機驗收（Streamlit Cloud Preview 部署後、真機＋真登入）；依賴 NUI2-PREVIEW-APP-MANUAL，須發 Manual Action Gate。；【併入自 NUI2-NAV-SAFE-AREA（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】底部導覽釘 53px，iOS 安全區、橫向、360px 以下、真機 Safari 未處理未測；併入 NUI2-ACC-REAL-DEVICE。P3。 |
| **NUI2-NOT-APPROVED-LITERAL-REVIEW** | GATE | 「⬜ 尚未核准／無法判定」為混合字樣；New UI2 已封鎖，Legacy 是否拆字須客戶 Gate（字樣逐字不改）。DEC-124。 |
| **NUI2-CAPABILITY-MARKER-CUTOVER-ZERO** | OPEN | cutover 前 production 預設 VM 須 0 個「⬜ 尚未提供」capability marker；現守衛為原始碼允許清單，須補 runtime 斷言。依賴 Aggregator、REAL-FEED、cutover。 |
| **NUI2-VIEWPORT-FAKE-ONLY** | OPEN | 殘餘三點（A1 19:55Z 盤點，不改碼）：(1) 生產資料字串長度需外網（沙盒 TWSE／TPEX／FinMind 403）＝NV；(2)「無 Preview banner」＝首屏少一列，餘裕單向變大，非新風險；(3) Cloud 外框高度屬部署環境。既有證據：`docs/vnext/newui2_realfeed/viewport_measurements.json`（results 19 筆）＋`docs/vnext/newui2_realfeed/official_market_day_optin_measurements.json`；#1267 已做 Real 三視窗。維持 OPEN。 |
| **NUI2-NAV-DOM-COUPLING** | OPEN | 導覽 CSS 依賴 .st-key-*、radiogroup label、:has()；Streamlit 升版或 Firefox／Safari 可能失效；升版時重跑 tests/ui2_viewport。P2。 |
| **NUI2-VIEWPORT-CI-LANE** | OPEN | NV：真瀏覽器 viewport 測試為 slow、無 Chromium 時 skip（非通過）；CI slow lane 是否具備 Chromium 未確認。P2。 |
| **NUI2-VIEWPORT-M8-NOISY-RED** | OPEN | 「拔掉頁底留白」變異以 Playwright 例外轉紅而非以斷言轉紅；可選改以 JS scrollTo 操作。P3。 |
| **MKT-RB-UI2-MARKET-PLAN** | OPEN | NV：台股／國際趨勢於 UI2 市場頁承接＝兩主軸佔位＋「⬜ 尚未定義」；不新增第三第四主軸、趨勢定義與 Aggregator 契約核准前不接 real data。需對齊 R7 市場頁。 |
| **MKT-RB-NAMING-MJ-FIELDS** | OPEN | mj_grade 等欄位名（dividend_station、page_inspect）；使用者可見字串已中性，New UI2 VM 不得沿用 key 名。P3。 |
| **NUI2-MAIN-RISK-REAL-FEED** | OPEN | NV：今日主要風險目前只有退化／護欄句（DEC-117 Q6 逐字）；真風險項（燈色＋桶名＋燈名＋方向）未接線。依賴 REAL-FEED。 |
| **NUI2-COLD-MAIN-RISK-READING** | OPEN | Wireframes「主要風險冷啟動不出列」與 DEC-117 Q6「尚未載入」須外露並存；單組解讀為仍外露灰色退化句（推論），總管複驗確認，衝突交客戶。P2。 |
| **NUI2-MARKET-DESKTOP-3TILE-CSS** | OPEN | 桌機三 tile 依賴 display:contents 與屬性選擇器；Streamlit 升版／Firefox／Safari 未測，升版時重跑 tests/ui2_viewport。P3。 |
| **NUI2-TARGET-SEARCH-FUNCTIONAL** | OPEN | NV：標的頁搜尋框／CTA 原為 disabled 示意，名稱搜尋、真查詢與研究 workspace 其餘區塊未做；#1257／#1297 已接公開查一檔與本機日K，其餘待確認，對齊 R7 標的頁。 |
| **NUI2-ME-SIGNEDOUT-CLASSIFICATION-REVIEW** | OPEN | 「尚未登入」語意歸類（確定的連線事實 vs Unavailable）單組判讀待覆核；字面「⬜ 尚未登入」已由客戶 DEC-129 採用，字樣擴充見 NUI2-AUTH-STATUS-TEXT-GUARD。P2。 |
| **NUI2-MARKET-REFRESH-CTA-ORDER** | OPEN | NV：市場主更新 CTA 在實作中排第一屏最後，與 Wireframes §2.1／DEC-117 Q5（CTA 在今日結論之前）順序不一致；是否採實作順序待客戶或總管判定；需對齊 R7 市場頁。P2。 |
| **NUI2-ME-DUP-LOGIN-BUTTON** | OPEN | signed-out 時「Google 登入」按鈕出現兩次（主 CTA 與帳戶動作列），待客戶驗收確認；必要時動作列略過同名項。P3。 |
| **NUI2-MARKET-CTA-DESKTOP-PLACEMENT** | OPEN | NV：桌機 CTA 實作為頁首與結論間獨立緊湊列，與 Wireframes §2.2「頁首列右側」非逐像素等同；客戶驗收看截圖，若要求同一水平線＝後續小修；需對齊 R7 桌機版面。P3。 |
| **NUI2-VIX-TWO-PATHS** | OPEN | VIX 同一事實兩路徑（📊 session macro_info 3mo vs 💼 fetch_vix 6mo 無 as_of），跨頁 value／as_of 可能不同；UI2 接 VIX 前須擇唯一 canonical 入口。依賴 NUI2-PORT-READINESS-L3。P2；現況（B1 02:08Z，經 AI2 親核）：三處兩傳輸——S `fetch_vix_block`（yfinance 3mo，有 date／source／fetched_at＋vix_validity）、F `fetch_vix`／`_latest_vix_close`（Chart API 6mo，只回 float）、R risk_radar；UI2 ⬜、OneBrain 0、MCP 0；F 合法 consumer＝push_holdings_daily；canonical 候選＝S；F 有限壞值（≤0／>100）→None 已合併 #1614（main 400ea582；G1 指出 ±inf 不得放寬 Z51／Z52，保留）。GPT c7574516879 Q6 已答：同意單一 canonical interface、相同觀測與單位的單一校驗／舍入（內部保留原精度），S 僅候選，不核准 Yahoo／取數權利；以來源正式終值／交易日曆驗證，不把在途棒當日終；16:15 ET＋緩衝僅候選，假日／提早收盤／時區與發布實證後才固定；未證時以最後合格值及日期／缺漏狀態或 Missing，不給平靜／加碼假結論。進度：#1640（Q6 Phase 0＋2：vix_canonical L0 介面無 consumer＋R 路徑壞值→無資料；#1633 已併入，D1 PASS；在途未合併）；兩路徑對 ±inf 呈現不同（既有分歧，AI2 通知）：station `_latest_vix_close` 刻意保留 inf、交 Z51／Z52 判「資料異常」（main 現況，已讀碼）；radar `_signal_vix_level` 於 #1640（Q6 Phase 2，在途 Draft，未合併）後把 inf 視為 ⬜ 無資料；收斂歸 Q6 單一 canonical 介面（Phase 1）；Phase 3（S 路徑全精度比門檻）GPT c7576681276 Q16 已答（題目 #1199 c7572586166）：全精度內部保存不等於核准改正式 Risk Cap 比較；19.96／19.99／29.99 證明原 S 比較行為會放寬，故 S 正式門檻比較及原 Cap 不動，B1 統一原精度資料契約、顯示舍入與各 consumer 比較政策分離，做同輸入邊界對照、校驗及負控，待原金融 Gate 裁定比較／舍入順序，不自行選較鬆結果；現況 S `fetch_vix_block` 先 round(.,1) 再由 `allocation_service.vix_veto_cap` 比 20／30，F／R 以全精度比，±0.05 帶內三路徑矛盾，如 29.99→S Cap10%／全精度 Cap30%；Phase 3 局部 HOLD，Phase 0–2 合法獨立修補續行）；Yahoo 兩傳輸權利、UI2 VIX 接線仍屬原 Gate |
| **NUI2-TWII-TWO-PATHS** | OPEN | 台股同一事實兩路徑（twii_ohlcv.parquet vs readiness taiex）；接 readiness 時須對帳或擇一。P3。 |
| **NUI2-REALFEED-SG-02-SPREAD-DEF** | GATE | Stop Gate：「利差」無 canonical 欄，10Y-2Y／10Y-3M／M1B-M2 選一＝新資料定義，送 Decision Gate。 |
| **NUI2-REALFEED-SG-03-PMI-DEF** | GATE | Q40 已裁（GPT c7581270667【12/11 Q40 PMI產品定義裁定】）：「PMI／景氣」卡採 6100 製造業 PMI 欄，景氣對策信號與 NMI 分立不混用。現況＝A 管線（代理 is_proxy=true、停在 2026-10 metadata，依 DEC-062 Q5 只展示不計分、不觸發正式風控）；目標＝B 官方嚴格解析，合法取得、資料／發布／取得時點、版本、嚴格解析、失敗與回滾驗證齊備後依原 Gate 單一切換；A、B 為同一資料集，不顯示兩個競爭正式值；A 僅在逐用途權利及 I1144-WIRING-GATE 已核後作具名過渡唯讀來源；is_proxy=true 須明示代理、資料月、取得時間、產出 run、UNDETERMINED／過期狀態；未核合法展示或接線前 UI2 維持尚未提供。DG-LIC、STK-6100-ACQ-NV、DEC-181 凍結、I1144 正式接線、PROXY-SEMANTICS 原 Gate 不解除。owner B1／P1，QA O1／D1／G1。 |
| **NUI2-REALFEED-SG-04-CANDIDATE-FACTORS** | GATE | Stop Gate：🎯 精選摘要／候選 Top 10 因子組合無 canonical 定義（UI 表單 vs cron 全因子 vs 每月凍結 picks），送 Decision Gate。 |
| **NUI2-PORT-READINESS-L3** | OPEN | NV：VIX／US10Y／DXY readiness 側車編排在 L5 page_today.load_macro_readout；UI2 接須新 thin L3＋parity，值僅存於 🚀 更新後 session（受 SG-01 限制）。Opus＋High。P1。 |
| **NUI2-PORT-CONCLUSION-CLAUSES** | OPEN | NV：今日結論子句 page_market.regime_clause／danger_clause（L5）→ L3＋parity；L0 build_market_conclusion 可 reuse；併 NUI2-CONCLUSION-REAL-FEED。P1。 |
| **NUI2-PORT-MAIN-RISK** | OPEN | NV：今日主要風險選列 build_market_risks／hero_risk_*（L5）→ L3＋parity；併 NUI2-MAIN-RISK-REAL-FEED。P1。 |
| **NUI2-PORT-INDUSTRY-RANK** | OPEN | NV：🎯 產業 Top 5 排序 rank_industries（DEC-121 Q1=A；L5）→ L3＋parity；資料用 session-free 的 get_sector_flow_view，預設參數會讀 gsheet／holdings 禁用。P2。 |
| **NUI2-PORT-INDICATOR-TILES** | OPEN | NV：16 項指標逐格判態 indicator_state／build_indicator_tile（L5，禁沿用「訊號可信度」字樣 W-9）與指標危險度 overall_verdict（Old UI，OLD-2）需 PORT。P2。 |
| **NUI2-REALFEED-NEXT-SESSIONFREE** | OPEN | NV：下一批候選（零 I/O 或 session-free）：👤 Rule Registry、System Information、🎯 產業對映；每項需 mapping 增列＋G2F 白名單具名擴充，待客戶指示。P3。 |
| **NUI2-REALFEED-WARROOM-CONTRACT-INTEGRATION** | OPEN | 若 UI2 與 app.py 同行程（warroom 存在），get_macro_state 可能回 is_loaded=True 而 regime=unknown，validate_regime_fact 判契約違反；整合前須確認組合在 canonical 契約下是否合法，合法才擴 validate，不得默默放行。P2。 |
| **NUI2-REALFEED-CONTRACT-ISOLATION-RULE** | OPEN | 契約違反處置＝讀取期隔離（該欄紅色 Unavailable＋log、他事實照常），純轉換仍 raise；實作組判斷待覆核，總管／客戶可推翻。P3。 |
| **NUI2-P1-L0-EXPLAIN-WITHHELD** | OPEN | NV：L0 regime_arbiter 兩段客戶裁示原文含 DEC-074／075 與 macro_state.json，與「Human UI 無工程字樣」衝突；P1 以 render policy（html.shown 不畫）處理，VM detail 逐字保留；是否另設人話版需客戶覆核。P2。 |
| **NUI2-P1-DETAIL-COPY-REVIEW** | OPEN | P1 將 reason／disabled_reason 改寫成人話後 VM detail 不再含原工程原因；新措辭未經客戶看過，待客戶覆核；若需人話＋debug 雙欄屬 VM schema 變更，先過 Gate。P2。 |
| **NUI2-P1-TOOLBAR-CLOUD-UNVERIFIED** | OPEN | UI2 CSS 隱藏 stToolbar／stAppDeployButton／stMainMenu 僅在本機 1.59.2／1.56.0 驗過，Streamlit Cloud 未驗；不動 .streamlit/config.toml（client.toolbarMode 屬 cutover Gate）；部署後目視。P2。 |
| **NUI2-ACTIVE-CONTRACT-INDEPENDENT-AUDIT** | OPEN | NV：對 DEC-128 取代清單 S21～S35 與 Active Contract 做第二組獨立稽核（grep 全 repo 找仍描述舊 L2／L3 為現行規格的殘留，反向掃描豁免句）；結論前不得宣稱已無牴觸。獨立 QA（非撰寫組）。P1。 |
| **NUI2-TESTS-PENDING-UI-CORRECTION** | OPEN | NV：仍斷言舊 presentation 的測試清單（登記於 test_ui2_active_contract_docs::PENDING_UI_CORRECTION_TESTS；現登記 tests/test_ui2_real_feed.py 的 _why_regime、test_regime_unloaded_is_not_evaluated_with_the_l0_explanation、check_cross_page_regime）；P1 已移除部分，P3／P6 後須同步移除，禁 xfail／skip 隱藏。因 P3／P6 已被 R7 取代，清單需重新核定。；【併入自 BL-L1585（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】NV：併入上條 NUI2-TESTS-PENDING-UI-CORRECTION（T_new_7 桌機 Account Area 斷言是否隨 R7 五頁導覽作廢，須明文處置）。NV |
| **NUI2-AUTH-STATUS-TEXT-GUARD** | OPEN | NV：為「⬜ 尚未登入」在 ui2_contract text.py 字樣表建立明列許可項，維持 DEC-124 三軸互斥與「未知字樣 raise」，不放寬守衛、不新增第 6 態（DEC-129）。P2。 |
| **NUI2-COMMENT-DOCSTRING-SYNC** | OPEN | 註解與 docstring 仍描述 L1／L2／L3 摺疊或 Preview 控制 expander 為現行（models.py SectionVM／TargetVM、_page.py 等），待 UI 批同步；src 零變更只登記。P3。 |
| **NUI2-DOC-LEGACY-TESTS-LABEL** | OPEN | Legacy 測試（test_uim_market_page、test_p4_1／p4_2、test_p05_why_v2_cards 等）檔頭標「Legacy-only，不是 New UI2 active contract」；任一測試被碰時順手標。P3。 |
| **NUI2-DRAWER-CI-BROWSER-LANE** | OPEN | ui2-browser-gate 已併 pr-check.yml；是否設為 main branch protection required check 需 repo 擁有者於 GitHub 設定，AI 無權限查證(NV)；未確認前不得宣稱 required 生效。 |
| **NUI2-TOPNAV-VIEWPORT-HARNESS-GAP** | OPEN | measure_viewport.evaluate 單獨抓不到「FAKE/Real 標示被截斷/消失」；補 .ui2-banner 缺失判紅與 .ui2-top1__mode scrollWidth>clientWidth；改檔須重生 4 份 viewport JSON，不得降門檻。#1055 QA。 |
| **NUI2-TOPNAV-BROWSER-TEST-MARGIN** | OPEN | ui2-browser 測試數門檻(pr-check.yml tests<40)餘裕極小；新增測試為先，不得為過關降門檻。現測試數 NV。#1055 QA。 |
| **NUI2-TOPNAV-320-LAST-ITEM-MARGIN** | OPEN | 320 寬第 5 項右緣餘裕僅 0.3px；第二列加 padding-right／scroll-padding，不得動 p2_nav_margin_160。#1055 QA。 |
| **NUI2-TOPNAV-SOURCE-HASH-SCOPE** | OPEN | viewport evidence source_hash 僅涵蓋 src/ui2、app_ui2.py、measure_viewport.py，未含 shared/ui2_contract 與 src/services/ui2；評估納入(需重生 JSON)。P3，#1055 QA。 |
| **BL-L1896** | OPEN | 批次候選池 0 檔 note 寫「資料不足 0 檔」實因快照無年增率；miss_reason 不分「無資料」與「缺月」。P3 文案誠實性；#1083 G1 是否已涵蓋 NV。 |
| **BL-L2142** | OPEN | DataStatus 六態與 schema candidate 五態措辭不一致，未裁決；瀏覽器／viewport 測試未跑（沙箱無 Playwright）。NV owner 客戶。 |
| **I1140-PRICE-WORDING** | OPEN | 卡片層價格不合格字樣沿用 _UNREADABLE_TEXT；專用文案屬 L1 文字常數，客戶要求才做。owner 客戶。 |
| **I1140-SECTOR-CRON-SCOPE** | OPEN | n_excluded_foreign_ccy／n_unclassified_stock_days 為上次 cron 範圍統計非全歷史；接線 Gate 重審文案。owner 總管。 |
| **DEC174-N3-PARTIAL-MAP** | OPEN | 板塊 completeness 的 partial／unknown 不在 FieldState 五態（DEC-124），無映射無測試；接線前須先有映射設計，涉畫面先出文字線框。owner 總管。 |
| **DEC174-VG1-FAKE-REAL-LOOK** | OPEN | FAKE 與 Real 標示第一列樣式相同、複驗 R4 併入；Visual Gate 候選，須先文字線框＋推薦理由，GPT 核准前不寫 UI code（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；R7 後是否仍適用 NV。owner GPT（Visual 一般版面）。NV |
| **DEC174-VG2-FAKE-ACCOUNT-CONFLICT** | OPEN | FAKE 👤 預設 signed_in 與頂列「帳號尚未提供」並置；Visual Gate 候選，須文字線框，GPT 核准前不修（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）；R7 後是否仍適用 NV。owner GPT（Visual 一般版面）。NV |
| **DEC174-CAPMAP-GAP-RECON** | OPEN | CAPMAP 24＋8 列缺口是否屬 cutover 必要項由客戶決定，裁示前不新增承接；重新對帳以當時 main 與 R7 重算。owner 客戶。NV |
| **DEC176-REVERIFY-R1R5-CANDIDATES** | OPEN | 複驗紅隊候選 R1 🎯 閒置查詢摘要重複兩次（畫面結構）、R2 橫幅宣稱位階為真資料、R3 🗂 原因句沿用 🎯；皆只分類，涉畫面須先線框；R7 後是否仍適用 NV。owner 客戶。NV |
| **DEC177-UI-DATA-FRESHNESS-OVERVIEW-V1** | OPEN | 已合併未驗收：首屏 A（DEC-190）與 B 預設收合（DEC-209，#1234 52b628e6）；Cloud deployed SHA／實機 NV，增量唯讀驗收（WORK-UI2-CLOUD-DELTA）待。owner O1／D1 唯讀驗收＋客戶核可（原 owner 客戶／Work；Work 交接 c7581270667 15:56Z）；Cloud deployed SHA 不可辨識＝NV，不得宣 PASS；O1 本機 AppTest PASS（e9d432b5；AI2 pool 16:45Z），Cloud deployed SHA NV，維持 OPEN。NV |
| **DEC177-FRESHNESS-IMPL-DECISION-SHEET** | OPEN | 裁示單 Q1=A／D-5(DEC-190)、Q6(DEC-209) 已裁；Q2、Q4、Q5、Q7 是否已裁未核；R6／R7 後以現行 🗂 規格為準。owner 客戶。NV |
| **UI2-1107-ACCEPTANCE-LEDGER** | OPEN | UI2-1107-ACCEPTANCE-LEDGER（Issue #1107 已於 2026-11-28 整併入 #1199 M7 並關閉）：Gate1 部署 commit 與 Cloud 設定頁、Gate3 手機首屏（Cloud 實例）、Gate4 Reboot 前後與部署端 parquet 比對皆 NV；最終整體驗收時一次完成，現在不向客戶索取（DEC-211／DEC-234）。另（DEC179-DPE6-CLOUD-CONFIG-INPUT，DPE-6＝B Input Gate）：未收到 Cloud App 設定頁（Repository／Branch／Main file path／部署觸發方式，不含 Secrets）前，不得宣稱部署追蹤 main 最新提交，亦不得宣稱 Cloud 自動部署或不自動部署（客戶口述 main／app_ui2.py／需手動 Reboot 仍 NV）。 |
| **BL-L2887** | OPEN | #1208 PR1 QA 低嚴重度殘留：shared/ttls.py:18 docstring 仍寫「經理人」；etf_render.py 弱勢度 docstring 殘留「淘汰不適任經理人」；etf_tab_ai.py AI prompt 句仍以經理人措辭（文案 owner ChatGPT）；Cloud 殘留 /tmp/st_cache/etf_manager_history.json NV。P3，再動該檔時處理。 |
| **BL-L2902** | OPEN | etf_tab_single._ERR_NAV_ALL_TRIED 常數無 caller 與 elif _is_active 不可達分支為死碼，被 TestGptFinalCopy 原始碼字串測試釘住；日後清理須同步改測試。P3，觸發＝再動該檔。 |
| **BL-L2930** | OPEN | A11Y-F1：導覽 radio 的 accessible name 為「● 」（::before content 被計入），螢幕閱讀器念成符號而非頁名；修法牽涉導覽 CSS 與符號載體（選中不只靠顏色），須 ChatGPT 簽核，觸發＝下一次動導覽。 |
| **BL-L2933** | OPEN | A11Y-F4：「尚未載入」與「尚未評估」兩措辭並存，是否統一須 ChatGPT 決定（文案凍結範圍，不得自行統一）。 |
| **BL-L2972** | OPEN | UI2-OFF-1：ui2_page／scenario／account／target_mode 被舊 session 或外部寫成未知值時 get_*_page_vm raise ValueError（Fail Loud）整頁崩潰；UI 路徑無法產生，不為此加降級畫面，若要友善降級屬新畫面須 ChatGPT 簽核（併 UI2-GAP-DIRTY-SESSION）。 |
| **BL-L2973** | OPEN | UI2-OFF-2：「檢查連線」理論最長約 32 秒，期間區塊內無忙碌提示；加 st.spinner 屬新增視覺元件，須線框草稿先行。未實測。 |
| **BL-L2985** | OPEN | UI2 N1 切頁後捲動位置未重置：降為 P2 已知限制（方案 A，不施工）；現無不需 JS 的緩解，UI2 零 JS 守衛不得以 JS 繞過；重啟條件＝使用者真實困擾顯著增加或提出可驗方案，另開 UX／安全 Gate。 |
| **BL-L3017** | OPEN | LOOKUP-MVP-G2F：G2F allowlist／UI2 接線／Visual Gate。Decision Gate。 |
| **BL-L3030** | OPEN | UI2-GAP-D2：日 K 日期僅 regex 檢查、不查曆法（如 2026-02-30），一行縱深防禦即可；待授權，不施工。 |
| **BL-L3031** | OPEN | UI2-GAP-D3：日 K 極端數值（巨大／極小有限正值）無範圍檢查；範圍屬 L0／業務決策，另案 Domain Gate。 |
| **BL-L3033** | OPEN | UI2-GAP-G6：INCOMPLETE_BAR 時卡片仍 OK、日 K 灰態，現為釘住的設計；是否改口徑待總管裁示。 |
| **BL-L3035** | OPEN | UI2-GAP-G8：FAKE 軸「資料」頁含真探測；待裁示，不施工。 |
| **BL-L3036** | OPEN | UI2-GAP-G9：FAKE 軸固定欄位無 FAKE 前綴；待裁示，不施工。 |
| **WORK-UI2-CLOUD-DELTA** | OPEN | WORK-UI2-CLOUD-DELTA：owner O1／D1（Work 交接 c7581270667 15:56Z）唯讀檢查 Cloud Preview 部署版本可辨識性與 #1232 文案差額（現況 NV〔D1／O1〕，AI2 pool 16:45Z）；Cloud deployed SHA 不可辨識時不得宣 PASS（標 NV），不得改 Cloud／Secrets；先以功能指紋（🗂「各項明細」）取證，最終驗收才請客戶貼非敏感欄位或核准 Reboot。 |
| **LEGACY-CHART-A-GREY-WORDING** | OPEN | LEGACY-CHART-A-GREY-WORDING：legacy 圖 A 灰字「讀不到（…壞檔…）」用詞不精確，新字串屬文案 Gate，或隨 Old UI 移除結案。 |
| **BL-L3087** | OPEN | UI2-RESID-DUP-FUTURE-PRIORITY：最新日重複＋未來日時優先走灰色「無法判定」而非 #1202 紅色專用句（無數字外洩）；建議補測試釘優先序（tests-only 候選），待 Decision Gate，無授權前不動。 |
| **BL-L3256** | OPEN | #1319 市場頁 L2 M11／M12 文字線框草稿已合併（docs-only）；核准人拍板（依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）與後續 UI 施工狀態 NV，未拍板不得寫 UI code。owner B。 |
| **P3-G05-TABLE-1** | OPEN | P3-G05-TABLE-1：持股列改真表格＋欄名中文化屬版面與 Copy 異動，須先出文字線框送客戶審批，目前不施工；「只有表頭」是否設計如此 NV。 |
| **R7-S10-RULES-WINDOW** | OPEN | R7-S10-RULES-WINDOW：研究視窗、正式買賣及配置規則／門檻／費稅／風控、樣本量與回測標準、通知渠道與部署；未核公式只研究觀察、不自動交易。owner GPT／客戶。 |
| **R7-S10-COPY** | OPEN | R7-S10-COPY：股票 58 原因碼＋19 標籤的已核字樣（GPT c7479834491、客戶 A3 c7480644972；對照表 `docs/vnext/R7_REASON_CODE_COPY_MAP_2026-12-07.md`），**片 A 22 鍵已施工並合併**（#1530，main bf66e9b9；非作者 PASS：G1 c7528019486、D1 c7528857644；見完成索引 R7-S10-COPY-SLICE-A）。**片B 已合併**：5 鍵已核字樣（R47／L13／L15 標籤／L16／L19）＋逐字鎖 69→74 鍵＝#1559（main 6e1a9efa；D1 c7543861464、G1 c7543766882）；片B-2＝#1561（main a8d1c208；D1／G1）：R6 ①未知／④零分母、L8／L9 ②③ 分情境字樣，L15 單位未核 fail-closed（value 由 N 變 None＝顯示值，日後 renderer 排序／計算須知）；新增 `tests/test_four_axis_vm_context_text.py` 14 案，canonical 碼／狀態／公式／producer／draft 旗標不動。**仍未完成**：①L15 合法單位字樣待核（`_VERIFIED_LAG_UNIT_TEXT` 現為空；不以「交易日／平日」代）；維持 draft 及未接線，正式 Copy／VM 語意映射及原具名 Gate 待核。②逐字鎖已完成：PR #1532（main 9e45783b）新增 `tests/test_r7_s10_copy_lock.py`，寫死 69 鍵（22＋47）逐字期望值，非作者 G1 PASS（#1532 留言 c7529082015；0 MUST／0 SHOULD／2 NIT；G1 親自 6 個突變全轉紅）。重跑：`python -m pytest -q tests/test_r7_s10_copy_lock.py` → 5 passed。**仍未鎖／限制（NIT）**：片B 已核字樣已由 #1559／#1561 入鎖（鍵集合 77；L15 單位字樣因未核而未鎖）；draft 旗標測試只驗模組常數 `REASON_TEXT_DRAFT is True`、不驗逐項 `draft`（主守衛為 `tests/test_four_axis_vm.py`）。③空狀態 9 題：repo 內只有 Q3、Q6，且已凍結（`tests/test_p3_holdings_copy_frozen.py:51-52`，字串在 `shared/ui2_contract/holdings_auth.py`）；Q1／Q2／Q4／Q5／Q7／Q8 原文只在 GPT c7479834491，**NV**；Q4 另卡 `S1S3-S2`。④股票已核八鍵依 c7543625800；舊候選不作施工依據，仍未核的映射、L15單位與空態依本列①③及原Gate；不以Copy核准放行狀態、公式或掛載。**範圍**：四軸目前沒有 production 呼叫端（`git grep -ln four_axis_vm -- src app.py app_ui2.py shared` 僅 `four_axis_page_service.py`、`four_axis_vm.py`），片 A 字樣尚未外露到現行畫面，**不是**產品已交付。重跑對位：#1530 本文 `map.py`，於 repo 根目錄 `python3 map.py`，應得 甲 69／乙 8／丙 0（乙 8＝片 B 鍵；此為片 A 當時結果，片 B 落地後的對位數字以 #1559／#1561 為準，NV）。owner B1→GPT／P1；P1。`market_lens` 之 `HEADLINE_MAX_SENTENCES`／`HEADLINE_MAX_CHARS` 僅供隔離驗證，不得升格為驗收值（字數上限＝未定，不得擅填） |
| **R7-ALERT-HYSTERESIS-PARAMS** | OPEN | R7-ALERT-HYSTERESIS-PARAMS：提醒遲滯上下界、觸發／解除分門檻、連續兩次有效觀測、冷卻候選（一般 24h、機會 3 交易日、提前警戒 24h、配置 7 日曆日）；VIX 20/18 僅測試候選、不是正式風險門檻；校準候選不生效。owner GPT／客戶→B1。 |
| **R7-DEGRADE-L1L2-POPULATION** | OPEN | R7-DEGRADE-L1L2-POPULATION：功能級降級 L1／L2 判定母集與分界（必要／選備、次要／部分關鍵）未定；L0–L4 不是新 Data State，PARTIAL 非正式 State；經 Decision Gate 定義後才可顯示等級。owner GPT→B1／A1。OneBrain 槽降級詞彙在 UI2 無對應（R7 §4 功能級降級非新增狀態；UI2 現無承接用語）；定義後才可顯示 |
| **R7-ES-S5-CRON-EMPTY-NOTICE** | OPEN | R7-ES-S5-CRON-EMPTY-NOTICE：scripts/push_holdings_daily.py:160-166 _empty_notice 未分「未設定／缺分頁／空」；觸外送通知與 push_holdings 權責，維持不動，原 owner 提差額經裁示。 |
| **R7-S10-EVENT-ID-DEDUP** | OPEN | R7-S10-EVENT-ID-DEDUP：提醒事件 ID、去重與保存期（私值不外送）；逐規則核，外送／通知原 Gate 不變。owner 原→GPT。 |
| **R7-RETURN-KEYS-1426** | OPEN | R7-RETURN-KEYS-1426：客戶核准僅 ui2_ret_origin／ui2_keep_kbar_days／ui2_keep_target_mode／ui2_keep_lookup_text 四個 session 鍵；實作 #1438 已合併未驗收（同身分同 session、不入網址／持久化／log、登出清除、額外鍵負控）；含 R7-S10-LAYOUT-RETURN 各案版面／偏好機制。已覆蓋（#1508，main 92f6c74a；O1 PASS）：Playwright 真瀏覽器往返，桌機＋手機兩 viewport——離開再返回後 kbar=60 日、模式、已提交查詢文字保留；刷新回預設；真 `on_logout` 清除；網址列全程無 query／hash／保留值；4 個破壞版 launcher（環境變數 `UI2_RK_MODE`）負控；檔 `tests/test_ui2_drawer_browser.py` R7 區段＋`tests/ui2_viewport/return_keep_launcher.py`；重跑 `UI2_BROWSER_LANE=required python -m pytest tests/test_ui2_drawer_browser.py -m ui2_browser -k r7_return_keep`（需 Playwright）。已補（#1514，main a60d54e8；G1 同 head PASS、兩版 53 passed、CI 5/5）：設計稿 §6 M3（已提交文字保留、未提交文字不保留、查詢結果不顯示舊值、無 StreamlitInvalidFormCallbackError）、M10（1.56.0 與 1.59.2 同判準）、M12（跳轉／返回零自動外部呼叫；計數涵蓋 getaddrinfo／socket／requests／urllib／http.client，4 負控＋run>0 防空跑）已有雙版真瀏覽器測試；重跑 `git log --oneline -1 a60d54e8`；`UI2_BROWSER_LANE=required python -m pytest tests/test_ui2_drawer_browser.py -m ui2_browser -k r7_`（需 Playwright）。M1／M2／M4～M9／M11 不由 #1514 涵蓋（M1／M4 已由 #1520 補、M8／M11 已由 G1 核定既有守衛覆蓋，見下「已補（#1520）」；M9 未補），歸屬照實列：M2／M5／M6／M7 的行為層見 `tests/test_ui2_r7_return_filter.py`（AppTest；例 `test_market_period_is_kept_when_leaving_and_returning_and_is_used_for_the_snapshot`、`test_tampered_*`、`test_refresh_new_session_returns_to_defaults_nothing_persisted`、`test_new_contract_module_has_no_forbidden_capability`）與 #1508 的往返／刷新瀏覽器測試；M4（本輪 `ui2_ret_origin` 無寫入點、返回鈕不存在，見 `R7-S10-LAYOUT-RETURN`）與 M9（返回鈕版面）無對應測試；M1 基線記錄、M8 守衛、M11 DEC-137 證據**未逐項重核＝NV**；未驗不稱完成，#1438 整體仍未驗收。另（SHOULD2）測試含大量固定 `wait_for_timeout`（800／1500／2000 ms），CI 紅時先查時序；本機僅驗 Streamlit 1.59.2，1.56 待 CI。已補（#1520，main 95fe6c9b；G1 PASS #1520 留言 c7521614117，0 MUST、3 NIT；CI 5/5 非 G1 範圍）：M1（產品入口 `app_ui2.py` 直跑基線：預設起點→市場期間 60→持有→回、模式切「即時查一檔」→換頁→回，記錄現況＝保留）與 M4（7 步直接導覽、每頁頁上無返回控制項、launcher 狀態檔無 `ui2_ret_origin`）已補桌機＋手機真瀏覽器測試＋負控（`drop_each_run`、`stale_origin` 兩半）；G1 自做 3 個產品碼突變皆紅；兩版 `-k r7_`＝1.56.0 與 1.59.2 各 59 passed（G1 自跑，本批未重跑＝NV）；檔 `tests/test_ui2_drawer_browser.py`（`test_r7_m1_*`、`test_r7_m4_*`）＋`tests/ui2_viewport/return_keep_launcher.py`；重跑 `UI2_BROWSER_LANE=required python -m pytest tests/test_ui2_drawer_browser.py -m ui2_browser -k "r7_m1 or r7_m4"`（需 Playwright）。M8、M11＝G1 核定既有非瀏覽器守衛已覆蓋原文（M8 四組守衛＋負控；M11 DEC-137 四份＋optin 第 5 份，G1 8 檔合跑 1147 passed／3 xfailed；清單見 c7521614117）。**M9 未補**：原文以返回鈕為對象，返回鈕不存在、屬 `R7-S10-LAYOUT-RETURN`（src／客戶 Gate）；頁面層級無橫捲已由既有 `test_mobile_five_cells_fit_320_without_scroll` 等覆蓋，與按鈕無關。G1 NIT（未處理）：①`_write_state` 每輪開頭寫快照、②M4 偵測 `/返回|←/` 文字日後可能誤判含箭頭控制項、③M1 判準寫死「保留」（客戶改版需同步）。本列**保持 OPEN**：M9 未補，且 #1438 整體仍屬 `R7-IMPL-UNVERIFIED`（已合併未驗收）。其餘未覆蓋＝不存在的返回鈕（`R7-S10-LAYOUT-RETURN` 仍 OPEN）、真機。owner P1／D／O／G。 |
| **R7-THEME-NIT-OTHERPARAMS-PIN** | OPEN（部分完成） | R7-THEME 守衛補強 nit（#1435 已合併）：①以 AST 釘「不讀其他網址參數」＝已完成（`tests/test_ui2_theme_url.py` `_query_param_violations`；負控見 `test_query_param_ast_guard_negative_controls`＋`test_query_param_ast_guard_catches_whole_object_leak`）；②「不回顯」檢查擴到全部 element（main＋sidebar；含 toggle／radio）＝已完成（`test_shell_invalid_theme_value_not_echoed_in_any_element`＋負控）。**仍開放**：theme=非法時網址列保留原字串（若清除屬新決策走 Decision Gate）、_render_nav docstring 更正、css.py 舊註解（受保護 golden；牽動 DEC-137 source_hash）。owner P1／D／O。 |
| **R7-4AX-PG-A** | HOLD | R7-4AX-PG-A：DatasetDateContract 程式碼待有 consumer 才做（AI2 裁量，非 GPT 要求暫緩）；不動 FRESHNESS_POLICY／registry／RIGHTS_VERIFIED_SOURCE_AVAILABLE。owner AI2。 |
| **R7-MOBILE-TOUCH-TARGET** | OPEN | R7-MOBILE-TOUCH-TARGET：手機觸控目標偏小（實測，A1 Playwright，Streamlit 1.59.2，320／390 寬）：導覽 64／78×44；暗色開關 32×18.5；期間 radio 56.7×22.4；模式 radio 約 87×31–33；代號輸入框高 35.6；expander summary 高 38；🗂 按鈕高 40；查詢鈕約 54–58×40；原驗收無現行有效觸控門檻→不改碼；門檻題已提 GPT（#1199 c7554331534）；真機觸控 NV；改動須過 DEC-137 source_hash 證據重生。GPT 12/10（c7553553115 末段）：定案：WCAG 2.2 SC 2.5.8 24×24 CSS px 或其適用例外（GPT c7553553115 12/10），44×44 僅建議；雙版（1.59.2／1.56.0）×320／390 正式測試＋負控已合併 #1590（main 246abafc）；真機觸控 NV。A1 雙版實測（1.59.2／1.56.0，320／390）：暗色開關 32×18.5／32×20、期間 radio 56.7×22.4／61.1×25.6，皆以 24 下限（含 SC 2.5.8 間距例外）通過，無須版面變更；44 建議值需改高度屬版面異動（A11Y-F2 線框＋簽核），未啟動；兩版同元件高度不同須各判；真機 NV（#1199 AI2 回存）。；【併入自 A11Y-F2（去重，AI2 2026-12-11 裁；原列已移完成索引，義務原文如下、不改語意）】併入 R7-MOBILE-TOUCH-TARGET：🎯 模式 radio 分段切換實測 31px（即時查一檔）／33px（市場精選）<44px 觸控目標；改高度屬版面異動，須先出線框草稿、ChatGPT 簽核；NV 真機。24 下限下模式 radio 31–33px 已達標；44 建議值見 R7-MOBILE-TOUCH-TARGET。 |
| **S1S3-S3** | HOLD | S1S3-S3：持股空狀態 S3 BLOCKED，卡 Old UI 凍結（§13 D2／§39.4）；load_portfolio_tallied 禁入 UI2；恢復條件＝Old UI 解凍裁示或 UI2 合法 tally 通道設計核准。owner AI2。 |
| **PS-APPEND-ONLY-R7-POINTER** | OPEN | PS-APPEND-ONLY-R7-POINTER（候選）：PROJECT_STATE 內 DEC-128／DEC-129 落盤段缺 R7 指標，候選於各段首加「歷史；現行讀 R7 §2／§3」，不改原文。owner AI2。 |
| **R7-NV-RATE-CREDIT** | OPEN | V1.1 八面向清單未列利率／信用；是否納入待 GPT／客戶確認，不自補（出處 R7 載體 §2、D1 c7499804112、P1 c7499751150）。owner：GPT／客戶。 |
| **R7-NV-ADJUST-COST** | OPEN | 配置調整成本口徑未核；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **R7-NV-CONTINUE-POINT** | OPEN | 「接續點」機制未核（漏讀／截斷／逾預算須明示 PARTIAL／NV 與接續點）；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **R7-NV-FOURLENS-MAP** | OPEN | 四 Lens 與各頁單一頁級分析的對應未定；待 GPT／客戶確認（R7 §2）。owner：GPT／客戶。 |
| **WF-R7-READ-BEFORE-IMPL** | OPEN | 三份線框（`NEWUI2_MARKET_CAPITAL_FLOW_TEXT_WIREFRAME_2026-11-11`、`NEWUI2_MARKET_L2_CHARTS_TEXT_WIREFRAME_2026-12-05`、`NEWUI2_DATA_FRESHNESS_OVERVIEW_TEXT_WIREFRAME_2026-11-12`）三線框明暗／導覽口徑已原位對齊 R7 §2（#1570）；像素待重量測；優先序仍依 `PROJECT_RULES.md` 第 25 節「呈現衝突」條（R7→Active Contract 為準）。**資金線框的部分核准語意依 DEC-239（#1199 c7514147633）及原 `CAPFLOW-WF-APPROVAL-REPLACE` 列（#1513 已落盤）；其餘 L2／資料新鮮度草稿不授權。**凡施工所依線框之舊 Dark-only／四格／頂導覽等現行不適用內容，由原 owner 先依 R7 §2 及具名裁示，在原合法文件位置取代；凍結檔走原 amendment；已失效草稿標歷史，**不再另立平行的現行版本**；已核部分不重問。I1144 接線、權利、L2 與資金區塊相對順序未核 Gate 照舊（本列非改動、亦非核准新布局）；`ONEBRAIN-ORDER-FLOW-L2` 只保留真正未核的區塊相對先後及原 Gate，不重問頁底位置。主題實作狀態見 `R7-THEME-URL-1422`。依據：GPT #1199 c7519812758 第 2 點。owner AI2（派原線框 owner）。 |
| **ONEBRAIN-ORDER-FLOW-L2** | GATE | P2：OneBrain 位置已定＝R7 §2／A2 頁底全寬單一槽，不重問（客戶 #1199 c7514147633）；「市場資金與籌碼」「L2 圖」皆置於其上方（INFERENCE，依 R7 §2「無兩欄的頁置於主要功能之後」）。剩餘＝L2 圖 A′（`NEWUI2_MARKET_L2_CHARTS_TEXT_WIREFRAME_2026-12-05.md` 寫「cards 與 OneBrain 之間或之後」）與資金與籌碼區塊兩者之間的先後未排定（NV）；資金與籌碼線框已就地取代（`CAPFLOW-WF-APPROVAL-REPLACE`），L2 圖線框見 `WF-R7-READ-BEFORE-IMPL`。裁示前不改線框、不接線（`I1144-WIRING-GATE`）。阻擋事實（A1 19:55Z 查核，main 5add3d78，不改碼）：`src/shared` 無資金與籌碼／L2 圖元件或 VM（grep capital_flow／capflow／l2_chart 0 命中）；`market.py` 現序＝標題→L1→日K→今日變化→核心卡→盤後 opt-in→OneBrain→其餘；出順序草稿須先占位接線，受 `I1144-WIRING-GATE`（本人 Gate；DECISIONS.md:8228／8246 未授權）阻擋。解除條件：本人放行接線（`I1144-WIRING-GATE` 不變）＋排序（版面先後）由 GPT 裁示（核准人依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）後，旗標關草稿＋Visual Gate。（狀態詞依本檔詞彙表用 GATE，工作池稱 BLOCKED。）owner 本人（接線 Gate）／GPT（排序版面）。 |
| **NUI2-ONEBRAIN-DESKTOP-FOOTER** | HOLD | HOLD（客戶：桌機 grid 平台拒絕，見 HANDOFF HOLD 清單）。R7 §2：桌機 OneBrain 為頁底全寬單一槽、有 8:4 兩欄時置於兩欄之後。現況（FACT）：持有頁 `src/ui2/shell/css.py` 第 229 行桌機 grid 為 `grid-template-areas:"ob ob" "pr cap" "tb tb"`，OneBrain 在首列、不在頁底；手機順序已為單欄。守衛現況：`tests/test_ui2_hold_w11_batch1.py` 第 135 行以正則**釘住舊排序**（OneBrain／〔Primary｜建議持股水位〕／持股表），並無「桌機 OneBrain 在頁底」守衛——解除 HOLD 改 grid 時該斷言須依契約同步改為 R7 排序（Active Contract §12 第 5 點：守衛只能跟著契約改），並補桌機 DOM／grid 順序負控。解除 HOLD 後最小切片：只改持有頁 grid 列序＋該守衛與負控，不動手機、不動其他頁；其他頁（市場等）桌機位置另列核對。解除 HOLD 前不排 css 切片。NV：其他頁桌機 OneBrain 位置未逐頁核對。owner 客戶（HOLD）／AI2。 |
| **ONEBRAIN-WRAPPER-DEDUP** | OPEN | P3：頁底 OneBrain 單一槽的包裝邏輯分散三處（`src/ui2/views/market.py` 第 174 行、`src/ui2/components/html.py` 第 393 行〔持有頁，經 `hold_body_html`；`views/hold.py` 第 33 行僅呼叫它〕、`src/ui2/views/_page.py` 第 96 行各自組 `ui2-m-onebrain`／skip 判斷），日後改位置易各頁不一致（工程風險）。R7 的「一核心／每頁單槽」不等於強制共用 UI helper（GPT c7515201464 已答）；本列是原工程重構候選、不新增產品要求，非必要者延後，是否收斂為共用 helper 為工程判斷，不改行為、不動 DOM 順序；須待 `ONEBRAIN-ORDER-FLOW-L2` 與 `NUI2-ONEBRAIN-DESKTOP-FOOTER` 定案後再排。#1425 零 AI 呼叫守衛的 runtime 負控已列於 `R7-IMPL-UNVERIFIED`，不重列。owner AI2。 |
| **UI2-1315-OPS-DOC** | OPEN | 持股本人操作文件 `docs/vnext/UI2_1315_REAL_READ_PREREQUISITES_AND_OWNER_STEPS_DRAFT_2026-12-05.md`：W-PROD（A1）改寫為現行操作文件後，本列改指現行文件；R-02 已由 DEC-233 收口，剩客戶回報步驟 1（部署版本）與步驟 8（畫面狀態字樣）（#1199 c7448983423）。 |
| **BP-DR-11** | OPEN | NV：補入 VN-19：1.0 僅兩種事件（資料異常、系統風險上限變化），四層觸發與推播範圍待 2.0 裁示；與 R7 §8 對照 NV。 |
| **VN1-C-HYSTERESIS** | OPEN | NV：AUD-L7 補註：市場狀態 hysteresis／persistence 亦屬送 Decision Gate 候選，非僅推播 cooldown；R7 §8 僅涵蓋提醒。 |
| **P1R-P6-WF-TWO-SCALES** | OPEN | NV：確認 R7 持有頁沿 DEC-017：兩套刻度須常駐揭露、非摺疊；否則請客戶裁示。 |
| **FUI-STAGE-J** | OPEN | NV：NUI2-REMOVAL-GATE 補：六條件齊備才可提出；含 T21 個股買賣語意保留／退場題送客戶 Gate。 |
| **NUI2-REALFEED-ACCEPTANCE-OPEN** | OPEN | NV：FUI-STAGE-I 補：shadow 不等於 C5，真機、Cloud 實機、Aggregator 同源 A-T11 未過前不得宣稱 C5 通過。 |
| **NUI2-VIEWPORT-NON-CHROMIUM-UNVERIFIED** | OPEN | NV：NUI2-ACC-REAL-DEVICE 補：含 Safari／Firefox／螢幕閱讀器，實作組不得宣稱已驗。 |
| **BL-L1432** | OPEN | NV：在 NUI2-TESTS-PENDING-UI-CORRECTION 註明：兩軸分離（DEC-130）與 check_axis_separation 守衛不隨 R7 取代而退場。 |
| **NUI2-EXEC-SPEC-UNCOVERED-DETAILS** | OPEN | NV：併 UIM-INVENTORY／R7 對映：W-9、W-2/5/6/8、冷啟動灰色說明、DEC-117 Q6 逐字約束須逐項確認承接或客戶裁示作廢。（NV） |
| **NUI2-BRANCH-RETENTION-1107** | OPEN | docs/newui2-data-page-trend-onebrain-pdf-20261106、docs/newui2-hold-w11-draft-20261105、docs/newui2-top-five-nav-wireframe-gate-20261107 暫時全部保留不刪、不建 archive tag；data、v2、claude/stock-dashboard-handoff-g9dtm0 必留；未經客戶另行裁示不視為解除（DEC-186／DEC-187 fence D；日後可建 tag 依 DEC-012）。與 I1144-BRANCH-CLEANUP 並存。；併入 BR-CLEANUP：遠端分支 docs/newui2-data-page-trend-onebrain-pdf-20261106、docs/newui2-hold-w11-draft-20261105、docs/newui2-top-five-nav-wireframe-gate-20261107 暫時全部保留、不建 archive tag；data、v2、claude/stock-dashboard-handoff-g9dtm0 必留；未經客戶另裁不視為解除（DEC-186／187、DEC-147）。 |
| **NUI2-TOPNAV-REAL-DEVICE-VERIFY** | OPEN | (NV)｜iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset 皆未驗，未驗前不得宣稱；只能在最終導航（R6 起上方五格）上驗，併最終整體驗收，現在不向客戶索取（DEC-211／DEC-234）。可併入 NUI2-ACC-REAL-DEVICE。；NV：併入 NUI2-ACC-REAL-DEVICE：NV 項含 iOS／Android 真機、Safari／WebKit、VoiceOver／TalkBack、Streamlit Cloud CSP、safe-area 真實 inset；未驗前不得宣稱；只在最終導航上做（併最終整體驗收，DEC-234）。 |
| **BL-L1582** | OPEN | NV：於 NUI2-TESTS-PENDING-UI-CORRECTION 補：T_new_3／T_new_7／T_new_8 仍為 strict xfail，須由 R7 資料與設定頁／我的頁承接或經客戶裁示移除；承接時保留「Level 3 預設收合＋secret／traceback 不上畫面」與「Data State 與 Capability 分欄」不變式；禁 xfail／skip 隱藏。NV |
| **NUI2-P2-SKIP-NO-CONTENT-GUARD** | OPEN | NV：NUI2-RENDER-SKIP-CONTENT-GUARD｜OPEN(P3)｜render_sections(skip=) 已用於多頁，無內容層守衛可偵測濫用 skip 隱藏 L1 區塊；R7 頁面落地時評估補測。NV |
| **NUI2-P6-VOCAB-VS-CAPABILITY-TEXT** | OPEN | NV：併入 NUI2-DATA-HEALTH-FIELD-GAPS 或 R7 資料與設定頁施工條文：Capability 欄用「接線」類字樣前，須對 ENGINEERING_VOCAB 做範圍性 allowlist（僅限該欄，不全域放寬、不刪守衛、附 mutation）。NV |
| **DEC178-QB1-ACTIVE-CONTRACT-FOUR-PAGES** | OPEN | 新增 P3 OPEN：Active Contract 正文與 tests/test_ui2_active_contract_docs.py 仍釘『四頁』標題與客戶原文 fence sha256，與 R7 五頁不一致；任何放寬／改動守衛或 Active Contract 須客戶裁示，AI 不得自行放寬；有任務碰到才提 A／B／C 方案。NV 未重核測試全文。 |

## 5. 舊 UI、搬遷與治理清理

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **AUD-C4-FU** | OPEN | AUD-C4 後續 6 項：N4 斜率浮點無容差；N5 季數敘述過時（舊 UI caption、loader docstring）；N6 forward_test cohort 方法不連續須揭露（凍結檔不得改寫）；N7 YoY 錨點可能錨在較舊季；N8 基期極小 YoY 極端；N9 YoY 下界。owner：總管；N5 caption／N8 屬舊 UI 需另題。 |
| **AUD-C15** | OPEN | recalibrate_macro.yml 2026-10-01 run 失敗、auto/recalibrate-20261001 孤兒分支無 PR、data branch 每日 force 覆蓋無回退版本；分支刪除須客戶裁示（2026-10-09 裁示不得自主）。owner：客戶。與 DH-CALIB-CRON 併看。 |
| **AUD-C22** | OPEN | regime 仍可讀自未蓋章／舊版本檔（macro_state.json 舊 UI 檔），並流到新頁；戰情室不可用時舊檔損毀會讓 ⑤ 灰變紅；AI 問答 provenance.as_of 用上限檔時間戳。DR 管上限不管 regime，待判是否屬裁示範圍。owner：總管。 |
| **BL-MIGRATE-1** | OPEN | 舊 HANDOFF 分支（claude/stock-dashboard-handoff-g9dtm0）§4 待辦91列、§5 卡住42列、§6 等你答25題及 Z6x-a1～e 持股／觀察清單寫入功能批次（DEC-021，實作未開始）尚未遷入；逐項判定 open／closed 後遷入並移除，遷移時整段照搬不逐 ID 篩選。owner：總管；出處 DEC-011。 |
| **CV1-DR-02** | OPEN | QA 分級 C 級（文件、交接本）「自驗，不派稽核」是否仍適用，與 PROJECT_RULES 規則5/4 有張力；暫行取嚴，擇時送客戶。owner：客戶；出處 DEC-010／DEC-016。 |
| **CV1-DR-03** | OPEN | 2026-10-01 舊 UI 退場三關（並行觀察≥2週、先隱藏後刪檔預設不做）是否被 2026-10-13 正式切換路線取代；正式入口切換前送題。owner：客戶；出處 DEC-020。 |
| **CV1-RC-02** | OPEN | handoff 分支以 CLAUDE.md §-1.2／§-1.5.H 為依據，main 無此兩節；查 v2 分支 CLAUDE.md，確認前不升格。owner：總管。 |
| **B2-FU-4** | OPEN | 測試缺口：oauth_csrf_enforce=false 下 MAC 不符分支 _clear_query_keep_sheet(_got_sheet if _ok else '') 的 _ok 閘門無測試（突變存活）；下次動該檔時補。owner：總管。 |
| **BP-DR-02** | OPEN | handoff 分支「UI 目標架構（V3）」永久排除條款在 DEC-054／056 後是否仍有效；總管推薦：與 DEC-054 衝突的「買賣建議不落地」視為被取代，保留「AI 自生目標價不落地」與 DEC-022 再平衡限制。owner：客戶。 |
| **VN1-C-DERIVED-INVENTORY** | OPEN | computed／derived datasets 持久化 inventory（可重建 vs 不可重建界線，PROJECT_RULES 39.3）；送 Decision Gate。owner：客戶。 |
| **VN1-MT-SSOT-ATR** | GATE | VN1-MT-SSOT-ATR：ATR 停損常數多套（皆 1.5）；選定唯一定義屬投資語意，須客戶 Decision Gate 附推薦方案後才動；未裁示前不改。 |
| **VN1-MT-SSOT-FAKEOUT** | GATE | VN1-MT-SSOT-FAKEOUT：fakeout 定義分裂（FAKEOUT_VOL_RATIO 無讀取者、detect_false_breakout_v4 另有定義）；定義須客戶 Gate，未裁示不動。 |
| **VN1-MT-SSOT-TIMESTOP** | GATE | VN1-MT-SSOT-TIMESTOP：時間停損未實作且常數兩組重複 0 讀取；實作＝改投資語意，須客戶 Gate。 |
| **VN1-MT-SSOT-MA** | OPEN | VN1-MT-SSOT-MA：MA5/MA100 無 SSOT（page_inspect.MA_FAST_NO_SSOT 等）；內部 SSOT 整併，有任務碰到時處理，不構成動工授權。 |
| **VN1-MT-SSOT-POSITION** | GATE | VN1-MT-SSOT-POSITION：持股水位多套口徑（get_allocation、market_alert_banner、check_macro_veto、portfolio_exposure、posture_range）；改口徑須客戶 Gate。 |
| **VN1-MT-SSOT-ADL-LABEL** | OPEN | VN1-MT-SSOT-ADL-LABEL：ADL 實為 ^TWII 推估卻標「漲跌家數比」，失敗訊息仍寫 MI_INDEX（§1 標示疑慮）；改標示依 DEC-003 判斷。 |
| **VN1-MT-SSOT-ISM** | OPEN | VN1-MT-SSOT-ISM：session ism_pmi 實為台灣 CIER PMI，_EDU_KEY 導到美國 ISM 教學，fetch_ism_pmi 無 caller；標示／SSOT 錯置待修。 |
| **VN1-MT-SSOT-MACRO-FWD** | OPEN | VN1-MT-SSOT-MACRO-FWD：總經前進式驗證只寫不讀（load_signals／evaluate_rows／summarise 0 production caller）；接讀屬新功能，待指派。 |
| **VN1-MT-SSOT-EDU-CLAIM** | OPEN | VN1-MT-SSOT-EDU-CLAIM：教學頁宣稱 FRED DGS2/DGS3MO/M2SL/WALCL/UNRATE/PPIACO 無資料流、logistic 衰退機率無 caller、MACRO_THRESHOLDS 數項 0 讀取（§1 文件不實）；須修文件或補資料流。 |
| **BR-CLEANUP** | GATE | BR-CLEANUP：遠端 branch 一次清理屬不可逆治理動作，須客戶裁示；stock-dashboard-handoff-g9dtm0 與 v2 兩分支維持不得刪除，刪前須非作者差異盤點＋刪除授權（#1354 已入庫 DL-f1-s* 104 列）。 |
| **DH-NONUTF8-PRINT** | OPEN | DH-NONUTF8-PRINT：stdout 非 UTF-8 時既有中文 print 可能拋 UnicodeEncodeError（macro_core except 分支、weekly_review_service）；既有風險，隨動該檔處理。2026-12-09 consumer 稽核排除（B1）：無實際失敗案例（§39）；owner AI2；恢復條件＝出現實際 UnicodeEncodeError（#1199 c7568940926）。 |
| **GOV-RULES-TABLE-PROMPT** | OPEN | GOV-RULES-TABLE-PROMPT：「表格優先」與「提示語附建議模型＋Effort」兩條使用者操作規則僅在 PROJECT_STATE §32.2，未進 PROJECT_RULES.md（第15節第2點）；待指派補入。 |
| **AB1-SNAPSHOT-TS-FORMAT-SSOT** | OPEN | AB1-SNAPSHOT-TS-FORMAT-SSOT：builder 內 snapshot_ts 格式為 macro_state_locker._TIMESTAMP_FMT 複本，宜抽 SSOT；低優先觀察項。 |
| **XV-C02** | OPEN | XV-C02：無上市／上櫃判定 SSOT，≥8 份試誤實作規則不同（連帶 XV-C13b 轉市股）（MED，內部技術 Gate）。2026-12-09 consumer 稽核排除（B1）：上市／上櫃 SSOT 需新清單源（Stop #3）；owner AI2／客戶（語意）；G1 僅來源權利；恢復條件＝GPT／客戶裁來源（#1199 c7568940926）。 |
| **XV-C01** | OPEN | XV-C01：判型雙 SSOT（L0 dividend_station_thresholds vs L2 asset_lag.classify_asset_kind），💼 與 🎯 對同輸入判不同種類（MED）。2026-12-09 consumer 稽核排除（B1）：兩份 classify_asset_kind 值域不同，consumer＝Legacy New UI（`page_hold`／`page_inspect`，`src/ui/views`）＋排程（NV：Old UI 是否另用未核），統一＝改判型輸出；owner AI2／客戶；恢復條件＝客戶裁判型 SSOT 值域（#1199 c7568940926）。 |
| **P2R-P4-CHARTA-GUARD-DECIMAL** | OPEN | 圖 A 守衛補小數 close golden（如 22013.47），使「指數值四捨五入到百位」變異轉紅；測試檔 tests/test_p4_2_market_charts.py 仍在 main。owner：測試組；出處 PR #987 QA。 |
| **P2R-P4-CHARTA-GUARD-INTERPOLATE** | OPEN | 圖 A 守衛補「interpolate 不得出現」斷言，使改 monotone 的變異轉紅。出處 PR #987 QA。 |
| **P2R-P4-CHARTA-GUARD-FONT** | OPEN | 圖例守衛補 labelFontSize 下限斷言（6px 變異應轉紅）。出處 PR #987 QA。 |
| **FUI-UNAVAILABLE-KIND-RENAME** | OPEN | NV：compact unavailable kind 改名 unwired 並同步 Presentation §6 與 tests/ui_v2/test_compact；src/ui_v2/compact.py 仍有 unavailable。屬舊 Legacy UI，隨 Legacy 退場可能不適用。 |
| **FUI-OLD-UI-ACTION-SEMANTICS** | GATE | 舊 UI 個股買賣語意（停利停損、目標價、部位大小、統一判決、型態目標價；T21／T22）保留或正式退場＝客戶 Gate，屆時送題。 |
| **FUI-RULE-ID-SPEC** | OPEN | Rule Registry：為既有 SSOT 門檻建 rule id（命名、版本、effective_from）屬新規格，禁編造；客戶可見命名先出草稿。 |
| **TEST-UIM-MARKET-HERO-DIRECTION-PREEXISTING** | OPEN | NV：該測試已改以 monkeypatch 釘死 L3 歷史；同檔其餘讀 live data_cache 的測試是否同型脆弱未盤點。P2。 |
| **MKT-RB-NAMING-CAISEN-ALIAS** | OPEN | pattern_targets 保留人名羅馬拼音舊函式名 alias（Legacy／Old UI）；有任務碰到時移除。P3。 |
| **MKT-RB-NAMING-GUARD** | GATE | 尚無自動化守衛禁止 production 出現人名；通用守衛需客戶提供名單或同意讀法，不得自創黑名單。依賴 NAMING-SCOPE。DEC-125。 |
| **I1140-OHLC-GUARD** | OPEN | with_ohlc=True 路徑 view.close 未套卡片價格守衛；該路徑接線或有實際錯誤時處理。owner 總管。 |
| **I1140-REGIME-SET-EQ** | OPEN | 四份 regime 集合（REGIME_LIGHT／REGIME_LABEL／STATE_WORDS_LATIN／_REGIME_EN）無等式守衛；併 A3 測試規格。owner 總管。 |
| **I1140-C12-PATH-NOT-EXHAUSTIVE** | OPEN | #1141 影響路徑僅兩組 grep，未窮舉舊 UI 顯示點；有任務動到舊 UI 顯示點時重查，不列阻塞。NV owner 總管。 |
| **I1144-BRANCH-CLEANUP** | HOLD | 遠端 branch 清理僅候選非刪除授權；origin/claude/stock-dashboard-handoff-g9dtm0（1510f3f0）與 origin/v2（130f246b）不得刪除。owner 客戶逐批授權。 |
| **REORG3C-DLF1S8-ROW** | OPEN | DL-f1-s8 無正本定義列（僅被 BACKLOG、DECISIONS、shared/lamp_direction_thresholds.py 等引用）；須查 2026-10-16 前 HANDOFF 歷史補正定義與狀態。owner 總管。NV；REORG3C-DLF1S8-ROW：入庫已由 #1354（1b873ef6）完成；NV 項與 M1B−M2 腿重啟評估仍未結，待 AI2 確認。 |
| **REORG3C-Q5-GATE** | GATE | DEC-173 Q5＝暫不執行（不得拆分 CLAUDE.md §-1.5 判定本文）；待客戶裁示，Token 基準未實測不得當 Q5 結論。owner 客戶。 |
| **DEC175-CLEANUP-DEFER** | HOLD | Actions Runs／Artifacts 與舊 UI／死碼清理延後；新 UI 與資料 Gate、cutover／rollback 驗收後再評估；刪除不可逆須客戶逐批授權；Old UI Removal Gate 仍有效。owner 客戶。 |
| **DEC178-QB3-ROUTING-GAPS** | OPEN | PROJECT_RULES §34 路由缺口候選（無一般實作 AI 列、「非作者」層級未界定、A／C 重疊判準、A／B／C 代號同名）；P3，改須 PR＋非作者 QA；PROJECT_RULES 已改版是否仍適用 NV。owner 總管。NV |
| **DEC180-LEGACY-PROXY-OBSERVATIONS-P1-P9** | OPEN | DEC180-LEGACY-PROXY：舊 UI 資料問題觀察 P1～P9（proxy 解析器不一致、繞過 proxy_helper、import 時綁定、失敗被 cache、NAS host 印出、3.11 vs 3.14 等）僅登記；P3，無實際 bug 觸發不動，隨 Old UI 退場評估。 |
| **BR-RULE-RECONCILE** | HOLD | BR-RULE-RECONCILE：分支刪除程序（DEC-012、DEC-147 第4點、PROJECT_RULES 刪除前重查）並存之殘留衝突，僅在真有分支擬實際刪除時才提出（附推薦）；刪除未授權，逐批核准（RR1206-CARD-8）。 |
| **OLDUIFIRST-DEC-GAP** | HOLD | OLDUIFIRST-DEC-GAP：失去必要性（DEC-246；正式取代，非 DONE）；恢復條件＝舊 UI 重啟。舊 UI 已停用，Old UI First 之舊頁面對照義務已由客戶 c7579959506 取代，該治理檔現僅為取數／NAS 技術參考；原「無對應 DEC」缺口不再需補。 |
| **B-PREVIEW-VERSION-DEFER** | HOLD | B-PREVIEW-VERSION-DEFER：🗂「程式版本」列因需放寬 G4B 而暫緩（總管 #7033108095）；trigger＝Cloud 有已驗證部署版本證據／受核准 immutable build identity 且可可靠傳至 runtime；不得 L5 自讀 .git、GitHub API 查 main、硬編 SHA、憑 branch 推算；Work 只能以功能指紋判版本，不冒充 SHA。 |
| **O1-1313-NB-1** | OPEN | #1313 移植（RR1206-PORT-1313；該列義務句已雙向引用本列）時併補：OHLC raw 16／17 位、STALE 收盤＋OHLC OK、OHL 範圍三項測試缺口；「候選」措辭 8 處與 DEC-229 漏記 IndexOhlcRow 欄；證據檔 README／git_sha／PNG 守衛。owner B1。 |
| **BL-L3275** | OPEN | data_cache/NOTICE.md 守衛詞表存活突變缺口（版本變體、SPDX、「依資料提供機關指定方式顯名」）；建議改以 NOTICE 全文 pin／允許句白名單取代黑名單；非阻擋。 |
| **O1-1320-NB-1** | OPEN | O1-1320 非阻擋建議：AGG 守衛放寬變異（startswith／"aggregator" in rel）負控、_SKIP_ANYWHERE 常數內容斷言、別名／find_spec／pkgutil 等未載繞過與硬編碼脆弱點、LENS any-segment vs last-segment 負控。 |
| **O1-1323-NB-1** | OPEN | O1-1323 非阻擋建議：守衛抓不到以腳本路徑啟動的命令字串（只認 -m）；forkpty／startfile／posix_spawnp 無負控；builtins.eval、p=os 別名、os.__dict__.get、pty.spawn 等繞過未列設計上限；測試 docstring 措辭 nit（O1-1317-NB-2 殘餘）。 |
| **GOV-B3-D1** | OPEN | GOV-B3-D1：PROJECT_RULES 37.2／37.1「簡單任務總管直接施工、複雜才派子 Agent」分界未定；須客戶或 AI2 裁示。Decision Required。 |
| **GOV-B3-D3** | OPEN | NV：#1454 已合併（main 58c021fb，`git log --oneline -1 58c021fb`；`gh api repos/linchen-20200325/my-stock-dashboard/pulls/1454 --jq .merge_commit_sha`）。#1454 改寫 PROJECT_RULES 後，38.2／38.4／38.6／38.7 與 41·8.1／8.5 的原列敘述是否仍適用，須依現行本文重核；**重核尚未做＝NV**，本列保持 OPEN；非阻斷。 |
| **GOV-B3-D4** | OPEN | GOV-B3-D4：根目錄 ARCHIVED_FEATURES.md 與 docs/ARCHIVED_FEATURES.md 對 v3 §01-2「自稱 Archive 檔」之關係未查證（NV）；GC 不得據此動工。 |
| **GOV-B3-D8** | OPEN | GOV-B3-D8 殘餘：第 8 節第 3 點「治理文件」vs 原「四檔」、序言 provenance DEC 引用 evidence audit；DEC-177 Q2、Q4～Q7 回覆 NV（Q1 由 DEC-190 答）。§24.1 與 19.2／§30 已由 #1360 結案。 |
| **GOV-B3-D9** | OPEN | GOV-B3-D9：vnext 必讀仍指 Legacy Presentation Contract、20.2 十五欄／21.5 五欄並存、16.4 三停手條件未升第 4 節、36.4「專案 AI O」身分、PC21 突變測試落點、第 18 節「未被取代」僅關鍵字法；NV。 |
| **DATACONTRACT-PMI-RANGE** | OPEN | DATACONTRACT-PMI-RANGE：PMI 值域兩常數分屬不同層，非衝突：原始入庫寬閾值 `PMI_RAW_STORE_MIN/MAX`＝[20,80]（`shared/pmi_range.py`，cron `scripts/update_macro_history.py`），正式消費合理範圍 `PMI_VALID_MIN/MAX`＝[30,70]（SSOT `shared.signal_thresholds`，不改）；#1700（main 3d5a6160）以 `IN_SANITY`／`OUT_OF_SANITY_RAW_KEPT`／`INVALID` 分類，∈[20,80] 但 ∉[30,70] 者原始保留、正式消費判缺並帶原因碼，不補值（Q40 D4；AI2 裁 c7568940926，DEC-255）。不改任何正式金融閾值；餘 reader 新鮮度見 `DH-PMI-PUBLICATION-WINDOW-SPEC`。owner B1，QA P1。 |
| **S1S3-S1** | OPEN | 持股授權後所有列被丟棄時顯示「部分資料列格式不合」與 Q3 語意不符；客戶已核方案 X（#1199 c7498997731；僅限 S1；三組具名守衛 base 更新須雙非作者驗收與負控），實作已併 #1451（main b1680612）；S2＝GPT、S3＝AI2 自主研究，原 HOLD 不解除。 |
| **CI-SLOW-TESTS-MAPPING** | OPEN | CI-SLOW-TESTS-MAPPING：pr-check.yml 的 slow-tests 為 continue-on-error:true（informational）；PROJECT_RULES 36.4「五項 CI」是否含 Slow AppTest 未驗證；查證前不改 36.4。owner AI2。 |
| **GOV-ASK-BOUNDARY-REF-41** | OPEN | GOV-ASK-BOUNDARY-REF-41：PROJECT_RULES 41·8.1／8.5 再次內嵌請示白名單，為第三處邊界定義；已裁 B 案（§4 表與 38.2 各為一層唯一本文並互引），41 節引用化待後續 governance 批處理，不先改。owner C1。 |
| **GOV-PINNED-ANCHOR-R1** | OPEN | #1455 封存守衛 PINNED 清單與測試檔本身無外部錨點：同 PR 可同時改清單與封存檔通過；緩解＝觸及既有 145 項的 diff 須另有授權＋非作者驗收（G1 c7499882113；owner C1 線）。 |
| **GOV-PINNED-ANCHOR-R2** | OPEN | #1455 封存守衛未釘 BEGIN 標頭除 id／sha 外欄位（src／base／lines）與區塊外文字；可選補強＝整行標頭一併釘入 PINNED（G1 c7499882113；owner C1 線）。 |
| **GOV-PINNED-ANCHOR-R3** | OPEN | #1455 封存守衛以 read_text 讀取，CRLF／LF 互換不可見；可選補強＝以 bytes 讀取（G1 c7499882113；owner C1 線）。 |
| **BL-L66** | OPEN | NV：BACKLOG 標頭補一行：新增條目須標 P0／P1／P2（PROJECT_RULES 第23節），並註明規格／需求 ID；或同步修正 PROJECT_RULES 23.1 的落地引用。NV 是否另有承接。 |
| **BL-L202** | OPEN | 併入 BL-MIGRATE-1 或 UIM-REMOVAL-GATE：SA-only 部署在舊頁下架後無編輯入口，下架前須向客戶送題（附推薦），目前暫不送。 |
| **XV-ETFSMART-SUFFIX** | OPEN | NV：若保留註冊簿，補一句修法：先 .TWO 再 .TW；舊 UI 移除則可免。 |
| **P1R-PHASE2-HELPER-TEST-MIGRATION** | OPEN | NV：若無其他列承接，登記：舊 UI 測試強斷言（資訊守恆）併各批，T23 依 CV1-DR-12 處置。（NV） |
| **ME-WATCHLIST-EMPTY-COUNT** | OPEN | NV：可忽略若 UIM-REMOVAL-GATE 涵蓋「None 畫 0」類殘留；否則併入。 |
| **DEC178-QB2-MUTATION-SCRATCH-ONLY** | OPEN | NV：若要保留：併入 PROJECT_RULES 突變測試段一句『mutation 驗證一律在臨時副本；還原後以 git status／diff 驗乾淨』；否則標明接受遺失。NV 未搜尋 .claude/agents。 |
| **DEC178-QB3-LAST-EDIT-NO-QA** | OPEN | NV：同 2582：併入 PROJECT_RULES 非作者 QA 段或標明接受遺失。 |
| **REORG3C-REF-SYNC** | OPEN | NV：若引用仍懸空：保留 P2 OPEN『PROJECT_RULES／DECISIONS／docs/vnext 歷史引用同步』，改 PROJECT_RULES／DECISIONS 前先請客戶確認範圍。 |
| **BL-L3516** | OPEN | XV-OLDUI-AI-CARD-HOLD｜GATE｜舊 UI ETF 股息站 AI 總結卡（_render_ai_summary）在外幣或資料不足時仍輸出「續抱、定期定額即可」之錯誤結論；舊 UI 凍結，是否例外修正須請示客戶（附推薦方案）；登記非動工授權。NV 是否已修。 |
| **A-FIX-CONTINUITY** | OPEN | NV：治理守則：已授權且影響功能／正確性／安全的舊修復繼續收尾；無合併 QA 憑證者不得標 DONE，不得擅自 close／suspend 遺失舊工作。（NV 是否已在 PROJECT_RULES 以他詞存在，若有則可刪） |

## 6. CI、測試、安全與工程維護

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **PQ-C4-2** | OPEN | prescreen「三率三升」現為年初至今累計對去年同期累計（Q39＝GPT c7581270667【12/11 Q39及靜默權責最新裁定】採 (i)）：逐列確證為 YTD（不得由群體相鄰季比例推定；無法逐列證明者輸出 N/A）且同會計年度／季別／幣別／合併口徑後，維持現行累計三率同窗同比與累計 EPS>0 篩選、不改門檻；一般文案（GPT 核）＝「年初至今累計毛利率／營業利益率／淨利率」「年初至今累計每股盈餘（EPS）」「去年同期累計」，輸出／匯出／docstring 同義 basis=ytd_cumulative；未核來源不得硬標累計，不得以相鄰季比例推定每筆來源口徑。單季僅列候選（同年度相鄰累計金額差分後再算三率；禁止直接差分比率，加權股數／拆股／重編未證時禁止直接差分 EPS；Q1 同口徑，缺前季或證據則 N/A），不進篩選；正式單季切換屬本人 Gate。owner P1／C1 沿原 ID；consumer 實作 #1698 已合（main b205f8a0）；功能後驗 D1 c7617998121（main b205f8a0 實跑：40 種子×3 情境與前版逐位元相同、僅多 basis 欄；Q1／缺季／重編／加權股數四類符合；案例集 c7615290053）；CI 後驗 c7617656862（run 48759497140 五 job 綠）；O1 PASS c7616012883＝已驗證；出處 AUD-C4-3UP。 |
| **AUD-C9** | HOLD | 失去必要性（DEC-246／c7579959506；#1645 已關，c7580553349；非 DONE）；恢復條件＝live 新增 `news_systemic` consumer 時重評。原缺陷：news_fetcher SYSTEMIC_RISK_KEYWORDS 以子字串命中（war⊂software、rout⊂router、default），誤灌五桶 news_systemic 燈；單一安全修法（詞界比對）可自主排入；改關鍵字清單涉語意須另裁。owner：總管。2026-12-09 consumer 稽核排除（B1）：SYSTEMIC_RISK_KEYWORDS／fetch_macro_news 僅舊 UI 可達（tab_macro.py（import fetch_macro_news）、section_news_ai.py:131），新 UI2／MCP 呼叫點 0，排程腳本呼叫點 0（macro_refresh_service.py UntouchedBlock 註明本路徑不跑新聞桶）；依 DEC-019 排除；重啟時修法＝英文詞界、中文維持、不增刪清單。 |
| **AUD-C11** | OPEN | 選股網 cron 與四支 cron 直推 main 為裸 git push，無 concurrency／rebase／retry；需第二組驗證後自主排入。owner：總管。競態子項：查證完成、無失敗證據（全 repo 歷史 0 筆 non-fast-forward 失敗；export_db 強推 data 分支＝刻意設計、唯一寫手、143 run 0 失敗；O1，c7572586166 Q26）；直推受保護 main 必敗見 WF-PUSH-PROTECTED-MAIN |
| **AUD-C18** | OPEN | allocation VIX 否決權與三環第一環讀 session 原值、不看 freshness（一個月前 VIX=36 仍生效）；位置未核對，待第二組驗證，判斷是否僅 freshness 接線。owner：總管；出處 AUD-C6/C7 附帶發現。2026-12-09 第二組驗證（B1）：位置已核＝allocation_service.py:128 _read_vix 讀 session macro_info.vix 不看日期→:176 vix_veto_cap／:190-197 三環第一環；consumer＝Old UI（`src/ui/tabs`、`src/ui/etf`、`src/ui/render` 多檔）與 Legacy New UI（`page_today:2437`、`page_hold:1001` 呼叫已核）（新 UI2 real_feed 明文禁呼 get_allocation；排程／MCP 無 session 呼叫點 0）；Old UI 部分依 DEC-019 排除、Legacy New UI 屬凍結路線（DEC-123 停止持續 patch、DEC-175 預設 UI 不切換，見 LEGACY-UI-FROZEN-RESIDUALS；不是 DEC-019 的 Old UI），修否待 owner／GPT（NV）；owner 總管；恢復條件＝新 UI2 接 allocation 否決權，屆時於新 consumer L3 以 freshness SSOT（DAILY_MAX_LAG_TRADING_DAYS）判 stale→不行使否決＋揭露。 |
| **AUD-C14** | OPEN | scoring_engine.calc_revenue_yoy_score／calc_rs_score／calc_chip_score 缺資料回 50（假中性）；calc_rs_score 以 iloc 位置對齊非日期。改「無法判定」會改變評分輸出，動工前先判；違 Fail Loud。owner：總管；出處 Audit。 |
| **AUD-C16** | OPEN | M1B 校準殘留：(a)monthly_publication_due lag=27 僅一觀測點，校準可能提前≤1 交易日（需客戶裁示 grace／t+1）；(b)_enrich_with_finmind tz-aware TypeError 被吞成整欄 NaN；(c)兩校準腳本 gap_prev 算法不一致。owner：客戶(a)／總管(b)(c)。 |
| **AUD-C20** | OPEN | 曝險取整為 banker's rounding（65→60、75→80），改取整法會改數字，待判；位置未核對。owner：總管；1 組驗證。 |
| **AUD-C26** | OPEN | N2 兩道防線（揭露存在／時間戳相符）重疊且缺兩次讀取競態測試；補測試或收斂防線。owner：總管。2026-12-09 consumer 稽核（#1199 c7568940926）：位置無法辨識（BACKLOG 未給檔／函式，repo 無可定位錨點）＝NV；owner 總管（AI2）；恢復條件＝補出處後重判。 |
| **AUD-C27** | OPEN | 新檔格式錯誤時 ⑤ 顯紅、① 顯灰，狀態色不一致（Fail Loud 灰／紅分離）；待判是否統一。owner：總管。2026-12-09 consumer 稽核（#1199 c7568940926）：位置無法辨識（BACKLOG 未給檔／函式，repo 無可定位錨點）＝NV；owner 總管（AI2）；恢復條件＝補出處後重判。 |
| **AUD-L1** | OPEN | 選股初篩四項 AND 一票否決造成 Track B 誤殺；篩選規則屬業務語意，待第二組驗證後判。owner：總管；僅登記。 |
| **AUD-L2** | OPEN | fundamental_screener_service 的 eps_high 以絕對 EPS 為因子（因子語意待判）。owner：總管；僅登記。 |
| **AUD-L3** | OPEN | 缺貨掃描只看 EPS 前 50（待判）。owner：總管；僅登記。 |
| **AUD-L5** | OPEN | forward_test 個股價格報酬 vs 0050 含息報酬不對稱（含息屬業務語意，須送客戶；不得改寫凍結檔 picks.parquet）。owner：客戶。 |
| **AUD-L7** | OPEN | 每日推播無 dedup／cooldown／狀態（待判）。owner：總管。 |
| **AUD-L8** | OPEN | 推播與新頁「建議持股」兩套邏輯（與 AUD-C3 相關，待判）。owner：總管。 |
| **VN-29** | OPEN | Decision Review 事後檢討決策，依賴 VN-27。owner：客戶指派。 |
| **B1-FU-3** | OPEN | cookie 綁定殘留風險（自訂網域／純 HTTP 如 NAS 可注入 cookie、同源 XSS）；建議客戶自 Streamlit secrets 移除閒置 [gcp_service_account]（附推薦：移除）。owner：客戶動作；與 VN1-G3-FU-1 併看。 |
| **B2-FU-1** | OPEN | 1.0-B2 靜默恢復登入在 Streamlit Cloud 真瀏覽器驗證（iframe top-navigation、replaceState 上一頁、prompt=none 回應含無 refresh_token／多帳號、約1小時逾時灰卡）；依 docs/OAUTH_SETUP.md 清單由客戶實測，結果決定 VN1-Q2 是否退回 A。owner：客戶動作。 |
| **VN1-C-REGIME-RESOLVER** | OPEN | Regime／Market State／Conflict Resolver（市場狀態衝突仲裁），關聯 VN-23、AUD-C10 方向相反無仲裁；送 Decision Gate；與 VN1-MT-TREND-DEF 不合併。owner：客戶。 |
| **VN1-C-PANDAS31-AUDIT** | OPEN | pandas 3.1 production 相容性稽核（AI 提案）：3.1 改變 object 欄 .mean()，requirements 為 pandas>=2.0.0,<4.0.0 未排除 3.x，production 是否受影響未稽核；送客戶決定是否指派唯讀稽核，未經指派不改 code／requirements。owner：客戶。 |
| **DH-TEST-Z8-ALLOC-NARROW** | OPEN | DH-TEST-Z8-ALLOC-NARROW：test_batch_z8 rerun 測試 alloc 比對僅 3 欄，宜改逐欄相等（除 drivers／unevaluated_reason）；測試強度 NIT，低優先。 |
| **P1R-Z59-MARKDOWN-IT-DEP** | OPEN | P1R-Z59-MARKDOWN-IT-DEP：test_batch_z59 依賴 markdown-it-py，僅在 CI fast lane pip 行、不在 requirements.txt，只裝 requirements 的環境測試必紅；補進 requirements 或調整測試。 |
| **MKT-RB-NAMING-SCOPE** | GATE | A4 適用範圍：內部私有變數／測試檔名／過渡 alias 是否算 production 名稱（暫以使用者可見處為準，推論）；客戶確認後才決定 NAMING 列是否動工。DEC-125。 |
| **MKT-RB-NAMING-TESTS** | OPEN | test_mj_* 四個測試檔名帶 mj，依 A4 暫不算 production；待 NAMING-SCOPE 裁示。P3。 |
| **MKT-RB-NAMING-EPONYM** | GATE | 人名衍生通用方法名（Bollinger／Wilder／DuPont／Merrill Clock／Graham）是否納入 A4 去人名：撰寫組讀為業界通用術語（推論），請客戶確認。依賴 MKT-RB-NAMING-SCOPE。DEC-125。 |
| **BL-L2027** | OPEN | daily_data_fetchers 美元指數備援鏈 DX-Y.NYB→DX=F→UUP 無 source／is_proxy 標籤；顯示卡路徑是否擋 UUP NV。P3，無實際 bug 不動。 |
| **BL-L2089** | OPEN | TEST-DATE-DEP-1：已確認日期相依僅 test_d3e_mrev_fail_cache(#1128 已補釘 frozen_now)；全 repo 其他測試同類日期相依未掃；test_date_dep_boundaries 為作者端驗證，獨立 QA 待補(NV)。P3，無指派不動。 |
| **BL-L2102** | OPEN | frozen_now 補釘之獨立 QA 與其他測試檔日期相依掃描未做（無 libfaketime／freezegun）；無 bug 觸發不動。owner 總管。NV |
| **BL-L2110** | OPEN | signals.parquet 無禁讀測試，僅靠無 caller 防被當 live 判斷（低優先、INFERENCE）；無授權不動。owner 總管。 |
| **BL-L2139** | OPEN | src/services/__init__.py 急切 import 使 decision_digest_* 動態載入 streamlit／requests／pandas；是否改 lazy NV，未評估，無需求不動。owner 總管。NV |
| **I1144-CI-ENV-MAINT** | OPEN | ui2-browser 容器映像升級時 image tag、digest、playwright== pip pin 須一併更新；runner Ubuntu DNS 故障根因 NV；Fast/Slow 與 exit127 觀察併此條；無故障不動。owner 總管。NV |
| **I1144-DATA-STORAGE-DECISION** | GATE | 公開 repo 資料保存方式：方案 C 僅為優先研究方向，階段 3（原始層另存非公開）需新儲存／Secret 未授權；歷史改寫／改 repo 可見性不可逆須客戶拍板；歷史 Secret 掃描窮盡性 NV。owner 客戶。 |
| **DEC176-CI-D6-NOSECRET-ID-NONDETERMINISM** | OPEN | tests/test_d6_diagnostic_no_secret_display.py 因每行程隨機元素 ID 含假秘密 4 字元片段而偶發紅燈（約 0.5～0.6%）；偵測器程式修復另批提案，rerun 通過不等於已修。owner 客戶授權。 |
| **DEC176-DPE7-1119-CHECKPOINT** | OPEN | update_fundamentals.yml 仍有裸 git push（DPE-7 維持 A 觀察）；11-19 檢查點已過，11-21 排程結果與是否改設計稿未核；財報正式更新（S09）未核准，先取證、不更新（GPT c7581270667 12/11）。owner 客戶。NV |
| **DEC178-QB2-MUTATION-SURVIVOR-DENOM** | OPEN | fundamental_screener_service 綜合分分母 len(_present) 改 max(len,2) 的 mutation 倖存，無測試擊殺（單因子情境可達，疑測試缺口）；未重跑。owner 總管。NV |
| **PANDAS-FLOOR-2-0-0-COMPAT-OBS** | OPEN | PANDAS-FLOOR-2-0-0-COMPAT-OBS：requirements 下限 pandas>=2.0.0，assert_frame_equal(check_exact) 於 2.0.0 對 object 浮點從未實測；P3 被動觀察，不憑文件提高下限，需有 Python 3.11＋pandas 2.0.0 環境才驗。 |
| **WORKFLOW-PAUSE-3-DATA** | HOLD | WORKFLOW-PAUSE-3-DATA：update_macro_history／update_sector_flow／update_macro_forward_test 三支資料 workflow 為客戶手動停用（DEC-185），恢復條件與時點、3 筆陳舊 queued Run 是否取消皆未裁示；重新啟用與取消 Run 未授權。NV：現行啟用狀態未重查。 |
| **BL-L2942** | OPEN | OB-1-D3：規則式摘要未揭露被省略的 Top-N 行動（coverage 有、摘要無），修法需新增詞彙與簽章變更，Gate-needed，owner 客戶裁示；任何動摘要詞彙或簽章時才處理，不自行施工。 |
| **O1-1318-NB-4** | OPEN | O1-1318 殘餘 nit：__post_init__ 一致性僅涵蓋四欄；unexpected fact state 為不可達死碼（M28）；非 date 之 as_of 丟裸 TypeError；自造突變測試不守 repo 檔。非阻擋，可不做。 |
| **GOV-B3-D6** | OPEN | GOV-B3-D6／D7／D12(b)：.py 註解與 docstring 約 402 行／192 檔、HANDOFF 歷史段、BACKLOG、workflow 註解、docs 的「CLAUDE.md §…」舊稱懸空；不改歷史／裁示檔，依 0.1／38.7 換算；僅 test_agent_definitions_guard 要求 .claude/agents 含「§-2」。另案。 |
| **FLAKY-P3-HOLDINGS-ID-HASH** | OPEN | 持股殼測試誤中 Streamlit 元件 id 雜湊（P2）：#1409／#1410／#1420／#1421 已修；客戶已核股票 A 方案（c7477616655：確認保留、不放寬）；#1420 D1／O1 PASS；殘餘缺口：形似元件 id 的可見 hash 未全修，登記追蹤；不得放寬斷言。 |
| **WF-DIRECT-GIT-PUSH** | OPEN | WF-DIRECT-GIT-PUSH：calibrate_health_weights／export_db／recalibrate_macro／update_forward_test／update_fundamentals／update_health_history 六支 workflow 仍含 git push；逐支查證完成（O1，c7572586166 Q26）：直推受保護 main 必 GH006 → 見 WF-PUSH-PROTECTED-MAIN；競態無失敗證據。DEC-172 受控例外歸屬仍 NV（恢復條件＝查 DECISIONS DEC-172 原文），規則或 workflow 在此之前不改。owner AI2 |
| **S1-COUNT-ALLTEXT** | OPEN | #1451 計數改為整頁所有元件文字（G1 SHOULD，不阻擋）；與 A1 `_is_loopback` 候選相同處理：`tests/test_official_market_day_service.py` 已有 parity 測試，不另立案。 |
| **XV-VALID-COUNT-INSUFFICIENT** | OPEN | XV-LOW-REGISTER 補列：XV-VALID-COUNT-INSUFFICIENT（有效判斷檔數須排除 ⬜＋契約漂移全部判不出列）；有任務碰到才處理。 |
| **XV-ASOF-LEN-UNREACHABLE** | OPEN | NV：XV-LOW-REGISTER 補一句：個股路徑接補值偵測前須先處理 price_asof_label 字樣超長（54>46）並補長度測試。（NV） |
| **BL-L2056-2059** | OPEN | NV：BL-L2062 補一句：重啟時另須處理 probe_finmind_monthrev（測試綁路徑）、probe_tw_sources（push 觸發），且驗收區分『YAML 不在 main』與『Actions UI 歷史項』。 |
| **ENV-PANDAS-30X-OVERFLOW** | OPEN | 本機 pandas 3.0.5 下 `tests/test_stock_latest_ohlcv.py::TestInvalidData::test_bad_values_never_become_zero` 5 failed（OverflowError "int too large to convert to float"；main 0b05286c 重現）；CI 用 pandas 3.1.2：#1536 最終 head 993f7870 的 Fast checks job 147813969135 conclusion＝success（log `Downloading pandas-3.1.2`）；較早 head 4c8ddcf1 的 job 147796090091 conclusion＝failure（另案守衛，非 pandas），僅補充該測試在 3.1.2 下 PASSED；`requirements.txt` L74 為 `pandas>=2.0.0,<4.0.0`，容許 3.0.x。候選：提高下限或程式端防護；另案評估，不在本列施工。Producer＝`requirements.txt`、`data_loader` 讀值；Consumer＝本機與使用者環境。owner：總管；P2。 |
| **ENV-LOCAL-1208-MONEYDJ** | OPEN | NV：B1 報告本機 moneydj 零請求測試失敗，無法重現。派工所稱檔名 `tests/test_1208_moneydj_zero_requests.py` 不存在；實檔 `tests/test_issue1208_moneydj_zero_requests.py` 在 base 本機 33/33 passed（`-k provenance` 1 passed）。疑環境或執行順序相依，待 B1 提供失敗輸出再查。owner：B1；P3。 |
| **SEC-TRAILER-1535** | OPEN | 資安事件紀錄（已處置、留追蹤）：#1535 A1 的 5 個 commit 中 4 個（0daa61dc、480ce38f、bd8bf3df、91338374）帶 Co-Authored-By／Claude-Session，repo 為公開。處置：不 force-push；以 AI2 訊息 squash，main 的 merge commit 437c3d62 未帶；A1 已告知不再犯，後續 commit 查無。殘留：PR 分支歷史仍留該 4 個 commit。owner：總管；P2。 |
| **QA-FULLSUITE** | OPEN | 流程改進證據：#1536 兩度漏掉既有守衛（safe_degrade_1202、b7 read_error AST allowlist），因未跑全套。現行派工要求程式 PR 的 QA PASS 須附全套 failed／passed 數；首例 O1 c7532106025（1 failed／56823 passed，唯一失敗 test_batch_z59 為環境因素）。是否升格為 PROJECT_RULES 條款待客戶／AI2 裁示。同類流程證據（本輪，可查 FACT）：#1542 於 2026-12-09T00:02:02Z 合併，GPT 差額（#1199 c7534771927、c7535183915）由 #1546 於 01:13:54Z 補上；A1 對無真衝突的 #1550 merge main（1874c9ff；O1 c7538148684 僅 merge 差額 PASS）。改善提案（出處：AI2 派工訊息，GitHub 無留言可驗＝NV）：派工明寫忽略 behind_base、QA PASS 後禁再推。owner：AI2；P2。 |
| **UI2-1672-TEST-NITS** | OPEN | #1672 O1 c7611547494 測試 NIT 承接（owner A1，P4）：①`tests/test_ui2_diag_tiering_browser*` 補 details 為主 block 末位子元素的斷言；②settings_ia 測試 render_diag mock 回 None，旗標開即炸，改為回傳合法 VM；③G1 c7611944151 SHOULD：預設旗標鎖偏弱，測試應鎖住旗標預設值為關，並驗證關閉時的 byte parity。僅測試、不改 src；待 A1 下次碰相鄰測試時同批，不單開 PR。 |
| **NAS-PROXY-TLS-VERIFY** | OPEN | NAS `/proxy` 通用中繼仍 `verify=False`（`src/data/proxy/nas_server.py` 第 382 行，#1692 head e1485f38；第 51 行 `urllib3.disable_warnings` 亦仍在）；#1692 只修四個 NAS 直連 fetcher。風險：中繼回傳內容缺上游 TLS 真實性保證、可能被中間人竄改，違反 Fail Loud, Never Fake 的資料真實性前提。出處 D1 c7611691524 NIT。修法須先查證：中繼實際打到的上游站台清單與各站憑證鏈相容性（含 TWSE 憑證在嚴格 X509 下的已知問題）；SSLError 照四 fetcher 模式如實失敗、不降級。與 BL-L3250 的 /proxy 502 脫敏為不同缺口。owner B1，QA G1，優先 P3；部署屬本人 Gate（包 F），NAS 實機驗證 NV。 |
| **UI2-FUNDAMENTAL-WIRING-FRESHNESS** | OPEN | UI2 財報欄位接線之新鮮度驗收條件（owner B1 資料／A1 顯示，QA O1＋P1，P3；未動工，依 §39 須有具體接線任務才動）。現況（B1 c7611566735）：UI2 財報欄位全為 `_not_provided`，基本面項目顯示 ⬜尚未提供，未冒充新鮮度；快照最新 115Q2、落後一期（P1 c7611544263）。接線 PR 驗收條件：(1) 須同時接 fundamental 新鮮度事實並顯示資料季別（例 115Q2），未接入時維持 ⬜尚未提供、不判新鮮；(2) 依法定公布期限判定新鮮度，落後如實顯示、不冒充最新；(3) 114Q1–115Q1 屬事後回補，標為「僅現況篩選、不可 PIT 回測」；(4) 快照缺發布日欄與版本號，屬已知限制。關聯：本人包 H（財報落後一季是否手動觸發 update_fundamentals）。 |
| **PIT-PUBLISHED-AT-PRODUCER** | OPEN | 全站目前沒有任何 published_at producer（P1 c7613042865）：G-D1 assembly `_pit_ok` 在 fetched_at=None 時只驗觀測日 ≤ 產生日；G-D2 較嚴的 evidence_state 沒有 caller；G-B2 財報快照沒有發布日欄與版本欄（114Q1–115Q1 為 07-05 補抓）。producer 補上之前，PIT 回測不可宣稱可用。關聯 DGPIT-LAYERED-GAPS（HOLD；官方發布時刻與 published_at 欄位契約仍待，本列為 producer／assembly 面，非同義）。owner B1／P1，QA O1，P3。 |
| **TWSE-CATCHUP-WIRING-GUARDS** | OPEN | #1694 接線時的兩項守則（G1 c7613627543）：①休市表須年度快取，判定最多呼叫 11 次，不得放大出站；②長假連續 stale 須有停手規則。owner B1，QA G1／D1，P2；workflow 接線仍屬本人 Gate（STK-TWSE-OPENAPI-AUTO-BUILD 所列）。 |
| **UI2-1675-NAV-EXPAND** | OPEN | S01 本人 2026-12-11 具名核准（DEC-252）股票跨頁跳轉擴充（#1675）：A1 在原相容批僅用既有導覽鍵，不帶代號／URL／私值，保留原旗標與 Visual／QA／正式啟用 Gate；先核已合 PR，不重開舊施工。已核准待施工。owner A1，QA O1／D1。 |
| **TREASURY-READONLY-STUDY** | OPEN | S03 本人 2026-12-11 具名核准（DEC-252）：待 home.treasury.gov 原生網路許可且具名權利核後，一次唯讀研究；先前拒絕不重試、不改道，不保存、不接正式來源、不付費。待環境放行（平台原生網路許可由本人處理）。owner D／G1。 |
| **UI2-BROWSER-MISSING-TESTS** | OPEN | S11 本人 2026-12-11 具名核准（DEC-252）：CI 增加 13 項遺漏測試，僅單行 workflow 修改（`-m ui2_browser tests/test_ui2_*.py`），兩 Streamlit 版本 217 測、原 5/5 與不得 skip 不降，原相容 PR 一次推，無其他 workflow 變更。平台拒絕工程修改 workflow，改列待本人親自套用（本人包 c7603745451 第二節第 5 項；目標為 `.github/workflows/pr-check.yml` 第 151 行現行三檔 pytest 行，單行改為 `tests/test_ui2_*.py`）；D1／A1 僅備單行內容與測試清單。owner D1／A1，QA O1／G1。 |
| **11549-ATTRIBUTION-CLAIM-DRIFT** | OPEN | 資料層 `ATTRIBUTION` 仍寫「資料集 11549，OGDL 第1版」（`src/data/stock/twse_daily_ohlcv.py:95-98`，`twse_daily_table.py` 沿用），而 GPT 定稿 c7604768089 四(c) 要求 11549 顯示去除未核授權宣稱；A1 #1689 逐面核對未外露任何 UI 面（#1689 前 main 之 `SOURCE_LABEL` :94 亦仍含「OGDL 第1版」）；「第1版」依據 R23.79 原文，data.gov.tw 平台拒絕＝NV；未證前不改值、不外露（G1 c7619174839；AI2 轉述）。owner B1／G1，P3。 |

## 7. 其他

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **DEC076-CONFIRM** | GATE | 待客戶確認兩項（①指標危險度口徑：現行 overall_verdict 為 worst-of，客戶描述可能是觸發計數；②⚡行動頁例示射程：swap／汰弱換強與 DEC-054 七種 Action、DEC-022 再平衡硬禁令界線，指回 CV1-FU-02／03）。C1′ 等 ①。維持 pending、與 C2 分開，未確認前不改口徑不改程式。owner：客戶；出處 DEC-076／DEC-080。 |
| **CV1-DR-06** | OPEN | Q-z39（9項明細放哪）、Q-z40（「▸詳細」預設收起／展開）、Q-z41（是否採舊分頁上限）是否已被 DEC-051／DEC-052 吸收未逐題宣告；須人工對照後向客戶確認，勿逕寫已裁示。owner：總管→客戶。 |
| **CV1-DR-07** | OPEN | S1-6_COMPLIANCE_COPY_GUIDE §6 待客戶確認清單（含「燈號可否留」）與 S2-PRD §7 拍板清單各題是否已有裁示；另組逐題核對、未答者送題（前提已因 DEC-054 改變）。owner：總管→客戶。 |
| **CV1-RC-01** | OPEN | 客戶2026-10-15 MSG1 產品方向候選（Core Decision＋Context Overlay、Track A/B、Structured Thesis、Decision Log、Live/Historical 分離、Event Level、Signal Families、Mobile 375px 等）；僅候選非 production rule，任何項施工前走 Decision Gate，不預設為 Batch 1（DEC-015）。owner：客戶。 |
| **CV1-RC-05** | OPEN | Q-z30＝B（解讀為9/21五個 fix(合規) commit 不帶入 main）題意靠對映；核對當時題目原文，僅歷史澄清。owner：總管。 |
| **CV1-RC-06** | OPEN | 台股資料 MCP server（mcp_server/）標「暫擱」語意與核准者未寫明；釐清現況，接入 production 依 DEC-009 走 Decision Gate。owner：總管；出處 #574。 |
| **CV1-FU-02** | OPEN | DEC-054 是否延伸至再平衡 Action（DEC-022 再平衡硬禁令保留）；部位層級「減碼」與投組層級再平衡界線未裁示；有再平衡相關 Action 施工需要時附推薦送題，裁示前不得以 DEC-054 推翻 DEC-022。與 DEC076-CONFIRM② 併看。owner：客戶。 |
| **CV1-FU-03** | OPEN | DEC-054 七種 Action 是否封閉清單，與 suggest_action 語彙（汰弱／強制停利／分批停利／暫停加碼／加碼 X%／巡航）如何對映未裁示；Action Layer 施工前送題，不得改寫現行推播語彙。owner：客戶。 |
| **CV1-FU-04** | OPEN | DEC-054 第4點稱 Thesis、Core Decision／Context Overlay 為既有護欄，但 repo 無其正式 DEC／規格；依 Thesis break 產生強 Action 無正式依據，施工前須先走 Decision Gate。owner：客戶。 |
| **CV1-FU-06** | OPEN | src/config/persona.py::TAIWAN_ADVISOR_PERSONA 第1條「請給出明確的動作與情緒形容」經 systemInstruction 注入多個 AI 出口，與 DEC-054 第2、6 點衝突；另案改前先出新舊樣張，不構成動工授權。owner：總管→客戶。 |
| **VN-05** | OPEN | 雙軌選股（Growth/Momentum＋Value/Mispricing）研究候選；改公式須 Gate G1／G5。owner：客戶。 |
| **VN-06** | OPEN | Core Decision＋Context Overlay 分層研究候選（Gate G1）。owner：客戶。 |
| **VN-07** | OPEN | 說明標的入選／未入選／被移除原因（Approved Backlog，須獨立 Batch 指派）。owner：客戶指派。 |
| **VN-08** | OPEN | Near Opportunity／Watchlist：接近條件標的與觀察清單，「接近」門檻須 Gate G1。owner：客戶。 |
| **VN-09** | OPEN | 方向性 Action 與生命週期（Gate G2、G1）；DEC-054 允許有證據的方向性 Action。owner：客戶。 |
| **VN-10** | OPEN | Action 方向與部位大小分開決定（Gate G3）。owner：客戶。 |
| **VN-13** | OPEN | 可由機器評估的 Thesis 研究候選（G1）；CV1-FU-04 缺正式規格。owner：客戶。 |
| **VN-14** | OPEN | Thesis 狀態 weakening／broken／not_evaluable 研究候選（G1、G2）。owner：客戶。 |
| **VN-18** | OPEN | 多源資料衝突處理與揭露（Correctness-Tech Debt；Gate G7?）。owner：總管。 |
| **VN-21** | OPEN | 事件→公司→Thesis→投組→Action 傳導鏈研究候選（G1、G2、G5?）。owner：客戶。 |
| **VN-22** | OPEN | 證據去重與因子分群避免重複計分研究候選（G1）。owner：客戶。 |
| **VN-23** | OPEN | Market Regime 作為 Context 非 Core 研究候選（G1）。owner：客戶。 |
| **VN-26** | OPEN | 替代候選與機會成本研究候選（G1、G3）。owner：客戶。 |
| **VN-27** | OPEN | Decision Log 記錄每次決策（Approved Backlog；儲存格式 G8?）。owner：客戶指派。 |
| **VN-28** | OPEN | User Override 使用者覆寫系統決策並留紀錄（G2）。owner：客戶指派。 |
| **VN-30** | OPEN | 規則、資料、Thesis 版本化（Correctness-Tech Debt；G8?）。owner：總管。 |
| **VN-31** | OPEN | 新規則 Shadow Mode 影子運行不進 production（G9）。owner：客戶。 |
| **VN-33** | OPEN | 產業／典範轉移雷達研究候選（G5、G1）。owner：客戶。 |
| **VN-34** | OPEN | 每日簡報與每週回顧（Approved Backlog；推播出口 G6?）。owner：客戶指派。 |
| **B2-FU-5** | OPEN | 1.0-B2 稽核 NIT：(a)已登入收到 consume 成功 error 回呼可能重綁 (b)構造 ?error= 清掉 gs (c)sync_silent_marker docstring 漏寫入者 (d)LoginRequiredError 記為 watchlist_error (e)強化構想 allowedOrigins／HKDF／revoke (f)死碼 _apply_active_sheet；有指派或 bug 才動。owner：總管。 |
| **UIA-14** | OPEN | 找標的選股結果卡 🟢 運作中但名稱與本益比都沒取得（部分失敗未揭露，Fail Loud）；改用「部分可用」態；根因符號未查證，施工前先確認修法單一。owner：總管；出處 BP-B0b。 |
| **UIA-FU-1** | OPEN | 共用 tab_macro_v2::overall_verdict 在「已嘗試更新但燈號全失敗」或「只有灰色代理列有值」時寫「尚未載入資料」，把失敗說成未載入；失敗與未載入分兩態，須另批指派。owner：總管。 |
| **UIA-FU-4** | OPEN | M1B 代理值有值且 N＝M 時 overall_verdict 仍印「五桶全綠」（分母是否計入／排除代理列已由 BP-DR-19 Q5=A 裁示，DEC-062）；依該裁示另批實作。owner：客戶。 |
| **VN1-C-APP-READY-AUDIT** | OPEN | App-ready architecture audit（客戶2026-10-19方向）：未來安全點才做，只 audit／research，不替換 Streamlit、不 refactor、不中斷主線；安全點時由客戶指派。owner：客戶。 |
| **VN1-MT-YIELD-CLI** | OPEN | 長天期公債殖利率＋景氣領先指標水位與方向（含方向組合、歷史泡沫案例比較）：30Y、美國／全球 CLI 不存在，^TNX 與 DGS10 不同源不得混源；改方向規則／新增取數源＝Decision Gate；歷史案例只作研究比較不得成門檻。owner：客戶。 |
| **DH-MACRO-FWD-ASOF** | OPEN | DH-MACRO-FWD-ASOF：inputs_as_of 標 ^TWII 當日但 jqavg/ad_ratio 為前一日（日期標示不實）；per-leg as_of 欄已由 C1 #913 落地，改 inputs_as_of 語意半仍未授權（需 bump schema）。 |
| **DH-FWD-RECON** | OPEN | DH-FWD-RECON：前進式驗證對帳——選股純價格報酬 vs 0050 含息（偏向 0050）、未處理減資分割、基準僅一年；待指派（DEC-025）。 |
| **DH-HEALTH-HISTORY** | OPEN | DH-HEALTH-HISTORY：健康度歷史機制存在、追蹤清單空、排程停用；是否啟用須客戶裁示，送題時附推薦方案。 |
| **DH-ETF-FFILL** | OPEN | DH-ETF-FFILL：ETF 價／報酬整張 ffill()，尾端 NaN 以前日收盤當現價、as_of 用今天（DEC-028/§1）；待指派。2026-12-09 consumer 稽核排除（B1）：ffill 揭露已由 Z48 attrs 完成；剩餘排除／降級＝G4／DEC-028 語意；owner AI2／客戶；恢復條件＝客戶裁（#1199 c7568940926）。 |
| **DH-MKTSCORE-DENOM** | OPEN | DH-MKTSCORE-DENOM：大盤分 4 腿分母解讀待確認（疑點未具體）；先內部查證，確有多讀法才送客戶裁示附推薦。 |
| **DH-EXPORT-LABEL-READING** | OPEN | DH-EXPORT-LABEL-READING：出口燈名「台灣出口金額 YoY（海關）」為依資料內容讀出，待客戶業務驗收（#910 已合併，未驗收）。 |
| **DH-M1B-COVERAGE** | OPEN | DH-M1B-COVERAGE：M1B 代理值在覆蓋率計算中仍算「有資料」（口徑待確認，DEC-037）；待指派或動覆蓋率時處理。 |
| **BL-L696** | GATE | C1′（指標危險度）：16 燈日期閘（僅限有可追溯日期且有核准規則者）、bias_240 估算、fut_net 凍結一致性、出口 freshness；等客戶裁示 DEC-076①（worst-of vs 觸發盞數）才能動，不得混入零輸出變更 PR。 |
| **BL-L702** | GATE | C2b：依 DEC-080 方向實際套用 eligibility（BIAS240／PCR 法人估算退出計分、PMI carried_forward 條件）並升 RISK_CAP_RULESET_VERSION；待 C2a 觀測結果後送客戶 Gate，未裁不得改計分。 |
| **DH-LI-ASOF-SEMANTICS** | OPEN | DH-LI-ASOF-SEMANTICS：C1 帳本 li_as_of 可能是補位平日列、inst_as_of 只判非空，語意限制需揭露或改定義；待指派。 |
| **DH-C2GATE-DOC-DRIFT** | OPEN | DH-C2GATE-DOC-DRIFT：C2 Gate 研究列出 13 項文件不一致（(1)(4)(6)(7) 已處置，其餘只登記，含稽核檔 DATA_HEALTH_AUDIT 同句未改）；待文件同步批逐項改正。 |
| **DH-C2A2-PY312-CP950** | OPEN | DH-C2A2-PY312-CP950：未測 Python≥3.12 與 Streamlit Cloud／Windows cp950 環境對 shadow 自驗的影響；環境限制下待實機驗證。 |
| **DEC092-INDUSTRY-TREND-RS1** | OPEN | DEC092-INDUSTRY-TREND-RS1：產業趨勢研究報告（docs-only）已產出待客戶閱讀；現有資料僅能 baseline（單季營收 YoY 僅2點）；不得接 production、不得新增 API／MCP、AI 不得判定產業興衰；下一步等客戶閱讀裁示。 |
| **AB0-FUND-SYNC-SCOPE** | OPEN | AB0-FUND-SYNC-SCOPE：唯讀查證姊妹 repo my-Fund-dashboard shared/ 單向同步是否會覆蓋 shared/decision_digest.py；查證前不得當已確認事實引用。 |
| **AB1-PERCENT-DOMAIN-CONSTANT** | OPEN | AB1-PERCENT-DOMAIN-CONSTANT：builder 百分比定義域 0..100 為字面值，宜改具名常數；低優先、無已知錯誤。 |
| **AB2A-COMMENT-DRIFT** | OPEN | AB2A-COMMENT-DRIFT：decision_digest_grounding／terms 註解仍寫舊式 holding:<portfolio_id>:<symbol>，實作為長度前綴 holding:<len>:...（DEC-095 (b)）；僅註解漂移，順手改。 |
| **BUG-SHEET-TITLE-SWALLOW** | OPEN | BUG-SHEET-TITLE-SWALLOW：舊 gsheet_portfolio.get_sheet_title 仍 except Exception 回空字串吞例外（違 §1 Fail Loud）；新 UI 已用 fail-loud read_sheet_title（#927），舊函式須改 raise 或移除。 |
| **XV-C03** | OPEN | XV-C03：cron 推播同代號兩列只留第一列，UI 與深度風險相加一致、僅 cron 少算（MED）。2026-12-09 consumer 稽核排除（B1）：LINE 推播同代號保留首見；相加／均價加權＝業務語意，屬客戶 Gate；owner AI2／客戶；恢復條件＝客戶裁均價規則（#1199 c7568940926）。 |
| **XV-C04** | OPEN | XV-C04：推播用全組合聯集、UI 用選定本，持股範圍不一致（MED）。2026-12-09 consumer 稽核排除（B1）：推播範圍聯集 vs UI 選定本＝業務範圍；加註＝新文案（Stop #12）；owner AI2／客戶；恢復條件＝客戶裁範圍／文案（#1199 c7568940926）。 |
| **XV-M5** | OPEN | XV-M5：無風險利率取不到時退回固定值或0且不揭露，夏普偏寬（§1）（MED）。2026-12-09 consumer 稽核排除（B1）：rf 退 0／5.33；揭露需改健檢判定＋畫面文案（G3）；owner AI2／客戶；恢復條件＝客戶裁 G3／degraded 規則（#1199 c7568940926）。 |
| **XV-C13** | OPEN | XV-C13：停牌／下市／改名無處理，舊收盤被當現價（MED）。2026-12-09 consumer 稽核排除（B1）：停牌舊收盤是否計入＝G4 客戶 Gate；owner AI2／客戶；恢復條件＝客戶裁（#1199 c7568940926）。 |
| **XV-LOW-REGISTER** | OPEN | XV-LOW-REGISTER：Cross-View 稽核 LOW／MED 殘項彙總（XV-M7/M8、C13b、X3/X6~X8、C06~C15、ETFSMART-SUFFIX、LINE-TOTAL-NAN、TEST-SYMMETRY-C4、UNJUDGED-COUNT-FX 等）；有任務碰到才處理。 |
| **FX-CANONICAL-GATE** | GATE | FX-CANONICAL-GATE：外幣換算正式定義（asset／cost currency、FX source、FX as_of、canonical TWD value）另開客戶 Gate；定義前外幣資產不得與 TWD 加總（DEC-101(1)）。 |
| **P1R-AB2A-FIVE-SECTION-REWIRE** | OPEN | P1R-AB2A-FIVE-SECTION-REWIRE：AB-2a 程式寫死五段（SECTION_KEYS、G5、decision_digest_summary），須依新輸出格式內部改動。 |
| **P2R-P4-CHARTA-LEGEND-TITLE-WORDING** | OPEN | 圖 A 圖例標題「MA 均為最新值，參考的水平線」易被誤讀；涉客戶可見文字，先判是否屬 UI 草稿先行。登記非動工授權（§-1）。出處 PR #987 QA。 |
| **FUI-CONFIDENCE-LABEL-RENAME** | OPEN | 易讀成機率的覆蓋度標籤改名：「信心度」（confidence_pct）→「資料齊備度」、「訊號可信度」；不改數字與語意。git grep 無「資料齊備度」。金融語意風險。 |
| **FUI-ADD-WATCH-CTA-DISABLED** | HOLD | 「加入觀察」CTA 維持 disabled；啟用須另開 ME-P2／HI-5 Gate（DEC-021）。 |
| **FUI-PB-CURRENT** | OPEN | 單檔 Current 估值補 PB（既有資料）；P2。 |
| **MKT-RB-PE-MULTIPLE** | GATE | 「合理 PE」multiple 區間與 rationale 未核准；同 EPS-SOURCE。DEC-125。 |
| **MKT-RB-GROWTH** | GATE | growth assumption 未核准，不得發明。DEC-125。 |
| **MKT-RB-HORIZON** | GATE | EPS×PE 情境 horizon（TTM／NTM／年度）未核准；EPS 與 PE 須同時間軸。DEC-125。 |
| **MKT-RB-UPDATE-FREQ** | GATE | 大盤 EPS／PE 更新頻率未核准。DEC-125。 |
| **MKT-RB-FORMULA** | GATE | 大盤 EPS×PE 情境矩陣正式公式未核准，不得直接產生買賣 action、不得 productionize；客戶開 High Gate（DEC092-EPSPE-HIGH-GATE）後才可設計。 |
| **MKT-RB-TW-DEFINITION** | GATE | 「台股趨勢」正式定義未定義（decision_digest tw_trend＝NOT_DEFINED）；併 VN1-MT-TREND-DEF。DEC-125。 |
| **MKT-RB-CROWDING** | HOLD | 「市場擁擠度」repo 無定義無資料，定義權在客戶；定義前不研究落地。P3。 |
| **MKT-RB-INTL-CONTRACT-INVENTORY** | OPEN | 國際趨勢 11 維度 contract 盤點初稿（結論：無已核准趨勢 contract，僅單指標燈），待第二組獨立複驗；單組未窮舉。P1。 |
| **MKT-RB-FED** | HOLD | Fed 政策維度：現有 FEDFUNDS fetcher，無趨勢維度定義；待 INTL-DEFINITION。P3。 |
| **MKT-RB-MAJOREQ** | GATE | Major Equity Markets 清單未定義，由客戶定義。DEC-125。 |
| **MKT-RB-AXES-INDUSTRY-READING** | GATE | 確認「不得第三、第四套市場主軸」與產業趨勢的關係（文件組讀法：產業趨勢屬標的層，推論）；blocked-on-customer，客戶確認或推翻。DEC-125 疑點 1。 |
| **MKT-RB-NAMING-MJ-ALIAS** | OPEN | financial_health_thresholds 22 個 MJ_* 過渡 alias 與 diff_mj_health 等同值並存 key；有任務碰到時收尾移除，禁巡邏。P3。 |
| **MKT-RB-NAMING-CHIPRADAR-LOCAL** | OPEN | chip_radar.py 區域變數 _mj_v（實為大戶比例）命名形似 mj，有任務碰到該檔時順改。P3。 |
| **BL-L1779** | OPEN | macro_fwd_test_store 原子寫入殘留風險：並行 append 無鎖可互蓋新列、目錄 fsync best-effort、首次建檔 0o644、hardlink 斷鏈；cron 單行程，無實際 bug 不動(§-1)。孤兒 tmp 已由 #1043 處理。 |
| **BL-L1840** | OPEN | calibrate_health_weights.check_inputs_fresh 對缺 fetch_outcome 之標記判 UNDETERMINED 擋下；main metadata 仍有 UNDETERMINED 項(NV 對應 tw_pmi)；不放寬閘門，待新 producer 資料 PR 帶 fetch_outcome 後以無寫入 dry-run 複驗。DEC-148/155。 |
| **BL-L1965** | OPEN | 候選池視窗(_candidate_pool 用末 3 列)與 C4 目標三月不一致：先做 A(meta 診斷差異數、不改池)；改池視窗＝Decision Gate(合成池 −26%、歷史 cohort 不可比)。DEC-154。 |
| **BL-L1966** | OPEN | SHORTAGE_VERSION 仍 shortage_screen_v1，凍結資料無版本欄；設計偏好 meta＋側檔 freeze_meta(加性、不動 picks schema)；升版與位置為 Decision Gate，無 Schema Gate 不施工。DEC-154。 |
| **BL-L2009** | OPEN | sector_flow 2026-10-23／10-26 無列原因 NOT VERIFIED(既有、非新引入)；查明缺列原因，不得補假列。 |
| **BL-L2117** | OPEN | 外資 L3 另案：finmind_inst.parquet 僅外資，投信／自營只在 BFI82U 單日 session 路徑；headless 缺口未補，補須客戶授權（G-F 系列）。owner 客戶。 |
| **BL-L2133** | OPEN | field_from_spec 對 value=''／NaN 產出 OK（防禦深度缺口，real_canonical 前置驗證目前擋住）；修須 Gate。owner 總管。INFERENCE |
| **BL-L2135** | OPEN | Q4 階層 tie-break 與 holdings_rows 輸出依呼叫端順序（add 順序反轉結果不同）；修須 Gate。owner 總管。 |
| **BL-L2140** | OPEN | 風險上限句為固定措辭（DEC-081 Q2-2）；cap MISSING 與 OK 同文字，屬投資語意缺口；修須客戶裁示。owner 客戶。 |
| **I1140-TODAY-TZ** | OPEN | get_twii_trend_view(today=None) 用主機 date.today()，日 K 路徑用台北日；部署主機時區≠台北會日期差。條件觸發；owner 總管。 |
| **I1140-COVERAGE-MIN** | GATE | complete 非全覆蓋且無最低覆蓋率門檻；DEC-215 只裁母體口徑（方案 B），門檻值屬業務語意仍待客戶裁示，AI 不得自設百分比。owner 客戶。 |
| **I1140-ETF-FAMILY-ABSENT** | OPEN | ETF 家族部分成員缺席時 L3 未揭露（承襲 L2 Z43）；接線 Gate 重審時處理。owner 總管。 |
| **I1140-MARGIN-NAT** | OPEN | get_margin_fact(today=pd.NaT) 歸 read_exception；有 caller 傳 NaT 時處理，低優先。owner 總管。 |
| **I1140-SECTOR-UNOBS-LABELS** | OPEN | 板塊 3 個長期未觀測標籤成因 NV；有任務碰到板塊分類時查證。owner 總管。NV |
| **I1140-MACRO-STATE-NONCANON** | OPEN | get_macro_state 對非 canonical effective_regime 洗成 neutral 且 is_loaded=True、light 直通不驗；不動 normalize_regime；有實際錯誤或客戶裁示才改。owner 客戶。 |
| **I1144-DG-HEALTH** | GATE | market.health 0–100 範圍驗證（併 I1140-DIGEST-HEALTH-RANGE）：未授權、獨立 Gate。owner 客戶。 |
| **DEC178-AGENT-BASH-READONLY-ENFORCEMENT** | OPEN | 三 Agent 的 Bash 唯讀僅指示性約束，非機械強制；是否於 settings permissions 加指令層規則須客戶另裁示；本批不改 .claude/settings*。owner 客戶。NV |
| **DEC178-QB3-TOKEN-AB-PROTOCOL** | OPEN | 有／無 Agent 定義的 Token A／B 比較協定（n≥3、固定 prompt、只寫區間與 n）；不得縮小驗收範圍換較低 Token；不構成 Q5 重議；待 AI2 指派。owner AI2。 |
| **DEC178-QB3-ZEROMEM-V2** | OPEN | 零記憶接手補題（未接線不判正常、被要求重做已完成工作陷阱題）；真正冷啟動 CLI 需客戶端人工；P3，待指派。owner 客戶／總管。 |
| **BL-L2855** | OPEN | Issue #1202 殘留邊界：field_from_spec 空字串／NaN、validate_ohlc_window(as_of=None)；Real 路徑不可達，維持登記不動，待 Decision Gate。 |
| **BL-L2943** | HOLD | OB-2 介面差額（semantic fingerprint、trace 欄位、budget／rate、cache 讀寫、退避策略）需跨模組 production contract 或 Schema 變動，列 Gate；OB-2 code 維持 HOLD，下一個最小 gate＝OB-2-FINGERPRINT-ONLY-CODE（未提出、未授權）。 |
| **BL-L3007** | HOLD | HEADLESS-MVP-IMPLEMENTATION：待另送 Decision Gate，未提出、未授權；證據達標前不得施工，不得因有原型或資料集授權標示自行施工。 |
| **BL-L3012** | OPEN | LOOKUP-MVP-DGLIC-EVIDENCE：官方資料集（data.gov.tw 91998 上市一般業、94865 上櫃一般業、政府資料開放授權第1版）逐資料集 A／B／C 唯讀取證，含 mopsfin 連結適用性與自動化存取限制。寄官方詢問信已因客戶 NO-MAIL 失效；剩客戶提供 mopsfin 條款原文或比照 DEC-231 直接授權（併 RR1206-CARD-6）。owner G1（Work 交接 c7581270667 15:56Z）。資料集編號不一致待核（G1 16:12Z，經 AI2）：上櫃綜合損益資料集 ID 在 c6969437378／c6975652541 寫 94853，在 c7009313805／本列寫 94865，兩者不能同時為真；待有權者於 data.gov.tw 核實，核實前不改判定、不擇一。KEEP（P1 判定；#1199 c7011801883，2026-11-19）：91998／11755 改採官方書面釐清；須具名有權寄件者＋明確送件授權才可對外寄送；狀態 WAIT_OFFICIAL_WRITTEN_CLARIFICATION，未寄、不得假定已獲答覆。 |
| **BL-L3015** | OPEN | LOOKUP-MVP-L3-SCHEMA：「4 碼→最新一期一般業財報事實」L3 契約裁示（候選已出，B 提）；owner 總管＋使用者。 |
| **BL-L3016** | OPEN | LOOKUP-MVP-STORAGE：資料入庫／儲存位置決策，不得新增公開 repo data cache。Decision Gate。 |
| **BL-L3019** | OPEN | LOOKUP-MVP-FIN-91995：91995 金融業綜合損益表為異構欄位，須另 Schema，不與一般業混合；本批排除。Decision Gate。 |
| **BL-L3049** | HOLD | UX-G4-ME-HINT：👤 FAKE signed_out／unavailable 的「請先登入／重新讀取」與 disabled 動作提示衝突，DEFER（總管 #7021221449 G-4，涉帳戶狀態暗示，另列下一個 UX-small Gate）；不得借 G-1 擴 scope。A11Y-F4 併行未決。 |
| **LEGACY-MACROV2-TWII-DUP-DATE** | OPEN | LEGACY-MACROV2-TWII-DUP-DATE：legacy macro_v2_service.get_twii_ohlc 不偵測重複日；傾向隨 Old UI 移除，待 Decision Gate 決定修或隨 Old UI 退場。 |
| **BL-L3089** | OPEN | OB2-SPEC-MINOR-REVISIONS：#1230 規格小修訂（P-FP-8 與 P-FP-7 的 provider_tag=None 矛盾、§9 前置漏列 fetched_at 時區／微秒〔待裁〕、表頭基準過時、約 25.6KB 偏長），於提出 OB-2 Gate 時一併修訂。 |
| **BL-L3177** | OPEN | #1247（A-SA-GSPREAD-621 tests-only）已合併；其 C1／C2 維持 HOLD，內容於他處無定義，NV。owner C3。 |
| **BL-L3250** | HOLD | #1237 NAS fail-closed 安全補丁 Draft：HOLD merge／部署；S07 本人 2026-12-11 具名核准（DEC-252）：先由有權本人／環境確認既有金鑰設定與驗證可用，才允許原最小 fail-closed 候選按原 Gate；部署／中斷風險需實機證據，不擅自切換；現為待本人親自操作（NAS_API_KEY 已設／未設；是否 HTTPS；RR1206-CARD-3）→B1 rebase（落後 main）→O1→合併。現況（2026-12-10 唯讀核對）：#1237 仍 open Draft、main 之 `nas_server.py` 仍僅「未設 KEY 警告」＝缺口未被替代；維持 HOLD，不列關閉候選；G1 清冊 c7609301699（AI2 轉）：(b) /proxy 502 脫敏（含 SSRF 403 被轉 502 洩漏解析內網 IP）移植至 B1 sec-harden PR 且該 PR 合併後，#1237 方僅剩 (a)（移植尚未發生、合併後才成立） 未設 key 改 fail-closed；(a) 部署前置 NV（repo 無 NAS 部署文件、workflow 僅證 GitHub 端 secret 名）＝本人包 F4／RR1206-CARD-3；#1237 不按年齡撤銷、未核前不合；G1 c7611881991 SHOULD：#1237 與 #1692 同檔（`nas_server.py`），且同在 A-6 鏈頭，#1692 先合，#1237 解除 HOLD 時由 #1237 方負責重基到最新鏈頭，#1237 本身不動；NV：NAS 實機的 CA／OpenSSL 對 TWSE 等站台憑證能否通過驗證，部署前須確認（本人包 F） |
| **O1-1312-NB-1** | OPEN | 契約 §7 引言日期標「台北時間」與引文統一（O1-1312-NB-1／2）；docs nit，待決策，不阻擋。 |
| **P3-LENS-SCOPE** | OPEN | P3-LENS-SCOPE：P3 計數範圍為整張 portfolios 分頁，契約 §B3 要單一組合；持股 Lens 接線前必須解掉；GPT 未放行持股 Lens。 |
| **BL-L3308** | OPEN | R2-M7：跨頁一致性專測已有（#1380，tests/test_ui2_crosspage_consistency_m7.py）；截斷／恢復情境是否涵蓋 NV；「完整必要資料未具備不得宣稱整體可靠」。owner O1。 |
| **P1-PMI-CLAIM-CROSS-TMPDIR-1** | OPEN | P1-PMI-CLAIM-CROSS-TMPDIR-1：6100 PMI 每日 claim 檔放系統暫存目錄，跨 TMPDIR／runner／容器不互斥；現無真 transport。觸發＝實作任何 PMI HTTP 取得之前必補跨 runner 互斥。 |
| **P1-S2-CONST-MOVE** | OPEN | P1-S2-CONST-MOVE：台北偏移等共用常數完整搬入 shared，並納入範圍外 3 份副本；形狀鎖允許集合不改。另案，無動工授權。 |
| **GOV-B3-D10** | OPEN | GOV-B3-D10：PROJECT_STATE 約 1296 行寫「第 37 節每一次任務都派工」與 §-2.T 第 4 條（簡單任務總管直接施工）不一致。 |
| **GOV-B3-D11** | HOLD | GOV-B3-D11：舊 CLAUDE.md／PROCESS.md 原文整檔搬入 docs/archive/historical，不直接刪；日後瘦身須先非作者 O 逐段落點稽核＋AI2／客戶裁示，不得編修組單方刪減。 |
| **GOV-B3-D12** | OPEN | GOV-B3-D12 (a)(c)：內容壓縮但原文只在分冊的段落補指標（§-2 實證、v1 請示三類省略處、判定 1／2／8 推導、37.8 三理由等）；B1／B2 新增事實句（如 §2.1 T2）未逐句驗。(b) 見 GOV-B3-D6。 |
| **RR1206-CARD-3** | GATE | RR1206-CARD-3：NAS_API_KEY 已設／未設（＋是否 HTTPS）；#1237 要合併時才提，不在關鍵路徑；涵蓋 #1237、#1110 Cloud 端 Key／認證／NAS。 |
| **BL-L3543** | OPEN | 資料契約盤點 c7459539458 表內 #1、#3～#5、#7、#8、#10～#12（TTL 文件／程式差異、VIX 備援、MACRO_THRESHOLDS 數量、旌旗定義、VIX／PMI 多用途門檻、OHLC 價格下界、文件陳舊、字面複製）未登記；需處理須另派。 |
| **DATACONTRACT-CHIPS-TTL-LABEL** | OPEN | DATACONTRACT-CHIPS-TTL-LABEL：section_chips.py 顯示「10 分」與實值 TTL_30MIN＝30 分不符（volume 600s 正確）；改字串牴觸 z10～z35 還原鏈 BASE_SHA 鎖，須先鏈頭加節；僅顯示字串，階段 2 施工，不是現在動工。 |
| **M7-ASOF-LATENT** | OPEN | M7-ASOF-LATENT（P3 潛伏）：台股快照有值但 as_of=None 時 📊 判 OK 無 chip、🗂 判 S_MISSING，兩頁不一致；production producer 不可達（僅 fixture）；恢復條件＝producer 契約使 as_of 可為空才修。 |
| **DH-PUSH-HOLDINGS-DEGRADED** | OPEN | DH-PUSH-HOLDINGS-DEGRADED：push_holdings_daily run 47744313103 降級仍 success——yuantaetfs 00982A 404、FRED api_key 未設 400、fredgraph.csv timeout；success≠資料已取得；換源、補 key 屬 Decision／憑證 Gate。owner Data Health 稽核。 |
| **S1S3-S2** | HOLD | S1S3-S2：持股空狀態 S2 BLOCKED，卡 GPT Q4 UNCONFIGURED amendment；恢復條件＝GPT 發出該 amendment。 |
| **NSR-HOSTS** | OPEN | NV：c7469889761；GPT 判非必要，維持 NV，不接入、不擴大。 |
| **DH-PMI-PUBLICATION-WINDOW-SPEC** | OPEN | 補入 BL-L702：台灣 PMI carried_forward 允許期間須先有正式規格或客戶 Decision Gate（DEC-080 第4點／DEC-029），不得自定天數；定義前不得以 carried_forward 滿足 Required Core。Q40 D6：資料月、發布可得、取得時間、產出 run 分列；reader 新鮮度依已核發布規則，欠證者未評（不硬判官方應有日）。 |
| **BP-DR-10** | OPEN | 併入 VN-09／CV1-FU-03：判斷可信度高中低判定規則屬 Gate G4，待客戶；推薦只用三級＋拆解、不顯示數字，隨 Action 規格批；規格前不顯示可信度。 |
| **GOV-C2A2-AUDIT-RAW** | OPEN | NV：保留為 OPEN：稽核報告是否須入庫立為規則，待客戶裁示；舊報告已遺失不補。 |
| **XV-LINE-TOTAL-NAN** | OPEN | XV-LOW-REGISTER 補一句：LINE format_holdings_message total=NaN/inf 拋例外；修法＝有限值檢查擋下並回事實句，不吞例外（Fail Loud）；有任務碰到才處理。（NV：原列為總管轉述，未重跑）2026-12-09 consumer 稽核排除（B1）：holdings_digest_message.py 已有 isfinite 守衛；「回事實句」＝新文案；owner AI2；恢復條件＝有任務碰到（#1199 c7568940926）。 |
| **XV-SHORT-TEXT-CORE-SAT** | OPEN | XV-LOW-REGISTER 補列：XV-SHORT-TEXT-CORE-SAT（核心 ETF 不得提停利，需依核心／衛星分別組句並與 LINE 對齊）；有任務碰到才處理。 |
| **XV-FX-ROW-NOKD** | OPEN | XV-LOW-REGISTER 補列：XV-FX-ROW-NOKD（無 KD 仍給續抱，待客戶是否從嚴解讀，屬客戶 Gate；不自行改）。 |
| **XV-UNJUDGED-COUNT-FX** | OPEN | NV：併 XV-LOW-REGISTER：外幣列另計，不併入「未判」。 |
| **BL-L1586** | OPEN | NV：併入上條；承接於資料與設定頁驗收。NV |
| **BL-L1894** | OPEN | NV：C4-D-real 補：單股 OpenAPI 備援的 ym 由 date 衍生、month_key_verified 為自證，C4-D-real 取得真實樣本後須一併複核。NV |

## 8. 自完成索引與引用完整性之未結項

| ID | 狀態 | 現況、下一步與 owner |
|---|---|---|
| **VN1-Q3-餘項** | OPEN | production 是否設定系統帳號（Service Account）仍 unknown，須依 gates 檔 VN1-Q3 節檢查確認。 |
| **VN1-PG-WIF-餘項** | OPEN | WIF 正向驗證（production_write 換 token）未實測（NV），首次正向驗證留待 Step 4 首次 production 寫入。 |
| **DH-BREADTH-COPY-NOPROXY-餘項** | OPEN | 凍結舊 UI 的 F3 擋燈仍為「可一鍵更新」語意（QA-4 NIT-4），只登記不改，併 UIM-REMOVAL-GATE 處理。 |
| **UIX-ME-SHEET-SSOT-餘項** | OPEN | Sheet CRUD 單一 SSOT 流程屬 ME-P2，未授權；須客戶指派、線框送審、High，且不得刪舊 UI Sheet CRUD。 |
| **UIX-HOLD-DEADEND-餘項** | OPEN | 持股頁入口仍只是文字（無可點按鈕）、本頁無重新載入鈕、不顯示 Sheet 名稱＋末 6 碼；屬 Legacy 新 UI，隨 UIM-REMOVAL-GATE 處理，無指派不動（§-1）。 |
| **NAV1-CLOUD-MOBILE-VERIFY** | OPEN | NAV1-CLOUD-MOBILE-VERIFY：Legacy 四頁導覽殼（NAV-1，#957）之 Cloud 手機實機點驗，已被 DEC-123／R7 五頁取代，無現行承接；除非客戶明示仍要驗收 Legacy，否則歸入 UIM-REMOVAL-GATE。 |
| **UIX-ME-DEADENDS-餘項** | OPEN | D2～D6 仍屬半 dead-end 直到 ME-P2；D10（portfolio_binder.render_login_cta 未設定句）、D11（選股網舊模式）未動；皆 Legacy，隨 UIM-REMOVAL-GATE。 |
| **XV-ASOF-餘項** | OPEN | 過期價是否仍計入市值／損益／停利仍 open（推薦不計入、標資料過期、轉 uncounted），須客戶裁示。 |
| **P1R-ROOT-LEGACY-DOCS-刪除** | OPEN | 「已被 STATE.md 吸收」未逐項驗證（R17）；須逐項比對（四條件）通過才可刪除，目前只登記、不刪不改。 |
| **NUI2-DATA-SHORT-CLASSIFICATION-REVIEW** | OPEN | Old UI／Legacy New UI 的 health／位階對應 caller 仍未盤點（範圍外），隨 NUI2-REMOVAL-GATE 處理；若判 Not Evaluated 須回送客戶，不得自行改字。 |
| **NUI2-PREVIEW-CONTROL-AXES** | OPEN | Preview 控制與 FAKE scenario 已自產品移除（`app_ui2.py` 一律 Real，`?ui2_dev=1` 不影響畫面；D2=A、R23.177、R23.178 S0；見 AC §6 與 MC 該列）；本列剩餘＝併 NUI2-CAPABILITY-MARKER-CUTOVER-ZERO（cutover 前清零）。 |
| **NUI2-MAIN-RISK-NAV-MARGIN** | OPEN | iOS safe-area／Safari／Firefox／真機導覽餘裕未驗（NOT VERIFIED），沿 NUI2-ACC-REAL-DEVICE／NUI2-VIEWPORT-FAKE-ONLY 追蹤。 |
| **NUI2-VISUAL-BATCH1** | OPEN | 仍 open：💼 Primary 圖／建議持股區間／持股表（B 類，需草稿裁示）；Light theme 對比若可達須停手回報（新三色約 2.1～2.2 不合格，Cloud 未驗）；三 tile／CTA 幾何守衛缺口、CTA 變可用後重評 DOM 順序、真機／Cloud／iOS／Real feed 視覺截圖未驗（NOT VERIFIED）。 |
| **NUI2-DATA-1054-REVIEW** | OPEN | #1054 發布端到端與 Cloud 部署 NOT VERIFIED；D2 後續另案：(a) macro_cache_reader 檔頭過期 docstring（被 z40／z63／c1 revert-pair 釘死，需同步還原鏈）(b) _leg_series 未來日期同型缺陷 (c) 畫面 age_days 負值顯示；須客戶／總管指派。 |
| **NUI2-DATA-1054-REVIEW-D1** | OPEN | 舊版 tab_sector_flow.py 仍顯示執行時間標籤；改動屬畫面文案，須核准人核准（v3 §03-2 ①；依管理公版 #1199 c7506186266 第2點；超出已核範圍或新增風險仍本人）並更新 z60 指紋，無指派不動（§-1）。 |
| **NUI2-DATA-1054-REVIEW-D3B2** | OPEN | 已提交 metadata 缺 fetch_outcome 判 UNDETERMINED，calibrate_health_weights 每季 workflow 會被擋，直到下次 Update Macro History 寫入 fetch_outcome；發布端到端仍 NOT VERIFIED。 |
| **C4-D-MONTH-KEY-PLUMBING** | OPEN | 真實資料驗證前不得宣稱全市場 STRONG 已恢復（BATCH_SOURCE_MONTH_KEY_VERIFIED=False，STRONG 暫為 0 為 fail-closed 過渡）；FinMind C4-D-real 真實取樣 BLOCKED／NOT VERIFIED；護欄靠 caller 傳 verified 旗標、非結構性阻擋。 |
| **SHORTAGE-G1-ELIGIBILITY-DISPLAY** | OPEN | 待 Gate：缺貨 G2／G3、n_ok=1～3 低分是否進正式百分位、get_ranked_picks 輸出追溯欄、N_SIGNALS_TOTAL=4 移 SSOT；未核准前不動排名。 |
| **DATA-PR-1088-MERGE** | OPEN | 發布端到端仍 NOT VERIFIED；tw_pmi UNDETERMINED 使 calibrate_health_weights check_inputs_fresh 可能阻擋（NOT VERIFIED）；proxy PMI 62.5 不得成為正式訊號。 |
| **ISSUE1127-P4-DIGEST-ASSEMBLE** | OPEN | 仍待客戶裁示（未授權）：A2 stale 入 Digest 需 Digest v2；A5／A6／A7 嵌入式 coverage 需 v2 Gate（側車不得成第二 SSOT）；接線前須先修 XV-C05；TEST-DATE-DEP-1 修復 commit 僅作者端驗證、未另送獨立 QA。 |
| **ISSUE1132-GF1-DEC161** | OPEN | 待客戶裁示：恢復廣度資料是否等於新增來源（不改 BREADTH_PROXY_SCORING_ENABLED）；G-F2～G-F6；tw_pmi 不在 CACHE_DATASET_CADENCE 補登記需另授權；signals.parquet 無禁讀測試（低優先，無授權不動）；旗標翻轉 Gate 檢查項：翻旗標前先決定 `macro_state_locker` 第 3 順位對 UI2 的去留（AUD-C19）。 |
| **ISSUE1134-DEC162** | OPEN | 未授權缺口：融資「資料疑義」資料層逐列旗標缺（v3 §02）；finmind_inst.parquet 僅外資、三類法人 headless 缺；憲法 §2.1 融資備援鏈字樣與程式不一致待對齊；無裁示不動工。 |
| **ISSUE1136-DEC163** | OPEN | runtime UI 接線仍需新 Gate：折疊需 Active Contract §3.1 例外＋SHOWN_FOLDS、板塊 Top／Bottom N 已排除（#1136 第 3 項轉錄「不含四象限、動能判讀、Top-N 推薦排序」；G-3 已核 B 方案，見 `CAPFLOW-WF-APPROVAL-REPLACE`）；接線後須實測 scroll_end_bottom 與 market_stress_reachable，且 OneBrain 為頁底、資金與籌碼區塊在其上方（NOT VERIFIED）。 |
| **I1144-B8-NAS-RELAY-PROBE** | OPEN | 既有 Proxy 與 NAS 中繼本環境未配置、未測試（NOT VERIFIED）；DG-LIC 維持 NOT VERIFIED。 |
| **I1144-COV-POP-LICENSE-EVIDENCE** | OPEN | FinMind PARTIALLY VERIFIED、TWSE／TPEX／data.gov.tw 授權 NOT VERIFIED；Coverage 母體暫不改、未設門檻、未關閉任何 Gate，COV-A／COV-C 取捨待客戶 Gate。 |
| **I1144-PUBLIC-DATA-AUDIT** | OPEN | 授權僅 FinMind PARTIALLY VERIFIED、其餘 NOT VERIFIED；data_cache 個股級 15 檔曝露與儲存架構方案 A／B／C 待客戶裁示；未下法律定論。 |
| **DEC178-QB3-9-ZERO-MEMORY-HANDOFF** | OPEN | 限制未解：同 session 子 agent、n=1、判定者為出題者；真正冷啟動 CLI／換模型／ /agents 載入 NOT VERIFIED。 |
| **ISSUE1138-TESTS-ONLY-BATCH-1114** | OPEN | 非作者 QA 與同 head 五項原生 CI 紀錄未記；Cloud／真機 NOT VERIFIED；#1139 限制 c、e、f、g、h、i 仍開放。 |
| **ISSUE1110-T2-CONN-DIAG** | OPEN | 非作者 QA／同 head 原生 CI 紀錄未記；Cloud runtime NAS／Secrets／deployment SHA NOT VERIFIED；NAS 代理探測端點待 GPT 指定；#1197 DG-LIC／DG-PIT HOLD 不變。 |
| **ISSUE-1202-FUTURE-ASOF-CLOUD-NV** | OPEN | Cloud runtime 與 ui2_browser 實機（作者本機無 playwright 未跑）NOT VERIFIED；於可辨識版本的 Cloud 部署驗證未來資料日顯示。 |
| **ISSUE-1204-G1-DEGRADE-CLOUD-NV** | OPEN | G1 降級畫面之 Cloud runtime 實機驗收 NOT VERIFIED；於 Cloud 部署版確認降級警示與導覽間距。 |
| **ISSUE-1208-MONEYDJ-RIGHTS-AUDIT** | OPEN | 另案：其他 MoneyDJ 呼叫入口（費用率／持股／中文名／追蹤指數、macro PMI fallback）之權利盤點維持獨立唯讀任務，不得視為已授權；#1119 workflow 清理與 branch protection／Secrets／NAS／Proxy 不動。 |
| **ETF-DEADCODE-ERR-NAV-ALL-TRIED** | OPEN | LOW 登記：etf_tab_single._ERR_NAV_ALL_TRIED（無 caller）與不可達之 `elif _is_active:` 分支屬死碼，且被 tests/test_issue1208_moneydj_zero_requests.py::TestGptFinalCopy 原始碼字串測試釘住；再動該檔時須同步清理並改測試（Owner 專案 AI）。 |
| **DEC191-C1-QA-NV** | OPEN | DEC191-C1-QA-NV：C1（#1212）僅 Cloud 實機顯示新來源字串仍 NOT VERIFIED；非作者 QA（PASS）與 main CI（success）已具。 |
| **UI2-DATA-HEALTH-COVERAGE-GAP** | OPEN | 資料頁尚缺：完整資料健康度、FinMind／TWSE／NAS 代理無核准健康端點、Cloud 連線結果均 NOT VERIFIED，需新授權後再做。 |
| **NUI2-LOOKUP-PROTOTYPE-VISUAL-GATE** | OPEN | 待使用者最終 Visual 確認；原型不得併入正式 New UI2；正式接線三 Gate（個股權利／PIT／Schema → L3 lookup service contract → OneBrain）HOLD，未授權。 |
| **HEADLESS-MVP-IMPLEMENTATION** | OPEN | LOOKUP-MVP L3 契約候選結論 headless 邊界 NO-GO；HEADLESS-MVP-IMPLEMENTATION 須另送 Decision Gate，證據達標前不得施工。 |
| **UI2-GAP-D1-OUTLIER-CHECK** | OPEN | 日 K 離群檢核屬 L0／業務決策，仍另議未做（與 D2／D3 同屬另案 Domain Gate）；Cloud 實機 NOT VERIFIED。 |
| **UI2-GAP-G5-REASON-COPY** | OPEN | G-5 未做：卡片原因句（新文案 Gate）；cron 是否真會寫入重複日 NOT VERIFIED；NaN＋重複混合列為已登記邊界。 |
| **C-OB-USABLE-RUNTIME-GATE** | OPEN | UI2 OneBrain 仍空殼，runtime 不可測（WORK-OB-USABILITY-DELTA，owner O1／D1 唯讀驗收，Work 交接 c7581270667 15:56Z）；O1 e9d432b5 本機核：5 頁 0 例外、fake 旗標正規化、OneBrain 槽 ⬜ 尚未開放（AI2 pool 16:45Z），維持 OPEN；真 Provider／正式 caller／W8／個資／paid API 無授權，須新決策。 |
| **WORK-OB-UI-DELTA** | OPEN | Real 殼 Audit＝⬜ 空殼（FAKE 摘要僅在 tests fixture，R23.177；AI2 pool 16:45Z），Cloud 實機一次差額驗收 NOT VERIFIED（owner O1／D1 唯讀驗收，Work 交接 c7581270667 15:56Z；SHA 不可辨識＝NV，不得宣 PASS）；真正從完整 Digest 取證須另開單一 caller 的 Stage F、coverage、安全與正式 UI Gate，未開啟。 |
| **C-OB-EVIDENCE-CONTRACT-SNAPSHOT-SYNC** | OPEN | 該測試斷言 1、2 為目前契約快照；OB-1-D3／Digest v2 經批准後須同步更新，且不得用於放行 Stage F。 |
| **B-UI2-STALE-COPY-1-CLOUD-NV** | OPEN | B-UI2-STALE-COPY-1 的 Cloud 部署畫面仍 NOT VERIFIED。 |
| **B-UI2-REAL-HOLDINGS-EXPECTATION-COPY-1-CLOUD-NV** | OPEN | 該文案之 Cloud 部署畫面 NOT VERIFIED。 |
| **C-OB-GX1-Q2-DEFERRED** | OPEN | G-X1 Q2 仍延後；該 tally 不是 completeness PASS、不是獨立 expected；OneBrain 仍 NOT READY。 |
| **B-UI2-PUBLIC-TICKER-WIRING-GATE** | OPEN | 無 production caller，使用者仍不能在 Real 查股；接線受 I1144-WIRING-GATE 與 DG-* 閘，未解除。 |
| **C-OB-L1-DIGEST-ELIGIBILITY-CLOSEOUT-NV** | OPEN | C 線結案留言 NOT VERIFIED（#1199 與 #1251 皆查無）；僅引用 GPT 總管 7058201887，須補 C 結案紀錄。 |
| **NUI2-AGGREGATOR-IMPL-MA3-MA6** | OPEN | M-A3～M-A6 與 A-T11 未做；cutover 前置 C2／C6／C7 仍含 M-A3／M-A4，尚未滿足。 |
| **B-UI2-LOOKUP-P2-QUOTE-DISPLAY** | OPEN | P2 行情顯示仍待 A2／A3／A4；旗標未在任何環境啟用；真瀏覽器提交互動 NOT VERIFIED。 |
| **NUI2-CUTOVER-RUNBOOK-R1-R4-NV** | OPEN | Cloud 部署 SHA／Main file／entrypoint NOT VERIFIED；回退 R1～R4 NOT RUN；手冊待非作者 QA，不得引用為已驗或可切換。 |
| **PR-1315-HOLDINGS-GATE** | OPEN | 正式生效仍待其 Gate；真持股讀取見 RR1206-CARD-2。 |
| **O1-1318-NB-5-CONSUMER-CHECK** | OPEN | O 未獨立查 consumer（AI2 稱現無 consumer）；UI 接線前須確認無 consumer 依賴舊區間字樣。 |
| **P3-G05-LAUNCHER-1-UNCOVERED** | OPEN | #1334 未涵蓋：僅跑 Streamlit 1.59.2、未跑 1.56 floor、未測真實 Sheet 等，須另行補驗。 |
| **NUI2-P3-FRESH-SYSINFO-P6-TAKEOVER** | OPEN | NUI2-P3-FRESH-SYSINFO-P6-TAKEOVER：DEC-132 裁示 Data Freshness／System Information 不在一般 Human UI，由 R7「資料與設定」資料健康度承接；目前 real_canonical 兩區塊仍為「尚未提供」占位，承接須另開線框；不得刪 VM／provenance。 |
| **AUD-M1** | HOLD | Mobile 可用性（低；暫不施工）：殘留缺口＝`leading_indicators` 模組載入即建 `_TWSE_S=_bps()`（main 仍在）；舊版新UI預設／URL 項已被 New UI2 取代（DEC-123）；Legacy 頁「按上方 🚀 更新」指路文字（page_today／page_market）仍在；版面類須先出線框（v3 §03-2 ①）；手機驗收併 NUI2-ACC-MOBILE。出處 Data Gap Audit 2026-10-15。 |
| **BP-DR-07** | GATE | 雙軌選股（各軌必要資料、條件、門檻）與現行「四項全過」的關係未定：研究批定義→Shadow Mode 並存比較→客戶裁示後才上線；1.0 沿用現行規則只改呈現，不得改公式（Gate G1／G5）。關聯 VN-05／VN-06。owner 客戶。出處 Blueprint §9、DEC-056。 |
| **BP-DR-08** | GATE | 七種 Action 的正式規則、狀態轉移、有效期、是否封閉清單、Action 卡免責未定：先做 Action 規格批（只寫規格不寫 code）送裁示；規格未定前不顯示七種 Action。併 CV1-FU-03／VN-09。owner 客戶。出處 DEC-054、Blueprint §16。 |
| **BP-DR-09** | GATE | Thesis（投資理由）要記哪些條件、如何判定成立／轉弱／破壞、存在哪：2.0 再開規格批，不得自行創作（DEC-056 第 7 點）。併 CV1-FU-04／AUD-L9／VN-13／VN-14。owner 客戶。 |
| **BP-DR-14** | GATE | 持股首屏四組（需要處理／注意／正常／無法判定）如何從既有訊號對映未定：用既有訊號建對映表送裁示、不新增公式；DEC-062 Q1=B 延 2.0；AUD-C10 一併處理。owner 客戶。 |
| **BP-DR-15** | GATE | 「接近機會」定義未定（repo 無正式 trigger）：2.0 與雙軌條件一起定，線框不寫具體觸發價或條件，不得自創。關聯 VN-08／BP-DR-07。owner 客戶。 |
| **BP-DR-20** | GATE | AB-2b（AI 出口）Decision Gate：AI 解釋放進哪些「為什麼」、自動或按鈕生成、能否轉述正式買賣判斷未裁；1.0 不擴大（只保留現有兩個 AI 呼叫點），先解 CV1-FU-05／06；為 Stage G 前置。owner 客戶。出處 DEC-009-AI。 |
| **BP-DR-21** | GATE | 系統風險上限的畫面名稱：1.0 沿用「系統風險上限」、一卡一數字；「風險預算」等新說法待 2.0 有現金欄後送裁示，不得讀成可買額度，上限與建議持股區間不得並列混淆。關聯 VN-12。owner 客戶。 |
| **CV1-DR-05** | GATE | handoff 分支（claude/stock-dashboard-handoff-g9dtm0）在 HANDOFF 建立後是否算已安全遷移而可刪，未裁示；BL-MIGRATE-1 完成前本批不刪、不送題；遠端分支刪除不得自主（DEC-012、PROJECT_RULES）。owner 客戶。 |
| **DATA-REUSE-GITHUB-CANONICAL-RULE** | OPEN | 資料架構原則（非工作項）：GitHub Actions 已可靠取得、驗證並落地的 canonical 資料，New UI2 優先唯讀重用，不為同一指標在 Streamlit Cloud 重複抓取；不授權新增 API／cron／adapter／接線，仍受 DG-LIC／DG-PIT／DG-COV／DG-SCOPE、I1144-WIRING-GATE 拘束；落地≠已接線不得推定。出處 DEC-183（五）C、Issue #1110。KEEP（P1 判定；#1199 c7054995042，2026-11-21）：舊 UI 資料重用 NO SAFE WIRING CANDIDATE（舊市場 PMI 方向回傳鏈無來源、取數時間或失敗分類；目前可直接施工者 0）。 |
| **DEC177-TOPFIVE-GATE-DOC-SUPERSEDE-NOTE** | OPEN | docs 同步（內部，P3）：`NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md` 寫 🗂 第一批「不新增真實來源健康度欄位、分母」，與 DEC-177／DEC-190（客戶、較新）授權固定清單＋計數不一致；以 append-only 註記同步，不改原文；位階解讀為 INFERENCE，客戶可推翻。owner 總管。NV |
| **DEC180-UI2-VERSION-STAMP-GATE** | HOLD | UI2 畫面無 commit／build／版本字串，使用者與稽核者無法分辨「舊部署」與「新部署但資料舊」；建議加「版本＋資料日」小標（RECOMMENDATION，屬 UI 版面變更）：客戶要求前不動，先出文字線框草稿再拍板。P2。出處 DEC-180；關聯 WORK-UI2-CLOUD-DELTA。 |
| **SPEC-CODE-VALUE-DRIFT-AUDIT** | OPEN | 稽核（Audit First；03 DATA_CONTRACT）：#1473 的 SPEC 已改為與程式現值一致的 5 項——KD K>80、健康分防禦 35、外資期貨 ≤−30,000、BULL_MIN_SCORE=4、TRAFFIC_GREEN #22c55e；原 SPEC 值與程式不一致，設計原意 NV。子項：(a) 廣度兩中性線並存：BREADTH_NEUTRAL_PCT=40（KPI 黃線）與 MARKET_BREADTH_NEUTRAL_PCT=50（ADL 黃線），證據 shared/macro_buckets.py、shared/signal_thresholds.py，是否刻意或收斂待客戶裁示；(b) BIAS240 原 SPEC 🔵±20，程式 source 為「系統設計」，±20 有無官方背書待查；(c) BOLL_*／FAKEOUT_*／TIME_STOP_* 無消費端，config.py 另有同值 TIME_STOP_*；(d) 前述 5 項值；(e) 等號歸屬不一（皆僅恰等於門檻時有差；B1 稽核，AI2 轉錄；P1 #1666 已寫現況）：100-100-10 之 B 項已裁＝嚴格大於 100（本人 c7588905546，DEC-250；僅 B，恰等於 100＝Fail；實作＝P1 PR 待合，SPEC §6.6／§13.2 由 P1 線更新）、其餘待裁：現金 25%（survival／derive ≥、solvency 條件 A >）、DSO 15（survival <15、solvency 條件 B ≤15）、流動比／速動比 >（常數名 MIN）；其餘等號項依本列「公式變更須客戶裁示」＝本人 Gate，未裁前行為不動。只列事實與待查，不提方案；任何門檻或公式變更須客戶裁示（PROJECT_RULES 投資公式修改 Gate）。owner：總管（稽核）／客戶（裁示）。 (f) P1 現況（P1→C1 轉錄，依 GPT c7581270667 S9 更正版）：`compute_tech_bearish` 對資料不足回 bearish=False＝與「真無轉空」同值；`tech` 恆回 dict 使 `_tech is not None` 恆成立；0 命中時舊 UI headline 顯示「🟢 訊號清淡」。GPT 判為已識別現況缺陷（真無轉空≠無可評證據、未評不標安全）；義務保留，不因舊 UI（DEC-246）停用結案。live 推播 `watchlist_triggers.scan_ticker` 預設 `min_bars=21` 於 `watchlist_triggers.py:230-236` 先 skipped（實證）；是否另有調低 min_bars 或其他 live 呼叫端待 B1 核（NV）。live／B1 實測（#1666 510b02b0 §10.3，P1／B1）：K 線 21–59 根時 MA60／MA240／週 MACD 未評，卻與「評完無空訊」同形（dims=1、score=0）；`compute_tech_bearish` 內部例外被吞，外層視為已評無觸發；`push_watchlist_signals.py:172` 從未傳 chip／news，「三維出場」實為單維；未觸發標的不揭露維度缺口；K 線缺或 <21 根 skipped 合規。改法候選（子規則可評估旗標、例外改明確缺值、訊息揭露）與改標「資料不足」屬金融行為變更／語意，本人 Gate、未裁。 (g) P1 現況：`macro_state_locker.calculate_system_state` 與 `position_throttle.compute_position_throttle`／`allocation_decision` 的 `round(score/10)*10`、`round((lo+hi)/2)` 使用 Python round（half-even）：score 為 5 的倍數時 5→0、15→20、25→20、35→40、45→40、55→60、65→60、75→80、85→80；設計意圖 NV（程式／docstring 無說明）；本人 Gate，不改行為。 (h) P1 現況：`TRADING_DAYS_PER_YEAR=252`（`signal_thresholds.py:23`）用於日報酬年化（Sharpe／TE／前緣）；台股實際年交易日約 245（NV，需 TWSE 休市日曆）；若取 245：σ_ann 縮 √(245/252)≈0.986、μ_ann 縮 245/252≈0.972；文件稱 IRR 但程式無 IRR 實作；不改，僅列影響式；本人 Gate。 |
| **SPEC-EX-SCORE-1-PROVENANCE** | OPEN | NV：main 版 SPEC §14 原句「user 2026-06-27 覆寫、明示全部抽成常數」（#1473 後 SPEC 已改為 NV 句）於 DECISIONS／#1199 查無原件，待補來歷；原文與狀態不改。owner：總管。 |
| **ARCH-F5-MARKETDATAFACADE** | OPEN | 候選（未授權；Technical Debt／Research）：舊 ARCHITECTURE 表 F-5「MarketDataFacade」建議；FACT：main 的程式、規則、BACKLOG 查無此名稱（0 命中），從未入 BACKLOG。不提方案；動工須另行授權。owner：總管。 |
| **DEC178-QB3-1124-TWII-1111** | OPEN | NV（P3）：#1124 分支 `twii_ohlcv`＝2026-11-11 與調查文件寫「缺 11-11」不一致；兩者讀取時點不同（`auto/data-*` 分支由 cron 推進），是否只是時點差異未釐清，NOT VERIFIED。未處置；不碰 #1124～#1126；待 DPE-3／DPE-6 客戶裁示後才查，裁示前不重核；需客戶或總管另行指派，非授權。證據文件 §5.3。`auto/data-macro-history` 分支仍在（客戶方案 B 保留）。owner 客戶／總管。 |
| **DEC181-LATEST-TRADING-DAY-REFRESH** | HOLD | 台股資料更新到最新有效交易日未完成：main 資料仍停 2026-11-09；#1124～#1126 於 2026-11-15 Close without merge（方案 B）；任何更新須先過 DG-LIC／DG-PIT，不得手動 dispatch／bootstrap／回補；驗證方法與現行程序見 `docs/vnext/LATEST_TRADING_DAY_REFRESH_PROCEDURE_2026-11-13.md`。關聯 DEC181-INST-1111-1112-ANOMALY。owner 客戶。 |
| **DH-LAMP-NO-ASOF** | OPEN | 16 燈中 margin（`cl_data` 裸 float、冷啟動沿用上一輪）、news_systemic（無核准新鮮度規則）、health（推導值）無可用 as_of：C1′ 日期閘（BL-L696）設計時須排除這三盞；margin 補 as_of 屬 L1 資料契約，須另案、客戶指派。出處 DEC-076①、研究發現 8。 |
| **DH-PLAN-22-DRIFT** | OPEN | 修復計畫 DATA_HEALTH_REPAIR_PLAN §2.2 與程式不符待更正：(a) BIAS240 改動面漏列 16 燈 bias_240 燈；(b)「risk_cap_gate 讀 meta」與純函式實況不符；(c) 改不計分後揭露會寫「未取得」與「有值但估算」不符；C1′／C2 設計時以刪除線更正計畫檔。NV |
| **I1140-FUTURE-ASOF-ASYM** | HOLD | 未來 `as_of`：TWII 卡片（Stale＋不顯示負天數＋「⚠ 可能已過期」）與日 K（`FUTURE_DATE` 拒用）不對稱，屬已知設計取捨（DEC-164 內部拍板 3；#1141）；客戶要求兩者一致時才處理。owner 總管。 |
| **NEWUI-STAGE-D2-BOOT-INCIDENT** | HOLD | D2（#944）合併後 Streamlit Cloud 啟動 app.py ImportError（shared.ia_nav），CI 全綠、沙箱無法重現；實機已恢復（DEC-092 Q6），根因未確認，不得寫成已證實為 stale module。守衛 tests/test_boot_import_smoke.py 保留。重開條件：Cloud 再現並取得完整 traceback。 |
| **NUI2-GUARD-STATIC-LIMITS** | OPEN | P3 已知限制：UI2 AST 守衛（G2／G2F／G9）是 defense-in-depth、非窮舉，無法擋別名再綁定、回傳物件方法鏈、動態 import、import 期 I/O、monkeypatch；主要 no-write 證明是 runtime（tests/test_ui2_real_feed.py §6）。有實際繞過案例才補 runtime 測試；全域監看改用 sys.addaudithook（併 NUI2-REALFEED-FINGERPRINT-SCOPE）。 |
| **NUI2-P3-REAL-STATES-APPTEST-ONLY** | OPEN | P3 限制：Real 固定 snapshot（unavailable／stale／missing／contract_error）僅以 AppTest 渲染層＋VM baseline 驗證；真瀏覽器只跑活 Real feed 與 FAKE，未對固定 snapshot 逐張截圖。未宣稱 Safari／真機／Cloud 已驗；需要時重跑。 |
| **NUI2-P6-WIREFRAME-CUSTOMER-DECISIONS** | GATE | 待客戶：P6 線框 H-12（TWII 來源字串原樣呈現與否，現值「本地加權指數歷史快取（來源 Yahoo）」）。H-11 與抽屜 J-6 已採 B（DEC-137）；抽屜已退役（DEC-146）。P6 線框屬四頁時代，R7 五頁資料與設定頁另出線框時重列。AI 推薦僅供參考。 |
| **NUI2-UI-CORRECTION-P7** | OPEN | P7 桌機導覽 Account Area（Logo→登入／狀態→頁面；未登入「⬜ 尚未登入」）仍未做，tests/test_ui2_contract_teeth_pending.py::test_T_new_7 為 xfail P7；是否隨 R7 五頁導覽作廢見 BL-L1585。版型須先出文字線框；真 auth 屬 NUI2-AUTH-CONTRACT-GATE，不得自行實作。 |
| **O1-1315-NB-4** | OPEN | tests/test_p3_holdings_slot_escape.py::assert_inert 以 p.text.count(payload)==1 判定，docstring 稱「逐字相等」；改為文字節點 join 後相等（nit，非阻擋）。#1315 已合併，PR 描述僅供追溯。 |
| **P1R-P4-V9-BAR-SYMBOL** | OPEN | P2 NV：Legacy 📊 市場頁 cold ⚡ bar 取卡上 note.now 句（`_market_blocks.alerts_bar_line`），不帶 ⬜，與 tile `NOT_LOADED` 不一致；僅文字一致性，不改客戶原句，內部自決；Legacy 退場（NUI2-REMOVAL-GATE）後可能不適用。出處 P4-3 Gate。 |
| **P1R-TOKENS-CONVERGE** | OPEN | P2 NV：Legacy `src/ui_v2/tokens.py` 與 blueprint 的色值／幾何差異（契約 §14.2；R15 blueprint 為準）原定 Phase 4～6 逐頁收斂（DEC-115 D1b=B）；客戶裁示色值（CTA 主色、`--sig-neutral`）不在射程。現況未重驗；R7 New UI2 另立 `src/ui2`、不用此 tokens。 |
| **P2R-STEP2-SCENARIO-GAPS** | OPEN | P2 NV：Legacy ui_v2 Phase 2 步驟 2 兩個 mutation 缺口目前無場景觸發——M34 inspect 頁 `_long`（被摘過的完整原文）、M35 hold 頁 fold-only「查看依據」fact；是『情境沒打到』非『已驗過沒事』。日後有場景或版面觸及時補場景＋mutation；非現在要做。出處 Migration Plan Phase 2。 |
| **R6-PAGENAME-INPAGE-OPEN** | OPEN | P3 FACT：`src/services/ui2/data_page.py` 內「動作權威＝💼 持股」與 `real_canonical.py` 內「持股頁與 OneBrain…」仍為舊頁名；兩句見 `ui2_p3_evidence_baseline.json`（sha 釘）、`ui2_lookup_p1_flag_off_golden.json` 與 DEC-220 核准原文；裁定 A＝不動。改字須客戶明示核准並走 DEC 四步驟，不得改 baseline／golden 掩飾。owner 客戶。 |
| **TWII-ONLY-PUBLISH-SPLIT** | GATE | 台股卡安全更新最小路徑候選（DEC-184 (五)，PROPOSED，非施工授權）：workflow 只發 twii（新 `--job`）、metadata 二選一，並同步改 `test_cron_workflows_no_direct_push.py` 集合相等斷言；不新增來源／Secret／儲存。前置＝DG-LIC 書面答案（Yahoo ^TWII 日K可否公開存放）＋客戶批准；三支 workflow 現停用（WORKFLOW-PAUSE-3-DATA）。見 DGLIC-PER-DATASET-MATRIX。 |
| **UIA-FU-2** | GATE | 資料體檢（Legacy 📖 憑什麼，`page_why.py::build_source_card`）空來源卡徽章為 #7「缺漏 · 可重跑」，內文卻寫分不出是否失敗；需新增「空且不宣稱可否重跑」徽章＝視覺規格變更，須客戶裁示（DEC-003 ① 草稿先行；BP-DR-16 已被 R7 取代）；未裁示前不改。owner：客戶。 |
| **UIM-UPDATE-BUTTON-WORDING** | OPEN | P2 NV：A 規格 E20 要更新鈕改「🚀 更新市場資料」，UI-M 未改（`shared/ia_nav.ACTION_LABELS` 仍為「🚀 更新今日戰情」）；因與 Legacy 🚦今天頁共用同一 form（`today._render_update_form`），DEC-081 Q1=C 今天頁驗收前不改。今天頁驗收後連同 ia_nav 字樣一次改（過 ia_nav／app.py boot smoke）。 |
| **UIX-MKT-BADGE-RERUN** | OPEN | P2 NV（Legacy 徽章層既有落差）：缺真實廣度時位階卡 v2 徽章為 #7「缺漏 · 可重跑」，卡上原因句卻說重抓不會改變（DEC-074）；大盤頁結論句刻意不帶「可重跑」。要修須先改 v2 契約層（`page_today.V2_STATE_VOCAB`／`v2_page.resolve_badge`），連帶影響多頁；同源 UIA-FU-2。 |
| **UIX-MKT-STATUSBAR** | OPEN | P2 NV：跨頁狀態列（交易日／總經／Sheet）Legacy 📊 大盤頁未做；原併資料中心（DH-DATA-CENTER）線框，須先出線框送客戶（DEC-003 ①）。 |
| **UIX-MKT-X1-WORDING** | OPEN | P2 NV：Legacy 大盤頁 X1「位階生效來源」人話對照 `page_market.REGIME_SOURCE_TEXT`（對應 `shared.regime_arbiter.SOURCE_*`）為實作組依 docstring 自擬，未經客戶核定字樣；請客戶看過或由客戶給字；未登錄代碼照實顯示。 |
| **VN1-C-COUNTERFACTUAL** | OPEN | Counterfactual evaluation（C，Candidate，非授權）：依 VN-29 Decision Review、PROJECT_RULES forward-test 條款；送 Decision Gate。owner：客戶。 |
| **VN1-C-DECISION-SNAPSHOT** | OPEN | Market Decision Snapshot（C，Candidate，非授權）：依 VN-27 Decision Log、BP-DR-13（上次有效快照；DEC-062 Q4）；送 Decision Gate。owner：客戶。 |
| **VN1-C-NO-ACTION** | OPEN | No-Action Zone／Action Engine UI（C，Candidate，非授權）：依 VN-09／VN-10、BP-DR-08（Action 規格批）；No-Action Zone 查無既有定義；併 Action 規格批評估。owner：客戶。 |
| **UIM-MKTGATE-DOC-DRIFT** | OPEN | UIM-MKTGATE-DOC-DRIFT（OPEN,P2）：SPEC.md §16.5『客戶2026-08-27裁示並列揭露』補DEC出處或改標；PROJECT_STATE §22.3/§23.4 不合併清單改五項；ARCHITECTURE §0.13／SPEC §16頭註過期，併文件同步批。 |
| **P1R-WF-FOLD-LABEL** | OPEN | P1R-WF-FOLD-LABEL：R7 持有頁摺疊標籤是否沿用「▸ 詳細／🔍 查看依據」或統一，NV；改字樣須客戶裁示，併 FUI-TERMINOLOGY。 |
| **NUI2-P3-CONDITIONS-TITLE-PAREN** | OPEN | P3：real_canonical conditions 標題含冗字「（收合）」；動選股條件區時連同 VM 文案、baseline／golden 一併改（--regen 流程）。 |
| **NUI2-TWII-KBAR-NIT-TWO-READS** | OPEN | P3：卡片與主圖為兩次 parquet 讀取；兩次之間若有 cron 寫入或跨午夜，會出現一次紅色「不一致」畫面（fail-closed，非造假）。 |
| **NUI2-TWII-KBAR-NIT-COPY-SEP** | OPEN | P3：錯誤句「台股日 K暫時無法讀取」缺空格，僅文案外觀；須連動 tests/test_ui2_twii_kbar.py 與 test_ui2_real_feed.py 斷言；無觸發不動工。 |
| **NUI2-MARKET-ORDER-B-NIT-STALE-DOCS** | OPEN | P3：舊順序文件（P2 線框、Wireframes §2.1／2.2、Active Contract §3.1）須加註「被 DEC-157／R7 取代」；docs-only，須先有決定，未授權不修。 |
| **I1140-MACRO-BARREL-ST** | OPEN | macro barrel eager 載入 streamlit（既有性質，FACT）；有 headless 需求時評估 lazy，無觸發不動、不列阻塞。NV owner 總管（與 I1140-C12-PATH-NOT-EXHAUSTIVE 同型條件式）。 |
| **DEC178-AGENT-LOAD-VERIFY** | OPEN | DEC178-AGENT-QA-GITHUB-TOOLS（原 DEC178-AGENT-LOAD-VERIFY 殘留）P3：stock-independent-qa 定義宣告 mcp__github__* 但實呼叫未載入；派工者須貼資料或用 gh，不得假設能自查 GitHub；是否修 frontmatter NV。 |
| **DEC178-AGENT-LOW-NOTES** | OPEN | P3：E1 PROJECT_RULES 第 34 節補「HOLD 不是處置授權」；E2 UI Agent 唯讀審查邊界加註；E3 test_agent_definitions_guard 不檢 Forbidden 內容，補須含突變測試且不放寬。有任務碰到時處理，歸檔不代表可刪。 |
| **DH-RC-CARRY-AGE** | OPEN | P2：Risk Cap 7 天沿用以快照寫入時間計、不看輸入 as-of，沿用期末實際資料年齡可 >10 天（日頻）；卡面不說「沿用 N 天前的上限」（今天頁只在 hover 列、持股頁在「▸ 詳細」顯示快照時間）；揭露（不改計算），UI 上卡須線框。落點 `macro_state_locker.py::macro_state_is_expired`／`_read_risk_cap_snapshot`；DEC-048、DEC-070；現況因 `RC-VISIBILITY` 整卡看不到，只登記。 |
| **DEC176-CI-FASTSLOW-BARE-PIP** | OPEN | P2（觀察項，無故障不動）：`pr-check.yml` 的 Fast checks／Slow tests job 仍有 bare `pip install`（`python -m pip install --upgrade pip` 後接 `pip install -r requirements.txt`）；這兩個 job 不在容器內，於預建 pip 26.3 image 上無失敗／成功樣本，是否同樣受影響 NV（多半不受影響屬 INFERENCE，未讀預建 pip 腳本）；若出現同類 exit 127 併入 `I1144-CI-ENV-MAINT` 並走獨立 PR。來源 DEC-176(b)。 |
| **DH-LAMP-RC-DIVERGENCE** | OPEN | P1：同一指標兩系統取法不同——VIX 燈用過期值判燈（10/14 的 36.0 `state=ok`）而 Risk Cap 判 stale 不計分；外資期貨燈／交通燈看末列（`_df_last`／`iloc[-1]`）而 Risk Cap 逐欄往回取，同輪可取不同列（實測燈 missing、Risk Cap 10/22 fresh）。落點 `src/compute/macro/macro_helpers.py`、`dated_inputs.py`；隨 C1′（燈號側）／C2（Risk Cap 側），與 `DH-FUT-FROZEN-MISMATCH`、`DH-LAMP-STALE` 部分重疊；DEC-076① 未裁示前不改燈號。只登記、不施工。 |
| **DH-EXPORT-FRESHNESS** | OPEN | P2：出口燈 freshness——`fetch_export_block` FRED 路徑（`XTEXVA01TWM664S`，`src/data/macro/macro_snapshot.py`）無資料月新鮮度閘，停更舊月份照判燈；隨 C1′（16 燈日期閘），與 `DH-LAMP-STALE`(a)、DEC-029、`DH-EXPORT-LABEL-READING` 相關；本輪不修。 |
| **DH-BADGE-RERUN-SEMANTICS** | OPEN | P2：缺真實廣度與冷啟動的灰卡沿用既有 #7「缺漏 · 可重跑」徽章，與卡面「更新不會改變／載入後仍未評估」語意有張力（QA-7 S-1，對 9714d0b3；讀點非窮舉）；換徽章屬視覺規格，須客戶裁示（DEC-003 ①；UIA-FU-2 只涵蓋 page_why），不得內部自決；QA-7 轉述，未重跑畫面。NV |
| **GOV-OLD-LABEL-LINKS** | 延後 | 延後（c7506186266 第 2 點：非承重；剩餘 ①②；觸發條件＝相關檔因產品需求被修改時順帶處理）。P2：舊稱謂（§-2、§-1.5.x、原 CLAUDE §x 等）改為現行節連結，只改註解字串、不動邏輯；DECISIONS 等 append-only 檔與凍結契約、客戶逐字裁示、歷史檔不改，依 `PROJECT_RULES.md` 38.7 對照表換讀（含「Active Presentation Contract §13」列）。剩餘範圍：①src／tests／shared 與根目錄 `app.py`（第 328 行「§-2 規則 6」）、`src/ui/tabs/macro/handlers.py` 第 170 行「§-1.5.4」（→ `PROJECT_RULES.md` 38.5）內舊稱謂；這些檔受 sha256 還原鏈與指紋鎖定，須連同還原組同步重產，屬 B 類守衛改動，須非作者 QA＋G1；`app.py` 由 `tests/test_batch_z60.py` 與 `tests/test_issue1208_pr2_revert_chain.py` 鎖定，`handlers.py` 由 `tests/test_dec074_revert_chain.py` 鎖定。鎖定檢查指令：`git grep -l hashlib.sha256 -- 'tests/*.py' | xargs grep -lE 'BASE_SHA|BASE_DIGEST'`（撰寫時 main d1600940 實測 41 檔，其中 `*_revert_chain` 19 檔，指令：`… | grep -c _revert_chain`）；施工時以實際 grep 為準。②疑為檔內局部節的 `§-1`（`docs/*_AUDIT.md`、`docs/ARCHIVED_FEATURES.md` 為歷史檔）須逐項人工判斷。③使用者可見字串（含 `analyze_ring1_gate.py` 字串字面值）不改。owner：總管。 |
| **GOV-IA-AMENDMENT-GATE-SOURCE** | OPEN | NV：PROJECT_RULES 的「IA／amendment Gate（未定）」於 DECISIONS 查無裁示來源（C1 P2-12）；待客戶或 GPT 確認來源，在確認前不得視為已裁示。owner：客戶。 |
| **AB0-FROM-DICT-DEFERRED** | OPEN | `decision_digest` 不提供 from_dict（DEC-093 第 6 點）：目前無反序列化消費者；日後若 Digest 需落檔／跨行程傳遞再讀回，須另案實作且同等嚴格（恰好型別、同不變量、validate 收口）。（原狀態：open 延後；無觸發不動工） |
| **CV1-RC-03** | OPEN | Research Candidate（低）：D-1～D-5（v2 五頁爭點，客戶 2026-09-23 裁示）的落地 commit 17998e9／aaa8fcf／3e91739／f6fe758 只在 v2 與 handoff 分支、不在 main；對 main 的效力未查證，查證 main 現況後再決定是否升格。（原狀態：open） |
| **DEC176-GAP-1172-INFERENCE** | OPEN | #1172 摘要「預期被分支保護擋下」應補 INFERENCE 字樣（未實測 GH006）；更正時以刪除線＋補字樣。P2。（原狀態：open） |
| **DH-FIND-UNEVAL-NOTE** | OPEN | 🎯 找標的頁位階未評估時不套空頭濾網，但畫面沒有註記告知使用者「位階未評估、濾網未套用」（QA SHOULD-3）；需新增揭露註記，可能屬新增視覺元件，動工前依草稿先行判斷是否需文字線框（DEC-003 ①）；觸發：下次動 page_find，或客戶指派新 UI 揭露批。 |
| **HOLD-PREVIEW-EMPTY-BADGE** | OPEN | 新版 💼 持股列預覽在空 Sheet 上顯示「缺漏 · 可重跑」徽章（不是已登錄的「有效的空」狀態；修前既有；PR #926 殘留）；應改用有效的空狀態。依賴：page_hold、page_today.V2_STATE_VOCAB、UIX-MKT-BADGE-RERUN（同型）。（原狀態：not started）。（2026-12-06 C1 註記：D1 單組推論為已取代／已完成，待複驗，#1199 c7453112251；本列未結案）；疑已完成，待複驗；PR #926 殘留 |
| **O1-1323-NB-4** | OPEN | `TestReaderFetchedAtFutureBoundary` docstring 稱 base 抓不到 `>=` 突變，實測 base 有 18 紅；真缺口是「晚 1 天漏放」，僅措辭不精確，待更正措辭。（原狀態：待辦 nit） |
| **R7-THEME-NIT-NAV-DOCSTRING** | OPEN | `_render_nav` docstring仍寫「狀態列不讀 ui2_account／ui2_dev／query／session」，但 toggle 的 on_change 現會寫 query；建議改為「狀態列本身不讀…；僅 toggle 回呼增刪 theme」（來源：D1 QA #1435 評論 7484204366 NIT-11）。僅 docstring；src/ui2 異動連動 DEC-137 source_hash 證據重生，隨下一個合法 src/ui2 PR 處理。（原狀態：Open nit，P1） |
| **T-new-4** | OPEN | `test_removed_human_fields_still_exist_in_evidence_projection`：同一 canonical 輸入，Human VM 移除的欄位（位階完整說明、16 燈、raw、provenance）在 Evidence／資料健康度 projection 仍存在且值相等；mutation：從 projection 刪一項→紅（Evidence projection 型別存在前，以 L0／service 輸出存在性代替）。 |
| **DEC176-GAP-1169-DATE** | OPEN | （原狀態：open，P2）#1169 決策單部分數字未標量測日（會漂移的量測值須標日期）；有任務碰到該文件時以刪除線＋註明補量測日；不主動動（§-1）。（依 PROJECT_RULES 第 41 節 §8.2.A.0 規則 4：會漂移的量測值須標日期） |
| **DEC176-GAP-1173-REF** | OPEN | （原狀態：open，P2）#1173 §0 「見 §5.2-8」應為 §5.2-9；有任務碰到該文件時補（不主動動，§-1）。 |
| **DEC178-QB1-FOLLOWUP-NOTES** | OPEN | （原狀態：open，P3，不阻塞）Quality Batch 1 稽核文件備忘：F1 ⑤ 列「與 ② 合併規劃」備註已過時；F2「Producer 0 命中」為 ② 落地前基準；F3 §0.3 規則 7 未複述第 4 節可自行處理層級。碰到時順手評估；DEC-235 去重評估歸檔（不代表可刪）。。來源：Delta QA 可選小建議，轉述自總管、未再推 commit、本組未重讀 QA 原文；證據文件 docs/vnext/QUALITY_BATCH1_COVERAGE_GAP_AUDIT_2026-11-13.md |
| **DEC174-CAPMAP-DRIFT** | OPEN | P2 OPEN：CAPMAP_3COL 將 MK-02（市場位階）、TG-30（位階 context 一行）的「真資料」欄標「是」，實況為已接線但 UI2 獨立 session 恆未載入，易被讀成有值；是否更正由總管決定，更正以刪除線＋註明，不改原字。出處 DEC-174。 |
| **DEC176-GAP-1169-TOKEN78** | OPEN | P2 OPEN：#1169 決策單附錄 C.1「78 個 token」未寫排除規則；全部不重複為 85，扣 5 個佔位字與 2 個 git ref 才是 78；補寫排除規則。 |
| **DEC176-GAP-1173-S4** | OPEN | P2 OPEN：#1173 §4 設計意圖語病：「最貼近 Active Contract §5.1…」主詞應為 B 案；更正時保留原文。 |
| **DH-C2A2-BASEEXC** | OPEN | 已知限制（只登記、不修）：L2 若拋非 Exception 的 BaseException（自訂子類、GeneratorExit 等），shadow 的 except Exception 攔不到，整輪失敗；理論上純 Python L2 不可達；L2 日後引入 I/O 或產生器再評估。 |
| **DH-NOWR-COPY-RESIDUAL** | OPEN | Low：冷啟動＋代理廣度不計分時，AllocationDecision.headline() 非 breadth 未評估句仍暗示按「一鍵更新全部數據」後就有結論（舊 UI 讀者）；持股頁卡⑤灰態出口、凍結 tab_macro_v2 同類。觸發：下次動 allocation 未評估文案或持股頁⑤。（原狀態：只登記）。2026-10-23 登記；實作組自述、待 QA 複驗；舊 UI 凍結（DEC-019），只登記不改；另有凍結 tab_macro_v2 冷啟動「位階尚未評估」句同類 |
| **HOLD-MISMATCH-WHY-REPR** | OPEN | not started：表頭不符時的持股預覽卡，「為什麼」欄顯示例外的 repr（PR #926 殘留）；改為白話說明，例外細節只進 log。出處 page_hold；portfolio_binding_service.sheet_read_issue。。（2026-12-06 C1 註記：D1 單組推論為已取代／已完成，待複驗，#1199 c7453112251；本列未結案）；疑已完成，待複驗；PR #926 殘留 |
| **P2R-P3-SHELL-GUARD-VISIBILITY** | OPEN | P2 OPEN：test_nav1_shell_nav4.py::TestCss 只禁無 media 的 display:none；新增無 media 的 .st-key-nav4_bottom{visibility:hidden}／opacity:0／height:0 守衛仍綠（mutation 證實，缺口早於 D7=B）；建議對導覽選擇器無 media 規則加禁用屬性檢查。只登記、不修。 |
| **R7-THEME-NIT-CSS-COMMENT** | OPEN | Open（候選）：css.py 舊註解「重新整理後回明亮預設」已不精確；位於受保護 golden 內，#1435 刻意未改；動 css.py 牽動 golden 與 DEC-137 證據，須原 amendment、不夾帶。來源 D1 QA #1435 NIT-12。 |
| **T8** | OPEN | 測試改動：test_ui2_batch3.py 查一檔 cold 無「研究解釋」expander 之斷言，應改為「cold 不畫研究區（不論形態）」。（原狀態：P3／P1 時處理） |
| **DH-NONE-TO-ZERO-RENDER** | OPEN | `macro_ui_components`（`bar_chart_institutional`）把 None 畫成 0（違 Missing ≠ 0，DEC-026）；不在 Data Health 批 A＋1' 範圍，屬 L4 render，讀者是否在舊 UI 須依 DEC-019 判；main 仍有此行為（O1 實查）。觸發：客戶指派，或下一次動到該 render 元件。Medium。 |
| **LEGACY-UI-FROZEN-RESIDUALS** | OPEN | 凍結 Legacy New UI（DEC-123 停止持續 patch 該路線；DEC-175 預設 UI 不切換、Legacy 畫面仍在線上）之殘缺登記，不主動動工（§-1）；以下每項為原列義務要點，原 ID 具名：`FUI-STAGE-C`：🎯 標的頁 Final UI（契約 §2.2、§3、§10、§16.2）：雙模式、名稱搜尋、6 維 Snapshot、Primary Price Chart、Valuation Contract、Industry／Risk 區、加入觀察 CTA disabled、Session 隔離守衛；承接 P1R-PHASE5-TARGET 未結項，含 Phase 5 自評 Gate 🟡3（A5 桌機、A4、A10），總管內部處理不送題；P1，未開始（Stage B 之後）。；`FUI-STAGE-D`：💼 持股頁 Final UI（契約 §2.3、§6、§8、§16.3）：首屏 Risk Cap／目前曝險／System Action／今日需處理；Holdings Table 八欄；Overview charts；兩套刻度（P1R-P6-WF-TWO-SCALES）；承接 P1R-PHASE6-HOLD；P1，未開始（Stage C；Q1／Q2 裁示結果）。（2026-12-06 C1 註記：D1 單組推論為已取代／已完成，待複驗，#1199 c7453112251；本列未結案）；`P1R-PHASE6-HOLD`：💼 持股（契約 §12.3；骨架 AI → ⚡ → 🌱／📈／⬜＝UI-H 本體；可拆 2 PR）＋Gate；UI-ME 視覺併入後續；寫 UI code 前先出文字線框，線框須列待拍板點 W3、W7（P1R-P6-WF-TWO-SCALES）；開工重判 Model×Effort；P1 open。（2026-12-06 C1 註記：D1 單組推論為已取代／已完成，待複驗，#1199 c7453112251；本列未結案）；`NEWUI-STAGE-D2-RESIDUALS`：D2 殼殘餘登記（單組撰寫，未獨立驗）：(1) 約 20 處 page_hold／page_why／page_market／page_me 內手抄頁名未經 where_to_find、不帶方向（可併 NEWUI-STAGE-D10-SHARED-COMPONENTS）；(2) 第一層導覽為直排 radio（線框為橫排），需客戶實機確認，改橫排屬版面異動須先出草稿；(3) Streamlit 1.56 floor 未實跑（沙箱 1.59.2）；(4) reconcile_nav import 時 RuntimeError 的爆炸範圍為整個 app（刻意 Fail Loud）。登記不構成動工授權。；`P1R-P3-D6-LOAD-SHIFT`：D6=B 的已接受代價：冷啟動 Secondary 縮一行、載入後撐開使下方內容下移一次；位移量與對 Gate A5／A11 的影響未量測，須於 Migration Plan §16 步驟 5 離線預覽或 Phase 4 掛頁時量測；Primary 維持同高、縮一行不得隱藏 Missing／unavailable。出處 DEC-115；P2 只登記。；`P2R-P3-GUARD-VS-INFO-CHIP-DISTINGUISH`：護欄 chip（實線粗框）與資訊 chip（細外框）並排時主要靠邊框粗細區分，為 D3=A 的設計代價；⬜ 同時用於狀態 idle 與護欄「尚未定義」；placeholder 100px 寬折兩行亦待決。Phase 4 線框須請客戶確認是否接受或另提區分手段。P2。；`P2R-P3-STEP2-UIKIT-WRAP-NOT-DONE`：Phase 3 步驟 2（_ui_kit 薄封裝：status_chip、render_fold、Basis 超集合併 H31）判定不需要、未做（compact.py 純字串已足、0 production caller，先造抽象為 §8.1 step 6 反例）；掛頁時由 Phase 4 以最小薄封裝處理，_ui_kit.py 是否受還原鏈／z60 須以當時 main 重測。P2。；`CV1-RC-04`：Research Candidate（低）：「路線 A：UI 全新重寫（資料層與計算層唯讀呼叫）」只見 AI 撰寫的 commit（#663、#665）與 CLAUDE.md 轉述，無客戶原文；找到客戶原文前不升格；DEC-017／DEC-019 已涵蓋現行邊界。；`ME-LAST-READ-TIME`：核准線框（草稿 §2 F2、§3.1、§3.5）的「最後讀取時間」未實作（grep 於 src／shared／app.py 0 命中）；補上時顯示本人快取寫入時間，⛔ 不寫成資料日。PR #927 殘留。；`P1R-P5-CHART-HEIGHT`：既有圖高（scope 外）：🎯 熱力圖 height=560、泡泡圖 height=520，均大於契約 Q3 Primary 上限（桌機 220／手機 140）；僅 Phase 5 Q1=C 才被提為 Primary 時需處理，其餘方案維持 L2 expander 原樣。P3。；`P2R-P3-HOST-GRID-STRETCH`：圖槽／tile 等高只在宿主格網 align-items:stretch 時成立；不 stretch 時同列 tile 自然高度差約 58px（Gate A5 ≤16px 會 ❌）。Phase 4 各頁線框須寫明宿主格網 stretch 並在真實 Streamlit 重量。P2。；`UIA-P1P2`：新 UI 實機 Audit 其餘項（P1 10／P2 13／P3 1，量測日 2026-10-17；含入口藏在收合側欄、工程術語外露、卡片過高、出口指向新 UI 模式下不顯示的舊分頁、手機表格截斷、Streamlit 頂列約佔 120px）＋工程術語 P0／P1／Dev 分級；版面類須先出線框（DEC-003 ①），純文案修正屬內部自決。；`ME-SOURCE-NOTE-MERGE`：page_me.SHEET_SOURCE_NOTE 把四種綁定來源併成一句「這本是你明確選定的…」，沒有說是哪一種；評估是否記錄並顯示實際來源。PR #927 殘留。；`OLD-UI-ERR-CLASSNAME`：舊 UI 的讀取錯誤訊息前面帶例外類別名（PR #926 殘留）；評估是否值得動舊 UI（DEC-019 凍結），⛔ 不刪舊 UI。；`P1R-P4-CHART-B-QA-NOTES`：P4-2 QA NOTE 三點：圖 B 摺疊「限制」段重複 CHART_B_NOTE；六欄內 cl_data['intl'] 工程字樣為既有；各系列窗口不齊時組級窗口 chip 不顯示。維持現況，P4-3 一併處理用語／去重（內部自決）。P2。；`P1R-P5-FIXTURE-TOPN`：量測夾具限制（scope 外）：tools/visual_fidelity/harness_app.py／tests/uit_fakes.py 的 🎯 夾具只有 3 個產業、3 檔候選；Phase 5 Gate 需 ≥10 列候選才能量 Top-N 效果；Gate 前於工具目錄內補夾具參數（不改產品 code）。P3。；`P2R-P3-COMPACT-CONTRAST-UNVERIFIED`：compact 元件的色彩對比（chip 淡底＋字色、--sig-grey 在 Missing 文字、護欄 2px 框）未驗 WCAG 對比，也未驗 dark／light 兩模式觀感；顏色全引用 page_css() 既有 token。只登記，P2。；`P2R-P3-SHELL-FLOOR-156-158`：站殼間距兩條 CSS 規則（依賴 stMainBlockContainer／stVerticalBlock／stElementContainer／stMarkdownContainer 與 :has()）僅在 Streamlit 1.59.2 實測；floor 1.56～1.58 未驗；Safari<15.4／Firefox<121 未驗（失效時回到現況）。有 bug 才動（§-1）。P2。；`P2R-P3-TOPN-ENTRY-LOOK`：Top-N「另 K 筆」chip 與「查看全部（N 筆）」目前只是文字／資訊 chip，視覺上不像可點入口；入口外觀（連結／按鈕／展開）待 Phase 4 線框（契約 §10-4）由客戶拍板。P2。；`UIM-HERO-MAX-ITEMS-SSOT`：_market_blocks.HERO_RISK_MAX_ITEMS（hero「今日主要風險」最多 3 項，A §4.1.1 規格數字）定義在 L5 檔內，宜移 L0，但無合適「UI 顯示上限」SSOT 檔、為一個常數新開 L0 屬過度設計，故不動；下次有第二個 UI 顯示上限常數時一併開 L0 檔。P2。；`UIM-REDESIGN`：重新設計放置位置與顯示方式：⛔ 不照搬舊版複雜 UI；採 progressive disclosure 三層；顏色不得是唯一資訊載體；缺資料 ≠ 0／中性／正常（DEC-026、DEC-074）；每頁出文字線框＋總管推薦送客戶，拍板後才寫 UI code（DEC-076）。狀態：open；UI 變動 blocked-on-customer（線框）；關聯 UIM-MAPPING、DEC-003 ①。；`UIX-MKT-TWO-LIGHTS`：今天頁並列說明「下面兩顆燈不是同一個量，也刻意不合成第三顆」沒有帶到大盤頁（市場位階卡與指標危險度卡分在兩排網格）；客戶驗收時確認要不要帶，加說明屬畫面元件增減，依 DEC-003 ① 先出線框（DEC-081 並列不調和）。；`UIM-LAYOUT-DEVIATIONS`：📊 市場頁（UI-M）與核准線框 market.html 的實作層版面差異（PR 描述逐項揭露，不改設計方向）：Hero 用 st.columns(4)；圖 D「查看全部指標 ›」改為文字指路；AI 投資總結卡與資料 N/M chip 以一行 ⬜ 佔位字取代（AB-5/6 與資料健康 L3 彙總另批）；圖 A／B 已移除 checkbox gate（圖 A 冷啟動不讀、不畫、灰字）；更新模式 radio＋按鈕放進 Hero 第 4 張「更新」卡；AI 總結佔位與資料狀態 chip 合併為 Hero 下方一行灰字。(g)(h) 客戶曾裁示維持現狀（DEC-105 1A／3A）：今日結論句在 Hero 與 ⚡ 之間；指標危險度的指路依 DEC-128 S24：原指向「指標明細（16 項）」expander（DEC-105 3A）已取代，現行改指向 📊 內簡短 evidence 或 👤 資料健康度（DEC-128 標為 PROVISIONAL，非定案）。P2。；`XV-ASOF-FOLD-GAPS`：線框 §5「查看依據」價格兩格只放在既有摺疊區（🔬 P1 健康度卡、🔬 葉2 批次卡、💼 ① 該做什麼卡）；🔬 葉2 下鑽段、🔬 P2 估值卡、💼 ⑤ 停利卡無既有依據摺疊區故未加；依線框不新增區塊，若要補須先出線框送客戶（DEC-003 ①）。P2，登記不構成動工授權。 |

## 已完成事項驗收索引（只留索引；過程在 Git 與 `docs/DECISIONS.md`）

| 事項 | 索引（PR／DEC） |
|---|---|
| PR #910 | PR #910（Data Health 批 A＋批 1'＋冷啟動修正）已合併（merge 066f461e，QA-7 判可合併，head 9714d0b3 CI Fast＋Slow 綠）。 |
| Data Health 批 A／批 1' | Data Health 批 A／批 1' 隨 PR #910 合併（066f461e）結案，main CI run 39995254045 success。 |
| DR-2026-10-15-1 | 客戶裁示：第一個 correctness Batch 先做 AUD-C3 推播行動一致性（只重用 suggest_action、不新增公式），已落盤為 DEC-045（docs/DECISIONS.md）。 |
| DR-2026-10-15-2 | 客戶裁示：不接受 N/8 門檻，AUD-C6／C7 先做 semantics audit，Required Core 缺失才無法判定，已落盤為 DEC-046（docs/DECISIONS.md）。 |
| DR-2026-10-15-3 | 客戶裁示：AUD-C4 季財報累計值先拆單季再算趨勢，多語意時再停下送裁示，已落盤為 DEC-047（docs/DECISIONS.md）。 |
| DR-2026-10-15-4 | 客戶裁示：formal Backlog 與 HANDOFF 分離，未完成事項放 BACKLOG，已落盤為 DEC-011（docs/DECISIONS.md）。 |
| DR-2026-10-16-1 | 客戶裁示（Q1）：Required Core＝VIX／PMI 當期／PMI 前月／外資期貨＋MA5，Core 缺則無法判定（實作 #860），已落盤為 DEC-048（docs/DECISIONS.md）。 |
| DR-2026-10-16-2 | 客戶裁示（Q2）：M1B−M2 自 System Risk Cap 正式計分停用（實作 #860 ef7cf41c），已落盤為 DEC-049（docs/DECISIONS.md）。 |
| DR-2026-10-16-3 | 客戶裁示（Q3）：revenue_yoy 改單季對去年同季單季（實作 #859，凍結 picks 不改寫），已落盤為 DEC-050（docs/DECISIONS.md）。 |
| DR-2026-10-16-4 | 客戶裁示：Risk Cap 卡面直接揭露 Optional 資料完整性、不寫「上限可能偏寬」（實作 #862），已落盤為 DEC-051（docs/DECISIONS.md）。 |
| DR-2026-10-16-5 | 客戶裁示：新 UI 改用獨立 Risk Cap 狀態檔、舊 UI 原檔不改（實作 #862 fa26914b），已落盤為 DEC-052（docs/DECISIONS.md）。 |
| DR-2026-10-16-6 | 客戶裁示（CV1-DR-01）：解除「全站不得給直接買賣建議」之全面禁止，改允許有證據的方向性 Action，已落盤為 DEC-054（docs/DECISIONS.md）。 |
| DR-2026-10-16-7 | 客戶裁示（CV1-FU-01）：S1-6 合規指南與 AI_QA_DISCLOSURE 對齊 DEC-054（實作 PR #866），已落盤為 DEC-055（docs/DECISIONS.md）。 |
| DR-2026-10-17-1 | 客戶裁示：新 UI 長期方向為「投資決策 OS／Investment Inbox」（僅方向，非實作授權），已落盤為 DEC-056（docs/DECISIONS.md）。 |
| DR-2026-10-17-2 | 客戶裁示：指派建立 vNext Product Blueprint（VN-00），只設計不施工，已落盤為 DEC-057（docs/DECISIONS.md）。 |
| DR-2026-10-17-3 | 客戶裁示：授權 BP-ERR-01 第 4 輪最小必要文件修正（已結案 PR #869），已落盤為 DEC-058（docs/DECISIONS.md）。 |
| DR-2026-10-17-4 | 客戶裁示：永久治理 Minimum Sufficient Effort、Effort 雙向主動提醒、靜默自主巡航，已落盤為 DEC-059（docs/DECISIONS.md）。 |
| DR-2026-10-17-5 | 客戶裁示（CV1-DR-10）：完整證據留 PR、一般完成回報 ≤5 行、需裁示時只留裁示所需資訊，已落盤為 DEC-060（docs/DECISIONS.md）。 |
| DR-2026-10-18-1 | 客戶裁示：每個完整階段邊界強制內部 Effort Check（含 High→Medium／Low 主動降級提醒），已落盤為 DEC-061（docs/DECISIONS.md）。 |
| DR-2026-10-18-3 | 客戶裁示：VN1-Q1～Q5 = B／B／A／A／A，vNext 1.0 分安全小批次執行，已落盤為 DEC-062（docs/DECISIONS.md）。 |
| DR-2026-10-19-1 | 客戶裁示：1.0-B2 第 3 輪小修授權（Sheet 只信任 session 設定值，不得再進第四輪），已落盤為 DEC-062 附註（docs/DECISIONS.md）。 |
| DR-2026-10-19-2 | 客戶裁示：VN1-STORE 保存位置採系統專用 Google Sheet，只核准方向與最小 PoC（PoC 已合併 #882），已落盤為 DEC-063／DEC-064（docs/DECISIONS.md）。 |
| DR-2026-10-20-1 | 客戶裁示：VN1-STORE 權限測試一次性例外 secret，P1／P2／R1～R5 全 PASS 且已清理，已落盤為 DEC-065（docs/DECISIONS.md）。 |
| DR-2026-10-20-2 | 客戶裁示：VN1-STORE Production Wiring 批（寫入仍 OFF），已由 PR #890 合併，已落盤為 DEC-064（docs/DECISIONS.md）。 |
| DR-2026-10-20-3 | 客戶裁示：VN1-STORE Production Gate（一次性旗標、先 dry-run、Environment＋WIF 先行），已落盤為 DEC-066（docs/DECISIONS.md）。 |
| DR-2026-10-22-1 | 客戶裁示：GitHub 為跨 AI 長期專案記憶 SSOT，五檔分工與 Context Loss Check，已落盤為 DEC-068（docs/DECISIONS.md）。 |
| DR-2026-10-22-2 | 客戶裁示：客戶回報一律使用繁體中文，已落盤為 DEC-069（docs/DECISIONS.md）。 |
| DR-2026-10-22-3 | 客戶裁示：Risk Cap 每日代表時點採盤後版；Yahoo 缺 ^TWII 必要 K 棒 Fail-Stop，已落盤為 DEC-070（docs/DECISIONS.md）。 |
| DR-2026-10-22-4 | 客戶裁示：新 UI 視覺方向維持、主頁以大盤／市場趨勢為核心、導航後續改名，已落盤為 DEC-071（docs/DECISIONS.md）。 |
| DR-2026-10-23-1 | 客戶裁示：產品方向「底層能力完整、前台流程極簡」，主流程暫定大盤／標的／行動／持股，已落盤為 DEC-072（docs/DECISIONS.md）。 |
| DR-2026-10-23-2 | 客戶裁示：模型／Effort 不得固定（Gate 見 PROJECT_RULES 第 18 節）；代理廣度不得計分（Breadth Gate B），已落盤為 DEC-073／DEC-074（docs/DECISIONS.md）。 |
| DR-2026-10-23-3 | 客戶裁示：D-1 位階一併顯示未評估，指派 Data Health 批 A 與批 1'（已由 #910 合併），已落盤為 DEC-075（docs/DECISIONS.md）。 |
| DR-2026-10-23-4 | 客戶裁示：Freeze 指示——五個 SSOT 落盤、Freeze 期間禁止新 Batch 與不可逆清理，已落盤為 DEC-076（docs/DECISIONS.md）。 |
| DR-2026-10-24-1 | 客戶裁示：Data Health 批 2 採方案 C 拆批，C1 指派（已由 #913 合併），已落盤為 DEC-077（docs/DECISIONS.md）。 |
| DR-2026-10-24-2 | 客戶裁示：資料身分／計分契約採方案 2，BIAS240 估算與 PCR 法人估算不計分，C2 拆 C2a／C2b，已落盤為 DEC-080（docs/DECISIONS.md）。 |
| DR-2026-10-25-1 | 客戶裁示：📊 大盤頁接替今天頁大盤功能、舊今天頁驗收前不得刪，並要求互動控制完整性，已落盤為 DEC-081（docs/DECISIONS.md）。 |
| DR-2026-11-02-1 | 客戶裁示：先做 docs-only Final UI Contract Freeze，不開始 Stage A，已落盤為 DEC-122（docs/DECISIONS.md）。 |
| DR-2026-11-02-2 | 客戶裁示：Freeze Q1～Q3 皆選 A，Final UI Contract Freeze 正式完成，已落盤為 DEC-117／DEC-120／DEC-122（docs/DECISIONS.md）。 |
| DR-2026-11-02-3 | 客戶裁示：停止原 Stage A 路線，改走 New UI2 Greenfield Presentation Layer，已落盤為 DEC-123（docs/DECISIONS.md）。 |
| DR-2026-11-02-4 | 客戶裁示：New UI2 Architecture Gate Q1～Q4 核准，#996 可合併，已落盤為 DEC-123（docs/DECISIONS.md）。 |
| PQ-C4-1 | revenue_yoy 定義已裁示為單季對單季（DEC-050），實作於 PR #859。 |
| PQ-C6-1 | 是否設 Required Core 已裁示：設，成員 VIX／PMI 當期／PMI 前月／外資期貨＋MA5（DEC-048，PR #860）。 |
| PQ-C6-2 | Core 缺失處置已裁示：無法判定，可沿用 7 天內快照，不得放寬風控（DEC-048，PR #860）。 |
| PQ-C7-1 | M1B−M2 腿已裁示於 Risk Cap 計分停用（DEC-049），PR #860 實作。 |
| PQ-C6-3 | Risk Cap 卡面揭露未評估 Optional 項已裁示（DEC-051），PR #862 fa26914b 實作。 |
| VN1-Q1～Q5-GATE總表 | VN1 五題總表已全數裁示（DEC-062，2026-10-18）；Q4 保存方式另走 VN1-STORE（DEC-063）。 |
| C2-GATE-三項裁示總表 | PROXY-SEMANTICS 方案 2、C2 拆 C2a／C2b、CV1-DR-11 已由 DEC-080 裁示（2026-10-24），C1 已併 #913。 |
| FUI-Q1-RISKCAP-GATE | Risk Cap 曝險分母閘門客戶裁示 A：Freeze 只定規則形狀，目前曝險不可得則顯示無法判定，數值啟用另開 Gate（DEC-122）。 |
| FUI-Q2-ACTION-VOCAB | 持股動作詞彙客戶裁示 A：沿用既有分支原名，無動作顯示「今日無需調整」，減碼 1/2／全出不產生（DEC-122）。 |
| FUI-Q3-MARKET-MOBILE | 市場頁手機第一屏客戶裁示 A：「是否行動」進第一屏並正式取代 DEC-117 Q1／DEC-118 手機排法（DEC-122）。 |
| NUI2-G1-PREVIEW | New UI2 預覽方式客戶裁示 A：獨立入口 app_ui2.py＋獨立 Streamlit Cloud Preview，正式站不動（DEC-123 Q1）。 |
| NUI2-G2-CUTOVER | New UI2 正式切換客戶裁示 A：四頁逐頁預覽驗收後一次切預設、Old UI 留 ?legacy=1、回滾一行（DEC-123 Q4）。 |
| NUI2-G3-SYSTEM-ACTION-SUMMARY | System Action Aggregator 客戶裁示 A′（屬新 runtime，只凍結 interface，實作另經 Gate）（DEC-123 Q2）。 |
| NUI2-WIREFRAME-APPROVAL | New UI2 四頁線框（W-4、W-5、W-9、W-10、W-11）客戶核准（DEC-123 Q3）。 |
| NUI2-G4-MERGE-996 | 客戶裁示 PR #996 可合併（DEC-123）；#996 已合併。 |
| CV1-DR-01 | 合規母法與 Action Layer 衝突已裁示結案（DEC-054），治理 PR #865 f91dfb56 已合併。 |
| CV1-DR-04 | PROCESS.md 與登記本讀序已調和（PR #1338，現行 PROJECT_RULES 第 36 節）；merge 後同步義務依第 10 節。 |
| CV1-DR-10 | 回報格式張力已裁示結案（DEC-060），隨 #870 7b803b4f 合併，CLAUDE.md／PROCESS.md／PROJECT_RULES 已同步。 |
| CV1-DR-11 | 代理值計分規則衝突已由 DEC-080 裁示結案（資料身分採方案 2）。 |
| CV1-DR-12 | 固定 3 欄網格衝突已裁示（DEC-117 Q1=B）：市場頁桌機 3 核心 tile、手機 2＋1。 |
| CV1-FU-01 | S1-6 合規指南與 AI_QA_DISCLOSURE 已對齊 DEC-054（DEC-055），PR #866 2647a0fd 已合併。 |
| SEC-1 | 持股／觀察清單讀取快取改依使用者分離，PR #870（7b803b4f）已合併，main CI 綠。 |
| SEC-2 | Google 登入 OAuth state 防偽造已修，PR #877（a9ba83c1）已合併，依 DEC-062 Q2=B。 |
| SEC-3 | 匿名訪客不得經 Service Account 讀私人 Sheet，PR #877 已合併，依 DEC-062 Q3=A。 |
| UIA-01 | 今天頁部分指標有值時不再顯示全綠，PR #872（c41ee3fb）已合併。 |
| UIA-02 | 憑什麼頁資料源回 0 列不再顯示運作中，PR #872 已合併；未處理部分另列 UIA-FU-2／3。 |
| UIA-07 | 今天頁更新失敗不再顯示為尚未載入，PR #872 已合併。 |
| BP-ERR-01 | Blueprint §8.9 分母與 §29.3 自查句已修，PR #869（15bc173e）已合併，依 DEC-058。 |
| BP-DR-04 | 保持登入裁示 Q2=B（DEC-062）；實作與驗證依 VN1-Q2／B2-FU-1。 |
| BP-DR-06 | 匿名不經 Service Account 讀私人 Sheet 已裁示 Q3=A（DEC-062），SEC-3 已實作（PR #877）。 |
| BP-DR-13 | 「和上次比」裁示 Q4=A（DEC-062）；保存方式依 DEC-063 與 VN1-STORE。 |
| BP-DR-17 | 新舊 UI 兩入口、不設 production 預設裁示 Q1=B（DEC-062），切換依 DEC-123 Q4。 |
| BP-DR-18 | SEC-2 防偽造採伺服器端短期儲存，附帶同意已裁示（DEC-062 Q2），實作 PR #877。 |
| BP-DR-19 | 部分資料時燈色與「資料正常」定義已裁示 Q5=A（DEC-062），代理值不計分、正常綁 Required Core。 |
| VN1-Q1 | 1.0 送審範圍已裁示 B：先核准 1.0 重點線框，持股四組分組延後（DEC-062）。 |
| VN1-Q2 | 保持登入已裁示 B（DEC-062）；SEC-2 與 1.0-B2 程式已合併（PR #877／#879）。 |
| VN1-Q3 | 匿名不得讀持股已裁示 A（DEC-062），SEC-3 已實作（PR #877）。 |
| VN1-Q4 | 「和上次比」裁示 A，過渡採 B；保存方式另走 DEC-063／VN1-STORE，repo 追蹤檔未核准（DEC-062）。 |
| VN1-Q5 | 資料不齊顯示規則已裁示 A：代理值不計分、停用明示、無來源不得宣稱通過（DEC-062）。 |
| VN1-PG-ENV | 客戶已建立 GitHub Environment production-risk-cap（2026-10-21，DEC-066 C Step 1，設定與規格 8.11 一致）。 |
| VN1-PG-WIRE | production_write job 已掛 environment: production-risk-cap 並同步守衛測試（PR #894，DEC-066 C Step 2）。 |
| VN1-PG-WIF | WIF 條件已加 environment／event_name，反向驗證 run 39589906182 預期失敗 PASS（2026-10-21，DEC-066 C Step 3）。 |
| VN1-PG-L-TWII-DROPNA-LOG | ^TWII dropna 丟筆數 log 已補，隨 DH-C1-NA-DROP-LOG 由 PR #913（37cf87e6）合併。 |
| DH-EXPORT-LABEL | 出口燈名改「台灣出口金額 YoY（海關）」、教學來源鏈更正，PR #910／DEC-075 已合併。 |
| DH-BREADTH-COPY-NOPROXY | 新 UI 廣度未評估文案依代理值是否被擋下二選一，PR #910 已合併（QA-4 S-1）。 |
| DH-FT-SCHEMA-ASOF | 前進式驗證 per-leg as_of 以純新增四欄落地，schema 維持 3（PR #913，DEC-077 C1）。 |
| DH-C1-NA-DROP-LOG | 缺值清理（dropna）筆數記錄已完成，PR #913（merge 37cf87e6）合併，DEC-077 C1。 |
| DH-C1-PCR-SRC | PCR 每日來源類型標記已完成（只記錄不改計分），PR #913／DEC-077 C1。 |
| DH-C1-FWD-LEG-ASOF | 前進式驗證帳本 per-leg as_of 欄已新增，既有語意不變，PR #913／DEC-077 C1。 |
| C2a | C2a 資料身分×新鮮度契約層與 Risk Cap 觀測欄已完成（PR #918 契約層、PR #920 接線），零投資輸出變更，DEC-080。 |
| PROXY-SEMANTICS | BIAS240、PCR、台灣 PMI 資料契約採方案 2（provenance 與 freshness 分開），DEC-080；計分面併 C2b。 |
| 研究發現5-schema預告註解 | schema version 預告註解衝突已處理（預告註解加刪除線），隨 PR #913（37cf87e6）合併。 |
| UIX-ME-SHEET-SSOT | 👤 我的 P1 完成單一 Sheet 綁定流程（綁定、Drive 清單、切換、重新讀取），PR #927／DEC-083。 |
| UIX-HOLD-DEADEND | 持股頁缺 Sheet 時指路改為「👤 我的」，dead-end 大部分消除，PR #927／DEC-083。 |
| DEC092-STRATEGY-CLASS-CONTRACT | 策略分類唯讀契約（portfolio_id＋symbol→存股／資本利得／未分類）已完成，PR #955／DEC-092 Q1、DEC-096。 |
| DEC092-DECISION-DIGEST-CONTRACT | AB-0 Decision Digest 純 L0 契約與測試已完成，PR #949／DEC-093。 |
| AB1-RULE-ID-ALLOWLIST | rule_id 權威允許名單、Q4 優先序與 text 逐字比對已入 main，隨 AB-1 PR #951／DEC-093。 |
| AB-PORTFOLIO-ID-SEQUENCING | portfolio_id 來源已定（pfv1-＋sha256 前 20 hex）並合併，PR #955／DEC-096。 |
| AB1-BUILDER | AB-1 Digest Builder 已完成，PR #951（main 6a4c0628）合併，DEC-094；production 在 AB-4r 接線前不可達。 |
| AB2A-GROUNDING-VALIDATOR | AB-2a Grounding／Validator（G1～G6）與四態降級已完成，PR #953（main 5c9b2750）／DEC-095，無 production caller。 |
| NAV1-DEC097-REQS | NAV-1 手機底部四按鈕與舊 UI 預設隱藏已合併，PR #957（main 5ff860b3）／DEC-097、DEC-099。 |
| BUG-SHEET-PUBLINK | Sheet 發布連結與字面值 e 一律拒絕，新增 shared/sheet_id.py 單一 parser，PR #926。 |
| BUG-SHEET-READWRITE | 讀取路徑不再建分頁／寫表頭，forward_test_picks 讀取零寫入，PR #926／DEC-083。 |
| UIX-ME-DEADENDS | 新版模式 dead-end D1、D7、D8、D12 已關，D2～D6 改指路句，PR #927／DEC-083。 |
| SHEET-SAFETY-B4-SINGLE-WRITER | Sheet 綁定收斂為單一寫入契約（apply／clear／restore_from_query），登出清綁定，PR #926／DEC-083 B4。 |
| SHEET-SAFETY-B5-CACHE | 重新讀取只失效本人×active Sheet（read_gen 世代鍵、不呼叫 .clear()），PR #926／#927／DEC-083 B5。 |
| ME-P1 | 👤 我的 P1（page_me、me_account_service、共用登出）已完成，PR #927（squash ab705fbf）／DEC-083。 |
| CROSS-VIEW-DATA-CONSISTENCY-AUDIT | Cross-View 稽核完成（報告 NEWUI_D25_XVIEW_AUDIT），安全小修已合併 PR #959，DEC-100；後續見 XV-*。 |
| XV-H3 | 外幣持股先排除並標紅、不與 TWD 直加，PR #961（main 2e97482c）／DEC-101；換算定義見 FX-CANONICAL-GATE。 |
| XV-H1-EXT | 資料不足、抓取失敗不再說續抱，改事實句，PR #961／DEC-101。 |
| XV-ASOF | 新四頁現價顯示 as_of／來源／stale 標示，PR #963（main 6bdd9af6）／DEC-102，線框 Q1～Q3 核准。 |
| XV-M1 | macro_core 成功快取新增 clear_module_caches 清除路徑，PR #961／DEC-101。 |
| XV-C05 | AB-4r／Digest 鍵大小寫不一致已修，PR #961／DEC-101；接線前必修項已完成。 |
| XV-H2-EXT | 強制刷新說明與清除範圍對齊（只清成功快取、不清退避表），PR #961／DEC-101。 |
| XV-V1 | etf_fetch／health_inspector 的 .tw→.TW 後綴改大小寫不敏感，PR #961／DEC-101。 |
| XV-OLDUI-FX-REASON | 舊 UI 外幣持股錯誤原因句已改，PR #963／DEC-102（legacy 最小改動）。 |
| XV-LINE-VIX-LINE | LINE VIX 分級句在持股資料不足時不再照印行動句，PR #963／DEC-102。 |
| XV-FX-ROW-ACTION | 外幣個股列層不再給續抱，加註停利未判：外幣，PR #963／DEC-102。 |
| XV-WATCHLIST-SCOPE | 觀察清單判不出時計入組合層資料不足，PR #961（9c26106d）／DEC-101。 |
| P1R-PHASE1-CONTRACT-FREEZE | Phase 1 契約凍結（SSOT Reset）完成，PR #971（squash 3bbdaf0f）／DEC-109／DEC-110，0 產品程式變更。 |
| P1R-PHASE4-MARKET | 📊 市場頁 reference implementation 與 Visual Fidelity Gate 完成，PR #984／#985／#987（f42ce0e6）／DEC-117。 |
| P1R-ROOT-LEGACY-DOCS | 根目錄舊文件（HANDOFF_2026-08-15、PLAN_T1_T2、PLAN_T4、BATCH_A_DELIVERY）已搬至 docs/archive/historical，PR #1367。 |
| P1R-P4-A8-EXPOSED-TEXT | 市場頁外露 >32 字文字已縮短（loaded 態 0 塊），守衛 test_p4_4_market_exposed_text，PR #987／DEC-119。 |
| P1R-P4-PRIMARY-LEGEND-MOBILE-FIX | 手機圖 A 圖例改自訂圖表完整呈現 5 項，P4-5 closed，DEC-119／PR #987。 |
| P1R-P4-GATE-YELLOW-ACCEPTED | 市場頁 A2／A4／A10／A11 四項 🟡 客戶接受為已知合理偏離，Gate PASS，DEC-120／PR #987。 |
| P5-FRESHNESS-LONG-SENTENCES | freshness 整句改 chip、PICK_NOTE 縮句、外露 >32 字 0 處，PR #994（P5-3）／DEC-107／109。 |
| P5-TOOL-MEASURE-APP | measure_app.js 修正（先展開選股條件再按開始選股），PR #994（P5-3）。 |
| P1R-ONEBRAIN-OB0 | OneBrain OB-0 架構治理（Provider-neutral、未啟用 production Claude API）已合併，PR #986（2e034a69）。 |
| FUI-FREEZE | Final UI Contract Freeze（docs-only）完成：PR #995／#996 合併，客戶拍板 Q1～Q3=A，獨立驗收兩輪 PASS，DEC-122。 |
| FUI-FREEZE-SECOND-AUDIT | Freeze 獨立驗收兩輪完成（第一輪 PASS with fixes、第二輪 PASS），DEC-122；單組驗收已揭露。 |
| NUI2-ARCH-GATE | New UI2 Architecture Gate 經客戶核准並以 PR #997 合併凍結，DEC-123。 |
| NUI2-ARCH-SECOND-AUDIT | New UI2 Architecture Gate 獨立稽核兩輪完成（PASS with fixes→PASS），PR #997／DEC-123。 |
| NUI2-GUARD-REGISTRATION | c3 登記 src/ui2/ 與 app_ui2.py 入 _SCAN_FILES 並有 G2／G4／G9／G10 守衛，test_ui2_guards.py 等已在 main（DEC-123，PR #998）。 |
| NUI2-VM-BOUNDARY | L0 shared/ui2_contract、L3 src/services/ui2 VM 骨架與 G2／G3／G5 守衛已落地，PR #998 merged（DEC-123）；Aggregator 另見 DEC-222。 |
| NUI2-BATCH1-DONE | Batch 1 三項（守衛登記／VM 邊界／Preview 入口）已隨 PR #998 merged；app_ui2.py 與 test_ui2_registration_and_boot.py 在 main（DEC-123）。 |
| NUI2-STATE-NOT-PROVIDED-AUDIT | 客戶 DEC-124 推翻兩項暫定歸類，採選項 A（FieldState 恰五態、CapabilityState.NOT_PROVIDED 獨立軸），PR #999 merged。 |
| NUI2-NAV-W1-FIDELITY | W-1 手機底部固定四格／桌機左側導覽已於 Batch 2 實作（PR #1000 merged；DEC-124）；#1277／#1430 量測守衛已併。 |
| NUI2-SEMANTIC-CORRECTION-DONE | DEC-124 三項（FieldState 五態、Risk Cap 無法判定＝UNDETERMINABLE、守衛）已實作，PR #999 merged。 |
| NUI2-AGGREGATOR-UTD-CLASS | Aggregator 第五類 undeterminable 與 undeterminable_n 已實作（M-A2，DEC-124／DEC-222；system_action_aggregator.py 在 main）。 |
| NUI2-BATCH2-DONE | Batch 2（W-1 導覽保真／三軸共用元件／viewport 量測）純 presentation，PR #1000 merged（DEC-124 後）。 |
| MKT-RB-DONE | Research Baseline 與 PROJECT_RULES 第 28 節等 docs 落盤，獨立複驗 PASS with fixes（2026-11-03，DEC-125）。 |
| NUI2-BATCH3-DONE | Batch 3（今日結論／標的雙模式／我的三態，全 FAKE）PR #1001 merged，客戶 DEC-127「#1001 整體接受」。 |
| NUI2-REALFEED-A-DONE | REAL-FEED A 批（A1 mapping／A2 real_feed.py＋real_canonical／A3 tests/test_ui2_real_feed.py）已在 main，僅接台股加權指數與市場位階。 |
| NUI2-REALFEED-ERROR-SCRUB | real feed 錯誤畫面只顯示例外型別名＋固定句、原文只 log，植入 token 測試證明不外洩（兩組獨立 QA 必修 2）。 |
| UI correction P1 | P1 工程字樣改人話、題號鷹架移除、Preview 控制移至 ?ui2_dev=1 已完成，依 DEC-128／DEC-130（T_new_2／T_new_5 守衛畢業）。 |
| NUI2-P1-ERROR-TYPE-NAMES | 紅色 Unavailable 錯誤句改固定句、型別名只留 snapshot 錯誤代碼與 log，ENGINEERING_VOCAB 掃描加 Error／Exception 規則（P1 QA 修，2026-11-03）。 |
| NUI2-P1-REAL-LOOKUP-SUMMARY-DUP | 🎯 即時查一檔冷態不再重畫查詢摘要，PR #1288 merged（方案 A）。 |
| NUI2-DATA-HEALTH-SYMBOLS-CONFIRM | DEC-130（Level 1 符號有條件同意，兩軸分離） |
| NUI2-AUDIT-SURFACE-CONFIRM | DEC-130（稽核面預設收合） |
| T-new-2 | T_new_2 四頁 Human 文字不含工程字樣的守衛已畢業轉綠（DEC-128／P1；tests/test_ui2_contract_teeth_pending.py）。 |
| T-new-5 | T_new_5 預設道 0 個 Preview 控制的守衛已畢業轉綠（DEC-128／P1；tests/test_ui2_contract_teeth_pending.py）。 |
| P0-FWD-STORE-FAILCLOSED | 總經燈號帳本讀取失敗改 fail-closed（LedgerReadError，不再以空帳本覆寫），PR #1041 merged。 |
| P0-FWD-STORE-ATOMIC-WRITE | 總經燈號帳本改原子寫入（_atomic_write_parquet）PR #1042，孤兒 tmp 不入資料 PR #1043，精確比對 #1049，皆 merged。 |
| NUI2-TOPNAV | 五頁頂部兩列導覽（含 🗂 資料 Preview 空殼）PR #1055 merged，方向經客戶 DEC-146 核准。 |
| NUI2-DATA-1054-REVIEW-D3B1 | 空抓取三態 NO_NEW_DATA／FETCH_FAILED／UNDETERMINED（producer 端）PR #1064 merged（DEC-148）。 |
| C4-BATCH-A-MONTH-CONTRACT | C4 Batch A 月營收月份資料契約（producer 端 additive，不改分數與 tier）PR #1075 merged。 |
| C4-BATCH-B-SCORING-FIX | 月營收 YoY 依月份契約評分、缺月不再壓縮成連續加速，PR #1076 merged（DEC-151）。 |
| C4-E-UNVERIFIED-MONTH-KEY-CAP | 未驗證月份鍵不得 STEADY／STRONG、C4 最高 5 分，PR #1079 merged（DEC-153／DEC-154 保留 5 分），非作者 QA 通過。 |
| DEC-153 落盤 | 客戶 DEC-153 裁示（FinMind B／缺貨缺值 B／未驗證年月鍵 C4 B）已落盤為 BACKLOG 追溯索引。 |
| DEC-154 落盤 | 客戶 DEC-154 四項續行方向（C4 保留 5 分、FinMind 探針 B、缺貨 G1 診斷先行、G2／G3 未核准）已落盤。 |
| ISSUE1110-SEC-LEGACY-PARTIAL-KEY-MASK | 舊 UI 診斷頁與 Proxy 側欄移除 Secret 部分遮罩／敏感回應顯示，PR #1114 merged（D6，非作者資安 QA PASS）。 |
| ISSUE1138-FINDING-A-CLOSE-LE0 | UI2 卡片路徑價格≤0 與日 K 一致拒用，PR #1141（C1）merged。 |
| ISSUE1138-FINDING-B-STALE-NEGATIVE | 未來 as_of 不再顯示負過期天數，PR #1141（C2）merged。 |
| ISSUE1138-FINDING-D-DIGEST-VOCAB | Digest regime／light 詞彙白名單驗證，PR #1146（A2）merged。 |
| ISSUE1138-FINDING-F-NO-STAMP-REASON | 無戳證據的拒用原因改記真實 fetch_failed／undetermined，PR #1196 merged（withheld 結果不變）。 |
| ISSUE1140-DEC164-三批登記 | Issue #1140 三批完成登記（批 1 #1141、批 2 #1142、批 3 docs）落盤，依據 DEC-164。 |
| ISSUE1140-BATCH1-PR1141 | 批 1：價格≤0 一致拒用（C1）與未來 as_of 不顯示負過期天數（C2），PR #1141 merged，QA 20 個突變全殺。 |
| ISSUE1140-BATCH2-PR1142 | 批 2：融資事實／板塊事實唯讀 L3 與 sector_flow_fact_thresholds 常數檔，PR #1142 merged，不接 UI。 |
| ISSUE1140-BATCH3-DOCS | 批 3 docs-only：DIGEST_REGIME_LIGHT_COMPAT_GATE 研究文件與 DEC-164 登記已在 main。 |
| I1140-MARGIN-SOURCE-TEXT | 融資來源字樣 MARGIN_SOURCE_TEXT 改中性措辭，PR #1213 merged（DEC-193）；test_margin_fact_service.py 禁詞「全市場」守衛已在 main。 |
| I1140-DIGEST-A2-IMPL | Digest regime／light 方案 A2 經客戶同意（DEC-165）並實作，PR #1146 merged。 |
| ISSUE1144-DEC165 | Issue #1144 客戶同意方案 A，授權 Digest A2 與 UI2 前置 Gate 研究，依據 DEC-165。 |
| I1144-A2-IMPL | Digest builder A2 白名單驗證＋反例測試，PR #1146 merged（main d4f7b3f；DEC-166），獨立 QA PASS。 |
| DG-DIGEST-A2 | Digest A2 授權 Gate 已關閉：客戶同意方案 A（DEC-165），實作 PR #1146 merged。 |
| ISSUE1144-RESULT-DEC166 | Issue #1144 結果落盤：A2 完成（#1146）、B 線前置 Gate 研究文件產出（#1147），依據 DEC-166。 |
| ISSUE1144-FOLLOWUP-DEC167 | 客戶「同意 B」證據補強落盤，依據 DEC-167；補強文件由 PR #1148 merged。 |
| I1144-UI2-PREGATE-SUPPLEMENT | UI2 runtime 前置證據補強文件 UI2_RUNTIME_PREGATE_EVIDENCE_SUPPLEMENT，PR #1148 merged（docs-only，DEC-167）。 |
| ISSUE1144-FOLLOWUP-DEC168 | B8 NAS 中繼站備援查證落盤，依據 DEC-168（docs-only，PR #1149）。 |
| ISSUE1144-FOLLOWUP-DEC169 | Coverage 母體收斂與官方條款證據落盤，依據 DEC-169（docs-only，PR #1149）。 |
| ISSUE1144-FOLLOWUP-DEC170 | CI 環境最小修復裁示落盤（方案 A 失敗再評估 B），依據 DEC-170；PR #1151 同步。 |
| I1144-CI-ENV-FIX | ui2-browser job 改用固定 digest 的 Playwright 官方容器，PR #1150 merged（main 96cb7614；DEC-170），Browser 守衛全保留、獨立 QA PASS。 |
| ISSUE1144-FOLLOWUP-DEC171 | 公開 Repository 資料曝露／來源授權／儲存架構唯讀稽核裁示落盤，依據 DEC-171。 |
| DEC-173 落盤 | 文件重整 3C 收尾落盤：DEC-173 Q1～Q4 由 PR #1153～#1163 merged 完成（DEC-172 就地註記 #1153）。 |
| REORG3C-DEC092-L309-MOVE | DEC092 AB-0 結案段逐字歸檔至 BACKLOG_CLOSED_HISTORY 分冊，PR #1164 merged（DEC-173 Q3）。 |
| REORG3C-SEC3-HEADER | §3 結案表六欄表頭修復，PR #1163 merged（DEC-173）。 |
| DEC-174 落盤 | 方案 B Batch 1 載體 PR #1165 merged（五頁資料契約稽核＋市場契約驗證），結果與待辦登記，依據 DEC-174。 |
| DEC174-DATA-PR-1124-1126-DISPOSITION | 客戶方案 B：#1124～#1126 於 2026-11-15 close without merge（非資料品質 PASS），依據 DEC-183。 |
| DEC174-B1-INDEP-QA | #1165 兩份稽核文件的第二組獨立複驗 NEWUI2_INDEPENDENT_REVERIFICATION 已產出，PR #1169 merged（DEC-176）。 |
| DEC-175 落盤 | DEC-175 工作優先序與續接落盤（UI2 與既有資料層整理優先、Actions／死碼清理延後）。 |
| DEC175-DATA-PR-PIT-READONLY | 資料 PR PIT／cron 唯讀調查完成：#1169 與 #1172 證據缺口文件 merged；#1124～#1126 已 close without merge。 |
| DEC-176 落盤 | DEC-176 結果同步 Batch 3：#1169～#1174 docs 合併登記（皆 merged）。 |
| DEC176-BATCH-RESULT | Batch 3 結果：#1169 複驗／決策單／PIT 調查、#1171 CI 容器、#1172 證據缺口、#1173 線框皆 docs-only merged，不解除任何 Gate。 |
| DEC176-DATA-PR-EVIDENCE-DECISIONS | #1124～#1126 於 2026-11-15 依客戶方案 B close without merge，證據缺口決策已由 DEC-176(a)／DEC-181／DEC-183 處置。 |
| DEC176-FRESHNESS-WIREFRAME-PICK | 🗂 資料新鮮度總覽線框客戶核准方案 C＋Q1=A＋D-5，依據 DEC-177／DEC-190。 |
| DEC-177 落盤 | DEC-177 UI 主線恢復與預防性交接制度裁示登記落盤。 |
| DEC177-SHOWN-FOLDS-QUESTION | 客戶同意 🗂 Real 軸新增 SHOWN_FOLDS 條目，依據 DEC-209，UI2 W3-P1 PR #1234 merged。 |
| DEC-177 實作前調查 | 🗂 資料新鮮度總覽實作前調查與裁示單（Q1～Q7）落盤，PR #1177 merged（DEC-177）。 |
| DEC-178 落盤 | DEC-178 專業 AI Agent＋六項品質補強登記落盤（三批，每批最多三項）。 |
| DEC178-AGENTS-BATCH-A | 三個專業 Agent 與 PROJECT_RULES 第 34 節路由入庫，PR #1178 merged；.claude/agents 與 test_agent_definitions_guard.py 在 main。 |
| DEC178-QUALITY-BATCH-1 | 品質補強 Batch 1（覆蓋缺口稽核／DoR-DoD／五頁索引矩陣）PR #1181 merged（記憶同步 #1182）。 |
| DEC178-QUALITY-BATCH-2 | 品質補強 Batch 2（離線 E2E 契約測試／PR Impact Check／五軸健康度快照）PR #1183 merged。 |
| DEC178-QUALITY-BATCH-3 | 品質補強 Batch 3（Agent 路由／Token 返工基準／零記憶接手測試）PR #1185 merged（同步 #1186）。 |
| DEC178-QB1-SYNC | Quality Batch 1 完成同步，#1181／#1182 merged。 |
| DEC178-QB1-1-COVERAGE-AUDIT | 覆蓋與缺口稽核文件已入 main（#1181），單組撰寫＋非作者 QA，優先序為 RECOMMENDATION。 |
| DEC178-QB1-2-DOR-DOD | DoR／DoD 最小入口（PR 範本小節＋PROJECT_RULES 第 7 節補註）PR #1181 merged；僅文件慣例，無機械強制。 |
| DEC178-QB1-3-FIVE-PAGE-MATRIX | New UI2 五頁資料／功能／驗收矩陣（索引矩陣）PR #1181 merged；Production 完成 0 欄位。 |
| DEC178-QB2-SYNC | Quality Batch 2 完成同步，#1183 merged。 |
| DEC178-QB2-4-E2E-GOLDEN | 離線契約測試 test_push_weekly_report_main.py、test_pick_chain_to_line_contract.py 在 main（#1183）；非 Production E2E。 |
| DEC178-QB2-5-PR-IMPACT | 最小 PR Impact Check（範本兩項＋PROJECT_RULES 第 7 節對照表）PR #1183 merged；僅文件慣例。 |
| DEC178-QB2-6-HEALTH-FIVE-AXIS | Production 健康度五軸定義與 2026-11-13 時點快照文件已入 main（#1183），快照已過期、僅供判讀規則參考。 |
| DEC178-QB3-SYNC | Quality Batch 3 完成同步，#1185／#1186 merged。 |
| DEC-179 落盤 | 客戶資料優先裁示落盤：整體策略方案 A、DPE-3＝D（先確認來源條款）、DPE-6＝B（客戶貼設定），依據 DEC-179。 |
| DEC-180 落盤 | DPE-6 Cloud 證據補登與 UI2／NAS 取數路徑稽核授權落盤，依據 DEC-180。 |
| DEC180-UI2-FAKE-COLD-COPY-GATE | FAKE cold 理由句／下一步／🎯 說明改為非命令式字串，依據 DEC-208（PR #1236）。 |
| DEC-181／182 落盤 | 最新交易日資料更新程序規劃與恢復 CI 續工授權落盤，依據 DEC-181／DEC-182。 |
| DEC-183 落盤 | #1124 發布 Gate 有條件裁示與 Batch 1 規則補登落盤，依據 DEC-183。 |
| DEC-184～187 落盤 | 決策閉環與 Open Items 對帳 Batch 1 落盤，PR #1191 merged（DEC-184～DEC-187）。 |
| PR1164-STATE-NOTE | PR #1164（DEC092 結案段歸檔）依客戶 2026-11-15 方案 B 文件修正＋驗收後已 merged。 |
| PREASK-GUARD-1 | 防重問守衛（PROJECT_RULES 第 4 節請示前查證）隨 PR #1191 merged，已追加註記轉 COMPLETED（DEC-187）。 |
| ISSUE-1202-DEGRADE-REGRESSION | Issue #1202 的 UI2 五頁降級回歸測試與 validate_twii_fact 要求 as_of 為有效 ISO 日期已完成，PR #1203 merged（tests/test_ui2_real_feed.py、test_ui2_safe_degrade_regression_1202.py）。 |
| ISSUE-1202-FUTURE-ASOF | Issue #1202 未來 as_of 已修：L3 單一台北基準日，未來資料日卡片走 Unavailable，PR #1206 merged（tests/test_issue1202_future_as_of.py）。 |
| ISSUE-1204-G1-DEGRADE | Issue #1204 G1：read_real_snapshot 例外改為五頁安全降級並顯示固定單行警示，PR #1205 merged（tests/test_1202_g1_shell_survives…五頁參數化）。 |
| ISSUE-1208-PR1-MANAGER-REMOVAL | Issue #1208 ETF 經理人換手策略完整移除（程式、workflow、資料檔、測試守衛），PR #1209 merged，DEC-188。 |
| ISSUE-1208-PR2-MONEYDJ-ZERO-REQ | Issue #1208 PR2 MoneyDJ 全入口零請求止血（PMI 8→7 源、費用率鏈 SITCA→元大→yfinance），PR #1210 merged，DEC-189，tests/test_issue1208_moneydj_zero_requests.py。 |
| ISSUE-1208-PR2-COPY-FINAL | #1208 PR2 使用者可見文案依 ChatGPT 定稿施工（14 項逐字＋被動式費用率句推導）並更正前段宣稱，PR #1210 merged，DEC-189。 |
| DEC177-FIRST-SCREEN-PLAN-C | DEC-177 首屏方案 C（資料新鮮度總覽 Real 軸四列計數）合併後作者環境複驗：fast lane 40209 passed、ui2_browser 43 passed，PR #1211 merged，DEC-190。 |
| DEC191-C1-TWII-SOURCE-TEXT | C1：TWII_SOURCE_TEXT 拿掉「每日更新」，改為「本地加權指數歷史快取（來源 Yahoo）」，PR #1212 merged，DEC-191，tests/test_c1_twii_source_text.py。 |
| DEC192-C2-D5-GUARD | C2 D-5 例外守衛位置敏感化：regime_label_residue 例外只剪資料頁第 4 個 ctx 列一次，PR #1214 merged，DEC-192（測試限定）。 |
| DEC193-MARGIN-SOURCE-TEXT | I1140-MARGIN-SOURCE-TEXT／DEC174-GG1：MARGIN_SOURCE_TEXT 改為中性措辭（移除全市場／FinMind／每日更新／元換算宣稱），PR #1213 merged，DEC-193；非接線核准。 |
| DEC194-LIKELY-PRIVATE-REMOVAL | 移除 etf_tab_single._likely_private 三缺值推斷私募，ETF 身分一律未知並加 stale NAV 專用句，PR #1215 merged，DEC-194。 |
| DEC196-ETF-DIAG-FIXES | ETF 診斷 OPEN-1/2/3（stale NAV 偽綠燈、海外 AUM 主動式宣稱、台股主動式真失敗被遮蔽）與 NOTE-1/2 已修，PR #1217 merged，DEC-196。 |
| DEC198-ETF-FUTURE-NAV | NOTE-3 未來日期 NAV 偽綠燈已修：NAV 診斷 caller 日期晚於今日改 fail-closed 🔴，PR #1220 merged，DEC-198。 |
| DEC199-ONEBRAIN-NOTE1 | #1216 NOTE-1 run_shadow 讀取 ProviderError.kind 的惡意 property 逃逸已修，PR #1219 merged，DEC-199。 |
| UI2-A11Y-F3-FAKE-COLD-COPY | A11Y-F3 FAKE cold 文案誘導 disabled CTA 已結案：清除「按…更新」字樣並採 G-1(b) 例外，PR #1232 merged，DEC-208（UX-1）。 |
| OB1-OFFLINE-SCAFFOLD | OneBrain OB-1 完全離線鷹架（Provider Protocol、run_shadow、FakeProvider、PIT 邊界矩陣）已完成並入庫，PR #1216 merged，DEC-195。 |
| UI2-DATA-PAGE-GB1-GB2 | 🗂 資料頁 G-B1 冷卻提示殘留與 G-B2 壞形狀診斷報告崩潰已修（fail closed），PR #1221 merged，DEC-200。 |
| UI2-N2-FUTURE-KBAR-META | N2 已修：TWII 未來資料日時日 K meta 行不帶不可信日期，PR #1223 merged，DEC-201，tests/test_ui2_n2_future_kbar_meta.py。 |
| UI2-PRODUCT-CLOSURE-DEC202 | UI2 產品結案文件：N1 切頁捲動未重置降為 P2 已知限制、O1／O2 判定非缺陷並揭露，docs-only，PR #1224 merged，DEC-202。 |
| NUI2-TARGET-LOOKUP-PROTOTYPE | 標的即時查一檔隔離離線視覺原型 V1 與 V2 候選已交付並入庫，PR #1225／#1226 merged，DEC-203／DEC-204（隔離、非正式 New UI2）。 |
| LOOKUP-MVP-DECISIONS-DEC205 | 查一檔 MVP 決議入庫：DG-PIT＝B＋X、DG-LIC＝A，並產出 L3 契約候選文件，docs-only，PR #1227 merged，DEC-205。 |
| UI2-SAFE-DEGRADE-GUARD-1202 | UI2 安全降級現況回歸守衛（tests/test_ui2_safe_degrade_regression_1202.py）已入庫，tests-only，PR #1229 merged，DEC-206。 |
| UI2-GAP-D1-KBAR-YAXIS | UI2-GAP-D1 日 K y 軸負刻度已修：下界夾 ≥ 0 並重算 ticks，PR #1231 merged，DEC-207，tests/test_ui2_d1_kbar_yaxis_floor.py。 |
| UI2-GAP-G5-DUP-DATE | UI2-GAP-G5 最新日重複列卡片已 fail-closed 顯示無法判定，PR #1231 merged，DEC-207，tests/test_ui2_g5_latest_date_duplicate.py。 |
| ONEBRAIN-OB2-PROPERTY-SPEC | OneBrain OB-2 性質規格與可失敗負例候選文件（CANDIDATE／NOT ENABLED／NO CODE）已入庫，PR #1230 merged。 |
| UX2-SEARCH-HINT-1 | 🎯 搜尋 hint 命令式誘導已修：搜尋 CTA disabled 時改「名稱搜尋」label＋⬜ 尚未提供，PR #1232 merged，DEC-208。 |
| B-UI2-W3P1 | W3-P1：🗂 Real-data Preview 預設收合「各項明細」（八項固定順序）已完成，PR #1234 merged（52b628e6），DEC-209。 |
| C-OB-USABLE | C-OB-USABLE：OneBrain／Decision Digest 匿名離線示意（tests／CLI，非 UI）已完成，PR #1233 merged（401bcd4f）。 |
| W3P1-COB-USABLE-CLOSURE | W3-P1／C-OB-USABLE 合併後閉環補登（狀態更新與編號更正）已入庫，純文件，PR #1235 merged，DEC-210。 |
| UI2-DATA-ITEMS-STALE-UNKNOWN | 明細列 is_stale=None 逐字沿用「新鮮度未判定」（TEXT_STALE_UNKNOWN），不改首屏計數歸類，PR #1273 merged（main f1be8cd3）。 |
| C-OB-UI-FAKE-A1 | 👤 Audit：Decision Digest 區於 FAKE Preview 顯示固定匿名規則摘要節錄（非 OneBrain runtime），PR #1236 merged（3163e49d），DEC-211，tests/test_ui2_digest_excerpt_parity.py。 |
| C-OB-EVIDENCE-UNKNOWN-TESTS | 新增 tests/test_onebrain_evidence_unknown_contract.py（25 測試，tests-only）釘住證據不可用⇒unknown 契約，PR #1238 merged，DEC-212。 |
| OB-ASSEMBLER-FULL-INPUT-INVARIANT-DOC | OB-ASSEMBLER 完整 eligible 輸入驗收準則候選（含對稱截斷反例補充）docs 已入庫，PR #1239 merged，DEC-213。 |
| B-UI2-STALE-COPY-1 | UI2 Real 台股卡與日 K 不再原樣輸出 L1 stale_reason 工程字樣（方案 B），PR #1240 merged（b522ecf3），DEC-214。 |
| D2-A-UI2-REAL-DEFAULT-1 | 獨立 Preview 一般入口預設 Real-data Preview（客戶 D2=A），PR #1243 merged（2cc632f），DEC-216。 |
| B-UI2-FAKE-LABEL-ACCURACY-1 | 開發面 feed 選單 FAKE 標籤改為準確的「FAKE 場景」，PR #1244 merged（cc9da75），DEC-217。 |
| C-OB-GX2-CONTRACT-TESTS-1 | OneBrain 上游剔除點契約證據表與缺口釘住測試（docs＋tests），PR #1242 merged（85a194f），無新 DEC。 |
| DEC-215-218-INDEX | DEC-215＝#1241（c7be5eb）、DEC-216＝#1243、DEC-217＝#1244、DEC-218＝#1245（a862fae）皆已 merged，對應見 git log 與 DECISIONS.md。 |
| B-UI2-REAL-HOLDINGS-EXPECTATION-COPY-1 | Real 標的頁據實告知目前無法查詢是否持有、持股頁與 OneBrain Real 功能尚未開放（僅一處文案），PR #1248 merged（5963cc46），DEC-220。 |
| C-OB-GX1-L1-ADDITIVE-TALLY-1 | L1 純加性持股讀取計數 API（dormant、0 production caller）已入庫，PR #1249 merged（40abe505），DEC-219。 |
| B-UI2-PUBLIC-TICKER-CONTRACT-MINSLICE-1 | 公開股票選取／跨頁代號 identity 純離線契約（shared/ui2_contract/target_selection.py）＋合成測試，PR #1250 merged（702918c0），DEC-221。 |
| C-OB-L1-DIGEST-ELIGIBILITY-HEADLESS-QA-1 | L1 tally × Digest fail-closed 離線負測（tests/test_onebrain_l1_digest_eligibility_headless.py，tests-only），PR #1251 merged（bff4a626），無 DEC。 |
| NUI2-AGGREGATOR-IMPL-MA2 | M-A2 System Action Aggregator（L0 契約＋L3 Aggregator＋A-T1～A-T10）已入庫但 0 consumer，PR #1255 merged（8b39f385），DEC-222。 |
| B-UI2-PUBLIC-QUOTE-VIEW-CONTRACT-1 | 單檔公開行情畫面狀態離線契約（shared/ui2_contract/quote_view.py）＋合成測試＋文字線框，PR #1253 merged（7917a818）。 |
| B-UI2-LOOKUP-P1-INPUT-1 | 標的頁查一檔 P1 無資料輸入（旗標 ui2_lookup_input／UI2_LOOKUP_INPUT 預設關），PR #1257 merged（a035abfc），DEC-223。 |
| C-OB-HOLDINGS-INPUT-CONTRACT-1 | OneBrain 持股讀取→Digest 輸入離線契約與合成驗收案例（docs＋tests），PR #1254 merged（cca7a290）。 |
| B-UI2-CUTOVER-ROLLBACK-RUNBOOK-DOCS-1 | New UI2 切換與回退操作手冊（docs-only）已入庫，PR #1259 merged（2c6d9081）。 |
| GOV-DEC226-SYNC | DEC-226 與 PROJECT_RULES 第 35 節（派工提示語、專案 AI O 備援獨立 QA、Hard Output Gate 索引）文件同步，PR #1274 merged（cb11dedb）。 |
| GOV-HANDOFF-1125 | docs/HANDOFF.md「2026-11-25 最新接手點」與 PROJECT_STATE 本日段同步，PR #1274 merged（cb11dedb）。 |
| PR-1298-M2-TWSE-11549 | M2：TWSE 11549 → 單次 facts → 來源綁定研究證據（離線整合），PR #1298 merged（main 1e97a288）。 |
| PR-1299-M2-MJ-PAIRING | M2：MJ 財報證據成對映射＋11549 離線表快取＋有限等待 helper（離線、無 caller／UI／網路），PR #1299 merged（main b9d1ab2c）。 |
| PR-1300-U3-STALE | U3 財報證據 STALE 判定精確吸收，PR #1300 merged（main bd2b356a）。 |
| PR-1315-P3-HOLDINGS-READONLY | P3 個人持股唯讀接入 Auth contract＋唯讀接線候選（旗標預設關、零真網路），PR #1315 merged（main c9437dac），DEC-230。 |
| PR-1318-FMTQIK-FRESHNESS | STK-P1-S2-PREP：FMTQIK 官方快取新鮮度判定（fresh／stale／undeterminable），PR #1318 merged（main 1c1db970）。 |
| O1-1317-NB-1 | reader fetched_at 晚 1 天邊界測試已補：對真實 reader 8 種突變全轉紅，PR #1323 merged（main 0cd1c8fc）。 |
| O-1317-REC-1-4 | O-1317 原建議 1–4（非 UTF-8、NMI 過長、全 repo 生產 import 守衛、as_of 倒退復原路徑文件）已落地，PR #1317／#1323 merged。 |
| O1-1318-NB-1 | #1318 PR 描述的測試項數錯誤已更正（實測 6 項），依據 AI2 r65 c7430388935。 |
| O1-1318-NB-2 | 三份台北偏移副本各 2 種突變 6/6 轉紅，PR #1324 merged（main 5ed02f83）。 |
| O1-1318-NB-5 | undeterminable 時 policy_detail 改為 None，fresh／stale 不變，PR #1324 merged（main 5ed02f83）。 |
| O1-1315-NB-2 | 槽 HTML 出口 escape 測試（tests/test_p3_holdings_slot_escape.py，突變矩陣轉紅）已新增，PR #1315 head 4ba99b80。 |
| P3-G05-LAUNCHER-1 | 官方 holdings_operable launcher／shots（fixture 注入 HoldingsPanel）已完成，PR #1334 merged（main 0ab77c29），未改 measure_viewport.py。 |
| GOV-B3-D13 | 0.1 內部位階已還原為 37＞36＞38＞39＞40／41，AI2 裁示 c7452770588 結案。 |
| DEC178-QB2-MUTATION-DENOM | DEC178-QB2-MUTATION-SURVIVOR-DENOM 與 DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED 已結案，PR #1351 merged（main 0f1eedf4）。 |
| GOV-B3-D2 | 客戶 c7469103078 已取代原「無論升降一律停手」，現行本文 PROJECT_RULES 18.1 |
| STK-DEDUP-CODE | STK-DEDUP-CODE／DEDUP-CODE-A1 暫不重做並結案：客戶 #1199 c7498997731、AI2 c7499050672、D1 c7499174632 PASS。 |
| NUI2-PLAN1007-P3-T1B-TENSION | closed（DEC-131）：T_new_1b 改驗渲染層無 L2／L3 evidence expander、VM 完整保留（tests/test_ui2_p3_evidence_preservation.py，baseline sha256 釘住） |
| NUI2-P3-FRESH-SYSINFO-HIDDEN | 客戶裁示（DEC-132）：Data Freshness／System Information 維持不在一般 Human UI，由資料與設定的資料健康度承接；不得刪 VM／資料來源／provenance／Evidence |
| UI-CORRECTION-P2-DEC133 | UI correction P2：OneBrain 位置與台股主圖空槽（SPEC 行標最新收盤參考）已施工，DEC-133。 |
| NUI2-ACTIVE-CONTRACT-VS-WIREFRAME-RISK-ORDER | 已判定且客戶已確認（DEC-133）：以 Wireframes §2.1／§2.2＋DEC-122 Q3=A＋DEC-127＋DEC-117 Q1／Q5 為準 |
| AB1-RESTORE-DROPPED-FIELDS | 併入主條 P1R-DIGEST-V2-A1..A8（原條義務由主條承接） |
| BP-DR-01 | 本題已被回答：四主導航由 DEC-091／DEC-092 Q6／DEC-097 定案，後續由 DEC-142 五頁頂部導航承接；PHASE1_SUPERSEDE_MAP_2026-10-29 已標 superseded。 |
| BP-DR-03 | 首屏登入晶片位置已由 DEC-062 Q1=B 納入送審範圍，並由 DEC-142 改為「頂部 Active Sheet 選擇器＋右上帳號入口」取代，無殘留裁示。 |
| BP-DR-05 | Sheet 選擇位置、持股唯讀、預設讀持股已由 DEC-062 Q1=B 納入範圍，位置由 DEC-142 頂部 Active Sheet 選擇器取代；Sheet CRUD 另見 ME-P2。 |
| BP-DR-16 | 標【1.0】線框是否核准已被取代：DEC-123 Q3 核准四頁線框，其後由 R7 五頁（DEC-142／DEC-236）取代，舊 1.0 線框不再作 UI 依據。 |
| BP-ERR-02 | 已知限制無殘留：(1)(3) 已於 BP-ERR-01 第 4 輪處理；(2)(4) 前提 BP-DR-19／13 已由 DEC-062 裁示，線框已被 DEC-123 取代。 |
| DEC091-EPSPE-HIGH-GATE | 併入主條 DEC092-EPSPE-HIGH-GATE（原條義務由主條承接） |
| DEC174-COPY-DRIFT-2ITEMS | 開發面文案漂移已修：`REAL_PREVIEW_BANNER_NOTE` 現為「目前僅部分台股資料已接入…」，`_FEED_LABELS`／「只接 2 項」字樣已不在 main（PR #1267 merged）。 |
| DEC174-GUARD-G2-REAL-BROWSER-EVIDENCE | Real 軸瀏覽器量測已補：`newui2_realfeed` 證據於 PR #1308（merged）重測，並由 test_ui2_real_feed.py source_hash 守衛保護。 |
| DEC174-N4-DROPPED-PRICE-EXPOSE | 併入主條 I1140-SECTOR-DROPPED-PRICE（原條義務由主條承接） |
| DEC176-CI-1171-VALIDITY | 併入主條 I1144-CI-ENV-MAINT（原條義務由主條承接） |
| DEC176-HEALTH-ESCALATION-1 | 上報點已回答：完整資料健康度落點只在「資料與設定」，不再放「我的」；DEC-236（PR #1358 merged）取代鏈已對齊。 |
| DEC176-VG1-VG2-PENDING-TRACK | 併入主條 DEC174-VG1-FAKE-REAL-LOOK（原條義務由主條承接） |
| DEC178-NEXT-AFTER-QB3 | 指標列已過期：#1186 已合併，「唯一 NEXT」不再維護於 BACKLOG；現行接手點只在 docs/HANDOFF.md，DEC-178 後續段已取代。 |
| DEC179-DPE6-CLOUD-CONFIG-INPUT | 併入主條 UI2-1107-ACCEPTANCE-LEDGER（原條義務由主條承接） |
| DEC180-UI2-NO-DATA-ROOT-CAUSE | 結論列無待辦：根因稽核已落 DEC-180；假說 A（預設 FAKE）已由 PR #1308（入口一律 Real）處置；Cloud 端 NV 項併 UI2-1107-ACCEPTANCE-LEDGER。 |
| DEC181-ACTIONS-AVAILABILITY | 結論列：客戶於 DEC-182 澄清公開 Repository 的 Actions 可正常執行、不阻擋，不得因「帳務」停工；無待辦。 |
| DEC183-1124-RELEASE-GATES | #1124 已於 2026-11-15 Close without merge（客戶方案 B）；DG-LIC／DG-PIT 由 DGLIC-PER-DATASET-MATRIX／DGPIT-LAYERED-GAPS 承接。 |
| DH-BIAS240-EST | 併入主條 BL-L702（原條義務由主條承接） |
| DH-CHINA-DRAG | 併入主條 BL-L566（原條義務由主條承接） |
| DH-LAMP-RC-CARRY-AGE | 併入主條 RC-VISIBILITY（原條義務由主條承接） |
| DH-PCR-PROXY | 併入主條 BL-L702（原條義務由主條承接） |
| DH-SHORT-UNIT | 併入主條 BL-L566（原條義務由主條承接） |
| FUI-CHIP-NEUTRAL-INFO | DEC-123 停止 Stage A 路線；Neutral／Info tone 已由 UI2 契約承接（`ChipTone.NEUTRAL_INFO`）；改名另見 FUI-UNAVAILABLE-KIND-RENAME。 |
| FUI-MARKET-MOBILE-FIRST-SCREEN | 併入主條 NUI2-ACC-MOBILE（原條義務由主條承接） |
| FUI-ME-HARNESS | 舊 harness 補 👤 我的頁已被取代：UI2 以自有 `tests/ui2_viewport/measure_viewport.py` 量測（DEC-137 三視窗，PR #1267 merged）。 |
| FUI-PUSH-ACTION-CONSISTENCY | 併入主條 FUI-STAGE-H（原條義務由主條承接） |
| FUI-RISKCAP-CROSSPAGE | 併入主條 FUI-RC-NUMERIC-GATE（原條義務由主條承接） |
| FUI-STAGE-A | DEC-123（2026-11-02）客戶裁示停止原 Stage A／現有 New UI 延續路線，施工改走 New UI2；語意項已移作 UI2 components 需求。 |
| FUI-STAGE-B | 📊 市場頁 Final UI 已被取代：DEC-123 停止舊 New UI 路線，市場頁由 New UI2 五頁（DEC-142／R7）承接；Stage F～J 保留（FUI-STAGE-F／G／H／I／J）。 |
| FUI-SYSTEM-ACTION-LAYER | 併入主條 FUI-STAGE-F（原條義務由主條承接） |
| ME-HOLD-CARDFACE-PHRASE | 舊版新 UI 卡面短句 `page_hold._V2_OLD_UI` 已不在 main（git grep 0 命中）；該路線已被 DEC-123 取代，凍結殘留隨 UIM-REMOVAL-GATE。 |
| ME-HOLD-COUNT-DIVERGED | 舊版新 UI 的 `COUNT_NOT_BOUND_NOW` 標題已不在 main（git grep 0 命中）；該路線已被 DEC-123 取代，凍結殘留隨 UIM-REMOVAL-GATE。 |
| ME-LEAF-SETUP-TITLE | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| ME-OLD-TAB-POINTERS | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| ME-UI-STRINGS-REVIEW | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| NAV1-PAGE-TODAY-LEGACY-WORDING | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| NAV1-WAYFINDING-I1 | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| NEWUI-STAGE-A-GAPS | Stage A 的 S1～S28 已由 Stage B 草稿 B9.2 收斂，並經 Stage C 客戶核准（DEC-089）。 |
| NEWUI-STAGE-D-UNSCHEDULED | 併入主條 P1R-STAGE-D-CARRYOVER（原條義務由主條承接） |
| NEWUI-STAGE-D0-EVIDENCE | Stage D0 實證報告已產出並由 PR #941 合併（兩組獨立 QA 已套用）。 |
| NEWUI-STAGE-D2-SHELL-IMPL | D2 導覽殼已由 PR #944 合併，之後被 NAV-1 四頁導覽（#957）取代。 |
| NUI2-CAPABILITY-MARKER-COUNT-UP | 併入主條 NUI2-CAPABILITY-MARKER-CUTOVER-ZERO（原條義務由主條承接） |
| NUI2-DRAWER-NEW-JS-GATE | 手機抽屜已退役、UI2 維持零 JS（DEC-146），新 JS Gate 不再需要。 |
| NUI2-LINE-REGIME-SOURCE | 併入主條 NUI2-LINE-UI-ACTION-CONVERGENCE（原條義務由主條承接） |
| NUI2-NAV-THEME-LIGHT | UI2 導覽改用 --ui2-* 明暗雙主題 token（R6-UI-S1），不再寫死深色底，PR #1435 已合併。 |
| NUI2-P3-DIGEST-CLOSURE-STATIC-ONLY | 併入主條 NUI2-EVIDENCE-COVERAGE-PREFLIGHT（原條義務由主條承接） |
| NUI2-WIREFRAME-FIRST-SCREEN-EXTRAS | 第一屏四項已以 FAKE／disabled skeleton 落地（Batch 3）；真資料由 NUI2-CONCLUSION-REAL-FEED 等承接。 |
| O1-1315-NB-1 | 併入主條 O1-1315-NB-3（原條義務由主條承接） |
| O1-1315-NB-5 | 併入主條 O1-1315-NB-3（原條義務由主條承接） |
| O1-1315-NB-6 | DRAFT_TEXTS 逐字凍結測試已由 PR #1328 合併（tests/test_p3_holdings_copy_frozen.py）。 |
| O1-1315-NB-7 | 併入主條 O1-1315-NB-3（原條義務由主條承接） |
| O1-1315-NB-8 | 併入主條 P3-COPY-RESIDUAL（原條義務由主條承接） |
| P1R-COLD-START-BASELINE | 冷啟動 baseline 已在 Phase 4 P4-3 Gate 量測（app_market_cold_*），PR #987 合併。 |
| P1R-FLOOR-156-API | floor 1.56.0 獨立 venv 實跑完成，metric／bar_chart／form 內 expander／segmented_control 皆可用。 |
| P1R-GOOGLE-LOGIN-SIDEBAR-GATE | 併入主條 NUI2-REMOVAL-GATE（原條義務由主條承接） |
| P1R-LEGACY-DUP | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| P1R-P3-BG-THREE-SOURCES | 三個頁底色來源的統一已由客戶裁示延到 Phase 4～6 逐頁（DEC-115 D1b=B）。 |
| P1R-P3-CHART-A-SIX-CHIPS | 圖 A 外露 5 顆 chip、來源進摺疊、兩護欄各自獨立，已由客戶裁示 D10=(a)（DEC-115）。 |
| P1R-P3-COLD-GAP | 冷啟動圖槽空白已由客戶裁示 D6=B（主圖同高、次要圖縮一行）結案（DEC-115）。 |
| P1R-P3-D1B-TRANSITION-PALETTE | 客戶接受 D1b=B 過渡期新舊色並存（DEC-115）；逐頁換色路線已被 New UI2 自有明暗 token 取代。 |
| P1R-P3-KPI-VALUE-WIDTH | KPI 主值寬度已隨 Phase 4 三 tile 排法（DEC-117 Q1=B）與 P4-3 Gate PASS（DEC-120）定案。 |
| P1R-P3-LEGACY-SPARKLINE-FORKS | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| P1R-P3-NATIVE-VS-SVG | 原生 Vega 與內嵌 SVG 一致性已於 Migration Plan §16 步驟 5 離線預覽與元件層自評完成。 |
| P1R-P3-READABLE-VS-UNDEFINED | 「可讀」與「尚未定義」並排誤讀已於 Phase 4 線框 §4.1 處置（護欄在左、可讀在最右）。 |
| P1R-P3-SHELL-SCOPE | 站殼間距已量測並由客戶裁示 D7=B 最小改動，PR #981 已合併。 |
| P1R-P3-WF-CUSTOMER-COLORS | tokens 客戶裁示色值全部維持（D1a=A），已由 DEC-115 結案。 |
| P1R-P4-CHART-D-COLUMN | 圖 D 已改為 header 護欄 chip＋兩欄表，每列不再重複「是否惡化」。 |
| P1R-P4-CHART-D-MOBILE-HEIGHT | 圖 D 手機 723px 併入 A11，客戶接受為已知合理偏離（DEC-120），PR #987 已合併。 |
| P1R-P4-HARNESS-COLD-NOT-TRUE | harness 冷啟動仍為假 L3 的限制已於 P4-3 Gate 報告 F6 據實標示，Gate PASS（DEC-120）。 |
| P1R-P4-HEADER-FORM-HEIGHT | 更新動作列實高已於 P4-1 實量（桌機 128／手機 106px），P4-3 Gate 以 A10 接受（DEC-120）。 |
| P1R-P4-KPI-BLOCK-MOBILE | 手機 KPI 區塊高度（A11）客戶接受為已知偏離（DEC-120），其後手機結構由 DEC-122 Q3=A 取代。 |
| P1R-P4-PRIMARY-EDGE-REPORT-STATE | 桌機 report 態 Primary 圖上緣出第一屏（A2）客戶接受為已知偏離（DEC-120），PR #987 已合併。 |
| P1R-P4-Q11-MOBILE | 手機結論句頂端位置（A10）客戶接受為已知偏離（DEC-120），其後由 DEC-122 Q3=A 取代手機結構。 |
| P1R-P4-REGIME-FOLD-ENG-WORDS | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| P1R-P4-RISK-TILE-FACE-DENSITY | 風險 tile 卡面字數超標（A4）客戶接受為已知偏離（DEC-120），超標句為客戶要求逐字外露。 |
| P1R-P4-RISK-TILE-FIRST-SCREEN | 手機風險卡僅露上半已於 P4-3 Gate 呈現實量（露 42px），Gate PASS（DEC-120），手機結構後由 DEC-122 Q3=A 取代。 |
| P1R-P4-SM-NAME-LEN | 小倍數 9 字系列名已加顯示名對映（那指 IXIC／費半 SOX），INTL 鍵未改。 |
| P1R-P4-SPEED-HINT-HEADER-WORD | 併入主條 UIM-REMOVAL-GATE（原條義務由主條承接） |
| P1R-P4-V3-CHIP-COUNT | 桌機第一屏 chip 計數經獨立 QA 複驗改判通過（契約 B3：圖 header chip 歸 §4，第一屏計 5）；PR #987 已合併。 |
| P1R-P4-WF-POINTS | W2 指路說明句已依 DEC-117 Q2=A′ 縮短維持（保留「指標危險度」「指標明細（16 項）」「最上方」，不改 chip）；PR #987 已合併。 |
| P1R-P5-WF-POINTS | W5／W6 已裁示：DEC-121 Q2=B 整頁順序不變、Q3=A 排序依據維持一句說明不改 chip；Phase 5 PR #992～#994 已合併。 |
| P1R-PHASE5-TARGET | Legacy 🎯 標的頁 Phase 5 PR1～PR3（#992～#994）已合併；DEC-121 Q1～Q3 已裁示；其後整頁改版由 DEC-122 Final UI 承接。 |
| P1R-SPARK-TRUSTED-HTML | Phase 3 首個 spark caller 已定案：`compact.py` 的 `SafeHtml`（私有 token 建構）；`markup.card_html(spark=)` 目前 0 caller。 |
| P1R-UIM-PREFIX-COLLISION | `UIM-*` 前綴撞名僅為閱讀註記：不回溯改 ID、新 ID 不用 `UIM-`；無殘留義務。 |
| P2R-P3-SHELL-SPACING-CUSTOMER-DECISION | 站殼間距 D7 已裁示 B（DEC-116）並施工：`shell_nav4.py` 注入 padding-top 72px；`test_nav1_shell_nav4.py::TestCss` 守衛。 |
| SHEET-ID-SHORTWORDS | 併入主條 SHEET-LOGOUT-SECRETS-DEFAULT（原條義務由主條承接） |
| SHEET-LOGOUT-DRIVE-LIST | 併入主條 SHEET-LOGOUT-SECRETS-DEFAULT（原條義務由主條承接） |
| SHEET-MULTITAB | 併入主條 SHEET-LOGOUT-SECRETS-DEFAULT（原條義務由主條承接） |
| SHEET-RESTORE-PER-KEY | 併入主條 SHEET-LOGOUT-SECRETS-DEFAULT（原條義務由主條承接） |
| SIDEBAR-BAD-LINK-RESIDUE | 併入主條 SHEET-LOGOUT-SECRETS-DEFAULT（原條義務由主條承接） |
| T-new-1 | T-new-1 已畢業為永久守衛（DEC-131）：`test_T_new_1_human_pages_have_no_full_evidence_expander`（GRADUATED_TEETH，不得再掛 xfail）。 |
| T-new-6 | T-new-6 已畢業（DEC-133）：`test_T_new_6_main_chart_has_short_spec_line` 斷言預設頁含 `SPEC｜`，不得再掛 xfail。 |
| UI-T-ACCEPT-NAV1-TRANSITION | UI-T 驗收條件已達成：PR #968 已合併，標的頁為單頁 `page_target`，main 已無 `NAV4_TARGET_LEAF_KEY`／`render_target_leaf_selector`。 |
| UI2-1138-PRIORITY-RULE | #1138 工作優先序（先收尾已授權可驗收工作、雙軌不取消、不重訂 UI Gate）為結論列，已記於 DEC-183 (五) B；非工作項。 |
| UIM-COVERAGE-MATRIX | 併入主條 UIM-INVENTORY（原條義務由主條承接） |
| UIM-MAPPING | 併入主條 UIM-INVENTORY（原條義務由主條承接） |
| UIX-ACTION-PAGE | 併入主條 UIM-INVENTORY（原條義務由主條承接） |
| UIX-FIND-INPUTS | 併入主條 UIM-INVENTORY（原條義務由主條承接） |
| UIX-INTERACTION-COVERAGE | 併入主條 UIM-INVENTORY（原條義務由主條承接） |
| UIX-MKT-FOREIGN-STREAK | 併入主條 VN1-MT-LEGACY-GAP（原條義務由主條承接） |
| UIX-MKT-GLOBAL-FLOW | 併入主條 BL-L835（原條義務由主條承接） |
| UIX-MKT-HOTMONEY | 併入主條 VN1-MT-LEGACY-GAP（原條義務由主條承接） |
| UIX-MKT-OTC | 併入主條 BL-L835（原條義務由主條承接） |
| UIX-MKT-RADAR | 併入主條 BL-L835（原條義務由主條承接） |
| UIX-MKT-REPORT-PUSHDOWN | 更新報告位置已由 DEC-117 Q5=B 核准順序處置：報告主體預設收合，不再把結論句推出第一屏；PR #987 已合併。 |
| VN-00 | vNext Product Blueprint v1 已建立（DEC-057）：`docs/vnext/VNEXT_PRODUCT_BLUEPRINT.md`；對 UI2 已 SUPERSEDED（DEC-128）。 |
| VN-02 | Mobile-first／今天頁重設已被取代：DEC-081 Q1=C 大盤接替今天頁，現行目標 R7 §2 五頁（手機上方五格、單欄）。 |
| VN-03 | 使用者面中文化／工程術語下沉已由 DEC-128 落地：`test_T_new_2_human_text_has_no_engineering_tokens` 為永久守衛；文案另見 R7-S10-COPY。 |
| VN-04 | 併入主條 NUI2-ACC-MISSING-STALE-FAILURE（原條義務由主條承接） |
| VN-36 | 桌機與手機不同資訊密度已由 R7 §2 定案：桌機左導覽＋8:4，手機上方五格單欄；手機真機驗收併 FUI-STAGE-I。 |
| VN1-MT-HOME | 主頁核心「大盤」已裁示：DEC-072 方向、DEC-081 Q1=C 接替今天頁，DEC-091／097 定四頁並由 UI-M（PR #965）實作；現行目標 R7 五頁。 |
| VN1-MT-IA | 大盤頁資訊架構已由 DEC-081 Q1～Q4、DEC-091、DEC-092、DEC-105 回答並由 UI-M（PR #965）實作；現行目標 R7 五頁。 |
| VN1-MT-NAV | 導航命名已由 DEC-091 §二與 DEC-097 定案（`shared/ia_nav4.PAGE4_LABELS`）；現行目標 R7 五頁（市場／標的／持有／我的／資料與設定）。 |
| XV-TEST-SYMMETRY-C4 | 併入主條 XV-LOW-REGISTER（原條義務由主條承接） |
| UI correction P2 | DEC-133（OneBrain 位置＋台股主圖空槽；SPEC 行標「最新收盤參考」，不代表歷史序列已接；後續 DEC-156 日K／DEC-157 順序） |
| STK-DEDUP-CODE／DEDUP-CODE-A1 | 暫不重做並結案（客戶 #1199 c7498997731；AI2 c7499050672；D1 c7499174632 PASS） |
| NUI2-PREVIEW（已完成部分） | New UI2 Preview 骨架 app_ui2.py＋src/ui2/{shell,components,views} 已在 main（DEC-123，PR #998 merged）。 |
| NUI2-PREVIEW-MOBILE-MEASURE（已完成部分） | Preview（FAKE）手機第一屏量測完成（四頁×六場景 48/48，Streamlit 1.59.2＋1.56.0），PR #1000 merged；measure_viewport.py 在 main。 |
| NUI2-DATA-SHORT-CLASSIFICATION-REVIEW（已完成部分） | 「⬜ 未評估／資料不足」歸 Unable to Determine，第二組獨立稽核同意（DEC-124 稽核 PASS with fixes），字樣不改。 |
| NUI2-PREVIEW-CONTROL-AXES（已完成部分） | Preview 控制（資料來源／場景／帳戶狀態）曾搬至 ?ui2_dev=1 開發面、預設道 0 個（DEC-128／DEC-130）；現況＝控制面已自產品移除、`ui2_dev` 不影響畫面（R23.177，見 AC §6）。 |
| NUI2-MAIN-RISK-NAV-MARGIN（已完成部分） | 手機 stale／unavailable 首屏導覽餘裕 2.5px→42px，presentation-only 小修，依客戶 DEC-127 項 3（FAKE 壓力態實測）。 |
| NUI2-PREVIEW-DEV-SURFACE（已完成部分） | Preview 控制曾移至 ?ui2_dev=1 開發面、預設 0 個且不得與 auth state 混用，守衛 check_ui2_dev_not_auth／T_new_9，依 DEC-130 (c)；現況＝控制面已移除，`ui2_dev` 不得當 auth 的條款仍有效（見 AC §6）。 |
| NUI2-VISUAL-BATCH1（已完成部分） | 視覺批 1：chip 文字色對比 ≥4.5:1（test_ui2_chip_contrast.py）與 💼 桌機首屏重排（test_ui2_hold_header.py），獨立 QA 0 FAIL，DEC-138。 |
| NUI2-DATA-1054-REVIEW（已完成部分） | #1054 三組獨立稽核（檔案語意 PASS）；D2 未來日不判新鮮 #1060、D1 #1063、D3 #1064／#1067 皆 merged。 |
| NUI2-DATA-1054-REVIEW-D1（已完成部分） | 板塊資金潮汐新鮮度改取 metadata.last_updated 觀測日，cron 時間不再冒充資料日，PR #1063 merged（DEC-148）。 |
| NUI2-DATA-1054-REVIEW-D3B2（已完成部分） | 空抓取三態消費端一致（新 shared/upstream_state.py，FETCH_FAILED／UNDETERMINED 不放行）PR #1067 merged（DEC-148）。 |
| C4-D-MONTH-KEY-PLUMBING（已完成部分） | C4-D 月份鍵 plumbing（revenue_year／revenue_month、source_month_key_verified）PR #1077 merged（DEC-152），非作者 QA 通過。 |
| SHORTAGE-G1-ELIGIBILITY-DISPLAY（已完成部分） | 缺貨 G1 資料資格顯示（n/4、不把缺值寫成缺貨弱）PR #1083 merged，排名／百分位／composite／權重逐位元不變（DEC-154）。 |
| DATA-PR-1088-MERGE（已完成部分） | 自動資料 PR #1088（macro-history 2026-11-08）squash 合併 main da97d193，QA 解碼 parquet 僅 fetched_at 一格不同（DEC-155）。 |
| NUI2-MARKET-ORDER-B（已完成部分） | 📊 市場頁順序改為日 K→核心指標卡→OneBrain Outlook，PR #1109 merged（Issue #1108，DEC-157）。 |
| ISSUE1127-P4-DIGEST-ASSEMBLE（已完成部分） | Digest P-4 S7 headless 組裝＋S8 省略揭露側車 PR #1128 merged（main 720ccbed；DEC-159；第四輪獨立 QA PASS，無 production caller）。 |
| ISSUE1132-GF1-DEC161（已完成部分） | G-F1 方案 A：headless 唯讀市場契約文件 STAGE_F_GF1_HEADLESS_MARKET_CONTRACT 落盤（docs-only，DEC-161）。 |
| ISSUE1134-DEC162（已完成部分） | 市場頁 Old-UI-First 三項資料唯讀盤點與接線設計落盤（NEWUI2_MARKET_CHIPS_OLD_UI_FIRST_MAPPING，DEC-162）。 |
| ISSUE1136-DEC163（已完成部分） | 市場頁「市場資金與籌碼」文字線框草案落盤（DEC-163）；G-1～G-10 以 DEC-164 正式裁示為準。 |
| ISSUE1138-DUAL-LINE-RESULT（已完成部分） | Issue #1138 雙線 tests-only（digest 不變量守衛 31 項、UI2 渲染護欄 27 項）PR #1139 merged，production 0 改動。 |
| I1144-UI2-PREGATE（已完成部分） | UI2 runtime 接線前置 Gate 研究文件 PR #1147 merged（DEC-166），獨立 QA PASS 附三項小修已修。 |
| I1144-B8-NAS-RELAY-PROBE（已完成部分） | B8 NAS 中繼備援查證補充文件 §9，PR #1149 merged（DEC-168）：Direct 失敗，官方 GitHub 僅 FinMind README 成功。 |
| I1144-COV-POP-LICENSE-EVIDENCE（已完成部分） | Coverage 母體收斂（§10）、官方授權對照矩陣（§11）、抽查降級紀錄（§12），PR #1149 merged（DEC-169）。 |
| I1144-PUBLIC-DATA-AUDIT（已完成部分） | 公開資料曝露與授權架構唯讀稽核文件 PUBLIC_DATA_EXPOSURE_LICENSE_ARCH_AUDIT 產出，PR #1152 merged（DEC-171），未動任何檔。 |
| DEC178-QB3-9-ZERO-MEMORY-HANDOFF（已完成部分） | 零記憶接手測試 ⑨-A／⑨-B 皆 PASS 附限制，PR #1185 merged。 |
| ISSUE1138-COMPLETED（已完成部分） | Issue #1138 授權範圍內工作已合併：#1139、#1141、#1142、#1146。 |
| ISSUE1138-TESTS-ONLY-BATCH-1114（已完成部分） | tests-only 三守衛（Evidence 矩陣、UI2 禁第二 AI、real viewport CI）在 main，Digest v1 schema 未動。 |
| ISSUE1110-T2-CONN-DIAG（已完成部分） | 🗂資料→🔌連線診斷最小施工（diag.py 契約、connection_diag_service.py、ui2 data 區塊）已在 main，依 #1110 方案 A′。 |
| DEC178-AGENT-LOAD-VERIFY（已完成部分） | DEC178-AGENT-LOAD-VERIFY 已結案（見 2479 主條）。 |
| P1R-WF-FOLD-LABEL（已完成部分） | W3 摺疊標籤已裁示：DEC-117 Q3=A（📊）、DEC-121 Q3=A（🎯）各自維持；持有頁隨 DEC-122／R7 重畫，不另沿此題。 |
| Data Health 批 A／批 1'-餘項 | 已併入或已結案：主條 DH-ADL-PROXY、DH-EXPORT-LABEL-READING 已涵蓋，本列僅轉述（Git 與 DECISIONS 為過程出處） |
| RC-VISIBILITY-揭露線框 | 已併入或已結案：同義務已在 RC-VISIBILITY（揭露沿用天數／最舊有效資料日、須先附線框送 UI Decision Gate）（Git 與 DECISIONS 為過程出處） |
| UIA-01-餘項 | 已併入或已結案：UIA-FU-4／UIA-FU-1 已承接；另 BP-DR-19 已裁示 Q5=A（索引列），「待 BP-DR-19」措辭過時（Git 與 DECISIONS 為過程出處） |
| VN1-Q2-餘項 | 已併入或已結案：與 B2-FU-1（正式網站驗收、驗不過退回 A）同義務（Git 與 DECISIONS 為過程出處） |
| DEC092-STRATEGY-CLASS-寫入面 | 已併入或已結案：與 DEC092-STRATEGY-CLASS-WRITE-GOVERNANCE（GATE）、AB4R-HI5-NOTICE 同義務（Git 與 DECISIONS 為過程出處） |
| NUI2-PREVIEW | 已併入或已結案：與 NUI2-PREVIEW-APP-MANUAL（Manual Action Gate 通知客戶）同義務（Git 與 DECISIONS 為過程出處） |
| NUI2-PREVIEW-MOBILE-MEASURE | 已併入或已結案：真機／真資料量測已由 NUI2-ACC-REAL-DEVICE、NUI2-VIEWPORT-FAKE-ONLY 承接（Git 與 DECISIONS 為過程出處） |
| NUI2-PREVIEW-DEV-SURFACE | 已併入或已結案：原列已記 query_params 於 1.59.2／1.56.0 AppTest 與真瀏覽器皆實測可用（P1 完成補記），不再 NV（Git 與 DECISIONS 為過程出處） |
| NUI2-MARKET-ORDER-B | 已併入或已結案：#1107 Cloud 驗收 PARTIAL 由 UI2-1107-ACCEPTANCE-LEDGER 承接（另 #1107 已 2026-11-28 整併入 #1199 M7 關閉）（Git 與 DECISIONS 為過程出處） |
| ISSUE1138-DUAL-LINE-RESULT | 已併入或已結案：#1139 同 head CI／QA 未記與限制 c 已由 ISSUE1138-TESTS-ONLY-BATCH-1114 涵蓋（Git 與 DECISIONS 為過程出處） |
| I1144-UI2-PREGATE | 已併入或已結案：主條 I1144-WIRING-GATE／DEC176-GATE-SHEET-CUSTOMER；且「DG-* 全 HOLD」過時（DG-PIT=B＋X、DG-LIC=A 僅取證、DG-COV=B 僅母體已裁，DG-SCOPE 未裁）（Git 與 DECISIONS 為過程出處） |
| DEC176-INDEP-REVERIFY-DONE | 已併入或已結案：DEC175-UI2-DATA-DUAL 同義務；DEC174-B1-INDEP-QA 已在索引列為完成（Git 與 DECISIONS 為過程出處） |
| DEC178-PUSH-CI-C56AFD45 | 已併入或已結案：run 43350471209 實查 completed／success（head c56afd45，push）；#1178 已 merged（Git 與 DECISIONS 為過程出處） |
| ISSUE1138-COMPLETED | 已併入或已結案：與 ISSUE1138-TESTS-ONLY-BATCH-1114 重複；且引用的 ISSUE-RECORD-GAPS-1114 在新檔無列（懸空）（Git 與 DECISIONS 為過程出處） |
| DEC192-C2-QA-NV | 已併入或已結案：#1214 非作者 QA PASS_WITH_NOTES、merge commit fc86c6fd main CI success；tests-only，無 Cloud 義務（Git 與 DECISIONS 為過程出處） |
| UIX-MKT-UPDATE-LABEL | 已併入或已結案：與 UIM-UPDATE-BUTTON-WORDING 同一共用 form 字樣問題（兩列自稱同源）（Git 與 DECISIONS 為過程出處） |
| DEC174-GG1-MARGIN-WORD-GUARD | 已併入或已結案：#1213（merged，1fe95b4d）已將 MARGIN_SOURCE_TEXT 改中性文案，且 tests/test_margin_fact_service.py 已有 banned「全市場」守衛，main 實測無「全市場」（Git 與 DECISIONS 為過程出處） |
| DEC178-QB2-DAILY-WATCHLIST-MAIN-UNTESTED | 已併入或已結案：已結案（PR #1351 merged，main 0f1eedf4；push_daily／watchlist main() 契約測試）（Git 與 DECISIONS 為過程出處） |
| PR #1544 | DH-ATTRS-SILENT-DEFAULT A1：`_FINMIND_META` 改 thread-local＋每次載入 clear；head fd777643，main 2e961d35；O1 c7536643062（QA-1544-O2）PASS；多緒競態仍 NV。 |
| PR #1550 | DG-357-DIV-FIELD 證據測試（strict xfail，不改 src）；head 1874c9ff，main 9278998e；修法仍待欄位證據＋原金融 Gate（見 DH-357-DIV-FIELD）。 |
| PR #1557 | 治理取代批（Blueprint 入口句／§36.8 驗收句／AC 未定句；指紋變更）；head 37dd6a23，main 7602dbc4；D1 非作者驗收（#1557 留言 c7543108434 HOLD 後更正）。 |
| PR #1558 | XV-M3-S1：`fetch_industry_category`／`fetch_bps_from_finmind`／`fetch_bps` 抓取失敗不入快取＋180 秒退避；head 0417abc6，main 3ea15aee；O1 c7544721026 PASS。 |
| PR #1560 | §36.3 九類用途與三層讀量＋承重 Spec 兩處取代＋標題／§30 補正；head b87b505d，main e7e2dd63；D1 驗收。 |
| PR #1562 | BACKLOG／HANDOFF 取代式回寫（#1558–#1561）；head 9969a8c9，main fb876377；D1 內容 PASS。 |
| PR #1563 | XV-M3-S2：`get_quarterly_data` 抓取失敗不入快取（TTL_3DAY）＋退避；head 3cb6ee66，main cccd779e；O1 PASS（AI2 轉述 c7547238982）。 |
| PR #1565 | BACKLOG XV-M3-NITS 登記＋治理批（§36.13(1)(3)、§36.8、SPEC.md、READ_FIRST、R7 §10 L76 等）；head 9980338a，main 5a597579；D1 內容 PASS（AI2 轉述）。 |
| PR #1578 | SHOWN_FOLDS 展開不觸發 rerun 測試；main dbeddc66。 |
| PR #1581 | DG-LIC 公開資料稽核事實（`DEC179-DPE3-TERMS-CONFIRM`／`I1144-LIC-THREE-QUESTIONS`）＋`ISSUE1199-SLIM` 終值；main 0cacfdcc。 |
| PR #1582 | 靜默殘留三處原位取代（§16.3／§21.1／DEC-069 括號）＋§4 Audit 請示句＋§36.6 階段順序＋§36.3 錨點更正；main bd4416fb。 |
| PR #1583 | R7 測試強度：aiohttp 納入 `AI_SDKS` 載入偵測（只改測試）；main 002dc4e4。 |
| PR #1584 | XV：財報部分失敗旗標接上 consumer（MCP stock_health／compute_one_stock_trend）；main e2297617。 |
| PR #1585 | BACKLOG 觸控實測／財報旗標缺口／完成索引＋HANDOFF 檢查點改 LIVE 導航；main 777a843d。 |
| PR #1586 | ONEBRAIN DELTA 加 2026-12-09 R7 讀法（append-only）；main 9fd32d66。 |
| PR #1587 | 08 守衛：舊句 Legacy 邊界（不再要求存在）＋歷史原件完整性（只改測試）；main b05ade22。 |
| PR #1588 | #1199 舊留言第二輪逐字封存 742 則（瘦身前保全）；main c170e838。 |
| PR #1589 | BACKLOG 觸控下限／完成索引 #1582–#1588／HANDOFF 第3欄 GPT 逐字句；main 97a169d2。 |
| PR #1590 | test(ui2-browser)：R7 觸控目標驗收 WCAG 2.2 SC 2.5.8（24×24／間距例外）雙寬雙版＋負控；main 246abafc。 |
| PR #1591 | AUD-C17：`mops_bulk_fetcher._find_col` 先精確後子字串（不重抓快照）；main 6e051fb2。 |
| PR #1592 | BACKLOG 同步（T17／AUD-C17／消費者稽核排除／SLIM／索引）；main 83152d40。 |
| PR #1593 | DH-CALIB-CRON：校準腳本 health 全 None 時 Fail Loud；main 1be8d40e。；NIT：`walk_forward_validate` 的 tl-is-None 分支無測試（D1） |
| PR #1594 | push_holdings 極端風險兩腿新鮮度基準日注入台北今日；main bf632f34。 |
| PR #1595 | AUD-C24 寫狀態鎖失敗清 .tmp／AUD-C25 回滾不包裝 BaseException＋報告 isinstance（含同類 `_restore_file`）；main 51303c2e。 |
| PR #1596 | export_db：macro_tw_pmi 月頻新鮮度基準日注入台北今日；main 5fcc3beb。 |
| PR #1597 | §36.14 瘦身門檻 2,000／近 500＋引用遷移解析句；§36.13(3) 問題升級改指管理公版第2點；main a507466b。 |
| PR #1598 | BACKLOG 索引 #1592–#1596／DONE 三列／12 項消費者稽核排除／SLIM 第四輪；main 155d0d4e。 |
| PR #1599 | DEC-226 補客戶逐字句 c7209828557、DEC-007 補客戶逐字句 c7439171240（瘦身前保全）；main cda34bfc。 |
| PR #1600 | 現行規範出處留言有效內容整合（L864／L917／L918／§36.13／L923／L1005）；main 74b1901a。 |
| PR #1601 | BACKLOG PR-B（SLIM 第五／六輪、AUD-C26／C27 NV、索引 #1597／#1598、KEEP 三則落點）；main 61a33c54。 |
| PR #1602 | test+fix：AB4R-SHEET-SAFETY-ENTRIES 補入口守衛／DH-C2A2-PAYLOAD-SURROGATE 預檢 encode（失敗時點）；main 977092b3。；NIT：`analysis_summary`／`timestamp` 不在預檢範圍（既有）、寫入入口閉包斷言無獨立負控 |
| PR #1603 | BACKLOG 稽核結果原位改寫＋索引 #1599–#1601；main 28af83d1。 |
| PR #1604 | DEC-143／144／145「落盤 #1034／合併前未生效」過期字樣依更正慣例更正（原文不改）；main 1fd68f83。；#1033 於 2026-11-07T07:37:28Z 合併，#1030／#1034 未合併關閉 |
| PR #1605 | PROJECT_RULES：Yahoo EOD 夏冬令／VIX 來源改正／不擴權補放寬守衛／§3 適用範圍；main 3c11ab60。 |
| PR #1606 | Mapping §1.1 finmind_inst:Foreign 斷點補齊（DEC174-N2-FOREIGN-DOC）；main b6c42152。；Mapping §1.1 改述 `:Foreign` 兩時期＋`:Foreign_Investor` 一時期（首筆 date 2026-10-12 讀 parquet 實測），各時期成分仍為 docstring 轉述未重抄＝NV |
| PR #1607 | test：OB-DEMO-QA-RESIDUAL-S1-S6 demo 測試缺口＋sheet 守衛寫入入口歸類負控；main 4805516e。 |
| PR #1608 | test：FUI-RECESSION-LOGIT-GUARD＋FUI-ADHOC-ISOLATION-GUARDS（tests-only）；main aaab645f。；O1 SHOULD 已由 #1623（0d10851f）與 #1638（22475dba）收；子字串誤判 NIT 依 AI2 明裁不放寬；未採詞表動詞＝AI2 12/10 明裁不收（§39），恢復條件＝UI2 出現該類動詞之新寫入入口時同 PR 補詞 |
| PR #1609 | test(ui2)：NUI2-W11-RANGE-NOT-RISKCAP 持有頁「建議持股水位（市場端）」卡字樣逐字守衛；main 9ae93812。 |
| PR #1610 | docs：AUD-C23 risk_cap.v2 現況補記（ARCHITECTURE／SPEC）；main 9b5f2ff9。 |
| PR #1611 | test：NUI2-VF-HARNESS S-C viewport 覆蓋矩陣守衛（tests-only）；main e14b8795。 |
| PR #1612 | docs：NUI2-DOCS-SUPERSEDE-DRAWER-SERIES 抽屜五份規格檔頭加歷史規格註記；main 69b82821。 |
| PR #1613 | test：NUI2-VF-HARNESS S-A 320px 窄視窗量測；main c2ea87ba。 |
| PR #1614 | fix(station)：F 路徑 VIX 有限壞值（≤0／>100）回 None；main 400ea582。 |
| PR #1615 | test：NUI2-VF-HARNESS S-B Real 狀態夾具×五頁×三視窗；main 24fad5eb。 |
| PR #1616 | fix(fin-health)：DH-FIN-HEALTH-CF S1 查無科目不當 0；main 4f3ae610。 |
| PR #1618 | test(guard)：G-A AI 外送點封閉清單 AST 守衛＋G-B prompt 私欄 sentinel 守衛；main 933776c2。 |
| PR #1619 | docs(gov)：DEC-243 雙專案治理裁示登錄＋HANDOFF 指針；main 826c6d97。 |
| PR #1620 | test(guard)：G-C Gemini 直連端點字串所在檔案封閉清單守衛；main 36d8e971。 |
| PR #1621 | docs(sync)：BACKLOG 批 PR-4（DONE 翻轉／原位補足／新列）；main fcda8073。 |
| PR #1623 | tests(ui2)：Ad-hoc 隔離守衛詞表補 O1 缺口寫入動詞；main 0d10851f。 |
| PR #1625 | test(ui2)：W11 宣稱同義句加嚴（O1 #1609）；main e55b3934。 |
| PR #1627 | test(fin-health)：DH-FIN-HEALTH-CF S1 補釘 prev_period 五欄＋_v_opt 非有限值說明；main 7da905eb。 |
| PR #1635 | chore(deps)：移除未使用的 google-generativeai（DEP-UNUSED-GENAI）；main 9f556044。 |
| PR #1628 | test(ohlcv)：超大整數壞值測試與 pandas 版本無關＋整條 finmind_get 鏈守衛（OHLCV-BADVAL-PANDAS-CLASSIFY 之測試面）；main 92de7082。 |
| PR #1624 | feat(ui2)：🗂 資料與設定「各項明細」原生多選狀態篩選（R7 §2「完整可篩選健康明細」；AI2 R1 派工，零新字串）；main 4585c313。 |
| PR #1630 | fix(privacy)：A1-Q1 持股推播／週報不再外送私資料至 Gemini（fail-closed）；main e48066e2；live 行為＝LIVE-VERIFY-1630-1650。 |
| PR #1636 | fix(Q11)：同檔重複持股列偵測＋降級（不丟列、不雙算）；main a1d460d4。 |
| PR #1642 | test(ui2)：Digest 獨立性守衛加嚴（動態匯入／PEP 562 barrel）；main 23389134。 |
| PR #1644 | feat(c17)：Q13 AUD-C17 離線隔離名單（manifest＋純函式＋守衛）；main f7b67248；AUD-C17 本體仍 OPEN／HOLD 不變。 |
| PR #1649 | feat(mcp)：MCP-CONTRACT-ASOF——對外輸出契約揭露（fetched_at／data_as_of／period／sources、periods_behind、bear_filter 揭露、非法 factor fail-loud、forward_test status、error 去敏）；main aa5181fb；`as_of` 語意不變。 |
| PR #1650 | fix(security)：公開 Actions 日誌遮罩持股／觀察清單成員（A-6）；main fc13d012；歷史日誌處置＝PRIV-ACTIONS-LOG，live 生效＝LIVE-VERIFY-1630-1650。 |
| PR #1626 | docs(gov)：0.3／36.6／36.14／38.7／40·§2.1／39.3、DEC-243～246、舊 UI 停用僅取數／NAS 技術參考、股票 Cloud 入口＝app_ui2.py；main 447cc25b＝治理指紋。 |
| PR #1638 | test(ui2)：隔離守衛追補寫入動詞＋易撞字動詞左邊界（#1623 追補）；main 22475dba。 |
| PR #1639 | docs(sync)：BACKLOG 批 PR-5（DONE 翻轉／GPT Q1–Q12 裁定原位反映／新列／索引）；main 2d5aae36（c7585143394）。 |
| PR #1640 | feat(vix)：Q6 Phase 0＋2 vix_canonical L0＋R 路徑壞值→無資料；main 45eaa30c（c7585228863）。 |
| PR #1646 | test(guard)：外部 host／權利 HOLD consumer 封閉清單（A-6，僅 tests）；main 21781614（G1 c7583901937）。 |
| PR #1647 | fix(fin-health)：S2 R-2 必要模組缺漏→整體 N/A＋R-1 權益查無≠0＋Q3 特徵化；main 6faec030；正式切換＝Q17／Q15(a)（本人）。 |
| PR #1648 | feat(onebrain)：行動截斷追溯＋接續游標（Q12 G-2；純函式、零 production caller）；main cfcc65eb（c7584964531）。 |
| PR #1651 | fix(ui2)：查一檔結果卡移除第二個研究解釋占位（R7 §2 頁底單一 OneBrain 槽｜Q20）；main 0b3c9f33（c7585527106）。 |
| PR #1652 | test：barrel monkeypatch raising=False 汙染修正＋AST 守衛；main 0be99729（G1 c7581587233）。 |
| PR #1653 | fix(etf)：DH-SITCA-READHTML pandas 3 read_html 字串失效＋後綴完全比對＋元大端點斷路器；main ebec186f（D1 c7581826666）；live 命中＝NV（見 DH-SITCA-READHTML 列）。 |
| PR #1655 | feat(station)：Q6 VIX Phase 1 F 路徑委派 vix_canonical；main d4655da5（D1 c7585537451）。 |
| PR #1656 | docs(sync)：BACKLOG 批 PR-6＋R7 文件一致性（同根因，取代式）；main 0c757fb6。 |
| PR #1657 | feat(onebrain)：證據限制側車 candidate（Q12 G-1；純函式、零 production caller）；main 6fa98b4d。 |
| PR #1658 | feat(onebrain)：AB1B 候選 B station_stamp_from_rows（L3 純函式、零 caller；FAMILY_FILES +1）；main f3b40844。 |
| PR #1507 | test(r7)：#1412 導覽顯示名逐字斷言＋#1425 點擊前零 OneBrain／AI 呼叫 runtime 測試（R7-IMPL-TESTS-B；檔 `tests/test_ui2_r7_nav_names_and_zero_onebrain_runtime.py`，覆蓋與限制見 `R7-IMPL-UNVERIFIED`，不含桌機 OneBrain 頁底＝`NUI2-ONEBRAIN-DESKTOP-FOOTER`）；main a34d380b。原型瀏覽器測試（`tests/test_nui2_target_lookup_prototype.py` 第 191 行 `importorskip("playwright.sync_api")` 與 `_v2`）因 fast lane 不裝 Playwright 而 SKIPPED、CI 任一 lane 皆不執行；處置＝維持現狀（原型為 DEC-203／DEC-204 隔離離線視覺原型，非產品路徑，不納入 lane；原型升為產品時須重評）；重跑：`python -m pytest tests/test_nui2_target_lookup_prototype.py tests/test_nui2_target_lookup_prototype_v2.py -rs`（有 Chromium 時 23 passed）。 |
| BL-L2118 | fetch_margin_balance 實際備援鏈（FinMind→MI_MARGN→HiStock→Goodinfo→Yahoo→鉅亨）與憲法 §2.1 舊寫法不一致已結（以碼為準）：PROJECT_RULES 40·§2.1「TW 融資餘額」改指 fetch_margin_balance 本體、不重抄鏈；見 DATACONTRACT-MARGIN-CHAIN-ORDER。 |
| I1144-LIC-THREE-QUESTIONS | 已併入 DEC179-DPE3-TERMS-CONFIRM（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 DEC179-DPE3-TERMS-CONFIRM 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L2808 | 已併入 DGPIT-LAYERED-GAPS（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 DGPIT-LAYERED-GAPS 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| DEC176-GATE-SHEET-CUSTOMER | 已併入 I1144-WIRING-GATE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 I1144-WIRING-GATE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L566 | 已併入 UIM-REMOVAL-GATE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 UIM-REMOVAL-GATE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| XV-OLDUI-AI-CARD-HOLD | 已併入 UIM-REMOVAL-GATE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 UIM-REMOVAL-GATE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| P5-CHIP-KIND-NAMES | 已併入 UIM-REMOVAL-GATE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 UIM-REMOVAL-GATE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L3285 | 已併入 DH-ADL-PROXY（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 DH-ADL-PROXY 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| A11Y-F2 | 已併入 R7-MOBILE-TOUCH-TARGET（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 R7-MOBILE-TOUCH-TARGET 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L835 | 已併入 VN1-MT-LEGACY-GAP（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 VN1-MT-LEGACY-GAP 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| P1R-STAGE-D-CARRYOVER | 已併入 UIM-INVENTORY（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 UIM-INVENTORY 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| DATA-FWDTEST-PIT-BACKFILL | 已併入 NUI2-PIT-1038-BLOCK（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 NUI2-PIT-1038-BLOCK 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| NUI2-PLAN1007-METADATA-NO-L3 | 已併入 NUI2-DATA-HEALTH-FIELD-GAPS（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 NUI2-DATA-HEALTH-FIELD-GAPS 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L3289 | 已併入 BL-L3310（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 BL-L3310 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| VN1-STORE-PROD | 已併入 VN1-PG-FIRST（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 VN1-PG-FIRST 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| NUI2-LINE-SECOND-BRAIN | 已併入 NUI2-LINE-UI-ACTION-CONVERGENCE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 NUI2-LINE-UI-ACTION-CONVERGENCE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| NUI2-NAV-SAFE-AREA | 已併入 NUI2-ACC-REAL-DEVICE（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 NUI2-ACC-REAL-DEVICE 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| BL-L1585 | 已併入 NUI2-TESTS-PENDING-UI-CORRECTION（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 NUI2-TESTS-PENDING-UI-CORRECTION 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| NAV1-DEFAULT-MISSING-CAPABILITIES | 已併入 UIM-INVENTORY（索引）：義務原文（含 Gate／owner／恢復條件）已原樣搬入 UIM-INVENTORY 列，不改語意（AI2 2026-12-11 去重裁示；O1 delta 條件性 PASS＝c7610194560）。 |
| P1R-P5-WF-SCREEN-COND | 已結案：Q38＝GPT c7581270667 採 (i)，選股條件預設收合（精確指標 DEC-130 (b)），保留可操作展開、已選條件必要摘要與返回篩選，手機無橫向捲動；A1 現碼無差額。 |

### 舊 ID → 現行承接（DECISIONS 實引）

| 舊 ID | 現行承接 |
|---|---|
| CV1-HX-01 | 原列自標歷史／僅歷史：10-12 指示轉述非逐字，已被 10-13 版覆蓋 |
| CV1-RC-03 | 未結列 `CV1-RC-03` |
| DEC174-CI-UI2BROWSER-EXIT127 | I1144-CI-ENV-MAINT（無故障不動） |
| NAV1-TARGET-LEAF-SELECTOR | PR #968 merged；main 程式碼 git grep render_target_leaf_selector／NAV4_TARGET_LEAF_KEY 0 命中 |
| P1R-P4-RISK-TILE-FORM | DEC-117 Q6=A 已裁示，實作隨 P1R-PHASE4-MARKET 完成 |
| T5 | tests/test_ui2_real_feed.py 已改斷言無 Preview 控制 expander |
| T9 | tests/test_ui2_batch2.py 已改為只守 data-ui2-q 錨點順序 |
| AB2A-RULE-TEXT-FAITHFUL-RELAY | AB1-ACTION-TEXT-RULE-BINDING（AB-2a逐字轉述無法把關）＋AB2B-INTERFACE-NOTES（忠實轉述殘留風險）；皆在 |
| CV1-HX-02 | 列自述「僅歷史」；stash@{0} 禁令現存於 PROJECT_RULES.md（DEC-019） |
| CV1-RC-04 | `LEGACY-UI-FROZEN-RESIDUALS` |
| DH-JINGQI-STALE-SESSION | DH-REFRESH-STALE（明載舊 jingqi_info／li_latest 殘留；原列亦指併批 2 DH-REFRESH-STALE） |
| GOV-DEC084-REDUNDANT-STOP-2026-10-29 | 已矯正：DEC-106（DECISIONS.md）＋PROJECT_RULES.md 第18節18.1；列自述無施工、持續遵守 |
| P1R-P4-GATE-A5-PAGE-HEIGHT | DEC-119 題2=A：桌機2.02×登記為已知輕微偏差（原列自述closed） |
| QB-SIX-VS-NINE-AMBIGUITY | 原列自述「資訊，非重問，不猜、不處置」之標題歧義備忘；無義務 |
| T6 | tests/test_ui2_batch3.py test_main_risk_is_not_interleaved_by_expanders_in_the_real_page 已存在（原列自述已改名） |
| CV1-HX-03 | 原列自標歷史／僅歷史：`86aa6f01` 單一 PR 風險評級，非 repo 層 Decision，無義務 |
| DEC175-CI-UI2BROWSER-EXIT127-RECUR | I1144-CI-ENV-MAINT（「Fast/Slow 與 exit127 觀察併此條」）＋DEC176-CI-FASTSLOW-BARE-PIP；#1171 merged 2a1623e8 |
| DH-TAB-MACRO-LOG-COUNT | 原列自述：只影響 stdout log、不影響投資輸出／畫面，已接受、可 WONTFIX；舊 UI 凍結（DEC-019） |
| T12 | NUI2-DOC-LEGACY-TESTS-LABEL（Legacy 測試標示；原列為 KEEP 無新義務） |
| T7 | 原列為測試改動清單 KEEP 列；test_f4_nothing_but_title… 仍在 tests/test_ui2_batch3.py，開發面已落地（DEC-128／130） |
| UIM-HERO-MAX-ITEMS-SSOT | `LEGACY-UI-FROZEN-RESIDUALS` |
| CV1-HX-04 | 純歷史佐證：技術提案已被 PROJECT_RULES §1.A 第3點涵蓋（原列自述「僅歷史」） |
| GOV-CHATTER-2026-10-29 | 治理缺陷歷史紀錄；規則本文在 PROJECT_RULES 第3節 Hard Output Gate（DEC-104／第35節索引），無待辦義務 |
| T13 | tests/test_ui2_batch3.py 等已改 query_params ui2_dev=1 驅動；DEC-128／DEC-130（索引 NUI2-PREVIEW-DEV-SURFACE） |
| T8 | 未結列 `T8` |
| UIM-LAYOUT-DEVIATIONS | `LEGACY-UI-FROZEN-RESIDUALS` |
| UIM-REGIME-WORDING | DEC-105 2A 客戶已裁示維持現狀（市場位階五態＋「市場位階，不是台股趨勢」，不得映射偏多／中性／偏空） |
| XV-ASOF-FOLD-GAPS | `LEGACY-UI-FROZEN-RESIDUALS` |
| R7-RETURN-KEYS-1438-BROWSER | #1438 四把保留鍵瀏覽器往返測試已合併：PR #1508（main 92f6c74a），O1 PASS；瀏覽器端未覆蓋項見 `R7-RETURN-KEYS-1426`。 |
| AC-MC-DEFAULT-FEED-STALE | AC §6 與 MC L104 已就地取代為現行正文並併 ARCHITECTURE_GATE／UI_EXECUTION_SPEC／CUTOVER_GAP_MATRIX／AUDIT_ACCEPTANCE_CHECKLIST／MOBILE_DRAWER_UNIFIED_BUILD_SPEC 同批更新：PR #1517（main 0dfdbeaa）；非作者 QA PASS＝O1 #1517 留言 c7520840732（head e2a70b31）；首輪 c7519343270 為 CONDITIONAL（3 MUST 已於 R2 清除）。範圍＝文件落盤與非作者文件驗收，**不是程式／產品驗收**。 |
| UI2-TEST-ORDER-DEP-6 | 測試順序相依已修：PR #1522（main b0ee5e88）。**根因（P1 RCA）**：`tests/test_a_likely_private_unknown.py::_install` 對 PEP 562 惰性套件 `src.data.etf` 做 `monkeypatch.setattr`，monkeypatch 把惰性屬性當時的值記錄成假函式，teardown 寫回而污染後續測試；第二源 `test_batch_z48` 同機制。**修法**：`_install` 在 patch 前暫關模組 `__getattr__`（try/finally 還原），使 monkeypatch 記錄「原本不存在」、teardown 走 delattr；新增回歸測試 `test_install_teardown_restores_lazy_etf_package_attrs`；僅動 1 個測試檔（+36／−0），無 `src`、無改斷言、無 skip、無守衛放寬。**驗證（D1 非作者 QA PASS，#1522 留言 c7523301141，head 299e4bdc，0 MUST）**：**主證據**＝G1 全量子集 `-k "ui2 or c3 or nav1 or p3 or optin or archive or ia"`（`-m "not ui2_browser"`）在 base 見 6 failed（G1 c7518502475 起）→ #1522 後 D1 自跑 head＝14553 passed／0 failed；輔證（D1 自跑）base f4677a10 `python -m pytest tests/test_a_etf_diag_three_fixes.py tests/test_etf_price_basis_invariant.py -p no:cacheprovider -q -o addopts=--strict-markers`＝4 failed／43 passed、PR head＝47 passed——**O1 於乾淨 py3.11 venv（f4677a10）自跑該配對＝47 passed、未重現 4 failed（O1 c7523714257），屬環境相依，NV**；D1 自做 2 個突變皆紅。D1 SHOULD（未處理）：`_lazy is None` 分支 finally 不移除暫設 `_no_lazy`，目前不可達（`src/data/etf/__init__.py:7` 有 `__getattr__`）。**main 後驗 CI 待回報**（本列不稱 main 已綠）。範圍＝測試順序相依修正，**不是**產品／投資語意驗收。 |
| LIGHT-EMPTY-SLOT-CONTRAST | 明亮模式空槽灰底對比守衛已合併：PR #1523（main c3ccafa4）。D1 非作者 QA 同 head 2c22dd63 PASS（#1523 留言 c7524857563，0 MUST）。**實渲染（FACT；AI2 非作者重跑，#1523 留言 c7524842164，原始 JSON 於 c7524864445）**：Streamlit 1.56.0／1.59.2 × Real／FAKE=1 × 390／1440，持有頁空槽 2／2，WCAG 對比 5.806、6.745、7.392、11.991，最低 5.806（≥4.5）；原列「4.628／4.938」為 D1 估值（INFERENCE），已由實渲染實測（最低 5.806）取代為證據。D1 揭露：該重跑為「採信非作者結果」，D1 本人未重跑（環境權限擋下，未繞過）。守衛自 css 實讀、合成公式獨立重算一致、突變（alpha／opacity／規則改名／變數改壞）全紅（D1 R1／R2）；僅動 tests 1 檔（+105），`src` 0 改動。**仍為 NV**：市場頁 `primary_slot` 在產品 Real 入口出現空槽時的渲染（Real 入口離線量到 0 個，僅 FAKE 夾具有量測）；手機實機；Cloud。banner／chip 灰底不在本件範圍，屬 NIT（依 #1523 本文）。範圍＝對比守衛與離線實渲染，**不是**產品或投資語意驗收。 |
| MACROMICRO-WORDING-GUARD-TABEDU | MacroMicro 字樣守衛納入 `tab_edu` 已合併：PR #1525（main 457b0080）。G1 非作者 QA 同 head 9ceb7f9a PASS（#1525 留言 c7525037278，0 MUST、2 NIT）。守衛範圍＝`tab_edu._US_MACRO_FALLBACK_TEXT` 的值守衛（`test_tab_edu_fallback_constant_has_no_source_name`）＋#1518 改過的 9 個非測試檔的 AST 字串常數掃描（`git grep -n "_WORDING_FILES" -- tests/test_w_macromicro_failclosed.py`；含 JoinedStr 內常數，僅排除各 Module／FunctionDef／ClassDef 首條 docstring）。G1 自跑：4 檔合跑 185 passed；對 `tab_edu`、`section_mid`、`health_inspector`、`macro_core` 的真實突變皆轉紅；同一 AST 掃描跑全樹 `src／shared／scripts` 為 0 命中。僅動 `tests/test_w_macromicro_failclosed.py`（+62），`src`／sha 還原鏈 0 改動。G1 兩個 NIT 未做，改記為 OPEN `MACROMICRO-WORDING-GUARD-SCOPE`（P3，owner B1）。範圍＝字樣回流守衛，不涉 RIGHTS-PUSH-MACROMICRO 權利狀態（仍 HOLD）。 |
| R7-PALETTE-586A82-REPLACE | 客戶已核准（#1199 c7514147633、DEC-239）R7 明亮模式次文字及未知灰採 #586A82 取代 #64748B（暗色與其他色票不變）：PR #1513（main 2d658797，`git log --oneline -1 2d658797`）已合併，R7 色票權威表與 DECISIONS 已取代落盤；程式 `src/ui2/shell/css.py` 已用 #586A82（`grep -n "586A82" src/ui2/shell/css.py`）。實算對比（FACT，WCAG 相對亮度）：#586A82 對 #F5F7FA＝5.15:1、對 #FFFFFF＝5.53:1；舊值 #64748B 對 #F5F7FA＝4.43:1（<4.5:1）。守衛＝#1516（main c7c21b7a）。殘留說明：`docs/vnext/NEWUI2_R6_NAV_THEME_TEXT_WIREFRAME_2026-12-06.md` 第 137／145／149／184 行仍列 #64748B 為核准當時值（AC §14 核准錨點檔，不改，依 DEC-239 換讀；重跑 `git grep -n "64748B" -- docs`）。 |
| GOV-REF-36-6-7 | 承接 #1450 保留的 PROJECT_RULES 36.6／36.7 單句引用已結案：W-GOV 各 PR #1468／#1469／#1470／#1493／#1502 皆已合併（`gh api repos/linchen-20200325/my-stock-dashboard/pulls/<n> --jq '.merged_at,.merge_commit_sha'`）；main 7f693c7d 的 36.6「五線動態平行」、36.7「資源參考」節號未變（`git show 7f693c7d:PROJECT_RULES.md \| grep -n "^### 36\.[67]"`），引用維持有效。36.6 對 READY／ACTIVE／WAIT／HOLD 的定義是轉引 #1199 c7477857810 ②（`git show 7f693c7d:PROJECT_RULES.md \| sed -n 905,915p`）；36.7 為資源參考，未見 OPEN／GATE 狀態詞定義（NV：OPEN／GATE 的定義出處未於本列查證）；本檔只引用，不另定義。 |
| R7-S10-COPY-SLICE-A | R7-S10-COPY 片 A（22 鍵：原因碼 R2 R3 R7 R8 R9 R10 R11 R12 R13 R20 R21 R33 R34 R35 R36 R39 R41 R42 R57 R58＋標籤 L5 L11）已合併：PR #1530（main bf66e9b9）；逐字比對對象 GPT c7479834491（原件抽出 30 鍵與對照表標 GPT 取代 30 鍵 30／30 一致）；非作者 PASS：G1 c7528019486、D1 c7528857644；AI2 重跑 #1530 c7527991079（甲 69／乙 8／丙 0）。僅動 `src/services/ui2/four_axis_vm.py`（+22／−22），未翻 draft 旗標。範圍＝字串替換，**不是**產品或畫面驗收（四軸無 production 呼叫端）。片 B（當時 8 鍵；後續已由 #1559／#1561 部分落地）、空狀態、四句與逐字鎖的未鎖範圍現況見未結列 R7-S10-COPY。 |
| R7-S10-COPY-LOCK | R7-S10-COPY 69 鍵（22＋47）逐字鎖已合併：PR #1532（main 9e45783b）；新增 `tests/test_r7_s10_copy_lock.py`（5 passed）；非作者 G1 PASS（#1532 留言 c7529082015，0 MUST／0 SHOULD／2 NIT；G1 6 個突變全轉紅）。另改 `src/compute/health/four_axis_data_health.py:47` 行尾註解一行（常數值與程式未動）。範圍＝逐字鎖，**不是**產品或畫面驗收（四軸無 production 呼叫端）；片 B 當時 8 鍵未鎖（現況見未結列 R7-S10-COPY）。 突變編號對照（編號不同組，勿對號）：#1532 本文 M1 L5 `應取得項目數` 改回 `分母`、M2 原稿鍵加空格、M3 排除清單多一鍵、M4 排除清單少一鍵、M5 LABEL_TEXT 新增一鍵；G1 c7529082015 為 M1 22 鍵 `used_not_bool` 改舊字、M2 47 鍵 `stale` 改字、M4 排除多一鍵、M5 排除少一鍵、M6 測試端期望值改舊字、M7 VM 新增鍵（M3 未做成）。出處：#1533 O1 留言 c7529974134。 |
| DH-LI-OI-COERCE | 外資期貨／TXO PCR 段遇 NaN 不再拋例外或傳 NaN：PR #1537 已合併（main 4395ab9d），採裁定 B（沿用修前觸發語意，視窗內任一值缺即整窗走 TAIFEX 備援並跳過快取）；QA O1 c7530664474（自標 QA-1537-O3）、D1 c7530592424 PASS。殘餘見 DH-LI-OI-FALLBACK-A、DH-LI-OI-NITS。舊列全文見 `git show 0b05286c:docs/BACKLOG.md` 第 59 行。 |
| NUI2-TWII-CORRUPT-AS-MISSING | 客戶核方案 A（DEC-241）已合併：PR #1536（main 0b05286c）；壞檔／缺欄／結構錯誤→紅、缺檔／合法空表→灰；QA c7532106025（自標 QA-1536-O4）PASS，全套 1 failed／56823 passed（環境因素）。全 NaN close 歸類見 NUI2-TWII-ALLNAN-CLOSE。舊列全文（含裁示前 FACT／方案紀錄）見 `git show 0b05286c:docs/BACKLOG.md` 第 100 行。 |
| XV-M3 | 「❌ 查無資料」不再當確定性負結果快取 1h：PR #1543 已合併（main 156420fc）；FinMind 確定失敗（402／例外）不入快取、真空表（200＋空）仍快取，回傳值與文案不變；非作者 D1 QA PASS（#1543 留言 c7534747911，0 MUST／2 NIT；QA-1543-D）。殘餘見 XV-M3-NITS。舊列全文見 `git show 156420fc:docs/BACKLOG.md` 第 77 行。 |
| DH-RS-PREP-DROPNA | `_prep_close` dropna 清理筆數 log 與殘餘已全數合併：PR #1551（main fa8c7f86；300 檔各清 1 筆只印彙總 1 行，回傳不變，differential 90 組 0 diff；O1 c7538351521 PASS）、PR #1554（main 501e3d6c；rs 彙總 `drops[k]` 改累加、`forward_test`／`cross_quarter_trends` 的 dropna 補清理筆數 log；O1 c7538963600 PASS）、PR #1555（main 33fe1470；`forward_test.benchmark_returns_from_close` 丟 NaT 索引列，修前 NaT 列被當現價致報酬 -0.8 對 1.0，DEC-008 可證 bug；O1 c7539536780 PASS）。NV：真實 Yahoo 序列是否出現 NaT 未驗。舊列全文見 `git show fa8c7f86:docs/BACKLOG.md` 第 64 行。 |
| R7-THEME-DARK-FIRSTPAINT-FLASH | DONE。#1515（fe7dcb4）修首繪；M8 判準＝暗色連結序列不含 LIGHT_BG、新增色階 ⊆ {DARK_BG}、rerun 不新增色階（`tests/test_ui2_drawer_browser.py::_bg_violations`，含修前序列負控）；main 33fe1470 ui2-browser 雙 lane success。未涵蓋：明亮預設用戶 config.toml base=dark 首繪（`THEME-CONFIG-BASE-DARK-FIRSTPAINT`，GATE）；本機實機重跑 NV。舊列全文見 `git show 33fe1470:docs/BACKLOG.md` 第 293 行。 |
| TEST-ORDER-POLLUTION-D3M1B | DONE。全量順序下 `test_d3_m1b_proxy_not_scored` 10 項失敗（單檔 67 passed）之污染源（barrel 轉發名稱 patch）已修：PR #1673（exact head 9e88ea43，squash main 8840946b；test-only，src 零變更；O1 QA c7594507703／c7596961991 PASS；CI 5/5 success，AI2 收尾 c7597715937）；新增守衛 `tests/test_barrel_patch_no_pollution.py`。 |
| NUI2-NAV-A11Y-AUDIT | DONE（AI2 結案；證據＝工作池 c7568940926 段【NUI2-NAV-A11Y-AUDIT 結案證據（A1 19:55Z 實測原文，AI2 轉錄）】）。實測 2026-12-10，main 5add3d78，Chromium headless 390×844，入口 app_ui2.py（streamlit 1.59.2）：`.st-key-ui2_nav` 內 div[data-testid=stRadioGroup][role=radiogroup][aria-label=導覽][aria-orientation=horizontal]；五個 input[type=radio]，當前頁（📊 市場）checked=true、其餘 false；label[data-testid=stRadioOption] 當前頁 data-selected=true；input 無 aria-current／aria-checked 屬性（狀態由原生 checked 暴露給 AT）。焦點環 `src/ui2/shell/css.py:122` `.st-key-ui2_nav [role="radiogroup"]>label:has(input:focus-visible){outline:2px solid currentColor;outline-offset:-2px}`＋stMain focus-visible（css.py 末段）。螢幕閱讀器實機未驗（沿 NUI2-VIEWPORT-NON-CHROMIUM-UNVERIFIED，NV）。結論：依 R6-UI-S1（禁 JS、保留原生 radiogroup）以「checked 語意等價、無 aria-current」結案，不改碼。 |
