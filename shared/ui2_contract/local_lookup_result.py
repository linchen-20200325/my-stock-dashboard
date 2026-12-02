"""「即時查一檔」結果區的 display-ready view-model（L0；純函式、frozen dataclass、零 I/O、零 streamlit、零時鐘）。

⛔ 本批只提供**純呈現層**資料形狀：無 production caller、不接線、不讀任何檔／網路／session。
   線框出處：GitHub #1199 R23.50（客戶已拍板）。只可 import `shared.*` 與標準庫。

═══ 介面 ═══
`build_local_lookup_result(quote, *, open_, high, low, close, volume, as_of, ma20, ma240, bias20_pct, vol_ratio5,
                          support, resistance, support_resistance_bars=None, source_user_declared)`   # source_user_declared 必填、無預設

- `quote`：呼叫端以 `quote_view.build_quote_view` 建好的 `QuoteView`（六態、symbol、資料日、抓取時間、來源、過期旗標
  都**只從這裡取**，不另開第二套文案、不另判狀態）。
- 其餘皆為 primitive（`Optional[float]` 等）。**只有 OK／STALE 兩態會畫數字**（`VALUE_BEARING`）；
  NOT_LOADED／SELECTION_INVALID／FETCH_FAILED／MISSING 只畫狀態列＋研究解釋固定字樣，數字區整個不出現
  （未載入 ≠ 資料未備，不能把「還沒查」畫成一排「資料未備」）。
- 缺值規則（§1 Fail Loud / missing ≠ 0）：None／bool／非數值／NaN／inf／超出顯示範圍 → 一律
  `TEXT_MISSING`（「⬜ 資料未備」）且 `is_missing=True`；**真 0（例如量 0 的跌停鎖死日）照實顯示「0」**，與缺值可區分。
  不補 0、不補值、不從別欄推。
- 矛盾輸入 fail loud（`ValueError`；支撐＞壓力亦同）：`as_of` 與 `quote` 的資料日不同；`close` 與 `quote` 的收盤不同；
  已有效的 high < low，或 open／close 落在 [low, high] 之外。這類是呼叫端接錯資料，不是「缺值」。

═══ 欄位 → 來源欄位對映（以讀到的程式為準；未驗的明寫）═══
| VM 欄位 | 參數 | 來源 |
|---|---|---|
| 開／高／低 | open_／high／low | `src/data/stock/stock_latest_ohlcv.OhlcvRow.open／high／low`（原始未調整價；`StockLatestOhlcv.latest`） |
| 收（OHLCV 列與價格區） | `quote`（`close` 僅交叉核對） | `OhlcvRow.close` → 呼叫端餵 `build_quote_view(close=…)`；價格區與 OHLCV 列同取 `quote.fact.close` |
| 量 | volume | `OhlcvRow.volume_shares`（FinMind 原始欄，**單位未驗**；本檔**不標股／張**，原值照顯示） |
| 資料日 | `quote`、`as_of` | `StockLatestOhlcv.as_of`（＝最後一列日期）＝`StockResearchFacts.as_of`；`as_of` 參數只做一致性核對 |
| 抓取時間 | `quote` | `StockLatestOhlcv.fetched_at`（UTC，呼叫端 isoformat 後交 `build_quote_view`）；缺／不可辨識 → 「抓取時間未知」，**不以資料日或匯入時間代替** |
| 來源 | `quote` | `StockLatestOhlcv.source`；依線框標「使用者自述，未經系統驗證」（`source_user_declared`） |
| MA20 | ma20 | `StockResearchFacts.ma[20]`（價格，4 位小數，本檔顯示 2 位） |
| MA240 | ma240 | `StockResearchFacts.ma[240]`（根數不足為 None → 缺值） |
| 乖離20 | bias20_pct | `StockResearchFacts.bias20_pct`（**單位 %**，不是比率；21 根以上才有） |
| 量比5 | vol_ratio5 | `StockResearchFacts.volume_ratio5`（**倍數**＝今日量／前 5 日均量，來源 2 位小數；6 根以上才有） |
| 支撐／壓力 | support／resistance／support_resistance_bars | `StockResearchFacts.support_20d／resistance_20d／support_resistance_bars`（C 已提供；實際涵蓋根數可 <20，標籤照實寫根數，不謊稱「20 日」） |

═══ 接線批待辦（本批未接線，下一批必做）═══
(a) `src/ui2/components/html.py::LOCAL_LOOKUP_RESULT_CSS` 必須併入 `src/ui2/shell/css.py` 的 CSS（單一注入點），
    **不可**直接丟 `st.markdown`。
(b) 「🤖 研究解釋：尚未啟用 ⬜」「日K非即時」「價格口徑由使用者聲明為未調整原始價，系統未驗證；除權息日前後指標可能失真」「使用者自述，未經系統驗證」
    是本檔**硬編碼字樣**，接線時須過 Copy Gate／三軸字樣守衛。

⚠️ 未驗：本檔以 `build_stock_research_facts` 與 `OhlcvRow` 原始碼為準，**尚未**與真實 FinMind 回應做端對端核對（本批無接線）。

═══ 研究證據呈現（R23.94／R23.95 U1；`with_research_evidence`）═══
`with_research_evidence(vm, evidence)`：**純函式**，把 `StockResearchEvidence`（L0 契約型別）掛成 VM 的**可選**唯讀「研究證據區」
（`LocalLookupResultVM.research_evidence`，預設 None；欄位名刻意不叫 `evidence`——A 的 L3 測試以名稱斷言 VM 無 `evidence` 欄位）。VM **只攜帶顯示字串與 tone**；L5 只吃 VM，不引用 adapter／證據模組。
- **無證據**（`evidence is None`）：**回傳同一個 `vm`（身分相同）**＝輸出與現況逐位元相同。
- **VM 顯示範圍優先**：證據有值但 VM 格因顯示範圍／驗證而缺值者，格子維持既有「⬜ 資料未備」，**不從證據反補**、不造原因；
  缺值格**格內一律維持「⬜ 資料未備」（無尾綴；R23.102）**，原因改列在限制列：**只依證據項的實際 `missing_reason` 碼**（`EVIDENCE_REASON_TEXT` 固定短句，不從字串猜），
  每個碼一行「下列指標資料未備（{短句}）：{指標名稱}。」（同碼合併、順序固定、去重；已被證據「根數不足」限制句涵蓋者不重複）。VM 有值的格不改。
- **新鮮度三態**：fresh／stale 沿用既有字樣（`資料日在規則內`／`TEXT_STALE_DAYS_FMT`）；**undeterminable（None／負天數）**：卡頭 chip 改為既有未知字樣
  `TEXT_RISK_CAP_UNDETERMINABLE`、去掉「資料正常／資料過期」宣稱與過期說明，**保留價量**；不改任何正式規則。證據新鮮度與 VM 狀態互相矛盾 → fail closed。
- **限制句**：證據 `limitations` **逐字**（去重；去掉與既有 notes 重複者）；有證據時既有 notes 內的 `TEXT_LIMIT_UNADJUSTED`（寫死「由使用者聲明」）改由證據口徑句取代，
  保留「日K非即時」。證據契約的 session-only 正式句（canonical，含英文 session）**不改**；UI 顯示用語意等價的中文候選
  `TEXT_EVID_SESSION_ONLY_UI`（**候選，待 Copy Gate**）。證據區與「🤖 研究解釋：尚未啟用 ⬜」明確分離（後者不變）。
- **失敗**：證據／VM 型別錯、代號或資料日與 VM 不符、新鮮度與 VM 狀態矛盾、未知缺值碼 → 丟固定去敏 `LocalLookupEvidenceError`（`ValueError` 子類，
  訊息只有固定短碼）；呼叫端（L3 薄入口）以 `except Exception` 包住後清掉證據；`BaseException` 原樣傳播。`vm.has_data` 為 False（未載入／失敗／缺資料）→ 回傳原 `vm`（證據不顯示）。
- 本檔**不 import adapter**；證據契約模組於函式內才 import（證據契約本身 import 本檔的字樣常數，頂層 import 會循環）。
- ⚠️ 新增字樣（`TEXT_EVID_*`、`EVIDENCE_REASON_TEXT`）皆為**候選，待 Copy Gate**；也不定義「支持／反證」。
- **Q1（R23.146 第一步；總管技術裁示）**：證據區在「新鮮度」之後、「限制」之前多顯 **MA5／MA60／MA120／RSI14** 四個**既有純數值**
  （`LocalLookupEvidenceSection.indicator_cells`；值只取證據項 `ma_5／ma_60／ma_120／rsi14`，不另算、不從別欄推）。標籤＝證據契約既有指標名；
  MA 兩位小數（同 MA20，沿用 `_price` 顯示範圍）、RSI14 一位小數；缺值（MISSING）＝「⬜ 資料未備」（無原因尾綴；原因照舊只依實際碼列在限制列）；
  證據新鮮度無法判定（項目為 NOT_EVALUATED）＝沿既有「⬜ 無法判定」（**不**寫「資料未備」）。**不新增**小標、判讀詞、解釋句、tone、圖示或 CSS class；
  過熱等級／旗標**不在本步**（第二步 HOLD）。
- **S-1（R23.155；客戶核准的逐字原案）**：`indicator_cells` 在 Q1 四格之後多**第五格**「乖離與RSI」（key `biasrsi`）：值＝證據項 `overextension_level` 的一對一映射
  （正常→「0／2 項偏高」、偏熱→「1／2 項偏高」、過熱→「2／2 項偏高」），並與 `overheated` 交叉核對（狀態不同／值不一致／型別不符＝fail closed `ERR_SHAPE`）。
  缺值（根數不足、RSI 平盤無定義、數值失真）＝「⬜ 資料未備」、新鮮度無法判定＝「⬜ 無法判定」：**兩者都不帶任何數字、也不帶限定句**；STALE 值照顯。
  有值時才在 `LocalLookupEvidenceSection.indicator_note` 帶限定句（`TEXT_EVID_OVERHEAT_NOTE`；⛔ 不進證據 `limitations`：其不變量是「證據句逐字」）。
  這格**不走缺值原因行**（原因已由 facts 既有限制句——根數不足句／平盤句／「過熱評估缺 RSI 項」句——涵蓋，另列只會重複）。
  ⛔ 不新增門檻、不顯示 25／70 等參考值、不新增 tone／色／圖示／CSS class。
  ⚠️ 已知殘留：RSI14 格一位小數、乖離20 格兩位小數，而等級由未四捨五入的原值判定 → 邊界附近兩個「看起來相同的數字」可得到不同項數（測試釘住）。
"""
from __future__ import annotations

