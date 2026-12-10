"""TEST-ORDER-POLLUTION-D3M1B 根因守衛：對 PEP 562 barrel 的「轉發名稱」打補丁（不論有無 raising=False）會汙染後續測試。

機制：barrel（`src/**/__init__.py` 含 module-level `__getattr__`）把名稱即時轉給子模組，名稱不在 `vars(barrel)`。
`monkeypatch.setattr('src.data.macro.fetch_cbc_m1b_m2', fake)`（或 `setattr(barrel_var, 'name', fake)`）teardown 時
把「當下解析到的真函式」釘成套件屬性 ⇒ barrel 永久持有具體屬性、不再轉發 ⇒ 後續 patch 持有者子模組的測試被繞過
（例：test_d2_macro_sections 汙染 test_d3_m1b_proxy_not_scored，依序執行才紅）。
正解：patch 持有者子模組（`src.data.macro.tw_macro.fetch_cbc_m1b_m2`）。既有 `test_no_barrel_monkeypatch_pin.py` 只管 raising=False；
本檔補上「無 raising=False」的同機制（只收緊、不放寬任何既有守衛）。
"""
from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

_TESTS = Path(__file__).resolve().parent
_SRC = _TESTS.parent / "src"


def _barrels() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for init in _SRC.rglob("__init__.py"):
        try:
            tree = ast.parse(init.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if any(isinstance(n, ast.FunctionDef) and n.name == "__getattr__" for n in tree.body):
            pkg = ".".join(init.parent.relative_to(_SRC.parent).parts)
            subs = {p.stem for p in init.parent.glob("*.py") if p.stem != "__init__"} | {
                p.name for p in init.parent.iterdir() if p.is_dir()}
            out[pkg] = subs
    return out


def _forwarded(pkg: str, name: str, subs: set[str]) -> bool:
    """名稱是否由 barrel 轉發（非子模組名、且不在 vars(barrel)）。"""
    if name in subs:
        return False
    return name not in vars(importlib.import_module(pkg))


def find_polluting_patches(tests_dir: Path = _TESTS) -> list[tuple[str, int, str]]:
    barrels = _barrels()
    hits: list[tuple[str, int, str]] = []
    for f in sorted(tests_dir.rglob("*.py")):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
            continue
        local: dict[str, str] = {}      # 區域名稱 → barrel dotted
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in barrels:
                        local[a.asname or a.name] = a.name
            elif isinstance(n, ast.ImportFrom) and n.module:
                for a in n.names:
                    if f"{n.module}.{a.name}" in barrels:
                        local[a.asname or a.name] = f"{n.module}.{a.name}"
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call) or not n.args:
                continue
            fn = getattr(n.func, "attr", getattr(n.func, "id", ""))
            a0 = n.args[0]
            if fn in ("setattr", "patch", "delattr") and isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                pkg, _, leaf = a0.value.rpartition(".")
                if pkg in barrels and _forwarded(pkg, leaf, barrels[pkg]):
                    hits.append((f.name, n.lineno, a0.value))
            elif fn in ("setattr", "object", "delattr") and isinstance(a0, ast.Name) and a0.id in local \
                    and len(n.args) > 1 and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str):
                pkg = local[a0.id]
                if _forwarded(pkg, n.args[1].value, barrels[pkg]):
                    hits.append((f.name, n.lineno, f"{pkg}.{n.args[1].value}"))
    return hits


def test_no_test_patches_a_forwarded_barrel_name():
    hits = find_polluting_patches()
    assert hits == [], (
        "對 PEP 562 barrel 的轉發名稱打補丁（teardown 會把真函式釘成套件屬性、汙染後續測試）；"
        f"請改 patch 持有者子模組：{hits}")


def test_scanner_has_teeth(tmp_path):
    bad = tmp_path / "test_bad.py"
    bad.write_text(
        "def t(monkeypatch):\n    monkeypatch.setattr('src.data.macro.fetch_cbc_m1b_m2', lambda: 1)\n", encoding="utf-8")
    assert find_polluting_patches(tmp_path) == [(
        "test_bad.py", 2, "src.data.macro.fetch_cbc_m1b_m2")]
    ok = tmp_path / "test_ok.py"
    bad.unlink()
    ok.write_text(
        "def t(monkeypatch):\n    monkeypatch.setattr('src.data.macro.tw_macro.fetch_cbc_m1b_m2', lambda: 1)\n",
        encoding="utf-8")
    assert find_polluting_patches(tmp_path) == []


def test_submodule_patch_leaves_barrel_forwarding_after_undo():
    """負向對照（實跑）：patch 持有者子模組、undo 後，barrel 不得出現具體屬性。"""
    import src.data.macro as barrel
    for n in ("fetch_cbc_m1b_m2", "fetch_twii_m1b_m2_proxy", "fetch_macro_compass"):
        assert n not in vars(barrel), f"{n} 已被先前的測試釘成套件屬性（汙染）"
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("src.data.macro.tw_macro.fetch_cbc_m1b_m2", lambda **k: {"x": 1})
        assert barrel.fetch_cbc_m1b_m2() == {"x": 1}        # 轉發仍即時生效
    assert "fetch_cbc_m1b_m2" not in vars(barrel)


def test_barrel_holding_concrete_attr_bypasses_submodule_patch_control():
    """機制對照（不依賴 pytest 版本的 monkeypatch 還原細節）：barrel 一旦持有具體屬性就不再轉發，
    之後 patch 持有者子模組的測試被繞過——這正是 TEST-ORDER-POLLUTION-D3M1B 的失效方式。
    本測試自行模擬「舊寫法 teardown 釘死真函式」（直接 setattr 到 barrel），驗證 mock 被繞過，並於 finally 清乾淨不外洩。"""
    import src.data.macro as barrel
    import src.data.macro.tw_macro as tw
    name = "fetch_cbc_m1b_m2"
    vars(barrel).pop(name, None)                     # 先確保起點乾淨（自包含，不依賴其他測試的 import／順序狀態）
    assert name not in vars(barrel)
    real = getattr(barrel, name)                     # 轉發取得真函式
    try:
        setattr(barrel, name, real)                  # 模擬舊寫法 teardown：把真函式釘成套件屬性
        assert name in vars(barrel)
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(f"src.data.macro.tw_macro.{name}", lambda **k: {"mock": 1})
            assert tw.fetch_cbc_m1b_m2() == {"mock": 1}      # 子模組確實被 patch
            assert barrel.fetch_cbc_m1b_m2 is real           # 但 barrel 不再轉發 ⇒ 透過 barrel 取用的 caller 繞過 mock
    finally:
        vars(barrel).pop(name, None)
    assert name not in vars(barrel)
    assert barrel.fetch_cbc_m1b_m2 is real           # 清掉後恢復即時轉發
