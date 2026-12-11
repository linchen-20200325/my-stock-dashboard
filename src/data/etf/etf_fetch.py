"""
ETF 抓取層（fetch layer）
從 etf_dashboard.py 抽出的純 I/O 函式：價格 / 配息 / 基本資訊 / 費用率 / NAV / 類股漲跌
無內部依賴；可被 etf_calc、etf_render、tab_* 模組安全 import。

S-H3 v18.244(CLAUDE.md §8.2 修正):L1 不得用 `st.error/st.warning/st.session_state`
真 UI 呼叫。原 4 處 violation:
- L147 / L1581:`st.error/st.warning` → 改 `print()` log,caller 自行偵測 empty DataFrame
- L1024 / L1747:`st.session_state.setdefault('_etf_*_last_err', {})` 側通道錯誤儲存
  → 改 module-level `_ETF_MANAGER_LAST_ERR` / `_ETF_INDEX_LAST_ERR` dict。
    (Issue #1208:`_ETF_MANAGER_LAST_ERR` 與其 accessor `get_etf_manager_last_err()`
    已隨 ETF 經理人換手策略取消移除;`get_etf_index_last_err()` 從未實作,此處不再宣稱。
    Issue #1208 PR2:`_ETF_INDEX_LAST_ERR` 隨 MoneyDJ-only 死碼 `fetch_etf_underlying_index`
    一併移除。)

Issue #1208 PR2（2026-11-17 GPT 裁示：MoneyDJ 全入口零請求止血）：本檔所有對
MoneyDJ 的請求路徑已移除 —— `fetch_etf_meta_moneydj`（Basic0004）、
`fetch_moneydj_expense_ratio`、`fetch_etf_holdings` 的 MoneyDJ 段（含 curl_cffi 模擬 chrome
直連）、`fetch_etf_nav_history` 第 4 段、`fetch_etf_zh_name` 的 MoneyDJ 備援、死碼
`fetch_etf_underlying_index`，以及因此 0 caller 的 `_html_kv_pairs`。缺值照實回 None／空表
（不補 0）。守衛：tests/test_issue1208_moneydj_zero_requests.py。
"""

# §8.2.A EX-CACHE-1:條件 import streamlit + 無 UI 呼叫 fallback。
# 本檔僅用 @st.cache_data + getattr(st, 'secrets', {}) defensive read,
# 無 st.session_state / st.error / st.markdown 等真 UI 呼叫(S-H3 已下沉 module-level dict)。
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
        secrets: dict = {}
    st = _NoOpST()  # noqa
import threading as _threading_div
import time as _time_div

import pandas as pd
import yfinance as yf

from shared.ttls import TTL_15MIN, TTL_30MIN, TTL_1HOUR, TTL_2HOUR, TTL_1DAY, TTL_7DAY
# B4-b H-1:產業熱力圖「區間口徑」SSOT(L1 → L0,合法下行 import)。
# 下載窗 ≠ 計算區間;計算區間一律以交易日(bar)計 —— 見該檔 module docstring §4.1。
from shared.sector_heatmap import (
    lookback_trading_days as _sector_lookback_trading_days,
    pct_change_over_bars as _sector_pct_change_over_bars,
    yf_download_window as _sector_yf_download_window,
)
from src.config import FINMIND_API_URL  # Batch 10b v18.412 SSOT
# 價格歷史抓取走 NAS proxy:yfinance 在 Streamlit Cloud
# 常被 Yahoo 海外 IP 封鎖/rate-limit。複用 yf_proxy 的
# _proxy_env SSOT(env backup/restore context manager),不重寫。yf_proxy 僅 lazy import
# src.data.stock._load_proxy_config,不 import 本檔 → 無 import cycle。
from src.data.proxy.yf_proxy import _proxy_env
from src.data.proxy.yf_proxy import _history_or_raise  # X1-n1:同 K 線那支的失敗判準（含 HTTP 回應）
from shared.fail_cooldown import (CachedFailure as _CachedFailure, FailCooldown as _FailCooldown,
                                  NO_HIT as _FC_NO_HIT)


# v18.352 PR-Q2 — S-PROV-1 phase 19 helper
# fetcher (sitca_expense / yahoo_tw_holdings / etf_holdings / etf_zh_name)
# (#1208:sitca_manager 已移除;#1208 PR2:moneydj_expense / etf_underlying_index 已移除)
# 共用一個 stderr audit trail。介面 0 改:fetcher return 不動。
# P2-1 v18.380:_prov_log 統一收攏至 src/data/core/provenance.py(原 3 處同名異簽名)
from src.data.core.provenance import prov_log as _prov_log_unified
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


def _prov_log(fn_name: str, source: str, ticker: str, result_summary: str):
    """§2.2 provenance — backward-compat shim,thin wrapper to unified SSOT。"""
    try:
        _prov_log_unified(fn_name, source, result_summary, ticker=ticker)
    except Exception:
        pass


import re as _re_suffix

_TW_SUFFIX_RE = _re_suffix.compile(r'\.(two|tw)$', _re_suffix.IGNORECASE)


def _norm_tw_suffix(ticker) -> str:
    """去前後空白＋把結尾 `.tw` / `.two` 後綴**大小寫不敏感**正規化為 `.TW` / `.TWO`。

    XV-V1（客戶 2026-10-28 裁示）：原寫法（字串取代 `.tw`→`.TW`）對小寫 `.two`
    會產生 `00679b.TWo`（後綴未正規化）。本函式只動後綴、不動代碼本體
    （不改大小寫、不補前導零、不加減後綴）。
    """
    _t = (ticker or '').strip()
    return _TW_SUFFIX_RE.sub(lambda m: '.' + m.group(1).upper(), _t)


def _fetch_news_for(ticker: str, name: str = "", n: int = 4) -> str:
    """抓取個股/ETF 相關新聞，回傳格式化字串。失敗時回傳空字串。
    走 NAS 中繼站 → Squid proxy(帶 CONSENT cookie 繞 Google 同意頁) → 直連。"""
    try:
        import feedparser as _fp
        import html as _h
        from urllib.parse import quote as _uq
    except ImportError:
        return ""
    try:
        from src.data.proxy import fetch_url as _furl, nas_relay_fetch as _nasf
    except ImportError:
        _furl = _nasf = None
    _feeds = [
        f'https://news.google.com/rss/search?q={_uq(f"{ticker} {name}".strip())}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant',
        f'https://news.google.com/rss/search?q={_uq(f"Taiwan ETF {ticker}".strip())}&hl=en-US&gl=US&ceid=US:en',
    ]
    _hdr = {'Cookie': 'CONSENT=YES+cb; SOCS=CAI',
            'Accept': 'application/rss+xml, application/xml;q=0.9, */*;q=0.5'}
    _out = []
    for _url in _feeds:
        try:
            _fd = None
            if _nasf is not None:
                _rr = _nasf(_url, timeout=15)
                if _rr is not None:
                    _fd = _fp.parse(_rr.content)  # 餵 bytes（避免 str+encoding 宣告被拒解析）
            if (_fd is None or not getattr(_fd, 'entries', None)) and _furl is not None:
                _rs = _furl(_url, headers=_hdr, timeout=10)
                if _rs is not None:
                    _fd = _fp.parse(_rs.content)
            if _fd is None or not getattr(_fd, 'entries', None):
                _fd = _fp.parse(_url, request_headers=_hdr)
            for _e in _fd.entries:
                _t = _h.unescape(_e.get('title', '')).strip()
                _p = str(_e.get('published', ''))[:10]
                if _t:
                    _out.append(f'- {_t}（{_p}）')
                if len(_out) >= n:
                    break
        except Exception:
            pass
        if len(_out) >= n:
            break
    return '\n'.join(_out[:n]) if _out else '（暫無相關新聞）'


# ── 存股規格 條件 B：台灣 ETF 發行價對照表（用於破發檢測）──────
# v19.174 去識別化：原規格代號為作者姓名縮寫，改為中性描述
# 台灣常見 ETF 發行價（多為 10/15/20/30/40 元）；債券 ETF 多為 40 元
_TW_ETF_LAUNCH_PRICE = {
    '0050': 36.98, '0051': 25.57, '0052': 36.99, '0053': 22.20,
    '0055': 12.95, '0056': 25.20, '0057': 38.10,
    '006203': 25, '006204': 30, '006208': 30, '00646': 20,
    '00692': 20, '00701': 20, '00713': 20, '00730': 20,
    '00731': 20, '00733': 20, '00735': 20, '00850': 20,
    '00878': 15, '00881': 15, '00882': 15, '00891': 15,
    '00892': 15, '00893': 15, '00895': 15, '00896': 15,
    '00897': 15, '00898': 15, '00899': 15, '00900': 15,
    '00901': 15, '00902': 15, '00903': 15, '00904': 15,
    '00905': 15, '00907': 15, '00910': 15, '00911': 15,
    '00912': 15, '00913': 15, '00915': 15, '00916': 15,
    '00918': 15, '00919': 20, '00920': 15, '00921': 15,
    '00922': 15, '00923': 15, '00924': 15, '00925': 15,
    '00927': 15, '00929': 15, '00930': 15, '00932': 15,
    '00934': 10, '00935': 10, '00936': 10, '00939': 15,
    '00940': 10, '00941': 10, '00942B': 15, '00943': 15,
    '00944': 10, '00945B': 15, '00946': 10, '00947': 10,
    # 債券 ETF 多為 40 元起始
    '00679B': 40, '00687B': 40, '00696B': 40, '00697B': 40,
    '00710B': 40, '00711B': 40, '00712':  20, '00714':  30,
    '00718B': 40, '00719B': 40, '00720B': 40, '00721B': 40,
    '00722B': 40, '00723B': 40, '00724B': 40, '00725B': 40,
    '00726B': 40, '00727B': 40, '00772B': 40, '00773B': 40,
    '00777B': 40, '00778B': 40, '00779B': 40, '00780B': 40,
    '00781B': 40, '00782B': 40, '00783B': 40, '00784B': 40,
    '00785B': 40, '00786B': 40, '00787B': 40, '00788B': 40,
    '00795B': 40, '00834B': 40, '00836B': 40, '00837B': 40,
    '00840B': 40, '00845B': 40, '00846B': 40, '00847B': 40,
    '00848B': 40, '00849B': 40, '00853B': 40, '00857B': 40,
    '00859B': 40, '00860B': 40, '00862B': 40, '00863B': 40,
    '00864B': 40, '00865B': 40, '00867B': 40, '00870B': 40,
    '00883B': 40, '00890B': 40, '00937B': 40,
}


def _get_etf_launch_price(ticker: str, df: "pd.DataFrame|None" = None):
    """取得 ETF 發行價（用於存股規格條件 B 破發檢測；v19.174 去識別化，原代號為作者姓名縮寫）。

    優先序：
    1. 內建台灣 ETF 對照表（最精準）
    2. df 首個交易日收盤價（已還原權息，僅供 fallback 估算）

    Returns
    -------
    float | None
    """
    from shared.etf_codes import bare_etf_code as _bare
    _code = _bare(ticker)
    _v = _TW_ETF_LAUNCH_PRICE.get(_code)
    if _v is not None:
        return float(_v)
    # fallback：用 df 第一筆收盤估算（僅當美股 ETF / 未收錄者）
    try:
        if df is not None and len(df) > 0:
            return float(df['Close'].iloc[0])
    except Exception:
        pass
    return None


#: `df.attrs["price_basis"]` 的值 —— 「這個 Close 是**還原權息價**」。
#: 含息總報酬把「價差本身已含息」當前提,這個標記就是那個前提的機器可讀出處
#: (§2.2 血緣)。想新增「原始價」來源請用**另一個值**並且**不要**餵給總報酬算式,
#: 不要就地把這個字串改掉 —— 那會讓三個算式同時改變意思而沒有任何一條測試變紅。
PRICE_BASIS_ADJUSTED = "adjusted"

#: 批 Z48（2026-10-13）：`_fetch_etf_price_max_cached()` 那行 `df.ffill()` 把 **Close** 欄的 NaN 用前值補掉
#: 的那幾天（`'YYYY-MM-DD'` 升冪 tuple）。**只附加、不改值**：ffill 與回傳值對所有 caller 與修前相同；
#: 沒有任何一天被補時**不放這個鍵**（attrs 也與修前相同）。開頭沒有前值可補的 NaN 不算（它仍是 NaN，
#: 由使用端自己看得到）。用途：VaR（L3 `portfolio_deep_service`）要分得出「這一天原本沒有收盤價」——
#: 客戶 2026-10-13 裁示不得把異常值換成前值後照算，而補過之後在值上已經分不出來。
PRICE_CLOSE_FFILLED_ATTR = "close_ffilled_days"


