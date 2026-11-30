"""src/data/stock/twse_daily_ohlcv.py — TWSE 開放資料 11549「上市個股日成交資訊」單日 CSV 解析（L1；R23.79；**暫定介面，待 B／P 鎖定後可能改名**）。

把「呼叫端已取得的官方 CSV 位元組」解析、驗證成**單日一根**的 `OhlcvRow`（與 FinMind 路徑同型，可直接餵
`stock_latest_ohlcv.rows_to_bars_frame`／L2 `build_stock_research_facts`）。
⛔ 本檔**只解析＋驗證**：不取數、不讀檔、不連網、不取時鐘、不讀環境變數、不快取、不印 log、無全域可變狀態。
`today`（台北日）與 `fetched_at` 一律由呼叫端以參數傳入；取數與授權／顯名的 UI 呈現不屬本層。

═══ 資料口徑（據實；不宣稱已逐欄核對官方文件）═══
- 本層**不輸出價格口徑欄**（`price_basis` 由上層決定）。成交股數**原值**（不除千、不換算）；缺值**不補 0**；真零量（`0`）合法且可與缺值區分。
- **只有單日**：`rows` 長度為 0 或 1；單日資料**不得**被複製成歷史（20／60／240 根的指標由 facts 如實缺值）。
- `source` 是固定顯名字串（資料集 11549、OGDL 第1版）；**不冒稱 FinMind**、不含「已驗證」「即時」字樣。`attribution` 是 OGDL 顯名全文
  （R23.78／G c7240293424 引用的範本；「版本號」欄 data.gov.tw 頁面未載＝NV，故此處只寫 R23.79 原文可證的「第1版」）。

═══ 欄名：只認「資料集指定 CSV」的中文表頭（R23.79 第二輪；G c7248662695）═══
資料集 11549 僅 1 筆資源：`https://www.twse.com.tw/exchangeReport/STOCK_DAY_ALL?response=open_data`（CSV）。G 複核**頁面欄位**為中文欄名
（日期、證券代號、證券名稱、成交股數、成交金額、開盤價、最高價、最低價、收盤價、漲跌價差、成交筆數），與 TWSE OpenAPI（`openapi.twse.com.tw`）JSON 的
英文鍵（Date／Code／Name／TradeVolume／…）一一對應；**本層明確只認中文表頭**，英文 JSON 鍵一律以 `missing_column_<中文欄名>` 固定拒絕
（負控測試釘死），不做雙語容錯、不做模糊／異體字比對（只容許表頭前後空白）。必備欄＝日期／證券代號／成交股數／開盤價／最高價／最低價／收盤價；
其餘欄不使用。額外欄（含英文鍵）被忽略。

═══ 【NV】以下皆**未**以官方 CSV 實檔核對（只有 R23.79／G 的轉述；本層不宣稱已逐欄核對官方文件）═══
1. **CSV 實際表頭未驗**：中文欄名來自 G 對 data.gov.tw 頁面欄位的複核，**不是**實檔；實檔若不同，本層以固定原因碼拒絕，不猜測。
2. **編碼**：只接受 UTF-8（可帶**一個** BOM；G 轉述資源為 UTF-8，未驗）。big5／cp950 等無證據不支援，固定原因碼 `encoding_not_utf8`。
3. **日期格式**：文件未載明本欄格式，故只接受 `YYYY-MM-DD`、緊湊 `YYYYMMDD`、民國 7 碼 `YYYMMDD`（`shared.roc_calendar` 換算）；西元年**下限＝民國元年對應的 1912**
   （不自創門檻；年份 < 1912 或民國 0 年→`date_unparseable`）。其他格式一律 `date_unparseable`。
4. **千分位逗號**：無證據→**拒絕**（`<欄>_not_numeric`），不吞逗號。**科學記號**亦拒絕。
5. **缺值標記**：`""`、`-`、`--`、`---`、`N/A`、`NA`、`null`（不分大小寫，去頭尾空白）視為缺值；實際標記集合未驗。
6. **全市場列數**：約 1,000+ 列、數百 KB（轉述，未量測）。上限採具名常數 `MAX_FILE_BYTES`（2 MiB）／`MAX_DATA_ROWS`（50,000）；依據＝沿 `stock_local_ohlcv`
   的 2 MiB 思路並放寬列數，**待 B／G 確認**。
7. **停牌／無成交日的實際填法未驗**：本層**不**檢查「價格是否為前收價回填」（TWSE 可能於無成交日以前收價或 `--` 表示；SF-7，NV）。
8. **休市日／非交易日**：本層**不檢查**資料日是否為交易日（只驗格式、存在、不晚於 `today`；SF-8，NV）。
9. 資料日與 `fetched_at` 分離；官方發布時點未載（available_at NV），不推算。
10. 顯名字串依 R23.79 原文可證字樣；G 建議的「提供機關＝金融監督管理委員會證券期貨局」「年份／版本號」缺口＝NV，未自編版本號。
11. **與 facts 的銜接（SF-6）**：facts 現行限制句對 `basis_verified=False` 寫「由使用者聲明」；C 的 `basis_source='unverified'` 差額（#1199 C c7248747016）
    尚未入 main，**銜接須待該差額落地後以 `basis_source='unverified'` 呼叫**；本層不輸出口徑欄、也不替上層決定。

═══ 規則 ═══
1. 代號：以 L0 公開函式 `parse_ticker_input` 正規化（保留前導零；`0050`、`00631L`），再以 `validate_ohlcv_frame`（其內部規則＝L1 SSOT）交叉驗證；
   不合法 → `invalid_symbol`，**完全不解析檔案**（連 `file_bytes` 型別都不看）。**不 import 任何底線開頭的私有符號、不複製第二套代號規則。**
2. 只取該代號的列（`證券代號` 欄以公開的 `parse_ticker_input` 正規化後比對；`50`／`5` 不等於 `0050`）：其他列的內容（缺值、停牌、日期不同、長度不符）**不影響**結果；但**表頭必須合法**，且 CSV 方言錯誤（引號不成對等）會使整檔
   `csv_malformed`（無法可靠分列）。長度與表頭不符的列：若其 `Code` 欄不是該代號則忽略；是該代號則 `row_length_mismatch`。
3. 該代號 0 列 → `no_data`（原因碼 `symbol_not_in_file`；**不稱「查無此股」，也不推測「可能為上櫃／停牌」**）；表頭合法但無資料列 → `no_data`（`no_data_rows`）；
   > 1 列 → `invalid_data`（`duplicate_symbol_rows`）。
   **目標列的分流（在建 `OhlcvRow` 之前）**：日期欄缺失／空／`--` → `date_missing`（**不得**以 `today`／`fetched_at` 代替）；四價（開高低收）**全部**空或 `--`
   （當日無成交價）→ 獨立碼 `no_trade_price`（取代四個 `<欄>_missing`）；四價**部分**缺 → 既有 `<欄>_missing`；成交股數缺 → `volume_shares_missing`。
4. 數值與日期驗證**全部重用** `validate_ohlcv_frame`（日期不得晚於 `today`、不得為零價／負價、OHLC 關係、`volume>=0` …）；本層只做「字串形狀」預濾
   （ASCII 十進位；`-0`／非零字面下溢成 0 → 當 `not_numeric`，避免默默變 0）。
5. 型別：`today` 非 `date`（含 `datetime`）→ ValueError（固定訊息）；`fetched_at` 非 aware `datetime`／None → TypeError（固定訊息）。
   其餘壞輸入一律以固定短碼回傳（不 raise）。任何回傳欄位／例外訊息只含固定字串與驗證後的數值／日期／代號，**不含其他列內容**。
"""
from __future__ import annotations

