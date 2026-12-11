"""
ETF 計算層（calc layer）
從 etf_dashboard.py 抽出的純計算函式：殖利率 / 總報酬 / 折溢價 / 風險指標 / 同儕排名 / 戰情室列計算
依賴：etf_fetch（單向；calc 永遠不依賴 render）。
"""
import sys  # v18.339 PR-J3 S-MED 真高風險:silent except 改 stderr log

# §8.2.A EX-CACHE-1 v18.422:條件 import streamlit + 無 UI 呼叫 fallback。
# 本檔僅用 @st.cache_data 裝飾器(L37 / L563 / L833),無 st.session_state /
# st.error / st.markdown 等真 UI 呼叫 → 對齊 P2-EX v18.393 letter compliant 標準。
try:
    import streamlit as st
except ImportError:
    class _NoOpST:
        @staticmethod
        def cache_data(*args, **kwargs):
            if args and callable(args[0]):
                return args[0]
            return lambda f: f
        cache_resource = cache_data
    st = _NoOpST()  # noqa
import math  # v19.167 效率前緣:sqrt / isfinite(§4.3 浮點容差比較用 math.isclose)
import numpy as np  # v19.167 效率前緣:Dirichlet 取樣 + 向量化 wᵀΣw(§8.2:numpy 非 I/O,L2 允許)
import pandas as pd
# v18.358 PR-R1 §8.2 A7 修:原 `import yfinance as yf` 為 L2 違規(L2 不得 HTTP I/O)。
# yfinance 唯一用途(compute_etf_peer_ranking L587)已抽至 etf_fetch.fetch_etf_peer_history(L1)。
from datetime import date, timedelta

from src.data.etf import (
    fetch_etf_price, fetch_etf_dividends, fetch_etf_info,
    fetch_etf_nav_history, fetch_etf_official_premium, _get_etf_launch_price,
)
from src.compute.etf.etf_helpers import (
    calc_sigma_metrics,           # v18.334 PR-H2:σ 計算 SSOT
    classify_etf_quick_sigma,     # v18.335 PR-H3:⚡短線 σ 分級 SSOT
)
from shared.calc_helpers import calc_bias_pct, calc_premium_discount_pct  # C1/D4:乖離率+折溢價 SSOT
from shared.ttls import TTL_15MIN, TTL_1HOUR
# Phase 2 Batch 5a v18.428:停損 0.92 → 1 - STOP_LOSS_PCT(0.08) SSOT(config.py:19)
from src.config import STOP_LOSS_PCT
# v18.241 E8+E9: 抽 inline magic 到 shared SSOT
# v18.442:ACTIVE_ETF_PREMIUM_MAX_PCT 直引移除 — 折溢價上限改由 etf_helpers.etf_premium_sanity_max
#         (主/被動分流)內部引 SSOT,見 calc_premium_discount。
from shared.signal_thresholds import (
    EFFICIENT_FRONTIER_MIN_COMMON_DAYS,  # v19.167 效率前緣:共同日下限 SSOT
    EFFICIENT_FRONTIER_N_BINS,           # v19.167 效率前緣:前緣分箱數 SSOT
    EFFICIENT_FRONTIER_N_SIM,            # v19.167 效率前緣:蒙地卡羅樣本數 SSOT
    EFFICIENT_FRONTIER_SEED,             # v19.167 效率前緣:RNG 種子 SSOT(§5 可重現)
    ETF_AUM_FAIR_YI,
    ETF_AUM_LOW_YI,
    ETF_AVG_VOL_20D_FAIR_LOTS,
    ETF_AVG_VOL_20D_LOW_LOTS,
    # v18.335 PR-H3:ETF_QUICK_SIGMA_* 5 個由 classify_etf_quick_sigma 內部消費,移除 etf_calc 直引
    ETF_SHARPE_RF_FALLBACK_PCT,  # v19.106 ⑨:夏普 rf fallback(原 inline 5.33)
    # ETF_UP_DOWN_DAYS_THRESHOLD 已隨燈號判定下沉
    # asset_lag.classify_lag_verdict(§3.3 SSOT 去重),etf_calc 不再直引。
    ETF_VCP_MIN_DAYS,
    TRADING_DAYS_PER_YEAR,
)

# ── v19.106 ⑨:夏普無風險利率動態化(對齊 Fund repo fund_service._RF_ANNUAL pattern)──
# L2 純函式層不做 I/O(§8.2):即時 FEDFUNDS 由 L3 etf_grp_compare_service 抓取後
# 經 setter 注入;未注入(FRED 全斷/測試環境)時維持 SSOT fallback = 原行為零位移。
_RF_PCT: float = ETF_SHARPE_RF_FALLBACK_PCT


def set_risk_free_rate_pct(rf_pct: float) -> None:
    """注入即時無風險利率(單位:% 年化,如 FEDFUNDS 4.33)。

    由 L3 service 於抓到 FRED FEDFUNDS 後呼叫;非法值(負/NaN/非數)拒收並
    log(§1 不腦補),維持現值。
    """
    global _RF_PCT
    try:
        _v = float(rf_pct)
    except (TypeError, ValueError):
        print(f'[etf_calc] set_risk_free_rate_pct 拒收非數值: {rf_pct!r}', file=sys.stderr)
        return
    if not (0.0 <= _v < 25.0):   # 年化 % 合理帶(§3.2 精神;25% 上限防單位誤傳 ratio×100)
        print(f'[etf_calc] set_risk_free_rate_pct 拒收越界值: {_v}', file=sys.stderr)
        return
    _RF_PCT = _v


def get_risk_free_rate_pct() -> float:
    """目前生效的無風險利率(% 年化)— UI 顯示 / 測試用 accessor。"""
    return _RF_PCT


@st.cache_data(ttl=TTL_15MIN, max_entries=50, show_spinner=False)
def _compute_etf_warroom_row(ticker: str, name: str, role: str) -> dict:
    """ETF 追蹤戰情室單列健檢計算（核心/衛星依 role 分流燈號邏輯）。

    核心資產（穩領息）燈號 → 「健康燈號」欄位：
        🔴 賺息賠本（總報酬 < 殖利率）→ 考慮換股
        🟡 趨勢轉弱（跌破 MA60）
        🟢 體質健康（總報酬 ≥ 殖利率 且 站上 MA60）
        其他附帶警示：條件 B 破發 / 條件 C 溢價>1% 加註於燈號文字

    衛星資產（賺價差，跌了就買 σ 分級）燈號 → 「σ位階」欄位：
        🟢🟢🟢 股災價（< MA20-3σ）→ 大買 50%
        🟢🟢   超跌價（< MA20-2σ）→ 買 30%
        🟢     便宜價（< MA20-1σ）→ 小買 20%
        ⚪     中性區（MA20-1σ ~ MA20+1.5σ）
        🟠     偏高（≥ MA20+1.5σ）→ 不追高
        🔴     準備停利（≥ MA20+2σ）

    回傳欄位：
        代號 / 名稱 / 類型 / 市價 / 折溢價% / 年化配息率% / 1年含息報酬% /
        距月線% / 距季線% / σ位階 / 走勢（30日）/ 健康燈號 / 動作建議
    """
    _empty = {
        '代號': ticker, '名稱': name, '類型': role,
        '市價': None, '折溢價%': None, '年化配息率%': None,
        '1年含息報酬%': None, '距月線%': None, '距季線%': None,
        'σ位階': None, '走勢': [], '健康燈號': '⚪ 資料不足', '動作建議': '—',
    }
    try:
        df = fetch_etf_price(ticker, period='1y')
        if df.empty or 'Close' not in df.columns:
            return _empty
        divs = fetch_etf_dividends(ticker)
        info = fetch_etf_info(ticker)

        _cur = float(df['Close'].iloc[-1])
        # P3-A(v19.199):require_full_period=True 對齊 etf_tab_single / build_etf_score_row。
        #   原預設 False → 上市未滿 1 年 ETF 把「上市至今報酬」誤當 1Y(00981A 曾顯示 212%),
        #   虛高報酬 >> 殖利率 → 核心「賺息賠本」邏輯判假🟢綠燈;同檔單/多檔頁則判資料不足。
        _ttl = calc_total_return_1y(df, require_full_period=True)
        _yld = calc_current_yield(df, divs)
        _prem = calc_premium_discount(info, df, ticker)
        _prem_pct = _prem.get('premium_pct') if isinstance(_prem, dict) else None

        # 均線 & 乖離
        # v18.334 PR-H2:σ 統計指標 SSOT(etf_helpers.calc_sigma_metrics)
        _sig = calc_sigma_metrics(df, window=TRADING_DAYS_PER_YEAR)
        _ma20v = _sig['ma20']
        _ma60v = _sig['ma60']
        _bias20 = calc_bias_pct(_cur, _ma20v, decimals=2)
        _bias60 = calc_bias_pct(_cur, _ma60v, decimals=2)

        # ⚡ 短線 σ 位階(v18.335 PR-H3:抽至 etf_helpers.classify_etf_quick_sigma SSOT)
        # 與 etf_tab_single.py「📅 長線 σ」為不同時間尺度,文案前綴消歧義。
        _sigma_label, _sigma_action, _sigma_emoji = None, None, None
        _qsig = classify_etf_quick_sigma(_cur, _ma20v, _sig['std_price'])
        if _qsig is not None:
            _sigma_emoji, _sigma_label, _sigma_action = _qsig

        # 30 日 sparkline
        _spark = [float(x) for x in df['Close'].tail(30).tolist()]

        # ── 燈號分流：核心 vs 衛星 ──────────────────────────────
        _is_core = (role == '核心')
        _is_sat = (role == '衛星')

        if _is_core:
            # 核心：總報酬 vs 殖利率 + MA60 趨勢
            _below_ma60 = (_ma60v is not None and _cur < _ma60v)
            _has_yld = _yld and _yld > 0
            _extra = []
            # 條件 B 破發
            _lp = _get_etf_launch_price(ticker, df)
            if _lp and _cur < _lp:
                _extra.append(f'破發(<{_lp:.1f})')
            # 條件 C 溢價
            if _prem_pct is not None and _prem_pct > 1:
                _extra.append(f'溢價過高({_prem_pct:+.2f}%)')
            elif _prem_pct is not None and _prem_pct < 0:
                _extra.append(f'折價({_prem_pct:+.2f}%)')

            if _ttl is None:
                # P3-A:年輕 ETF(不足 1 年)→ 年報酬不可信 → 不判賺息賠本(§1 不假綠)
                _lamp = '⚪ 資料不足（上市未滿 1 年，年報酬不可信）'
                _action_hint = '待滿 1 年再評估'
            elif _has_yld and _ttl < _yld:
                _lamp = f'🔴 賺息賠本({_ttl:.1f}%<{_yld:.1f}%)→考慮換股'
                _action_hint = '考慮換股（核心紀律不容侵蝕本金）'
            elif _below_ma60:
                _lamp = f'🟡 趨勢轉弱（跌破 MA60 {_ma60v:.2f}）'
                _action_hint = '觀察均線止跌；不加碼'
            elif _has_yld:
                _lamp = f'🟢 體質健康（{_ttl:.1f}% ≥ {_yld:.1f}%）'
                _action_hint = '正常續抱領息'
            else:
                _lamp = '🟡 中性持有（無配息資料）'
                _action_hint = '觀察'
            if _extra:
                _lamp += ' ｜ ' + ' / '.join(_extra)

        elif _is_sat:
            # 衛星：直接拿 σ 位階當燈號
            if _sigma_emoji:
                _lamp = f'{_sigma_emoji} {_sigma_label}'
                _action_hint = _sigma_action or '—'
            else:
                _lamp = '⚪ σ 資料不足'
                _action_hint = '—'

        else:
            # 其他角色：保留舊邏輯精簡版
            _warns = []
            if _yld and _yld > 0 and _ttl is not None and _ttl < _yld:
                _warns.append('賺息賠本')
            if _prem_pct is not None and _prem_pct > 1:
                _warns.append(f'溢價{_prem_pct:+.2f}%')
            _lamp = ('🔴 ' + ' ｜ '.join(_warns)) if _warns else '🟡 中性持有'
            _action_hint = '—'

        return {
            '代號': ticker, '名稱': name, '類型': role,
            '市價': round(_cur, 2),
            '折溢價%': (round(_prem_pct, 2) if _prem_pct is not None else None),
            '年化配息率%': (round(_yld, 2) if _yld else None),
            '1年含息報酬%': (round(_ttl, 2) if _ttl is not None else None),
            '距月線%': _bias20,
            '距季線%': _bias60,
            'σ位階': (f'{_sigma_emoji} {_sigma_label}' if _sigma_emoji else None),
            '走勢': _spark,
            '健康燈號': _lamp,
            '動作建議': _action_hint,
        }
    except Exception as e:
        print(f'[warroom/{ticker}] {type(e).__name__}: {e}')
        _empty['健康燈號'] = f'⚪ 計算失敗：{type(e).__name__}'
        return _empty


