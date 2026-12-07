"""R6-UI-S3-ONEBRAIN-BOTTOM — 頁底單一 OneBrain 槽的頁內順序契約（fast lane；離線、無時鐘）。

授權：客戶 #1199 c7471280909 ⑤（頁底全寬 OneBrain 白話摘要）；Active Contract §14 ⑤（#1394）取代 §7／DEC-157 的舊順序；
AI2 派工 #1199（R6-UI-S3-ONEBRAIN-BOTTOM）。**只動位置，不動內容**：槽內一律維持現行 `⬜ 此功能尚未開放`
（無合法輸入；Stage F／Provider／caller HOLD）。

本切片範圍（S3-a）：**💼 OneBrain 移到頁底**；📊 已是頁底（本檔鎖住）；🗂 無槽（本檔鎖住）。🎯／👤 新增頁底槽會改變
既有 golden／baseline 輸出（需調整守衛期望值），**不在本切片**（待客戶／GPT 裁示後另批）。

釘的契約（REAL 與 FAKE 夾具皆驗）：
1. 📊／💼：各**恰好 1 個** OneBrain 槽，且是該頁**最後**一個內容區塊（📊 REAL 之後最多只可有一個既有頁尾區塊）。
2. 🗂 資料與設定：**沒有** OneBrain 槽、也沒有投資 AI 區塊（§14 ⑥「不呼叫投資 AI」）。
3. 槽內文字與現行逐字相同（`🤖 OneBrain Outlook`／`🤖 OneBrain 持股摘要`＋`此功能尚未開放`）；沒有新增文案、沒有數字。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET
from src.services.ui2.real_canonical import get_real_page_vm
from src.ui2.views import _page
from tests.fixtures.ui2_preview_feed import get_preview_page_vm
from tests.fixtures.ui2_scenarios import SCENARIO_IDS

OB = 'data-ui2-l1="onebrain"'
_STAGE_G_TEXT = "此功能尚未開放"
_OB_TITLES = {"🤖 OneBrain Outlook", "🤖 OneBrain 持股摘要"}


def _vm_cases(page: str):
    """(label, vm)：FAKE 夾具各情境＋REAL 各快照。"""
    for sc in SCENARIO_IDS:
        yield f"fake/{sc}", get_preview_page_vm(page, sc)
    for name, snap in _vms_snapshots().items():
        yield f"real/{name}", get_real_page_vm(page, snap)


def _vms_snapshots() -> dict:
    from tests.test_ui2_p2_primary_slot import _snapshots
    return _snapshots()


def _onebrain_sections(vm):
    return [s for s in vm.context.sections if s.section_id == "onebrain" and s.level == "L1"]


# ── 1) VM：恰好一個 L1 onebrain 區塊（📊💼🎯👤）；🗂 沒有 ────────────────────────────
@pytest.mark.parametrize("page", [P4_MARKET, P4_HOLD])
def test_market_and_hold_pages_have_exactly_one_onebrain_slot_in_vm(page):
    for label, vm in _vm_cases(page):
        secs = _onebrain_sections(vm)
        assert len(secs) == 1, (page, label)
        assert secs[0].title in _OB_TITLES, (page, label, secs[0].title)
        assert not re.search(r"\d", " ".join(str(getattr(f, "value", "") or "") for f in secs[0].fields)), (page, label)


def test_data_page_has_no_onebrain_or_investment_ai_section_in_vm():
    """🗂：不呼叫投資 AI（客戶 c7471280909 ⑥）——VM 不得有 onebrain 區塊。"""
    for label, vm in _vm_cases(P4_DATA):
        assert not [s for s in vm.context.sections if "onebrain" in s.section_id.lower()], label
        assert not [s for s in vm.context.sections if "OneBrain" in s.title], label


# ── 2) 渲染：onebrain 是頁面最後一個 L1 內容區塊（📊／💼）──────────
def _chunks(view_module, vm, monkeypatch, **kw) -> list[str]:
    out: list[str] = []
    monkeypatch.setattr(view_module, "_md", out.append)
    monkeypatch.setattr(_page, "_md", out.append)
    view_module.render(vm, **kw)
    return out


def _last_l1_marker(chunks: list[str]) -> str | None:
    marks = [m for c in chunks for m in re.findall(r'data-ui2-l1="([a-z0-9_]+)"', c)]
    return marks[-1] if marks else None


def test_market_onebrain_is_the_last_content_block_at_most_one_footer_block_may_follow(monkeypatch):
    """📊：OneBrain 之後最多只允許一個既有頁尾區塊（客戶授權的既有區塊；REAL 才有）。該頁尾與頁底 OneBrain
    誰在最末，屬待 P1／GPT 定的契約問題，本切片不動。"""
    from src.ui2.views import market
    for label, vm in _vm_cases(P4_MARKET):
        chunks = _chunks(market, vm, monkeypatch)
        assert sum(c.count(OB) for c in chunks) == 1, label
        i = next(k for k, c in enumerate(chunks) if OB in c)
        tail = "".join(chunks[i + 1:])
        assert tail.count("ui2-section-title") <= 1, label            # 最多一個尾端區塊


def test_hold_onebrain_is_the_last_block_inside_hold_body(monkeypatch):
    from src.ui2.views import hold
    for label, vm in _vm_cases(P4_HOLD):
        chunks = _chunks(hold, vm, monkeypatch)
        blob = "\n".join(chunks)
        assert blob.count(OB) == 1, label
        order = re.findall(r'data-ui2-l1="(hold_cap_slot|hold_primary_slot|hold_table|onebrain)"', blob)
        assert order == ["hold_cap_slot", "hold_primary_slot", "hold_table", "onebrain"], (label, order)
        assert _last_l1_marker(chunks) == "onebrain", label
