"""資料發布時效顯示層（release_display）：七態獨立字樣、兩軸並列、四量獨立、無證據→無法判定／尚未提供。
基準＝#1695 `shared/release_contract.py`（caea85c2）。時間一律注入（09:00／16:59:59／17:00 台北），⛔ 讀時鐘。"""
from __future__ import annotations

import dataclasses
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from shared.release_contract import (
    FreshnessDimensions, ReleaseGap, ReleaseJudgement, ReleaseState, Ttl, classify_release_state, freshness_dimensions,
)
from shared.ui2_contract import release_text as T
from src.services.ui2 import release_display as R

TP = ZoneInfo("Asia/Taipei")
AS_OF = date(2026, 12, 10)
NXT = datetime(2026, 12, 11, 17, 0, 0, tzinfo=TP)


def _j(h, m, s, **kw):
    base = dict(now=datetime(2026, 12, 11, h, m, s, tzinfo=TP), as_of=AS_OF, has_value=True,
                next_expected_release_at=NXT, prior_complete=True)
    base.update(kw)
    return classify_release_state(**base)


def test_flag_default_off():
    assert R.RELEASE_AXIS_DRAFT is False


@pytest.mark.parametrize("hms,expected", [
    ((9, 0, 0), "下一期尚未發布"),
    ((16, 59, 59), "下一期尚未發布"),
    ((17, 0, 0), "已到預期發布時間，資料尚未取得"),     # 17:00:00 起＝已到期（專案自訂窗口，非官方）
])
def test_boundary_cases_0900_165959_1700(hms, expected):
    assert R.release_state_lines(_j(*hms)) == (f"發布時效：{expected}",)


def test_every_state_has_its_own_distinct_text_and_internal_code_never_leaks():
    texts = {R.release_state_text(s) for s in ReleaseState}
    assert len(texts) == len(ReleaseState) == 7                                   # 七碼各自獨立
    assert texts == set(T.RELEASE_STATE_TEXT.values())
    for s in ReleaseState:
        assert s.value not in R.release_state_text(s) and "_" not in R.release_state_text(s)
    assert R.release_state_text(ReleaseState.MISSING_DATA) == "資料未備"          # ≠「資料未取得」（本次未取得）
    assert "資料未取得" not in "".join(texts)
    for forbidden in ("過期", "STALE", "stale"):                                  # ⛔ 發布軸不產生過期結論
        assert forbidden not in "".join(texts)


def test_unknown_code_fails_closed():
    with pytest.raises(ValueError):
        R.release_state_text("whatever")                                          # type: ignore[arg-type]
    with pytest.raises(TypeError):
        R.release_state_lines("x")                                                # type: ignore[arg-type]


def test_no_evidence_is_undetermined_and_all_four_quantities_not_provided():
    lines = R.release_axis_lines(None, None)
    assert lines[0] == "發布狀態：無法判定"
    assert lines[1:] == ("資料日距今：尚未提供", "發布至取得延遲：尚未提供", "已錯過預期發布：尚未提供", "快取保存期限：尚未提供")
    assert not any(ch.isdigit() for ch in "".join(lines))                         # ⛔ 補 0、⛔ 推估


def test_source_axis_and_release_axis_are_both_kept_and_independent():
    now = datetime(2026, 12, 11, 9, 0, 0, tzinfo=TP)
    j = classify_release_state(now=now, as_of=AS_OF, has_value=True, next_expected_release_at=NXT, prior_complete=True,
                               source_quarantined=True, upstream_state="FETCH_FAILED", evaluated=False)
    assert R.release_state_lines(j) == (
        "發布狀態：來源已隔離，暫停使用", "發布狀態：上游最近一次抓取失敗", "發布狀態：尚未評估", "發布時效：下一期尚未發布")
    # 隔離／失敗不蘊含資料新舊：發布時效軸仍照自己的證據顯示（上面為「下一期尚未發布」），也不出現過期字樣
    assert "過期" not in "".join(R.release_state_lines(j))


