"""R7 compute passthrough：②③④ 逐項 as_of／source 由上游原樣透傳到 payload 與 VM 列。

只傳遞、不判定：缺＝None（不用今天、不用頁級值、不推算）；③ 上游 FreshnessInput 無 source ⇒ 恆 None（GAP）。
判定輸出（計數／狀態／原因／順序）須與基準 d34df920 逐字相同（_GOLDEN_SHA）。
"""
from __future__ import annotations

import hashlib
import json
from datetime import date

import pytest

from shared.trading_days import CalendarSets
from src.compute.health.four_axis_data_health import (
    CorrectnessRecord, Denominator, FreshnessInput, SegmentInput, assess_four_axis_data_health,
)
from src.compute.health.four_axis_status_payload import build_four_axis_status_payload
from src.services.four_axis_page_service import get_four_axis_page_vm
from src.services.ui2.four_axis_vm import TEXT_ASOF_MISSING, TEXT_MISSING_NOT_FETCHED

TODAY = date(2026, 12, 7)
CAL = CalendarSets(closed=frozenset(), trading=frozenset(), unclassified=frozenset(),
                   covered_years=frozenset({2026}))
NEW_KEYS = {"as_of", "source"}
# 基準（d34df920，無新欄位）對 _scenarios() 輸出的 sha256；新碼剔除新鍵後必須相同。
# S3（c7581270667；R7:44）有意改變 ② 判定（權利未核不再使結構完整筆數歸 0，rights_status 不再為結構必備欄）⇒ 本 golden 重算。
# 舊值（S3 之前）38a9000b522b379649e5091b6f8c762d29cf84cb2bb764c579ab977be30d2613；差異僅限 ② 的 judgement／checked／reasons／counts。
_GOLDEN_SHA = "87f2e854a5c9012abd5dd1299ddf89f7019836b6d3f05af7d124c9ec522ff8b7"


def _scenarios():
    """只用基準也能建構的位置參數（不帶新欄位）。"""
    recs = [CorrectnessRecord("r1", "FRED", "2026-12-04", "pct", "USD", "verified"),
            CorrectnessRecord("r2", None, None, "pct", None, None),
            CorrectnessRecord("r3", "X", "2026-12-04", "pct", "USD", "verified", True, float("nan"))]
    fresh = [FreshnessInput("a", "daily", date(2026, 12, 4), "twse"),
             FreshnessInput("b", "daily", date(2026, 11, 20), "twse"),
             FreshnessInput("c", "monthly", date(2026, 11, 1), "twse"),
             FreshnessInput("d", "daily", None, "twse"),
             FreshnessInput("e", "daily", date(2027, 1, 1), "twse"),
             FreshnessInput("f", "daily", date(2026, 12, 4), None)]
    good = [SegmentInput("market", True), SegmentInput("risk_cap", False, "not_loaded"),
            SegmentInput("holdings", True), SegmentInput("actions", True)]
    bad = [SegmentInput("market", True, "stale"), SegmentInput("risk_cap", True),
           SegmentInput("holdings", True), SegmentInput("actions", True)]
    D = [Denominator("a", 10), Denominator("b", None)]
    out = []
    for seg, rr, ff in ((good, recs, fresh), (bad, None, None), (None, recs[:1], fresh[:1]), (good, [], [])):
        h = assess_four_axis_data_health(D, {"a": 3}, seg, correctness_records=rr, freshness_items=ff,
                                         today=TODAY, calendar=CAL)
        out.append(build_four_axis_status_payload(h).to_plain_dict())
    return out


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k not in NEW_KEYS}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return o


def _sha(o) -> str:
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _items(p, axis):
    return next(a for a in p["axes"] if a["axis_id"] == axis)["items"]


def test_judgement_outputs_byte_identical_to_base_when_new_keys_stripped():
    assert _sha(_strip(_scenarios())) == _GOLDEN_SHA


def _axis_by(p, i):
    return p["axes"][i]


def test_correctness_upstream_values_pass_through_verbatim():
    h = assess_four_axis_data_health([], None, None, correctness_records=[
        CorrectnessRecord("r1", "FRED", "2026-12-04", "pct", "USD", "verified"),
        CorrectnessRecord("r2", "FRED", date(2026, 12, 3), "pct", "USD", "verified")])
    items = build_four_axis_status_payload(h).to_plain_dict()["axes"][1]["items"]
    assert [(i["as_of"], i["source"]) for i in items] == [("2026-12-04", "FRED"), ("2026-12-03", "FRED")]


def test_correctness_missing_upstream_is_none_never_today_or_page_level():
    h = assess_four_axis_data_health([], None, None, correctness_records=[
        CorrectnessRecord("r", None, None, "pct", "USD", "verified"),
        CorrectnessRecord("s", "  ", 12345, "pct", "USD", "verified")])
    items = build_four_axis_status_payload(h).to_plain_dict()["axes"][1]["items"]
    assert all(i["as_of"] is None and i["source"] is None for i in items)


