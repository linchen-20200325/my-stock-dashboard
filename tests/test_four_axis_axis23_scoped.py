"""R2-FOURAXIS-AXIS23-SCOPED：②正確性（僅結構）／③新鮮度（僅日頻）＋①④ 逐字不變。"""
from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from shared.freshness_policy import DAILY_MAX_LAG_TRADING_DAYS
from shared.trading_days import CalendarSets
from shared.ui2_contract.models import FieldState, JudgementState
from src.compute.health import four_axis_data_health as m
from src.compute.health.four_axis_data_health import (
    CorrectnessRecord, Denominator, FreshnessInput, SegmentInput, assess_four_axis_data_health,
)
from src.compute.health.four_axis_status_payload import build_four_axis_status_payload

U = JudgementState.UNDETERMINABLE
TODAY = date(2026, 12, 7)  # 週一


def _rec(**over):
    base = dict(record_id="r", source="FRED", as_of="2026-12-04", unit="pct", currency="USD",
                rights_status="verified")
    base.update(over)
    return CorrectnessRecord(**base)


def _cal(closed=(), years=(2026,)):
    return CalendarSets(closed=frozenset(closed), trading=frozenset(), unclassified=frozenset(),
                        covered_years=frozenset(years))


# ── ② ────────────────────────────────────────────────────────────────
def test_correctness_all_present_only_structural_never_correct():
    ax = m.assess_correctness([_rec()])
    it = ax.items[0]
    assert ax.scope == it.scope == "structural_only"
    assert it.checked == "structural_complete" and it.judgement is None and it.reasons == ()
    assert (ax.complete_count, ax.incomplete_count) == (1, 0)
    text = (repr(ax) + json.dumps(dataclasses.asdict(ax), default=str)).lower()
    assert "correct\"" not in text and "passed" not in text and "ok" not in text.replace("rights", "")
    assert {f.name for f in dataclasses.fields(it)} == {
        "record_id", "scope", "checked", "judgement", "missing_fields", "reasons"}


@pytest.mark.parametrize("fld", m.CORRECTNESS_REQUIRED_FIELDS)
@pytest.mark.parametrize("empty", [None, "", "  "])
def test_each_of_five_fields_missing_is_incomplete_with_field_name(fld, empty):
    ax = m.assess_correctness([_rec(**{fld: empty})])
    it = ax.items[0]
    assert it.judgement is U and it.checked is None
    assert it.missing_fields == (fld,) and m.REASON_FIELD_MISSING in it.reasons
    assert (ax.complete_count, ax.incomplete_count) == (0, 1)


@pytest.mark.parametrize("rights", ["unverified", "pending", "已核?", False, 0])
def test_rights_unverified_not_released(rights):
    ax = m.assess_correctness([_rec(rights_status=rights), _rec()])
    bad, good = ax.items
    assert bad.reasons == (m.REASON_RIGHTS_UNVERIFIED,) and bad.judgement is U and bad.checked is None
    assert good.checked == "structural_complete"
    assert (ax.complete_count, ax.incomplete_count) == (1, 1)


def test_rights_status_chinese_verified_accepted():
    assert m.assess_correctness([_rec(rights_status="已核")]).items[0].checked == "structural_complete"


@pytest.mark.parametrize("v", [float("nan"), float("inf"), float("-inf"), None, "3", True])
def test_value_not_finite(v):
    it = m.assess_correctness([_rec(has_value=True, value=v)]).items[0]
    assert it.reasons == (m.REASON_VALUE_NOT_FINITE,) and it.judgement is U


def test_value_zero_is_valid_and_value_ignored_when_not_provided():
    assert m.assess_correctness([_rec(has_value=True, value=0)]).items[0].checked == "structural_complete"
    assert m.assess_correctness([_rec(has_value=False, value=float("nan"))]).items[0].checked \
        == "structural_complete"


def test_correctness_multiple_reasons_and_bad_record_object():
    it = m.assess_correctness([_rec(unit=None, rights_status="x", has_value=True, value=float("nan"))]).items[0]
    assert set(it.reasons) == {m.REASON_FIELD_MISSING, m.REASON_RIGHTS_UNVERIFIED, m.REASON_VALUE_NOT_FINITE}
    bad = m.assess_correctness([{"source": "x"}]).items[0]
    assert bad.judgement is U and bad.missing_fields == m.CORRECTNESS_REQUIRED_FIELDS


# ── ③ ────────────────────────────────────────────────────────────────
def _fi(as_of, freq="daily", **kw):
    return FreshnessInput("x", freq, as_of, **kw)


def _one(as_of, *, today=TODAY, cal=None, **kw):
    cal = _cal() if cal is None else cal
    return m.assess_freshness([_fi(as_of, **kw)], today, cal).items[0]


