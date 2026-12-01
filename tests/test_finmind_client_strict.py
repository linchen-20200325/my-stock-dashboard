"""tests/test_finmind_client_strict.py — `finmind_get(strict=True)` 嚴格模式（R23.135 授權 A 的 L1 安全差額）。

對應 src/data/core/finmind_client.py：`_finmind_get_strict`／`_strict_*`／`_new_strict_session`。
⛔ 全離線：假 Session／假 adapter 注入；autouse fixture 封鎖 socket 並**記錄任何連線嘗試**，測試結束時斷言為 0
（嘗試被 except 吞掉也會被抓到）。`FINMIND_TOKEN` 值一律是本檔自創的哨兵字串。

兩組證明：
1. 預設（strict=False）行為逐位元不變：goldens 是**改動前**的程式（git HEAD）在同一組情境下實際記錄的輸出。
2. 嚴格模式契約：固定 host、缺 token 不發請求、獨立 Session 設定被實際傳入（含以真 `requests.Session`＋假 adapter 的端到端：
   環境 proxy／NETRC／CA 覆寫／轉址都不生效）、狀態分類、失敗不 print／不回顯、單次嘗試、timeout 夾上限。
"""
from __future__ import annotations

import ast
import inspect
import socket
from pathlib import Path

import pandas as pd
import pytest
import requests
from requests.adapters import BaseAdapter

from src.data.core import finmind_client as fc

