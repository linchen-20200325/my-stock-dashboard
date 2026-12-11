"""空白行缺陷（同根）：UI2 所有把動態字樣塞進 HTML 的建構函式／出口。AI2 裁示（#1691）：`field_row_html` 之外的同型函式一併修，
共用正規化抽成單一 helper（`components.html.collapse_blank_lines`／`blank_line_safe`）。

四層守衛：①結構（html.py 每個公開 `*_html` 皆已套 `blank_line_safe`；views 每個 `unsafe_allow_html` 出口皆經 `collapse_blank_lines`）；
②紅燈證據（把 `escape` 換成「會夾帶空白行」的版本，對真實 VM 逐函式呼叫：未套 helper 的原式〔`__wrapped__`〕**必有**空白行，套了的**必無**）；
③負控（一般輸入下，套與未套逐位元相同）；④出口（`_page._md`、data 診斷槽）。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import inspect
import re
from pathlib import Path

import pytest

from shared.ui2_contract.models import FieldVM
from shared.ui2_contract.pages import P4_HOLD, P4_MARKET, P4_TARGET, PAGE_IDS
from shared.ui2_contract.tones import ChipTone
from src.services.ui2.real_canonical import get_real_page_vm
from src.ui2.components import html as H
from src.ui2.views import _page, data as DV
from tests.test_ui2_p1_human_text import _snapshots

ROOT = Path(__file__).resolve().parents[1]
_BLANK = re.compile(r"\n[ \t]*\n|\r[ \t]*\r(?!\n)|\r\n[ \t]*\r\n|\n[ \t]*\r\n|\r\n[ \t]*\n")
POISON = "\n\n  \r\n\r\nX\r\rY"


def _public_html_funcs():
    return {n: f for n, f in inspect.getmembers(H, inspect.isfunction)
            if f.__module__ == H.__name__ and n.endswith("_html") and not n.startswith("_")}


# ── ① 結構 ───────────────────────────────────────────────────────────────────────────────────
def test_every_public_html_builder_is_blank_line_safe():
    missing = [n for n, f in _public_html_funcs().items() if not getattr(f, "blank_line_safe_marker", False)]
    assert missing == []
    assert len(_public_html_funcs()) >= 35                                  # 牙：函式清單沒有被意外清空


def test_every_unsafe_html_exit_in_views_goes_through_the_helper():
    bad = []
    for f in sorted((ROOT / "src/ui2/views").glob("*.py")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "unsafe_allow_html=True" in line and "collapse_blank_lines" not in line:
                bad.append(f"{f.name}:{i}")
    assert bad == []


def test_shell_unsafe_html_exits_are_static_or_blank_line_safe_builders():
    """G1 #1691 SHOULD：shell/app.py 的 unsafe_allow_html 出口只准①純常數（CSS）②已套 blank_line_safe 的公開 `*_html(` 建構函式③collapse_blank_lines。"""
    f = ROOT / "src/ui2/shell/app.py"
    bad, seen = [], 0
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if "unsafe_allow_html=True" not in line:
            continue
        seen += 1
        ok = ("collapse_blank_lines" in line or re.search(r"\b[a-z_]+_html\(", line) is not None
              or "CSS" in line or "STYLE" in line)
        if not ok:
            bad.append(f"app.py:{i}")
    assert bad == []
    assert seen >= 5                                                       # 牙：出口清單沒有被意外清空
    # 被呼叫的 *_html 必須真的是 html.py 的公開、已套 helper 者
    called = set(re.findall(r"\b([a-z_]+_html)\(", f.read_text(encoding="utf-8")))
    unsafe = [n for n in called if n in _public_html_funcs() and not getattr(_public_html_funcs()[n], "blank_line_safe_marker", False)]
    assert unsafe == []


def test_views_do_not_use_private_html_helpers_directly():
    """G1 #1691 NIT：views 不得 `H._xxx(...)`／`from ...components.html import _xxx`，避免繞過 blank_line_safe。"""
    bad = []
    for f in sorted((ROOT / "src/ui2/views").glob("*.py")):
        txt = f.read_text(encoding="utf-8")
        for i, line in enumerate(txt.splitlines(), 1):
            if re.search(r"\bH\._\w+", line) or re.search(r"components\.html\s+import\b[^\n]*\b_\w+", line):
                bad.append(f"{f.name}:{i}")
    assert bad == []
    # 負控：規則本身能抓到違規樣本
    assert re.search(r"\bH\._\w+", "x = H._private_html(a)")


