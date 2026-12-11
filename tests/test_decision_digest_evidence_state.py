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
    EvidenceTimes as ET, check_evidence_times as chk, admission_state as m, valid_until_daily as vud,
)

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src/services/decision_digest_evidence_state.py"
BL, UD, NA, NB = M.ADM_BLOCKED, M.ADM_UNDETERMINED, M.ADM_NOT_APPLICABLE, M.ADM_NO_BLOCK


# ── ① 證據適用性／准入阻斷（⛔ 非 R7 正確性三分）＋新鮮度軸分開 ─────────────
def test_admission_full_matrix_is_total_and_in_closed_set():
    for ds, mr, chk_ in itertools.product(DS, [None, *MR], [False, True]):
        assert m(ds, mr, applicability_checked=chk_) in M.ADMISSION_STATES


@pytest.mark.parametrize("ds,mr,checked,exp", [
    (DS.OK, None, True, NB),
    (DS.OK, None, False, UD),                     # 無正式適用檢查 → 尚無法判定
    (DS.STALE, None, True, BL), (DS.STALE, None, False, BL),     # 保留 STALE／PROXY 拒用（准入阻斷）
    (DS.PROXY, None, False, BL), (DS.INVALID, None, False, BL),
    (DS.MISSING, MR.NOT_APPLICABLE, True, NA),    # 具已核適用範圍才可「不適用」
    (DS.FAILED, MR.NOT_APPLICABLE, True, NA),
    (DS.MISSING, MR.NOT_APPLICABLE, False, UD),   # 不能憑 reason 自豁免
    (DS.FAILED, MR.NOT_APPLICABLE, False, UD),
    (DS.MISSING, MR.CONTRACT_DRIFT, False, BL), (DS.FAILED, MR.CONTRACT_DRIFT, True, BL),
    (DS.MISSING, MR.NO_INPUT, True, UD), (DS.FAILED, MR.FETCH_FAILED, True, UD),
    (DS.MISSING, MR.NOT_ENOUGH_HISTORY, True, UD), (DS.MISSING, MR.NO_VARIATION, True, UD),
    (DS.MISSING, MR.NOT_DEFINED, True, UD), (DS.MISSING, MR.NOT_WIRED, True, UD),
    (DS.MISSING, None, True, UD),                 # 缺值無原因
    (DS.OK, MR.NOT_APPLICABLE, True, UD),         # 原因只該附在 missing／failed
    (DS.INVALID, MR.NO_INPUT, True, UD),
])
def test_admission_table(ds, mr, checked, exp):
    assert m(ds, mr, applicability_checked=checked) == exp


@pytest.mark.parametrize("bad", [("ok", None), (DS.OK, "no_input"), (None, None), (1, 2)])
def test_admission_bad_types_are_undetermined_not_raise(bad):
    assert m(*bad, applicability_checked=True) == UD
    assert m(DS.OK, None, applicability_checked="yes") == UD         # type: ignore[arg-type]


def test_no_block_only_with_checked_ok():
    for ds, mr, chk_ in itertools.product(DS, [None, *MR], [False, True]):
        if m(ds, mr, applicability_checked=chk_) == NB:
            assert (ds, mr, chk_) == (DS.OK, None, True)


def test_not_applicable_needs_checked_scope():
    for chk_ in (False, True):
        assert (m(DS.MISSING, MR.NOT_APPLICABLE, applicability_checked=chk_) == NA) is chk_


def test_admission_is_not_named_or_exported_as_correctness_axis():
    names = set(dir(M))
    assert not {"map_to_r7_state", "R7_STATES", "R7_NOT_PASSED", "R7_NO_OBJECTION"} & names     # S10：不得命名為正確性三分
    src = SRC.read_text(encoding="utf-8")
    assert "不是 R7 正確性軸" in src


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


def test_admission_and_freshness_are_separate_outputs_no_composite():
    # 同一筆 STALE 值：准入＝拒用（blocked），新鮮度軸＝stale —— 各自輸出，不合成分數
    assert (m(DS.STALE), M.freshness_axis(FS.STALE, DS.STALE)) == (BL, M.F_STALE)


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
    base = dict(as_of=A, as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=P, acquired_at=ACQ, evaluated_at=EV,
                source_tz="Asia/Taipei", acquisition_kind=M.ACQ_ORIGINAL)
    base.update(kw)
    return ET(**base)


