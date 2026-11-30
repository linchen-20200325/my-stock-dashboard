"""`src/services/twse_daily_table_cache.TwseDailyTableCache` 的離線測試（R23.85）。

全離線：假 fetch＋假時鐘（`now` 一律注入）；不碰網路、不碰檔案、不用真時鐘。
"""
from __future__ import annotations

import ast
import collections
import dataclasses
import inspect
import threading
from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.services.twse_daily_table_cache as tc
from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ttls import TTL_1DAY, TTL_30MIN

ROOT = Path(__file__).resolve().parent.parent
MOD_PATH = ROOT / "src" / "services" / "twse_daily_table_cache.py"
T0 = datetime(2026, 7, 1, 2, 0, tzinfo=timezone.utc)
ASOF = date(2026, 6, 30)
SECRET = "ZZSECRETMARKZZ"


def _table(n: int = 3):
    rows = {"0050": ("0050", "130"), "2330": ("2330", "900"), "00631L": ("00631L", "20")}
    for i in range(n - len(rows)):
        rows[f"9{i:03d}"] = (f"9{i:03d}", "1")
    return (dict(list(rows.items())[:n]) if n < 3 else rows), ASOF


_DEFAULT = object()


class Fetch:
    """假 fetch：計次、可指定回傳或例外。"""

    def __init__(self, result=_DEFAULT, exc: BaseException | None = None):
        self.result = _table() if result is _DEFAULT else result
        self.exc = exc
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.exc is not None:
            raise self.exc
        return self.result


def _at(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


def _stored(cache=None, at=T0):
    cache = cache or tc.TwseDailyTableCache()
    f = Fetch()
    assert cache.fetch_and_store(f, at).status == tc.FETCH_STORED
    return cache, f


# ═══ peek：只讀 ═════════════════════════════════════════════════════════
class TestPeek:
    def test_empty(self):
        r = tc.TwseDailyTableCache().peek(T0)
        assert (r.status, r.table) == (tc.PEEK_EMPTY, None)

    def test_hit_returns_the_table(self):
        c, _ = _stored()
        r = c.peek(_at(60))
        assert r.status == tc.PEEK_HIT and r.table is not None
        assert r.table.as_of == ASOF and r.table.fetched_at == T0 and set(r.table.rows) == {"0050", "2330", "00631L"}

    def test_ttl_boundaries(self):
        c, _ = _stored()
        assert c.peek(_at(TTL_30MIN - 1)).status == tc.PEEK_HIT
        assert c.peek(_at(TTL_30MIN)).status == tc.PEEK_EXPIRED
        assert c.peek(_at(TTL_30MIN + 1)).status == tc.PEEK_EXPIRED

    def test_expired_returns_no_data(self):
        c, _ = _stored()
        r = c.peek(_at(TTL_30MIN + 5))
        assert (r.status, r.table) == (tc.PEEK_EXPIRED, None)

    def test_ttl_is_ttl_30min_and_never_one_day(self):
        assert tc.TABLE_TTL_S == TTL_30MIN == 1800 and tc.TABLE_TTL_S != TTL_1DAY
        c, _ = _stored()
        assert c.peek(_at(TTL_30MIN + 60)).status == tc.PEEK_EXPIRED       # 隔 30 分就不再服務（不是整天）

    def test_clock_going_backwards_is_not_fresh(self):
        c, _ = _stored(at=_at(1000))
        assert c.peek(T0).status == tc.PEEK_EXPIRED

    def test_peek_never_fetches_and_never_changes_state(self):
        c, f = _stored()
        before = (c._slot, c._last_attempt, c._in_flight)
        for s in (0, 10, TTL_30MIN - 1, TTL_30MIN, 99999):
            c.peek(_at(s))
        assert f.calls == 1 and (c._slot, c._last_attempt, c._in_flight) == before

    def test_rerun_means_zero_network(self):
        c, f = _stored()
        for _ in range(50):
            assert c.peek(_at(30)).status == tc.PEEK_HIT
        assert f.calls == 1

    def test_expired_is_not_auto_refetched(self):
        c, f = _stored()
        for _ in range(10):
            assert c.peek(_at(TTL_30MIN + 100)).status == tc.PEEK_EXPIRED
        assert f.calls == 1

    def test_peek_signature_has_no_fetch_and_no_symbol(self):
        assert list(inspect.signature(tc.TwseDailyTableCache.peek).parameters) == ["self", "now"]

    @pytest.mark.parametrize("bad", [datetime(2026, 7, 1), "2026-07-01", None, 1700000000, T0.date()])
    def test_peek_requires_an_aware_now(self, bad):
        with pytest.raises(TypeError) as ei:
            tc.TwseDailyTableCache().peek(bad)                             # type: ignore[arg-type]
        assert str(ei.value) == tc.MSG_NOW_TYPE

    def test_fetched_at_is_not_rewritten_by_hits(self):
        c, _ = _stored()
        a = c.peek(_at(10)).table
        b = c.peek(_at(900)).table
        assert a.fetched_at == b.fetched_at == T0 and a is b


# ═══ fetch_and_store：成功才存 ═══════════════════════════════════════════════
class TestStore:
    def test_success_stores_and_reports_stored(self):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch(), T0)
        assert (o.status, o.code) == (tc.FETCH_STORED, None)

    def test_fetched_at_is_the_injected_now_in_utc_and_aware(self):
        tpe = timezone(timedelta(hours=8))
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(), datetime(2026, 7, 1, 10, 0, tzinfo=tpe))
        t = c.peek(datetime(2026, 7, 1, 10, 1, tzinfo=tpe)).table
        assert t.fetched_at == T0 and t.fetched_at.utcoffset() == timedelta(0)

    def test_same_table_serves_any_symbol(self):
        c, _ = _stored()
        rows = c.peek(_at(1)).table.rows
        assert rows["0050"] == ("0050", "130") and rows["2330"] == ("2330", "900") and rows["00631L"][0] == "00631L"
        assert "9999" not in rows

    def test_rows_are_immutable(self):
        c, _ = _stored()
        t = c.peek(_at(1)).table
        with pytest.raises(TypeError):
            t.rows["0050"] = ("x",)                                        # type: ignore[index]
        with pytest.raises(TypeError):
            del t.rows["0050"]                                             # type: ignore[attr-defined]
        with pytest.raises(dataclasses.FrozenInstanceError):
            t.as_of = date(2020, 1, 1)                                     # type: ignore[misc]

    def test_source_dict_mutation_after_store_does_not_leak_in(self):
        rows, as_of = _table()
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch((rows, as_of)), T0)
        rows["0050"] = ("hacked",)
        rows["EVIL"] = ("x",)
        t = c.peek(_at(1)).table
        assert t.rows["0050"] == ("0050", "130") and "EVIL" not in t.rows

    def test_as_of_is_kept_verbatim(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(({"0050": ("a",)}, date(2026, 6, 26))), T0)
        assert c.peek(_at(1)).table.as_of == date(2026, 6, 26)

    def test_single_slot_new_table_replaces_old(self):
        c, _ = _stored()
        c.fetch_and_store(Fetch(({"2317": ("n",)}, date(2026, 7, 1))), _at(tc.COOLDOWN_S + 1))
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert set(t.rows) == {"2317"} and t.as_of == date(2026, 7, 1) and t.fetched_at == _at(tc.COOLDOWN_S + 1)

    def test_store_has_no_personal_inputs(self):
        for fn in (tc.TwseDailyTableCache.peek, tc.TwseDailyTableCache.fetch_and_store):
            assert not {"symbol", "code", "session", "user", "token"} & set(inspect.signature(fn).parameters)
        assert not {f.name for f in dataclasses.fields(tc.StoredTable)} & {"symbol", "vm", "session", "token", "query"}


