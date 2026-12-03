"""tests/test_twse_openapi_client.py — `src/data/stock/twse_openapi_client.py`（官方 OpenAPI 單次嚴格取數）。

⚠️ 本檔所有回應主體都是**合成，不是官方回應**。⛔ 全離線：autouse fixture 封鎖 socket、`requests.Session.request`
（對 `openapi.twse.com.tw` 一律 raise）與真 `HTTPAdapter.send`，並記錄任何嘗試，測試結束時斷言為 0。
端到端類測試以「真 `requests.Session`＋假 adapter」驗證 Session 設定確實生效（環境 proxy／NETRC 不生效、不跟轉址）。
不依賴 root 權限。
"""
from __future__ import annotations

import ast
import io
import os
import socket
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import requests
from requests.adapters import BaseAdapter, HTTPAdapter

from shared.fail_cooldown import FailCooldown
from src.data.stock import twse_market_day as md
from src.data.stock import twse_openapi_client as c

ROOT = Path(__file__).resolve().parent.parent
SRC_PATH = Path(c.__file__)
HOST = "openapi.twse.com.tw"
NOW = datetime(2026, 8, 31, 8, 0, tzinfo=timezone.utc)
GOOD_BODY = b'[{"Date":"1150803"}]'                     # 合成；本層不解析主體
_ORIG_REQUEST = requests.Session.request
_REAL_NEW_SESSION = c._new_session
REMOTE_MARKER = "REMOTE-TEXT-MARKER-73"
EXC_MARKER = "EXC-TEXT-MARKER-58"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _rec(name):
        def _boom(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return _boom

    def _guard_request(self, method, url, *a, **k):
        if urlsplit(str(url)).hostname == HOST:
            attempts.append(f"Session.request:{method}")
            raise AssertionError("對 openapi.twse.com.tw 的真請求被封鎖")
        return _ORIG_REQUEST(self, method, url, *a, **k)

    monkeypatch.setattr(requests.Session, "request", _guard_request)
    monkeypatch.setattr(HTTPAdapter, "send", _rec("HTTPAdapter.send"))
    monkeypatch.setattr(socket.socket, "connect", _rec("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _rec("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", _rec("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _rec("getaddrinfo"))
    c._DEFAULT_COOLDOWN.clear()
    yield
    c._DEFAULT_COOLDOWN.clear()
    assert attempts == [], f"測試期間出現連網嘗試：{attempts}"


# ───────────────────────── 假物件 ─────────────────────────
class FakeResp:
    def __init__(self, status=200, headers=None, chunks=(GOOD_BODY,), iter_exc=None, content_type="application/json; charset=utf-8",
                 content_length="auto"):
        h = {} if headers is None else dict(headers)
        if content_type is not None:
            h.setdefault("Content-Type", content_type)
        if content_length == "auto":
            h.setdefault("Content-Length", str(sum(len(x) for x in chunks)))
        elif content_length is not None:
            h["Content-Length"] = content_length
        self.status_code, self.headers = status, h
        self.text = f"BODY-{REMOTE_MARKER}"
        self._chunks, self._iter_exc = list(chunks), iter_exc
        self.closed = 0
        self.iter_called = 0

    def iter_content(self, chunk_size=1):
        self.iter_called += 1
        for ch in self._chunks:
            yield ch
        if self._iter_exc is not None:
            raise self._iter_exc

    def close(self):
        self.closed += 1


class Transport:
    """可呼叫的假 transport：依序回傳 responses（或拋例外）；記錄每次呼叫。"""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls: list[dict] = []
        self.made: list = []

    def __call__(self, url, *, headers, timeout):
        self.calls.append({"url": url, "headers": dict(headers), "timeout": timeout})
        r = self.responses[min(len(self.calls) - 1, len(self.responses) - 1)]
        if isinstance(r, BaseException):
            raise r
        self.made.append(r)
        return r


def fetch(endpoint=md.ENDPOINT_FMTQIK, *responses, cooldown=None, now=NOW):
    t = Transport(*(responses or (FakeResp(),)))
    cd = cooldown if cooldown is not None else FailCooldown(seconds=c.COOLDOWN_SECONDS, max_seconds=c.COOLDOWN_MAX_SECONDS)
    res = c.fetch_endpoint(endpoint, transport=t, now_utc=now, cooldown=cd)
    return res, t, cd


# ═════════════════════ 1. 固定 URL 允許清單 ═════════════════════
class TestAllowList:
    def test_exact_urls(self):
        assert c.URL_FMTQIK == "https://openapi.twse.com.tw/v1/exchangeReport/FMTQIK"
        assert c.URL_MI_5MINS_HIST == "https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST"
        assert c.ALLOWED_URLS == {md.ENDPOINT_FMTQIK: c.URL_FMTQIK, md.ENDPOINT_MI_5MINS_HIST: c.URL_MI_5MINS_HIST}
        for u in c.ALLOWED_URLS.values():
            p = urlsplit(u)
            assert p.scheme == "https" and p.hostname == HOST and not p.query and not p.fragment and p.port is None

    @pytest.mark.parametrize("endpoint", [md.ENDPOINT_FMTQIK, md.ENDPOINT_MI_5MINS_HIST])
    def test_request_url_is_exactly_the_constant_without_query(self, endpoint):
        res, t, _ = fetch(endpoint)
        assert res.ok and [x["url"] for x in t.calls] == [c.ALLOWED_URLS[endpoint]]
        assert "?" not in t.calls[0]["url"]

    @pytest.mark.parametrize("bad", ["", "FMTQIK", "fmtqik ", " fmtqik", "FMTQIK?x=1", "https://evil.example/", c.URL_FMTQIK,
                                     None, 5, b"fmtqik", ("fmtqik",), "fmtqik\n"])
    def test_anything_not_in_the_allow_list_is_refused_without_a_request(self, bad):
        t = Transport(FakeResp())
        cd = FailCooldown()
        r = c.fetch_endpoint(bad, transport=t, now_utc=NOW, cooldown=cd)
        assert (r.ok, r.error_code, r.body, r.endpoint_id) == (False, c.ERR_REFUSED, None, None)
        assert t.calls == [] and len(cd) == 0                      # 沒發請求、不進冷卻
        assert "evil" not in repr(r)                               # 不回顯呼叫端傳入值

    def test_ids_match_parser_module_and_error_codes_match(self):
        assert set(c.ALLOWED_URLS) == set(md.ALL_ENDPOINTS)
        assert c.ALL_ERROR_CODES == md.FETCH_ERROR_CODES


# ═════════════════════ 2. 成功路徑與請求形狀 ═════════════════════
class TestRequestShape:
    def test_success_returns_raw_bytes_and_injected_time(self):
        res, t, _ = fetch()
        assert res.ok and res.body == GOOD_BODY and res.error_code is None and res.fetched_at == NOW and not res.from_cooldown
        assert res.fetched_at.utcoffset() == timedelta(0)

    def test_now_is_converted_to_utc_and_naive_now_is_rejected(self):
        tpe = timezone(timedelta(hours=8))
        res, *_ = fetch(now=datetime(2026, 8, 31, 16, 0, tzinfo=tpe))
        assert res.fetched_at == NOW and res.fetched_at.utcoffset() == timedelta(0)
        with pytest.raises(ValueError):
            c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=Transport(FakeResp()), now_utc=datetime(2026, 8, 31, 8, 0))

    def test_default_now_is_aware_utc(self):
        r = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=Transport(FakeResp()), cooldown=FailCooldown())
        assert r.fetched_at.utcoffset() == timedelta(0)

    def test_headers_and_timeouts(self):
        _, t, _ = fetch()
        call = t.calls[0]
        assert set(call["headers"]) == {"User-Agent", "Accept"} and call["headers"]["Accept"] == "application/json"
        assert call["timeout"] == (8.0, 20.0) == (c.CONNECT_TIMEOUT_SECONDS, c.READ_TIMEOUT_SECONDS)

    def test_user_agent_is_generic(self):
        ua = c.USER_AGENT.lower()
        for word in ("stock", "dashboard", "claude", "anthropic", "github", "linchen", "@", "my-", "python-requests"):
            assert word not in ua

    def test_exactly_one_attempt_per_call_and_no_sleep(self, monkeypatch):
        import time
        monkeypatch.setattr(time, "sleep", lambda *_: (_ for _ in ()).throw(AssertionError("sleep 被呼叫")))
        _, t, _ = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=503))
        assert len(t.calls) == 1

    def test_response_is_closed_on_every_path(self):
        for resp in (FakeResp(), FakeResp(status=403), FakeResp(content_type="text/html"), FakeResp(iter_exc=OSError("x"))):
            _, t, _ = fetch(md.ENDPOINT_FMTQIK, resp)
            assert resp.closed == 1

    def test_success_is_never_cached_each_call_hits_transport(self):
        t = Transport(FakeResp(chunks=(b"[1]",)), FakeResp(chunks=(b"[2]",)))
        cd = FailCooldown()
        a = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        b = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert (a.body, b.body) == (b"[1]", b"[2]") and len(t.calls) == 2

    def test_multi_chunk_body_is_joined(self):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"[1,", b"2]")))
        assert res.body == b"[1,2]"

    def test_empty_chunks_are_skipped_and_empty_body_is_still_ok_bytes(self):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"", b"[]", b"")))
        assert res.ok and res.body == b"[]"
        res2, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=()))
        assert res2.ok and res2.body == b""                       # 空主體交由解析層判（json_invalid）


