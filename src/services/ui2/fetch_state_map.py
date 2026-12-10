"""R7-S10-SOURCE-DENOM A3（m1b_m2）／A4（pmi）：「資料集中繼資料＋資料月」→ 資料頁項目狀態的**隔離映射**（純函式）。

授權：GPT #1199 c7574516879 Q5（A3/A4 沿已核 policy 做隔離映射；NO_NEW_DATA 非失敗、UNDETERMINED 非 fresh；未核來源／真接線不放行）；
AI2 計畫核 PASS（降級 A）。**本模組目前 0 個 production consumer、不接 snapshot、不讀 data_cache、不產生任何顯示**：
`data_page.WIRED_ITEM_KEYS` 仍只有 twii／regime；把 m1b_m2／pmi 顯示成已接入列須 G1 逐用途核證資料月來源權利後另批（HOLD 不變）。

兩軸獨立（DEC-148／`shared/fetch_outcome.py` 檔頭）：
- 新鮮度軸（資料月 vs 正常發布週期）：`shared.freshness_policy.assess_monthly`（沿用既有門檻，⛔ 新增門檻）。
  FRESH→in_rule；STALE→stale；MISSING→missing；UNDETERMINED（含資料月≥當月）→undeterminable。
- 上游軸（這一次抓取請求）：`shared.upstream_state.classify_upstream`。NO_NEW_DATA／FETCH_FAILED／UNDETERMINED 只**附句**，
  **永不升級、也不降級**新鮮度軸的狀態（NO_NEW_DATA≠新鮮；FETCH_FAILED≠過期；與已核 twii 列同模式）。
- 缺值：row_count==0 或無資料月 → missing（⛔ 補 0）；dataset 缺／非 Mapping／資料月型別錯 → undeterminable（fail closed，⛔ 假綠）。
`"ism_pmi"` 為 `MACRO_PUBLICATION_LAG_DAYS` 內**台灣 PMI** 的歷史誤稱（見 `shared/freshness_policy.py`），此處沿用、不改名。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from shared.freshness_policy import FreshnessStatus, assess_monthly
from shared.upstream_state import classify_upstream, upstream_state_text
from src.services.ui2.data_page import S_IN_RULE, S_MISSING, S_STALE, S_UNDETERMINABLE

#: 資料頁項目鍵 → `MACRO_PUBLICATION_LAG_DAYS` 的 lag_key（固定表；⛔ 動態組字串）。
LAG_KEY_BY_ITEM: dict[str, str] = {"m1b_m2": "m1b_m2", "pmi": "ism_pmi"}

_STATE_BY_FRESHNESS = {
    FreshnessStatus.FRESH: S_IN_RULE,
    FreshnessStatus.STALE: S_STALE,
    FreshnessStatus.MISSING: S_MISSING,
    FreshnessStatus.UNDETERMINED: S_UNDETERMINABLE,
}


@dataclass(frozen=True)
class ItemFetchState:
    """映射結果。`state`∈`data_page.ITEM_STATES`；`upstream_text`＝既有上游句（無上游問題＝空字串）。"""
    state: str
    upstream_text: str


def _row_count_is_zero(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v == 0


def map_item_state(item_key: str, dataset: object, data_month: date | None, *, today: date) -> ItemFetchState:
    """單一項目（m1b_m2／pmi）→ 狀態。`dataset`＝metadata.json 的該 dataset 區塊（last_error／fetch_outcome／fetch_evidence／row_count）。
    `item_key` 不在 `LAG_KEY_BY_ITEM` → ValueError（程式錯誤，⛔ 默默當成某項）。"""
    if item_key not in LAG_KEY_BY_ITEM:
        raise ValueError(f"unsupported item_key {item_key!r}")
    if not isinstance(dataset, Mapping):
        return ItemFetchState(S_UNDETERMINABLE, "")
    up, _ev = classify_upstream(dataset.get("last_error"), dataset.get("fetch_outcome"), dataset.get("fetch_evidence"))
    up_text = upstream_state_text(up)
    if _row_count_is_zero(dataset.get("row_count")):
        return ItemFetchState(S_MISSING, up_text)
    try:
        verdict = assess_monthly(data_month, today=today, lag_key=LAG_KEY_BY_ITEM[item_key])
    except (TypeError, ValueError):          # 資料月型別錯／非月初／today 非 date：fail closed
        return ItemFetchState(S_UNDETERMINABLE, up_text)
    return ItemFetchState(_STATE_BY_FRESHNESS[verdict.status], up_text)