def _close_ffilled_days(df: pd.DataFrame) -> tuple:
    """`df.ffill()` **之前**呼叫：Close 為 NaN、但 ffill 後會有值的那幾天（補值前後對照，只讀不改）。"""
    if "Close" not in getattr(df, "columns", ()):
        return ()
    _c = df["Close"]
    if not isinstance(_c, pd.Series):
        return ()
    _filled = (_c.isna() & _c.ffill().notna()).to_numpy()
    return tuple(pd.Timestamp(_d).strftime("%Y-%m-%d") for _d in df.index[_filled])

# v18.228 P1-S1：fetch_etf_price 跨 tab period 集中
# 原本 cache key = (ticker, period)，同檔 ETF 因 1y/5y/10y 不同 period 重抓 2~3 次。
# 改為單一 'max' fetch + 記憶體內切片，cache key 只剩 ticker。
_PERIOD_TO_DAYS = {
    '5d': 7, '1mo': 31, '3mo': 93, '6mo': 186,
    '1y': 365, '2y': 365 * 2, '3y': 365 * 3, '5y': 365 * 5,
    '10y': 365 * 10, 'ytd': 366, 'max': None,
}


@st.cache_data(ttl=TTL_1HOUR, max_entries=20)
def _fetch_etf_price_max_cached(ticker: str) -> pd.DataFrame:
    """`_fetch_etf_price_max()` 的快取層。**抓取拋例外一律往上拋,不回空 df**
    （Q3-r5 2026-09-27,CLAUDE.md §1.A-3(a)「只快取成功結果」;st.cache_data 不快取例外）。
    成功路徑與 TTL 與修前逐字相同。yfinance 沒拋、只回空 → 照舊回空 df（並快取）——
    批 Y1 X1-n1／X1-n10(2026-10-03)起例外:該次 K 線回應是 5xx／401／403、或 200 但 body 為 `null`
    → 經 `_history_or_raise` 改拋例外(＝失敗,不入快取、外層冷卻並帶失敗旗標)。其餘回空照舊(分不出來,不猜)。

    以下為原 docstring。

    共用底層 — 一次抓 period='max'，供 fetch_etf_price 切片。

    v18.228 集中化：portfolio / single / grp_compare / backtest 跨 tab 同檔
    ETF 從 2~3 次 yfinance call → 1 次（cache key 只剩 ticker）。

    S-PROV-1 v18.251 phase 7:成功時 df.attrs 含 source/fetched_at(§2.2)。

    2026-08-25 加 `attrs["price_basis"]`(見 `PRICE_BASIS_ADJUSTED`):
    **「這個 Close 是還原價」這件事的機器可讀標記**。含息總報酬
    (`etf_calc.calc_total_return_1y` / `dividend_station.total_return_pct` /
    `calc_avg_yield`)整個建立在這個前提上,但在此之前它只存在於
    `auto_adjust=True` 那一個字面值和幾句 docstring 裡 —— 一旦有人把取價
    改路由到別的 fetcher(FinMind / TWSE 原始價),釘 `auto_adjust` 的測試
    仍然全綠,因為它釘的那一行已經不在路徑上了。
    守衛:`tests/test_etf_price_basis_invariant.py`(不變量 = 餵給總報酬算式的
    價格必須來自帶本標記的來源;新來源要進 allow-list 就得**實際被執行**
    並證明自己既蓋章、又真的向上游要了還原價)。
    """
    # 走 NAS proxy(_proxy_env:臨時設 HTTPS/HTTP_PROXY,finally 還原)避開
    # Yahoo 海外 IP 封鎖 → 原本直呼致 0050.TW 空 df「找不到歷史/價格資料」。
    # D2-f54:raise_errors=True — 網路/代理錯誤往上拋、不入快取;yfinance 自己回報「沒有資料」
    # → 照舊回空 df。舊/新版不認參數 → 修前呼叫。
    # X1-n1(批 Y1,2026-10-03,§1.A-3(a)):改經 `yf_proxy._history_or_raise`(上述判準由它承接、
    # 邏輯相同,不再複寫一份)—— 另看本次 K 線請求的 HTTP 回應(D2-f36／X1-n10):5xx／401／403、或 200 但 body 為
    # `null` → 失敗(往上拋、不入快取、外層冷卻)。修前這種回應被當「沒資料」快取 TTL_1HOUR。
    with _proxy_env():
        _tk = yf.Ticker(ticker)
        df = _history_or_raise(_tk, ticker, 'max', auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame()
    df.index = pd.to_datetime(df.index).tz_localize(None)
    _ffilled = _close_ffilled_days(df)      # 批 Z48：補值**之前**記下 Close 被補的那幾天
    out = df.ffill()
    # S-PROV-1 v18.251:provenance via DataFrame.attrs(§2.2)
    out.attrs["source"] = f"Yahoo:{ticker}:history_max_adj"
    out.attrs["fetched_at"] = pd.Timestamp.now('UTC').isoformat()
    # 還原價標記 —— 蓋在「向上游要 auto_adjust=True 的**同一個函式**」裡,
    # 這樣「有標記」與「真的要了還原價」不會各自漂移(§2.2 血緣)。
    out.attrs["price_basis"] = PRICE_BASIS_ADJUSTED
    if _ffilled:
        out.attrs[PRICE_CLOSE_FFILLED_ATTR] = _ffilled
    return out


#: Q3-r5:取價失敗的退避（§1.A-3(b)）。冷卻期內同一檔不重打 Yahoo,回同一則失敗旗標。
_price_fail_cooldown = _FailCooldown()


def _fetch_etf_price_max(ticker: str) -> pd.DataFrame:
    """共用底層(取價) —— 快取在 `_fetch_etf_price_max_cached`;**本函式不快取**。

    Q3-r5(2026-09-27):修前失敗的空 df 被快取 TTL_1HOUR（Yahoo 恢復後 VaR 卡最長紅
    1 小時）。現在失敗不入快取;失敗後 `shared.fail_cooldown.FAIL_COOLDOWN_SEC` 秒內
    同一檔不重抓（退避）,直接回同一則失敗旗標;成功一次即解除。回傳形狀與修前相同：
    成功 → 快取的 df;失敗 → 空 df ＋ `attrs[PRICE_FETCH_FAILED_ATTR]`。
    `.clear()` 同時清快取層與退避紀錄。
    """
    _hit, _gen = _price_fail_cooldown.begin(ticker)
    if _hit is not _FC_NO_HIT:
        return _hit
    try:
        _df = _fetch_etf_price_max_cached(ticker)
    except Exception as e:
        # S-H3 v18.244:L1 不可 st.error → 改 print log,caller 依 empty DataFrame 判斷
        print(f'[etf_fetch] ❌ 無法取得 {ticker} 價格:{type(e).__name__}: {scrub_secrets(str(e))}')
        # Q3(2026-09-26):在 `attrs` 掛失敗旗標,讓**要求分辨**的 caller(`fetch_etf_price(..., failed=[])`)
        # 分得出「抓取失敗」與「yfinance 回空」;不要求的 caller 拿到的跟修前一樣(見下)。
        _empty = pd.DataFrame()
        _empty.attrs[PRICE_FETCH_FAILED_ATTR] = f'{type(e).__name__}: {e}'
        return _price_fail_cooldown.fail(ticker, _gen, _empty)
    _price_fail_cooldown.success(ticker)
    return _df


def _clear_etf_price_max() -> None:
    getattr(_fetch_etf_price_max_cached, "clear", lambda: None)()
    _price_fail_cooldown.clear()


_fetch_etf_price_max.clear = _clear_etf_price_max


#: `_fetch_etf_price_max()` 接住例外時,回傳的空 DataFrame 在 `attrs` 裡帶的鍵。
#: 值 ＝ `"{例外型別}: {訊息}"`。**只有拋過例外才有** —— yfinance 沒拋例外、只回空的那一種
#: **沒有**(那與「這檔沒有那段歷史」在這一層分不出來,不猜;同 `DIVIDENDS_FETCH_FAILED_ATTR`)。
#: 批 Y1(2026-10-03)起:回空但該次 K 線回應是 5xx／401／403、或 200 但 body 為 `null` →
#: `_history_or_raise` 改拋例外,因此**有**這個鍵(＝抓取失敗)。
PRICE_FETCH_FAILED_ATTR = "fetch_failed"


def fetch_etf_price(ticker: str, period: str = '5y', *,
                    failed: list | None = None) -> pd.DataFrame:
    """取得 ETF 歷史價格（auto_adjust=True 還原權息）。

    v18.228 起改為共用 'max' 底層 + 記憶體切片。公開簽章不變，呼叫端 0 改動。
    S-PROV-1 v18.251:provenance attrs 從底層繼承(切片後顯式 copy 保留)。
    Phase 2 pandera Priority 1 v18.433:log-mode schema validation(yfinance 大寫,
    normalize_case=True);失敗只 stderr log,不擋 caller。

    Q3(2026-09-26)`failed=`:**加性參數;預設 `None` → 回傳值與修前逐位元組相同**
    (抓取失敗時照舊回一個 `attrs` 為空的空 DataFrame)。傳一個 list 進來 → 抓取
    **拋過例外**(含快取中的那一次失敗)時把 `"{例外型別}: {訊息}"` append 進去,
    回傳值不變。yfinance 只回空、沒拋例外 → **不 append**(分不出來,不猜)——
    批 Y1(2026-10-03)起例外:回空但該次 K 線回應是 5xx／401／403、或 200 但 body 為 `null`
    → 算抓取失敗、**會 append**。
    ⚠️ 不改快取鍵(仍是 `_fetch_etf_price_max(ticker)`),一次都不多打上游。
    """
    df = _fetch_etf_price_max(ticker)
    if df.empty:
        _fail = df.attrs.get(PRICE_FETCH_FAILED_ATTR)
        if not _fail:
            return df
        if failed is not None:
            failed.append(str(_fail))
        return pd.DataFrame()       # 修前的失敗回傳就是它(`attrs` 為空)
    days = _PERIOD_TO_DAYS.get(period, 365 * 5)
    if days is None or len(df) == 0:
        result = df
    else:
        cutoff = df.index.max() - pd.Timedelta(days=days)
        result = df.loc[df.index >= cutoff]
        # v18.251 S-PROV-1:.loc 切片可能 lose attrs,顯式 copy 保留血緣
        result.attrs = dict(df.attrs)
    # Phase 2 pandera Priority 1 v18.433:log-mode schema validation
    try:
        from shared.schemas import validate_in_log_mode, OHLCVSchema
        result = validate_in_log_mode(result, OHLCVSchema,
                                       label=f'fetch_etf_price:{ticker}:{period}',
                                       normalize_case=True)
    except Exception:
        pass
    return result


#: `fetch_etf_dividends()` 抓取失敗時，回傳的空 Series 在 `attrs` 裡帶的鍵。
#: 值 ＝ `"{例外型別}: {訊息}"`。**只有失敗才有這個鍵** —— 成功（含「真的沒配息」）一律沒有。
DIVIDENDS_FETCH_FAILED_ATTR = "fetch_failed"

#: 失敗退避（CLAUDE.md §1.A-3(b)「失敗時退避，不連續轟炸來源」）：某檔配息抓取失敗後，
#: 這段秒數內 `fetch_etf_dividends()` 直接回帶旗標的空 Series、**不再打 Yahoo**。
#: ⚠️ 刻意比 `shared/ttls.py` 任何一個 TTL 都短（最短 `TTL_10MIN`）—— 目的只是擋住
#: 同一輪／連續幾次 rerun 對同一檔的重複打擊，不是把失敗凍成長時間的答案（§1.A-3(a)）。
#: 故不放進 `shared/ttls.py`（那裡是 `@st.cache_data(ttl=N)` 的 SSOT，語意不同）。
_DIVIDENDS_FAIL_COOLDOWN_SEC: float = 180.0

#: {ticker: (time.monotonic() 失敗時點, 失敗訊息)}。成功即移除。多 session 共用同一進程 → 加鎖。
_dividends_fail_until: dict[str, tuple[float, str]] = {}
#: {ticker: 成功次數}。防競態：A 抓取失敗、B 同時成功並清掉紀錄，之後 A 才寫入失敗
#: → 下一位會在 B 的成功已快取的情況下拿到 180 秒的假失敗。A 抓之前記下世代，
#: 寫失敗時世代已變（有人成功過）就不寫。兩個 dict 一律在同一把鎖下讀寫。
_dividends_success_gen: dict[str, int] = {}
_dividends_fail_lock = _threading_div.Lock()


@st.cache_data(ttl=TTL_1HOUR, max_entries=10)
def _fetch_etf_dividends_cached(ticker: str) -> pd.Series:
    """`fetch_etf_dividends()` 的快取層。**抓取失敗一律往上拋，不回空序列。**

    ⚠️ 為什麼要拋（CLAUDE.md §1.A-3(a)「只快取成功結果」）：`st.cache_data`
    只快取「正常回傳」的值，例外不入快取。原本失敗在這一層就被吞成空 Series，
    那個空 Series 會被快取 `TTL_1HOUR` —— 一次網路抖動就被凍成一小時的
    「這檔沒有配息」。拋出去之後下一次呼叫會重抓。
    ⚠️ yfinance **沒拋例外、只回空的 `.dividends`** 時，本層照舊回空 Series
    （並快取）—— 那與「真的沒配息」在這一層**分不出來**，不猜（§1）。
    """
    # 同 _fetch_etf_price_max:走 NAS proxy(_proxy_env)避開 Yahoo 海外 IP 封鎖。
    # 否則配息回空 → 葡萄串「月月領」覆蓋全變缺口、每檔 no_data。無 proxy 時 no-op。
    with _proxy_env():
        divs = yf.Ticker(ticker).dividends
    if divs.empty:
        return pd.Series(dtype=float)
    divs.index = pd.to_datetime(divs.index).tz_localize(None)
    # S-PROV-1 v18.251:provenance via Series.attrs
    divs.attrs["source"] = f"Yahoo:{ticker}:dividends"
    divs.attrs["fetched_at"] = pd.Timestamp.now('UTC').isoformat()
    return divs


def fetch_etf_dividends(ticker: str) -> pd.Series:
    """取得 ETF 歷史配息。

    S-PROV-1 v18.251:成功時 s.attrs 含 source/fetched_at(§2.2)。

    失敗時仍回空 Series（**既有 caller 行為不變**），但 `attrs` 帶
    `DIVIDENDS_FETCH_FAILED_ATTR` —— 需要分辨「抓不到」與「沒配息」的 caller
    讀這個鍵；不需要的 caller 看到的跟以前一模一樣。**本函式本身不快取**
    （快取在 `_fetch_etf_dividends_cached`），所以失敗不會被凍住、`attrs` 也不會
    經過快取序列化。失敗後 `_DIVIDENDS_FAIL_COOLDOWN_SEC` 秒內同一檔**不重抓**
    （退避，§1.A-3(b)），直接回同一則失敗旗標；成功一次即解除。
    """
    _now = _time_div.monotonic()
    with _dividends_fail_lock:
        _prev = _dividends_fail_until.get(ticker)
        _gen = _dividends_success_gen.get(ticker, 0)
    if _prev is not None and _now - _prev[0] < _DIVIDENDS_FAIL_COOLDOWN_SEC:
        # 退避中：不打 Yahoo、不重複 log（那次失敗已經 log 過），旗標照帶同一則訊息。
        return _failed_dividends(_prev[1])
    try:
        _divs = _fetch_etf_dividends_cached(ticker)
    except Exception as e:
        _msg = f"{type(e).__name__}: {e}"
        with _dividends_fail_lock:
            if _dividends_success_gen.get(ticker, 0) == _gen:   # 期間沒有人成功過才記
                _dividends_fail_until[ticker] = (_time_div.monotonic(), _msg)
        # §1:不靜默吞 —— L1 不可 st.error,改 print log + attrs 旗標（每次真的失敗 log 一次）
        print(f'[etf_fetch] ❌ 無法取得 {ticker} 配息:{_msg}'
              f'（{_DIVIDENDS_FAIL_COOLDOWN_SEC:g} 秒內不重抓）')
        return _failed_dividends(_msg)
    with _dividends_fail_lock:
        _dividends_success_gen[ticker] = _dividends_success_gen.get(ticker, 0) + 1
        _dividends_fail_until.pop(ticker, None)
    return _divs


def _failed_dividends(msg: str) -> pd.Series:
    """`fetch_etf_dividends()` 失敗時的回傳：空 Series（同修前）＋ `attrs` 失敗旗標。"""
    _empty = pd.Series(dtype=float)
    _empty.attrs[DIVIDENDS_FETCH_FAILED_ATTR] = msg
    return _empty


@st.cache_data(ttl=TTL_1HOUR, max_entries=10)
def fetch_etf_info(ticker: str) -> dict:
    """取得 ETF 基本資訊（費用率 / Beta / AUM）。

    唯一來源：yfinance.info（Beta／AUM／費用率）。缺欄照實缺（None），不補 0。
    （Issue #1208 PR2:原 MoneyDJ Basic0004 補位已移除。費用率完整備援鏈見
    `get_etf_expense_ratio_safe`：SITCA → 元大(主動式) → yfinance。）

    S-PROV-1 v18.253:回傳 dict 含 source + fetched_at 兩個 key(§2.2)。
    """
    # S-PROV-1 v18.253:provenance
    _fetched_at = pd.Timestamp.now('UTC').isoformat()
    try:
        _info = yf.Ticker(ticker).info or {}
        _src = f"Yahoo:{ticker}:info"
    except Exception:
        _info = {}
        _src = f"Yahoo:{ticker}:info:failed"

    # Issue #1208 PR2:原「缺 AUM／費用率時以 MoneyDJ Basic0004 補位」已移除。
    # AUM／費用率只來自 yfinance.info;缺值照實缺（不補 0、不猜值）,由 caller 顯示 N/A。
    # S-PROV-1 v18.253:provenance
    _info['source'] = _src
    _info['fetched_at'] = _fetched_at
    return _info


def fetch_sitca_expense_ratio(ticker: str, *, attempts: int = 1):
    """從 SITCA 投信投顧公會抓台股 ETF 內扣費用率（Primary，海外 IP 走 NAS proxy）。

    URL: https://www.sitca.org.tw/ROC/Industry/IN2211.aspx?pid=IN2222_01

    Returns
    -------
    float | None  比例形式（0.0036 = 0.36%）；找不到 ticker 或抓取失敗回 None。
    """
    from src.data.proxy import fetch_url as _fu_sit
    import io as _io_sit
    import pandas as _pd_sit, re as _re_sit
    from shared.etf_codes import bare_etf_code as _bare
    _t = _bare(ticker)
    # 代號形態：純數字（0050、00878）或「數字＋字母後綴」（主動式 00982A、00980A）。其他形態 → 不查。
    # ⚠️ 不再剝字母後綴去比對純數字列：00982A 與 00982 是不同商品，剝後比對會取到別檔費用率（錯值）。
    #    帶後綴者只接受表內**完全相同**的代號字串；表內沒有該列 → None（缺值照實，§1 Fail Loud）。
    if not _re_sit.fullmatch(r'\d+[A-Za-z]*', _t or ''):
        return None
    _t_suffixed = not _t.isdigit()
    _t_up = _t.upper()
    try:
        r = _fu_sit(
            'https://www.sitca.org.tw/ROC/Industry/IN2211.aspx?pid=IN2222_01',
            timeout=15, attempts=attempts,
        )
        if r is None or r.status_code != 200:
            return None
        r.encoding = 'utf-8'
        # ASP.NET 頁面通常一張總費用率表；多表都試找含「代號」+「費用率」欄位的那張
        tables = _pd_sit.read_html(_io_sit.StringIO(r.text))   # pandas 3：字串字面 HTML 一律當路徑 → 必須包 StringIO
        # ticker 標準化：去掉 leading 0（治 pandas 把 "0050" parse 成 int 50 的場景）
        _tn = _t.lstrip('0') or '0'
        for tbl in tables:
            # 注意：column 可能是 MultiIndex tuple，比對用 str(c)，但取值用原物件 c
            code_col = next((c for c in tbl.columns
                             if any(k in str(c) for k in ('代號', 'ETF', 'Code'))), None)
            rate_col = next((c for c in tbl.columns
                             if '費用率' in str(c) or '費用比率' in str(c)), None)
            if code_col is None or rate_col is None:
                continue
            _cells = tbl[code_col].astype(str).str.strip().str.upper()
            if _t_suffixed:
                # 帶字母後綴：只認完全相同的代號字串（不做任何剝字母／去 0）
                row = tbl[_cells == _t_up]
            else:
                # 純數字：cell 必須「整格都是數字」（排除 00982A 之類帶字母的另一檔），
                # 雙向 leading-zero 容忍：cell 也 strip leading 0 後比對
                _is_num = _cells.str.fullmatch(r'\d+')
                _norm = _cells.str.lstrip('0').replace('', '0')
                row = tbl[_is_num & (_norm == _tn)]
            if row.empty:
                continue
            raw = str(row[rate_col].iloc[0])
            m = _re_sit.search(r'(\d+(?:\.\d+)?)', raw)
            if not m:
                continue
            v = float(m.group(1))
            # SITCA 表格數字常見已是百分比（0.36 = 0.36%），標準化成「比例」回傳
            print(f'[SITCA/expense] ✅ {_t} = {v}% (col={rate_col})')
            _prov_log('fetch_sitca_expense_ratio', 'SITCA:IN2222_01', _t, f'{v/100.0:.6f}')
            return v / 100.0
        print(f'[SITCA/expense] ⚠️ {_t} 未找到符合 column 的表格 (tables={len(tables)})')
        _prov_log('fetch_sitca_expense_ratio', 'SITCA:IN2222_01', _t, 'None:no-match')
        return None
    except Exception as e:
        print(f'[SITCA/expense] ❌ {_t}: {type(e).__name__}: {scrub_secrets(str(e))}')
        _prov_log('fetch_sitca_expense_ratio', 'SITCA:IN2222_01', _t, f'None:exc:{type(e).__name__}')
        return None


def _fetch_holdings_yahoo_tw(symbol_yf: str):
    """台灣 Yahoo 股市 ETF 持股頁（國內版 Yahoo，海外 IP 可直連）。

    URL：https://tw.stock.yahoo.com/quote/{symbol}/holding
    symbol_yf：yfinance 格式代號（如 '00980A.TW' / '0050.TW'）。
    解析雙策略：① 頁面內嵌 JSON（名稱+權重鍵）② BeautifulSoup 表格列（中文名 + n.nn%）。
    回 {個股名稱: 權重%} 或 None（抓不到 / 解析不出）。
    """
    import re as _re_y
    try:
        from src.data.proxy import fetch_url as _fu_y
    except Exception:
        return None
    _url = f'https://tw.stock.yahoo.com/quote/{symbol_yf}/holding'
    try:
        _r = _fu_y(_url, timeout=15, attempts=2)
    except Exception as _e:
        print(f'[Holdings/YahooTW] fetch 異常 {symbol_yf}: {type(_e).__name__}: {scrub_secrets(str(_e))}')
        return None
    if _r is None or getattr(_r, 'status_code', None) != 200:
        print(f'[Holdings/YahooTW] {symbol_yf} 無回應 / 非 200')
        return None
    try:
        _r.encoding = 'utf-8'
    except Exception:
        pass
    _html = _r.text or ''
    _out = {}
    # ── 策略 A：頁面內嵌 JSON（名稱鍵 + 權重鍵就近配對）──
    for _m in _re_y.finditer(
        r'"(?:name|symbolName|holdingName|stockName)"\s*:\s*"([^"]{1,40})"'
        r'[^{}]{0,200}?"(?:weighting|holdingPercent|percent|weight|ratio)"'
        r'\s*:\s*"?([0-9]+(?:\.[0-9]+)?)"?',
        _html
    ):
        _nm = _m.group(1).strip()
        try:
            _w = float(_m.group(2))
        except ValueError:
            continue
        if _w <= 1.5:           # 小數表示（0.05）→ 轉百分比
            _w *= 100
        if _nm and not _nm.isdigit() and 0 < _w <= 100 and _nm not in _out:
            _out[_nm] = round(_w, 4)
        if len(_out) >= 60:
            break
    if _out:
        print(f'[Holdings/YahooTW] ✅(JSON) {symbol_yf} {len(_out)} 檔')
        return _out
    # ── 策略 B：表格純文字（中文股名 + n.nn% 同列）──
    try:
        from bs4 import BeautifulSoup as _BS_y
        _txt = _BS_y(_html, 'html.parser').get_text(' ', strip=True)
        for _m in _re_y.finditer(
            r'([一-鿿][一-鿿A-Za-z0-9&\.\-]{1,29})\s+'
            r'([0-9]{1,2}\.[0-9]{1,2})\s*%', _txt
        ):
            _nm = _m.group(1).strip()
            try:
                _w = float(_m.group(2))
            except ValueError:
                continue
            if (_nm and not _nm.isdigit() and 0 < _w <= 100
                    and _nm not in _out
                    and _nm not in ('持股權重', '權重', '比例', '持股比例')):
                _out[_nm] = _w
            if len(_out) >= 60:
                break
    except Exception as _eb:
        print(f'[Holdings/YahooTW] BS 解析異常 {symbol_yf}: {type(_eb).__name__}: {scrub_secrets(str(_eb))}')
    if _out:
        print(f'[Holdings/YahooTW] ✅(HTML) {symbol_yf} {len(_out)} 檔')
        _prov_log('_fetch_holdings_yahoo_tw', 'Yahoo:tw.stock:quote/holding',
                  symbol_yf, f'dict:{len(_out)}items')
        return _out
    print(f'[Holdings/YahooTW] ⚪ {symbol_yf} 頁面無可解析持股')
    _prov_log('_fetch_holdings_yahoo_tw', 'Yahoo:tw.stock:quote/holding',
              symbol_yf, 'None:no-match')
    return None


def _enrich_tw_holding_name(raw_name: str, symbol) -> str:
    """持股顯示成「中文名 (代碼)」。

    - symbol 形如 '2330.TW'：台股代號（4-6 碼數字，末可帶字母）→ 以
      stock_names.get_stock_name 補中文；查無中文時退回「原名 (代碼)」至少帶出代碼。
    - 海外成分股（如美股 ETF 的 AAPL）或無法判別 → 原樣回傳，不畫蛇添足。
    """
    import re as _re_n
    from shared.etf_codes import bare_etf_code as _bare
    _code = _bare(symbol)
    if not _re_n.fullmatch(r'\d{4,6}[A-Z]?', _code):
        return raw_name
    _zh = ''
    try:
        from src.config import get_stock_name as _gsn
        _zh = _gsn(_code) or ''
    except Exception:
        _zh = ''
    if _zh and _re_n.search(r'[一-鿿]', _zh):
        return f'{_zh} ({_code})'
    return f'{raw_name} ({_code})'


@st.cache_data(ttl=TTL_1DAY, show_spinner=False)
def fetch_etf_holdings(ticker: str):
    """抓 ETF 成份股清單（個股名稱 → 權重 %）。台股 ETF 為主，海外 ETF 走 yfinance 兜底。

    多段備援（按順序嘗試，任一成功即返回）：
      1. yfinance `.funds_data.top_holdings` — 海外 ETF 主源；台股通常 None
      1.5 台灣 Yahoo 股市 /quote/{sym}/holding — 台股 ETF 主源（海外 IP 可直連）
      2. 全失敗回 None（UI 端標 ⚪ N/A）
      （Issue #1208 PR2:原 MoneyDJ Basic0007/0008/RankA0001 備源（含 curl_cffi 模擬
      chrome 直連）已移除。）

    Returns
    -------
    dict[str, float] | None
        key=個股名稱（中/英文），value=權重百分比（如 5.23 代表 5.23%）
        無資料 / 抓取失敗回 None。

    Cache
    -----
    TTL 86400 秒（1 日），因 ETF 成份股月度才更新。
    """
    _t = _norm_tw_suffix(ticker)
    if not _t:
        return None
    _t_yf = _t if '.' in _t else (f'{_t}.TW' if _t.isdigit() else _t)

    # ── 1. yfinance funds_data（海外 ETF 主源）──────────────────
    try:
        _yt = yf.Ticker(_t_yf)
        _fd = getattr(_yt, 'funds_data', None)
        if _fd is not None:
            _th = getattr(_fd, 'top_holdings', None)
            if _th is not None and hasattr(_th, 'iterrows') and not _th.empty:
                _out = {}
                for _idx, _row in _th.iterrows():
                    _name = str(_row.get('Name', _idx) or _idx).strip()
                    _sym  = _row.get('Symbol', _idx)  # top_holdings index 多為代號
                    _w_raw = _row.get('Holding Percent', _row.get('% of Net Assets', None))
                    if _w_raw is None or _name == '':
                        continue
                    try:
                        _w = float(_w_raw)
                    except (TypeError, ValueError):
                        continue
                    # yfinance 多以小數表示（0.05 = 5%）；> 1 視為已是百分比
                    if _w <= 1.5:
                        _w = _w * 100
                    if _w > 0:
                        _out[_enrich_tw_holding_name(_name, _sym)] = round(_w, 4)
                if _out:
                    print(f'[Holdings/yf] ✅ {_t_yf} {len(_out)} 檔')
                    _prov_log('fetch_etf_holdings', 'yfinance:funds_data:top_holdings',
                              _t_yf, f'dict:{len(_out)}items')
                    return _out
    except Exception as _ey:
        print(f'[Holdings/yf] {_t_yf}: {type(_ey).__name__}: {scrub_secrets(str(_ey))}')

    # ── 1.5 台灣 Yahoo 股市（國內版 Yahoo，台股 ETF 主源）────────
    # Yahoo CDN 海外 IP 可直連
    _yh = _fetch_holdings_yahoo_tw(_t_yf)
    if _yh:
        _prov_log('fetch_etf_holdings', 'Yahoo:tw:holding(via _fetch_holdings_yahoo_tw)',
                  _t_yf, f'dict:{len(_yh)}items')
        return _yh

    print(f'[Holdings] ❌ {_t} — yfinance／台灣 Yahoo 皆無持股')
    _prov_log('fetch_etf_holdings', 'all-sources-failed', _t, 'None:all-fail')
    return None


# ══════════════════════════════════════════════════════════════
# 主動式 ETF 判別（PR — claude/etf-weakness-manager；經理人查詢已隨 #1208 移除）
# ══════════════════════════════════════════════════════════════
# 主動式台股 ETF 白名單（代號末多帶字母 A/D/T；2024-2026 元大/復華/野村等募集）
# 補：純數字代號的主動式 ETF（如未來新版）需手動加進來
_ACTIVE_TW_ETF_WHITELIST = {
    # 元大主動式系列（2024 Q4 ~ 2026）
    '00980A', '00982A', '00984A', '00989A', '00992A',
    '00982T', '00980D',
    # 復華 / 國泰 / 中信 / 野村 主動式（補充清單，依公告陸續加入）
    '00981A', '00983A', '00985A', '00986A', '00987A',
    '00988A', '00990A', '00991A', '00993A', '00994A',
    '00995A', '00996A', '00997A',
}


def is_active_etf(ticker: str) -> bool:
    """判別 ETF 是主動式 (Active) 還是被動式 (Passive)。

    判別優先序：
      1. 白名單命中 → True
      2. 代號末位 ∈ {B 債券 / L 槓桿(正2) / R 反向(反1) / U,F 期貨} → False（皆被動追蹤，非主動經理式）
      3. 代號末位為其他字母（A 主動 / D / T 等）→ True（主動式）
      4. 純數字代號 → False（被動追蹤指數，如 0050/00878/00940）
    """
    if not ticker:
        return False
    from shared.etf_codes import bare_etf_code as _bare
    _code = _bare(ticker)
    if _code in _ACTIVE_TW_ETF_WHITELIST:
        return True
    if not _code:
        return False
    _last = _code[-1]
    # 台股後綴：L=槓桿(正2,如 00631L) / R=反向(反1,如 00632R) / B=債券 / U,F=期貨 → 皆被動追蹤,非主動。
    # (原本排除集寫 ('B','K') 有誤:台股無 'K' 後綴,且漏掉 L/R → 槓桿/反向 ETF 被誤判成主動式 → 跑錯弱勢判定)
    if _last in ('B', 'L', 'R', 'U', 'F'):
        return False
    if _last.isalpha():       # A(主動) / D / T 等 = 主動式
        return True
    return False              # 純數字 = 被動追蹤指數


def _fetch_yuanta_active_etf_meta(ticker: str) -> dict | None:
    """元大投信官網 fallback — 抓主動式 ETF 經理人 / 費用率 / NAV。

    為何需要：主動式 ETF（00980A 等）於 SITCA 查無費用率時的補位來源（元大投信官網）。
    多 URL 嘗試，HTML regex 解析。

    Returns
    -------
    dict | None
        成功：{
            'manager':   str | None,    經理人姓名
            'expense':   float | None,  總費用率（小數，0.0085 = 0.85%）
            'nav_latest': float | None, 最近一日 NAV
            'nav_date':   str | None,   NAV 日期 YYYY-MM-DD
            'source':     'yuanta-official',
            'url':        str,
        }
        失敗：None
    """
    import re as _re_y
    from shared.etf_codes import bare_etf_code as _bare
    _code = _bare(ticker)
    if not _code or not is_active_etf(ticker):
        return None
    # 行程內斷路器：端點確定性失效（改版 404 等）時，同一 run 內連續 2 檔「3 個 URL 全敗」→ 後續檔略過
    #（不再每檔 ×3 URL ×重試 重複打；TTL 後自動半開，端點恢復即回到原行為；不刪 fallback）
    from shared.endpoint_breaker import BREAKER as _BRK_Y, KEY_YUANTA as _BRK_KEY_Y
    if _BRK_Y.is_open(_BRK_KEY_Y):
        return None
    _urls = [
        f'https://www.yuantaetfs.com/product/detail/{_code}/profile',
        f'https://www.yuantaetfs.com/product/detail/{_code}',
        f'https://www.yuantaetfs.com/RtnPercent/Detail/{_code}',
    ]
    for _url in _urls:
        _txt = None
        try:
            from src.data.proxy import fetch_url as _fu_y
            _r = _fu_y(_url, timeout=12, attempts=1)   # 404／改版是確定性失敗，重試只是多打
            if _r is not None and _r.status_code == 200 and len(_r.text or '') > 500:
                _r.encoding = 'utf-8'
                _txt = _r.text
        except Exception as _ey:
            print(f'[Yuanta/{_code}] proxy 異常 {_url}: {type(_ey).__name__}: {scrub_secrets(str(_ey))}')
            continue
        if not _txt:
            continue
        _out: dict = {'manager': None, 'expense': None,
                      'nav_latest': None, 'nav_date': None,
                      'source': 'yuanta-official', 'url': _url}
        _m = _re_y.search(
            r'(?:基金)?經理人[\s\:：]*([一-鿿]{2,8}(?:\s*[\/、，]\s*[一-鿿]{2,8})*)',
            _txt,
        )
        if _m:
            _out['manager'] = _m.group(1).strip().replace(' ', '')
        _e = _re_y.search(
            r'(?:總費用率|經理費[\s\S]{0,80}?保管費[\s\S]{0,40}?)[\s\:：]{0,5}(\d+\.\d{1,3})\s*%',
            _txt,
        )
        if _e:
            try:
                _out['expense'] = float(_e.group(1)) / 100.0
            except ValueError:
                pass
        _n = _re_y.search(
            r'(?:淨值|單位淨值|NAV)[\s\:：]*(\d+\.\d{2,4})',
            _txt,
        )
        if _n:
            try:
                _out['nav_latest'] = float(_n.group(1))
            except ValueError:
                pass
        _nd = _re_y.search(r'(\d{4})[/\-\.](\d{1,2})[/\-\.](\d{1,2})', _txt)
        if _nd:
            try:
                from datetime import date as _date_y
                _y, _mo, _d = (int(_nd.group(i)) for i in (1, 2, 3))
                _out['nav_date'] = _date_y(_y, _mo, _d).isoformat()
            except (ValueError, OverflowError):
                pass
        if any(_out.get(k) for k in ('manager', 'expense', 'nav_latest')):
            print(f'[Yuanta/{_code}] ✅ via {_url[:60]}... '
                  f'manager={_out.get("manager")} '
                  f'expense={_out.get("expense")} '
                  f'nav={_out.get("nav_latest")}')
            # S-PROV-1 P0 v18.434:dict 已有 'source':'yuanta-official',補 fetched_at(§2.2)
            _out.setdefault('fetched_at', pd.Timestamp.now('UTC').isoformat())
            _BRK_Y.record_success(_BRK_KEY_Y)
            return _out
    if _BRK_Y.record_failure(_BRK_KEY_Y, f'{_code}: 3 URL 皆無可解析回應'):
        print('[Yuanta] ⚠️ 連續 2 檔 3 個 URL 皆失敗 → 本 run 暫停元大官網備援（端點疑似改版／失效；TTL 後自動重試）')
    return None


# Issue #1208 PR2:`_html_kv_pairs`（MoneyDJ 表格儲存格配對）在移除 MoneyDJ 呼叫後
# 0 caller,依收尾義務一併刪除。


# Issue #1208（2026-11-17 客戶取消 ETF 經理人換手策略）：`fetch_etf_manager`（MoneyDJ/SITCA/
# Yuanta 經理人＋任期）、`_fetch_sitca_manager`、`track_etf_manager_change`（repo
# etf_managers.json ＋ /tmp/st_cache/etf_manager_history.json 換手偵測）與
# `get_etf_manager_last_err` 已整組移除。caller 矩陣：唯一 consumer 為換手／任期顯示
# （etf_tab_single 經理人卡、compute_etf_weakness_row 經理人／任期欄與新經理人例外、
# health_inspector 經理人診斷列）均已同批移除，無其他合法 consumer。
# 反向守衛：tests/test_issue1208_manager_strategy_removed.py。


def get_etf_expense_ratio_safe(ticker: str):
    """安全讀取 ETF 費用率：SITCA → 元大(主動式) → yfinance 三段備援。缺失回 None（不補 0）。

    Issue #1208 PR2（2026-11-17 GPT 裁示）：原第一順位 MoneyDJ Basic0004 與第三順位
    MoneyDJ 費用率頁已移除（MoneyDJ 全入口零請求止血）。
    """
    _sit = fetch_sitca_expense_ratio(ticker)
    if _sit is not None:
        return _sit
    # v1.1：主動式 ETF 專屬，SITCA 失敗時補位
    if is_active_etf(ticker):
        _yu = _fetch_yuanta_active_etf_meta(ticker)
        if _yu and _yu.get('expense') is not None:
            return _yu['expense']
    try:
        info = fetch_etf_info(ticker)
        return (info.get('annualReportExpenseRatio')
                or info.get('totalExpenseRatio')
                or info.get('expenseRatio'))
    except Exception:
        return None


# ── NAV 合理範圍常數（用於 fetch_etf_nav_history 多源 sanity check）──
_NAV_MIN, _NAV_MAX = 0.5, 100000


def _safe_float(s, strip_chars: str = ',%') -> float | None:
    """安全 float 解析：失敗回 None。

    Replaces inline `try: float(...) except: pass` pattern；避免 bare except
    吞掉 KeyboardInterrupt / SystemExit。
    """
    try:
        _t = str(s).strip()
        for _c in strip_chars:
            _t = _t.replace(_c, '')
        return float(_t) if _t else None
    except (ValueError, TypeError):
        return None


def _fetch_all_etf_json(session, proxies, verify, timeout):
    """對 MIS all_etf.txt 做「暖身 + 正式請求」兩段式抓取，回傳 parsed JSON 或 None。

    v18.448:TWSE MIS 是舊式 Java/Tomcat 系統(`.jsp` 端點遍布),瀏覽器 DevTools 實測
    確認請求會帶 `JSESSIONID` cookie —— 這類系統常見設計是資料端點需要「先訪問過前台頁面
    建立 session」才會正常回應，裸 GET data 端點（無 cookie）容易被拒。故本函式先 GET
    揭露頁面（讓 session cookie 寫入同一個 `requests.Session()`），再用同一個 session
    取 `all_etf.txt`（沿用 cookie）。任何一步非 200 即視為失敗，回 None 讓呼叫端記錄原因。
    """
    _disclosure_url = ('https://mis.twse.com.tw/stock/various-areas/etf-price/'
                        'indicator-disclosure-etf?lang=zhHant')
    _data_url = 'https://mis.twse.com.tw/stock/data/all_etf.txt'
    _hdr = {
        'User-Agent': ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                       'AppleWebKit/537.36 (KHTML, like Gecko) '
                       'Chrome/124.0.0.0 Safari/537.36'),
        'Accept-Language': 'zh-TW,zh;q=0.9,en;q=0.8',
    }
    _r_warmup = session.get(_disclosure_url, headers=_hdr, proxies=proxies,
                            verify=verify, timeout=timeout)
    if _r_warmup.status_code != 200:
        print(f'[ETF 折溢價/MIS] 暖身請求 HTTP {_r_warmup.status_code}'
              f'(揭露頁面本身連不上,建立 session 失敗)')
        return None, _r_warmup.status_code
    _r = session.get(_data_url,
                     headers={**_hdr, 'Referer': _disclosure_url,
                              'Accept': 'application/json, text/plain, */*'},
                     proxies=proxies, verify=verify, timeout=timeout)
    if _r.status_code != 200:
        print(f'[ETF 折溢價/MIS] all_etf.txt HTTP {_r.status_code}'
              f'(暖身 OK 但正式資料端點被拒,可能仍需其他驗證)')
        return None, _r.status_code
    return _r.json(), 200


