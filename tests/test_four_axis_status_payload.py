"""四軸狀態 payload（R6）：純組裝、不合成、missing≠0、JSON 可序列化、含突變測試。"""
from __future__ import annotations

import dataclasses
import json

import pytest

from shared.ui2_contract.models import JudgementState
from src.compute.health import four_axis_status_payload as P
from src.compute.health.four_axis_data_health import (
    AXIS_ACQUISITION, AXIS_CORRECTNESS, AXIS_FRESHNESS, AXIS_ONEBRAIN,
    REASON_AS_OF_MISSING, REASON_RECORDS_MISSING, Denominator, SegmentInput, assess_four_axis_data_health,
)
from src.compute.health.four_axis_denominator_universe import (
    InventoryRow, build_denominator_candidates,
)
from src.compute.health.four_axis_status_payload import (
    PayloadProvenance, build_four_axis_status_payload,
)

FORBIDDEN_KEYS = {"score", "total_score", "overall", "weighted", "weight", "composite",
                  "light", "grade", "summary_ratio", "total_ratio", "overall_ratio"}
U = JudgementState.UNDETERMINABLE.value
GOOD_SEGS = [SegmentInput("market", True), SegmentInput("risk_cap", True),
             SegmentInput("holdings", True), SegmentInput("actions", True)]
PROV = PayloadProvenance(as_of="2026-12-07", source="unit", measured_commit="abc1234")


def _health(dens, acquired, segs=None):
    return assess_four_axis_data_health(dens, acquired, segs)


def _plain(dens, acquired, segs=None, universe=None, prov=PROV):
    return build_four_axis_status_payload(_health(dens, acquired, segs), universe, provenance=prov).to_plain_dict()


def _walk_keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk_keys(v)


def _axis(d, axis_id):
    return next(a for a in d["axes"] if a["axis_id"] == axis_id)


def check_invariants(d):
    """突變測試共用的不變量檢查：違反即 AssertionError。"""
    assert not (set(_walk_keys(d)) & FORBIDDEN_KEYS), "出現總分類欄位"
    for ax, rs in ((AXIS_CORRECTNESS, REASON_RECORDS_MISSING), (AXIS_FRESHNESS, REASON_AS_OF_MISSING)):
        a = _axis(d, ax)
        assert a["judgement"] == U and a["reasons"] == [rs]
    for it in _axis(d, AXIS_ACQUISITION)["items"]:
        if it["judgement"] == U:
            assert it["ratio"] is None and it["missing_count"] is None, "無法判定卻有數字"
    ob = _axis(d, AXIS_ONEBRAIN)
    assert [u["item"] for u in ob["uncovered_items"]], "uncovered_items 被拿掉"
    json.dumps(d)


# ── 基本結構 ─────────────────────────────────────────────────────────
def test_axes_order_and_no_total_fields():
    d = _plain([Denominator("a", 10)], {"a": 4}, GOOD_SEGS)
    assert [a["axis_id"] for a in d["axes"]] == [AXIS_ACQUISITION, AXIS_CORRECTNESS, AXIS_FRESHNESS, AXIS_ONEBRAIN]
    assert set(d) == {"axes", "denominator_universe", "provenance"}
    assert not (set(_walk_keys(d)) & FORBIDDEN_KEYS)
    for f in dataclasses.fields(P.FourAxisStatusPayload):
        assert f.name not in FORBIDDEN_KEYS
    for cls in (P.AxisStatus, P.AxisCounts):
        assert not ({f.name for f in dataclasses.fields(cls)} & FORBIDDEN_KEYS)


def test_json_roundtrip_equal():
    d = _plain([Denominator("a", 10, "ref", "c1"), Denominator("b", None)], {"a": 4}, GOOD_SEGS)
    assert json.loads(json.dumps(d)) == d


def test_provenance_echoed_verbatim():
    d = _plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS)
    assert d["provenance"] == {"as_of": "2026-12-07", "source": "unit", "measured_commit": "abc1234"}
    d2 = _plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS, prov=None)
    assert d2["provenance"] == {"as_of": None, "source": None, "measured_commit": None}
    item = _axis(d, AXIS_ACQUISITION)["items"][0]
    assert item["source_id"] == "a"


# ── 缺漏數與 missing≠0 ───────────────────────────────────────────────
def test_partial_missing_counts_reliable():
    d = _plain([Denominator("a", 10), Denominator("b", 5)], {"a": 4, "b": 5}, GOOD_SEGS)
    c = _axis(d, AXIS_ACQUISITION)["counts"]
    assert (c["denominator_count"], c["acquired_count"], c["missing_count"]) == (15, 9, 6)
    assert c["ratio"] is None   # ① 不合成總比例