ROOT = Path(__file__).resolve().parent.parent
SRC_PATH = Path(fc.__file__)
GOOD_URL = "https://api.finmindtrade.com/api/v4/data"
TOKEN = "TOKEN-SENTINEL-4c1e9b7a"
REMOTE_MSG = "REMOTE-MSG-SENTINEL-77aa"
EXC_TEXT = "EXC-TEXT-SENTINEL-55bb"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _rec(name):
        def _boom(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return _boom
    monkeypatch.setattr(socket.socket, "connect", _rec("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _rec("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", _rec("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _rec("getaddrinfo"))
    yield
    assert attempts == [], f"測試期間出現 socket 連線嘗試：{attempts}"


# ───────────────────────── 假物件 ─────────────────────────

class FakeResp:
    def __init__(self, payload=None, status_code=200, json_exc=None):
        self._payload, self.status_code, self._json_exc = payload, status_code, json_exc
        self.text = f"BODY-{REMOTE_MSG}"

    def json(self):
        if self._json_exc is not None:
            raise self._json_exc
        return self._payload


class FakeSession:
    """假 Session：記錄 get 呼叫與 close。"""
    instances: list = []

    def __init__(self, resp=None, exc=None):
        self.resp, self.exc = resp, exc
        self.calls: list[dict] = []
        self.closed = 0
        FakeSession.instances.append(self)

    def get(self, url, **kw):
        self.calls.append(dict(url=url, **kw))
        if self.exc is not None:
            raise self.exc
        return self.resp

    def close(self):
        self.closed += 1


@pytest.fixture
def factory(monkeypatch):
    """安裝假 Session 工廠；回傳 (set_response, state)。state['made'] 是被建立的假 Session 清單。"""
    state = {"made": [], "resp": None, "exc": None}

    def _make():
        s = FakeSession(state["resp"], state["exc"])
        state["made"].append(s)
        return s
    monkeypatch.setattr(fc, "_new_strict_session", _make)
    return state


def ok_resp(rows=None):
    return FakeResp({"status": 200, "data": [{"a": 1}, {"a": 2}] if rows is None else rows})


def strict_get(**kw):
    kw.setdefault("token", TOKEN)
    failed = kw.pop("failed", [])
    df = fc.finmind_get("TaiwanStockPrice", data_id="0050", start_date="2026-01-01", end_date="2026-02-01",
                        strict=True, failed=failed, **kw)
    return df, failed


# ───────────────────────── 預設路徑逐位元不變（goldens＝改動前程式的實測輸出）─────────────────────────

class _R:
    def __init__(self, p, code=200):
        self.p, self.status_code = p, code

    def json(self):
        if isinstance(self.p, Exception):
            raise self.p
        return self.p


_GOLDEN = {
    '401': {'out': '[FinMind] DS HTTP=401 status=401 msg=bad token\n', 'failed': [], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    '402': {'out': '[FinMind] DS HTTP=402 status=402 msg=quota SECRET-MSG\n', 'failed': ['DS: HTTP=402 status=402'], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    'boom': {'out': '[FinMind] DS attempt 1 ❌ RuntimeError: boom SECRET-EXC\n', 'failed': ['DS: RuntimeError'], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    'boom_retry2': {'out': '[FinMind] DS attempt 1 ❌ RuntimeError: boom SECRET-EXC\n[FinMind] DS attempt 2 ❌ RuntimeError: boom SECRET-EXC\n', 'failed': ['DS: RuntimeError'], 'rows': 0, 'ncalls': 2, 'timeout': 7},
    'boom_retry3': {'out': '[FinMind] DS attempt 1 ❌ RuntimeError: boom SECRET-EXC\n[FinMind] DS attempt 2 ❌ RuntimeError: boom SECRET-EXC\n[FinMind] DS attempt 3 ❌ RuntimeError: boom SECRET-EXC\n', 'failed': ['DS: RuntimeError'], 'rows': 0, 'ncalls': 3, 'timeout': 20},
    'http500_json200': {'out': '[FinMind] DS ✅ 1 rows\n', 'failed': [], 'rows': 1, 'ncalls': 1, 'timeout': 20},
    'json_500': {'out': '[FinMind] DS HTTP=200 status=500 msg=x\n', 'failed': ['DS: HTTP=200 status=500'], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    'no_data_key': {'out': '[FinMind] DS ✅ 0 rows\n', 'failed': [], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    'nonjson': {'out': '[FinMind] DS attempt 1 ❌ ValueError: not json\n', 'failed': ['DS: ValueError'], 'rows': 0, 'ncalls': 1, 'timeout': 20},
    'ok': {'out': '[FinMind] DS ✅ 2 rows\n', 'failed': [], 'rows': 2, 'ncalls': 1, 'timeout': 20},
    'ok_empty': {'out': '[FinMind] DS ✅ 0 rows\n', 'failed': [], 'rows': 0, 'ncalls': 1, 'timeout': 20},
}
_GOLDEN_CALL = ("https://api.finmindtrade.com/api/v4/data",
                {"data_id": "2330", "dataset": "DS", "end_date": "2024-02-01", "start_date": "2024-01-01"},
                {"Accept": "application/json", "Authorization": "Bearer tok",
                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"})


def _plain_scenario(monkeypatch, capsys, kind, **kw):
    calls = []

    def get(url, params=None, headers=None, timeout=None):
        calls.append((url, dict(params), dict(headers), timeout))
        if kind == "ok":
            return _R({"status": 200, "data": [{"a": 1}, {"a": 2}]})
        if kind == "ok_empty":
            return _R({"status": 200, "data": []})
        if kind == "no_data_key":
            return _R({"status": 200})
        if kind == "402":
            return _R({"status": 402, "msg": "quota SECRET-MSG"}, 402)
        if kind == "401":
            return _R({"status": 401, "msg": "bad token"}, 401)
        if kind == "http500_json200":
            return _R({"status": 200, "data": [{"a": 1}]}, 500)
        if kind == "json_500":
            return _R({"status": 500, "msg": "x"}, 200)
        if kind == "nonjson":
            return _R(ValueError("not json"), 200)
        if kind == "boom":
            raise RuntimeError("boom SECRET-EXC")
        raise AssertionError(kind)
    monkeypatch.setattr(fc.requests, "get", get)
    monkeypatch.setattr(fc.time, "sleep", lambda *_: None)
    failed: list = []
    capsys.readouterr()
    df = fc.finmind_get("DS", data_id="2330", start_date="20240101", end_date="2024-02-01", token="tok",
                        failed=failed, **kw)
    out = capsys.readouterr().out
    return {"out": out, "failed": failed, "rows": len(df), "ncalls": len(calls),
            "timeout": calls[0][3] if calls else None}, calls


class TestDefaultPathUnchanged:
    @pytest.mark.parametrize("kind", ["ok", "ok_empty", "no_data_key", "402", "401", "http500_json200", "json_500",
                                      "nonjson", "boom"])
    def test_matches_pre_change_golden(self, monkeypatch, capsys, kind):
        got, calls = _plain_scenario(monkeypatch, capsys, kind)
        assert got == _GOLDEN[kind]
        assert calls[0][:3] == _GOLDEN_CALL

    @pytest.mark.parametrize("name,kw", [("boom_retry2", {"retries": 2, "timeout": 7}), ("boom_retry3", {"retries": 3})])
    def test_retry_paths_match_golden(self, monkeypatch, capsys, name, kw):
        got, _ = _plain_scenario(monkeypatch, capsys, "boom", **kw)
        assert got == _GOLDEN[name]

    def test_requests_missing_message_unchanged(self, monkeypatch, capsys):
        monkeypatch.setattr(fc, "requests", None)
        df = fc.finmind_get("DS")
        assert df.empty and capsys.readouterr().out == "[FinMind] requests 未安裝,回空 DataFrame\n"

    def test_default_never_touches_strict_machinery(self, monkeypatch, capsys):
        def _boom():
            raise AssertionError("strict 工廠不得在預設路徑被呼叫")
        monkeypatch.setattr(fc, "_new_strict_session", _boom)
        got, _ = _plain_scenario(monkeypatch, capsys, "ok")
        assert got == _GOLDEN["ok"]

    def test_strict_default_is_false_and_keyword_only(self):
        p = inspect.signature(fc.finmind_get).parameters["strict"]
        assert p.default is False and p.kind is inspect.Parameter.KEYWORD_ONLY

    def test_existing_caller_signature_still_accepted(self, monkeypatch):
        monkeypatch.setattr(fc.requests, "get", lambda *a, **k: _R({"status": 200, "data": []}))
        assert fc.finmind_get("X", data_id="1", start_date="2024-01-01", end_date=None, token="", timeout=5,
                              retries=2, failed=[]).empty


# ───────────────────────── 嚴格模式：送出前拒絕 ─────────────────────────

class TestRefusedBeforeSending:
    @pytest.mark.parametrize("url", [
        "http://api.finmindtrade.com/api/v4/data",              # 非 https
        "https://evil.example/api/v4/data",                     # 非官方 host
        "https://api.finmindtrade.com.evil.example/api/v4/data",  # host 前綴欺騙
        "https://evil.example/api.finmindtrade.com",
        "https://api.finmindtrade.com:8443/api/v4/data",        # 非預設 port
        "https://api.finmindtrade.com:443/api/v4/data",         # 顯式 port 也不是固定字串
        "https://user:pw@api.finmindtrade.com/api/v4/data",     # userinfo
        "https://API.FINMINDTRADE.COM/api/v4/data",             # 大小寫變體
        "//api.finmindtrade.com/api/v4/data", "api.finmindtrade.com/api/v4/data", "", None, 123, b"https://api.finmindtrade.com/x",
        # R23.136 黃③：整串全等——urlsplit 會把下列變體淨化／正規化後放行，全等比對必須一律拒絕
        " https://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data ",
        "\thttps://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data\n",
        "https://api.finmindtrade.com/api/v4/data\r\n", "ht\ntps://api.finmindtrade.com/api/v4/data",
        "https://api.finmind\ttrade.com/api/v4/data", "HTTPS://api.finmindtrade.com/api/v4/data",
        "Https://api.finmindtrade.com/api/v4/data", "https://api.finmindtrade.com/api/v4/data?x=1",
        "https://api.finmindtrade.com/api/v4/data#f", "https://api.finmindtrade.com/api/v4/data/",
        "https://api.finmindtrade.com/api/v4/dat", "https://api.finmindtrade.com/api/v3/data",
        "https://api.finmindtrade.com", "https://api.finmindtrade.com/",
    ])
    def test_bad_url_never_sends(self, monkeypatch, factory, capsys, url):
        monkeypatch.setattr(fc, "FINMIND_API_URL", url)
        factory["resp"] = ok_resp()
        df, failed = strict_get()
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED]
        assert factory["made"] == []                          # 連 Session 都沒建
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    def test_str_subclass_url_never_sends(self, monkeypatch, factory):
        class U(str):
            pass
        monkeypatch.setattr(fc, "FINMIND_API_URL", U(GOOD_URL))
        factory["resp"] = ok_resp()
        df, failed = strict_get()
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED] and factory["made"] == []

    def test_exact_expected_url_is_the_only_one_that_sends(self, monkeypatch, factory):
        monkeypatch.setattr(fc, "FINMIND_API_URL", GOOD_URL)
        factory["resp"] = ok_resp()
        df, failed = strict_get()
        assert failed == [] and len(df) == 2 and len(factory["made"]) == 1
        assert factory["made"][0].calls[0]["url"] == GOOD_URL == fc.STRICT_EXPECTED_URL

    def test_pinned_url_matches_the_config_value_today(self):
        """安全 allowlist 釘成字面值；config 日後若被改動，這裡紅燈（嚴格模式會改為「全部拒絕」，須人工決定是否同步）。"""
        from src.config import FINMIND_API_URL
        assert FINMIND_API_URL == fc.STRICT_EXPECTED_URL

    @pytest.mark.parametrize("token", ["", "   ", "\t\n", None, 123, b"tok", "tok\r\nX-Evil: 1", "to ken", "tök", "tok\x00"])
    def test_bad_token_never_sends(self, factory, capsys, token):
        factory["resp"] = ok_resp()
        df, failed = strict_get(token=token)
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED]
        assert factory["made"] == []
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    def test_token_default_empty_never_sends(self, factory):
        factory["resp"] = ok_resp()
        failed: list = []
        df = fc.finmind_get("TaiwanStockPrice", strict=True, failed=failed)       # 沒給 token
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED] and factory["made"] == []

    @pytest.mark.parametrize("dataset", ["", None, 5])
    def test_bad_dataset_never_sends(self, factory, dataset):
        failed: list = []
        df = fc.finmind_get(dataset, token=TOKEN, strict=True, failed=failed)
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED] and factory["made"] == []

    def test_requests_missing_refuses(self, monkeypatch, factory, capsys):
        monkeypatch.setattr(fc, "requests", None)
        df, failed = strict_get()
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED] and capsys.readouterr().out == ""

    def test_session_factory_failure_is_refused_without_text(self, monkeypatch, capsys):
        def _boom():
            raise RuntimeError(EXC_TEXT)
        monkeypatch.setattr(fc, "_new_strict_session", _boom)
        df, failed = strict_get()
        assert df.empty and failed == [fc.FINMIND_STRICT_REFUSED]
        out = capsys.readouterr()
        assert EXC_TEXT not in out.out + out.err + repr(failed)

    def test_failed_none_is_ok(self, factory):
        df = fc.finmind_get("TaiwanStockPrice", strict=True)
        assert df.empty


# ───────────────────────── 嚴格模式：請求形狀 ─────────────────────────

class TestRequestShape:
    def test_get_kwargs(self, factory):
        factory["resp"] = ok_resp()
        df, failed = strict_get(token=f"  {TOKEN}  ", timeout=12)
        assert len(df) == 2 and failed == []
        (call,) = factory["made"][0].calls
        assert call["url"] == GOOD_URL
        assert call["allow_redirects"] is False
        assert call["verify"] is True
        assert call["proxies"] == {}
        assert call["timeout"] == 12
        assert call["headers"]["Authorization"] == f"Bearer {TOKEN}"        # 去頭尾空白
        assert call["params"] == {"dataset": "TaiwanStockPrice", "start_date": "2026-01-01",
                                  "end_date": "2026-02-01", "data_id": "0050"}
        assert TOKEN not in repr(call["params"]) and TOKEN not in call["url"]    # 憑證只走 header

    def test_params_omit_none_like_default_path(self, factory):
        factory["resp"] = ok_resp()
        failed: list = []
        fc.finmind_get("DS", token=TOKEN, strict=True, failed=failed)
        assert factory["made"][0].calls[0]["params"] == {"dataset": "DS"}

    @pytest.mark.parametrize("given,expected", [
        (999, 30), (31, 30), (30, 30), (30.5, 30), (29, 29), (5, 5), (0.5, 0.5),
        (0, 20), (-1, 20), (None, 20), ("9", 20), (True, 20), (float("nan"), 20)])
    def test_timeout_clamped(self, factory, given, expected):
        factory["resp"] = ok_resp()
        strict_get(timeout=given)
        assert factory["made"][0].calls[0]["timeout"] == expected
        assert fc.STRICT_MAX_TIMEOUT_SECONDS == 30

    def test_single_attempt_no_sleep_for_every_failure(self, monkeypatch, factory):
        monkeypatch.setattr(fc.time, "sleep", lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("不得 sleep")))
        factory["exc"] = requests.exceptions.ConnectionError(EXC_TEXT)
        df, failed = strict_get(retries=5)
        assert df.empty and failed == [fc.FINMIND_STRICT_TRANSIENT]
        assert len(factory["made"]) == 1 and len(factory["made"][0].calls) == 1

    def test_session_closed_on_every_path(self, factory):
        for resp, exc in ((ok_resp(), None), (FakeResp({}, 500), None), (None, RuntimeError("x"))):
            factory["resp"], factory["exc"] = resp, exc
            strict_get()
        assert [s.closed for s in factory["made"]] == [1, 1, 1]


# ───────────────────────── 嚴格模式：真 Session＋假 adapter 端到端（環境隱式通道不生效）─────────────────────────

class RecAdapter(BaseAdapter):
    def __init__(self, status=200, body=b'{"status": 200, "data": []}', headers=None):
        super().__init__()
        self.sent: list[dict] = []
        self.status, self.body, self.headers = status, body, headers or {}

    def send(self, request, stream=False, timeout=None, verify=True, cert=None, proxies=None):
        self.sent.append(dict(url=request.url, headers=dict(request.headers), verify=verify, proxies=proxies,
                              timeout=timeout))
        r = requests.Response()
        r.status_code, r._content, r.url, r.request = self.status, self.body, request.url, request
        r.headers.update(self.headers)
        return r

    def close(self):
        pass


@pytest.fixture
def e2e(monkeypatch, tmp_path):
    """真 `_new_strict_session()`＋假 adapter；並把所有隱式通道（環境 proxy／NETRC／CA bundle）都設成「會生效」。"""
    netrc = tmp_path / "netrc"
    netrc.write_text("machine api.finmindtrade.com login NETRC-USER password NETRC-PASS\n", encoding="utf-8")
    netrc.chmod(0o600)
    monkeypatch.setenv("NETRC", str(netrc))
    monkeypatch.setenv("HOME", str(tmp_path))
    for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.setenv(k, "http://127.0.0.1:9")
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(tmp_path / "evil-ca.pem"))
    monkeypatch.setenv("CURL_CA_BUNDLE", str(tmp_path / "evil-ca.pem"))
    adapter = RecAdapter()
    real = fc._new_strict_session

    def _make():
        s = real()
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        return s
    monkeypatch.setattr(fc, "_new_strict_session", _make)
    return adapter


class TestEndToEndRealSession:
    def test_factory_settings(self):
        s = fc._new_strict_session()
        assert s.trust_env is False and s.proxies == {} and s.verify is True and s.auth is None
        s.close()

    def test_environment_channels_do_not_apply(self, e2e):
        df, failed = strict_get()
        assert df.empty and failed == []                      # 200＋空 list ＝ 查無資料，不是失敗
        (sent,) = e2e.sent
        assert sent["verify"] is True                         # 不是環境的 CA bundle 路徑
        assert requests.utils.select_proxy(sent["url"], sent["proxies"] or {}) is None   # 環境 proxy 沒生效
        assert sent["headers"]["Authorization"] == f"Bearer {TOKEN}"   # NETRC 的 Basic 沒有覆蓋
        assert sent["timeout"] == 20
        assert TOKEN not in sent["url"]

    def test_redirect_is_not_followed(self, e2e):
        e2e.status, e2e.headers = 302, {"Location": "https://evil.example/steal"}
        df, failed = strict_get()
        assert df.empty and failed == [fc.FINMIND_STRICT_REJECTED]
        assert len(e2e.sent) == 1                             # 沒有第二次請求（沒跟轉址）
        assert "evil.example" not in e2e.sent[0]["url"]


# ───────────────────────── 嚴格模式：狀態分類 ─────────────────────────

T, R = fc.FINMIND_STRICT_TRANSIENT, fc.FINMIND_STRICT_REJECTED


class TestClassification:
    @pytest.mark.parametrize("resp,code", [
        # HTTP 狀態先於 JSON 判讀（即使 body 寫 status 200）
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 500), T),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 503), T),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 402), T),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 429), T),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 599), T),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 400), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 401), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 403), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 404), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 422), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 204), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 301), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 302), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 307), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, 308), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, None), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, "200"), R),
        (FakeResp({"status": 200, "data": [{"a": 1}]}, True), R),
        # HTTP 200 但 JSON 異常／狀態非 200
        (FakeResp(json_exc=ValueError(EXC_TEXT)), R),
        (FakeResp(["not", "a", "dict"]), R),
        (FakeResp(None), R),
        (FakeResp({"data": [{"a": 1}]}), R),                      # 缺 status
        (FakeResp({"status": "200", "data": [{"a": 1}]}), R),     # status 不是整數 200
        (FakeResp({"status": 402, "msg": REMOTE_MSG}), T),
        (FakeResp({"status": 429, "msg": REMOTE_MSG}), T),
        (FakeResp({"status": 500, "msg": REMOTE_MSG}), T),
        (FakeResp({"status": 401, "msg": REMOTE_MSG}), R),
        (FakeResp({"status": 403, "msg": REMOTE_MSG}), R),
        (FakeResp({"status": 422, "msg": REMOTE_MSG}), R),
        (FakeResp({"status": 400, "msg": REMOTE_MSG}), R),
        # schema 不符
        (FakeResp({"status": 200}), R),                           # 缺 data（預設路徑會當 0 列成功；嚴格模式拒絕）
        (FakeResp({"status": 200, "data": None}), R),
        (FakeResp({"status": 200, "data": {"a": 1}}), R),
        (FakeResp({"status": 200, "data": "x"}), R),
        (FakeResp({"status": 200, "data": [1, 2]}), R),
        (FakeResp({"status": 200, "data": [{"a": 1}, "x"]}), R),
    ])
    def test_rejected_or_transient(self, factory, capsys, resp, code):
        factory["resp"] = resp
        df, failed = strict_get()
        assert isinstance(df, pd.DataFrame) and df.empty
        assert failed == [code]
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""
        assert REMOTE_MSG not in repr(failed) and EXC_TEXT not in repr(failed)

    @pytest.mark.parametrize("resp", [
        FakeResp({"status": True, "data": [{"a": 1}]}),            # R23.136 黃⑤：bool 不得被當成 status（JSON 本文）
        FakeResp({"status": False, "data": [{"a": 1}]}),
        FakeResp({"status": True, "data": []}),                    # 空 data＋bool status 不得被當成「查無資料」
        FakeResp({"status": 200, "data": [{"a": 1}]}, True),       # HTTP status_code 為 bool（True／False）
        FakeResp({"status": 200, "data": [{"a": 1}]}, False),
        FakeResp({"status": 200, "data": []}, True),
        FakeResp({"status": 200, "data": []}, False),
    ])
    def test_bool_status_is_rejected_and_never_returns_data(self, factory, capsys, resp):
        factory["resp"] = resp
        df, failed = strict_get()
        assert df.empty and failed == [R]
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""

    @pytest.mark.parametrize("exc", [
        requests.exceptions.Timeout(EXC_TEXT), requests.exceptions.ConnectionError(EXC_TEXT),
        requests.exceptions.SSLError(EXC_TEXT), requests.exceptions.TooManyRedirects(EXC_TEXT),
        RuntimeError(EXC_TEXT), OSError(EXC_TEXT), ValueError(TOKEN)])
    def test_exceptions_are_transient_without_text(self, factory, capsys, exc):
        factory["exc"] = exc
        df, failed = strict_get()
        assert df.empty and failed == [T]
        out = capsys.readouterr()
        assert EXC_TEXT not in out.out + out.err + repr(failed) and TOKEN not in out.out + out.err + repr(failed)

    def test_success_with_rows(self, factory, capsys):
        factory["resp"] = FakeResp({"status": 200, "data": [{"date": "2026-01-02", "close": 1.5},
                                                           {"date": "2026-01-05", "close": 1.6}]})
        df, failed = strict_get()
        assert failed == [] and list(df.columns) == ["date", "close"] and len(df) == 2
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""                # 嚴格模式連成功也不 print

    def test_success_empty_list_is_not_a_failure(self, factory):
        factory["resp"] = FakeResp({"status": 200, "data": []})
        df, failed = strict_get()
        assert df.empty and failed == []                      # 這才是「查無資料」

    def test_codes_are_fixed_constants(self):
        assert fc.STRICT_FAIL_CODES == ("finmind_strict_refused", "finmind_strict_transient", "finmind_strict_rejected")
        for c in fc.STRICT_FAIL_CODES:
            assert "http" not in c.lower() and "token" not in c.lower() and "/" not in c

    def test_nothing_secret_anywhere(self, factory, capsys):
        for resp, exc in ((FakeResp({"status": 401, "msg": REMOTE_MSG}, 401), None), (None, RuntimeError(TOKEN + EXC_TEXT)),
                          (ok_resp(), None)):
            factory["resp"], factory["exc"] = resp, exc
            df, failed = strict_get()
            assert TOKEN not in repr(failed) and TOKEN not in repr(df)
        out = capsys.readouterr()
        assert TOKEN not in out.out + out.err and REMOTE_MSG not in out.out + out.err


