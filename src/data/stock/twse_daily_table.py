"""src/data/stock/twse_daily_table.py — TWSE 11549「上市個股日成交資訊」**全市場單日平表**解析（L1；R23.91／R23.92；**暫定介面，待 B／P 鎖定後可能改名**）。

把「呼叫端已取得的官方 CSV 位元組」解析成**有可驗上界**的精確平表：`rows`＝`代號(str)→7 元素 tuple`（只含精確標量）＋單一 `as_of`（精確 `date`），
可直接當單槽公開表快取（L3，`src/services` 下）`fetch_and_store` 的 fetch 回傳（見 `table_fetch_result`），並以 `lookup_twse_daily_ohlcv` 取單一代號的
`TwseDailyOhlcv`（**既有型別**，可直接餵 `assemble_twse_source_facts`）。
⛔ 本檔**只解析＋驗證**：不取數、不讀檔、不連網、不取時鐘、不讀環境變數、不快取、不印 log、無全域可變狀態、不 import streamlit／requests。

═══ 重用／新增決定（R23.91 步驟 1，唯讀查證後）═══
- 既有 `parse_twse_daily_ohlcv_csv(file_bytes, symbol, …)` **只解單一代號**，且其「儲存格形狀預濾／民國日期／缺值標記」是**底線私有函式**（不得跨檔 import；
  不得改 B 的檔），故**無法**直接產出全表。本檔**不複製**那套規則：每一列把「必備 7 欄的原始儲存格」重新寫成**最小單列 CSV**，**呼叫既有公開函式**
  `parse_twse_daily_ohlcv_csv` 取得該代號的判定（表頭／民國日期／無千分位／缺值標記／無成交價判定／`validate_ohlcv_frame` 全部沿用，一個字不重寫）。
  代價＝每列約 0.4 毫秒（實測 0.42；上限 10,000 列≈4 秒），換得**與單代號解析器逐列同判定**（差分測試鎖定）。
- 沿用的具名常數（自 `twse_daily_ohlcv`）：`MAX_FILE_BYTES`（2 MiB）、`REQUIRED_COLUMNS`、`COLUMN_*`、`MARKET_TWSE`、`SOURCE_LABEL`、`ATTRIBUTION`、
  `REASON_*`、`TODAY_TYPE_MESSAGE`、`FETCHED_AT_TYPE_MESSAGE`。B 另有的「呼叫端有限等待」工具與其常數檔只管**等待時間與工作緒數**，
  與表大小無關，沒有可沿用的大小上限。
- 新增：`MAX_TABLE_DATA_ROWS`（10,000；**L1 不得 import L3 快取常數**，故自有具名常數並由測試釘住 ≤ 該快取的 `MAX_TABLE_ROWS`）、
  `ROW_ELEMENT_COUNT`（7；測試釘住 ≤ 快取 `MAX_ROW_ELEMENTS`）、`MAX_TABLE_NODES`。`twse_daily_ohlcv.MAX_DATA_ROWS`（50,000）**大於**快取上限，不能用。

═══ 呼叫端契約（CPU 成本）═══
本檔是同步純 CPU 解析：最壞（10,000 列）約 3.5～4.6 秒（沙箱量測，非保證）。**不得在 Streamlit 主執行緒直接呼叫**；須經「有限等待的工作緒包裝」
（具體工具由 B 整合決定）或僅離線使用。本檔自身不起執行緒、不計時、不取時鐘。

═══ 可驗上界（具名常數；超限一律固定去敏碼拒絕，絕不截斷靜默）═══
- 檔案位元組 ≤ `MAX_FILE_BYTES`（複製前先擋）；資料列數（不含表頭、含代號不合法而略過的列）≤ `MAX_TABLE_DATA_ROWS`，**多 1 列即 `too_many_rows`，不處理超限之後的列**；
  每列元素數＝`ROW_ELEMENT_COUNT`；總節點數 ≤ `MAX_TABLE_NODES`＝`MAX_TABLE_DATA_ROWS × (ROW_ELEMENT_COUNT + 1)`（每列＝1 個鍵＋各元素，平表深度 1）。
  每列最小單列 CSV 只含 7 個必備儲存格，全檔重寫總量 ≤ 檔案位元組，不會因寬表頭放大。

═══ 列值版面（`ROW_FIELDS`；全為精確標量）═══
`(date | None, open | None, high | None, low | None, close | None, volume_shares | None, flags: str)`：
- `flags == ""`＝該列通過單代號解析器的全部驗證：日期為精確 `date`，四價為有限正 `float`，成交股數為有限非負 `float`（**與 `OhlcvRow` 同欄同型**）。
- `flags != ""`＝該列**被單代號解析器判為 `invalid_data`**：前六欄**全為 `None`**（缺值≠0；**不補 0、不留部分值**），`flags` 為其固定原因碼以 `|` 串接
  （例如 `no_trade_price`＝四價全空／`--`＝停牌或當日無成交價；`open_missing|…`；`date_missing`）。**列仍保留**，查詢回該碼，不當成「不在檔內」。
  ⚠️ 無法保留這類列的資料日與成交股數（原解析器對 invalid 列也不回傳）；這是**有意的資訊損失**，不是補值。

═══ 表層級規則（**與單代號解析器的有意差異**，皆 fail closed）═══
1. **重複代號→整表拒絕**（`duplicate_symbol_rows`；不折疊、不取第一筆）。單代號解析器只對「被查的那個代號」拒絕；全表無法逐代號隔離，故整表拒。
2. **結構性錯誤→整表拒絕**：代號合法的列其欄數與表頭不符（`row_length_mismatch`）、CSV 方言錯誤（`csv_malformed`）、重複欄名、缺必備欄。
3. **`as_of`＝所有 `flags == ""` 的列的共同資料日**。這些列日期不一致→`date_inconsistent`（不猜、不取最大）；沒有任何可用列→`as_of_unavailable`
   （若有列的原因含 `date_missing` 則同時列出 `date_missing`）。**不得**以 `today`／`fetched_at` 代替缺的資料日。
4. **代號不合法的列（`parse_ticker_input` 回 None，例如權證／空白）不入表**，只計入 `n_skipped_rows`（不是靜默：計數可見；它們本來就不能被查）。
5. 全檔 0 資料列→`no_data`（`no_data_rows`）；有資料列但全被略過→`no_data`（`no_symbol_rows`）。
6. 任何非預期例外（含單列解析）→固定碼 `row_parse_failed`／`table_parse_failed`，**不帶原文**；`BaseException`（中斷）不吞。

═══ 【NV】（沿 `twse_daily_ohlcv` 的 12 項 NV 全部不變；本檔新增）═══
- 整檔是否「全列同日」＝**未以官方實檔驗證**；若實檔含混合日期，本檔會以 `date_inconsistent` 拒絕整表（不是放行）。
- 官方檔是否出現重複代號、欄數不齊的列＝NV；出現即整表拒。
- 不宣稱與真檔相容；僅以合成表頭契約（`twse_daily_ohlcv` 的中文表頭）驗證。
"""
from __future__ import annotations

