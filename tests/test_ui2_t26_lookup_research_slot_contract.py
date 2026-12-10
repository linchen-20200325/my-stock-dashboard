"""T26／M31 頁級契約（R7_S10 §3.7 一，GPT c7581270667 21:45Z 裁示；AI2 派工）— fast lane；離線、無時鐘。

裁示：M31／T26 為同一 OneBrain 核心、不同頁級投影。🎯 頁底 `onebrain` 槽＝**唯一正式分析槽**；查一檔 `lk_f3`（`lk_research`）
僅可為既有靜態／確定性摘要或指向頁底，**不得新增第二個 AI 分析／caller**。

本檔只鎖現況（零產品碼變更；預設行為不變）：
1. 🎯 VM（REAL 各快照）：L1 `onebrain` 恰好 1 個；查一檔區 `lk_research` 為 L2 evidence、`lk_f3` 為 not_provided 且無值。
2. `lk_research` 不在 `SHOWN_FOLDS`（畫面不渲染第二個研究解釋槽）；`onebrain` 只由頁底槽畫（兩模式 skip）。
3. 原始碼守衛：`target.py`／`_page.py`／`real_canonical.py` 不 import 任何 OneBrain／digest／provider 模組（無 caller；Stage F／I1144-WIRING-GATE HOLD）。
文案：任何「指向頁底」新字串＝Copy Gate 候選，本檔不新增、不預設。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from shared.ui2_contract.pages import P4_TARGET
from src.services.ui2.real_canonical import get_real_page_vm
from src.ui2.views import _page

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_FORBIDDEN = ("onebrain", "decision_digest", "market_lens", "llm", "anthropic", "openai", "gemini")


def _snaps() -> dict:
    from tests.test_ui2_p2_primary_slot import _snapshots
    return _snapshots()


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
    out: set[str] = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(n.module or "")
            out |= {f"{n.module}.{a.name}" for a in n.names}
    return out


@pytest.mark.parametrize("rel", ["src/ui2/views/target.py", "src/ui2/views/_page.py", "src/services/ui2/real_canonical.py"])
def test_page_layer_has_no_onebrain_or_llm_import(rel):
    bad = [m for m in _imports(_ROOT / rel) if any(k in m.lower() for k in _FORBIDDEN)]
    assert not bad, (rel, bad)


def test_guard_has_teeth(tmp_path):
    p = tmp_path / "x.py"
    p.write_text("from src.services.ui2 import onebrain_shadow\nimport anthropic\n", encoding="utf-8")
    assert [m for m in _imports(p) if any(k in m.lower() for k in _FORBIDDEN)]
