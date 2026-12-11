"""Q40 D4：cron 入庫 [20,80] 與正式消費 SSOT [30,70] 不是同一檢查；離線候選＋負控。"""
import math
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from shared import pmi_range as R
from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN
from src.compute.macro import dated_inputs as DI

REPO = Path(__file__).resolve().parent.parent


def test_ssot_untouched():
    assert (PMI_VALID_MIN, PMI_VALID_MAX) == (30.0, 70.0)
    assert (R.PMI_RAW_STORE_MIN, R.PMI_RAW_STORE_MAX) == (20.0, 80.0)


def test_cron_literal_matches_named_constants():
    src = (REPO / "scripts/update_macro_history.py").read_text(encoding="utf-8")
    m = re.search(r"if (\d+) <= _val <= (\d+):", src)
    assert m and (float(m[1]), float(m[2])) == (R.PMI_RAW_STORE_MIN, R.PMI_RAW_STORE_MAX)


@pytest.mark.parametrize("v,exp", [
    (50.0, R.IN_SANITY), (30.0, R.IN_SANITY), (70.0, R.IN_SANITY), (62.5, R.IN_SANITY),
    (29.9, R.OUT_OF_SANITY_RAW_KEPT), (20.0, R.OUT_OF_SANITY_RAW_KEPT),
    (70.1, R.OUT_OF_SANITY_RAW_KEPT), (80.0, R.OUT_OF_SANITY_RAW_KEPT),
    (19.9, R.INVALID), (80.1, R.INVALID), (0, R.INVALID), (-5, R.INVALID),
    (math.nan, R.INVALID), (math.inf, R.INVALID), (None, R.INVALID), ("50", R.INVALID),
    (True, R.INVALID),
])
def test_classify(v, exp):
    assert R.classify_pmi(v) == exp


def _hist(v):
    return pd.DataFrame({"date": [date(2026, 9, 1)], "pmi": [v], "source": ["cron"],
                         "fetched_at": ["2026-10-01"]})


def test_prev_in_sanity_kept():
    out = DI.extract_pmi_prev(_hist(55.0), date(2026, 10, 1))["PMI_Prev_Month"]
    assert out.value == 55.0


@pytest.mark.parametrize("v", [25.0, 75.0, 29.99, 70.01])
def test_prev_out_of_sanity_is_missing_with_reason(v):
    out = DI.extract_pmi_prev(_hist(v), date(2026, 10, 1))["PMI_Prev_Month"]
    assert out.value is None and "超出合理範圍" in out.missing_reason


# ── Q40 D6 ──
from datetime import date as _d

from src.services import official_pmi_cache_fact_service as F


def test_timeline_missing_fact_all_undetermined():
    f = F.OfficialPmiFact(state=F.FACT_MISSING, reason="x")
    t = F.build_official_pmi_timeline(f)
    assert t.data_month is None and t.fetched_at == F.TIMELINE_UNDETERMINED
    assert t.publish_available == F.TIMELINE_UNDETERMINED and t.producer_run == F.TIMELINE_UNDETERMINED
    assert t.publish_rule_verified is False


def test_timeline_rejects_non_fact():
    with pytest.raises(TypeError):
        F.build_official_pmi_timeline(object())  # type: ignore[arg-type]


def test_timeline_ok_fact_separates_axes():
    class _R:
        as_of = _d(2026, 9, 1)
        ok = True
    f = F.OfficialPmiFact(state=F.FACT_OK, result=_R(), source="s", dataset="6100", fetched_at="2026-10-02T01:00:00Z")  # type: ignore[arg-type]
    t = F.build_official_pmi_timeline(f)
    assert t.data_month == _d(2026, 9, 1) and t.fetched_at == "2026-10-02T01:00:00Z"
    assert t.publish_available == F.TIMELINE_UNDETERMINED and t.producer_run == F.TIMELINE_UNDETERMINED


# ── P1 S1/S2/N2/N3 + AI2 S3（當期對稱）──
from shared.release_contract import ReleaseState


