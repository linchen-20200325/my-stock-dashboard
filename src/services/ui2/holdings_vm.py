"""個人持股唯讀接入 —— 💼 持股／👤 我的 兩頁的 canonical 覆寫（L3 純 VM；Phase 2）。

**純函式**（G2 照掃：⛔ streamlit／I/O／session_state／時鐘）。輸入＝`real_canonical(page, snap)` 的**公開輸出**＋一個 `HoldingsReadView`；
輸出＝同形狀的 canonical dict，再交給既有 VM builder（`build_skeleton_page_vm`）。

Q9（GPT #1199）：🗂 資料頁另只替換 data_overview 區的「Active Sheet 連線」一欄（與 👤「連線狀態」同函式同字樣；不動其他欄位）。

只替換 💼／👤 的 `current_state` 與（受本功能餵養的）`cards`；`context_rows`、`sections` **原樣保留**（CTA 在 VM 契約內恆 disabled；
真正可按的登入／登出／重新讀取是 view 層的原生按鈕，見 `src/ui2/views/_holdings_controls.py`）。

**可操作時去矛盾（`operable=True`，由殼依 `HoldingsPanel.operable` 傳入；客戶裁示 #1199 c7428458251）**：功能實際可操作（已設定且畫面上有登入連結或重新讀取鈕）時，
畫面不得與同功能並列「尚未開放」。故只在該情形下，把與本功能直接矛盾的**原因句**拿掉（`reason`／`disabled_reason` → None；⛔ 換成新字樣、⛔ 改狀態字樣）：
💼 主 CTA 的 disabled_reason；👤 的 action_needed／next_step 的 reason 與主 CTA 的 disabled_reason。其餘未開功能（動作判斷／今日變化／OneBrain／產業曝險…）一律不動。
`operable=False`（預設；含「已設定但沒有任何入口」的 fail-closed 錯誤）＝與先前逐位元相同。

- **UNCONFIGURED（或 `read is None`）→ 原樣回傳** real_canonical 的輸出（**同一個物件**，逐位元相同；`get_holdings_page_vm` 與 `get_real_page_vm` 結果相等）。
- 未登入／授權中／失效 ＝ `⬜ 資料未取得`（失效另附 DRAFT「請重新登入」）。
- 錯誤 ＝ `🔴 來源目前不可用：<原因類別>`（類別字樣是 DRAFT；⛔ 原因碼不上畫面）。
- 已授權 0 列 ＝ `⬜ 資料未備`（⛔ 不寫「0 檔」「0%」）。
- 已授權有列 ＝ **只顯示 Sheet 欄位原值**（ticker／lots／avg_price）；缺值顯式 `⬜`（⛔ 補 0）；
  ⛔ 不計算現價損益、⛔ 不餵 OneBrain、⛔ 不產生任何判定。`as_of` 一律 None（Sheet 沒有資料日；⛔ 用讀取時間頂替）。
- 被丟棄的列（`rows_dropped>0`）在 detail 以 DRAFT 字樣顯式標出（⛔ 靜默）。

新增字樣只來自 `holdings_auth.DRAFT_*`（尚未經客戶審核；A-8）——含持股列文字的模板片段（`DRAFT_TEXT_ROW_*`）；本檔不含任何自己的客戶字樣。
"""
from __future__ import annotations

from datetime import datetime

from collections.abc import Mapping
from typing import Any

from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import (
    DRAFT_TEXT_CONNECTED_READONLY, DRAFT_TEXT_ROW_AVG_PRICE_SEP, DRAFT_TEXT_ROW_CLOSE, DRAFT_TEXT_ROW_JOIN,
    DRAFT_TEXT_ROW_LOTS_OPEN, DRAFT_TEXT_ROWS_DROPPED, HoldingRowView, HoldingsAuthState, HoldingsReadView,
    holdings_detail_text, holdings_empty_state_text, holdings_status_text,
)
from shared.ui2_contract.models import PageVM
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME
from src.services.ui2.real_canonical import RealFeedSnapshot, get_real_page_vm, real_canonical
from src.services.ui2.skeleton_vm import build_skeleton_page_vm

