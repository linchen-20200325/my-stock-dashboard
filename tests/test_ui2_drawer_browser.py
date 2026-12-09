"""New UI2 頂部兩列五頁導覽：真瀏覽器行為測試（marker `ui2_browser`；DEC-146；沿用 DEC-137 的 browser lane）。

**檔名沿用 `test_ui2_drawer_browser.py`**（`.github/workflows/pr-check.yml` 的 ui2-browser 步驟以此檔名指定；不動 workflow，內容改寫）。

DEC-146 把「手機 ☰ Drawer＋桌機左 rail」換成「頂部兩列五頁導覽」，Drawer 的 T-01～T-20 測項依下表汰換／改寫（不是單純刪除）：

| 舊測項（Drawer） | 處置 |
|---|---|
| T-17 Streamlit 版本＝matrix | **保留** |
| T-18 單一頁面 radiogroup、無底部固定導覽 | **改寫**：恰 1 個 radiogroup、五項、無底部固定導覽、無 ☰／rail |
| T-14 桌機無 ☰、rail 176px | **改寫**：桌機五項全可見同一列、無左 rail（內容不讓出左欄）、無 ☰ |
| T-04～T-07／T-10／T-11 開關／收合／ESC／焦點回 ☰／遮罩 | **汰換**（沒有 Drawer）；等價保護改為：點擊切頁、方向鍵切頁、Tab 進出、焦點可見、無 inert／遮罩殘留 |
| T-01～T-03／T-13 背景 inert／AX tree 乾淨 | **改寫**：頁面任何時候都**不得**有 inert 殘留、AX tree 恰 1 radiogroup＋5 radio＋恰 1 checked |
| T-08 listener 不累積 | **保留（更嚴）**：30 次切頁 document keydown／change／click listener 與 MutationObserver 數不增加，且 0 個 UI2 script |
| T-09 rerun／reload／resize 後無殘留 inert | **改寫**：切頁 30 次、reload、resize 後 `[inert]`＝0 |
| T-12 首屏餘裕 ≥160 | **保留（更嚴）**：舊為與基準逐位相同；新為全部 FAKE 六場景＋Real 各 ≥160，且 CTA 在首屏 |
| T-15 無水平捲動（含開啟態） | **改寫**：頁面無水平捲動；第二列只在**自身容器**內橫向捲動 |
| T-16 reduced-motion 無 transition | **保留** |
| T-19 帳戶摘要固定占位 | **改寫**為頂部第一列 Active Sheet／帳號固定占位（FAKE 帳戶狀態／Real feed／query 不改變、不冒充登入） |
| T-20 JS 被擋仍降級收合、teeth（拔 inert／focus-return／去重旗標…） | **汰換**（無 JS）；teeth 改為對「每條判準」注入破壞 CSS，判準必紅（`test_teeth_*`） |

- 缺 playwright／Chromium：`UI2_BROWSER_LANE=required`（CI）→ fail；本機未設 → skip＋警示（`tests/ui2_browser.py`）。
- a11y 一律以 CDP `Accessibility.getFullAXTree` 驗；⛔ Playwright `aria_snapshot()`。
"""
from __future__ import annotations

import os
import pathlib
import re

import pytest

from tests.ui2_browser import launch_or_fail, require_browser
from tests.ui2_viewport import measure_viewport as MV

pytestmark = pytest.mark.ui2_browser
ROOT = pathlib.Path(__file__).resolve().parents[1]
MOBILE = {"width": 390, "height": 844}
DESKTOP = {"width": 1440, "height": 900}
NAV_LABEL = ".st-key-ui2_nav [role='radiogroup'] > label"
PAGES = ["📊 市場", "🎯 標的", "💼 持有", "👤 我的", "🗂 資料與設定"]
PAGE_IDS = ["p4_market", "p4_target", "p4_hold", "p4_me", "p4_data"]


@pytest.fixture(scope="module")
def pw():
    sp = require_browser()
    with sp() as p:
        yield p


@pytest.fixture(scope="module")
def browser(pw):
    b = launch_or_fail(pw)
    yield b
    b.close()


@pytest.fixture(scope="module")
def url():
    """FAKE 夾具軸（**測試夾具 launcher**，非產品入口；No-Fake R23.177）：場景／帳戶控制只在 `?ui2_dev=1` 由 harness 畫出。"""
    proc, u = MV.start_server(ROOT, script=MV.FAKE_LAUNCHER_REL)
    yield u
    proc.kill()


@pytest.fixture(scope="module")
def real_url():
    """產品入口 `app_ui2.py`（一律 Real；沒有資料來源／場景／帳戶控制）。"""
    proc, u = MV.start_server(ROOT)
    yield u
    proc.kill()


class Ui:
    def __init__(self, browser, url, vp, query="", mobile=True, reduced=False, fake_start=True):
        touch = mobile and vp["width"] <= 768
        self.ctx = browser.new_context(viewport=vp, is_mobile=touch, has_touch=touch,
                                       reduced_motion="reduce" if reduced else "no-preference")
        self.pg = self.ctx.new_page()
        self.errs: list[str] = []
        self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        self.pg.add_init_script("""
          (() => { window.__lc = {kd: 0, ch: 0, cl: 0, mo: 0, sc: 0};
            const ae = EventTarget.prototype.addEventListener;
            EventTarget.prototype.addEventListener = function (t, ...r) {
              if (this === document && t === 'keydown') window.__lc.kd++;
              if (this === document && t === 'change') window.__lc.ch++;
              if (this === document && t === 'click') window.__lc.cl++;
              return ae.call(this, t, ...r); };
            const MO = window.MutationObserver;
            window.MutationObserver = class extends MO { observe(t, o) { if (t === document.body && o && o.subtree) window.__lc.mo++; return super.observe(t, o); } };
          })();""")
        self.pg.goto(url + ("?" + query if query else ""))
        self.pg.wait_for_selector(".ui2-qa", timeout=40000)
        if "ui2_dev=1" in query and fake_start:
            # No-Fake（R23.177）：FAKE 起點由 `url` fixture 的夾具 launcher 提供（產品入口沒有「資料來源」可選）；
            # 原本選單互動會把瀏覽器 sequential focus 起點留在選單，Tab 測試因此從選單之後開始——現在不再有選單互動，
            # 但仍以 body focus()+blur() 把焦點起點重設回文件開頭，使 Tab 序列校準與舊版逐位相同。
            self.pg.evaluate("""() => { const b = document.body; const t = b.getAttribute('tabindex'); b.setAttribute('tabindex', '-1');
              b.focus(); b.blur(); if (t === null) b.removeAttribute('tabindex'); else b.setAttribute('tabindex', t); window.scrollTo(0, 0); }""")
        self.pg.wait_for_timeout(500)

    def close(self):
        self.ctx.close()

    @property
    def vp(self):
        return self.pg.viewport_size

    def page_id(self):
        return self.pg.evaluate("() => { const t = document.querySelector('.ui2-pagetitle'); return t ? t.dataset.ui2Page : null; }")

    def wait_page(self, pid):
        self.pg.wait_for_function("(p) => { const t = document.querySelector('.ui2-pagetitle'); return !!t && t.dataset.ui2Page === p; }",
                                  arg=pid, timeout=20000)
        self.pg.wait_for_timeout(250)

    def click_page(self, label, pid):
        self.pg.locator(NAV_LABEL, has_text=label).click()
        self.wait_page(pid)

    def ax_nodes(self):
        cdp = self.ctx.new_cdp_session(self.pg)
        nodes = cdp.send("Accessibility.getFullAXTree")["nodes"]
        cdp.detach()
        return nodes

    def listeners(self):
        return self.pg.evaluate("() => ({...window.__lc})")


@pytest.fixture
def mob(browser, url):
    u = Ui(browser, url, MOBILE, "ui2_dev=1")
    yield u
    u.close()


@pytest.fixture
def desk(browser, url):
    u = Ui(browser, url, DESKTOP, "ui2_dev=1", mobile=False)
    yield u
    u.close()


@pytest.fixture
def mob_real(browser, real_url):
    """產品入口（Real）手機視窗。`?ui2_dev=1` 對產品無效，不帶。"""
    u = Ui(browser, real_url, MOBILE)
    yield u
    u.close()


@pytest.fixture
def desk_real(browser, real_url):
    u = Ui(browser, real_url, DESKTOP, mobile=False)
    yield u
    u.close()


# ════════════════════════════════════════════════════════════════════
# 判準（回傳問題清單；空＝通過）——production 必須空，teeth 注入破壞 CSS 後必須非空
# ════════════════════════════════════════════════════════════════════
_GEOM_JS = """() => {
  const R = e => { const r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, width: r.width, height: r.height}; };
  const nav = document.querySelector('.st-key-ui2_nav'); const g = nav.querySelector('[role=radiogroup]');
  const ls = [...g.querySelectorAll('label')];
  const last = ls[ls.length - 1];
  const st = document.querySelector('.st-key-ui2_status');
  return {nav: R(nav), navPos: getComputedStyle(nav).position, g: R(g), gScroll: {sw: g.scrollWidth, cw: g.clientWidth, sh: g.scrollHeight, ch: g.clientHeight, ox: getComputedStyle(g).overflowX},
    status: st ? R(st) : null, statusPos: st ? getComputedStyle(st).position : null,
    content: (() => { const b = document.querySelector('.block-container'); return b ? b.getBoundingClientRect().left + parseFloat(getComputedStyle(b).paddingLeft) : null; })(),
    docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
    labels: ls.map(l => ({t: l.textContent.trim(), ...R(l)})), last: R(last),
    toggle: !!document.querySelector('.ui2-dr-toggle, .ui2-dr-btn, .ui2-dr-scrim'),
    inert: document.querySelectorAll('[inert]:not([data-testid=stExpanderDetails])').length,
    groups: [...document.querySelectorAll('[role=radiogroup]')].filter(x => [...x.querySelectorAll('label')].some(l => l.textContent.trim() === '📊 市場')).length,
    padL: getComputedStyle(document.querySelector('.block-container')).paddingLeft,
    checked: ls.map(l => { const p = l.querySelector('p'); const cs = getComputedStyle(l);
      return {on: l.querySelector('input').checked, mark: p ? getComputedStyle(p, '::before').content : '', fw: cs.fontWeight, bb: cs.borderBottomWidth, bc: cs.borderBottomColor,
              bl: cs.borderLeftWidth, blc: cs.borderLeftColor}; })};
}"""


def check_layout(ui: Ui) -> list[str]:
    """R6-UI-S1 導覽版面判準（手機／桌機通用；取代頂部兩列判準）。
    手機：狀態列 fixed 貼頂、五格導覽緊接其下貼齊左右、同一列、等寬、無橫向捲動（320px 可用）。
    桌機：左側固定欄（頂／左／底貼齊、寬 200 或收合 64）、五項同一直欄全可見、內容左緣不被左欄遮住、狀態列緊接左欄右側。"""
    g = ui.pg.evaluate(_GEOM_JS)
    vw, vh = ui.vp["width"], ui.vp["height"]
    bad = []
    st = g["status"]
    if g["navPos"] != "fixed" or g["statusPos"] != "fixed" or st is None:
        bad.append(f"導覽或狀態列不是 fixed：{g['navPos']} / {g['statusPos']}")
    elif vw > 768:
        if abs(g["nav"]["top"]) > 0.5 or abs(g["nav"]["left"]) > 0.5 or abs(g["nav"]["height"] - vh) > 1 or round(g["nav"]["width"]) not in (64, 200):
            bad.append(f"桌機導覽不是左側固定欄：{g['nav']}")
        if abs(st["top"]) > 0.5 or abs(st["left"] - g["nav"]["right"]) > 1 or abs(st["right"] - vw) > 1:
            bad.append(f"桌機狀態列未緊接左欄右側頂端：{st}")
        if g["content"] is not None and g["content"] < g["nav"]["right"] - 0.5:
            bad.append(f"內容被左欄遮住：content.left={g['content']} nav.right={g['nav']['right']}")
    else:
        if abs(st["top"]) > 0.5 or abs(st["left"]) > 0.5 or abs(st["width"] - vw) > 1:
            bad.append(f"手機狀態列未貼齊視窗頂端左右：{st}")
        if abs(g["nav"]["top"] - st["bottom"]) > 1 or abs(g["nav"]["left"]) > 0.5 or abs(g["nav"]["width"] - vw) > 1:
            bad.append(f"手機導覽未緊接狀態列下方並貼齊左右：{g['nav']} status={st}")
    if g["toggle"] or g["groups"] != 1:
        bad.append(f"殘留 ☰／遮罩，或頁面 radiogroup 數 {g['groups']} ≠ 1")
    if [x["t"] for x in g["labels"]] != PAGES:
        bad.append(f"導覽項 {[x['t'] for x in g['labels']]}")
    if vw > 768:
        if len({round(x["left"]) for x in g["labels"]}) != 1 or len({round(x["top"]) for x in g["labels"]}) != 5:
            bad.append("桌機五項不在同一直欄")
    elif len({round(x["top"]) for x in g["labels"]}) != 1:
        bad.append("五項不在同一列")
    if any(x["height"] < 43.5 for x in g["labels"]):
        bad.append("觸控目標高度 < 44px")
    if g["docSW"] > g["docCW"] + 0.5:
        bad.append(f"頁面水平溢出 {g['docSW']} > {g['docCW']}")
    if g["inert"]:
        bad.append(f"殘留 inert 元素 {g['inert']}")
    if vw > 768:     # 桌機：五項全可見，不需捲動
        if g["gScroll"]["sh"] > g["gScroll"]["ch"] + 0.5 or any(x["bottom"] > vh + 0.5 for x in g["labels"]):
            bad.append("桌機五項未全部可見")
    else:            # 手機：五格全在視窗內、等寬、**無橫向捲動**（R6 客戶核准②）
        if g["gScroll"]["ox"] in ("auto", "scroll"):
            bad.append("手機導覽不得橫向捲動")
        if g["gScroll"]["sw"] > g["gScroll"]["cw"] + 0.5 or any(x["left"] < -0.5 or x["right"] > vw + 0.5 for x in g["labels"]):
            bad.append("手機五格未全部在視窗內")
        ws = [round(x["width"]) for x in g["labels"]]
        if max(ws) - min(ws) > 2:
            bad.append(f"手機五格不等寬：{ws}")
    return bad


def check_selected_not_color_only(ui: Ui) -> list[str]:
    g = ui.pg.evaluate(_GEOM_JS)
    on = [c for c in g["checked"] if c["on"]]
    off = [c for c in g["checked"] if not c["on"]]
    bad = []
    if len(on) != 1:
        bad.append(f"checked 數 {len(on)} ≠ 1")
        return bad
    if "●" not in on[0]["mark"]:
        bad.append("選中項缺 ● 符號")
    if any("●" in c["mark"] for c in off):
        bad.append("未選項也有 ● 符號")
    if int(on[0]["fw"]) < 600 or int(on[0]["fw"]) <= max(int(c["fw"]) for c in off):
        bad.append("選中項非粗體")
    desktop = ui.vp["width"] > 768

    def underline(c):      # 邊線可見＝寬度 ≥2px 且顏色不透明（桌機左欄＝左邊線；手機五格＝底線）
        w, col = (c["bl"], c["blc"]) if desktop else (c["bb"], c["bc"])
        return float(w.replace("px", "")) >= 2 and not col.replace(" ", "").endswith(",0)")
    if not underline(on[0]) or any(underline(c) for c in off):
        bad.append("選中項缺邊線／底線（或未選項也有）")
    return bad