#: MIS 列必備欄位（e＝成交價、f＝預估淨值、g＝折溢價、i＝日期）。
_MIS_ROW_REQUIRED_KEYS = ('e', 'f', 'g', 'i')


def _row_complete_but_empty(row) -> bool:
    """列「結構完整而值為空」：必備欄位鍵齊全且 e／f／g／i 皆為空字串／None／空白。
    缺鍵＝部分回應；任一欄有值（但整體仍不可用）＝部分資料 → 皆不是（保留失敗，GPT 04:15Z）。"""
    if not isinstance(row, dict) or any(k not in row for k in _MIS_ROW_REQUIRED_KEYS):
        return False
    return all(row[k] is None or str(row[k]).strip() == '' for k in _MIS_ROW_REQUIRED_KEYS)


def _tw_today_for_mis():
    """台北今日（L0 `shared.macro_compute.tw_now`，aware UTC+8）；測試以 monkeypatch 注入。"""
    from shared.macro_compute import tw_now as _tw_now
    return _tw_now().date()


#: T12-f(§1.A-3 (a)(b)):官方折溢價「暫時性抓取失敗」退避。冷卻期內同 (ticker, ver) 不重打 MIS,回同一份 None。
_etf_official_premium_fail_cooldown = _FailCooldown()
#: 「找不到代號」專用較長冷卻（與原快取 TTL 同量級＝TTL_15MIN）：多個不在 feed 的代號會使每檔每 180s 重打同一份
#: 全體 all_etf.txt（NAS／來源 rate limit）；仍不快取值、不冒稱無值（AI2 工程裁 04:31Z）。
_etf_official_premium_absent_cooldown = _FailCooldown(seconds=float(TTL_15MIN))


