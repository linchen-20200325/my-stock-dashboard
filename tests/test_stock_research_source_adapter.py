"""`src/services/stock_research_source_adapter.build_stock_research_source_pack` 的離線測試（R23.73）。

全離線：只用合成的 `StockLatestOhlcv`（直接以 dataclass 建構）；不呼叫 `fetch_stock_latest_ohlcv`／`finmind_get`、不連網、
不讀本機檔、不讀環境變數。`today` 一律顯式注入。
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.services.stock_research_source_adapter as ad
from shared.staleness import STALE_DAYS_DAILY, expected_latest_trading_day
from src.data.stock.stock_latest_ohlcv import (
    ALL_STATES,
    ERR_FETCH_EXCEPTION,
    ERR_INVALID_DATA,
    ERR_INVALID_SYMBOL,
    ERR_NO_DATA,
    STATE_FETCH_FAILED,
    STATE_INVALID_DATA,
    STATE_INVALID_SYMBOL,
    STATE_NO_DATA,
    STATE_OK,
    OhlcvRow,
    StockLatestOhlcv,
)

ROOT = Path(__file__).resolve().parent.parent
AD_PATH = ROOT / "src" / "services" / "stock_research_source_adapter.py"
TODAY = date(2026, 7, 1)                       # 週三
END = date(2026, 6, 30)
FETCHED = datetime(2026, 6, 30, 9, 30, tzinfo=timezone.utc)
SRC = "FinMind:TaiwanStockPrice:raw_http"
TEXT_FACTS_FAILED = ad.MSG_FACTS_FAILED


# ── 合成輸入 ─────────────────────────────────────────────────────────────
def _rows(n: int, end: date = END, volume_all: float | None = None, volume_last: float | None = None):
    out = []
    for i in range(n):
        vol = 1000.0 + i if volume_all is None else volume_all
        if volume_last is not None and i == n - 1:
            vol = volume_last
        out.append(OhlcvRow(end - timedelta(days=n - 1 - i), 100.0 + i, 102.0 + i, 99.0 + i, 101.0 + i, vol))
    return tuple(out)


def _ok(n: int = 30, *, symbol: str = "0050", end: date = END, fetched_at=FETCHED, source: str = SRC,
        volume_all=None, volume_last=None, authenticated: bool = False) -> StockLatestOhlcv:
    rows = _rows(n, end, volume_all, volume_last)
    return StockLatestOhlcv(state=STATE_OK, symbol=symbol, rows=rows, latest=rows[-1], as_of=rows[-1].date,
                            fetched_at=fetched_at, source=source, authenticated=authenticated, error_code=None,
                            reasons=(), n_rows=n)


def _fail(state: str, error_code: str | None, reasons: tuple[str, ...] = (), symbol: str | None = "0050",
          fetched_at=FETCHED, source: str = SRC) -> StockLatestOhlcv:
    return StockLatestOhlcv(state=state, symbol=symbol, rows=(), latest=None, as_of=None, fetched_at=fetched_at,
                            source=source, authenticated=False, error_code=error_code, reasons=reasons, n_rows=0)


def _pack(result=None, **kw):
    kw.setdefault("today", TODAY)
    return ad.build_stock_research_source_pack(_ok() if result is None else result, **kw)


NOT_OK_CASES = [
    (STATE_NO_DATA, ERR_NO_DATA, (), "0050"),
    (STATE_FETCH_FAILED, ERR_FETCH_EXCEPTION, (), "0050"),
    (STATE_INVALID_SYMBOL, ERR_INVALID_SYMBOL, (), None),
    (STATE_INVALID_DATA, ERR_INVALID_DATA, ("close_missing", "date_in_future"), "0050"),
]


def _expected_for(n: int) -> dict:
    """獨立算術（pandas），與 `_rows` 的合成公式對帳。"""
    import pandas as pd
    i = pd.Series(range(n), dtype="float64")
    close, high, low, vol = 101 + i, 102 + i, 99 + i, 1000 + i
    out = {"close": float(close.iloc[-1])}
    for w in (5, 20, 60, 120, 240):
        out[f"ma{w}"] = float(close.rolling(w).mean().iloc[-1]) if n >= w else None
    out["bias20_pct"] = float((close.iloc[-1] / close.rolling(20).mean().iloc[-1] - 1) * 100) if n >= 21 else None
    out["volume_ratio5"] = float(vol.iloc[-1] / vol.iloc[-6:-1].mean()) if n >= 6 else None
    out["support_20d"] = float(low.iloc[-20:].min()) if n >= 5 else None
    out["resistance_20d"] = float(high.iloc[-20:].max()) if n >= 5 else None
    out["support_resistance_bars"] = min(n, 20) if n >= 5 else None
    return out


# ═══ OK 路徑 ═══════════════════════════════════════════════════════════
class TestOkPath:
    @pytest.mark.parametrize("n", [260, 241, 240, 30, 21, 20, 6, 5])
    def test_fields_match_independent_arithmetic(self, n):
        p, e = _pack(_ok(n)), _expected_for(n)
        assert p.state == STATE_OK and p.bar_count == n and p.as_of == END and p.error_code is None and p.reasons == ()
        assert p.first_date == END - timedelta(days=n - 1)
        assert p.close == pytest.approx(e["close"], abs=1e-4)
        ma = dict(p.ma)
        assert sorted(ma) == [5, 20, 60, 120, 240]
        for w in (5, 20, 60, 120, 240):
            if e[f"ma{w}"] is None:
                assert ma[w] is None, (n, w)
            else:
                assert ma[w] == pytest.approx(e[f"ma{w}"], abs=1e-3), (n, w)
        assert (p.ma20, p.ma240) == (ma[20], ma[240])
        for key in ("bias20_pct", "volume_ratio5", "support_20d", "resistance_20d", "support_resistance_bars"):
            got, exp = getattr(p, key), e[key]
            if exp is None:
                assert got is None, (n, key)
            else:
                assert got == pytest.approx(exp, abs=1e-2), (n, key)

    def test_short_sequence_missing_are_none_not_zero(self):
        p = _pack(_ok(5))
        assert p.ma20 is None and p.ma240 is None and p.bias20_pct is None and p.volume_ratio5 is None
        assert dict(p.ma)[5] is not None and p.support_resistance_bars == 5

    def test_ma240_missing_until_240_bars(self):
        assert _pack(_ok(239)).ma240 is None and _pack(_ok(240)).ma240 is not None

    def test_real_zero_volume_is_zero_not_missing(self):
        p = _pack(_ok(30, volume_last=0.0))
        assert p.volume_ratio5 == 0.0 and p.volume_ratio5 is not None

    def test_f1_overflowing_volume_gives_none_ratio(self):
        p = _pack(_ok(30, volume_all=1.7e308))
        assert p.state == STATE_OK and p.volume_ratio5 is None and p.ma20 is not None

    @pytest.mark.parametrize("symbol", ["0050", "00631L", "2330", "0056"])
    def test_symbol_kept_verbatim_including_leading_zero(self, symbol):
        assert _pack(_ok(30, symbol=symbol)).symbol == symbol

    def test_as_of_fetched_at_source_passthrough(self):
        p = _pack(_ok(30, fetched_at=FETCHED, source="X:src"))
        assert (p.as_of, p.fetched_at, p.source) == (END, FETCHED, "X:src") and p.fetched_at is FETCHED

    def test_fetched_at_none_is_kept_none_not_invented(self):
        assert _pack(_ok(30, fetched_at=None)).fetched_at is None

    def test_fetched_at_is_never_replaced_by_as_of_or_today(self):
        p = _pack(_ok(30, fetched_at=None))
        assert p.fetched_at is None and p.fetched_at != p.as_of

    def test_limitations_passed_through_verbatim(self):
        from src.compute.strategy.stock_research_facts import build_stock_research_facts
        from src.data.stock.stock_latest_ohlcv import to_bars_frame
        r = _ok(30)
        facts = build_stock_research_facts(to_bars_frame(r), as_of=r.as_of, basis_verified=False)
        p = _pack(r)
        assert p.limitations == tuple(facts.limitations) and p.limitations and isinstance(p.limitations, tuple)
        assert any("未驗證" in s for s in p.limitations)

    def test_input_is_not_mutated(self):
        r = _ok(30)
        before = repr(r)
        _pack(r)
        assert repr(r) == before

    def test_deterministic_and_value_equal(self):
        a, b = _pack(_ok(60)), _pack(_ok(60))
        assert a == b and hash(a) == hash(b) and repr(a) == repr(b)

    def test_frozen(self):
        p = _pack()
        with pytest.raises(dataclasses.FrozenInstanceError):
            p.state = "x"                                              # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            p.price_basis_verified = True                              # type: ignore[misc]

    def test_pack_has_no_raw_rows_or_token_related_fields(self):
        names = {f.name for f in dataclasses.fields(ad.StockResearchSourcePack)}
        for forbidden in ("rows", "latest", "authenticated", "token", "n_rows", "path", "filename"):
            assert forbidden not in names


# ═══ 非 OK：不假成功 ═══════════════════════════════════════════════════════
class TestNotOkIsNeverFakedAsSuccess:
    @pytest.mark.parametrize("state,code,reasons,symbol", NOT_OK_CASES)
    def test_state_code_reasons_kept_and_facts_empty(self, state, code, reasons, symbol):
        p = _pack(_fail(state, code, reasons, symbol))
        assert (p.state, p.error_code, p.reasons, p.symbol) == (state, code, reasons, symbol)
        assert p.as_of is None and p.fetched_at == FETCHED and p.source == SRC
        for v in (p.price_basis, p.first_date, p.close, p.rsi14, p.volume_ratio5, p.bias20_pct, p.overextension_level,
                  p.overheated, p.support_20d, p.resistance_20d, p.support_resistance_bars, p.staleness_days):
            assert v is None
        assert p.ma == () and p.limitations == () and p.bar_count == 0
        assert p.freshness == ad.FRESHNESS_UNKNOWN and p.price_basis_verified is False
        assert p.ma20 is None and p.ma240 is None

    def test_missing_error_code_stays_none_never_invented(self):
        p = _pack(_fail(STATE_NO_DATA, None))
        assert p.error_code is None and p.reasons == ()

    def test_nothing_is_zero(self):
        for state, code, reasons, symbol in NOT_OK_CASES:
            p = _pack(_fail(state, code, reasons, symbol))
            for f in dataclasses.fields(p):
                v = getattr(p, f.name)
                assert not (isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0 and f.name != "bar_count"), f.name

    def test_unknown_state_string_is_passed_through_and_never_computed(self):
        r = dataclasses.replace(_ok(30), state="weird_state")
        p = _pack(r)
        assert p.state == "weird_state" and p.close is None and p.ma == () and p.freshness == ad.FRESHNESS_UNKNOWN

    def test_ok_flag_in_other_fields_does_not_resurrect_a_failed_state(self):
        r = dataclasses.replace(_ok(30), state=STATE_FETCH_FAILED, error_code=ERR_FETCH_EXCEPTION)
        p = _pack(r)
        assert p.state == STATE_FETCH_FAILED and p.bar_count == 0 and p.close is None

    def test_basis_flag_true_does_not_make_a_failure_verified(self):
        p = _pack(_fail(STATE_NO_DATA, ERR_NO_DATA), basis_verified=True)
        assert p.price_basis_verified is False and p.price_basis is None

    def test_every_known_state_is_covered(self):
        assert set(ALL_STATES) == {STATE_OK} | {c[0] for c in NOT_OK_CASES}

    def test_facts_builder_is_not_called_for_non_ok(self, monkeypatch):
        monkeypatch.setattr(ad, "build_stock_research_facts", lambda *a, **k: pytest.fail("facts built for non-OK"))
        monkeypatch.setattr(ad, "to_bars_frame", lambda *a, **k: pytest.fail("bars built for non-OK"))
        for state, code, reasons, symbol in NOT_OK_CASES:
            _pack(_fail(state, code, reasons, symbol))

    def test_pack_constructor_refuses_facts_on_a_failed_state(self):
        p = _pack(_fail(STATE_NO_DATA, ERR_NO_DATA))
        kw = {f.name: getattr(p, f.name) for f in dataclasses.fields(p)}
        for bad in ({"close": 0.0}, {"bar_count": 5}, {"ma": ((5, 1.0),)}, {"limitations": ("x",)},
                    {"freshness": ad.FRESHNESS_FRESH}, {"price_basis_verified": True}, {"volume_ratio5": 0.0}):
            with pytest.raises(ValueError):
                ad.StockResearchSourcePack(**{**kw, **bad})


# ═══ basis_verified ═══════════════════════════════════════════════════════
class TestBasisVerified:
    def test_signature_keyword_only_default_false_no_true_default(self):
        sig = inspect.signature(ad.build_stock_research_source_pack)
        assert list(sig.parameters) == ["result", "today", "basis_verified"]
        p = sig.parameters["basis_verified"]
        assert p.kind is inspect.Parameter.KEYWORD_ONLY and p.default is False
        assert sig.parameters["today"].kind is inspect.Parameter.KEYWORD_ONLY and sig.parameters["today"].default is p.empty

    def test_default_path_is_unverified_declared(self):
        p = _pack()
        assert p.price_basis_verified is False and p.price_basis == "unadjusted_declared"

    def test_explicit_true_is_allowed_only_when_the_caller_says_so(self):
        p = _pack(basis_verified=True)
        assert p.price_basis_verified is True and p.price_basis == "unadjusted"

    @pytest.mark.parametrize("bad", [0, 1, None, "True", "", 1.0, [], object()])
    def test_non_bool_fails_closed(self, bad):
        with pytest.raises(TypeError) as ei:
            _pack(basis_verified=bad)
        assert str(ei.value) == ad.MSG_BASIS_TYPE

    def test_numpy_bool_is_rejected(self):
        np = pytest.importorskip("numpy")
        with pytest.raises(TypeError):
            _pack(basis_verified=np.bool_(False))

    def test_spy_proves_keyword_pass_through_false_by_default(self, monkeypatch):
        calls = []
        real = ad.build_stock_research_facts

        def spy(*a, **k):
            calls.append((a, k))
            return real(*a, **k)

        monkeypatch.setattr(ad, "build_stock_research_facts", spy)
        _pack()
        _pack(basis_verified=True)
        assert len(calls) == 2
        for (args, kw), expected in zip(calls, (False, True)):
            assert len(args) == 1 and kw["basis_verified"] is expected and kw["as_of"] == END

    def test_unverified_on_every_default_path(self):
        results = [_ok(n) for n in (1, 5, 30, 260)] + [_ok(30, volume_all=1.7e308), _ok(30, volume_last=0.0)]
        results += [_fail(s, c, r, y) for s, c, r, y in NOT_OK_CASES]
        for r in results:
            assert _pack(r).price_basis_verified is False

    def test_docstring_states_the_policy(self):
        doc = (ad.build_stock_research_source_pack.__doc__ or "") + (ad.__doc__ or "")
        assert "False" in doc and "具名" in doc and "不得單憑來源名稱判已驗" in doc


# ═══ freshness ═══════════════════════════════════════════════════════════
class TestFreshness:
    def test_today_boundary_and_threshold_use_shared_constant(self):
        exp = expected_latest_trading_day(today=TODAY)
        assert exp == TODAY
        for days_back, want, d in ((0, ad.FRESHNESS_FRESH, 0), (STALE_DAYS_DAILY, ad.FRESHNESS_FRESH, STALE_DAYS_DAILY),
                                   (STALE_DAYS_DAILY + 1, ad.FRESHNESS_STALE, STALE_DAYS_DAILY + 1)):
            p = _pack(_ok(30, end=TODAY - timedelta(days=days_back)))
            assert (p.freshness, p.staleness_days) == (want, d)

    def test_weekend_today_uses_expected_trading_day(self):
        sat = date(2026, 6, 27)
        assert sat.weekday() == 5 and expected_latest_trading_day(today=sat) == date(2026, 6, 26)
        fri = date(2026, 6, 26)
        assert _pack(_ok(30, end=fri - timedelta(days=STALE_DAYS_DAILY)), today=sat).freshness == ad.FRESHNESS_FRESH
        assert _pack(_ok(30, end=fri - timedelta(days=STALE_DAYS_DAILY + 1)), today=sat).freshness == ad.FRESHNESS_STALE

    def test_as_of_none_is_unknown_not_fresh(self):
        for state, code, reasons, symbol in NOT_OK_CASES:
            assert _pack(_fail(state, code, reasons, symbol)).freshness == ad.FRESHNESS_UNKNOWN

    def test_as_of_in_the_future_is_unknown_not_fresh(self):
        p = _pack(_ok(30, end=TODAY + timedelta(days=1)))
        assert p.freshness == ad.FRESHNESS_UNKNOWN and p.staleness_days is None and p.state == STATE_OK

    def test_undeterminable_staleness_is_unknown_not_fresh(self, monkeypatch):
        monkeypatch.setattr(ad, "staleness_days", lambda *a, **k: None)
        assert _pack().freshness == ad.FRESHNESS_UNKNOWN

    def test_staleness_receives_explicit_today(self, monkeypatch):
        seen = []
        real = ad.staleness_days
        monkeypatch.setattr(ad, "staleness_days", lambda d, *, today: (seen.append((d, today)), real(d, today=today))[1])
        _pack(today=date(2026, 7, 2))
        assert seen == [(END, date(2026, 7, 2))]

    def test_same_result_different_today_changes_freshness_proving_no_clock(self):
        r = _ok(30)
        assert _pack(r, today=date(2026, 7, 1)).freshness == ad.FRESHNESS_FRESH
        assert _pack(r, today=date(2027, 1, 4)).freshness == ad.FRESHNESS_STALE

    def test_three_states_are_distinct_strings(self):
        assert len({ad.FRESHNESS_FRESH, ad.FRESHNESS_STALE, ad.FRESHNESS_UNKNOWN}) == 3
        assert ad.FRESHNESS_STATES == (ad.FRESHNESS_FRESH, ad.FRESHNESS_STALE, ad.FRESHNESS_UNKNOWN)


# ═══ 型別錯誤／固定訊息／洩漏 ═══════════════════════════════════════════════════
class TestFailClosedAndNoLeak:
    @pytest.mark.parametrize("today", ["2026-07-01", None, 20260701, datetime(2026, 7, 1, 10, 0), 1.5, object()])
    def test_bad_today(self, today):
        with pytest.raises(TypeError) as ei:
            ad.build_stock_research_source_pack(_ok(), today=today)    # type: ignore[arg-type]
        assert str(ei.value) == ad.MSG_TODAY_TYPE

    @pytest.mark.parametrize("bad", [None, {}, "ok", 5, [], object(), _ok().rows])
    def test_bad_result_type(self, bad):
        with pytest.raises(TypeError) as ei:
            ad.build_stock_research_source_pack(bad, today=TODAY)      # type: ignore[arg-type]
        assert str(ei.value) == ad.MSG_RESULT_TYPE

    def test_ok_with_empty_rows_is_loud(self):
        r = dataclasses.replace(_ok(), rows=(), latest=None, n_rows=0)
        with pytest.raises(ValueError) as ei:
            _pack(r)
        assert str(ei.value) == ad.MSG_OK_INCONSISTENT

    def test_ok_with_as_of_mismatch_is_loud(self):
        r = dataclasses.replace(_ok(), as_of=END - timedelta(days=3))
        with pytest.raises(ValueError) as ei:
            _pack(r)
        assert str(ei.value) == ad.MSG_OK_INCONSISTENT

    def test_ok_with_bad_values_has_fixed_message_without_content(self):
        mark = "ZZSECRETMARKZZ"
        rows = list(_rows(30))
        rows[3] = OhlcvRow(rows[3].date, float("nan"), 1.0, 1.0, 1.0, 1.0)
        r = dataclasses.replace(_ok(), rows=tuple(rows), symbol=mark, source=mark)
        with pytest.raises(ValueError) as ei:
            _pack(r)
        assert mark not in str(ei.value) and str(ei.value) == ad.MSG_OK_INCONSISTENT and ei.value.__cause__ is None
        assert ei.value.__suppress_context__ is True               # traceback 不串出原例外

    def test_facts_failure_is_wrapped_with_fixed_message(self, monkeypatch):
        from src.compute.strategy.stock_research_facts import StockResearchFactsInputError

        def boom(*a, **k):
            raise StockResearchFactsInputError("SECRETX token=abc /tmp/x")

        monkeypatch.setattr(ad, "build_stock_research_facts", boom)
        with pytest.raises(ValueError) as ei:
            _pack()
        assert str(ei.value) == ad.MSG_FACTS_FAILED and ei.value.__cause__ is None and "SECRETX" not in repr(ei.value)
        assert ei.value.__suppress_context__ is True

    def test_unexpected_exception_types_are_not_swallowed(self, monkeypatch):
        monkeypatch.setattr(ad, "build_stock_research_facts", lambda *a, **k: (_ for _ in ()).throw(KeyError("x")))
        with pytest.raises(KeyError):
            _pack()

    def test_token_flag_and_raw_rows_never_reach_the_pack(self):
        p = _pack(_ok(30, authenticated=True))
        blob = repr(p) + repr(dataclasses.asdict(p))
        assert "authenticated" not in blob and "OhlcvRow" not in blob and "volume_shares" not in blob

    def test_no_io_no_clock_at_call_time(self, monkeypatch):
        import os
        def boom(*a, **k):
            raise AssertionError("filesystem access")
        with monkeypatch.context() as m:
            for name in ("open", "scandir", "listdir", "stat", "lstat", "getcwd", "readlink"):
                m.setattr(os, name, boom)
            p = _pack(_ok(40))
        assert p.state == STATE_OK


# ═══ QA 差額（SF-1～SF-6）═════════════════════════════════════════════════════
MARK = "ZZSECRETMARKZZ"
PACK_MSGS = (ad.MSG_PACK_TYPE, ad.MSG_PACK_VALUE)


def _rp(p, **kw):
    return dataclasses.replace(p, **kw)


class _Marked:
    def __repr__(self) -> str:
        return MARK

    __str__ = __repr__


class TestPackInvariantsOk:
    """SF-1：OK 狀態 `__post_init__` 的不變量；錯誤一律固定訊息、不含輸入內容。"""

    def test_normal_construction_paths_still_work(self):
        for n in (1, 5, 30, 260):
            assert _pack(_ok(n)).state == STATE_OK
        assert _pack(basis_verified=True).price_basis_verified is True
        assert _pack(_ok(30, volume_all=1.7e308)).volume_ratio5 is None
        _rp(_pack(), close=None)                                         # F1：close 缺值合法

    def test_basis_values_come_from_facts_constants(self):
        from src.compute.strategy.stock_research_facts import PRICE_BASIS_UNADJUSTED, PRICE_BASIS_UNADJUSTED_DECLARED
        assert (PRICE_BASIS_UNADJUSTED, PRICE_BASIS_UNADJUSTED_DECLARED) == ("unadjusted", "unadjusted_declared")
        assert {_pack().price_basis, _pack(basis_verified=True).price_basis} == {"unadjusted_declared", "unadjusted"}

    @pytest.mark.parametrize("kw", [
        {"price_basis_verified": True},                                  # declared 卻說已驗證
        {"price_basis": "unadjusted"},                                   # 說 unadjusted 卻 verified=False
        {"price_basis": "adjusted"}, {"price_basis": None}, {"price_basis": ""}])
    def test_basis_and_verified_flag_must_agree(self, kw):
        with pytest.raises(ValueError) as ei:
            _rp(_pack(), **kw)
        assert str(ei.value) == ad.MSG_PACK_VALUE

    def test_verified_pack_must_keep_both_in_step(self):
        v = _pack(basis_verified=True)
        with pytest.raises(ValueError):
            _rp(v, price_basis_verified=False)
        with pytest.raises(ValueError):
            _rp(v, price_basis="unadjusted_declared")

    @pytest.mark.parametrize("kw", [
        {"freshness": ad.FRESHNESS_UNKNOWN},                             # 有天數卻 unknown
        {"staleness_days": None},                                        # fresh 卻無天數
        {"freshness": ad.FRESHNESS_STALE},                               # 天數 1 ≤ 門檻卻 stale
        {"freshness": "bogus"}, {"freshness": "fresh "}, {"freshness": None}])
    def test_freshness_and_staleness_days_must_agree_for_fresh_pack(self, kw):
        with pytest.raises(ValueError):
            _rp(_pack(), **kw)

    def test_stale_pack_and_unknown_pack_invariants(self):
        stale = _pack(_ok(30, end=TODAY - timedelta(days=STALE_DAYS_DAILY + 1)))
        assert stale.freshness == ad.FRESHNESS_STALE
        with pytest.raises(ValueError):
            _rp(stale, freshness=ad.FRESHNESS_FRESH)
        with pytest.raises(ValueError):
            _rp(stale, staleness_days=STALE_DAYS_DAILY)                  # 天數與 stale 矛盾
        unknown = _pack(_ok(30, end=TODAY + timedelta(days=1)))
        assert unknown.freshness == ad.FRESHNESS_UNKNOWN and unknown.staleness_days is None
        with pytest.raises(ValueError):
            _rp(unknown, staleness_days=2)

    @pytest.mark.parametrize("bad", [True, "1", 1.0, 1.5, object()])
    def test_staleness_days_type(self, bad):
        with pytest.raises(TypeError) as ei:
            _rp(_pack(), staleness_days=bad)
        assert str(ei.value) == ad.MSG_PACK_TYPE

    @pytest.mark.parametrize("bad,exc", [(0, ValueError), (-1, ValueError), (True, TypeError), ("5", TypeError), (1.0, TypeError)])
    def test_bar_count(self, bad, exc):
        with pytest.raises(exc):
            _rp(_pack(), bar_count=bad)

    @pytest.mark.parametrize("bad", [0.0, -1.0, float("nan"), float("inf"), -float("inf"), True, "130", 10 ** 400])
    def test_close_must_be_none_or_finite_positive(self, bad):
        with pytest.raises(ValueError):
            _rp(_pack(), close=bad)

    @pytest.mark.parametrize("bad", [None, "", 50, b"0050"])
    def test_ok_symbol_must_be_a_non_empty_str(self, bad):
        with pytest.raises(TypeError) as ei:
            _rp(_pack(), symbol=bad)
        assert str(ei.value) == ad.MSG_PACK_TYPE

    @pytest.mark.parametrize("bad,exc", [
        (((20, 1.0), (5, 1.0)), ValueError), (((5, 1.0), (5, 2.0)), ValueError), (((0, 1.0),), ValueError),
        (((5, float("nan")),), ValueError), (((5, True),), ValueError), (((5, "x"),), ValueError),
        (([5, 1.0],), TypeError), (("5",), TypeError), (((5,),), TypeError), (((5.0, 1.0),), TypeError),
        (((True, 1.0),), TypeError), ([(5, 1.0)], TypeError), ({5: 1.0}, TypeError)])
    def test_ma_must_be_sorted_int_float_pairs(self, bad, exc):
        with pytest.raises(exc):
            _rp(_pack(), ma=bad)

    def test_ma_none_values_and_empty_are_valid_shapes(self):
        assert _rp(_pack(), ma=((5, None), (20, None))).ma20 is None
        assert _rp(_pack(), ma=()).ma == ()

    @pytest.mark.parametrize("bad", [["x"], ("x", 1), (None,), "abc", (b"x",)])
    def test_limitations_must_be_a_tuple_of_str(self, bad):
        with pytest.raises(TypeError):
            _rp(_pack(), limitations=bad)

    @pytest.mark.parametrize("bad,exc", [
        ({"first_date": END + timedelta(days=1)}, ValueError), ({"first_date": datetime(2026, 6, 1)}, TypeError),
        ({"first_date": None}, TypeError), ({"as_of": None}, TypeError)])
    def test_dates(self, bad, exc):
        with pytest.raises(exc):
            _rp(_pack(), **bad)

    @pytest.mark.parametrize("kw", [{"error_code": "x"}, {"reasons": ("r",)}])
    def test_ok_pack_cannot_carry_failure_codes(self, kw):
        with pytest.raises(ValueError):
            _rp(_pack(), **kw)

    @pytest.mark.parametrize("kw,exc", [
        ({"volume_ratio5": float("nan")}, ValueError), ({"rsi14": float("inf")}, ValueError), ({"bias20_pct": True}, ValueError),
        ({"support_20d": "1"}, ValueError), ({"resistance_20d": object()}, ValueError),
        ({"support_resistance_bars": 0}, ValueError), ({"support_resistance_bars": 1.5}, ValueError),
        ({"overheated": 1}, TypeError), ({"overextension_level": 5}, TypeError)])
    def test_other_numeric_fields(self, kw, exc):
        with pytest.raises(exc):
            _rp(_pack(), **kw)

    def test_real_zero_values_remain_valid(self):
        p = _rp(_pack(), volume_ratio5=0.0, bias20_pct=0.0, rsi14=0.0, support_20d=0.0)
        assert (p.volume_ratio5, p.bias20_pct, p.rsi14, p.support_20d) == (0.0, 0.0, 0.0, 0.0)

    def test_every_invalid_construction_message_is_fixed_and_contentless(self):
        cases = [{"symbol": _Marked()}, {"limitations": (_Marked(),)}, {"close": _Marked()}, {"ma": ((5, _Marked()),)},
                 {"freshness": _Marked()}, {"source": _Marked()}, {"reasons": (_Marked(),)}, {"bar_count": _Marked()}]
        for kw in cases:
            with pytest.raises((TypeError, ValueError)) as ei:
                _rp(_pack(), **kw)
            assert str(ei.value) in PACK_MSGS and MARK not in repr(ei.value), kw

    # SF-4 ⑥⑦⑧
    def test_replace_not_ok_pack_with_staleness_days_is_value_error(self):
        with pytest.raises(ValueError):
            _rp(_pack(_fail(STATE_NO_DATA, ERR_NO_DATA)), staleness_days=3)

    def test_replace_ok_pack_with_datetime_as_of_is_type_error(self):
        with pytest.raises(TypeError) as ei:
            _rp(_pack(), as_of=datetime(2026, 6, 30, 10, 0))
        assert str(ei.value) == ad.MSG_PACK_TYPE

    @pytest.mark.parametrize("kw,exc", [
        ({"price_basis_verified": 1}, TypeError), ({"price_basis_verified": None}, TypeError),
        ({"price_basis_verified": "False"}, TypeError), ({"freshness": "fresh "}, ValueError),
        ({"freshness": "FRESH"}, ValueError)])
    def test_direct_construction_with_bad_flag_or_freshness(self, kw, exc):
        base = {f.name: getattr(_pack(), f.name) for f in dataclasses.fields(ad.StockResearchSourcePack)}
        with pytest.raises(exc):
            ad.StockResearchSourcePack(**{**base, **kw})


class TestResultFieldTypes:
    """SF-2：`StockLatestOhlcv` 可帶出欄位的型別檢查（固定訊息 TypeError，不含輸入內容；list 與 OK／非 OK 一致）。"""

    @pytest.mark.parametrize("maker", [lambda **k: dataclasses.replace(_ok(30), **k),
                                       lambda **k: dataclasses.replace(_fail(STATE_NO_DATA, ERR_NO_DATA), **k)])
    @pytest.mark.parametrize("kw", [
        {"symbol": 123}, {"symbol": b"0050"}, {"fetched_at": datetime(2026, 6, 30, 9, 30)},     # naive
        {"fetched_at": "2026-06-30T09:30:00Z"}, {"fetched_at": 1700000000}, {"error_code": 5}, {"error_code": b"x"},
        {"reasons": None}, {"reasons": "abc"}, {"reasons": ("a", 1)}, {"reasons": (None,)}, {"reasons": 5}, {"reasons": {"a"}},
        {"source": None}, {"source": 5}])
    def test_bad_field_types_fail_closed_with_fixed_message(self, maker, kw):
        with pytest.raises(TypeError) as ei:
            _pack(maker(**kw))
        assert str(ei.value) == ad.MSG_RESULT_FIELD_TYPE

    def test_message_never_contains_input_content(self):
        for kw in ({"symbol": _Marked()}, {"reasons": (_Marked(),)}, {"error_code": _Marked()}, {"fetched_at": _Marked()},
                   {"source": _Marked()}):
            with pytest.raises(TypeError) as ei:
                _pack(dataclasses.replace(_fail(STATE_NO_DATA, ERR_NO_DATA), **kw))
            assert MARK not in str(ei.value) and MARK not in repr(ei.value), kw

    def test_reasons_none_no_longer_raises_a_non_fixed_message(self):
        with pytest.raises(TypeError) as ei:
            _pack(dataclasses.replace(_fail(STATE_INVALID_DATA, ERR_INVALID_DATA), reasons=None))
        assert "NoneType" not in str(ei.value) and "iterable" not in str(ei.value)

    def test_reasons_str_is_not_split_into_characters(self):
        with pytest.raises(TypeError):
            _pack(dataclasses.replace(_fail(STATE_INVALID_DATA, ERR_INVALID_DATA), reasons="close_missing"))

    def test_reasons_list_and_tuple_of_str_are_accepted_as_tuple(self):
        for reasons in (["a", "b"], ("a", "b")):
            p = _pack(dataclasses.replace(_fail(STATE_INVALID_DATA, ERR_INVALID_DATA), reasons=reasons))
            assert p.reasons == ("a", "b") and isinstance(p.reasons, tuple)

    def test_none_and_aware_values_are_accepted(self):
        assert _pack(_fail(STATE_INVALID_SYMBOL, ERR_INVALID_SYMBOL, symbol=None, fetched_at=None)).symbol is None
        tpe = datetime(2026, 6, 30, 17, 0, tzinfo=timezone(timedelta(hours=8)))
        assert _pack(_ok(30, fetched_at=tpe)).fetched_at is tpe

    def test_ok_result_without_symbol_is_rejected_with_a_fixed_message(self):
        with pytest.raises(TypeError) as ei:
            _pack(dataclasses.replace(_ok(30), symbol=None))
        assert str(ei.value) in (ad.MSG_PACK_TYPE, ad.MSG_RESULT_FIELD_TYPE, ad.MSG_ASSEMBLY_TYPE)


class TestQaRegressionPins:
    def test_sf3_negative_staleness_days_is_still_fresh_and_documented(self):
        sat = date(2026, 6, 27)
        assert sat.weekday() == 5 and expected_latest_trading_day(today=sat) == date(2026, 6, 26)
        p = _pack(_ok(30, end=sat), today=sat)                             # as_of 比預期最新交易日還新
        assert (p.freshness, p.staleness_days) == (ad.FRESHNESS_FRESH, -1)
        doc = ad.__doc__ or ""
        assert "仍為 fresh" in doc and "台北日" in doc and "與 `shared.staleness`" in doc

    def test_sf4_1_facts_contradicting_the_requested_flag_fails_closed(self, monkeypatch):
        real = ad.build_stock_research_facts
        for requested in (False, True):
            def lying(bars, *, _flag=requested, **kw):
                f = real(bars, **kw)
                return dataclasses.replace(f, price_basis_verified=not _flag)          # 只翻旗標
            monkeypatch.setattr(ad, "build_stock_research_facts", lying)
            with pytest.raises(ValueError) as ei:
                _pack(basis_verified=requested)
            assert str(ei.value) in (ad.MSG_FACTS_FAILED, ad.MSG_PACK_VALUE)

    def test_sf4_1_consistent_but_opposite_facts_also_fails_closed(self, monkeypatch):
        real = ad.build_stock_research_facts

        def upgraded(bars, **kw):                                              # 旗標與口徑一起升格（自洽但與要求相反）
            f = real(bars, **kw)
            return dataclasses.replace(f, price_basis="unadjusted", price_basis_verified=True)

        monkeypatch.setattr(ad, "build_stock_research_facts", upgraded)
        with pytest.raises(ValueError) as ei:
            _pack(basis_verified=False)
        assert str(ei.value) == ad.MSG_FACTS_FAILED and ei.value.__cause__ is None

    @pytest.mark.parametrize("state", ["OK", "Ok", "ok ", " ok", "weird", "", "okay"])
    def test_sf4_2_state_must_equal_ok_exactly_else_unknown_pack_without_raising(self, state):
        p = _pack(dataclasses.replace(_ok(30), state=state))
        assert p.state == state and p.freshness == ad.FRESHNESS_UNKNOWN and p.close is None and p.ma == ()
        assert p.bar_count == 0 and p.price_basis is None and p.price_basis_verified is False and p.as_of == END

    def test_sf4_3_ok_result_with_stray_error_fields_yields_clean_pack(self):
        p = _pack(dataclasses.replace(_ok(30), error_code="x", reasons=("r",)))
        assert p.error_code is None and p.reasons == () and p.state == STATE_OK

    def test_sf4_4_ma_keys_are_the_fixed_ascending_windows(self):
        for n in (5, 30, 260):
            assert tuple(w for w, _ in _pack(_ok(n)).ma) == (5, 20, 60, 120, 240)

    def test_sf4_5_pack_comes_from_rows_not_from_latest_or_n_rows(self):
        r = _ok(30)
        fake_latest = OhlcvRow(r.latest.date, 1.0, 999.0, 1.0, 999.0, 5.0)
        p = _pack(dataclasses.replace(r, latest=fake_latest, n_rows=999))
        assert p.close == pytest.approx(130.0) and p.bar_count == 30


# ═══ R23.82：同一次 facts 的私有組裝邊界（SourceFactsAssembly／assemble_*）═════════════════════
import src.data.stock.twse_daily_ohlcv as _tw                      # noqa: E402
from src.compute.strategy.stock_research_facts import StockResearchFacts   # noqa: E402

TW_HEADER = "日期,證券代號,證券名稱,成交股數,成交金額,開盤價,最高價,最低價,收盤價,漲跌價差,成交筆數"


def _tw_csv(rows: list[str] | None = None) -> bytes:
    body = rows if rows is not None else ["2026-06-30,0050,元大台灣50,1234567,160000000,130.5,131,129.5,130,0.5,5000"]
    return ("\n".join([TW_HEADER] + body) + "\n").encode("utf-8")


def _tw_ok(day: str = "2026-06-30", code: str = "0050", fetched_at=FETCHED, today: date = TODAY, **kw):
    row = f"{day},{code},元大,1234567,1,130.5,131,129.5,130,0.5,5000"
    r = _tw.parse_twse_daily_ohlcv_csv(_tw_csv([row]), code, today=today, fetched_at=fetched_at)
    assert r.state == "ok", r
    return r


def _spy_facts(monkeypatch):
    calls, outs = [], []
    real = ad.build_stock_research_facts

    def spy(*a, **k):
        calls.append((a, k))
        out = real(*a, **k)
        outs.append(out)
        return out

    monkeypatch.setattr(ad, "build_stock_research_facts", spy)
    return calls, outs


class TestAssemblyFinmind:
    def test_assembly_wraps_the_very_same_facts_object(self, monkeypatch):
        calls, outs = _spy_facts(monkeypatch)
        a = ad.assemble_source_facts(_ok(30), today=TODAY)
        assert isinstance(a, ad.SourceFactsAssembly) and len(calls) == 1
        assert a.facts is outs[0]                                       # 同一個物件：非複製、非攤平
        assert isinstance(a.facts, StockResearchFacts)

    def test_facts_are_computed_exactly_once_for_assembly_and_for_pack(self, monkeypatch):
        calls, outs = _spy_facts(monkeypatch)
        ad.assemble_source_facts(_ok(30), today=TODAY)
        assert len(calls) == 1
        calls.clear()
        outs.clear()
        p = _pack(_ok(30))
        assert len(calls) == 1 and p.close == outs[0].close

    def test_pack_is_flattened_from_the_assembly_not_recomputed(self, monkeypatch):
        real = ad.build_stock_research_facts

        def marked(bars, **kw):
            return dataclasses.replace(real(bars, **kw), close=777.0)

        monkeypatch.setattr(ad, "build_stock_research_facts", marked)
        assert _pack(_ok(30)).close == 777.0                          # pack 取自同一份 facts，沒有第二次計算

    def test_pack_calls_the_shared_assembly_core(self, monkeypatch):
        seen = []
        real = ad._assemble_finmind
        monkeypatch.setattr(ad, "_assemble_finmind", lambda *a, **k: (seen.append(a), real(*a, **k))[1])
        _pack()
        assert len(seen) == 1

    def test_fields_are_paired_with_the_facts(self):
        a = ad.assemble_source_facts(_ok(30, symbol="00631L", source="X:src"), today=TODAY)
        assert (a.symbol, a.source, a.as_of, a.fetched_at, a.freshness, a.staleness_days) == (
            "00631L", "X:src", END, FETCHED, ad.FRESHNESS_FRESH, 1)
        assert a.facts.as_of == a.as_of and a.facts.bar_count == 30 and a.fetched_at is FETCHED

    def test_fetched_at_none_stays_none(self):
        assert ad.assemble_source_facts(_ok(30, fetched_at=None), today=TODAY).fetched_at is None

    def test_default_path_is_bit_identical_to_the_saved_behaviour(self, monkeypatch):
        """basis_source=None → 呼叫 facts 時**沒有** basis_source 這個關鍵字；結果與直接呼叫 facts 逐位相同。"""
        from src.compute.strategy.stock_research_facts import build_stock_research_facts
        from src.data.stock.stock_latest_ohlcv import to_bars_frame
        calls, _ = _spy_facts(monkeypatch)
        r = _ok(60)
        a = ad.assemble_source_facts(r, today=TODAY)
        (args, kw), = calls
        assert len(args) == 1 and set(kw) == {"as_of", "basis_verified"} and kw["basis_verified"] is False
        direct = build_stock_research_facts(to_bars_frame(r), as_of=r.as_of, basis_verified=False)
        assert a.facts == direct and repr(a.facts) == repr(direct)

    def test_basis_source_unverified_is_forwarded_as_a_keyword(self, monkeypatch):
        calls, _ = _spy_facts(monkeypatch)
        a = ad.assemble_source_facts(_ok(30), today=TODAY, basis_verified=False, basis_source="unverified")
        (args, kw), = calls
        assert kw == {"as_of": END, "basis_verified": False, "basis_source": "unverified"} and len(args) == 1
        assert a.facts.price_basis == "unverified" and a.facts.price_basis_verified is False
        assert not any("使用者聲明" in s for s in a.facts.limitations)

    @pytest.mark.parametrize("bad", ["x", "", "VERIFIED", " unverified", 5, b"unverified", True, ["unverified"]])
    def test_invalid_basis_source_fails_closed_with_a_fixed_message(self, bad):
        with pytest.raises(ValueError) as ei:
            ad.assemble_source_facts(_ok(30), today=TODAY, basis_source=bad)
        assert str(ei.value) == ad.MSG_FACTS_FAILED and ei.value.__cause__ is None

    def test_basis_source_verified_with_default_flag_is_a_contradiction(self):
        with pytest.raises(ValueError) as ei:
            ad.assemble_source_facts(_ok(30), today=TODAY, basis_source="verified")
        assert str(ei.value) == ad.MSG_FACTS_FAILED

    def test_basis_source_user_declared_is_forwarded_and_pack_stays_compatible(self):
        a = ad.assemble_source_facts(_ok(30), today=TODAY, basis_source="user_declared")
        assert a.facts.price_basis == "unadjusted_declared"

    def test_signature(self):
        sig = inspect.signature(ad.assemble_source_facts)
        assert list(sig.parameters) == ["result", "today", "basis_verified", "basis_source"]
        for n in ("today", "basis_verified", "basis_source"):
            assert sig.parameters[n].kind is inspect.Parameter.KEYWORD_ONLY
        assert sig.parameters["basis_verified"].default is False and sig.parameters["basis_source"].default is None
        assert list(inspect.signature(ad.build_stock_research_source_pack).parameters) == ["result", "today", "basis_verified"]

    @pytest.mark.parametrize("state,code,reasons,symbol", NOT_OK_CASES)
    def test_not_ok_is_none_and_never_computes_facts(self, monkeypatch, state, code, reasons, symbol):
        monkeypatch.setattr(ad, "build_stock_research_facts", lambda *a, **k: pytest.fail("facts built for non-OK"))
        monkeypatch.setattr(ad, "to_bars_frame", lambda *a, **k: pytest.fail("bars built for non-OK"))
        assert ad.assemble_source_facts(_fail(state, code, reasons, symbol), today=TODAY) is None
        assert ad.assemble_source_facts(dataclasses.replace(_ok(30), state="weird"), today=TODAY) is None

    def test_input_validation_still_applies_before_the_none(self):
        with pytest.raises(TypeError):
            ad.assemble_source_facts(_fail(STATE_NO_DATA, ERR_NO_DATA), today="2026-07-01")        # type: ignore[arg-type]
        with pytest.raises(TypeError):
            ad.assemble_source_facts(_fail(STATE_NO_DATA, ERR_NO_DATA), today=TODAY, basis_verified=1)   # type: ignore[arg-type]
        with pytest.raises(TypeError):
            ad.assemble_source_facts(None, today=TODAY)                                             # type: ignore[arg-type]
        with pytest.raises(TypeError):
            ad.assemble_source_facts(dataclasses.replace(_fail(STATE_NO_DATA, ERR_NO_DATA), reasons=None), today=TODAY)

    def test_negative_staleness_days_keep_the_source_value(self):
        sat = date(2026, 6, 27)
        a = ad.assemble_source_facts(_ok(30, end=sat), today=sat)
        assert a.staleness_days == -1 and a.freshness == ad.FRESHNESS_FRESH       # 來源原值；不強制 0（證據層由 B 映 undeterminable）
        assert ad.build_stock_research_source_pack(_ok(30, end=sat), today=sat).staleness_days == -1

    def test_a_date_after_today_is_never_fresh(self):
        a = ad.assemble_source_facts(_ok(30, end=TODAY + timedelta(days=1)), today=TODAY)
        assert (a.freshness, a.staleness_days) == (ad.FRESHNESS_UNKNOWN, None)

    def test_stale_boundary_is_unchanged(self):
        assert ad.assemble_source_facts(_ok(30, end=TODAY - timedelta(days=STALE_DAYS_DAILY)), today=TODAY).freshness == ad.FRESHNESS_FRESH
        a = ad.assemble_source_facts(_ok(30, end=TODAY - timedelta(days=STALE_DAYS_DAILY + 1)), today=TODAY)
        assert (a.freshness, a.staleness_days) == (ad.FRESHNESS_STALE, STALE_DAYS_DAILY + 1)

    def test_short_series_keep_none_and_real_false_is_distinct_from_none(self):
        short = ad.assemble_source_facts(_ok(5), today=TODAY).facts
        assert short.overextension_level is None and short.overheated is None and short.bias20_pct is None
        full = ad.assemble_source_facts(_ok(60), today=TODAY).facts
        assert (full.overextension_level is None) is (full.overheated is None)
        real_false = dataclasses.replace(full, overheated=False, overextension_level="正常")
        a = ad.SourceFactsAssembly(facts=real_false, symbol="0050", source=SRC, as_of=END, fetched_at=None, staleness_days=1,
                                   freshness=ad.FRESHNESS_FRESH)
        assert a.facts.overheated is False and a.facts.overheated is not None

    @pytest.mark.parametrize("kw", [{"overheated": None}, {"overextension_level": None}])
    def test_half_filled_overextension_pair_is_rejected(self, kw):
        base = ad.assemble_source_facts(_ok(60), today=TODAY)
        facts = dataclasses.replace(base.facts, overheated=False, overextension_level="正常")
        with pytest.raises(ValueError) as ei:
            ad.SourceFactsAssembly(facts=dataclasses.replace(facts, **kw), symbol="0050", source=SRC, as_of=END, fetched_at=None,
                                   staleness_days=1, freshness=ad.FRESHNESS_FRESH)
        assert str(ei.value) == ad.MSG_ASSEMBLY_VALUE

    def test_assembly_is_frozen_and_value_equal(self):
        a, b = ad.assemble_source_facts(_ok(30), today=TODAY), ad.assemble_source_facts(_ok(30), today=TODAY)
        assert a == b
        with pytest.raises(dataclasses.FrozenInstanceError):
            a.symbol = "x"                                                # type: ignore[misc]

    def test_assembly_constructor_invariants(self):
        a = ad.assemble_source_facts(_ok(30), today=TODAY)
        kw = {f.name: getattr(a, f.name) for f in dataclasses.fields(a)}
        for bad, exc in [({"facts": object()}, TypeError), ({"symbol": ""}, TypeError), ({"symbol": 5}, TypeError),
                         ({"source": None}, TypeError), ({"as_of": datetime(2026, 6, 30)}, TypeError),
                         ({"fetched_at": datetime(2026, 6, 30)}, TypeError), ({"staleness_days": True}, TypeError),
                         ({"staleness_days": "1"}, TypeError), ({"freshness": "FRESH"}, ValueError),
                         ({"freshness": ad.FRESHNESS_UNKNOWN}, ValueError), ({"staleness_days": None}, ValueError),
                         ({"freshness": ad.FRESHNESS_STALE}, ValueError), ({"as_of": END - timedelta(days=1)}, ValueError),
                         ({"facts": dataclasses.replace(a.facts, price_basis="adjusted")}, ValueError),
                         ({"facts": dataclasses.replace(a.facts, price_basis_verified=True)}, ValueError)]:
            with pytest.raises(exc):
                ad.SourceFactsAssembly(**{**kw, **bad})

    def test_pack_accepts_the_unverified_basis_label_for_compat(self):
        p = _pack()
        assert _rp(p, price_basis="unverified").price_basis == "unverified"
        with pytest.raises(ValueError):
            _rp(p, price_basis="unverified", price_basis_verified=True)

    def test_assembly_has_no_io_and_no_clock(self, monkeypatch):
        import os

        def boom(*a, **k):
            raise AssertionError("I/O")
        with monkeypatch.context() as m:
            for name in ("open", "scandir", "listdir", "stat", "lstat", "getcwd", "readlink"):
                m.setattr(os, name, boom)
            assert ad.assemble_source_facts(_ok(40), today=TODAY) is not None

    def test_assembly_does_not_leak_raw_rows_or_token_flags(self):
        a = ad.assemble_source_facts(_ok(30, authenticated=True), today=TODAY)
        blob = repr(a)
        assert "authenticated" not in blob and "OhlcvRow" not in blob and "volume_shares" not in blob


class TestAssemblyTwse:
    def test_constant_is_the_very_same_string_as_the_parser_label(self):
        assert ad.SOURCE_LABEL_TWSE_11549 is _tw.SOURCE_LABEL and ad.SOURCE_LABEL_TWSE_11549 == _tw.SOURCE_LABEL
        for forbidden in ("FinMind", "使用者", "已驗證", "即時"):
            assert forbidden not in ad.SOURCE_LABEL_TWSE_11549

    def test_fields_come_from_the_parsed_result(self):
        r = _tw_ok()
        a = ad.assemble_twse_source_facts(r, today=TODAY)
        assert isinstance(a, ad.SourceFactsAssembly)
        assert (a.symbol, a.source, a.as_of, a.fetched_at) == ("0050", ad.SOURCE_LABEL_TWSE_11549, r.data_date, FETCHED)
        assert a.source is r.source and a.fetched_at is FETCHED
        assert (a.freshness, a.staleness_days) == (ad.FRESHNESS_FRESH, 1)

    def test_basis_is_unverified_and_never_user_declared(self):
        f = ad.assemble_twse_source_facts(_tw_ok(), today=TODAY).facts
        assert f.price_basis == "unverified" and f.price_basis_verified is False
        assert not any("使用者聲明" in s for s in f.limitations) and any("尚未經系統驗證" in s for s in f.limitations)

    def test_spy_proves_keyword_basis_flags_and_single_computation(self, monkeypatch):
        calls, outs = _spy_facts(monkeypatch)
        a = ad.assemble_twse_source_facts(_tw_ok(), today=TODAY)
        (args, kw), = calls
        assert len(args) == 1 and kw == {"as_of": date(2026, 6, 30), "basis_verified": False, "basis_source": "unverified"}
        assert a.facts is outs[0]
        assert len(args[0]) == 1                                         # 單日：bars 恰 1 列

    def test_single_day_only_evidenced_facts_everything_else_missing(self):
        f = ad.assemble_twse_source_facts(_tw_ok(), today=TODAY).facts
        assert (f.bar_count, f.first_date, f.as_of, f.close) == (1, date(2026, 6, 30), date(2026, 6, 30), 130.0)
        assert dict(f.ma) == {5: None, 20: None, 60: None, 120: None, 240: None}
        for v in (f.bias20_pct, f.volume_ratio5, f.rsi14, f.support_20d, f.resistance_20d, f.support_resistance_bars,
                  f.overextension_level, f.overheated):
            assert v is None and v != 0

    @pytest.mark.parametrize("csv_bytes,symbol", [
        (_tw_csv(["2026-06-30,2330,台積電,1,1,1,1,1,1,0,1"]), "0050"),      # no_data
        (_tw_csv([]), "0050"),                                              # 表頭無資料列
        (_tw_csv(["2026-06-30,0050,x,1,1,--,--,--,--,0,1"]), "0050"),       # no_trade_price → invalid_data
        (_tw_csv(["--,0050,x,1,1,1,1,1,1,0,1"]), "0050"),                   # date_missing → invalid_data
        (b"", "12")])                                                       # invalid_symbol
    def test_not_ok_results_are_none_and_never_compute_facts(self, monkeypatch, csv_bytes, symbol):
        r = _tw.parse_twse_daily_ohlcv_csv(csv_bytes, symbol, today=TODAY)
        assert r.state != "ok"
        monkeypatch.setattr(ad, "build_stock_research_facts", lambda *a, **k: pytest.fail("facts built for non-OK"))
        assert ad.assemble_twse_source_facts(r, today=TODAY) is None

    @pytest.mark.parametrize("today", ["2026-07-01", None, 20260701, datetime(2026, 7, 1, 10, 0), object()])
    def test_bad_today(self, today):
        with pytest.raises(TypeError) as ei:
            ad.assemble_twse_source_facts(_tw_ok(), today=today)          # type: ignore[arg-type]
        assert str(ei.value) == ad.MSG_TODAY_TYPE

    @pytest.mark.parametrize("bad", [None, {}, "ok", _ok(30), object()])
    def test_bad_result_type(self, bad):
        with pytest.raises(TypeError) as ei:
            ad.assemble_twse_source_facts(bad, today=TODAY)               # type: ignore[arg-type]
        assert str(ei.value) == ad.MSG_TWSE_RESULT_TYPE

    def test_negative_staleness_keeps_the_source_value(self):
        sat = date(2026, 6, 27)
        a = ad.assemble_twse_source_facts(_tw_ok(day="2026-06-27", today=sat), today=sat)
        assert a.staleness_days == -1 and a.freshness == ad.FRESHNESS_FRESH

    def test_a_data_date_after_today_is_never_fresh(self):
        r = _tw_ok(day="2026-07-01", today=date(2026, 7, 1))
        a = ad.assemble_twse_source_facts(r, today=date(2026, 6, 30))
        assert (a.freshness, a.staleness_days) == (ad.FRESHNESS_UNKNOWN, None)

    def test_stale_by_threshold(self):
        r = _tw_ok(day="2026-06-30")
        a = ad.assemble_twse_source_facts(r, today=date(2026, 6, 30) + timedelta(days=STALE_DAYS_DAILY + 1))
        assert a.freshness == ad.FRESHNESS_STALE and a.staleness_days >= STALE_DAYS_DAILY + 1

    def test_inconsistent_ok_result_has_a_fixed_message(self):
        r = _tw_ok()
        object.__setattr__(r, "rows", ())
        with pytest.raises(ValueError) as ei:
            ad.assemble_twse_source_facts(r, today=TODAY)
        assert str(ei.value) == ad.MSG_OK_INCONSISTENT and ei.value.__cause__ is None

    @pytest.mark.parametrize("basis,verified", [("unadjusted", True), ("unadjusted_declared", False), ("unverified", True)])
    def test_facts_contradicting_the_unverified_contract_fail_closed(self, monkeypatch, basis, verified):
        real = ad.build_stock_research_facts
        monkeypatch.setattr(ad, "build_stock_research_facts",
                            lambda bars, **kw: dataclasses.replace(real(bars, **kw), price_basis=basis, price_basis_verified=verified))
        with pytest.raises(ValueError) as ei:
            ad.assemble_twse_source_facts(_tw_ok(), today=TODAY)
        assert str(ei.value) == ad.MSG_FACTS_FAILED

    def test_facts_error_is_wrapped_without_cause(self, monkeypatch):
        from src.compute.strategy.stock_research_facts import StockResearchFactsInputError

        def boom(*a, **k):
            raise StockResearchFactsInputError("SECRETX /tmp/x")
        monkeypatch.setattr(ad, "build_stock_research_facts", boom)
        with pytest.raises(ValueError) as ei:
            ad.assemble_twse_source_facts(_tw_ok(), today=TODAY)
        assert str(ei.value) == ad.MSG_FACTS_FAILED and "SECRETX" not in repr(ei.value) and ei.value.__suppress_context__ is True

    def test_other_rows_and_unused_columns_do_not_leak_into_the_assembly(self):
        mark = "ZZSECRETMARKZZ"
        rows = [f"2026-06-30,2330,{mark},1,1,1,1,1,1,{mark},{mark}", f"2026-06-30,0050,{mark},1234567,1,130.5,131,129.5,130,0.5,5000"]
        a = ad.assemble_twse_source_facts(_tw.parse_twse_daily_ohlcv_csv(_tw_csv(rows), "0050", today=TODAY, fetched_at=FETCHED), today=TODAY)
        assert mark not in repr(a)

    def test_twse_assembly_has_no_io_and_no_clock(self, monkeypatch):
        import os
        r = _tw_ok()

        def boom(*a, **k):
            raise AssertionError("I/O")
        with monkeypatch.context() as m:
            for name in ("open", "scandir", "listdir", "stat", "lstat", "getcwd", "readlink"):
                m.setattr(os, name, boom)
            assert ad.assemble_twse_source_facts(r, today=TODAY) is not None

    def test_signature(self):
        sig = inspect.signature(ad.assemble_twse_source_facts)
        assert list(sig.parameters) == ["result", "today"] and sig.parameters["today"].kind is inspect.Parameter.KEYWORD_ONLY

    def test_the_twse_path_never_reaches_the_pack_with_a_user_declared_basis(self):
        a = ad.assemble_twse_source_facts(_tw_ok(), today=TODAY)
        p = ad._pack_from_assembly(a)
        assert p.price_basis == "unverified" and p.price_basis_verified is False and p.source == ad.SOURCE_LABEL_TWSE_11549
        assert p.close == 130.0 and p.bar_count == 1


# ═══ 盲審 SF-2／SF-3／SF-4：pack 成對檢查、assembly 形狀、docstring 釘住 ═══════════════════════════
def _normal_ok(n: int = 60) -> StockLatestOhlcv:
    """收盤價小幅上下震盪 → 乖離小、RSI 中性：facts 為 level「正常」、overheated 為**真 False**。"""
    rows = tuple(OhlcvRow(END - timedelta(days=n - 1 - i), 100.0, 102.0, 98.0, 100.0 + (0.5 if i % 2 else -0.5), 1000.0 + i)
                 for i in range(n))
    return StockLatestOhlcv(state=STATE_OK, symbol="0050", rows=rows, latest=rows[-1], as_of=rows[-1].date, fetched_at=FETCHED,
                            source=SRC, authenticated=False, error_code=None, reasons=(), n_rows=n)


class TestPackOverextensionPairing:
    def test_real_false_survives_the_pack_and_is_not_turned_into_none(self):
        p = _pack(_normal_ok())
        assert (p.overextension_level, p.overheated) == ("正常", False)
        assert p.overheated is not None and p.overheated is False

    def test_assembly_and_pack_agree_on_the_same_facts_values(self):
        a = ad.assemble_source_facts(_normal_ok(), today=TODAY)
        p = _pack(_normal_ok())
        assert (a.facts.overextension_level, a.facts.overheated) == (p.overextension_level, p.overheated) == ("正常", False)

    def test_short_series_keep_both_none(self):
        p = _pack(_ok(5))
        assert p.overextension_level is None and p.overheated is None

    @pytest.mark.parametrize("kw", [{"overheated": None}, {"overextension_level": None}])
    def test_replace_with_one_side_missing_is_a_fixed_value_error(self, kw):
        with pytest.raises(ValueError) as ei:
            _rp(_pack(_normal_ok()), **kw)
        assert str(ei.value) == ad.MSG_PACK_VALUE

    def test_replace_of_the_missing_side_on_a_short_pack_is_also_rejected(self):
        short = _pack(_ok(5))
        for kw in ({"overheated": False}, {"overextension_level": "正常"}, {"overheated": True}):
            with pytest.raises(ValueError):
                _rp(short, **kw)

    def test_both_sides_none_or_both_set_are_valid(self):
        p = _pack(_normal_ok())
        assert _rp(p, overheated=None, overextension_level=None).overheated is None
        assert _rp(p, overheated=True, overextension_level="偏熱").overheated is True


class TestAssemblyShapeInvariants:
    def _kw(self):
        a = ad.assemble_source_facts(_ok(30), today=TODAY)
        return a, {f.name: getattr(a, f.name) for f in dataclasses.fields(a)}

    @pytest.mark.parametrize("symbol", ["12", "abc", "0050.TW", "00 50", "0050\n", " 0050", "００５０", "A050", "1234567", "0050\x00", "\t"])
    def test_symbol_shape_is_checked_with_the_public_ticker_rule(self, symbol):
        a, kw = self._kw()
        with pytest.raises(ValueError) as ei:
            ad.SourceFactsAssembly(**{**kw, "symbol": symbol})
        assert str(ei.value) == ad.MSG_ASSEMBLY_VALUE

    @pytest.mark.parametrize("symbol", ["0050", "00631L", "2330", "00980A"])
    def test_valid_symbols_are_accepted(self, symbol):
        a, kw = self._kw()
        assert ad.SourceFactsAssembly(**{**kw, "symbol": symbol}).symbol == symbol

    def test_symbol_must_already_be_canonical(self):
        a, kw = self._kw()
        with pytest.raises(ValueError):
            ad.SourceFactsAssembly(**{**kw, "symbol": "00631l"})                 # 小寫＝非正規化形

    @pytest.mark.parametrize("bad", [0, -1])
    def test_bar_count_must_be_at_least_one(self, bad):
        a, kw = self._kw()
        with pytest.raises(ValueError) as ei:
            ad.SourceFactsAssembly(**{**kw, "facts": dataclasses.replace(a.facts, bar_count=bad)})
        assert str(ei.value) == ad.MSG_ASSEMBLY_VALUE

    @pytest.mark.parametrize("bad", [True, 1.0, "5", None])
    def test_bar_count_type(self, bad):
        a, kw = self._kw()
        with pytest.raises(ValueError):
            ad.SourceFactsAssembly(**{**kw, "facts": dataclasses.replace(a.facts, bar_count=bad)})

    def test_one_bar_is_valid(self):
        a, kw = self._kw()
        assert ad.SourceFactsAssembly(**{**kw, "facts": dataclasses.replace(a.facts, bar_count=1)}).facts.bar_count == 1


class TestDocstringPins:
    def test_freshness_is_non_authoritative_for_negative_days_and_binding_is_b_s_job(self):
        doc = ad.__doc__ or ""
        assert "非權威" in doc and "以 `staleness_days`" in doc and "undeterminable" in doc
        assert "只防呆" in doc and "由 B 的整合入口負責" in doc

    def test_behaviour_of_negative_freshness_is_unchanged(self):
        sat = date(2026, 6, 27)
        a = ad.assemble_source_facts(_ok(30, end=sat), today=sat)
        assert (a.staleness_days, a.freshness) == (-1, ad.FRESHNESS_FRESH)


# ═══ 靜態守衛（AST／grep）═══════════════════════════════════════════════════
def _tree() -> ast.Module:
    return ast.parse(AD_PATH.read_text(encoding="utf-8"))


class TestStaticGuards:
    ALLOWED_IMPORTS = {
        "__future__", "dataclasses", "datetime", "math", "shared.staleness", "shared.ui2_contract.target_selection",
        "src.compute.strategy.stock_research_facts", "src.data.stock.stock_latest_ohlcv", "src.data.stock.twse_daily_ohlcv"}

    def _imports(self):
        out = []
        for n in ast.walk(_tree()):
            if isinstance(n, ast.Import):
                out += [(a.name, None) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                assert n.level == 0
                out += [(n.module, a.name) for a in n.names]
        return out

    def test_imports_are_exactly_the_whitelist(self):
        mods = {m for m, _ in self._imports()}
        assert mods <= self.ALLOWED_IMPORTS, mods - self.ALLOWED_IMPORTS
        assert all(not (name or "").startswith("_") for _, name in self._imports())

    @pytest.mark.parametrize("banned", [
        "streamlit", "requests", "os", "time", "logging", "sys", "pathlib", "subprocess", "socket", "urllib", "http",
        "src.data.core", "src.data.core.finmind_client", "src.services.stock_local_lookup_service",
        "shared.ui2_contract.stock_research_evidence", "src.services.stock_research_evidence_adapter",
        "src.ui", "src.ui2", "app", "app_ui2"])
    def test_banned_modules(self, banned):
        for mod, _ in self._imports():
            assert mod != banned and not mod.startswith(banned + "."), mod

    def test_banned_names_never_imported_or_used(self):
        names = {name for _, name in self._imports() if name}
        assert not names & {"fetch_stock_latest_ohlcv", "finmind_get", "finmind_client", "rows_to_bars_frame_unsafe"}
        used = {n.id for n in ast.walk(_tree()) if isinstance(n, ast.Name)}
        assert not used & {"fetch_stock_latest_ohlcv", "finmind_get", "print", "open", "os", "time", "logging", "environ"}

    def test_no_clock_calls(self):
        attrs = {n.attr for n in ast.walk(_tree()) if isinstance(n, ast.Attribute)}
        assert not attrs & {"now", "today", "utcnow", "time", "monotonic", "environ", "getenv", "open", "read_text"}
        src = AD_PATH.read_text(encoding="utf-8")
        for bad in ("date.today(", "datetime.now(", "datetime.utcnow(", "time.time(", "os.environ"):
            assert bad not in src, bad

    def test_module_level_has_no_side_effects_or_mutable_state(self):
        for node in _tree().body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue
            if isinstance(node, ast.ClassDef):
                assert node.name in ("StockResearchSourcePack", "SourceFactsAssembly")
                assert len(node.decorator_list) == 1 and ast.unparse(node.decorator_list[0]) == "dataclass(frozen=True)"
                continue
            assert isinstance(node, ast.Assign), ast.dump(node)[:80]
            for sub in ast.walk(node):
                assert not isinstance(sub, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp, ast.Call))

    def test_no_global_cache_or_decorator_state(self):
        for n in ast.walk(_tree()):
            assert not isinstance(n, (ast.Global, ast.Nonlocal))
            if isinstance(n, ast.FunctionDef):
                assert not any("cache" in ast.dump(d).lower() for d in n.decorator_list)

    def test_public_surface(self):
        assert hasattr(ad, "build_stock_research_source_pack") and hasattr(ad, "StockResearchSourcePack")
        assert "暫定介面" in (ad.__doc__ or "") and "暫定介面" in (ad.StockResearchSourcePack.__doc__ or "")


class TestNoProductionCaller:
    NAMES = ("stock_research_source_adapter", "build_stock_research_source_pack", "StockResearchSourcePack")
    DIRS = ("src", "shared", "scripts", "infra", "mcp_server", "tools")

    @classmethod
    def _files(cls):
        for base in cls.DIRS:
            d = ROOT / base
            if d.is_dir():
                yield from d.rglob("*.py")
        yield from (p for p in ROOT.glob("*.py*") if p.is_file())

    #: 唯一合法引用者（R23.122 方案 B：L3 薄入口內的 TWSE 11549 表頭分流）：只可 `from … import assemble_twse_source_facts`（單一具名符號、無別名）；
    #: 不得引用 `build_stock_research_source_pack`／`StockResearchSourcePack`；其餘 production 檔一律仍禁止。
    LOOKUP_REL = "src/services/stock_local_lookup_service.py"

    def test_no_production_file_references_the_adapter(self):
        hits = [p.relative_to(ROOT).as_posix() for p in self._files()
                if p.resolve() != AD_PATH and p.relative_to(ROOT).as_posix() != self.LOOKUP_REL
                and any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES)]
        assert hits == []

    def test_the_lookup_service_references_only_assemble_twse_source_facts_by_a_single_named_import(self):
        p = ROOT / self.LOOKUP_REL
        if not p.exists():
            pytest.skip("L3 薄入口檔不存在")
        src = p.read_text(encoding="utf-8")
        assert "build_stock_research_source_pack" not in src and "StockResearchSourcePack" not in src
        imported = []
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.ImportFrom):
                assert n.level == 0
                if (n.module or "").endswith("stock_research_source_adapter"):
                    assert n.module == "src.services.stock_research_source_adapter"
                    imported += [(a.name, a.asname) for a in n.names]
                else:
                    assert "stock_research_source_adapter" not in "".join(a.name for a in n.names)
            elif isinstance(n, ast.Import):
                assert not any("stock_research_source_adapter" in a.name for a in n.names)
        assert imported == [("assemble_twse_source_facts", None)]

    def test_workflows_and_export_script_do_not_reference_it(self):
        paths = list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]
        for p in paths:
            if p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")
                assert not any(n in text for n in self.NAMES), p.name
