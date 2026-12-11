"""R7-U1（客戶裁示 X；#1199）：外觀偏好／通知偏好集中於 🗂「資料與設定」，👤 的同名兩欄只在畫面層隱藏。

守衛重點（**同源一致性以穩定欄位識別鍵／狀態／內容驗證，不靠 label 字串相等**）：
① 🗂 `settings` 與 👤 canonical `settings` 的 `display`／`notify` **同 key、同 capability、同狀態**；Strategy 只在 👤。
② 隱藏清單（label 為鍵）必須**逐一命中 👤 VM 恰好一欄**，且命中的就是 canonical 中 `notify`／`display` 兩個 key（👤 欄改名、拼錯鍵→紅，不會靜默變成兩頁都顯示）。
③ 單一顯示：👤 畫面 Strategy×1／Notifications×0／Display preference×0；🗂 外觀偏好×1／通知偏好×1；不重複、不消失。
④ 外觀偏好說明句只描述實際存在的控制（暗色＝桌機手機皆可；導覽收合＝僅桌機）；🗂 的外觀偏好不得再顯示「尚未開放／尚未提供」。
⑤ 👤／🗂 的 VM 在畫面層隱藏後**逐位不變**（隱藏只影響「畫不畫」）；非 👤／🗂 的頁不受影響。
"""
from __future__ import annotations

import dataclasses
import re

import pytest

from shared.ui2_contract.models import CapabilityState, FieldState
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET
from src.services.ui2 import data_page as DP
from src.services.ui2.real_canonical import real_canonical
from src.services.ui2.real_canonical import get_real_page_vm
from src.ui2.views import _page as PG
from src.ui2.views import data as DATA_VIEW
from src.ui2.views import me as ME_VIEW
from tests.fixtures.ui2_settings_block import assert_settings_block_exact
from tests.test_ui2_data_freshness_overview import ALL_SNAPS

_SNAPS = dict(list(ALL_SNAPS.items())[:12])          # 涵蓋 OK／stale／failed／unavailable 的代表組合（全量見 w3p1／real_feed）
KEYS = (DP.SETTINGS_KEY_NOTIFY, DP.SETTINGS_KEY_DISPLAY)


def _me_settings_canonical(snap):
    c = real_canonical(P4_ME, snap)
    return next(s for s in c["sections"] if s["key"] == "settings")


def _data_settings_canonical(snap):
    c = real_canonical(P4_DATA, snap)
    return next(s for s in c["sections"] if s["key"] == DP.SETTINGS_SECTION_KEY)


def _render_html(vm, **kw) -> str:
    out: list[str] = []
    orig = PG._md
    PG._md = out.append                                  # type: ignore[assignment]
    try:
        PG.render_sections(vm, **kw)
    finally:
        PG._md = orig                                    # type: ignore[assignment]
    return "".join(out)


# ① 同源（穩定 key／狀態）
@pytest.mark.parametrize("name", sorted(_SNAPS))
def test_data_and_me_share_the_same_field_keys_and_state(name):
    snap = _SNAPS[name]
    me, data = _me_settings_canonical(snap), _data_settings_canonical(snap)
    me_by_key = {f["key"]: f for f in me["fields"]}
    data_by_key = {f["key"]: f for f in data["fields"]}
    assert set(KEYS) <= set(me_by_key) and set(data_by_key) == set(KEYS)
    for k in KEYS:
        assert me_by_key[k]["state"] == data_by_key[k]["state"] == "not_provided", k      # 同為 capability marker
        assert me_by_key[k]["value"] is None and data_by_key[k]["value"] is None, k        # 兩邊都不帶值（No-Fake）
    assert "strategy" in me_by_key and "strategy" not in data_by_key                       # Strategy 只在 👤


def test_vm_is_not_changed_by_the_hiding_and_other_pages_have_no_settings_block():
    snap = next(iter(_SNAPS.values()))
    me = get_real_page_vm(P4_ME, snap)
    assert [f.label for f in next(s for s in me.context.sections if s.section_id == "settings").fields] == \
        ["Strategy", "Notifications", "Display preference"]                                 # 👤 VM 原樣（隱藏只在畫面層）
    for p in (P4_MARKET, P4_TARGET, P4_HOLD):
        assert not [s for s in get_real_page_vm(p, snap).context.sections if s.section_id == DP.SETTINGS_SECTION_KEY], p
    data = get_real_page_vm(P4_DATA, snap)
    assert_settings_block_exact(next(s for s in data.context.sections if s.section_id == DP.SETTINGS_SECTION_KEY))


