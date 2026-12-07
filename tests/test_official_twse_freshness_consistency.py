"""tests/test_official_twse_freshness_consistency.py — O1-1318-NB-4：`OfficialCloseFreshness.__post_init__` 一致性硬化。

兩件事：
(1) 釘「既有輸出」：大網格（各種休市表／fact／now）呼叫 `assess_official_close_freshness`，逐欄 digest 必須等於硬化前
    （在**未改 src**時產生）的 digest —— 證明新檢查沒有擋掉任何合法輸出，也沒改變任何欄位。
(2) 手工構造矛盾物件必須 fail loud；並以 src 突變（拿掉每個新檢查）確認對應測試轉紅。
"""
from __future__ import annotations

import hashlib
import itertools
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import src.services.official_twse_freshness as fr
from shared.trading_days import CalendarSets
from src.services.official_twse_cache_fact_service import FACT_INVALID, FACT_MISSING, FACT_OK, OfficialCloseFact
from src.services.official_twse_freshness import (
    CALENDAR_NONE, CALENDAR_PROVIDED, REASON_BEYOND_LIMIT, REASON_CALENDAR_INCOMPLETE, REASON_CALENDAR_UNAVAILABLE,
    REASON_DATA_DATE_IN_FUTURE, REASON_FACT_INVALID, REASON_FACT_MISSING, REASON_WITHIN_LIMIT, STATUS_FRESH, STATUS_STALE,
    STATUS_UNDETERMINABLE, OfficialCloseFreshness, assess_official_close_freshness,
)
from tests._official_twse_testkit import drop_mutant, load_mutant

FRESH_REL = "src/services/official_twse_freshness.py"
TAIPEI = timezone(timedelta(hours=8))
D = date(2030, 3, 6)          # 週三（假造 2030 年）


def _ok(as_of: date) -> OfficialCloseFact:
    return OfficialCloseFact(state=FACT_OK, result=SimpleNamespace(as_of=as_of), source="s", dataset="d", url="u", fetched_at="t")


def _cals():
    def c(closed=(), trading=(), unc=(), years=(2030,)):
        return CalendarSets(closed=frozenset(closed), trading=frozenset(trading), unclassified=frozenset(unc), covered_years=frozenset(years))
    yield "none", None
    yield "full", c()
    yield "closed_wed_thu", c(closed=[date(2030, 3, 6), date(2030, 3, 7)])
    yield "long_closure", c(closed=[date(2030, 3, d) for d in range(4, 16)])
    yield "sat_trading", c(trading=[date(2030, 3, 9), date(2030, 3, 16)])
    yield "unc_one", c(unc=[date(2030, 3, 11)])
    yield "unc_many", c(unc=[date(2030, 3, d) for d in range(5, 15)])
    yield "years_empty", c(years=())
    yield "years_2029", c(years=(2029,))
    yield "years_2029_2030", c(years=(2029, 2030))
    yield "years_2030_2031", c(years=(2030, 2031))


def _facts():
    for k in range(-3, 40):
        yield f"ok{k}", _ok(date(2030, 3, 1) + timedelta(days=k))
    for as_of in (date(2029, 12, 28), date(2029, 12, 31), date(2030, 1, 2), date(2030, 12, 30), date(2031, 1, 3), date(2030, 2, 28)):
        yield f"ok_{as_of}", _ok(as_of)
    yield "missing", OfficialCloseFact(state=FACT_MISSING, reason="no_cache")
    yield "invalid", OfficialCloseFact(state=FACT_INVALID, reason="bad_json")


def _nows():
    base = datetime(2030, 3, 4, tzinfo=TAIPEI)
    for k in range(0, 45):
        yield f"d{k}_00", base + timedelta(days=k)
        yield f"d{k}_2359", base + timedelta(days=k, hours=23, minutes=59)
    for dd in (datetime(2029, 12, 30, 12, tzinfo=TAIPEI), datetime(2030, 1, 3, 12, tzinfo=TAIPEI), datetime(2031, 1, 2, 12, tzinfo=TAIPEI),
               datetime(2030, 3, 5, 17, 0, tzinfo=timezone.utc), datetime(2030, 3, 5, 15, 59, tzinfo=timezone.utc),
               datetime(2030, 3, 5, 16, 0, tzinfo=timezone.utc)):
        yield f"x_{dd.isoformat()}", dd


