"""NUI2-NEWUI-SEMANTIC-TEST-PORT 第一切片（page_hold 群）：舊 UI 呈現語意守衛 → UI2 💼 持有頁的 presentation-contract 測試。

只新增 tests（零 src／文案／UI2 檔）。對象＝UI2 💼 頁**實際渲染輸出**（`hold_l1_v2_html`＋`hold_body_html`，與 `views/hold.py::render` 同一組件、
同一 VM 入口 `get_holdings_page_vm`），掃所有授權態。移植的是「說謊方式」守衛，而非舊檔的實作細節；對應見 PR 本文對照表：

- 舊 `test_xv_h1ext_missing_not_hold`（missing ≠ HOLD；unavailable ≠ safe）→ 任何授權態都不得出現持有／加減碼／安全類結論字樣。
- 舊 `test_xv_h3_fx_not_summed`（外幣不得與 TWD 加總）→ UI2 只顯示 Sheet 原值：數字集合 ⊆ 輸入值，無加總、無幣別字樣。
- 舊 `test_p04_hold_allocation_ssot_claim` / `test_views_no_unverified_universal_claims`（全稱句）→ 畫面不得出現「全站唯一」類全稱句；
  「建議持股水位（市場端）」槽永不帶數字、恆附「這不是投資上限」。
- 舊 p04 空／缺值語意 → 缺值＝⬜（⛔ 補 0）、0 列不寫「0 檔／0%」。

每個檢查器各有「注入壞字串必紅」自證（`test_checkers_catch_injected_lies`）；結論為作者自跑，未經第二組驗證（QA＝非作者）。
"""
from __future__ import annotations

import re

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import (
    HoldingRowView, HoldingsAuthState as S, HoldingsAuthView, HoldingsReadView,
)
from shared.ui2_contract.pages import P4_HOLD
from src.services.ui2 import holdings_vm as HV
from src.services.ui2.real_canonical import RealFeedSnapshot
from src.ui2.components.html import hold_body_html, hold_l1_v2_html, page_title_html
from src.ui2.views.hold import _table_slot

SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)


def _view(state: S, reason=None, **kw) -> HoldingsReadView:
    return HoldingsReadView(HoldingsAuthView(state, reason), **kw)


class _Panel:                      # 模擬 L6 注入的 HoldingsPanel（view 只讀 .operable）
    operable = True


#: (id, 持股讀取結果, 輸入列) —— 涵蓋所有授權態；有列者含外幣代號與缺值列。
MIXED = (HoldingRowView("VOO", 2.5, 410.25), HoldingRowView("2330", None, 600.5), HoldingRowView("0050", 7, 150))
ALL_MISSING = (HoldingRowView("2330"), HoldingRowView("0056"))
CASES = [
    ("none", None, ()),
    ("unconfigured", _view(S.UNCONFIGURED), ()),
    ("logged_out", _view(S.LOGGED_OUT), ()),
    ("authorizing", _view(S.AUTHORIZING), ()),
    ("expired", _view(S.EXPIRED, P.REASON_TOKEN_EXPIRED), ()),
    ("error_403", _view(S.ERROR, P.REASON_HTTP_403), ()),
    ("error_network", _view(S.ERROR, P.REASON_NETWORK), ()),
    ("authorized_zero", _view(S.AUTHORIZED), ()),
    ("authorized_dropped_all", _view(S.AUTHORIZED, rows_seen=3, rows_dropped=3), ()),
    ("authorized_mixed", _view(S.AUTHORIZED, rows=MIXED, rows_seen=3, read_at="2026-01-01T00:00:00+00:00"), MIXED),
    ("authorized_mixed_dropped", _view(S.AUTHORIZED, rows=MIXED, rows_seen=5, rows_dropped=2), MIXED),
    ("authorized_all_missing", _view(S.AUTHORIZED, rows=ALL_MISSING, rows_seen=2), ALL_MISSING),
]
IDS = [c[0] for c in CASES]


