"""L3 Service — 資料與設定頁「四軸狀態 payload」供應者（R6）。

把 repo 內既有的兩份輸入組成 `FourAxisStatusPayload`，交給資料與設定頁顯示：
  * `DATA_REGISTRY`（L1 `src.data.core.data_registry`）— registry 條目；
  * R2 覆蓋清單 `docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md`（repo 內檔，以 repo 根相對路徑讀）。
判定與組裝全部重用 L2：`four_axis_denominator_universe`／`four_axis_data_health`／`four_axis_status_payload`。

行為界線（寫死）：
- ① 只做到母集列舉（候選與排除）。「已取得數」目前無可靠來源 ⇒ 傳 None ⇒ ① 各列判無法判定
  （原因碼由 L2 給），母集 totals 仍照實帶出。
- ② ③ 僅當呼叫端傳入逐筆紀錄（correctness_records／freshness_items）才評估；DATA_REGISTRY 無
  unit／currency／rights／as_of 欄、本服務不造紀錄 ⇒ 預設仍無法判定（records_missing／as_of_missing，L2 給）。
- ④ 需要 digest coverage 側車四段；目前無 production producer。`segments` 未提供 ⇒ ④ 無法判定
  （digest_coverage_missing，L2 給）。`segments` 為日後呼叫端預留，本輪不接。
- Fail Loud：R2 清單讀不到／表格形狀被破壞／與自述總數對不上／registry 缺 ⇒ 母集「無法判定」＋原因碼；
  不補 0、不吞例外成空母集、不回「成功但空」。
- provenance：source＝R2 清單的 repo 相對路徑；as_of／measured_commit 只由呼叫端傳入，
  本檔不跑 git、不讀時鐘；缺則 None，並在 `provenance_gaps` 逐項列出原因。
- 不新增門檻、不新增中文文案、不 import digest 家族、不 import streamlit、不連網、不呼叫 AI、不自建快取。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shared.ui2_contract.models import JudgementState
from src.compute.health.four_axis_data_health import assess_four_axis_data_health
from src.compute.health.four_axis_denominator_universe import (
    DenominatorUniverse,
    InventoryRow,
    UniverseTotals,
    build_denominator_candidates,
    to_denominators,
)
from src.compute.health.four_axis_status_payload import (
    FourAxisStatusPayload,
    PayloadProvenance,
    build_four_axis_status_payload,
)
from src.data.core.data_registry import DATA_REGISTRY

# ── 路徑常數（集中；測試以 monkeypatch 改 R2_INVENTORY_PATH）──────────────────
R2_INVENTORY_RELPATH = "docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md"
_REPO_ROOT = Path(__file__).resolve().parents[2]
R2_INVENTORY_PATH: Path = _REPO_ROOT / R2_INVENTORY_RELPATH

# ── 本服務自有的「母集無法判定」原因碼（機器碼，非文案、非狀態列舉）────────────
SVC_REASON_R2_UNREADABLE = "r2_inventory_unreadable"                # 檔不存在／不可讀／非 UTF-8
SVC_REASON_R2_SECTION_MISSING = "r2_section_missing"                # 找不到 §2 清單表或 §3 彙總節
SVC_REASON_R2_ROW_MALFORMED = "r2_row_malformed"                    # 列欄位不足／序號範圍倒置或超過登記數
SVC_REASON_R2_DECLARED_TOTALS_MISSING = "r2_declared_totals_missing"  # §3 的列數／登記數／列 ID 群組讀不到
SVC_REASON_R2_ROW_COUNT_MISMATCH = "r2_row_count_mismatch"          # 解析列數 ≠ 清單自述列數
SVC_REASON_R2_ROW_IDS_MISMATCH = "r2_row_ids_mismatch"              # 解析列 ID 集合 ≠ 清單自述 ID 群組
SVC_REASON_REGISTRY_COUNT_MISMATCH = "registry_count_mismatch"      # len(DATA_REGISTRY) ≠ 清單自述登記數

# ── provenance 缺漏原因 ───────────────────────────────────────────────────
GAP_AS_OF_NOT_PROVIDED = "as_of_not_provided"
GAP_MEASURED_COMMIT_NOT_PROVIDED = "measured_commit_not_provided"

_SEC2_HEAD = "## 2. 全站覆蓋清單"
_SEC3_HEAD = "\n## 3."
_SEC4_HEAD = "\n## 4."
_ROW_RE = re.compile(r"^\| ([A-Z]\d{2}) \|")
_REF_RE = re.compile(r"#(\d+)(?:\s*[–-]\s*#?(\d+))?")
_CELL_SPLIT = re.compile(r"(?<!\\)\|")
_TOTAL_RE = re.compile(r"^\| 列數（.*?）\s*\| (\d+) \|", re.M)
_REG_TOTAL_RE = re.compile(r"DATA_REGISTRY 登記數（ast） \| (\d+) \|")
_GROUPS_RE = re.compile(r"^\| 列數（(.*?)）", re.M)
_GROUP_RE = re.compile(r"([A-Z])(\d{2})–\1(\d{2})")


class _R2ParseError(Exception):
    """內部：R2 清單解析失敗，帶原因碼。不外洩給呼叫端（外部只看到 payload 的無法判定）。"""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class _Declared:
    row_total: int
    registry_total: int
    row_ids: frozenset


def _parse_declared(text: str) -> _Declared:
    if _SEC3_HEAD not in text or _SEC4_HEAD not in text:
        raise _R2ParseError(SVC_REASON_R2_SECTION_MISSING)
    sec3 = text.split(_SEC3_HEAD, 1)[1].split(_SEC4_HEAD, 1)[0]
    m_total, m_reg, m_groups = _TOTAL_RE.search(sec3), _REG_TOTAL_RE.search(sec3), _GROUPS_RE.search(sec3)
    if not (m_total and m_reg and m_groups):
        raise _R2ParseError(SVC_REASON_R2_DECLARED_TOTALS_MISSING)
    ids = set()
    for g in _GROUP_RE.finditer(m_groups.group(1)):
        lo, hi = int(g.group(2)), int(g.group(3))
        ids.update(f"{g.group(1)}{i:02d}" for i in range(lo, hi + 1))
    if not ids:
        raise _R2ParseError(SVC_REASON_R2_DECLARED_TOTALS_MISSING)
    return _Declared(int(m_total.group(1)), int(m_reg.group(1)), frozenset(ids))


def _parse_rows(text: str, declared: _Declared) -> list:
    if _SEC2_HEAD not in text or _SEC3_HEAD not in text:
        raise _R2ParseError(SVC_REASON_R2_SECTION_MISSING)
    sec2 = text.split(_SEC2_HEAD, 1)[1].split(_SEC3_HEAD, 1)[0]
    rows: list = []
    for line in sec2.splitlines():
        m = _ROW_RE.match(line)
        if not m:
            continue
        parts = _CELL_SPLIT.split(line)
        if len(parts) < 4:                       # 前導空、ID、來源、…（至少要有第二欄）
            raise _R2ParseError(SVC_REASON_R2_ROW_MALFORMED)
        cell = parts[2]
        ids: set = set()
        for r in _REF_RE.finditer(cell):
            a = int(r.group(1))
            b = int(r.group(2)) if r.group(2) is not None else a
            if b < a or (b - a + 1) > declared.registry_total:
                raise _R2ParseError(SVC_REASON_R2_ROW_MALFORMED)
            ids.update(range(a, b + 1))
        rows.append(InventoryRow(
            row_id=m.group(1), label=cell.strip(), registry_ids=tuple(sorted(ids)),
            outside_registry="登記外" in cell, not_data_source="非資料來源" in cell,
        ))
    if len(rows) != declared.row_total:
        raise _R2ParseError(SVC_REASON_R2_ROW_COUNT_MISMATCH)
    if {r.row_id for r in rows} != declared.row_ids:
        raise _R2ParseError(SVC_REASON_R2_ROW_IDS_MISMATCH)
    return rows


def parse_r2_inventory(text: Any) -> tuple:
    """解析 R2 清單全文 → (InventoryRow tuple, 自述登記數)。失敗 raise `_R2ParseError`（內部用）。"""
    if not isinstance(text, str):
        raise _R2ParseError(SVC_REASON_R2_UNREADABLE)
    declared = _parse_declared(text)
    return tuple(_parse_rows(text, declared)), declared.registry_total


def _registry_len(registry: Any) -> int | None:
    try:
        return len(registry) if registry is not None and not isinstance(registry, (str, bytes)) else None
    except TypeError:
        return None


def _undetermined_universe(reasons: tuple, *, registry: Any, r2_row_total: int | None,
                           measured_commit: str | None) -> DenominatorUniverse:
    return DenominatorUniverse(
        judgement=JudgementState.UNDETERMINABLE, reasons=reasons, candidates=(), exclusions=(),
        totals=UniverseTotals(_registry_len(registry), r2_row_total, 0, 0, ()),
        source_ref=R2_INVENTORY_RELPATH, measured_commit=measured_commit,
    )


def build_denominator_universe(*, measured_commit: str | None = None) -> DenominatorUniverse:
    """讀 R2 清單＋DATA_REGISTRY → 母集。任何讀取／形狀問題 ⇒ 無法判定＋原因碼（不 raise、不回空成功）。"""
    registry = DATA_REGISTRY
    try:
        text = R2_INVENTORY_PATH.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return _undetermined_universe((SVC_REASON_R2_UNREADABLE,), registry=registry,
                                      r2_row_total=None, measured_commit=measured_commit)
    try:
        rows, declared_registry_total = parse_r2_inventory(text)
    except _R2ParseError as e:
        return _undetermined_universe((e.reason,), registry=registry, r2_row_total=None,
                                      measured_commit=measured_commit)
    n_reg = _registry_len(registry)
    if n_reg is not None and n_reg > 0 and n_reg != declared_registry_total:
        return _undetermined_universe((SVC_REASON_REGISTRY_COUNT_MISMATCH,), registry=registry,
                                      r2_row_total=len(rows), measured_commit=measured_commit)
    return build_denominator_candidates(
        registry, rows, source_ref=R2_INVENTORY_RELPATH, measured_commit=measured_commit)


@dataclass(frozen=True)
class FourAxisStatusSupply:
    """供應結果：payload ＋ provenance 缺漏原因（缺 as_of／measured_commit 時逐項列出）。"""
    payload: FourAxisStatusPayload
    provenance_gaps: tuple

    def to_plain_dict(self) -> dict:
        return {"payload": self.payload.to_plain_dict(), "provenance_gaps": list(self.provenance_gaps)}


def get_four_axis_status_supply(
    *,
    as_of: str | None = None,
    measured_commit: str | None = None,
    segments: Any = None,
    correctness_records: Any = None,
    freshness_items: Any = None,
    today: Any = None,          # date（台北當日；有 freshness_items 時必填）
    calendar: Any = None,       # shared.trading_days.CalendarSets | None
) -> FourAxisStatusSupply:
    """資料與設定頁用：組出四軸狀態 payload。

    `as_of`／`measured_commit` 由呼叫端傳入（本檔不跑 git、不讀時鐘）；`segments` 為 ④ 的
    `SegmentInput` 四段（日後 producer 接上才傳；None ⇒ ④ 無法判定）。
    ②③ 的 `correctness_records`／`freshness_items`（＋`today`／`calendar`）只有呼叫端傳入才評估；
    本函式不自行造紀錄（None ⇒ ②③ 無法判定）。
    """
    for name, v in (("as_of", as_of), ("measured_commit", measured_commit)):
        if v is not None and not isinstance(v, str):
            raise TypeError(f"{name} must be str or None")
    universe = build_denominator_universe(measured_commit=measured_commit)
    # ① 已取得數：目前無可靠來源 → None（不補 0）。無法判定的母集 to_denominators 回空 tuple。
    health = assess_four_axis_data_health(
        to_denominators(universe), None, segments, correctness_records=correctness_records,
        freshness_items=freshness_items, today=today, calendar=calendar)
    payload = build_four_axis_status_payload(
        health, universe,
        provenance=PayloadProvenance(as_of=as_of, source=R2_INVENTORY_RELPATH,
                                     measured_commit=measured_commit),
    )
    gaps = tuple(
        g for g, missing in ((GAP_AS_OF_NOT_PROVIDED, as_of is None),
                             (GAP_MEASURED_COMMIT_NOT_PROVIDED, measured_commit is None)) if missing)
    return FourAxisStatusSupply(payload=payload, provenance_gaps=gaps)


__all__ = [
    "R2_INVENTORY_RELPATH", "R2_INVENTORY_PATH",
    "SVC_REASON_R2_UNREADABLE", "SVC_REASON_R2_SECTION_MISSING", "SVC_REASON_R2_ROW_MALFORMED",
    "SVC_REASON_R2_DECLARED_TOTALS_MISSING", "SVC_REASON_R2_ROW_COUNT_MISMATCH",
    "SVC_REASON_R2_ROW_IDS_MISMATCH", "SVC_REASON_REGISTRY_COUNT_MISMATCH",
    "GAP_AS_OF_NOT_PROVIDED", "GAP_MEASURED_COMMIT_NOT_PROVIDED",
    "FourAxisStatusSupply", "build_denominator_universe", "get_four_axis_status_supply",
]