class _PremiumAbsent(_CachedFailure):
    """本體專用：回應可解析但找不到該代號（無完整性證據）。wrapper 以較長冷卻處理；仍不入 st.cache_data。"""


def fetch_etf_official_premium(ticker: str, ver: int = 6) -> dict | None:
    """抓 TWSE 官方 ETF 即時預估淨值折溢價(public wrapper,T12-f)。簽章、回傳型別不變。

    **暫時性失敗**(代理＋直連皆失敗／HTTP≠200／例外／回應結構非預期)回 None,但**不進** st.cache_data
    (原 TTL_15MIN 會把一次網路抖動凍成 15 分鐘的假「無值」),且 `FAIL_COOLDOWN_SEC` 秒內同鍵不重打上游。
    **確定性無值**(僅：非台股代號／未設代理／有此代號的列「必備欄位鍵齊全而值皆空」且台北今日為週末)照舊快取 None；
    「找不到代號」「平日空欄位／部分欄位／缺鍵（含週末）」因來源無回應完整性標記、亦無足夠市場狀態證據，**不**推定為確定性無值
    （GPT c7581270667 04:15Z；未知／部分回應＝暫時性，不入快取、走冷卻）。
    `.clear()` 同清兩者。語意見 `_fetch_etf_official_premium_body`。
    """
    _key = (str(ticker), str(ver))
    _hit, _gen = _etf_official_premium_fail_cooldown.begin(_key)
    if _hit is not _FC_NO_HIT:
        return _hit
    _hit_a, _gen_a = _etf_official_premium_absent_cooldown.begin(_key)
    if _hit_a is not _FC_NO_HIT:
        return _hit_a
    try:
        _res = _fetch_etf_official_premium_body(ticker, ver)
    except _PremiumAbsent:   # 找不到代號：較長冷卻（payload 恆為 None；不引用例外變數＝A-6 流出點守衛）
        return _etf_official_premium_absent_cooldown.fail(_key, _gen_a, None)
    except _CachedFailure:   # 其餘暫時性失敗：payload 恆為 None
        return _etf_official_premium_fail_cooldown.fail(_key, _gen, None)
    _etf_official_premium_fail_cooldown.success(_key)
    _etf_official_premium_absent_cooldown.success(_key)
    return _res


