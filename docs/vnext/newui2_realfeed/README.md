# newui2_realfeed — 現行產品證據（Real-data Preview 的 viewport 量測）

- 量測腳本：`tests/ui2_viewport/measure_viewport.py --feed real`（產品入口 `app_ui2.py`；Streamlit 1.59.2 與 1.56.0 各一份 JSON）。
- 新鮮度：`meta.source_hash` ＝ `src/ui2/**`＋`app_ui2.py`＋量測腳本的雜湊，由 `tests/test_ui2_real_feed.py::test_dec137_*` 現算比對；
  `meta.git_sha` 是重測時 HEAD 的完整 40 碼（已 commit）。任何上述檔案再變動，證據就判過期，必須重測。
- `meta.external_requests`：量測期間瀏覽器對本機以外的 http／https／ws／wss 連線計數，必須為 0（伺服器端 Python 的對外連線**不在**此計數內）。
- 截圖：1.59.2 那份附 PNG；1.56.0 只有 JSON。

## 展開「各項明細」量測的等待方式（F1 回修後的準確描述）
資料頁量測會點開「各項明細」再量一次。展開有約 0.5 秒的高度動畫，必須等版面停下來才量。

- Streamlit 的**真實捲動容器**是 `[data-testid="stMain"]`（1.59.2、1.56.0 都實測確認）；`document.documentElement.scrollHeight` 恆等於視窗高度（844／900），展開時完全不動。
- 等待方式：取樣 `stMain.scrollHeight`；**總等待不短於 350ms**，且連續 4 次取樣（間隔 120ms）變動 ≤0.5px 才算穩定；
  收合後同樣等待（原固定 250ms 已改為同一套，不縮短）。找不到容器 → 量測直接失敗（不退回取樣 `documentElement`）。
  逾時不吞掉：照量照判並在證據記 `height_stable=false`（現行證據全部為 true）。
- 證據欄位：每筆展開記錄有 `height_stable`／`height_wait_ms`／`height_final`／`height_samples`／`collapse_height_*`；`meta.height_stability` 彙整三個視窗。
- 實測（兩版 Streamlit 相同的最終值）：手機展開後 `stMain` 高度 1486→**2099**、桌機 1301→**1913**；動畫約 0.5 秒收斂，穩定判定耗時 720–960ms；
  展開後 expander 方塊高度 **652.7px**。

### 更正紀錄（有意識的更正，不是漏刪）
- 較早的 commit（`34894f3e`／`bb3b777d`）說明稱「等高度穩定再量」只是「量測前多等、不放寬任何判定」。**該說法不成立**：那一版取樣的是 `documentElement`（空操作），
  實際等待約 240ms，**比原本的固定 350ms 還短**，量到的 expander 高度 651.4px 是動畫尚未收斂的中間值（真實穩定值 652.7px）。
- 本批（`44be369f` 之後的證據）改為取樣真實容器並以負控測試鎖住；上述 expander 高度差 1.3px 即是此更正的可見效果。**沒有任何判定因此翻轉**（19/19 通過、其餘欄位逐值相同）。
