"""
exit_signals.py — 三維出場訊號綜合判斷（個股 / 個股組合共用）

三個維度（任一成立記 1 分，總分決定等級）：
  ① 利空新聞：LLM 情緒判讀（judge_news_sentiment，Gemini 由呼叫端傳入）
  ② 技術轉空：空頭排列 / 跌破季年線 / KD高檔死叉 / 週MACD翻負 / 高乖離
  ③ 籌碼倒貨：近 20 日大戶淨賣（analyze_20d_chips_from_df 回 '🔴 大戶倒貨'）

分級（命中維度數 0~3）：3→🔴強烈出場 / 2→🟠建議減碼 / 1→🟡留意 / 0→🟢清淡

本檔為純邏輯：不抓資料、不畫 UI。Gemini 呼叫沿用專案 gemini_fn 慣例（由呼叫端傳入），
新聞判讀結果以 st.cache_data 快取（TTL 6h），避免組合 tab 多檔重複打 API。
"""
from __future__ import annotations

# v18.241 E11: 月線正乖離門檻從 shared SSOT 引入
from shared.calc_helpers import calc_bias_pct  # R-CALC-3 v18.412
from shared.signal_thresholds import (
    KD_OVERBOUGHT_LEVEL,
    MA20_POSITIVE_DEVIATION_THRESHOLD_PCT,
    WK_MACD_DAYS_PER_WEEK,      # v19.110 週 MACD 標準參數組
    WK_MACD_FAST_SPAN,
    WK_MACD_MIN_WEEKS,
    WK_MACD_SIGNAL_SPAN,
    WK_MACD_SLOW_SPAN,
)

import json
import re

import pandas as pd
from shared.colors import TRAFFIC_GREEN, TRAFFIC_RED, TRAFFIC_YELLOW
from shared.ttls import TTL_6HOUR

# 命中維度數 → (圖示, 標籤, 色碼)
_LEVELS = {
    3: ('🔴', '強烈出場', TRAFFIC_RED),
    2: ('🟠', '建議減碼', '#f0883e'),
    1: ('🟡', '留意觀察', TRAFFIC_YELLOW),
    0: ('🟢', '訊號清淡', TRAFFIC_GREEN),
}


def _ma(close: pd.Series, n: int):
    if close is None or len(close) < n:
        return None
    return float(close.tail(n).mean())


def compute_macd(series, *, fast: int = 12, slow: int = 26, signal: int = 9,
                 adjust: bool = False):
    """MACD 三線純函式(B6 SSOT kernel)。回 (dif, dea, hist) 三個 pd.Series。

    DIF = EMA_fast(series) − EMA_slow(series);DEA = EMA_signal(DIF);HIST = DIF − DEA。
    - 預設 12/26/9 = 教科書標準 MACD(單一定義,免各處重寫 magic number)。
    - adjust:對齊 pandas ewm 定義。看盤軟體慣用 adjust=False(週線 exit/section);
      個股初篩 daily 沿用舊行為 adjust=True(呼叫端顯式帶)。
    """
    _s = pd.Series(series).astype(float)
    dif = _s.ewm(span=fast, adjust=adjust).mean() - _s.ewm(span=slow, adjust=adjust).mean()
    dea = dif.ewm(span=signal, adjust=adjust).mean()
    return dif, dea, dif - dea