def _clear_fetch_etf_official_premium() -> None:
    getattr(_fetch_etf_official_premium_body, "clear", lambda: None)()
    _etf_official_premium_fail_cooldown.clear()
    _etf_official_premium_absent_cooldown.clear()


@st.cache_data(ttl=TTL_15MIN, max_entries=100, show_spinner=False)
def _fetch_etf_official_premium_body(ticker: str, ver: int = 6) -> dict | None:
    """抓 TWSE 官方「全體投信 ETF 即時預估淨值揭露」聚合 feed(繞 geo-block)。

    v18.446:改用 **經瀏覽器 DevTools Network 面板實測確認**的正確端點
    `https://mis.twse.com.tw/stock/data/all_etf.txt` —— 對應官方頁面「ETF發行單位變動及
    預估淨值揭露專區」(`mis.twse.com.tw/stock/various-areas/etf-price/
    indicator-disclosure-etf`)背後打的 API,每 15 秒輪詢一次。

    v18.443/444/445 均猜錯 endpoint(`openapi.twse.com.tw/v1/ETF/TaiwanStock*` 是
    FinMind dataset 名非 TWSE 真實路徑;`etf_nav.jsp` 是舊站改版前的猜測,新站已無此
    路徑),兩者從未真的抓到值,一路 fallback 到 yfinance 過時 navPrice → 假折溢價。

    v18.448:v18.446 上線後 endpoint 正確,但仍未抓到值。改用**自建 session 兩段式請求**
    (`_fetch_all_etf_json`):先 GET 揭露頁面(暖身,讓 MIS 這套舊式 Java/Tomcat 系統
    寫入 `JSESSIONID`——瀏覽器 DevTools 實測請求確實帶此 cookie,裸 GET data 端點無 cookie
    易被拒),再用同一 session 取 `all_etf.txt`。同時修正 `fetch_url(attempts=1)` 的既有
    bug:該函式的降級直連只在「連續 2 次 403」才觸發,`attempts=1` 時 1 次 403 就直接放棄,
    永遠不會嘗試直連 —— 改自建 session 後不再依賴 `fetch_url`,直接做「Squid 代理 → 直連」
    兩層 fallback。

    v18.450 hotfix:production log 證實 v18.448 連線已成功(HTTP 200 + json() 正常),
    但解析卡在「回應非預期陣列結構」——**回應頂層其實不是裸陣列,是 `{"a1": [...]}`**
    (一個物件,鍵名剛好叫 "a1")。先前對照瀏覽器 DevTools JSON 樹狀展開畫面時,誤把
    這個 "a1" 當成 devtools 內部的陣列索引標示,實際上它就是回應本體的 key。已改為
    dict/list 兩種頂層皆相容解析。

    回應結構:**頂層是物件,鍵 `a1` 對應陣列**(24 個「投信公司」區塊,各自帶
    `msgArray`——該投信旗下所有 ETF)。欄位(依實測):
      a=代號  b=簡稱  c=已發行受益權單位數  d=與前日差異數
      **e=成交價(市價)**  **f=投信預估淨值(iNAV)**  **g=折溢價率(%) = (e-f)/f×100**
      h=前一營業日單位淨值  i=日期(YYYYMMDD)  j=時間(HH:MM:SS)  k=flag

    需跨全部投信區塊找目標代號(0050 位於元大投信區塊)。僅台股 ETF(代號首碼數字)。
    **完全未設代理 → 回 None**(不空試 + 測試不觸網),呼叫端(`etf_calc.calc_premium_discount`)
    自動 fallback 既有 5 段 NAV 鏈。§8.2:L1 Data。

    Returns
    -------
    dict {'nav'(=投信預估淨值),'price'(=成交價),'premium_pct','source'[,'data_date']}
    或 None
    """
    from shared.etf_codes import bare_etf_code as _bare
    code = _bare(ticker)
    # 僅台股 ETF(海外 ETF 走 yfinance;TWSE 無資料)
    if not code or not code[:1].isdigit():
        return None
    from src.data.proxy.proxy_helper import get_proxy_config
    _proxy_cfg = get_proxy_config()
    if _proxy_cfg is None:
        print(f'[ETF 折溢價/MIS] {code}: 未設 PROXY_URL/NAS_PROXY_URL,'
              '略過 → 走既有 NAV 鏈')
        return None
    import requests as _requests
    _blocks = None
    # Squid 代理(家用台灣 IP)優先;失敗才降級直連(Streamlit Cloud 美國 IP 大概率仍被擋,
    # 但保留此路徑對齊 fetch_url 既有「代理→直連」慣例,不平白少一次機會)。
    for _label, _proxies, _verify in (('Squid代理', _proxy_cfg, False),
                                       ('直連', {}, True)):
        try:
            _sess = _requests.Session()
            _blocks, _status = _fetch_all_etf_json(_sess, _proxies, _verify, timeout=15)
            if _blocks is not None:
                print(f'[ETF 折溢價/MIS] {code}: 經{_label}成功取得 all_etf.txt')
                break
            print(f'[ETF 折溢價/MIS] {code}: 經{_label}失敗(HTTP {_status}),嘗試下一步')
        except Exception as _e_conn:
            print(f'[ETF 折溢價/MIS] {code}: 經{_label}例外 '
                  f'{type(_e_conn).__name__}: {scrub_secrets(str(_e_conn))}')
    if _blocks is None:
        print(f'[ETF 折溢價/MIS] {code}: 代理+直連皆失敗,走既有 NAV 鏈(暫時性失敗:不入快取)')
        raise _CachedFailure(None)
    try:
        # v18.450 hotfix:production log 證實連線成功(HTTP 200 + json() 正常解析),
        # 但真實回應**不是**裸陣列 —— 是 `{"a1": [...24 個投信區塊...]}`,外層多包一層
        # 物件、鍵名剛好叫 "a1"(先前對照瀏覽器 DevTools JSON 樹狀展開時，把這個當成
        # devtools 的內部陣列索引標示，誤判成裸陣列 —— 實際上它就是回應本體的 key)。
        # 相容處理:list 直接用;dict 則優先取 "a1"，找不到就退而在所有 value 裡找第一個
        # list-of-dict(防止 key 名稱未來改變)。
        if isinstance(_blocks, dict):
            _candidate = _blocks.get('a1')
            if not isinstance(_candidate, list):
                _candidate = next((v for v in _blocks.values() if isinstance(v, list)), None)
            _blocks = _candidate
        if not isinstance(_blocks, list):
            print(f'[ETF 折溢價/MIS] {code}: all_etf.txt 回應非預期結構(非 list 也非'
                  f' {{"a1": [...]}})(暫時性失敗:不入快取)')
            raise _CachedFailure(None)
        _row = None
        for _blk in _blocks:
            if not isinstance(_blk, dict):
                continue
            for _m in (_blk.get('msgArray') or []):
                if str(_m.get('a', '')).strip() == code:
                    _row = _m
                    break
            if _row is not None:
                break
        if _row is None:
            # 來源無「回應完整」標記（無總數／版本／明示該代號無資料），不得由「找不到」推定確定性無值
            # （可能是部分／截斷回應）→ 暫時性：不入快取、走冷卻（GPT c7581270667 04:15Z）。
            print(f'[ETF 折溢價/MIS] {code}: 投信區塊皆無此代號(無回應完整性證據:不入快取,較長冷卻)')
            raise _PremiumAbsent(None)
        _price = _safe_float(_row.get('e'))  # 成交價(市價)
        _nav = _safe_float(_row.get('f'))    # 投信/總代理人預估淨值(iNAV)
        _prem = _safe_float(_row.get('g'))   # 折溢價率(%)
        # g 缺 → 由 (成交價-淨值)/淨值 反推(fail loud 保底)
        if _prem is None and _nav and _price and _nav > 0:
            _prem = round((_price - _nav) / _nav * 100, 2)
        _date = str(_row.get('i', '')).strip()  # YYYYMMDD
        _time = str(_row.get('j', '')).strip()
        if _nav and _nav > 0 and _prem is not None:
            _dd = (f'{_date[:4]}/{_date[4:6]}/{_date[6:]}'
                   if len(_date) == 8 and _date.isdigit() else (_date or None))
            print(f'[ETF 折溢價/MIS] ✅ {code}: 淨值={_nav} 成交價={_price} '
                  f'折溢價={_prem}% ({_dd} {_time})')
            _prov_log('fetch_etf_official_premium', 'TWSE-MIS:all_etf',
                      code, f'prem={_prem}%')
            _out = {'nav': _nav, 'price': _price, 'premium_pct': _prem,
                    'source': 'TWSE-MIS:all_etf'}
            if _dd:
                _out['data_date'] = _dd
            return _out
    except _CachedFailure:
        raise
    except Exception as _e:
        print(f'[ETF 折溢價/MIS] {code}: {type(_e).__name__}: {scrub_secrets(str(_e))}')
        raise _CachedFailure(None)   # 解析例外＝暫時性失敗:不入快取
    # 有此代號的列但無可用值：僅在「合法市場狀態證據」下才是確定性無值——台北今日為週末（純日期，
    # 無網路；國定假日需交易日曆，data 層不引 services ⇒ 未證＝不推定）。其餘（平日空欄位／部分欄位）
    # 無法分辨「盤前未更新」「來源缺值」「部分回應」→ 暫時性：不入快取、走冷卻。
    if _row_complete_but_empty(_row) and _tw_today_for_mis().weekday() >= 5:
        print(f'[ETF 折溢價/MIS] {code}: MIS all_etf 列結構完整、值皆空(台北週末＝非交易日:確定性無值)')
        return None
    print(f'[ETF 折溢價/MIS] {code}: MIS all_etf 列無可用值(平日空欄位／部分欄位,無市場狀態證據:不入快取)')
    raise _CachedFailure(None)