def _record(r: OfficialCloseFreshness) -> tuple:
    return (r.status, r.is_stale, r.reason, r.evaluated_on, r.data_date, r.lag_trading_days_lower, r.lag_trading_days_upper,
            r.max_lag_trading_days, r.calendar_basis, r.fact_state, r.fact_reason, r.policy_detail)


def _grid():
    for (cn, cal), (fn, fact), (nn, now) in itertools.product(list(_cals()), list(_facts()), list(_nows())):
        yield cn, cal, fn, fact, nn, now


def _digest_and_stats(module=fr):
    h = hashlib.sha256()
    n = 0
    seen = set()
    for cn, cal, fn, fact, nn, now in _grid():
        rec = _record(module.assess_official_close_freshness(fact, now=now, calendar=cal))
        h.update(repr((cn, fn, nn, rec)).encode("utf-8"))
        n += 1
        seen.add((rec[0], rec[2], rec[8]))
    return h.hexdigest(), n, seen


# 在**未改 src**（base c63aab69）時產生；改完後必須逐欄相同。
GOLDEN_DIGEST = "7f4ebfd99bf7961adfce684b17820660ca6fd552f6835c87e9dc9ef61781942d"
GOLDEN_COUNT = 53856


class TestExistingOutputsPinned:
    def test_grid_outputs_are_byte_identical_to_pre_hardening(self):
        digest, n, _seen = _digest_and_stats()
        assert n == GOLDEN_COUNT
        assert digest == GOLDEN_DIGEST

    def test_grid_covers_every_legal_shape(self):
        _d, _n, seen = _digest_and_stats()
        for st, rs, basis in [
            (STATUS_FRESH, REASON_WITHIN_LIMIT, CALENDAR_PROVIDED), (STATUS_FRESH, REASON_WITHIN_LIMIT, CALENDAR_NONE),
            (STATUS_STALE, REASON_BEYOND_LIMIT, CALENDAR_PROVIDED),
            (STATUS_UNDETERMINABLE, REASON_CALENDAR_UNAVAILABLE, CALENDAR_NONE),
            (STATUS_UNDETERMINABLE, REASON_CALENDAR_INCOMPLETE, CALENDAR_PROVIDED),
            (STATUS_UNDETERMINABLE, REASON_DATA_DATE_IN_FUTURE, CALENDAR_PROVIDED), (STATUS_UNDETERMINABLE, REASON_DATA_DATE_IN_FUTURE, CALENDAR_NONE),
            (STATUS_UNDETERMINABLE, REASON_FACT_MISSING, CALENDAR_PROVIDED), (STATUS_UNDETERMINABLE, REASON_FACT_MISSING, CALENDAR_NONE),
            (STATUS_UNDETERMINABLE, REASON_FACT_INVALID, CALENDAR_PROVIDED), (STATUS_UNDETERMINABLE, REASON_FACT_INVALID, CALENDAR_NONE),
        ]:
            assert (st, rs, basis) in seen, (st, rs, basis)


# ═════════════════════ 矛盾物件必須 fail loud ＋ 突變（拿掉每個新檢查，對應測試轉紅）═════════════════════
EVAL = date(2030, 3, 6)
_FRESH = dict(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, evaluated_on=EVAL, data_date=date(2030, 3, 5),
              lag_trading_days_lower=1, lag_trading_days_upper=1, calendar_basis=CALENDAR_PROVIDED, fact_state=FACT_OK,
              policy_detail="detail")
_STALE = dict(_FRESH, status=STATUS_STALE, is_stale=True, reason=REASON_BEYOND_LIMIT, data_date=date(2030, 2, 20),
              lag_trading_days_lower=9, lag_trading_days_upper=9)
_UND_CAL = dict(status=STATUS_UNDETERMINABLE, is_stale=None, reason=REASON_CALENDAR_INCOMPLETE, evaluated_on=EVAL,
                data_date=date(2030, 3, 5), calendar_basis=CALENDAR_PROVIDED, fact_state=FACT_OK)