def weekly_macd_hist(close) -> list | None:
    """日K收盤 → 每 WK_MACD_DAYS_PER_WEEK 根合成週K(尾端對齊,取組末根=週收)→
    標準週 MACD(WK_MACD_* = 12/26/9,adjust=False)柱狀 HIST list(B6 共用 helper)。

    樣本 < WK_MACD_MIN_WEEKS(35 週 = 175 交易日)→ 回 None(不足以算 26 週 EMA,§1 不臆造)。
    exit_signals 與個股「買賣時機」section 共用此一份,避免兩套週 MACD 走鐘。
    """
    if close is None:
        return None
    _c = pd.Series(close).astype(float).dropna()
    if len(_c) < WK_MACD_MIN_WEEKS * WK_MACD_DAYS_PER_WEEK:
        return None
    _n_weeks = len(_c) // WK_MACD_DAYS_PER_WEEK
    _tail = _c.tail(_n_weeks * WK_MACD_DAYS_PER_WEEK).reset_index(drop=True)
    _weekly = _tail.iloc[WK_MACD_DAYS_PER_WEEK - 1::WK_MACD_DAYS_PER_WEEK]
    if len(_weekly) < WK_MACD_MIN_WEEKS:
        return None
    _, _, _hist = compute_macd(_weekly, fast=WK_MACD_FAST_SPAN, slow=WK_MACD_SLOW_SPAN,
                               signal=WK_MACD_SIGNAL_SPAN, adjust=False)
    return _hist.tolist()


def _weekly_macd_turn_negative(close: pd.Series) -> bool:
    """每 5 根日K合成週K,標準週 MACD(12/26/9)柱由正翻負 → 中線轉弱。

    v19.110(user 核准「週 MACD 升級」,原 3/5/3 為 v19.105 標註的樣本受限
    代理):
    - **數學式**:w_t = 每 5 交易日一組的組內最後收盤(自序列尾端對齊,
      最新一組=最近 5 個交易日);DIF = EMA12(w) − EMA26(w);
      DEA = EMA9(DIF);OSC = DIF − DEA。訊號 = OSC[-2] > 0 且 OSC[-1] ≤ 0
      (柱由正翻負,語意沿用舊版)。EMA 用 adjust=False 遞迴定義,同多數
      看盤軟體 → 可與券商週 MACD 對照。
    - **樣本門檻**:≥ WK_MACD_MIN_WEEKS(35) 週 = 175 交易日;不足誠實回
      False,**不**退回 3/5/3(§1 一名一義,不混兩套模型)。
    - **順帶修掉既有缺陷**:舊版 `range(0, 30)` 取的是序列**頭端**(最舊
      30 日,docstring 卻寫「近 30 日」)→ 本版自**尾端**合成。
    - 已知限制:close 無日期索引,「每 5 根=一週」為近似;最新一組為最近
      5 個交易日,可能跨日曆週界(與券商按日曆週切的值在當週會有小差)。
    """
    try:
        osc = weekly_macd_hist(close)   # B6:週K合成 + 12/26/9 + ≥35 週 gate 共用一份
        return bool(osc) and len(osc) >= 2 and osc[-2] > 0 and osc[-1] <= 0
    except Exception as e:
        # S-MED v18.304: silent → narrow + stderr log
        import sys as _sys
        print(f'[exit_signals/_weekly_macd_turn_negative] fail: {type(e).__name__}: {e}', file=_sys.stderr)
        return False


