"""個股「研究證據」的 session-only 契約（L0；純離線、frozen、無 I/O、無時鐘、無 streamlit、不 import src.*；R23.70～R23.73 施工基準）。

⛔ 只定義**資料形狀與不變量**：本檔不計算任何指標、不判斷好壞、不給評分或操作建議、不含路徑／檔名／原始 CSV／rows／原始成交量。
   它是 `StockResearchFacts`（L2 確定性技術事實）加上來源／口徑／新鮮度／缺值原因的「可被消費」封裝。
   **不是** Digest v1（`shared/decision_digest*.py` 欄位集與 `SCHEMA_VERSION` 一字不動）、不是 `LocalLookupResponse` 的欄位、不是 UI。
   唯一消費者是測試與 L3 adapter（`src/services/stock_research_evidence_adapter.py`）。

═══ 狀態語意：只用既有契約，不新增任何列舉值 ═══
- 項目 `status` 只用既有 `FieldState`：OK／STALE（有值態＝`VALUE_BEARING_STATES`；STALE＝有值但過期，須揭露）、MISSING（缺值，必帶原因）、
  NOT_EVALUATED（尚未評估；只在整份新鮮度未判定時出現）。UNAVAILABLE 不接受（facts 不會產生）。**status 與 value 分開表達**：
  有值態 value 必非 None；其餘態 value 必為 None（missing ≠ 0）。
- `freshness` 三態**對映既有成員**（不新增）：fresh＝`FieldState.OK`、stale＝`FieldState.STALE`、
  undeterminable＝`JudgementState.UNDETERMINABLE`（models.py 既有：「已進入判定流程，但必要輸入不足／不可得 → 無正式結果」）。
  由 `staleness_days` 決定且必須一致：None ⇔ undeterminable（**不得當 fresh**）；已知天數用既有 `shared.staleness.STALE_DAYS_DAILY`（=7，SSOT，
  不另設門檻）：≤7 ⇒ fresh、>7 ⇒ stale。L0 不計算時鐘；天數由呼叫端傳入（已扣週末與假日）。
  * fresh ⇒ 有值項一律 OK（不得有 STALE）；stale ⇒ 有值項一律 STALE（**STALE ≠ fresh**，不得有 OK）；
  * undeterminable ⇒ **不得有任何有值項**（未知新鮮度的值不能標 OK，也不能無根據地稱 STALE）；原本會有值的項改為 NOT_EVALUATED。

═══ 項目集合（固定、各一次、依此順序；缺值也要列出）═══
`ITEM_KEYS`＝close／ma_5／ma_20／ma_60／ma_120／ma_240／rsi14／volume_ratio5／bias20_pct／support_20d／resistance_20d／overextension_level／overheated
——皆為 `StockResearchFacts` 現有欄位（facts 沒有的 key 不建）。值型別依 key 固定：數值 float（有限；**真 0.0 合法**）、
overextension_level＝str（限 `OVEREXTENSION_LEVELS`）、overheated＝bool（**False ≠ None**）。單位表 `ITEM_UNITS`。
證據層另有 `support_resistance_bars`（facts 實際採用的根數，5～20）；任一支撐／壓力有值時必須有該欄。
**不納入**：原始 `volume_shares`、路徑、檔名、原始列。

═══ 缺值原因（無證據即 unknown；不得捏造、不得從格式字串或限制句反解）═══
`insufficient_bars`（有結構性證據：facts.bar_count 小於該指標的最少根數）、`no_variation`、`unrepresentable`、`unknown`、`not_evaluated`（NOT_EVALUATED 專用）。
狀態↔原因固定：MISSING→{insufficient_bars, no_variation, unrepresentable, unknown}；NOT_EVALUATED→{not_evaluated}；有值態不得帶原因。
（`no_variation`／`unrepresentable` 由持有該證據的呼叫端使用；本層只驗「屬固定集合且與狀態相容」，不驗其真偽。）

═══ 來源、口徑、取得時間 ═══
- `source_label` 只能是**受控已知來源標記**（字串字面值集合；不接受自由文字／路徑／檔名）：`SOURCE_LABEL_FINMIND_STOCK_PRICE`（離線候選，**不構成來源權利授權**）、
  `SOURCE_LABEL_TWSE_DAILY_11549`（TWSE 開放資料 11549 上市單日；顯名字串，**不構成已驗證／即時宣稱**）、`SOURCE_LABEL_LOCAL_IMPORT`（本機語意保留）與
  `SOURCE_LABEL_LOCAL_TWSE_DAILY_11549`（#1199 R23.123 總管具名核准的「使用者提交的 11549 本機檔」專用來源顯示值；**使用者提交是取得方式，不是價格口徑的使用者聲明**，
  故其核准組合為 declared＝False／verified＝False／`unverified`；「官方下載路徑未驗證」已寫入顯示值）。與 `src/data/stock` 既有常數逐字相等由測試斷言（L0 不得 import src.*；
  新增的本機 11549 顯示值為 L0 自有 SSOT，測試只鎖定逐字值與 ≤`SOURCE_MAX_LEN` 的長度，不要求 src 端同名常數）。
- `fetched_at`：aware `datetime` 或 None；**None＝抓取時間未知**，不得以 `as_of` 或匯入時間代替；本機匯入來源恆為 None。
- `source_user_declared is True ⇒ price_basis_verified is False`（使用者聲明口徑不可同時視為系統已驗證）；`price_basis_verified` ⇔ `price_basis=='unadjusted'`；
  `source_user_declared` ⇔ `price_basis=='unadjusted_declared'`；`price_basis=='unverified'` ⇔ declared＝False 且 verified＝False。本機匯入來源恆為 declared＝True，
  API 來源恆為 declared＝False。口徑不可升格。
- `limitations`：只可含 facts 的固定句／固定格式句、既核准文案 `TEXT_LIMIT_UNADJUSTED`、與固定 session-only 字樣
  （`LIMITATION_SESSION_ONLY`，與 facts 的 `LIMITATION_EVIDENCE_NOT_PERSISTED` 逐字相同、**只出現一次**；R23.78 已核准其離線契約語意，目前無 UI 顯示）；
  聲明口徑必含「由使用者聲明…系統未驗證」句；`unverified` 口徑必含中性句 `LIMITATION_BASIS_UNVERIFIED`（R23.78 已核准）且**任何限制句不得含「聲明」「使用者」字樣**；
  已驗證口徑不得含任何未驗證句；皆不得含把口徑寫成事實的句子（未驗證時）。

═══ 來源／口徑一致性與核准組合（MF-1／R23.78）═══
口徑種類（`price_basis`）三值：`unadjusted`（系統已驗證）⇔ `price_basis_verified`；`unadjusted_declared`（**使用者聲明**）⇔ `source_user_declared`；
`unverified`（**非使用者聲明、系統亦未驗證**；facts 的 `PRICE_BASIS_UNVERIFIED`）⇔ declared=False 且 verified=False。矛盾一律 fail closed
（例：FinMind 來源配「由使用者聲明」口徑＝MF-1 矛盾組合，必拒）。
目前**核准的（來源, declared, verified, price_basis）組合只有五個**（`APPROVED_SOURCE_BASIS_COMBOS`）：本機匯入（True, False, `unadjusted_declared`）、
FinMind 離線候選（False, False, `unverified`）、TWSE 11549 上市單日（False, False, `unverified`）、**本機 11549 使用者提交檔**（False, False, `unverified`；R23.123）、
**本機 FinMind 帳號取得**（False, False, `unverified`；R23.136）。
本機 11549 兩條固定限制句（`LIMITATION_LOCAL_11549_SINGLE_BAR`／`LIMITATION_LOCAL_11549_VOLUME_UNIT`）屬封閉集合 `LOCAL_11549_LIMITATIONS`：
**僅該來源可含**（其他來源一律拒），且「僅單日一根」句只可在 `bar_count==1` 時出現（不得把多根說成一根）；兩句皆不含「聲明」「使用者」。
**本機 FinMind 帳號取得**（#1199 R23.136 總管核准；`SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT`）：第五個核准組合（False／False／`unverified`；非使用者聲明、系統亦未驗證、
**不構成來源權利授權**），與舊標籤 `SOURCE_LABEL_FINMIND_STOCK_PRICE`（離線候選）並存、兩者皆保留。其專用量單位限制句
（`LIMITATION_FINMIND_VOLUME_UNIT`；封閉集合 `FINMIND_LOCAL_LIMITATIONS`）**僅該新來源可含**（舊 FinMind 標籤與其他來源一律拒）；句中不含「聲明」「使用者」。**任何 verified=True 的組合一律拒絕**：證據層沒有欄位可證明
「為何已驗證」，而 facts 的 `basis_verified` 預設為 True（漏傳風險）。受控標籤只鏡像 `src/data/stock` 既有常數（逐字，測試比對；不寫自由字串）。
TWSE 來源的 `fetched_at` 由呼叫端傳入（aware datetime 或 None＝未知，**不得以 as_of／today 推定**；與資料日完全分離），與 FinMind 同規則。
不符核准組合時固定訊息 `MSG_SOURCE_BASIS_NOT_APPROVED`。

═══ 負的 staleness_days（SF-1／R23.78）═══
`shared.staleness.staleness_days` 明載「資料比預期新（罕見）」時**可為負**，來源原值如實保留（A 的本機查詢 service `_assemble` 視為 fresh）。
**證據層不把負值當 fresh、也不強制成 0**：由 L3 adapter 把來源原值的負值映成 `freshness=undeterminable`、`staleness_days=None`（日期晚於 today 不得 fresh）；
本層記錄欄位自身仍拒絕負值（欄位語意是「已落後幾天」；保留來源原值的呼叫端須先映射）。**不改舊本機／全站門檻**。

═══ 合理性（SF-2；僅用既有範圍，不發明門檻）═══
有值時：close>0、ma_*>0、support_20d>0、resistance_20d>0（facts 驗證 open/high/low/close 皆 >0，故 MA 與支撐壓力必為正；
facts 另把四捨五入成 0.0 的正值改 None）、rsi14∈[0,100]、volume_ratio5≥0、support_20d≤resistance_20d、overheated＝（等級≠「正常」）
（`assess_price_overextension`：level 由訊號數決定，overheated＝訊號數≥1，故 True 與「正常」互斥）。
等級與 overheated 在 facts 永遠**成對**（同一分支同時賦值）：**單邊有值＝不完整→固定拒絕**（不推定另一值、不假正常）。
**未加**：bias20_pct 範圍（無界）、bar_count 與日期跨度（日K有休市日，無證據不造門檻）。

═══ Fail Loud ═══
`__post_init__` 一律以固定訊息 raise（TypeError／ValueError），**不回顯任何輸入內容**。

═══ facts → item 映射（L3 adapter 實作；本檔只驗形狀）═══
| item.key | StockResearchFacts 欄位 | None 時的原因（結構性證據） |
|---|---|---|
| close | `close` | unknown |
| ma_5／20／60／120／240 | `ma[5／20／60／120／240]` | bar_count < 窗口 → insufficient_bars；否則 unknown |
| rsi14 | `rsi14` | bar_count < 15 → insufficient_bars；否則 unknown |
| volume_ratio5 | `volume_ratio5`（倍） | bar_count < 6 → insufficient_bars；否則 unknown |
| bias20_pct | `bias20_pct`（%） | bar_count < 21 → insufficient_bars；否則 unknown |
| support_20d／resistance_20d | 同名欄位 | bar_count < 5 → insufficient_bars；否則 unknown |
| overextension_level／overheated | 同名欄位 | bar_count < 21 → insufficient_bars；否則 unknown |
"""
from __future__ import annotations

