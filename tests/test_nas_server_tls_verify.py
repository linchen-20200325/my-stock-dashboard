"""T12-g 第一批（工程安全）：nas_server 四個 NAS 直連 fetcher（TWSE／TPEX／MOF／NDC）一律 verify=True，SSLError 如實回 None＋log。

- 不做真網路；fastapi／pydantic 只在 NAS host 安裝 ⇒ 以最小 stub 注入 sys.modules 後，用獨立模組名載入原始檔（不污染 src.data.proxy package）。
- 範圍：:370 `/proxy` 的 verify=False 與 :51 disable_warnings 不在本批（另案）；本檔只鎖四個 fetcher。
"""
from __future__ import annotations

import ast
import importlib.util
import pathlib
import sys
import types
from unittest.mock import MagicMock

import pytest
import requests

SRC = pathlib.Path(__file__).resolve().parents[1] / "src/data/proxy/nas_server.py"
_FNS = ("_fetch_institutional", "_fetch_margin_balance", "_fetch_export_yoy", "_fetch_business_indicator")


def _verify_kwargs(fn: ast.FunctionDef):
    out = []
    for n in ast.walk(fn):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "get":
            for kw in n.keywords:
                if kw.arg == "verify":
                    out.append(kw.value)
    return out


def test_four_fetchers_have_no_verify_false_ast():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    fns = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for name in _FNS:
        vs = _verify_kwargs(fns[name])
        assert vs, f"{name} 找不到 requests.get(verify=…)"
        for v in vs:
            assert isinstance(v, ast.Constant) and v.value is True, (name, ast.dump(v))


@pytest.fixture
def nas(monkeypatch):
    fa = types.ModuleType("fastapi")

    class _App:
        def __init__(self, *a, **k): ...
        def _deco(self, *a, **k):
            return lambda f: f
        get = post = middleware = on_event = _deco

    fa.FastAPI = _App
    fa.HTTPException = type("HTTPException", (Exception,), {})
    fa.Depends = lambda f=None: f
    fa.Header = lambda *a, **k: None
    fr = types.ModuleType("fastapi.responses")
    fr.Response = type("Response", (), {"__init__": lambda self, *a, **k: None})
    pd_ = types.ModuleType("pydantic")
    pd_.BaseModel = type("BaseModel", (), {})
    for k, v in (("fastapi", fa), ("fastapi.responses", fr), ("pydantic", pd_)):
        monkeypatch.setitem(sys.modules, k, v)
    name = "_nas_server_tls_under_test"
    spec = importlib.util.spec_from_file_location(name, SRC)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, mod)
    spec.loader.exec_module(mod)
    return mod


def _ssl_get(calls):
    def _g(*a, **k):
        calls.append(k.get("verify"))
        raise requests.exceptions.SSLError("CERTIFICATE_VERIFY_FAILED token=SECRETTOK123")
    return _g


@pytest.mark.parametrize("fn", _FNS)
def test_ssl_error_returns_none_logged_scrubbed_and_never_unverified(nas, monkeypatch, capsys, fn):
    calls: list = []
    monkeypatch.setattr(nas.requests, "get", _ssl_get(calls))
    assert getattr(nas, fn)() is None
    assert calls and all(v is True for v in calls), calls     # 無任何 verify=False 的降級重試
    out = capsys.readouterr().out
    assert "SSL 憑證驗證失敗" in out and "SECRETTOK123" not in out


@pytest.mark.parametrize("fn", _FNS)
def test_non_200_or_bad_payload_returns_none(nas, monkeypatch, fn):
    r = MagicMock()
    r.status_code = 503
    r.text = ""
    r.json.return_value = {"stat": "error", "data": []}
    seen: list = []

    def _g(*a, **k):
        seen.append(k.get("verify"))
        return r
    monkeypatch.setattr(nas.requests, "get", _g)
    assert getattr(nas, fn)() is None
    assert seen and all(v is True for v in seen)


def test_normal_institutional_payload_unchanged(nas, monkeypatch):
    r = MagicMock()
    r.json.return_value = {
        "stat": "OK",
        "fields": ["單位名稱", "買進金額", "賣出金額", "買賣差額"],
        "data": [["外資及陸資(不含外資自營商)", "0", "0", "1,000,000,000"],
                 ["投信", "0", "0", "200,000,000"],
                 ["自營商(自行買賣)", "0", "0", "-100,000,000"]],
    }
    seen: list = []

    def _g(*a, **k):
        seen.append(k.get("verify"))
        return r
    monkeypatch.setattr(nas.requests, "get", _g)
    monkeypatch.setattr(nas, "_prov_log", lambda *a, **k: None)
    res = nas._fetch_institutional("20260105")
    assert res == {"外資及陸資": {"net": 10.0}, "投信": {"net": 2.0}, "自營商": {"net": -1.0}}
    assert seen == [True]
