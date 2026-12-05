"""tests/test_official_twse_freshness.py — L3 `official_twse_freshness`（官方 FMTQIK 快取事實的新鮮度判定）的行為／範圍／突變測試。

零真實網路、零時鐘（`now` 皆注入）；日期全為假造的 2030 年（2030-03-04 週一 … 2030-03-11 週一）。
規則本身（上限 3 個交易日、區間法）在 L0 `shared/freshness_policy.py`（客戶 2026-10-14 核准）；本檔測的是「fact → 新鮮度」的接線與不補值語意。
"""
from __future__ import annotations

import ast
import dataclasses
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import src.services.official_twse_freshness as fr
from shared.freshness_policy import DAILY_MAX_LAG_TRADING_DAYS, FreshnessStatus, FreshnessVerdict, assess_daily
from shared.trading_days import CalendarSets
from src.services.official_twse_cache_fact_service import (
    FACT_INVALID, FACT_MISSING, FACT_OK, OfficialCloseFact, get_official_close_fact,
)
from src.services.official_twse_cache_producer import run_fmtqik_cache_update
from src.services.official_twse_freshness import (
    CALENDAR_NONE, CALENDAR_PROVIDED, REASON_BEYOND_LIMIT, REASON_CALENDAR_INCOMPLETE, REASON_CALENDAR_UNAVAILABLE,
    REASON_DATA_DATE_IN_FUTURE, REASON_FACT_INVALID, REASON_FACT_MISSING, REASON_WITHIN_LIMIT, STATUS_FRESH, STATUS_STALE,
    STATUS_UNDETERMINABLE, OfficialCloseFreshness, assess_official_close_freshness,
)
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures)
    DEFAULT_BODY, NOW_UTC, FakeTransport, block_network, client_fetch, drop_mutant, isolate_default_cache_dir, load_mutant,
)

FRESH_REL = "src/services/official_twse_freshness.py"
ROOT = Path(__file__).resolve().parent.parent

MON, TUE, WED, THU, FRI = (date(2030, 3, d) for d in (4, 5, 6, 7, 8))
SAT, SUN, NEXT_MON = date(2030, 3, 9), date(2030, 3, 10), date(2030, 3, 11)
PREV_FRI = date(2030, 3, 1)
TAIPEI = timezone(timedelta(hours=8))


def at(day: date, hour: int = 18, minute: int = 0) -> datetime:
    """台北時間的 aware datetime。"""
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=TAIPEI)


def ok_fact(as_of: date) -> OfficialCloseFact:
    return OfficialCloseFact(state=FACT_OK, result=SimpleNamespace(as_of=as_of), source="s", dataset="d", url="u", fetched_at="t")


def cal(*, closed=(), unclassified=(), years=(2030,)) -> CalendarSets:
    """完整休市表（涵蓋 2030 年；未列為休市者＝週一～五交易、週末休市）。"""
    return CalendarSets(closed=frozenset(closed), trading=frozenset(), unclassified=frozenset(unclassified), covered_years=frozenset(years))


def assess(as_of: date, now: datetime, calendar=None, *, use_cal: bool = True) -> OfficialCloseFreshness:
    return assess_official_close_freshness(ok_fact(as_of), now=now, calendar=(cal() if use_cal and calendar is None else calendar))


