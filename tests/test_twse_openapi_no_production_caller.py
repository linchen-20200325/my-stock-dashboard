"""tests/test_twse_openapi_no_production_caller.py — R23.159 官方 OpenAPI 最小轉接的「單一核准 caller」與範圍守衛。

R23.159：客戶核准的只有「官方 API 取得方向及單次合法真資料讀取」；永久排程／常駐 producer／公開／持久保存／歷史用途／正式 caller＝HOLD。
**R23.162（客戶 c7352046385「核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外…」）：精確放行恰一個 production caller——
`src/services/official_market_day_service.py`（L3 薄服務）**。原「零 caller」守衛因此改為「**恰一個核准 caller＋AST 形狀鎖**」：
- 除兩個 L1 檔本身與**那一個核准 caller** 外，任何 production 檔（`src`／`shared`／`scripts`／`infra`／`mcp_server`／`tools`、repo 根 `*.py*`、workflows）
  都不得引用它們（模組名與專屬符號文字掃描、AST import 掃描——**一字未放寬**；`EXTRA_TOKENS` 含 `MI_5MINS_HIST` 仍擋住其他所有檔）；
- 核准 caller 的形狀被鎖死：只能 import 白名單名稱、只能**恰一次**呼叫 `fetch_endpoint(ENDPOINT_FMTQIK, …)`、只能**恰一次**呼叫 `result_from_fetch`，
  不得出現開高低收端點（`mi_5mins_hist`）、`pair_facts_and_ohlc` 等 O-1b 範圍字樣，不得 import streamlit／pandas／proxy 或碰檔案／print；
- 核准 caller 本身只能被 `app_ui2.py`（精確路徑）引用；其餘 production 檔一律不得提到它。
兩個 L1 檔仍不得走 barrel／`@monitored`／快取／落盤；新檔不得含既有 production 文字守衛所禁的識別字。
負控：對 tmp 根餵入各種假 caller 變體，證明守衛「必紅」（不改真檔）。

**P1 第一切片 S1（客戶 r47 條件式批准；本檔「守衛差額 ①」）：核准 caller 由「單一檔」改為「精確兩檔」對映**——
- `src/services/official_market_day_service.py`（O-1a）＝`app_ui2.py` 唯一 importer；（一字未動）
- `src/services/official_twse_cache_producer.py`（P1 S1 producer，**第 2 個核准 caller**）＝`scripts/update_official_twse_cache.py` 唯一 importer。
兩檔各有 AST 形狀鎖（恰 1 個 `fetch_endpoint(ENDPOINT_FMTQIK)` 呼叫點、零關鍵字、非迴圈／遞迴）；任何第三個檔引用必紅；
`EXTRA_TOKENS`（含 `MI_5MINS_HIST`）對其餘所有檔的掃描**一字未放寬**。

**#1314 方案 A（客戶明確放行）差額 ②：精確豁免讀取層 `src/services/official_twse_cache_fact_service.py` 的「3 名稱頂層 ImportFrom」**——
- 豁免對象**不是整個檔**，而是該檔**模組頂層**的**那一條** `from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik`
  （名稱集合必須**恰為**這三個、禁別名、禁 `import X`／萬用字元／相對 import／巢狀 late import／換模組路徑）；
- 該檔其餘一切（含註解與字串）照樣以 `MODULE_NAMES`＋`EXTRA_TOKENS` 全掃（`twse_openapi_client` 任何提及＝紅；`twse_market_day` 在別處再現身＝紅）；
- 核准 caller 集合仍**恰兩檔**，豁免不外溢到任何別的檔、別的名稱、別的模組。
"""
from __future__ import annotations

import ast
import re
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
#: P1 S1：**第 2 個**核准 caller（精確路徑）與它唯一的 importer（精確路徑）。
PRODUCER_REL = "src/services/official_twse_cache_producer.py"
PRODUCER_IMPORTER_REL = "scripts/update_official_twse_cache.py"
PRODUCER_TOKENS = ("official_twse_cache_producer", "run_fmtqik_cache_update")
#: STK-TWSE-OPENAPI-AUTO PR1（G1，客戶本人核准的精確差額）：**第 3 個**核准 caller＝11755 的姊妹 producer（精確路徑），同樣只被 CLI 腳本 import。
#: ⚠️ 這是名單 +1（放寬三處之一）；其餘第四個路徑／同名檔在別處一律照舊紅。`EXTRA_TOKENS`（含 `MI_5MINS_HIST`）對其餘所有檔的掃描一字未放寬。
PRODUCER2_REL = "src/services/official_twse_mi5mins_cache_producer.py"
PRODUCER2_TOKENS = ("official_twse_mi5mins_cache_producer", "run_mi5mins_cache_update")
#: 核准 caller 的完整集合（精確三檔）。
APPROVED_CALLERS = frozenset({APPROVED_CALLER_REL, PRODUCER_REL, PRODUCER2_REL})
MODULE_NAMES = ("twse_openapi_client", "twse_market_day")
#: #1314 方案 A 差額 ②：**唯一**被精確豁免「3 名稱頂層 ImportFrom」的讀取層（精確路徑；不屬核准 caller）。
FACT_SERVICE_REL = "src/services/official_twse_cache_fact_service.py"
FACT_PARSER_MODULE = "src.data.stock.twse_market_day"
FACT_ALLOWED_NAMES = frozenset({"ENDPOINT_FMTQIK", "SOURCE_FMTQIK", "parse_fmtqik"})
#: 專屬符號也不准出現在別的 production 檔（避免「不 import 但複製貼上用法」）。
#: ⚠️ 不掃端點主機／端點名稱：既有舊鏈（`leading_indicators`／`twse_holiday_fetcher`…）本來就合法出現 `openapi.twse.com.tw`，
#: 掃它只會誤報；本守衛要鎖的是「這兩個新模組沒有被接線」。
#: `MI_5MINS_HIST` 在 origin/main 的 src／scripts／tools／app.py／app_ui2.py／.github 命中 0（`FMTQIK` 與主機名舊鏈合法出現，故不加）。
EXTRA_TOKENS = ("fetch_endpoint", "pair_facts_and_ohlc", "TwseMarketDayResult", "OpenApiFetch", "parse_mi_5mins_hist", "result_from_fetch",
                "MI_5MINS_HIST")
#: 11755 CSV 記憶體路徑（GPT L 段 L1：精確 CSV 網址取代 OpenAPI JSON caller）：該網址必含端點名 `MI_5MINS_HIST`。
#: 精確單檔豁免**僅此一個 token**；其餘 `MODULE_NAMES`／`EXTRA_TOKENS` 與 import 一律照掃（它不得碰 OpenAPI client／解析器）。
CSV_PATH_REL = "src/services/official_twse_mi5mins_csv_inmemory.py"
CSV_PATH_EXEMPT_TOKENS = frozenset({"MI_5MINS_HIST"})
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


def _import_targets(tree: ast.AST, skip: ast.AST | None = None) -> list[str]:
    out: list[str] = []
    for n in ast.walk(tree):
        if skip is not None and n is skip:
            continue
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mod = ("." * n.level) + (n.module or "")
            out.append(mod)
            out += [f"{mod}.{a.name}" for a in n.names]
    return out


def _exempt_region_is_clean(text: str, node: ast.ImportFrom) -> bool:
    """被豁免節點自身的**整段原文**（含其起訖行的整行，故行尾註解、`;` 後面的東西都在內）必須「只有」這條 import 本身：
    - 區段內**不得出現 `#`**（任何註解，連 `# noqa` 都不行）；
    - 扣掉 `from`／`import`／精確模組路徑／那三個名稱（完整詞）之後，只能剩空白、括號、逗號、續行反斜線。
    因此括號多行裡的註解、字串式提及、多餘名稱、行尾註解、同行的其他陳述式，一律判為「區段不乾淨」→ 整條不豁免（走全掃轉紅）。
    括號多行但沒有註解的合法寫法仍通過。"""
    lines = re.split(r"\r\n|\r|\n", text)
    try:
        region = "\n".join(lines[node.lineno - 1:node.end_lineno])
    except TypeError:
        return False
    if "#" in region:
        return False
    rest = re.sub(r"(?<![A-Za-z0-9_])(?:from|import)(?![A-Za-z0-9_])", " ", region)
    rest = rest.replace(FACT_PARSER_MODULE, " ")
    for name in FACT_ALLOWED_NAMES:
        rest = re.sub(rf"(?<![A-Za-z0-9_]){name}(?![A-Za-z0-9_])", " ", rest)
    return re.fullmatch(r"[\s(),\\]*", rest) is not None