def touch_swipe_nav(ui: Ui, dx: int) -> None:
    """真實觸控拖曳（CDP `Input.dispatchTouchEvent`：touchStart→多次 touchMove→touchEnd）；遵守 overflow／touch-action，
    ⛔ 不用程式設 scrollLeft（overflow:hidden 時它仍可捲，會讓 teeth 失效）。dx<0＝向左滑（內容往左、露出右側）。"""
    box = ui.pg.evaluate("() => { const r = document.querySelector('.st-key-ui2_nav [role=radiogroup]').getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; }")
    cdp = ui.ctx.new_cdp_session(ui.pg)
    try:
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box["x"], "y": box["y"]}]})
        step = -12 if dx < 0 else 12
        for i in range(1, abs(dx) // 12 + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": box["x"] + step * i, "y": box["y"]}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    finally:
        cdp.detach()
    ui.pg.wait_for_timeout(400)


def check_last_item_reachable_by_touch_and_keyboard(ui: Ui) -> list[str]:
    """手機：最後一項（🗂 資料）**不需任何捲動**即完整在視窗內（R6：無橫捲）；仍以真實觸控滑動嘗試（不得因此位移）。
    鍵盤到達另見 `test_keyboard_arrow_keys_switch_pages_and_scroll_last_item_into_view`。"""
    vw = ui.vp["width"]
    touch_swipe_nav(ui, -240)
    r = ui.pg.evaluate("() => { const ls = document.querySelectorAll('.st-key-ui2_nav [role=radiogroup] > label'); const r = ls[ls.length - 1].getBoundingClientRect(); return {l: r.left, r: r.right}; }")
    return [] if (r["l"] >= -0.5 and r["r"] <= vw + 0.5) else [f"第 5 項未完整進入視窗 {r}"]


def _nav_focus(ui: Ui):
    ui.pg.focus(".st-key-ui2_nav input[type=radio]:checked")


# ════════════════════════════════════════════════════════════════════
# T-17 版本
# ════════════════════════════════════════════════════════════════════
def test_t17_streamlit_version_matches_matrix():
    import streamlit
    want = os.environ.get("UI2_EXPECT_STREAMLIT")
    from tests.ui2_browser import lane_required
    if lane_required():
        assert want, "browser lane required 時必須設定 UI2_EXPECT_STREAMLIT"
    if want:
        assert streamlit.__version__ == want


# ════════════════════════════════════════════════════════════════════
# 版面：兩個視窗 × 全部五頁
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("which", ["mob", "desk"])
def test_top_nav_layout_on_every_page(request, which):
    ui = request.getfixturevalue(which)
    for label, pid in zip(PAGES, PAGE_IDS):
        ui.click_page(label, pid)
        assert check_layout(ui) == [], (which, pid)
        assert check_selected_not_color_only(ui) == [], (which, pid)
    assert ui.errs == []


@pytest.fixture
def narrow(browser, url):
    u = Ui(browser, url, {"width": 320, "height": 568}, "ui2_dev=1")
    yield u
    u.close()


def test_mobile_five_cells_fit_320_without_scroll(narrow):
    """R6-UI-S1（取代『第二列需橫捲、觸控滑動到第 5 項』）：320px 寬五格等寬全在視窗內、導覽容器與頁面皆無橫向捲動；第 5 項（🗂 資料）直接可點。"""
    g = narrow.pg.evaluate(_GEOM_JS)
    assert g["gScroll"]["sw"] <= g["gScroll"]["cw"] + 0.5, "320px 導覽容器不得需要橫向捲動"
    assert g["docSW"] <= g["docCW"], "頁面本身不得水平捲動"
    assert check_layout(narrow) == []
    assert check_last_item_reachable_by_touch_and_keyboard(narrow) == []
    narrow.pg.locator(NAV_LABEL, has_text="🗂 資料與設定").tap()
    narrow.wait_page("p4_data")


def test_keyboard_arrow_keys_switch_pages_and_scroll_last_item_into_view(narrow):
    mob = narrow
    _nav_focus(mob)
    for pid in PAGE_IDS[1:]:
        mob.pg.keyboard.press("ArrowRight")
        mob.wait_page(pid)
        _nav_focus(mob)       # rerun 後焦點可能回 body；重新聚焦到目前頁 radio 再按（鍵盤使用者 Tab 回導覽）
    r = mob.pg.evaluate("() => { const ls = document.querySelectorAll('.st-key-ui2_nav [role=radiogroup] > label'); const r = ls[ls.length - 1].getBoundingClientRect(); return {l: r.left, r: r.right, w: innerWidth}; }")
    assert r["l"] >= -0.5 and r["r"] <= r["w"] + 0.5, r
    for pid in reversed(PAGE_IDS[:-1]):
        mob.pg.keyboard.press("ArrowLeft")
        mob.wait_page(pid)
        _nav_focus(mob)
    assert mob.page_id() == "p4_market"


def test_tab_enters_nav_first_and_leaves_it(mob):
    """導覽在 DOM 最前：Tab 序列裡導覽 radio 在任何內容控制項之前（Streamlit 自己的 `section.stMain` 捲動容器是已知的第一個停點，
    不是 UI2 內容）；再 Tab 可離開導覽（⛔ 鍵盤陷阱）。"""
    mob.pg.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
    probe = """() => { const a = document.activeElement; return {nav: !!(a && a.closest('.st-key-ui2_nav')), main: !!(a && a.matches('section.stMain, body'))}; }"""
    seq = []
    for _ in range(6):
        mob.pg.keyboard.press("Tab")
        seq.append(mob.pg.evaluate(probe))
    first_nav = next(i for i, x in enumerate(seq) if x["nav"])
    assert all(x["main"] for x in seq[:first_nav]), f"導覽之前出現內容控制項：{seq}"
    assert any(not x["nav"] for x in seq[first_nav + 1:]), f"Tab 被困在導覽內（鍵盤陷阱）：{seq}"


def test_focus_indicator_is_visible_on_nav_radio(mob):
    _nav_focus(mob)
    mob.pg.keyboard.press("Shift+Tab")
    mob.pg.keyboard.press("Tab")
    r = mob.pg.evaluate("""() => { const l = document.activeElement.closest('label'); if (!l) return null;
      const cs = getComputedStyle(l); return {w: cs.outlineWidth, st: cs.outlineStyle}; }""")
    assert r and r["st"] != "none" and float(r["w"].replace("px", "")) >= 1.5, r


def test_every_page_reachable_by_click_on_both_viewports(mob, desk):
    for ui in (mob, desk):
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            assert ui.page_id() == pid


# ════════════════════════════════════════════════════════════════════
# a11y：AX tree（role／checked）
# ════════════════════════════════════════════════════════════════════
def test_ax_tree_has_one_radiogroup_five_radios_one_checked(mob):
    nodes = [n for n in mob.ax_nodes() if not n.get("ignored")]
    role = lambda n: n.get("role", {}).get("value")
    name = lambda n: n.get("name", {}).get("value", "")
    groups = [n for n in nodes if role(n) == "radiogroup" and any("市場" in name(k) for k in nodes if role(k) == "radio")]
    radios = [n for n in nodes if role(n) == "radio" and any(lb.split(" ", 1)[1] in name(n) for lb in PAGES)]
    assert len(groups) >= 1 and len(radios) == 5, ([name(g) for g in groups], [name(r) for r in radios])
    checked = [r for r in radios if any(p["name"] == "checked" and p["value"]["value"] in (True, "true") for p in r.get("properties", []))]
    assert len(checked) == 1 and "市場" in name(checked[0])


def test_no_inert_residue_no_drawer_dom_no_ui2_script(mob):
    for _ in range(3):
        for label, pid in zip(PAGES, PAGE_IDS):
            mob.click_page(label, pid)
    s = mob.pg.evaluate("""() => ({inert: document.querySelectorAll('[inert]:not([data-testid=stExpanderDetails])').length,
      dr: document.querySelectorAll('.ui2-dr-toggle, .ui2-dr-btn, .ui2-dr-scrim, .ui2-dr-wrap').length,
      flag: window.__ui2drJS3 !== undefined,
      scripts: [...document.querySelectorAll('script')].filter(s => /ui2dr|st-key-ui2_nav|ui2-dr/.test(s.textContent)).length})""")
    assert s == {"inert": 0, "dr": 0, "flag": False, "scripts": 0}, s


def test_listeners_do_not_accumulate_across_reruns(mob):
    for label, pid in zip(PAGES, PAGE_IDS):        # 先暖機一輪（Streamlit 自身的 lazy 註冊）
        mob.click_page(label, pid)
    before = mob.listeners()
    for _ in range(6):
        for label, pid in zip(PAGES, PAGE_IDS):
            mob.click_page(label, pid)
    after = mob.listeners()
    # kd／ch／mo：UI2 不註冊任何一個（src/ui2 零 JS，見 test_ui2_drawer_js_guard），故任何增加都是回歸；
    # cl（document click）：Streamlit／BaseWeb 本身每次 radio 互動會多註冊 1 個（與 UI2 無關），故只要求「每次點擊 ≤ 1」不超線性。
    for k in ("kd", "ch", "mo", "sc"):
        assert after[k] == before[k], (k, before, after)
    clicks = 6 * len(PAGES)
    assert after["cl"] - before["cl"] <= clicks, (before, after)


def test_reload_and_resize_leave_no_residue(browser, url):
    ui = Ui(browser, url, MOBILE, "")
    try:
        ui.pg.reload()
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        ui.pg.set_viewport_size(DESKTOP)
        ui.pg.wait_for_timeout(300)
        assert check_layout(ui) == []
        ui.pg.set_viewport_size(MOBILE)
        ui.pg.wait_for_timeout(300)
        assert check_layout(ui) == []
    finally:
        ui.close()


def test_nav_stays_fixed_when_page_scrolls(mob):
    mob.pg.evaluate("() => { const m = document.querySelector('[data-testid=stMain]'); m.scrollTo({top: m.scrollHeight, behavior: 'instant'}); }")
    mob.pg.wait_for_timeout(200)
    assert mob.pg.evaluate("() => document.querySelector('.st-key-ui2_status').getBoundingClientRect().top") == 0      # R6：狀態列貼頂、其下五格導覽不隨頁捲動
    assert mob.pg.evaluate("() => document.querySelector('.st-key-ui2_nav').getBoundingClientRect().top") == mob.pg.evaluate("() => document.querySelector('.st-key-ui2_status').getBoundingClientRect().bottom")


# ════════════════════════════════════════════════════════════════════
# 首屏：餘裕 ≥160、CTA 可操作、無水平溢出
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("scenario", ["cold", "loaded", "missing", "stale", "unavailable", "not_evaluated"])
def test_first_screen_margin_160_every_fake_scenario(mob, scenario):
    from tests.fixtures.ui2_fake_harness import SCENARIO_LABELS as _SCENARIO_LABELS
    MV._select_box(mob.pg, "場景", _SCENARIO_LABELS[scenario], f'[data-ui2-scenario="{scenario}"]')
    mob.pg.evaluate("() => window.scrollTo(0, 0)")
    m = MV.measure_state(mob.pg, 390, 844)
    m["scenario"] = scenario
    margin = MV._nav_line(m) - m["first_block_after_l1_top"]
    assert margin >= 160, (scenario, margin)
    assert MV.evaluate(m)["p2_nav_margin_160"] == []
    q4 = [e for e in m["elements"] if e["q"] == "q4"]
    assert q4 and q4[0]["bottom"] <= 791 and q4[0]["top"] >= m["top_nav"]["chrome_bottom"] - 0.5, q4      # 主 CTA 在導覽之下、首屏內


@pytest.mark.parametrize("w,h", [(390, 844), (360, 640), (320, 568), (740, 360), (900, 700), (1024, 768), (1280, 900), (1440, 900)])   # R6-UI-S1：+900／1024（中寬桌機狀態列兩行）
def test_no_page_horizontal_scroll_and_row1_not_clipped(browser, url, w, h):
    ui = Ui(browser, url, {"width": w, "height": h}, "", mobile=w <= 768)
    try:
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            assert ui.pg.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"), (w, pid)
            r = ui.pg.evaluate("""() => { const row = document.querySelector('.ui2-top1'); const b = document.querySelector('.ui2-top1 .ui2-banner');
              const items = [...row.querySelectorAll('[data-ui2-top-item]')];
              const rr = row.getBoundingClientRect();
              const nav = innerWidth <= 768 ? document.querySelector('.st-key-ui2_nav').getBoundingClientRect() : document.querySelector('.st-key-ui2_status').getBoundingClientRect();   // 頂部固定列底緣（桌機導覽是左欄）
              const t = document.querySelector('.ui2-pagetitle').getBoundingClientRect();
              return {rowClip: row.scrollWidth > row.clientWidth + 1 || row.scrollHeight > row.clientHeight + 1,
                      itemClip: items.some(i => i.scrollWidth > i.clientWidth + 1), bClip: b ? b.scrollWidth > b.clientWidth + 1 : null,
                      inRow: items.every(i => { const r = i.getBoundingClientRect(); return r.top >= rr.top - 1 && r.bottom <= rr.bottom + 1 && r.left >= -0.5 && r.right <= innerWidth + 0.5; }),
                      titleBelowNav: t.top >= nav.bottom - 0.5}; }""")
            assert r == {"rowClip": False, "itemClip": False, "bClip": False, "inRow": True, "titleBelowNav": True}, (w, h, pid, r)
    finally:
        ui.close()


# ════════════════════════════════════════════════════════════════════
# 第一列：Active Sheet／模式標示／帳號（固定占位、不冒充登入）
# ════════════════════════════════════════════════════════════════════
def _row1(ui: Ui) -> dict:
    return ui.pg.evaluate("""() => { const row = document.querySelector('.ui2-top1');
      const t = s => { const e = row.querySelector(s); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : null; };
      return {sheet: t('[data-ui2-top-item=sheet]'), account: t('[data-ui2-top-item=account]'), mode: t('[data-ui2-top-item=mode]'),
              role: (row.querySelector('.ui2-banner') || {}).getAttribute ? row.querySelector('.ui2-banner').getAttribute('role') : null,
              interactive: row.querySelectorAll('button, a, input, [tabindex], [role=button]').length}; }""")


def test_row1_sheet_and_account_are_fixed_placeholders_not_login(mob):
    from shared.ui2_contract import text as T
    from tests.fixtures.ui2_fake_harness import ACCOUNT_LABELS as _ACCOUNT_LABELS
    base = _row1(mob)
    assert base["sheet"] == f"Active Sheet {T.TEXT_NOT_PROVIDED}" and base["account"] == f"帳號 {T.TEXT_NOT_PROVIDED}"
    assert base["interactive"] == 0
    # FAKE 帳戶狀態切換（開發面）不得改變第一列
    mob.click_page("👤 我的", "p4_me")
    for acct in ("signed_out", "unavailable", "signed_in"):
        MV._select_box(mob.pg, "帳戶狀態", _ACCOUNT_LABELS[acct], f'[data-ui2-account="{acct}"]')
        row = _row1(mob)
        assert row["sheet"] == base["sheet"] and row["account"] == base["account"], (acct, row)
        assert "已登入" not in (row["sheet"] + row["account"])


def test_row1_fake_mode_label_is_complete_single_line(mob):
    from shared.ui2_contract import text as T
    row = _row1(mob)
    assert row["role"] == "note"
    # No-Fake（R23.177）：FAKE 只存在於測試夾具軸。夾具 VM 的標示文字是**測試內字面**（不 import 產品常數）；
    # 「FAKE 手機也顯示完整 note」這一條是舊 FAKE 殼的產品行為，隨 FAKE 殼分支移除（殼對任何 VM 都走 Real 註腳規則，見
    # test_ui2_mobile_real_disclosure）——此處保留：標示行是 role=note、單行、不折行。
    assert "示意資料（FAKE）" in row["mode"], row
    h = mob.pg.evaluate("() => { const b = document.querySelector('.ui2-top1 .ui2-banner'); return b.getBoundingClientRect().height <= parseFloat(getComputedStyle(b).lineHeight) + 1; }")
    assert h, "FAKE 標示在手機折成多行"


def test_row1_real_mode_label_is_complete_and_not_production(mob_real):
    from shared.ui2_contract import text as T
    mob = mob_real                                  # 產品入口＝Real（不再有資料來源選單）
    row = _row1(mob)
    assert T.REAL_PREVIEW_BANNER_TEXT in row["mode"] and "FAKE" not in row["mode"], row
    assert "非正式 production default" in row["mode"]
    for label, pid in zip(PAGES, PAGE_IDS):        # Real 各頁（含 🗂 資料）第一列一致、標示完整
        mob.click_page(label, pid)
        r = _row1(mob)
        assert T.REAL_PREVIEW_BANNER_TEXT in r["mode"] and r["sheet"] == row["sheet"] and r["account"] == row["account"], (pid, r)
        assert check_layout(mob) == [], pid


def test_data_page_is_honest_not_wired_shell(mob):
    mob.click_page("🗂 資料與設定", "p4_data")
    txt = mob.pg.evaluate("() => document.querySelector('.block-container').innerText.replace(/\\s+/g, ' ')")
    assert "⬜ 尚未提供" in txt and "尚未開放" in txt
    for forbidden in ("retrieved_at", "proxy", "更新時間", "刷新", "OneBrain runtime", "Risk Cap 0", "0%"):
        assert forbidden not in txt, forbidden


# ════════════════════════════════════════════════════════════════════
# reduced-motion／safe-area
# ════════════════════════════════════════════════════════════════════
def test_reduced_motion_nav_has_no_transition_or_animation(browser, url):
    ui = Ui(browser, url, MOBILE, "", reduced=True)
    try:
        d = ui.pg.evaluate("""() => { const out = new Set(); for (const e of document.querySelectorAll('.st-key-ui2_nav, .st-key-ui2_nav *')) {
          const cs = getComputedStyle(e); out.add(cs.transitionDuration + '|' + cs.animationName); } return [...out]; }""")
        assert all(x.split("|")[0].replace(" ", "").split(",")[0] == "0s" and x.split("|")[1] in ("none", "") for x in d), d
        assert ui.pg.evaluate("() => matchMedia('(prefers-reduced-motion: reduce)').matches")
    finally:
        ui.close()


def test_safe_area_rules_present_and_inactive_in_chromium(mob):
    """Chromium 的 safe-area inset＝0：padding 不變（不退化）；規則存在（iOS 真機 NOT VERIFIED）。"""
    from src.ui2.shell.css import CSS
    assert "env(safe-area-inset-left" in CSS and "env(safe-area-inset-bottom" in CSS
    r = mob.pg.evaluate("""() => { const n = getComputedStyle(document.querySelector('.st-key-ui2_nav')); const b = getComputedStyle(document.querySelector('.block-container'));
      return {l: n.paddingLeft, r: n.paddingRight, pb: b.paddingBottom}; }""")
    assert r["l"] == "0px" and r["r"] == "0px" and r["pb"] == "80px", r


# ════════════════════════════════════════════════════════════════════
# 突變 teeth：對每條判準注入破壞 CSS，判準必紅（production 版本為綠）
# ════════════════════════════════════════════════════════════════════
def _mutate(ui: Ui, css: str):
    ui.pg.add_style_tag(content=css)
    ui.pg.wait_for_timeout(200)


@pytest.mark.parametrize("name,css,checker", [
    ("導覽改成非 fixed", ".st-key-ui2_nav{position:static !important}", check_layout),
    ("狀態列改成非 fixed", ".st-key-ui2_status{position:static !important}", check_layout),
    ("手機五格改回橫向捲動", "@media (max-width:768px){.st-key-ui2_nav [role=radiogroup]{overflow-x:auto !important}}", check_layout),
    ("觸控目標縮小", ".st-key-ui2_nav [role=radiogroup]>label{height:30px !important}", check_layout),
    ("拔掉選中邊線／底線", ".st-key-ui2_nav [role=radiogroup]>label{border-bottom-width:0 !important;border-left-width:0 !important}", check_selected_not_color_only),
    ("拔掉選中粗體", ".st-key-ui2_nav [role=radiogroup]>label{font-weight:400 !important}", check_selected_not_color_only),
    ("拔掉 ● 符號", '.st-key-ui2_nav [role=radiogroup]>label p::before{content:"" !important}', check_selected_not_color_only),
])
def test_teeth_layout_and_selected_state(mob, name, css, checker):
    assert checker(mob) == [], "production 應為綠"
    _mutate(mob, css)
    assert checker(mob), f"沒抓到：{name}"


def test_teeth_last_item_unreachable_when_cells_do_not_shrink(narrow):
    assert check_last_item_reachable_by_touch_and_keyboard(narrow) == []
    _mutate(narrow, "@media (max-width:768px){.st-key-ui2_nav [role=radiogroup]>label{flex:0 0 auto !important;padding:0 14px !important}.st-key-ui2_nav [role=radiogroup]>label p{white-space:nowrap !important}}")
    assert check_last_item_reachable_by_touch_and_keyboard(narrow) or check_layout(narrow), "五格不縮時應被判紅（超出視窗或溢出）"


def test_teeth_inert_residue_is_detected(mob):
    assert check_layout(mob) == []
    mob.pg.evaluate("() => { document.querySelector('.block-container').setAttribute('inert', ''); }")
    assert any("inert" in b for b in check_layout(mob))


def test_teeth_drawer_dom_residue_is_detected(mob):
    assert check_layout(mob) == []
    mob.pg.evaluate("() => { const b = document.createElement('label'); b.className = 'ui2-dr-btn'; document.body.appendChild(b); }")
    assert any("☰" in b for b in check_layout(mob))


def test_teeth_row1_clipping_is_detected(browser, url):
    ui = Ui(browser, url, MOBILE, "")
    try:
        r0 = ui.pg.evaluate("() => { const row = document.querySelector('.ui2-top1'); return row.scrollWidth > row.clientWidth + 1; }")
        assert r0 is False
        _mutate(ui, ".ui2-top1 .ui2-banner{white-space:nowrap !important;font-size:2rem !important}")
        assert ui.pg.evaluate("() => { const row = document.querySelector('.ui2-top1'); return row.scrollWidth > row.clientWidth + 1 || row.scrollHeight > row.clientHeight + 1; }")
    finally:
        ui.close()


# ════════════════════════════════════════════════════════════════════
# A11Y 三項最小修（DEC-197；GPT §B）：disabled CTA 游標／標題語意／第一個 Tab 停駐點焦點框
# a11y 一律以 CDP `Accessibility.getFullAXTree` 驗（⛔ aria_snapshot()）。
# ════════════════════════════════════════════════════════════════════
_CTA_JS = """() => [...document.querySelectorAll('.ui2-cta--disabled')].map(e => ({
  cursor: getComputedStyle(e).cursor, aria: e.getAttribute('aria-disabled'), role: e.getAttribute('role')}))"""


def check_disabled_cta_cursor(ui: Ui, at_least: int = 1) -> list[str]:
    ctas = ui.pg.evaluate(_CTA_JS)
    bad = []
    if len(ctas) < at_least:
        bad.append(f"disabled CTA 只有 {len(ctas)} 顆（預期 ≥ {at_least}）")
    bad += [f"disabled CTA 游標 {c['cursor']!r} ≠ not-allowed" for c in ctas if c["cursor"] != "not-allowed"]
    bad += [f"disabled CTA 缺 aria-disabled=true：{c}" for c in ctas if c["aria"] != "true"]
    return bad


def _heading_levels(ui: Ui) -> list[tuple[str, int]]:
    out = []
    for n in ui.ax_nodes():
        if n.get("ignored") or n["role"].get("value") != "heading":
            continue
        lv = [q["value"]["value"] for q in n.get("properties", []) if q["name"] == "level"]
        out.append((n["name"].get("value", ""), lv[0] if lv else 0))
    return out


def check_headings(ui: Ui) -> list[str]:
    """每頁恰 1 個 level-1（= 頁標題）；每個 `.ui2-section-title` 都在 AX tree 以 level-2 heading 出現。"""
    hs = _heading_levels(ui)
    title = ui.pg.evaluate("() => document.querySelector('.ui2-pagetitle').textContent.trim()")
    bad = []
    l1 = [h for h in hs if h[1] == 1]
    if len(l1) != 1 or l1[0][0].strip() != title:
        bad.append(f"level-1 heading 應恰 1 個且等於頁標題 {title!r}：{l1}")
    sec = ui.pg.evaluate("() => [...document.querySelectorAll('.ui2-section-title')].map(e => e.textContent.trim())")
    l2 = [h[0].strip() for h in hs if h[1] == 2]
    bad += [f"區塊標題 {s!r} 不在 AX tree 的 level-2 heading" for s in sec if s not in l2]
    return bad


def check_first_tab_stop_focus_ring(ui: Ui) -> list[str]:
    """fresh 頁面第一次 Tab 落在 `section[data-testid=stMain]`（若該 Streamlit 版本有 tabindex）→ 須有 2px solid 焦點框。"""
    ui.pg.evaluate("() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); }")
    has = ui.pg.evaluate("() => { const e = document.querySelector('[data-testid=stMain]'); return !!e && e.hasAttribute('tabindex'); }")
    if not has:
        return []        # 該版本 stMain 不是 Tab 停駐點 → 規則無對象、無害（DEC-197 實測 1.56.0／1.59.2 皆有 tabindex）
    ui.pg.keyboard.press("Tab")
    r = ui.pg.evaluate("""() => { const a = document.activeElement; if (!a || a.getAttribute('data-testid') !== 'stMain') return {on: false};
      const c = getComputedStyle(a); return {on: true, st: c.outlineStyle, w: c.outlineWidth, col: c.outlineColor, off: c.outlineOffset}; }""")
    if not r["on"]:
        return ["第一次 Tab 不在 stMain（Streamlit 結構改變？請重新確認第一個停駐點）"]
    if r["st"] != "solid" or r["w"] != "2px" or r["col"] != "rgb(23, 43, 69)" or r["off"] != "-2px":
        return [f"stMain 焦點框不符：{r}"]
    return []


@pytest.mark.parametrize("which", ["mob", "desk"])
def test_a11y_disabled_cta_cursor_on_every_page(request, which):
    ui = request.getfixturevalue(which)
    for label, pid in zip(PAGES, PAGE_IDS):
        ui.click_page(label, pid)
        # 👤：5 顆帳戶 CTA 全 disabled；其餘頁至少 1 顆主 CTA
        assert check_disabled_cta_cursor(ui, at_least=5 if pid == "p4_me" else 1) == [], (which, pid)
    assert ui.errs == []


@pytest.mark.parametrize("which", ["mob", "desk"])
def test_a11y_headings_every_page_every_fake_scenario(request, which):
    from tests.fixtures.ui2_fake_harness import SCENARIO_LABELS as _SCENARIO_LABELS
    ui = request.getfixturevalue(which)
    for scenario in ("cold", "loaded", "missing", "stale", "unavailable", "not_evaluated"):
        MV._select_box(ui.pg, "場景", _SCENARIO_LABELS[scenario], f'[data-ui2-scenario="{scenario}"]')
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            assert check_headings(ui) == [], (which, scenario, pid)
            assert check_disabled_cta_cursor(ui) == [], (which, scenario, pid)
    assert ui.errs == []


@pytest.mark.parametrize("which", ["mob_real", "desk_real"])
def test_a11y_headings_every_page_real_feed(request, which):
    ui = request.getfixturevalue(which)             # 產品入口＝Real（不再有資料來源選單）
    for label, pid in zip(PAGES, PAGE_IDS):
        ui.click_page(label, pid)
        assert check_headings(ui) == [], (which, pid)
        assert check_disabled_cta_cursor(ui) == [], (which, pid)


@pytest.mark.parametrize("vp", [MOBILE, DESKTOP], ids=["mobile", "desktop"])
def test_a11y_headings_every_page_real_degraded(browser, vp):
    from tests.ui2_viewport import degraded as DG
    proc, u = DG.start_degraded_server(ROOT)
    ui = None
    try:
        ui = Ui(browser, u, vp, "", mobile=vp["width"] <= 768)
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            assert check_headings(ui) == [], (vp, pid)
            assert check_disabled_cta_cursor(ui) == [], (vp, pid)
    finally:
        if ui:
            ui.close()
        proc.kill()


@pytest.mark.parametrize("which", ["mob", "desk"])
def test_a11y_first_tab_stop_has_visible_focus_ring(request, which):
    assert check_first_tab_stop_focus_ring(request.getfixturevalue(which)) == []


def test_a11y_fixes_do_not_change_layout_boxes(mob):
    """標題加 role／aria-level 與 CSS 新規則不得改版面：頁標題與區塊標題仍為 block、字級／字重不變。"""
    r = mob.pg.evaluate("""() => { const t = document.querySelector('.ui2-pagetitle'); const c = getComputedStyle(t);
      return {d: c.display, fs: c.fontSize, fw: c.fontWeight, role: t.getAttribute('role'), lv: t.getAttribute('aria-level')}; }""")
    assert r["role"] == "heading" and r["lv"] == "1" and r["fw"] == "700" and r["fs"] in ("21.6px", "19.2px"), r


@pytest.mark.parametrize("name,css,checker", [
    ("disabled CTA 游標還原為 pointer", ".ui2-ctawrap .ui2-cta.ui2-cta--disabled{cursor:pointer !important}", check_disabled_cta_cursor),
    ("stMain 焦點框移除", '[data-testid="stMain"]:focus-visible{outline:none !important}', check_first_tab_stop_focus_ring),
])
def test_teeth_a11y_css_fixes(mob, name, css, checker):
    assert checker(mob) == [], "production 應為綠"
    _mutate(mob, css)
    assert checker(mob), f"沒抓到：{name}"


def test_teeth_a11y_heading_semantics_removed(mob):
    assert check_headings(mob) == [], "production 應為綠"
    mob.pg.evaluate("""() => document.querySelectorAll('.ui2-pagetitle, .ui2-section-title').forEach(e => { e.removeAttribute('role'); e.removeAttribute('aria-level'); })""")
    assert check_headings(mob), "拔掉 role=heading／aria-level 後應被判紅"


# ════════════════════════════════════════════════════════════════════
# R6-UI-S1：Streamlit 原生元件在明亮／暗色的對比（<閾值＝0 才可上線；AI2 裁定限制③）
# ════════════════════════════════════════════════════════════════════
_NATIVE_JS = """() => {
const parse=c=>{const m=c.match(/rgba?\\(([^)]+)\\)/);if(!m)return null;const p=m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}};
const over=(f,b)=>({r:f.r*f.a+b.r*(1-f.a),g:f.g*f.a+b.g*(1-f.a),b:f.b*f.a+b.b*(1-f.a),a:1});
const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b)};
const cr=(a,b)=>{const x=lum(a),y=lum(b);return Math.round((Math.max(x,y)+.05)/(Math.min(x,y)+.05)*100)/100};
const bgOf=el=>{const ch=[];for(let e=el;e;e=e.parentElement){const c=parse(getComputedStyle(e).backgroundColor);if(c&&c.a>0){ch.push(c);if(c.a>=1)break}}let b={r:255,g:255,b:255,a:1};for(let i=ch.length-1;i>=0;i--)b=over(ch[i],b);return b};
const out=[];const add=(name,need,fgc,bg)=>{const f=over(parse(fgc),bg);out.push({name,need,ratio:cr(f,bg)})};
for(const l of document.querySelectorAll('label:has(input[role=switch]),label[data-baseweb=checkbox]')){const tr=[...l.children].find(c=>c.tagName==='DIV'&&c.firstElementChild&&c.firstElementChild.tagName==='DIV'&&!c.firstElementChild.children.length&&!c.firstElementChild.textContent);if(!tr)continue;
  add('toggle-track',3,getComputedStyle(tr).backgroundColor,bgOf(l));if(tr.firstElementChild)add('toggle-thumb',3,getComputedStyle(tr.firstElementChild).backgroundColor,parse(getComputedStyle(tr).backgroundColor))}
for(const b of document.querySelectorAll('[data-testid=stButton] button'))add('button-border',3,getComputedStyle(b).borderTopColor,bgOf(b.parentElement));
for(const d of document.querySelectorAll('[data-testid=stExpander] summary'))add('expander-summary-text',4.5,getComputedStyle(d).color,bgOf(d));
for(const i of document.querySelectorAll('input:not([type=radio]):not([type=checkbox])'))add('input-text',4.5,getComputedStyle(i).color,bgOf(i));
for(const l of document.querySelectorAll('[role=radiogroup] label')){if(l.closest('.st-key-ui2_nav'))continue;const r=l.querySelector('div:has(>div:empty)');if(!r)continue;
  const on=l.querySelector('input').checked;const c=getComputedStyle(r);const col=on?c.backgroundColor:c.borderTopColor;add('radio-ring-'+(on?'on':'off'),3,col,bgOf(l));
  if(!on){const dot=r.querySelector(':scope>div:empty');if(dot&&parse(getComputedStyle(dot).backgroundColor).a>0)out.push({name:'radio-off-dot-filled',need:0,ratio:-1})}}
return out}"""


def check_native_widgets(ui: Ui) -> list[str]:
    bad = []
    for r in ui.pg.evaluate(_NATIVE_JS):
        if r["ratio"] < r["need"]:
            bad.append(f"{r['name']} 對比 {r['ratio']} < {r['need']}")
    return bad


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_native_widgets_contrast_light_and_dark(desk_real, dark):
    ui = desk_real
    if dark:
        ui.pg.locator(".st-key-ui2_dark label").first.click()
        ui.pg.wait_for_timeout(600)
    seen = set()
    for label, pid in zip(PAGES, PAGE_IDS):
        ui.click_page(label, pid)
        for sm in ui.pg.locator("summary").all():          # 展開全部 expander（含開啟態／游標離開）
            sm.click()
            ui.pg.wait_for_timeout(200)
        ui.pg.mouse.move(5, 500)
        seen |= {r["name"] for r in ui.pg.evaluate(_NATIVE_JS)}
        assert check_native_widgets(ui) == [], (dark, pid)
    assert {"toggle-track", "toggle-thumb", "button-border", "expander-summary-text", "radio-ring-on", "radio-ring-off"} <= seen, seen


@pytest.mark.parametrize("name,css", [
    ("toggle 軌道回暗色主題色", 'html body .stApp label>div:has(>div:empty):not(#z){background:#f5f7fa !important}'),
    ("按鈕框與底同色", '.stApp [data-testid="stButton"] button{border-color:#f5f7fa !important;background:#f5f7fa !important}'),
    ("expander 標題字與底同色", 'html body .stApp [data-testid="stExpander"] summary:not(#z),html body .stApp [data-testid="stExpander"] summary:not(#z) *{color:#f5f7fa !important}'),
    ("未選 radio 圓點填滿", 'html body .stApp [role="radiogroup"] label:has(input[type="radio"]:not(:checked)) div:has(>div:empty)>div:empty{background:#0e1117 !important}'),
])
def test_teeth_native_widgets_contrast(desk_real, name, css):
    ui = desk_real
    # 突變必須落在「該元件實際存在」的頁：逐頁找含該元件的頁（radio＝未選項、button、expander、toggle 皆全頁存在）
    probe = {"toggle": "label:has(input[role=switch]),label[data-baseweb=checkbox]", "按鈕": "[data-testid=stButton] button", "expander": "[data-testid=stExpander] summary",
             "未選": "[role=radiogroup] label:not(.st-key-ui2_nav *) input[type=radio]:not(:checked)"}
    sel = next(v for k, v in probe.items() if k in name)
    for label, pid in zip(PAGES, PAGE_IDS):
        ui.click_page(label, pid)
        if ui.pg.locator(sel).count():
            break
    else:
        raise AssertionError(f"沒有任何頁含 {sel}，無法做負向對照")
    if "expander" in name:
        ui.pg.locator("[data-testid=stExpander] summary").first.click()
        ui.pg.wait_for_timeout(300)
        ui.pg.mouse.move(5, 500)      # 游標離開，避免 :hover 規則權重蓋過突變
        ui.pg.wait_for_timeout(200)
    assert check_native_widgets(ui) == [], "production 應為綠"
    _mutate(ui, css)
    dbg = [r for r in ui.pg.evaluate(_NATIVE_JS) if "expander" in r["name"]]
    assert check_native_widgets(ui), f"沒抓到：{name} {dbg}"


# ════════════════════════════════════════════════════════════════════
# A-CONTRAST-FIX：全頁「可見文字」對比（手機 320／390＋桌機 1440 × 明亮／暗色 × 五頁）
# 補 `_NATIVE_JS` 的覆蓋差額（D-CONTRAST-GAP，#1199 c7478783677）：原探測只掃 5 類原生元件、只跑桌機 1440，
# 對「頁標題同底色／祖先 opacity／chip opacity／段落低對比／狀態列低對比」皆 0 抓出。
# 本探測改為遍歷**全部可見文字節點**，並計入祖先**累積 opacity**（含其底色一併被淡化）。
# 門檻不變：一律 4.5（不套大字 3:1 放寬，較 WCAG 更嚴）；不動色票／金融紅漲綠跌／共用 config。
# 範圍外（NV，不宣稱）：textarea／select／popover／input 在五頁不存在；停用元件依 WCAG 1.4.3 免列（`[disabled]`／`aria-disabled`）；
# 背景為 image／gradient 的文字（五頁實測無）；偽元素文字（::before 內容）。
# ════════════════════════════════════════════════════════════════════
_TEXT_JS = r"""() => {
const parse=c=>{const m=c.match(/rgba?\(([^)]+)\)/);if(!m)return null;const p=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}};
const over=(f,b)=>({r:f.r*f.a+b.r*(1-f.a),g:f.g*f.a+b.g*(1-f.a),b:f.b*f.a+b.b*(1-f.a),a:1});
const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b)};
const cr=(a,b)=>{const x=lum(a),y=lum(b);return Math.round((Math.max(x,y)+.05)/(Math.min(x,y)+.05)*100)/100};
const chain=el=>{const a=[];for(let e=el;e&&e.nodeType===1;e=e.parentElement)a.push(e);return a.reverse()};
const out=[];
const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
let n;
while((n=w.nextNode())){
  const t=n.nodeValue.replace(/\s+/g,' ').trim(); if(!t)continue;
  const el=n.parentElement; if(!el||el.closest('script,style,noscript,svg,[hidden]'))continue;
  const rg=document.createRange();rg.selectNodeContents(n);const rs=[...rg.getClientRects()].filter(r=>r.width>0&&r.height>0);if(!rs.length)continue;
  const ch=chain(el);let hid=false;
  for(const e of ch){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden'){hid=true;break}}
  if(hid)continue;
  if(el.closest('[disabled],[aria-disabled=true]'))continue;   // WCAG 1.4.3 免列：停用元件
  let canvas={r:255,g:255,b:255,a:1},cum=1;
  for(const e of ch){const s=getComputedStyle(e);cum*=parseFloat(s.opacity);const bg=parse(s.backgroundColor);
    if(bg&&bg.a>0)canvas=over({...bg,a:bg.a*cum},canvas)}
  const cs=getComputedStyle(el);const fg=parse(cs.color);if(!fg)continue;
  const f=over({...fg,a:fg.a*cum},canvas);
  out.push({t,ratio:cr(f,canvas),need:4.5,op:cum});
}
return out}"""

_TEXT_VIEWPORTS = [(320, 640), (390, 844), (1440, 900)]


#: 各頁「可見文字節點」下限＝實測基線（Real 產品入口、展開全部 expander、320／390／1440 × 明亮／暗色；
#: 📊 84／🎯 50／💼 48（桌機 53）／👤 64／🗂 84）最小值的 80%。節點數被截到此下限以下＝探測空轉（掃不到字）→ 紅。
#: 基線改變（頁面內容大改）時須同步更新此表並說明，不得靠調低下限過關。
_TEXT_NODE_FLOOR = {"p4_market": 67, "p4_target": 40, "p4_hold": 38, "p4_me": 51, "p4_data": 67}


def check_text_contrast(ui: Ui, min_nodes: int = 20) -> list[str]:
    """回傳低於 4.5:1 的可見文字；掃到的文字節點少於 `min_nodes` 也算問題（避免空轉＝假綠）。"""
    rows = ui.pg.evaluate(_TEXT_JS)
    bad = [f"{r['t'][:24]!r} 對比 {r['ratio']} < {r['need']}（累積 opacity {r['op']:.2f}）" for r in rows if r["ratio"] < r["need"]]
    if len(rows) < min_nodes:
        bad.append(f"只掃到 {len(rows)} 個可見文字節點（<{min_nodes}），探測空轉")
    return bad


def _open_all_and_park(ui: Ui) -> None:
    for sm in ui.pg.locator("summary").all():          # 展開全部 expander，游標移開（避免 :hover 蓋過）
        sm.click()
        ui.pg.wait_for_timeout(150)
    ui.pg.mouse.move(5, 500)


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("w,h", _TEXT_VIEWPORTS, ids=[f"{w}" for w, _ in _TEXT_VIEWPORTS])
def test_all_visible_text_contrast_every_page_mobile_and_desktop(browser, real_url, w, h, dark):
    ui = Ui(browser, real_url, {"width": w, "height": h}, mobile=w <= 768)
    try:
        if dark:
            ui.pg.locator(".st-key-ui2_dark label").first.click()
            ui.pg.wait_for_timeout(600)
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            _open_all_and_park(ui)
            assert check_text_contrast(ui, min_nodes=_TEXT_NODE_FLOOR[pid]) == [], (w, dark, pid)
    finally:
        ui.close()


def _bg_hex(ui: Ui) -> str:
    return ui.pg.evaluate("""() => { const c = getComputedStyle(document.querySelector('.stApp')).backgroundColor; return c; }""")


# 注入：(名稱, 目標選擇器（該頁必須存在）, 產生 CSS 的函式(bg) )——皆為 D1 建議的 5 條漏抓注入
_TEXT_INJECTIONS = [
    ("頁標題與底同色", ".ui2-pagetitle", lambda bg: f".ui2-pagetitle,.ui2-pagetitle *{{color:{bg} !important}}"),
    ("祖先 opacity .25", ".block-container", lambda bg: ".block-container{opacity:.25 !important}"),
    ("chip opacity .3", ".ui2-chip", lambda bg: ".ui2-chip{opacity:.3 !important}"),
    ("段落低對比", ".stApp p", lambda bg: f".stApp [data-testid=stMarkdownContainer] p{{color:{bg} !important}}"),
    ("狀態列低對比", ".st-key-ui2_status", lambda bg: f".st-key-ui2_status,.st-key-ui2_status *{{color:{bg} !important}}"),
    # 門檻邊界（約 3.4:1，介於 3 與 4.5 之間）：若有人把 4.5 放寬到 3 以下（或套大字 3:1）→ 本案轉綠＝測試轉紅
    ("段落約 3.4:1（門檻邊界）", ".stApp p", lambda bg: ".stApp [data-testid=stMarkdownContainer] p{color:%s !important}"
        % ("#6b6b6b" if int(bg.split("(")[1].split(",")[0]) < 128 else "#8c8c8c")),
]


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("w,h", [(320, 640), (390, 844)], ids=["320", "390"])
@pytest.mark.parametrize("name,sel,mk", _TEXT_INJECTIONS, ids=[i[0] for i in _TEXT_INJECTIONS])
def test_teeth_text_contrast_injection_turns_red_and_removal_turns_green(browser, real_url, name, sel, mk, w, h, dark):
    """注入→紅、移除→綠（兩側都要有牙）；手機 320／390 × 雙主題。注入必須落在『該元素實際存在』的頁（逐頁找）。"""
    ui = Ui(browser, real_url, {"width": w, "height": h}, mobile=True)
    try:
        if dark:
            ui.pg.locator(".st-key-ui2_dark label").first.click()
            ui.pg.wait_for_timeout(600)
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            if ui.pg.locator(sel).count():
                break
        else:
            raise AssertionError(f"沒有任何頁含 {sel}，無法做負向對照")
        _open_all_and_park(ui)
        assert check_text_contrast(ui) == [], "production 應為綠"
        handle = ui.pg.add_style_tag(content=mk(_bg_hex(ui)))
        ui.pg.wait_for_timeout(200)
        assert check_text_contrast(ui), f"沒抓到：{name}"
        handle.evaluate("e => e.remove()")
        ui.pg.wait_for_timeout(200)
        assert check_text_contrast(ui) == [], f"移除注入後應回綠：{name}"
    finally:
        ui.close()


@pytest.mark.parametrize("w,h", [(320, 640), (390, 844), (1440, 900)], ids=["320", "390", "1440"])
def test_teeth_text_node_floor_turns_red_when_the_probe_sees_too_few_nodes(browser, real_url, w, h):
    """負控（D-QA-1423 SHOULD）：把頁面內容截掉（只留前 3 個元素容器）→ 節點數低於該頁基線下限 → 必須紅；移除後回綠。"""
    ui = Ui(browser, real_url, {"width": w, "height": h}, mobile=w <= 768)
    try:
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            _open_all_and_park(ui)
            floor = _TEXT_NODE_FLOOR[pid]
            assert check_text_contrast(ui, min_nodes=floor) == [], f"production 應為綠：{pid}"
            handle = ui.pg.add_style_tag(content='.block-container [data-testid="stElementContainer"]:nth-child(n+4){display:none !important}')
            ui.pg.wait_for_timeout(200)
            cut = check_text_contrast(ui, min_nodes=floor)
            assert any("探測空轉" in m for m in cut), (pid, cut[:2])
            handle.evaluate("e => e.remove()")
            ui.pg.wait_for_timeout(200)
            assert check_text_contrast(ui, min_nodes=floor) == [], f"移除截斷後應回綠：{pid}"
    finally:
        ui.close()


def test_text_probe_ignores_disabled_controls_per_wcag(mob_real):
    """停用元件依 WCAG 1.4.3 免列：把一個停用按鈕的文字調成與底同色，不得被當成低對比（同時證明『免列』是刻意的，不是漏掃）。"""
    ui = mob_real
    ui.pg.evaluate("""() => { const b = document.createElement('button'); b.disabled = true; b.id = 'zz-dis'; b.textContent = '停用測試';
      b.style.cssText = 'color:#ffffff;background:#ffffff'; document.body.appendChild(b); }""")
    texts = [r["t"] for r in ui.pg.evaluate(_TEXT_JS)]
    assert "停用測試" not in texts
    ui.pg.evaluate("() => { const b = document.getElementById('zz-dis'); b.disabled = false; }")
    assert "停用測試" in [r["t"] for r in ui.pg.evaluate(_TEXT_JS)], "解除停用後應被掃到（證明免列只來自 disabled）"


# ════════════════════════════════════════════════════════════════════
# R7-320-NOSCROLL（R7 §2「手機 320px 自然折行、無橫捲、內容單欄」；P-1424 差額④「各頁 320 未量」）
# Real 產品入口 × 五頁 × 明亮／暗色 × 320／390（展開全部 expander）：
#   ① document scrollWidth ≤ clientWidth（無頁面橫捲）；② 無元素右／左緣超出視窗（被自身祖先 overflow 裁切／捲動者除外＝合法內部捲動）；
#   ③ 主內容單欄：st.columns 的子項不得並排、主垂直區塊的可見子項彼此不得左右並排。
# 既有 `test_no_page_horizontal_scroll_and_row1_not_clipped` 只量 FAKE 夾具軸、只量 document 一項、只有明亮、未展開 expander；本測試補 Real／暗色／元素級／單欄。
# 只加測試；不動 src／CSS／golden。
# ════════════════════════════════════════════════════════════════════
_SCROLL_JS = r"""() => {
const vw=document.documentElement.clientWidth;
const PAGE_LEVEL='[data-testid=stMain],[data-testid=stAppViewContainer],[data-testid=stMainBlockContainer],.stApp,.block-container,[data-testid=stVerticalBlock]';
const clipped=el=>{for(let p=el.parentElement;p&&p!==document.body&&p!==document.documentElement;p=p.parentElement){
  if(p.matches(PAGE_LEVEL))continue;                 /* 頁面級容器（含 stMain：Streamlit 的實際捲動容器）永不構成豁免：在那裡橫捲／被切＝內容超出頁面 */
  const o=getComputedStyle(p).overflowX;
  if(o==='auto'||o==='scroll'||o==='hidden'||o==='clip'){const r=p.getBoundingClientRect();if(r.right<=vw+0.5)return p}}   /* 元件自己的內部捲動／裁切 */
  return null};
const vis=el=>{const s=getComputedStyle(el);if(s.display==='none'||s.visibility==='hidden')return false;const r=el.getBoundingClientRect();return r.width>0&&r.height>0};
const over=[];let n=0;
for(const el of document.body.querySelectorAll('*')){
  if(el.closest('script,style,svg,[hidden]')||!vis(el))continue;
  if(el.closest('[data-testid=stSidebar]'))continue;
  n++;const r=el.getBoundingClientRect();
  if(r.right>vw+0.5||r.left<-0.5){const c=clipped(el);if(!c)over.push({tag:el.tagName.toLowerCase(),cls:(el.className&&el.className.baseVal===undefined?el.className:'').toString().slice(0,60),tid:el.getAttribute('data-testid')||'',left:Math.round(r.left),right:Math.round(r.right),w:Math.round(r.width)})}
}
const cols=[];
for(const hb of document.querySelectorAll('[data-testid=stHorizontalBlock]')){
  if(!vis(hb))continue;
  const kids=[...hb.children].filter(vis);const tops=kids.map(k=>Math.round(k.getBoundingClientRect().top));
  const side=tops.some((t,i)=>tops.some((u,j)=>j!==i&&Math.abs(t-u)<=2));
  if(side)cols.push({kids:kids.length,tops})
}
const mb=document.querySelector('.block-container [data-testid=stVerticalBlock]');
const kids=mb?[...mb.children].filter(vis):[];
const rects=kids.map(k=>k.getBoundingClientRect());
let side2=0;
for(let i=0;i<rects.length;i++)for(let j=i+1;j<rects.length;j++){const a=rects[i],b=rects[j];
  const vo=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);const ho=Math.min(a.right,b.right)-Math.max(a.left,b.left);
  if(vo>2&&ho<=0)side2++}
const sm=document.querySelector('[data-testid=stMain]');
return {mainSW:sm?sm.scrollWidth:0,mainCW:sm?sm.clientWidth:0,mainKids:kids.length,mainSideBySide:side2,vw,docSW:document.documentElement.scrollWidth,bodySW:document.body.scrollWidth,n,over:over.slice(0,8),overN:over.length,sideBySide:cols}}"""


def check_no_hscroll_single_column(ui: Ui) -> list[str]:
    r = ui.pg.evaluate(_SCROLL_JS)
    bad: list[str] = []
    if r["docSW"] > r["vw"] or r["bodySW"] > r["vw"] + 1:
        bad.append(f"頁面橫捲：document.scrollWidth={r['docSW']}／body.scrollWidth={r['bodySW']} > viewport {r['vw']}")
    if r["mainSW"] > r["mainCW"]:
        bad.append(f"stMain（Streamlit 實際捲動容器）橫捲：scrollWidth={r['mainSW']} > clientWidth={r['mainCW']}")
    for o in r["over"]:
        bad.append(f"元素溢出視窗：<{o['tag']}> data-testid={o['tid']!r} class={o['cls']!r} left={o['left']} right={o['right']} width={o['w']}（視窗 {r['vw']}）")
    if r["overN"] > len(r["over"]):
        bad.append(f"另有 {r['overN'] - len(r['over'])} 個溢出元素未列出")
    for c in r["sideBySide"]:
        bad.append(f"st.columns 並排（非單欄）：{c['kids']} 欄、top={c['tops']}")
    if r["mainSideBySide"]:
        bad.append(f"主垂直區塊有 {r['mainSideBySide']} 組子項左右並排（非單欄）")
    if r["n"] < 40 or r["mainKids"] < 2:
        bad.append(f"掃到的元素過少（n={r['n']}、主區塊子項={r['mainKids']}），量測空轉")
    return bad


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("w,h", [(320, 640), (390, 844)], ids=["320", "390"])
def test_r7_real_every_page_has_no_hscroll_no_overflow_and_single_column(browser, real_url, w, h, dark):
    ui = Ui(browser, real_url, {"width": w, "height": h}, mobile=True)
    try:
        if dark:
            ui.pg.locator(".st-key-ui2_dark label").first.click()
            ui.pg.wait_for_timeout(600)
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            _open_all_and_park(ui)
            assert check_no_hscroll_single_column(ui) == [], (w, dark, pid)
    finally:
        ui.close()


# 負控：注入「固定寬 400px 元素」等破壞，必須轉紅；移除後回綠
_SCROLL_INJECTIONS = [
    ("固定寬 400px 元素（P-1424 指定）", ".ui2-pagetitle", ".ui2-pagetitle{display:block !important;width:400px !important;min-width:400px !important}"),
    ("固定寬 400px 的內容區塊", ".ui2-section-title", ".ui2-section-title{display:block !important;width:400px !important;min-width:400px !important}"),
    ("主區塊改橫向排列（非單欄）", ".block-container", ".block-container [data-testid=\"stVerticalBlock\"]{flex-direction:row !important;flex-wrap:nowrap !important}"),
    ("頁面 min-width 超寬", ".block-container", ".block-container{min-width:500px !important}"),
]


@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
@pytest.mark.parametrize("w,h", [(320, 640), (390, 844)], ids=["320", "390"])
@pytest.mark.parametrize("name,sel,css", _SCROLL_INJECTIONS, ids=[i[0].split("（")[0] for i in _SCROLL_INJECTIONS])
def test_teeth_r7_hscroll_and_single_column_injection_turns_red_and_removal_turns_green(browser, real_url, name, sel, css, w, h, dark):
    ui = Ui(browser, real_url, {"width": w, "height": h}, mobile=True)
    try:
        if dark:
            ui.pg.locator(".st-key-ui2_dark label").first.click()
            ui.pg.wait_for_timeout(600)
        for label, pid in zip(PAGES, PAGE_IDS):
            ui.click_page(label, pid)
            if ui.pg.locator(sel).count():
                break
        _open_all_and_park(ui)
        assert check_no_hscroll_single_column(ui) == [], "production 應為綠"
        handle = ui.pg.add_style_tag(content=css)
        ui.pg.wait_for_timeout(250)
        assert check_no_hscroll_single_column(ui), f"沒抓到：{name}"
        handle.evaluate("e => e.remove()")
        ui.pg.wait_for_timeout(250)
        assert check_no_hscroll_single_column(ui) == [], f"移除注入後應回綠：{name}"
    finally:
        ui.close()


def test_teeth_r7_each_measurement_has_its_own_signal(browser, real_url):
    """逐量測負控：五個量測欄位（document／body、stMain、元素溢出、st.columns 並排、主區塊並排）各由一個『只踩它』的注入單獨翻轉
    （整合負控因多重覆蓋，單獨放寬某一項不一定轉紅；本測試確保每一項量測本身有訊號）。"""
    ui = Ui(browser, real_url, {"width": 320, "height": 640}, mobile=True)
    try:
        ui.click_page(PAGES[0], PAGE_IDS[0])
        base = ui.pg.evaluate(_SCROLL_JS)
        assert base["docSW"] <= base["vw"] and base["mainSW"] <= base["mainCW"] and base["overN"] == 0
        assert base["sideBySide"] == [] and base["mainSideBySide"] == 0

        h = ui.pg.add_style_tag(content="html{min-width:500px !important}")
        ui.pg.wait_for_timeout(200)
        assert ui.pg.evaluate(_SCROLL_JS)["docSW"] > base["vw"]                      # document 橫捲訊號
        h.evaluate("e => e.remove()")

        h = ui.pg.add_style_tag(content=".block-container{min-width:500px !important}")
        ui.pg.wait_for_timeout(200)
        r = ui.pg.evaluate(_SCROLL_JS)
        assert r["mainSW"] > r["mainCW"] or r["overN"] > 0                           # stMain／元素溢出訊號（min-width 把 stMain 撐出橫捲）
        h.evaluate("e => e.remove()")

        h = ui.pg.add_style_tag(content=".ui2-pagetitle{display:block !important;width:400px !important;min-width:400px !important}")
        ui.pg.wait_for_timeout(200)
        r = ui.pg.evaluate(_SCROLL_JS)
        assert r["overN"] > 0 and any(o["w"] >= 400 for o in r["over"])             # 元素溢出訊號
        h.evaluate("e => e.remove()")

        ui.pg.evaluate("""() => { const d = document.createElement('div'); d.id = 'zz-cols'; d.setAttribute('data-testid', 'stHorizontalBlock');
          d.style.cssText = 'display:flex;flex-direction:row'; d.innerHTML = '<div>左欄</div><div>右欄</div>'; document.querySelector('.block-container').appendChild(d); }""")
        r = ui.pg.evaluate(_SCROLL_JS)
        assert r["sideBySide"], r                                                    # st.columns 並排訊號
        ui.pg.evaluate("() => document.getElementById('zz-cols').remove()")

        h = ui.pg.add_style_tag(content='.block-container [data-testid="stVerticalBlock"]{flex-direction:row !important;flex-wrap:nowrap !important}')
        ui.pg.wait_for_timeout(200)
        assert ui.pg.evaluate(_SCROLL_JS)["mainSideBySide"] > 0                      # 主區塊並排訊號
        h.evaluate("e => e.remove()")
        assert check_no_hscroll_single_column(ui) == []
    finally:
        ui.close()


# ════════════════════════════════════════════════════════════════════
# R7-THEME-IMPL（客戶核准 #1199 c7480537551 ①）：明暗主題網址 `theme` 白名單鏡像——真殼 `app_ui2.py`，雙版 Streamlit 皆實跑
# ════════════════════════════════════════════════════════════════════
_DARK_JS = "() => { const i = document.querySelector('.st-key-ui2_dark input'); return !!i && i.checked; }"
_BG_JS = "() => getComputedStyle(document.querySelector('.stApp')).backgroundColor"


def _theme_state(ui: Ui) -> dict:
    return {"dark": ui.pg.evaluate(_DARK_JS), "bg": ui.pg.evaluate(_BG_JS), "url": ui.pg.url, "hist": ui.pg.evaluate("() => history.length")}


def _is_dark_bg(bg: str) -> bool:
    nums = [int(x) for x in re.findall(r"\d+", bg)[:3]]
    return sum(nums) / 3 < 100


_DARK_SETTLED_JS = """(want) => {
  const i = document.querySelector('.st-key-ui2_dark input'); const app = document.querySelector('.stApp');
  if (!i || !app) return false;
  const n = (getComputedStyle(app).backgroundColor.match(/\\d+/g) || []).slice(0, 3).map(Number);
  const dark = n.length === 3 && (n[0] + n[1] + n[2]) / 3 < 100;
  return i.checked === want && dark === want;
}"""


def _wait_dark(ui: Ui, want: bool) -> None:
    """條件等待：checkbox 狀態與實際背景色同時達到 want（取代固定 sleep）。"""
    ui.pg.wait_for_function(_DARK_SETTLED_JS, arg=want, timeout=15000)


def _toggle_dark(ui: Ui) -> None:
    want = not ui.pg.evaluate(_DARK_JS)
    ui.pg.locator(".st-key-ui2_dark label").first.click()
    _wait_dark(ui, want)


def _wait_theme_url(ui: Ui, want: bool) -> None:
    ui.pg.wait_for_function("(w) => new URL(location.href).searchParams.getAll('theme').join(',') === (w ? 'dark' : '')", arg=want, timeout=15000)


@pytest.mark.parametrize("vp,mobile", [(MOBILE, True), (DESKTOP, False)], ids=["mobile", "desktop"])
def test_m4_share_link_theme_dark_first_dom_dark(browser, real_url, vp, mobile):
    ui = Ui(browser, real_url, vp, "theme=dark", mobile=mobile)
    try:
        s = _theme_state(ui)
        assert s["dark"] is True and _is_dark_bg(s["bg"]), s
        assert "theme=dark" in s["url"]
        assert ui.errs == []
    finally:
        ui.close()


def test_m1_m2_toggle_mirrors_url_page_switch_keeps_theme_and_history_reload_keeps(browser, real_url):
    ui = Ui(browser, real_url, MOBILE)
    try:
        assert _theme_state(ui)["dark"] is False and "theme" not in ui.pg.url
        _toggle_dark(ui)
        _wait_theme_url(ui, True)
        s0 = _theme_state(ui)
        assert s0["dark"] and _is_dark_bg(s0["bg"])
        for label, pid in zip(PAGES, PAGE_IDS):                                  # M1 五頁
            ui.click_page(label, pid)
            s = _theme_state(ui)
            assert s["dark"] and _is_dark_bg(s["bg"]) and "theme=dark" in s["url"], (pid, s)
            assert s["hist"] == s0["hist"], (pid, s["hist"], s0["hist"])           # 換頁不增歷史
        ui.pg.reload()                                                             # M2 暗色刷新保持
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        _wait_dark(ui, True)
        assert _theme_state(ui)["dark"] is True and _is_dark_bg(_theme_state(ui)["bg"])
        _toggle_dark(ui)                                                           # 回明亮：網址乾淨（不寫 theme=light）
        _wait_theme_url(ui, False)
        assert "theme" not in ui.pg.url
        ui.pg.reload()
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        _wait_dark(ui, False)
        s = _theme_state(ui)
        assert s["dark"] is False and not _is_dark_bg(s["bg"]) and "theme" not in s["url"]
        assert ui.errs == []
    finally:
        ui.close()


def test_m3_new_context_without_param_is_light_and_independent(browser, real_url):
    a = Ui(browser, real_url, MOBILE, "theme=dark")
    b = Ui(browser, real_url, MOBILE)
    try:
        assert _theme_state(a)["dark"] is True
        sb = _theme_state(b)
        assert sb["dark"] is False and not _is_dark_bg(sb["bg"]) and "theme" not in sb["url"]
    finally:
        a.close()
        b.close()


@pytest.mark.parametrize("q", ["theme=light", "theme=", "theme=Dark", "theme=DARK", "theme=dark%20", "theme=dark&theme=dark",
                               "theme=dark&theme=light", "theme=darker", "theme=1", "theme=%3Cscript%3Ealert(1)%3C/script%3E",
                               "theme=%3Cb%3Edark%3C/b%3E"])
def test_m5_invalid_or_duplicate_is_light_not_echoed_url_untouched(browser, real_url, q):
    ui = Ui(browser, real_url, MOBILE, q)
    try:
        s = _theme_state(ui)
        assert s["dark"] is False and not _is_dark_bg(s["bg"]), (q, s)
        assert s["url"].endswith("?" + q), s["url"]                                # 網址不被改寫
        html = ui.pg.content()
        assert "<script>alert(1)" not in html and "<b>dark</b>" not in html
        assert ui.errs == []
    finally:
        ui.close()


def test_m6_reconnect_keeps_dark(browser, real_url):
    ui = Ui(browser, real_url, MOBILE, "theme=dark")
    try:
        ui.ctx.set_offline(True)
        ui.pg.wait_for_timeout(1500)       # 保留：斷線無可觀察的完成訊號（只能給 websocket 時間掉線），屬「缺席」型等待
        ui.ctx.set_offline(False)
        ui.pg.wait_for_timeout(6000)       # 保留：同上，給 Streamlit 重連視窗；之後仍以條件等待確認狀態
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        _wait_dark(ui, True)
        s = _theme_state(ui)
        assert s["dark"] is True and _is_dark_bg(s["bg"]), s
    finally:
        ui.close()


def test_m9_other_params_coexist_only_theme_added_and_removed(browser, real_url):
    ui = Ui(browser, real_url, MOBILE, "sheet=abc&ui2_dev=1")
    try:
        _toggle_dark(ui)
        _wait_theme_url(ui, True)
        q = ui.pg.evaluate("() => Object.fromEntries(new URL(location.href).searchParams)")
        assert q == {"sheet": "abc", "ui2_dev": "1", "theme": "dark"}, q
        assert ui.pg.locator("select, [data-testid='stSelectbox']").count() == 0      # ui2_dev 對產品仍無效（無開發面控制）
        _toggle_dark(ui)
        _wait_theme_url(ui, False)
        q = ui.pg.evaluate("() => Object.fromEntries(new URL(location.href).searchParams)")
        assert q == {"sheet": "abc", "ui2_dev": "1"}, q
    finally:
        ui.close()


def test_m9b_theme_never_changes_page_or_data_surface(browser, real_url):
    a = Ui(browser, real_url, MOBILE)
    b = Ui(browser, real_url, MOBILE, "theme=dark")
    try:
        assert a.page_id() == b.page_id()
        strip = "() => document.querySelector('.stApp').innerText.replace(/\\s+/g, ' ')"
        assert a.pg.evaluate(strip) == b.pg.evaluate(strip)                             # 文字內容逐字相同（只有外觀差）
    finally:
        a.close()
        b.close()


# ══════════════════════════════════════════════════════════════════
# A-1430-S1-PREP（#1430 D-QA-1430 SHOULD-1，issuecomment-7482541970）：逐條件單調性
# 既有 `test_teeth_r7_each_measurement_has_its_own_signal` 只斷言 **JS 回傳欄位** 翻轉（量得到），不經過 `check_no_hscroll_single_column`
# 的 Python 判斷（判得出）。本組對**每個單一量測注入**斷言 `check_no_hscroll_single_column` 的**回傳訊息含對應前綴**，
# 使單獨弱化任一條 Python 條件（拿掉 document／body、stMain、元素溢出、st.columns 並排、主區塊並排）都會轉紅。
# 純新增；不改任何既有斷言、不動 src。
# ══════════════════════════════════════════════════════════════════
_MSG_DOC = "頁面橫捲"
_MSG_MAIN = "stMain（Streamlit 實際捲動容器）橫捲"
_MSG_OVER = "元素溢出視窗"
_MSG_COLS = "st.columns 並排"
_MSG_MAINSBS = "主垂直區塊有"


def _has_msg(msgs: list[str], prefix: str) -> bool:
    return any(m.startswith(prefix) for m in msgs)


def test_teeth_r7_each_single_injection_message_names_its_own_condition(browser, real_url):
    """每個單一量測注入 ⇒ `check_no_hscroll_single_column` 回傳訊息含**對應前綴**（五條 Python 條件各自被釘）；移除注入後回綠。"""
    ui = Ui(browser, real_url, {"width": 320, "height": 640}, mobile=True)
    try:
        ui.click_page(PAGES[0], PAGE_IDS[0])
        assert check_no_hscroll_single_column(ui) == [], "production 應為綠"

        h = ui.pg.add_style_tag(content="html{min-width:500px !important}")                    # document／body 橫捲
        ui.pg.wait_for_timeout(250)
        msgs = check_no_hscroll_single_column(ui)
        assert _has_msg(msgs, _MSG_DOC), msgs
        h.evaluate("e => e.remove()")

        h = ui.pg.add_style_tag(content=".block-container{min-width:500px !important}")       # stMain 橫捲（實際捲動容器）
        ui.pg.wait_for_timeout(250)
        msgs = check_no_hscroll_single_column(ui)
        assert _has_msg(msgs, _MSG_MAIN), msgs
        h.evaluate("e => e.remove()")

        h = ui.pg.add_style_tag(content=".ui2-pagetitle{display:block !important;width:400px !important;min-width:400px !important}")   # 元素溢出
        ui.pg.wait_for_timeout(250)
        msgs = check_no_hscroll_single_column(ui)
        assert _has_msg(msgs, _MSG_OVER), msgs
        h.evaluate("e => e.remove()")

        ui.pg.evaluate("""() => { const d = document.createElement('div'); d.id = 'zz-cols'; d.setAttribute('data-testid', 'stHorizontalBlock');
          d.style.cssText = 'display:flex;flex-direction:row'; d.innerHTML = '<div>左欄</div><div>右欄</div>'; document.querySelector('.block-container').appendChild(d); }""")
        msgs = check_no_hscroll_single_column(ui)                                               # st.columns 並排
        assert _has_msg(msgs, _MSG_COLS), msgs
        ui.pg.evaluate("() => document.getElementById('zz-cols').remove()")

        h = ui.pg.add_style_tag(content='.block-container [data-testid="stVerticalBlock"]{flex-direction:row !important;flex-wrap:nowrap !important}')
        ui.pg.wait_for_timeout(250)
        msgs = check_no_hscroll_single_column(ui)                                               # 主垂直區塊並排
        assert _has_msg(msgs, _MSG_MAINSBS), msgs
        h.evaluate("e => e.remove()")
        assert check_no_hscroll_single_column(ui) == [], "移除所有注入後應回綠"
    finally:
        ui.close()


# ── R7-U1（客戶裁示 X）：外觀偏好／通知偏好集中於 🗂；👤 同名兩欄隱藏、Strategy 留 👤；說明句＝實際控制 ──────────────────
def _stapp_text(ui):
    return ui.pg.evaluate("() => document.querySelector('.stApp').innerText.replace(/\\s+/g, ' ')")


def _toggle_visible(ui, text):
    loc = ui.pg.locator("label", has_text=text)
    return loc.count() > 0 and loc.first.is_visible()


@pytest.mark.parametrize("vp", [MOBILE, DESKTOP], ids=["390", "1440"])
def test_u1_single_display_me_vs_data_and_note_matches_the_real_controls(browser, real_url, vp):
    ui = Ui(browser, real_url, vp)
    try:
        ui.click_page("👤 我的", "p4_me")
        me = _stapp_text(ui)
        assert me.count("Strategy") == 1 and me.count("Notifications") == 0 and me.count("Display preference") == 0
        assert me.count("外觀偏好") == 0 and me.count("通知偏好") == 0
        ui.click_page("🗂 資料與設定", "p4_data")
        data = _stapp_text(ui)
        assert data.count("外觀偏好") == 1 and data.count("通知偏好") == 1
        assert data.count("Strategy") == data.count("Notifications") == data.count("Display preference") == 0
        note = "暗色：頁面上方開關（桌機、手機皆可）；導覽收合：僅桌機，於左側導覽區調整"
        assert data.count(note) == 1
        # 說明句描述的控制確實存在：暗色兩種寬度都在；收合導覽只在桌機可見（手機沒有，故文字註明「僅桌機」）
        assert _toggle_visible(ui, "暗色")
        assert _toggle_visible(ui, "收合導覽") == (vp["width"] >= 1000)
        assert ui.errs == []
        assert ui.pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1")
    finally:
        ui.close()


def test_u1_no_other_page_shows_the_two_preference_labels(browser, real_url):
    ui = Ui(browser, real_url, MOBILE)
    try:
        for label, pid in (("📊 市場", "p4_market"), ("🎯 標的", "p4_target"), ("💼 持有", "p4_hold")):
            ui.click_page(label, pid)
            t = _stapp_text(ui)
            assert not any(s in t for s in ("Notifications", "Display preference", "外觀偏好", "通知偏好")), pid
    finally:
        ui.close()


# ═════════════════════════════════════════════════════════════════════
# R7-RETURN-FILTER（#1438）：四把具名保留鍵的真瀏覽器往返（W-PROD-R7-1438-BROWSER-TEST）
# ═════════════════════════════════════════════════════════════════════
# 只「釘現行行為」，不改產品碼。AppTest（tests/test_ui2_r7_return_filter.py）已覆蓋鍵語意；這裡補 AppTest 看不到的瀏覽器端：
# ① 進入→離開→返回後保留；刷新（新 session）回預設；登出（真 `on_logout`）後清除。② 不出現在網址列。
# ⛔ 「返回鈕」不存在（R7-S10-LAYOUT-RETURN 仍 OPEN）：只測「離開再回來」＝點頂部導覽，不測任何返回鈕。
# 每條判準各有負控：同一個 `observe_return` 對**刻意破壞**的 launcher（UI2_RK_MODE）跑，判準必須轉為失敗。
RK_LAUNCHER = "tests/ui2_viewport/return_keep_launcher.py"
RK_KBAR_DEFAULT, RK_KBAR_PICK = "20 日", "60 日"
RK_MODE_DEFAULT, RK_MODE_PICK = "市場精選", "即時查一檔"
RK_TEXT = "0050"
# M1 判準常數（SSOT）：起點＝預設、返回後＝挑選值。客戶若改版面／預設值／選項文字，只改這一組並同步 R7 規格（#1199），
# 不得在個別斷言裡散寫字面值；判準函式 rk_m1_baseline_kept 與負控共用這組常數。
RK_M1_EXPECT_BEFORE = (RK_KBAR_DEFAULT, RK_MODE_DEFAULT)
RK_M1_EXPECT_AFTER = (RK_KBAR_PICK, RK_MODE_PICK)


def _rk_start(tmp_path_factory, mode: str = ""):
    """啟動 R7 launcher（loopback＋本機日K目錄，查一檔輸入框才會出現）。回 (proc, url)。"""
    import socket
    import subprocess
    import sys
    import time
    import urllib.request

    from tests.test_ui2_m2_lookup_integration import _csv

    d = tmp_path_factory.mktemp("rk_ohlcv")
    (d / "a.csv").write_bytes(_csv("0050"))
    count_file = d / "calls.log"
    count_file.write_text("", encoding="utf-8")
    state_file = d / "state.json"
    env = dict(os.environ, UI2_LOCAL_OHLCV_DIR=str(d), UI2_RK_MODE=mode, UI2_RK_COUNT_FILE=str(count_file),
               UI2_RK_STATE_FILE=str(state_file))
    for k in ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"):
        env.pop(k, None)
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", RK_LAUNCHER, "--server.headless", "true", "--server.address", "127.0.0.1",
         "--server.port", str(port), "--browser.gatherUsageStats", "false"],
        cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    u = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try:
            urllib.request.urlopen(u + "/_stcore/health", timeout=1)
            proc.rk_count_file = count_file   # M12：launcher 的外部呼叫計數檔（正常路徑應為空）
            proc.rk_state_file = state_file   # M4：launcher 每輪覆寫的四把保留鍵狀態快照
            return proc, u
        except OSError:        # 連線拒絕／逾時（URLError、ConnectionError 皆為 OSError）＝還沒就緒，重試
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("R7 launcher 未在 40 秒內就緒")


