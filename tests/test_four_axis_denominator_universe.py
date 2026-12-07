"""四軸①分母候選母集：純函式單元＋對 DATA_REGISTRY／R2 清單的真實對帳（含突變測試）。"""
from __future__ import annotations

import ast
import dataclasses
import re
from pathlib import Path

import pytest

from src.compute.health import four_axis_denominator_universe as U
from src.compute.health.four_axis_data_health import (
    REASON_DENOMINATOR_MISSING, Denominator, assess_acquisition_axis,
)
from src.compute.health.four_axis_denominator_universe import (
    InventoryRow, build_denominator_candidates, to_denominators,
)

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PY = ROOT / "src" / "data" / "core" / "data_registry.py"
R2_MD = ROOT / "docs" / "vnext" / "R2_COVERAGE_INVENTORY_2026-12-06.md"


# ── 讀真實輸入（不 import src.data；registry 用 ast 取字面值）───────────────
def _load_registry() -> list:
    tree = ast.parse(REGISTRY_PY.read_text(encoding="utf-8"))
    for n in tree.body:
        tgt = n.target if isinstance(n, ast.AnnAssign) else (n.targets[0] if isinstance(n, ast.Assign) else None)
        if getattr(tgt, "id", None) == "DATA_REGISTRY":
            return ast.literal_eval(n.value)
    raise AssertionError("DATA_REGISTRY not found")


_ROW_RE = re.compile(r"^\| ([A-Z]\d{2}) \|")
_REF_RE = re.compile(r"#(\d+)(?:\s*[–-]\s*#?(\d+))?")


def _load_inventory() -> tuple:
    """回傳 (rows, declared)。只解析『## 2.』到『## 3.』之間的表；附錄 E1..E15 不在其中。"""
    txt = R2_MD.read_text(encoding="utf-8")
    sec2 = txt.split("## 2. 全站覆蓋清單")[1].split("\n## 3.")[0]
    rows = []
    for line in sec2.splitlines():
        m = _ROW_RE.match(line)
        if not m:
            continue
        cell = re.split(r"(?<!\\)\|", line)[2]       # 第二欄＝來源（registry 序號）
        ids: list = []
        for r in _REF_RE.finditer(cell):
            a = int(r.group(1))
            b = int(r.group(2) or a)
            ids.extend(range(a, b + 1))
        rows.append(InventoryRow(
            row_id=m.group(1), label=cell.strip(), registry_ids=tuple(sorted(set(ids))),
            outside_registry="登記外" in cell, not_data_source="非資料來源" in cell,
        ))
    sec3 = txt.split("\n## 3.")[1].split("\n## 4.")[0]
    total = int(re.search(r"^\| 列數（.*?）\s*\| (\d+) \|", sec3, re.M).group(1))
    reg_total = int(re.search(r"DATA_REGISTRY 登記數（ast） \| (\d+) \|", sec3).group(1))
    groups = re.search(r"列數（(.*?)）", sec3).group(1)
    expected_ids = set()
    for g in re.finditer(r"([A-Z])(\d{2})–\1(\d{2})", groups):
        for i in range(int(g.group(2)), int(g.group(3)) + 1):
            expected_ids.add(f"{g.group(1)}{i:02d}")
    return rows, {"total": total, "registry_total": reg_total, "ids": expected_ids,
                  "group_count": len(re.findall(r"[A-Z]\d{2}–", groups))}


def reconcile(registry: list, rows: list, declared: dict) -> list:
    """對帳；回傳問題清單（空＝全部一致）。"""
    problems = []
    ids = [r.row_id for r in rows]
    if len(rows) != declared["total"]:
        problems.append("row_count_mismatch")
    if set(ids) != declared["ids"] or len(set(ids)) != len(ids):
        problems.append("row_id_set_mismatch")
    if len(registry) != declared["registry_total"]:
        problems.append("registry_count_mismatch")
    uni = build_denominator_candidates(registry, rows, source_ref="t", measured_commit="c")
    if uni.judgement is not None:
        return problems + [f"undeterminable:{uni.reasons}"]
    # 76 筆各歸一處：候選或 registry 排除，且無遺漏
    cand = {c.registry_index for c in uni.candidates}
    excl_reg = {x.ref for x in uni.exclusions if x.kind == U.KIND_REGISTRY_ENTRY}
    if cand | excl_reg != set(range(len(registry))) or cand & excl_reg:
        problems.append("registry_partition_broken")
    if excl_reg:
        problems.append("registry_entries_excluded")           # 目前每筆都應對得到 R2 列
    if any(x.kind == U.KIND_R2_REFERENCE for x in uni.exclusions):
        problems.append("r2_reference_out_of_range")
    # 標登記外的列全數在排除清單且原因正確
    outside = {r.row_id for r in rows if r.outside_registry}
    got = {x.ref for x in uni.exclusions if x.reason == U.EXCL_R2_OUTSIDE_REGISTRY}
    if outside != got or outside != {r.row_id for r in rows if "登記外" in r.label}:
        problems.append("outside_registry_mismatch")
    return problems


