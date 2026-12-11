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
def test_rights_fail_closed_no_existing_machine_readable_field():
    """repo 無既有權利欄 → 每筆一律 rights_unverified，不以字串比對推定已核。
    S3（R7:44）：權利未核改為獨立原因碼揭露，不再使結構完整的筆數歸 0。"""
    assert m.RIGHTS_VERIFIED_SOURCE_AVAILABLE is False
    assert not hasattr(m, "RIGHTS_VERIFIED_VALUES")
    for rights in ("verified", "已核", "unverified", None, True, 1):
        ax = m.assess_correctness([_rec(rights_status=rights)])
        it = ax.items[0]
        assert m.REASON_RIGHTS_UNVERIFIED in it.reasons and it.judgement is None
        assert it.checked == m.CHECKED_STRUCTURAL_COMPLETE      # 結構完整（⛔ 不是「正確」；權利另揭露）
        assert (ax.complete_count, ax.incomplete_count) == (1, 0)
    # 結構缺陷仍使該筆未完整，且權利原因碼並存
    bad = m.assess_correctness([_rec(unit=None)]).items[0]
    assert bad.judgement is U and bad.checked is None and m.REASON_RIGHTS_UNVERIFIED in bad.reasons
    assert ax.scope == "structural_only"


def test_correctness_item_shape_and_no_correct_word():
    ax = m.assess_correctness([_rec()])
    it = ax.items[0]
    assert ax.scope == it.scope == "structural_only" and it.reasons == (m.REASON_RIGHTS_UNVERIFIED,)
    # A-6 單調加嚴：維持「精確集合相等」，僅具名新增兩個逐項血緣鍵（無萬用字元）
    assert {f.name for f in dataclasses.fields(it)} == {
        "record_id", "scope", "checked", "judgement", "missing_fields", "reasons", "as_of", "source"}
    # 新鍵值域：as_of＝None 或嚴格 YYYY-MM-DD 真實日曆日；source＝None 或非空字串（上游原樣透傳）
    assert it.as_of is None or (isinstance(it.as_of, str) and len(it.as_of) == 10
                                and date.fromisoformat(it.as_of).isoformat() == it.as_of)
    assert it.source is None or (isinstance(it.source, str) and it.source.strip() != "")
    assert (it.as_of, it.source) == ("2026-12-04", "FRED")   # 本筆 fixture 自帶值，逐字不變
    # 缺值走 None，不補任何值
    none_it = m.assess_correctness([_rec(as_of=None, source=None)]).items[0]
    assert (none_it.as_of, none_it.source) == (None, None)


@pytest.mark.parametrize("fld", m.CORRECTNESS_REQUIRED_FIELDS)
@pytest.mark.parametrize("empty", [None, "", "  "])
def test_each_of_five_fields_missing_reports_field_name(fld, empty):
    it = m.assess_correctness([_rec(**{fld: empty})]).items[0]
    assert it.judgement is U and it.checked is None
    assert it.missing_fields == (fld,) and m.REASON_FIELD_MISSING in it.reasons


@pytest.mark.parametrize("v", [float("nan"), float("inf"), float("-inf"), None, "3", True])
def test_value_not_finite(v):
    it = m.assess_correctness([_rec(has_value=True, value=v)]).items[0]
    assert m.REASON_VALUE_NOT_FINITE in it.reasons and it.judgement is U


def test_value_zero_is_finite_and_ignored_when_not_provided():
    assert m.REASON_VALUE_NOT_FINITE not in m.assess_correctness([_rec(has_value=True, value=0)]).items[0].reasons
    assert m.REASON_VALUE_NOT_FINITE not in m.assess_correctness(
        [_rec(has_value=False, value=float("nan"))]).items[0].reasons


def test_correctness_multiple_reasons_and_bad_record_object():
    it = m.assess_correctness([_rec(unit=None, has_value=True, value=float("nan"))]).items[0]
    assert set(it.reasons) == {m.REASON_FIELD_MISSING, m.REASON_RIGHTS_UNVERIFIED, m.REASON_VALUE_NOT_FINITE}
    bad = m.assess_correctness([{"source": "x"}]).items[0]
    assert bad.judgement is U and bad.missing_fields == m.CORRECTNESS_REQUIRED_FIELDS


# ── ③ ────────────────────────────────────────────────────────────────
def _fi(as_of, freq="daily", **kw):
    kw.setdefault("calendar_kind", "twse")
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
    for kind in ("nyse", None):   # 未知／無出處 → 不自行指派
        bad = m.assess_freshness([_fi(date(2026, 12, 4), calendar_kind=kind)], TODAY, _cal()).items[0]
        assert bad.reasons == (m.REASON_CALENDAR_UNAVAILABLE,) and bad.judgement is U


def test_calendar_kind_from_policy_reads_existing_setting_only():
    from shared.freshness_policy import FRESHNESS_POLICY, DailyPolicy
    for k, p in FRESHNESS_POLICY.items():
        want = p.calendar if type(p) is DailyPolicy else None
        assert m.calendar_kind_from_policy(k) == want
    assert m.calendar_kind_from_policy("VIX_Index") == "weekday"
    assert m.calendar_kind_from_policy("不存在") is None and m.calendar_kind_from_policy(None) is None


