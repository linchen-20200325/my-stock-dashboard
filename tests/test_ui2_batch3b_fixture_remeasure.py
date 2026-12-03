"""R23.178：batch3b（FAKE 六場景×手機市場頁）判定的『同等覆蓋重驗』——只在測試 harness 內，**非產品驗收**。

背景：`docs/vnext/newui2_batch3b/**` 是 FAKE 六場景的**凍結歷史證據**（FAKE 軸已自產品移除，無法重產；檔案 sha256 由
`tests/test_ui2_real_feed.py::test_batch3b_frozen_evidence_*` 釘死）。為不讓『FAKE 場景版面判定』這個覆蓋隨之消失，這裡以
`tests/ui2_viewport/fake_launcher.py`（測試專用入口；產品入口不接受任何 FAKE 開關）在真 chromium 裡重新量測同一批
（手機 390×844、📊 市場頁、六場景＋壓力態），並斷言與凍結證據**判定等價**。
⛔ 輸出一律不寫入 docs/vnext/**（不寫檔，只在記憶體比對）；⛔ 本檔量到的結果**不是**現行產品證據。
"""
from __future__ import annotations

import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_FROZEN = ROOT / "docs" / "vnext" / "newui2_batch3b" / "viewport_measurements.json"
SIX = ("cold", "loaded", "stale", "unavailable", "missing", "not_evaluated")      # 凍結證據中手機市場頁的六場景
POS_TOL = 1.0     # 元素 top／bottom、nav_margin_after_risk 與凍結證據的容許差（px；版面同源、字型相同時應為 0）


def _frozen_mobile_market() -> tuple[dict[str, dict], dict[str, dict]]:
    d = json.loads(_FROZEN.read_text(encoding="utf-8"))
    mk = {r["scenario"]: r for r in d["results"] if r["page"] == "p4_market" and r["viewport_name"] == "mobile" and r.get("mode") is None}
    st = {r["scenario"]: r for r in d["results"] if r["page"] == "p4_market" and r["viewport_name"] == "mobile" and r.get("mode") == "stress"}
    return mk, st


def test_the_remeasured_scenario_set_is_exactly_the_frozen_one():
    mk, st = _frozen_mobile_market()
    assert set(mk) == set(SIX) == set(st) and len(mk) == 6 == len(st)


def check_equivalent(new: dict, old: dict, *, stress: bool) -> list[str]:
    """新量測 record 對凍結 record 的等價判定：同通過態、無失敗、元素集合相同、位置在容許差內、水平捲動相同；
    市場頁特有：nav_margin_after_risk ≥ risk_line_height、CTA（q4）在今日結論（concl）之前；壓力態：可達（gap ≥ 0）。"""
    bad: list[str] = []
    if new["pass"] is not True or new["failures"]:
        bad.append(f"新量測未通過：{new['failures']}")
    if old["pass"] != new["pass"]:
        bad.append(f"通過態與凍結證據不同：{old['pass']} vs {new['pass']}")
    nq, oq = {e["q"]: e for e in new["elements"]}, {e["q"]: e for e in old["elements"]}
    if set(nq) != set(oq):
        bad.append(f"元素集合不同：{sorted(nq)} vs {sorted(oq)}")
    for q in sorted(set(nq) & set(oq)):
        for k in ("top", "bottom"):
            if abs(nq[q][k] - oq[q][k]) > POS_TOL:
                bad.append(f"{q}.{k} 偏差 {nq[q][k] - oq[q][k]:+.1f}px > {POS_TOL}")
    if new["hscroll"] != old["hscroll"]:
        bad.append(f"水平捲動量測不同：{new['hscroll']} vs {old['hscroll']}")
    if new["viewport"] != old["viewport"]:
        bad.append("viewport 不同")
    if "q4" not in nq or "concl" not in nq or nq["q4"]["bottom"] > nq["concl"]["top"] + 0.5:
        bad.append("CTA 不在今日結論之前")
    if stress:
        g, og = new["stress"]["scroll_end_gap_to_nav"], old["stress"]["scroll_end_gap_to_nav"]
        if g is None or g < 0:
            bad.append(f"壓力態內容被導覽遮住：gap={g}")
        elif og is not None and abs(g - og) > POS_TOL:
            bad.append(f"壓力態 gap 與凍結證據偏差 {g - og:+.1f}px")
    else:
        b, ob = new["batch3"], old["batch3"]
        if b["nav_margin_after_risk"] is None or b["nav_margin_after_risk"] < b["risk_line_height"]:
            bad.append(f"nav_margin_after_risk {b['nav_margin_after_risk']} < 1 行行高 {b['risk_line_height']}")
        if ob["nav_margin_after_risk"] is not None and abs(b["nav_margin_after_risk"] - ob["nav_margin_after_risk"]) > POS_TOL:
            bad.append(f"nav_margin_after_risk 與凍結證據偏差 {b['nav_margin_after_risk'] - ob['nav_margin_after_risk']:+.1f}px")
    return bad


