"""src/data/macro/official_pmi_csv.py — 政府資料開放平臺 6100「臺灣採購經理人指數（製造業 PMI）」CSV 的**嚴格解析器**（L1；純函式、零 I/O）。

職責（一句話）：把「一份 CSV 位元組」解析成不可變的結果物件；**任何不合格（形狀、日期、值域、缺值）＝整份 invalid，不補 0、不略過壞列、不猜**。
解析與取得完全分離：本檔不連網、不讀檔、不取時鐘、不 import streamlit／網路套件／pandas。位元組從哪來（人工下載、日後的自動取得）本檔不知道也不關心。

CSV 形狀（沿用 repo 既有 6100 的實測形狀，**不自創欄位**；對照 `src/data/macro/macro_core.py::_parse_dgtw_pmi_csv`、
`scripts/update_macro_history.py::_parse_pmi_csv_full`、`tests/test_dgtw_pmi_shape_v19_120.py`／`tests/test_dgtw_pmi_cron_shape_v19_122.py`）
=============================================================================================================================
    Date,PMI,NMI
    202605,61.4,58.2
    202606,60.7,59.9
    202607,61.5,57.3
UTF-8（容許開頭一個 BOM）、表頭**精確**為 `Date,PMI,NMI`、`Date`＝YYYYMM（六位數字）、升序、`NMI` 常為 `-`（＝無值，不是 0）。

本檔比既有兩支寬鬆解析器**更嚴**（它們各自「略過解不開的列」並容忍多種日期寫法；本檔一列不合格即整份 invalid）：
- 表頭必須精確；每列恰三欄；`Date` 必須是 YYYYMM 且月份 01–12；月份必須**嚴格遞增**（重複月＝`duplicate_month`、倒退＝`non_monotonic`）；
- `PMI` 必須是有限的十進位數字（不接受 `62.5%`、`nan`、`inf`、`1e2`、逗號、空白、空值、`-`），且落在 SSOT 值域 `[PMI_VALID_MIN, PMI_VALID_MAX]`（`shared/signal_thresholds.py`，憲法 §3.2）；
- `NMI`：`-` 或空＝`None`（缺值，**不補 0**）；其餘必須是有限的十進位數字，否則 `bad_nmi`。**NMI 的值域本檔不檢查**（repo 內無 NMI 值域 SSOT；本批不消費 NMI，見 NV）；
- 至少一列資料。

據實限制（NV）
==============
- **取得權利 NV（STK-6100-ACQ-NV）**：6100 的實際資料位元組位於 `ws.ndc.gov.tw`；對該主機做程式化取得的權利**尚未確證**。本檔**不含任何 HTTP 取得**，也不得被用來執行真取得。
- **下載連結參數 `u` 是否會輪替：NV（未驗證）**。
- **值域既有分歧（不是 schema 分歧）**：`macro_core._parse_dgtw_pmi_csv` 用 [30,70]；`scripts/update_macro_history._parse_pmi_csv_full` 用 [20,80]。
  本檔採 SSOT `shared/signal_thresholds.PMI_VALID_MIN／MAX`（[30,70]，憲法 §3.2）。
- 解析器不知道「今天」：資料月是否晚於抓取日、是否過期，由呼叫端（producer／reader）判斷；本檔**不做新鮮度判斷**。
"""
from __future__ import annotations

import csv
import io
import math
import re
from dataclasses import dataclass
from datetime import date

from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN

#: 精確的表頭（逐欄、區分大小寫、不容許空白）。
EXPECTED_HEADER: tuple[str, ...] = ("Date", "PMI", "NMI")
#: 單份原文的長度上限（實測原文約 3 KB；超過＝不是這個資料集）。
MAX_BODY_BYTES = 1_048_576
#: 資料列上限（月頻；5000 列＝逾 400 年）。
MAX_ROWS = 5000
#: 合理的資料年份範圍（防「YYYYMM」被亂碼塞成 000101／999912）。
MIN_YEAR = 1990
MAX_YEAR = 2100
#: NMI 缺值標記（repo 實測：`-`）；空字串亦視為缺值。
NMI_MISSING_MARKERS = frozenset({"-", ""})

# ── 固定錯誤碼（不含檔案內容、不含例外原文）──────────────────────────────
ERR_EMPTY = "empty"
ERR_TOO_LARGE = "too_large"
ERR_BAD_ENCODING = "bad_encoding"
ERR_BAD_HEADER = "bad_header"
ERR_NO_ROWS = "no_rows"
ERR_TOO_MANY_ROWS = "too_many_rows"
ERR_BAD_ROW = "bad_row"
ERR_BAD_DATE = "bad_date"
ERR_NON_MONOTONIC = "non_monotonic"
ERR_DUPLICATE_MONTH = "duplicate_month"
ERR_BAD_PMI = "bad_pmi"
ERR_PMI_OUT_OF_RANGE = "pmi_out_of_range"
ERR_BAD_NMI = "bad_nmi"

