"""src/services/official_twse_mi5mins_cache_producer.py — 官方 11755 加權指數歷史資料「取得 → 存檔」的 L3 producer（STK-TWSE-OPENAPI-AUTO PR1；**第 3 個核准 caller**）。

定位
====
FMTQIK 那支 producer 的**同層姊妹檔**（sibling）：同一套保守限頻、同一套 write-ahead 帳本與原子認領，只是端點、檔案與認領範圍各自獨立。
那支 producer 本身**一字未動**（它的 AST 形狀鎖照舊）；本檔是另一個檔、有自己的形狀鎖（`tests/test_twse_openapi_no_production_caller.py::check_producer2_shape`）。
**只准**由 `scripts/update_official_twse_cache.py` 引用（同一份測試鎖死）；只准使用 L1 的 `fetch_endpoint`（**恰一個呼叫點**，非迴圈／遞迴／lambda／推導式，零關鍵字）、
`ERR_REJECTED`、`ENDPOINT_MI_5MINS_HIST`、`parse_mi_5mins_hist`。

授權脈絡（原文見 `docs/DECISIONS.md` DEC-231；本檔不改寫、不擴大）
==================================================================
客戶本人就證交所 OpenAPI 的 11672／11755 兩端點直接授權自動取得；範圍＝新開一支「每日一次」的窄排程，只存 `data_cache/official/`。
⚠️ 11755 的**發布**另設 fail-closed 條件（AI2 裁量）：`NOTICE.md` 內沒有「已驗證的 11755 官方資料集名稱／提供機關／授權條款」條目時，
本檔**不取數、不記帳、不認領、不寫 `data_cache/official/` 任何檔**，只回 `notice_unverified`（退出碼 2）；11672 不受影響。

專案自設的保守限頻（⚠️ 官方未載明任何頻率上限；以下是**本專案自設規則**，不是官方規定）
=================================================================================
與 FMTQIK 同一套順序，**每個端點各自一本帳本、各自一個認領範圍**（所以同台北日兩端點「各自 ≤1 次」且互不相擋）。GET **之前**依序判定（先失敗者勝）：
 1. 尚未發布（台北週末／未過 `PUBLISH_AFTER_TAIPEI_HOUR` 點）→ `not_yet_published`，不 GET、不記帳。
 2. **顯名條目未就位**（`NOTICE.md` 缺檔／讀不到／沒有完整的 11755 條目）→ `notice_unverified`，不 GET、不記帳、不認領（fail closed）。
 3. 帳本讀不到／損壞 → `ledger_unreadable`（不 GET）；時鐘倒退 → `clock_regressed`；同台北日已有任何嘗試 → `already_attempted_today`。
 4. `dry_run` → `dry_run_would_fetch`，不 GET、不寫帳、不寫檔。
 5. 原子認領當日（範圍＝本端點）→ 失敗不 GET；認領後再讀一次帳本；write-ahead 先記 `in_flight` 再 GET（單次、不重試、不 sleep）。
**失敗不覆寫快取**：只有「取得成功＋嚴格解析通過」才改寫最新檔；任何失敗只動帳本。缺值不補 0。

檔案（皆在 `data_cache/official/`；原文與中繼分開，與 FMTQIK 同格式）
=====================================================================
- 最新原文 `twse_mi5mins.body.json`（官方回應**原樣位元組**）、最新中繼 `twse_mi5mins.json`（schema `official-twse-mi5mins-cache/1`，不含原文）、帳本 `twse_mi5mins.attempts.json`。
- **日快照（F，append-only、write-once）**：`twse_<端點>.snapshot.<資料日 as_of>.body.json`＝通過解析的原文原樣位元組；檔名日期是**資料日 `as_of`**（解析後最後一列資料日），
  **不是取數日**（B1 設計 c7434291201：`<as_of>.body.json`、「存在即跳過（冪等）、永不覆寫、缺日不補」；c7447813189 只把路徑改成平放、鍵未改）。
  → 台股休市的平日取數日 ≠ `as_of`，同一份原文不會以不同日期重複寫入；既有日檔不得覆寫（`write_bytes_once`，第一次看到該資料日的原文＝PIT 的 first-seen），
  平放日期入檔名、不開子目錄；延遲／缺日不補、不外推（沒取到那個資料日就沒有那個檔）。FMTQIK 的日快照由 `snapshot_fmtqik_day` 在 CLI 取數成功後補寫（不動 FMTQIK producer）。

時鐘：核心 `_update` 不碰時鐘（`now` 由薄包裝取一次）。
⚠️ 據實限制：claim 只涵蓋同機同暫存目錄；跨 runner 只靠 workflow 的 `concurrency` 與「有開啟中資料 PR 就不取數」；兩檔寫入不是單一交易（讀取層以 sha256 比對判 invalid）；
11755 官方頁自述為「最新月份之逐日資料」，實際窗口列數 NV。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from shared.official_twse_cache_constants import TAIPEI_TZ
from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, READ_CORRUPT, READ_OK, LedgerEntry, append_ledger, claim_taipei_day, read_bytes_file, read_cache,
    read_ledger, read_notice_text, release_taipei_day_claim, restore_bytes_atomic, write_bytes_atomic, write_bytes_once, write_cache_atomic,
)
from src.data.stock.twse_market_day import ENDPOINT_MI_5MINS_HIST, parse_mi_5mins_hist
from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint

# ── 檔案／格式常數（11755 專屬；只放在本檔）────────────────────────────────
CACHE_FILENAME_MI5MINS = "twse_mi5mins.json"
BODY_FILENAME_MI5MINS = "twse_mi5mins.body.json"
LEDGER_FILENAME_MI5MINS = "twse_mi5mins.attempts.json"
SCHEMA_MI5MINS_CACHE = "official-twse-mi5mins-cache/1"
DATASET_MI5MINS = "data.gov.tw:dataset:11755"
#: 快取中繼檔 `url` 欄的紀錄字串（溯源用）。實際取數 URL 的 SSOT 在 L1 client 的固定允許清單；兩者相等由測試釘住（本檔不 import client 的 URL 常數）。
URL_MI5MINS_RECORDED = "https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST"
#: claim 的端點範圍（與 FMTQIK 的預設範圍不同，同日互不相擋）。
CLAIM_ENDPOINT_MI5MINS = "mi5mins"

# ── 日快照 ─────────────────────────────────────────────────────────────
SNAPSHOT_STEM_FMTQIK = "fmtqik"
SNAPSHOT_STEM_MI5MINS = "mi5mins"
_SNAPSHOT_STEMS = (SNAPSHOT_STEM_FMTQIK, SNAPSHOT_STEM_MI5MINS)
SNAPSHOT_CREATED = "created"
SNAPSHOT_EXISTS = "exists"                      # 該日檔已存在：不覆寫、不改動
SNAPSHOT_FAILED = "failed"                      # 寫入失敗（OS 錯誤）：如實回報
SNAPSHOT_SOURCE_INVALID = "source_invalid"      # FMTQIK 最新檔讀不到／與中繼的 sha 不符：不寫日檔（fail closed）

# ── 顯名條目 fail-closed 條件（11755 專屬）────────────────────────────────
NOTICE_HEADING_MARKER = "11755"
NOTICE_SECTION_REQUIRED = (
    "11755「發行量加權股價指數歷史資料」",
    "https://data.gov.tw/dataset/11755",
    "金融監督管理委員會證券期貨局",
    "依政府資料開放授權條款第1版釋出",
    "https://data.gov.tw/license",
)

# ── 時間／帳本 ───────────────────────────────────────────────────────────
#: 與 FMTQIK 同值（專案自設；等值由測試釘住，不漂移）。
PUBLISH_AFTER_TAIPEI_HOUR = 17
FIRST_WEEKEND_WEEKDAY = 5
OUTCOME_IN_FLIGHT = "in_flight"
OUTCOME_OK = "ok"
OUTCOME_CACHE_WRITE_FAILED = "cache_write_failed"
OUTCOME_INVALID_DATA = "invalid_data"

STATUS_UPDATED = "updated"
STATUS_NOT_YET_PUBLISHED = "not_yet_published"
STATUS_NOTICE_UNVERIFIED = "notice_unverified"
STATUS_ALREADY_ATTEMPTED = "already_attempted_today"
STATUS_DRY_RUN = "dry_run_would_fetch"
STATUS_LEDGER_UNREADABLE = "ledger_unreadable"
STATUS_CLOCK_REGRESSED = "clock_regressed"
STATUS_LEDGER_WRITE_FAILED = "ledger_write_failed"
STATUS_FETCH_FAILED = "fetch_failed"
STATUS_REJECTED = "rejected"
STATUS_NO_DATA = "no_data"
STATUS_INVALID_DATA = "invalid_data"
STATUS_CACHE_WRITE_FAILED = "cache_write_failed"
STATUS_CLAIMED_BY_OTHER = "claimed_by_other"
STATUS_CLAIM_FAILED = "claim_failed"
STATUS_LEDGER_CHANGED_AFTER_CLAIM = "ledger_changed_after_claim"
STATUS_LEDGER_RECORD_FAILED = "ledger_record_failed"

#: 退出碼（與 FMTQIK 同義）：0＝成功或刻意不動作；1＝這一輪嘗試了但沒有取得可用資料；2＝fail closed（沒取數／寫入失敗，需人工看）。未知狀態一律 2。
EXIT_OK = 0
EXIT_ATTEMPT_FAILED = 1
EXIT_FAIL_CLOSED = 2
EXIT_CODE_BY_STATUS: dict[str, int] = {
    STATUS_UPDATED: EXIT_OK,
    STATUS_NOT_YET_PUBLISHED: EXIT_OK,
    STATUS_ALREADY_ATTEMPTED: EXIT_OK,
    STATUS_DRY_RUN: EXIT_OK,
    STATUS_FETCH_FAILED: EXIT_ATTEMPT_FAILED,
    STATUS_REJECTED: EXIT_ATTEMPT_FAILED,
    STATUS_NO_DATA: EXIT_ATTEMPT_FAILED,
    STATUS_INVALID_DATA: EXIT_ATTEMPT_FAILED,
    STATUS_NOTICE_UNVERIFIED: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_UNREADABLE: EXIT_FAIL_CLOSED,
    STATUS_CLOCK_REGRESSED: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_WRITE_FAILED: EXIT_FAIL_CLOSED,
    STATUS_CACHE_WRITE_FAILED: EXIT_FAIL_CLOSED,
    STATUS_CLAIMED_BY_OTHER: EXIT_FAIL_CLOSED,
    STATUS_CLAIM_FAILED: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_CHANGED_AFTER_CLAIM: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_RECORD_FAILED: EXIT_FAIL_CLOSED,
}
_STATUS_BY_PARSE_OUTCOME = {"no_data": STATUS_NO_DATA, "invalid_data": STATUS_INVALID_DATA}

REASON_BODY_RESTORED = "body_restored"
REASON_BODY_RESTORE_FAILED = "body_restore_failed"
REASON_SNAPSHOT_WRITE_FAILED = "snapshot_write_failed"


@dataclass(frozen=True)
class Mi5minsResult:
    """一次 `run_mi5mins_cache_update` 的結果（不可變；不含任何遠端文字）。欄位語意同 FMTQIK 的結果，另加 `snapshot`（日快照結果碼；沒寫＝None）。"""
    status: str
    taipei_day: str | None = None
    attempted: bool = False
    outcome: str | None = None
    wrote_cache: bool = False
    ledger_recorded: bool = False
    as_of: str | None = None
    n_rows: int | None = None
    prior_outcome: str | None = None
    reason: str | None = None
    snapshot: str | None = None

    @property
    def exit_code(self) -> int:
        return EXIT_CODE_BY_STATUS.get(self.status, EXIT_FAIL_CLOSED)


def _current_utc() -> datetime:
    """唯一讀時鐘的地方（薄包裝用）；核心 `_update` 不碰時鐘。"""
    return datetime.now(timezone.utc)


def snapshot_filename(stem: str, as_of: str) -> str:
    """日快照檔名（平放、**資料日 `as_of`** 入檔名）：`twse_<stem>.snapshot.<YYYY-MM-DD>.body.json`。stem 不在白名單或日期格式不符＝ValueError。"""
    if stem not in _SNAPSHOT_STEMS:
        raise ValueError("unknown snapshot stem")
    if not (isinstance(as_of, str) and len(as_of) == 10 and as_of[4] == "-" and as_of[7] == "-"
            and as_of[:4].isascii() and as_of[:4].isdigit() and as_of[5:7].isdigit() and as_of[8:].isdigit()):
        raise ValueError("as_of must be an ISO date string")
    return f"twse_{stem}.snapshot.{as_of}.body.json"


def notice_attests_11755(notice_text: object) -> bool:
    """純函式：`NOTICE.md` 內是否有完整的 11755 顯名條目。

    條件（缺任一即 False，fail closed）：全文恰有**一個**標題行（`## ` 開頭）含 `11755`；該標題到下一個 `## ` 標題之間（該節）逐字含
    `NOTICE_SECTION_REQUIRED` 的每一項（資料集編號與名稱、資料集頁面網址、提供機關、授權條款名稱與版本、授權網址）。非字串＝False。
    只核對「條目在不在」，不判斷內容是否正確（正確性由 `tests/test_official_twse_notice.py` 的語意檢查守住）。"""
    if not isinstance(notice_text, str):
        return False
    lines = notice_text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith("## ") and NOTICE_HEADING_MARKER in line]
    if len(heads) != 1:
        return False
    start = heads[0] + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = "\n".join(lines[start:end])
    return all(item in section for item in NOTICE_SECTION_REQUIRED)


def run_mi5mins_cache_update(*, now: datetime | None = None, cache_dir: object = None, fetch: object = None,
                             dry_run: bool = False, notice_text: object = None, catch_up: bool = False, business_day: object = None) -> Mi5minsResult:
    """取得官方 11755 並存成本地快取與日快照。見模組 docstring。

    Args:
        now:         aware datetime（測試注入）；None＝讀一次系統時鐘。
        cache_dir:   快取目錄（測試注入 tmp_path）；None＝`data_cache/official/`。
        fetch:       測試注入：`fetch(endpoint_id) -> OpenApiFetch`；None＝真 L1 `fetch_endpoint`。
        dry_run:     True＝只判定、不 GET、不寫帳、不寫檔。
        notice_text: 測試注入的 NOTICE 全文；None＝讀 `<cache_dir>/NOTICE.md`（讀不到＝fail closed）。
        business_day: 補抓模式專用的「已核營業日」判定 callable(date)->bool（呼叫端注入）；只有回 True 才補抓，None／拋例外／非 True＝不 GET。
        catch_up:    True＝補抓模式（預設 False＝行為與修前逐位相同）；Q36：非營業日（已證）才補「最近一個應發布營業日」，見 `_catch_up_plan`。
    """
    moment = _current_utc() if now is None else now
    return _update(moment, cache_dir=cache_dir, fetch=fetch, dry_run=dry_run, notice_text=notice_text, catch_up=catch_up, business_day=business_day)


def _stamp(moment_utc: datetime) -> str:
    return moment_utc.isoformat()


def _write_body_then_meta(body: bytes, meta: dict, cache_dir: object) -> str | None:
    """先寫原文檔、後寫中繼檔。成功＝None；失敗＝固定原因碼字串（可能是空字串＝原文檔就沒寫成，舊的一對檔案原封未動）。語意同 FMTQIK。"""
    previous = read_bytes_file(BODY_FILENAME_MI5MINS, cache_dir=cache_dir)
    previous_bytes = previous.data if previous.state == READ_OK else None
    try:
        write_bytes_atomic(body, BODY_FILENAME_MI5MINS, cache_dir=cache_dir)
    except (OSError, ValueError):
        return ""
    try:
        write_cache_atomic(meta, CACHE_FILENAME_MI5MINS, cache_dir=cache_dir)
    except (OSError, ValueError):
        try:
            restore_bytes_atomic(previous_bytes, BODY_FILENAME_MI5MINS, cache_dir=cache_dir)
        except (OSError, ValueError):
            return REASON_BODY_RESTORE_FAILED
        return REASON_BODY_RESTORED
    return None


def _write_day_snapshot(stem: str, as_of: str, body: bytes, cache_dir: object) -> str:
    """日快照（write-once；檔名＝資料日 `as_of`）。→ `SNAPSHOT_CREATED`／`SNAPSHOT_EXISTS`／`SNAPSHOT_FAILED`。永不覆寫既有日檔。"""
    try:
        created = write_bytes_once(body, snapshot_filename(stem, as_of), cache_dir=cache_dir)
    except (OSError, ValueError):
        return SNAPSHOT_FAILED
    return SNAPSHOT_CREATED if created else SNAPSHOT_EXISTS


def snapshot_fmtqik_day(as_of: str, *, cache_dir: object = None) -> str:
    """把 FMTQIK 的**最新原文檔**補寫成「資料日 `as_of`」的日快照（write-once）。只在 CLI 確認「本輪 FMTQIK 取數並寫檔成功」後呼叫，`as_of` 取自該輪結果。

    先驗：最新原文檔讀得到、最新中繼檔讀得到且 `body_sha256` 與原文重算相符、**中繼檔的 `as_of` 與傳入的 `as_of` 相同**；不符（含缺檔）→ `SNAPSHOT_SOURCE_INVALID`，
    **不寫**（fail closed；不把可能是舊日的檔當成這個資料日的快照）。日檔已存在 → `SNAPSHOT_EXISTS`（不覆寫；休市平日取數日≠as_of 也走這條）。寫入失敗 → `SNAPSHOT_FAILED`。"""
    try:
        name = snapshot_filename(SNAPSHOT_STEM_FMTQIK, as_of)
    except ValueError:
        return SNAPSHOT_SOURCE_INVALID
    body = read_bytes_file(BODY_FILENAME_FMTQIK, cache_dir=cache_dir)
    meta = read_cache(CACHE_FILENAME_FMTQIK, cache_dir=cache_dir)
    if body.state != READ_OK or meta.state != READ_OK or not isinstance(body.data, bytes) or meta.data is None:
        return SNAPSHOT_SOURCE_INVALID
    if meta.data.get("body_sha256") != hashlib.sha256(body.data).hexdigest() or meta.data.get("as_of") != as_of:
        return SNAPSHOT_SOURCE_INVALID
    try:
        created = write_bytes_once(body.data, name, cache_dir=cache_dir)
    except (OSError, ValueError):
        return SNAPSHOT_FAILED
    return SNAPSHOT_CREATED if created else SNAPSHOT_EXISTS


def _ledger_gate(cache_dir: object, day_iso: str) -> Mi5minsResult | None:
    """讀一次帳本並套用閘門：損壞→`ledger_unreadable`；時鐘倒退→`clock_regressed`；同日已有嘗試→`already_attempted_today`；都沒有→None（放行）。"""
    ledger = read_ledger(LEDGER_FILENAME_MI5MINS, cache_dir=cache_dir)
    if ledger.state == READ_CORRUPT:
        return Mi5minsResult(status=STATUS_LEDGER_UNREADABLE, taipei_day=day_iso, reason=ledger.reason)
    if any(e.taipei_day > day_iso for e in ledger.entries):
        return Mi5minsResult(status=STATUS_CLOCK_REGRESSED, taipei_day=day_iso)
    same_day = [e for e in ledger.entries if e.taipei_day == day_iso]
    if same_day:
        return Mi5minsResult(status=STATUS_ALREADY_ATTEMPTED, taipei_day=day_iso, prior_outcome=same_day[-1].outcome)
    return None


REASON_CALENDAR_UNVERIFIED = "calendar_unverified"
REASON_BUSINESS_DAY_PENDING = "business_day_pending"
REASON_ALREADY_OBTAINED = "already_obtained"
REASON_CACHE_UNVERIFIED = "cache_unverified"
REASON_STALE_DATA_DAY = "stale_data_day"
_CATCH_UP_LOOKBACK_DAYS = 10


def _proven(business_day: object, day: date) -> bool | None:
    """呼叫端注入的「已核營業日」判定：回 True／False；未注入、拋例外、回傳非 bool → None（未核實，fail closed）。"""
    if not callable(business_day):
        return None
    try:
        ok = business_day(day)
    except Exception:  # noqa: BLE001 — 任何判定失敗一律視為未核實
        return None
    return ok if isinstance(ok, bool) else None


def _catch_up_plan(business_day: object, taipei: datetime, cache_dir: object, dry_run: bool) -> tuple[str | None, str | None]:
    """補抓模式（Q36）：非營業日（週末／休市）才可能補抓「最近一個應發布營業日」。→ (不取的原因碼 | None, 目標資料日 ISO | None)。
    1) dry-run／未注入判定＝`calendar_unverified`（dry-run 不呼叫判定＝零網路）；
    2) 今日須**已證非營業日**；今日是營業日（含 17:00 前早晨）＝`business_day_pending`：不 GET、不補昨日、不記帳，保留當日額度給 17:00 後的正常發布；
       今日無法證明＝`calendar_unverified`；
    3) 往前（至多 `_CATCH_UP_LOOKBACK_DAYS` 天）找第一個已證營業日當目標；途中任何一天無法證明＝`calendar_unverified`；
    4) 「已取得」＝本端點快取中繼檔的資料日 `as_of` ≥ 目標日（與「嘗試帳本」分開；失敗從不寫快取，故失敗不會冒充已取得）→ `already_obtained`；
       快取壞掉／資料日無法解析＝`cache_unverified`（不猜、不取）。"""
    if bool(dry_run):                                    # dry-run 零網路：不呼叫營業日判定
        return REASON_CALENDAR_UNVERIFIED, None
    today = taipei.date()
    ok_today = _proven(business_day, today)
    if ok_today is None:
        return REASON_CALENDAR_UNVERIFIED, None
    if ok_today:
        return REASON_BUSINESS_DAY_PENDING, None
    target = None
    for i in range(1, _CATCH_UP_LOOKBACK_DAYS + 1):
        d = today - timedelta(days=i)
        ok = _proven(business_day, d)
        if ok is None:
            return REASON_CALENDAR_UNVERIFIED, None
        if ok:
            target = d
            break
    if target is None:
        return REASON_CALENDAR_UNVERIFIED, None
    meta = read_cache(CACHE_FILENAME_MI5MINS, cache_dir=cache_dir)
    if meta.state == READ_CORRUPT:
        return REASON_CACHE_UNVERIFIED, None
    if meta.state == READ_OK:
        raw = meta.data.get("as_of") if isinstance(meta.data, dict) else None
        try:
            have = date.fromisoformat(raw) if isinstance(raw, str) else None
        except ValueError:
            have = None
        if have is None:
            return REASON_CACHE_UNVERIFIED, None
        if have >= target:
            return REASON_ALREADY_OBTAINED, None
    return None, target.isoformat()


def _stale_reason(catch_target: str | None, as_of_iso: str) -> str | None:
    """補抓取回的資料日仍早於目標日（舊值）＝揭露 `stale_data_day`；該次 GET 照算一次，不冒充已取得、不靜默再發。"""
    return REASON_STALE_DATA_DAY if catch_target is not None and as_of_iso < catch_target else None


def _update(moment: datetime, *, cache_dir: object, fetch: object, dry_run: bool, notice_text: object, catch_up: bool = False, business_day: object = None) -> Mi5minsResult:
    if not isinstance(moment, datetime) or moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    moment_utc = moment.astimezone(timezone.utc)
    taipei = moment_utc.astimezone(TAIPEI_TZ)
    day_iso = taipei.date().isoformat()
    catch_target: str | None = None

    # 1) 尚未發布（週末／未過 17:00）：不 GET、不記帳
    #    例外（僅 catch_up=True，預設關＝與修前逐位相同）：同 FMTQIK 端點 producer 第 1 步；以本端點的帳本判定。
    if taipei.weekday() >= FIRST_WEEKEND_WEEKDAY or taipei.hour < PUBLISH_AFTER_TAIPEI_HOUR:
        if not catch_up:
            return Mi5minsResult(status=STATUS_NOT_YET_PUBLISHED, taipei_day=day_iso)
        why, catch_target = _catch_up_plan(business_day, taipei, cache_dir, dry_run)
        if why is not None:
            return Mi5minsResult(status=STATUS_NOT_YET_PUBLISHED, taipei_day=day_iso, reason=why)

    # 2) 顯名條目 fail closed：沒有完整的 11755 條目＝不取數、不記帳、不認領、不寫任何檔
    notice = read_notice_text(cache_dir=cache_dir) if notice_text is None else notice_text
    if not notice_attests_11755(notice):
        return Mi5minsResult(status=STATUS_NOTICE_UNVERIFIED, taipei_day=day_iso)

    # 3) 帳本閘門
    blocked = _ledger_gate(cache_dir, day_iso)
    if blocked is not None:
        return blocked
    # 4) dry run：只判定
    if dry_run:
        return Mi5minsResult(status=STATUS_DRY_RUN, taipei_day=day_iso)

    # 5) 原子認領當日（本端點範圍）；認領後再讀一次帳本
    try:
        claimed = claim_taipei_day(day_iso, cache_dir=cache_dir, endpoint=CLAIM_ENDPOINT_MI5MINS)
    except (OSError, ValueError):
        return Mi5minsResult(status=STATUS_CLAIM_FAILED, taipei_day=day_iso)
    if not claimed:
        return Mi5minsResult(status=STATUS_CLAIMED_BY_OTHER, taipei_day=day_iso)
    changed = _ledger_gate(cache_dir, day_iso)
    if changed is not None:
        release_taipei_day_claim(day_iso, cache_dir=cache_dir, endpoint=CLAIM_ENDPOINT_MI5MINS)
        if changed.status == STATUS_ALREADY_ATTEMPTED:
            return Mi5minsResult(status=STATUS_LEDGER_CHANGED_AFTER_CLAIM, taipei_day=day_iso, prior_outcome=changed.prior_outcome)
        return changed

    # 6) write-ahead：先記「在途」再 GET；寫不進帳本＝不 GET（尚未 GET，故釋放認領）
    attempted_at = _stamp(moment_utc)
    try:
        append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=OUTCOME_IN_FLIGHT), LEDGER_FILENAME_MI5MINS, cache_dir=cache_dir)
    except (OSError, ValueError):
        release_taipei_day_claim(day_iso, cache_dir=cache_dir, endpoint=CLAIM_ENDPOINT_MI5MINS)
        return Mi5minsResult(status=STATUS_LEDGER_WRITE_FAILED, taipei_day=day_iso)

    fetched = fetch(ENDPOINT_MI_5MINS_HIST) if fetch is not None else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)

    def _record(outcome: str) -> bool:
        try:
            append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=outcome), LEDGER_FILENAME_MI5MINS, cache_dir=cache_dir)
        except (OSError, ValueError):
            return False
        return True

    if fetched.ok is not True:
        code = fetched.error_code
        status = STATUS_REJECTED if code == ERR_REJECTED else STATUS_FETCH_FAILED
        return Mi5minsResult(status=status, taipei_day=day_iso, attempted=True, outcome=code, ledger_recorded=_record(code))

    try:
        result = parse_mi_5mins_hist(fetched.body, today=taipei.date(), fetched_at=fetched.fetched_at)
    except ValueError:                                       # 契約被破壞（fetched_at 非 aware 等）：視為無效，不寫快取
        return Mi5minsResult(status=STATUS_INVALID_DATA, taipei_day=day_iso, attempted=True, outcome=OUTCOME_INVALID_DATA,
                             ledger_recorded=_record(OUTCOME_INVALID_DATA))
    if result.error_code is not None:                        # no_data／invalid_data：只動帳本，不覆寫舊快取、不寫日快照（缺值就是缺值）
        status = _STATUS_BY_PARSE_OUTCOME.get(result.error_code, STATUS_INVALID_DATA)
        return Mi5minsResult(status=status, taipei_day=day_iso, attempted=True, outcome=result.error_code,
                             ledger_recorded=_record(result.error_code))

    body = bytes(fetched.body)
    meta = {
        "schema": SCHEMA_MI5MINS_CACHE,
        "endpoint_id": result.endpoint_id,
        "source": result.source,
        "dataset": DATASET_MI5MINS,
        "url": URL_MI5MINS_RECORDED,
        "fetched_at": result.fetched_at.isoformat(),
        "as_of": result.as_of.isoformat(),
        "n_rows": result.n_rows_received,
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "body_bytes": len(body),
        "body_file": BODY_FILENAME_MI5MINS,
    }
    write_failed = _write_body_then_meta(body, meta, cache_dir)
    if write_failed is not None:
        return Mi5minsResult(status=STATUS_CACHE_WRITE_FAILED, taipei_day=day_iso, attempted=True, outcome=OUTCOME_CACHE_WRITE_FAILED,
                             ledger_recorded=_record(OUTCOME_CACHE_WRITE_FAILED), reason=write_failed or None)
    snapshot = _write_day_snapshot(SNAPSHOT_STEM_MI5MINS, meta["as_of"], body, cache_dir)
    if snapshot == SNAPSHOT_FAILED:                          # 日快照寫不進去＝不宣稱成功（最新檔可能已更新；需人工看）
        return Mi5minsResult(status=STATUS_CACHE_WRITE_FAILED, taipei_day=day_iso, attempted=True, outcome=OUTCOME_CACHE_WRITE_FAILED,
                             wrote_cache=True, ledger_recorded=_record(OUTCOME_CACHE_WRITE_FAILED), reason=REASON_SNAPSHOT_WRITE_FAILED,
                             snapshot=snapshot)
    recorded = _record(OUTCOME_OK)
    status = STATUS_UPDATED if recorded else STATUS_LEDGER_RECORD_FAILED
    return Mi5minsResult(status=status, taipei_day=day_iso, attempted=True, outcome=OUTCOME_OK, wrote_cache=True, ledger_recorded=recorded,
                         as_of=meta["as_of"], n_rows=result.n_rows_received, snapshot=snapshot,
                         reason=_stale_reason(catch_target, meta["as_of"]))