# ═══ 失敗不入存放 ═══════════════════════════════════════════════════════════
BAD_RESULTS = [
    ("not_tuple", ["x"], tc.CODE_TABLE_INVALID), ("wrong_len", ({"a": ("x",)},), tc.CODE_TABLE_INVALID),
    ("none", None, tc.CODE_TABLE_INVALID),
    ("as_of_missing", ({"0050": ("a",)}, None), tc.CODE_AS_OF_MISSING),
    ("as_of_str", ({"0050": ("a",)}, "2026-06-30"), tc.CODE_AS_OF_INVALID),
    ("as_of_datetime", ({"0050": ("a",)}, datetime(2026, 6, 30)), tc.CODE_AS_OF_INVALID),
    ("rows_not_mapping", ([("0050", ("a",))], ASOF), tc.CODE_ROWS_INVALID),
    ("rows_empty", ({}, ASOF), tc.CODE_ROWS_EMPTY),
    ("mutable_value_list", ({"0050": ["a"]}, ASOF), tc.CODE_ROWS_INVALID),
    ("mutable_value_dict", ({"0050": {"a": 1}}, ASOF), tc.CODE_ROWS_INVALID),
    ("nested_mutable", ({"0050": ("a", ["b"])}, ASOF), tc.CODE_ROWS_INVALID),
    ("object_value", ({"0050": object()}, ASOF), tc.CODE_ROWS_INVALID),
    ("non_str_key", ({50: ("a",)}, ASOF), tc.CODE_ROWS_INVALID),
    ("empty_key", ({"": ("a",)}, ASOF), tc.CODE_ROWS_INVALID),
]


class TestFailuresAreNeverStored:
    @pytest.mark.parametrize("label,result,code", BAD_RESULTS, ids=[b[0] for b in BAD_RESULTS])
    def test_invalid_payload_is_rejected_with_a_fixed_code(self, label, result, code):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch(result), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, code)
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY

    @pytest.mark.parametrize("label,result,code", BAD_RESULTS, ids=[b[0] for b in BAD_RESULTS])
    def test_invalid_payload_does_not_overwrite_an_unexpired_entry(self, label, result, code):
        c, _ = _stored()
        o = c.fetch_and_store(Fetch(result), _at(tc.COOLDOWN_S + 1))
        assert o.status == tc.FETCH_FAILED
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0 and "0050" in t.rows

    def test_fetch_exception_is_a_fixed_code_without_the_message(self):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch(exc=RuntimeError(SECRET + " https://x/?token=abc /tmp/p")), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_FETCH_FAILED) and SECRET not in repr(o)
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY

    def test_too_many_rows_is_rejected(self):
        c = tc.TwseDailyTableCache(max_rows=3)
        o = c.fetch_and_store(Fetch(({f"{i:04d}": ("x",) for i in range(4)}, ASOF)), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TOO_MANY_ROWS) and c.peek(_at(1)).status == tc.PEEK_EMPTY
        c2 = tc.TwseDailyTableCache(max_rows=3)
        assert c2.fetch_and_store(Fetch(({f"{i:04d}": ("x",) for i in range(3)}, ASOF)), T0).status == tc.FETCH_STORED

    def test_capacity_constants_are_named_and_positive(self):
        assert tc.MAX_TABLE_ROWS >= 2000 and tc.TABLE_TTL_S > 0 and tc.COOLDOWN_S > 0

    def test_refresh_failure_keeps_the_old_entry_and_its_original_fetched_at(self):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        assert c.fetch_and_store(Fetch(exc=ValueError("x")), t1).status == tc.FETCH_FAILED
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0                       # 不因失敗而被改寫為較新

    def test_failure_never_fakes_freshness(self):
        c, _ = _stored()
        c.fetch_and_store(Fetch(exc=ValueError("x")), _at(TTL_30MIN - 10))     # 在 TTL 邊緣失敗
        assert c.peek(_at(TTL_30MIN + 1)).status == tc.PEEK_EXPIRED       # 以原 fetched_at 算，過期就是過期

    def test_failure_on_empty_store_stays_empty(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(exc=ValueError("x")), T0)
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY


# ═══ 冷卻 ═══════════════════════════════════════════════════════════════
class TestCooldown:
    def test_cooldown_constant_is_the_shared_ssot_not_an_inline_number(self):
        assert tc.COOLDOWN_S == FAIL_COOLDOWN_SEC
        src = _code_only()
        assert "FAIL_COOLDOWN_SEC" in src and "180" not in src

    def test_after_failure_no_upstream_call_within_cooldown(self):
        c = tc.TwseDailyTableCache()
        bad = Fetch(exc=ValueError("x"))
        assert c.fetch_and_store(bad, T0).status == tc.FETCH_FAILED
        again = Fetch()
        for s in (0, 1, tc.COOLDOWN_S - 1):
            assert c.fetch_and_store(again, _at(s)).status == tc.FETCH_COOLDOWN
        assert again.calls == 0 and bad.calls == 1

    def test_after_cooldown_the_upstream_is_tried_again(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(exc=ValueError("x")), T0)
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S)).status == tc.FETCH_STORED and f.calls == 1

    def test_cooldown_is_global_after_a_success_too(self):
        c, f = _stored()
        g = Fetch()
        assert c.fetch_and_store(g, _at(5)).status == tc.FETCH_COOLDOWN and g.calls == 0
        assert c.fetch_and_store(g, _at(tc.COOLDOWN_S + 1)).status == tc.FETCH_STORED and g.calls == 1

    def test_cooldown_does_not_depend_on_which_fetch_callable(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(exc=ValueError("x")), T0)
        assert c.fetch_and_store(Fetch(), _at(1)).status == tc.FETCH_COOLDOWN
        assert c.fetch_and_store(lambda: _table(), _at(2)).status == tc.FETCH_COOLDOWN

    def test_clock_going_backwards_stays_in_cooldown(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(exc=ValueError("x")), _at(1000))
        f = Fetch()
        assert c.fetch_and_store(f, T0).status == tc.FETCH_COOLDOWN and f.calls == 0

    def test_cooldown_does_not_block_peek(self):
        c, _ = _stored()
        c.fetch_and_store(Fetch(), _at(1))                                 # COOLDOWN
        assert c.peek(_at(2)).status == tc.PEEK_HIT

    def test_cooldown_and_fetched_at_use_the_submit_start_now_not_a_later_clock(self):
        """fetch 進行中假時鐘推進很久：冷卻與 fetched_at 仍以 submit 起始的 now 計（不被 fetch 耗時延後）。"""
        clock = {"t": T0}

        def slow_fetch():
            clock["t"] = _at(1000)                                     # fetch 期間時鐘大幅前進
            return _table()

        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(slow_fetch, T0).status == tc.FETCH_STORED
        assert c._last_attempt == T0 and c.peek(_at(1)).table.fetched_at == T0
        assert c.fetch_and_store(Fetch(), _at(tc.COOLDOWN_S - 1)).status == tc.FETCH_COOLDOWN
        assert c.fetch_and_store(Fetch(), _at(tc.COOLDOWN_S)).status == tc.FETCH_STORED

# ═══ 單飛 ═══════════════════════════════════════════════════════════════
class TestSingleFlight:
    def test_second_caller_gets_in_progress_and_does_not_fetch(self):
        c = tc.TwseDailyTableCache()
        started, release = threading.Event(), threading.Event()
        out = {}

        def slow():
            started.set()
            assert release.wait(5)
            return _table()

        th = threading.Thread(target=lambda: out.setdefault("a", c.fetch_and_store(slow, T0)))
        th.start()
        assert started.wait(5)
        other = Fetch()
        o = c.fetch_and_store(other, _at(1))
        assert o.status == tc.FETCH_IN_PROGRESS and other.calls == 0
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY                       # 進行中不影響 peek
        release.set()
        th.join(5)
        assert out["a"].status == tc.FETCH_STORED and c.peek(_at(2)).status == tc.PEEK_HIT

    def test_many_threads_exactly_one_fetch(self):
        c = tc.TwseDailyTableCache()
        gate = threading.Event()
        calls = []

        def slow():
            calls.append(1)
            gate.wait(5)
            return _table()

        results = []
        lock = threading.Lock()

        def run():
            r = c.fetch_and_store(slow, T0)
            with lock:
                results.append(r.status)

        ths = [threading.Thread(target=run) for _ in range(8)]
        for t in ths:
            t.start()
        while len(results) < 7 and len(calls) < 2:
            if len(results) >= 7:
                break
            threading.Event().wait(0.01)
        gate.set()
        for t in ths:
            t.join(5)
        assert len(calls) == 1 and sorted(results).count(tc.FETCH_STORED) == 1
        assert set(results) <= {tc.FETCH_STORED, tc.FETCH_IN_PROGRESS, tc.FETCH_COOLDOWN}

    def test_in_flight_flag_is_cleared_after_fetch_exception(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(Fetch(exc=ValueError("x")), T0).status == tc.FETCH_FAILED
        assert c._in_flight is False
        assert c.fetch_and_store(Fetch(), _at(tc.COOLDOWN_S + 1)).status == tc.FETCH_STORED

    def test_keyboard_interrupt_from_fetch_propagates_and_clears_state(self):
        """中斷不得被吞成 FAILED（拔掉 except Exception→BaseException 必須轉紅）；旗標已清、冷卻已啟動。"""
        c = tc.TwseDailyTableCache()
        with pytest.raises(KeyboardInterrupt):
            c.fetch_and_store(Fetch(exc=KeyboardInterrupt()), T0)
        assert c._in_flight is False and c._last_attempt == T0
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S - 1)).status == tc.FETCH_COOLDOWN and f.calls == 0
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S)).status == tc.FETCH_STORED

    def test_keyboard_interrupt_during_validation_propagates_and_clears_state(self):
        c = tc.TwseDailyTableCache()
        with pytest.raises(KeyboardInterrupt):
            c.fetch_and_store(Fetch((_HostileMapping(mode="iter", exc=KeyboardInterrupt()), ASOF)), T0)
        assert c._in_flight is False and c._last_attempt == T0 and c.peek(_at(1)).status == tc.PEEK_EMPTY

    def test_in_flight_flag_is_cleared_after_invalid_payload(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(({}, ASOF)), T0)
        assert c._in_flight is False


