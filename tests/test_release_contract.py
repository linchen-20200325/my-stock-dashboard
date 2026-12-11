"""共同口徑 f／g／h＋compute_cache_staleness「無法判定」（#1199 c7612176310；AI2 第一批）。全離線。"""
from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import pytest

from shared.release_contract import (
    DataKey, FreshnessDimensions, ReleaseState, classify_release_state, dedupe_by_key, freshness_dimensions)
from src.data.macro import macro_cache_reader as R
from src.data.macro.cache_staleness_verdict import compute_cache_staleness_with_verdict as W

T = date(2026, 12, 11)


def _c(**kw):
    base = dict(today=T, as_of=date(2026, 12, 10), has_value=True, next_expected_release=date(2026, 12, 14))
    base.update(kw)
    return classify_release_state(**base)


def test_state_priority_and_each_state():
    assert _c(evaluated=False, source_quarantined=True) is ReleaseState.NOT_EVALUATED
    assert _c(source_quarantined=True, upstream_state="FETCH_FAILED") is ReleaseState.SOURCE_QUARANTINED
    assert _c(upstream_state="FETCH_FAILED") is ReleaseState.FETCH_FAILED
    assert _c(has_value=False) is ReleaseState.MISSING_DATA
    assert _c(as_of=None) is ReleaseState.MISSING_DATA
    assert _c() is ReleaseState.NOT_YET_PUBLISHED
    assert _c(next_expected_release=T) is ReleaseState.RELEASE_DUE
    assert _c(next_expected_release=date(2026, 12, 1)) is ReleaseState.RELEASE_DUE


@pytest.mark.parametrize("kw", [
    dict(next_expected_release=None),                 # 發布時點未證實 → 不補、無法判定
    dict(as_of=date(2026, 12, 12)),                   # 未來資料日
    dict(as_of=datetime(2026, 12, 10, 9, 0)),         # datetime 非 date
    dict(next_expected_release=datetime(2026, 12, 14)),
])
def test_undetermined_never_filled(kw):
    assert _c(**kw) is ReleaseState.UNDETERMINED


def test_no_new_data_does_not_change_axis():
    assert _c(upstream_state="NO_NEW_DATA") is ReleaseState.NOT_YET_PUBLISHED


@pytest.mark.parametrize("up", ["UNDETERMINED", "fetch_failed", "Fetch_Failed", "bogus", None])
def test_upstream_whitelist_unknown_or_undetermined_is_undetermined(up):
    assert _c(upstream_state=up) is ReleaseState.UNDETERMINED


def test_today_must_be_plain_date():
    with pytest.raises(TypeError):
        _c(today=datetime(2026, 12, 11))


def test_dimensions_independent():
    d = freshness_dimensions(date(2026, 12, 8), today=T, calendar_kind="weekday",
                             next_expected_release=date(2026, 12, 9), ttl_days=7)
    assert d == FreshnessDimensions(3, 3, 2, 7)           # 延遲 3 平日、距今 3 曆日、預期落差 2、TTL 7：四量各自
    d2 = freshness_dimensions(date(2026, 12, 8), today=T)
    assert d2 == FreshnessDimensions(None, 3, None, None)  # 無來源參數 → None，不代入
    d3 = freshness_dimensions(date(2026, 12, 8), today=T, next_expected_release=date(2026, 12, 20))
    assert d3.expected_release_gap_days == -9              # 尚未到期：保留負值（還差 9 天），不夾 0
    assert freshness_dimensions(None, today=T, ttl_days=True) == FreshnessDimensions(None, None, None, None)
    assert freshness_dimensions(date(2026, 12, 12), today=T).age_calendar_days is None


def test_dedupe_key_versions_kept_and_reported():
    recs = [("2330", date(2026, 6, 30), "v1"), ("2330", date(2026, 6, 30), "v1"),
            ("2330", date(2026, 6, 30), "v2"), ("2330", date(2026, 6, 30), None),
            ("2317", date(2026, 6, 30), "v1")]
    kept, conf = dedupe_by_key(recs, lambda r: DataKey(*r))
    assert len(kept) == 4 and kept[0] == recs[0] and kept[1] == recs[2]
    assert conf == (("2330", date(2026, 6, 30), ("v1", "v2", None)),)
    assert dedupe_by_key([], lambda r: r) == ([], ())
    with pytest.raises(TypeError):
        dedupe_by_key([1], lambda r: r)


@pytest.mark.parametrize("bad", [dict(identity=""), dict(observation_date="2026-06-30"),
                                 dict(observation_date=datetime(2026, 6, 30)), dict(version="")])
