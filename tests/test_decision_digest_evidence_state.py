"""證據狀態映射／有效期限／四時間（CANDIDATE 衍生純函式）— 逐項映射 AI2 裁定與 R7 L44／L45／L47。離線、零網路。"""
from __future__ import annotations

import ast
import itertools
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from shared.decision_digest import DataStatus as DS, MissingReason as MR
from shared.freshness_policy import FreshnessStatus as FS
from shared.trading_days import CalendarSets
from src.services import decision_digest_evidence_state as M
from src.services.decision_digest_evidence_state import (
    EvidenceTimes as ET, check_evidence_times as chk, map_to_r7_state as m, valid_until_daily as vud,
)

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src/services/decision_digest_evidence_state.py"
NP, UD, NA, NO = M.R7_NOT_PASSED, M.R7_UNDETERMINED, M.R7_NOT_APPLICABLE, M.R7_NO_OBJECTION


# ── ① 兩軸分開輸出 ─────────────────────────────────────────────────
def test_correctness_full_matrix_is_total_and_in_closed_set():
    for ds, mr in itertools.product(DS, [None, *MR]):
        assert m(ds, mr) in M.R7_STATES


@pytest.mark.parametrize("ds,mr,exp", [
    (DS.OK, None, NO),
    (DS.STALE, None, NO),                       # SF-1：STALE 不併入「未通過」（新鮮度另軸）
    (DS.INVALID, None, NP),
    (DS.PROXY, None, NP),
    (DS.MISSING, MR.NOT_APPLICABLE, NA),
    (DS.FAILED, MR.NOT_APPLICABLE, NA),
    (DS.MISSING, MR.CONTRACT_DRIFT, NP),
    (DS.FAILED, MR.CONTRACT_DRIFT, NP),
    (DS.MISSING, MR.NO_INPUT, UD),
    (DS.FAILED, MR.FETCH_FAILED, UD),
    (DS.MISSING, MR.NOT_ENOUGH_HISTORY, UD),
    (DS.MISSING, MR.NO_VARIATION, UD),
    (DS.MISSING, MR.NOT_DEFINED, UD),
    (DS.MISSING, MR.NOT_WIRED, UD),
    (DS.MISSING, None, UD),                     # 缺值無原因
    (DS.OK, MR.NOT_APPLICABLE, UD),             # 原因只該附在 missing／failed
    (DS.INVALID, MR.NO_INPUT, UD),
])
def test_correctness_table(ds, mr, exp):
    assert m(ds, mr) == exp


@pytest.mark.parametrize("bad", [("ok", None), (DS.OK, "no_input"), (None, None), (1, 2)])
def test_correctness_bad_types_are_undetermined_not_raise(bad):
    assert m(*bad) == UD


def test_correctness_ignores_freshness_by_signature():
    import inspect
    assert list(inspect.signature(m).parameters) == ["data_status", "missing_reason"]


def test_not_applicable_wins_over_everything_missing():
    assert m(DS.MISSING, MR.NOT_APPLICABLE) == NA


@pytest.mark.parametrize("fs,ds,exp", [
    (FS.FRESH, None, M.F_FRESH), (FS.FRESH, DS.OK, M.F_FRESH),
    (FS.STALE, None, M.F_STALE), (FS.STALE, DS.OK, M.F_STALE),
    (FS.MISSING, None, M.F_UNDETERMINED), (FS.UNDETERMINED, None, M.F_UNDETERMINED),
    (None, None, M.F_UNDETERMINED), (None, DS.OK, M.F_UNDETERMINED),
    (None, DS.STALE, M.F_STALE),
    (FS.FRESH, DS.STALE, M.F_UNDETERMINED),     # 矛盾
    ("fresh", None, M.F_UNDETERMINED), (FS.FRESH, "ok", M.F_UNDETERMINED),
])
def test_freshness_axis_table(fs, ds, exp):
    assert M.freshness_axis(fs, ds) == exp


def test_freshness_axis_total_and_closed():
    for fs, ds in itertools.product([None, *FS], [None, *DS]):
        assert M.freshness_axis(fs, ds) in M.FRESHNESS_AXIS_STATES


def test_axes_are_independent_stale_never_becomes_not_passed():
    # 同一筆 STALE 值：正確性無異議、新鮮度 stale —— 兩軸各自輸出，不合成
    assert (m(DS.STALE), M.freshness_axis(FS.STALE, DS.STALE)) == (NO, M.F_STALE)


def test_no_new_datastatus_value_introduced():
    assert {x.value for x in DS} == {"ok", "stale", "missing", "proxy", "failed", "invalid"}   # R7 L47：不新增列舉值


# ── ② 有效期限 ─────────────────────────────────────────────────────
def _cal(closed=(), years=(2026, 2027)):
    return CalendarSets(closed=frozenset(closed), trading=frozenset(), unclassified=frozenset(),
                        covered_years=frozenset(years))