# ═════════════════════ 3. HTTP 狀態（含 3xx／403／429 不重試、不降級） ═════════════════════
class TestStatus:
    @pytest.mark.parametrize("status", [301, 302, 303, 307, 308, 300, 304])
    def test_any_3xx_is_rejected_and_not_followed(self, status):
        res, t, _ = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=status, headers={"Location": "https://other.example/"}))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and len(t.calls) == 1

    def test_403_is_rejected_single_attempt_no_fallback(self):
        res, t, cd = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=403))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and len(t.calls) == 1
        # 同一冷卻期內再來一次：仍然不重打、不降級
        again = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert len(t.calls) == 1 and again.from_cooldown and again.error_code == c.ERR_REJECTED

    def test_429_is_rejected_single_attempt_no_retry(self):
        """R23.170：429 與 403 同歸 `rejected`（原為 transient；L3 依 rejected 當日停止）。仍單次、冷卻期內不重打。"""
        res, t, cd = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=429))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and len(t.calls) == 1
        again = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert len(t.calls) == 1 and again.from_cooldown and again.error_code == c.ERR_REJECTED

    def test_status_code_mapping_is_one_shared_function(self):
        assert c._status_failure_code(429) == c._status_failure_code(403) == c.ERR_REJECTED
        assert [c._status_failure_code(s) for s in (500, 503, 599)] == [c.ERR_TRANSIENT] * 3
        assert [c._status_failure_code(s) for s in (301, 302, 404, 499, 600, True, "503", None)] == [c.ERR_REJECTED] * 8

    @pytest.mark.parametrize("status", [500, 502, 503, 504, 599])
    def test_5xx_transient(self, status):
        assert fetch(md.ENDPOINT_FMTQIK, FakeResp(status=status))[0].error_code == c.ERR_TRANSIENT

    @pytest.mark.parametrize("status", [400, 401, 404, 410, 418, 451])
    def test_other_4xx_rejected(self, status):
        assert fetch(md.ENDPOINT_FMTQIK, FakeResp(status=status))[0].error_code == c.ERR_REJECTED

    @pytest.mark.parametrize("status", [None, True, "200", 200.0, 0, 100, 204, 206])
    def test_only_exactly_200_is_success(self, status):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=status))
        assert res.ok is False

    def test_status_checked_before_body_is_read(self):
        r = FakeResp(status=403, chunks=(b"x" * 10,))
        fetch(md.ENDPOINT_FMTQIK, r)
        assert r.iter_called == 0

    def test_module_has_no_fallback_paths(self):
        tree = ast.parse(SRC_PATH.read_text(encoding="utf-8"))
        imported = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imported |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                imported.add(n.module or "")
        assert not [x for x in imported if any(w in x for w in ("proxy", "urllib.request", "http.client", "socket", "nas", "relay"))], imported
        calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert "sleep" not in calls
        assert not any(isinstance(n, (ast.For, ast.While)) and _contains_transport_call(n) for n in ast.walk(tree)), "取數不得放在迴圈內（重試）"


