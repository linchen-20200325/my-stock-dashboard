"""tests/test_ui2_tw_pmi_item.py — 🗂 資料頁台灣 PMI（#1199 r02 R-5）：L3 事實層＋feed 隔離。

鎖兩件事：
1. L3 `tw_pmi_fact_service.get_tw_pmi_fact` 對各種本地檔狀態的判定（有檔／缺檔／缺欄／壞日期／重複月／未來日／
   非有限值／超出合理範圍／讀取例外／新鮮度判定例外），以及新鮮度邊界（委派 L0 `monthly_release_status`（不經 L1 登記表），
   本檔**不寫天數**，邊界日由實測鎖住：資料月 2026-10-01 → 2026-12-08 仍規則內、2026-12-09 過期）。
2. 真 feed `read_real_snapshot` 的隔離：PMI 讀取例外／缺檔只影響 🗂 PMI 列，台股／位階列與其他四頁不變。

⛔ 不做網路取數：全部以 `tmp_path` 寫 parquet；不碰真實 `data_cache/`。
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import math

import pandas as pd
import pytest

from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN
from shared.ui2_contract.models import FieldState
from shared.ui2_contract.pages import P4_DATA, PAGE_IDS
from src.data.macro import macro_cache_reader as MCR
from src.services import tw_pmi_fact_service as S
from src.services.ui2 import data_page as DP
from src.services.ui2.real_canonical import get_real_page_vm
from tests import test_ui2_real_feed as RFT

SRC = "data.gov.tw:dataset:6100"
FETCHED = "2026-11-02T19:21:46+00:00"
TODAY = dt.date(2026, 12, 3)
PMI_I = 4                                            # 🗂 資料頁 8 項清單中台灣 PMI 的索引


def _write(tmp_path, rows, *, cols=("date", "pmi", "source", "fetched_at")):
    df = pd.DataFrame(rows, columns=list(cols))
    df.to_parquet(tmp_path / MCR.TW_PMI_PARQUET_NAME, index=False)
    return tmp_path


def _hist(last="2026-10-01", value=62.5, n=4):
    months = pd.date_range(end=pd.Timestamp(last), periods=n, freq="MS")
    rows = [(m.date().isoformat(), 50.0 + i, SRC, FETCHED) for i, m in enumerate(months[:-1])]
    rows.append((months[-1].date().isoformat(), value, SRC, FETCHED))
    return rows


def fact(tmp_path, today=TODAY):
    return S.get_tw_pmi_fact(today=today, cache_dir=tmp_path)


# ═══════════════════════════ 1. L3 事實層
def test_file_present_gives_latest_month_value_source_and_fetched_at(tmp_path):
    f = fact(_write(tmp_path, _hist()))
    assert (f.ok, f.value, f.as_of, f.source, f.fetched_at) == (True, 62.5, "2026-10-01", SRC, FETCHED)
    assert (f.is_stale, f.reason, f.failed, f.anomaly) == (False, "", False, False)


def test_rows_out_of_order_still_pick_the_latest_month(tmp_path):
    rows = _hist()
    f = fact(_write(tmp_path, [rows[-1], *rows[:-1]]))
    assert (f.as_of, f.value) == ("2026-10-01", 62.5)


def test_file_missing_is_not_ok_and_never_zero(tmp_path):
    f = fact(tmp_path)
    assert (f.ok, f.value, f.as_of, f.is_stale) == (False, None, None, None)
    assert f.reason == S.REASON_SOURCE_ABSENT and not f.failed and not f.anomaly


@pytest.mark.parametrize("cols", [("date", "source", "fetched_at"), ("pmi", "source", "fetched_at")])
def test_missing_required_column_is_not_ok(tmp_path, cols):
    rows = [tuple(v for c, v in zip(("date", "pmi", "source", "fetched_at"), r) if c in cols) for r in _hist()]
    f = fact(_write(tmp_path, rows, cols=cols))
    # 檔存在但缺必要欄 ＝ 讀不出（🔴 failed），不再當「資料未備」
    assert (f.ok, f.value, f.reason, f.failed, f.anomaly) == (False, None, S.REASON_SOURCE_UNREADABLE, True, False)


def test_corrupt_file_is_failed_not_missing(tmp_path):
    (tmp_path / MCR.TW_PMI_PARQUET_NAME).write_bytes(b"this is not parquet \x00\xff")
    f = fact(tmp_path)
    assert (f.ok, f.value, f.reason, f.failed, f.is_stale) == (False, None, S.REASON_SOURCE_UNREADABLE, True, None)


def test_empty_file_is_failed_not_missing(tmp_path):
    (tmp_path / MCR.TW_PMI_PARQUET_NAME).write_bytes(b"")
    f = fact(tmp_path)
    assert (f.ok, f.reason, f.failed) == (False, S.REASON_SOURCE_UNREADABLE, True)


@pytest.mark.parametrize("src", [
    "", "unknown", "Yahoo", None, "data.gov.tw:dataset:6101", " data.gov.tw:dataset:6100x",
    # Y1：與預期字樣只差前後空白也必須判 source_mismatch（⛔ 去空白後才比）
    " data.gov.tw:dataset:6100", "data.gov.tw:dataset:6100 ", " data.gov.tw:dataset:6100 ", "\tdata.gov.tw:dataset:6100",
    "data.gov.tw:dataset:6100\n", "\u3000data.gov.tw:dataset:6100", "   ", b"data.gov.tw:dataset:6100",
])
def test_source_mismatch_is_anomaly_without_a_value(tmp_path, src):
    rows = _hist()
    rows[-1] = (rows[-1][0], rows[-1][1], src, rows[-1][3])
    f = fact(_write(tmp_path, rows))
    assert (f.ok, f.value, f.reason, f.anomaly, f.failed) == (False, None, S.REASON_SOURCE_MISMATCH, True, False)
    assert f.as_of == "2026-10-01"


def test_correct_source_is_ok(tmp_path):
    f = fact(_write(tmp_path, _hist()))
    assert (f.ok, f.reason, f.source) == (True, "", S.EXPECTED_TW_PMI_SOURCE)


def test_expected_source_literal_matches_the_cron_writer():
    """字樣常數必須與 cron 寫入 `tw_pmi` 的那一行逐字相同（讀檔字串比對，⛔ import script）。"""
    import pathlib
    import re
    txt = (pathlib.Path(__file__).resolve().parent.parent / "scripts" / "update_macro_history.py").read_text(encoding="utf-8")
    hits = re.findall(r'_df\["source"\]\s*=\s*"([^"]+)"', txt)
    assert S.EXPECTED_TW_PMI_SOURCE in hits and "data.gov.tw:dataset:6100" in hits


def test_no_parsable_date_is_not_ok(tmp_path):
    f = fact(_write(tmp_path, [("not-a-date", 55.0, SRC, FETCHED)]))
    assert (f.ok, f.value, f.reason) == (False, None, S.REASON_NO_VALID_DATE)


def test_fresh_boundary_last_in_rule_day(tmp_path):
    """資料月 2026-10-01：下一期（2026-11）發布後緩衝內＝仍規則內（天數全由 L0／L1 既有 SSOT 決定）。"""
    f = fact(_write(tmp_path, _hist()), today=dt.date(2026, 12, 8))
    assert (f.ok, f.is_stale) == (True, False)


def test_stale_first_day_after_the_boundary(tmp_path):
    f = fact(_write(tmp_path, _hist()), today=dt.date(2026, 12, 9))
    assert (f.ok, f.is_stale, f.value) == (True, True, 62.5)     # 過期仍給值（講實話，不擋資料）


def test_boundary_agrees_with_the_l0_ssot_directly(tmp_path):
    """新鮮度＝L0 `monthly_release_status`（發布延遲取既有 `ism_pmi` 登記）；⛔ 不經 L1 登記表（釘檔保護、未登記）。"""
    from shared.staleness import monthly_release_status
    _write(tmp_path, _hist())
    for d in (dt.date(2026, 12, 8), dt.date(2026, 12, 9)):
        behind, _ = monthly_release_status(dt.date(2026, 10, 1), indicator="ism_pmi", today=d)
        assert fact(tmp_path, today=d).is_stale is (behind is None or behind >= 1)


def test_duplicate_latest_month_is_anomaly_without_a_value(tmp_path):
    rows = _hist()
    f = fact(_write(tmp_path, [*rows, (rows[-1][0], 49.0, SRC, FETCHED)]))
    assert (f.ok, f.value, f.reason, f.anomaly) == (False, None, S.REASON_DUPLICATE_LATEST_MONTH, True)


def test_future_month_is_anomaly(tmp_path):
    f = fact(_write(tmp_path, _hist(last="2027-01-01")))
    assert (f.ok, f.value, f.reason, f.anomaly) == (False, None, S.REASON_FUTURE_AS_OF, True)


def test_latest_value_nan_does_not_fall_back_to_an_older_month(tmp_path):
    f = fact(_write(tmp_path, _hist(value=float("nan"))))
    assert (f.ok, f.value, f.reason, f.anomaly) == (False, None, S.REASON_VALUE_NOT_FINITE, False)


@pytest.mark.parametrize("v", [PMI_VALID_MIN - 0.1, PMI_VALID_MAX + 0.1])
def test_value_out_of_range_is_anomaly(tmp_path, v):
    f = fact(_write(tmp_path, _hist(value=v)))
    assert (f.ok, f.value, f.reason, f.anomaly) == (False, None, S.REASON_VALUE_OUT_OF_RANGE, True)


@pytest.mark.parametrize("v", [PMI_VALID_MIN, PMI_VALID_MAX])
def test_value_on_the_range_edge_is_ok(tmp_path, v):
    f = fact(_write(tmp_path, _hist(value=v)))
    assert f.ok and math.isclose(f.value, v)


def test_read_exception_is_failed_not_missing(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("disk")
    monkeypatch.setattr(MCR, "load_tw_pmi_history", boom)
    f = fact(tmp_path)
    assert (f.ok, f.value, f.reason, f.failed) == (False, None, S.REASON_READ_EXCEPTION, True)


def test_staleness_judgement_failure_is_unknown_not_fresh(tmp_path, monkeypatch):
    _write(tmp_path, _hist())

    def boom(*a, **k):
        raise RuntimeError("calendar")
    import shared.staleness as _stl
    monkeypatch.setattr(_stl, "monthly_release_status", boom)
    f = fact(tmp_path)
    assert (f.ok, f.value, f.is_stale) == (True, 62.5, None)


def test_service_never_writes_into_the_cache_dir(tmp_path):
    _write(tmp_path, _hist())
    before = sorted(p.name for p in tmp_path.iterdir())
    fact(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == before


# ═══════════════════════════ 2. 真 feed 隔離（PMI 只影響 🗂 PMI 列）
def _data_items(snap):
    vm = get_real_page_vm(P4_DATA, snap)
    sec = next(s for s in vm.context.sections if s.section_id == "data_freshness_items")
    return sec.fields


def test_feed_carries_the_pmi_fact_into_the_data_row(monkeypatch):
    snap = RFT._feed(monkeypatch)
    assert snap.pmi is not None and snap.pmi.as_of == "2026-10-01" and snap.pmi_error == ""
    f = _data_items(snap)[PMI_I]
    assert (f.label, f.state, f.freshness.as_of, f.freshness.source) == ("台灣 PMI", FieldState.OK, "2026-10-01", None)
    assert "62.5" not in repr(f)                     # PMI 值不上畫面（W3-P1 只顯資料日）


def test_feed_pmi_exception_only_turns_the_pmi_row_red(monkeypatch):
    ok = RFT._feed(monkeypatch)
    bad = RFT._feed(monkeypatch, pmi_exc=OSError("x"))
    assert bad.pmi is None and bad.pmi_error == "OSError"
    a, b = _data_items(ok), _data_items(bad)
    twii_red = _data_items(RFT._feed(monkeypatch, twii_exc=OSError("y")))[0]
    assert b[PMI_I].state is FieldState.UNAVAILABLE and b[PMI_I].status_text == twii_red.status_text   # 同台股列既有字樣
    assert b[PMI_I].freshness.as_of is None
    assert [x for i, x in enumerate(a) if i != PMI_I] == [x for i, x in enumerate(b) if i != PMI_I]
    for p in PAGE_IDS:
        if p != P4_DATA:
            assert get_real_page_vm(p, ok) == get_real_page_vm(p, bad), p
    assert (ok.twii, ok.regime) == (bad.twii, bad.regime)


def test_feed_pmi_missing_is_data_not_ready_not_zero(monkeypatch):
    miss = RFT._pmi_view(ok=False, value=None, as_of=None, source="", fetched_at="", is_stale=None,
                         reason=S.REASON_SOURCE_ABSENT)
    snap = RFT._feed(monkeypatch, pmi=miss)
    f = _data_items(snap)[PMI_I]
    assert f.state is FieldState.MISSING and f.freshness.as_of is None
    assert not any(t in repr(f) for t in (" 0 ", "0.0", "'0'"))
    assert DP.WIRED_ITEM_KEYS == {"twii", "pmi", "regime"}


def test_feed_pmi_stale_counts_as_stale(monkeypatch):
    snap = RFT._feed(monkeypatch, pmi=RFT._pmi_view(is_stale=True))
    assert _data_items(snap)[PMI_I].state is FieldState.STALE


def test_feed_pmi_contract_violation_is_red_not_ok(monkeypatch):
    bad = dataclasses.replace(RFT._pmi_view(), value=float("nan"))
    snap = RFT._feed(monkeypatch, pmi=bad)
    assert snap.pmi is None and snap.pmi_error
    assert _data_items(snap)[PMI_I].state is FieldState.UNAVAILABLE