@pytest.fixture(scope="module")
def real():
    reg = _load_registry()
    rows, declared = _load_inventory()
    return reg, rows, declared


# ── 真實對帳 ────────────────────────────────────────────────────────────
class TestRealReconcile:
    def test_declared_shape(self, real):
        reg, rows, declared = real
        assert len(rows) == declared["total"] == 61
        assert declared["group_count"] == 7 and len(reg) == declared["registry_total"] == 76
        assert {r.row_id[0] for r in rows} == set("ACMFENX")

    def test_reconcile_clean(self, real):
        assert reconcile(*real) == []

    def test_every_registry_entry_maps_or_is_excluded(self, real):
        reg, rows, _ = real
        uni = build_denominator_candidates(reg, rows, source_ref="r", measured_commit="m")
        assert uni.judgement is None
        assert len(uni.candidates) + sum(1 for x in uni.exclusions if x.kind == U.KIND_REGISTRY_ENTRY) == 76
        assert uni.totals.registry_total == 76 and uni.totals.r2_row_total == 61

    def test_outside_registry_rows_excluded_with_reason(self, real):
        reg, rows, _ = real
        uni = build_denominator_candidates(reg, rows)
        want = {r.row_id for r in rows if r.outside_registry}
        got = {x.ref for x in uni.exclusions if x.reason == U.EXCL_R2_OUTSIDE_REGISTRY}
        assert want == got and len(want) == 13
        # 非登記外、無序號的列另有各自原因（不被吞）
        assert {x.ref for x in uni.exclusions if x.reason == U.EXCL_R2_NOT_A_DATA_SOURCE} == {"X03"}
        assert {x.ref for x in uni.exclusions if x.reason == U.EXCL_R2_NO_REGISTRY_REFERENCE} == {"X06"}

    def test_shared_registry_entry_keeps_both_rows(self, real):
        reg, rows, _ = real
        uni = build_denominator_candidates(reg, rows)
        c13 = next(c for c in uni.candidates if c.registry_index == 13)
        assert c13.r2_row_ids == ("A10", "A11")

    def test_provenance_passthrough_and_no_invented_count(self, real):
        reg, rows, _ = real
        uni = build_denominator_candidates(reg, rows, source_ref="doc.md", measured_commit="abc")
        assert uni.source_ref == "doc.md" and uni.measured_commit == "abc"
        assert all(c.source_ref == "doc.md" and c.measured_commit == "abc" for c in uni.candidates)
        assert all(c.expected_count is None and c.expected_count_status == U.EXPECTED_COUNT_NOT_AVAILABLE
                   for c in uni.candidates)

    def test_feeds_assess_acquisition_as_undeterminable_not_zero(self, real):
        reg, rows, _ = real
        uni = build_denominator_candidates(reg, rows, source_ref="s", measured_commit="m")
        dens = to_denominators(uni)
        assert len(dens) == len(uni.candidates) and all(type(d) is Denominator for d in dens)
        axis = assess_acquisition_axis(dens, {d.source_id: 3 for d in dens})
        assert all(REASON_DENOMINATOR_MISSING in it.reasons and it.ratio is None for it in axis.items)

    def test_no_composite_score_field(self):
        names = {f.name for f in dataclasses.fields(U.DenominatorUniverse)}
        names |= {f.name for f in dataclasses.fields(U.UniverseTotals)}
        assert not any(k in n for n in names for k in ("score", "ratio", "percent", "completeness"))


# ── 突變：改輸入必須紅 ──────────────────────────────────────────────────
class TestMutationGoesRed:
    def test_drop_a_row(self, real):
        reg, rows, d = real
        assert "row_count_mismatch" in reconcile(reg, rows[:-1], d)

    def test_drop_row_that_solely_references_an_entry(self, real):
        reg, rows, d = real
        victim = next(r for r in rows if r.row_id == "A01")      # #11 僅此列引用
        p = reconcile(reg, [r for r in rows if r is not victim], d)
        assert "registry_entries_excluded" in p and "row_count_mismatch" in p

    def test_extra_row(self, real):
        reg, rows, d = real
        extra = InventoryRow("Z99", "extra", (0,))
        assert "row_count_mismatch" in reconcile(reg, rows + [extra], d)
        assert "row_id_set_mismatch" in reconcile(reg, rows + [extra], d)

    def test_serial_mismatch(self, real):
        reg, rows, d = real
        mutated = [dataclasses.replace(r, registry_ids=tuple(i + 200 for i in r.registry_ids)) if r.row_id == "A01" else r
                   for r in rows]
        p = reconcile(reg, mutated, d)
        assert "r2_reference_out_of_range" in p and "registry_entries_excluded" in p

    def test_outside_flag_removed(self, real):
        reg, rows, d = real
        mutated = [dataclasses.replace(r, outside_registry=False) if r.row_id == "A15" else r for r in rows]
        p = reconcile(reg, mutated, d)
        assert "outside_registry_mismatch" in p

    def test_registry_grows(self, real):
        reg, rows, d = real
        p = reconcile(reg + [{"name": "new"}], rows, d)
        assert "registry_count_mismatch" in p and "registry_entries_excluded" in p


