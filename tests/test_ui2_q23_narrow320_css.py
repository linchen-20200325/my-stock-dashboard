"""UI2-NARROW320-NAV-MARGIN（Q23，併入 #1681）：<360px 垂直間距只動 padding／margin，≥360px 逐位元不變。

靜態不變量（真量測證據另見 docs/vnext/newui2_narrow320／realfeed；`p2_nav_margin_160` 由 DEC-137 量測評估）。
"""
from __future__ import annotations

import re

from src.ui2.shell import css

_BLOCK = re.compile(r"@media \(max-width:359px\)\{\n(.*?)\n\}", re.S)   # Q23 區塊（多行；既有 .ui2-top1 的單行 <360 規則不屬 Q23）


def _block() -> str:
    m = _BLOCK.search(css.CSS)
    assert m, "找不到 Q23 的 <360px 區塊"
    return m.group(1)


def test_q23_block_exists_once_and_only_below_360():
    assert len(_BLOCK.findall(css.CSS)) == 1
    assert "min-width:360" not in _block()


def test_q23_block_only_touches_padding_and_margin():
    props = set(re.findall(r"([a-z-]+)\s*:", _block()))
    assert props <= {"padding", "margin"}, props                      # ⛔ 字級／行高／顏色／結構


def test_q23_block_selectors_are_the_approved_six():
    sels = set(re.findall(r"(\.ui2-[a-z0-9-]+)\{", _block()))
    assert sels == {".ui2-qa", ".ui2-qrow", ".ui2-risk", ".ui2-primary-slot", ".ui2-m-l1", ".ui2-pagetitle"}, sels


def test_focus_ring_rules_not_reduced_by_the_merge():
    """併案不得讓焦點環減少：兩條鍵盤焦點環規則仍在（#1681 縮窄版），且 Q23 區塊不含 outline。"""
    assert "outline" not in _block()
    assert css.CSS.count(":has(input:focus-visible):not([data-focused]:not([data-focus-visible])){outline:2px solid currentColor") == 2
