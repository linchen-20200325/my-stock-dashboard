"""整合負控（R23.89 T6）：A 的 TWSE 11549 解析器（`parse_twse_daily_ohlcv_csv`／`OhlcvRow`，離線合成 CSV）→ A 的單槽快取 `TwseDailyTableCache`
（注入假 fetch、注入時鐘）。全離線、無網路、無 sleep（時鐘一律注入）；兩邊皆為本分支既有 production 模組，本檔不改它們。

涵蓋：解析器列值（`dataclasses.astuple(OhlcvRow)`，精確 date／float）可存；dataclass／`tuple(rows)` 直接當列值被拒；peek 零網路；過期不回資料；
成功才存；失敗不覆蓋舊槽；原 `fetched_at` 不改寫；冷卻／單飛復原；P 的 SF-1（子類 `__iter__` 不被呼叫）；缺日／重複鍵拒存且保留舊槽；無 production caller。

R2（`fetch` 回傳 tuple 子類）已由 A 的窄修（1b6950e4）封閉，本檔以**正常負控**驗證（阻塞型子類不被迭代、單飛復原、`__class__` 偽裝亦拒…）。
仍屬已知殘餘（r10：列帳、真 cache 啟用前的安全阻塞，不阻本離線切片）：R1（全表走訪無總工作量預算）、R3（`rows` 為 Mapping 子類時其
`__iter__`／`items()` 仍會被執行）。以 `xfail(strict=True)` 釘住「期望行為」：日後修好會 XPASS→strict 失敗，提醒同步移除；另有說明性測試證實現況。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import pathlib
import threading
from collections.abc import Mapping
from types import MappingProxyType

import pytest

import src.data.stock.twse_daily_ohlcv as tw
from shared.fail_cooldown import FAIL_COOLDOWN_SEC
from shared.ttls import TTL_30MIN
from src.data.stock.stock_latest_ohlcv import STATE_OK, OhlcvRow
from src.services import twse_daily_table_cache as C
from src.services.twse_daily_table_cache import (
    CODE_AS_OF_INVALID, CODE_AS_OF_MISSING, CODE_FETCH_FAILED, CODE_ROWS_EMPTY, CODE_ROWS_INVALID, CODE_TABLE_INVALID,
    CODE_TOO_MANY_ROWS, FETCH_COOLDOWN, FETCH_FAILED, FETCH_IN_PROGRESS, FETCH_STORED, PEEK_EMPTY, PEEK_EXPIRED, PEEK_HIT,
    TwseDailyTableCache,
)

ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ8 = dt.timezone(dt.timedelta(hours=8))
NOW = dt.datetime(2026, 7, 1, 10, 0, tzinfo=TZ8)
TODAY = dt.date(2026, 7, 1)
HEADER = ["日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數"]


def _csv(code, *, close="130", vol="1234567", date_="2026-06-30") -> bytes:
    rows = [HEADER, [date_, code, "名稱", vol, "160000000", "130.5", "131", "129.5", close, "0.5", "5000"]]
    return ("\n".join(",".join(r) for r in rows) + "\n").encode("utf-8")


def _parsed(code="0050", **kw):
    r = tw.parse_twse_daily_ohlcv_csv(_csv(code, **kw), code, today=TODAY, fetched_at=None)
    assert r.state == STATE_OK
    return r


def _table(codes=("0050", "2330", "00631L")):
    """呼叫端「代號→列」組表（A 揭露：解析器只解單一代號，組表由呼叫端負責）；列值須先轉精確 tuple。"""
    out = {}
    for c in codes:
        r = _parsed(c)
        out[c] = dataclasses.astuple(r.rows[0])
    return out, _parsed(codes[0]).data_date


def _fetch_ok(rows=None, as_of=None):
    t, d = _table()
    box = {"n": 0}

    def f():
        box["n"] += 1
        return (t if rows is None else rows), (d if as_of is None else as_of)
    f.box = box
    return f


def _cache(**kw):
    return TwseDailyTableCache(**kw)


def _later(seconds, base=NOW):
    return base + dt.timedelta(seconds=seconds)


# ════════════════════════════════════════════════════════════════════
# 1. 解析器列值與快取的型別相容（A 的揭露）
# ════════════════════════════════════════════════════════════════════
class TestParserCompatibility:
    def test_astuple_of_the_parsers_ohlcvrow_has_exact_types_and_is_storable(self):
        row = _parsed().rows[0]
        assert type(row) is OhlcvRow
        tup = dataclasses.astuple(row)
        assert type(tup) is tuple and [type(x) for x in tup] == [dt.date, float, float, float, float, float]
        c = _cache()
        assert c.fetch_and_store(_fetch_ok(), NOW).status == FETCH_STORED
        hit = c.peek(NOW)
        assert hit.status == PEEK_HIT and hit.table.rows["0050"] == tup and hit.table.as_of == _parsed().data_date

    def test_a_dataclass_as_row_value_is_rejected_the_caller_must_convert_to_a_tuple_first(self):
        r = _parsed().rows[0]
        c = _cache()
        out = c.fetch_and_store(lambda: ({"0050": r}, r.date), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_ROWS_INVALID) and c.peek(NOW).status == PEEK_EMPTY

    def test_a_tuple_of_ohlcvrow_objects_is_rejected_too(self):
        rows = _parsed().rows
        out = _cache().fetch_and_store(lambda: ({"0050": tuple(rows)}, rows[0].date), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_ROWS_INVALID)

    def test_stored_rows_are_a_read_only_mapping_and_independent_of_the_callers_dict(self):
        t, d = _table()
        c = _cache()
        c.fetch_and_store(lambda: (t, d), NOW)
        stored = c.peek(NOW).table.rows
        assert isinstance(stored, MappingProxyType)
        with pytest.raises(TypeError):
            stored["0050"] = ()                                                     # type: ignore[index]
        t["0050"] = ("tampered",)
        assert stored["0050"] != ("tampered",)                                      # 呼叫端事後改 dict 不影響已存放的表

    def test_the_table_serves_any_symbol_from_one_stored_table(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        t = c.peek(NOW).table
        assert set(t.rows) == {"0050", "2330", "00631L"} and t.rows["00631L"][0] == _parsed("00631L").data_date


# ════════════════════════════════════════════════════════════════════
# 2. peek：只讀、零網路、過期不回資料
# ════════════════════════════════════════════════════════════════════
class TestPeek:
    def test_empty_peek_never_calls_fetch_and_never_changes_state(self):
        c = _cache()
        f = _fetch_ok()
        for _ in range(3):
            assert c.peek(NOW).status == PEEK_EMPTY
        assert f.box["n"] == 0 and c.fetch_and_store(f, NOW).status == FETCH_STORED     # peek 沒有啟動冷卻／單飛

    def test_hit_within_ttl_and_expired_at_the_ttl_boundary_without_returning_data(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        assert c.peek(_later(TTL_30MIN - 1)).status == PEEK_HIT
        exp = c.peek(_later(TTL_30MIN))
        assert exp.status == PEEK_EXPIRED and exp.table is None                       # 恰好等於 TTL＝過期；不回資料
        assert c.peek(_later(TTL_30MIN * 10)).table is None

    def test_expired_peek_never_auto_refetches(self):
        c = _cache()
        f = _fetch_ok()
        c.fetch_and_store(f, NOW)
        for k in range(5):
            c.peek(_later(TTL_30MIN + 1 + k))
        assert f.box["n"] == 1

    def test_clock_going_backwards_is_expired_not_fresh(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        r = c.peek(_later(-1))
        assert r.status == PEEK_EXPIRED and r.table is None

    def test_repeated_hits_return_the_same_original_fetched_at(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        a, b = c.peek(_later(10)).table, c.peek(_later(900)).table
        assert a.fetched_at == b.fetched_at == NOW.astimezone(dt.timezone.utc) and a.fetched_at.utcoffset() == dt.timedelta(0)

    def test_hit_is_not_freshness_of_the_data_date(self):
        c = _cache()
        old = dt.date(2020, 1, 2)
        t, _ = _table()
        c.fetch_and_store(lambda: (t, old), NOW)
        r = c.peek(NOW)
        assert r.status == PEEK_HIT and r.table.as_of == old                           # TTL 內的 HIT 仍可能是很舊的資料日；新鮮度由呼叫端判定

    @pytest.mark.parametrize("bad", [None, "2026-07-01", dt.datetime(2026, 7, 1, 10, 0), 5, dt.date(2026, 7, 1)])
    def test_naive_or_non_datetime_now_is_rejected_with_fixed_messages(self, bad):
        with pytest.raises(TypeError) as ei:
            _cache().peek(bad)                                                          # type: ignore[arg-type]
        assert str(ei.value) == C.MSG_NOW_TYPE


# ════════════════════════════════════════════════════════════════════
# 3. 成功才存；失敗不覆蓋舊槽；原 fetched_at 不改寫
# ════════════════════════════════════════════════════════════════════
def _boom():
    raise RuntimeError("SECRET_NEEDLE_9X /home/user/x.csv")


class _TupleSub(tuple):
    calls = 0

    def __iter__(self):
        type(self).calls += 1
        return super().__iter__()


class _StrSub(str):
    pass


class _DateSub(dt.date):
    pass


class _DupMap(Mapping):
    def __getitem__(self, k):
        return (1,)

    def __iter__(self):
        return iter(("a", "a"))

    def __len__(self):
        return 1


class _LiarMap(Mapping):
    def __getitem__(self, k):
        return (1,)

    def __iter__(self):
        return (f"k{i}" for i in range(10 ** 9))

    def __len__(self):
        return 1


class _RaisingMap(Mapping):
    def __getitem__(self, k):
        raise KeyError(k)

    def __iter__(self):
        raise RuntimeError("SECRET_NEEDLE_9X")

    def __len__(self):
        return 1


T0, D0 = _table()
BAD_CASES = [
    ("fetch raises", _boom, CODE_FETCH_FAILED),
    ("not a tuple", lambda: [T0, D0], CODE_TABLE_INVALID),
    ("wrong length", lambda: (T0,), CODE_TABLE_INVALID),
    ("none", lambda: None, CODE_TABLE_INVALID),
    ("as_of missing", lambda: (T0, None), CODE_AS_OF_MISSING),
    ("as_of datetime", lambda: (T0, dt.datetime(2026, 6, 30)), CODE_AS_OF_INVALID),
    ("as_of str", lambda: (T0, "2026-06-30"), CODE_AS_OF_INVALID),
    ("as_of date subclass", lambda: (T0, _DateSub(2026, 6, 30)), CODE_AS_OF_INVALID),
    ("rows not mapping", lambda: ([("0050", (1,))], D0), CODE_ROWS_INVALID),
    ("rows empty", lambda: ({}, D0), CODE_ROWS_EMPTY),
    ("mutable list value", lambda: ({"0050": [1, 2]}, D0), CODE_ROWS_INVALID),
    ("mutable dict value", lambda: ({"0050": {"a": 1}}, D0), CODE_ROWS_INVALID),
    ("empty key", lambda: ({"": (1,)}, D0), CODE_ROWS_INVALID),
    ("non-str key", lambda: ({50: (1,)}, D0), CODE_ROWS_INVALID),
    ("str-subclass key", lambda: ({_StrSub("0050"): (1,)}, D0), CODE_ROWS_INVALID),
    ("tuple-subclass value", lambda: ({"0050": _TupleSub((1,))}, D0), CODE_ROWS_INVALID),
    ("duplicate-key mapping", lambda: (_DupMap(), D0), CODE_ROWS_INVALID),
    ("raising mapping", lambda: (_RaisingMap(), D0), CODE_TABLE_INVALID),
]


class TestOnlySuccessIsStored:
    @pytest.mark.parametrize("name,fetch,code", BAD_CASES, ids=[b[0] for b in BAD_CASES])
    def test_every_bad_result_is_a_fixed_code_and_nothing_is_stored(self, name, fetch, code):
        c = _cache()
        out = c.fetch_and_store(fetch, NOW)
        assert (out.status, out.code) == (FETCH_FAILED, code), name
        assert c.peek(NOW).status == PEEK_EMPTY
        assert "SECRET_NEEDLE_9X" not in repr(out) and "/home" not in repr(out)

    @pytest.mark.parametrize("name,fetch,code", BAD_CASES, ids=[b[0] for b in BAD_CASES])
    def test_a_failed_refresh_keeps_the_old_slot_and_its_original_fetched_at(self, name, fetch, code):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        before = c.peek(NOW).table
        out = c.fetch_and_store(fetch, _later(FAIL_COOLDOWN_SEC + 1))
        assert out.status == FETCH_FAILED and out.code == code
        after = c.peek(_later(FAIL_COOLDOWN_SEC + 1)).table
        assert after is before or after == before
        assert after.fetched_at == NOW.astimezone(dt.timezone.utc)                    # 失敗不改寫原 fetched_at；新鮮度仍以舊時間計

    def test_too_many_rows_is_rejected_by_the_capacity_limit_and_keeps_the_old_slot(self):
        c = _cache(max_rows=3)
        assert c.fetch_and_store(_fetch_ok(), NOW).status == FETCH_STORED               # 3 列剛好等於上限
        big = {f"{1000 + i}": (1,) for i in range(4)}
        out = c.fetch_and_store(lambda: (big, D0), _later(FAIL_COOLDOWN_SEC + 1))
        assert (out.status, out.code) == (FETCH_FAILED, CODE_TOO_MANY_ROWS) and set(c.peek(NOW).table.rows) == {"0050", "2330", "00631L"}

    def test_a_lying_len_cannot_bypass_the_row_limit_or_hang_validation(self):
        c = _cache(max_rows=5)
        out = c.fetch_and_store(lambda: (_LiarMap(), D0), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_TOO_MANY_ROWS)

    def test_duplicate_key_mapping_is_rejected_and_the_old_slot_is_kept(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        out = c.fetch_and_store(lambda: (_DupMap(), D0), _later(FAIL_COOLDOWN_SEC + 1))
        assert (out.status, out.code) == (FETCH_FAILED, CODE_ROWS_INVALID) and len(c.peek(NOW).table.rows) == 3

    def test_missing_as_of_is_refused_never_replaced_by_the_fetch_time(self):
        c = _cache()
        out = c.fetch_and_store(lambda: (T0, None), NOW)
        assert out.code == CODE_AS_OF_MISSING and c.peek(NOW).status == PEEK_EMPTY

    def test_a_successful_refresh_replaces_the_slot_and_only_then_updates_fetched_at(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        later = _later(FAIL_COOLDOWN_SEC + 5)
        new_tbl = {"0050": dataclasses.astuple(_parsed("0050", close="131").rows[0])}
        assert c.fetch_and_store(lambda: (new_tbl, D0), later).status == FETCH_STORED
        t = c.peek(later).table
        assert set(t.rows) == {"0050"} and t.fetched_at == later.astimezone(dt.timezone.utc)

    def test_fetched_at_is_the_submit_start_now_not_a_clock_read_by_the_cache(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), dt.datetime(2026, 7, 1, 2, 0, tzinfo=dt.timezone.utc))
        assert c.peek(dt.datetime(2026, 7, 1, 2, 1, tzinfo=dt.timezone.utc)).table.fetched_at == dt.datetime(2026, 7, 1, 2, 0, tzinfo=dt.timezone.utc)


# ════════════════════════════════════════════════════════════════════
# 4. 冷卻／單飛／復原
# ════════════════════════════════════════════════════════════════════
class TestCooldownAndSingleFlight:
    def test_any_attempt_starts_the_global_cooldown_even_a_failed_one(self):
        c = _cache()
        n = {"k": 0}

        def f():
            n["k"] += 1
            raise RuntimeError("x")
        assert c.fetch_and_store(f, NOW).code == CODE_FETCH_FAILED
        assert c.fetch_and_store(f, _later(1)).status == FETCH_COOLDOWN and n["k"] == 1       # 冷卻中不再打上游
        assert c.fetch_and_store(f, _later(FAIL_COOLDOWN_SEC - 0.5)).status == FETCH_COOLDOWN
        assert c.fetch_and_store(f, _later(FAIL_COOLDOWN_SEC)).status == FETCH_FAILED and n["k"] == 2   # 恰好等於冷卻秒數＝可再試

    def test_a_fresh_hit_does_not_bypass_cooldown_for_a_repeated_submit(self):
        c = _cache()
        f = _fetch_ok()
        c.fetch_and_store(f, NOW)
        assert c.fetch_and_store(f, _later(5)).status == FETCH_COOLDOWN and f.box["n"] == 1

    def test_clock_going_backwards_is_treated_as_still_cooling_down(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        f = _fetch_ok()
        assert c.fetch_and_store(f, _later(-100)).status == FETCH_COOLDOWN and f.box["n"] == 0

    def test_single_flight_second_caller_gets_in_progress_without_calling_fetch(self):
        c = _cache()
        gate, started = threading.Event(), threading.Event()
        second = _fetch_ok()

        def slow():
            started.set()
            assert gate.wait(5)
            return T0, D0
        res = {}
        th = threading.Thread(target=lambda: res.setdefault("a", c.fetch_and_store(slow, NOW)))
        th.start()
        assert started.wait(5)
        assert c.fetch_and_store(second, _later(1)).status == FETCH_IN_PROGRESS and second.box["n"] == 0
        assert c.peek(NOW).status == PEEK_EMPTY                                       # 進行中 peek 仍零網路、不阻塞
        gate.set()
        th.join(5)
        assert res["a"].status == FETCH_STORED and c.peek(NOW).status == PEEK_HIT

    def test_the_in_flight_flag_is_cleared_after_every_kind_of_exit(self):
        for fetch in (_boom, lambda: None, lambda: (T0, None)):
            c = _cache()
            c.fetch_and_store(fetch, NOW)
            assert c.fetch_and_store(_fetch_ok(), _later(FAIL_COOLDOWN_SEC + 1)).status == FETCH_STORED     # 不是 IN_PROGRESS：旗標已復原

    def test_a_base_exception_is_not_swallowed_and_still_clears_the_flag_and_starts_cooldown(self):
        c = _cache()

        def interrupted():
            raise KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            c.fetch_and_store(interrupted, NOW)
        f = _fetch_ok()
        assert c.fetch_and_store(f, _later(1)).status == FETCH_COOLDOWN and f.box["n"] == 0
        assert c.fetch_and_store(f, _later(FAIL_COOLDOWN_SEC)).status == FETCH_STORED

    def test_validation_stage_base_exception_propagates_and_flag_is_cleared(self):
        class Boom(Mapping):
            def __getitem__(self, k):
                raise KeyError(k)

            def __iter__(self):
                raise KeyboardInterrupt

            def __len__(self):
                return 1
        c = _cache()
        with pytest.raises(KeyboardInterrupt):
            c.fetch_and_store(lambda: (Boom(), D0), NOW)
        assert c.fetch_and_store(_fetch_ok(), _later(FAIL_COOLDOWN_SEC)).status == FETCH_STORED

    def test_bad_now_is_rejected_before_any_upstream_call_and_does_not_start_cooldown(self):
        c = _cache()
        f = _fetch_ok()
        for bad in (None, dt.datetime(2026, 7, 1), "x"):
            with pytest.raises(TypeError):
                c.fetch_and_store(f, bad)                                               # type: ignore[arg-type]
        assert f.box["n"] == 0 and c.fetch_and_store(f, NOW).status == FETCH_STORED

    def test_non_callable_fetch_is_a_fixed_typeerror(self):
        with pytest.raises(TypeError) as ei:
            _cache().fetch_and_store("x", NOW)                                          # type: ignore[arg-type]
        assert str(ei.value) == C.MSG_FETCH_TYPE

    def test_constructor_rejects_cooldown_not_below_ttl_and_non_positive_numbers(self):
        for kw in (dict(ttl_s=10, cooldown_s=10), dict(ttl_s=10, cooldown_s=11), dict(ttl_s=0), dict(cooldown_s=-1),
                   dict(max_rows=0), dict(ttl_s=True)):
            with pytest.raises(ValueError):
                TwseDailyTableCache(**kw)
        assert C.TABLE_TTL_S == TTL_30MIN and C.COOLDOWN_S == FAIL_COOLDOWN_SEC            # 沿用既有 SSOT，不內嵌數字


# ════════════════════════════════════════════════════════════════════
# 5. P 的 SF-1：子類 __iter__ 不被呼叫（驗證前以精確型別拒絕）
# ════════════════════════════════════════════════════════════════════
class TestSubclassIterationNeverRuns:
    def test_tuple_subclass_row_value_is_rejected_with_zero_iter_calls(self):
        _TupleSub.calls = 0
        out = _cache().fetch_and_store(lambda: ({"0050": _TupleSub((1, 2))}, D0), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_ROWS_INVALID) and _TupleSub.calls == 0

    def test_nested_tuple_subclass_is_rejected_with_zero_iter_calls(self):
        _TupleSub.calls = 0
        out = _cache().fetch_and_store(lambda: ({"0050": (1, (_TupleSub((2,)),))}, D0), NOW)
        assert out.code == CODE_ROWS_INVALID and _TupleSub.calls == 0

    def test_frozenset_subclass_and_int_str_date_subclasses_are_rejected(self):
        class FS(frozenset):
            pass

        class I(int):
            pass
        for v in (FS({1}), I(3), _StrSub("x"), _DateSub(2026, 1, 1), True.__class__ and I(True)):
            assert _cache().fetch_and_store(lambda v=v: ({"0050": (v,)}, D0), NOW).code == CODE_ROWS_INVALID

    def test_after_a_rejected_subclass_attempt_the_cache_recovers(self):
        c = _cache()
        c.fetch_and_store(lambda: ({"0050": _TupleSub((1,))}, D0), NOW)
        assert c.fetch_and_store(_fetch_ok(), _later(FAIL_COOLDOWN_SEC)).status == FETCH_STORED

    def test_element_count_and_depth_limits_are_enforced_before_iterating(self):
        wide = tuple(range(C.MAX_ROW_ELEMENTS + 1))
        deep = (1,)
        for _ in range(C.MAX_VALUE_DEPTH + 2):
            deep = (deep,)
        for v in (wide, deep):
            assert _cache().fetch_and_store(lambda v=v: ({"0050": v}, D0), NOW).code == CODE_ROWS_INVALID
        def nest(k):
            v = (1,)
            for _ in range(k):
                v = (v,)
            return v
        assert _cache().fetch_and_store(lambda: ({"0050": nest(C.MAX_VALUE_DEPTH - 1)}, D0), NOW).status == FETCH_STORED   # 邊界：恰在上限
        assert _cache().fetch_and_store(lambda: ({"0050": nest(C.MAX_VALUE_DEPTH)}, D0), NOW).code == CODE_ROWS_INVALID     # 多一層即拒
        assert _cache().fetch_and_store(lambda: ({"0050": tuple(range(C.MAX_ROW_ELEMENTS))}, D0), NOW).status == FETCH_STORED


# ════════════════════════════════════════════════════════════════════
# 6. R2 已封閉（正常負控）；R1／R3 已知殘餘（xfail 追蹤）；數值字面釘住
# ════════════════════════════════════════════════════════════════════
class _CountingTuple(tuple):
    calls = 0
    len_calls = 0

    def __iter__(self):
        type(self).calls += 1
        return super().__iter__()

    def __len__(self):
        type(self).len_calls += 1
        return super().__len__()


class _BlockingTuple(tuple):
    """若被迭代就阻塞（模擬卡住單飛）；測試以 Event 逾時兜底，不會真的卡住。"""
    gate = None
    entered = 0

    def __iter__(self):
        type(self).entered += 1
        type(self).gate.wait(2)
        return super().__iter__()


class _SpoofTuple:
    """`isinstance(x, tuple)` 會是 True 的偽裝物件（`__class__` 說謊），但 `type(x)` 不是 tuple。"""
    iter_calls = 0

    @property
    def __class__(self):                                                                  # type: ignore[override]
        return tuple

    def __iter__(self):
        type(self).iter_calls += 1
        return iter((T0, D0))

    def __len__(self):
        return 2



class TestFetchReturnMustBeExactTuple:
    def test_a_blocking_tuple_subclass_is_rejected_without_being_iterated_and_single_flight_recovers(self):
        _BlockingTuple.gate = threading.Event()
        _BlockingTuple.entered = 0
        c = _cache()
        out = c.fetch_and_store(lambda: _BlockingTuple((T0, D0)), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_TABLE_INVALID) and _BlockingTuple.entered == 0
        assert c.fetch_and_store(_fetch_ok(), _later(FAIL_COOLDOWN_SEC)).status == FETCH_STORED          # 單飛已復原，過冷卻可成功

    def test_a_tuple_subclass_has_neither_iter_nor_len_called(self):
        _CountingTuple.calls = _CountingTuple.len_calls = 0
        out = _cache().fetch_and_store(lambda: _CountingTuple((T0, D0)), NOW)
        assert out.code == CODE_TABLE_INVALID and _CountingTuple.calls == 0 and _CountingTuple.len_calls == 0

    def test_a_spoofed___class__object_is_rejected_and_never_iterated(self):
        spoof = _SpoofTuple()
        assert isinstance(spoof, tuple) and type(spoof) is not tuple
        _SpoofTuple.iter_calls = 0
        out = _cache().fetch_and_store(lambda: spoof, NOW)
        assert out.code == CODE_TABLE_INVALID and _SpoofTuple.iter_calls == 0

    @pytest.mark.parametrize("name,make", [
        ("namedtuple", lambda: __import__("collections").namedtuple("P", "rows as_of")(T0, D0)),
        ("list", lambda: [T0, D0]), ("dict", lambda: {"rows": T0, "as_of": D0}), ("none", lambda: None),
        ("generator", lambda: (x for x in (T0, D0))), ("set", lambda: {1, 2}), ("str", lambda: "ab"), ("bytes", lambda: b"ab"),
        ("len0", lambda: ()), ("len1", lambda: (T0,)), ("len3", lambda: (T0, D0, 1)), ("frozenset", lambda: frozenset({1, 2})),
    ], ids=lambda x: x if isinstance(x, str) else None)
    def test_every_non_exact_two_tuple_is_table_invalid(self, name, make):
        c = _cache()
        out = c.fetch_and_store(make, NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_TABLE_INVALID), name
        assert c.peek(NOW).status == PEEK_EMPTY

    def test_a_rejected_return_starts_the_cooldown_keeps_the_old_slot_and_its_fetched_at(self):
        c = _cache()
        c.fetch_and_store(_fetch_ok(), NOW)
        before = c.peek(NOW).table
        late = _later(FAIL_COOLDOWN_SEC + 1)
        assert c.fetch_and_store(lambda: _CountingTuple((T0, D0)), late).code == CODE_TABLE_INVALID
        probe = _fetch_ok()
        assert c.fetch_and_store(probe, _later(FAIL_COOLDOWN_SEC + 2)).status == FETCH_COOLDOWN and probe.box["n"] == 0
        assert c.peek(late).table == before and c.peek(late).table.fetched_at == NOW.astimezone(dt.timezone.utc)

    def test_the_exact_rows_as_of_tuple_is_still_stored(self):
        c = _cache()
        out = c.fetch_and_store(lambda: (T0, D0), NOW)
        assert out.status == FETCH_STORED and set(c.peek(NOW).table.rows) == set(T0)


class _DictSub(dict):
    items_calls = 0

    def items(self):
        type(self).items_calls += 1
        return super().items()


class TestKnownResiduals:
    """R1／R3：真 cache 啟用前的安全阻塞（r10 列帳，不阻離線切片）；xfail(strict) 釘住期望行為，修好時 XPASS 會失敗以提醒移除。"""

    def test_r3_current_behavior_documented_a_mapping_subclass_rows_has_its_items_executed(self):
        _DictSub.items_calls = 0
        out = _cache().fetch_and_store(lambda: (_DictSub(T0), D0), NOW)
        assert out.status == FETCH_STORED and _DictSub.items_calls >= 1                   # 現況：子類的 items() 會被執行（阻塞型子類可卡單飛）

    @pytest.mark.xfail(strict=True, reason="R3（#1199 c7281105117／A c7280200285 SF-1）：rows 為 Mapping 子類時其 __iter__／items() 仍被執行；期望限定精確 dict／MappingProxyType 或不呼叫使用者迭代")
    def test_r3_desired_a_mapping_subclass_rows_is_rejected_without_executing_its_iteration(self):
        _DictSub.items_calls = 0
        out = _cache().fetch_and_store(lambda: (_DictSub(T0), D0), NOW)
        assert out.status == FETCH_FAILED and out.code == CODE_ROWS_INVALID and _DictSub.items_calls == 0

    def test_r1_current_behavior_documented_limits_are_per_level_only(self):
        """說明性：單層寬度與深度各有上限，但沒有「整表節點總預算」；共享子物件可讓走訪量隨 寬度^深度 成長（A 實測 64 寬×4 深＝3.96 秒；此處只驗小規模被接受）。"""
        leaf = tuple(range(8))
        v = leaf
        for _ in range(3):
            v = tuple(v for _ in range(8))                                               # 8 寬×3 層共享：視覺上是 512 個葉
        assert _cache().fetch_and_store(lambda: ({"0050": v}, D0), NOW).status == FETCH_STORED

    @pytest.mark.xfail(strict=True, reason="R1（A 已揭露）：無整表總工作量預算；期望共享巢狀（64 寬×3 層＝262144 節點）被拒")
    def test_r1_desired_a_shared_nested_row_exceeding_a_total_budget_is_rejected(self):
        v = tuple(range(64))
        for _ in range(2):
            v = tuple(v for _ in range(64))
        out = _cache().fetch_and_store(lambda: ({"0050": v}, D0), NOW)
        assert out.status == FETCH_FAILED


class TestLiteralLimitsAndTimestamps:
    """QA SF-2：以字面值釘住上限（相對常數的邊界測試抓不到常數本身被改大）；fetched_at 微秒保留（現行行為）。"""

    def test_named_limits_are_pinned_to_literal_values(self):
        assert C.MAX_ROW_ELEMENTS == 64 and C.MAX_TABLE_ROWS == 10000 and C.MAX_VALUE_DEPTH == 4

    def test_a_row_value_with_64_elements_is_stored_and_65_is_rejected(self):
        assert _cache().fetch_and_store(lambda: ({"0050": tuple(range(64))}, D0), NOW).status == FETCH_STORED
        out = _cache().fetch_and_store(lambda: ({"0050": tuple(range(65))}, D0), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_ROWS_INVALID)

    def test_a_table_with_10000_rows_is_stored_and_10001_is_rejected(self):
        ok = {f"{i:05d}": (i,) for i in range(10000)}
        assert _cache().fetch_and_store(lambda: (ok, D0), NOW).status == FETCH_STORED
        big = dict(ok)
        big["99999"] = (1,)
        out = _cache().fetch_and_store(lambda: (big, D0), NOW)
        assert (out.status, out.code) == (FETCH_FAILED, CODE_TOO_MANY_ROWS)

    def test_fetched_at_keeps_microseconds_and_the_original_offset_is_converted_to_utc(self):
        now = dt.datetime(2026, 7, 1, 10, 0, 0, 123456, tzinfo=TZ8)
        c = _cache()
        c.fetch_and_store(_fetch_ok(), now)
        got = c.peek(now).table.fetched_at
        assert got.microsecond == 123456 and got == now.astimezone(dt.timezone.utc) and got.utcoffset() == dt.timedelta(0)


# ════════════════════════════════════════════════════════════════════
# 7. 無 production caller
# ════════════════════════════════════════════════════════════════════
class TestNoProductionCaller:
    NAMES = ("twse_daily_table_cache", "TwseDailyTableCache")

    @staticmethod
    def _files():
        for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools"):
            d = ROOT / base
            if d.is_dir():
                yield from d.rglob("*.py")
        yield from (p for p in ROOT.glob("*.py") if p.is_file())

    def test_no_production_file_mentions_it(self):
        own = (ROOT / "src" / "services" / "twse_daily_table_cache.py").resolve()
        hits = [p.relative_to(ROOT).as_posix() for p in self._files()
                if p.resolve() != own and any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES)]
        assert hits == []

    def test_no_import_of_it_by_ast_in_src_shared_scripts_or_app_files(self):
        for p in self._files():
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8", errors="replace"))):
                mods = ([a.name for a in n.names] if isinstance(n, ast.Import)
                        else [(n.module or "")] + [f"{n.module}.{a.name}" for a in n.names] if isinstance(n, ast.ImportFrom) else [])
                assert not [m for m in mods if "twse_daily_table_cache" in m], p

    def test_workflows_and_export_script_do_not_reference_it(self):
        for p in list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]:
            if p.is_file():
                assert not any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES), p.name

    def test_the_module_imports_no_network_streamlit_session_or_clock_modules(self):
        tree = ast.parse((ROOT / "src" / "services" / "twse_daily_table_cache.py").read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        assert not {m.split(".")[0] for m in mods} & {"streamlit", "requests", "os", "time", "logging", "socket", "urllib", "http", "sys", "random"}
        assert not [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in {"now", "utcnow", "today", "monotonic", "time"}]