def fact_service_exempt_node(tree: ast.Module, text: str | None = None) -> ast.ImportFrom | None:
    """讀取層唯一可被豁免的那一條 import：**模組頂層** `from src.data.stock.twse_market_day import <恰為三名稱>`，無別名、非相對、非萬用字元。
    只看 `tree.body`（函式／類別／if／try 內的巢狀 import 一律不是候選）；不符形狀＝回 None（整條不豁免，其文字照樣被全掃而轉紅）。
    給了 `text` 時另驗「被豁免區段自身」（`_exempt_region_is_clean`）：含 `#` 或多餘 token＝回 None（O-1314-d2 S1：只收緊）。"""
    for n in tree.body:
        if (isinstance(n, ast.ImportFrom) and n.level == 0 and n.module == FACT_PARSER_MODULE
                and all(a.asname is None for a in n.names)
                and len(n.names) == len(FACT_ALLOWED_NAMES)
                and {a.name for a in n.names} == FACT_ALLOWED_NAMES):
            if text is not None and not _exempt_region_is_clean(text, n):
                return None
            return n
    return None


def _text_without_node(text: str, node: ast.stmt) -> str:
    """把某個 AST 節點在原文中的位置換成一個空白（bytes 偏移，與 ast 的 col_offset 同基準）。對不上就原樣回傳（fail closed：多掃不會少掃）。"""
    raw = text.encode("utf-8")
    starts = [0]
    for i, b in enumerate(raw):
        if b == 10:
            starts.append(i + 1)
    try:
        s = starts[node.lineno - 1] + node.col_offset
        e = starts[node.end_lineno - 1] + node.end_col_offset
    except (IndexError, TypeError):
        return text
    if ast.get_source_segment(text, node) != raw[s:e].decode("utf-8", errors="replace"):
        return text
    return (raw[:s] + b" " + raw[e:]).decode("utf-8", errors="replace")


def scan_fact_service(text: str) -> list[str]:
    """讀取層專用掃描 → 違規原因清單；空＝合規。只豁免那一條精確形狀的頂層 ImportFrom，其餘文字／import 一律照 `MODULE_NAMES`＋`EXTRA_TOKENS` 全掃。"""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ["syntax"]
    node = fact_service_exempt_node(tree, text)
    rest = _text_without_node(text, node) if node is not None else text
    hits = [f"text:{name}" for name in MODULE_NAMES + EXTRA_TOKENS if name in rest]
    for tgt in _import_targets(tree, skip=node):
        if any(name in tgt for name in MODULE_NAMES):
            hits.append(f"import:{tgt}")
    return hits


def scan_callers(root: Path) -> list[tuple[str, str]]:
    """→ [(repo 相對路徑, 原因)]；空＝合規。AST（import 節點）＋純文字（模組名／專屬符號／端點主機）雙掃描。"""
    hits: list[tuple[str, str]] = []
    for rel, path in production_files(root):
        if rel in OWN or rel in APPROVED_CALLERS:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if rel == FACT_SERVICE_REL:
            hits += [(rel, why) for why in scan_fact_service(text)]
            continue
        exempt = CSV_PATH_EXEMPT_TOKENS if rel == CSV_PATH_REL else frozenset()
        for name in MODULE_NAMES + EXTRA_TOKENS:
            if name in text and name not in exempt:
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


def approved_callers_violations(callers: frozenset[str]) -> list[str]:
    """G1：核准 caller 名單必須恰為三個精確路徑（純函式；負控見 `test_the_approved_callers_check_has_teeth`）。"""
    want = frozenset({APPROVED_CALLER_REL, PRODUCER_REL, PRODUCER2_REL})
    return [f"missing:{p}" for p in sorted(want - callers)] + [f"unexpected:{p}" for p in sorted(callers - want)]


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
        assert (ROOT / PRODUCER_REL).is_file()

    def test_no_production_file_other_than_the_approved_caller_references_either_module(self):
        assert scan_callers(ROOT) == []

    def test_the_approved_caller_really_is_the_one_and_only_importer(self):
        """守衛空轉防線：核准 caller 真的 import 了兩個 L1 模組；且除它與兩個 L1 檔外沒有任何 production 檔 import 它們（AST）。"""
        importers = []
        fact_exempt_seen = False
        for rel, path in production_files(ROOT):
            if rel in OWN:
                continue
            src_text = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src_text)
            skip = None
            if rel == FACT_SERVICE_REL:
                # 讀取層不是核准 caller：它只以「名稱白名單的頂層 ImportFrom」通過；扣掉那一條後不得再有任何對兩模組的 import。
                skip = fact_service_exempt_node(tree, src_text)
                assert skip is not None, "讀取層的精確 3 名稱頂層 ImportFrom 不見了（或被改形）"
                fact_exempt_seen = True
            tgts = _import_targets(tree, skip=skip)
            if any(n in t for t in tgts for n in MODULE_NAMES):
                importers.append(rel)
        assert importers == sorted(APPROVED_CALLERS)
        assert fact_exempt_seen, "守衛空轉：找不到讀取層檔案"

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
            if rel in OWN or rel in APPROVED_CALLERS:
                continue
            src_text = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src_text)
            skip = fact_service_exempt_node(tree, src_text) if rel == FACT_SERVICE_REL else None
            for tgt in _import_targets(tree, skip=skip):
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
    "src.data.stock.twse_market_day": frozenset({"ENDPOINT_FMTQIK", "STATE_FETCH_FAILED", "STATE_NO_DATA", "STATE_OK",
                                                 "TwseMarketDayResult", "result_from_fetch"}),
    "src.data.stock.twse_openapi_client": frozenset({"COOLDOWN_MAX_SECONDS", "ERR_REJECTED", "fetch_endpoint"}),   # 前兩個是常數（L1 冷卻上限、當日停止的失敗短碼），非呼叫點
}
#: 核准 caller 的任何位置（含 docstring／註解）都不得出現：O-1b（開高低收端點）、兩端點配對、第二個端點。大小寫不拘。
APPROVED_CALLER_FORBIDDEN_TEXT = ("mi_5mins", "pair_facts_and_ohlc", "parse_mi_5mins_hist", "indexohlcrow", "url_mi_5mins",
                                  "run_local_lookup", "stock_local_lookup_service", "ui2_local_ohlcv_dir", "ui2_local_finmind",
                                  "data_cache", "to_parquet", "read_csv")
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
    if len(fetch_calls) != 1:
        bad.append(f"fetch_endpoint_call_count={len(fetch_calls)}")
    for c in fetch_calls:
        first_ok = len(c.args) == 1 and isinstance(c.args[0], ast.Name) and c.args[0].id == "ENDPOINT_FMTQIK"
        if not first_ok:
            bad.append("fetch_endpoint_must_be_called_with_exactly_ENDPOINT_FMTQIK_as_its_only_positional_argument")
        if c.keywords:                                         # R23.169 4：零關鍵字——呼叫形狀固定為 `fetch_endpoint(ENDPOINT_FMTQIK)`（測試注入走 L1 模組級替換點，不走參數）
            bad.append(f"fetch_endpoint_must_take_no_keywords:{sorted(str(k.arg) for k in c.keywords)}")
    for n in ast.walk(tree):                                   # 不得以別名／屬性／字串取用另一個端點常數或 fetch 符號
        if isinstance(n, ast.Name) and n.id in ("ENDPOINT_MI_5MINS_HIST", "pair_facts_and_ohlc"):
            bad.append(f"name:{n.id}")
        if isinstance(n, ast.Attribute) and n.attr in ("fetch_endpoint", "ENDPOINT_MI_5MINS_HIST"):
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
    if len(rff) != 1:
        bad.append(f"result_from_fetch_call_count={len(rff)}")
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
        ("parser_extra_name", "STATE_OK, TwseMarketDayResult, result_from_fetch,", "STATE_OK, TwseMarketDayResult, result_from_fetch, pair_facts_and_ohlc,"),
        ("module_import", "import os\n", "import os\nimport src.data.stock.twse_openapi_client\n"),
        ("second_fetch_call", "    try:\n        result = result_from_fetch(", "    fetch_endpoint(ENDPOINT_FMTQIK)\n    try:\n        result = result_from_fetch("),
        # Q41：單一呼叫點被迴圈／推導式／lambda／遞迴包覆（失敗時可重打）＝形狀鎖必紅
        ("fetch_inside_for_loop", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "        for _i in range(3):\n        fetch = fetch_endpoint(ENDPOINT_FMTQIK)"),
        ("fetch_inside_while_loop", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "        while True:\n        fetch = fetch_endpoint(ENDPOINT_FMTQIK)\n        break"),
        ("fetch_inside_list_comprehension", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = [fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3)][-1]  # noqa"),
        ("fetch_inside_generator", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = next(fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3))"),
        ("fetch_inside_lambda", "    fetch = fetch_endpoint(ENDPOINT_FMTQIK)", "    fetch = (lambda: fetch_endpoint(ENDPOINT_FMTQIK))()"),
        ("fetch_inside_recursive_function", "    key = (ENDPOINT_FMTQIK, day)\n", "    key = (ENDPOINT_FMTQIK, day)\n    if False:\n        _read_locked(state, injected_now)\n"),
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


# ═════════════════════ #1314 方案 A 差額 ②：讀取層（fact service）的精確豁免與負控 ═════════════════════
_FACT_IMPORT = "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n"


def _real_fact_text() -> str:
    return (ROOT / FACT_SERVICE_REL).read_text(encoding="utf-8")


