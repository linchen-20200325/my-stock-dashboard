"""P3 個人持股唯讀接入 Phase 2 —— L3／L5／L6 靜態（AST）守衛＋行為探針。每條守衛都有 mutation 負控。

守衛 13（G4B 恰四條）、回呼只讀 code／state／error、L3 不落地、log 不含秘密（靜態面）、產品碼不 import `tests`。
AST 守衛是 defense-in-depth，不是窮舉證明；行為面證明見 `test_p3_holdings_service.py`。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from shared import sheet_readonly_oauth_policy as P
from src.services import ui2_holdings_readonly_service as SVC
from tests.test_ui2_guards import G4B_EXACT_EXCEPTIONS, check_l5_service_reads
from tests.test_p3_holdings_service import Browser, login, transport

ROOT = Path(__file__).resolve().parents[1]
SVC_REL = "src/services/ui2_holdings_readonly_service.py"
VM_REL = "src/services/ui2/holdings_vm.py"
PANEL_REL = "shared/ui2_contract/holdings_panel.py"
CONTROLS_REL = "src/ui2/views/_holdings_controls.py"
NEW_PRODUCT_REL = (SVC_REL, VM_REL, PANEL_REL, CONTROLS_REL, "shared/ui2_contract/holdings_read_outcome.py")


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# ════════════════════════════════════════════════════════════════════
# 守衛 13：G4B 恰四個 pair、只給 app_ui2.py
# ════════════════════════════════════════════════════════════════════
def test_guard13_g4b_is_exactly_four_pairs_for_app_ui2_only():
    assert set(G4B_EXACT_EXCEPTIONS) == {"app_ui2.py"}
    assert G4B_EXACT_EXCEPTIONS["app_ui2.py"] == frozenset({
        ("src.services.connection_diag_service", "run_connection_check"),
        ("src.services.stock_local_lookup_service", "run_local_lookup_with_research_evidence"),
        ("src.services.official_market_day_service", "run_official_market_day"),
        ("src.services.ui2_holdings_readonly_service", "run_holdings_readonly"),
    })
    assert len(G4B_EXACT_EXCEPTIONS["app_ui2.py"]) == 4


@pytest.mark.parametrize("src,rel", [
    ("from src.services.ui2_holdings_readonly_service import run_holdings_readonly\n", "src/ui2/views/me.py"),
    ("from src.services.ui2_holdings_readonly_service import run_holdings_readonly\n", "src/ui2/shell/app.py"),
    ("from src.services.ui2_holdings_readonly_service import run_holdings_readonly as r\n", "app_ui2.py"),
    ("from src.services.ui2_holdings_readonly_service import run_holdings_readonly, PRIVATE_KEYS\n", "app_ui2.py"),
    ("import src.services.ui2_holdings_readonly_service\n", "app_ui2.py"),
    ("from src.data.portfolio.sheet_readonly_client import read_portfolio_sheet\n", "app_ui2.py"),
    ("from src.data.portfolio.sheet_readonly_client import read_portfolio_sheet\n", "src/ui2/views/hold.py"),
])
def test_guard13_the_fourth_pair_does_not_open_any_other_door(src, rel):
    assert check_l5_service_reads(src, rel)


def test_guard13_the_real_app_ui2_passes_the_g4b_check():
    assert check_l5_service_reads(_src("app_ui2.py"), "app_ui2.py") == []


# ════════════════════════════════════════════════════════════════════
# 回呼只讀 code／state／error（AST＋行為探針）
# ════════════════════════════════════════════════════════════════════
def check_callback_reads(source: str) -> list[str]:
    """靜態：`query` 只能被 (a) 以 `_CALLBACK_READ_KEYS` 逐鍵 `.get`、(b) `key in query`／`del query[key]`（清除）使用。"""
    tree = ast.parse(source)
    bad: list[str] = []
    allowed_get_ids: set[int] = set()
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "run_holdings_readonly"]:
        for comp in [n for n in ast.walk(fn) if isinstance(n, ast.DictComp)]:
            if (isinstance(comp.value, ast.Call) and isinstance(comp.value.func, ast.Attribute)
                    and comp.value.func.attr == "get" and isinstance(comp.value.func.value, ast.Name)
                    and comp.value.func.value.id == "query"
                    and isinstance(comp.generators[0].iter, ast.Name) and comp.generators[0].iter.id == "_CALLBACK_READ_KEYS"):
                allowed_get_ids.add(id(comp.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = node.func.value
            is_query = (isinstance(owner, ast.Name) and owner.id in ("query", "query_params")) or (
                isinstance(owner, ast.Attribute) and owner.attr == "query_params")
            if is_query and id(node) not in allowed_get_ids:
                bad.append(f"L{node.lineno}: query.{node.func.attr}(...)")
        if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load):
            v = node.value
            if (isinstance(v, ast.Name) and v.id in ("query", "query_params")) or (
                    isinstance(v, ast.Attribute) and v.attr == "query_params"):
                bad.append(f"L{node.lineno}: query[...] 讀取")
        if isinstance(node, (ast.For, ast.comprehension)):
            it = node.iter
            if (isinstance(it, ast.Name) and it.id in ("query", "query_params")) or (
                    isinstance(it, ast.Attribute) and it.attr == "query_params"):
                bad.append(f"L{node.lineno}: 迭代 query")
    return bad


def test_callback_read_keys_are_exactly_code_state_error():
    assert SVC._CALLBACK_READ_KEYS == ("code", "state", "error")
    assert set(SVC._CALLBACK_READ_KEYS) <= set(SVC._CALLBACK_CLEAR_KEYS)


def test_callback_static_only_reads_the_three_keys():
    assert check_callback_reads(_src(SVC_REL)) == []


@pytest.mark.parametrize("mutation", [
    ("params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}", "params = {key: query.get(key) for key in _CALLBACK_CLEAR_KEYS}"),
    ("params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}",
     "params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}\n    extra = query.get('scope')"),
    ("params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}",
     "params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}\n    extra = query['authuser']"),
    ("params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}",
     "params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}\n    extra = dict(query.items())"),
    ("params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}",
     "params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}\n    for k in query:\n        pass"),
])
def test_callback_static_guard_has_teeth(mutation):
    old, new = mutation
    src = _src(SVC_REL)
    assert old in src
    assert check_callback_reads(src.replace(old, new, 1)), new


class _SpyQuery(dict):
    """記錄被讀過的鍵；任何不是 code／state／error 的讀取都記下來（清除用的 `in`／`del` 不算讀值）。"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.read: list[str] = []
        self.deleted: list[str] = []
        self.iterated = False

    def get(self, key, default=None):
        self.read.append(key)
        return super().get(key, default)

    def __getitem__(self, key):
        self.read.append(key)
        return super().__getitem__(key)

    def __delitem__(self, key):
        self.deleted.append(key)
        super().__delitem__(key)

    def __iter__(self):
        self.iterated = True
        return super().__iter__()

    def items(self):
        self.iterated = True
        return super().items()

    def keys(self):
        self.iterated = True
        return super().keys()