import csv
import io
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

from shared.roc_calendar import roc_to_gregorian_year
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
    validate_ohlcv_frame,
)

# ── 欄名對映（具名常數；只認中文表頭＝資料集指定 CSV 的欄位名〔G 複核頁面〕，實檔 NV；英文 JSON 鍵一律拒絕）────────
COLUMN_DATE = "日期"
COLUMN_CODE = "證券代號"
COLUMN_VOLUME = "成交股數"             # 單位：股（轉述，未驗）
COLUMN_OPEN = "開盤價"
COLUMN_HIGH = "最高價"
COLUMN_LOW = "最低價"
COLUMN_CLOSE = "收盤價"
#: 必備欄（缺任一 → `missing_column_<中文欄名>`）；證券名稱／成交金額／漲跌價差／成交筆數 不使用。
REQUIRED_COLUMNS = (COLUMN_DATE, COLUMN_CODE, COLUMN_VOLUME, COLUMN_OPEN, COLUMN_HIGH, COLUMN_LOW, COLUMN_CLOSE)
#: validate_ohlcv_frame 使用的 FinMind 欄名（輸出欄 → FinMind 欄；與 `stock_latest_ohlcv` 同）。
_FM_DATE, _FM_STOCK_ID = "date", "stock_id"
_FM_FIELDS = ((COLUMN_OPEN, "open"), (COLUMN_HIGH, "max"), (COLUMN_LOW, "min"), (COLUMN_CLOSE, "close"),
              (COLUMN_VOLUME, "Trading_Volume"))

