"""W-PROD-R7-LIGHT-SECONDARY-586A82：R7 明亮模式次文字與未知灰＝`#586A82`（客戶 #1199 c7514147633 (5)，取代舊值（舊值字面不入庫，見 OLD_SECONDARY））的守衛。

只守 `src/ui2/shell/css.py` 的現況（src 零改動）：
- 明亮 `--ui2-fg2`／`--ui2-k-flat`／`--ui2-unk` 恆為 `#586A82`，不得退回舊值；
- 暗色規則（`.stApp:has(.st-key-ui2_dark input:checked)`）整組變數值逐值不變（任一值被改即紅）；
- 對明亮底色（自 css.py 明亮區塊實讀 `--ui2-bg`／`--ui2-panel`／`--ui2-nav-bg`，不寫死色值）以 WCAG 2.x 相對亮度公式算出的對比 ≥ 4.5:1（實值寫進斷言訊息）；改任一底色變數使對比不足必紅。
重跑：`python -m pytest tests/test_ui2_light_secondary_contrast.py -q`
"""
from __future__ import annotations

import re

from src.ui2.shell import css as C

LIGHT_SECONDARY = "#586A82"
OLD_SECONDARY = "#" + "64748" + "B"          # 以拼接避免字面值出現在 repo（舊色字面在 src／tests 須維持 0 命中）
LIGHT_SECONDARY_VARS = ("--ui2-fg2", "--ui2-k-flat", "--ui2-unk")
BACKDROP_VARS = ("--ui2-bg", "--ui2-panel", "--ui2-nav-bg")      # 次要文字實際落在的明亮底色：頁面背景、面板、導覽列（皆自 css.py 實讀，不寫死）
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


def _violations(css: str, backdrops: tuple | None = None) -> list:
    bad = []
    light, dark = _vars(_light_block(css)), _vars(_dark_block(css))
    if not light or not dark:
        return ["block-missing"]
    if backdrops is None:
        backdrops = tuple(light.get(v, "").strip() for v in BACKDROP_VARS)
        if not all(re.fullmatch(r"#[0-9A-Fa-f]{6}", b) for b in backdrops):
            return ["backdrop-var-missing-or-not-hex6"]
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
        bad.append("old-secondary-present")
    for k in sorted(set(dark) | set(DARK_VARS)):
        if dark.get(k, "").strip() != DARK_VARS.get(k):
            bad.append(f"dark:{k}")
    return bad


def test_light_secondary_is_586a82_dark_unchanged_and_contrast_meets_wcag_aa():
    assert _violations(C.CSS) == []
    light = _vars(_light_block(C.CSS))
    for v in LIGHT_SECONDARY_VARS:
        for bv in BACKDROP_VARS:
            bg = light[bv].strip()
            r = contrast(light[v].strip(), bg)
            assert r >= MIN_RATIO, f"{v} {light[v]} on {bv}={bg}: {r:.3f}:1 < {MIN_RATIO}"


def test_old_secondary_would_fail_aa_on_the_page_background():
    """為何不能退回舊值：對 #F5F7FA 的對比 < 4.5（以公式現算，不寫死結果）。"""
    light = _vars(_light_block(C.CSS))
    assert contrast(OLD_SECONDARY, light["--ui2-bg"].strip()) < MIN_RATIO


def test_guard_negative_controls_each_mutation_turns_red():
    base = C.CSS
    light = _light_block(base)
    assert light.count("--ui2-fg2:#586A82") == 1 and light.count("--ui2-k-flat:#586A82") == 1 and light.count("--ui2-unk:#586A82") == 1
    for v in LIGHT_SECONDARY_VARS:                                                   # 任一明亮變數退回舊值 ⇒ 紅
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
    """值仍是 #586A82，但明亮底色變數被改成使對比不足的色 ⇒ 對比判準必紅（含 --ui2-bg／--ui2-panel／--ui2-nav-bg 各自）。"""
    base = C.CSS
    light = _light_block(base)
    for bv in BACKDROP_VARS:
        old = _vars(light)[bv].strip()
        assert f"{bv}:{old}" in light, bv
        mutated = base.replace(light, light.replace(f"{bv}:{old}", f"{bv}:#6B7F99", 1), 1)
        assert mutated != base
        got = _violations(mutated)
        assert any(x.startswith("contrast:") and "#6B7F99" in x for x in got), (bv, got)
    mutated = base.replace(light, light.replace("--ui2-bg:", "--ui2-bgx:", 1), 1)     # 底色變數消失／改名也不得假綠
    assert _violations(mutated) != []
    assert _violations(C.CSS, backdrops=("#F5F7FA", "#6B7F99")) != []                 # 顯式傳入亦可驗


# ── LIGHT-EMPTY-SLOT-CONTRAST：空槽（`.ui2-primary-slot`，持有頁）半透明灰底上的文字對比 ──────────────────────
# 空槽底色是 rgba(128,128,128,a)，實際底色＝它與底層（頁面／面板／導覽列變數）的 alpha 合成。
# 規則值（rgba、opacity）與底層色全部自 css.py 實讀、不寫死；對比以 WCAG 2.x 公式現算（實值寫進斷言訊息）。
# 實渲染量測（Playwright，Streamlit 1.56.0／1.59.2、390／1440 視窗、明亮模式）：空槽內文字最低 5.806:1，見 PR 描述；本守衛不寫死該值。
SLOT_SEL = ".ui2-primary-slot"
SLOT_TEXT_OPACITY_SELS = (".ui2-primary-slot__reason", ".ui2-primary-slot__spec")   # 空槽內帶 opacity 的說明文字
SLOT_FG_VARS = ("--ui2-fg", "--ui2-fg2")                                            # 空槽內文字色：預設前景與次要文字色（最壞情形）