# ═════════════════════ 交易日曆完整：fresh／stale ═════════════════════
class TestWithACompleteCalendar:
    def test_same_day_data_is_fresh_after_and_before_1700(self):
        for hour in (9, 16, 17, 18, 23):
            r = assess(TUE, at(TUE, hour))
            assert (r.status, r.is_stale, r.reason) == (STATUS_FRESH, False, REASON_WITHIN_LIMIT), hour
            assert (r.lag_trading_days_lower, r.lag_trading_days_upper) == (0, 0)

    def test_monday_morning_with_fridays_data_is_fresh_the_weekend_is_not_counted(self):
        r = assess(PREV_FRI, at(MON, 9))
        assert (r.status, r.is_stale) == (STATUS_FRESH, False)
        assert (r.lag_trading_days_lower, r.lag_trading_days_upper) == (1, 1)

    @pytest.mark.parametrize("now_day", [SAT, SUN])
    def test_on_the_weekend_fridays_data_is_fresh_zero_lag(self, now_day):
        r = assess(FRI, at(now_day, 12))
        assert (r.status, r.is_stale) == (STATUS_FRESH, False)
        assert r.lag_trading_days_upper == 0

    def test_at_the_limit_is_still_fresh(self):
        assert DAILY_MAX_LAG_TRADING_DAYS == 3                       # 規則取自 L0，本檔不自設門檻
        r = assess(MON, at(THU))                                     # (週一, 週四] ＝ 週二三四 ＝ 3
        assert (r.status, r.is_stale, r.lag_trading_days_lower, r.lag_trading_days_upper) == (STATUS_FRESH, False, 3, 3)

    def test_one_past_the_limit_is_stale(self):
        r = assess(MON, at(FRI))                                     # 4 個交易日
        assert (r.status, r.is_stale, r.reason) == (STATUS_STALE, True, REASON_BEYOND_LIMIT)
        assert r.lag_trading_days_lower == r.lag_trading_days_upper == 4

    def test_holidays_in_the_calendar_are_not_counted(self):
        holiday = cal(closed=[TUE, WED, THU])
        r = assess(MON, at(FRI), holiday)                            # 週二三四休市 → 只剩週五 1 個
        assert (r.status, r.is_stale, r.lag_trading_days_upper) == (STATUS_FRESH, False, 1)
        assert assess(MON, at(FRI)).status == STATUS_STALE           # 同一組日期沒有假日時是 stale（證明結果真的取決於休市表）

    def test_a_stale_verdict_may_rest_on_the_lower_bound_despite_an_unclassified_day(self):
        r = assess(MON, at(NEXT_MON), cal(unclassified=[WED]))       # 週二、四、五、一 ＝ 4 個確定交易日 ＞ 3
        assert (r.status, r.is_stale, r.lag_trading_days_lower) == (STATUS_STALE, True, 4)

    def test_the_trace_fields_are_filled(self):
        r = assess(MON, at(WED, 10))
        assert (r.data_date, r.evaluated_on, r.max_lag_trading_days, r.calendar_basis, r.fact_state) == (
            MON, WED, DAILY_MAX_LAG_TRADING_DAYS, CALENDAR_PROVIDED, FACT_OK)
        assert r.fact_reason is None and r.policy_detail


# ═════════════════════ 判不出來：不補 False ═════════════════════
class TestUndeterminableIsNeverFalse:
    def test_without_a_calendar_a_wide_gap_is_undeterminable_never_stale(self):
        r = assess(MON, at(FRI), None, use_cal=False)
        assert (r.status, r.is_stale, r.reason) == (STATUS_UNDETERMINABLE, None, REASON_CALENDAR_UNAVAILABLE)
        assert r.is_stale is not False and r.is_stale is not True
        assert (r.lag_trading_days_lower, r.lag_trading_days_upper, r.calendar_basis) == (None, None, CALENDAR_NONE)

    def test_without_a_calendar_a_gap_within_the_upper_bound_is_still_fresh(self):
        r = assess(MON, at(THU), None, use_cal=False)                # 日曆天 3 ≤ 3：不論假日，至多落後 3
        assert (r.status, r.is_stale, r.lag_trading_days_lower, r.lag_trading_days_upper) == (STATUS_FRESH, False, 0, 3)

    def test_a_year_the_calendar_does_not_cover_is_undeterminable(self):
        r = assess(MON, at(FRI), cal(years=(2029,)))
        assert (r.status, r.is_stale, r.reason) == (STATUS_UNDETERMINABLE, None, REASON_CALENDAR_INCOMPLETE)
        assert r.calendar_basis == CALENDAR_PROVIDED

    def test_an_unclassified_day_that_could_change_the_verdict_is_undeterminable(self):
        r = assess(MON, at(FRI), cal(unclassified=[WED]))            # 確定 3、可能 4（週三不明）
        assert (r.status, r.is_stale, r.reason) == (STATUS_UNDETERMINABLE, None, REASON_CALENDAR_INCOMPLETE)

    @pytest.mark.parametrize("calendar", [None, "complete", "incomplete"])
    def test_data_dated_after_the_taipei_today_is_undeterminable_never_fresh(self, calendar):
        cs = {None: None, "complete": cal(), "incomplete": cal(years=(2029,))}[calendar]
        r = assess(WED, at(TUE), cs, use_cal=False)
        assert (r.status, r.is_stale, r.reason) == (STATUS_UNDETERMINABLE, None, REASON_DATA_DATE_IN_FUTURE)
        assert r.data_date == WED and r.evaluated_on == TUE