def test_all_present_ok_and_pit_provable():
    r = chk(full())
    assert r.ok and r.nv_fields == () and r.pit_provable and r.violations == ()


def test_missing_fields_are_nv_not_filled_and_not_violations():
    r = chk(ET())
    assert r.ok and set(r.nv_fields) == {"as_of", "as_of_basis", "published_on", "acquired_at", "evaluated_at",
                                                 "source_tz", "acquisition_kind"}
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


# ── S11：PIT 依來源時間精度與實際可得證據；valid_until 標候選 ─────────────
def test_pit_status_enum_and_complete_flag():
    r = chk(full())
    assert (r.pit_status, r.pit_provable, r.complete_four_times) == (M.PIT_PROVABLE, True, True)
    r = chk(ET())
    assert (r.pit_status, r.pit_provable, r.complete_four_times) == (M.PIT_NV, False, False)


def test_missing_three_fields_is_nv_and_not_complete():
    r = chk(full(published_on=None, acquired_at=None, evaluated_at=None))
    assert r.pit_status == M.PIT_NV and not r.complete_four_times and len(r.nv_fields) == 3


def test_same_day_date_only_without_available_at_is_nv():
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 8, 0, tzinfo=TW),
                 evaluated_at=datetime(2026, 12, 10, 9, 0, tzinfo=TW)))
    assert r.ok and r.pit_status == M.PIT_NV and not r.pit_provable          # 同日盤中、無已核可得性證據


def test_same_day_with_verified_available_time_is_provable():
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 17, 30, tzinfo=TW),
                 evaluated_at=datetime(2026, 12, 10, 18, 0, tzinfo=TW), available_at=datetime(2026, 12, 10, 17, 0, tzinfo=TW)))
    assert r.ok and r.pit_status == M.PIT_PROVABLE and r.pit_provable        # 可得時間充分正例


def test_available_after_evaluated_is_lookahead_violation():
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 17, 30, tzinfo=TW),
                 evaluated_at=datetime(2026, 12, 10, 17, 10, tzinfo=TW), available_at=datetime(2026, 12, 10, 17, 20, tzinfo=TW)))
    assert M.V_AVAILABLE_AFTER_EVALUATED in r.violations and M.V_EVALUATED_BEFORE_ACQUIRED in r.violations
    assert r.pit_status == M.PIT_VIOLATION and not r.pit_provable


def test_available_time_ordering_violations():
    r = chk(full(available_at=datetime(2026, 12, 8, 12, 0, tzinfo=TW)))             # 早於發布日 12-09
    assert M.V_AVAILABLE_BEFORE_PUBLISHED in r.violations
    r = chk(full(available_at=datetime(2026, 12, 9, 22, 0, tzinfo=TW)))             # 取得 12-09 20:00 早於可得 22:00
    assert M.V_ACQUIRED_BEFORE_AVAILABLE in r.violations
    r = chk(full(available_at=datetime(2026, 12, 9, 20, 0)))                         # naive
    assert M.V_TYPE in r.violations and r.pit_status == M.PIT_VIOLATION


def test_acquired_later_than_evaluated_is_violation_not_pit():
    r = chk(full(acquired_at=datetime(2026, 12, 11, 8, 0, tzinfo=TW)))
    assert M.V_EVALUATED_BEFORE_ACQUIRED in r.violations and r.pit_status == M.PIT_VIOLATION


def test_wrong_timezone_naive_rejected_and_utc_converted_to_taipei_day():
    assert chk(full(evaluated_at=EV.replace(tzinfo=None))).pit_status == M.PIT_VIOLATION
    # 取得 UTC 12-09 17:00 ＝ 台北 12-10 01:00；若誤當台北日 12-09 會判「取得早於發布日 12-10」；正確轉換則 ok
    r = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc),
                 evaluated_at=datetime(2026, 12, 12, 9, 0, tzinfo=TW)))
    assert r.ok and r.pit_status == M.PIT_PROVABLE


def test_fetch_date_never_substitutes_publication_date():
    r = chk(full(published_on=None))
    assert r.pit_status == M.PIT_NV and "published_on" in r.nv_fields and not r.pit_provable


