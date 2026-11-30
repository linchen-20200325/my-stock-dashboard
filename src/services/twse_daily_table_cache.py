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
- **`now` 的責任在呼叫端（Fail Loud，無自癒）**：呼叫端若傳入錯誤的（例如未來的）`now`，單槽會被鎖在那個時間點（`fetched_at`／冷卻都以它計）；
  本檔**不**自行修正或夾住時鐘。復原方式＝建立新實例（丟棄舊實例）。`now` 必須是 aware datetime 且可轉成 UTC，否則在打上游**之前**就拒絕（`TypeError`／`ValueError`）。
- `fetched_at` 取 **submit 起始時**注入的 `now`（不是 fetch 完成時間）：fetch 越慢，表看起來越舊，是保守方向。
- **`HIT` ≠ fresh**：`HIT` 只代表「存放後尚未超過 TTL」，**不代表資料日新鮮**；`as_of` 新鮮度必須由呼叫端用 `staleness_days` 另行判定。
- TTL＝`shared.ttls.TTL_30MIN`（⛔ 不得用 `TTL_1DAY`：隔日會顯示前一日表）。
- 新鮮度三態（fresh／stale／undeterminable）**由呼叫端**用 `shared.staleness.staleness_days`＋`STALE_DAYS_DAILY` 判定（負天數／`as_of` 晚於 today→undeterminable）；
  本檔只提供 TTL 層的 HIT／EXPIRED，**兩者互相獨立**：TTL 內的表仍可能因 `as_of` 過舊而 stale。

═══ 限制（據實）═══
建構子要求 `cooldown_s < ttl_s`（否則 TTL 內永遠無法刷新）。fetch 回傳的 Mapping 不被信任：不信 `len()`、迭代時計數、超過上限即中止；
驗證階段的任何例外（`__iter__`／`items()`／`__getitem__`）一律回固定碼 `table_invalid`，不帶出原文。
**精確型別**：鍵必須是精確 `str`、`as_of` 必須是精確 `date`、列值只認精確標量與精確 `tuple`／`frozenset`（元素數 ≤ `MAX_ROW_ELEMENTS`、深度 ≤ `MAX_VALUE_DEPTH`），
子類一律拒（`rows_invalid`／`as_of_invalid`），不執行其 `__iter__`／`__eq__`／`__hash__`，避免以可子類化的容器無限迭代卡死單飛。
不依賴 `len(rows)`：以自建 dict 的 len 對迭代計數比對，自洽的重複鍵 Mapping → `rows_invalid`。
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
MSG_NOW_RANGE = "now is outside the supported range"
MSG_FETCH_TYPE = "fetch must be callable"

#: 單一列值（含巢狀）中單一 tuple／frozenset 的元素數上限；迭代前以內建 len 檢查（精確型別的 len 才可信）。
MAX_ROW_ELEMENTS: int = 64
#: 列值巢狀深度上限（外層 tuple 為深度 0；超過即拒）。
MAX_VALUE_DEPTH: int = 4

# 只認**精確型別**（`type(x) is …`）：子類可覆寫 __iter__／__eq__／__hash__／__len__，一律不信任。
_EXACT_SCALAR_TYPES = (str, int, float, bool, type(None), date, bytes)


def _is_exact_scalar(v: object) -> bool:
    t = type(v)
    return any(t is s for s in _EXACT_SCALAR_TYPES)            # 用身分比較，不呼叫（可能被覆寫的）型別 __eq__


def _immutable_value(v: object, depth: int = 0) -> bool:
    """列值必須是不可變且**精確型別**：標量（str／int／float／bool／None／date／bytes）或由它們組成的精確 tuple／frozenset。
    子類（含 str／int／date／tuple／frozenset 子類）一律拒；迭代前先以內建 len 檢查元素數上限（不信任子類的 __iter__／__len__）。"""
    if depth > MAX_VALUE_DEPTH:
        return False
    if _is_exact_scalar(v):
        return True
    if type(v) is tuple or type(v) is frozenset:
        if len(v) > MAX_ROW_ELEMENTS:
            return False
        return all(_immutable_value(x, depth + 1) for x in v)
    return False