class TestFactServiceExemptionIsExact:
    def test_positive_control_the_real_fact_service_passes(self):
        text = _real_fact_text()
        tree = ast.parse(text)
        node = fact_service_exempt_node(tree, text)
        assert node is not None and node.module == FACT_PARSER_MODULE and node.level == 0
        assert _exempt_region_is_clean(text, node)
        assert {a.name for a in node.names} == FACT_ALLOWED_NAMES and all(a.asname is None for a in node.names)
        assert scan_fact_service(text) == []
        assert [h for h in scan_callers(ROOT) if h[0] == FACT_SERVICE_REL] == []
        # 豁免不是「整檔免掃」：真檔扣掉那一條之後，兩模組名與 EXTRA_TOKENS 都不在殘文裡
        rest = _text_without_node(text, node)
        assert not any(n in rest for n in MODULE_NAMES + EXTRA_TOKENS)

    def test_the_set_of_approved_callers_is_exactly_three(self):
        """G1：名單恰為這三個精確路徑（原測試名 `..._is_still_exactly_two`；名單 +1 後改名，斷言改為精確三路徑）。"""
        assert approved_callers_violations(APPROVED_CALLERS) == []
        assert APPROVED_CALLERS == frozenset({APPROVED_CALLER_REL, PRODUCER_REL, PRODUCER2_REL}) and FACT_SERVICE_REL not in APPROVED_CALLERS

    @pytest.mark.parametrize("label,callers", [
        ("a_fourth_path", APPROVED_CALLERS | {"src/services/official_twse_fourth_producer.py"}),
        ("the_new_path_is_missing", APPROVED_CALLERS - {PRODUCER2_REL}),
        ("the_new_path_is_not_exact", (APPROVED_CALLERS - {PRODUCER2_REL}) | {"src/services/official_twse_mi5mins_cache_producer2.py"}),
        ("the_new_path_is_in_another_dir", (APPROVED_CALLERS - {PRODUCER2_REL}) | {"src/official_twse_mi5mins_cache_producer.py"}),
        ("the_fact_service_sneaks_in", APPROVED_CALLERS | {FACT_SERVICE_REL}),
        ("the_old_producer_is_missing", APPROVED_CALLERS - {PRODUCER_REL}),
    ])
    def test_the_approved_callers_check_has_teeth(self, label, callers):
        assert approved_callers_violations(frozenset(callers)) != [], label

    def test_minimal_valid_fact_service_passes_via_the_same_scanner(self, tmp_path):
        assert scan_callers(_mk_root(tmp_path, {FACT_SERVICE_REL: _FACT_IMPORT + "x = parse_fmtqik\n"})) == []
        multiline = "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik,\n)\n"
        assert scan_callers(_mk_root(tmp_path / "m", {FACT_SERVICE_REL: multiline})) == []
        one_per_line = "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,\n    SOURCE_FMTQIK,\n    parse_fmtqik\n)\n"
        assert scan_callers(_mk_root(tmp_path / "o", {FACT_SERVICE_REL: one_per_line + "x = parse_fmtqik\n"})) == []
        backslash = "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, \\\n    SOURCE_FMTQIK, parse_fmtqik\n"
        assert scan_callers(_mk_root(tmp_path / "b", {FACT_SERVICE_REL: backslash})) == []
        crlf = _FACT_IMPORT.replace("\n", "\r\n") + "x = 1\r\n"
        assert scan_callers(_mk_root(tmp_path / "c", {FACT_SERVICE_REL: crlf})) == []

    @pytest.mark.parametrize("label,body", [
        # (a) 多 import twse_openapi_client
        ("a_from_client_import", _FACT_IMPORT + "from src.data.stock.twse_openapi_client import fetch_endpoint\n"),
        ("a_import_client", _FACT_IMPORT + "import src.data.stock.twse_openapi_client\n"),
        ("a_from_package_import_client", _FACT_IMPORT + "from src.data.stock import twse_openapi_client\n"),
        ("a_relative_client", _FACT_IMPORT + "from .twse_openapi_client import fetch_endpoint\n"),
        ("a_client_on_the_same_line_after_a_semicolon", _FACT_IMPORT.rstrip("\n") + "; import twse_openapi_client\n"),
        ("a_nested_client_import", _FACT_IMPORT + "def f():\n    from src.data.stock.twse_openapi_client import fetch_endpoint\n    return fetch_endpoint\n"),
        # (b) 多 import twse_market_day 的其他名稱
        ("b_extra_name_in_the_same_statement", "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik, ALL_ENDPOINTS\n"),
        ("b_extra_statement_all_endpoints", _FACT_IMPORT + "from src.data.stock.twse_market_day import ALL_ENDPOINTS\n"),
        ("b_extra_statement_index_ohlc_row", _FACT_IMPORT + "from src.data.stock.twse_market_day import IndexOhlcRow\n"),
        ("b_extra_statement_state_const", _FACT_IMPORT + "from src.data.stock.twse_market_day import STATE_FRESH\n"),
        ("b_missing_one_of_the_three_names", "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK\n"),
        ("b_only_an_other_name", "from src.data.stock.twse_market_day import ALL_ENDPOINTS\n"),
        ("b_duplicate_valid_statement_is_not_exempt_twice", _FACT_IMPORT + _FACT_IMPORT),
        # (c) 別名
        ("c_alias_on_one_name", "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik as p\n"),
        ("c_alias_on_all_names", "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK as E, SOURCE_FMTQIK as S, parse_fmtqik as p\n"),
        # (d) 非 from 形式
        ("d_import_dotted", "import src.data.stock.twse_market_day\n"),
        ("d_import_dotted_alias", "import src.data.stock.twse_market_day as m\n"),
        ("d_from_package_import_module", "from src.data.stock import twse_market_day\n"),
        ("d_valid_plus_import_dotted", _FACT_IMPORT + "import src.data.stock.twse_market_day\n"),
        # (e) 巢狀 late import（函式／類別／if／try 內都不豁免；只有模組頂層那一條）
        ("e_function_late_import_only", "def f():\n    " + _FACT_IMPORT),
        ("e_class_body_import_only", "class C:\n    " + _FACT_IMPORT),
        ("e_if_block_import_only", "if True:\n    " + _FACT_IMPORT),
        ("e_try_block_import_only", "try:\n    " + _FACT_IMPORT + "except ImportError:\n    pass\n"),
        ("e_valid_top_plus_nested_duplicate", _FACT_IMPORT + "def f():\n    " + _FACT_IMPORT + "    return 1\n"),
        # (f) 註解／字串／docstring 提及 twse_openapi_client（或其他 EXTRA_TOKENS）
        ("f_comment_mentions_client", _FACT_IMPORT + "# 不經 twse_openapi_client\n"),
        ("f_string_mentions_client", _FACT_IMPORT + "NOTE = 'twse_openapi_client'\n"),
        ("f_docstring_mentions_client", '"""不 import twse_openapi_client。"""\n' + _FACT_IMPORT),
        ("f_comment_mentions_fetch_endpoint", _FACT_IMPORT + "# fetch_endpoint\n"),
        ("f_string_mentions_the_second_endpoint", _FACT_IMPORT + "NAME = 'MI_5MINS_HIST'\n"),
        ("f_other_extra_tokens", _FACT_IMPORT + "r = result_from_fetch(f, today=t)\n"),
        ("f_comment_mentions_the_parser_elsewhere", _FACT_IMPORT + "# 另見 twse_market_day\n"),
        # (h) 萬用字元
        ("h_star_import", "from src.data.stock.twse_market_day import *\n"),
        ("h_star_plus_valid", _FACT_IMPORT + "from src.data.stock.twse_market_day import *\n"),
        # (i) 換模組路徑／相對路徑偽裝（同名 import 但不是那個精確模組）
        ("i_other_package_same_module_leaf", "from other.pkg.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n"),
        ("i_prefix_longer_module_path", "from x.src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n"),
        ("i_relative_level_1", "from .twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n"),
        ("i_relative_level_3", "from ...data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n"),
        ("i_importlib_string", _FACT_IMPORT + "import importlib\nm = importlib.import_module('src.data.stock.twse_market_day')\n"),
        # (j) O-1314-d2 S1：被豁免節點「自身的原文區段」也要乾淨——區段內任何 `#`、字串式提及、多餘 token 都使整條不豁免
        ("j_multiline_comment_mentions_client", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # twse_openapi_client\n    SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_comment_mentions_fetch_endpoint", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # fetch_endpoint\n    SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_comment_without_any_token", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # 說明文字\n    SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_comment_noqa", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # noqa\n    SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_bare_hash", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,\n    #\n    SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_comment_on_the_closing_line", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik\n)  # twse_openapi_client\n"),
        ("j_multiline_comment_on_the_opening_line", "from src.data.stock.twse_market_day import (  # twse_openapi_client\n    ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik)\n"),
        ("j_multiline_string_like_mention_is_a_syntax_error", "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK, SOURCE_FMTQIK, parse_fmtqik, 'twse_openapi_client')\n"),
        ("j_single_line_trailing_comment_mentions_client", _FACT_IMPORT.rstrip("\n") + "  # twse_openapi_client\n"),
        ("j_single_line_trailing_noqa", _FACT_IMPORT.rstrip("\n") + "  # noqa\n"),
        ("j_single_line_trailing_noqa_f401", _FACT_IMPORT.rstrip("\n") + "  # noqa: F401\n"),
        ("j_single_line_trailing_plain_comment", _FACT_IMPORT.rstrip("\n") + "  # 解析器\n"),
        ("j_semicolon_then_a_string_mentioning_client", _FACT_IMPORT.rstrip("\n") + "; NOTE = 'twse_openapi_client'\n"),
        ("j_semicolon_then_an_unrelated_statement", _FACT_IMPORT.rstrip("\n") + "; y = 1\n"),
        ("j_statement_before_on_the_same_line", "z = 0; " + _FACT_IMPORT),
        ("j_hash_inside_the_region_crlf", _FACT_IMPORT.rstrip("\n").replace("\n", "\r\n") + "  # noqa\r\n"),
        ("j_hash_with_a_lone_cr_newline", "from src.data.stock.twse_market_day import (\r    ENDPOINT_FMTQIK,  # x\r    SOURCE_FMTQIK, parse_fmtqik)\r"),
    ])
    def test_fact_service_variant_turns_red(self, tmp_path, label, body):
        hits = scan_callers(_mk_root(tmp_path, {FACT_SERVICE_REL: body}))
        assert hits != [], label
        assert all(rel == FACT_SERVICE_REL for rel, _ in hits)

    @pytest.mark.parametrize("label,mutate", [
        ("append_client_import", lambda t: t + "\nfrom src.data.stock.twse_openapi_client import fetch_endpoint\n"),
        ("append_extra_parser_name", lambda t: t + "\nfrom src.data.stock.twse_market_day import ALL_ENDPOINTS\n"),
        ("alias_parse_fmtqik", lambda t: t.replace("parse_fmtqik\n", "parse_fmtqik as p\n", 1)),
        ("append_extra_name_in_statement", lambda t: t.replace("SOURCE_FMTQIK, parse_fmtqik\n", "SOURCE_FMTQIK, parse_fmtqik, ALL_ENDPOINTS\n", 1)),
        ("append_comment_naming_the_client", lambda t: t + "\n# twse_openapi_client\n"),
        ("append_nested_late_import", lambda t: t + "\n\ndef _late():\n    " + _FACT_IMPORT + "    return 1\n"),
        ("append_star_import", lambda t: t + "\nfrom src.data.stock.twse_market_day import *\n"),
        # O-1314-d2 S1：把真檔的單行 import 改寫成括號多行並加註解／行尾註解 → 轉紅
        ("rewrite_multiline_with_comment_naming_the_client", lambda t: t.replace(
            _FACT_IMPORT, "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # twse_openapi_client\n    SOURCE_FMTQIK, parse_fmtqik)\n", 1)),
        ("rewrite_multiline_with_comment_naming_fetch_endpoint", lambda t: t.replace(
            _FACT_IMPORT, "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # fetch_endpoint\n    SOURCE_FMTQIK, parse_fmtqik)\n", 1)),
        ("rewrite_multiline_with_noqa", lambda t: t.replace(
            _FACT_IMPORT, "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # noqa\n    SOURCE_FMTQIK, parse_fmtqik)\n", 1)),
        ("trailing_noqa_on_the_single_line", lambda t: t.replace(_FACT_IMPORT, _FACT_IMPORT.rstrip("\n") + "  # noqa\n", 1)),
        ("trailing_comment_naming_the_client_on_the_single_line", lambda t: t.replace(
            _FACT_IMPORT, _FACT_IMPORT.rstrip("\n") + "  # twse_openapi_client\n", 1)),
    ])
    def test_mutating_the_real_fact_service_text_turns_red(self, label, mutate):
        base = _real_fact_text()
        mutated = mutate(base)
        assert mutated != base, f"突變沒有生效：{label}"
        assert scan_fact_service(mutated) != [], label

    def test_rewriting_the_real_import_as_a_comment_free_multiline_still_passes(self):
        text = _real_fact_text().replace(
            _FACT_IMPORT, "from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,\n    SOURCE_FMTQIK,\n    parse_fmtqik,\n)\n", 1)
        assert text != _real_fact_text()
        assert scan_fact_service(text) == []

    def test_the_region_check_is_what_turns_the_comment_variants_red_not_the_token_scan_alone(self):
        """對照：`# noqa`／無 token 的註解在「舊邏輯（只看 token）」下是漏網；新檢查讓它們紅（證明新檢查有牙）。"""
        for body in ("from src.data.stock.twse_market_day import (\n    ENDPOINT_FMTQIK,  # noqa\n    SOURCE_FMTQIK, parse_fmtqik)\n",
                     _FACT_IMPORT.rstrip("\n") + "  # noqa\n"):
            tree = ast.parse(body)
            old_style_node = fact_service_exempt_node(tree)                  # 不傳 text＝舊行為：節點照樣被豁免
            assert old_style_node is not None
            old_rest = _text_without_node(body, old_style_node)
            assert not any(n in old_rest for n in MODULE_NAMES + EXTRA_TOKENS)  # 舊邏輯殘文沒有 token → 舊邏輯會放行
            assert scan_fact_service(body) != []                               # 新邏輯：紅

    def test_extra_tokens_do_not_overlap_the_three_exempt_names_or_the_module_leaf(self):
        """區段合法出現的只有 module 名 twse_market_day 與那三個名稱；確認 EXTRA_TOKENS 與它們不重疊（否則完整詞處理不夠）。"""
        legit = set(FACT_ALLOWED_NAMES) | {"twse_market_day"}
        for tok in EXTRA_TOKENS + ("twse_openapi_client",):
            assert not any(tok in w or w in tok for w in legit), tok

    def test_removing_the_exempt_statement_changes_nothing_else(self):
        """守衛有牙的另一面：真檔若沒有那條頂層 import（例如被改成巢狀），exempt 節點為 None。"""
        text = _real_fact_text().replace(_FACT_IMPORT, "def _late():\n    " + _FACT_IMPORT + "    return 1\n", 1)
        assert fact_service_exempt_node(ast.parse(text)) is None
        assert scan_fact_service(text) != []

    # (g) 豁免不得外溢：同樣的 3 名稱 import 放在任何別的檔，仍須紅
    @pytest.mark.parametrize("other", [
        "src/services/official_twse_cache_fact_service2.py",
        "src/services/ui2/official_twse_cache_fact_service.py",
        "src/official_twse_cache_fact_service.py",
        "scripts/official_twse_cache_fact_service.py",
        "src/services/official_twse_cache_fact.py",
        "src/services/official_twse_cache_producer2.py",
        "src/services/other_caller.py",
        "src/ui2/views/market.py",
        "src/data/stock/other.py",
        "shared/x.py",
        "scripts/x.py",
        "infra/x.py",
        "tools/x.py",
        "app_ui2.py",
        "app.py",
    ])
    def test_the_same_three_name_import_in_any_other_file_turns_red(self, tmp_path, other):
        assert scan_callers(_mk_root(tmp_path, {other: _FACT_IMPORT})) != [], other

    def test_the_exemption_does_not_make_the_fact_service_an_approved_caller(self, tmp_path):
        """讀取層不能 import client 也不能碰 EXTRA_TOKENS——這是「核准 caller」才有的待遇（它們仍是恰兩檔）。"""
        body = "from src.data.stock.twse_openapi_client import fetch_endpoint\nfetch_endpoint('fmtqik')\n"
        assert scan_callers(_mk_root(tmp_path, {FACT_SERVICE_REL: body})) != []
        assert scan_callers(_mk_root(tmp_path / "ok", {APPROVED_CALLER_REL: body, PRODUCER_REL: body})) == []


# ═════════════════════ P1 S1：第 2 個核准 caller（producer）的負控與 AST 形狀鎖 ═════════════════════
class TestProducerExemptionIsExact:
    def test_exemption_only_for_the_exact_producer_path(self, tmp_path):
        body = "from src.data.stock.twse_openapi_client import fetch_endpoint\nfetch_endpoint('fmtqik')\n"
        assert scan_callers(_mk_root(tmp_path, {PRODUCER_REL: body})) == []
        for i, other in enumerate(("src/services/official_twse_cache_producer2.py", "src/services/ui2/official_twse_cache_producer.py",
                                   "src/official_twse_cache_producer.py", "scripts/official_twse_cache_producer.py",
                                   "src/services/official_twse_cache_fact.py")):
            assert scan_callers(_mk_root(tmp_path / f"p{i}", {other: body})) != [], other

    @pytest.mark.parametrize("label,files", [
        ("a_third_caller_next_to_both_approved_ones", {APPROVED_CALLER_REL: "x = 1\n", PRODUCER_REL: "x = 1\n",
                                                       "src/services/third_caller.py": "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}),
        ("the_script_imports_the_client_directly", {PRODUCER_REL: "x = 1\n",
                                                    PRODUCER_IMPORTER_REL: "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}),
        ("the_script_imports_the_parser_directly", {PRODUCER_REL: "x = 1\n",
                                                    PRODUCER_IMPORTER_REL: "from src.data.stock.twse_market_day import parse_fmtqik\n"}),
        ("app_ui2_imports_the_client_directly", {PRODUCER_REL: "x = 1\n", "app_ui2.py": "import src.data.stock.twse_openapi_client\n"}),
        ("a_view_copies_the_endpoint_name", {PRODUCER_REL: "x = 1\n", "src/ui2/views/market.py": "NAME = 'MI_5MINS_HIST'\n"}),
        ("a_workflow_runs_the_client", {PRODUCER_REL: "x = 1\n"}),
    ])
    def test_a_third_caller_turns_red_even_with_both_approved_ones_present(self, tmp_path, label, files):
        root = _mk_root(tmp_path, files)
        if label == "a_workflow_runs_the_client":
            root = _mk_root(tmp_path / "w", {**files, ".github/workflows/x.yml": "run: python -c 'import src.data.stock.twse_openapi_client'\n"})
            assert scan_non_python(root) == [".github/workflows/x.yml"]
            return
        assert scan_callers(root) != [], label


class TestOnlyTheScriptImportsTheProducer:
    """producer 本身只能被 `scripts/update_official_twse_cache.py`（精確路徑）引用；UI2／L5／其他任何檔不得提到它。"""

    @staticmethod
    def referrers(root: Path) -> list[str]:
        out = []
        for rel, path in production_files(root):
            if rel in (PRODUCER_REL, PRODUCER_IMPORTER_REL):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(t in text for t in PRODUCER_TOKENS):
                out.append(rel)
        return out

    def test_real_repo(self):
        assert self.referrers(ROOT) == []
        text = (ROOT / PRODUCER_IMPORTER_REL).read_text(encoding="utf-8")
        assert all(t in text for t in PRODUCER_TOKENS), "守衛空轉：script 找不到 producer 的引用"

    @pytest.mark.parametrize("rel", ["src/ui2/views/market.py", "src/ui2/shell/app.py", "src/services/ui2/real_feed.py",
                                     "src/services/ui2/real_canonical.py", "shared/ui2_contract/models.py", "app.py", "app_ui2.py",
                                     "scripts/x.py", "scripts/update_official_twse_cache2.py", "tools/x.py", "src/app_ui2.py",
                                     "src/services/official_market_day_service.py"])
    @pytest.mark.parametrize("tok", PRODUCER_TOKENS)
    def test_has_teeth(self, tmp_path, rel, tok):
        root = _mk_root(tmp_path, {rel: f"X = '{tok}'\n", PRODUCER_REL: "x = 1\n", PRODUCER_IMPORTER_REL: "x = 1\n"})
        assert self.referrers(root) == [rel]

    def test_the_two_approved_callers_do_not_reference_each_other(self):
        for rel, toks in ((APPROVED_CALLER_REL, PRODUCER_TOKENS), (PRODUCER_REL, APPROVED_CALLER_TOKENS)):
            text = (ROOT / rel).read_text(encoding="utf-8")
            assert not any(t in text for t in toks), rel

    def test_no_ui2_file_references_the_cache_fact_reader_yet(self):
        """S1 不含 UI2 接線：`src/ui2/**`、`src/services/ui2/**`、`app_ui2.py` 都不得提到讀取層（接線屬 #1311 合併後的下一切片）。"""
        for rel, path in production_files(ROOT):
            if rel.startswith(("src/ui2/", "src/services/ui2/")) or rel == "app_ui2.py":
                assert "official_twse_cache" not in path.read_text(encoding="utf-8", errors="replace"), rel


#: producer 允許的 import（模組 → 名稱集合；只准 `from X import a, b`；⛔ `import X`／萬用字元／別名／相對 import）。
PRODUCER_IMPORTS: dict[str, frozenset[str]] = {
    "src.data.stock.twse_market_day": frozenset({"ENDPOINT_FMTQIK", "parse_fmtqik"}),
    "src.data.stock.twse_openapi_client": frozenset({"ERR_REJECTED", "fetch_endpoint"}),
}
PRODUCER_FORBIDDEN_TEXT = ("mi_5mins", "pair_facts_and_ohlc", "parse_mi_5mins_hist", "indexohlcrow", "url_mi_5mins", "result_from_fetch",
                           "run_local_lookup", "stock_local_lookup_service", "ui2_local_ohlcv_dir", "ui2_local_finmind",
                           "official_market_day_service", "run_official_market_day", "to_parquet", "read_csv", "streamlit", "session_state")
PRODUCER_BANNED_IMPORT_ROOTS = frozenset({"streamlit", "pandas", "numpy", "requests", "yfinance", "FinMind", "socket", "urllib", "http", "subprocess",
                                          "sqlite3", "shutil", "tempfile", "logging", "importlib", "os", "json", "pathlib", "threading", "time"})
PRODUCER_LOOP_TYPES = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.Lambda)
#: 只有這個函式可以讀時鐘（核心 `_update` 不碰時鐘）。
PRODUCER_CLOCK_FUNCTION = "_current_utc"


def check_producer_shape(source: str) -> list[str]:
    """producer 的形狀鎖（純函式：吃原始碼字串、回違規清單；對真檔必須空、對注入違規的假檔必須非空）。"""
    bad: list[str] = []
    low = source.lower()
    bad += [f"forbidden_text:{t}" for t in PRODUCER_FORBIDDEN_TEXT if t in low]
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return bad + ["syntax_error"]
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in PRODUCER_BANNED_IMPORT_ROOTS or any(m in a.name for m in MODULE_NAMES):
                    bad.append(f"import:{a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level != 0:
                bad.append(f"relative_import:{'.' * n.level}{mod}")
            if mod.split(".")[0] in PRODUCER_BANNED_IMPORT_ROOTS:
                bad.append(f"banned_import:{mod}")
            if any(m in mod for m in MODULE_NAMES):
                allowed = PRODUCER_IMPORTS.get(mod)
                if allowed is None:
                    bad.append(f"import_module_not_allowed:{mod}")
                    continue
                for a in n.names:
                    if a.asname is not None or a.name == "*" or a.name not in allowed:
                        bad.append(f"import_name_not_allowed:{mod}.{a.name}")
    fetch_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "fetch_endpoint"]
    if len(fetch_calls) != 1:
        bad.append(f"fetch_endpoint_call_count={len(fetch_calls)}")
    if sum(1 for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "fetch_endpoint") != 1:
        bad.append("fetch_endpoint_name_used_outside_its_single_call")             # 別名／傳遞／存進變數都不行
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and n.attr in ("fetch_endpoint", "ENDPOINT_MI_5MINS_HIST"):
            bad.append(f"attribute:{n.attr}")
        if isinstance(n, ast.Name) and n.id in ("ENDPOINT_MI_5MINS_HIST", "pair_facts_and_ohlc"):
            bad.append(f"name:{n.id}")
    for c in fetch_calls:
        if not (len(c.args) == 1 and isinstance(c.args[0], ast.Name) and c.args[0].id == "ENDPOINT_FMTQIK"):
            bad.append("fetch_endpoint_must_be_called_with_exactly_ENDPOINT_FMTQIK_as_its_only_positional_argument")
        if c.keywords:
            bad.append(f"fetch_endpoint_must_take_no_keywords:{sorted(str(k.arg) for k in c.keywords)}")
    parent: dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    for c in fetch_calls:
        anc = parent.get(c)
        enclosing_fn = None
        while anc is not None:
            if isinstance(anc, PRODUCER_LOOP_TYPES):
                bad.append(f"fetch_endpoint_inside_{type(anc).__name__}")
            if enclosing_fn is None and isinstance(anc, (ast.FunctionDef, ast.AsyncFunctionDef)):
                enclosing_fn = anc
            anc = parent.get(anc)
        if enclosing_fn is None:
            bad.append("fetch_endpoint_called_at_module_level")
        else:
            self_calls = [n for n in ast.walk(enclosing_fn) if isinstance(n, ast.Call)
                          and ((isinstance(n.func, ast.Name) and n.func.id == enclosing_fn.name)
                               or (isinstance(n.func, ast.Attribute) and n.func.attr == enclosing_fn.name))]
            if self_calls:
                bad.append(f"fetch_endpoint_inside_recursive_function:{enclosing_fn.name}")
    parse_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "parse_fmtqik"]
    if len(parse_calls) != 1:
        bad.append(f"parse_fmtqik_call_count={len(parse_calls)}")
    names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    if names & {"print", "open", "eval", "exec", "__import__", "getattr", "setattr", "compile"}:
        bad.append(f"banned_call:{sorted(names & {'print', 'open', 'eval', 'exec', '__import__', 'getattr', 'setattr', 'compile'})}")
    # 時鐘：只有 `_current_utc` 可以讀（`.now()`／`.utcnow()`／`.today()`）
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        if fn.name == PRODUCER_CLOCK_FUNCTION:
            continue
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("now", "utcnow", "today"):
                bad.append(f"clock_read_outside_{PRODUCER_CLOCK_FUNCTION}:{fn.name}")
    return bad


def _producer_src() -> str:
    return (ROOT / PRODUCER_REL).read_text(encoding="utf-8")


_PRODUCER_CALL_LINE = "    fetched = fetch(ENDPOINT_FMTQIK) if fetch is not None else fetch_endpoint(ENDPOINT_FMTQIK)\n"
_PRODUCER_CLIENT_IMPORT = "from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint\n"
_PRODUCER_PARSER_IMPORT = "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, parse_fmtqik\n"


#: G3：CLI 腳本的 import 集合（精確；FMTQIK producer ＋ 11755 姊妹 producer；其他任何模組一律紅）。
SCRIPT_ALLOWED_MODULES = frozenset({"__future__", "argparse", "sys", "pathlib", "src.services.official_twse_cache_producer",
                                    "src.services.official_twse_mi5mins_cache_producer"})


def script_import_modules(text: str) -> frozenset[str]:
    mods: set[str] = set()
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, ast.Import):
            mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add(n.module or "")
    return frozenset(mods)


class TestProducerShapeLock:
    def test_the_real_producer_has_exactly_the_approved_shape(self):
        assert check_producer_shape(_producer_src()) == []

    def test_the_real_file_imports_exactly_the_allowlist(self):
        got: dict[str, set[str]] = {}
        mods = set()
        for n in ast.walk(ast.parse(_producer_src())):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
                if n.module and any(m in n.module for m in MODULE_NAMES):
                    got.setdefault(n.module, set()).update(a.name for a in n.names)
        assert {k: frozenset(v) for k, v in got.items()} == PRODUCER_IMPORTS
        assert mods == {"__future__", "hashlib", "dataclasses", "datetime", "src.data.stock.official_cache_store",
                        "src.data.stock.twse_market_day", "src.data.stock.twse_openapi_client"}

    def test_the_core_does_not_touch_the_clock(self):
        tree = ast.parse(_producer_src())
        update = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_update")
        assert [n for n in ast.walk(update) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in ("now", "utcnow", "today")] == []
        clock_callers = [fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                         for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "now"]
        assert set(clock_callers) == {PRODUCER_CLOCK_FUNCTION}

    @pytest.mark.parametrize("label,old,new", [
        ("second_endpoint_constant", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)"),
        ("string_endpoint_literal", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint('fmtqik')"),
        ("extra_positional_arg", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint(ENDPOINT_FMTQIK, 1)"),
        ("keyword_transport", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint(ENDPOINT_FMTQIK, transport=None)"),
        ("keyword_cooldown", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint(ENDPOINT_FMTQIK, cooldown=None)"),
        ("starstar_kwargs", "else fetch_endpoint(ENDPOINT_FMTQIK)", "else fetch_endpoint(ENDPOINT_FMTQIK, **{})"),
        ("alias_import_client", _PRODUCER_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint as fe\n"),
        ("extra_name_from_client", _PRODUCER_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import ERR_REJECTED, ALLOWED_URLS, fetch_endpoint\n"),
        ("star_import_client", _PRODUCER_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import *\n"),
        ("parser_extra_name", _PRODUCER_PARSER_IMPORT, "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, parse_fmtqik, pair_facts_and_ohlc\n"),
        ("parser_result_from_fetch", _PRODUCER_PARSER_IMPORT, "from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, parse_fmtqik, result_from_fetch\n"),
        ("module_import_client", "import hashlib\n", "import hashlib\nimport src.data.stock.twse_openapi_client\n"),
        ("requests_import", "import hashlib\n", "import hashlib\nimport requests\n"),
        ("os_import", "import hashlib\n", "import hashlib\nimport os\n"),
        ("relative_import", "import hashlib\n", "import hashlib\nfrom . import x\n"),
        ("forbidden_text_comment", "# ── 具名常數", "# mi_5mins\n# ── 具名常數"),
        ("print_call", "    moment_utc = moment.astimezone(timezone.utc)\n", "    print('x')\n    moment_utc = moment.astimezone(timezone.utc)\n"),
        ("open_call", "    moment_utc = moment.astimezone(timezone.utc)\n", "    open('f')\n    moment_utc = moment.astimezone(timezone.utc)\n"),
        ("clock_in_core", "    moment_utc = moment.astimezone(timezone.utc)\n", "    _t = datetime.now(timezone.utc)\n    moment_utc = moment.astimezone(timezone.utc)\n"),
        ("second_fetch_call", _PRODUCER_CALL_LINE, _PRODUCER_CALL_LINE + "    fetch_endpoint(ENDPOINT_FMTQIK)\n"),
        ("fetch_name_aliased", _PRODUCER_CALL_LINE, _PRODUCER_CALL_LINE + "    _f = fetch_endpoint\n"),
        ("second_parse_call", "    body = bytes(fetched.body)\n", "    parse_fmtqik(fetched.body, today=taipei.date(), fetched_at=fetched.fetched_at)\n    body = bytes(fetched.body)\n"),
        ("no_parse_call", "parse_fmtqik(fetched.body,", "dict(fetched.body,"),
        # 單一呼叫點被迴圈／推導式／lambda／遞迴包覆（失敗時可重打）＝形狀鎖必紅
        ("fetch_inside_for_loop", _PRODUCER_CALL_LINE, "    for _i in range(3):\n        fetched = fetch_endpoint(ENDPOINT_FMTQIK)\n"),
        ("fetch_inside_while_loop", _PRODUCER_CALL_LINE, "    while True:\n        fetched = fetch_endpoint(ENDPOINT_FMTQIK)\n        break\n"),
        ("fetch_inside_list_comprehension", _PRODUCER_CALL_LINE, "    fetched = [fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3)][-1]\n"),
        ("fetch_inside_generator", _PRODUCER_CALL_LINE, "    fetched = next(fetch_endpoint(ENDPOINT_FMTQIK) for _i in range(3))\n"),
        ("fetch_inside_lambda", _PRODUCER_CALL_LINE, "    fetched = (lambda: fetch_endpoint(ENDPOINT_FMTQIK))()\n"),
        ("fetch_inside_recursive_function", _PRODUCER_CALL_LINE,
         _PRODUCER_CALL_LINE + "    if False:\n        _update(moment, cache_dir=cache_dir, fetch=fetch, dry_run=dry_run)\n"),
    ])
    def test_shape_lock_has_teeth(self, label, old, new):
        src = _producer_src()
        assert src.count(old) >= 1, (label, "守衛測試的錨點已不存在")
        mutated = src.replace(old, new, 1)
        assert mutated != src
        assert check_producer_shape(mutated) != [], label

    def test_removing_the_fetch_call_turns_red_too(self):
        assert check_producer_shape(_producer_src().replace("else fetch_endpoint(ENDPOINT_FMTQIK)", "else None")) != []

    def test_the_script_only_imports_the_producer(self):
        tree = ast.parse((ROOT / PRODUCER_IMPORTER_REL).read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
        assert script_import_modules((ROOT / PRODUCER_IMPORTER_REL).read_text(encoding="utf-8")) == SCRIPT_ALLOWED_MODULES
        assert mods == SCRIPT_ALLOWED_MODULES

    @pytest.mark.parametrize("label,old,new", [
        ("extra_non_approved_module", "import argparse\n", "import argparse\nimport json\n"),
        ("client_imported_directly", "import argparse\n", "import argparse\nfrom src.data.stock.twse_openapi_client import fetch_endpoint\n"),
        ("store_imported_directly", "import argparse\n", "import argparse\nimport src.data.stock.official_cache_store\n"),
        ("the_new_producer_import_removed", "from src.services.official_twse_mi5mins_cache_producer import (", "from src.services.official_twse_mi5mins_cache_producer2 import ("),
        ("a_third_producer", "import argparse\n", "import argparse\nfrom src.services.official_twse_third_producer import x\n"),
    ])
    def test_the_script_import_set_check_has_teeth(self, label, old, new):
        text = (ROOT / PRODUCER_IMPORTER_REL).read_text(encoding="utf-8")
        assert text.count(old) >= 1, (label, "錨點已不存在")
        assert script_import_modules(text.replace(old, new, 1)) != SCRIPT_ALLOWED_MODULES, label


# ═════════════ STK-TWSE-OPENAPI-AUTO PR1：11755 姊妹 producer（第 3 個核准 caller）的守衛 ═════════════
# G1（名單 +1）見上方 `APPROVED_CALLERS`；G2（本區：形狀鎖＋唯一 importer 鎖）、G3（CLI import 集合）。
class TestSecondProducerExemptionIsExact:
    def test_exemption_only_for_the_exact_new_producer_path(self, tmp_path):
        body = "from src.data.stock.twse_openapi_client import fetch_endpoint\nfetch_endpoint('mi_5mins_hist')\n"
        assert scan_callers(_mk_root(tmp_path, {PRODUCER2_REL: body})) == []
        for i, other in enumerate(("src/services/official_twse_mi5mins_cache_producer2.py", "src/services/ui2/official_twse_mi5mins_cache_producer.py",
                                   "src/official_twse_mi5mins_cache_producer.py", "scripts/official_twse_mi5mins_cache_producer.py",
                                   "src/services/official_twse_mi5mins.py")):
            assert scan_callers(_mk_root(tmp_path / f"q{i}", {other: body})) != [], other

    def test_a_fourth_caller_turns_red_even_with_the_three_approved_ones_present(self, tmp_path):
        files = {APPROVED_CALLER_REL: "x = 1\n", PRODUCER_REL: "x = 1\n", PRODUCER2_REL: "x = 1\n",
                 "src/services/fourth_caller.py": "from src.data.stock.twse_openapi_client import fetch_endpoint\n"}
        assert scan_callers(_mk_root(tmp_path, files)) != []

    def test_the_endpoint_name_is_still_banned_everywhere_except_the_three_approved_files(self, tmp_path):
        files = {PRODUCER2_REL: "x = 1\n", "src/services/x.py": "NAME = 'MI_5MINS_HIST'\n"}
        assert scan_callers(_mk_root(tmp_path, files)) != []


class TestOnlyTheScriptImportsTheSecondProducer:
    """11755 姊妹 producer 只能被 `scripts/update_official_twse_cache.py`（精確路徑）引用；UI2／L5／其他任何檔（含 FMTQIK producer）不得提到它。"""

    @staticmethod
    def referrers(root: Path) -> list[str]:
        out = []
        for rel, path in production_files(root):
            if rel in (PRODUCER2_REL, PRODUCER_IMPORTER_REL):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(t in text for t in PRODUCER2_TOKENS):
                out.append(rel)
        return out

    def test_real_repo(self):
        assert self.referrers(ROOT) == []
        text = (ROOT / PRODUCER_IMPORTER_REL).read_text(encoding="utf-8")
        assert all(t in text for t in PRODUCER2_TOKENS), "守衛空轉：script 找不到 11755 姊妹 producer 的引用"

    @pytest.mark.parametrize("rel", ["src/ui2/views/market.py", "src/services/ui2/real_feed.py", "shared/ui2_contract/models.py", "app.py", "app_ui2.py",
                                     "scripts/x.py", "scripts/update_official_twse_cache2.py", "tools/x.py", "src/app_ui2.py",
                                     "src/services/official_market_day_service.py", PRODUCER_REL])
    @pytest.mark.parametrize("tok", PRODUCER2_TOKENS)
    def test_has_teeth(self, tmp_path, rel, tok):
        root = _mk_root(tmp_path, {rel: f"X = '{tok}'\n", PRODUCER2_REL: "x = 1\n", PRODUCER_IMPORTER_REL: "x = 1\n"})
        assert self.referrers(root) == [rel]

    def test_the_three_approved_callers_do_not_reference_each_other(self):
        tokens_by_file = {APPROVED_CALLER_REL: APPROVED_CALLER_TOKENS, PRODUCER_REL: PRODUCER_TOKENS, PRODUCER2_REL: PRODUCER2_TOKENS}
        for rel in tokens_by_file:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for other, toks in tokens_by_file.items():
                if other != rel:
                    assert not any(t in text for t in toks), (rel, other)


#: 姊妹 producer 允許的 import（模組 → 名稱集合；只准 `from X import a, b`；⛔ `import X`／萬用字元／別名／相對 import）。
PRODUCER2_IMPORTS: dict[str, frozenset[str]] = {
    "src.data.stock.twse_market_day": frozenset({"ENDPOINT_MI_5MINS_HIST", "parse_mi_5mins_hist"}),
    "src.data.stock.twse_openapi_client": frozenset({"ERR_REJECTED", "fetch_endpoint"}),
}
PRODUCER2_ALLOWED_MODULES = frozenset({"__future__", "hashlib", "dataclasses", "datetime", "shared.official_twse_cache_constants",
                                       "shared.mi5mins_source_switch",   # 有意識接鏈：與 CSV 記憶體路徑互斥的 L0 旗標（只讀值；GPT L 段 L1）
                                       "src.data.stock.official_cache_store", "src.data.stock.twse_market_day", "src.data.stock.twse_openapi_client"})
#: 姊妹 producer 的任何位置（含 docstring／註解）都不得出現（大小寫不拘）：FMTQIK 的解析／配對符號、其他核准 caller 與 FMTQIK producer 的字樣、UI／pandas 之類。
PRODUCER2_FORBIDDEN_TEXT = ("pair_facts_and_ohlc", "result_from_fetch", "parse_fmtqik", "indexohlcrow", "url_mi_5mins",
                            "official_twse_cache_producer", "run_fmtqik_cache_update", "official_market_day_service", "run_official_market_day",
                            "run_local_lookup", "stock_local_lookup_service", "ui2_local_ohlcv_dir", "ui2_local_finmind",
                            "to_parquet", "read_csv", "streamlit", "session_state")
PRODUCER2_BANNED_CALLS = {"print", "open", "eval", "exec", "__import__", "getattr", "setattr", "compile"}


def check_producer2_shape(source: str) -> list[str]:
    """11755 姊妹 producer 的形狀鎖（純函式：吃原始碼字串、回違規清單；對真檔必須空、對注入違規的假檔必須非空）。
    與 `check_producer_shape` 同一套規則，端點換成 11755：恰 1 次 `fetch_endpoint(ENDPOINT_MI_5MINS_HIST)`、零關鍵字、非迴圈／遞迴／lambda／推導式、
    恰 1 次 `parse_mi_5mins_hist`、import 白名單、時鐘單點；不得碰 FMTQIK 端點常數。"""
    bad: list[str] = []
    low = source.lower()
    bad += [f"forbidden_text:{t}" for t in PRODUCER2_FORBIDDEN_TEXT if t in low]
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return bad + ["syntax_error"]
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] in PRODUCER_BANNED_IMPORT_ROOTS or any(m in a.name for m in MODULE_NAMES):
                    bad.append(f"import:{a.name}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level != 0:
                bad.append(f"relative_import:{'.' * n.level}{mod}")
            if mod.split(".")[0] in PRODUCER_BANNED_IMPORT_ROOTS:
                bad.append(f"banned_import:{mod}")
            if any(m in mod for m in MODULE_NAMES):
                allowed = PRODUCER2_IMPORTS.get(mod)
                if allowed is None:
                    bad.append(f"import_module_not_allowed:{mod}")
                    continue
                for a in n.names:
                    if a.asname is not None or a.name == "*" or a.name not in allowed:
                        bad.append(f"import_name_not_allowed:{mod}.{a.name}")
    all_mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            all_mods |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            all_mods.add(n.module or "")
    if all_mods - PRODUCER2_ALLOWED_MODULES:
        bad.append(f"import_set_not_allowed:{sorted(all_mods - PRODUCER2_ALLOWED_MODULES)}")
    fetch_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "fetch_endpoint"]
    if len(fetch_calls) != 1:
        bad.append(f"fetch_endpoint_call_count={len(fetch_calls)}")
    if sum(1 for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "fetch_endpoint") != 1:
        bad.append("fetch_endpoint_name_used_outside_its_single_call")
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and n.attr in ("fetch_endpoint", "ENDPOINT_MI_5MINS_HIST", "ENDPOINT_FMTQIK"):
            bad.append(f"attribute:{n.attr}")
        if isinstance(n, ast.Name) and n.id in ("ENDPOINT_FMTQIK", "pair_facts_and_ohlc"):
            bad.append(f"name:{n.id}")
    for c in fetch_calls:
        if not (len(c.args) == 1 and isinstance(c.args[0], ast.Name) and c.args[0].id == "ENDPOINT_MI_5MINS_HIST"):
            bad.append("fetch_endpoint_must_be_called_with_exactly_ENDPOINT_MI_5MINS_HIST_as_its_only_positional_argument")
        if c.keywords:
            bad.append(f"fetch_endpoint_must_take_no_keywords:{sorted(str(k.arg) for k in c.keywords)}")
    parent: dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parent[c] = n
    for c in fetch_calls:
        anc = parent.get(c)
        enclosing_fn = None
        while anc is not None:
            if isinstance(anc, PRODUCER_LOOP_TYPES):
                bad.append(f"fetch_endpoint_inside_{type(anc).__name__}")
            if enclosing_fn is None and isinstance(anc, (ast.FunctionDef, ast.AsyncFunctionDef)):
                enclosing_fn = anc
            anc = parent.get(anc)
        if enclosing_fn is None:
            bad.append("fetch_endpoint_called_at_module_level")
        else:
            self_calls = [n for n in ast.walk(enclosing_fn) if isinstance(n, ast.Call)
                          and ((isinstance(n.func, ast.Name) and n.func.id == enclosing_fn.name)
                               or (isinstance(n.func, ast.Attribute) and n.func.attr == enclosing_fn.name))]
            if self_calls:
                bad.append(f"fetch_endpoint_inside_recursive_function:{enclosing_fn.name}")
    parse_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "parse_mi_5mins_hist"]
    if len(parse_calls) != 1:
        bad.append(f"parse_mi_5mins_hist_call_count={len(parse_calls)}")
    names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    if names & PRODUCER2_BANNED_CALLS:
        bad.append(f"banned_call:{sorted(names & PRODUCER2_BANNED_CALLS)}")
    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        if fn.name == PRODUCER_CLOCK_FUNCTION:
            continue
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("now", "utcnow", "today"):
                bad.append(f"clock_read_outside_{PRODUCER_CLOCK_FUNCTION}:{fn.name}")
    return bad


def _producer2_src() -> str:
    return (ROOT / PRODUCER2_REL).read_text(encoding="utf-8")


_PRODUCER2_CALL_LINE = "    fetched = fetch(ENDPOINT_MI_5MINS_HIST) if fetch is not None else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n"
_PRODUCER2_CLIENT_IMPORT = "from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint\n"
_PRODUCER2_PARSER_IMPORT = "from src.data.stock.twse_market_day import ENDPOINT_MI_5MINS_HIST, parse_mi_5mins_hist\n"


class TestProducer2ShapeLock:
    def test_the_real_producer2_has_exactly_the_approved_shape(self):
        assert check_producer2_shape(_producer2_src()) == []

    def test_the_real_file_imports_exactly_the_allowlist(self):
        got: dict[str, set[str]] = {}
        mods = set()
        for n in ast.walk(ast.parse(_producer2_src())):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
                if n.module and any(m in n.module for m in MODULE_NAMES):
                    got.setdefault(n.module, set()).update(a.name for a in n.names)
        assert {k: frozenset(v) for k, v in got.items()} == PRODUCER2_IMPORTS
        assert mods == PRODUCER2_ALLOWED_MODULES

    def test_the_core_does_not_touch_the_clock(self):
        tree = ast.parse(_producer2_src())
        update = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_update")
        assert [n for n in ast.walk(update) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in ("now", "utcnow", "today")] == []

    def test_the_real_file_has_no_date_or_value_literals(self):
        import re
        text = _producer2_src()
        assert re.search(r"\b20[0-9]{2}-[01][0-9]-[0-3][0-9]\b", text) is None
        assert re.search(r"\b1[0-9]{2}[01][0-9][0-3][0-9]\b", text) is None

    @pytest.mark.parametrize("label,old,new", [
        ("fmtqik_endpoint_constant", _PRODUCER2_CALL_LINE, "    fetched = fetch_endpoint(ENDPOINT_FMTQIK)\n"),
        ("string_endpoint_literal", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else fetch_endpoint('mi_5mins_hist')"),
        ("extra_positional_arg", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST, 1)"),
        ("keyword_transport", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST, transport=None)"),
        ("keyword_cooldown", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST, cooldown=None)"),
        ("starstar_kwargs", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else fetch_endpoint(ENDPOINT_MI_5MINS_HIST, **{})"),
        ("second_fetch_call", _PRODUCER2_CALL_LINE, _PRODUCER2_CALL_LINE + "    fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n"),
        ("fetch_name_aliased", _PRODUCER2_CALL_LINE, "    _fe = fetch_endpoint\n" + _PRODUCER2_CALL_LINE),
        ("fetch_as_attribute", _PRODUCER2_CALL_LINE, "    fetched = fe.fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n"),
        ("alias_import", _PRODUCER2_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import ERR_REJECTED, fetch_endpoint as fe\n"),
        ("extra_name_from_client", _PRODUCER2_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import ALLOWED_URLS, ERR_REJECTED, fetch_endpoint\n"),
        ("star_import", _PRODUCER2_CLIENT_IMPORT, "from src.data.stock.twse_openapi_client import *\n"),
        ("fmtqik_parser_name", _PRODUCER2_PARSER_IMPORT, "from src.data.stock.twse_market_day import ENDPOINT_MI_5MINS_HIST, parse_mi_5mins_hist, parse_fmtqik\n"),
        ("pair_symbol_imported", _PRODUCER2_PARSER_IMPORT, "from src.data.stock.twse_market_day import ENDPOINT_MI_5MINS_HIST, parse_mi_5mins_hist, pair_facts_and_ohlc\n"),
        ("module_import", "import hashlib\n", "import hashlib\nimport src.data.stock.twse_openapi_client\n"),
        ("streamlit_import", "import hashlib\n", "import hashlib\nimport streamlit as st\n"),
        ("requests_import", "import hashlib\n", "import hashlib\nimport requests\n"),
        ("pandas_import", "import hashlib\n", "import hashlib\nimport pandas as pd\n"),
        ("os_import", "import hashlib\n", "import hashlib\nimport os\n"),
        ("time_import", "import hashlib\n", "import hashlib\nimport time\n"),
        ("extra_repo_module_import", "import hashlib\n", "import hashlib\nfrom src.services.other_service import x\n"),
        ("print_call", "    moment_utc = moment.astimezone(timezone.utc)\n", "    print('x')\n    moment_utc = moment.astimezone(timezone.utc)\n"),
        ("open_call", "    moment_utc = moment.astimezone(timezone.utc)\n", "    open('f')\n    moment_utc = moment.astimezone(timezone.utc)\n"),
        ("clock_read_in_core", "    moment_utc = moment.astimezone(timezone.utc)\n", "    moment_utc = datetime.now(timezone.utc)\n"),
        ("second_parse_call", "    body = bytes(fetched.body)\n", "    parse_mi_5mins_hist(fetched.body, today=taipei.date(), fetched_at=fetched.fetched_at)\n    body = bytes(fetched.body)\n"),
        ("no_parse_call", "parse_mi_5mins_hist(fetched.body,", "dict(fetched.body,"),
        ("fmtqik_producer_name_in_text", "# ── 日快照 ─", "# official_twse_cache_producer\n# ── 日快照 ─"),
        # 單一呼叫點被迴圈／推導式／lambda／遞迴包覆（失敗時可重打）＝形狀鎖必紅
        ("fetch_inside_for_loop", _PRODUCER2_CALL_LINE, "    for _i in range(3):\n        fetched = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n"),
        ("fetch_inside_while_loop", _PRODUCER2_CALL_LINE, "    while True:\n        fetched = fetch_endpoint(ENDPOINT_MI_5MINS_HIST)\n        break\n"),
        ("fetch_inside_list_comprehension", _PRODUCER2_CALL_LINE, "    fetched = [fetch_endpoint(ENDPOINT_MI_5MINS_HIST) for _i in range(3)][-1]\n"),
        ("fetch_inside_generator", _PRODUCER2_CALL_LINE, "    fetched = next(fetch_endpoint(ENDPOINT_MI_5MINS_HIST) for _i in range(3))\n"),
        ("fetch_inside_lambda", _PRODUCER2_CALL_LINE, "    fetched = (lambda: fetch_endpoint(ENDPOINT_MI_5MINS_HIST))()\n"),
        ("fetch_inside_recursive_function", _PRODUCER2_CALL_LINE,
         _PRODUCER2_CALL_LINE + "    if False:\n        _update(moment, cache_dir=cache_dir, fetch=fetch, dry_run=dry_run, notice_text=notice_text)\n"),
    ])
    def test_shape_lock_has_teeth(self, label, old, new):
        src = _producer2_src()
        assert src.count(old) >= 1, (label, "守衛測試的錨點已不存在")
        mutated = src.replace(old, new, 1)
        assert mutated != src
        assert check_producer2_shape(mutated) != [], label

    def test_removing_the_fetch_call_turns_red_too(self):
        assert check_producer2_shape(_producer2_src().replace("else fetch_endpoint(ENDPOINT_MI_5MINS_HIST)", "else None")) != []

    def test_the_p1_shape_lock_still_rejects_the_new_producer_so_the_two_locks_are_not_interchangeable(self):
        """對照：FMTQIK 的形狀鎖對姊妹檔必紅（端點常數、解析函式、禁字都不同），反之亦然——兩把鎖各管各的檔。"""
        assert check_producer_shape(_producer2_src()) != []
        assert check_producer2_shape(_producer_src()) != []


class TestCsvPathExemptionIsExact:
    """11755 CSV 記憶體路徑的豁免：只限精確單檔、只限 `MI_5MINS_HIST` 這一個 token；其餘照掃（負控）。"""

    def test_exact_file_may_name_the_endpoint_only(self, tmp_path):
        assert scan_callers(_mk_root(tmp_path, {CSV_PATH_REL: "URL = 'https://x/indicesReport/MI_5MINS_HIST?response=open_data'\n"})) == []

    @pytest.mark.parametrize("body", [
        "from src.data.stock.twse_openapi_client import fetch_endpoint\n",
        "from src.data.stock import twse_market_day\n",
        "x = 'fetch_endpoint'\n",
        "x = 'parse_mi_5mins_hist'\n",
        "x = 'twse_openapi_client'\n",
    ])
    def test_exempt_file_still_cannot_touch_the_client_or_parser(self, tmp_path, body):
        assert scan_callers(_mk_root(tmp_path, {CSV_PATH_REL: body})) != []

    @pytest.mark.parametrize("other", [
        "src/services/official_twse_mi5mins_csv_inmemory2.py", "src/official_twse_mi5mins_csv_inmemory.py",
        "src/services/ui2/official_twse_mi5mins_csv_inmemory.py", "shared/mi5mins_source_switch.py",
    ])
    def test_no_other_file_gets_the_exemption(self, tmp_path, other):
        assert scan_callers(_mk_root(tmp_path, {other: "URL = 'MI_5MINS_HIST'\n"})) != []