#: XV-M3-S4g(40·§1.A-3 (b)):ETF 歷史淨值全來源失敗退避。冷卻期內同 (ticker, days, ver) 不重打各來源,回同一份空 df。
_etf_nav_fail_cooldown = _FailCooldown()


def fetch_etf_nav_history(ticker: str, days: int = 35, ver: int = 5) -> "pd.DataFrame":
    """ETF 歷史淨值及折溢價（最近 N 個交易日;public wrapper,XV-M3-S4g）

    各來源**皆未產出可用淨值**且其中**至少一個來源是確定抓取失敗**(`fetch_url` 回 None／例外／HTTP≠200／
    FinMind 錯誤碼／yfinance 限速用盡)時,回傳值不變(空 df),但**不進** st.cache_data(原凍結 TTL_2HOUR;
    §1.A-3 (a)),且 `FAIL_COOLDOWN_SEC` 秒內同一組參數不重打上游(§1.A-3 (b))。
    所有來源皆正常回應但查無該檔淨值＝確定性空,照舊快取;任一來源產出值(含最終兜底的 FinMind 過舊資料)照舊快取。
    簽章、回傳型別不變。`.clear()` 同清兩者。NV:兜底過舊資料在其他來源暫時失敗時仍被快取(不改既有語意)。
    """
    _key = (str(ticker), str(days), str(ver))
    _hit, _gen = _etf_nav_fail_cooldown.begin(_key)
    if _hit is not _FC_NO_HIT:
        return _hit
    try:
        _res = _fetch_etf_nav_history_body(ticker, days, ver)
    except _CachedFailure as _cf:
        return _etf_nav_fail_cooldown.fail(_key, _gen, _cf.payload)
    _etf_nav_fail_cooldown.success(_key)
    return _res


def _clear_fetch_etf_nav_history() -> None:
    getattr(_fetch_etf_nav_history_body, "clear", lambda: None)()
    _etf_nav_fail_cooldown.clear()