# ═══ 型別與建構 ═══════════════════════════════════════════════════════════
class TestTypes:
    @pytest.mark.parametrize("bad", [datetime(2026, 7, 1), "x", None, 5])
    def test_fetch_and_store_requires_aware_now(self, bad):
        with pytest.raises(TypeError) as ei:
            tc.TwseDailyTableCache().fetch_and_store(Fetch(), bad)             # type: ignore[arg-type]
        assert str(ei.value) == tc.MSG_NOW_TYPE

    @pytest.mark.parametrize("bad", [None, "x", 5, [], object()])
    def test_fetch_must_be_callable(self, bad):
        with pytest.raises(TypeError) as ei:
            tc.TwseDailyTableCache().fetch_and_store(bad, T0)                  # type: ignore[arg-type]
        assert str(ei.value) == tc.MSG_FETCH_TYPE

    def test_a_type_error_does_not_start_a_cooldown_or_in_flight(self):
        c = tc.TwseDailyTableCache()
        with pytest.raises(TypeError):
            c.fetch_and_store(None, T0)                                        # type: ignore[arg-type]
        assert c._last_attempt is None and c._in_flight is False

    @pytest.mark.parametrize("kw", [{"ttl_s": 0}, {"ttl_s": -1}, {"cooldown_s": 0}, {"max_rows": 0}, {"ttl_s": True}, {"max_rows": "5"}])
    def test_constructor_validation(self, kw):
        with pytest.raises(ValueError):
            tc.TwseDailyTableCache(**kw)


# ═══ 惡意／說謊的 Mapping（MF-1／MF-2）═════════════════════════════════════
class _HostileMapping(Mapping):
    """可指定在 __iter__／__len__／items／__getitem__ 擲例外，或 __len__ 說謊／無限迭代的假表。"""

    def __init__(self, mode="ok", exc: BaseException | None = None, lie_len=None, n=3):
        self.mode, self.exc, self.lie_len, self.n = mode, exc, lie_len, n
        self.yielded = 0

    def _boom(self):
        raise self.exc if self.exc is not None else RuntimeError(SECRET + " https://x?token=abc")

    def __iter__(self):
        if self.mode == "iter":
            self._boom()
        i = 0
        while self.mode == "endless" or i < self.n:
            self.yielded += 1
            yield f"{i:05d}"
            i += 1

    def __len__(self):
        if self.mode == "len":
            self._boom()
        return self.lie_len if self.lie_len is not None else self.n

    def __getitem__(self, k):
        if self.mode == "getitem":
            self._boom()
        return ("x",)

    def items(self):
        if self.mode == "items":
            self._boom()
        return super().items()


