"""資料發布時效「顯示層」字樣常數（L0 契約；純字串，無 I/O、無時鐘）。

出處：GPT c7581270667 最新段（核准 c7604768089 第五段一般文案；AI2 relay 2026-12-11）。
⛔ 本檔字樣尚未接到畫面（`RELEASE_AXIS_DRAFT` 預設關）；內部碼（`ReleaseState`）一律不外露，只有下列人話。
"""
from __future__ import annotations

#: `ReleaseState.value` → 客戶可見字樣（七碼各自獨立，⛔ 併成「過期」或「缺」）。
RELEASE_STATE_TEXT: dict[str, str] = {
    "not_yet_published": "下一期尚未發布",                       # 僅「尚未到應發布時點且前期已證齊備」使用
    "release_due": "已到預期發布時間，資料尚未取得",              # ⛔ 不是過期判定、不得隱藏缺口
    "fetch_failed": "上游最近一次抓取失敗",                       # 獨立成狀態；⛔ 不蘊含資料新舊
    "source_quarantined": "來源已隔離，暫停使用",
    "missing_data": "資料未備",                                   # ⛔ 與「本次未取得」（`TEXT_MISSING_NOT_FETCHED`）分開
    "not_evaluated": "尚未評估",                                  # 只用於真的尚未載入
    "undetermined": "無法判定",                                   # 並列入計數
}

LABEL_RELEASE_STATE = "發布狀態"
LABEL_RELEASE_AXIS = "發布時效"
NOT_PROVEN = "尚未提供"                                         # 未證的量一律顯示此句（⛔ 補 0、⛔ 推估）

# ── 四量（各自獨立；缺來源參數／無法證實＝NOT_PROVEN）──
FMT_AGE_CALENDAR = "資料日距今 {n} 天"
FMT_AGE_TRADING = "資料日距今 {n} 個交易日"
FMT_AGE_WEEKDAY = "資料日距今 {n} 個平日（僅週一至五）"            # ⛔ 不是交易日；須明示僅週一至五（GPT c7581270667 17:17）
FMT_DELAY_HOURS = "發布至取得延遲 {n} 小時"                       # 未滿一日；真零顯示 0 小時
FMT_DELAY_UNDER_HOUR = "發布至取得延遲 未滿 1 小時"                # 正值不足一小時（⛔ 冒真零）
FMT_DELAY_DAYS_HOURS = "發布至取得延遲 {d} 天 {h} 小時"            # 滿一日：天＋小時
FMT_MISSED = "已錯過 {n} 期預期發布"
FMT_MISSED_DEADLINE = "（最早到期 {when}）"
FMT_TTL = {"s": "快取保存期限 {n} 秒", "min": "快取保存期限 {n} 分", "d": "快取保存期限 {n} 天"}
LABELS_QUANTITY = {
    "age": "資料日距今", "delay": "發布至取得延遲", "missed": "已錯過預期發布", "ttl": "快取保存期限",
}
