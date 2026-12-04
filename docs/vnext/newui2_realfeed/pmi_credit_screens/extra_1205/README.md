# #1311 補件（D-1311-VF 列的最小缺件，2026-12-05）

來源：#1199 D-1311-VF（c7426831864）列為 NV 的三項。產品入口 `app_ui2.py` Real-data Preview，只讀 repo 內本地快取，零連外（Playwright 攔截非 loopback 請求，三次執行皆 0）。Streamlit 1.59.2，deviceScaleFactor 1。工具：`cap_pmi_extra.py.txt`。

| 檔案 | 補哪一項 | 畫面可見 |
|---|---|---|
| `data_firstscreen_390.png`／`data_firstscreen_1280.png` | 首屏計數 | 🗂 資料頁未裁切首屏：固定清單 8 項；已接入畫面 3 項／尚未提供 5 項；新鮮度在規則內 1、過期或可能已過期 1、資料未備 0；其他狀態：不可用 0、尚未評估 1 |
| `market_footer_390.png` | 📊 頁尾（r07 ② 的「2→3／6→5」） | 📊 市場頁捲到底：接入狀態「已接入畫面 3 項｜尚未提供 5 項」＋既有說明句 |
| `pmi_missing_390.png` | 缺檔異常態 | scratch 副本刪除 `data_cache/tw_pmi.parquet` → PMI 列「⬜ 資料未備」，不顯示顯名 |
| `pmi_corrupt_390.png` | 壞檔異常態 | scratch 副本把該檔截成前 200 bytes → PMI 列「🔴 來源目前不可用或資料異常」，不顯示顯名；其他列照常 |

缺檔／壞檔只在 scratch 副本（git archive）中製造，未改 repo 內資料檔。快取取得合法性維持 NV。
