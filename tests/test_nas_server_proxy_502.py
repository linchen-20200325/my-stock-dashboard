"""tests/test_nas_server_proxy_502.py — A-6 補強（移植自 #1237 c406fb5f／A-SEC-1110 (b)）：`/proxy` 的 502 對外回應改固定脫敏文案。

只移植 (b)：例外文字／內網 IP／URL 不再回給呼叫端（server 本機 log 仍 scrub 後保留診斷）；(a) 未設 key fail-closed **不在本批**（部署前置 NV，本人 Gate，留 #1237）。
以記錄型 stub 的 fastapi／pydantic 載入原始碼（CI 未裝 fastapi，不 importorskip）；零真實網路。
TestClient 整合版（#1237 tests/test_nas_server_auth_testclient.py::TestProxy502Body）本批未移植：本環境未裝 fastapi／httpx，無法驗證＝NV。
"""
from __future__ import annotations

import pathlib
import types

import pytest
import requests

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_NAS = _ROOT / "src" / "data" / "proxy" / "nas_server.py"

_FIXED_502 = "中繼失敗"


class _HTTPException(Exception):
    """記錄型 stub:保留 status_code / detail(test_batch_z40 的 stub 會吞掉它們)。"""

    def __init__(self, status_code=500, detail=None):
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


class _Response:
    def __init__(self, content=b"", status_code=200, media_type=None):
        self.content = content
        self.status_code = status_code
        self.media_type = media_type


def _load(mp, *, env_key=None):
    """以 stub fastapi/pydantic 載入 nas_server 原始碼(獨立模組物件,不動 sys.modules 既有項目)。"""
    import sys

    fa = types.ModuleType("fastapi")

    class _App:
        def __init__(self, *a, **k):
            pass

        def __getattr__(self, _n):
            return lambda *a, **k: (lambda f: f)

    fa.FastAPI = _App
    fa.HTTPException = _HTTPException
    fa.Depends = lambda *a, **k: None
    fa.Header = lambda *a, **k: None
    far = types.ModuleType("fastapi.responses")
    far.Response = _Response
    pd_ = types.ModuleType("pydantic")
    pd_.BaseModel = object
    mp.setitem(sys.modules, "fastapi", fa)
    mp.setitem(sys.modules, "fastapi.responses", far)
    mp.setitem(sys.modules, "pydantic", pd_)
    if env_key is None:
        mp.delenv("NAS_API_KEY", raising=False)
    else:
        mp.setenv("NAS_API_KEY", env_key)
    m = types.ModuleType("_a_sec_1110_nas")
    m.__file__ = str(_NAS)
    exec(compile(_NAS.read_text(encoding="utf-8"), str(_NAS), "exec"), m.__dict__)
    return m


@pytest.fixture
def nas(monkeypatch):
    return _load(monkeypatch)


class _Up:
    """假上游 response(requests.Response 的最小替身)。"""

    def __init__(self, content=b"ok", status_code=200, headers=None, redirect_to=None):
        self.content = content
        self.status_code = status_code
        self.headers = dict(headers or {"Content-Type": "text/plain"})
        if redirect_to:
            self.headers["Location"] = redirect_to
        self.is_redirect = bool(redirect_to)


def _fake_requests(get):
    return types.SimpleNamespace(get=get, compat=requests.compat)


_SECRET_URL = "https://internal-host.example.invalid:8443/secret/path/etc/passwd?token=SUPERSECRET-123&k=v"
_EXC_TEXT = ("HTTPConnectionPool(host='10.1.2.3', port=8080): Max retries exceeded with url: "
             "/secret/path?token=SUPERSECRET-123 (Caused by /home/nas/.ssh/id_rsa)")


def _assert_sanitised(exc: _HTTPException, *extra_leaks):
    assert exc.status_code == 502
    assert exc.detail == _FIXED_502
    text = f"{exc.detail}|{exc}"
    for leak in ("SUPERSECRET", "internal-host", "10.1.2.3", "/secret/path", "/home/nas", "id_rsa",
                 "8443", "HTTPConnectionPool", "Max retries", "Traceback", ".py", *extra_leaks):
        assert leak not in text, f"502 回應外洩 {leak!r}: {text}"