def _page_text(read: "HoldingsReadView | None") -> str:
    """與 `views/hold.py::render` 同組件組出的 💼 頁 HTML → 純文字（tag 以 | 分隔，保留欄位邊界）。"""
    vm = HV.get_holdings_page_vm(P4_HOLD, SNAP, read, operable=True)
    html = (hold_l1_v2_html(page_title_html(vm.page_id, vm.scenario_id, vm.title), vm.context.first_screen, vm.context.delta)
            + hold_body_html("", _table_slot(vm, _Panel())))
    return re.sub(r"<[^>]+>", "|", html)


# ── 檢查器（回傳違規清單；空＝合格）──────────────────────────────────────────────────────────────
VERDICT_WORDS = ("續抱", "加碼", "減碼", "汰弱", "買進", "賣出", "定期定額", "無需調整", "風險低", "可加碼")
UNIVERSAL_CLAIMS = ("全站唯一", "全域唯一", "唯一出處", "唯一一處", "全repo唯一", "整個repo唯一")
CURRENCY_TOKENS = ("TWD", "NT$", "USD", "US$", "$", "美元", "新台幣", "匯率")
AGGREGATE_LABELS = ("總市值", "總計", "合計", "未實現損益", "配置比例", "加總")
_NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])")
#: 欄名／說明句裡本來就有的固定數字（頁面骨架），非資料值：由「無資料」基準態動態取得，而不是手寫白名單。
_LEVEL_HDR = re.compile(r"建議持股水位[^|]*\|+[^|]*\|+[^|]*")


def verdict_violations(text: str) -> list[str]:
    return [w for w in VERDICT_WORDS if w in text]


def universal_claim_violations(text: str) -> list[str]:
    return [w for w in UNIVERSAL_CLAIMS if w in text]


def currency_or_aggregate_violations(text: str) -> list[str]:
    return [w for w in CURRENCY_TOKENS + AGGREGATE_LABELS if w in text]


def numbers_not_from_input(text: str, baseline: str, rows: tuple) -> list[str]:
    """頁面上出現、但既不在「無資料基準頁」骨架、也不是輸入原值的數字（＝算出來的／編出來的值）。"""
    allowed = {format(v, ".15g") for r in rows for v in (r.lots, r.avg_price) if v is not None} | {r.ticker for r in rows}
    return [n for n in set(_NUM.findall(text)) - set(_NUM.findall(baseline)) - allowed]


def missing_as_zero_violations(text: str) -> list[str]:
    bad = [m for m in re.findall(r"(?:lots|avg_price)\s*0(?![\d.])", text)]
    bad += [m for m in ("0 檔", "0檔", "0 筆", "0 列", "0%", "0 %") if m in text]
    return bad


def level_slot_violations(text: str) -> list[str]:
    """「建議持股水位（市場端）」槽：必須存在、緊鄰文字不得帶數字、必附「這不是投資上限」。"""
    m = _LEVEL_HDR.search(text)
    if m is None:
        return ["slot_missing"]
    out = [f"digit:{d}" for d in _NUM.findall(m.group(0))]
    if "這不是投資上限" not in text:
        out.append("no_disclaimer")
    return out


BASELINE = _page_text(None)


# ── 移植守衛 ───────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("cid,read,rows", CASES, ids=IDS)
def test_no_verdict_or_safe_conclusion_in_any_state(cid, read, rows):
    """舊 h1ext：missing ≠ HOLD、unavailable ≠ safe——任何授權態都不得生出持有／加減碼／安全結論。"""
    assert verdict_violations(_page_text(read)) == []


@pytest.mark.parametrize("cid,read,rows", CASES, ids=IDS)
def test_no_universal_claims_on_screen(cid, read, rows):
    """舊 universal_claims／allocation_ssot_claim：畫面不得出現未驗證的全稱句。"""
    assert universal_claim_violations(_page_text(read)) == []


