# 每日選股訊號推播（LINE / Telegram）— 設定與行為（現行版）

把**選股網綜合分前 N 名＋技術面**推到手機。選股走與網頁「🎯 開始選股」同一支 `get_ranked_picks`（`scripts/push_daily_signals.py` 經 `src.services.fundamental_screener_service.get_ranked_picks`，`top_n` 取 `max(top_n, 300)`）。管道由 `NOTIFY_CHANNEL` 選：`line`（預設）或 `telegram`（未知值 raise）。

**現況：僅手動觸發（`workflow_dispatch`），無自動排程。** 排程已於 2026-08-23 依客戶裁示停用（由「每日持股續抱／換股推播」整合換入候選，全市場選股清單重複）；`.github/workflows/push_daily_signals.yml` 無 `cron:`，由 `tests/test_push_holdings_daily.py::test_redundant_push_workflows_schedule_disabled` 斷言。**恢復排程須客戶裁示**；本文不得宣稱有自動推播。與 `docs/push_watchlist_signals.md`（觀察池）的差別：本支是全市場排名清單。本支屬 legacy，清理走 BACKLOG `P1R-AI-EXIT-LEGACY-CLEANUP`。

## 1. 訊息格式

每檔 2～3 行，抬頭「📊 台股選股訊號 · {as_of} · 前 N 名」（有 regime 才多帶「· 總經」）：

```
🟢 6944 兆聯實業  綜合分 80.4 📈財報變好
  786元 · 距月線 +4.2% · RSI 55 · KD偏多 · 缺貨：部分證據 2/4
  籌碼 🔥 大戶吸籌 · 大戶45.2%↑
```
（數字僅為格式示意。）

- **行 1**：趨勢燈＋代碼＋名稱＋綜合分＋財報趨勢徽章。🟢多頭排列／🟡未站上均線／⚪資料不足＝客觀 MA 排列事實，**不是買賣建議**。徽章依 `favorable_count ÷ favorable_of`：≥0.75 📈財報變好、≤0.25 📉財報轉弱、其餘 ➡️財報持平，無資料不顯示。中文名取自 TWSE＋TPEX 名稱表，缺者補 `get_stock_name`，仍查無則只顯代碼。
- **行 2**：現價元・距月線％・RSI・KD 方向・缺貨徽章。技術面純用價格算；抓不到價顯示「技術資料不足」，**不腦補**。缺貨徽章依 DEC-154 G1 的 `n_ok` 規則：`n_ok=0` 不印；`n_ok=1～3` 印「缺貨：部分證據 n/4」（tier 弱時不寫「缺貨弱」）或「缺貨強／中（部分證據 n/4）」；勾了缺貨但該檔無列印 `SHORTAGE_NO_ROW_TEXT`。
- **行 3（籌碼）**：「籌碼 {法人流向} · 大戶{比例}%{↑↓}」；兩者皆抓不到不印此行。法人流向＝近 20 日外資＋投信淨買集中度（`analyze_20d_chips_from_df`）；大戶比例＝>400 張大股東持股（週更新；週變化 >0.05 加↑、<-0.05 加↓，平盤不加箭頭），資料取自 `chip_concentration_fetcher.fetch_chip_concentration`（第三方站台 norway.twsthr.info，**非集保官方**）。⚠️ 該第三方站台的資料權利尚未登錄，見 BACKLOG `RIGHTS-TWSTHR-CHIP`（P1）；在其裁示前不得把大戶比例描述為官方資料。
- **🤖 AI 研判（選填、legacy）**：把同一份客觀事實餵 Gemini（`src.services.ai_fetcher.post_gemini`，模型清單 `AI_JUDGMENT_MODELS`），分偏多／偏空／需觀察各附一句理由。prompt 硬性禁止腦補數字／價位／新聞、不下買賣點、結尾附非投資建議（`tests/test_daily_signal_push.py` 斷言）。需 `GEMINI_API_KEY`；未設或 AI 失敗 → 略過、只送清單，不紅燈。

## 2. 管道設定

### 方案 A：LINE（預設，Messaging API）
LINE Notify 已於 2025-03-31 停用（外部事實，NOT VERIFIED），改用 Messaging API。
1. 到 LINE Developers Console 登入 → 建 **Provider** → 建 **Messaging API channel**（官方帳號，免費）→ 在 Messaging API 頁發一組 **Channel access token（long-lived）**。
2. 用手機 LINE 加該官方帳號為好友；取得自己的 userId（Console → Basic settings 底部「Your user ID」，或由 webhook 事件 `source.userId`，形如 `U1234…`）。
3. GitHub repo → Settings → Secrets and variables → Actions 新增 `LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`。`NOTIFY_CHANNEL` 預設 `line`，不必設。

（`docs/push_watchlist_signals.md` 共用這組 LINE 憑證；LINE 單則上限與分批由 `src/data/notify/line_notify.py` 處理。）

### 方案 B：Telegram
1. Telegram 搜 @BotFather → `/newbot` → 取得 bot token。
2. 對新 bot 傳一句話 → 開 `https://api.telegram.org/bot<token>/getUpdates` → 取 `"chat":{"id":數字}`＝chat id。
3. 新增 Secrets `TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`。
4. Actions → Variables 新增 `NOTIFY_CHANNEL`＝`telegram`。

沒設對應管道的 secret 時，手動執行會 fail-loud（exit 1、紅燈），不靜默。

### Secrets／Variables 一覽（只列名稱，不得寫值）
`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`、`GEMINI_API_KEY`（選填）、`FINMIND_TOKEN`（資料抓取）、repo variable `NOTIFY_CHANNEL`。

## 3. 執行

- GitHub → Actions →「每日選股訊號推播（LINE / Telegram）」→ Run workflow；輸入 `top_n`（預設 10）、`factors`（逗號分隔，空＝全部 5 因子：`pe_low`、`eps_high`、`shortage`、`rs_leader`、`trend`）。無 dry-run 輸入。
- 本地：`python scripts/push_daily_signals.py --dry-run --top-n 5`（只印不送、回 0；可加 `--factors eps_high,trend,rs_leader`）。⚠️ dry-run 仍會連外抓價、籌碼與 PE，不是離線。

## 4. 邊界與限制（Fail Loud）

- 季快照未就緒或存活池空 → 推「今日無訊號：{原因}」，**不偽造清單**；`get_ranked_picks` 整體丟例外 → exit 1 且不送；送出例外不吞（`tests/test_push_daily_signals_main.py`）。
- 未濾台灣國定假日：僅手動執行時才有「資料日期未更新」的可能，訊息抬頭的 `as_of` 可辨識。
- 唯讀：只推訊號，不下單。
