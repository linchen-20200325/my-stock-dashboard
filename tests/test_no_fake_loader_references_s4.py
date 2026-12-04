"""【No-Fake S4-c】產品程式的「動態載入原語」與「指向 tests 目錄的路徑構造」守衛（補 `test_no_fake_in_product.py` 的盲區）。

既有守衛只看「呼叫」且只認少數函式名；QA 實測的繞法（別名、賦值、`getattr(importlib, …)`、`SourceFileLoader`、
`builtins.__dict__['__import__']`、`Path('tests')`、`'te'+'sts'` …）可以漏過。本檔改成**引用即違規**：

  (1) 產品檔只要**引用**（import／名稱／屬性／別名／被折疊後的字串常數）動態載入原語就違規——不論有沒有呼叫、有沒有改名、有沒有賦值。
      原語集合見 `_LOADER_NAMES`／`_LOADER_MODULES`。
  (2) 任何（可靜態折疊的）字串常數指向 tests 目錄就違規：`'tests'`、`'tests/…'`、`'…/tests/…'`、`'te'+'sts'`、`''.join(['te','sts'])`、
      `Path(...) / 'tests'`、`os.path.join('tests', …)`（後兩者的 `'tests'` 是字面常數，被 (2) 逮到）。
  (3) 例外只准走 `_LOADER_ALLOWLIST`／`_TESTS_PATH_ALLOWLIST`：逐檔、逐 token、逐條有理由；且測試要求「白名單恰等於產品現況」
      （不准有過期的口袋，也不准有沒登記的使用）。

日後處置（`exec`／`eval`／`find_spec` 等名稱是**純名稱比對**，不分語意）：若產品裡出現合法的同名非載入用法
（例如 pandas 的 `df.eval(...)`／`df.query(...)` 這類以屬性形式出現的 `eval`），本守衛會把該檔判為「引用 eval」。
處置方式只有一種：把該檔與 token（`eval`）加進 `_LOADER_ALLOWLIST`，**逐條寫理由**（為什麼這個 `eval` 不是載入原語、它的參數來源為何不可能指向 tests），
並讓「白名單恰等於現況」測試保持綠。**不得**因此放寬名稱集合或改成只看呼叫形態——那會把盲區原樣放回來。
目前產品樹沒有任何此類用法（實測 `exec`／`eval` 引用數為 0）。

靜態可及範圍之外（誠實揭露）：用 `chr()`／`reversed()`／環境變數／讀檔內容臨場拼出 `tests` 路徑或原語名稱，AST 看不到；
那一層由 `test_no_fake_in_product.py` 的執行期守衛（乾淨子行程 import 全部 UI2 產品模組後 `sys.modules` 無任何 `tests*`）補，
本檔不宣稱能擋。⚠️ 負控字串全是測試內現編字面；結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tests.test_no_fake_in_product import ROOT, product_files, _rel

#: 動態載入原語（被引用即違規）。`exec`／`eval` 也算（賦值給變數再呼叫會躲過「呼叫形態」判定）。
_LOADER_NAMES = frozenset({
    "importlib", "runpy", "__import__", "__builtins__", "builtins",
    "SourceFileLoader", "SourcelessFileLoader", "ExtensionFileLoader",
    "spec_from_file_location", "spec_from_loader", "module_from_spec", "find_spec",
    "import_module", "exec_module", "load_module", "load_source", "run_path", "run_module",
    "exec", "eval",
})
#: `import X`／`from X import …` 的模組根（出現即違規；`imp`／`pkgutil`／`zipimport` 沒有 Name 形態的歧義，只在 import 層擋）。
_LOADER_MODULES = frozenset({"importlib", "runpy", "builtins", "imp", "pkgutil", "zipimport"})

_TESTS_PATH = re.compile(r"^(?:\.{0,2}[/\\])?tests(?:[/\\]|$)|[/\\]tests(?:[/\\]|$)")

#: 逐檔逐 token 白名單（理由必寫）。token＝`_tokens_of` 產生的字串。
_LOADER_ALLOWLIST: dict[str, dict[str, str]] = {
    "scripts/probe_tw_sources.py": {
        "importlib": "診斷腳本以 import_module('scripts.update_sector_flow') 載入同 repo 的 scripts 模組（字面常數，不涉 tests）",
        "import_module": "`import_module('scripts.update_sector_flow')` 的呼叫端 token（與 importlib 同一個用法）",
    },
    "src/data/macro/leading_indicators.py": {
        "__import__": "`__import__('sys')`：取標準庫 sys 的字面用法（既有，守衛 test_no_fake_in_product 已逐條判讀）",
    },
    "src/data/proxy/proxy_helper.py": {
        "__import__": "`__import__('sys')`：取標準庫 sys 的字面用法（既有，已逐條判讀）",
    },
    "src/services/macro_fetch_orchestrator.py": {
        "importlib": "`import importlib as _il_li` 僅用於 `reload(leading_indicators)`（主執行緒一次性；非 import_module，且不載入任何以字串指定的模組）",
    },
    "src/ui/tabs/__init__.py": {
        "importlib": "Legacy UI（DEC-019 凍結）依檔名清單 `import_module(f'.{_name}')` 載入同 package 子模組",
        "import_module": "`importlib.import_module(f'.{_name}', __name__)` 相對名稱載入同 package 子模組（Legacy 凍結）",
        "find_spec": "`importlib.util.find_spec(f'.{name}', __name__)`：只問「同 package 內是否有此子模組」（相對名稱＋__name__；不載入、不涉 tests）",
    },
    "src/ui/views/page_today.py": {
        "importlib": "Legacy UI（DEC-019 凍結）以固定模組名表 `import_module(_mod_name)` 載入同 package 子模組",
        "import_module": "`import_module(_mod_name)` 的呼叫端 token；`_mod_name` 取自檔內固定模組名表（Legacy 凍結）",
    },
}
_TESTS_PATH_ALLOWLIST: dict[str, dict[str, str]] = {
    "scripts/audit_data_layer_references.py": {
        "path:tests": "稽核腳本的掃描根常數 `SCAN_ROOTS = (..., \"tests\")`：只讀取檔案做靜態稽核，不 import、不載入",
    },
}


# ───────────────────────── 字串折疊（可靜態得出的字面值才折）
def _fold(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _fold(node.left), _fold(node.right)
        return a + b if a is not None and b is not None else None
    if isinstance(node, ast.JoinedStr):
        parts = []
        for v in node.values:
            f = _fold(v)
            if f is None:
                return None
            parts.append(f)
        return "".join(parts)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "join"
            and len(node.args) == 1 and isinstance(node.args[0], (ast.List, ast.Tuple))):
        sep = _fold(node.func.value)
        items = [_fold(e) for e in node.args[0].elts]
        if sep is not None and all(i is not None for i in items):
            return sep.join(items)           # type: ignore[arg-type]
    return None


def _docstring_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for n in ast.walk(tree):
        if (isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)
                and isinstance(n.body[0].value.value, str)):
            ids.add(id(n.body[0].value))
    return ids


def _tokens_of(source: str) -> set[str]:
    """回傳此檔引用到的所有原語／tests 路徑 token（集合；不含行號，故白名單不怕行號漂移）。"""
    tree = ast.parse(source)
    doc = _docstring_ids(tree)
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in _LOADER_MODULES:
                    out.add(a.name.split(".")[0])
                last = a.name.split(".")[-1]
                if last in _LOADER_NAMES:
                    out.add(last)
        elif isinstance(n, ast.ImportFrom):
            root = (n.module or "").split(".")[0] if n.level == 0 else ""
            if root in _LOADER_MODULES:
                out.add(root)
            for a in n.names:
                if a.name in _LOADER_NAMES:
                    out.add(a.name)
        elif isinstance(n, ast.Name) and n.id in _LOADER_NAMES:
            out.add(n.id)
        elif isinstance(n, ast.Attribute) and n.attr in _LOADER_NAMES:
            out.add(n.attr)
        elif isinstance(n, ast.arg) and n.arg in _LOADER_NAMES:
            out.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name in _LOADER_NAMES:
            out.add(n.name)
        # 字串（含折疊後）：直接寫出原語名，或指向 tests 目錄
        if isinstance(n, (ast.Constant, ast.BinOp, ast.JoinedStr, ast.Call)) and id(n) not in doc:
            f = _fold(n)
            if f is None:
                continue
            head = f.split(".")[0]
            if f in _LOADER_NAMES:
                out.add(f)
            elif head in ("importlib", "runpy", "builtins"):
                out.add(head)
            if _TESTS_PATH.search(f):
                out.add(f"path:{f}")
    return out


def loader_violations(source: str, rel: str) -> list[str]:
    toks = _tokens_of(source)
    allow = set(_LOADER_ALLOWLIST.get(rel, {})) | set(_TESTS_PATH_ALLOWLIST.get(rel, {}))
    return sorted(f"{rel}: 引用 {t}" for t in toks - allow)


# ───────────────────────── 實檔
def test_scan_covers_the_product_tree_and_allowlist_is_exact():
    files = product_files()
    assert len(files) > 300                                    # meta：不是掃到 0 個檔還說乾淨
    seen: dict[str, set[str]] = {}
    for p in files:
        t = _tokens_of(p.read_text(encoding="utf-8"))
        if t:
            seen[_rel(p)] = t
    allow = {k: set(_LOADER_ALLOWLIST.get(k, {})) | set(_TESTS_PATH_ALLOWLIST.get(k, {}))
             for k in set(_LOADER_ALLOWLIST) | set(_TESTS_PATH_ALLOWLIST)}
    assert seen == allow, {"unregistered_use": {k: v - allow.get(k, set()) for k, v in seen.items() if v - allow.get(k, set())},
                           "stale_allowlist": {k: v - seen.get(k, set()) for k, v in allow.items() if v - seen.get(k, set())}}


def test_product_has_no_unregistered_loader_primitive_or_tests_path_reference():
    bad: list[str] = []
    for p in product_files():
        bad += loader_violations(p.read_text(encoding="utf-8"), _rel(p))
    assert bad == [], "\n".join(bad)


def test_every_allowlist_entry_has_a_reason():
    for table in (_LOADER_ALLOWLIST, _TESTS_PATH_ALLOWLIST):
        for rel, toks in table.items():
            assert (ROOT / rel).exists(), rel
            assert all(isinstance(r, str) and len(r) >= 8 for r in toks.values()), (rel, toks)


# ───────────────────────── teeth：QA 實測繞法與其變形（每一種都必須轉紅）
_CLEAN = "x = 1\n"


@pytest.mark.parametrize("label,snippet", [
    ("alias import_module", "import importlib as x\nx.import_module(n)\n"),
    ("assigned import_module", "import importlib\nf = importlib.import_module\nf('a')\n"),
    ("getattr(importlib)", "import importlib\ngetattr(importlib, 'import_module')(n)\n"),
    ("from importlib import import_module", "from importlib import import_module as g\ng(n)\n"),
    ("runpy", "import runpy\nrunpy.run_path(p)\n"),
    ("from runpy import run_module", "from runpy import run_module\n"),
    ("SourceFileLoader", "from importlib.machinery import SourceFileLoader\nSourceFileLoader('m', p).load_module()\n"),
    ("spec_from_file_location via util alias", "import importlib.util as u\nu.spec_from_file_location('m', p)\n"),
    ("builtins.__dict__['__import__']", "import builtins\nbuiltins.__dict__['__import__']('x')\n"),
    ("__import__ assigned", "f = __import__\nf('x')\n"),
    ("__builtins__ getattr concat", "getattr(__builtins__, '__imp' + 'ort__')('x')\n"),
    ("sys.modules string", "import sys\nm = sys.modules['importlib']\n"),
    ("sys.modules concat string", "import sys\nm = sys.modules['import' + 'lib']\n"),
    ("exec assigned", "g = exec\ng(src)\n"),
    ("eval assigned", "g = eval\n"),
    ("import imp", "import imp\n"),
    ("import pkgutil", "import pkgutil\n"),
    ("Path('tests')", "from pathlib import Path\np = Path('tests')\n"),
    ("Path / 'tests'", "from pathlib import Path\np = Path(__file__).parent.parent / 'tests'\n"),
    ("os.path.join('tests', …)", "import os\np = os.path.join('tests', 'fixtures')\n"),
    ("'te'+'sts'", "p = 'te' + 'sts'\n"),
    ("implicit concat 'te' 'sts'", "p = ('te' 'sts')\n"),
    ("''.join(['te','sts'])", "p = ''.join(['te', 'sts'])\n"),
    ("'/'.join(['a','tests','b'])", "p = '/'.join(['a', 'tests', 'b'])\n"),
    ("f-string literal tests path", "p = f'tests/fixtures'\n"),
    ("'./tests/x'", "p = './tests/x.py'\n"),
    ("'../tests'", "p = '../tests'\n"),
    ("abs path .../tests/...", "p = '/repo/tests/fixtures/x'\n"),
])
def test_loader_guard_has_teeth_on_qa_bypasses(label, snippet):
    assert loader_violations(_CLEAN, "src/x.py") == []
    assert loader_violations(_CLEAN + snippet, "src/x.py"), f"守衛沒抓到：{label}"


def test_docstrings_and_comments_are_not_code():
    assert loader_violations('"""importlib 與 tests/fixtures 是文件字"""\nx = 1\n# import importlib\n# Path("tests")\n', "src/x.py") == []
    assert loader_violations("def f():\n    '''見 tests/test_x.py'''\n    return 1\n", "src/x.py") == []


def test_non_tests_lookalikes_are_not_flagged():
    for s in ("x = 'latest/data'\n", "x = 'contests'\n", "x = 'tests_total'\n", "x = 'attests/ok'\n"):
        assert loader_violations(s, "src/x.py") == [], s


@pytest.mark.parametrize("target", sorted(set(_LOADER_ALLOWLIST) | set(_TESTS_PATH_ALLOWLIST)))
def test_allowlisted_files_are_not_a_blanket_pass(target):
    src = (ROOT / target).read_text(encoding="utf-8")
    assert loader_violations(src, target) == []
    for extra in ("\nimport runpy\n", "\nfrom importlib.machinery import SourceFileLoader\n",
                  "\n_P = 'te' + 'sts/fixtures'\n", "\n_f = __builtins__\n"):
        # 白名單檔本來就含的 token（例如 `__import__`）再多一種新原語／tests 路徑，仍必須違規
        assert loader_violations(src + extra, target), (target, extra)


@pytest.mark.parametrize("target", ["src/ui2/shell/app.py", "app_ui2.py", "src/services/ui2/real_canonical.py",
                                    "shared/ui2_contract/pages.py", "src/services/ui2/vm_common.py"])
@pytest.mark.parametrize("snippet", [
    "\nimport importlib as _z\n_z.import_module('x')\n", "\n_f = __import__\n", "\n_p = 'te' + 'sts'\n",
    "\nimport runpy\n", "\nfrom pathlib import Path as _P\n_q = _P('tests')\n",
])
def test_loader_guard_has_teeth_on_real_product_files(target, snippet):
    src = (ROOT / target).read_text(encoding="utf-8")
    assert loader_violations(src, target) == []
    assert loader_violations(src + snippet, target) != []