@st.cache_data(ttl=TTL_2HOUR, show_spinner=False, max_entries=10)
def _fetch_etf_nav_history_body(ticker: str, days: int = 35, ver: int = 5) -> "pd.DataFrame":
    """ETF 歷史淨值及折溢價（最近 N 個交易日）——快取本體:全來源失敗拋 `_CachedFailure(空 df)`（不入快取）

    資料來源優先順序（4 段備援 + 1 兜底）：
      1. FinMind TaiwanETFNetAssetValue（批次，有/無 token 皆可）
      2. goodinfo.tw StockDetail（不受 TWSE IP 封鎖）
      3. TWSE OpenAPI（僅 NAS Proxy 環境）
      5. yfinance navPrice
      *. 兜底：FinMind 過舊資料（前述 4 段全失敗時）
      （Issue #1208 PR2:原第 4 段 MoneyDJ Basic0001/0003 已移除；段號保留不重編，
      以免與 log／既有文件對不上。）

    Args
    ----
    ticker : str  ETF 代號（含 .TW 後綴）
    days   : int  目標回溯交易日（含緩衝 +10 日）
    ver    : int  cache key bumper — 升版觸發 @st.cache_data 失效；不入函式邏輯。

    Returns
    -------
    pd.DataFrame  欄位：date / price / nav / premium / premium_pct
    """
    import os
    import datetime as _dt
    from shared.etf_codes import bare_etf_code as _bare
    code = _bare(ticker)
    # st.secrets 優先（Streamlit Cloud secrets 不自動匯出至 os.environ）
    token = (getattr(st, 'secrets', {}).get('FINMIND_TOKEN')
             or os.environ.get('FINMIND_TOKEN', ''))
    start = (_dt.date.today() - _dt.timedelta(days=days + 10)).strftime('%Y-%m-%d')
    _df_stale = None       # 備援：FinMind 過舊資料
    _days_stale: int | None = None
    _src_failed: list = []  # XV-M3-S4g:確定抓取失敗的來源說明(非空＋最終無值＝全來源失敗,不入快取)
    # S-PROV-1 phase 10 v18.256 — provenance helper(schema-additive,既有 caller 無感)
    _fetched_at_iso = pd.Timestamp.now('UTC').isoformat()

    def _attach_prov(_d, _src):
        """為返回 DataFrame 補 source / fetched_at 兩欄(若已存在則不覆蓋)。"""
        try:
            if _d is None or _d.empty:
                return _d
            if 'source' not in _d.columns:
                _d = _d.assign(source=_src)
            if 'fetched_at' not in _d.columns:
                _d = _d.assign(fetched_at=_fetched_at_iso)
            return _d
        except Exception:  # noqa: BLE001
            return _d

    # 即時報價類來源（goodinfo/TWSE/yfinance）回的是「最後一筆已公告淨值」，
    # 但若硬戳 today，遇週末/假日會與 yfinance 收盤日（上一交易日）對不上而 inner-join 落空。
    # 故統一戳「最近交易日」：今天是工作日用今天，否則往前推到最後一個工作日。
    def _last_business_day(_d):
        while _d.weekday() >= 5:   # 5=Sat, 6=Sun
            _d -= _dt.timedelta(days=1)
        return _d
    _last_bd = _last_business_day(_dt.date.today())

    # ── 1. FinMind ETF NAV（試兩個 dataset 名稱 + 多種欄位名稱）───────────
    from src.data.proxy import fetch_url as _fu_etfnav  # NAS 中繼 fallback
    for _ds1 in ['TaiwanETFNetAssetValue', 'TaiwanStockETFNAV']:
        try:
            _p = {'dataset': _ds1, 'data_id': code, 'start_date': start}
            # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access log)
            # fetch_url 支援 headers=(proxy_helper.fetch_url 簽名第 2 參數,會 merge 進預設 UA)。
            # 副作用備註:fetch_url 的 Storm Shield 快取 key 為 (url, params),token 移出
            # params 後「帶 token」與「匿名」兩種請求會共用同一 cache entry。
            _r = _fu_etfnav(FINMIND_API_URL, params=_p,
                            headers=({'Authorization': f'Bearer {token}'} if token else None),
                            timeout=15, attempts=2)  # v19.105: attempts=1 使 2×403 直連降級永不觸發(同 v18.455)
            if _r is None:
                print(f'[ETF NAV] FinMind {_ds1} {code}: fetch_url 回 None（含 NAS 中繼皆失敗）')
                _src_failed.append(f'FinMind:{_ds1}:fetch_url_none')
                continue
            _j = _r.json()
            _jstatus = _j.get('status')
            _jdata   = _j.get('data')
            # 接受 status=200 / status=None（部分 proxy 環境）；排除已知錯誤碼
            # v19.83(第六份 review Bug 3):排除清單補 '429'(FinMind 限流)— 原漏列,
            # 429 回應若帶非空 data 會被誤收進快取
            _status_ok = str(_jstatus) not in ('400', '401', '402', '403', '404', '429', '500')
            if _jdata and _status_ok:
                _df = pd.DataFrame(_jdata)
                # 自動偵測 NAV 欄位名稱（FinMind 兩個版本欄位名不同）
                _nav_field = next((f for f in ['nav', 'base_unit_net_value', 'NavPrice', 'netAssetValue']
                                   if f in _df.columns), None)
                if _nav_field is None:
                    print(f'[ETF NAV] {code} {_ds1}: 找不到 NAV 欄位，現有={list(_df.columns)}')
                    continue
                _df['date'] = pd.to_datetime(_df['date']).dt.date
                _df['nav']  = pd.to_numeric(_df[_nav_field], errors='coerce')
                _df = _df[_df['nav'].notna() & (_df['nav'] > 0)].sort_values('date')
                if _df.empty:
                    print(f'[ETF NAV] {code} {_ds1}: 所有 nav 欄位為空/NaN，跳過')
                    continue
                _latest_d   = _df['date'].iloc[-1]
                _days_stale = (_dt.date.today() - _latest_d).days
                _df_stale   = _df[['date', 'nav']]   # 保留，供 path 4 備援
                print(f'[ETF NAV] {code} {_ds1}(field={_nav_field}): {len(_df)} 筆, 最新={_latest_d}, 距今={_days_stale}d')
                if _days_stale <= 14:          # 14天內視為可用（含連假/公告延遲）
                    return _attach_prov(_df_stale, f'FinMind:{_ds1}')
                print(f'[ETF NAV] {_ds1} {code} 資料較舊({_days_stale}d)，嘗試其他來源')
                break   # 找到資料就不再嘗試第二個 dataset
            else:
                _msg = str(_j.get('msg', ''))[:80]
                print(f'[ETF NAV] FinMind {_ds1} {code}: status={_jstatus} data_len={len(_jdata) if _jdata else 0} msg={_msg}')
                if not _status_ok:     # 已知錯誤碼(400/401/402/403/404/429/500)＝確定失敗,不是「查無資料」
                    _src_failed.append(f'FinMind:{_ds1}:status={_jstatus}')
        except Exception as _e1:
            print(f'[ETF NAV] FinMind {_ds1} {code}: {scrub_secrets(str(_e1))}')
            _src_failed.append(f'FinMind:{_ds1}:{type(_e1).__name__}')

    # ── 2. goodinfo.tw — 不受 TWSE IP 封鎖，抓取 ETF 淨值 ───────────────────
    try:
        from bs4 import BeautifulSoup as _BS4_gi
        import re as _re_gi
        _url_gi = f'https://goodinfo.tw/tw/StockDetail.asp?STOCK_ID={code}'
        # 走 fetch_url（自動 NAS Squid → 直連 → NAS 中繼站 fallback）
        _r_gi = _fu_etfnav(_url_gi, headers={'Referer': 'https://goodinfo.tw/tw/'},
                           timeout=12, attempts=2)
        if _r_gi is not None and _r_gi.status_code == 200:
            _soup_gi = _BS4_gi(_r_gi.text, 'lxml')
            _nav_gi, _prem_gi = None, None
            # 策略1：在 <td> 中找「淨值」標籤，取下一格數字
            for _td_gi in _soup_gi.find_all('td'):
                _txt_gi = _td_gi.get_text(strip=True)
                if _txt_gi in ('淨值', '每單位淨值', 'NAV'):
                    _sib_gi = _td_gi.find_next_sibling('td')
                    if _sib_gi:
                        _v = _safe_float(_sib_gi.get_text(strip=True))
                        if _v is not None and _NAV_MIN < _v < _NAV_MAX:
                            _nav_gi = _v
                    if _nav_gi:
                        break
            # 策略2：regex 掃全文
            if not _nav_gi:
                _m_gi = _re_gi.search(r'淨值[^\d<]{0,30}?(\d{1,5}\.\d{2,6})', _r_gi.text)
                if _m_gi:
                    _v = _safe_float(_m_gi.group(1))
                    if _v is not None and _NAV_MIN < _v < _NAV_MAX:
                        _nav_gi = _v
            # 嘗試抓折溢價率
            if _nav_gi:
                for _td_gi2 in _soup_gi.find_all('td'):
                    if '折溢價' in _td_gi2.get_text(strip=True):
                        _sib_gi2 = _td_gi2.find_next_sibling('td')
                        if _sib_gi2:
                            _m_p = _re_gi.search(r'([+-]?\d+\.?\d*)', _sib_gi2.get_text(strip=True))
                            if _m_p:
                                _prem_gi = _safe_float(_m_p.group(1))
                        if _prem_gi is not None:
                            break
                _row_gi = {'date': _last_bd, 'nav': _nav_gi}
                if _prem_gi is not None: _row_gi['premium_pct'] = _prem_gi
                print(f'[ETF NAV] {code} goodinfo: nav={_nav_gi} prem={_prem_gi}%')
                return _attach_prov(pd.DataFrame([_row_gi]), 'Goodinfo:StockDetail')
            else:
                print(f'[ETF NAV] {code} goodinfo: 找不到淨值欄位')
        else:
            print(f'[ETF NAV] {code} goodinfo: HTTP {_r_gi.status_code}')
            _src_failed.append(f'goodinfo:HTTP={_r_gi.status_code}')
    except Exception as _e_gi:
        print(f'[ETF NAV] goodinfo {code}: {scrub_secrets(str(_e_gi))}')
        _src_failed.append(f'goodinfo:{type(_e_gi).__name__}')

    # ── 3. TWSE OpenAPI（走 fetch_url，含 NAS Squid + NAS 中繼站 fallback）─
    def _parse_twse_row(row_dict, ep_label):
        _nav2 = 0.0
        for _nk in ['單位淨值', '淨值', 'NetAssetValue', 'nav']:
            _v = _safe_float(row_dict.get(_nk, ''))
            if _v is not None:
                _nav2 = _v
                break
        _price2 = 0.0
        for _pk in ['收盤價', 'ClosingPrice', 'close']:
            _v = _safe_float(row_dict.get(_pk, ''))
            if _v is not None:
                _price2 = _v
                break
        _prem_key = next((k for k in row_dict if '折溢價' in str(k)), None)
        _prem2 = _safe_float(row_dict[_prem_key]) if _prem_key else None
        if _prem2 is None and _nav2 > 0 and _price2 > 0:
            _prem2 = round((_price2 - _nav2) / _nav2 * 100, 2)
        if _nav2 > 0:
            _r_out = {'date': _last_bd, 'nav': _nav2}
            if _price2 > 0:
                _r_out['price'] = _price2
            if _prem2 is not None:
                _r_out['premium_pct'] = _prem2
            print(f'[ETF NAV] {code} TWSE({ep_label}): nav={_nav2} price={_price2} prem={_prem2}%')
            return _r_out
        return None

    for _op_id2 in ['TaiwanStockPremiumDiscountRatio', 'TaiwanStockNetValue']:
        try:
            _ep2 = f'https://openapi.twse.com.tw/v1/ETF/{_op_id2}'
            _r2 = _fu_etfnav(_ep2, headers={'Accept': 'application/json'},
                             timeout=10, attempts=2)  # v19.105: 同上,允許 403 降級
            if _r2 is None:
                print(f'[ETF NAV] TWSE {_op_id2}: fetch_url 回 None')
                _src_failed.append(f'TWSE:{_op_id2}:fetch_url_none')
                continue
            _j2 = _r2.json()
            _df2 = pd.DataFrame(_j2 if isinstance(_j2, list) else [])
            if _df2.empty:
                print(f'[ETF NAV] TWSE {_op_id2}: 回傳空資料'); continue
            _code_col = next((c for c in _df2.columns if '證券代號' in str(c) or c == 'code'), None)
            if _code_col is None:
                print(f'[ETF NAV] TWSE {_op_id2}: 找不到 證券代號 欄位'); continue
            _match = _df2[_df2[_code_col].astype(str).str.strip() == code]
            if _match.empty:
                print(f'[ETF NAV] TWSE {_op_id2}: 找不到 {code}'); continue
            _out2 = _parse_twse_row(_match.iloc[0].to_dict(), _op_id2)
            if _out2:
                return _attach_prov(pd.DataFrame([_out2]), f'TWSE:OpenAPI:ETF:{_op_id2}')
        except Exception as _e2:
            print(f'[ETF NAV] TWSE {_op_id2} {code}: {scrub_secrets(str(_e2))}')
            _src_failed.append(f'TWSE:{_op_id2}:{type(_e2).__name__}')

    # ── 4.（Issue #1208 PR2 已移除：MoneyDJ Basic0001/0003 淨值段）────────────

    # ── 5. yfinance ETF info.navPrice（加限速 retry）──────────────────────
    import time as _t3
    for _sfx3 in ('.TW', '.TWO'):
        for _retry3 in range(3):
            try:
                import yfinance as _yf3
                _tk3 = _yf3.Ticker(f'{code}{_sfx3}')
                _info3 = _tk3.info
                _nav3 = _info3.get('navPrice') or _info3.get('regularMarketNAV')
                if _nav3 and float(_nav3) > 0:
                    print(f'[ETF NAV] yfinance {code}{_sfx3}: navPrice={_nav3}')
                    return _attach_prov(pd.DataFrame([{'date': _last_bd, 'nav': float(_nav3)}]),
                                        f'Yahoo:navPrice:{code}{_sfx3}')
                break  # 沒資料，不 retry
            except Exception as _e3:
                _e3s = str(_e3)
                if ('Too Many Requests' in _e3s or 'Rate' in _e3s) and _retry3 < 2:
                    _t3.sleep(2 + _retry3 * 2)  # 2s, 4s
                    print(f'[ETF NAV] yfinance {code}{_sfx3}: 限速 retry {_retry3+1}/3')
                    continue
                print(f'[ETF NAV] yfinance {code}{_sfx3}: {scrub_secrets(str(_e3))}')
                _src_failed.append(f'yfinance:{code}{_sfx3}:{type(_e3).__name__}')
                break

    # ── 最終兜底：FinMind 過舊資料（goodinfo/TWSE/yfinance 全部失敗時）────
    if _df_stale is not None and not _df_stale.empty:
        print(f'[ETF NAV] {code} 最終兜底: FinMind過舊資料({_days_stale}d)，所有即時來源失敗')
        return _attach_prov(_df_stale, 'FinMind:fallback_stale')

    if _src_failed:
        print(f'[ETF NAV] {code} 全來源未產出淨值且有來源確定抓取失敗({len(_src_failed)} 項):不入快取')
        raise _CachedFailure(pd.DataFrame())
    return pd.DataFrame()


fetch_etf_nav_history.clear = _clear_fetch_etf_nav_history
fetch_etf_official_premium.clear = _clear_fetch_etf_official_premium


