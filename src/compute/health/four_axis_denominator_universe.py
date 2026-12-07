"""src/compute/health/four_axis_denominator_universe.py — 四軸①分母候選母集（L2 純函式，R2-FOURAXIS-DENOM）。

只「列舉＋出處」：把呼叫端傳入的 DATA_REGISTRY 條目與 R2 覆蓋清單列，整理成
  - 候選（registry 條目，且至少被一個 R2 列引用）；
  - 排除項（每一筆附封閉常數原因）。
**不裁**哪些該算進分母、**不定**門檻、不改既有八項、不接 UI、不合成單一「完整度」分數。

硬界：
- 零 I/O、零 streamlit、不 import src.data.*：registry 與 R2 列一律由呼叫端傳入（對帳由測試完成）。
- missing ≠ 0：容器缺／空／型別錯 → 結果 judgement=UNDETERMINABLE＋原因，絕不回「空母集＝0 個分母」。
- 不新增狀態列舉：重用 `JudgementState.UNDETERMINABLE`；原因與排除原因皆為本檔字串常數。
- expected_count 不編造：registry／R2 列沒有可靠的「應有數量」欄位 ⇒ 一律 None（＝分母未知），
  轉成 `Denominator` 後由 `assess_acquisition` 判為 denominator_missing（無法判定）。
- provenance（source_ref／measured_commit）由呼叫端傳入、原樣帶回，不驗證、不解讀。
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from shared.ui2_contract.models import JudgementState
from src.compute.health.four_axis_data_health import Denominator

UNDETERMINABLE: JudgementState = JudgementState.UNDETERMINABLE

# ── 整體無法判定的原因 ────────────────────────────────────────────────
UNIV_REASON_REGISTRY_MISSING = "registry_missing"            # None／非序列／空
UNIV_REASON_INVENTORY_MISSING = "inventory_missing"          # None／非序列／空
UNIV_REASON_DUPLICATE_ROW_ID = "duplicate_row_id"            # R2 列 ID 重複（母集歸屬不明）

# ── 排除原因（封閉常數）──────────────────────────────────────────────
EXCL_R2_OUTSIDE_REGISTRY = "outside_registry"                # R2 列標「登記外」
EXCL_R2_NOT_A_DATA_SOURCE = "not_a_data_source"              # R2 列自述非資料來源
EXCL_R2_NO_REGISTRY_REFERENCE = "no_registry_reference"      # 無 registry 序號、也沒被標登記外／非資料來源
EXCL_R2_CONTRADICTORY_MARKERS = "contradictory_markers"      # 同列既標登記外／非資料來源、又帶 registry 序號
EXCL_R2_REFERENCE_OUT_OF_RANGE = "reference_out_of_range"    # R2 列引用的序號不在 registry 範圍
EXCL_R2_ROW_INVALID = "r2_row_invalid"                       # R2 列物件欄位缺／型別錯
EXCL_REGISTRY_NO_R2_ROW = "registry_entry_without_r2_row"    # registry 條目沒有任何 R2 列引用
EXCL_REGISTRY_ENTRY_INVALID = "registry_entry_invalid"       # registry 條目非 Mapping 或缺 name

EXCLUSION_REASONS: tuple = (
    EXCL_R2_OUTSIDE_REGISTRY, EXCL_R2_NOT_A_DATA_SOURCE, EXCL_R2_NO_REGISTRY_REFERENCE,
    EXCL_R2_CONTRADICTORY_MARKERS, EXCL_R2_REFERENCE_OUT_OF_RANGE, EXCL_R2_ROW_INVALID,
    EXCL_REGISTRY_NO_R2_ROW, EXCL_REGISTRY_ENTRY_INVALID,
)

KIND_R2_ROW = "r2_row"
KIND_REGISTRY_ENTRY = "registry_entry"
KIND_R2_REFERENCE = "r2_reference"

#: expected_count 為何是 None（registry／R2 列皆無可靠的「應有數量」欄位）。
EXPECTED_COUNT_NOT_AVAILABLE = "no_reliable_field"

SOURCE_ID_PREFIX = "registry:"


@dataclass(frozen=True)
class InventoryRow:
    """R2 清單的一列（呼叫端解析後傳入）。registry_ids 為 DATA_REGISTRY 0 起算序號。"""
    row_id: str
    label: str
    registry_ids: tuple = ()
    outside_registry: bool = False
    not_data_source: bool = False


@dataclass(frozen=True)
class DenominatorCandidate:
    registry_index: int
    name: str
    category: str | None
    source: str | None
    identifier: str | None
    frequency: str | None
    r2_row_ids: tuple
    expected_count: int | None          # 恆 None：不編數字
    expected_count_status: str
    source_ref: str | None
    measured_commit: str | None

    @property
    def source_id(self) -> str:
        return f"{SOURCE_ID_PREFIX}{self.registry_index}"


@dataclass(frozen=True)
class Exclusion:
    kind: str                # KIND_*
    ref: Any                 # r2_row→row_id；registry_entry→序號；r2_reference→"row_id#idx"
    label: str | None
    reason: str              # EXCL_*


@dataclass(frozen=True)
class UniverseTotals:
    registry_total: int | None
    r2_row_total: int | None
    candidate_count: int
    exclusion_count: int
    exclusions_by_reason: tuple      # ((reason, n), ...)，依 EXCLUSION_REASONS 順序，只列 n>0


@dataclass(frozen=True)
class DenominatorUniverse:
    judgement: JudgementState | None     # None＝可列舉；UNDETERMINABLE＝無法判定（此時 candidates／exclusions 為空）
    reasons: tuple
    candidates: tuple
    exclusions: tuple
    totals: UniverseTotals
    source_ref: str | None
    measured_commit: str | None


def _is_int(v: Any) -> bool:
    return type(v) is int


def _is_seq(v: Any) -> bool:
    return isinstance(v, Sequence) and not isinstance(v, (str, bytes))


def _opt_str(v: Any) -> str | None:
    return v if isinstance(v, str) else None


def _undetermined(reasons: tuple, source_ref: Any, measured_commit: Any) -> DenominatorUniverse:
    return DenominatorUniverse(
        judgement=UNDETERMINABLE, reasons=reasons, candidates=(), exclusions=(),
        totals=UniverseTotals(None, None, 0, 0, ()),
        source_ref=source_ref, measured_commit=measured_commit,
    )


def _row_ok(r: Any) -> bool:
    return (
        type(r) is InventoryRow and isinstance(r.row_id, str) and r.row_id != ""
        and isinstance(r.label, str) and _is_seq(r.registry_ids)
        and all(_is_int(i) and i >= 0 for i in r.registry_ids)
        and type(r.outside_registry) is bool and type(r.not_data_source) is bool
    )


def build_denominator_candidates(
    registry_entries: Any,
    inventory_rows: Any,
    *,
    source_ref: str | None = None,
    measured_commit: str | None = None,
) -> DenominatorUniverse:
    """①分母候選母集：列舉＋出處＋排除原因。不裁、不算分數。"""
    reasons: list = []
    if not _is_seq(registry_entries) or len(registry_entries) == 0:
        reasons.append(UNIV_REASON_REGISTRY_MISSING)
    if not _is_seq(inventory_rows) or len(inventory_rows) == 0:
        reasons.append(UNIV_REASON_INVENTORY_MISSING)
    if reasons:
        return _undetermined(tuple(reasons), source_ref, measured_commit)

    ids = [r.row_id for r in inventory_rows if type(r) is InventoryRow and isinstance(r.row_id, str)]
    if len(ids) != len(set(ids)):
        return _undetermined((UNIV_REASON_DUPLICATE_ROW_ID,), source_ref, measured_commit)

    n_reg = len(registry_entries)
    exclusions: list = []
    refs: dict = {}                       # registry_index -> [row_id, ...]（依輸入順序）

    for pos, r in enumerate(inventory_rows):
        if not _row_ok(r):
            rid = r.row_id if type(r) is InventoryRow and isinstance(r.row_id, str) else f"#pos{pos}"
            exclusions.append(Exclusion(KIND_R2_ROW, rid, None, EXCL_R2_ROW_INVALID))
            continue
        if (r.outside_registry or r.not_data_source) and len(r.registry_ids) > 0:
            exclusions.append(Exclusion(KIND_R2_ROW, r.row_id, r.label, EXCL_R2_CONTRADICTORY_MARKERS))
            continue
        if r.outside_registry:
            exclusions.append(Exclusion(KIND_R2_ROW, r.row_id, r.label, EXCL_R2_OUTSIDE_REGISTRY))
            continue
        if r.not_data_source:
            exclusions.append(Exclusion(KIND_R2_ROW, r.row_id, r.label, EXCL_R2_NOT_A_DATA_SOURCE))
            continue
        if len(r.registry_ids) == 0:
            exclusions.append(Exclusion(KIND_R2_ROW, r.row_id, r.label, EXCL_R2_NO_REGISTRY_REFERENCE))
            continue
        for i in r.registry_ids:
            if i >= n_reg:
                exclusions.append(
                    Exclusion(KIND_R2_REFERENCE, f"{r.row_id}#{i}", r.label, EXCL_R2_REFERENCE_OUT_OF_RANGE))
                continue
            lst = refs.setdefault(i, [])
            if r.row_id not in lst:
                lst.append(r.row_id)

    candidates: list = []
    for idx, e in enumerate(registry_entries):
        if not isinstance(e, Mapping) or not isinstance(e.get("name"), str) or e.get("name") == "":
            exclusions.append(Exclusion(KIND_REGISTRY_ENTRY, idx, None, EXCL_REGISTRY_ENTRY_INVALID))
            continue
        rows = refs.get(idx)
        if not rows:
            exclusions.append(Exclusion(KIND_REGISTRY_ENTRY, idx, e["name"], EXCL_REGISTRY_NO_R2_ROW))
            continue
        candidates.append(DenominatorCandidate(
            registry_index=idx, name=e["name"],
            category=_opt_str(e.get("category")), source=_opt_str(e.get("source")),
            identifier=_opt_str(e.get("identifier")), frequency=_opt_str(e.get("frequency")),
            r2_row_ids=tuple(rows), expected_count=None,
            expected_count_status=EXPECTED_COUNT_NOT_AVAILABLE,
            source_ref=source_ref, measured_commit=measured_commit,
        ))

    by_reason = tuple(
        (rs, n) for rs in EXCLUSION_REASONS
        if (n := sum(1 for x in exclusions if x.reason == rs)) > 0
    )
    return DenominatorUniverse(
        judgement=None, reasons=(), candidates=tuple(candidates), exclusions=tuple(exclusions),
        totals=UniverseTotals(n_reg, len(inventory_rows), len(candidates), len(exclusions), by_reason),
        source_ref=source_ref, measured_commit=measured_commit,
    )


def candidate_to_denominator(c: DenominatorCandidate) -> Denominator:
    """只轉換；expected_count 恆為 None（分母未知），不替呼叫端決定。"""
    return Denominator(
        source_id=c.source_id, expected_count=c.expected_count,
        source_ref=c.source_ref, measured_commit=c.measured_commit,
    )


def to_denominators(universe: DenominatorUniverse) -> tuple:
    """候選 → Denominator tuple，可直接餵 `assess_acquisition_axis`。無法判定的母集回空 tuple（呼叫端須先看 judgement）。"""
    return tuple(candidate_to_denominator(c) for c in universe.candidates)


__all__ = [
    "UNDETERMINABLE", "UNIV_REASON_REGISTRY_MISSING", "UNIV_REASON_INVENTORY_MISSING",
    "UNIV_REASON_DUPLICATE_ROW_ID", "EXCL_R2_OUTSIDE_REGISTRY", "EXCL_R2_NOT_A_DATA_SOURCE",
    "EXCL_R2_NO_REGISTRY_REFERENCE", "EXCL_R2_CONTRADICTORY_MARKERS", "EXCL_R2_REFERENCE_OUT_OF_RANGE",
    "EXCL_R2_ROW_INVALID", "EXCL_REGISTRY_NO_R2_ROW", "EXCL_REGISTRY_ENTRY_INVALID", "EXCLUSION_REASONS",
    "KIND_R2_ROW", "KIND_REGISTRY_ENTRY", "KIND_R2_REFERENCE", "EXPECTED_COUNT_NOT_AVAILABLE",
    "SOURCE_ID_PREFIX", "InventoryRow", "DenominatorCandidate", "Exclusion", "UniverseTotals",
    "DenominatorUniverse", "build_denominator_candidates", "candidate_to_denominator", "to_denominators",
]