import datetime as _dt
import math
import re
from dataclasses import dataclass
from typing import Literal

from shared.staleness import STALE_DAYS_DAILY
from shared.ui2_contract.local_lookup_result import TEXT_LIMIT_UNADJUSTED
from shared.ui2_contract.models import VALUE_BEARING_STATES, FieldState, JudgementState
from shared.ui2_contract.quote_view import is_valid_iso_date
from shared.ui2_contract.target_selection import SelectionStatus, parse_ticker_input

# ── 項目集合 ─────────────────────────────────────────────────────────
ITEM_KEYS: tuple[str, ...] = (
    "close", "ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "rsi14", "volume_ratio5", "bias20_pct",
    "support_20d", "resistance_20d", "overextension_level", "overheated")
KIND_FLOAT = "float"
KIND_LEVEL = "level"
KIND_FLAG = "flag"
ITEM_KINDS: dict[str, str] = {k: KIND_FLOAT for k in ITEM_KEYS}
ITEM_KINDS.update({"overextension_level": KIND_LEVEL, "overheated": KIND_FLAG})
ITEM_UNITS: dict[str, str] = {
    "close": "price", "ma_5": "price", "ma_20": "price", "ma_60": "price", "ma_120": "price", "ma_240": "price",
    "rsi14": "index", "volume_ratio5": "ratio", "bias20_pct": "pct", "support_20d": "price", "resistance_20d": "price",
    "overextension_level": "label", "overheated": "flag"}
