"""`src/services/bounded_fetch.py`（呼叫端有限等待）與 `shared/fetch_wait_limits.py` 的離線測試（R23.90；P-M3a c7279389746）。

假 fn＋Event＋小 T（不真等 30 秒）；不用 time 模組（等待只用 Event／輪詢 Event.wait）。涵蓋：具名常數與一致性、成功／逾時／放棄後名額仍佔用、
晚回結果與例外不保留不副作用、達上限 fail closed 且不開新緒、併發計數不超上限不為負、start 失敗回收、fn 的各種 BaseException、
`__cause__`／`__context__` 無原文、呼叫端被中斷、逾時與完成的競態只歸屬一次、與 A 的快取串接、失敗碼映射、靜態守衛、無 production caller。
"""
from __future__ import annotations

import ast
import gc
import pathlib
import threading
import weakref

import pytest

import src.services.bounded_fetch as bf
import src.services.twse_daily_table_cache as cache_mod
from shared import fetch_wait_limits as lim
from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.ttls import TTL_30MIN
from src.services.bounded_fetch import (
    CODE_FETCH_FAILED, CODE_FETCH_TIMEOUT, CODE_FETCH_UNAVAILABLE, FetchError, FetchTimeout, FetchUnavailable, FetchWorkerError,
    WorkerGate, bounded_call, internal_failure_code,
)

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD = ROOT / "src" / "services" / "bounded_fetch.py"
LIMITS = ROOT / "shared" / "fetch_wait_limits.py"
NEEDLE = "SECRET_NEEDLE_9X /home/user/x.csv"
SMALL_T = 0.05


def wait_until(pred, n=2000):
    ev = threading.Event()
    for _ in range(n):
        if pred():
            return True
        ev.wait(0.005)
    return False


class Blocker:
    """可控的 fn：進入後通知 started，等 gate 放行再回傳／丟例外。"""
    def __init__(self, result="ok", exc=None):
        self.started, self.gate, self.result, self.exc, self.calls = threading.Event(), threading.Event(), result, exc, 0

    def __call__(self):
        self.calls += 1
        self.started.set()
        assert self.gate.wait(10)
        if self.exc is not None:
            raise self.exc
        return self.result


# ════════════════════════════════════════════════════════════════════
# 1. 具名常數與一致性
# ════════════════════════════════════════════════════════════════════
class TestNamedLimits:
    def test_values_and_ordering(self):
        assert lim.FETCH_WAIT_TIMEOUT_S == 30.0 and lim.MAX_LIVE_WORKERS == 2
        assert lim.FETCH_WAIT_TIMEOUT_S < FAIL_COOLDOWN_SEC == 180.0 < TTL_30MIN == 1800
        assert type(lim.MAX_LIVE_WORKERS) is int

    def test_cooldown_and_ttl_are_the_same_ssot_as_the_caches(self):
        assert cache_mod.COOLDOWN_S == FAIL_COOLDOWN_SEC and cache_mod.TABLE_TTL_S == TTL_30MIN
        src = LIMITS.read_text(encoding="utf-8")
        assert "180" not in src.replace("180 秒", "") and "1800" not in src.replace("1800 秒", "")      # 引用而非複製數字

    @pytest.mark.parametrize("old,new", [("FETCH_WAIT_TIMEOUT_S: float = 30.0", "FETCH_WAIT_TIMEOUT_S: float = 200.0"),
                                         ("FETCH_WAIT_TIMEOUT_S: float = 30.0", "FETCH_WAIT_TIMEOUT_S: float = 180.0"),
                                         ("FETCH_WAIT_TIMEOUT_S: float = 30.0", "FETCH_WAIT_TIMEOUT_S: float = 0.0"),
                                         ("MAX_LIVE_WORKERS: int = 2", "MAX_LIVE_WORKERS: int = 0")])
    def test_violating_the_module_level_invariant_raises_at_import(self, old, new):
        src = LIMITS.read_text(encoding="utf-8")
        assert src.count(old) == 1
        with pytest.raises(RuntimeError):
            exec(compile(src.replace(old, new), "limits_mutant", "exec"), {"__name__": "limits_mutant"})

    def test_defaults_are_used_by_the_helper(self):
        import inspect
        assert inspect.signature(bounded_call).parameters["timeout_s"].default == lim.FETCH_WAIT_TIMEOUT_S
        assert WorkerGate().max_live == lim.MAX_LIVE_WORKERS == 2


