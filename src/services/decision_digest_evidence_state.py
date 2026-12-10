"""OneBrain 證據「狀態映射／有效期限／四時間」衍生純函式（CANDIDATE；零 production caller；不新增 schema／DataStatus 值）。

派工：AI2 對第 3 步缺口表（G2／G4／G5）的裁定（准①②③合為一個離線切片）。出處（唯讀對照）：
  · R7 §3 L44：正確性「區分未通過／尚無法判定／不適用，結構通過不等同完整正確」；
    L45：新鮮度「資料／發布／取得／評估時間分開；主要判準候選＝是否錯過下一應有正式發布（來源日曆）；已核門檻照舊，
    無週期／門檻不判新舊，不用新 fetch 把舊資料變新」；L47：「不新增／替代既有 Data State／Capability 列舉」。
  · GPT Q5(c)（c7574516879）：逐來源依正式發布／交易日曆及既有已核門檻，不自造 lag，無核門檻＝尚無法判定。
  · shared/freshness_policy.py（客戶 Q-z37=A：日頻落後 > DAILY_MAX_LAG_TRADING_DAYS 個交易日＝已過期）。

四個函式（全為衍生、不存欄位、無 I/O／時鐘／網路）：
① 證據「適用性／准入阻斷」（GPT 具名修正 S10）與新鮮度軸**分開輸出**：
   · `admission_state(data_status, missing_reason, *, applicability_checked=False)`＝**證據適用性／准入阻斷**：
     `blocked`（拒用：PROXY／STALE／INVALID／CONTRACT_DRIFT）／`undetermined`／`not_applicable`／`no_block`（無阻斷事由）。
     ⛔ **這不是 R7 正確性軸**，不得當作正確性三分（未通過／尚無法判定／不適用）的分子或命名：PROXY≠數值錯、僅時效不足≠數值錯；
       「拒用」只表示本證據不得以現狀進入准入，不是對數值真偽的判斷。真正的正確性須依實際必要檢查（單位／範圍／對帳等）獨立判定，不在本檔。
     `no_block`≠通過≠正確：無已核適用檢查（`applicability_checked=False`，預設）→ 一律 `undetermined`；
     `not_applicable` 須同時具 `applicability_checked=True`（呼叫端確認已有已核適用範圍）與 `MissingReason.NOT_APPLICABLE`——不能憑 reason 自豁免。
   · `freshness_axis(freshness, data_status=None)`＝**新鮮度軸**：`fresh`／`stale`／`undetermined`。不併入、不做合成分數（R7 四軸獨立；GPT Q5(f)）。
② `valid_until_daily(as_of, …)`（GPT S11：回傳標「既有日頻時效門檻推算候選」，`basis` 欄固定為 `BASIS_DAILY_STALENESS_CANDIDATE`；
   **不等同**下一應有發布日、不是證據效期、不覆蓋來源週期／權利效期）：以**既有已核** `assess_daily`（日頻、客戶 Q-z37=A）逐日判定，回「最後一個仍 FRESH 的日期」
   （含當日；下一個判定日起 STALE）。**月頻不提供**：其 lag 來源 `MACRO_PUBLICATION_LAG_DAYS` 是否為正式日曆屬 R7_S10 Q6 未核，
   視同未核→一律 `ValidityResult(None, REASON_POLICY_UNVERIFIED)`；休市表缺／不完整而無法確定何時轉 STALE → None（不猜）。
   ⛔ 不用 TTL／距今天數代替；不自造 lag；不是「快取存活時間」。
③ `check_evidence_times(EvidenceTimes)`：四時間（資料歸屬日 as_of／發布日／取得時刻／評估時刻）順序與缺漏驗證：
   缺＝NV（`nv_fields`），**不補、不以讀取／產生時間代入**（Q7 精神）；as_of 是「觀測日」或「歸屬日」不明＝NV；
   時序矛盾（發布早於 as_of、取得早於發布、評估早於取得、as_of 晚於取得台北日）回違規碼。
   `pit_status`（GPT S11；`pit_provable` ＝ `pit_status == "provable"`）依**來源時間精度與實際可得證據**：
     · `violation`：有時序違規；
     · `nv`：任一時間欄 NV（四時間／歸屬缺漏**不宣稱完整 PIT**，`complete_four_times=False`）；或發布日＝評估台北日且無**已核可得時刻**
       （`available_at`：來源已核的實際可得時刻，tz-aware；僅日期的同日盤中無已核可得性證據 → NV，**不以抓取日補發布日**）；
     · `provable`：無違規、四時間皆在，且「實際可得證據」成立——較早發布（發布日＜評估台北日）**也須**有實際可得證據：
       `acquired_at`（實際取得時刻，必備欄位）≤ 評估時刻（由 `evaluated_before_acquired` 違規把關；缺 `acquired_at`→nv），
       或 `available_at` ≤ 評估時刻；⛔ 不得以「發布日早於評估日」單獨推出 provable。同日（發布日＝評估台北日）則另須 `available_at` ≤ 評估時刻。
   日粒度限制：外盤（美股／FRED）日界以資料所屬市場日期記 as_of／發布日，取得／評估時刻轉台北日比較。

⛔ 零 production caller；僅 import 標準庫、`shared.decision_digest`（列舉／時區）、`shared.freshness_policy`（既有規則）、
   `shared.trading_days`（型別）。新增 caller 須走原 Gate（本檔不放行）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Optional

from shared.decision_digest import TW_TZ, DataStatus, MissingReason
from shared.freshness_policy import (DAILY_MAX_LAG_TRADING_DAYS, FreshnessStatus, assess_daily)
from shared.trading_days import CalendarSets

SCHEMA_VERSION = "digest_evidence_state.candidate.v0"

# ── ① 證據適用性／准入阻斷（衍生標籤；非 DataStatus 新值；⛔ 非 R7 正確性三分）──
ADM_BLOCKED = "blocked"                  # 拒用（准入阻斷）
ADM_UNDETERMINED = "undetermined"        # 尚無法判定
ADM_NOT_APPLICABLE = "not_applicable"    # 不適用（須已核適用範圍）
ADM_NO_BLOCK = "no_block"                # 無阻斷事由（⛔ 不等於通過／正確）
ADMISSION_STATES = (ADM_BLOCKED, ADM_UNDETERMINED, ADM_NOT_APPLICABLE, ADM_NO_BLOCK)

_BLOCKING_MISSING_REASONS = frozenset({MissingReason.CONTRACT_DRIFT})


def admission_state(data_status: Any, missing_reason: Any = None, *, applicability_checked: bool = False) -> str:
    """(DataStatus, MissingReason|None) → 證據適用性／准入阻斷狀態；型別不符／矛盾 → `undetermined`。

    優先序：矛盾／型別錯 → 拒用事由 → 不適用（須已核適用範圍）→ 尚無法判定 → 無阻斷（須已核適用檢查）。
    1) INVALID／PROXY／STALE → `blocked`（准入拒用；不宣稱數值錯）；MISSING／FAILED＋`CONTRACT_DRIFT` → `blocked`。
    2) MISSING／FAILED＋`NOT_APPLICABLE`：`applicability_checked` 為 True → `not_applicable`；否則 `undetermined`（不憑 reason 自豁免）。
    3) MISSING／FAILED＋其他原因／缺原因 → `undetermined`；原因附在非 MISSING／FAILED → `undetermined`（矛盾）。
    4) OK：`applicability_checked` 為 True → `no_block`；否則 `undetermined`（無正式適用檢查）。
    """
    if type(data_status) is not DataStatus or type(applicability_checked) is not bool:
        return ADM_UNDETERMINED
    if missing_reason is not None and type(missing_reason) is not MissingReason:
        return ADM_UNDETERMINED
    reason_ok = data_status in (DataStatus.MISSING, DataStatus.FAILED)
    if missing_reason is not None and not reason_ok:
        return ADM_UNDETERMINED                                  # 原因只該附在 missing／failed
    if reason_ok and missing_reason is None:
        return ADM_UNDETERMINED                                  # 缺值卻無原因
    if data_status in (DataStatus.INVALID, DataStatus.PROXY, DataStatus.STALE):
        return ADM_BLOCKED
    if reason_ok:
        if missing_reason in _BLOCKING_MISSING_REASONS:
            return ADM_BLOCKED
        if missing_reason is MissingReason.NOT_APPLICABLE and applicability_checked:
            return ADM_NOT_APPLICABLE
        return ADM_UNDETERMINED
    return ADM_NO_BLOCK if applicability_checked else ADM_UNDETERMINED     # OK


# ── ① 新鮮度軸（獨立輸出；不合成）──────────────────────────────────
F_FRESH = "fresh"
F_STALE = "stale"
F_UNDETERMINED = "undetermined"
FRESHNESS_AXIS_STATES = (F_FRESH, F_STALE, F_UNDETERMINED)


def freshness_axis(freshness: Any, data_status: Any = None) -> str:
    """新鮮度軸：FreshnessStatus（主）＋可選 DataStatus（僅用來偵測矛盾／補 STALE）→ fresh／stale／undetermined。

    無已核門檻不判新舊（R7 L45）：FreshnessStatus 缺（None）／MISSING／UNDETERMINED → 尚無法判定；
    僅當 freshness 缺且 `data_status is DataStatus.STALE`（既有已核列舉）→ stale。freshness＝FRESH 而 data_status＝STALE → 矛盾 → 尚無法判定。
    """
    if freshness is not None and type(freshness) is not FreshnessStatus:
        return F_UNDETERMINED
    if data_status is not None and type(data_status) is not DataStatus:
        return F_UNDETERMINED
    if freshness is None:
        return F_STALE if data_status is DataStatus.STALE else F_UNDETERMINED
    if freshness is FreshnessStatus.STALE:
        return F_STALE
    if freshness is FreshnessStatus.FRESH:
        return F_UNDETERMINED if data_status is DataStatus.STALE else F_FRESH
    return F_UNDETERMINED


# ── ② 有效期限（日頻；衍生；不存欄位）───────────────────────────────
REASON_OK = "ok"
REASON_AS_OF_MISSING = "as_of_missing"
REASON_POLICY_UNVERIFIED = "policy_unverified"      # 月頻／無已核門檻 → 尚無法判定
REASON_CALENDAR_UNDETERMINED = "calendar_undetermined"  # 休市表缺／不完整，無法確定何時轉 STALE
REASON_HORIZON = "horizon_exceeded"
VALIDITY_REASONS = (REASON_OK, REASON_AS_OF_MISSING, REASON_POLICY_UNVERIFIED, REASON_CALENDAR_UNDETERMINED, REASON_HORIZON)

#: 逐日掃描的上限（曆日）。3 個交易日門檻在最長連假下也遠小於此；超過 → 不猜。
_SCAN_HORIZON_DAYS = 45


#: `valid_until` 的口徑標示：既有日頻時效門檻（客戶 Q-z37=A）推算候選。
BASIS_DAILY_STALENESS_CANDIDATE = "existing_daily_staleness_threshold_candidate"


@dataclass(frozen=True)
class ValidityResult:
    """`valid_until`：依**既有日頻時效門檻**推算、最後一個仍 FRESH 的日期（含當日）＝**候選**；None＝尚無法判定（見 `reason`）。

    ⛔ 不等同「下一應有正式發布」或「證據效期」，不覆蓋來源週期／權利效期（見 `basis`）。
    """
    valid_until: Optional[date]
    reason: str
    basis: str = BASIS_DAILY_STALENESS_CANDIDATE


def valid_until_daily(as_of: Any, *, calendar: Optional[CalendarSets], calendar_kind: str = "twse",
                      max_lag: int = DAILY_MAX_LAG_TRADING_DAYS) -> ValidityResult:
    """日頻有效期限：逐日呼叫既有 `assess_daily`，找第一個非 FRESH 的日子。

    該日為 STALE → 回其前一日（最後 FRESH 日）；為 UNDETERMINED（例：休市表缺）→ None；掃描 45 曆日仍 FRESH → None。
    `max_lag` 只可 ≤ 已核門檻 `DAILY_MAX_LAG_TRADING_DAYS`（否則 `ValueError`，比照 #1664）。`as_of` 非純 `datetime.date`（含 datetime／pandas.Timestamp、str、None）→ `ValidityResult(None, as_of_missing)`（不 raise、不補）。
    複雜度 O(horizon × 區間長度) ≤ 45×45 次日期運算，可忽略。
    """
    if type(max_lag) is not int or max_lag < 0 or max_lag > DAILY_MAX_LAG_TRADING_DAYS:
        raise ValueError(f"max_lag must be int in [0, {DAILY_MAX_LAG_TRADING_DAYS}] (只可更嚴，不得放寬已核門檻)")
    if not _is_date(as_of):
        return ValidityResult(None, REASON_AS_OF_MISSING)
    last_fresh: Optional[date] = None
    for i in range(_SCAN_HORIZON_DAYS + 1):
        d = as_of + timedelta(days=i)
        v = assess_daily(as_of, today=d, calendar=calendar, max_lag=max_lag, calendar_kind=calendar_kind)  # type: ignore[arg-type]
        if v.status is FreshnessStatus.FRESH:
            last_fresh = d
            continue
        if v.status is FreshnessStatus.STALE and last_fresh is not None:
            return ValidityResult(last_fresh, REASON_OK)
        return ValidityResult(None, REASON_CALENDAR_UNDETERMINED)
    return ValidityResult(None, REASON_HORIZON)


def valid_until_monthly(*_a: Any, **_k: Any) -> ValidityResult:
    """月頻有效期限：依 AI2 裁定（R7_S10 Q6）`MACRO_PUBLICATION_LAG_DAYS` 未核為正式日曆 → 一律尚無法判定。"""
    return ValidityResult(None, REASON_POLICY_UNVERIFIED)


# ── ③ 四時間驗證 ──────────────────────────────────────────────────
AS_OF_BASIS_OBSERVATION = "observation"   # as_of 是觀測日
AS_OF_BASIS_ATTRIBUTION = "attribution"   # as_of 是歸屬日（Digest Provenance.as_of 語意）
AS_OF_BASES = (AS_OF_BASIS_OBSERVATION, AS_OF_BASIS_ATTRIBUTION)

V_TYPE = "bad_type"
V_PUBLISHED_BEFORE_AS_OF = "published_before_as_of"
V_ACQUIRED_BEFORE_PUBLISHED = "acquired_before_published"
V_EVALUATED_BEFORE_ACQUIRED = "evaluated_before_acquired"
V_AS_OF_AFTER_ACQUIRED = "as_of_after_acquired"
V_BAD_BASIS = "bad_as_of_basis"
V_AVAILABLE_BEFORE_PUBLISHED = "available_before_published"
V_ACQUIRED_BEFORE_AVAILABLE = "acquired_before_available"
V_AVAILABLE_AFTER_EVALUATED = "available_after_evaluated"
TIME_VIOLATIONS = (V_TYPE, V_PUBLISHED_BEFORE_AS_OF, V_ACQUIRED_BEFORE_PUBLISHED, V_EVALUATED_BEFORE_ACQUIRED,
                   V_AS_OF_AFTER_ACQUIRED, V_BAD_BASIS, V_AVAILABLE_BEFORE_PUBLISHED, V_ACQUIRED_BEFORE_AVAILABLE,
                   V_AVAILABLE_AFTER_EVALUATED)


@dataclass(frozen=True)
class EvidenceTimes:
    as_of: Optional[date] = None                 # 資料日（觀測或歸屬，見 as_of_basis）
    as_of_basis: Optional[str] = None            # AS_OF_BASES 之一；None＝不明（NV）
    published_on: Optional[date] = None          # 正式發布日；None＝NV（不補）
    acquired_at: Optional[datetime] = None       # 取得時刻（tz-aware）
    evaluated_at: Optional[datetime] = None      # 評估時刻（tz-aware）
    available_at: Optional[datetime] = None      # 來源**已核**的實際可得時刻（tz-aware）；None＝無證據（不補、不以抓取時刻代入）


PIT_PROVABLE = "provable"
PIT_NV = "nv"
PIT_VIOLATION = "violation"
PIT_STATES = (PIT_PROVABLE, PIT_NV, PIT_VIOLATION)


@dataclass(frozen=True)
class TimesResult:
    ok: bool                       # 無違規（NV 不算違規，但見 nv_fields）
    violations: tuple = ()
    nv_fields: tuple = ()
    pit_provable: bool = False
    pit_status: str = PIT_NV                       # PIT_PROVABLE／PIT_NV／PIT_VIOLATION
    complete_four_times: bool = False              # 四時間（as_of／發布日／取得／評估）皆在且 basis 已知
    schema_version: str = SCHEMA_VERSION


_FIELDS = ("as_of", "as_of_basis", "published_on", "acquired_at", "evaluated_at")
_REQUIRED_FOR_COMPLETE = _FIELDS


def _is_date(v: Any) -> bool:
    """純日期。`datetime`／`pandas.Timestamp`（datetime 子類）**不是**日期 → 呼叫端須先 `.date()`，不暗中截斷。"""
    return isinstance(v, date) and not isinstance(v, datetime)


def _is_aware_dt(v: Any) -> bool:
    """tz-aware 時刻；接受 datetime 子類（含 `pandas.Timestamp`），不接受 naive。"""
    return isinstance(v, datetime) and v.tzinfo is not None and v.utcoffset() is not None


def check_evidence_times(t: Any) -> TimesResult:
    """四時間順序與缺漏驗證（規則見模組 docstring）。非 `EvidenceTimes` → `bad_type`，`pit_provable=False`。"""
    if type(t) is not EvidenceTimes:
        return TimesResult(False, (V_TYPE,), _FIELDS, False, PIT_VIOLATION, False)
    viol: list = []
    nv: list = []
    if t.as_of is None:
        nv.append("as_of")
    elif not _is_date(t.as_of):
        viol.append(V_TYPE)
    if t.as_of_basis is None:
        nv.append("as_of_basis")
    elif t.as_of_basis not in AS_OF_BASES:
        viol.append(V_BAD_BASIS)
    if t.published_on is None:
        nv.append("published_on")
    elif not _is_date(t.published_on):
        viol.append(V_TYPE)
    for name in ("acquired_at", "evaluated_at"):
        v = getattr(t, name)
        if v is None:
            nv.append(name)
        elif not _is_aware_dt(v):
            viol.append(V_TYPE)
    if t.available_at is not None and not _is_aware_dt(t.available_at):
        viol.append(V_TYPE)                          # available_at 缺＝無證據（不算 NV 欄位）；有值就必須 aware
    if V_TYPE in viol:
        return TimesResult(False, tuple(viol), tuple(nv), False, PIT_VIOLATION, False)
    acq = t.acquired_at.astimezone(TW_TZ) if t.acquired_at is not None else None
    ev = t.evaluated_at.astimezone(TW_TZ) if t.evaluated_at is not None else None
    if t.as_of is not None and t.published_on is not None and t.published_on < t.as_of:
        viol.append(V_PUBLISHED_BEFORE_AS_OF)
    if t.published_on is not None and acq is not None and acq.date() < t.published_on:
        viol.append(V_ACQUIRED_BEFORE_PUBLISHED)
    if t.as_of is not None and acq is not None and t.as_of > acq.date():
        viol.append(V_AS_OF_AFTER_ACQUIRED)
    if acq is not None and ev is not None and ev < acq:
        viol.append(V_EVALUATED_BEFORE_ACQUIRED)
    av = t.available_at.astimezone(TW_TZ) if t.available_at is not None else None
    if av is not None and t.published_on is not None and av.date() < t.published_on:
        viol.append(V_AVAILABLE_BEFORE_PUBLISHED)
    if av is not None and acq is not None and acq < av:
        viol.append(V_ACQUIRED_BEFORE_AVAILABLE)
    if av is not None and ev is not None and av > ev:
        viol.append(V_AVAILABLE_AFTER_EVALUATED)      # 評估時尚不可得＝前視
    complete = not nv
    if viol:
        status = PIT_VIOLATION
    elif nv:
        status = PIT_NV                                # 缺漏不宣稱完整 PIT
    elif t.published_on < ev.date():
        status = PIT_PROVABLE
    elif av is not None and av <= ev:
        status = PIT_PROVABLE                          # 同日：僅在有已核可得時刻且 ≤ 評估時刻
    else:
        status = PIT_NV                                # 同日只有日期、無已核可得性證據
    return TimesResult(not viol, tuple(viol), tuple(nv), status == PIT_PROVABLE, status, complete)


__all__ = [
    "SCHEMA_VERSION", "ADMISSION_STATES", "ADM_BLOCKED", "ADM_UNDETERMINED", "ADM_NOT_APPLICABLE", "ADM_NO_BLOCK",
    "admission_state", "freshness_axis", "FRESHNESS_AXIS_STATES", "F_FRESH", "F_STALE", "F_UNDETERMINED", "ValidityResult", "valid_until_daily", "valid_until_monthly", "VALIDITY_REASONS",
    "PIT_PROVABLE", "PIT_NV", "PIT_VIOLATION", "PIT_STATES", "BASIS_DAILY_STALENESS_CANDIDATE",
    "EvidenceTimes", "TimesResult", "check_evidence_times", "AS_OF_BASES", "TIME_VIOLATIONS",
]
