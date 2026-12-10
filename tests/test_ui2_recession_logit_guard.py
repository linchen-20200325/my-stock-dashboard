"""FUI-RECESSION-LOGIT-GUARD：衰退機率 logit（`recession_probability`／`_recession_p_pct`／`RECESSION_LOGIT_COEF_*`）
不得流入 UI2／Digest／OneBrain／ui2_contract（tests-only AST 守衛；不改 src、無豁免／白名單）。

缺口（G1 實證）：既有 import 間接守衛的縫在 `shared.*`——G2 允許 shared、L5／L6 不禁 shared，
`from shared.edu_tokens import _recession_p_pct`、`from shared.signal_thresholds import RECESSION_LOGIT_COEF_SPREAD`
在 VM／L5 都不紅；decision_digest 家族與 onebrain_holdings_adapter 沒有 import 白名單。

掃描：import／from-import（模組、名稱、alias）、Name／Attribute 識別字、getattr／import_module 等字串常數（docstring 除外）。
禁止：名稱含 recession_probability／_recession_p_pct／RECESSION_LOGIT_COEF，以及模組 shared.edu_tokens。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

_BANNED_SUBSTR = ("recession_probability", "_recession_p_pct", "recession_logit_coef")
_BANNED_MODULES = ("shared.edu_tokens",)

_SCAN_GLOBS = (
    "src/ui2/**/*.py", "src/services/ui2/**/*.py", "app_ui2.py", "shared/ui2_contract/**/*.py",
    "src/services/decision_digest_*.py", "src/services/onebrain_*.py",
    "shared/decision_digest*.py", "shared/onebrain_provider*.py", "shared/onebrain_provider/**/*.py",
)


def _scan_files() -> list[pathlib.Path]:
    out: set[pathlib.Path] = set()
    for g in _SCAN_GLOBS:
        out.update(p for p in ROOT.glob(g) if p.is_file() and "__pycache__" not in p.parts)
    return sorted(out)


def _is_banned_name(s: str) -> bool:
    low = s.lower()
    return any(b in low for b in _BANNED_SUBSTR)


def _is_banned_module(m: str) -> bool:
    return any(m == b or m.startswith(b + ".") for b in _BANNED_MODULES)


def _docstring_nodes(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            b = getattr(n, "body", [])
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
                ids.add(id(b[0].value))
    return ids


def check_recession_logit_isolation(source: str) -> list[str]:
    tree = ast.parse(source)
    doc = _docstring_nodes(tree)
    bad: list[str] = []
    for n in ast.walk(tree):
        ln = getattr(n, "lineno", "?")
        if isinstance(n, ast.Import):
            for a in n.names:
                if _is_banned_module(a.name) or _is_banned_name(a.name) or (a.asname and _is_banned_name(a.asname)):
                    bad.append(f"L{ln}: import {a.name}{' as ' + a.asname if a.asname else ''}")
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if _is_banned_module(mod) or _is_banned_name(mod):
                bad.append(f"L{ln}: from {mod} import …")
            for a in n.names:
                full = f"{mod}.{a.name}" if mod else a.name
                if _is_banned_module(full) or _is_banned_name(a.name) or (a.asname and _is_banned_name(a.asname)):
                    bad.append(f"L{ln}: from {mod} import {a.name}{' as ' + a.asname if a.asname else ''}")
        elif isinstance(n, ast.Name) and _is_banned_name(n.id):
            bad.append(f"L{ln}: 識別字 {n.id!r}")
        elif isinstance(n, ast.Attribute) and _is_banned_name(n.attr):
            bad.append(f"L{ln}: 屬性 {n.attr!r}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc:
            if _is_banned_name(n.value) or _is_banned_module(n.value.strip()):
                bad.append(f"L{ln}: 字串常數 {n.value[:60]!r}（getattr／import_module 繞路）")
    return bad


_FILES = _scan_files()


def test_scan_scope_is_not_empty_and_covers_every_declared_area():
    rel = {p.relative_to(ROOT).as_posix() for p in _FILES}
    for must in ("app_ui2.py", "src/ui2/views/target.py", "src/services/ui2/vm_common.py",
                 "src/services/decision_digest_builder.py", "src/services/onebrain_holdings_adapter.py",
                 "shared/decision_digest.py", "shared/onebrain_provider.py"):
        assert must in rel, f"掃描範圍漏了 {must}（glob 失效＝守衛空轉）"
    assert any(r.startswith("shared/ui2_contract/") for r in rel)
    assert len(rel) >= 40


@pytest.mark.parametrize("path", _FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_recession_logit_in_ui2_digest_onebrain_contract(path):
    assert check_recession_logit_isolation(path.read_text(encoding="utf-8")) == []


# ── 負控：每種寫法各注入一次，都必須紅；乾淨原碼必須綠 ─────────────────────
_CLEAN = "x = 1\n"
_INJECT = {
    "from-import 名稱（edu_tokens）": "from shared.edu_tokens import _recession_p_pct\n",
    "from-import 常數（signal_thresholds）": "from shared.signal_thresholds import RECESSION_LOGIT_COEF_SPREAD\n",
    "from-import alias": "from shared.signal_thresholds import X as RECESSION_LOGIT_COEF_Y\n",
    "from-import 目標被改名": "from m import recession_probability as rp\n",
    "from 模組 shared.edu_tokens": "from shared.edu_tokens import anything\n",
    "from shared import edu_tokens": "from shared import edu_tokens\n",
    "import 模組": "import shared.edu_tokens\n",
    "import alias": "import shared.edu_tokens as et\n",
    "import macro_core 屬性呼叫": "import m\nm.recession_probability(1)\n",
    "裸名呼叫": "recession_probability(1)\n",
    "getattr 字串": "getattr(m, 'recession_probability')\n",
    "importlib 字串": "import importlib\nimportlib.import_module('shared.edu_tokens')\n",
    "常數屬性（RECESSION_LOGIT_COEF_）": "import s\ns.RECESSION_LOGIT_COEF_SPREAD\n",
}


def test_clean_source_passes():
    assert check_recession_logit_isolation(_CLEAN) == []


@pytest.mark.parametrize("label", sorted(_INJECT))
def test_every_injection_form_is_caught(label):
    assert check_recession_logit_isolation(_INJECT[label] + _CLEAN), label


def test_docstring_mention_is_not_a_false_positive_but_code_use_is():
    assert check_recession_logit_isolation('"""說明：不得使用 recession_probability"""\nx = 1\n') == []
    assert check_recession_logit_isolation('def f():\n    """_recession_p_pct 說明"""\n    return 1\n') == []
    assert check_recession_logit_isolation('x = "recession_probability"\n')


def test_guard_runs_against_real_source_with_an_injected_line(tmp_path):
    """對真實檔案前置注入一行 ⇒ 守衛由綠轉紅（證明掃描函式真的作用在這些檔案內容上）。"""
    real = (ROOT / "src/services/decision_digest_builder.py").read_text(encoding="utf-8")
    assert check_recession_logit_isolation(real) == []
    assert check_recession_logit_isolation("from shared.edu_tokens import _recession_p_pct\n" + real)