# ── 固定字串 ────────────────────────────────────────────────────────────
MARKET_TWSE = "TWSE"
SOURCE_LABEL = "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版"
ATTRIBUTION = (
    "證期局／臺灣證券交易所 上市個股日成交資訊（資料集 11549，OGDL 第1版）／"
    "此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。／"
    "政府資料開放授權條款：https://data.gov.tw/license")

#: 檔案大小上限（bytes；剛好等於允許，多 1 即拒）／資料列上限（不含表頭）。依據與待確認事項見模組 docstring。
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_DATA_ROWS = 50_000
_CODEC = "utf-8-sig"

# 原因碼（固定集合；由測試鎖定）
REASON_INPUT_NOT_BYTES = "input_not_bytes"
REASON_FILE_TOO_LARGE = "file_too_large"
REASON_EMPTY_FILE = "empty_file"
REASON_CONTAINS_NUL = "contains_nul"
REASON_ENCODING_NOT_UTF8 = "encoding_not_utf8"
REASON_CSV_MALFORMED = "csv_malformed"
REASON_DUPLICATE_COLUMN = "duplicate_column"
REASON_TOO_MANY_ROWS = "too_many_rows"
REASON_ROW_LENGTH_MISMATCH = "row_length_mismatch"
REASON_SYMBOL_NOT_IN_FILE = "symbol_not_in_file"
REASON_NO_DATA_ROWS = "no_data_rows"
REASON_DUPLICATE_SYMBOL_ROWS = "duplicate_symbol_rows"
REASON_DATE_UNPARSEABLE = "date_unparseable"      # 與 stock_latest_ohlcv 同字串；此處為「日期格式不被接受」
REASON_DATE_MISSING = "date_missing"              # 目標列日期欄缺失／空／`--`（在建 OhlcvRow 之前分流）
REASON_NO_TRADE_PRICE = "no_trade_price"          # 四價全空／`--`（當日無成交價）；部分缺維持 `<欄>_missing`
#: 被 `no_trade_price` 取代的四個泛稱缺值碼（validate_ohlcv_frame 的 `<輸出欄>_missing`）。
_PRICE_MISSING_CODES = frozenset({"open_missing", "high_missing", "low_missing", "close_missing"})

#: 視為缺值的標記（小寫、去頭尾空白後比對）。實際標記集合 NV。
MISSING_MARKERS = frozenset({"", "-", "--", "---", "n/a", "na", "null"})
#: 通過預濾的數字形狀：ASCII 十進位（無千分位、無科學記號）。
_NUMBER_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_ISO_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_COMPACT_RE = re.compile(r"[0-9]{8}")
_ROC7_RE = re.compile(r"[0-9]{7}")
#: 任何通不過預濾的儲存格 → 一個必定非數值的固定字串（validate 判 `<欄>_not_numeric`）。
_NOT_NUMERIC_TOKEN = "?"
_BAD_DATE_TOKEN = "?"

#: `parse_twse_daily_ohlcv_csv` 呼叫端錯誤的固定訊息。
TODAY_TYPE_MESSAGE = "today must be a datetime.date (not datetime)"
FETCHED_AT_TYPE_MESSAGE = "fetched_at must be an aware datetime or None"
_STATES = (STATE_OK, STATE_NO_DATA, STATE_INVALID_SYMBOL, STATE_INVALID_DATA)