def test_all_missing_gives_none_not_zero():
    d = _plain([Denominator("a", None), Denominator("b", None)], None, None)
    a = _axis(d, AXIS_ACQUISITION)
    assert a["counts"]["missing_count"] is None and a["counts"]["acquired_count"] is None
    for it in a["items"]:
        assert it["judgement"] == U and it["missing_count"] is None and it["ratio"] is None
        assert "acquired_missing" in it["reasons"] and "denominator_missing" in it["reasons"]
    ob = _axis(d, AXIS_ONEBRAIN)
    assert ob["judgement"] == U and ob["counts"]["valued_segment_count"] is None
    assert ob["counts"]["missing_count"] is None and ob["counts"]["ratio"] is None


def test_any_unreliable_item_makes_axis_counts_none():
    d = _plain([Denominator("a", 10), Denominator("b", None)], {"a": 4, "b": 1}, GOOD_SEGS)
    c = _axis(d, AXIS_ACQUISITION)["counts"]
    assert c["missing_count"] is None and c["denominator_count"] is None


def test_true_zero_distinguishable_from_missing():
    zero = _plain([Denominator("a", 10)], {"a": 0}, GOOD_SEGS)
    miss = _plain([Denominator("a", 10)], {}, GOOD_SEGS)
    iz, im = _axis(zero, AXIS_ACQUISITION)["items"][0], _axis(miss, AXIS_ACQUISITION)["items"][0]
    assert iz["acquired_count"] == 0 and iz["ratio"] == 0.0 and iz["missing_count"] == 10 and iz["judgement"] is None
    assert im["acquired_count"] is None and im["ratio"] is None and im["missing_count"] is None and im["judgement"] == U
    # ④ 真 0（四段皆被拒）≠ 缺
    segs0 = [SegmentInput(s, False, "not_loaded") for s in ("market", "risk_cap", "holdings", "actions")]
    z4 = _axis(_plain([Denominator("a", 1)], {"a": 1}, segs0), AXIS_ONEBRAIN)
    assert z4["counts"]["valued_segment_count"] == 0 and z4["counts"]["ratio"] == 0.0
    assert z4["counts"]["missing_count"] == 4 and z4["judgement"] is None
    assert {s["withheld_reason"] for s in z4["segments"]} == {"not_loaded"}


def test_no_denominators_axis_undeterminable():
    a = _axis(_plain([], {}, GOOD_SEGS), AXIS_ACQUISITION)
    assert a["judgement"] == U and a["reasons"] == ["no_denominators"] and a["items"] == []
    assert a["counts"]["missing_count"] is None


# ── ②③／④ ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("acq", [{"a": 1}, None, {}])
def test_correctness_freshness_always_undeterminable(acq):
    d = _plain([Denominator("a", 1)], acq, GOOD_SEGS)
    for ax, rs in ((AXIS_CORRECTNESS, REASON_RECORDS_MISSING), (AXIS_FRESHNESS, REASON_AS_OF_MISSING)):
        a = _axis(d, ax)
        assert a["judgement"] == U and a["reasons"] == [rs]
        assert all(v is None for v in a["counts"].values())


def test_onebrain_uncovered_and_segment_problems():
    segs = [SegmentInput("market", True, "stale"), SegmentInput("risk_cap", True),
            SegmentInput("holdings", True), SegmentInput("actions", True)]
    ob = _axis(_plain([Denominator("a", 1)], {"a": 1}, segs), AXIS_ONEBRAIN)
    assert ob["judgement"] == U and ob["reasons"] == ["segment_invalid"]
    assert ob["segment_problems"] == [{"segment": "market", "problem": "used_with_withheld_reason",
                                       "withheld_reason": "stale"}]
    good = _axis(_plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS), AXIS_ONEBRAIN)
    assert good["scope"] == "segment_valued_ratio_only"
    assert [u["item"] for u in good["uncovered_items"]] == [
        "evidence_read_status", "batch_completion", "counter_evidence_coverage", "analysis_version_validity"]
    assert {u["status"] for u in good["uncovered_items"]} == {"not_implemented"}
    assert good["counts"]["ratio"] == 1.0 and good["counts"]["missing_count"] == 0


