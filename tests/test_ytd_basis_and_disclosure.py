"""Q39 / PQ-C4-2 + P1 G-B1/G-A/G-E:YTD 口徑標註、單季候選欄、發布期落差揭露、月頻到期日當天。"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from shared.release_contract import ReleaseState, monthly_release_with_due_day
from shared.staleness import monthly_release_status
from src.compute.screener.fundamental_prescreen import run_fundamental_prescreen
from src.compute.screener.snapshot_release_disclosure import snapshot_release_disclosure
from src.compute.screener.ytd_basis import (
    BASIS_UNVERIFIED, BASIS_YTD, single_quarter_candidates, ytd_basis)


def _row(sid="1101", y=114, s=1, rev=100.0, gp=30.0, op=20.0, ni=10.0, eps=1.0,
         src=None, market="sii"):
    return {"stock_id": sid, "roc_year": y, "season": s, "revenue": rev, "gross_profit": gp,
            "op_income": op, "net_income": ni, "eps": eps, "market": market,
            "source": src if src is not None else f"MOPS:t163sb04:{market}:Y{y}S{s:02d}",
            "total_assets": 1000.0, "total_liab": 300.0, "current_assets": 500.0}


def test_basis_ok_and_mismatch_variants():
    df = pd.DataFrame([
        _row(), _row(src="MOPS:t163sb04:sii:Y114S02"),       # 季別不符
        _row(src="MOPS:t163sb04:sii:Y113S01"),               # 年度不符
        _row(src="MOPS:t163sb04:otc:Y114S01"),               # 市場不符
        _row(src="MOPS:t163sb05:sii:Y114S01"),               # 表名不符
        _row(src="garbage"), _row(src=None)])
    df.loc[6, "source"] = None
    assert list(ytd_basis(df)) == [BASIS_YTD] + [BASIS_UNVERIFIED] * 6


def test_basis_missing_columns_and_empty():
    assert list(ytd_basis(pd.DataFrame({"stock_id": ["1"]}))) == [BASIS_UNVERIFIED]
    assert ytd_basis(pd.DataFrame()).empty


def test_basis_not_inferred_from_ratio():
    # 相鄰季營收比例像 YTD 也不得因此標累計:source 缺 → unverified
    df = pd.DataFrame([_row(s=1, rev=100), _row(s=2, rev=200)]).drop(columns=["source"])
    assert set(ytd_basis(df)) == {BASIS_UNVERIFIED}


def test_prescreen_adds_basis_without_changing_passes():
    cur = pd.DataFrame([_row(y=115, s=2), _row("2", y=115, s=2, src="x")])
    prev = pd.DataFrame([_row(y=114, s=2, gp=20.0, op=10.0, ni=5.0),
                         _row("2", y=114, s=2, gp=20.0, op=10.0, ni=5.0)])
    out = run_fundamental_prescreen(cur, prev)
    assert list(out.columns)[-1] == "basis"
    assert out["basis"].tolist() == [BASIS_YTD, BASIS_UNVERIFIED]
    # 兩列財務值相同 → pass 判定相同(basis 不影響篩選)
    assert out.loc[0, ["pass_debt", "pass_three_rise", "pass_net_current", "pass_eps_positive"]].tolist() == \
        out.loc[1, ["pass_debt", "pass_three_rise", "pass_net_current", "pass_eps_positive"]].tolist()
    assert out["survivor"].all()
    assert run_fundamental_prescreen(cur.iloc[0:0], prev).columns[-1] == "basis"


def _q(sid, y, s, rev, gp, op, ni, eps, **kw):
    return _row(sid, y, s, rev, gp, op, ni, eps, **kw)


def test_single_quarter_differences_amounts_not_ratios():
    df = pd.DataFrame([_q("A", 114, 1, 100, 40, 20, 10, 1.0), _q("A", 114, 2, 300, 100, 60, 30, 3.0),
                       _q("A", 114, 3, 600, 220, 120, 70, 7.0), _q("A", 115, 1, 50, 10, 5, 2, 0.5)])
    o = single_quarter_candidates(df).set_index(["roc_year", "season"])
    assert o.loc[(114, 1), "sq_revenue"] == 100 and o.loc[(114, 1), "sq_eps"] == 1.0   # Q1 同口徑
    assert o.loc[(114, 2), "sq_revenue"] == 200 and o.loc[(114, 2), "sq_gross_profit"] == 60
    assert o.loc[(114, 2), "sq_gross_margin"] == pytest.approx(60 / 200)       # 金額差分後相除
    assert o.loc[(114, 2), "sq_gross_margin"] != pytest.approx(100 / 300 - 40 / 100)  # 非差分比率
    assert o.loc[(114, 3), "sq_net_margin"] == pytest.approx(40 / 300)
    assert np.isnan(o.loc[(114, 2), "sq_eps"]) and np.isnan(o.loc[(114, 3), "sq_eps"])  # EPS 不差分
    assert o.loc[(115, 1), "sq_revenue"] == 50                                   # 不跨年相減


def test_single_quarter_missing_prev_unverified_and_negative():
    df = pd.DataFrame([_q("B", 114, 2, 300, 100, 60, 30, 3.0),                    # 缺 Q1
                       _q("C", 114, 1, 100, 40, 20, 10, 1.0), _q("C", 114, 2, 80, 40, 20, 10, 1.0),  # 單季營收 <0
                       _q("D", 114, 1, 100, 40, 20, 10, 1.0), _q("D", 114, 2, 300, 100, 60, 30, 3.0, src="bad")])
    o = single_quarter_candidates(df).set_index(["stock_id", "season"])
    assert np.isnan(o.loc[("B", 2), "sq_revenue"])
    assert np.isnan(o.loc[("C", 2), "sq_revenue"]) and np.isnan(o.loc[("C", 2), "sq_gross_margin"])
    assert np.isnan(o.loc[("D", 2), "sq_revenue"]) and o.loc[("D", 2), "basis"] == BASIS_UNVERIFIED


def test_single_quarter_fail_loud_and_empty():
    assert single_quarter_candidates(pd.DataFrame()).empty
    with pytest.raises(ValueError):
        single_quarter_candidates(pd.DataFrame([_q("A", 114, 5, 1, 1, 1, 1, 1)]))
    with pytest.raises(ValueError):
        single_quarter_candidates(pd.DataFrame([_q("A", 114, 1, 1, 1, 1, 1, 1)] * 2))
    with pytest.raises(ValueError):
        single_quarter_candidates(pd.DataFrame({"stock_id": ["A"]}))


def test_disclosure_lag_and_undetermined():
    meta = {"roc_year": 115, "season": 2}
    cur = pd.DataFrame([_row(y=115, s=2)]).assign(fetched_at="2026-09-18T10:00:00+00:00")
    d = snapshot_release_disclosure(meta, cur, today=dt.date(2026, 12, 11))
    assert (d["snapshot_quarter"], d["expected_quarter"], d["lag_periods"]) == ("115Q2", "115Q3", 1)
    assert d["release_state"] == ReleaseState.UNDETERMINED.value
    assert d["oldest_input_quarter_end"] == dt.date(2026, 6, 30)
    assert d["oldest_fetched_at"].startswith("2026-09-18") and d["basis"] == BASIS_YTD
    # 當期(11/14 前仍是 Q2)→ 0
    assert snapshot_release_disclosure(meta, cur, today=dt.date(2026, 11, 1))["lag_periods"] == 0


@pytest.mark.parametrize("meta", [None, {}, {"roc_year": "x", "season": 2}, {"roc_year": 115, "season": 9}])
def test_disclosure_bad_meta_is_none_not_guess(meta):
    d = snapshot_release_disclosure(meta, None, today=dt.date(2026, 12, 11))
    assert d["snapshot_quarter"] is None and d["lag_periods"] is None
    assert d["basis"] == BASIS_UNVERIFIED


def test_disclosure_mixed_basis_is_unverified_and_bad_today():
    cur = pd.DataFrame([_row(y=115, s=2), _row("2", y=115, s=2, src="x")])
    assert snapshot_release_disclosure({"roc_year": 115, "season": 2}, cur,
                                       today=dt.date(2026, 12, 11))["basis"] == BASIS_UNVERIFIED
    with pytest.raises(TypeError):
        snapshot_release_disclosure({}, None, today="2026-12-11")


def test_monthly_due_day_annotation_only():
    kw = dict(lag_days=10)
    # 到期日當天:前兩項與既有 producer 逐字相同,另加 UNDETERMINED
    for today in (dt.date(2026, 12, 10), dt.date(2026, 12, 11), dt.date(2026, 12, 12)):
        b, o, st = monthly_release_with_due_day("2026-10-01", today=today, **kw)
        assert (b, o) == monthly_release_status("2026-10-01", today=today, **kw)
        assert (st is ReleaseState.UNDETERMINED) == (today == dt.date(2026, 12, 11))
    # 資料已含該期 → 不加註
    assert monthly_release_with_due_day("2026-11-01", today=dt.date(2026, 12, 11), **kw)[2] is None
    # 未登錄／無法解析 → (None, None, None)
    assert monthly_release_with_due_day("garbage", today=dt.date(2026, 12, 11), **kw) == (None, None, None)
    with pytest.raises(TypeError):
        monthly_release_with_due_day("2026-10-01", today=dt.datetime(2026, 12, 11), **kw)


def test_oldest_fetched_at_uses_time_not_string_order():
    cur = pd.DataFrame([_row(y=115, s=2), _row("2", y=115, s=2)])
    cur["fetched_at"] = ["2026-09-18T10:00:00+08:00", "2026-09-18T03:00:00+00:00"]   # 前者實為 02:00Z（較早）；字串序會選後者
    d = snapshot_release_disclosure({"roc_year": 115, "season": 2}, cur, today=dt.date(2026, 12, 11))
    assert d["oldest_fetched_at"].startswith("2026-09-18T02:00:00")
    cur["fetched_at"] = ["garbage", None]
    assert snapshot_release_disclosure({"roc_year": 115, "season": 2}, cur, today=dt.date(2026, 12, 11))["oldest_fetched_at"] is None
