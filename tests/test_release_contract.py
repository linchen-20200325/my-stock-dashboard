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
    assert _c(upstream_state="UNDETERMINED") is ReleaseState.NOT_YET_PUBLISHED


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
    assert d3.expected_release_gap_days == 0               # 尚未到期 ≠ 落差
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
