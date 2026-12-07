"""R7（#1434 D1 NIT）：④ 有效 segment_problems 列的逐列負控。

compute 透傳後，segment_problems 列仍不帶逐項血緣（GAP，未擴張）⇒ 該列 as_of／source 必為未取得標示，
不得以頁級 provenance 頂替（變異 L4：該列 `item=d` 改為頁級 prov 補值）。只動測試；字樣僅用既有常數。"""
from __future__ import annotations

from shared.ui2_contract.text import TEXT_ASOF_MISSING, TEXT_MISSING_NOT_FETCHED
from src.compute.health.four_axis_data_health import SegmentInput, assess_four_axis_data_health
from src.compute.health.four_axis_status_payload import build_four_axis_status_payload
from src.services.ui2.four_axis_vm import build_four_axis_vm

R2 = "docs/vnext/R2_COVERAGE_INVENTORY_2026-12-06.md"
UNDET = "undeterminable"
_VALID_PROBLEMS = [
    {"segment": "market", "problem": "withheld_reason_missing"},
    {"segment": "holdings", "problem": "used_with_withheld_reason", "withheld_reason": "stale"},
]


def _payload(page_as_of, page_source=R2):
    return {"payload": {
        "provenance": {"as_of": page_as_of, "source": page_source, "measured_commit": "abc"},
        "axes": [{"axis_id": "onebrain_completeness", "scope": "segment_valued_ratio_only", "judgement": UNDET,
                  "reasons": [], "counts": {}, "segments": [],
                  "segment_problems": [dict(d) for d in _VALID_PROBLEMS]}]},
        "provenance_gaps": []}


def _problem_rows(payload):
    vm = build_four_axis_vm(payload)
    return [r for a in vm.axes if a.axis_id == "onebrain_completeness" for r in a.rows]


def _key(r):
    return (r.as_of, r.as_of_text, r.source, r.source_text)


GAP = (None, TEXT_ASOF_MISSING, None, TEXT_MISSING_NOT_FETCHED)


def test_valid_segment_problem_rows_are_gap_even_with_populated_page_provenance():
    rows = _problem_rows(_payload("2026-12-07"))
    assert len(rows) == len(_VALID_PROBLEMS) == 2
    for r in rows:
        assert _key(r) == GAP, r.row_id
        assert R2 not in r.source_text and "2026-12-07" not in r.as_of_text


def test_valid_segment_problem_rows_identical_under_page_level_changes():
    a = _problem_rows(_payload("2026-12-07", R2))
    b = _problem_rows(_payload("SENTINEL-AS-OF-2099", "SENTINEL-SOURCE"))
    c = _problem_rows(_payload(None, None))
    assert len(a) == len(b) == len(c) == 2
    for x, y, z in zip(a, b, c):
        assert _key(x) == _key(y) == _key(z) == GAP
        for r in (x, y, z):
            assert "SENTINEL" not in f"{r.as_of_text}{r.source_text}"


def test_real_compute_segment_problems_rows_carry_no_provenance_gap():
    """真實 compute→payload：segment_problems 列經透傳後仍無血緣欄（GAP），VM 列維持未取得。"""
    segs = [SegmentInput("market", True, None, "SRC-X", "2026-12-04"),   # 自帶血緣，但該段無問題 ⇒ 不產生列
            SegmentInput("risk_cap", True, "stale"),                       # 矛盾：used 卻帶 withheld_reason
            SegmentInput("holdings", False, None),                         # 矛盾：未用卻無原因
            SegmentInput("actions", True)]
    h = assess_four_axis_data_health([], None, segs)
    plain = build_four_axis_status_payload(h).to_plain_dict()
    probs = plain["axes"][3]["segment_problems"]
    assert probs and all("as_of" not in p and "source" not in p for p in probs)   # 現況 GAP，未擴張
    vm = build_four_axis_vm({"payload": plain, "provenance_gaps": []})
    ob = [a for a in vm.axes if a.axis_id == "onebrain_completeness"][0]
    assert ob.rows and all(_key(r) == GAP for r in ob.rows)