class TestHostileMapping:
    @pytest.mark.parametrize("mode", ["iter", "items", "getitem"])
    def test_validation_exceptions_become_a_fixed_code_without_the_original_text(self, mode):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch((_HostileMapping(mode=mode), ASOF)), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TABLE_INVALID)
        assert SECRET not in repr(o) and "http" not in repr(o) and "token" not in repr(o)
        assert c._in_flight is False and c._last_attempt == t1             # 冷卻狀態一致（上游已被打過）
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0 and "0050" in t.rows   # 舊項未被覆蓋
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S + 3)).status == tc.FETCH_COOLDOWN and f.calls == 0

    @pytest.mark.parametrize("mode", ["iter", "items", "getitem"])
    def test_validation_exceptions_on_an_empty_store_store_nothing(self, mode):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch((_HostileMapping(mode=mode), ASOF)), T0)
        assert o.status == tc.FETCH_FAILED and SECRET not in repr(o)
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY

    def test_lying_len_cannot_bypass_the_row_cap(self):
        c = tc.TwseDailyTableCache(max_rows=10)
        m = _HostileMapping(n=50_000, lie_len=1)
        o = c.fetch_and_store(Fetch((m, ASOF)), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TOO_MANY_ROWS)
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY
        assert m.yielded <= 11                                             # 超過上限即中止，不把 5 萬列全迭代完

    def test_endless_iteration_is_aborted_at_the_cap(self):
        c = tc.TwseDailyTableCache(max_rows=10)
        m = _HostileMapping(mode="endless", lie_len=3)
        o = c.fetch_and_store(Fetch((m, ASOF)), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TOO_MANY_ROWS) and m.yielded <= 11

    def test_len_of_the_mapping_is_never_consulted(self):
        """不再依賴 len(rows)：__len__ 擲例外或說謊的 Mapping，只要迭代結果合法就以迭代結果為準。"""
        for kw in ({"mode": "len"}, {"n": 3, "lie_len": 1}, {"n": 3, "lie_len": 99999}):
            c = tc.TwseDailyTableCache()
            o = c.fetch_and_store(Fetch((_HostileMapping(**kw), ASOF)), T0)
            assert o.status == tc.FETCH_STORED, kw
            assert set(c.peek(_at(1)).table.rows) == {"00000", "00001", "00002"}

    def test_lying_len_hiding_an_empty_iteration_is_rows_empty(self):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch((_HostileMapping(n=0, lie_len=5), ASOF)), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_EMPTY)

    def test_an_honest_custom_mapping_is_stored(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(Fetch((_HostileMapping(n=3), ASOF)), T0).status == tc.FETCH_STORED
        assert set(c.peek(_at(1)).table.rows) == {"00000", "00001", "00002"}


# ═══ SF-1：只認精確型別（子類容器無限迭代）／SF-3：自洽重複鍵 ═══════════════════
N_LIMIT = 1000


class _Trap:
    """子類容器的 __iter__ 計數；數到 N_LIMIT 就擲 AssertionError 模擬『無限迭代』（測試不真卡死）。"""
    calls = 0

    @classmethod
    def reset(cls):
        cls.calls = 0

    def _spin(self):
        type(self).calls += 1
        for i in range(N_LIMIT):
            yield i
        raise AssertionError("simulated endless iteration reached N")


class _TupleSub(_Trap, tuple):
    def __iter__(self):
        return self._spin()


class _FrozensetSub(_Trap, frozenset):
    def __iter__(self):
        return self._spin()


class _StrSub(str):
    hashed = 0

    def __hash__(self):
        type(self).hashed += 1
        raise AssertionError("hash must not be reached")

    def __eq__(self, other):
        raise AssertionError("eq must not be reached")


class _IntSub(int):
    def __eq__(self, other):
        raise AssertionError("eq must not be reached")

    __hash__ = int.__hash__


class _DateSub(date):
    pass


class _StrSubKeyMapping(Mapping):
    def __iter__(self):
        yield _StrSub("0050")

    def __len__(self):
        return 1

    def __getitem__(self, k):
        return ("x",)


class _DupKeyMapping(Mapping):
    """自洽的重複鍵 Mapping：__len__ 與迭代數一致（2），但鍵重複。"""

    def __iter__(self):
        yield "0050"
        yield "0050"

    def __len__(self):
        return 2

    def __getitem__(self, k):
        return ("x",)


def _after_rejection_is_healthy(c, t_reject):
    assert c._in_flight is False and c._last_attempt == t_reject         # 單飛已復原、冷卻已啟動
    t_ok = t_reject + timedelta(seconds=tc.COOLDOWN_S)
    assert c.fetch_and_store(Fetch(), t_ok).status == tc.FETCH_STORED     # 過冷卻後下一次 submit 可 STORED


class TestExactTypesOnly:
    @pytest.mark.parametrize("make", [
        lambda: ("0050", _TupleSub(("a", "b"))),
        lambda: ("0050", ("ok", _TupleSub(("a",)))),                      # 巢狀在精確 tuple 內
        lambda: ("0050", _FrozensetSub({"a"})),
        lambda: ("0050", ("ok", _FrozensetSub({"a"}))),
    ], ids=["tuple_sub", "nested_tuple_sub", "frozenset_sub", "nested_frozenset_sub"])
    def test_container_subclass_is_rejected_before_any_iteration(self, make):
        _Trap.reset()
        key, val = make()
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch(({key: val}, ASOF)), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_INVALID)   # 不是 table_invalid＝沒有進到迭代／例外路徑
        assert _Trap.calls == 0                                               # 子類的 __iter__ 一次都沒被呼叫
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0 and "2330" in t.rows       # 舊槽保留
        _after_rejection_is_healthy(c, t1)

    def test_str_subclass_key_is_rejected_without_hashing_or_comparing(self):
        _StrSub.hashed = 0
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch((_StrSubKeyMapping(), ASOF)), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_INVALID) and _StrSub.hashed == 0
        assert c.peek(_at(tc.COOLDOWN_S + 2)).table.fetched_at == T0
        _after_rejection_is_healthy(c, t1)

    def test_str_subclass_value_and_int_subclass_value_are_rejected(self):
        for val in (_StrSub("x"), ("a", _IntSub(1)), _IntSub(5)):
            c = tc.TwseDailyTableCache()
            o = c.fetch_and_store(Fetch(({"0050": val}, ASOF)), T0)
            assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_INVALID), val

    def test_date_subclass_as_of_is_rejected(self):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch(({"0050": ("a",)}, _DateSub(2026, 6, 30))), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_AS_OF_INVALID)
        assert c.peek(_at(tc.COOLDOWN_S + 2)).table.as_of == ASOF
        _after_rejection_is_healthy(c, t1)

    def test_exact_types_are_still_accepted(self):
        c = tc.TwseDailyTableCache()
        row = ("s", 1, 1.5, True, None, date(2026, 6, 30), b"b", ("n", frozenset({1, 2})), frozenset({"x"}))
        assert c.fetch_and_store(Fetch(({"0050": row}, ASOF)), T0).status == tc.FETCH_STORED
        assert c.peek(_at(1)).table.rows["0050"] == row

    @pytest.mark.parametrize("kind", [tuple, frozenset])
    def test_element_count_limit_checked_by_builtin_len_before_iteration(self, kind):
        ok = kind(range(tc.MAX_ROW_ELEMENTS))
        over = kind(range(tc.MAX_ROW_ELEMENTS + 1))
        assert tc.TwseDailyTableCache().fetch_and_store(Fetch(({"0050": ok}, ASOF)), T0).status == tc.FETCH_STORED
        o = tc.TwseDailyTableCache().fetch_and_store(Fetch(({"0050": over}, ASOF)), T0)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_INVALID)
        nested_over = ("a", kind(range(tc.MAX_ROW_ELEMENTS + 1)))
        o = tc.TwseDailyTableCache().fetch_and_store(Fetch(({"0050": nested_over}, ASOF)), T0)
        assert o.code == tc.CODE_ROWS_INVALID

    def test_nesting_depth_limit_is_kept(self):
        def nest(k):
            v = 1
            for _ in range(k):
                v = (v,)
            return v
        assert tc.MAX_VALUE_DEPTH == 4
        assert tc.TwseDailyTableCache().fetch_and_store(Fetch(({"0050": nest(4)}, ASOF)), T0).status == tc.FETCH_STORED
        assert tc.TwseDailyTableCache().fetch_and_store(Fetch(({"0050": nest(5)}, ASOF)), T0).code == tc.CODE_ROWS_INVALID

    def test_limits_are_named_constants(self):
        assert tc.MAX_ROW_ELEMENTS > 0 and tc.MAX_VALUE_DEPTH > 0