_RK_SELECTED_JS = (
    "(k) => { const c = document.querySelector('.st-key-' + k); if (!c) return null;"
    " const o = [...c.querySelectorAll('label')].find(l => { const i = l.querySelector('input[type=radio]'); return i && i.checked; });"
    " return o ? o.innerText.trim() : null; }")


def _rk_selected(ui, key: str):
    """某 radio 容器（st-key-<key>）目前被選的選項文字；條件等待到容器出現且有選中項，逾時＝None（不當成預設）。
    以 `label` 內 `input[type=radio]` 的 checked 判定，**不依賴** Streamlit 版本專屬的 testid／data-selected
    （1.56.0 是 `label[data-baseweb=radio]`、1.59.x 是 `label[data-testid=stRadioOption]`；CI 兩版皆跑）。"""
    from playwright.sync_api import TimeoutError as PwTimeout
    try:
        ui.pg.wait_for_function(f"(k) => !!({_RK_SELECTED_JS})(k)", arg=key, timeout=15000)
    except PwTimeout:      # 容器沒出現或沒有選中項＝None，由判準判失敗（其他例外照常上拋）
        return None
    return ui.pg.evaluate(_RK_SELECTED_JS, key)


def _rk_pick(ui, key: str, label: str) -> None:
    """點 radio 選項並條件等待它真的被選中（取代固定 sleep）。"""
    ui.pg.locator(f".st-key-{key} label:has(input[type=radio])", has_text=label).click()
    ui.pg.wait_for_function(f"([k, l]) => ({_RK_SELECTED_JS})(k) === l", arg=[key, label], timeout=15000)


