"""New UI2 chip 文字色對比守衛（Visual Fidelity Gate V8 / Exec Spec §1；R6-UI-S1 擴為明亮＋暗色兩套）。

純 CSS 解析：從 `src/ui2/shell/css.py::CSS` 取出 `.ui2-chip--positive/--warning/--danger` 的文字色與 tint，
依 WCAG 2.x 相對亮度公式算對比；文字色須對該主題的頁面底／面板底與「疊 tint 後的底色」皆 ≥ 4.5:1（chip 字級 .78rem＝小字）。
明亮預設＝基礎規則的 color；暗色＝`ui2_dark` 開時的覆寫規則。背景色值取自 R6 palette（常數見本檔頂端）。
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from src.ui2.shell.css import CSS

ROOT = Path(__file__).resolve().parents[1]
MIN_RATIO = 4.5
TONES = ("positive", "warning", "danger")


LIGHT_BGS = ("#F5F7FA", "#FFFFFF")      # R6 明亮：頁面底／面板底（`.stApp` 的 --ui2-bg／--ui2-panel）
DARK_BGS = ("#0D1420", "#162233")       # R6 暗色：頁面底／面板底
DARK_SEL = r"\.stApp:has\(\.st-key-ui2_dark input:checked\) \.ui2-chip--%s\{color:(#[0-9a-fA-F]{6})\}"


def _bgs(theme: str) -> list[tuple[int, int, int]]:
    return [_hex(h) for h in (LIGHT_BGS if theme == "light" else DARK_BGS)]


def _dark_fg(css: str, tone: str) -> tuple[int, int, int]:
    m = re.search(DARK_SEL % tone, css)
    assert m, f"暗色 .ui2-chip--{tone} 覆寫規則不存在"
    return _hex(m.group(1))


def _hex(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    assert len(h) == 6, h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _lum(rgb) -> float:
    def lin(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a, b) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _over(rgb, alpha: float, bg):
    return tuple(a * alpha + b * (1 - alpha) for a, b in zip(rgb, bg))


def _parse(css: str) -> dict[str, tuple[tuple[int, int, int], tuple[int, int, int], float]]:
    out = {}
    for tone in TONES:
        m = re.search(r"\.ui2-chip--%s\{([^}]*)\}" % tone, css)
        assert m, f".ui2-chip--{tone} 規則不存在"
        body = m.group(1)
        col = re.search(r"(?<![-\w])color:(#[0-9a-fA-F]{6})", body)
        tint = re.search(r"background:rgba\((\d+),(\d+),(\d+),([0-9.]+)\)", body)
        assert col and tint, f".ui2-chip--{tone} 缺 color 或 rgba tint：{body}"
        out[tone] = (_hex(col.group(1)), tuple(int(tint.group(i)) for i in (1, 2, 3)), float(tint.group(4)))
    return out


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("tone", TONES)
def test_chip_text_contrast_on_bg_and_on_tint(tone, theme):
    fg0, tint_rgb, alpha = _parse(CSS)[tone]
    fg = fg0 if theme == "light" else _dark_fg(CSS, tone)
    for bg in _bgs(theme):
        assert _ratio(fg, bg) >= MIN_RATIO, f"{theme} {tone} 對底 {_ratio(fg, bg):.2f} < {MIN_RATIO}"
        on_tint = _over(tint_rgb, alpha, bg)
        assert _ratio(fg, on_tint) >= MIN_RATIO, f"{theme} {tone} 對疊 tint 底 {_ratio(fg, on_tint):.2f} < {MIN_RATIO}"


def test_wcag_formula_sanity():
    assert abs(_ratio((255, 255, 255), (0, 0, 0)) - 21.0) < 1e-9
    assert abs(_ratio((119, 119, 119), (255, 255, 255)) - 4.48) < 0.01


def test_tint_and_size_not_changed():
    """本批只換文字色：tint rgba 與 chip 尺寸維持原值。"""
    p = _parse(CSS)
    assert p["positive"][1:] == ((26, 127, 55), 0.12)
    assert p["warning"][1:] == ((183, 121, 31), 0.14)
    assert p["danger"][1:] == ((198, 40, 40), 0.12)
    assert "font-size:.78rem;line-height:1.5" in CSS and "padding:1px 8px" in CSS


@pytest.mark.parametrize("tone,wrong_light", [("positive", "#3fb950"), ("warning", "#d29922"), ("danger", "#ff7b72")])
def test_negative_mutation_dark_colours_on_light_fail(tone, wrong_light):
    """負向突變：明亮預設誤用暗色文字色（對明亮底 ≈2.5:1）必須轉紅——證明守衛有牙。"""
    mutated = re.sub(r"(\.ui2-chip--%s\{color:)#[0-9a-fA-F]{6}" % tone, r"\g<1>" + wrong_light, CSS, count=1)
    assert mutated != CSS
    fg, tint_rgb, alpha = _parse(mutated)[tone]
    assert any(_ratio(fg, bg) < MIN_RATIO or _ratio(fg, _over(tint_rgb, alpha, bg)) < MIN_RATIO for bg in _bgs("light"))


@pytest.mark.parametrize("tone,wrong_dark", [("positive", "#166534"), ("warning", "#92400e"), ("danger", "#991b1b")])
def test_negative_mutation_light_colours_on_dark_fail(tone, wrong_dark):
    """負向突變：暗色覆寫誤用明亮文字色（對暗色底 <3:1）必須轉紅。"""
    mutated = re.sub(DARK_SEL % tone, lambda m: m.group(0).replace(m.group(1), wrong_dark), CSS, count=1)
    assert mutated != CSS
    assert any(_ratio(_dark_fg(mutated, tone), bg) < MIN_RATIO for bg in _bgs("dark"))
