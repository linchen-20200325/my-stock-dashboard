"""四軸資料健康（src/compute/health/four_axis_data_health.py）單元測試。"""
from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

SEGMENTS = ("market", "risk_cap", "holdings", "actions")
WITHHELD_NOT_LOADED = "not_loaded"
WITHHELD_STALE = "stale"
from shared.ui2_contract.models import JudgementState
from src.compute.health import four_axis_data_health as m

MODULE_PATH = Path(m.__file__)


def _den(sid="s1", n=10, ref="docs/inv.md", commit="abc123"):
    return m.Denominator(sid, n, ref, commit)


def _seg(name, used=True, reason=None):
    return m.SegmentInput(name, used, None if used else reason)


def _cov(segs=None):
    """四段輸入（tuple）；名稱沿用舊 helper 以減少改動。"""
    if segs is None:
        segs = tuple(_seg(n) for n in SEGMENTS)
    return segs


def test_local_constants_match_digest_sidecar():
    from shared import decision_digest_coverage as dc
    assert m.SEGMENTS == dc.SEGMENTS
    assert m.WITHHELD_REASONS == dc.WITHHELD_REASONS


# ── ① 取得完整度 ─────────────────────────────────────────────────────
def test_acquisition_normal_ratio_and_provenance_roundtrip():
    r = m.assess_acquisition(_den(n=10), 7)
    assert r.judgement is None and r.ratio == 0.7 and r.missing_count == 3
    assert (r.source_ref, r.measured_commit) == ("docs/inv.md", "abc123")


def test_acquisition_full_is_one():
    assert m.assess_acquisition(_den(n=4), 4).ratio == 1.0


def test_true_zero_distinct_from_missing():
    zero = m.assess_acquisition(_den(n=5), 0)
    miss = m.assess_acquisition(_den(n=5), None)
    assert zero.ratio == 0.0 and zero.judgement is None and zero.missing_count == 5
    assert miss.ratio is None and miss.judgement is JudgementState.UNDETERMINABLE
    assert m.REASON_ACQUIRED_MISSING in miss.reasons
    assert zero != miss


@pytest.mark.parametrize("n,reason", [
    (0, m.REASON_DENOMINATOR_ZERO),
    (None, m.REASON_DENOMINATOR_MISSING),
    (-1, m.REASON_DENOMINATOR_INVALID),
    (2.5, m.REASON_DENOMINATOR_INVALID),
    (True, m.REASON_DENOMINATOR_INVALID),
    ("3", m.REASON_DENOMINATOR_INVALID),
])
def test_bad_denominator_is_undeterminable_not_zero(n, reason):
    r = m.assess_acquisition(_den(n=n), 0)
    assert r.judgement is JudgementState.UNDETERMINABLE
    assert r.ratio is None and r.missing_count is None
    assert reason in r.reasons


@pytest.mark.parametrize("a", [-1, 1.0, True, "1", float("nan")])
def test_bad_acquired_is_undeterminable(a):
    r = m.assess_acquisition(_den(n=5), a)
    assert r.judgement is JudgementState.UNDETERMINABLE and r.ratio is None
    assert m.REASON_ACQUIRED_INVALID in r.reasons


def test_acquired_exceeds_denominator_not_clamped():
    r = m.assess_acquisition(_den(n=5), 6)
    assert r.judgement is JudgementState.UNDETERMINABLE and r.ratio is None
    assert m.REASON_ACQUIRED_EXCEEDS_DENOMINATOR in r.reasons


def test_non_denominator_object_does_not_raise():
    r = m.assess_acquisition({"n": 3}, 1)
    assert r.judgement is JudgementState.UNDETERMINABLE
    assert m.REASON_INVALID_DENOMINATOR_OBJECT in r.reasons


def test_blank_source_id_invalid():
    r = m.assess_acquisition(_den(sid="  "), 1)
    assert m.REASON_INVALID_SOURCE_ID in r.reasons


@pytest.mark.parametrize("dens", [None, (), []])
def test_axis_empty_input_undeterminable(dens):
    ax = m.assess_acquisition_axis(dens, {"s1": 1})
    assert ax.items == () and ax.judgement is JudgementState.UNDETERMINABLE
    assert ax.reasons == (m.REASON_NO_DENOMINATORS,)


def test_axis_all_missing_none_acquired():
    ax = m.assess_acquisition_axis([_den("a"), _den("b")], None)
    assert all(i.judgement is JudgementState.UNDETERMINABLE and i.ratio is None for i in ax.items)


def test_axis_partial_missing_and_unmatched_reported():
    ax = m.assess_acquisition_axis([_den("a", 4), _den("b", 4)], {"a": 4, "zzz": 1})
    a, b = ax.items
    assert a.ratio == 1.0 and a.judgement is None
    assert b.ratio is None and b.judgement is JudgementState.UNDETERMINABLE
    assert ax.unmatched_acquired_ids == ("zzz",)


def test_axis_acquired_not_mapping():
    ax = m.assess_acquisition_axis([_den("a")], [1, 2])
    assert m.REASON_ACQUIRED_CONTAINER_INVALID in ax.items[0].reasons


