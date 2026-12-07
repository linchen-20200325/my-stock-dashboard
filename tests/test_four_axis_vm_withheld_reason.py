"""R7-FOURAXIS-VM-REASON：④ 逐段 withheld_reason → VM 狀態（stale ≠「資料未取得」）。

七值封閉集見 shared/decision_digest_coverage.py:59-66。每個原因各有正控（對應狀態／字樣）與負控
（不得誤成另一態）。GAP 原因（pit_violation／partial／not_loaded）維持 MISSING＝既有行為，測試釘住「未被擅自改動」，
待裁示後才可改（見 four_axis_vm._WITHHELD_STATE 註解）。
"""
from __future__ import annotations

from datetime import date

import pytest

from shared.decision_digest_coverage import WITHHELD_REASONS
from shared.trading_days import CalendarSets
from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.text import (
    ALLOWED_STATUS_PREFIXES, TEXT_MISSING_NOT_FETCHED, TEXT_RISK_CAP_UNDETERMINABLE,
)
from src.compute.health import four_axis_data_health as H
from src.compute.health.four_axis_data_health import SegmentInput
from src.services.four_axis_data_health_service import get_four_axis_status_supply
from src.services.ui2.four_axis_vm import build_four_axis_vm

CAL = CalendarSets(closed=frozenset(), trading=frozenset(), unclassified=frozenset(),
                   covered_years=frozenset({2026}))
STALE_TEXT = ALLOWED_STATUS_PREFIXES["stale"][0]

#: reason → (期望 FieldState／JudgementState, 期望 status_text)
EXPECTED = {
    "stale": (FieldState.STALE, STALE_TEXT),
    "undetermined": (JudgementState.UNDETERMINABLE, TEXT_RISK_CAP_UNDETERMINABLE),
    "no_stamp": (FieldState.MISSING, TEXT_MISSING_NOT_FETCHED),
    "fetch_failed": (FieldState.MISSING, TEXT_MISSING_NOT_FETCHED),
    # GAP：無既有核定映射 → 維持原行為
    "pit_violation": (FieldState.MISSING, TEXT_MISSING_NOT_FETCHED),
    "partial": (FieldState.MISSING, TEXT_MISSING_NOT_FETCHED),
    "not_loaded": (FieldState.MISSING, TEXT_MISSING_NOT_FETCHED),
}


def _row_for(reason: str):
    segs = [SegmentInput("market", False, reason), SegmentInput("risk_cap", True),
            SegmentInput("holdings", True), SegmentInput("actions", True)]
    sup = get_four_axis_status_supply(as_of="2026-12-07", measured_commit="abc1234", segments=segs,
                                      correctness_records=[], freshness_items=[],
                                      today=date(2026, 12, 7), calendar=CAL)
    vm = build_four_axis_vm(sup.to_plain_dict())
    ax = next(a for a in vm.axes if a.axis_id == H.AXIS_ONEBRAIN)
    return ax, {r.row_id: r for r in ax.rows}["market"]


def test_expected_table_covers_every_withheld_reason():
    assert set(EXPECTED) == set(WITHHELD_REASONS)


@pytest.mark.parametrize("reason", sorted(WITHHELD_REASONS))
def test_positive_control_state_and_text(reason):
    _, row = _row_for(reason)
    st, txt = EXPECTED[reason]
    assert row.state is st
    assert row.status_text == txt
    assert [r.code for r in row.reasons] == [reason]


def test_negative_stale_is_not_missing():
    _, row = _row_for("stale")
    assert row.state is not FieldState.MISSING
    assert row.status_text != TEXT_MISSING_NOT_FETCHED


@pytest.mark.parametrize("reason", ["no_stamp", "fetch_failed"])
def test_negative_truly_not_obtained_is_not_stale(reason):
    _, row = _row_for(reason)
    assert row.state is FieldState.MISSING and row.status_text == TEXT_MISSING_NOT_FETCHED
    assert row.state is not FieldState.STALE and row.status_text != STALE_TEXT


def test_negative_undetermined_is_not_missing_nor_stale():
    _, row = _row_for("undetermined")
    assert row.state not in (FieldState.MISSING, FieldState.STALE)


@pytest.mark.parametrize("reason", sorted(WITHHELD_REASONS))
def test_headline_missing_count_unchanged_and_no_score(reason):
    ax, row = _row_for(reason)
    c = {x.key: x.value for x in ax.counts}
    assert (c["valued_segment_count"], c["segment_count"]) == (3, 4)   # 不論原因，計數口徑不變
    assert row.cells[0].value == 0                                       # missing≠0 以外：未採用段 valued=0 不變
    assert ax.summary.state is JudgementState.UNDETERMINABLE            # 軸級仍不推導
    assert "score" not in str(ax.summary.headline).lower()


def test_other_segments_independent():
    ax, _ = _row_for("stale")
    rows = {r.row_id: r for r in ax.rows}
    assert all(rows[s].state is FieldState.OK for s in ("risk_cap", "holdings", "actions"))


def test_no_reason_or_unknown_reason_keeps_missing():
    from src.services.ui2 import four_axis_vm as V
    assert V._withheld_state(None) is FieldState.MISSING
    assert V._withheld_state("bogus") is FieldState.MISSING