def test_datakey_validation(bad):
    kw = dict(identity="x", observation_date=date(2026, 6, 30), version=None)
    kw.update(bad)
    with pytest.raises((ValueError, TypeError)):
        DataKey(**kw)


# ── compute_cache_staleness 加註層 ─────────────────────────────────────

_NEW_KEYS = {"verdict", "dimensions"}


def _df(as_of):
    return pd.DataFrame({"date": [pd.Timestamp(as_of)], "value": [1.0]})


def _daily_ds():
    return next(k for k, (c, _i) in R.CACHE_DATASET_CADENCE.items() if c != "monthly")


def test_original_function_untouched_no_new_keys(tmp_path):
    ds = _daily_ds()
    r = R.compute_cache_staleness(ds, cache_dir=tmp_path, df=_df("2026-12-10"), today=T)
    assert not (_NEW_KEYS & r.keys())


def test_wrapper_is_additive_and_distinguishes_undetermined(tmp_path):
    ds = _daily_ds()
    base = R.compute_cache_staleness(ds, cache_dir=tmp_path, df=_df("2026-12-10"), today=T)
    r = W(ds, cache_dir=tmp_path, df=_df("2026-12-10"), today=T)
    assert {k: v for k, v in r.items() if k not in _NEW_KEYS} == base      # 既有欄位不動
    assert r["verdict"] == "fresh" and r["dimensions"].age_calendar_days == 1
    old = W(ds, cache_dir=tmp_path, df=_df("2026-11-01"), today=T)
    assert old["verdict"] == "stale" and old["is_stale"] is True
    fut = W(ds, cache_dir=tmp_path, df=_df("2026-12-30"), today=T)
    assert fut["verdict"] == "undetermined" and fut["is_stale"] is True and fut["dimensions"].age_calendar_days is None
    unk = W("no_such_dataset", cache_dir=tmp_path, today=T)
    assert unk["verdict"] == "undetermined" and unk["is_stale"] is True
    nod = W(ds, cache_dir=tmp_path, df=pd.DataFrame({"x": [1]}), today=T)
    assert nod["verdict"] == "undetermined" and nod["is_stale"] is True


def test_wrapper_monthly_undetermined_when_indicator_unknown(tmp_path):
    ds = next((k for k, (c, _i) in R.CACHE_DATASET_CADENCE.items() if c == "monthly"), None)
    if ds is None:
        pytest.skip("no monthly dataset registered")
    r = W(ds, cache_dir=tmp_path, df=_df("2026-10-01"), today=T)
    assert r["verdict"] in ("fresh", "stale", "undetermined")
    assert (r["verdict"] == "undetermined") == (r["periods_behind"] is None)


# ── 第二批 a／b：下一次應有發布 ───────────────────────────────────────
from datetime import timedelta, timezone  # noqa: E402

from shared import release_contract as RC  # noqa: E402
from shared.trading_days import CalendarSets  # noqa: E402

_TP = timezone(timedelta(hours=8))


def _cal(closed=()):
    return CalendarSets(frozenset(closed), frozenset(), frozenset(), frozenset({2026}))


def _now(y, m, d, h, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=_TP)


def test_project_hour_matches_producers():
    from src.services import official_twse_cache_producer as P1, official_twse_mi5mins_cache_producer as P2
    assert P1.PUBLISH_AFTER_TAIPEI_HOUR == P2.PUBLISH_AFTER_TAIPEI_HOUR == RC.TWSE_PROJECT_PUBLISH_HOUR_TAIPEI


def test_only_evidenced_sources_registered():
    assert set(RC.RELEASE_RULES) == {"twse_fmtqik", "twse_mi_5mins_hist"}
    assert all(r.evidence == RC.EVIDENCE_PROJECT_DEFINED for r in RC.RELEASE_RULES.values())


def test_unregistered_source_undetermined_no_guess():
    a = RC.assess_release("yahoo_twii", date(2026, 12, 10), now=_now(2026, 12, 11, 20), calendar=_cal())
    assert a.state is ReleaseState.UNDETERMINED and a.expected_latest_observation is None


def test_before_cutoff_not_misjudged_due():
    # 2026-12-11(五) 10:00：今日未到 17:00，應有最新＝12/10(四)；as_of=12/10 → 尚未發布下一期，非過期
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=_now(2026, 12, 11, 10), calendar=_cal())
    assert a.state is ReleaseState.NOT_YET_PUBLISHED and a.missed_releases == 0
    assert a.next_release_at == _now(2026, 12, 11, 17)