# ── 分母母集 ─────────────────────────────────────────────────────────
def _universe():
    reg = [{"name": "A"}, {"name": "B"}, {"name": "C"}]
    rows = [InventoryRow("R01", "a", (0,)), InventoryRow("R02", "x", (), outside_registry=True),
            InventoryRow("R03", "y", (), not_data_source=True)]
    return build_denominator_candidates(reg, rows, source_ref="doc", measured_commit="c9")


def test_universe_none_is_not_provided_not_empty():
    u = _plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS)["denominator_universe"]
    assert u["provided"] is False and u["candidate_count"] is None and u["exclusion_count"] is None
    assert u["registry_total"] is None and u["exclusions"] == []


def test_universe_totals_and_exclusions_carried():
    u = _plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS, universe=_universe())["denominator_universe"]
    assert u["provided"] is True and u["judgement"] is None
    assert (u["registry_total"], u["r2_row_total"], u["candidate_count"]) == (3, 3, 1)
    assert u["exclusion_count"] == 4 == len(u["exclusions"])
    assert dict(map(tuple, u["exclusions_by_reason"])) == {
        "outside_registry": 1, "not_a_data_source": 1, "registry_entry_without_r2_row": 2}
    assert u["candidates"][0]["expected_count"] is None
    assert u["candidates"][0]["expected_count_status"] == "no_reliable_field"
    assert (u["source_ref"], u["measured_commit"]) == ("doc", "c9")
    json.dumps(u)


def test_universe_undetermined_has_none_counts_not_zero():
    bad = build_denominator_candidates(None, None, source_ref="s")
    u = _plain([Denominator("a", 1)], {"a": 1}, GOOD_SEGS, universe=bad)["denominator_universe"]
    assert u["judgement"] == U and set(u["reasons"]) == {"registry_missing", "inventory_missing"}
    assert u["candidate_count"] is None and u["exclusion_count"] is None and u["registry_total"] is None


def test_type_errors_fail_loud():
    with pytest.raises(TypeError):
        build_four_axis_status_payload(None)
    with pytest.raises(TypeError):
        build_four_axis_status_payload(_health([], {}), "x")
    with pytest.raises(TypeError):
        build_four_axis_status_payload(_health([], {}), provenance={"as_of": "x"})


def test_invalid_input_types_do_not_leak_into_numbers():
    d = _plain([Denominator("a", 10)], {"a": "7"}, GOOD_SEGS)
    it = _axis(d, AXIS_ACQUISITION)["items"][0]
    assert it["acquired_count"] is None and it["judgement"] == U and "acquired_invalid" in it["reasons"]
    json.dumps(d)


def test_baseline_invariants_hold():
    check_invariants(_plain([Denominator("a", 10), Denominator("b", None)], {"a": 3}, GOOD_SEGS,
                            universe=_universe()))


# ── 突變：被竄改的結果必須被不變量檢查抓到 ────────────────────────────
def _base():
    return _plain([Denominator("a", 10), Denominator("b", None)], {"a": 3}, GOOD_SEGS)


def test_mutation_missing_to_zero_is_caught(monkeypatch):
    monkeypatch.setattr(P, "_int_or_none", lambda v: v if type(v) is int else 0)
    monkeypatch.setattr(P, "_ratio_or_none", lambda v: float(v) if type(v) is float else 0.0)
    with pytest.raises(AssertionError):
        check_invariants(_base())


def test_mutation_add_total_score_is_caught():
    d = _base()
    d["total_score"] = 0.5
    with pytest.raises(AssertionError):
        check_invariants(d)
    d2 = _base()
    _axis(d2, AXIS_ONEBRAIN)["overall"] = 1
    with pytest.raises(AssertionError):
        check_invariants(d2)


def test_mutation_drop_uncovered_items_is_caught():
    d = _base()
    _axis(d, AXIS_ONEBRAIN)["uncovered_items"] = []
    with pytest.raises(AssertionError):
        check_invariants(d)


def test_mutation_correctness_not_undeterminable_is_caught(monkeypatch):
    real = P._undecided_status

    def bad(axis_id, ax):
        return dataclasses.replace(real(axis_id, ax), judgement=None, reasons=())
    monkeypatch.setattr(P, "_undecided_status", bad)
    with pytest.raises(AssertionError):
        check_invariants(_base())


def test_mutation_uncovered_dropped_in_builder_is_caught(monkeypatch):
    real = P._onebrain_status
    monkeypatch.setattr(P, "_onebrain_status", lambda ax: dataclasses.replace(real(ax), uncovered_items=()))
    with pytest.raises(AssertionError):
        check_invariants(_base())
