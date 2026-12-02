"""shared/ui2_contract/official_market_day.py — 「大盤當日資料」區塊的 L0 契約（R23.162 客戶核准 O-1a）。

範圍（客戶 R23.162 c7352046385 逐字：「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外、線框與Copy及DG-PIT單日原值用途」）
=============================================================================================================================
市場頁既有核心卡之後、OneBrain 之前的獨立「大盤當日資料」區：**單次明示按鈕**讀取官方單日收盤指數與官方漲跌點數**原值**，
只顯示資料日／抓取時間／來源顯名；**不含走勢、不顯示成交量與成交金額（單位官方未載）、不自算漲跌幅／前日比、不與任何既有卡算差值**。

本檔只放呈現契約（零 I/O、零 streamlit、零時鐘、零投資語意；G2 VM 純度守衛涵蓋本檔）：
- 請求／回應（L5 取得本機證據 `LocalProof` → L3 重驗並取數 → 回 VM）；
- 單一 VM `OfficialMarketDayVM`（四態＋逾期；**缺值不帶數字、不補 0**）；
- 全部使用者可見字串常數（逐字出自 P 線框 c7351458224 第四節／R23.161／R23.162；**沒有任何新造語氣句**）。

⚠️ 顯名（`SOURCE_CREDIT_FMT`）取 G 的建議格式（c7347720820）：年份／版本號 NV、不得自編；**G 的精確顯名確認前，本變更不得 Ready**
（見 PR 描述「待 G 精確顯名確認」）。資料日由資料列填入，不寫死任何具體日期。

⚠️ 漲跌點數 `change_points` 為官方 `Change` 欄**原值**（L1 解析成 float 後以 `{:,.2f}` 顯示；正負號保留，**不加色、不加箭頭、不加「漲／跌」字**；
官方字串若帶前導「+」，L1 解析後不保留——此為已揭露的限制，見 PR 描述）。
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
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
TEXT_CHANGE_SUFFIX = "（官方原值）"
TEXT_AS_OF_FMT = "資料日 {as_of}"
TEXT_SOURCE_LABEL = "來源："
TEXT_SCOPE_NOTE = "僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"
#: G 建議的顯名格式（c7347720820；資料日由資料列填入；年份／版本號 NV，不自編）。⚠️ 待 G 精確顯名確認。
SOURCE_CREDIT_FMT = ("金融監督管理委員會證券期貨局 集中市場每日市場成交資訊（臺灣證券交易所）"
                     "｜資料日 {as_of}｜OGDL 第1版｜https://data.gov.tw/license")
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


def _is_str(v: object) -> bool:
    return type(v) is str


def format_points(value: object) -> str:
    """指數點數 → 顯示字串（`{:,.2f}`；負值保留「-」）。非有限／非數值／bool → ValueError（⛔ 補 0、⛔ 猜）。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("points 必須是數值")
    f = float(value)
    if not math.isfinite(f):
        raise ValueError("points 必須是有限數值")
    return f"{f:,.2f}"


def close_in_display_range(value: object) -> bool:
    """收盤指數是否在顯示範圍（沿用 `quote_view` 的具名範圍；超出＝單位／資料錯誤防線，由 L3 轉無法判定）。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    f = float(value)
    return math.isfinite(f) and CLOSE_DISPLAY_MIN <= f <= CLOSE_DISPLAY_MAX


def source_credit(as_of_iso: str) -> str:
    """來源顯名（G 建議格式；資料日由資料列填入）。"""
    if not _is_str(as_of_iso) or not _ISO_DATE_RE.fullmatch(as_of_iso):
        raise ValueError("as_of 必須是 YYYY-MM-DD")
    return SOURCE_CREDIT_FMT.format(as_of=as_of_iso)


@dataclass(frozen=True)
class OfficialMarketDayVM:
    """單日官方大盤資料的呈現契約。

    - 有值態（OK／STALE）：`close_text`／`change_text`／`as_of`／`fetched_at_text`／`source_text` 必備；STALE 另帶 `stale_days`（≥0 的 int）。
      **只有一根（單日）**；⛔ 成交量／成交金額／筆數欄位（單位官方未載，連欄位都不存在）。
    - 其餘態（MISSING／UNAVAILABLE／UNDETERMINABLE）：所有值欄位必為 None（缺值 ≠ 0；無法判定 ≠ 正常）。
    - `status_text` 由狀態決定（L0 固定表；OK 無、STALE＝既有「⚠ 過期 N 天」）。
    """
    state: FieldState | JudgementState
    close_text: str | None = None
    change_text: str | None = None
    as_of: str | None = None
    fetched_at_text: str | None = None
    source_text: str | None = None
    stale_days: int | None = None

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
                raise ValueError("source_text 必須是核准顯名格式（資料日與 as_of 一致）")
            if self.state is FieldState.STALE:
                if type(self.stale_days) is not int or self.stale_days < 0:
                    raise ValueError("STALE 必須帶 ≥0 的 stale_days")
            elif self.stale_days is not None:
                raise ValueError("OK 態不得帶 stale_days")
        else:
            if any(v is not None for v in values) or self.stale_days is not None:
                raise ValueError("缺值／失敗／無法判定態不得帶任何數值或日期（缺值不補 0）")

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