# ② 隱藏鍵存在性（錯誤識別鍵／改名）
def _hide_problems(vm, hide, canonical_labels) -> list[str]:
    """隱藏清單的檢查器（可被負向測試注入壞鍵）：每個鍵須命中該 VM 恰好一欄，且集合＝canonical 中 notify／display 的 label。"""
    bad = []
    for sec_id, label in hide:
        hits = [f for s in vm.context.sections if s.section_id == sec_id for f in s.fields if f.label == label]
        if len(hits) != 1:
            bad.append(f"{(sec_id, label)} 命中 {len(hits)} 欄")
    if {lb for _, lb in hide} != set(canonical_labels):
        bad.append("隱藏清單 ≠ 👤 canonical 的 notify／display 欄")
    return bad


@pytest.mark.parametrize("name", sorted(_SNAPS))
def test_me_hidden_keys_hit_exactly_one_field_each_and_equal_the_canonical_notify_display_labels(name):
    snap = _SNAPS[name]
    vm = get_real_page_vm(P4_ME, snap)
    canon = {f["key"]: f["label"] for f in _me_settings_canonical(snap)["fields"]}
    assert _hide_problems(vm, ME_VIEW.ME_HIDDEN_FIELDS, [canon[k] for k in KEYS]) == []


def test_hidden_keys_checker_has_teeth_typo_rename_extra_and_missing_all_turn_red():
    snap = next(iter(_SNAPS.values()))
    vm = get_real_page_vm(P4_ME, snap)
    canon = [f["label"] for f in _me_settings_canonical(snap)["fields"] if f["key"] in KEYS]
    good = set(ME_VIEW.ME_HIDDEN_FIELDS)
    assert _hide_problems(vm, good, canon) == []
    assert _hide_problems(vm, {("settings", "Notification"), ("settings", "Display preference")}, canon)      # 拼錯鍵
    assert _hide_problems(vm, {("setting", "Notifications"), ("settings", "Display preference")}, canon)      # 錯誤 section
    assert _hide_problems(vm, good | {("settings", "Strategy")}, canon)                                      # 多隱藏 Strategy（能力消失）
    assert _hide_problems(vm, {("settings", "Notifications")}, canon)                                        # 少隱藏一欄（重複顯示）
    renamed = dataclasses.replace(vm, context=dataclasses.replace(vm.context, sections=tuple(
        dataclasses.replace(s, fields=tuple(dataclasses.replace(f, label="通知") if f.label == "Notifications" else f for f in s.fields))
        if s.section_id == "settings" else s for s in vm.context.sections)))
    assert _hide_problems(renamed, good, canon)                                                              # 👤 欄改名→不會靜默兩頁都顯示


# ③ 單一顯示（畫面層）
def _count(html: str, needle: str) -> int:
    return len(re.findall(re.escape(needle), html))


@pytest.mark.parametrize("name", sorted(_SNAPS))
def test_single_display_on_each_page(name):
    snap = _SNAPS[name]
    me_html = _render_html(get_real_page_vm(P4_ME, snap), skip={PG.BOTTOM_SLOT_SECTION_ID}, hide_fields=ME_VIEW.ME_HIDDEN_FIELDS)
    assert (_count(me_html, "Strategy"), _count(me_html, "Notifications"), _count(me_html, "Display preference")) == (1, 0, 0)
    assert _count(me_html, DP.SETTINGS_LABEL_DISPLAY) == _count(me_html, DP.SETTINGS_LABEL_NOTIFY) == 0
    data_html = _render_html(get_real_page_vm(P4_DATA, snap), field_notes=DATA_VIEW.DATA_FIELD_NOTES)
    assert _count(data_html, DP.SETTINGS_LABEL_DISPLAY) == 1 and _count(data_html, DP.SETTINGS_LABEL_NOTIFY) == 1
    assert _count(data_html, "Strategy") == _count(data_html, "Notifications") == _count(data_html, "Display preference") == 0


def test_without_the_hide_list_the_me_page_would_show_both_pages_duplicates_negative_control():
    snap = next(iter(_SNAPS.values()))
    html = _render_html(get_real_page_vm(P4_ME, snap), skip={PG.BOTTOM_SLOT_SECTION_ID})
    assert _count(html, "Notifications") == _count(html, "Display preference") == 1       # 沒隱藏＝舊行為（證明隱藏確實生效）


# ④ 說明句只描述實際存在的控制
def test_display_note_describes_only_real_controls_and_the_desktop_only_one_is_marked():
    snap = next(iter(_SNAPS.values()))
    html = _render_html(get_real_page_vm(P4_DATA, snap), field_notes=DATA_VIEW.DATA_FIELD_NOTES)
    row = re.search(r'<div class="ui2-row" data-axis="static_note".*?</div></div>', html, re.S).group(0)
    assert DP.SETTINGS_DISPLAY_TEXT in row and "暗色" in row and "僅桌機" in row
    assert "尚未開放" not in row and "尚未提供" not in row                                  # 🗂 外觀偏好不再是錯誤的「尚未開放」
    assert row.count("導覽收合") == 1 and "手機" in row.split("導覽收合")[0]                 # 手機只提暗色；導覽收合標明僅桌機
    # 通知偏好仍是真實的「尚未開放」（沒有通知控制可操作），且只出現一次
    assert _count(html, DP.SETTINGS_NOTIFY_REASON) == 1