@st.cache_data(ttl=TTL_30MIN, max_entries=10)
def _fetch_sector_returns(tickers: tuple, period: str) -> dict:
    """批次抓類股區間報酬,回傳 `{ticker: rate_pct}`;**取不到的 ticker 不入 dict**。

    ⚠️ **B4-b 契約變更**:`period` 由「yfinance 原始 window 字串」改為
    **UI 區間標籤**(`shared.sector_heatmap.SECTOR_PERIOD_LABELS`,即
    `'1日' / '5日' / '1月' / '3月'`)。

    ## 修了什麼(B4-b H-1,§4.1 量綱違反)
    原實作 `pct = series.iloc[-1] / series.iloc[0] - 1` 拿**整個下載窗的第一根**
    當基期,而下載窗跟標籤根本不同義(`'1日' → period='5d'`)。結果:

    | 使用者選 | 原下載窗 | 原實際計算 | 原標籤 |
    |---|---|---|---|
    | 1日 | 5d  | ≈4 交易日 | 1日漲跌% |
    | 5日 | 1mo | ≈21 交易日 | 5日漲跌% |
    | 1月 | 3mo | ≈63 交易日 | 1月漲跌% |
    | 3月 | 6mo | ≈126 交易日 | 3月漲跌% |

    全部少算 4~6 倍,畫面因此出現「1日 NVDA +13.3%」這種單日不可能的數字,
    且該數字原封不動流進 AI prompt 的「今天最受青睞」敘事。

    ## 現行口徑(§4.1:交易日,非日曆日)
    - **下載窗**走 `yf_download_window(period)` —— 刻意放大以吸收農曆年 / 感恩節連假。
    - **計算區間**走 `lookback_trading_days(period)` —— `1日=1` / `5日=5` /
      `1月=21` / `3月=63` 根 **bar**,基期固定 `iloc[-1-n]`,與標籤 1:1 對應。
    - 兩者刻意分離:多抓 bar 幾乎不增加成本(同一次 batch request),
      但可保證連假後仍算得出「1日」。

    ## §1 Fail Loud
    - `period` 不在 SSOT → `raise ValueError`(不猜預設值)。
    - 某 ticker bar 數不足 `n+1` → **不寫入 dict**,由 UI 顯示「無資料」;
      **絕不回 0**(原本回 0 會被熱力圖畫成「持平」的綠/紅中性格)。
    - **移除原 `close.ffill()`**:停牌 / 尚未上市造成的洞被 ffill 後,
      `iloc[-1-n]` 取到的是**複製值**,報酬恆為 `0.00%` —— 把「沒有交易」
      偽裝成「持平」,§4.6「停牌股票不可 ffill」明文禁止。
      跨 ticker 的日期對齊改由「各 ticker 自己 `dropna()` 後取自己的 bar」處理。

    Args:
        tickers: ticker tuple(需 hashable 供 `@st.cache_data` 當 cache key)。
        period: UI 區間標籤,見 `shared.sector_heatmap.SECTOR_PERIOD_LABELS`。

    Returns:
        `{ticker: rate_pct}`,`rate_pct` 為百分比數(+1.23 表 +1.23%)。

    Raises:
        ValueError: `period` 不是合法區間標籤。
    """
    # ── §1:未知區間標籤直接炸,不落 try(不可用預設值蒙混)────────────
    _n_bars = _sector_lookback_trading_days(period)
    _window = _sector_yf_download_window(period)

    result: dict = {}
    _missing: list = []
    try:
        raw = yf.download(list(tickers), period=_window,
                          auto_adjust=True, progress=False, threads=True)
        if raw is None or raw.empty:
            print(f'[etf_fetch/sector] ⚠️ yfinance 回空:{len(tickers)} 檔 / '
                  f'window={_window}(區間標籤={period})')
            _prov_log('_fetch_sector_returns',
                      f'yfinance:batch:window={_window}:bars={_n_bars}:label={period}',
                      f'{len(tickers)}tickers', 'dict:0items:empty-download')
            return result
        # yf.download 多 ticker 時 Close 為 MultiIndex
        if isinstance(raw.columns, pd.MultiIndex):
            close = (raw['Close'] if 'Close' in raw.columns.get_level_values(0)
                     else raw.xs('Close', axis=1, level=0))
        else:
            close = raw[['Close']] if 'Close' in raw.columns else raw
            # 單一 ticker 時 yfinance 回單層欄名 'Close',與 ticker 名對不上
            # → 下方 `t in close.columns` 永遠 False(原實作潛在死角)。
            if len(tickers) == 1 and list(close.columns) == ['Close']:
                close = close.rename(columns={'Close': tickers[0]})
        # ⚠️ 刻意不做 close.ffill():見 docstring §1 / §4.6。
        for t in tickers:
            if t not in close.columns:
                _missing.append(t)
                continue
            _col = close[t]
            if isinstance(_col, pd.DataFrame):   # 極端狀況:重複欄名 → 取第一欄
                _col = _col.iloc[:, 0]
            _series = _col.dropna()
            _pct = _sector_pct_change_over_bars(_series.tolist(), _n_bars)
            if _pct is None:
                _missing.append(t)
                continue
            result[t] = _pct
    except Exception as e:
        # S-H3 v18.244:L1 不可 st.warning → 改 print log
        print(f'[etf_fetch/sector] ⚠️ 類股資料抓取部分失敗:{type(e).__name__}: {scrub_secrets(str(e))}')
    if _missing:
        # §1:缺值要留下痕跡,不可靜默(UI 端會顯示「無資料」而非 0.00%)
        _head = _missing[:10]
        print(f'[etf_fetch/sector] ⚠️ {len(_missing)}/{len(tickers)} 檔無資料'
              f'(yfinance 未回傳 或 有效 bar 數 < {_n_bars + 1} 根,區間={period}),'
              f'留缺不填 0:{_head}{"..." if len(_missing) > 10 else ""}')
    # S-PROV-1 P0 v18.434:批次 yf.download 結果 prov_log(§2.2)
    _prov_log('_fetch_sector_returns',
              f'yfinance:batch:window={_window}:bars={_n_bars}:label={period}',
              f'{len(tickers)}tickers', f'dict:{len(result)}items')
    return result


def _fetch_etf_zh_name_finmind(ticker: str) -> str | None:
    """v18.455:FinMind TaiwanStockInfo.stock_name 取 ETF 中文商品名（結構化，最可靠）。

    stock_id 不帶 .TW/.TWO 後綴;stock_name 即官方中文名(0050→元大台灣50)。
    同 dataset 的 industry_category 早已在 fetch_industry_category 穩定運作。
    失敗/非中文/查無 → None(Issue #1208 PR2:原 MoneyDJ fallback 已移除,呼叫端自行 fallback)。
    """
    import os as _os_fn
    import re as _re_fn
    import requests as _rq_fn
    _bare = _re_fn.sub(r'\.(TW|TWO)$', '', _norm_tw_suffix(ticker))
    if not _bare:
        return None
    # token 選填(FinMind 無 token 亦可 rate-limited 查詢);讀 secrets 失敗不可中斷
    _tok = _os_fn.environ.get('FINMIND_TOKEN', '')
    if not _tok:
        try:
            _tok = getattr(st, 'secrets', {}).get('FINMIND_TOKEN', '') or ''
        except Exception:
            _tok = ''
    try:
        _p = {'dataset': 'TaiwanStockInfo', 'data_id': _bare}
        # S8 v19.78 UA 補漏(v19.82):headers 走 _fm_raw_headers SSOT(帶 UA)。
        # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access log)
        # 推翻 v19.82 的「token 維持走 params」— 改傳 _tok 讓 helper 組 Bearer。
        from src.data.core.data_loader import _fm_raw_headers as _fm_hdrs_fn
        _r = _rq_fn.get(FINMIND_API_URL, params=_p, headers=_fm_hdrs_fn(_tok), timeout=15)
        _data = _r.json().get('data', []) if _r.status_code == 200 else []
        for _row in _data:
            _nm = str(_row.get('stock_name', '') or '').strip()
            # 只取真中文名(含 CJK,非純數字/英數,2-30 字)
            if (2 <= len(_nm) <= 30 and not _nm.isdigit()
                    and any('一' <= _c <= '鿿' for _c in _nm)):
                return _nm
    except Exception as _e:
        print(f'[FinMind/zhname] {_bare}: {type(_e).__name__}: {scrub_secrets(str(_e))}')
    return None


@st.cache_data(ttl=TTL_7DAY, max_entries=500, show_spinner=False)
def fetch_etf_zh_name(ticker: str):
    """取 ETF 中文名稱（yfinance 對台股 ETF 只有英文 longName/發行商名）。

    來源：FinMind TaiwanStockInfo.stock_name（官方結構化）— 唯一來源。
    （Issue #1208 PR2:原 MoneyDJ Basic 系列 <title> regex 備援已移除。）

    Returns
    -------
    str | None  中文名（2-30 字）；全敗回 None（呼叫端應 fallback 至 yfinance）
    """
    _t = _norm_tw_suffix(ticker)
    if not _t:
        return None
    if '.' not in _t:
        _t = f'{_t}.TW'

    # ── PRIMARY:FinMind TaiwanStockInfo.stock_name(結構化中文名) ──
    _fm_name = _fetch_etf_zh_name_finmind(_t)
    if _fm_name:
        print(f'[FinMind/zhname] OK {_t} = {_fm_name}')
        _prov_log('fetch_etf_zh_name', 'FinMind:TaiwanStockInfo:stock_name',
                  _t, f'str:{_fm_name}')
        return _fm_name

    print(f'[zhname] FAIL {_t}（FinMind 無中文名）')
    _prov_log('fetch_etf_zh_name', 'FinMind:all-fail', _t, 'None:no-match')
    return None


# Issue #1208 PR2:`fetch_etf_underlying_index`（MoneyDJ Basic0001/0006/0007,含 curl_cffi
# 模擬 chrome）0 production caller 的死碼,連同 `_ETF_INDEX_LAST_ERR` 一併刪除。


# ═══════════════════════════════════════════════════════════════════════
# v18.358 PR-R1 §8.2 A7:從 etf_calc.compute_etf_peer_ranking 抽出 yfinance I/O。
# L1 Data 層負責批次抓 close prices(可多 ticker 一次抓);L2 Compute(etf_calc)
# 負責 pure compute(percentile / median / period 切片)。caller (compute_etf_peer_ranking)
# 介面 0 改。
# ═══════════════════════════════════════════════════════════════════════
#: XV-M3-S4g(40·§1.A-3 (b)):同儕收盤價批次抓取失敗退避。冷卻期內同 (tickers, period) 不重打 Yahoo,回同一份空 df。
_etf_peer_fail_cooldown = _FailCooldown()


def fetch_etf_peer_history(tickers: tuple, period: str = '2y') -> pd.DataFrame:
    """批次抓多檔 ETF 收盤價歷史(L1 Data,純 I/O;public wrapper,XV-M3-S4g)。

    `yf.download` 拋例外(確定失敗)時回空 df(值不變),但**不進** st.cache_data(原凍結 TTL_1HOUR;
    §1.A-3 (a)),且 `FAIL_COOLDOWN_SEC` 秒內同一組參數不重打上游(§1.A-3 (b))。
    呼叫成功但回空(`_close.empty`)與空 `tickers`＝確定性空,照舊快取。簽章、回傳型別不變。`.clear()` 同清兩者。
    NV:yfinance 限流有時靜默回空而不拋例外,與「確定無資料」不可區分,維持快取。
    """
    _key = (tuple(str(_t) for _t in tickers), str(period))
    _hit, _gen = _etf_peer_fail_cooldown.begin(_key)
    if _hit is not _FC_NO_HIT:
        return _hit
    try:
        _res = _fetch_etf_peer_history_body(tickers, period)
    except _CachedFailure as _cf:
        return _etf_peer_fail_cooldown.fail(_key, _gen, _cf.payload)
    _etf_peer_fail_cooldown.success(_key)
    return _res


def _clear_fetch_etf_peer_history() -> None:
    getattr(_fetch_etf_peer_history_body, "clear", lambda: None)()
    _etf_peer_fail_cooldown.clear()


@st.cache_data(ttl=TTL_1HOUR, max_entries=50, show_spinner=False)
def _fetch_etf_peer_history_body(tickers: tuple, period: str = '2y') -> pd.DataFrame:
    """批次抓多檔 ETF 收盤價歷史——快取本體:`yf.download` 例外拋 `_CachedFailure(空 df)`(不入快取)。

    Parameters
    ----------
    tickers : tuple[str, ...]
        ETF ticker 列表(self + peers),tuple 以利 @st.cache_data hash。
    period : str
        yfinance period 字串(預設 '2y')。

    Returns
    -------
    pd.DataFrame
        columns=tickers,index=date,values=Close。
        抓不到或全空回空 DataFrame(caller 用 .empty 判)。
    """
    _all = list(tickers)
    if not _all:
        return pd.DataFrame()      # 空 tickers＝確定性空(原路徑會在例外處理內 `_all[0]` IndexError)
    try:
        _hist = yf.download(_all, period=period, auto_adjust=True,
                            progress=False, threads=False)
        # yf.download 多 ticker 回 MultiIndex (column 0=field, 1=ticker);單一回扁平
        if isinstance(_hist.columns, pd.MultiIndex):
            _close = _hist['Close']
        else:
            _close = _hist[['Close']].rename(columns={'Close': _all[0]})
        if _close is None or _close.empty:
            _prov_log('fetch_etf_peer_history',
                      f'yfinance:batch:period={period}',
                      f'{_all[0]}+{len(_all)-1}peers', 'empty')
            return pd.DataFrame()
        _prov_log('fetch_etf_peer_history',
                  f'yfinance:batch:period={period}',
                  f'{_all[0]}+{len(_all)-1}peers', f'df:{_close.shape}')
        return _close
    except Exception as _e:
        import traceback as _tb_pr
        print(f'[fetch_etf_peer_history] {_all[0]} ❌ {type(_e).__name__}: {scrub_secrets(str(_e))}')
        import sys as _sys_tb
        print(scrub_secrets(_tb_pr.format_exc()), file=_sys_tb.stderr)
        _prov_log('fetch_etf_peer_history',
                  f'yfinance:batch:period={period}',
                  f'{_all[0]}+{len(_all)-1}peers',
                  f'None:exc:{type(_e).__name__}')
        raise _CachedFailure(pd.DataFrame())   # 例外＝確定失敗:回空 df 但不入快取


fetch_etf_peer_history.clear = _clear_fetch_etf_peer_history
