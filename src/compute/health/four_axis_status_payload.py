"""src/compute/health/four_axis_status_payload.py — 資料與設定頁「四軸狀態 payload」純組裝（L2，R6）。

只把已算好的 `FourAxisDataHealth`、分母母集 `DenominatorUniverse`（可為 None）與呼叫端提供的
provenance 組成一個 frozen payload，並提供可 JSON 序列化的 `to_plain_dict()`。不重算、不裁決。

硬界（寫死）：
- 四軸並列、**不合成**：無總分／總燈／加權／overall 欄位。
- missing ≠ 0：缺值一律 None（＋原因碼），不補 0；缺漏數只有在分母與已取得皆可靠時才有數字。
  ① 軸合計（分母／已取得／缺漏）採「全有或全無」：任一來源無法判定 ⇒ 三者皆 None，不做部分加總。
- ②③ 為 scoped 軸（structural_only／daily_trading_day_only）：獨立 dataclass，**不改動** ①④ 的輸出欄位；
  ②③ 的三個計數（齊備／不齊／範圍外）互不加總、不成分數。
- 不新增列舉／門檻／中文文案：判定重用 `JudgementState`（None＝該軸可量測，由各 item 自述）；
  只放機器碼（axis id、reason、kind 等既有字串常數）。顯示字串由 UI 之後定。
- 零 I/O、零 streamlit、不 import src.data.*、不呼叫 AI。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from shared.ui2_contract.models import FieldState, JudgementState
from src.compute.health.four_axis_data_health import (
    AXIS_ACQUISITION,
    AXIS_CORRECTNESS,
    AXIS_FRESHNESS,
    AXIS_ONEBRAIN,
    AcquisitionAxis,
    CorrectnessAxis,
    FourAxisDataHealth,
    FreshnessAxis,
    OneBrainAxis,
)
from src.compute.health.four_axis_denominator_universe import DenominatorUniverse


@dataclass(frozen=True)
class PayloadProvenance:
    """呼叫端提供、原樣帶回的來源註記（不驗證、不解讀）。"""
    as_of: str | None = None
    source: str | None = None
    measured_commit: str | None = None


@dataclass(frozen=True)
class AxisCounts:
    """軸級計數。任何欄位為 None＝不可得（≠ 0）。ratio 只有 ④ 會有（① 不合成總比例）。"""
    denominator_count: int | None = None
    acquired_count: int | None = None
    missing_count: int | None = None
    valued_segment_count: int | None = None
    segment_count: int | None = None
    ratio: float | None = None


@dataclass(frozen=True)
class ItemStatus:
    """① 的逐來源列。"""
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
class ScopedAxisCounts:
    """②③ 的逐項計數。None＝不可得（≠ 0）。三者互不加總、不成比例／分數。out_of_scope 僅 ③。"""
    complete_count: int | None = None
    incomplete_count: int | None = None
    out_of_scope_count: int | None = None


@dataclass(frozen=True)
class FreshnessAxisCounts(ScopedAxisCounts):
    """③ 專用：於 complete 內再分 fresh／stale（D-QA-1403 SHOULD）。None＝不可得（≠ 0）；不是分數。"""
    fresh_count: int | None = None
    stale_count: int | None = None


@dataclass(frozen=True)
class CorrectnessItemStatus:
    record_id: str | None
    scope: str
    checked: str | None
    judgement: JudgementState | None
    missing_fields: tuple
    reasons: tuple
    as_of: str | None = None   # 逐項血緣透傳（缺＝None）
    source: str | None = None


@dataclass(frozen=True)
class FreshnessItemStatus:
    item_id: str | None
    scope: str
    field_state: FieldState | None
    judgement: JudgementState | None
    lag: int | None
    lag_unit: str | None
    reasons: tuple
    as_of: str | None = None   # 逐項資料日透傳（缺＝None）
    source: str | None = None  # 上游 FreshnessInput 無 source ⇒ 恆 None（GAP）


@dataclass(frozen=True)
class ScopedAxisStatus:
    """②③ 軸狀態。`scope` 必有；judgement None＝有逐項可讀（各 item 自述）。"""
    axis_id: str
    scope: str
    judgement: JudgementState | None
    reasons: tuple
    counts: ScopedAxisCounts
    items: tuple = ()


@dataclass(frozen=True)
class SegmentStatus:
    """④ 的逐段列。"""
    segment: str
    valued: bool
    withheld_reason: str | None
    source: str | None = None   # 逐段血緣透傳（缺＝None）
    as_of: str | None = None


@dataclass(frozen=True)
class UncoveredStatus:
    item: str
    status: str


@dataclass(frozen=True)
class SegmentProblemStatus:
    segment: str
    problem: str
    withheld_reason: str | None


@dataclass(frozen=True)
class AxisStatus:
    axis_id: str
    judgement: JudgementState | None
    reasons: tuple
    counts: AxisCounts
    items: tuple = ()                       # ①：ItemStatus
    unmatched_acquired_ids: tuple = ()      # ①
    segments: tuple = ()                    # ④：SegmentStatus
    scope: str | None = None                # ④
    uncovered_items: tuple = ()             # ④：UncoveredStatus
    segment_problems: tuple = ()            # ④：SegmentProblemStatus


@dataclass(frozen=True)
class ExclusionStatus:
    kind: str
    ref: str | int | None
    label: str | None
    reason: str


@dataclass(frozen=True)
class CandidateStatus:
    source_id: str
    name: str
    expected_count: int | None
    expected_count_status: str


@dataclass(frozen=True)
class UniverseStatus:
    """分母母集摘要。provided=False＝呼叫端未提供母集（≠ 母集為空）。"""
    provided: bool
    judgement: JudgementState | None
    reasons: tuple
    registry_total: int | None
    r2_row_total: int | None
    candidate_count: int | None
    exclusion_count: int | None
    exclusions_by_reason: tuple             # ((reason, n), ...)
    candidates: tuple                       # CandidateStatus
    exclusions: tuple                       # ExclusionStatus
    source_ref: str | None
    measured_commit: str | None


@dataclass(frozen=True)
class FourAxisStatusPayload:
    """四軸狀態 payload。⛔ 無總分／總燈／加權欄位。axes 固定順序：①②③④。"""
    axes: tuple
    denominator_universe: UniverseStatus
    provenance: PayloadProvenance

    def to_plain_dict(self) -> dict:
        return _plain(self)


# ── 內部：型別消毒（缺值→None，不補 0、不猜）────────────────────────────────
def _int_or_none(v: Any) -> int | None:
    return v if type(v) is int else None


def _str_or_none(v: Any) -> str | None:
    return v if isinstance(v, str) else None


REASON_RATIO_OUT_OF_RANGE = "ratio_out_of_range"


def _ratio_or_none(v: Any) -> float | None:
    """ratio 數學定義域 [0,1]（非門檻；0 與 1 合法）。非有限值或越界 ⇒ None（不夾值、不補 0）。
    AI2 工程裁定：ratio 定義域 [0,1]。"""
    return float(v) if type(v) is float and math.isfinite(v) and 0.0 <= v <= 1.0 else None


def _ratio_reason(v: Any) -> tuple:
    """有限但越界的 ratio ⇒ ("ratio_out_of_range",)；其餘（含非有限值）維持現行處置、不加碼。"""
    return (REASON_RATIO_OUT_OF_RANGE,) if (
        type(v) is float and math.isfinite(v) and not 0.0 <= v <= 1.0) else ()


def _reasons(v: Any) -> tuple:
    return tuple(r for r in v if isinstance(r, str)) if isinstance(v, (tuple, list)) else ()


def _acquisition_status(ax: AcquisitionAxis) -> AxisStatus:
    items = tuple(
        ItemStatus(
            source_id=_str_or_none(i.source_id), expected_count=_int_or_none(i.expected_count),
            acquired_count=_int_or_none(i.acquired_count), ratio=_ratio_or_none(i.ratio),
            missing_count=_int_or_none(i.missing_count), judgement=i.judgement,
            reasons=_reasons(i.reasons) + _ratio_reason(i.ratio), source_ref=_str_or_none(i.source_ref),
            measured_commit=_str_or_none(i.measured_commit),
        ) for i in ax.items
    )
    reliable = (
        len(items) > 0 and ax.judgement is None
        and all(i.judgement is None and i.expected_count is not None
                and i.acquired_count is not None and i.missing_count is not None for i in items)
    )
    counts = AxisCounts(
        denominator_count=sum(i.expected_count for i in items) if reliable else None,
        acquired_count=sum(i.acquired_count for i in items) if reliable else None,
        missing_count=sum(i.missing_count for i in items) if reliable else None,
    )
    return AxisStatus(
        axis_id=AXIS_ACQUISITION, judgement=ax.judgement, reasons=_reasons(ax.reasons),
        counts=counts, items=items,
        unmatched_acquired_ids=tuple(s for s in ax.unmatched_acquired_ids if isinstance(s, str)),
    )


def _undecided_status(axis_id: str, ax: Any) -> ScopedAxisStatus:
    """②③：不重算；沒有逐項（judgement 為 UNDETERMINABLE）時計數全 None（missing≠0）。"""
    if type(ax) is CorrectnessAxis:
        items = tuple(CorrectnessItemStatus(
            _str_or_none(i.record_id), i.scope, _str_or_none(i.checked), i.judgement,
            tuple(f for f in i.missing_fields if isinstance(f, str)), _reasons(i.reasons),
            _str_or_none(i.as_of), _str_or_none(i.source)) for i in ax.items)
        counts = ScopedAxisCounts(_int_or_none(ax.complete_count), _int_or_none(ax.incomplete_count), None)
    elif type(ax) is FreshnessAxis:
        items = tuple(FreshnessItemStatus(
            _str_or_none(i.item_id), i.scope, i.field_state, i.judgement, _int_or_none(i.lag),
            _str_or_none(i.lag_unit), _reasons(i.reasons),
            _str_or_none(i.as_of), _str_or_none(i.source)) for i in ax.items)
        counts = FreshnessAxisCounts(_int_or_none(ax.complete_count), _int_or_none(ax.incomplete_count),
                                     _int_or_none(ax.out_of_scope_count),
                                     _int_or_none(ax.fresh_count), _int_or_none(ax.stale_count))
    else:
        raise TypeError("②③ axis must be CorrectnessAxis or FreshnessAxis")
    return ScopedAxisStatus(axis_id=axis_id, scope=ax.scope, judgement=ax.judgement,
                            reasons=_reasons(ax.reasons), counts=counts, items=items)


def _onebrain_status(ax: OneBrainAxis) -> AxisStatus:
    valued = _int_or_none(ax.valued_count)
    total = _int_or_none(ax.total_count)
    ok = valued is not None and total is not None
    counts = AxisCounts(
        denominator_count=total if ok else None,
        acquired_count=valued, missing_count=(total - valued) if ok else None,
        valued_segment_count=valued, segment_count=total, ratio=_ratio_or_none(ax.ratio),
    )
    return AxisStatus(
        axis_id=AXIS_ONEBRAIN, judgement=ax.judgement,
        reasons=_reasons(ax.reasons) + _ratio_reason(ax.ratio), counts=counts,
        segments=tuple(SegmentStatus(s.segment, s.valued, _str_or_none(s.withheld_reason),
                                  _str_or_none(s.source), _str_or_none(s.as_of)) for s in ax.segments),
        scope=_str_or_none(ax.scope),
        uncovered_items=tuple(UncoveredStatus(u.item, u.status) for u in ax.uncovered_items),
        segment_problems=tuple(
            SegmentProblemStatus(p.segment, p.problem, _str_or_none(p.withheld_reason))
            for p in ax.segment_problems),
    )


def _universe_status(u: DenominatorUniverse | None) -> UniverseStatus:
    if u is None:
        return UniverseStatus(
            provided=False, judgement=None, reasons=(), registry_total=None, r2_row_total=None,
            candidate_count=None, exclusion_count=None, exclusions_by_reason=(),
            candidates=(), exclusions=(), source_ref=None, measured_commit=None)
    if type(u) is not DenominatorUniverse:
        raise TypeError("denominator_universe must be DenominatorUniverse or None")
    t = u.totals
    undetermined = u.judgement is not None
    return UniverseStatus(
        provided=True, judgement=u.judgement, reasons=_reasons(u.reasons),
        registry_total=_int_or_none(t.registry_total), r2_row_total=_int_or_none(t.r2_row_total),
        candidate_count=None if undetermined else _int_or_none(t.candidate_count),
        exclusion_count=None if undetermined else _int_or_none(t.exclusion_count),
        exclusions_by_reason=tuple((r, n) for r, n in t.exclusions_by_reason),
        candidates=tuple(CandidateStatus(c.source_id, c.name, _int_or_none(c.expected_count),
                                         c.expected_count_status) for c in u.candidates),
        exclusions=tuple(ExclusionStatus(
            e.kind, e.ref if type(e.ref) in (int, str) else None, _str_or_none(e.label), e.reason)
            for e in u.exclusions),
        source_ref=_str_or_none(u.source_ref), measured_commit=_str_or_none(u.measured_commit),
    )


def build_four_axis_status_payload(
    health: FourAxisDataHealth,
    denominator_universe: DenominatorUniverse | None = None,
    *,
    provenance: PayloadProvenance | None = None,
) -> FourAxisStatusPayload:
    """純組裝：不重算、不合成。型別錯誤直接 TypeError（不靜默吞）。"""
    if type(health) is not FourAxisDataHealth:
        raise TypeError("health must be FourAxisDataHealth")
    if provenance is not None and type(provenance) is not PayloadProvenance:
        raise TypeError("provenance must be PayloadProvenance or None")
    return FourAxisStatusPayload(
        axes=(
            _acquisition_status(health.acquisition),
            _undecided_status(AXIS_CORRECTNESS, health.correctness),
            _undecided_status(AXIS_FRESHNESS, health.freshness),
            _onebrain_status(health.onebrain),
        ),
        denominator_universe=_universe_status(denominator_universe),
        provenance=provenance if provenance is not None else PayloadProvenance(),
    )


def _plain(o: Any) -> Any:
    """dataclass／tuple／Enum → 純 dict／list／str／int／float／bool／None。"""
    if o is None or type(o) in (bool, int, float, str):
        return o
    if isinstance(o, (JudgementState, FieldState)):
        return o.value
    if hasattr(o, "__dataclass_fields__"):
        return {k: _plain(getattr(o, k)) for k in o.__dataclass_fields__}
    if isinstance(o, (tuple, list)):
        return [_plain(x) for x in o]
    raise TypeError(f"unsupported type in payload: {type(o).__name__}")


__all__ = [
    "PayloadProvenance", "AxisCounts", "ScopedAxisCounts", "CorrectnessItemStatus",
    "FreshnessItemStatus", "ScopedAxisStatus", "ItemStatus", "SegmentStatus", "UncoveredStatus",
    "SegmentProblemStatus", "AxisStatus", "ExclusionStatus", "CandidateStatus", "UniverseStatus",
    "FourAxisStatusPayload", "build_four_axis_status_payload",
]