@dataclass(frozen=True)
class TwseDailyOhlcv:
    """【暫定介面，待 B／P 鎖定後可能改名】單日（至多一根）解析結果；缺值一律 None／空，絕不補 0。

    - `state`：`ok`／`no_data`／`invalid_symbol`／`invalid_data`（沿用 `stock_latest_ohlcv` 的字串常數；沒有 FETCH_FAILED——本層不取數）。
    - `symbol`：驗證後代號（保留前導零）；INVALID_SYMBOL 時為 None。
    - `market`：恆為 `"TWSE"`（上市）。
    - `data_date`：OK 時為該列資料日（`date`）；非 OK 為 None。
    - `rows`：OK 時恰一根 `OhlcvRow`；其餘為空 tuple。**單日不得複製成多根。**
    - `source`／`attribution`：固定顯名字串（見模組 docstring）。
    - `fetched_at`：呼叫端傳入（aware datetime 或 None），**原樣**；與 `data_date` 完全分開。
    - `error_code`／`reasons`：非 OK 的固定短碼（沿用 `stock_latest_ohlcv` 的 ERR_*；reasons 為固定集合）。
    - `n_rows`：`len(rows)`。
    """
    state: str
    symbol: str | None
    data_date: date | None
    rows: tuple[OhlcvRow, ...]
    fetched_at: datetime | None
    error_code: str | None
    reasons: tuple[str, ...]
    n_rows: int
    market: str = field(default=MARKET_TWSE, init=False)
    source: str = field(default=SOURCE_LABEL, init=False)
    attribution: str = field(default=ATTRIBUTION, init=False)

    def __post_init__(self) -> None:
        if self.state not in _STATES:
            raise ValueError("TwseDailyOhlcv.state 不在固定集合")
        if not isinstance(self.reasons, tuple) or not all(isinstance(r, str) for r in self.reasons):
            raise TypeError("TwseDailyOhlcv.reasons 必須是 str 的 tuple")
        if self.fetched_at is not None and not _aware(self.fetched_at):
            raise TypeError(FETCHED_AT_TYPE_MESSAGE)
        if self.symbol is not None and not isinstance(self.symbol, str):
            raise TypeError("TwseDailyOhlcv.symbol 必須是 str 或 None")
        if self.n_rows != len(self.rows) or len(self.rows) > 1:
            raise ValueError("TwseDailyOhlcv 單日至多一根，且 n_rows 必須等於 len(rows)")
        if self.state == STATE_OK:
            if len(self.rows) != 1 or self.error_code is not None or self.reasons or not self.symbol:
                raise ValueError("TwseDailyOhlcv OK 必須有恰一根、無錯誤碼、有代號")
            row = self.rows[0]
            if not isinstance(row, OhlcvRow) or not isinstance(row.date, date) or isinstance(row.date, datetime):
                raise TypeError("TwseDailyOhlcv.rows 必須是 OhlcvRow（日期為 date）")
            if self.data_date != row.date:
                raise ValueError("TwseDailyOhlcv.data_date 必須等於該列日期")
            if parse_ticker_input(self.symbol).symbol != self.symbol:
                raise ValueError("TwseDailyOhlcv.symbol 不是合法代號")
            if not all(_finite(x) for x in (row.open, row.high, row.low, row.close, row.volume_shares)):
                raise ValueError("TwseDailyOhlcv OK 的數值必須是有限實數")
            if not all(x > 0 for x in (row.open, row.high, row.low, row.close)) or row.volume_shares < 0:
                raise ValueError("TwseDailyOhlcv OK 的價格必須為正、成交股數不得為負")
        elif self.rows or self.data_date is not None or self.error_code is None:
            raise ValueError("TwseDailyOhlcv 非 OK 不得帶資料，且必須有錯誤碼")


def _finite(x: object) -> bool:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    try:
        return math.isfinite(x)
    except OverflowError:
        return False


def _aware(x: object) -> bool:
    return isinstance(x, datetime) and x.tzinfo is not None and x.utcoffset() is not None


