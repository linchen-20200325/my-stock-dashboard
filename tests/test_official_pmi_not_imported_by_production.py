"""tests/test_official_pmi_not_imported_by_production.py — 6100 PMI 四個新檔「尚未接線」的守衛：任何 production 檔都不得 import 它們。

背景：6100 PMI 的 L1 解析／存檔、L3 producer／reader 四個檔是**獨立落地、尚無任何 caller** 的元件；接線（CLI／workflow／UI）屬後續另案。
本守衛用 AST 判 `Import`／`ImportFrom`（含 `from src.data.macro import <模組>` 與相對 import），另擋「以字串動態載入」的精確模組路徑，
防止有人在未經批准的情況下把它們悄悄接進 production。

掃描範圍：repo 內所有 `.py`，**排除** `tests/`（頂層）、隱藏目錄、`__pycache__`、虛擬環境，以及這四個檔案自己（精確相對路徑）。
負控：對記憶體中構造的假原始碼與 tmp 假 repo，證明檢查函式「必判違規」（不改任何真檔）。

⚠️ **設計上限（下列繞過在靜態分析下無法判定；本守衛不宣稱涵蓋，以下是據實清單，不是免責）**：
1. **執行期組字串再載入**：`importlib.import_module("official_" + "pmi_csv")`、`f"{pkg}.{name}"`、`"".join([...])`、`str.format`、`%` 格式化——
   模組名到執行期才成形，AST 只看得到 `BinOp`／`JoinedStr`／`Call`，求值＝執行程式碼，故判不了。本守衛只抓「字串常數本身就是完整模組名／路徑／指令」的寫法。
2. **屬性轉發 barrel**：production 的 `__init__.py` 以 PEP 562 `__getattr__`＋動態名稱表懶載入子模組（名稱表若寫成完整字串常數會被抓到，若是拼出來的就抓不到）；
   純 `from pkg import *` 也一樣——萬用字元取到什麼，AST 無從得知（但若該 barrel 的 `__init__.py` 直接 import 了這四個模組，**那個 import 會被抓到**，因為 barrel 本身也是被掃的 production 檔）。
3. **非 Python 的呼叫路徑**：`.github/workflows/*.yml`、`.sh`、`Makefile`、文件、設定檔裡的 `python -m src.services.official_pmi_cache_producer` 或 `python scripts/...`
   不是 `.py`，本守衛不掃；`.py` 內的 `-m <模組>` 字串常數則有掃（見 `_EMBEDDED_CODE_STRING`）。這類路徑只能靠 code review 與 workflow 檔本身的變更審查，本守衛不宣稱涵蓋。
4. **被排除的位置**：頂層 `tests/`、隱藏目錄（`.xxx/`）、`__pycache__`、`node_modules`、`venv`、`site-packages` 名稱的任何層目錄（`EXCLUDED_ANY_DIRS`）不掃；
   production 若把真程式碼放進名叫 `venv`／`site-packages` 的目錄就會漏。這是為了避開第三方套件與暫存的刻意取捨；風險極小但非零（`test_the_scan_is_not_vacuous` 只確認掃描範圍夠大，並不約束這幾個目錄名）。
5. **非 `.py` 的載入路徑**：`.pyi`、`.pth`、`.ini`／`.cfg`／`pyproject` 的入口點設定（`console_scripts`）、notebook（`.ipynb`）；副檔名不是 `.py` 的檔一律不掃。
6. **編碼或混淆**：base64／rot13／`chr()` 拼接／`bytes` 拼接後解碼再載入——同 1，求值才知道。（直接寫成 `bytes` 常數的完整字串有掃；逸出序列如 `"\\x73rc"` 在 AST 裡已還原成原字串，所以同樣被抓。）
7. **只讀其原始碼再 `exec`**：`exec(open("src/services/official_pmi_cache_producer.py", encoding="utf-8").read())`——路徑字串常數有掃（`_PATH_MODULE_STRING`），但路徑若由 `Path(__file__).parent / name` 組出就判不了。
8. **未提到模組名的檔不 parse**：`scan_tree` 先看檔案文字有沒有任一模組名才解析（速度）；若檔案把名字拆開寫（同 1），整個檔會被略過。
9. **自身檔案以精確相對路徑排除**（`OWN_RELS`）：這四檔若被改名，守衛須同步更新，否則改名後的檔會被當成「別人」而判違規（fail closed，會紅燈提醒，不會漏）。
"""
from __future__ import annotations