class _RawTupleSub(tuple):
    """fetch 回傳值的 tuple 子類：__iter__／__len__ 以計數器模擬阻塞（被呼叫即記錄並擲 AssertionError）。"""
    iter_calls = 0
    len_calls = 0

    def __iter__(self):
        type(self).iter_calls += 1
        raise AssertionError("raw.__iter__ must not be called")

    def __len__(self):
        type(self).len_calls += 1
        raise AssertionError("raw.__len__ must not be called")


_Pair = collections.namedtuple("_Pair", "rows as_of")


class _NT(_Pair):
    pass


class _NotTuple:
    def __iter__(self):
        raise AssertionError("must not be iterated")


class TestRawReturnValueIsExactTuple:
    GOOD_ROWS = {"0050": ("a",)}

    def _cases(self):
        r = self.GOOD_ROWS
        return {
            "tuple_subclass": _RawTupleSub((r, ASOF)),
            "namedtuple": _Pair(r, ASOF),
            "namedtuple_subclass": _NT(r, ASOF),
            "list_len2": [r, ASOF],
            "tuple_len1": (r,),
            "tuple_len3": (r, ASOF, "extra"),
            "tuple_len0": (),
            "non_tuple_object": _NotTuple(),
            "dict": {"rows": r, "as_of": ASOF},
        }

    @pytest.mark.parametrize("name", ["tuple_subclass", "namedtuple", "namedtuple_subclass", "list_len2", "tuple_len1",
                                      "tuple_len3", "tuple_len0", "non_tuple_object", "dict"])
    def test_non_exact_or_wrong_length_raw_is_rejected_with_the_existing_fixed_code(self, name):
        _RawTupleSub.iter_calls = _RawTupleSub.len_calls = 0
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch(self._cases()[name]), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TABLE_INVALID)
        assert _RawTupleSub.iter_calls == 0 and _RawTupleSub.len_calls == 0     # 子類的 __iter__／__len__ 一次都沒被呼叫
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0 and "2330" in t.rows           # 舊槽與 fetched_at 不變
        assert c._in_flight is False and c._last_attempt == t1                    # 單飛已復原、冷卻已啟動
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S + 2)).status == tc.FETCH_COOLDOWN and f.calls == 0
        assert c.fetch_and_store(Fetch(), t1 + timedelta(seconds=tc.COOLDOWN_S)).status == tc.FETCH_STORED

    @pytest.mark.parametrize("name", ["tuple_len1", "tuple_len3", "tuple_len0", "list_len2", "tuple_subclass", "namedtuple"])
    def test_validate_table_itself_returns_the_code_without_raising_or_touching_the_raw(self, name):
        """直接驗證 `_validate_table`：不靠外層 except 兜底（否則「移除長度檢查」的突變會被外層吞成同一個碼而無法偵測）。"""
        _RawTupleSub.iter_calls = _RawTupleSub.len_calls = 0
        assert tc._validate_table(self._cases()[name], tc.MAX_TABLE_ROWS) == (None, None, tc.CODE_TABLE_INVALID)
        assert _RawTupleSub.iter_calls == 0 and _RawTupleSub.len_calls == 0

    def test_rejection_on_an_empty_store_stores_nothing(self):
        c = tc.TwseDailyTableCache()
        o = c.fetch_and_store(Fetch(_Pair(self.GOOD_ROWS, ASOF)), T0)
        assert o.code == tc.CODE_TABLE_INVALID and c.peek(_at(1)).status == tc.PEEK_EMPTY

    def test_exact_tuple_of_two_is_still_accepted(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(Fetch((self.GOOD_ROWS, ASOF)), T0).status == tc.FETCH_STORED


class TestSelfConsistentDuplicateKeys:
    def test_duplicate_keys_with_honest_len_are_rejected_and_state_is_kept(self):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch((_DupKeyMapping(), ASOF)), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_ROWS_INVALID)
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0 and set(t.rows) == {"0050", "2330", "00631L"}
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S + 3)).status == tc.FETCH_COOLDOWN and f.calls == 0   # 冷卻照常
        _after_rejection_is_healthy(c, t1)

    def test_duplicate_keys_on_an_empty_store_store_nothing(self):
        c = tc.TwseDailyTableCache()
        assert c.fetch_and_store(Fetch((_DupKeyMapping(), ASOF)), T0).code == tc.CODE_ROWS_INVALID
        assert c.peek(_at(1)).status == tc.PEEK_EMPTY


# ═══ SF-2：fetch 例外範圍矩陣 ═══════════════════════════════════════════════
class _CustomError(Exception):
    pass


class _CustomInterrupt(KeyboardInterrupt):
    pass


class _CustomBase(BaseException):
    pass


