# DEC-084 補充規範｜Model × Effort 最低足夠配置

> 性質：`PROJECT_RULES.md` 第 18 節（DEC-084）的規範性補充；**停手／切換／回報格式／預設配置的唯一本文＝第 18 節**，本檔只規範「各類工作該判成哪一級 Model × Effort」。
> 原則：**選擇能可靠完成「下一完整工作階段」的最低足夠模型＋最低足夠投入程度；不得固定預設某一模型或某一投入程度。**
> 模型版本：**不得在治理規則寫死版本號**；模型名稱只寫家族名（Haiku／Sonnet／Opus／Fable），以客戶當下介面實際可選的對應最新版本為準。

## 1. Model × Effort 判斷規則

每個完整工作階段（完整 Batch）開始前，依 Rule 1～8 判斷；Rule 9 處理途中變更。預設配置、能力足夠時續行、能力不足時停手與固定回報格式，依第 18 節（18.1～18.3）。

### Rule 1｜機械性工作 → Effort Low

本批主要工作屬下列任一類：GitHub 狀態確認；讀取 SSOT；HANDOFF／BACKLOG／DECISIONS 機械同步；改字、格式修正；小型文件修正；commit／PR 收尾；已有明確答案的純落盤；不需重新解釋規格的 targeted docs tests。

→ **Effort Low**；模型取能可靠完成的最低足夠者。不得因文件很多、repo 很大、PR 很長就自動升級模型。目前配置高於所需時依 18.1：只建議降級、不停工。

### Rule 2｜低風險且規格明確的小修 → Low

工作需少量理解或修改，且同時符合：規格已明確；不涉及跨模組架構；不涉及資安裁示；不涉及資料契約；不涉及投資核心語意；錯誤影響範圍小且可逆。例：一般文件整理、簡單 bug、低風險測試修正、小型 UI 文案／排版、明確規格的小修改。

→ **Effort Low**；Low 明顯不足才升 **Medium**。

### Rule 3｜一般開發工作 → Sonnet + Medium

一般 UI／UX 實作、一般 coding、單模組 bug、tests、一般 wiring、一般 service／repository 接線、已有清楚規格的中等複雜實作。Sonnet 是一般開發工作的主要模型。

### Rule 4｜OAuth／Google Sheet／跨模組不得因關鍵字直接升 Opus

若同時符合：規格已明確；主要是實作或 wiring；不需重新裁示 credential／token／scope／callback；不涉及新的資料契約；不涉及不可逆操作；不涉及重大資安取捨 → **先 Sonnet + Medium**。不得只因工作名稱含 OAuth、Google Sheet、API、跨模組、architecture 就直接使用 Opus。

### Rule 5｜只有高風險推理才升 Opus

出現以下任一情況才使用 Opus：OAuth scope／callback／credential storage／token persistence 的資安決策；新的資料契約或資料身分規則；多模組重大架構取捨；correctness 難以局部驗證；高風險 migration；權限與敏感資料處理；既有 SSOT 出現真正語意衝突；Sonnet 已嘗試但無法可靠完成。

- 屬上述工作、但仍可逆且範圍受控 → **Opus + Medium**。
- 涉及投資核心語意、Risk Cap、PIT、重大 data contract、不可逆操作、高風險 production architecture，或錯誤可能造成重大資料／決策影響 → **Opus + High**。

### Rule 6｜Fable 不是日常模型

僅在 Opus 明顯不足、極端複雜問題、大型 red-team、多份 SSOT／治理規則發生重大衝突、需最高能力才能可靠收斂時才可建議 → **Fable，或介面中明確更高能力的模型 + High／更高**。不得作為一般開發、OAuth、文件、GitHub、UI 或一般架構工作的預設。

### Rule 7｜Effort 一律使用最低足夠值，且與 Model 分開判斷

1. 能用 Low 安全完成 → Low；
2. Low 不足、需要一般推理 → Medium；
3. Medium 不足，且屬高風險／複雜 correctness → High；
4. 不得因模型較強就自動把 Effort 一起拉高。

### Rule 8｜每個完整 Batch 開始前執行一次，由低往高判斷

依序自問，不得從最高模型往下降：這是機械性工作嗎（Rule 1）？目前預設配置（18.1）能安全完成嗎？若不能，Sonnet + Medium 是否足夠？是否真的存在必須 Opus 才能處理的高風險推理？是否真的達到 Fable 等級？

成本由低到高的升級順序：Haiku + Low → Haiku + Medium → Sonnet + Medium → Opus + Medium → Opus + High → Fable／更高；只有前一級無法安全完成時才往下一級，不得為了「比較保險」無理由使用更高模型。

### Rule 9｜工作途中只有「性質改變」才重判

僅在下列情況重新判斷：工作從文件同步變成實作；從一般 wiring 變成資安決策；從局部 bug 變成跨模組架構；從一般資料處理變成資料契約／投資核心語意；或原模型已證實不足。CI 等待、push、merge、PR 更新、測試排隊**不算**性質改變。重評時點與停手方式依 18.1／18.2。

### Rule 10｜正確性是底線

省 token／使用量不得造成：錯誤投資語意；錯誤資料契約；資安風險；Missing 被當成 0／False／safe；未驗證資訊被當成已確認；自動 fallback 到錯誤資料源；不可逆操作缺少 Stop Gate。最低成本配置無法可靠避免以上風險時，必須升級。

**一句執行原則**：每批以能可靠完成的最低足夠配置判斷；只有工作本身證明需要更高能力時才升級；升級→僅受影響角色／任務於安全停點停手；降級／高於所需→只建議、不停手（18.1）。

## 2. 與既有治理的關係

- 第 17 節 Minimum Sufficient Effort／Test Scope 續有效；本檔不降低 Risk Cap、投資語意、PIT、資料有效性等高風險工作的 QA 要求。
- DEC-014：客戶回覆「改好了」後直接繼續，不重新摘要、不重問、不重做。
- 與 DEC-073／DEC-059／DEC-061 的關係與停手方向，依第 18.4 節。
- 本檔不構成任何產品功能、投資語意或資料層修改授權。

## 3. 客戶裁示來源

客戶 2026-10-25 依 Anthropic 官方定價資料收斂省量策略：Sonnet 當主要開發模型；OAuth／Google Sheet／一般跨模組先 Sonnet＋Medium；Opus 只處理真正高風險／高推理工作；Fable 原則上不用，除非 Opus 明顯不足；Effort 一律採最低足夠值。切換停手方向與預設配置以 #1199 c7469103078 核准者為準（見第 18 節）。