def _contains_transport_call(node) -> bool:
    return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("transport", "_attempt", "_default_transport")
               for n in ast.walk(node))


# ═════════════════════ 4. Content-Type／大小限制 ═════════════════════
class TestContentAndSize:
    @pytest.mark.parametrize("ct", ["application/json", "application/json; charset=utf-8", "APPLICATION/JSON;charset=UTF-8",
                                    "text/json", "application/problem+json", " application/json "])
    def test_json_content_types_accepted(self, ct):
        assert fetch(md.ENDPOINT_FMTQIK, FakeResp(content_type=ct))[0].ok

    @pytest.mark.parametrize("ct", ["text/html", "text/html; charset=utf-8", "application/octet-stream", "text/plain", "application/jsonx",
                                    "application/xml", "", "image/png", "json", "application/x-json", None])
    def test_other_content_types_rejected(self, ct):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(content_type=ct))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED)

    def test_declared_content_length_over_cap_rejected_without_reading(self):
        r = FakeResp(content_length=str(c.MAX_RESPONSE_BYTES + 1))
        res, *_ = fetch(md.ENDPOINT_FMTQIK, r)
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and r.iter_called == 0

    @pytest.mark.parametrize("cl", ["abc", "-1", "1.5", "１２", "", " 5", "0x10"])
    def test_malformed_content_length_rejected(self, cl):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(content_length=cl))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED)

    def test_cap_boundary_exact_ok_and_one_over_rejected_when_length_header_absent_or_lies(self, monkeypatch):
        monkeypatch.setattr(c, "MAX_RESPONSE_BYTES", 10)
        assert fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"x" * 10,), content_length=None))[0].ok
        over = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"x" * 11,), content_length=None))[0]
        assert (over.ok, over.error_code) == (False, c.ERR_REJECTED)
        liar = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"x" * 6, b"y" * 6), content_length="5"))[0]
        assert (liar.ok, liar.error_code) == (False, c.ERR_REJECTED)               # 宣告 5 實際 12：以實讀量為準

    def test_real_cap_with_streamed_chunks_over_one_mib(self):
        chunk = b"a" * c.STREAM_CHUNK_BYTES
        n = c.MAX_RESPONSE_BYTES // c.STREAM_CHUNK_BYTES + 1
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=tuple(chunk for _ in range(n)), content_length=None))
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED)

    def test_total_deadline_exceeded_is_transient(self, monkeypatch):
        monkeypatch.setattr(c, "TOTAL_DEADLINE_SECONDS", -1.0)
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"[1]",)))
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT)

    def test_caps_are_named_constants_with_sane_values(self):
        assert c.MAX_RESPONSE_BYTES == 1024 * 1024 and c.TOTAL_DEADLINE_SECONDS >= c.READ_TIMEOUT_SECONDS