def test_valid_until_result_is_labelled_candidate_and_not_next_publication():
    r = vud(date(2026, 12, 10), calendar=_cal())
    assert r.basis == M.BASIS_DAILY_STALENESS_CANDIDATE == "existing_daily_staleness_threshold_candidate"
    assert M.valid_until_monthly(date(2026, 11, 1)).valid_until is None
    assert "不等同" in (M.ValidityResult.__doc__ or "")


def test_valid_until_applicable_vs_not_applicable_calendar():
    ok = vud(date(2026, 12, 10), calendar=_cal())                                    # TWSE 日曆適用
    assert ok.valid_until is not None
    none = vud(date(2026, 12, 10), calendar=None)                                    # 日曆不適用／缺 → 不猜
    assert (none.valid_until, none.reason) == (None, M.REASON_CALENDAR_UNDETERMINED)
    wk = vud(date(2026, 12, 10), calendar=None, calendar_kind="weekday")             # 外盤以平日日曆
    assert wk.valid_until is not None


def test_admission_ok_without_applicability_checked_is_undetermined_default_locked():
    import inspect
    assert inspect.signature(M.admission_state).parameters["applicability_checked"].default is False
    assert m(DS.OK) == UD and m(DS.OK, None) == UD                 # 未傳＝無正式適用檢查＝尚無法判定（改預設 True 會紅）


def test_earlier_publication_alone_never_proves_pit_needs_actual_availability():
    # 前日發布、無 available_at：靠 acquired_at ≤ 評估才可證
    ok = chk(full())
    assert ok.pit_status == M.PIT_PROVABLE and ok.violations == ()
    # 取得晚於評估（實際取得時刻在評估之後）→ 違規，不可證
    late = chk(full(acquired_at=datetime(2026, 12, 10, 10, 0, tzinfo=TW)))          # EV＝12-10 09:00
    assert M.V_EVALUATED_BEFORE_ACQUIRED in late.violations and late.pit_status == M.PIT_VIOLATION
    # 缺取得時刻（無任何實際可得證據）→ nv，不因發布日早於評估日而 provable
    missing = chk(full(acquired_at=None))
    assert missing.pit_status == M.PIT_NV and "acquired_at" in missing.nv_fields and not missing.pit_provable


# ── GPT 14:46Z：以來源時區換算日期、instant 比順序、重抓／回填不冒當時取得 ─────────
from zoneinfo import ZoneInfo  # noqa: E402

NY = ZoneInfo("America/New_York")
TPE = ZoneInfo("Asia/Taipei")


def us(**kw):
    base = dict(as_of=date(2026, 12, 9), as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=date(2026, 12, 10),
                acquired_at=datetime(2026, 12, 10, 10, 0, tzinfo=NY), evaluated_at=datetime(2026, 12, 10, 11, 0, tzinfo=NY),
                source_tz="America/New_York", acquisition_kind=M.ACQ_ORIGINAL)
    base.update(kw)
    return ET(**base)


def test_gpt_example_us_same_day_crosses_taipei_midnight_stays_nv_not_provable():
    r = chk(us())
    # 美東 12/10 10:00 取得、11:00 評估＝台北 23:00／翌日 00:00；若誤用台北日 12/11 > 發布日 12/10 會被誤判 provable
    assert r.ok and r.pit_status == M.PIT_NV and not r.pit_provable          # 同日、缺已核可得時刻 → NV


def test_us_same_day_with_verified_available_time_provable():
    r = chk(us(available_at=datetime(2026, 12, 10, 9, 30, tzinfo=NY)))
    assert r.pit_status == M.PIT_PROVABLE


def test_us_earlier_publication_provable_with_original_acquisition():
    r = chk(us(published_on=date(2026, 12, 9), as_of=date(2026, 12, 8)))
    assert r.ok and r.pit_status == M.PIT_PROVABLE


def test_unknown_or_missing_source_tz_is_nv_never_assumed_taipei():
    for tzname in (None, "", "Mars/Olympus", 5):
        r = chk(us(source_tz=tzname, published_on=date(2026, 12, 8), as_of=date(2026, 12, 7)))
        assert r.pit_status == M.PIT_NV and "source_tz" in r.nv_fields and not r.pit_provable, tzname


