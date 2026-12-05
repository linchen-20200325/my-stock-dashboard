"""src/services/official_pmi_cache_producer.py — 6100 PMI「收到位元組 → 驗證 → 存檔」的 L3 producer（**不含任何 HTTP**；不含 CLI／workflow）。

範圍（一句話）：`ingest(...)` 收一份 CSV 位元組與它的來源描述，解析驗證通過才寫進 `data_cache/official_pmi/`；
位元組從哪來（人工下載、日後可能的自動取得）由呼叫端決定——**取得（transport）只是注入點**，本檔不含任何 HTTP client、不連網。

兩種入口（互斥；同時給或都不給＝`ValueError`）
============================================
- **人工提供**：`ingest(body, source_description, ...)`。不受「每日一次」限制，但**每次嘗試都記帳本**（`manual_*`），並以 `body_sha256` 做冪等。
- **transport 取得**：`ingest(transport=callable, ...)`。`transport()` 無參數，回傳 `(bytes, source_description)`，失敗以 raise 或回 `None` 表示。
  受專案自設的保守限頻約束（⚠️ 是本專案自設規則，**不是官方規定**）：**每台北日最多呼叫 transport 1 次**（帳本 `fetch_*` 記錄）、write-ahead（先記 `fetch_in_flight` 再呼叫）、
  原子 claim（`official_pmi_store.claim_day`，資料集專屬）、claim 後**重讀一次帳本**。測試只用假 callable；**沒有任何真 transport 存在於本 repo**。

流程（先失敗者勝）
==================
1. 驗輸入（`now` 必須 aware；來源描述必須合格；人工模式的 `body` 必須是 bytes）。
2. 帳本閘門：讀不到／損壞 → `ledger_unreadable`（fail closed，不處理、不寫任何東西）；時鐘倒退（帳本已有晚於「現在」的台北日）→ `clock_regressed`；
   人工模式：當日帳本已滿 `MANUAL_DAILY_ENTRY_CAP` 筆 → `daily_attempt_cap`（避免把當日 transport 紀錄擠出帳本的 30 筆上限）；
   transport 模式：當日已有 `fetch_*` 紀錄 → `already_attempted_today`。
3. （transport 模式）原子 claim → 重讀帳本 → write-ahead `fetch_in_flight` → 呼叫 transport **一次**。
4. 解析驗證（L1 `parse_pmi_csv`）；失敗＝`invalid_data`：**不寫任何檔、舊快取原封不動**，只記帳本。資料月月初晚於「現在」的台北日＝`invalid_data(as_of_after_fetch_day)`。
5. 與既有快取比對（以 L3 reader 重驗既有快取）：新原文 sha256 與既有已驗證快取相同＝`unchanged`（**冪等 no-op，不改檔**）；
   新資料月早於既有已驗證快取的資料月＝`as_of_regressed`（拒絕以舊資料覆蓋新資料，舊快取不動）。既有快取缺失或驗不過＝照常寫入（修復）。
6. 寫入：**先原文、後中繼**（中繼檔是「已就緒」的指標）。中繼寫失敗時盡力把原文還原成寫入前的狀態（原本有＝寫回舊位元組；原本沒有＝刪除），
   `reason` 固定碼 `body_restored`／`body_restore_failed`；任一寫失敗＝`cache_write_failed`（不宣稱成功）。
7. 記最終結果進帳本。**最終結果寫不進帳本**＝`ledger_record_failed`（退出碼 2；即使快取已寫入也**不**回 `updated`；`unchanged` 同）。

**失敗不覆寫快取**：只有「驗證通過且確有變更」才改寫快取檔；任何失敗只動帳本、保留舊快取。缺值不補 0。

時鐘：`now` 由薄包裝取一次；核心 `_ingest` 不碰時鐘。`attempted_at`／`fetched_at` 皆取自該 `now`。

退出碼對照（供未來 CLI 使用；本批**不做** CLI）：見 `EXIT_CODE_BY_STATUS`。0＝成功或刻意不動作；1＝這一輪沒有取得可用資料；2＝fail closed（需人工看）；未知狀態一律 2。

據實限制（NV）
==============
- **取得權利 NV（STK-6100-ACQ-NV）**：`ws.ndc.gov.tw` 程式化取得權利尚未確證；**HTTP 取得未實作**；下載連結參數 `u` 是否輪替：NV。**不得執行真取得**。
- **鎖範圍（claim）**：只涵蓋同一檔案系統／同一暫存目錄（同機行程或執行緒）；跨 runner 不受保護，不靠本檔。暫存目錄被清空時同日認領資格重置，此時仍有帳本擋（若帳本已記到）。
- **⚠️ claim 檔放在系統暫存目錄 → 跨 `TMPDIR`（或跨 runner／容器）的 claim 不互斥**：claim 檔路徑由 `tempfile.gettempdir()`（受環境變數 `TMPDIR` 影響）決定，
  **不同 `TMPDIR`、不同 runner、不同容器的行程各自擁有自己的 claim 空間，彼此看不到對方的 claim，因此不互斥**；即使它們共用同一個資料目錄也一樣。
  獨立 QA（O-1317 K2）實測：**4 個行程共用同一資料目錄、但各自使用不同暫存目錄時，同一台北日 transport 被呼叫了 2 次**（＝「每台北日最多呼叫 transport 1 次」在此情境下不成立）。
  ⚠️ 本批沒有重現該實測（轉述自 QA 回報），僅據實記錄；機制可由上一句的路徑來源直接推出。
  **目前不構成現況風險**：本 repo **沒有任何真 transport，也沒有任何取得路徑**（無 HTTP client、無 CLI、無 workflow 呼叫本檔；`transport` 只是測試用注入點，且有未接線守衛擋住 production import）。
  **日後實作任何 HTTP 取得之前，必須先補跨 runner 的互斥**——例如以**資料目錄內帳本的原子寫入**（把「認領」與「帳本記錄」做成同一個原子步驟）或 repo 層級的排他機制；
  **不在本批設計範圍**，也不得以「帳本會擋」自我安慰：帳本是「先讀後寫」，本檔沒有任何機制保證兩個行程對帳本的讀寫互斥（claim 才是互斥機制，而它正是此處失效的那一個）。登記見 `docs/BACKLOG.md` 的 `P1-PMI-CLAIM-CROSS-TMPDIR-1`（登記不構成動工授權）。
- **兩檔寫入不是單一交易**：先原文後中繼之間若行程崩潰（或還原也失敗），磁碟上會是「新原文＋舊中繼」；reader 判 invalid（`sha256_mismatch`），不會回 ok。
- **人工模式沒有跨行程鎖**：兩個行程同時對同一目錄做人工 ingest，各自原子寫入、後完成者勝；兩檔可能是不同行程寫的（reader 以 sha256 判 invalid，不回 ok）。人工操作預期單人單次，不為此加鎖。
- **帳本上限 30 筆**：人工模式以 `MANUAL_DAILY_ENTRY_CAP` 限制每日筆數，使當日的 transport 紀錄不會被擠出；跨日的歷史紀錄依既有 30 筆規則淘汰。
- **as_of 倒退拒絕的復原路徑（刻意 fail-closed，未做自動復原）**：若曾寫入「含錯誤的較晚月份（但仍 ≤ 台北今天）」的檔，之後即使送來**正確但較早月份**的檔，也會被 `as_of_regressed` **永久拒絕**（舊快取不動）。復原方式＝**人工**刪除 `data_cache/official_pmi/` 內該資料集的**三個檔中的原文檔 `tw_pmi_6100.body.txt` 與中繼檔 `tw_pmi_6100.json`**（帳本 `tw_pmi_6100.attempts.json` 無需動；帳本只是嘗試紀錄，不影響 `as_of` 比對），之後重新 ingest 正確的檔。這是刻意的取捨：寧可拒絕、也不自動以舊覆蓋新（§1 Fail Loud）；**本檔不提供**任何自動或旗標式的覆蓋／回退路徑。同一資料月、不同內容（修訂值）不算倒退，可正常更新。
- 本檔**不做新鮮度（is_stale）判斷**（登記為 UI 接線前必補，見 reader 檔頭）。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable

from src.data.macro.official_pmi_csv import parse_pmi_csv
from src.data.macro.official_pmi_store import (
    BODY_FILENAME, DATASET_PMI_6100, OUTCOME_FETCH_PREFIX, OUTCOME_MANUAL_PREFIX, SCHEMA_PMI_CACHE, append_attempt, claim_day, read_attempts,
    read_body, release_day, restore_body, validate_source_description, write_body_atomic, write_meta,
)
from src.data.stock.official_cache_store import READ_CORRUPT, READ_OK, LedgerEntry
from src.services.official_pmi_cache_fact_service import get_official_pmi_fact

# ── 具名常數 ──────────────────────────────────────────────────────────
TAIPEI_UTC_OFFSET_HOURS = 8
_TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
#: 人工模式每個台北日最多允許的「當日帳本筆數」（含 transport 的筆數）。帳本只留 30 筆；上限 20＋transport 當日至多 2 筆＝22 < 30，
#: 因此當日的 `fetch_*` 紀錄不會被人工嘗試擠出帳本。
MANUAL_DAILY_ENTRY_CAP = 20

MODE_MANUAL = "manual"
MODE_TRANSPORT = "transport"

# ── 帳本 outcome 後綴（前綴＝`fetch_`／`manual_`；整體須符合 `[a-z][a-z_]{0,31}`）──────────────────────
SUFFIX_IN_FLIGHT = "in_flight"
SUFFIX_OK = "ok"
SUFFIX_UNCHANGED = "unchanged"
SUFFIX_INVALID = "invalid"
SUFFIX_INVALID_SOURCE = "invalid_source"
SUFFIX_AS_OF_REGRESSED = "as_of_regressed"
SUFFIX_CACHE_WRITE_FAILED = "cache_write_failed"
SUFFIX_FAILED = "failed"

# ── 結果狀態 ──────────────────────────────────────────────────────────
STATUS_UPDATED = "updated"
STATUS_UNCHANGED = "unchanged"
STATUS_ALREADY_ATTEMPTED = "already_attempted_today"
STATUS_LEDGER_UNREADABLE = "ledger_unreadable"
STATUS_CLOCK_REGRESSED = "clock_regressed"
STATUS_DAILY_ATTEMPT_CAP = "daily_attempt_cap"
STATUS_LEDGER_WRITE_FAILED = "ledger_write_failed"
STATUS_FETCH_FAILED = "fetch_failed"
STATUS_INVALID_SOURCE = "invalid_source"
STATUS_INVALID_DATA = "invalid_data"
STATUS_AS_OF_REGRESSED = "as_of_regressed"
STATUS_CACHE_WRITE_FAILED = "cache_write_failed"
STATUS_CLAIMED_BY_OTHER = "claimed_by_other"
STATUS_CLAIM_FAILED = "claim_failed"
STATUS_LEDGER_CHANGED_AFTER_CLAIM = "ledger_changed_after_claim"
STATUS_LEDGER_RECORD_FAILED = "ledger_record_failed"

#: 退出碼：0＝成功或刻意不動作；1＝這一輪沒有取得可用資料；2＝fail closed（需人工看）。未知狀態一律 2。
EXIT_OK = 0
EXIT_ATTEMPT_FAILED = 1
EXIT_FAIL_CLOSED = 2
EXIT_CODE_BY_STATUS: dict[str, int] = {
    STATUS_UPDATED: EXIT_OK,
    STATUS_UNCHANGED: EXIT_OK,
    STATUS_ALREADY_ATTEMPTED: EXIT_OK,
    STATUS_FETCH_FAILED: EXIT_ATTEMPT_FAILED,
    STATUS_INVALID_SOURCE: EXIT_ATTEMPT_FAILED,
    STATUS_INVALID_DATA: EXIT_ATTEMPT_FAILED,
    STATUS_AS_OF_REGRESSED: EXIT_ATTEMPT_FAILED,
    STATUS_LEDGER_UNREADABLE: EXIT_FAIL_CLOSED,
    STATUS_CLOCK_REGRESSED: EXIT_FAIL_CLOSED,
    STATUS_DAILY_ATTEMPT_CAP: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_WRITE_FAILED: EXIT_FAIL_CLOSED,
    STATUS_CACHE_WRITE_FAILED: EXIT_FAIL_CLOSED,
    STATUS_CLAIMED_BY_OTHER: EXIT_FAIL_CLOSED,
    STATUS_CLAIM_FAILED: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_CHANGED_AFTER_CLAIM: EXIT_FAIL_CLOSED,
    STATUS_LEDGER_RECORD_FAILED: EXIT_FAIL_CLOSED,
}

#: `_write_body_then_meta` 的固定原因碼（回傳給 `IngestResult.reason`）。
REASON_BODY_RESTORED = "body_restored"
REASON_BODY_RESTORE_FAILED = "body_restore_failed"
REASON_AS_OF_AFTER_FETCH = "as_of_after_fetch_day"

#: transport 型別：無參數 callable，回傳 `(bytes, source_description)`，失敗 raise 或回 None。
Transport = Callable[[], Any]


@dataclass(frozen=True)
class IngestResult:
    """一次 `ingest` 的結果（不可變；不含任何遠端文字或例外原文）。

    - `mode`：`manual`／`transport`。
    - `attempted`：本輪是否**實際呼叫了 transport**（人工模式恆 False）。
    - `outcome`：本輪最終結果碼（寫進帳本的 outcome；沒有處理＝None）；是否已寫進帳本看 `ledger_recorded`。
    - `reason`：失敗時的固定細節碼（解析錯誤碼、`body_restored` 等）；`prior_outcome`：`already_attempted_today` 時當日最近一筆 `fetch_*` 的 outcome。
    """
    status: str
    mode: str
    taipei_day: str | None = None
    attempted: bool = False
    outcome: str | None = None
    wrote_cache: bool = False
    ledger_recorded: bool = False
    as_of: str | None = None
    n_rows: int | None = None
    latest_pmi: float | None = None
    prior_outcome: str | None = None
    reason: str | None = None

    @property
    def exit_code(self) -> int:
        return EXIT_CODE_BY_STATUS.get(self.status, EXIT_FAIL_CLOSED)


def _current_utc() -> datetime:
    """唯一讀時鐘的地方（薄包裝用）；核心 `_ingest` 不碰時鐘。"""
    return datetime.now(timezone.utc)


def ingest(body: bytes | None = None, source_description: str | None = None, *, now: datetime | None = None, cache_dir: object = None,
           transport: Transport | None = None) -> IngestResult:
    """收一份 6100 CSV 位元組並（驗證通過時）存檔。見模組 docstring。

    Args:
        body, source_description: 人工模式（與 `transport` 互斥）。`source_description` 為登錄用短識別（`validate_source_description`），例如 `manual-download`。
        now:       aware datetime（測試注入）；None＝讀一次系統時鐘。
        cache_dir: 資料目錄（測試注入 tmp_path）；None＝`data_cache/official_pmi/`。
        transport: 注入點（與 `body` 互斥）：無參數 callable → `(bytes, source_description)`。**最多被呼叫 1 次**。
    """
    manual = body is not None or source_description is not None
    if manual == (transport is not None):
        raise ValueError("give either (body, source_description) or transport, not both and not neither")
    if manual and (body is None or source_description is None):
        raise ValueError("manual mode needs both body and source_description")
    if transport is not None and not callable(transport):
        raise ValueError("transport must be callable")
    moment = _current_utc() if now is None else now
    return _ingest(moment, body=body, source_description=source_description, cache_dir=cache_dir, transport=transport)


def _stamp(moment_utc: datetime) -> str:
    return moment_utc.isoformat()


def _write_body_then_meta(body: bytes, meta: dict, cache_dir: object) -> str | None:
    """先寫原文檔、後寫中繼檔。成功＝None；失敗＝固定原因碼字串（空字串＝原文檔就沒寫成，舊的一對檔案原封未動）。

    中繼檔寫失敗（此時原文檔已是新的）：盡力把原文檔還原成寫入前的狀態；還原成功＝`body_restored`、還原也失敗＝`body_restore_failed`
    （此時磁碟是新原文＋舊中繼，reader 會判 `sha256_mismatch`，不會回 ok）。
    """
    previous = read_body(cache_dir=cache_dir)
    previous_bytes = previous.data if previous.state == READ_OK else None
    try:
        write_body_atomic(body, cache_dir=cache_dir)
    except (OSError, ValueError):
        return ""
    try:
        write_meta(meta, cache_dir=cache_dir)
    except (OSError, ValueError):
        try:
            restore_body(previous_bytes, cache_dir=cache_dir)
        except (OSError, ValueError):
            return REASON_BODY_RESTORE_FAILED
        return REASON_BODY_RESTORED
    return None


def _ledger_gate(cache_dir: object, day_iso: str, mode: str) -> IngestResult | None:
    """讀一次帳本並套用閘門；放行＝None。"""
    ledger = read_attempts(cache_dir=cache_dir)
    if ledger.state == READ_CORRUPT:
        return IngestResult(status=STATUS_LEDGER_UNREADABLE, mode=mode, taipei_day=day_iso, reason=ledger.reason)
    if any(e.taipei_day > day_iso for e in ledger.entries):
        return IngestResult(status=STATUS_CLOCK_REGRESSED, mode=mode, taipei_day=day_iso)
    today = [e for e in ledger.entries if e.taipei_day == day_iso]
    if mode == MODE_TRANSPORT:
        fetches = [e for e in today if e.outcome.startswith(OUTCOME_FETCH_PREFIX)]
        if fetches:
            return IngestResult(status=STATUS_ALREADY_ATTEMPTED, mode=mode, taipei_day=day_iso, prior_outcome=fetches[-1].outcome)
    elif len(today) >= MANUAL_DAILY_ENTRY_CAP:
        return IngestResult(status=STATUS_DAILY_ATTEMPT_CAP, mode=mode, taipei_day=day_iso)
    return None


def _ingest(moment: datetime, *, body: bytes | None, source_description: str | None, cache_dir: object,
            transport: Transport | None) -> IngestResult:
    if not isinstance(moment, datetime) or moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    mode = MODE_TRANSPORT if transport is not None else MODE_MANUAL
    prefix = OUTCOME_FETCH_PREFIX if mode == MODE_TRANSPORT else OUTCOME_MANUAL_PREFIX
    moment_utc = moment.astimezone(timezone.utc)
    taipei_date = moment_utc.astimezone(_TAIPEI_TZ).date()
    day_iso = taipei_date.isoformat()
    attempted_at = _stamp(moment_utc)

    if mode == MODE_MANUAL:
        if not isinstance(body, (bytes, bytearray)):
            raise ValueError("body must be bytes")
        try:
            source = validate_source_description(source_description)
        except ValueError:
            # 來源描述不合格：不處理這份位元組；仍記一筆帳（尚無任何寫入）。帳本讀不到＝fail closed。
            blocked = _ledger_gate(cache_dir, day_iso, mode)
            if blocked is not None:
                return blocked
            outcome = prefix + SUFFIX_INVALID_SOURCE
            recorded = _record(cache_dir, day_iso, attempted_at, outcome)
            return IngestResult(status=STATUS_INVALID_SOURCE, mode=mode, taipei_day=day_iso, outcome=outcome, ledger_recorded=recorded)

    # 帳本閘門（人工與 transport 共用；損壞 fail closed）
    blocked = _ledger_gate(cache_dir, day_iso, mode)
    if blocked is not None:
        return blocked

    attempted = False
    if mode == MODE_TRANSPORT:
        assert transport is not None
        try:
            claimed = claim_day(day_iso, cache_dir=cache_dir)
        except (OSError, ValueError):
            return IngestResult(status=STATUS_CLAIM_FAILED, mode=mode, taipei_day=day_iso)
        if not claimed:
            return IngestResult(status=STATUS_CLAIMED_BY_OTHER, mode=mode, taipei_day=day_iso)
        # 認領成功後**再讀一次帳本**：第一次讀帳與認領之間，別的行程可能已完成一輪並寫帳。尚未呼叫 transport，故釋放認領。
        changed = _ledger_gate(cache_dir, day_iso, mode)
        if changed is not None:
            release_day(day_iso, cache_dir=cache_dir)
            if changed.status == STATUS_ALREADY_ATTEMPTED:
                return IngestResult(status=STATUS_LEDGER_CHANGED_AFTER_CLAIM, mode=mode, taipei_day=day_iso, prior_outcome=changed.prior_outcome)
            return changed
        # write-ahead：先記「在途」再呼叫；寫不進帳本＝不呼叫（尚未呼叫，故釋放認領）
        try:
            append_attempt(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=prefix + SUFFIX_IN_FLIGHT), cache_dir=cache_dir)
        except (OSError, ValueError):
            release_day(day_iso, cache_dir=cache_dir)
            return IngestResult(status=STATUS_LEDGER_WRITE_FAILED, mode=mode, taipei_day=day_iso)
        attempted = True
        try:
            response = transport()                              # 恰一個呼叫點；失敗以 raise 或 None 表示
        except Exception:                                       # 不外洩例外原文；只留固定碼
            response = None
        parsed = _unpack_transport_response(response)
        if parsed is None:
            outcome = prefix + SUFFIX_FAILED
            return IngestResult(status=STATUS_FETCH_FAILED, mode=mode, taipei_day=day_iso, attempted=True, outcome=outcome,
                                ledger_recorded=_record(cache_dir, day_iso, attempted_at, outcome))
        body, source_candidate = parsed
        try:
            source = validate_source_description(source_candidate)
        except ValueError:
            outcome = prefix + SUFFIX_INVALID_SOURCE
            return IngestResult(status=STATUS_INVALID_SOURCE, mode=mode, taipei_day=day_iso, attempted=True, outcome=outcome,
                                ledger_recorded=_record(cache_dir, day_iso, attempted_at, outcome))

    assert body is not None
    raw = bytes(body)
    status, suffix, reason, meta_info = _decide_and_write(raw, source, moment_utc, taipei_date, cache_dir)
    outcome = prefix + suffix
    recorded = _record(cache_dir, day_iso, attempted_at, outcome)
    # 成功類結果（updated／unchanged）若最終結果沒進帳本＝不得回報成功（帳上／認領仍擋同日再取；需人工看）
    if status in (STATUS_UPDATED, STATUS_UNCHANGED) and not recorded:
        status = STATUS_LEDGER_RECORD_FAILED
    return IngestResult(status=status, mode=mode, taipei_day=day_iso, attempted=attempted, outcome=outcome,
                        wrote_cache=(meta_info is not None and suffix == SUFFIX_OK), ledger_recorded=recorded,
                        as_of=None if meta_info is None else meta_info["as_of"], n_rows=None if meta_info is None else meta_info["n_rows"],
                        latest_pmi=None if meta_info is None else meta_info["latest_pmi"], reason=reason)


def _unpack_transport_response(response: Any) -> tuple[bytes, Any] | None:
    """transport 回傳必須恰為 `(bytes, str)`；其他形狀（含 None）＝取得失敗。"""
    if not isinstance(response, tuple) or len(response) != 2:
        return None
    payload, source = response
    if not isinstance(payload, (bytes, bytearray)) or not isinstance(source, str):
        return None
    return bytes(payload), source


def _record(cache_dir: object, day_iso: str, attempted_at: str, outcome: str) -> bool:
    try:
        append_attempt(LedgerEntry(taipei_day=day_iso, attempted_at=attempted_at, outcome=outcome), cache_dir=cache_dir)
    except (OSError, ValueError):
        return False
    return True


def _decide_and_write(raw: bytes, source: str, moment_utc: datetime, taipei_date: date,
                      cache_dir: object) -> tuple[str, str, str | None, dict | None]:
    """解析 → 與既有快取比對 → 寫入。→ (status, outcome 後綴, reason, 成功解析的摘要或 None)。"""
    result = parse_pmi_csv(raw)
    if result.error_code is not None:
        return STATUS_INVALID_DATA, SUFFIX_INVALID, result.error_code, None
    assert result.as_of is not None and result.latest_pmi is not None
    info = {"as_of": result.as_of.isoformat(), "n_rows": result.n_rows, "latest_pmi": result.latest_pmi}
    if result.as_of > taipei_date:                               # 資料月月初晚於「現在」的台北日＝不可能
        return STATUS_INVALID_DATA, SUFFIX_INVALID, REASON_AS_OF_AFTER_FETCH, None
    new_sha = hashlib.sha256(raw).hexdigest()
    existing = get_official_pmi_fact(cache_dir=cache_dir, today=taipei_date)
    if existing.ok and existing.result is not None and existing.result.as_of is not None:
        if existing.body_sha256 == new_sha:
            return STATUS_UNCHANGED, SUFFIX_UNCHANGED, None, info
        if result.as_of < existing.result.as_of:
            return STATUS_AS_OF_REGRESSED, SUFFIX_AS_OF_REGRESSED, None, None
    meta = {
        "schema": SCHEMA_PMI_CACHE,
        "dataset": DATASET_PMI_6100,
        "source": source,
        "fetched_at": moment_utc.isoformat(),
        "as_of": info["as_of"],
        "n_rows": result.n_rows,
        "body_sha256": new_sha,
        "body_bytes": len(raw),
        "body_file": BODY_FILENAME,
    }
    write_failed = _write_body_then_meta(raw, meta, cache_dir)
    if write_failed is not None:
        return STATUS_CACHE_WRITE_FAILED, SUFFIX_CACHE_WRITE_FAILED, write_failed or None, None
    return STATUS_UPDATED, SUFFIX_OK, None, info