def test_after_cutoff_missing_today_is_due():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=_now(2026, 12, 11, 17, 1), calendar=_cal())
    assert a.state is ReleaseState.RELEASE_DUE and a.missed_releases == 1
    assert a.expected_latest_observation == date(2026, 12, 11)


def test_weekend_and_holiday_roll_back():
    # 週六 12/12 → 應有最新＝12/11；下一期＝週一 12/14 17:00
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=_now(2026, 12, 12, 12), calendar=_cal())
    assert a.state is ReleaseState.NOT_YET_PUBLISHED and a.next_release_at == _now(2026, 12, 14, 17)
    # 12/11 為臨時休市：週六時應有最新＝12/10
    b = RC.assess_release("twse_fmtqik", date(2026, 12, 9), now=_now(2026, 12, 12, 12),
                          calendar=_cal(closed=[date(2026, 12, 11)]))
    assert b.expected_latest_observation == date(2026, 12, 10) and b.state is ReleaseState.RELEASE_DUE
    assert b.missed_releases == 1


def test_utc_now_converted_to_taipei():
    # UTC 09:23 ＝ 台北 17:23（cron 時點）→ 今日已發布
    n = datetime(2026, 12, 11, 9, 23, tzinfo=timezone.utc)
    a = RC.assess_release("twse_mi_5mins_hist", date(2026, 12, 10), now=n, calendar=_cal())
    assert a.state is ReleaseState.RELEASE_DUE and a.expected_latest_observation == date(2026, 12, 11)


@pytest.mark.parametrize("kw", [
    dict(as_of=None), dict(as_of=date(2026, 12, 14)), dict(calendar=None),
    dict(as_of=datetime(2026, 12, 10, 1)),
])
def test_ab_undetermined_cases(kw):
    base = dict(as_of=date(2026, 12, 10), now=_now(2026, 12, 11, 18), calendar=_cal())
    base.update(kw)
    a = RC.assess_release("twse_fmtqik", base.pop("as_of"), **base)
    assert a.state is ReleaseState.UNDETERMINED


def test_uncovered_year_unclassified_not_skipped():
    cal = CalendarSets(frozenset(), frozenset(), frozenset(), frozenset({2025}))
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=_now(2026, 12, 11, 18), calendar=cal)
    assert a.state is ReleaseState.UNDETERMINED


def test_as_of_ahead_of_rule_is_contradiction():
    # 12/11 10:00 資料日卻是 12/11（規則下尚未發布）→ 矛盾，不下結論
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=_now(2026, 12, 11, 10), calendar=_cal())
    assert a.state is ReleaseState.UNDETERMINED and a.expected_latest_observation == date(2026, 12, 10)


def test_naive_now_rejected():
    with pytest.raises(TypeError):
        RC.assess_release("twse_fmtqik", T, now=datetime(2026, 12, 11, 18), calendar=_cal())


# ── O1 S1／S2／NIT 回應 ────────────────────────────────────────────────

def test_dims_pairwise_isolation():
    # 只給 TTL → 落差必為 None（不被 TTL 污染）
    assert freshness_dimensions(date(2026, 12, 8), today=T, ttl_days=7).expected_release_gap_days is None
    # 只給下次發布日 → TTL 必為 None
    assert freshness_dimensions(date(2026, 12, 8), today=T,
                                next_expected_release=date(2026, 12, 9)).ttl_days is None
    # TTL 邊界：0 可、負／bool／float → None
    assert freshness_dimensions(date(2026, 12, 8), today=T, ttl_days=0).ttl_days == 0
    for bad in (-1, True, 3.0, "7"):
        assert freshness_dimensions(date(2026, 12, 8), today=T, ttl_days=bad).ttl_days is None
    # 資料日缺 → 距今／延遲 None，但落差與 TTL 照算
    d = freshness_dimensions(None, today=T, next_expected_release=date(2026, 12, 9), ttl_days=3)
    assert d == FreshnessDimensions(None, None, 2, 3)
    # 距今不受 next_expected／ttl 影響
    assert freshness_dimensions(date(2026, 12, 8), today=T, ttl_days=1,
                                next_expected_release=date(2026, 12, 1)).age_calendar_days == 3


def test_gap_sign_preserved():
    f = lambda n: freshness_dimensions(date(2026, 12, 8), today=T, next_expected_release=n).expected_release_gap_days
    assert f(date(2026, 12, 11)) == 0 and f(date(2026, 12, 12)) == -1 and f(date(2026, 12, 10)) == 1


