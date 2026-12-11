"""
macro_alert.py — 總經數據自動警示模組 v1.1
L1 資料層：監控 VIX / CPI / 10Y 殖利率 / DXY / PCR 等總經指標
閾值觸發時產生三色分級警示（🔴 紅 / 🟡 黃 / 🟢 綠）

Step 1：規則引擎（純函式，零外部依賴）
Step 2：資料擷取 fetch_macro_snapshot()  ← v1.1 改走 NAS proxy via macro_core
（原 Step 3 UI 渲染 render_macro_alerts 已於 v19.159 團隊稽核搬至 L4
  src/ui/render/macro_ui_components.py — L1 資料層不留 render 職責。）
"""
from __future__ import annotations
from shared.ttls import TTL_30MIN

try:
    from src.config import MACRO_ALERT_RULES
except ImportError:
    MACRO_ALERT_RULES = []   # fallback，允許不依賴 config 獨立測試

# ── NAS Proxy 遷移：所有 yfinance 抓取改走 macro_core.fetch_yf_latest ──
from src.data.macro.macro_core import fetch_yf_latest as _macro_core_yf_latest
from shared.fail_cooldown import CachedFailure as _CachedFailure  # D2-f3 2026-09-28
from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none  # 批 Z13(Q-r8b ②)
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


# ── Streamlit 快取工具（非 Streamlit 環境自動退化為無快取）──────────
def _safe_cache(**kwargs):
    """
    在 Streamlit 環境回傳 st.cache_data 裝飾器；
    pytest / CLI 環境回傳恆等函式，讓測試不依賴 streamlit。
    """
    try:
        import streamlit as st
        return st.cache_data(**kwargs)
    except Exception:
        return lambda f: f


# ══════════════════════════════════════════════════════════════
# 內部工具函式（無副作用）
# ══════════════════════════════════════════════════════════════

def _classify_level(value: float, rule: dict) -> str:
    """
    依規則判定指標嚴重等級。

    支援雙向閾值：
      - red_above / yellow_above  高值危險（VIX / CPI / 殖利率 / DXY）
      - red_below / yellow_below  低值危險（PCR 過度樂觀端）
    高危門檻優先於黃色門檻，高端門檻優先於低端門檻。

    Returns
    -------
    'red' | 'yellow' | 'green'
    """
    red_above    = rule.get('red_above')
    yellow_above = rule.get('yellow_above')
    red_below    = rule.get('red_below')
    yellow_below = rule.get('yellow_below')

    if red_above is not None and value > red_above:
        return 'red'
    if red_below is not None and value < red_below:
        return 'red'
    if yellow_above is not None and value > yellow_above:
        return 'yellow'
    if yellow_below is not None and value < yellow_below:
        return 'yellow'
    return 'green'


def _format_message(value: float, rule: dict, level: str) -> str:
    """
    組合人可讀的警示說明文字。
    """
    label        = rule['label']
    unit         = rule.get('unit', '')
    val_str      = f"{value:.2f}{unit}"
    red_above    = rule.get('red_above')
    yellow_above = rule.get('yellow_above')
    red_below    = rule.get('red_below')
    yellow_below = rule.get('yellow_below')

    if level == 'red':
        if red_above is not None and value > red_above:
            return (f"{label} {val_str} 突破警戒上限（> {red_above}{unit}），"
                    f"高風險，建議降低部位")
        if red_below is not None and value < red_below:
            return (f"{label} {val_str} 跌破警戒下限（< {red_below}{unit}），"
                    f"市場過度樂觀，注意反轉風險")
    elif level == 'yellow':
        if yellow_above is not None and value > yellow_above:
            return (f"{label} {val_str} 進入觀察區（> {yellow_above}{unit}），"
                    f"謹慎持倉")
        if yellow_below is not None and value < yellow_below:
            return (f"{label} {val_str} 偏低（< {yellow_below}{unit}），"
                    f"情緒偏樂觀，持續觀察")
    else:
        return f"{label} {val_str} 位於正常區間"

    return f"{label} {val_str}"   # 防禦性 fallback


# ══════════════════════════════════════════════════════════════
# 公開 API — Step 1 純函式
# ══════════════════════════════════════════════════════════════

def check_macro_alerts(snapshot: dict) -> list[dict]:
    """
    總經指標閾值警示引擎（純函式）。

    Parameters
    ----------
    snapshot : dict
        各指標當前值，key 對應 MACRO_ALERT_RULES 中的 'key' 欄位。
        例：
            {
                'vix':   28.3,
                'cpi':   3.1,
                'us10y': 4.5,
                'dxy':   104.2,
                'pcr':   1.1,
            }
        值為 None 或 key 缺失代表資料不可用，略過該指標（不納入輸出）。

    Returns
    -------
    list[dict]
        每個有效指標對應一筆 alert dict（含 green 狀態，讓 UI 可顯示完整看板）：
        {
            'key'    : str   — 指標識別符（例 'vix'）
            'label'  : str   — 顯示名稱（例 'VIX 恐慌指數'）
            'unit'   : str   — 單位（'%' 或 ''）
            'value'  : float — 當前數值
            'level'  : str   — 'red' | 'yellow' | 'green'
            'emoji'  : str   — '🔴' | '🟡' | '🟢'
            'message': str   — 完整警示說明（供 UI tooltip 或展開詳情使用）
        }
    """
    _EMOJI = {'red': '🔴', 'yellow': '🟡', 'green': '🟢'}
    alerts: list[dict] = []

    for rule in MACRO_ALERT_RULES:
        key = rule['key']
        raw = snapshot.get(key)
        if raw is None:
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue

        level = _classify_level(value, rule)
        alerts.append({
            'key':     key,
            'label':   rule['label'],
            'unit':    rule.get('unit', ''),
            'value':   value,
            'level':   level,
            'emoji':   _EMOJI[level],
            'message': _format_message(value, rule, level),
        })

    return alerts


