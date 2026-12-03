"""tests/test_m1b_m2_freshness_fact_service.py — 資料月／新鮮度／來源狀態事實層（M5 切片 S1）行為測試。

零網路（autouse 封 socket／requests，且記錄任何嘗試，吞例外也會在收尾紅燈）；today 與 cache_dir 一律注入。
合成 parquet 一律在 tmp_path 即時建構；對真實 repo 快取只讀一次。
守衛類（AST 白名單、禁識別字、反向 import、投影間諜、突變、毒藥版）見 test_m1b_m2_freshness_fact_guards.py。
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import textwrap

import pandas as pd
import pytest

# 先完成 barrel／L1 import（macro barrel 會 eager 載入舊鏈——既有事實），之後才 patch 網路。
import src.data.macro.macro_cache_reader as R
from shared.staleness import EMPTY_FETCH_MARKER, monthly_release_status
from src.services import m1b_m2_freshness_fact_service as S

_REPO = pathlib.Path(__file__).resolve().parents[1]
_CBC = "CBC:PXWeb:EF15M01:daily_avg_level[test fixture]"
_DATES = ["2026-07-01", "2026-08-01", "2026-09-01"]
_META_NO_NEW = {"name": "finmind_m1m2", "last_updated": "2026-09-01", "row_count": 3,
                "last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "NO_NEW_DATA", "fetch_evidence": "evidence-x"}


# ═════════════ 夾具 ═════════════
@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    import socket

    import requests
    attempts: list = []

    def _deny(*a, **k):
        attempts.append((a[:1], k))
        raise AssertionError("網路呼叫被禁止")
    monkeypatch.setattr(socket.socket, "connect", _deny)
    monkeypatch.setattr(socket.socket, "connect_ex", _deny)
    monkeypatch.setattr(socket, "create_connection", _deny)
    monkeypatch.setattr(socket, "getaddrinfo", _deny)
    monkeypatch.setattr(requests.Session, "request", _deny)
    yield
    assert attempts == [], f"出現網路嘗試（即使被吞掉也算）：{attempts}"


def _frame(dates=_DATES, sources=None, *, with_source=True, extra=True):
    n = len(dates)
    d: dict = {"date": list(dates)}
    if extra:
        d["m1b"] = [30_000_000 + i for i in range(n)]
        d["m2"] = [70_000_000 + i for i in range(n)]
        d["m1b_m2_gap"] = [-0.1 * i for i in range(n)]
    if with_source:
        d["source"] = list(sources) if sources is not None else [_CBC] * n
    if extra:
        d["fetched_at"] = ["2026-10-01T00:00:00+00:00"] * n
    return pd.DataFrame(d)


def _write(tmp_path, df=None, *, meta="default"):
    (df if df is not None else _frame()).to_parquet(tmp_path / "finmind_m1m2.parquet")
    _write_meta(tmp_path, meta)
    return tmp_path


def _write_meta(tmp_path, meta="default"):
    p = tmp_path / "metadata.json"
    if meta is None:
        if p.exists():
            p.unlink()
    elif meta == "default":
        p.write_text(json.dumps({"datasets": {"finmind_m1m2": _META_NO_NEW}}), encoding="utf-8")
    elif isinstance(meta, str):
        p.write_text(meta, encoding="utf-8")
    else:
        p.write_text(json.dumps(meta), encoding="utf-8")


def _fact(tmp_path, today="2026-12-03"):
    return S.get_m1b_m2_freshness_fact(today=today, cache_dir=tmp_path)


# ═════════════ 窮舉字典／欄位 ═════════════
def test_reason_state_mapping_exhaustive_and_only_four_states():
    reasons = {v for k, v in vars(S).items() if k.startswith("REASON_") and isinstance(v, str)}
    assert reasons == set(S._REASON_STATE), "每個 REASON_* 都必須在單一對照字典，反之亦然"
    assert set(S._REASON_STATE.values()) <= S.STATES
    assert S.STATES == {"in_rule", "stale", "missing", "undeterminable"}      # 不得有第五態
    # 四態都有 reason 對應
    assert set(S._REASON_STATE.values()) == S.STATES
    assert S._REASON_STATE[S.REASON_FILE_ABSENT] == "missing" and S._REASON_STATE[S.REASON_NO_ROWS] == "missing"
    for r in (S.REASON_FILE_UNREADABLE, S.REASON_DATE_COLUMN_ABSENT):
        assert S._REASON_STATE[r] == "undeterminable"


def test_fact_fields_exact_whitelist_and_types():
    names = [f.name for f in dataclasses.fields(S.M1b2FreshnessFact)]
    assert names == ["state", "reason", "data_month", "as_of", "in_buffer", "source_kind", "upstream_state", "meta_present"]
    ann = {f.name: str(f.type) for f in dataclasses.fields(S.M1b2FreshnessFact)}
    assert set(ann.values()) <= {"str", "bool", "str | None"}, ann
    assert S.M1b2FreshnessFact.__dataclass_params__.frozen is True


def test_fact_is_frozen_and_validates_consistency():
    f = _fact_obj()
    with pytest.raises(dataclasses.FrozenInstanceError):
        f.state = "stale"          # type: ignore[misc]
    with pytest.raises(ValueError):       # reason 與 state 不一致
        S.M1b2FreshnessFact(state="in_rule", reason="stale", data_month="2026-09", as_of="2026-09-01",
                            source_kind="cbc_ef15m01")
    with pytest.raises(ValueError):       # 無值態不得帶資料月（fail closed）
        S.M1b2FreshnessFact(state="undeterminable", reason="source_blank", data_month="2026-09",
                            as_of="2026-09-01", source_kind="blank")
    with pytest.raises(ValueError):       # in_buffer 只在 in_rule
        S.M1b2FreshnessFact(state="stale", reason="stale", data_month="2026-09", as_of="2026-09-01",
                            in_buffer=True, source_kind="cbc_ef15m01")
    with pytest.raises(ValueError):       # 未知 source_kind
        S.M1b2FreshnessFact(state="missing", reason="file_absent", source_kind="whatever")
    with pytest.raises(ValueError):       # 未知 upstream_state
        S.M1b2FreshnessFact(state="missing", reason="file_absent", upstream_state="OK")
    with pytest.raises(ValueError):       # in_rule 必須來源為央行
        S.M1b2FreshnessFact(state="in_rule", reason="in_rule", data_month="2026-09", as_of="2026-09-01",
                            source_kind="other")


def _fact_obj():
    return S.M1b2FreshnessFact(state="in_rule", reason="in_rule", data_month="2026-09", as_of="2026-09-01",
                               source_kind="cbc_ef15m01")


def test_all_fact_values_are_str_bool_none_only(tmp_path):
    for f in (_fact(_write(tmp_path)), _fact(tmp_path / "nope")):
        for fld in dataclasses.fields(f):
            v = getattr(f, fld.name)
            assert v is None or isinstance(v, (str, bool)), (fld.name, v)
            assert not isinstance(v, float)


# ═════════════ 時間語意 ═════════════
@pytest.mark.parametrize("today,state,in_buffer", [
    ("2026-11-27", "in_rule", False),
    ("2026-12-03", "in_rule", True),
    ("2026-12-04", "in_rule", True),
    ("2026-12-05", "stale", False),
    ("2027-01-04", "stale", False),
])
def test_time_semantics_for_data_month_2026_09(tmp_path, today, state, in_buffer):
    f = _fact(_write(tmp_path), today)
    assert (f.state, f.in_buffer) == (state, in_buffer)
    assert f.data_month == "2026-09" and f.as_of == "2026-09-01"
    assert f.source_kind == "cbc_ef15m01" and f.reason == state


def test_in_buffer_false_outside_in_rule_even_when_overdue_positive(tmp_path):
    f = _fact(_write(tmp_path), "2026-12-05")
    assert monthly_release_status(dt.date(2026, 9, 1), indicator="m1b_m2", today=dt.date(2026, 12, 5)) == (1, 0)
    assert f.state == "stale" and f.in_buffer is False


@pytest.mark.parametrize("bad", [5, 20261203, 1.5, ["2026-12-03"], "not-a-date", "", "12/03/2026", None])
def test_unparseable_today_raises_valueerror(tmp_path, bad):
    with pytest.raises(ValueError):
        S.evaluate_freshness_fact(today=bad, cache_dir=tmp_path)
    if bad is not None:
        with pytest.raises(ValueError):
            S.get_m1b_m2_freshness_fact(today=bad, cache_dir=tmp_path)


@pytest.mark.parametrize("ok", [dt.date(2026, 12, 3), dt.datetime(2026, 12, 3, 23, 59), pd.Timestamp("2026-12-03"),
                                "2026-12-03", "2026-12-03T10:00:00"])
def test_parseable_today_forms(tmp_path, ok):
    assert _fact(_write(tmp_path), ok).state == "in_rule"


def test_core_never_touches_clock_and_wrapper_reads_it_once(tmp_path, monkeypatch):
    import shared.macro_compute as MC
    calls = []

    def _tw():
        calls.append(1)
        return dt.datetime(2026, 12, 5, 0, 30, tzinfo=dt.timezone(dt.timedelta(hours=8)))
    monkeypatch.setattr(MC, "tw_now", _tw)
    _write(tmp_path)
    S.evaluate_freshness_fact(today=dt.date(2026, 12, 3), cache_dir=tmp_path)
    assert calls == []                                      # 核心不碰時鐘
    f = S.get_m1b_m2_freshness_fact(cache_dir=tmp_path)     # today=None → 取一次台北日（12-05）
    assert calls == [1] and f.state == "stale"
    # 台北日與 UTC 日不同的時刻：以台北日為準
    monkeypatch.setattr(MC, "tw_now", lambda: dt.datetime(2026, 12, 5, 0, 30, tzinfo=dt.timezone(dt.timedelta(hours=8))))
    assert S.get_m1b_m2_freshness_fact(cache_dir=tmp_path).state == "stale"


def test_default_cache_dir_is_absolute_repo_root():
    d = S._default_cache_dir()
    assert d.is_absolute() and d == _REPO / "data_cache"


# ═════════════ 缺值／異常（reason 與 state）═════════════
def test_missing_file(tmp_path):
    f = _fact(tmp_path)
    assert (f.state, f.reason, f.data_month, f.as_of, f.source_kind) == ("missing", "file_absent", None, None, "")
    assert (f.in_buffer, f.meta_present, f.upstream_state) == (False, False, "")


def test_missing_cache_dir_itself(tmp_path):
    assert _fact(tmp_path / "does" / "not" / "exist").reason == "file_absent"


def test_zero_rows_is_missing_not_undeterminable(tmp_path):
    df = pd.DataFrame({"date": pd.Series([], dtype="object"), "m1b": pd.Series([], dtype="int64"),
                       "source": pd.Series([], dtype="object")})
    f = _fact(_write(tmp_path, df))
    assert (f.state, f.reason) == ("missing", "no_rows")


def test_corrupt_file_is_undeterminable_not_missing(tmp_path):
    (tmp_path / "finmind_m1m2.parquet").write_bytes(b"\x00garbage\xff" * 64)
    f = _fact(tmp_path)
    assert (f.state, f.reason) == ("undeterminable", "file_unreadable")
    assert f.state != "missing"


def test_truncated_real_parquet_is_undeterminable(tmp_path):
    _write(tmp_path)
    p = tmp_path / "finmind_m1m2.parquet"
    p.write_bytes(p.read_bytes()[:40])
    assert _fact(tmp_path).state == "undeterminable"


def test_path_is_a_directory_is_undeterminable(tmp_path):
    (tmp_path / "finmind_m1m2.parquet").mkdir()
    f = _fact(tmp_path)
    assert (f.state, f.reason) == ("undeterminable", "file_unreadable")


def test_date_column_absent(tmp_path):
    f = _fact(_write(tmp_path, _frame().drop(columns=["date"])))
    assert (f.state, f.reason) == ("undeterminable", "date_column_absent")


def test_date_column_absent_and_zero_rows_still_contract_error(tmp_path):
    df = pd.DataFrame({"other": pd.Series([], dtype="object")})
    assert _fact(_write(tmp_path, df)).reason == "date_column_absent"


def test_source_column_absent(tmp_path):
    f = _fact(_write(tmp_path, _frame(with_source=False)))
    assert (f.state, f.reason, f.source_kind) == ("undeterminable", "source_column_absent", "column_absent")
    assert f.data_month is None and f.as_of is None


def test_only_date_column_file_is_source_column_absent(tmp_path):
    f = _fact(_write(tmp_path, _frame(with_source=False, extra=False)))
    assert f.reason == "source_column_absent"


@pytest.mark.parametrize("bad_dates", [
    ["garbage", "also-bad", "nope"],
    [None, None, None],
    [20260701, 20260801, 20260901],                 # 整數不得被當成時間戳
    ["2026-07", "2026-08", "2026-09"],              # 缺日
])
def test_all_dates_unparsable(tmp_path, bad_dates):
    f = _fact(_write(tmp_path, _frame(dates=bad_dates)))
    assert (f.state, f.reason) == ("undeterminable", "date_unparsable")


@pytest.mark.parametrize("dates", [
    ["2026-07-01", "garbage", "2026-09-01"],
    ["2026-07-01", "2026-08-01", None],
    ["2026-07-01", "2026/08/01", "2026-09-01"],
])
def test_partial_invalid_rows(tmp_path, dates):
    f = _fact(_write(tmp_path, _frame(dates=dates)))
    assert (f.state, f.reason) == ("undeterminable", "date_invalid_row")


def test_duplicate_latest_date(tmp_path):
    f = _fact(_write(tmp_path, _frame(dates=["2026-08-01", "2026-09-01", "2026-09-01"])))
    assert (f.state, f.reason) == ("undeterminable", "latest_date_duplicate")


def test_duplicate_non_latest_date_is_not_flagged_by_this_rule(tmp_path):
    # 規格只要求「最新日重複」；較早日期重複不影響資料月判定（記錄此邊界，避免被誤讀成已檢查）
    f = _fact(_write(tmp_path, _frame(dates=["2026-07-01", "2026-07-01", "2026-09-01"])))
    assert f.state == "in_rule"


def test_future_month(tmp_path):
    f = _fact(_write(tmp_path, _frame(dates=["2026-10-01", "2026-11-01", "2027-01-01"])))
    assert (f.state, f.reason, f.data_month) == ("undeterminable", "future_date", None)


def test_latest_equals_today_is_not_future(tmp_path):
    f = _fact(_write(tmp_path, _frame(dates=["2026-07-01", "2026-08-01", "2026-12-03"])), "2026-12-03")
    assert f.state == "in_rule" and f.data_month == "2026-12"


def test_latest_one_day_after_today_is_future(tmp_path):
    f = _fact(_write(tmp_path, _frame(dates=["2026-07-01", "2026-08-01", "2026-12-04"])), "2026-12-03")
    assert f.reason == "future_date"


@pytest.mark.parametrize("blank", [None, "", "   ", float("nan")])
def test_latest_source_blank(tmp_path, blank):
    f = _fact(_write(tmp_path, _frame(sources=[_CBC, _CBC, blank])))
    assert (f.state, f.reason, f.source_kind) == ("undeterminable", "source_blank", "blank")


@pytest.mark.parametrize("srcs", [
    [_CBC, _CBC, "FinMind:TaiwanMacro"],               # 最新列他源
    [_CBC, "FinMind:x", _CBC],                          # 較早列他源 → 仍標 other（只要任一列非前綴）
    [None, _CBC, _CBC],                                 # 較早列空白也算非前綴
    [" CBC:PXWeb:EF15M01:x"] * 3,                       # 前綴嚴格比對
    ["cbc:pxweb:ef15m01:x"] * 3,
])
def test_any_non_cbc_source_is_unverified(tmp_path, srcs):
    f = _fact(_write(tmp_path, _frame(sources=srcs)))
    assert (f.state, f.reason, f.source_kind) == ("undeterminable", "source_unverified", "other")
    assert f.data_month is None


def test_source_check_precedes_freshness(tmp_path):
    # 過期且來源不可驗 → 以來源不可驗為準（不掛央行出處、不給資料月）
    f = _fact(_write(tmp_path, _frame(sources=["x", "x", "x"])), "2027-06-01")
    assert f.reason == "source_unverified"


def test_date_datetime64_dtype_works(tmp_path):
    df = _frame()
    df["date"] = pd.to_datetime(df["date"])
    assert _fact(_write(tmp_path, df)).data_month == "2026-09"


def test_date_python_date_objects_work(tmp_path):
    df = _frame()
    df["date"] = [dt.date.fromisoformat(x) for x in df["date"]]
    assert _fact(_write(tmp_path, df)).data_month == "2026-09"


def test_row_order_is_irrelevant(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    base = _fact(_write(a))
    shuf = _fact(_write(b, _frame().iloc[[2, 0, 1]].reset_index(drop=True)))
    assert base == shuf


# ═════════════ metadata／上游狀態 ═════════════
def test_meta_absent_does_not_change_freshness(tmp_path):
    f = _fact(_write(tmp_path, meta=None))
    assert (f.state, f.in_buffer) == ("in_rule", True)
    assert (f.meta_present, f.upstream_state) == (False, "")


@pytest.mark.parametrize("meta", [
    "{not json",
    "[]",
    {"datasets": []},
    {"datasets": {"finmind_m1m2": "oops"}},
    {"datasets": {"finmind_m1m2": {}}},
    {"datasets": {"other": {"last_error": "x"}}},
    {"datasets": None},
])
def test_meta_corrupt_or_wrong_shape(tmp_path, meta):
    f = _fact(_write(tmp_path, meta=meta))
    assert (f.state, f.in_buffer, f.meta_present, f.upstream_state) == ("in_rule", True, False, "")


@pytest.mark.parametrize("entry,upstream", [
    ({"last_updated": "2026-09-01"}, ""),
    ({"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "NO_NEW_DATA"}, "NO_NEW_DATA"),
    ({"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "FETCH_FAILED", "fetch_evidence": "HTTP 500"}, "FETCH_FAILED"),
    ({"last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "FETCH_FAILED"}, "UNDETERMINED"),     # 缺證據 → 降級
    ({"last_error": EMPTY_FETCH_MARKER}, "UNDETERMINED"),                                       # 舊 metadata
    ({"last_error": "ConnectionError: boom", "fetch_outcome": "NO_NEW_DATA"}, "FETCH_FAILED"),
])
def test_upstream_state_relayed_verbatim_from_l1(tmp_path, entry, upstream):
    f = _fact(_write(tmp_path, meta={"datasets": {"finmind_m1m2": entry}}))
    assert f.upstream_state == upstream and f.meta_present is True
    assert f.state == "in_rule"                     # 上游狀態與新鮮度各自獨立


def test_no_new_data_does_not_rescue_stale(tmp_path):
    f = _fact(_write(tmp_path), "2026-12-05")
    assert f.upstream_state == "NO_NEW_DATA" and f.state == "stale"


def test_upstream_state_carried_even_when_file_missing(tmp_path):
    _write_meta(tmp_path)
    f = _fact(tmp_path)
    assert (f.state, f.reason, f.upstream_state, f.meta_present) == ("missing", "file_absent", "NO_NEW_DATA", True)


# ═════════════ L1 一致性／矛盾防線 ═════════════
def test_consistency_with_l1_over_grid(tmp_path):
    asofs = ["2026-01-01", "2026-03-01", "2026-06-01", "2026-09-01", "2026-11-01"]
    checked = 0
    for a in asofs:
        d = tmp_path / a
        d.mkdir()
        _write(d, _frame(dates=[a], sources=[_CBC]))
        base = dt.date.fromisoformat(a)
        for off in range(1, 130):
            t = base + dt.timedelta(days=off)
            f = S.evaluate_freshness_fact(today=t, cache_dir=d)
            l1 = R.compute_cache_staleness("finmind_m1m2", cache_dir=d, df=pd.DataFrame({"date": [base]}), today=t)
            assert (f.state == "in_rule") == (l1["is_stale"] is False), (a, t, f, l1["is_stale"])
            assert f.state in ("in_rule", "stale")
            checked += 1
    assert checked > 500


def test_dataset_registered_as_monthly_in_l1():
    assert R.CACHE_DATASET_CADENCE["finmind_m1m2"] == ("monthly", "m1b_m2")


def _forged(monkeypatch, result):
    monkeypatch.setattr(S, "compute_cache_staleness", lambda *a, **k: result)


@pytest.mark.parametrize("res", [{"is_stale": "yes"}, {"is_stale": None}, {}, {"upstream_state": ""}])
def test_non_bool_is_stale_is_undetermined(tmp_path, monkeypatch, res):
    _write(tmp_path)
    _forged(monkeypatch, res)
    f = _fact(tmp_path)
    assert (f.state, f.reason) == ("undeterminable", "freshness_undetermined")


def test_l1_contradiction_with_period_rule_fails_closed(tmp_path, monkeypatch):
    _write(tmp_path)
    _forged(monkeypatch, {"is_stale": True, "upstream_state": ""})          # 12-03 並未落後一期
    assert _fact(tmp_path, "2026-12-03").reason == "freshness_undetermined"
    _forged(monkeypatch, {"is_stale": False, "upstream_state": ""})         # 12-05 已落後一期
    assert _fact(tmp_path, "2026-12-05").reason == "freshness_undetermined"


def test_l1_exception_or_non_dict_is_l1_failure(tmp_path, monkeypatch):
    _write(tmp_path)

    def _boom(*a, **k):
        raise RuntimeError("l1 down")
    monkeypatch.setattr(S, "compute_cache_staleness", _boom)
    f = _fact(tmp_path)
    assert (f.state, f.reason, f.meta_present) == ("undeterminable", "l1_failure", False)
    _forged(monkeypatch, None)
    assert _fact(tmp_path).reason == "l1_failure"


def test_unknown_upstream_string_is_folded_to_undetermined(tmp_path, monkeypatch):
    _write(tmp_path)
    _forged(monkeypatch, {"is_stale": False, "upstream_state": "WHATEVER"})
    assert _fact(tmp_path).upstream_state == "UNDETERMINED"


# ═════════════ 無副作用／不連網 ═════════════
def _snapshot(d: pathlib.Path):
    return {str(p.relative_to(d)): (p.stat().st_mtime_ns, p.read_bytes()) for p in sorted(d.rglob("*")) if p.is_file()}


def test_call_has_no_side_effects(tmp_path):
    _write(tmp_path)
    before = _snapshot(tmp_path)
    for t in ("2026-11-27", "2026-12-03", "2026-12-05"):
        _fact(tmp_path, t)
    assert _snapshot(tmp_path) == before


def test_missing_dir_call_creates_nothing(tmp_path):
    ghost = tmp_path / "ghost"
    S.get_m1b_m2_freshness_fact(today="2026-12-03", cache_dir=ghost)
    assert not ghost.exists() and list(tmp_path.iterdir()) == []


_SUBPROC = textwrap.dedent("""
    import json, socket, sys, traceback
    sys.path.insert(0, {repo!r})
    phase = ["import"]
    attempts = []
    def _rec(*a, **k):
        frames = [f.filename for f in traceback.extract_stack()]
        attempts.append({{"phase": phase[0], "addr": str(a[1:2] or a[:1]),
                          "from_service": any(fn.endswith("m1b_m2_freshness_fact_service.py") for fn in frames)}})
        raise OSError("network blocked")
    socket.socket.connect = _rec
    socket.socket.connect_ex = _rec
    socket.create_connection = _rec
    socket.getaddrinfo = _rec
    import requests
    requests.Session.request = _rec
    # 封網之後才 import 服務（含 L1 barrel 的 import 期行為），再呼叫
    from src.services import m1b_m2_freshness_fact_service as S
    phase[0] = "call"
    f = S.get_m1b_m2_freshness_fact(today="2026-12-03", cache_dir={cache!r})
    print("RESULT" + json.dumps({{"attempts": attempts, "state": f.state, "reason": f.reason}}))
