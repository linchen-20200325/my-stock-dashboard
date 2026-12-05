"""tests/test_pmi_fresh_align.py — 官方 PMI 快取事實的新鮮度判定（STK-PMI-FRESH-ALIGN）。

被測物：`src.services.official_pmi_cache_fact_service.assess_official_pmi_freshness`（獨立純函式；不是 UI 接線；
不改 `OfficialPmiFact`／`get_official_pmi_fact` 的任何語意）。規則一律委派 L0 `shared.freshness_policy.assess_monthly(lag_key="ism_pmi")`，
本檔不設任何門檻。

⚠️ **零網路、零真實資料取得**：事實全部由假造 CSV 位元組經 producer 寫進 tmp_path；`data_cache/` 只做唯讀斷言、不寫。
⚠️ **本檔不含「`compute_cache_staleness('tw_pmi')` 與新函式一致」的測試**——兩者目前**不一致**（見 `TestKnownDivergenceDocumented`，
那是現況記錄，不是目標狀態）。
"""
from __future__ import annotations

import dataclasses
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

import src.services.official_pmi_cache_fact_service as svc
from shared.freshness_policy import FreshnessStatus, assess_monthly
from src.data.macro.macro_cache_reader import CACHE_DATASET_CADENCE, compute_cache_staleness
from src.services.official_pmi_cache_fact_service import (
    FACT_INVALID, FACT_MISSING, OfficialPmiFact, assess_official_pmi_freshness, get_official_pmi_fact,
)
from src.services.official_pmi_cache_producer import ingest
from tests._official_pmi_testkit import (  # noqa: F401  (autouse fixtures: block_network, isolate_default_dirs)
    block_network, csv_body, drop_mutant, isolate_default_dirs, load_mutant,
)

ROOT = Path(__file__).resolve().parent.parent
READER_REL = "src/services/official_pmi_cache_fact_service.py"
LAG_KEY = "ism_pmi"
_MAX_TODAY = date(2026, 12, 31)          # 建 fact 時的「今天」：只要 ≥ fetched 日即可（fact 本身與新鮮度無關）


def _fact_with_as_of(tmp_path, as_of: date, *, fetched_day: date | None = None) -> OfficialPmiFact:
    """用 producer 寫一份假造快取（最新資料月＝as_of），再以 reader 重驗成 ok fact。"""
    fetched_day = fetched_day or (as_of + timedelta(days=20))
    prev = (as_of.replace(day=1) - timedelta(days=1)).replace(day=1)
    body = csv_body(((prev.strftime("%Y%m"), "50.1", "-"), (as_of.strftime("%Y%m"), "51.2", "-")))
    now = datetime(fetched_day.year, fetched_day.month, fetched_day.day, 10, 0, tzinfo=timezone.utc)
    ingest(body, "manual-download", now=now, cache_dir=tmp_path)
    fact = get_official_pmi_fact(cache_dir=tmp_path, today=_MAX_TODAY)
    assert fact.ok and fact.result.as_of == as_of, fact
    return fact


def _daterange(a: date, b: date):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


_TO_STATUS = {FreshnessStatus.FRESH: svc.FRESH_STATUS_FRESH, FreshnessStatus.STALE: svc.FRESH_STATUS_STALE,
              FreshnessStatus.UNDETERMINED: svc.FRESH_STATUS_UNDETERMINABLE}


