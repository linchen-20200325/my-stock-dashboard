"""【No-Fake 產品隔離守衛】產品程式（`src/**`、`shared/**`、`scripts/**`、`infra/**`、`mcp_server/**`、`app.py`、`app_ui2.py`）
**不得載入測試夾具**（客戶永久裁示 R23.177：產品零假資料；FAKE 夾具只存在於 `tests/fixtures/`）。

為什麼是 AST、不是字串 grep：
  - 註解不是程式（`shared/sector_flow_thresholds.py` 的註解提到 `tests/fixtures/…json` 是合法的說明文字，不會被誤報）；
  - 動態載入（`importlib.import_module`／`__import__`／`runpy`／`spec_from_file_location`／`exec`／`eval`）無法靠 grep 判斷，
    只能對「參數是否為可靜態證明的字面值」做判定。

判定（每一條都有對應的 mutation 負控，見 `test_guard_has_teeth_*`）：
  (A) 任何 `import tests…`／`from tests… import …`；
  (B) 任何字串常數（含 f-string 的字面片段）含 `tests/fixtures`／`tests.fixtures`／`ui2_scenarios`／`ui2_preview_feed`／`ui2_fake_`；
  (C) 任何識別字（名稱／屬性／import 別名）為 `fake_canonical`／`get_preview_page_vm`；
  (D) 動態載入呼叫：參數含 (B) 的字面值 → 違規；參數**非字面值**（變數／拼接／f-string）且不在已釘死的
      `_DYNAMIC_LOAD_ALLOWLIST`（檔案＋被呼叫者＋第一個參數的 `ast.unparse`）→ 違規（無法靜態證明它不載夾具）。
  (E) 執行期：乾淨子行程 import 全部 UI2 產品模組後，`sys.modules` 內**沒有任何** `tests*` 模組；且夾具來源模組在產品 package 內**不存在**。

⚠️ 本檔的負控字串一律是**測試內現編的字面**；結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import importlib.util
import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

#: 掃描根（目錄遞迴、單檔）。`tools/` 不在其中：它是開發工具、不被產品 import（見 `test_product_never_imports_tools_or_tests`）。
SCAN_DIRS = ("src", "shared", "scripts", "infra", "mcp_server")
SCAN_FILES = ("app.py", "app_ui2.py")

_FORBIDDEN_STR = ("tests/fixtures", "tests.fixtures", "ui2_scenarios", "ui2_preview_feed", "ui2_fake_")
_FORBIDDEN_NAMES = frozenset({"fake_canonical", "get_preview_page_vm"})
_DYNAMIC_TAILS = frozenset({"import_module", "__import__", "run_path", "run_module", "spec_from_file_location",
                            "spec_from_loader", "load_source", "exec", "eval"})

#: 既有、已逐一人工判讀為「不載夾具」的動態載入點（檔案 → {(callee tail, 第一個參數 unparse)}）。
#: 新增一筆＝要在 PR 描述說明為什麼它不可能載入夾具；改檔內寫法而使 unparse 變動＝守衛紅燈（要重新判讀）。
_DYNAMIC_LOAD_ALLOWLIST: dict[str, frozenset[tuple[str, str]]] = {
    "scripts/probe_tw_sources.py": frozenset({("import_module", "'scripts.update_sector_flow'")}),
    "src/ui/tabs/__init__.py": frozenset({("import_module", "f'.{_name}'")}),
    "src/ui/views/page_today.py": frozenset({("import_module", "_mod_name")}),
    "src/data/macro/leading_indicators.py": frozenset({("__import__", "'sys'")}),
    "src/data/proxy/proxy_helper.py": frozenset({("__import__", "'sys'")}),
}


def product_files() -> list[Path]:
    out: list[Path] = []
    for d in SCAN_DIRS:
        out += sorted((ROOT / d).rglob("*.py"))
    out += [ROOT / f for f in SCAN_FILES if (ROOT / f).exists()]
    return [p for p in out if "__pycache__" not in p.parts]


def _rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def _strings_of(node: ast.AST) -> list[str]:
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _callee_tail(call: ast.Call) -> str | None:
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def violations(source: str, rel: str) -> list[str]:
    """回傳違規描述清單（空＝乾淨）。`rel` 是相對 repo 根的 posix 路徑（用來查動態載入白名單）。"""
    tree = ast.parse(source)
    out: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "tests" or a.name.startswith("tests."):
                    out.append(f"{rel}:{n.lineno} import {a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level == 0 and (mod == "tests" or mod.startswith("tests.")):
                out.append(f"{rel}:{n.lineno} from {mod} import …")
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            hit = [f for f in _FORBIDDEN_STR if f in n.value]
            if hit:
                out.append(f"{rel}:{n.lineno} 字串含 {hit[0]!r}")
        ident = None
        if isinstance(n, ast.Name):
            ident = n.id
        elif isinstance(n, ast.Attribute):
            ident = n.attr
        elif isinstance(n, ast.alias):
            ident = n.name.split(".")[-1]
            if ident not in _FORBIDDEN_NAMES and n.asname in _FORBIDDEN_NAMES:
                ident = n.asname
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ident = n.name
        if ident in _FORBIDDEN_NAMES:
            out.append(f"{rel}:{getattr(n, 'lineno', 0)} 識別字 {ident}")
        if isinstance(n, ast.Call):
            tail = _callee_tail(n)
            if tail in _DYNAMIC_TAILS and n.args:
                arg0 = n.args[0]
                strs = _strings_of(n)
                if any(f in s for s in strs for f in _FORBIDDEN_STR) or any(
                        s == "tests" or s.startswith("tests/") or s.startswith("tests.") for s in strs):
                    out.append(f"{rel}:{n.lineno} 動態載入 {tail}() 參數指向 tests／夾具")
                elif tail in ("exec", "eval") or not isinstance(arg0, ast.Constant):
                    if (tail, ast.unparse(arg0)) not in _DYNAMIC_LOAD_ALLOWLIST.get(rel, frozenset()):
                        out.append(f"{rel}:{n.lineno} 動態載入 {tail}({ast.unparse(arg0)}) 非字面值且不在已判讀白名單")
    # sys.path 掛入 tests 目錄也算（讓產品能 `import fixtures`）
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and _callee_tail(n) in ("insert", "append", "extend") and "sys.path" in ast.unparse(n.func):
            if any(s == "tests" or s.endswith("/tests") or "tests/fixtures" in s for s in _strings_of(n)):
                out.append(f"{rel}:{n.lineno} sys.path 掛入 tests")
    return out


# ───────────────────────── 實檔
def test_scan_actually_covers_the_product_tree():
    files = product_files()
    rels = {_rel(p) for p in files}
    assert len(files) > 300, len(files)                                     # meta：不是掃到 0 個檔還說乾淨
    assert {"app_ui2.py", "app.py", "src/ui2/shell/app.py", "src/services/ui2/real_canonical.py",
            "shared/ui2_contract/pages.py", "scripts/probe_tw_sources.py"} <= rels


def test_product_has_no_fixture_loading_path():
    bad: list[str] = []
    for p in product_files():
        bad += violations(p.read_text(encoding="utf-8"), _rel(p))
    assert bad == [], "\n".join(bad)


def test_allowlist_entries_still_exist_exactly_and_nothing_else_is_dynamic():
    """白名單不得變成『過期的口袋』：每一筆都必須在對應檔案裡**真的存在**；且產品內所有（非字面值）動態載入點恰等於白名單。"""
    seen: dict[str, set[tuple[str, str]]] = {}
    for p in product_files():
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and _callee_tail(n) in _DYNAMIC_TAILS and n.args and not isinstance(n.args[0], ast.Constant):
                seen.setdefault(_rel(p), set()).add((_callee_tail(n), ast.unparse(n.args[0])))
            elif isinstance(n, ast.Call) and _callee_tail(n) == "__import__" and n.args and isinstance(n.args[0], ast.Constant):
                seen.setdefault(_rel(p), set()).add(("__import__", ast.unparse(n.args[0])))
            elif isinstance(n, ast.Call) and _callee_tail(n) == "import_module" and n.args and isinstance(n.args[0], ast.Constant):
                seen.setdefault(_rel(p), set()).add(("import_module", ast.unparse(n.args[0])))
    allow = {k: set(v) for k, v in _DYNAMIC_LOAD_ALLOWLIST.items()}
    assert seen == allow, {"only_in_code": {k: v - allow.get(k, set()) for k, v in seen.items() if v - allow.get(k, set())},
                           "only_in_allowlist": {k: v - seen.get(k, set()) for k, v in allow.items() if v - seen.get(k, set())}}


def test_product_never_imports_tools_or_tests():
    for p in product_files():
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            mods = []
            if isinstance(n, ast.Import):
                mods = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.level == 0:
                mods = [n.module or ""]
            for m in mods:
                assert m.split(".")[0] not in ("tests", "tools"), f"{_rel(p)}:{n.lineno} import {m}"


# ───────────────────────── 執行期（乾淨子行程）
_UI2_PACKAGES = ("src.ui2", "src.services.ui2", "shared.ui2_contract")


def _run_clean(code: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", "-c", code], cwd=str(ROOT), capture_output=True, text=True, timeout=180,
                          env={"PYTHONPATH": str(ROOT), "PATH": "", "HOME": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})


def test_runtime_importing_every_ui2_product_module_loads_no_tests_module_and_no_fixture_source_exists():
    code = textwrap.dedent(f"""
        import importlib, json, pkgutil, sys
        sys.path.insert(0, {str(ROOT)!r})          # `-I` 會忽略 PYTHONPATH／cwd，必須明示
        mods = []
        for pkg in {list(_UI2_PACKAGES)!r}:
            p = importlib.import_module(pkg)
            mods.append(pkg)
            for m in pkgutil.walk_packages(p.__path__, pkg + "."):
                importlib.import_module(m.name); mods.append(m.name)
        bad = sorted(m for m in sys.modules if m == "tests" or m.startswith("tests."))
        fixture_like = sorted(m for m in mods if any(x in m for x in ("preview_feed", "scenarios", "fake")))
        print(json.dumps({{"n": len(mods), "tests_modules": bad, "fixture_like": fixture_like}}))
    """)
    r = _run_clean(code)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got["n"] > 30, got
    assert got["tests_modules"] == [], got
    assert got["fixture_like"] == [], got


def test_fixture_source_modules_are_absent_from_the_product_packages():
    for name in ("src.services.ui2.preview_feed", "src.services.ui2.scenarios"):
        assert importlib.util.find_spec(name) is None, f"{name} 仍在產品 package 內（應只存在於 tests/fixtures/）"
    for rel in ("src/services/ui2/preview_feed.py", "src/services/ui2/scenarios.py"):
        assert not (ROOT / rel).exists(), rel


# ───────────────────────── teeth（mutation：每一種載入方式都必須被抓到）
_BASE = "x = 1\n"


@pytest.mark.parametrize("label,snippet", [
    ("import tests", "import tests\n"),
    ("import tests.fixtures.x as t", "import tests.fixtures.x as t\n"),
    ("from tests.fixtures.ui2_scenarios import S", "from tests.fixtures.ui2_scenarios import S\n"),
    ("from tests import uit_fakes", "from tests import uit_fakes\n"),
    ("from tests.fixtures import ui2_fake_harness as h", "from tests.fixtures import ui2_fake_harness as h\n"),
    ("__import__ literal", "m = __import__('tests.fixtures.ui2_scenarios')\n"),
    ("importlib literal", "import importlib\nm = importlib.import_module('tests.fixtures.ui2_scenarios')\n"),
    ("importlib concat", "import importlib\nn = 'tests.' + 'fx'\nm = importlib.import_module(n)\n"),
    ("importlib f-string", "import importlib\nm = importlib.import_module(f'tests.{y}')\n"),
    ("runpy path", "import runpy\nrunpy.run_path('tests/fixtures/ui2_fake_launcher.py')\n"),
    ("runpy variable", "import runpy\np = get()\nrunpy.run_path(p)\n"),
    ("spec_from_file_location", "import importlib.util as u\ns = u.spec_from_file_location('m', 'tests/fixtures/ui2_scenarios.py')\n"),
    ("exec of variable", "src = get()\nexec(src)\n"),
    ("eval of variable", "v = eval(expr)\n"),
    ("string path to fixture", "p = 'tests/fixtures/ui2_preview_feed.py'\n"),
    ("string dotted fixture", "m = 'tests.fixtures.ui2_scenarios'\n"),
    ("fixture name in string", "k = 'ui2_fake_harness'\n"),
    ("identifier fake_canonical", "def f(fake_canonical):\n    return fake_canonical\n"),
    ("identifier get_preview_page_vm attr", "import m\nm.get_preview_page_vm('p', 'cold')\n"),
    ("alias import of preview vm", "from a import b as get_preview_page_vm\n"),
    ("sys.path insert tests", "import sys\nsys.path.insert(0, 'tests')\n"),
    ("sys.path append fixtures", "import sys\nsys.path.append('/x/tests/fixtures')\n"),
])
def test_guard_has_teeth_snippets(label, snippet):
    assert violations(_BASE, "src/x.py") == []
    assert violations(_BASE + snippet, "src/x.py"), f"守衛沒抓到：{label}"


@pytest.mark.parametrize("target", ["src/ui2/shell/app.py", "app_ui2.py", "src/services/ui2/real_canonical.py", "shared/ui2_contract/pages.py"])
@pytest.mark.parametrize("snippet", [
    "\nfrom tests.fixtures.ui2_fake_harness import installed\n",
    "\nimport importlib as _il\n_il.import_module('tests.fixtures.ui2_scenarios')\n",
    "\n_X = 'tests/fixtures/ui2_preview_feed.py'\n",
])
def test_guard_has_teeth_on_real_product_files(target, snippet):
    src = (ROOT / target).read_text(encoding="utf-8")
    assert violations(src, target) == []
    assert violations(src + snippet, target) != []


def test_allowlisted_sites_are_not_a_blanket_pass():
    """白名單只對『這個檔＋這個呼叫＋這個參數』有效：同一個呼叫換檔、或換參數，都必須違規。"""
    snip = "import importlib\nm = importlib.import_module(_mod_name)\n"
    assert violations(snip, "src/ui/views/page_today.py") == []
    assert violations(snip, "src/ui2/shell/app.py") != []
    assert violations("import importlib\nm = importlib.import_module(other)\n", "src/ui/views/page_today.py") != []


def test_comments_and_docstrings_naming_the_folder_are_not_code_but_strings_are():
    assert violations("# see tests/fixtures/foo.json\nx = 1\n", "shared/x.py") == []          # 註解：合法說明文字
    assert violations('"""見 tests/fixtures/foo.json"""\nx = 1\n', "shared/x.py") != []          # docstring 是字串常數：產品不得在其中指向夾具