# ═════════════════════ fact 非 ok ═════════════════════
class TestNonOkFacts:
    @pytest.mark.parametrize("state,reason,expected", [(FACT_MISSING, "cache_missing", REASON_FACT_MISSING),
                                                       (FACT_INVALID, "sha256_mismatch", REASON_FACT_INVALID)])
    def test_a_non_ok_fact_is_undeterminable_with_the_facts_own_reason(self, state, reason, expected):
        r = assess_official_close_freshness(OfficialCloseFact(state=state, reason=reason), now=at(TUE), calendar=cal())
        assert (r.status, r.is_stale, r.reason) == (STATUS_UNDETERMINABLE, None, expected)
        assert (r.fact_state, r.fact_reason, r.data_date) == (state, reason, None)
        assert r.lag_trading_days_lower is None and r.lag_trading_days_upper is None

    def test_a_non_ok_fact_is_never_judged_stale_or_fresh_whatever_the_clock(self):
        for state, reason in ((FACT_MISSING, "cache_missing"), (FACT_INVALID, "bad_schema")):
            for now in (at(MON), at(FRI), at(date(2031, 1, 1))):
                r = assess_official_close_freshness(OfficialCloseFact(state=state, reason=reason), now=now, calendar=None)
                assert r.status == STATUS_UNDETERMINABLE and r.is_stale is None


# ═════════════════════ 台北日 vs UTC 邊界、時區 ═════════════════════
class TestTaipeiDayBoundary:
    def test_utc_1600_is_the_start_of_the_next_taipei_day(self):
        before = datetime(2030, 3, 5, 15, 59, tzinfo=timezone.utc)       # 台北 03-05 23:59
        after = datetime(2030, 3, 5, 16, 0, tzinfo=timezone.utc)         # 台北 03-06 00:00
        assert assess(WED, before).reason == REASON_DATA_DATE_IN_FUTURE   # 資料日 03-06 在台北 03-05 還沒到
        r = assess(WED, after)
        assert (r.status, r.evaluated_on) == (STATUS_FRESH, WED)

    def test_the_limit_flips_exactly_at_the_taipei_midnight(self):
        before = datetime(2030, 3, 7, 15, 59, tzinfo=timezone.utc)       # 台北 03-07（週四）23:59 → 3
        after = datetime(2030, 3, 7, 16, 0, tzinfo=timezone.utc)         # 台北 03-08（週五）00:00 → 4
        assert assess(MON, before).status == STATUS_FRESH
        assert assess(MON, after).status == STATUS_STALE

    def test_a_non_taipei_aware_datetime_is_converted(self):
        tokyo = datetime(2030, 3, 8, 0, 30, tzinfo=timezone(timedelta(hours=9)))     # ＝ 台北 03-07 23:30
        r = assess(MON, tokyo)
        assert (r.status, r.evaluated_on, r.lag_trading_days_upper) == (STATUS_FRESH, THU, 3)