# ════════════════════════════════════════════════════════════════════
# 2. 基本行為
# ════════════════════════════════════════════════════════════════════
class TestBasics:
    def test_success_returns_the_value_from_a_daemon_worker_thread_and_releases_the_slot(self):
        g = WorkerGate(1)
        seen = {}

        def fn():
            t = threading.current_thread()
            seen.update(daemon=t.daemon, name=t.name, main=t is threading.main_thread())
            return {"a": 1}
        assert bounded_call(fn, g, 1) == {"a": 1}
        assert seen == {"daemon": True, "name": "bounded-fetch", "main": False}
        assert g.live_count == 0
        assert bounded_call(lambda: 2, g, 1) == 2                                      # 上限 1 也能連續使用（返回時名額已釋放）

    def test_fn_gets_no_arguments(self):
        assert bounded_call(lambda *a, **k: (a, k), WorkerGate(), 1) == ((), {})

    @pytest.mark.parametrize("bad", [None, 5, "x", [], object()])
    def test_fn_must_be_callable(self, bad):
        with pytest.raises(TypeError) as ei:
            bounded_call(bad, WorkerGate(), 1)                                          # type: ignore[arg-type]
        assert str(ei.value) == bf.MSG_FN_TYPE

    @pytest.mark.parametrize("bad", [None, 2, object(), threading.Lock()])
    def test_gate_must_be_a_workergate(self, bad):
        with pytest.raises(TypeError) as ei:
            bounded_call(lambda: 1, bad, 1)                                             # type: ignore[arg-type]
        assert str(ei.value) == bf.MSG_GATE_TYPE

    @pytest.mark.parametrize("bad,exc", [(True, TypeError), (None, TypeError), ("1", TypeError), (b"1", TypeError), ([1], TypeError),
                                         (0, ValueError), (-1, ValueError), (float("nan"), ValueError), (float("inf"), ValueError),
                                         (lim.FETCH_WAIT_TIMEOUT_S + 0.001, ValueError), (1e9, ValueError)])
    def test_timeout_must_be_a_positive_finite_number_not_above_the_named_maximum(self, bad, exc):
        with pytest.raises(exc):
            bounded_call(lambda: 1, WorkerGate(), bad)
        assert bounded_call(lambda: 1, WorkerGate(), lim.FETCH_WAIT_TIMEOUT_S) == 1          # 恰等於上限可
        assert bounded_call(lambda: 1, WorkerGate(), 1) == 1                                  # int 可

    @pytest.mark.parametrize("bad", [0, -1, True, 2.0, "2", None])
    def test_gate_constructor_rejects_bad_limits(self, bad):
        with pytest.raises(ValueError):
            WorkerGate(bad)                                                              # type: ignore[arg-type]

    def test_release_is_idempotent_per_call_and_never_makes_the_count_negative(self):
        g = WorkerGate(2)
        assert g._try_reserve() and g.live_count == 1
        call = bf._Call()
        g._release(call)
        g._release(call)
        g._release(call)
        assert g.live_count == 0