import math
import numbers
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from shared.ui2_contract.quote_view import (
    CHIP_TEXT, CLOSE_DISPLAY_MAX, CLOSE_DISPLAY_MIN, NOTICE_TEXT, TEXT_FETCHED_AT_UNKNOWN, VALUE_BEARING, QuoteView, QuoteViewState,
)
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY, TEXT_RISK_CAP_UNDETERMINABLE, TEXT_STALE_DAYS_FMT
from shared.ui2_contract.tones import ChipTone

if TYPE_CHECKING:                                    # 型別標註專用；執行期不 import（證據契約頂層 import 本檔，會循環）
    from shared.ui2_contract.stock_research_evidence import StockResearchEvidence

# ── 字樣（本檔新增；不改 `text.py`）────────────────────────────────────
TEXT_MISSING = TEXT_MISSING_NOT_READY                 # 「⬜ 資料未備」（沿用既有字樣，不新造）
TEXT_LIMIT_UNADJUSTED = "價格口徑由使用者聲明為未調整原始價，系統未驗證；除權息日前後指標可能失真"   # 已核准 Copy（R23.52 U1；P-M2k D-1）
TEXT_LIMIT_NOT_REALTIME = "日K非即時"
TEXT_SOURCE_USER_DECLARED = "使用者自述，未經系統驗證"
TEXT_RESEARCH_DISABLED = "🤖 研究解釋：尚未啟用 ⬜"
#: L5 本機日K檔選擇區的固定字樣。`TEXT_LOCAL_FILE_LABEL`＝R23.50 已拍板線框用語「本機日K檔選擇」；
#: ⚠️ `TEXT_LOCAL_UNAVAILABLE`／`TEXT_LOCAL_NO_FILES` 是**新增字樣，尚未過 Copy Gate**（接線 PR 須請 P／客戶核可或改字）。
TEXT_LOCAL_FILE_LABEL = "本機日K檔選擇"
TEXT_LOCAL_UNAVAILABLE = "本機日K檔功能目前無法使用"       # 所有拒絕類原因共用一句（不洩漏是哪個檢查失敗）
TEXT_LOCAL_NO_FILES = "受控目錄內沒有可選的日K檔"
#: ── 本機 FinMind 帳號查詢（#1199 R23.136／R23.137／R23.138；P Copy F1–F8、P-FM-r02 13 碼對映表；總管 R23.136／R23.138 核准，**逐字採用、不得改字**）──
#: F6（量單位限制句）在 `stock_research_evidence.LIMITATION_FINMIND_VOLUME_UNIT`；F7（來源列＋抓取時間）見 `format_taipei_fetched_at_text`。
#: 刻意不寫：查無此股／停牌／無成交／無交易／下市／已驗證／官方／使用者聲明；不猜憑證或額度原因（除 transient 固定句的提醒外）；不回顯遠端訊息、token、URL、例外原文。
#: 色階：灰＝說明或未備援功能（F1／F2／UNAVAILABLE）；琥珀＝資料未備（vm 缺值卡＋F3／INVALID_DATA）或「查詢未成功」chip（REJECTED／REFUSED）；紅＝暫時失敗（TRANSIENT）或未知（既有紅卡）。
TEXT_FINMIND_MODE_NOTE = "此功能僅供本機使用：以您自己的 FinMind 免費帳號查詢單一代號的日K，資料非即時；結果只用於本次畫面，不會公開。"   # F1（灰）
TEXT_FINMIND_CREDENTIAL_MISSING = "尚未設定您的 FinMind 帳號憑證，無法查詢。"                                                        # F2（灰；缺／空白憑證；⛔ 畫成「未啟用」）
#: 鏡像 `src.data.stock.stock_latest_ohlcv.DEFAULT_LOOKBACK_DAYS`（L0 不得 import L1；`tests/test_ui2_finmind_local_event_lookup.py` 釘與 L1／L3 常數相等）。
#: F3 的查詢區間字樣由此推得，⛔ 不寫死不符實際取數視窗的天數。
FINMIND_LOOKBACK_DAYS = 400
TEXT_FINMIND_NO_DATA_FMT = "資料來源沒有回傳此代號近約 {days} 天的資料，原因無法判定；這不代表該標的沒有成交。"                            # F3（空表；搭配 vm 的琥珀「資料未備（非 0）」）
TEXT_FINMIND_NO_DATA = TEXT_FINMIND_NO_DATA_FMT.format(days=FINMIND_LOOKBACK_DAYS)
TEXT_FINMIND_QUERY_UNSUCCESSFUL_CHIP = "查詢未成功"                                                                                 # 琥珀 WARNING chip（REJECTED／REFUSED 共用；與「資料未備（非 0）」可分）
TEXT_FINMIND_REJECTED = "資料來源拒絕了這次查詢，或回應無法辨識，目前無法顯示資料。"                                                      # F4（rejected；保守句，不點名憑證或額度）
TEXT_FINMIND_REFUSED = "查詢在送出前就被擋下（憑證格式或本機查詢元件不符），尚未向資料來源發出請求。"                                       # F4'（refused；與 rejected 分述）
TEXT_FINMIND_INVALID_DATA = "資料來源回傳的資料未通過檢查，無法顯示。"                                                                 # invalid_data（搭配 vm 的琥珀「資料未備（非 0）」；不給重試提示）
TEXT_FINMIND_TRANSIENT = "資料來源暫時無法完成這次查詢，請稍後再試；若持續發生，請檢查網路與帳號額度。"                                     # F5（紅「讀取失敗」；僅依實際結果碼，不寫時間）
TEXT_FINMIND_UNAVAILABLE = "FinMind 查詢功能目前無法使用"                                                                            # 旗標關／loopback 不合／託管／兩旗標衝突／代號不合等：灰（⛔ 日K檔字樣、⛔ 洩漏原因碼）
TEXT_FINMIND_RESULT_NOTE = "結果只在本次查詢顯示；操作其他控制項後請重新查詢。"                                                        # F8（灰；結果區附註）
TEXT_FETCHED_AT_TAIPEI_FMT = "抓取時間 {stamp}（台北時間）"                                                                           # F7 的時間列（stamp＝YYYY-MM-DD HH:MM）
#: 系統真的讀不到／檔案本身有問題 → 紅色「讀取失敗」：沿用 `quote_view` 既有文案（不新增第二套）。
TEXT_LOCAL_FAILED_CHIP = CHIP_TEXT[QuoteViewState.FETCH_FAILED]
TEXT_LOCAL_FAILED_NOTICE = NOTICE_TEXT[QuoteViewState.FETCH_FAILED] or ""
SOURCE_SEP = "｜"

