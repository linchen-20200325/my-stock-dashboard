"""src/services/official_twse_mi5mins_csv_inmemory.py — 11755 指數歷史：精確 CSV 網址、**只在記憶體**的單次取數（L3；旗標預設關）。

依據：GPT 裁定 #1199 c7581270667「11755 L 段」L1／L2（本人 12/11 核准）與 G1 c7618206054 g1–g4。**本檔是 Draft 骨架：不綁任何真後端。**
- 沒有真傳輸：`fetch_csv` 與 `ledger` 都由呼叫端注入；未注入＝fail-closed（不 GET）。本檔不 import 任何網路、檔案、DB、快取模組（AST 守衛鎖死）。
- 旗標 `shared.mi5mins_source_switch.MI5MINS_CSV_ENABLED` 預設 False＝本路徑一律拒絕（不碰帳本、不 GET）；與舊 OpenAPI 11755 路徑互斥（舊路徑的對側互鎖需修改其形狀鎖，另案請示，見 PR）。

流程（每一步失敗都不 GET；GET 只可能發生在第 6 步，且至多 1 次）：
1. 旗標關 → `disabled`。2. `now` 必須 aware。3. 台北當日 17:00 前 → `not_yet_published`（不認領）。
4. 交易日：呼叫端注入的休市表（`shared.trading_days.CalendarSets`）經 L0 `classify_day`；未注入／拋例外／UNDETERMINED／CLOSED → 不 GET（`calendar_unavailable`／`calendar_undetermined`／`not_trading_day`）。
   ⚠️ repo 內**沒有**零 I/O 的靜態年度休市表（`twse_holiday_fetcher` 是網路取數），故本檔只吃注入；颱風臨時休市為已知限制。
5. 帳本**先占額**：`ledger.claim(台北日)`→`CLAIMED` 才繼續；`ALREADY`→`already_claimed`；其餘／例外→`ledger_unavailable`（fail-closed）。占額即消耗，後續任何結果都不退還、不重試。
6. 恰好一次 `fetch_csv(MI5MINS_CSV_URL)`（URL 逐字單一；不重試、不轉址、不降級、不打他源）。例外／逾時＝`fetch_failed`；HTTP 非 200＝`http_rejected`。
7. 解析（記憶體；不存 hash／原文）：嚴格欄位／日期／數值驗證，失敗＝`invalid_data`；空＝`no_data`。8. `ledger.record(台北日, 固定結果碼)`（失敗忽略：額度已消耗，不補寫、不重 GET）。

⚠️ NV：CSV 實際欄名／日期格式／編碼未經實取驗證（登記頁只給網址）。下方 `_EXPECTED_HEADER`、民國 7 碼日期是依同資料集 JSON 欄位推得的**候選**；不符一律 `invalid_data`（fail-closed，不猜）。
⛔ 本檔不輸出任何 log／print、不寫任何檔；結果只在回傳物件（記憶體）。
"""
from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Protocol

from shared import mi5mins_source_switch as _switch
from shared.trading_days import TRADING, CalendarSets, classify_day

#: 逐字單一允許網址（G1 c7618206054 ①；頁面登記 FACT，無人實際 GET 過）。
MI5MINS_CSV_URL = "https://www.twse.com.tw/indicesReport/MI_5MINS_HIST?response=open_data"
PUBLISH_AFTER_TAIPEI_HOUR = 17
_TAIPEI_TZ = timezone(timedelta(hours=8))

# ── 狀態碼（固定集合；不含任何遠端文字）──
S_DISABLED = "disabled"
S_NOT_YET_PUBLISHED = "not_yet_published"
S_CALENDAR_UNAVAILABLE = "calendar_unavailable"
S_CALENDAR_UNDETERMINED = "calendar_undetermined"
S_NOT_TRADING_DAY = "not_trading_day"
S_LEDGER_UNAVAILABLE = "ledger_unavailable"
S_ALREADY_CLAIMED = "already_claimed"
S_FETCH_FAILED = "fetch_failed"
S_HTTP_REJECTED = "http_rejected"
S_NO_DATA = "no_data"
S_INVALID_DATA = "invalid_data"
S_OK = "ok"
#: 帳本只准記這些固定結果碼（G1：不存 hash／值／原文）。
LEDGER_OUTCOMES = frozenset({S_FETCH_FAILED, S_HTTP_REJECTED, S_NO_DATA, S_INVALID_DATA, S_OK})

CLAIMED, ALREADY, UNAVAILABLE = "CLAIMED", "ALREADY", "UNAVAILABLE"

_EXPECTED_HEADER = ("日期", "開盤指數", "最高指數", "最低指數", "收盤指數")   # NV 候選


class Ledger(Protocol):
    """非公開、原子「先占額」帳本介面（真後端未定；本檔只認這個介面）。

    - `claim(day_iso)`：原子占額，回 CLAIMED／ALREADY／UNAVAILABLE（其餘值與例外一律當 UNAVAILABLE）。
    - `record(day_iso, outcome)`：只記固定結果碼（`LEDGER_OUTCOMES`）；失敗不影響已消耗的額度。
    """

    def claim(self, day_iso: str) -> str: ...
    def record(self, day_iso: str, outcome: str) -> None: ...


@dataclass(frozen=True)
class IndexRow:
    """單日加權指數 OHLC（點）；只存在於記憶體。"""
    day: date
    open_points: float
    high_points: float
    low_points: float
    close_points: float


