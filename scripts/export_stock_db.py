#!/usr/bin/env python3
"""export_stock_db.py — 把 my-stock 的重點分析資料落地成 SQLite stock.db。

供下游 2026_strategy_0719 多智能體系統讀取。「各源專案各自 export」架構(SSOT):
抓取 / 評分 / 財報邏輯留在本專案,export 只**呼叫既有函式或讀既有 parquet,不重算**。

資料分兩層(對照盤點):
* 🟢 離線層（讀 `data_cache/` parquet/json,**免 API key、免網路**）
    - `stock_fundamentals`  全市場季財報（load_fundamentals_snapshot）
    - `market_index`        加權指數日K（twii_ohlcv.parquet）
    - `institutional_flow`  外資買賣超（finmind_inst.parquet,單位 億元；批 Z40 口徑標註：
                            2017-12-18 前含外資自營商(FinMind 來源端)、2017-12-18 起至 Z40 上線日
                            存 Foreign_Investor＋Foreign_Dealer_Self(含)、Z40 上線日起只取
                            Foreign_Investor(不含外資自營商)；歷史不重抓,見 write_institutional_flow）
    - `margin`              融資餘額（finmind_margin.parquet,**單位 元**；
                            B3 v19.179 加 §3.2 sanity gate：全列須 ∈[500,10000]億,
                            否則整表略過 + 警告,不把混口徑序列外送下游）
    - `money_supply`        M1B/M2 月供給（finmind_m1m2.parquet,億元 level + gap 點差）
                            DL-f1-r1:parquet 的 m1b/m2 是 CBC EF15M01 日平均餘額,**單位百萬元**;
                            本檔寫入前 ÷100 → **億元**(先前無此換算,宣告與實值差 100 倍),
                            §3.2 gate 另加億元量級帶,攔「漏換算／重複換算」。
                            m1b／m2 以億元 REAL 寫出（2026-09-28 起）；先前的 INTEGER 內容是被誤當餘額的月變動額，已由守門擋下不外送。
    - `macro_tw_pmi`        台灣 PMI 最後良值（macro_last_good/tw_pmi.json,**單位 指數**；
                            2026-08-27 加月頻新鮮度 gate：as_of 落後 ≥1 個發布期
                            → 整表略過 + 警告,不把過期良值當當期外送下游）
* 🔴 live 層（需 `FINMIND_TOKEN`；**缺 token → Fail-Loud 略過該表 + 警告,不造假**）
    - `stock_technical`     個股 close/RSI/布林軌/均線(MA20,60)/KD/逐檔籌碼(外資,投信,三大法人 張)
                            （下游 2026 個股盯盤卡的主要輸入;全部重用 SSOT 指標函式
                            compute_rsi / calc_bollinger / calc_kd / calc_ma_series +
                            get_combined_data 既有欄,不重算。STOCK_IDS 指定個股清單）
    - `monthly_revenue`     全市場月營收（fetch_batch_monthly_revenue,單位 元）
    - `macro_tw_signal`     景氣對策信號燈號（fetch_ndc_signal_history）
    - `futures_oi`          台指期外資留倉淨口數（finmind_fut_oi,
                            **單位 TX 當量口**＝大台淨口 ＋ 0.25×小台淨口;+多/-空。
                            2026-08-27 正名:原標「口」與上游口徑不符,見下方單位鐵則）
    - `futures_night`       台指期日盤+夜盤收盤 → 夜盤漲跌（finmind_fut_night;盤前隔日開盤領先）
* 🩺 健康表（每次 export 依上述各表成敗自動產生,不需外部抓取）
    - `source_health`       各表 status（ok/absent）+ n_rows + as_of（下游 2026 顯示維度降級/缺料,
                            不再默默消失）。**as_of = 該表自己的資料日期**（MAX(date)），
                            取不到留空;2026-08-27 前是每列都戳匯出日 → 等於宣稱過期資料是今天的。

（`stock_health`（財報評級）為下一增量,需財報體檢管線,另接。v19.174 去識別化:原帶稱謂。）

⛔ 資料權利止血（Q21(a′)，2026-12-10）：`main()` 套用 `EXCLUDED_RIGHTS`——名單內的表**不抓、不寫、DROP 殘表**，
`source_health` 記 `excluded_rights`（≠ 已核准）；離線層非預期缺表 → 非 0 退出（停發、data 分支保留上一版）。
權利經核可後逐表自 `EXCLUDED_RIGHTS` 移除；回滾＝清空該常數。`export_all(excluded=None)` 維持舊行為。

用法:
    STOCK_DB=/volume1/data/stock.db python scripts/export_stock_db.py
    （不設 STOCK_DB → 寫本專案根目錄 stock.db）

單位鐵則(對照 CLAUDE.md §4.1):財報欄=千元、eps=元、外資/M1B2=億元、月營收=元、
**融資餘額=元**(B3 v19.179 補標;原本是本清單裡唯一沒標單位的一項)、PMI=指數、
**台指期外資留倉=TX 當量口**(2026-08-27 正名)。
⚠️ TX 當量口:上游 `leading_indicators.finmind_fut_oi` 的口徑是
「外資大台淨口 ＋ 0.25 × 外資小台淨口」(MTX 契約乘數 50 元/點 ÷ TX 200 元/點
= 0.25,SSOT `leading_indicators._MTX_TO_TX_FACTOR`),**不是原始口數加總**。
本檔原本標成裸「口」——量綱標錯會讓下游拿它去跟任何「原始口數」相比或相除時
差到 4 倍(§4.1 量綱陷阱)。要與它相除的分母必須先換成同一當量。
Fail-Loud:離線層任一表讀不到 → raise;live 層缺 token / 抓不到 → 略過該表 + 警告(不寫假值)。
離線層 `margin` 另有 §3.2 sanity gate:讀得到但值不可信 → **略過該表**(非 raise),
讓下游「少一張表」而不是「拿到錯的表」;`macro_tw_pmi` 同精神另有 §2.4 新鮮度 gate
(讀得到但已過期 → 略過該表);其餘離線表照舊 raise。
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

# 專案根（scripts/ 的上一層）；讓 `python scripts/export_stock_db.py` 找得到 src、data_cache。
_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)
_DATA_CACHE = _ROOT / "data_cache"

# TW 時區（UTC+8）——「今天是哪一天」用（對照 CLAUDE.md §4.5：TW 時間一律 std datetime）。
# ⚠️ 2026-08-27 起**不再**用於 source_health 的 as_of：as_of 是資料歸屬日，不是匯出日。
_TW_TZ = timezone(timedelta(hours=8))


def _now_tw_date() -> str:
    """今天（TW）的 ISO 日期。

    ⚠️ 2026-08-27 起 production 路徑**不再呼叫**它 —— 它唯一的舊用途是給
    `source_health.as_of` 蓋匯出日戳記，那正是被修掉的錯誤敘述。保留是因為
    `tests/test_source_health_as_of.py` 需要一個「今天」當**反例基準**
    （斷言 as_of 不得等於它）。新增 as_of / 日期欄位前請先讀 `_table_as_of`。
    """
    return datetime.now(_TW_TZ).date().isoformat()


def _taipei_today() -> "datetime.date":
    """台北今日（L0 `taipei_tz`；台灣無 DST）。供月頻新鮮度基準日注入，⛔ 不用 runner（UTC）的 `date.today()`。"""
    from shared.twii_ohlc_contract import taipei_tz
    return datetime.now(taipei_tz()).date()


def _log(msg: str) -> None:
    # A-6（G1 預審 SHOULD-1）：export_db 的日誌在公開 Actions 上可見；上游 d.get('error') 等可能帶 URL query 金鑰 ⇒ 出口一律先 scrub。
    print(scrub_secrets(str(msg)), file=sys.stderr, flush=True)


# ── 🟢 離線層（讀 parquet/json，免 key） ─────────────────────────────────────
_FUND_COLS = [
    "stock_id", "roc_year", "season", "revenue", "gross_profit", "op_income",
    "net_income", "eps", "total_assets", "total_liab", "current_assets",
    "total_equity", "market",
]


def write_fundamentals(conn: sqlite3.Connection) -> int:
    """全市場最新季財報 → stock_fundamentals（呼叫既有 loader,不重算）。"""
    from src.data.stock.fundamentals_snapshot_loader import load_fundamentals_snapshot

    cur, _prev, _meta = load_fundamentals_snapshot()
    if cur is None or cur.empty:
        raise RuntimeError("財報快照為空（load_fundamentals_snapshot）→ 拒絕寫空表")
    df = cur[[c for c in _FUND_COLS if c in cur.columns]].copy()
    # Q39(PQ-C4-2):損益欄(revenue/gross_profit/op_income/net_income/eps)為「年初至今累計」,
    # 新增 income_basis 欄(附加在最後一欄,既有欄位序與值不動);ytd_cumulative＝來源標記自洽,非逐列獨立證明。
    from shared.income_basis import ytd_basis
    df["income_basis"] = ytd_basis(cur).reindex(df.index).to_numpy()
    df.to_sql("stock_fundamentals", conn, if_exists="replace", index=False)
    return len(df)


def _read_cache_parquet(name: str, cols: list[str]) -> pd.DataFrame:
    path = _DATA_CACHE / f"{name}.parquet"
    if not path.exists():
        raise RuntimeError(f"離線快取不存在:{path}（請先在 my-stock 跑 update_macro_history）")
    df = pd.read_parquet(path)
    keep = [c for c in cols if c in df.columns]
    return df[keep].copy()


def write_market_index(conn: sqlite3.Connection) -> int:
    df = _read_cache_parquet("twii_ohlcv", ["date", "open", "high", "low", "close", "volume"])
    df.to_sql("market_index", conn, if_exists="replace", index=False)
    return len(df)


def write_institutional_flow(conn: sqlite3.Connection) -> int:
    # foreign_buy 單位 億元（net）；投信/自營未落地,故僅外資。
    # 批 Z40（客戶 Q-z24＝A'）口徑標註：parquet 既有列口徑隨寫入時點而異（見
    #   scripts/update_macro_history.py::fetch_finmind_inst docstring）—— 2017-12-18 前 FinMind
    #   Foreign_Investor 本身含外資自營商；2017-12-18 起至 Z40 上線日存 FI＋FDS 加總（含外資自營商）；
    #   Z40 上線日起只取 Foreign_Investor（不含）。歷史不重抓；外資自營商 2024 年起實測約 0。
    #   本表不帶 source 欄（schema 不變）；需分辨口徑時讀 parquet 的列級 source。
    df = _read_cache_parquet("finmind_inst", ["date", "foreign_buy"])
    df.to_sql("institutional_flow", conn, if_exists="replace", index=False)
    return len(df)


def _margin_sanity_gate(df: pd.DataFrame) -> tuple[bool, str]:
    """`margin` 表放行判定（純函式,無 I/O,便於單測）→ (可否寫入, 診斷訊息)。

    B3 v19.179。`data_cache/finmind_margin.parquet` 的 `margin_balance` 契約
    單位是 **元**；但 cron fetcher 舊版把 FinMind 長格式的 `MarginPurchaseVolume`
    (**張**,量級 ~1e7) 與 `MarginPurchaseMoney`(元,~1e11) 混在同一欄
    (2026-08 實測 4,929 列中約 40% 元 / 36% 張 / 25% 不明)。這條序列會被本檔
    force-push 到 `data` 分支給下游 2026_strategy_0719 讀 → 下游拿到「有時差
    4 個數量級」的融資餘額,比沒有更危險(§1)。

    門檻**重用既有 SSOT**(`shared/margin_schema` → `shared/signal_thresholds`
    的 MARGIN_BALANCE_SANITY_MIN/MAX_YI = 500~10,000 億),不另造一套。
    採「全列皆須通過」:混口徑是系統性污染,不是零星離群值,只丟壞列 = 靜默造假。
    """
    from shared.margin_schema import (
        MARGIN_BALANCE_SANITY_MAX_YI,
        MARGIN_BALANCE_SANITY_MIN_YI,
        TWD_PER_YI,
        margin_twd_sanity_mask,
    )

    if df is None or df.empty:
        return False, "序列為空"
    if "margin_balance" not in df.columns:
        return False, f"缺 margin_balance 欄（欄位={list(df.columns)}）"
    ok = margin_twd_sanity_mask(df["margin_balance"])
    n_bad = int((~ok).sum())
    if n_bad == 0:
        return True, f"{len(df)} 列全數通過 §3.2 區間"
    bad = df.loc[~ok.to_numpy()]
    _yi = pd.to_numeric(bad["margin_balance"], errors="coerce") / TWD_PER_YI
    # 用 .head() 不用 [:5]：整數 index 上的 slice 語意在 pandas 版本間不穩定
    _dates = list(bad["date"].astype(str).head(5)) if "date" in bad.columns else []
    return False, (
        f"{n_bad}/{len(df)} 列換算後超出 §3.2 合理區間 "
        f"[{MARGIN_BALANCE_SANITY_MIN_YI:.0f}, {MARGIN_BALANCE_SANITY_MAX_YI:.0f}] 億"
        f"（樣本日期={_dates}, 樣本值(億)={[round(float(v), 4) for v in _yi.head(5)]}）"
        "→ 疑似「元 / 張」混口徑,不外送下游"
    )


def write_margin(conn: sqlite3.Connection) -> int:
    """融資餘額 → margin（單位:**元**）。

    §3.2 sanity 不過 → **略過整表**（+ DROP 舊表）並回 -1,
    由 `source_health` 記 absent 讓下游看得見「這一維缺料」。
    照本檔既有慣例:略過該表 + 明確警告,不靜默寫入、不寫 NaN、不自行換算補救。
    """
    df = _read_cache_parquet("finmind_margin", ["date", "margin_balance"])
    ok, msg = _margin_sanity_gate(df)
    if not ok:
        _log(f"⚠️ 略過 margin：{msg}")
        # 舊表若還在（本機 / NAS 長存 db）一併移除,避免下游讀到上次的殘留值
        # 而 source_health 卻標 absent（GitHub Actions 每次 checkout 全新,無此情境）。
        conn.execute("DROP TABLE IF EXISTS margin")
        return -1
    _log(f"   margin sanity：{msg}")
    df.to_sql("margin", conn, if_exists="replace", index=False)
    return len(df)


def _money_supply_sanity_gate(df: pd.DataFrame) -> tuple[bool, str]:
    """貨幣供給 §3.2 sanity（外送下游前的守門）。回 (ok, 說明)。

    完全比照 `_margin_sanity_gate`：**整表**判定，不做逐列剔除 ——
    逐列剔除會產出一張「看起來有效但其實是另一個量」的表，比整表缺席更危險。

    四條檢查，前兩條是**定義**不是可調參數：
      ① `m1b > 0` 且 `m2 > 0` —— 貨幣供給額是存量（某時點餘額），不可能為負
      ② `m2 >= m1b`           —— M2 依定義涵蓋 M1B
      ③ `|gap| <= 30` pp      —— 真實量綱 ±10；攔「量綱壞掉」非「數值偏高」
      ④ m1b／m2 ∈ [1e4, 5e6] **億元**（DL-f1-r1）—— 攔「單位換算錯」：百萬元漏 ÷100、
         或重複 ÷100（帶寬推導見 `shared.signal_thresholds.MONEY_SUPPLY_LEVEL_SANITY_*_YI`）。
         ⚠️ 本 gate 吃的是**已換成億元**的表（`write_money_supply` 先換算再判定）。

    2026-08-19 實測（n=239）：**201 列（84.1%）任一不過**（① 86 列、② 63 列、
    ③ 188 列）。且通過的 38 列也不可信 —— 2006-12 的 m1b=325,888 與
    2007-04 的 22,383 相差 15 倍，那是**月變動額**不是餘額，只是剛好落在
    合理區間。根因在 `scripts/update_macro_history.fetch_finmind_m1m2` 的
    CBC PXWeb 解析把「流量」當「存量」（DL-f1-r1 改取 EF15M01 日平均餘額）。
    """
    from shared.signal_thresholds import (
        M1B_M2_GAP_SANITY_ABS_MAX_PP,
        MONEY_SUPPLY_LEVEL_MIN,
        MONEY_SUPPLY_LEVEL_SANITY_MAX_YI,
        MONEY_SUPPLY_LEVEL_SANITY_MIN_YI,
    )
    if df.empty:
        return False, "空表"
    _lv = (df["m1b"] <= MONEY_SUPPLY_LEVEL_MIN) | (df["m2"] <= MONEY_SUPPLY_LEVEL_MIN)
    _ord = df["m2"] < df["m1b"]
    _gap = df["m1b_m2_gap"].abs() > M1B_M2_GAP_SANITY_ABS_MAX_PP
    _mag = pd.Series(False, index=df.index)
    for _c in ("m1b", "m2"):
        _mag |= ~df[_c].between(MONEY_SUPPLY_LEVEL_SANITY_MIN_YI, MONEY_SUPPLY_LEVEL_SANITY_MAX_YI)
    bad = _lv | _ord | _gap | _mag
    if not bad.any():
        return True, f"{len(df)} 列全數通過"
    _s = df.loc[bad, ["date", "m1b", "m2", "m1b_m2_gap"]].head(3)
    return False, (
        f"{int(bad.sum())}/{len(df)} 列不合格"
        f"（餘額 ≤ {MONEY_SUPPLY_LEVEL_MIN:.0f}：{int(_lv.sum())} 列、"
        f"m2 < m1b：{int(_ord.sum())} 列、"
        f"|gap| > {M1B_M2_GAP_SANITY_ABS_MAX_PP:.0f}pp：{int(_gap.sum())} 列、"
        f"億元量級帶外 [{MONEY_SUPPLY_LEVEL_SANITY_MIN_YI:.0e}, "
        f"{MONEY_SUPPLY_LEVEL_SANITY_MAX_YI:.0e}]：{int(_mag.sum())} 列）"
        f"；樣本={_s.to_dict('records')}"
        " → 疑似抓到「月變動額」而非「餘額」、或單位換算錯,不外送下游"
    )


def write_money_supply(conn: sqlite3.Connection) -> int:
    """M1B/M2 月供給 → money_supply。

    §3.2 sanity 不過 → **略過整表**（+ DROP 舊表）並回 -1，
    照本檔既有慣例（同 `write_margin`）：讓下游「少一張表」而不是「拿到錯的表」。

    ⚠️ 2026-08-19 加此 gate 前，本函式是**無條件外送** —— 而同一個檔案裡的
    `write_margin` 早有 gate。兩套標準。實測當時的 parquet 有 36% 的列
    貨幣供給額為負，每日經 `data` 分支送到下游 repo。

    單位（§4.1，DL-f1-r1）：parquet 的 m1b／m2 契約單位是**新台幣百萬元**
    （`shared.signal_thresholds.MONEY_SUPPLY_CACHE_UNIT_LABEL`，寫入端逐次比對 CBC
    `meta.units`）；本表對下游承諾的是**億元**（檔頭單位鐵則）→ 此處換算一次：
    × `MONEY_SUPPLY_TWD_PER_CACHE_UNIT`（1e6）÷ `TWD_PER_YI`（1e8）= ÷100。
    gap 是百分點，不換算。換算後才過 gate（gate 的量級帶以億元訂界）。
    """
    from shared.margin_schema import TWD_PER_YI
    from shared.signal_thresholds import MONEY_SUPPLY_TWD_PER_CACHE_UNIT

    df = _read_cache_parquet("finmind_m1m2", ["date", "m1b", "m2", "m1b_m2_gap"])
    for _c in ("m1b", "m2"):
        if _c in df.columns:
            df[_c] = df[_c] * MONEY_SUPPLY_TWD_PER_CACHE_UNIT / TWD_PER_YI
    ok, msg = _money_supply_sanity_gate(df)
    if not ok:
        _log(f"⚠️ 略過 money_supply：{msg}")
        conn.execute("DROP TABLE IF EXISTS money_supply")
        return -1
    _log(f"   money_supply sanity：{msg}")
    df.to_sql("money_supply", conn, if_exists="replace", index=False)
    return len(df)


# 台灣 PMI 在 `shared/staleness.MACRO_PUBLICATION_LAG_DAYS` 的登錄鍵。
# ⚠️ 名稱 `ism_pmi` 是歷史遺留（session key 沿用），該筆註解已明寫「台灣 PMI(CIER)：
# 月後第 1 營業日」—— 值是對的、名字是舊的。**不在此另立第二個發布延遲常數**（§3.3）。
_TW_PMI_STALENESS_KEY = "ism_pmi"


def _tw_pmi_freshness_gate(d: dict, *, today=None) -> tuple[bool, str]:
    """`macro_tw_pmi` 表放行判定（純函式,無 I/O,便於單測）→ (可否寫入, 診斷訊息)。

    2026-08-27。`data_cache/macro_last_good/tw_pmi.json` 是 **durable「上次已知良值」**
    快照(v19.118),抓取全敗時它就是唯一還在的值。原本 `write_macro_tw_pmi`
    **無條件**把它寫進 stock.db 外送下游 —— 而 `data_cache/metadata.json` 的
    `datasets.tw_pmi` 實測是 `{last_updated: null, row_count: 0,
    last_error: "抓取結果為空"}`,即時抓取從未成功、durable 從沒被覆寫過。
    結果:一筆 2026-06 的手動 seed(`series_id="cier-seed-2026-06"`)被當成**當期**
    PMI 每天推播出去。這正是 §1 說的「錯的數字比沒有數字更危險」。

    【為什麼不用「距今幾天」】PMI 是**月頻**。日頻門檻套月頻,在剛跨月時會亮假紅、
    在月中又放過真的漏期(理由完整寫在 `shared/staleness.py` G2 區塊)。故判準一律走
    既有 SSOT `monthly_release_status()`:「as_of 距**預期最新資料月**幾個發布期」,
    發布延遲取 `MACRO_PUBLICATION_LAG_DAYS[_TW_PMI_STALENESS_KEY]`,
    **本檔不自造門檻**(§3.3 反捏造)。

    - `periods_behind >= 1` → 真的漏掉整期 → **不放行**
    - `periods_behind <= 0` → 當期(`overdue_days > 0` 只代表上游遲到,仍在緩衝內 → 放行)
    - 判不出來(缺 date / 無法解析) → **不放行**(§1:不確定 ≠ 新鮮)
    """
    from shared.staleness import monthly_release_status

    if not isinstance(d, dict):
        return False, f"良值檔格式非 dict（type={type(d).__name__}）"
    _as_of = d.get("date")
    _val = d.get("value")
    if _val is None:
        return False, "良值檔 value 為空 → 無值可外送（不寫空表）"
    if not _as_of:
        return False, "良值檔缺 date 欄 → 無法判定新鮮度（§1：不確定 ≠ 新鮮）"
    _behind, _overdue = monthly_release_status(
        _as_of, indicator=_TW_PMI_STALENESS_KEY, today=today)
    if _behind is None:
        return False, f"as_of={_as_of} 無法解析為資料月 → 無法判定新鮮度（§1）"
    if _behind >= 1:
        return False, (
            f"as_of={_as_of} 已落後 {_behind} 個發布期"
            f"（月頻判準 shared.staleness.monthly_release_status；"
            f"發布延遲 lag={_TW_PMI_STALENESS_KEY}）"
            " → 過期良值不外送下游"
        )
    _late = f"（上游遲到 {_overdue} 天,仍在緩衝內）" if _overdue else ""
    return True, f"as_of={_as_of} 為當期{_late}"


def write_macro_tw_pmi(conn: sqlite3.Connection) -> int:
    """台灣 PMI 最後良值 → macro_tw_pmi（過期 → **略過整表** + DROP 舊表,回 -1）。

    照本檔既有慣例（同 `write_margin` / `write_money_supply`）：讓下游
    「少一張表」而不是「拿到過期卻標成當期的表」。

    **為什麼是「不匯出」而不是「匯出 + is_stale 旗標」**：下游
    `2026_strategy_0719/multi_agent_system/macro_db.py::read_tw_macro` 是
    `SELECT ... ORDER BY date DESC LIMIT 1` 直接取值,**沒有任何旗標欄的消費端**
    （全 repo 0 處 `source_health` reader）→ 多加一欄等於旗標寫了沒人看,
    過期值照樣被當當期播出去 = 沒修。而該函式對「表不存在」**已有正確處理**：
    `pmi=None` → 顯示「資料不足」,其 docstring 明寫「不捏造」。
    """
    import json

    path = _DATA_CACHE / "macro_last_good" / "tw_pmi.json"
    if not path.exists():
        raise RuntimeError(f"台灣 PMI 良值檔不存在:{path}")
    d = json.loads(path.read_text(encoding="utf-8"))
    # 基準日＝台北今日：本 cron 為 UTC 21:00（台北 05:00），runner 的 date.today() 比台北少 1 天，
    # 不注入會在發布期邊界日把「已落後 1 期」誤判成當期而外送過期良值。
    ok, msg = _tw_pmi_freshness_gate(d, today=_taipei_today())
    if not ok:
        _log(f"⚠️ 略過 macro_tw_pmi：{msg}")
        conn.execute("DROP TABLE IF EXISTS macro_tw_pmi")
        return -1
    _log(f"   macro_tw_pmi 新鮮度：{msg}")
    df = pd.DataFrame([{
        "date": d.get("date"), "pmi": d.get("value"),
        "label": d.get("label"), "source": d.get("source"),
    }])
    df.to_sql("macro_tw_pmi", conn, if_exists="replace", index=False)
    return len(df)


# ── 🔴 live 層（需 FINMIND_TOKEN；pure transform 抽出以利單測） ────────────────
def _revenue_rows(df: pd.DataFrame) -> pd.DataFrame:
    """全市場月營收 DataFrame → 落地欄位（純轉換,無 I/O,便於單測）。"""
    cols = [c for c in ["stock_id", "date", "revenue"] if c in df.columns]
    if not {"stock_id", "date", "revenue"}.issubset(df.columns):
        raise RuntimeError(f"月營收欄位不齊:{list(df.columns)}")
    out = df[cols].copy()
    out = out[out["revenue"].notna()]     # 缺值顯式剔除,不填 0（§1 Fail-Loud）
    return out


def _fut_oi_rows(oi: dict) -> pd.DataFrame:
    """finmind_fut_oi dict {YYYYMMDD: 淨口} → DataFrame(date, foreign_net_oi_lots)（純轉換）。

    ⚠️ `foreign_net_oi_lots` 的單位是 **TX 當量口**（大台淨口 ＋ 0.25×小台淨口，
    見 `leading_indicators._MTX_TO_TX_FACTOR`），欄名沿用歷史名稱不改（下游相容），
    單位以本 docstring 與檔頭單位鐵則為準。2026-08-27 正名，原標「口」。
    """
    rows = [
        {"date": f"{k[:4]}-{k[4:6]}-{k[6:8]}", "foreign_net_oi_lots": v}
        for k, v in sorted(oi.items())
        if v is not None and len(str(k)) == 8
    ]
    return pd.DataFrame(rows, columns=["date", "foreign_net_oi_lots"])


def write_futures_oi(conn: sqlite3.Connection, token: str) -> int:
    """台指期外資留倉 → futures_oi（缺 token → 略過 + 警告）。

    單位 **TX 當量口**（大台淨口 ＋ 0.25×小台淨口），非原始口數加總 —— 見檔頭單位鐵則。
    """
    if not token:
        _log("⚠️ 略過 futures_oi：未設 FINMIND_TOKEN（不造假）")
        return -1
    from datetime import datetime, timedelta

    from src.data.macro.leading_indicators import finmind_fut_oi

    end = datetime.now()
    start = end - timedelta(days=120)
    oi = finmind_fut_oi(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"), token)
    if not oi:
        _log("⚠️ 略過 futures_oi：fetch 回空（不寫空表）")
        return -1
    rows = _fut_oi_rows(oi)
    rows.to_sql("futures_oi", conn, if_exists="replace", index=False)
    return len(rows)


def write_futures_night(conn: sqlite3.Connection, token: str) -> int:
    """台指期夜盤漲跌 → futures_night（缺 token → 略過 + 警告）。"""
    if not token:
        _log("⚠️ 略過 futures_night：未設 FINMIND_TOKEN（不造假）")
        return -1
    from datetime import datetime, timedelta

    from src.data.macro.leading_indicators import finmind_fut_night

    end = datetime.now()
    start = end - timedelta(days=120)
    df = finmind_fut_night(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"), token)
    if df is None or df.empty:
        _log("⚠️ 略過 futures_night：fetch 回空（不寫空表）")
        return -1
    df.to_sql("futures_night", conn, if_exists="replace", index=False)
    return len(df)


def write_monthly_revenue(conn: sqlite3.Connection, token: str) -> int:
    """全市場月營收 → monthly_revenue（缺 token → 略過 + 警告）。"""
    if not token:
        _log("⚠️ 略過 monthly_revenue：未設 FINMIND_TOKEN（不造假）")
        return -1
    from src.data.stock.monthly_revenue_fetcher import fetch_batch_monthly_revenue

    # D2-f28(批 D2):同一次呼叫取得「是否 L1 判定的確定抓取失敗」(上市／上櫃一邊失敗的半邊表)
    _ws = getattr(fetch_batch_monthly_revenue, "with_status", None)
    df, _failed = _ws() if callable(_ws) else (fetch_batch_monthly_revenue(), False)
    if df is None or df.empty:
        _log("⚠️ 略過 monthly_revenue：fetch 回空（不寫空表）")
        return -1
    if _failed:   # 半邊表不寫(修前照寫並記 ok);source_health 記 absent
        _log("⚠️ 略過 monthly_revenue：上市／上櫃一邊確定抓取失敗（不寫半邊表）")
        return -1
    rows = _revenue_rows(df)
    rows.to_sql("monthly_revenue", conn, if_exists="replace", index=False)
    return len(rows)


_DEFAULT_STOCK_IDS = ["2330", "2317", "2454", "2308", "2412", "2882", "0050", "0056"]


# stock_technical 落地欄序（SSOT for 本表 schema；下游 2026 `_fetch_technical` 對齊此清單）。
_TECH_COLS = [
    "date", "stock_id", "close", "rsi", "upper_band", "lower_band",
    "ma20", "ma60", "kd_k", "kd_d",
    "foreign_net_lots", "trust_net_lots", "total_net_lots",
]


def _technical_row(df: pd.DataFrame, stock_id: str):
    """個股日K df → dict（欄位見 `_TECH_COLS`）；**核心**(close/rsi/布林)不足 → 回 None。

    對齊下游 2026 `stock_technical` schema。**全部重用本專案 SSOT 指標函式,不重算**：
    RSI=compute_rsi、布林軌=calc_bollinger、KD=calc_kd、均線優先取 get_combined_data 既算好的
    MA20/MA60 欄（缺→calc_ma_series 補算）。籌碼(外資/投信/主力合計＝三大法人,單位 **張**)取自
    get_combined_data 既有欄；缺欄 → None（§1 不捏造,不填 0）。

    分層：核心欄缺 → 整檔回 None（該股略過）；加料欄(KD/均線/籌碼)個別缺 → 該欄 None。
    """
    from src.compute.scoring.scoring_engine import compute_rsi
    from src.compute.strategy.tech_indicators import calc_bollinger, calc_kd, calc_ma_series

    if df is None or df.empty or "close" not in df.columns:
        return None
    bb = calc_bollinger(df, 20, 2)          # {'upper','lower',...};資料不足回 None
    if bb is None:
        return None
    rsi = compute_rsi(df["close"], 14).iloc[-1]
    if pd.isna(rsi):
        return None
    date = str(df["date"].iloc[-1])[:10] if "date" in df.columns else None

    def _last(col: str):
        """某欄最後一個值（缺欄或 NaN → None,不填 0）。"""
        if col not in df.columns:
            return None
        v = df[col].iloc[-1]
        return None if pd.isna(v) else float(v)

    # 均線(元)：優先用 get_combined_data 既算好的 MA20/MA60（SSOT）,缺欄 → calc_ma_series 補
    ma20 = _last("MA20")
    if ma20 is None:
        v = calc_ma_series(df["close"], 20).iloc[-1]
        ma20 = None if pd.isna(v) else float(v)
    ma60 = _last("MA60")
    if ma60 is None:
        v = calc_ma_series(df["close"], 60).iloc[-1]
        ma60 = None if pd.isna(v) else float(v)

    # KD(0~100 無單位)：需 high/low/close;缺欄 → None（不捏造）
    kd_k = kd_d = None
    if {"high", "low", "close"}.issubset(df.columns):
        k, d = calc_kd(df)                   # calc_kd(df, period=9) → (k,d) 或 (None,None)
        kd_k = None if k is None else float(k)
        kd_d = None if d is None else float(d)

    return {
        "date": date,
        "stock_id": stock_id,
        "close": float(df["close"].iloc[-1]),
        "rsi": float(rsi),
        "upper_band": bb["upper"],
        "lower_band": bb["lower"],
        "ma20": ma20,
        "ma60": ma60,
        "kd_k": kd_k,
        "kd_d": kd_d,
        "foreign_net_lots": _last("外資"),    # 張(net;賣超為負)
        "trust_net_lots": _last("投信"),      # 張
        "total_net_lots": _last("主力合計"),  # 張(三大法人＝外資+投信+自營)
    }


def write_stock_technical(conn: sqlite3.Connection, stock_ids: list[str], token: str) -> int:
    """個股技術面 → stock_technical（下游個股分析的主要輸入；缺 token → 略過 + 警告）。"""
    if not token:
        _log("⚠️ 略過 stock_technical：未設 FINMIND_TOKEN（不造假）")
        return -1
    from src.data.core.data_loader import StockDataLoader

    loader = StockDataLoader()
    rows = []
    for sid in stock_ids:
        df, err, _name = loader.get_combined_data(sid, days=250)
        if df is None:
            _log(f"  stock_technical：{sid} 無資料（{err}）跳過")
            continue
        row = _technical_row(df, sid)
        if row is not None:
            rows.append(row)
    if not rows:
        _log("⚠️ 略過 stock_technical：所有個股皆無有效資料（不寫空表）")
        return -1
    # columns=_TECH_COLS：固定欄序（dict → 表），下游 2026 對齊此清單。
    pd.DataFrame(rows, columns=_TECH_COLS).to_sql(
        "stock_technical", conn, if_exists="replace", index=False
    )
    return len(rows)


def _signal_row(d: dict) -> pd.DataFrame:
    """景氣燈號 dict → 一列落地（純轉換）。"""
    if not d or d.get("error") or d.get("score_latest") is None:
        raise RuntimeError(f"景氣燈號無效:{d}")
    return pd.DataFrame([{
        "date": d.get("date_latest"),
        "score": d.get("score_latest"),          # 9~45 分
        "color": d.get("color_latest"),          # 官方燈號
        "trend": d.get("inflection"),
        "source": d.get("source"),
    }])


def write_macro_tw_signal(conn: sqlite3.Connection, token: str) -> int:
    """台灣景氣對策信號 → macro_tw_signal（缺 token → 略過 + 警告）。"""
    if not token:
        _log("⚠️ 略過 macro_tw_signal：未設 FINMIND_TOKEN（不造假）")
        return -1
    from src.data.macro.tw_macro import fetch_ndc_signal_history

    d = fetch_ndc_signal_history(token=token)
    if not d or d.get("error"):
        _log(f"⚠️ 略過 macro_tw_signal：{d.get('error') if d else 'None'}")
        return -1
    _signal_row(d).to_sql("macro_tw_signal", conn, if_exists="replace", index=False)
    return 1


# ── 資料權利止血（Q21(a′)；GPT #1199 c7582809812／AI2 核可；G1 逐表權利結論）────────────────────────
#: 權利未核定即不得公開發佈（本檔經 export_db.yml force-push 到 data 分支，屬再散布）。
RIGHTS_PROHIBITED = "prohibited_redistribution"   # 來源條款不允許再散布（Yahoo／FinMind 衍生表）
RIGHTS_UNVERIFIED = "rights_unverified"           # 自動取用／再散布權利未證實（MOPS／CBC／NDC／OGDL）
#: 逐表排除名單：表 → 原因。**在名單內＝不抓、不寫、DROP 殘表、source_health 記 `excluded_rights`**。
#: ⚠️ `excluded_rights` **不得被讀成「已核准／已核實」** —— 它只表示「權利未過關，本次不發布」。
#: ⚠️ 依 G1 現證據：0 表可留（11 表皆列）。名單是**單一事實來源**：某表權利經客戶／G1 核可後，
#:    只從本表移除該表（回滾＝清空本表＝單一 revert）；⛔ 不得為了「讓下游有資料」自行移除。
#: 逐表原因以 G1 逐表權利結論為準（本檔不自行裁權利；填錯請 G1 更正）。
EXCLUDED_RIGHTS: dict[str, str] = {
    "stock_fundamentals": RIGHTS_UNVERIFIED,   # MOPS 財報快照
    "market_index": RIGHTS_PROHIBITED,         # Yahoo ^TWII
    "institutional_flow": RIGHTS_PROHIBITED,   # FinMind
    "margin": RIGHTS_PROHIBITED,               # FinMind
    "money_supply": RIGHTS_UNVERIFIED,         # CBC
    "macro_tw_pmi": RIGHTS_UNVERIFIED,
    "stock_technical": RIGHTS_PROHIBITED,      # FinMind／Yahoo
    "monthly_revenue": RIGHTS_PROHIBITED,      # FinMind 主源
    "macro_tw_signal": RIGHTS_PROHIBITED,      # 主源 FinMind:TaiwanBusinessIndicator（表 source 欄）；備援 data.gov.tw 6099＝unverified（NV／近期 404）
    "futures_oi": RIGHTS_PROHIBITED,           # FinMind
    "futures_night": RIGHTS_PROHIBITED,        # FinMind
}

#: 離線層表「非預期缺失」（未列入 EXCLUDED_RIGHTS 卻被 gate 略過）時：True＝非 0 退出（Publish 步驟不跑、data 分支保留上一版，
#: 預設，AI2 裁 B）；False＝僅 `::warning::`（備選，屬本人 Gate）。
FAIL_ON_UNEXPECTED_ABSENT: bool = True

# ── source_health：讓「維度降級 / 缺料」看得見（下游 2026 顯示，不再默默消失） ──
_HEALTH_COLS = ["field", "status", "n_rows", "as_of"]
_HEALTH_OK = "ok"
_HEALTH_ABSENT = "absent"        # 缺 token / 抓不到 → 該表未寫
_HEALTH_EXCLUDED = "excluded_rights"   # 權利未過關 → 本次不發布（⛔ 不等於已核准）


def _table_as_of(conn: sqlite3.Connection, table: str) -> str | None:
    """該表**實際落地資料**的最新日期（`MAX(date)`）；取不到回 None（= unknown）。

    2026-08-27。「取不到」有三種,都回 None,**一律不得 fallback 成匯出日**：
    (a) 表不存在（被 gate 擋下 / 缺 token 略過）;
    (b) 表沒有 `date` 欄（現況只有 `stock_fundamentals`,它的期別是
        `roc_year`+`season` 不是日期 —— 硬湊一個日期就是造假,故誠實留 unknown）;
    (c) 表是空的 / 日期全 NULL。
    """
    try:
        _cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]
    except sqlite3.Error:
        return None
    if not _cols or "date" not in _cols:
        return None
    try:
        _row = conn.execute(f'SELECT MAX("date") FROM "{table}"').fetchone()
    except sqlite3.Error:
        return None
    if not _row or _row[0] is None:
        return None
    return str(_row[0])[:10]


def _health_rows(
    result: dict[str, int],
    as_of_by_field: "dict[str, str | None]",
    excluded: "dict[str, str] | None" = None,
) -> pd.DataFrame:
    """export result dict → source_health 落地（純轉換，無 I/O，便於單測）。

    status：n < 0（略過 / 缺料）→ absent；否則 ok。n_rows：實際落地列數（absent 記 0）。

    as_of：**每一列帶自己那張表的真實資料日期**，取不到留空（None → SQL NULL）。

    ⚠️ 2026-08-27 修正。本函式原本收單一 `as_of: str`（= 匯出日 `_now_tw_date()`）
    並戳在**每一列**上 —— 包括那筆 as_of 停在 2026-06 的 PMI。這比不標更糟：
    不標只是缺資訊，戳匯出日是**主動宣稱「這是今天的資料」**（§1：錯的敘述比
    沒有敘述更危險；§2.2：provenance 的 `as_of` 是資料歸屬日,不是抓取日）。
    故簽章改吃 `{field: 資料日期 | None}`，且**刻意不留預設值** ——
    未登錄的欄位回 None（unknown），不會有任何路徑再把時鐘寫進 as_of。
    """
    rows = [
        {
            "field": field,
            "status": (_HEALTH_EXCLUDED if field in (excluded or {})
                       else _HEALTH_ABSENT if n < 0 else _HEALTH_OK),
            "n_rows": max(n, 0),
            "as_of": as_of_by_field.get(field),
        }
        for field, n in result.items()
    ]
    _df = pd.DataFrame(rows, columns=_HEALTH_COLS)
    # pandas 會把 dict 裡的 None 轉成 NaN；unknown 要留成貨真價實的 None，
    # 讓「未知」在 DataFrame 與 SQL NULL 兩端都是同一件事（也讓守衛測得動）。
    _df["as_of"] = _df["as_of"].astype(object)
    _df.loc[_df["as_of"].isna(), "as_of"] = None
    return _df


def write_source_health(conn: sqlite3.Connection, result: dict[str, int],
                        excluded: "dict[str, str] | None" = None) -> int:
    """各表成敗（ok / absent）落地成 source_health，供下游 2026 顯示『維度降級 / 缺料』。

    `as_of` 逐表向**已落地的資料本身**問（`_table_as_of`），不吃任何時鐘參數 ——
    「拿不到匯出日」在型別上就成立，避免舊行為被誰不小心接回去。
    """
    _as_of = {field: _table_as_of(conn, field) for field in result}
    _unknown = [f for f, v in _as_of.items() if v is None and result.get(f, -1) >= 0]
    if _unknown:
        _log(f"   source_health：{', '.join(_unknown)} 無 date 欄 → as_of 留空（unknown，不填匯出日）")
    _health_rows(result, _as_of, excluded).to_sql(
        "source_health", conn, if_exists="replace", index=False)
    return len(result)


# ── 主流程 ───────────────────────────────────────────────────────────────────
_DURABLE = [
    ("stock_fundamentals", write_fundamentals),
    ("market_index", write_market_index),
    ("institutional_flow", write_institutional_flow),
    ("margin", write_margin),
    ("money_supply", write_money_supply),
    ("macro_tw_pmi", write_macro_tw_pmi),
]


def _drop_excluded(conn: sqlite3.Connection, name: str, reason: str) -> int:
    """權利排除：不抓、不寫、DROP 殘表；回 -1（＝略過）。

    ⚠️ `DROP TABLE` 只是邏輯刪除：SQLite 檔內舊資料頁仍可能殘留，**必須在 `export_all` 寫完後 `VACUUM`**
    才會從發布檔位元組中消失（D1 SF-2；測試以檔案位元組搜尋證明）。"""
    conn.execute(f'DROP TABLE IF EXISTS "{name}"')
    _log(f"⛔ 略過 {name}：權利未過關（{reason}）—— 本次不發布（excluded_rights ≠ 已核准）")
    return -1


def export_all(db_path: Path, token: str, stock_ids: list[str] | None = None,
               excluded: "dict[str, str] | None" = None) -> dict[str, int]:
    """`excluded`：{表: 原因}；在內的表**不抓、不寫**（`main()` 傳 `EXCLUDED_RIGHTS`）。
    預設 None＝不排除（舊呼叫端／測試行為逐字不變）。"""
    ex = excluded or {}
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    result: dict[str, int] = {}
    try:
        for name, fn in _DURABLE:                 # 離線層：任一失敗即 raise（Fail-Loud）
            result[name] = _drop_excluded(conn, name, ex[name]) if name in ex else fn(conn)
        live = (
            ("stock_technical", lambda: write_stock_technical(
                conn, stock_ids or _DEFAULT_STOCK_IDS, token)),
            ("monthly_revenue", lambda: write_monthly_revenue(conn, token)),
            ("macro_tw_signal", lambda: write_macro_tw_signal(conn, token)),
            ("futures_oi", lambda: write_futures_oi(conn, token)),
            ("futures_night", lambda: write_futures_night(conn, token)),
        )
        for name, fn in live:
            result[name] = _drop_excluded(conn, name, ex[name]) if name in ex else fn()
        write_source_health(conn, result, ex)
        conn.commit()
        conn.execute("VACUUM")     # DROP 後釋放資料頁：被排除／DROP 的表內容不得殘留在發布檔位元組裡（SF-2）
    finally:
        conn.close()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="產生 stock.db 供多智能體系統讀取")
    parser.add_argument("--output", help="stock.db 路徑（預設 env STOCK_DB 或 ./stock.db）")
    args = parser.parse_args(argv)

    out = Path(args.output or os.environ.get("STOCK_DB") or "stock.db")
    token = os.environ.get("FINMIND_TOKEN", "")
    ids = [s.strip() for s in os.environ.get("STOCK_IDS", "").split(",") if s.strip()]
    result = export_all(out, token, ids or None, excluded=EXCLUDED_RIGHTS)

    print(f"✅ stock.db 已更新 → {out}")
    for name, n in result.items():
        if name in EXCLUDED_RIGHTS:
            print(f"   {name}: 權利排除（{EXCLUDED_RIGHTS[name]}）")
        else:
            print(f"   {name}: {'略過(缺 token/資料)' if n < 0 else f'{n} 列'}")
    absent = [name for name, n in result.items() if n < 0 and name not in EXCLUDED_RIGHTS]
    if absent:
        print(f"🩺 source_health：{len(absent)} 維缺料 → {', '.join(absent)}（下游 2026 會標降級）")
    _excl = [name for name in result if name in EXCLUDED_RIGHTS]
    if _excl:
        print(f"⛔ 權利排除 {len(_excl)} 表（excluded_rights，≠ 缺料、≠ 已核准）："
              + "、".join(f"{n}（{EXCLUDED_RIGHTS[n]}）" for n in _excl))
    # Q21(a′) 缺表 fail-loud：**離線層**表「非預期」缺失（未列入 EXCLUDED_RIGHTS 卻被 gate 略過／DROP）→ 非 0 退出。
    #   export_db.yml 的 Publish 步驟接在本步驟之後，本步驟失敗即不發布 → data 分支保留上一版（不沿用缺表／過期表）。
    #   live 層缺 token／抓不到＝文件化的設計（見檔頭 Fail-Loud 說明），維持 warning 不退出。
    _unexpected = [n for n, _fn in _DURABLE if result.get(n, 0) < 0 and n not in EXCLUDED_RIGHTS]
    if _unexpected:
        if FAIL_ON_UNEXPECTED_ABSENT:
            print(f"::error::stock.db 離線層非預期缺表：{', '.join(_unexpected)} —— 停止發布（data 分支保留上一版）")
            return 1
        print(f"::warning::stock.db 離線層非預期缺表：{', '.join(_unexpected)}（僅警告，仍發布）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
