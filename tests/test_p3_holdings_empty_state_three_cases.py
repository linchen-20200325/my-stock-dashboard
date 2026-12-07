"""R7-ES-S1（客戶方案 X，#1199 c7498997731）：持股空狀態「三種情況互不混淆」守衛。

三種情況（文案皆為 GPT c7479834491 Q3／Q6 已核原句，逐字）：
① 全部資料列格式不符（已授權、`rows_seen == rows_dropped > 0`）→ Q3「已讀到N列資料，但全部格式不符，未顯示（不代表沒有持股）」，N＝rows_seen；
② 沒讀到可顯示的資料（已授權、`rows_seen == 0`）→ Q6「目前未讀到可顯示的持股資料」（⛔ 不稱確證空、⛔ 不帶數字）；
③ 未取得資料（未登入／授權中／失效／錯誤）→ 沿用既有「⬜ 資料未取得」／「來源目前不可用」，**不出現** Q3／Q6。
另：有可顯示列＋有丟列＝既有「部分資料列格式不合，未顯示」（不是 Q3）；N 只來自 `rows_seen`（⛔ 不推測、⛔ 不填 0）。
負控：把實作改壞（Q3 不帶 N／全丟走回「部分」／0 列誤稱 Q3／N 取錯來源）→ 對應測試紅，見文末「牙齒」。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract import holdings_reasons as R
from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import (
    HoldingRowView, HoldingsAuthState as S, HoldingsAuthView, HoldingsReadView,
)

Q3_LITERAL = "已讀到{n}列資料，但全部格式不符，未顯示（不代表沒有持股）"       # 客戶核准原句（寫死字面，不引用常數）
Q6_LITERAL = "目前未讀到可顯示的持股資料"
PARTIAL_LITERAL = "部分資料列格式不合，未顯示"
OK_ROW = HoldingRowView("2330", 3, 600.5)
AT = "2026-01-01T00:00:00+00:00"


def _auth(rows=(), seen=0, dropped=0):
    return HoldingsReadView(HoldingsAuthView(S.AUTHORIZED), rows=tuple(rows), rows_seen=seen, rows_dropped=dropped, read_at=AT)


def _not_authorized(state, reason=None):
    return HoldingsReadView(HoldingsAuthView(state, reason))


# ── ① 全部格式不符 → Q3，N＝rows_seen ───────────────────────────────────
@pytest.mark.parametrize("n", [1, 2, 7, 57, 1000])
def test_all_rows_invalid_says_q3_with_n_taken_from_rows_seen(n):
    assert H.holdings_empty_state_text(_auth(seen=n, dropped=n)) == Q3_LITERAL.format(n=n)


def test_q3_never_says_zero_or_a_made_up_number():
    t = H.holdings_empty_state_text(_auth(seen=3, dropped=3))
    assert t is not None and "已讀到3列" in t and "0列" not in t and "（不代表沒有持股）" in t


# ── ② 沒讀到可顯示資料 → Q6（不稱確證空、不帶數字）────────────────────────
def test_no_rows_seen_says_q6_without_any_number():
    t = H.holdings_empty_state_text(_auth(seen=0, dropped=0))
    assert t == Q6_LITERAL and not re.search(r"\d", t)
    assert "已讀到" not in t and "0" not in t


# ── ③ 未取得資料 → 不出現 Q3／Q6（沿用既有字樣）────────────────────────────
@pytest.mark.parametrize("view", [
    _not_authorized(S.LOGGED_OUT), _not_authorized(S.AUTHORIZING),
    _not_authorized(S.EXPIRED, R.REASON_TOKEN_EXPIRED), _not_authorized(S.ERROR, R.REASON_NETWORK),
])
def test_not_fetched_or_error_never_gets_q3_or_q6(view):
    assert H.holdings_empty_state_text(view) is None
    status = H.holdings_status_text(view) or ""
    assert Q6_LITERAL not in status and "已讀到" not in status


# ── 有可顯示列：不是空狀態；丟了部分列＝既有「部分…」，不是 Q3 ─────────────────
def test_displayable_rows_have_no_empty_state_text():
    assert H.holdings_empty_state_text(_auth(rows=[OK_ROW], seen=1)) is None
    assert H.holdings_empty_state_text(_auth(rows=[OK_ROW], seen=3, dropped=2)) is None


# ── 三種情況在 VM（💼／👤 canonical 套用後）互相分開 ─────────────────────────
def _hold_reason(view):
    from src.services.ui2.holdings_vm import apply_holdings
    from src.services.ui2.real_canonical import real_canonical
    from shared.ui2_contract.pages import P4_HOLD
    from tests.test_p3_holdings_shell import SNAP
    out = apply_holdings(real_canonical(P4_HOLD, SNAP), view, operable=True)
    cur = out["current_state"]
    return cur.get("reason"), cur.get("missing_kind"), cur.get("value")


def test_vm_keeps_the_three_cases_and_partial_drop_distinct():
    r_all, k_all, v_all = _hold_reason(_auth(seen=2, dropped=2))
    r_none, k_none, v_none = _hold_reason(_auth(seen=0))
    r_part, _k, v_part = _hold_reason(_auth(rows=[OK_ROW], seen=3, dropped=2))
    r_out, k_out, _v = _hold_reason(_not_authorized(S.LOGGED_OUT))
    assert r_all == Q3_LITERAL.format(n=2) and k_all == "not_ready" and v_all is None
    assert r_none == Q6_LITERAL and k_none == "not_ready" and v_none is None
    assert r_part == PARTIAL_LITERAL and v_part and "2330" in v_part
    assert r_out is None and k_out == "not_fetched"
    assert len({r_all, r_none, r_part}) == 3                         # 三句互不相同
    for r in (r_all, r_none, r_out):
        assert r is None or PARTIAL_LITERAL != r                   # 全丟／沒讀到不再被講成「部分」


# ── 牙齒（負控）：改壞實作 → 上面的斷言會紅 ───────────────────────────────────
def _mutants():
    def q3_without_n(view):
        return H.DRAFT_TEXT_ALL_ROWS_INVALID.replace("{n}", "") if H.holdings_empty_state_text(view) == Q3_LITERAL.format(n=view.rows_seen) else H.holdings_empty_state_text(view)

    def all_drop_back_to_partial(view):
        return PARTIAL_LITERAL if view.rows_dropped else H.holdings_empty_state_text(view)

    def zero_rows_claims_q3(view):
        return Q3_LITERAL.format(n=0) if view.rows_seen == 0 and not view.rows else H.holdings_empty_state_text(view)

    def n_from_wrong_source(view):
        t = H.holdings_empty_state_text(view)
        return Q3_LITERAL.format(n=view.rows_seen + 1) if t and "已讀到" in t else t
    return {"Q3 不帶 N": q3_without_n, "全丟回到「部分」": all_drop_back_to_partial,
            "0 列誤稱 Q3": zero_rows_claims_q3, "N 取錯來源": n_from_wrong_source}


def _contract_ok(fn) -> bool:
    """與上方測試相同的斷言集合（純函式層）；回 True＝守衛通過。"""
    try:
        assert fn(_auth(seen=5, dropped=5)) == Q3_LITERAL.format(n=5)
        assert fn(_auth(seen=0)) == Q6_LITERAL
        assert fn(_auth(rows=[OK_ROW], seen=3, dropped=2)) is None
        assert fn(_not_authorized(S.LOGGED_OUT)) is None
    except AssertionError:
        return False
    return True


def test_the_real_implementation_passes_the_contract_and_every_mutant_turns_it_red():
    assert _contract_ok(H.holdings_empty_state_text)
    survivors = [name for name, fn in _mutants().items() if _contract_ok(fn)]
    assert survivors == [], f"守衛沒有牙齒（突變存活）：{survivors}"


def test_n_is_never_a_bool_or_unreliable_value_falls_back_to_the_no_number_sentence(monkeypatch):
    """rows_seen 不可靠（非 int／bool）→ 不得顯示數字，走已核的無數字句 Q6（不填 0、不猜）。"""
    v = _auth(seen=2, dropped=2)
    object.__setattr__(v, "rows_seen", True)                          # bool 不是可靠列數
    object.__setattr__(v, "rows_dropped", True)
    assert H.holdings_empty_state_text(v) == Q6_LITERAL
    v2 = _auth(seen=2, dropped=2)
    object.__setattr__(v2, "rows_seen", 2.0)                          # float 亦非可靠 tally
    assert H.holdings_empty_state_text(v2) == Q6_LITERAL
