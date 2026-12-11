"""四軸 payload（`four_axis_status_payload.py`）存活突變補殺測試。

出處：**O1 原文（經 AI2 轉貼）** 對 #1400 的三個存活突變點：
(1) `_undecided_status`：`judgement=JudgementState.UNDETERMINABLE` → `judgement=ax.judgement`
    —— 缺「非 UNDETERMINABLE 輸入仍一律無法判定」負控；#1403 之後 ②③ 改為軸自述（`ax.judgement`），
    故負控對齊為：**UndecidedAxis（舊路徑）一律不得以可讀態通過**；有合法輸入的 ②③ 亦不得被壓成 UNDETERMINABLE。
(2) `_int_or_none`：`type(v) is int` → `isinstance(v, int)` —— 缺 True／False 負控。
(3) `_ratio_or_none`：去掉 `math.isfinite` —— 缺 NaN／inf 負控。
各測試以「實際套用突變→紅→還原→綠」驗證（證據見 PR 描述）。
"""
from __future__ import annotations

import dataclasses
import math
from datetime import date

import pytest

from src.compute.health import four_axis_data_health as m
from src.compute.health.four_axis_data_health import Denominator, FreshnessInput
from src.compute.health.four_axis_status_payload import build_four_axis_status_payload

TODAY = date(2026, 12, 7)
CAL = m.CalendarSets(closed=frozenset(), trading=frozenset(), unclassified=frozenset(),
                     covered_years=frozenset({2026}))
GOOD_SEGS = [m.SegmentInput(s, True) for s in m.SEGMENTS]


def _rec():
    return m.CorrectnessRecord("r", "FRED", "2026-12-04", "pct", "USD", "x")


def _health(**kw):
    return m.assess_four_axis_data_health([Denominator("a", 4)], {"a": 2}, GOOD_SEGS, **kw)


def _plain(h):
    return build_four_axis_status_payload(h).to_plain_dict()


def _ax(d, axis_id):
    return next(a for a in d["axes"] if a["axis_id"] == axis_id)


# ── (a) ②③ 在有合法輸入時不得被壓成 UNDETERMINABLE ─────────────────────
def test_axis23_with_valid_inputs_not_forced_undeterminable():
    h = _health(correctness_records=[_rec()],
                freshness_items=[FreshnessInput("x", "daily", date(2026, 12, 4), "twse")],
                today=TODAY, calendar=CAL)
    d = _plain(h)
    c, f = _ax(d, "correctness"), _ax(d, "freshness")
    assert c["judgement"] is None and c["reasons"] == [] and len(c["items"]) == 1
    assert c["counts"]["complete_count"] == 1 and c["counts"]["incomplete_count"] == 0   # S3：權利未核不使結構完整筆數歸 0（權利另以 rights_unverified 揭露）
    assert f["judgement"] is None and f["reasons"] == []
    assert f["items"][0]["field_state"] == "ok" and f["items"][0]["judgement"] is None
    assert f["counts"]["complete_count"] == 1


def test_axis23_items_keep_their_own_state_not_overwritten():
    h = _health(freshness_items=[FreshnessInput("a", "daily", date(2026, 12, 1), "twse"),
                                 FreshnessInput("b", "monthly", date(2026, 12, 1), "twse")],
                today=TODAY, calendar=CAL)
    items = _ax(_plain(h), "freshness")["items"]
    assert items[0]["field_state"] == "stale" and items[0]["judgement"] is None
    assert items[1]["field_state"] is None and items[1]["judgement"] == "undeterminable"


# ── (b) bool 不得當 int（count 類欄位一律 None，不得變 1／0）─────────────
def _bad_axis_counts(h):
    return dataclasses.replace(
        h,
        correctness=dataclasses.replace(h.correctness, complete_count=True, incomplete_count=False),
        freshness=dataclasses.replace(h.freshness, complete_count=True, incomplete_count=False,
                                      out_of_scope_count=True),
        onebrain=dataclasses.replace(h.onebrain, valued_count=True, total_count=True),
    )


def test_bool_not_treated_as_int_in_counts():
    h = _health(correctness_records=[_rec()],
                freshness_items=[FreshnessInput("x", "daily", date(2026, 12, 4), "twse")],
                today=TODAY, calendar=CAL)
    d = _plain(_bad_axis_counts(h))
    for axis in ("correctness", "freshness"):
        c = _ax(d, axis)["counts"]
        assert c["complete_count"] is None and c["incomplete_count"] is None
    assert _ax(d, "freshness")["counts"]["out_of_scope_count"] is None
    ob = _ax(d, "onebrain_completeness")["counts"]
    assert ob["valued_segment_count"] is None and ob["segment_count"] is None
    assert ob["denominator_count"] is None and ob["missing_count"] is None


def test_bool_not_treated_as_int_in_acquisition_items():
    h = _health()
    it = dataclasses.replace(h.acquisition.items[0], expected_count=True, acquired_count=True,
                             missing_count=False)
    d = _plain(dataclasses.replace(h, acquisition=dataclasses.replace(h.acquisition, items=(it,))))
    row = _ax(d, "acquisition")["items"][0]
    assert row["expected_count"] is None and row["acquired_count"] is None and row["missing_count"] is None
    c = _ax(d, "acquisition")["counts"]
    assert c["denominator_count"] is None and c["acquired_count"] is None and c["missing_count"] is None


# ── (c) NaN／inf ratio 不得外洩（缺值 ≠ 數字）──────────────────────────
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_ratio_becomes_none(bad):
    h = _health()
    ob = dataclasses.replace(h.onebrain, ratio=bad)
    it = dataclasses.replace(h.acquisition.items[0], ratio=bad)
    d = _plain(dataclasses.replace(h, onebrain=ob,
                                   acquisition=dataclasses.replace(h.acquisition, items=(it,))))
    assert _ax(d, "onebrain_completeness")["counts"]["ratio"] is None
    assert _ax(d, "acquisition")["items"][0]["ratio"] is None


def test_finite_ratio_still_passes_through_including_zero():
    h = _health()
    d = _plain(dataclasses.replace(h, onebrain=dataclasses.replace(h.onebrain, ratio=0.0)))
    r = _ax(d, "onebrain_completeness")["counts"]["ratio"]
    assert r == 0.0 and r is not None and not math.isnan(r)


# ── (1) UndecidedAxis（舊路徑）：非 UNDETERMINABLE 輸入也不得以可讀態通過 ──────────
def test_undecided_axis_legacy_path_never_readable():
    from src.compute.health.four_axis_status_payload import _undecided_status
    for judgement in (None, "ok"):
        legacy = m.UndecidedAxis("correctness", judgement, (), None)  # type: ignore[arg-type]
        try:
            st = _undecided_status("correctness", legacy)
        except TypeError:
            continue                                   # fail loud：可接受
        assert st.judgement is m.UNDETERMINABLE        # 否則必須強制無法判定
        assert st.counts.complete_count is None and st.items == ()
