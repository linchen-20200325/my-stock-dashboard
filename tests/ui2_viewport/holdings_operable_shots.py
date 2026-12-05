"""💼 持股頁「operable（已授權、N 列）」版面量測產生器（只讀；非驗收測試；**fixture 驅動，不是產品證據**）。

用途
    官方 viewport 工具（`measure_viewport.py`）走 `app_ui2.py` 產品入口，持股旗標預設關，量不到 operable 版面（P3-G05-LAUNCHER-1）。
    本工具對每個列數各起一個真 `app_ui2.py`（經 `holdings_operable_launcher.py` 以**合成** `HoldingsPanel` 取代真 L3 持股入口；
    畫面由真 shell／真 VM／真 view 產生），用 Chromium 在 390×844 與 1440×900 兩個視窗量 💼 頁各區塊的位置、高度、水平溢出、
    持股列文字的折行／截斷（逐筆「；」分段）、區塊重疊、DOM 順序與重新讀取／登出鈕，並（選配）截圖。
    輸出為「量測紀錄」，**不下任何通過／驗收結論**；JSON 的 `meta.fixture` 為 true，資料是合成的（代號 9001…，非真實持股）。
    檔名不以 `test_` 開頭，不會被 pytest 收集；**不在 `measure_viewport.source_files()` 內，不影響 DEC-137 JSON 的 `source_hash`**
    （本檔與 launcher 都是同目錄「兄弟工具」，先例：`wired_status_shots.py`）。

重現指令（於 repo 根目錄；venv＝Streamlit＋playwright＋Chromium＋Pillow）
    PYTHONDONTWRITEBYTECODE=1 <venv>/bin/python -m tests.ui2_viewport.holdings_operable_shots \\
        --python <venv>/bin/python --rows 6,20 --json docs/vnext/newui2_holdings_operable_viewport/holdings_operable_measurements.json \\
        --out docs/vnext/newui2_holdings_operable_viewport
    # 只量不拍：加 --no-shots；零對外網路：以 `unshare -rn`（並先把 loopback 拉起）包住整條指令
    # 對另一個 checkout（例如 base worktree）跑同一把尺：加 --repo <checkout 根>（該 checkout 須有 app_ui2.py 與 src/ui2）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tests.ui2_viewport import measure_viewport as MV  # noqa: E402
from tests.ui2_viewport.holdings_operable_launcher import (  # noqa: E402
    FIXTURE_NOTE, MAX_ROWS, build_fixture_rows,
)
from shared.ui2_contract.pages import P4_HOLD, PAGE_LABELS  # noqa: E402

LAUNCHER = Path(__file__).with_name("holdings_operable_launcher.py")
VIEWPORTS = {"mobile390": (390, 844), "desktop1440": (1440, 900)}
DEFAULT_ROWS = (6, 20)
TOOL_REL = "tests/ui2_viewport/holdings_operable_shots.py"
EVIDENCE_KIND = MV.FIXTURE_EVIDENCE_KIND            # 「fixture-driven, not product evidence」——與既有夾具證據同一個標籤

#: 💼 頁各區塊錨點（`data-ui2-l1`）。順序＝預期的由上到下；實測順序見 `dom_order`／`visual_order`。
ANCHORS = ("hold_status", "first_screen", "hold_cap_slot", "onebrain", "hold_primary_slot", "hold_table")
#: 錨點名 → CSS selector（預設 `[data-ui2-l1="<名>"]`；`first_screen`＝第一屏「組合狀態」卡 `.ui2-qa`，operable 時持股文字也會出現在此）
SELECTORS = {"first_screen": ".ui2-qa"}

JS = r"""([anchors, sels]) => {
  const sel = a => sels[a] || ('[data-ui2-l1="' + a + '"]');
  const doc = document.documentElement;
  const main = document.querySelector('[data-testid="stMain"]');
  const mt = main ? main.getBoundingClientRect().top : 0, ms = main ? main.scrollTop : 0;
  const R = e => { const q = e.getBoundingClientRect();
    return {top: q.top + ms - mt, bottom: q.bottom + ms - mt, left: q.left, right: q.right, height: q.height, width: q.width}; };
  const lineCount = e => { const rg = document.createRange(); rg.selectNodeContents(e);
    return new Set([...rg.getClientRects()].filter(x => x.width > 0).map(x => Math.round(x.top))).size; };
  const clippedIn = root => [...root.querySelectorAll('*'), root].some(e =>
      e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible');
  const css = e => { const s = getComputedStyle(e);
    return {overflow: s.overflow, overflowWrap: s.overflowWrap, whiteSpace: s.whiteSpace, textOverflow: s.textOverflow, maxHeight: s.maxHeight}; };
  // 以「；」切開一個元素內的文字，逐段量折行（同一段落多條 client rect 的 top 去重＝行數）
  const segments = e => {
    if (!e) return null;
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); const nodes = []; let n, full = '';
    while ((n = w.nextNode())) { nodes.push({node: n, start: full.length}); full += n.nodeValue; }
    const at = off => { for (let i = nodes.length - 1; i >= 0; i--) if (off >= nodes[i].start) return {node: nodes[i].node, off: off - nodes[i].start}; return null; };
    const out = []; let s = 0;
    const parts = full.split('；');
    parts.forEach((p, i) => {
      const a = at(s), b = at(s + p.length);
      if (a && b && p.length) {
        const rg = document.createRange(); rg.setStart(a.node, a.off); rg.setEnd(b.node, b.off);
        const rs = [...rg.getClientRects()].filter(x => x.width > 0);
        out.push({text: p, lines: new Set(rs.map(x => Math.round(x.top))).size,
                  left: rs.length ? Math.min(...rs.map(x => x.left)) : null, right: rs.length ? Math.max(...rs.map(x => x.right)) : null});
      }
      s += p.length + 1;
    });
    return out;
  };
  const blocks = {};
  for (const a of anchors) {
    const e = document.querySelector(sel(a));
    blocks[a] = e ? {box: R(e), lines: lineCount(e), clipped: clippedIn(e), overflow_right: e.getBoundingClientRect().right > innerWidth + 0.5,
                     overflow_left: e.getBoundingClientRect().left < -0.5, text: e.innerText.replace(/\s+/g, ' ').trim()} : null;
  }
  const tab = document.querySelector('[data-ui2-l1="hold_table"]');
  const stat = document.querySelector('[data-ui2-l1="hold_status"]');
  const tickerRe = /(?<![0-9])9[0-9]{3}(?![0-9])/g;
  const vis = e => { const q = e.getBoundingClientRect(); return q.width > 1 && q.height > 1; };
  let table = null;
  if (tab) {
    const empty = tab.querySelector('.ui2-ht__empty'), more = tab.querySelector('.ui2-ht__more'), tb = tab.querySelector('table');
    const reason = empty ? empty.querySelector('.ui2-primary-slot__reason') : null;
    table = {
      thead_rows: tab.querySelectorAll('thead tr').length, tbody_rows: tab.querySelectorAll('tbody tr').length, td_cells: tab.querySelectorAll('td').length,
      th: [...tab.querySelectorAll('th')].map(th => ({text: th.innerText.trim(), visible: vis(th) && getComputedStyle(th).display !== 'none',
        left: R(th).left, right: R(th).right, clipped: th.scrollWidth > th.clientWidth + 1})),
      table_box: tb ? R(tb) : null, table_scroll_w: tb ? tb.scrollWidth : null, table_client_w: tb ? tb.clientWidth : null,
      more: more ? {box: R(more), visible: vis(more), lines: lineCount(more), text: more.innerText.trim()} : null,
      empty: empty ? {box: R(empty), lines: lineCount(empty), clipped: clippedIn(empty), css: css(empty), text_len: empty.innerText.length} : null,
      reason: reason ? {box: R(reason), lines: lineCount(reason), css: css(reason)} : null,
      row_segments: segments(reason || empty),
      ticker_hits_in_table: ((empty ? empty.innerText : '').match(tickerRe) || []).length,
    };
  }
  const status = stat ? {segments: segments(stat), ticker_hits: (stat.innerText.match(tickerRe) || []).length, css: css(stat),
                         lines: lineCount(stat), clipped: clippedIn(stat)} : null;
  // 原生控制項（重新讀取／登出／登入連結）
  const ctrls = [...document.querySelectorAll('[data-testid="stMain"] [data-testid="stButton"] button, [data-testid="stMain"] [data-testid="stLinkButton"] a')]
    .map(b => ({tag: b.tagName.toLowerCase(), text: b.innerText.trim(), box: R(b), visible: vis(b), clipped: b.scrollWidth > b.clientWidth + 1}));
  // 順序：DOM 順序（文件位置）與視覺順序（頂緣）
  const els = [...anchors.map(a => ({k: a, e: document.querySelector(sel(a))})),
               ...ctrls.map((c, i) => ({k: 'ctrl:' + c.text, e: [...document.querySelectorAll('[data-testid="stMain"] [data-testid="stButton"] button, [data-testid="stMain"] [data-testid="stLinkButton"] a')][i]}))].filter(x => x.e);
  const dom_order = [...els].sort((a, b) => (a.e.compareDocumentPosition(b.e) & Node.DOCUMENT_POSITION_FOLLOWING) ? -1 : 1).map(x => x.k);
  const visual_order = [...els].sort((a, b) => R(a.e).top - R(b.e).top).map(x => x.k);
  const rects = els.map(x => ({k: x.k, r: R(x.e)}));
  const overlaps = [];
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i].r, b = rects[j].r;
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 1 && h > 1) overlaps.push([rects[i].k, rects[j].k]);
  }
  return {
    page_marker: document.querySelector('[data-ui2-page]') ? document.querySelector('[data-ui2-page]').getAttribute('data-ui2-page') : null,
    hscroll: doc.scrollWidth > doc.clientWidth + 1 || (main && main.scrollWidth > main.clientWidth + 1),
    doc_sw: doc.scrollWidth, doc_cw: doc.clientWidth, main_sw: main ? main.scrollWidth : null, main_cw: main ? main.clientWidth : null,
    vw: innerWidth, vh: innerHeight,
    main_scroll_height: main ? main.scrollHeight : null, main_client_height: main ? main.clientHeight : null,
    blocks, table, status, controls: ctrls, dom_order, visual_order, overlaps,
    table_bottom_to_scroll_end: (main && tab) ? main.scrollHeight - R(tab).bottom : null,
    degraded_notice: !!document.querySelector('[data-ui2-degraded]'),
  };
}"""


def _r1(o):
    if isinstance(o, float):
        return round(o, 1)
    if isinstance(o, dict):
        return {k: _r1(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_r1(v) for v in o]
    return o


def fixture_description(n: int) -> list[dict]:
    """本次注入的合成列（供 JSON 記錄；代號 9001…、數字為公式產生）。"""
    return [{"ticker": r.ticker, "lots": r.lots, "avg_price": r.avg_price} for r in build_fixture_rows(n)]


def _start(repo: Path, python: str, n: int) -> tuple[subprocess.Popen, str]:
    port = MV._free_port()
    env = {**os.environ, "UI2_HOLD_FIXTURE_ROWS": str(n), "UI2_REPO_ROOT": str(repo), "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.Popen(
        [python, "-m", "streamlit", "run", str(LAUNCHER), "--server.headless", "true", "--server.port", str(port),
         "--browser.gatherUsageStats", "false"],
        cwd=str(repo), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/_stcore/health", timeout=1)
            return proc, url
        except Exception:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError(f"streamlit server（rows={n}）未在 50 秒內就緒")


def _shrink(path: Path) -> int:
    from PIL import Image
    im = Image.open(path).convert("RGB")
    for colors in (128, 96, 64, 32):
        im.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 70 * 1024:
            break
    return path.stat().st_size


def run(repo: Path, python: str, rows_list, out_dir: "Path | None") -> tuple[list[dict], dict, "str | None"]:
    from playwright.sync_api import sync_playwright

    records: list[dict] = []
    reqlog_reports: list[dict] = []
    chromium_version = None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
    for n in rows_list:
        proc, url = _start(repo, python, n)
        reqlog = MV.RequestLog(url)
        try:
            with sync_playwright() as p:
                b = MV.launch_chromium(p)
                chromium_version = b.version
                for vk, (vw, vh) in VIEWPORTS.items():
                    pg = b.new_page(viewport={"width": vw, "height": vh})
                    reqlog.attach(pg)
                    pg.goto(url)
                    pg.wait_for_selector(".ui2-qa", timeout=40000)
                    MV.click_nav(pg, PAGE_LABELS[P4_HOLD])
                    pg.wait_for_selector(f'[data-ui2-page="{P4_HOLD}"]', timeout=30000)
                    pg.wait_for_selector('[data-ui2-l1="hold_table"]', timeout=30000)
                    stab = MV.wait_height_stable(pg)
                    mv = MV.measure_state(pg, vw, vh)             # 官方量測函式（會先捲到頂）；只取其中與持股頁有關的欄位
                    m = _r1(pg.evaluate(JS, [list(ANCHORS), SELECTORS]))
                    rec = {"fixture_rows": n, "viewport_name": vk, "viewport": f"{vw}x{vh}",
                           "height_stable": stab["stable"], "height_stable_waited_ms": stab["waited_ms"], **m,
                           "mv_h1": _r1(mv.get("h1")), "mv_hscroll": _r1(mv.get("hscroll")),
                           "mv_last_content": _r1(mv.get("last_content")), "mv_expanders": mv.get("expanders")}
                    if out_dir is not None:
                        full_h = int(min(max(m["main_scroll_height"] or vh, vh), 3000))
                        pg.set_viewport_size({"width": vw, "height": full_h})
                        pg.wait_for_timeout(600)
                        png = out_dir / f"holdings_operable_rows{n}_{vw}_full.png"
                        MV._screenshot(pg, png)
                        rec["png_full"] = png.name
                        rec["png_full_bytes"] = _shrink(png)
                        rec["png_full_height_px"] = full_h
                    records.append(rec)
                    pg.close()
                b.close()
        finally:
            proc.kill()
        reqlog_reports.append(reqlog.report())
    ext = {"count": sum(r["count"] for r in reqlog_reports), "total_requests": sum(r["total_requests"] for r in reqlog_reports),
           "hosts": sorted({h for r in reqlog_reports for h in r["hosts"]}),
           "allowed_hosts": sorted({h for r in reqlog_reports for h in r["allowed_hosts"]})}
    return records, ext, chromium_version


def _streamlit_version(python: str) -> str:
    return subprocess.check_output([python, "-c", "import streamlit;print(streamlit.__version__)"], text=True).strip()


def build_report(repo: Path, python: str, rows_list, out_dir: "Path | None") -> dict:
    records, ext, chromium_version = run(repo, python, rows_list, out_dir)
    meta = {
        "tool": TOOL_REL, "launcher": "tests/ui2_viewport/holdings_operable_launcher.py",
        "fixture": True, "feed": "fixture-holdings (market snapshot = local Real-feed cache read as-is)",
        "evidence_kind": EVIDENCE_KIND, "fixture_note": FIXTURE_NOTE,
        "note": (f"{FIXTURE_NOTE}：持股面板由測試 launcher 注入（代號 9001…，數字為公式產生），不是產品入口、不是真實 Sheet、不是任何人的持股；"
                 "產品入口 `app_ui2.py` 旗標預設關。本檔為量測紀錄，不下通過／驗收結論。"
                 "市場區塊（狀態列等）來自本機 Real feed 快取原樣讀取，不在本量測關注範圍。"),
        **MV.evidence_meta(repo, chromium_version),
        "source_hash_scope": "measure_viewport.source_hash＝src/ui2/**＋app_ui2.py＋measure_viewport.py；本工具與 launcher 不在其內",
        "external_requests": ext, "streamlit_version": _streamlit_version(python),
        "viewports": {k: list(v) for k, v in VIEWPORTS.items()}, "fixture_rows_cases": list(rows_list),
        "fixture_rows_detail": {str(n): fixture_description(n) for n in rows_list},
    }
    return {"meta": meta, "results": records}


def main(argv: "list[str] | None" = None) -> int:
    ap = argparse.ArgumentParser(description="💼 operable 持股版面量測（fixture 驅動；非驗收測試）")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--repo", type=Path, default=REPO, help="要啟動的 checkout 根")
    ap.add_argument("--rows", default=",".join(str(n) for n in DEFAULT_ROWS), help=f"合成列數（逗號分隔，各 0…{MAX_ROWS}）")
    ap.add_argument("--out", type=Path, default=None, help="截圖輸出目錄（省略＝不截圖）")
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--json", required=True, type=Path, dest="json_path")
    a = ap.parse_args(argv)
    rows_list = [int(x) for x in a.rows.split(",") if x.strip()]
    if not rows_list or any(not 0 <= n <= MAX_ROWS for n in rows_list):
        raise SystemExit(f"--rows 必須是 0…{MAX_ROWS} 的整數清單")
    out = None if (a.no_shots or a.out is None) else a.out.resolve()
    report = build_report(a.repo.resolve(), a.python, rows_list, out)
    a.json_path.parent.mkdir(parents=True, exist_ok=True)
    a.json_path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in report["results"]:
        t = r["table"] or {}
        print("rows", r["fixture_rows"], r["viewport"], "hscroll", r["hscroll"], "overlaps", r["overlaps"],
              "order", r["dom_order"], "tbody_rows", t.get("tbody_rows"), "ticker_hits_table", t.get("ticker_hits_in_table"))
    print("external_requests", report["meta"]["external_requests"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
