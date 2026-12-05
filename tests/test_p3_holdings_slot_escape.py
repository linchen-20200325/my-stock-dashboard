"""P3 個人持股唯讀接入 —— 持股槽 HTML 出口的 escape 守衛（O 非作者 QA #1199 c7430637185 建議 2）。

背景：L1 對 ticker 只做 `.strip()`，沒有字元白名單；`hold_table_html(slot)` 在 `slot is not None` 時把
`slot.value_text`（含 Sheet 讀回的 ticker）與 `slot.detail` 放進 `st.markdown(unsafe_allow_html=True)` 的 HTML。
此處守住兩個出口各自的 `escape(...)`：拿掉任一個，本檔必須紅（突變驗證見 PR 描述）。

斷言方式：不用「輸出字串不含 `<img`」這種容易被轉義前後的子字串誤導的寫法，而是用 `html.parser` 解析輸出，
斷言 (a) 沒有 img／script 標籤、(b) 沒有任何 `on*` 屬性、(c) 解析出的**文字節點**逐字等於原始惡意字串（＝它被當文字顯示）。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

from html.parser import HTMLParser

import pytest

from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.models import FieldState, FieldVM
from src.ui2.components.html import hold_table_html
from tests.test_p3_holdings_shell import noop, start, view

PAYLOADS = [
    "<img src=x onerror=alert(1)>",
    "</div><script>alert(1)</script>",
    "&amp;",
    "\"'",
    "\" onmouseover=\"alert(1)\" x=\"'><svg onload=alert(1)>",
]
PAYLOAD_IDS = ["img_onerror", "close_div_script", "entity_amp", "quotes", "attr_break_svg"]


class _Probe(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[str] = []
        self.on_attrs: list[tuple[str, str]] = []
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.on_attrs += [(tag, k) for k, _ in attrs if k.lower().startswith("on")]

    def handle_data(self, data):
        self.text.append(data)


def probe(html: str) -> _Probe:
    p = _Probe()
    p.feed(html)
    p.close()
    return p


def assert_inert(html: str, payload: str) -> None:
    p = probe(html)
    assert not {"img", "script", "svg", "iframe"} & set(p.tags), p.tags
    assert p.on_attrs == [], p.on_attrs
    assert any(payload in t for t in p.text), (payload, p.text)         # 以文字節點原樣顯示（＝確實被轉義過）


def slot(*, value_text=None, detail=None) -> FieldVM:
    return FieldVM("持股清單", FieldState.OK, value_text=value_text if value_text is not None else "2330（lots 3）", detail=detail)


# ════════════════════════════════════════════════════════════════════
# (a) 單元層：直接呼叫 hold_table_html
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_value_text_is_escaped_in_hold_table_slot(payload):
    out = hold_table_html(slot(value_text=payload))
    assert_inert(out, payload)
    if "<" in payload:
        assert "&lt;" in out


@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_detail_is_escaped_in_hold_table_slot(payload):
    out = hold_table_html(slot(detail=payload))
    assert_inert(out, payload)
    if "<" in payload:
        assert "&lt;" in out


def test_ampersand_payload_is_double_escaped_not_decoded():
    """`&amp;` 是使用者資料不是 HTML 實體：輸出必須是 `&amp;amp;`（畫面顯示字面 `&amp;`），不得被當成 `&`。"""
    assert "&amp;amp;" in hold_table_html(slot(value_text="&amp;"))
    assert "&amp;amp;" in hold_table_html(slot(detail="&amp;"))


def test_both_fields_escaped_together():
    a, b = PAYLOADS[0], PAYLOADS[1]
    p = probe(hold_table_html(slot(value_text=a, detail=b)))
    assert not {"img", "script"} & set(p.tags) and p.on_attrs == []
    joined = "".join(p.text)
    assert a in joined and b in joined


# ════════════════════════════════════════════════════════════════════
# (b) 端到端：AppTest（惡意 ticker → L3 VM → hold_table_html → st.markdown）
# ════════════════════════════════════════════════════════════════════
EVIL_TICKER = "<img src=x onerror=alert(1)>"
EVIL_ROWS = (HoldingRowView(EVIL_TICKER, 3, 600.5), HoldingRowView("</div><script>alert(1)</script>", None, 150))
EVIL_PANEL = HoldingsPanel(view(S.AUTHORIZED, rows=EVIL_ROWS, rows_seen=2, read_at="2026-01-01T00:00:00+00:00"),
                           on_reload=noop, on_logout=noop)


def test_end_to_end_malicious_ticker_never_becomes_a_tag_in_any_markdown():
    at = start(EVIL_PANEL)
    blocks = [m.value for m in at.markdown]
    table = [b for b in blocks if 'data-ui2-l1="hold_table"' in b]
    assert len(table) == 1                                                      # 守衛不是空轉：持股槽真的畫了
    for b in blocks:                                                            # 整頁每一塊 markdown 都不得出現惡意標籤／屬性
        p = probe(b)
        assert not {"img", "script"} & set(p.tags), (p.tags, b[:200])
        assert p.on_attrs == [], (p.on_attrs, b[:200])
    shown = "".join(probe(table[0]).text)
    assert EVIL_ROWS[0].ticker in shown and EVIL_ROWS[1].ticker in shown        # 惡意字串以文字顯示（已轉義）
    assert "&lt;img" in table[0] and "&lt;script&gt;" in table[0]
