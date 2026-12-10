"""P3 個人持股唯讀接入 Phase 2 —— L3 純 VM（`src/services/ui2/holdings_vm.py`）測試。

守衛 10：未登入／授權中／失效 → 畫面不得出現任何持股值、「0 檔」、「0%」。
另：UNCONFIGURED 逐位元相同（相等性＋同一物件）、ERROR／0 列／有列的字樣、只顯示 Sheet 原值（無損益、無 OneBrain）。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import dataclasses
import re
from pathlib import Path

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import (
    DRAFT_CATEGORY_NETWORK, DRAFT_CATEGORY_PERMISSION, DRAFT_TEXT_CONNECTED_READONLY, DRAFT_TEXT_RELOGIN,
    DRAFT_TEXT_ROWS_DROPPED, DRAFT_TEXTS, HoldingRowView, HoldingsAuthState as S, HoldingsAuthView, HoldingsReadView,
)
from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_MARKET, P4_ME, P4_TARGET, PAGE_IDS
from src.services.ui2 import holdings_vm as HV
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm, real_canonical

ROOT = Path(__file__).resolve().parents[1]
SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)
ROWS = (HoldingRowView("2330", 3, 600.5), HoldingRowView("0050", None, 150))


def view(state: S, reason=None, **kw) -> HoldingsReadView:
    return HoldingsReadView(HoldingsAuthView(state, reason), **kw)


AUTHORIZED_ROWS = view(S.AUTHORIZED, rows=ROWS, rows_seen=2, read_at="2026-01-01T00:00:00+00:00")
AUTHORIZED_ZERO = view(S.AUTHORIZED)
NO_VALUE_STATES = [view(S.LOGGED_OUT), view(S.AUTHORIZING), view(S.EXPIRED, P.REASON_TOKEN_EXPIRED)]
ERROR_STATES = [view(S.ERROR, r) for r in (P.REASON_HTTP_403, P.REASON_HTTP_404, P.REASON_HTTP_429, P.REASON_HTTP_5XX,
                                           P.REASON_NETWORK, P.REASON_NOT_OWNER, P.REASON_CSRF_REJECTED,
                                           P.REASON_HEADER_MISMATCH, P.REASON_CALLBACK_ERROR)]


def flat(obj) -> str:
    """把 VM／canonical 攤成一個字串（repr 含所有欄位值）；用於「畫面不得出現某字樣」。"""
    return repr(obj)


def current_state_text(vm) -> str:
    return flat(vm.context.first_screen.current_state)


# ════════════════════════════════════════════════════════════════════
# UNCONFIGURED／None → 與沒有這個功能逐位元相同
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", PAGE_IDS)
def test_unconfigured_and_none_are_bit_for_bit_the_real_vm(page):
    base = get_real_page_vm(page, SNAP)
    for read in (None, view(S.UNCONFIGURED)):
        got = HV.get_holdings_page_vm(page, SNAP, read)
        assert got == base and flat(got) == flat(base)


@pytest.mark.parametrize("page", PAGE_IDS)
def test_apply_holdings_returns_the_same_object_when_unconfigured_or_none(page):
    canonical = real_canonical(page, SNAP)
    assert HV.apply_holdings(canonical, None) is canonical
    assert HV.apply_holdings(canonical, view(S.UNCONFIGURED)) is canonical


# Q9：🗂 資料頁只有「Active Sheet 連線」一欄改接本功能（見 tests/test_ui2_data_sheet_status_q9.py）；市場／標的頁仍完全不碰。
@pytest.mark.parametrize("page", [P4_MARKET, P4_TARGET])
@pytest.mark.parametrize("read", NO_VALUE_STATES + ERROR_STATES + [AUTHORIZED_ROWS, AUTHORIZED_ZERO],
                         ids=lambda r: f"{r.auth.state.value}-{r.auth.reason_code}-{len(r.rows)}")
def test_pages_other_than_hold_me_and_data_are_never_touched(page, read):
    canonical = real_canonical(page, SNAP)
    assert HV.apply_holdings(canonical, read) is canonical
    assert HV.get_holdings_page_vm(page, SNAP, read) == get_real_page_vm(page, SNAP)


def test_apply_holdings_does_not_mutate_its_input_and_rejects_foreign_types():
    canonical = real_canonical(P4_HOLD, SNAP)
    snapshot = repr(canonical)
    HV.apply_holdings(canonical, AUTHORIZED_ROWS)
    assert repr(canonical) == snapshot
    with pytest.raises(TypeError):
        HV.apply_holdings(canonical, "authorized")                                    # type: ignore[arg-type]
    with pytest.raises(TypeError):
        HV.get_holdings_page_vm(P4_HOLD, SNAP, {"state": "authorized"})               # type: ignore[arg-type]


# ════════════════════════════════════════════════════════════════════
# 守衛 10：未登入／授權中／失效 → 沒有任何值
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
@pytest.mark.parametrize("read", NO_VALUE_STATES, ids=lambda r: r.auth.state.value)
def test_guard10_logged_out_authorizing_expired_show_missing_not_fetched_and_no_values(page, read):
    vm = HV.get_holdings_page_vm(page, SNAP, read)
    text = flat(vm)
    assert T.TEXT_MISSING_NOT_FETCHED in current_state_text(vm)
    for forbidden in ("0 檔", "0檔", "0%", "2330", "0050", "600.5", "lots", "avg_price", DRAFT_TEXT_CONNECTED_READONLY,
                      DRAFT_TEXT_ROWS_DROPPED):
        assert forbidden not in text, forbidden
    assert ("請重新登入" in text) == (read.auth.state is S.EXPIRED)                    # 只有「失效」附重新登入提示（DRAFT）


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_guard10_states_without_rows_never_use_zero_as_a_value(page):
    for read in NO_VALUE_STATES + ERROR_STATES + [AUTHORIZED_ZERO]:
        canonical = HV.apply_holdings(real_canonical(page, SNAP), read)
        for spec in [canonical["current_state"], *canonical["cards"]]:
            assert spec.get("value") not in (0, 0.0, "0", "0 檔", "0%", "0.0")


def test_guard10_vm_contract_refuses_rows_in_non_authorized_states():
    for state, reason in ((S.LOGGED_OUT, None), (S.AUTHORIZING, None), (S.EXPIRED, P.REASON_TOKEN_EXPIRED),
                          (S.ERROR, P.REASON_NETWORK), (S.UNCONFIGURED, None)):
        with pytest.raises(ValueError):
            view(state, reason, rows=ROWS, rows_seen=2)                                 # 型別層面：非授權態放不進列


# ════════════════════════════════════════════════════════════════════
# 錯誤／已授權
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
@pytest.mark.parametrize("read", ERROR_STATES, ids=lambda r: r.auth.reason_code)
def test_error_shows_unavailable_with_a_category_never_the_reason_code(page, read):
    vm = HV.get_holdings_page_vm(page, SNAP, read)
    cur = current_state_text(vm)
    assert T.TEXT_UNAVAILABLE in cur
    assert read.auth.reason_code not in flat(vm)                                       # ⛔ 原因碼不上畫面
    assert re.search(r"來源目前不可用[:：]", cur)                                       # 「🔴 來源目前不可用：原因類別」
    assert "2330" not in flat(vm)


def test_error_category_wording_comes_only_from_draft_constants():
    cur = current_state_text(HV.get_holdings_page_vm(P4_HOLD, SNAP, view(S.ERROR, P.REASON_HTTP_403)))
    assert DRAFT_CATEGORY_PERMISSION in cur
    cur = current_state_text(HV.get_holdings_page_vm(P4_HOLD, SNAP, view(S.ERROR, P.REASON_HTTP_5XX)))
    assert DRAFT_CATEGORY_NETWORK in cur


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_authorized_zero_rows_is_missing_not_ready_never_zero_holdings(page):
    vm = HV.get_holdings_page_vm(page, SNAP, AUTHORIZED_ZERO)
    text = flat(vm)
    if page == P4_HOLD:
        assert T.TEXT_MISSING_NOT_READY in current_state_text(vm)
    else:
        assert DRAFT_TEXT_CONNECTED_READONLY in current_state_text(vm)                  # 👤：已連線（0 列也是已連線）
    for forbidden in ("0 檔", "0檔", "沒有持股", "0%", "lots"):
        assert forbidden not in text, forbidden


def test_authorized_with_rows_shows_only_raw_sheet_values_missing_cells_are_marked_not_zero():
    vm = HV.get_holdings_page_vm(P4_HOLD, SNAP, AUTHORIZED_ROWS)
    cur = current_state_text(vm)
    assert "2330（lots 3、avg_price 600.5）" in cur
    assert f"0050（lots {T.TEXT_MISSING_NOT_READY}、avg_price 150）" in cur             # 缺值＝⬜，不是 0
    assert "lots 0" not in cur and "lots 0.0" not in cur
    assert "；" in cur and cur.index("2330") < cur.index("0050")                        # 列順序＝Sheet 順序


def test_authorized_rows_do_not_invent_pnl_onebrain_judgement_or_asof():
    canonical = HV.apply_holdings(real_canonical(P4_HOLD, SNAP), AUTHORIZED_ROWS)
    for spec in [canonical["current_state"], *[c for c in canonical["cards"] if c["key"] == "holdings_table"]]:
        assert spec["as_of"] is None and spec["source"] is None                          # 讀取時間不頂替資料日；不自編來源
    text = flat(HV.get_holdings_page_vm(P4_HOLD, SNAP, AUTHORIZED_ROWS))
    for forbidden in ("損益", "報酬", "市值", "OneBrain", "onebrain", "PnL", "pnl", "%"):
        # 這些字若出現，必須是 baseline 既有字樣（⬜ 尚未提供之類），不是本功能新增
        assert text.count(forbidden) <= flat(get_real_page_vm(P4_HOLD, SNAP)).count(forbidden), forbidden


def test_dropped_rows_are_flagged_with_draft_wording():
    read = view(S.AUTHORIZED, rows=ROWS, rows_seen=3, rows_dropped=1, read_at="2026-01-01T00:00:00+00:00")
    assert DRAFT_TEXT_ROWS_DROPPED in flat(HV.get_holdings_page_vm(P4_HOLD, SNAP, read))
    assert DRAFT_TEXT_ROWS_DROPPED not in flat(HV.get_holdings_page_vm(P4_HOLD, SNAP, AUTHORIZED_ROWS))


def test_me_page_authorized_marks_the_connection_state_and_keeps_cta_unchanged_when_not_operable():
    """（原 `..._keeps_cta_unchanged`；2026-12 改）功能**不可操作**（預設 `operable=False`）＝CTA／next_step／action_needed 原樣保留。
    可操作時的去矛盾見下一個測試。"""
    base = real_canonical(P4_ME, SNAP)
    for got in (HV.apply_holdings(base, AUTHORIZED_ROWS), HV.apply_holdings(base, AUTHORIZED_ROWS, operable=False)):
        assert DRAFT_TEXT_CONNECTED_READONLY in repr(got["current_state"])
        assert got["cta"] == base["cta"]                                                 # 不可操作＝CTA 原樣（真按鈕在 view 層）
        for key in ("page", "title", "context_rows", "sections", "next_step", "action_needed"):
            assert got.get(key) == base.get(key), key


@pytest.mark.parametrize("read", [view(S.LOGGED_OUT), view(S.EXPIRED, P.REASON_TOKEN_EXPIRED), view(S.ERROR, P.REASON_HTTP_5XX),
                                  AUTHORIZED_ROWS, AUTHORIZED_ZERO], ids=["logged_out", "expired", "error_5xx", "rows", "zero_rows"])
def test_me_page_operable_drops_only_the_contradicting_reasons(read):
    """可操作（`operable=True`）＝👤 的 action_needed／next_step 與主 CTA 不再帶「需登入…尚未開放」原因句；其餘（含欄位與狀態字樣）逐一不變。"""
    base = real_canonical(P4_ME, SNAP)
    got = HV.apply_holdings(base, read, operable=True)
    for key in ("action_needed", "next_step"):
        assert got[key]["reason"] is None and base[key]["reason"]                        # 前：有原因句；後：None（不是改成別的字）
        assert {k: v for k, v in got[key].items() if k != "reason"} == {k: v for k, v in base[key].items() if k != "reason"}
    assert got["cta"]["disabled_reason"] is None and base["cta"]["disabled_reason"]
    assert got["cta"]["label"] == base["cta"]["label"]                                   # label 不動（仍 disabled，沒有新增動作）
    for key in ("page", "title", "context_rows", "sections"):
        assert got.get(key) == base.get(key), key
    vm = HV.get_holdings_page_vm(P4_ME, SNAP, read, operable=True)
    first = flat(vm.context.first_screen)                                                # 第一屏（連線狀態／異常／下一步／CTA）不得再有「需登入…尚未開放」
    assert "尚未開放" not in first and "需登入" not in first
    assert "需登入 Google 才能顯示" not in flat(vm) and "登入與 Sheet 操作尚未開放" not in flat(vm)     # 整頁也不得有（其他未開功能的「此項目尚未開放」不在此限）
    assert vm.context.first_screen.primary_cta.disabled_reason is None                   # 不是字面 "None"


@pytest.mark.parametrize("read", [view(S.LOGGED_OUT), view(S.ERROR, P.REASON_HTTP_5XX), AUTHORIZED_ROWS, AUTHORIZED_ZERO],
                         ids=["logged_out", "error_5xx", "rows", "zero_rows"])
def test_hold_page_operable_drops_only_the_cta_reason(read):
    base = real_canonical(P4_HOLD, SNAP)
    assert HV.apply_holdings(base, read)["cta"] == base["cta"]                           # 不可操作＝原樣
    got = HV.apply_holdings(base, read, operable=True)
    assert got["cta"] == {**base["cta"], "disabled_reason": None} and base["cta"]["disabled_reason"]
    changed = sorted(k for k in base if got.get(k) != base[k])
    assert changed == ["cards", "cta", "current_state"], changed                          # 其餘（context_rows／sections／next_step…）不動
    vm = HV.get_holdings_page_vm(P4_HOLD, SNAP, read, operable=True)
    assert vm.context.first_screen.primary_cta.disabled_reason is None
    assert "目前不提供更新" not in flat(vm) and "需登入後才能讀取持股" not in flat(vm)


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_operable_flag_changes_nothing_when_unconfigured(page):
    base = real_canonical(page, SNAP)
    assert HV.apply_holdings(base, view(S.UNCONFIGURED), operable=True) is base          # 未設定＝同一個物件（旗標不得單獨生效）
    assert HV.get_holdings_page_vm(page, SNAP, view(S.UNCONFIGURED), operable=True) == get_real_page_vm(page, SNAP)


def test_only_the_fed_cards_change_on_hold_page():
    base = real_canonical(P4_HOLD, SNAP)
    for operable in (False, True):                                                       # operable 只動 cta，不動任何 card
        got = HV.apply_holdings(base, AUTHORIZED_ROWS, operable=operable)
        assert [c["key"] for c in got["cards"]] == [c["key"] for c in base["cards"]]
        changed = [c["key"] for c, b in zip(got["cards"], base["cards"]) if c != b]
        assert changed == ["holdings_table"] if any(c["key"] == "holdings_table" for c in base["cards"]) else changed == []


# ════════════════════════════════════════════════════════════════════
# 字樣紀律（新增字樣只來自 DRAFT_*）＋ 純度
# ════════════════════════════════════════════════════════════════════
def test_vm_module_has_no_cjk_literal_of_its_own_except_structural_punctuation_and_error_message():
    tree = ast.parse((ROOT / "src/services/ui2/holdings_vm.py").read_text(encoding="utf-8"))
    cjk = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")
    found = sorted({node.value for node in ast.walk(tree)
                    if isinstance(node, ast.Constant) and isinstance(node.value, str) and cjk.search(node.value)
                    and not _is_docstring(tree, node)})
    # 允許：只有型別錯誤訊息（工程字樣，不上畫面）。⛔ 列文字模板（「（lots 」「、avg_price 」「）」）與列分隔「；」自 QA M2 起
    # 也必須是 `holdings_auth.DRAFT_TEXT_ROW_*` 常數（納入 DRAFT_TEXTS 待審清單）；VM 內不得再有任何自己的客戶字樣。
    assert found == ["需要 HoldingsReadView，收到 "], found


def test_vm_row_text_fragments_are_draft_constants_and_the_wording_is_unchanged():
    """M2：持股列文字的模板片段來自 DRAFT 常數（納入 DRAFT_TEXTS）；組出來的文字與常數化之前逐字相同。"""
    import shared.ui2_contract.holdings_auth as H
    fragments = (H.DRAFT_TEXT_ROW_LOTS_OPEN, H.DRAFT_TEXT_ROW_AVG_PRICE_SEP, H.DRAFT_TEXT_ROW_CLOSE, H.DRAFT_TEXT_ROW_JOIN)
    assert fragments == ("（lots ", "、avg_price ", "）", "；") and all(f in DRAFT_TEXTS for f in fragments)
    rows = (HoldingRowView("2330", 3.0, 600.5), HoldingRowView("0050", None, 150.0))
    assert HV._row_text(rows[0]) == "2330（lots 3、avg_price 600.5）"
    assert HV._row_text(rows[1]) == f"0050（lots {T.TEXT_MISSING_NOT_READY}、avg_price 150）"
    view = HoldingsReadView(HoldingsAuthView(S.AUTHORIZED), rows=rows, rows_seen=2)
    assert HV._rows_value(view) == f"2330（lots 3、avg_price 600.5）；0050（lots {T.TEXT_MISSING_NOT_READY}、avg_price 150）"


def test_vm_string_constants_with_customer_wording_guard_has_teeth():
    """守衛的牙：往 VM 原始碼注入一個自己的客戶字樣／模板片段 → 必須被抓到。"""
    src = (ROOT / "src/services/ui2/holdings_vm.py").read_text(encoding="utf-8")
    cjk = re.compile(r"[\u3000-\u9fff\uff00-\uffef]")
    for injected in ('x = "（lots "\n', 'x = "；"\n', 'x = "新字樣"\n'):
        tree = ast.parse(src + "\n" + injected)
        found = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                        and cjk.search(n.value) and not _is_docstring(tree, n)})
        assert found != ["需要 HoldingsReadView，收到 "], injected


def _is_docstring(tree: ast.Module, node: ast.Constant) -> bool:
    for parent in ast.walk(tree):
        body = getattr(parent, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and body[0].value is node:
            return True
    return False


def test_all_new_draft_texts_are_listed_for_customer_review():
    assert DRAFT_TEXT_CONNECTED_READONLY in DRAFT_TEXTS and DRAFT_TEXT_ROWS_DROPPED in DRAFT_TEXTS
    assert DRAFT_TEXT_RELOGIN in DRAFT_TEXTS
    assert len(DRAFT_TEXTS) == len(set(DRAFT_TEXTS))


def test_vm_dataclasses_are_frozen_so_rows_cannot_be_edited_after_the_fact():
    row = HoldingRowView("2330", 1, 1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        row.lots = 5                                                                      # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        AUTHORIZED_ROWS.rows = ()                                                         # type: ignore[misc]