def _fail(state: str, symbol: str | None, error_code: str, fetched_at: datetime | None,
          *reasons: str) -> TwseDailyOhlcv:
    return TwseDailyOhlcv(state=state, symbol=symbol, data_date=None, rows=(), fetched_at=fetched_at,
                          error_code=error_code, reasons=tuple(dict.fromkeys(reasons)), n_rows=0)


def _invalid(symbol: str, fetched_at: datetime | None, *reasons: str) -> TwseDailyOhlcv:
    return _fail(STATE_INVALID_DATA, symbol, ERR_INVALID_DATA, fetched_at, *reasons)


def _numeric_cell(raw: str) -> str:
    """CSV 數字儲存格 → 交給 `validate_ohlcv_frame` 的字串（只改「形狀」，不改數值語意；絕不產出 0 替代）。"""
    text = raw.strip()
    if text.lower() in MISSING_MARKERS:
        return ""                                          # → `<欄>_missing`
    if _NUMBER_RE.fullmatch(text) is None:
        return _NOT_NUMERIC_TOKEN                          # 千分位、科學記號、全形、底線… → `<欄>_not_numeric`
    if float(text) == 0.0 and (text.startswith("-") or any(c in "123456789" for c in text)):
        return _NOT_NUMERIC_TOKEN                          # `-0`、或非零字面下溢成 0：不可默默變 0
    return text


def _is_missing(raw: str) -> bool:
    return raw.strip().lower() in MISSING_MARKERS


def _normalise_date(raw: str) -> str:
    """接受 ISO／緊湊 8 碼／民國 7 碼 → ISO 字串；其他（含不存在的日期、早於民國元年的西元年）原樣回傳（validate 判 `date_unparseable`）。
    西元年下限＝`roc_to_gregorian_year(1)`（民國元年＝1912；不自創門檻）。"""
    text = raw.strip()
    floor_year = roc_to_gregorian_year(1)
    try:
        if _ISO_RE.fullmatch(text):
            d = date.fromisoformat(text)
        elif _COMPACT_RE.fullmatch(text):
            d = date(int(text[:4]), int(text[4:6]), int(text[6:8]))
        elif _ROC7_RE.fullmatch(text) and int(text[:3]) >= 1:         # 民國 0 年不存在（shared.roc_calendar）
            d = date(roc_to_gregorian_year(int(text[:3])), int(text[3:5]), int(text[5:7]))
        else:
            return raw
    except ValueError:                                     # 例如 2026-02-30、1150230
        return raw
    return d.isoformat() if d.year >= floor_year else _BAD_DATE_TOKEN      # 早於下限：回一個必定不可解析的固定字串（不可回原字串，ISO 原字串會被放行）


