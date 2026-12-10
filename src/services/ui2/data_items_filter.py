"""🗂「各項明細」狀態篩選（R1；純函式，無 I/O、無 streamlit）。

選項字樣＝**既有**狀態字句（逐字取自 `data_page`／`shared.ui2_contract.text`；⛔ 新增任何字串）。
語意：多選、預設全選；空選擇＝不篩（⛔ 以空畫面隱藏任何一列）；每一列恰屬一個選項（單選加總＝總列數）。
⛔ 改資料／分母／順序；⛔ 補值；missing／undeterminable 不得預設隱藏。
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

from shared.ui2_contract.models import FieldState, FieldVM, JudgementState
from shared.ui2_contract.text import TEXT_MISSING_NOT_READY, TEXT_NOT_EVALUATED, TEXT_RISK_CAP_UNDETERMINABLE
from src.services.ui2.data_page import (
    ITEM_TEXT_IN_RULE, ITEM_TEXT_NOT_PROVIDED, ITEM_TEXT_STALE, ITEM_TEXT_UNAVAILABLE, field_is_not_provided,
)

#: 選項鍵（固定順序；與 `data_page.ITEM_STATES` 同名＋capability 未接線）→ 既有狀態字句。
FILTER_OPTIONS: tuple[tuple[str, str], ...] = (
    ("in_rule", ITEM_TEXT_IN_RULE),
    ("stale", ITEM_TEXT_STALE),
    ("missing", TEXT_MISSING_NOT_READY),
    ("unavailable", ITEM_TEXT_UNAVAILABLE),
    ("not_evaluated", TEXT_NOT_EVALUATED),
    ("undeterminable", TEXT_RISK_CAP_UNDETERMINABLE),
    ("not_wired", ITEM_TEXT_NOT_PROVIDED),
)
FILTER_KEYS: tuple[str, ...] = tuple(k for k, _ in FILTER_OPTIONS)
FILTER_LABELS: dict[str, str] = dict(FILTER_OPTIONS)


def filter_key_of(field: FieldVM) -> str:
    """欄位 → 恰一個選項鍵。未知形狀 raise（⛔ 默默落成某一態）。"""
    if field_is_not_provided(field):
        return "not_wired"
    st = field.state
    if st is FieldState.OK:
        return "in_rule"
    if st is FieldState.STALE:
        return "stale"
    if st is FieldState.MISSING:
        return "missing"
    if st is FieldState.UNAVAILABLE:
        return "unavailable"
    if st is FieldState.NOT_EVALUATED:
        return "not_evaluated"
    if st is JudgementState.UNDETERMINABLE:
        return "undeterminable"
    raise ValueError(f"data items filter: unknown field state {st!r} (never silently coerced)")


def select_fields(fields: Sequence[FieldVM], selected: Iterable[str] | None) -> list[FieldVM]:
    """依選項鍵篩列（保持原順序）。`selected` 為空／None／全是未知鍵＝不篩（顯示全部）。"""
    keys = {k for k in (selected or ()) if k in FILTER_LABELS}
    if not keys:
        return list(fields)
    return [f for f in fields if filter_key_of(f) in keys]