# ── 純函式單元 ──────────────────────────────────────────────────────────
REG = [{"name": "a", "category": "c", "source": "s", "identifier": "i", "frequency": "daily"},
       {"name": "b"}, {"name": "c"}]


class TestUnit:
    @pytest.mark.parametrize("reg,inv,reason", [
        (None, [InventoryRow("A1", "x", (0,))], U.UNIV_REASON_REGISTRY_MISSING),
        ([], [InventoryRow("A1", "x", (0,))], U.UNIV_REASON_REGISTRY_MISSING),
        ("abc", [InventoryRow("A1", "x", (0,))], U.UNIV_REASON_REGISTRY_MISSING),
        (REG, None, U.UNIV_REASON_INVENTORY_MISSING),
        (REG, [], U.UNIV_REASON_INVENTORY_MISSING),
        (REG, [InventoryRow("A1", "x", (0,)), InventoryRow("A1", "y", (1,))], U.UNIV_REASON_DUPLICATE_ROW_ID),
    ])
    def test_missing_is_undeterminable_not_empty_universe(self, reg, inv, reason):
        u = build_denominator_candidates(reg, inv)
        assert u.judgement is U.UNDETERMINABLE and reason in u.reasons
        assert u.candidates == () and u.totals.candidate_count == 0
        assert u.totals.registry_total is None and to_denominators(u) == ()

    def test_basic_partition_and_reasons(self):
        rows = [
            InventoryRow("R1", "r1", (0, 1)),
            InventoryRow("R2", "r2", (), outside_registry=True),
            InventoryRow("R3", "r3", (), not_data_source=True),
            InventoryRow("R4", "r4", ()),
            InventoryRow("R5", "r5", (1,), outside_registry=True),
            InventoryRow("R6", "r6", (9,)),
        ]
        u = build_denominator_candidates(REG, rows)
        assert [c.registry_index for c in u.candidates] == [0, 1]
        by = {(x.kind, x.ref): x.reason for x in u.exclusions}
        assert by[(U.KIND_R2_ROW, "R2")] == U.EXCL_R2_OUTSIDE_REGISTRY
        assert by[(U.KIND_R2_ROW, "R3")] == U.EXCL_R2_NOT_A_DATA_SOURCE
        assert by[(U.KIND_R2_ROW, "R4")] == U.EXCL_R2_NO_REGISTRY_REFERENCE
        assert by[(U.KIND_R2_ROW, "R5")] == U.EXCL_R2_CONTRADICTORY_MARKERS
        assert by[(U.KIND_R2_REFERENCE, "R6#9")] == U.EXCL_R2_REFERENCE_OUT_OF_RANGE
        assert by[(U.KIND_REGISTRY_ENTRY, 2)] == U.EXCL_REGISTRY_NO_R2_ROW
        assert all(x.reason in U.EXCLUSION_REASONS for x in u.exclusions)
        assert dict(u.totals.exclusions_by_reason)[U.EXCL_R2_OUTSIDE_REGISTRY] == 1
        assert u.candidates[0].name == "a" and u.candidates[0].frequency == "daily"
        assert u.candidates[1].category is None            # 缺欄位＝None，不補值

    def test_invalid_items_are_excluded_not_dropped(self):
        u = build_denominator_candidates(
            [{"name": "a"}, "junk", {"name": ""}, {"x": 1}],
            [InventoryRow("R1", "r", (0, 1, 2, 3)), "junk", InventoryRow("R2", "r", (True,))])
        assert [c.registry_index for c in u.candidates] == [0]
        reasons = [x.reason for x in u.exclusions]
        assert reasons.count(U.EXCL_REGISTRY_ENTRY_INVALID) == 3
        assert reasons.count(U.EXCL_R2_ROW_INVALID) == 2      # "junk" 與 bool 序號
        assert u.totals.exclusion_count == len(u.exclusions)

    def test_exclusion_constants_distinct(self):
        assert len(set(U.EXCLUSION_REASONS)) == len(U.EXCLUSION_REASONS) == 8


class TestRegistryIndexBoundary:
    """R2 引用序號為 0-based：合法範圍 0..n_reg-1；index==n_reg 為越界（殺 `>=`→`>` 突變）。"""

    @pytest.mark.parametrize("delta,in_range", [(-1, True), (0, False), (1, False)])
    def test_boundary_around_n_reg(self, delta, in_range):
        n_reg = len(REG)
        idx = n_reg + delta
        u = build_denominator_candidates(REG, [InventoryRow("R1", "r", (idx,))])
        out = [x for x in u.exclusions
               if x.kind == U.KIND_R2_REFERENCE and x.reason == U.EXCL_R2_REFERENCE_OUT_OF_RANGE]
        cands = {c.registry_index for c in u.candidates}
        if in_range:
            assert out == [] and idx in cands
        else:
            assert [x.ref for x in out] == [f"R1#{idx}"] and idx not in cands