def parse_twse_daily_ohlcv_csv(file_bytes: object, symbol: object, *, today: date,
                               fetched_at: datetime | None = None) -> TwseDailyOhlcv:
    """把 11549 CSV 位元組解析成該代號的單日 `TwseDailyOhlcv`（純函式；契約見模組 docstring）。

    Raises:
        ValueError: `today` 不是 `date`（含 `datetime`）。TypeError: `fetched_at` 不是 aware datetime 或 None。
        其他一切輸入問題都以固定短碼回傳，不 raise。
    """
    if isinstance(today, datetime) or not isinstance(today, date):
        raise ValueError(TODAY_TYPE_MESSAGE)
    if fetched_at is not None and not _aware(fetched_at):
        raise TypeError(FETCHED_AT_TYPE_MESSAGE)

    sel = parse_ticker_input(symbol)
    sym = sel.symbol
    if sym is None:                                        # 先於一切：代號不合法 → 不看檔案
        return _fail(STATE_INVALID_SYMBOL, None, ERR_INVALID_SYMBOL, fetched_at)

    if not isinstance(file_bytes, (bytes, bytearray, memoryview)):
        return _invalid(sym, fetched_at, REASON_INPUT_NOT_BYTES)
    try:
        size = file_bytes.nbytes if isinstance(file_bytes, memoryview) else len(file_bytes)
        if size > MAX_FILE_BYTES:                          # 複製前先擋，不解析
            return _invalid(sym, fetched_at, REASON_FILE_TOO_LARGE)
        data = bytes(file_bytes)
    except ValueError:                                     # 已 release() 的 memoryview
        return _invalid(sym, fetched_at, REASON_INPUT_NOT_BYTES)
    if b"\x00" in data:
        return _invalid(sym, fetched_at, REASON_CONTAINS_NUL)
    try:
        text = data.decode(_CODEC)
    except UnicodeDecodeError:
        return _invalid(sym, fetched_at, REASON_ENCODING_NOT_UTF8)

    header: list[str] | None = None
    idx: dict[str, int] = {}
    mine: list[list[str]] = []
    n_data = 0
    try:
        for fields in csv.reader(io.StringIO(text, newline=""), strict=True):
            if not fields:                                 # 完全空白行：只是排版
                continue
            if header is None:
                header = [c.strip() for c in fields]
                if len(set(header)) != len(header):
                    return _invalid(sym, fetched_at, REASON_DUPLICATE_COLUMN)
                missing = [c for c in REQUIRED_COLUMNS if c not in header]
                if missing:
                    return _invalid(sym, fetched_at, *(reason_missing_column(c) for c in missing))
                idx = {c: header.index(c) for c in REQUIRED_COLUMNS}
                continue
            n_data += 1
            if n_data > MAX_DATA_ROWS:
                return _invalid(sym, fetched_at, REASON_TOO_MANY_ROWS)
            code_i = idx[COLUMN_CODE]
            if code_i >= len(fields):
                continue                                   # 連代號欄都沒有：不可能是該代號的列
            if parse_ticker_input(fields[code_i]).symbol != sym:
                continue                                   # 其他列：內容完全不影響結果
            if len(fields) != len(header):
                return _invalid(sym, fetched_at, REASON_ROW_LENGTH_MISMATCH)
            mine.append(fields)
    except csv.Error:
        return _invalid(sym, fetched_at, REASON_CSV_MALFORMED)

    if header is None:
        return _invalid(sym, fetched_at, REASON_EMPTY_FILE)
    if n_data == 0:
        return _fail(STATE_NO_DATA, sym, ERR_NO_DATA, fetched_at, REASON_NO_DATA_ROWS)
    if not mine:
        return _fail(STATE_NO_DATA, sym, ERR_NO_DATA, fetched_at, REASON_SYMBOL_NOT_IN_FILE)
    if len(mine) > 1:
        return _invalid(sym, fetched_at, REASON_DUPLICATE_SYMBOL_ROWS)

    row = mine[0]
    if _is_missing(row[idx[COLUMN_DATE]]):                 # 資料日缺失：在建 OhlcvRow 之前分流，不以 today／fetched_at 代替
        return _invalid(sym, fetched_at, REASON_DATE_MISSING)
    no_trade = all(_is_missing(row[idx[c]]) for c in (COLUMN_OPEN, COLUMN_HIGH, COLUMN_LOW, COLUMN_CLOSE))
    frame_cols = {_FM_DATE: [_normalise_date(row[idx[COLUMN_DATE]])], _FM_STOCK_ID: [sym]}
    for col, fm in _FM_FIELDS:
        frame_cols[fm] = [_numeric_cell(row[idx[col]])]
    try:
        rows, reasons = validate_ohlcv_frame(pd.DataFrame(frame_cols, dtype=object), sym, today)
    except ValueError:                                     # 代號與 L1 規則不一致（不應發生）：fail closed
        return _fail(STATE_INVALID_SYMBOL, None, ERR_INVALID_SYMBOL, fetched_at)
    if reasons or len(rows) != 1:
        if no_trade:                                       # 四價全缺＝當日無成交價：獨立固定碼取代四個泛稱缺值碼
            reasons = (REASON_NO_TRADE_PRICE,) + tuple(r for r in reasons if r not in _PRICE_MISSING_CODES)
        return _invalid(sym, fetched_at, *(reasons or (REASON_DATE_UNPARSEABLE,)))
    return TwseDailyOhlcv(state=STATE_OK, symbol=sym, data_date=rows[0].date, rows=rows, fetched_at=fetched_at,
                          error_code=None, reasons=(), n_rows=1)