# ───────────────────────── 靜態守衛（AST）─────────────────────────

class TestStatic:
    SRC = SRC_PATH.read_text(encoding="utf-8")
    TREE = ast.parse(SRC)
    STRICT_FUNCS = {"_finmind_get_strict", "_strict_url_ok", "_strict_token", "_strict_timeout", "_new_strict_session"}

    def _fn(self, name):
        return next(n for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef) and n.name == name)

    def test_no_print_or_logging_in_strict_branch(self):
        for name in self.STRICT_FUNCS:
            fn = self._fn(name)
            calls = [n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
            assert "print" not in calls, name
            names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
            assert not names & {"logging", "logger", "_log", "sleep"}, name
            assert not [n for n in ast.walk(fn) if isinstance(n, ast.Attribute) and n.attr == "sleep"], name

    def test_strict_branch_uses_session_not_module_level_requests_get(self):
        fn = self._fn("_finmind_get_strict")
        assert not [n for n in ast.walk(fn) if isinstance(n, ast.Attribute) and n.attr == "get"
                    and isinstance(n.value, ast.Name) and n.value.id == "requests"]

    def test_strict_dispatch_is_first_statement_after_docstring(self):
        fn = self._fn("finmind_get")
        body = fn.body[1:]                                    # 略過 docstring
        assert isinstance(body[0], ast.If) and ast.unparse(body[0].test) == "strict"

    def test_session_settings_literals(self):
        fn = self._fn("_new_strict_session")
        assigns = {ast.unparse(t): ast.unparse(a.value) for a in ast.walk(fn) if isinstance(a, ast.Assign) for t in a.targets}
        assert assigns["s.trust_env"] == "False" and assigns["s.verify"] == "True" and assigns["s.proxies"] == "{}"

    def test_get_call_keywords(self):
        fn = self._fn("_finmind_get_strict")
        gets = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                and isinstance(n.func.value, ast.Name) and n.func.value.id == "session"]
        assert len(gets) == 1
        kws = {k.arg: ast.unparse(k.value) for k in gets[0].keywords}
        assert kws["allow_redirects"] == "False" and kws["verify"] == "True" and kws["proxies"] == "{}"

    def test_strict_call_site_only_in_stock_latest_ohlcv(self):
        """`finmind_get(..., strict=…)` 的呼叫點只允許 `src/data/stock/stock_latest_ohlcv.py`（經 `**extra` 傳遞）。"""
        offenders = []
        for base in ("src", "shared", "scripts", "."):
            root = ROOT / base
            paths = root.glob("*.py") if base == "." else root.rglob("*.py")
            for p in paths:
                rel = p.relative_to(ROOT).as_posix()
                if rel.startswith("tests/"):
                    continue
                try:
                    tree = ast.parse(p.read_text(encoding="utf-8"))
                except (SyntaxError, UnicodeDecodeError):
                    continue
                for n in ast.walk(tree):
                    if not isinstance(n, ast.Call):
                        continue
                    f = n.func
                    name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                    if name != "finmind_get":
                        continue
                    if any(k.arg == "strict" for k in n.keywords) or any(k.arg is None for k in n.keywords):
                        offenders.append(rel)
        assert sorted(set(offenders)) == ["src/data/stock/stock_latest_ohlcv.py"], offenders