_DATE_RE = re.compile(r"([0-9]{4})([0-9]{2})")
#: 十進位數字：可選負號、整數部分、可選小數部分；不接受科學記號、`+`、逗號、空白、`%`、`nan`／`inf`。
_NUMBER_RE = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
_BOM = "﻿"


@dataclass(frozen=True)
class PmiRow:
    """一個資料月。`month`＝該月 1 日；`pmi`＝有限數字且在 SSOT 值域內；`nmi`＝有限數字或 None（缺值，非 0）。"""
    month: date
    pmi: float
    nmi: float | None


@dataclass(frozen=True)
class PmiCsvResult:
    """`parse_pmi_csv` 的結果（不可變）。

    - 成功（`error_code is None`）：`rows` 非空、遞增；`as_of`＝最後一列的月初日期；`n_rows`＝列數；`latest_pmi`＝最後一列 PMI。
    - 失敗（`error_code` 為固定短碼）：`rows` 為空、其餘欄位為 None／0——**沒有任何可用的值**。
    """
    rows: tuple[PmiRow, ...] = ()
    as_of: date | None = None
    n_rows: int = 0
    latest_pmi: float | None = None
    error_code: str | None = None

    def __post_init__(self) -> None:
        if self.error_code is None:
            if not self.rows or self.as_of is None or self.latest_pmi is None or self.n_rows != len(self.rows):
                raise ValueError("inconsistent ok result")
        elif self.rows or self.as_of is not None or self.latest_pmi is not None or self.n_rows != 0:
            raise ValueError("inconsistent error result")

    @property
    def ok(self) -> bool:
        return self.error_code is None


def _fail(code: str) -> PmiCsvResult:
    return PmiCsvResult(error_code=code)


def _decode(body: bytes) -> str | None:
    """嚴格 UTF-8 解碼；容許且只容許開頭**一個** BOM；含 NUL 視為二進位＝失敗。"""
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if text.startswith(_BOM):
        text = text[1:]
    if "\x00" in text or _BOM in text:
        return None
    return text


def _parse_month(raw: str) -> date | None:
    m = _DATE_RE.fullmatch(raw)
    if m is None:
        return None
    year, month = int(m.group(1)), int(m.group(2))
    if not (MIN_YEAR <= year <= MAX_YEAR) or not (1 <= month <= 12):
        return None
    return date(year, month, 1)


def _parse_number(raw: str) -> float | None:
    if _NUMBER_RE.fullmatch(raw) is None:
        return None
    value = float(raw)
    return value if math.isfinite(value) else None


def parse_pmi_csv(body: bytes) -> PmiCsvResult:
    """解析 6100 CSV 原文位元組 → `PmiCsvResult`。內容不合格＝回帶錯誤碼的結果（不 raise）；`body` 不是 bytes＝契約違反，raise `ValueError`。"""
    if not isinstance(body, (bytes, bytearray)):
        raise ValueError("body must be bytes")
    if len(body) == 0:
        return _fail(ERR_EMPTY)
    if len(body) > MAX_BODY_BYTES:
        return _fail(ERR_TOO_LARGE)
    text = _decode(bytes(body))
    if text is None:
        return _fail(ERR_BAD_ENCODING)
    if text.strip() == "":
        return _fail(ERR_EMPTY)
    try:
        records = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error:
        return _fail(ERR_BAD_ROW)
    while records and records[-1] == []:                        # 容許尾端空行
        records.pop()
    if not records or tuple(records[0]) != EXPECTED_HEADER:
        return _fail(ERR_BAD_HEADER)
    data = records[1:]
    if not data:
        return _fail(ERR_NO_ROWS)
    if len(data) > MAX_ROWS:
        return _fail(ERR_TOO_MANY_ROWS)

    rows: list[PmiRow] = []
    seen: set[date] = set()
    previous: date | None = None
    for record in data:
        if len(record) != len(EXPECTED_HEADER):                 # 含中段空行（[]）
            return _fail(ERR_BAD_ROW)
        raw_date, raw_pmi, raw_nmi = record
        month = _parse_month(raw_date)
        if month is None:
            return _fail(ERR_BAD_DATE)
        if month in seen:
            return _fail(ERR_DUPLICATE_MONTH)
        if previous is not None and month < previous:
            return _fail(ERR_NON_MONOTONIC)
        pmi = _parse_number(raw_pmi)
        if pmi is None:
            return _fail(ERR_BAD_PMI)
        if not (PMI_VALID_MIN <= pmi <= PMI_VALID_MAX):
            return _fail(ERR_PMI_OUT_OF_RANGE)
        if raw_nmi in NMI_MISSING_MARKERS:
            nmi: float | None = None
        else:
            nmi = _parse_number(raw_nmi)
            if nmi is None:
                return _fail(ERR_BAD_NMI)
        seen.add(month)
        previous = month
        rows.append(PmiRow(month=month, pmi=pmi, nmi=nmi))
    last = rows[-1]
    return PmiCsvResult(rows=tuple(rows), as_of=last.month, n_rows=len(rows), latest_pmi=last.pmi)