# ── 研究證據區字樣（⚠️ 皆為候選，待 Copy Gate；重用既有者已標註）──────────────────────────
TEXT_EVID_TITLE = "研究證據"                              # 區塊小標（P-M3d 候選；與「🤖 研究解釋：尚未啟用 ⬜」區分）
TEXT_EVID_FRESHNESS_LABEL = "新鮮度"
TEXT_EVID_FRESH = "資料日在規則內"                    # 同 `src/services/ui2/data_page` 的 ITEM_TEXT_IN_RULE（測試逐字比對；L0 不得 import L3）
TEXT_EVID_STALE_FMT = TEXT_STALE_DAYS_FMT            # 既有「⚠ 過期 {n} 天」
TEXT_EVID_UNDETERMINABLE = TEXT_RISK_CAP_UNDETERMINABLE   # 既有「⬜ 無法判定」
TEXT_EVID_LIMITATIONS_LABEL = "限制"
#: 證據契約的 session-only canonical 句含英文「session」（命中 `ENGINEERING_VOCAB`），故 UI 用語意等價的中文候選；canonical 句不改。
TEXT_EVID_SESSION_ONLY_UI = "此研究證據僅供本次查詢使用，不跨查詢保存。"
#: 缺值原因碼 → 固定短句（P-M3d 候選）。**只依實際碼**；碼不在表內＝fail closed。
EVIDENCE_REASON_TEXT = {
    "insufficient_bars": "根數不足",
    "no_variation": "收盤價無變動",
    "unrepresentable": "數值無法穩定計算",
    "unknown": "原因未知",
    "not_evaluated": "未評估",
}
#: 證據項 key → 本卡指標格 key（其餘證據項本批不顯示）。
EVIDENCE_TO_CELL_KEY = {"ma_20": "ma20", "ma_240": "ma240", "bias20_pct": "bias20", "volume_ratio5": "vol_ratio5",
                        "support_20d": "support", "resistance_20d": "resistance"}