def test_callback_behaviour_reads_only_the_three_keys_and_clears_them():
    b = Browser()
    t = transport()
    first = b.run(t)
    spy = _SpyQuery()
    b.query = spy
    spy.update({"code": "c", "state": b.state_of(first), "scope": "x", "authuser": "0", "prompt": "consent",
                "hd": "example.invalid", "keep_me": "1", "ui2_page": "p4_hold"})
    b.run(t)
    assert set(spy.read) <= {"code", "state", "error"} and not spy.iterated
    assert set(spy.deleted) >= {"code", "state", "scope", "authuser", "prompt", "hd"}
    assert spy.get("keep_me") == "1" and spy.get("ui2_page") == "p4_hold"            # 不認識的鍵原封不動（不讀、不清）


def test_no_callback_params_means_no_clear_and_only_reads_of_the_three_keys():
    b = Browser()
    spy = _SpyQuery({"ui2_page": "p4_hold"})
    b.query = spy
    b.run(transport())
    assert set(spy.read) <= {"code", "state", "error"} and spy.deleted == [] and not spy.iterated


# ════════════════════════════════════════════════════════════════════
# L3 不落地（AST）
# ════════════════════════════════════════════════════════════════════
_PERSIST_NAMES = frozenset({
    "cache_data", "cache_resource", "open", "to_parquet", "to_csv", "to_json", "to_pickle", "to_feather", "to_excel",
    "dump", "dumps", "pickle", "shelve", "sqlite3", "tempfile", "write_text", "write_bytes", "putenv", "environ",
    "Path", "pathlib", "shutil", "os", "sys", "subprocess", "lru_cache", "cache", "memoize", "globals", "setattr",
    "secrets_write", "write", "touch", "mkdir", "makedirs", "rerun", "experimental_rerun",
})


def check_no_persistence(source: str) -> list[str]:
    bad = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Name) and n.id in _PERSIST_NAMES:
            bad.append(f"L{n.lineno}: {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr in _PERSIST_NAMES:
            bad.append(f"L{n.lineno}: .{n.attr}")
        elif isinstance(n, ast.Import):
            bad += [f"L{n.lineno}: import {a.name}" for a in n.names if a.name.split(".")[0] in _PERSIST_NAMES]
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] in _PERSIST_NAMES:
                bad.append(f"L{n.lineno}: from {n.module}")
            bad += [f"L{n.lineno}: import {a.name}" for a in n.names if a.name in _PERSIST_NAMES]
        elif isinstance(n, ast.Global):
            bad.append(f"L{n.lineno}: global")
    return bad


def test_l3_service_does_not_persist_anything_or_rerun():
    assert check_no_persistence(_src(SVC_REL)) == []


@pytest.mark.parametrize("injection", [
    "import os\nos.environ['X'] = '1'\n", "open('t.txt', 'w').write('x')\n", "import json\njson.dump({}, open('t', 'w'))\n",
    "import pickle\n", "import pandas as pd\npd.DataFrame().to_parquet('x')\n", "@st.cache_data\ndef f():\n    pass\n",
    "from pathlib import Path\n", "import tempfile\n", "import sqlite3\n", "st.rerun()\n", "global _X\n",
    "from functools import lru_cache\n",
])
def test_no_persistence_guard_has_teeth(injection):
    assert check_no_persistence(_src(SVC_REL) + "\n" + injection)


