"""src/services/official_twse_mi5mins_csv_inmemory.py — 11755 指數歷史：精確 CSV 網址、**只在記憶體**的單次取數（L3；旗標預設關）。

依據：GPT 裁定 #1199 c7581270667「11755 L 段」L1／L2（本人 12/11 核准）與 G1 c7618206054 g1–g4。**本檔是 Draft 骨架：不含任何真後端、不得宣稱已滿足全系統額度。**
- 沒有真傳輸：`fetch_csv`、`ledger`、休市表都由呼叫端注入；未注入＝fail-closed（不 GET）。本檔不 import 任何網路、檔案、DB、鎖、快取模組（AST 守衛鎖死）。
- 旗標 `shared.mi5mins_source_switch.MI5MINS_CSV_ENABLED` 預設 False＝本路徑一律拒絕（不碰帳本、不 GET）。**本函式沒有任何旗標覆寫參數**（只認模組旗標，避免雙 caller）。
  與舊 OpenAPI 11755 producer 雙側互斥：旗標開時舊 producer 回 `superseded_by_csv_path`（本 PR 已做；有效 caller 淨數恆＝1）。

⚠️ 帳本範圍（GPT L2／本人：不得以單機暫存鎖冒充跨專案全系統每日一次）：
- 帳本物件必須自我宣告 `scope == LEDGER_SCOPE_SYSTEM_WIDE`，否則 `ledger_unavailable`（不 claim、不 GET）。**自我宣告不是證明**。
- 既有 `official_cache_store.claim_taipei_day`（O_EXCL 檔案認領）＝單機／單快取目錄鎖，**明文不得作本帳本後端**（AST 守衛禁止 import）；fcntl／msvcrt／sqlite3／tempfile／filelock／os.open 同。
- 真後端＝兩案（本案與基金案）共用的**非公開跨機狀態**，須：本人 L 段 NAS 授權＋S07＋#1237（認證 fail-closed）＋基金 AI2 共用入口，並經 G1／O1 核證後，才可列為翻旗標前置。本 PR 無任何真後端。

流程（每一步失敗都不 GET；GET 只可能發生在第 6 步，且至多 1 次）：
1. 模組旗標關 → `disabled`。2. `now` 必須 aware。3. 台北當日 17:00 前 → `not_yet_published`（不認領）。
4. 交易日：呼叫端注入的休市表（`shared.trading_days.CalendarSets`）經 L0 `classify_day`；未注入／拋例外／UNDETERMINED／CLOSED → 不 GET。
   翻旗標時由 runner 注入既有合法引擎 `src/data/stock/twse_holiday_fetcher.fetch_twse_holiday_calendar(taipei_year=…)` 的集合（既有生產 caller；沿用其快取層、不新增請求頻率、非新來源）；runner 須在帳本 claim 之前取得，失敗即 `calendar_unavailable`、不 claim、不 GET。本檔不 wiring。颱風臨時休市為已知限制。
5. 帳本**先占額**：`ledger.claim(台北日)`→`CLAIMED` 才繼續；`ALREADY`→`already_claimed`；其餘／例外→`ledger_unavailable`（fail-closed）。占額即消耗，後續任何結果都不退還、不重試。
6. 恰好一次 `fetch_csv(MI5MINS_CSV_URL)`（URL 逐字單一；不重試、不轉址、不降級、不打他源）。例外／逾時＝`fetch_failed`；HTTP 非 200＝`http_rejected`。
7. 解析（記憶體；不存 hash／原文）：嚴格欄位／日期／數值驗證；失敗細分固定碼 `encoding_invalid`／`header_mismatch`／`row_invalid`／`ohlc_inconsistent`；空＝`no_data`。
   日期列依注入休市表：落在 closed 集合（已涵蓋年份）→ `row_invalid`；週末列只在 trading 集合（補班交易日）內才合法；不在 covered_years 的列不判休市（不猜），週末仍拒。
   status ok 但最新資料日早於當日台北交易日 → `as_of_behind`（rows 仍只在記憶體回傳；不補抓；顯示語意待 GPT Q41 子題，本 PR 不 wiring 顯示）。
8. `ledger.record(台北日, 固定結果碼)`（失敗忽略：額度已消耗，不補寫、不重 GET）。

⚠️ NV：CSV 實際欄名／日期格式／編碼未經實取驗證（登記頁只給網址；www.twse.com.tw 平台拒絕，不重試）。下方 `_EXPECTED_HEADER`、民國 7 碼日期是依同資料集 JSON 欄位推得的**候選**；不符一律 fail-closed（不猜）。
⛔ 本檔不輸出任何 log／print、不寫任何檔；結果只在回傳物件（記憶體）。極值門檻屬 GPT 金融裁定，不在此自定。
"""
from __future__ import annotations

import csv
import io
import math
import re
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
S_ENCODING_INVALID = "encoding_invalid"
S_HEADER_MISMATCH = "header_mismatch"
S_ROW_INVALID = "row_invalid"
S_OHLC_INCONSISTENT = "ohlc_inconsistent"
S_AS_OF_BEHIND = "as_of_behind"
S_OK = "ok"
#: 解析失敗的固定細分碼（不含遠端文字）。
INVALID_CODES = frozenset({S_ENCODING_INVALID, S_HEADER_MISMATCH, S_ROW_INVALID, S_OHLC_INCONSISTENT})
#: 帳本只准記這些固定結果碼（G1：不存 hash／值／原文）。
LEDGER_OUTCOMES = frozenset({S_FETCH_FAILED, S_HTTP_REJECTED, S_NO_DATA, S_OK, S_AS_OF_BEHIND}) | INVALID_CODES
#: 帳本範圍宣告（R1）：必須宣告為「兩案共用的全系統跨專案」才可 claim；自我宣告不是證明。
LEDGER_SCOPE_SYSTEM_WIDE = "twse_11755_system_wide_cross_project"

