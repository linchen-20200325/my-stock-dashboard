# UI2 320 寬導覽餘裕（UI2-NARROW320-NAV-MARGIN）局部版面草稿（Q23 供本人／GPT 審）

> **草稿，僅供審視。** 不 ship、不開 PR、不合併；**不改門檻、不改量測工具、不動 `src/`／`tests/`、不改文案／字級／結構**。
> 背景：GPT c7574516879 Q8——「320 無橫捲、390 起既有 160px 門檻不動」；DECISIONS.md:7568-7580 原件無 320 寬度例外，故 320 p4_market stale／unavailable 為真紅燈，退局部版面 Gate（本草稿）。
> 量測環境：UI2 @ 3ac0c8e1（main 4efc44fd 之後）、FAKE 夾具 launcher、Chromium（Playwright）、Streamlit 1.59.2、視窗 W×844；導覽餘裕＝791（＝844−53）−「今日主要風險之後第一個後續區塊頂緣」，與 `p2_nav_margin_160` 同公式。

## 1. 現況根因（base）
| 視窗 | stale | unavailable | loaded |
|---|---|---|---|
| 390 | 181.5 | 162.4 | 205.5 |
| 320 | **134.4** | **96.0** | 181.5 |

要 ≥160：第一後續區塊頂緣須 ≤631px；320 stale 少 25.7px、unavailable 少 64.0px。320 比 390 多出的高度（unavailable 66.4px）：今日結論文字 3→4 行（+23.2）、「是否需要行動」chip 換行獨占一列（+24）、今日主要風險 detail 1→2 行（+19.2）。

## 2. 候選（皆純 CSS、放在 `@media (max-width:359px)`；css.py:159 已有同斷點先例；<360 才生效，360–389 與 390 不受影響）
**候選 A（最小；`candA.css`）** 只動間距：
| 選擇器 | 原 | A |
|---|---|---|
| `.ui2-qa` | padding 4/12/8/12、margin 8 0 | padding 2/8/4/8、margin 4 0 |
| `.ui2-qrow` | padding 5 0 | padding 3 0 |
| `.ui2-risk` | padding 6/12/8/12、margin 8 0 | padding 4/8/5/8、margin 4 0 |
| `.ui2-primary-slot`、`.ui2-m-l1` | margin 8 0 | margin 4 0 |
| `.ui2-pagetitle` | margin 4 0 8 0 | margin 0 0 4 0 |

**候選 B（`candB.css`）** ＝ A ＋ `.ui2-qrow--concl .ui2-concl__text{line-height:1.3}`（原 1.45）＋ `.ui2-qrow .ui2-chip{margin-top:2px}`。餘裕更大但動了結論行高（讀感變化）；建議僅在 A 被覺得太擠時才用。

## 3. 前後數值（導覽餘裕 px；p4_market）
| 視窗／場景 | base | A | B |
|---|---|---|---|
| 320 stale | 134.4 | **193.4** | **201.9** |
| 320 unavailable | 96.0 | **174.2** | **182.7** |
| 320 loaded | 181.5 | 240.5 | 244.2 |
| 390 stale／unavailable／loaded | 181.5／162.4／205.5 | **逐位不變** | **逐位不變** |

## 4. 對其他頁的影響（風險①）
五頁×{loaded, stale}×{320, 390}（`probe_pages.py`，共 20 張／候選）：
- **390：兩候選對全部五頁截圖 sha256 逐位相同**（`probe.json` 的 `png_sha`）。
- **320：橫捲全 0**；五頁皆受影響（垂直變緊，文件高度 loaded：market 1869→1806(A)／1802(B)；target 1248→1210／1214；hold 1434→1350／1351；me 1754→1716／1716；data 1486→1448／1448）。
- 觀察（美觀，非功能）：A／B 把 `.ui2-qa`／`.ui2-risk` 左右內距 12→8，而 `.ui2-delta`／`.ui2-primary-slot` 等卡片仍 12 → 320 下不同卡片內文左緣差約 4px（例：hold 頁「組合狀態」vs「今日變化」）。若介意，可把其餘卡片左右內距於同斷點一併收到 8（另批，需同樣審圖）。
- hold 頁 A 之下「今日需處理」chip 與標籤可同列（寬度夠）；僅排版差異，文字不變。

## 5. 不改的東西（防誤讀）
文案、字級、DOM 結構、導覽、門檻（≥160）、量測工具、`THRESHOLDS`、任何 Gate／HOLD。**不**合併「是否需要行動／下一步」兩個相同 chip、**不**縮短結論句（動文案／資訊＝Copy Gate）。

## 6. 若採用，後續清單（單調加嚴，另批）
1. 在 `src/ui2/shell/css.py` 既有窄斷點家族內落實（約 8 行）；`source_hash` 變 → 重量 DEC-137 4 份（`measure_viewport`，1.59.2／1.56.0；realfeed＋fixture-driven）＋ official_market_day opt-in 證據 2 份（原工具、同 git_sha）＋ narrow320 兩份（`narrow320_shots`）；並 grep 全倉 `source_hash` 消費者（real_states／narrow320／vf_coverage／disclosure_repeat／data_sheet_q9 等）。
2. 另批把 `p2_nav_margin_160` 納入 narrow320 的判定（`JUDGED_CHECK_IDS`），單調加嚴。
3. 320 逐頁截圖複審（本草稿 `shots/` 已含 base／A／B 對照）。
4. QA 非作者（O1／D1）；若動到文案才另走 Copy Gate。

## 7. 檔案
- `shots/`：p4_market stale／unavailable 320 base／A／B；p4_market unavailable 390 base（A／B 逐位相同）；target／hold／me／data（loaded）320 base／A／B。
- `probe.json`：各候選的市場餘裕與五頁 `png_sha`／橫捲／文件高度。
- `candA.css`、`candB.css`：候選覆寫（草稿用 `!important` 以壓過 st.markdown 內嵌樣式；落實時應改寫於 css.py 同規則內，不用 `!important`）。
- `probe.py`、`probe_pages.py`：scratch 探針（不在 repo 既有工具鏈內；僅供重現）。
