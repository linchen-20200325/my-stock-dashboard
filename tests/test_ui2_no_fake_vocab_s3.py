"""【No-Fake S3】產品詞彙守衛：FAKE 專用的 L0 常數／型別／VM 欄位已自產品移除，且不得被偷偷加回。

負控（每條守衛都有 mutation）；字串皆為測試內現編字面。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

_REMOVED_NAMES = frozenset({
    "FEED_FAKE", "FEED_IDS", "SCENARIO_IDS", "SCENARIO_COLD", "SCENARIO_LOADED", "SCENARIO_MISSING",
    "SCENARIO_STALE", "SCENARIO_UNAVAILABLE", "SCENARIO_NOT_EVALUATED",
    "ACCOUNT_IDS", "ACCOUNT_SIGNED_IN", "ACCOUNT_SIGNED_OUT", "ACCOUNT_UNAVAILABLE",
    "PREVIEW_BANNER_TEXT", "PREVIEW_BANNER_NOTE", "FAKE_SOURCE_PREFIX", "AccountVM",
    "account_from_canonical", "is_fake",
})
_PRODUCT_ROOTS = ("shared/ui2_contract", "src/services/ui2", "src/ui2")
_PRODUCT_FILES = ("app_ui2.py",)


def vocab_violations(source: str) -> list[str]:
    """AST：任何識別字（名稱／屬性／import 名／別名／函式參數／類別或函式定義／關鍵字參數）等於已移除詞彙 → 違規。"""
    out: list[str] = []
    for n in ast.walk(ast.parse(source)):
        names: list[str] = []
        if isinstance(n, ast.Name):
            names.append(n.id)
        elif isinstance(n, ast.Attribute):
            names.append(n.attr)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.append(n.name)
        elif isinstance(n, ast.arg):
            names.append(n.arg)
        elif isinstance(n, ast.keyword) and n.arg:
            names.append(n.arg)
        elif isinstance(n, ast.alias):
            names.append(n.name.split(".")[-1])
            if n.asname:
                names.append(n.asname)
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            names.append(n.target.id)
        out += [x for x in names if x in _REMOVED_NAMES]
    return out


def _product_py() -> list[Path]:
    files: list[Path] = []
    for d in _PRODUCT_ROOTS:
        files += sorted((ROOT / d).rglob("*.py"))
    files += [ROOT / f for f in _PRODUCT_FILES]
    return [p for p in files if "__pycache__" not in p.parts]


def test_product_tree_has_no_removed_vocabulary():
    bad = {p.relative_to(ROOT).as_posix(): vocab_violations(p.read_text(encoding="utf-8")) for p in _product_py()}
    bad = {k: v for k, v in bad.items() if v}
    # `is_fake` 允許只出現在 `_banner_for` 的 canonical 拒收字串（字串常數，不是識別字）→ AST 識別字掃描不計
    assert bad == {}, bad


def test_l0_contract_exports_only_the_real_axis():
    from shared.ui2_contract import pages, text, models
    for mod in (pages, text, models):
        for name in _REMOVED_NAMES:
            assert not hasattr(mod, name), f"{mod.__name__}.{name} 仍在產品 L0"
    assert pages.SCENARIO_REAL == "real" and pages.FEED_REAL == "real"
    assert [n for n in dir(pages) if n.startswith("SCENARIO_")] == ["SCENARIO_REAL"]
    assert [n for n in dir(pages) if n.startswith("FEED_")] == ["FEED_REAL"]


def test_pagevm_and_context_have_no_fake_fields():
    from shared.ui2_contract.models import PageContext, PageVM
    assert "is_fake" not in {f.name for f in dataclasses.fields(PageVM)}
    assert "account" not in {f.name for f in dataclasses.fields(PageContext)}


from shared.ui2_contract.pages import P4_ME, PAGE_IDS as _PAGE_IDS


@pytest.mark.parametrize("page", list(_PAGE_IDS))
def test_product_builder_rejects_fake_canonical(page):
    from src.services.ui2.vm_common import build_page_vm
    from tests.fixtures.ui2_scenarios import fake_canonical
    c = fake_canonical(page, "cold")
    with pytest.raises(ValueError):
        build_page_vm(c)                                   # is_fake／非 real 場景


def test_product_builder_rejects_account_and_foreign_scenario():
    from src.services.ui2.vm_common import build_page_vm
    from tests.fixtures.ui2_scenarios import fake_canonical
    base = fake_canonical(P4_ME, "loaded")
    # 中和 FAKE 標記後，只剩 account：仍必須被拒
    c = dict(base, scenario="real", is_fake=False)
    c.pop("account", None)
    c["account"] = {"id": "signed_in"}
    with pytest.raises(ValueError):
        build_page_vm(c)
    # 只剩場景 id 不是 real：拒
    c2 = dict(base, scenario="loaded", is_fake=False)
    c2.pop("account", None)
    with pytest.raises(ValueError):
        build_page_vm(c2)


def test_allowed_session_writes_exclude_the_removed_axes():
    from tests.test_ui2_real_feed import ALLOWED_UI2_WRITES
    assert "ui2_scenario" not in ALLOWED_UI2_WRITES and "ui2_account" not in ALLOWED_UI2_WRITES
    assert ALLOWED_UI2_WRITES == frozenset({"ui2_page", "ui2_feed", "ui2_target_mode", "ui2_dark", "ui2_nav_collapsed"})   # R6-UI-S1：+2 純 UI 偏好 toggle


# ───────────────────────── teeth（mutation）
@pytest.mark.parametrize("snippet", [
    "FEED_FAKE = 'fake'\n",
    "from shared.ui2_contract.pages import SCENARIO_COLD\n",
    "from shared.ui2_contract.pages import ACCOUNT_SIGNED_IN as A\n",
    "class AccountVM:\n    pass\n",
    "def f(vm):\n    return vm.is_fake\n",
    "def f(*, is_fake=False):\n    return is_fake\n",
    "x = PREVIEW_BANNER_TEXT\n",
    "x = FAKE_SOURCE_PREFIX + 'a'\n",
    "class V:\n    is_fake: bool = False\n",
    "f(account_from_canonical=1)\n",
])
def test_vocab_guard_has_teeth_snippets(snippet):
    assert vocab_violations("x = 1\n") == []
    assert vocab_violations("x = 1\n" + snippet), snippet


@pytest.mark.parametrize("target", [
    "shared/ui2_contract/pages.py", "shared/ui2_contract/models.py", "shared/ui2_contract/text.py",
    "src/services/ui2/vm_common.py", "src/services/ui2/real_canonical.py", "src/ui2/shell/app.py", "app_ui2.py",
])
@pytest.mark.parametrize("snippet", ["\nFEED_FAKE = 'fake'\n", "\nACCOUNT_IDS = ()\n", "\nclass AccountVM:\n    pass\n"])
def test_vocab_guard_has_teeth_on_real_product_files(target, snippet):
    src = (ROOT / target).read_text(encoding="utf-8")
    assert vocab_violations(src) == []
    assert vocab_violations(src + snippet)
