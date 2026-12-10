"""scratch：320／390 p4_market stale／unavailable 導覽餘裕探針（不入庫；可注入候選 CSS）。用法：python probe.py <WT> <OUTDIR> [css_file]"""
import json, sys
from pathlib import Path
WT, OUT = Path(sys.argv[1]), Path(sys.argv[2]); CSS = Path(sys.argv[3]).read_text(encoding="utf-8") if len(sys.argv) > 3 else None
sys.path.insert(0, str(WT))
from playwright.sync_api import sync_playwright
from tests.ui2_viewport import measure_viewport as MV
from shared.ui2_contract.pages import P4_MARKET, PAGE_LABELS
from tests.fixtures.ui2_fake_harness import SCENARIO_LABELS
OUT.mkdir(parents=True, exist_ok=True)
STACK = """() => {
  const out = [];
  const els = [...document.querySelectorAll('[data-testid="stMain"] [class*="ui2-"], [data-testid="stMain"] [data-ui2-l1]')];
  for (const c of els) { const r = c.getBoundingClientRect(); if (r.height < 1 || r.width < 1) continue;
    const cls = (c.className && c.className.toString ? c.className.toString() : '');
    const first = [...c.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').replace(/\\s+/g,' ').trim();
    out.push({tag: c.tagName.toLowerCase(), cls: cls.slice(0, 50), l1: c.getAttribute('data-ui2-l1'), top: Math.round(r.top*10)/10, h: Math.round(r.height*10)/10, w: Math.round(r.width), text: first.slice(0, 40), lh: getComputedStyle(c).lineHeight, fs: getComputedStyle(c).fontSize}); }
  return out.filter(o => o.top < 760); }"""
res = []
proc, url = MV.start_server(WT, sys.executable, script=MV.FAKE_LAUNCHER_REL)
try:
    with sync_playwright() as p:
        b = MV.launch_chromium(p)
        for vw in (390, 320):
            pg = b.new_page(viewport={"width": vw, "height": 844})
            pg.goto(MV._dev_url(url)); pg.wait_for_selector(".ui2-qa", timeout=40000)
            for sc in ("stale", "unavailable", "loaded"):
                MV._select_box(pg, "場景", SCENARIO_LABELS[sc], f'[data-ui2-scenario="{sc}"]')
                MV.click_nav(pg, PAGE_LABELS[P4_MARKET])
                pg.wait_for_selector(f'[data-ui2-page="{P4_MARKET}"][data-ui2-scenario="{sc}"]', timeout=30000)
                if CSS: pg.add_style_tag(content=CSS)
                pg.wait_for_timeout(300)
                m = MV.measure_state(pg, vw, 844); m["scenario"] = sc
                margin = round(MV._nav_line(m) - m["first_block_after_l1_top"], 1)
                st = pg.evaluate(STACK)
                MV._screenshot(pg, OUT / f"p4_market_{sc}_{vw}.png")
                res.append({"vw": vw, "scenario": sc, "margin": margin, "first_block_top": m["first_block_after_l1_top"], "hscroll": m["hscroll"]["doc"], "stack": st})
                print(vw, sc, margin, m["first_block_after_l1_top"], flush=True)
            pg.close()
        b.close()
finally:
    proc.kill()
(OUT / "probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
