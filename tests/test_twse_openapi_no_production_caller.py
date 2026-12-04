"""tests/test_twse_openapi_no_production_caller.py — R23.159 官方 OpenAPI 最小轉接的「單一核准 caller」與範圍守衛。

R23.159：客戶核准的只有「官方 API 取得方向及單次合法真資料讀取」；永久排程／常駐 producer／公開／持久保存／歷史用途／正式 caller＝HOLD。
**R23.162（客戶 c7352046385「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外…」）：精確放行恰一個 production caller——
`src/services/official_market_day_service.py`（L3 薄服務）**。原「零 caller」守衛因此改為「**恰一個核准 caller＋AST 形狀鎖**」：
- 除兩個 L1 檔本身與**那一個核准 caller** 外，任何 production 檔（`src`／`shared`／`scripts`／`infra`／`mcp_server`／`tools`、repo 根 `*.py*`、workflows）
  都不得引用它們（模組名與專屬符號文字掃描、AST import 掃描——**一字未放寬**；`EXTRA_TOKENS` 含 `MI_5MINS_HIST` 仍擋住其他所有檔）；
- 核准 caller 的形狀被鎖死：只能 import 白名單名稱、只能**恰兩次**呼叫 `fetch_endpoint`（各以 `ENDPOINT_FMTQIK`／`ENDPOINT_MI_5MINS_HIST` 為唯一位置參數、零 keyword）、
  只能**恰兩次**呼叫 `result_from_fetch`、**恰一次**呼叫 `pair_facts_and_ohlc`（O-1b；客戶 r19 c7396754377 核准兩端點各 1 請求、總 2 次；**精確差額**，其餘一字未放寬），
  不得出現第三個端點／`url_mi_5mins`／`indexohlcrow` 等字樣，不得 import streamlit／pandas／proxy 或碰檔案／print；
- 核准 caller 本身只能被 `app_ui2.py`（精確路徑）引用；其餘 production 檔一律不得提到它。
兩個 L1 檔仍不得走 barrel／`@monitored`／快取／落盤；新檔不得含既有 production 文字守衛所禁的識別字。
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
#: R23.162：**唯一**核准的 production caller（精確路徑；同名檔在別處＝違規）。
APPROVED_CALLER_REL = "src/services/official_market_day_service.py"
#: 核准 caller 只能被這個檔引用（精確路徑）。
APPROVED_CALLER_IMPORTER_REL = "app_ui2.py"
APPROVED_CALLER_TOKENS = ("official_market_day_service", "run_official_market_day")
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
        if rel in OWN or rel == APPROVED_CALLER_REL:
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
class TestRealRepoHasExactlyOneApprovedCaller:
    def test_both_files_exist_where_the_guard_expects_them(self):
        assert (ROOT / CLIENT_REL).is_file() and (ROOT / PARSER_REL).is_file()
        assert (ROOT / APPROVED_CALLER_REL).is_file()

    def test_no_production_file_other_than_the_approved_caller_references_either_module(self):
        assert scan_callers(ROOT) == []

    def test_the_approved_caller_really_is_the_one_and_only_importer(self):
        """守衛空轉防線：核准 caller 真的 import 了兩個 L1 模組；且除它與兩個 L1 檔外沒有任何 production 檔 import 它們（AST）。"""
        importers = []
        for rel, path in production_files(ROOT):
            if rel in OWN:
                continue
            tgts = _import_targets(ast.parse(path.read_text(encoding="utf-8", errors="replace")))
            if any(n in t for t in tgts for n in MODULE_NAMES):
                importers.append(rel)
        assert importers == [APPROVED_CALLER_REL]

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
            if rel in OWN or rel == APPROVED_CALLER_REL:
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

    def test_the_approved_caller_exemption_is_only_for_its_exact_path(self, tmp_path):
        body = "from src.data.stock.twse_openapi_client import fetch_endpoint\nfetch_endpoint('fmtqik')\n"
        assert scan_callers(_mk_root(tmp_path, {APPROVED_CALLER_REL: body})) == []
        for i, other in enumerate(("src/services/official_market_day_service2.py", "src/services/ui2/official_market_day_service.py",
                                   "src/official_market_day_service.py", "scripts/official_market_day_service.py")):
            assert scan_callers(_mk_root(tmp_path / f"o{i}", {other: body})) != [], other

    @pytest.mark.parametrize("label,files", [
        ("a_second_caller_next_to_the_approved_one", {APPROVED_CALLER_REL: "x = 1\n", "src/services/other_caller.py": "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}),
        ("a_view_calls_the_l1_directly", {APPROVED_CALLER_REL: "x = 1\n", "src/ui2/views/market.py": "from src.data.stock import twse_openapi_client\n"}),
        ("shell_imports_the_parser", {APPROVED_CALLER_REL: "x = 1\n", "src/ui2/shell/app.py": "import src.data.stock.twse_market_day as m\n"}),
        ("app_ui2_copies_the_symbol", {APPROVED_CALLER_REL: "x = 1\n", "app_ui2.py": "r = result_from_fetch(f, today=t)\n"}),
        ("another_file_names_the_second_endpoint", {APPROVED_CALLER_REL: "x = 1\n", "src/services/x.py": "NAME = 'MI_5MINS_HIST'\n"}),
    ])
    def test_a_second_caller_turns_red_even_with_the_approved_one_present(self, tmp_path, label, files):
        assert scan_callers(_mk_root(tmp_path, files)) != [], label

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


# ═════════════════════ R23.162：核准 caller 的 AST 形狀鎖 ═════════════════════
#: 核准 caller 允許的 import（模組 → 名稱集合；只准 `from X import a, b`，⛔ `import X`／萬用字元／別名／相對 import）。
APPROVED_CALLER_IMPORTS: dict[str, frozenset[str]] = {
    "src.data.stock.twse_market_day": frozenset({"ENDPOINT_FMTQIK", "ENDPOINT_MI_5MINS_HIST", "STATE_FETCH_FAILED", "STATE_NO_DATA", "STATE_OK",
                                                 "TwseMarketDayResult", "pair_facts_and_ohlc", "result_from_fetch"}),
    "src.data.stock.twse_openapi_client": frozenset({"COOLDOWN_MAX_SECONDS", "ERR_REJECTED", "fetch_endpoint"}),   # 前兩個是常數（L1 冷卻上限、當日停止的失敗短碼），非呼叫點
}
#: 核准 caller 的任何位置（含 docstring／註解）都不得出現：開高低收端點的 URL 常數與列型別（L3 只經 `fetch_endpoint`／`result_from_fetch`／`pair_facts_and_ohlc` 取得）、既有本機查詢服務的識別字、落盤字樣。大小寫不拘。
#: O-1b（r19）精確差額：原清單的 `mi_5mins`／`pair_facts_and_ohlc`／`parse_mi_5mins_hist` 三項移除（兩端點與配對現屬核准範圍）；其餘一項未動。
#: `parse_mi_5mins_hist` 的禁令**不是**消失而是改由 AST 層維持：不在 import 白名單（import_name_not_allowed）且列入 `APPROVED_CALLER_BANNED_NAMES`（任何 Name／Attribute 取用都紅）。
APPROVED_CALLER_FORBIDDEN_TEXT = ("indexohlcrow", "url_mi_5mins",
                                  "run_local_lookup", "stock_local_lookup_service", "ui2_local_ohlcv_dir", "ui2_local_finmind",
                                  "data_cache", "to_parquet", "read_csv")
#: 即使不在 import 白名單也要在 AST 層直接禁止的名稱（Name／Attribute 取用）；O-1b 之後唯一需要這層的是 `parse_mi_5mins_hist`（見上）與 L1 的列型別／網址常數。
APPROVED_CALLER_BANNED_NAMES = frozenset({"parse_mi_5mins_hist", "parse_fmtqik", "parse_market_day", "IndexOhlcRow", "URL_MI_5MINS_HIST", "ALLOWED_URLS"})
#: 核准的兩個 `fetch_endpoint` 呼叫：恰這兩個端點常數各一次（以排序後的名稱比對）。
APPROVED_FETCH_ENDPOINT_ARGS = ("ENDPOINT_FMTQIK", "ENDPOINT_MI_5MINS_HIST")
APPROVED_CALLER_BANNED_IMPORT_ROOTS = frozenset({"streamlit", "pandas", "numpy", "requests", "yfinance", "FinMind", "socket", "urllib",
                                                 "http", "subprocess", "sqlite3", "shutil", "tempfile", "logging", "importlib"})


def check_approved_caller_shape(source: str) -> list[str]:
    """核准 caller 的形狀鎖（純函式：吃原始碼字串、回違規清單；對真檔必須空、對注入違規的假檔必須非空）。"""
    bad: list[str] = []
    low = source.lower()
    bad += [f"forbidden_text:{t}" for t in APPROVED_CALLER_FORBIDDEN_TEXT if t in low]
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return bad + ["syntax_error"]
    imported: dict[str, set[str]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in APPROVED_CALLER_BANNED_IMPORT_ROOTS or any(m in a.name for m in MODULE_NAMES):
                    bad.append(f"import:{a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level != 0:
                bad.append(f"relative_import:{'.' * n.level}{mod}")
            if mod.split(".")[0] in APPROVED_CALLER_BANNED_IMPORT_ROOTS:
                bad.append(f"banned_import:{mod}")
            if any(m in mod for m in MODULE_NAMES):
                allowed = APPROVED_CALLER_IMPORTS.get(mod)
                if allowed is None:
                    bad.append(f"import_module_not_allowed:{mod}")
                    continue
                for a in n.names:
                    if a.asname is not None or a.name == "*" or a.name not in allowed:
                        bad.append(f"import_name_not_allowed:{mod}.{a.name}")
                    imported.setdefault(mod, set()).add(a.name)
    fetch_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "fetch_endpoint"]
    if len(fetch_calls) != len(APPROVED_FETCH_ENDPOINT_ARGS):          # O-1b：恰兩次（各端點一次）
        bad.append(f"fetch_endpoint_call_count={len(fetch_calls)}")
    got_args: list[str] = []
    for c in fetch_calls:
        first_ok = len(c.args) == 1 and isinstance(c.args[0], ast.Name) and c.args[0].id in APPROVED_FETCH_ENDPOINT_ARGS
        if not first_ok:
            bad.append("fetch_endpoint_must_be_called_with_exactly_an_approved_endpoint_constant_as_its_only_positional_argument")
        else:
            got_args.append(c.args[0].id)
        if c.keywords:                                         # R23.169 4：零關鍵字——呼叫形狀固定為 `fetch_endpoint(ENDPOINT_*)`（測試注入走 L1 模組級替換點，不走參數）
            bad.append(f"fetch_endpoint_must_take_no_keywords:{sorted(str(k.arg) for k in c.keywords)}")
    if len(fetch_calls) == len(APPROVED_FETCH_ENDPOINT_ARGS) and tuple(sorted(got_args)) != tuple(sorted(APPROVED_FETCH_ENDPOINT_ARGS)):
        bad.append(f"fetch_endpoint_args_must_be_each_approved_endpoint_exactly_once:{sorted(got_args)}")
    # `fetch_endpoint` 的任何 Name 取用都必須是呼叫的 func（不得 `fe = fetch_endpoint`、不得當參數傳遞、不得放進容器）
    fetch_name_loads = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "fetch_endpoint"]
    if len(fetch_name_loads) != len(fetch_calls):
        bad.append("fetch_endpoint_referenced_outside_a_direct_call")
    for n in ast.walk(tree):                                   # 不得以別名／屬性取用 fetch 符號、端點常數或被禁的 L1 名稱
        if isinstance(n, ast.Name) and n.id in APPROVED_CALLER_BANNED_NAMES:
            bad.append(f"name:{n.id}")
        if isinstance(n, ast.Attribute) and (n.attr in ("fetch_endpoint", "ENDPOINT_MI_5MINS_HIST") or n.attr in APPROVED_CALLER_BANNED_NAMES):
            bad.append(f"attribute:{n.attr}")
    # Q41：`fetch_endpoint` 的呼叫點不得位於迴圈／推導式／lambda／遞迴包覆之內（否則失敗時可被迴圈重打，繞過「單次、不重試」）。
    parent: dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    loop_types = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.Lambda)
    for c in fetch_calls:
        anc = parent.get(c)
        enclosing_fn = None
        while anc is not None:
            if isinstance(anc, loop_types):
                bad.append(f"fetch_endpoint_inside_{type(anc).__name__}")
            if enclosing_fn is None and isinstance(anc, (ast.FunctionDef, ast.AsyncFunctionDef)):
                enclosing_fn = anc
            anc = parent.get(anc)
        if enclosing_fn is None:
            bad.append("fetch_endpoint_called_at_module_level")
        else:                                                                               # 遞迴包覆：外層函式（或其任一內層）呼叫了自己
            self_calls = [n for n in ast.walk(enclosing_fn) if isinstance(n, ast.Call)
                          and ((isinstance(n.func, ast.Name) and n.func.id == enclosing_fn.name)
                               or (isinstance(n.func, ast.Attribute) and n.func.attr == enclosing_fn.name))]
            if self_calls:
                bad.append(f"fetch_endpoint_inside_recursive_function:{enclosing_fn.name}")
    rff = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "result_from_fetch"]
    if len(rff) != len(APPROVED_FETCH_ENDPOINT_ARGS):          # 每個端點一次
        bad.append(f"result_from_fetch_call_count={len(rff)}")
    pair = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "pair_facts_and_ohlc"]
    if len(pair) != 1:                                         # O-1b：對帳恰一個呼叫點（L1 既有純函式，不另造引擎）
        bad.append(f"pair_facts_and_ohlc_call_count={len(pair)}")
    if len([n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "pair_facts_and_ohlc"]) != len(pair):
        bad.append("pair_facts_and_ohlc_referenced_outside_a_direct_call")
    names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    if names & {"print", "open", "eval", "exec", "__import__", "getattr", "setattr"}:
        bad.append(f"banned_call:{sorted(names & {'print', 'open', 'eval', 'exec', '__import__', 'getattr', 'setattr'})}")
    return bad


def _approved_src() -> str:
    return (ROOT / APPROVED_CALLER_REL).read_text(encoding="utf-8")


class TestApprovedCallerShapeLock:
    def test_the_real_approved_caller_has_exactly_the_approved_shape(self):
        assert check_approved_caller_shape(_approved_src()) == []

    def test_the_real_file_imports_exactly_the_allowlist(self):
        got: dict[str, set[str]] = {}
        for n in ast.walk(ast.parse(_approved_src())):
            if isinstance(n, ast.ImportFrom) and n.module and any(m in n.module for m in MODULE_NAMES):
                got.setdefault(n.module, set()).update(a.name for a in n.names)
        assert {k: frozenset(v) for k, v in got.items()} == APPROVED_CALLER_IMPORTS

    def test_the_whole_import_set_is_pinned(self):
        mods = set()
        for n in ast.walk(ast.parse(_approved_src())):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        assert mods == {"__future__", "os", "threading", "collections.abc", "datetime", "pathlib", "shared.fail_cooldown", "shared.staleness",
                        "shared.ui2_contract.local_lookup_request", "shared.ui2_contract.local_lookup_result", "shared.ui2_contract.models",
                        "shared.ui2_contract.official_market_day", "src.data.stock.twse_market_day", "src.data.stock.twse_openapi_client"}

    @pytest.mark.parametrize("label,old,new", [
        ("second_endpoint_constant", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)"),
        ("string_endpoint_literal", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint('mi_5mins_hist')"),
        ("fmtqik_literal_instead_of_constant", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint('fmtqik')"),
        ("extra_positional_arg", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, 1)"),
        ("unexpected_keyword_verify", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, verify=False)"),
        ("keyword_transport", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, transport=None)"),
        ("keyword_now_utc", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, now_utc=None)"),
        ("keyword_cooldown", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, cooldown=None)"),
        ("starstar_kwargs", "fetch_endpoint(ENDPOINT_FMTQIK)", "fetch_endpoint(ENDPOINT_FMTQIK, **{})"),
        ("pair_symbol_used", "result = result_from_fetch(", "result = pair_facts_and_ohlc("),
        ("streamlit_import", "import os\n", "import os\nimport streamlit as st\n"),
        ("requests_import", "import os\n", "import os\nimport requests\n"),
        ("pandas_import", "import os\n", "import os\nimport pandas as pd\n"),
        ("print_call", "    key = (ENDPOINT_FMTQIK, day)\n", "    print('x')\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("open_call", "    key = (ENDPOINT_FMTQIK, day)\n", "    open('f')\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("data_cache_text", "# ── 結果 → VM", "# data_cache\n# ── 結果 → VM"),
        ("local_lookup_private_gate_import", "import os\n", "import os\nfrom src.services.stock_local_lookup_service import _check_proof\n"),
        ("alias_import", "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint",
         "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint as fe"),
        ("extra_name_from_client", "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint",
         "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, ALLOWED_URLS, fetch_endpoint"),
        ("star_import", "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint",
         "from src.data.stock.twse_openapi_client import *"),
        ("parser_extra_name", "    result_from_fetch,\n)", "    result_from_fetch, parse_mi_5mins_hist,\n)"),
        ("parser_extra_row_type_name", "    result_from_fetch,\n)", "    result_from_fetch, IndexOhlcRow,\n)"),
        ("parser_alias_of_the_new_constant", "TwseMarketDayResult, pair_facts_and_ohlc,", "TwseMarketDayResult, pair_facts_and_ohlc as pair,"),
        ("client_extra_url_constant", "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, fetch_endpoint",
         "from src.data.stock.twse_openapi_client import COOLDOWN_MAX_SECONDS, ERR_REJECTED, URL_MI_5MINS_HIST, fetch_endpoint"),
        ("module_import", "import os\n", "import os\nimport src.data.stock.twse_openapi_client\n"),
        ("second_fetch_call", "    try:\n        result = result_from_fetch(", "    fetch_endpoint(ENDPOINT_FMTQIK)\n    try:\n        result = result_from_fetch("),
        # Q41：單一呼叫點被迴圈／推導式／lambda／遞迴包覆（失敗時可重打）＝形狀鎖必紅
        ("fetch_inside_for_loop", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "        for _i in range(3):\n        fetch = fetch_endpoint(ENDPOINT_FMTQIK)"),
        ("fetch_inside_while_loop", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "        while True:\n        fetch = fetch_endpoint(ENDPOINT_FMTQIK)\n        break"),
        ("fetch_inside_list_comprehension", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = [fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3)][-1]  # noqa"),
        ("fetch_inside_generator", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = next(fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3))"),
        ("fetch_inside_lambda", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = (lambda: fetch_endpoint(ENDPOINT_FMTQIK))()"),
        ("fetch_inside_recursive_function", "    key = (ENDPOINT_FMTQIK, day)\n", "    key = (ENDPOINT_FMTQIK, day)\n    if False:\n        _read_close_locked(state, today, day)\n"),
        # ── O-1b（兩端點各一次、總兩次）：第三次呼叫／錯端點／帶 keyword／迴圈包覆／別名取用，一律必須轉紅 ──
        ("third_fetch_call_to_the_second_endpoint", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)"),
        ("third_fetch_call_to_the_first_endpoint", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch_endpoint(ENDPOINT_FMTQIK)\n    fetch = fetch_endpoint(ENDPOINT_FMTQIK)"),
        ("both_calls_hit_the_same_endpoint", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)"),
        ("ohlc_call_with_a_string_literal", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint('mi_5mins_hist')"),
        ("ohlc_call_with_an_unknown_name", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint(ENDPOINT_OTHER)"),
        ("ohlc_call_with_extra_positional", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST, 1)"),
        ("ohlc_call_with_keyword_transport", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST, transport=None)"),
        ("ohlc_call_with_keyword_cooldown", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST, cooldown=None)"),
        ("ohlc_call_with_starstar", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch_endpoint(ENDPOINT_MI_5MINS_HIST, **{})"),
        ("ohlc_fetch_inside_for_loop", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    for _i in range(3):\n        fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)"),
        ("ohlc_fetch_inside_while_loop", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    while True:\n        fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n        break"),
        ("ohlc_fetch_inside_comprehension", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    fetch = [fetch_endpoint(ENDPOINT_MI_5MINS_HIST) for _i in range(3)][-1]  # noqa"),
        ("ohlc_fetch_inside_lambda", "    fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "    fetch = (lambda: fetch_endpoint(ENDPOINT_MI_5MINS_HIST))()"),
        ("ohlc_fetch_inside_recursive_function", "    key = (ENDPOINT_MI_5MINS_HIST, day)\n    prev, gen", "    key = (ENDPOINT_MI_5MINS_HIST, day)\n    if False:\n        _read_ohlc_locked(state, today, day, close)\n    prev, gen"),
        ("ohlc_fetch_removed", "fetch = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "fetch = dict(ENDPOINT_MI_5MINS_HIST)"),
        ("alias_assignment_of_fetch_endpoint", "    key = (ENDPOINT_FMTQIK, day)\n", "    fe = fetch_endpoint\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("fetch_endpoint_passed_as_an_argument", "    key = (ENDPOINT_FMTQIK, day)\n", "    dict(f=fetch_endpoint)\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("attribute_access_to_the_second_endpoint_constant", "    key = (ENDPOINT_FMTQIK, day)\n", "    x = module.ENDPOINT_MI_5MINS_HIST\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("direct_parse_of_the_second_endpoint", "    key = (ENDPOINT_FMTQIK, day)\n", "    parse_mi_5mins_hist(b'', today=today, fetched_at=today)\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("the_row_type_name_is_used", "    key = (ENDPOINT_FMTQIK, day)\n", "    IndexOhlcRow\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("the_url_constant_is_used", "    key = (ENDPOINT_FMTQIK, day)\n", "    URL_MI_5MINS_HIST\n    key = (ENDPOINT_FMTQIK, day)\n"),
        ("url_mi_5mins_text", "# ── 結果 → VM", "# url_mi_5mins\n# ── 結果 → VM"),
        ("indexohlcrow_text", "# ── 結果 → VM", "# IndexOhlcRow\n# ── 結果 → VM"),
        ("second_pair_call", "    overlay = None\n", "    pair_facts_and_ohlc(None, None, today=today)\n    overlay = None\n"),
        ("pair_removed", "pair_facts_and_ohlc(facts, result, today=today)", "dict(facts, result, today=today)"),
        ("pair_aliased_by_assignment", "    overlay = None\n", "    p = pair_facts_and_ohlc\n    overlay = None\n"),
        ("third_result_from_fetch", "    overlay = None\n", "    result_from_fetch(fetch, today=today)\n    overlay = None\n"),
        ("ohlc_result_from_fetch_removed", "        result = result_from_fetch(fetch, today=today)\n    except ValueError:                                             # L1 契約被破壞（不應發生）：開高低收無法判定，收盤照舊",
         "        result = dict(fetch, today=today)\n    except ValueError:                                             # L1 契約被破壞（不應發生）：開高低收無法判定，收盤照舊"),
    ])
    def test_shape_lock_has_teeth(self, label, old, new):
        src = _approved_src()
        assert src.count(old) >= 1, (label, "守衛測試的錨點已不存在")
        mutated = src.replace(old, new, 1)
        assert mutated != src
        assert check_approved_caller_shape(mutated) != [], label

    @pytest.mark.parametrize("src,expect", [
        ("from src.data.stock.twse_openapi_client import fetch_endpoint\nfor i in range(2):\n    fetch_endpoint(ENDPOINT_FMTQIK)\n", "fetch_endpoint_inside_For"),
        ("async def f():\n    async for i in x:\n        fetch_endpoint(ENDPOINT_FMTQIK)\n", "fetch_endpoint_inside_AsyncFor"),
        ("def f():\n    return {i: fetch_endpoint(ENDPOINT_FMTQIK) for i in range(2)}\n", "fetch_endpoint_inside_DictComp"),
        ("def f():\n    return {fetch_endpoint(ENDPOINT_FMTQIK) for i in range(2)}\n", "fetch_endpoint_inside_SetComp"),
        ("def f():\n    return [fetch_endpoint(ENDPOINT_FMTQIK) for i in range(2)]\n", "fetch_endpoint_inside_ListComp"),
        ("def f():\n    return lambda: fetch_endpoint(ENDPOINT_FMTQIK)\n", "fetch_endpoint_inside_Lambda"),
        ("def f():\n    r = fetch_endpoint(ENDPOINT_FMTQIK)\n    return f() if r else r\n", "fetch_endpoint_inside_recursive_function:f"),
        ("def f():\n    def g():\n        return fetch_endpoint(ENDPOINT_FMTQIK)\n    return g()\n", None),   # 單純的內層函式：不是迴圈／遞迴，此規則不報
        ("fetch_endpoint(ENDPOINT_FMTQIK)\n", "fetch_endpoint_called_at_module_level"),
    ])
    def test_loop_and_recursion_rule_in_isolation(self, src, expect):
        got = [b for b in check_approved_caller_shape(src) if b.startswith("fetch_endpoint_inside") or b == "fetch_endpoint_called_at_module_level"]
        if expect is None:
            assert got == []
        else:
            assert expect in got, (expect, got)

    def test_removing_the_fetch_call_turns_red_too(self):
        assert check_approved_caller_shape(_approved_src().replace("fetch = fetch_endpoint(", "fetch = dict(")) != []


class TestOnlyAppUi2ImportsTheApprovedCaller:
    """核准 caller 本身只能被 `app_ui2.py`（精確路徑）引用；L5（view／shell）與其他任何檔不得提到它（UI2 view／feed 不直接連網的另一面）。"""

    @staticmethod
    def referrers(root: Path) -> list[str]:
        out = []
        for rel, path in production_files(root):
            if rel in (APPROVED_CALLER_REL, APPROVED_CALLER_IMPORTER_REL):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(t in text for t in APPROVED_CALLER_TOKENS):
                out.append(rel)
        return out

    def test_real_repo(self):
        assert self.referrers(ROOT) == []
        text = (ROOT / APPROVED_CALLER_IMPORTER_REL).read_text(encoding="utf-8")
        assert all(t in text for t in APPROVED_CALLER_TOKENS), "守衛空轉：app_ui2.py 找不到核准 caller 的引用"

    @pytest.mark.parametrize("rel", ["src/ui2/views/market.py", "src/ui2/shell/app.py", "src/ui2/views/target.py",
                                     "src/services/ui2/real_feed.py", "src/services/ui2/real_canonical.py", "shared/ui2_contract/models.py",
                                     "app.py", "scripts/x.py", "tools/x.py", "xapp_ui2.py", "app_ui2.py.bak", "src/app_ui2.py"])
    @pytest.mark.parametrize("tok", APPROVED_CALLER_TOKENS)
    def test_has_teeth(self, tmp_path, rel, tok):
        root = _mk_root(tmp_path, {rel: f"X = '{tok}'\n", APPROVED_CALLER_REL: "x = 1\n", APPROVED_CALLER_IMPORTER_REL: "x = 1\n"})
        assert self.referrers(root) == [rel]


class TestApprovedCallerStaysOutOfTheOtherProductionTextGuards:
    def test_existing_text_guard_scanners_stay_green_with_the_new_file_present(self):
        from tests.test_stock_local_lookup_service import scan_production as scan_local
        assert scan_local(ROOT) == []

    def test_banned_identifiers_of_the_existing_production_text_guards(self):
        for rel in (APPROVED_CALLER_REL, "shared/ui2_contract/official_market_day.py"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for b in ("run_local_lookup", "stock_local_lookup_service", "UI2_LOCAL_OHLCV_DIR", "UI2_LOCAL_FINMIND"):
                assert b not in text, (rel, b)