def test_valid_until_twse_three_trading_days():
    # 2026-12-10(四)：後續交易日 11(五)=1、14(一)=2、15(二)=3 → 最後 FRESH＝12/15，12/16 起 STALE
    r = vud(date(2026, 12, 10), calendar=_cal())
    assert (r.valid_until, r.reason) == (date(2026, 12, 15), M.REASON_OK)


def test_valid_until_skips_closed_days():
    r = vud(date(2026, 12, 10), calendar=_cal(closed=[date(2026, 12, 14)]))
    assert r.valid_until == date(2026, 12, 16)                      # 12/14 休市不計


def test_valid_until_boundary_matches_assess_daily_exactly():
    from shared.freshness_policy import assess_daily
    cal = _cal()
    for as_of in [date(2026, 12, 7) + timedelta(days=i) for i in range(14)]:
        r = vud(as_of, calendar=cal)
        assert assess_daily(as_of, today=r.valid_until, calendar=cal).status is FS.FRESH
        assert assess_daily(as_of, today=r.valid_until + timedelta(days=1), calendar=cal).status is FS.STALE


def test_valid_until_weekday_calendar_needs_no_table():
    r = vud(date(2026, 12, 10), calendar=None, calendar_kind="weekday")
    assert r.valid_until == date(2026, 12, 15) and r.reason == M.REASON_OK


def test_valid_until_missing_calendar_is_undetermined_not_guessed():
    r = vud(date(2026, 12, 10), calendar=None)
    assert (r.valid_until, r.reason) == (None, M.REASON_CALENDAR_UNDETERMINED)


def test_valid_until_crossing_uncovered_year_is_undetermined():
    r = vud(date(2026, 12, 30), calendar=_cal(years=(2026,)))
    assert r.valid_until is None and r.reason == M.REASON_CALENDAR_UNDETERMINED


@pytest.mark.parametrize("bad", [None, "2026-12-10", datetime(2026, 12, 10, 1, 0), 20261210])
def test_valid_until_bad_as_of(bad):
    r = vud(bad, calendar=_cal())
    assert (r.valid_until, r.reason) == (None, M.REASON_AS_OF_MISSING)


def test_valid_until_max_lag_only_stricter():
    assert vud(date(2026, 12, 10), calendar=_cal(), max_lag=0).valid_until == date(2026, 12, 10)
    with pytest.raises(ValueError):
        vud(date(2026, 12, 10), calendar=_cal(), max_lag=-1)


@pytest.mark.parametrize("bad", [4, 99, True, 1.5, "3", None])
def test_max_lag_looser_than_approved_or_bad_type_raises(bad):
    with pytest.raises(ValueError):
        vud(date(2026, 12, 10), calendar=_cal(), max_lag=bad)


def test_max_lag_equal_to_approved_ok():
    assert vud(date(2026, 12, 10), calendar=_cal(), max_lag=3).valid_until == date(2026, 12, 15)


def test_valid_until_rejects_pandas_timestamp_as_of():
    pd = pytest.importorskip("pandas")
    r = vud(pd.Timestamp("2026-12-10"), calendar=_cal())
    assert (r.valid_until, r.reason) == (None, M.REASON_AS_OF_MISSING)


def test_monthly_is_always_policy_unverified():
    r = M.valid_until_monthly(date(2026, 11, 1), lag_key="ism_pmi")
    assert (r.valid_until, r.reason) == (None, M.REASON_POLICY_UNVERIFIED)


