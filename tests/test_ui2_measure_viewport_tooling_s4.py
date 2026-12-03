"""【DEC-137／R23.178】量測腳本新增的兩個輔助：瀏覽器對外請求計數、展開後等高度穩定再量。

對外請求計數：量測期間瀏覽器對「本機以外」的任何 http／https／ws／wss 連線都必須記下並判紅（證據 meta.external_requests.count 必須是 0）。
等高度穩定（F1 回修後的準確描述）：取樣**真實捲動容器** `stMain` 的 `scrollHeight`（Streamlit 1.59.2／1.56.0 實測；`documentElement` 恆等視窗高度、展開時不動）；
總等待不短於舊的固定 350ms（收合後也由固定 250ms 改為同一套穩定化，≥350ms）；連續 4 次取樣（約 360ms 窗口）變動 ≤0.5px 才算穩定；
逾時不吞掉（回報 `stable=False`、照量照判）；找不到容器 fail loud。bb3b777d 的第一版曾取樣 `documentElement`（等於空操作且把 350ms 縮成約 240ms），本檔有它的負控。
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


# ───────────────────────── 等高度穩定（F1：取樣真實捲動容器 stMain，不是 documentElement）
@pytest.mark.parametrize("samples,ok", [
    ([], False), ([10], False), ([10, 10], False), ([10, 10, 10], False), ([10, 10, 10, 10], True), ([10, 11, 11, 11], False),
    ([5, 10, 10, 10, 10], True), ([10, 10.4, 10.2, 10.1], True), ([10, 10.6, 10, 10], False), ([10, 10, 10, 10, 20], False),
])
def test_height_is_stable(samples, ok):
    assert MV.height_is_stable(samples) is ok


class _FakePage:
    """假 page：`documentElement` 恆為視窗高度（Streamlit 實況）；`stMain` 依序列變動（序列用完維持最後一值）。
    `evaluate` 以 JS 字串內容分流：含 stMain 選擇器 → 容器；其餘 → documentElement。"""

    def __init__(self, container, doc=844.0):
        self.container = list(container)
        self.doc = doc
        self.waited = 0
        self.calls = {"container": 0, "doc": 0}

    def evaluate(self, js):
        if "stMain" in js:
            self.calls["container"] += 1
            if not self.container:
                return None
            return self.container.pop(0) if len(self.container) > 1 else self.container[0]
        self.calls["doc"] += 1
        return self.doc

    def wait_for_timeout(self, ms):
        self.waited += ms


def _old_wait_height_stable(page, *, interval_ms: int = 120, max_ms: int = 4000):
    """QA 重現用的**舊實作**（bb3b777d）：取樣 documentElement、連續 3 次差 ≤0.5 即穩定、不設最短等待。"""
    samples, waited = [], 0
    while waited <= max_ms:
        samples.append(float(page.evaluate("() => document.documentElement.scrollHeight")))
        if len(samples) >= 3 and max(samples[-3:]) - min(samples[-3:]) <= 0.5:
            break
        page.wait_for_timeout(interval_ms)
        waited += interval_ms
    return samples


_GROWING = [1960, 2400, 3168, 3200, 3225, 3225, 3225, 3225, 3225, 3225, 3225, 3225, 3225, 3225]


def test_old_documentElement_sampling_declares_stable_while_the_container_is_still_growing():
    """負控（F1 的 QA 重現）：documentElement 恆定、stMain 仍在長——舊實作誤判穩定（空操作），新實作等到容器真的停。"""
    old_page = _FakePage(_GROWING)
    old = _old_wait_height_stable(old_page)
    assert len(old) == 3 and old_page.waited <= 240 and old_page.calls["container"] == 0     # 約 240ms 內就宣告穩定，且根本沒看容器
    new_page = _FakePage(_GROWING)
    new = MV.wait_height_stable(new_page)
    assert new["stable"] is True and new["final_height"] == 3225.0
    assert new_page.calls["container"] > 0 and new_page.calls["doc"] == 0
    assert new["waited_ms"] >= 600 > old_page.waited                                          # 等到容器停（遠比舊的久）


def test_wait_never_shorter_than_the_old_fixed_350ms_even_when_already_stable():
    p = _FakePage([2000] * 30)
    r = MV.wait_height_stable(p)
    assert r["stable"] is True and r["waited_ms"] >= MV.HEIGHT_STABLE_MIN_MS >= 350 and p.waited >= 350


def test_stability_window_must_be_quiet_not_just_a_single_equal_pair():
    p = _FakePage([100, 100, 100, 200, 200, 200, 200, 200, 200, 200, 200, 200])         # 短暫停頓（<視窗）又長：不可在停頓處收工
    r = MV.wait_height_stable(p)
    assert r["final_height"] == 200.0 and r["stable"] is True


def test_wait_height_stable_timeout_is_reported_not_swallowed_and_not_raised():
    p = _FakePage([float(i * 7) for i in range(1, 400)])                               # 一直在長
    r = MV.wait_height_stable(p, interval_ms=500, max_ms=1500)
    assert r["stable"] is False and r["waited_ms"] >= 1500 and p.waited <= 2000 and len(r["samples"]) >= 3


def test_missing_scroll_container_fails_loud_instead_of_sampling_documentElement():
    with pytest.raises(RuntimeError, match="stMain"):
        MV.wait_height_stable(_FakePage([]))


def test_scroll_container_selector_matches_the_measurement_js():
    """取樣用的容器與 `measure_state` 的 `main` 是同一個選擇器（不是另一個巧合不同的元素）。"""
    import inspect
    assert MV.SCROLL_CONTAINER_SELECTOR == '[data-testid="stMain"]'
    assert 'document.querySelector(\'[data-testid=\\"stMain\\"]\')' in MV._JS_CONTAINER_HEIGHT or "stMain" in MV._JS_CONTAINER_HEIGHT
    assert "document.documentElement.scrollHeight" not in inspect.getsource(MV.wait_height_stable)
    assert "document.querySelector('[data-testid=\"stMain\"]')" in MV._JS or '[data-testid="stMain"]' in MV._JS


def test_height_stability_report_flags_unstable_records():
    ok = {"viewport_name": "mobile", "page": "p4_data", "expanded": {"height_stable": True, "collapse_height_stable": True}}
    bad = {"viewport_name": "desktop", "page": "p4_data", "expanded": {"height_stable": False, "collapse_height_stable": True}}
    bad2 = {"viewport_name": "desktop1280", "page": "p4_data", "expanded": {"height_stable": True, "collapse_height_stable": False}}
    assert MV.height_stability_report([ok])["all_stable"] is True
    r = MV.height_stability_report([ok, bad, bad2])
    assert r["all_stable"] is False and r["unstable"] == ["desktop/p4_data", "desktop1280/p4_data"] and r["measured"] == 3
    assert MV.height_stability_report([])["all_stable"] is False                     # 沒量到＝不算穩定（不空轉通過）


def test_measure_items_expanded_uses_the_stability_wait_for_both_open_and_close():
    import inspect
    src = inspect.getsource(MV.measure_items_expanded)
    assert src.count("wait_height_stable(page)") == 2 and "wait_for_timeout(350)" not in src and "wait_for_timeout(250)" not in src
    for k in ("height_stable", "collapse_height_stable", "height_wait_ms", "height_final"):
        assert k in src


def test_real_meta_carries_height_stability():
    import inspect
    assert '"height_stability": height_stability_report(results)' in inspect.getsource(MV._run_real)
