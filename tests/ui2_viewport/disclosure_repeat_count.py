"""R7 R2：重複揭露「唯讀量測」（兄弟工具；**只量不判、不調任何外露字樣**）。

背景：客戶 2026-09-14 審稿原話（R7 §2）「『資料時點：來源未提供資料日期…』重複數十次——這是規格，不是 UI」；
BACKLOG `UI2-DISCLOSURE-REPEAT-RENDERER` 待補指標。本工具對 Real 狀態夾具（沿 `real_states_shots`：真 shell／VM／view，
`wired_status_launcher` 覆寫 snapshot）的每頁可見文字，逐行統計「完全相同的行」出現次數，分兩類：
  * as-of 類：行內含「資料日／資料時點／資料時間／as-of／as_of」（R7 §2 原話所指的揭露句家族）；
  * 其他類：其餘重複行（⬜ 尚未提供、— 等占位／缺值標記；僅供對照，不歸入客戶原話指標）。
輸出每（狀態 × 視窗 × 頁）的 as-of 重複量（`asof_redundant`＝Σ(次數−1)）；**不設通過門檻**（量測非驗收，不新增判準）。
不在 `MV.source_files()` 內：不影響 DEC-137 `source_hash`，不產生 evidence 檔；結果由 PR 本文回報。

重現（repo 根）::

    python -m tests.ui2_viewport.disclosure_repeat_count [--python <venv>/bin/python] [--cases loaded,stale]
    python -m tests.ui2_viewport.disclosure_repeat_count --selftest      # 整條路徑負控（選擇器＋innerText＋計數）
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

#: as-of 揭露句家族關鍵詞（R7 §2 客戶原話：資料時點／資料日期）。
ASOF_KEYS = ("資料日", "資料時點", "資料時間", "as-of", "as_of")
#: Streamlit 圖示字（material icon 連字，如 keyboard_arrow_right）不是使用者可讀文字，排除。
_ICON_RE = re.compile(r"^[a-z]+(?:_[a-z0-9]+)+$")
#: 取量範圍：Streamlit 主內容容器（含頁標題與全部區塊；不含側欄導覽）。
CONTENT_SELECTOR = '[data-testid="stMainBlockContainer"]'


def visible_lines(text: str) -> list[str]:
    """把 innerText 切成非空行；去前後空白、排除圖示連字。純函式。"""
    if not isinstance(text, str):
        raise TypeError(f"text 必須是 str，收到 {type(text).__name__}")
    out = []
    for raw in text.split("\n"):
        s = raw.strip()
        if s and not _ICON_RE.match(s):
            out.append(s)
    return out


def is_asof_line(line: str) -> bool:
    low = line.lower()
    return any(k in low for k in ASOF_KEYS)


def count_repeats(lines: list[str]) -> dict:
    """統計重複行。回傳 total_lines／asof（{行: 次數，僅 ≥2}）／other／asof_redundant／other_redundant。
    redundant＝Σ(次數−1)：同一句「多印了幾次」。無輸入 → 全 0（不除、不比例）。"""
    c = Counter(lines)
    asof = {k: v for k, v in c.items() if v >= 2 and is_asof_line(k)}
    other = {k: v for k, v in c.items() if v >= 2 and not is_asof_line(k)}
    return {
        "total_lines": len(lines),
        "asof": asof,
        "other": other,
        "asof_redundant": sum(v - 1 for v in asof.values()),
        "other_redundant": sum(v - 1 for v in other.values()),
    }


#: 整條路徑負控（D1 SHOULD-FIX）用：在內容容器尾端多加一行「完全相同」的 as-of 揭露句（可見），與一行 display:none 的同句（不應計入）。
INJECT_JS = ("([sel, txt, hidden])=>{const c=document.querySelector(sel);const d=document.createElement('div');"
             "d.textContent=txt;if(hidden){d.style.display='none'}c.appendChild(d)}")


def selftest(python: str) -> dict:
    """整條路徑負控（選擇器＋innerText＋計數；真瀏覽器、loaded 市場頁、桌機）：
    基準 b；可見地多印一行同句 → 必為 b+1；display:none 的同句 → 仍為 b（innerText 不含隱藏文字）。
    任一不成立即 `RuntimeError`（選擇器改壞或取量口徑漂移時，單元測試不會紅，本負控會）。"""
    from playwright.sync_api import sync_playwright

    from shared.ui2_contract.pages import P4_MARKET, PAGE_LABELS, SCENARIO_REAL
    from tests.ui2_viewport import measure_viewport as MV
    from tests.ui2_viewport import real_states_shots as R

    vw, vh = MV.VIEWPORTS["desktop"]
    sentence = "⬜ 資料日未提供"
    with sync_playwright() as p:
        browser = MV.launch_chromium(p)
        proc, url = R.start(python, "loaded")
        try:
            page = browser.new_page(viewport={"width": vw, "height": vh})
            page.goto(url)
            page.wait_for_selector(".ui2-qa", timeout=40000)
            MV.click_nav(page, PAGE_LABELS[P4_MARKET])
            page.wait_for_selector(f'[data-ui2-page="{P4_MARKET}"][data-ui2-scenario="{SCENARIO_REAL}"]', timeout=30000)
            page.wait_for_timeout(300)

            def measure() -> int:
                text = page.evaluate("(sel)=>{const e=document.querySelector(sel);return e?e.innerText:null}", CONTENT_SELECTOR)
                if text is None:
                    raise RuntimeError(f"找不到內容容器 {CONTENT_SELECTOR}")
                return count_repeats(visible_lines(text))["asof_redundant"]

            base = measure()
            page.evaluate(INJECT_JS, [CONTENT_SELECTOR, sentence, True])
            hidden = measure()
            page.evaluate(INJECT_JS, [CONTENT_SELECTOR, sentence, False])
            visible = measure()
        finally:
            proc.kill()
            browser.close()
    out = {"base": base, "after_hidden_dup": hidden, "after_visible_dup": visible}
    if hidden != base or visible != base + 1:
        raise RuntimeError(f"整條路徑負控失敗：{out}（預期 hidden==base、visible==base+1）")
    return out


def run(python: str, cases=None) -> list[dict]:
    from playwright.sync_api import sync_playwright

    from shared.ui2_contract.pages import PAGE_IDS, PAGE_LABELS, SCENARIO_REAL
    from tests.ui2_viewport import measure_viewport as MV
    from tests.ui2_viewport import real_states_shots as R

    rows: list[dict] = []
    with sync_playwright() as p:
        browser = MV.launch_chromium(p)
        try:
            for case in (cases or R.STATE_CASES):
                proc, url = R.start(python, case)
                try:
                    for vp_name, (vw, vh) in MV.VIEWPORTS.items():
                        page = browser.new_page(viewport={"width": vw, "height": vh})
                        page.goto(url)
                        page.wait_for_selector(".ui2-qa", timeout=40000)
                        for pid in PAGE_IDS:
                            MV.click_nav(page, PAGE_LABELS[pid])
                            page.wait_for_selector(f'[data-ui2-page="{pid}"][data-ui2-scenario="{SCENARIO_REAL}"]', timeout=30000)
                            page.wait_for_timeout(300)
                            text = page.evaluate("(sel)=>{const e=document.querySelector(sel);return e?e.innerText:null}", CONTENT_SELECTOR)
                            if text is None:
                                raise RuntimeError(f"找不到內容容器 {CONTENT_SELECTOR}（case={case} {vp_name} {pid}）")
                            rows.append({"case": case, "viewport": vp_name, "page": pid, **count_repeats(visible_lines(text))})
                        page.close()
                finally:
                    proc.kill()
        finally:
            browser.close()
    return rows


def format_table(rows: list[dict]) -> str:
    head = "| 狀態 | 視窗 | 頁 | 可見行數 | as-of 重複多印 | 其他重複多印 | as-of 重複句（次數） |\n|---|---|---|---|---|---|---|"
    body = []
    for r in rows:
        sents = "；".join(f"{k}×{v}" for k, v in sorted(r["asof"].items(), key=lambda kv: -kv[1])) or "—"
        body.append(f"| {r['case']} | {r['viewport']} | {r['page']} | {r['total_lines']} | {r['asof_redundant']} | {r['other_redundant']} | {sents} |")
    return head + "\n" + "\n".join(body)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--python", default=None)
    ap.add_argument("--cases", default="")
    ap.add_argument("--selftest", action="store_true", help="只跑整條路徑負控（真瀏覽器；失敗 RuntimeError）")
    a = ap.parse_args(argv)
    if a.selftest:
        print(selftest(a.python or sys.executable))
        return 0
    rows = run(a.python or sys.executable, tuple(c for c in a.cases.split(",") if c) or None)
    print(format_table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