import csv
import io
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from types import MappingProxyType

from shared.ui2_contract.target_selection import parse_ticker_input
from src.data.stock.stock_latest_ohlcv import (
    ERR_INVALID_DATA,
    ERR_INVALID_SYMBOL,
    ERR_NO_DATA,
    STATE_INVALID_DATA,
    STATE_INVALID_SYMBOL,
    STATE_NO_DATA,
    STATE_OK,
    OhlcvRow,
    reason_missing_column,
)
from src.data.stock.twse_daily_ohlcv import (
    ATTRIBUTION,
    COLUMN_CODE,
    FETCHED_AT_TYPE_MESSAGE,
    MARKET_TWSE,
    MAX_FILE_BYTES,
    REASON_CONTAINS_NUL,
    REASON_CSV_MALFORMED,
    REASON_DATE_MISSING,
    REASON_DUPLICATE_COLUMN,
    REASON_DUPLICATE_SYMBOL_ROWS,
    REASON_EMPTY_FILE,
    REASON_ENCODING_NOT_UTF8,
    REASON_FILE_TOO_LARGE,
    REASON_INPUT_NOT_BYTES,
    REASON_NO_DATA_ROWS,
    REASON_ROW_LENGTH_MISMATCH,
    REASON_SYMBOL_NOT_IN_FILE,
    REASON_TOO_MANY_ROWS,
    REQUIRED_COLUMNS,
    SOURCE_LABEL,
    TODAY_TYPE_MESSAGE,
    TwseDailyOhlcv,
    parse_twse_daily_ohlcv_csv,
)

