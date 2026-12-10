"""證據狀態映射／有效期限／四時間（CANDIDATE 衍生純函式）— 逐項映射 AI2 裁定與 R7 L45／L46／L48。離線、零網路。"""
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


# ── ① 映射 ─────────────────────────────────────────────────────────
def test_full_matrix_is_total_and_in_closed_set():
    """所有 (DataStatus × FreshnessStatus|None × MissingReason|None) 組合都回四值之一（不 raise）。"""
    for ds, fs, mr in itertools.product(DS, [None, *FS], [None, *MR]):
        assert m(ds, fs, mr) in M.R7_STATES


@pytest.mark.parametrize("ds,fs,mr,exp", [
    (DS.OK, FS.FRESH, None, NO),
    (DS.OK, FS.STALE, None, NP),
    (DS.OK, FS.MISSING, None, UD),
    (DS.OK, FS.UNDETERMINED, None, UD),
    (DS.OK, None, None, UD),                      # 缺新鮮度＝無法判定（無已核門檻不判新舊）
    (DS.STALE, FS.STALE, None, NP),
    (DS.STALE, None, None, NP),
    (DS.STALE, FS.FRESH, None, UD),               # 矛盾
    (DS.INVALID, FS.FRESH, None, NP),
    (DS.PROXY, FS.FRESH, None, NP),
    (DS.MISSING, None, MR.NOT_APPLICABLE, NA),
    (DS.FAILED, None, MR.NOT_APPLICABLE, NA),
    (DS.MISSING, None, MR.CONTRACT_DRIFT, NP),
    (DS.FAILED, FS.FRESH, MR.CONTRACT_DRIFT, NP),
    (DS.MISSING, None, MR.NO_INPUT, UD),
    (DS.FAILED, None, MR.FETCH_FAILED, UD),
    (DS.MISSING, None, MR.NOT_ENOUGH_HISTORY, UD),
    (DS.MISSING, None, MR.NO_VARIATION, UD),
    (DS.MISSING, None, MR.NOT_DEFINED, UD),
    (DS.MISSING, None, MR.NOT_WIRED, UD),
    (DS.MISSING, None, None, UD),                 # 缺值無原因
    (DS.OK, FS.FRESH, MR.NOT_APPLICABLE, UD),     # 原因只該附在 missing／failed
    (DS.INVALID, None, MR.NO_INPUT, UD),
])
def test_mapping_table(ds, fs, mr, exp):
    assert m(ds, fs, mr) == exp


@pytest.mark.parametrize("bad", [("ok", FS.FRESH, None), (DS.OK, "fresh", None), (DS.OK, FS.FRESH, "no_input"),
                                 (None, None, None), (1, 2, 3)])
def test_bad_types_are_undetermined_not_raise(bad):
    assert m(*bad) == UD


def test_no_objection_is_never_reached_without_ok_and_fresh():
    for ds, fs, mr in itertools.product(DS, [None, *FS], [None, *MR]):
        if m(ds, fs, mr) == NO:
            assert (ds, fs, mr) == (DS.OK, FS.FRESH, None)


def test_not_applicable_wins_over_everything_missing():
    for fs in [None, *FS]:
        assert m(DS.MISSING, fs, MR.NOT_APPLICABLE) == NA


def test_no_new_datastatus_value_introduced():
    assert {x.value for x in DS} == {"ok", "stale", "missing", "proxy", "failed", "invalid"}   # R7 L48：不新增列舉值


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


def test_valid_until_custom_lag_is_stricter_or_looser_only_via_policy_param():
    assert vud(date(2026, 12, 10), calendar=_cal(), max_lag=0).valid_until == date(2026, 12, 10)
    with pytest.raises(ValueError):
        vud(date(2026, 12, 10), calendar=_cal(), max_lag=-1)       # 沿用 assess_daily 的參數檢查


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
    assert r.nv_fields == ("as_of_basis",) and r.pit_provable          # 不明 basis 不影響日期順序，但如實列 NV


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
    # UTC 2026-12-09 17:00 ＝ 台北 12-10 01:00；發布日 12-10 → 取得日（台北）12-10 ≥ 12-10 → ok
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc),
                 evaluated_at=datetime(2026, 12, 10, 2, 0, tzinfo=TW)))
    assert r.ok and r.pit_provable


@pytest.mark.parametrize("kw", [dict(as_of=datetime(2026, 12, 8)), dict(published_on="2026-12-09"),
                                dict(acquired_at=datetime(2026, 12, 9, 20, 0)),      # naive
                                dict(evaluated_at=EV.replace(tzinfo=None))])
def test_bad_types_and_naive_datetimes_rejected(kw):
    r = chk(full(**kw))
    assert M.V_TYPE in r.violations and not r.ok and not r.pit_provable


def test_non_times_object():
    assert chk(None).violations == (M.V_TYPE,) and not chk({"as_of": A}).ok


def test_published_after_evaluated_not_pit():
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 8, 0, tzinfo=TW),
                 evaluated_at=datetime(2026, 12, 10, 9, 0, tzinfo=TW)))
    assert r.ok and r.pit_provable                                   # 同日發布、當日評估＝仍可證
    r2 = chk(full(published_on=date(2026, 12, 11), acquired_at=datetime(2026, 12, 11, 8, 0, tzinfo=TW)))
    assert not r2.pit_provable and M.V_EVALUATED_BEFORE_ACQUIRED in r2.violations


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