def test_delay_none_when_calendar_not_covering():
    empty = CalendarSets(frozenset(), frozenset(), frozenset(), frozenset())
    d = freshness_dimensions(date(2026, 12, 9), today=T, calendar=empty, calendar_kind="twse")
    assert d.delay_trading_days is None and d.age_calendar_days == 2      # 不填上界推算值
    d2 = freshness_dimensions(date(2026, 12, 9), today=T, calendar=None, calendar_kind="twse")
    assert d2.delay_trading_days is None
    ok = freshness_dimensions(date(2026, 12, 9), today=T, calendar=CalendarSets(
        frozenset(), frozenset(), frozenset(), frozenset({2026})), calendar_kind="twse")
    assert ok.delay_trading_days == 2


def test_dedupe_keeps_first_not_last():
    a, b = ("x", date(2026, 6, 30), "v1", "first"), ("x", date(2026, 6, 30), "v1", "last")
    kept, _ = dedupe_by_key([a, b], lambda r: DataKey(*r[:3]))
    assert kept == [a]


def test_identity_and_version_normalized():
    assert DataKey("0050 ", date(2026, 6, 30), " v1") == DataKey("0050", date(2026, 6, 30), "v1")
    kept, _ = dedupe_by_key([("0050", 1), ("0050 ", 2)], lambda r: DataKey(r[0], date(2026, 6, 30)))
    assert len(kept) == 1


def test_wrapper_unregistered_with_valid_df_is_undetermined(tmp_path):
    r = W("no_such_dataset", cache_dir=tmp_path, df=_df("2026-12-10"), today=T)
    assert r["verdict"] == "undetermined" and r["is_stale"] is True


def test_wrapper_monthly_unknown_indicator_is_undetermined(tmp_path, monkeypatch):
    monkeypatch.setitem(R.CACHE_DATASET_CADENCE, "zz_fake_monthly", ("monthly", "zz_no_such_indicator"))
    r = W("zz_fake_monthly", cache_dir=tmp_path, df=_df("2026-10-01"), today=T)
    assert r["periods_behind"] is None and r["is_stale"] is True
    assert r["verdict"] == "undetermined"


# ── O1 c7612625004（第二輪）─────────────────────────────────────────────

def _cal2(unclassified=(), closed=()):
    return CalendarSets(frozenset(closed), frozenset(), frozenset(unclassified), frozenset({2026}))


def test_unclassified_today_not_skipped_as_closed():
    # 12/11 單日無法分類：不可當休市往前找 12/10 → 必須無法判定
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=_now(2026, 12, 11, 18),
                          calendar=_cal2(unclassified=[date(2026, 12, 11)]))
    assert a.state is ReleaseState.UNDETERMINED and a.expected_latest_observation is None


def test_unclassified_inside_interval_gives_no_period_count():
    # E=12/11 可判；(12/08, 12/11] 內 12/09 無法分類 → 無法判定且不給期數
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 8), now=_now(2026, 12, 11, 18),
                          calendar=_cal2(unclassified=[date(2026, 12, 9)]))
    assert a.state is ReleaseState.UNDETERMINED and a.missed_releases is None
    assert a.expected_latest_observation == date(2026, 12, 11)


@pytest.mark.parametrize("h,mi,s,expect_e,state", [
    (16, 59, 59, date(2026, 12, 10), ReleaseState.NOT_YET_PUBLISHED),
    (17, 0, 0, date(2026, 12, 11), ReleaseState.RELEASE_DUE),
    (17, 0, 1, date(2026, 12, 11), ReleaseState.RELEASE_DUE),
])
def test_cutoff_boundary_second_precision(h, mi, s, expect_e, state):
    n = datetime(2026, 12, 11, h, mi, s, tzinfo=_TP)
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=n, calendar=_cal())
    assert a.expected_latest_observation == expect_e and a.state is state


def test_weekday_delay_across_weekend():
    # 週五 12/04 → 週二 12/08：(12/04, 12/08] 平日＝週一、週二＝2（週末不計）；距今 4 曆日
    d = freshness_dimensions(date(2026, 12, 4), today=date(2026, 12, 8), calendar_kind="weekday")
    assert d.delay_trading_days == 2 and d.age_calendar_days == 4


@pytest.mark.parametrize("bad", [["twse_fmtqik"], {"a": 1}, None, 5])
def test_unhashable_or_nonstr_source_key_rejected_explicitly(bad):
    a = RC.assess_release(bad, T, now=_now(2026, 12, 11, 18), calendar=_cal())
    assert a.state is ReleaseState.UNDETERMINED