# ════════════════════════════════════════════════════════════════════
# 3. 逾時、放棄、名額
# ════════════════════════════════════════════════════════════════════
class TestTimeoutAndAbandon:
    def test_never_returning_fn_raises_fetchtimeout_and_the_slot_stays_taken(self):
        g, b = WorkerGate(2), Blocker()
        with pytest.raises(FetchTimeout) as ei:
            bounded_call(b, g, SMALL_T)
        assert b.started.is_set() and g.live_count == 1                                  # 放棄不釋放名額
        assert ei.value.__cause__ is None and ei.value.__context__ is None and str(ei.value) == bf.MSG_TIMEOUT
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0)                                     # 緒實際退出後復原

    def test_a_late_result_is_dropped_and_its_value_is_not_retained(self):
        class Payload:
            pass
        g, b = WorkerGate(2), Blocker()
        ref = {}

        def fn():
            b.started.set()
            assert b.gate.wait(10)
            p = Payload()
            ref["r"] = weakref.ref(p)
            return p
        with pytest.raises(FetchTimeout):
            bounded_call(fn, g, SMALL_T)
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0 and "r" in ref)
        gc.collect()
        assert ref["r"]() is None                                                        # 晚回的值沒有任何地方持有

    def test_a_late_exception_is_dropped_silently_and_never_reaches_the_thread_excepthook(self, monkeypatch):
        hooked = []
        monkeypatch.setattr(threading, "excepthook", lambda args: hooked.append(args))
        g, b = WorkerGate(2), Blocker(exc=RuntimeError(NEEDLE))
        with pytest.raises(FetchTimeout):
            bounded_call(b, g, SMALL_T)
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0)
        assert hooked == []

    def test_a_late_result_triggers_no_callback_and_no_cache_write(self):
        g, b = WorkerGate(2), Blocker(result="LATE")
        sink = []
        with pytest.raises(FetchTimeout):
            bounded_call(lambda: sink.append(b()) or sink[-1], g, SMALL_T)
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0)
        assert sink == ["LATE"]                                                          # fn 自己的副作用由 fn 負責；本檔不再轉交任何地方
        assert not hasattr(bf, "_results") and not hasattr(g, "_results")

    def test_at_the_cap_the_next_call_fails_closed_without_starting_a_thread(self):
        g = WorkerGate(2)
        b1, b2 = Blocker(), Blocker()
        for b in (b1, b2):
            with pytest.raises(FetchTimeout):
                bounded_call(b, g, SMALL_T)
        assert g.live_count == 2
        before = threading.active_count()
        third = Blocker()
        with pytest.raises(FetchUnavailable) as ei:
            bounded_call(third, g, SMALL_T)
        assert third.calls == 0 and threading.active_count() == before and g.live_count == 2
        assert ei.value.__context__ is None and str(ei.value) == bf.MSG_UNAVAILABLE
        b1.gate.set()
        assert wait_until(lambda: g.live_count == 1)
        assert bounded_call(lambda: "again", g, 1) == "again"                            # 有緒退出後恢復
        b2.gate.set()
        assert wait_until(lambda: g.live_count == 0)

    def test_in_flight_and_abandoned_workers_count_together_toward_the_cap(self):
        g = WorkerGate(2)
        abandoned = Blocker()
        with pytest.raises(FetchTimeout):
            bounded_call(abandoned, g, SMALL_T)                                          # 1 個已放棄
        running = Blocker()
        res = {}
        th = threading.Thread(target=lambda: res.setdefault("v", bounded_call(running, g, 5)))
        th.start()
        assert running.started.wait(5) and g.live_count == 2                              # + 1 個進行中＝2
        with pytest.raises(FetchUnavailable):
            bounded_call(lambda: 1, g, 1)
        running.gate.set()
        th.join(5)
        assert res["v"] == "ok"
        abandoned.gate.set()
        assert wait_until(lambda: g.live_count == 0)

    def test_the_limit_cannot_be_sidestepped_by_rebuilding_gates_only_a_shared_gate_counts(self):
        shared = WorkerGate(1)
        b = Blocker()
        with pytest.raises(FetchTimeout):
            bounded_call(b, shared, SMALL_T)
        with pytest.raises(FetchUnavailable):
            bounded_call(lambda: 1, shared, SMALL_T)
        assert bounded_call(lambda: 1, WorkerGate(1), SMALL_T) == 1                      # 新建的 gate 不受限：這正是「呼叫端須持有單一實例」的理由
        b.gate.set()
        assert wait_until(lambda: shared.live_count == 0)


