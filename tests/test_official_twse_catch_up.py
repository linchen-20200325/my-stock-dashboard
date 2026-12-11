"""tests/test_official_twse_catch_up.py — 官方 TWSE producer「補抓模式（catch_up，預設關）」。

背景（#1199 B1 唯讀核證）：排程 cron 為台北 17:23，但 GitHub 排程實測延遲 12～17h，執行落在台北次日清晨／週末；
producer 以「執行當下台北日」判斷、未過 17:00 即 `not_yet_published` ⇒ 永遠取不到數。
本批（本機、未接線）：producer／CLI 新增 `catch_up`（預設 False＝與修前逐位相同）。True 時：未過 17:00／週末的執行，
若「最近一個應已發布的平日 17:00」之後帳本尚無任何嘗試，仍補抓；其餘閘門（帳本損壞 fail closed、時鐘倒退、同台北日最多一次 GET、認領）全不變。
⚠️ 零真實網路；全部合成遠期日期（2030-03-xx；2030-03-04 週一）。
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

import pytest

import src.services.official_twse_cache_producer as p1
import src.services.official_twse_mi5mins_cache_producer as p2
from src.data.stock.official_cache_store import (
    LEDGER_FILENAME_FMTQIK, LedgerEntry, append_ledger, read_ledger,
)
from src.data.stock.twse_openapi_client import OpenApiFetch
LEDGER_FILENAME_MI5MINS = p2.LEDGER_FILENAME_MI5MINS
from tests._official_twse_testkit import (  # noqa: F401  (autouse fixtures)
    DEFAULT_BODY, block_network, drop_mutant, isolate_default_cache_dir, load_mutant,
)

TZ8 = timezone(timedelta(hours=8))
# 2030-03-04 週一、03-05 週二、03-06 週三、03-08 週五、03-09 週六、03-10 週日、03-11 週一
NOTICE = (p2.__file__ and __import__("pathlib").Path(__file__).resolve().parent.parent / "data_cache" / "official" / "NOTICE.md").read_text(encoding="utf-8")


def tp(day: int, hh: int, mm: int = 0) -> datetime:
    """台北 2030-03-<day> hh:mm（aware）。"""
    return datetime(2030, 3, day, hh, mm, tzinfo=TZ8)


class Fetch:
    def __init__(self):
        self.calls: list = []

    def __call__(self, endpoint_id):
        self.calls.append(endpoint_id)
        return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=DEFAULT_BODY, fetched_at=datetime(2030, 3, 5, 10, tzinfo=timezone.utc), error_code=None)


def _ok(_day):
    """測試用：視所有日子為已核營業日（休市／缺表情境另測）。"""
    return True


def _f1(tmp, now, f, **kw):
    if kw.get("catch_up"):
        kw.setdefault("business_day", _ok)
    return p1.run_fmtqik_cache_update(now=now, cache_dir=tmp, fetch=f, **kw)


def _f2(tmp, now, f, **kw):
    if kw.get("catch_up"):
        kw.setdefault("business_day", _ok)
    return p2.run_mi5mins_cache_update(now=now, cache_dir=tmp, fetch=f, notice_text=NOTICE, **kw)


def _seed(tmp, name, day_iso, at: datetime, outcome="ok"):
    append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=at.astimezone(timezone.utc).isoformat(), outcome=outcome), name, cache_dir=tmp)


RUNNERS = [("fmtqik", _f1, LEDGER_FILENAME_FMTQIK), ("mi5mins", _f2, LEDGER_FILENAME_MI5MINS)]


@pytest.fixture(params=RUNNERS, ids=[r[0] for r in RUNNERS])
def rn(request):
    return request.param


# ═══════ 預設關：與修前逐位相同 ═══════
class TestDefaultOffUnchanged:
    @pytest.mark.parametrize("now", [tp(5, 5, 27), tp(5, 16, 59), tp(9, 11), tp(10, 5), tp(11, 5)], ids=["tue0527", "tue1659", "sat", "sun", "mon0500"])
    def test_without_catch_up_still_not_yet_published_no_get_no_ledger(self, tmp_path, rn, now):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, now, f)
        assert r.status == "not_yet_published" and f.calls == []
        assert read_ledger(ledger, cache_dir=tmp_path).entries == ()


# ═══════ 補抓核心情境 ═══════
class TestCatchUp:
    def test_tuesday_morning_with_empty_ledger_catches_up_once(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True)
        assert r.status != "not_yet_published" and r.taipei_day == "2030-03-05" and len(f.calls) == 1
        assert len(read_ledger(ledger, cache_dir=tmp_path).entries) == 2          # in_flight ＋ 最終結果
        r2 = run(tmp_path, tp(5, 9, 0), f, catch_up=True)                          # 同一台北日再跑：已涵蓋→不 GET
        assert r2.status == "not_yet_published" and len(f.calls) == 1

    def test_already_covered_by_last_evenings_on_time_run(self, tmp_path, rn):
        _, run, ledger = rn
        _seed(tmp_path, ledger, "2030-03-04", tp(4, 17, 23))                       # 週一 17:23 準時取過
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True)                          # 週二清晨補抓模式：最近 17:00＝週一 17:00，已涵蓋
        assert r.status == "not_yet_published" and f.calls == []

    def test_previous_catch_up_does_not_cover_the_next_business_day(self, tmp_path, rn):
        _, run, ledger = rn
        _seed(tmp_path, ledger, "2030-03-05", tp(5, 5, 27))                        # 週二清晨補抓的是週一資料
        f = Fetch()
        r = run(tmp_path, tp(6, 5, 27), f, catch_up=True)                          # 週三清晨：最近 17:00＝週二 17:00，晚於上次嘗試 → 補抓週二
        assert r.status != "not_yet_published" and len(f.calls) == 1 and r.taipei_day == "2030-03-06"

    def test_weekend_run_catches_up_friday_once_then_is_covered(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        assert run(tmp_path, tp(9, 5, 27), f, catch_up=True).status != "not_yet_published"      # 週六清晨補抓週五
        assert len(f.calls) == 1
        assert run(tmp_path, tp(9, 11), f, catch_up=True).status == "not_yet_published"          # 週六再跑：已涵蓋
        assert run(tmp_path, tp(10, 5), f, catch_up=True).status == "not_yet_published"          # 週日：最近 17:00 仍是週五，已涵蓋
        assert run(tmp_path, tp(11, 5), f, catch_up=True).status == "not_yet_published"          # 週一清晨：同上
        assert len(f.calls) == 1

    def test_monday_morning_catches_up_a_missed_friday(self, tmp_path, rn):
        _, run, ledger = rn
        _seed(tmp_path, ledger, "2030-03-07", tp(7, 17, 23))                       # 週四準時取過；週五沒取到
        f = Fetch()
        r = run(tmp_path, tp(11, 5), f, catch_up=True)
        assert r.status != "not_yet_published" and len(f.calls) == 1

    def test_always_true_injected_judge_cannot_tell_holidays_apart(self, tmp_path, rn):
        """（歷史案例）以「恆為營業日」的注入判定跑補抓：平日國定假日無從區分，會取到前一營業日資料並如實存檔（資料日以官方列為準）。
        真實接線須注入已核營業日判定（休市→not_business_day，見 TestBusinessDayProof）。"""
        _, run, _ = rn
        f = Fetch()
        assert run(tmp_path, tp(6, 5, 0), f, catch_up=True).status != "not_yet_published" and len(f.calls) == 1

    def test_at_most_one_get_per_taipei_day_even_when_the_evening_run_is_on_time(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        run(tmp_path, tp(5, 5, 27), f, catch_up=True)                              # 清晨補抓＝當日唯一一次
        r = run(tmp_path, tp(5, 17, 23), f, catch_up=True)                         # 同日傍晚準時 run
        assert r.status == "already_attempted_today" and len(f.calls) == 1

    def test_on_time_run_path_unchanged_with_catch_up_flag(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 17, 23), f, catch_up=True)
        assert r.status != "not_yet_published" and len(f.calls) == 1

    def test_dry_run_with_catch_up_only_judges(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        called = []
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, dry_run=True, business_day=lambda d: called.append(d) or True)
        # dry-run 零網路：營業日證明（可能打休市表）一律不呼叫；本機無休市表→calendar_unverified（不 GET、不寫帳）
        assert r.status == "not_yet_published" and r.reason == "calendar_unverified" and called == []
        assert f.calls == [] and read_ledger(ledger, cache_dir=tmp_path).entries == ()


# ═══════ fail closed 不變 ═══════
class TestFailClosedUnchanged:
    def test_corrupt_ledger_does_not_fetch_in_catch_up(self, tmp_path, rn):
        _, run, ledger = rn
        (tmp_path / ledger).write_text("{not json", encoding="utf-8")
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True)
        assert r.status == "ledger_unreadable" and f.calls == []

    @pytest.mark.parametrize("bad_at", ["garbage", "2030-03-04T09:00:00"], ids=["unparsable", "naive"])
    def test_unparsable_or_naive_attempt_time_is_conservatively_covered(self, tmp_path, rn, bad_at):
        _, run, ledger = rn
        append_ledger(LedgerEntry(taipei_day="2030-03-03", attempted_at=bad_at, outcome="ok"), ledger, cache_dir=tmp_path)
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True)
        assert r.status == "not_yet_published" and f.calls == []

    def test_clock_regression_still_blocks(self, tmp_path, rn):
        _, run, ledger = rn
        append_ledger(LedgerEntry(taipei_day="2030-03-09", attempted_at=tp(9, 5).astimezone(timezone.utc).isoformat(), outcome="ok"), ledger, cache_dir=tmp_path)
        f = Fetch()
        r = run(tmp_path, tp(5, 18), f, catch_up=True)
        assert r.status == "clock_regressed" and f.calls == []

    def test_the_two_endpoints_use_their_own_ledgers(self, tmp_path):
        _seed(tmp_path, LEDGER_FILENAME_FMTQIK, "2030-03-04", tp(4, 17, 23))
        f = Fetch()
        assert _f2(tmp_path, tp(5, 5, 27), f, catch_up=True).status != "not_yet_published" and len(f.calls) == 1   # 11755 帳本空→補抓；11672 帳本不影響


# ═══════ 截止時點函式 ═══════
CUT_CASES = [
    (tp(5, 5, 0), tp(4, 17)), (tp(4, 5, 0), datetime(2030, 3, 1, 17, tzinfo=TZ8)),
    (tp(9, 12), tp(8, 17)), (tp(10, 23, 59), tp(8, 17)), (tp(8, 17), tp(8, 17)), (tp(8, 16, 59), tp(7, 17)),
    (tp(11, 17), tp(11, 17)), (tp(11, 16, 59), tp(8, 17)),
]


class TestCutoff:
    @pytest.mark.parametrize("now,want", CUT_CASES)
    @pytest.mark.parametrize("fn", [p1._latest_publish_cutoff, p2._latest_publish_cutoff], ids=["fmtqik", "mi5mins"])
    def test_latest_weekday_1700(self, fn, now, want):
        assert fn(now) == want

    def test_the_two_copies_agree_over_two_weeks(self):
        t = datetime(2030, 3, 1, 0, 0, tzinfo=TZ8)
        for i in range(14 * 24 * 2):
            now = t + timedelta(minutes=30 * i)
            assert p1._latest_publish_cutoff(now) == p2._latest_publish_cutoff(now), now


# ═══════ CLI ═══════
class TestCli:
    def _main(self):
        import importlib.util
        import pathlib
        spec = importlib.util.spec_from_file_location("_cli_catch_up", pathlib.Path(__file__).resolve().parent.parent / "scripts" / "update_official_twse_cache.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["_cli_catch_up"] = mod
        spec.loader.exec_module(mod)
        return mod

    def test_flag_is_passed_only_when_given(self):
        mod = self._main()
        seen: list = []

        class R:
            status, exit_code, wrote_cache, as_of, attempted = "not_yet_published", 0, False, None, False
            taipei_day, outcome, ledger_recorded, n_rows, prior_outcome, reason = "2030-03-05", None, False, None, None, None

        def strict(dry_run):                      # 無 catch_up 形參：未給旗標時呼叫形狀必須與修前相同
            seen.append(("strict", dry_run))
            return R()

        def tolerant(dry_run, catch_up=False):
            seen.append(("tolerant", dry_run, catch_up))
            return R()
        try:
            assert mod.main([], runner=strict) == 0
            assert mod.main(["--catch-up"], runner=tolerant) == 0
            assert mod.main(["--dry-run", "--catch-up"], runner=tolerant) == 0
        finally:
            sys.modules.pop("_cli_catch_up", None)
        assert seen == [("strict", False), ("tolerant", False, True), ("tolerant", True, True)]


# ═══════ 突變（拿掉防線測試必須轉紅）═══════
class TestMutations:
    REL = {"fmtqik": "src/services/official_twse_cache_producer.py", "mi5mins": "src/services/official_twse_mi5mins_cache_producer.py"}

    def _run_mut(self, key, old, new, tmp, now, f):
        mod = load_mutant(self.REL[key], old, new, name=f"mut_catchup_{key}")
        try:
            if key == "fmtqik":
                return mod.run_fmtqik_cache_update(now=now, cache_dir=tmp, fetch=f, catch_up=True, business_day=_ok)
            return mod.run_mi5mins_cache_update(now=now, cache_dir=tmp, fetch=f, notice_text=NOTICE, catch_up=True, business_day=_ok)
        finally:
            drop_mutant(f"mut_catchup_{key}")

    @pytest.mark.parametrize("key,ledger", [("fmtqik", LEDGER_FILENAME_FMTQIK), ("mi5mins", LEDGER_FILENAME_MI5MINS)])
    def test_dropping_the_covered_check_refetches_every_run(self, tmp_path, key, ledger):
        _seed(tmp_path, ledger, "2030-03-04", tp(4, 17, 23))
        f = Fetch()
        r = self._run_mut(key, "if at.tzinfo is None or at.utcoffset() is None or at >= cutoff:", "if False:", tmp_path, tp(5, 5, 27), f)
        assert r.status != "not_yet_published" and len(f.calls) == 1               # 突變＝已涵蓋仍重抓；真碼同情境必 not_yet_published（見 TestCatchUp）

    @pytest.mark.parametrize("key,ledger", [("fmtqik", LEDGER_FILENAME_FMTQIK), ("mi5mins", LEDGER_FILENAME_MI5MINS)])
    def test_strict_comparison_would_miss_the_boundary(self, tmp_path, key, ledger):
        _seed(tmp_path, ledger, "2030-03-04", tp(4, 17, 0))                          # 恰在 17:00:00
        f = Fetch()
        real = (_f1 if key == "fmtqik" else _f2)(tmp_path, tp(5, 5, 27), f, catch_up=True)
        assert real.status == "not_yet_published" and f.calls == []                  # 真碼：>= → 已涵蓋
        r = self._run_mut(key, "or at >= cutoff:", "or at > cutoff:", tmp_path, tp(5, 5, 27), f)
        assert r.status != "not_yet_published"                                       # 突變：> → 邊界被漏掉而重抓

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_dropping_the_catch_up_condition_changes_default_behaviour(self, tmp_path, key):
        """若 `catch_up` 條件被拿掉（永遠補抓）→ 預設（catch_up=False）也會在清晨 GET；真碼預設必不 GET。"""
        f = Fetch()
        mod = load_mutant(self.REL[key], "if not (catch_up and not _catch_up_covered(cache_dir, taipei)):", "if False:", name=f"mut_catchup2_{key}")
        try:
            r = (mod.run_fmtqik_cache_update(now=tp(5, 5, 27), cache_dir=tmp_path, fetch=f, business_day=_ok) if key == "fmtqik"
                 else mod.run_mi5mins_cache_update(now=tp(5, 5, 27), cache_dir=tmp_path, fetch=f, notice_text=NOTICE, business_day=_ok))
        finally:
            drop_mutant(f"mut_catchup2_{key}")
        assert r.status != "not_yet_published" and len(f.calls) == 1


# ═══════ 營業日證明（Q35 (i)：補抓目標日必須由已核營業日來源證明）═══════
class TestBusinessDayProof:
    def test_no_calendar_injected_means_no_get_with_visible_reason(self, tmp_path, rn):
        _k, run, _l = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=None)
        assert r.status == "not_yet_published" and r.reason == "calendar_unverified" and f.calls == [] and r.attempted is False

    def test_known_weekday_closure_is_not_fetched(self, tmp_path, rn):
        _k, run, _l = rn
        f = Fetch()
        seen = []

        def closed(day):
            seen.append(day)
            return False
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=closed)
        assert r.status == "not_yet_published" and r.reason == "not_business_day" and f.calls == []
        assert [d.isoformat() for d in seen] == ["2030-03-04"]                     # 目標日＝最近一個應已發布的平日（週一），不是執行日

    @pytest.mark.parametrize("bad", [lambda d: (_ for _ in ()).throw(RuntimeError("no table")), lambda d: None, lambda d: "yes", lambda d: 1])
    def test_calendar_gaps_or_garbage_fail_closed(self, tmp_path, rn, bad):
        _k, run, _l = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=bad)
        assert r.status == "not_yet_published" and r.reason == "calendar_unverified" and f.calls == []

    def test_proven_business_day_fetches_once_then_rerun_is_covered(self, tmp_path, rn):
        _k, run, _l = rn
        f = Fetch()
        assert run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=_ok).status != "not_yet_published"
        r2 = run(tmp_path, tp(5, 9, 0), f, catch_up=True, business_day=_ok)
        assert r2.status == "not_yet_published" and len(f.calls) == 1

    def test_ledger_already_succeeded_never_consults_or_fetches(self, tmp_path, rn):
        _k, run, ledger = rn
        _seed(tmp_path, ledger, "2030-03-04", tp(4, 17, 23))
        f = Fetch()
        called = []
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=lambda d: called.append(d) or True)
        assert r.status == "not_yet_published" and f.calls == [] and called == []

    def test_late_publication_same_day_default_path_unaffected(self, tmp_path, rn):
        _k, run, _l = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 17, 23), f, catch_up=True, business_day=None)       # 準時路徑不需營業曆
        assert r.status != "not_yet_published" and len(f.calls) == 1

    def test_weekend_target_is_friday_and_checked(self, tmp_path, rn):
        _k, run, _l = rn
        f = Fetch()
        seen = []
        run(tmp_path, tp(9, 5, 27), f, catch_up=True, business_day=lambda d: seen.append(d) or True)
        assert [d.isoformat() for d in seen] == ["2030-03-08"]

    def test_dropping_the_proof_would_fetch_on_closure(self, tmp_path):
        mod = load_mutant("src/services/official_twse_cache_producer.py", "if verdict is not None:", "if False:", name="mut_proof")
        try:
            f = Fetch()
            r = mod.run_fmtqik_cache_update(now=tp(5, 5, 27), cache_dir=tmp_path, fetch=f, catch_up=True, business_day=lambda d: False)
        finally:
            drop_mutant("mut_proof")
        assert r.status != "not_yet_published" and len(f.calls) == 1               # 突變：休市日也補抓；真碼見上方測試


class TestVerifiedBusinessDay:
    def _stub(self, monkeypatch, closed=(), trading=(), unclassified=(), years=(2030,), unavailable=False):
        from src.data.stock import twse_holiday_fetcher as hf

        class Cal:
            covered_years = frozenset(years)

            def dates_of(self, kind):
                return {"closed": set(closed), "trading": set(trading), "unclassified": set(unclassified)}[kind]

        def fake(*, taipei_year):
            if unavailable:
                raise hf.HolidayCalendarUnavailable("x")
            return Cal()
        monkeypatch.setattr(hf, "fetch_twse_holiday_calendar", fake)

    def test_trading_true_closed_false_everything_else_raises(self, monkeypatch):
        from datetime import date

        from src.services.trading_calendar_service import is_verified_business_day as ok
        self._stub(monkeypatch, closed={date(2030, 3, 6)})
        assert ok(date(2030, 3, 5)) is True
        assert ok(date(2030, 3, 6)) is False
        with pytest.raises(ValueError):
            ok(date(2031, 3, 5))                                                    # 表未涵蓋該年
        self._stub(monkeypatch, unclassified={date(2030, 3, 5)})
        with pytest.raises(ValueError):
            ok(date(2030, 3, 5))                                                    # 該列無法分類
        self._stub(monkeypatch, unavailable=True)
        with pytest.raises(Exception):
            ok(date(2030, 3, 5))                                                    # 表抓不到

    def test_end_to_end_with_producer_fail_closed(self, monkeypatch, tmp_path):
        from datetime import date

        from src.services.trading_calendar_service import is_verified_business_day as ok
        self._stub(monkeypatch, closed={date(2030, 3, 4)})
        f = Fetch()
        r = _f1(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=ok)
        assert r.reason == "not_business_day" and f.calls == []
        self._stub(monkeypatch, unavailable=True)
        r = _f1(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=ok)
        assert r.reason == "calendar_unverified" and f.calls == []
        self._stub(monkeypatch)
        assert _f1(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=ok).status != "not_yet_published" and len(f.calls) == 1


class TestCliSecondEndpoint:
    def test_flag_reaches_both_endpoints_and_is_absent_without_flag(self):
        mod = TestCli()._main()
        seen: list = []

        class R:
            status, exit_code, wrote_cache, as_of, attempted = "not_yet_published", 0, False, None, False
            taipei_day, outcome, ledger_recorded, n_rows, prior_outcome, reason = "2030-03-05", None, False, None, None, None

        def mk(name, tolerant):
            if tolerant:
                def fn(dry_run, catch_up=False):
                    seen.append((name, catch_up))
                    return R()
            else:
                def fn(dry_run):
                    seen.append((name, "absent"))
                    return R()
            return fn
        try:
            assert mod.main([], runner=mk("a", False), mi5mins_runner=mk("b", False)) == 0
            assert mod.main(["--catch-up"], runner=mk("a", True), mi5mins_runner=mk("b", True)) == 0
        finally:
            sys.modules.pop("_cli_catch_up", None)
        assert seen == [("a", "absent"), ("b", "absent"), ("a", True), ("b", True)]

    def test_dropping_kw_from_the_second_call_turns_red(self):
        import pathlib
        text = (pathlib.Path(__file__).resolve().parent.parent / "scripts" / "update_official_twse_cache.py").read_text(encoding="utf-8")
        assert "second = run_second(dry_run=args.dry_run, **_kw)" in text


class TestVerifiedBusinessDayYear:
    def test_cross_year_target_uses_target_year_not_execution_year(self, monkeypatch, tmp_path):
        from datetime import date

        from src.data.stock import twse_holiday_fetcher as hf
        from src.services.trading_calendar_service import is_verified_business_day as ok
        years = []

        class Cal:
            covered_years = frozenset({2030, 2031})

            def dates_of(self, kind):
                return set()

        def fake(*, taipei_year):
            years.append(taipei_year)
            return Cal()
        monkeypatch.setattr(hf, "fetch_twse_holiday_calendar", fake)
        f = Fetch()
        now = datetime(2031, 1, 1, 5, 0, tzinfo=TZ8)                                # 週三清晨：最近應發布＝2030-12-31（週二）17:00
        r = _f1(tmp_path, now, f, catch_up=True, business_day=ok)
        assert years == [2030] and r.status != "not_yet_published" and len(f.calls) == 1
