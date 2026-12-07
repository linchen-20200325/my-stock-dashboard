"""ratio 定義域 [0,1]（AI2 工程裁定）：越界 ⇒ None＋原因碼 ratio_out_of_range；0／1 合法；非有限值維持 None 不加碼。"""
from __future__ import annotations

import dataclasses

import pytest

from tests.test_four_axis_status_payload_mutation_kills import _ax, _health, _plain

R = "ratio_out_of_range"


def _d(v):
    h = _health()
    it = dataclasses.replace(h.acquisition.items[0], ratio=v)
    return _plain(dataclasses.replace(
        h, onebrain=dataclasses.replace(h.onebrain, ratio=v),
        acquisition=dataclasses.replace(h.acquisition, items=(it,))))


@pytest.mark.parametrize("bad", [-0.1, 1.1, -1e-9, 1.0000001, 5.0])
def test_out_of_range_ratio_is_none_with_reason(bad):
    d = _d(bad)
    ob, it = _ax(d, "onebrain_completeness"), _ax(d, "acquisition")["items"][0]
    assert ob["counts"]["ratio"] is None and it["ratio"] is None
    assert R in ob["reasons"] and R in it["reasons"]


@pytest.mark.parametrize("ok", [0.0, 1.0, 0.5])
def test_boundary_and_inner_ratio_pass_without_reason(ok):
    d = _d(ok)
    ob, it = _ax(d, "onebrain_completeness"), _ax(d, "acquisition")["items"][0]
    assert ob["counts"]["ratio"] == ok and it["ratio"] == ok
    assert R not in ob["reasons"] and R not in it["reasons"]


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), True, False, 1, 0, "0.5", None])
def test_non_finite_or_non_float_is_none_without_range_reason(bad):
    d = _d(bad)
    ob, it = _ax(d, "onebrain_completeness"), _ax(d, "acquisition")["items"][0]
    assert ob["counts"]["ratio"] is None and it["ratio"] is None
    assert R not in ob["reasons"] and R not in it["reasons"]