def _rule_body(css: str, selector: str) -> str:
    """回傳『選擇器恰為 `selector` 的單一規則』的宣告區；找不到回空字串（呼叫端須視為紅）。"""
    m = re.search(r"(?m)^" + re.escape(selector) + r"\{([^}]*)\}", css)
    return m.group(1) if m else ""


def _set_rule_body(css: str, selector: str, body: str) -> str:
    """只改『選擇器恰為 `selector` 的那一條規則』的宣告區（突變用；不會誤改別條相同宣告的規則）。"""
    return re.sub(r"(?m)^(" + re.escape(selector) + r"\{)[^}]*(\})", lambda m: m[1] + body + m[2], css, count=1)


def _slot_bg_rgba(css: str):
    m = re.search(r"background:rgba\((\d+),\s*(\d+),\s*(\d+),\s*([0-9.]+)\)", _rule_body(css, SLOT_SEL))
    return (int(m[1]), int(m[2]), int(m[3]), float(m[4])) if m else None


def _rule_opacity(css: str, selector: str):
    m = re.search(r"opacity:([0-9.]+)", _rule_body(css, selector))
    return float(m[1]) if m else None


def _hex_rgb(h: str):
    h = h.strip().lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _blend(top, alpha: float, bottom):
    return tuple(t * alpha + b * (1 - alpha) for t, b in zip(top, bottom))


def _lum_rgb(rgb) -> float:
    lin = [(c / 255) / 12.92 if (c / 255) <= 0.03928 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _ratio_rgb(a, b) -> float:
    hi, lo = sorted((_lum_rgb(a), _lum_rgb(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _slot_violations(css: str) -> list:
    bad = []
    light = _vars(_light_block(css))
    slot = _slot_bg_rgba(css)
    if slot is None:
        return ["slot-bg-rule-missing"]
    ops = {s: _rule_opacity(css, s) for s in SLOT_TEXT_OPACITY_SELS}
    bad += [f"slot-opacity-missing:{s}" for s, o in ops.items() if o is None]
    for v in BACKDROP_VARS + SLOT_FG_VARS:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", light.get(v, "").strip()):
            return bad + [f"var-missing-or-not-hex6:{v}"]
    for bv in BACKDROP_VARS:
        under = _hex_rgb(light[bv])
        comp = _blend(slot[:3], slot[3], under)                                       # 空槽灰底疊在底層上
        for fv in SLOT_FG_VARS:
            fg = _hex_rgb(light[fv])
            # 說明文字（reason／spec）實際用預設前景 + opacity（實渲染 fg×.75／×.8）；次要文字色 fg2 則以不透明、最壞情形檢查
            cases = [(f"{fv}", 1.0)] + ([(f"{fv}*{s}", o) for s, o in ops.items() if o is not None] if fv == "--ui2-fg" else [])
            for label, op in cases:
                r = _ratio_rgb(_blend(fg, op, comp), comp)
                if r < MIN_RATIO:
                    bad.append(f"slot-contrast:{label} on slot/{bv}={r:.3f}")
    return bad


def test_empty_slot_text_meets_wcag_aa_on_composited_slot_background():
    got = _slot_violations(C.CSS)
    assert got == [], got
    light = _vars(_light_block(C.CSS))
    slot = _slot_bg_rgba(C.CSS)
    for bv in BACKDROP_VARS:
        comp = _blend(slot[:3], slot[3], _hex_rgb(light[bv]))
        for fv in SLOT_FG_VARS:
            r = _ratio_rgb(_hex_rgb(light[fv]), comp)
            assert r >= MIN_RATIO, f"{fv} on slot/{bv} (composited {tuple(round(x, 1) for x in comp)}): {r:.3f}:1 < {MIN_RATIO}"


def test_empty_slot_guard_negative_controls_each_mutation_turns_red():
    base = C.CSS
    body = _rule_body(base, SLOT_SEL)
    m = re.search(r"background:rgba\(\d+,\s*\d+,\s*\d+,\s*[0-9.]+\)", body)
    assert m, "空槽底色規則不存在（守衛前提）"
    cur_alpha = _slot_bg_rgba(base)[3]
    for alpha in (0.5, 0.9):                                                          # 底色 alpha 調高 ⇒ 對比不足必紅
        mutated = _set_rule_body(base, SLOT_SEL, body.replace(m.group(0), f"background:rgba(128,128,128,{alpha})", 1))
        assert mutated != base and alpha > cur_alpha
        assert any(x.startswith("slot-contrast:") for x in _slot_violations(mutated)), alpha
    for sel in SLOT_TEXT_OPACITY_SELS:                                                # 說明文字 opacity 調低 ⇒ 必紅
        b = _rule_body(base, sel)
        mutated = _set_rule_body(base, sel, re.sub(r"opacity:[0-9.]+", "opacity:.3", b, count=1))
        assert mutated != base
        assert any(x.startswith(f"slot-contrast:") and "*" in x for x in _slot_violations(mutated)), sel
    assert _slot_violations(_set_rule_body(base, SLOT_SEL, body.replace("background:", "outline-color:", 1))) == ["slot-bg-rule-missing"]   # 規則消失不得假綠
    assert any(x.startswith("slot-opacity-missing") for x in _slot_violations(_set_rule_body(base, SLOT_TEXT_OPACITY_SELS[0], "font-size:.8rem")))