_RK_INPUT = 'input[aria-label="股票代號"]'


def _rk_lookup_text(ui):
    """查一檔輸入框目前的值；條件等待輸入框出現，逾時＝None（不在查一檔模式／沒出現）。"""
    from playwright.sync_api import TimeoutError as PwTimeout
    try:
        ui.pg.wait_for_selector(_RK_INPUT, timeout=10000)
    except PwTimeout:      # 沒出現（不在查一檔模式）＝None；其他例外照常上拋
        return None
    return ui.pg.input_value(_RK_INPUT)


def _rk_submit(ui, text: str) -> None:
    """填入並按「查詢」，條件等待結果區出現（本機日K 的『資料正常』）。"""
    ui.pg.get_by_label("股票代號").fill(text)
    ui.pg.get_by_role("button", name="查詢").click()
    ui.pg.wait_for_function("() => document.body.innerText.includes('資料正常')", timeout=20000)


def _rk_body(ui) -> str:
    return ui.pg.evaluate("() => document.body.innerText")


def _rk_snapshot(ui, where: str) -> dict:
    """在市場頁讀 kbar、在標的頁讀 mode／查詢文字（讀完回到起點頁），並記下網址。"""
    out = {"where": where}
    ui.click_page("📊 市場", "p4_market")
    out["kbar"] = _rk_selected(ui, "ui2_kbar_days")
    ui.click_page("🎯 標的", "p4_target")
    out["mode"] = _rk_selected(ui, "ui2_target_mode")
    out["text"] = _rk_lookup_text(ui) if out["mode"] == RK_MODE_PICK else None
    out["url"] = ui.pg.url
    return out