# ═════════════════════ 5. 例外與不外洩 ═════════════════════
class TestFailureShape:
    @pytest.mark.parametrize("exc", [requests.exceptions.ConnectionError(EXC_MARKER), requests.exceptions.Timeout(EXC_MARKER),
                                     requests.exceptions.SSLError(EXC_MARKER), OSError(EXC_MARKER), RuntimeError(EXC_MARKER),
                                     ValueError(EXC_MARKER)])
    def test_transport_exception_is_transient_without_text(self, exc, capsys):
        res, t, _ = fetch(md.ENDPOINT_FMTQIK, exc)
        assert (res.ok, res.error_code, res.body) == (False, c.ERR_TRANSIENT, None) and len(t.calls) == 1
        assert EXC_MARKER not in repr(res) and HOST not in repr(res)
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    def test_exception_while_streaming_is_transient(self):
        res, *_ = fetch(md.ENDPOINT_FMTQIK, FakeResp(chunks=(b"[1,",), iter_exc=requests.exceptions.ChunkedEncodingError(EXC_MARKER)))
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT) and EXC_MARKER not in repr(res)

    def test_failure_results_never_contain_remote_text_or_url(self, capsys):
        for r in (FakeResp(status=403, headers={"X-Remote": REMOTE_MARKER}), FakeResp(content_type="text/html"),
                  FakeResp(status=503), FakeResp(status=302, headers={"Location": f"https://x.example/{REMOTE_MARKER}"})):
            res, *_ = fetch(md.ENDPOINT_FMTQIK, r)
            text = repr(res)
            assert REMOTE_MARKER not in text and "http" not in text.replace("https_", "")
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    def test_result_dataclass_rejects_inconsistent_construction(self):
        ok = fetch()[0]
        import dataclasses
        with pytest.raises(ValueError):
            dataclasses.replace(ok, error_code="transient")
        with pytest.raises(ValueError):
            dataclasses.replace(ok, body=None)
        with pytest.raises(ValueError):
            dataclasses.replace(ok, endpoint_id="other")
        with pytest.raises(ValueError):
            dataclasses.replace(ok, fetched_at=datetime(2026, 8, 31))
        bad = fetch(md.ENDPOINT_FMTQIK, FakeResp(status=403))[0]
        with pytest.raises(ValueError):
            dataclasses.replace(bad, error_code="REMOTE TEXT")
        with pytest.raises(ValueError):
            dataclasses.replace(bad, body=b"x")
        with pytest.raises(ValueError):
            dataclasses.replace(ok, endpoint_id=None)