# ═════════════════════════════════════════════════════════════════════
class TestAlignedWithL0Monthly:
    """(a) 新函式逐日與 L0 `assess_monthly` 一致（同一份判定、不另寫數學）。"""

    @pytest.mark.parametrize("as_of", [date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)])
    def test_day_by_day_equals_assess_monthly(self, tmp_path, as_of):
        fact = _fact_with_as_of(tmp_path, as_of)
        for today in _daterange(date(2026, 11, 25), date(2026, 12, 12)):
            got = assess_official_pmi_freshness(fact, today=today)
            want = assess_monthly(as_of, today=today, lag_key=LAG_KEY)
            assert got.status == _TO_STATUS[want.status], (as_of, today, got, want)
            assert got.lag_periods == want.lag and got.overdue_days == want.overdue_days, (as_of, today)
            assert got.evaluated_on == today and got.data_month == as_of and got.lag_key == LAG_KEY

    def test_2026_10_data_month_boundary_1208_fresh_1209_stale(self, tmp_path):
        fact = _fact_with_as_of(tmp_path, date(2026, 10, 1))
        for today in _daterange(date(2026, 11, 25), date(2026, 12, 8)):
            r = assess_official_pmi_freshness(fact, today=today)
            assert (r.status, r.is_stale, r.reason) == ("fresh", False, svc.FRESH_REASON_WITHIN_WINDOW), today
        for today in _daterange(date(2026, 12, 9), date(2026, 12, 12)):
            r = assess_official_pmi_freshness(fact, today=today)
            assert (r.status, r.is_stale, r.reason) == ("stale", True, svc.FRESH_REASON_BEHIND_PERIODS), today

    def test_2026_09_data_month_is_stale_throughout_window(self, tmp_path):
        fact = _fact_with_as_of(tmp_path, date(2026, 9, 1))
        assert {assess_official_pmi_freshness(fact, today=t).is_stale for t in _daterange(date(2026, 11, 25), date(2026, 12, 12))} == {True}

    def test_2026_11_data_month_undeterminable_until_month_end_then_fresh(self, tmp_path):
        fact = _fact_with_as_of(tmp_path, date(2026, 11, 1), fetched_day=date(2026, 12, 2))
        for today in _daterange(date(2026, 11, 25), date(2026, 11, 30)):      # 資料月＝當月 → L0 UNDETERMINED，原樣轉出
            r = assess_official_pmi_freshness(fact, today=today)
            assert (r.status, r.is_stale, r.reason) == ("undeterminable", None, svc.FRESH_REASON_POLICY_UNDETERMINED), today
            assert r.lag_periods is None and r.overdue_days is None
        for today in _daterange(date(2026, 12, 1), date(2026, 12, 12)):
            assert assess_official_pmi_freshness(fact, today=today).status == "fresh", today

    def test_current_month_data_month_is_undeterminable_not_fresh_not_stale(self, tmp_path):
        fact = _fact_with_as_of(tmp_path, date(2026, 12, 1), fetched_day=date(2026, 12, 3))
        r = assess_official_pmi_freshness(fact, today=date(2026, 12, 5))
        assert (r.status, r.is_stale, r.reason) == ("undeterminable", None, svc.FRESH_REASON_POLICY_UNDETERMINED)
        assert assess_monthly(date(2026, 12, 1), today=date(2026, 12, 5), lag_key=LAG_KEY).status is FreshnessStatus.UNDETERMINED

    def test_future_data_month_is_undeterminable(self, tmp_path):
        """(d) 資料月在未來（相對 today）。"""
        fact = _fact_with_as_of(tmp_path, date(2026, 12, 1), fetched_day=date(2026, 12, 3))
        for today in (date(2026, 11, 20), date(2026, 11, 30), date(2026, 12, 1)):
            r = assess_official_pmi_freshness(fact, today=today)
            assert (r.status, r.is_stale) == ("undeterminable", None), today

    def test_policy_detail_is_carried_for_traceability(self, tmp_path):
        r = assess_official_pmi_freshness(_fact_with_as_of(tmp_path, date(2026, 10, 1)), today=date(2026, 12, 5))
        assert r.policy_detail == assess_monthly(date(2026, 10, 1), today=date(2026, 12, 5), lag_key=LAG_KEY).reason
        assert r.fact_state == "ok" and r.fact_reason is None


# ═════════════════════════════════════════════════════════════════════
class TestFailClosedOnMissingOrInvalid:
    """(c) 缺檔／壞檔 → fact 非 ok → undeterminable（既非 stale 也非 fresh）。"""

    def test_injected_missing_dir(self, tmp_path):
        fact = get_official_pmi_fact(cache_dir=tmp_path / "nope", today=date(2026, 12, 5))
        assert fact.state == FACT_MISSING
        r = assess_official_pmi_freshness(fact, today=date(2026, 12, 5))
        assert (r.status, r.is_stale, r.reason) == ("undeterminable", None, svc.FRESH_REASON_FACT_MISSING)
        assert r.fact_state == FACT_MISSING and r.fact_reason == svc.REASON_CACHE_MISSING and r.data_month is None

    def test_default_dir_missing(self):
        """預設目錄（autouse 已隔離成空的拋棄式目錄；真 `data_cache/official_pmi` 目前也不存在）→ 同樣 missing。"""
        fact = get_official_pmi_fact(today=date(2026, 12, 5))
        assert fact.state == FACT_MISSING
        r = assess_official_pmi_freshness(fact, today=date(2026, 12, 5))
        assert r.is_stale is None and r.status == "undeterminable"

    def test_invalid_fact(self, tmp_path):
        (tmp_path / "tw_pmi_6100.json").write_text("{not json", encoding="utf-8")
        fact = get_official_pmi_fact(cache_dir=tmp_path, today=date(2026, 12, 5))
        assert fact.state == FACT_INVALID
        r = assess_official_pmi_freshness(fact, today=date(2026, 12, 5))
        assert (r.status, r.is_stale, r.reason) == ("undeterminable", None, svc.FRESH_REASON_FACT_INVALID)
        assert r.fact_reason == fact.reason

    def test_never_false_or_true_for_non_ok(self, tmp_path):
        for fact in (OfficialPmiFact(state=FACT_MISSING, reason="x"), OfficialPmiFact(state=FACT_INVALID, reason="y")):
            assert assess_official_pmi_freshness(fact, today=date(2026, 12, 5)).is_stale is None


