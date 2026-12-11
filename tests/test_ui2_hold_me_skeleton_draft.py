"""R7 §2 缺口空槽草稿（👤 候選池／綜合決策／提醒／歷史訊號驗證／績效歸因；💼 持股健檢）— fast lane；離線、無時鐘。

旗標 `HOLD_ME_SKELETON_DRAFT`（views/me.py、views/hold.py）**預設關**＝輸出與先前逐位元相同；開啟後只多畫確定性空槽
（not_provided 晶片＋既有原因句；零數值、零新 CSS、零 caller／schema）。新字樣＝Copy 候選，本人核准前不得翻開。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.pages import P4_HOLD, P4_ME, P4_MARKET
from src.services.ui2 import real_canonical as RC
from src.services.ui2.real_canonical import get_real_page_vm
from src.ui2.components.html import skeleton_slot_html
from src.ui2.views import _page, hold, market, me
from tests.test_ui2_p1_human_text import _snapshots


def _chunks(view, vm, monkeypatch, holdings=None) -> list[str]:
    out: list[str] = []
    monkeypatch.setattr(view, "render_holdings_controls", lambda h: None, raising=False)
    monkeypatch.setattr(view, "_md", out.append)
    monkeypatch.setattr(_page, "_md", out.append)
    monkeypatch.setattr(_page.st, "expander", lambda *a, **k: _NullCtx())
    view.render(vm, holdings) if holdings is not None else view.render(vm)
    return out


class _NullCtx:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def _vms(page):
    return [(n, get_real_page_vm(page, s)) for n, s in _snapshots().items()]


def _ids(chunks):
    return re.findall(r'data-ui2-l1="([^"]+)"', "\n".join(chunks))


def test_flags_default_off_and_off_output_has_no_skeleton_slots(monkeypatch):
    assert me.HOLD_ME_SKELETON_DRAFT is False and hold.HOLD_ME_SKELETON_DRAFT is False
    for n, vm in _vms(P4_ME):
        assert not [i for i in _ids(_chunks(me, vm, monkeypatch)) if i.startswith("me_")], n
    for n, vm in _vms(P4_HOLD):
        assert "hold_health_slot" not in _ids(_chunks(hold, vm, monkeypatch)), n


def test_me_flag_on_adds_exactly_five_slots_in_order_before_onebrain(monkeypatch):
    monkeypatch.setattr(me, "HOLD_ME_SKELETON_DRAFT", True)
    want = [sid for sid, _ in T.ME_SKELETON_SLOTS_DRAFT]
    assert want == ["me_pool", "me_decision", "me_alerts", "me_signal_history", "me_attribution"]
    for n, vm in _vms(P4_ME):
        ids = _ids(_chunks(me, vm, monkeypatch))
        assert [i for i in ids if i.startswith("me_")] == want, n
        assert ids[-1] == "onebrain", n                      # 頁底唯一槽仍是最後一個 L1


def test_hold_flag_on_adds_health_slot_between_table_and_onebrain(monkeypatch):
    monkeypatch.setattr(hold, "HOLD_ME_SKELETON_DRAFT", True)
    for n, vm in _vms(P4_HOLD):
        ids = [i for i in _ids(_chunks(hold, vm, monkeypatch)) if i in {"hold_cap_slot", "hold_primary_slot", "hold_table", "hold_health_slot", "onebrain"}]
        assert ids == ["hold_cap_slot", "hold_primary_slot", "hold_table", "hold_health_slot", "onebrain"], (n, ids)


def test_slot_html_is_not_provided_only_no_numbers_and_escaped():
    h = skeleton_slot_html("x", "<b>t&</b>", "r<i>")
    assert 'data-state="not_provided"' in h and "&lt;b&gt;t&amp;&lt;/b&gt;" in h and "<i>" not in h
    for sid, title in T.ME_SKELETON_SLOTS_DRAFT:
        assert not re.search(r"\d", re.sub(r"<[^>]*>", "", skeleton_slot_html(sid, title, T.ME_SKELETON_REASON)))   # 去標籤後（可見文字）無任何數字


def test_reason_strings_reuse_existing_approved_wording():
    assert T.ME_SKELETON_REASON == RC._R_ME                       # 與既有 👤 原因句同字（不新造）
    assert T.HOLD_PRIMARY_REASON.startswith("需登入並讀取持股後才會顯示")


def test_skeleton_titles_are_exactly_the_copy_candidates():
    assert [t for _, t in T.ME_SKELETON_SLOTS_DRAFT] == ["候選池", "綜合決策", "提醒", "歷史訊號驗證", "績效歸因"]
    assert T.HOLD_HEALTH_SLOT_TITLE_DRAFT == "持股健檢"


# ── 📊 市場 AC §3.1 缺口空槽（MARKET_SKELETON_DRAFT）──────────────────────────────────
def test_market_flag_default_off_and_no_slots(monkeypatch):
    assert market.MARKET_SKELETON_DRAFT is False
    for n, vm in _vms(P4_MARKET):
        assert not [i for i in _ids(_chunks(market, vm, monkeypatch)) if i.startswith("mk_")], n


def test_market_flag_on_adds_four_slots_in_order_after_cards_before_onebrain(monkeypatch):
    monkeypatch.setattr(market, "MARKET_SKELETON_DRAFT", True)
    want = [sid for sid, _ in T.MARKET_SKELETON_SLOTS_DRAFT]
    assert want == ["mk_intl", "mk_vix_band", "mk_macro_mini", "mk_research"]
    for n, vm in _vms(P4_MARKET):
        ids = _ids(_chunks(market, vm, monkeypatch))
        assert [i for i in ids if i.startswith("mk_")] == want, n
        assert ids[-1] == "onebrain", n
        assert ids.index("onebrain") > ids.index("mk_research"), n


def test_market_reason_reuses_existing_wording_and_titles_are_copy_candidates():
    assert T.MARKET_SKELETON_REASON == RC._R_SESSION
    assert [t for _, t in T.MARKET_SKELETON_SLOTS_DRAFT] == ["國際市場", "VIX 與門檻", "總經迷你圖", "研究圖"]


# ── 本人授權 GPT 定稿（c7581270667）後的兩項調整 ───────────────────────────────────────────
class _Panel:
    def __init__(self, operable): self.operable = operable


def _reasons(chunks):
    return re.findall(r'ui2-primary-slot__reason">([^<]*)<', "\n".join(chunks))


@pytest.mark.parametrize("view,page,slots_reason,flag_attr", [(me, P4_ME, T.ME_SKELETON_REASON, "HOLD_ME_SKELETON_DRAFT"),
                                                               (hold, P4_HOLD, T.HOLD_PRIMARY_REASON, "HOLD_ME_SKELETON_DRAFT")])
def test_slot_reason_matches_actual_state_operable_never_says_login_required(monkeypatch, view, page, slots_reason, flag_attr):
    """空態原因按實際狀態匹配：功能可操作時不得再寫「需登入…尚未開放」（與畫面矛盾）；未可操作維持原句。全為既有字樣、零新字串。"""
    monkeypatch.setattr(view, flag_attr, True)
    for n, vm in _vms(page):
        base = [r for r in _reasons(_chunks(view, vm, monkeypatch, _Panel(False)))]
        op = [r for r in _reasons(_chunks(view, vm, monkeypatch, _Panel(True)))]
        # 只比骨架槽造成的差：頁面其他既有槽也可能用同句，故以出現次數差（骨架槽數）驗證，而不是整句不得存在
        n_slots = len(T.ME_SKELETON_SLOTS_DRAFT) if view is me else 1
        assert base.count(slots_reason) - op.count(slots_reason) == n_slots, n      # 可操作 → 骨架槽不再寫「需登入…」
        assert op.count(T.MARKET_SKELETON_REASON) - base.count(T.MARKET_SKELETON_REASON) == n_slots, n   # 改為既有泛用句
        assert T.MARKET_SKELETON_REASON == "此項目尚未開放"


def test_hold_health_slot_full_width_css_only_when_flag_on_and_targets_the_slot(monkeypatch):
    for n, vm in _vms(P4_HOLD):
        assert "grid-column" not in "".join(_chunks(hold, vm, monkeypatch)), n          # 旗標關：零輸出（逐位元不變）
    monkeypatch.setattr(hold, "HOLD_ME_SKELETON_DRAFT", True)
    for n, vm in _vms(P4_HOLD):
        html = "".join(_chunks(hold, vm, monkeypatch))
        assert hold.HOLD_HEALTH_FULLWIDTH_CSS in html, n
        assert "[data-ui2-l1=hold_health_slot]" in hold.HOLD_HEALTH_FULLWIDTH_CSS
        assert "@media (min-width:769px)" in hold.HOLD_HEALTH_FULLWIDTH_CSS         # 與 .ui2-h-body 變 grid 同斷點；手機本來就全寬
        assert "grid-column:1/-1" in hold.HOLD_HEALTH_FULLWIDTH_CSS
        from src.ui2.shell import css
        assert "hold_health_slot" not in css.CSS                                    # 全域 CSS／golden 不動