# ═════════════════════ 輸入檢查與結果不變式 ═════════════════════
class TestInputsAndInvariants:
    @pytest.mark.parametrize("bad", [datetime(2030, 3, 5, 18, 0), date(2030, 3, 5), "2030-03-05T18:00:00+08:00", None])
    def test_a_naive_or_non_datetime_now_raises(self, bad):
        with pytest.raises(ValueError):
            assess_official_close_freshness(ok_fact(TUE), now=bad, calendar=cal())

    def test_a_non_fact_raises(self):
        with pytest.raises(TypeError):
            assess_official_close_freshness(SimpleNamespace(ok=True), now=at(TUE), calendar=cal())     # type: ignore[arg-type]

    def test_a_non_calendar_raises(self):
        with pytest.raises(TypeError):
            assess_official_close_freshness(ok_fact(TUE), now=at(TUE), calendar={"closed": []})        # type: ignore[arg-type]

    def test_the_result_is_immutable(self):
        r = assess(TUE, at(TUE))
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.is_stale = True                                                                          # type: ignore[misc]

    @pytest.mark.parametrize("kw", [dict(status=STATUS_UNDETERMINABLE, is_stale=False, reason=REASON_FACT_MISSING),
                                    dict(status=STATUS_FRESH, is_stale=None, reason=REASON_WITHIN_LIMIT),
                                    dict(status=STATUS_STALE, is_stale=False, reason=REASON_BEYOND_LIMIT),
                                    dict(status=STATUS_FRESH, is_stale=False, reason=REASON_BEYOND_LIMIT),
                                    dict(status="unknown", is_stale=None, reason=REASON_FACT_MISSING)])
    def test_inconsistent_results_cannot_be_constructed(self, kw):
        with pytest.raises(ValueError):
            OfficialCloseFreshness(evaluated_on=TUE, **kw)

    def test_the_input_fact_is_not_modified(self):
        f = ok_fact(MON)
        assess_official_close_freshness(f, now=at(FRI), calendar=cal())
        assert f.result.as_of == MON and f.state == FACT_OK


# ═════════════════════ 與真實 producer／reader 串起來 ═════════════════════
class TestEndToEndWithTheRealCacheReader:
    def test_a_freshly_produced_cache_is_fresh_and_an_old_one_is_stale(self, tmp_path):
        run_fmtqik_cache_update(now=NOW_UTC, cache_dir=tmp_path, fetch=client_fetch(FakeTransport(body=DEFAULT_BODY)))
        fact = get_official_close_fact(cache_dir=tmp_path, today=TUE)
        assert fact.ok and fact.result.as_of == TUE
        assert assess_official_close_freshness(fact, now=at(TUE, 18), calendar=cal()).status == STATUS_FRESH
        assert assess_official_close_freshness(fact, now=at(date(2030, 3, 12), 9), calendar=cal()).status == STATUS_STALE

    def test_an_empty_cache_dir_is_undeterminable_not_stale(self, tmp_path):
        fact = get_official_close_fact(cache_dir=tmp_path, today=TUE)
        r = assess_official_close_freshness(fact, now=at(TUE), calendar=cal())
        assert (r.status, r.is_stale, r.reason, r.fact_reason) == (STATUS_UNDETERMINABLE, None, REASON_FACT_MISSING, "cache_missing")


# ═════════════════════ undeterminable 的 policy_detail 不得帶天數／區間（O-1318 建議①）═════════════════════
_DAY_COUNT_WORDS = ("落後", "個交易日", "上限", "～")
_RANGE_RE = re.compile(r"\d+\s*[～~\-–]\s*\d+")


def _undeterminable_cases() -> list[tuple[str, OfficialCloseFreshness]]:
    """涵蓋所有 undeterminable 路徑：fact 非 ok（missing／invalid）、資料日在未來、休市表取不到、未涵蓋年度、區間內有無法分類日。"""
    return [
        ("fact_missing", assess_official_close_freshness(OfficialCloseFact(state=FACT_MISSING, reason="cache_missing"), now=at(FRI), calendar=cal())),
        ("fact_invalid", assess_official_close_freshness(OfficialCloseFact(state=FACT_INVALID, reason="bad_schema"), now=at(FRI), calendar=None)),
        ("future_complete", assess(WED, at(TUE), cal(), use_cal=False)),
        ("future_no_calendar", assess(WED, at(TUE), None, use_cal=False)),
        ("calendar_unavailable", assess(MON, at(FRI), None, use_cal=False)),
        ("calendar_year_not_covered", assess(MON, at(FRI), cal(years=(2029,)))),
        ("calendar_unclassified_day", assess(MON, at(FRI), cal(unclassified=[WED]))),
    ]


