"""src/compute/health/registry_calendar_map.py — registry identifier → FRESHNESS_POLICY key 對照（L2 純資料＋純函式）。

R2-REGISTRY-CALENDAR-MAP（#1199 comment 7471921583 方案 B；AI2 核證 Gate＝只登 FACT）。

目的：DATA_REGISTRY 無日曆欄（`test_data_registry_has_no_calendar_or_rights_field` 鎖定），
日曆種類唯一出處是 `shared.freshness_policy.FRESHNESS_POLICY`。本表只記「哪個 registry identifier
等同哪個 policy key」；日曆值一律經 `calendar_kind_from_policy` 讀取，⛔ 本檔不存任何日曆值。

登記條件（FACT 才登）：identifier 與 policy key 指向同一資料點，且有 state_key 一致性證據。
目前僅 ^VIX：
  - registry：src/data/core/data_registry.py DATA_REGISTRY 項目 identifier='^VIX'，
    state_key='macro_info.vix.current'
  - policy：shared/freshness_policy.py FRESHNESS_POLICY["VIX_Index"] = DailyPolicy(calendar="weekday")（約 180 行）
  - 一致性：src/compute/macro/dated_inputs.py extract_vix 取 macro_info['vix']['current'] 並以 KEY_VIX="VIX_Index" 輸出

⛔ 不登：^TWII、pcRatio、largeTraderFutQry（INFERENCE，僅推定）與其餘 NV 項——維持無法判定，不推定。
未命中 → None（呼叫端得 calendar_unavailable，fail closed）。
"""
from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from src.compute.health.four_axis_data_health import calendar_kind_from_policy

#: registry identifier → FRESHNESS_POLICY key（僅 FACT）。
REGISTRY_IDENTIFIER_TO_POLICY_KEYS: Mapping[str, tuple] = MappingProxyType({
    "^VIX": ("VIX_Index",),
})


def calendar_kind_for_registry_identifier(identifier) -> str | None:
    """identifier 命中對照表 → 經 `calendar_kind_from_policy` 讀日曆種類；未命中／無出處 → None。

    對照表若對應多個 policy key，僅在其日曆種類一致時回傳，否則 None（不擇一推定）。
    """
    if type(identifier) is not str:
        return None
    keys = REGISTRY_IDENTIFIER_TO_POLICY_KEYS.get(identifier)
    if not keys:
        return None
    kinds = {calendar_kind_from_policy(k) for k in keys}
    if len(kinds) != 1:
        return None
    return next(iter(kinds))
