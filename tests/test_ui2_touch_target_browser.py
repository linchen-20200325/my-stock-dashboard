"""R7 觸控目標驗收（WCAG 2.2 SC 2.5.8 Target Size (Minimum)；GPT c7553553115 末段 12/10 定案）。

判準（本檔唯一口徑）：
  * 每個目標 bbox ≥ 24×24 CSS px → 通過；
  * 未達者適用 SC 2.5.8 的「間距例外」：以其 bbox 中心畫直徑 24px 的圓，該圓**不得**與
    ① 任何其他目標的本體，② 任何其他「也未達 24」之目標的 24px 圓 相交 → 通過；
  * 44×44 只是建議值，**不是**本檔的失敗條件。
目標＝可見的互動元素最外層 bbox（button／a[href]／input／summary／內含 input 的 label／role=button|link|switch；
巢在別的候選裡的不重複計）。
元件：暗色開關、期間 radio（📊）、模式 radio（🎯）、查詢鈕（🎯 即時查一檔；本機日K launcher）、頂部導覽（五頁）。
320 與 390 寬；CI 兩版 Streamlit（1.56.0／1.59.2）皆跑（見 pr-check.yml ui2-browser 矩陣）。
負控：注入 CSS 縮小目標且貼近鄰居→必紅；單純縮小但間距足夠→仍綠（證明例外邏輯生效）；每元件至少找到預期數量的目標（防空跑）。
⛔ 不改 src；真機觸控手感＝NV（這裡只量 CSS 幾何，不是實機）。
"""
from __future__ import annotations

import math

import pytest

from tests.test_ui2_drawer_browser import PAGE_IDS, PAGES, ROOT, Ui, _rk_pick, _rk_start
from tests.ui2_browser import launch_or_fail, require_browser
from tests.ui2_viewport import measure_viewport as MV

pytestmark = pytest.mark.ui2_browser

MIN_SIZE = 24.0            # SC 2.5.8 最小目標邊長（CSS px）
RADIUS = MIN_SIZE / 2      # 例外判定圓半徑
WIDTHS = (320, 390)
VIEWPORT_H = 844

#: 元件 → (key class, 預期最少目標數)。數量不足＝找不到元件＝防空跑紅燈。
COMPONENTS = {
    "暗色開關": ("st-key-ui2_dark", 1),
    "期間 radio": ("st-key-ui2_kbar_days", 2),
    "模式 radio": ("st-key-ui2_target_mode", 2),
    "頂部導覽": ("st-key-ui2_page", 5),
}
QUERY_BUTTON = "查詢鈕"

# ── 純幾何（無瀏覽器；單元測試直接驗） ─────────────────────────────────────────────────────────


def _undersized(t: dict) -> bool:
    return t["w"] < MIN_SIZE or t["h"] < MIN_SIZE


def _center(t: dict) -> tuple[float, float]:
    return t["x"] + t["w"] / 2, t["y"] + t["h"] / 2


def _dist_point_rect(px: float, py: float, r: dict) -> float:
    dx = max(r["x"] - px, 0.0, px - (r["x"] + r["w"]))
    dy = max(r["y"] - py, 0.0, py - (r["y"] + r["h"]))
    return math.hypot(dx, dy)


def judge(target: dict, others: list[dict]) -> dict:
    """回 {verdict: 'size'|'spacing'|'FAIL', slack, nearest, short_w, short_h}。
    slack＝與最近鄰的餘裕 px（≥0 不相交；<0＝相交的深度）。僅對未達 24 者計算。"""
    short_w, short_h = max(0.0, MIN_SIZE - target["w"]), max(0.0, MIN_SIZE - target["h"])
    if not _undersized(target):
        return {"verdict": "size", "slack": None, "nearest": None, "short_w": 0.0, "short_h": 0.0}
    cx, cy = _center(target)
    best_slack, best = math.inf, None
    for o in others:
        if o is target:
            continue
        slack = _dist_point_rect(cx, cy, o) - RADIUS                     # 圓 vs 對方本體
        if _undersized(o):                                                # 對方也未達：另比 24px 圓 vs 24px 圓
            ox, oy = _center(o)
            slack = min(slack, math.hypot(cx - ox, cy - oy) - MIN_SIZE)
        if slack < best_slack:
            best_slack, best = slack, o
    ok = best_slack >= 0
    return {"verdict": "spacing" if ok else "FAIL", "slack": best_slack if best else None, "nearest": best,
            "short_w": short_w, "short_h": short_h}


def _fmt(t: dict) -> str:
    return f"{t['tag']}[{t['key'] or t['t']}]{t['w']:.1f}x{t['h']:.1f}@({t['x']:.0f},{t['y']:.0f})"


