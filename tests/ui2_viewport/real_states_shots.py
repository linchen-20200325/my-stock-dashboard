"""NUI2-VF-HARNESS S-B：Real 狀態夾具 × 五頁 × 三視窗量測（兄弟工具；**非產品驗收**）。

做什麼：對每個 Real 狀態組態各起一個真 `app_ui2.py`（經 `wired_status_launcher.py` 覆寫 snapshot 欄位；畫面由真 shell／VM／view 產生，
`degraded`＝Real feed 整體讀取 raise），用 Chromium 在 390×844／1440×900／1280×900 逐頁（五頁）套**既有判定**（`MV._record`＝`MV.evaluate` 全部 check，
與 `_run_real` 同一組），另量標的 lookup 與手機市場頁壓力態。不新增門檻、不調判準。
補的缺口：舊 Real 狀態證據（newui2_p2/snap）只有四頁、只有 390／1440，無資料頁、無 1280。

為什麼是兄弟工具：不在 `MV.source_files()` 內，不影響 DEC-137 `source_hash`、不需重生既有證據（比照 wired_status／holdings_operable）。
狀態組態沿用 `wired_status_launcher.CASES` 的子集（本工具不改 launcher）：loaded／stale／missing／unavailable／degraded。

重現（repo 根）::

    python -m tests.ui2_viewport.real_states_shots --out docs/vnext/newui2_real_states [--python <venv>/bin/python] [--json-name real_states_measurements.json]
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

LAUNCHER = Path(__file__).with_name("wired_status_launcher.py")
#: Real 狀態組態（`wired_status_launcher.CASES` 的子集）；degraded＝讀取整體失敗（降級畫面）。
STATE_CASES = ("loaded", "stale", "missing", "unavailable", "degraded")
EVIDENCE_KIND = "Real-data Preview（唯讀 feed）狀態夾具覆寫：snapshot 欄位被覆寫，畫面由真 shell／VM／view 產生；非產品驗收"


def start(python: str, case: str) -> tuple[subprocess.Popen, str]:
    port = MV._free_port()
    env = {**os.environ, "UI2_WIRED_CASE": case, "UI2_REPO_ROOT": str(REPO), "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.Popen(
        [python, "-m", "streamlit", "run", str(LAUNCHER), "--server.headless", "true", "--server.port", str(port),
         "--browser.gatherUsageStats", "false"], cwd=str(REPO), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/_stcore/health", timeout=1)
            return proc, url
        except Exception:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError(f"streamlit server（case={case}）未在 50 秒內就緒")


def run(python: str, cases=STATE_CASES) -> dict:
    from playwright.sync_api import sync_playwright

    from shared.ui2_contract.pages import MODE_LABELS, MODE_LOOKUP, P4_MARKET, P4_TARGET, PAGE_IDS, PAGE_LABELS, SCENARIO_REAL

    results: list[dict] = []
    chromium_version = None
    with sync_playwright() as p:
        browser = MV.launch_chromium(p)
        chromium_version = browser.version
        for case in cases:
            proc, url = start(python, case)
            try:
                reqlog = MV.RequestLog(url)
                for vp_name, (vw, vh) in MV.VIEWPORTS.items():
                    page = browser.new_page(viewport={"width": vw, "height": vh})
                    reqlog.attach(page)
                    page.goto(url)
                    page.wait_for_selector(".ui2-qa", timeout=40000)
                    for pid in PAGE_IDS:
                        MV.click_nav(page, PAGE_LABELS[pid])
                        page.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-scenario="{SCENARIO_REAL}"]', timeout=30000)
                        page.wait_for_timeout(300)
                        r = MV._record(page, vp_name, vw, vh, pid, SCENARIO_REAL,
                                       mode="curated" if pid == P4_TARGET else None, feed="real")
                        results.append({"case": case, **r})
                        if pid == P4_MARKET and vw <= MV.MOBILE_MAX_W:
                            results.append({"case": case, **MV._record_stress(page, vp_name, vw, vh, SCENARIO_REAL, feed="real")})
                        if pid == P4_TARGET:
                            page.locator(".st-key-ui2_target_mode_box [role='radiogroup'] > label",
                                         has_text=MODE_LABELS[MODE_LOOKUP]).click()
                            page.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-mode="{MODE_LOOKUP}"]', timeout=30000)
                            page.wait_for_timeout(300)
                            results.append({"case": case, **MV._record(page, vp_name, vw, vh, pid, SCENARIO_REAL,
                                                                       mode=MODE_LOOKUP, feed="real")})
                    page.close()
                ext = reqlog.report()
                for r in results:
                    if r["case"] == case:
                        r.setdefault("external_requests_case", ext["count"])
            finally:
                proc.kill()
        browser.close()
    ext_total = sum({r["case"]: r["external_requests_case"] for r in results}.values())
    failed = [f"{r['case']}/{r['viewport_name']}/{r['page']}/{r.get('mode')}" for r in results if not r["pass"]]
    return {"meta": {"tool": "tests/ui2_viewport/real_states_shots.py", "feed": "real", "evidence_kind": EVIDENCE_KIND,
                     "cases": list(cases), "streamlit_version": MV._streamlit_version(python),
                     **MV.evidence_meta(REPO, chromium_version),
                     "viewports": {k: list(v) for k, v in MV.VIEWPORTS.items()}, "external_requests_total": ext_total,
                     "judged": "MV.evaluate 全部既有 check（與 measure_viewport._run_real 同一組）；不新增門檻、不調判準"},
            "summary": {"states": len(results), "passed": sum(r["pass"] for r in results), "failed": failed},
            "results": results}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--python", default=None)
    ap.add_argument("--json-name", default="real_states_measurements.json")
    ap.add_argument("--cases", default=",".join(STATE_CASES))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = run(a.python or sys.executable, tuple(c for c in a.cases.split(",") if c))
    (out / a.json_name).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    s = report["summary"]
    print(f"states={s['states']} passed={s['passed']} failed={s['failed']}")
    return 0 if not s["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