def _to_utc(now: object) -> datetime:
    """驗證 `now`（aware datetime 且可轉 UTC）並轉成 UTC；失敗以**固定訊息**拒絕（呼叫上游之前）。"""
    if not isinstance(now, datetime):
        raise TypeError(MSG_NOW_TYPE)
    try:
        if now.tzinfo is None or now.utcoffset() is None:
            raise TypeError(MSG_NOW_TYPE)
        return now.astimezone(timezone.utc)
    except (OverflowError, ValueError):
        raise ValueError(MSG_NOW_RANGE) from None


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
    if type(raw) is not tuple or len(raw) != 2:               # 精確 tuple 才 len／解包；子類先以 type 擋掉，不呼叫其 __iter__／__len__
        return None, None, CODE_TABLE_INVALID
    rows, as_of = raw
    if as_of is None:
        return None, None, CODE_AS_OF_MISSING
    if type(as_of) is not date:                               # 精確 date：datetime 與任何 date 子類一律拒
        return None, None, CODE_AS_OF_INVALID
    if not isinstance(rows, Mapping):
        return None, None, CODE_ROWS_INVALID
    # 不信任 Mapping：完全不依賴 len(rows)（它可被覆寫／說謊）；迭代時計數，超過上限即中止（防說謊的 __len__／無限迭代）。
    # 這裡任何例外由呼叫端的 try/except 轉成固定碼，不帶出原文。
    frozen: dict[str, object] = {}
    n = 0
    for k, v in rows.items():
        n += 1
        if n > max_rows:
            return None, None, CODE_TOO_MANY_ROWS
        if type(k) is not str or not k or not _immutable_value(v):      # 鍵必須是精確 str
            return None, None, CODE_ROWS_INVALID
        frozen[k] = v
    if n == 0:
        return None, None, CODE_ROWS_EMPTY
    if len(frozen) != n:                                      # 自建 dict 的 len 對迭代計數：自洽的重複鍵 Mapping → 拒存
        return None, None, CODE_ROWS_INVALID
    return MappingProxyType(frozen), as_of, None


class TwseDailyTableCache:
    """單槽、執行緒安全、時鐘注入的公開單日整表快取。語意見模組 docstring。"""

    def __init__(self, *, ttl_s: float = TABLE_TTL_S, cooldown_s: float = COOLDOWN_S, max_rows: int = MAX_TABLE_ROWS) -> None:
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 for x in (ttl_s, cooldown_s, max_rows)):
            raise ValueError("ttl_s／cooldown_s／max_rows 必須是正數")
        if not cooldown_s < ttl_s:
            raise ValueError("cooldown_s 必須小於 ttl_s")
        self._ttl_s = float(ttl_s)
        self._cooldown_s = float(cooldown_s)
        self._max_rows = int(max_rows)
        self._lock = threading.Lock()
        self._slot: StoredTable | None = None
        self._last_attempt: datetime | None = None
        self._in_flight = False

    def peek(self, now: datetime) -> PeekResult:
        """只讀：絕不呼叫 fetch、零網路、不改狀態。"""
        now_utc = _to_utc(now)
        with self._lock:
            slot = self._slot
        if slot is None:
            return PeekResult(PEEK_EMPTY)
        age = (now_utc - slot.fetched_at).total_seconds()
        if 0 <= age < self._ttl_s:
            return PeekResult(PEEK_HIT, slot)
        return PeekResult(PEEK_EXPIRED)                      # 過期或時鐘倒退：不回資料、不自動重取

    def fetch_and_store(self, fetch, now: datetime) -> FetchOutcome:
        """僅 submit 路徑。語意見模組 docstring。"""
        if not callable(fetch):
            raise TypeError(MSG_FETCH_TYPE)
        now_utc = _to_utc(now)                                # 打上游之前就驗證 now（含可轉 UTC）
        with self._lock:
            if self._in_flight:
                return FetchOutcome(FETCH_IN_PROGRESS)
            last = self._last_attempt
            if last is not None:
                since = (now_utc - last).total_seconds()
                if since < 0 or since < self._cooldown_s:     # 時鐘倒退視為仍在冷卻
                    return FetchOutcome(FETCH_COOLDOWN)
            self._in_flight = True
            self._last_attempt = now_utc                      # 任何一次上游嘗試（成功或失敗）都啟動冷卻
        try:
            try:
                raw = fetch()
            except Exception:                                 # noqa: BLE001 — fetch 例外原文不帶出；BaseException（中斷）不吞
                return FetchOutcome(FETCH_FAILED, CODE_FETCH_FAILED)
            try:
                rows, as_of, code = _validate_table(raw, self._max_rows)
            except Exception:                                 # noqa: BLE001 — 惡意／壞 Mapping 的例外原文不帶出；中斷不吞（驗證）
                return FetchOutcome(FETCH_FAILED, CODE_TABLE_INVALID)
            if code is not None or rows is None or as_of is None:
                return FetchOutcome(FETCH_FAILED, code or CODE_TABLE_INVALID)
            stored = StoredTable(rows=rows, as_of=as_of, fetched_at=now_utc)
            with self._lock:
                self._slot = stored                           # 成功才存；單槽直接取代
            return FetchOutcome(FETCH_STORED)
        finally:
            with self._lock:
                self._in_flight = False
