"""Q6 Phase 0：shared/vix_canonical 純函式測試（無 consumer）。"""
from __future__ import annotations

import ast
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from shared import vix_canonical as vc
from shared.vix_canonical import canonicalize_vix, display_1dp

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "shared" / "vix_canonical.py"

D1, D2 = date(2026, 12, 8), date(2026, 12, 9)   # 週二、週三
# 12/9 美東 16:44 = UTC 21:44（EST, UTC-5）→ 仍在途；16:45 = 21:45 → 已定稿
T_BEFORE = datetime(2026, 12, 9, 21, 44, tzinfo=timezone.utc)
T_AT = datetime(2026, 12, 9, 21, 45, tzinfo=timezone.utc)
T_NEXT = datetime(2026, 12, 10, 14, 0, tzinfo=timezone.utc)


def test_empty_is_missing_not_zero():
    o = canonicalize_vix([], T_NEXT)
    assert (o.value, o.status, o.as_of) == (None, vc.STATUS_MISSING, None)


@pytest.mark.parametrize("raw", [0, -0.0, -1, -0.001])
def test_nonpositive_invalid_range(raw):
    o = canonicalize_vix([(D1, raw)], T_NEXT)
    assert o.value is None and o.status == vc.STATUS_INVALID_RANGE


@pytest.mark.parametrize("raw,ok", [(100, True), (100.01, False), (0.01, True)])
def test_upper_boundary(raw, ok):
    o = canonicalize_vix([(D1, raw)], T_NEXT)
    assert (o.status == vc.STATUS_OK) is ok
    assert (o.value is not None) is ok


@pytest.mark.parametrize("raw", [float("nan"), float("inf"), float("-inf"), "x", None, True, complex(1, 0)])
def test_nonfinite_or_nonnumeric(raw):
    o = canonicalize_vix([(D1, raw)], T_NEXT)
    assert o.value is None and o.status == vc.STATUS_INVALID_NONFINITE


def test_bad_last_bar_not_masked_by_older_good():
    o = canonicalize_vix([(D1, 18.0), (D2, float("nan"))], T_NEXT)
    assert o.value is None and o.as_of == D2


def test_inprogress_dropped_uses_previous():
    o = canonicalize_vix([(D1, 18.0), (D2, 25.0)], T_BEFORE)
    assert (o.value, o.as_of, o.status) == (18.0, D1, vc.STATUS_INPROGRESS_DROPPED)


def test_after_buffer_today_bar_kept():
    o = canonicalize_vix([(D1, 18.0), (D2, 25.0)], T_AT)
    assert (o.value, o.as_of, o.status) == (25.0, D2, vc.STATUS_OK)


def test_inprogress_without_previous_is_missing():
    o = canonicalize_vix([(D2, 25.0)], T_BEFORE)
    assert o.value is None and o.status == vc.STATUS_MISSING


def test_weekend_now_keeps_friday_bar():
    fri = date(2026, 12, 4)
    sat = datetime(2026, 12, 5, 15, 0, tzinfo=timezone.utc)
    o = canonicalize_vix([(fri, 20.5)], sat)
    assert o.status == vc.STATUS_OK and o.value == 20.5


def test_future_dated_bar_fail_closed():
    o = canonicalize_vix([(D1, 18.0), (date(2026, 12, 11), 22.0)], T_NEXT)
    assert o.value is None and o.status == vc.STATUS_INVALID_FUTURE
    assert canonicalize_vix([(date(2026, 12, 10), 22.0)], T_NEXT).status != vc.STATUS_INVALID_FUTURE


def test_future_uses_et_date_not_utc():
    # UTC 12/10 03:00 = ET 12/9 22:00；12/10 棒對美東仍是未來
    now = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)
    assert canonicalize_vix([(date(2026, 12, 10), 20.0)], now).status == vc.STATUS_INVALID_FUTURE
    assert canonicalize_vix([(D2, 20.0)], now).status == vc.STATUS_OK


def test_duplicate_same_value_deduped_and_order_independent():
    a = canonicalize_vix([(D1, 18.0), (D1, 18.0)], T_NEXT)
    assert (a.value, a.status) == (18.0, vc.STATUS_OK)


def test_duplicate_conflict_invalid_both_orders():
    for bars in ([(D1, 18.0), (D1, 19.0)], [(D1, 19.0), (D1, 18.0)]):
        o = canonicalize_vix(bars, T_NEXT)
        assert o.value is None and o.status == vc.STATUS_INVALID_DUPLICATE


