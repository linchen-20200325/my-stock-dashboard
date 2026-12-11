"""lk_f3 指標句（GPT 定稿 c7581270667；T26／M31 順承）：旗標 `LK_RESEARCH_POINTER_DRAFT` 預設關＝輸出與 main 逐位元相同；
開啟後只在「🔎 查一檔模式且有結果」時、頁底 OneBrain 槽之前多一行指標句（⛔ 第二個 🤖 區塊／AI caller／跳轉；lk_f3 仍 not_provided、不入 SHOWN_FOLDS）。
離線、無時鐘。"""
from __future__ import annotations

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP
from src.ui2.views import _page, target as TG

POINTER = "完整研究解釋請見頁底 🤖 OneBrain Outlook"


def _run(monkeypatch, *, mode, queried, local_html=None, flag=False, replaces=False):
    out: list[str] = []
    monkeypatch.setattr(TG, "LK_RESEARCH_POINTER_DRAFT", flag)
    monkeypatch.setattr(TG, "_md", out.append)
    monkeypatch.setattr(TG, "render_title", lambda vm, **k: out.append("[title]"))
    monkeypatch.setattr(TG, "render_cards", lambda *a, **k: out.append("[cards]"))
    monkeypatch.setattr(TG, "render_sections", lambda *a, **k: out.append("[sections]"))
    monkeypatch.setattr(TG, "render_page_bottom_slot", lambda vm: out.append("[ONEBRAIN]"))
    monkeypatch.setattr(TG, "target_first_screen_html", lambda *a, **k: "[first]")
    monkeypatch.setattr(TG, "lookup_result_html", lambda l: "[result]")
    monkeypatch.setattr(TG, "_render_lookup_input", lambda p: None)
    monkeypatch.setattr(TG, "_render_local_block", lambda *a, **k: TG.LocalOutcome(local_html, replaces, False))
    monkeypatch.setattr(TG.st, "container", lambda **k: nullcontext())
    monkeypatch.setattr(TG.st, "radio", lambda *a, **k: None)
    monkeypatch.setattr(TG, "kept_target_mode", lambda: None)
    t = SimpleNamespace(
        default_mode=mode, modes=[SimpleNamespace(mode_id=MODE_CURATED, label="a"), SimpleNamespace(mode_id=MODE_LOOKUP, label="b")],
        search=SimpleNamespace(placeholder="p"), lookup=SimpleNamespace(summary=None, queried=queried, sections=()))
    vm = SimpleNamespace(context=SimpleNamespace(target=t, first_screen=SimpleNamespace(current_state=None)),
                         slice=SimpleNamespace(active_mode=mode))
    TG._render(vm, lookup_input=True, local_lookup=(object() if local_html is not None or replaces else None))
    return out


CASES = [dict(mode=MODE_LOOKUP, queried=True), dict(mode=MODE_LOOKUP, queried=False), dict(mode=MODE_CURATED, queried=True),
         dict(mode=MODE_LOOKUP, queried=False, local_html="[local]"), dict(mode=MODE_LOOKUP, queried=True, replaces=True)]


def test_flag_default_off_and_pointer_text_is_the_gpt_final():
    assert TG.LK_RESEARCH_POINTER_DRAFT is False
    assert T.LK_RESEARCH_POINTER == POINTER


@pytest.mark.parametrize("kw", CASES)
def test_flag_off_output_has_no_pointer(monkeypatch, kw):
    assert not [c for c in _run(monkeypatch, flag=False, **kw) if "OneBrain Outlook" in c]


@pytest.mark.parametrize("kw", CASES)
def test_flag_on_changes_output_only_by_one_pointer_line_when_lookup_has_a_result(monkeypatch, kw):
    off = _run(monkeypatch, flag=False, **kw)
    on = _run(monkeypatch, flag=True, **kw)
    shown = kw["mode"] == MODE_LOOKUP and not kw.get("replaces") and (kw["queried"] or kw.get("local_html") is not None)
    if not shown:
        assert on == off                                         # 其他情形（curated／未查詢／入口被拒）逐位元相同
        return
    extra = [c for c in on if c not in off]
    assert len(extra) == 1 and POINTER in extra[0] and 'data-ll-pointer="research"' in extra[0]
    assert on[-2] == extra[0] and on[-1] == "[ONEBRAIN]"        # 緊接頁底唯一 OneBrain 槽之前
    assert [c for c in on if c != extra[0]] == off


def test_pointer_is_a_plain_note_not_a_second_ai_slot_nor_fold():
    assert ("p4_target", "lk_research") not in _page.SHOWN_FOLDS and ("p4_target", "lk_f3") not in _page.SHOWN_FOLDS
    from src.services.ui2.real_canonical import real_canonical
    # lk_f3 仍是 not_provided（VM 不動）
    from tests.test_ui2_p1_human_text import _snapshots
    snap = next(iter(_snapshots().values()))
    secs = real_canonical("p4_target", snap)["target"]["lookup"]["sections"]
    f3 = [f for s in secs for f in s["fields"] if f["key"] == "lk_f3"]
    assert f3 and f3[0]["state"] == "not_provided"