def test_freshness_as_of_passthrough_and_source_is_gap_none():
    h = assess_four_axis_data_health([], None, None, today=TODAY, calendar=CAL, freshness_items=[
        FreshnessInput("a", "daily", date(2026, 12, 4), "twse"),      # FRESH
        FreshnessInput("b", "daily", date(2026, 11, 20), "twse"),     # STALE
        FreshnessInput("c", "monthly", date(2026, 11, 1), "twse"),    # out of scope（as_of 仍原樣）
        FreshnessInput("d", "daily", None, "twse"),                   # 缺
        FreshnessInput("e", "daily", date(2027, 1, 1), "twse")])      # invalid（原樣，判定由原因碼承擔）
    items = build_four_axis_status_payload(h).to_plain_dict()["axes"][2]["items"]
    assert [i["as_of"] for i in items] == ["2026-12-04", "2026-11-20", "2026-11-01", None, "2027-01-01"]
    assert all(i["source"] is None for i in items)          # GAP：FreshnessInput 無 source 欄


def test_onebrain_segment_source_as_of_passthrough_and_none():
    segs = [SegmentInput("market", True, None, "snap", date(2026, 12, 4)),
            SegmentInput("risk_cap", False, "stale", "snap2", "2026-11-01"),
            SegmentInput("holdings", True), SegmentInput("actions", True, None, "", 7)]
    h = assess_four_axis_data_health([], None, segs)
    rows = build_four_axis_status_payload(h).to_plain_dict()["axes"][3]["segments"]
    assert [(r["source"], r["as_of"]) for r in rows] == [
        ("snap", "2026-12-04"), ("snap2", "2026-11-01"), (None, None), (None, None)]


def test_provenance_fields_do_not_affect_judgement():
    plain = [SegmentInput("market", True), SegmentInput("risk_cap", True),
             SegmentInput("holdings", True), SegmentInput("actions", True)]
    rich = [SegmentInput(s.segment, True, None, "src", date(2026, 12, 4)) for s in plain]
    a = _strip(build_four_axis_status_payload(assess_four_axis_data_health([], None, plain)).to_plain_dict())
    b = _strip(build_four_axis_status_payload(assess_four_axis_data_health([], None, rich)).to_plain_dict())
    assert a == b


def _rows(vm, i):
    return vm.axes[i].rows


def test_end_to_end_vm_rows_show_per_item_provenance():
    vm = get_four_axis_page_vm(
        as_of="2026-12-07", measured_commit="abc",
        segments=[SegmentInput("market", True, None, "snap", date(2026, 12, 4)),
                  SegmentInput("risk_cap", True), SegmentInput("holdings", True),
                  SegmentInput("actions", True)],
        correctness_records=[CorrectnessRecord("r1", "FRED", "2026-12-04", "pct", "USD", "verified"),
                             CorrectnessRecord("r2", "FRED", "2026-13-45", "pct", "USD", "verified")],
        freshness_items=[FreshnessInput("a", "daily", date(2026, 12, 4), "twse")],
        today=TODAY, calendar=CAL)
    c = _rows(vm, 1)
    assert (c[0].as_of, c[0].source) == ("2026-12-04", "FRED")
    assert c[1].as_of is None and c[1].as_of_text == TEXT_ASOF_MISSING   # 格式不合 → 未取得
    f = _rows(vm, 2)[0]
    assert f.as_of == "2026-12-04" and f.source is None and f.source_text == TEXT_MISSING_NOT_FETCHED
    o = _rows(vm, 3)
    assert (o[0].as_of, o[0].source) == ("2026-12-04", "snap")
    assert o[1].as_of is None and o[1].source is None
    # 頁級 as_of／commit 不得頂替逐列值
    assert all(r.as_of != "2026-12-07" for a in vm.axes for r in a.rows)


# ── VM 格式驗證（as_of 嚴格 ISO 日期；source 只擋空值：無既有來源識別碼集合可用）────────────
def _vm_row_for(as_of, source):
    from src.services.ui2.four_axis_vm import build_four_axis_vm
    ax = {"axis_id": "correctness", "scope": "structural_only", "judgement": None, "reasons": [],
          "counts": {"complete_count": 0, "incomplete_count": 1, "out_of_scope_count": None},
          "items": [{"record_id": "r", "scope": "structural_only", "checked": None,
                     "judgement": "undeterminable", "missing_fields": [], "reasons": ["rights_unverified"],
                     "as_of": as_of, "source": source}]}
    pl = {"axes": [{"axis_id": "acquisition", "judgement": "undeterminable", "reasons": [], "counts": {},
                    "items": []}, ax], "provenance": {"as_of": None, "source": None, "measured_commit": None}}
    vm = build_four_axis_vm(pl)
    return next(a for a in vm.axes if a.axis_id == "correctness").rows[0]


@pytest.mark.parametrize("bad", ["2026-13-45", "abc", "2026-12-07T10:00", "2026-02-29", "20261207",
                                 "2026-1-07", "", 20261207, None, ["2026-12-04"]])
def test_vm_rejects_malformed_as_of(bad):
    r = _vm_row_for(bad, "FRED")
    assert r.as_of is None and r.as_of_text == TEXT_ASOF_MISSING


@pytest.mark.parametrize("good", ["2026-12-07", "2024-02-29"])
def test_vm_keeps_valid_as_of_verbatim(good):
    assert _vm_row_for(good, "FRED").as_of == good


@pytest.mark.parametrize("bad", [None, "", 5, ["FRED"]])
def test_vm_source_non_str_or_empty_is_none(bad):
    r = _vm_row_for("2026-12-04", bad)
    assert r.source is None and r.source_text == TEXT_MISSING_NOT_FETCHED


def test_vm_source_nonempty_str_preserved_verbatim():
    assert _vm_row_for("2026-12-04", "FRED").source == "FRED"
