"""Q29(b) 診斷分級草稿：真瀏覽器（Playwright）— 五態 × 320/390 × 必要 CTA（「檢查連線」）可達＋`<details>` 跨 rerun 狀態。

launcher：`tests/ui2_viewport/diag_tiering_launcher.py`（旗標開、假 diag_check、零網路）。真產品入口旗標仍關。
GPT 17:23Z：「五態、320/390 及必要 CTA 可達」＝本檔；`<details>` 跨 rerun 的實測行為見 `test_details_state_across_rerun`。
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

from shared.ui2_contract import diag as D
from tests.ui2_browser import launch_or_fail, require_browser

pytestmark = pytest.mark.ui2_browser

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = "tests/ui2_viewport/diag_tiering_launcher.py"
STATES = [s.name for s in D.DiagStatus]            # 五態
WIDTHS = [(320, 640), (390, 844)]


def _start(nas: str):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, UI2_DIAG_FAKE_NAS=nas)
    for k in ("STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"):
        env.pop(k, None)
    proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", LAUNCHER, "--server.headless", "true",
                             "--server.address", "127.0.0.1", "--server.port", str(port),
                             "--browser.gatherUsageStats", "false"], cwd=str(ROOT), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    u = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try:
            urllib.request.urlopen(u + "/_stcore/health", timeout=1)
            return proc, u
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("diag tiering launcher 未在 40 秒內就緒")


@pytest.fixture(scope="module")
def browser():
    sp = require_browser()
    with sp() as p:
        b = launch_or_fail(p)
        yield b
        b.close()


def _open(browser, url, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=w <= 768, has_touch=w <= 768)
    pg = ctx.new_page()
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.get_by_role("button", name=D.TEXT_DIAG_BUTTON).wait_for(timeout=40000)
    return ctx, pg, errs


def _click_check(pg):
    pg.get_by_role("button", name=D.TEXT_DIAG_BUTTON).click()
    pg.wait_for_timeout(1500)


@pytest.mark.parametrize("w,h", WIDTHS)
@pytest.mark.parametrize("nas", STATES)
def test_five_states_cta_reachable_and_collapse_rule(browser, nas, w, h):
    proc, url = _start(nas)
    ctx = None
    try:
        ctx, pg, errs = _open(browser, url, w, h)
        btn = pg.get_by_role("button", name=D.TEXT_DIAG_BUTTON)
        btn.scroll_into_view_if_needed()
        box = btn.bounding_box()
        assert box and box["x"] >= 0 and box["x"] + box["width"] <= w + 1, box     # CTA 在視窗寬度內、可達
        assert btn.is_enabled()
        _click_check(pg)
        details = pg.locator("details.ui2-diag__tech")
        if nas == "SUCCESS":
            assert details.count() == 1
            assert details.evaluate("e => e.open") is False                          # 預設收合
            sm = details.locator("summary")
            sb = sm.bounding_box()
            assert sb and sb["height"] >= 44 and sb["x"] + sb["width"] <= w + 1     # summary 觸控目標、不橫向溢出
            assert pg.get_by_text(D.TEXT_DIAG_LABEL_NAS_RELAY).first.is_hidden()    # 收合時 NAS 列不可見
        else:
            assert details.count() == 0                                              # 其餘四態（含尚未檢查）留首屏
            assert pg.get_by_text(D.TEXT_DIAG_LABEL_NAS_RELAY).first.is_visible()
        assert pg.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")   # 無橫向捲動
        assert btn.is_enabled()                                                      # 診斷後 CTA 仍可用
        assert errs == []
    finally:
        if ctx:
            ctx.close()
        proc.kill()


@pytest.mark.parametrize("w,h", WIDTHS)
def test_details_state_across_rerun(browser, w, h):
    """展開 NAS 區後再按一次「檢查連線」（rerun）：實測 `<details>` 是否保持展開（結果即規格，不假設）。"""
    proc, url = _start("SUCCESS")
    ctx = None
    try:
        ctx, pg, errs = _open(browser, url, w, h)
        _click_check(pg)
        details = pg.locator("details.ui2-diag__tech")
        details.locator("summary").click()
        assert details.evaluate("e => e.open") is True
        assert pg.get_by_text(D.TEXT_DIAG_LABEL_NAS_RELAY).first.is_visible()
        _click_check(pg)                                    # rerun：內容未變
        after = pg.locator("details.ui2-diag__tech").evaluate("e => e.open")
        assert after is True, "rerun 後 <details> 回到收合（使用者展開的狀態遺失）"
        assert errs == []
    finally:
        if ctx:
            ctx.close()
        proc.kill()