def alert_summary(alerts: list[dict]) -> dict:
    """
    彙總警示清單，計算紅/黃/綠數量與整體最高風險等級。

    Parameters
    ----------
    alerts : list[dict]
        check_macro_alerts() 的回傳值。

    Returns
    -------
    dict
        {
            'red_count'     : int,
            'yellow_count'  : int,
            'green_count'   : int,
            'total'         : int,
            'overall'       : 'red' | 'yellow' | 'green',
            'overall_emoji' : str,
        }
    """
    _EMOJI = {'red': '🔴', 'yellow': '🟡', 'green': '🟢'}
    red    = sum(1 for a in alerts if a['level'] == 'red')
    yellow = sum(1 for a in alerts if a['level'] == 'yellow')
    green  = sum(1 for a in alerts if a['level'] == 'green')
    overall = 'red' if red > 0 else ('yellow' if yellow > 0 else 'green')
    return {
        'red_count':    red,
        'yellow_count': yellow,
        'green_count':  green,
        'total':        red + yellow + green,
        'overall':      overall,
        'overall_emoji': _EMOJI[overall],
    }


# ══════════════════════════════════════════════════════════════
# Step 2 — 資料擷取適配器
# ══════════════════════════════════════════════════════════════

class _YfLatestIncomplete(_CachedFailure):
    """`_yf_latest` 結果含抓不到的檔(值為 None)時專用(D2-f3 2026-09-28,§1.A-3(a))。

    `st.cache_data` 不快取例外 → 含 None 的結果不會被凍成 30 分鐘;`fetch_macro_snapshot`
    只接住本類別,取 `.payload`(＝修前 `_yf_latest` 會回傳的同一個 dict)。刻意用私有子類別、
    不直接接 `CachedFailure`(同 rs_leader_service D2-f1 的理由):別的模組的 `CachedFailure`
    若從下層漏出來,不會在這裡被誤當成 {ticker: 值} 使用。
    """


@_safe_cache(ttl=TTL_30MIN, show_spinner=False)
def _yf_latest(tickers: tuple) -> dict:
    """
    [NAS Proxy 遷移 v1.1] 抓 tickers 最新收盤(走 NAS 中繼站)。

    舊版透過 yfinance.Ticker.history() 直連,雲端 IP 易被 Yahoo 限流;
    現在委派給 macro_core.fetch_yf_latest(),經 proxy_helper.fetch_url
    打 Yahoo Chart REST API,取得台灣 IP 出口。

    Parameters
    ----------
    tickers : tuple of str
        Yahoo Finance 代碼,使用 tuple 以支援 st.cache_data 雜湊。
        例:('^TNX', 'DX-Y.NYB', '^VIX')

    Returns
    -------
    dict  { ticker: float | None }
        取不到資料的 ticker 值為 None。
        D2-f3(2026-09-28):只要有任一檔取不到,**不回傳而是拋** `_YfLatestIncomplete`
        (`.payload` 即上述 dict,內容不變)→ 不入本層快取;全部取到才正常回傳、照舊快取。

    Note
    ----
    雙層快取:本層 streamlit 1800s + proxy_helper 內部 300s URL Storm Shield。
    D2-f3:含 None 的結果不入本層快取;下次呼叫重算時不會轟炸上游 —— 已取到的檔命中
    L1 `macro_core._fetch_yf_close_base` 的 1hr 成功快取,抓不到的檔落在同一層的失敗退避
    (`FAIL_COOLDOWN_SEC` 秒內不重打)。
    """
    out = _macro_core_yf_latest(tickers)
    # 批 Z13(Q-r8b ②):^VIX ≤ 0／> VIX_FETCH_MAX 當抓不到 → 走下方既有「不入快取」出口。
    if out.get('^VIX') is not None and vix_value_or_none(out['^VIX'], upper=VIX_FETCH_MAX) is None:
        print(f"[MacroAlert] ❌ ^VIX={out['^VIX']!r} ≤0/>{VIX_FETCH_MAX},當抓取失敗")
        out['^VIX'] = None
    # D2-f3(§1.A-3(a)「只快取成功結果」):修前含 None 的結果也被快取 30 分鐘 —— 上游恢復後
    # 同參數呼叫仍回 None、上游 0 次呼叫,v1 總經頁 10Y／DXY 門檻警示最長悄悄消失 30 分鐘。
    if any(out.get(t) is None for t in tickers):
        raise _YfLatestIncomplete(out)
    return out