def test_date_violations_not_evaluated_without_source_tz():
    # 沒有來源時區就不做日期語意比較（不誤報、不誤證）；instant 順序仍檢查
    r = chk(us(source_tz=None, acquired_at=datetime(2026, 12, 9, 1, 0, tzinfo=NY)))
    assert M.V_ACQUIRED_BEFORE_PUBLISHED not in r.violations and r.pit_status == M.PIT_NV
    r2 = chk(us(source_tz=None, evaluated_at=datetime(2026, 12, 10, 9, 0, tzinfo=NY)))
    assert M.V_EVALUATED_BEFORE_ACQUIRED in r2.violations and r2.pit_status == M.PIT_VIOLATION


def test_source_day_boundary_opposite_to_taipei():
    # 取得 台北 12/11 00:30 ＝ 美東 12/10 11:30（同一 instant）。發布日 12/11（美東日界）→ 取得（美東 12/10）早於發布 → 違規；
    # 若誤用台北日（12/11）會認為合法。
    acq = datetime(2026, 12, 11, 0, 30, tzinfo=TPE)
    r = chk(us(published_on=date(2026, 12, 11), as_of=date(2026, 12, 10), acquired_at=acq,
               evaluated_at=datetime(2026, 12, 11, 1, 0, tzinfo=TPE)))
    assert M.V_ACQUIRED_BEFORE_PUBLISHED in r.violations and r.pit_status == M.PIT_VIOLATION
    # 同一組若來源為台北語意則合法
    r2 = chk(us(published_on=date(2026, 12, 11), as_of=date(2026, 12, 10), acquired_at=acq,
                evaluated_at=datetime(2026, 12, 11, 1, 0, tzinfo=TPE), source_tz="Asia/Taipei"))
    assert M.V_ACQUIRED_BEFORE_PUBLISHED not in r2.violations


@pytest.mark.parametrize("d", [date(2026, 7, 10), date(2026, 12, 10)])        # 夏令（UTC−4）／冬令（UTC−5）
def test_dst_and_standard_time_use_actual_offsets(d):
    ev = datetime(d.year, d.month, d.day, 20, 30, tzinfo=NY)      # 美東當日 20:30
    r = chk(us(published_on=d, as_of=d, acquired_at=datetime(d.year, d.month, d.day, 20, 0, tzinfo=NY), evaluated_at=ev))
    assert r.ok and r.pit_status == M.PIT_NV                       # 美東同日（台北已翌日）→ 仍同日、缺可得時刻 → NV
    r2 = chk(us(published_on=d, as_of=d, acquired_at=datetime(d.year, d.month, d.day, 20, 0, tzinfo=NY), evaluated_at=ev,
                available_at=datetime(d.year, d.month, d.day, 16, 30, tzinfo=NY)))
    assert r2.pit_status == M.PIT_PROVABLE


def test_instant_ordering_across_zones_acquired_later_than_evaluated():
    r = chk(us(acquired_at=datetime(2026, 12, 11, 0, 30, tzinfo=TPE),       # ＝美東 12/10 11:30
               evaluated_at=datetime(2026, 12, 10, 11, 0, tzinfo=NY)))
    assert M.V_EVALUATED_BEFORE_ACQUIRED in r.violations and r.pit_status == M.PIT_VIOLATION


@pytest.mark.parametrize("kind", [M.ACQ_REFETCH, M.ACQ_BACKFILL])
def test_refetch_and_backfill_never_pass_as_original_acquisition(kind):
    r = chk(us(published_on=date(2026, 12, 8), as_of=date(2026, 12, 7), acquisition_kind=kind))
    assert r.pit_status == M.PIT_NV and not r.pit_provable


def test_acquisition_kind_missing_is_nv_and_bad_value_is_violation():
    r = chk(us(published_on=date(2026, 12, 8), as_of=date(2026, 12, 7), acquisition_kind=None))
    assert r.pit_status == M.PIT_NV and "acquisition_kind" in r.nv_fields
    assert M.V_BAD_ACQ_KIND in chk(us(acquisition_kind="x")).violations


