# 觀察池訊號推播 — 設定與行為（現行版）

盯**你自己在追蹤的股票**，有觸發才推播。與 `push_daily_signals`（全市場選股排名）、`push_holdings_daily`（持股續抱／換股）不同。

- 判定：`src/compute/notify/watchlist_triggers.py`（L2 純函式）
- 組字：`src/compute/notify/watchlist_message.py`（L2 純函式）
- 入口：`scripts/push_watchlist_signals.py`
- workflow：`.github/workflows/push_watchlist_signals.yml`（名稱「觀察池訊號推播（LINE / Telegram）」）

**現況：僅手動觸發（`workflow_dispatch`）。** 排程已於 2026-08-23 依客戶裁示停用（與每日持股續抱／換股推播重複）；`tests/test_push_holdings_daily.py::test_redundant_push_workflows_schedule_disabled` 斷言該 yml 無 `cron:`。本文不得宣稱仍有自動排程；復原須加回 cron 並屬客戶授權事項。

## 1. 清單來源與優先序

`--csv-url` > `WATCHLIST_CSV_URL` > `WEEKLY_WATCH_CSV_URL`；執行時 log 會印出「[watchlist] 清單來源：…」。已在跑週報（`push_weekly_report`）時，`WEEKLY_WATCH_CSV_URL`、通知憑證、`FINMIND_TOKEN` 自動沿用，只需補 `APP_BASE_URL`。沿用而不另發第二份清單的理由：兩份清單會漂移。`WATCHLIST_CSV_URL` 只在要讓週報與觀察池盯不同清單時才設。

## 2. 把觀察池發布成 CSV

OAuth token 活在瀏覽器 session，GitHub Actions 拿不到，故本支走「發布為 CSV」的公開唯讀連結（持股私有 Sheet 另走 Service Account，見 `scripts/push_holdings_daily.py`，不屬本支）。

- 觀察池 schema 只有 `name | ticker | updated_at`（`gsheet_portfolio.py` 的 `_STOCK_WATCHLIST_HEADERS`；無張數、無均價），發布只會讓人知道在看哪幾檔，不洩漏部位大小。
- ⚠️ **只發布 `stock_watchlist` 分頁，不得整份試算表發布**：`portfolios` 分頁含張數與均價，整份發布等於公開部位。
- 發布步驟：Google Sheet → 檔案 → 共用 → 發布到網路 → 選 `stock_watchlist` 分頁（不是整份文件）→ 格式選 CSV → 複製連結（結尾 `output=csv`）。Google 介面可能改版，步驟為 NOT VERIFIED。
- 若複製到 `pubhtml` 結尾（網頁版），script 會偵測並報錯，不會靜默送出殘缺清單。

## 3. GitHub Secrets 與變數

| 名稱 | 用途 |
|---|---|
| `APP_BASE_URL` | Streamlit app 網址，深連結用；不設則訊息照送、不附連結（不印壞掉的 URL）。⚠️ 指向哪個 app（舊 App 或 `app_ui2.py`）須自行確認，UI2 是否支援 `?sid=` NOT VERIFIED |
| `WEEKLY_WATCH_CSV_URL`／`WATCHLIST_CSV_URL` | 清單 CSV（見第 1 節） |
| `LINE_CHANNEL_ACCESS_TOKEN`／`LINE_USER_ID` | LINE 通道；申請步驟見 `docs/push_daily_signals.md` |
| `TELEGRAM_BOT_TOKEN`／`TELEGRAM_CHAT_ID` | Telegram 通道 |
| `NOTIFY_CHANNEL`（repo variable） | `line`／`telegram`，預設 `line` |
| `FINMIND_TOKEN` | K 線資料 |

不得把 Secret 值寫入文件、PR 或 log。

## 4. 手動執行

- Actions →「觀察池訊號推播（LINE / Telegram）」→ Run workflow；輸入：`dry_run`（只印不送）、`ma_windows`（預設 `20`）、`health_check`。
- 本地：`WATCHLIST_CSV_URL` 設好後執行 `python scripts/push_watchlist_signals.py --dry-run`（不需通知憑證，且不 import 推播模組）。
- `--dry-run` 在「全部抓不到 K 線」時仍回 exit 1。
- 其他旗標：`--ma-windows`、`--health-check`（沒訊號也送一則狀態）、`--period-label`（預設「本週」）。
- 資料日期標在訊息內；本支不濾台灣國定假日。

## 5. 觸發規則

| 規則 | 說明 |
|---|---|
| 跌破 MA（預設 MA20） | 用「穿越」判定（昨天在線上、今天在線下），不是「位於線下」，否則跌破後盤整的股票會連日每天推送；`evaluate_ma_cross` |
| 技術面轉空 | `compute_tech_bearish`：強訊號（空頭排列／週 MACD 翻負）或 ≥2 條警示 |
| 三維出場 | 技術＋籌碼＋新聞，score ≥ 2（`EXIT_SIGNAL_ACTIONABLE_SCORE`）才推 |

預設沒有觸發就不發（收到＝真的要看）。三維出場在此流程通常只評得到技術面 1 維（籌碼需外資／投信欄、新聞需 Gemini，此流程的 K 線來源不提供，NOT VERIFIED 逐行）；訊息明確標示「只評估了 N/3 維」，不假裝評過三維。

## 6. 訊息四態與 Fail Loud

| 情況 | 訊息與結束碼 |
|---|---|
| 有觸發 | 🔔 逐檔列原因＋深連結＋未評估清單 |
| 沒觸發且帶 `--health-check` | ✅ 「本週（或 `--period-label`）監控 N 檔，目前無觸發」 |
| 全部抓不到 K 線 | 🚨 「觀察池掃描失敗…沒有做任何判斷，這不等於今天沒事」＋exit 1 |
| 觀察池是空的 | ⚠️ 「觀察池是空的…沒有監控任何東西」；exit 0 |

**不變式：「全部失敗」不得被說成「全部安全」。** 未評估的檔（新上市歷史不足、停牌、抓不到）逐檔列在訊息末尾並標「不代表沒事」，不得靜默吞掉。

## 7. 深連結

訊息中每檔附 `{APP_BASE_URL}?sid={代號}`（已帶 query 時改 `&`）；`app.py` 開機閘門讀 `sid`（限數字字串）存入 `st.session_state['_qp_sid']` 接住。不需要 LINE webhook。