def test_inprogress_day_two_bars_same_value_returns_previous():
    o = canonicalize_vix([(D1, 18.0), (D2, 25.0), (D2, 25.0)], T_BEFORE)
    assert (o.value, o.as_of, o.status) == (18.0, D1, vc.STATUS_INPROGRESS_DROPPED)


def test_inprogress_day_two_bars_different_value_returns_previous():
    o = canonicalize_vix([(D1, 18.0), (D2, 25.0), (D2, 26.0)], T_BEFORE)
    assert (o.value, o.as_of, o.status) == (18.0, D1, vc.STATUS_INPROGRESS_DROPPED)


def test_nan_duplicates_not_labelled_duplicate():
    nan = float("nan")
    assert canonicalize_vix([(D1, nan), (D1, nan)], T_NEXT).status == vc.STATUS_INVALID_NONFINITE
    o = canonicalize_vix([(D1, nan), (D1, 18.0)], T_NEXT)
    assert (o.value, o.status) == (18.0, vc.STATUS_OK)
    assert canonicalize_vix([(D1, 18.0), (D1, 19.0), (D1, nan)], T_NEXT).status == vc.STATUS_INVALID_DUPLICATE


def test_ndarray_values_fail_closed_no_valueerror():
    import numpy as np
    for bars in ([(D1, np.array([1.0, 2.0])), (D1, np.array([1.0, 2.0]))], [(D1, [1, 2]), (D1, [1, 2])]):
        o = canonicalize_vix(bars, T_NEXT)
        assert o.value is None and o.status == vc.STATUS_INVALID_NONFINITE
    assert canonicalize_vix([(D1, np.float64(18.0)), (D1, 18.0)], T_NEXT).value == 18.0


def test_duplicate_on_older_day_ignored():
    assert canonicalize_vix([(D1, 1.0), (D1, 2.0), (D2, 25.0)], T_AT).value == 25.0


def test_display_1dp_float_repr_matches_round():
    o = canonicalize_vix([(D1, 18.25)], T_NEXT)
    assert display_1dp(o) == "18.2" == f"{round(18.25, 1):.1f}"


def test_inprogress_policy_keep_keeps_today_bar():
    o = canonicalize_vix([(D1, 18.0), (D2, 25.0)], T_BEFORE, inprogress_policy="keep")
    assert (o.value, o.as_of, o.status) == (25.0, D2, vc.STATUS_OK)
    # keep 仍受 PIT／重複／壞值規則約束
    assert canonicalize_vix([(date(2026, 12, 11), 22.0)], T_NEXT, inprogress_policy="keep").status == vc.STATUS_INVALID_FUTURE
    assert canonicalize_vix([(D2, 25.0), (D2, 26.0)], T_BEFORE, inprogress_policy="keep").status == vc.STATUS_INVALID_DUPLICATE
    assert canonicalize_vix([(D2, float("nan"))], T_BEFORE, inprogress_policy="keep").status == vc.STATUS_INVALID_NONFINITE


def test_inprogress_policy_default_is_drop():
    a = canonicalize_vix([(D1, 18.0), (D2, 25.0)], T_BEFORE)
    b = canonicalize_vix([(D1, 18.0), (D2, 25.0)], T_BEFORE, inprogress_policy="drop")
    assert a == b and a.status == vc.STATUS_INPROGRESS_DROPPED


@pytest.mark.parametrize("bad", ["DROP", "Keep", "", None, 0, True, "keeep", ("keep",)])
def test_inprogress_policy_other_values_fail_closed(bad):
    with pytest.raises(ValueError):
        canonicalize_vix([(D1, 18.0)], T_NEXT, inprogress_policy=bad)
    with pytest.raises(ValueError):
        canonicalize_vix([], T_NEXT, inprogress_policy=bad)     # 空序列也先驗參數


def test_unordered_input_sorted():
    assert canonicalize_vix([(D2, 25.0), (D1, 18.0)], T_AT).value == 25.0


def test_naive_now_rejected():
    with pytest.raises(ValueError):
        canonicalize_vix([(D1, 18.0)], datetime(2026, 12, 9, 21, 0))


def test_full_precision_no_rounding():
    o = canonicalize_vix([(D1, 24.456)], T_NEXT)
    assert o.value == 24.456
    assert display_1dp(o) == "24.5"
    assert display_1dp(canonicalize_vix([], T_NEXT)) is None