def test_taiwan_source_keeps_taipei_day_rule():
    r = chk(full())                                  # source_tz=Asia/Taipei
    assert r.pit_status == M.PIT_PROVABLE
    r2 = chk(full(published_on=date(2026, 12, 10), acquired_at=datetime(2026, 12, 10, 8, 0, tzinfo=TW),
                  evaluated_at=datetime(2026, 12, 10, 9, 0, tzinfo=TW)))
    assert r2.pit_status == M.PIT_NV                 # 台北同日、無可得時刻 → NV


def test_d1_case_us_acquired_before_publication_not_provable():
    # 美國資料 published_on=12-10（美東）、取得＝美東 12-09 17:00（早於發布）、評估＝台北 12-11：舊版轉台北日誤判 provable
    r = chk(us(acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=NY), evaluated_at=datetime(2026, 12, 11, 9, 0, tzinfo=TPE)))
    assert M.V_ACQUIRED_BEFORE_PUBLISHED in r.violations and r.pit_status == M.PIT_VIOLATION and not r.pit_provable
    # 外盤無已證來源時區、無 available_at → NV（不推定）
    r2 = chk(us(source_tz=None, acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=NY), evaluated_at=datetime(2026, 12, 11, 9, 0, tzinfo=TPE)))
    assert r2.pit_status == M.PIT_NV and not r2.pit_provable
    # 有 available_at（美東 08:30 發布日當天）以 instant 比較：取得仍早於可得 → 違規
    r3 = chk(us(acquired_at=datetime(2026, 12, 9, 17, 0, tzinfo=NY), evaluated_at=datetime(2026, 12, 11, 9, 0, tzinfo=TPE),
                available_at=datetime(2026, 12, 10, 8, 30, tzinfo=NY)))
    assert M.V_ACQUIRED_BEFORE_AVAILABLE in r3.violations and r3.pit_status == M.PIT_VIOLATION


