"""src/services/financial_evidence_fact_service.py 單元測試（離線、決定性、無網路、無時鐘）。

涵蓋：真 adapter 端到端 / 8 種缺口碼逐一 / 真 0 vs legacy 0 / 幣別原樣 / 時區 / PIT 不升格 /
成對不變量違反（手建）/ -0.0 / 輸出性質（frozen、hash、順序、確定性、不改輸入）/ 映射表鎖 /
確定性 fuzz / 突變防守 / 模組純度（AST）/ 輸出字串禁字掃描。

突變防守（class TestMutationGuards）：把某個防線拔掉（monkeypatch），對應的 ``_assert_*`` 輔助函式
必須因此失敗。部分防線有「建構子 __post_init__ 備援」，突變時一併拿掉，否則備援會遮住主防線被拔的事實；
備援本身另由 TestDataclassBackstops 單獨驗證。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import math
import pathlib
import random
import re
from fractions import Fraction
from types import MappingProxyType

import pytest

import src.services.financial_evidence_fact_service as svc
from shared.ui2_contract.models import FieldState
from src.compute.health.financial_health_evidence import (
    BASIS_VALUES,
    COMPANY_TYPES,
    ITEM_NAMES,
    METRIC_NAMES,
    PIT_DECLARED,
    PIT_UNKNOWN,
    STATUSES,
    EvidenceMetric,
    FinancialEvidence,
)
from src.compute.health.financial_period_adapter import (
    GAP_REASON_CODES,
    AdaptedEvidence,
    AdapterGap,
    FinancialPeriodAdapterError,
    RawFinancialPeriod,
    RawObservation,
    build_evidence_from_raw,
)
from src.services.financial_evidence_fact_service import (
    FinancialEvidenceFact,
    FinancialEvidenceFactError,
    FinancialItemFact,
    FinancialMetricFact,
    build_financial_evidence_fact,
)
import shared.staleness as stale_mod
from src.services.financial_evidence_fact_service import (
    FRESHNESS_BEHIND,
    FRESHNESS_CURRENT,
    FRESHNESS_REASON_AFTER_TODAY,
    FRESHNESS_REASON_CODES,
    FRESHNESS_REASON_NOT_QUARTER_END,
    FRESHNESS_REASON_UNDETERMINABLE,
    FRESHNESS_STATUSES,
    FRESHNESS_UNKNOWN,
    FinancialFreshnessJudgement,
    judge_financial_evidence_freshness,
)

TZ = dt.timezone(dt.timedelta(hours=8))
FETCHED = dt.datetime(2026, 11, 1, 12, 0, tzinfo=TZ)
PERIOD_END = dt.date(2026, 9, 30)
PUBLISHED = dt.date(2026, 11, 12)

BASE_ITEMS = {
    "revenue": 1_234_567.0, "cogs": 700_000.0, "gross_profit": 534_567.0,
    "operating_income": 187_654.0, "net_income": 143_210.0,
    "total_assets": 5_432_100.0, "current_assets": 2_345_678.0,
    "current_liabilities": 1_098_765.0, "total_liabilities": 2_468_024.0,
    "equity": 2_964_076.0, "cash": 812_345.0, "inventory": 345_678.0,
    "ocf": 198_765.0, "capex": 50_000.0, "dividends": 30_000.0,
}

OK, MISSING, UNAVAILABLE = FieldState.OK, FieldState.MISSING, FieldState.UNAVAILABLE

#: 預期狀態（⛔ 刻意不 import svc.GAP_STATE：這是獨立的第二份答案，用來對照實作）。
EXPECTED_GAP_STATE = {
    "not_observed": MISSING,
    "source_absent": MISSING,
    "legacy_default_zero": MISSING,
    "legacy_anomaly_reset": MISSING,
    "non_finite_value": MISSING,
    "conflicting_observations": UNAVAILABLE,
    "value_missing_for_reported": MISSING,
    "unrepresentable_value": MISSING,
}


# ── fixture 工具 ─────────────────────────────────────────────────────

def ob(item: str, value=0.0, evidence: str = "source_reported", label: str | None = None, **kw):
    return RawObservation(item=item, value=value, evidence=evidence,
                          source_label=label or f"LBL_{item}", **kw)


def full_obs(overrides: dict | None = None, drop: tuple[str, ...] = ()) -> list[RawObservation]:
    vals = dict(BASE_ITEMS)
    vals.update(overrides or {})
    return [ob(k, v) for k, v in vals.items() if k not in drop]


def make_raw(observations=None, **over) -> RawFinancialPeriod:
    kw = dict(period_end=PERIOD_END, source="TEST:SRC", fetched_at=FETCHED, unit="千元",
              currency="TWD", basis="single_quarter", published_at=PUBLISHED,
              company_type="general",
              observations=full_obs() if observations is None else observations)
    kw.update(over)
    return RawFinancialPeriod(**kw)


def adapt(observations=None, **over) -> AdaptedEvidence:
    return build_evidence_from_raw(make_raw(observations, **over))


def fact_of(observations=None, **over) -> FinancialEvidenceFact:
    return build_financial_evidence_fact(adapt(observations, **over))


def items_of(f: FinancialEvidenceFact) -> dict[str, FinancialItemFact]:
    return {i.item: i for i in f.items}


def metrics_of(f: FinancialEvidenceFact) -> dict[str, FinancialMetricFact]:
    return {m.name: m for m in f.metrics}


def with_evidence(a: AdaptedEvidence, **kw) -> AdaptedEvidence:
    return dataclasses.replace(a, evidence=dataclasses.replace(a.evidence, **kw))


def with_items(a: AdaptedEvidence, **ovr) -> AdaptedEvidence:
    return with_evidence(a, items=MappingProxyType({**a.evidence.items, **ovr}))


def with_gaps(a: AdaptedEvidence, gaps) -> AdaptedEvidence:
    return dataclasses.replace(a, gaps=gaps)


def gap(item: str, code: str = "not_observed", detail: str = "d") -> AdapterGap:
    return AdapterGap(item=item, reason_code=code, detail=detail)


def _cash_obs(*cash_obs: RawObservation) -> list[RawObservation]:
    return full_obs(drop=("cash",)) + list(cash_obs)


#: 每種缺口碼的真 adapter 輸入（以 cash 為受測科目）。
GAP_CASES: dict[str, list[RawObservation]] = {
    "not_observed": full_obs(drop=("cash",)),
    "source_absent": _cash_obs(ob("cash", None, "source_absent")),
    "legacy_default_zero": _cash_obs(ob("cash", 0.0, "legacy_default")),
    "legacy_anomaly_reset": _cash_obs(ob("cash", 0.0, "legacy_reset")),
    "non_finite_value": _cash_obs(ob("cash", float("nan"))),
    "conflicting_observations": _cash_obs(ob("cash", 1.0), ob("cash", 2.0)),
    "value_missing_for_reported": _cash_obs(ob("cash", None)),
    "unrepresentable_value": _cash_obs(ob("cash", Fraction(1, 10 ** 400))),
}


def _must_raise(fn) -> None:
    """fn 必須丟 FinancialEvidenceFactError；用 AssertionError 回報（供突變測試判紅）。"""
    try:
        fn()
    except FinancialEvidenceFactError:
        return
    except Exception as exc:                       # 其他例外外洩 = 違反 fail-closed 收斂
        raise AssertionError(f"預期 FinancialEvidenceFactError，卻外洩 {type(exc).__name__}") from None
    raise AssertionError("預期 FinancialEvidenceFactError 但沒有 raise")


def _assert_metric_passthrough(a: AdaptedEvidence, f: FinancialEvidenceFact) -> None:
    """每個 FinancialMetricFact 的 name／unit_label／formula_id／inputs／reason_code 與 pack 逐一相同。"""
    assert [m.name for m in f.metrics] == list(METRIC_NAMES)
    for m in f.metrics:
        pm = a.evidence.metrics[m.name]
        assert m.unit_label == pm.unit_label
        assert m.formula_id == pm.formula_id
        assert m.inputs == tuple(pm.inputs) and isinstance(m.inputs, tuple)
        assert len(m.inputs) >= 1
        assert m.reason_code == pm.reason_code
        assert m.value == pm.value


def _all_strings(f: FinancialEvidenceFact, *, skip_gap_detail: bool = False):
    for k in ("period_end", "published_at", "fetched_at", "source", "unit", "basis",
              "company_type", "pit_status", "currency"):
        v = getattr(f, k)
        if isinstance(v, str):
            yield v
    for it in f.items:
        yield it.item
        yield it.state.value
        if it.gap_code is not None:
            yield it.gap_code
        if it.gap_detail is not None and not skip_gap_detail:
            yield it.gap_detail
    for m in f.metrics:
        yield m.name
        yield m.state.value
        yield m.unit_label
        yield m.formula_id
        yield from m.inputs
        if m.reason_code is not None:
            yield m.reason_code
    yield from f.limitations


# ── a. 端到端（真 adapter）──────────────────────────────────────────

class TestEndToEnd:
    def test_all_fifteen_items_present(self):
        a = adapt()
        f = build_financial_evidence_fact(a)
        assert a.gaps == ()
        assert [i.item for i in f.items] == list(ITEM_NAMES)
        for i in f.items:
            assert i.state is OK and i.value == BASE_ITEMS[i.item]
            assert i.gap_code is None and i.gap_detail is None
        assert [m.name for m in f.metrics] == list(METRIC_NAMES)
        for m in f.metrics:
            assert m.state is OK and m.value is not None and m.reason_code is None
        # 與 pack 數字逐一相同（不重算）
        for m in f.metrics:
            assert m.value == a.evidence.metrics[m.name].value
        _assert_metric_passthrough(a, f)

    def test_metric_fields_passthrough_across_fixtures(self):
        for obs, over in [(None, {}), ([], {}), (full_obs(drop=("revenue",)), {}),
                          (None, {"company_type": "financial"}), (None, {"basis": None}),
                          (full_obs({"operating_income": 2_500_000.0}), {})]:
            a = adapt(obs, **over)
            _assert_metric_passthrough(a, build_financial_evidence_fact(a))

    def test_header_fields_passthrough(self):
        f = fact_of()
        assert f.period_end == "2026-09-30"
        assert f.published_at == "2026-11-12"
        assert f.fetched_at == "2026-11-01T12:00:00+08:00"
        assert (f.source, f.unit, f.basis, f.company_type, f.currency) == (
            "TEST:SRC", "千元", "single_quarter", "general", "TWD")
        assert f.pit_status == PIT_DECLARED
        assert f.limitations == adapt().evidence.limitations

    def test_only_one_item(self):
        a = adapt([ob("revenue", 100.0)])
        f = build_financial_evidence_fact(a)
        it = items_of(f)
        assert it["revenue"].state is OK and it["revenue"].value == 100.0
        assert len(a.gaps) == 14
        for n in ITEM_NAMES:
            if n != "revenue":
                assert it[n].state is MISSING and it[n].value is None
                assert it[n].gap_code == "not_observed"
        for m in f.metrics:                      # 其餘全缺 → 指標一律 MISSING，無數字
            assert m.state is MISSING and m.value is None and m.reason_code == "missing_input"

    def test_empty_observations(self):
        a = adapt([])
        f = build_financial_evidence_fact(a)
        assert len(f.items) == 15 and len(a.gaps) == 15
        assert all(i.state is MISSING and i.value is None and i.gap_code == "not_observed"
                   for i in f.items)
        assert all(m.state is MISSING and m.value is None for m in f.metrics)

    @pytest.mark.parametrize("code", GAP_REASON_CODES)
    def test_each_gap_code_exactly(self, code):
        a = adapt(GAP_CASES[code])
        assert [g.reason_code for g in a.gaps] == [code]            # 先確認 adapter 真的產生該碼
        f = build_financial_evidence_fact(a)
        cash = items_of(f)["cash"]
        assert cash.state is EXPECTED_GAP_STATE[code]
        assert cash.value is None
        assert cash.gap_code == code
        assert cash.gap_detail == a.gaps[0].detail
        if code == "not_observed":
            assert "cash" in cash.gap_detail                 # 未提供觀測：無來源科目原名
        else:
            assert "cash" in cash.gap_detail and "LBL_cash" in cash.gap_detail
        for n, i in items_of(f).items():
            if n != "cash":
                assert i.state is OK and i.gap_code is None
        # cash 缺 → 依賴 cash 的指標不得有數字
        cr = metrics_of(f)["cash_ratio_pct"]
        assert cr.state is MISSING and cr.value is None

    def test_all_eight_codes_covered(self):
        assert set(GAP_CASES) == set(GAP_REASON_CODES) == set(EXPECTED_GAP_STATE)

    def test_conflicting_is_only_unavailable(self):
        un = [c for c, s in EXPECTED_GAP_STATE.items() if s is UNAVAILABLE]
        assert un == ["conflicting_observations"]

    def test_financial_company_metrics_not_applicable_missing(self):
        f = fact_of(company_type="financial")
        for m in f.metrics:
            assert m.state is MISSING and m.value is None
            assert m.reason_code == "not_applicable_company_type"
        assert all(i.state is OK for i in f.items)               # 科目值仍照實給

    def test_unknown_basis_metrics_reason_preserved(self):
        f = fact_of(basis=None)
        m = metrics_of(f)
        assert f.basis is None
        assert m["gross_margin_pct"].state is MISSING and m["gross_margin_pct"].reason_code == "basis_unknown"
        assert m["cash_ratio_pct"].state is OK                    # 非損益類不受口徑影響

    def test_unit_anomaly_reason_preserved(self):
        f = fact_of(full_obs({"operating_income": 2_500_000.0}))
        m = metrics_of(f)["operating_margin_pct"]
        assert m.state is MISSING and m.value is None and m.reason_code == "unit_anomaly"

    def test_inconsistent_and_negative_reasons_preserved(self):
        f = fact_of(full_obs({"inventory": 9_999_999.0}))
        q = metrics_of(f)["quick_ratio"]
        assert q.state is MISSING and q.value is None and q.reason_code == "inconsistent_input"
        f2 = fact_of(full_obs({"cash": -5.0}))
        c = metrics_of(f2)["cash_ratio_pct"]
        assert c.state is MISSING and c.value is None and c.reason_code == "invalid_negative_input"
        assert items_of(f2)["cash"].state is OK and items_of(f2)["cash"].value == -5.0   # 科目值不被本層改


# ── b. 真 0 vs legacy 0 ─────────────────────────────────────────────

class TestZeroSemantics:
    def test_true_zero_is_ok_and_zero(self):
        f = fact_of(full_obs({"cash": 0.0}))
        c = items_of(f)["cash"]
        assert c.state is OK and c.value == 0.0 and c.gap_code is None
        assert math.copysign(1.0, c.value) == 1.0

    def test_legacy_default_zero_is_missing_none(self):
        f = fact_of(GAP_CASES["legacy_default_zero"])
        c = items_of(f)["cash"]
        assert c.state is MISSING and c.value is None and c.gap_code == "legacy_default_zero"
        assert c.state is not OK

    def test_legacy_reset_is_missing_none(self):
        c = items_of(fact_of(GAP_CASES["legacy_anomaly_reset"]))["cash"]
        assert c.state is MISSING and c.value is None and c.gap_code == "legacy_anomaly_reset"

    def test_never_zero_for_any_gap(self):
        for code, obs in GAP_CASES.items():
            c = items_of(fact_of(obs))["cash"]
            assert c.value is None, code

    def test_zero_denominator_metric_not_a_number(self):
        f = fact_of(full_obs({"total_assets": 0.0}))
        m = metrics_of(f)["cash_ratio_pct"]
        assert m.state is MISSING and m.value is None and m.reason_code == "zero_denominator"


# ── c. 幣別 ─────────────────────────────────────────────────────────

class TestCurrency:
    @pytest.mark.parametrize("cur", ["TWD", "twd", " twd ", "NT$", "新台幣", "USD"])
    def test_preserved_verbatim(self, cur):
        f = fact_of(currency=cur)
        assert f.currency == cur

    @pytest.mark.parametrize("bad", ["", "   ", "\t\n", None, 5, b"TWD", ("TWD",)])
    def test_invalid_currency_raises(self, bad):
        a = dataclasses.replace(adapt(), currency=bad)
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_unit_preserved_verbatim(self):
        assert fact_of(unit=" 千元 ").unit == " 千元 "

    def test_source_preserved_verbatim(self):
        assert fact_of(source=" Src:X ").source == " Src:X "


# ── d. 時間 / 時區 ──────────────────────────────────────────────────

class TestTimes:
    def test_offset_plus_8_preserved(self):
        f = fact_of(fetched_at=dt.datetime(2026, 11, 1, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=8))))
        assert f.fetched_at.endswith("+08:00") and f.fetched_at.startswith("2026-11-01T12:00:00")

    def test_utc_preserved_not_converted(self):
        f = fact_of(fetched_at=dt.datetime(2026, 11, 1, 4, 0, tzinfo=dt.timezone.utc))
        assert f.fetched_at == "2026-11-01T04:00:00+00:00"

    def test_negative_offset_and_microseconds_preserved(self):
        d = dt.datetime(2026, 11, 1, 1, 2, 3, 456789, tzinfo=dt.timezone(dt.timedelta(hours=-5)))
        assert fact_of(fetched_at=d).fetched_at == d.isoformat()

    def test_naive_fetched_at_rejected(self):
        a = with_evidence(adapt(), fetched_at=dt.datetime(2026, 11, 1, 12, 0))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_tzinfo_with_none_offset_rejected(self):
        class _NoOffset(dt.tzinfo):
            def utcoffset(self, d):
                return None

            def dst(self, d):
                return None

        a = with_evidence(adapt(), fetched_at=dt.datetime(2026, 11, 1, tzinfo=_NoOffset()))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    @pytest.mark.parametrize("bad", [dt.datetime(2026, 9, 30), "2026-11-01", None, 20261101])
    def test_non_datetime_fetched_at_rejected(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), fetched_at=bad))

    @pytest.mark.parametrize("bad", [dt.datetime(2026, 9, 30), dt.datetime(2026, 9, 30, tzinfo=TZ),
                                     "2026-09-30", None, 20260930])
    def test_period_end_must_be_plain_date(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), period_end=bad))

    def test_published_before_period_end_rejected(self):
        a = with_evidence(adapt(), published_at=dt.date(2026, 9, 29))
        with pytest.raises(FinancialEvidenceFactError, match="早於"):
            build_financial_evidence_fact(a)

    def test_published_same_day_as_period_end_allowed(self):
        f = fact_of(published_at=PERIOD_END)
        assert f.published_at == f.period_end == "2026-09-30"

    @pytest.mark.parametrize("bad", [dt.datetime(2026, 11, 12), "2026-11-12", 20261112])
    def test_published_must_be_plain_date_or_none(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), published_at=bad))

    def test_period_end_not_used_as_published(self):
        f = fact_of(published_at=None)
        assert f.published_at is None and f.period_end == "2026-09-30"


# ── e. PIT 不升格 ───────────────────────────────────────────────────

class TestPit:
    def test_unknown_when_no_published_at(self):
        f = fact_of(published_at=None)
        assert f.pit_status == PIT_UNKNOWN == "unknown_publication_date"
        assert f.published_at is None

    def test_declared_when_published_at_given(self):
        f = fact_of()
        assert f.pit_status == PIT_DECLARED == "published_at_declared"
        assert f.published_at == "2026-11-12"

    def test_inconsistent_declared_without_date_rejected(self):
        a = with_evidence(adapt(published_at=None), pit_status=PIT_DECLARED)
        with pytest.raises(FinancialEvidenceFactError, match="不一致"):
            build_financial_evidence_fact(a)

    def test_inconsistent_unknown_with_date_rejected(self):
        a = with_evidence(adapt(), pit_status=PIT_UNKNOWN)
        with pytest.raises(FinancialEvidenceFactError, match="不一致"):
            build_financial_evidence_fact(a)

    @pytest.mark.parametrize("bad", ["verified", "pit_verified", "", None, 1])
    def test_unknown_pit_values_rejected(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), pit_status=bad))

    def test_verified_never_in_output(self):
        for f in (fact_of(), fact_of(published_at=None), fact_of(company_type="financial")):
            assert not any("verified" in s.lower() for s in _all_strings(f))

    def test_field_names_keep_period_end_and_published_separate(self):
        names = {x.name for x in dataclasses.fields(FinancialEvidenceFact)}
        assert {"period_end", "published_at", "fetched_at", "pit_status"} <= names


# ── f. 成對不變量違反（手建）────────────────────────────────────────

class TestPairingViolations:
    def _a_missing_revenue(self) -> AdaptedEvidence:
        a = adapt(full_obs(drop=("revenue",)))
        assert len(a.gaps) == 1 and a.gaps[0].item == "revenue"
        return a

    def test_missing_one_gap(self):
        a = with_gaps(self._a_missing_revenue(), ())
        with pytest.raises(FinancialEvidenceFactError, match="不成對"):
            build_financial_evidence_fact(a)

    def test_extra_gap_for_valued_item(self):
        a = with_gaps(adapt(), (gap("cash"),))
        with pytest.raises(FinancialEvidenceFactError, match="不成對"):
            build_financial_evidence_fact(a)

    def test_duplicate_gap_items(self):
        base = self._a_missing_revenue()
        g = base.gaps[0]
        with pytest.raises(FinancialEvidenceFactError, match="重複"):
            build_financial_evidence_fact(with_gaps(base, (g, g)))

    def test_gap_set_differs_from_none_set(self):
        base = self._a_missing_revenue()
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, (gap("cash"),)))

    def test_gaps_not_tuple(self):
        base = self._a_missing_revenue()
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, list(base.gaps)))

    def test_gap_element_wrong_type(self):
        base = self._a_missing_revenue()
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, ("revenue",)))

    def test_gap_detail_not_str(self):
        base = self._a_missing_revenue()
        g = dataclasses.replace(base.gaps[0])
        object.__setattr__(g, "detail", None)
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, (g,)))

    def test_gap_item_unknown_bypassed(self):
        base = self._a_missing_revenue()
        g = dataclasses.replace(base.gaps[0])
        object.__setattr__(g, "item", "not_an_item")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, (g,)))

    @pytest.mark.parametrize("drop", ["revenue", "capex", "dividends"])
    def test_items_missing_key(self, drop):
        a = adapt()
        items = {k: v for k, v in a.evidence.items.items() if k != drop}
        with pytest.raises(FinancialEvidenceFactError, match="鍵集合") as ei:
            build_financial_evidence_fact(with_evidence(a, items=MappingProxyType(items)))
        assert not isinstance(ei.value, KeyError)

    def test_items_extra_key(self):
        a = adapt()
        items = {**a.evidence.items, "bogus": 1.0}
        with pytest.raises(FinancialEvidenceFactError, match="鍵集合"):
            build_financial_evidence_fact(with_evidence(a, items=MappingProxyType(items)))

    def test_items_non_str_extra_key(self):
        a = adapt()
        items = {**a.evidence.items, 7: 1.0}
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(a, items=MappingProxyType(items)))

    def test_items_not_mapping(self):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), items=[1.0] * 15))

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), True, False, 5, "1.0",
                                     Fraction(1, 2)])
    def test_bad_item_values_rejected(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_items(adapt(), cash=bad))

    @pytest.mark.parametrize("field,val", [
        ("input_issues", ("non_finite_item:cash",)),
        ("input_issues", ["x"]),
        ("input_issues", "non_finite_item:cash"),
        ("input_issues", None),
    ])
    def test_input_issues_non_empty_or_malformed(self, field, val):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), **{field: val}))

    def test_input_issues_message_names_issue(self):
        with pytest.raises(FinancialEvidenceFactError, match="non_finite_item:cash"):
            build_financial_evidence_fact(with_evidence(adapt(), input_issues=("non_finite_item:cash",)))

    def test_metrics_missing_key(self):
        a = adapt()
        ms = {k: v for k, v in a.evidence.metrics.items() if k != "quick_ratio"}
        with pytest.raises(FinancialEvidenceFactError, match="METRIC_NAMES"):
            build_financial_evidence_fact(with_evidence(a, metrics=MappingProxyType(ms)))

    def test_metrics_wrong_order(self):
        a = adapt()
        ms = dict(reversed(list(a.evidence.metrics.items())))
        with pytest.raises(FinancialEvidenceFactError, match="METRIC_NAMES"):
            build_financial_evidence_fact(with_evidence(a, metrics=MappingProxyType(ms)))

    def test_metrics_extra_key(self):
        a = adapt()
        ms = {**a.evidence.metrics, "extra": a.evidence.metrics["quick_ratio"]}
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(a, metrics=MappingProxyType(ms)))

    def test_metric_not_evidencemetric(self):
        a = adapt()
        ms = {**a.evidence.metrics, "quick_ratio": 1.0}
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(a, metrics=MappingProxyType(ms)))

    def test_metrics_not_mapping(self):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), metrics=list(METRIC_NAMES)))

    def _swap_metric(self, a: AdaptedEvidence, slot: str, **bypass) -> AdaptedEvidence:
        m = dataclasses.replace(a.evidence.metrics[slot])
        for k, v in bypass.items():
            object.__setattr__(m, k, v)
        return with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, slot: m}))

    @pytest.mark.parametrize("bad", [None, float("nan"), float("inf"), 1, True])
    def test_ok_metric_bad_value(self, bad):
        a = self._swap_metric(adapt(), "gross_margin_pct", value=bad)
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_ok_metric_with_reason_code(self):
        a = self._swap_metric(adapt(), "gross_margin_pct", reason_code="missing_input")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_non_ok_metric_with_value(self):
        a = adapt(full_obs(drop=("revenue",)))
        assert a.evidence.metrics["gross_margin_pct"].status == "unknown"
        with pytest.raises(FinancialEvidenceFactError, match="不得有 value"):
            build_financial_evidence_fact(self._swap_metric(a, "gross_margin_pct", value=12.3))

    def test_non_ok_metric_without_reason(self):
        a = adapt(full_obs(drop=("revenue",)))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(self._swap_metric(a, "gross_margin_pct", reason_code=None))

    def test_metric_unknown_status(self):
        a = self._swap_metric(adapt(), "gross_margin_pct", status="stale")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_metric_name_mismatch(self):
        a = self._swap_metric(adapt(), "gross_margin_pct", name="net_margin_pct")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    @pytest.mark.parametrize("bad", [None, "x", 1, {}, [], object()])
    def test_wrong_top_types(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(bad)

    def test_evidence_wrong_type(self):
        a = dataclasses.replace(adapt(), evidence={"items": {}})
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_passing_evidence_itself_rejected(self):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(adapt().evidence)

    def test_unknown_company_type_and_basis_rejected(self):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), company_type="bank"))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), basis="ttm"))

    @pytest.mark.parametrize("bad", [None, [1], ("ok", 1), "text"])
    def test_limitations_must_be_str_tuple(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_evidence(adapt(), limitations=bad))

    def test_limitations_list_converted_to_tuple(self):
        f = build_financial_evidence_fact(with_evidence(adapt(), limitations=["a", "b"]))
        assert f.limitations == ("a", "b") and isinstance(f.limitations, tuple)

    def test_source_unit_empty_rejected(self):
        for fname in ("source", "unit"):
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(with_evidence(adapt(), **{fname: "  "}))

    def test_no_non_fact_exception_leaks(self):
        """任何手建畸形輸入只能得到 FinancialEvidenceFactError（不得是 KeyError／TypeError 等）。"""
        a = adapt()
        weird = [
            with_evidence(a, items=MappingProxyType({})),
            with_evidence(a, items=None),
            with_evidence(a, metrics=None),
            with_evidence(a, period_end=object()),
            with_evidence(a, fetched_at=object()),
            with_evidence(a, input_issues=object()),
            dataclasses.replace(a, gaps=None),
            dataclasses.replace(a, currency=object()),
        ]
        for w in weird:
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(w)

    def test_gap_unknown_code_bypassed(self):
        base = adapt(full_obs(drop=("revenue",)))
        g = dataclasses.replace(base.gaps[0])
        object.__setattr__(g, "reason_code", "weird_code")
        with pytest.raises(FinancialEvidenceFactError, match="未知"):
            build_financial_evidence_fact(with_gaps(base, (g,)))


# ── g. -0.0 ─────────────────────────────────────────────────────────

class TestNegativeZero:
    def test_item_negative_zero_normalized(self):
        a = with_items(adapt(), cash=-0.0)
        f = build_financial_evidence_fact(a)
        v = items_of(f)["cash"].value
        assert v == 0.0 and math.copysign(1.0, v) == 1.0
        assert items_of(f)["cash"].state is OK

    def test_adapter_path_negative_zero(self):
        f = fact_of(full_obs({"cash": -0.0}))
        v = items_of(f)["cash"].value
        assert math.copysign(1.0, v) == 1.0

    def test_no_negative_zero_anywhere(self):
        a = with_items(adapt(), cash=-0.0, capex=-0.0)
        f = build_financial_evidence_fact(a)
        for i in f.items:
            if i.value is not None:
                assert math.copysign(1.0, i.value) == 1.0
        for m in f.metrics:
            if m.value is not None:
                assert math.copysign(1.0, m.value) == 1.0

    def test_metric_negative_zero_normalized(self):
        a = adapt()
        m = dataclasses.replace(a.evidence.metrics["gross_margin_pct"])
        object.__setattr__(m, "value", -0.0)
        a2 = with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, "gross_margin_pct": m}))
        out = metrics_of(build_financial_evidence_fact(a2))["gross_margin_pct"]
        assert out.value == 0.0 and math.copysign(1.0, out.value) == 1.0

    def test_numpy_float_accepted_and_plain(self):
        np = pytest.importorskip("numpy")
        f = build_financial_evidence_fact(with_items(adapt(), cash=np.float64(3.5)))
        v = items_of(f)["cash"].value
        assert v == 3.5 and type(v) is float


# ── h. 輸出性質 ─────────────────────────────────────────────────────

class TestOutputProperties:
    def test_frozen(self):
        f = fact_of()
        with pytest.raises(dataclasses.FrozenInstanceError):
            f.currency = "X"                                   # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            f.items[0].value = 1.0                             # type: ignore[misc]
        with pytest.raises(dataclasses.FrozenInstanceError):
            f.metrics[0].state = MISSING                       # type: ignore[misc]

    def test_hashable_and_stable(self):
        for f in (fact_of(), fact_of([]), fact_of(GAP_CASES["conflicting_observations"]),
                  fact_of(company_type="etf", published_at=None)):
            assert isinstance(hash(f), int)
            assert hash(f) == hash(dataclasses.replace(f))

    def test_ordering_and_counts(self):
        f = fact_of(full_obs(drop=("cash", "capex")))
        assert len(f.items) == 15 and [i.item for i in f.items] == list(ITEM_NAMES)
        assert len(f.metrics) == 8 and [m.name for m in f.metrics] == list(METRIC_NAMES)

    def test_all_tuples_and_str_dates(self):
        f = fact_of()
        assert isinstance(f.items, tuple) and isinstance(f.metrics, tuple)
        assert isinstance(f.limitations, tuple)
        for m in f.metrics:
            assert isinstance(m.inputs, tuple)
        for k in ("period_end", "published_at", "fetched_at"):
            assert isinstance(getattr(f, k), str)
        # ISO 可回讀
        assert dt.date.fromisoformat(f.period_end) == PERIOD_END
        assert dt.datetime.fromisoformat(f.fetched_at) == FETCHED

    def test_deterministic(self):
        a = adapt(GAP_CASES["conflicting_observations"])
        assert build_financial_evidence_fact(a) == build_financial_evidence_fact(a)
        assert fact_of() == fact_of()

    def test_input_not_mutated(self):
        a = adapt(GAP_CASES["not_observed"])

        def snap(x: AdaptedEvidence):
            e = x.evidence
            return (dict(e.items), tuple(e.metrics.items()), e.limitations, e.input_issues,
                    e.fetched_at, e.period_end, e.published_at, e.pit_status,
                    x.gaps, x.currency, id(x.evidence), id(x.gaps))

        before = snap(a)
        build_financial_evidence_fact(a)
        assert snap(a) == before

    def test_only_allowed_states_in_fixtures(self):
        seen = set()
        for obs in list(GAP_CASES.values()) + [None, []]:
            f = fact_of(obs)
            seen |= {i.state for i in f.items} | {m.state for m in f.metrics}
        assert seen <= {OK, MISSING, UNAVAILABLE}
        assert FieldState.STALE not in seen and FieldState.NOT_EVALUATED not in seen

    def test_value_gap_exclusive(self):
        for obs in list(GAP_CASES.values()):
            for i in fact_of(obs).items:
                assert (i.value is None) != (i.gap_code is None)

    def test_gap_count_matches(self):
        for obs in list(GAP_CASES.values()):
            a = adapt(obs)
            f = build_financial_evidence_fact(a)
            assert sum(1 for i in f.items if i.value is not None) + len(a.gaps) == 15
            assert sum(1 for i in f.items if i.gap_code is not None) == len(a.gaps)


# ── 建構子備援（獨立於 builder）────────────────────────────────────

class TestDataclassBackstops:
    def test_item_value_and_gap_exclusive(self):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", OK, 1.0, "not_observed", "d")
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", MISSING, None, None, None)

    def test_item_state_value_consistency(self):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", MISSING, 1.0, None, None)
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", OK, None, "not_observed", "d")

    def test_item_gap_state_must_match_mapping(self):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", MISSING, None, "conflicting_observations", "d")
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", UNAVAILABLE, None, "legacy_default_zero", "d")

    @pytest.mark.parametrize("state", [FieldState.STALE, FieldState.NOT_EVALUATED])
    def test_item_forbidden_states(self, state):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", state, None, "not_observed", "d")

    @pytest.mark.parametrize("v", [float("nan"), float("inf"), -0.0, 1, True])
    def test_item_value_rejected(self, v):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", OK, v, None, None)

    def test_item_unknown_name(self):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("bogus", OK, 1.0, None, None)

    def test_metric_rules(self):
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", MISSING, 1.0, "%", "missing_input", "f", ())
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", MISSING, None, "%", None, "f", ())
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", OK, None, "%", None, "f", ())
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", OK, 1.0, "%", "x", "f", ())
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", UNAVAILABLE, None, "%", "x", "f", ())
        with pytest.raises(FinancialEvidenceFactError):
            FinancialMetricFact("gross_margin_pct", OK, 1.0, "%", None, "f", ["a"])   # type: ignore[arg-type]

    def test_fact_pit_consistency(self):
        f = fact_of()
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, pit_status=PIT_UNKNOWN)
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, published_at=None)
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, items=list(f.items))                  # type: ignore[arg-type]


# ── i. 映射表鎖 ─────────────────────────────────────────────────────

class TestMappingLocks:
    def test_gap_state_keys_equal_gap_reason_codes(self):
        assert set(svc.GAP_STATE) == set(GAP_REASON_CODES)
        assert len(svc.GAP_STATE) == len(GAP_REASON_CODES) == 8

    def test_gap_state_values_match_independent_expectation(self):
        assert svc.GAP_STATE == EXPECTED_GAP_STATE

    def test_metric_state_keys_equal_statuses(self):
        assert set(svc.METRIC_STATE) == set(STATUSES)
        assert svc.METRIC_STATE["ok"] is OK
        assert svc.METRIC_STATE["unknown"] is MISSING
        assert svc.METRIC_STATE["not_applicable"] is MISSING

    def test_mapping_uses_only_three_states(self):
        used = set(svc.GAP_STATE.values()) | set(svc.METRIC_STATE.values())
        assert used <= {OK, MISSING, UNAVAILABLE}

    def test_gap_state_has_no_ok(self):
        assert OK not in set(svc.GAP_STATE.values())

    def test_unknown_gap_code_via_bypass_raises(self):
        base = adapt(full_obs(drop=("revenue",)))
        g = dataclasses.replace(base.gaps[0])
        object.__setattr__(g, "reason_code", "brand_new_code")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(with_gaps(base, (g,)))

    def test_module_gap_state_is_single_dict(self):
        """GAP_STATE 只在一處定義（原始碼層：module-level 賦值恰一次）。"""
        tree = ast.parse(pathlib.Path(svc.__file__).read_text(encoding="utf-8"))
        n = sum(1 for node in tree.body
                if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "GAP_STATE")
        assert n == 1


# ── j. 確定性 fuzz ──────────────────────────────────────────────────

_FUZZ_VALUES = [0.0, -0.0, 1.5, -2.25, 1e-310, 5e-324, 1e300, -1e300, 123456.789, 2 ** 53 + 1,
                Fraction(1, 3), 0, 7, -3]
_SCENARIOS = ("omit", "reported", "reported", "reported", "nan", "inf", "ninf", "none_reported",
              "absent", "legacy_default", "legacy_reset", "dup_same", "conflict", "underflow",
              "neg_underflow")
_TZS = [dt.timezone.utc, TZ, dt.timezone(dt.timedelta(hours=-5)), dt.timezone(dt.timedelta(hours=5, minutes=30))]
_CURS = ["TWD", "twd", " twd ", "USD", "NT$"]


def _fuzz_raw(rng: random.Random) -> RawFinancialPeriod:
    obs: list[RawObservation] = []
    for name in ITEM_NAMES:
        sc = rng.choice(_SCENARIOS)
        if sc == "omit":
            continue
        if sc == "reported":
            obs.append(ob(name, rng.choice(_FUZZ_VALUES + [rng.uniform(-1e6, 1e6)])))
        elif sc == "nan":
            obs.append(ob(name, float("nan")))
        elif sc == "inf":
            obs.append(ob(name, float("inf")))
        elif sc == "ninf":
            obs.append(ob(name, float("-inf")))
        elif sc == "none_reported":
            obs.append(ob(name, None))
        elif sc == "absent":
            obs.append(ob(name, None, "source_absent"))
        elif sc == "legacy_default":
            obs.append(ob(name, 0.0, "legacy_default"))
        elif sc == "legacy_reset":
            obs.append(ob(name, 0.0, "legacy_reset"))
        elif sc == "dup_same":
            v = rng.uniform(1.0, 1e5)
            obs.extend([ob(name, v), ob(name, v, label=f"ALT_{name}")])
        elif sc == "conflict":
            v = rng.uniform(1.0, 1e5)
            obs.extend([ob(name, v), ob(name, v + 1.0)])
        elif sc == "underflow":
            obs.append(ob(name, Fraction(1, 10 ** 400)))
        elif sc == "neg_underflow":
            obs.append(ob(name, Fraction(-1, 10 ** 400)))
    rng.shuffle(obs)
    pe = dt.date(2026, 6, 30)
    pub = None if rng.random() < 0.4 else pe + dt.timedelta(days=rng.randint(0, 90))
    return RawFinancialPeriod(
        period_end=pe, source=rng.choice(["TEST:A", "TEST:B"]),
        fetched_at=dt.datetime(2026, 11, 1, rng.randint(0, 23), rng.randint(0, 59),
                               tzinfo=rng.choice(_TZS)),
        unit=rng.choice(["千元", "元"]), currency=rng.choice(_CURS),
        basis=rng.choice([None, "single_quarter", "cumulative"]), published_at=pub,
        company_type=rng.choice(list(COMPANY_TYPES)), observations=obs)


class TestFuzz:
    def test_deterministic_fuzz(self):
        rng = random.Random(20261129)
        accepted = 0
        codes_seen: set[str] = set()
        states_seen: set[FieldState] = set()
        n = 400
        for _ in range(n):
            raw = _fuzz_raw(rng)
            try:
                a = build_evidence_from_raw(raw)
            except FinancialPeriodAdapterError:
                continue
            accepted += 1
            f = build_financial_evidence_fact(a)
            # 成對不變量
            assert len(f.items) == 15 and len(f.metrics) == 8
            assert [i.item for i in f.items] == list(ITEM_NAMES)
            valued = [i for i in f.items if i.value is not None]
            gapped = [i for i in f.items if i.gap_code is not None]
            assert len(valued) + len(a.gaps) == 15
            assert len(gapped) == len(a.gaps)
            assert {i.item for i in gapped} == {g.item for g in a.gaps}
            for g in a.gaps:
                i = items_of(f)[g.item]
                assert i.gap_code == g.reason_code and i.gap_detail == g.detail
                assert i.state is EXPECTED_GAP_STATE[g.reason_code] and i.value is None
                codes_seen.add(g.reason_code)
            for i in valued:
                assert i.state is OK and a.evidence.items[i.item] is not None
                assert i.value == a.evidence.items[i.item]
                assert math.isfinite(i.value)
                if i.value == 0.0:
                    assert math.copysign(1.0, i.value) == 1.0      # 真 0 一律 +0.0
            for m in f.metrics:
                pm = a.evidence.metrics[m.name]
                assert (m.state is OK) == (pm.status == "ok")
                assert m.value == pm.value and m.reason_code == pm.reason_code
                if m.state is not OK:
                    assert m.value is None
            states_seen |= {i.state for i in f.items} | {m.state for m in f.metrics}
            # 幣別／PIT／時間
            assert f.currency == raw.currency
            assert f.pit_status == (PIT_UNKNOWN if raw.published_at is None else PIT_DECLARED)
            assert f.fetched_at == raw.fetched_at.isoformat()
            assert f.period_end == raw.period_end.isoformat()
            assert (f.published_at is None) == (raw.published_at is None)
            hash(f)
            _assert_metric_passthrough(a, f)
            assert dataclasses.replace(f) == f                  # 真實輸出不會被建構子備援誤拒
        assert accepted >= int(n * 0.9)
        assert states_seen <= {OK, MISSING, UNAVAILABLE}
        assert {"not_observed", "legacy_default_zero", "legacy_anomaly_reset", "non_finite_value",
                "conflicting_observations", "unrepresentable_value", "source_absent",
                "value_missing_for_reported"} <= codes_seen

    def test_fuzz_is_reproducible(self):
        def run(seed):
            rng = random.Random(seed)
            out = []
            for _ in range(60):
                try:
                    out.append(build_financial_evidence_fact(build_evidence_from_raw(_fuzz_raw(rng))))
                except FinancialPeriodAdapterError:
                    out.append(None)
            return out

        assert run(20261129) == run(20261129)


# ── k. 突變防守 ─────────────────────────────────────────────────────

def _assert_pairing_enforced() -> None:
    _must_raise(lambda: build_financial_evidence_fact(with_gaps(adapt(), (gap("cash"),))))
    base = adapt(full_obs(drop=("revenue",)))
    _must_raise(lambda: build_financial_evidence_fact(with_gaps(base, (base.gaps[0], base.gaps[0]))))


def _assert_conflict_unavailable() -> None:
    f = fact_of(GAP_CASES["conflicting_observations"])
    c = items_of(f)["cash"]
    assert c.state is UNAVAILABLE and c.value is None and c.gap_code == "conflicting_observations"


def _assert_legacy_default_missing_none() -> None:
    f = fact_of(GAP_CASES["legacy_default_zero"])
    c = items_of(f)["cash"]
    assert c.state is MISSING and c.value is None and c.gap_code == "legacy_default_zero"


def _assert_currency_kept() -> None:
    assert fact_of(currency=" twd ").currency == " twd "
    assert fact_of(currency="NT$").currency == "NT$"


def _assert_currency_validated() -> None:
    for bad in ("", "   ", None, 5):
        _must_raise(lambda b=bad: build_financial_evidence_fact(dataclasses.replace(adapt(), currency=b)))


def _assert_input_issues_rejected() -> None:
    _must_raise(lambda: build_financial_evidence_fact(
        with_evidence(adapt(), input_issues=("non_finite_item:cash",))))


def _assert_nonok_metrics_missing_no_value() -> None:
    f = fact_of(full_obs(drop=("revenue",)))
    unknown = [m for m in f.metrics if m.reason_code is not None]
    assert unknown, "fixture 應含非 ok 指標"
    for m in unknown:
        assert m.state is MISSING and m.value is None


def _assert_negative_zero_normalized() -> None:
    f = build_financial_evidence_fact(with_items(adapt(), cash=-0.0))
    v = items_of(f)["cash"].value
    assert v == 0.0 and math.copysign(1.0, v) == 1.0


def _assert_pit_consistency_enforced() -> None:
    _must_raise(lambda: build_financial_evidence_fact(
        with_evidence(adapt(published_at=None), pit_status=PIT_DECLARED)))
    _must_raise(lambda: build_financial_evidence_fact(with_evidence(adapt(), pit_status="verified")))


def _assert_published_not_before_period_end() -> None:
    _must_raise(lambda: build_financial_evidence_fact(
        with_evidence(adapt(), published_at=dt.date(2026, 9, 29))))


def _assert_naive_fetched_rejected() -> None:
    _must_raise(lambda: build_financial_evidence_fact(
        with_evidence(adapt(), fetched_at=dt.datetime(2026, 11, 1, 12, 0))))


def _noop_post_init(self) -> None:           # 供突變時拿掉建構子備援
    return None


class TestMutationGuards:
    _RED = (AssertionError, FinancialEvidenceFactError)

    def test_baseline_unmutated_passes(self):
        for fn in (_assert_pairing_enforced, _assert_conflict_unavailable,
                   _assert_legacy_default_missing_none, _assert_currency_kept,
                   _assert_currency_validated, _assert_input_issues_rejected,
                   _assert_nonok_metrics_missing_no_value, _assert_negative_zero_normalized,
                   _assert_pit_consistency_enforced, _assert_published_not_before_period_end,
                   _assert_naive_fetched_rejected):
            fn()

    def test_remove_pairing_check_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_pair_gaps", lambda values, gaps: {g.item: g for g in gaps})
        with pytest.raises(self._RED):
            _assert_pairing_enforced()

    def test_conflicting_mapped_to_missing_goes_red(self, monkeypatch):
        monkeypatch.setitem(svc.GAP_STATE, "conflicting_observations", MISSING)
        with pytest.raises(self._RED):
            _assert_conflict_unavailable()

    def test_legacy_default_mapped_to_ok_goes_red(self, monkeypatch):
        monkeypatch.setitem(svc.GAP_STATE, "legacy_default_zero", OK)
        with pytest.raises(self._RED):
            _assert_legacy_default_missing_none()

    def test_legacy_default_filled_as_true_zero_goes_red(self, monkeypatch):
        """更狠的突變：把 legacy 假 0 當真 0 補進去（連建構子備援都過得了）→ 斷言必紅。"""
        orig = svc._item_facts

        def bad(values, gap_by_item):
            vals = dict(values)
            rest = {}
            for k, g in gap_by_item.items():
                if g.reason_code == "legacy_default_zero":
                    vals[k] = 0.0
                else:
                    rest[k] = g
            return orig(vals, rest)

        monkeypatch.setattr(svc, "_item_facts", bad)
        with pytest.raises(self._RED):
            _assert_legacy_default_missing_none()

    def test_currency_dropped_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_currency", lambda c: "")
        with pytest.raises(self._RED):
            _assert_currency_kept()

    def test_currency_stripped_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_currency", lambda c: c.strip().upper())
        with pytest.raises(self._RED):
            _assert_currency_kept()

    def test_currency_validation_removed_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_currency", lambda c: c)
        monkeypatch.setattr(FinancialEvidenceFact, "__post_init__", _noop_post_init)   # 拿掉備援
        with pytest.raises(self._RED):
            _assert_currency_validated()

    def test_input_issues_silently_passed_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_input_issues", lambda e: None)
        with pytest.raises(self._RED):
            _assert_input_issues_rejected()

    def test_nonok_metric_state_mapped_ok_goes_red(self, monkeypatch):
        monkeypatch.setitem(svc.METRIC_STATE, "unknown", OK)
        monkeypatch.setattr(FinancialMetricFact, "__post_init__", _noop_post_init)   # 拿掉備援
        with pytest.raises(self._RED):
            _assert_nonok_metrics_missing_no_value()

    def test_nonok_metric_state_mapped_ok_alone_goes_red(self, monkeypatch):
        """不拿掉備援：備援本身就會讓這個突變 raise（亦為紅）。"""
        monkeypatch.setitem(svc.METRIC_STATE, "unknown", OK)
        with pytest.raises(self._RED):
            _assert_nonok_metrics_missing_no_value()

    def test_negative_zero_not_normalized_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_pos_zero", lambda x: x)
        monkeypatch.setattr(FinancialItemFact, "__post_init__", _noop_post_init)     # 拿掉備援
        with pytest.raises(self._RED):
            _assert_negative_zero_normalized()

    def test_negative_zero_not_normalized_alone_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_pos_zero", lambda x: x)
        with pytest.raises(self._RED):
            _assert_negative_zero_normalized()

    def test_pit_check_removed_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_pit", lambda e: e.pit_status)
        monkeypatch.setattr(FinancialEvidenceFact, "__post_init__", _noop_post_init)
        with pytest.raises(self._RED):
            _assert_pit_consistency_enforced()

    def test_pit_upgraded_to_verified_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_check_pit", lambda e: "verified")
        monkeypatch.setattr(FinancialEvidenceFact, "__post_init__", _noop_post_init)
        with pytest.raises(self._RED):
            _assert_pit_consistency_enforced()

    def test_published_check_removed_goes_red(self, monkeypatch):
        orig = svc._check_times

        def lenient(e):
            return (e.period_end.isoformat(),
                    None if e.published_at is None else e.published_at.isoformat(),
                    e.fetched_at.isoformat())

        monkeypatch.setattr(svc, "_check_times", lenient)
        with pytest.raises(self._RED):
            _assert_published_not_before_period_end()
        assert orig is not lenient

    def test_tz_check_removed_goes_red(self, monkeypatch):
        def lenient(e):
            return (e.period_end.isoformat(),
                    None if e.published_at is None else e.published_at.isoformat(),
                    e.fetched_at.isoformat())

        monkeypatch.setattr(svc, "_check_times", lenient)
        with pytest.raises(self._RED):
            _assert_naive_fetched_rejected()

    def test_fetched_at_converted_to_utc_goes_red(self, monkeypatch):
        orig = svc._check_times

        def to_utc(e):
            pe, pa, fa = orig(e)
            return pe, pa, e.fetched_at.astimezone(dt.timezone.utc).isoformat()

        monkeypatch.setattr(svc, "_check_times", to_utc)
        with pytest.raises(self._RED):
            assert fact_of().fetched_at == "2026-11-01T12:00:00+08:00"


# ── SF-1：fetched_at utcoffset 只讀一次、輸出回讀一致 ──────────────────

class _SeqTz(dt.tzinfo):
    """每次 utcoffset() 依序回傳 seq 的下一個值（用完停在最後一個）；Exception 實例則丟出。"""

    def __init__(self, seq):
        self.seq = list(seq)
        self.calls = 0

    def utcoffset(self, d):
        v = self.seq[min(self.calls, len(self.seq) - 1)]
        self.calls += 1
        if isinstance(v, Exception):
            raise v
        return v

    def dst(self, d):
        return None


H8, H9 = dt.timedelta(hours=8), dt.timedelta(hours=9)


def _with_tz(tz: dt.tzinfo) -> AdaptedEvidence:
    return with_evidence(adapt(), fetched_at=dt.datetime(2026, 11, 1, 12, 0, tzinfo=tz))


class TestFetchedAtSingleRead:
    def test_stable_tz_ok_and_offset_in_output(self):
        tz = _SeqTz([H8])
        f = build_financial_evidence_fact(_with_tz(tz))
        assert f.fetched_at == "2026-11-01T12:00:00+08:00"
        assert dt.datetime.fromisoformat(f.fetched_at).utcoffset() == H8

    def test_second_call_returns_none_raises(self):
        with pytest.raises(FinancialEvidenceFactError, match="不一致"):
            build_financial_evidence_fact(_with_tz(_SeqTz([H8, None])))

    def test_second_call_returns_different_offset_raises(self):
        with pytest.raises(FinancialEvidenceFactError, match="不一致"):
            build_financial_evidence_fact(_with_tz(_SeqTz([H8, H9])))

    def test_first_call_none_raises(self):
        with pytest.raises(FinancialEvidenceFactError, match="tz-aware"):
            build_financial_evidence_fact(_with_tz(_SeqTz([None])))

    def test_utcoffset_not_called_by_builder_more_than_twice(self):
        tz = _SeqTz([H8])
        build_financial_evidence_fact(_with_tz(tz))
        assert tz.calls == 2                      # 檢查一次 + isoformat 內部一次


# ── SF-2：str／date／datetime／float 病態子類無法偽造輸出 ───────────────

class EvilStr(str):
    def strip(self, *a, **k):
        return "x"                                # 說謊：永遠「非空」

    def __hash__(self):
        raise RuntimeError("hash boom")

    def __eq__(self, o):
        return True

    def __ne__(self, o):
        return False

    def __str__(self):
        return "EVIL"

    def __repr__(self):
        return "EVIL"


class EvilDate(dt.date):
    def isoformat(self):
        return "EVIL"

    def __lt__(self, o):
        return False

    def __gt__(self, o):
        return True


class EvilDateTime(dt.datetime):
    def isoformat(self, *a, **k):
        return "EVIL"

    def utcoffset(self):
        return None


class EvilFloat(float):
    def __float__(self):
        return 999.0

    def __add__(self, o):
        return 999.0

    __radd__ = __add__


def _is_exact_str(x) -> bool:
    return type(x) is str


class TestPathologicalSubclasses:
    def test_evil_str_empty_currency_rejected_despite_lying_strip(self):
        a = dataclasses.replace(adapt(), currency=EvilStr(""))
        assert str.strip(a.currency) == "" and a.currency.strip() == "x"
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_evil_str_blank_currency_rejected(self):
        a = dataclasses.replace(adapt(), currency=EvilStr("   "))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_evil_str_currency_output_is_exact_str_verbatim(self):
        a = dataclasses.replace(adapt(), currency=EvilStr(" twd "))
        f = build_financial_evidence_fact(a)
        assert _is_exact_str(f.currency) and f.currency == " twd "
        assert str.__eq__(f.currency, " twd ")
        assert isinstance(hash(f), int)               # 子類的 __hash__ 丟例外也不外洩

    def test_evil_str_labels_normalized(self):
        a = with_evidence(adapt(), source=EvilStr("S:1"), unit=EvilStr("千元"),
                          basis=EvilStr("cumulative"), company_type=EvilStr("general"),
                          pit_status=EvilStr(PIT_DECLARED),
                          limitations=(EvilStr("L1"), EvilStr("L2")))
        f = build_financial_evidence_fact(a)
        for v in (f.source, f.unit, f.basis, f.company_type, f.pit_status, f.currency):
            assert _is_exact_str(v)
        assert (f.source, f.unit, f.basis, f.company_type, f.pit_status) == (
            "S:1", "千元", "cumulative", "general", PIT_DECLARED)
        assert all(_is_exact_str(x) for x in f.limitations) and f.limitations == ("L1", "L2")
        assert isinstance(hash(f), int)

    def test_evil_str_lying_eq_cannot_pass_allowed_set(self):
        """__eq__ 永遠 True 的子類內容不在允許集 → 必須被拒（不能靠 == 說謊通過 in 檢查）。"""
        for fname, bad in (("basis", "ttm"), ("company_type", "bank"), ("pit_status", "verified")):
            a = with_evidence(adapt(), **{fname: EvilStr(bad)})
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(a)

    def test_evil_date_outputs_real_iso(self):
        a = with_evidence(adapt(), period_end=EvilDate(2026, 9, 30), published_at=EvilDate(2026, 11, 12))
        f = build_financial_evidence_fact(a)
        assert f.period_end == "2026-09-30" and f.published_at == "2026-11-12"
        assert _is_exact_str(f.period_end) and _is_exact_str(f.published_at)

    def test_evil_date_lying_lt_cannot_hide_early_published(self):
        a = with_evidence(adapt(), period_end=dt.date(2026, 9, 30), published_at=EvilDate(2026, 9, 29))
        with pytest.raises(FinancialEvidenceFactError, match="早於"):
            build_financial_evidence_fact(a)

    def test_evil_datetime_fetched_at_outputs_real_iso(self):
        fa = EvilDateTime(2026, 11, 1, 12, 0, tzinfo=TZ)
        assert fa.isoformat() == "EVIL" and fa.utcoffset() is None
        f = build_financial_evidence_fact(with_evidence(adapt(), fetched_at=fa))
        assert f.fetched_at == "2026-11-01T12:00:00+08:00" and _is_exact_str(f.fetched_at)

    def test_evil_float_item_normalized(self):
        a = with_items(adapt(), cash=EvilFloat(3.5))
        v = items_of(build_financial_evidence_fact(a))["cash"].value
        assert v == 3.5 and type(v) is float

    def test_evil_float_negative_zero_still_normalized(self):
        v = items_of(build_financial_evidence_fact(with_items(adapt(), cash=EvilFloat(-0.0))))["cash"].value
        assert v == 0.0 and math.copysign(1.0, v) == 1.0 and type(v) is float

    def test_evil_gap_fields_normalized(self):
        base = adapt(full_obs(drop=("revenue",)))
        g = dataclasses.replace(base.gaps[0])
        object.__setattr__(g, "item", EvilStr("revenue"))
        object.__setattr__(g, "reason_code", EvilStr("not_observed"))
        object.__setattr__(g, "detail", EvilStr("DETAIL"))
        f = build_financial_evidence_fact(with_gaps(base, (g,)))
        it = items_of(f)["revenue"]
        assert it.gap_code == "not_observed" and it.gap_detail == "DETAIL"
        assert _is_exact_str(it.gap_code) and _is_exact_str(it.gap_detail) and _is_exact_str(it.item)

    def test_evil_metric_fields_normalized(self):
        a = adapt()
        m = dataclasses.replace(a.evidence.metrics["gross_margin_pct"])
        object.__setattr__(m, "unit_label", EvilStr("%"))
        object.__setattr__(m, "formula_id", EvilStr("F"))
        object.__setattr__(m, "inputs", (EvilStr("gross_profit"), EvilStr("revenue")))
        object.__setattr__(m, "status", EvilStr("ok"))
        a2 = with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, "gross_margin_pct": m}))
        out = metrics_of(build_financial_evidence_fact(a2))["gross_margin_pct"]
        assert out.state is OK
        assert (out.unit_label, out.formula_id, out.inputs) == ("%", "F", ("gross_profit", "revenue"))
        assert _is_exact_str(out.unit_label) and _is_exact_str(out.formula_id)
        assert all(_is_exact_str(i) for i in out.inputs)


# ── SF-3：直接建構 FinancialEvidenceFact 的形狀備援 ─────────────────────

class TestFactShapeBackstops:
    def test_wrong_item_count(self):
        f = fact_of()
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, items=f.items[:14])

    def test_items_out_of_order(self):
        f = fact_of()
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, items=tuple(reversed(f.items)))

    def test_items_wrong_element_type(self):
        f = fact_of()
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, items=f.items[:14] + ("cash",))

    def test_wrong_metric_count_and_order(self):
        f = fact_of()
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, metrics=f.metrics[:7])
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, metrics=tuple(reversed(f.metrics)))

    @pytest.mark.parametrize("bad", ["", "   ", None, 5])
    def test_currency_must_be_non_empty_str(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), currency=bad)

    @pytest.mark.parametrize("fname", ["period_end", "fetched_at", "source", "unit"])
    def test_other_str_fields_non_empty(self, fname):
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), **{fname: ""})
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), **{fname: 20260930})

    def test_basis_company_type_allowed_sets(self):
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), basis="ttm")
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), company_type="bank")

    def test_published_at_none_or_non_empty(self):
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(published_at=None), published_at="")

    def test_limitations_elements_str(self):
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(fact_of(), limitations=("ok", 1))

    def test_valid_replace_roundtrip(self):
        for f in (fact_of(), fact_of([]), fact_of(published_at=None, basis=None)):
            assert dataclasses.replace(f) == f


# ── SF-4：非預期例外一律收斂（走 except Exception fail-closed 包裝）─────────

class _KeyErrorAdapted(AdaptedEvidence):
    @property
    def gaps(self):                                # type: ignore[override]
        raise KeyError("boom")


def _key_error_adapted() -> AdaptedEvidence:
    a0 = adapt()
    evil = object.__new__(_KeyErrorAdapted)
    object.__setattr__(evil, "evidence", a0.evidence)
    object.__setattr__(evil, "currency", a0.currency)
    return evil


def _tz_runtime_error() -> AdaptedEvidence:
    return _with_tz(_SeqTz([RuntimeError("tz boom")]))


def _tz_30h() -> AdaptedEvidence:
    return _with_tz(_SeqTz([dt.timedelta(hours=30)]))


def _metric_inputs_none() -> AdaptedEvidence:
    a = adapt()
    m = dataclasses.replace(a.evidence.metrics["gross_margin_pct"])
    object.__setattr__(m, "inputs", None)
    return with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, "gross_margin_pct": m}))


_WRAPPED_CASES = {
    "tz_runtime_error": (_tz_runtime_error, "RuntimeError"),
    "tz_30h_offset": (_tz_30h, "ValueError"),
    "metric_inputs_none": (_metric_inputs_none, "TypeError"),
    "keyerror_subclass": (_key_error_adapted, "KeyError"),
}


def _assert_unexpected_exceptions_wrapped() -> None:
    for name, (make, exc_name) in _WRAPPED_CASES.items():
        try:
            svc.build_financial_evidence_fact(make())
        except FinancialEvidenceFactError as e:
            assert "非預期例外" in str(e) and exc_name in str(e), (name, str(e))
            assert e.__cause__ is None
        except Exception as e:                      # noqa: BLE001
            raise AssertionError(f"{name}: 外洩 {type(e).__name__}") from None
        else:
            raise AssertionError(f"{name}: 沒有 raise")


class TestFailClosedWrapper:
    @pytest.mark.parametrize("case", list(_WRAPPED_CASES))
    def test_converted_to_fact_error_via_wrapper(self, case):
        make, exc_name = _WRAPPED_CASES[case]
        with pytest.raises(FinancialEvidenceFactError, match="非預期例外") as ei:
            build_financial_evidence_fact(make())
        assert exc_name in str(ei.value)
        assert not isinstance(ei.value, (KeyError, TypeError, RuntimeError))

    def test_all_cases_helper_passes(self):
        _assert_unexpected_exceptions_wrapped()

    def test_inner_build_leaks_original_exceptions(self):
        """對照：沒有包裝的 _build 會外洩原例外，證明上面的收斂真的來自 except Exception 包裝。"""
        for make, exc_name in _WRAPPED_CASES.values():
            with pytest.raises(Exception) as ei:
                svc._build(make())
            assert type(ei.value).__name__ == exc_name


# ── SF-5：非 ok 指標 reason_code ∈ REASON_CODES ─────────────────────────

class _Everything:
    def __contains__(self, x):
        return True

    def __iter__(self):
        return iter(())


def _assert_unknown_reason_code_rejected() -> None:
    a = adapt(full_obs(drop=("revenue",)))
    m = dataclasses.replace(a.evidence.metrics["gross_margin_pct"])
    object.__setattr__(m, "reason_code", "weird_code")
    a2 = with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, "gross_margin_pct": m}))
    _must_raise(lambda: build_financial_evidence_fact(a2))
    _must_raise(lambda: FinancialMetricFact("gross_margin_pct", MISSING, None, "%", "weird_code", "f", ()))


def _assert_metrics_fields_equal_pack() -> None:
    a = adapt()
    _assert_metric_passthrough(a, build_financial_evidence_fact(a))


class TestMetricReasonCodes:
    def test_unknown_reason_code_rejected(self):
        _assert_unknown_reason_code_rejected()

    def test_all_pack_reason_codes_accepted(self):
        from src.compute.health.financial_health_evidence import REASON_CODES
        for rc in REASON_CODES:
            m = FinancialMetricFact("gross_margin_pct", MISSING, None, "%", rc, "f", ("a",))
            assert m.reason_code == rc

    def test_real_non_ok_reason_codes_pass(self):
        seen = set()
        for obs, over in [(full_obs(drop=("revenue",)), {}), (None, {"company_type": "financial"}),
                          (None, {"company_type": "unknown"}), (None, {"basis": None}),
                          (full_obs({"operating_income": 2_500_000.0}), {}),
                          (full_obs({"total_assets": 0.0}), {})]:
            for m in fact_of(obs, **over).metrics:
                if m.reason_code is not None:
                    seen.add(m.reason_code)
        assert {"missing_input", "not_applicable_company_type", "unknown_company_type",
                "basis_unknown", "unit_anomaly", "zero_denominator"} <= seen


class TestMutationGuardsSF:
    _RED = (AssertionError, FinancialEvidenceFactError)

    def test_baselines_pass(self):
        _assert_unexpected_exceptions_wrapped()
        _assert_unknown_reason_code_rejected()
        _assert_metrics_fields_equal_pack()

    def test_remove_exception_wrapper_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "build_financial_evidence_fact", svc._build)
        with pytest.raises(self._RED):
            _assert_unexpected_exceptions_wrapped()

    def test_metric_inputs_emptied_goes_red(self, monkeypatch):
        orig = svc._metric_fact
        monkeypatch.setattr(svc, "_metric_fact",
                            lambda name, m: dataclasses.replace(orig(name, m), inputs=()))
        with pytest.raises(self._RED):
            _assert_metrics_fields_equal_pack()

    def test_metric_formula_id_dropped_goes_red(self, monkeypatch):
        orig = svc._metric_fact
        monkeypatch.setattr(svc, "_metric_fact",
                            lambda name, m: dataclasses.replace(orig(name, m), formula_id=""))
        with pytest.raises(self._RED):
            _assert_metrics_fields_equal_pack()

    def test_reason_code_check_removed_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "REASON_CODES", _Everything())
        with pytest.raises(self._RED):
            _assert_unknown_reason_code_rejected()

    def test_offset_reread_check_removed_goes_red(self, monkeypatch):
        def lenient(e):
            return (e.period_end.isoformat(),
                    None if e.published_at is None else e.published_at.isoformat(),
                    dt.datetime.isoformat(e.fetched_at))

        monkeypatch.setattr(svc, "_check_times", lenient)
        with pytest.raises(self._RED):
            _must_raise(lambda: build_financial_evidence_fact(_with_tz(_SeqTz([H8, H9]))))

    def test_plain_str_normalization_removed_goes_red(self, monkeypatch):
        monkeypatch.setattr(svc, "_plain_str", lambda x, what: x)
        a = dataclasses.replace(adapt(), currency=EvilStr(" twd "))
        with pytest.raises(self._RED):
            f = build_financial_evidence_fact(a)
            assert _is_exact_str(f.currency)
            hash(f)
            raise AssertionError("子類未被正規化卻沒有外洩")


# ── 殘餘負控（獨立 QA 突變測試 N08／N20／N22 的存活突變）──────────────────

class _LyingFloat(float):
    """真值由基底 float 儲存；覆寫 __float__ 回別的值（模擬病態手建物件）。"""

    def __float__(self):
        return 7.0


def _with_metric_override(**fields) -> AdaptedEvidence:
    a = adapt()
    m = dataclasses.replace(a.evidence.metrics["gross_margin_pct"])
    for k, v in fields.items():
        object.__setattr__(m, k, v)
    return with_evidence(a, metrics=MappingProxyType({**a.evidence.metrics, "gross_margin_pct": m}))


class TestResidualNegativeControls:
    def test_n08_lying_float_metric_value_normalized_to_base_float(self):
        """N08：metric value 須以 float.__float__ 讀基底值；float(m.value) 會洩出 7.0。"""
        lf = _LyingFloat(2.5)
        assert float(lf) == 7.0 and float.__float__(lf) == 2.5       # 前提：子類確實說謊
        out = metrics_of(build_financial_evidence_fact(_with_metric_override(value=lf)))["gross_margin_pct"]
        assert out.state is OK
        assert type(out.value) is float and out.value == 2.5
        assert out.value != 7.0

    def test_n20_metric_inputs_str_rejected(self):
        """N20：inputs 為 str（"abc"）不得被拆成 ('a','b','c') 悄悄接受。"""
        a = _with_metric_override(inputs="abc")
        _must_raise(lambda: build_financial_evidence_fact(a))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(a)

    def test_n22_declared_pit_empty_published_at_rejected_by_non_empty_check(self):
        """N22：pit=declared 且 published_at=""——PIT 一致性檢查看不出問題，只有「非空」檢查能擋。"""
        f = fact_of()
        assert f.pit_status == PIT_DECLARED and f.published_at is not None
        with pytest.raises(FinancialEvidenceFactError, match="published_at 必須是 None 或非空 str"):
            dataclasses.replace(f, published_at="")
        with pytest.raises(FinancialEvidenceFactError, match="published_at 必須是 None 或非空 str"):
            dataclasses.replace(f, published_at="   ")

    def test_n22_unknown_pit_empty_published_at_rejected(self):
        """對照組：pit=unknown 搭配 ""（空字串不是 None）亦必須被擋（此組合另有 PIT 一致性檢查兜底）。"""
        f = fact_of(published_at=None)
        assert f.pit_status == PIT_UNKNOWN
        with pytest.raises(FinancialEvidenceFactError):
            dataclasses.replace(f, published_at="")


# ── l. 純度（AST）───────────────────────────────────────────────────

_SRC_PATH = pathlib.Path(svc.__file__)
_SRC = _SRC_PATH.read_text(encoding="utf-8")
_TREE = ast.parse(_SRC)

_ALLOWED_IMPORTS = {
    "__future__", "datetime", "math", "collections.abc", "dataclasses",
    "shared.staleness",
    "shared.ui2_contract.models",
    "src.compute.health.financial_health_evidence",
    "src.compute.health.financial_period_adapter",
}
_FORBIDDEN_ROOTS = {"streamlit", "time", "random", "os", "pathlib", "subprocess", "socket", "requests",
                    "urllib", "http", "sys", "pandas", "numpy", "yfinance"}


def _imported_modules() -> list[str]:
    mods: list[str] = []
    for n in ast.walk(_TREE):
        if isinstance(n, ast.Import):
            mods.extend(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0, "不得相對 import"
            mods.append(n.module or "")
    return mods


class TestPurity:
    def test_only_allowed_imports(self):
        assert set(_imported_modules()) <= _ALLOWED_IMPORTS

    def test_no_forbidden_import_roots(self):
        for m in _imported_modules():
            assert m.split(".")[0] not in _FORBIDDEN_ROOTS, m

    def test_no_streamlit_no_data_layer_no_services(self):
        mods = _imported_modules()
        assert not any(m == "streamlit" or m.startswith("streamlit.") for m in mods)
        assert not any(m == "src.data" or m.startswith("src.data.") for m in mods)
        assert not any(m == "src.services" or m.startswith("src.services.") for m in mods)
        assert not any(m.startswith("src.ui") for m in mods)

    def test_does_not_import_ui2_vm_layer(self):
        assert not any("ui2" in m.replace("shared.ui2_contract", "") for m in _imported_modules())

    def test_no_clock_calls(self):
        called: set[str] = set()
        for n in ast.walk(_TREE):
            if isinstance(n, ast.Call):
                f = n.func
                called.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
        assert not (called & {"now", "utcnow", "today", "time", "monotonic", "fromtimestamp",
                              "open", "read_text", "random", "print", "input", "exec", "eval"})

    def test_no_io_names_referenced(self):
        names = {n.id for n in ast.walk(_TREE) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(_TREE) if isinstance(n, ast.Attribute)}
        assert not (names & {"open", "print", "input", "exec", "eval", "__import__"})
        assert not (attrs & {"now", "utcnow", "today", "read_text", "write_text", "environ"})

    def test_no_bare_except_pass(self):
        for n in ast.walk(_TREE):
            if isinstance(n, ast.ExceptHandler):
                assert not (len(n.body) == 1 and isinstance(n.body[0], ast.Pass))

    def test_allowed_set_meta(self):
        """白名單自身不含禁用根（防止有人把禁用模組加進白名單）。"""
        assert not any(m.split(".")[0] in _FORBIDDEN_ROOTS for m in _ALLOWED_IMPORTS)

    def test_docstring_states_scope_limits(self):
        doc = svc.__doc__ or ""
        for needle in ("financial_health_engine", "STALE", "quarterly_", "UNAVAILABLE", "period_end",
                       "不得接 UI", "不代表新鮮", "AdaptedEvidence", "missing → 0"):
            assert needle in doc, needle


# ── m. 輸出字串禁字掃描 ─────────────────────────────────────────────

# 以「字母邊界」比對整個英文單字：``operating_income`` 內含的 ``rating`` 不是 ``rating`` 這個詞。
_BANNED = re.compile(r"(?<![a-z])(?:grade|score|radar|rating|signal|light|headline)(?![a-z])",
                     re.IGNORECASE)


class TestNoJudgementWords:
    def _fixtures(self) -> list[FinancialEvidenceFact]:
        out = [fact_of(), fact_of([]), fact_of(company_type="financial"), fact_of(basis=None),
               fact_of(published_at=None), fact_of(full_obs({"operating_income": 2_500_000.0}))]
        out += [fact_of(o) for o in GAP_CASES.values()]
        return out

    def test_scan_values_excluding_gap_detail(self):
        # gap_detail 為 adapter 診斷文字（含來源科目原名，由呼叫端提供）；此處只掃其餘欄位值，
        # gap_detail 另在 test_gap_detail_scanned_with_controlled_labels 以受控標籤掃描。
        for f in self._fixtures():
            for s in _all_strings(f, skip_gap_detail=True):
                assert not _BANNED.search(s), s

    def test_gap_detail_scanned_with_controlled_labels(self):
        for f in self._fixtures():
            for i in f.items:
                if i.gap_detail is not None:
                    assert not _BANNED.search(i.gap_detail), i.gap_detail

    def test_gap_detail_passthrough_verbatim_even_if_label_has_banned_word(self):
        """gap_detail 原樣保留（含來源科目原名）：標籤含 score 也不被本層改寫。"""
        a = adapt(_cash_obs(ob("cash", None, "source_absent", label="credit_score_item")))
        f = build_financial_evidence_fact(a)
        d = items_of(f)["cash"].gap_detail
        assert d == a.gaps[0].detail and "credit_score_item" in d

    def test_field_names_clean(self):
        for cls in (FinancialItemFact, FinancialMetricFact, FinancialEvidenceFact):
            for fld in dataclasses.fields(cls):
                assert not _BANNED.search(fld.name), fld.name

    def test_public_names_clean(self):
        for name in dir(svc):
            if not name.startswith("_"):
                assert not _BANNED.search(name), name

    def test_no_basis_or_company_enum_widening(self):
        for f in self._fixtures():
            assert f.company_type in COMPANY_TYPES
            if f.basis is not None:
                assert f.basis in BASIS_VALUES


# ═══════════════════════════════════════════════════════════════════
# n. 新鮮度判定 judge_financial_evidence_freshness（獨立純函式；委派 shared.staleness）
# ═══════════════════════════════════════════════════════════════════

D = dt.date


def fact_at(period_end: dt.date, published_at: dt.date | None = None, **over) -> FinancialEvidenceFact:
    return fact_of(period_end=period_end, published_at=published_at, **over)


def judge(period_end: dt.date, today: dt.date, **kw) -> FinancialFreshnessJudgement:
    return judge_financial_evidence_freshness(fact_at(period_end, **kw), today=today)


def _tup(j: FinancialFreshnessJudgement):
    return (j.status, j.periods_behind, j.overdue_days, j.reason_code)


#: 獨立手算的預期值（⛔ 不經 shared.staleness 產生）。法定截止日：Q1 5/15、Q2 8/14、Q3 11/14、Q4 次年 3/31；
#: 上游緩衝 14 天（staleness 現行值）→ 緩衝止於 Q3 11/28。
HAND_CASES = [
    # (period_end, today, status, periods_behind, overdue_days)
    (D(2026, 9, 30), D(2026, 12, 1), "current", 0, 0),      # 剛好預期最新季（Q3 截止 11/14 已過）
    (D(2026, 6, 30), D(2026, 11, 13), "current", 0, 0),     # Q3 截止前一日：Q2 仍是預期最新
    (D(2026, 6, 30), D(2026, 11, 14), "current", 0, 0),     # 截止當天：strict 落後 1 但 overdue=0（未逾）
    (D(2026, 6, 30), D(2026, 11, 15), "current", 0, 1),     # 截止後一日：緩衝內仍 current，overdue=1
    (D(2026, 6, 30), D(2026, 11, 27), "current", 0, 13),    # 緩衝最後一日
    (D(2026, 6, 30), D(2026, 11, 28), "behind", 1, 0),      # 緩衝用盡：真的落後 1 期，overdue 一律 0
    (D(2026, 3, 31), D(2026, 11, 13), "behind", 1, 0),      # 落後 1 期
    (D(2026, 3, 31), D(2026, 12, 1), "behind", 2, 0),       # 落後 2 期
    (D(2025, 12, 31), D(2026, 12, 1), "behind", 3, 0),      # 多期（跨年）
    (D(2026, 9, 30), D(2026, 9, 30), "current", -1, 0),     # 比預期還新（合法，數值原樣）
    (D(2025, 12, 31), D(2026, 3, 30), "current", -1, 0),    # Q4 年報截止（3/31）前
]


class TestFreshnessJudgement:
    @pytest.mark.parametrize("pe,today,status,behind,overdue", HAND_CASES)
    def test_hand_computed_cases(self, pe, today, status, behind, overdue):
        j = judge(pe, today)
        assert (j.status, j.periods_behind, j.overdue_days, j.reason_code) == (status, behind, overdue, None)
        assert j.period_end == pe.isoformat() and j.evaluated_on == today.isoformat()

    def test_statutory_due_boundary_q4_annual(self):
        """Q4 年報截止 3/31：截止日前後與緩衝（14 天，止於 4/14）邊界；緩衝內預期最新仍是 Q3。"""
        q4, q3 = D(2025, 12, 31), D(2025, 9, 30)
        for today in (D(2026, 3, 30), D(2026, 3, 31), D(2026, 4, 1), D(2026, 4, 13)):
            assert _tup(judge(q4, today)) == ("current", -1, 0, None), today     # 比預期還新
        assert _tup(judge(q4, D(2026, 4, 14))) == ("current", 0, 0, None)       # 緩衝用盡，Q4 成為預期最新
        assert _tup(judge(q3, D(2026, 3, 30))) == ("current", 0, 0, None)
        assert _tup(judge(q3, D(2026, 3, 31))) == ("current", 0, 0, None)       # 截止當天：overdue=0
        assert _tup(judge(q3, D(2026, 4, 1))) == ("current", 0, 1, None)        # 緩衝內：逾期 1 天仍 current
        assert _tup(judge(q3, D(2026, 4, 13))) == ("current", 0, 13, None)
        assert _tup(judge(q3, D(2026, 4, 14))) == ("behind", 1, 0, None)        # 緩衝用盡：落後 1 期

    @pytest.mark.parametrize("pe", [D(2026, 2, 15), D(2026, 8, 31), D(2026, 9, 29), D(2026, 10, 1),
                                    D(2026, 5, 31), D(2026, 12, 30), D(2026, 1, 1)])
    def test_non_quarter_end_is_unknown(self, pe):
        j = judge(pe, D(2026, 12, 1))
        assert _tup(j) == (FRESHNESS_UNKNOWN, None, None, FRESHNESS_REASON_NOT_QUARTER_END)

    def test_non_quarter_end_not_snapped_to_quarter(self):
        """2026-09-29 不得被歸併進 Q3 而得 current（那等於季末冒充）。"""
        assert judge(D(2026, 9, 29), D(2026, 12, 1)).status == FRESHNESS_UNKNOWN
        assert judge(D(2026, 9, 30), D(2026, 12, 1)).status == FRESHNESS_CURRENT

    def test_non_quarter_end_in_the_future_reports_quarter_end_reason_first(self):
        assert judge(D(2027, 2, 15), D(2026, 12, 1)).reason_code == FRESHNESS_REASON_NOT_QUARTER_END

    @pytest.mark.parametrize("pe", [D(2026, 12, 31), D(2027, 3, 31), D(2030, 6, 30)])
    def test_future_period_is_unknown(self, pe):
        assert _tup(judge(pe, D(2026, 12, 1))) == (FRESHNESS_UNKNOWN, None, None, FRESHNESS_REASON_AFTER_TODAY)

    def test_period_end_equal_today_is_not_future(self):
        assert judge(D(2026, 9, 30), D(2026, 9, 30)).status == FRESHNESS_CURRENT

    def test_undeterminable_when_staleness_returns_none(self, monkeypatch):
        monkeypatch.setattr(svc, "quarterly_release_status", lambda *a, **k: (None, None))
        assert _tup(judge(D(2026, 9, 30), D(2026, 12, 1))) == (
            FRESHNESS_UNKNOWN, None, None, FRESHNESS_REASON_UNDETERMINABLE)
        monkeypatch.setattr(svc, "quarterly_release_status", lambda *a, **k: (0, None))
        assert judge(D(2026, 9, 30), D(2026, 12, 1)).status == FRESHNESS_UNKNOWN
        monkeypatch.setattr(svc, "quarterly_release_status", lambda *a, **k: (None, 0))
        assert judge(D(2026, 9, 30), D(2026, 12, 1)).status == FRESHNESS_UNKNOWN

    def test_staleness_unexpected_exception_fails_closed(self, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError("x")
        monkeypatch.setattr(svc, "quarterly_release_status", boom)
        with pytest.raises(FinancialEvidenceFactError):
            judge(D(2026, 9, 30), D(2026, 12, 1))

    def test_unknown_is_never_current(self):
        for pe in (D(2026, 2, 15), D(2027, 3, 31)):
            assert judge(pe, D(2026, 12, 1)).status != FRESHNESS_CURRENT


class TestFreshnessParityWithStaleness:
    """掃 2024–2027 全部季末 × 多個 today，與 shared.staleness 直接呼叫逐一對照 → 證明沒有自訂規則。"""

    def _todays(self):
        out = []
        d = D(2024, 1, 1)
        while d <= D(2028, 12, 31):
            out.append(d)
            d += dt.timedelta(days=1)
        return out

    def test_parity_full_scan(self):
        quarter_ends = [D(y, m, dd) for y in range(2024, 2028) for m, dd in ((3, 31), (6, 30), (9, 30), (12, 31))]
        n = 0
        for pe in quarter_ends:
            f = fact_at(pe)
            for today in self._todays():
                j = judge_financial_evidence_freshness(f, today=today)
                if pe > today:
                    assert _tup(j) == (FRESHNESS_UNKNOWN, None, None, FRESHNESS_REASON_AFTER_TODAY)
                    continue
                behind, overdue = stale_mod.quarterly_release_status(pe, today=today)
                assert j.periods_behind == behind and j.overdue_days == overdue, (pe, today)
                assert j.status == (FRESHNESS_CURRENT if behind <= 0 else FRESHNESS_BEHIND), (pe, today)
                assert j.reason_code is None
                n += 1
        assert n > 10_000

    def test_quarter_end_helper_matches_independent_calendar(self):
        qe = {(3, 31), (6, 30), (9, 30), (12, 31)}
        d = D(2019, 1, 1)
        while d < D(2032, 1, 1):
            assert svc._is_calendar_quarter_end(d) == ((d.month, d.day) in qe), d
            d += dt.timedelta(days=1)

    def test_no_new_day_constants_in_source(self):
        """本檔不得出現與天數／緩衝相關的新常數（規則全在 shared.staleness）。"""
        top = set()
        for n in _TREE.body:
            if isinstance(n, ast.Assign):
                top |= {t.id for t in n.targets if isinstance(t, ast.Name)}
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                top.add(n.target.id)
        assert not {n for n in top if re.search(r"(?i)days|margin|grace|lag|threshold", n)}
        ints = {n.value for n in ast.walk(_TREE) if isinstance(n, ast.Constant)
                and isinstance(n.value, int) and not isinstance(n.value, bool)}
        assert not ({14, 45, 90, 150, 7, 40, 62} & ints)


class TestFreshnessInputGuards:
    @pytest.mark.parametrize("bad", [dt.datetime(2026, 12, 1, 0, 0), "2026-12-01", None, True, 20261201,
                                     dt.datetime(2026, 12, 1, tzinfo=TZ)])
    def test_bad_today_raises(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            judge_financial_evidence_freshness(fact_at(D(2026, 9, 30)), today=bad)

    def test_today_is_required_keyword_only(self):
        f = fact_at(D(2026, 9, 30))
        with pytest.raises(TypeError):
            judge_financial_evidence_freshness(f)                    # type: ignore[call-arg]
        with pytest.raises(TypeError):
            judge_financial_evidence_freshness(f, D(2026, 12, 1))    # type: ignore[misc]

    @pytest.mark.parametrize("bad", [None, "fact", 1, adapt(), {"period_end": "2026-09-30"}])
    def test_non_fact_raises(self, bad):
        with pytest.raises(FinancialEvidenceFactError):
            judge_financial_evidence_freshness(bad, today=D(2026, 12, 1))   # type: ignore[arg-type]

    @pytest.mark.parametrize("bad", ["2026-9-30", "20260930", "not-a-date", "2026-09-30T00:00:00", " 2026-09-30"])
    def test_corrupt_period_end_string_raises(self, bad):
        f = dataclasses.replace(fact_at(D(2026, 9, 30)), period_end=bad)
        with pytest.raises(FinancialEvidenceFactError):
            judge_financial_evidence_freshness(f, today=D(2026, 12, 1))

    def test_date_subclass_today_accepted_as_plain(self):
        class MyDate(dt.date):
            def isoformat(self):                       # 說謊
                return "1999-01-01"
        j = judge_financial_evidence_freshness(fact_at(D(2026, 9, 30)), today=MyDate(2026, 12, 1))
        assert j.evaluated_on == "2026-12-01" and type(j.evaluated_on) is str


class TestFreshnessJudgementShape:
    def _ok(self, **kw):
        base = dict(period_end="2026-09-30", evaluated_on="2026-12-01", status="current",
                    periods_behind=0, overdue_days=0, reason_code=None)
        base.update(kw)
        return FinancialFreshnessJudgement(**base)

    def test_valid_constructions(self):
        assert self._ok().status == "current"
        assert self._ok(status="behind", periods_behind=1).status == "behind"
        assert self._ok(period_end="2026-02-15", status="unknown", periods_behind=None, overdue_days=None,
                        reason_code=FRESHNESS_REASON_NOT_QUARTER_END).status == "unknown"

    @pytest.mark.parametrize("kw", [
        dict(status="stale"), dict(status=None),
        dict(status="unknown", periods_behind=None, overdue_days=None, reason_code=None),
        dict(status="unknown", periods_behind=0, overdue_days=None, reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(status="unknown", periods_behind=None, overdue_days=0, reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(status="unknown", periods_behind=None, overdue_days=None, reason_code="made_up"),
        dict(reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(periods_behind=None), dict(periods_behind=True), dict(periods_behind=0.0),
        dict(overdue_days=None), dict(overdue_days=-1), dict(overdue_days=True),
        dict(periods_behind=1),                                    # current 但 behind>0
        dict(status="behind", periods_behind=0), dict(status="behind", periods_behind=-1),
        dict(period_end="2026-09-29"),                             # current 卻非季末
        dict(period_end="2027-03-31"),                             # current 卻晚於 evaluated_on
        dict(period_end="bad"), dict(evaluated_on="2026-12-1"), dict(period_end=""),
        # unknown 的 reason 與日期事實不符
        dict(status="unknown", periods_behind=None, overdue_days=None, reason_code=FRESHNESS_REASON_NOT_QUARTER_END),
        dict(period_end="2026-09-29", status="unknown", periods_behind=None, overdue_days=None,
             reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(status="unknown", periods_behind=None, overdue_days=None, reason_code=FRESHNESS_REASON_AFTER_TODAY),
        # 日期事實自洽（未來季末），只有「unknown 不得帶數字」這條防線能擋
        dict(period_end="2027-03-31", status="unknown", periods_behind=0, overdue_days=None,
             reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(period_end="2027-03-31", status="unknown", periods_behind=None, overdue_days=0,
             reason_code=FRESHNESS_REASON_AFTER_TODAY),
        dict(period_end="2026-02-15", status="unknown", periods_behind=0, overdue_days=0,
             reason_code=FRESHNESS_REASON_NOT_QUARTER_END),
    ])
    def test_illegal_combinations_raise(self, kw):
        with pytest.raises(FinancialEvidenceFactError):
            self._ok(**kw)

    @pytest.mark.parametrize("field", ["period_end", "evaluated_on"])
    @pytest.mark.parametrize("bad", [dt.date(2026, 9, 30), 20260930, None, b"2026-09-30", 1.5, True])
    def test_non_str_dates_raise(self, field, bad):
        """非 str（含 str(x) 會變成合法 ISO 的 date 物件）一律拒絕，不得被轉字串放行。"""
        with pytest.raises(FinancialEvidenceFactError):
            self._ok(**{field: bad})

    def test_current_with_overdue_days_hand_case(self):
        """下一季法定期限已過、仍在緩衝期內：current 但 overdue_days>0（UI 不得只看 status）。"""
        j = judge(D(2025, 9, 30), D(2026, 4, 5))
        assert (j.status, j.periods_behind, j.overdue_days, j.reason_code) == ("current", 0, 5, None)

    def test_negative_periods_behind_passed_through(self):
        assert judge(D(2026, 12, 31), D(2026, 12, 31)).periods_behind == -1

    def test_frozen_and_hashable(self):
        j = self._ok()
        with pytest.raises(dataclasses.FrozenInstanceError):
            j.status = "behind"                                    # type: ignore[misc]
        assert hash(j) == hash(self._ok())

    def test_constants_locked(self):
        assert FRESHNESS_STATUSES == ("current", "behind", "unknown")
        assert FRESHNESS_REASON_CODES == ("period_end_not_calendar_quarter_end", "period_end_after_today",
                                          "staleness_undeterminable")
        assert {f.name for f in dataclasses.fields(FinancialFreshnessJudgement)} == {
            "period_end", "evaluated_on", "status", "periods_behind", "overdue_days", "reason_code"}

    def test_no_judgement_words_in_outputs(self):
        for j in (judge(D(2026, 9, 30), D(2026, 12, 1)), judge(D(2026, 2, 15), D(2026, 12, 1)),
                  judge(D(2026, 3, 31), D(2026, 12, 1))):
            for v in dataclasses.astuple(j):
                if isinstance(v, str):
                    assert not _BANNED.search(v), v


class TestFreshnessIndependence:
    def test_result_independent_of_published_at_and_pit(self):
        pe, today = D(2026, 6, 30), D(2026, 11, 20)
        base = _tup(judge(pe, today, published_at=None))
        for pa in (D(2026, 6, 30), D(2026, 8, 10), D(2026, 12, 1), D(2030, 1, 1)):
            f = fact_at(pe, published_at=pa)
            assert f.pit_status == PIT_DECLARED
            assert _tup(judge_financial_evidence_freshness(f, today=today)) == base
        assert fact_at(pe, published_at=None).pit_status == PIT_UNKNOWN

    def test_does_not_mutate_input_fact(self):
        f = fact_at(D(2026, 6, 30), published_at=D(2026, 8, 10))
        snap, h = dataclasses.replace(f), hash(f)
        judge_financial_evidence_freshness(f, today=D(2026, 12, 1))
        judge_financial_evidence_freshness(dataclasses.replace(f, period_end="2026-02-15"), today=D(2026, 12, 1))
        assert f == snap and hash(f) == h

    def test_deterministic(self):
        f = fact_at(D(2026, 6, 30))
        assert [judge_financial_evidence_freshness(f, today=D(2026, 12, 1)) for _ in range(3)] == \
               [judge_financial_evidence_freshness(f, today=D(2026, 12, 1))] * 3

    def test_no_clock_even_if_date_today_raises(self, monkeypatch):
        """把 shared.staleness 看到的 date.today 換成會 raise 的；有注入 today 時絕不可碰時鐘。"""
        class _Meta(type):
            def __instancecheck__(cls, inst):
                return isinstance(inst, dt.date)

        class NoToday(dt.date, metaclass=_Meta):
            @classmethod
            def today(cls):
                raise AssertionError("讀了時鐘")

        proxy = types_namespace(date=NoToday)
        monkeypatch.setattr(stale_mod, "_dt", proxy)
        f = fact_at(D(2026, 9, 30))
        assert judge_financial_evidence_freshness(f, today=D(2026, 12, 1)).status == FRESHNESS_CURRENT
        assert judge_financial_evidence_freshness(f, today=D(2026, 9, 30)).status == FRESHNESS_CURRENT
        # 負控：若真的呼叫 today() 會被抓到
        with pytest.raises(AssertionError):
            stale_mod._dt.date.today()

    def test_fact_contract_unchanged(self):
        """FinancialEvidenceFact 欄位集合與 _ALLOWED_STATES 未被新鮮度判定污染（鎖定）。"""
        assert [f.name for f in dataclasses.fields(FinancialEvidenceFact)] == [
            "period_end", "published_at", "fetched_at", "source", "unit", "basis", "company_type",
            "pit_status", "currency", "items", "metrics", "limitations"]
        assert svc._ALLOWED_STATES == frozenset({FieldState.OK, FieldState.MISSING, FieldState.UNAVAILABLE})
        assert FieldState.STALE not in svc._ALLOWED_STATES
        assert set(svc.GAP_STATE.values()) <= svc._ALLOWED_STATES
        assert set(svc.METRIC_STATE.values()) <= svc._ALLOWED_STATES
        with pytest.raises(FinancialEvidenceFactError):
            FinancialItemFact("cash", FieldState.STALE, 1.0, None, None)

    def test_docstring_states_freshness_limits(self):
        doc = (judge_financial_evidence_freshness.__doc__ or "") + (FinancialFreshnessJudgement.__doc__ or "")
        for needle in ("shared.staleness", "資料正確", "PIT 已驗證", "投資判斷", "不等於", "不得接 UI",
                       "published_at", "overdue_days > 0", "不得只看", "比預期更新", "填錯"):
            assert needle in doc, needle
        for d in (judge_financial_evidence_freshness.__doc__, FinancialFreshnessJudgement.__doc__):
            for needle in ("overdue_days > 0", "不得只看", "比預期更新"):
                assert needle in d, needle
        mod = svc.__doc__ or ""
        for needle in ("judge_financial_evidence_freshness", "不代表新鮮", "不得接 UI", "0 caller"):
            assert needle in mod, needle


def types_namespace(**over):
    import types
    ns = types.SimpleNamespace(**{k: getattr(dt, k) for k in dir(dt) if not k.startswith("__")})
    for k, v in over.items():
        setattr(ns, k, v)
    return ns


# ── 新鮮度：負控（把規則改壞，斷言函式必須轉紅）────────────────────────

def _fresh_assertions(judge_fn) -> None:
    """一組對「判定函式」的斷言；任一失敗即 AssertionError / FinancialEvidenceFactError。"""
    def j(pe, today, pa=None):
        return judge_fn(fact_at(pe, published_at=pa), today=today)

    for pe, today, status, behind, overdue in HAND_CASES:
        r = j(pe, today)
        assert (r.status, r.periods_behind, r.overdue_days) == (status, behind, overdue)
    for pe in (D(2026, 2, 15), D(2026, 9, 29), D(2026, 10, 1)):
        assert j(pe, D(2026, 12, 1)).status == FRESHNESS_UNKNOWN
    assert j(D(2027, 3, 31), D(2026, 12, 1)).status == FRESHNESS_UNKNOWN
    pe, today = D(2026, 6, 30), D(2026, 11, 20)
    assert _tup(j(pe, today, None)) == _tup(j(pe, today, D(2026, 12, 1)))
    for bad in (dt.datetime(2026, 12, 1), "2026-12-01", None, True):
        try:
            judge_fn(fact_at(D(2026, 9, 30)), today=bad)
        except FinancialEvidenceFactError:
            continue
        raise AssertionError(f"today={bad!r} 應 raise")


def _mut_published_instead_of_period_end(fact, *, today):
    pa = fact.published_at or fact.period_end
    return judge_financial_evidence_freshness(dataclasses.replace(fact, period_end=pa), today=today)


def _mut_unknown_becomes_current(fact, *, today):
    r = judge_financial_evidence_freshness(fact, today=today)
    if r.status != FRESHNESS_UNKNOWN:
        return r
    return types_namespace(status=FRESHNESS_CURRENT, periods_behind=0, overdue_days=0, reason_code=None)


def _mut_custom_days(fact, *, today):
    r = judge_financial_evidence_freshness(fact, today=today)
    if r.status == FRESHNESS_UNKNOWN:
        return r
    age = (today - D.fromisoformat(fact.period_end)).days
    behind = 0 if age <= 150 else 1
    return types_namespace(status=FRESHNESS_CURRENT if behind <= 0 else FRESHNESS_BEHIND,
                           periods_behind=behind, overdue_days=0, reason_code=None)


def _mut_snap_to_quarter(fact, *, today):
    d = D.fromisoformat(fact.period_end)
    qe = stale_mod.expected_latest_data_quarter(today=stale_mod.quarterly_publication_due(d), grace_days=0)
    return judge_financial_evidence_freshness(dataclasses.replace(fact, period_end=qe.isoformat()), today=today)


def _mut_future_is_current(fact, *, today):
    r = judge_financial_evidence_freshness(fact, today=today)
    if r.reason_code == FRESHNESS_REASON_AFTER_TODAY:
        return types_namespace(status=FRESHNESS_CURRENT, periods_behind=0, overdue_days=0, reason_code=None)
    return r


def _mut_accepts_datetime(fact, *, today):
    if isinstance(today, dt.datetime):
        today = today.date()
    return judge_financial_evidence_freshness(fact, today=today)


def _mut_behind_is_current(fact, *, today):
    r = judge_financial_evidence_freshness(fact, today=today)
    if r.status == FRESHNESS_BEHIND:
        return types_namespace(status=FRESHNESS_CURRENT, periods_behind=r.periods_behind,
                               overdue_days=r.overdue_days, reason_code=None)
    return r


class TestFreshnessNegativeControls:
    _RED = (AssertionError, FinancialEvidenceFactError, AttributeError)

    def test_baseline_green(self):
        _fresh_assertions(judge_financial_evidence_freshness)

    @pytest.mark.parametrize("mutant", [
        _mut_published_instead_of_period_end, _mut_unknown_becomes_current, _mut_custom_days,
        _mut_snap_to_quarter, _mut_future_is_current, _mut_accepts_datetime, _mut_behind_is_current,
    ])
    def test_mutant_turns_red(self, mutant):
        with pytest.raises(self._RED):
            _fresh_assertions(mutant)

    def test_source_level_mutants_turn_red(self, monkeypatch):
        """直接把實作內部的防線拔掉（monkeypatch），斷言組必須轉紅。"""
        # 拔掉季末檢查
        monkeypatch.setattr(svc, "_is_calendar_quarter_end", lambda d: True)
        with pytest.raises(self._RED):
            _fresh_assertions(judge_financial_evidence_freshness)
        monkeypatch.undo()
        # 改用自訂規則取代 shared.staleness
        monkeypatch.setattr(svc, "quarterly_release_status",
                            lambda as_of, *, today=None: (0 if (today - as_of).days <= 150 else 1, 0))
        with pytest.raises(self._RED):
            _fresh_assertions(judge_financial_evidence_freshness)
        monkeypatch.undo()
        # 緩衝被偷偷改成 0（只看法定截止日）
        real = stale_mod.quarterly_periods_behind
        monkeypatch.setattr(stale_mod, "quarterly_periods_behind",
                            lambda a, *, today=None, grace_days=None: real(a, today=today, grace_days=0))
        with pytest.raises(self._RED):
            _fresh_assertions(judge_financial_evidence_freshness)