import ast
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

MODULES = ("official_pmi_csv", "official_pmi_store", "official_pmi_cache_producer", "official_pmi_cache_fact_service")
OWN_RELS = frozenset({
    "src/data/macro/official_pmi_csv.py",
    "src/data/macro/official_pmi_store.py",
    "src/services/official_pmi_cache_producer.py",
    "src/services/official_pmi_cache_fact_service.py",
})
#: 只排除**頂層**的 tests 目錄（production 目錄裡若有叫 tests 的子目錄，仍照掃）。
EXCLUDED_TOP_DIRS = frozenset({"tests"})
EXCLUDED_ANY_DIRS = frozenset({"__pycache__", "node_modules", "venv", "site-packages"})
_MODULE_ALT = "|".join(MODULES)
#: 字串常數**整串**就是模組名：`"src.data.macro.official_pmi_csv"`、裸名 `"official_pmi_csv"`（barrel 名稱表／`__all__`）、相對寫法 `".official_pmi_csv"`（`import_module(".x", package=...)`）。
_DOTTED_MODULE_STRING = re.compile(r"\.*(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:" + _MODULE_ALT + r")")
#: 字串常數整串是檔案路徑：`"src/data/macro/official_pmi_csv.py"`（`runpy.run_path`／讀原始碼再 `exec`）。
_PATH_MODULE_STRING = re.compile(r"(?:[^\s/\\]+[/\\])*(?:" + _MODULE_ALT + r")\.py")
#: 字串常數**裡面含**可執行的載入片段：被 `exec`／`eval`／`compile` 的程式碼字串（`import x`／`from x import`／`__import__('x')`／`import_module('x')`）與命令列字串（`python -m x`）。
#: 純敘述（「這個檔和 official_pmi_csv 沒有關係」、只有點號路徑的文字提及）不會命中，因為要求前面有載入動詞或 `-m`。
_EMBEDDED_CODE_STRING = re.compile(
    r"(?:\bimport\s+|\bfrom\s+|(?<![\w-])-m\s+|__import__\(\s*['\"]|import_module\(\s*['\"])\.*(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:" + _MODULE_ALT + r")\b")


def import_violations(source: str) -> list[str]:
    """對一份原始碼回傳違規原因清單；空＝乾淨。判 Import／ImportFrom（含相對 import、late import）與精確的點號模組路徑字串。"""
    tree = ast.parse(source)
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if any(part in MODULES for part in alias.name.split(".")):
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if any(part in MODULES for part in module.split(".")):
                hits.append(f"from {'.' * node.level}{module} import ...")
            for alias in node.names:
                if alias.name in MODULES:
                    hits.append(f"from {'.' * node.level}{module} import {alias.name}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            text = node.value if isinstance(node.value, str) else node.value.decode("latin-1")
            if _DOTTED_MODULE_STRING.fullmatch(text):
                hits.append(f"string-module-path {text!r}")
            elif _PATH_MODULE_STRING.fullmatch(text):
                hits.append(f"string-module-file {text!r}")
            elif _EMBEDDED_CODE_STRING.search(text):
                hits.append(f"string-embedded-load {text[:80]!r}")
    return hits


def production_py_files(root: Path) -> list[str]:
    """repo 內所有 production `.py` 的相對路徑（POSIX 風格）；已排除頂層 tests／隱藏目錄／虛擬環境／__pycache__。"""
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        if rel_dir == Path("."):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDED_TOP_DIRS]
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in EXCLUDED_ANY_DIRS]
        for name in filenames:
            if name.endswith(".py"):
                found.append((rel_dir / name).as_posix())
    return sorted(found)


def scan_tree(root: Path) -> list[tuple[str, str]]:
    """→ [(相對路徑, 原因)]；空＝合規。檔案若提到任一模組名卻無法解析＝fail closed 判違規。"""
    hits: list[tuple[str, str]] = []
    for rel in production_py_files(root):
        if rel in OWN_RELS:
            continue
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        if not any(name in text for name in MODULES):      # 任何 import 都必然含模組名文字；沒提到＝不必 parse（速度）
            continue
        try:
            why = import_violations(text)
        except SyntaxError:
            hits.append((rel, "unparseable-but-mentions-module"))
            continue
        hits += [(rel, w) for w in why]
    return hits


