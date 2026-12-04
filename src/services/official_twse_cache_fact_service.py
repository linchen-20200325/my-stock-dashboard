"""src/services/official_twse_cache_fact_service.py — 官方 11672 FMTQIK 本地快取的「讀取＋重驗」L3 服務（P1 第一切片 S1；**不含 UI2 接線**）。

職責（一句話）：讀中繼檔 `data_cache/official/twse_fmtqik.json` 與原文檔 `twse_fmtqik.body.json`（收到的原樣位元組），**重算原文 sha256＋重新解析官方原文**，回一份不可變的事實（Fact）；
任何環節不符都回 `invalid`（附固定原因碼），缺檔回 `missing`——**不補值、不用 0、不信任快取檔自己宣稱的 as_of／n_rows**。

邊界
====
- **只讀本地檔**：經 L1 `official_cache_store`；**不連網、不 import 任何 client／網路套件／UI 框架、不碰 producer**。
  解析只用既有純函式 `parse_fmtqik`（與 producer 寫入時同一支）。
- 「今天」由呼叫端注入（`today`，台北日曆日）；None＝薄包裝讀一次系統時鐘。核心驗證不碰時鐘。
- ⚠️ 顯示用的值（收盤指數、漲跌點數）仍須經 L0 的顯示範圍檢查／格式化才能上畫面——那是 UI2 接線（S1 之後）的事，本檔只保證「這份資料經過重驗」。
- `fetched_at` 是**抓取時間**，不是官方發布時間；`as_of`（資料日）取自重新解析的結果。

重驗順序（先失敗者勝；每次呼叫都重驗，無記憶體快取）
==================================================
中繼檔缺 → `missing`；讀不到／非 JSON／非物件 → `invalid(cache_unreadable)`；欄位集合不符 → `bad_schema`；schema／endpoint／source／dataset／url 任一不符 → 對應原因碼；
`body_file` 不是固定檔名 → `body_file_mismatch`（**絕不依檔內給的檔名去開檔**）；原文檔缺 → `body_missing`、讀不到 → `body_unreadable`；
原文位元組重算 sha256 與中繼檔 `body_sha256` 不符 → `sha256_mismatch`（**新原文配舊中繼、或反之，都落在這裡，不會回 ok**）；原文長度與 `body_bytes` 不符 → `body_bytes_mismatch`；`fetched_at` 非 aware ISO 或晚於「今天」→ 對應原因碼；重新解析不是 OK → `parse_<原因>`；
重新解析的 as_of／n_rows 與檔內宣稱不符 → `as_of_mismatch`／`n_rows_mismatch`；
`as_of` 的台北日晚於 `fetched_at` 的台北日（資料日在抓取日之後＝不可能）→ `as_of_after_fetch_day`。
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, DATASET_FMTQIK, READ_CORRUPT, READ_MISSING, SCHEMA_FMTQIK_CACHE, URL_FMTQIK_RECORDED,
    read_bytes_file, read_cache,
)
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik

# ── Fact 狀態 ─────────────────────────────────────────────────────────
FACT_OK = "ok"
FACT_MISSING = "missing"
FACT_INVALID = "invalid"

# ── 固定原因碼 ────────────────────────────────────────────────────────
REASON_CACHE_MISSING = "cache_missing"
REASON_CACHE_UNREADABLE = "cache_unreadable"
REASON_BAD_SCHEMA = "bad_schema"
REASON_SCHEMA_MISMATCH = "schema_mismatch"
REASON_ENDPOINT_MISMATCH = "endpoint_mismatch"
REASON_SOURCE_MISMATCH = "source_mismatch"
REASON_DATASET_MISMATCH = "dataset_mismatch"
REASON_URL_MISMATCH = "url_mismatch"
REASON_BAD_FIELD_TYPE = "bad_field_type"
REASON_SHA256_MISMATCH = "sha256_mismatch"
REASON_BODY_FILE_MISMATCH = "body_file_mismatch"
REASON_BODY_MISSING = "body_missing"
REASON_BODY_UNREADABLE = "body_unreadable"
REASON_BODY_BYTES_MISMATCH = "body_bytes_mismatch"
REASON_BAD_FETCHED_AT = "bad_fetched_at"
REASON_FETCHED_IN_FUTURE = "fetched_at_in_future"
REASON_AS_OF_MISMATCH = "as_of_mismatch"
REASON_AS_OF_AFTER_FETCH = "as_of_after_fetch_day"
REASON_N_ROWS_MISMATCH = "n_rows_mismatch"
REASON_PARSE_PREFIX = "parse_"

_EXPECTED_KEYS = frozenset({"schema", "endpoint_id", "source", "dataset", "url", "fetched_at", "as_of", "n_rows", "body_sha256", "body_bytes",
                            "body_file"})
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_TAIPEI_TZ = timezone(timedelta(hours=8))


@dataclass(frozen=True)
class OfficialCloseFact:
    """重驗後的快取事實（不可變）。`state`＝`ok`／`missing`／`invalid`。

    - `ok`：`result` 是重新解析的結果（既有純函式解析器的輸出型別，含 `rows`／`as_of`）；`reason` 為 None。
    - `missing`／`invalid`：`result` 為 None，`reason` 是固定原因碼；**沒有任何值可顯示**（⛔ 補 0、⛔ 沿用舊值）。
    - `source`／`dataset`／`url`／`fetched_at`：只在 `ok` 才帶（取自已通過比對的快取檔欄位；`fetched_at` 為檔內 UTC ISO 字串）。
    """
    state: str
    reason: str | None = None
    result: Any = None
    source: str | None = None
    dataset: str | None = None
    url: str | None = None
    fetched_at: str | None = None

    def __post_init__(self) -> None:
        if self.state not in (FACT_OK, FACT_MISSING, FACT_INVALID):
            raise ValueError("unknown state")
        if self.state == FACT_OK:
            if self.result is None or self.reason is not None:
                raise ValueError("inconsistent ok fact")
        elif self.result is not None or not self.reason:
            raise ValueError("inconsistent non-ok fact")

    @property
    def ok(self) -> bool:
        return self.state == FACT_OK


def _invalid(reason: str) -> OfficialCloseFact:
    return OfficialCloseFact(state=FACT_INVALID, reason=reason)


def _current_taipei_today() -> date:
    """唯一讀時鐘的地方（薄包裝用）；核心 `_verify` 不碰時鐘。"""
    return datetime.now(timezone.utc).astimezone(_TAIPEI_TZ).date()


def get_official_close_fact(*, cache_dir: object = None, today: date | None = None) -> OfficialCloseFact:
    """讀快取並重驗 → `OfficialCloseFact`。`today`＝台北日曆日（`datetime.date`；測試注入）；None＝讀一次系統時鐘。"""
    day = _current_taipei_today() if today is None else today
    if isinstance(day, datetime) or not isinstance(day, date):
        raise ValueError("today must be a datetime.date (Taipei calendar day)")
    return _verify(day, cache_dir=cache_dir)


def _verify(today: date, *, cache_dir: object) -> OfficialCloseFact:
    read = read_cache(CACHE_FILENAME_FMTQIK, cache_dir=cache_dir)
    if read.state == READ_MISSING:
        return OfficialCloseFact(state=FACT_MISSING, reason=REASON_CACHE_MISSING)
    if read.state == READ_CORRUPT or read.data is None:
        return _invalid(REASON_CACHE_UNREADABLE)
    data = read.data
    if set(data.keys()) != _EXPECTED_KEYS:
        return _invalid(REASON_BAD_SCHEMA)
    for key in ("schema", "endpoint_id", "source", "dataset", "url", "fetched_at", "as_of", "body_sha256", "body_file"):
        if not isinstance(data[key], str):
            return _invalid(REASON_BAD_FIELD_TYPE)
    n_rows, body_bytes = data["n_rows"], data["body_bytes"]
    for count in (n_rows, body_bytes):
        if isinstance(count, bool) or not isinstance(count, int):
            return _invalid(REASON_BAD_FIELD_TYPE)
    for key, expected, reason in (("schema", SCHEMA_FMTQIK_CACHE, REASON_SCHEMA_MISMATCH),
                                  ("endpoint_id", ENDPOINT_FMTQIK, REASON_ENDPOINT_MISMATCH),
                                  ("source", SOURCE_FMTQIK, REASON_SOURCE_MISMATCH),
                                  ("dataset", DATASET_FMTQIK, REASON_DATASET_MISMATCH),
                                  ("url", URL_FMTQIK_RECORDED, REASON_URL_MISMATCH)):
        if data[key] != expected:
            return _invalid(reason)
    if data["body_file"] != BODY_FILENAME_FMTQIK:                # 開檔用本檔常數，不用檔內給的名字
        return _invalid(REASON_BODY_FILE_MISMATCH)
    body_read = read_bytes_file(BODY_FILENAME_FMTQIK, cache_dir=cache_dir)
    if body_read.state == READ_MISSING:
        return _invalid(REASON_BODY_MISSING)
    if body_read.state == READ_CORRUPT or body_read.data is None:
        return _invalid(REASON_BODY_UNREADABLE)
    body = body_read.data
    claimed_sha = data["body_sha256"]
    if _SHA256_RE.fullmatch(claimed_sha) is None or hashlib.sha256(body).hexdigest() != claimed_sha:
        return _invalid(REASON_SHA256_MISMATCH)
    if body_bytes != len(body):
        return _invalid(REASON_BODY_BYTES_MISMATCH)
    try:
        fetched_at = datetime.fromisoformat(data["fetched_at"])
        if fetched_at.tzinfo is None or fetched_at.utcoffset() is None:
            return _invalid(REASON_BAD_FETCHED_AT)
        fetched_utc = fetched_at.astimezone(timezone.utc)
        fetched_day = fetched_utc.astimezone(_TAIPEI_TZ).date()
    except (ValueError, OverflowError):
        return _invalid(REASON_BAD_FETCHED_AT)
    if fetched_day > today:
        return _invalid(REASON_FETCHED_IN_FUTURE)
    try:
        result = parse_fmtqik(body, today=today, fetched_at=fetched_utc)
    except ValueError:
        return _invalid(REASON_BAD_FETCHED_AT)
    if result.error_code is not None:
        return _invalid(REASON_PARSE_PREFIX + result.error_code)
    if data["as_of"] != result.as_of.isoformat():
        return _invalid(REASON_AS_OF_MISMATCH)
    # 資料日（as_of）不可能晚於抓取日：兩者都以台北日曆日比（fetched_at 為 UTC ISO，先換算成台北日）
    if result.as_of > fetched_day:
        return _invalid(REASON_AS_OF_AFTER_FETCH)
    if n_rows != result.n_rows_received:
        return _invalid(REASON_N_ROWS_MISMATCH)
    return OfficialCloseFact(state=FACT_OK, result=result, source=data["source"], dataset=data["dataset"], url=data["url"],
                             fetched_at=data["fetched_at"])