def calc_current_yield(df: pd.DataFrame, divs: pd.Series) -> float:
    """近12個月現金殖利率(%)"""
    if df.empty or divs.empty:
        return 0.0
    try:
        cutoff = df.index[-1] - timedelta(days=365)
        _didx = divs.index.tz_localize(None) if divs.index.tz is not None else divs.index
        annual_div = float(divs[_didx >= cutoff].sum())
        price = float(df['Close'].iloc[-1])
        return round(annual_div / price * 100, 2) if price > 0 else 0.0
    except Exception as _e:
        print(f'[calc_current_yield] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return 0.0


def calc_total_return_1y(df: pd.DataFrame, *,
                          require_full_period: bool = False) -> float | None:
    """近1年含息總報酬率(%)。「含息」來自還原價,**不是**再加一次現金配息。

    ⚠️ 2026-08-25 修 production bug:原式 `(p_end - p_start + div_sum) / p_start`
    把同一筆息算了兩次。`df['Close']` 一路來自 `etf_fetch._fetch_etf_price_max` 的
    `yf.Ticker(t).history(period='max', auto_adjust=True)` —— **已還原權息**
    (除息日以前的歷史價被往回調降),所以 `(p_end - p_start) / p_start` 本身
    就已經是含息總報酬(配息再投入口徑);再加 `Ticker(t).dividends` 的現金配息
    = 重複計入。**後人請勿再把配息加回來。** 同源正解見
    `dividend_station.total_return_pct`(docstring 亦註明「用還原價 → 已含息」)。

    修正前的代數後果(r = 真實總報酬,y = 殖利率,兩者分母同為最新收盤價
    —— 還原價最後一列不調整,故 calc_current_yield 的分母 = p_end):
        畫面值 = r + y(1 + r)
        「賺息賠本」判定式 `畫面值 < y` ⟺ r(1 + y) < 0 ⟺ **r < 0**
    殖利率被代數消掉 → 那盞紅燈實際問的是「總報酬是不是負的」,而 UI 寫的是
    「總報酬 < 殖利率」;那句話從來沒有被執行過。修正後判定式才真的等於 UI 那句。

    ⚠️ 同次移除第 2 位參數 `divs`(正確算式用不到,留著等於邀請後人加回來,
    §8.1 step 6「用不到的抽象先不做」);`require_full_period` 一併改
    keyword-only —— 漏改的舊呼叫端 `f(df, divs)` 會當場 TypeError(§1 Fail Loud),
    而不是把 Series 綁到旗標後被 `except Exception` 吞成 0.0。

    v18.454:require_full_period=True 時,若 df_1y 實際資料跨度不足 365 天的
    90%(如年輕 ETF 上市未滿 1 年),回傳 None(§1 寧缺勿假)。根因與
    calc_cagr 的 expected_years 同源:len(df_1y)>=2 只保證「有資料」,不保證
    「真的橫跨 1 年」——年輕 ETF 全部歷史都落在 365 天窗內,p_start 其實是
    上市首日價(常為低價)而非 365 天前的價格,算出的百分比因此虛高
    (production bug:00981A 上市 13 個月卻顯示「1Y累積 212%」)。
    預設 False 維持既有呼叫端行為不變。
    """
    if df.empty:
        return 0.0
    try:
        cutoff = df.index[-1] - timedelta(days=365)
        df_1y = df[df.index >= cutoff]
        if len(df_1y) < 2:
            return 0.0
        if require_full_period:
            _span_days = (df_1y.index[-1] - df_1y.index[0]).days
            if _span_days < 365 * 0.9:
                return None
        p_start = float(df_1y['Close'].iloc[0])
        p_end   = float(df_1y['Close'].iloc[-1])
        # 還原價序列 → 價差本身已含息;此處**不可**再加 div_sum(理由見 docstring)
        return round((p_end - p_start) / p_start * 100, 2)
    except Exception as _e:
        print(f'[calc_total_return_1y] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return 0.0


def calc_avg_yield(df: pd.DataFrame, divs: pd.Series, years: int = 5,
                    require_full_years: bool = False) -> float | None:
    """近N年平均殖利率（7% 殖利率估值法的分母來源）。

    v19.174 去識別化：原標題帶人名，改為方法論描述。

    require_full_years=True 時,若實際有效年度桶數 < years(如年輕 ETF 只上市 1 年,
    5 個年度桶只有 1 桶有資料),回傳 None(§1 寧缺勿假),避免把「1 年均殖」誤標為
    「N 年均殖」顯示給使用者(production bug:00981A 上市 <1 年卻顯示「5Y均殖%」)。
    預設 False 維持既有呼叫端行為不變。
    """
    if df.empty or divs.empty:
        return 0.0
    try:
        now = df.index[-1]
        _didx = divs.index.tz_localize(None) if divs.index.tz is not None else divs.index
        result = []
        for y in range(years):
            y_start = now - timedelta(days=365 * (y + 1))
            y_end   = now - timedelta(days=365 * y)
            y_div   = float(divs[(_didx >= y_start) & (_didx < y_end)].sum())
            df_y    = df[(df.index >= y_start) & (df.index < y_end)]
            if df_y.empty or y_div <= 0:
                continue
            avg_p = float(df_y['Close'].mean())
            if avg_p > 0:
                result.append(y_div / avg_p * 100)
        if require_full_years and len(result) < years:
            return None
        return round(sum(result) / len(result), 2) if result else 0.0
    except Exception as _e:
        print(f'[calc_avg_yield] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return 0.0


def check_vcp_signal(df: pd.DataFrame) -> dict:
    """VCP 波幅收縮偵測（v19.174 去識別化：原標題帶人名，改為方法論描述）"""
    r = {'signal': False, 'above_ma50': False, 'above_ma200': False,
         'vol_confirm': False, 'weekly_ranges': [], 'stop_loss': None}
    if df is None or len(df) < ETF_VCP_MIN_DAYS:
        return r
    try:
        close  = df['Close']
        last_c = float(close.iloc[-1])
        ma50   = float(close.rolling(50).mean().iloc[-1])
        ma200  = float(close.rolling(200).mean().iloc[-1])
        r['above_ma50']  = last_c > ma50
        r['above_ma200'] = last_c > ma200
        # Phase 2 Batch 5a v18.428:0.92 → (1 - STOP_LOSS_PCT) SSOT(config.py:19,
        # STOP_LOSS_PCT=0.08 即 -8% 固定停損)。語意對等,值不變。
        r['stop_loss']   = round(last_c * (1 - STOP_LOSS_PCT), 2)

        # 週K波幅（近5週）
        df_w = df.resample('W-SUN').agg({'High':'max','Low':'min',
                                         'Close':'last','Volume':'sum'}).dropna()
        if len(df_w) >= 6:
            ranges = []
            for i in range(-5, 0):
                row = df_w.iloc[i]
                mid = (float(row['High']) + float(row['Low'])) / 2
                if mid > 0:
                    ranges.append(round((float(row['High']) - float(row['Low'])) / mid * 100, 1))
            r['weekly_ranges'] = ranges
            if len(ranges) >= 5:
                early_avg = sum(ranges[:2]) / 2
                late_avg  = sum(ranges[-2:]) / 2
                shrinking = late_avg < early_avg * 0.6
                vol_ma50  = float(df['Volume'].rolling(50).mean().iloc[-1])
                vol_now   = float(df['Volume'].iloc[-1])
                r['vol_confirm'] = vol_now > vol_ma50
                r['signal'] = (r['above_ma50'] and r['above_ma200']
                                and shrinking and r['vol_confirm'])
    except Exception as _e:
        print(f'[check_vcp_signal] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
    return r


def _tpe_today() -> "date":
    """台北今日（SSOT：shared.macro_compute.tw_now，aware UTC+8）。

    T12-e：原 `date.today()` 取容器本地（雲端＝UTC）日期，UTC 16:00–24:00（台北隔日 00:00–08:00）
    會讓 `_PREV_BD` 落後一天 → 停在前一營業日的資料被放行。測試以 monkeypatch 本函式注入。
    """
    from shared.macro_compute import tw_now as _tw_now
    return _tw_now().date()


def _parse_data_date(v) -> "date | None":
    """把 'YYYY/MM/DD'、'YYYYMMDD'、'YYYY-MM-DD'、date/Timestamp 解析成 date；無法解析 → None（不猜）。"""
    import datetime as _dt
    import pandas as _pd
    if v is None:
        return None
    try:
        if isinstance(v, _pd.Timestamp):
            return None if _pd.isna(v) else v.date()
        if isinstance(v, _dt.datetime):
            return v.date()
        if isinstance(v, _dt.date):
            return v
        _t = str(v).strip()
        if not _t:
            return None
        for _f in ('%Y/%m/%d', '%Y%m%d', '%Y-%m-%d'):
            try:
                return _dt.datetime.strptime(_t[:10] if _f != '%Y%m%d' else _t[:8], _f).date()
            except ValueError:
                continue
    except Exception:  # noqa: BLE001 — 日期無法解析 = 未知，呼叫端 fail loud
        return None
    return None


#: `calc_premium_discount(..., failed=)` 寫入的鍵（本函式自己的 `except` 接到例外時）。
PREMIUM_CALC_FAILED_KEY = "premium"


def calc_premium_discount(info: dict, df: "pd.DataFrame", ticker: str = '', *,
                          failed: dict | None = None) -> dict:
    """折溢價率 = (市價 - 淨值) / 淨值 × 100
    核心原則：NAV 與市價必須來自同一日，避免跨來源日期錯位。
    主動式 ETF（代號末碼字母 e.g. 00980A）NAV 公布常 T+1 延遲，加三守門員：
      G1：NAV 最新日 vs 市價最新日相差 ≥1 交易日 → stale，回傳 N/A
      G2：主動式 ETF |prem| > 2.0% → 疑 NAV 同日寫入但數值未更新 → 回傳 N/A
      G3：NAV 最新日早於「前一交易日」→ 雙源同步落後（FinMind+yfinance 同日卡關）
    資料來源：1. TWSE OpenAPI 直讀（同日 NAV+市價+折溢價率）
              2. FinMind NAV history + df 同日 inner join（精確日期配對）
              3. yfinance info navPrice

    failed（2026-09-27 Q5-r2；預設 None ＝ 既有行為一字不變，回傳 dict 也一樣）：
      傳一個 dict 進來 → 本函式最外層 `except` 接到例外時寫入
      `{PREMIUM_CALC_FAILED_KEY: "{例外型別}: {訊息}"}`。⚠️ 只記**例外**：
      「所有路徑都沒給」（中繼站未設定／NAV 鏈各段回空）與三道守門員判 stale
      一律不寫 —— 下層 L1 各段自己吞掉網路錯、yfinance 回空不拋，本層分不出
      「抓不到」與「沒有」，不猜（§1）。
    """
    import pandas as _pd_prem
    import re as _re_prem
    import datetime as _dt_prem
    from src.compute.etf.etf_helpers import bare_etf_code as _bare, etf_premium_sanity_max
    _code_clean = _bare(ticker)
    _is_active_etf = bool(_re_prem.match(r'^\d{4,5}[A-Z]$', _code_clean))
    # v18.241 E9: 主動式 ETF prem 門檻從 SSOT 引入（原 _ACTIVE_PREM_MAX inline）
    # v18.442:上限守門員擴及被動式(0050 假 +5.07% bug),主/被動各取 SSOT 門檻。
    _PREM_MAX = etf_premium_sanity_max(_is_active_etf)

    def _prev_business_day(_d):
        _d2 = _d - _dt_prem.timedelta(days=1)
        while _d2.weekday() >= 5:   # 5=Sat, 6=Sun
            _d2 -= _dt_prem.timedelta(days=1)
        return _d2
    _TODAY_TPE = _tpe_today()
    _PREV_BD = _prev_business_day(_TODAY_TPE)

    def _src_kv(_src):
        """T12-a：純新增鍵 source（來源標示）；無值不寫（不猜）。"""
        _t = str(_src).strip() if _src is not None else ''
        return {'source': _t} if _t and _t.lower() not in ('nan', 'none') else {}

    def _src_for_date(_hist, _d):
        """nav 歷史 df 的 source 欄：取日期 == _d 的列，無則最後一列；欄不存在 → {}。"""
        try:
            if 'source' not in _hist.columns:
                return {}
            _dd = _pd_prem.to_datetime(_hist['date'], errors='coerce').dt.date
            _m = _hist[_dd == _d]
            _row = _m.iloc[-1] if not _m.empty else _hist.iloc[-1]
            return _src_kv(_row.get('source'))
        except Exception:  # noqa: BLE001 — 來源標示失敗不得影響折溢價本身
            return {}

    _stale_payload = {'nav': None, 'price': None, 'premium_pct': None,
                      'warning': False, 'stale_nav': True}
    try:
        if ticker:
            # ── 路徑 0(v18.443):NAS 中繼站(家用台灣 IP)抓 TWSE 官方同 snapshot 折溢價 ──
            # 繞過 Streamlit Cloud 美國 IP 對 TWSE/goodinfo 的 geo-block;TWSE 折溢價
            # dataset 的 nav+市價+折溢價 同源一致(無跨來源日期錯位假溢價)。中繼站未設定
            # (NAS_BASE_URL 缺)→ 回 None → 自動 fallback 既有 5 段鏈(行為 0 改)。
            _off = fetch_etf_official_premium(ticker)
            if _off and _off.get('premium_pct') is not None:
                _pv = float(_off['premium_pct'])
                # T12-c：官方值必須帶可解析的資料日；缺/壞日期 → 不得當現值（落到既有 NAV 鏈）。
                _d0 = _parse_data_date(_off.get('data_date'))
                if _d0 is None or _d0 > _TODAY_TPE:
                    # 缺／壞日期，或資料日在台北今日之後（未來日不可能是現值）→ 不採用，走 NAV 鏈
                    print(f'[折溢價-中繼站/日期不可用] {ticker}: data_date={_off.get("data_date")!r} → 不採用，走 NAV 鏈')
                elif _d0 < _PREV_BD:  # 與路徑 B G3 同規則：資料日早於前一營業日 → stale
                    print(f'[折溢價-中繼站/stale-G3] {ticker}: data_date={_d0} < prev BD {_PREV_BD}')
                    return {**_stale_payload, 'nav_date': _d0, 'stale_reason': 'data_date_old',
                            **_src_kv(_off.get('source'))}
                elif abs(_pv) > _PREM_MAX:  # 官方值仍超合理上限 → 疑資料未更新,§1 寧缺勿假
                    print(f'[折溢價-中繼站/stale] {ticker}: prem={_pv}% > ±{_PREM_MAX}%')
                    return {**_stale_payload, 'stale_reason': 'nav_value_stale',
                            'premium_raw': round(_pv, 2), 'prem_max': _PREM_MAX,
                            'nav': _off.get('nav'), 'price': _off.get('price'),
                            **_src_kv(_off.get('source'))}
                else:
                    print(f"[折溢價-中繼站] {ticker}: nav={_off.get('nav')} prem={_pv}% "
                          '(TWSE官方 via 家用台灣 IP)')
                    return {'nav': _off.get('nav'), 'price': _off.get('price'),
                            'premium_pct': _pv, 'warning': _pv > 1.0,
                            'data_date': _off['data_date'],
                            **_src_kv(_off.get('source'))}

            _nav_hist = fetch_etf_nav_history(ticker, days=10)
            if not _nav_hist.empty and 'nav' in _nav_hist.columns:
                _last = _nav_hist.iloc[-1]

                # ── 路徑A：TWSE 已含同日折溢價率，直接使用 ──
                if 'premium_pct' in _nav_hist.columns:
                    _prem_val = _last.get('premium_pct')
                    _price_val = _last.get('price', None)
                    # T12-b：取該列日期；缺/壞日期 → 無法證明新鮮，不採用（落到路徑 B；B 若同樣解析不了日期會拋例外，
                    # 由外層 except 接成 N/A＝Fail Loud，不編值）。
                    _dA = _parse_data_date(_last.get('date', None))
                    if _dA is not None and _dA > _TODAY_TPE:
                        _dA = None   # 未來日不可能是現值 → 同缺日期：不採用，落路徑 B
                    if (_prem_val is not None and not _pd_prem.isna(_prem_val)
                            and _dA is not None and _dA < _PREV_BD):
                        print(f'[折溢價-A/stale-G3] {ticker}: 列日期={_dA} < prev BD {_PREV_BD}')
                        return {**_stale_payload, 'nav_date': _dA, 'stale_reason': 'data_date_old',
                                **_src_for_date(_nav_hist, _dA)}
                    if (_prem_val is not None and not _pd_prem.isna(_prem_val)
                            and _dA is not None):
                        _pv = float(_prem_val)
                        # v18.442:上限守門員擴及被動式(原僅 _is_active_etf)。>門檻視為
                        # NAV 未更新的假溢價 → §1 寧缺勿假。
                        if abs(_pv) > _PREM_MAX:
                            print(f'[折溢價-A/stale] {ticker}: prem={_pv}% > ±{_PREM_MAX}%')
                            return {**_stale_payload, 'stale_reason': 'nav_value_stale',
                                    'premium_raw': round(_pv, 2), 'prem_max': _PREM_MAX}
                        _latest_nav = float(_last['nav'])
                        _pr = float(_price_val) if _price_val else (_latest_nav * (1 + _pv / 100))
                        print(f'[折溢價-A] {ticker}: nav={_latest_nav} prem={_pv}% (TWSE直讀)')
                        return {'nav': _latest_nav, 'price': round(_pr, 4),
                                'premium_pct': _pv, 'warning': _pv > 1.0,
                                'data_date': _dA, **_src_for_date(_nav_hist, _dA)}

                # ── 路徑B：FinMind NAV history + df Same-Date Inner Join ──
                # 與「近30日淨值」表格相同的精確日期配對邏輯，杜絕日期錯位
                if not df.empty and 'Close' in df.columns:
                    _nav_df = _nav_hist[['date', 'nav']].copy()
                    _nav_df['date'] = _pd_prem.to_datetime(_nav_df['date']).dt.normalize()
                    _nav_df = _nav_df.set_index('date')
                    _price_s = df[['Close']].copy()
                    _price_s.index = _pd_prem.to_datetime(_price_s.index).normalize()
                    _merged = _nav_df.join(_price_s, how='inner').dropna()
                    if not _merged.empty:
                        _nav_date_used = _merged.index[-1]
                        _nav_d_only = _nav_date_used.date()
                        _price_latest = _price_s.index.max()
                        _gap_days = (_price_latest - _nav_date_used).days
                        if _gap_days >= 1:
                            print(f'[折溢價-B/stale-G1] {ticker}: NAV={_nav_d_only} 落後 {_gap_days}d')
                            return {**_stale_payload, 'nav_date': _nav_d_only,
                                    'price_date': _price_latest.date()}
                        # G3：雙源同步落後 — NAV 早於前一交易日，配對 OK 但整體資料過時
                        if _nav_d_only < _PREV_BD or _nav_d_only > _TODAY_TPE:
                            _why = (f'> 台北今日 {_TODAY_TPE}（未來日）' if _nav_d_only > _TODAY_TPE
                                    else f'< prev BD {_PREV_BD}')
                            print(f'[折溢價-B/stale-G3] {ticker}: NAV={_nav_d_only} {_why}')
                            return {**_stale_payload, 'nav_date': _nav_d_only,
                                    'price_date': _price_latest.date()}
                        _row = _merged.iloc[-1]  # 最近一筆同日配對
                        _nav_v = float(_row['nav'])
                        _pr_v  = float(_row['Close'])
                        _prem  = calc_premium_discount_pct(_pr_v, _nav_v, decimals=2)  # D4 SSOT
                        # v18.442:0050 假 +5.07% bug 核心修 — 即時來源(yfinance navPrice
                        # /goodinfo)回「最後已公告淨值」被硬戳今日,配當日市價 inner-join 成功
                        # (日期造假成同日 → G1/G3 全過),但 NAV 實為數日前值 → 假溢價。原 G2 上限
                        # 守門員只擋主動式,被動式 0050 漏接 → 擴及被動式(_PREM_MAX)。
                        if abs(_prem) > _PREM_MAX:
                            print(f'[折溢價-B/stale-G2] {ticker}: prem={_prem}% > ±{_PREM_MAX}% '
                                  f'(nav={_nav_v} price={_pr_v} 疑 NAV 未更新)')
                            return {**_stale_payload, 'nav_date': _nav_d_only,
                                    'price_date': _price_latest.date(),
                                    'stale_reason': 'nav_value_stale',
                                    'premium_raw': _prem, 'prem_max': _PREM_MAX,
                                    'nav': _nav_v, 'price': _pr_v}
                        print(f'[折溢價-B] {ticker}: date={_nav_d_only} nav={_nav_v} price={_pr_v} prem={_prem}%')
                        return {'nav': _nav_v, 'price': _pr_v,
                                'premium_pct': _prem, 'warning': _prem > 1.0,
                                'data_date': _nav_d_only,
                                **_src_for_date(_nav_hist, _nav_d_only)}
                    else:
                        # 假日/連假兜底：即時來源(goodinfo/TWSE)常只回一筆淨值，
                        # 其日期與 yfinance 收盤日(上一交易日)對不上→同日 join 落空。
                        # 改用「最新淨值 vs 最新收盤」，但兩者日期需 ≤4 天(涵蓋連假)，
                        # 避免拿過時淨值硬配。此即「遇假日往前抓最後交易日淨值」。
                        _nav_df = _nav_df.sort_index()
                        _price_s = _price_s.sort_index()
                        _nav_last_d = _nav_df.index.max()
                        _price_last_d = _price_s.index.max()
                        # v18.441 修:NAV 比市價舊 ≥1 天 → 拿過時 NAV 配「當日已變動的市價」會
                        # 產生假溢價(例 0050:06/29 NAV≈104 配 07/01 價≈109.45 → 假 +5.16%,
                        # 實際同日折溢價僅 -0.12%)。與 Path B 的 G1 同原則(NAV 不得早於市價),
                        # 標 stale 不硬配;原 gap<=4 兜底僅適用 NAV 同日或較新(假日 NAV 提前公布)。
                        if (_price_last_d - _nav_last_d).days >= 1:
                            print(f'[折溢價-B2/stale-G1b] {ticker}: NAV日 {_nav_last_d.date()} '
                                  f'早於市價日 {_price_last_d.date()} → stale(避免假溢價)')
                            return {**_stale_payload,
                                    'nav_date': _nav_last_d.date(),
                                    'price_date': _price_last_d.date()}
                        _gap = abs((_price_last_d - _nav_last_d).days)
                        if _nav_last_d.date() > _TODAY_TPE:   # 未來日 NAV 不可能是現值 → stale
                            print(f'[折溢價-B2/stale-future] {ticker}: NAV日 {_nav_last_d.date()} > 台北今日 {_TODAY_TPE}')
                            return {**_stale_payload, 'nav_date': _nav_last_d.date(),
                                    'price_date': _price_last_d.date()}
                        if _gap <= 4:
                            _nav_v = float(_nav_df['nav'].iloc[-1])
                            _pr_v  = float(_price_s['Close'].iloc[-1])
                            _prem  = calc_premium_discount_pct(_pr_v, _nav_v, decimals=2)  # D4 SSOT
                            # v18.442:上限守門員擴及被動式(同 Path B)。
                            if abs(_prem) > _PREM_MAX:
                                print(f'[折溢價-B2/stale-G2] {ticker}: prem={_prem}% > ±{_PREM_MAX}%')
                                return {**_stale_payload,
                                        'nav_date': _nav_last_d.date(),
                                        'price_date': _price_last_d.date(),
                                        'stale_reason': 'nav_value_stale',
                                        'premium_raw': _prem, 'prem_max': _PREM_MAX,
                                        'nav': _nav_v, 'price': _pr_v}
                            _dd = min(_nav_last_d, _price_last_d).date()
                            print(f'[折溢價-B2/假日兜底] {ticker}: nav日={_nav_last_d.date()} '
                                  f'價日={_price_last_d.date()} gap={_gap}d '
                                  f'nav={_nav_v} price={_pr_v} prem={_prem}%')
                            return {'nav': _nav_v, 'price': _pr_v,
                                    'premium_pct': _prem, 'warning': _prem > 1.0,
                                    'data_date': _dd, 'nav_date': _nav_last_d.date(),
                                    'price_date': _price_last_d.date(),
                                    **_src_for_date(_nav_hist, _nav_last_d.date())}
                        print(f'[折溢價-B2] {ticker}: nav日與價日落差 {_gap}d >4，不配對')

        print(f'[折溢價] {ticker}: 所有路徑失敗，回傳 N/A')
    except Exception as _ep:
        import traceback as _tb_p; print(f'[折溢價] 錯誤: {_ep}'); _tb_p.print_exc()
        if failed is not None:
            failed[PREMIUM_CALC_FAILED_KEY] = f'{type(_ep).__name__}: {_ep}'
    return {'nav': None, 'price': None, 'premium_pct': None, 'warning': False}


def calc_avg_volume_20d(df: pd.DataFrame) -> float:
    """20 日均量（張數，台股慣例：1 張 = 1000 股）。

    用既有 yfinance df 自算，不額外抓取。資料不足回 None。
    """
    try:
        if df is None or df.empty or 'Volume' not in df.columns:
            return None
        _vol = df['Volume'].tail(20).dropna()
        if len(_vol) < 5:
            return None
        return round(float(_vol.mean()) / 1000.0, 1)
    except Exception as _e:
        print(f'[calc_avg_volume_20d] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return None


def calc_liquidity_score(df: pd.DataFrame, aum=None) -> dict:
    """流動性綜合警示（無需新資料源，由 Volume + AUM 自算）。

    Parameters
    ----------
    df  : 含 Volume 欄的 ETF 價格 df（fetch_etf_price 回傳即可）
    aum : 規模（新台幣元），來自 fetch_etf_info()['totalAssets']；None 則只看均量

    判分（取最嚴重的等級;閾值 SSOT: shared/signal_thresholds.py）
      🟢 正常       avg_vol_20d >= ETF_AVG_VOL_20D_FAIR_LOTS 張 且 aum >= ETF_AUM_FAIR_YI 億
      🟡 流動性偏弱  ETF_AVG_VOL_20D_LOW_LOTS <= avg_vol_20d < ETF_AVG_VOL_20D_FAIR_LOTS
                    或 ETF_AUM_LOW_YI 億 <= aum < ETF_AUM_FAIR_YI 億
      🔴 流動性風險  avg_vol_20d < ETF_AVG_VOL_20D_LOW_LOTS 或 aum < ETF_AUM_LOW_YI 億

    Returns
    -------
    dict {'level': '🟢/🟡/🔴', 'avg_vol_20d': float, 'reasons': [str, ...]}
        資料不足回 {'level': '⚪', 'avg_vol_20d': None, 'reasons': ['資料不足']}
    """
    _avg = calc_avg_volume_20d(df)
    _reasons: list[str] = []
    if _avg is None:
        return {'level': '⚪', 'avg_vol_20d': None, 'reasons': ['資料不足']}

    _level = '🟢'
    if _avg < ETF_AVG_VOL_20D_LOW_LOTS:
        _level = '🔴'
        _reasons.append(f'20日均量僅 {_avg:,.0f} 張（< {ETF_AVG_VOL_20D_LOW_LOTS}）')
    elif _avg < ETF_AVG_VOL_20D_FAIR_LOTS:
        _level = '🟡'
        _reasons.append(f'20日均量 {_avg:,.0f} 張（< {ETF_AVG_VOL_20D_FAIR_LOTS}）')

    try:
        if aum is not None and aum > 0:
            _aum_e = float(aum) / 1e8  # 換成「億」
            if _aum_e < ETF_AUM_LOW_YI:
                _level = '🔴'
                _reasons.append(f'規模僅 {_aum_e:.1f} 億（< {ETF_AUM_LOW_YI:.0f}）')
            elif _aum_e < ETF_AUM_FAIR_YI and _level == '🟢':
                _level = '🟡'
                _reasons.append(f'規模 {_aum_e:.1f} 億（< {ETF_AUM_FAIR_YI:.0f}）')
    except (TypeError, ValueError):
        pass

    if not _reasons:
        _reasons.append('流動性與規模皆充足')
    return {'level': _level, 'avg_vol_20d': _avg, 'reasons': _reasons}


def calc_portfolio_stress_test(rows: list, total_value: float,
                                drop_pct: float | None = None) -> dict:
    """v18.335 PR-H3:投組壓力測試 SSOT(S&P500 假設下跌 drop_pct 估 Beta 加權虧損)。

    原 etf_tab_portfolio.py:622-650 inline 已抽出。

    Args:
        rows: 投組明細 list[dict],每筆需含 'ticker' / 'actual_pct'
        total_value: 投組總市值(元)
        drop_pct: 假設市場下跌幅度(預設 PORTFOLIO_STRESS_TEST_DROP_PCT = -20%)

    Returns:
        dict {
          'per_etf': list[dict {'ETF', 'Beta', '實際權重%', '預估虧損(元)', '_loss': float}],
          'total_loss': float,         # 總虧損(元,正負同 drop_pct)
          'loss_pct': float,           # |total_loss| / total_value × 100
          'drop_pct': float,           # 實際使用的下跌幅度
          'beta_imputed_count': int,   # P3-A:beta 缺以 1.0 估算的檔數(0=全真實)
          'beta_imputed_tickers': list,# P3-A:被估算的代號清單(UI 須揭示)
        }
        per_etf 每筆另含 '_beta_imputed': bool(該檔 beta 是否為估算)。

    SSOT 政策:任何投組層壓力測試呼叫本函式,不再 inline Beta 加權計算。
    P3-A(§1/§3.1):beta 缺(None/0)或 cast 失敗 → 以 1.0 估算但**帶 _beta_imputed 旗標**
    (原 `or 1.0` 靜默捏造),count/tickers 回傳供 UI 誠實揭示。
    📌 批 Z49（客戶 2026-10-13 裁示 B；有意識的變更，⛔ 不是漏改）：上一句的「或 cast 失敗」
    已不成立 —— Beta 是 NaN／±inf／轉不成數字 ⇒ **資料異常、不補 1.0**，該檔 `Beta`／`_loss`
    為 NaN，代號列進 `beta_invalid_tickers`（**只有異常時才有這一鍵**），呼叫端不得拿
    `total_loss`／`loss_pct` 下結論。查無 Beta（None／0）以 1.0 估算的既有行為不變。
    """
    from shared.signal_thresholds import PORTFOLIO_STRESS_TEST_DROP_PCT
    if drop_pct is None:
        drop_pct = PORTFOLIO_STRESS_TEST_DROP_PCT
    from shared.station_specs import is_invalid_number   # 批 Z49：L0 判「有給但不是有效數字」
    _per_etf = []
    _invalid: list = []     # 批 Z49：Beta 資料異常的代號（只在非空時才放進回傳值）
    _total_loss = 0.0
    _drop_ratio = drop_pct / 100
    for r in rows:
        _info = fetch_etf_info(r['ticker'])
        _beta_raw = _info.get('beta') or _info.get('beta3Year')
        # P3-A(v19.199,§1/§3.1):beta 缺(None/0)→ 以 1.0 估算但**帶 is_imputed 旗標**,
        #   不再靜默捏造。原 `or 1.0` 把缺 beta 的 ETF 悄悄以 1.0 算進壓測總虧損,無標記。
        _imputed = not _beta_raw
        _beta = 1.0
        if _beta_raw and is_invalid_number(_beta_raw):
            # 批 Z49（客戶 2026-10-13 裁示 B）：NaN／±inf／轉不成數字 ＝ 資料異常 ——
            # ⛔ 不補 1.0（修前：NaN／inf 是 truthy → 直接拿去乘出 nan／inf；轉不成數字 → 補 1.0）。
            # 這一檔不算虧損（`_loss` 為 NaN），代號列進 `beta_invalid_tickers`，由呼叫端整卡不算。
            # 查無 Beta（None／0）→ 1.0 估算那條既有路徑不變。
            print(f"[calc_portfolio_stress_test] {r['ticker']} beta 資料異常（{_beta_raw!r}）→ 不估算")
            _beta, _imputed = math.nan, False
            _invalid.append(r['ticker'])
        elif _beta_raw:
            try:
                _beta = float(_beta_raw)
            except Exception as _e_beta:
                # 走到這裡只剩「只有空白的字串」（`is_invalid_number` 視為缺值）→ 同查無 Beta。
                print(f"[calc_portfolio_stress_test] {r['ticker']} beta cast 失敗:"
                      f'{type(_e_beta).__name__},以 1.0 估算')
                _beta, _imputed = 1.0, True
        _loss = r['actual_pct'] / 100 * _beta * _drop_ratio * total_value
        _total_loss += _loss
        _per_etf.append({
            'ETF': r['ticker'], 'Beta': round(_beta, 2),
            '實際權重%': r['actual_pct'],
            '預估虧損(元)': f'{_loss:,.0f}',
            '_loss': _loss,
            '_beta_imputed': _imputed,       # §1:beta 缺以 1.0 估算 → 帶旗標供 UI 揭示
        })
    _loss_pct = (abs(_total_loss) / total_value * 100) if total_value > 0 else 0.0
    _imputed_tickers = [e['ETF'] for e in _per_etf if e['_beta_imputed']]
    _out = {
        'per_etf': _per_etf,
        'total_loss': _total_loss,
        'loss_pct': _loss_pct,
        'drop_pct': drop_pct,
        'beta_imputed_count': len(_imputed_tickers),    # §1:估算檔數(0=全真實)
        'beta_imputed_tickers': _imputed_tickers,
    }
    if _invalid:
        # 批 Z49：**只有異常時才有這一鍵** —— 正常輸入的回傳 dict 與修前逐鍵相同。
        # 非空 ⇒ `total_loss`／`loss_pct` 不是有效數字，呼叫端不得拿來下結論。
        _out['beta_invalid_tickers'] = _invalid
    return _out


def calc_tracking_error(df: pd.DataFrame, bench_df: pd.DataFrame) -> float:
    """追蹤誤差 = std(ETF日報酬 - 基準日報酬) × √252 × 100"""
    try:
        if df.empty or bench_df.empty:
            return None
        etf_r   = df['Close'].pct_change().dropna()
        bench_r = bench_df['Close'].pct_change().dropna()
        common  = etf_r.index.intersection(bench_r.index)
        if len(common) < 20:
            return None
        diff = etf_r.loc[common] - bench_r.loc[common]
        return round(float(diff.std() * (TRADING_DAYS_PER_YEAR ** 0.5) * 100), 2)
    except Exception as _e:
        print(f'[calc_tracking_error] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return None


def calc_mdd(df: pd.DataFrame) -> float:
    """最大回撤 MDD(%)"""
    try:
        close    = df['Close']
        roll_max = close.cummax()
        return round(float(((close - roll_max) / roll_max * 100).min()), 2)
    except Exception as _e:
        print(f'[calc_mdd] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return None


def calc_cagr(df: pd.DataFrame, expected_years: float | None = None) -> float | None:
    """年化報酬率 CAGR(%)。

    expected_years:呼叫端宣稱的年期窗口(如「3Y CAGR」傳 3)。若提供且實際資料跨度
    不足該年期的 90%(容許假日/資料缺口誤差),視為資料不足,回傳 None(§1 寧缺勿假)。
    根因:calc_cagr 本身只看拿到的 df 跨度,無法得知呼叫端「宣稱」的年期 —— 年輕 ETF
    (如上市僅 13 個月)被切 3 年窗只切到 13 個月資料,仍照樣外推年化,產生
    「3Y CAGR」191% 這類不可能數字(production bug:00981A)。
    預設 None 維持既有呼叫端行為不變(僅原本的 30 天下限)。
    """
    try:
        if len(df) < 2:
            return 0.0
        days  = (df.index[-1] - df.index[0]).days
        if days < 30:
            return 0.0
        if expected_years is not None and days < expected_years * 365.25 * 0.9:
            return None
        y     = days / 365.25
        start = float(df['Close'].iloc[0])
        end   = float(df['Close'].iloc[-1])
        return round(((end / start) ** (1 / y) - 1) * 100, 2)
    except Exception as _e:
        print(f'[calc_cagr] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return 0.0


def calc_sharpe(df: pd.DataFrame, rf: float | None = None) -> float:
    """夏普值(年化)。

    rf: 無風險利率(% 年化)。None(預設)= 用模組級 `_RF_PCT`(L3 service 注入的
    即時 FEDFUNDS;未注入時為 SSOT fallback 5.33)。顯式傳值者行為不變。
    v19.106 ⑨:原寫死 rf=5.33 → 動態化。
    """
    if rf is None:
        rf = _RF_PCT
    try:
        ret     = df['Close'].pct_change().dropna()
        if len(ret) < 20:
            return 0.0
        ann_ret = float(ret.mean() * TRADING_DAYS_PER_YEAR * 100)
        ann_vol = float(ret.std() * (TRADING_DAYS_PER_YEAR ** 0.5) * 100)
        return round((ann_ret - rf) / ann_vol, 2) if ann_vol > 0 else 0.0
    except Exception as _e:
        print(f'[calc_sharpe] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return 0.0


def calc_beta(df: pd.DataFrame, bench_df: pd.DataFrame,
              min_overlap: int = 60) -> float | None:
    """v18.455:以日報酬回歸估 ETF 對基準的 Beta（yfinance .info 缺 beta 時的備援）。

    Beta = cov(etf_ret, bench_ret) / var(bench_ret)。台股主動式 ETF yfinance
    通常無 beta，改由自身 vs 自動偵測基準(TW→0050.TW)的價格歷史估算。

    對齊兩側交易日(inner join by index)後才算,避免日期不齊污染共變異數;
    有效重疊 < min_overlap(預設 60 交易日)→ 回 None(§1 寧缺勿假,不硬估)。
    """
    try:
        if df is None or bench_df is None or df.empty or bench_df.empty:
            return None
        _e_ret = df['Close'].pct_change()
        _b_ret = bench_df['Close'].pct_change()
        _pair = pd.concat([_e_ret, _b_ret], axis=1, join='inner').dropna()
        if len(_pair) < min_overlap:
            return None
        _cov = _pair.iloc[:, 0].cov(_pair.iloc[:, 1])
        _var = _pair.iloc[:, 1].var()
        if _var is None or _var == 0 or pd.isna(_var):
            return None
        return round(float(_cov / _var), 2)
    except Exception as _e:
        print(f'[calc_beta] swallow: {type(_e).__name__}: {_e}', file=sys.stderr)
        return None


def auto_detect_benchmark(ticker: str) -> str:
    t = ticker.upper()
    if t.endswith('.TW') or t.endswith('.TWO'):
        return '0050.TW'
    return '^GSPC'


@st.cache_data(ttl=TTL_1HOUR, max_entries=50, show_spinner=False)
def compute_etf_peer_ranking(ticker: str, periods: tuple = (63, 126, 252)) -> dict:
    """ETF 同儕近 3M/6M/1Y 報酬排名（總報酬率含息，用 yfinance Adj Close）。

    Parameters
    ----------
    ticker : str
        目標 ETF 代號，如 '0050.TW'。
    periods : tuple[int, ...]
        交易日視窗（預設 63=3M、126=6M、252=1Y）。

    Returns
    -------
    dict
      命中：{63: {'self_ret': float, 'peer_median': float, 'percentile': float,
                  'peer_count': int}, 126: {...}, 252: {...},
             'category': str, 'peers': list[str]}
      無同儕：{'_err': '同儕資料不足', 'category': ''}
    """
    from src.compute.etf import get_peers, get_category_name
    _peers = get_peers(ticker)
    _category = get_category_name(ticker)
    if len(_peers) < 3:
        return {'_err': '同儕資料不足', 'category': _category, 'peers': _peers}
    _all = [ticker] + _peers
    _result: dict = {'category': _category, 'peers': _peers}
    try:
        # v18.358 PR-R1 §8.2 A7:HTTP I/O 抽至 L1(etf_fetch.fetch_etf_peer_history)。
        # 本函式從此變純 L2 Compute(percentile/median/period 切片)。
        from src.data.etf import fetch_etf_peer_history
        _close = fetch_etf_peer_history(tuple(_all), period='2y')
        if _close is None or _close.empty:
            return {'_err': 'yfinance 抓不到價格', 'category': _category, 'peers': _peers}
        for _p in periods:
            if len(_close) < _p + 1:
                _result[_p] = {'_err': f'資料不足 {_p} 日'}
                continue
            _window = _close.iloc[-(_p + 1):]
            _rets = (_window.iloc[-1] / _window.iloc[0] - 1.0) * 100.0
            _rets = _rets.dropna()
            if ticker not in _rets.index or len(_rets) < 3:
                _result[_p] = {'_err': '有效樣本不足'}
                continue
            _self = float(_rets[ticker])
            _peer_only = _rets.drop(ticker)
            _median = float(_peer_only.median())
            # percentile：self 高於 N% 同儕；用 strict less 計
            _pct = float((_peer_only < _self).sum()) / len(_peer_only) * 100.0
            _result[_p] = {
                'self_ret': round(_self, 2),
                'peer_median': round(_median, 2),
                'percentile': round(_pct, 1),
                'peer_count': len(_peer_only),
            }
        return _result
    except Exception as _e:
        import traceback as _tb_pr
        print(f'[peer-rank] {ticker} ❌ {type(_e).__name__}: {_e}')
        _tb_pr.print_exc()
        return {'_err': f'{type(_e).__name__}', 'category': _category, 'peers': _peers}


# ══════════════════════════════════════════════════════════════
# 持股重疊度（Holdings Overlap）— 純函式，零外部依賴
# ══════════════════════════════════════════════════════════════
def _canonical_holding_key(name) -> str:
    """把持股名稱正規化成「跨來源比對用」的 key。

    不同來源的成份股名稱格式不一：
      - yfinance（補中文後）：「台積電 (2330)」
      - 台灣 Yahoo：「台積電」（#1208 PR2 前 MoneyDJ 亦同格式，已移除）
    若直接用原字串比對，同一支股票會被當成兩支 → overlap 誤判為 0%。
    這裡統一去掉「(代碼)」括號與所有空白、轉小寫，讓兩者對得上。
    """
    import re as _re_c
    _s = str(name or '').strip()
    _s = _re_c.sub(r'[（(]\s*\d{3,6}[A-Za-z]?\s*[)）]', '', _s)  # 去代碼括號
    _s = _re_c.sub(r'\s+', '', _s).replace('　', '')          # 去空白（含全形）
    return _s.lower()


def _canonical_weight_map(h) -> dict:
    """把 {原始名: 權重} 轉成 {正規化 key: 權重}（同 key 相加防呆）。"""
    _out = {}
    for _k, _v in (h or {}).items():
        _ck = _canonical_holding_key(_k)
        if not _ck:
            continue
        try:
            _out[_ck] = _out.get(_ck, 0.0) + float(_v)
        except (TypeError, ValueError):
            continue
    return _out


def calc_holdings_overlap_pct(h1, h2):
    """權重 Overlap%：兩 ETF 共同持股、取較小權重加總。業界標準同質性指標。

    公式：Σ min(w_A_i, w_B_i)  for i in (A ∩ B)

    語意：兩檔 ETF 同一支股票，A 配 5%、B 配 10% → 只算 5%（重疊部分）。
    結果 0-100%，數值越高表示組合越同質。

    Parameters
    ----------
    h1, h2 : dict[str, float] | None
        個股名 → 權重百分比（如 5.0 表示 5%）。None/空 dict 回 0.0。
        個股名以 `_canonical_holding_key` 正規化後比對，跨來源（含/不含代碼）皆可對上。

    Returns
    -------
    float  0-100，已四捨五入到小數點 2 位。
    """
    if not h1 or not h2:
        return 0.0
    _m1 = _canonical_weight_map(h1)
    _m2 = _canonical_weight_map(h2)
    _common = set(_m1.keys()) & set(_m2.keys())
    if not _common:
        return 0.0
    _overlap = 0.0
    for _k in _common:
        _overlap += min(_m1[_k], _m2[_k])
    return round(min(_overlap, 100.0), 2)


def calc_jaccard_overlap(h1, h2):
    """Jaccard 集合重疊：|A ∩ B| / |A ∪ B| × 100%。

    只看「有沒有同一支股票」，**完全忽略權重**。適合比較持股清單骨架是否雷同。
    與 `calc_holdings_overlap_pct` 互補：
      - Jaccard 高 + Overlap 低 → 持股名單雷同但權重分布差異大
      - Jaccard 低 + Overlap 高 → 少數共同持股被重壓（風險集中）
      - 兩者都高 → 同質性極高，分散效益差

    Parameters
    ----------
    h1, h2 : dict[str, float] | None | iterable
        只取 keys（個股名）。None/空回 0.0。

    Returns
    -------
    float  0-100，已四捨五入到小數點 2 位。
    """
    if not h1 or not h2:
        return 0.0
    _s1 = {_canonical_holding_key(_k) for _k in (h1.keys() if hasattr(h1, 'keys') else h1)}
    _s2 = {_canonical_holding_key(_k) for _k in (h2.keys() if hasattr(h2, 'keys') else h2)}
    _s1.discard('')
    _s2.discard('')
    _union = _s1 | _s2
    if not _union:
        return 0.0
    return round(len(_s1 & _s2) / len(_union) * 100, 2)


def build_holdings_overlap_matrix(holdings_dict, method='weight'):
    """建立 ETF × ETF 持股重疊矩陣（0-100%）。對角線恆為 100。

    Parameters
    ----------
    holdings_dict : dict[str, dict[str, float] | None]
        key=ETF ticker，value=該 ETF 的成份股字典（calc_holdings_overlap_pct 的輸入）。
        value 為 None / 空者：該 ETF 對應行列全標 NaN（UI 端顯示為灰色 N/A）。
    method : 'weight' | 'jaccard'
        'weight' → 用 `calc_holdings_overlap_pct`（業界標準）
        'jaccard' → 用 `calc_jaccard_overlap`（集合重疊）

    Returns
    -------
    pandas.DataFrame  N×N 對稱矩陣，index/columns 都是 ticker。
    """
    import pandas as _pd
    import numpy as _np
    _tickers = list(holdings_dict.keys())
    _func = calc_jaccard_overlap if method == 'jaccard' else calc_holdings_overlap_pct
    _n = len(_tickers)
    _mat = _np.full((_n, _n), _np.nan, dtype=float)
    for _i, _ta in enumerate(_tickers):
        _ha = holdings_dict.get(_ta)
        if not _ha:
            continue
        _mat[_i, _i] = 100.0
        for _j in range(_i + 1, _n):
            _tb = _tickers[_j]
            _hb = holdings_dict.get(_tb)
            if not _hb:
                continue
            _v = _func(_ha, _hb)
            _mat[_i, _j] = _v
            _mat[_j, _i] = _v
    return _pd.DataFrame(_mat, index=_tickers, columns=_tickers)


# ══════════════════════════════════════════════════════════════
# 主動 ETF 弱勢度檢測（PR — claude/etf-weakness-manager）
# Gemini 邏輯：大跌時跌得比大盤深 + 反彈時漲得比大盤慢 + 連兩季輸盤 = 該換
# ══════════════════════════════════════════════════════════════
def calc_weakness_metrics(etf_returns, bench_returns):
    """主動 ETF 弱勢度核心指標（純函式，無 I/O）。

    輸入兩條日報酬序列（pct_change 已算好），對齊後計算：
      - 大跌弱勢率 down_ratio: 大盤跌日中 ETF 跌更深的比例 (0-100%)
      - 反彈弱勢率 up_ratio:   大盤漲日中 ETF 漲更慢的比例 (0-100%)
      - 季報酬輸盤連續數 quarter_lose_streak: 用 quarter 重採樣
        最近 N 季 ETF 季報酬 < bench 季報酬的「連續」最近季數
      - Tracking error te_pct: 日報酬差的年化標準差 (%)

    Returns
    -------
    dict 7 個 key；資料 < 30 天 → {'_err': 'insufficient_data', 'sample': N}
    """
    import pandas as _pd_w
    import numpy as _np_w
    if etf_returns is None or bench_returns is None:
        return {'_err': 'none_input'}
    _df = _pd_w.concat([etf_returns, bench_returns], axis=1, keys=['etf', 'bench']).dropna()
    if len(_df) < 30:
        return {'_err': 'insufficient_data', 'sample': int(len(_df))}

    _down = _df[_df['bench'] < 0]
    _up = _df[_df['bench'] > 0]
    _down_n = len(_down)
    _up_n = len(_up)
    _down_lose = int((_down['etf'] < _down['bench']).sum()) if _down_n > 0 else 0
    _up_lose = int((_up['etf'] < _up['bench']).sum()) if _up_n > 0 else 0
    _down_ratio = round(_down_lose / _down_n * 100, 1) if _down_n > 0 else 0.0
    _up_ratio = round(_up_lose / _up_n * 100, 1) if _up_n > 0 else 0.0

    # 季報酬：cumprod 算 quarterly compound return
    _etf_q = (1 + _df['etf']).resample('QE').prod() - 1
    _bench_q = (1 + _df['bench']).resample('QE').prod() - 1
    _q_cmp = _pd_w.concat([_etf_q, _bench_q], axis=1, keys=['etf', 'bench']).dropna()
    _streak = 0
    for _i in range(len(_q_cmp) - 1, -1, -1):
        if _q_cmp['etf'].iloc[_i] < _q_cmp['bench'].iloc[_i]:
            _streak += 1
        else:
            break

    _diff = _df['etf'] - _df['bench']
    _te = float(_diff.std() * _np_w.sqrt(TRADING_DAYS_PER_YEAR) * 100) if _diff.std() > 0 else 0.0

    return {
        'down_days': _down_n,
        'down_loss_days': _down_lose,
        'down_ratio': _down_ratio,
        'up_days': _up_n,
        'up_miss_days': _up_lose,
        'up_ratio': _up_ratio,
        'quarter_lose_streak': _streak,
        'te_pct': round(_te, 2),
        'sample': len(_df),
    }


def _auto_bench_for_etf(ticker: str) -> str:
    """根據 ETF ticker suffix 自動選 benchmark。

    .TW / .TWO / 純數字 → ^TWII（台股加權）；其他 → ^GSPC（S&P 500）
    """
    from src.compute.etf.etf_helpers import bare_etf_code as _bare
    _t = (ticker or '').upper().strip()
    if _t.endswith('.TW') or _t.endswith('.TWO') or _t.replace('.', '').isalnum() and any(c.isdigit() for c in _t[:4]):
        _code = _bare(_t)
        if _code and _code[0].isdigit():
            return '^TWII'
    return '^GSPC'


@st.cache_data(ttl=TTL_15MIN, max_entries=50, show_spinner=False)
def compute_etf_weakness_row(ticker: str, name: str = '',
                              bench_ticker: str | None = None,
                              period: str = '1y') -> dict:
    """高階組裝：抓 ETF / benchmark 價格 → 算 returns → 呼叫 calc_weakness_metrics。
    回傳給 UI 使用的整列 dict。

    Issue #1208（2026-11-17 客戶取消 ETF 經理人換手策略）：不再抓經理人、不再帶任期,
    燈號只由價格績效指標決定。
    """
    from src.data.etf import is_active_etf
    _bench = bench_ticker or _auto_bench_for_etf(ticker)
    _is_act = is_active_etf(ticker)

    _row = {
        '代號': ticker, '名稱': name or ticker,
        '主被動': '主動式' if _is_act else '被動式',
        'benchmark': _bench,
        '大跌弱勢率%': None, '反彈弱勢率%': None,
        '連敗季數': None, 'TE%': None, '樣本日': 0,
        '燈號': '⚪ 未檢測', '動作建議': '—',
    }
    if not _is_act:
        _row['燈號'] = '⚪ 被動追蹤型，免測弱勢'
        _row['動作建議'] = '長期持有；觀察 tracking error'

    try:
        _etf_df = fetch_etf_price(ticker, period=period)
        _bench_df = fetch_etf_price(_bench, period=period)
        if _etf_df.empty or _bench_df.empty:
            _row['燈號'] = '⚪ 價格資料不足'
            return _row
        _er = _etf_df['Close'].pct_change()
        _br = _bench_df['Close'].pct_change()
        _m = calc_weakness_metrics(_er, _br)
        if '_err' in _m:
            _row['燈號'] = f'⚪ {_m.get("_err", "calc_err")} (n={_m.get("sample", 0)})'
            return _row
        _row['大跌弱勢率%'] = _m['down_ratio']
        _row['反彈弱勢率%'] = _m['up_ratio']
        _row['連敗季數'] = _m['quarter_lose_streak']
        _row['TE%'] = _m['te_pct']
        _row['樣本日'] = _m['sample']
    except Exception as _e:
        print(f'[weakness/{ticker}] {type(_e).__name__}: {_e}')
        _row['燈號'] = f'⚪ 抓取失敗：{type(_e).__name__}'
        return _row

    if _is_act:
        # 燈號/動作建議走 asset_lag.classify_lag_verdict SSOT(原此處 inline 判定已抽出,
        # 與組合體檢共用同一份;§3.3 消除兩份真相)。行為不變:同指標→同燈號。
        from src.compute.etf.asset_lag import classify_lag_verdict
        _verdict = classify_lag_verdict(_m)
        _row['燈號'] = _verdict['燈號']
        _row['動作建議'] = _verdict['動作建議']

    return _row


def align_portfolio_returns(var_rets, weights):
    """§1 誠實對齊組合日報酬(供 VaR / 波動用)—— 純函式,零 I/O。

    組合單日報酬 Σ wᵢ·rᵢ(t) 只有在「當天所有持股都有交易」時才是完整真實的組合報酬。
    故只取**共同交易日**(`dropna(how='any')`),**絕不** ffill / fillna(0) —— 否則新上市
    ETF 上市前會被當成 0% 報酬,稀釋波動 → 低估 σ 與尾部 VaR(違反 §1)。權重只取「有報酬
    資料」的持股並重新正規化到 sum=1(某檔缺資料時分母 <1 也會低估)。對齊 codebase 既有
    誠實範式:`compute_risk_contribution` 用 `dropna(how='any')`、`calc_tracking_error` 用日期交集。

    Args:
        var_rets: {ticker: pd.Series(日報酬, DatetimeIndex)}。
        weights:  {ticker: 權重數值(如 actual_pct;比例或百分比皆可,內部正規化)}。

    Returns:
        dict:port_ret(共同交易日組合日報酬 Series;算不出為空 Series,不腦補) /
        n_union / n_common / dropped / limiter(壓縮視窗的最晚上市 ticker) /
        limiter_start(該檔最早資料日) / tickers_used。
    """
    _empty = pd.Series(dtype='float64')
    clean = {t: s.dropna() for t, s in (var_rets or {}).items()
             if s is not None and not s.dropna().empty}
    if not clean:
        return {'port_ret': _empty, 'n_union': 0, 'n_common': 0, 'dropped': 0,
                'limiter': None, 'limiter_start': None, 'tickers_used': []}
    mat = pd.DataFrame(clean)
    n_union = len(mat)
    mat = mat.dropna(how='any')          # 只留全員皆有報酬的共同交易日(絕不補值)
    n_common = len(mat)
    starts = {t: s.index.min() for t, s in clean.items()}
    limiter = max(starts, key=starts.get)
    w = pd.Series({t: float(weights.get(t, 0.0) or 0.0) for t in mat.columns},
                  dtype='float64')
    w = w[w > 0]
    if w.empty or float(w.sum()) <= 0 or mat.empty:
        port_ret, tickers_used = _empty, []
    else:
        w = w / w.sum()               # 只用有資料的持股,權重重新正規化到 sum=1
        port_ret = mat[w.index].mul(w, axis=1).sum(axis=1)
        tickers_used = list(w.index)
    return {'port_ret': port_ret, 'n_union': n_union, 'n_common': n_common,
            'dropped': n_union - n_common, 'limiter': limiter,
            'limiter_start': starts.get(limiter), 'tickers_used': tickers_used}


def find_invalid_closes(close):
    """批 Z48：收盤價序列裡的**異常值**（≤ 0、NaN、±inf、非數值）—— 純函式,零 I/O,**只判不改**。

    收盤價是「一股的成交價」,0 或負值不是一個價格;NaN／±inf 也不是。拿含這些值的序列去算
    `pct_change()`:0 會在隔天變成 +inf、NaN 會被後面的 `dropna()` 靜靜吃掉那一天 ——
    前者讓分位數／平均數變成 nan、後者等於**剔除異常日後照樣給出一個數字**(§1 兩條都違反)。
    本函式只負責**找出來**;找到之後怎麼辦(整個 VaR 不算)由呼叫端(L3)決定。

    ⛔ 不回傳任何「修好的」序列、不 fillna／ffill／replace —— 那正是客戶 2026-10-13 裁示禁止的事。
    `pd.to_numeric(errors='coerce')` 只用在**判斷**上(把字串之類的非數值也判成異常),
    結果不寫回、不往外傳。

    Args:
        close: 收盤價序列(`pd.Series`,index 通常是交易日)。`None` / 空序列 → 沒有異常。

    Returns:
        dict:`n_invalid`(異常筆數,int)/ `first_invalid`(第一個異常值的 index 標籤;
        沒有異常為 `None`)。
    """
    if close is None or len(close) == 0:
        return {'n_invalid': 0, 'first_invalid': None}
    _s = close if isinstance(close, pd.Series) else pd.Series(close)
    _arr = pd.to_numeric(_s, errors='coerce').to_numpy(dtype='float64', na_value=np.nan)
    with np.errstate(invalid='ignore'):
        _bad = ~np.isfinite(_arr) | (_arr <= 0)
    _n = int(_bad.sum())
    if _n == 0:
        return {'n_invalid': 0, 'first_invalid': None}
    return {'n_invalid': _n, 'first_invalid': _s.index[int(np.argmax(_bad))]}


def compute_portfolio_vs_benchmark(per_asset_returns, weights, bench_returns):
    """§1 誠實對齊:組合 + 個別持股 vs 基準(0050)的「累積報酬曲線」—— 純函式,零 I/O。

    累積報酬定義(§7 對齊):給定日報酬 Series r(pct_change 得的小數),
        cum = (1 + r).cumprod() - 1        # 小數;顯示時 ×100 為 %(不年化)
    三種曲線(組合 / 基準 / 個別持股)一律在**同一組共同交易日**上計算,才能公平疊圖:
      1. 先用 `align_portfolio_returns` 取「全員皆有交易」的組合日報酬(共同日交集,§1 不補值)。
      2. 再與基準日報酬取交集(仍 §1:非共同日一律剔除,**不 ffill / 不 fillna(0)**)。
      3. 組合 / 基準 / 每檔持股都 slice 到這條最終共同日 index,再各自 cumprod
         (同 index 起算 → 三線可直接視覺比較)。
    基準抓不到(空)/ 無共同日 → 回傳 `benchmark_ok=False` + 空 Series,交由 UI fail loud
    (顯示錯誤,**不畫假曲線**,§1)。

    幣別注意(§4.1):pct_change 是「原幣別」報酬;美元計價持股(如 BND)未含 TWD 匯率。
    本函式**不做**匯率換算(不靜默混算),由 UI 端加註 caption 揭露(對齊 VaR 段誠實風格)。

    Args:
        per_asset_returns: {ticker: pd.Series(日報酬, DatetimeIndex)}(pct_change().dropna())。
        weights:           {ticker: 權重(actual_pct;比例或百分比皆可,align 內部正規化)}。
        bench_returns:     pd.Series(基準 0050 日報酬, DatetimeIndex)。

    Returns:
        dict:
          dates(最終共同日 DatetimeIndex)/ portfolio_cum(Series)/ benchmark_cum(Series)/
          per_asset_cum({ticker: Series})/ n_common(最終共同日數)/ tickers_used /
          final({portfolio, benchmark, per_asset:{ticker: 末點累積報酬(小數)}})/ benchmark_ok /
          + 診斷:n_union / n_common_assets / dropped_assets / dropped_vs_benchmark /
                  limiter / limiter_start。
        資料不足 / 基準空 → 空 Series,絕不腦補(§1)。
    """
    _empty = pd.Series(dtype='float64')

    def _norm(s):
        """去 tz + 去 NaN + 排序,讓組合 / 基準 / 個別的 DatetimeIndex 可一致交集。"""
        if s is None:
            return _empty
        s = pd.Series(s).dropna()
        if s.empty:
            return _empty
        idx = pd.to_datetime(s.index, errors='coerce')
        if getattr(idx, 'tz', None) is not None:
            idx = idx.tz_localize(None)
        out = pd.Series(s.to_numpy(), index=idx)
        out = out[~out.index.isna()]
        return out.sort_index()

    # 1) 個別報酬統一正規化 → 餵給既有 align(組合曲線沿用誠實對齊,不重造輪子)
    norm_assets = {t: _norm(s) for t, s in (per_asset_returns or {}).items()}
    norm_assets = {t: s for t, s in norm_assets.items() if not s.empty}
    align = align_portfolio_returns(norm_assets, weights or {})
    port_ret = align['port_ret']              # 全員共同交易日的組合日報酬
    tickers_used = align['tickers_used']

    def _fail(dropped_vs_bench):
        return {
            'dates': pd.DatetimeIndex([]),
            'portfolio_cum': _empty, 'benchmark_cum': _empty, 'per_asset_cum': {},
            'n_common': 0, 'tickers_used': tickers_used,
            'final': {'portfolio': None, 'benchmark': None, 'per_asset': {}},
            'benchmark_ok': False,
            'n_union': align['n_union'], 'n_common_assets': align['n_common'],
            'dropped_assets': align['dropped'], 'dropped_vs_benchmark': dropped_vs_bench,
            'limiter': align['limiter'], 'limiter_start': align['limiter_start'],
        }

    # 2) 基準與「組合共同日」再取交集(§1 非共同日剔除,不補值)
    bench = _norm(bench_returns)
    if port_ret.empty or bench.empty:
        return _fail(0)
    common_idx = port_ret.index.intersection(bench.index).sort_values()
    if len(common_idx) == 0:
        # 有組合、有基準,但零共同交易日 → 無法比較,交 UI fail loud
        return _fail(align['n_common'])

    def _cum(r):
        return (1.0 + r).cumprod() - 1.0

    port_cum  = _cum(port_ret.reindex(common_idx))
    bench_cum = _cum(bench.reindex(common_idx))
    per_asset_cum = {}
    for t in tickers_used:
        s = norm_assets.get(t)
        if s is None or s.empty:
            continue
        r = s.reindex(common_idx)
        if r.isna().any():
            # tickers_used 已通過 align 的 dropna(how='any'),common_idx ⊆ 資產共同日,
            # 正常不會缺;此為防禦性剔除,絕不補值畫殘缺線(§1)。
            continue
        per_asset_cum[t] = _cum(r)

    def _last(s):
        return float(s.iloc[-1]) if s is not None and not s.empty else None

    return {
        'dates': common_idx,
        'portfolio_cum': port_cum,
        'benchmark_cum': bench_cum,
        'per_asset_cum': per_asset_cum,
        'n_common': len(common_idx),
        'tickers_used': tickers_used,
        'final': {
            'portfolio': _last(port_cum),
            'benchmark': _last(bench_cum),
            'per_asset': {t: _last(s) for t, s in per_asset_cum.items()},
        },
        'benchmark_ok': True,
        'n_union': align['n_union'],
        'n_common_assets': align['n_common'],
        'dropped_assets': align['dropped'],
        'dropped_vs_benchmark': align['n_common'] - len(common_idx),
        'limiter': align['limiter'],
        'limiter_start': align['limiter_start'],
    }


def _ef_norm_series(s):
    """去 tz + 去 NaN + 排序,讓各資產日報酬的 DatetimeIndex 可一致交集。

    與 compute_portfolio_vs_benchmark._norm 同範式(共同日對齊須先統一 index)。
    """
    _empty = pd.Series(dtype='float64')
    if s is None:
        return _empty
    s = pd.Series(s).dropna()
    if s.empty:
        return _empty
    idx = pd.to_datetime(s.index, errors='coerce')
    if getattr(idx, 'tz', None) is not None:
        idx = idx.tz_localize(None)
    out = pd.Series(s.to_numpy(), index=idx)
    out = out[~out.index.isna()]
    return out.sort_index()


def compute_efficient_frontier(
    per_asset_returns,
    weights,
    *,
    n_sim: int = EFFICIENT_FRONTIER_N_SIM,
    seed: int = EFFICIENT_FRONTIER_SEED,
    min_common_days: int = EFFICIENT_FRONTIER_MIN_COMMON_DAYS,
    n_bins: int = EFFICIENT_FRONTIER_N_BINS,
) -> dict:
    """§7 描述性「風險-報酬地圖」(效率前緣參考圖)—— 純函式,零 I/O。

    ⚠️ **描述性、非規範性**:STATE.md:512 曾拒均值-變異數最佳化為「假精準」(牴觸
    §1)。本函式**不**輸出「最適權重建議」,只把使用者「目前的組合」定位在歷史風險-
    報酬空間,並疊一片隨機配置的蒙地卡羅雲 + 前緣**參考**包絡線。min-var / max-Sharpe
    僅為「歷史估計參考點」,對取樣時間窗極度敏感,實務極不穩,**非投資建議**。

    數學(§7,與既有 compute_risk_contribution 的 wᵀΣw 同範式;rf=0):
        先取「全員皆有交易」的共同日矩陣 R(§1 dropna(how='any'),絕不 ffill/fillna(0))。
        μ_daily = R.mean();  Σ_daily = R.cov()(ddof=1,同 compute_risk_contribution)
        年化(§4.1 交易日非日曆日,SSOT TRADING_DAYS_PER_YEAR):
            μ_annual = μ_daily × TRADING_DAYS_PER_YEAR         # 小數(0.15 = 15%)
            Σ_annual = Σ_daily × TRADING_DAYS_PER_YEAR
        任一權重 w(Σw=1):
            port_ret = wᵀ μ_annual ;  port_vol = sqrt(wᵀ Σ_annual w) ;  sharpe = port_ret / port_vol
        蒙地卡羅:w ~ Dirichlet(1ₖ)(單體上均勻),np.random.default_rng(seed) → §5 可重現。
        前緣:雲依 vol 切 n_bins 等寬箱、每箱取 max 報酬,再取累積最大 → 非遞減上緣參考線。

    §1 fail-loud:共同歷史 <2 檔、或共同日 <min_common_days → ok=False + 空結果,
    **絕不**捏造前緣。§4.1 幣別:報酬為「原幣別」(美元計價持股未含 USD/TWD 匯率),
    由 UI 加註 caption(本層不靜默混算)。

    Args:
        per_asset_returns: {ticker: pd.Series(日報酬, DatetimeIndex)}(pct_change().dropna())。
        weights:           {ticker: 權重(actual_pct;比例或百分比皆可,內部正規化到 Σ=1)}。
        n_sim:             蒙地卡羅樣本數(SSOT EFFICIENT_FRONTIER_N_SIM)。
        seed:              RNG 種子(SSOT EFFICIENT_FRONTIER_SEED;固定 → 可重現)。
        min_common_days:   共同日下限(SSOT EFFICIENT_FRONTIER_MIN_COMMON_DAYS)。
        n_bins:            前緣分箱數(SSOT EFFICIENT_FRONTIER_N_BINS)。

    Returns:
        dict:
          ok(bool)/ note(白話診斷)/ tickers_used(有共同歷史的資產順序)/ n_common(共同日數)/
          cloud({'vol':[], 'ret':[], 'sharpe':[]}, 皆年化小數)/
          frontier({'vol':[], 'ret':[]}, 年化小數, 上緣參考線)/
          current_point({'vol','ret','sharpe'} 或 None — 使用者實際權重)/
          per_asset_points({ticker: {'vol','ret'}} — 每檔單獨一點)/
          min_var_point / max_sharpe_point({'vol','ret','sharpe'} 或 None — 歷史估計參考點,非建議)。
        資料不足 → ok=False + 空,交 UI fail loud(§1)。
    """
    def _fail(note: str) -> dict:
        return {
            'ok': False, 'note': note,
            'tickers_used': [], 'n_common': 0,
            'cloud': {'vol': [], 'ret': [], 'sharpe': []},
            'frontier': {'vol': [], 'ret': []},
            'current_point': None, 'per_asset_points': {},
            'min_var_point': None, 'max_sharpe_point': None,
        }

    # 1) 統一正規化各資產報酬 → 建共同日矩陣(§1 dropna(how='any'),絕不補值)
    clean = {}
    for t, s in (per_asset_returns or {}).items():
        ns = _ef_norm_series(s)
        if not ns.empty:
            clean[str(t)] = ns
    if len(clean) < 2:
        return _fail('需 ≥2 檔有價格歷史的持股才能畫風險-報酬地圖(單檔無「配置」可言)')

    mat = pd.DataFrame(clean).dropna(how='any')   # 全員皆有交易的共同日
    n_common = int(len(mat))
    tickers = list(mat.columns)
    if len(tickers) < 2:
        return _fail('可對齊的持股不足 2 檔,無法估共變異數')
    if n_common < int(min_common_days):
        return _fail(f'共同交易日僅 {n_common} 日(<{min_common_days}),'
                     '樣本過短、共變異數估計過噪,不畫前緣(§1 不捏造)')

    # 2) 年化 μ / Σ(§4.1 交易日年化,SSOT TRADING_DAYS_PER_YEAR)
    k = len(tickers)
    ann = float(TRADING_DAYS_PER_YEAR)
    mu_vec = mat.mean().to_numpy(dtype='float64') * ann                     # μ_annual (k,)
    cov_mat = mat.cov().reindex(index=tickers, columns=tickers).to_numpy(   # Σ_annual (k,k)
        dtype='float64') * ann

    def _stats(w):
        """w(k,)已 Σ=1 → (vol, ret, sharpe);rf=0(sharpe=ret/vol),§4.1 波動非負開根。"""
        ret = float(w @ mu_vec)
        var = float(w @ cov_mat @ w)
        vol = math.sqrt(var) if var > 0 else 0.0
        sharpe = (ret / vol) if vol > 0 else float('nan')
        return vol, ret, sharpe

    def _pt(vol, ret, sharpe):
        return {'vol': float(vol), 'ret': float(ret),
                'sharpe': (None if not math.isfinite(sharpe) else float(sharpe))}

    # 3) 每檔單獨一點(eᵢ:全押單一資產 → vol=σᵢ, ret=μᵢ)
    per_asset_points = {}
    for i, t in enumerate(tickers):
        w = np.zeros(k, dtype='float64')
        w[i] = 1.0
        vol, ret, _ = _stats(w)
        per_asset_points[t] = {'vol': float(vol), 'ret': float(ret)}

    # 4) 使用者「目前」組合點(實際權重,只用有共同歷史的持股並重新正規化 Σ=1)
    w_cur_raw = np.array(
        [float(weights.get(t, 0.0) or 0.0) if weights else 0.0 for t in tickers],
        dtype='float64')
    w_cur_raw = np.where(w_cur_raw > 0, w_cur_raw, 0.0)
    current_point = None
    if float(w_cur_raw.sum()) > 0:
        w_cur = w_cur_raw / w_cur_raw.sum()
        current_point = _pt(*_stats(w_cur))

    # 5) 蒙地卡羅雲(w ~ Dirichlet(1ₖ),default_rng(seed) → §5 可重現)+ 向量化 wᵀΣw
    rng = np.random.default_rng(int(seed))
    n_sim = max(int(n_sim), 1)
    W = rng.dirichlet(np.ones(k, dtype='float64'), size=n_sim)   # (n_sim, k),每列 Σ=1
    rets = W @ mu_vec                                            # (n_sim,)
    var_rows = np.einsum('ij,ij->i', W, W @ cov_mat)            # 每列 wᵀΣw
    var_rows = np.clip(var_rows, 0.0, None)                      # 防浮點微負(§4.4)
    vols = np.sqrt(var_rows)
    with np.errstate(divide='ignore', invalid='ignore'):
        sharpes = np.where(vols > 0, rets / vols, np.nan)       # rf=0

    # 6) min-var / max-Sharpe 參考點(取自雲;歷史估計參考點,非建議)
    min_var_point = None
    if vols.size:
        j = int(np.argmin(vols))
        min_var_point = _pt(vols[j], rets[j], sharpes[j])
    max_sharpe_point = None
    if np.isfinite(sharpes).any():
        j = int(np.nanargmax(sharpes))
        max_sharpe_point = _pt(vols[j], rets[j], sharpes[j])

    # 7) 前緣包絡線:依 vol 分箱、每箱取 max 報酬、再取累積最大 → 非遞減上緣參考線
    fx, fy = _ef_frontier_envelope(vols, rets, int(n_bins))

    return {
        'ok': True, 'note': '',
        'tickers_used': tickers, 'n_common': n_common,
        'cloud': {'vol': vols.tolist(), 'ret': rets.tolist(),
                  'sharpe': [None if not math.isfinite(x) else float(x) for x in sharpes]},
        'frontier': {'vol': fx, 'ret': fy},
        'current_point': current_point,
        'per_asset_points': per_asset_points,
        'min_var_point': min_var_point,
        'max_sharpe_point': max_sharpe_point,
    }


def _ef_frontier_envelope(vols, rets, n_bins: int):
    """雲 → 前緣上緣參考線:依 vol 切 n_bins 等寬箱,每箱取 max 報酬,再取累積最大值。

    累積最大(cummax over 遞增 vol)保證:(1) 非遞減、(2) 上緣 —— 每箱參考值 ≥ 該箱
    所有雲點報酬,故整條線罩住雲。回 (vol_list, ret_list)(年化小數,vol 遞增)。
    """
    vols = np.asarray(vols, dtype='float64')
    rets = np.asarray(rets, dtype='float64')
    if vols.size == 0:
        return [], []
    vmin, vmax = float(vols.min()), float(vols.max())
    if not (vmax > vmin):
        # 全部同波動(退化)→ 單點:該波動下的最高報酬
        return [vmin], [float(rets.max())]
    edges = np.linspace(vmin, vmax, int(n_bins) + 1)
    centers = (edges[:-1] + edges[1:]) / 2.0
    # digitize 用內部邊界,夾到 [0, n_bins-1](含左右端點)
    bin_idx = np.clip(np.digitize(vols, edges[1:-1], right=False), 0, int(n_bins) - 1)
    fx, fy = [], []
    running = -np.inf
    for b in range(int(n_bins)):
        mask = bin_idx == b
        if not mask.any():
            continue
        running = max(running, float(rets[mask].max()))
        fx.append(float(centers[b]))
        fy.append(running)
    return fx, fy