""")

_PROXY_VARS = ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")


def _run_subproc(tmp_path, *, proxy):
    cache = tmp_path / "cache"
    cache.mkdir(exist_ok=True)
    _write(cache)
    repo_cache = _REPO / "data_cache"
    before_repo = _snapshot(repo_cache) if repo_cache.exists() else {}
    before_tmp = _snapshot(tmp_path)
    env = {k: v for k, v in os.environ.items() if k not in _PROXY_VARS}
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(_REPO)})
    if proxy:
        env["HTTP_PROXY"] = env["HTTPS_PROXY"] = proxy
    proc = subprocess.run([sys.executable, "-c", _SUBPROC.format(repo=str(_REPO), cache=str(cache))],
                          capture_output=True, text=True, timeout=300, cwd=str(tmp_path), env=env)
    line = [ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT")]
    assert line, (proc.returncode, proc.stdout[-500:], proc.stderr[-1500:])
    out = json.loads(line[-1][len("RESULT"):])
    assert _snapshot(tmp_path) == before_tmp                       # 無輸出檔變動
    assert (_snapshot(repo_cache) if repo_cache.exists() else {}) == before_repo
    assert (out["state"], out["reason"]) == ("in_rule", "in_rule")
    return out


def test_import_and_call_make_zero_network_attempts_in_subprocess(tmp_path):
    out = _run_subproc(tmp_path, proxy=None)
    assert out["attempts"] == [], out


def test_pre_existing_barrel_proxy_probe_is_not_from_service_and_call_phase_is_silent(tmp_path):
    """既有事實（非本服務造成）：`src.data.macro` eager barrel 的舊鏈模組在 import 期，若環境設了代理，
    會對「代理主機」做一次 TCP 存活探測（見 tw_stock_data_fetcher._proxy_alive_tfw）。
    本測試釘住：(1) 該探測只可能打到設定的代理位址、從不來自服務檔；(2) 呼叫階段 0 次嘗試。"""
    out = _run_subproc(tmp_path, proxy="http://127.0.0.1:9")
    assert [a for a in out["attempts"] if a["phase"] == "call"] == [], out
    assert [a for a in out["attempts"] if a["from_service"]] == [], out
    assert all("127.0.0.1" in a["addr"] and "9" in a["addr"] for a in out["attempts"]), out


# ═════════════ 真實 repo 快取（只讀，一次）═════════════
_REAL = _REPO / "data_cache" / "finmind_m1m2.parquet"


@pytest.mark.skipif(not _REAL.exists(), reason="data_cache/finmind_m1m2.parquet 不存在（未 checkout 快取）")
def test_real_repo_cache_read_only_snapshot():
    last = pd.to_datetime(pd.read_parquet(_REAL, columns=["date"])["date"]).max().date()
    if last != dt.date(2026, 9, 1):
        pytest.skip(f"快取已更新（資料月 {last}）；本釘住快照為資料月 2026-09")
    before = _REAL.read_bytes()
    f1 = S.get_m1b_m2_freshness_fact(today="2026-12-03", cache_dir=_REPO / "data_cache")
    assert (f1.state, f1.data_month, f1.in_buffer, f1.source_kind) == ("in_rule", "2026-09", True, "cbc_ef15m01")
    assert f1.upstream_state == "NO_NEW_DATA" and f1.meta_present is True
    f2 = S.get_m1b_m2_freshness_fact(today="2026-12-05", cache_dir=_REPO / "data_cache")
    assert (f2.state, f2.in_buffer) == ("stale", False)
    assert _REAL.read_bytes() == before                         # 只讀


# ═════════════ QA 修正輪：Y1 日期為 index ═════════════
def _write_indexed(tmp_path, *, with_source=True, source_as_index=False):
    df = _frame(with_source=with_source).set_index("date")
    if source_as_index and with_source:
        df = df.set_index("source", append=True)
    df.to_parquet(tmp_path / "finmind_m1m2.parquet")
    _write_meta(tmp_path)
    return tmp_path


@pytest.mark.parametrize("kw", [dict(), dict(with_source=False), dict(source_as_index=True)])
def test_date_stored_as_pandas_index_is_date_column_absent_not_an_exception(tmp_path, kw):
    f = _fact(_write_indexed(tmp_path, **kw))
    assert (f.state, f.reason) == ("undeterminable", "date_column_absent")
    assert f.data_month is None and f.as_of is None and f.in_buffer is False


def test_date_index_file_is_still_read_with_projection_only(tmp_path, monkeypatch):
    _write_indexed(tmp_path)
    seen = []
    real = pd.read_parquet

    def _spy(*a, **k):
        seen.append(k.get("columns", "<unset>"))
        return real(*a, **k)
    monkeypatch.setattr(pd, "read_parquet", _spy)
    _fact(tmp_path)
    assert seen and all(isinstance(c, list) and set(c) <= {"date", "source"} for c in seen), seen


# ═════════════ Y2 today 為 tz-aware：先轉台北日 ═════════════
_UTC = dt.timezone.utc


@pytest.mark.parametrize("today,state,in_buffer", [
    (dt.datetime(2026, 12, 4, 18, 0, tzinfo=_UTC), "stale", False),               # = 台北 12-05 02:00
    (dt.datetime(2026, 12, 4, 15, 59, 59, tzinfo=_UTC), "in_rule", True),         # = 台北 12-04 23:59:59
    (dt.datetime(2026, 12, 4, 16, 0, 0, tzinfo=_UTC), "stale", False),            # = 台北 12-05 00:00:00
    (dt.datetime(2026, 12, 4, 20, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5))), "stale", False),   # = 台北 12-05 09:00
    (dt.datetime(2026, 12, 5, 0, 30, tzinfo=dt.timezone(dt.timedelta(hours=9))), "in_rule", True),    # = 台北 12-04 23:30
    (dt.datetime(2026, 12, 5, 0, 30), "stale", False),                            # naive：視為已是台北時間
    (dt.datetime(2026, 12, 4, 23, 59, 59), "in_rule", True),
    (pd.Timestamp("2026-12-04 18:00", tz="UTC"), "stale", False),
    (pd.Timestamp("2026-12-04 15:00", tz="UTC"), "in_rule", True),
    ("2026-12-04T18:00:00+00:00", "stale", False),
    ("2026-12-04T18:00:00Z", "stale", False),
    ("2026-12-04T15:59:59+00:00", "in_rule", True),
    ("2026-12-05T00:00:00+08:00", "stale", False),
    ("2026-12-04T23:59:59+08:00", "in_rule", True),
])
def test_tz_aware_today_is_converted_to_taipei_date(tmp_path, today, state, in_buffer):
    _write(tmp_path)
    for fn in (S.evaluate_freshness_fact, S.get_m1b_m2_freshness_fact):
        kw = {"cache_dir": tmp_path}
        f = fn(today=today, **kw) if fn is S.get_m1b_m2_freshness_fact else fn(today=today, cache_dir=tmp_path)
        assert (f.state, f.in_buffer) == (state, in_buffer), (fn.__name__, today)


@pytest.mark.parametrize("now,state", [
    (dt.datetime(2026, 12, 4, 23, 59, 59, tzinfo=dt.timezone(dt.timedelta(hours=8))), "in_rule"),
    (dt.datetime(2026, 12, 5, 0, 0, 0, tzinfo=dt.timezone(dt.timedelta(hours=8))), "stale"),
])
def test_wrapper_tw_now_boundary_at_taipei_midnight(tmp_path, monkeypatch, now, state):
    import shared.macro_compute as MC
    monkeypatch.setattr(MC, "tw_now", lambda: now)
    assert S.get_m1b_m2_freshness_fact(cache_dir=_write(tmp_path)).state == state


# ═════════════ Y3 today 嚴格解析 ═════════════
@pytest.mark.parametrize("bad", [
    "2026-12-03garbage", "2026120301", "20261203T100000", "2026-12-03 ", " 2026-12-03", "\t2026-12-03\n", "", "   ", None, "20261203",
    "2026-12-03T10:00:00garbage", "2026-12-03T", "2026-12-03Z", "2026-W49-4", "2026-12", "2026-13-01",
    "2026-02-30", "２０２６-12-03", b"2026-12-03", 20261203, 1.5, [], (2026, 12, 3),
])
def test_today_parsing_is_strict_everywhere(tmp_path, bad):
    with pytest.raises(ValueError):
        S._parse_today(bad)
    with pytest.raises(ValueError):
        S.evaluate_freshness_fact(today=bad, cache_dir=tmp_path)
    if bad is not None:                     # 薄包裝的 None 代表「用台北今日」
        with pytest.raises(ValueError):
            S.get_m1b_m2_freshness_fact(today=bad, cache_dir=tmp_path)


@pytest.mark.parametrize("ok,expect", [
    ("2026-12-03", dt.date(2026, 12, 3)),
    ("2026-12-03T10:00:00", dt.date(2026, 12, 3)),
    ("2026-12-03 10:00:00", dt.date(2026, 12, 3)),
    ("2026-12-04T18:00:00+00:00", dt.date(2026, 12, 5)),
])
def test_today_parsing_accepts_strict_iso(ok, expect):
    assert S._parse_today(ok) == expect


@pytest.mark.parametrize("cell", ["2026-09-01garbage", " 2026-09-01", "2026-09-01 ", "20260901", "2026-W36-2", ""])
def test_data_row_date_standard_matches_today_standard(tmp_path, cell):
    # 資料列與 today 採同一嚴格標準：同樣的字串，today 拒收 ⇒ 資料列判為不可解析
    with pytest.raises(ValueError):
        S._parse_today(cell)
    f = _fact(_write(tmp_path, _frame(dates=["2026-07-01", "2026-08-01", cell])))
    assert (f.state, f.reason) == ("undeterminable", "date_invalid_row")


# ═════════════ 改檔後再次呼叫必回新結果（擋模組層 memo／全域狀態）═════════════
def test_second_call_after_file_change_returns_new_result(tmp_path):
    d = tmp_path / "c"
    d.mkdir()
    _write(d)
    f1 = _fact(d)
    assert (f1.state, f1.data_month, f1.upstream_state) == ("in_rule", "2026-09", "NO_NEW_DATA")
    # 同目錄換今天
    assert _fact(d, "2026-12-05").state == "stale"
    assert _fact(d, "2026-12-03").state == "in_rule"
    # 同目錄改 metadata
    _write_meta(d, {"datasets": {"finmind_m1m2": dict(_META_NO_NEW, fetch_outcome="UNDETERMINED")}})
    assert _fact(d).upstream_state == "UNDETERMINED"
    # 同目錄改資料檔：資料月變、再變來源
    _write(d, _frame(dates=["2026-05-01", "2026-06-01", "2026-07-01"]))
    f2 = _fact(d)
    assert (f2.state, f2.data_month) == ("stale", "2026-07")
    _write(d, _frame(sources=[_CBC, _CBC, ""]))
    assert (_fact(d).state, _fact(d).reason) == ("undeterminable", "source_blank")
    # 檔案被刪 → missing；再放回 → in_rule
    (d / "finmind_m1m2.parquet").unlink()
    assert _fact(d).reason == "file_absent"
    _write(d)
    assert _fact(d).state == "in_rule"


# ═════════════ cache_dir 為一般檔案／懸空 symlink ═════════════
def test_cache_dir_is_a_regular_file_is_undeterminable_not_missing(tmp_path):
    """cache_dir 本身是一般檔案 ＝ 設定／部署錯誤，不是「快取還沒產生」⇒ 不得冒充普通 missing。"""
    f_ = tmp_path / "i_am_a_file"
    f_.write_text("x")
    f = _fact(f_)
    assert (f.state, f.reason) == ("undeterminable", "file_unreadable")
    assert (f.data_month, f.as_of, f.meta_present, f.upstream_state) == (None, None, False, "")
    assert f_.read_text() == "x"                                   # 不改動


def test_dangling_symlink_as_cache_dir_is_undeterminable(tmp_path):
    link = tmp_path / "dangling_dir"
    link.symlink_to(tmp_path / "does_not_exist")
    assert link.is_symlink() and not link.exists()
    f = _fact(link)
    assert (f.state, f.reason) == ("undeterminable", "file_unreadable")


def test_dangling_symlink_as_cache_file_is_undeterminable(tmp_path):
    (tmp_path / "finmind_m1m2.parquet").symlink_to(tmp_path / "gone.parquet")
    f = _fact(tmp_path)
    assert (f.state, f.reason) == ("undeterminable", "file_unreadable")


def test_valid_symlinks_are_followed(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    _write(real)
    (tmp_path / "lnk").symlink_to(real, target_is_directory=True)
    assert _fact(tmp_path / "lnk").state == "in_rule"
    d2 = tmp_path / "d2"
    d2.mkdir()
    (d2 / "finmind_m1m2.parquet").symlink_to(real / "finmind_m1m2.parquet")
    assert _fact(d2).state == "in_rule"


def test_nonexistent_cache_dir_stays_plain_missing(tmp_path):
    # 對照組：目錄根本不存在（尚未產生快取）仍是普通缺檔，與「設定錯誤」分開
    assert _fact(tmp_path / "never_created").reason == "file_absent"


# ═════════════ 資料頁損壞時的 reason 邊界（記錄現況）═════════════
def test_corrupt_data_pages_with_valid_footer_boundary_is_recorded(tmp_path):
    """檔頭（footer）完好、資料頁損壞：投影讀取失敗後探測檔頭成功，但 `["date"]` 讀不出，
    分不清「缺日期欄」與「頁損壞」⇒ 目前標為 date_column_absent（要區分需 import pyarrow，超出白名單）。
    本測試只釘「必為 undeterminable、不得是 missing、不得丟例外」，reason 允許兩者之一並記錄在此。"""
    import numpy as np
    n = 20000
    df = pd.DataFrame({"date": ["2026-%02d-01" % (i % 9 + 1) for i in range(n)],
                       "m1b": np.random.default_rng(0).random(n), "source": [_CBC] * n})
    d = _write(tmp_path, df)
    p = d / "finmind_m1m2.parquet"
    b = bytearray(p.read_bytes())
    for i in range(8, len(b) // 3):
        b[i] ^= 0xFF
    p.write_bytes(bytes(b))
    f = _fact(d)
    assert f.state == "undeterminable" and f.state != "missing"
    assert f.reason in ("file_unreadable", "date_column_absent")


# ═════════════ __post_init__：as_of 與 data_month 一致 ═════════════
@pytest.mark.parametrize("state,reason", [("in_rule", "in_rule"), ("stale", "stale")])
def test_post_init_rejects_inconsistent_as_of_and_data_month(state, reason):
    ok = dict(state=state, reason=reason, source_kind="cbc_ef15m01")
    S.M1b2FreshnessFact(data_month="2026-09", as_of="2026-09-01", **ok)               # 對照：一致可建
    with pytest.raises(ValueError):
        S.M1b2FreshnessFact(data_month="2026-08", as_of="2026-09-01", **ok)           # 月份不符
    with pytest.raises(ValueError):
        S.M1b2FreshnessFact(data_month="2026-09", as_of="2025-09-01", **ok)           # 年份不符
    with pytest.raises(ValueError):
        S.M1b2FreshnessFact(data_month=None, as_of="2026-09-01", **ok)
    with pytest.raises(ValueError):
        S.M1b2FreshnessFact(data_month="2026-09", as_of=None, **ok)
    with pytest.raises(ValueError):
        S.M1b2FreshnessFact(data_month=None, as_of=None, **ok)
