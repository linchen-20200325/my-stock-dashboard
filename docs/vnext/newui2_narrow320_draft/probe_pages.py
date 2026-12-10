"""scratch：候選 CSS 對五頁的影響探針（不入庫）。用法：python probe_pages.py <WT> <OUTDIR> [css_file]；每頁×{loaded,stale}×{320,390}：截圖、橫捲、文件高度。"""
import json, sys, hashlib
from pathlib import Path
WT, OUT = Path(sys.argv[1]), Path(sys.argv[2]); CSS = Path(sys.argv[3]).read_text(encoding="utf-8") if len(sys.argv) > 3 else None
sys.path.insert(0, str(WT))
from playwright.sync_api import sync_playwright
from tests.ui2_viewport import measure_viewport as MV
from shared.ui2_contract.pages import PAGE_IDS, PAGE_LABELS
from tests.fixtures.ui2_fake_harness import SCENARIO_LABELS
OUT.mkdir(parents=True, exist_ok=True)
res = []
proc, url = MV.start_server(WT, sys.executable, script=MV.FAKE_LAUNCHER_REL)
try:
    with sync_playwright() as p:
        b = MV.launch_chromium(p)
        for vw in (390, 320):
            pg = b.new_page(viewport={"width": vw, "height": 844})
            pg.goto(MV._dev_url(url)); pg.wait_for_selector(".ui2-qa", timeout=40000)
            for sc in ("loaded", "stale"):
                MV._select_box(pg, "場景", SCENARIO_LABELS[sc], f'[data-ui2-scenario="{sc}"]')
                for pid in PAGE_IDS:
                    MV.click_nav(pg, PAGE_LABELS[pid])
                    pg.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-scenario="{sc}"]', timeout=30000)
                    if CSS: pg.add_style_tag(content=CSS)
                    pg.wait_for_timeout(300)
                    m = MV.measure_state(pg, vw, 844)
                    fn = f"{pid}_{sc}_{vw}.png"
                    MV._screenshot(pg, OUT / fn)
                    h = pg.evaluate("() => { const m = document.querySelector('[data-testid=\"stMain\"]'); return m ? m.scrollHeight : document.documentElement.scrollHeight }")
                    res.append({"vw": vw, "scenario": sc, "page": pid, "hscroll": m["hscroll"]["doc"], "main_scroll_h": h,
                                "first_block_top": m.get("first_block_after_l1_top"), "png_sha": hashlib.sha256((OUT / fn).read_bytes()).hexdigest()[:16]})
            pg.close()
        b.close()
finally:
    proc.kill()
(OUT / "pages.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(res))
