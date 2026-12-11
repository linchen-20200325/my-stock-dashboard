"""src/services/official_pmi_cache_fact_service.py — 6100 PMI 本地快取的「讀取＋重驗」L3 服務（**不含 UI 接線**）。

職責（一句話）：讀中繼檔 `data_cache/official_pmi/tw_pmi_6100.json` 與原文檔 `tw_pmi_6100.body.txt`（收到的原樣位元組），
**重算原文 sha256＋重新解析 CSV**，回一份不可變的事實（Fact）；任何環節不符都回 `invalid`（附固定原因碼），缺檔回 `missing`——
**不補值、不用 0、不信任快取檔自己宣稱的 as_of／n_rows**。

邊界
====
- 只讀本地檔：經 L1 `official_pmi_store`；不連網、不 import 任何 client／網路套件／UI 框架、不碰 producer。解析只用 L1 純函式 `parse_pmi_csv`（與 producer 寫入時同一支）。
- 「今天」由呼叫端注入（`today`，台北日曆日）；None＝薄包裝讀一次系統時鐘。核心驗證不碰時鐘。
- **開檔只用本檔常數檔名**，絕不依檔內 `body_file` 欄去開檔（欄值不等於常數＝`body_file_mismatch`）。
- ⚠️ **`ok` 不代表資料夠新**：`ok` 只代表「這份快取內部一致、原文可重現解析」。新鮮度是**另一個判定**，由本檔獨立純函式
  `assess_official_pmi_freshness(fact, *, today)` 提供：fact 非 ok → `undeterminable`（不判 stale 也不判 fresh）；
  fact ok → 委派 L0 `shared.freshness_policy.assess_monthly(as_of, today=…, lag_key="ism_pmi")`（本檔不自設任何門檻、不自創日曆；
  資料月 ≥ 今天所在月月初時 L0 回「無法判定」，本檔原樣轉為 `undeterminable`，不改判）。
  該函式**不是 UI 接線**、**不改 `ok` 的語意**、**不改 `OfficialPmiFact` 的欄位**（`OfficialPmiFact` 沒有 `is_stale` 欄位，且不得加）；
  `get_official_pmi_fact` 不呼叫它。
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

from shared.freshness_policy import FreshnessStatus, assess_monthly
from shared.release_contract import ReleaseState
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

# ── 新鮮度（獨立於 Fact；規則一律委派 L0，本檔不設門檻）──────────────
#: L0 `MACRO_PUBLICATION_LAG_DAYS` 的 key（歷史誤稱：實為台灣 PMI，見 `shared/freshness_policy.py`）。
PMI_LAG_KEY = "ism_pmi"
FRESH_STATUS_FRESH = "fresh"
FRESH_STATUS_STALE = "stale"
FRESH_STATUS_UNDETERMINABLE = "undeterminable"
FRESH_REASON_WITHIN_WINDOW = "within_publication_window"
FRESH_REASON_BEHIND_PERIODS = "behind_publication_periods"
FRESH_REASON_FACT_MISSING = "fact_missing"
FRESH_REASON_FACT_INVALID = "fact_invalid"
FRESH_REASON_POLICY_UNDETERMINED = "policy_undetermined"
_FRESH_STATUS_TO_IS_STALE = {FRESH_STATUS_FRESH: False, FRESH_STATUS_STALE: True, FRESH_STATUS_UNDETERMINABLE: None}
_FRESH_REASONS_BY_STATUS = {
    FRESH_STATUS_FRESH: frozenset({FRESH_REASON_WITHIN_WINDOW}),
    FRESH_STATUS_STALE: frozenset({FRESH_REASON_BEHIND_PERIODS}),
    FRESH_STATUS_UNDETERMINABLE: frozenset({FRESH_REASON_FACT_MISSING, FRESH_REASON_FACT_INVALID, FRESH_REASON_POLICY_UNDETERMINED}),
}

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


@dataclass(frozen=True)
class OfficialPmiFreshness:
    """PMI 快取事實的新鮮度結果（不可變）。

    - `status`／`is_stale`：`fresh`＝False、`stale`＝True、`undeterminable`＝**None**（⛔ 不得補成 False）。
    - `reason`：固定原因碼（見模組常數）。`evaluated_on`：呼叫端傳入的「今天」。
    - `data_month`：fact 的資料月月初（fact 非 ok 為 None）；`lag_key`：套用的 L0 發布延遲 key。
    - `lag_periods`／`overdue_days`：L0 判定的落後發布期數／下一期已逾原定發布日天數（僅 fresh／stale 才有；`undeterminable` 為 None）。
    - `policy_detail`：L0 給的中文說明（追溯用；fact 非 ok 時為 None）。`fact_state`／`fact_reason`：原 fact 的狀態與原因碼。
    """
    status: str
    is_stale: bool | None
    reason: str
    evaluated_on: date
    data_month: date | None = None
    lag_key: str = PMI_LAG_KEY
    lag_periods: int | None = None
    overdue_days: int | None = None
    fact_state: str | None = None
    fact_reason: str | None = None
    policy_detail: str | None = None

    def __post_init__(self) -> None:
        if self.status not in _FRESH_STATUS_TO_IS_STALE:
            raise ValueError("unknown status")
        if self.is_stale is not _FRESH_STATUS_TO_IS_STALE[self.status]:
            raise ValueError("is_stale inconsistent with status")
        if self.reason not in _FRESH_REASONS_BY_STATUS[self.status]:
            raise ValueError("reason inconsistent with status")


def assess_official_pmi_freshness(fact: OfficialPmiFact, *, today: date) -> OfficialPmiFreshness:
    """判定一份已重驗 fact 的新鮮度（純函式：不取時鐘、不做 I/O）。`today`＝台北日曆日，必須是 `datetime.date`（datetime／非 date → `ValueError`）。

    - fact 非 ok（`missing`／`invalid`）→ `undeterminable`，原因碼 `fact_missing`／`fact_invalid`，帶出 fact 自己的原因碼；**不判 stale、也不判 fresh**。
    - fact ok → `assess_monthly(as_of, today=today, lag_key="ism_pmi")`：FRESH → `fresh`、STALE → `stale`、其餘（含資料月 ≥ 今天所在月月初）
      → `undeterminable`（原因碼 `policy_undetermined`，原樣轉出，不自行改判）。
    """
    if not isinstance(fact, OfficialPmiFact):
        raise TypeError("fact must be an OfficialPmiFact")
    if isinstance(today, datetime) or not isinstance(today, date):
        raise ValueError("today must be a datetime.date (Taipei calendar day)")

    if not fact.ok:
        if fact.state not in (FACT_MISSING, FACT_INVALID):
            raise ValueError("unexpected fact state")
        reason = FRESH_REASON_FACT_MISSING if fact.state == FACT_MISSING else FRESH_REASON_FACT_INVALID
        return OfficialPmiFreshness(status=FRESH_STATUS_UNDETERMINABLE, is_stale=None, reason=reason, evaluated_on=today,
                                    fact_state=fact.state, fact_reason=fact.reason)

    data_month = fact.result.as_of
    verdict = assess_monthly(data_month, today=today, lag_key=PMI_LAG_KEY)
    common = dict(evaluated_on=today, data_month=data_month, fact_state=fact.state, policy_detail=verdict.reason)
    if verdict.status is FreshnessStatus.FRESH:
        return OfficialPmiFreshness(status=FRESH_STATUS_FRESH, is_stale=False, reason=FRESH_REASON_WITHIN_WINDOW,
                                    lag_periods=verdict.lag, overdue_days=verdict.overdue_days, **common)
    if verdict.status is FreshnessStatus.STALE:
        return OfficialPmiFreshness(status=FRESH_STATUS_STALE, is_stale=True, reason=FRESH_REASON_BEHIND_PERIODS,
                                    lag_periods=verdict.lag, overdue_days=verdict.overdue_days, **common)
    if verdict.status is FreshnessStatus.UNDETERMINED:
        return OfficialPmiFreshness(status=FRESH_STATUS_UNDETERMINABLE, is_stale=None, reason=FRESH_REASON_POLICY_UNDETERMINED, **common)
    raise ValueError("unexpected policy status")             # 有資料月時 L0 不會回 MISSING；真的來了就大聲失敗


# ── Q40 D6：資料月／發布可得／取得／產出 run 分列（純函式；不改快取 schema、不取數）──
TIMELINE_UNDETERMINED = ReleaseState.UNDETERMINED   # 沿用 #1695 契約記號，不自造字串


@dataclass(frozen=True)
class OfficialPmiTimeline:
    """四條時間軸分列；證據缺＝`UNDETERMINED`（⛔ 不以另一軸頂替、不補值）。

    - `data_month`：統計月（fact.result.as_of；fact 非 ok → None）。
    - `publish_rule`：repo 內登載的發布規則（`MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]`登記 1，語意＝次月 1 日起算＋1 日曆天；
      repo 註解稱「月後第 1 營業日」與計算不同，營業日曆未證）；`publish_rule_verified` 恆為 False（官方公告日未經本 repo 實證 → 欠證＝未評）。
    - `publish_available`：發布可得日——規則未驗證，恆 `UNDETERMINED`。
    - `fetched_at`：快取內的取得時間（原字串）；缺 → `UNDETERMINED`。
    - `producer_run`：快取 meta 未記錄產出 run → 恆 `UNDETERMINED`。
    - 記號：`UNDETERMINED`＝`ReleaseState.UNDETERMINED`（#1695 契約）；`PMI_LAG_KEY="ism_pmi"` 為歷史誤稱，實為台灣製造業 PMI。
    """
    data_month: date | None
    publish_rule: str
    publish_rule_verified: bool
    publish_available: str | ReleaseState
    fetched_at: str | ReleaseState
    producer_run: str | ReleaseState


def _verified_fetched_at(raw: object) -> str | ReleaseState:
    """取得時間須為可解析且帶時區的 ISO 字串，否則 UNDETERMINED（不猜時區）。"""
    if not isinstance(raw, str) or not raw:
        return TIMELINE_UNDETERMINED
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return TIMELINE_UNDETERMINED
    return raw if dt.tzinfo is not None else TIMELINE_UNDETERMINED


def build_official_pmi_timeline(fact: OfficialPmiFact) -> OfficialPmiTimeline:
    """四軸時間線（純函式）：fact 非 ok 或欠證之軸一律 UNDETERMINED；非 OfficialPmiFact → TypeError。

    ⚠️ `PMI_LAG_KEY="ism_pmi"` 是歷史誤稱：該 key 實為**台灣製造業 PMI**（非美國 ISM）。
    """
    if not isinstance(fact, OfficialPmiFact):
        raise TypeError("fact must be an OfficialPmiFact")
    ok = fact.ok
    fa = _verified_fetched_at(fact.fetched_at) if ok else TIMELINE_UNDETERMINED
    return OfficialPmiTimeline(
        data_month=fact.result.as_of if ok else None,
        publish_rule=(f"{PMI_LAG_KEY}:登記延遲 lag_days=1（次月1日起算＋1日曆天，非營業日）；"
                      "repo 註解稱「月後第1營業日」與計算不同，營業日曆與官方公告日未證"),
        publish_rule_verified=False,
        publish_available=TIMELINE_UNDETERMINED,
        fetched_at=fa,
        producer_run=TIMELINE_UNDETERMINED,
    )