#: Q1（R23.146）：證據區補顯的 4 個既有純數值（證據項 key → 證據區格 key）。顯示順序固定＝此處順序（2 欄格：MA5｜MA60／MA120｜RSI14）。
#: ⛔ 過熱等級／旗標不在此（第二步 HOLD）；與 `EVIDENCE_TO_CELL_KEY`（指標格）分開，後者仍恰 6 項。
EVIDENCE_EXTRA_TO_CELL_KEY = {"ma_5": "ma5", "ma_60": "ma60", "ma_120": "ma120", "rsi14": "rsi14"}
#: 證據區補顯格的標籤＝證據契約既有指標名（`stock_research_evidence.LIMITATION_INDICATOR_NAMES` 內；測試釘一致）。
EVIDENCE_EXTRA_LABELS = {"ma5": "MA5", "ma60": "MA60", "ma120": "MA120", "rsi14": "RSI14"}
#: S-1（R23.155）：第五格「乖離與RSI」。**客戶核准的逐字原案**（不得換標籤、不得改限定句、不得加別的字）。
#: 值只來自證據項 `overextension_level` 的一對一映射（`EVIDENCE_OVERHEAT_LEVEL_TO_COUNT`），並與 `overheated` 交叉核對；
#: ⛔ 不新增門檻、⛔ 不顯示任何參考值、⛔ 不用評級／建議字樣、⛔ 不新增 tone／色／圖示。
TEXT_EVID_OVERHEAT_LABEL = "乖離與RSI"
TEXT_EVID_OVERHEAT_VALUE_FMT = "{n}／2 項偏高"
TEXT_EVID_OVERHEAT_NOTE = "此格只依乖離20與RSI14兩項各自是否偏高計算，不含其他資訊。"
#: 證據區格 key（`[a-z0-9]+`；不含「overheat」等字樣，以免與 Q1 四格的字樣守衛混淆）。⛔ 不放進 `EVIDENCE_EXTRA_TO_CELL_KEY`（該 dict 恰 4 項）。
EVIDENCE_OVERHEAT_CELL_KEY = "biasrsi"
#: 證據層等級（`stock_research_evidence.OVEREXTENSION_LEVELS`）→ 「兩項中有幾項偏高」（facts：level 由成立的訊號數決定；測試釘 key 集合＝該契約集合）。
EVIDENCE_OVERHEAT_LEVEL_TO_COUNT = {"正常": 0, "偏熱": 1, "過熱": 2}

# ── 顯示範圍（具名、可調；單位錯誤防線，同 quote_view 的 CLOSE_DISPLAY_*）────────
PRICE_DISPLAY_MIN = CLOSE_DISPLAY_MIN
PRICE_DISPLAY_MAX = CLOSE_DISPLAY_MAX
# ⛔ 量／乖離／量比**不設**自訂顯示上限（客戶未核可；上限會把減資後真實的大乖離誤寫成「資料未備」，違反 §1）。
#    只擋 None／bool／非數值／NaN／inf（與量、量比的負值）。價格顯示範圍沿用 quote_view 已核准者。

#: 區塊鍵（固定順序）
OHLCV_KEYS = ("open", "high", "low", "close", "volume")
INDICATOR_KEYS = ("ma20", "ma240", "bias20", "vol_ratio5", "support", "resistance")
_OHLCV_LABELS = {"open": "開", "high": "高", "low": "低", "close": "收", "volume": "量"}


@dataclass(frozen=True)
class LocalLookupCell:
    """一格：缺值時 `value_text`＝`TEXT_MISSING`、`is_missing=True`；真 0 為 `is_missing=False` 且 `value_text` 為「0」等數字。"""
    key: str
    label: str
    value_text: str
    is_missing: bool