# ── 純度／零 caller／import 白名單 ─────────────────────────────────
def test_imports_whitelist_and_purity():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
           {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert mods <= {"__future__", "dataclasses", "datetime", "typing", "zoneinfo", "shared.decision_digest",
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


def test_host_dependent_tz_aliases_are_nv_not_provable():
    """localtime／Factory／posixrules 依主機設定或為佔位 → 視同未證來源時區（NV），不得被當已證而 PIT 誤判。"""
    for tzname in ("localtime", "Factory", "posixrules"):
        r = chk(full(source_tz=tzname))
        assert r.pit_status == "nv" and not r.pit_provable and "source_tz" in r.nv_fields, tzname


def test_real_iana_tz_still_provable():
    assert "source_tz" not in chk(full(source_tz="America/New_York")).nv_fields   # 真 IANA 名仍被認得（原判不變）
    assert chk(full(source_tz="Asia/Taipei")).pit_status == "provable"


# ── S11：instant 比較一律用 UTC（GPT c7581270667 00:25Z）──────────────────────────────────────────
# 同一 ZoneInfo 物件的 aware datetime 以 naive 牆鐘值比較、忽略 fold → DST 重複時段（美東 2026-11-01 01:00–02:00 出現兩次）漏判／誤判。
def _ny(h, m, fold):
    return datetime(2026, 11, 1, h, m, tzinfo=NY, fold=fold)


def _us_s11(**kw):
    base = dict(as_of=date(2026, 10, 31), as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=date(2026, 10, 31),
                source_tz="America/New_York", acquisition_kind=M.ACQ_ORIGINAL)
    base.update(kw)
    return ET(**base)


def test_s11_fold_instants_sanity():
    assert _ny(1, 15, 1).astimezone(timezone.utc) == datetime(2026, 11, 1, 6, 15, tzinfo=timezone.utc)
    assert _ny(1, 45, 0).astimezone(timezone.utc) == datetime(2026, 11, 1, 5, 45, tzinfo=timezone.utc)


def test_s11_gpt_repro_evaluated_before_acquired_same_zoneinfo_fold():
    r = chk(_us_s11(acquired_at=_ny(1, 15, 1), evaluated_at=_ny(1, 45, 0)))      # ev＝05:45Z ＜ acq＝06:15Z
    assert M.V_EVALUATED_BEFORE_ACQUIRED in r.violations and r.pit_status == M.PIT_VIOLATION


def test_s11_fold_swap_no_false_positive():
    # 牆鐘 ev(01:15) ＜ acq(01:45) 看似前視，但 ev＝06:15Z ≥ acq＝05:45Z → 無違規（舊碼誤報）
    r = chk(_us_s11(acquired_at=_ny(1, 45, 0), evaluated_at=_ny(1, 15, 1)))
    assert M.V_EVALUATED_BEFORE_ACQUIRED not in r.violations and r.ok


def test_s11_fold_both_directions_for_all_three_instant_rules():
    # acquired_before_available：acq＝05:45Z ＜ av＝06:15Z → 違規（舊碼牆鐘 01:45 ≥ 01:15 漏判）
    r = chk(_us_s11(acquired_at=_ny(1, 45, 0), available_at=_ny(1, 15, 1), evaluated_at=_ny(3, 0, 0)))
    assert M.V_ACQUIRED_BEFORE_AVAILABLE in r.violations
    # 反向：acq＝06:15Z ≥ av＝05:45Z → 無違規（舊碼誤報）
    r = chk(_us_s11(acquired_at=_ny(1, 15, 1), available_at=_ny(1, 45, 0), evaluated_at=_ny(3, 0, 0)))
    assert M.V_ACQUIRED_BEFORE_AVAILABLE not in r.violations
    # available_after_evaluated：av＝06:15Z ＞ ev＝05:45Z → 違規（舊碼漏判）
    r = chk(_us_s11(available_at=_ny(1, 15, 1), evaluated_at=_ny(1, 45, 0), acquired_at=_ny(1, 50, 0)))
    assert M.V_AVAILABLE_AFTER_EVALUATED in r.violations
    # 反向：av＝05:45Z ≤ ev＝06:15Z → 無違規（舊碼誤報）
    r = chk(_us_s11(available_at=_ny(1, 45, 0), evaluated_at=_ny(1, 15, 1), acquired_at=_ny(1, 50, 0)))
    assert M.V_AVAILABLE_AFTER_EVALUATED not in r.violations


def test_s11_provable_branch_av_le_ev_uses_utc():
    # 同日：av＝05:45Z ≤ ev＝06:15Z → provable（牆鐘 01:45 ≤ 01:15 為假 → 舊碼誤判 NV）
    r = chk(_us_s11(available_at=_ny(1, 45, 0), acquired_at=_ny(1, 50, 0), evaluated_at=_ny(1, 15, 1),
                    published_on=date(2026, 11, 1), as_of=date(2026, 10, 31)))
    assert r.ok and r.pit_status == M.PIT_PROVABLE
    # 反向：av＝06:15Z ＞ ev＝05:45Z → 違規
    r = chk(_us_s11(available_at=_ny(1, 15, 1), acquired_at=_ny(1, 50, 0), evaluated_at=_ny(1, 45, 0),
                    published_on=date(2026, 11, 1), as_of=date(2026, 10, 31)))
    assert r.pit_status == M.PIT_VIOLATION


def test_s11_different_tz_equivalent_instant_is_not_a_violation():
    inst = datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc)
    r = chk(_us_s11(acquired_at=inst.astimezone(TPE), evaluated_at=inst.astimezone(NY), available_at=inst.astimezone(timezone.utc),
                    published_on=date(2026, 12, 8), as_of=date(2026, 12, 8)))
    assert r.ok and not {M.V_EVALUATED_BEFORE_ACQUIRED, M.V_ACQUIRED_BEFORE_AVAILABLE, M.V_AVAILABLE_AFTER_EVALUATED} & set(r.violations)


def test_s11_ordinary_summer_winter_and_midnight_negative_controls():
    for acq, ev in ((datetime(2026, 7, 1, 9, 0, tzinfo=NY), datetime(2026, 7, 1, 10, 0, tzinfo=NY)),       # 夏令
                    (datetime(2026, 12, 1, 9, 0, tzinfo=NY), datetime(2026, 12, 1, 10, 0, tzinfo=NY)),     # 冬令
                    (datetime(2026, 12, 1, 23, 30, tzinfo=NY), datetime(2026, 12, 2, 0, 30, tzinfo=NY))):  # 跨午夜
        d = acq.date() - timedelta(days=3)
        assert chk(_us_s11(acquired_at=acq, evaluated_at=ev, published_on=d, as_of=d)).ok
        r = chk(_us_s11(acquired_at=ev, evaluated_at=acq, published_on=d, as_of=d))
        assert M.V_EVALUATED_BEFORE_ACQUIRED in r.violations                                                # 真反序仍判違規


def test_s11_source_date_conversion_unchanged_for_fold_times():
    # 來源日換算維持原來源時區：fold 時刻仍落在 11/1 美東日；acq_day(11/1) ≥ published_on(11/1) → 不誤報 acquired_before_published
    r = chk(_us_s11(acquired_at=_ny(1, 15, 1), evaluated_at=_ny(3, 0, 0), published_on=date(2026, 11, 1), as_of=date(2026, 10, 31)))
    assert M.V_ACQUIRED_BEFORE_PUBLISHED not in r.violations and r.ok


def test_s11_mutation_removing_utc_conversion_turns_fold_cases_red(tmp_path):
    """UTC 轉換拿掉（回到直接比 aware datetime）→ fold 案與正確值不同。（只拿掉單側仍是混合 tzinfo 比 instant，不會紅——同 tzinfo 物件才有 naive 比較。）"""
    olds = [("        return v.astimezone(timezone.utc)\n", "        return v\n")]       # `_utc_or_self` 不再轉 UTC＝回到直接比 aware datetime
    import importlib.util
    import sys
    src = SRC.read_text(encoding="utf-8")
    for old, new in olds:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    p = tmp_path / "mut_evstate.py"
    p.write_text(src, encoding="utf-8")
    name = "_mut_evstate_all"
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
        E = mod.EvidenceTimes
        base = dict(as_of=date(2026, 10, 31), as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=date(2026, 11, 1),
                    source_tz="America/New_York", acquisition_kind=M.ACQ_ORIGINAL)
        # 三組「正確結果」；拿掉任一轉換 → 至少一組與正確值不同（紅）
        r1 = mod.check_evidence_times(E(**base, acquired_at=_ny(1, 15, 1), evaluated_at=_ny(1, 45, 0)))
        r2 = mod.check_evidence_times(E(**base, available_at=_ny(1, 15, 1), acquired_at=_ny(1, 50, 0), evaluated_at=_ny(1, 45, 0)))
        r3 = mod.check_evidence_times(E(**base, acquired_at=_ny(1, 45, 0), available_at=_ny(1, 15, 1), evaluated_at=_ny(3, 0, 0)))
        correct = (mod.V_EVALUATED_BEFORE_ACQUIRED in r1.violations, mod.V_AVAILABLE_AFTER_EVALUATED in r2.violations,
                   mod.V_ACQUIRED_BEFORE_AVAILABLE in r3.violations)
        assert correct != (True, True, True), correct         # 正常碼＝(True,True,True)；突變後必不同
    finally:
        sys.modules.pop(name, None)


def test_s11_datetime_boundary_does_not_raise_when_source_tz_unproven():
    """年 1／9999 邊界：`astimezone(utc)` 會 OverflowError；S11 前 source_tz=None 時只比 instant、不拋（回 NV／照常判）。"""
    lo = datetime(1, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=8)))      # 轉 UTC 會下溢
    hi = datetime(9999, 12, 31, 23, 0, tzinfo=timezone(timedelta(hours=-8)))   # 轉 UTC 會上溢
    mid = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    for acq, ev in ((lo, mid), (mid, hi), (hi, lo), (lo, lo)):
        r = chk(ET(as_of=date(2026, 1, 1), as_of_basis=M.AS_OF_BASIS_ATTRIBUTION, published_on=date(2026, 1, 1),
                   acquired_at=acq, evaluated_at=ev, source_tz=None, acquisition_kind=M.ACQ_ORIGINAL))
        assert "source_tz" in r.nv_fields and not r.pit_provable        # 不拋；來源時區未證仍 NV
    r = chk(ET(acquired_at=hi, evaluated_at=lo, source_tz=None, acquisition_kind=M.ACQ_ORIGINAL))
    assert M.V_EVALUATED_BEFORE_ACQUIRED in r.violations                 # 邊界值仍能比出真反序
