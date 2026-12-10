"""src/compute/health/four_axis_data_health.py — 資料健康四軸（L2 純函式，R6 M5／DEC-236）。

四軸（客戶 R6「資料健康核心要求」）：
  ① 取得完整度   ＝ 已取得 ／ 分母（分母由呼叫端帶入，本模組不讀覆蓋清單檔、不寫死任何成績）
  ② 正確性       ＝ 僅結構檢查（scope=structural_only）：逐筆四欄（source／as_of／unit／currency）齊備＋值有限；權利未核改以 rights_unverified 獨立揭露、不影響結構完整筆數（S3）；⛔ 不輸出「正確」
  ③ 新鮮度       ＝ 僅日頻＋交易日曆（scope=daily_trading_day_only，走 shared.freshness_policy.assess_daily）；
                    其餘一律「無法判定」＋原因碼
  ④ OneBrain 分析完整度 ＝ DigestCoverage 側車四段（market／risk_cap／holdings／actions）有值的比例

硬界（寫死）：
- missing ≠ 0：分母缺／為 0、已取得缺（None），一律「無法判定」，不是 0%；
  真 0（分母 > 0、已取得 0）＝ 0.0，且與缺值在型別上可區分（ratio 為 0.0 vs None，且 judgement 不同）。
- 不新增狀態列舉：「無法判定」重用既有 `shared.ui2_contract.models.JudgementState.UNDETERMINABLE`；
  原因為本檔自有的字串常數（`REASON_*`），不是資料語意態、也不是第六態。
- 四軸彼此**不合成**單一總分／一顆燈：`FourAxisDataHealth` 只並列四個結果。
- ② 只回「結構齊備」或無法判定，不輸出正確／通過；③ 的門檻只 import `DAILY_MAX_LAG_TRADING_DAYS`（不新增數字）；
  ②③ 無逐筆輸入（records／items 缺）→ 無法判定（records_missing／as_of_missing），不造紀錄。
- 輸入異常（None、負數、非整數、bool、已取得 > 分母、段數不齊…）一律回報無法判定＋原因，
  不截斷成 100%、不補值。
- 零 I/O、零 streamlit、不 import src.data.*、不呼叫 AI。
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, get_args

from shared.freshness_policy import (
    FRESHNESS_POLICY, CalendarKind, DailyPolicy, FreshnessStatus, assess_daily,
)
from shared.trading_days import CalendarSets
from shared.ui2_contract.models import FieldState, JudgementState

#: 唯一的「判不出來」值（重用既有 `JudgementState`，不新增）。
UNDETERMINABLE: JudgementState = JudgementState.UNDETERMINABLE

# ── 軸識別（字串標籤，不是狀態）────────────────────────────────────────────
AXIS_ACQUISITION = "acquisition"
AXIS_CORRECTNESS = "correctness"
AXIS_FRESHNESS = "freshness"
AXIS_ONEBRAIN = "onebrain_completeness"

# ── 無法判定的原因（本檔自有常數）──────────────────────────────────────────
REASON_THRESHOLD_NOT_DECIDED = "threshold_not_decided"      # R6 未定門檻（②③ 恆為此）
REASON_NO_DENOMINATORS = "no_denominators"                  # ① 尚未定義應取得的資料項目
REASON_INVALID_DENOMINATOR_OBJECT = "invalid_denominator_object"
REASON_INVALID_SOURCE_ID = "invalid_source_id"
REASON_DUPLICATE_SOURCE_ID = "duplicate_source_id"
REASON_DENOMINATOR_MISSING = "denominator_missing"          # expected_count 為 None
REASON_DENOMINATOR_ZERO = "denominator_zero"                # 分母 0：比例無意義，不是 0%
REASON_DENOMINATOR_INVALID = "denominator_invalid"          # 非嚴格 int／負數
REASON_ACQUIRED_MISSING = "acquired_missing"                # 已取得為 None／鍵缺
REASON_ACQUIRED_INVALID = "acquired_invalid"                # 非嚴格 int／負數
REASON_ACQUIRED_EXCEEDS_DENOMINATOR = "acquired_exceeds_denominator"
REASON_ACQUIRED_CONTAINER_INVALID = "acquired_container_invalid"
REASON_DIGEST_COVERAGE_MISSING = "digest_coverage_missing"
REASON_DIGEST_COVERAGE_INVALID = "digest_coverage_invalid"
REASON_SEGMENTS_INCOMPLETE = "segments_incomplete"          # 段數不齊／重複／順序或名稱不符
REASON_SEGMENT_INVALID = "segment_invalid"                  # 單段欄位自相矛盾或型別錯
# ② 正確性（閉集）
REASON_RECORDS_MISSING = "records_missing"                  # 沒有逐筆紀錄（None／空／容器錯）
REASON_FIELD_MISSING = "field_missing"                      # 必備欄任一缺（欄名逐筆回報於 missing_fields）
REASON_RIGHTS_UNVERIFIED = "rights_unverified"              # rights_status 未核：該筆不放行
REASON_VALUE_NOT_FINITE = "value_not_finite"                # 有帶值但非有限數值
# ③ 新鮮度
REASON_FREQUENCY_OUT_OF_SCOPE = "frequency_out_of_scope"    # 非 daily：DEC-029 月頻等未有核定規格
REASON_AS_OF_MISSING = "as_of_missing"                      # 無逐項資料日（或整軸沒有逐項）
REASON_CALENDAR_UNAVAILABLE = "calendar_unavailable"        # 需台股休市表但取不到
REASON_LAG_UNKNOWN_CALENDAR = "lag_unknown_calendar"        # 休市表有缺口，落後區間跨過上限
REASON_AS_OF_INVALID = "as_of_invalid"                      # 資料日型別錯或晚於評估日（本檔補：閉集之外的輸入錯誤）

#: 軸 scope（機器碼，非狀態）。②③ 的輸出一律帶，不得冒充完整正確性／完整新鮮度。
SCOPE_STRUCTURAL_ONLY = "structural_only"
SCOPE_DAILY_TRADING_DAY_ONLY = "daily_trading_day_only"
#: ② 單筆通過結構檢查時的 `checked` 值（⛔ 不是「正確」）。
CHECKED_STRUCTURAL_COMPLETE = "structural_complete"
#: 權利核定：repo 內**沒有**既有、機器可讀的權利狀態欄（DATA_REGISTRY／shared／src/data 皆無），
#: 故本檔 fail closed —— 每一筆一律 rights_unverified、不放行；⛔ 不以字串比對推定「已核」。
#: 日後若有核定來源，須由該來源接線並改此行（不得在本檔自訂「已核」字面值）。
RIGHTS_VERIFIED_SOURCE_AVAILABLE = False
#: ② 每筆必備的四欄（順序即回報順序；S3 起不含 rights_status）。
#: S3（c7581270667；R7:44「權利不入四軸」）：rights_status 不再是結構必備欄，權利改以 rights_unverified 原因碼獨立揭露。
CORRECTNESS_REQUIRED_FIELDS: tuple = ("source", "as_of", "unit", "currency")
#: ③ 唯一評估的頻率。
FRESHNESS_FREQUENCY_IN_SCOPE = "daily"


#: ④ 的四段名（本檔自宣；與 Digest 側車的固定四段同名同序，由測試對照）。
SEGMENTS: tuple = ("market", "risk_cap", "holdings", "actions")
#: 被拒用原因的封閉集合（本檔自宣；由測試與側車常數對照）。
WITHHELD_REASONS: frozenset = frozenset({
    "no_stamp", "stale", "fetch_failed", "undetermined", "pit_violation", "not_loaded", "partial",
})


#: ④ 目前的射程（唯一已實作者）：僅「四段有值比例」。後續 UI 不得把 ratio 讀成完整的 ④。
ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY = "segment_valued_ratio_only"
#: 「未實作」語意值：該子項本模組不量測；不是 0、不是比例、不是通過。
NOT_IMPLEMENTED = "not_implemented"
#: R6 ④ 未涵蓋的子項（逐項明列；封閉常數，不是狀態列舉）。
ONEBRAIN_UNCOVERED_ITEMS: tuple = (
    "evidence_read_status",       # 合格證據：應讀／已讀／未讀／拒收
    "batch_completion",          # 批次完成
    "counter_evidence_coverage",  # 反證覆蓋
    "analysis_version_validity",  # 分析版本／有效期
)

# 單段自相矛盾的類型（本檔自有字串常數，不是狀態列舉）
PROBLEM_USED_NOT_BOOL = "used_not_bool"
PROBLEM_USED_WITH_WITHHELD_REASON = "used_with_withheld_reason"
PROBLEM_WITHHELD_REASON_MISSING = "withheld_reason_missing"
PROBLEM_WITHHELD_REASON_INVALID = "withheld_reason_invalid"


def _strict_int(v: Any) -> bool:
    """嚴格 int：bool／float／numpy 整數都不算。"""
    return type(v) is int


# ══════════════════════════════════════════════════════════════════════
# ① 取得完整度
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Denominator:
    """分母（由呼叫端帶入；本模組不讀檔、不寫死）。

    `source_ref`（分母來源檔，如覆蓋清單文件路徑）與 `measured_commit`（量測 commit）原樣帶回結果，
    不驗證、不解讀。`expected_count` 為 None 代表「分母未知」（≠ 0）。
    """
    source_id: str
    expected_count: int | None
    source_ref: str | None = None
    measured_commit: str | None = None


@dataclass(frozen=True)
class AcquisitionItem:
    """單一來源的取得完整度。judgement 為 None 表示可量測；UNDETERMINABLE 時 ratio／missing_count 必為 None。"""
    source_id: str | None
    expected_count: int | None
    acquired_count: int | None
    ratio: float | None
    missing_count: int | None
    judgement: JudgementState | None
    reasons: tuple
    source_ref: str | None
    measured_commit: str | None


@dataclass(frozen=True)
class AcquisitionAxis:
    """① 軸結果：逐來源並列，**不**合成總比例。

    - `unmatched_acquired_ids`：已取得表中有、但沒有對應分母的 source_id（如實揭露，不計入任何比例）。
    - `judgement`：僅在「完全沒有分母」時為 UNDETERMINABLE；其餘由各 item 自行表述。
    """
    items: tuple
    unmatched_acquired_ids: tuple
    judgement: JudgementState | None
    reasons: tuple


def _undetermined_item(den: Any, acquired: Any, reasons: tuple) -> AcquisitionItem:
    is_den = type(den) is Denominator
    return AcquisitionItem(
        source_id=den.source_id if is_den else None,
        expected_count=den.expected_count if is_den else None,
        acquired_count=acquired,
        ratio=None, missing_count=None,
        judgement=UNDETERMINABLE, reasons=reasons,
        source_ref=den.source_ref if is_den else None,
        measured_commit=den.measured_commit if is_den else None,
    )


def assess_acquisition(denominator: Denominator, acquired_count: Any) -> AcquisitionItem:
    """單一來源：已取得／分母。任何異常 → 無法判定＋原因（不 raise、不截斷成 100%）。"""
    if type(denominator) is not Denominator:
        return _undetermined_item(denominator, acquired_count, (REASON_INVALID_DENOMINATOR_OBJECT,))
    reasons: list = []
    if type(denominator.source_id) is not str or not denominator.source_id.strip():
        reasons.append(REASON_INVALID_SOURCE_ID)
    exp = denominator.expected_count
    exp_ok = False
    if exp is None:
        reasons.append(REASON_DENOMINATOR_MISSING)
    elif not _strict_int(exp) or exp < 0:
        reasons.append(REASON_DENOMINATOR_INVALID)
    elif exp == 0:
        reasons.append(REASON_DENOMINATOR_ZERO)
    else:
        exp_ok = True
    acq_ok = False
    if acquired_count is None:
        reasons.append(REASON_ACQUIRED_MISSING)
    elif not _strict_int(acquired_count) or acquired_count < 0:
        reasons.append(REASON_ACQUIRED_INVALID)
    else:
        acq_ok = True
    if exp_ok and acq_ok and acquired_count > exp:
        reasons.append(REASON_ACQUIRED_EXCEEDS_DENOMINATOR)
    if reasons:
        return _undetermined_item(denominator, acquired_count, tuple(reasons))
    return AcquisitionItem(
        source_id=denominator.source_id, expected_count=exp, acquired_count=acquired_count,
        ratio=acquired_count / exp, missing_count=exp - acquired_count,
        judgement=None, reasons=(),
        source_ref=denominator.source_ref, measured_commit=denominator.measured_commit,
    )


def assess_acquisition_axis(denominators: Any, acquired: Any) -> AcquisitionAxis:
    """① 軸：`denominators` 為 Denominator 序列；`acquired` 為 {source_id: 已取得數} 或 None。

    - `acquired` 為 None → 每個來源「已取得缺」（無法判定）；非 Mapping → 每個來源 CONTAINER_INVALID。
    - 重複 source_id → 各重複列皆無法判定（不擇一）。
    """
    try:
        dens = tuple(denominators) if denominators is not None else ()
    except TypeError:
        dens = ()
    if not dens:
        return AcquisitionAxis(items=(), unmatched_acquired_ids=(), judgement=UNDETERMINABLE,
                               reasons=(REASON_NO_DENOMINATORS,))
    container_bad = acquired is not None and not isinstance(acquired, Mapping)
    ids = [d.source_id for d in dens if type(d) is Denominator and type(d.source_id) is str]
    dup = {i for i in ids if ids.count(i) > 1}
    items = []
    for d in dens:
        if container_bad:
            items.append(_undetermined_item(d, None, (REASON_ACQUIRED_CONTAINER_INVALID,)))
            continue
        if type(d) is Denominator and d.source_id in dup:
            items.append(_undetermined_item(d, None, (REASON_DUPLICATE_SOURCE_ID,)))
            continue
        val = None
        if acquired is not None and type(d) is Denominator and type(d.source_id) is str:
            val = acquired.get(d.source_id)
        items.append(assess_acquisition(d, val))
    known = set(ids)
    unmatched = ()
    if acquired is not None and not container_bad:
        unmatched = tuple(sorted(str(k) for k in acquired if k not in known))
    return AcquisitionAxis(items=tuple(items), unmatched_acquired_ids=unmatched, judgement=None, reasons=())


# ══════════════════════════════════════════════════════════════════════
# ② 正確性（僅結構）／③ 新鮮度（僅日頻）
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class UndecidedAxis:
    """（舊）門檻未核准的軸；②③ 已改用 CorrectnessAxis／FreshnessAxis，本型別僅供相容保留。"""
    axis: str
    judgement: JudgementState
    reasons: tuple
    provenance: Any = None


def _present(v: Any) -> bool:
    return v is not None and not (isinstance(v, str) and not v.strip())


def _finite_number(v: Any) -> bool:
    return type(v) in (int, float) and math.isfinite(v)


def _prov_str(v: Any) -> str | None:
    """逐項血緣欄（as_of／source）原樣透傳成純字串：date／datetime → isoformat、非空 str → 原樣，
    其餘（None／空字串／其他型別）→ None。⛔ 不推算、不用今天、不用頁級值頂替；只改表示法，不改語意。"""
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v if isinstance(v, str) and v.strip() else None


@dataclass(frozen=True)
class CorrectnessRecord:
    """② 的逐筆輸入：欄位自帶（rights_status 僅保留輸入、不參與結構判定）。`has_value` 為真時才檢查 `value` 是否有限數值。"""
    record_id: str | None = None
    source: Any = None
    as_of: Any = None
    unit: Any = None
    currency: Any = None
    rights_status: Any = None
    has_value: bool = False
    value: Any = None


@dataclass(frozen=True)
class CorrectnessItem:
    """② 單筆。`checked` 只有 structural_complete 或 None；⛔ 沒有「正確」。"""
    record_id: str | None
    scope: str
    checked: str | None
    judgement: JudgementState | None
    missing_fields: tuple
    reasons: tuple
    # 逐項血緣（上游 CorrectnessRecord.as_of／.source 原樣透傳；缺＝None；不參與任何判定）
    as_of: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class CorrectnessAxis:
    """② 軸。counts 為 None＝不可得（≠ 0）；齊備／不齊兩者不合成比例或分數。"""
    scope: str
    items: tuple
    complete_count: int | None
    incomplete_count: int | None
    judgement: JudgementState | None
    reasons: tuple
    provenance: Any = None


def _assess_record(rec: Any) -> CorrectnessItem:
    if type(rec) is not CorrectnessRecord:
        return CorrectnessItem(None, SCOPE_STRUCTURAL_ONLY, None, UNDETERMINABLE,
                               CORRECTNESS_REQUIRED_FIELDS, (REASON_FIELD_MISSING,))
    rid = rec.record_id if type(rec.record_id) is str else None
    missing = tuple(f for f in CORRECTNESS_REQUIRED_FIELDS if not _present(getattr(rec, f)))
    reasons: list = []
    if missing:
        reasons.append(REASON_FIELD_MISSING)
    if not RIGHTS_VERIFIED_SOURCE_AVAILABLE:   # 無既有權利欄 → 一律未核（rights_status 輸入值不參與判定）
        reasons.append(REASON_RIGHTS_UNVERIFIED)
    if rec.has_value is True and not _finite_number(rec.value):
        reasons.append(REASON_VALUE_NOT_FINITE)
    # S3：結構缺陷（缺欄／值非有限）才使該筆「結構未完整」；權利未核不影響結構完整計數，只作獨立原因碼揭露（拒收語意由 VM 逐列保留）。
    structural = [r for r in reasons if r != REASON_RIGHTS_UNVERIFIED]
    if structural:
        return CorrectnessItem(rid, SCOPE_STRUCTURAL_ONLY, None, UNDETERMINABLE, missing, tuple(reasons),
                               _prov_str(rec.as_of), _prov_str(rec.source))
    return CorrectnessItem(rid, SCOPE_STRUCTURAL_ONLY, CHECKED_STRUCTURAL_COMPLETE, None, (), tuple(reasons),
                           _prov_str(rec.as_of), _prov_str(rec.source))


def assess_correctness(records: Any = None, *, provenance: Any = None) -> CorrectnessAxis:
    """② 正確性（僅結構）：逐筆檢查四欄、值有限；權利未核另以 rights_unverified 獨立揭露（不使結構完整筆數歸 0）。全數齊備仍只輸出 structural_only。

    `records` 為 None／空／非序列 → 無法判定（records_missing）；不造紀錄。
    """
    recs = tuple(records) if type(records) in (tuple, list) else ()
    if not recs:
        return CorrectnessAxis(SCOPE_STRUCTURAL_ONLY, (), None, None, UNDETERMINABLE,
                               (REASON_RECORDS_MISSING,), provenance)
    items = tuple(_assess_record(r) for r in recs)
    done = sum(1 for i in items if i.checked == CHECKED_STRUCTURAL_COMPLETE)
    return CorrectnessAxis(SCOPE_STRUCTURAL_ONLY, items, done, len(items) - done, None, (), provenance)


@dataclass(frozen=True)
class FreshnessInput:
    """③ 的逐項輸入。`calendar_kind` 必須取自既有設定（`shared.freshness_policy.CalendarKind`，
    例：`calendar_kind_from_policy(key)`）；None／不在 CalendarKind ＝ 無出處 → calendar_unavailable。"""
    item_id: str | None = None
    frequency: Any = None
    as_of: Any = None
    calendar_kind: Any = None


_CALENDAR_KINDS: tuple = get_args(CalendarKind)


def calendar_kind_from_policy(policy_key: str) -> str | None:
    """讀 `FRESHNESS_POLICY` 既有設定的日曆種類；key 不在表或非 DailyPolicy → None（無出處）。"""
    pol = FRESHNESS_POLICY.get(policy_key) if type(policy_key) is str else None
    return pol.calendar if type(pol) is DailyPolicy else None


@dataclass(frozen=True)
class FreshnessItem:
    """③ 單項。FRESH→FieldState.OK、STALE→FieldState.STALE；判不出→judgement=UNDETERMINABLE＋原因碼。"""
    item_id: str | None
    scope: str
    field_state: FieldState | None
    judgement: JudgementState | None
    lag: int | None
    lag_unit: str | None
    reasons: tuple
    # 逐項資料日（上游 FreshnessInput.as_of 原樣透傳；缺＝None）。FreshnessInput 無 source 欄 ⇒ 恆 None（GAP，不推算）。
    as_of: str | None = None
    source: str | None = None


@dataclass(frozen=True)
class FreshnessAxis:
    """③ 軸。三個計數互不加總：complete＝已判（FRESH／STALE）、incomplete＝範圍內但判不出、out_of_scope＝非 daily。"""
    scope: str
    items: tuple
    complete_count: int | None
    incomplete_count: int | None
    out_of_scope_count: int | None
    judgement: JudgementState | None
    reasons: tuple
    provenance: Any = None
    # D-QA-1403 SHOULD：已判（complete）內再分 FRESH／STALE；None＝不可得（≠ 0）。不改 complete_count 語意。
    fresh_count: int | None = None
    stale_count: int | None = None


def _fresh_undet(item_id: Any, reason: str, as_of: Any = None) -> FreshnessItem:
    return FreshnessItem(item_id, SCOPE_DAILY_TRADING_DAY_ONLY, None, UNDETERMINABLE, None, None, (reason,),
                         _prov_str(as_of))


def _assess_fresh_item(it: Any, today: date, calendar: CalendarSets | None) -> FreshnessItem:
    if type(it) is not FreshnessInput:
        return _fresh_undet(None, REASON_AS_OF_MISSING)
    iid = it.item_id if type(it.item_id) is str else None
    if it.frequency != FRESHNESS_FREQUENCY_IN_SCOPE:
        return _fresh_undet(iid, REASON_FREQUENCY_OUT_OF_SCOPE, it.as_of)
    if it.as_of is None:
        return _fresh_undet(iid, REASON_AS_OF_MISSING)
    if isinstance(it.as_of, datetime) or not isinstance(it.as_of, date) or it.as_of > today:
        return _fresh_undet(iid, REASON_AS_OF_INVALID, it.as_of)
    if it.calendar_kind not in _CALENDAR_KINDS:   # None／未知 → 無出處，不自行指派
        return _fresh_undet(iid, REASON_CALENDAR_UNAVAILABLE, it.as_of)
    if it.calendar_kind == "twse" and calendar is None:
        return _fresh_undet(iid, REASON_CALENDAR_UNAVAILABLE, it.as_of)
    v = assess_daily(it.as_of, today=today, calendar=calendar, calendar_kind=it.calendar_kind)
    if v.status is FreshnessStatus.FRESH:
        return FreshnessItem(iid, SCOPE_DAILY_TRADING_DAY_ONLY, FieldState.OK, None, v.lag, v.lag_unit, (), _prov_str(it.as_of))
    if v.status is FreshnessStatus.STALE:
        return FreshnessItem(iid, SCOPE_DAILY_TRADING_DAY_ONLY, FieldState.STALE, None, v.lag, v.lag_unit, (), _prov_str(it.as_of))
    return _fresh_undet(iid, REASON_LAG_UNKNOWN_CALENDAR, it.as_of)


def assess_freshness(items: Any = None, today: date | None = None, calendar: CalendarSets | None = None,
                     *, provenance: Any = None) -> FreshnessAxis:
    """③ 新鮮度（僅 daily）：門檻只用 `DAILY_MAX_LAG_TRADING_DAYS`（assess_daily 預設，不新增數字）。

    `items` 為 None／空／非序列 → 無法判定（as_of_missing）；不造紀錄。有逐項時 `today` 必須是 date。
    """
    its = tuple(items) if type(items) in (tuple, list) else ()
    if not its:
        return FreshnessAxis(SCOPE_DAILY_TRADING_DAY_ONLY, (), None, None, None, UNDETERMINABLE,
                             (REASON_AS_OF_MISSING,), provenance)
    if isinstance(today, datetime) or not isinstance(today, date):
        raise TypeError(f"today 必須是 datetime.date：{today!r}")
    out = tuple(_assess_fresh_item(i, today, calendar) for i in its)
    done = sum(1 for i in out if i.field_state is not None)
    oos = sum(1 for i in out if i.reasons == (REASON_FREQUENCY_OUT_OF_SCOPE,))
    # 全不可判（done==0）→ None，不補 0（missing≠0）
    fresh = sum(1 for i in out if i.field_state is FieldState.OK) if done else None
    stale = sum(1 for i in out if i.field_state is FieldState.STALE) if done else None
    return FreshnessAxis(SCOPE_DAILY_TRADING_DAY_ONLY, out, done, len(out) - done - oos, oos, None, (),
                         provenance, fresh, stale)


# ══════════════════════════════════════════════════════════════════════
# ④ OneBrain 分析完整度（DigestCoverage 側車四段）
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class SegmentHealth:
    """單段：`valued`＝used 為真且無 withheld_reason。被拒用時 `withheld_reason` 原樣逐段保留。"""
    segment: str
    valued: bool
    withheld_reason: str | None
    # 逐段血緣（上游 SegmentEvidence.source／.as_of 經 SegmentInput 原樣透傳；缺＝None；不參與判定）
    source: str | None = None
    as_of: str | None = None


@dataclass(frozen=True)
class UncoveredItem:
    """R6 ④ 未涵蓋子項：`status` 恆為 NOT_IMPLEMENTED；無 ratio／count／通過欄位。"""
    item: str
    status: str = NOT_IMPLEMENTED


@dataclass(frozen=True)
class SegmentProblem:
    """④ 單段自相矛盾的逐段原因（哪一段、哪種矛盾；withheld_reason 原樣帶回供對照）。"""
    segment: str
    problem: str
    withheld_reason: Any = None


def _uncovered_default() -> tuple:
    return tuple(UncoveredItem(i) for i in ONEBRAIN_UNCOVERED_ITEMS)


@dataclass(frozen=True)
class OneBrainAxis:
    """④ 軸結果。可量測時 judgement 為 None、ratio＝有值段數／段總數（0.0 為真 0）。

    新增（皆有預設，不影響既有判定欄位）：
    - `scope`：明示射程＝只涵蓋「各段有值比例」，不是完整 ④。
    - `uncovered_items`：R6 ④ 未涵蓋子項，逐項「未實作」。
    - `segment_problems`：整軸因單段矛盾而無法判定時，逐段原因（整軸判定不變）。
    """
    ratio: float | None
    valued_count: int | None
    total_count: int
    segments: tuple
    judgement: JudgementState | None
    reasons: tuple
    scope: str = ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY
    uncovered_items: tuple = field(default_factory=_uncovered_default)
    segment_problems: tuple = ()


def _undetermined_onebrain(reasons: tuple, segment_problems: tuple = ()) -> OneBrainAxis:
    return OneBrainAxis(ratio=None, valued_count=None, total_count=len(SEGMENTS), segments=(),
                        judgement=UNDETERMINABLE, reasons=reasons, segment_problems=segment_problems)


@dataclass(frozen=True)
class SegmentInput:
    """④ 的輸入段（本檔自有結構；呼叫端由 Digest 側車四段轉入）。只含段名／是否採用／拒用原因。"""
    segment: str
    used: bool
    withheld_reason: str | None = None
    # 血緣透傳（producer 由 SegmentEvidence.source／.as_of 轉入；預設 None ＝未提供）。不參與 _segment_ok／判定。
    source: str | None = None
    as_of: Any = None


def _segment_ok(s: SegmentInput) -> bool:
    if type(s.used) is not bool:
        return False
    if s.used:
        return s.withheld_reason is None
    return type(s.withheld_reason) is str and s.withheld_reason in WITHHELD_REASONS


def _segment_problem(s: SegmentInput) -> SegmentProblem | None:
    """與 `_segment_ok` 同判準；回報該段自相矛盾的類型（無矛盾回 None）。"""
    if type(s.used) is not bool:
        return SegmentProblem(s.segment, PROBLEM_USED_NOT_BOOL, s.withheld_reason)
    if s.used:
        if s.withheld_reason is not None:
            return SegmentProblem(s.segment, PROBLEM_USED_WITH_WITHHELD_REASON, s.withheld_reason)
        return None
    if s.withheld_reason is None:
        return SegmentProblem(s.segment, PROBLEM_WITHHELD_REASON_MISSING, None)
    if not (type(s.withheld_reason) is str and s.withheld_reason in WITHHELD_REASONS):
        return SegmentProblem(s.segment, PROBLEM_WITHHELD_REASON_INVALID, s.withheld_reason)
    return None


def assess_onebrain_completeness(segments: Any) -> OneBrainAxis:
    """④：輸入為恰好四段、依序的 `SegmentInput` 序列（tuple／list）。有值＝used 為真且無 withheld_reason。

    ⚠️ 本比例**不是**側車的 is_complete：它不含 omitted／excluded 等「未能讀入」計數，
    只回答「四段證據有幾段完整採用」。
    """
    if segments is None:
        return _undetermined_onebrain((REASON_DIGEST_COVERAGE_MISSING,))
    if type(segments) not in (tuple, list):
        return _undetermined_onebrain((REASON_DIGEST_COVERAGE_INVALID,))
    if any(type(s) is not SegmentInput for s in segments):
        return _undetermined_onebrain((REASON_SEGMENTS_INCOMPLETE,))
    if [s.segment for s in segments] != list(SEGMENTS):
        return _undetermined_onebrain((REASON_SEGMENTS_INCOMPLETE,))
    if not all(_segment_ok(s) for s in segments):
        problems = tuple(p for p in (_segment_problem(x) for x in segments) if p is not None)
        return _undetermined_onebrain((REASON_SEGMENT_INVALID,), problems)
    health = tuple(SegmentHealth(s.segment, s.used, s.withheld_reason, _prov_str(s.source), _prov_str(s.as_of)) for s in segments)
    valued = sum(1 for h in health if h.valued)
    return OneBrainAxis(ratio=valued / len(SEGMENTS), valued_count=valued, total_count=len(SEGMENTS),
                        segments=health, judgement=None, reasons=())


# ══════════════════════════════════════════════════════════════════════
# 四軸並列（不合成總分）
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class FourAxisDataHealth:
    """四軸並列結果。⛔ 沒有總分、總燈、加權、overall 欄位（四軸彼此不合成）。"""
    acquisition: AcquisitionAxis
    correctness: CorrectnessAxis
    freshness: FreshnessAxis
    onebrain: OneBrainAxis


def assess_four_axis_data_health(denominators: Any, acquired: Any, onebrain_segments: Any,
                                 *, provenance: Any = None, correctness_records: Any = None,
                                 freshness_items: Any = None, today: date | None = None,
                                 calendar: CalendarSets | None = None) -> FourAxisDataHealth:
    """組合入口：只是把四個軸並列，不做任何合成。②③ 無逐筆輸入則無法判定。"""
    return FourAxisDataHealth(
        acquisition=assess_acquisition_axis(denominators, acquired),
        correctness=assess_correctness(correctness_records, provenance=provenance),
        freshness=assess_freshness(freshness_items, today, calendar, provenance=provenance),
        onebrain=assess_onebrain_completeness(onebrain_segments),
    )


__all__ = [
    "UNDETERMINABLE", "AXIS_ACQUISITION", "AXIS_CORRECTNESS", "AXIS_FRESHNESS", "AXIS_ONEBRAIN",
    "REASON_THRESHOLD_NOT_DECIDED", "REASON_NO_DENOMINATORS", "REASON_INVALID_DENOMINATOR_OBJECT",
    "REASON_INVALID_SOURCE_ID", "REASON_DUPLICATE_SOURCE_ID", "REASON_DENOMINATOR_MISSING",
    "REASON_DENOMINATOR_ZERO", "REASON_DENOMINATOR_INVALID", "REASON_ACQUIRED_MISSING",
    "REASON_ACQUIRED_INVALID", "REASON_ACQUIRED_EXCEEDS_DENOMINATOR", "REASON_ACQUIRED_CONTAINER_INVALID",
    "REASON_DIGEST_COVERAGE_MISSING", "REASON_DIGEST_COVERAGE_INVALID", "REASON_SEGMENTS_INCOMPLETE",
    "REASON_SEGMENT_INVALID", "REASON_RECORDS_MISSING", "REASON_FIELD_MISSING",
    "REASON_RIGHTS_UNVERIFIED", "REASON_VALUE_NOT_FINITE", "REASON_FREQUENCY_OUT_OF_SCOPE",
    "REASON_AS_OF_MISSING", "REASON_CALENDAR_UNAVAILABLE", "REASON_LAG_UNKNOWN_CALENDAR",
    "REASON_AS_OF_INVALID", "SCOPE_STRUCTURAL_ONLY", "SCOPE_DAILY_TRADING_DAY_ONLY",
    "CHECKED_STRUCTURAL_COMPLETE", "RIGHTS_VERIFIED_SOURCE_AVAILABLE", "CORRECTNESS_REQUIRED_FIELDS",
    "FRESHNESS_FREQUENCY_IN_SCOPE", "CorrectnessRecord", "CorrectnessItem", "CorrectnessAxis",
    "FreshnessInput", "calendar_kind_from_policy", "FreshnessItem", "FreshnessAxis",
    "ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY", "NOT_IMPLEMENTED", "ONEBRAIN_UNCOVERED_ITEMS",
    "PROBLEM_USED_NOT_BOOL", "PROBLEM_USED_WITH_WITHHELD_REASON", "PROBLEM_WITHHELD_REASON_MISSING",
    "PROBLEM_WITHHELD_REASON_INVALID", "UncoveredItem", "SegmentProblem",
    "SEGMENTS", "WITHHELD_REASONS", "SegmentInput", "Denominator", "AcquisitionItem", "AcquisitionAxis", "UndecidedAxis", "SegmentHealth", "OneBrainAxis",
    "FourAxisDataHealth", "assess_acquisition", "assess_acquisition_axis", "assess_correctness",
    "assess_freshness", "assess_onebrain_completeness", "assess_four_axis_data_health",
]
