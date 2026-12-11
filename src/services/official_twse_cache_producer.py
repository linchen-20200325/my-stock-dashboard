"""src/services/official_twse_cache_producer.py — 官方 11672 FMTQIK「取得 → 存檔」的 L3 producer（P1 第一切片 S1；**第 2 個核准 caller**）。

核准脈絡與範圍
==============
- 客戶 r47：P1 官方免費真資料條件式批准；本檔只做「FMTQIK 一個端點、每台北日最多一次 GET、結果存成本地快取檔」的程式。
  **實際排程啟用、公開保存、公開 Cloud 顯示＝仍須原 Gate（逐資源 G 確證）**；本檔不接 UI2、不做排程。
- **只准**由 `scripts/update_official_twse_cache.py` 引用（`tests/test_twse_openapi_no_production_caller.py` 鎖死）；
  只准使用 L1 的 `fetch_endpoint`（**恰一個呼叫點**，非迴圈／遞迴／lambda／推導式，零關鍵字）、`ERR_REJECTED`、`ENDPOINT_FMTQIK`、`parse_fmtqik`。
  ⛔ 開高低收端點、兩端點配對、客戶 CSV、其他來源。

專案自設的保守限頻（⚠️ 官方未載明任何頻率上限；以下是**本專案自設規則**，不是官方規定，也不是「每日一次」之類的官方保證）
=================================================================================================
**跨行程防重**＝落盤的「嘗試帳本」（`official_cache_store`；每筆 `{taipei_day, attempted_at, outcome}`）。GET **之前**依序判定（先失敗者勝）：
 1. **尚未發布**：台北時間為週末，或未過 `PUBLISH_AFTER_TAIPEI_HOUR` 點 → `not_yet_published`，**不 GET、不記帳**。
    （⚠️ 平日國定假日無休市曆可判；那天會取到前一營業日資料並如實存檔，資料日以官方列為準。）
 2. **帳本讀不到／損壞** → `ledger_unreadable`，**fail closed：不 GET**（不當成空帳本）。缺檔＝尚無帳本（第一次），不算損壞。
 3. **時鐘倒退**（帳本已有晚於「現在」的台北日）→ `clock_regressed`，不 GET（避免用錯的時鐘繞過同日防重）。
 4. **同端點同台北日已有任何嘗試**（不論結果）→ `already_attempted_today`，不 GET。
    ⇒ `rejected`（403／429）、`transient`、`no_data`、`invalid_data` 一律「當日不再試、次日才可再試」；`rejected` 另以獨立狀態／退出碼呈現。
 5. `dry_run=True` → `dry_run_would_fetch`，**不 GET、不寫帳、不寫快取**。
 6. **原子認領當日**（`claim_taipei_day`，`O_CREAT|O_EXCL`）：帳本「讀→判定→寫」之間沒有鎖，兩個同時通過第 2～4 步的行程／執行緒只有一個能認領成功；
    認領失敗＝`claimed_by_other`，**不 GET**（退出碼 2，非成功）。認領的 OS 錯誤（暫存目錄不可寫等）＝`claim_failed`，不 GET（退出碼 2）。
 7. **認領成功後再讀一次帳本**（同一套第 2～4 步閘門）：第一次讀帳與認領之間，別的行程可能已完成一輪並寫帳。若此時帳本讀不到／損壞＝`ledger_unreadable`（fail closed）；
    時鐘倒退＝`clock_regressed`；同日已有任何嘗試＝`ledger_changed_after_claim`（退出碼 2，非成功）；皆**不 GET**，且因尚未 GET 而**釋放認領**。
 8. 以上都過 → **先寫帳（`in_flight`）再 GET**（write-ahead）：寫帳失敗＝不 GET（`ledger_write_failed`；因尚未 GET，釋放認領）；
    GET 途中行程崩潰，帳上已有當日嘗試，次輪不會重打。
    GET 後再附加一筆最終結果（`ok`／`rejected`／`transient`／`refused`／`no_data`／`invalid_data`／`cache_write_failed`）。
    **最終結果寫不進帳本**＝如實回報（`ledger_record_failed`，退出碼 2；即使快取已寫入也**不**回 `updated`）；`in_flight` 已在帳上、認領檔仍在，當日不會重打。

**失敗不覆寫快取**：只有「取得成功＋解析通過」才改寫快取檔；任何失敗只動帳本、保留舊快取。缺值不補 0。

快取檔配置（兩個檔；原文與中繼資料分開）
=========================================
- **原文檔** `data_cache/official/twse_fmtqik.body.json`：收到的官方回應**原樣位元組**（`bytes(fetched.body)`，不重新序列化、不轉碼、不改任何值），原子寫入。
- **中繼檔** `data_cache/official/twse_fmtqik.json`（schema `official-twse-fmtqik-cache/2`）：`schema`／`endpoint_id`／`source`／`dataset`（`data.gov.tw:dataset:11672`）／
  `url`／`fetched_at`（UTC ISO；抓取時間，**不是發布時間**）／`as_of`（解析後最後一列資料日 ISO）／`n_rows`／`body_sha256`／`body_bytes`（原文長度）／`body_file`（原文檔檔名）。
  **不含原文**。
- **寫入順序**：先原文、後中繼（中繼檔是「已就緒」的指標）。**任一寫失敗＝`cache_write_failed`（不宣稱成功）**。中繼寫失敗時，producer 盡力把原文檔還原成寫入前的狀態
  （原本有＝寫回舊位元組；原本沒有＝刪除），使舊的一對檔案維持彼此一致；`reason` 固定碼：`body_restored`／`body_restore_failed`（還原本身也失敗）。
- **不一致一律由讀取層判 invalid**（`official_twse_cache_fact_service` 重算原文 sha256 與中繼檔比對）：原文已換而中繼寫失敗（且還原也失敗）、或行程崩潰在兩次寫入之間——
  新原文配舊中繼（或反之）**不會**回 ok，而是 `sha256_mismatch`。讀取端會重算 sha256 並重新解析，任何不符判 invalid。

時鐘
====
核心 `_update` **不碰時鐘**（`now` 由薄包裝 `run_fmtqik_cache_update` 取一次；測試直接注入）。`attempted_at` 取自該 `now`，不另讀時鐘。

⚠️ 據實限制（NV）
================
- **鎖範圍（claim）**：只涵蓋**同一檔案系統／同一系統暫存目錄**（同機的行程或執行緒）。claim 檔放在系統暫存目錄（不放 `data_cache/official/`，
  否則發布 helper 會把它當成資料提交進 PR），故**跨 runner／跨機器不受保護**，跨 runner 只能依賴 workflow 的 `concurrency` 與「有開啟中資料 PR 就不取數」兩道外部檢查。
  claim 檔不自動清除（檔名含台北日，非當日的舊檔不再被讀）；暫存目錄被清空（例如重開機）時，同日認領資格會重置，此時仍有帳本擋（若帳本已記到）。
- **claim 後重讀帳本**是第二道保險，不是鎖：它擋的是「第一次讀帳之後、認領之前，別的行程已寫完帳」，以及 claim 檔遺失（暫存目錄被清、不同暫存目錄）但帳本已記的情形。
  重讀與寫入 `in_flight` 之間沒有額外的鎖（同機同日的 claim 本身只有一個持有者，擋住同機並行）；跨 runner／跨暫存目錄的並行仍只靠 workflow 層檢查。
- **兩檔寫入不是單一交易**：先原文後中繼之間若行程崩潰（或中繼寫失敗且還原也失敗），磁碟上會是「新原文＋舊中繼」；讀取層判 invalid（`sha256_mismatch`），**不會**當成 ok。
  但發布 helper 若在這種狀態下被觸發，會把這組不一致的檔案一起發佈——同樣會被讀取層判 invalid（fail loud），需要人工看（`cache_write_failed` 退出碼 2 已提示）。
- **快取已寫入但最終帳本沒記**（`ledger_record_failed`）：帳上仍有 write-ahead 的 `in_flight`，且 claim 檔存在，因此**同日再嘗試不會 GET**；
  快取檔可能已是新資料，但本輪退出碼為 2、狀態不是 `updated`，需人工看（不由程式自動補記）。
- 帳本只存在 `data_cache/official/`；在 GitHub Actions 的臨時 runner 上，帳本隨 PR 合併才進 main——**兩次 dispatch 之間若前一個資料 PR 尚未合併，
  新的 checkout 看不到前一次的帳本**（workflow 另設「有開啟中的資料 PR 就不取數」的外部檢查，但那是 workflow 層、本檔不保證）。
- 平日國定假日、官方當日延遲發布：本檔只依台北時間與帳本判斷，不依官方是否已發布。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from src.data.stock.official_cache_store import (
    BODY_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK, DATASET_FMTQIK, READ_CORRUPT, READ_OK, SCHEMA_FMTQIK_CACHE, URL_FMTQIK_RECORDED, LedgerEntry, append_ledger,
    claim_taipei_day, read_bytes_file, read_cache, read_ledger, release_taipei_day_claim, restore_bytes_atomic, write_bytes_atomic, write_cache_atomic,
)
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, parse_fmtqik
from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint

# ── 具名常數 ──────────────────────────────────────────────────────────
TAIPEI_UTC_OFFSET_HOURS = 8
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
#: 台北時間幾點之後才嘗試取當日資料（CLAUDE.md §2.3：TWSE 收盤後資料「交易日 + 17:00 後可信」；專案自設，不是官方發布時點）。
PUBLISH_AFTER_TAIPEI_HOUR = 17
#: `datetime.weekday()` ≥ 此值＝週末（週六 5、週日 6）。
FIRST_WEEKEND_WEEKDAY = 5

# ── 帳本 outcome（固定短碼）──────────────────────────────────────────
OUTCOME_IN_FLIGHT = "in_flight"
OUTCOME_OK = "ok"
OUTCOME_CACHE_WRITE_FAILED = "cache_write_failed"
OUTCOME_INVALID_DATA = "invalid_data"

# ── 結果狀態 ──────────────────────────────────────────────────────────
STATUS_UPDATED = "updated"
STATUS_NOT_YET_PUBLISHED = "not_yet_published"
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

#: 退出碼：0＝成功或刻意不動作；1＝這一輪嘗試了但沒有取得可用資料；2＝fail closed（沒有取數／寫入失敗，需人工看）。未知狀態一律 2。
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


@dataclass(frozen=True)
class ProducerResult:
    """一次 `run_fmtqik_cache_update` 的結果（不可變；不含任何遠端文字）。

    - `attempted`：本輪是否**實際發出了 GET**（through L1）。
    - `outcome`：本輪取數的最終結果碼（沒有取數＝None）；是否已寫進帳本看 `ledger_recorded`。
    - `prior_outcome`：`already_attempted_today` 時，當日最近一筆帳本的結果碼。
    - `ledger_recorded`：最終結果是否已寫進帳本（`in_flight` 標記已先寫，故即使 False，當日也不會重打）。
    """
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

    @property
    def exit_code(self) -> int:
        return EXIT_CODE_BY_STATUS.get(self.status, EXIT_FAIL_CLOSED)


def _current_utc() -> datetime:
    """唯一讀時鐘的地方（薄包裝用）；核心 `_update` 不碰時鐘。"""
    return datetime.now(timezone.utc)


def run_fmtqik_cache_update(*, now: datetime | None = None, cache_dir: object = None, fetch: object = None,
                            dry_run: bool = False, catch_up: bool = False, business_day: object = None) -> ProducerResult:
    """取得官方 FMTQIK 並存成本地快取。見模組 docstring。

    Args:
        now:       aware datetime（測試注入）；None＝讀一次系統時鐘。
        cache_dir: 快取目錄（測試注入 tmp_path）；None＝`data_cache/official/`。
        fetch:     測試注入：`fetch(endpoint_id) -> OpenApiFetch`（通常是「假 transport 包裝的 L1 呼叫」）；None＝真 L1 `fetch_endpoint`。
        dry_run:   True＝只判定、不 GET、不寫帳、不寫快取。
        business_day: 補抓模式專用的「已核營業日」判定 callable(date)->bool（呼叫端注入）；只有回 True 才補抓，None／拋例外／非 True＝不 GET。
        catch_up:  True＝補抓模式（預設 False＝行為與修前逐位相同）；Q36：非營業日（已證）才補「最近一個應發布營業日」，見 `_catch_up_plan`。
    """
    moment = _current_utc() if now is None else now
    return _update(moment, cache_dir=cache_dir, fetch=fetch, dry_run=dry_run, catch_up=catch_up, business_day=business_day)


def _stamp(moment_utc: datetime) -> str:
    return moment_utc.isoformat()


#: `_write_body_then_meta` 的固定原因碼（回傳給 `ProducerResult.reason`）。
REASON_BODY_RESTORED = "body_restored"
REASON_BODY_RESTORE_FAILED = "body_restore_failed"


def _write_body_then_meta(body: bytes, meta: dict, cache_dir: object) -> str | None:
    """先寫原文檔、後寫中繼檔。成功＝None；失敗＝固定原因碼字串（可能是空字串＝原文檔就沒寫成，舊的一對檔案原封未動）。

    - 原文檔寫失敗：原子寫入保證不動舊檔 → 回 ""（無還原動作）。
    - 中繼檔寫失敗（此時原文檔已是新的）：盡力把原文檔還原成寫入前的狀態；還原成功＝`body_restored`、還原也失敗＝`body_restore_failed`
      （此時磁碟是新原文＋舊中繼，讀取層會判 `sha256_mismatch`，不會回 ok）。
    """
    previous = read_bytes_file(BODY_FILENAME_FMTQIK, cache_dir=cache_dir)
    previous_bytes = previous.data if previous.state == READ_OK else None
    try:
        write_bytes_atomic(body, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)
    except (OSError, ValueError):
        return ""
    try:
        write_cache_atomic(meta, cache_dir=cache_dir)
    except (OSError, ValueError):
        try:
            restore_bytes_atomic(previous_bytes, BODY_FILENAME_FMTQIK, cache_dir=cache_dir)
        except (OSError, ValueError):
            return REASON_BODY_RESTORE_FAILED
        return REASON_BODY_RESTORED
    return None


def _ledger_gate(cache_dir: object, day_iso: str) -> ProducerResult | None:
    """讀一次帳本並套用閘門：損壞→`ledger_unreadable`；時鐘倒退→`clock_regressed`；同日已有嘗試→`already_attempted_today`；都沒有→None（放行）。"""
    ledger = read_ledger(cache_dir=cache_dir)
    if ledger.state == READ_CORRUPT:
        return ProducerResult(status=STATUS_LEDGER_UNREADABLE, taipei_day=day_iso, reason=ledger.reason)
    if any(e.taipei_day > day_iso for e in ledger.entries):
        return ProducerResult(status=STATUS_CLOCK_REGRESSED, taipei_day=day_iso)
    same_day = [e for e in ledger.entries if e.taipei_day == day_iso]
    if same_day:
        return ProducerResult(status=STATUS_ALREADY_ATTEMPTED, taipei_day=day_iso, prior_outcome=same_day[-1].outcome)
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
    meta = read_cache(CACHE_FILENAME_FMTQIK, cache_dir=cache_dir)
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


def _update(moment: datetime, *, cache_dir: object, fetch: object, dry_run: bool, catch_up: bool = False, business_day: object = None) -> ProducerResult:
    if not isinstance(moment, datetime) or moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    moment_utc = moment.astimezone(timezone.utc)
    taipei = moment_utc.astimezone(_TAIPEI_TZ)
    day_iso = taipei.date().isoformat()
    catch_target: str | None = None

    # 1) 尚未發布（週末／未過 17:00）：不 GET、不記帳
    #    例外（僅 catch_up=True，預設關＝與修前逐位相同）：排程被平台延遲到台北次日清晨／週末時，「執行當下的台北日」尚未發布是必然，
    #    但「最近一個應已發布的平日 17:00」之後帳本若還沒有任何嘗試，就補抓該營業日（每台北日最多一次 GET 的帳本閘門照舊）。
    if taipei.weekday() >= FIRST_WEEKEND_WEEKDAY or taipei.hour < PUBLISH_AFTER_TAIPEI_HOUR:
        if not catch_up:
            return ProducerResult(status=STATUS_NOT_YET_PUBLISHED, taipei_day=day_iso)
        why, catch_target = _catch_up_plan(business_day, taipei, cache_dir, dry_run)
        if why is not None:
            return ProducerResult(status=STATUS_NOT_YET_PUBLISHED, taipei_day=day_iso, reason=why)

    # 2～4) 帳本閘門：讀不到／損壞（fail closed）、時鐘倒退、同日已有嘗試 → 不打
    blocked = _ledger_gate(cache_dir, day_iso)
    if blocked is not None:
        return blocked
    # 5) dry run：只判定
    if dry_run:
        return ProducerResult(status=STATUS_DRY_RUN, taipei_day=day_iso)

    # 6) 原子認領當日（帳本檢查與 write-ahead 之間沒有鎖；認領失敗＝別人正在／已經取數，不 GET）
    try:
        claimed = claim_taipei_day(day_iso, cache_dir=cache_dir)
    except (OSError, ValueError):
        return ProducerResult(status=STATUS_CLAIM_FAILED, taipei_day=day_iso)
    if not claimed:
        return ProducerResult(status=STATUS_CLAIMED_BY_OTHER, taipei_day=day_iso)
    # 6b) 認領成功後**再讀一次帳本**（同一套閘門；損壞照樣 fail closed）：認領之前的那次讀取與認領之間，別的行程可能已完成一整輪並寫帳
    #     （例如它在我們讀帳本之前就已認領並寫完、之後才輪到我們認領——日期檔不會被釋放，但帳本是它留下的證據）。尚未 GET，故釋放認領。
    changed = _ledger_gate(cache_dir, day_iso)
    if changed is not None:
        release_taipei_day_claim(day_iso, cache_dir=cache_dir)
        if changed.status == STATUS_ALREADY_ATTEMPTED:
            return ProducerResult(status=STATUS_LEDGER_CHANGED_AFTER_CLAIM, taipei_day=day_iso, prior_outcome=changed.prior_outcome)
        return changed

    # 7) write-ahead：先記「在途」再 GET；寫不進帳本＝不 GET（尚未 GET，故釋放認領）
    attempted_at = _stamp(moment_utc)
    try:
        append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=OUTCOME_IN_FLIGHT), cache_dir=cache_dir)
    except (OSError, ValueError):
        release_taipei_day_claim(day_iso, cache_dir=cache_dir)
        return ProducerResult(status=STATUS_LEDGER_WRITE_FAILED, taipei_day=day_iso)

    fetched = fetch(ENDPOINT_FMTQIK) if fetch is not None else fetch_endpoint(ENDPOINT_FMTQIK)

    def _record(outcome: str) -> bool:
        try:
            append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=outcome), cache_dir=cache_dir)
        except (OSError, ValueError):
            return False
        return True

    if fetched.ok is not True:
        code = fetched.error_code
        status = STATUS_REJECTED if code == ERR_REJECTED else STATUS_FETCH_FAILED
        return ProducerResult(status=status, taipei_day=day_iso, attempted=True, outcome=code, ledger_recorded=_record(code))

    try:
        result = parse_fmtqik(fetched.body, today=taipei.date(), fetched_at=fetched.fetched_at)
    except ValueError:                                       # 契約被破壞（fetched_at 非 aware 等）：視為無效，不寫快取
        return ProducerResult(status=STATUS_INVALID_DATA, taipei_day=day_iso, attempted=True, outcome=OUTCOME_INVALID_DATA,
                              ledger_recorded=_record(OUTCOME_INVALID_DATA))
    if result.error_code is not None:                        # no_data／invalid_data：只動帳本，不覆寫舊快取
        status = _STATUS_BY_PARSE_OUTCOME.get(result.error_code, STATUS_INVALID_DATA)
        return ProducerResult(status=status, taipei_day=day_iso, attempted=True, outcome=result.error_code,
                              ledger_recorded=_record(result.error_code))

    body = bytes(fetched.body)
    meta = {
        "schema": SCHEMA_FMTQIK_CACHE,
        "endpoint_id": result.endpoint_id,
        "source": result.source,
        "dataset": DATASET_FMTQIK,
        "url": URL_FMTQIK_RECORDED,
        "fetched_at": result.fetched_at.isoformat(),
        "as_of": result.as_of.isoformat(),
        "n_rows": result.n_rows_received,
        "body_sha256": hashlib.sha256(body).hexdigest(),
        "body_bytes": len(body),
        "body_file": BODY_FILENAME_FMTQIK,
    }
    write_failed = _write_body_then_meta(body, meta, cache_dir)
    if write_failed is not None:
        return ProducerResult(status=STATUS_CACHE_WRITE_FAILED, taipei_day=day_iso, attempted=True,
                              outcome=OUTCOME_CACHE_WRITE_FAILED, ledger_recorded=_record(OUTCOME_CACHE_WRITE_FAILED),
                              reason=write_failed or None)
    recorded = _record(OUTCOME_OK)
    # 快取已寫入、但最終結果沒進帳本＝不得回報成功（帳上仍有 in_flight、claim 檔仍在，同日不會重打；需人工看）
    status = STATUS_UPDATED if recorded else STATUS_LEDGER_RECORD_FAILED
    return ProducerResult(status=status, taipei_day=day_iso, attempted=True, outcome=OUTCOME_OK, wrote_cache=True,
                          ledger_recorded=recorded, as_of=meta["as_of"], n_rows=result.n_rows_received,
                          reason=_stale_reason(catch_target, meta["as_of"]))
