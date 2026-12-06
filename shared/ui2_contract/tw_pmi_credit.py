"""shared/ui2_contract/tw_pmi_credit.py — 🗂 資料頁「各項明細」台灣 PMI 列的來源顯名（L0；零 I/O、零 streamlit、零時鐘）。

客戶已核准的 6100 PMI 顯名 Copy（政府資料開放授權條款第 1 版＋創用CC姓名標示4.0國際轉換使用聲明）。
字樣**逐字**如下，⛔ 改字、⛔ 加年份／版號、⛔ 在別處重寫（L3／測試都只引用本常數）。
只在 PMI 列處於「有有效資料日的 in_rule／stale」時由 L3 `real_canonical._dated_item_spec` 附加於該列既有說明行之後；
missing／unavailable／undeterminable（沒有資料）一律不帶（⛔ 對沒有資料的列宣稱來源）。PMI 數值不上畫面。
"""
from __future__ import annotations

URL_TW_PMI_DATASET = "https://data.gov.tw/dataset/6100"
URL_OGDL_LICENSE = "https://data.gov.tw/license"
URL_CC_BY_4_0 = "https://creativecommons.org/licenses/by/4.0/"

TW_PMI_SOURCE_CREDIT = (
    "資料來源：國家發展委員會《臺灣採購經理人指數》（" + URL_TW_PMI_DATASET + "），"
    "依政府資料開放授權條款第 1 版（" + URL_OGDL_LICENSE + "）提供，"
    "並以創用CC姓名標示4.0國際（" + URL_CC_BY_4_0 + "）轉換使用；"
    "本頁僅顯示資料月與新鮮度判定，未顯示原始數值，非機關原始發布。"
)
