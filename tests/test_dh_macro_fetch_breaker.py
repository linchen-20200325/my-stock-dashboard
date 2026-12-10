"""tests/test_dh_macro_fetch_breaker.py — DH-MACRO-FETCH-BREAKER（export_db／push_holdings 無效外連止血＋rf 來源揭露）。

log 證據（G1 12-07／12-08／12-09 三日一致）：
  · FinMind TaiwanBusinessIndicator HTTP 400「Your level is register」（帳號等級不足＝確定性失敗，卻被重試 3 次×2 個 caller）
  · data.gov.tw v1／v2 catalog（meta／search）全 404 ＝端點退役，候選泛掃每日 ≥24 次必死請求
  · FRED API 無 key → HTTP 400「api_key is not set」（必死請求）
  · FEDFUNDS 取不到時 Sharpe 的 rf 退回政策常數 5.33，輸出未揭露
守的是：
  A. proxy_helper.fetch_url 的 opt-in `status_out`（預設行為逐字不變；確定性 4xx 不重試）
  B. TBI：400 level → 單次即停＋明確原因；其他失敗連續 2 次才停；成功重置
  C. data.gov.tw catalog：斷路器包裝；泛掃總請求量大幅下降；成功重置
  D. FRED API 無 key 不發請求（CPI／FedFunds／M1B-M2），有 key 照舊
  E. dividend_station：Sharpe rf 來源揭露（加性，數值不變）
  F. 突變：拿掉任一防線 → 被偵測
全程離線 fixture，不外連。
"""
from __future__ import annotations

import inspect
import pathlib
import sys
import types

import pandas as pd
import pytest

import src.data.macro.macro_snapshot as ms
import src.data.macro.tw_macro as twm
import src.data.proxy.proxy_helper as ph
from shared.endpoint_breaker import BREAKER, KEY_DGTW_CATALOG, KEY_FINMIND_TBI


@pytest.fixture(autouse=True)
def _clean_breaker():
    BREAKER.reset()
    twm.fetch_business_indicator_series.cache_clear()
    yield
    BREAKER.reset()
    twm.fetch_business_indicator_series.cache_clear()


def _tbi():
    """TTL 快取（含 fail_cooldown）會吞掉第 2 次呼叫；每次呼叫前清快取，才能測斷路器本身。"""
    twm.fetch_business_indicator_series.cache_clear()
    return twm.fetch_business_indicator_series(token="t")


class _Resp:
    def __init__(self, status=200, text="", content=b""):
        self.status_code, self.text, self.content, self.encoding = status, text, content or text.encode(), "utf-8"

    def json(self):
        import json
        return json.loads(self.text or "{}")


# ───────────────────────── A. fetch_url status_out ─────────────────────────
class _Sess:
    def __init__(self, status, body=""):
        self.status, self.body, self.calls = status, body, 0

    def get(self, *a, **k):
        self.calls += 1
        return _Resp(self.status, self.body)


@pytest.fixture
def fu(monkeypatch):
    ph._URL_CACHE.clear()
    monkeypatch.setattr(ph, "get_proxy_config", lambda: None)
    monkeypatch.setattr(ph, "nas_relay_fetch", lambda *a, **k: None)
    return monkeypatch


def _with_sess(fu, status, body=""):
    s = _Sess(status, body)
    fu.setattr(ph, "_get_thread_session", lambda lean=False: s)
    return s


@pytest.mark.parametrize("status", [400, 401, 402, 404, 410, 422])
def test_status_out_deterministic_4xx_no_retry_and_captured(fu, status):
    s = _with_sess(fu, status, "Your level is register")
    so: dict = {}
    assert ph.fetch_url("https://x.test/a", attempts=3, status_out=so) is None
    assert s.calls == 1 and so["status"] == status and "level" in so["body"]


@pytest.mark.parametrize("status", [400, 404])
def test_without_status_out_behavior_unchanged_retries(fu, status):
    """負控：不傳 status_out → 與修前逐字相同（仍重試 attempts 次）。"""
    s = _with_sess(fu, status)
    assert ph.fetch_url("https://x.test/b", attempts=3) is None
    assert s.calls == 3


def test_status_out_5xx_still_retried(fu):
    s = _with_sess(fu, 503)
    so: dict = {}
    assert ph.fetch_url("https://x.test/c", attempts=3, status_out=so) is None
    assert s.calls == 3 and so["status"] == 503