#: 與 `stock_research_facts` 的過熱評估輸出（'正常'／'偏熱'／'過熱'；'資料不足' 在 facts 內已轉為 None）一致。
OVEREXTENSION_LEVELS: frozenset[str] = frozenset({"正常", "偏熱", "過熱"})
SR_BARS_MIN = 5
SR_BARS_MAX = 20

REASON_INSUFFICIENT_BARS = "insufficient_bars"
REASON_NO_VARIATION = "no_variation"
REASON_UNREPRESENTABLE = "unrepresentable"
REASON_UNKNOWN = "unknown"
REASON_NOT_EVALUATED = "not_evaluated"
#: 固定順序版（逐字、不可增減；測試鎖定）與集合版。
MISSING_REASONS: tuple[str, ...] = (
    REASON_INSUFFICIENT_BARS, REASON_NO_VARIATION, REASON_UNREPRESENTABLE, REASON_UNKNOWN, REASON_NOT_EVALUATED)
MISSING_REASON_SET: frozenset[str] = frozenset(MISSING_REASONS)
#: 項目狀態（只用既有 FieldState 成員）→ 允許的原因；有值態不在表內＝不得帶原因。
STATUS_REASONS: dict[FieldState, frozenset[str]] = {
    FieldState.MISSING: frozenset({REASON_INSUFFICIENT_BARS, REASON_NO_VARIATION, REASON_UNREPRESENTABLE, REASON_UNKNOWN}),
    FieldState.NOT_EVALUATED: frozenset({REASON_NOT_EVALUATED}),
}
ITEM_STATUSES: frozenset[FieldState] = frozenset({FieldState.OK, FieldState.STALE, FieldState.MISSING, FieldState.NOT_EVALUATED})
#: 整份新鮮度：fresh＝OK、stale＝STALE、undeterminable＝JudgementState.UNDETERMINABLE（既有成員，不新增）。
FRESHNESS_FRESH = FieldState.OK
FRESHNESS_STALE = FieldState.STALE
FRESHNESS_UNDETERMINABLE = JudgementState.UNDETERMINABLE
FRESHNESS_STATES: frozenset = frozenset({FRESHNESS_FRESH, FRESHNESS_STALE, FRESHNESS_UNDETERMINABLE})