def test_equivalence_checker_has_teeth():
    mk, st = _frozen_mobile_market()
    import copy
    ok = copy.deepcopy(mk["loaded"])
    assert check_equivalent(ok, mk["loaded"], stress=False) == []
    for name, fn in [("CTA 移到結論之後", lambda r: next(e for e in r["elements"] if e["q"] == "q4").update(top=400.0, bottom=450.0)),
                     ("元素偏移", lambda r: next(e for e in r["elements"] if e["q"] == "concl").update(top=300.0, bottom=330.0)),
                     ("margin 不足", lambda r: r["batch3"].update(nav_margin_after_risk=1.0)),
                     ("未通過", lambda r: r.update({"pass": False, "failures": {"x": ["y"]}}))]:
        m = copy.deepcopy(mk["loaded"])
        fn(m)
        assert check_equivalent(m, mk["loaded"], stress=False), name
    s = copy.deepcopy(st["loaded"])
    s["stress"]["scroll_end_gap_to_nav"] = -5.0
    assert check_equivalent(s, st["loaded"], stress=True)


@pytest.mark.slow
@pytest.mark.ui2_browser
def test_fake_six_scenarios_mobile_market_remeasured_in_harness_equivalent_to_frozen_batch3b():
    """真 chromium＋fake_launcher：六場景各量一次手機市場頁（＋壓力態），與凍結的 batch3b 判定等價。輸出不落地。"""
    from tests.ui2_browser import launch_or_fail, require_browser
    from tests.ui2_viewport import measure_viewport as MV
    mk_old, st_old = _frozen_mobile_market()
    vw, vh = MV.VIEWPORTS["mobile"]
    proc, url = MV.start_server(ROOT, entry="tests/ui2_viewport/fake_launcher.py")
    problems: list[str] = []
    try:
        with require_browser()() as p:
            b = launch_or_fail(p)
            try:
                for sc in SIX:
                    pg = b.new_page(viewport={"width": vw, "height": vh})
                    pg.goto(f"{url}/?fx_scenario={sc}")
                    pg.wait_for_selector(".ui2-qa", timeout=40000)
                    MV.click_nav(pg, "📊 市場")
                    pg.wait_for_selector(f'[data-ui2-page="p4_market"][data-ui2-scenario="{sc}"]', timeout=30000)
                    pg.wait_for_timeout(300)
                    rec = MV._record(pg, "mobile", vw, vh, "p4_market", sc, feed="fake")
                    problems += [f"{sc}: {x}" for x in check_equivalent(rec, mk_old[sc], stress=False)]
                    srec = MV._record_stress(pg, "mobile", vw, vh, sc, feed="fake")
                    problems += [f"{sc}/stress: {x}" for x in check_equivalent(srec, st_old[sc], stress=True)]
                    pg.close()
            finally:
                b.close()
    finally:
        proc.kill()
    assert problems == [], problems
