"""src/services/twse_daily_table_cache.py — 公開「上市個股日成交」單日整表的單槽快取（L3；R23.85；**暫定介面，待 B／P 鎖定後可能改名**）。

只存**公開、不分人**的當日整表（代號 → 該列），讓同一張表可服務任意代號的查詢。⛔ 本檔**不取數**：取數函式 `fetch` 由呼叫端注入；
⛔ 不 import streamlit／requests／session／os／time／logging；不取時鐘（`now` 一律注入）；不存個人代號／VM／session／憑證；無全域可變狀態
（本檔只提供 class；**跨 session 共用請由呼叫端持有單一實例**，例如 `st.cache_resource`，本檔不替它決定）。

查證（R23.85 步驟 1）：repo 內**沒有等價元件**。最接近者：`shared/fail_cooldown.py`（逐鍵失敗冷卻，但用 `time.monotonic()`、不可注入時鐘、
不存成功結果）、`src/services/connection_diag_service.py`（單一函式的 Lock＋冷卻，不是資料存放）、各處 `@st.cache_data`（綁 streamlit，
無法表達 HIT／EXPIRED／EMPTY 與 peek／submit 分離）。故新增本檔；冷卻秒數沿用 `shared.fail_cooldown.FAIL_COOLDOWN_SEC`（既有 SSOT，不內嵌數字）。

═══ 入口 ═══
- `peek(now)`：**只讀**，絕不呼叫 fetch、零網路、不改任何狀態。回 `HIT`（帶表）／`EXPIRED`（**不回資料**）／`EMPTY`。
  過期**不會**自動重取；時鐘倒退（`now` 早於存放時間）→ 視為 `EXPIRED`（不可信，不當新鮮）。
- `fetch_and_store(fetch, now)`：僅 submit 路徑。回 `FetchOutcome`：`STORED`／`COOLDOWN`／`IN_PROGRESS`／`FAILED`（固定去敏碼，不含例外原文）。
  - 全域冷卻：**任何一次**上游嘗試（成功或失敗）之後的 `COOLDOWN_S` 秒內不再打上游（含 fresh 命中時的重複 submit）；時鐘倒退視為仍在冷卻。
  - 單飛：同時只有一個 fetch；另一個呼叫回 `IN_PROGRESS`（不排隊、不重打）。fetch 在鎖外執行；任何例外／中斷都會清掉單飛旗標。
  - **成功才存**：fetch 必須回 `(rows, as_of)`；`rows` 為非空 Mapping（代號 str → 不可變的列值）、`as_of` 為 `date`（**缺→拒存**，`as_of_missing`）。
    解析失敗／缺資料日／無列／列值可變／列數超過 `MAX_TABLE_ROWS` → 不存、**不覆蓋**既有項。刷新失敗保留舊項，**新鮮度仍以原 `fetched_at` 計**。
  - `fetched_at`＝存放當下由注入的 `now`（轉 UTC）記錄；之後的命中、失敗、冷卻都**不改寫**。
- TTL＝`shared.ttls.TTL_30MIN`（⛔ 不得用 `TTL_1DAY`：隔日會顯示前一日表）。
- 新鮮度三態（fresh／stale／undeterminable）**由呼叫端**用 `shared.staleness.staleness_days`＋`STALE_DAYS_DAILY` 判定（負天數／`as_of` 晚於 today→undeterminable）；
  本檔只提供 TTL 層的 HIT／EXPIRED，**兩者互相獨立**：TTL 內的表仍可能因 `as_of` 過舊而 stale。

═══ 限制（據實）═══
單槽（容量 1 張表）、`MAX_TABLE_ROWS` 列上限（依據：上市＋ETF 約 1,000～1,500 列，取寬鬆具名上限，待 B／G 確認）；列值只做「不可變」檢查，不驗內容；
不處理多進程（單進程內的 Lock）。無 production caller。
"""
from __future__ import annotations

import threading
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timezone
from types import MappingProxyType

from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.ttls import TTL_30MIN

# ── 具名常數 ────────────────────────────────────────────────────────────
#: 表的 TTL（秒）＝TTL_30MIN；⛔ 不得換成 TTL_1DAY。
TABLE_TTL_S: int = TTL_30MIN
#: 上游嘗試之後的全域冷卻（秒）＝既有 SSOT `FAIL_COOLDOWN_SEC`。
COOLDOWN_S: float = FAIL_COOLDOWN_SEC
#: 單張表的列數上限（有限容量）；超過→拒存。
MAX_TABLE_ROWS: int = 10_000

PEEK_HIT = "hit"
PEEK_EXPIRED = "expired"
PEEK_EMPTY = "empty"
FETCH_STORED = "stored"
FETCH_COOLDOWN = "cooldown"
FETCH_IN_PROGRESS = "in_progress"
FETCH_FAILED = "failed"

# 固定去敏碼（FETCH_FAILED 的 `code`）
CODE_FETCH_FAILED = "fetch_failed"          # fetch 擲例外（原文不帶出）
CODE_TABLE_INVALID = "table_invalid"        # fetch 回傳不是 (rows, as_of)
CODE_AS_OF_MISSING = "as_of_missing"        # 缺資料日
CODE_AS_OF_INVALID = "as_of_invalid"        # 資料日不是 date（含 datetime）
CODE_ROWS_EMPTY = "rows_empty"              # 無列
CODE_ROWS_INVALID = "rows_invalid"          # 列映射／列值不合法（含可變值）
CODE_TOO_MANY_ROWS = "too_many_rows"        # 超過容量上限