def compute_tech_bearish(df, k=None, d=None) -> dict:
    """從 OHLC DataFrame 推導技術面空方訊號。

    df：需有 'close' 欄（high/low 非必要）。k/d：呼叫端已算好的 KD（避免重算）。
    回傳 {'bearish': bool, 'reasons': [str], 'hits': int, 'strong': bool}（既有四鍵語意不變）＋
    **加法式**可評估揭露（不影響上列四鍵、不改 bearish 判定）：
      'evaluable': {'ma5','ma20','ma60','ma240','weekly_macd': bool} —— 該子規則資料量是否足以評估（False＝**未評估**，
        不是「評完沒事」）；'failed': bool —— 函式內例外被吞（True＝partial 結果，不得視為「已評、無空訊」）。
    bearish 判定：含強訊號（空頭排列 / 週MACD翻負）或 ≥2 條警示 → 技術面明顯轉空。
    """
    out = {'bearish': False, 'reasons': [], 'hits': 0, 'strong': False,
           'evaluable': {k_: False for k_ in ('ma5', 'ma20', 'ma60', 'ma240', 'weekly_macd')}, 'failed': False}
    try:
        if df is None or len(df) < 20 or 'close' not in getattr(df, 'columns', []):
            return out
        close = df['close'].astype(float)
        p = float(close.iloc[-1])
        ma5, ma20, ma60, ma240 = (_ma(close, n) for n in (5, 20, 60, 240))
        out['evaluable'].update(ma5=ma5 is not None, ma20=ma20 is not None, ma60=ma60 is not None,
                                ma240=ma240 is not None, weekly_macd=bool(weekly_macd_hist(close)))
        reasons: list[str] = []
        strong = False

        if ma20 and ma60 and p < ma20 < ma60:
            reasons.append('空頭排列（股價<月線<季線）')
            strong = True
        elif ma60 and p < ma60:
            reasons.append('跌破季線 MA60')

        if ma240 and p < ma240:
            reasons.append('跌破年線 MA240')
        # v18.241 E11: 月線正乖離門檻從 SSOT 引入
        # R-CALC-3 v18.412:乖離率公式 SSOT(calc_bias_pct)
        _bias_ma20 = calc_bias_pct(p, ma20)
        if _bias_ma20 is not None and _bias_ma20 > MA20_POSITIVE_DEVIATION_THRESHOLD_PCT:
            reasons.append(f'月線正乖離過大 {_bias_ma20:+.0f}%')
        if ma5 and p < ma5:
            reasons.append('跌破 5MA（短線轉弱）')

        if k is not None and d is not None:
            try:
                if float(k) < float(d) and float(k) > KD_OVERBOUGHT_LEVEL:
                    reasons.append(f'KD高檔死叉 K={float(k):.0f}')  # v19.94 70→SSOT 80
            except (TypeError, ValueError):
                pass

        if _weekly_macd_turn_negative(close):
            reasons.append('週MACD翻負（中線轉弱）')
            strong = True

        out.update(bearish=(strong or len(reasons) >= 2),
                   reasons=reasons, hits=len(reasons), strong=strong)
    except Exception as e:
        # S-MED v18.304: silent → narrow + stderr log;return partial `out` (caller-safe)
        import sys as _sys
        print(f'[exit_signals/compute_tech_bearish] fail: {type(e).__name__}: {e}', file=_sys.stderr)
        out['failed'] = True
    return out


def build_news_prompt(name: str, headlines: list[str]) -> str:
    lines = '\n'.join(f'{i + 1}. {h}' for i, h in enumerate(headlines))
    return (
        f'你是台股風控分析師。以下是「{name}」近期新聞標題，請判斷整體對「持股人」的利空程度。\n'
        f'{lines}\n\n'
        '只輸出 JSON（不要任何多餘文字、不要 markdown）：\n'
        '{"label":"利空或中性或利多","confidence":0到100的整數,"reason":"30字內中文理由"}\n'
        '判斷原則：只有實質衝擊營運或股價的負面消息（財報衰退、訂單流失、裁罰、利空政策、'
        '法人調降目標價、重大意外或弊案）才算「利空」；一般中性報導、活動、正面消息勿誤判為利空。'
    )


def parse_news_sentiment(raw: str) -> dict:
    """解析 Gemini 回覆為 {label, confidence, reason, ok}。沿用專案 _extract_json 清洗慣例。"""
    try:
        text = re.sub(r'```json|```', '', raw or '').strip()
        m = re.search(r'\{[\s\S]*\}', text)
        if not m:
            return {'label': '中性', 'confidence': 0, 'reason': '無法解析 AI 回覆', 'ok': False}
        d = json.loads(m.group(0))
        label = str(d.get('label', '中性')).strip()
        if label not in ('利空', '中性', '利多'):
            label = '中性'
        try:
            conf = int(float(d.get('confidence', 0)))
        except (TypeError, ValueError):
            conf = 0
        return {'label': label, 'confidence': max(0, min(100, conf)),
                'reason': str(d.get('reason', ''))[:60], 'ok': True}
    except Exception as e:
        return {'label': '中性', 'confidence': 0, 'reason': f'解析失敗：{e}', 'ok': False}