def failures(targets: list[dict], component_keys: dict[str, tuple[str, int]]) -> list[str]:
    """逐元件檢查；回失敗訊息清單（空＝全過）。訊息含元件、尺寸、最近鄰與餘裕。"""
    msgs: list[str] = []
    for name, (key, need) in component_keys.items():
        mine = [t for t in targets if t["key"] == key]
        if len(mine) < need:
            msgs.append(f"{name}：只找到 {len(mine)} 個目標（預期 ≥{need}）＝防空跑")
            continue
        for t in mine:
            j = judge(t, targets)
            if j["verdict"] == "FAIL":
                n = j["nearest"]
                msgs.append(f"{name}：{_fmt(t)} 未達 24×24（差 w{j['short_w']:.1f}/h{j['short_h']:.1f}px）且 24px 圓與最近鄰相交："
                            f"{_fmt(n) if n else '-'}，餘裕 {j['slack']:.1f}px")
    return msgs


def _mk(x, y, w, h, key="k", tag="label", t="t"):
    return {"x": x, "y": y, "w": w, "h": h, "key": key, "tag": tag, "t": t}


def test_geometry_size_passes_regardless_of_neighbors():
    a, b = _mk(0, 0, 24, 24, "a"), _mk(1, 0, 40, 40, "b")
    assert judge(a, [a, b])["verdict"] == "size"


def test_geometry_undersized_with_room_passes_by_spacing_exception():
    a, b = _mk(0, 0, 20, 20, "a"), _mk(100, 0, 20, 20, "b")
    j = judge(a, [a, b])
    assert j["verdict"] == "spacing" and j["slack"] >= 0


def test_geometry_undersized_and_crowded_fails():
    a, b = _mk(0, 0, 20, 20, "a"), _mk(22, 0, 20, 20, "b")                # 圓心距 22 < 24
    j = judge(a, [a, b])
    assert j["verdict"] == "FAIL" and j["slack"] < 0 and j["nearest"] is b


def test_geometry_circle_touching_large_neighbor_body_fails_but_clear_passes():
    a = _mk(100, 100, 20, 20, "a")                                       # 圓心 (110,110)，半徑 12
    near = _mk(0, 0, 100, 100, "big")                                     # 本體右下角 (100,100)：距圓心 ≈14.1 > 12
    assert judge(a, [a, near])["verdict"] == "spacing"
    touching = _mk(0, 0, 105, 105, "big")                                 # 角 (105,105)：距 ≈7.1 < 12
    assert judge(a, [a, touching])["verdict"] == "FAIL"


def test_failures_report_names_component_size_neighbor_and_slack_and_catches_empty():
    ts = [_mk(0, 0, 20, 20, "st-key-x"), _mk(22, 0, 20, 20, "st-key-x")]
    msgs = failures(ts, {"元件X": ("st-key-x", 2)})
    assert len(msgs) == 2 and all("元件X" in m and "餘裕" in m and "20.0x20.0" in m for m in msgs), msgs
    assert any("防空跑" in m for m in failures(ts, {"元件Y": ("st-key-y", 1)}))
    assert failures([_mk(0, 0, 30, 30, "st-key-x")], {"元件X": ("st-key-x", 1)}) == []


# ── 真瀏覽器 ────────────────────────────────────────────────────────────────────────────────────

_TARGETS_JS = """() => {
  const sel = 'button, a[href], input:not([type=hidden]), summary, label:has(input), [role=button], [role=link], [role=switch]';
  let els = [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed');
  els = els.filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; });
  els = els.filter(e => !els.some(o => o !== e && o.contains(e)));
  return els.map(e => { const r = e.getBoundingClientRect(); const c = e.closest('[class*="st-key-"]');
    const key = c ? [...c.classList].find(x => x.startsWith('st-key-')) : '';
    return {tag: e.tagName.toLowerCase(), key, t: (e.innerText || e.getAttribute('aria-label') || '').trim().slice(0, 10),
            x: r.x, y: r.y, w: r.width, h: r.height}; });
}"""


def _targets_stable(pg, want_keys: dict[str, int], timeout_ms: int = 15000) -> list[dict]:
    """條件等待：目標數量到齊、且連續兩次量測的座標尺寸完全相同（排版穩定）後才回傳。"""
    import time
    deadline = time.time() + timeout_ms / 1000
    prev = None
    while time.time() < deadline:
        cur = pg.evaluate(_TARGETS_JS)
        counts = {}
        for t in cur:
            counts[t["key"]] = counts.get(t["key"], 0) + 1
        have = all(counts.get(k, 0) >= n for k, n in want_keys.items())
        sig = [(round(t["x"], 1), round(t["y"], 1), round(t["w"], 1), round(t["h"], 1)) for t in cur]
        if have and sig == prev:
            return cur
        prev = sig
        pg.wait_for_timeout(100)
    raise AssertionError(f"目標在 {timeout_ms}ms 內未到齊／未穩定：預期 {want_keys}")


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
def real_url():
    proc, u = MV.start_server(ROOT)
    yield u
    proc.kill()


def _want(*names: str) -> dict[str, int]:
    return {COMPONENTS[n][0]: COMPONENTS[n][1] for n in names}