# ═════════════════════════════════════════════════════════════════════
class TestInputValidation:
    @pytest.mark.parametrize("bad", [datetime(2026, 12, 5, 10, 0), datetime(2026, 12, 5, tzinfo=timezone.utc), "2026-12-05", None, 20261205])
    def test_today_must_be_a_plain_date(self, tmp_path, bad):
        fact = _fact_with_as_of(tmp_path, date(2026, 10, 1))
        with pytest.raises(ValueError):
            assess_official_pmi_freshness(fact, today=bad)

    @pytest.mark.parametrize("bad", [None, "ok", {"state": "ok"}])
    def test_fact_must_be_an_official_pmi_fact(self, bad):
        with pytest.raises(TypeError):
            assess_official_pmi_freshness(bad, today=date(2026, 12, 5))

    def test_result_is_frozen_and_self_consistent(self, tmp_path):
        r = assess_official_pmi_freshness(_fact_with_as_of(tmp_path, date(2026, 10, 1)), today=date(2026, 12, 5))
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.is_stale = True                                               # type: ignore[misc]
        with pytest.raises(ValueError):
            svc.OfficialPmiFreshness(status="fresh", is_stale=None, reason=svc.FRESH_REASON_WITHIN_WINDOW, evaluated_on=date(2026, 12, 5))
        with pytest.raises(ValueError):
            svc.OfficialPmiFreshness(status="undeterminable", is_stale=False, reason=svc.FRESH_REASON_FACT_MISSING, evaluated_on=date(2026, 12, 5))
        with pytest.raises(ValueError):
            svc.OfficialPmiFreshness(status="stale", is_stale=True, reason=svc.FRESH_REASON_WITHIN_WINDOW, evaluated_on=date(2026, 12, 5))


# ═════════════════════════════════════════════════════════════════════
class TestFactSemanticsUntouched:
    """(e) 新函式存在不改變 `get_official_pmi_fact` 的 ok 語意與 `OfficialPmiFact` 的形狀。"""

    def test_ok_fact_is_ok_regardless_of_staleness(self, tmp_path):
        fact = _fact_with_as_of(tmp_path, date(2026, 9, 1))                  # 這份在 2026-12 是 stale
        assert assess_official_pmi_freshness(fact, today=date(2026, 12, 5)).is_stale is True
        again = get_official_pmi_fact(cache_dir=tmp_path, today=date(2026, 12, 5))
        assert again.ok and again == fact and again.reason is None

    def test_fact_has_no_is_stale_and_same_fields(self):
        assert not hasattr(OfficialPmiFact, "is_stale")
        assert [f.name for f in dataclasses.fields(OfficialPmiFact)] == [
            "state", "reason", "result", "source", "dataset", "fetched_at", "body_sha256"]

    def test_get_fact_does_not_call_freshness(self, tmp_path):
        src = (ROOT / READER_REL).read_text(encoding="utf-8")
        body = src.split("def get_official_pmi_fact", 1)[1].split("\ndef ", 1)[0]
        assert "assess_official_pmi_freshness" not in body and "assess_monthly" not in body


