"""W-PROD-R7-LIGHT-SECONDARY-586A82：R7 明亮模式次文字與未知灰＝`#586A82`（客戶 #1199 c7514147633 (5)，取代 `#64748B`）的守衛。

只守 `src/ui2/shell/css.py` 的現況（src 零改動）：
- 明亮 `--ui2-fg2`／`--ui2-k-flat`／`--ui2-unk` 恆為 `#586A82`，不得退回 `#64748B`；
- 暗色規則（`.stApp:has(.st-key-ui2_dark input:checked)`）整組變數值逐值不變（任一值被改即紅）；
- 對 `#F5F7FA`（背景）與 `#FFFFFF`（面板）以 WCAG 2.x 相對亮度公式算出的對比 ≥ 4.5:1（實值寫進斷言訊息）。
重跑：`python -m pytest tests/test_ui2_light_secondary_586a82.py -q`
"""
from __future__ import annotations

import re

from src.ui2.shell import css as C

LIGHT_SECONDARY = "#586A82"
OLD_SECONDARY = "#64748B"
LIGHT_SECONDARY_VARS = ("--ui2-fg2", "--ui2-k-flat", "--ui2-unk")
LIGHT_BACKDROPS = ("#F5F7FA", "#FFFFFF")                    # R7 §2 明亮背景／面板
MIN_RATIO = 4.5

#: 暗色規則整組變數（現況逐值快照；「暗色不變」＝此表不變）。
DARK_VARS = {
    "--ui2-bg": "#0D1420", "--ui2-panel": "#162233", "--ui2-fg": "#E8EEF6", "--ui2-fg2": "#9CAFC4", "--ui2-accent": "#60A5FA",
    "--ui2-link": "#60A5FA", "--ui2-line": "#2A3B52", "--ui2-nav-bg": "#162233", "--ui2-nav-fg": "#E8EEF6", "--ui2-nav-line": "#2A3B52",
    "--ui2-up": "#FF7B7B", "--ui2-down": "#4ADE80", "--ui2-k-up": "#ef5564", "--ui2-k-down": "#25be87", "--ui2-k-flat": "#9aaec0",
    "--ui2-warn": "#FBBF24", "--ui2-err": "#FF7B7B", "--ui2-unk": "#9CAFC4",
}


def _vars(block: str) -> dict:
    return dict(re.findall(r"(--ui2-[a-z0-9-]+):([^;}]+)", block))


def _light_block(css: str) -> str:
    m = re.search(r"\.stApp\{(--ui2-bg:[^}]*)\}", css)
    return m.group(1) if m else ""


def _dark_block(css: str) -> str:
    m = re.search(r"\.stApp:has\(\.st-key-ui2_dark input:checked\)\{(--ui2-bg:[^}]*)\}", css)
    return m.group(1) if m else ""


def _luminance(hex6: str) -> float:
    h = hex6.lstrip("#")
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _violations(css: str, backdrops: tuple = LIGHT_BACKDROPS) -> list:
    bad = []
    light, dark = _vars(_light_block(css)), _vars(_dark_block(css))
    if not light or not dark:
        return ["block-missing"]
    for v in LIGHT_SECONDARY_VARS:
        val = light.get(v, "").strip()
        if val.upper() != LIGHT_SECONDARY:
            bad.append(f"light:{v}={val}")
            continue
        for bg in backdrops:
            r = contrast(val, bg)
            if r < MIN_RATIO:
                bad.append(f"contrast:{v} on {bg}={r:.3f}")
    if OLD_SECONDARY.lower() in _light_block(css).lower():
        bad.append("old-64748B-present")
    for k in sorted(set(dark) | set(DARK_VARS)):
        if dark.get(k, "").strip() != DARK_VARS.get(k):
            bad.append(f"dark:{k}")
    return bad


def test_light_secondary_is_586a82_dark_unchanged_and_contrast_meets_wcag_aa():
    assert _violations(C.CSS) == []
    light = _vars(_light_block(C.CSS))
    for v in LIGHT_SECONDARY_VARS:
        for bg in LIGHT_BACKDROPS:
            r = contrast(light[v].strip(), bg)
            assert r >= MIN_RATIO, f"{v} {light[v]} on {bg}: {r:.3f}:1 < {MIN_RATIO}"
    # 實值（WCAG 2.x）：#586A82 對 #F5F7FA＝5.151:1、對 #FFFFFF＝5.528:1（重算：contrast('#586A82', bg)）
    assert round(contrast("#586A82", "#F5F7FA"), 3) == 5.151
    assert round(contrast("#586A82", "#FFFFFF"), 3) == 5.528


def test_old_64748b_would_fail_aa_on_the_page_background():
    """為何不能退回 #64748B：對 #F5F7FA 僅 4.434:1（< 4.5），對 #FFFFFF 為 4.759:1。"""
    assert round(contrast(OLD_SECONDARY, "#F5F7FA"), 3) == 4.434 and contrast(OLD_SECONDARY, "#F5F7FA") < MIN_RATIO
    assert round(contrast(OLD_SECONDARY, "#FFFFFF"), 3) == 4.759


def test_guard_negative_controls_each_mutation_turns_red():
    base = C.CSS
    light = _light_block(base)
    assert light.count("--ui2-fg2:#586A82") == 1 and light.count("--ui2-k-flat:#586A82") == 1 and light.count("--ui2-unk:#586A82") == 1
    for v in LIGHT_SECONDARY_VARS:                                                   # 任一明亮變數退回 #64748B ⇒ 紅
        mutated = base.replace(f"{v}:#586A82", f"{v}:{OLD_SECONDARY}", 1)
        assert mutated != base
        got = _violations(mutated)
        assert any(x.startswith(f"light:{v}=") for x in got), (v, got)
    lighter = base.replace("--ui2-fg2:#586A82", "--ui2-fg2:#7B8CA3", 1)               # 換成對比不足的灰 ⇒ 紅（值與對比各自被抓）
    assert any(x.startswith("light:--ui2-fg2=") for x in _violations(lighter))
    for k, val in DARK_VARS.items():                                                  # 暗色任一值被改 ⇒ 紅
        dark_rule = _dark_block(base)
        assert f"{k}:{val}" in dark_rule, k
        mutated = base.replace(dark_rule, dark_rule.replace(f"{k}:{val}", f"{k}:#010203", 1), 1)
        assert mutated != base
        assert f"dark:{k}" in _violations(mutated), k


def test_contrast_guard_has_teeth_independent_of_the_equality_check():
    """即使值仍是 #586A82，若背景色票被調深使對比 < 4.5，對比判準也要紅（門檻本身有咬）。"""
    got = _violations(C.CSS, backdrops=("#F5F7FA", "#6B7F99"))
    assert any(x.startswith("contrast:--ui2-fg2 on #6B7F99=") for x in got), got
    assert _violations(C.CSS, backdrops=("#F5F7FA", "#FFFFFF")) == []
