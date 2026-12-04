"""P3 個人持股唯讀接入 —— L0／L1 靜態（AST）守衛。每條守衛都有 mutation 負控（注入違規片段必須被抓到）。

結論為作者自跑，未經第二組驗證。AST 守衛是 defense-in-depth，不是窮舉證明；行為面的證明見
`tests/test_p3_holdings_client.py`（假 transport 記錄實際送出的請求）。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
L1_REL = "src/data/portfolio/sheet_readonly_client.py"
L0_FILES_REL = ("shared/sheet_readonly_oauth_policy.py", "shared/ui2_contract/holdings_auth.py",
                "shared/ui2_contract/holdings_reasons.py", "shared/ui2_contract/holdings_read_outcome.py")
NEW_PRODUCT_REL = (L1_REL,) + L0_FILES_REL
FIXTURE_REL = "tests/fixtures/sheet_readonly_fake_transport.py"


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _imports(tree: ast.AST) -> list[tuple[int, str, tuple[str, ...]]]:
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out += [(n.lineno, a.name, ()) for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            out.append((n.lineno, ("." * n.level) + (n.module or ""), tuple(a.name for a in n.names)))
    return out


def _idents(tree: ast.AST) -> list[tuple[int, str]]:
    """所有識別字：名稱、屬性、別名、參數、函式／類別名、關鍵字參數。"""
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name):
            out.append((n.lineno, n.id))
        elif isinstance(n, ast.Attribute):
            out.append((n.lineno, n.attr))
        elif isinstance(n, ast.alias):
            out += [(getattr(n, "lineno", 0), x) for x in n.name.split(".")]
            if n.asname:
                out.append((getattr(n, "lineno", 0), n.asname))
        elif isinstance(n, ast.arg):
            out.append((n.lineno, n.arg))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.append((n.lineno, n.name))
        elif isinstance(n, ast.keyword) and n.arg:
            out.append((getattr(n.value, "lineno", 0), n.arg))
    return out


def _str_consts(tree: ast.AST) -> list[tuple[int, str]]:
    return [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


# ════════════════════════════════════════════════════════════════════
# 守衛 A：L1 的 import 白名單（比「禁用清單」更嚴）＋ 規格點名的禁用清單
# ════════════════════════════════════════════════════════════════════
_L1_ALLOWED_MODULES = frozenset({
    "__future__", "base64", "json", "logging", "math", "re", "time", "urllib.parse", "dataclasses", "typing",
    "infra.oauth", "shared", "src.data.portfolio",
    "src.data.portfolio.oauth_nonce_store", "src.data.portfolio.gsheet_portfolio", "requests",
})
#: 只准從 `gsheet_portfolio` 取表頭常數與純解析器。2026-12 撤回 tally 層後，`tally_portfolio_records`／`PortfolioReadTally`／
#: `READ_SCHEMA_MISMATCH` **不再在白名單內**（收緊）；`load_portfolio_tallied`（走 gspread／舊 OAuth）與任何 save_*／delete_*／_ws*
#: 仍禁止（由 `_FORBIDDEN_NAME_RX` 另守）。
_L1_GSHEET_PORTFOLIO_ALLOWED_NAMES = frozenset({"_HEADERS", "parse_portfolio_records"})
_L1_INFRA_OAUTH_ALLOWED_NAMES = frozenset({"OAuthError", "generate_state", "sanitize_error_code"})
_L1_PORTFOLIO_PKG_ALLOWED_NAMES = frozenset({"oauth_nonce_store"})
_L1_SHARED_ALLOWED_NAMES = frozenset({"sheet_readonly_oauth_policy"})
_L1_PROJECT_ROOTS = frozenset({"src", "infra", "shared"})


def check_l1_imports(source: str) -> list[str]:
    bad = []
    for ln, mod, names in _imports(ast.parse(source)):
        if mod.startswith("."):
            bad.append(f"L{ln}: 禁止相對 import {mod}")
        elif mod not in _L1_ALLOWED_MODULES:
            bad.append(f"L{ln}: import {mod} 不在 L1 白名單")
        elif not names and mod.split(".")[0] in _L1_PROJECT_ROOTS:
            # 純 `import X [as Y]`（`_imports` 對 ast.Import 回 names=()）：專案內模組只准 `from X import <白名單名稱>`。
            # 否則 `import …gsheet_portfolio as G` 後以屬性取用（G.load_portfolio_tallied／G.save_*）會繞過名稱白名單。
            bad.append(f"L{ln}: 專案內模組禁止模組級 `import {mod}`（只准 from … import <白名單名稱>）")
        elif mod == "src.data.portfolio.gsheet_portfolio" and not set(names) <= _L1_GSHEET_PORTFOLIO_ALLOWED_NAMES:
            bad.append(f"L{ln}: 只准從 gsheet_portfolio 取 {sorted(_L1_GSHEET_PORTFOLIO_ALLOWED_NAMES)}，實際 {names}")
        elif mod == "infra.oauth" and not set(names) <= _L1_INFRA_OAUTH_ALLOWED_NAMES:
            bad.append(f"L{ln}: infra.oauth 只准取 {sorted(_L1_INFRA_OAUTH_ALLOWED_NAMES)}，實際 {names}")
        elif mod == "src.data.portfolio" and not set(names) <= _L1_PORTFOLIO_PKG_ALLOWED_NAMES:
            bad.append(f"L{ln}: src.data.portfolio 只准取 oauth_nonce_store，實際 {names}")
        elif mod == "shared" and not set(names) <= _L1_SHARED_ALLOWED_NAMES:
            bad.append(f"L{ln}: shared 只准取 sheet_readonly_oauth_policy，實際 {names}")
    return bad


_FORBIDDEN_MODULE_TOKENS = ("streamlit", "gspread", "oauth_state", "gsheet_sa_reader", "notify", "line_", "google.oauth2",
                            "googleapiclient", "google.auth")
_FORBIDDEN_NAME_RX = re.compile(r"^(save_.*|delete_.*|_ws_for_write|list_user_sheets|add_worksheet|batch_update.*|"
                                r"gspread|_ws|_open_spreadsheet|_build_client|_get_oauth_client)$")
_FORBIDDEN_WRITE_IDENTS = frozenset({"batchUpdate", "batch_update", "append", "append_row", "append_rows", "update",
                                     "update_cells", "update_cell", "clear", "create", "share", "insert_row",
                                     "delete_rows", "add_worksheet", "values_update", "values_append"})
_FORBIDDEN_WRITE_STRINGS = ("batchUpdate", ":append", ":clear", "spreadsheets.create", "/permissions", "auth/drive",
                            "drive/v3", "spreadsheets.readonlyx")
_FORBIDDEN_HTTP_VERBS = frozenset({"PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE"})


def check_forbidden_surface(source: str) -> list[str]:
    """禁用清單（規格守衛）：streamlit／gspread／舊 OAuth 狀態模組／SA reader／通知／寫入類識別字與字串。"""
    tree = ast.parse(source)
    bad = []
    for ln, mod, names in _imports(tree):
        for tok in _FORBIDDEN_MODULE_TOKENS:
            if tok in mod.split(".")[-1] or mod.split(".")[0] == tok or tok in mod:
                bad.append(f"L{ln}: 禁止 import {mod}（{tok}）")
        for nm in names:
            if _FORBIDDEN_NAME_RX.match(nm):
                bad.append(f"L{ln}: 禁止 import 名稱 {nm}")
            for tok in _FORBIDDEN_MODULE_TOKENS:
                if tok in nm:
                    bad.append(f"L{ln}: 禁止 import 名稱 {nm}（{tok}）")
    for ln, ident in _idents(tree):
        if ident in _FORBIDDEN_WRITE_IDENTS or _FORBIDDEN_NAME_RX.match(ident):
            bad.append(f"L{ln}: 禁止識別字 {ident}")
    for ln, s in _str_consts(tree):
        if s in _FORBIDDEN_HTTP_VERBS:
            bad.append(f"L{ln}: 禁止 HTTP 動詞 {s!r}")
        for tok in _FORBIDDEN_WRITE_STRINGS:
            if tok in s:
                bad.append(f"L{ln}: 禁止字串含 {tok!r}")
    return sorted(set(bad))


def check_http_verbs(source: str) -> list[str]:
    """送出請求的動詞字面只准 GET／POST。"""
    verbs = {s for _, s in _str_consts(ast.parse(source)) if s.upper() == s and s.isalpha() and s in {
        "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE"}}
    return sorted(verbs - {"GET", "POST"})


def test_l1_imports_are_whitelisted():
    assert check_l1_imports(_src(L1_REL)) == []


def test_l1_has_no_forbidden_surface():
    assert check_forbidden_surface(_src(L1_REL)) == []


def test_l1_http_verbs_are_only_get_and_post():
    assert check_http_verbs(_src(L1_REL)) == []
    assert "GET" in _src(L1_REL) and "POST" in _src(L1_REL)           # 守衛不是空轉


def test_l1_does_not_import_streamlit_per_layering_rule1():
    for _, mod, _n in _imports(ast.parse(_src(L1_REL))):
        assert mod.split(".")[0] != "streamlit"


@pytest.mark.parametrize("injected", [
    "import streamlit as st\n", "import gspread\n", "from gspread.utils import numericise_all\n",
    "from src.data.portfolio import oauth_state\n", "from src.data.portfolio.oauth_state import get_login_state\n",
    "from src.data.portfolio.gsheet_sa_reader import read_holdings\n",
    "from src.data.portfolio.gsheet_portfolio import save_portfolio\n",
    "from src.data.portfolio.gsheet_portfolio import delete_portfolio\n",
    "from src.data.portfolio.gsheet_portfolio import _ws_for_write\n",
    "from src.data.portfolio.gsheet_portfolio import list_user_sheets\n",
    "from src.data.notify import line_push\n", "import src.data.notify.line_notify\n",
    "from googleapiclient.discovery import build\n",
    "x = ws.batchUpdate(body)\n", "x = rows.append(1)\n", "d.update({})\n", "ws.clear()\n", "svc.create(body)\n",
    "perm.share(x)\n", "u = 'https://sheets.googleapis.com/v4/spreadsheets/ID/values/A:E:append'\n",
    "u = 'https://www.googleapis.com/drive/v3/files'\n", "m = 'PUT'\n", "m = 'DELETE'\n",
    "s = 'https://www.googleapis.com/auth/drive'\n",
])
def test_forbidden_surface_guard_has_teeth(injected):
    clean = _src(L1_REL)
    assert check_forbidden_surface(clean) == []
    assert check_forbidden_surface(injected + clean), f"沒抓到：{injected!r}"


@pytest.mark.parametrize("injected", [
    "import os\n", "import pathlib\n", "import subprocess\n", "import socket\n", "import http.client\n",
    "from src.data.portfolio import oauth_state\n", "from src.data.portfolio.gsheet_portfolio import _ws\n",
    "from src.data.portfolio.gsheet_portfolio import load_portfolio_tallied\n",
    "from src.data.portfolio.gsheet_portfolio import load_portfolio\n",
    "from infra.oauth import exchange_code_for_tokens\n", "from infra.oauth import refresh_access_token\n",
    "from . import x\n", "from shared import ttls\n", "import src.ui2.shell.app\n",
    # d3：模組級 import（含 as 別名）後以屬性取用，繞過 from-import 的名稱白名單
    "import src.data.portfolio.gsheet_portfolio as G\nx = G.load_portfolio_tallied\n",
    "import src.data.portfolio.gsheet_portfolio\nx = src.data.portfolio.gsheet_portfolio.save_portfolio\n",
    "from src.data.portfolio import gsheet_portfolio\nx = gsheet_portfolio.load_portfolio\n",
    "from src.data.portfolio import gsheet_portfolio as G\n",
    "import infra.oauth as O\nx = O.refresh_access_token\n", "import shared as S\n", "import src.data.portfolio as P\n",
])
def test_import_whitelist_guard_has_teeth(injected):
    assert check_l1_imports(injected + _src(L1_REL)), f"沒抓到：{injected!r}"


def test_http_verb_guard_has_teeth():
    assert check_http_verbs("m = 'PUT'\n" + _src(L1_REL)) == ["PUT"]


# ════════════════════════════════════════════════════════════════════
# 守衛 B：log／print 只准原因碼（AST）
# ════════════════════════════════════════════════════════════════════
_LOG_METHODS = frozenset({"debug", "info", "warning", "warn", "error", "exception", "critical", "log", "fatal"})
_LOG_ALLOWED_ARGS = frozenset({"reason", "nonce_reason", "_code", "resp.status", "type(exc).__name__"})


def check_logging_only_reason_codes(source: str) -> list[str]:
    bad = []
    for n in ast.walk(ast.parse(source)):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Name) and f.id in {"print", "pprint", "breakpoint"}:
            bad.append(f"L{n.lineno}: 禁止 {f.id}()")
        is_log = isinstance(f, ast.Attribute) and f.attr in _LOG_METHODS
        if (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "logging"
                and f.attr != "getLogger"):
            bad.append(f"L{n.lineno}: 禁止直接呼叫 logging.{f.attr}（用模組 logger）")
        if not is_log:
            continue
        if f.attr == "exception" or any(k.arg in {"exc_info", "stack_info", "extra"} for k in n.keywords):
            bad.append(f"L{n.lineno}: 禁止 exception()/exc_info/stack_info/extra（會帶出 traceback／本文）")
        if not n.args or not (isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            bad.append(f"L{n.lineno}: log 第一個參數必須是字串常數（禁 f-string／變數）")
            continue
        for a in n.args[1:]:
            text = ast.unparse(a)
            if not (isinstance(a, ast.Constant) or text in _LOG_ALLOWED_ARGS or text.startswith("P.REASON_")):
                bad.append(f"L{n.lineno}: log 參數 {text!r} 不在原因碼白名單")
    return bad


@pytest.mark.parametrize("rel", NEW_PRODUCT_REL)
def test_new_product_files_log_only_reason_codes(rel):
    assert check_logging_only_reason_codes(_src(rel)) == []


@pytest.mark.parametrize("injected", [
    "print('x')\n", "_log.warning('t=%s', tokens.access_token)\n", "_log.warning(f'bad {code}')\n",
    "_log.info('x %s', resp.text)\n", "_log.error('x', exc_info=True)\n", "_log.exception('x')\n",
    "logging.warning('x')\n", "_log.warning('x %s', cfg.client_secret)\n", "_log.debug(msg)\n",
    "_log.warning('x %s', code)\n", "_log.warning('x %s', state)\n",
])
def test_logging_guard_has_teeth(injected):
    assert check_logging_only_reason_codes(injected + _src(L1_REL)), f"沒抓到：{injected!r}"


# ════════════════════════════════════════════════════════════════════
# 守衛 C：不落盤、不用 cache／全域／環境變數
# ════════════════════════════════════════════════════════════════════
_DISK_MODULES = frozenset({"os", "pathlib", "pickle", "shelve", "sqlite3", "tempfile", "shutil", "io", "csv", "pandas",
                           "numpy", "pyarrow", "functools", "streamlit", "atexit", "builtins", "sys"})
_DISK_IDENTS = frozenset({"open", "cache_data", "cache_resource", "lru_cache", "cache", "to_parquet", "to_csv", "to_json",
                          "to_pickle", "dump", "environ", "putenv", "unsetenv", "write_text", "write_bytes", "write",
                          "mkdir", "touch", "unlink", "session_state", "cookies", "setdefault",
                          "global", "Path", "NamedTemporaryFile", "mkstemp", "getenv"})


def check_no_persistence(source: str) -> list[str]:
    tree = ast.parse(source)
    bad = []
    for ln, mod, _names in _imports(tree):
        if mod.split(".")[0] in _DISK_MODULES:
            bad.append(f"L{ln}: 禁止 import {mod}")
    for ln, ident in _idents(tree):
        if ident in _DISK_IDENTS:
            bad.append(f"L{ln}: 禁止識別字 {ident}")
    for n in ast.walk(tree):
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            bad.append(f"L{n.lineno}: 禁止 global／nonlocal")
        if isinstance(n, ast.Assign):                               # 模組層可變容器（共用狀態）
            pass
    for n in tree.body:                                             # 模組層不得有可變容器字面值（除全大寫常數＝唯讀對照表，另由行為測試守）
        if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.Set)) :
            bad.append(f"L{n.lineno}: 模組層禁止可變 list／set 字面值")
    return sorted(set(bad))


@pytest.mark.parametrize("rel", NEW_PRODUCT_REL)
def test_new_product_files_persist_nothing(rel):
    assert check_no_persistence(_src(rel)) == []


@pytest.mark.parametrize("injected", [
    "open('x','w')\n", "import pickle\n", "import os\nos.environ['X']='1'\n", "df.to_parquet('x')\n", "json.dump(x, f)\n",
    "import streamlit as st\n@st.cache_data\ndef f(): pass\n", "import functools\n@functools.lru_cache\ndef f(): pass\n",
    "import pathlib\npathlib.Path('x').write_text('y')\n", "import tempfile\n", "import sqlite3\n",
    "def f():\n    global X\n    X = 1\n", "_CACHE = []\n", "st.session_state['k'] = 1\n", "import sys\n",
])
def test_no_persistence_guard_has_teeth(injected):
    assert check_no_persistence(injected + _src(L1_REL)), f"沒抓到：{injected!r}"


# ════════════════════════════════════════════════════════════════════
# 守衛 D：L0 檔不得有 I/O、不得 import L1+（與 §8.2 規則 3 同向；另加零時鐘）
# ════════════════════════════════════════════════════════════════════
_L0_ALLOWED_IMPORT_ROOTS = frozenset({"__future__", "binascii", "hashlib", "math", "dataclasses", "enum", "shared"})


@pytest.mark.parametrize("rel", L0_FILES_REL)
def test_new_l0_files_import_only_pure_modules_and_other_l0(rel):
    for _ln, mod, _names in _imports(ast.parse(_src(rel))):
        assert mod.split(".")[0] in _L0_ALLOWED_IMPORT_ROOTS, (rel, mod)
        assert not mod.startswith(("src", "infra", "app")), (rel, mod)


@pytest.mark.parametrize("rel", L0_FILES_REL)
def test_new_l0_files_have_no_token_secret_session_or_clock_identifiers(rel):
    bad = {i for _l, i in _idents(ast.parse(_src(rel)))} & {"requests", "now", "today", "utcnow", "time", "session_state",
                                                              "access_token", "refresh_token", "client_secret"}
    assert bad == set()


# ════════════════════════════════════════════════════════════════════
# 守衛 E：假 transport 只放 tests/fixtures；產品碼不 import `tests.`
# ════════════════════════════════════════════════════════════════════
def check_no_tests_import(source: str) -> list[str]:
    bad = []
    for ln, mod, names in _imports(ast.parse(source)):
        if mod.split(".")[0] == "tests" or "tests/fixtures" in mod:
            bad.append(f"L{ln}: 產品碼禁止 import {mod}")
        bad += [f"L{ln}: 產品碼禁止 import 名稱 {n}" for n in names if n.split(".")[0] == "tests"]
    for ln, s in _str_consts(ast.parse(source)):
        if "tests/fixtures" in s or "tests.fixtures" in s or "sheet_readonly_fake_transport" in s:
            bad.append(f"L{ln}: 產品碼字串提到測試夾具")
    for ln, ident in _idents(ast.parse(source)):
        if ident in {"FakeTransport", "make_id_token", "SYNTH_ACCESS_TOKEN"}:
            bad.append(f"L{ln}: 產品碼出現夾具識別字 {ident}")
    return bad


@pytest.mark.parametrize("rel", NEW_PRODUCT_REL)
def test_new_product_files_never_import_tests(rel):
    assert check_no_tests_import(_src(rel)) == []


@pytest.mark.parametrize("injected", [
    "import tests.fixtures.sheet_readonly_fake_transport\n", "from tests.fixtures import sheet_readonly_fake_transport\n",
    "from tests import x\n", "x = 'tests/fixtures/foo'\n", "class FakeTransport: pass\n",
])
def test_no_tests_import_guard_has_teeth(injected):
    assert check_no_tests_import(injected + _src(L1_REL)), f"沒抓到：{injected!r}"


def test_fake_transport_lives_only_under_tests_fixtures_and_nowhere_in_product():
    assert (ROOT / FIXTURE_REL).is_file()
    hits = []
    for d in ("src", "shared", "scripts", "infra", "mcp_server"):
        for p in (ROOT / d).rglob("*.py"):
            text = p.read_text(encoding="utf-8")
            if "class FakeTransport" in text or "sheet_readonly_fake_transport" in text:
                hits.append(p.relative_to(ROOT).as_posix())
    assert hits == []
    for name in ("app.py", "app_ui2.py"):
        assert "sheet_readonly_fake_transport" not in (ROOT / name).read_text(encoding="utf-8")


def test_default_transport_is_the_real_one_so_production_never_depends_on_the_fake():
    import inspect

    from src.data.portfolio import sheet_readonly_client as C
    assert C.RequestsTransport.__module__ == "src.data.portfolio.sheet_readonly_client"
    for fn in (C.complete_authorization, C.read_portfolio_sheet, C.revoke_token):
        param = inspect.signature(fn).parameters["transport"]
        assert param.default is inspect.Parameter.empty            # 沒有預設值：呼叫端必須明確傳入（產品傳 RequestsTransport()）


# ════════════════════════════════════════════════════════════════════
# 守衛 F：回呼只讀 code／state／error；新檔登錄到既有分層守衛的掃描範圍
# ════════════════════════════════════════════════════════════════════
def test_callback_reader_touches_only_three_keys():
    tree = ast.parse(_src(L1_REL))
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "interpret_callback")
    keys = {c.value for c in ast.walk(fn) if isinstance(c, ast.Constant) and isinstance(c.value, str)
            and c.value.isidentifier() and c.value in {"code", "state", "error", "scope", "authuser", "prompt", "hd",
                                                       "sheet", "gs", "ui2_dev", "email"}}
    assert keys == {"code", "state", "error"}


def test_new_files_are_inside_c3_layering_scan_and_land_on_expected_layers():
    from tests.test_c3_layering_guard import _iter_py_files, _layer_of_file, _relpath
    scanned = {_relpath(p) for p in _iter_py_files()}
    assert set(NEW_PRODUCT_REL) <= scanned
    assert _layer_of_file(L1_REL) == 1
    assert all(_layer_of_file(r) == 0 for r in L0_FILES_REL)


# ════════════════════════════════════════════════════════════════════
# 守衛 H：L1 不得動態取得專案模組（importlib／__import__／import_module）——補 `check_l1_imports` 看不到的繞路
# ════════════════════════════════════════════════════════════════════
_DYNAMIC_IMPORT_IDENTS = frozenset({"importlib", "__import__", "import_module"})


def check_no_dynamic_import(source: str) -> list[str]:
    """識別字層級禁止 `importlib`／`__import__`／`import_module`（含 `getattr(__builtins__, "__import__")` 的字面）。"""
    tree = ast.parse(source)
    bad = [f"L{ln}: 禁止動態 import 識別字 {i}" for ln, i in _idents(tree) if i in _DYNAMIC_IMPORT_IDENTS]
    bad += [f"L{ln}: 禁止字串 {v!r}（動態取得模組的字面）" for ln, v in _str_consts(tree) if v in _DYNAMIC_IMPORT_IDENTS]
    return sorted(set(bad))


def test_l1_has_no_dynamic_import():
    assert check_no_dynamic_import(_src(L1_REL)) == []


@pytest.mark.parametrize("injected", [
    "import importlib\nM = importlib.import_module('src.data.portfolio.gsheet_portfolio')\n",
    "from importlib import import_module\n",
    "M = __import__('src.data.portfolio.gsheet_portfolio')\n",
    "f = getattr(__builtins__, '__import__')\n",
])
def test_dynamic_import_guard_has_teeth(injected):
    assert check_no_dynamic_import(injected + _src(L1_REL)), f"沒抓到：{injected!r}"


# ════════════════════════════════════════════════════════════════════
# 守衛 R：`SheetReadResult` 形狀釘死＋L1 不得出現「分原因／分類／tally」識別字（STK-1315-TALLY 方案 C 撤回的機器守衛）
# ════════════════════════════════════════════════════════════════════
_SHEET_READ_RESULT_FIELDS = frozenset({"records", "rows_seen", "rows_dropped", "header_state", "portfolio_names"})
_RESULT_SHAPE_FORBIDDEN_FRAGMENTS = ("tally", "dropped_by", "classif")


def check_sheet_read_result_fields(fields: "set[str] | frozenset[str]") -> list[str]:
    """欄位集合必須**恰等於**五欄（多一欄、少一欄都紅）。"""
    extra, missing = sorted(set(fields) - _SHEET_READ_RESULT_FIELDS), sorted(_SHEET_READ_RESULT_FIELDS - set(fields))
    return ([f"多出欄位 {extra}"] if extra else []) + ([f"缺少欄位 {missing}"] if missing else [])


def _binding_idents(tree: ast.AST) -> list[tuple[int, str]]:
    """`_idents` 之外再補：except as 名、global／nonlocal 名、match 捕捉名、**dataclass／類別欄位**（AnnAssign 的 Name）已由 ast.Name 涵蓋。"""
    out = list(_idents(tree))
    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and n.name:
            out.append((n.lineno, n.name))
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            out += [(n.lineno, x) for x in n.names]
        elif isinstance(n, ast.MatchAs) and n.name:
            out.append((n.lineno, n.name))
        elif isinstance(n, ast.MatchStar) and n.name:
            out.append((n.lineno, n.name))
        elif isinstance(n, ast.MatchMapping) and n.rest:
            out.append((n.lineno, n.rest))
    return out


def check_no_classification_idents(source: str) -> list[str]:
    """識別字（變數／參數／函式／類別／屬性／別名／欄位／except 名）不得含 tally／dropped_by／classif（不分大小寫）。
    字串（docstring／註解文字）不在檢查範圍——只擋「實作」，不擋「說明它已被撤回」的文字。"""
    bad = []
    for ln, ident in _binding_idents(ast.parse(source)):
        low = ident.lower()
        for frag in _RESULT_SHAPE_FORBIDDEN_FRAGMENTS:
            if frag in low:
                bad.append(f"L{ln}: 識別字 {ident!r} 含禁用片段 {frag!r}")
    return sorted(set(bad))


def test_sheet_read_result_fields_are_pinned():
    import dataclasses
    from src.data.portfolio.sheet_readonly_client import SheetReadResult
    names = {f.name for f in dataclasses.fields(SheetReadResult)}
    assert names == _SHEET_READ_RESULT_FIELDS
    assert check_sheet_read_result_fields(names) == []


@pytest.mark.parametrize("mutated", [
    _SHEET_READ_RESULT_FIELDS | {"dropped_by_reason"},       # e4：加分原因欄
    _SHEET_READ_RESULT_FIELDS | {"tally"},
    _SHEET_READ_RESULT_FIELDS - {"rows_dropped"},
    (_SHEET_READ_RESULT_FIELDS - {"rows_dropped"}) | {"rows_discarded"},
])
def test_sheet_read_result_field_guard_has_teeth(mutated):
    assert check_sheet_read_result_fields(mutated)


def test_l1_has_no_tally_or_classification_identifiers():
    assert check_no_classification_idents(_src(L1_REL)) == []


@pytest.mark.parametrize("injected", [
    "def classify_row(r):\n    return 'x'\n",                                  # e1：L1 加未使用的分類函式
    "def _f():\n    dropped_by_reason = {}\n    return dropped_by_reason\n",    # e2：區域變數
    "from dataclasses import dataclass\n@dataclass(frozen=True)\nclass R:\n    dropped_by_reason: dict\n",  # e4：欄位
    "def f(tally_x):\n    return tally_x\n", "x = obj.tally_rows\n", "import foo as Tally\n",
    "def f(r, classification=None):\n    pass\n", "try:\n    pass\nexcept Exception as classif_err:\n    pass\n",
    "f(dropped_by=1)\n", "class PortfolioReadTally:\n    pass\n", "def f():\n    global tally_g\n",
])
def test_classification_ident_guard_has_teeth(injected):
    clean = _src(L1_REL)
    assert check_no_classification_idents(clean) == []
    assert check_no_classification_idents(injected + clean), f"沒抓到：{injected!r}"