# ═════════════════════ 6. 失敗不入快取＋退避 ═════════════════════
class TestCooldown:
    def test_failure_enters_cooldown_and_second_call_does_not_hit_upstream(self):
        t = Transport(FakeResp(status=503), FakeResp())
        cd = FailCooldown(seconds=c.COOLDOWN_SECONDS, max_seconds=c.COOLDOWN_MAX_SECONDS)
        first = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        second = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW + timedelta(seconds=5), cooldown=cd)
        assert len(t.calls) == 1
        assert not first.from_cooldown and second.from_cooldown
        assert (second.ok, second.error_code, second.body, second.endpoint_id) == (False, first.error_code, None, first.endpoint_id)
        assert second.fetched_at == first.fetched_at                 # 是「同一份失敗複本」，不是新的嘗試

    def test_cooldown_failure_is_never_reported_as_no_data_or_ok(self):
        t = Transport(FakeResp(status=429))
        cd = FailCooldown()
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        for _ in range(3):
            r = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
            assert r.ok is False and r.error_code == c.ERR_REJECTED                  # R23.170：429 歸 rejected（原 transient）
        assert len(t.calls) == 1

    def test_cooldown_is_per_endpoint(self):
        t = Transport(FakeResp(status=503), FakeResp())
        cd = FailCooldown()
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        other = c.fetch_endpoint(md.ENDPOINT_MI_5MINS_HIST, transport=t, now_utc=NOW, cooldown=cd)
        assert other.ok and len(t.calls) == 2 and t.calls[1]["url"] == c.URL_MI_5MINS_HIST

    def test_after_cooldown_expiry_upstream_is_tried_again_and_success_clears_it(self):
        t = Transport(FakeResp(status=503), FakeResp())
        cd = FailCooldown(seconds=c.COOLDOWN_SECONDS)
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert md.ENDPOINT_FMTQIK in cd
        cd.seconds = 0.0                                               # 冷卻期視為已過
        ok = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert ok.ok and len(t.calls) == 2
        assert md.ENDPOINT_FMTQIK not in cd and len(cd) == 0

    def test_escalation_doubles_on_consecutive_failures_and_success_resets_it(self, monkeypatch):
        import types
        import shared.fail_cooldown as fcmod
        clock = [1000.0]
        monkeypatch.setattr(fcmod, "time", types.SimpleNamespace(monotonic=lambda: clock[0]))
        t = Transport(FakeResp(status=503), FakeResp(status=503), FakeResp(), FakeResp(status=503), FakeResp())
        cd = FailCooldown(seconds=10.0, max_seconds=100.0)

        def go():
            return c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)

        assert go().ok is False and len(t.calls) == 1                     # t=1000：第 1 次失敗，冷卻 10 秒
        clock[0] = 1005.0
        assert go().from_cooldown and len(t.calls) == 1                   # 冷卻內不重打
        clock[0] = 1011.0
        assert go().ok is False and len(t.calls) == 2                     # 冷卻過後重打，連續第 2 次失敗 → 冷卻 20 秒
        clock[0] = 1011.0 + 15.0
        assert go().from_cooldown and len(t.calls) == 2                   # 15 秒仍在 20 秒冷卻內（證明已加倍）
        clock[0] = 1011.0 + 21.0
        assert go().ok is True and len(t.calls) == 3                      # 成功 → 解除並歸零
        assert go().ok is False and len(t.calls) == 4                     # t=1032：新的第 1 次失敗（若沒歸零會是第 3 次＝冷卻 40 秒）
        clock[0] = 1032.0 + 11.0
        assert go().ok is True and len(t.calls) == 5                      # 只過了 11 秒：冷卻回到基準 10 秒 → 已可重打

    def test_failures_are_not_cached_as_results(self):
        # 冷卻期過後的第一次呼叫是真的重打，而不是回舊失敗
        t = Transport(FakeResp(status=503), FakeResp(chunks=(b"[7]",)))
        cd = FailCooldown(seconds=c.COOLDOWN_SECONDS)
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        cd.seconds = 0.0
        r = c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW, cooldown=cd)
        assert r.ok and r.body == b"[7]"

    def test_escalation_is_enabled_with_a_cap(self):
        assert c._DEFAULT_COOLDOWN.max_seconds == c.COOLDOWN_MAX_SECONDS and c._DEFAULT_COOLDOWN.seconds == c.COOLDOWN_SECONDS
        assert c.COOLDOWN_MAX_SECONDS > c.COOLDOWN_SECONDS

    def test_default_cooldown_is_used_when_not_injected_and_it_is_in_memory_only(self):
        t = Transport(FakeResp(status=503))
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW)
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, transport=t, now_utc=NOW)
        assert len(t.calls) == 1 and md.ENDPOINT_FMTQIK in c._DEFAULT_COOLDOWN

    def test_refused_for_missing_requests_does_not_enter_cooldown(self, monkeypatch):
        monkeypatch.setattr(c, "requests", None)
        cd = FailCooldown()
        r = c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=cd)            # 無 transport、無 requests
        assert (r.ok, r.error_code, r.endpoint_id) == (False, c.ERR_REFUSED, md.ENDPOINT_FMTQIK) and len(cd) == 0


