"""B-FOURAXIS-L3-S2：四軸頁 L3 串接 `get_four_axis_page_vm` ＝ supply → plain dict → VM（端到端、純串接）。"""
from __future__ import annotations

import ast
from datetime import date
from pathlib import Path

import pytest

from shared.trading_days import CalendarSets
from shared.ui2_contract.models import FieldState, JudgementState
from src.compute.health.four_axis_data_health import CorrectnessRecord, FreshnessInput, SegmentInput
from src.services import four_axis_page_service as S
from src.services.four_axis_data_health_service import get_four_axis_status_supply
from src.services.four_axis_page_service import get_four_axis_page_vm
from src.services.ui2.four_axis_vm import FourAxisVM, build_four_axis_vm

TODAY = date(2026, 12, 7)
CAL = CalendarSets(closed=frozenset(), trading=frozenset(), unclassified=frozenset(),
                   covered_years=frozenset({2026}))
SEGS = [SegmentInput("market", True), SegmentInput("risk_cap", False, "not_loaded"),
        SegmentInput("holdings", True), SegmentInput("actions", True)]
RECS = [CorrectnessRecord(record_id="r1", source="FRED", as_of="2026-12-04", unit="pct",
                          currency="USD", rights_status="verified")]
FRESH = [FreshnessInput("a", "daily", date(2026, 12, 4), "twse"),
         FreshnessInput("b", "daily", date(2026, 11, 20), "twse")]

CASES = {
    "no_input": {},
    "freshness_fresh_and_stale": dict(freshness_items=FRESH, today=TODAY, calendar=CAL),
    "correctness_records": dict(correctness_records=RECS),
    "segments_with_withheld": dict(segments=SEGS),
    "all": dict(as_of="2026-12-07", measured_commit="abc1234", segments=SEGS, correctness_records=RECS,
                freshness_items=FRESH, today=TODAY, calendar=CAL),
}


def _manual(**kw):
    return build_four_axis_vm(get_four_axis_status_supply(**kw).to_plain_dict())


def _axis(vm, axis_id):
    return next(a for a in vm.axes if a.axis_id == axis_id)


@pytest.mark.parametrize("name", list(CASES))
def test_equals_manual_three_step_chain(name):
    kw = CASES[name]
    got = get_four_axis_page_vm(**kw)
    assert isinstance(got, FourAxisVM)
    assert got == _manual(**kw)
    assert got.to_plain_dict() == _manual(**kw).to_plain_dict()


def test_no_input_all_undeterminable():
    vm = get_four_axis_page_vm()
    assert len(vm.axes) == 4
    for a in vm.axes:
        assert a.summary.state is JudgementState.UNDETERMINABLE
    assert [g.code for g in vm.provenance.gaps] == ["as_of_not_provided", "measured_commit_not_provided"]


def test_freshness_fresh_and_stale_rows_flow_through():
    vm = get_four_axis_page_vm(**CASES["freshness_fresh_and_stale"])
    ax = _axis(vm, "freshness")
    # S3：producer 無「已核 policy 綁定」⇒ 不輸出符合時效／過期（舊：{OK, STALE}）
    assert {r.state for r in ax.rows} == {JudgementState.UNDETERMINABLE}
    assert all("freshness_policy_unbound" in [x.code for x in r.reasons] for r in ax.rows)


def test_correctness_never_passes_rights_unverified():
    vm = get_four_axis_page_vm(**CASES["correctness_records"])
    ax = _axis(vm, "correctness")
    assert ax.rows and all(r.state is JudgementState.UNDETERMINABLE for r in ax.rows)
    assert "rights_unverified" in [r.code for r in ax.reasons]


def test_onebrain_segments_with_withheld_reason():
    vm = get_four_axis_page_vm(**CASES["segments_with_withheld"])
    ax = _axis(vm, "onebrain_completeness")
    by = {r.row_id: r for r in ax.rows}
    assert by["risk_cap"].state is FieldState.MISSING
    assert "not_loaded" in [r.code for r in by["risk_cap"].reasons]
    assert by["market"].state is FieldState.OK


def test_provenance_passthrough():
    vm = get_four_axis_page_vm(as_of="2026-12-07", measured_commit="abc1234")
    assert vm.provenance.as_of == "2026-12-07" and vm.provenance.measured_commit == "abc1234"
    assert vm.provenance.gaps == ()


def test_does_not_swallow_exceptions():
    with pytest.raises(TypeError):
        get_four_axis_page_vm(as_of=123)                       # supply 的型別檢查原樣冒出
    with pytest.raises(TypeError):
        get_four_axis_page_vm(freshness_items=FRESH, today="2026-12-07")   # 有逐項而 today 非 date


def test_signature_is_keyword_only_passthrough():
    with pytest.raises(TypeError):
        get_four_axis_page_vm("2026-12-07")                    # type: ignore[misc]


def test_ast_imports_clean():
    tree = ast.parse(Path(S.__file__).read_text(encoding="utf-8"))
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods.append(n.module or "")
    for m in mods:
        assert not m.startswith(("src.ui2", "src.ui_v2", "streamlit")), m
        assert "decision_digest" not in m, m
        assert not m.startswith("src.data"), m
    assert "src.services.four_axis_data_health_service" in mods
    assert "src.services.ui2.four_axis_vm" in mods