def test_lag_boundary_3_fresh_4_stale():
    assert DAILY_MAX_LAG_TRADING_DAYS == 3
    f = _one(date(2026, 12, 2))   # 週三；其後 Thu/Fri/Mon = 3
    assert (f.field_state, f.lag, f.judgement) == (FieldState.OK, 3, None)
    s = _one(date(2026, 12, 1))   # 週二；4
    assert (s.field_state, s.lag, s.judgement) == (FieldState.STALE, 4, None)
    assert f.scope == "daily_trading_day_only"


def test_seven_day_closure_counts_trading_days_not_calendar_days():
    today = date(2026, 12, 10)  # 週四
    closed = [date(2026, 12, d) for d in (2, 3, 4, 5, 6, 7, 8)]
    f = _one(date(2026, 12, 1), today=today, cal=_cal(closed))
    assert f.field_state is FieldState.OK and f.lag == 2


@pytest.mark.parametrize("freq", ["monthly", "quarterly", "yearly", "event", None, 5])
def test_non_daily_out_of_scope_undeterminable(freq):
    it = _one(date(2026, 12, 4), freq=freq)
    assert it.judgement is U and it.field_state is None
    assert it.reasons == (m.REASON_FREQUENCY_OUT_OF_SCOPE,)


def test_as_of_missing_invalid_and_future():
    assert _one(None).reasons == (m.REASON_AS_OF_MISSING,)
    for bad in ("2026-12-04", datetime(2026, 12, 4), TODAY + timedelta(days=1)):
        assert _one(bad).reasons == (m.REASON_AS_OF_INVALID,)


def test_calendar_unavailable():
    ax = m.assess_freshness([_fi(date(2026, 12, 4))], TODAY, None)
    assert ax.items[0].reasons == (m.REASON_CALENDAR_UNAVAILABLE,) and ax.items[0].judgement is U
    # 美股指標走平日曆，不需休市表
    w = m.assess_freshness([_fi(date(2026, 12, 4), calendar_kind="weekday")], TODAY, None).items[0]
    assert w.field_state is FieldState.OK
    bad = m.assess_freshness([_fi(date(2026, 12, 4), calendar_kind="nyse")], TODAY, _cal()).items[0]
    assert bad.reasons == (m.REASON_CALENDAR_UNAVAILABLE,)


def test_lag_unknown_calendar_when_year_not_covered():
    # 2027 未涵蓋：落後區間 lower<=3<upper → 無法判定
    today = date(2027, 1, 6)       # 週三
    it = m.assess_freshness([_fi(date(2026, 12, 31))], today, _cal(years=(2026,))).items[0]
    assert it.judgement is U and it.reasons == (m.REASON_LAG_UNKNOWN_CALENDAR,)


def test_counts_not_summed_and_no_inputs():
    ax = m.assess_freshness(
        [_fi(date(2026, 12, 4)), _fi(date(2026, 12, 1)), _fi(None), _fi(date(2026, 12, 4), freq="monthly")],
        TODAY, _cal())
    assert (ax.complete_count, ax.incomplete_count, ax.out_of_scope_count) == (2, 1, 1)
    assert ax.judgement is None
    assert not {f.name for f in dataclasses.fields(ax)} & {"score", "ratio", "total", "overall"}
    with pytest.raises(TypeError):
        m.assess_freshness([_fi(date(2026, 12, 4))], None, _cal())


def test_threshold_constant_imported_not_redefined():
    src = Path(m.__file__).read_text(encoding="utf-8")
    assert "max_lag" not in src and "DAILY_MAX_LAG" not in src.replace("DAILY_MAX_LAG_TRADING_DAYS", "")
    tree = ast.parse(src)
    ints = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) is int
            and n.value not in (0, 1)]
    assert 3 not in ints


# ── 狀態映射：不新增第 6 態 ───────────────────────────────────────────
def test_no_sixth_state():
    from shared.ui2_contract.models import FieldState as FS
    assert {x.name for x in FS} == {"OK", "MISSING", "STALE", "UNAVAILABLE", "NOT_EVALUATED"}
    assert {x.name for x in JudgementState} == {"UNDETERMINABLE"}
    ax = m.assess_freshness([_fi(date(2026, 12, 4)), _fi(date(2026, 12, 1)), _fi(None)], TODAY, _cal())
    for it in ax.items:
        assert it.field_state in (FS.OK, FS.STALE, None) and it.judgement in (U, None)
        assert (it.field_state is None) == (it.judgement is U)


# ── payload 與入口 ───────────────────────────────────────────────────
def _health(**kw):
    return assess_four_axis_data_health([Denominator("a", 4)], {"a": 4}, None, **kw)


