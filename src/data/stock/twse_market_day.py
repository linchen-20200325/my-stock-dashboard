"""src/data/stock/twse_market_day.py — TWSE 官方 OpenAPI「大盤日成交資訊」與「加權指數日 OHLC」純解析／驗證（L1；零 production caller）。

用途
====
把 `twse_openapi_client` 取回的原始 bytes 解析成不可變結果，並以固定欄位交代
來源（source）／端點（endpoint_id）／抓取時間（fetched_at）／資料日（as_of）／狀態（state）／原因碼（reasons）。
**本檔不連網、不取時鐘、不落盤、不快取、不 import streamlit／requests／pandas**；所有「今天」「抓取時間」由呼叫端注入。

範圍（客戶核准「官方 API 取得方向及單次合法真資料讀取」；其餘＝HOLD）
==============================================================
永久排程、常駐 producer、公開、持久保存、歷史用途、正式 caller 皆**未批准**。本檔因此**不接 UI／L3**、
**不入 `src/data/stock/__init__.py` barrel**、**不掛 `@monitored`**、**不落盤**；
`tests/test_twse_openapi_no_production_caller.py` 以 AST＋文字掃描鎖死「除本檔與 `twse_openapi_client` 外沒有任何 production 檔引用它」。

兩個端點（官方 OpenAPI，欄位名依官方 JSON；以下為預期形狀，**遠端回應是否恆為此形狀屬 NV，不符一律整批 invalid_data**）
=====================================================================================================
- `exchangeReport/FMTQIK`（大盤每日成交資訊）：`Date`／`TradeVolume`／`TradeValue`／`Transaction`／`TAIEX`／`Change`。
- `indicesReport/MI_5MINS_HIST`（加權指數歷史 OHLC）：`Date`／`OpeningIndex`／`HighestIndex`／`LowestIndex`／`ClosingIndex`。

單位（⚠️ NV）
============
`UNITS_DECLARED_BY_OFFICIAL = False`：官方 JSON **沒有逐欄單位聲明**。網頁報表慣例為「股／元／筆」，但那是慣例、不是聲明。
因此欄名一律帶 `_raw`（`trade_volume_raw`／`trade_value_raw`／`transactions_raw`），指數欄以 `_points` 標示語意（指數點）。
**不換算、不補單位、不把股數與金額互相替代、不以任何慣例除數縮放。**（對照 CLAUDE.md §4.1：舊鏈曾把成交金額與股數輪流套同一「億」除數。）
數值型別：值可為「純數字字串」或 JSON 數字（排除 bool）；實際是哪一種屬 NV，兩者都收、輸出皆為 float。

資料日與可用時間（PIT）
=======================
`as_of`＝資料列 `Date`（民國 7 碼 → 西元），與 `fetched_at` 完全分離。**官方發布時點未知**——本檔**不推算 `available_at`、
不輸出任何 point-in-time 聲稱**。週末拒絕；**平日國定假日無法在此判斷**（無休市曆）。

驗證規則（fail closed：任一原因碼 → `STATE_INVALID_DATA`、`rows=()`；不 `fillna(0)`、不沉默 ffill、不自動 sort、不去重、不補列）
==========================================================================================================
1. 頂層須為 list、元素須為 dict；拒絕重複鍵、`NaN`／`Infinity`、科學記號 JSON 數字；UTF-8 嚴格解碼。
2. 缺鍵或未知鍵＝整批 invalid（原因碼只含固定字串，**不回顯遠端欄名／值**）。
3. `Date`：須為 `str`、嚴格 7 碼 ASCII 數字（不 strip）、民國年 ≥1、真實日曆日、非週末、不晚於「台北今日」（`today`）、不重複、**嚴格遞增（不自行排序）**。
4. 數值：純數字字串（`Change` 另允許單一前導 `+`／`-`）或 JSON 數字；空字串／`--`／`---`／`N/A`／null／千分位逗號／括號／科學記號一律拒絕。
   缺值**絕不變成 0**。非 `Change` 欄為負 → `<欄>_negative`。
5. FMTQIK：`TradeVolume==0` → `trade_volume_zero_suspect`（不當有效數字，整批 invalid）；`TAIEX≤0` → `taiex_close_not_positive`。
6. MI_5MINS_HIST：OHLC 任一 ≤0 → `<欄>_not_positive`；並檢 high≥low、low≤open≤high、low≤close≤high。
7. 空陣列 → `STATE_NO_DATA`（`n_rows_received=0`）。**輸出只含實際收到的列；無 lookback／padding 參數，不產生假 N 日 K。**

設計取捨（據實）：欄位層級問題（缺值、非數字、零量）也採「整批 invalid」而不是「該欄 None＋列保留」——與 `stock_latest_ohlcv`
的先例一致，避免下游拿到「看似 OK 卻有洞」的結果。代價：一個壞列會讓整個視窗不可用；視窗內其他日期的好資料不輸出。

配對（`pair_facts_and_ohlc`）
============================
只在**兩者皆 OK 且最新資料日相同**時配對，並對**所有共同日期**以 `math.isclose` 對帳 `FMTQIK.TAIEX` 與 `MI_5MINS_HIST.ClosingIndex`
（容差 `TAIEX_RECONCILE_ABS_TOL`＝小數 2 位精度的一半；`rel_tol=0`）。不符 → `STATE_INVALID_DATA`＋`taiex_close_mismatch`，**不擇一**。
最新資料日不同 → `STATE_NO_DATA`＋`pair_date_mismatch`，**不跨日取最近日**。任一側不可用 → 只回可用那一側的最新列＋原因碼。
輸出含兩個 `fetched_at`，**不宣稱「同一時刻」**。
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any

from shared.roc_calendar import roc_to_gregorian_year

# ── 端點／來源（固定字串；不含「已驗證」「即時」等字樣）─────────────────────
ENDPOINT_FMTQIK = "fmtqik"
ENDPOINT_MI_5MINS_HIST = "mi_5mins_hist"
ALL_ENDPOINTS = (ENDPOINT_FMTQIK, ENDPOINT_MI_5MINS_HIST)

SOURCE_FMTQIK = "TWSE:openapi/exchangeReport/FMTQIK"
SOURCE_MI_5MINS_HIST = "TWSE:openapi/indicesReport/MI_5MINS_HIST"
SOURCE_BY_ENDPOINT = {ENDPOINT_FMTQIK: SOURCE_FMTQIK, ENDPOINT_MI_5MINS_HIST: SOURCE_MI_5MINS_HIST}

#: 官方 JSON 是否逐欄聲明單位。False＝未聲明（見模組 docstring「單位」）；本檔因此不換算、不補單位。
UNITS_DECLARED_BY_OFFICIAL = False

#: 對帳容差（點）：兩端指數皆為小數 2 位 → 不同的兩值至少差 0.01；取其一半，`rel_tol=0`（刻意不放寬）。
TAIEX_RECONCILE_ABS_TOL = 0.005

# ── 狀態常數（比照 stock_latest_ohlcv）────────────────────────────────────
STATE_OK = "ok"
STATE_NO_DATA = "no_data"
STATE_FETCH_FAILED = "fetch_failed"
STATE_INVALID_DATA = "invalid_data"
ALL_STATES = (STATE_OK, STATE_NO_DATA, STATE_FETCH_FAILED, STATE_INVALID_DATA)

# ── error_code（固定短碼；非 OK 才有）──────────────────────────────────────
ERR_NO_DATA = "no_data"
ERR_INVALID_DATA = "invalid_data"
#: 抓取失敗短碼（與 `twse_openapi_client` 的 refused／rejected／transient 同值；本檔不 import 它，由測試鎖定兩邊一致）。
FETCH_ERROR_CODES = ("refused", "rejected", "transient")

# ── 原因碼（固定集合；不含遠端文字）────────────────────────────────────────
REASON_BODY_NOT_BYTES = "body_not_bytes"
REASON_UTF8_INVALID = "utf8_invalid"
REASON_JSON_INVALID = "json_invalid"            # 含重複鍵／NaN／Infinity／科學記號／過深巢狀
REASON_BODY_NOT_LIST = "body_not_list"
REASON_ROW_NOT_OBJECT = "row_not_object"
REASON_UNKNOWN_KEY = "unknown_key"
REASON_DATE_UNPARSEABLE = "date_unparseable"
REASON_DATE_WEEKEND = "date_weekend"
REASON_DATE_IN_FUTURE = "date_in_future"
REASON_DATE_DUPLICATE = "date_duplicate"
REASON_DATE_NOT_ASCENDING = "date_not_ascending"
REASON_TRADE_VOLUME_ZERO = "trade_volume_zero_suspect"
REASON_TAIEX_NOT_POSITIVE = "taiex_close_not_positive"
REASON_HIGH_BELOW_LOW = "high_below_low"
REASON_OPEN_OUTSIDE_RANGE = "open_outside_low_high"
REASON_CLOSE_OUTSIDE_RANGE = "close_outside_low_high"
# 配對
REASON_TAIEX_MISMATCH = "taiex_close_mismatch"
REASON_PAIR_DATE_MISMATCH = "pair_date_mismatch"
REASON_PAIR_FUTURE_DATE = "pair_date_in_future"


def reason_missing_key(key: str) -> str:
    """`missing_key_<官方欄名>`；官方欄名只來自本檔的固定常數，不來自遠端。"""
    return f"missing_key_{key}"


def reason_value(field: str, kind: str) -> str:
    """kind ∈ {'missing','not_numeric','negative','not_positive'} → 例如 `trade_volume_raw_missing`。"""
    return f"{field}_{kind}"


def reason_pair_side(side: str, state: str) -> str:
    """配對時某一側不可用：`facts_fetch_failed`／`ohlc_invalid_data`…（side ∈ {'facts','ohlc'}）。"""
    return f"{side}_{state}"


# ── 欄位表（官方欄名 → 輸出欄名）──────────────────────────────────────────
_KEY_DATE = "Date"
#: (官方欄名, 輸出欄名, 是否允許前導正負號)
_FMTQIK_FIELDS = (
    ("TradeVolume", "trade_volume_raw", False),
    ("TradeValue", "trade_value_raw", False),
    ("Transaction", "transactions_raw", False),
    ("TAIEX", "taiex_close_points", False),
    ("Change", "change_points", True),
)
_OHLC_FIELDS = (
    ("OpeningIndex", "open_points", False),
    ("HighestIndex", "high_points", False),
    ("LowestIndex", "low_points", False),
    ("ClosingIndex", "close_points", False),
)
_FIELDS_BY_ENDPOINT = {ENDPOINT_FMTQIK: _FMTQIK_FIELDS, ENDPOINT_MI_5MINS_HIST: _OHLC_FIELDS}

_DATE_LEN = 7
_UNSIGNED_NUM_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_SIGNED_NUM_RE = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")


# ── 結果型別 ────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class MarketFactsRow:
    """FMTQIK 單日列。單位未聲明（見模組 docstring）；全部是官方原值，未換算。

    R23.172 N-B6（**純新增、不改既有欄位語意**）：`taiex_close_raw_text`／`change_raw_text` 是這兩個欄位在 **JSON 解碼後的字串值**
    （官方給字串＝該字串；官方給 JSON 數字＝該數字的字面文字，如 `-0.0`、`21000.50`）。⚠️ 它**不是**位元組級原文（JSON 跳脫字元已被解碼；
    本層不保存回應位元組），也**不**聲稱與官方畫面逐字相同——只讓下游能回頭檢查 float 轉換**有沒有丟掉位數**（例如 `12.0000000000000004` → float `12.0`）。
    `compare=False`：不參與相等／雜湊，故既有以 float 欄位比對的行為與測試不變。手工建構（未經解析）時為 `None`。"""
    date: date
    trade_volume_raw: float
    trade_value_raw: float
    transactions_raw: float
    taiex_close_points: float
    change_points: float
    taiex_close_raw_text: str | None = field(default=None, compare=False)
    change_raw_text: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class IndexOhlcRow:
    """MI_5MINS_HIST 單日列（加權指數，點）。

    O-1b（客戶 r19 c7396754377 核准；**純新增、不改既有欄位語意**，仿 `MarketFactsRow`）：`open_raw_text`／`high_raw_text`／`low_raw_text` 是這三個欄位
    在 **JSON 解碼後的字串值**（官方給字串＝該字串；官方給 JSON 數字＝該數字的字面文字）。⚠️ 它**不是**位元組級原文，也**不**聲稱與官方畫面逐字相同——
    只讓下游能回頭檢查 float 轉換**有沒有丟掉位數**，並讓 L3 不走「只有 float」的顯示路徑（沒有字串值就 fail closed）。
    `compare=False`：不參與相等／雜湊，故既有以 float 欄位比對的行為與測試不變。手工建構（未經解析）時為 `None`。
    收盤欄（`close_points`）不帶字串值：畫面上的收盤取自 FMTQIK（帶字串值），本欄只用於與 FMTQIK 的 TAIEX 對帳（`math.isclose`，不顯示）。"""
    date: date
    open_points: float
    high_points: float
    low_points: float
    close_points: float
    open_raw_text: str | None = field(default=None, compare=False)
    high_raw_text: str | None = field(default=None, compare=False)
    low_raw_text: str | None = field(default=None, compare=False)


def _require_utc(dt: Any, label: str) -> datetime:
    if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"{label} must be a timezone-aware datetime")
    return dt.astimezone(timezone.utc)


@dataclass(frozen=True)
class TwseMarketDayResult:
    """單一端點的解析結果（不可變）。缺值一律不輸出，絕不補 0。

    - `state`：見狀態常數；只有 `STATE_OK` 的 `rows` 非空。
    - `endpoint_id`／`source`：固定字串。
    - `fetched_at`：抓取時間（UTC aware）。與 `as_of` 分離；不代表資料發布時間。
    - `as_of`：最後一列資料日（西元）；非 OK 為 None。
    - `rows`：實際收到、通過**本解析器的結構驗證**（非官方驗證，也不代表資料內容已被核實）、嚴格遞增的列；非 OK 為空 tuple。
    - `n_rows_received`：遠端回應頂層 list 的元素個數（如實，invalid 時也照報）；非 list 或無法解碼 → 0。
    - `reasons`：固定原因碼 tuple（去重、依首次出現順序）；`OK`、`NO_DATA`、`FETCH_FAILED` 皆為空（後兩者以 `error_code` 說明），只有 `INVALID_DATA` 非空。
    - `error_code`：固定短碼；只有 OK 為 None。
    """
    state: str
    endpoint_id: str
    source: str
    fetched_at: datetime
    as_of: date | None
    rows: tuple
    n_rows_received: int
    reasons: tuple[str, ...]
    error_code: str | None

    def __post_init__(self) -> None:
        if self.state not in ALL_STATES:
            raise ValueError("unknown state")
        if self.endpoint_id not in ALL_ENDPOINTS or self.source != SOURCE_BY_ENDPOINT[self.endpoint_id]:
            raise ValueError("endpoint_id/source mismatch")
        _require_utc(self.fetched_at, "fetched_at")
        if self.fetched_at.utcoffset() != timezone.utc.utcoffset(None):
            raise ValueError("fetched_at must be UTC")
        if self.state == STATE_OK:
            if not self.rows or self.as_of != self.rows[-1].date or self.reasons or self.error_code is not None:
                raise ValueError("inconsistent ok result")
        elif self.rows or self.as_of is not None or self.error_code is None:
            raise ValueError("inconsistent non-ok result")


# ── JSON 解碼 ──────────────────────────────────────────────────────────
class _Invalid(Exception):
    """內部用：帶固定原因碼；不外洩（外層轉成結果）。"""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _no_duplicate_keys(pairs):
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out


def _reject_constant(_name):
    raise ValueError("non-finite constant")


class _RawFloat(float):
    """JSON 小數 → float，並帶回該數字的字面文字（`raw_text`；N-B6）。數值行為與 float 完全相同。"""
    raw_text: str


class _RawInt(int):
    """JSON 整數 → int，並帶回該數字的字面文字（`raw_text`；N-B6）。數值行為與 int 完全相同。"""
    raw_text: str


def _strict_float(text: str) -> float:
    """JSON 小數：拒科學記號與非有限值（`1e999` 會被 float() 變成 inf）。回 `_RawFloat`（帶字面文字；數值＝`float(text)`）。"""
    if "e" in text or "E" in text:
        raise ValueError("exponent notation")
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("non-finite")
    out = _RawFloat(value)
    out.raw_text = text
    return out


def _strict_int(text: str) -> int:
    """JSON 整數：數值＝`int(text)`（超長數字仍由 Python 的整數轉換上限拒絕）；帶回字面文字。"""
    out = _RawInt(int(text))
    out.raw_text = text
    return out


def _raw_text_of(value: Any) -> str | None:
    """欄位值的「JSON 解碼後字串值」：字串→它自己；JSON 數字→字面文字；其他（bool／None／手工物件）→ None。⛔ 不由 float 反推。"""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (_RawFloat, _RawInt)):
        return value.raw_text
    return None


def _decode(raw: Any) -> object:
    if not isinstance(raw, (bytes, bytearray)):
        raise _Invalid(REASON_BODY_NOT_BYTES)
    try:
        text = bytes(raw).decode("utf-8")
    except UnicodeDecodeError:
        raise _Invalid(REASON_UTF8_INVALID) from None
    try:
        return json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_reject_constant,
                          parse_float=_strict_float, parse_int=_strict_int)
    except Exception:                                   # noqa: BLE001 — JSONDecodeError／ValueError／RecursionError：只留固定碼
        raise _Invalid(REASON_JSON_INVALID) from None


# ── 欄位解析 ──────────────────────────────────────────────────────────
def _parse_roc_date(value: Any) -> date | None:
    """嚴格 7 碼民國日（`YYYMMDD`）→ 西元 `date`；任何偏差（非 str／空白／全形／長度／無效日曆日）→ None。"""
    if not isinstance(value, str) or len(value) != _DATE_LEN or not value.isascii() or not value.isdigit():
        return None
    roc_year = int(value[:3])
    if roc_year < 1:
        return None
    try:
        return date(roc_to_gregorian_year(roc_year), int(value[3:5]), int(value[5:7]))
    except ValueError:
        return None


def _to_number(value: Any, signed: bool) -> tuple[float | None, str | None]:
    """→ (float, None) 或 (None, kind)；kind ∈ {'missing','not_numeric'}。絕不以 0 代替缺值。"""
    if value is None:
        return None, "missing"
    if isinstance(value, bool):
        return None, "not_numeric"
    if isinstance(value, str):
        if value == "":
            return None, "missing"
        if (_SIGNED_NUM_RE if signed else _UNSIGNED_NUM_RE).fullmatch(value) is None:
            return None, "not_numeric"
        try:
            num = float(value)
        except (ValueError, OverflowError):
            return None, "not_numeric"
    elif isinstance(value, (int, float)):
        try:
            num = float(value)
        except OverflowError:
            return None, "not_numeric"
    else:
        return None, "not_numeric"
    if not math.isfinite(num):
        return None, "not_numeric"
    return num, None


def _result(state: str, endpoint_id: str, fetched_at: datetime, n_received: int, error_code: str | None,
            reasons: tuple[str, ...] = (), rows: tuple = ()) -> TwseMarketDayResult:
    return TwseMarketDayResult(
        state=state, endpoint_id=endpoint_id, source=SOURCE_BY_ENDPOINT[endpoint_id],
        fetched_at=_require_utc(fetched_at, "fetched_at"),
        as_of=rows[-1].date if rows else None, rows=rows, n_rows_received=n_received,
        reasons=reasons, error_code=error_code)


def _check_today(today: Any) -> date:
    if isinstance(today, datetime) or not isinstance(today, date):
        raise ValueError("today must be a datetime.date (Taipei calendar day)")
    return today


def parse_market_day(endpoint_id: str, raw: Any, *, today: date, fetched_at: datetime) -> TwseMarketDayResult:
    """原始 bytes → `TwseMarketDayResult`。純函式：不連網、不取時鐘。

    Args:
        endpoint_id: `ENDPOINT_FMTQIK` 或 `ENDPOINT_MI_5MINS_HIST`；其他 → ValueError（呼叫端錯誤）。
        raw:         遠端回應主體 bytes（非 bytes → `STATE_INVALID_DATA`）。
        today:       台北日（`datetime.date`）；晚於它的資料日 → `date_in_future`。
        fetched_at:  抓取時間，須 tz-aware（轉 UTC 保存）；naive → ValueError。
    """
    if endpoint_id not in ALL_ENDPOINTS:
        raise ValueError("unknown endpoint_id")
    today = _check_today(today)
    fetched_at = _require_utc(fetched_at, "fetched_at")
    fields = _FIELDS_BY_ENDPOINT[endpoint_id]
    expected_keys = frozenset([_KEY_DATE] + [k for k, _o, _s in fields])

    try:
        payload = _decode(raw)
    except _Invalid as e:
        return _result(STATE_INVALID_DATA, endpoint_id, fetched_at, 0, ERR_INVALID_DATA, (e.code,))
    if not isinstance(payload, list):
        return _result(STATE_INVALID_DATA, endpoint_id, fetched_at, 0, ERR_INVALID_DATA, (REASON_BODY_NOT_LIST,))
    n_received = len(payload)
    if n_received == 0:
        return _result(STATE_NO_DATA, endpoint_id, fetched_at, 0, ERR_NO_DATA)

    reasons: list[str] = []

    def _add(code: str) -> None:
        if code not in reasons:
            reasons.append(code)

    rows: list = []
    seen: set[date] = set()
    prev: date | None = None
    for item in payload:
        if not isinstance(item, dict):
            _add(REASON_ROW_NOT_OBJECT)
            continue
        keys = frozenset(item.keys())
        if keys - expected_keys:
            _add(REASON_UNKNOWN_KEY)
        absent = [k for k in [_KEY_DATE] + [k for k, _o, _s in fields] if k not in keys]
        for k in absent:
            _add(reason_missing_key(k))
        if absent or keys - expected_keys:
            continue

        d = _parse_roc_date(item[_KEY_DATE])
        if d is None:
            _add(REASON_DATE_UNPARSEABLE)
        else:
            if d.weekday() >= 5:
                _add(REASON_DATE_WEEKEND)
            if d > today:
                _add(REASON_DATE_IN_FUTURE)
            if d in seen:
                _add(REASON_DATE_DUPLICATE)
            elif prev is not None and d < prev:
                _add(REASON_DATE_NOT_ASCENDING)
            seen.add(d)
            prev = d if prev is None or d > prev else prev

        vals: dict[str, float | None] = {}
        for key, out, signed in fields:
            num, kind = _to_number(item[key], signed)
            if kind is not None:
                _add(reason_value(out, kind))
            elif not signed and num < 0:                        # type: ignore[operator]
                _add(reason_value(out, "negative"))
                num = None
            vals[out] = num

        if endpoint_id == ENDPOINT_FMTQIK:
            if vals["trade_volume_raw"] == 0:
                _add(REASON_TRADE_VOLUME_ZERO)
            if vals["taiex_close_points"] is not None and vals["taiex_close_points"] <= 0:
                _add(REASON_TAIEX_NOT_POSITIVE)
        else:
            o, h, lo, c = (vals["open_points"], vals["high_points"], vals["low_points"], vals["close_points"])
            for out, v in (("open_points", o), ("high_points", h), ("low_points", lo), ("close_points", c)):
                if v is not None and v <= 0:
                    _add(reason_value(out, "not_positive"))
            if h is not None and lo is not None and h < lo:
                _add(REASON_HIGH_BELOW_LOW)
            if o is not None and ((lo is not None and o < lo) or (h is not None and o > h)):
                _add(REASON_OPEN_OUTSIDE_RANGE)
            if c is not None and ((lo is not None and c < lo) or (h is not None and c > h)):
                _add(REASON_CLOSE_OUTSIDE_RANGE)

        if d is not None and None not in vals.values():
            if endpoint_id == ENDPOINT_FMTQIK:
                rows.append(MarketFactsRow(date=d, **vals, taiex_close_raw_text=_raw_text_of(item["TAIEX"]),
                                           change_raw_text=_raw_text_of(item["Change"])))
            else:
                rows.append(IndexOhlcRow(date=d, **vals, open_raw_text=_raw_text_of(item["OpeningIndex"]),
                                         high_raw_text=_raw_text_of(item["HighestIndex"]), low_raw_text=_raw_text_of(item["LowestIndex"])))

    if reasons:
        return _result(STATE_INVALID_DATA, endpoint_id, fetched_at, n_received, ERR_INVALID_DATA, tuple(reasons))
    return _result(STATE_OK, endpoint_id, fetched_at, n_received, None, rows=tuple(rows))


def parse_fmtqik(raw: Any, *, today: date, fetched_at: datetime) -> TwseMarketDayResult:
    """FMTQIK（大盤每日成交資訊）。見 `parse_market_day`。"""
    return parse_market_day(ENDPOINT_FMTQIK, raw, today=today, fetched_at=fetched_at)


def parse_mi_5mins_hist(raw: Any, *, today: date, fetched_at: datetime) -> TwseMarketDayResult:
    """MI_5MINS_HIST（加權指數日 OHLC）。見 `parse_market_day`。"""
    return parse_market_day(ENDPOINT_MI_5MINS_HIST, raw, today=today, fetched_at=fetched_at)


def result_from_fetch(fetch: Any, *, today: date) -> TwseMarketDayResult:
    """把 `twse_openapi_client.OpenApiFetch`（以屬性讀取，不 import 它）轉成結果：失敗 → `STATE_FETCH_FAILED`；成功 → 解析。

    `fetch.error_code` 必須是 `FETCH_ERROR_CODES` 之一（否則 ValueError）；不回顯任何遠端文字。
    """
    endpoint_id = fetch.endpoint_id
    if endpoint_id not in ALL_ENDPOINTS:
        raise ValueError("unknown endpoint_id")
    if fetch.ok is True:
        return parse_market_day(endpoint_id, fetch.body, today=today, fetched_at=fetch.fetched_at)
    if fetch.ok is not False or fetch.error_code not in FETCH_ERROR_CODES:
        raise ValueError("bad fetch result")
    return _result(STATE_FETCH_FAILED, endpoint_id, _require_utc(fetch.fetched_at, "fetched_at"), 0, fetch.error_code)


# ── 配對 ──────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class PairedMarketDay:
    """FMTQIK 與 MI_5MINS_HIST 的配對結果（不可變）。

    - `STATE_OK`：兩側最新資料日相同、所有共同日期的 TAIEX 與 ClosingIndex 皆吻合；`facts`／`ohlc` 為該日兩列，`as_of`＝該日。
    - 其餘狀態：`as_of=None`；`facts`／`ohlc` 只可能是**某一側自己通過驗證的最新列**（原因碼說明為何沒配成），
      兩個欄位同時非 None 只出現在 `pair_date_mismatch`（各自的 `date` 不同；**不得當成同一日**）。
    - `facts_fetched_at`／`ohlc_fetched_at`：兩次抓取各自的 UTC 時間；**不宣稱同一時刻**。
    """
    state: str
    as_of: date | None
    facts: MarketFactsRow | None
    ohlc: IndexOhlcRow | None
    facts_source: str
    ohlc_source: str
    facts_fetched_at: datetime
    ohlc_fetched_at: datetime
    facts_n_rows_received: int
    ohlc_n_rows_received: int
    reasons: tuple[str, ...]
    error_code: str | None

    def __post_init__(self) -> None:
        if self.state not in ALL_STATES:
            raise ValueError("unknown state")
        if self.state == STATE_OK:
            if (self.facts is None or self.ohlc is None or self.as_of is None or self.reasons
                    or self.error_code is not None or self.facts.date != self.as_of or self.ohlc.date != self.as_of):
                raise ValueError("inconsistent ok pair")
        elif self.as_of is not None or self.error_code is None or not self.reasons:
            raise ValueError("inconsistent non-ok pair")


def _pair_check_arg(result: Any, endpoint_id: str) -> TwseMarketDayResult:
    if not isinstance(result, TwseMarketDayResult) or result.endpoint_id != endpoint_id:
        raise ValueError("pair_facts_and_ohlc: wrong argument type or endpoint")
    return result


def pair_facts_and_ohlc(facts: TwseMarketDayResult, ohlc: TwseMarketDayResult, *, today: date) -> PairedMarketDay:
    """見模組 docstring「配對」。純函式。`facts` 須為 FMTQIK 結果、`ohlc` 須為 MI_5MINS_HIST 結果，否則 ValueError。"""
    facts = _pair_check_arg(facts, ENDPOINT_FMTQIK)
    ohlc = _pair_check_arg(ohlc, ENDPOINT_MI_5MINS_HIST)
    today = _check_today(today)

    def _make(state: str, as_of, f_row, o_row, reasons: list[str], error_code: str | None) -> PairedMarketDay:
        return PairedMarketDay(
            state=state, as_of=as_of, facts=f_row, ohlc=o_row,
            facts_source=facts.source, ohlc_source=ohlc.source,
            facts_fetched_at=facts.fetched_at, ohlc_fetched_at=ohlc.fetched_at,
            facts_n_rows_received=facts.n_rows_received, ohlc_n_rows_received=ohlc.n_rows_received,
            reasons=tuple(reasons), error_code=error_code)

    f_ok, o_ok = facts.state == STATE_OK, ohlc.state == STATE_OK
    if not (f_ok and o_ok):
        reasons = []
        if not f_ok:
            reasons.append(reason_pair_side("facts", facts.state))
        if not o_ok:
            reasons.append(reason_pair_side("ohlc", ohlc.state))
        sides = [s for s in (facts, ohlc) if s.state != STATE_OK]
        if any(s.state == STATE_INVALID_DATA for s in sides):
            state, code = STATE_INVALID_DATA, ERR_INVALID_DATA
        elif any(s.state == STATE_FETCH_FAILED for s in sides):
            state = STATE_FETCH_FAILED
            code = next(s.error_code for s in sides if s.state == STATE_FETCH_FAILED)
        else:
            state, code = STATE_NO_DATA, ERR_NO_DATA
        return _make(state, None, facts.rows[-1] if f_ok else None, ohlc.rows[-1] if o_ok else None, reasons, code)

    f_last, o_last = facts.rows[-1], ohlc.rows[-1]
    if f_last.date > today or o_last.date > today:
        return _make(STATE_INVALID_DATA, None, None, None, [REASON_PAIR_FUTURE_DATE], ERR_INVALID_DATA)
    if f_last.date != o_last.date:
        return _make(STATE_NO_DATA, None, f_last, o_last, [REASON_PAIR_DATE_MISMATCH], ERR_NO_DATA)

    o_by_date = {r.date: r for r in ohlc.rows}
    for fr in facts.rows:
        orow = o_by_date.get(fr.date)
        if orow is not None and not math.isclose(fr.taiex_close_points, orow.close_points,
                                                  rel_tol=0.0, abs_tol=TAIEX_RECONCILE_ABS_TOL):
            return _make(STATE_INVALID_DATA, None, None, None, [REASON_TAIEX_MISMATCH], ERR_INVALID_DATA)
    return _make(STATE_OK, f_last.date, f_last, o_last, [], None)