# ═════════════════════════════════════════════════════════════════════
class TestExistingMacroCacheUntouched:
    """(b) 既有 macro PMI 快取（proxy／UNDETERMINED 語意）不被本任務改動。

    ⚠️ 這是對「現況快照」的釘子：若日後資料更新 PR 合理地讓這些值變化（例如 live hit 使 `is_proxy` 轉 False），
    應由該 PR 有意識地更新本測試。parquet 的 sha256 **不在此釘**（cron 每次更新都會變；且測試不得呼叫外部 git 工具）——
    改釘「列數只增不減、來源欄單一、不含本函式的任何寫入路徑」；與 `git show HEAD:` 的逐位元組比對由實作者在驗證時手動做、寫入回報。
    """

    def test_last_good_json_still_proxy(self):
        d = json.loads((ROOT / "data_cache" / "macro_last_good" / "tw_pmi.json").read_text(encoding="utf-8"))
        assert d["is_proxy"] is True

    def test_metadata_tw_pmi_still_undetermined(self):
        m = json.loads((ROOT / "data_cache" / "metadata.json").read_text(encoding="utf-8"))
        assert m["datasets"]["tw_pmi"]["fetch_outcome"] == "UNDETERMINED"

    def test_parquet_not_shrunk_and_single_source(self):
        df = pd.read_parquet(ROOT / "data_cache" / "tw_pmi.parquet")
        assert len(df) >= 172
        assert set(df["source"].astype(str)) == {"data.gov.tw:dataset:6100"}

    def test_new_code_has_no_write_path_to_macro_cache(self):
        src = (ROOT / READER_REL).read_text(encoding="utf-8")
        for token in ("tw_pmi.parquet", "macro_last_good", "metadata.json", "to_parquet", "write_text"):
            assert token not in src, token

    def test_official_pmi_dir_absent_in_repo(self):
        assert not (ROOT / "data_cache" / "official_pmi").exists()


# ═════════════════════════════════════════════════════════════════════
class TestKnownDivergenceDocumented:
    """**已知分歧（AI2 方案 B；現況記錄，不是目標狀態；方案 A「登記 tw_pmi 並對齊」不立案）。**

    這裡釘的是「兩條新鮮度路徑**目前**結論不同」這個事實，免得有人誤以為它們一致。若日後有人真的做了對齊
    （登記 `tw_pmi` 於 `CACHE_DATASET_CADENCE`、或讓 `compute_cache_staleness` 的月頻分支對當月資料月回無法判定），
    這些測試**會紅**——那時應由該次改動有意識地更新本類別，而不是把它當 bug 修回去。
    """

    def test_compute_cache_staleness_tw_pmi_is_unregistered_and_always_stale(self, tmp_path):
        """①：`tw_pmi` 未登記 → `compute_cache_staleness` 一律 is_stale=True（原因含「未登記」）；
        新函式在同一個 today=2026-12-05 對資料月 2026-10 回 fresh——**兩者相反**。現無 caller 以 'tw_pmi' 呼叫前者。"""
        assert "tw_pmi" not in CACHE_DATASET_CADENCE
        old = compute_cache_staleness("tw_pmi", cache_dir=tmp_path, today=date(2026, 12, 5))
        assert old["is_stale"] is True and "未登記" in (old["reason"] or "")
        new = assess_official_pmi_freshness(_fact_with_as_of(tmp_path / "c", date(2026, 10, 1)), today=date(2026, 12, 5))
        assert new.is_stale is False
        assert old["is_stale"] != new.is_stale                                  # 分歧確實存在

    def test_assess_monthly_current_month_undetermined_but_compute_cache_staleness_is_not(self, tmp_path):
        """②：資料月＝當月時，L0 `assess_monthly`（與新函式）回 UNDETERMINED／undeterminable；
        `compute_cache_staleness` 對**已登記**月頻資料（finmind_m1m2，tmp 內存 DataFrame，不碰 data_cache）則判成確定的 fresh（is_stale=False）。"""
        today, data_month = date(2026, 12, 5), date(2026, 12, 1)
        assert assess_monthly(data_month, today=today, lag_key=LAG_KEY).status is FreshnessStatus.UNDETERMINED
        new = assess_official_pmi_freshness(_fact_with_as_of(tmp_path / "c", data_month, fetched_day=date(2026, 12, 3)), today=today)
        assert (new.status, new.is_stale) == ("undeterminable", None)
        old = compute_cache_staleness("finmind_m1m2", cache_dir=tmp_path, df=pd.DataFrame({"date": [pd.Timestamp(data_month)]}), today=today)
        assert old["is_stale"] is False and old["periods_behind"] is not None and old["periods_behind"] <= 0      # 當月被判成確定的新鮮


