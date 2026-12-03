"""【No-Fake S4-b】產品檔的**字串常數與 HTML 字面**不得含 FAKE 字樣（靜態守衛；行為層見 `test_ui2_no_fake_behavior_env_s4.py`）。

掃描範圍：`src`／`shared`／`scripts`／`infra`／`mcp_server`／`app_ui2.py`（＝`product_files()`），**排除** Legacy `src/ui/**`（DEC-019 凍結）與 `app.py`
（Legacy 入口）；排除註解（AST 本來就看不到）與 docstring（模組／類別／函式的第一個字串）。f-string 的字面片段、HTML 字面（單／三引號、
隱式串接）都是字串常數，會被掃到。

違規字樣（大小寫敏感；`FAKE` 的詞界＝前後不得緊鄰英數字，故 `FAKE_X`、`<b>FAKE</b>`、`FAKE-0001` 命中，`FAKEOUT`、`Fake`、`is_fake` 不命中）：
  `FAKE`（詞界）／`FAKE-0001`／`示意資料`。

允許清單 `_ALLOWED_NEGATION_STRINGS`：只准**明確的否定說明字串**，逐檔逐字串、逐條寫理由。**目前是空的**（實測產品檔沒有任何命中）；
測試要求「允許清單恰等於實測命中」，所以日後新增的命中不能默默進口袋，也不能留過期條目。

⚠️ 負控字串皆為測試內現編字面；結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import re

import pytest

from tests.test_no_fake_in_product import ROOT, product_files, _rel
from tests.test_no_fake_loader_references_s4 import _fold

_FAKE_RE = re.compile(r"(?<![A-Za-z0-9])FAKE(?![A-Za-z0-9])|FAKE-0001|示意資料")

#: rel → {literal: 理由}。只准明確的否定說明字串。
_ALLOWED_NEGATION_STRINGS: dict[str, dict[str, str]] = {}


def _doc_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for n in ast.walk(tree):
        if (isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)
                and isinstance(n.body[0].value.value, str)):
            ids.add(id(n.body[0].value))
    return ids


def scanned_files():
    return [p for p in product_files() if not _rel(p).startswith("src/ui/") and _rel(p) != "app.py"]


def _value(node: ast.AST) -> str | None:
    """字串或 bytes 字面（含 `'FA'+'KE'`、`''.join([...])`、`b'FA'+b'KE'`）折疊成可比對的字串；折不出來（含非常數插值）→ None。
    bytes 以 utf-8（errors=ignore）解成字串後比對。⚠️ 範圍外（誠實揭露）：`f'FA{x}KE'` 這類含變數插值、`chr()` 臨場拼接，靜態折不出來。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, bytes):
        return node.value.decode("utf-8", "ignore")
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _value(node.left), _value(node.right)
        return a + b if a is not None and b is not None else None
    return _fold(node)


def literal_hits(source: str) -> list[tuple[int, str, str]]:
    tree = ast.parse(source)
    doc = _doc_ids(tree)
    out = []
    seen: set[tuple[int, str]] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Constant, ast.BinOp, ast.JoinedStr, ast.Call)) and id(n) not in doc:
            if isinstance(n, ast.Constant) and not isinstance(n.value, (str, bytes)):
                continue
            v = _value(n)
            if v is None:
                continue
            m = _FAKE_RE.search(v)
            if m and (n.lineno, v) not in seen:
                seen.add((n.lineno, v))
                out.append((n.lineno, m.group(0), v))
    return out


def violations(source: str, rel: str) -> list[str]:
    allow = _ALLOWED_NEGATION_STRINGS.get(rel, {})
    return [f"{rel}:{ln} 字串含 {tok!r}" for ln, tok, val in literal_hits(source) if val not in allow]


def test_scan_meta_files_scanned_gt_zero_and_scope_is_right():
    files = scanned_files()
    rels = {_rel(p) for p in files}
    assert len(files) > 300, len(files)                                  # 不是掃 0 個檔還說乾淨
    assert {"app_ui2.py", "src/ui2/components/html.py", "src/ui2/views/me.py", "src/ui2/shell/app.py",
            "shared/ui2_contract/text.py", "src/services/ui2/real_canonical.py", "scripts/probe_tw_sources.py"} <= rels
    assert not any(r.startswith("src/ui/") for r in rels) and "app.py" not in rels   # 排除 Legacy
    assert any(r.startswith("src/ui2/") for r in rels)                    # src/ui2 ≠ src/ui（前綴別混淆）