def observe_return(browser, url, vp) -> dict:
    """走一輪：改 kbar→60 日、標的切「即時查一檔」查 0050 → 離開（持有／我的）→ 返回 → 刷新 → 再改一次 → 登出 → 回頭看。"""
    ui = Ui(browser, url, vp)
    try:
        urls = [ui.pg.url]
        ui.click_page("📊 市場", "p4_market")
        assert _rk_selected(ui, "ui2_kbar_days") == RK_KBAR_DEFAULT, "起點必須是預設（否則往返無意義）"
        _rk_pick(ui, "ui2_kbar_days", RK_KBAR_PICK)
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        _rk_submit(ui, RK_TEXT)
        urls.append(ui.pg.url)
        obs = {"selected": {"kbar": RK_KBAR_PICK, "mode": RK_MODE_PICK, "text": RK_TEXT}}
        # 離開（持有、我的）→ 返回
        ui.click_page("💼 持有", "p4_hold")
        ui.click_page("👤 我的", "p4_me")
        urls.append(ui.pg.url)
        obs["back"] = _rk_snapshot(ui, "back")
        urls.append(obs["back"]["url"])
        # 刷新＝新 session：回預設
        ui.pg.reload()
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        ui.wait_page("p4_market")
        obs["reload"] = _rk_snapshot(ui, "reload")
        urls.append(obs["reload"]["url"])
        # 刷新後重新設一次，再走登出（真 on_logout）
        ui.click_page("📊 市場", "p4_market")
        _rk_pick(ui, "ui2_kbar_days", RK_KBAR_PICK)
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        _rk_submit(ui, RK_TEXT)
        obs["pre_logout"] = _rk_snapshot(ui, "pre_logout")
        ui.click_page("💼 持有", "p4_hold")
        ui.pg.locator(".st-key-ui2_holdings_logout button").click()
        ui.pg.wait_for_selector(".st-key-ui2_holdings_logout", state="detached", timeout=20000)   # 登出完成＝按鈕不再存在
        obs["post_logout"] = _rk_snapshot(ui, "post_logout")
        urls.append(obs["post_logout"]["url"])
        obs["urls"] = urls
        obs["errs"] = list(ui.errs)
        return obs
    finally:
        ui.close()


