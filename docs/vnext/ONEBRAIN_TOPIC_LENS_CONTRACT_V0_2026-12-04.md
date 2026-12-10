# OneBrain 最小 Topic Lens Contract（候選 v0）＋首個大盤 Lens 接線方案（2026-12-04）

> **地位**：**候選 v0**，⛔ 不是 Active Contract override、⛔ 不是 DEC、⛔ 不解除任何 Gate。
> **依據**：產品總管裁示 [#1199 留言 7392188277](https://github.com/linchen-20200325/my-stock-dashboard/issues/1199#issuecomment-7392188277) R-3
> （核准 A：最小 Topic Lens Contract 候選，直接引用 Active Contract／ADR-OB-001 與既有 Rules／Risk Cap／System Action，
> 不造第二判定；與首個大盤 Lens 可執行接線方案同時收斂；已授權範圍可做隔離驗證）。
> **保留 Gate（本文件一個都不解除）**：正式接線、Copy、Stage F／production caller、M6、I1144、Stage G（OneBrain 槽）。
> **驗證狀態**：本文件與 `src/services/ui2/market_lens.py` 的結論為**作者自跑，未經第二組驗證**（CLAUDE.md §-2 規則 6）。
> **證據契約指標**：OneBrain 證據契約（狀態碼、版本、四時間、有效期限、失效連動）唯一正文＝`docs/vnext/ONEBRAIN_EVIDENCE_COVERAGE_SCHEMA_CANDIDATE_2026-11-06.md`；本檔只留 Topic Lens 候選，不複寫該契約。

---

## 1. 與既有文件的關係（只引用，不複述）

| 既有文件 | 本契約如何對齊 |
|---|---|
| `NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §7 | Stage G 前 OneBrain 槽固定 `⬜ 尚未提供` → Lens **不上畫面**；OneBrain 讀完整 Decision Digest → Lens 是 Digest 之下的**解釋投影**，不是第二資料源。OneBrain 不得創造 canonical data／重算規則／覆寫 System Action 或 Risk Cap → 本契約 §3 全數繼承。 |
| `ONEBRAIN_ARCHITECTURE_DECISION_2026-10-31.md`（ADR-OB-001） | 單一大腦；`ai_qa_service` 不升格 → Lens **零 AI**、零 provider、零 shadow import。 |
| `UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md` 第六章／第八章 | Level 0–2 定義、四 Lens、支持／反證／短中長期／缺口、首屏 ≤3 句 <100 字（舊稿；現行已由 R7 §6 與 AC §7 取代：頁底槽，項數／句數僅為候選、非硬限，字數未定）、每句可追溯 evidence-id→fact→rule/source/as_of/status、cache miss 只准非 AI 規則式摘要或「無法判定」。 |
| `UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md` L40／L94 與 `NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md` §7（現行對帳：各投資頁頁底單一全寬 OneBrain 槽；先核心結論，條件／反證／來源按需；任務 C） | 本文件即任務 C「Topic Lens Contract」的最小候選；摘要項數／句數為 R7 §6 候選、字數未定，badge 預算仍待原設計 Gate。舊 `UI2_ONEBRAIN_V1_0_ACTIVE_PRESENTATION_CONTRACT_DELTA_2026-11-24.md`（OneBrain 首屏列）只作歷史出處，不是現行依賴。 |
| `P01_JUDGEMENT_TIER_DEC_DRAFT_2026-11-23.md` §3A（#1275 Draft） | Level 1 對映尚未生效 → Lens v0 **不產生 Level 1**。 |

## 2. 共通輸出形態（四 Lens 同一結構；實作＝`market_lens.MarketLens`）

| 欄位 | 內容 | 規則 |
|---|---|---|
| `level` | 0 或 2 | Level 1 待 #1275 DEC Gate（`LEVEL_1_HOLD`，建構即拒收） |
| `status_text` | Level 2＝`ok`；Level 0＝既有 L0 字樣（`shared/ui2_contract/text.py` 的 `TEXT_*`） | ⛔ 新造狀態字樣 |
| `headline` | 頁底單一全寬 OneBrain 槽的核心觀察（現行對帳見上列；摘要項數／句數為 R7 §6 候選、非硬限，字數未定，保留原有更嚴格的適用 Copy）；舊「首屏 1～3 句、合計 <100 字」只作歷史出處 | Lens 內部實作上限（`market_lens.py` 的 `HEADLINE_MAX_SENTENCES`／`HEADLINE_MAX_CHARS`）僅供隔離驗證，非已生效驗收 |
| `support`／`counter` | 支持證據／反證句 | Level 0 兩者皆空（禁止投資結論） |
| `gaps` | 缺口句（反證、Risk Cap、短中長期、資料日、新鮮度…） | 照實寫，⛔ 省略、⛔ 寫成中性 |
| `evidence` | `LensEvidence(evidence_id, fact, rule, source, as_of, status)` | 每一句的 `evidence_ids` 必須全部存在於此 |
| `actions` | 恆空 | Single Action Authority＝`src/services/system_action_aggregator.py`（Lens 只解釋） |
| `lens_def_version` | `market_lens.v0` | 日後快取失效鍵的 `topic id/lens_def_version` 維度（快取本身不授權施工） |

## 3. 共通禁止事項（違反＝建構即 `ValueError`，見 `validate_market_lens`）

1. **不造第二判定**：只轉述既有確定性函式的結果；⛔ 重算、平均、取最差、補值、新門檻。
2. **反證不得取自 Risk Cap**（規格 第八章）：`counter` 句若引用 Risk Cap 證據 → raise。
3. **無證據＝「⬜ 無法判定」**：⛔ 0／中性／安全／無需調整／可加碼（`SAFE_READINGS`）。
4. **Level 0 不得出現方向詞**（`REGIME_LABEL` 的多頭／震盪／轉守／空頭）。
5. **連接詞**：沿 `shared/market_conclusion.py::FORBIDDEN_CONNECTORS`（只准並列）。
6. **Risk Cap 字樣**：⛔ 使用 L0 `shared/market_conclusion.py::RISK_CAP_PENDING_TEXT`（客戶逐字 DEC-081 Q2-2，含「Gate」，
   會被 `tests/test_ui2_p1_human_text.py::ENGINEERING_VOCAB` 擋；L0 原句不改）。Lens 內一律 `風險上限：⬜ 無法判定`，畫面字樣列 §7 Copy 差額。
7. **零 AI／零網路／零 I/O**：Lens 在 `src/services/ui2/`（G2 純度照掃）；⛔ import `shared.onebrain_provider`／`src.services.onebrain_shadow`／digest 家族。
8. Lens 字樣是**內部字樣**；任何上畫面須先過 Active Contract Copy Gate。

## 4. 四 Lens：輸入白名單與狀態

| Lens | 輸入白名單（只收既有確定性結果） | v0 狀態 | HOLD 精確解除條件 |
|---|---|---|---|
| **📊 大盤** | `RealFeedSnapshot.regime`／`regime_error`（＝`allocation_service.get_macro_regime(strict=True, require_valid_risk_cap=True)` 經 `shared/regime_arbiter.py::arbitrate_regime`；與 📊／🎯 畫面同一個 `RegimeFact`）＋呼叫端選填 `regime_as_of`／`regime_is_stale`（現行恆 None） | **可執行（隔離）**：`src/services/ui2/market_lens.py::build_market_lens` | 上畫面：§5 步驟 3–5 各自 Gate |
| 🏭 產業前瞻 | 無：Digest `industry` 段恆 `NOT_DEFINED`（`src/services/decision_digest_builder.py` 組裝） | **HOLD** | 客戶核准一條**正式產業規則**（含版本）且 Digest `industry` 由 `NOT_DEFINED` 轉為有值 |
| 💼 持股健檢 | 將來：`src/compute/etf/dividend_station.py::action_branch`、`src/compute/scoring/unified_verdict.py::assess_unified`、`system_action_aggregator`，經 `src/services/onebrain_holdings_adapter.py::HoldingsReadSnapshot` | **HOLD** | 真持股讀取（Sheet／OAuth）HOLD 解除＋adapter 取得第一個核准 caller（目前零 caller） |
| ⚖️ 反方風險 | 將來：`shared/allocation_decision.py::AllocationDecision.conflicts`、`shared/regime_arbiter.py` 的 `SOURCE_DEFENSE_*` 分支、`unified_verdict` 背離加註 | **HOLD** | 上列任一進入 UI2 snapshot（目前 `RegimeFact` 不含 conflicts，欄位被 `tests/test_ui2_real_feed.py` 釘死）＝新增事實欄位，須走 Real Feed mapping Gate；**⛔ 由 Risk Cap 推反證永不構成解除條件** |

## 5. 首個大盤 Lens 可執行接線方案

**Level 判定（已實作）**

| 輸入 | Level | `status_text` | 首屏 |
|---|---|---|---|
| `regime=None`（讀取失敗） | 0 | `🔴 來源目前不可用` | 位階＋「原因：市場位階暫時無法讀取」 |
| `source=unloaded` | 0 | `⬜ 尚未載入` | 位階＋`REGIME_SEE_WHY`（既有句） |
| `source=unevaluated:breadth_unavailable` | 0 | `⬜ 未評估／資料不足` | 同上 |
| 已載入，缺資料日或新鮮度≠明確未過期 | 0 | `⬜ 無法判定` | 位階值只留證據、⛔ 進句子；缺口列資料日／新鮮度 |
| 已載入＋合法 ISO 資料日＋`regime_is_stale is False` | 2 | `ok` | 「市場位階：〈既有字〉（資料日 …）」＋「反方證據、風險上限：⬜ 無法判定」 |

> 現行位階契約**沒有 as_of**、位階也**沒有 freshness 規則** ⇒ 所有現行輸入恆為 Level 0（誠實，不冒充 Lens 交付）。
> 「缺資料日即 Level 0」是 AI 總管內部判準（規格 第六章 Level 2 須揭露日期來源），可推翻。

**接線步驟（每步各自 Gate；本次只做到步驟 2）**

1. ✅ 事實來源：沿用 `real_feed` 既有的單次 `get_macro_regime` 呼叫（零新 I/O、零新 caller、`ALLOWED_CALLERS` 不動）。
2. ✅ L3 純函式 `build_market_lens(snap)`＋隔離測試 `tests/test_ui2_market_lens.py`（零 production caller，由測試鎖定）。
3. ⏸ 位階資料日／新鮮度：在 `get_macro_regime` 契約與 `RegimeFact` 加欄位＝**新資料定義（Stop Gate）**＋Real Feed mapping Gate。
4. ⏸ 投影上畫面：`real_canonical._market()` 的 `conclusion`（M6）或 OneBrain 槽（Stage G）改吃 Lens → M6／Stage G／Copy Gate。
5. ⏸ Digest 對齊：Lens 改讀 Decision Digest `market` 段 → Stage F production caller Gate（`tests/test_decision_digest_invariants_guard.py::ALLOWED_CALLERS`）＋I1144。

## 6. 守衛缺口（只登記，本次不施工）

| ID（候選） | 缺口 |
|---|---|
| LENS-GUARD-C1 | Digest 不變性 C1 只掃 5 檔；Lens 若日後改吃 Digest，須納入其掃描範圍 |
| LENS-GUARD-AGG | `system_action_aggregator` 無「全 repo 零 consumer」守衛；Lens 恆空 `actions` 目前只靠 Lens 自身不變量 |
| LENS-GUARD-2ND-AI | 第二 AI 守衛只掃 UI2 四範圍；Lens 若移出 `src/services/ui2/` 即失去覆蓋 |
| LENS-GUARD-CALLER | `market_lens` 零 production caller 目前由 `tests/test_ui2_market_lens.py::test_lens_has_no_production_caller` 單檔守；正式接線時須同步更新並附核准依據 |

## 7. 精確最小差額（已裁定；只列這三項，不再全量盤點）

> 2026-12-05 已裁定：總管AI2 依客戶 AUTONOMY-V1（#1199 c7416316255）照原推薦裁定，問題 ID `STK-1312-D123`，紀錄 #1199 c7416880198。
> 原標題「需客戶裁示」改為「已裁定」是裁定落地，不是漏刪；D1–D3 的推薦與理由原文未動。I1144 Gate 本身未解除。

| # | 問題（業務語言） | 總管推薦 | 理由 | 裁定 |
|---|---|---|---|---|
| D1（M6） | 📊「今日結論」可否從 `⬜ 尚未提供` 改為**規則式句**（＝本 Lens 的首屏句；位階缺時誠實寫「尚未載入／無法判定」）？ | **暫不改**，待位階有資料日（§5 步驟 3）再一起開 | 現況 Preview 位階恆尚未載入，改了畫面只會多一句「無法判定」，對客戶無新資訊 | 照推薦：暫不改 |
| D2（Copy） | UI2 上的「風險上限」子句用哪個字樣？舊 UI 逐字句含工程詞，不能上 UI2 | 採既有 `⬜ 無法判定`（`TEXT_RISK_CAP_UNDETERMINABLE`），L0 舊句不動 | 不新造字樣；舊 UI 客戶核准句保持原處 | 照推薦：沿用 `⬜ 無法判定` |
| D3（I1144） | Digest A2 授權（I1144）是否涵蓋「OneBrain Lens 讀 Digest market 段」？ | **不涵蓋**，Lens 讀 Digest 時另案過 Stage F | I1144 範圍明列僅 `_market_section` 白名單驗證，未授權新 caller | 照推薦：不涵蓋，另走 Stage F |

## 8. 未驗事項

- §4 四 Lens 白名單、§6 守衛缺口為唯讀稽核結論（總管抽驗），**未經第二組獨立窮舉**。
- Level 2 路徑只以合成 `regime_as_of`／`regime_is_stale` 在測試中觸發；production 無此輸入（設計如此）。
- 字數以 Python `len()` 計（含全形符號與 emoji 各計 1）；正式口徑待 Copy／設計 Gate。
