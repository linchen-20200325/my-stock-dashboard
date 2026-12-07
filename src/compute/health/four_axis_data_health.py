"""src/compute/health/four_axis_data_health.py — 資料健康四軸（L2 純函式，R6 M5／DEC-236）。

四軸（客戶 R6「資料健康核心要求」）：
  ① 取得完整度   ＝ 已取得 ／ 分母（分母由呼叫端帶入，本模組不讀覆蓋清單檔、不寫死任何成績）
  ② 正確性       ＝ 門檻 R6 未定 → 一律「無法判定」
  ③ 新鮮度       ＝ 門檻 R6 未定 → 一律「無法判定」
  ④ OneBrain 分析完整度 ＝ DigestCoverage 側車四段（market／risk_cap／holdings／actions）有值的比例

硬界（寫死）：
- missing ≠ 0：分母缺／為 0、已取得缺（None），一律「無法判定」，不是 0%；
  真 0（分母 > 0、已取得 0）＝ 0.0，且與缺值在型別上可區分（ratio 為 0.0 vs None，且 judgement 不同）。
- 不新增狀態列舉：「無法判定」重用既有 `shared.ui2_contract.models.JudgementState.UNDETERMINABLE`；
  原因為本檔自有的字串常數（`REASON_*`），不是資料語意態、也不是第六態。
- 四軸彼此**不合成**單一總分／一顆燈：`FourAxisDataHealth` 只並列四個結果。
- ②③ 不輸出任何通過／分數／門檻數值；無法判定是唯一結果。
- 輸入異常（None、負數、非整數、bool、已取得 > 分母、段數不齊…）一律回報無法判定＋原因，
  不截斷成 100%、不補值。
- 零 I/O、零 streamlit、不 import src.data.*、不呼叫 AI。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from shared.ui2_contract.models import JudgementState

#: 唯一的「判不出來」值（重用既有 `JudgementState`，不新增）。
UNDETERMINABLE: JudgementState = JudgementState.UNDETERMINABLE

# ── 軸識別（字串標籤，不是狀態）────────────────────────────────────────────
AXIS_ACQUISITION = "acquisition"
AXIS_CORRECTNESS = "correctness"
AXIS_FRESHNESS = "freshness"
AXIS_ONEBRAIN = "onebrain_completeness"

# ── 無法判定的原因（本檔自有常數）──────────────────────────────────────────
REASON_THRESHOLD_NOT_DECIDED = "threshold_not_decided"      # R6 未定門檻（②③ 恆為此）
REASON_NO_DENOMINATORS = "no_denominators"                  # ① 沒有任何分母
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
# ②③ 正確性／新鮮度：門檻未定 → 恆為無法判定
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class UndecidedAxis:
    """門檻未核准的軸。`judgement` 恆為 UNDETERMINABLE；沒有 ratio／score／通過欄位。

    `provenance` 為呼叫端傳入、原樣帶回的備註（不影響結果）。
    """
    axis: str
    judgement: JudgementState
    reasons: tuple
    provenance: Any = None


def assess_correctness(*, provenance: Any = None) -> UndecidedAxis:
    """② 正確性：R6 未定門檻 → 無法判定。輸入不影響結果。"""
    return UndecidedAxis(AXIS_CORRECTNESS, UNDETERMINABLE, (REASON_THRESHOLD_NOT_DECIDED,), provenance)


def assess_freshness(*, provenance: Any = None) -> UndecidedAxis:
    """③ 新鮮度：R6 未定門檻 → 無法判定。輸入不影響結果。"""
    return UndecidedAxis(AXIS_FRESHNESS, UNDETERMINABLE, (REASON_THRESHOLD_NOT_DECIDED,), provenance)


# ══════════════════════════════════════════════════════════════════════
# ④ OneBrain 分析完整度（DigestCoverage 側車四段）
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class SegmentHealth:
    """單段：`valued`＝used 為真且無 withheld_reason。被拒用時 `withheld_reason` 原樣逐段保留。"""
    segment: str
    valued: bool
    withheld_reason: str | None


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
    health = tuple(SegmentHealth(s.segment, s.used, s.withheld_reason) for s in segments)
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
    correctness: UndecidedAxis
    freshness: UndecidedAxis
    onebrain: OneBrainAxis


def assess_four_axis_data_health(denominators: Any, acquired: Any, onebrain_segments: Any,
                                 *, provenance: Any = None) -> FourAxisDataHealth:
    """組合入口：只是把四個軸並列，不做任何合成。"""
    return FourAxisDataHealth(
        acquisition=assess_acquisition_axis(denominators, acquired),
        correctness=assess_correctness(provenance=provenance),
        freshness=assess_freshness(provenance=provenance),
        onebrain=assess_onebrain_completeness(onebrain_segments),
    )


__all__ = [
    "UNDETERMINABLE", "AXIS_ACQUISITION", "AXIS_CORRECTNESS", "AXIS_FRESHNESS", "AXIS_ONEBRAIN",
    "REASON_THRESHOLD_NOT_DECIDED", "REASON_NO_DENOMINATORS", "REASON_INVALID_DENOMINATOR_OBJECT",
    "REASON_INVALID_SOURCE_ID", "REASON_DUPLICATE_SOURCE_ID", "REASON_DENOMINATOR_MISSING",
    "REASON_DENOMINATOR_ZERO", "REASON_DENOMINATOR_INVALID", "REASON_ACQUIRED_MISSING",
    "REASON_ACQUIRED_INVALID", "REASON_ACQUIRED_EXCEEDS_DENOMINATOR", "REASON_ACQUIRED_CONTAINER_INVALID",
    "REASON_DIGEST_COVERAGE_MISSING", "REASON_DIGEST_COVERAGE_INVALID", "REASON_SEGMENTS_INCOMPLETE",
    "REASON_SEGMENT_INVALID",
    "ONEBRAIN_SCOPE_SEGMENT_VALUED_RATIO_ONLY", "NOT_IMPLEMENTED", "ONEBRAIN_UNCOVERED_ITEMS",
    "PROBLEM_USED_NOT_BOOL", "PROBLEM_USED_WITH_WITHHELD_REASON", "PROBLEM_WITHHELD_REASON_MISSING",
    "PROBLEM_WITHHELD_REASON_INVALID", "UncoveredItem", "SegmentProblem",
    "SEGMENTS", "WITHHELD_REASONS", "SegmentInput", "Denominator", "AcquisitionItem", "AcquisitionAxis", "UndecidedAxis", "SegmentHealth", "OneBrainAxis",
    "FourAxisDataHealth", "assess_acquisition", "assess_acquisition_axis", "assess_correctness",
    "assess_freshness", "assess_onebrain_completeness", "assess_four_axis_data_health",
]