class TestUndeterminablePolicyDetailCarriesNoNumbers:
    @pytest.mark.parametrize("label,r", _undeterminable_cases(), ids=[c[0] for c in _undeterminable_cases()])
    def test_policy_detail_is_none_and_never_a_day_count_or_range(self, label, r):
        assert r.status == STATUS_UNDETERMINABLE and r.is_stale is None, label
        assert (r.lag_trading_days_lower, r.lag_trading_days_upper) == (None, None), label       # 欄位與文字必須一致
        assert r.policy_detail is None, label
        text = r.policy_detail or ""
        assert not _RANGE_RE.search(text) and not any(w in text for w in _DAY_COUNT_WORDS), label

    def test_the_cases_cover_every_undeterminable_reason(self):
        assert {r.reason for _, r in _undeterminable_cases()} == {REASON_FACT_MISSING, REASON_FACT_INVALID, REASON_DATA_DATE_IN_FUTURE,
                                                                  REASON_CALENDAR_UNAVAILABLE, REASON_CALENDAR_INCOMPLETE}

    def test_negative_control_the_l0_text_really_carries_the_range_for_the_same_inputs(self):
        """證明上面的斷言不空洞：同一組輸入下 L0 自己的說明確實含「落後 X～Y 個交易日」，是本檔把它拿掉的。"""
        for calendar in (None, cal(years=(2029,)), cal(unclassified=[WED])):
            v = assess_daily(MON, today=FRI, calendar=calendar, calendar_kind="twse")
            assert v.status is FreshnessStatus.UNDETERMINED
            assert _RANGE_RE.search(v.reason) and "落後" in v.reason and "個交易日" in v.reason

    def test_fresh_and_stale_still_carry_the_exact_day_count(self):
        fresh, stale = assess(MON, at(WED, 10)), assess(MON, at(FRI))
        assert "落後 2 個交易日" in fresh.policy_detail                 # 精確計數：fresh 保留
        assert "落後 4 個交易日" in stale.policy_detail                 # stale 保留
        partial = assess(MON, at(THU), None, use_cal=False)             # 區間法判出 fresh：仍照 L0 原文
        assert partial.status == STATUS_FRESH and "落後至多 3 個交易日" in partial.policy_detail


# ═════════════════════ 最後防線與結果物件的 calendar_basis 檢查（O-1318 建議②）═════════════════════
def _run_with_fake_policy(mod, status):
    """讓 `mod.assess_daily` 回傳指定狀態（L0 在有資料日時不會回 MISSING；這裡強制它回，驗最後防線）。"""
    real = mod.assess_daily
    mod.assess_daily = lambda *a, **k: FreshnessVerdict(status, None, "trading_day", None, "fake", FRI)
    try:
        return mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=cal())
    finally:
        mod.assess_daily = real


class TestLastDefences:
    def test_an_unexpected_policy_status_fails_loudly(self):
        with pytest.raises(ValueError, match="unexpected policy status"):
            _run_with_fake_policy(fr, FreshnessStatus.MISSING)

    def test_the_fake_policy_helper_restores_the_real_function(self):
        real = fr.assess_daily
        with pytest.raises(ValueError):
            _run_with_fake_policy(fr, FreshnessStatus.MISSING)
        assert fr.assess_daily is real

    @pytest.mark.parametrize("bad", ["", "PROVIDED", "unknown", None, 0])
    def test_an_unknown_calendar_basis_cannot_be_constructed(self, bad):
        with pytest.raises(ValueError, match="calendar_basis"):
            OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, evaluated_on=TUE, calendar_basis=bad)
        ok = OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, evaluated_on=TUE, calendar_basis=CALENDAR_PROVIDED)
        assert ok.calendar_basis == CALENDAR_PROVIDED


