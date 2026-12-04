"""shared/ui2_contract/official_market_day.py — 「大盤當日資料」區塊的 L0 契約（R23.162 客戶核准 O-1a）。

範圍（客戶 R23.162 c7352046385 逐字：「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外、線框與Copy及DG-PIT單日原值用途」）
=============================================================================================================================
市場頁既有核心卡之後、OneBrain 之前的獨立「大盤當日資料」區：**單次明示按鈕**讀取官方單日收盤指數與官方漲跌點數**原值**，
只顯示資料日／抓取時間／來源顯名；**不含走勢、不顯示成交量與成交金額（單位官方未載）、不自算漲跌幅／前日比、不與任何既有卡算差值**。

本檔只放呈現契約（零 I/O、零 streamlit、零時鐘、零投資語意；G2 VM 純度守衛涵蓋本檔）：
- 請求／回應（L5 取得本機證據 `LocalProof` → L3 重驗並取數 → 回 VM）；
- 單一 VM `OfficialMarketDayVM`（四態＋逾期；**缺值不帶數字、不補 0**）；
- 全部使用者可見字串常數（逐字出自 P 線框 c7351458224 第四節／R23.161／R23.162；**沒有任何新造語氣句**）。

⚠️ 顯名（`SOURCE_CREDIT_FMT`）取 G 的精確建議（c7361867957；取代 c7352107325／c7347720820 的舊建議）：機關、內容來源、資料集名稱、資料集 11672＋其連結、資料日、OGDL 第1版＋授權連結；
**不含任何年份或版本號**（官方資料集頁未載釋出年份與版本號——這句話只記在本註解與 PR 描述，**不上卡面**）；「OpenAPI FMTQIK」是工程用端點代號，**不上畫面**（P 既定）。
資料日由資料列填入，不寫死任何具體日期。兩個網址在畫面上是**可見純文字**（DEC-146 的 raw 互動 HTML 守衛：New UI2 不寫 raw `<a>`；可點為 G 的非阻斷建議，如要做須先改該守衛白名單）；本檔只負責字串。

⚠️ 漲跌點數 `change_points` 與收盤指數為官方欄位的**數值**（L1 解析成 float）；L1 另保留 `taiex_close_raw_text`／`change_raw_text`（**JSON 解碼後的字串值**，不是位元組級原文）。
官方實際小數位數與是否帶「+」號**仍未證（NV）**。`format_points` 只做「千分位＋補零到至少 2 位小數」（補零屬格式化、不改值），**不四捨五入、不截斷**（>2 位小數完整顯示）；
有字串值（production 路徑）時以 `Decimal(字串值)` 判斷：有效位數（含尾端零）超過 15、格式不合（含指數）、字串值與 float 不一致 → **fail closed**（ValueError → L3 轉「⬜ 無法判定」，不入 memo）；
無字串值的舊 float 路徑只能證明「顯示＝`repr(float)`」，**不能**證明等於官方字串（L3 不走該路徑；L1 沒給字串值即 fail closed）。
負號與零的符號照給（`-0.0` 顯示「-0.00」，不改符號）；**不補猜「+」**，正值不帶「+」——**官方若帶前導「+」，顯示時會去掉「+」**（畫面上無法分辨官方有沒有帶）。
本檔不聲稱保留官方字串的任何字元；只聲稱「顯示的十進位數字＝L1 字串值（或舊路徑的 float）所表示的數值」。**不加色、不加箭頭、不加「漲／跌」字。**

═══ O-1b（客戶 r19 c7396754377 核准 B；r21 c7400341588 正式 Copy；旗標預設關，不授權 production 啟用或公開部署）═══
在收盤／漲跌點數之外，**另一組獨立欄位**顯示同日**開盤／最高／最低**（`ohlc_state`＋`open_text`／`high_text`／`low_text`＋`ohlc_source_text`）：
- 子態只有兩種：`FieldState.OK`（已與同日收盤對帳通過）與 `JudgementState.UNDETERMINABLE`（預設；開高低收端點失敗、對帳不符、日期不同、字串值缺或位數無法證明…**一律**
  此態，畫面「⬜ 無法判定」）。**子態不影響收盤欄**：收盤／漲跌點數／資料日／抓取時間／來源顯名照樣顯示（r21：「不影響已合法取得的收盤結果」）。
- 非有值主態（缺值／失敗／無法判定）沒有收盤，開高低收也必為無值（`ohlc_state` 只能是 UNDETERMINABLE、四個欄位全 None）。⛔ 缺值補 0。
- 開高低收的顯名（`SOURCE_CREDIT_OHLC_FMT`，資料集 11755）是**候選字樣**：機關／內容來源／資料集名稱／連結／授權取自 r20 c7400329499 GPT 實讀官方目錄頁的記載；
  **11755 最終授權顯名尚未獲客戶核准**（r21：「未代批 11755 最終授權顯名」）。⛔ 年份／版本號、⛔ 工程端點代號、⛔「即時／最新／更新」。11672 的顯名（`SOURCE_CREDIT_FMT`）一字未動。
- 本檔**不**有任何成交量／成交金額欄位（開高低收端點本來也沒有）。
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.quote_view import (
    CHIP_TEXT, CLOSE_DISPLAY_MAX, CLOSE_DISPLAY_MIN, QuoteViewState,
)
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY, TEXT_RISK_CAP_UNDETERMINABLE, stale_text

# ── 旗標（預設關；值必須精確為 "1"）──────────────────────────────────────────
#: 隔離本機旗標的環境變數名。⛔ 不得含既有兩個本機查詢旗標的字樣（`app_ui2.py` 的既有文字守衛會紅）。
ENV_FLAG_OFFICIAL_MARKET_DAY = "UI2_OFFICIAL_MARKET_DAY"
FLAG_ENABLED_VALUE = "1"

# ── 請求／回應 ──────────────────────────────────────────────────────────────
OP_PROBE = "probe"     # 只過閘門（旗標／loopback／非託管），**不連網、不取數**，供 L5 決定要不要畫按鈕
OP_READ = "read"       # 明示動作：取（或沿用行程內 memo 的）官方單日資料
OPS = (OP_PROBE, OP_READ)

#: 閘門拒絕碼（固定短碼；**不顯示給使用者**——畫面一律同一句灰字，不洩漏是哪個檢查失敗）。
REASON_NOT_ENABLED = "not_enabled"
REASON_BIND_NOT_LOOPBACK = "bind_not_loopback"
REASON_NO_REQUEST_CONTEXT = "no_request_context"
REASON_HOST_NOT_LOOPBACK = "host_not_loopback"
REASON_PROXY_HEADERS_PRESENT = "proxy_headers_present"
REASON_HOSTED_RUNTIME = "hosted_runtime"
REASON_BAD_REQUEST = "bad_request"
GATE_REASON_CODES = frozenset({
    REASON_NOT_ENABLED, REASON_BIND_NOT_LOOPBACK, REASON_NO_REQUEST_CONTEXT, REASON_HOST_NOT_LOOPBACK,
    REASON_PROXY_HEADERS_PRESENT, REASON_HOSTED_RUNTIME, REASON_BAD_REQUEST,
})

# ── 使用者可見字串（逐字出自 P 線框 c7351458224 第四節；其餘沿用既有常數）────────────────
TEXT_BLOCK_TITLE = "大盤當日資料（證交所開放資料，僅本機單次讀取）"
TEXT_BUTTON_LABEL = "讀取一次大盤資料"
TEXT_UNAVAILABLE = "功能目前無法使用"                    # 旗標關／loopback／非託管任一不成立（灰；P 線框「否則灰字」）
TEXT_CLOSE_LABEL = "收盤指數"
TEXT_CHANGE_LABEL = "漲跌點數"
TEXT_POINTS_UNIT = "點"
TEXT_CHANGE_SUFFIX = "（官方原值）"      # ⚠️ 此字樣是否保留屬 P／G 範圍（見 PR 描述）；先維持核准線框原字樣，不自行改
TEXT_AS_OF_FMT = "資料日 {as_of}"
#: r21（c7400341588）核准的最窄改動：在**既有句子之前**加上「僅開高低收，不含成交量金額。」；既有句子（含「僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。」）一字未動。
TEXT_SCOPE_NOTE = "僅開高低收，不含成交量金額。僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"
#: 第二行（r12-B c7396640350 線框「開盤 xx｜最高 xx｜最低 xx」）：成功時整行就是這個字樣（每個數值前冠自己的名稱，⛔ 標籤與數值分列造成的對位歧義）；
#: 無值時（對帳不符或任一端點失敗）該行只顯示 `TEXT_OHLC_LABEL` ＋既有的「⬜ 無法判定」灰 chip，**沒有**任何數字。
TEXT_OHLC_LABEL = "開盤｜最高｜最低"
TEXT_OHLC_VALUES_FMT = "開盤 {open}｜最高 {high}｜最低 {low}"
#: 來源顯名（G c7361867957 的精確建議；成分齊全；⛔ 年份／版本號、⛔「即時／最新／更新」、⛔ 工程端點代號）。`{as_of}`＝資料日（西元 YYYY-MM-DD，由資料列填入）。
#: 兩個網址在本檔與畫面上都是純文字（不做可點擊連結，見檔頭）。字串只在本檔；L3／L5／測試都不重寫它。
URL_DATASET = "https://data.gov.tw/dataset/11672"
URL_LICENSE = "https://data.gov.tw/license"
SOURCE_CREDIT_FMT = ("來源：金融監督管理委員會證券期貨局 集中市場每日市場成交資訊（臺灣證券交易所）"
                     "｜資料集 11672（" + URL_DATASET + "）｜資料日 {as_of}｜OGDL 第1版（" + URL_LICENSE + "）")
#: 開高低收來源顯名（**候選字樣；11755 最終授權顯名尚未獲客戶核准**，r21 c7400341588）。結構與 `SOURCE_CREDIT_FMT` 平行：機關＝金融監督管理委員會證券期貨局、
#: 內容來源＝臺灣證券交易所、資料集名稱＝「發行量加權股價指數歷史資料」、資料集 11755＋其連結、資料日、OGDL 第1版＋授權連結（取自 r20 c7400329499 GPT 實讀 data.gov.tw 目錄頁）。
#: ⛔ 年份／版本號（目錄頁的上架日與詮釋更新日不是資料日，也不寫）、⛔ 工程端點代號、⛔「即時／最新／更新」。兩個網址在畫面上同樣是可見純文字。
URL_DATASET_OHLC = "https://data.gov.tw/dataset/11755"
SOURCE_CREDIT_OHLC_FMT = ("來源：金融監督管理委員會證券期貨局 發行量加權股價指數歷史資料（臺灣證券交易所）"
                          "｜資料集 11755（" + URL_DATASET_OHLC + "）｜資料日 {as_of}｜OGDL 第1版（" + URL_LICENSE + "）")
#: 狀態字樣：全部沿用既有常數（⛔ 新造）。缺值＝「⬜ 資料未備」、失敗＝「讀取失敗」（紅，只給系統真出錯）、無法判定＝「⬜ 無法判定」（灰）。
TEXT_STATE_MISSING = TEXT_MISSING_NOT_READY
TEXT_STATE_FAILED = CHIP_TEXT[QuoteViewState.FETCH_FAILED]
TEXT_STATE_UNDETERMINABLE = TEXT_RISK_CAP_UNDETERMINABLE

#: 非有值態的固定狀態字樣（key＝`state`）。
_STATE_TEXT = {
    FieldState.MISSING: TEXT_STATE_MISSING,
    FieldState.UNAVAILABLE: TEXT_STATE_FAILED,
    JudgementState.UNDETERMINABLE: TEXT_STATE_UNDETERMINABLE,
}
VALUE_STATES = frozenset({FieldState.OK, FieldState.STALE})
ALLOWED_STATES = frozenset(VALUE_STATES | set(_STATE_TEXT))

_ISO_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_FETCHED_AT_PREFIX = "抓取時間 "                        # 與 `local_lookup_result.TEXT_FETCHED_AT_TAIPEI_FMT` 同開頭（L3 以其 helper 產生字串）
#: 有效位數上限（含尾端零；保守）：超過此位數就無法證明「顯示＝原值」→ fail closed（雙精度只可靠保留約 15 位十進位有效數字）。
MAX_SIGNIFICANT_DIGITS = 15


def _is_str(v: object) -> bool:
    return type(v) is str


_RAW_NUM_RE = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")


def format_points(value: object, *, raw_text: object = None) -> str:
    """指數點數 → 顯示字串：**千分位＋補零到至少 2 位小數**（補零屬格式化、不改值），其餘位數照給；**不四捨五入、不截斷**。

    兩條路徑（**據實說明各自能證明什麼**）：
    - **有 `raw_text`（production 路徑；L1 解析後的字串值）**：以 `Decimal(raw_text)` 為準。`raw_text` 必須是 `[+-]?數字(.數字)?`（拒指數／空白／全形／空字串）；
      有效位數（`Decimal` 的 digits 個數，**含尾端零**——保守方向）超過 `MAX_SIGNIFICANT_DIGITS` → ValueError（fail closed：例如 `12.0000000000000004`、
      `21000.5000000000000001` 這種 float 會悄悄丟位數的字串，**不會**被顯示成 `12.00`／`21,000.50`）；且 `float(Decimal(raw_text))` 必須與 `value` 相等（兩者漂移＝ValueError）。
      顯示的十進位數字＝`raw_text` 的數值（可回推）；負號保留（含 `-0.0` → 「-0.00」）。
      ⚠️ **官方帶前導「+」時顯示會去掉「+」**（`Decimal('+12.5')` → 「12.50」）：本函式**不補猜「+」**、也**不聲稱保留官方字串的任何字元**；
      「顯示的是官方帶 + 的值」與「官方沒帶 +」在畫面上無法分辨（已於 PR 揭露）。
    - **無 `raw_text`（舊路徑；僅供直接以 float 呼叫的場合與既有測試）**：float 以 `repr`（最短可還原字串）轉 `Decimal`。⚠️ 這條路徑**只能證明「顯示＝`repr(value)`」**，
      **不能**證明「顯示＝官方字串」——超出 double 精度的位數與尾端零在轉成 float 時就已不存在，無從偵測。production 的 L3 **不走**這條（L1 沒給 `raw_text` 即 fail closed）。
    **fail closed（ValueError）**：非數值／bool／非有限；舊路徑 float 的 `repr` 含指數；有效位數超過上限。
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("points 必須是數值")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("points 必須是有限數值")
    if raw_text is not None:
        if not _is_str(raw_text) or _RAW_NUM_RE.fullmatch(raw_text) is None:
            raise ValueError("points 的字串值格式不合（只接受 [+-]數字[.數字]）")
        d = Decimal(raw_text)
        if float(d) != float(value):
            raise ValueError("points 的字串值與數值不一致")
    elif isinstance(value, float):
        rep = repr(value)
        if "e" in rep or "E" in rep:
            raise ValueError("points 的十進位表示含指數，無法證明等值")
        d = Decimal(rep)
    else:
        d = Decimal(value)
    if len(d.as_tuple().digits) > MAX_SIGNIFICANT_DIGITS:
        raise ValueError("points 的有效位數過多，無法證明等值")
    text = format(d, ",f")
    if "." not in text:
        return text + ".00"
    frac = text.rsplit(".", 1)[1]
    return text + "0" * (2 - len(frac)) if len(frac) < 2 else text