def test_product_string_literals_contain_no_fake_wording():
    bad: list[str] = []
    for p in scanned_files():
        bad += violations(p.read_text(encoding="utf-8"), _rel(p))
    assert bad == [], "\n".join(bad)


def test_allowlist_is_exactly_the_measured_hits():
    measured: dict[str, set[str]] = {}
    for p in scanned_files():
        h = {val for _, _, val in literal_hits(p.read_text(encoding="utf-8"))}
        if h:
            measured[_rel(p)] = h
    allow = {k: set(v) for k, v in _ALLOWED_NEGATION_STRINGS.items()}
    assert measured == allow, {"unregistered": {k: v - allow.get(k, set()) for k, v in measured.items() if v - allow.get(k, set())},
                               "stale": {k: v - measured.get(k, set()) for k, v in allow.items() if v - measured.get(k, set())}}
    for rel, d in _ALLOWED_NEGATION_STRINGS.items():
        assert all(isinstance(r, str) and len(r) >= 8 for r in d.values()), rel


# ───────────────────────── teeth（mutation）
@pytest.mark.parametrize("label,snippet", [
    ("plain FAKE", "x = 'FAKE'\n"),
    ("FAKE in HTML", "x = '<div class=\"b\">FAKE</div>'\n"),
    ("FAKE-0001", "x = '代號 FAKE-0001'\n"),
    ("示意資料", "x = '示意資料（非真實）'\n"),
    ("FAKE_ underscore adjacent", "x = 'FAKE_BANNER'\n"),
    ("f-string literal part", "n = 1\nx = f'FAKE {n}'\n"),
    ("triple-quoted HTML", "x = '''<p>\nFAKE\n</p>'''\n"),
    ("implicit concatenation", "x = ('示意' '資料')\n"),
    ("function default arg", "def f(a='FAKE'):\n    return a\n"),
    ("dict value", "d = {'k': '示意資料'}\n"),
    ("concat 'FA'+'KE'", "x = 'FA' + 'KE'\n"),
    ("join ['FA','KE']", "x = ''.join(['FA', 'KE'])\n"),
    ("bytes literal", "x = b'FAKE'\n"),
    ("bytes concat", "x = b'FA' + b'KE'\n"),
    ("bytes 示意資料 (utf-8 escapes)", "x = " + repr(b'\xe7\xa4\xba\xe6\x84\x8f\xe8\xb3\x87\xe6\x96\x99') + "\n"),
    ("three-part concat", "x = 'F' + 'AK' + 'E'\n"),
    ("not-first-statement string", "def f():\n    y = 1\n    'FAKE'\n    return y\n"),
])
def test_guard_has_teeth_snippets(label, snippet):
    assert violations("x = 1\n", "src/x.py") == []
    assert violations("x = 1\n" + snippet, "src/x.py"), f"守衛沒抓到：{label}"


def test_docstrings_comments_and_lookalikes_are_not_flagged():
    assert violations('"""FAKE 示意資料 FAKE-0001"""\nx = 1\n# FAKE 示意資料\n', "src/x.py") == []
    assert violations("def f():\n    '''FAKE docstring'''\n    return 1\n", "src/x.py") == []
    for s in ("FAKEOUT_VOL", "Fake", "is_fake", "fake_canonical", "SNAKE", "示意", "FAKEr"):
        assert violations(f"x = {s!r}\n", "src/x.py") == [], s


def test_allowlist_mechanism_only_lets_the_exact_string_through(monkeypatch):
    monkeypatch.setitem(_ALLOWED_NEGATION_STRINGS, "src/x.py", {"沒有 FAKE 分支": "否定說明（測試用）"})
    assert violations("x = '沒有 FAKE 分支'\n", "src/x.py") == []
    assert violations("x = '沒有 FAKE 分支！'\n", "src/x.py") != []          # 差一個字就不算
    assert violations("x = '沒有 FAKE 分支'\n", "src/y.py") != []            # 換檔不算


@pytest.mark.parametrize("target", ["src/ui2/components/html.py", "src/ui2/views/me.py", "src/ui2/shell/app.py",
                                    "shared/ui2_contract/text.py", "app_ui2.py", "src/services/ui2/real_canonical.py"])
@pytest.mark.parametrize("snippet", ["\n_X = 'FAKE'\n", "\n_X = '<span>示意資料</span>'\n", "\n_X = f'FAKE-0001 {1}'\n"])
def test_guard_has_teeth_on_real_product_files(target, snippet):
    src = (ROOT / target).read_text(encoding="utf-8")
    assert violations(src, target) == []
    assert violations(src + snippet, target) != []