# ── 來源／口徑 ────────────────────────────────────────────────────────
#: 鏡像 `src/data/stock/stock_latest_ohlcv.SOURCE_FINMIND_STOCK_PRICE`／`stock_local_ohlcv.SOURCE_LOCAL_IMPORT`（測試逐字對照）。
SOURCE_LABEL_FINMIND_STOCK_PRICE = "FinMind:TaiwanStockPrice:raw_http"
SOURCE_LABEL_LOCAL_IMPORT = "本機匯入（使用者提供檔案）"
#: 鏡像 A 的 TWSE 11549 單日解析模組之來源顯名常數（逐字；測試比對）。
SOURCE_LABEL_TWSE_DAILY_11549 = "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版"
#: #1199 R23.123 總管具名核准的來源顯示值（逐字；UI 既有「來源」前綴不重複）。使用者提交＝取得方式，非口徑聲明；≤`quote_view.SOURCE_MAX_LEN`（測試實量）。
#: 刻意**不**列入 `LOCAL_SOURCE_LABELS`（該集合隱含 declared＝True 與 fetched_at＝None 的舊本機語意）；本標籤的口徑組合為 declared＝False／unverified。
SOURCE_LABEL_LOCAL_TWSE_DAILY_11549 = "使用者提交檔｜證交所上市個股日成交資訊（資料集 11549）｜授權 OGDL 第1版｜官方下載路徑未驗證"
#: #1199 R23.136 總管核准的來源顯示值（P F7；逐字；UI 既有「來源」前綴不重複）：「您的帳號取得」＝取得方式（本機私人、使用本人 FinMind 帳號），
#: **不是**價格口徑聲明，也**不構成**第三方資料權利授權；≤`quote_view.SOURCE_MAX_LEN`（測試實量）。舊標籤 `SOURCE_LABEL_FINMIND_STOCK_PRICE` 與其組合、相等測試一併保留。
SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT = "FinMind 資料集 TaiwanStockPrice（您的帳號取得）"
SOURCE_LABELS: frozenset[str] = frozenset({SOURCE_LABEL_FINMIND_STOCK_PRICE, SOURCE_LABEL_TWSE_DAILY_11549, SOURCE_LABEL_LOCAL_IMPORT,
                                           SOURCE_LABEL_LOCAL_TWSE_DAILY_11549, SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT})
LOCAL_SOURCE_LABELS: frozenset[str] = frozenset({SOURCE_LABEL_LOCAL_IMPORT})
PRICE_BASIS_UNADJUSTED = "unadjusted"
PRICE_BASIS_UNADJUSTED_DECLARED = "unadjusted_declared"
PRICE_BASIS_UNVERIFIED = "unverified"                       # 鏡像 facts：非使用者聲明、系統亦未驗證
PRICE_BASES: frozenset[str] = frozenset({PRICE_BASIS_UNADJUSTED, PRICE_BASIS_UNADJUSTED_DECLARED, PRICE_BASIS_UNVERIFIED})
#: 核准的 (source_label, source_user_declared, price_basis_verified, price_basis) 組合（R23.78）。其餘一律拒絕；verified=True 的組合因無證據欄位一律不核准。
APPROVED_SOURCE_BASIS_COMBOS: frozenset = frozenset({
    (SOURCE_LABEL_LOCAL_IMPORT, True, False, PRICE_BASIS_UNADJUSTED_DECLARED),
    (SOURCE_LABEL_FINMIND_STOCK_PRICE, False, False, PRICE_BASIS_UNVERIFIED),
    (SOURCE_LABEL_TWSE_DAILY_11549, False, False, PRICE_BASIS_UNVERIFIED),
    (SOURCE_LABEL_LOCAL_TWSE_DAILY_11549, False, False, PRICE_BASIS_UNVERIFIED),
    (SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT, False, False, PRICE_BASIS_UNVERIFIED)})