_LEAK = SECRET + " https://x.example/?token=abc /tmp/secret/path"
FETCH_EXCS = [
    ("RuntimeError", lambda: RuntimeError(_LEAK)), ("KeyError", lambda: KeyError(_LEAK)),
    ("OSError", lambda: OSError(_LEAK)), ("ConnectionError", lambda: ConnectionError(_LEAK)),
    ("UnicodeDecodeError", lambda: UnicodeDecodeError("utf-8", b"\xff", 0, 1, _LEAK)),
    ("CustomException", lambda: _CustomError(_LEAK)), ("ValueError", lambda: ValueError(_LEAK)),
    ("AssertionError", lambda: AssertionError(_LEAK)), ("TypeError", lambda: TypeError(_LEAK)),
]


class TestFetchExceptionScope:
    @pytest.mark.parametrize("name,make", FETCH_EXCS, ids=[n for n, _ in FETCH_EXCS])
    def test_any_exception_is_fetch_failed_with_no_original_text(self, name, make):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch(exc=make()), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_FETCH_FAILED)
        for bad in (SECRET, "http", "token", "/tmp", "secret"):
            assert bad not in repr(o)
        assert c._in_flight is False and c._last_attempt == t1                 # 單飛已復原、冷卻已啟動
        t = c.peek(_at(tc.COOLDOWN_S + 2)).table
        assert t is not None and t.fetched_at == T0                            # 舊槽保留
        f = Fetch()
        assert c.fetch_and_store(f, _at(tc.COOLDOWN_S + 3)).status == tc.FETCH_COOLDOWN and f.calls == 0

    @pytest.mark.parametrize("mode", ["iter", "items", "getitem"])
    @pytest.mark.parametrize("name,make", FETCH_EXCS, ids=[n for n, _ in FETCH_EXCS])
    def test_validation_stage_exception_matrix_is_table_invalid_with_no_original_text(self, name, make, mode):
        c, _ = _stored()
        t1 = _at(tc.COOLDOWN_S + 1)
        o = c.fetch_and_store(Fetch((_HostileMapping(mode=mode, exc=make()), ASOF)), t1)
        assert (o.status, o.code) == (tc.FETCH_FAILED, tc.CODE_TABLE_INVALID)
        for bad in (SECRET, "http", "token", "/tmp", "secret"):
            assert bad not in repr(o)
        assert c._in_flight is False and c._last_attempt == t1
        assert c.peek(_at(tc.COOLDOWN_S + 2)).table.fetched_at == T0

    @pytest.mark.parametrize("exc", [_CustomInterrupt(), _CustomBase(_LEAK), SystemExit(1)])
    def test_base_exceptions_in_validation_propagate_and_the_single_flight_recovers(self, exc):
        c = tc.TwseDailyTableCache()
        with pytest.raises(type(exc)):
            c.fetch_and_store(Fetch((_HostileMapping(mode="iter", exc=exc), ASOF)), T0)
        assert c._in_flight is False and c._last_attempt == T0 and c.peek(_at(1)).status == tc.PEEK_EMPTY
        assert c.fetch_and_store(Fetch(), _at(tc.COOLDOWN_S)).status == tc.FETCH_STORED

    @pytest.mark.parametrize("exc", [_CustomInterrupt(), _CustomBase(_LEAK), KeyboardInterrupt(), SystemExit(1)],
                             ids=["custom_keyboardinterrupt", "custom_baseexception", "keyboardinterrupt", "systemexit"])
    def test_base_exceptions_propagate_and_the_single_flight_recovers(self, exc):
        c = tc.TwseDailyTableCache()
        with pytest.raises(type(exc)):
            c.fetch_and_store(Fetch(exc=exc), T0)
        assert c._in_flight is False and c._last_attempt == T0 and c.peek(_at(1)).status == tc.PEEK_EMPTY
        assert c.fetch_and_store(Fetch(), _at(tc.COOLDOWN_S)).status == tc.FETCH_STORED


# ═══ now 的範圍（SF-4）與建構不變量（SF-2）═══════════════════════════════════
class TestNowRangeAndInvariants:
    EXTREME = [datetime(1, 1, 1, tzinfo=timezone(timedelta(hours=8))),
               datetime(9999, 12, 31, 23, 59, tzinfo=timezone(timedelta(hours=-8)))]

    @pytest.mark.parametrize("bad", EXTREME)
    def test_fetch_and_store_rejects_out_of_range_now_before_touching_upstream(self, bad):
        c = tc.TwseDailyTableCache()
        f = Fetch()
        with pytest.raises(ValueError) as ei:
            c.fetch_and_store(f, bad)
        assert str(ei.value) == tc.MSG_NOW_RANGE
        assert f.calls == 0 and c._last_attempt is None and c._in_flight is False and c.peek(T0).status == tc.PEEK_EMPTY

    @pytest.mark.parametrize("bad", EXTREME)
    def test_peek_rejects_out_of_range_now_with_the_fixed_message(self, bad):
        c, _ = _stored()
        with pytest.raises(ValueError) as ei:
            c.peek(bad)
        assert str(ei.value) == tc.MSG_NOW_RANGE

    def test_a_good_extreme_but_representable_now_still_works(self):
        c = tc.TwseDailyTableCache()
        ok = datetime(2000, 1, 1, tzinfo=timezone(timedelta(hours=14)))
        assert c.fetch_and_store(Fetch(), ok).status == tc.FETCH_STORED and c.peek(ok).status == tc.PEEK_HIT

    def test_default_cooldown_is_shorter_than_default_ttl(self):
        assert tc.COOLDOWN_S < tc.TABLE_TTL_S

    @pytest.mark.parametrize("kw", [{"ttl_s": 100, "cooldown_s": 100}, {"ttl_s": 100, "cooldown_s": 101}, {"cooldown_s": tc.TABLE_TTL_S},
                                    {"ttl_s": 10}])
    def test_constructor_rejects_cooldown_not_shorter_than_ttl(self, kw):
        with pytest.raises(ValueError):
            tc.TwseDailyTableCache(**kw)

    def test_constructor_accepts_cooldown_just_below_ttl(self):
        tc.TwseDailyTableCache(ttl_s=100, cooldown_s=99.9)