def test_status_out_success_returns_response(fu):
    s = _with_sess(fu, 200, "ok")
    so: dict = {}
    r = ph.fetch_url("https://x.test/d", attempts=3, status_out=so)
    assert r is not None and r.status_code == 200 and s.calls == 1 and so == {}


# ───────────────────────── B. TBI ─────────────────────────
def _tbi_patch(monkeypatch, status, body, calls):
    def _fu(url, **k):
        calls.append(url)
        so = k.get("status_out")
        if so is not None:
            so["status"], so["body"] = status, body
        return None
    monkeypatch.setattr(twm, "fetch_url", _fu)


def test_tbi_level_register_400_single_stop(monkeypatch, capsys):
    calls: list = []
    _tbi_patch(monkeypatch, 400, '{"msg":"Your level is register, please upgrade"}', calls)
    assert _tbi() is None      # signal caller
    assert _tbi() is None      # leading caller：不再請求
    assert _tbi() is None
    assert len(calls) == 1 and BREAKER.is_open(KEY_FINMIND_TBI)
    out = capsys.readouterr().out
    assert "等級不足" in out and "確定性失敗" in out                    # log 明確原因


def test_tbi_other_failure_needs_two_strikes(monkeypatch):
    calls: list = []
    _tbi_patch(monkeypatch, 503, "x", calls)
    _tbi()
    assert not BREAKER.is_open(KEY_FINMIND_TBI)
    _tbi()
    assert BREAKER.is_open(KEY_FINMIND_TBI) and len(calls) == 2
    _tbi()
    assert len(calls) == 2


def test_tbi_400_without_level_text_is_not_permanent(monkeypatch):
    calls: list = []
    _tbi_patch(monkeypatch, 400, '{"msg":"bad param"}', calls)
    _tbi()
    assert not BREAKER.is_open(KEY_FINMIND_TBI)


def test_tbi_success_resets(monkeypatch):
    BREAKER.record_failure(KEY_FINMIND_TBI, "x")
    rows = [{"date": "2026-01-01", "monitoring": 20, "monitoring_color": "綠", "leading": 100.0}]
    import json
    monkeypatch.setattr(twm, "fetch_url", lambda url, **k: _Resp(200, json.dumps({"data": rows})))
    df = _tbi()
    assert df is not None and len(df) == 1
    assert not BREAKER.is_open(KEY_FINMIND_TBI)
    BREAKER.record_failure(KEY_FINMIND_TBI, "y")                         # 重置後第 1 敗不應斷開
    assert not BREAKER.is_open(KEY_FINMIND_TBI)


# ───────────────────────── C. data.gov.tw catalog ─────────────────────────
from shared.endpoint_breaker import KEY_DGTW_SEARCH  # noqa: E402

_META = "https://data.gov.tw/api/v1/rest/dataset/{}"


def _fu_status(calls: list, status):
    """fake fetch_url：寫回指定 status（None＝連線錯誤／逾時，無 status）；一律回 None（非 200）。"""
    def _fu(url, **k):
        calls.append(url)
        so = k.get("status_out")
        if so is not None and status is not None:
            so["status"], so["body"] = status, ""
        return None
    return _fu


def test_catalog_connection_errors_open_after_two_then_skip(monkeypatch):
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, None))
    assert twm.dgtw_catalog_get(_META.format(6099), dataset_level=True) is None
    assert twm.dgtw_catalog_get(_META.format(6100), dataset_level=True) is None
    assert BREAKER.is_open(KEY_DGTW_CATALOG)
    assert twm.dgtw_catalog_get(_META.format(6101), dataset_level=True) is None
    assert len(calls) == 2


@pytest.mark.parametrize("status", [500, 502, 503, 403])
def test_catalog_dataset_level_non404_failures_count(monkeypatch, status):
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, status))
    twm.dgtw_catalog_get(_META.format(1), dataset_level=True)
    twm.dgtw_catalog_get(_META.format(2), dataset_level=True)
    assert BREAKER.is_open(KEY_DGTW_CATALOG)


