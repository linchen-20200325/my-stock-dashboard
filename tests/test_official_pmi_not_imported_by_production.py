"""tests/test_official_pmi_not_imported_by_production.py — 6100 PMI 四個新檔「尚未接線」的守衛：任何 production 檔都不得 import 它們。

背景：6100 PMI 的 L1 解析／存檔、L3 producer／reader 四個檔是**獨立落地、尚無任何 caller** 的元件；接線（CLI／workflow／UI）屬後續另案。
本守衛用 AST 判 `Import`／`ImportFrom`（含 `from src.data.macro import <模組>` 與相對 import），另擋「以字串動態載入」的精確模組路徑，
防止有人在未經批准的情況下把它們悄悄接進 production。

掃描範圍：repo 內所有 `.py`，**排除** `tests/`（頂層）、隱藏目錄、`__pycache__`、虛擬環境，以及這四個檔案自己（精確相對路徑）。
負控：對記憶體中構造的假原始碼與 tmp 假 repo，證明檢查函式「必判違規」（不改任何真檔）。

⚠️ 本守衛不涵蓋：`from <package> import *`（萬用字元無法從 AST 得知取到什麼）、執行期組字串再載入、barrel 的屬性轉發。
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
_DOTTED_MODULE_STRING = re.compile(r"(?:[A-Za-z_][A-Za-z0-9_]*\.)*(?:" + "|".join(MODULES) + r")")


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
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _DOTTED_MODULE_STRING.fullmatch(node.value):
            hits.append(f"string-module-path {node.value!r}")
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