# ═════════════════════ 範圍守衛（不接 UI2、不連網、不取時鐘）═════════════════════
def _imports(rel: str) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(ast.parse((ROOT / rel).read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


class TestScope:
    def test_the_import_set_is_pinned(self):
        assert _imports(FRESH_REL) == {"__future__", "dataclasses", "datetime", "shared.freshness_policy", "shared.official_twse_cache_constants",
                                       "shared.trading_days", "src.services.official_twse_cache_fact_service"}

    def test_no_client_producer_parser_network_or_ui_tokens(self):
        text = (ROOT / FRESH_REL).read_text(encoding="utf-8")
        for t in ("twse_openapi_client", "twse_market_day", "fetch_endpoint", "OpenApiFetch", "TwseMarketDayResult", "result_from_fetch",
                  "pair_facts_and_ohlc", "parse_mi_5mins_hist", "MI_5MINS_HIST", "official_twse_cache_producer", "requests", "streamlit",
                  "session_state", "official_cache_store"):
            assert t not in text, t

    def test_no_clock_no_io_no_print(self):
        tree = ast.parse((ROOT / FRESH_REL).read_text(encoding="utf-8"))
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        attrs = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert not names & {"print", "open"}
        assert not attrs & {"now", "utcnow", "today", "read_text", "read_bytes", "write_text", "write_bytes", "get", "post", "request", "urlopen"}

    def test_no_threshold_or_date_literals_of_its_own(self):
        tree = ast.parse((ROOT / FRESH_REL).read_text(encoding="utf-8"))
        ints = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, int) and not isinstance(n.value, bool)}
        assert ints == set()                                         # 門檻只在 L0；本檔沒有自設的整數常數

    def test_not_wired_into_ui2_or_any_barrel(self):
        for base in ("src/ui2", "src/services/ui2", "src/ui", "src/ui_v2"):
            d = ROOT / base
            if d.is_dir():
                for p in d.rglob("*.py"):
                    assert "official_twse_freshness" not in p.read_text(encoding="utf-8", errors="replace"), p
        assert "official_twse_freshness" not in (ROOT / "app_ui2.py").read_text(encoding="utf-8")
        assert "official_twse_freshness" not in (ROOT / "src/services/__init__.py").read_text(encoding="utf-8")

    def test_no_workflow_or_script_mentions_it(self):
        for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
            assert "official_twse_freshness" not in wf.read_text(encoding="utf-8"), wf.name
        for p in (ROOT / "scripts").glob("*.py"):
            assert "official_twse_freshness" not in p.read_text(encoding="utf-8"), p.name


# ═════════════════════ 突變：拿掉防線，場景必須轉紅 ═════════════════════
def _s_calendar_used(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=cal(closed=[TUE, WED, THU]))
    return r.status == "fresh" and r.is_stale is False


def _s_undeterminable_stays_none(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=None)
    return r.status == "undeterminable" and r.is_stale is None


def _s_future_data(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(WED), now=at(TUE), calendar=cal())
    return r.status == "undeterminable" and r.reason == "data_date_in_future"


def _s_non_ok_fact(mod) -> bool:
    r = mod.assess_official_close_freshness(OfficialCloseFact(state=FACT_MISSING, reason="cache_missing"), now=at(TUE), calendar=cal())
    return r.status == "undeterminable" and r.is_stale is None and r.reason == "fact_missing"


def _s_taipei_day(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(WED), now=datetime(2030, 3, 5, 16, 0, tzinfo=timezone.utc), calendar=cal())
    return r.status == "fresh" and r.evaluated_on == WED


def _s_stale_detected(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=cal())
    return r.status == "stale" and r.is_stale is True


def _s_incomplete_calendar(mod) -> bool:
    r = mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=cal(years=(2029,)))
    return r.status == "undeterminable" and r.reason == "trading_calendar_incomplete"


def _s_naive_rejected(mod) -> bool:
    try:
        mod.assess_official_close_freshness(ok_fact(TUE), now=datetime(2030, 3, 5, 18, 0), calendar=cal())
    except ValueError:
        return True
    return False


def _s_no_range_detail(mod) -> bool:
    for calendar in (None, cal(years=(2029,)), cal(unclassified=[WED])):
        r = mod.assess_official_close_freshness(ok_fact(MON), now=at(FRI), calendar=calendar)
        if r.status != "undeterminable" or r.policy_detail is not None or _RANGE_RE.search(r.policy_detail or ""):
            return False
    return True


def _s_last_defence(mod) -> bool:
    try:
        _run_with_fake_policy(mod, FreshnessStatus.MISSING)
    except ValueError:
        return True
    return False


