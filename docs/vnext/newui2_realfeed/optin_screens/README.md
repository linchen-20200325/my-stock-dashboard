# O-1b opt-in 實際畫面證據（測試專用，非真實行情）

- 對象：PR #1313 head `4dac95821220fc7f9a155f80459fd12992078c64`；`source_hash`（`tests/ui2_viewport/measure_viewport.py::source_hash`）＝`5738cb92bb238ad1d7f3091053ccd1943a633096cbef6fca956e1a0151269911`。
- 產生方式：沿用 `official_market_day_optin_tools/` 的 launcher／mdbrowse（sha256 與該目錄一致），旗標 `UI2_OFFICIAL_MARKET_DAY=1`＋loopback＋Real 軸；上游一律為**假 transport**（零連外，被攔截的非 loopback 請求＝0）。**畫面上的數字是測試數字，不是任何真實行情。**
- 矩陣：4 狀態（ok_pos＝兩端點成功／ohlc_failed＝第二端點失敗／ohlc_mismatch＝同日收盤對帳不符／no_data＝收盤無資料）× 3 視窗（390／1280／1440）× 2 Streamlit（1.59.2／1.56.0）＝24 張；瀏覽器 Chromium 158.0.8127.36（預裝）。
- 每張圖最上方的米色橫幅是事後加註（測試專用／head／hash／版本／視窗／場景），橫幅以下為原始截圖，未修改。
- 檔案完整性：`manifest.json`（sha256）。
- 截圖為「點按一次後的視窗內畫面」；完整數值與行為（呼叫次數、連按、換頁回來）見 `../official_market_day_optin_measurements.json`。
- 不是：真行情驗證、Cloud 驗證、獨立 Work 視覺核可（尚待非作者核畫面）。

## 補件（r26 Work NV 的最小解阻）：整個區塊圖 `block_st*.png`（18 張）
- 同一程式版本（受測程式 `4dac9582`）、同一 launcher 假 transport 場景、同一寬度與雙 Streamlit 版本；場景＝正常／第二端點失敗／同日收盤對帳不符（收盤無資料與正常的既有圖不重拍）。
- 前 24 張是「點按後視窗內畫面」，下緣被視窗截斷；本批在點按後把視窗拉高到整區塊入鏡，裁切範圍＝區塊頂～最末內容底＋72px（連同其下緊鄰的 OneBrain Outlook 起頭），可見來源行、完整範圍說明、區塊結尾。工具：`capture_box_shots.py.txt`。
- 實測事實（FACT，18 組全一致）：區塊容器高度比其最末一行內容少 **16px**（容器 `overflow: visible`，最末一行略超出容器底，仍完整可見，未被裁切；與下一個區塊之間未見重疊）。此為既有排版現象，非本批引入；元素截圖會把這 16px 切掉，故本批改用頁面座標裁切。
- 完整性：`manifest_block.json`（sha256）。仍是測試專用假 transport，非真行情；不是 Cloud 驗證、不是獨立 Work 核可。