def fetch_macro_snapshot(
    session_macro: dict | None = None,
    session_li=None,
    session_m1b2: dict | None = None,
) -> dict:
    """
    整合 session_state 快取資料與 yfinance，組建各指標當前快照。

    優先順序：session_state 已計算值 > yfinance 即時抓取
    （避免重複呼叫 API；僅補抓 session_state 尚未涵蓋的 us10y / dxy）

    Parameters
    ----------
    session_macro : dict | None
        st.session_state.get('macro_info')
        含 vix={'current': float, ...} 與 us_core_cpi={'yoy': float}
    session_li : pd.DataFrame | None
        st.session_state.get('li_latest')
        含 '選PCR' 欄位（台指選擇權 Put/Call Ratio）
    session_m1b2 : dict | None
        st.session_state.get('m1b_m2_info')
        含 m1b_yoy / m2_yoy（保留供未來擴充，當前不映射至 snapshot）

    Returns
    -------
    dict
        {
            'vix'  : float | None  — VIX 恐慌指數
            'cpi'  : float | None  — US Core CPI YoY (%)
            'us10y': float | None  — 美債 10Y 殖利率 (%)
            'dxy'  : float | None  — 美元指數
            'pcr'  : float | None  — 台指選擇權 Put/Call Ratio
        }
        值為 None 代表該指標資料不可用（不影響其他指標的警示計算）。
    """
    snap: dict = {}

    # ── ① VIX：優先讀 session_state['macro_info']['vix']['current'] ──
    _vix_ss = (session_macro or {}).get('vix') or {}
    if _vix_ss.get('current') is not None:
        try:
            snap['vix'] = float(_vix_ss['current'])
        except (TypeError, ValueError):
            pass

    # ── ② CPI YoY：session_state['macro_info']['us_core_cpi']['yoy'] ──
    _cpi_ss = (session_macro or {}).get('us_core_cpi') or {}
    if _cpi_ss.get('yoy') is not None:
        try:
            snap['cpi'] = float(_cpi_ss['yoy'])
        except (TypeError, ValueError):
            pass

    # ── ③ PCR：session_state['li_latest'].iloc[-1]['選PCR'] ──────────
    # v18.183 scale normalize：leading_indicators.py 寫入 '選PCR' 時 ×100 轉百分比
    # （50-200 區間，UI 卡片直接顯示用），但 config.py PCR threshold 採標準 PCR ratio
    # (0.5-2.0)；此處 > PCR_PERCENT_SCALE_MIN 視為百分比 scale 回除以 100 對齊。
    # 修 v18.182 前 PCR=126.80 觸發 >1.5 紅警示的假陽性 bug。
    # v19.178：判別線原為 inline `> 10`，抽至 shared.signal_thresholds.PCR_PERCENT_SCALE_MIN
    #          （§3.3；section_news_ai 的 AI context 需用同一條線，避免兩處各寫一個）。
    #          **數值未變**（10.0），行為零位移。
    if session_li is not None:
        try:
            from shared.signal_thresholds import PCR_PERCENT_SCALE_MIN
            if not session_li.empty and '選PCR' in session_li.columns:
                _pcr_raw = session_li.iloc[-1].get('選PCR')
                if _pcr_raw is not None and str(_pcr_raw) not in ('', 'nan', '-'):
                    _pcr_val = float(_pcr_raw)
                    snap['pcr'] = (_pcr_val / 100 if _pcr_val > PCR_PERCENT_SCALE_MIN
                                   else _pcr_val)
        except Exception:
            pass

    # ── ④ yfinance：us10y / dxy 必抓；vix 若 ①未命中則補抓 ──────────
    _need_yf: list[str] = ['^TNX', 'DX-Y.NYB']
    if 'vix' not in snap:
        _need_yf.append('^VIX')

    try:
        try:
            _yf_data = _yf_latest(tuple(_need_yf))
        except _YfLatestIncomplete as _yf_inc:
            _yf_data = _yf_inc.payload   # D2-f3:含抓不到的檔 → 這一份沒進快取;內容同修前
        if _yf_data.get('^TNX') is not None:
            snap['us10y'] = _yf_data['^TNX']
        if _yf_data.get('DX-Y.NYB') is not None:
            snap['dxy'] = _yf_data['DX-Y.NYB']
        if 'vix' not in snap and _yf_data.get('^VIX') is not None:
            snap['vix'] = _yf_data['^VIX']
    except Exception as e:
        print(f'[MacroAlert] yfinance 批次抓取失敗: {scrub_secrets(str(e))}')

    # S-PROV-1 P0 v18.434:snap dict 補 source/fetched_at(§2.2)。
    # session_state 命中 vs yfinance 補抓並存,用 source 標籤註明聚合策略。
    try:
        import pandas as _pd_ma_prov
        snap['source'] = 'macro_alert:fetch_macro_snapshot(session+yfinance)'
        snap['fetched_at'] = _pd_ma_prov.Timestamp.now('UTC').isoformat()
    except Exception:
        pass

    return snap