def test_single_id_404_never_counts_as_endpoint_failure(monkeypatch):
    """正控（AI2 裁示）：單一候選 ID 404＝資料集不存在，不得計為端點故障；連續 30 個 404 也不斷。"""
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, 404))
    for i in range(30):
        assert twm.dgtw_catalog_get(_META.format(i), dataset_level=True) is None
    assert not BREAKER.is_open(KEY_DGTW_CATALOG) and len(calls) == 30


def test_partial_recovery_later_candidate_still_reachable(monkeypatch):
    """端點局部恢復：前面候選 404、後面候選 200 → 仍取得可用候選，斷路器全程未開、失敗計數被成功重置。"""
    seq = iter([404] * 10 + [200])

    def _fu(url, **k):
        st = next(seq)
        if st == 200:
            return _Resp(200, "{}")
        k["status_out"]["status"] = st
        return None
    monkeypatch.setattr(twm, "fetch_url", _fu)
    r = None
    for i in range(11):
        r = twm.dgtw_catalog_get(_META.format(i), dataset_level=True)
        assert not BREAKER.is_open(KEY_DGTW_CATALOG)
    assert r is not None and r.status_code == 200


def test_endpoint_level_404_counts_for_search_key_only(monkeypatch):
    """search 端點 404＝端點層（非單一資料集）→ 計入 SEARCH key；不連帶讓 metadata（CATALOG key）跳過候選。"""
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, 404))
    twm.dgtw_catalog_get("https://data.gov.tw/api/v1/rest/search", key=KEY_DGTW_SEARCH)
    twm.dgtw_catalog_get("https://data.gov.tw/api/v2/rest/search", key=KEY_DGTW_SEARCH)
    assert BREAKER.is_open(KEY_DGTW_SEARCH) and not BREAKER.is_open(KEY_DGTW_CATALOG)
    twm.dgtw_catalog_get(_META.format(6099), dataset_level=True)
    assert len(calls) == 3                                           # metadata 仍照常請求


def test_catalog_helper_success_resets(monkeypatch):
    monkeypatch.setattr(twm, "fetch_url", lambda url, **k: _Resp(200, "{}"))
    BREAKER.record_failure(KEY_DGTW_CATALOG, "x")
    assert twm.dgtw_catalog_get("https://data.gov.tw/x") is not None
    BREAKER.record_failure(KEY_DGTW_CATALOG, "y")
    assert not BREAKER.is_open(KEY_DGTW_CATALOG)


def _scan(label="t"):
    return twm._dgtw_ndc_indicator_series(twm._DGTW_NDC_SIGNAL_KEYWORDS, twm._DGTW_NDC_SIGNAL_VALUE_KEYWORDS,
                                          twm._DGTW_NDC_SIGNAL_CANDIDATE_IDS, label=label)


def test_all_404_scan_round_semantics_and_request_volume(monkeypatch):
    """全 404（12-07／08／09 實況）：第 1 輪完整探測（不因單一 404 中斷、不誤跳過候選）→ 整輪全失敗記 1 次；
    第 2 輪整輪失敗 → 斷開；第 3 輪起 metadata 零請求。語意不變（全失敗→None）。"""
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, 404))
    assert _scan() is None
    n1 = len(calls)
    assert n1 >= len(twm._DGTW_NDC_SIGNAL_CANDIDATE_IDS)              # 第 1 輪：候選全部探測到（沒被誤斷）
    assert not BREAKER.is_open(KEY_DGTW_CATALOG)                      # 只記 1 次，未達門檻
    assert _scan("t2") is None
    n2 = len(calls) - n1
    assert BREAKER.is_open(KEY_DGTW_CATALOG) and n2 >= len(twm._DGTW_NDC_SIGNAL_CANDIDATE_IDS)
    before = len(calls)
    assert _scan("t3") is None
    meta_calls = [u for u in calls[before:] if "/dataset/" in u]
    assert meta_calls == []                                           # 斷開後 metadata 零請求（search 另有自己的 key）
    assert len(calls) - before <= 2                                   # 至多殘留 search 探測（其 key 另計）


def test_one_good_candidate_in_round_prevents_round_failure(monkeypatch):
    """該輪只要有一個 200 → 不記整輪失敗（局部恢復不誤斷）。"""
    seq = {"n": 0}

    def _fu(url, **k):
        if "/dataset/" in url:
            seq["n"] += 1
            if seq["n"] == 5:
                return _Resp(200, "{}")
        k["status_out"]["status"] = 404
        return None
    monkeypatch.setattr(twm, "fetch_url", _fu)
    assert _scan() is None                                            # 200 但無 resources → 解析不到仍 None
    assert not BREAKER.is_open(KEY_DGTW_CATALOG)
    assert BREAKER._fails.get(KEY_DGTW_CATALOG, 0) == 0


