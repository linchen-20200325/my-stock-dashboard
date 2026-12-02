"""「大盤當日資料」區塊的畫面契約（O-1a；L0；純離線、無 I/O、無時鐘、零 streamlit、不 import `datetime`）。

客戶已核准 O-1a（市場頁新增獨立區塊）：僅 FMTQIK 一端點、單次明示按鈕、顯示**官方收盤指數**與**官方 `Change` 點數原值**、
資料日／抓取時間／來源顯名；**僅單日、不含走勢**；**不顯示成交量／成交金額**（官方 JSON 無逐欄單位聲明＝單位 NV，本契約**沒有**對應欄位）；
不自行比較、不算漲跌幅、不與舊 Yahoo 卡混算、不拼 OHLC、不做日 K；不冒稱「即時」「最新」「已更新」；缺值／失敗固定句、**絕不補 0**。

本檔只定義契約與固定文案；**不接線**（view／feed 的接線由另一位整合者負責）。

═══ 狀態（5 態；比照 `quote_view.QuoteViewState` 的「單一用途枚舉」先例，**不**動 `FieldState` 的五態）═══
- `NOT_READ`   ：尚未按按鈕（灰；只畫標題＋說明＋「尚未讀取」）。
- `OK`         ：有官方數字（收盤指數、漲跌點數、資料日、抓取時間、來源；⛔ 其他欄位）。
- `MISSING`    ：沒有可顯示的數字，但**不是系統故障**（官方回空、或回傳內容未通過檢查）→ 「⬜ 資料未備」家族；⛔ 顯示 0。
- `FAILED`     ：讀取本身失敗（來源暫時失敗／來源拒絕／請求未送出／未預期錯誤）→ 「讀取失敗」家族。
- `NOT_ENABLED`：功能未啟用，或不符「僅限本機」前提（旗標關／非 POSIX／連線不是 loopback／託管環境）→ 灰色說明，**未讀取**。
`rejected`／`refused`（來源拒絕／請求未送出）一律是 `FAILED`，**⛔ 不得**畫成 `NOT_ENABLED`（那會把真失敗說成「還沒開」）；
`invalid_data`（內容未通過檢查）是 `MISSING`，**⛔ 不給「請稍後再試」**（重試無益）。

═══ 固定文案（⚠️ 候選＝總管逐字核准以外、由實作者自擬者；標「候選」者待 Copy Gate／客戶確認）═══
逐字核准（總管 R23.162 c7352046385 / P 線框）：區塊標題、按鈕文字、「收盤指數」「漲跌點數」「（官方原值）」「資料日」、
「僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。」、缺值「⬜ 資料未備」、失敗「讀取失敗」。
候選：`NOTICE_*` 中除上列外的各句、`MEMO_NOTE`、`NOTICE_NOT_READ`、`MARKET_DAY_SOURCE_TEXT` 的「｜OGDL 第1版」段（見下）。

⚠ **來源顯名待 G 精確定案**：`MARKET_DAY_SOURCE_TEXT` 是**全站唯一**的來源顯名字串（改一處即可）。目前採 P 線框草稿原句
「臺灣證券交易所開放資料（FMTQIK）｜OGDL 第1版」；**提供機關／資料集編號／OGDL 版本／連結須由 G 精確顯名**——
其中「第1版」未經本實作者查證（NV），不得補年份或其他版本號。草稿中的「〔顯名待 G 精確定案〕」是**給人看的待辦註記，不是畫面文案**，
故不進常數（避免把待辦字樣印到畫面上）。

═══ 顯示格式（固定）═══
- 收盤指數：千分位＋2 位小數（例 `23,456.78`），單位「點」由呈現層附加。官方 `TAIEX>0` 已由 L1 驗證；本契約再驗「有限、>0」。
- 漲跌點數：官方原值，**保留正負號**：正數前置 `+`、負數前置 `-`（ASCII）、零為 `0.00`；**不加「漲」「跌」字、不上色**。
  （⚠️ `+` 是顯示慣例：L1 解析後已無法分辨官方字串有沒有 `+`；數值與符號語意不變。NV：官方原字串是否帶 `+`。）
- 超過 2 位小數的值**不顯示**（raise；⛔ 靜默四捨五入成「官方原值」）；L3 把它歸為 `invalid_data`。
- 數字文字只允許兩種固定形狀（`__post_init__` 以 regex 強制）；任何其他形狀 → raise（不顯示、不補值）。
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from enum import Enum

from shared.ui2_contract.local_lookup_result import TEXT_FETCHED_AT_TAIPEI_FMT
from shared.ui2_contract.quote_view import NOTICE_TEXT, QuoteViewState, is_valid_iso_date
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY

# ── 逐字核准文案 ─────────────────────────────────────────────────────────
MARKET_DAY_TITLE = "大盤當日資料（證交所開放資料，僅本機單次讀取）"
MARKET_DAY_BUTTON_LABEL = "讀取一次大盤資料"
LABEL_CLOSE = "收盤指數"
LABEL_CHANGE = "漲跌點數"
LABEL_AS_OF = "資料日"
UNIT_POINTS = "點"
NOTE_OFFICIAL_RAW = "（官方原值）"
MARKET_DAY_SCOPE_TEXT = "僅單日，不含走勢；成交量與成交金額單位官方未載，不顯示。"
NOTICE_MISSING = TEXT_MISSING_NOT_READY                           # 「⬜ 資料未備」（既有 L1 字樣；不新增第二套）
NOTICE_FAILED = "讀取失敗"

#: ⚠ 來源顯名（全站唯一；待 G 精確定案，見模組 docstring）。⛔ 在別處重複這串字。
MARKET_DAY_SOURCE_TEXT = "來源：臺灣證券交易所開放資料（FMTQIK）｜OGDL 第1版"

# ── 候選文案（⚠️ 待 Copy Gate／客戶確認）──────────────────────────────────
NOTICE_NOT_READ = "尚未讀取"
MEMO_NOTE = "此為本程序先前同日讀取的結果，未重新讀取"
NOTICE_INVALID_DATA = f"{TEXT_MISSING_NOT_READY}（官方回傳內容未通過檢查，不顯示數字）"
#: 沿用 `quote_view` 既有的「讀取失敗，請稍後再試」（不新增第二套）。
NOTICE_TRANSIENT = NOTICE_TEXT[QuoteViewState.FETCH_FAILED] or ""
NOTICE_REJECTED = f"{NOTICE_FAILED}（來源拒絕此次請求，不重試）"
NOTICE_REFUSED = f"{NOTICE_FAILED}（此次請求未送出）"
NOTICE_FETCH_ERROR = NOTICE_FAILED
NOTICE_BAD_REQUEST = f"{NOTICE_FAILED}（請求條件不符，未讀取）"
NOTICE_DISABLED = "此功能僅限本機啟用後使用，目前未啟用，未讀取"
NOTICE_PROOF_FAILED = "此功能僅限本機使用；目前連線不符，未讀取"
NOTICE_HOSTED = "此功能僅限本機使用；此環境不提供，未讀取"

# ── 原因代碼（封閉集合；L3 結果碼的子集；L0 只認這些固定字串）──────────────────
REASON_DISABLED = "disabled"
REASON_PROOF_FAILED = "proof_failed"
REASON_HOSTED = "hosted"
REASON_NO_DATA = "no_data"
REASON_INVALID_DATA = "invalid_data"
REASON_REJECTED = "rejected"
REASON_REFUSED = "refused"
REASON_TRANSIENT = "transient"
REASON_FETCH_ERROR = "fetch_error"
REASON_BAD_REQUEST = "bad_request"


class MarketDayState(str, Enum):
    NOT_READ = "market_day_not_read"
    OK = "market_day_ok"
    MISSING = "market_day_missing"
    FAILED = "market_day_failed"
    NOT_ENABLED = "market_day_not_enabled"


#: 原因 → (狀態, 固定句)。⛔ 回顯遠端文字、例外原文、路徑、URL。
REASON_TABLE: dict[str, tuple[MarketDayState, str]] = {
    REASON_DISABLED: (MarketDayState.NOT_ENABLED, NOTICE_DISABLED),
    REASON_PROOF_FAILED: (MarketDayState.NOT_ENABLED, NOTICE_PROOF_FAILED),
    REASON_HOSTED: (MarketDayState.NOT_ENABLED, NOTICE_HOSTED),
    REASON_NO_DATA: (MarketDayState.MISSING, NOTICE_MISSING),
    REASON_INVALID_DATA: (MarketDayState.MISSING, NOTICE_INVALID_DATA),
    REASON_REJECTED: (MarketDayState.FAILED, NOTICE_REJECTED),
    REASON_REFUSED: (MarketDayState.FAILED, NOTICE_REFUSED),
    REASON_TRANSIENT: (MarketDayState.FAILED, NOTICE_TRANSIENT),
    REASON_FETCH_ERROR: (MarketDayState.FAILED, NOTICE_FETCH_ERROR),
    REASON_BAD_REQUEST: (MarketDayState.FAILED, NOTICE_BAD_REQUEST),
}
ALL_REASONS = tuple(REASON_TABLE)

#: ⚠️ 候選文案（待 Copy Gate）：L3 對 `no_data`／`invalid_data` 套「行程內短冷卻」後，冷卻期內再按＝**不發請求**，回與原結果碼一致的固定句＋此句。
NOTICE_COOLDOWN_SUFFIX = "短時間內不重複讀取"
NOTICE_NO_DATA_COOLDOWN = f"{NOTICE_MISSING}（{NOTICE_COOLDOWN_SUFFIX}）"
NOTICE_INVALID_DATA_COOLDOWN = f"{TEXT_MISSING_NOT_READY}（官方回傳內容未通過檢查，不顯示數字；{NOTICE_COOLDOWN_SUFFIX}）"
#: 只有「缺值」兩個原因有冷卻版（transient／rejected／refused 走 L1 既有冷卻，文案不變）。
COOLDOWN_TABLE: dict[str, tuple[MarketDayState, str]] = {
    REASON_NO_DATA: (MarketDayState.MISSING, NOTICE_NO_DATA_COOLDOWN),
    REASON_INVALID_DATA: (MarketDayState.MISSING, NOTICE_INVALID_DATA_COOLDOWN),
}

_CLOSE_RE = re.compile(r"[1-9][0-9]{0,2}(?:,[0-9]{3})*\.[0-9]{2}")                         # 正、非 0.xx 起頭（指數 ≥ 1.00）
_CHANGE_RE = re.compile(r"0\.00|[+-](?!0\.00\Z)(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)\.[0-9]{2}")        # 零只有「0.00」一種寫法（無 ±0.00）
_FETCHED_PARTS = TEXT_FETCHED_AT_TAIPEI_FMT.split("{stamp}")                                  # 與 F7 同一格式的唯一來源
_FETCHED_RE = re.compile(re.escape(_FETCHED_PARTS[0]) + r"([0-9]{4}-[0-9]{2}-[0-9]{2}) ([0-9]{2}):([0-9]{2})" + re.escape(_FETCHED_PARTS[1]))


def _fetched_at_text_ok(text: object) -> bool:
    """抓取時間文字：固定格式＋**日期時間有效**（如 `2026-13-45 99:99` 拒絕）。"""
    m = _FETCHED_RE.fullmatch(text) if isinstance(text, str) else None
    return m is not None and is_valid_iso_date(m.group(1)) and int(m.group(2)) < 24 and int(m.group(3)) < 60


def _finite_number(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:                                                                    # 大到無法轉成浮點的 int（如 10**400）
        return False


#: 官方指數與點數皆為小數 2 位（與 L1 解析器的對帳容差同一假設）；超過 2 位小數的值**不得被靜默四捨五入**成「官方原值」。
_TWO_DP_TOL = 1e-6


def _is_two_decimals(value: float) -> bool:
    return abs(value * 100 - round(value * 100)) <= _TWO_DP_TOL


def format_close(close_points: object) -> str:
    """官方收盤指數 → 千分位＋2 位小數。非數字／bool／非有限／≤0 → ValueError（⛔ 補值）。"""
    if not _finite_number(close_points) or close_points <= 0:
        raise ValueError("收盤指數必須是有限正數")
    if not _is_two_decimals(float(close_points)):
        raise ValueError("收盤指數超過 2 位小數，不顯示（不靜默四捨五入）")
    text = f"{float(close_points):,.2f}"
    if _CLOSE_RE.fullmatch(text) is None:                                                   # 例如 <1.00 或極端大數的怪形狀
        raise ValueError("收盤指數超出顯示形狀")
    return text


def format_change(change_points: object) -> str:
    """官方漲跌點數 → 保留正負號（正 `+`、負 `-`、零 `0.00`；不加「漲」「跌」字）。非數字／bool／非有限 → ValueError。"""
    if not _finite_number(change_points):
        raise ValueError("漲跌點數必須是有限數")
    if not _is_two_decimals(float(change_points)):
        raise ValueError("漲跌點數超過 2 位小數，不顯示（不靜默四捨五入）")
    text = f"{abs(float(change_points)):,.2f}"
    if text == "0.00":
        return "0.00"                                                                       # 含 -0.0 與四捨五入後為零
    return ("-" if change_points < 0 else "+") + text


@dataclass(frozen=True)
class MarketDayVM:
    """市場頁「大盤當日資料」區塊的 View Model（不可變）。**沒有**任何成交量／成交金額欄位（單位 NV，客戶核准不顯示）。

    - 固定文案欄（`title_text`／`button_label`／`scope_text`）必須等於本檔常數（SSOT；防呼叫端改字）。
    - `OK`：`close_text`／`change_text`／`as_of`／`fetched_at_text`／`source_text` 全有且格式固定；`notice` 只可為 None 或 `MEMO_NOTE`
      （`from_memo=True` 時必為 `MEMO_NOTE`：資料來自本程序先前同日讀取，`fetched_at_text` 是**原本**的抓取時間，⛔ 稱「剛取得」）。
    - 其餘態：⛔ 任何數字／資料日／抓取時間／來源；`notice` 必為固定句（`NOT_READ`＝`NOTICE_NOT_READ`；其餘＝`REASON_TABLE`），`from_memo=False`。
    """
    state: MarketDayState
    close_text: str | None = None
    change_text: str | None = None
    as_of: str | None = None
    fetched_at_text: str | None = None
    source_text: str | None = None
    notice: str | None = None
    from_memo: bool = False
    title_text: str = MARKET_DAY_TITLE
    button_label: str = MARKET_DAY_BUTTON_LABEL
    scope_text: str = MARKET_DAY_SCOPE_TEXT

    def __post_init__(self) -> None:
        if not isinstance(self.state, MarketDayState):
            raise TypeError("MarketDayVM.state 必須是 MarketDayState")
        if (self.title_text, self.button_label, self.scope_text) != (MARKET_DAY_TITLE, MARKET_DAY_BUTTON_LABEL, MARKET_DAY_SCOPE_TEXT):
            raise ValueError("固定文案不得改寫")
        if type(self.from_memo) is not bool:
            raise TypeError("from_memo 必須是 bool")
        values = (self.close_text, self.change_text, self.as_of, self.fetched_at_text, self.source_text)
        if self.state is MarketDayState.OK:
            if any(v is None or not isinstance(v, str) for v in values):
                raise ValueError("OK 態必須五個值皆有")
            if _CLOSE_RE.fullmatch(self.close_text) is None or _CHANGE_RE.fullmatch(self.change_text) is None:
                raise ValueError("數字文字形狀不合固定格式")
            if not is_valid_iso_date(self.as_of):
                raise ValueError("as_of 必須是有效 ISO 日期")
            if not _fetched_at_text_ok(self.fetched_at_text) or self.source_text != MARKET_DAY_SOURCE_TEXT:
                raise ValueError("抓取時間／來源文字不合固定格式")
            want = MEMO_NOTE if self.from_memo else None
            if self.notice != want:
                raise ValueError("OK 態的 notice 只可為 None（新讀取）或 MEMO_NOTE（行程內同日結果）")
            return
        if any(v is not None for v in values) or self.from_memo:
            raise ValueError(f"{self.state.value} 態不得帶數字／資料日／抓取時間／來源／memo 旗標（缺值不補）")
        if self.state is MarketDayState.NOT_READ:
            if self.notice != NOTICE_NOT_READ:
                raise ValueError("NOT_READ 態的 notice 必為固定句")
            return
        if (self.state, self.notice) not in set(REASON_TABLE.values()) | set(COOLDOWN_TABLE.values()):
            raise ValueError("非 OK 態的 notice 必須是 REASON_TABLE／COOLDOWN_TABLE 的固定句，且與狀態相符")


def build_not_read_vm() -> MarketDayVM:
    """尚未按按鈕。"""
    return MarketDayVM(state=MarketDayState.NOT_READ, notice=NOTICE_NOT_READ)


def build_non_ok_vm(reason: str, *, cooldown: bool = False) -> MarketDayVM:
    """原因代碼 → 固定句 VM。未知代碼 → ValueError（⛔ 把未知失敗當成功或當成某個預設態）。

    `cooldown=True`：L3 行程內短冷卻命中（未發請求）的版本，只有 `no_data`／`invalid_data` 有；其他原因 → ValueError。"""
    if not isinstance(reason, str) or reason not in REASON_TABLE or type(cooldown) is not bool:
        raise ValueError("未知的原因代碼")
    if cooldown:
        if reason not in COOLDOWN_TABLE:
            raise ValueError("此原因沒有冷卻版文案")
        state, notice = COOLDOWN_TABLE[reason]
    else:
        state, notice = REASON_TABLE[reason]
    return MarketDayVM(state=state, notice=notice)


def build_ok_vm(*, close_points: object, change_points: object, as_of: str, fetched_at_text: str,
                from_memo: bool = False) -> MarketDayVM:
    """官方兩個數字（float）＋資料日（ISO 字串）＋抓取時間文字 → OK VM。任何不合 → ValueError（呼叫端須走 invalid_data，⛔ 補值）。

    `fetched_at_text` 由呼叫端以 `local_lookup_result.format_taipei_fetched_at_text` 取得（台北時間）；本檔不換算時區。
    """
    return MarketDayVM(
        state=MarketDayState.OK, close_text=format_close(close_points), change_text=format_change(change_points),
        as_of=as_of, fetched_at_text=fetched_at_text, source_text=MARKET_DAY_SOURCE_TEXT,
        notice=MEMO_NOTE if from_memo else None, from_memo=from_memo)
