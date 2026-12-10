"""src/compute/macro/intraday_bar.py — 盤中「進行中」日 K 棒排除（台股；L2 純函式，零 I/O、不取系統時間以外的任何外部狀態）。

DH-INTRADAY-BAR-VIX-BIAS-MA5（BACKLOG；與 DEC-066 Fail-Stop 同根的 PIT 缺陷，既有語意之修正，**不是新語意**）：
Yahoo 日線在台股盤中（含收盤前）會為「今天」開一根尚未收盤的棒。BIAS240／MA5／MA60／MA120 若把它當收盤算入，
「指數跌破 MA5」（Risk Cap 硬否決紅線三）等輸入會被盤中暫時價翻轉，且 `as_of`＝今日讓新鮮度判 FRESH、看不出是暫值。

與 `macro_cache_reader.drop_in_progress_bar`（領先市場、美股收盤 UTC 21 時）**同型姊妹**，不是同一支：
美股版用 UTC 小時與 `now_utc.date()` 比對；台股收盤 13:30（半點）且 K 棒日期是**台北日期**
（UTC 16:00–24:00 台北已是次日）⇒ 套美股版會在台股收盤後把**已收盤**的當日棒也丟掉。
收盤時點與判定**重用既有** `TW_CASH_CLOSE_HHMM`／`session_has_closed`（`macro_forward_test`），不新增常數、門檻或字樣。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd

from src.compute.macro.macro_forward_test import session_has_closed

_TW = timezone(timedelta(hours=8))


def drop_in_progress_tw_bar(df, now_utc=None):
    """丟掉「台北今天且 13:30 尚未收盤」的最後一根日 K 棒；其餘一律原物返回（同一個物件）。

    - `df` 為 None／空／index 不是日期／最後一棒非「今天」→ 原物返回（⛔ 猜測、⛔ 補棒）。
    - 收盤後（≥13:30 台北）當日棒保留；週末／休市日沒有「進行中」的棒（最後一棒日期早於台北今天 → 保留）。
    - `now_utc` 必須是帶時區的 datetime（預設取現在）；naive → ValueError（時區不明＝猜）。
    - 丟棄時只印日期（不印價格）。
    """
    if df is None or len(df) < 1:
        return df
    now = now_utc if now_utc is not None else datetime.now(timezone.utc)
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise ValueError(f"now_utc 必須是帶時區的 datetime：{now!r}")
    try:
        ts = pd.Timestamp(df.index[-1])
        if pd.isna(ts):
            return df
        bar_date = (ts.tz_convert(_TW) if ts.tzinfo is not None else ts).date()
    except Exception:  # noqa: BLE001 — index 不是日期：不猜，原物返回
        return df
    if session_has_closed(bar_date, now):
        return df
    print(f"[intraday] 丟棄台北 {bar_date} 進行中日 K 棒（13:30 尚未收盤；BIAS／MA 以上一完整交易日為準）")
    return df.iloc[:-1]