# ═════════════════════════════════════════════════════════════════════
class TestRealRepo:
    def test_no_production_file_imports_the_official_pmi_modules(self):
        assert scan_tree(ROOT) == []

    def test_the_scan_is_not_vacuous(self):
        files = production_py_files(ROOT)
        assert len(files) > 100
        assert "app.py" in files and "app_ui2.py" in files
        assert any(f.startswith("src/") for f in files) and any(f.startswith("scripts/") for f in files)
        assert not any(f.startswith("tests/") for f in files)
        assert OWN_RELS <= set(files)                      # 四個自己的檔確實存在於掃描範圍內，只是被精確排除

    def test_the_four_own_files_exist(self):
        for rel in OWN_RELS:
            assert (ROOT / rel).is_file(), rel


class TestNegativeControls:
    """檢查函式必須「判得出違規」——否則上面的綠燈毫無意義。"""

    @pytest.mark.parametrize("source", [
        "import src.data.macro.official_pmi_csv",
        "import src.data.macro.official_pmi_csv as c",
        "import src.data.macro.official_pmi_store, os",
        "from src.data.macro import official_pmi_csv",
        "from src.data.macro import fetch_fred, official_pmi_store as s",
        "from src.data.macro.official_pmi_store import read_body",
        "from src.data.macro.official_pmi_csv import parse_pmi_csv",
        "from src.services.official_pmi_cache_producer import ingest",
        "from src.services import official_pmi_cache_fact_service",
        "from src.services.official_pmi_cache_fact_service import get_official_pmi_fact",
        "from . import official_pmi_csv",
        "from .official_pmi_csv import PmiRow",
        "from .. import official_pmi_cache_producer",
        "def f():\n    from src.services.official_pmi_cache_fact_service import get_official_pmi_fact\n    return get_official_pmi_fact",
        "class A:\n    def g(self):\n        import src.data.macro.official_pmi_store as s\n        return s",
        "try:\n    from src.services.official_pmi_cache_producer import ingest\nexcept ImportError:\n    ingest = None",
        "import importlib\nm = importlib.import_module('src.data.macro.official_pmi_csv')",
        "m = __import__('src.services.official_pmi_cache_producer')",
        # 其他以字串載入的寫法（`import_module`／`__import__` 的完整字串已在上面；這裡補相對、裸名、路徑、被 exec 的程式碼字串、命令列、bytes）
        "import importlib\nm = importlib.import_module('.official_pmi_csv', package='src.data.macro')",
        "import importlib\nm = importlib.import_module('official_pmi_store')",
        "_LAZY = {'parse_pmi_csv': 'official_pmi_csv'}",
        "__all__ = ['official_pmi_cache_fact_service']",
        "import runpy\nrunpy.run_path('src/services/official_pmi_cache_producer.py')",
        "src = open('src\\\\data\\\\macro\\\\official_pmi_csv.py', encoding='utf-8').read()",
        "exec('import src.data.macro.official_pmi_csv')",
        "exec('from src.services import official_pmi_cache_producer')",
        "eval(\"__import__('src.data.macro.official_pmi_store')\")",
        "code = \"import importlib; importlib.import_module('src.services.official_pmi_cache_fact_service')\"",
        "import subprocess\nsubprocess.run('python -m src.services.official_pmi_cache_producer --manual x', shell=True)",
        "cmd = ['python', '-m src.data.macro.official_pmi_csv']",
        "m = __import__(b'src.data.macro.official_pmi_csv'.decode())",
        "x = b'src.data.macro.official_pmi_csv'",
        "y = 'src.data.macro.official_pm\\x69_csv'",                       # 逸出序列在 AST 裡已還原成完整模組名
    ])
    def test_forms_that_must_be_flagged(self, source):
        assert import_violations(source) != []

    @pytest.mark.parametrize("source", [
        "import os\nfrom src.data.macro import fetch_fred",
        "from src.data.stock.official_cache_store import LedgerEntry",
        "x = 'official_pmi is only discussed in prose here'",
        '"""說明：這個檔和 official_pmi_csv 沒有關係（只是文字提及）。"""\nvalue = 1',
        "from src.data.macro import official_other_thing",
        "# import src.data.macro.official_pmi_csv  (commented out)\npass",
        # 純敘述（沒有載入動詞、沒有 -m、不是整串路徑）不得誤判
        "x = 'see src.data.macro.official_pmi_csv for details'",
        "x = 'the official_pmi_csv parser is not wired yet'",
        "x = 'official_pmi_csv.py is a file name mentioned in prose only'",
        '"""這個模組取代舊的 official_pmi_store 概念，但不 import 它。"""\nvalue = 1',
        "import subprocess\nsubprocess.run(['python', '-m', 'pytest'])",
        "cmd = 'python -m pytest tests/test_other.py'",
        "m = __import__('json')",
        "import importlib\nm = importlib.import_module('official_other_thing')",
        "x = 'some-m official_pmi_csv'",
    ])
    def test_forms_that_must_stay_clean(self, source):
        assert import_violations(source) == []

    def test_a_planted_fake_repo_is_caught_and_the_exclusions_hold(self, tmp_path):
        files = {
            "src/services/wired.py": "from src.services.official_pmi_cache_producer import ingest\n",       # 應被抓
            "scripts/late.py": "def f():\n    import src.data.macro.official_pmi_store\n",                     # 應被抓（late import）
            "app_x.py": "from src.data.macro import official_pmi_csv\n",                                       # 應被抓（根目錄 app*.py）
            "scripts/official_pmi_csv.py": "from src.data.macro import official_pmi_csv\n",                    # 同名但不是精確自身路徑 → 應被抓
            "src/services/broken.py": "def (:\n# official_pmi_csv\n",                                           # 語法錯誤且提到模組 → fail closed
            "tests/test_something.py": "from src.data.macro import official_pmi_csv\n",                       # 頂層 tests → 不掃
            "src/data/macro/official_pmi_csv.py": "from src.data.macro import official_pmi_csv\n",             # 精確自身路徑 → 排除
            ".hidden/x.py": "from src.data.macro import official_pmi_csv\n",                                   # 隱藏目錄 → 不掃
            "src/__pycache__/y.py": "from src.data.macro import official_pmi_csv\n",                          # __pycache__ → 不掃
            "src/clean.py": "import os\n",
        }
        for rel, text in files.items():
            p = tmp_path / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        flagged = sorted({rel for rel, _ in scan_tree(tmp_path)})
        assert flagged == ["app_x.py", "scripts/late.py", "scripts/official_pmi_csv.py", "src/services/broken.py", "src/services/wired.py"]

    def test_a_nested_directory_named_tests_inside_production_is_still_scanned(self, tmp_path):
        p = tmp_path / "src" / "tests" / "z.py"
        p.parent.mkdir(parents=True)
        p.write_text("import src.data.macro.official_pmi_csv\n", encoding="utf-8")
        assert [rel for rel, _ in scan_tree(tmp_path)] == ["src/tests/z.py"]


class TestDeclaredLimits:
    """設計上限不是假裝守得住：模組 docstring 列的繞過，守衛**確實**抓不到（AST 無法求值）。若哪天抓得到了，請把它從 docstring 清單移進守衛與負控。"""

    @pytest.mark.parametrize("source", [
        "import importlib\nm = importlib.import_module('official_' + 'pmi_csv')",                        # 字串拼接
        "import importlib\nname = 'official_pmi_' + 'csv'\nm = importlib.import_module(f'src.data.macro.{name}')",   # f-string 與變數
        "import importlib\nm = importlib.import_module('.'.join(['src', 'data', 'macro', 'official_pm' + 'i_csv']))",
        "from src.data.macro import *",                                                                   # 星號 import（取到什麼 AST 無從得知）
    ])
    def test_known_dynamic_forms_are_really_not_caught(self, source):
        assert import_violations(source) == []

    def test_the_limits_are_declared_in_the_module_docstring(self):
        doc = __doc__ or ""
        for needle in ("設計上限", "執行期組字串", "屬性轉發", "from pkg import *", "workflow", "EXCLUDED_ANY_DIRS", "OWN_RELS"):
            assert needle in doc, needle
