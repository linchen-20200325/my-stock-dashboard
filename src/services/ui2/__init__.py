"""New UI2（`src/ui2/`）的 L3 View Model 層。

⚠️ New UI2（`src/ui2/`）≠ Legacy New UI 的 `src/ui_v2/`。

- `*_vm.py`／`vm_common.py`：**純函式** VM builder（輸入＝canonical dict，輸出＝L0 VM 型別）。
  ⛔ streamlit、⛔ I/O、⛔ session_state、⛔ 讀時鐘、⛔ 聚合動作、⛔ 新增投資規則。
- `real_canonical.py`／`real_feed.py`：Real-data Preview 的 canonical 與唯讀 feed（產品唯一資料來源；Architecture Gate §10.2）。
- No-Fake（R23.177）：產品樹沒有任何示意資料或場景；測試用的合成輸入只存在於測試夾具目錄，產品不得載入（守衛見 `tests/test_no_fake_in_product.py`）。
"""