CLAIMED, ALREADY, UNAVAILABLE = "CLAIMED", "ALREADY", "UNAVAILABLE"

_EXPECTED_HEADER = ("日期", "開盤指數", "最高指數", "最低指數", "收盤指數")   # NV 候選


class Ledger(Protocol):
    """非公開、原子「先占額」帳本介面（真後端未定；本檔只認這個介面）。

    - `scope`（屬性）：須等於 `LEDGER_SCOPE_SYSTEM_WIDE`，否則本檔拒絕使用（`ledger_unavailable`）。
    - `claim(day_iso)`：原子占額，回 CLAIMED／ALREADY／UNAVAILABLE（其餘值與例外一律當 UNAVAILABLE）。
    - `record(day_iso, outcome)`：只記固定結果碼（`LEDGER_OUTCOMES`）；失敗不影響已消耗的額度。
    """

    scope: str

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


_NUM_RE = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?$")   # 僅 ASCII；千分位逗號只在三位分組；單一小數點；無正負號／空白／底線／科學記號


def _num(raw: str) -> float | None:
    if not _NUM_RE.fullmatch(raw):
        return None
    try:
        v = float("".join(raw.split(",")))
    except ValueError:
        return None
    return v if math.isfinite(v) and v > 0 else None


def parse_csv_in_memory(body: object, *, today: date, calendar: CalendarSets | None = None) -> tuple[str, tuple[IndexRow, ...]]:
    """bytes → (`ok`|`no_data`|細分 invalid 碼, rows)。純函式；全有或全無（任一列不合法＝整份 invalid）。

    `calendar`（注入的休市表）：日期列落在 closed（且該年已涵蓋）→ `row_invalid`；週末列只在 trading 集合（補班交易日）內合法；
    該年不在 covered_years（或未注入）→ 不判休市（不猜），週末列仍拒。
    """
    if not isinstance(body, (bytes, bytearray)):
        return S_ENCODING_INVALID, ()
    try:
        text = bytes(body).decode("utf-8-sig")
    except UnicodeDecodeError:
        return S_ENCODING_INVALID, ()
    if not text.strip():
        return S_NO_DATA, ()
    try:
        grid = [r for r in csv.reader(io.StringIO(text)) if r and any(c.strip() for c in r)]
    except csv.Error:
        return S_ENCODING_INVALID, ()
    if not grid or tuple(c.strip() for c in grid[0]) != _EXPECTED_HEADER:
        return S_HEADER_MISMATCH, ()
    if len(grid) == 1:
        return S_NO_DATA, ()
    covered = frozenset(calendar.covered_years) if calendar is not None else frozenset()
    closed = frozenset(calendar.closed) if calendar is not None else frozenset()
    trading = frozenset(calendar.trading) if calendar is not None else frozenset()
    rows: list[IndexRow] = []
    prev: date | None = None
    for r in grid[1:]:
        if len(r) != len(_EXPECTED_HEADER):
            return S_ROW_INVALID, ()
        d = _roc7_to_date(r[0].strip())
        nums = [_num(c.strip()) for c in r[1:]]
        if d is None or d > today or (prev is not None and d <= prev) or any(n is None for n in nums):
            return S_ROW_INVALID, ()
        if d.year in covered:
            if d in closed or (d.weekday() >= 5 and d not in trading):
                return S_ROW_INVALID, ()
        elif d.weekday() >= 5:
            return S_ROW_INVALID, ()
        o, h, lo, c = nums  # type: ignore[misc]
        if not (h >= lo and lo <= o <= h and lo <= c <= h):
            return S_OHLC_INCONSISTENT, ()
        rows.append(IndexRow(d, o, h, lo, c))
        prev = d
    return S_OK, tuple(rows)


def run_mi5mins_csv_once(*, now: datetime, ledger: Ledger | None, calendar: Callable[[], CalendarSets] | None,
                         fetch_csv: Callable[[str], tuple[int, bytes]] | None) -> CsvRunResult:
    """見模組 docstring。純編排：所有外部依賴由呼叫端注入；沒有任何預設後端、也沒有旗標覆寫參數（只認模組旗標）。"""
    if _switch.MI5MINS_CSV_ENABLED is not True:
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
    scope = getattr(ledger, "scope", None)
    if not (isinstance(scope, str) and scope == LEDGER_SCOPE_SYSTEM_WIDE):
        # 帳本未宣告為兩案共用的全系統範圍（缺／local／per_runner／非 str）→ 不 claim、不 GET（自我宣告不是證明，見模組 docstring）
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
    status, rows = parse_csv_in_memory(body, today=day, calendar=cal)
    if status == S_OK and rows and rows[-1].day < day:
        status = S_AS_OF_BEHIND          # 資料落後當日台北交易日：rows 仍只在記憶體回傳；不補抓、不重試
    return _finish(ledger, day_iso, status, rows)


def _finish(ledger: Ledger, day_iso: str, status: str, rows: tuple[IndexRow, ...] = ()) -> CsvRunResult:
    try:
        ledger.record(day_iso, status)
    except Exception:  # noqa: BLE001 — 額度已消耗；不補寫、不重 GET
        pass
    return CsvRunResult(status=status, taipei_day=day_iso, attempted=True,
                        as_of=rows[-1].day if rows else None, rows=rows)