def test_zip_route_round_counts_once_not_per_url(monkeypatch):
    calls: list = []
    monkeypatch.setattr(twm, "fetch_url", _fu_status(calls, 404))
    assert twm._dgtw_ndc_signal_from_zip() is None
    assert len(calls) == len(twm._DGTW_DATASET_META_URLS)             # 每個 meta URL 都探（單一 404 不中斷）
    assert not BREAKER.is_open(KEY_DGTW_CATALOG) and BREAKER._fails.get(KEY_DGTW_CATALOG) == 1
    twm._dgtw_ndc_signal_from_zip()
    assert BREAKER.is_open(KEY_DGTW_CATALOG)


def test_no_raw_fetch_url_on_catalog_urls_in_source():
    """守衛：catalog meta／search 迴圈不得再直接 fetch_url（必經 dgtw_catalog_get）。"""
    src = inspect.getsource(twm)
    for needle in ("fetch_url(_su,", "fetch_url(_mu,"):
        assert needle not in src, needle
    ms_src = inspect.getsource(ms)
    assert "_fu_ex(_meta_url_ex" not in ms_src and "dgtw_catalog_get" in ms_src


# ───────────────────────── D. FRED 無 key ─────────────────────────
def _fred_patch(monkeypatch):
    urls: list = []

    def _fu(url, **k):
        urls.append(url)
        return None
    monkeypatch.setattr(ph, "fetch_url", _fu)          # `from src.data.proxy import fetch_url` 轉發到 proxy_helper

    def _no_net(*a, **k):                               # 其他來源（BLS／Yahoo 等）一律離線，不外連
        raise ConnectionError("offline fixture")
    import requests
    monkeypatch.setattr(requests.sessions.Session, "request", _no_net)
    monkeypatch.setattr(requests, "get", _no_net)
    return urls


def test_fedfunds_no_key_skips_fred_api(monkeypatch, capsys):
    urls = _fred_patch(monkeypatch)
    out = ms.fetch_fed_funds_block(fred_api_key="")
    assert not any("api.stlouisfed.org" in u for u in urls)
    assert any("fredgraph.csv" in u for u in urls)                        # 無 key 的公開 CSV 路徑仍照打
    assert "FRED-API:skip(無 FRED key)" in out["_err_fed_funds"]           # 如實標示缺值原因
    assert "fed_funds" not in out                                          # 不以任何值冒充


def test_fedfunds_with_key_still_calls_fred_api(monkeypatch):
    urls = _fred_patch(monkeypatch)
    ms.fetch_fed_funds_block(fred_api_key="K" * 32)
    assert any("api.stlouisfed.org" in u for u in urls)


def test_cpi_no_key_skips_fred_api(monkeypatch):
    urls = _fred_patch(monkeypatch)
    ms.fetch_cpi_block(fred_api_key="")
    assert not any("api.stlouisfed.org" in u for u in urls)


def test_cpi_with_key_still_calls_fred_api(monkeypatch):
    urls = _fred_patch(monkeypatch)
    ms.fetch_cpi_block(fred_api_key="K" * 32)
    assert any("api.stlouisfed.org" in u for u in urls)


def test_m1b_m2_tier1_no_key_skips_fred_api(monkeypatch):
    urls = _fred_patch(monkeypatch)
    monkeypatch.setattr(twm, "fetch_cbc_m1b_m2", lambda **k: {"error": "x"}, raising=False)
    ms.fetch_m1b_m2_block(fred_api_key="")
    assert not any("api.stlouisfed.org" in u for u in urls)