MSG_NOW_TYPE = "now must be an aware datetime"
MSG_FETCH_TYPE = "fetch must be callable"

_IMMUTABLE_SCALARS = (str, int, float, bool, type(None), date, bytes)


def _immutable_value(v: object, depth: int = 0) -> bool:
    """列值必須是不可變（str／數字／bool／None／date／bytes，或由它們組成的 tuple／frozenset）。"""
    if depth > 4:
        return False
    if isinstance(v, _IMMUTABLE_SCALARS):
        return True
    if isinstance(v, (tuple, frozenset)):
        return all(_immutable_value(x, depth + 1) for x in v)
    return False


def _aware(x: object) -> bool:
    return isinstance(x, datetime) and x.tzinfo is not None and x.utcoffset() is not None


@dataclass(frozen=True)
class StoredTable:
    """已存放的公開單日整表（不可變）。`rows` 是唯讀映射（代號→列）；`fetched_at` 是存放當下（aware UTC），命中不改寫。"""
    rows: Mapping[str, object]
    as_of: date
    fetched_at: datetime


@dataclass(frozen=True)
class PeekResult:
    """`peek` 的結果。只有 `HIT` 帶 `table`；`EXPIRED`／`EMPTY` 的 `table` 為 None（過期不回資料）。"""
    status: str
    table: StoredTable | None = None


@dataclass(frozen=True)
class FetchOutcome:
    """`fetch_and_store` 的結果。`FAILED` 才有固定去敏碼 `code`；其餘為 None。"""
    status: str
    code: str | None = None


def _validate_table(raw: object, max_rows: int) -> tuple[Mapping[str, object] | None, date | None, str | None]:
    """fetch 的回傳 → (唯讀 rows, as_of, 失敗碼)。失敗時前兩者為 None。"""
    if not isinstance(raw, tuple) or len(raw) != 2:
        return None, None, CODE_TABLE_INVALID
    rows, as_of = raw
    if as_of is None:
        return None, None, CODE_AS_OF_MISSING
    if not isinstance(as_of, date) or isinstance(as_of, datetime):
        return None, None, CODE_AS_OF_INVALID
    if not isinstance(rows, Mapping):
        return None, None, CODE_ROWS_INVALID
    if len(rows) == 0:
        return None, None, CODE_ROWS_EMPTY
    if len(rows) > max_rows:
        return None, None, CODE_TOO_MANY_ROWS
    frozen: dict[str, object] = {}
    for k, v in rows.items():
        if not isinstance(k, str) or not k or not _immutable_value(v):
            return None, None, CODE_ROWS_INVALID
        frozen[k] = v
    return MappingProxyType(frozen), as_of, None


class TwseDailyTableCache:
    """單槽、執行緒安全、時鐘注入的公開單日整表快取。語意見模組 docstring。"""

    def __init__(self, *, ttl_s: float = TABLE_TTL_S, cooldown_s: float = COOLDOWN_S, max_rows: int = MAX_TABLE_ROWS) -> None:
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 for x in (ttl_s, cooldown_s, max_rows)):
            raise ValueError("ttl_s／cooldown_s／max_rows 必須是正數")
        self._ttl_s = float(ttl_s)
        self._cooldown_s = float(cooldown_s)
        self._max_rows = int(max_rows)
        self._lock = threading.Lock()
        self._slot: StoredTable | None = None
        self._last_attempt: datetime | None = None
        self._in_flight = False

    def peek(self, now: datetime) -> PeekResult:
        """只讀：絕不呼叫 fetch、零網路、不改狀態。"""
        if not _aware(now):
            raise TypeError(MSG_NOW_TYPE)
        with self._lock:
            slot = self._slot
        if slot is None:
            return PeekResult(PEEK_EMPTY)
        age = (now - slot.fetched_at).total_seconds()
        if 0 <= age < self._ttl_s:
            return PeekResult(PEEK_HIT, slot)
        return PeekResult(PEEK_EXPIRED)                      # 過期或時鐘倒退：不回資料、不自動重取

    def fetch_and_store(self, fetch, now: datetime) -> FetchOutcome:
        """僅 submit 路徑。語意見模組 docstring。"""
        if not callable(fetch):
            raise TypeError(MSG_FETCH_TYPE)
        if not _aware(now):
            raise TypeError(MSG_NOW_TYPE)
        with self._lock:
            if self._in_flight:
                return FetchOutcome(FETCH_IN_PROGRESS)
            last = self._last_attempt
            if last is not None:
                since = (now - last).total_seconds()
                if since < 0 or since < self._cooldown_s:     # 時鐘倒退視為仍在冷卻
                    return FetchOutcome(FETCH_COOLDOWN)
            self._in_flight = True
            self._last_attempt = now                          # 任何一次上游嘗試（成功或失敗）都啟動冷卻
        try:
            try:
                raw = fetch()
            except Exception:                                 # noqa: BLE001 — 例外原文不帶出；BaseException（中斷）不吞
                return FetchOutcome(FETCH_FAILED, CODE_FETCH_FAILED)
            rows, as_of, code = _validate_table(raw, self._max_rows)
            if code is not None or rows is None or as_of is None:
                return FetchOutcome(FETCH_FAILED, code or CODE_TABLE_INVALID)
            stored = StoredTable(rows=rows, as_of=as_of, fetched_at=now.astimezone(timezone.utc))
            with self._lock:
                self._slot = stored                           # 成功才存；單槽直接取代
            return FetchOutcome(FETCH_STORED)
        finally:
            with self._lock:
                self._in_flight = False
