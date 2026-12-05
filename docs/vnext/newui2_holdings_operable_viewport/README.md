# 💼 持股頁 operable 版面量測（fixture 驅動）

**這是量測紀錄，不是驗收通過聲明，也不是產品證據。** 不代表 QA PASS、Design Gate PASS、CI PASS 或任何 Ready／merge 授權。

## 資料誠實註記（請先讀）

- **持股資料是合成的**：代號為虛構的 `9001…`（本批 6 列與 20 列兩組），lots／avg_price 由固定公式產生（第 3、6、9… 列缺 lots，第 5、10、15… 列缺 avg_price，走 ⬜ 缺值路徑；第 15 列兩者皆缺）。**非真實 Sheet、非任何人的持股。** JSON `meta.fixture` 為 `true`，`meta.evidence_kind` 為 `fixture-driven, not product evidence`，`meta.note` 明寫「合成持股，非真實資料」。
- 持股面板是由測試用 launcher 注入的：產品入口 `app_ui2.py` 末段是 `run(..., holdings=run_holdings_readonly())`，旗標預設關；正式量測（`measure_viewport.py`）因此量不到 operable（已授權、有列）版面。本工具在 `runpy` 執行 `app_ui2.py` 前，以只含 `run_holdings_readonly` 的替身模組取代 `src.services.ui2_holdings_readonly_service`，回傳合成 `HoldingsPanel`（AUTHORIZED、`on_reload`／`on_logout` 為 no-op，`operable` 為 True）。真 L3 持股服務、OAuth、secrets 全不參與。畫面仍由真 shell／真 VM／真 view 產生。
- 市場區塊（頁首狀態列等）是本機 Real feed 快取的原樣讀取，不在本量測關注範圍。
- 本紀錄單組產生，未經非作者 QA。量到什麼就寫什麼：不含通過／失敗判定。

## 與 DEC-137 證據的關係（為何不改 `measure_viewport.py`）

`measure_viewport.source_files()`＝`src/ui2/**`＋`app_ui2.py`＋`tests/ui2_viewport/measure_viewport.py`。本工具（`holdings_operable_launcher.py`、`holdings_operable_shots.py`）是同目錄**兄弟工具**（先例：`wired_status_*`），不在該範圍內，因此 4 份 DEC-137 證據 JSON 的 `source_hash` 不受影響；`measure_viewport.py`、`app_ui2.py`、`src/ui2/**` 零變更。守衛：`tests/test_p3_g05_launcher_guard.py`。

## 內容

- `holdings_operable_measurements.json`：`meta`（工具、fixture 標記、git_sha、`source_hash`、Playwright／Chromium／Streamlit 版本、對外請求計數、各列數的合成列明細）＋ `results`（每個〔列數 × 視窗〕一筆）。視窗：`390x844`、`1440x900`。列數：6、20。
- 每筆含：各區塊（`hold_status`、`first_screen`＝第一屏「組合狀態」卡、`hold_cap_slot`、`onebrain`、`hold_primary_slot`、`hold_table`）的位置／高度／行數／截斷／右緣溢出；`hold_table` 的表頭欄可見性、`tbody` 列數、`ui2-ht__empty` 的 CSS 與行數；持股文字依「；」逐筆分段的折行數（`table.row_segments`、`status.segments`）；重新讀取／登出鈕；DOM 順序與視覺順序；區塊兩兩重疊；整頁水平捲動；`mv_*`＝官方 `MV.measure_state` 回傳中與持股頁有關的欄位。數值取到小數 1 位。
- `holdings_operable_rows<N>_<寬>_full.png`：把視窗高度暫時放大到內容高度（≤3000px）的整頁截圖（128 色以內量化；1440 寬兩張超過 70 KiB）。

## 重現

於 repo 根目錄、用有 Streamlit＋playwright＋Chromium＋Pillow 的 venv（沙箱無外網；可用 `unshare -rn` 搭配把 loopback 拉起的包裝以確保零對外網路）：

```
PYTHONDONTWRITEBYTECODE=1 <venv>/bin/python -m tests.ui2_viewport.holdings_operable_shots \
    --python <venv>/bin/python --rows 6,20 \
    --out docs/vnext/newui2_holdings_operable_viewport \
    --json docs/vnext/newui2_holdings_operable_viewport/holdings_operable_measurements.json
# 只量不拍：加 --no-shots；其他列數：--rows 0,6,99（上限 99）
# 對 base checkout 跑同一把尺：--repo <checkout 根>
```

手動起 launcher：`UI2_HOLD_FIXTURE_ROWS=6 streamlit run tests/ui2_viewport/holdings_operable_launcher.py`。

## 未涵蓋

真實 Sheet 欄位、長代碼／長名稱、>20 列（至多 99）、Streamlit 1.56（floor）、CI 的 Python 3.11 皆未量；持股表仍只有表頭（tbody 0 列，持股以文字呈現）的設計是否如此屬 P3-G05-TABLE-1，本檔不判斷。