# ───────────────────────── E. rf 來源揭露 ─────────────────────────
def _fetch_metrics_with_rf(monkeypatch, rf_return):
    import numpy as np

    import src.services.dividend_station_service as svc
    idx = pd.bdate_range("2020-01-02", periods=900)
    px = pd.DataFrame({"Close": pd.Series(np.linspace(50, 100, len(idx)), index=idx)})
    divs = pd.Series([1.0, 1.2], index=pd.to_datetime(["2024-07-01", "2025-01-02"]))
    fake = types.ModuleType("src.data.etf.etf_fetch")
    fake.fetch_etf_price = lambda t, period="5y": px
    fake.fetch_etf_dividends = lambda t: divs
    fake.fetch_etf_info = lambda t, *a, **k: {}
    monkeypatch.setitem(sys.modules, "src.data.etf.etf_fetch", fake)
    monkeypatch.setattr("src.compute.etf.etf_calc.calc_premium_discount",
                        lambda info, df, tk='': {"premium_pct": 0.5}, raising=False)
    monkeypatch.setattr("src.compute.etf.etf_quality.compute_etf_quality",
                        lambda t: {"stars": None}, raising=False)
    monkeypatch.setattr("src.services.etf_scoring_service.ensure_etf_rf_injected",
                        lambda: rf_return, raising=False)
    monkeypatch.setattr(svc, "_fetch_peer_ranks", lambda t: {3: 0.1, 6: 0.2, 12: 0.3})
    return svc.fetch_metrics("0056")


def test_sharpe_rf_source_fallback_is_disclosed(monkeypatch):
    from shared.signal_thresholds import ETF_SHARPE_RF_FALLBACK_PCT
    import src.compute.etf.etf_calc as ec
    monkeypatch.setattr(ec, "_RF_PCT", ETF_SHARPE_RF_FALLBACK_PCT)
    m = _fetch_metrics_with_rf(monkeypatch, None)            # FEDFUNDS 取不到
    assert m["sharpe_rf_pct"] == pytest.approx(ETF_SHARPE_RF_FALLBACK_PCT)
    assert "預設值" in m["sharpe_rf_source"] and "非當期觀測" in m["sharpe_rf_source"]
    assert m["sharpe"] is not None


def test_sharpe_rf_source_live_is_labelled(monkeypatch):
    import src.compute.etf.etf_calc as ec
    monkeypatch.setattr(ec, "_RF_PCT", 4.33)
    m = _fetch_metrics_with_rf(monkeypatch, 4.33)
    assert m["sharpe_rf_source"] == "FRED/FEDFUNDS(即時)" and m["sharpe_rf_pct"] == pytest.approx(4.33)


def test_sharpe_value_unchanged_by_disclosure(monkeypatch):
    """加性揭露：同一 rf 下 sharpe 數值與揭露無關（兩種來源標示，相同 rf → 相同 sharpe）。"""
    import src.compute.etf.etf_calc as ec
    monkeypatch.setattr(ec, "_RF_PCT", 3.0)
    a = _fetch_metrics_with_rf(monkeypatch, None)["sharpe"]
    b = _fetch_metrics_with_rf(monkeypatch, 3.0)["sharpe"]
    assert a == pytest.approx(b)


def test_row_detail_shows_rf_source():
    import src.services.dividend_station_service as svc

    def _m(t, ak="etf"):
        return {"weekly_close": _wk(), "sharpe": 1.0, "current_price": 60.0,
                "inception_years": 8, "ann_return_3y_pct": 10, "total_return_1y_pct": 15,
                "annual_yield_pct": 6, "peer_ranks": None,
                "sharpe_rf_source": "預設值 5.33%（FRED 即時利率取不到，非當期觀測）"}
    r = svc.build_station_rows([{"ticker": "0056", "held": True}], vix=18, metrics_fn=_m)[0]
    assert "非當期觀測" in r["_detail"]["夏普無風險利率"]


def _wk():
    import numpy as np
    idx = pd.bdate_range("2020-01-02", periods=300)
    return pd.Series(np.linspace(50, 80, len(idx)), index=idx).resample("W-FRI").last().dropna()


def test_row_detail_absent_when_no_rf_info():
    import src.services.dividend_station_service as svc

    def _m(t, ak="etf"):
        return {"weekly_close": _wk(), "sharpe": 1.0, "current_price": 60.0,
                "inception_years": 8, "peer_ranks": None}
    r = svc.build_station_rows([{"ticker": "0056", "held": True}], vix=18, metrics_fn=_m)[0]
    assert "夏普無風險利率" not in r["_detail"]