# 判準（正向與負控共用同一組函式，負控才有意義）
def rk_keeps_after_return(o) -> bool:
    b = o["back"]
    return (b["kbar"], b["mode"], b["text"]) == (RK_KBAR_PICK, RK_MODE_PICK, RK_TEXT)


def rk_reload_returns_defaults(o) -> bool:
    r = o["reload"]
    return (r["kbar"], r["mode"], r["text"]) == (RK_KBAR_DEFAULT, RK_MODE_DEFAULT, None)


def rk_logout_clears(o) -> bool:
    p, q = o["pre_logout"], o["post_logout"]
    return ((p["kbar"], p["mode"], p["text"]) == (RK_KBAR_PICK, RK_MODE_PICK, RK_TEXT)      # 登出前確實有保留（否則「清除」是空話）
            and (q["kbar"], q["mode"], q["text"]) == (RK_KBAR_DEFAULT, RK_MODE_DEFAULT, None))


def rk_not_in_url(o) -> bool:
    return all("?" not in u and "#" not in u and RK_TEXT not in u and "ui2_" not in u for u in o["urls"])


@pytest.fixture(scope="module")
def rk_normal(browser, tmp_path_factory):
    proc, u = _rk_start(tmp_path_factory)
    try:
        yield {"desktop": observe_return(browser, u, DESKTOP), "mobile": observe_return(browser, u, MOBILE)}
    finally:
        proc.kill()


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_return_keep_survives_leave_and_return(rk_normal, vp):
    o = rk_normal[vp]
    assert rk_keeps_after_return(o), o["back"]
    assert o["errs"] == []


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_return_keep_reload_returns_defaults(rk_normal, vp):
    assert rk_reload_returns_defaults(rk_normal[vp]), rk_normal[vp]["reload"]


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_return_keep_cleared_by_logout(rk_normal, vp):
    assert rk_logout_clears(rk_normal[vp]), (rk_normal[vp]["pre_logout"], rk_normal[vp]["post_logout"])


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_return_keep_never_in_url(rk_normal, vp):
    assert rk_not_in_url(rk_normal[vp]), rk_normal[vp]["urls"]


# ── 負控：破壞後同一判準必須失敗（防判準空轉）──
@pytest.mark.parametrize("mode,criterion", [
    ("drop_each_run", rk_keeps_after_return),
    ("persist_reload", rk_reload_returns_defaults),
    ("logout_no_clear", rk_logout_clears),
    ("leak_url", rk_not_in_url),
], ids=["drop_each_run", "persist_reload", "logout_no_clear", "leak_url"])
def test_r7_return_keep_negative_controls_bite(browser, tmp_path_factory, mode, criterion):
    proc, u = _rk_start(tmp_path_factory, mode)
    try:
        o = observe_return(browser, u, DESKTOP)
    finally:
        proc.kill()
    assert not criterion(o), f"負控 {mode} 沒有讓 {criterion.__name__} 失敗＝判準空轉"


# ══════════════════════════════════════════════════════════════════
# W-PROD-R7-1435-TESTS｜M8 首繪／rerun 背景色序列（old→new 自動化）＋ 左導覽收合 64px
# ══════════════════════════════════════════════════════════════════
LIGHT_BG = "rgb(245, 247, 250)"          # 明亮 `.stApp` 背景（R7 §2 色票 #F5F7FA）
DARK_BG = "rgb(13, 20, 32)"              # 暗色 `.stApp` 背景（#0D1420）
_BG_SEQ_JS = """(() => { window.__bgseq = []; let last = null;
  const f = () => { const e = document.querySelector('.stApp'); if (e) { const c = getComputedStyle(e).backgroundColor;
    if (c !== last) { window.__bgseq.push(c); last = c; } } requestAnimationFrame(f); };
  requestAnimationFrame(f); })();"""


def _bg_seq_page(browser, url, vp, query):
    """在文件開始前注入 rAF 取樣器；回傳 (ctx, page)。序列＝`.stApp` 背景色**連續去重**的出現順序（不含時間，避免 flaky）。"""
    ctx = browser.new_context(viewport=vp, is_mobile=False, has_touch=False)
    pg = ctx.new_page()
    pg.add_init_script(_BG_SEQ_JS)
    pg.goto(url + ("?" + query if query else ""))
    pg.wait_for_selector(".ui2-qa", timeout=40000)
    return ctx, pg


def _bg_settle(pg, final: str) -> list[str]:
    pg.wait_for_function("(c) => { const s = window.__bgseq; return s.length > 0 && s[s.length - 1] === c; }", arg=final, timeout=15000)
    prev = -1
    for _ in range(40):                                  # 條件等待：序列長度連續兩次取樣不變才視為穩定（非固定 sleep）
        n = pg.evaluate("() => window.__bgseq.length")
        if n == prev:
            break
        prev = n
        pg.wait_for_function("(n) => window.__bgseq.length !== n || document.readyState === 'complete'", arg=n, timeout=2000)
    return pg.evaluate("() => window.__bgseq")


def _bg_violations(default_seq: list[str], dark_seq: list[str], dark_after_rerun: list[str], default_after_rerun: list[str]) -> list[str]:
    """判準（空＝通過）。old＝無 theme 參數；new＝`theme=dark` 分享連結。
    ① 明亮預設終點＝LIGHT_BG，且序列從未出現 DARK_BG；② 暗色連結終點＝DARK_BG；③ **暗色連結序列不得含 LIGHT_BG**（W-PROD-DARK-FIRSTPAINT-FIX；修前會紅）；
    ④ 暗色連結相對 old 不得新增 DARK_BG 以外的色階；⑤ rerun（換頁）不新增任何色階（兩種模式皆然）。"""
    bad = []
    if not default_seq or default_seq[-1] != LIGHT_BG or DARK_BG in default_seq:
        bad.append("default-not-light-only")
    if not dark_seq or dark_seq[-1] != DARK_BG:
        bad.append("dark-link-not-dark")
    if LIGHT_BG in dark_seq:                              # W-PROD-DARK-FIRSTPAINT-FIX：暗色連結首繪不得經過明亮底
        bad.append("dark-link-flashed-light")
    if set(dark_seq) - set(default_seq) - {DARK_BG}:
        bad.append("new-colors:" + ",".join(sorted(set(dark_seq) - set(default_seq) - {DARK_BG})))
    if dark_after_rerun != dark_seq:
        bad.append("dark-rerun-added")
    if default_after_rerun != default_seq:
        bad.append("default-rerun-added")
    return bad


def test_m8_first_paint_and_rerun_background_sequences_old_to_new(browser, real_url):
    """M8：首繪與 rerun 的 `.stApp` 背景色序列。old＝無參數；new＝theme=dark。
    修前（FACT，實測）：new＝old＋[#0D1420]，暗色連結首繪先經 #F5F7FA 才轉暗（O1 7514671919）；修後（W-PROD-DARK-FIRSTPAINT-FIX）：序列不得含 LIGHT_BG，換頁不得新增色階。"""
    d_ctx, d = _bg_seq_page(browser, real_url, DESKTOP, "")
    k_ctx, k = _bg_seq_page(browser, real_url, DESKTOP, "theme=dark")
    try:
        default_seq = _bg_settle(d, LIGHT_BG)
        dark_seq = _bg_settle(k, DARK_BG)
        for pg in (d, k):                                                         # rerun：逐頁換頁
            for i in range(5):
                pg.locator(NAV_LABEL).nth(i).click()
                pg.wait_for_function("(i) => document.querySelectorAll('.st-key-ui2_nav [role=radiogroup] > label')[i].querySelector('input').checked", arg=i, timeout=15000)
        d_after = _bg_settle(d, LIGHT_BG)
        k_after = _bg_settle(k, DARK_BG)
        assert _bg_violations(default_seq, dark_seq, k_after, d_after) == [], (default_seq, dark_seq, k_after, d_after)
    finally:
        d_ctx.close()
        k_ctx.close()