def _page_checks(ui: Ui, label: str, pid: str, names: tuple[str, ...], inject: str = "") -> list[str]:
    ui.click_page(label, pid)
    if inject:
        ui.pg.add_style_tag(content=inject)
    targets = _targets_stable(ui.pg, _want(*names))
    return failures(targets, {n: COMPONENTS[n] for n in names})


@pytest.mark.parametrize("w", WIDTHS)
def test_touch_targets_meet_wcag_2_5_8_on_product_entry(browser, real_url, w):
    ui = Ui(browser, real_url, {"width": w, "height": VIEWPORT_H}, mobile=True)
    try:
        msgs = []
        msgs += _page_checks(ui, "📊 市場", "p4_market", ("暗色開關", "期間 radio", "頂部導覽"))
        msgs += _page_checks(ui, "🎯 標的", "p4_target", ("暗色開關", "模式 radio", "頂部導覽"))
        for label, pid in zip(PAGES, PAGE_IDS):
            if pid in ("p4_market", "p4_target"):
                continue
            msgs += _page_checks(ui, label, pid, ("頂部導覽",))
        assert msgs == [], "\n".join(msgs)
        assert ui.errs == []
    finally:
        ui.close()


@pytest.mark.parametrize("w", WIDTHS)
def test_touch_target_query_button_meets_wcag_2_5_8_in_lookup_mode(browser, tmp_path_factory, w):
    proc, u = _rk_start(tmp_path_factory)
    ui = Ui(browser, u, {"width": w, "height": VIEWPORT_H}, mobile=True)
    try:
        ui.click_page("🎯 標的", "p4_target")
        _rk_pick(ui, "ui2_target_mode", "即時查一檔")
        ui.pg.wait_for_selector('input[aria-label="股票代號"]', timeout=15000)
        targets = _targets_stable(ui.pg, {})
        q = [t for t in targets if t["tag"] == "button" and t["t"] == "查詢"]
        assert len(q) == 1, [(_fmt(t)) for t in targets if t["tag"] == "button"]        # 防空跑：恰好一個查詢鈕
        for t in q:
            t["key"] = QUERY_BUTTON
        msgs = failures(targets, {QUERY_BUTTON: (QUERY_BUTTON, 1)})
        assert msgs == [], "\n".join(msgs)
    finally:
        ui.close()
        proc.kill()


# ── 負控：注入 CSS ─────────────────────────────────────────────────────────────────────────────
# kbar 兩個 radio 縮成 14×14 並把間距壓到 0 → 兩圓心距 14 < 24 → 必紅（含失敗訊息內容）。
_CROWD_CSS = (".st-key-ui2_kbar_days [role=radiogroup]{gap:0 !important;}"
              ".st-key-ui2_kbar_days label:has(input){width:14px !important;min-width:0 !important;height:14px !important;"
              "min-height:0 !important;padding:0 !important;margin:0 !important;overflow:hidden !important;}")
# 同樣縮成 14×14，但拉開間距 60px → 圓不相交 → 仍綠（間距例外成立）。
_SPACED_CSS = ("html body .stApp .st-key-ui2_kbar_days [role=radiogroup]{display:flex !important;gap:60px !important;}"
               "html body .stApp .st-key-ui2_kbar_days label:has(input){width:14px !important;min-width:0 !important;height:14px !important;"
               "min-height:0 !important;padding:0 !important;margin:0 !important;overflow:hidden !important;flex:none !important;}")


def test_negative_control_shrunk_and_crowded_targets_turn_red(browser, real_url):
    ui = Ui(browser, real_url, {"width": 390, "height": VIEWPORT_H}, mobile=True)
    try:
        msgs = _page_checks(ui, "📊 市場", "p4_market", ("期間 radio",), inject=_CROWD_CSS)
        assert msgs, "負控（縮小＋貼近）沒有讓判準失敗＝判準空轉"
        assert any("期間 radio" in m and "未達 24×24" in m and "最近鄰" in m and "餘裕" in m for m in msgs), msgs
    finally:
        ui.close()


def test_negative_control_shrunk_but_well_spaced_targets_stay_green_via_exception(browser, real_url):
    ui = Ui(browser, real_url, {"width": 390, "height": VIEWPORT_H}, mobile=True)
    try:
        ui.click_page("📊 市場", "p4_market")
        ui.pg.add_style_tag(content=_SPACED_CSS)
        targets = _targets_stable(ui.pg, _want("期間 radio"))
        mine = [t for t in targets if t["key"] == COMPONENTS["期間 radio"][0]]
        assert mine and all(_undersized(t) for t in mine), [_fmt(t) for t in mine]        # 注入確實把目標縮到未達 24
        assert failures(targets, {"期間 radio": COMPONENTS["期間 radio"]}) == []           # 但間距足夠＝例外成立仍綠
        assert all(judge(t, targets)["verdict"] == "spacing" for t in mine)
    finally:
        ui.close()
