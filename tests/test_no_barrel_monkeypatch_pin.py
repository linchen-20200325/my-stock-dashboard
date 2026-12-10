"""守衛：禁止對 `src.compute.etf` barrel（PEP 562 `__getattr__`）以 raising=False 打補丁。

機制：barrel 的 `__getattr__` 把名稱轉給子模組，名稱不在 `vars(barrel)`。
`monkeypatch.setattr(barrel, name, fake, raising=False)` 認為「原本不存在」，teardown 時
不是還原轉發，而是把「當下解析到的真函式」釘成套件屬性 → 後續改 patch 持有者子模組的測試失效
（例：test_ai_qa_service 汙染 test_issue1208 的 provenance 測試，依序執行才紅）。
正解：patch 持有者子模組（etf_helpers／etf_quality／etf_categories…），不加 raising=False。
本檔為靜態 AST 掃描（不做 conftest autouse）。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

_TESTS = Path(__file__).resolve().parent
_SRC = _TESTS.parent / "src"


def discover_barrels(src_root: Path = _SRC) -> set[str]:
    """自動判定：凡 `src/**/__init__.py` 含 module-level `def __getattr__`（PEP 562）者即 barrel。不寫死清單。"""
    out: set[str] = set()
    for init in src_root.rglob("__init__.py"):
        try:
            tree = ast.parse(init.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if any(isinstance(n, ast.FunctionDef) and n.name == "__getattr__" for n in tree.body):
            out.add(".".join(init.parent.relative_to(src_root.parent).parts))
    return out


def _dotted(node: ast.AST) -> str | None:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _import_module_arg(node: ast.AST) -> str | None:
    """`importlib.import_module("a.b")` / `import_module("a.b")` / `__import__("a.b")` → "a.b"。"""
    if (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)):
        f = _dotted(node.func) or ""
        if f.split(".")[-1] in ("import_module", "__import__"):
            return node.args[0].value
    return None


def _bindings(tree: ast.AST, barrels: set[str]) -> dict[str, str]:
    """名稱 → 其所指模組的 dotted 名（只收 barrel）。涵蓋：import a.b as X、from a import b [as X]、
    X = importlib.import_module("a.b")。無別名的 `import a.b` 由 _is_barrel_expr 以點號鏈解析。"""
    b: dict[str, str] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.asname and a.name in barrels:
                    b[a.asname] = a.name
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            for a in n.names:
                if f"{n.module}.{a.name}" in barrels:
                    b[a.asname or a.name] = f"{n.module}.{a.name}"
        elif isinstance(n, ast.Assign):
            m = _import_module_arg(n.value)
            if m in barrels:
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        b[t.id] = m
    return b


def _hits_barrel(node: ast.AST, b: dict[str, str], barrels: set[str]) -> bool:
    if isinstance(node, ast.Name):
        return node.id in b
    if isinstance(node, ast.Attribute):
        return _dotted(node) in barrels            # import a.b（無別名）後直接 a.b 當參數
    if _import_module_arg(node) in barrels:         # 就地 importlib 取得
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        head, _, tail = node.value.rpartition(".")
        return head in barrels and bool(tail)       # "a.b.name"（單層；"a.b.sub.name" 是子模組，放行）
    return False


def find_violations(source: str, barrels: set[str] | None = None) -> list[int]:
    """回傳違規行號：`<任何>.setattr(<barrel>, ..., raising=False)`（位置參數或 target= 字串形）。"""
    barrels = discover_barrels() if barrels is None else barrels
    tree = ast.parse(source)
    b = _bindings(tree, barrels)
    bad: list[int] = []
    # 刻意中和者放行：同一函式內先 `<barrel 別名>.__getattr__ = ...` 暫時關掉轉發（讓 monkeypatch 記為「原本不存在」
    # 走 delattr，見 test_a_likely_private_unknown 的 UI2-TEST-ORDER-DEP-6 說明）→ 此時 raising=False 不會釘死。
    neutral: set[int] = set()
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(isinstance(a, ast.Assign) and any(
                    isinstance(t, ast.Attribute) and t.attr == "__getattr__" and _hits_barrel(t.value, b, barrels)
                    for t in a.targets) for a in ast.walk(fn)):
                neutral |= {c.lineno for c in ast.walk(fn) if isinstance(c, ast.Call)}
    for n in ast.walk(tree):
        if n.__class__ is ast.Call and n.lineno in neutral:
            continue
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "setattr"):
            continue
        if not any(k.arg == "raising" and isinstance(k.value, ast.Constant) and k.value.value is False
                   for k in n.keywords):
            continue
        tgt = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "target"), None)
        if tgt is not None and _hits_barrel(tgt, b, barrels):
            bad.append(n.lineno)
    return bad


def test_barrel_discovery_is_automatic_and_complete():
    bs = discover_barrels()
    assert {"src.compute.etf", "src.data.macro", "src.data.stock", "src.services"} <= bs
    assert len(bs) >= 20


def test_no_test_pins_barrel_with_raising_false():
    hits = []
    for p in sorted(_TESTS.rglob("*.py")):
        if p.name == Path(__file__).name:
            continue
        try:
            src = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "raising" not in src:
            continue
        try:
            hits += [f"{p.relative_to(_TESTS)}:{ln}" for ln in find_violations(src)]
        except SyntaxError:
            continue
    assert not hits, "對 src.compute.etf barrel 用 raising=False 打補丁（請改 patch 持有者子模組）：" + ", ".join(hits)


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(monkeypatch):\n    monkeypatch.setattr(E, 'x', 1, raising=False)\n",
    "from src.compute import etf as CE\ndef t(mp):\n    mp.setattr(CE, 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, raising=False)\n",
    "import src.data.macro\ndef t(mp):\n    mp.setattr(src.data.macro, 'x', 1, raising=False)\n",      # 無別名 import
    "import importlib\ndef t(mp):\n    M = importlib.import_module('src.data.stock')\n    mp.setattr(M, 'x', 1, raising=False)\n",
    "import importlib\ndef t(mp):\n    mp.setattr(importlib.import_module('src.services'), 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr(target='src.data.core.StockDataLoader', value=1, raising=False)\n",     # target= 字串形
    "from src.data import etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, True, raising=False)\n",
])
def test_injection_is_detected(snippet):
    assert find_violations(snippet), "注入違規樣式未被偵測 → 守衛失效"


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1)\n",                       # 無 raising=False
    "import src.compute.etf.etf_quality as Q\ndef t(mp):\n    mp.setattr(Q, 'x', 1, raising=False)\n",  # 子模組
    "def t(mp):\n    mp.setattr('src.compute.etf.etf_quality.compute_etf_quality', 1, raising=False)\n",  # 子模組字串路徑
    "import src.config as D\ndef t(mp):\n    mp.setattr(D, 'x', 1, raising=False)\n",                 # 非 barrel 的模組
    "import src.data.etf.etf_fetch as D\ndef t(mp):\n    mp.setattr(D, 'x', 1, raising=False)\n",   # 持有者子模組
    "import src.data.etf as E\ndef t(mp):\n    E.__getattr__ = lambda n: None\n    mp.setattr(E, 'x', 1, raising=False)\n",  # 刻意中和轉發
])
def test_clean_patterns_not_flagged(snippet):
    assert not find_violations(snippet)
