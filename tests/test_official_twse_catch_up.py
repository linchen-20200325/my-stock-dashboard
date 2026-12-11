"""tests/test_official_twse_catch_up.py — 官方 TWSE producer「補抓模式（catch_up，預設關）」（GPT Q36 版）。

背景（#1199 B1 唯讀核證）：排程 cron 為台北 17:23，但 GitHub 排程實測延遲 12～17h，執行落在台北次日清晨／週末；
producer 以「執行當下台北日」判斷、未過 17:00 即 `not_yet_published` ⇒ 永遠取不到數。
Q36 規則（預設關；CLI／workflow 皆未接線，真 GET＝0）：
- 每端點每執行台北日最多 1 次實際 GET（帳本閘門不變）；資料日另當「已取得」去重鍵（＝本端點快取中繼檔 `as_of` ≥ 目標日；失敗從不寫快取，故失敗不冒充已取得）。
- 營業日（含 17:00 前早晨）：不 GET、不補昨日、不記帳（`business_day_pending`），當日額度留給 17:00 後的正常發布。
- 非營業日（週末／休市，**已證**）才補「最近一個應發布營業日」；營業曆任一天無法證明／快取壞掉＝不猜、不取。
- 取回資料日仍早於目標＝揭露 `stale_data_day`（該次 GET 照算、不冒充、不靜默再發）；不擴成多日回補。
⚠️ 零真實網路；全部合成遠期日期（2030-03-xx；2030-03-04 週一）。回應資料日固定 2030-03-05（週二）。
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

import pytest

import src.services.official_twse_cache_producer as p1
import src.services.official_twse_mi5mins_cache_producer as p2
from src.data.stock.official_cache_store import (
    CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK, LedgerEntry, append_ledger, read_ledger,
)
from src.data.stock.twse_openapi_client import OpenApiFetch
LEDGER_FILENAME_MI5MINS = p2.LEDGER_FILENAME_MI5MINS
from tests.test_official_twse_mi5mins_producer import OHLC_BODY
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
        return OpenApiFetch(endpoint_id=endpoint_id, ok=True, body=DEFAULT_BODY if endpoint_id == "fmtqik" else OHLC_BODY, fetched_at=datetime(2030, 3, 5, 10, tzinfo=timezone.utc), error_code=None)




def cal(closed=()):
    """測試用營業曆：平日且不在 closed 內＝營業日；週末／closed＝休市。"""
    closed = set(closed)
    return lambda d: d.weekday() < 5 and d not in closed


D = lambda m, d: __import__("datetime").date(2030, m, d)  # noqa: E731


def _f1(tmp, now, f, **kw):
    return p1.run_fmtqik_cache_update(now=now, cache_dir=tmp, fetch=f, **kw)


def _f2(tmp, now, f, **kw):
    return p2.run_mi5mins_cache_update(now=now, cache_dir=tmp, fetch=f, notice_text=NOTICE, **kw)


def _seed(tmp, name, day_iso, at: datetime, outcome="ok"):
    append_ledger(LedgerEntry(taipei_day=day_iso, attempted_at=at.astimezone(timezone.utc).isoformat(), outcome=outcome), name, cache_dir=tmp)


CACHE2 = p2.CACHE_FILENAME_MI5MINS
RUNNERS = [("fmtqik", _f1, LEDGER_FILENAME_FMTQIK, CACHE_FILENAME_FMTQIK), ("mi5mins", _f2, LEDGER_FILENAME_MI5MINS, CACHE2)]


@pytest.fixture(params=RUNNERS, ids=[r[0] for r in RUNNERS])
def rn(request):
    return request.param[:3]


@pytest.fixture(params=RUNNERS, ids=[r[0] for r in RUNNERS])
def rn4(request):
    return request.param


def _empty_ledger(tmp, ledger):
    return read_ledger(ledger, cache_dir=tmp).entries == ()


# ═══════ 預設關：與修前逐位相同 ═══════
class TestDefaultOffUnchanged:
    @pytest.mark.parametrize("now", [tp(5, 5, 27), tp(5, 16, 59), tp(9, 11), tp(10, 5), tp(11, 5)], ids=["tue0527", "tue1659", "sat", "sun", "mon0500"])
    def test_without_catch_up_still_not_yet_published_no_get_no_ledger(self, tmp_path, rn, now):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, now, f, business_day=cal())                              # 即使注入營業曆，未開 catch_up 也完全不理
        assert r.status == "not_yet_published" and r.reason is None and f.calls == [] and _empty_ledger(tmp_path, ledger)

    def test_on_time_path_unchanged_with_and_without_flag(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 17, 23), f, catch_up=True)                         # 17:00 後走正常發布路徑，不看營業曆
        assert r.status == "updated" and len(f.calls) == 1


# ═══════ Q36：營業日早晨不 GET、不補昨日、不記帳 ═══════
class TestBusinessDayMorning:
    def test_business_day_0900_no_get_no_ledger_then_1723_gets_once(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, tp(6, 9, 0), f, catch_up=True, business_day=cal())
        assert r.status == "not_yet_published" and r.reason == "business_day_pending" and r.attempted is False
        assert f.calls == [] and _empty_ledger(tmp_path, ledger)
        r2 = run(tmp_path, tp(6, 17, 23), f, catch_up=True, business_day=cal())
        assert r2.status == "updated" and len(f.calls) == 1                        # 當日額度完整留給 17:23

    def test_morning_does_not_catch_up_yesterday_even_if_yesterday_is_missing(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        r = run(tmp_path, tp(5, 5, 27), f, catch_up=True, business_day=cal())      # 週二清晨，週一資料缺：仍不補（今日是營業日）
        assert r.reason == "business_day_pending" and f.calls == []


# ═══════ Q36：非營業日補抓（已證才補）═══════
class TestNonBusinessDayCatchUp:
    def test_holiday_weekday_catches_latest_business_day_once(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, tp(6, 5, 27), f, catch_up=True, business_day=cal({D(3, 6)}))   # 週三休市；目標＝週二 03-05；回應資料日 03-05
        assert r.status == "updated" and r.as_of == "2030-03-05" and r.reason is None and len(f.calls) == 1
        assert [e.taipei_day for e in read_ledger(ledger, cache_dir=tmp_path).entries] == ["2030-03-06", "2030-03-06"]   # in_flight＋結果（同一執行日）

    def test_weekend_saturday_targets_friday_and_old_response_is_disclosed_not_passed_off(self, tmp_path, rn4):
        _, run, ledger, _c = rn4
        f = Fetch()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())       # 週六；目標＝週五 03-08；回應資料日只到 03-05（舊）
        assert r.status == "updated" and r.as_of == "2030-03-05" and r.reason == "stale_data_day" and len(f.calls) == 1
        r2 = run(tmp_path, tp(9, 11, 0), f, catch_up=True, business_day=cal())     # 同執行日再跑：已取過一次（含舊值）→ 不靜默發第二次
        assert r2.status == "already_attempted_today" and len(f.calls) == 1
        r3 = run(tmp_path, tp(10, 5, 0), f, catch_up=True, business_day=cal())     # 隔日（週日）：舊值不算已取得 → 新執行日可再取 1 次
        assert r3.status == "updated" and r3.reason == "stale_data_day" and len(f.calls) == 2

    def test_monday_holiday_walks_back_over_weekend_to_friday(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        seen: list = []

        def spy(d):
            seen.append(d)
            return cal({D(3, 11)})(d)
        run(tmp_path, tp(11, 5, 0), f, catch_up=True, business_day=spy)
        assert [d.isoformat() for d in seen] == ["2030-03-11", "2030-03-10", "2030-03-09", "2030-03-08"] and len(f.calls) == 1

    def test_already_obtained_data_day_is_not_fetched_again(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        run(tmp_path, tp(6, 5, 27), f, catch_up=True, business_day=cal({D(3, 6), D(3, 7)}))     # 週三休市補到 03-05
        r = run(tmp_path, tp(7, 5, 27), f, catch_up=True, business_day=cal({D(3, 6), D(3, 7)}))  # 週四也休市：目標仍 03-05，已取得
        assert r.status == "not_yet_published" and r.reason == "already_obtained" and len(f.calls) == 1

    def test_morning_get_blocks_evening_get_and_discloses_why(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        run(tmp_path, tp(6, 5, 27), f, catch_up=True, business_day=cal({D(3, 6)}))             # 休市週三清晨已實際 GET
        r = run(tmp_path, tp(6, 17, 23), f, catch_up=True, business_day=cal({D(3, 6)}))        # 同台北日傍晚
        assert r.status == "already_attempted_today" and r.prior_outcome == "ok" and len(f.calls) == 1

    def test_the_two_endpoints_have_independent_obtained_state_and_ledgers(self, tmp_path):
        f = Fetch()
        assert _f1(tmp_path, tp(6, 5, 27), f, catch_up=True, business_day=cal({D(3, 6)})).status == "updated"
        r = _f2(tmp_path, tp(6, 5, 30), f, catch_up=True, business_day=cal({D(3, 6)}))
        assert r.status == "updated" and len(f.calls) == 2                         # 11755 自己的快取／帳本不受 11672 影響


# ═══════ Q36：營業曆／快取不可證 → 不猜、不取 ═══════
class TestUnverifiedNeverGuesses:
    def test_no_calendar_injected(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=None)
        assert r.status == "not_yet_published" and r.reason == "calendar_unverified" and f.calls == [] and _empty_ledger(tmp_path, ledger)

    @pytest.mark.parametrize("bad_day", [D(3, 9), D(3, 8)], ids=["today_unknown", "lookback_day_unknown"])
    def test_calendar_gap_on_today_or_lookback_day(self, tmp_path, rn, bad_day):
        _, run, _ = rn
        f = Fetch()

        def gap(d):
            if d == bad_day:
                raise RuntimeError("table missing")
            return cal()(d)
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=gap)
        assert r.reason == "calendar_unverified" and f.calls == []

    @pytest.mark.parametrize("junk", [lambda d: None, lambda d: "yes", lambda d: 1])
    def test_non_bool_verdict_is_unverified(self, tmp_path, rn, junk):
        _, run, _ = rn
        f = Fetch()
        assert run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=junk).reason == "calendar_unverified" and f.calls == []

    def test_no_business_day_within_lookback_is_unverified(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        assert run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=lambda d: False).reason == "calendar_unverified" and f.calls == []

    def test_dry_run_never_consults_the_calendar(self, tmp_path, rn):
        _, run, ledger = rn
        f = Fetch()
        called: list = []
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, dry_run=True, business_day=lambda d: called.append(d) or True)
        assert r.reason == "calendar_unverified" and called == [] and f.calls == [] and _empty_ledger(tmp_path, ledger)

    def test_corrupt_cache_is_not_guessed(self, tmp_path, rn4):
        _, run, _l, cache = rn4
        (tmp_path / cache).write_text("{not json", encoding="utf-8")
        f = Fetch()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())
        assert r.reason == "cache_unverified" and f.calls == []

    def test_unparsable_cache_as_of_is_not_guessed(self, tmp_path, rn4):
        _, run, _l, cache = rn4
        (tmp_path / cache).write_text(json.dumps({"as_of": "not-a-date"}), encoding="utf-8")
        f = Fetch()
        assert run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal()).reason == "cache_unverified" and f.calls == []


# ═══════ fail closed 不變（帳本／時鐘／並發）═══════
class TestFailClosedUnchanged:
    def test_corrupt_ledger_does_not_fetch(self, tmp_path, rn):
        _, run, ledger = rn
        (tmp_path / ledger).write_text("{not json", encoding="utf-8")
        f = Fetch()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())
        assert r.status == "ledger_unreadable" and f.calls == []

    def test_clock_regression_still_blocks(self, tmp_path, rn):
        _, run, ledger = rn
        append_ledger(LedgerEntry(taipei_day="2030-03-12", attempted_at=tp(12, 5).astimezone(timezone.utc).isoformat(), outcome="ok"), ledger, cache_dir=tmp_path)
        f = Fetch()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())
        assert r.status == "clock_regressed" and f.calls == []

    def test_failed_get_counts_once_and_is_not_obtained(self, tmp_path, rn):
        _, run, ledger = rn

        class Bad(Fetch):
            def __call__(self, endpoint_id):
                self.calls.append(endpoint_id)
                return OpenApiFetch(endpoint_id=endpoint_id, ok=False, body=None, fetched_at=datetime(2030, 3, 9, tzinfo=timezone.utc), error_code="transient")
        f = Bad()
        r = run(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())
        assert r.attempted is True and r.status != "updated" and len(f.calls) == 1
        r2 = run(tmp_path, tp(9, 9, 0), f, catch_up=True, business_day=cal())      # 同執行日：失敗也算一次、不靜默再發
        assert r2.status == "already_attempted_today" and len(f.calls) == 1
        r3 = run(tmp_path, tp(10, 5, 0), Fetch(), catch_up=True, business_day=cal())  # 隔日：失敗沒寫快取＝不算已取得 → 可再取
        assert r3.status == "updated"

    def test_claim_held_by_another_process_blocks(self, tmp_path):
        from src.data.stock.official_cache_store import claim_taipei_day
        assert claim_taipei_day("2030-03-09", cache_dir=tmp_path)
        f = Fetch()
        r = _f1(tmp_path, tp(9, 5, 0), f, catch_up=True, business_day=cal())
        assert r.status == "claimed_by_other" and f.calls == []

    def test_rerun_after_success_same_day(self, tmp_path, rn):
        _, run, _ = rn
        f = Fetch()
        run(tmp_path, tp(6, 5, 0), f, catch_up=True, business_day=cal({D(3, 6)}))
        r = run(tmp_path, tp(6, 5, 30), f, catch_up=True, business_day=cal({D(3, 6)}))
        assert r.status != "updated" and len(f.calls) == 1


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

    def _run(self, key, old, new, tmp, now, f, **kw):
        mod = load_mutant(self.REL[key], old, new, name=f"mut_cu_{key}")
        try:
            if key == "fmtqik":
                return mod.run_fmtqik_cache_update(now=now, cache_dir=tmp, fetch=f, catch_up=True, **kw)
            return mod.run_mi5mins_cache_update(now=now, cache_dir=tmp, fetch=f, notice_text=NOTICE, catch_up=True, **kw)
        finally:
            drop_mutant(f"mut_cu_{key}")

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_dropping_business_day_pending_check_would_get_in_the_morning(self, tmp_path, key):
        f = Fetch()
        self._run(key, "    if ok_today:\n        return REASON_BUSINESS_DAY_PENDING, None", "    if False:\n        return REASON_BUSINESS_DAY_PENDING, None",
                      tmp_path, tp(6, 9, 0), f, business_day=cal())
        assert len(f.calls) == 1                                                       # 突變：營業日早晨照樣往下走去 GET；真碼 0 次（見 TestBusinessDayMorning）

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_dropping_obtained_check_refetches(self, tmp_path, key):
        (_f1 if key == "fmtqik" else _f2)(tmp_path, tp(6, 5, 27), Fetch(), catch_up=True, business_day=cal({D(3, 6), D(3, 7)}))
        f = Fetch()
        r = self._run(key, "        if have >= target:", "        if False:", tmp_path, tp(7, 5, 27), f, business_day=cal({D(3, 6), D(3, 7)}))
        assert r.status == "updated" and len(f.calls) == 1                           # 突變：已取得仍重取；真碼見 test_already_obtained

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_truthy_instead_of_strict_bool_would_accept_junk(self, tmp_path, key):
        f = Fetch()
        r = self._run(key, "return ok if isinstance(ok, bool) else None", "return bool(ok)", tmp_path, tp(9, 5, 0), f, business_day=lambda d: 1)
        assert r.reason == "business_day_pending"                                     # 突變：1 被當 True（週六被誤證為營業日）；真碼＝calendar_unverified

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_dropping_stale_disclosure(self, tmp_path, key):
        f = Fetch()
        r = self._run(key, "REASON_STALE_DATA_DAY if catch_target is not None and as_of_iso < catch_target else None", "None", tmp_path, tp(9, 5, 0), f, business_day=cal())
        assert r.status == "updated" and r.reason is None                            # 突變：舊值不揭露；真碼必為 stale_data_day

    @pytest.mark.parametrize("key", ["fmtqik", "mi5mins"])
    def test_dropping_the_catch_up_condition_changes_default_behaviour(self, tmp_path, key):
        f = Fetch()
        mod = load_mutant(self.REL[key], "        if not catch_up:\n", "        if False:\n", name=f"mut_cu2_{key}")
        try:
            r = (mod.run_fmtqik_cache_update(now=tp(9, 5, 0), cache_dir=tmp_path, fetch=f, business_day=cal()) if key == "fmtqik"
                 else mod.run_mi5mins_cache_update(now=tp(9, 5, 0), cache_dir=tmp_path, fetch=f, notice_text=NOTICE, business_day=cal()))
        finally:
            drop_mutant(f"mut_cu2_{key}")
        assert r.status != "not_yet_published" or r.reason is not None               # 突變：預設也走補抓判定；真碼預設 reason 恆 None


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
        self._stub(monkeypatch, closed={date(2030, 3, 6), date(2030, 3, 5)})        # 今日（週三）與週二休市 → 目標＝週一 03-04；回應資料日 03-05 ≥ 目標
        f = Fetch()
        r = _f1(tmp_path, tp(6, 5, 27), f, catch_up=True, business_day=ok)
        assert r.status == "updated" and len(f.calls) == 1 and r.reason is None
        self._stub(monkeypatch, unavailable=True)
        r = _f1(tmp_path, tp(10, 5, 27), f, catch_up=True, business_day=ok)
        assert r.reason == "calendar_unverified" and len(f.calls) == 1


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
    def test_cross_year_today_and_target_years_both_queried(self, monkeypatch, tmp_path):
        from datetime import date

        from src.data.stock import twse_holiday_fetcher as hf
        from src.services.trading_calendar_service import is_verified_business_day as ok
        years = []

        class Cal:
            covered_years = frozenset({2030, 2031})

            def dates_of(self, kind):
                return {date(2031, 1, 1)} if kind == "closed" else set()

        def fake(*, taipei_year):
            years.append(taipei_year)
            return Cal()
        monkeypatch.setattr(hf, "fetch_twse_holiday_calendar", fake)
        f = Fetch()
        now = datetime(2031, 1, 1, 5, 0, tzinfo=TZ8)                                # 元旦休市：今日已證非營業日；目標＝2030-12-31（週二）
        r = _f1(tmp_path, now, f, catch_up=True, business_day=ok)
        assert 2031 in years and 2030 in years and r.status == "updated" and len(f.calls) == 1
