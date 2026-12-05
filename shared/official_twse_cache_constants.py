"""shared/official_twse_cache_constants.py — 官方 FMTQIK 本地快取三層共用的台北時區常數（L0，零 I/O、只依賴標準庫 datetime）。

目前的使用者：L3 新鮮度判定 `src/services/official_twse_freshness.py`（以台北日曆日評估「今天」）。
⚠️ 既有的 producer、fact service、store 各自仍有一份同值常數（台北偏移 8、`_TAIPEI_TZ`、17:00、週末起始 weekday 5、帳本 30 筆）；
那三檔受既有的 import 形狀鎖拘束（不得新增 shared import），要改成引用本檔須先調整形狀鎖（須總管裁示）。
在那之前以 `tests/test_official_twse_shared_constants.py` 的等值測試釘住「各份副本與本檔完全相同、不漂移」。

⛔ 本檔只放「值」，不放規則；新鮮度判定的規則在 L0 `shared/freshness_policy.py`（客戶 2026-10-14 已核准，單一來源），本檔不另設任何新鮮度門檻。
"""
from __future__ import annotations

from datetime import timedelta, timezone

#: 台北（UTC+8）相對 UTC 的整數小時偏移。台灣無日光節約時間。
TAIPEI_UTC_OFFSET_HOURS = 8
#: 台北時區（固定偏移，不依賴 tzdata）。
TAIPEI_TZ = timezone(timedelta(hours=TAIPEI_UTC_OFFSET_HOURS))
