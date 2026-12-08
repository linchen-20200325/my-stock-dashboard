"""P3 個人持股唯讀接入 —— 「可操作時不得與同功能並列『尚未開放』」整合測試（AppTest；注入假 snapshot 與合成 panel；零網路）。

客戶裁示（#1199 c7428458251）：功能實際可操作（旗標開且配置有效＝panel 已設定，且畫面上有登入連結或重新讀取鈕）時，不得與同功能並列「尚未開放」；
未配置、未登入、失敗、其他未開功能照實顯示原狀態。失敗／未登入／未備不得當成 0 或無持股。**不新增任何文案**：只是把互相矛盾的原因句拿掉、
把持股表槽改畫該欄位自己（已核准）的狀態字樣。

守衛：
- 可操作的每一個狀態（未登入／失效／錯誤有 token／已授權有列／0 列／丟 1 列／全丟），💼 持股表槽與 👤 第一屏都不含矛盾句，且仍含各自的已核准狀態字；
- 不可操作（已設定但沒有登入連結也沒有重新讀取鈕：fail-closed `no_browser_binding`）＝原字樣照舊（功能真的不可用）；
- 未設定（UNCONFIGURED）＝與沒有這個功能逐位元相同（五頁整棵樹，見 `test_p3_holdings_shell`）；這裡再釘「原字樣仍在」；
- 其他未開功能（OneBrain／動作判斷／今日變化／產業曝險）的「尚未開放」字樣**不得**被誤拿掉。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import re

import pytest

from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract import holdings_reasons as R
from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import HoldingRowView, HoldingsAuthState as S
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.pages import P4_HOLD, P4_ME
from src.services.ui2.real_canonical import _R_ME
from tests.test_p3_holdings_shell import (
    AUTHORIZED, ERROR_PANEL, LOGGED_OUT, LOGIN_URL, SNAP, UNCONFIGURED, _page_text, noop, start, view,
)

ROWS = (HoldingRowView("2330", 3, 600.5), HoldingRowView("0050", None, 150))
HOLD_CTA_REASON = "目前不提供更新；需登入後才能讀取持股"
HOLD_CTA_REASON_FRAGMENT = "需登入後才能讀取持股"
ME_CTA_REASON = "登入與 Sheet 操作尚未開放"
CONTRADICTIONS = (T.HOLD_TABLE_REASON, _R_ME, ME_CTA_REASON, HOLD_CTA_REASON_FRAGMENT, HOLD_CTA_REASON)

EXPIRED = HoldingsPanel(view(S.EXPIRED, R.REASON_TOKEN_EXPIRED), login_url=LOGIN_URL)
ZERO_ROWS = HoldingsPanel(view(S.AUTHORIZED, rows=(), rows_seen=0, read_at="2026-01-01T00:00:00+00:00"),
                          on_reload=noop, on_logout=noop)
DROP_ONE = HoldingsPanel(view(S.AUTHORIZED, rows=ROWS, rows_seen=3, rows_dropped=1, read_at="2026-01-01T00:00:00+00:00"),
                         on_reload=noop, on_logout=noop)
DROP_ALL = HoldingsPanel(view(S.AUTHORIZED, rows=(), rows_seen=2, rows_dropped=2, read_at="2026-01-01T00:00:00+00:00"),
                         on_reload=noop, on_logout=noop)
NO_BROWSER = HoldingsPanel(view(S.ERROR, R.REASON_NO_BROWSER_BINDING))           # 已設定、無連結、無鈕（fail-closed）

ROW_TEXT = "2330（lots 3、avg_price 600.5）；0050（lots ⬜ 資料未備、avg_price 150）"
# (id, panel, 💼 持股表槽必含, 👤 連線狀態必含)
OPERABLE = [
    ("logged_out", LOGGED_OUT, [T.TEXT_MISSING_NOT_FETCHED], [T.TEXT_MISSING_NOT_FETCHED]),
    ("expired", EXPIRED, [T.TEXT_MISSING_NOT_FETCHED, H.DRAFT_TEXT_RELOGIN], [T.TEXT_MISSING_NOT_FETCHED, H.DRAFT_TEXT_RELOGIN]),
    ("error_5xx", ERROR_PANEL, [T.TEXT_UNAVAILABLE, H.DRAFT_CATEGORY_NETWORK], [T.TEXT_UNAVAILABLE, H.DRAFT_CATEGORY_NETWORK]),
    ("authorized_rows", AUTHORIZED, [ROW_TEXT], [H.DRAFT_TEXT_CONNECTED_READONLY]),
    ("authorized_zero_rows", ZERO_ROWS, [T.TEXT_MISSING_NOT_READY, H.DRAFT_TEXT_NO_DISPLAYABLE_ROWS], [H.DRAFT_TEXT_CONNECTED_READONLY]),
    ("authorized_drop_one", DROP_ONE, [ROW_TEXT, H.DRAFT_TEXT_ROWS_DROPPED], [H.DRAFT_TEXT_CONNECTED_READONLY]),
    # R7-ES-S1（客戶 c7498997731 核准更新本列）：全部列被丟＝Q3（N＝rows_seen＝2），不是「部分」
    ("authorized_drop_all", DROP_ALL, [T.TEXT_MISSING_NOT_READY, H.DRAFT_TEXT_ALL_ROWS_INVALID.format(n=2)], [H.DRAFT_TEXT_CONNECTED_READONLY]),
]
IDS = [o[0] for o in OPERABLE]


@pytest.fixture(autouse=True)
def _snapshot(monkeypatch):
    from src.ui2.shell import app as shell
    monkeypatch.setattr(shell, "read_real_snapshot", lambda **_k: SNAP)


def table_slot_text(at) -> str:
    """💼 持股表槽（`data-ui2-l1="hold_table"` 內 `.ui2-ht__empty`）的可見文字。"""
    blocks = [m.value for m in at.markdown if 'data-ui2-l1="hold_table"' in m.value]
    assert len(blocks) == 1, len(blocks)
    inner = re.search(r'<div class="ui2-ht__empty">(.*?)</div></div>', blocks[0], re.S)
    assert inner, blocks[0]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner.group(1))).strip()


def first_screen_text(at) -> str:
    """👤 第一屏（`.ui2-qa`）的可見文字。"""
    blocks = [m.value for m in at.markdown if 'class="ui2-qa"' in m.value]
    assert len(blocks) == 1, len(blocks)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", blocks[0])).strip()


_ZERO_PCT = re.compile(r"(?<![0-9.])0%")


_Q3_RE = re.compile(re.escape(H.DRAFT_TEXT_ALL_ROWS_INVALID).replace(re.escape("{n}"), r"[1-9][0-9]*"))


def _without_approved_q3(text: str) -> str:
    """只移除「已核准 Q3 原句」（N 為正整數）；其他任何形式的「沒有持股」「0 檔」等仍照舊判紅（放行範圍＝逐字原句，不是子字串）。"""
    return _Q3_RE.sub("", text)


def assert_no_zero_or_empty_claim(text: str, baseline: str, where) -> None:
    """整個畫面不得比「沒有這個功能」多出「0 檔」「無持股」「0%」（失敗／未登入／未備不得當成 0 或無持股）。"""
    text = _without_approved_q3(text)                                      # R7-ES-S1：僅放行客戶已核 Q3 原句（內含否定式「不代表沒有持股」）
    for bad in ("0 檔", "0檔", "無持股", "沒有持股"):
        assert text.count(bad) <= baseline.count(bad), (where, bad)
    assert len(_ZERO_PCT.findall(text)) <= len(_ZERO_PCT.findall(baseline)), where


@pytest.mark.parametrize("panel", [o[1] for o in OPERABLE], ids=IDS)
def test_operable_flag_matches_the_buttons_actually_drawn(panel):
    """`operable`＝畫面上真的有登入連結或重新讀取鈕（SSOT 在 panel；VM 與 view 都吃同一個值）。"""
    assert panel.operable is True
    assert NO_BROWSER.operable is False and NO_BROWSER.configured is True and UNCONFIGURED.operable is False


@pytest.mark.parametrize("name,panel,hold_must,me_must", OPERABLE, ids=IDS)
def test_hold_page_operable_has_no_contradiction_and_slot_matches_the_status(name, panel, hold_must, me_must):
    at = start(panel, page=P4_HOLD)
    text = _page_text(at)
    for bad in (T.HOLD_TABLE_REASON, HOLD_CTA_REASON_FRAGMENT, HOLD_CTA_REASON):
        assert bad not in text, (name, bad)
    slot = table_slot_text(at)
    for ok in hold_must:
        assert ok in slot, (name, ok, slot)
    assert T.TEXT_NOT_PROVIDED not in slot                                  # 槽內不再是 `⬜ 尚未提供`（它與可登入互相矛盾）
    for bad in ("0 檔", "0檔", "無持股", "沒有持股", "0%"):                  # 失敗／未登入／未備不得當成 0 或無持股（R7-ES-S1：僅放行已核 Q3 原句）
        assert bad not in _without_approved_q3(slot), (name, bad, slot)
    assert "🚀 更新持股戰情" in text                                         # CTA 本體仍在（只是沒有矛盾原因句）
    assert_no_zero_or_empty_claim(text, _page_text(start(None, pass_holdings=False, page=P4_HOLD)), (name, "hold"))
    # 組合狀態行與表槽一致（同一個欄位、同一份狀態字樣）
    status = next(m.value for m in at.markdown if 'data-ui2-l1="hold_status"' in m.value)
    for ok in hold_must[:1]:
        assert ok in re.sub(r"<[^>]+>", " ", status), (name, ok)


@pytest.mark.parametrize("name,panel,hold_must,me_must", OPERABLE, ids=IDS)
def test_me_page_operable_has_no_contradiction_and_keeps_its_status(name, panel, hold_must, me_must):
    at = start(panel, page=P4_ME)
    text = _page_text(at)
    for bad in (_R_ME, ME_CTA_REASON):
        assert bad not in text, (name, bad)
    first = first_screen_text(at)
    for ok in me_must:
        assert ok in first, (name, ok, first)
    for label in ("連線狀態", "連線異常", "下一步", "帳戶管理"):              # 欄位與 CTA 本體都還在，只拿掉矛盾原因句
        assert label in first, (name, label)
    assert_no_zero_or_empty_claim(text, _page_text(start(None, pass_holdings=False, page=P4_ME)), (name, "me"))


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
@pytest.mark.parametrize("name,panel,hold_must,me_must", OPERABLE, ids=IDS)
def test_other_unopened_features_keep_their_own_not_open_wording(page, name, panel, hold_must, me_must):
    """去矛盾只動「與本功能矛盾」的字樣：其他未開功能（動作判斷／今日變化／OneBrain／產業曝險；Strategy／Audit…）原樣照舊。"""
    text = _page_text(start(panel, page=page))
    baseline = _page_text(start(None, pass_holdings=False, page=page))
    if page == P4_HOLD:
        for keep in (T.HOLD_PRIMARY_REASON, T.HOLD_CAP_REASON, "動作判斷功能尚未開放", "今日變化比較功能尚未開放", "此功能尚未開放"):
            assert keep in baseline and keep in text, (name, keep)
    else:
        assert text.count("此項目尚未開放") == baseline.count("此項目尚未開放") and "此項目尚未開放" in text
        assert text.count("此功能尚未開放") == baseline.count("此功能尚未開放")


@pytest.mark.parametrize("page,must", [(P4_HOLD, [T.HOLD_TABLE_REASON, HOLD_CTA_REASON]), (P4_ME, [_R_ME, ME_CTA_REASON])])
def test_configured_but_not_operable_keeps_the_original_wording(page, must):
    """已設定、但沒有登入連結也沒有重新讀取鈕（fail-closed）＝功能實際不可操作 → 原狀態文字維持（含「尚未開放」）。"""
    assert NO_BROWSER.operable is False
    at = start(NO_BROWSER, page=page)
    text = _page_text(at)
    for keep in must:
        assert keep in text, keep
    if page == P4_HOLD:
        assert T.HOLD_TABLE_REASON in table_slot_text(at)
    assert "來源目前不可用" in text and H.DRAFT_CATEGORY_SECURITY in text        # 狀態行仍照實顯示失敗類別


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_unconfigured_keeps_the_original_wording(page):
    """未配置＝原字樣照舊（逐位元相同另見 `test_p3_holdings_shell::test_none_and_unconfigured_panel_render_exactly_like_no_feature`）。"""
    text = _page_text(start(UNCONFIGURED, page=page))
    for keep in ([T.HOLD_TABLE_REASON, HOLD_CTA_REASON] if page == P4_HOLD else [_R_ME, ME_CTA_REASON]):
        assert keep in text


# ── R7-ES-S1-e（G1 SHOULD）：頁面層——Q3 只出現在「全部列被丟」那一列；每個畫面區塊最多一次 ────────────────
# 事實：💼 的組合狀態行與持股表槽、👤 的連線狀態與持股 card 本來就由同一個 `_spec` 餵同一份說明句（舊「部分…」句同樣出現兩次），
# 故整頁為 2 次、分屬 2 個不同區塊；本守衛釘「其他情況 0 次、drop_all 每頁恰 2 次且每個區塊 ≤1 次」。
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
@pytest.mark.parametrize("name,panel,hold_must,me_must", OPERABLE, ids=IDS)
def test_q3_sentence_appears_only_for_authorized_drop_all_and_at_most_once_per_block(page, name, panel, hold_must, me_must):
    at = start(panel, page=page)
    per_block = [len(_Q3_RE.findall(re.sub(r"<[^>]+>", " ", re.sub(r"\s+", " ", m.value)))) for m in at.markdown]
    if name == "authorized_drop_all":
        assert max(per_block) == 1 and sum(per_block) == 2, (page, per_block)
    else:
        assert sum(per_block) == 0, (page, name, per_block)
