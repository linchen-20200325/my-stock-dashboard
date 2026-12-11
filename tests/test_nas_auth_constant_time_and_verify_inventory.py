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
    # 屬性賦值 `session.verify = False`（只記 `.verify=<表達式>`，不含變數名；不改行為，僅入清冊）
    ("src/data/macro/macro_snapshot.py", ".verify=False"),
    ("src/data/proxy/proxy_helper.py", ".verify=False"),
    ("src/data/core/data_loader.py", ".verify=False"),
    ("src/data/stock/app_stock_fetchers.py", ".verify=False"),
    ("scripts/test_fetch.py", ".verify=False"),
    ("scripts/test_fetchers.py", ".verify=False"),
    ("scripts/final_check.py", ".verify=False"),
}


def _weak_sites(root: pathlib.Path = ROOT) -> set[tuple[str, str]]:
    """掃 src／shared／scripts／app*.py：`verify=<非 True>` 關鍵字、`_verify`／`verify_ssl` 賦值、`x.verify = <非 True>` 屬性賦值。"""
    found: set[tuple[str, str]] = set()
    files = [*(root / "src").rglob("*.py"), *(root / "shared").rglob("*.py"),
             *(root / "scripts").rglob("*.py"), *root.glob("app*.py")]
    for p in files:
        try:
            t = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        rel = p.relative_to(root).as_posix()
        for n in ast.walk(t):
            if isinstance(n, ast.Call):
                for kw in n.keywords:
                    if kw.arg == "verify" and not (isinstance(kw.value, ast.Constant) and kw.value.value is True):
                        found.add((rel, f"verify={ast.unparse(kw.value)}"))
            elif isinstance(n, ast.Assign):
                weak = not (isinstance(n.value, ast.Constant) and n.value.value is True)
                for tg in n.targets:
                    if isinstance(tg, ast.Name) and tg.id in {"_verify", "verify_ssl"} and weak:
                        found.add((rel, f"{tg.id}={ast.unparse(n.value)}"))
                    elif isinstance(tg, ast.Attribute) and tg.attr == "verify" and weak:
                        found.add((rel, f".verify={ast.unparse(n.value)}"))
    return found


def test_tls_weakening_inventory_never_grows():
    found = _weak_sites()
    assert found, "掃描失效（至少應掃到既有清冊）"
    assert found <= _ALLOWED, sorted(found - _ALLOWED)


@pytest.mark.parametrize("rel,body,expect", [
    ("src/new_mod.py", "import requests\nrequests.get(u, verify=False)\n", ("src/new_mod.py", "verify=False")),
    ("src/new_mod.py", "s = requests.Session()\ns.verify = False\n", ("src/new_mod.py", ".verify=False")),
    ("src/new_mod.py", "self.sess.verify = flag\n", ("src/new_mod.py", ".verify=flag")),
    ("shared/new_mod.py", "requests.get(u, verify=False)\n", ("shared/new_mod.py", "verify=False")),
    ("shared/new_mod.py", "s.verify = False\n", ("shared/new_mod.py", ".verify=False")),
    ("scripts/new_tool.py", "_verify = not bool(p)\n", ("scripts/new_tool.py", "_verify=not bool(p)")),
    ("app_new.py", "r = get(u, verify=not skip)\n", ("app_new.py", "verify=not skip")),
])
def test_inventory_scan_has_real_teeth(tmp_path, rel, body, expect):
    """真負控：在暫存 repo 根新增弱化點（含 shared/ 與屬性賦值）→ 掃描必抓到、且不在清冊內（守衛會紅）。"""
    for d in ("src", "shared", "scripts"):
        (tmp_path / d).mkdir()
    (tmp_path / rel).write_text(body, encoding="utf-8")
    found = _weak_sites(tmp_path)
    assert expect in found and not (found <= _ALLOWED)


def test_verify_true_is_not_flagged(tmp_path):
    for d in ("src", "shared", "scripts"):
        (tmp_path / d).mkdir()
    (tmp_path / "src/ok.py").write_text("requests.get(u, verify=True)\ns.verify = True\n", encoding="utf-8")
    assert _weak_sites(tmp_path) == set()