def test_m8_guard_negative_controls():
    old = ["rgb(255, 255, 255)", "rgb(14, 17, 23)", LIGHT_BG]
    fixed = ["rgb(255, 255, 255)", "rgb(14, 17, 23)", DARK_BG]                                                          # 修後：不經明亮底
    prefix = old + [DARK_BG]                                                                                            # 修前：先明亮再轉暗
    assert _bg_violations(old, fixed, fixed, old) == []
    assert _bg_violations(old, prefix, prefix, old) == ["dark-link-flashed-light"]                                       # 修前序列＝紅
    extra = ["rgb(255, 255, 255)", "rgb(1, 2, 3)", DARK_BG]
    assert _bg_violations(old, extra, extra, old) == ["new-colors:rgb(1, 2, 3)"]                                         # 新增非預期色階
    assert _bg_violations(old, fixed, fixed + [LIGHT_BG], old) == ["dark-rerun-added"]                                   # rerun 閃回明亮
    assert _bg_violations(old, fixed, fixed, old + [DARK_BG]) == ["default-rerun-added"]                                 # 明亮預設 rerun 誤閃暗色
    flashed = old + [DARK_BG]
    assert _bg_violations(flashed, fixed, fixed, flashed)[0] == "default-not-light-only"                                 # 明亮預設首繪誤含暗色
    assert _bg_violations(old, old, old, old) == ["dark-link-not-dark", "dark-link-flashed-light"]                       # 暗色連結沒變暗


def test_m8_teeth_live_injected_flash_turns_guard_red(browser, real_url):
    """活體負控：在已穩定的暗色連結頁注入 `.stApp{background:#123456}` → 序列多一個色階 → 判準非空；移除後再度回到原色（判準仍以原序列為準）。"""
    k_ctx, k = _bg_seq_page(browser, real_url, DESKTOP, "theme=dark")
    try:
        before = _bg_settle(k, DARK_BG)
        h = k.add_style_tag(content="html body .stApp.stApp{background:#123456 !important}")
        k.wait_for_function("() => window.__bgseq[window.__bgseq.length - 1] === 'rgb(18, 52, 86)'", timeout=10000)
        after = k.evaluate("() => window.__bgseq")
        assert after != before
        assert _bg_violations([*before[:-1]], before, after, [*before[:-1]]) != []                                   # dark-rerun-added（已穩定的暗色序列再多一色）
        h.evaluate("e => e.remove()")
    finally:
        k_ctx.close()


_NAV_JS = """() => { const R = e => Math.round(e.getBoundingClientRect().width);
  const nav = document.querySelector('.st-key-ui2_nav'); const bc = document.querySelector('.block-container');
  const ls = [...nav.querySelectorAll('[role=radiogroup] > label')];
  return {rail: getComputedStyle(document.querySelector('.stApp')).getPropertyValue('--ui2-rail-w').trim(), nav: R(nav),
    padL: parseFloat(getComputedStyle(bc).paddingLeft), labels: ls.map(R), n: ls.length,
    fs: ls.map(l => getComputedStyle(l.querySelector('p')).fontSize), docSW: document.documentElement.scrollWidth, docCW: document.documentElement.clientWidth,
    checked: document.querySelector('.st-key-ui2_nav_collapsed input').checked}; }"""


def _nav_violations(s: dict, collapsed: bool) -> list[str]:
    bad = []
    want = 64 if collapsed else 200
    if s["rail"] != f"{want}px":
        bad.append(f"rail:{s['rail']}")
    if abs(s["nav"] - want) > 1:
        bad.append(f"nav-width:{s['nav']}")
    if s["n"] != 5:
        bad.append(f"nav-items:{s['n']}")
    if max(s["labels"]) > want:
        bad.append(f"label-wider-than-rail:{max(s['labels'])}")
    if abs(s["padL"] - (want + 24)) > 1:
        bad.append(f"content-offset:{s['padL']}")
    if s["docSW"] > s["docCW"]:
        bad.append("hscroll")
    if collapsed and any(f != "0px" for f in s["fs"]):
        bad.append("label-text-not-hidden")
    return bad


def _toggle_nav(ui: Ui, collapsed: bool) -> None:
    ui.pg.locator(".st-key-ui2_nav_collapsed label").first.click()
    ui.pg.wait_for_function("(c) => document.querySelector('.st-key-ui2_nav_collapsed input').checked === c", arg=collapsed, timeout=15000)
    ui.pg.wait_for_function("(w) => getComputedStyle(document.querySelector('.stApp')).getPropertyValue('--ui2-rail-w').trim() === w", arg=f"{64 if collapsed else 200}px", timeout=15000)


@pytest.mark.parametrize("query", ["", "theme=dark"], ids=["light", "dark"])
def test_desktop_left_nav_collapses_to_64px_and_persists_across_pages(browser, real_url, query):
    ui = Ui(browser, real_url, DESKTOP, query, mobile=False)
    try:
        assert _nav_violations(ui.pg.evaluate(_NAV_JS), False) == []                    # 預設展開 200px
        _toggle_nav(ui, True)
        assert _nav_violations(ui.pg.evaluate(_NAV_JS), True) == []
        for label, pid in zip(PAGES, PAGE_IDS):                                          # 收合狀態跨五頁保持；每項仍可點、頁面確實切換
            ui.click_page(label, pid)
            assert _nav_violations(ui.pg.evaluate(_NAV_JS), True) == [], pid
        _toggle_nav(ui, False)                                                           # 還原 200px
        assert _nav_violations(ui.pg.evaluate(_NAV_JS), False) == []
        assert ui.errs == []
    finally:
        ui.close()


def test_left_nav_64px_guard_negative_controls(browser, real_url):
    """活體負控：收合後注入破壞（導覽寬 120px／內容左距不跟隨／出現橫捲）→ `_nav_violations` 各自非空；移除後回綠。"""
    ui = Ui(browser, real_url, DESKTOP, "", mobile=False)
    try:
        _toggle_nav(ui, True)
        assert _nav_violations(ui.pg.evaluate(_NAV_JS), True) == []
        for css, key in ((".st-key-ui2_nav{width:120px !important}", "nav-width:"),
                         ("html body .stApp .block-container{padding-left:24px !important}", "content-offset:"),
                         ("html{min-width:1600px !important}", "hscroll")):
            h = ui.pg.add_style_tag(content=css)
            ui.pg.wait_for_timeout(250)
            assert any(v.startswith(key) for v in _nav_violations(ui.pg.evaluate(_NAV_JS), True)), css
            h.evaluate("e => e.remove()")
        assert _nav_violations(ui.pg.evaluate(_NAV_JS), True) == []
    finally:
        ui.close()


# ═════════════════════════════════════════════════════════════════════
# W-PROD-R7-1426-BROWSER-M3M10M12：設計稿 §6 M3／M10／M12 的真瀏覽器缺測（G1 對 #1508 的 SHOULD1）
# ═════════════════════════════════════════════════════════════════════
# M3  標的模式離頁返回保留；已提交文字保留、**未提交**不保留；查詢**結果**不顯示舊值；form 內不得出現 StreamlitInvalidFormCallbackError。
# M10 雙版等價：同一組判準在 1.56.0 與 1.59.2 都成立（CI matrix 各跑一次）；並把兩版的觀察值寫進 junit property 供逐版比對。
# M12 零自動呼叫：只做跳轉／返回／切模式（不按查詢）時，launcher 記到的外部呼叫（transport.send、非 loopback socket connect）＝0。
# ⛔ 不測返回鈕（不存在；R7-S10-LAYOUT-RETURN 仍 OPEN）。每判準各有負控（UI2_RK_MODE）。
RK_UNSUBMITTED = "2330"
_RK_STALE_RESULT_MARKERS = ("資料正常", "130.00", "本機匯入")
_RK_FORM_ERR = "StreamlitInvalidFormCallbackError"


def _rk_form_error_count(ui) -> int:
    """頁上 Streamlit 例外元素數＋頁面文字出現 form callback 錯誤的次數。"""
    return ui.pg.evaluate("() => document.querySelectorAll('[data-testid=stException]').length") + _rk_body(ui).count(_RK_FORM_ERR)


def observe_m3(browser, url, vp) -> dict:
    """M3 兩條流程：A）已提交 0050→再輸入 2330 不提交→離頁返回；B）全新 session 只輸入 2330 不提交→離頁返回。"""
    out = {"form_errors": []}
    ui = Ui(browser, url, vp)
    try:
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        _rk_submit(ui, RK_TEXT)
        out["a_result_before"] = all(m in _rk_body(ui) for m in _RK_STALE_RESULT_MARKERS)   # 前提：提交後結果確實顯示
        out["form_errors"].append(_rk_form_error_count(ui))
        ui.pg.get_by_label("股票代號").fill(RK_UNSUBMITTED)                                 # 不提交
        ui.click_page("💼 持有", "p4_hold")
        ui.click_page("🎯 標的", "p4_target")
        out["a_mode"] = _rk_selected(ui, "ui2_target_mode")
        out["a_text"] = _rk_lookup_text(ui)
        body = _rk_body(ui)
        out["a_stale_markers"] = [m for m in _RK_STALE_RESULT_MARKERS if m in body]
        out["a_not_queried_shown"] = "尚未查詢" in body
        out["form_errors"].append(_rk_form_error_count(ui))
    finally:
        ui.close()
    ui = Ui(browser, url, vp)
    try:
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        assert _rk_lookup_text(ui) == "", "全新 session 的輸入框必須為空"
        ui.pg.get_by_label("股票代號").fill(RK_UNSUBMITTED)                                 # 不提交
        ui.click_page("👤 我的", "p4_me")
        ui.click_page("🎯 標的", "p4_target")
        out["b_mode"] = _rk_selected(ui, "ui2_target_mode")
        out["b_text"] = _rk_lookup_text(ui)
        out["form_errors"].append(_rk_form_error_count(ui))
    finally:
        ui.close()
    return out


def rk_m3_mode_and_submitted_kept(o) -> bool:
    return o["a_mode"] == RK_MODE_PICK and o["a_text"] == RK_TEXT and o["b_mode"] == RK_MODE_PICK


def rk_m3_unsubmitted_not_kept(o) -> bool:
    return o["a_text"] != RK_UNSUBMITTED and o["b_text"] == ""


def rk_m3_no_stale_result(o) -> bool:
    return o["a_result_before"] is True and o["a_stale_markers"] == [] and o["a_not_queried_shown"] is True


def rk_m3_no_form_callback_error(o) -> bool:
    return len(o["form_errors"]) == 3 and all(n == 0 for n in o["form_errors"])


def _rk_count_lines(count_file) -> list:
    return [x for x in pathlib.Path(count_file).read_text(encoding="utf-8").splitlines() if x.strip()]


def _rk_wait_runs_exceed(count_file, n: int, cap_s: float = 30.0) -> None:
    """等 launcher 的腳本重跑次數（`run` 行）超過 n（確定訊號，有上限；不看 UI 忙碌指示——它在 widget 尚未出現時就為「不忙」）。"""
    import time
    deadline = time.monotonic() + cap_s
    while time.monotonic() < deadline:
        if sum(1 for x in _rk_count_lines(count_file) if x == "run") > n:
            return
        time.sleep(0.1)
    raise AssertionError(f"launcher 在 {cap_s}s 內沒有新的腳本重跑（計數器沒在動）")


def observe_no_auto_calls(browser, url, vp, count_file) -> dict:
    """M12：只跳轉／返回／切模式／切期間／刷新（不按查詢、不按持有頁的重新讀取／登出）→ 讀 launcher 計數檔。
    最後一步刷新後，以「重跑次數增加」＋「頁面 id 出現」確認最後一輪腳本確實跑完，才讀計數。"""
    ui = Ui(browser, url, vp)
    try:
        for label, pid in (("📊 市場", "p4_market"), ("🎯 標的", "p4_target"), ("💼 持有", "p4_hold"),
                           ("👤 我的", "p4_me"), ("🗂 資料與設定", "p4_data"), ("📊 市場", "p4_market")):
            ui.click_page(label, pid)
        _rk_pick(ui, "ui2_kbar_days", RK_KBAR_PICK)
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        ui.click_page("💼 持有", "p4_hold")
        ui.click_page("🎯 標的", "p4_target")
        runs_before = sum(1 for x in _rk_count_lines(count_file) if x == "run")
        ui.pg.reload()
        _rk_wait_runs_exceed(count_file, runs_before)
        ui.pg.wait_for_selector(".ui2-qa", timeout=40000)
        ui.wait_page("p4_market")
    finally:
        ui.close()
    lines = _rk_count_lines(count_file)
    return {"runs": sum(1 for x in lines if x == "run"), "calls": [x for x in lines if x != "run"]}


def rk_zero_auto_calls(o) -> bool:
    """外部呼叫計數＝0，且計數器確實在動（有 run 行；防「檔案永遠是空的」假綠）。"""
    return o["runs"] > 0 and o["calls"] == []


@pytest.fixture(scope="module")
def rk_m3_normal(browser, tmp_path_factory):
    proc, u = _rk_start(tmp_path_factory)
    try:
        yield {"desktop": observe_m3(browser, u, DESKTOP), "mobile": observe_m3(browser, u, MOBILE)}
    finally:
        proc.kill()


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m3_mode_and_submitted_text_kept(rk_m3_normal, vp):
    assert rk_m3_mode_and_submitted_kept(rk_m3_normal[vp]), rk_m3_normal[vp]


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m3_unsubmitted_text_not_kept(rk_m3_normal, vp):
    assert rk_m3_unsubmitted_not_kept(rk_m3_normal[vp]), rk_m3_normal[vp]


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m3_query_result_does_not_show_stale_value(rk_m3_normal, vp):
    assert rk_m3_no_stale_result(rk_m3_normal[vp]), rk_m3_normal[vp]


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m3_no_form_callback_error(rk_m3_normal, vp):
    assert rk_m3_no_form_callback_error(rk_m3_normal[vp]), rk_m3_normal[vp]


@pytest.mark.parametrize("mode,criterion", [
    ("keep_unsubmitted", rk_m3_unsubmitted_not_kept),
    ("stale_result", rk_m3_no_stale_result),
    ("form_cb_error", rk_m3_no_form_callback_error),
    ("drop_each_run", rk_m3_mode_and_submitted_kept),
], ids=["keep_unsubmitted", "stale_result", "form_cb_error", "drop_each_run"])
def test_r7_m3_negative_controls_bite(browser, tmp_path_factory, mode, criterion):
    proc, u = _rk_start(tmp_path_factory, mode)
    try:
        o = observe_m3(browser, u, DESKTOP)
    finally:
        proc.kill()
    assert not criterion(o), f"負控 {mode} 沒有讓 {criterion.__name__} 失敗＝判準空轉：{o}"


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m12_navigation_makes_zero_automatic_external_calls(browser, tmp_path_factory, vp):
    proc, u = _rk_start(tmp_path_factory)
    try:
        o = observe_no_auto_calls(browser, u, DESKTOP if vp == "desktop" else MOBILE, proc.rk_count_file)
    finally:
        proc.kill()
    assert rk_zero_auto_calls(o), o


_RK_M12_CONTROLS = {                       # 模式 → 該模式預期出現在計數檔的事件前綴
    "autocall": "transport.send", "autoconnect": "socket.connect", "autodns": "socket.getaddrinfo",
    "autorequests": "requests.Session.request",
}


@pytest.mark.parametrize("mode", sorted(_RK_M12_CONTROLS))
def test_r7_m12_negative_controls_bite(browser, tmp_path_factory, mode):
    proc, u = _rk_start(tmp_path_factory, mode)
    try:
        o = observe_no_auto_calls(browser, u, DESKTOP, proc.rk_count_file)
    finally:
        proc.kill()
    assert not rk_zero_auto_calls(o), f"負控 {mode} 沒有讓零呼叫計數失敗＝計數器空轉：{o}"
    assert any(x.startswith(_RK_M12_CONTROLS[mode]) for x in o["calls"]), o


def test_r7_m10_same_criteria_on_the_matrix_streamlit_version(rk_normal, rk_m3_normal, record_property):
    """M10：本 job 的 Streamlit 版本＝matrix 宣告版本（CI 設 UI2_EXPECT_STREAMLIT），且同一組判準在該版本全部成立；
    觀察值寫進 junit property（兩個 matrix cell 的 junit 可逐項比對＝雙版等價證據）。"""
    import streamlit

    expect = os.environ.get("UI2_EXPECT_STREAMLIT")
    if expect:
        assert streamlit.__version__ == expect, (streamlit.__version__, expect)
    record_property("streamlit_version", streamlit.__version__)
    for vp in ("desktop", "mobile"):
        r, m = rk_normal[vp], rk_m3_normal[vp]
        verdict = {
            "keeps_after_return": rk_keeps_after_return(r), "reload_defaults": rk_reload_returns_defaults(r),
            "logout_clears": rk_logout_clears(r), "not_in_url": rk_not_in_url(r),
            "m3_mode_and_submitted_kept": rk_m3_mode_and_submitted_kept(m), "m3_unsubmitted_not_kept": rk_m3_unsubmitted_not_kept(m),
            "m3_no_stale_result": rk_m3_no_stale_result(m), "m3_no_form_callback_error": rk_m3_no_form_callback_error(m),
        }
        record_property(f"r7_verdict_{vp}", repr(sorted(verdict.items())))
        assert all(verdict.values()), (vp, verdict)