_UND_FACT = dict(status=STATUS_UNDETERMINABLE, is_stale=None, reason=REASON_FACT_MISSING, evaluated_on=EVAL,
                 calendar_basis=CALENDAR_NONE, fact_state=FACT_MISSING, fact_reason="no_cache")

M_BOTH = "lag bounds must be both None or both set"
M_INT = "lag bounds must be ints"
M_RANGE = "0 <= lower <= upper"
M_NOCAL = "lag lower bound must be 0 without a calendar"
M_PAIR = "data_date and lag bounds must be both set or both None"
M_FACT = "fresh/stale requires an ok fact without fact_reason"
M_SPAN = "inconsistent with data_date..evaluated_on"
M_UND_LAG = "undeterminable must not carry lag bounds or policy_detail"
M_NONOK = "non-ok fact reason inconsistent"
M_OKFACT = "undeterminable (ok fact) requires data_date"
M_FUTURE = "data_date_in_future if and only if"
M_CALREASON = "calendar reason inconsistent with calendar_basis"

CONTRADICTIONS = [
    ("both_or_none_upper_missing", M_BOTH, dict(_FRESH, lag_trading_days_upper=None)),
    ("both_or_none_lower_missing", M_BOTH, dict(_FRESH, lag_trading_days_lower=None)),
    ("bool_lag", M_INT, dict(_FRESH, lag_trading_days_lower=True, lag_trading_days_upper=True)),
    ("float_lag", M_INT, dict(_FRESH, lag_trading_days_lower=1.0, lag_trading_days_upper=1.0)),
    ("lower_gt_upper", M_RANGE, dict(_FRESH, lag_trading_days_lower=2, lag_trading_days_upper=1)),
    ("negative_lower", M_RANGE, dict(_FRESH, lag_trading_days_lower=-1, lag_trading_days_upper=1)),
    ("no_calendar_nonzero_lower", M_NOCAL, dict(_FRESH, calendar_basis=CALENDAR_NONE, lag_trading_days_lower=1)),
    ("fresh_data_date_without_lag", M_PAIR, dict(_FRESH, lag_trading_days_lower=None, lag_trading_days_upper=None)),
    ("stale_lag_without_data_date", M_PAIR, dict(_STALE, data_date=None)),
    ("fresh_with_fact_reason", M_FACT, dict(_FRESH, fact_reason="x")),
    ("fresh_with_missing_fact_state", M_FACT, dict(_FRESH, fact_state=FACT_MISSING)),
    ("fresh_data_date_in_future", M_SPAN, dict(_FRESH, data_date=date(2030, 3, 9), lag_trading_days_lower=0, lag_trading_days_upper=0)),
    ("fresh_upper_exceeds_span", M_SPAN, dict(_FRESH, lag_trading_days_lower=1, lag_trading_days_upper=5)),
    ("fresh_without_policy_detail", M_SPAN, dict(_FRESH, policy_detail=None)),
    ("stale_without_policy_detail", M_SPAN, dict(_STALE, policy_detail="")),
    ("undeterminable_with_lag", M_UND_LAG, dict(_UND_CAL, lag_trading_days_lower=0, lag_trading_days_upper=1)),
    ("undeterminable_with_policy_detail", M_UND_LAG, dict(_UND_CAL, policy_detail="落後 0～1 個交易日")),
    ("fact_missing_with_data_date", M_NONOK, dict(_UND_FACT, data_date=date(2030, 3, 5))),
    ("fact_missing_with_wrong_fact_state", M_NONOK, dict(_UND_FACT, fact_state=FACT_INVALID)),
    ("fact_invalid_without_fact_reason", M_NONOK, dict(_UND_FACT, reason=REASON_FACT_INVALID, fact_state=FACT_INVALID, fact_reason=None)),
    ("calendar_reason_without_data_date", M_OKFACT, dict(_UND_CAL, data_date=None)),
    ("calendar_reason_with_nonok_fact_state", M_OKFACT, dict(_UND_CAL, fact_state=FACT_MISSING)),
    ("calendar_reason_with_fact_reason", M_OKFACT, dict(_UND_CAL, fact_reason="x")),
    ("calendar_reason_but_data_date_future", M_FUTURE, dict(_UND_CAL, data_date=date(2030, 3, 9))),
    ("future_reason_but_data_date_not_future", M_FUTURE, dict(_UND_CAL, reason=REASON_DATA_DATE_IN_FUTURE)),
    ("unavailable_with_provided_basis", M_CALREASON, dict(_UND_CAL, reason=REASON_CALENDAR_UNAVAILABLE)),
    ("incomplete_with_none_basis", M_CALREASON, dict(_UND_CAL, calendar_basis=CALENDAR_NONE)),
]

