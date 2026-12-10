"""NUI2-NAV-INITIAL-FOCUS-RING：導覽的焦點環只給鍵盤（真瀏覽器；Streamlit 1.59.2 的 react-aria radiogroup）。

根因（實測）：1.59.x 的 react-aria 在指標（滑鼠／觸控）點選時以程式 focus 該 radio input，Chromium 對其判 `:focus-visible` ⇒
舊規則 `label:has(input:focus-visible)` 在「點選導覽」後把當前頁框起（暗色＝白框）。react-aria 另在 label 上標 `data-focused`（任何 focus）
與 `data-focus-visible`（僅鍵盤）。縮窄＝「focused 但不是 focus-visible」時不畫環；屬性不存在（如 1.56 baseweb）→ 退回原規則，鍵盤環不減。
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from tests.ui2_browser import launch_or_fail, require_browser

ROOT = Path(__file__).resolve().parents[1]
RULE_TARGET = '.st-key-ui2_target_mode_box [role="radiogroup"]>label:has(input:focus-visible):not([data-focused]:not([data-focus-visible])){outline:2px solid currentColor;outline-offset:2px}'
RULE = '.st-key-ui2_nav [role="radiogroup"]>label:has(input:focus-visible):not([data-focused]:not([data-focus-visible])){outline:2px solid currentColor;outline-offset:-2px}'


def test_rule_text_pinned_and_keyboard_ring_not_removed():
    from src.ui2.shell import css
    assert RULE in css.CSS and RULE_TARGET in css.CSS
    assert css.CSS.count('label:has(input:focus-visible)') >= 1 and "outline:2px solid currentColor" in RULE   # 鍵盤環仍在


@pytest.fixture(scope="module")
def app_url():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ)
    for k in ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"):
        env.pop(k, None)
    proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app_ui2.py", "--server.headless", "true",
                             "--server.address", "127.0.0.1", "--server.port", str(port), "--browser.gatherUsageStats", "false"],
                            cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    u = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try:
            urllib.request.urlopen(u + "/_stcore/health", timeout=1)
            break
        except OSError:
            time.sleep(0.5)
    else:
        proc.kill()
        raise RuntimeError("app_ui2 未就緒")
    yield u
    proc.kill()


@pytest.fixture(scope="module")
def browser():
    sp = require_browser()
    with sp() as p:
        b = launch_or_fail(p)
        yield b
        b.close()


_OUTLINES = "() => [...document.querySelectorAll('.st-key-ui2_nav label')].slice(1, 6).map(l => getComputedStyle(l).outlineStyle)"


@pytest.mark.parametrize("theme", ["", "?theme=dark"])
@pytest.mark.parametrize("w,h", [(390, 844), (1440, 900)])
def test_no_ring_on_load_or_after_pointer_click_but_ring_on_keyboard(browser, app_url, theme, w, h):
    pg = browser.new_page(viewport={"width": w, "height": h})
    try:
        pg.goto(app_url + theme)
        pg.wait_for_selector(".st-key-ui2_nav", timeout=40000)
        pg.wait_for_timeout(1500)
        assert set(pg.evaluate(_OUTLINES)) == {"none"}                      # 載入：無框
        pg.locator(".st-key-ui2_nav label").nth(2).click()                  # 指標點選「🎯 標的」
        pg.wait_for_timeout(1500)
        assert set(pg.evaluate(_OUTLINES)) == {"none"}                      # 點選後：不再框住當前頁
        pg.keyboard.press("ArrowRight")                                     # 鍵盤切換
        pg.wait_for_timeout(1500)
        o = pg.evaluate(_OUTLINES)
        assert o.count("solid") == 1                                        # 鍵盤：恰有一個焦點環（不減）
    finally:
        pg.close()


_MODE_OUTLINES = ("() => [...document.querySelectorAll('.st-key-ui2_target_mode_box [role=radiogroup]>label')]"
                  ".map(l => getComputedStyle(l).outlineStyle)")


@pytest.mark.parametrize("theme", ["", "?theme=dark"])
@pytest.mark.parametrize("w,h", [(390, 844), (1440, 900)])
def test_target_mode_pills_no_ring_after_pointer_click_but_ring_on_keyboard(browser, app_url, theme, w, h):
    """🎯 標的頁模式膠囊（同型同根）：載入無框、點選後無框、鍵盤恰一個框。"""
    pg = browser.new_page(viewport={"width": w, "height": h})
    try:
        pg.goto(app_url + theme)
        pg.wait_for_selector(".st-key-ui2_nav", timeout=40000)
        pg.wait_for_timeout(1000)
        pg.locator(".st-key-ui2_nav label").nth(2).click()                  # 切到 🎯 標的
        pg.wait_for_selector(".st-key-ui2_target_mode_box [role=radiogroup]>label", timeout=40000)
        pg.wait_for_timeout(1000)
        before = pg.evaluate(_MODE_OUTLINES)
        assert len(before) >= 2 and set(before) == {"none"}                 # 載入：無框
        pg.locator(".st-key-ui2_target_mode_box [role=radiogroup]>label").nth(1).click()
        pg.wait_for_timeout(1500)
        assert set(pg.evaluate(_MODE_OUTLINES)) == {"none"}                 # 點選後：不框住
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(1500)
        assert pg.evaluate(_MODE_OUTLINES).count("solid") == 1              # 鍵盤：恰一個框
    finally:
        pg.close()
