# newui2_batch3b — 歷史量測證據（非現行產品證據）

**狀態：歷史（HISTORICAL）。這個目錄的 JSON 與 PNG 是 FAKE 軸（Preview 時期的示意資料）的量測存檔，不是現行產品證據。**

- 產出時間：2026-12-02（`meta.git_sha`＝`7bfa1cd7e57ca6c1806c9d853e929cf536d059df`，`meta.source_hash`＝`fa5214b0…`）。
- 當時的產品入口還有 FAKE 預設與開發面（`?ui2_dev=1`）；客戶 R23.177／R23.178 永久裁示「產品零假資料」之後，該路徑已自產品移除，
  **這批量測無法再由產品入口重生**。
- 依 R23.178 裁示：**原檔不覆寫、不改一個位元組、不洗 meta**。`viewport_measurements.json` 與 `viewport_measurements_streamlit156.json`
  的 sha256 由 `tests/test_ui2_real_feed.py::test_batch3b_historical_evidence_is_pinned_byte_for_byte` 釘住；它們**不再**參與 DEC-137 的 source_hash 新鮮度檢查
  （改由下方「等強度重驗」取代，理由逐條寫在該測試的 docstring）。
- 現行證據：
  - 產品（Real-data Preview）：`docs/vnext/newui2_realfeed/`（在清理後的 HEAD 重測，source_hash 現算比對）。
  - FAKE 版面回歸的等強度重驗（**夾具驅動，不是產品證據**）：`docs/vnext/newui2_batch3b_fixture/`（同一組 120 個狀態、兩個 Streamlit 版本）。

任何人不得把本目錄的數字當成現行產品行為引用。