# ════════════════════════════════════════════════════════════════════
# 4. 併發
# ════════════════════════════════════════════════════════════════════
class TestConcurrency:
    def test_concurrent_callers_never_exceed_the_cap_and_the_count_never_goes_negative(self):
        cap = 3
        g = WorkerGate(cap)
        lock = threading.Lock()
        running = {"n": 0, "max": 0}
        release = threading.Event()
        results, errors = [], []

        def fn():
            with lock:
                running["n"] += 1
                running["max"] = max(running["max"], running["n"])
            assert release.wait(10)
            with lock:
                running["n"] -= 1
            return 1

        def caller():
            try:
                results.append(bounded_call(fn, g, 10))
            except FetchUnavailable:
                errors.append("u")

        ths = [threading.Thread(target=caller) for _ in range(20)]
        for t in ths:
            t.start()
        assert wait_until(lambda: len(errors) == 20 - cap)                               # 超額者立即 fail closed
        assert g.live_count == cap
        release.set()
        for t in ths:
            t.join(10)
        assert len(results) == cap and running["max"] <= cap and wait_until(lambda: g.live_count == 0)

    def test_many_sequential_and_parallel_rounds_leave_the_count_at_zero(self):
        g = WorkerGate(4)

        def rounds():
            for i in range(25):
                try:
                    bounded_call(lambda i=i: i, g, 5)
                except FetchUnavailable:
                    pass
        ths = [threading.Thread(target=rounds) for _ in range(6)]
        for t in ths:
            t.start()
        for t in ths:
            t.join(20)
        assert wait_until(lambda: g.live_count == 0) and g.live_count >= 0


# ════════════════════════════════════════════════════════════════════
# 5. 啟動失敗
# ════════════════════════════════════════════════════════════════════
class TestStartFailure:
    @pytest.mark.parametrize("exc", [RuntimeError("can't start new thread"), MemoryError(), OSError(NEEDLE)])
    def test_start_failure_reclaims_the_slot_and_raises_fixed_fetchunavailable(self, monkeypatch, exc):
        g = WorkerGate(1)

        def boom(self):
            raise exc
        monkeypatch.setattr(threading.Thread, "start", boom)
        with pytest.raises(FetchUnavailable) as ei:
            bounded_call(lambda: 1, g, 1)
        assert g.live_count == 0 and ei.value.__context__ is None and ei.value.__cause__ is None
        assert NEEDLE not in str(ei.value) and str(ei.value) == bf.MSG_UNAVAILABLE
        monkeypatch.undo()
        assert bounded_call(lambda: 1, g, 1) == 1

    def test_a_keyboard_interrupt_while_starting_reclaims_the_slot_and_propagates(self, monkeypatch):
        g = WorkerGate(1)

        def boom(self):
            raise KeyboardInterrupt
        monkeypatch.setattr(threading.Thread, "start", boom)
        with pytest.raises(KeyboardInterrupt):
            bounded_call(lambda: 1, g, 1)
        assert g.live_count == 0


# ════════════════════════════════════════════════════════════════════
# 6. fn 內的失敗：固定 FetchError、無原文、不誤報成功
# ════════════════════════════════════════════════════════════════════
class _MyErr(Exception):
    pass


class _MyBase(BaseException):
    pass


class TestWorkerFailures:
    @pytest.mark.parametrize("exc", [RuntimeError(NEEDLE), _MyErr(NEEDLE), ValueError(NEEDLE), KeyError(NEEDLE), KeyboardInterrupt(NEEDLE),
                                     SystemExit(NEEDLE), _MyBase(NEEDLE), GeneratorExit(NEEDLE)])
    def test_any_exception_in_fn_becomes_a_fixed_fetcherror_with_no_original_text_or_chain(self, exc):
        g = WorkerGate(2)

        def fn():
            raise exc
        with pytest.raises(FetchError) as ei:
            bounded_call(fn, g, 5)
        e = ei.value
        assert str(e) == bf.MSG_WORKER_ERROR and NEEDLE not in repr(e) and NEEDLE not in str(e)
        assert e.__cause__ is None and e.__context__ is None                              # from None 單獨不足；固定例外在 except 區塊之外拋出
        assert g.live_count == 0                                                          # 工作緒內的例外不污染計數

    def test_the_chain_is_clean_also_when_the_caller_is_itself_inside_an_except_block(self):
        g = WorkerGate(2)
        try:
            try:
                raise RuntimeError("outer")
            except RuntimeError:
                bounded_call(lambda: (_ for _ in ()).throw(RuntimeError(NEEDLE)), g, 5)
        except FetchError as e:
            assert NEEDLE not in repr(e.__context__) and NEEDLE not in repr(e.__cause__)          # 呼叫端自己的 outer 例外是它自己的 context，與 fn 的原文無關
        else:
            pytest.fail("expected FetchError")

    def test_a_failing_fn_never_reports_success_or_returns_none(self):
        for fn in (lambda: (_ for _ in ()).throw(RuntimeError("x")),):
            with pytest.raises(FetchError):
                bounded_call(fn, WorkerGate(), 5)

    def test_none_and_falsy_results_are_real_successes_not_failures(self):
        g = WorkerGate()
        for v in (None, 0, "", (), False):
            assert bounded_call(lambda v=v: v, g, 5) == v

    def test_fetcherror_alias_and_hierarchy(self):
        assert FetchWorkerError is FetchError
        for c in (FetchTimeout, FetchUnavailable, FetchError):
            assert issubclass(c, Exception) and not issubclass(c, (KeyboardInterrupt, SystemExit))