# ── ② 紅燈證據＋③ 負控：以「夾帶空白行的 escape」驅動真實 VM ───────────────────────────────
def _calls():
    """(函式名, 零參數 callable) 清單：真實 VM（五頁×全部 snapshot 情境）＋少量手造輸入。"""
    out = []
    for sname, snap in _snapshots().items():
        for page in PAGE_IDS:
            vm = get_real_page_vm(page, snap)
            ctx, fs = vm.context, vm.context.first_screen
            fields = [fs.current_state, fs.action_needed, fs.next_step, *fs.context_rows, *(c.field for c in ctx.cards),
                      *(f for s in ctx.sections for f in s.fields)]
            tag = f"{sname}/{page}"
            out += [("page_title_html", lambda vm=vm: H.page_title_html(vm.page_id, vm.scenario_id, vm.title), tag),
                    ("first_screen_html", lambda fs=fs: H.first_screen_html(fs), tag),
                    ("first_screen_html", lambda fs=fs: H.first_screen_html(fs, cta_first=True), tag),
                    ("hold_status_html", lambda fs=fs: H.hold_status_html(fs), tag),
                    ("hold_first_screen_html", lambda fs=fs: H.hold_first_screen_html(fs), tag),
                    ("hold_l1_html", lambda fs=fs: H.hold_l1_html("<h1>t</h1>", fs), tag),
                    ("hold_l1_v2_html", lambda fs=fs, d=ctx.delta: H.hold_l1_v2_html("<h1>t</h1>", fs, d), tag),
                    ("cta_html", lambda fs=fs: H.cta_html(fs.cta), tag),
                    ("delta_below_html", lambda d=ctx.delta: H.delta_below_html(d), tag),
                    ("ctxline_html", lambda fs=fs: H.ctxline_html(tuple(fs.context_rows)), tag),
                    ("snapshot_html", lambda fs=fs: H.snapshot_html(tuple(fs.context_rows)), tag)]
            if page == P4_HOLD:
                out += [("hold_body_html", lambda: H.hold_body_html("<div>ob</div>", None), tag)]
                out += [("hold_body_html", lambda c=c: H.hold_body_html("", c.field), tag) for c in ctx.cards[:1]]
                out += [("hold_table_html", lambda c=c: H.hold_table_html(c.field), tag) for c in ctx.cards[:1]]
                out += [("hold_action_row_html", lambda f=fs.action_needed: H.hold_action_row_html(f), tag)]
            if page == P4_MARKET:
                out += [("market_l1_html", lambda fs=fs: H.market_l1_html(fs, None), tag)]
                tw = next((c for c in ctx.cards if c.card_id == "twii"), None)
                out += [("primary_slot_html", lambda tw=tw: H.primary_slot_html(tw), tag)]
            if page == P4_TARGET and ctx.target is not None:
                t = ctx.target
                out += [("target_first_screen_html", lambda fs=fs, t=t: H.target_first_screen_html(fs, t.lookup.summary), tag),
                        ("search_html", lambda t=t: H.search_html(t.search), tag),
                        ("lookup_result_html", lambda t=t: H.lookup_result_html(t.lookup), tag)]
                out += [("lookup_idle_html", lambda t=t: H.lookup_idle_html(t.lookup), tag)] if hasattr(t.lookup, "queried") else []
            for c in ctx.cards:
                out.append(("metric_card_html", lambda c=c: H.metric_card_html(c), tag))
            for f in fields:
                out += [("field_row_html", lambda f=f: H.field_row_html(f), tag),
                        ("empty_state_html", lambda f=f: H.empty_state_html(f), tag),
                        ("status_chip_html", lambda f=f: H.status_chip_html(f), tag),
                        ("neutral_status_chip_html", lambda f=f: H.neutral_status_chip_html(f), tag),
                        ("conclusion_row_html", lambda f=f: H.conclusion_row_html(f), tag),
                        ("main_risk_html", lambda f=f: H.main_risk_html(f), tag),
                        ("freshness_html", lambda f=f: H.freshness_html(f.freshness), tag),
                        ("qa_row_html", lambda f=f: H.qa_row_html("問題？", f), tag)]
    out += [("chip_html", lambda: H.chip_html("txt", ChipTone.NEUTRAL_INFO), "const"),
            ("neutral_chip_html", lambda: H.neutral_chip_html("txt"), "const"),
            ("banner_html", lambda: H.banner_html("主標示", "補充說明"), "const"),
            ("degraded_notice_html", lambda: H.degraded_notice_html("降級"), "const"),
            ("real_mobile_note_html", lambda: H.real_mobile_note_html("手機註"), "const"),
            ("top_status_row_html", lambda: H.top_status_row_html("橫幅", "註"), "const")]
    return out


