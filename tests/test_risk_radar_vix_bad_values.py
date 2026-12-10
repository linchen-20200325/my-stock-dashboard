"""Q6 Phase 2：R 路徑 `_signal_vix_level` 壞值（NaN／±inf／≤0／>100）→ 既有「無資料」呈現；有效值輸出不變。"""
from __future__ import annotations

import pathlib
import re
from unittest.mock import patch

import pandas as pd
import pytest

from src.compute.risk import risk_radar as rr

REPO = pathlib.Path(__file__).resolve().parents[1]
NAN, INF = float("nan"), float("inf")


def _yf(vals):
    return pd.Series(vals, index=pd.date_range("2026-06-01", periods=len(vals), freq="D"), dtype=float)


def _run(vals):
    with patch.object(rr, "fetch_yf_close", return_value=_yf(vals)):
        return rr._signal_vix_level()


def _is_empty(d):
    return (d["signal"], d["value"], d["prev"], d["trend"]) == ("⬜ 無資料", None, None, [])


@pytest.mark.parametrize("bad", [NAN, INF, -INF, 0.0, -0.0, -1.0, 100.01, 1e9])
def test_bad_last_value_is_empty(bad):
    assert _is_empty(_run([20.0] * 7 + [bad]))


BAD_PREV = [NAN, INF, 0.0, -3.0, 100.01]


@pytest.mark.parametrize("prev", BAD_PREV)
@pytest.mark.parametrize("cur,sig", [(35.0, "🔴"), (45.0, "🔴"), (26.0, "🟡"), (17.0, "🟢")])
def test_bad_prev_valid_cur_judged_by_absolute_threshold(prev, cur, sig):
    d = _run([20.0] * 6 + [prev, cur])
    assert sig in d["signal"], d
    assert d["value"] == round(cur, 2) and d["prev"] is None
    assert d["note"] == f"VIX={cur:.1f}｜>30 或 +20% 為紅燈"          # 略 delta 片段，零新詞
    assert "nan" not in d["note"].lower() and "inf" not in d["note"].lower() and "%）" not in d["note"]


def test_bad_prev_skips_delta_rule_but_matches_main_judgement():
    # main 對這些 prev 的 delta 皆為 nan／0／負 → 從不觸發 delta 規則；判級與 main 同（僅 note 省略 delta 片段）
    for prev in BAD_PREV:
        assert "🟢" in _run([20.0] * 6 + [prev, 24.0])["signal"]


def test_empty_uses_existing_wording_only():
    d = _run([20.0] * 7 + [NAN])
    assert d["note"] == "資料來源暫時無法取得" and d["label"] == "Yahoo ^VIX 日線"
    assert d["color"] == rr.GRAY


def test_nan_is_no_longer_calm_green():
    assert "🟢" not in _run([14.0] * 7 + [NAN])["signal"]


@pytest.mark.parametrize("vals,sig", [([14.0] * 8, "🟢"), ([20.0] * 6 + [24.0, 25.5], "🟡"),
                                      ([29.0] * 7 + [30.0], "🔴"), ([20.0] * 7 + [100.0], "🔴")])
def test_valid_values_unchanged(vals, sig):
    d = _run(vals)
    assert sig in d["signal"] and d["value"] == round(vals[-1], 2) and d["prev"] == round(vals[-2], 2)
    assert d["note"].startswith(f"VIX={vals[-1]:.1f}")


def test_boundary_100_valid_and_tiny_positive_valid():
    assert not _is_empty(_run([20.0] * 7 + [100.0]))
    assert not _is_empty(_run([20.0] * 6 + [0.01, 20.0]))


def test_thresholds_untouched():
    assert (rr.VIX_WARN_LEVEL, rr.VIX_PANIC_LEVEL) == (25.0, 30.0)


def test_mutation_guard_back_to_cur_or_prev_goes_red():
    import sys
    import types
    src = (REPO / "src/compute/risk/risk_radar.py").read_text(encoding="utf-8")
    old = "        if vix_value_or_none(cur, upper=VIX_FETCH_MAX) is None:\n"
    assert src.count(old) == 1
    mod_src = src.replace(old, "        if vix_value_or_none(cur, upper=VIX_FETCH_MAX) is None or vix_value_or_none(prev, upper=VIX_FETCH_MAX) is None:\n")
    mod = types.ModuleType("src.compute.risk._rr_mut2")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(mod_src, "mut", "exec"), mod.__dict__)
        with patch.dict(mod.__dict__, {"fetch_yf_close": lambda *a, **k: _yf([20.0] * 6 + [NAN, 35.0])}):
            assert mod._signal_vix_level()["signal"] == "⬜ 無資料"   # 舊守衛語意 → 紅燈消失（本測試的牙）
    finally:
        sys.modules.pop(mod.__name__, None)
    assert "🔴" in _run([20.0] * 6 + [NAN, 35.0])["signal"]


def test_mutation_guard_removed_goes_red():
    src = (REPO / "src/compute/risk/risk_radar.py").read_text(encoding="utf-8")
    m = re.search(r"        if vix_value_or_none\(cur.*\n            return _empty\(label=\"Yahoo \^VIX 日線\"\)\n", src)
    assert m, "guard anchor"
    ns: dict = {}
    mod_src = src.replace(m.group(0), "")
    import sys
    import types
    mod = types.ModuleType("src.compute.risk._rr_mut")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(mod_src, "mut", "exec"), mod.__dict__)
        with patch.dict(mod.__dict__, {"fetch_yf_close": lambda *a, **k: _yf([14.0] * 7 + [NAN])}):
            assert "🟢" in mod._signal_vix_level()["signal"]   # 無守衛 → 舊缺陷重現（測試有牙）
    finally:
        sys.modules.pop(mod.__name__, None)


def test_yellow_delta_rule_pinned():
    """黃燈 delta≥10% 規則（既有、原無測試守住）：prev=15／cur=17（+13.3%，cur<25）→ 🟡；delta 9.x% 不觸發。"""
    assert "🟡" in _run([20.0] * 6 + [15.0, 17.0])["signal"]
    assert "🟢" in _run([20.0] * 6 + [15.0, 16.4])["signal"]      # +9.3% → 不觸發


def test_mutation_yellow_delta_rule_removed_goes_red():
    import sys
    import types
    src = (REPO / "src/compute/risk/risk_radar.py").read_text(encoding="utf-8")
    old = "(prev_ok and delta_pct >= 10)"
    assert src.count(old) == 1
    mod = types.ModuleType("src.compute.risk._rr_mut3")
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(src.replace(old, "False"), "mut", "exec"), mod.__dict__)
        with patch.dict(mod.__dict__, {"fetch_yf_close": lambda *a, **k: _yf([20.0] * 6 + [15.0, 17.0])}):
            assert "🟡" not in mod._signal_vix_level()["signal"]     # 規則被移除 → 本案變 🟢（測試有牙）
    finally:
        sys.modules.pop(mod.__name__, None)
