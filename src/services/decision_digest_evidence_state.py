"""OneBrain 證據「狀態映射／有效期限／四時間」衍生純函式（CANDIDATE；零 production caller；不新增 schema／DataStatus 值）。

派工：AI2 對第 3 步缺口表（G2／G4／G5）的裁定（准①②③合為一個離線切片）。出處（唯讀對照）：
  · R7 §3 L44：正確性「區分未通過／尚無法判定／不適用，結構通過不等同完整正確」；
    L45：新鮮度「資料／發布／取得／評估時間分開；主要判準候選＝是否錯過下一應有正式發布（來源日曆）；已核門檻照舊，
    無週期／門檻不判新舊，不用新 fetch 把舊資料變新」；L47：「不新增／替代既有 Data State／Capability 列舉」。
  · GPT Q5(c)（c7574516879）：逐來源依正式發布／交易日曆及既有已核門檻，不自造 lag，無核門檻＝尚無法判定。
  · shared/freshness_policy.py（客戶 Q-z37=A：日頻落後 > DAILY_MAX_LAG_TRADING_DAYS 個交易日＝已過期）。

四個函式（全為衍生、不存欄位、無 I/O／時鐘／網路）：
① 兩軸**分開輸出**（R7 四軸獨立；GPT Q5(f)「新鮮度逐項、不可判獨立」；AI2 裁定 SF-1）：
   · `map_to_r7_state(data_status, missing_reason)`＝**正確性軸**（只吃 DataStatus／MissingReason）：未通過／尚無法判定／不適用／無異議。
     `DataStatus.STALE` 在本軸**不判未通過**（有值；新鮮度另軸），按 OK 處理。
   · `freshness_axis(freshness, data_status=None)`＝**新鮮度軸**：`fresh`／`stale`／`undetermined`。不併入正確性、不做合成分數。
   ⚠️ 正確性 `NO_OBJECTION`＝「此映射沒有找到未通過／無法判定／不適用事由」，**不是**「通過」：R7 要求「全部必要檢查通過才算通過」，
   本函式只看狀態列舉，不含單位／範圍／對帳等其他必要檢查。無法映射（型別不符、組合矛盾）一律 `UNDETERMINED`。
② `valid_until_daily(as_of, …)`：以**既有已核** `assess_daily`（日頻、客戶 Q-z37=A）逐日判定，回「最後一個仍 FRESH 的日期」
   （含當日；下一個判定日起 STALE）。**月頻不提供**：其 lag 來源 `MACRO_PUBLICATION_LAG_DAYS` 是否為正式日曆屬 R7_S10 Q6 未核，
   視同未核→一律 `ValidityResult(None, REASON_POLICY_UNVERIFIED)`；休市表缺／不完整而無法確定何時轉 STALE → None（不猜）。
   ⛔ 不用 TTL／距今天數代替；不自造 lag；不是「快取存活時間」。
③ `check_evidence_times(EvidenceTimes)`：四時間（資料歸屬日 as_of／發布日／取得時刻／評估時刻）順序與缺漏驗證：
   缺＝NV（`nv_fields`），**不補、不以讀取／產生時間代入**（Q7 精神）；as_of 是「觀測日」或「歸屬日」不明＝NV；
   時序矛盾（發布早於 as_of、取得早於發布、評估早於取得、as_of 晚於取得台北日）回違規碼。
   `pit_provable`（AI2 裁定 SF-3）：**任一**時間欄 NV → False；有違規 → False；**發布日 ＝ 評估台北日（僅日粒度）→ False**
   （日粒度無法證明評估時已過來源可信發布時點，例 §40 §2.3 TWSE 17:00）；僅在 發布日 ＜ 評估台北日 才為 True。
   日粒度限制：本函式不含發布「時刻」；外盤（美股／FRED）日界以資料所屬市場日期記 as_of／發布日，取得／評估時刻轉台北日比較。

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

# ── ① R7 L45 三分（衍生標籤；非 DataStatus 新值）──────────────────────
R7_NOT_PASSED = "not_passed"          # 未通過
R7_UNDETERMINED = "undetermined"      # 尚無法判定
R7_NOT_APPLICABLE = "not_applicable"  # 不適用
R7_NO_OBJECTION = "no_objection"      # 本映射未見上述事由（⛔ 不等於「通過」）
R7_STATES = (R7_NOT_PASSED, R7_UNDETERMINED, R7_NOT_APPLICABLE, R7_NO_OBJECTION)

_NO_VALUE_MISSING_REASONS_NOT_PASSED = frozenset({MissingReason.CONTRACT_DRIFT})


def map_to_r7_state(data_status: Any, missing_reason: Any = None) -> str:
    """正確性軸：(DataStatus, MissingReason|None) → R7 L44 狀態字串；型別不符／矛盾 → UNDETERMINED。

    優先序：明確「不適用」 > 未通過 > 尚無法判定 > 無異議。**不看 FreshnessStatus**（新鮮度見 `freshness_axis`）。
    1) `missing_reason is NOT_APPLICABLE` 且 status ∈ {MISSING, FAILED} → 不適用。
    2) INVALID／PROXY → 未通過；FAILED／MISSING：`CONTRACT_DRIFT` → 未通過，其餘原因 → 尚無法判定，缺原因 → 尚無法判定。
    3) OK／STALE（有值）→ 無異議（STALE 的新鮮度另軸，不在此併入「未通過」）。
    原因（missing_reason）附在非 MISSING／FAILED 的 status → 尚無法判定（矛盾）。
    """
    if type(data_status) is not DataStatus:
        return R7_UNDETERMINED
    if missing_reason is not None and type(missing_reason) is not MissingReason:
        return R7_UNDETERMINED
    reason_ok = data_status in (DataStatus.MISSING, DataStatus.FAILED)
    if missing_reason is not None and not reason_ok:
        return R7_UNDETERMINED                                   # 原因只該附在 missing／failed
    if reason_ok and missing_reason is None:
        return R7_UNDETERMINED                                   # 缺值卻無原因＝無法判斷是否適用
    if reason_ok and missing_reason is MissingReason.NOT_APPLICABLE:
        return R7_NOT_APPLICABLE
    if data_status in (DataStatus.INVALID, DataStatus.PROXY):
        return R7_NOT_PASSED
    if reason_ok:
        return R7_NOT_PASSED if missing_reason in _NO_VALUE_MISSING_REASONS_NOT_PASSED else R7_UNDETERMINED
    return R7_NO_OBJECTION                                        # OK／STALE（有值）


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


@dataclass(frozen=True)
class ValidityResult:
    """`valid_until`：最後一個仍 FRESH 的日期（含當日）；None＝尚無法判定（見 `reason`）。"""
    valid_until: Optional[date]
    reason: str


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
TIME_VIOLATIONS = (V_TYPE, V_PUBLISHED_BEFORE_AS_OF, V_ACQUIRED_BEFORE_PUBLISHED, V_EVALUATED_BEFORE_ACQUIRED,
                   V_AS_OF_AFTER_ACQUIRED, V_BAD_BASIS)


@dataclass(frozen=True)
class EvidenceTimes:
    as_of: Optional[date] = None                 # 資料日（觀測或歸屬，見 as_of_basis）
    as_of_basis: Optional[str] = None            # AS_OF_BASES 之一；None＝不明（NV）
    published_on: Optional[date] = None          # 正式發布日；None＝NV（不補）
    acquired_at: Optional[datetime] = None       # 取得時刻（tz-aware）
    evaluated_at: Optional[datetime] = None      # 評估時刻（tz-aware）


@dataclass(frozen=True)
class TimesResult:
    ok: bool                       # 無違規（NV 不算違規，但見 nv_fields）
    violations: tuple = ()
    nv_fields: tuple = ()
    pit_provable: bool = False
    schema_version: str = SCHEMA_VERSION


_FIELDS = ("as_of", "as_of_basis", "published_on", "acquired_at", "evaluated_at")


def _is_date(v: Any) -> bool:
    """純日期。`datetime`／`pandas.Timestamp`（datetime 子類）**不是**日期 → 呼叫端須先 `.date()`，不暗中截斷。"""
    return isinstance(v, date) and not isinstance(v, datetime)


def _is_aware_dt(v: Any) -> bool:
    """tz-aware 時刻；接受 datetime 子類（含 `pandas.Timestamp`），不接受 naive。"""
    return isinstance(v, datetime) and v.tzinfo is not None and v.utcoffset() is not None


def check_evidence_times(t: Any) -> TimesResult:
    """四時間順序與缺漏驗證（規則見模組 docstring）。非 `EvidenceTimes` → `bad_type`，`pit_provable=False`。"""
    if type(t) is not EvidenceTimes:
        return TimesResult(False, (V_TYPE,), _FIELDS, False)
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
    if V_TYPE in viol:
        return TimesResult(False, tuple(viol), tuple(nv), False)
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
    pit = (not viol and not nv and ev is not None and t.published_on < ev.date())
    return TimesResult(not viol, tuple(viol), tuple(nv), bool(pit))


__all__ = [
    "SCHEMA_VERSION", "R7_STATES", "R7_NOT_PASSED", "R7_UNDETERMINED", "R7_NOT_APPLICABLE", "R7_NO_OBJECTION",
    "map_to_r7_state", "freshness_axis", "FRESHNESS_AXIS_STATES", "F_FRESH", "F_STALE", "F_UNDETERMINED", "ValidityResult", "valid_until_daily", "valid_until_monthly", "VALIDITY_REASONS",
    "EvidenceTimes", "TimesResult", "check_evidence_times", "AS_OF_BASES", "TIME_VIOLATIONS",
]