# ── 具名上界 ────────────────────────────────────────────────────────────
#: 資料列上限（不含表頭；含因代號不合法而略過的列）；剛好等於允許，多 1 即拒。≤ 單槽快取的 `MAX_TABLE_ROWS`（測試釘住；L1 不 import L3）。
MAX_TABLE_DATA_ROWS: int = 10_000
#: 列值版面（全為精確標量）。
ROW_FIELDS = ("date", "open", "high", "low", "close", "volume_shares", "flags")
ROW_ELEMENT_COUNT: int = len(ROW_FIELDS)
#: 總節點數上界＝每列 1 個鍵＋各元素（平表深度 1）。
MAX_TABLE_NODES: int = MAX_TABLE_DATA_ROWS * (ROW_ELEMENT_COUNT + 1)
_CODEC = "utf-8-sig"
FLAG_SEPARATOR = "|"
#: `flags` 欄的長度上界與詞彙（固定原因碼＝小寫 ASCII snake_case，以 `|` 串接）。
MAX_FLAGS_CHARS: int = 512
_FLAGS_RE = re.compile(r"[a-z0-9_]+(?:\|[a-z0-9_]+)*")

# ── 本檔新增的固定原因碼（其餘沿 `twse_daily_ohlcv.REASON_*`）──────────────────────
REASON_DATE_INCONSISTENT = "date_inconsistent"
REASON_AS_OF_UNAVAILABLE = "as_of_unavailable"
REASON_NO_SYMBOL_ROWS = "no_symbol_rows"
REASON_ROW_PARSE_FAILED = "row_parse_failed"
REASON_TABLE_PARSE_FAILED = "table_parse_failed"
REASON_TABLE_ROW_INVALID = "table_row_invalid"
REASON_ROW_DATE_MISMATCH = "row_date_mismatch"

MSG_TABLE_NOT_OK = "table is not in state ok"
MSG_ROWS_TYPE = "rows must be a dict or a read-only mapping view of one"
MSG_AS_OF_TYPE = "as_of must be an exact datetime.date"
_STATES = (STATE_OK, STATE_NO_DATA, STATE_INVALID_DATA)


def _aware(x: object) -> bool:
    return isinstance(x, datetime) and x.tzinfo is not None and x.utcoffset() is not None


def _exact_float(x: object) -> bool:
    return type(x) is float and math.isfinite(x)


def _row_shape_ok(row: object) -> bool:
    """列值版面（見模組 docstring）：精確 tuple、7 元素、精確標量；flags==""→全值有效且價為正；flags!=""→前六欄全 None。"""
    if type(row) is not tuple or len(row) != ROW_ELEMENT_COUNT:
        return False
    d, o, h, lo, c, v, flags = row
    if type(flags) is not str:
        return False
    if flags:
        return all(x is None for x in row[:6]) and len(flags) <= MAX_FLAGS_CHARS and _FLAGS_RE.fullmatch(flags) is not None
    if type(d) is not date or not all(_exact_float(x) for x in (o, h, lo, c, v)):
        return False
    return all(x > 0 for x in (o, h, lo, c)) and v >= 0