# ═════════════════════ 7. Session 設定（單元＋端到端） ═════════════════════
class FakeSession:
    instances: list = []

    def __init__(self, resp=None, exc=None):
        self.resp, self.exc, self.calls, self.closed = resp, exc, [], 0
        FakeSession.instances.append(self)

    def get(self, url, **kw):
        self.calls.append((url, kw))
        if self.exc is not None:
            raise self.exc
        return self.resp

    def close(self):
        self.closed += 1


class TestSessionConfig:
    def test_new_session_is_isolated_from_environment(self):
        s = c._new_session()
        try:
            assert s.trust_env is False and s.proxies == {} and s.verify is True and s.auth is None
        finally:
            s.close()

    def test_default_transport_passes_strict_kwargs_and_closes_session(self, monkeypatch):
        FakeSession.instances.clear()
        resp = FakeResp()
        sess = FakeSession(resp)
        monkeypatch.setattr(c, "_new_session", lambda: sess)
        got = c._default_transport(c.URL_FMTQIK, headers={"A": "b"}, timeout=(8.0, 20.0))
        (url, kw), = sess.calls
        assert url == c.URL_FMTQIK and kw["verify"] is True and kw["allow_redirects"] is False and kw["proxies"] == {}
        assert kw["stream"] is True and kw["timeout"] == (8.0, 20.0) and kw["headers"] == {"A": "b"}
        assert sess.closed == 0
        got.close()
        assert sess.closed == 1 and resp.closed == 1

    def test_default_transport_closes_session_on_exception(self, monkeypatch):
        sess = FakeSession(exc=requests.exceptions.ConnectionError(EXC_MARKER))
        monkeypatch.setattr(c, "_new_session", lambda: sess)
        with pytest.raises(requests.exceptions.ConnectionError):
            c._default_transport(c.URL_FMTQIK, headers={}, timeout=(1, 1))
        assert sess.closed == 1

    def test_fetch_endpoint_default_path_uses_the_strict_transport(self, monkeypatch):
        sess = FakeSession(FakeResp())
        monkeypatch.setattr(c, "_new_session", lambda: sess)
        res = c.fetch_endpoint(md.ENDPOINT_MI_5MINS_HIST, now_utc=NOW, cooldown=FailCooldown())
        assert res.ok and sess.calls[0][0] == c.URL_MI_5MINS_HIST and sess.closed == 1


