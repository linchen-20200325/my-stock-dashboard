"""P3 個人持股唯讀接入 —— 持股槽 HTML 出口的 escape 守衛（O 非作者 QA #1199 c7430637185 建議 2）。

背景：L1 對 ticker 只做 `.strip()`，沒有字元白名單；`hold_table_html(slot)` 在 `slot is not None` 時把
`slot.value_text`（含 Sheet 讀回的 ticker）與 `slot.detail` 放進 `st.markdown(unsafe_allow_html=True)` 的 HTML。
此處守住兩個出口各自的 `escape(...)`：拿掉任一個，本檔必須紅（突變驗證見 PR 描述）。
同一個惡意 ticker 另會經 holdings_vm 流入 👤 我的頁 `portfolio` 資料卡（`metric_card_html` 的 value_text；O 建議 3），
本檔也守住 `metric_card_html` 的 value_text／detail／title／card_id 出口（單元層＋👤 頁端到端）。

斷言方式：不用「輸出字串不含 `<img`」這種容易被轉義前後的子字串誤導的寫法，而是用 `html.parser` 解析輸出，
斷言 (a) 沒有 img／script／svg／iframe 標籤、(b) 沒有任何 `on*` 屬性、(c) 解析出的文字節點中**恰有一個逐字等於**原始惡意字串
（`==`，不是子字串：double-escape 會多出一層 `&amp;`，解析後節點不再等於原字串，子字串比對會漏掉它）。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

from html.parser import HTMLParser

import pytest

from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.models import CardVM, FieldState, FieldVM
from shared.ui2_contract.pages import P4_ME
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY
from src.ui2.components.html import hold_table_html, metric_card_html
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
        self.attrs: list[tuple[str, str, str | None]] = []
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.on_attrs += [(tag, k) for k, _ in attrs if k.lower().startswith("on")]
        self.attrs += [(tag, k, v) for k, v in attrs]

    def handle_data(self, data):
        self.text.append(data)


def probe(html: str) -> _Probe:
    p = _Probe()
    p.feed(html)
    p.close()
    return p


def assert_inert(html: str, payload: str) -> None:
    """輸出無注入標籤／事件屬性，且文字節點中**恰有一個逐字等於** `payload`（`==`，非子字串）。

    `payload` 是使用者資料，經 `escape` 一次後，以 `html.parser(convert_charrefs=True)` 解析回來的文字必須與原字串完全相同：
    少 escape → 變成標籤／被吃掉；多 escape（double-escape）→ 節點變成 `&amp;amp;` 之類而不等於原字串。
    """
    p = probe(html)
    assert not {"img", "script", "svg", "iframe"} & set(p.tags), p.tags
    assert p.on_attrs == [], p.on_attrs
    assert p.text.count(payload) == 1, (payload, p.text)                # 以文字節點原樣顯示（＝確實被轉義過、且恰一次）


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
    assert p.text.count(a) == 1 and p.text.count(b) == 1                        # 兩個出口各自逐字等於原字串


# ════════════════════════════════════════════════════════════════════
# (b) 端到端：AppTest（惡意 ticker → L3 VM → hold_table_html → st.markdown）
# ════════════════════════════════════════════════════════════════════
EVIL_TICKER = "<img src=x onerror=alert(1)>"
EVIL_ROWS = (HoldingRowView(EVIL_TICKER, 3, 600.5), HoldingRowView("</div><script>alert(1)</script>", None, 150))
EVIL_ROW_TEXT = (f"{EVIL_ROWS[0].ticker}（lots 3、avg_price 600.5）；{EVIL_ROWS[1].ticker}（lots {TEXT_MISSING_NOT_READY}、avg_price 150）")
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
    assert probe(table[0]).text.count(EVIL_ROW_TEXT) == 1                       # 整段持股文字（含兩個惡意 ticker）以文字節點逐字顯示
    assert "&lt;img" in table[0] and "&lt;script&gt;" in table[0]


# ════════════════════════════════════════════════════════════════════
# 👤 我的頁 `portfolio` 資料卡（metric_card_html）：同一個惡意 ticker 經 holdings_vm 流入 value_text（O 建議 3）
# ════════════════════════════════════════════════════════════════════
def card(*, value_text=None, detail=None, title="組合", card_id="portfolio") -> CardVM:
    return CardVM(card_id, title, FieldVM("組合", FieldState.OK, value_text=value_text if value_text is not None else "2330（lots 3）",
                                          detail=detail))


@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_value_text_is_escaped_in_metric_card(payload):
    out = metric_card_html(card(value_text=payload))
    assert_inert(out, payload)
    if "<" in payload:
        assert "&lt;" in out


@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_detail_is_escaped_in_metric_card(payload):
    out = metric_card_html(card(detail=payload))
    assert_inert(out, payload)
    if "<" in payload:
        assert "&lt;" in out


@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_title_is_escaped_in_metric_card(payload):
    out = metric_card_html(card(title=payload))
    assert_inert(out, payload)


@pytest.mark.parametrize("payload", PAYLOADS, ids=PAYLOAD_IDS)
def test_card_id_attribute_is_escaped_in_metric_card(payload):
    """card_id 放在屬性值裡：跳出屬性（`"`）會多出屬性／標籤；解析回來的 `data-card-id` 必須逐字等於原字串。"""
    p = probe(metric_card_html(card(card_id=payload)))
    assert not {"img", "script", "svg", "iframe"} & set(p.tags), p.tags
    assert p.on_attrs == [], p.on_attrs
    assert [v for t, k, v in p.attrs if t == "div" and k == "data-card-id"] == [payload]


def test_metric_card_ampersand_payload_is_double_escaped_not_decoded():
    assert "&amp;amp;" in metric_card_html(card(value_text="&amp;"))
    assert "&amp;amp;" in metric_card_html(card(detail="&amp;"))
    assert "&amp;amp;" in metric_card_html(card(title="&amp;"))


def test_metric_card_all_fields_escaped_together():
    a, b, c = PAYLOADS[0], PAYLOADS[1], PAYLOADS[4]
    p = probe(metric_card_html(card(value_text=a, detail=b, title=c)))
    assert not {"img", "script", "svg"} & set(p.tags) and p.on_attrs == []
    assert p.text.count(a) == 1 and p.text.count(b) == 1 and p.text.count(c) == 1


def test_end_to_end_malicious_ticker_in_me_page_portfolio_card():
    """👤 頁：惡意 ticker → L3 VM → `portfolio` 卡 value_text → metric_card_html → st.markdown；整頁任何一塊都不得出現注入標籤。"""
    at = start(EVIL_PANEL, page=P4_ME)
    blocks = [m.value for m in at.markdown]
    for b in blocks:
        p = probe(b)
        assert not {"img", "script", "svg", "iframe"} & set(p.tags), (p.tags, b[:200])
        assert p.on_attrs == [], (p.on_attrs, b[:200])
    grids = [b for b in blocks if 'class="ui2-grid"' in b and 'data-card-id="portfolio"' in b]
    assert len(grids) == 1                                                      # 守衛不是空轉：👤 頁真的畫了 portfolio 卡
    gp = probe(grids[0])
    ids = [v for t, k, v in gp.attrs if t == "div" and k == "data-card-id"]
    assert ids.count("portfolio") == 1, ids
    assert gp.text.count(EVIL_ROW_TEXT) == 1                                    # 整段持股文字（含兩個惡意 ticker）逐字以文字顯示
    assert "&lt;img" in grids[0] and "&lt;/div&gt;&lt;script&gt;" in grids[0]
    assert EVIL_ROWS[0].ticker not in grids[0] and "<script>" not in grids[0]   # 原始惡意字串不得原樣出現在 HTML 原文
