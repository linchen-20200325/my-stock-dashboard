# newui2_batch3b_fixture — 夾具驅動的版面回歸量測（fixture-driven, not product evidence）

**這不是產品證據。** 它用測試夾具 launcher（`tests/fixtures/ui2_fake_launcher.py`）驅動「與歷史 `newui2_batch3b` 同一組 120 個狀態」
（5 頁 × 6 場景 × 3 視窗，含查一檔模式、手機壓力態、👤 帳戶三態），在兩個 Streamlit 版本（1.59.x／1.56.0）重量，
用來證明 FAKE 版面判定器的門檻**沒有被降低、同一組狀態仍全數通過**。產品入口 `app_ui2.py` 只有 Real-data Preview，不載入夾具。

- 重現：`python -m tests.ui2_viewport.measure_viewport --feed fake --shots none --out docs/vnext/newui2_batch3b_fixture --json-name <檔名>`
  （1.56 加 `--python <1.56 的 python>`）。
- 檔名與 `meta` 都標示：`meta.evidence_kind == "fixture-driven, not product evidence"`、`meta.feed == "fake"`。
- 歷史原檔（FAKE 時代、不可重生）見 `docs/vnext/newui2_batch3b/`，保持原樣不動。
- 與歷史原檔的數值差異來源：開發面少了一個「資料來源」控制（頁尾 `last_content_bottom` 增加約 68px）；其餘判定、門檻、通過數相同。
- 夾具軸沒有「各項明細」展開量測（FAKE 資料頁沒有該 expander），所以 F1 的高度穩定化修正**不影響**本目錄的任何量測值；重產只是因為 `source_hash` 涵蓋量測腳本（新舊兩批的 120 筆結果逐值相同）。
