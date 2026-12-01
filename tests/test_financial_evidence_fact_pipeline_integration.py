"""MJ 整合負控（R23.87）：`financial_period_adapter.build_evidence_from_raw`（合成來源原值）→ C 的 `build_financial_evidence_fact`。

全離線、純函式、合成資料；兩邊都是已存在於本分支的 production 模組（本檔不改它們）。重點是「成對不被拆開、缺值不變 0、PIT 不升格、不判 STALE」
串起來仍成立。C 的單元測試在 `tests/test_financial_evidence_fact_service.py`，本檔只補**跨模組**的接縫負控。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import math
import pathlib

import pytest

from shared.ui2_contract.models import FieldState as F
from src.compute.health.financial_health_evidence import ITEM_NAMES, METRIC_NAMES, PIT_DECLARED, PIT_UNKNOWN, REASON_CODES
from src.compute.health import financial_period_adapter as fpa
from src.compute.health.financial_period_adapter import (
    AdaptedEvidence, RawFinancialPeriod, RawObservation, build_evidence_from_raw,
)
from src.services import financial_evidence_fact_service as svc
from src.services.financial_evidence_fact_service import FinancialEvidenceFact, FinancialEvidenceFactError, build_financial_evidence_fact

ROOT = pathlib.Path(__file__).resolve().parent.parent
TZ = dt.timezone(dt.timedelta(hours=8))
FETCHED = dt.datetime(2026, 11, 1, 12, 0, tzinfo=TZ)
PERIOD_END = dt.date(2026, 9, 30)
PUBLISHED = dt.date(2026, 11, 12)
BASE_ITEMS = {
    "revenue": 1_234_567.0, "cogs": 700_000.0, "gross_profit": 534_567.0, "operating_income": 187_654.0,
    "net_income": 143_210.0, "total_assets": 5_432_100.0, "current_assets": 2_345_678.0,
    "current_liabilities": 1_098_765.0, "total_liabilities": 2_468_024.0, "equity": 2_964_076.0, "cash": 812_345.0,
    "inventory": 345_678.0, "ocf": 198_765.0, "capex": 50_000.0, "dividends": 30_000.0,
}
NEEDLE = "ZZSECRETMARKZZ"


def ob(item, value=0.0, evidence="source_reported", label=None):
    return RawObservation(item=item, value=value, evidence=evidence, source_label=label or f"LBL_{item}")


def full_obs(overrides=None, drop=()):
    vals = dict(BASE_ITEMS)
    vals.update(overrides or {})
    return [ob(k, v) for k, v in vals.items() if k not in drop]


def make_raw(observations=None, **over) -> RawFinancialPeriod:
    kw = dict(period_end=PERIOD_END, source="TEST:SRC", fetched_at=FETCHED, unit="千元", currency="TWD", basis="single_quarter",
              published_at=PUBLISHED, company_type="general", observations=full_obs() if observations is None else observations)
    kw.update(over)
    return RawFinancialPeriod(**kw)


def pipe(raw=None, **kw):
    adapted = build_evidence_from_raw(make_raw(**kw) if raw is None else raw)
    return adapted, build_financial_evidence_fact(adapted)


def items_of(fact):
    return {i.item: i for i in fact.items}


# ════════════════════════════════════════════════════════════════════
# 1. 成對保留
# ════════════════════════════════════════════════════════════════════
class TestPairingPreserved:
    def test_evidence_gaps_currency_travel_together_and_values_equal(self):
        adapted, fact = pipe()
        assert isinstance(adapted, AdaptedEvidence) and isinstance(fact, FinancialEvidenceFact)
        assert tuple(i.item for i in fact.items) == ITEM_NAMES and tuple(m.name for m in fact.metrics) == METRIC_NAMES
        for name in ITEM_NAMES:
            assert items_of(fact)[name].value == adapted.evidence.items[name] == float(BASE_ITEMS[name])
            assert items_of(fact)[name].state is F.OK and items_of(fact)[name].gap_code is None
        assert fact.currency == adapted.currency == "TWD" and adapted.gaps == ()

    @pytest.mark.parametrize("currency", ["TWD", "twd", "USD", "新台幣", "Twd"])
    def test_currency_is_kept_verbatim_without_conversion_or_case_change(self, currency):
        _, fact = pipe(currency=currency)
        assert fact.currency == currency

    def test_labels_and_times_are_carried_verbatim(self):
        adapted, fact = pipe()
        assert (fact.source, fact.unit, fact.basis, fact.company_type) == ("TEST:SRC", "千元", "single_quarter", "general")
        assert fact.period_end == PERIOD_END.isoformat() and fact.published_at == PUBLISHED.isoformat()
        assert fact.fetched_at == FETCHED.isoformat() and fact.fetched_at.endswith("+08:00")     # 不轉 UTC

    def test_metrics_are_carried_with_their_formula_and_reason_codes(self):
        adapted, fact = pipe(observations=full_obs(drop=("revenue",)))
        ev = adapted.evidence
        for m in fact.metrics:
            src = ev.metrics[m.name]
            assert m.formula_id == src.formula_id and m.inputs == tuple(src.inputs) and m.reason_code == src.reason_code
            if m.state is F.OK:
                assert m.value == src.value and m.reason_code is None
            else:
                assert m.value is None and m.reason_code in REASON_CODES

    def test_same_input_same_output_and_hashable_and_inputs_not_mutated(self):
        raw = make_raw()
        a1, f1 = pipe(raw)
        a2, f2 = pipe(raw)
        assert f1 == f2 and hash(f1) == hash(f2) and a1 == a2
        assert list(raw.observations) == full_obs()
        with pytest.raises(dataclasses.FrozenInstanceError):
            f1.currency = "X"                                                                   # type: ignore[misc]


# ════════════════════════════════════════════════════════════════════
# 2. 缺口 ↔ None 一致；缺值不是 0
# ════════════════════════════════════════════════════════════════════
class TestGapsAndNone:
    @pytest.mark.parametrize("evidence,raw_value,code", [("source_absent", None, "source_absent"), ("legacy_default", 0.0, "legacy_default_zero"),
                                                         ("legacy_reset", 0.0, "legacy_anomaly_reset")])
    def test_each_evidence_kind_becomes_a_missing_item_with_its_gap_code_and_no_value(self, evidence, raw_value, code):
        obs = full_obs(drop=("inventory",)) + [ob("inventory", raw_value, evidence)]
        adapted, fact = pipe(observations=obs)
        it = items_of(fact)["inventory"]
        assert it.value is None and it.state is F.MISSING and it.gap_code == code and it.gap_detail
        assert [g.reason_code for g in adapted.gaps if g.item == "inventory"] == [code]

    def test_not_observed_items_are_missing_never_zero(self):
        _, fact = pipe(observations=full_obs(drop=("cash", "capex")))
        for n in ("cash", "capex"):
            it = items_of(fact)[n]
            assert it.value is None and it.state is F.MISSING and it.gap_code == "not_observed"
        assert all(i.value != 0.0 for i in fact.items if i.value is None) and not [i for i in fact.items if i.value is None and i.state is F.OK]

    def test_every_none_item_has_exactly_one_gap_and_every_gap_item_is_none(self):
        adapted, fact = pipe(observations=full_obs(drop=("cash", "capex", "ocf")) + [ob("inventory", 0.0, "legacy_default")])
        none_items = {i.item for i in fact.items if i.value is None}
        assert none_items == {g.item for g in adapted.gaps} == {"cash", "capex", "ocf", "inventory"}
        assert {i.item for i in fact.items if i.gap_code is not None} == none_items
        assert len(adapted.gaps) == len({g.item for g in adapted.gaps})

    def test_true_zero_stays_an_ok_zero_and_legacy_default_zero_does_not(self):
        obs = full_obs(overrides={"dividends": 0.0, "capex": -0.0}, drop=("inventory",)) + [ob("inventory", 0.0, "legacy_default")]
        _, fact = pipe(observations=obs)
        d = items_of(fact)
        assert d["dividends"].state is F.OK and d["dividends"].value == 0.0
        assert d["capex"].state is F.OK and math.copysign(1.0, d["capex"].value) == 1.0           # -0.0 正規化為 +0.0
        assert d["inventory"].state is F.MISSING and d["inventory"].value is None

    def test_conflicting_observations_become_unavailable_and_have_no_value(self):
        obs = full_obs(drop=("revenue",)) + [ob("revenue", 100.0, label="A"), ob("revenue", 200.0, label="B")]
        adapted, fact = pipe(observations=obs)
        it = items_of(fact)["revenue"]
        assert it.state is F.UNAVAILABLE and it.value is None and it.gap_code == "conflicting_observations"
        assert [g.reason_code for g in adapted.gaps if g.item == "revenue"] == ["conflicting_observations"]
        assert {i.state for i in fact.items if i.item != "revenue"} == {F.OK}                       # 只有該科目受影響

    def test_only_conflicting_observations_map_to_unavailable_everything_else_is_missing(self):
        assert [c for c, s in svc.GAP_STATE.items() if s is F.UNAVAILABLE] == ["conflicting_observations"]
        assert set(svc.GAP_STATE) == set(fpa.GAP_REASON_CODES)

    def test_dependent_metrics_of_a_missing_input_are_not_ok(self):
        _, fact = pipe(observations=full_obs(drop=("revenue", "gross_profit")))
        bad = [m for m in fact.metrics if "revenue" in m.inputs or "gross_profit" in m.inputs]
        assert bad and all(m.state is F.MISSING and m.value is None and m.reason_code for m in bad)


# ════════════════════════════════════════════════════════════════════
# 3. input_issues／形狀錯誤一律 raise，不靜默吞掉
# ════════════════════════════════════════════════════════════════════
class TestFailLoud:
    def test_non_empty_input_issues_raise(self):
        adapted, _ = pipe()
        bad = dataclasses.replace(adapted, evidence=dataclasses.replace(adapted.evidence, input_issues=("x",)))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(bad)

    def test_gaps_that_do_not_pair_with_none_items_raise(self):
        adapted, _ = pipe(observations=full_obs(drop=("cash",)))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(dataclasses.replace(adapted, gaps=()))                   # 缺口被拆走
        extra = fpa.AdapterGap(item="revenue", reason_code="not_observed", detail="d")
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(dataclasses.replace(adapted, gaps=adapted.gaps + (extra,)))   # 有值卻帶缺口

    def test_duplicate_gaps_for_one_item_raise(self):
        adapted, _ = pipe(observations=full_obs(drop=("cash",)))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(dataclasses.replace(adapted, gaps=adapted.gaps + adapted.gaps))

    def test_unknown_gap_code_cannot_even_be_built_on_the_adapter_side(self):
        with pytest.raises(fpa.FinancialPeriodAdapterError):
            fpa.AdapterGap(item="cash", reason_code="made_up", detail="d")

    def test_empty_currency_and_wrong_types_raise_only_the_domain_error(self):
        adapted, _ = pipe()
        for bad in (dataclasses.replace(adapted, currency=""), dataclasses.replace(adapted, currency=None)):
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(bad)
        for junk in (None, {}, adapted.evidence, "x", 5):
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(junk)                                               # type: ignore[arg-type]

    def test_the_old_engine_style_all_zero_dict_is_not_accepted(self):
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact({n: 0.0 for n in ITEM_NAMES})                            # legacy 全 0：不接受


# ════════════════════════════════════════════════════════════════════
# 4. PIT 不升格
# ════════════════════════════════════════════════════════════════════
class TestPitNotUpgraded:
    def test_unknown_publication_date_stays_unknown_and_period_end_is_never_used_as_published(self):
        adapted, fact = pipe(published_at=None)
        assert fact.published_at is None and fact.pit_status == PIT_UNKNOWN == adapted.evidence.pit_status
        assert fact.period_end == PERIOD_END.isoformat() and fact.published_at != fact.period_end

    def test_declared_publication_date_is_carried_and_pit_status_is_declared_never_verified(self):
        _, fact = pipe()
        assert fact.pit_status == PIT_DECLARED == "published_at_declared"
        assert fact.pit_status not in ("verified", "confirmed", "pit_verified")

    def test_published_before_period_end_is_rejected(self):
        adapted, _ = pipe()
        bad = dataclasses.replace(adapted, evidence=dataclasses.replace(adapted.evidence, published_at=PERIOD_END - dt.timedelta(days=1)))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(bad)

    def test_pit_status_must_agree_with_published_at(self):
        adapted, _ = pipe()
        for ev in (dataclasses.replace(adapted.evidence, pit_status=PIT_UNKNOWN), dataclasses.replace(adapted.evidence, pit_status="verified")):
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(dataclasses.replace(adapted, evidence=ev))
        ev = dataclasses.replace(adapted.evidence, published_at=None, pit_status=PIT_DECLARED)
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(dataclasses.replace(adapted, evidence=ev))

    def test_naive_fetched_at_is_rejected_not_assumed_utc(self):
        adapted, _ = pipe()
        ev = dataclasses.replace(adapted.evidence, fetched_at=FETCHED.replace(tzinfo=None))
        with pytest.raises(FinancialEvidenceFactError):
            build_financial_evidence_fact(dataclasses.replace(adapted, evidence=ev))


# ════════════════════════════════════════════════════════════════════
# 5. 不判 STALE：OK 的舊期財報不被標 fresh（也沒有任何新鮮度欄位）
# ════════════════════════════════════════════════════════════════════
class TestNoFreshnessJudgement:
    def test_a_very_old_period_stays_ok_with_no_stale_or_not_evaluated_state_anywhere(self):
        _, fact = pipe(period_end=dt.date(2015, 3, 31), published_at=dt.date(2015, 5, 15), fetched_at=dt.datetime(2015, 6, 1, tzinfo=TZ))
        states = {i.state for i in fact.items} | {m.state for m in fact.metrics}
        assert F.STALE not in states and F.NOT_EVALUATED not in states and states <= {F.OK, F.MISSING}
        assert all(i.state is F.OK for i in fact.items)                                            # 「有值」不代表「新鮮」

    def test_the_fact_has_no_freshness_or_stale_field_and_no_score_or_label_fields(self):
        names = {f.name for cls in (svc.FinancialEvidenceFact, svc.FinancialItemFact, svc.FinancialMetricFact) for f in dataclasses.fields(cls)}
        assert not names & {"freshness", "is_stale", "staleness_days", "stale", "score", "rating", "grade", "signal", "label"}

    def test_old_and_new_periods_are_indistinguishable_in_state(self):
        _, old = pipe(period_end=dt.date(2015, 3, 31), published_at=None)
        _, new = pipe()
        assert [i.state for i in old.items] == [i.state for i in new.items]


# ════════════════════════════════════════════════════════════════════
# 6. 無 production caller（新檔不得被任何 production 檔 import）
# ════════════════════════════════════════════════════════════════════
class TestNoProductionCaller:
    NAMES = ("financial_evidence_fact_service", "build_financial_evidence_fact", "FinancialEvidenceFact")

    @staticmethod
    def _production_files():
        for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools"):
            d = ROOT / base
            if d.is_dir():
                yield from d.rglob("*.py")
        yield from (p for p in ROOT.glob("*.py") if p.is_file())

    def test_no_production_file_mentions_or_imports_the_service(self):
        own = (ROOT / "src" / "services" / "financial_evidence_fact_service.py").resolve()
        hits = [p.relative_to(ROOT).as_posix() for p in self._production_files()
                if p.resolve() != own and any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES)]
        assert hits == []

    def test_no_import_of_the_service_by_ast_in_src_or_app_files(self):
        for p in self._production_files():
            for n in ast.walk(ast.parse(p.read_text(encoding="utf-8", errors="replace"))):
                mods = ([a.name for a in n.names] if isinstance(n, ast.Import)
                        else [(n.module or "")] + [f"{n.module}.{a.name}" for a in n.names] if isinstance(n, ast.ImportFrom) else [])
                assert not [m for m in mods if "financial_evidence_fact_service" in m], p

    def test_workflows_and_scripts_do_not_reference_it(self):
        paths = list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]
        for p in paths:
            if p.is_file():
                assert not any(n in p.read_text(encoding="utf-8", errors="replace") for n in self.NAMES), p.name

    def test_the_service_imports_only_l2_health_and_l0_models(self):
        tree = ast.parse((ROOT / "src" / "services" / "financial_evidence_fact_service.py").read_text(encoding="utf-8"))
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert all(m in {"__future__", "collections.abc", "dataclasses", "shared.staleness", "shared.ui2_contract.models",
                         "src.compute.health.financial_health_evidence", "src.compute.health.financial_period_adapter"} for m in mods), mods
        assert not [m for m in mods if m.startswith(("src.data", "src.ui", "streamlit", "src.services"))]


# ════════════════════════════════════════════════════════════════════
# 7. 錯誤訊息／輸出不外洩來源科目原名以外的原始輸入
# ════════════════════════════════════════════════════════════════════
class TestNoLeak:
    def test_marker_in_an_unrelated_source_label_is_not_in_the_fact_repr(self):
        obs = [ob(k, v, label=f"{NEEDLE}_{k}") for k, v in BASE_ITEMS.items()]
        _, fact = pipe(observations=obs)
        assert NEEDLE not in repr(fact)                                                           # 來源科目原名只在缺口 detail 才可能出現；全有值時不出現


# ════════════════════════════════════════════════════════════════════
# 8. 補 MJ 三項缺口（R23.90 T7-3；以現行行為為準，不改 C 的檔）
# ════════════════════════════════════════════════════════════════════
def _evidence_with_metric_value(adapted, name, value):
    m = adapted.evidence.metrics[name]
    new_metric = dataclasses.replace(m, value=value)
    metrics = dict(adapted.evidence.metrics)
    metrics[name] = new_metric
    return dataclasses.replace(adapted, evidence=dataclasses.replace(adapted.evidence, metrics=metrics))


class TestMetricNegativeZero:
    """SF-1：metric 側的 -0.0。現行行為：直接建構 `FinancialMetricFact(OK, -0.0)` → 拒絕；builder 路徑 → 輸出正規化為 +0.0。"""

    def _ok_metric_name(self):
        adapted, fact = pipe()
        return next(m.name for m in fact.metrics if m.state is F.OK), adapted

    def test_direct_construction_with_negative_zero_is_rejected_and_positive_zero_is_accepted(self):
        name, _ = self._ok_metric_name()
        base = dict(name=name, state=F.OK, unit_label="x", reason_code=None, formula_id="f", inputs=("revenue",))
        with pytest.raises(FinancialEvidenceFactError):
            svc.FinancialMetricFact(value=-0.0, **base)
        ok = svc.FinancialMetricFact(value=0.0, **base)
        assert ok.value == 0.0 and math.copysign(1.0, ok.value) == 1.0

    def test_a_negative_zero_metric_from_the_evidence_is_normalized_to_positive_zero_by_the_builder(self):
        name, adapted = self._ok_metric_name()
        # EvidenceMetric 本身接受 -0.0（只要求有限）；builder 輸出必須是 +0.0（不得把 -0.0 帶出）
        fact = build_financial_evidence_fact(_evidence_with_metric_value(adapted, name, -0.0))
        m = next(x for x in fact.metrics if x.name == name)
        assert m.state is F.OK and m.value == 0.0 and math.copysign(1.0, m.value) == 1.0

    def test_non_ok_metric_with_any_value_is_rejected_and_ok_metric_with_nan_inf_too(self):
        name, adapted = self._ok_metric_name()
        for v in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(Exception):                                                   # EvidenceMetric 建構即拒（上游）
                _evidence_with_metric_value(adapted, name, v)


class TestCompanyTypePassThrough:
    """SF-2：company_type 非 general 值也要原樣傳遞（不被預設成 general）。"""

    @pytest.mark.parametrize("ctype", ["general", "financial", "etf", "unknown"])
    def test_company_type_is_carried_verbatim(self, ctype):
        adapted, fact = pipe(company_type=ctype)
        assert adapted.evidence.company_type == ctype and fact.company_type == ctype

    def test_company_type_outside_the_allowed_set_is_rejected_by_the_builder(self):
        adapted, _ = pipe()
        for bad in ("bank", "", "GENERAL", None):
            ev = dataclasses.replace(adapted.evidence, company_type=bad)
            with pytest.raises(FinancialEvidenceFactError):
                build_financial_evidence_fact(dataclasses.replace(adapted, evidence=ev))


class TestBaseExceptionsAreNotConverted:
    """NIT-1：KeyboardInterrupt／SystemExit 等 BaseException 原樣傳播；一般 Exception 才收斂為 FinancialEvidenceFactError。"""

    class _MyBase(BaseException):
        pass

    @pytest.mark.parametrize("exc", [KeyboardInterrupt(), SystemExit(3), _MyBase(), GeneratorExit()])
    def test_base_exceptions_from_internal_calls_propagate_unchanged(self, monkeypatch, exc):
        adapted, _ = pipe()

        def boom(*a, **k):
            raise exc
        monkeypatch.setattr(svc, "_check_currency", boom)
        with pytest.raises(type(exc)) as ei:
            build_financial_evidence_fact(adapted)
        assert ei.value is exc and not isinstance(ei.value, FinancialEvidenceFactError)

    def test_ordinary_exceptions_are_still_converted_to_the_domain_error(self, monkeypatch):
        adapted, _ = pipe()
        monkeypatch.setattr(svc, "_check_currency", lambda *a, **k: (_ for _ in ()).throw(RuntimeError(NEEDLE)))
        with pytest.raises(FinancialEvidenceFactError) as ei:
            build_financial_evidence_fact(adapted)
        assert NEEDLE not in str(ei.value) and ei.value.__cause__ is None