# ════════════════════════════════════════════════════════════════════
# 7. 呼叫端被中斷／競態
# ════════════════════════════════════════════════════════════════════
class _FakeEvent:
    def __init__(self, real, mode):
        self.real, self.mode = real, mode

    def wait(self, t):
        if self.mode == "interrupt":
            raise KeyboardInterrupt
        assert self.real.wait(10)                                                         # 讓工作緒先完成，再謊稱「逾時」
        return False

    def set(self):
        self.real.set()


def _patch_call(monkeypatch, mode):
    made = []

    class C(bf._Call):
        def __init__(self):
            super().__init__()
            self.done = _FakeEvent(threading.Event(), mode)
            made.append(self)
    monkeypatch.setattr(bf, "_Call", C)
    return made


class TestInterruptAndRace:
    def test_a_keyboard_interrupt_in_the_waiting_caller_propagates_and_marks_the_call_abandoned(self, monkeypatch):
        made = _patch_call(monkeypatch, "interrupt")
        g, b = WorkerGate(2), Blocker(result="LATE")
        with pytest.raises(KeyboardInterrupt):
            bounded_call(b, g, 5)
        assert made[0].abandoned is True and g.live_count == 1
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0)
        assert made[0].has_outcome is False and made[0].value is None                      # 晚到結果被丟棄

    def test_completion_racing_with_the_timeout_is_attributed_once_to_the_caller(self, monkeypatch):
        made = _patch_call(monkeypatch, "race")
        g = WorkerGate(2)
        assert bounded_call(lambda: "WON", g, 5) == "WON"                                  # wait 回「逾時」但結果盒已有結果→歸呼叫端
        assert made[0].abandoned is False and made[0].value is None and g.live_count == 0   # 取走後不再保留

    def test_timeout_wins_when_the_outcome_is_not_there_and_then_the_late_result_is_dropped(self, monkeypatch):
        made = _patch_call(monkeypatch, "race")

        class SlowEvent(_FakeEvent):
            def wait(self, t):
                return False                                                              # 完全不等工作緒
        gate, b = WorkerGate(2), Blocker(result="LATE")

        class C2(bf._Call):
            def __init__(self):
                super().__init__()
                self.done = SlowEvent(threading.Event(), "race")
                made.append(self)
        monkeypatch.setattr(bf, "_Call", C2)
        with pytest.raises(FetchTimeout):
            bounded_call(b, gate, 5)
        assert made[-1].abandoned is True
        b.gate.set()
        assert wait_until(lambda: gate.live_count == 0)
        assert made[-1].has_outcome is False