def test_axis_duplicate_source_id_not_picked():
    ax = m.assess_acquisition_axis([_den("a", 4), _den("a", 8)], {"a": 4})
    assert all(m.REASON_DUPLICATE_SOURCE_ID in i.reasons for i in ax.items)


def test_axis_has_no_aggregate_ratio():
    ax = m.assess_acquisition_axis([_den("a", 4)], {"a": 4})
    names = {f.name for f in dataclasses.fields(ax)}
    assert not names & {"ratio", "score", "total", "overall"}


# ── ②③ 無逐筆輸入 → 無法判定（不造紀錄）──────────────────────────────
@pytest.mark.parametrize("fn,reason,scope", [
    (m.assess_correctness, m.REASON_RECORDS_MISSING, m.SCOPE_STRUCTURAL_ONLY),
    (m.assess_freshness, m.REASON_AS_OF_MISSING, m.SCOPE_DAILY_TRADING_DAY_ONLY)])
def test_axes_without_input_undeterminable(fn, reason, scope):
    for empty in (None, (), []):
        r = fn(empty)
        assert r.judgement is JudgementState.UNDETERMINABLE and r.reasons == (reason,)
        assert r.scope == scope and r.items == ()
        assert r.complete_count is None and r.incomplete_count is None  # missing ≠ 0
    assert fn(provenance={"x": 1}).provenance == {"x": 1}
    assert "PASS" not in repr(fn()).upper()


# ── ④ OneBrain 分析完整度 ────────────────────────────────────────────
def test_onebrain_all_four_valued():
    r = m.assess_onebrain_completeness(_cov())
    assert r.ratio == 1.0 and r.valued_count == 4 and r.judgement is None
    assert [s.segment for s in r.segments] == list(SEGMENTS)


def test_onebrain_withheld_reasons_kept_per_segment():
    segs = (_seg("market"), _seg("risk_cap", False, WITHHELD_STALE), _seg("holdings"),
            _seg("actions", False, WITHHELD_NOT_LOADED))
    r = m.assess_onebrain_completeness(_cov(segs))
    assert r.ratio == 0.5 and r.valued_count == 2
    got = {s.segment: (s.valued, s.withheld_reason) for s in r.segments}
    assert got["risk_cap"] == (False, WITHHELD_STALE)
    assert got["actions"] == (False, WITHHELD_NOT_LOADED)
    assert got["market"] == (True, None)


def test_onebrain_true_zero():
    segs = tuple(_seg(n, False, WITHHELD_NOT_LOADED) for n in SEGMENTS)
    r = m.assess_onebrain_completeness(_cov(segs))
    assert r.ratio == 0.0 and r.judgement is None and r.valued_count == 0


def test_onebrain_list_input_ok():
    assert m.assess_onebrain_completeness(list(_cov())).ratio == 1.0


def test_onebrain_none_or_wrong_type():
    assert m.assess_onebrain_completeness(None).reasons == (m.REASON_DIGEST_COVERAGE_MISSING,)
    r = m.assess_onebrain_completeness({"segments": ()})
    assert r.reasons == (m.REASON_DIGEST_COVERAGE_INVALID,)
    assert r.judgement is JudgementState.UNDETERMINABLE and r.ratio is None


def test_onebrain_missing_or_misordered_segments():
    short = tuple(_seg(n) for n in SEGMENTS[:3])
    assert m.assess_onebrain_completeness(_cov(short)).reasons == (m.REASON_SEGMENTS_INCOMPLETE,)
    swapped = tuple(_seg(n) for n in reversed(SEGMENTS))
    assert m.assess_onebrain_completeness(_cov(swapped)).reasons == (m.REASON_SEGMENTS_INCOMPLETE,)
    dup = tuple(_seg("market") for _ in SEGMENTS)
    assert m.assess_onebrain_completeness(_cov(dup)).judgement is JudgementState.UNDETERMINABLE


def test_onebrain_contradictory_segment_not_counted():
    bad = (m.SegmentInput("market", True, WITHHELD_STALE),) + tuple(
        _seg(n) for n in SEGMENTS[1:])
    r = m.assess_onebrain_completeness(_cov(bad))
    assert r.judgement is JudgementState.UNDETERMINABLE and r.reasons == (m.REASON_SEGMENT_INVALID,)
    unused_no_reason = (m.SegmentInput("market", False),) + tuple(_seg(n) for n in SEGMENTS[1:])
    assert m.assess_onebrain_completeness(_cov(unused_no_reason)).reasons == (m.REASON_SEGMENT_INVALID,)


# ── ④ 射程明示與逐段原因（新增欄位）──────────────────────────────────
_EXPECTED_UNCOVERED = ("evidence_read_status", "batch_completion",
                       "counter_evidence_coverage", "analysis_version_validity")


def _all_onebrain_results():
    segs_bad = (m.SegmentInput("market", True, WITHHELD_STALE),) + tuple(_seg(n) for n in SEGMENTS[1:])
    return [m.assess_onebrain_completeness(_cov()),
            m.assess_onebrain_completeness(_cov(tuple(_seg(n, False, WITHHELD_NOT_LOADED) for n in SEGMENTS))),
            m.assess_onebrain_completeness(None),
            m.assess_onebrain_completeness(_cov(segs_bad))]