def test_payload_scoped_axes_plain_dict_json_and_counts():
    h = _health(correctness_records=[_rec(), _rec(unit=None)],
                freshness_items=[_fi(date(2026, 12, 4)), _fi(None, freq="monthly")], today=TODAY, calendar=_cal())
    d = build_four_axis_status_payload(h).to_plain_dict()
    json.dumps(d)
    c, f = d["axes"][1], d["axes"][2]
    assert c["scope"] == "structural_only" and c["counts"] == {
        "complete_count": 1, "incomplete_count": 1, "out_of_scope_count": None}
    assert c["items"][1]["missing_fields"] == ["unit"] and c["items"][0]["checked"] == "structural_complete"
    assert f["scope"] == "daily_trading_day_only" and f["counts"] == {
        "complete_count": 1, "incomplete_count": 0, "out_of_scope_count": 1}
    assert f["items"][0]["field_state"] == "ok" and f["items"][1]["judgement"] == "undeterminable"
    assert f["items"][1]["reasons"] == ["frequency_out_of_scope"]
    forbidden = {"score", "overall", "weighted", "composite", "light", "grade", "total_score"}
    assert not forbidden & set(_keys(d))


def _keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from _keys(v)


def test_default_payload_without_records_is_undeterminable_with_scope():
    d = build_four_axis_status_payload(_health()).to_plain_dict()
    c, f = d["axes"][1], d["axes"][2]
    assert (c["judgement"], c["reasons"], c["scope"]) == ("undeterminable", ["records_missing"], "structural_only")
    assert (f["judgement"], f["reasons"]) == ("undeterminable", ["as_of_missing"])
    assert all(v is None for v in c["counts"].values()) and all(v is None for v in f["counts"].values())


def test_service_does_not_fabricate_records_and_passes_through():
    from src.services import four_axis_data_health_service as S
    d = S.get_four_axis_status_supply().to_plain_dict()["payload"]
    assert d["axes"][1]["reasons"] == ["records_missing"] and d["axes"][2]["reasons"] == ["as_of_missing"]
    d2 = S.get_four_axis_status_supply(correctness_records=[_rec()], freshness_items=[_fi(date(2026, 12, 4))],
                                       today=TODAY, calendar=_cal()).to_plain_dict()["payload"]
    assert d2["axes"][1]["counts"]["complete_count"] == 1 and d2["axes"][2]["items"][0]["field_state"] == "ok"


# ── ①④ 輸出逐字不變（基準 sha 取自 base 13f6adfe 的實跑）──────────────────
_BASE_SHA = "f98d6b8a385d3ac9a4b413a7134ec00bf896cd4f339701c2718e1ebc18e9609d"


def test_axis1_and_axis4_output_verbatim_unchanged():
    from src.compute.health.four_axis_denominator_universe import DenominatorUniverse  # noqa: F401
    G = [SegmentInput("market", True), SegmentInput("risk_cap", True),
         SegmentInput("holdings", False, "stale"), SegmentInput("actions", True)]
    B = [SegmentInput("market", True, "stale"), SegmentInput("risk_cap", True),
         SegmentInput("holdings", True), SegmentInput("actions", True)]
    D = [Denominator("a", 10, "doc", "c1"), Denominator("b", None), Denominator("c", 4), Denominator("d", 0)]
    out = []
    for acq, seg in (({"a": 3, "c": 4, "zz": 1}, G), (None, B), ({"a": "7"}, None)):
        h = assess_four_axis_data_health(D, acq, seg)
        p = build_four_axis_status_payload(h).to_plain_dict()
        out.append(json.dumps({"acq": p["axes"][0], "ob": p["axes"][3], "u": p["denominator_universe"],
                               "pv": p["provenance"]}, sort_keys=True, ensure_ascii=False))
        out.append(repr(h.acquisition))
        out.append(repr(h.onebrain))
    assert hashlib.sha256("\n".join(out).encode()).hexdigest() == _BASE_SHA


def test_axis1_and_axis4_output_unaffected_by_axis23_inputs():
    D = [Denominator("a", 10)]
    base = assess_four_axis_data_health(D, {"a": 3}, None)
    rich = assess_four_axis_data_health(D, {"a": 3}, None, correctness_records=[_rec()],
                                        freshness_items=[_fi(date(2026, 12, 4))], today=TODAY, calendar=_cal())
    assert repr(base.acquisition) == repr(rich.acquisition) and repr(base.onebrain) == repr(rich.onebrain)
    a = build_four_axis_status_payload(base).to_plain_dict()["axes"]
    b = build_four_axis_status_payload(rich).to_plain_dict()["axes"]
    assert a[0] == b[0] and a[3] == b[3]


def test_module_still_pure_and_no_digest_import():
    tree = ast.parse(Path(m.__file__).read_text(encoding="utf-8"))
    mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any("digest" in x or x.startswith(("src.data", "src.services", "streamlit")) for x in mods)