@dataclass(frozen=True)
class TwseDailyTable:
    """【暫定介面】全市場單日平表。OK 時 `rows` 為唯讀映射（`MappingProxyType` 包一個 dict）＋精確 `as_of`；非 OK 時無資料、必有固定碼。

    - `n_data_rows`：資料列總數（含略過）；`n_rows_kept`＝`len(rows)`；`n_skipped_rows`：代號不合法而不入表的列數（可見，不靜默）；
      `n_flagged_rows`：入表但 `flags != ""` 的列數（含停牌／無成交價）。
    - `source`／`attribution`／`market`：固定顯名字串（沿 `twse_daily_ohlcv`）；`fetched_at`：呼叫端傳入，原樣。
    """
    state: str
    as_of: date | None
    rows: Mapping[str, tuple]
    fetched_at: datetime | None
    error_code: str | None
    reasons: tuple[str, ...]
    n_data_rows: int
    n_skipped_rows: int
    n_flagged_rows: int
    market: str = field(default=MARKET_TWSE, init=False)
    source: str = field(default=SOURCE_LABEL, init=False)
    attribution: str = field(default=ATTRIBUTION, init=False)

    def __post_init__(self) -> None:
        if self.state not in _STATES:
            raise ValueError("TwseDailyTable.state 不在固定集合")
        if type(self.reasons) is not tuple or not all(type(r) is str for r in self.reasons):
            raise TypeError("TwseDailyTable.reasons 必須是 str 的 tuple")
        if self.fetched_at is not None and not _aware(self.fetched_at):
            raise TypeError(FETCHED_AT_TYPE_MESSAGE)
        if type(self.rows) is not MappingProxyType:
            raise TypeError("TwseDailyTable.rows 必須是唯讀映射視圖")
        counts = (self.n_data_rows, self.n_skipped_rows, self.n_flagged_rows)
        if not all(type(n) is int and n >= 0 for n in counts):
            raise ValueError("TwseDailyTable 計數必須是非負 int")
        if self.state == STATE_OK:
            n = len(self.rows)
            if (n == 0 or n > MAX_TABLE_DATA_ROWS or n * (ROW_ELEMENT_COUNT + 1) > MAX_TABLE_NODES
                    or self.error_code is not None or self.reasons or type(self.as_of) is not date
                    or self.n_data_rows != n + self.n_skipped_rows or self.n_data_rows > MAX_TABLE_DATA_ROWS
                    or self.n_flagged_rows > n):
                raise ValueError("TwseDailyTable OK 的不變量不成立")
            flagged = 0
            for k, v in self.rows.items():
                if type(k) is not str or not k or not _row_shape_ok(v):
                    raise ValueError("TwseDailyTable OK 的列不是精確平表")
                if v[6]:
                    flagged += 1
                elif v[0] != self.as_of:
                    raise ValueError("TwseDailyTable OK 的有效列日期必須等於 as_of")
            if flagged != self.n_flagged_rows:
                raise ValueError("TwseDailyTable.n_flagged_rows 與列內容不符")
        elif len(self.rows) or self.as_of is not None or self.error_code is None:
            raise ValueError("TwseDailyTable 非 OK 不得帶資料，且必須有錯誤碼")


def _fail(state: str, error_code: str, fetched_at: datetime | None, *reasons: str,
          n_data: int = 0, n_skipped: int = 0) -> TwseDailyTable:
    return TwseDailyTable(state=state, as_of=None, rows=MappingProxyType({}), fetched_at=fetched_at, error_code=error_code,
                          reasons=tuple(dict.fromkeys(reasons)), n_data_rows=n_data, n_skipped_rows=n_skipped, n_flagged_rows=0)


def _invalid(fetched_at: datetime | None, *reasons: str, n_data: int = 0, n_skipped: int = 0) -> TwseDailyTable:
    return _fail(STATE_INVALID_DATA, ERR_INVALID_DATA, fetched_at, *reasons, n_data=n_data, n_skipped=n_skipped)


def _minimal_csv(cells: list[str]) -> bytes:
    """必備 7 欄的原始儲存格 → 最小單列 CSV（表頭用 `REQUIRED_COLUMNS`；`csv.writer` 會正確加引號，讀回與原儲存格逐字相同）。"""
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(REQUIRED_COLUMNS)
    w.writerow(cells)
    return buf.getvalue().encode("utf-8")


def _row_from_result(r: TwseDailyOhlcv) -> tuple:
    if r.state == STATE_OK:
        o = r.rows[0]
        return (r.data_date, float(o.open), float(o.high), float(o.low), float(o.close), float(o.volume_shares), "")
    codes = r.reasons or (r.error_code or REASON_ROW_PARSE_FAILED,)
    return (None, None, None, None, None, None, FLAG_SEPARATOR.join(codes))


def parse_twse_daily_table_csv(file_bytes: object, *, today: date, fetched_at: datetime | None = None) -> TwseDailyTable:
    """把 11549 CSV 位元組解析成全市場單日平表（純函式；契約見模組 docstring）。

    Raises:
        ValueError: `today` 不是 `date`（含 `datetime`）。TypeError: `fetched_at` 不是 aware datetime 或 None。
        其他一切輸入問題都以固定短碼回傳，不 raise（`BaseException` 中斷不吞）。
    """
    if isinstance(today, datetime) or not isinstance(today, date):
        raise ValueError(TODAY_TYPE_MESSAGE)
    if fetched_at is not None and not _aware(fetched_at):
        raise TypeError(FETCHED_AT_TYPE_MESSAGE)
    try:
        return _parse(file_bytes, today, fetched_at)
    except Exception:                                       # noqa: BLE001 — 非預期例外：固定碼，不帶原文；BaseException（中斷）不吞
        return _invalid(fetched_at, REASON_TABLE_PARSE_FAILED)


