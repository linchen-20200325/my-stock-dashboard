"""R6-UI-S3-ONEBRAIN-BOTTOM — 頁底單一 OneBrain 槽的頁內順序契約（fast lane；離線、無時鐘）。

授權：客戶 #1199 c7471280909 ⑤（頁底全寬 OneBrain 白話摘要）；Active Contract §14 ⑤（#1394）取代 §7／DEC-157 的舊順序；
AI2 派工 #1199（R6-UI-S3-ONEBRAIN-BOTTOM）。**只動位置，不動內容**：槽內一律維持現行 `⬜ 此功能尚未開放`
（無合法輸入；Stage F／Provider／caller HOLD）。

本切片範圍：S3-a＝**💼 OneBrain 移到頁底**；S3-b（客戶 c7471691237 F=A）＝🎯／👤 新增頁底單一槽（既有 golden／baseline 期望值不改、
比對前剔除該槽；見 tests/fixtures/ui2_onebrain_slot.py）；📊 已是頁底（本檔鎖住）；🗂 無槽（本檔鎖住）。

釘的契約（REAL 與 FAKE 夾具皆驗）：
1. 📊／💼：各**恰好 1 個** OneBrain 槽，且是該頁**最後**一個內容區塊（📊 REAL 之後最多只可有一個既有頁尾區塊）。
2. 🗂 資料與設定：**沒有** OneBrain 槽、也沒有投資 AI 區塊（§14 ⑥「不呼叫投資 AI」）。
3. 槽內文字與現行逐字相同（`🤖 OneBrain Outlook`／`🤖 OneBrain 持股摘要`＋`此功能尚未開放`）；沒有新增文案、沒有數字。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET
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
@pytest.mark.parametrize("page", [P4_MARKET, P4_HOLD, P4_TARGET, P4_ME])
def test_market_hold_target_me_pages_have_exactly_one_onebrain_slot_in_vm(page):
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


def test_me_onebrain_is_the_last_block_and_unique(monkeypatch):
    """👤（S3-b）：頁底恰好一個槽、在稽核入口（sysinfo）之後；VM 最後一個區塊。"""
    from src.ui2.views import me
    for label, vm in _vm_cases(P4_ME):
        assert vm.context.sections[-1].section_id == "onebrain", label
        chunks = _chunks(me, vm, monkeypatch)
        assert "\n".join(chunks).count(OB) == 1, label
        assert _last_l1_marker(chunks) == "onebrain", label


def test_target_onebrain_is_the_last_element_in_both_modes():
    """🎯（S3-b）：兩種模式皆恰好一個槽且是整頁最後一個元素（golden 測試另以剔除後逐元素相同鎖住其餘內容）。"""
    from streamlit.testing.v1 import AppTest
    from tests.test_ui2_lookup_p1 import _app, _snapshot
    for sc in ("cold", "loaded"):
        for mode in ("curated", "lookup"):
            s = _snapshot(_app(scenario=sc, mode=mode))
            hits = [i for i, r in enumerate(s) if r[0] == "Markdown" and OB in r[1]]
            assert hits == [len(s) - 1], (sc, mode, hits)
            assert _OB_TITLES & {t for t in _OB_TITLES if t in s[-1][1]} and _STAGE_G_TEXT in s[-1][1]


# ── S3-b 加強（O1 c7475598828 SHOULD）：標題全頁恰 1 次＋剔除 helper 自身 teeth ─────────────────────────────
def _onebrain_title_count(chunks: list[str]) -> int:
    return "\n".join(chunks).count("🤖 OneBrain Outlook")


@pytest.mark.parametrize("page,modname", [(P4_ME, "me")])
def test_onebrain_title_appears_exactly_once_on_the_page_and_dropping_skip_turns_red(monkeypatch, page, modname):
    """頁底槽只畫一次：`render_sections(skip=…)` 被拿掉（突變）→ 區塊在中段又畫一次 → 標題出現 2 次，檢查必須轉紅。"""
    import importlib
    mod = importlib.import_module(f"src.ui2.views.{modname}")
    for label, vm in _vm_cases(page):
        assert _onebrain_title_count(_chunks(mod, vm, monkeypatch)) == 1, label
    real = mod.render_sections
    monkeypatch.setattr(mod, "render_sections", lambda vm_, **kw: real(vm_, **{k: v for k, v in kw.items() if k != "skip"}))
    _, vm = next(iter(_vm_cases(page)))
    assert _onebrain_title_count(_chunks(mod, vm, monkeypatch)) == 2         # 突變成立（重複），故上面的「恰 1」檢查有牙


def test_strip_helper_has_teeth_against_weakened_assertions():
    """剔除 helper 的兩道斷言（恰 1 個且 L1／必須最後）各自有牙：缺少、重複、非 L1、不在最後 → 全部 AssertionError。"""
    import dataclasses
    from tests.fixtures.ui2_onebrain_slot import strip_onebrain_slot
    vm = get_preview_page_vm(P4_ME, "loaded")
    secs = list(vm.context.sections)
    ob = secs[-1]
    assert ob.section_id == "onebrain" and strip_onebrain_slot(vm).context.sections == tuple(secs[:-1])

    def with_secs(new):
        return dataclasses.replace(vm, context=dataclasses.replace(vm.context, sections=tuple(new)))
    bad = {
        "missing": with_secs(secs[:-1]),
        "duplicate": with_secs([*secs, ob]),
        "not_L1": with_secs([*secs[:-1], dataclasses.replace(ob, level="L2")]),
        "not_last": with_secs([ob, *secs[:-1]]),
    }
    for name, v in bad.items():
        with pytest.raises(AssertionError):
            strip_onebrain_slot(v)
        assert name


def test_snapshot_ex_slot_has_teeth():
    """AppTest 版剔除（`_snapshot_ex_slot`）：槽不在最後／重複／缺少 → AssertionError。"""
    from tests.test_ui2_lookup_p1 import _snapshot_ex_slot
    slot = ["Markdown", f"<div {OB}>x</div>", "None"]
    other = ["Markdown", "<div>y</div>", "None"]

    import tests.test_ui2_lookup_p1 as L
    orig = L._snapshot
    try:
        L._snapshot = lambda a: a
        assert _snapshot_ex_slot([other, slot]) == [other]
        for bad in ([slot, other], [other, slot, slot], [other, other]):
            with pytest.raises(AssertionError):
                _snapshot_ex_slot(bad)
    finally:
        L._snapshot = orig