def test_static_note_row_escapes_and_is_not_applied_to_other_fields():
    assert "<b>" not in PG.static_note_row_html("x", "<b>y</b>") and "&lt;b&gt;" in PG.static_note_row_html("x", "<b>y</b>")
    snap = next(iter(_SNAPS.values()))
    vm = get_real_page_vm(P4_DATA, snap)
    plain = _render_html(vm)                                       # 不給 field_notes＝舊行為（外觀偏好為 VM 的 NOT_PROVIDED 列）
    assert "static_note" not in plain and _count(plain, DP.SETTINGS_LABEL_DISPLAY) == 1
    wrong = _render_html(vm, field_notes={("settings", "外觀偏好x"): "z"})
    assert "static_note" not in wrong                              # 鍵不命中＝不替換（沒有靜默吞欄）


# ⑤ AppTest：真殼（首頁）不因本批出錯；各頁的真瀏覽器實測見 tests/test_ui2_drawer_browser.py（R7-U1 區）
def test_real_shell_renders_without_exception():
    import pathlib

    from streamlit.testing.v1 import AppTest
    root = pathlib.Path(__file__).resolve().parents[1]
    assert not AppTest.from_file(str(root / "app_ui2.py"), default_timeout=60).run().exception


# ⑥ 守衛基準剔除器本身的牙齒（四組具名守衛都經 `strip_settings_block`；它必須在區塊缺／重複／換位／內容被改時轉紅）
def _data_vm():
    return get_real_page_vm(P4_DATA, next(iter(_SNAPS.values())))


def _with_sections(vm, secs):
    return dataclasses.replace(vm, context=dataclasses.replace(vm.context, sections=tuple(secs)))


def test_strip_settings_block_is_green_on_the_real_page_and_returns_the_old_base_shape():
    from tests.fixtures.ui2_settings_block import strip_settings_block
    vm = _data_vm()
    out = strip_settings_block(vm)
    assert [s.section_id for s in out.context.sections] == ["data_overview", DP.ITEMS_SECTION_KEY]


def test_strip_settings_block_turns_red_on_missing_duplicate_moved_and_tampered_block():
    from tests.fixtures.ui2_settings_block import strip_settings_block
    vm = _data_vm()
    secs = list(vm.context.sections)
    blk = next(s for s in secs if s.section_id == DP.SETTINGS_SECTION_KEY)
    cases = {
        "缺少": [s for s in secs if s is not blk],
        "重複": [*secs, blk],
        "換位（排到最後）": [*[s for s in secs if s is not blk], blk],
        "改標題": [dataclasses.replace(s, title="x") if s is blk else s for s in secs],
        "改欄 label": [dataclasses.replace(s, fields=(dataclasses.replace(s.fields[0], label="外觀"), *s.fields[1:])) if s is blk else s for s in secs],
        "偷帶資料值": [dataclasses.replace(s, fields=(dataclasses.replace(s.fields[0], capability=CapabilityState.PROVIDED, state=FieldState.OK, value_text="暗色", status_text=None), *s.fields[1:])) if s is blk else s for s in secs],
        "改原因句": [dataclasses.replace(s, fields=(s.fields[0], dataclasses.replace(s.fields[1], detail="已開放"))) if s is blk else s for s in secs],
    }
    for name, new in cases.items():
        caught = False
        try:
            strip_settings_block(_with_sections(vm, new))
        except (AssertionError, ValueError):
            caught = True
        assert caught, f"剔除器未攔下：{name}"


def test_guard_bases_are_unchanged_values_only_the_added_block_is_stripped():
    """期望值一字不改：被 strip 的只有 `settings` 區塊；其餘區塊逐值不動（把任一其餘區塊改一個字就會讓 base 雜湊不等）。"""
    from tests.fixtures.ui2_settings_block import strip_settings_block
    vm = _data_vm()
    out = strip_settings_block(vm)
    others = [s for s in vm.context.sections if s.section_id != DP.SETTINGS_SECTION_KEY]
    assert list(out.context.sections) == others and out.title == vm.title and out.context.first_screen == vm.context.first_screen


# ── unit 層接線／欄名守衛（D1 SHOULD-1；不依賴瀏覽器 lane：M4／M5／M7 以前只有瀏覽器會紅）──────────────
_LITERAL_DISPLAY = "外觀偏好"      # 客戶 9 點第 4 點逐字；刻意寫死字面，不引用常數（引用常數＝同義反覆，改名不會紅）
_LITERAL_NOTIFY = "通知偏好"


