"""R7 §2 缺口空槽草稿（旗標開）真瀏覽器驗證：👤 五槽／💼 健檢槽於 320／390／1440 可見、無橫向捲動、OneBrain 仍在最後；
截圖輸出到 `UI2_SKEL_SHOTS` 目錄（若設定）供 Visual Gate。launcher：`tests/ui2_viewport/skeleton_launcher.py`（旗標開；真產品入口旗標仍關）。"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.pages import P4_HOLD, P4_MARKET, P4_ME
from tests.ui2_browser import launch_or_fail, require_browser

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = "tests/ui2_viewport/skeleton_launcher.py"
VIEWPORTS = [(320, 640), (390, 844), (1440, 900)]


def _start(page: str):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    env = dict(os.environ, UI2_SKEL_PAGE=page)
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
    raise RuntimeError("skeleton launcher 未在 40 秒內就緒")


@pytest.fixture(scope="module")
def browser():
    sp = require_browser()
    with sp() as p:
        b = launch_or_fail(p)
        yield b
        b.close()


@pytest.mark.parametrize("w,h", VIEWPORTS)
@pytest.mark.parametrize("page,slots", [(P4_ME, [s for s, _ in T.ME_SKELETON_SLOTS_DRAFT]), (P4_HOLD, ["hold_health_slot"]),
                                         (P4_MARKET, [s for s, _ in T.MARKET_SKELETON_SLOTS_DRAFT])])
def test_skeleton_slots_visible_no_hscroll_onebrain_last(browser, page, slots, w, h):
    proc, url = _start(page)
    try:
        ctx = browser.new_context(viewport={"width": w, "height": h}, is_mobile=w <= 768, has_touch=w <= 768)
        pg = ctx.new_page()
        errs: list[str] = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url)
        pg.locator('[data-ui2-l1="onebrain"]').first.wait_for(timeout=40000)
        for sid in slots:
            loc = pg.locator(f'[data-ui2-l1="{sid}"]')
            assert loc.count() == 1, sid
            assert loc.first.is_visible(), sid
        if page == P4_HOLD:       # 本人授權 GPT 定稿：「持股健檢」沒有並列內容 → 桌機全寬（手機本來就全寬）；與 .ui2-h-body 同寬（±1px）
            sw, bw = pg.evaluate("""() => [document.querySelector('[data-ui2-l1="hold_health_slot"]').getBoundingClientRect().width,
                                          document.querySelector('.ui2-h-body').getBoundingClientRect().width]""")
            assert abs(sw - bw) <= 1, (w, sw, bw)
        order = pg.eval_on_selector_all("[data-ui2-l1]", "els => els.map(e => e.getAttribute('data-ui2-l1'))")
        assert order[-1] == "onebrain", order
        assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        assert not errs
        shots = os.environ.get("UI2_SKEL_SHOTS")
        if shots:
            Path(shots).mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=str(Path(shots) / f"{page}_{w}.png"), full_page=True)
        ctx.close()
    finally:
        proc.kill()