def close_in_display_range(value: object) -> bool:
    """收盤指數是否在顯示範圍（沿用 `quote_view` 的具名範圍；超出＝單位／資料錯誤防線，由 L3 轉無法判定）。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    f = float(value)
    return math.isfinite(f) and CLOSE_DISPLAY_MIN <= f <= CLOSE_DISPLAY_MAX


def source_credit(as_of_iso: str) -> str:
    """來源顯名（G 精確建議；資料日由資料列填入，格式不符 → ValueError）。"""
    if not _is_str(as_of_iso) or not _ISO_DATE_RE.fullmatch(as_of_iso):
        raise ValueError("as_of 必須是 YYYY-MM-DD")
    return SOURCE_CREDIT_FMT.format(as_of=as_of_iso)


def source_credit_ohlc(as_of_iso: str) -> str:
    """開高低收來源顯名（候選字樣；資料日由資料列填入，格式不符 → ValueError）。"""
    if not _is_str(as_of_iso) or not _ISO_DATE_RE.fullmatch(as_of_iso):
        raise ValueError("as_of 必須是 YYYY-MM-DD")
    return SOURCE_CREDIT_OHLC_FMT.format(as_of=as_of_iso)


#: 開高低收子態的核准集合（OK＝已與同日收盤對帳；UNDETERMINABLE＝其餘一切情形，預設）。
OHLC_STATES = frozenset({FieldState.OK, JudgementState.UNDETERMINABLE})


@dataclass(frozen=True)
class OfficialMarketDayVM:
    """單日官方大盤資料的呈現契約。

    - 有值態（OK／STALE）：`close_text`／`change_text`／`as_of`／`fetched_at_text`（「抓取時間 …」）／`source_text`（來源顯名）必備；
      STALE 另帶 `stale_days`（≥0 的 int）。
      **只有一根（單日）**；⛔ 成交量／成交金額／筆數欄位（單位官方未載，連欄位都不存在）。
    - 其餘態（MISSING／UNAVAILABLE／UNDETERMINABLE）：所有值欄位必為 None（缺值 ≠ 0；無法判定 ≠ 正常）。
    - `status_text` 由狀態決定（L0 固定表；OK 無、STALE＝既有「⚠ 過期 N 天」）。
    - **開高低收（O-1b；獨立欄位組）**：`ohlc_state`（預設 UNDETERMINABLE＝fail closed）＋`open_text`／`high_text`／`low_text`／`ohlc_source_text`。
      `ohlc_state` 為 OK ⇒ 四個欄位皆非空、主態必為有值態、`ohlc_source_text` 必須是 `source_credit_ohlc(as_of)`；
      為 UNDETERMINABLE ⇒ 四個欄位皆 None（⛔ 缺值補 0）。**不影響收盤欄**：任何 `ohlc_state` 都不改變上列收盤欄的必備／必空規則。
    """
    state: FieldState | JudgementState
    close_text: str | None = None
    change_text: str | None = None
    as_of: str | None = None
    fetched_at_text: str | None = None
    source_text: str | None = None
    stale_days: int | None = None
    ohlc_state: FieldState | JudgementState = JudgementState.UNDETERMINABLE
    open_text: str | None = None
    high_text: str | None = None
    low_text: str | None = None
    ohlc_source_text: str | None = None

    def __post_init__(self) -> None:
        if self.state not in ALLOWED_STATES or not isinstance(self.state, (FieldState, JudgementState)):
            raise ValueError("OfficialMarketDayVM.state 不在核准集合")
        values = (self.close_text, self.change_text, self.as_of, self.fetched_at_text, self.source_text)
        if self.state in VALUE_STATES:
            if not all(_is_str(v) and v for v in values):
                raise ValueError("有值態必須帶完整的收盤、漲跌點數、資料日、抓取時間與來源顯名")
            if not _ISO_DATE_RE.fullmatch(self.as_of):
                raise ValueError("as_of 必須是 YYYY-MM-DD")
            if not self.fetched_at_text.startswith(_FETCHED_AT_PREFIX):
                raise ValueError("fetched_at_text 必須是「抓取時間 …」（不得被讀成發布時間）")
            if self.source_text != source_credit(self.as_of):
                raise ValueError("source_text 必須是核准顯名（資料日與 as_of 一致）")
            if self.state is FieldState.STALE:
                if type(self.stale_days) is not int or self.stale_days < 0:
                    raise ValueError("STALE 必須帶 ≥0 的 stale_days")
            elif self.stale_days is not None:
                raise ValueError("OK 態不得帶 stale_days")
        else:
            if any(v is not None for v in values) or self.stale_days is not None:
                raise ValueError("缺值／失敗／無法判定態不得帶任何數值或日期（缺值不補 0）")
        ohlc_values = (self.open_text, self.high_text, self.low_text, self.ohlc_source_text)
        if self.ohlc_state not in OHLC_STATES or not isinstance(self.ohlc_state, (FieldState, JudgementState)):
            raise ValueError("OfficialMarketDayVM.ohlc_state 只能是 OK 或 UNDETERMINABLE")
        if self.ohlc_state is FieldState.OK:
            if self.state not in VALUE_STATES:
                raise ValueError("開高低收有值時，收盤主態必須是有值態")
            if not all(_is_str(v) and v for v in ohlc_values):
                raise ValueError("開高低收有值態必須帶開盤、最高、最低與來源顯名")
            if self.ohlc_source_text != source_credit_ohlc(self.as_of):
                raise ValueError("ohlc_source_text 必須是開高低收的候選顯名（資料日與 as_of 一致）")
        elif any(v is not None for v in ohlc_values):
            raise ValueError("開高低收無法判定時不得帶任何數值（缺值不補 0）")

    @property
    def has_value(self) -> bool:
        return self.state in VALUE_STATES

    @property
    def status_text(self) -> str | None:
        if self.state is FieldState.OK:
            return None
        if self.state is FieldState.STALE:
            return stale_text(self.stale_days)
        return _STATE_TEXT[self.state]


@dataclass(frozen=True)
class MarketDayRequest:
    """L5 → L3 的請求。`proof`＝L5 取得的**原始本機證據**（L3 自行重驗，不信任呼叫端布林）。"""
    op: Literal["probe", "read"]
    proof: LocalProof

    def __post_init__(self) -> None:
        if not _is_str(self.op) or self.op not in OPS:
            raise ValueError("MarketDayRequest.op 必須是 probe 或 read")
        if not isinstance(self.proof, LocalProof):
            raise TypeError("MarketDayRequest.proof 必須是 LocalProof")


@dataclass(frozen=True)
class MarketDayResponse:
    """L3 → L5 的回應。

    - `ok=False`：閘門拒絕（旗標關／非 loopback／託管…）；`reason_code` 屬 `GATE_REASON_CODES`、`vm=None`。**畫面一律灰字 `TEXT_UNAVAILABLE`，不顯示原因碼。**
    - `ok=True` 且 `op=probe`：閘門通過、尚未取數；`vm=None`。
    - `ok=True` 且 `op=read`：閘門通過並已執行讀取；`vm` 必備（含缺值／失敗／無法判定態——讀取的結果，不是閘門）。
    """
    op: Literal["probe", "read"]
    ok: bool
    reason_code: str | None = field(default=None)
    vm: OfficialMarketDayVM | None = None

    def __post_init__(self) -> None:
        if not _is_str(self.op) or self.op not in OPS:
            raise ValueError("MarketDayResponse.op 必須是 probe 或 read")
        if type(self.ok) is not bool:
            raise TypeError("MarketDayResponse.ok 必須是 bool")
        if self.ok:
            if self.reason_code is not None:
                raise ValueError("ok 回應不得帶 reason_code")
            if self.op == OP_PROBE and self.vm is not None:
                raise ValueError("probe 回應不得帶 vm（尚未取數）")
            if self.op == OP_READ and not isinstance(self.vm, OfficialMarketDayVM):
                raise ValueError("read 的 ok 回應必須帶 OfficialMarketDayVM")
        else:
            if self.reason_code not in GATE_REASON_CODES or self.vm is not None:
                raise ValueError("失敗回應必須帶核准的 reason_code 且不得帶 vm")