# ═════════════════════════════════════════════════════════════════════
class TestMutation:
    """(f) 拿掉防線，對應測試必須轉紅（記憶體內突變版；另有真檔突變由實作者手動做並還原，見回報）。每則先證明突變後行為變壞、再證明真檔正確。"""

    def test_undetermined_turned_into_fresh(self, tmp_path):
        mod = load_mutant(READER_REL, "if verdict.status is FreshnessStatus.FRESH:",
                          "if verdict.status in (FreshnessStatus.FRESH, FreshnessStatus.UNDETERMINED):")
        try:
            fact = _fact_with_as_of(tmp_path, date(2026, 12, 1), fetched_day=date(2026, 12, 3))
            m = mod.assess_official_pmi_freshness(mod.OfficialPmiFact(**{f.name: getattr(fact, f.name) for f in dataclasses.fields(fact)}),
                                                  today=date(2026, 12, 5))
            assert m.is_stale is False                                            # 突變後「資料月＝當月」被判成新鮮
        finally:
            drop_mutant()
        assert assess_official_pmi_freshness(fact, today=date(2026, 12, 5)).is_stale is None

    def test_undetermined_turned_into_stale(self, tmp_path):
        mod = load_mutant(READER_REL, "if verdict.status is FreshnessStatus.STALE:",
                          "if verdict.status in (FreshnessStatus.STALE, FreshnessStatus.UNDETERMINED):")
        try:
            fact = _fact_with_as_of(tmp_path, date(2026, 12, 1), fetched_day=date(2026, 12, 3))
            m = mod.assess_official_pmi_freshness(mod.OfficialPmiFact(**{f.name: getattr(fact, f.name) for f in dataclasses.fields(fact)}),
                                                  today=date(2026, 12, 5))
            assert m.is_stale is True
        finally:
            drop_mutant()
        assert assess_official_pmi_freshness(fact, today=date(2026, 12, 5)).is_stale is None

    def test_wrong_lag_key_moves_the_boundary(self, tmp_path):
        mod = load_mutant(READER_REL, 'PMI_LAG_KEY = "ism_pmi"', 'PMI_LAG_KEY = "tw_export"')
        try:
            fact = _fact_with_as_of(tmp_path, date(2026, 10, 1))
            m = mod.assess_official_pmi_freshness(mod.OfficialPmiFact(**{f.name: getattr(fact, f.name) for f in dataclasses.fields(fact)}),
                                                  today=date(2026, 12, 9))
            assert m.is_stale is False                                            # 換 lag_key 後 12-09 不再是 stale（真檔：stale）
        finally:
            drop_mutant()
        assert assess_official_pmi_freshness(fact, today=date(2026, 12, 9)).is_stale is True

    def test_dropping_the_non_ok_branch(self):
        mod = load_mutant(READER_REL, "    if not fact.ok:\n        if fact.state not in", "    if False:\n        if fact.state not in")
        try:
            missing = mod.OfficialPmiFact(state=FACT_MISSING, reason="cache_missing")
            with pytest.raises(AttributeError):                                   # 突變後把 result=None 當成有資料月去用
                mod.assess_official_pmi_freshness(missing, today=date(2026, 12, 5))
        finally:
            drop_mutant()
        assert assess_official_pmi_freshness(OfficialPmiFact(state=FACT_MISSING, reason="cache_missing"),
                                              today=date(2026, 12, 5)).is_stale is None

    def test_missing_judged_stale(self):
        mod = load_mutant(READER_REL, "return OfficialPmiFreshness(status=FRESH_STATUS_UNDETERMINABLE, is_stale=None, reason=reason, evaluated_on=today,",
                          "return OfficialPmiFreshness(status=FRESH_STATUS_STALE, is_stale=True, reason=FRESH_REASON_BEHIND_PERIODS, evaluated_on=today,")
        try:
            m = mod.assess_official_pmi_freshness(mod.OfficialPmiFact(state=FACT_MISSING, reason="cache_missing"), today=date(2026, 12, 5))
            assert m.is_stale is True                                             # 突變後缺檔被判過期
        finally:
            drop_mutant()
        assert assess_official_pmi_freshness(OfficialPmiFact(state=FACT_MISSING, reason="cache_missing"),
                                              today=date(2026, 12, 5)).is_stale is None

    def test_dropping_the_today_type_check(self, tmp_path):
        mod = load_mutant(READER_REL, "    if isinstance(today, datetime) or not isinstance(today, date):\n        raise ValueError(\"today must be a datetime.date (Taipei calendar day)\")\n\n    if not fact.ok",
                          "    if not fact.ok")
        try:
            miss = mod.OfficialPmiFact(state=FACT_MISSING, reason="cache_missing")
            mod.assess_official_pmi_freshness(miss, today=datetime(2026, 12, 5, 10, 0))      # 突變後 datetime 被默默收下
        finally:
            drop_mutant()
        with pytest.raises(ValueError):
            assess_official_pmi_freshness(OfficialPmiFact(state=FACT_MISSING, reason="cache_missing"), today=datetime(2026, 12, 5, 10, 0))