# ════════════════════════════════════════════════════════════════════
# 8. 與 A 的快取串接（離線；注入假 fetch／時鐘）
# ════════════════════════════════════════════════════════════════════
class TestWithTheCache:
    import datetime as _dt
    NOW = _dt.datetime(2026, 7, 1, 10, 0, tzinfo=_dt.timezone(_dt.timedelta(hours=8)))
    D = _dt.date(2026, 6, 30)

    @staticmethod
    def _later(s):
        import datetime as dt
        return TestWithTheCache.NOW + dt.timedelta(seconds=s)

    @staticmethod
    def _wrap(real, gate, rec):
        def fetch():
            try:
                return bounded_call(real, gate, SMALL_T)
            except (FetchTimeout, FetchUnavailable, FetchError) as e:
                rec.append(internal_failure_code(e))
                raise
        return fetch

    def test_timeout_becomes_cache_fetch_failed_releases_single_flight_starts_cooldown_and_keeps_the_old_slot(self):
        c = cache_mod.TwseDailyTableCache()
        c.fetch_and_store(lambda: ({"0050": (1,)}, self.D), self.NOW)                       # 舊槽
        old = c.peek(self.NOW).table
        g, rec = WorkerGate(2), []
        b = Blocker(result=({"0050": (999,)}, self.D))
        out = c.fetch_and_store(self._wrap(b, g, rec), self._later(FAIL_COOLDOWN_SEC + 1))
        assert (out.status, out.code) == (cache_mod.FETCH_FAILED, cache_mod.CODE_FETCH_FAILED) and rec == [CODE_FETCH_TIMEOUT]
        assert g.live_count == 1                                                            # 放棄的工作緒仍佔名額
        probe = Blocker()
        assert c.fetch_and_store(probe, self._later(FAIL_COOLDOWN_SEC + 2)).status == cache_mod.FETCH_COOLDOWN and probe.calls == 0   # 冷卻已啟動
        b.gate.set()                                                                        # 工作緒晚回
        assert wait_until(lambda: g.live_count == 0)
        assert c.peek(self._later(FAIL_COOLDOWN_SEC + 3)).table.rows["0050"] == (1,)        # 晚回結果沒有入存放；舊槽未被覆蓋
        assert c.peek(self._later(FAIL_COOLDOWN_SEC + 3)).table.fetched_at == old.fetched_at
        ok = c.fetch_and_store(lambda: bounded_call(lambda: ({"0050": (2,)}, self.D), g, 5), self._later(2 * FAIL_COOLDOWN_SEC + 5))
        assert ok.status == cache_mod.FETCH_STORED                                          # 過冷卻可再成功（單飛已釋放）
        assert c.peek(self._later(2 * FAIL_COOLDOWN_SEC + 5)).table.rows["0050"] == (2,)

    def test_unavailable_and_worker_error_also_map_to_cache_fetch_failed_with_distinct_internal_codes(self):
        c = cache_mod.TwseDailyTableCache()
        g, rec = WorkerGate(1), []
        b = Blocker()
        for i, real in enumerate((b, lambda: 1, None)):
            now = self._later(i * (FAIL_COOLDOWN_SEC + 1))
            if real is None:
                real = lambda: (_ for _ in ()).throw(RuntimeError(NEEDLE))
                b.gate.set()
                assert wait_until(lambda: g.live_count == 0)
            out = c.fetch_and_store(self._wrap(real, g, rec), now)
            assert out.status == cache_mod.FETCH_FAILED
        assert rec == [CODE_FETCH_TIMEOUT, CODE_FETCH_UNAVAILABLE, CODE_FETCH_FAILED]       # cache 的粗粒度 fetch_failed 不抹除 L3 的內部碼
        b.gate.set()
        assert wait_until(lambda: g.live_count == 0)

    def test_a_successful_bounded_fetch_is_stored_normally_and_fetched_at_is_the_submit_time(self):
        c = cache_mod.TwseDailyTableCache()
        g = WorkerGate()
        out = c.fetch_and_store(lambda: bounded_call(lambda: ({"2330": (1, 2)}, self.D), g, 5), self.NOW)
        assert out.status == cache_mod.FETCH_STORED and c.peek(self.NOW).table.fetched_at == self.NOW.astimezone(self._dt.timezone.utc)

    def test_the_wrapper_never_hands_the_cache_or_gate_to_fn(self):
        c = cache_mod.TwseDailyTableCache()
        seen = {}

        def real(*a, **k):
            seen["args"] = (a, k)
            return {"0050": (1,)}, self.D
        c.fetch_and_store(lambda: bounded_call(real, WorkerGate(), 5), self.NOW)
        assert seen["args"] == ((), {})


