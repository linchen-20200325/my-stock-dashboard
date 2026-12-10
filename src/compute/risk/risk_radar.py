"""v18.172 短線風險雷達 (Risk-Off Velocity Radar) — 9 燈快速訊號（v18.320 原 10 燈）

設計動機（v18.172 epic，鏡像 fund v19.20）：
拐點偵測中心 5 大訊號全是「月～季級慢速 macro inflection」(PMI/Sahm/CFNAI/yield curve/HY 90D max)，
對 6/5/2026 那種「1-day 急殺」事件結構性盲眼。本模組補 1～5 day 動量／情緒／位階訊號，
與拐點偵測中心互補（慢 vs 快）。

9 燈清單（v18.320：原第 9 燈 put_call_ratio 四源全死下線，詳見 _RADAR_KEYS 上方註解）：
  1. vix_level         — VIX 絕對值 ＋ 日變化%
  2. vix_term_struct   — VIX/VIX3M 期限結構（>1 = 後端逆轉 = 急殺前兆）
  3. hy_oas_delta      — HY OAS 1-day bp 變化（信用快裂）
  4. yield_10y_shock   — 10Y Treasury 殖利率 1-day bp 變化
  5. move_level        — MOVE Index 級距（債券恐慌）
  6. spx_trend_break   — SPX vs 50DMA / 200DMA 均線破口
  7. sox_drop          — 半導體龍頭 SOX 1-day 跌幅
  8. sector_rotation   — 防禦 (XLP+XLU+XLV) vs 攻擊 (XLK+XLY+XLF) 30D 動能差
  9. asia_overnight    — Nikkei + HSI 亞洲夜盤平均跌幅

每燈回傳 dict：
    {
        signal: "🟢 平靜 / 🟡 警戒 / 🔴 警報 / ⬜ 無資料",
        color : "#22c55e / #eab308 / #ef4444 / #888",
        value : float | None,
        prev  : float | None,
        note  : str,           # 觸發解釋（user-facing）
        label : str,           # 資料源說明
        trend : list[float],   # sparkline 用近 6～8 期
    }

防禦：每燈獨立 try/except，單一資料源掛點不拖垮整體（其他 9 燈仍出）。
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from src.data.macro import fetch_fred, fetch_yf_close
from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none  # Q6 Phase 2：L0 壞值判定
from shared.na_drop_log import log_na_drop  # C1 DH-C1-NA-DROP-LOG:dropna 清理筆數 log(L0,純觀測)

GREEN = "#22c55e"
YELLOW = "#eab308"
RED = "#ef4444"
GRAY = "#888888"

# v18.320 Put/Call 燈整盞下線（user 2026-06-27 實測四源全死）：
#   Yahoo ^CPC/^CPCE → 404；CBOE CPC/CPCE_History.csv → S3 AccessDenied；
#   stooq ^cpc/^cpce → No data。CBOE 多年前停止公開 equity P/C CSV，已無免費源。
#   → 從 9 燈雷達移除（原 10 燈），不再每次 load 打 4 個死 endpoint。
_RADAR_KEYS = (
    "vix_level",
    "vix_term_struct",
    "hy_oas_delta",
    "yield_10y_shock",
    "move_level",
    "spx_trend_break",
    "sox_drop",
    "sector_rotation",
    "asia_overnight",
)

# ════════════════════════════════════════════════════════════════
# v18.317 — 雷達「level 型」燈號 cut-off（SSOT）
# §3.3 反捏造：原本散在各 _signal_* 函式內的 inline magic number 抽成具名常數。
# 同時供 ① 各 signal 函式的 lvl 判讀、② Tab 卡片 sparkline 的 SPEC 線
# （tab_macro._radar_threshold_lines import 本區常數 → 燈色與 SPEC 線永遠同源）。
#
# 僅抽「trend 所繪量 == 判讀量」的 3 燈（VIX 級距 / VIX 期限 / MOVE）；
# delta/結構型燈（10Y/SOX/sector/SPX/asia/HY-delta）trend 與判讀非同量，
# 無 natural level 線，維持原 inline（不在本次 SPEC 線範圍，避免誤導）。
# （v18.320：原含 Put/Call cut-off，該燈下線後一併移除）
# ════════════════════════════════════════════════════════════════
VIX_WARN_LEVEL = 25.0       # VIX 絕對值 ≥ → 🟡 警戒
VIX_PANIC_LEVEL = 30.0      # VIX 絕對值 ≥ → 🔴 警報（流動性危機）
VIX_TERM_WARN = 1.00        # VIX/VIX3M ≥ → 🟡（後端逆轉，急殺前兆）
VIX_TERM_PANIC = 1.10       # VIX/VIX3M ≥ → 🔴（極端 backwardation）
MOVE_WARN_LEVEL = 110.0     # MOVE ≥ → 🟡（債券波動升高）
MOVE_PANIC_LEVEL = 130.0    # MOVE ≥ → 🔴（債券恐慌）


def _color_from(level: int) -> str:
    return {0: GREEN, 1: YELLOW, 2: RED}.get(level, GRAY)


def _signal_from(level: int) -> str:
    return {0: "🟢 平靜", 1: "🟡 警戒", 2: "🔴 警報"}.get(level, "⬜ 無資料")


def _empty(note: str = "資料來源暫時無法取得", label: str = "—") -> dict:
    return {
        "signal": "⬜ 無資料",
        "color": GRAY,
        "value": None,
        "prev": None,
        "note": note,
        "label": label,
        "trend": [],
    }


def _build(level: int, value, prev, note: str, label: str, trend: list) -> dict:
    return {
        "signal": _signal_from(level),
        "color": _color_from(level),
        "value": value,
        "prev": prev,
        "note": note,
        "label": label,
        "trend": trend,
    }


# ── 1. VIX 絕對值 + 日變化 ─────────────────────────────────────────
def _signal_vix_level() -> dict:
    try:
        s = fetch_yf_close("^VIX", range_="6mo")
        if s.empty or len(s) < 2:
            return _empty("VIX 抓取不足 2 筆", "Yahoo ^VIX 日線")
        cur = float(s.iloc[-1])
        prev = float(s.iloc[-2])
        # Q6 Phase 2：末筆 cur 壞值（NaN／±inf／≤0／>VIX_FETCH_MAX）→ 無資料（Fail Loud；不再把 NaN 判成 🟢 平靜）。
        # 沿用既有 empty 呈現（note／signal 皆既有字串）；有效值路徑輸出不變。
        if vix_value_or_none(cur, upper=VIX_FETCH_MAX) is None:
            return _empty(label="Yahoo ^VIX 日線")
        # cur 有效、prev 壞（含 0）：只以 cur 走既有 25／30 絕對門檻；略過 delta 規則與 delta 文字，prev 欄 None（Missing≠0）。
        prev_ok = vix_value_or_none(prev, upper=VIX_FETCH_MAX) is not None
        delta_pct = (cur - prev) / prev * 100 if prev_ok else 0.0
        if cur >= VIX_PANIC_LEVEL or (prev_ok and delta_pct >= 20):
            lvl = 2
        elif cur >= VIX_WARN_LEVEL or (prev_ok and delta_pct >= 10):
            lvl = 1
        else:
            lvl = 0
        if prev_ok:
            note = (f"VIX={cur:.1f}（單日 {delta_pct:+.1f}%）"
                    f"｜>{VIX_PANIC_LEVEL:.0f} 或 +20% 為紅燈")
        else:
            note = f"VIX={cur:.1f}｜>{VIX_PANIC_LEVEL:.0f} 或 +20% 為紅燈"
        trend = [round(x, 2) for x in s.tail(8).tolist()]
        return _build(lvl, round(cur, 2), round(prev, 2) if prev_ok else None, note,
                      "Yahoo ^VIX 日線", trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"VIX 抓取失敗：{str(e)[:60]}", "Yahoo ^VIX 日線")


# ── 多源 fallback helper (v18.181) ───────────────────────────────
def _fetch_cboe_csv(short_name: str) -> pd.Series:
    """CBOE 官方每日 CSV → 收盤 Series（key: short_name 如 'VIX3M' / 'CPC' / 'CPCE'）。

    URL pattern: https://cdn.cboe.com/api/global/us_indices/daily_prices/{short}_History.csv
    對 ^VIX3M、^CPC、^CPCE 等 Yahoo 已停供 ticker 的官方替代源。

    失敗回空 Series。
    """
    import io

    from src.data.proxy import fetch_url
    try:
        url = ("https://cdn.cboe.com/api/global/us_indices/"
               f"daily_prices/{short_name}_History.csv")
        r = fetch_url(url, timeout=15)
        if r is None or getattr(r, "status_code", 0) != 200:
            print(f"[risk_radar/cboe] {short_name} HTTP {getattr(r, 'status_code', None)}")
            return pd.Series(dtype=float)
        df = pd.read_csv(io.StringIO(r.text))
        date_col = next((c for c in df.columns if "DATE" in c.upper()), None)
        close_col = next((c for c in df.columns if "CLOSE" in c.upper()), None)
        if not date_col or not close_col or df.empty:
            print(f"[risk_radar/cboe] {short_name} 欄位不符: {list(df.columns)}")
            return pd.Series(dtype=float)
        idx = pd.to_datetime(df[date_col], errors="coerce")
        vals = pd.to_numeric(df[close_col], errors="coerce")
        _s_pre_na = pd.Series(vals.values, index=idx)
        s = _s_pre_na.dropna().sort_index()
        # C1(DEC-077 第 2 點):coerce 後缺值清理筆數 log(清 0 筆不印);回傳不變。
        log_na_drop(_s_pre_na, s, tag="risk_radar/_fetch_cboe_csv", series=f"CBOE:{short_name}")
        _result = s.tail(180)  # 對齊 6mo
        # v18.357 PR-Q5c S-PROV-1 phase 19:Series attrs
        try:
            _result.attrs.setdefault('source', f'CBOE:{short_name}_History.csv')
            _result.attrs.setdefault('fetched_at', pd.Timestamp.now('UTC').isoformat())
        except Exception:
            pass
        return _result
    except Exception as e:  # noqa: BLE001
        print(f"[risk_radar/cboe] {short_name} 失敗: {e}")
        return pd.Series(dtype=float)


def _resolve_vix3m() -> tuple[pd.Series, str]:
    """VIX3M 多源 chain（v18.320 精簡 — user 2026-06-27 實測確認死活）：
        Yahoo ^VIX3M（活，20.13 有報價）→ CBOE VIX3M_History.csv（活，下載 210KB）。
    已移除 Yahoo ^VXV（回 0.0000 已停更）+ stooq ^vix3m/^vxv（回 'No data'），
    避免無謂的 4 次 timeout。"""
    s = fetch_yf_close("^VIX3M", range_="6mo")
    if not s.empty and len(s) >= 2:
        return s, "Yahoo ^VIX3M"
    s = _fetch_cboe_csv("VIX3M")
    if not s.empty and len(s) >= 2:
        return s, "CBOE VIX3M_History.csv"
    return pd.Series(dtype=float), ""


# v18.320 _fetch_stooq_csv / _resolve_put_call 已刪除：
#   - stooq 對 ^vix3m/^vxv/^cpc/^cpce 全回 'No data'（user 實測 error.txt 13 bytes）。
#   - Put/Call 四源全死（見 _RADAR_KEYS 上方註解），整盞燈下線，無 caller。


# ── 2. VIX 期限結構 (VIX / VIX3M) ────────────────────────────────
def _signal_vix_term_struct() -> dict:
    try:
        sv = fetch_yf_close("^VIX", range_="6mo")
        s3, src3 = _resolve_vix3m()
        _label = f"Yahoo ^VIX / {src3}" if src3 else "Yahoo ^VIX / VIX3M（全源失敗）"
        if sv.empty or s3.empty:
            return _empty("VIX/VIX3M 抓取失敗（Yahoo + CBOE 全源失敗）", _label)
        # v19.69 bugfix：Yahoo 日 bar 時間戳含「時分秒」(非午夜)，且 ^VIX 與 ^VIX3M
        # 常各停在不同 intraday 時刻（或 VIX3M 走 CBOE 備援 = 00:00 date-only）→
        # 用原始 timestamp 直接 concat.dropna 會因秒級不等而**全清空** →「對齊後不足 2 筆」。
        # 正解：同市場日線本該以「日曆日」為對齊鍵 → 兩支都 normalize 到日期再 join。
        sv = sv.copy(); sv.index = pd.to_datetime(sv.index).normalize()
        s3 = s3.copy(); s3.index = pd.to_datetime(s3.index).normalize()
        sv = sv[~sv.index.duplicated(keep="last")]   # 同日多筆(含盤中即時 bar) → 取最後
        s3 = s3[~s3.index.duplicated(keep="last")]
        df = pd.concat([sv.rename("vix"), s3.rename("v3m")], axis=1, sort=True).dropna()
        if df.empty or len(df) < 2:
            # 對齊後仍不足 → 攤開真因（哪支停更 / 無重疊）供資料診斷判讀，不只丟「不足」
            _sv_last = sv.index.max().date() if len(sv) else "—"
            _s3_last = s3.index.max().date() if len(s3) else "—"
            return _empty(
                f"VIX/VIX3M 無重疊交易日（VIX 至 {_sv_last}／VIX3M 至 {_s3_last}"
                f"，{src3 or 'VIX3M 源'} 疑停更）", _label)
        ratio = df["vix"] / df["v3m"]
        cur = float(ratio.iloc[-1])
        prev = float(ratio.iloc[-2])
        if cur >= VIX_TERM_PANIC:
            lvl = 2
        elif cur >= VIX_TERM_WARN:
            lvl = 1
        else:
            lvl = 0
        note = (f"VIX/VIX3M={cur:.3f}｜>{VIX_TERM_WARN:.0f} = 後端逆轉（急殺前兆）"
                f"｜>{VIX_TERM_PANIC:.2f} = 紅燈")
        trend = [round(x, 3) for x in ratio.tail(8).tolist()]
        return _build(lvl, round(cur, 3), round(prev, 3), note, _label, trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"VIX 期限結構抓取失敗：{str(e)[:60]}",
                      "Yahoo ^VIX / VIX3M chain")


# ── 3. HY OAS 1-day 變化 ──────────────────────────────────────────
def _signal_hy_oas_delta(fred_api_key: str) -> dict:
    try:
        df = fetch_fred("BAMLH0A0HYM2", fred_api_key, n=120)
        if df.empty or len(df) < 2:
            return _empty("HY OAS 抓取不足 2 筆", "FRED BAMLH0A0HYM2 日線")
        s = df.set_index("date")["value"].sort_index()
        cur = float(s.iloc[-1])
        prev = float(s.iloc[-2])
        delta_bp = (cur - prev) * 100  # % → bp
        if delta_bp >= 30:
            lvl = 2
        elif delta_bp >= 20:
            lvl = 1
        else:
            lvl = 0
        note = f"HY OAS={cur:.2f}%（單日 {delta_bp:+.0f}bp）｜≥+30bp = 紅燈（信用快裂）"
        trend = [round(x, 2) for x in s.tail(8).tolist()]
        return _build(lvl, round(cur, 2), round(prev, 2), note,
                      "FRED BAMLH0A0HYM2 日線", trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"HY OAS 抓取失敗：{str(e)[:60]}",
                      "FRED BAMLH0A0HYM2 日線")


# ── 4. 10Y Treasury 殖利率衝擊 ────────────────────────────────────
def _signal_yield_10y_shock(fred_api_key: str) -> dict:
    try:
        df = fetch_fred("DGS10", fred_api_key, n=120)
        if df.empty or len(df) < 2:
            return _empty("10Y 殖利率抓取不足 2 筆", "FRED DGS10 日線")
        s = df.set_index("date")["value"].sort_index()
        cur = float(s.iloc[-1])
        prev = float(s.iloc[-2])
        delta_bp = (cur - prev) * 100
        if delta_bp >= 10:
            lvl = 2
        elif delta_bp >= 7:
            lvl = 1
        else:
            lvl = 0
        note = f"10Y={cur:.2f}%（單日 {delta_bp:+.0f}bp）｜≥+10bp = 紅燈（殖利率衝擊）"
        trend = [round(x, 2) for x in s.tail(8).tolist()]
        out = _build(lvl, round(cur, 2), round(prev, 2), note,
                     "FRED DGS10 日線", trend)
        # S-RECON-1 phase 2 v18.255 — 雙源對帳:FRED DGS10 vs Yahoo ^TNX(/10)
        # 不影響原 lvl 判定;reconcile 結果作為輸出旗標,UI 可選擇是否顯示。
        try:
            from src.compute.risk import reconcile_us10y_yield
            tnx_s = fetch_yf_close("^TNX", range_="5d")
            tnx_val = float(tnx_s.iloc[-1]) if not tnx_s.empty else None
            out["reconcile"] = reconcile_us10y_yield(cur, tnx_val)
        except Exception as _e_rec:  # noqa: BLE001
            out["reconcile"] = {
                "name": "US10Y_YIELD", "status": "error",
                "agree": False, "note": f"reconcile failed: {type(_e_rec).__name__}",
            }
        return out
    except Exception as e:  # noqa: BLE001
        return _empty(f"10Y 殖利率抓取失敗：{str(e)[:60]}",
                      "FRED DGS10 日線")


# ── 5. MOVE Index 級距 ───────────────────────────────────────────
def _signal_move_level() -> dict:
    try:
        s = fetch_yf_close("^MOVE", range_="6mo")
        if s.empty or len(s) < 2:
            return _empty("MOVE 抓取不足 2 筆", "Yahoo ^MOVE 日線")
        cur = float(s.iloc[-1])
        prev = float(s.iloc[-2])
        if cur >= MOVE_PANIC_LEVEL:
            lvl = 2
        elif cur >= MOVE_WARN_LEVEL:
            lvl = 1
        else:
            lvl = 0
        note = (f"MOVE={cur:.1f}｜>{MOVE_PANIC_LEVEL:.0f} = 紅燈（債券恐慌）"
                f"｜>{MOVE_WARN_LEVEL:.0f} = 黃燈")
        trend = [round(x, 1) for x in s.tail(8).tolist()]
        return _build(lvl, round(cur, 1), round(prev, 1), note,
                      "Yahoo ^MOVE 日線", trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"MOVE 抓取失敗：{str(e)[:60]}", "Yahoo ^MOVE 日線")


# ── 6. SPX 均線破口（50DMA / 200DMA）─────────────────────────────
def _signal_spx_trend_break() -> dict:
    try:
        s = fetch_yf_close("^GSPC", range_="1y")
        if s.empty or len(s) < 200:
            return _empty("SPX 不足 200 日無法算 200DMA", "Yahoo ^GSPC 日線")
        cur = float(s.iloc[-1])
        sma50 = float(s.tail(50).mean())
        sma200 = float(s.tail(200).mean())
        if cur < sma200:
            lvl = 2
        elif cur < sma50:
            lvl = 1
        else:
            lvl = 0
        note = (f"SPX={cur:.0f}｜50DMA={sma50:.0f}｜200DMA={sma200:.0f}"
                f"｜跌破 200DMA = 紅燈；跌破 50DMA = 黃燈")
        trend = [round(x, 0) for x in s.tail(8).tolist()]
        return _build(lvl, round(cur, 2), round(sma50, 2), note,
                      "Yahoo ^GSPC 日線", trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"SPX 抓取失敗：{str(e)[:60]}", "Yahoo ^GSPC 日線")


# ── 7. SOX 半導體龍頭單日跌幅 ────────────────────────────────────
def _signal_sox_drop() -> dict:
    try:
        s = fetch_yf_close("^SOX", range_="6mo")
        if s.empty or len(s) < 2:
            return _empty("SOX 抓取不足 2 筆", "Yahoo ^SOX 日線")
        cur = float(s.iloc[-1])
        prev = float(s.iloc[-2])
        delta_pct = (cur - prev) / prev * 100 if prev else 0.0
        if delta_pct <= -3:
            lvl = 2
        elif delta_pct <= -2:
            lvl = 1
        else:
            lvl = 0
        note = f"SOX={cur:.0f}（單日 {delta_pct:+.2f}%）｜≤-3% = 紅燈（半導體龍頭破口）"
        trend = [round(x, 0) for x in s.tail(8).tolist()]
        return _build(lvl, round(cur, 2), round(prev, 2), note,
                      "Yahoo ^SOX 日線", trend)
    except Exception as e:  # noqa: BLE001
        return _empty(f"SOX 抓取失敗：{str(e)[:60]}", "Yahoo ^SOX 日線")


# ── 8. Sector Rotation 防禦 vs 攻擊（30D 動能差）─────────────────
def _signal_sector_rotation() -> dict:
    try:
        defensive = ("XLP", "XLU", "XLV")
        offensive = ("XLK", "XLY", "XLF")

        def _ret_30d(ticker: str) -> Optional[float]:
            sx = fetch_yf_close(ticker, range_="3mo")
            if sx.empty or len(sx) < 22:
                return None
            return (float(sx.iloc[-1]) - float(sx.iloc[-22])) / float(sx.iloc[-22]) * 100

        d_rets = [r for r in (_ret_30d(t) for t in defensive) if r is not None]
        o_rets = [r for r in (_ret_30d(t) for t in offensive) if r is not None]
        if not d_rets or not o_rets:
            return _empty("Sector ETF 抓取不足", "Yahoo XLP/XLU/XLV vs XLK/XLY/XLF")
        d_avg = sum(d_rets) / len(d_rets)
        o_avg = sum(o_rets) / len(o_rets)
        gap = d_avg - o_avg
        if gap >= 4:
            lvl = 2
        elif gap >= 2:
            lvl = 1
        else:
            lvl = 0
        note = (f"30D 防禦 {d_avg:+.1f}% / 攻擊 {o_avg:+.1f}%｜差 {gap:+.1f}pp"
                f"｜≥+4pp = 紅燈（資金撤離成長股）")
        return _build(lvl, round(gap, 2), round(o_avg, 2), note,
                      "Yahoo XLP/XLU/XLV vs XLK/XLY/XLF 30D", [])
    except Exception as e:  # noqa: BLE001
        return _empty(f"Sector rotation 抓取失敗：{str(e)[:60]}",
                      "Yahoo Sector ETF 30D")


# v18.320 — 原「9. CBOE Put/Call Ratio」整盞下線：四源全死、已無免費源
#   （詳見檔頭 _RADAR_KEYS 上方註解）。_signal_put_call_ratio / _resolve_put_call 已刪。


# ── 9. 亞洲夜盤（Nikkei + HSI 平均單日跌幅）──────────────────────
def _signal_asia_overnight() -> dict:
    try:
        def _last_pct(ticker: str) -> Optional[float]:
            sx = fetch_yf_close(ticker, range_="1mo")
            if sx.empty or len(sx) < 2:
                return None
            return (float(sx.iloc[-1]) - float(sx.iloc[-2])) / float(sx.iloc[-2]) * 100

        n_pct = _last_pct("^N225")
        h_pct = _last_pct("^HSI")
        rets = [r for r in (n_pct, h_pct) if r is not None]
        if not rets:
            return _empty("Nikkei + HSI 都抓取失敗", "Yahoo ^N225 + ^HSI")
        avg = sum(rets) / len(rets)
        if avg <= -2.5:
            lvl = 2
        elif avg <= -1.5:
            lvl = 1
        else:
            lvl = 0
        n_txt = f"Nikkei {n_pct:+.2f}%" if n_pct is not None else "Nikkei N/A"
        h_txt = f"HSI {h_pct:+.2f}%" if h_pct is not None else "HSI N/A"
        note = f"{n_txt}｜{h_txt}｜平均 {avg:+.2f}%（≤-2.5% = 紅燈，台灣盤前領先）"
        return _build(lvl, round(avg, 2), None, note,
                      "Yahoo ^N225 + ^HSI 日線", [])
    except Exception as e:  # noqa: BLE001
        return _empty(f"亞洲夜盤抓取失敗：{str(e)[:60]}",
                      "Yahoo ^N225 + ^HSI")


# ══════════════════════════════════════════════════════════════
# 對外入口
# ══════════════════════════════════════════════════════════════
def detect_risk_radar(fred_api_key: str) -> dict[str, dict]:
    """9-light 短線風險雷達（v18.320：原 10 燈，Put/Call 四源全死下線）。

    回傳 dict keyed by signal id (9 keys)：
      vix_level / vix_term_struct / hy_oas_delta / yield_10y_shock /
      move_level / spx_trend_break / sox_drop / sector_rotation /
      asia_overnight

    每 value 為 dict (signal, color, value, prev, note, label, trend)。
    單一訊號抓取失敗 → 該 key 回傳 _empty() ⬜，其餘 8 燈不受影響。
    """
    return {
        "vix_level":       _signal_vix_level(),
        "vix_term_struct": _signal_vix_term_struct(),
        "hy_oas_delta":    _signal_hy_oas_delta(fred_api_key),
        "yield_10y_shock": _signal_yield_10y_shock(fred_api_key),
        "move_level":      _signal_move_level(),
        "spx_trend_break": _signal_spx_trend_break(),
        "sox_drop":        _signal_sox_drop(),
        "sector_rotation": _signal_sector_rotation(),
        "asia_overnight":  _signal_asia_overnight(),
    }


def summarize_radar(radar: dict[str, dict]) -> dict:
    """彙總 9 燈狀態 → 摘要 dict（v18.320：原 10 燈，Put/Call 下線）。

    Returns
    -------
    {
        red    : int,       # 🔴 數
        yellow : int,       # 🟡 數
        green  : int,       # 🟢 數
        gray   : int,       # ⬜ 數
        level  : str,       # 整體："平靜" / "警戒" / "警報" / "極端警報"
        color  : str,
    }

    閾值規則：
      red ≥ 4               → 極端警報
      red ≥ 2               → 警報
      red + yellow ≥ 4      → 警戒
      其餘                  → 平靜
    """
    counts = {"red": 0, "yellow": 0, "green": 0, "gray": 0}
    for v in radar.values():
        sig = v.get("signal", "") if isinstance(v, dict) else ""
        if "🔴" in sig:
            counts["red"] += 1
        elif "🟡" in sig:
            counts["yellow"] += 1
        elif "🟢" in sig:
            counts["green"] += 1
        else:
            counts["gray"] += 1

    if counts["red"] >= 4:
        level, color = "極端警報", RED
    elif counts["red"] >= 2:
        level, color = "警報", RED
    elif counts["red"] + counts["yellow"] >= 4:
        level, color = "警戒", YELLOW
    else:
        level, color = "平靜", GREEN
    return {**counts, "level": level, "color": color}


def synthesize_dual_verdict(
    slow_level: str,
    slow_score: float,
    slow_color: str,
    slow_icon: str,
    slow_action: str,
    radar_level: str | None,
    *,
    valuation_level: str | None = None,
    event_calendar_level: str | None = None,
) -> dict:
    """v18.173 雙速合議（+ v18.179 第三維度補充）— 慢總經 verdict × 短線雷達 level → 行動建議.

    Returns
    -------
    {
        "icon"   : str,    # 🟢🟡🟠🔴 之一
        "level"  : str,    # 合議結論短語
        "color"  : str,    # hex
        "action" : str,    # 行動建議全文（內含分歧/降槓桿等明確指引）
        "mode"   : str,    # "adopt_slow" / "downgrade_1" / "downgrade_2" / "override_defense"
        "third_axis_notes": list[str]  # v18.179 第三維度附加註解（無則 []）
    }

    決策表（雙速 base）：
      radar=None/平靜    → adopt_slow（採用慢總經）
      radar=警戒          → downgrade_1（慢樂觀則維持觀察；慢中性/悲觀則降至中性）
      radar=警報          → downgrade_2（慢樂觀→降槓桿；慢中性→偏空；慢悲觀→全面防守）
      radar=極端警報      → override_defense（強制減倉，慢總經暫不採信）

    v18.179 第三維度（兩個皆 Optional，預設 None 時行為與 v18.173 完全一致）
    ----------------
    - ``valuation_level``：估值分位 "便宜" / "合理" / "偏貴" / "極貴"
        極貴 + 非 override_defense → 追加「估值頂部分位、建議減倉中性」
        便宜 + 非 adopt_slow → 追加「估值底部分位、可逐步擇機加碼」
    - ``event_calendar_level``：事件曆 "順風" / "中性" / "逆風" / "重大事件"
        重大事件 + adopt_slow → 追加「重大事件臨近、暫緩單筆加碼」
        逆風 + adopt_slow → 追加「事件曆逆風」
        順風 + 降級 mode → 追加「事件曆順風、可酌量擇機」

    第三維度**只 append 到 action 與 third_axis_notes**，不改 mode/icon/color/level
    （保 backward compat，已寫好的下游 UI 可零變動繼續用）。

    v19.170 持股數字下架（SSOT 合規）
    ----------------------------------
    本函式原本在各分支硬編碼「現金 30%+ / 倉位降至 50-60% / 現金 25-30% /
    現金 35%+ / 倉位 60-70%」，經 `helpers.synthesize_dual_verdict` → 「🤝 雙速合議」
    卡直接印給使用者，與 🎚️ 建議持股油門（`allocation_service.get_allocation()`，
    全站唯一持股 SSOT）互相打架。

    修法：**全部改為敘事強度詞**（明顯提高現金部位／明顯降低倉位／…），語氣強度
    與原本一一對應，但不再輸出任何競爭性百分比。

    ⚠️ 本檔為 L2 Compute（CLAUDE.md §8.2）：不得 import streamlit、不得 import L3。
    因此**刻意不在此接 allocation_service**——持股數字由 UI 層自行向 SSOT 取得，
    本層只負責「該多防守」這個純訊號判斷。
    """
    if radar_level in (None, "平靜"):
        suffix = "（短線雷達平靜確認）" if radar_level == "平靜" else ""
        _base = {
            "icon": slow_icon,
            "level": f"{slow_level}{suffix}",
            "color": slow_color,
            "action": slow_action,
            "mode": "adopt_slow",
        }
    elif radar_level == "極端警報":
        _base = {
            "icon": "🔴",
            "level": "立即減倉防守",
            "color": "#d32f2f",
            "action": (
                # v19.170:硬編碼現金百分比 → 敘事詞（原文見上方 docstring）
                f"短線急殺進行中（雷達 4+ 紅燈）→ 明顯提高現金部位、核心轉投資等級債／防守型；"
                f"慢總經 {slow_level}({slow_score:+.1f}) 暫不採信，待雷達回到警戒以下再恢復攻擊"
            ),
            "mode": "override_defense",
        }
    elif radar_level == "警報":
        if slow_score >= 5:
            _base = {
                "icon": "🟠",
                "level": "雙速分歧：降槓桿",
                "color": "#ef6c00",
                "action": (
                    f"慢總經 {slow_level}({slow_score:+.1f}) 仍多頭，但短線雷達警報 → "
                    # v19.170:硬編碼倉位百分比 → 敘事詞（原文見上方 docstring）
                    f"明顯降低倉位、暫緩定額、停利收緊；觀察 24-48h 雷達是否轉警戒"
                ),
                "mode": "downgrade_2",
            }
        elif slow_score >= -5:
            _base = {
                "icon": "🔴",
                "level": "雙線疲弱：偏空操作",
                "color": "#d84315",
                "action": (
                    f"慢總經 {slow_level}({slow_score:+.1f}) 本已疲弱，疊加短線警報 → "
                    # v19.170:硬編碼現金百分比 → 敘事詞（原文見上方 docstring）
                    f"提高現金部位、停止加碼、衛星部位獲利了結"
                ),
                "mode": "downgrade_2",
            }
        else:
            _base = {
                "icon": "🔴",
                "level": "全面防守",
                "color": "#b71c1c",
                "action": (
                    f"慢總經 {slow_level}({slow_score:+.1f}) 已悲觀，疊加短線警報 → "
                    # v19.170:硬編碼現金百分比 → 敘事詞（最強防守語氣保留）
                    f"大幅提高現金部位、核心轉投資等級債／全球均衡"
                ),
                "mode": "downgrade_2",
            }
    elif radar_level == "警戒":
        if slow_score >= 5:
            _base = {
                "icon": slow_icon,
                "level": f"{slow_level}但警戒觀察",
                "color": "#fbc02d",
                "action": (
                    f"慢總經 {slow_level}({slow_score:+.1f}) 仍主導，但雷達警戒（紅+黃 ≥4 燈）→ "
                    f"維持持倉、暫緩單筆加碼，留意雷達是否升級至警報"
                ),
                "mode": "downgrade_1",
            }
        else:
            _base = {
                "icon": "🟡",
                "level": "中性觀察",
                "color": "#f9a825",
                "action": (
                    f"慢總經 {slow_level}({slow_score:+.1f}) 疊加雷達警戒 → "
                    # v19.170:硬編碼倉位百分比 → 敘事詞（原文見上方 docstring）
                    f"分批進場、可維持既有倉位、定期定額減半"
                ),
                "mode": "downgrade_1",
            }
    else:
        # 未知雷達狀態 fallback
        _base = {
            "icon": slow_icon,
            "level": slow_level,
            "color": slow_color,
            "action": slow_action,
            "mode": "adopt_slow",
        }

    return _apply_third_axis_overlay(_base, valuation_level, event_calendar_level)


# v18.179 第三維度疊加 helper（純函式、零 IO）
def _apply_third_axis_overlay(
    base: dict,
    valuation_level: str | None,
    event_calendar_level: str | None,
) -> dict:
    """v18.179 在 dual base verdict 上 append 估值/事件曆註解；mode 等不變.

    backward compat：兩參數皆 None → 回 base + 空 third_axis_notes（不破壞既有 dict shape）。
    """
    notes: list[str] = []

    mode = base.get("mode", "adopt_slow")

    # valuation 疊加
    if valuation_level == "極貴" and mode != "override_defense":
        notes.append("估值頂部分位（極貴），建議減倉至中性")
    elif valuation_level == "便宜" and mode != "adopt_slow":
        notes.append("估值底部分位（便宜），可逐步擇機加碼")

    # event_calendar 疊加
    if event_calendar_level == "重大事件" and mode == "adopt_slow":
        notes.append("重大事件臨近，暫緩單筆加碼")
    elif event_calendar_level == "逆風" and mode == "adopt_slow":
        notes.append("事件曆逆風，留意波動放大")
    elif event_calendar_level == "順風" and mode in ("downgrade_1", "downgrade_2"):
        notes.append("事件曆順風，可酌量擇機")

    out = dict(base)
    out["third_axis_notes"] = notes
    if notes:
        out["action"] = base["action"] + " ｜ " + "、".join(notes)
    return out
