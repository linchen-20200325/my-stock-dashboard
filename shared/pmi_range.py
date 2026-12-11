"""PMI 數值範圍分類（L0，純函式；Q40 D4）。

兩種「範圍檢查」**不是同一個適用檢查**，本檔把它們並列成具名常數，避免字面量漂移：

- **原始入庫寬閾值** `PMI_RAW_STORE_MIN/MAX` = [20, 80]：cron `scripts/update_macro_history.py`
  `_parse_pmi_csv_full` 的入庫防呆（只擋明顯解析錯誤；合法的極端原始觀測保留）。
- **正式消費合理範圍** `shared.signal_thresholds.PMI_VALID_MIN/MAX` = [30, 70]（SSOT，**本檔不改**）：
  正式計分／顯示前的 sanity。

分類（不丟棄任何原始觀測）：
- `IN_SANITY`：有限且 ∈ [30, 70] → 可供正式消費。
- `OUT_OF_SANITY_RAW_KEPT`：有限、∈ [20, 80] 但 ∉ [30, 70] → 原始入庫保留，正式消費判缺。
- `INVALID`：非有限、非數值或 ∉ [20, 80] → 不入庫。
"""
from __future__ import annotations

import math
from typing import Any

from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN

PMI_RAW_STORE_MIN: float = 20.0
PMI_RAW_STORE_MAX: float = 80.0

IN_SANITY = "IN_SANITY"
OUT_OF_SANITY_RAW_KEPT = "OUT_OF_SANITY_RAW_KEPT"
INVALID = "INVALID"


def classify_pmi(value: Any) -> str:
    """回傳 IN_SANITY／OUT_OF_SANITY_RAW_KEPT／INVALID；bool、None、NaN、inf 皆 INVALID。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        try:
            v = float(value)  # numpy 純量等
        except (TypeError, ValueError):
            return INVALID
        if isinstance(value, (str, bytes)):
            return INVALID
    else:
        v = float(value)
    if not math.isfinite(v):
        return INVALID
    if PMI_VALID_MIN <= v <= PMI_VALID_MAX:
        return IN_SANITY
    if PMI_RAW_STORE_MIN <= v <= PMI_RAW_STORE_MAX:
        return OUT_OF_SANITY_RAW_KEPT
    return INVALID