# ════════════════════════════════════════════════════════════════════
# 9. 失敗碼映射（內部；不新增使用者文案）
# ════════════════════════════════════════════════════════════════════
class TestFailureCodes:
    def test_mapping_table(self):
        assert (CODE_FETCH_TIMEOUT, CODE_FETCH_UNAVAILABLE, CODE_FETCH_FAILED) == ("fetch_timeout", "fetch_unavailable", "fetch_failed")
        assert internal_failure_code(FetchTimeout()) == "fetch_timeout"
        assert internal_failure_code(FetchUnavailable()) == "fetch_unavailable"
        assert internal_failure_code(FetchError()) == "fetch_failed"
        for other in (RuntimeError("x"), KeyboardInterrupt(), ValueError(), None, "fetch_timeout"):
            assert internal_failure_code(other) is None                                    # type: ignore[arg-type]

    def test_codes_are_ascii_machine_codes_not_user_copy(self):
        for c in (CODE_FETCH_TIMEOUT, CODE_FETCH_UNAVAILABLE, CODE_FETCH_FAILED):
            assert c.isascii() and c.replace("_", "").isalpha() and c == c.lower()

    def test_public_docs_state_the_limits_honestly(self):
        doc = bf.__doc__
        for phrase in ("不能取消 DNS 或 HTTP", "不保證嚴格實時 deadline", "仍可能在背景完成並耗上游一次額度", "NV"):
            assert phrase in doc, phrase
        assert "FetchTimeout" in doc and "30 秒" in (lim.__doc__ or "")


# ════════════════════════════════════════════════════════════════════
# 10. 靜態守衛／無 production caller
# ════════════════════════════════════════════════════════════════════
def _imports(path):
    mods = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0
            mods.add(n.module or "")
    return mods


class TestStaticGuards:
    def test_helper_imports_only_stdlib_threading_math_typing_and_the_limits_module(self):
        mods = _imports(MOD)
        assert mods <= {"__future__", "math", "threading", "collections.abc", "typing", "shared.fetch_wait_limits"}, mods
        banned = {"streamlit", "requests", "time", "os", "sys", "logging", "socket", "urllib", "http", "random", "subprocess",
                  "asyncio", "concurrent", "multiprocessing", "datetime"}
        assert not {m.split(".")[0] for m in mods} & banned
        assert not [m for m in mods if "twse_daily_table_cache" in m or m.startswith("src.")]
        assert _imports(LIMITS) <= {"__future__", "shared.fail_cooldown", "shared.ttls"}

    def test_no_clock_calls_no_global_statements_and_no_module_level_mutable_state(self):
        tree = ast.parse(MOD.read_text(encoding="utf-8"))
        assert not [n for n in ast.walk(tree) if isinstance(n, (ast.Global, ast.Nonlocal))]
        assert not [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in {"now", "utcnow", "today", "monotonic", "time", "sleep"}]
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            assert isinstance(node, ast.Assign), ast.dump(node)[:80]
            if [t for t in node.targets if isinstance(t, ast.Name) and t.id == "__all__"]:
                continue                                                                  # 匯出名單（不可變用途）
            for sub in ast.walk(node):
                assert not isinstance(sub, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp))

    def test_the_worker_calls_fn_with_no_arguments_and_the_fixed_exceptions_are_raised_outside_except_blocks(self):
        tree = ast.parse(MOD.read_text(encoding="utf-8"))
        worker = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_worker")
        calls = [c for c in ast.walk(worker) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "fn"]
        assert calls and all(not c.args and not c.keywords for c in calls)
        fixed = {"FetchTimeout", "FetchError"}
        for h in [n for n in ast.walk(tree) if isinstance(n, ast.ExceptHandler)]:
            for r in [n for n in ast.walk(h) if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and isinstance(n.exc.func, ast.Name)]:
                assert r.exc.func.id not in fixed, r.exc.func.id                           # 這兩個只能在 except 之外拋出（context 才為 None）

    def test_no_production_file_references_the_helper_or_the_limits(self):
        names = ("bounded_fetch", "WorkerGate", "bounded_call", "fetch_wait_limits", "FETCH_WAIT_TIMEOUT_S", "MAX_LIVE_WORKERS")
        own = {MOD.resolve(), LIMITS.resolve()}
        files = []
        for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools"):
            d = ROOT / base
            if d.is_dir():
                files += list(d.rglob("*.py"))
        files += [p for p in ROOT.glob("*.py") if p.is_file()]
        hits = [p.relative_to(ROOT).as_posix() for p in files if p.resolve() not in own
                and any(n in p.read_text(encoding="utf-8", errors="replace") for n in names)]
        assert hits == []