# ───────────────────────── F. 突變 ─────────────────────────
def _mutant(module, old: str, new: str):
    src = pathlib.Path(module.__file__).read_text(encoding="utf-8")
    assert src.count(old) == 1, (old[:60], src.count(old))
    mod = types.ModuleType("_mut_" + module.__name__.split(".")[-1])
    mod.__file__, mod.__package__ = module.__file__, module.__package__
    sys.modules[mod.__name__] = mod
    try:
        exec(compile(src.replace(old, new), mod.__name__, "exec"), mod.__dict__)   # noqa: S102
    finally:
        sys.modules.pop(mod.__name__, None)
    return mod


def test_mutation_catalog_breaker_removed_never_skips(monkeypatch):
    m = _mutant(twm, "    if _BRK.is_open(key):\n        return None\n", "")
    calls: list = []
    monkeypatch.setattr(m, "fetch_url", _fu_status(calls, None))
    for i in range(6):
        m.dgtw_catalog_get(_META.format(i), dataset_level=True)
    assert len(calls) == 6 and BREAKER.is_open(KEY_DGTW_CATALOG)      # 突變體：開了仍照打（正式版第 3 次起零請求）


def test_mutation_dataset_404_exemption_removed_opens_midround(monkeypatch):
    m = _mutant(twm, "    if dataset_level and _st.get('status') == 404:\n        return None", "    if False:\n        return None")
    monkeypatch.setattr(m, "fetch_url", _fu_status([], 404))
    m.dgtw_catalog_get(_META.format(1), dataset_level=True)
    m.dgtw_catalog_get(_META.format(2), dataset_level=True)
    assert BREAKER.is_open(KEY_DGTW_CATALOG)                          # 突變體：2 個 ID 404 就誤斷（正式版不會）


def test_mutation_round_end_disabled_never_opens(monkeypatch):
    m = _mutant(twm, "    if round_.get('tried', 0) > 0 and round_.get('ok', 0) == 0:", "    if False:")
    monkeypatch.setattr(m, "fetch_url", _fu_status([], 404))
    for _ in range(3):
        m._dgtw_ndc_indicator_series(m._DGTW_NDC_SIGNAL_KEYWORDS, m._DGTW_NDC_SIGNAL_VALUE_KEYWORDS,
                                     m._DGTW_NDC_SIGNAL_CANDIDATE_IDS, label="t")
    assert not BREAKER.is_open(KEY_DGTW_CATALOG)                      # 突變體：整輪失敗不記 → 永不斷（正式版第 2 輪即斷）


def test_mutation_tbi_permanent_removed_retries(monkeypatch):
    m = _mutant(twm, "permanent=_level", "permanent=False")
    calls: list = []
    monkeypatch.setattr(m, "fetch_url", lambda url, **k: (k["status_out"].update(status=400, body="Your level is register"), calls.append(1), None)[-1])
    m.fetch_business_indicator_series.cache_clear() if hasattr(m.fetch_business_indicator_series,"cache_clear") else None; m.fetch_business_indicator_series(token="t")
    m.fetch_business_indicator_series.cache_clear() if hasattr(m.fetch_business_indicator_series,"cache_clear") else None; m.fetch_business_indicator_series(token="t")
    assert len(calls) == 2 and BREAKER.is_open(KEY_FINMIND_TBI)       # 突變體：第 2 次才斷（正式版 1 次）


def test_mutation_status_out_no_break_retries(fu):
    m = _mutant(ph, "                if _r.status_code in _DETERMINISTIC_4XX:\n                    break\n", "")
    s = _Sess(404)
    fu.setattr(m, "_get_thread_session", lambda lean=False: s)
    fu.setattr(m, "get_proxy_config", lambda: None)
    fu.setattr(m, "nas_relay_fetch", lambda *a, **k: None)
    m._URL_CACHE.clear()
    m.fetch_url("https://x.test/m", attempts=3, status_out={})
    assert s.calls == 3


def test_mutation_fred_no_key_guard_removed_calls_api(monkeypatch):
    m = _mutant(ms, "params=_ff_p, timeout=12, attempts=1) if fred_api_key else None)", "params=_ff_p, timeout=12, attempts=1))")
    urls = _fred_patch(monkeypatch)
    m.fetch_fed_funds_block(fred_api_key="")
    assert any("api.stlouisfed.org" in u for u in urls)               # 突變體重新發出必死請求