def test_source_fetched_at_passthrough():
    o = canonicalize_vix([(D1, 18.0)], T_NEXT, source="S", fetched_at=T_NEXT)
    assert (o.source, o.fetched_at) == ("S", T_NEXT)


def test_constants_marked_candidate():
    t = SRC.read_text(encoding="utf-8")
    assert "候選、待發布實證" in t and vc.INPROGRESS_BUFFER_MIN == 30


# ── 突變：改動規則必須有測試變紅 ──
def _run_mutated(old, new):
    code = SRC.read_text(encoding="utf-8")
    assert code.count(old) == 1
    import sys
    import types
    name = "shared._vix_canonical_mut"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    try:
        exec(compile(code.replace(old, new), "mut", "exec"), mod.__dict__)
    finally:
        sys.modules.pop(name, None)
    return mod.__dict__


@pytest.mark.parametrize("old,new,probe", [
    ("et < cutoff", "et <= cutoff", "at_boundary"),
    ("INPROGRESS_BUFFER_MIN = 30", "INPROGRESS_BUFFER_MIN = 0", "before"),
    ("upper=VIX_FETCH_MAX", "upper=None", "upper"),
    ("seq[-1][0] > _et_now(now_utc).date()", "False", "future"),
    ("not (v == kept[0])", "False", "dup"),
    ("seq = [t for t in seq if t[0] != last_d]", "seq = seq[:-1]", "inprog2"),
    ("not _is_nan(v)", "True", "nan"),
    ('inprogress_policy == "drop" and ', "", "policy"),
    ("if inprogress_policy not in INPROGRESS_POLICIES:", "if False:", "policy_val"),
])
def test_mutations_detected(old, new, probe):
    ns = _run_mutated(old, new)
    f = ns["canonicalize_vix"]
    if probe == "at_boundary":
        exact = datetime(2026, 12, 9, 21, 45, tzinfo=timezone.utc)
        assert f([(D1, 18.0), (D2, 25.0)], exact).status != vc.STATUS_OK
    elif probe == "before":
        assert f([(D1, 18.0), (D2, 25.0)], T_BEFORE).status == vc.STATUS_OK
    elif probe == "future":
        assert f([(date(2026, 12, 11), 22.0)], T_NEXT).status == vc.STATUS_OK
    elif probe == "policy":
        assert f([(D1, 18.0), (D2, 25.0)], T_BEFORE, inprogress_policy="keep").value != 25.0
    elif probe == "policy_val":
        try:
            f([(D1, 18.0)], T_NEXT, inprogress_policy="bogus")
        except ValueError:
            raise AssertionError("mutation survived")
    elif probe == "inprog2":
        assert f([(D1, 18.0), (D2, 25.0), (D2, 25.0)], T_BEFORE).value != 18.0
    elif probe == "nan":
        assert f([(D1, float("nan")), (D1, 18.0)], T_NEXT).status != vc.STATUS_OK
    elif probe == "dup":
        assert f([(D1, 18.0), (D1, 19.0)], T_NEXT).status == vc.STATUS_OK
    else:
        assert f([(D1, 100.01)], T_NEXT).status == vc.STATUS_OK


# ── 隔離／無 consumer ──
def test_ast_isolation_l0():
    mods = set()
    for n in ast.walk(ast.parse(SRC.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    assert not (mods & {"streamlit", "src", "app", "app_ui2", "requests", "yfinance", "pandas"}), mods


#: Q6 分階段接線：目前**唯一**核准的 consumer＝Phase 1 的 F 路徑（dividend_station_service）。
#: S（macro_snapshot，Phase 3）／R（risk_radar）路徑尚未委派——新增任何其他來源檔 import 本模組須先更新此清單（並經總管核可）。
_APPROVED_SRC_CONSUMERS = ["src/services/dividend_station_service.py"]


def test_no_consumer_yet():
    """（守衛沿用原意：未核准的 consumer 不得出現；Phase 1 起白名單僅含 F 路徑。tests/ 下的測試／還原鏈不算 consumer。）"""
    hits = []
    for p in REPO.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if rel in ("shared/vix_canonical.py", "tests/test_vix_canonical.py") or rel.startswith((".git/", "node_modules/", "tests/")):
            continue
        if re.search(r"vix_canonical", p.read_text(encoding="utf-8", errors="ignore")):
            hits.append(rel)
    assert sorted(hits) == _APPROVED_SRC_CONSUMERS, hits