# ═══ 呼叫端的新鮮度三態（本檔不判；證明 TTL 與 as_of 新鮮度互相獨立）═══════════════════
def _caller_freshness(as_of: date, today: date) -> str:
    """呼叫端的規則：負天數／as_of 晚於 today→undeterminable；> STALE_DAYS_DAILY→stale。"""
    if as_of > today:
        return "undeterminable"
    days = staleness_days(as_of, today=today)
    if days is None or days < 0:
        return "undeterminable"
    return "stale" if days > STALE_DAYS_DAILY else "fresh"


class TestCallerSideFreshnessIsIndependent:
    def test_hit_inside_ttl_can_still_be_stale_by_as_of(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(({"0050": ("a",)}, date(2026, 6, 1))), T0)
        t = c.peek(_at(10)).table
        assert t is not None and _caller_freshness(t.as_of, date(2026, 7, 1)) == "stale"

    def test_future_as_of_is_undeterminable_not_fresh(self):
        c = tc.TwseDailyTableCache()
        c.fetch_and_store(Fetch(({"0050": ("a",)}, date(2026, 7, 2))), T0)
        t = c.peek(_at(10)).table
        assert _caller_freshness(t.as_of, date(2026, 7, 1)) == "undeterminable"

    def test_weekend_negative_days_are_undeterminable(self):
        sat = date(2026, 6, 27)
        assert _caller_freshness(sat, sat) == "undeterminable"
        assert _caller_freshness(date(2026, 6, 26), sat) == "fresh"


# ═══ 靜態守衛 ═══════════════════════════════════════════════════════════
def _tree() -> ast.Module:
    return ast.parse(MOD_PATH.read_text(encoding="utf-8"))


def _code_only() -> str:
    """去掉所有 docstring 後的程式碼文字（docstring 會合法地提到別的模組／函式名）。"""
    t = _tree()
    for n in ast.walk(t):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return ast.unparse(t)


class TestStaticGuards:
    ALLOWED = {"__future__", "threading", "collections.abc", "dataclasses", "datetime", "types", "shared.fail_cooldown", "shared.ttls"}

    def _imports(self):
        out = []
        for n in ast.walk(_tree()):
            if isinstance(n, ast.Import):
                out += [(a.name, None) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                assert n.level == 0
                out += [(n.module, a.name) for a in n.names]
        return out

    def test_imports_are_the_whitelist(self):
        assert {m for m, _ in self._imports()} <= self.ALLOWED
        assert all(not (name or "").startswith("_") for _, name in self._imports())

    @pytest.mark.parametrize("banned", ["streamlit", "requests", "os", "time", "logging", "sys", "pathlib", "socket", "urllib", "http",
                                        "src.data", "src.ui", "src.ui2", "app", "app_ui2", "functools", "asyncio"])
    def test_banned_modules(self, banned):
        for mod, _ in self._imports():
            assert mod != banned and not mod.startswith(banned + "."), mod

    def test_no_clock_io_or_session_names(self):
        names = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
        assert not names & {"print", "open", "os", "time", "logging", "session_state", "st"}
        assert not attrs & {"now", "today", "utcnow", "monotonic", "time", "session_state", "environ", "getenv", "cache_data", "cache_resource"}
        src = _code_only()
        for bad in ("datetime.now(", "date.today(", "time.time(", "monotonic(", "st.session_state", "cache_data", "cache_resource"):
            assert bad not in src, bad

    def test_module_level_has_no_mutable_state(self):
        for node in _tree().body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            assert isinstance(node, (ast.Assign, ast.AnnAssign)), ast.dump(node)[:80]
            for sub in ast.walk(node):
                assert not isinstance(sub, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)), ast.dump(node)[:80]
                if isinstance(sub, ast.Call):
                    assert ast.unparse(sub.func) == "type", ast.dump(sub)[:80]
        assert not any(isinstance(n, (ast.Global, ast.Nonlocal)) for n in ast.walk(_tree()))

    def test_does_not_import_other_research_or_local_modules(self):
        for mod, _ in self._imports():
            assert "stock_local" not in mod and "research" not in mod and "twse_daily_ohlcv" not in mod

    def test_instance_state_is_the_documented_minimum(self):
        c = tc.TwseDailyTableCache()
        assert set(vars(c)) == {"_ttl_s", "_cooldown_s", "_max_rows", "_lock", "_slot", "_last_attempt", "_in_flight"}


class TestNoProductionCaller:
    NAMES = ("twse_daily_table_cache", "TwseDailyTableCache")
    DIRS = ("src", "shared", "scripts", "infra", "mcp_server", "tools")

    @classmethod
    def _files(cls):
        for base in cls.DIRS:
            d = ROOT / base
            if d.is_dir():
                yield from d.rglob("*.py")
        yield from (p for p in ROOT.glob("*.py*") if p.is_file())

    def test_no_production_file_references_the_cache(self):
        hits = [p.relative_to(ROOT).as_posix() for p in self._files()
                if p.resolve() != MOD_PATH and any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES)]
        assert hits == []

    def test_workflows_and_export_script_do_not_reference_it(self):
        for p in list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]:
            if p.is_file():
                assert not any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES), p.name

    def test_the_module_lives_outside_src_services_ui2(self):
        assert MOD_PATH.parent.name == "services" and "ui2" not in MOD_PATH.parts
