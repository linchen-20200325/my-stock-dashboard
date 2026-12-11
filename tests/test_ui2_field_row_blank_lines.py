"""`field_row_html` 空白行缺陷（NUI2 逐檔表唯一 P：舊 `test_v2_card_blank_line_guard` 的 UI2 面）。

缺陷：`st.markdown(..., unsafe_allow_html=True)` 的 HTML 區塊遇到空白行即中斷，其後文字漏到卡外。欄位值（如 Sheet 原值）可能帶 `\\n\\n`、
`\\r\\n\\r\\n`、`\\r\\r`、`\\n  \\n`。修法：`field_row_html` 輸出前把連續空白行收成**單一換行**（不改文字內容、不加字樣）。
本檔含：①四型紅燈證據（修前＝紅）②文字內容保留（順序、escape）③負控：無空白行輸入逐位元與修前實作相同（`_reference_field_row_html`＝修前原式，
由同一批 helper 重組）④突變自證。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract.models import FieldState, FieldVM, FreshnessInfo
from src.ui2.components import html as H

_BLANK = re.compile(r"\n[ \t]*\r?\n|\r\r|\r\n[ \t]*\r?\n|\r[ \t]*\r")
FOUR_TYPES = ["A\n\nB", "A\r\n\r\nB", "A\r\rB", "A\n  \nB"]


def _reference_field_row_html(field: FieldVM, *, hide_label: bool = False) -> str:
    """修前（origin/main）`field_row_html` 的原式——負控基準；若將來刻意改版，須同 PR 更新並說明。"""
    value = H.escape(field.value_text) if field.value_text is not None else ""
    detail = f'<div class="ui2-row__detail">{H.escape(field.detail)}</div>' if H.shown(field.detail) else ""
    label = "" if hide_label else f'<div class="ui2-row__label">{H.escape(field.label)}</div>'
    return (f'<div class="ui2-row" data-axis="{field.layer}" data-state="{H._state_attr(field)}">'
            f'{label}'
            f'<div class="ui2-row__body"><span class="ui2-row__value">{value}</span>'
            f'{H.status_chip_html(field)}</div>{detail}</div>')


def _ok(v: str) -> FieldVM:
    return FieldVM("標籤", FieldState.OK, value_text=v)


def _unavail(detail: str) -> FieldVM:
    return FieldVM("標籤", FieldState.UNAVAILABLE, status_text="🔴 來源目前不可用", detail=detail)


@pytest.mark.parametrize("v", FOUR_TYPES)
def test_value_with_blank_line_never_emits_a_blank_line(v):
    assert _BLANK.search(H.field_row_html(_ok(v))) is None


@pytest.mark.parametrize("v", FOUR_TYPES)
def test_detail_and_label_with_blank_line_never_emit_a_blank_line(v):
    assert _BLANK.search(H.field_row_html(_unavail(v))) is None
    assert _BLANK.search(H.field_row_html(FieldVM(v, FieldState.OK, value_text="x"))) is None
    assert _BLANK.search(H.field_row_html(FieldVM("標籤", FieldState.OK, value_text="x",
                                                  freshness=FreshnessInfo(as_of=None, source=v)))) is None


@pytest.mark.parametrize("v", FOUR_TYPES)
def test_text_content_is_preserved_in_order_and_still_escaped(v):
    out = H.field_row_html(_ok(v.replace("B", "<b>&B")))
    assert "A" in out and "&lt;b&gt;&amp;B" in out and out.index("A") < out.index("&lt;b&gt;")
    assert "<b>" not in out


def test_collapses_to_a_single_newline_only():
    assert H.collapse_blank_lines("A\n\n\n\nB") == "A\nB"
    assert H.collapse_blank_lines("A\r\n\r\n  \r\nB") == "A\nB"
    assert H.collapse_blank_lines("A\nB\r\nC\rD") == "A\nB\r\nC\rD"          # 單一換行（含 \r\n、\r）原樣保留


ORDINARY = ["", "2330", "0.5", "<b>&'\"", "第一行\n第二行", "第一行\r\n第二行", "尾端換行\n", "  前後空白  ", "全形　空白", "⬜ 資料未備"]


@pytest.mark.parametrize("v", ORDINARY)
@pytest.mark.parametrize("hide", [False, True])
def test_negative_control_ordinary_values_are_byte_identical_to_before(v, hide):
    f = _ok(v)
    assert H.field_row_html(f, hide_label=hide) == _reference_field_row_html(f, hide_label=hide)


def test_negative_control_other_states_and_none_value_byte_identical():
    for f in (FieldVM("標籤", FieldState.MISSING, status_text="⬜ 資料未備"),
              _unavail("連線逾時"), FieldVM("標籤", FieldState.OK, value_text="x",
                                            freshness=FreshnessInfo(as_of="2026-12-10", source="來源"))):
        assert H.field_row_html(f) == _reference_field_row_html(f)


def test_reference_really_has_the_defect_so_the_evidence_tests_have_teeth():
    """基準（修前原式）對四型輸入確實含空白行＝本缺陷可重現；若此測轉紅，代表基準被改動或缺陷定義變了。"""
    for v in FOUR_TYPES:
        assert _BLANK.search(_reference_field_row_html(_ok(v))) is not None