def _parse(file_bytes: object, today: date, fetched_at: datetime | None) -> TwseDailyTable:
    if not isinstance(file_bytes, (bytes, bytearray, memoryview)):
        return _invalid(fetched_at, REASON_INPUT_NOT_BYTES)
    try:
        size = file_bytes.nbytes if isinstance(file_bytes, memoryview) else len(file_bytes)
        if size > MAX_FILE_BYTES:                           # 複製前先擋，不解析
            return _invalid(fetched_at, REASON_FILE_TOO_LARGE)
        data = bytes(file_bytes)
    except ValueError:                                      # 已 release() 的 memoryview
        return _invalid(fetched_at, REASON_INPUT_NOT_BYTES)
    if b"\x00" in data:
        return _invalid(fetched_at, REASON_CONTAINS_NUL)
    try:
        text = data.decode(_CODEC)
    except UnicodeDecodeError:
        return _invalid(fetched_at, REASON_ENCODING_NOT_UTF8)

    header: list[str] | None = None
    idx: dict[str, int] = {}
    kept: dict[str, tuple] = {}
    n_data = n_skipped = 0
    try:
        for fields in csv.reader(io.StringIO(text, newline=""), strict=True):
            if not fields:                                  # 完全空白行：只是排版
                continue
            if header is None:
                header = [c.strip() for c in fields]
                if len(set(header)) != len(header):
                    return _invalid(fetched_at, REASON_DUPLICATE_COLUMN)
                missing = [c for c in REQUIRED_COLUMNS if c not in header]
                if missing:
                    return _invalid(fetched_at, *(reason_missing_column(c) for c in missing))
                idx = {c: header.index(c) for c in REQUIRED_COLUMNS}
                continue
            n_data += 1
            if n_data > MAX_TABLE_DATA_ROWS:                # 多 1 列即拒；不處理超限之後的列
                return _invalid(fetched_at, REASON_TOO_MANY_ROWS)
            code_i = idx[COLUMN_CODE]
            if code_i >= len(fields):
                n_skipped += 1                              # 連代號欄都沒有：不可能被查
                continue
            sym = parse_ticker_input(fields[code_i]).symbol
            if sym is None:
                n_skipped += 1                              # 代號不合法（權證／空白…）：不入表，計數可見
                continue
            if len(fields) != len(header):
                return _invalid(fetched_at, REASON_ROW_LENGTH_MISMATCH)
            if sym in kept:
                return _invalid(fetched_at, REASON_DUPLICATE_SYMBOL_ROWS)     # 不折疊、不取第一筆
            try:
                res = parse_twse_daily_ohlcv_csv(_minimal_csv([fields[idx[c]] for c in REQUIRED_COLUMNS]), sym, today=today)
                kept[sym] = _row_from_result(res)
            except Exception:                               # noqa: BLE001 — 單列解析的非預期例外：固定碼，不帶原文；中斷不吞
                return _invalid(fetched_at, REASON_ROW_PARSE_FAILED)
    except csv.Error:
        return _invalid(fetched_at, REASON_CSV_MALFORMED)

    if header is None:
        return _invalid(fetched_at, REASON_EMPTY_FILE)
    if n_data == 0:
        return _fail(STATE_NO_DATA, ERR_NO_DATA, fetched_at, REASON_NO_DATA_ROWS)
    if not kept:
        return _fail(STATE_NO_DATA, ERR_NO_DATA, fetched_at, REASON_NO_SYMBOL_ROWS, n_data=n_data, n_skipped=n_skipped)

    dates = {row[0] for row in kept.values() if not row[6]}
    if not dates:
        extra = (REASON_DATE_MISSING,) if any(REASON_DATE_MISSING in row[6].split(FLAG_SEPARATOR) for row in kept.values()) else ()
        return _invalid(fetched_at, REASON_AS_OF_UNAVAILABLE, *extra, n_data=n_data, n_skipped=n_skipped)
    if len(dates) > 1:
        return _invalid(fetched_at, REASON_DATE_INCONSISTENT, n_data=n_data, n_skipped=n_skipped)
    as_of = next(iter(dates))
    return TwseDailyTable(state=STATE_OK, as_of=as_of, rows=MappingProxyType(kept), fetched_at=fetched_at, error_code=None,
                          reasons=(), n_data_rows=n_data, n_skipped_rows=n_skipped,
                          n_flagged_rows=sum(1 for row in kept.values() if row[6]))