#: 受本功能餵養的 card key（其餘 card 原樣保留）。
_FED_CARD_KEY = {P4_HOLD: "holdings_table", P4_ME: "portfolio"}
#: 與登入有關、但本功能**沒有**餵養的 me 頁 card（google／sheet／watchlist）：已設定態下原本的「需登入…尚未開放」原因句不再成立 → 拿掉原因（仍是 ⬜ 尚未提供）。
_ME_UNFED_CARDS = frozenset({"google", "sheet", "watchlist"})
#: 👤 第一屏中，原因句為「需登入 Google 才能顯示，目前尚未開放」的兩列；可操作時與「可登入／可重新讀取」矛盾，故拿掉原因句（欄位本身與其狀態字樣不動）。
_ME_CONTRADICTED_FIELDS = ("action_needed", "next_step")


def _without_cta_reason(cta: Mapping[str, Any]) -> dict:
    """主 CTA 的 disabled_reason 原本寫「需登入…尚未開放」；可操作時與登入／重新讀取入口矛盾 → None（label 不變、仍 disabled）。"""
    return {**cta, "disabled_reason": None}


def _num_text(value: "float | None") -> str:
    """Sheet 數值原值的文字（15 位有效數字，不補 0、不四捨五入到金額）；缺值＝⬜（⛔ 補 0）。"""
    return T.TEXT_MISSING_NOT_READY if value is None else format(value, ".15g")


def _row_text(row: HoldingRowView) -> str:
    return (f"{row.ticker}{DRAFT_TEXT_ROW_LOTS_OPEN}{_num_text(row.lots)}"
            f"{DRAFT_TEXT_ROW_AVG_PRICE_SEP}{_num_text(row.avg_price)}{DRAFT_TEXT_ROW_CLOSE}")


def _spec(key: str, label: str, view: HoldingsReadView, *, ok_value: "str | None" = None) -> dict:
    """一個欄位的 canonical spec（授權態 → 既有狀態字樣／原值）。`ok_value`：已授權有列時要顯示的原值字串。"""
    base: dict[str, Any] = {"key": key, "label": label, "value": None, "as_of": None, "source": None, "reason": None}
    state = view.auth.state
    status = holdings_status_text(view)
    if state is HoldingsAuthState.ERROR:
        return {**base, "state": "unavailable", "sub_reason": status}
    if state is HoldingsAuthState.AUTHORIZED:
        # 說明句三分（R7-ES-S1）：有可顯示列＋有丟列＝「部分…」；沒有可顯示列＝Q3（全部格式不符，N＝rows_seen）或 Q6（沒讀到可顯示資料）。
        reason = holdings_empty_state_text(view) if not view.rows else (DRAFT_TEXT_ROWS_DROPPED if view.rows_dropped else None)
        if ok_value is None:                                    # 0 列（或全數被丟棄）→ ⬜ 資料未備（⛔ 0 檔、⛔ 0%）
            return {**base, "missing_kind": "not_ready", "reason": reason}
        return {**base, "value": ok_value, "reason": reason}
    # LOGGED_OUT／AUTHORIZING／EXPIRED → ⬜ 資料未取得（失效另附 DRAFT 重新登入提示）
    return {**base, "missing_kind": "not_fetched", "reason": holdings_detail_text(view)}


def _rows_value(view: HoldingsReadView) -> "str | None":
    return DRAFT_TEXT_ROW_JOIN.join(_row_text(r) for r in view.rows) if view.rows else None


#: 🗂 資料頁「Active Sheet 連線」欄（Q9；`data_page.data_page_canonical` 的 data_overview／active_sheet）。
_DATA_SECTION_KEY = "data_overview"
_DATA_SHEET_FIELD_KEY = "active_sheet"


