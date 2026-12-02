"""tests/test_twse_openapi_no_production_caller.py — R23.159 官方 OpenAPI 最小轉接的「零 production caller」與範圍守衛。

客戶核准的只有「官方 API 取得方向及單次合法真資料讀取」；永久排程／常駐 producer／公開／持久保存／歷史用途／正式 caller＝HOLD。
本檔以 AST＋純文字雙掃描鎖死：除 `twse_openapi_client.py`／`twse_market_day.py` 本身外，**任何 production 檔**
（`src`／`shared`／`scripts`／`infra`／`mcp_server`／`tools`、repo 根 `*.py*`、workflows）都不得引用它們；兩檔不得走
barrel／`@monitored`／快取／落盤；新檔不得含既有 production 文字守衛所禁的識別字。
負控：對 tmp 根餵入各種假 caller 變體，證明守衛「必紅」（不改真檔）。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CLIENT_REL = "src/data/stock/twse_openapi_client.py"
PARSER_REL = "src/data/stock/twse_market_day.py"
OWN = frozenset({CLIENT_REL, PARSER_REL})
MODULE_NAMES = ("twse_openapi_client", "twse_market_day")
#: 專屬符號也不准出現在別的 production 檔（避免「不 import 但複製貼上用法」）。
#: ⚠️ 不掃端點主機／端點名稱：既有舊鏈（`leading_indicators`／`twse_holiday_fetcher`…）本來就合法出現 `openapi.twse.com.tw`，
#: 掃它只會誤報；本守衛要鎖的是「這兩個新模組沒有被接線」。
#: `MI_5MINS_HIST` 在 origin/main 的 src／scripts／tools／app.py／app_ui2.py／.github 命中 0（`FMTQIK` 與主機名舊鏈合法出現，故不加）。
EXTRA_TOKENS = ("fetch_endpoint", "pair_facts_and_ohlc", "TwseMarketDayResult", "OpenApiFetch", "parse_mi_5mins_hist", "result_from_fetch",
                "MI_5MINS_HIST")
PRODUCTION_DIRS = ("src", "shared", "scripts", "infra", "mcp_server", "tools")


def production_files(root: Path) -> list[tuple[str, Path]]:
    found: dict[str, Path] = {}
    for base in PRODUCTION_DIRS:
        d = root / base
        if d.is_dir():
            for p in d.rglob("*.py"):
                if p.is_file():
                    found[p.relative_to(root).as_posix()] = p
    for p in root.glob("*.py*"):
        if p.is_file():
            found[p.relative_to(root).as_posix()] = p
    return sorted(found.items())


def _import_targets(tree: ast.AST) -> list[str]:
    out: list[str] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mod = ("." * n.level) + (n.module or "")
            out.append(mod)
            out += [f"{mod}.{a.name}" for a in n.names]
    return out


def scan_callers(root: Path) -> list[tuple[str, str]]:
    """→ [(repo 相對路徑, 原因)]；空＝合規。AST（import 節點）＋純文字（模組名／專屬符號／端點主機）雙掃描。"""
    hits: list[tuple[str, str]] = []
    for rel, path in production_files(root):
        if rel in OWN:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for name in MODULE_NAMES + EXTRA_TOKENS:
            if name in text:
                hits.append((rel, f"text:{name}"))
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for tgt in _import_targets(tree):
            if any(name in tgt for name in MODULE_NAMES):
                hits.append((rel, f"import:{tgt}"))
    return hits


def scan_non_python(root: Path) -> list[str]:
    """workflows、export 腳本等非 .py 檔的純文字掃描。"""
    hits = []
    paths = [p for p in (root / ".github" / "workflows").glob("*") if p.is_file()] if (root / ".github" / "workflows").is_dir() else []
    for extra in ("scripts/export_stock_db.py", "requirements.txt", "Dockerfile", "Makefile"):
        if (root / extra).is_file():
            paths.append(root / extra)
    for p in paths:
        text = p.read_text(encoding="utf-8", errors="replace")
        if any(name in text for name in MODULE_NAMES + EXTRA_TOKENS):
            hits.append(p.relative_to(root).as_posix())
    return hits


def _mk_root(tmp_path: Path, files: dict[str, str]) -> Path:
    root = tmp_path / "fakeroot"
    root.mkdir(parents=True, exist_ok=True)
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


# ═════════════════════ 真 repo ═════════════════════
class TestRealRepoHasNoProductionCaller:
    def test_both_files_exist_where_the_guard_expects_them(self):
        assert (ROOT / CLIENT_REL).is_file() and (ROOT / PARSER_REL).is_file()

    def test_no_production_file_references_either_module(self):
        assert scan_callers(ROOT) == []

    def test_workflows_and_scripts_do_not_reference_them(self):
        assert scan_non_python(ROOT) == []

    def test_not_exported_through_the_stock_barrel(self):
        init = (ROOT / "src/data/stock/__init__.py").read_text(encoding="utf-8")
        assert not any(n in init for n in MODULE_NAMES)
        import src.data.stock as pkg
        for name in ("fetch_endpoint", "parse_fmtqik", "parse_mi_5mins_hist", "pair_facts_and_ohlc", "OpenApiFetch"):
            with pytest.raises(AttributeError):
                getattr(pkg, name)

    def test_no_other_data_module_imports_from_them_by_ast(self):
        for rel, path in production_files(ROOT):
            if rel in OWN:
                continue
            for tgt in _import_targets(ast.parse(path.read_text(encoding="utf-8", errors="replace"))):
                assert not any(n in tgt for n in MODULE_NAMES), (rel, tgt)


# ═════════════════════ 負控：守衛必須有牙 ═════════════════════
class TestGuardHasTeeth:
    def test_clean_tmp_root_is_compliant(self, tmp_path):
        assert scan_callers(_mk_root(tmp_path, {"src/a.py": "x = 1\n", CLIENT_REL: "fetch_endpoint = 1\n", PARSER_REL: "twse_market_day = 1\n"})) == []

    @pytest.mark.parametrize("label,files", [
        ("abs_from_import_client", {"src/x.py": "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}),
        ("abs_from_import_parser", {"src/x.py": "from src.data.stock.twse_market_day import parse_fmtqik\n"}),
        ("import_module", {"src/x.py": "import src.data.stock.twse_market_day as m\n"}),
        ("from_package_import_module", {"src/x.py": "from src.data.stock import twse_openapi_client\n"}),
        ("relative_import", {"src/data/stock/other.py": "from . import twse_market_day\n"}),
        ("relative_from_import", {"src/data/stock/other.py": "from .twse_openapi_client import fetch_endpoint\n"}),
        ("late_import_in_function", {"src/x.py": "def f():\n    from src.data.stock.twse_market_day import parse_fmtqik\n    return parse_fmtqik\n"}),
        ("importlib_string", {"src/x.py": "import importlib\nimportlib.import_module('src.data.stock.twse_openapi_client')\n"}),
        ("barrel_registers_it", {"src/data/stock/__init__.py": "from . import twse_market_day\n"}),
        ("in_shared", {"shared/x.py": "x = 'twse_openapi_client'\n"}),
        ("in_scripts", {"scripts/run.py": "from src.data.stock.twse_market_day import parse_fmtqik\n"}),
        ("in_infra", {"infra/x.py": "y = 'twse_market_day'\n"}),
        ("in_mcp_server", {"mcp_server/x.py": "import twse_market_day\n"}),
        ("in_tools", {"tools/x.py": "# twse_openapi_client\n"}),
        ("in_root_app_py", {"app.py": "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}),
        ("in_root_app_ui2_py", {"app_ui2.py": "import src.data.stock.twse_market_day\n"}),
        ("in_root_py_bak", {"app.py.bak": "twse_market_day\n"}),
        ("copy_pasted_symbol_only", {"src/x.py": "def g(r):\n    return pair_facts_and_ohlc(r, r)\n"}),
        ("copy_pasted_endpoint_name_mi_5mins_hist", {"src/x.py": "NAME = 'MI_5MINS_HIST'\n"}),
        ("copy_pasted_other_symbol", {"src/x.py": "r = result_from_fetch(f, today=t)\n"}),
        ("duplicate_copy_of_own_file_elsewhere", {"src/other/twse_market_day.py": "x = 1\n"}),
        ("own_name_but_wrong_dir", {"src/data/twse_openapi_client.py": "fetch_endpoint = 1\n"}),
    ])
    def test_fake_caller_turns_red(self, tmp_path, label, files):
        root = _mk_root(tmp_path, files)
        hits = scan_callers(root)
        if label == "duplicate_copy_of_own_file_elsewhere":
            # 內容無引用字樣，但「同名檔在別處」本身不是 import；真正的防線是路徑精確等於 OWN 才豁免 → 以文字內容為準
            assert hits == []
            root2 = _mk_root(tmp_path / "b", {"src/other/twse_market_day.py": "fetch_endpoint = 1\n"})
            assert scan_callers(root2) != []
        else:
            assert hits != [], label

    def test_non_python_reference_turns_red(self, tmp_path):
        root = _mk_root(tmp_path, {".github/workflows/x.yml": "run: python -c 'import src.data.stock.twse_market_day'\n"})
        assert scan_non_python(root) == [".github/workflows/x.yml"]
        root2 = _mk_root(tmp_path / "b", {"scripts/export_stock_db.py": "x = 'twse_openapi_client'\n"})
        assert scan_non_python(root2) == ["scripts/export_stock_db.py"]

    def test_exemption_is_only_for_the_exact_two_paths(self, tmp_path):
        body = "import twse_market_day\nfetch_endpoint = 1\n"
        assert scan_callers(_mk_root(tmp_path, {CLIENT_REL: body, PARSER_REL: body})) == []
        assert scan_callers(_mk_root(tmp_path / "b", {"src/data/stock/twse_openapi_client2.py": body})) != []
        assert scan_callers(_mk_root(tmp_path / "c", {"tests_like/twse_market_day.py": body})) == []   # 非 production 目錄不掃（tests 本身會引用）


# ═════════════════════ 範圍／用語守衛（兩個新檔本身） ═════════════════════
def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _code_identifiers(rel: str) -> set[str]:
    """程式碼（非 docstring／註解）裡出現的識別字：Name.id、Attribute.attr、import 的名稱與別名。"""
    out: set[str] = set()
    for n in ast.walk(ast.parse(_src(rel))):
        if isinstance(n, ast.Name):
            out.add(n.id)
        elif isinstance(n, ast.Attribute):
            out.add(n.attr)
        elif isinstance(n, ast.alias):
            out |= {n.name, n.asname or n.name}
    return out


class TestScopeOfTheTwoFiles:
    def test_banned_identifiers_of_the_existing_production_text_guards(self):
        # ⚠️ 不在本檔寫出 market-wired 守衛的識別字面值（該守衛限制 tests 端引用位置）；那一組改由下一個測試直接重用其 scanner。
        banned = ("run_local_lookup", "stock_local_lookup_service", "UI2_LOCAL_OHLCV_DIR", "UI2_LOCAL_FINMIND")
        for rel in OWN:
            text = _src(rel)
            for b in banned:
                assert b not in text, (rel, b)

    def test_existing_text_guard_scanners_stay_green_with_the_new_files_present(self):
        # 直接重用既有 scan_production（不放寬、不新增白名單）
        # （另一個 market-wired 守衛由它自己的測試檔掃描 production，包含這兩個新檔；不在本檔 import 它，因為該守衛限制 tests 端的引用位置）
        from tests.test_stock_local_lookup_service import scan_production as scan_local
        assert scan_local(ROOT) == []

    @pytest.mark.parametrize("rel", sorted(OWN))
    def test_no_ui_streamlit_pandas_or_proxy_imports(self, rel):
        mods = set()
        for n in ast.walk(ast.parse(_src(rel))):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        assert not {m.split(".")[0] for m in mods} & {"streamlit", "pandas", "numpy"}, mods
        assert not [m for m in mods if any(w in m for w in ("proxy", "src.ui", "src.services", "src.compute", "src.data.core"))], mods
        used = _code_identifiers(rel)
        assert not used & {"fetch_url", "proxy_helper", "build_unverified_proxy_session"}, used

    @pytest.mark.parametrize("rel", sorted(OWN))
    def test_no_print_no_file_io_no_monitored_no_cache(self, rel):
        tree = ast.parse(_src(rel))
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not names & {"print", "open"}
        deco = {ast.unparse(d) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for d in n.decorator_list}
        assert not [d for d in deco if any(w in d for w in ("monitored", "cache"))], deco
        used = _code_identifiers(rel)
        assert not used & {"monitored", "cache_data", "cache_resource", "lru_cache", "cache", "to_parquet", "write_text", "write_bytes"}, used
        strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 200}
        assert not [x for x in strings if "data_cache" in x or x.endswith(".parquet")], strings

    def test_allowed_import_sets(self):
        def mods(rel):
            out = set()
            for n in ast.walk(ast.parse(_src(rel))):
                if isinstance(n, ast.Import):
                    out |= {a.name for a in n.names}
                elif isinstance(n, ast.ImportFrom):
                    out.add(n.module or "")
            return out
        assert mods(CLIENT_REL) == {"__future__", "time", "dataclasses", "datetime", "typing", "shared.fail_cooldown",
                                    "src.data.stock.twse_market_day", "requests"}
        assert mods(PARSER_REL) == {"__future__", "json", "math", "re", "dataclasses", "datetime", "typing", "shared.roc_calendar"}

    def test_fixtures_are_not_placed_under_src_or_shared(self):
        for base in ("src", "shared"):
            for p in (ROOT / base).rglob("*"):
                if p.is_file() and any(k in p.name.lower() for k in ("fmtqik", "mi_5mins", "twse_openapi_fixture", "twse_market_day_fixture")):
                    pytest.fail(f"fixture 不得放在 production 目錄：{p}")

    def test_no_synthetic_or_cached_historical_values_are_baked_into_production_files(self):
        # 兩個 production 檔不含任何具體資料日（民國 7 碼日期或西元日期字面值）
        import re
        for rel in OWN:
            text = _src(rel)
            assert re.search(r"\b11[0-9]{5}\b", text) is None, rel
            assert re.search(r"\b20(2[0-9])-[01][0-9]-[0-3][0-9]\b", text) is None, rel