def test_missing_prior_complete_unproven_is_undetermined_and_false_is_due():
    assert R.release_state_lines(_j(9, 0, 0, prior_complete=None)) == ("發布時效：無法判定",)
    assert R.release_state_lines(_j(9, 0, 0, prior_complete=False)) == ("發布時效：已到預期發布時間，資料尚未取得",)


def test_quantities_real_zero_vs_not_provided_and_negative_is_not_masquerading():
    zero = FreshnessDimensions(0, None, None, timedelta(0), ReleaseGap((), None), Ttl(0, "s"))
    assert R.quantity_lines(zero) == ("資料日距今 0 天", "發布至取得延遲 0 小時", "已錯過 0 期預期發布", "快取保存期限 0 秒")
    neg = FreshnessDimensions(-1, -2, -3, timedelta(seconds=-1), None, Ttl(-5, "s"))
    assert R.quantity_lines(neg) == R.quantity_lines(None)                        # 負值＝尚未提供，⛔ 冒充過期／0
    assert R.quantity_lines(FreshnessDimensions(None, None, None, None, None, None)) == R.quantity_lines(None)


def test_age_units_are_labelled_separately_and_ttl_keeps_original_unit():
    d = FreshnessDimensions(3, 2, None, None, None, Ttl(30, "min"))
    q = R.quantity_lines(d)
    assert q[0] == "資料日距今 3 天／資料日距今 2 個交易日"
    assert q[3] == "快取保存期限 30 分"
    assert R.quantity_lines(FreshnessDimensions(5, None, 3, None, None, Ttl(2, "d")))[0:1] == ("資料日距今 5 天／資料日距今 3 個平日（僅週一至五）",)
    assert R.quantity_lines(FreshnessDimensions(None, None, None, None, None, Ttl(2, "d")))[3] == "快取保存期限 2 天"
    bad = FreshnessDimensions(None, None, None, None, None, Ttl(2, "weeks"))      # 非封閉集單位
    assert R.quantity_lines(bad)[3] == "快取保存期限：尚未提供"


@pytest.mark.parametrize("td,expected", [
    (timedelta(0), "發布至取得延遲 0 小時"),                                   # 真零
    (timedelta(seconds=1), "發布至取得延遲 未滿 1 小時"),                      # 正值不冒真零
    (timedelta(microseconds=1), "發布至取得延遲 未滿 1 小時"),
    (timedelta(seconds=3599), "發布至取得延遲 未滿 1 小時"),
    (timedelta(seconds=3600), "發布至取得延遲 1 小時"),
    (timedelta(hours=5, minutes=59), "發布至取得延遲 5 小時"),
    (timedelta(seconds=86399), "發布至取得延遲 23 小時"),
    (timedelta(seconds=86400), "發布至取得延遲 1 天 0 小時"),
    (timedelta(days=2, hours=3), "發布至取得延遲 2 天 3 小時"),
])
def test_delay_boundaries(td, expected):
    assert R.quantity_lines(FreshnessDimensions(None, None, None, td, None, None))[1] == expected


def test_delay_none_and_negative_are_not_provided_never_zero():
    for v in (None, timedelta(seconds=-1)):
        line = R.quantity_lines(FreshnessDimensions(None, None, None, v, None, None))[1]
        assert line == "發布至取得延遲：尚未提供" and "0" not in line


def test_weekday_age_states_monday_to_friday_only():
    line = R.quantity_lines(FreshnessDimensions(None, None, 3, None, None, None))[0]
    assert line == "資料日距今 3 個平日（僅週一至五）" and "交易日" not in line


def test_missed_releases_with_earliest_deadline_in_taipei_time():
    gap = ReleaseGap((date(2026, 12, 9), date(2026, 12, 10)), datetime(2026, 12, 9, 17, 0, 0, tzinfo=TP))
    line = R.quantity_lines(FreshnessDimensions(None, None, None, None, gap, None))[2]
    assert line == "已錯過 2 期預期發布（最早到期 2026-12-09 17:00）"