def test_onebrain_scope_and_uncovered_items_always_present():
    for r in _all_onebrain_results():
        assert r.scope == "segment_valued_ratio_only"
        assert tuple(u.item for u in r.uncovered_items) == _EXPECTED_UNCOVERED
        assert all(u.status == "not_implemented" for u in r.uncovered_items)
        # 未實作：不得有比例／計數／通過欄位
        assert {f.name for f in dataclasses.fields(r.uncovered_items[0])} == {"item", "status"}
        assert "PASS" not in repr(r.uncovered_items).upper()
    assert m.ONEBRAIN_UNCOVERED_ITEMS == _EXPECTED_UNCOVERED


def test_onebrain_segment_problems_kept_when_axis_undeterminable():
    cases = [
        (m.SegmentInput("market", True, WITHHELD_STALE), "market", m.PROBLEM_USED_WITH_WITHHELD_REASON, WITHHELD_STALE),
        (m.SegmentInput("market", False), "market", m.PROBLEM_WITHHELD_REASON_MISSING, None),
        (m.SegmentInput("market", False, "bogus"), "market", m.PROBLEM_WITHHELD_REASON_INVALID, "bogus"),
        (m.SegmentInput("market", 1), "market", m.PROBLEM_USED_NOT_BOOL, None),
    ]
    for first, seg, prob, reason in cases:
        r = m.assess_onebrain_completeness(_cov((first,) + tuple(_seg(n) for n in SEGMENTS[1:])))
        assert r.judgement is JudgementState.UNDETERMINABLE and r.ratio is None
        assert r.reasons == (m.REASON_SEGMENT_INVALID,)
        assert r.segment_problems == (m.SegmentProblem(seg, prob, reason),)
    # 兩段同時矛盾 → 兩筆，依段序
    two = (m.SegmentInput("market", True, WITHHELD_STALE), _seg("risk_cap"),
           m.SegmentInput("holdings", False), _seg("actions"))
    r = m.assess_onebrain_completeness(_cov(two))
    assert [(p.segment, p.problem) for p in r.segment_problems] == [
        ("market", m.PROBLEM_USED_WITH_WITHHELD_REASON), ("holdings", m.PROBLEM_WITHHELD_REASON_MISSING)]


def test_onebrain_segment_problems_empty_when_not_segment_contradiction():
    assert m.assess_onebrain_completeness(_cov()).segment_problems == ()
    assert m.assess_onebrain_completeness(None).segment_problems == ()
    assert m.assess_onebrain_completeness(_cov(tuple(_seg(n) for n in SEGMENTS[:3]))).segment_problems == ()


def test_onebrain_new_fields_have_defaults_and_old_construction_works():
    r = m.OneBrainAxis(ratio=None, valued_count=None, total_count=4, segments=(),
                       judgement=JudgementState.UNDETERMINABLE, reasons=())
    assert r.scope == "segment_valued_ratio_only" and r.segment_problems == ()
    assert len(r.uncovered_items) == 4


def test_onebrain_existing_output_fields_unchanged():
    r = m.assess_onebrain_completeness(_cov())
    assert (r.ratio, r.valued_count, r.total_count, r.judgement, r.reasons) == (1.0, 4, 4, None, ())


# ── 組合：不合成 ─────────────────────────────────────────────────────
def test_four_axis_no_single_score_field():
    r = m.assess_four_axis_data_health([_den("a", 4)], {"a": 2}, _cov(), provenance="p")
    names = {f.name for f in dataclasses.fields(r)}
    assert names == {"acquisition", "correctness", "freshness", "onebrain"}
    for bad in ("score", "total", "overall", "light", "grade", "weighted"):
        assert bad not in names
    assert r.acquisition.items[0].ratio == 0.5 and r.onebrain.ratio == 1.0
    assert r.correctness.judgement is JudgementState.UNDETERMINABLE
    with pytest.raises(dataclasses.FrozenInstanceError):
        r.acquisition = None  # type: ignore[misc]


def test_results_are_frozen():
    for obj in (m.assess_acquisition(_den(), 1), m.assess_correctness(), m.assess_onebrain_completeness(_cov())):
        with pytest.raises(dataclasses.FrozenInstanceError):
            obj.judgement = None  # type: ignore[misc]


def test_no_new_state_enum_members():
    assert {x.name for x in JudgementState} == {"UNDETERMINABLE"}
    assert m.UNDETERMINABLE is JudgementState.UNDETERMINABLE


# ── 純度：AST ────────────────────────────────────────────────────────
def test_module_is_pure_by_ast():
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(n.module or "")
    forbidden = ("streamlit", "requests", "httpx", "urllib", "socket", "os", "io", "pathlib",
                 "subprocess", "src.data", "src.services", "src.ui", "infra", "repositories")
    for mod in mods:
        assert not any(mod == f or mod.startswith(f + ".") for f in forbidden), mod
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not any("decision_digest" in x for x in mods)
    assert "open" not in calls and "print" not in calls