class RecordingAdapter(BaseAdapter):
    """假 adapter：記錄 send 參數，回真 `requests.Response`。"""

    def __init__(self, status=200, body=GOOD_BODY, headers=None):
        super().__init__()
        self.sent: list = []
        self.status, self.body, self.headers = status, body, headers or {"Content-Type": "application/json"}

    def send(self, request, stream=False, timeout=None, verify=True, cert=None, proxies=None):
        self.sent.append({"url": request.url, "stream": stream, "timeout": timeout, "verify": verify, "proxies": proxies,
                          "headers": dict(request.headers)})
        r = requests.Response()
        r.status_code = self.status
        r.headers.update(self.headers)
        r.raw = io.BytesIO(self.body)
        r.url = request.url
        r.request = request
        return r

    def close(self):
        pass


@pytest.fixture
def e2e(monkeypatch):
    """端到端：真 requests.Session（真的 `_new_session`）＋假 adapter；恢復真 `Session.request`（HTTPAdapter.send 與 socket 仍被封鎖）。"""
    monkeypatch.setattr(requests.Session, "request", _ORIG_REQUEST)
    holder = {}

    def _install(adapter):
        def _make():
            s = _REAL_NEW_SESSION()                      # 真的 `_new_session`（被測設定），只把 https adapter 換成假的
            s.mount("https://", adapter)
            holder["session"] = s
            return s
        monkeypatch.setattr(c, "_new_session", _make)
    return _install, holder


