"""守衛：禁止對 `src.compute.etf` barrel（PEP 562 `__getattr__`）以 raising=False 打補丁。

機制：barrel 的 `__getattr__` 把名稱轉給子模組，名稱不在 `vars(barrel)`。
`monkeypatch.setattr(barrel, name, fake, raising=False)` 認為「原本不存在」，teardown 時
不是還原轉發，而是把「當下解析到的真函式」釘成套件屬性 → 後續改 patch 持有者子模組的測試失效
（例：test_ai_qa_service 汙染 test_issue1208 的 provenance 測試，依序執行才紅）。
正解：patch 持有者子模組（etf_helpers／etf_quality／etf_categories…），不加 raising=False。
本檔為靜態 AST 掃描（不做 conftest autouse）。
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

_BARREL = "src.compute.etf"
_TESTS = Path(__file__).resolve().parent


def _barrel_aliases(tree: ast.AST) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {(a.asname or a.name) for a in n.names if a.name == _BARREL and a.asname}
        elif isinstance(n, ast.ImportFrom) and n.module == "src.compute":
            out |= {(a.asname or a.name) for a in n.names if a.name == "etf"}
    return out


def find_violations(source: str) -> list[int]:
    """回傳違規行號：setattr(<barrel 別名或 'src.compute.etf.x' 字串>, ..., raising=False)。"""
    tree = ast.parse(source)
    aliases = _barrel_aliases(tree)
    bad: list[int] = []
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "setattr"):
            continue
        if not any(k.arg == "raising" and isinstance(k.value, ast.Constant) and k.value.value is False
                   for k in n.keywords):
            continue
        a0 = n.args[0] if n.args else None
        if isinstance(a0, ast.Name) and a0.id in aliases:
            bad.append(n.lineno)
        elif isinstance(a0, ast.Constant) and isinstance(a0.value, str) and a0.value.startswith(_BARREL + ".") and "." not in a0.value[len(_BARREL) + 1:]:
            bad.append(n.lineno)
    return bad


def test_no_test_pins_barrel_with_raising_false():
    hits = []
    for p in sorted(_TESTS.rglob("*.py")):
        if p.name == Path(__file__).name:
            continue
        try:
            src = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "raising" not in src:
            continue
        try:
            hits += [f"{p.relative_to(_TESTS)}:{ln}" for ln in find_violations(src)]
        except SyntaxError:
            continue
    assert not hits, "對 src.compute.etf barrel 用 raising=False 打補丁（請改 patch 持有者子模組）：" + ", ".join(hits)


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(monkeypatch):\n    monkeypatch.setattr(E, 'x', 1, raising=False)\n",
    "from src.compute import etf as CE\ndef t(mp):\n    mp.setattr(CE, 'x', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, raising=False)\n",
    "def t(mp):\n    mp.setattr('src.compute.etf.compute_etf_quality', 1, True, raising=False)\n",
])
def test_injection_is_detected(snippet):
    assert find_violations(snippet), "注入違規樣式未被偵測 → 守衛失效"


@pytest.mark.parametrize("snippet", [
    "import src.compute.etf as E\ndef t(mp):\n    mp.setattr(E, 'x', 1)\n",                       # 無 raising=False
    "import src.compute.etf.etf_quality as Q\ndef t(mp):\n    mp.setattr(Q, 'x', 1, raising=False)\n",  # 子模組
    "def t(mp):\n    mp.setattr('src.compute.etf.etf_quality.compute_etf_quality', 1, raising=False)\n",  # 子模組字串路徑
    "import src.data.etf as D\ndef t(mp):\n    mp.setattr(D, 'x', 1, raising=False)\n",           # 別的套件
])
def test_clean_patterns_not_flagged(snippet):
    assert not find_violations(snippet)