def _record_render_call(view, vm, monkeypatch, **render_kw) -> dict:
    """以記錄器取代 view 模組的 `render_sections`，回傳 `render(vm)` 實際傳給它的 kwargs（其餘畫面函式改為空操作）。"""
    seen: dict = {}

    def _rec(vm_, **kw):
        seen.update(kw)

    for name in ("render_title", "render_cards", "render_diag", "render_holdings_controls", "render_page_bottom_slot", "_md"):
        if hasattr(view, name):
            monkeypatch.setattr(view, name, lambda *a, **k: None)
    if hasattr(view, "render_diag"):     # O1 NIT（#1672／#1691）：render_diag 現回 DiagReport；旗標一開 render() 會讀它 → 假件須回真型別
        from shared.ui2_contract import diag as _D
        _rep = _D.DiagReport(*(_D.ProbeResult(_D.DiagStatus.NOT_CHECKED, _D.DiagReason.NONE),) * 5)
        monkeypatch.setattr(view, "render_diag", lambda *a, **k: _rep)
    monkeypatch.setattr(view, "render_sections", _rec)
    view.render(vm, **render_kw)
    return seen


def test_unit_data_view_passes_field_notes_and_they_produce_exactly_one_display_note_M4(monkeypatch):
    vm = get_real_page_vm(P4_DATA, next(iter(_SNAPS.values())))
    kw = _record_render_call(DATA_VIEW, vm, monkeypatch)
    assert kw.get("field_notes"), "data.py 必須把 field_notes 傳給 render_sections（M4）"
    html = _render_html(vm, **kw)
    assert html.count(DP.SETTINGS_DISPLAY_TEXT) == 1 and html.count(_LITERAL_DISPLAY) == 1


def test_unit_me_view_passes_hide_fields_and_they_hide_both_duplicates_but_keep_strategy_M7(monkeypatch):
    vm = get_real_page_vm(P4_ME, next(iter(_SNAPS.values())))
    kw = _record_render_call(ME_VIEW, vm, monkeypatch)
    assert kw.get("hide_fields"), "me.py 必須把 hide_fields 傳給 render_sections（M7）"
    html = _render_html(vm, **{k: v for k, v in kw.items() if k in ("hide_fields", "field_notes")})
    assert "Notifications" not in html and "Display preference" not in html
    assert "Strategy" in html


def test_unit_notify_and_display_labels_are_the_customer_approved_literals_on_the_data_page_M5():
    vm = get_real_page_vm(P4_DATA, next(iter(_SNAPS.values())))
    sec = next(s for s in vm.context.sections if s.section_id == DP.SETTINGS_SECTION_KEY)
    assert [f.label for f in sec.fields] == [_LITERAL_DISPLAY, _LITERAL_NOTIFY]
    assert (DP.SETTINGS_LABEL_DISPLAY, DP.SETTINGS_LABEL_NOTIFY) == (_LITERAL_DISPLAY, _LITERAL_NOTIFY)
    html = _render_html(vm, field_notes=DATA_VIEW.DATA_FIELD_NOTES)
    assert html.count(_LITERAL_NOTIFY) == 1 and html.count(_LITERAL_DISPLAY) == 1


def test_unit_wiring_guards_have_teeth_when_the_kwarg_is_dropped(monkeypatch):
    """負控：模擬「接線被拿掉」（render_sections 收不到 kwargs）時，以上守衛所用的斷言確實會判紅。"""
    vm = get_real_page_vm(P4_ME, next(iter(_SNAPS.values())))
    html_without = _render_html(vm)                       # 沒有 hide_fields
    assert "Notifications" in html_without or "Display preference" in html_without
    dvm = get_real_page_vm(P4_DATA, next(iter(_SNAPS.values())))
    assert _render_html(dvm).count(DP.SETTINGS_DISPLAY_TEXT) == 0      # 沒有 field_notes


def test_unit_settings_section_title_is_the_customer_approved_literal_general_settings():
    """客戶已核准（#1199 c7498997731）的區塊標題「一般設定」逐字釘住：寫死字面，不引用常數（引用常數＝改名不會紅）。"""
    assert DP.SETTINGS_SECTION_TITLE == "一般設定"
    vm = get_real_page_vm(P4_DATA, next(iter(_SNAPS.values())))
    sec = next(s for s in vm.context.sections if s.section_id == DP.SETTINGS_SECTION_KEY)
    assert sec.title == "一般設定"
    html = _render_html(vm, field_notes=DATA_VIEW.DATA_FIELD_NOTES)
    assert html.count("一般設定") == 1
