"""tests/test_risk_radar_vix_revert_chain.py — Q6 Phase 2（R 路徑 `_signal_vix_level` 壞值→無資料）的還原鏈新頭節。

本批改 `src/compute/risk/risk_radar.py`，該檔被 C1 還原鏈（`c1_revert_for`）以「新寫法 → 舊寫法」錨點還原成基底 sha256；
本批改動落在其比對範圍之內 ⇒ 在鏈頭**往前再接一節**：`c1_revert_for` 開頭先呼叫本節 `risk_radar_vix_revert_for`
（比照 #1614 `station_vix_revert_for`；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（可重跑：`git show <base>:src/compute/risk/risk_radar.py | sha256sum`）。測試不依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_REL = "src/compute/risk/risk_radar.py"
RR_VIX_BASE_SHA = "4b955b9acfb44e3fa3b78aa6ac419db2c64adf01569cc2f107095e70aa5d0a8b"
RR_VIX_REVERT_PAIRS = (('from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none  # Q6 Phase 2：L0 壞值判定\n', ''), ('        # Q6 Phase 2：末筆 cur 壞值（NaN／±inf／≤0／>VIX_FETCH_MAX）→ 無資料（Fail Loud；不再把 NaN 判成 🟢 平靜）。\n        # 沿用既有 empty 呈現（note／signal 皆既有字串）；有效值路徑輸出不變。\n        if vix_value_or_none(cur, upper=VIX_FETCH_MAX) is None:\n            return _empty(label="Yahoo ^VIX 日線")\n        # cur 有效、prev 壞（含 0）：只以 cur 走既有 25／30 絕對門檻；略過 delta 規則與 delta 文字，prev 欄 None（Missing≠0）。\n        prev_ok = vix_value_or_none(prev, upper=VIX_FETCH_MAX) is not None\n        delta_pct = (cur - prev) / prev * 100 if prev_ok else 0.0\n        if cur >= VIX_PANIC_LEVEL or (prev_ok and delta_pct >= 20):\n            lvl = 2\n        elif cur >= VIX_WARN_LEVEL or (prev_ok and delta_pct >= 10):\n            lvl = 1\n        else:\n            lvl = 0\n        if prev_ok:\n            note = (f"VIX={cur:.1f}（單日 {delta_pct:+.1f}%）"\n                    f"｜>{VIX_PANIC_LEVEL:.0f} 或 +20% 為紅燈")\n        else:\n            note = f"VIX={cur:.1f}｜>{VIX_PANIC_LEVEL:.0f} 或 +20% 為紅燈"\n', '        delta_pct = (cur - prev) / prev * 100 if prev else 0.0\n        if cur >= VIX_PANIC_LEVEL or delta_pct >= 20:\n            lvl = 2\n        elif cur >= VIX_WARN_LEVEL or delta_pct >= 10:\n            lvl = 1\n        else:\n            lvl = 0\n        note = (f"VIX={cur:.1f}（單日 {delta_pct:+.1f}%）"\n                f"｜>{VIX_PANIC_LEVEL:.0f} 或 +20% 為紅燈")\n'), ('return _build(lvl, round(cur, 2), round(prev, 2) if prev_ok else None, note,', 'return _build(lvl, round(cur, 2), round(prev, 2), note,'))


def risk_radar_vix_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != _REL:
        return code
    counts = [code.count(new) for new, _old in RR_VIX_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} RR-VIX 還原組錨點漂移 {counts}"
    for new, old in RR_VIX_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_risk_radar_vix_revert_is_exact_base_source():
    code = risk_radar_vix_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == RR_VIX_BASE_SHA