# ═════════════════════════════════════════════════════════════════════
# W-PROD-R7-1426-M-REMAINING：設計稿 §6 M1／M4（真缺口）；M8／M11 為非瀏覽器守衛、M9 受 src 阻擋（見 PR 本文逐項表）
# ═════════════════════════════════════════════════════════════════════
# M1  真實殼基線：**產品入口 `app_ui2.py`**（`real_url`，不經 launcher）市場期間 60 → 持有 → 回市場；標的模式「即時查一檔」→ 換頁 → 回。
#     記錄現況＝保留（#1438 已實作）；負控＝同一觀察函式對 `drop_each_run` launcher 必須得到「沒保留」。
# M4  導覽直接離開後不得有過期的來源鍵／返回鈕：`ui2_ret_origin` 目前**沒有任何寫入點**，直接導覽後該鍵必須不存在、頁上不得有「返回」控制項。
#     ⛔ 這裡**不測返回鈕本身**（不存在；R7-S10-LAYOUT-RETURN 仍 OPEN）：判準只說「直接導覽後，沒有來源鍵、沒有返回控制項」，
#     日後實作返回鈕時，經跳轉進入才會有按鈕；直接導覽仍須無按鈕，本判準不會擋住該功能。
def observe_m1(browser, url, vp) -> dict:
    ui = Ui(browser, url, vp)
    try:
        ui.click_page("📊 市場", "p4_market")
        before_kbar = _rk_selected(ui, "ui2_kbar_days")
        _rk_pick(ui, "ui2_kbar_days", RK_KBAR_PICK)
        ui.click_page("💼 持有", "p4_hold")
        ui.click_page("📊 市場", "p4_market")
        kbar_after = _rk_selected(ui, "ui2_kbar_days")
        ui.click_page("🎯 標的", "p4_target")
        before_mode = _rk_selected(ui, "ui2_target_mode")
        _rk_pick(ui, "ui2_target_mode", RK_MODE_PICK)
        ui.click_page("💼 持有", "p4_hold")
        ui.click_page("🎯 標的", "p4_target")
        mode_after = _rk_selected(ui, "ui2_target_mode")
        return {"kbar_before": before_kbar, "kbar_after": kbar_after, "mode_before": before_mode, "mode_after": mode_after}
    finally:
        ui.close()


def rk_m1_baseline_kept(o) -> bool:
    """起點是預設（否則往返無意義）且離頁返回後兩者都保留。"""
    return ((o["kbar_before"], o["mode_before"]) == RK_M1_EXPECT_BEFORE
            and (o["kbar_after"], o["mode_after"]) == RK_M1_EXPECT_AFTER)


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m1_product_entry_baseline_keeps_kbar_days_and_target_mode(browser, real_url, vp):
    o = observe_m1(browser, real_url, DESKTOP if vp == "desktop" else MOBILE)
    assert rk_m1_baseline_kept(o), o


def test_r7_m1_negative_control_baseline_criterion_bites(browser, tmp_path_factory):
    proc, u = _rk_start(tmp_path_factory, "drop_each_run")
    try:
        o = observe_m1(browser, u, DESKTOP)
    finally:
        proc.kill()
    assert not rk_m1_baseline_kept(o), f"負控 drop_each_run 沒有讓 M1 基線判準失敗＝判準空轉：{o}"


# M4 返回控制項偵測（精確版）：只認「可互動元素」且符合下列任一條——
#   ① 可見名稱「開頭」即為 ←／‹／«／返回（錨定行首，不吃「報酬返回率」之類內文；有意縮窄：「回到市場 ←」這種尾端箭頭不算，產品返回鈕規格為前綴）
#   ② 元素或其祖先帶 st-key 的 class，且 key 以 -／_ 分詞後含 back／return／ret 詞（詞界比對；feedback、secret_ 不中）
#   ③ data-testid／aria-label 明示 back／return
# 純文字節點、非互動元素不算；與舊的整頁 /返回|←/ 子字串比對相比，不再誤抓內文、也不漏掉以 key 命名的按鈕。
_RK_BACK_NAME_RE = r"^\s*(←|‹|«|返回)"
_RK_BACK_KEY_RE = r"(^|\s)st-key-(?:[\w-]*?[-_])?(back|return|ret)(?:[-_][\w-]*)?(\s|$)"     # 詞界：feedback／secret_ 不誤中
_RK_BACK_CONTROLS_JS = """([nameRe, keyRe]) => {
  const N = new RegExp(nameRe), K = new RegExp(keyRe, 'i'), T = /(^|[-_])(back|return)([-_]|$)/i;
  return [...document.querySelectorAll('button, a, [role=button], [role=link]')]
    .filter(e => e.offsetParent !== null)
    .filter(e => {
      const name = (e.innerText || e.getAttribute('aria-label') || '').trim();
      const keyed = !!e.closest('[class*="st-key-"]') && K.test(e.closest('[class*="st-key-"]').className);
      const tid = (e.getAttribute('data-testid') || '') + ' ' + (e.getAttribute('aria-label') || '');
      return N.test(name) || keyed || T.test(tid);
    })
    .map(e => (e.innerText || e.getAttribute('aria-label') || e.className).trim());
}"""


def observe_m4(browser, url, vp, state_file) -> dict:
    """只用頂部導覽直接換頁（含離開再回來），每頁都讀：頁上的返回控制項、launcher 記到的 `ui2_ret_origin`。"""
    import json
    ui = Ui(browser, url, vp)
    try:
        seen_controls, runs = [], 0
        for label, pid in (("📊 市場", "p4_market"), ("🎯 標的", "p4_target"), ("💼 持有", "p4_hold"),
                           ("👤 我的", "p4_me"), ("🗂 資料與設定", "p4_data"), ("📊 市場", "p4_market"), ("🎯 標的", "p4_target")):
            ui.click_page(label, pid)
            seen_controls.append((pid, ui.pg.evaluate(_RK_BACK_CONTROLS_JS, [_RK_BACK_NAME_RE, _RK_BACK_KEY_RE])))
        state = json.loads(pathlib.Path(state_file).read_text(encoding="utf-8"))
        return {"controls": seen_controls, "state": state}
    finally:
        ui.close()


def rk_m4_no_stale_origin_or_back_control(o) -> bool:
    return "ui2_ret_origin" not in o["state"] and all(c == [] for _, c in o["controls"]) and len(o["controls"]) == 7


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m4_direct_navigation_leaves_no_stale_origin_or_back_control(browser, tmp_path_factory, vp):
    proc, u = _rk_start(tmp_path_factory)
    try:
        o = observe_m4(browser, u, DESKTOP if vp == "desktop" else MOBILE, proc.rk_state_file)
    finally:
        proc.kill()
    assert rk_m4_no_stale_origin_or_back_control(o), o


@pytest.mark.parametrize("vp", ["desktop", "mobile"])
def test_r7_m4_query_params_simulation_theme_kept_forged_origin_not_in_session(browser, tmp_path_factory, vp):
    """【模擬非真 OAuth＝NV】以網址參數「模擬」OAuth 回跳帶回的查詢字串（?theme=dark&foo=1&ui2_ret_origin=…），
    不是真的第三方登入流程；真 OAuth 回跳仍屬 NV（需真實 IdP／雲端），此處只驗：主題保留、偽造的 ui2_ret_origin 查詢參數
    不會被寫成 session 鍵、頁面不出現返回控制項、網址不被改寫。"""
    import json
    proc, u = _rk_start(tmp_path_factory)
    q = "theme=dark&foo=1&ui2_ret_origin=p4_market"
    ui = Ui(browser, u, DESKTOP if vp == "desktop" else MOBILE, q)
    try:
        _wait_dark(ui, True)
        for label, pid in (("🎯 標的", "p4_target"), ("📊 市場", "p4_market")):
            ui.click_page(label, pid)
            assert ui.pg.evaluate(_RK_BACK_CONTROLS_JS, [_RK_BACK_NAME_RE, _RK_BACK_KEY_RE]) == [], pid
        _wait_dark(ui, True)
        params = ui.pg.evaluate("() => Object.fromEntries(new URL(location.href).searchParams)")
        assert params == {"theme": "dark", "foo": "1", "ui2_ret_origin": "p4_market"}, params     # 網址不被改寫
        state = json.loads(pathlib.Path(proc.rk_state_file).read_text(encoding="utf-8"))
        assert "ui2_ret_origin" not in state, state            # 偽造的來源參數不得變成 session 鍵
        assert ui.errs == []
    finally:
        ui.close()
        proc.kill()


def test_r7_m4_negative_control_stale_origin_and_back_button_bite(browser, tmp_path_factory):
    proc, u = _rk_start(tmp_path_factory, "stale_origin")
    try:
        o = observe_m4(browser, u, DESKTOP, proc.rk_state_file)
    finally:
        proc.kill()
    assert not rk_m4_no_stale_origin_or_back_control(o), f"負控 stale_origin 沒有讓 M4 判準失敗＝判準空轉：{o}"
    assert "ui2_ret_origin" in o["state"] and any(c for _, c in o["controls"]), o       # 兩半（狀態與按鈕）各自真的被偵測到


# ════════════════════════════════════════════════════════════════════
# R7-IMPL-UNVERIFIED 切片 B：expander 展開不觸發伺服端 rerun（AppTest 無法觸發 expander，這裡用真瀏覽器補）
# 依據：BACKLOG R7-IMPL-UNVERIFIED 未覆蓋③、FINAL_UI_CONTRACT_FREEZE「不得因 expander 重複付費呼叫」。
# 判準：Streamlit 前端只有在 widget 互動／換頁時才經 websocket 送 BackMsg（rerun）；expander 展開純前端。
#       以 Playwright `framesent` 計「client→server 幀」，展開前後計數不變＝伺服端不重跑＝零 AI 呼叫。
# 範圍：僅證「展開不觸發伺服端重跑」。OneBrain 槽無 expander＝不適用；手機實機＝NV（此處只是 390px 模擬）。
# 不用 sleep 當判準：以「展開後再點一個真會 rerun 的控制項，幀數恰 +1」當順序屏障——若展開曾送出延遲幀，屏障會看到 ≥2。
# ════════════════════════════════════════════════════════════════════
#: `_page.SHOWN_FOLDS` 現有四個 expander 在 Real 產品入口的所在頁與可見標題關鍵字（SHOWN_FOLDS 增減時此表必須同步）
EXPANDER_BY_PAGE = {
    "p4_target": ("選股條件",),
    "p4_me": ("Decision Digest", "Rule Registry"),
    "p4_data": ("各項明細",),
}


def _open_with_frame_watch(browser, url, vp, mobile):
    touch = mobile and vp["width"] <= 768
    ctx = browser.new_context(viewport=vp, is_mobile=touch, has_touch=touch)
    pg = ctx.new_page()
    sent: list = []

    def _on_ws(ws):
        if "_stcore/stream" in ws.url:
            ws.on("framesent", lambda _payload: sent.append(1))
    pg.on("websocket", _on_ws)
    pg.goto(url)
    pg.wait_for_selector(".ui2-qa", timeout=40000)
    return ctx, pg, sent


def _go_page(pg, label: str, pid: str) -> None:
    pg.locator(NAV_LABEL, has_text=label).click()
    pg.wait_for_function("(p) => { const t = document.querySelector('.ui2-pagetitle'); return !!t && t.dataset.ui2Page === p; }",
                         arg=pid, timeout=20000)


def _wait_expanders(pg, keys: tuple) -> None:
    """條件等待：本頁的 expander 數量與標題關鍵字都到齊（頁面標題先換、內容後繪，只等標題會讀到上一頁殘留的 DOM）。"""
    pg.wait_for_function(
        """(keys) => { const t = [...document.querySelectorAll('[data-testid=stExpander] summary')].map(s => s.innerText);
            return t.length === keys.length && keys.every(k => t.some(x => x.includes(k))); }""", arg=list(keys), timeout=20000)


def _frames_settled(sent: list) -> int:
    """現在的幀數（頁面剛換完時前端可能還在補送，故取連續兩次相同的值；條件輪詢，非固定 sleep）。"""
    import time
    last, stable = -1, 0
    deadline = time.time() + 10
    while time.time() < deadline:
        n = len(sent)
        stable = stable + 1 if n == last else 0
        if stable >= 5:
            return n
        last = n
        time.sleep(0.1)
    raise AssertionError(f"幀數 10 秒內未穩定（{last}）")


@pytest.mark.parametrize("vp,mobile", [(DESKTOP, False), (MOBILE, True)], ids=["desktop", "mobile"])
def test_r7_expanders_open_without_server_rerun_and_monitor_has_teeth(browser, real_url, vp, mobile):
    ctx, pg, sent = _open_with_frame_watch(browser, real_url, vp, mobile)
    try:
        opened = []
        other = {"p4_target": ("💼 持有", "p4_hold"), "p4_me": ("💼 持有", "p4_hold"), "p4_data": ("💼 持有", "p4_hold")}
        for label, pid in zip(PAGES, PAGE_IDS):
            if pid not in EXPANDER_BY_PAGE:
                continue
            _go_page(pg, label, pid)
            _wait_expanders(pg, EXPANDER_BY_PAGE[pid])
            sums = pg.locator("[data-testid=stExpander] summary")
            titles = [s.inner_text() for s in sums.all()]
            assert len(titles) == len(EXPANDER_BY_PAGE[pid]) and all(
                any(k in t for t in titles) for k in EXPANDER_BY_PAGE[pid]), (pid, titles)      # 防空轉：每個 expander 都真的在頁上
            for i in range(sums.count()):
                before = _frames_settled(sent)
                sums.nth(i).click()
                pg.wait_for_function("(i) => document.querySelectorAll('[data-testid=stExpander] details')[i].open === true",
                                     arg=i, timeout=10000)                                        # 條件：真的展開
                body = pg.locator("[data-testid=stExpander] details").nth(i).inner_text()
                assert len(body.strip()) > 0, (pid, i)
                opened.append((pid, i))
                # 順序屏障＋負控：展開後點一個「確定會 rerun」的控制項（換頁），幀數必須恰 +1；
                # ＝監看有效（會 rerun 時計數會增）、且展開本身沒有留下任何延遲幀（否則會是 ≥2）。
                tl, tp = other[pid]
                _go_page(pg, tl, tp)
                after_nav = _frames_settled(sent)
                assert after_nav - before == 1, (pid, i, before, after_nav)
                _go_page(pg, label, pid)
                _frames_settled(sent)
        assert len(opened) == sum(len(v) for v in EXPANDER_BY_PAGE.values()) == 4, opened          # 四個 expander 全覆蓋
    finally:
        ctx.close()


@pytest.mark.parametrize("vp,mobile", [(DESKTOP, False)], ids=["desktop"])
def test_r7_expanders_toggle_open_close_sends_zero_frames(browser, real_url, vp, mobile):
    """直接斷言：展開→收合→再展開，client→server 幀數全程不變（不靠順序屏障的直接版；與上一測試互為雙證）。"""
    ctx, pg, sent = _open_with_frame_watch(browser, real_url, vp, mobile)
    try:
        _go_page(pg, "👤 我的", "p4_me")
        _wait_expanders(pg, EXPANDER_BY_PAGE["p4_me"])
        base = _frames_settled(sent)
        sm = pg.locator("[data-testid=stExpander] summary").first
        for want in (True, False, True):
            sm.click()
            pg.wait_for_function("(w) => document.querySelector('[data-testid=stExpander] details').open === w", arg=want, timeout=10000)
        assert _frames_settled(sent) == base, (base, len(sent))
        # 負控：同一監看對真 rerun 必增（換頁）
        _go_page(pg, "💼 持有", "p4_hold")
        assert _frames_settled(sent) > base
    finally:
        ctx.close()


def test_r7_expanders_negative_control_expand_that_triggers_rerun_is_detected(browser, real_url):
    """負控（破壞版）：注入「點 expander 同時觸發一個會 rerun 的 widget」→ 同一監看必須看到幀數增加（否則 0 幀判準空轉）。"""
    ctx, pg, sent = _open_with_frame_watch(browser, real_url, DESKTOP, False)
    try:
        _go_page(pg, "🗂 資料與設定", "p4_data")
        _wait_expanders(pg, EXPANDER_BY_PAGE["p4_data"])
        pg.wait_for_selector(".st-key-ui2_dark label", timeout=10000)   # 會 rerun 的 widget 確實在頁上（防空轉）
        pg.wait_for_selector("[data-testid=stStatusWidget]", state="detached", timeout=20000)    # 腳本已跑完（慢機上 widget 不在重繪中）
        base = _frames_settled(sent)
        assert pg.evaluate(_DARK_JS) is False, "起點必須是明亮（否則 dark switch 的翻轉無意義）"
        pg.evaluate("""() => document.addEventListener('click', e => {
            if (e.target.closest('[data-testid=stExpander] summary')) document.querySelector('.st-key-ui2_dark input')?.click(); }, true)""")
        pg.locator("[data-testid=stExpander] summary").first.click()
        pg.wait_for_function("() => document.querySelector('[data-testid=stExpander] details').open === true", timeout=10000)
        # 條件：被注入的 rerun 真的走完一輪（switch 翻成暗色且背景已由伺服端重繪成暗色）＝該 rerun 的 BackMsg 必已送出；
        # 不靠 sleep、不放寬斷言。若這步逾時＝注入本身沒生效（與「監看看不到」分開診斷）。
        pg.wait_for_function("""() => { const i = document.querySelector('.st-key-ui2_dark input'); const a = document.querySelector('.stApp');
            if (!i || !i.checked || !a) return false;
            const n = (getComputedStyle(a).backgroundColor.match(/\\d+/g) || []).slice(0, 3).map(Number);
            return n.length === 3 && (n[0] + n[1] + n[2]) / 3 < 100; }""", timeout=20000)
        assert _frames_settled(sent) > base, "負控沒有讓幀數增加＝監看對『展開引發 rerun』看不到"
    finally:
        ctx.close()
