"""四軸資料健康（src/compute/health/four_axis_data_health.py）單元測試。"""
from __future__ import annotations

import ast
import dataclasses
from datetime import date
from pathlib import Path

import pytest

from shared.decision_digest_coverage import (
    COVERAGE_SCHEMA_VERSION,
    SEGMENTS,
    WITHHELD_NOT_LOADED,
    WITHHELD_STALE,
    DigestCoverage,
    SegmentEvidence,
)
from shared.ui2_contract.models import JudgementState
from src.compute.health import four_axis_data_health as m

MODULE_PATH = Path(m.__file__)


def _den(sid="s1", n=10, ref="docs/inv.md", commit="abc123"):
    return m.Denominator(sid, n, ref, commit)


def _seg(name, used=True, reason=None):
    if used:
        return SegmentEvidence(name, True, "src", date(2026, 12, 1), None)
    return SegmentEvidence(name, False, None, None, reason)


def _cov(segs=None):
    if segs is None:
        segs = tuple(_seg(n) for n in SEGMENTS)
    return DigestCoverage(
        actions_total_eligible=0, actions_shown=0, actions_omitted_count=0, actions_max=_max(),
        excluded_invalid_rows=0, unkeyed_held_count=0, station_rows_unmatched=0,
        holdings_without_station_row=0, station_non_mapping_rows=0, holdings_non_mapping_rows=0,
        unrecognized_action_code_rows=0, duplicate_station_ticker_rows=0,
        digest_holdings_available=True, digest_actions_available=True, segments=segs,
        schema_version=COVERAGE_SCHEMA_VERSION)


def _max():
    from shared.decision_digest import MAX_ACTIONS
    return MAX_ACTIONS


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


# ── ②③ 恆為無法判定 ─────────────────────────────────────────────────
@pytest.mark.parametrize("fn", [m.assess_correctness, m.assess_freshness])
def test_undecided_axes_constant(fn):
    base = fn()
    for prov in (None, {"x": 1}, "whatever", 0):
        r = fn(provenance=prov)
        assert r.judgement is JudgementState.UNDETERMINABLE
        assert r.reasons == (m.REASON_THRESHOLD_NOT_DECIDED,)
        assert r.provenance == prov
        assert (r.axis, r.judgement, r.reasons) == (base.axis, base.judgement, base.reasons)
    text = repr(base).upper()
    assert "PASS" not in text
    assert {f.name for f in dataclasses.fields(base)} == {"axis", "judgement", "reasons", "provenance"}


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
    assert m.assess_onebrain_completeness(_cov(list(_cov().segments))).judgement is JudgementState.UNDETERMINABLE


def test_onebrain_contradictory_segment_not_counted():
    bad = (SegmentEvidence("market", True, "s", date(2026, 12, 1), WITHHELD_STALE),) + tuple(
        _seg(n) for n in SEGMENTS[1:])
    r = m.assess_onebrain_completeness(_cov(bad))
    assert r.judgement is JudgementState.UNDETERMINABLE and r.reasons == (m.REASON_SEGMENT_INVALID,)
    unused_no_reason = (SegmentEvidence("market", False),) + tuple(_seg(n) for n in SEGMENTS[1:])
    assert m.assess_onebrain_completeness(_cov(unused_no_reason)).reasons == (m.REASON_SEGMENT_INVALID,)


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
    assert "open" not in calls and "print" not in calls
