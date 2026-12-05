"""P3 個人持股唯讀接入 —— R2：缺均價／缺張數的行為測試（L1 解析 → L3 編排 → L3 VM；假 transport；零網路）。

規格：缺的欄回 `None`（⛔ 不是 0、⛔ 不是 1.0）；缺值不是「不可顯示」，所以 `rows_dropped` 不變；
VM 對缺值一律顯示 `⬜ 資料未備`（⛔ 補 0／補 1／空白）。

突變驗證對象（拔掉防線必須轉紅；各層各自守住自己的那一道）：
  · 12d：缺值回退為 `or 1.0`　· 12g：缺值回退為 `or 0`
  · 作用處：L1 `gsheet_portfolio._cell_or_none`（空白格）、L3 `ui2_holdings_readonly_service._read_into_session`
    （`record.get(...)`）、VM `holdings_vm._num_text`（None → 文字）。三處各做一次，見 PR 報告的指令與輸出。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import pytest

from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S
from shared.ui2_contract.pages import P4_HOLD
from src.data.portfolio import sheet_readonly_client as C
from src.services.ui2 import holdings_vm as HV
from src.services.ui2.real_canonical import RealFeedSnapshot, real_canonical
from tests.fixtures.sheet_readonly_fake_transport import HEADER_ROW, make_config
from tests.test_p3_holdings_client import now, sheet_transport, tokens
from tests.test_p3_holdings_service import Browser, login, transport

MISSING = T.TEXT_MISSING_NOT_READY
assert MISSING == "⬜ 資料未備"

# 五列：完整／缺均價（空字串）／兩欄皆缺（空字串＋空白字串）／缺張數／短列（Sheets 裁掉尾端空白，均價根本沒有該格）
VALUES = [
    HEADER_ROW,
    ["核心", "2330", "3", "600.5", ""],
    ["核心", "0050", "7", "", ""],
    ["核心", "2317", "", "  ", ""],
    ["核心", "00878", "", "21.5", ""],
    ["核心", "6505", "2"],
]
EXPECTED_RECORDS = (
    {"ticker": "2330", "lots": 3.0, "avg_price": 600.5},
    {"ticker": "0050", "lots": 7.0, "avg_price": None},
    {"ticker": "2317", "lots": None, "avg_price": None},
    {"ticker": "00878", "lots": None, "avg_price": 21.5},
    {"ticker": "6505", "lots": 2.0, "avg_price": None},
)
EXPECTED_ROW_TEXTS = (
    "2330（lots 3、avg_price 600.5）",
    f"0050（lots 7、avg_price {MISSING}）",
    f"2317（lots {MISSING}、avg_price {MISSING}）",
    f"00878（lots {MISSING}、avg_price 21.5）",
    f"6505（lots 2、avg_price {MISSING}）",
)
SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)


def _same_values(actual: tuple, expected: tuple) -> None:
    """逐欄比對：缺值必須是 `None` 本身（`0 == 0.0`、`1 == 1.0` 的寬鬆相等不能放過：用 `is None` 與型別檢查）。"""
    assert len(actual) == len(expected)
    for a, e in zip(actual, expected):
        assert a["ticker"] == e["ticker"]
        for key in ("lots", "avg_price"):
            if e[key] is None:
                assert a[key] is None, (a["ticker"], key, a[key])          # 不是 0、不是 1.0、不是 ""
            else:
                assert isinstance(a[key], float) and a[key] == e[key], (a["ticker"], key, a[key])


# ════════════════════════════════════════════════════════════════════
# L1：`read_portfolio_sheet`
# ════════════════════════════════════════════════════════════════════
def test_l1_missing_cells_are_none_not_zero_nor_one_and_rows_are_not_dropped():
    res = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport(VALUES), now=now)
    _same_values(res.records, EXPECTED_RECORDS)
    assert (res.rows_seen, res.rows_dropped) == (5, 0)                      # 缺值 ≠ 不可顯示：一列都沒丟
    assert len(res.records) == 5                                            # 五列全部留下（計數與實際顯示的列一致）
    missing = [x for x in res.records if x["lots"] is None or x["avg_price"] is None]
    assert len(missing) == 4 and len(res.records) - len(missing) == 1       # 缺值列 4、完整列 1（直接由 records 數出，不靠任何分類器）


def test_l1_present_but_unusable_values_are_still_dropped_unlike_blanks():
    """對照組：**有填**卻是 0／負數的格子照舊丟列（只放寬「空白」這一種）——避免把『缺』與『壞』混成一談。"""
    values = [HEADER_ROW, ["核心", "2330", "3", "600.5", ""], ["核心", "0050", "7", "0", ""], ["核心", "2317", "-1", "", ""]]
    res = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport(values), now=now)
    assert [r["ticker"] for r in res.records] == ["2330"] and (res.rows_seen, res.rows_dropped) == (3, 2)


# ════════════════════════════════════════════════════════════════════
# L3 編排：`run_holdings_readonly` → `HoldingsReadView`
# ════════════════════════════════════════════════════════════════════
def test_l3_service_keeps_missing_as_none_and_does_not_count_them_as_dropped():
    b = Browser()
    panel = login(b, transport(values=VALUES))
    assert panel.read.auth.state is S.AUTHORIZED
    rows = panel.read.rows
    assert [r.ticker for r in rows] == [r["ticker"] for r in EXPECTED_RECORDS]
    for row, exp in zip(rows, EXPECTED_RECORDS):
        for key in ("lots", "avg_price"):
            got = getattr(row, key)
            assert (got is None) if exp[key] is None else (isinstance(got, float) and got == exp[key]), (row.ticker, key, got)
    assert (panel.read.rows_seen, panel.read.rows_dropped) == (5, 0)


# ════════════════════════════════════════════════════════════════════
# L3 VM：畫面文字
# ════════════════════════════════════════════════════════════════════
def _view(rows):
    return H.HoldingsReadView(H.HoldingsAuthView(S.AUTHORIZED), rows=rows, rows_seen=len(rows), read_at="2026-01-01T00:00:00+00:00")


def test_vm_shows_missing_as_not_ready_never_a_number():
    rows = tuple(HoldingRowView(r["ticker"], r["lots"], r["avg_price"]) for r in EXPECTED_RECORDS)
    value = HV.apply_holdings(real_canonical(P4_HOLD, SNAP), _view(rows))["current_state"]["value"]
    assert value == H.DRAFT_TEXT_ROW_JOIN.join(EXPECTED_ROW_TEXTS)
    # 缺值欄不可被數字取代（逐列檢查「缺的那一欄」後面接的是 ⬜，不是 0／1／1.0／空）
    assert value.count(MISSING) == 5
    for bad in ("avg_price 0", "avg_price 1）", "avg_price 1.0", "lots 0", "lots 1）", "lots 1.0", "avg_price ）", "lots 、"):
        assert bad not in value, bad


def test_vm_end_to_end_from_sheet_to_page_vm_text():
    """從假 Sheet 一路到 `get_holdings_page_vm` 的整份 VM 文字（含 cards）：缺值字樣出現、任何缺欄都沒被補成數字。"""
    b = Browser()
    panel = login(b, transport(values=VALUES))
    vm = HV.get_holdings_page_vm(P4_HOLD, SNAP, panel.read)
    flat = repr(vm)
    for text in EXPECTED_ROW_TEXTS:
        assert text in flat, text
    for bad in ("avg_price 0", "avg_price 1）", "avg_price 1.0", "lots 0", "lots 1）", "lots 1.0"):
        assert bad not in flat, bad


@pytest.mark.parametrize("lots,avg", [(None, None), (None, 21.5), (7.0, None)])
def test_vm_num_text_none_is_the_missing_label(lots, avg):
    text = HV._row_text(HoldingRowView("0050", lots, avg))
    assert text.count(MISSING) == (lots is None) + (avg is None)