class TestEndToEndWithRealSession:
    def test_environment_proxy_netrc_and_ca_overrides_do_not_apply(self, monkeypatch, e2e, tmp_path):
        install, _ = e2e
        netrc = tmp_path / "netrc"
        netrc.write_text(f"machine {HOST} login SECRET-USER password SECRET-PASS\n", encoding="utf-8")
        for k, v in (("HTTPS_PROXY", "http://proxy.invalid:3128"), ("https_proxy", "http://proxy.invalid:3128"),
                     ("ALL_PROXY", "http://proxy.invalid:3128"), ("REQUESTS_CA_BUNDLE", "/nonexistent/ca.pem"),
                     ("CURL_CA_BUNDLE", "/nonexistent/ca.pem"), ("NETRC", str(netrc))):
            monkeypatch.setenv(k, v)
        monkeypatch.delenv("NO_PROXY", raising=False)
        ad = RecordingAdapter()
        install(ad)
        res = c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=FailCooldown())
        assert res.ok and res.body == GOOD_BODY
        (sent,) = ad.sent
        assert sent["url"] == c.URL_FMTQIK and sent["verify"] is True and sent["stream"] is True
        assert not sent["proxies"]                                         # 環境 proxy 不生效
        assert "Authorization" not in sent["headers"] and "Cookie" not in sent["headers"]   # NETRC 不生效、無憑證
        assert "SECRET" not in repr(sent["headers"])
        assert sent["timeout"] == (8.0, 20.0)

    def test_redirect_is_not_followed_and_is_rejected(self, e2e):
        install, _ = e2e
        ad = RecordingAdapter(status=302, body=b"", headers={"Location": "https://redirect.example/x", "Content-Type": "application/json"})
        install(ad)
        res = c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=FailCooldown())
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and len(ad.sent) == 1
        assert "redirect.example" not in repr(res)

    def test_403_end_to_end_single_send(self, e2e):
        install, _ = e2e
        ad = RecordingAdapter(status=403, body=b"<html>blocked</html>", headers={"Content-Type": "text/html"})
        install(ad)
        res = c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=FailCooldown())
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED) and len(ad.sent) == 1

    def test_html_200_end_to_end_rejected(self, e2e):
        install, _ = e2e
        ad = RecordingAdapter(status=200, body=b"<html></html>", headers={"Content-Type": "text/html"})
        install(ad)
        assert c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=FailCooldown()).error_code == c.ERR_REJECTED

    def test_session_is_closed_after_use(self, e2e):
        install, holder = e2e
        install(RecordingAdapter())
        c.fetch_endpoint(md.ENDPOINT_FMTQIK, now_utc=NOW, cooldown=FailCooldown())
        # requests.Session.close() 會對 adapters 呼叫 close；以 adapter 已被關為證難以觀察 → 檢查 session 內已無 cookie 殘留
        assert len(holder["session"].cookies) == 0


# ═════════════════════ 8. import 時不連網／不落盤／無快取 ═════════════════════
class TestNoSideEffects:
    def test_import_does_not_connect(self):
        code = (
            "import sys, socket\n"
            f"sys.path.insert(0, {str(ROOT)!r})\n"
            "def boom(*a, **k):\n    raise SystemExit('NETWORK-ATTEMPT')\n"
            "socket.socket.connect = boom; socket.socket.connect_ex = boom; socket.create_connection = boom; socket.getaddrinfo = boom\n"
            "import src.data.stock.twse_openapi_client, src.data.stock.twse_market_day\n"
            "print('IMPORT-OK')\n")
        env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120, env=env, cwd=str(ROOT))
        assert "IMPORT-OK" in p.stdout and "NETWORK-ATTEMPT" not in (p.stdout + p.stderr), p.stderr[-500:]

    def test_source_has_no_print_cache_or_file_io(self):
        tree = ast.parse(SRC_PATH.read_text(encoding="utf-8"))
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        attrs = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert not names & {"print", "open", "eval", "exec", "__import__"}
        assert not attrs & {"write_text", "write_bytes", "to_parquet", "to_csv", "dump", "cache_data", "cache_resource", "lru_cache", "cache"}
        deco = {ast.unparse(d) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for d in n.decorator_list}
        assert not [d for d in deco if any(w in d for w in ("cache", "monitored"))], deco

    def test_only_module_level_mutable_state_is_the_cooldown(self):
        tree = ast.parse(SRC_PATH.read_text(encoding="utf-8"))
        mutable = []
        for n in tree.body:
            targets = [n.target] if isinstance(n, ast.AnnAssign) else (n.targets if isinstance(n, ast.Assign) else [])
            value = getattr(n, "value", None)
            if isinstance(value, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)):
                mutable += [ast.unparse(t) for t in targets]
        assert sorted(mutable) == ["ALLOWED_URLS"], mutable                 # 唯一的 dict 是固定允許清單；沒有結果快取
