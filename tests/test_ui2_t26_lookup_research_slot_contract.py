"""T26／M31 頁級契約（R7_S10 §3.7 一，GPT c7581270667 21:45Z 裁示；AI2 派工）— fast lane；離線、無時鐘。

裁示：M31／T26 為同一 OneBrain 核心、不同頁級投影。🎯 頁底 `onebrain` 槽＝**唯一正式分析槽**；查一檔 `lk_f3`（`lk_research`）
僅可為既有靜態／確定性摘要或指向頁底，**不得新增第二個 AI 分析／caller**。

本檔只鎖現況（零產品碼變更；預設行為不變）：
1. 🎯 VM（REAL 各快照）：L1 `onebrain` 恰好 1 個；查一檔區 `lk_research` 為 L2 evidence、`lk_f3` 為 not_provided 且無值。
2. 只鎖資料層等價斷言：`lk_research` 為 L2 evidence，不在 `SHOWN_FOLDS`（L2 不經白名單即不渲染）；`onebrain` 為 L1，亦不經 `SHOWN_FOLDS`。
   **渲染層**（頁底為頁內最後一個 L1、兩模式 skip）由 `tests/test_ui2_onebrain_bottom_s3.py` 承擔，本檔不重複。
3. 原始碼守衛：`target.py`／`_page.py`／`real_canonical.py` 不 import 任何 OneBrain／digest／provider 模組（無 caller；Stage F／I1144-WIRING-GATE HOLD）。
已知限制：import 守衛是 AST 靜態掃描，**動態 `importlib.import_module`／`__import__` 字串不在覆蓋內**（不擴測；真正的 caller 需另有 Gate）。
文案：任何「指向頁底」新字串＝Copy Gate 候選，本檔不新增、不預設。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from shared import regime_arbiter as RA
from shared.ui2_contract.pages import P4_TARGET
from src.services.ui2.real_canonical import RealFeedSnapshot, RegimeFact, TwiiFact, get_real_page_vm
from src.ui2.views import _page

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_FORBIDDEN = ("onebrain", "decision_digest", "market_lens", "llm", "anthropic", "openai", "gemini")


def _snaps() -> dict[str, RealFeedSnapshot]:
    """本檔自足的最小快照集（不跨檔 import 他檔私有 helper）：已載入／未載入／上游不可用。"""
    twii = TwiiFact(ok=True, close=(23456.789,), as_of="2026-11-02", is_stale=False, stale_reason="", age_days=1,
                    has_upstream_error=False, error_type="", failed=False, source="本地加權指數歷史快取")
    bull = RegimeFact("bull", "🟢", RA.SOURCE_BULL_SCORE, True)
    unloaded = RegimeFact("unknown", "⬜", RA.SOURCE_UNLOADED, False)
    S = RealFeedSnapshot.of
    return {"loaded": S(twii, "", bull, ""), "unloaded": S(twii, "", unloaded, ""), "unavailable": S(None, "OSError", None, "RuntimeError")}


def _real_target_vms():
    return [(n, get_real_page_vm(P4_TARGET, s)) for n, s in _snaps().items()]


def test_target_has_exactly_one_formal_onebrain_slot_and_lookup_research_is_not_a_second_caller():
    cases = _real_target_vms()
    assert cases
    for name, vm in cases:
        ob = [s for s in vm.context.sections if s.section_id == "onebrain" and s.level == "L1"]
        assert len(ob) == 1, name
        lk = [s for s in vm.context.target.lookup.sections if s.section_id == "lk_research"]
        assert len(lk) == 1 and lk[0].level == "L2", name
        assert [f.label for f in lk[0].fields] == ["研究解釋"], name
        for f in lk[0].fields:
            assert f.value_text is None and f.capability.value == "not_provided" and f.freshness.source is None, (name, f)
        # 查一檔區不得再出現 onebrain 區塊（唯一正式槽＝頁底）
        assert not [s for s in vm.context.target.lookup.sections if "onebrain" in s.section_id.lower()], name


def test_lookup_research_is_not_rendered_as_a_second_slot():
    assert not _page.is_shown_fold(P4_TARGET, "lk_research")
    assert not _page.is_shown_fold(P4_TARGET, "onebrain")     # onebrain 一律走頁底槽，不走 expander


def _imports(path: pathlib.Path) -> set[str]:
    return _imports_of_source(path.read_text(encoding="utf-8"))


def _imports_of_source(src: str) -> set[str]:
    out: set[str] = set()
    for n in ast.walk(ast.parse(src)):          # ast.walk 含函式內延遲 import
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
            out |= {f"{('.' * n.level) + (n.module or '')}.{a.name}" for a in n.names}
    return out


def _hits(mods: set[str]) -> list[str]:
    return [m for m in mods if any(k in m.lower() for k in _FORBIDDEN)]


@pytest.mark.parametrize("rel", ["src/ui2/views/target.py", "src/ui2/views/_page.py", "src/services/ui2/real_canonical.py"])
def test_page_layer_has_no_onebrain_or_llm_import(rel):
    assert not _hits(_imports(_ROOT / rel)), rel


# 四類寫法各自獨立斷言：廢掉對應分支（Import／ImportFrom／相對／函式內）任一，對應測試即紅。
@pytest.mark.parametrize("kind,src", [
    ("plain_import", "import anthropic\n"),
    ("from_import", "from src.services.ui2 import onebrain_shadow\n"),
    ("relative_import", "from . import onebrain_shadow\n"),
    ("relative_module", "from .onebrain_shadow import x\n"),
    ("lazy_in_function", "def f():\n    from shared import decision_digest\n"),
    ("lazy_plain_in_function", "def f():\n    import openai\n"),
])
def test_guard_detects_each_import_form(kind, src):
    assert _hits(_imports_of_source(src)), kind


def test_guard_has_no_false_positive_on_clean_source():
    assert not _hits(_imports_of_source("import os\nfrom pathlib import Path\nfrom . import _page\n"))