# 合法的對照組（同一批 builder 的未破壞版本必須建得起來）
LEGAL = [
    dict(_FRESH), dict(_STALE), dict(_UND_CAL), dict(_UND_FACT),
    dict(_UND_CAL, reason=REASON_CALENDAR_UNAVAILABLE, calendar_basis=CALENDAR_NONE),
    dict(_UND_CAL, reason=REASON_DATA_DATE_IN_FUTURE, data_date=date(2030, 3, 9)),
    dict(_UND_FACT, reason=REASON_FACT_INVALID, fact_state=FACT_INVALID, fact_reason="bad"),
    dict(_FRESH, calendar_basis=CALENDAR_NONE, lag_trading_days_lower=0, lag_trading_days_upper=1),
    dict(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, evaluated_on=EVAL),     # 既有測試用的最小物件
]


def _caught(mod, kwargs, msg) -> bool:
    try:
        mod.OfficialCloseFreshness(**kwargs)
    except ValueError as e:
        return msg in str(e)
    except Exception:
        return False
    return False


class TestContradictionsFailLoud:
    @pytest.mark.parametrize("label,msg,kwargs", CONTRADICTIONS, ids=[c[0] for c in CONTRADICTIONS])
    def test_contradictory_object_is_rejected(self, label, msg, kwargs):
        with pytest.raises(ValueError, match=msg.replace("(", r"\(").replace(")", r"\)")):
            OfficialCloseFreshness(**kwargs)

    @pytest.mark.parametrize("kwargs", LEGAL)
    def test_legal_shapes_still_construct(self, kwargs):
        OfficialCloseFreshness(**kwargs)


_RAISE_OF = {
    M_BOTH: 'raise ValueError("lag bounds must be both None or both set")',
    M_INT: 'raise ValueError("lag bounds must be ints")',
    M_RANGE: 'raise ValueError("lag bounds must satisfy 0 <= lower <= upper")',
    M_NOCAL: 'raise ValueError("lag lower bound must be 0 without a calendar")',
    M_PAIR: 'raise ValueError("fresh/stale: data_date and lag bounds must be both set or both None")',
    M_FACT: 'raise ValueError("fresh/stale requires an ok fact without fact_reason")',
    M_SPAN: 'raise ValueError("fresh/stale: lag bounds/policy_detail inconsistent with data_date..evaluated_on")',
    M_UND_LAG: 'raise ValueError("undeterminable must not carry lag bounds or policy_detail")',
    M_NONOK: 'raise ValueError("non-ok fact reason inconsistent with data_date/fact_state/fact_reason")',
    M_OKFACT: 'raise ValueError("undeterminable (ok fact) requires data_date, ok fact_state and no fact_reason")',
    M_FUTURE: 'raise ValueError("data_date_in_future if and only if data_date is after evaluated_on")',
    M_CALREASON: 'raise ValueError("calendar reason inconsistent with calendar_basis")',
}


class TestNewChecksMutations:
    def test_every_new_check_has_a_contradiction_case(self):
        assert {c[1] for c in CONTRADICTIONS} == set(_RAISE_OF)

    @pytest.mark.parametrize("msg", sorted(_RAISE_OF))
    def test_removing_a_check_turns_its_cases_red(self, msg):
        name = "fresh_consistency_mutant"
        mod = load_mutant(FRESH_REL, _RAISE_OF[msg], "pass", name=name)
        try:
            cases = [c for c in CONTRADICTIONS if c[1] == msg]
            assert cases
            for label, m, kwargs in cases:
                assert _caught(fr, kwargs, m) is True, label                  # 真實模組擋得住
                assert _caught(mod, kwargs, m) is False, label                # 拿掉檢查後擋不住 ＝ 對應測試轉紅
        finally:
            drop_mutant(name)