def test_end_to_end_with_real_contract_dimensions():
    now = datetime(2026, 12, 11, 17, 0, 0, tzinfo=TP)
    d = freshness_dimensions(AS_OF, now=now, ttl_value=15, ttl_unit="min")        # 無 calendar／來源規則 → 僅距今曆日與 TTL 已證
    q = R.quantity_lines(d)
    assert q == ("資料日距今 1 天", "發布至取得延遲：尚未提供", "已錯過預期發布：尚未提供", "快取保存期限 15 分")


def test_module_is_pure_no_clock_no_io():
    import ast
    import inspect
    src = inspect.getsource(R)
    tree = ast.parse(src)
    calls = {(getattr(getattr(n.func, "value", None), "id", None), getattr(n.func, "attr", None))
             for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not {c for c in calls if c[1] in {"now", "utcnow", "today", "time"}}


# ── P1 c7619161364 S-1（R2）：RELEASE_DUE 一律與「已錯過 N 期」句同列，不可被讀成「下一期已逾期」 ──────────────
def test_s1_release_due_is_always_listed_with_the_missed_periods_line():
    """RELEASE_DUE 三個產生分支都只吃 state 不吃 reason ⇒ 顯示層必須永遠附「已錯過預期發布」句（有缺口證據＝N 期＋最早到期；無＝尚未提供）。"""
    due = ReleaseJudgement(ReleaseState.RELEASE_DUE, (), ReleaseState.RELEASE_DUE, "")
    now = datetime(2026, 11, 13, 17, 5, tzinfo=ZoneInfo("Asia/Taipei"))
    gap = ReleaseGap((date(2026, 11, 12),), datetime(2026, 11, 12, 17, 0, tzinfo=ZoneInfo("Asia/Taipei")))
    dims = freshness_dimensions(date(2026, 11, 11), now=now)
    with_gap = dataclasses.replace(dims, release_gap=gap)
    lines = R.release_axis_lines(due, with_gap)
    assert T.RELEASE_STATE_TEXT["release_due"] in " ".join(lines)
    assert any(x.startswith("已錯過 1 期預期發布") and "最早到期 2026-11-12 17:00" in x for x in lines), lines
    no_gap = R.release_axis_lines(due, dataclasses.replace(dims, release_gap=None))
    assert any(x.startswith(T.LABELS_QUANTITY["missed"]) and x.endswith(T.NOT_PROVEN) for x in no_gap), no_gap


@pytest.mark.parametrize("state", list(ReleaseState))
def test_s1_every_state_carries_the_missed_line_never_dropped(state):
    j = ReleaseJudgement(state, (), state, "")
    lines = R.release_axis_lines(j, None)
    assert any(x.startswith(T.LABELS_QUANTITY["missed"]) for x in lines), (state, lines)


def test_s1_wired_rows_never_produce_release_due_or_not_yet_published_without_rule():
    """M2 負控：目前接線的兩列（twii／位階）沒有登錄發布規則 ⇒ 任何 snapshot 情境都不得出現 release_due／not_yet_published 字樣。"""
    from src.services.ui2.real_canonical import freshness_item_specs
    from tests.test_ui2_p1_human_text import _snapshots
    banned = (T.RELEASE_STATE_TEXT["release_due"], T.RELEASE_STATE_TEXT["not_yet_published"])
    now = datetime(2026, 11, 13, 17, 5, tzinfo=ZoneInfo("Asia/Taipei"))
    old = R.RELEASE_AXIS_DRAFT
    R.RELEASE_AXIS_DRAFT = True
    try:
        seen = 0
        for name, snap in _snapshots().items():
            for row in freshness_item_specs(snap, now):
                txt = row.get("reason") or ""
                seen += 1
                assert not any(b in txt for b in banned), (name, row.get("label"), txt)
        assert seen >= 8                                     # 牙：情境與列沒有被清空
    finally:
        R.RELEASE_AXIS_DRAFT = old