MSG_SOURCE_BASIS_NOT_APPROVED = "口徑來源說明未核准，暫不支援"
#: 合理性範圍（SF-2；RSI 定義域與既有 §3.2 範圍表，不另設門檻）。
#: facts 驗證 open/high/low/close 皆 >0，故收盤價、各 MA、支撐、壓力有值時必為正（0.0 以下是矛盾）。
POSITIVE_KEYS: frozenset[str] = frozenset({"close", "ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "support_20d", "resistance_20d"})
RSI_MIN = 0.0
RSI_MAX = 100.0

# ── 限制句（鏡像 `stock_research_facts` 的固定句；測試逐字對照）─────────────────────────
LIMITATION_VERIFIED_UNADJUSTED = "價格為未調整原始價，除權息日前後指標可能失真。"        # 口徑「已驗證」才可出現
LIMITATION_UNVERIFIED_DECLARED = "價格口徑由使用者聲明為未調整原始價，系統未驗證。"
LIMITATION_EX_RIGHTS_DISTORTION = "除權息日前後指標可能失真。"
LIMITATION_MA_REFERENCE = "均線為參考，不等於正式台股趨勢判斷。"
#: 中性口徑句（R23.78 核准；鏡像 facts `LIMITATION_BASIS_UNVERIFIED`）：不含「聲明」「使用者」。
LIMITATION_BASIS_UNVERIFIED = "價格口徑尚未經系統驗證；除權息日前後指標可能失真。"
LIMITATION_RSI_FLAT = "RSI14 因整段收盤價完全沒有變動而無定義。"
LIMITATION_OVEREXT_NO_RSI = "過熱評估缺 RSI 項而不予判定（乖離值仍照實列出）。"
#: 固定 session-only 字樣（R23.78 核准；與 facts `LIMITATION_EVIDENCE_NOT_PERSISTED` 逐字相同；目前無 UI 顯示）。
LIMITATION_SESSION_ONLY = "此研究證據僅供本次查詢使用，不跨 session 保存。"
#: 本機 11549 使用者提交檔專用的兩條固定限制句（#1199 R23.123 逐字核准；封閉集合，僅 `SOURCE_LABEL_LOCAL_TWSE_DAILY_11549` 可含）。
LIMITATION_LOCAL_11549_SINGLE_BAR = "僅單日一根，均線等指標需更多日資料，未補 0。"
LIMITATION_LOCAL_11549_VOLUME_UNIT = "量為檔內「成交股數」欄原值，單位未經系統驗證。"
LOCAL_11549_LIMITATIONS: frozenset[str] = frozenset({LIMITATION_LOCAL_11549_SINGLE_BAR, LIMITATION_LOCAL_11549_VOLUME_UNIT})
#: 本機 FinMind 帳號取得專用的量單位限制句（#1199 R23.136 逐字核准；P F6；封閉集合，僅 `SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT` 可含）。
#: FinMind `Trading_Volume` 的單位未經驗證，故只說「原值、單位未驗證」，不寫「股」或「張」。
LIMITATION_FINMIND_VOLUME_UNIT = "量為資料來源回傳的原值，單位未經系統驗證。"
FINMIND_LOCAL_LIMITATIONS: frozenset[str] = frozenset({LIMITATION_FINMIND_VOLUME_UNIT})
#: 本機查詢 L3 依賴的名稱（與 L0 既有 `SOURCE_LABEL_LOCAL_TWSE_DAILY_11549`／兩條固定句**同一物件的別名**，不是第二份真相源）；
#: tuple 為**有序**（L3 附加順序固定：單日句在前、單位句在後）。不放寬任何集合：`LOCAL_11549_LIMITATIONS` 仍是唯一的封閉判定集合。
SOURCE_LABEL_USER_SUBMITTED_11549 = SOURCE_LABEL_LOCAL_TWSE_DAILY_11549
USER_SUBMITTED_11549_LIMITATIONS: tuple[str, ...] = (LIMITATION_LOCAL_11549_SINGLE_BAR, LIMITATION_LOCAL_11549_VOLUME_UNIT)
#: 「系統未驗證」類固定句（`price_basis_verified=False` 時至少須含其一；`True` 時一律不得出現）。
DECLARED_BASIS_SENTENCES: frozenset[str] = frozenset({LIMITATION_UNVERIFIED_DECLARED, TEXT_LIMIT_UNADJUSTED})   # 「由使用者聲明」類
UNVERIFIED_BASIS_SENTENCES: frozenset[str] = DECLARED_BASIS_SENTENCES | {LIMITATION_BASIS_UNVERIFIED}
#: 「聲明」「使用者」字樣：`unverified` 口徑的任何限制句不得含有。
DECLARED_WORDING: tuple[str, ...] = ("聲明", "使用者")
FIXED_LIMITATIONS: frozenset[str] = frozenset({
    LIMITATION_VERIFIED_UNADJUSTED, LIMITATION_UNVERIFIED_DECLARED, LIMITATION_EX_RIGHTS_DISTORTION,
    LIMITATION_MA_REFERENCE, LIMITATION_RSI_FLAT, LIMITATION_OVEREXT_NO_RSI, LIMITATION_SESSION_ONLY, TEXT_LIMIT_UNADJUSTED,
    LIMITATION_BASIS_UNVERIFIED, LIMITATION_LOCAL_11549_SINGLE_BAR, LIMITATION_LOCAL_11549_VOLUME_UNIT,
    LIMITATION_FINMIND_VOLUME_UNIT})
LIMITATION_INSUFFICIENT_PREFIX = "下列指標根數不足而無法計算："
LIMITATION_NUMERIC_PREFIX = "下列指標因數值超出可穩定計算的範圍而不予輸出："
#: facts 句內可出現的指標名稱（固定集合；僅名稱，不含數值）。
LIMITATION_INDICATOR_NAMES: frozenset[str] = frozenset({
    "MA5", "MA20", "MA60", "MA120", "MA240", "RSI14", "量比5", "乖離20與過熱評估", "支撐壓力", "收盤價", "過熱評估"})
_SR_BARS_RE = re.compile(r"支撐與壓力實際僅涵蓋 [0-9]{1,2} 根日K，少於標準 20 根。")


# ── 驗證小工具（固定訊息，不回顯輸入）──────────────────────────────────
def _is_str(x: object) -> bool:
    return isinstance(x, str)


def _is_int(x: object) -> bool:
    return isinstance(x, int) and type(x) is not bool


def _finite_float(x: object) -> bool:
    return type(x) is float and math.isfinite(x)


def _iso_date_ok(x: object) -> bool:
    return _is_str(x) and is_valid_iso_date(x)


def _aware_datetime_ok(x: object) -> bool:
    return isinstance(x, _dt.datetime) and x.tzinfo is not None and x.utcoffset() is not None


def source_basis_combination_allowed(source_label: object, source_user_declared: object, price_basis_verified: object,
                                     price_basis: object) -> bool:
    """該 (來源, 使用者聲明, 已驗證, 口徑種類) 組合是否已核准。未核准＝呼叫端須 fail closed。型別不符（含不可雜湊）一律視為未核准。"""
    if (not _is_str(source_label) or type(source_user_declared) is not bool or type(price_basis_verified) is not bool
            or not _is_str(price_basis)):
        return False
    return (source_label, source_user_declared, price_basis_verified, price_basis) in APPROVED_SOURCE_BASIS_COMBOS


def limitation_allowed(sentence: object) -> bool:
    """限制句是否為固定句或 facts 的固定格式句（指標名稱限於固定集合）。不接受自由文字。"""
    if not _is_str(sentence):
        return False
    if sentence in FIXED_LIMITATIONS or _SR_BARS_RE.fullmatch(sentence) is not None:
        return True
    for prefix in (LIMITATION_INSUFFICIENT_PREFIX, LIMITATION_NUMERIC_PREFIX):
        if sentence.startswith(prefix) and sentence.endswith("。"):
            names = sentence[len(prefix):-1].split("、")
            return bool(names) and len(set(names)) == len(names) and all(n in LIMITATION_INDICATOR_NAMES for n in names)
    return False


@dataclass(frozen=True)
class EvidenceItem:
    """一個指標項。有值態（OK／STALE）：`value` 依 key 為有限 float（真 0.0 合法）／固定等級字串／bool（False 合法）、`missing_reason` 為 None；
    其餘態：`value` 為 None、`missing_reason` 屬 `STATUS_REASONS[status]`。"""
    key: str
    value: float | str | bool | None
    status: FieldState
    missing_reason: str | None

    def __post_init__(self) -> None:
        if not _is_str(self.key):
            raise TypeError("EvidenceItem.key 必須是 str")
        if self.key not in ITEM_KINDS:
            raise ValueError("EvidenceItem.key 不在固定集合")
        if not isinstance(self.status, FieldState):
            raise TypeError("EvidenceItem.status 必須是 FieldState")
        if self.status not in ITEM_STATUSES:
            raise ValueError("EvidenceItem.status 不在允許的狀態")
        if self.missing_reason is not None and not _is_str(self.missing_reason):
            raise TypeError("EvidenceItem.missing_reason 必須是 str 或 None")
        if self.status in VALUE_BEARING_STATES:
            if self.missing_reason is not None:
                raise ValueError("EvidenceItem 有值態不得帶 missing_reason")
            kind = ITEM_KINDS[self.key]
            if self.value is None:
                raise ValueError("EvidenceItem 有值態必須帶 value")
            if kind == KIND_FLOAT:
                if type(self.value) is not float:
                    raise TypeError("EvidenceItem 數值項的 value 必須是 float")
                if not math.isfinite(self.value):
                    raise ValueError("EvidenceItem 數值項的 value 必須是有限值")
                if self.key in POSITIVE_KEYS and self.value <= 0.0:
                    raise ValueError("EvidenceItem 價格類數值必須大於 0")
                if self.key == "rsi14" and not RSI_MIN <= self.value <= RSI_MAX:
                    raise ValueError("EvidenceItem rsi14 必須介於 0 與 100")
                if self.key == "volume_ratio5" and self.value < 0.0:
                    raise ValueError("EvidenceItem volume_ratio5 不得為負")
            elif kind == KIND_FLAG:
                if type(self.value) is not bool:
                    raise TypeError("EvidenceItem 旗標項的 value 必須是 bool")
            else:
                if not _is_str(self.value):
                    raise TypeError("EvidenceItem 等級項的 value 必須是 str")
                if self.value not in OVEREXTENSION_LEVELS:
                    raise ValueError("EvidenceItem 等級項的 value 不在固定集合")
        else:
            if self.value is not None:
                raise ValueError("EvidenceItem 非有值態不得帶 value（缺值不是 0／False）")
            if self.missing_reason is None or self.missing_reason not in STATUS_REASONS.get(self.status, frozenset()):
                raise ValueError("EvidenceItem 缺值原因與狀態不符或缺少")


@dataclass(frozen=True)
class StockResearchEvidence:
    """單檔個股研究證據（session-only；唯讀；無路徑／原始資料；無評分／建議）。欄位語意見模組 docstring。"""
    symbol: str
    as_of: str
    bar_count: int
    first_date: str
    source_label: str
    fetched_at: _dt.datetime | None
    price_basis: str
    price_basis_verified: bool
    source_user_declared: bool
    freshness: FieldState | JudgementState
    staleness_days: int | None
    items: tuple[EvidenceItem, ...]
    support_resistance_bars: int | None
    limitations: tuple[str, ...]
    is_session_only: Literal[True] = True

    def __post_init__(self) -> None:
        if not _is_str(self.symbol):
            raise TypeError("StockResearchEvidence.symbol 必須是 str")
        sel = parse_ticker_input(self.symbol)
        if sel.status is not SelectionStatus.SELECTED or sel.symbol != self.symbol:
            raise ValueError("StockResearchEvidence.symbol 必須是已正規化的合法代號")
        if not _is_str(self.as_of) or not _is_str(self.first_date):
            raise TypeError("StockResearchEvidence.as_of／first_date 必須是 ISO 日期字串")
        if not _iso_date_ok(self.as_of) or not _iso_date_ok(self.first_date):
            raise ValueError("StockResearchEvidence.as_of／first_date 必須是合法 ISO 日期")
        if self.first_date > self.as_of:
            raise ValueError("StockResearchEvidence.as_of 不得早於 first_date（as_of 必須是最後一列日期）")
        if not _is_int(self.bar_count):
            raise TypeError("StockResearchEvidence.bar_count 必須是 int")
        if self.bar_count < 1:
            raise ValueError("StockResearchEvidence.bar_count 必須 ≥ 1")
        if not _is_str(self.source_label) or not _is_str(self.price_basis):
            raise TypeError("StockResearchEvidence.source_label／price_basis 必須是 str")
        if self.source_label not in SOURCE_LABELS:
            raise ValueError("StockResearchEvidence.source_label 不在受控來源集合")
        if self.fetched_at is not None:
            if not isinstance(self.fetched_at, _dt.datetime):
                raise TypeError("StockResearchEvidence.fetched_at 必須是 datetime 或 None")
            if not _aware_datetime_ok(self.fetched_at):
                raise ValueError("StockResearchEvidence.fetched_at 必須帶時區")
            if self.source_label in LOCAL_SOURCE_LABELS:
                raise ValueError("本機匯入來源的 fetched_at 必須為 None（不得以匯入時間代替）")
            try:
                limit = (self.fetched_at.astimezone(_dt.timezone.utc) + _dt.timedelta(days=1)).date().isoformat()
            except OverflowError:
                raise ValueError("StockResearchEvidence.fetched_at 超出可處理的範圍") from None
            if self.as_of > limit:
                raise ValueError("StockResearchEvidence.as_of 不得晚於取得時間")
        if type(self.price_basis_verified) is not bool or type(self.source_user_declared) is not bool:
            raise TypeError("StockResearchEvidence.price_basis_verified／source_user_declared 必須是 bool")
        if self.price_basis not in PRICE_BASES:
            raise ValueError("StockResearchEvidence.price_basis 不在固定集合")
        if (self.price_basis == PRICE_BASIS_UNADJUSTED) is not self.price_basis_verified:
            raise ValueError("price_basis 與 price_basis_verified 不一致（未驗證口徑不得升格）")
        if self.source_user_declared and self.price_basis_verified:
            raise ValueError("使用者聲明的口徑不可同時視為系統已驗證")
        if (self.price_basis == PRICE_BASIS_UNADJUSTED_DECLARED) is not self.source_user_declared:
            raise ValueError("price_basis 與 source_user_declared 不一致（聲明口徑必為使用者聲明，非聲明來源不得標為聲明）")
        if (self.source_label in LOCAL_SOURCE_LABELS) is not self.source_user_declared:
            raise ValueError("source_user_declared 與來源類別不一致")
        if not source_basis_combination_allowed(self.source_label, self.source_user_declared, self.price_basis_verified,
                                                self.price_basis):
            raise ValueError(MSG_SOURCE_BASIS_NOT_APPROVED)               # 核准組合（R23.78）：其餘（含任何 verified=True）拒絕
        if not isinstance(self.freshness, (FieldState, JudgementState)):
            raise TypeError("StockResearchEvidence.freshness 必須是 FieldState 或 JudgementState")
        if self.freshness not in FRESHNESS_STATES:
            raise ValueError("StockResearchEvidence.freshness 只允許 fresh／stale／undeterminable")
        if self.staleness_days is not None:
            if not _is_int(self.staleness_days):
                raise TypeError("StockResearchEvidence.staleness_days 必須是 int 或 None")
            if self.staleness_days < 0:
                raise ValueError("StockResearchEvidence.staleness_days 不得為負")
        if self.staleness_days is None:
            expected = FRESHNESS_UNDETERMINABLE
        else:
            expected = FRESHNESS_FRESH if self.staleness_days <= STALE_DAYS_DAILY else FRESHNESS_STALE
        if self.freshness is not expected:
            raise ValueError("freshness 與 staleness_days 不一致（未知或過期不得當作 fresh）")
        if type(self.is_session_only) is not bool:
            raise TypeError("StockResearchEvidence.is_session_only 必須是 bool")
        if self.is_session_only is not True:
            raise ValueError("StockResearchEvidence 必須是 session-only")
        if not isinstance(self.items, tuple) or not all(isinstance(i, EvidenceItem) for i in self.items):
            raise TypeError("StockResearchEvidence.items 必須是 EvidenceItem 的 tuple")
        if tuple(i.key for i in self.items) != ITEM_KEYS:
            raise ValueError("StockResearchEvidence.items 必須恰含固定的項目集合（依固定順序、各一次；缺值也要列出）")
        valued = [i for i in self.items if i.status in VALUE_BEARING_STATES]
        by_key = {i.key: i for i in self.items}
        sup, res = by_key["support_20d"], by_key["resistance_20d"]
        if sup.status in VALUE_BEARING_STATES and res.status in VALUE_BEARING_STATES and sup.value > res.value:
            raise ValueError("support_20d 不得大於 resistance_20d")
        lvl, hot = by_key["overextension_level"], by_key["overheated"]
        if (lvl.status in VALUE_BEARING_STATES) is not (hot.status in VALUE_BEARING_STATES):
            raise ValueError("overextension_level 與 overheated 必須成對有值或成對無值（單邊有值＝不完整）")
        if lvl.status in VALUE_BEARING_STATES and hot.value is not (lvl.value != "正常"):
            raise ValueError("overheated 與 overextension_level 互相矛盾")
        if self.freshness is FRESHNESS_FRESH and any(i.status is FieldState.STALE for i in self.items):
            raise ValueError("新鮮度為 fresh 時不得有 status=stale 的項目")
        if self.freshness is FRESHNESS_STALE and any(i.status is FieldState.OK for i in self.items):
            raise ValueError("新鮮度為 stale 時不得有 status=ok 的項目（STALE 不是 fresh）")
        if self.freshness is FRESHNESS_UNDETERMINABLE and valued:
            raise ValueError("新鮮度無法判定時不得有任何有值項（undeterminable 不是 fresh）")
        if self.freshness is not FRESHNESS_UNDETERMINABLE and any(i.status is FieldState.NOT_EVALUATED for i in self.items):
            raise ValueError("只有新鮮度無法判定時才可有 not_evaluated 項目")
        if self.support_resistance_bars is not None:
            if not _is_int(self.support_resistance_bars):
                raise TypeError("StockResearchEvidence.support_resistance_bars 必須是 int 或 None")
            if not SR_BARS_MIN <= self.support_resistance_bars <= SR_BARS_MAX or self.support_resistance_bars > self.bar_count:
                raise ValueError("StockResearchEvidence.support_resistance_bars 超出範圍")
        if self.support_resistance_bars is None and any(
                i.status in VALUE_BEARING_STATES for i in self.items if i.key in ("support_20d", "resistance_20d")):
            raise ValueError("支撐／壓力有值時必須有 support_resistance_bars")
        if not isinstance(self.limitations, tuple) or not all(_is_str(s) for s in self.limitations):
            raise TypeError("StockResearchEvidence.limitations 必須是 str 的 tuple")
        if not all(limitation_allowed(s) for s in self.limitations):
            raise ValueError("StockResearchEvidence.limitations 只可含固定句或 facts 的固定格式句")
        if len(set(self.limitations)) != len(self.limitations):
            raise ValueError("StockResearchEvidence.limitations 不得重複")
        present = set(self.limitations)
        if present & LOCAL_11549_LIMITATIONS:
            if self.source_label != SOURCE_LABEL_LOCAL_TWSE_DAILY_11549:
                raise ValueError("本機 11549 專用限制句只可出現在該來源")
            if LIMITATION_LOCAL_11549_SINGLE_BAR in present and self.bar_count != 1:
                raise ValueError("「僅單日一根」限制句只可在 bar_count 為 1 時出現")
        if present & FINMIND_LOCAL_LIMITATIONS and self.source_label != SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT:
            raise ValueError("本機 FinMind 專用限制句只可出現在該來源")
        if LIMITATION_SESSION_ONLY not in present:
            raise ValueError("StockResearchEvidence.limitations 必須含 session-only 固定字樣")
        if self.price_basis_verified:
            if present & UNVERIFIED_BASIS_SENTENCES:
                raise ValueError("口徑已驗證時不得含「系統未驗證」句")
        else:
            if LIMITATION_VERIFIED_UNADJUSTED in present:
                raise ValueError("口徑未驗證時不得含把口徑寫成事實的句子")
            if self.price_basis == PRICE_BASIS_UNVERIFIED:
                if LIMITATION_BASIS_UNVERIFIED not in present:
                    raise ValueError("口徑為 unverified 時 limitations 必須含中性未驗證句")
                if present & DECLARED_BASIS_SENTENCES or any(w in sentence for sentence in self.limitations for w in DECLARED_WORDING):
                    raise ValueError("口徑為 unverified 時 limitations 不得含「聲明」「使用者」字樣")
            else:
                if not present & DECLARED_BASIS_SENTENCES:
                    raise ValueError("口徑為使用者聲明時 limitations 必須含「由使用者聲明」固定句")
                if LIMITATION_BASIS_UNVERIFIED in present:
                    raise ValueError("口徑為使用者聲明時不得含非聲明的中性未驗證句")