def _s_calendar_basis_checked(mod) -> bool:
    try:
        mod.OfficialCloseFreshness(status="fresh", is_stale=False, reason="within_lag_limit", evaluated_on=TUE, calendar_basis="bogus")
    except ValueError:
        return True
    return False


_SCENARIOS = {"calendar_used": _s_calendar_used, "undeterminable_none": _s_undeterminable_stays_none, "future": _s_future_data,
              "non_ok": _s_non_ok_fact, "taipei_day": _s_taipei_day, "stale": _s_stale_detected, "incomplete": _s_incomplete_calendar,
              "naive": _s_naive_rejected, "no_range_detail": _s_no_range_detail, "last_defence": _s_last_defence,
              "calendar_basis_checked": _s_calendar_basis_checked}


class TestFreshnessMutations:
    @pytest.mark.parametrize("scenario", sorted(_SCENARIOS))
    def test_the_real_module_passes_every_scenario(self, scenario):
        assert _SCENARIOS[scenario](fr) is True

    @pytest.mark.parametrize("label,scenario,old,new", [
        ("calendar_ignored", "calendar_used", "assess_daily(data_date, today=today, calendar=calendar, calendar_kind=\"twse\")",
         "assess_daily(data_date, today=today, calendar=None, calendar_kind=\"twse\")"),
        ("calendar_ignored_by_weekday_kind", "calendar_used", 'calendar=calendar, calendar_kind="twse")', 'calendar=calendar, calendar_kind="weekday")'),
        ("undeterminable_reported_as_fresh", "undeterminable_none",
         "        return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=reason, **common)\n",
         "        return OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, **common)\n"),
        ("undeterminable_defaults_to_false", "undeterminable_none", "STATUS_UNDETERMINABLE: None}", "STATUS_UNDETERMINABLE: False}"),
        ("undeterminable_reported_as_stale", "undeterminable_none",
         "        return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=reason, **common)\n",
         "        return OfficialCloseFreshness(status=STATUS_STALE, is_stale=True, reason=REASON_BEYOND_LIMIT, **common)\n"),
        ("future_data_not_checked", "future", "    if data_date > today:\n", "    if False:\n"),
        ("non_ok_fact_not_checked", "non_ok", "    if not fact.ok:\n", "    if False:\n"),
        ("non_ok_fact_reported_fresh", "non_ok",
         "return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=reason, evaluated_on=today,\n                                      calendar_basis=basis, fact_state=fact.state, fact_reason=fact.reason)",
         "return OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, evaluated_on=today,\n                                      calendar_basis=basis, fact_state=fact.state, fact_reason=fact.reason)"),
        ("utc_day_instead_of_taipei_day", "taipei_day", "now.astimezone(TAIPEI_TZ).date()", "now.date()"),
        ("stale_branch_dropped", "stale", "    if verdict.status is FreshnessStatus.STALE:\n", "    if False:\n"),
        ("incomplete_not_distinguished", "incomplete", "REASON_CALENDAR_UNAVAILABLE if calendar is None else REASON_CALENDAR_INCOMPLETE",
         "REASON_CALENDAR_UNAVAILABLE"),
        ("naive_now_accepted", "naive", " or now.tzinfo is None or now.utcoffset() is None", ""),
        ("undeterminable_policy_detail_leaks_the_range", "no_range_detail", 'common["policy_detail"] = None', "pass"),
        ("last_defence_removed", "last_defence", 'raise ValueError("unexpected policy status")',
         "return OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, **common)"),
        ("calendar_basis_check_removed", "calendar_basis_checked",
         '        if self.calendar_basis not in (CALENDAR_PROVIDED, CALENDAR_NONE):\n            raise ValueError("unknown calendar_basis")\n', ""),
    ])
    def test_removing_a_defence_turns_the_scenario_red(self, label, scenario, old, new):
        name = f"fresh_mutant_{label}"
        mod = load_mutant(FRESH_REL, old, new, name=name)
        try:
            try:
                ok = _SCENARIOS[scenario](mod)
            except Exception:                                  # 防線被拿掉後連場景本身都炸＝同樣是「紅」
                ok = False
            assert ok is False, label
        finally:
            drop_mutant(name)
