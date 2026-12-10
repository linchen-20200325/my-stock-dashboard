"""NUI2-VF-HARNESS S-A：320px 窄視窗量測（FAKE 夾具 launcher 驅動；兄弟工具，**非產品證據、非產品驗收**）。

為什麼是兄弟工具而不是把 320 加進 `measure_viewport.VIEWPORTS`：`VIEWPORTS` 是客戶核准的 V1 三視窗（test_ui2_v1u1 釘死），
歷史 batch3b 證據以 sha256 釘住、`_run_real` 也迭代同一常數；本檔與 wired_status／holdings_operable 同為不在
`measure_viewport.source_files()` 內的兄弟工具，不影響 DEC-137 `source_hash`，也不需要重生任何既有證據 JSON。

判定**只套既有判定**（`MV.evaluate` 的 check id；不新增門檻、不改判準）：
- `no_horizontal_scroll`：document／stMain 無橫捲、第一屏區塊不被橫向裁切、**頂部第一列（Active Sheet｜模式標示｜帳號）不被裁切**；
- `nav_fixed_five_top`：手機五格導覽可見（五項標籤＝固定五頁、貼齊左右、等寬、無橫向捲動、全在視窗內）。
錨點：客戶核准 #1199 c7471280909（②手機五格無橫捲、320px 可用）。其餘既有判定（第一屏高度等）以 320 量測值照實列在
`other_checks_not_judged`（資訊欄，**不計入 pass**，也不調整門檻），避免把未判定的事實藏起來。

重現（repo 根；venv＝Streamlit＋playwright＋Chromium）::

    python -m tests.ui2_viewport.narrow320_shots --out docs/vnext/newui2_narrow320 [--python <venv>/bin/python] [--json-name narrow320_measurements.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tests.ui2_viewport import measure_viewport as MV  # noqa: E402

#: 窄視窗：寬 320（R7 §2／c7471280909）；高沿用手機 844，讓「只有寬度不同」。
NARROW_VIEWPORT = (320, 844)
#: 本工具只判這兩個既有 check id（不新增）。
JUDGED_CHECK_IDS = ("no_horizontal_scroll", "nav_fixed_five_top")
EVIDENCE_KIND = "fixture-driven, not product evidence（320px 窄視窗；FAKE 夾具 launcher；非產品驗收）"


def judge_narrow(checks: dict) -> dict:
    """純函式：由 `MV.evaluate(m)` 的結果取出被判定的兩項失敗訊息；其餘 check 回傳到 `other_checks_not_judged`（不計 pass）。"""
    judged = {k: list(checks.get(k, [])) for k in JUDGED_CHECK_IDS}
    other = {k: list(v) for k, v in checks.items() if k not in JUDGED_CHECK_IDS and v}
    failures = {k: v for k, v in judged.items() if v}
    return {"failures": failures, "pass": not failures, "other_checks_not_judged": other}


def run(url: str, out: Path | None, server_python: str | None = None) -> dict:
    from playwright.sync_api import sync_playwright

    from shared.ui2_contract.pages import MODE_LABELS, MODE_LOOKUP, P4_ME, P4_TARGET, PAGE_IDS, PAGE_LABELS
    from tests.fixtures.ui2_fake_contract import ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE, SCENARIO_IDS, SCENARIO_LOADED
    from tests.fixtures.ui2_fake_harness import ACCOUNT_LABELS, SCENARIO_LABELS

    vw, vh = NARROW_VIEWPORT
    results: list[dict] = []
    reqlog = MV.RequestLog(url)

    def rec(page, pid, scenario, *, mode=None, account=None):
        m = MV.measure_state(page, vw, vh)
        m["scenario"], m["feed"] = scenario, "fake"
        j = judge_narrow(MV.evaluate(m))
        return {"viewport_name": "narrow320", "viewport": m["viewport"], "page": pid, "scenario": scenario,
                "mode": mode, "account": account, "feed": "fake", "hscroll": m["hscroll"],
                "nav": {k: v for k, v in m["nav"].items() if k in ("top", "left", "width", "height", "position", "labels", "label_lefts", "label_rights")},
                "top_nav": m.get("top_nav"), **j}

    with sync_playwright() as p:
        browser = MV.launch_chromium(p)
        page = browser.new_page(viewport={"width": vw, "height": vh})
        reqlog.attach(page)
        page.goto(MV._dev_url(url))
        page.wait_for_selector(".ui2-qa", timeout=40000)
        for scenario in SCENARIO_IDS:
            MV._select_box(page, "場景", SCENARIO_LABELS[scenario], f'[data-ui2-scenario="{scenario}"]')
            for pid in PAGE_IDS:
                MV.click_nav(page, PAGE_LABELS[pid])
                page.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-scenario="{scenario}"]', timeout=30000)
                page.wait_for_timeout(250)
                results.append(rec(page, pid, scenario, mode="curated" if pid == P4_TARGET else None,
                                   account="signed_in" if pid == P4_ME else None))
                if out is not None:
                    MV._screenshot(page, out / f"narrow320_{pid}_{scenario}.png")
                if pid == P4_TARGET:
                    page.locator(".st-key-ui2_target_mode_box [role='radiogroup'] > label",
                                 has_text=MODE_LABELS[MODE_LOOKUP]).click()
                    page.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-mode="{MODE_LOOKUP}"]', timeout=30000)
                    page.wait_for_timeout(250)
                    results.append(rec(page, pid, scenario, mode=MODE_LOOKUP))
        MV._select_box(page, "場景", SCENARIO_LABELS[SCENARIO_LOADED], f'[data-ui2-scenario="{SCENARIO_LOADED}"]')
        MV.click_nav(page, PAGE_LABELS[P4_ME])
        for acct in (ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE):
            MV._select_box(page, "帳戶狀態", ACCOUNT_LABELS[acct], f'[data-ui2-account="{acct}"]')
            page.wait_for_timeout(250)
            results.append(rec(page, P4_ME, SCENARIO_LOADED, account=acct))
        chromium_version = browser.version
        page.close()
        browser.close()
    summary = MV.with_request_summary(
        {"states": len(results), "passed": sum(r["pass"] for r in results),
         "failed": [f"{r['page']}/{r['scenario']}/{r.get('mode')}/{r.get('account')}" for r in results if not r["pass"]]},
        reqlog.report())
    return {"meta": {"tool": "tests/ui2_viewport/narrow320_shots.py", "feed": "fake", "evidence_kind": EVIDENCE_KIND,
                     "streamlit_version": MV._streamlit_version(server_python),
                     **MV.evidence_meta(REPO, chromium_version), "external_requests": reqlog.report(),
                     "viewport": list(NARROW_VIEWPORT), "judged_check_ids": list(JUDGED_CHECK_IDS),
                     "anchor": "客戶核准 #1199 c7471280909（②手機五格無橫捲、320px 可用）；判定沿用 measure_viewport.THRESHOLDS 既有項，不新增門檻"},
            "summary": summary, "results": results}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--python", default=None)
    ap.add_argument("--json-name", default="narrow320_measurements.json")
    ap.add_argument("--no-shots", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    proc, url = MV.start_server(REPO, a.python or sys.executable, script=MV.FAKE_LAUNCHER_REL)
    try:
        report = run(url, None if a.no_shots else out, a.python)
    finally:
        proc.kill()
    (out / a.json_name).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    s = report["summary"]
    print(f"states={s['states']} passed={s['passed']} failed={s['failed']}")
    return 0 if not s["failed"] else 1


if __name__ == "__main__":
    sys.exit(main())