def test_not_a_ttl_no_wall_clock_dependency():
    """程式碼（不含 docstring）不得出現時鐘呼叫或自造 lag／TTL 識別字。"""
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    idents = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | \
             {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not idents & {"now", "today", "utcnow", "time", "MACRO_PUBLICATION_LAG_DAYS", "monthly_release_status",
                         "assess_monthly", "ttl", "TTL"}, idents & {"now", "today", "utcnow", "time"}


# ── ③ 四時間 ───────────────────────────────────────────────────────
TW = timezone(timedelta(hours=8))
A = date(2026, 12, 8)
P = date(2026, 12, 9)
ACQ = datetime(2026, 12, 9, 20, 0, tzinfo=TW)
EV = datetime(2026, 12, 10, 9, 0, tzinfo=TW)


def full(**kw):
    base = dict(as_of=A, as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=P, acquired_at=ACQ, evaluated_at=EV)
    base.update(kw)
    return ET(**base)


def test_all_present_ok_and_pit_provable():
    r = chk(full())
    assert r.ok and r.nv_fields == () and r.pit_provable and r.violations == ()


def test_missing_fields_are_nv_not_filled_and_not_violations():
    r = chk(ET())
    assert r.ok and set(r.nv_fields) == {"as_of", "as_of_basis", "published_on", "acquired_at", "evaluated_at"}
    assert not r.pit_provable


def test_publication_date_missing_means_pit_not_provable():
    r = chk(full(published_on=None))
    assert r.ok and r.nv_fields == ("published_on",) and not r.pit_provable


def test_as_of_basis_unknown_is_nv_not_assumed():
    r = chk(full(as_of_basis=None))
    assert r.nv_fields == ("as_of_basis",) and not r.pit_provable      # SF-3：任一時間欄 NV → 不可證


def test_bad_basis_value():
    assert chk(full(as_of_basis="x")).violations == (M.V_BAD_BASIS,)


@pytest.mark.parametrize("kw,code", [
    (dict(published_on=date(2026, 12, 7)), M.V_PUBLISHED_BEFORE_AS_OF),
    (dict(acquired_at=datetime(2026, 12, 8, 23, 0, tzinfo=TW)), M.V_ACQUIRED_BEFORE_PUBLISHED),
    (dict(evaluated_at=datetime(2026, 12, 9, 19, 0, tzinfo=TW)), M.V_EVALUATED_BEFORE_ACQUIRED),
    (dict(as_of=date(2026, 12, 11), published_on=None), M.V_AS_OF_AFTER_ACQUIRED),
])
def test_ordering_violations(kw, code):
    r = chk(full(**kw))
    assert code in r.violations and not r.ok and not r.pit_provable


def test_timezone_conversion_uses_taipei_date():
    # UTC 2026-12-09 17:00 ＝ 台北 12-10 01:00；發布日 12-09 → 取得台北日 12-10 ≥ 12-09 → ok；評估台北日 12-11 > 發布日 → 可證
    r = chk(full(published_on=date(2026, 12, 9), acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc),
                 evaluated_at=datetime(2026, 12, 11, 2, 0, tzinfo=TW)))
    assert r.ok and r.pit_provable
    # 取得時刻 UTC 12-09 17:00（台北 12-10）、發布日 12-10 → 取得台北日 ≥ 發布日 → ok
    r2 = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc),
                  evaluated_at=datetime(2026, 12, 10, 2, 0, tzinfo=TW)))
    assert r2.ok and not r2.pit_provable                       # 發布日＝評估日 → 僅日粒度 → 不可證


@pytest.mark.parametrize("kw", [dict(as_of=datetime(2026, 12, 8)), dict(published_on="2026-12-09"),
                                dict(acquired_at=datetime(2026, 12, 9, 20, 0)),      # naive
                                dict(evaluated_at=EV.replace(tzinfo=None))])
def test_bad_types_and_naive_datetimes_rejected(kw):
    r = chk(full(**kw))
    assert M.V_TYPE in r.violations and not r.ok and not r.pit_provable


def test_non_times_object():
    assert chk(None).violations == (M.V_TYPE,) and not chk({"as_of": A}).ok


def test_same_day_publication_and_evaluation_is_not_pit_provable():
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 8, 0, tzinfo=TW),
                 evaluated_at=datetime(2026, 12, 10, 9, 0, tzinfo=TW)))
    assert r.ok and not r.pit_provable                       # SF-3：日粒度無法證明已過可信時點（如 TWSE 17:00）
    r2 = chk(full(published_on=date(2026, 12, 11), acquired_at=datetime(2026, 12, 11, 8, 0, tzinfo=TW)))
    assert not r2.pit_provable and M.V_EVALUATED_BEFORE_ACQUIRED in r2.violations


@pytest.mark.parametrize("name", ["as_of", "as_of_basis", "published_on", "acquired_at", "evaluated_at"])
def test_any_nv_field_means_not_pit_provable(name):
    r = chk(full(**{name: None}))
    assert not r.pit_provable and name in r.nv_fields


def test_pandas_timestamp_aware_accepted_as_datetime_but_not_as_date():
    pd = pytest.importorskip("pandas")
    ok = chk(full(acquired_at=pd.Timestamp("2026-12-09 20:00", tz="Asia/Taipei"),
                  evaluated_at=pd.Timestamp("2026-12-10 09:00", tz="Asia/Taipei")))
    assert ok.ok and ok.pit_provable
    bad = chk(full(published_on=pd.Timestamp("2026-12-09")))
    assert M.V_TYPE in bad.violations
    naive = chk(full(acquired_at=pd.Timestamp("2026-12-09 20:00")))
    assert M.V_TYPE in naive.violations


# ── 純度／零 caller／import 白名單 ─────────────────────────────────
def test_imports_whitelist_and_purity():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
           {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert mods <= {"__future__", "dataclasses", "datetime", "typing", "shared.decision_digest",
                    "shared.freshness_policy", "shared.trading_days"}, mods
    body = SRC.read_text(encoding="utf-8")
    for bad in ("open(", "requests", "socket", "subprocess", "os.environ", "print(", "random"):
        assert bad not in body, bad


def test_no_production_caller_import_in_repo():
    hits = []
    for p in REPO.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith(("tests/", ".git/")) or "/." in rel or p == SRC:
            continue
        if "decision_digest_evidence_state" in p.read_text(encoding="utf-8", errors="ignore"):
            hits.append(rel)
    assert hits == []
