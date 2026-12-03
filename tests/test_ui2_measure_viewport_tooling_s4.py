"""【DEC-137／R23.178】量測腳本新增的兩個輔助：瀏覽器對外請求計數、展開後等高度穩定再量。

對外請求計數：量測期間瀏覽器對「本機以外」的任何 http／https／ws／wss 連線都必須記下並判紅（證據 meta.external_requests.count 必須是 0）。
等高度穩定：只是量測前多等，**不放寬任何判定**（逾時不吞掉，照常量、照常判）。
本檔不開瀏覽器：全部用純函式與假 page。⚠️ 結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import pytest

import tests.ui2_viewport.measure_viewport as MV


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8501/", "http://localhost:8501/_stcore/stream", "ws://127.0.0.1:8501/_stcore/stream",
    "http://[::1]:8501/", "data:text/css;base64,AAAA", "blob:http://127.0.0.1:8501/abc", "about:blank",
])
def test_local_and_non_network_urls_are_not_external(url):
    assert MV.external_request_urls([url], MV.LOCAL_HOSTS) == []


@pytest.mark.parametrize("url", [
    "https://fonts.googleapis.com/css", "http://example.com/x", "wss://stream.example.org/s", "https://127.0.0.1.evil.test/x",
    "http://10.0.0.5:8501/", "https://cdn.jsdelivr.net/npm/x", "http:///nohost",
])
def test_external_network_urls_are_counted(url):
    assert MV.external_request_urls(["http://127.0.0.1:1/", url], MV.LOCAL_HOSTS) == [url]


def test_request_log_report_counts_hosts_and_allows_the_base_host():
    log = MV.RequestLog("http://127.0.0.1:8501")
    log.urls += ["http://127.0.0.1:8501/", "ws://127.0.0.1:8501/s", "https://a.example/x", "https://a.example/y", "https://b.example/z",
                 "data:x"]
    r = log.report()
    assert r["count"] == 3 and r["hosts"] == ["a.example", "b.example"] and r["total_requests"] == 6
    assert "127.0.0.1" in r["allowed_hosts"]


def test_request_log_attach_records_request_and_websocket_events():
    handlers: dict = {}

    class _Page:
        def on(self, ev, fn):
            handlers[ev] = fn

    class _Req:
        url = "https://leak.example/p"

    class _WS:
        url = "wss://leak.example/ws"

    log = MV.RequestLog("http://127.0.0.1:8501")
    log.attach(_Page())
    assert set(handlers) == {"request", "websocket"}
    handlers["request"](_Req())
    handlers["websocket"](_WS())
    assert log.report()["count"] == 2


def test_summary_fails_when_any_external_request_exists():
    base = {"states": 3, "passed": 3, "failed": []}
    ok = MV.with_request_summary(base, {"count": 0})
    assert ok["failed"] == [] and ok["external_requests"] == 0
    bad = MV.with_request_summary(base, {"count": 2})
    assert bad["failed"] == ["external_requests=2"] and bad["external_requests"] == 2
    assert base["failed"] == []                                   # 不就地改輸入


def test_measure_report_wires_the_request_log_in_both_feeds():
    """原始碼層：兩條量測路徑都建立 RequestLog、掛到每個 page、把計數寫進 meta 並併入 summary（拔掉任何一處 → 紅）。"""
    import inspect
    for fn in (MV._run_real, MV.run_measurements):
        src = inspect.getsource(fn)
        assert src.count("RequestLog(url)") == 1 and "reqlog.attach(page)" in src, fn.__name__
        assert "with_request_summary(" in src and '"external_requests": reqlog.report()' in src, fn.__name__


def test_evidence_kind_constants_are_distinct_and_labelled():
    assert MV.FIXTURE_EVIDENCE_KIND == "fixture-driven, not product evidence"
    assert MV.REAL_EVIDENCE_KIND.startswith("product") and MV.REAL_EVIDENCE_KIND != MV.FIXTURE_EVIDENCE_KIND


# ───────────────────────── 等高度穩定
@pytest.mark.parametrize("samples,ok", [
    ([], False), ([10], False), ([10, 10], False), ([10, 10, 10], True), ([10, 11, 11], False), ([5, 10, 10, 10], True),
    ([10, 10.4, 10.2], True), ([10, 10.6, 10], False), ([10, 10, 10, 20], False),
])
def test_height_is_stable(samples, ok):
    assert MV.height_is_stable(samples) is ok


class _FakePage:
    def __init__(self, heights):
        self.heights = list(heights)
        self.waited = 0

    def evaluate(self, _js):
        return self.heights.pop(0) if len(self.heights) > 1 else self.heights[0]

    def wait_for_timeout(self, ms):
        self.waited += ms


def test_wait_height_stable_waits_until_stable_then_stops():
    p = _FakePage([100, 200, 300, 300, 300, 300, 999])
    s = MV.wait_height_stable(p)
    assert s[-3:] == [300.0, 300.0, 300.0] and p.waited > 0 and 999.0 not in s


def test_wait_height_stable_timeout_returns_last_samples_and_does_not_raise():
    p = _FakePage([1, 2, 3, 4, 5, 6, 7, 8, 9, 10] * 20)
    s = MV.wait_height_stable(p, interval_ms=500, max_ms=1000)
    assert len(s) >= 3 and not MV.height_is_stable(s)            # 逾時不吞掉：呼叫端照量，不放寬
    assert p.waited <= 1500


def test_measure_items_expanded_uses_the_stability_wait_not_a_fixed_sleep():
    import inspect
    src = inspect.getsource(MV.measure_items_expanded)
    assert "wait_height_stable(page)" in src and "wait_for_timeout(350)" not in src