@dataclass(frozen=True)
class CsvRunResult:
    """一次執行結果（不可變；`rows` 只在記憶體，絕不落地）。`attempted`＝是否真的發出了那次 GET。"""
    status: str
    taipei_day: str | None = None
    attempted: bool = False
    as_of: date | None = None
    rows: tuple[IndexRow, ...] = ()


def _roc7_to_date(raw: str) -> date | None:
    if len(raw) != 7 or not raw.isascii() or not raw.isdigit():
        return None
    try:
        return date(int(raw[:3]) + 1911, int(raw[3:5]), int(raw[5:7]))
    except ValueError:
        return None


def _num(raw: str) -> float | None:
    s = "".join(raw.split(","))
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) and v > 0 else None


def parse_csv_in_memory(body: object, *, today: date) -> tuple[str, tuple[IndexRow, ...]]:
    """bytes → (`ok`|`no_data`|`invalid_data`, rows)。純函式；全有或全無（任一列不合法＝整份 invalid）。"""
    if not isinstance(body, (bytes, bytearray)):
        return S_INVALID_DATA, ()
    try:
        text = bytes(body).decode("utf-8-sig")
    except UnicodeDecodeError:
        return S_INVALID_DATA, ()
    if not text.strip():
        return S_NO_DATA, ()
    try:
        grid = [r for r in csv.reader(io.StringIO(text)) if r and any(c.strip() for c in r)]
    except csv.Error:
        return S_INVALID_DATA, ()
    if not grid or tuple(c.strip() for c in grid[0]) != _EXPECTED_HEADER:
        return S_INVALID_DATA, ()
    if len(grid) == 1:
        return S_NO_DATA, ()
    rows: list[IndexRow] = []
    prev: date | None = None
    for r in grid[1:]:
        if len(r) != len(_EXPECTED_HEADER):
            return S_INVALID_DATA, ()
        d = _roc7_to_date(r[0].strip())
        nums = [_num(c.strip()) for c in r[1:]]
        if d is None or d > today or d.weekday() >= 5 or (prev is not None and d <= prev) or any(n is None for n in nums):
            return S_INVALID_DATA, ()
        o, h, lo, c = nums  # type: ignore[misc]
        if not (h >= lo and lo <= o <= h and lo <= c <= h):
            return S_INVALID_DATA, ()
        rows.append(IndexRow(d, o, h, lo, c))
        prev = d
    return S_OK, tuple(rows)


def run_mi5mins_csv_once(*, now: datetime, ledger: Ledger | None, calendar: Callable[[], CalendarSets] | None,
                         fetch_csv: Callable[[str], tuple[int, bytes]] | None, enabled: bool | None = None) -> CsvRunResult:
    """見模組 docstring。純編排：所有外部依賴由呼叫端注入；沒有任何預設後端。"""
    on = _switch.MI5MINS_CSV_ENABLED if enabled is None else enabled
    if on is not True:
        return CsvRunResult(status=S_DISABLED)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    taipei = now.astimezone(_TAIPEI_TZ)
    day = taipei.date()
    day_iso = day.isoformat()
    if taipei.hour < PUBLISH_AFTER_TAIPEI_HOUR:
        return CsvRunResult(status=S_NOT_YET_PUBLISHED, taipei_day=day_iso)

    if calendar is None:
        return CsvRunResult(status=S_CALENDAR_UNAVAILABLE, taipei_day=day_iso)
    try:
        cal = calendar()
        verdict = classify_day(day, closed=cal.closed, trading=cal.trading, unclassified=cal.unclassified,
                               covered_years=cal.covered_years)
    except Exception:  # noqa: BLE001 — 任何失敗＝無法證明是交易日＝不 GET
        return CsvRunResult(status=S_CALENDAR_UNAVAILABLE, taipei_day=day_iso)
    if verdict.status != TRADING:
        return CsvRunResult(status=S_NOT_TRADING_DAY if verdict.status == "closed" else S_CALENDAR_UNDETERMINED,
                            taipei_day=day_iso)

    if ledger is None or fetch_csv is None:
        return CsvRunResult(status=S_LEDGER_UNAVAILABLE, taipei_day=day_iso)
    try:
        claim = ledger.claim(day_iso)
    except Exception:  # noqa: BLE001
        claim = UNAVAILABLE
    if claim == ALREADY:
        return CsvRunResult(status=S_ALREADY_CLAIMED, taipei_day=day_iso)
    if claim != CLAIMED:
        return CsvRunResult(status=S_LEDGER_UNAVAILABLE, taipei_day=day_iso)

    # ── 額度已消耗：以下恰好一次 GET，任何結果都不重試 ──
    try:
        http_status, body = fetch_csv(MI5MINS_CSV_URL)
    except Exception:  # noqa: BLE001
        return _finish(ledger, day_iso, S_FETCH_FAILED)
    if http_status != 200:
        return _finish(ledger, day_iso, S_HTTP_REJECTED)
    status, rows = parse_csv_in_memory(body, today=day)
    return _finish(ledger, day_iso, status, rows)


def _finish(ledger: Ledger, day_iso: str, status: str, rows: tuple[IndexRow, ...] = ()) -> CsvRunResult:
    try:
        ledger.record(day_iso, status)
    except Exception:  # noqa: BLE001 — 額度已消耗；不補寫、不重 GET
        pass
    return CsvRunResult(status=status, taipei_day=day_iso, attempted=True,
                        as_of=rows[-1].day if rows else None, rows=rows)