def test_timeline_marker_is_release_contract_undetermined():
    assert F.TIMELINE_UNDETERMINED is ReleaseState.UNDETERMINED
    t = F.build_official_pmi_timeline(F.OfficialPmiFact(state=F.FACT_MISSING, reason="x"))
    assert t.publish_available is ReleaseState.UNDETERMINED and t.producer_run is ReleaseState.UNDETERMINED


def test_publish_rule_consistent_with_registered_lag():
    from shared.staleness import MACRO_PUBLICATION_LAG_DAYS
    t = F.build_official_pmi_timeline(F.OfficialPmiFact(state=F.FACT_MISSING, reason="x"))
    assert MACRO_PUBLICATION_LAG_DAYS["ism_pmi"] == 1
    assert "lag_days=1" in t.publish_rule and "日曆天" in t.publish_rule and "未證" in t.publish_rule


def _ok_fact(fetched):
    class _R:
        as_of = _d(2026, 9, 1)
        ok = True
    return F.OfficialPmiFact(state=F.FACT_OK, result=_R(), source="s", dataset="6100", fetched_at=fetched)  # type: ignore[arg-type]


@pytest.mark.parametrize("raw", ["not-a-date", "2026-10-02T01:00:00", "", None])
def test_fetched_at_unparseable_or_naive_is_undetermined(raw):
    assert F.build_official_pmi_timeline(_ok_fact(raw)).fetched_at is ReleaseState.UNDETERMINED


def test_fetched_at_tz_aware_kept():
    assert F.build_official_pmi_timeline(_ok_fact("2026-10-02T01:00:00+08:00")).fetched_at == "2026-10-02T01:00:00+08:00"


@pytest.mark.parametrize("v", [30.0, 70.0])
def test_prev_boundary_inclusive_kept(v):
    assert DI.extract_pmi_prev(_hist(v), date(2026, 10, 1))["PMI_Prev_Month"].value == v


def _cur(v):
    return DI.extract_monthly({"ism_pmi": {"value": v, "date": date(2026, 10, 1)}}, None)["ISM_PMI_or_OECD_CLI"]


@pytest.mark.parametrize("v", [28.0, 29.99, 70.01, 75.0])
def test_current_out_of_sanity_is_missing(v):
    d = _cur(v)
    assert d.value is None and "超出合理範圍" in d.missing_reason


@pytest.mark.parametrize("v", [30.0, 50.0, 70.0])
def test_current_in_sanity_scored(v):
    assert _cur(v).value == v


def test_prev_out_of_sanity_does_not_touch_current():
    assert DI.extract_pmi_prev(_hist(25.0), date(2026, 10, 1))["PMI_Prev_Month"].value is None
    assert _cur(55.0).value == 55.0


# ── G1 SHOULD-2：溯源列與判缺一致（越界時標「值不存在」，不標已採用）──
def _prov(**kw):
    from tests.test_c2a_input_provenance import _infer, _inputs
    return _infer(_inputs(**kw))


def test_provenance_prev_out_of_range_marked_missing_not_adopted():
    r = _prov(prev_rows=[(date(2026, 8, 1), 25.0, "data.gov.tw:dataset:6100")])["PMI_Prev_Month"]
    assert r["exists"] is False and r["scoring_eligible"] is False and r["actual_scored"] is False
    assert r["provenance"] == "unavailable" and "超出合理範圍" in r["provenance_basis"]


def test_provenance_prev_in_range_still_adopted():
    r = _prov(prev_rows=[(date(2026, 8, 1), 30.0, "data.gov.tw:dataset:6100")])["PMI_Prev_Month"]
    assert r["exists"] is True and r["provenance"] == "official"


def test_provenance_current_out_of_range_marked_missing():
    r = _prov(pmi=75.0)["ISM_PMI_or_OECD_CLI"]
    assert r["exists"] is False and r["scoring_eligible"] is False and r["actual_scored"] is False
    assert "超出合理範圍" in r["provenance_basis"]
