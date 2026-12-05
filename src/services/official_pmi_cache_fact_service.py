"""src/services/official_pmi_cache_fact_service.py — 6100 PMI 本地快取的「讀取＋重驗」L3 服務（**不含 UI 接線**）。

職責（一句話）：讀中繼檔 `data_cache/official_pmi/tw_pmi_6100.json` 與原文檔 `tw_pmi_6100.body.txt`（收到的原樣位元組），
**重算原文 sha256＋重新解析 CSV**，回一份不可變的事實（Fact）；任何環節不符都回 `invalid`（附固定原因碼），缺檔回 `missing`——
**不補值、不用 0、不信任快取檔自己宣稱的 as_of／n_rows**。

邊界
====
- 只讀本地檔：經 L1 `official_pmi_store`；不連網、不 import 任何 client／網路套件／UI 框架、不碰 producer。解析只用 L1 純函式 `parse_pmi_csv`（與 producer 寫入時同一支）。
- 「今天」由呼叫端注入（`today`，台北日曆日）；None＝薄包裝讀一次系統時鐘。核心驗證不碰時鐘。
- **開檔只用本檔常數檔名**，絕不依檔內 `body_file` 欄去開檔（欄值不等於常數＝`body_file_mismatch`）。
- ⚠️ **本檔不做新鮮度（is_stale）判斷**：`ok` 只代表「這份快取內部一致、原文可重現解析」，**不代表資料夠新**。
  資料月距今多久算過期，**登記為 UI 接線前必補事項**（月頻資料，發布延遲見憲法 §2.3；本批不實作）。
- `fetched_at` 是**寫入快取的時間**（人工提供或 transport 取得時的注入時鐘），不是官方發布時間；`as_of`（資料月月初）取自重新解析的結果。

據實限制（NV）
==============
- 取得權利 NV（STK-6100-ACQ-NV）；HTTP 取得**未實作**；下載連結參數 `u` 是否輪替：NV。本檔只讀本地檔，不得被用來執行真取得。
- NMI 欄的值域沒有 SSOT，本檔不檢查（見 L1 parser）。

重驗順序（先失敗者勝；每次呼叫都重驗，無記憶體快取）
==================================================
中繼檔缺 → `missing`；讀不到／非 JSON／非物件 → `invalid(cache_unreadable)`；欄位集合不符 → `bad_schema`；欄位型別不符 → `bad_field_type`；
schema／dataset 不符 → 對應原因碼；`source` 不合來源描述格式 → `source_invalid`；`body_file` 不是固定檔名 → `body_file_mismatch`；
原文檔缺 → `body_missing`、讀不到 → `body_unreadable`；原文重算 sha256 與中繼檔 `body_sha256` 不符 → `sha256_mismatch`
（**新原文配舊中繼、或反之，都落在這裡，不會回 ok**）；原文長度與 `body_bytes` 不符 → `body_bytes_mismatch`；
`fetched_at` 非 aware ISO → `bad_fetched_at`、晚於「今天」→ `fetched_at_in_future`；重新解析不是 OK → `parse_<原因>`；
重新解析的 as_of／n_rows 與檔內宣稱不符 → `as_of_mismatch`／`n_rows_mismatch`；資料月月初晚於 `fetched_at` 的台北日 → `as_of_after_fetch_day`。
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from src.data.macro.official_pmi_csv import PmiCsvResult, parse_pmi_csv
from src.data.macro.official_pmi_store import (
    BODY_FILENAME, DATASET_PMI_6100, SCHEMA_PMI_CACHE, read_body, read_meta, validate_source_description,
)
from src.data.stock.official_cache_store import READ_CORRUPT, READ_MISSING

# ── Fact 狀態 ─────────────────────────────────────────────────────────
FACT_OK = "ok"
FACT_MISSING = "missing"
FACT_INVALID = "invalid"

# ── 固定原因碼 ────────────────────────────────────────────────────────
REASON_CACHE_MISSING = "cache_missing"
REASON_CACHE_UNREADABLE = "cache_unreadable"
REASON_BAD_SCHEMA = "bad_schema"
REASON_BAD_FIELD_TYPE = "bad_field_type"
REASON_SCHEMA_MISMATCH = "schema_mismatch"
REASON_DATASET_MISMATCH = "dataset_mismatch"
REASON_SOURCE_INVALID = "source_invalid"
REASON_BODY_FILE_MISMATCH = "body_file_mismatch"
REASON_BODY_MISSING = "body_missing"
REASON_BODY_UNREADABLE = "body_unreadable"
REASON_SHA256_MISMATCH = "sha256_mismatch"
REASON_BODY_BYTES_MISMATCH = "body_bytes_mismatch"
REASON_BAD_FETCHED_AT = "bad_fetched_at"
REASON_FETCHED_IN_FUTURE = "fetched_at_in_future"
REASON_AS_OF_MISMATCH = "as_of_mismatch"
REASON_AS_OF_AFTER_FETCH = "as_of_after_fetch_day"
REASON_N_ROWS_MISMATCH = "n_rows_mismatch"
REASON_PARSE_PREFIX = "parse_"

TAIPEI_UTC_OFFSET_HOURS = 8
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
_EXPECTED_KEYS = frozenset({"schema", "dataset", "source", "fetched_at", "as_of", "n_rows", "body_sha256", "body_bytes", "body_file"})
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class OfficialPmiFact:
    """重驗後的快取事實（不可變）。`state`＝`ok`／`missing`／`invalid`。

    - `ok`：`result` 是重新解析的 `PmiCsvResult`（含 `rows`／`as_of`／`latest_pmi`）；`reason` 為 None；
      `source`／`dataset`／`fetched_at`／`body_sha256` 取自已通過比對的中繼檔欄位。⚠️ 不含新鮮度判斷（見模組 docstring）。
    - `missing`／`invalid`：`result` 為 None，`reason` 是固定原因碼；**沒有任何值可顯示**（⛔ 補 0、⛔ 沿用舊值）。
    """
    state: str
    reason: str | None = None
    result: PmiCsvResult | None = None
    source: str | None = None
    dataset: str | None = None
    fetched_at: str | None = None
    body_sha256: str | None = None

    def __post_init__(self) -> None:
        if self.state not in (FACT_OK, FACT_MISSING, FACT_INVALID):
            raise ValueError("unknown state")
        if self.state == FACT_OK:
            if self.result is None or self.reason is not None or not self.result.ok:
                raise ValueError("inconsistent ok fact")
        elif self.result is not None or not self.reason:
            raise ValueError("inconsistent non-ok fact")

    @property
    def ok(self) -> bool:
        return self.state == FACT_OK


def _invalid(reason: str) -> OfficialPmiFact:
    return OfficialPmiFact(state=FACT_INVALID, reason=reason)


def _current_taipei_today() -> date:
    """唯一讀時鐘的地方（薄包裝用）；核心 `_verify` 不碰時鐘。"""
    return datetime.now(timezone.utc).astimezone(_TAIPEI_TZ).date()


def get_official_pmi_fact(*, cache_dir: object = None, today: date | None = None) -> OfficialPmiFact:
    """讀快取並重驗 → `OfficialPmiFact`。`today`＝台北日曆日（`datetime.date`；測試注入）；None＝讀一次系統時鐘。"""
    day = _current_taipei_today() if today is None else today
    if isinstance(day, datetime) or not isinstance(day, date):
        raise ValueError("today must be a datetime.date (Taipei calendar day)")
    return _verify(day, cache_dir=cache_dir)


def _verify(today: date, *, cache_dir: object) -> OfficialPmiFact:
    read = read_meta(cache_dir=cache_dir)
    if read.state == READ_MISSING:
        return OfficialPmiFact(state=FACT_MISSING, reason=REASON_CACHE_MISSING)
    if read.state == READ_CORRUPT or read.data is None:
        return _invalid(REASON_CACHE_UNREADABLE)
    data = read.data
    if set(data.keys()) != _EXPECTED_KEYS:
        return _invalid(REASON_BAD_SCHEMA)
    for key in ("schema", "dataset", "source", "fetched_at", "as_of", "body_sha256", "body_file"):
        if not isinstance(data[key], str):
            return _invalid(REASON_BAD_FIELD_TYPE)
    n_rows, body_bytes = data["n_rows"], data["body_bytes"]
    for count in (n_rows, body_bytes):
        if isinstance(count, bool) or not isinstance(count, int):
            return _invalid(REASON_BAD_FIELD_TYPE)
    if data["schema"] != SCHEMA_PMI_CACHE:
        return _invalid(REASON_SCHEMA_MISMATCH)
    if data["dataset"] != DATASET_PMI_6100:
        return _invalid(REASON_DATASET_MISMATCH)
    try:
        validate_source_description(data["source"])
    except ValueError:
        return _invalid(REASON_SOURCE_INVALID)
    if data["body_file"] != BODY_FILENAME:                       # 開檔用本檔常數，不用檔內給的名字
        return _invalid(REASON_BODY_FILE_MISMATCH)
    body_read = read_body(cache_dir=cache_dir)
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
        fetched_day = fetched_at.astimezone(timezone.utc).astimezone(_TAIPEI_TZ).date()
    except (ValueError, OverflowError):
        return _invalid(REASON_BAD_FETCHED_AT)
    if fetched_day > today:
        return _invalid(REASON_FETCHED_IN_FUTURE)
    result = parse_pmi_csv(body)
    if result.error_code is not None:
        return _invalid(REASON_PARSE_PREFIX + result.error_code)
    assert result.as_of is not None
    if data["as_of"] != result.as_of.isoformat():
        return _invalid(REASON_AS_OF_MISMATCH)
    if result.as_of > fetched_day:                               # 資料月月初不可能晚於抓取日（皆為台北日曆日）
        return _invalid(REASON_AS_OF_AFTER_FETCH)
    if n_rows != result.n_rows:
        return _invalid(REASON_N_ROWS_MISMATCH)
    return OfficialPmiFact(state=FACT_OK, result=result, source=data["source"], dataset=data["dataset"], fetched_at=data["fetched_at"],
                           body_sha256=claimed_sha)