def _apply_data_sheet(canonical: Mapping[str, Any], read: HoldingsReadView) -> Mapping[str, Any]:
    """Q9：🗂 資料頁的「Active Sheet 連線」欄＝與 👤「連線狀態」**同一函式、同一輸入、同一字樣**（`_spec`＋`holdings_auth` 既有字樣）。
    只換這一欄；其餘欄位／區塊原物保留；找不到該欄（canonical 形狀不符）→ 原樣回傳同一物件（⛔ 猜位置、⛔ 補欄）。
    不新增任何字串、不讀 Sheet（`read` 是 L6 每 rerun 已算好的同一個唯讀結果）、不就地修改輸入。"""
    sections = canonical.get("sections")
    if not isinstance(sections, (list, tuple)):
        return canonical
    authorized = read.auth.state is HoldingsAuthState.AUTHORIZED
    out_sections: list = []
    hit = False
    for sec in sections:
        if isinstance(sec, Mapping) and sec.get("key") == _DATA_SECTION_KEY:
            fields = []
            for f in sec.get("fields", ()):
                if isinstance(f, Mapping) and f.get("key") == _DATA_SHEET_FIELD_KEY:
                    hit = True
                    f = _spec(f["key"], f["label"], read, ok_value=DRAFT_TEXT_CONNECTED_READONLY if authorized else None)
                fields.append(f)
            sec = {**sec, "fields": fields}
        out_sections.append(sec)
    return {**canonical, "sections": out_sections} if hit else canonical


def apply_holdings(canonical: Mapping[str, Any], read: "HoldingsReadView | None", *, operable: bool = False) -> Mapping[str, Any]:
    """canonical → 套用持股讀取結果後的 canonical。UNCONFIGURED／None／非 💼👤 → **原樣回傳同一個物件**。不就地修改輸入。
    `operable`＝功能實際可操作（見模組說明）；只在已設定且為 True 時才拿掉與之矛盾的「尚未開放」原因句。"""
    if read is None:
        return canonical
    if not isinstance(read, HoldingsReadView):
        raise TypeError(f"需要 HoldingsReadView，收到 {type(read)!r}")
    page = canonical.get("page")
    if read.auth.state is HoldingsAuthState.UNCONFIGURED or page not in (P4_HOLD, P4_ME, P4_DATA):
        return canonical
    if page == P4_DATA:
        return _apply_data_sheet(canonical, read)
    authorized = read.auth.state is HoldingsAuthState.AUTHORIZED
    rows_value = _rows_value(read)
    cur = canonical["current_state"]
    if page == P4_HOLD:
        current = _spec(cur["key"], cur["label"], read, ok_value=rows_value)
    else:                                                        # 👤 連線狀態：已授權＝DRAFT「已連線（唯讀）」；0 列也是已連線
        current = (_spec(cur["key"], cur["label"], read, ok_value=DRAFT_TEXT_CONNECTED_READONLY) if authorized
                   else _spec(cur["key"], cur["label"], read))
    cards = []
    for card in canonical.get("cards", ()):
        if card["key"] == _FED_CARD_KEY[page]:
            cards.append(_spec(card["key"], card["label"], read, ok_value=rows_value))
        elif page == P4_ME and card["key"] in _ME_UNFED_CARDS:
            cards.append({**card, "reason": None})
        else:
            cards.append(card)
    out = {**canonical, "current_state": current, "cards": cards}
    if operable:
        out["cta"] = _without_cta_reason(canonical["cta"])
        if page == P4_ME:
            for key in _ME_CONTRADICTED_FIELDS:
                if canonical.get(key) is not None:
                    out[key] = {**canonical[key], "reason": None}
    return out


def get_holdings_page_vm(page_id: str, snap: RealFeedSnapshot, read: "HoldingsReadView | None", *,
                         top_n: "int | None" = None, mode: "str | None" = None, operable: bool = False,
                         now: "datetime | None" = None) -> PageVM:
    """殼的 VM 入口：沒有持股功能（None／UNCONFIGURED）或非 💼👤 → 與 `get_real_page_vm` 完全相同。`operable` 見 `apply_holdings`。"""
    if (read is None or not isinstance(read, HoldingsReadView) or read.auth.state is HoldingsAuthState.UNCONFIGURED
            or page_id not in (P4_HOLD, P4_ME, P4_DATA)):
        if read is not None and not isinstance(read, HoldingsReadView):
            raise TypeError(f"需要 HoldingsReadView，收到 {type(read)!r}")
        return get_real_page_vm(page_id, snap, top_n=top_n, mode=mode, now=now)
    return build_skeleton_page_vm(dict(apply_holdings(real_canonical(page_id, snap, now=now), read, operable=operable)),
                                  top_n=top_n, mode=mode)