@dataclass(frozen=True)
class LocalLookupEvidenceSection:
    """研究證據區（唯讀、只有顯示字串與 tone；L5 只吃它）。`limitations` 為證據句**逐字**（已去重、不含 session-only canonical 句）。"""
    title: str
    source_text: str
    as_of_text: str
    fetched_at_text: str
    freshness_label: str
    freshness_text: str
    freshness_tone: ChipTone
    limitations_label: str
    limitations: tuple[str, ...]
    session_text: str
    #: Q1：新鮮度之後、限制之前補顯的既有純數值格（MA5／MA60／MA120／RSI14）；預設空＝與加入前逐位元相同。
    indicator_cells: tuple[LocalLookupCell, ...] = ()
    #: S-1（R23.155）：第五格「有值」時才帶的限定句（`TEXT_EVID_OVERHEAT_NOTE`）；預設 None＝不畫。⛔ 不放進 `limitations`（其不變量是「證據句逐字」）。
    indicator_note: str | None = None


class LocalLookupEvidenceError(ValueError):
    """`with_research_evidence` 的固定去敏錯誤：訊息只有固定短碼（不含任何輸入內容）。"""


@dataclass(frozen=True)
class LocalLookupResultVM:
    state: QuoteViewState
    chip_text: str
    tone: ChipTone
    symbol: str | None
    notice_text: str | None
    has_data: bool                       # 只有 OK／STALE 為 True；False 時以下數字區全空
    close_text: str | None
    as_of_text: str | None
    fetched_at_text: str | None
    source_text: str | None
    ohlcv: tuple[LocalLookupCell, ...]
    indicators: tuple[LocalLookupCell, ...]
    notes: tuple[str, ...]
    research_text: str
    research_evidence: LocalLookupEvidenceSection | None = None   # 可選唯讀證據區；None＝與現況逐位元相同


# ── 數值驗證／格式化（缺值一律明確字樣，不補 0）────────────────────────────
def _num(x: object) -> float | None:
    """有限實數 → float；None／bool／非實數／NaN／inf／大到無法轉浮點 → None。"""
    if x is None or isinstance(x, bool):
        return None
    if not isinstance(x, numbers.Real):
        return None
    try:
        v = float(x)
    except (OverflowError, ValueError, TypeError):
        return None
    return v if math.isfinite(v) else None


def _price(x: object) -> float | None:
    v = _num(x)
    if v is None or v <= 0 or v < PRICE_DISPLAY_MIN or v > PRICE_DISPLAY_MAX:
        return None
    return v


def _volume(x: object) -> float | None:
    v = _num(x)
    if v is None or v < 0:
        return None
    return abs(v)                # abs：-0.0 → 0.0，避免顯示「-0」


def _bias(x: object) -> float | None:
    v = _num(x)
    return v


def _ratio(x: object) -> float | None:
    v = _num(x)
    return None if v is None or v < 0 else abs(v)    # abs：-0.0 → 0.0


def _fmt_price(v: float) -> str:
    return f"{v:,.2f}"


def _fmt_volume(v: float) -> str:
    return f"{v:,.0f}" if v.is_integer() else f"{v:,.2f}"


def _fmt_bias(v: float) -> str:
    r = round(v, 2)
    return "0.00%" if r == 0 else f"{r:+.2f}%"          # 避免「-0.00%」


def _fmt_ratio(v: float) -> str:
    return f"{v:,.2f} 倍"


def _fmt_rsi(v: float) -> str:
    return f"{(v if v else 0.0):.1f}"          # 一位小數；`-0.0` 為 falsy → 顯示「0.0」，避免「-0.0」


def _cell(key: str, label: str, value: float | None, fmt) -> LocalLookupCell:
    if value is None:
        return LocalLookupCell(key=key, label=label, value_text=TEXT_MISSING, is_missing=True)
    return LocalLookupCell(key=key, label=label, value_text=fmt(value), is_missing=False)


def _sr_suffix(bars: object) -> str:
    """支撐／壓力標籤的窗口：恰 20 根 → 「近20日」；其他有效根數照實寫根數；未知 → 不寫窗口（不謊稱 20 日）。"""
    if isinstance(bars, bool) or not isinstance(bars, int) or bars <= 0:
        return ""
    return "（近20日）" if bars == 20 else f"（近{bars}根日K）"


def _check_ohlc_consistent(o: float | None, h: float | None, l: float | None, c: float | None) -> None:
    if h is not None and l is not None and h < l:
        raise ValueError("ohlc_inconsistent: high < low")
    for name, v in (("open", o), ("close", c)):
        if v is None:
            continue
        if (l is not None and v < l) or (h is not None and v > h):
            raise ValueError(f"ohlc_inconsistent: {name} 落在 [low, high] 之外")


