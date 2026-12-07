"""L3 Service — 「🗂 資料與設定」四軸頁 View Model 串接（B-FOURAXIS-L3-S2）。

純串接，三步：`get_four_axis_status_supply(...)` → `.to_plain_dict()` → `build_four_axis_vm(...)`。
⛔ 不吞例外、不補值、不自建快取、不連網、不讀時鐘；`today`／`calendar` 由呼叫端傳入，未傳則維持
`get_four_axis_status_supply` 既有處置（本檔不改其語意、不新增門檻、不新增文案）。
⛔ 不 import `src.ui2`／streamlit／decision_digest*／`src.data`（資料只經 `four_axis_data_health_service`）。
本檔刻意放在 `src/services/ui2/` 之外（同 `ui2_holdings_readonly_service.py` 的理由）。
"""
from __future__ import annotations

from typing import Any

from src.services.four_axis_data_health_service import get_four_axis_status_supply
from src.services.ui2.four_axis_vm import FourAxisVM, build_four_axis_vm


def get_four_axis_page_vm(
    *,
    as_of: str | None = None,
    measured_commit: str | None = None,
    segments: Any = None,
    correctness_records: Any = None,
    freshness_items: Any = None,
    today: Any = None,
    calendar: Any = None,
) -> FourAxisVM:
    """資料與設定頁用：四軸狀態 → View Model（參數原樣透傳給 `get_four_axis_status_supply`）。"""
    supply = get_four_axis_status_supply(
        as_of=as_of, measured_commit=measured_commit, segments=segments,
        correctness_records=correctness_records, freshness_items=freshness_items,
        today=today, calendar=calendar)
    return build_four_axis_vm(supply.to_plain_dict())


__all__ = ["get_four_axis_page_vm"]