class TestProxy502Sanitised:
    def test_upstream_exception_text_not_leaked(self, nas, monkeypatch):
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)

        def boom(*a, **k):
            raise requests.ConnectionError(_EXC_TEXT)

        monkeypatch.setattr(nas, "requests", _fake_requests(boom))
        with pytest.raises(_HTTPException) as ei:
            nas.proxy_relay(_SECRET_URL)
        _assert_sanitised(ei.value)

    @pytest.mark.parametrize("exc", [requests.Timeout(_EXC_TEXT), ValueError(_EXC_TEXT), RuntimeError(_SECRET_URL),
                                     OSError(_EXC_TEXT), KeyError(_SECRET_URL)])
    def test_any_exception_type_is_sanitised(self, nas, monkeypatch, exc):
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)

        def boom(*a, **k):
            raise exc

        monkeypatch.setattr(nas, "requests", _fake_requests(boom))
        with pytest.raises(_HTTPException) as ei:
            nas.proxy_relay(_SECRET_URL)
        _assert_sanitised(ei.value)

    @pytest.mark.parametrize("bad_url, leak", [
        ("http://127.0.0.1:9999/admin?token=SUPERSECRET-123", "127.0.0.1"),
        ("http://169.254.169.254/latest/meta-data", "169.254"),
        ("http://10.0.0.5/x", "10.0.0.5"),
        ("ftp://internal-host.example.invalid/secret/path", "ftp"),
        ("file:///etc/passwd", "file"),
    ])
    def test_ssrf_block_reason_not_leaked(self, nas, monkeypatch, bad_url, leak):
        """_assert_public_url 的 400/403(含內網 IP / scheme 原文)被外層 except 轉成 502 ⇒ 也須脫敏。"""
        def no_net(*a, **k):  # pragma: no cover - 被呼叫即代表 SSRF 防護失效
            raise AssertionError("SSRF 目標不應被抓取")

        monkeypatch.setattr(nas, "requests", _fake_requests(no_net))
        with pytest.raises(_HTTPException) as ei:
            nas.proxy_relay(bad_url)
        _assert_sanitised(ei.value, leak)

    def test_redirect_to_internal_is_blocked_and_sanitised(self, nas, monkeypatch):
        calls = []

        def get(url, **k):
            calls.append(url)
            return _Up(status_code=302, redirect_to="http://169.254.169.254/latest/meta-data")

        monkeypatch.setattr(nas, "requests", _fake_requests(get))
        with pytest.raises(_HTTPException) as ei:
            nas.proxy_relay("http://93.184.216.34/start")     # IP 字面值 ⇒ 不觸發 DNS
        _assert_sanitised(ei.value, "169.254")
        assert calls == ["http://93.184.216.34/start"]        # 內網那一跳沒有被抓

    def test_server_log_still_records_detail(self, nas, monkeypatch, capsys):
        """脫敏只針對對外回應;server 本機 log 仍保留診斷資訊(行為未改)。"""
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)

        def boom(*a, **k):
            raise requests.ConnectionError("diag-detail-xyz")

        monkeypatch.setattr(nas, "requests", _fake_requests(boom))
        with pytest.raises(_HTTPException):
            nas.proxy_relay("https://example.com/a")
        assert "diag-detail-xyz" in capsys.readouterr().out



class TestLegitimateCallsNotRegressed:
    def test_proxy_passthrough_status_body_content_type(self, nas, monkeypatch):
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)
        seen = {}

        def get(url, **k):
            seen["url"], seen["kw"] = url, k
            return _Up(content=b'{"a":1}', status_code=200, headers={"Content-Type": "application/json"})

        monkeypatch.setattr(nas, "requests", _fake_requests(get))
        r = nas.proxy_relay("https://www.twse.com.tw/x?y=1")
        assert (r.content, r.status_code, r.media_type) == (b'{"a":1}', 200, "application/json")
        assert seen["url"] == "https://www.twse.com.tw/x?y=1"
        assert seen["kw"]["allow_redirects"] is False and seen["kw"]["timeout"] == 20

    def test_upstream_error_status_is_passed_through_not_502(self, nas, monkeypatch):
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)
        monkeypatch.setattr(nas, "requests", _fake_requests(lambda url, **k: _Up(content=b"nf", status_code=404)))
        r = nas.proxy_relay("https://example.com/missing")
        assert r.status_code == 404 and r.content == b"nf"

    def test_public_redirect_chain_followed(self, nas, monkeypatch):
        monkeypatch.setattr(nas, "_assert_public_url", lambda u: None)
        hops = iter([_Up(status_code=301, redirect_to="/final"), _Up(content=b"done")])
        monkeypatch.setattr(nas, "requests", _fake_requests(lambda url, **k: next(hops)))
        r = nas.proxy_relay("https://example.com/start")
        assert r.status_code == 200 and r.content == b"done"
