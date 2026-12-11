"""共同口徑 f／g／h／a／b＋M1–M4（GPT c7581270667 12/11 核證；#1199 c7612176310）。全離線。"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from shared import release_contract as RC
from shared.release_contract import (
    DataKey, ReleaseState as S, classify_release_state, dedupe_by_key, freshness_dimensions, select_version_at)
from shared.trading_days import CalendarSets
from src.data.macro import macro_cache_reader as R
from src.data.macro.cache_staleness_verdict import compute_cache_staleness_with_verdict as W

T = date(2026, 12, 11)          # 週五
TP = timezone(timedelta(hours=8))


def now_at(y, m, d, h=0, mi=0, s=0):
    return datetime(y, m, d, h, mi, s, tzinfo=TP)


def cal(closed=(), unclassified=(), years=(2026,)):
    return CalendarSets(frozenset(closed), frozenset(), frozenset(unclassified), frozenset(years))


def cls(**kw):
    base = dict(now=now_at(2026, 12, 11, 10), as_of=date(2026, 12, 10), has_value=True,
                next_expected_release_at=now_at(2026, 12, 11, 17), prior_complete=True)
    base.update(kw)
    return classify_release_state(**base)


# ── M2 單一正式判定：時點 ─────────────────────────────────────────────

@pytest.mark.parametrize("h,mi,s,state", [
    (9, 0, 0, S.NOT_YET_PUBLISHED),          # 今日 09:00 不是 RELEASE_DUE
    (16, 59, 59, S.NOT_YET_PUBLISHED),
    (17, 0, 0, S.RELEASE_DUE),               # 自 17:00:00 起成立
    (17, 0, 1, S.RELEASE_DUE),
])
def test_two_entries_agree_at_boundaries(h, mi, s, state):
    n = now_at(2026, 12, 11, h, mi, s)
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=n, calendar=cal())
    direct = cls(now=n)
    assert a.state is state and direct.release is state          # 兩入口對拍
    assert a.next_release_at == now_at(2026, 12, 11, 17)


def test_parity_grid_every_30_minutes():
    for k in range(48):
        n = now_at(2026, 12, 11) + timedelta(minutes=30 * k)
        a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=n, calendar=cal())
        assert a.state is cls(now=n).release


def test_date_granularity_never_concludes_intraday():
    assert cls(next_expected_release_at=date(2026, 12, 11)).release is S.UNDETERMINED


def test_dst_cross_market_instants():
    ny = ZoneInfo("America/New_York")
    # 2026-03-08 美國進入夏令。台北 3/9 週一。紐約 3/9 04:30 EDT(UTC-4)＝台北 16:30 → 尚未到 17:00
    n = datetime(2026, 3, 9, 4, 30, tzinfo=ny)
    a = RC.assess_release("twse_fmtqik", date(2026, 3, 6), now=n, calendar=cal())
    assert a.expected_latest_observation == date(2026, 3, 6) and a.state is S.NOT_YET_PUBLISHED
    # 紐約 3/9 05:30 EDT ＝台北 17:30 → 已到
    n2 = datetime(2026, 3, 9, 5, 30, tzinfo=ny)
    b = RC.assess_release("twse_fmtqik", date(2026, 3, 6), now=n2, calendar=cal())
    assert b.expected_latest_observation == date(2026, 3, 9) and b.state is S.RELEASE_DUE
    # 冬令（EST，UTC-5）同樣的紐約 04:30 ＝ 台北 17:30
    n3 = datetime(2026, 12, 10, 4, 30, tzinfo=ny)
    c = RC.assess_release("twse_fmtqik", date(2026, 12, 9), now=n3, calendar=cal())
    assert c.expected_latest_observation == date(2026, 12, 10)


def test_calendar_end_is_undetermined():
    c = cal(years=(2026,))
    # 2027 未涵蓋
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 31), now=now_at(2027, 1, 4, 18), calendar=c)
    assert a.state is S.UNDETERMINED
    # 2026-12-31 晚間：E 可判，但下一個應發布日在 2027（超出覆蓋）→ 無法判定，非「尚未發布」
    b = RC.assess_release("twse_fmtqik", date(2026, 12, 31), now=now_at(2026, 12, 31, 20), calendar=c)
    assert b.state is S.UNDETERMINED and b.next_release_at is None


def test_naive_and_non_date_inputs():
    with pytest.raises(TypeError):
        cls(now=datetime(2026, 12, 11, 10))
    with pytest.raises(TypeError):
        cls(next_expected_release_at=datetime(2026, 12, 11, 17))
    with pytest.raises(TypeError):
        RC.assess_release("twse_fmtqik", T, now=datetime(2026, 12, 11, 18), calendar=cal())
    for kw in (dict(has_value=1), dict(evaluated="yes"), dict(source_quarantined=None), dict(prior_complete=1),
               dict(upstream_state=None)):
        with pytest.raises(TypeError):
            cls(**kw)


# ── 發布時效軸 ────────────────────────────────────────────────────────

def test_release_axis_matrix():
    assert cls(now=now_at(2026, 12, 11, 18)).release is S.RELEASE_DUE
    assert cls(has_value=False, as_of=None).release is S.NOT_YET_PUBLISHED      # 無值且尚未發布≠缺值
    assert cls(has_value=False, as_of=None, now=now_at(2026, 12, 11, 18)).release is S.MISSING_DATA
    assert cls(has_value=False, as_of=None, next_expected_release_at=None).release is S.MISSING_DATA
    j = cls(as_of=None)                                                      # 有值但無資料日 → 無法判定(非缺值)
    assert j.release is S.UNDETERMINED and j.reason == "有值但無資料日"
    assert cls(next_expected_release_at=None).release is S.UNDETERMINED          # 時點未證實，不以抓取日補
    assert cls(as_of=date(2026, 12, 12)).release is S.UNDETERMINED               # 未來資料日
    assert cls(as_of=datetime(2026, 12, 10, 1, tzinfo=TP)).release is S.UNDETERMINED


def test_prior_complete_required_for_not_yet():
    assert cls(prior_complete=None).release is S.UNDETERMINED
    assert cls(prior_complete=False).release is S.RELEASE_DUE      # 歷史缺口不被「下一期未到」掩蓋
    assert cls(prior_complete=True).release is S.NOT_YET_PUBLISHED


# ── M4 來源軸獨立 ─────────────────────────────────────────────────────

def test_quarantine_plus_not_evaluated_both_kept():
    j = cls(source_quarantined=True, evaluated=False)
    assert j.source_states == (S.SOURCE_QUARANTINED, S.NOT_EVALUATED) and j.primary is S.SOURCE_QUARANTINED
    assert j.release is S.NOT_YET_PUBLISHED                         # 不由隔離推新舊


def test_source_states_do_not_change_release_axis():
    base = cls().release
    for kw in (dict(source_quarantined=True), dict(upstream_state="FETCH_FAILED"), dict(evaluated=False),
               dict(upstream_state="NO_NEW_DATA")):
        assert cls(**kw).release is base


def test_primary_priority_and_upstream_whitelist():
    assert cls(upstream_state="FETCH_FAILED", evaluated=False).primary is S.FETCH_FAILED
    assert cls(evaluated=False).primary is S.NOT_EVALUATED
    assert cls(upstream_state="NO_NEW_DATA").primary is S.NOT_YET_PUBLISHED
    for up in ("UNDETERMINED", "fetch_failed", "bogus"):
        j = cls(upstream_state=up)
        assert S.UNDETERMINED in j.source_states and j.primary is S.UNDETERMINED
        assert j.release is S.NOT_YET_PUBLISHED


def test_unknown_calendar_affects_only_release_axis():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=now_at(2026, 12, 11, 18), calendar=None,
                          source_quarantined=True)
    assert a.state is S.UNDETERMINED and a.judgement.source_states == (S.SOURCE_QUARANTINED,)
    assert a.judgement.primary is S.SOURCE_QUARANTINED


# ── a／b ─────────────────────────────────────────────────────────────

def test_project_hour_matches_producers():
    from src.services import official_twse_cache_producer as P1, official_twse_mi5mins_cache_producer as P2
    assert P1.PUBLISH_AFTER_TAIPEI_HOUR == P2.PUBLISH_AFTER_TAIPEI_HOUR == RC.TWSE_PROJECT_PUBLISH_HOUR_TAIPEI


def test_only_evidenced_sources_registered():
    assert set(RC.RELEASE_RULES) == {"twse_fmtqik", "twse_mi_5mins_hist"}
    assert all(r.evidence == RC.EVIDENCE_PROJECT_DEFINED for r in RC.RELEASE_RULES.values())


@pytest.mark.parametrize("key", ["yahoo_twii", ["twse_fmtqik"], {"a": 1}, None, 5])
def test_unregistered_or_bad_source_key_undetermined(key):
    a = RC.assess_release(key, date(2026, 12, 10), now=now_at(2026, 12, 11, 20), calendar=cal())
    assert a.state is S.UNDETERMINED and a.expected_latest_observation is None


def test_unregistered_but_no_value_is_still_missing_fact():
    a = RC.assess_release("yahoo_twii", None, now=now_at(2026, 12, 11, 20), calendar=cal(), has_value=False)
    assert a.state is S.MISSING_DATA


def test_due_with_missing_dates_and_holiday():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 9), now=now_at(2026, 12, 12, 12),
                          calendar=cal(closed=[date(2026, 12, 11)]))
    assert a.expected_latest_observation == date(2026, 12, 10) and a.state is S.RELEASE_DUE
    assert a.missing_observation_dates == (date(2026, 12, 10),) and a.missed_releases == 1
    w = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=now_at(2026, 12, 12, 12), calendar=cal())
    assert w.state is S.NOT_YET_PUBLISHED and w.next_release_at == now_at(2026, 12, 14, 17)


def test_unclassified_today_not_skipped_as_closed():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=now_at(2026, 12, 11, 18),
                          calendar=cal(unclassified=[date(2026, 12, 11)]))
    assert a.state is S.UNDETERMINED and a.expected_latest_observation is None


def test_unclassified_inside_interval_gives_no_period_count():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 8), now=now_at(2026, 12, 11, 18),
                          calendar=cal(unclassified=[date(2026, 12, 9)]))
    assert a.missing_observation_dates is None and a.missed_releases is None


def test_as_of_ahead_of_window_is_contradiction_not_data_error():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=now_at(2026, 12, 11, 10), calendar=cal())
    assert a.state is S.UNDETERMINED and "非官方證明" in a.reason
    assert a.expected_latest_observation == date(2026, 12, 10)


# ── M3 四量 ──────────────────────────────────────────────────────────

def test_dims_ages_are_separate_and_unit_labelled():
    d = freshness_dimensions(date(2026, 12, 4), now=now_at(2026, 12, 8, 10), calendar_kind="weekday")
    assert d.age_calendar_days == 4 and d.age_weekdays == 2 and d.age_trading_days is None   # 平日不冒充交易日
    t = freshness_dimensions(date(2026, 12, 4), now=now_at(2026, 12, 8, 10), calendar=cal(), calendar_kind="twse")
    assert t.age_trading_days == 2 and t.age_weekdays is None
    holiday = freshness_dimensions(date(2026, 12, 4), now=now_at(2026, 12, 8, 10),
                                   calendar=cal(closed=[date(2026, 12, 7)]), calendar_kind="twse")
    assert holiday.age_trading_days == 1


def test_dims_trading_age_none_when_calendar_unproven():
    empty = CalendarSets(frozenset(), frozenset(), frozenset(), frozenset())
    d = freshness_dimensions(date(2026, 12, 9), now=now_at(2026, 12, 11, 10), calendar=empty, calendar_kind="twse")
    assert d.age_trading_days is None and d.age_calendar_days == 2
    assert freshness_dimensions(date(2026, 12, 9), now=now_at(2026, 12, 11), calendar=None,
                                calendar_kind="twse").age_trading_days is None


def test_dims_acquisition_delay_independent_of_age():
    pub, acq = now_at(2026, 12, 10, 17), now_at(2026, 12, 11, 9, 30)
    d = freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11, 10), published_at=pub, acquired_at=acq)
    assert d.acquisition_delay == timedelta(hours=16, minutes=30) and d.age_calendar_days == 1
    # 取得早於發布（矛盾）→ None；naive → None（不猜時區）
    assert freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11), published_at=acq,
                                acquired_at=pub).acquisition_delay is None
    assert freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11), published_at=datetime(2026, 12, 10, 17),
                                acquired_at=acq).acquisition_delay is None
    # 缺一個 → None
    assert freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11), acquired_at=acq).acquisition_delay is None


def test_dims_ttl_original_unit_not_converted():
    n = now_at(2026, 12, 11, 10)
    d = freshness_dimensions(date(2026, 12, 10), now=n, ttl_value=90, ttl_unit="s")
    assert d.ttl == RC.Ttl(90, "s")                                   # 秒不強轉成分／天
    assert freshness_dimensions(date(2026, 12, 10), now=n, ttl_value=2, ttl_unit="min").ttl == RC.Ttl(2, "min")
    assert freshness_dimensions(date(2026, 12, 10), now=n, ttl_value=0, ttl_unit="d").ttl == RC.Ttl(0, "d")
    for v, u in ((-1, "s"), (True, "s"), (3.0, "s"), ("7", "s"), (5, "hours"), (5, None), (None, "s")):
        assert freshness_dimensions(date(2026, 12, 10), now=n, ttl_value=v, ttl_unit=u).ttl is None
    # TTL 不影響其他三量
    a = freshness_dimensions(date(2026, 12, 10), now=n)
    b = freshness_dimensions(date(2026, 12, 10), now=n, ttl_value=1, ttl_unit="s")
    assert (a.age_calendar_days, a.acquisition_delay, a.release_gap) == (b.age_calendar_days, b.acquisition_delay, b.release_gap)


def test_dims_release_gap_shows_history_not_next_release():
    # 資料日 12/07，現在 12/11 18:00：12/08、09、10、11 已到期而缺
    d = freshness_dimensions(date(2026, 12, 7), now=now_at(2026, 12, 11, 18), calendar=cal(), source_key="twse_fmtqik")
    assert d.release_gap.missing == (date(2026, 12, 8), date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11))
    assert d.release_gap.earliest_deadline == now_at(2026, 12, 8, 17)
    # 沒缺口＝判得出的空缺口（≠ None）
    ok = freshness_dimensions(date(2026, 12, 11), now=now_at(2026, 12, 11, 18), calendar=cal(), source_key="twse_fmtqik")
    assert ok.release_gap == RC.ReleaseGap((), None)
    # 17:00 前：12/11 未到期，不算缺
    early = freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11, 9), calendar=cal(), source_key="twse_fmtqik")
    assert early.release_gap == RC.ReleaseGap((), None)


@pytest.mark.parametrize("kw", [dict(source_key="yahoo_twii"), dict(source_key=None), dict(calendar=None),
                                dict(calendar=cal(unclassified=[date(2026, 12, 9)]))])
def test_dims_release_gap_none_when_unproven(kw):
    base = dict(calendar=cal(), source_key="twse_fmtqik")
    base.update(kw)
    assert freshness_dimensions(date(2026, 12, 7), now=now_at(2026, 12, 11, 18), **base).release_gap is None


def test_dims_bad_asof_and_naive_now():
    assert freshness_dimensions(date(2026, 12, 12), now=now_at(2026, 12, 11)).age_calendar_days is None
    assert freshness_dimensions(None, now=now_at(2026, 12, 11)).age_calendar_days is None
    with pytest.raises(TypeError):
        freshness_dimensions(T, now=datetime(2026, 12, 11))


# ── M1 去重／版本 ─────────────────────────────────────────────────────

def _rec(identity, ver, val, obs=date(2026, 6, 30), at=None):
    return dict(i=identity, v=ver, val=val, obs=obs, at=at)


KEY = lambda r: DataKey(r["i"], r["obs"], r["v"])          # noqa: E731
CONTENT = lambda r: r["val"]                               # noqa: E731


def test_same_key_same_content_is_idempotent():
    a, b = _rec("2330", "v1", 1.0), _rec("2330", "v1", 1.0)
    r = dedupe_by_key([a, b], KEY, CONTENT)
    assert r.kept == (a,) and r.conflicts == () and r.duplicates_dropped == 1


@pytest.mark.parametrize("ver", ["v1", None])
def test_same_key_different_value_conflict_quarantined_no_first_or_last(ver):
    a, b, c = _rec("2330", ver, 1.0), _rec("2330", ver, 2.0), _rec("2317", "v1", 5.0)
    r = dedupe_by_key([a, b, c], KEY, CONTENT)
    assert r.kept == (c,)                                              # 衝突兩筆都不留（不任選首／末）
    assert len(r.conflicts) == 1 and r.conflicts[0][1] == (a, b)


def test_different_versions_all_kept_not_conflict():
    a, b, c = _rec("2330", "v1", 1.0), _rec("2330", "v2", 2.0), _rec("2330", None, 3.0)
    r = dedupe_by_key([a, b, c], KEY, CONTENT)
    assert r.kept == (a, b, c) and r.conflicts == ()


def test_key_order_preserved_and_bad_key_rejected():
    a, b = _rec("A", "v1", 1), _rec("B", "v1", 2)
    assert dedupe_by_key([b, a, b], KEY, CONTENT).kept == (b, a)
    assert dedupe_by_key([], KEY, CONTENT).kept == ()
    with pytest.raises(TypeError):
        dedupe_by_key([1], lambda r: r, lambda r: r)


@pytest.mark.parametrize("bad", [dict(identity=""), dict(observation_date="2026-06-30"),
                                 dict(observation_date=datetime(2026, 6, 30)), dict(version="")])
def test_datakey_validation(bad):
    kw = dict(identity="x", observation_date=date(2026, 6, 30), version=None)
    kw.update(bad)
    with pytest.raises((ValueError, TypeError)):
        DataKey(**kw)


def test_datakey_normalized():
    assert DataKey("0050 ", date(2026, 6, 30), " v1") == DataKey("0050", date(2026, 6, 30), "v1")


def _sel(rows, at):
    return select_version_at(rows, key_of=KEY, available_at_of=lambda r: r["at"], evaluated_at=at)


def test_select_version_by_pit_available_time():
    v1 = _rec("2330", "v1", 1.0, at=now_at(2026, 8, 21, 12))
    v2 = _rec("2330", "v2", 2.0, at=now_at(2026, 9, 18, 12))
    assert _sel([v1, v2], now_at(2026, 9, 1)).selected is v1          # 評估瞬間 v2 尚不可得（不倒填）
    assert _sel([v1, v2], now_at(2026, 10, 1)).selected is v2
    assert _sel([v1, v2], now_at(2026, 8, 1)).selected is None


def test_select_version_unproven_revision_not_guessed():
    v1 = _rec("2330", "v1", 1.0, at=now_at(2026, 8, 21))
    none_ver = _rec("2330", None, 2.0, at=now_at(2026, 9, 1))
    no_time = _rec("2330", "v2", 2.0, at=None)
    assert _sel([v1, none_ver], now_at(2026, 10, 1)).selected is None
    assert _sel([v1, no_time], now_at(2026, 10, 1)).selected is None
    tie_a = _rec("2330", "v1", 1.0, at=now_at(2026, 8, 21))
    tie_b = _rec("2330", "v2", 2.0, at=now_at(2026, 8, 21))
    assert _sel([tie_a, tie_b], now_at(2026, 10, 1)).selected is None
    assert _sel([], now_at(2026, 10, 1)).selected is None
    assert _sel([v1, _rec("2317", "v1", 1.0, at=now_at(2026, 8, 21))], now_at(2026, 10, 1)).selected is None
    with pytest.raises(TypeError):
        _sel([v1], datetime(2026, 10, 1))


def test_select_single_unversioned_with_available_time():
    one = _rec("2330", None, 1.0, at=now_at(2026, 8, 21))
    assert _sel([one], now_at(2026, 10, 1)).selected is one
    assert _sel([_rec("2330", None, 1.0, at=None)], now_at(2026, 10, 1)).selected is None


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




# ── O1 c7613030867 mini delta ──────────────────────────────────────────

def test_taipei_today_not_utc_today_at_day_boundary():
    # 12/11 23:00Z ＝ 台北 12/12 07:00：as_of=12/12 不是未來日（若誤用 UTC 日會被判 UNDETERMINED）
    n = datetime(2026, 12, 11, 23, 0, tzinfo=timezone.utc)
    j = classify_release_state(now=n, as_of=date(2026, 12, 12), has_value=True,
                               next_expected_release_at=datetime(2026, 12, 12, 17, tzinfo=TP), prior_complete=True)
    assert j.release is S.NOT_YET_PUBLISHED
    # 反向：UTC 12/12 17:00Z ＝ 台北 12/13 01:00；as_of=12/14 才是未來
    n2 = datetime(2026, 12, 12, 17, 0, tzinfo=timezone.utc)
    assert classify_release_state(now=n2, as_of=date(2026, 12, 13), has_value=True,
                                  next_expected_release_at=datetime(2026, 12, 14, 17, tzinfo=TP),
                                  prior_complete=True).release is S.NOT_YET_PUBLISHED
    assert classify_release_state(now=n2, as_of=date(2026, 12, 14), has_value=True,
                                  next_expected_release_at=datetime(2026, 12, 14, 17, tzinfo=TP),
                                  prior_complete=True).release is S.UNDETERMINED
    # dimensions 的「今日」同為台北日
    assert freshness_dimensions(date(2026, 12, 12), now=n).age_calendar_days == 0


def test_naive_now_guard_on_none_paths():
    naive = datetime(2026, 12, 11, 18)
    for kw in (dict(as_of=None, has_value=False), dict(as_of=T, has_value=True)):
        with pytest.raises(TypeError):
            classify_release_state(now=naive, next_expected_release_at=None, **kw)
    with pytest.raises(TypeError):          # 未登錄來源、無值：仍須先擋 naive now
        RC.assess_release("yahoo_twii", None, now=naive, calendar=None, has_value=False)
    with pytest.raises(TypeError):
        RC.assess_release(None, None, now=naive, calendar=cal())


def test_content_of_unhashable_explicit_rejection():
    r = [dict(i="x", v="v1", val=[1, 2], obs=date(2026, 6, 30), at=None)]
    with pytest.raises(ValueError, match="可雜湊"):
        dedupe_by_key(r, KEY, lambda x: x["val"])


# ── D1 SHOULD／NIT（#1695 21e03066 變異探針）──────────────────────────────

def test_as_of_equals_taipei_today_boundaries():
    cal_ = cal()
    # 17:00:00 整：E＝今日；as_of＝今日 → 已涵蓋、無缺口
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=now_at(2026, 12, 11, 17), calendar=cal_)
    assert a.expected_latest_observation == date(2026, 12, 11) and a.state is S.NOT_YET_PUBLISHED
    assert a.missing_observation_dates == ()
    # 16:59:59：E＝昨日；as_of＝今日 → 比規則更新＝矛盾→無法判定（不判資料錯）
    b = RC.assess_release("twse_fmtqik", date(2026, 12, 11), now=now_at(2026, 12, 11, 16, 59, 59), calendar=cal_)
    assert b.expected_latest_observation == date(2026, 12, 10) and b.state is S.UNDETERMINED


def test_missing_dates_when_E_is_exactly_cutoff():
    a = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=now_at(2026, 12, 11, 17, 0, 0), calendar=cal())
    assert a.missing_observation_dates == (date(2026, 12, 11),) and a.missed_releases == 1
    b = RC.assess_release("twse_fmtqik", date(2026, 12, 10), now=now_at(2026, 12, 11, 16, 59, 59), calendar=cal())
    assert b.missing_observation_dates == () and b.state is S.NOT_YET_PUBLISHED
    d = freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11, 17), calendar=cal(), source_key="twse_fmtqik")
    assert d.release_gap == RC.ReleaseGap((date(2026, 12, 11),), now_at(2026, 12, 11, 17))
    e = freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11, 16, 59, 59), calendar=cal(),
                             source_key="twse_fmtqik")
    assert e.release_gap == RC.ReleaseGap((), None)


def test_age_calendar_days_uses_taipei_day_not_utc_day():
    # UTC 12/10 20:00 ＝ 台北 12/11 04:00：as_of=12/10 距今 1 日（誤用 UTC 日會得 0）
    n = datetime(2026, 12, 10, 20, 0, tzinfo=timezone.utc)
    assert freshness_dimensions(date(2026, 12, 10), now=n).age_calendar_days == 1
    # UTC 00:00–08:00 區間逐小時：台北日恆為 UTC 日＋1 的同一天（00:00Z＝08:00 台北）… 7:59Z＝15:59 台北仍同日
    for h in (0, 4, 7):
        n2 = datetime(2026, 12, 11, h, 0, tzinfo=timezone.utc)
        assert freshness_dimensions(date(2026, 12, 11), now=n2).age_calendar_days == 0
    # UTC 16:00 起台北已是隔日：as_of=12/11 距今 1 日
    n3 = datetime(2026, 12, 11, 16, 0, tzinfo=timezone.utc)
    assert freshness_dimensions(date(2026, 12, 11), now=n3).age_calendar_days == 1


def test_no_value_not_yet_with_prior_gap_is_release_due():
    j = cls(has_value=False, as_of=None, prior_complete=False)       # now 10:00 < 17:00（尚未到）
    assert j.release is S.RELEASE_DUE
    assert cls(has_value=False, as_of=None, prior_complete=None).release is S.UNDETERMINED
    assert cls(has_value=False, as_of=None, prior_complete=True).release is S.NOT_YET_PUBLISHED


def test_primary_order_quarantine_over_fetch_failed_pinned():
    j = cls(source_quarantined=True, upstream_state="FETCH_FAILED", evaluated=False)
    assert j.source_states == (S.SOURCE_QUARANTINED, S.FETCH_FAILED, S.NOT_EVALUATED)
    assert j.primary is S.SOURCE_QUARANTINED
    k = cls(upstream_state="FETCH_FAILED", evaluated=False)
    assert k.source_states == (S.FETCH_FAILED, S.NOT_EVALUATED) and k.primary is S.FETCH_FAILED


def test_ttl_units_closed_set():
    assert RC.TTL_UNITS == ("s", "min", "d")
    for u in ("sec", "m", "h", "S", "seconds"):
        assert freshness_dimensions(date(2026, 12, 10), now=now_at(2026, 12, 11), ttl_value=5, ttl_unit=u).ttl is None


class _Secret:
    """帶私值的錯型別物件：repr／str 皆含標記；若例外訊息用 `!r`／`{x}` 回顯就會洩漏。"""
    MARK = "SECRET-HOLDING-9999"
    __hash__ = None          # 供 content_of 的「不可雜湊」入口

    def __repr__(self) -> str:
        return self.MARK

    __str__ = __repr__


_SEC = _Secret()
_OK_NOW = now_at(2026, 12, 11, 10)
_OK_KEY = lambda x: RC.DataKey("a", T, None)          # noqa: E731

# 每個入口各自把 secret 放進「該入口被驗證的那個參數」（O1 S1：逐處 !r 突變須各自轉紅）
_ECHO_ENTRIES = {
    "require_bool": lambda: cls(has_value=_SEC),
    "classify_now": lambda: cls(now=_SEC),
    "classify_upstream_state": lambda: cls(upstream_state=_SEC),
    "classify_next_release": lambda: cls(next_expected_release_at=_SEC),
    "assess_now": lambda: RC.assess_release("twse_fmtqik", T, now=_SEC, calendar=cal()),
    "dimensions_now": lambda: RC.freshness_dimensions(T, now=_SEC),
    "datakey_identity": lambda: RC.DataKey(_SEC, T, None),
    "datakey_observation_date": lambda: RC.DataKey("a", _SEC, None),
    "datakey_version": lambda: RC.DataKey("a", T, _SEC),
    "dedupe_key_of": lambda: RC.dedupe_by_key([1], lambda x: _SEC, lambda x: 1),
    "dedupe_content_of": lambda: RC.dedupe_by_key([1], _OK_KEY, lambda x: _SEC),
    "select_evaluated_at": lambda: RC.select_version_at(
        [1], key_of=_OK_KEY, available_at_of=lambda x: None, evaluated_at=_SEC),
    "monthly_due_day_today": lambda: RC.monthly_release_with_due_day(
        "2026-10-01", lag_days=10, today=_SEC),
}


@pytest.mark.parametrize("name", sorted(_ECHO_ENTRIES))
def test_exception_messages_do_not_echo_raw_input(name):
    """G1 SHOULD／O1 S1：13 個例外入口各自只回顯型別名，不回顯原值。"""
    with pytest.raises((TypeError, ValueError)) as ei:
        _ECHO_ENTRIES[name]()
    msg = str(ei.value)
    assert _Secret.MARK not in msg
    assert "_Secret" in msg                       # 型別名有回顯


@pytest.mark.parametrize("prior,state,reason", [
    (True, S.NOT_YET_PUBLISHED, "無值且尚未到應發布時點，前期齊備已證"),
    (None, S.UNDETERMINED, "無值且前期齊備未證，不下「尚未發布」結論"),
    (False, S.RELEASE_DUE, "無值且前期有已到期缺口"),
])
def test_no_value_not_yet_state_and_reason_agree(prior, state, reason):
    """AI2 M4 原因分支：無值且未到點，狀態與原因必須一致（三組皆固定字串）。"""
    j = cls(has_value=False, as_of=None, prior_complete=prior)       # now 10:00 < 17:00
    assert (j.release, j.reason) == (state, reason)


@pytest.mark.parametrize("src_kw,src_state", [
    (dict(upstream_state="FETCH_FAILED"), S.FETCH_FAILED),
    (dict(source_quarantined=True), S.SOURCE_QUARANTINED),
])
@pytest.mark.parametrize("prior,state,reason", [
    (True, S.NOT_YET_PUBLISHED, "無值且尚未到應發布時點，前期齊備已證"),
    (None, S.UNDETERMINED, "無值且前期齊備未證，不下「尚未發布」結論"),
    (False, S.RELEASE_DUE, "無值且前期有已到期缺口"),
])
def test_source_axis_does_not_overwrite_release_reason(src_kw, src_state, prior, state, reason):
    """負控：來源軸存在時，release 軸狀態／原因不被覆寫，primary 仍取來源軸。"""
    j = cls(has_value=False, as_of=None, prior_complete=prior, **src_kw)
    assert (j.release, j.reason) == (state, reason)
    assert src_state in j.source_states and j.primary is src_state