def test_service_imports_are_a_small_allowlist_and_never_tests_or_legacy_oauth():
    allowed = {"__future__", "time", "dataclasses", "datetime", "streamlit", "shared", "shared.ui2_contract.holdings_auth",
               "shared.ui2_contract.holdings_panel", "shared.ui2_contract.holdings_read_outcome",     # Phase 3 加入
               "src.data.portfolio"}
    for n in ast.walk(ast.parse(_src(SVC_REL))):
        if isinstance(n, ast.Import):
            assert all(a.name in allowed for a in n.names), n.lineno
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0 and n.module in allowed, (n.lineno, n.module)
    src = _src(SVC_REL)
    for banned in ("oauth_state", "gsheet_portfolio", "infra.oauth", "requests", "tests.", "ui2_dev"):
        assert not re.search(rf"^\s*(from|import)\s+\S*{re.escape(banned)}", src, re.M), banned


@pytest.mark.parametrize("rel", NEW_PRODUCT_REL)
def test_new_product_files_never_import_tests(rel):
    for n in ast.walk(ast.parse(_src(rel))):
        mods = [a.name for a in n.names] if isinstance(n, ast.Import) else ([n.module or ""] if isinstance(n, ast.ImportFrom) else [])
        assert not [m for m in mods if m == "tests" or m.startswith("tests.")], (rel, mods)


# ════════════════════════════════════════════════════════════════════
# log 不含秘密（靜態面；行為面見 test_p3_holdings_service.py 的 caplog／capsys）
# ════════════════════════════════════════════════════════════════════
_OUTPUT_NAMES = frozenset({"print", "logging", "logger", "log", "warnings", "traceback", "pprint", "write", "error",
                           "warning", "exception", "json", "code", "text", "markdown", "info", "debug", "toast"})


def check_no_output_and_no_formatting(source: str, *, formatting: bool = True) -> list[str]:
    bad = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Call):
            f = n.func
            name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if name in _OUTPUT_NAMES - {"code", "json", "text"}:
                bad.append(f"L{n.lineno}: call {name}")
            if formatting and isinstance(f, ast.Attribute) and f.attr == "format":
                bad.append(f"L{n.lineno}: .format")
        elif formatting and isinstance(n, ast.JoinedStr):
            bad.append(f"L{n.lineno}: f-string")
        elif (formatting and isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod) and isinstance(n.left, ast.Constant)
              and isinstance(n.left.value, str)):
            bad.append(f"L{n.lineno}: % format")
        elif isinstance(n, ast.Import) and any(a.name in ("logging", "warnings", "traceback", "pprint") for a in n.names):
            bad.append(f"L{n.lineno}: import log module")
    return bad


def test_service_has_no_print_log_or_string_formatting_of_values():
    assert check_no_output_and_no_formatting(_src(SVC_REL)) == []


def test_vm_has_no_print_or_log_and_formats_only_sheet_row_text():
    assert check_no_output_and_no_formatting(_src(VM_REL), formatting=False) == []
    tree = ast.parse(_src(VM_REL))
    fstring_fns = {fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                   and any(isinstance(n, ast.JoinedStr) for n in ast.walk(fn))}
    assert fstring_fns == {"_row_text", "get_holdings_page_vm", "apply_holdings"}, fstring_fns   # 列文字＋兩處型別錯誤訊息（不含任何值）


@pytest.mark.parametrize("injection", [
    "print(tokens)\n", "import logging\nlogging.getLogger('x').warning('x')\n", "x = f'{tokens}'\n",
    "x = '{}'.format(tokens)\n", "x = '%s' % tokens\n", "st.write(tokens)\n", "st.error(code)\n",
])
def test_output_guard_has_teeth(injection):
    assert check_no_output_and_no_formatting(_src(SVC_REL) + "\n" + injection)


def test_views_and_panel_have_no_customer_wording_of_their_own():
    cjk = re.compile(r"[　-鿿＀-￯]")
    for rel in (PANEL_REL, CONTROLS_REL):
        tree = ast.parse(_src(rel))
        doc_ids = {id(n.body[0].value) for n in ast.walk(tree)
                   if isinstance(getattr(n, "body", None), list) and n.body and isinstance(n.body[0], ast.Expr)
                   and isinstance(n.body[0].value, ast.Constant)}
        found = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                 and cjk.search(n.value) and id(n) not in doc_ids]
        # 允許：只有型別錯誤訊息這類工程字樣（不上畫面）
        assert all("必須" in s or "不得" in s for s in found), (rel, found)


def test_session_state_keys_written_by_the_new_view_helper_are_ui2_prefixed():
    src = _src(CONTROLS_REL)
    keys = re.findall(r'^(KEY_[A-Z_]+)\s*=\s*"([^"]+)"', src, re.M)
    assert keys and all(v.startswith("ui2_") for _, v in keys), keys
    assert "session_state" not in src                                              # 本 helper 不直接讀寫 session