def build_local_lookup_result(
        quote: QuoteView, *, open_: object, high: object, low: object, close: object, volume: object,
        as_of: str | None, ma20: object, ma240: object, bias20_pct: object, vol_ratio5: object,
        support: object, resistance: object, support_resistance_bars: object = None,
        source_user_declared: bool) -> LocalLookupResultVM:
    """建結果區 VM（見模組 docstring）。`quote` 非 `QuoteView`／`source_user_declared` 非 bool／未傳 → TypeError；
    `as_of` 非 str 且非 None → TypeError（須為 ISO 字串）。"""
    if not isinstance(quote, QuoteView):
        raise TypeError("quote 必須是 QuoteView（由 build_quote_view 產生）")
    if not isinstance(source_user_declared, bool):
        raise TypeError(f"source_user_declared 必須是 bool，收到 {source_user_declared!r}")
    if as_of is not None and not isinstance(as_of, str):
        raise TypeError("as_of 須為 ISO 字串（YYYY-MM-DD）或 None，不接受 date／datetime 物件")
    state = quote.state
    base = dict(state=state, chip_text=quote.chip_text, tone=quote.tone, symbol=quote.symbol,
                notice_text=quote.notice_text, research_text=TEXT_RESEARCH_DISABLED)
    if state not in VALUE_BEARING or quote.fact is None or quote.value_text is None:
        return LocalLookupResultVM(has_data=False, close_text=None, as_of_text=None, fetched_at_text=None,
                                   source_text=None, ohlcv=(), indicators=(), notes=(), **base)
    fact = quote.fact
    if as_of is not None and as_of != fact.trade_date:
        raise ValueError(f"as_of_mismatch: 傳入 {as_of!r} 與報價資料日 {fact.trade_date!r} 不同")
    o, h, l, c = _price(open_), _price(high), _price(low), _price(close)
    if c is not None and not math.isclose(c, fact.close, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(f"close_mismatch: 傳入 {c!r} 與報價收盤 {fact.close!r} 不同")
    _check_ohlc_consistent(o, h, l, fact.close)
    sup, res = _price(support), _price(resistance)
    if sup is not None and res is not None and sup > res:
        raise ValueError("support_resistance_inverted: 支撐不可高於壓力（參數是否對調？）")
    ohlcv = (
        _cell("open", _OHLCV_LABELS["open"], o, _fmt_price),
        _cell("high", _OHLCV_LABELS["high"], h, _fmt_price),
        _cell("low", _OHLCV_LABELS["low"], l, _fmt_price),
        _cell("close", _OHLCV_LABELS["close"], fact.close, _fmt_price),     # 與價格區同源（quote.fact.close）
        _cell("volume", _OHLCV_LABELS["volume"], _volume(volume), _fmt_volume),   # 原值，不標股／張
    )
    sr = _sr_suffix(support_resistance_bars)
    indicators = (
        _cell("ma20", "MA20", _price(ma20), _fmt_price),
        _cell("ma240", "MA240", _price(ma240), _fmt_price),
        _cell("bias20", "乖離20", _bias(bias20_pct), _fmt_bias),
        _cell("vol_ratio5", "量比5", _ratio(vol_ratio5), _fmt_ratio),
        _cell("support", f"支撐{sr}", sup, _fmt_price),
        _cell("resistance", f"壓力{sr}", res, _fmt_price),
    )
    source_text = quote.source_text or ""
    if source_user_declared:
        source_text = f"{source_text}{SOURCE_SEP}{TEXT_SOURCE_USER_DECLARED}"
    return LocalLookupResultVM(
        has_data=True, close_text=quote.value_text, as_of_text=f"資料日 {fact.trade_date}",
        fetched_at_text=quote.fetched_at_text, source_text=source_text,
        ohlcv=ohlcv, indicators=indicators, notes=(TEXT_LIMIT_UNADJUSTED, TEXT_LIMIT_NOT_REALTIME), **base)


# ── 研究證據呈現 ─────────────────────────────────────────────────────────────
ERR_VM_TYPE = "evidence_vm_type_invalid"
ERR_EVIDENCE_TYPE = "evidence_type_invalid"
ERR_ALREADY_ATTACHED = "evidence_already_attached"
ERR_MISMATCH = "evidence_mismatch"
ERR_FRESHNESS_CONFLICT = "evidence_freshness_conflict"
ERR_REASON_UNKNOWN = "evidence_reason_unknown"
ERR_SHAPE = "evidence_shape_invalid"


def _evidence_error(code: str) -> LocalLookupEvidenceError:
    return LocalLookupEvidenceError(code)


def _evidence_missing_reasons(cells: tuple[LocalLookupCell, ...], items: dict, missing_status,
                              key_map: dict | None = None) -> list[tuple[LocalLookupCell, str]]:
    """VM 缺值格 ＋ 證據項為 MISSING（實際 `missing_reason` 碼）→ [(格, 碼)]（依格順序）。**格本身不改**（格內維持「⬜ 資料未備」，無尾綴；R23.102）；
    原因改由限制列（`_reason_limitation_lines`）逐碼列出。VM 有值格、VM 缺值但證據非 MISSING 者一律不列；碼不在核准表內＝fail closed。"""
    by_cell = {cell_key: items.get(ev_key) for ev_key, cell_key in (EVIDENCE_TO_CELL_KEY if key_map is None else key_map).items()}
    out = []
    for c in cells:
        it = by_cell.get(c.key)
        if c.is_missing and it is not None and it.status is missing_status:
            if it.missing_reason not in EVIDENCE_REASON_TEXT:
                raise _evidence_error(ERR_REASON_UNKNOWN)
            out.append((c, it.missing_reason))
    return out


def _reason_limitation_lines(pairs: list[tuple[LocalLookupCell, str]], existing: tuple[str, ...], insufficient_prefix: str) -> list[str]:
    """每個原因碼一行（碼順序固定＝`EVIDENCE_REASON_TEXT`；同碼指標合併、依格順序、去重）：「下列指標資料未備（{核准短句}）：{指標名稱}。」。
    只用已核准的五句原因短句，原因只依碼（不從任何字串猜）。**已被既有限制句涵蓋者不重複**：僅「根數不足」可能已由證據限制句
    「下列指標根數不足而無法計算：…」列出；該句的指標名稱逐一涵蓋此格才略過（涵蓋判定只讀名稱，不推論原因）。"""
    covered_names: set[str] = set()
    for sentence in existing:
        if sentence.startswith(insufficient_prefix):
            covered_names.update(x for x in sentence[len(insufficient_prefix):].rstrip("。").split("、"))
    lines = []
    for code, text in EVIDENCE_REASON_TEXT.items():
        names = []
        for c, r in pairs:
            if r != code or c.label in names:
                continue
            if code == "insufficient_bars" and any(n in covered_names for n in _COVER_ALIASES.get(c.key, (c.label,))):
                continue
            names.append(c.label)
        if names:
            lines.append(f"下列指標資料未備（{text}）：{'、'.join(names)}。")
    return lines


#: 「根數不足」證據限制句裡可能用來指稱某指標格的名稱（只供涵蓋判定）。
_COVER_ALIASES = {"ma20": ("MA20",), "ma240": ("MA240",), "bias20": ("乖離20與過熱評估", "乖離20"), "vol_ratio5": ("量比5",),
                  "support": ("支撐壓力", "支撐"), "resistance": ("支撐壓力", "壓力"),
                  "ma5": ("MA5",), "ma60": ("MA60",), "ma120": ("MA120",), "rsi14": ("RSI14",)}      # Q1 補顯格（證據區）


def _evidence_extra_cells(items: dict, undeterminable_text: str) -> tuple[LocalLookupCell, ...]:
    """Q1：證據區補顯格（MA5／MA60／MA120／RSI14）。值**只取證據項**；有值態（OK／STALE）→ 格式化（MA 同 MA20 的 `_price` 顯示範圍＋兩位小數、RSI 一位小數；
    超出顯示範圍＝缺值格，不補 0）；MISSING → `TEXT_MISSING`（無尾綴）；NOT_EVALUATED（新鮮度無法判定）→ 既有「⬜ 無法判定」；其他形狀＝fail closed（ERR_SHAPE）。"""
    from shared.ui2_contract.models import FieldState                              # 函式內 import（同 `with_research_evidence`）
    out = []
    for ev_key, cell_key in EVIDENCE_EXTRA_TO_CELL_KEY.items():
        it = items.get(ev_key)
        if it is None:
            raise _evidence_error(ERR_SHAPE)
        label = EVIDENCE_EXTRA_LABELS[cell_key]
        if it.status in (FieldState.OK, FieldState.STALE):
            if cell_key == "rsi14":
                v, fmt = _num(it.value), _fmt_rsi
                v = v if v is not None and 0.0 <= v <= 100.0 else None
            else:
                v, fmt = _price(it.value), _fmt_price
            out.append(_cell(cell_key, label, v, fmt))
        elif it.status is FieldState.MISSING:
            out.append(LocalLookupCell(key=cell_key, label=label, value_text=TEXT_MISSING, is_missing=True))
        elif it.status is FieldState.NOT_EVALUATED:
            out.append(LocalLookupCell(key=cell_key, label=label, value_text=undeterminable_text, is_missing=True))
        else:
            raise _evidence_error(ERR_SHAPE)
    return tuple(out)


def _evidence_overheat_cell(items: dict, undeterminable_text: str) -> tuple[LocalLookupCell, str | None]:
    """S-1（R23.155）：第五格「乖離與RSI」＋（僅有值時）限定句。值**只**由證據項 `overextension_level` 一對一映射成「N／2 項偏高」，
    並與 `overheated` 交叉核對（兩項狀態須相同；有值時 `overheated` 必須是 bool 且等於「N>0」），任何不一致＝fail closed（ERR_SHAPE）。
    MISSING（根數不足／平盤無定義／數值失真）→ `TEXT_MISSING`；NOT_EVALUATED（新鮮度無法判定）→ 既有「⬜ 無法判定」；**兩者都不帶數字、不帶限定句**。
    OK／STALE 都照顯值（與前四格一致；過期由上方新鮮度列說明）。**不走缺值原因行**：原因已由 facts 既有限制句（根數不足／平盤）涵蓋，
    這格另列只會重複（Y1 回歸防線）。"""
    from shared.ui2_contract.models import FieldState                              # 函式內 import（同 `with_research_evidence`）
    lvl, hot = items.get("overextension_level"), items.get("overheated")
    if lvl is None or hot is None or lvl.status is not hot.status:
        raise _evidence_error(ERR_SHAPE)
    key, label = EVIDENCE_OVERHEAT_CELL_KEY, TEXT_EVID_OVERHEAT_LABEL
    if lvl.status in (FieldState.OK, FieldState.STALE):
        n = EVIDENCE_OVERHEAT_LEVEL_TO_COUNT.get(lvl.value) if isinstance(lvl.value, str) else None
        if n is None or type(hot.value) is not bool or hot.value is not (n > 0):
            raise _evidence_error(ERR_SHAPE)
        return (LocalLookupCell(key=key, label=label, value_text=TEXT_EVID_OVERHEAT_VALUE_FMT.format(n=n), is_missing=False),
                TEXT_EVID_OVERHEAT_NOTE)
    if lvl.status is FieldState.MISSING:
        return LocalLookupCell(key=key, label=label, value_text=TEXT_MISSING, is_missing=True), None
    if lvl.status is FieldState.NOT_EVALUATED:
        return LocalLookupCell(key=key, label=label, value_text=undeterminable_text, is_missing=True), None
    raise _evidence_error(ERR_SHAPE)


_TAIPEI_UTC_OFFSET_SECONDS = 8 * 3600


def format_taipei_fetched_at_text(fetched_at: object) -> str:
    """F7（#1199 R23.137）：真抓取時間 → 「抓取時間 YYYY-MM-DD HH:MM（台北時間）」（截到分；⛔ 範例假值、⛔ 換算時區）。
    **契約**：`fetched_at` 必須已是台北時區（UTC+8）的 aware datetime（L3 `_taipei_seconds` 已做同一時刻的真值轉換）；其他（非 datetime／naive／非 +08:00）
    → `ValueError`（固定訊息、不回顯輸入）——本檔是純函式層、不 import `datetime`、不換算時區，故不替呼叫端「猜」。
    **只供本機 FinMind 帳號來源使用**；既有本機日K／11549 來源的抓取時間格式不變。"""
    offset = getattr(fetched_at, "utcoffset", lambda: None)()
    if offset is None or not hasattr(fetched_at, "strftime") or offset.total_seconds() != _TAIPEI_UTC_OFFSET_SECONDS:
        raise ValueError("抓取時間必須是台北時區（UTC+8）的 aware datetime")
    return TEXT_FETCHED_AT_TAIPEI_FMT.format(stamp=fetched_at.strftime("%Y-%m-%d %H:%M"))


def with_research_evidence(vm: LocalLookupResultVM, evidence: "StockResearchEvidence | None") -> LocalLookupResultVM:
    """把研究證據掛到結果 VM（見模組 docstring）。純函式、不改輸入；`evidence is None` → 回傳**同一個** `vm`。"""
    if evidence is None:
        return vm
    from shared.ui2_contract import stock_research_evidence as E                  # 函式內 import：避免與證據契約循環
    from shared.ui2_contract.models import FieldState, JudgementState
    if not isinstance(vm, LocalLookupResultVM):
        raise _evidence_error(ERR_VM_TYPE)
    if not isinstance(evidence, E.StockResearchEvidence):
        raise _evidence_error(ERR_EVIDENCE_TYPE)
    if vm.research_evidence is not None:
        raise _evidence_error(ERR_ALREADY_ATTACHED)
    if not vm.has_data:                                                            # 未載入／失敗／缺資料：沒有價量可附證據，不顯示證據
        return vm
    broken = False
    try:
        if vm.symbol != evidence.symbol or vm.as_of_text != f"資料日 {evidence.as_of}":
            raise _evidence_error(ERR_MISMATCH)
        fresh = evidence.freshness
        if fresh is FieldState.OK:
            if vm.state is not QuoteViewState.OK:
                raise _evidence_error(ERR_FRESHNESS_CONFLICT)
            fresh_text, tone = TEXT_EVID_FRESH, ChipTone.NEUTRAL_INFO
        elif fresh is FieldState.STALE:
            if vm.state is not QuoteViewState.STALE or evidence.staleness_days is None:
                raise _evidence_error(ERR_FRESHNESS_CONFLICT)
            fresh_text, tone = TEXT_EVID_STALE_FMT.format(n=evidence.staleness_days), ChipTone.WARNING
        elif fresh is JudgementState.UNDETERMINABLE:
            fresh_text, tone = TEXT_EVID_UNDETERMINABLE, ChipTone.NEUTRAL_INFO
        else:
            raise _evidence_error(ERR_SHAPE)
        items = {i.key: i for i in evidence.items}
        extra_cells = _evidence_extra_cells(items, TEXT_EVID_UNDETERMINABLE)
        overheat_cell, overheat_note = _evidence_overheat_cell(items, TEXT_EVID_UNDETERMINABLE)   # S-1：第五格；⛔ 不進下面的缺值原因彙整（只用前四格）
        reason_pairs = (_evidence_missing_reasons(vm.indicators, items, FieldState.MISSING)
                        + _evidence_missing_reasons(extra_cells, items, FieldState.MISSING, EVIDENCE_EXTRA_TO_CELL_KEY))
        if E.LIMITATION_RSI_FLAT in evidence.limitations:                           # Y1（R23.148）：facts 已有「RSI14 因整段收盤價完全沒有變動」句＝原因已說明；
            reason_pairs = [(c, r) for c, r in reason_pairs if not (c.key == "rsi14" and r == "unknown")]   # 不再重列 RSI14「原因未知」（只扣 RSI14 的 unknown；其他指標的 unknown 照列）
        fa = evidence.fetched_at
        if fa is None:
            fetched = TEXT_FETCHED_AT_UNKNOWN
        elif evidence.source_label == E.SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT:          # F7：僅本機 FinMind 帳號來源用台北時間格式；其他來源逐字不變
            fetched = format_taipei_fetched_at_text(fa)
        else:
            fetched = f"抓取時間 {fa.isoformat()}"
        source = f"來源 {evidence.source_label}"
        if evidence.source_user_declared:
            source = f"{source}{SOURCE_SEP}{TEXT_SOURCE_USER_DECLARED}"
        notes = tuple(n for n in vm.notes if n != TEXT_LIMIT_UNADJUSTED)            # 口徑句改由證據（逐字）提供
        seen, lims = set(notes), []
        for sentence in evidence.limitations:
            if sentence == E.LIMITATION_SESSION_ONLY or sentence in seen:           # session 句另列（UI 候選）；重複句去重
                continue
            seen.add(sentence)
            lims.append(sentence)
        for line in _reason_limitation_lines(reason_pairs, tuple(lims), E.LIMITATION_INSUFFICIENT_PREFIX):   # 缺值原因（依實際碼）改列限制列
            if line not in seen:
                seen.add(line)
                lims.append(line)
        section = LocalLookupEvidenceSection(
            title=TEXT_EVID_TITLE, source_text=source, as_of_text=vm.as_of_text, fetched_at_text=fetched,
            freshness_label=TEXT_EVID_FRESHNESS_LABEL, freshness_text=fresh_text, freshness_tone=tone,
            limitations_label=TEXT_EVID_LIMITATIONS_LABEL, limitations=tuple(lims), session_text=TEXT_EVID_SESSION_ONLY_UI,
            indicator_cells=extra_cells + (overheat_cell,), indicator_note=overheat_note)
        head = {}
        if fresh is JudgementState.UNDETERMINABLE:                                  # 不得宣稱「資料正常」或「資料過期」；保留價量
            head = dict(chip_text=TEXT_EVID_UNDETERMINABLE, tone=ChipTone.NEUTRAL_INFO, notice_text=None)
        return replace(vm, notes=notes, research_evidence=section, **head)           # 指標格原樣（缺值格維持「⬜ 資料未備」）
    except LocalLookupEvidenceError:
        raise
    except Exception:                                                              # noqa: BLE001 — 任何壞形狀都收斂成固定碼；BaseException 傳播
        broken = True
    if broken:                                                                     # 在 except 區塊之外拋出：`__context__` 為 None（不帶任何原文）
        raise _evidence_error(ERR_SHAPE)