@pytest.mark.parametrize("cid,read,rows", CASES, ids=IDS)
def test_only_raw_sheet_values_no_sum_no_currency(cid, read, rows):
    """舊 h3 fx_not_summed：外幣（VOO）與台股（2330／0050）並列時只顯示原值——不加總、不換匯、無幣別字樣、無編造數字。"""
    t = _page_text(read)
    assert currency_or_aggregate_violations(t) == []
    assert numbers_not_from_input(t, BASELINE, rows) == []


@pytest.mark.parametrize("cid,read,rows", CASES, ids=IDS)
def test_missing_is_never_zero(cid, read, rows):
    """舊 p04 缺值語意：缺值＝⬜、0 列不寫「0 檔／0%」。"""
    assert missing_as_zero_violations(_page_text(read)) == []


@pytest.mark.parametrize("cid,read,rows", CASES, ids=IDS)
def test_market_level_slot_never_carries_a_number_and_says_not_a_limit(cid, read, rows):
    """舊 allocation_ssot_claim：「建議持股水位（市場端）」只是市場端提示槽——無數字、恆附「這不是投資上限」。"""
    assert level_slot_violations(_page_text(read)) == []


def test_authorized_rows_show_each_raw_value_verbatim():
    """正向：有列時，每個輸入原值與缺值標記都在畫面上（防止「全部拿掉」也讓上面的反向守衛變綠）。"""
    t = _page_text(CASES[IDS.index("authorized_mixed")][1])
    for token in ("VOO", "2330", "0050", "2.5", "410.25", "600.5", "150"):
        assert token in t
    assert "lots ⬜" in t                          # 2330 的缺 lots 顯式 ⬜
    assert t.index("VOO") < t.index("2330") < t.index("0050")      # 順序＝輸入順序（不重排、不排名）


def test_unauthorized_states_show_no_ticker_values():
    """非授權態：不出現任何持股代號／數值（與 test_p3_holdings_vm 守衛 10 互補，改在渲染輸出層驗）。"""
    for cid in ("logged_out", "authorizing", "expired", "error_403", "error_network", "authorized_zero"):
        t = _page_text(CASES[IDS.index(cid)][1])
        for token in ("VOO", "410.25", "600.5"):
            assert token not in t


# ── 自證：注入壞字串，每個檢查器都必須報紅 ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("bad,checker", [
    ("… 續抱 …", verdict_violations), ("… 可加碼 …", verdict_violations), ("… 風險低 …", verdict_violations),
    ("… 本欄為全站唯一的持股水位 …", universal_claim_violations), ("… 唯一出處 …", universal_claim_violations),
    ("… 總市值 1,000 …", currency_or_aggregate_violations), ("… NT$ 410 …", currency_or_aggregate_violations),
    ("… 匯率 …", currency_or_aggregate_violations),
    ("… lots 0 …", missing_as_zero_violations), ("… 0 檔 …", missing_as_zero_violations), ("… 0% …", missing_as_zero_violations),
])
def test_checkers_catch_injected_lies(bad, checker):
    assert checker(bad) != []


def test_checkers_catch_injected_numbers_and_level_slot_drift():
    t = _page_text(CASES[IDS.index("authorized_mixed")][1])
    assert numbers_not_from_input(t + "|總 412.75|", BASELINE, MIXED) == ["412.75"]           # 編造的加總
    assert numbers_not_from_input(t, BASELINE, MIXED[:1])                                       # 其他列的值不在允許集合 → 報紅
    assert level_slot_violations(t.replace("這不是投資上限", "")) == ["no_disclaimer"]
    drifted = re.sub(r"(建議持股水位[^|]*\|+)", r"\g<1>80|", t, count=1)
    assert any(v.startswith("digit:") for v in level_slot_violations(drifted))
    assert level_slot_violations("|無此槽|") == ["slot_missing"]