def table_fetch_result(table: TwseDailyTable) -> tuple[dict[str, tuple], date]:
    """OK 的表 → 單槽快取 `fetch_and_store` 的 fetch 回傳 `(rows, as_of)`：**精確 `tuple`、精確 `dict`（新副本）、精確 `date`**。
    非 OK → ValueError（固定訊息；呼叫端不應把失敗當成表送進快取）。"""
    if not isinstance(table, TwseDailyTable) or table.state != STATE_OK:
        raise ValueError(MSG_TABLE_NOT_OK)
    return dict(table.rows), table.as_of


def lookup_twse_daily_ohlcv(rows: object, symbol: object, *, as_of: date, fetched_at: datetime | None = None) -> TwseDailyOhlcv:
    """從表（`rows`＋`as_of`，例如 `StoredTable.rows`／`.as_of`）取單一代號 → **既有** `TwseDailyOhlcv`（純函式）。

    - 代號不合法→`invalid_symbol`（不看表）；不在表內→`no_data`／`symbol_not_in_file`（**不稱「查無此股」**）；
    - `flags != ""` 的列→`invalid_data`＋其固定原因碼（含 `no_trade_price`）；`flags == ""`→`ok`，恰一根 `OhlcvRow`（不補 0、單日不複製成歷史）；
    - 列版面不合法／其日期不等於 `as_of`→`invalid_data`＋`table_row_invalid`／`row_date_mismatch`（fail closed，不回部分資料）。
    Raises: TypeError（`rows` 不是 dict／唯讀映射視圖，或 `fetched_at` 不合法）、ValueError（`as_of` 不是精確 `date`）；訊息固定。
    """
    if type(rows) is not dict and type(rows) is not MappingProxyType:
        raise TypeError(MSG_ROWS_TYPE)
    if type(as_of) is not date:
        raise ValueError(MSG_AS_OF_TYPE)
    if fetched_at is not None and not _aware(fetched_at):
        raise TypeError(FETCHED_AT_TYPE_MESSAGE)
    sym = parse_ticker_input(symbol).symbol
    if sym is None:
        return TwseDailyOhlcv(state=STATE_INVALID_SYMBOL, symbol=None, data_date=None, rows=(), fetched_at=fetched_at,
                              error_code=ERR_INVALID_SYMBOL, reasons=(), n_rows=0)

    def _bad(*reasons: str) -> TwseDailyOhlcv:
        return TwseDailyOhlcv(state=STATE_INVALID_DATA, symbol=sym, data_date=None, rows=(), fetched_at=fetched_at,
                              error_code=ERR_INVALID_DATA, reasons=tuple(dict.fromkeys(reasons)), n_rows=0)

    row = rows.get(sym)
    if row is None:
        return TwseDailyOhlcv(state=STATE_NO_DATA, symbol=sym, data_date=None, rows=(), fetched_at=fetched_at,
                              error_code=ERR_NO_DATA, reasons=(REASON_SYMBOL_NOT_IN_FILE,), n_rows=0)
    if not _row_shape_ok(row):
        return _bad(REASON_TABLE_ROW_INVALID)
    if row[6]:
        return _bad(*row[6].split(FLAG_SEPARATOR))
    if row[0] != as_of:
        return _bad(REASON_ROW_DATE_MISMATCH)
    try:
        return TwseDailyOhlcv(
            state=STATE_OK, symbol=sym, data_date=row[0],
            rows=(OhlcvRow(date=row[0], open=row[1], high=row[2], low=row[3], close=row[4], volume_shares=row[5]),),
            fetched_at=fetched_at, error_code=None, reasons=(), n_rows=1)
    except (ValueError, TypeError):                         # 不變量不成立（例如被改寫的列）：fail closed，不帶原文
        return _bad(REASON_TABLE_ROW_INVALID)
