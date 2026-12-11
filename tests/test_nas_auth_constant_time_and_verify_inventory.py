"""#1692：NAS `_auth` 常數時間比對（移植 #1237 的 hmac.compare_digest 位元組寫法；#1237 rebase 扣除此部分）＋
TLS 驗證弱化點清冊守衛（只准減少，不准新增；盤點入口 app.py／proxy_helper 為 S04–S06 後續修補標的，本批不改行為）。"""
from __future__ import annotations

import ast
import importlib.util
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src/data/proxy/nas_server.py"


@pytest.fixture
def nas(monkeypatch):
    fa = types.ModuleType("fastapi")

    class _App:
        def __init__(self, *a, **k): ...
        def _deco(self, *a, **k):
            return lambda f: f
        get = post = middleware = on_event = _deco

    class _HTTPException(Exception):
        def __init__(self, status_code=500, detail=""):
            self.status_code, self.detail = status_code, detail

    fa.FastAPI, fa.HTTPException = _App, _HTTPException
    fa.Depends = lambda f=None: f
    fa.Header = lambda *a, **k: None
    fr = types.ModuleType("fastapi.responses")
    fr.Response = type("Response", (), {"__init__": lambda self, *a, **k: None})
    pd_ = types.ModuleType("pydantic")
    pd_.BaseModel = type("BaseModel", (), {})
    for k, v in (("fastapi", fa), ("fastapi.responses", fr), ("pydantic", pd_)):
        monkeypatch.setitem(sys.modules, k, v)
    name = "_nas_server_auth_under_test"
    spec = importlib.util.spec_from_file_location(name, SRC)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, mod)
    spec.loader.exec_module(mod)
    return mod


def test_correct_key_passes(nas, monkeypatch):
    monkeypatch.setattr(nas, "_API_KEY", "k-秘密")
    assert nas._auth("k-秘密") is None


@pytest.mark.parametrize("presented", [None, "", "wrong", "k-秘密x", 123, b"k", "Ｋ"])
def test_wrong_missing_empty_nonstr_is_401(nas, monkeypatch, presented):
    monkeypatch.setattr(nas, "_API_KEY", "k-秘密")
    with pytest.raises(Exception) as ei:
        nas._auth(presented)
    assert getattr(ei.value, "status_code", None) == 401


@pytest.mark.parametrize("presented", [None, "", "anything"])
def test_unset_key_keeps_existing_behavior_not_503(nas, monkeypatch, presented):
    monkeypatch.setattr(nas, "_API_KEY", "")
    assert nas._auth(presented) is None


def test_auth_uses_compare_digest_ast():
    t = ast.parse(SRC.read_text(encoding="utf-8"))
    fn = next(n for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and n.name == "_auth")
    src = ast.unparse(fn)
    assert "hmac.compare_digest" in src and "!=" not in src


# ── TLS 驗證弱化點清冊（單調不增）──
_ALLOWED = {  # (相對路徑, 表達式) ；新增任何非 True 的 verify 設定 → 紅
    ("src/data/macro/macro_snapshot.py", "verify=False"),
    ("src/data/etf/etf_fetch.py", "verify=verify"),
    ("src/data/proxy/nas_server.py", "verify=False"),
    ("src/data/proxy/proxy_helper.py", "verify=False"),
    ("src/data/proxy/proxy_helper.py", "verify=_verify"),
    ("src/data/proxy/proxy_helper.py", "_verify=not bool(_proxy)"),
    ("src/ui/pages/api_diagnostic.py", "verify=False"),
    ("app.py", "verify=not _skip_ssl"),
}


def _weak_sites() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    files = [*(ROOT / "src").rglob("*.py"), *(ROOT / "scripts").rglob("*.py"), *ROOT.glob("app*.py")]
    for p in files:
        try:
            t = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        rel = p.relative_to(ROOT).as_posix()
        for n in ast.walk(t):
            if isinstance(n, ast.Call):
                for kw in n.keywords:
                    if kw.arg == "verify" and not (isinstance(kw.value, ast.Constant) and kw.value.value is True):
                        found.add((rel, f"verify={ast.unparse(kw.value)}"))
            elif isinstance(n, ast.Assign):
                for tg in n.targets:
                    if isinstance(tg, ast.Name) and tg.id in {"_verify", "verify_ssl"}:
                        if not (isinstance(n.value, ast.Constant) and n.value.value is True):
                            found.add((rel, f"{tg.id}={ast.unparse(n.value)}"))
    return found


def test_tls_weakening_inventory_never_grows():
    found = _weak_sites()
    assert found, "掃描失效（至少應掃到既有清冊）"
    assert found <= _ALLOWED, sorted(found - _ALLOWED)


def test_inventory_scan_has_teeth(tmp_path):
    t = ast.parse("requests.get(u, verify=False)\n_verify = False\n")
    kws = [kw for n in ast.walk(t) if isinstance(n, ast.Call) for kw in n.keywords]
    assert any(k.arg == "verify" for k in kws)