def test_data_registry_has_no_calendar_or_rights_field():
    """ast 讀 registry（不 import 整包）：欄位集不含 calendar／rights → 兩者皆無出處。"""
    t = ast.parse(Path("src/data/core/data_registry.py").read_text(encoding="utf-8"))
    reg = next(ast.literal_eval(n.value) for n in t.body
               if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "DATA_REGISTRY")
    keys = set().union(*(set(e) for e in reg))
    assert not {k for k in keys if "calendar" in k.lower() or "right" in k.lower() or "licen" in k.lower()}
    assert sum(1 for e in reg if e["frequency"] == "daily") == 39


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
        "complete_count": 1, "incomplete_count": 0, "out_of_scope_count": 1,
        "fresh_count": 1, "stale_count": 0}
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
    # S3：權利未核不再使結構完整筆數歸 0
    assert d2["axes"][1]["counts"]["complete_count"] == 1 and d2["axes"][2]["items"][0]["field_state"] == "ok"


# ── ①④ 輸出逐字不變 ─────────────────────────────────────────────────────
# A-6 單調加嚴：_OLD_SHA 為 base 13f6adfe 實跑之原 golden（原斷言所守）；_NEW_SHA 為加入 as_of／source
# 逐項血緣鍵後、**未剝除任何鍵**之完整輸出 golden。另以「只剝除新鍵」之同一序列化重算並斷言＝_OLD_SHA，
# 證明判定內容（①④ 全部既有欄位）逐字不變——兩個 sha 皆寫死，剝除僅限 ④ segments 的 as_of／source 兩鍵。
_OLD_SHA = "f98d6b8a385d3ac9a4b413a7134ec00bf896cd4f339701c2718e1ebc18e9609d"
_NEW_SHA = "fa3253a80b278a9a8354a59a70fc778df58b5f092cfeb9acaec9458b26f306c1"
_NEW_SEG_REPR_TAIL = ", source=None, as_of=None)"   # SegmentHealth repr 新增之尾端（此情境輸入皆無血緣 ⇒ 恆 None）


def _axis14_serialise(strip_new_keys: bool):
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
        ob, ob_repr = p["axes"][3], repr(h.onebrain)
        if strip_new_keys:
            ob = dict(ob)
            if "segments" in ob:
                new_keys = {"as_of", "source"}
                assert all(set(sg) >= new_keys for sg in ob["segments"])   # 新鍵確實存在才剝（不存在＝剝除無意義）
                ob["segments"] = [{k: v for k, v in sg.items() if k not in new_keys} for sg in ob["segments"]]
            ob_repr = ob_repr.replace(_NEW_SEG_REPR_TAIL, ")")
        out.append(json.dumps({"acq": p["axes"][0], "ob": ob, "u": p["denominator_universe"],
                               "pv": p["provenance"]}, sort_keys=True, ensure_ascii=False))
        out.append(repr(h.acquisition))
        out.append(ob_repr)
    return hashlib.sha256("\n".join(out).encode()).hexdigest()


def test_axis1_and_axis4_output_verbatim_unchanged():
    # 新 golden：完整輸出（不剝任何鍵）
    assert _axis14_serialise(strip_new_keys=False) == _NEW_SHA
    # 只剝除兩個新鍵後，必須逐字等於原 golden ⇒ 判定內容未變
    assert _axis14_serialise(strip_new_keys=True) == _OLD_SHA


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


# ── ③ fresh／stale 分計（D-QA-1403 SHOULD，AI2 採納）────────────────────
def test_freshness_fresh_stale_split_mixed():
    ax = m.assess_freshness(
        [_fi(date(2026, 12, 4)), _fi(date(2026, 12, 3)), _fi(date(2026, 12, 2)), _fi(date(2026, 12, 1)),
         _fi(date(2026, 11, 20)), _fi(None), _fi(date(2026, 12, 4), freq="monthly")],
        TODAY, _cal())
    assert (ax.fresh_count, ax.stale_count) == (3, 2)
    assert ax.complete_count == 5 and ax.incomplete_count == 1 and ax.out_of_scope_count == 1
    assert ax.fresh_count + ax.stale_count == ax.complete_count   # ≤ 可判定數
    d = build_four_axis_status_payload(_health(freshness_items=[_fi(date(2026, 12, 4)), _fi(date(2026, 12, 1))],
                                               today=TODAY, calendar=_cal())).to_plain_dict()
    c = d["axes"][2]["counts"]
    assert (c["complete_count"], c["fresh_count"], c["stale_count"]) == (2, 1, 1)
    assert "fresh_count" not in d["axes"][1]["counts"]   # ② 不受影響


def test_freshness_split_none_when_nothing_judgeable():
    ax = m.assess_freshness([_fi(None), _fi(date(2026, 12, 4), freq="monthly")], TODAY, _cal())
    assert (ax.fresh_count, ax.stale_count) == (None, None)
    assert ax.complete_count == 0
    empty = m.assess_freshness(None, TODAY, _cal())
    assert (empty.fresh_count, empty.stale_count) == (None, None)
    d = build_four_axis_status_payload(_health(freshness_items=[_fi(None)], today=TODAY, calendar=_cal())).to_plain_dict()
    assert d["axes"][2]["counts"]["fresh_count"] is None and d["axes"][2]["counts"]["stale_count"] is None