def judge_news_sentiment(_gemini_call, name: str, headlines) -> dict:
    """組 prompt → 呼叫 Gemini → 解析。Gemini 失效時回中性（不阻斷流程）。"""
    items = [h for h in (headlines or []) if h][:8]
    if not items:
        return {'label': '中性', 'confidence': 0, 'reason': '無近期新聞', 'ok': False}
    raw = _gemini_call(build_news_prompt(name, items), max_tokens=256)
    if not raw or str(raw).startswith('⚠️'):
        return {'label': '中性', 'confidence': 0, 'reason': str(raw or 'AI 無回覆')[:60], 'ok': False}
    return parse_news_sentiment(raw)


def _build_cached_judge():
    """以 st.cache_data 包裝新聞判讀（TTL 6h）；無 streamlit 環境（如單元測試）則退回未快取版。"""
    try:
        import streamlit as st
    except Exception:
        return None

    @st.cache_data(ttl=TTL_6HOUR, show_spinner=False)
    def _cached(_gemini_call, sid: str, name: str, headlines_key: tuple) -> dict:
        return judge_news_sentiment(_gemini_call, name, list(headlines_key))

    return _cached


_CACHED_JUDGE = _build_cached_judge()


def judge_news_sentiment_cached(_gemini_call, sid: str, name: str, headlines) -> dict:
    """快取版新聞判讀；key=股號+標題（gemini_call 以底線前綴排除於 hash 外）。"""
    key = tuple(h for h in (headlines or []) if h)[:8]
    if _CACHED_JUDGE is not None:
        return _CACHED_JUDGE(_gemini_call, sid, name, key)
    return judge_news_sentiment(_gemini_call, name, list(key))


def evaluate_exit_signals(tech: dict | None = None, chip_signal: str = '',
                          news: dict | None = None,
                          news_conf_threshold: int = 50) -> dict:
    """三維綜合判斷。

    tech：compute_tech_bearish 回傳（None=未提供）。
    chip_signal：analyze_20d_chips_from_df 的 'signal' 字串。
    news：judge_news_sentiment 回傳（None=尚未掃描，例如組合 tab 未按掃描鈕）。
    回傳 {score, icon, label, color, dims:[(名稱,命中,說明)], hit_names, headline}。
    """
    news_hit = bool(news) and news.get('label') == '利空' \
        and int(news.get('confidence', 0)) >= news_conf_threshold
    if news_hit:
        news_desc = f"利空（信心 {news.get('confidence')}）：{news.get('reason', '')}"
    elif news:
        news_desc = f"{news.get('label', '中性')}：{news.get('reason', '')}"
    else:
        news_desc = '未掃描'

    tech_hit = bool(tech) and tech.get('bearish')
    tech_desc = '、'.join(tech.get('reasons', [])) if tech and tech.get('reasons') else '—'

    chip_hit = '大戶倒貨' in (chip_signal or '')
    chip_desc = chip_signal or '—'

    dims = [
        ('利空新聞', news_hit, news_desc),
        ('技術轉空', tech_hit, tech_desc),
        ('籌碼倒貨', chip_hit, chip_desc),
    ]
    score = sum(1 for _, hit, _ in dims if hit)
    icon, label, color = _LEVELS[score]
    hit_names = [n for n, hit, _ in dims if hit]
    headline = f'{icon} {label}'
    headline += f'（{score}/3 維轉空：{"＋".join(hit_names)}）' if score else '（三維未轉空）'
    return {'score': score, 'icon': icon, 'label': label, 'color': color,
            'dims': dims, 'hit_names': hit_names, 'headline': headline}
