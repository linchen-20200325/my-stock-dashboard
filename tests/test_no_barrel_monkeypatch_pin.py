"""守衛：禁止對任何 PEP 562 barrel（`src/**/__init__.py` 含 module-level `__getattr__`，如 `src.compute.etf`）以 raising=False 打補丁。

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


def _const_str(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _module_expr(node: ast.AST) -> str | None:
    """回傳「這個運算式字面上取得的模組 dotted 名」：importlib.import_module("a.b")／__import__("a.b")／
    sys.modules["a.b"]／sys.modules.get("a.b")。其餘回 None。"""
    if isinstance(node, ast.Call) and node.args and _const_str(node.args[0]):
        f = _dotted(node.func) or ""
        if f.split(".")[-1] in ("import_module", "__import__") or f in ("sys.modules.get",):
            return _const_str(node.args[0])
    if isinstance(node, ast.Subscript) and _dotted(node.value) == "sys.modules":
        return _const_str(node.slice)
    return None


def _bindings(tree: ast.AST, barrels: set[str]) -> dict[str, str]:
    """名稱 → 其所指 barrel 的 dotted 名。涵蓋 import a.b as X、from a import b [as X]、
    X = importlib.import_module("a.b")／sys.modules["a.b"]、以及別名再賦值 Y = X（不動點迭代）。
    無別名的 `import a.b` 由 resolve 以點號鏈解析。"""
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
    assigns = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)]
    for _ in range(len(assigns) + 1):                      # 不動點：Y = X 鏈
        changed = False
        for n in assigns:
            tgt = resolve(n.value, b, barrels)
            if tgt:
                for t in n.targets:
                    if isinstance(t, ast.Name) and b.get(t.id) != tgt:
                        b[t.id] = tgt
                        changed = True
        if not changed:
            break
    return b


def resolve(node: ast.AST, b: dict[str, str], barrels: set[str]) -> str | None:
    """運算式 → 它所指的 barrel 名（不是 barrel 回 None）。"""
    if isinstance(node, ast.Name):
        return b.get(node.id)
    if isinstance(node, ast.Attribute):
        d = _dotted(node)
        return d if d in barrels else None               # import a.b（無別名）後直接 a.b
    m = _module_expr(node)
    if m in barrels:
        return m
    s = _const_str(node)
    if s:                                                 # "a.b.name"（單層；"a.b.sub.name" 是子模組，放行）
        head, _, tail = s.rpartition(".")
        return head if head in barrels and tail else None
    return None


def _raising_false(call: ast.Call, str_target: bool) -> bool:
    """raising 是否被明確設為 False：關鍵字、第 4（字串目標為第 3）位置參數、**{'raising': False}。"""
    for k in call.keywords:
        if k.arg == "raising" and isinstance(k.value, ast.Constant) and k.value.value is False:
            return True
        if k.arg is None and isinstance(k.value, ast.Dict):
            for kk, vv in zip(k.value.keys, k.value.values):
                if _const_str(kk) == "raising" and isinstance(vv, ast.Constant) and vv.value is False:
                    return True
    pos = 2 if str_target else 3
    return len(call.args) > pos and isinstance(call.args[pos], ast.Constant) and call.args[pos].value is False


def _raises_attribute_error(fn: ast.AST) -> bool:
    for r in ast.walk(fn):
        if isinstance(r, ast.Raise) and r.exc is not None:
            e = r.exc.func if isinstance(r.exc, ast.Call) else r.exc
            if isinstance(e, ast.Name) and e.id == "AttributeError":
                return True
    return False


def _parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    return {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}


def _neutralized(call: ast.Call, barrel: str, tree: ast.AST, b: dict[str, str], barrels: set[str],
                 parents: dict[ast.AST, ast.AST]) -> bool:
    """放行條件（缺一不可）：同一函式作用域內，存在對「同一 barrel」的 `<barrel>.__getattr__ = F`，
    ⓐ賦值目標＝setattr 目標同一 barrel；ⓑ該賦值行號先於 setattr，且是 setattr 之前「最後一次」對該 barrel
    之 __getattr__ 賦值（之後若又還原為別的值則不再中和）；ⓒ F 是本檔具名函式且本體 raise AttributeError
    （lambda／未知值不算）。這是 test_a_likely_private_unknown 既有、有效的作法
    （關轉發 → monkeypatch 記為「原本不存在」→ teardown 走 delattr）。"""
    scope: ast.AST = tree
    p = parents.get(call)
    while p is not None:
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)):
            scope = p
            break
        p = parents.get(p)
    fns = {f.name: f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    prior = [a for a in ast.walk(scope) if isinstance(a, ast.Assign) and a.lineno < call.lineno
             and any(isinstance(t, ast.Attribute) and t.attr == "__getattr__"
                     and resolve(t.value, b, barrels) == barrel for t in a.targets)]
    if not prior:
        return False
    last = max(prior, key=lambda a: a.lineno)
    return isinstance(last.value, ast.Name) and last.value.id in fns and _raises_attribute_error(fns[last.value.id])


def find_violations(source: str, barrels: set[str] | None = None) -> list[int]:
    """回傳違規行號：`<任何>.setattr(<barrel>, ..., raising=False)`（關鍵字／位置／**dict／target= 字串形）。"""
    barrels = discover_barrels() if barrels is None else barrels
    tree = ast.parse(source)
    b = _bindings(tree, barrels)
    parents = _parents(tree)
    bad: list[int] = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "setattr"):
            continue
        tgt = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "target"), None)
        if tgt is None:
            continue
        barrel = resolve(tgt, b, barrels)
        if barrel is None or not _raising_false(n, _const_str(tgt) is not None):
            continue
        if _neutralized(n, barrel, tree, b, barrels, parents):
            continue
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
        if "raising" not in src and "setattr" not in src:
            continue
        try:
            hits += [f"{p.relative_to(_TESTS)}:{ln}" for ln in find_violations(src)]
        except SyntaxError:
            continue
    assert not hits, ("對 PEP 562 barrel（src/**/__init__.py 含 module-level __getattr__）用 raising=False 打補丁"
                      "（請改 patch 持有者子模組）：" + ", ".join(hits))


_NEUTRAL = (
    "import src.data.etf as E\n"
    "def _no_lazy(name):\n    raise AttributeError(name)\n"
    "def t(mp):\n    E.__getattr__ = _no_lazy\n    mp.setattr(E, 'x', 1, raising=False)\n"
)


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(monkeypatch):\n    monkeypatch.setattr(E, 'x', 1, raising=False)\n",
    "from src.compute import etf as CE\ndef t(mp):\n    mp.setattr(CE, 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, True, raising=False)\n",
    "import src.data.macro\ndef t(mp):\n    mp.setattr(src.data.macro, 'x', 1, raising=False)\n",      # 無別名 import
    "import importlib\ndef t(mp):\n    M = importlib.import_module('src.data.stock')\n    mp.setattr(M, 'x', 1, raising=False)\n",
    "import importlib\ndef t(mp):\n    mp.setattr(importlib.import_module('src.services'), 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr(target='src.data.core.StockDataLoader', value=1, raising=False)\n",     # target= 字串形
    "from src.data import etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1, raising=False)\n",
    # SHOULD 4 型
    "import src.data.etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1, False)\n",                         # 第 4 位置參數
    "def t(mp):\n    mp.setattr('src.data.core.X', 1, False)\n",                                         # 字串目標第 3 位置
    "import src.data.etf as E\ndef t(mp):\n    F = E\n    mp.setattr(F, 'x', 1, raising=False)\n",      # 別名再賦值
    "import src.data.etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1, **{'raising': False})\n",         # **dict
    "import sys\ndef t(mp):\n    mp.setattr(sys.modules['src.data.etf'], 'x', 1, raising=False)\n",     # sys.modules
    "import sys\ndef t(mp):\n    M = sys.modules['src.data.etf']\n    mp.setattr(M, 'x', 1, raising=False)\n",
    # MUST：放行規則不可被繞
    "import src.data.etf as E\ndef t(mp):\n    E.__getattr__ = lambda n: None\n    mp.setattr(E, 'x', 1, raising=False)\n",  # 無效 lambda
    ("import src.data.etf as E\nimport src.data.macro as M\n"
     "def _no_lazy(name):\n    raise AttributeError(name)\n"
     "def t(mp):\n    M.__getattr__ = _no_lazy\n    mp.setattr(E, 'x', 1, raising=False)\n"),                  # 跨 barrel
    ("import src.data.etf as E\n"
     "def _no_lazy(name):\n    raise AttributeError(name)\n"
     "def t(mp):\n    mp.setattr(E, 'x', 1, raising=False)\n    E.__getattr__ = _no_lazy\n"),                   # 賦值在 setattr 之後
    ("import src.data.etf as E\n"
     "def _no_lazy(name):\n    raise AttributeError(name)\n"
     "def t(mp, orig):\n    E.__getattr__ = _no_lazy\n    E.__getattr__ = orig\n    mp.setattr(E, 'x', 1, raising=False)\n"),  # 之後又還原
    ("import src.data.etf as E\n"
     "def _ok(name):\n    return None\n"
     "def t(mp):\n    E.__getattr__ = _ok\n    mp.setattr(E, 'x', 1, raising=False)\n"),                         # 具名但不 raise
])
def test_injection_is_detected(snippet):
    assert find_violations(snippet), "注入違規樣式未被偵測 → 守衛失效"


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1)\n",                       # 無 raising=False
    "import src.compute.etf.etf_quality as Q\ndef t(mp):\n    mp.setattr(Q, 'x', 1, raising=False)\n",  # 子模組
    "def t(mp):\n    mp.setattr('src.compute.etf.etf_quality.compute_etf_quality', 1, raising=False)\n",  # 子模組字串路徑
    "import src.config as D\ndef t(mp):\n    mp.setattr(D, 'x', 1, raising=False)\n",                 # 非 barrel 的模組
    "import src.data.etf.etf_fetch as D\ndef t(mp):\n    mp.setattr(D, 'x', 1, raising=False)\n",   # 持有者子模組
    _NEUTRAL,                                                                                         # 正確的中和寫法（具名函式 raise AttributeError）
])
def test_clean_patterns_not_flagged(snippet):
    assert not find_violations(snippet)