def _run(fn):
    try:
        return fn()
    except (TypeError, AttributeError, ValueError, KeyError, IndexError):
        return None                                           # 該情境該函式不適用（如該頁無此欄位）；統計「實際覆蓋」另有牙


def _unwrapped(name):
    return inspect.unwrap(getattr(H, name))


def test_red_evidence_unwrapped_originals_break_and_wrapped_never_do(monkeypatch):
    real = H.escape
    covered, defective = set(), set()
    for name, fn, tag in _calls():
        with monkeypatch.context() as m:
            m.setattr(H, "escape", lambda s, *a, **k: real(s, *a, **k) + POISON)     # 動態字樣一律夾帶空白行
            wrapped = _run(fn)
            if wrapped is None:
                continue
            covered.add(name)
            assert _BLANK.search(wrapped) is None, (name, tag)                          # 套 helper 後：必無空白行
            m.setattr(H, name, _unwrapped(name))                                        # 同一呼叫改走「修前原式」
            raw = _run(fn)
        if raw is not None and _BLANK.search(raw):
            defective.add(name)
    assert len(covered) >= 28, sorted(covered)                                          # 牙：實際覆蓋的函式數
    # 紅燈證據：凡「直接把動態文字 escape 進 HTML」的函式，修前原式在夾帶空白行下必壞（純組合者由子函式負責，仍整體套 helper）
    assert len(defective) >= 15, sorted(defective)
    assert {"field_row_html", "metric_card_html", "empty_state_html", "conclusion_row_html", "banner_html"} <= defective


def test_negative_control_ordinary_inputs_are_byte_identical_to_unwrapped(monkeypatch):
    n = 0
    for name, fn, tag in _calls():
        wrapped = _run(fn)
        if wrapped is None:
            continue
        with monkeypatch.context() as m:                         # 離開 with 自動還原，不外洩到其他測試
            m.setattr(H, name, _unwrapped(name))
            raw = _run(fn)
        n += 1
        assert wrapped == raw, (name, tag)                      # 一般輸入（無空白行）：套 helper 前後逐位元相同
    assert n > 500


def test_real_vms_do_not_already_contain_blank_lines_so_the_fix_is_inert_today():
    """現況（無毒化）下所有函式輸出皆無空白行：修法對現有畫面零影響（逐位元）。"""
    for name, fn, tag in _calls():
        out = _run(fn)
        assert out is None or _BLANK.search(out) is None, (name, tag)


# ── ④ 出口 ───────────────────────────────────────────────────────────────────────────────────
def test_page_md_exit_collapses_blank_lines(monkeypatch):
    seen = []
    monkeypatch.setattr(_page.st, "markdown", lambda h, **k: seen.append(h))
    _page._md("<div>A\n\nB\r\n\r\nC\r\rD\n  \nE</div>")
    assert seen == ["<div>A\nB\nC\nD\nE</div>"]
    seen.clear()
    _page._md("<div>A\nB</div>")
    assert seen == ["<div>A\nB</div>"]                                                      # 無空白行：原樣


def test_data_diag_slots_exit_collapses_blank_lines(monkeypatch):
    seen = []

    class Slot:
        def markdown(self, h, **k): seen.append(h)

    slots = [Slot(), Slot()]
    monkeypatch.setattr(DV.st, "empty", lambda: slots.pop(0))
    monkeypatch.setattr(DV.st, "button", lambda *a, **k: False)
    monkeypatch.setattr(DV, "_block_html", lambda rep, **k: "<div>A\n\nB</div>")
    monkeypatch.setattr(DV, "_reasons", lambda rep: "<div>C\n\nD</div>")
    DV.render_diag(None)
    assert seen == ["<div>A\nB</div>", "<div>C\nD</div>"]
