"""L1 macro-snapshot fetchers — 從 tab_macro._job_macro 漸進抽出的純抓取服務。

鏡像 Fund 端 `services/macro_service.fetch_all_indicators` 的 single-snapshot 方向：
把總經拼圖各指標的抓取邏輯從 5,245 LOC 的 `tab_macro.render_tab_macro` 巨型 UI 函式
下沉成可單測的純函式。每個 `fetch_*_block()` 回傳一個 dict 片段（命中 key，或
`_err_<name>` 診斷 key），由呼叫端平行 submit 後 merge 成單一 macro snapshot。

分層（§8.2）：**L1 Data** — 純抓取 + 解析，不碰 Streamlit UI（無 st.session_state /
st.markdown / st.error）。後續含 API key 的 fetcher 經 EX-L0-1 讀 st.secrets（config
bootstrap），不引入 UI lifecycle 依賴。

失敗約定（§1 Fail Loud, Never Fake）：每個 block 自帶 try/except，失敗回
`{'_err_<name>': reason}` 診斷 token —— **不捏造數值**、不靜默吞例外。呼叫端對缺漏
key 的指標退「待取得」placeholder（誠實顯示無資料）。

遷移進度：
- [x] VIX                              — fetch_vix_block（v18.332 slice 1）
- [x] CPI / Fed / PMI / NDC / Export   — P3-D1 v18.389 完整下沉
- [x] M1B/M2                           — fetch_m1b_m2_block（P3-D2 v18.389）
- [x] TWII bias                        — compute_twii_bias（P3-D3 v18.389）
"""
from __future__ import annotations

# v18.400 D1:EX-CACHE-1 letter-compliant — 9 fetcher 加 @st.cache_data(ttl=TTL_1HOUR)
# 解決原 `_job_macro` 平行呼叫 9 個 fetcher 每次 rerun 重抓的效能與 API quota 問題。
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

from shared.calc_helpers import calc_bias_pct
from shared.dated_value import iso_date_or_none  # 批 Z62:bias_info['as_of'] 收斂(L0)
# (v19.85)FINMIND_API_URL import 移除 — 唯一 caller 出口鏈方案 FM 已拔(假 dataset)
from shared.ttls import TTL_1HOUR
from shared.staleness import monthly_periods_behind  # DL-f1-s12／s13：資料月過期閘（L0 SSOT）
from shared.roc_calendar import roc_to_gregorian_year  # B3 SSOT-H2:民國→西元
from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none  # 批 Z13(Q-r8b ②)
from shared.na_drop_log import log_na_drop  # C1 DH-C1-NA-DROP-LOG:dropna 清理筆數 log(L0,純觀測)
import math


# S7 v19.78:原每呼叫 new Session → 連線池零複用。改 thread-local 單例
# (同 data_loader._bps_dl 模式;macro snapshot 各 block fetcher 高頻共用)。
import functools as _ft_ms
import threading as _th_ms
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)
_TLS_MS = _th_ms.local()


# ── v19.113「失敗不進快取」(user 核准提案①) ────────────────────
# 病灶:六個總經 block 掛 @st.cache_data(ttl=1h),**失敗 dict 也被快取** —
# 一次上游打嗝(如 2026-07-12 dgtw 05:32 cron 死、14:13 探針活的間歇)被凍存
# 一小時,期間按「🚀 一鍵更新」(吃暖快取)拿到的仍是凍住的失敗 → user 看到
# 「待取得」誤判資料源全滅。修法:st.cache_data 對「拋例外」的呼叫不落快取
# (Streamlit 官方語意),故以內部例外承載失敗 dict 穿透快取層,外層還原,
# 對 caller 契約零改變(§1:失敗仍誠實回 _err_* dict,只是不再被凍存)。

class _BlockFetchFailed(Exception):
    """內部訊號:block 抓取失敗 → 讓 st.cache_data 不落快取。不外洩至 caller。"""

    def __init__(self, payload: dict):
        super().__init__('block fetch failed (not cached)')
        self.payload = payload


def _is_block_failure(out: dict) -> bool:
    """失敗判準:空 dict、或全部鍵皆 `_` 前綴(僅診斷鍵、無資料鍵)。

    對照六 block 的回傳形狀:成功必含資料鍵(vix / us_core_cpi / fed_funds /
    ism_pmi / ndc_signal / tw_export),失敗僅含 `_err_*`(v19.112 起出口亦然)。
    """
    if not isinstance(out, dict) or not out:
        return True
    return all(str(k).startswith('_') for k in out)


def _cache_success_only(ttl: int, is_failure=_is_block_failure):
    """@st.cache_data 變體:**只快取成功結果**,失敗穿透(下次呼叫真重試)。

    `is_failure`:失敗判準(預設 `_is_block_failure`);回傳形狀不同的 block
    (us10y 失敗仍含資料鍵、twii 2y 回 DataFrame/None)傳自己的判準(D2-f52/f53)。

    用法與行為:
    - 成功(含資料鍵)→ 照常入快取,TTL 內回快取值(效能/quota 不變)
    - 失敗(_is_block_failure)→ 以 _BlockFetchFailed 拋出 → st.cache_data
      不寫入 → 外層攔截還原原 dict 回傳 → caller 無感
    - `.clear()` 透傳(「🆕 強制重抓」的全域清快取亦照常涵蓋)
    """
    def _deco(fn):
        @st.cache_data(ttl=ttl, show_spinner=False)
        @_ft_ms.wraps(fn)   # wraps 保 __qualname__ 各 block 快取鍵獨立
        def _inner(*args, **kwargs):
            out = fn(*args, **kwargs)
            if is_failure(out):
                raise _BlockFetchFailed(out)
            return out

        @_ft_ms.wraps(fn)
        def _outer(*args, **kwargs):
            try:
                return _inner(*args, **kwargs)
            except _BlockFetchFailed as _bf:
                return _bf.payload

        # 無 streamlit 環境(_NoOpST)時裸函式無 .clear → no-op(EX-CACHE-1 同精神)
        _outer.clear = getattr(_inner, 'clear', lambda: None)  # type: ignore[attr-defined]
        return _outer
    return _deco


def _is_us10y_failure(out) -> bool:
    """us10y 失敗形狀 `{'us10y': {'_err': …, 'current': None}}` 仍含資料鍵(D2-f52)。"""
    if not isinstance(out, dict):
        return True
    _node = out.get('us10y')
    return not isinstance(_node, dict) or _node.get('current') is None


def _is_none(out) -> bool:
    """回 None 即失敗(fetch_twii_2y_for_ma240,D2-f53)。"""
    return out is None


def _is_finite_num(x) -> bool:
    """有限實數才放行;None / NaN / ±inf / bool / 非數字一律否(DL-f1-s46)。"""
    if isinstance(x, bool):
        return False
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError, OverflowError):   # OverflowError(超大 int)視同非有限(批 Z1,Y2-n7;同 macro_helpers._safe_float)
        return False


def _make_proxy_session():
    """NAS proxy Session(thread-local 複用)— retry adapter 含 429/503/504。

    P3-D1 v18.389:從 tab_macro._job_macro._mk_s 抽出。
    """
    _cached = getattr(_TLS_MS, 'session', None)
    if _cached is not None:
        return _cached
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    try:
        from src.data.proxy import get_proxies
        _px = get_proxies()
    except Exception:
        _px = None
    _s = requests.Session()
    _adp = HTTPAdapter(max_retries=Retry(total=2, backoff_factor=1.0,
                                          status_forcelist=[429, 503, 504],
                                          raise_on_status=False))
    _s.mount('https://', _adp)
    _s.mount('http://', _adp)
    if _px:
        _s.proxies.update(_px)
    _s.verify = False
    _TLS_MS.session = _s
    return _s


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_vix_block() -> dict:
    """VIX（^VIX, 3mo, 日線）→ `{'vix': {current, ma20, dates, values, date}}`。

    失敗回 `{'_err_vix': <reason>}`。verbatim 自 tab_macro._job_macro._fetch_vix
    （v18.332 抽出，邏輯 0 改動）。

    Returns:
        dict: 命中時含 'vix' key；失敗時含 '_err_vix' 診斷字串。
    """
    try:
        import yfinance as _yf_vix
        _df_v = _yf_vix.download('^VIX', period='3mo', interval='1d',
                                 progress=False, auto_adjust=True)
        if _df_v is None or _df_v.empty:
            return {'_err_vix': 'yfinance empty'}
        if hasattr(_df_v.columns, 'nlevels') and _df_v.columns.nlevels > 1:
            _df_v.columns = _df_v.columns.get_level_values(0)
        _df_v_pre_na = _df_v
        _df_v = _df_v.dropna(subset=['Close'])
        # C1(DEC-077 第 2 點):NaN 清理筆數 log(清 0 筆不印);下方非有限值剔除的既有計數不動。
        log_na_drop(_df_v_pre_na, _df_v, tag='macro_snapshot/fetch_vix_block',
                    series='^VIX', subset=['Close'])
        # 批 V2(V1-n3 根源,三類 (c)):末筆 ±inf 不放行 → 落到下方既有失敗出口
        # (比照 fetch_us10y_block 批 D2 QA);中段 ±inf 比照 NaN 剔除。
        # 批 Z13(Q-r8b ②,客戶 2026-10-06):VIX ≤ 0／> VIX_FETCH_MAX 比照非有限值 —— 末筆走同一個
        #   既有失敗出口、中段剔除(L0 vix_value_or_none 已含非有限／非數值判定)。
        _fin_v = [vix_value_or_none(v, upper=VIX_FETCH_MAX) is not None for v in _df_v['Close']]
        # QA F1/N1:Close 全 NaN 時 _fin_v == []，`_df_v[[]]` 會變成選 0 欄 → KeyError
        # 'Close' 外洩成 _err_vix；空 list 不做布林篩選，維持 main 的 'not enough data'。
        if _fin_v and not _fin_v[-1]:
            print(f"[Macro/VIX] ❌ 末筆 Close={_df_v['Close'].iloc[-1]!r} 非有限/≤0/>{VIX_FETCH_MAX},當抓取失敗")
            _df_v = _df_v.iloc[0:0]
        elif _fin_v:
            # 批 Y2(V2-n6,§3.3):中段剔除須 log 受影響筆數(輸出不變)
            _n_drop_v = len(_fin_v) - sum(_fin_v)
            if _n_drop_v:
                print(f'[Macro/VIX] ⚠️ 剔除中段非有限/非數值 Close {_n_drop_v} 筆')
            _df_v = _df_v[_fin_v]
        _vv = [round(float(v), 1) for v in _df_v['Close']]
        _vd = [str(d)[:10] for d in _df_v.index]
        if len(_vv) < 3:
            return {'_err_vix': 'not enough data'}
        _s20 = _vv[-20:] if len(_vv) >= 20 else _vv
        # 批 Z2(Y2-n9,三類 (c)):每筆有限但加總溢位(收盤近 1e308)→ ma20 = inf。
        #   不放行,比照上方「末筆非有限」走同一個既有失敗出口(不新增錯誤碼字串)。
        _ma20_v = sum(_s20) / len(_s20)
        if not _is_finite_num(_ma20_v):
            print(f'[Macro/VIX] ❌ ma20 非有限值(溢位),不輸出 (n={len(_s20)})')
            return {'_err_vix': 'not enough data'}
        print(f'[Macro/VIX] ✅ current={_vv[-1]} date={_vd[-1]}')
        # v18.357 PR-Q5c S-PROV-1 phase 19:provenance 進入 dict(schema-additive)
        import datetime as _dt_vp
        return {'vix': {'current': _vv[-1], 'ma20': round(_ma20_v, 1),
                        'dates': _vd[-60:], 'values': _vv[-60:], 'date': _vd[-1],
                        'source': 'yfinance:^VIX:3mo:1d',
                        'fetched_at': _dt_vp.datetime.utcnow().isoformat() + 'Z'}}
    except Exception as _e_vix:
        print(f'[Macro/VIX] ❌ {scrub_secrets(str(_e_vix))}')
        return {'_err_vix': str(_e_vix)[:80]}


@_cache_success_only(ttl=TTL_1HOUR)   # D2-f51:全敗回 None 不進快取
def fetch_m1b_m2_block(fred_api_key: str = '') -> dict | None:
    """抓 TW M1B/M2 YoY,3 路 fallback。

    P3-D2 v18.389 深層拔毒:從 tab_macro.py:885-974 `_job_m1b` inline def 抽出(L5→L1)。

    路徑優先級(§2.1 衝突裁決):
        Tier 0: tw_macro.fetch_cbc_m1b_m2(include_proxy=False)(CBC ms1.json + EF15M01)
        Tier 1: FRED MYAGM1TWA189S / MYAGM2TWA189S(需 fred_api_key,可選)
        Tier 2: IMF DataMapper MANMM101 / MABMM301 / TW
        最後:  tw_macro.fetch_twii_m1b_m2_proxy(^TWII 動能代理;source='TWII-proxy')

    DL-f1-s12(2026-10-02 批 D3):原 Tier 0 內含 ^TWII 代理 ⇒ 央行兩層失敗時代理搶在 FRED/IMF
    真值備援之前回傳。現改為**純排序修正**:真值三路都試過才落代理(不新增任何來源)。
    FRED/IMF 同步加資料月過期閘(L0 `monthly_periods_behind`,indicator='m1b_m2';落後 ≥ 1 期
    → 拒用往下)—— 否則排序一改,FRED 的舊資料(`sort_order='asc'`+`limit=36` 取到最舊 36 筆)
    會被當成當期真值顯示並計分(§1/§2.4)。回傳多帶 `data_month`('YYYY-MM';代理 → None)。

    全敗回 None(§1 Fail Loud — UI 顯示「待更新」,不捏造)。

    參數:
        fred_api_key: str  FRED API key(空字串 = 不嘗試 FRED 路徑,跳到 IMF)

    Returns:
        dict | None: {'m1b_yoy': float, 'm2_yoy': float, 'gap': float, 'source': str}

    v18.454 hotfix:三個 return 皆補回 'gap' 欄(=round(m1b_yoy - m2_yoy, 2))。
    根因:tw_macro.fetch_cbc_m1b_m2() Tier 0 本就算好 gap,但此函式重新打包
    dict 時漏帶,導致 session_state['m1b_m2_info'] 從未有 'gap' 鍵 →
    macro_helpers.py 依 .get('gap') 算頂部燈號/KPI 卡恆得 None → UI 顯示「—」;
    而 section_long.py 的「策略3」區塊是自己重算 m1b_yoy-m2_yoy(未依賴此鍵),
    才會出現「頂部顯示 —,下方策略3卻顯示真實 -12.63%」的不一致(user 回報)。
    """
    import pandas as _pd_m1

    # ── Tier 0:tw_macro.fetch_cbc_m1b_m2 統一委派 ──
    try:
        from src.data.macro import fetch_cbc_m1b_m2 as _tw_cbc
        _cbc_snap = _tw_cbc(include_proxy=False)
        # DL-f1-s46:NaN / ±inf 不放行(原只測 is not None),落下一層
        if (_is_finite_num(_cbc_snap.get('m1b_yoy'))
                and _is_finite_num(_cbc_snap.get('m2_yoy'))
                and (_cbc_snap.get('gap') is None
                     or _is_finite_num(_cbc_snap.get('gap')))):
            _src_label = ('TWII-proxy' if _cbc_snap.get('is_proxy_tier')
                          else f'CBC-tier{_cbc_snap.get("tier_used")}')
            print(f'[M1B/tw_macro] ✅ {_src_label} '
                  f'M1B={_cbc_snap["m1b_yoy"]:.2f}% M2={_cbc_snap["m2_yoy"]:.2f}%')
            return {'m1b_yoy': _cbc_snap['m1b_yoy'],
                    'm2_yoy':  _cbc_snap['m2_yoy'],
                    'gap':     _cbc_snap.get('gap'),
                    'source':  _src_label,
                    'data_month': _cbc_snap.get('data_month')}
    except Exception as _tw_e:
        print(f'[M1B/tw_macro] ❌ {scrub_secrets(str(_tw_e))}')

    # ── Tier 1:FRED(台灣 M1B/M2,fetch_url + FRED_API_KEY)──
    try:
        from src.data.proxy import fetch_url as _fu_m1
        _fp_m1 = {'api_key': fred_api_key} if fred_api_key else {}
        _fred_base_p = {'file_type': 'json', 'sort_order': 'asc', 'limit': 36, **_fp_m1}
        _fred_m1b_r = _fu_m1('https://api.stlouisfed.org/fred/series/observations',
                             params={'series_id': 'MYAGM1TWA189S', **_fred_base_p},
                             timeout=12, attempts=1)
        _fred_m2_r = _fu_m1('https://api.stlouisfed.org/fred/series/observations',
                            params={'series_id': 'MYAGM2TWA189S', **_fred_base_p},
                            timeout=12, attempts=1)
        if _fred_m1b_r is None or _fred_m2_r is None:
            raise ValueError('FRED fetch_url 回傳 None')
        print('[M1B/FRED] M1 OK M2 OK')
        _obs_m1 = [o for o in _fred_m1b_r.json().get('observations', [])
                   if o.get('value', '.') != '.']
        _obs_m2 = [o for o in _fred_m2_r.json().get('observations', [])
                   if o.get('value', '.') != '.']
        _df_fred_m1 = _pd_m1.DataFrame(_obs_m1)
        _df_fred_m2 = _pd_m1.DataFrame(_obs_m2)
        for _dfm in [_df_fred_m1, _df_fred_m2]:
            _dfm['value'] = _pd_m1.to_numeric(_dfm['value'], errors='coerce')
        _df_fred_m1 = _df_fred_m1.dropna(subset=['value'])
        _df_fred_m2 = _df_fred_m2.dropna(subset=['value'])
        print(f'[M1B/FRED] M1 rows={len(_df_fred_m1)} M2 rows={len(_df_fred_m2)} '
              f'last={_df_fred_m1["date"].iloc[-1] if len(_df_fred_m1) else "?"}')
        if len(_df_fred_m1) >= 13 and len(_df_fred_m2) >= 13:
            _m1b_yoy_f = round((_df_fred_m1['value'].iloc[-1] /
                                _df_fred_m1['value'].iloc[-13] - 1) * 100, 2)
            _m2_yoy_f = round((_df_fred_m2['value'].iloc[-1] /
                               _df_fred_m2['value'].iloc[-13] - 1) * 100, 2)
            if not (_is_finite_num(_m1b_yoy_f) and _is_finite_num(_m2_yoy_f)):
                raise ValueError(f'FRED 年增率非有限值 M1B={_m1b_yoy_f} M2={_m2_yoy_f}')  # DL-f1-s46
            # DL-f1-s12／s13:資料月 = 兩條序列最後一筆觀測日中較舊者;落後 ≥ 1 期 → 拒用
            _asof_f = min(_pd_m1.Timestamp(_df_fred_m1['date'].iloc[-1]),
                          _pd_m1.Timestamp(_df_fred_m2['date'].iloc[-1])).date()
            _behind_f = monthly_periods_behind(_asof_f, indicator='m1b_m2')
            if _behind_f is None or _behind_f >= 1:
                raise ValueError(f'FRED 資料月 {_asof_f:%Y-%m} 落後預期 {_behind_f} 期 → 拒用')
            print(f'[M1B/FRED] ✅ M1B={_m1b_yoy_f:.2f}% M2={_m2_yoy_f:.2f}%')
            return {'m1b_yoy': _m1b_yoy_f, 'm2_yoy': _m2_yoy_f,
                    'gap': round(_m1b_yoy_f - _m2_yoy_f, 2), 'source': 'FRED',
                    'data_month': f'{_asof_f:%Y-%m}'}
    except Exception as _fred_e:
        print(f'[M1B/FRED] ❌ {scrub_secrets(str(_fred_e))}')

    # ── Tier 2:IMF DataMapper API(FRED 備援,全球可達)──
    try:
        # MABMM301 = M2 年增率%, MANMM101 = M1 年增率%(IMF IFS)
        from src.data.proxy import fetch_url as _fu_imf
        _imf_m1_r = _fu_imf(
            'https://www.imf.org/external/datamapper/api/v1/MANMM101/TW',
            timeout=15, attempts=1)
        _imf_m2_r = _fu_imf(
            'https://www.imf.org/external/datamapper/api/v1/MABMM301/TW',
            timeout=15, attempts=1)
        print(f'[M1B/IMF] M1={getattr(_imf_m1_r, "status_code", None)} '
              f'M2={getattr(_imf_m2_r, "status_code", None)}')
        if (_imf_m1_r is not None and _imf_m2_r is not None
                and _imf_m1_r.status_code == 200 and _imf_m2_r.status_code == 200):
            _imf_m1_vals = _imf_m1_r.json().get('values', {}).get('MANMM101', {}).get('TW', {})
            _imf_m2_vals = _imf_m2_r.json().get('values', {}).get('MABMM301', {}).get('TW', {})
            print(f'[M1B/IMF] M1 years={len(_imf_m1_vals)} M2 years={len(_imf_m2_vals)}')
            if _imf_m1_vals and _imf_m2_vals:
                # IMF 返回的已是 YoY 年增率%,取最新一年
                _imf_m1_sorted = sorted([(k, float(v)) for k, v in _imf_m1_vals.items()
                                         if v is not None], key=lambda x: x[0])
                _imf_m2_sorted = sorted([(k, float(v)) for k, v in _imf_m2_vals.items()
                                         if v is not None], key=lambda x: x[0])
                if _imf_m1_sorted and _imf_m2_sorted:
                    _m1b_yoy_imf = round(_imf_m1_sorted[-1][1], 2)
                    _m2_yoy_imf = round(_imf_m2_sorted[-1][1], 2)
                    if not (_is_finite_num(_m1b_yoy_imf) and _is_finite_num(_m2_yoy_imf)):
                        raise ValueError(f'IMF 年增率非有限值 M1B={_m1b_yoy_imf} M2={_m2_yoy_imf}')  # DL-f1-s46
                    # DL-f1-s12／s13:年資料 → 資料月取該年 12 月(兩條取較舊);落後 ≥ 1 期 → 拒用
                    import datetime as _dt_imf
                    _yr_imf = min(int(_imf_m1_sorted[-1][0]), int(_imf_m2_sorted[-1][0]))
                    _asof_imf = _dt_imf.date(_yr_imf, 12, 1)
                    _behind_imf = monthly_periods_behind(_asof_imf, indicator='m1b_m2')
                    if _behind_imf is None or _behind_imf >= 1:
                        raise ValueError(f'IMF 資料月 {_asof_imf:%Y-%m} 落後預期 {_behind_imf} 期 → 拒用')
                    print(f'[M1B/IMF] ✅ year={_imf_m1_sorted[-1][0]} '
                          f'M1B={_m1b_yoy_imf:.2f}% M2={_m2_yoy_imf:.2f}%')
                    return {'m1b_yoy': _m1b_yoy_imf, 'm2_yoy': _m2_yoy_imf,
                            'gap': round(_m1b_yoy_imf - _m2_yoy_imf, 2),
                            'source': f'IMF({_imf_m1_sorted[-1][0]})',
                            'data_month': f'{_asof_imf:%Y-%m}'}
    except Exception as _imf_e:
        print(f'[M1B/IMF] ❌ {scrub_secrets(str(_imf_e))}')

    # ── 最後:^TWII 動能代理(DL-f1-s12:真值三路都失敗才落這裡;只顯示不計分)──
    try:
        from src.data.macro import fetch_twii_m1b_m2_proxy as _twii_px
        _px = _twii_px()
        if (_px is not None and _is_finite_num(_px[0]) and _is_finite_num(_px[1])):
            _gap_px = round(_px[0] - _px[1], 2)
            print(f'[M1B/tw_macro] ✅ TWII-proxy M1B={_px[0]:.2f}% M2={_px[1]:.2f}%')
            return {'m1b_yoy': _px[0], 'm2_yoy': _px[1], 'gap': _gap_px,
                    'source': 'TWII-proxy', 'data_month': None}
    except Exception as _px_e:
        print(f'[M1B/TWII-proxy] ❌ {scrub_secrets(str(_px_e))}')

    # 全敗回 None(§1 Fail Loud — UI 顯示「待更新」)
    print('[M1B] 所有路徑失敗,回傳 None')
    return None


def compute_twii_bias(twii_local, *, bar_filter=None) -> dict | None:
    """從 TWII 日線 df 算 MA20/60/120/240 + bias_*。

    P3-D3 v18.389 深層拔毒:從 tab_macro.py:976-1018 `_job_bias` inline def 抽出(L5→L1)。
    若 `twii_local` 資料不足 240 天(冷啟動 / 90 天 cache),fallback `fetch_twii_2y_for_ma240()`。
    全空仍回 None(§1 Fail Loud)。

    參數:
        twii_local: pd.DataFrame | None  ^TWII OHLCV(由 tab_macro 並行 fetch 結果取)

    Returns:
        dict | None:
            {bias_20/60/240, price, ma20/60/120/240, data_days, is_estimated, as_of}
            data_days < 240 時 is_estimated=True(caller 顯示「估算」chip)。
            as_of(批 Z62,schema-additive):ISO 字串 'YYYY-MM-DD' —— **實際用來算 bias_240 的那份
            Close 序列**(dropna 後)最後一筆的日期;走 2 年 fallback 時就是 fallback frame
            的日期(⛔ 不取 local frame、⛔ 不取 now()、⛔ 不取 fetched_at)。index 無法解析 → None。
            twii 全空 / Close 欄缺失 / fetch 全敗 → None。

    ⚠️ **消費端契約(I2, 2026-08-10)**:`is_estimated=True` 時 `ma240` 其實是
    `MA<data_days>`,`bias_240` 是「距該均線的乖離」。**任何**顯示或餵給 LLM 的
    地方都必須帶揭露,文案 SSOT 在 `src/compute/macro/macro_helpers.py` 的 I2 區塊
    (`bias_estimated_badge` / `bias_estimated_note` / `bias_estimated_prompt_prefix`)
    —— 不要在 caller 端自己寫第二份字串。I2 只做揭露:燈號 / 門檻 / 桶判定
    **仍直接套用這個估算值**,尚未針對估算另設規則(要改屬行為變更,§-1 需 user 指派)。
    """
    # DH-INTRADAY-BAR-VIX-BIAS-MA5：`bar_filter`（L3 注入的 L2 純函式 `drop_in_progress_tw_bar`；L1 不 import L2）套在
    #   「實際用來算的那份」frame（本地或 2 年 fallback）。None＝與修前逐位相同。
    _twii = bar_filter(twii_local) if bar_filter is not None else twii_local
    _cc_b = 'Close' if (_twii is not None and 'Close' in getattr(_twii, 'columns', [])) else 'close'
    _n_existing = len(_twii) if _twii is not None and not _twii.empty else 0
    if _n_existing < 240:
        try:
            _twii_2y = fetch_twii_2y_for_ma240()
            if _twii_2y is not None and bar_filter is not None:
                _twii_2y = bar_filter(_twii_2y)
            if _twii_2y is not None and len(_twii_2y) >= 240:
                _twii = _twii_2y
                _cc_b = 'Close'
            else:
                print(f'[Bias] 2y 資料不足,使用現有 {_n_existing} 天')
        except Exception as _yf_b_e:
            print(f'[Bias] yfinance 2y 失敗: {scrub_secrets(str(_yf_b_e))}')
    if _twii is None or _twii.empty:
        return None
    # 寬鬆欄位查找:Close / close / Adj Close
    if _cc_b not in _twii.columns:
        _cc_b = next((c for c in _twii.columns
                      if str(c).lower() in ('close', 'adj close', 'adjclose')), None)
        if _cc_b is None:
            print(f'[Bias] 找不到 Close 欄,現有欄位={list(_twii.columns)[:6]}')
            return None
    _cs_pre_na = _twii[_cc_b]
    _cs = _cs_pre_na.dropna()
    # C1(DEC-077 第 2 點):只記清掉幾筆／哪幾天(清 0 筆不印);乖離、as_of 不變。
    log_na_drop(_cs_pre_na, _cs, tag='macro_snapshot/compute_twii_bias', series=f'^TWII:{_cc_b}')
    _n = len(_cs)
    if _n == 0:
        return None
    # 批 Z2(Y2-n5,§1 擋非有限值):末筆收盤 ±inf / 超大 int(float() 會 OverflowError),
    #   或均值溢位成 inf / NaN(例:收盤近 1e308)→ 不產出乖離,走既有失敗值 None。
    #   (NaN 已由上面 dropna 剔除,行為不變。)
    if not _is_finite_num(_cs.iloc[-1]):
        print(f'[Bias] 末筆收盤非有限值,不計算乖離 (n={_n})')
        return None
    _lp = float(_cs.iloc[-1])
    try:
        _ma20 = float(_cs.tail(min(20, _n)).mean())
        _ma60 = float(_cs.tail(min(60, _n)).mean())
        _ma120 = float(_cs.tail(min(120, _n)).mean())
        _ma240 = float(_cs.tail(min(240, _n)).mean())
    except OverflowError as _ov_b:
        print(f'[Bias] 均線計算溢位,不計算乖離: {scrub_secrets(str(_ov_b))}')
        return None
    if not all(_is_finite_num(_m) for _m in (_ma20, _ma60, _ma120, _ma240)):
        print(f'[Bias] 均線非有限值(溢位),不計算乖離 (n={_n})')
        return None
    # R-CALC-3 v18.412:乖離率公式 SSOT 收(`(p-ma)/ma*100` → calc_bias_pct)
    # 批 Y2(V2-n2,§1 缺值不填 0):原 `calc_bias_pct(...) or 0` 把 None(ma<=0 等算不出)
    #   捏成 0(「乖離正常」)。改為算不出就留 None —— 下游讀取端皆已走既有缺值路徑
    #   (`_finite_yoy` / `is not None` / 五桶 `_traced`);真 0.0 照舊是 0.0。
    _b20 = calc_bias_pct(_lp, _ma20, decimals=1)
    _b60 = calc_bias_pct(_lp, _ma60, decimals=1)
    _b240 = calc_bias_pct(_lp, _ma240, decimals=1)
    # 批 Y2 QA:round 到 -0.0 時正規化成 +0.0(修前 `-0.0 or 0` 會收斂成 0;
    #   否則畫面印「-0.0%」)。None / NaN 不等於 0,語意不變。
    _b20, _b60, _b240 = (0.0 if _b == 0 else _b for _b in (_b20, _b60, _b240))
    # 批 Z2(Y2-n5):輸入有限但乖離本身溢位(例:價近 1e308、均線極小)→ 同樣走既有失敗值 None。
    #   算不出(None)仍照 Y2 留 None,不在此擋。
    if any(_b is not None and not _is_finite_num(_b) for _b in (_b20, _b60, _b240)):
        print(f'[Bias] 乖離計算結果非有限值,不輸出 (n={_n})')
        return None
    _b240_log = f'{_b240:.1f}%' if _b240 is not None else 'None'
    print(f'[Bias] price={_lp:.0f} MA240={_ma240:.0f} '
          f'bias240={_b240_log} (n={_n})')
    return {
        'bias_20':  _b20,
        'bias_60':  _b60,
        'bias_240': _b240,
        'price': _lp, 'ma20': _ma20, 'ma60': _ma60, 'ma120': _ma120, 'ma240': _ma240,
        'data_days': _n, 'is_estimated': _n < 240,
        # 批 Z62(freshness F2):可追溯的資料日期。取 `_cs`(上面真正拿來算均線／乖離的
        #   Close 序列,已 dropna)的最後一個 index —— 走 2 年 fallback 時 `_twii` 已換成
        #   fallback frame,故自然取到 fallback 的日期。index 不是日期(或 NaT)→ None,
        #   下游新鮮度判定視為「無資料日期」(§1:不補今天、不拿抓取時間頂替)。
        #   型別用 ISO 字串(總管裁定,不放 date 物件:可序列化、不被逐值掃描撿到)。
        'as_of': iso_date_or_none(_cs.index[-1]),
    }


@_cache_success_only(ttl=TTL_1HOUR, is_failure=_is_none)   # D2-f53:回 None 不進快取
def fetch_twii_2y_for_ma240():
    """抓 ^TWII 2 年 OHLCV(MA240 計算用)。

    P1-1c v18.376 深層拔毒:從 tab_macro.py:973 抽出(L5→L1)。
    auto_adjust=True + MultiIndex 展平。資料不足 240 天回 None(caller fallback)。

    Returns:
        pd.DataFrame | None:DataFrame 含 'Close' 欄;失敗或不足回 None。
    """
    try:
        import yfinance as _yf_bias
        import pandas as _pd_bias
        df = _yf_bias.download('^TWII', period='2y', progress=False, auto_adjust=True)
        if df is not None and isinstance(df.columns, _pd_bias.MultiIndex):
            try:
                df.columns = df.columns.get_level_values(0)
                print(f'[Bias] MultiIndex → 展平欄位: {list(df.columns)}')
            except Exception as _mi_e:
                print(f'[Bias] MultiIndex 展平失敗: {scrub_secrets(str(_mi_e))}')
        if df is not None and len(df) >= 240:
            try:
                df.attrs.setdefault('source', 'yfinance:^TWII:2y:1d')
                df.attrs.setdefault('fetched_at', _pd_bias.Timestamp.now('UTC').isoformat())
            except Exception:
                pass
            print(f'[Bias] yfinance ^TWII 2y 抓到 {len(df)} 天,欄位={list(df.columns)[:4]}')
            return df
        print(f'[Bias] yfinance 2y 資料不足 ({len(df) if df is not None else 0} 天)')
        return None
    except Exception as _e:
        print(f'[Bias] yfinance ^TWII 2y 失敗: {scrub_secrets(str(_e))}')
        return None


# ═══════════════════════════════════════════════════════════════════════════
# P3-D1 v18.389:_job_macro 5 sub-fetcher 完整下沉(L5→L1)
#   原 tab_macro.py:943-1451 inline def(共 604 LOC)→ 本檔 fetch_*_block。
#   接口契約:命中回 `{key: {...}}`,失敗回 `{'_err_<key>': reason}`(§1)。
# ═══════════════════════════════════════════════════════════════════════════


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_cpi_block(fred_api_key: str = '') -> dict:
    """美國核心 CPI YoY(CPILFESL,3 路 fallback)。

    Tier 0: FRED 公開 fredgraph.csv(無需 key,最穩)
    Tier 1: FRED API(帶 fred_api_key 加速)
    Tier 2: BLS API(CUSR0000SA0L1E,系列 ID 不同)

    P3-D1 v18.389 抽出。logic verbatim from tab_macro._job_macro._fetch_cpi。
    """
    import datetime as _dt_cpi
    import io as _io_cpi
    import pandas as _pd_cpi
    _s = _make_proxy_session()
    _cpi_errs = []
    # ── 方案0: FRED 公開 fredgraph.csv(CPILFESL,無需 key)────────
    try:
        from src.data.proxy import fetch_url as _fu_cpi
        _r0 = _fu_cpi('https://fred.stlouisfed.org/graph/fredgraph.csv',
                      params={'id': 'CPILFESL'},
                      timeout=10, attempts=1)
        print(f'[Macro/CPI/fredgraph] response={"OK" if _r0 else "None"}')
        if _r0 is not None and _r0.status_code == 200:
            _df0 = _pd_cpi.read_csv(
                _io_cpi.StringIO(_r0.content.decode('utf-8', errors='ignore')))
            _df0 = _df0.dropna()
            if len(_df0) >= 13:
                _vals0 = _pd_cpi.to_numeric(_df0.iloc[:, 1],
                                            errors='coerce').dropna()
                if len(_vals0) >= 13:
                    _yoy = round((_vals0.iloc[-1] / _vals0.iloc[-13] - 1) * 100, 2)
                    # v18.169:補 prev_yoy 供 CPI×Fed 雙頂回落偵測(CPI 月度變化)
                    # v19.173 正名:原寫「MK 黃金拐點」。MK 會被讀成 Mann-Kendall,
                    # 但 `macro_helpers.detect_cpi_fed_double_top` 只是兩點差分規則。
                    # 真正的 Mann-Kendall 在 `shared/mk_test.py`(尚未接線 —— 這裡
                    # 只存本月 + 上月兩個純量,沒有序列可做無母數趨勢檢定)。
                    _prev_yoy = (round((_vals0.iloc[-2] / _vals0.iloc[-14] - 1) * 100, 2)
                                 if len(_vals0) >= 14 else None)
                    _date = str(_df0.iloc[-1, 0])[:10]
                    print(f'[Macro/CPI/fredgraph] ✅ YoY={_yoy:.2f}% prev={_prev_yoy} date={_date}')
                    return {'us_core_cpi': {'yoy': _yoy, 'prev_yoy': _prev_yoy,
                                            'date': _date,
                                            'source': 'FRED/fredgraph.csv',
                                            'series_id': 'CPILFESL'}}
            _cpi_errs.append(f'fredgraph:rows<13({len(_df0)})')
        else:
            _cpi_errs.append(f'fredgraph:HTTP{_r0.status_code if _r0 else "None"}')
    except Exception as _e:
        _cpi_errs.append(f'fredgraph:{type(_e).__name__}')
        print(f'[Macro/CPI/fredgraph] ❌ {scrub_secrets(str(_e))}')
    # ── 方案1: FRED API(CPILFESL + API key 加速)────────────────
    try:
        from src.data.proxy import fetch_url as _fu_cpi
        _cpi_start = (_dt_cpi.datetime.now() - _dt_cpi.timedelta(days=365 * 3)).strftime('%Y-%m-%d')
        _cpi_end = _dt_cpi.datetime.now().strftime('%Y-%m-%d')
        _cpi_p = {'series_id': 'CPILFESL', 'file_type': 'json',
                  'sort_order': 'asc', 'limit': 36,
                  'observation_start': _cpi_start,
                  'observation_end': _cpi_end}
        if fred_api_key:
            _cpi_p['api_key'] = fred_api_key
        _rc1 = _fu_cpi('https://api.stlouisfed.org/fred/series/observations',
                       params=_cpi_p, timeout=12, attempts=1)
        print(f'[Macro/CPI/FRED-API] response={"OK" if _rc1 else "None"}')
        if _rc1 is not None:
            _obs_c = [o for o in _rc1.json().get('observations', [])
                      if o.get('value', '.') != '.']
            if len(_obs_c) >= 13:
                _vals_c = [float(o['value']) for o in _obs_c]
                _yoy = round((_vals_c[-1] / _vals_c[-13] - 1) * 100, 2)
                _prev_yoy = (round((_vals_c[-2] / _vals_c[-14] - 1) * 100, 2)
                             if len(_vals_c) >= 14 else None)
                _date = _obs_c[-1]['date']
                print(f'[Macro/CPI/FRED-API] ✅ YoY={_yoy:.2f}% prev={_prev_yoy} date={_date}')
                return {'us_core_cpi': {'yoy': _yoy, 'prev_yoy': _prev_yoy,
                                        'date': _date,
                                        'source': 'FRED-API',
                                        'series_id': 'CPILFESL'}}
    except Exception as _e:
        _cpi_errs.append(f'FRED-API:{type(_e).__name__}')
        print(f'[Macro/CPI/FRED-API] ❌ {scrub_secrets(str(_e))}')
    # ── 方案2: BLS API(CUSR0000SA0L1E 核心 CPI SA)───────────────
    try:
        _rc = _s.post('https://api.bls.gov/publicAPI/v2/timeseries/data/',
                      json={'seriesid': ['CUSR0000SA0L1E'],
                            'startyear': str(_dt_cpi.date.today().year - 2),
                            'endyear': str(_dt_cpi.date.today().year)},
                      headers={'Content-Type': 'application/json',
                               'User-Agent': 'Mozilla/5.0'},
                      timeout=15, verify=False)
        print(f'[Macro/CPI/BLS] status={_rc.status_code}')
        if _rc.status_code == 200:
            _j = _rc.json()
            _obs = (_j.get('Results') or {}).get('series', [{}])[0].get('data', [])
            if len(_obs) >= 13:
                _s2 = sorted([o for o in _obs if o.get('period', 'M13') != 'M13'],
                             key=lambda x: (x['year'], x['period']))
                _valid = []
                for _o in _s2:
                    try:
                        _v = float(str(_o.get('value', '')).replace(',', ''))
                        if _v > 0:
                            _valid.append((_o, _v))
                    except Exception:
                        pass
                if len(_valid) >= 13:
                    _ents = [o for o, _ in _valid]
                    _vals = [v for _, v in _valid]
                    _yoy = round((_vals[-1] / _vals[-13] - 1) * 100, 2)
                    _prev_yoy = (round((_vals[-2] / _vals[-14] - 1) * 100, 2)
                                 if len(_vals) >= 14 else None)
                    _last = _ents[-1]
                    _date = f"{_last['year']}-{int(_last['period'][1:]):02d}-01"
                    print(f'[Macro/CPI/BLS] ✅ YoY={_yoy:.2f}% prev={_prev_yoy} date={_date}')
                    return {'us_core_cpi': {'yoy': _yoy, 'prev_yoy': _prev_yoy,
                                            'date': _date,
                                            'source': 'BLS',
                                            'series_id': 'CUSR0000SA0L1E'}}
    except Exception as _e:
        _cpi_errs.append(f'BLS:{type(_e).__name__}')
        print(f'[Macro/CPI/BLS] ❌ {scrub_secrets(str(_e))}')
    return {'_err_cpi': ' | '.join(_cpi_errs) or 'all failed'}


@_cache_success_only(ttl=TTL_1HOUR, is_failure=_is_us10y_failure)   # D2-f52:失敗不進快取
def fetch_us10y_block(fred_api_key: str = '') -> dict:
    """美 10 年期殖利率 FRED DGS10(R3 v18.405)。

    對齊 reconcile_panel._get_us10y_pair 需要的 macro_info['us10y']['value']。
    Yahoo ^TNX 由既有 cl_data.intl['10Y公債殖利率'] 提供(雙源對帳 source B)。

    Tier 0:FRED 公開 fredgraph.csv(無需 key)
    Tier 1:FRED API(帶 key 加速,可選)

    Returns:
        {'us10y': {'current': float, 'date': 'YYYY-MM-DD',
                   'source': str, 'series_id': 'DGS10', 'fetched_at': ISO}}
        失敗 → {'us10y': {'_err': str, 'current': None}}
    """
    import io as _io_u
    import pandas as _pd_u
    _errs = []
    # Tier 0:FRED 公開 fredgraph.csv
    try:
        from src.data.proxy import fetch_url as _fu_u
        _r0 = _fu_u('https://fred.stlouisfed.org/graph/fredgraph.csv',
                    params={'id': 'DGS10'},
                    timeout=10, attempts=1)
        if _r0 is not None and _r0.status_code == 200:
            _df0 = _pd_u.read_csv(
                _io_u.StringIO(_r0.content.decode('utf-8', errors='ignore')))
            _df0 = _df0.dropna()
            if len(_df0) >= 1:
                _vals = _pd_u.to_numeric(_df0.iloc[:, 1], errors='coerce').dropna()
                if len(_vals) >= 1 and not _is_finite_num(_vals.iloc[-1]):
                    _vals = _vals.iloc[0:0]   # 批 D2 QA:末筆 ±inf 不放行(c)→ 落到下方既有失敗出口
                if len(_vals) >= 1:
                    _curr = round(float(_vals.iloc[-1]), 3)
                    _date = str(_df0.iloc[-1, 0])[:10]
                    return {'us10y': {
                        'current': _curr, 'date': _date,
                        'value': _curr,  # 對齊 reconcile_panel._get_us10y_pair 取 .value
                        'source': 'FRED/fredgraph.csv:DGS10',
                        'series_id': 'DGS10',
                        'fetched_at': _pd_u.Timestamp.now('UTC').isoformat(),
                    }}
            _errs.append(f'fredgraph:rows<1({len(_df0)})')
        else:
            _errs.append(f'fredgraph:HTTP{_r0.status_code if _r0 else "None"}')
    except Exception as _e:
        _errs.append(f'fredgraph:{type(_e).__name__}:{_e}')
        print(f'[Macro/US10Y/fredgraph] ❌ {scrub_secrets(str(_e))}')
    # 全敗
    print(f'[Macro/US10Y] ⚠️ 全敗 errs={_errs}')
    return {'us10y': {'_err': '|'.join(_errs), 'current': None, 'value': None}}


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_fed_funds_block(fred_api_key: str = '') -> dict:
    """Fed Funds Rate(FEDFUNDS,2 路 fallback)。

    Tier 0: FRED 公開 fredgraph.csv  Tier 1: FRED API(帶 key 加速)

    v18.169 起 CPI×Fed 雙頂回落偵測需 CPI YoY × Fed Rate 同步月度比較。
    (v19.173 正名:原稱「MK 黃金拐點」,MK ≠ Mann-Kendall;真檢定見 shared/mk_test.py)
    P3-D1 v18.389 抽出。logic verbatim from tab_macro._job_macro._fetch_fed_funds。
    """
    import datetime as _dt_ff
    import io as _io_ff
    import pandas as _pd_ff
    _ff_errs = []
    # ── 方案0: FRED 公開 fredgraph.csv(無需 key)────────────────
    try:
        from src.data.proxy import fetch_url as _fu_ff
        _r0 = _fu_ff('https://fred.stlouisfed.org/graph/fredgraph.csv',
                     params={'id': 'FEDFUNDS'},
                     timeout=10, attempts=1)
        print(f'[Macro/FedFunds/fredgraph] response={"OK" if _r0 else "None"}')
        if _r0 is not None and _r0.status_code == 200:
            _df0 = _pd_ff.read_csv(
                _io_ff.StringIO(_r0.content.decode('utf-8', errors='ignore')))
            _df0 = _df0.dropna()
            if len(_df0) >= 2:
                _vals0 = _pd_ff.to_numeric(_df0.iloc[:, 1],
                                           errors='coerce').dropna()
                if len(_vals0) >= 1 and not _is_finite_num(_vals0.iloc[-1]):
                    # 批 Y2(V2-n3,三類 (c)):末筆 ±inf 不放行 → 落到下方既有失敗出口
                    # (比照 fetch_us10y_block 批 D2 QA)。
                    print(f'[Macro/FedFunds/fredgraph] ⚠️ 末筆非有限值 {_vals0.iloc[-1]!r},不採用')
                    _vals0 = _vals0.iloc[0:0]
                if len(_vals0) >= 2 and not _is_finite_num(_vals0.iloc[-2]):
                    # 批 Z1(Y2-n1):前一筆(prev)±inf 同樣不放行 → 落到下方既有失敗出口(轉 FRED-API)。
                    print(f'[Macro/FedFunds/fredgraph] ⚠️ 前一筆非有限值 {_vals0.iloc[-2]!r},不採用')
                    _vals0 = _vals0.iloc[0:0]
                if len(_vals0) >= 2:
                    _curr = round(float(_vals0.iloc[-1]), 2)
                    _prev = round(float(_vals0.iloc[-2]), 2)
                    _date = str(_df0.iloc[-1, 0])[:10]
                    print(f'[Macro/FedFunds/fredgraph] ✅ {_prev:.2f}%→{_curr:.2f}% date={_date}')
                    return {'fed_funds': {'current': _curr, 'prev': _prev,
                                          'date': _date,
                                          'source': 'FRED/fredgraph.csv',
                                          'series_id': 'FEDFUNDS'}}
            _ff_errs.append(f'fredgraph:rows<2({len(_df0)})')
        else:
            _ff_errs.append(f'fredgraph:HTTP{_r0.status_code if _r0 else "None"}')
    except Exception as _e:
        _ff_errs.append(f'fredgraph:{type(_e).__name__}')
        print(f'[Macro/FedFunds/fredgraph] ❌ {scrub_secrets(str(_e))}')
    # ── 方案1: FRED API(FEDFUNDS + API key)────────────────────
    try:
        from src.data.proxy import fetch_url as _fu_ff
        _ff_start = (_dt_ff.datetime.now() - _dt_ff.timedelta(days=365 * 2)).strftime('%Y-%m-%d')
        _ff_end = _dt_ff.datetime.now().strftime('%Y-%m-%d')
        _ff_p = {'series_id': 'FEDFUNDS', 'file_type': 'json',
                 'sort_order': 'asc', 'limit': 24,
                 'observation_start': _ff_start,
                 'observation_end': _ff_end}
        if fred_api_key:
            _ff_p['api_key'] = fred_api_key
        _rc1 = _fu_ff('https://api.stlouisfed.org/fred/series/observations',
                      params=_ff_p, timeout=12, attempts=1)
        print(f'[Macro/FedFunds/FRED-API] response={"OK" if _rc1 else "None"}')
        if _rc1 is not None:
            _obs_f = [o for o in _rc1.json().get('observations', [])
                      if o.get('value', '.') != '.']
            _vals_f = [float(o['value']) for o in _obs_f] if len(_obs_f) >= 2 else []
            if _vals_f and not _is_finite_num(_vals_f[-1]):
                # 批 Y2(V2-n3,三類 (c)):末筆 NaN/±inf 不放行 → 落到下方既有失敗出口
                print(f'[Macro/FedFunds/FRED-API] ⚠️ 末筆非有限值 {_vals_f[-1]!r},不採用')
                _vals_f = []
            if _vals_f and not _is_finite_num(_vals_f[-2]):
                # 批 Z1(Y2-n1):前一筆(prev)NaN/±inf 同樣不放行 → 落到下方既有失敗出口
                print(f'[Macro/FedFunds/FRED-API] ⚠️ 前一筆非有限值 {_vals_f[-2]!r},不採用')
                _vals_f = []
            if _vals_f:
                _curr = round(_vals_f[-1], 2)
                _prev = round(_vals_f[-2], 2)
                _date = _obs_f[-1]['date']
                print(f'[Macro/FedFunds/FRED-API] ✅ {_prev:.2f}%→{_curr:.2f}% date={_date}')
                return {'fed_funds': {'current': _curr, 'prev': _prev,
                                      'date': _date,
                                      'source': 'FRED-API',
                                      'series_id': 'FEDFUNDS'}}
    except Exception as _e:
        _ff_errs.append(f'FRED-API:{type(_e).__name__}')
        print(f'[Macro/FedFunds/FRED-API] ❌ {scrub_secrets(str(_e))}')
    return {'_err_fed_funds': ' | '.join(_ff_errs) or 'all failed'}


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_tw_pmi_block() -> dict:
    """台灣 PMI(CIER 中華經濟研究院,委派 macro_core.fetch_tw_pmi 多源並行賽跑;#1208 PR2 起 7 源)。

    session_state key 仍為 'ism_pmi' 維持向後相容(14 處讀取點不必動),
    內容是台灣 PMI;UI 顯示為「🇹🇼 台灣製造業 PMI」。
    P3-D1 v18.389 抽出。
    """
    from src.data.macro import fetch_tw_pmi as _ftp
    _result = _ftp()
    if _result.get('value') is not None:
        return {'ism_pmi': _result}
    return {'_err_pmi': _result.get('_err_pmi', '本次 7 個來源均未取得可用的 PMI 資料。')}


def _ndc_prev_month_keys(df, value_col: str, cur_date: str) -> dict:
    """同一次抓取、同一份 DataFrame 的「上一列」→ additive 鍵（2026-09-26，燈卡「變化方向」用）。

    只在 FinMind-TBI / 6099-ZIP 兩條分支呼叫（它們手上本來就有整段月序列）；
    StockFeel 分支只有單點 → 不帶，方向列顯示無資料。
    **不新增任何抓取**。回 ``{'prev_score': int, 'prev_date': 'YYYY-MM-DD'}`` 或 ``{}``：
    - 少於 2 列、上一列非數值、超出 [9,45] sanity → ``{}``（§1：不補值）；
    - 兩列月份**不相鄰**（中間缺月）→ ``{}`` —— 否則「較上月」其實是較三個月前。
    ⚠️ 上一列是**本次發布版**的值（官方若回溯修正上月，這裡拿到的是修正後的數字，
      與燈號同一次發布對齊，無 lookahead；§2.3）。
    """
    try:
        if df is None or len(df) < 2:
            return {}
        _row = df.iloc[-2]
        _v = float(_row[value_col])
        if _v != _v:                                    # NaN
            return {}
        _sc = int(round(_v))
        if not (9 <= _sc <= 45):
            return {}
        _pd_s = str(_row['date'])[:10]
        _y0, _m0 = int(_pd_s[:4]), int(_pd_s[5:7])
        _y1, _m1 = int(str(cur_date)[:4]), int(str(cur_date)[5:7])
        if (_y1 - _y0) * 12 + (_m1 - _m0) != 1:
            print(f'[NDC] 上一列 {_pd_s} 與最新 {cur_date} 不是相鄰月份 → 不帶上月值')
            return {}
        return {'prev_score': _sc, 'prev_date': _pd_s}
    except (KeyError, TypeError, ValueError, IndexError) as _e:
        print(f'[NDC] 上月值解析失敗 → 不帶:{type(_e).__name__}: {scrub_secrets(str(_e))}')
        return {}


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_ndc_block() -> dict:
    """NDC 景氣對策信號(FinMind-TBI + data.gov.tw 6099 + StockFeel 三源;MacroMicro 無權利證據,已自取數路徑移除、fail-closed)。

    v10.57.0 復活時「舊源全廢(FinMind/NDC JSON/CKAN/行動版 HTML 都失效)」的
    FinMind 判定為誤診 — 當年打的 dataset 名不存在,真名 `TaiwanBusinessIndicator`
    (國發會官方鏡像)一直可用。v19.85 插為方案 0:官方分數+燈號+真實歸屬月份,
    解掉 StockFeel 文章更新落後 1~2 月造成的 stale(2026-07 實測該文停在 4 月號)。
    P3-D1 v18.389 抽出。
    """
    import re as _re_ndc
    from src.data.proxy import fetch_url as _fu_ndc
    from bs4 import BeautifulSoup as _BS_ndc

    # 方案 0(v19.85): FinMind TaiwanBusinessIndicator — 官方鏡像,月後數日更新
    try:
        from src.data.macro.tw_macro import (
            fetch_business_indicator_series as _f_tbi,
        )
        _df_tbi = _f_tbi(months_back=8)
        if _df_tbi is not None and not _df_tbi.empty:
            _row_tbi = _df_tbi.iloc[-1]
            _sc_tbi = int(round(float(_row_tbi['monitoring'])))
            if 9 <= _sc_tbi <= 45:
                _d_tbi = str(_row_tbi['date'])[:10]
                _col_tbi = (str(_row_tbi.get('monitoring_color') or '').strip()
                            or None)
                print(f'[NDC/FinMind-TBI] ✅ score={_sc_tbi} date={_d_tbi} '
                      f'color={_col_tbi}')
                return {'ndc_signal': {'score': _sc_tbi, 'signal': _col_tbi,
                                       'date': _d_tbi,
                                       'source': 'FinMind:TaiwanBusinessIndicator',
                                       # 2026-09-26 additive(既有鍵值不變)
                                       **_ndc_prev_month_keys(_df_tbi, 'monitoring', _d_tbi)}}
            print(f'[NDC/FinMind-TBI] ⚠️ 分數 {_sc_tbi} 超出 [9,45] sanity,跳過')
    except Exception as _e_tbi:
        print(f'[NDC/FinMind-TBI] ❌ {type(_e_tbi).__name__}: {scrub_secrets(str(_e_tbi))}')

    # 方案 0.5(v19.203 稽核修): 官方 data.gov.tw 6099「景氣指標及燈號」ZIP(keyless,
    # 走 NAS proxy 可達 TW,含官方 monitoring_color 燈號字串)。
    # 原 fetch_ndc_block 從 TBI(疑付費 tier/被 egress 擋)直接跳到 StockFeel 的**凍結
    # 靜態文章**(實測停在舊月號)→ 面板永遠落後;而姊妹 fetch_ndc_signal_history 早就
    # 在用這個官方 ZIP 源。此處補齊該官方 fallback(§2.1 官方優先於第三方 HTML 抓)。
    try:
        from src.data.macro.tw_macro import _dgtw_ndc_signal_from_zip as _f_zip_ndc
        _z_ndc = _f_zip_ndc(label='ndc_signal')
        if _z_ndc is not None and not _z_ndc.empty:
            _row_z = _z_ndc.iloc[-1]                      # 官方 ZIP 升序 → 末列為最新
            _sc_z = int(round(float(_row_z['value'])))
            if 9 <= _sc_z <= 45:
                _d_z = str(_row_z['date'])[:10]
                _col_z = (str(_row_z.get('color') or '').strip() or None)
                print(f'[NDC/dgtw-6099-ZIP] ✅ score={_sc_z} date={_d_z} color={_col_z}')
                return {'ndc_signal': {'score': _sc_z, 'signal': _col_z, 'date': _d_z,
                                       'source': 'data.gov.tw:6099(景氣指標及燈號)',
                                       # 2026-09-26 additive(既有鍵值不變)
                                       **_ndc_prev_month_keys(_z_ndc, 'value', _d_z)}}
            print(f'[NDC/dgtw-6099-ZIP] ⚠️ 分數 {_sc_z} 超出 [9,45] sanity,跳過')
    except Exception as _e_zip_ndc:
        print(f'[NDC/dgtw-6099-ZIP] ❌ {type(_e_zip_ndc).__name__}: {scrub_secrets(str(_e_zip_ndc))}')

    # 方案 A: StockFeel 股感(每月更新文章,HTML 含「綜合分數 39」)
    try:
        _sf_url = ('https://www.stockfeel.com.tw/'
                   '%E6%99%AF%E6%B0%A3%E5%B0%8D%E7%AD%96%E4%BF%A1%E8%99%9F-'
                   '%E6%99%AF%E6%B0%A3%E6%8C%87%E6%A8%99-%E7%B7%A8%E5%88%B6-'
                   '%E5%9C%8B%E7%99%BC%E6%9C%83/')
        _sf_r = _fu_ndc(_sf_url, timeout=12, attempts=1)
        if _sf_r is not None:
            _sf_r.encoding = 'utf-8'
            _txt_sf = _BS_ndc(_sf_r.text, 'html.parser').get_text(' ', strip=True)
            # 方案 A1: 嚴格 regex（不跨句號，原始模式）
            _m_sf = _re_ndc.search(
                r'(20\d{2})\s*年\s*(\d{1,2})\s*月[^。]{0,80}?綜合(?:判斷)?分數[^\d]{0,15}(\d{1,2})\s*分',
                _txt_sf)
            if _m_sf:
                _yr_sf, _mo_sf, _sc_sf = _m_sf.group(1), _m_sf.group(2), int(_m_sf.group(3))
                if 9 <= _sc_sf <= 45:
                    _date_sf = f'{_yr_sf}-{int(_mo_sf):02d}-01'
                    print(f'[NDC/StockFeel-A1] ✅ score={_sc_sf} date={_date_sf}')
                    return {'ndc_signal': {'score': _sc_sf, 'signal': None,
                                           'date': _date_sf, 'source': 'StockFeel'}}
            # 方案 A2: 寬鬆 regex（允許跨句號，re.DOTALL；抓最近年月 + 分數）
            _m_sf2 = _re_ndc.search(
                r'(20\d{2})\s*年\s*(\d{1,2})\s*月.{0,300}?(?:綜合(?:判斷)?分數|景氣對策信號).{0,60}?(\d{1,2})\s*分',
                _txt_sf, _re_ndc.DOTALL)
            if _m_sf2:
                _yr_sf2, _mo_sf2, _sc_sf2 = _m_sf2.group(1), _m_sf2.group(2), int(_m_sf2.group(3))
                if 9 <= _sc_sf2 <= 45:
                    _date_sf2 = f'{_yr_sf2}-{int(_mo_sf2):02d}-01'
                    print(f'[NDC/StockFeel-A2] ✅ score={_sc_sf2} date={_date_sf2}')
                    return {'ndc_signal': {'score': _sc_sf2, 'signal': None,
                                           'date': _date_sf2, 'source': 'StockFeel'}}
            # 方案 A3: 只抓「對策信號總分/綜合分數 N 分」近年月
            _m_sf3 = _re_ndc.search(
                r'(?:對策信號|綜合分數|景氣燈號).{0,20}?(\d{2})\s*分',
                _txt_sf)
            if _m_sf3:
                _sc_sf3 = int(_m_sf3.group(1))
                if 9 <= _sc_sf3 <= 45:
                    # 補日期：從文中取最近年月
                    _dm3 = _re_ndc.search(r'(20\d{2})\s*年\s*(\d{1,2})\s*月', _txt_sf)
                    _d3 = (f'{_dm3.group(1)}-{int(_dm3.group(2)):02d}-01'
                           if _dm3 else '')
                    print(f'[NDC/StockFeel-A3] ✅ score={_sc_sf3} date={_d3}')
                    return {'ndc_signal': {'score': _sc_sf3, 'signal': None,
                                           'date': _d3, 'source': 'StockFeel'}}
            print('[NDC/StockFeel] ⚠️ A1/A2/A3 均未匹配')
    except Exception as _e_sf:
        print(f'[NDC/StockFeel] ❌ {type(_e_sf).__name__}: {scrub_secrets(str(_e_sf))}')

    print('[NDC] ⚠️ 三源皆失敗(FinMind-TBI / data.gov.tw 6099 / StockFeel),回 _err_ndc 標記')
    return {'_err_ndc': 'FinMind-TBI + data.gov.tw 6099 + StockFeel 三源皆失敗'}


def _parse_customs_export_csv(text: str):
    """解析海關 6053 出口 CSV（純函式,可單測）。

    探針 run 29186611230（美國 IP + NAS）實測真實格式:
        "年度","月份","出口總值(新臺幣千元)","出口(新臺幣千元)",...
        "115","4","2153671224","1965063010",...   # 民國年、降序、新臺幣千元
    §4.1 單位:**新臺幣計價**（與財政部美元頭條 +40.3% 有匯率落差,caller 標
    ccy=TWD 誠實區分）。§7 數學式:
        西元年 = 民國年 + 1911
        YoY% = (出口總值[西元Y,M] / 出口總值[西元Y-1,M] − 1) × 100   ← 同月對齊,非 iloc
    sanity:base>0、YoY∈[-80,200]、民國年≥50、月∈[1,12]。

    Returns: {'yoy': float, 'date': 'YYYY-MM'} 或 None。
    """
    import csv as _csv3
    import io as _io3
    _rows = list(_csv3.DictReader(_io3.StringIO(text)))
    if len(_rows) < 13:
        return None
    _cols = list(_rows[0].keys())
    _yr_c = next((c for c in _cols if '年度' in str(c)), None)
    _mo_c = next((c for c in _cols
                  if '月份' in str(c) or str(c).strip() == '月'), None)
    # 出口總值優先（含復出口,對齊頭條口徑）;無則純出口。排除 增/率/比/差/復/進
    _val_c = next((c for c in _cols if '出口總值' in str(c)), None) \
        or next((c for c in _cols if str(c).startswith('出口')
                 and not any(_x in str(c)
                             for _x in ('增', '率', '比', '差', '復'))), None)
    if not (_yr_c and _mo_c and _val_c):
        return None
    _by_ym: dict = {}   # (西元年, 月) -> 出口總值(千元)
    for _r in _rows:
        try:
            _roc = int(str(_r.get(_yr_c, '')).strip())
            _mo = int(str(_r.get(_mo_c, '')).strip())
            _v = float(str(_r.get(_val_c, '')).replace(',', '').strip())
        except (ValueError, TypeError):
            continue
        if _roc < 50 or not (1 <= _mo <= 12):   # 民國年 sanity
            continue
        _by_ym[(roc_to_gregorian_year(_roc), _mo)] = _v
    if len(_by_ym) < 13:
        return None
    _latest = max(_by_ym)              # (西元年, 月)
    _base_k = (_latest[0] - 1, _latest[1])   # 去年同月
    if _base_k not in _by_ym:
        return None
    _v_now, _v_base = _by_ym[_latest], _by_ym[_base_k]
    if _v_base <= 0:
        return None
    _yoy = round((_v_now / _v_base - 1) * 100, 2)
    if not (-80 <= _yoy <= 200):
        return None
    return {'yoy': _yoy, 'date': f'{_latest[0]}-{_latest[1]:02d}'}


@_cache_success_only(ttl=TTL_1HOUR)   # v19.113:失敗不進快取
def fetch_export_block(fred_api_key: str = '', finmind_token: str = '') -> dict:
    """台灣出口 YoY(海關出口年增率,5 路 fallback)。

    Tier 0: stat.gov.tw(DGBAS 官方點資料頁,走 fetch_url NAS proxy)
    Tier 1: FRED API XTEXVA01TWM664S(OECD MEI;⚠️ OECD 已停止 MEI 供應,
            FRED 端此系列 2024 起不再更新/可能下架 — 保留待證,失敗無害)
    Tier 2: data.gov.tw dataset 6053(海關進出口貿易統計)
    Tier 3: FRED fredgraph CSV(同上系列,同上警語)
    Tier 4: data.gov.tw CKAN(財政部進出口統計 fallback)
    (v19.113 拔除原 MOF trade CSV 段 — 探針實錘舊端點族已下架,見下)

    (v19.85 拔除)原「FinMind TaiwanEconomicIndicator」段 — 該 dataset 名
    不存在於 FinMind(SDK 2.0.4 Dataset 枚舉 + 官方文件皆無),段位從未命中,
    只浪費一次 API 呼叫;FinMind 亦無出口/貿易替代 dataset,故直接移除(§3.3)。
    ⚠️ Tier 0/2/3/5 為台灣官方站,Streamlit Cloud 境外 IP 常被 WAF/geo 擋
    → 實際存活依賴 NAS proxy;NAS 掛掉時本鏈可能全滅(見 STATE v19.85 診斷)。

    全敗回 {'_err_export': 'src:err | ...'}(v19.112 起;僅診斷鍵、**不捏造**任何數值鍵),caller 顯示「待取得」placeholder + 錯誤碼面板可見。
    P3-D1 v18.389 抽出。logic verbatim from tab_macro._job_macro._fetch_export。
    """
    import datetime as _dt_ex
    import io as _io_ex
    import re as _re_ex
    import pandas as _pd7
    # v19.112:per-tier fail token(對齊 fetch_ism_pmi/fetch_tw_pmi 的 errs 模式),
    # 全敗時回 {'_err_export': ...} 供 v18.194 錯誤碼面板 + health_inspector 顯示。
    _ex_errs: list[str] = []
    _s_ex = _make_proxy_session()
    _s_ex.verify = False
    _s_ex.headers.update({'User-Agent': 'Mozilla/5.0',
                          'Accept': 'application/json'})

    # 方案 0: 中華民國統計資訊網 stat.gov.tw 出口年增率
    try:
        from src.data.proxy import fetch_url as _fu_stat
        from bs4 import BeautifulSoup as _BS_stat
        _stat_url = ('https://www.stat.gov.tw/Point.aspx?'
                     'sid=t.8&n=3587&sms=11480')
        _r_stat = _fu_stat(_stat_url, timeout=12, attempts=1)
        if _r_stat is not None and _r_stat.status_code == 200:
            _r_stat.encoding = 'utf-8'
            _txt_stat = _BS_stat(_r_stat.text, 'html.parser').get_text(' ', strip=True)
            _m_stat = _re_ex.search(
                r'(20\d{2})\s*年\s*(\d{1,2})\s*月[^。]{0,80}?'
                r'出口[^。]{0,30}?年增率?[^\d\-]{0,15}(-?\d{1,3}\.\d)\s*%?',
                _txt_stat)
            if _m_stat:
                _yr_s, _mo_s = int(_m_stat.group(1)), int(_m_stat.group(2))
                _yoy_s = float(_m_stat.group(3))
                if 1 <= _mo_s <= 12 and -80 <= _yoy_s <= 200:
                    _date_s = f'{_yr_s}-{_mo_s:02d}'
                    print(f'[Export/stat.gov.tw] ✅ YoY={_yoy_s:.2f}% date={_date_s}')
                    return {'tw_export': {'yoy': _yoy_s, 'date': _date_s,
                                          'source': 'stat.gov.tw'}}
            print('[Export/stat.gov.tw] ❌ HTML 未含可解析 YoY')
            _ex_errs.append('stat.gov.tw:no-parse')
        else:
            print(f'[Export/stat.gov.tw] ❌ HTTP {getattr(_r_stat, "status_code", "None")}')
            _ex_errs.append(f'stat.gov.tw:HTTP {getattr(_r_stat, "status_code", None)}')
    except Exception as _e_stat:
        print(f'[Export/stat.gov.tw] ❌ {type(_e_stat).__name__}: {scrub_secrets(str(_e_stat))}')
        _ex_errs.append(f'stat.gov.tw:{type(_e_stat).__name__}')

    # (v19.85 拔除)原「方案 FM: FinMind TaiwanEconomicIndicator」— dataset 名
    # 不存在(見 docstring),從未命中。FinMind 無出口替代 dataset,不補段。

    # 方案 FRED-API: FRED series API(比 fredgraph.csv 更穩定, 需 fred_api_key)
    if fred_api_key:
        try:
            from src.data.macro.macro_core import fetch_fred as _fetch_fred_api
            _df_fredapi = _fetch_fred_api('XTEXVA01TWM664S', fred_api_key, n=60)
            if not _df_fredapi.empty and len(_df_fredapi) >= 13:
                _df_fredapi = _df_fredapi.sort_values('date')
                _cur_fa = float(_df_fredapi['value'].iloc[-1])
                _prev_fa = float(_df_fredapi['value'].iloc[-13])
                if _prev_fa and _prev_fa != 0:
                    _yoy_fa = round((_cur_fa - _prev_fa) / abs(_prev_fa) * 100, 2)
                    _date_fa = str(_df_fredapi['date'].iloc[-1])[:10]
                    print(f'[Export/FRED-API] ✅ YoY={_yoy_fa:.2f}% date={_date_fa}')
                    return {'tw_export': {'yoy': _yoy_fa, 'date': _date_fa,
                                          'source': 'FRED-API/XTEXVA01TWM664S'}}
            _ex_errs.append('FRED-API:未取得有效序列(OECD MEI 停更)')
        except Exception as _e_fa:
            print(f'[Export/FRED-API] ❌ {scrub_secrets(str(_e_fa))}')
            _ex_errs.append(f'FRED-API:{type(_e_fa).__name__}')
    else:
        _ex_errs.append('FRED-API:skip(無 FRED key)')

    # (v19.113 拔除)方案 MOF service.mof.gov.tw trade CSV — 探針
    # run 29182317622 實錘該端點族 NAS+直連皆無回應(舊制式已下架),
    # 留著只是每輪多打 4 個必死 URL。user 核准提案②移除。

    # 方案 DGTW: 海關 6053 出口統計
    # v19.117:探針 run 29223581269 實錘 — data.gov.tw catalog metadata hop 從雲端 IP
    # 不穩(同 run deep-dump 打 metadata/6100 成功、production 秒級後打同 URL 卻「無回應」),
    # 但**資源 CSV 直連 opendata.customs.gov.tw 穩定 200**(run 29186611230+29223581269
    # 兩次一致)。海關 opendata 才是實際 T1 源,data.gov.tw 僅為 catalog 指標。
    # → ① 先直打海關 opendata 直連 URL(繞過脆弱 catalog),失敗才 ② 回退 metadata resolution。
    try:
        from src.data.proxy import fetch_url as _fu_ex
        # ① 直連海關 opendata(繞過 data.gov.tw catalog metadata 脆弱環)
        try:
            # v19.119:收 timeout 進 orchestrator 70s budget(見下段註)。海關 opendata
            # 探針兩 run 皆快速 200 → 15s×1 足夠;過長會撐爆 macro_trio inner 70s → 整個
            # export block 被 cancel → tw_export 消失 → 卡片「待取得」(v19.116/117 反噬)。
            _rc_direct = _fu_ex('https://opendata.customs.gov.tw/data/6053/csv.csv',
                                timeout=15, attempts=1)
            if _rc_direct is not None and _rc_direct.status_code == 200:
                _parsed_direct = _parse_customs_export_csv(
                    _rc_direct.content.decode('utf-8-sig', errors='ignore'))
                if _parsed_direct:
                    print(f"[Export/customs-direct-6053] ✅ "
                          f"YoY={_parsed_direct['yoy']:.2f}% date={_parsed_direct['date']}"
                          f"（海關 opendata 直連,繞過 catalog）")
                    return {'tw_export': {'yoy': _parsed_direct['yoy'],
                                          'date': _parsed_direct['date'],
                                          'ccy': 'TWD',
                                          'source': 'opendata.customs.gov.tw/6053(海關新臺幣出口總值,直連)'}}
        except Exception as _e_direct:
            # §1 Fail Loud:不 pass,記診斷 token 後落 ② metadata 回退
            _ex_errs.append(f'customs-direct/6053:{type(_e_direct).__name__}')
        # ② 回退:data.gov.tw catalog metadata → 解析 resource URL(catalog 偶爾活)
        _ex_round: dict = {}     # 單一 ID 404 不算端點故障；整輪全失敗才記一次（tw_macro._dgtw_round_end）
        for _meta_url_ex in (
            'https://data.gov.tw/api/v2/rest/dataset/6053',
            'https://data.gov.tw/api/v1/rest/dataset/6053',
        ):
            try:
                # v19.119:data.gov.tw catalog metadata 為**脆弱備援**(customs-direct 已先試),
                # 收 10s×1 fast-fail 進 orchestrator 70s budget(v19.116 的 25s×2×2URL=100s
                # 是撐爆 budget → export block 被砍 → 待取得 的主因之一)。
                from src.data.macro.tw_macro import dgtw_catalog_get as _dgtw_get_ex   # 斷路器包裝（catalog 退役）
                _rm_ex = _dgtw_get_ex(_meta_url_ex, dataset_level=True, round_=_ex_round, timeout=10, attempts=1,
                                      headers={'Accept': 'application/json'})
                if _rm_ex is None or _rm_ex.status_code != 200:
                    continue
                _jm_ex = _rm_ex.json()
                _res_ex = (_jm_ex.get('result', {}).get('resources')
                           or _jm_ex.get('resources')
                           or _jm_ex.get('result', {}).get('distribution')
                           or [])
                _csv_url_ex = None
                for _it in _res_ex:
                    _fmt = str(_it.get('format', '')).upper()
                    _u = (_it.get('url') or _it.get('resourceDownloadUrl')
                          or _it.get('downloadUrl'))
                    if _fmt in ('CSV', 'TEXT', 'XLS', 'XLSX') and _u:
                        _csv_url_ex = _u
                        break
                if not _csv_url_ex:
                    continue
                _rc_ex = _fu_ex(_csv_url_ex, timeout=12, attempts=1)  # v19.119 收 70s budget
                if _rc_ex is None or _rc_ex.status_code != 200:
                    continue
                # v19.115:探針 run 29186611230 實錘 6053 resource =
                # opendata.customs.gov.tw/data/6053/csv.csv,格式為「民國年度/月份
                # 分兩欄、降序、新臺幣千元」— 原 parser 三處對不上:(a) 年度/月份
                # 未合併(只抓月份無年)、(b) iloc[-1] 取到最舊列(源降序未 sort)、
                # (c) 未按同月對齊。改交 _parse_customs_export_csv 解析（純函式）。
                _parsed_ex = _parse_customs_export_csv(
                    _rc_ex.content.decode('utf-8-sig', errors='ignore'))
                if _parsed_ex:
                    print(f"[Export/data.gov.tw-6053] ✅ "
                          f"YoY={_parsed_ex['yoy']:.2f}% date={_parsed_ex['date']}"
                          f"（海關新臺幣出口總值）")
                    return {'tw_export': {'yoy': _parsed_ex['yoy'],
                                          'date': _parsed_ex['date'],
                                          'ccy': 'TWD',
                                          'source': 'data.gov.tw/6053(海關新臺幣出口總值)'}}
            except Exception:
                continue
        from src.data.macro.tw_macro import _dgtw_round_end as _dgtw_round_end_ex
        _dgtw_round_end_ex(_ex_round)
        _ex_errs.append('data.gov.tw/6053:metadata/CSV 無回應或欄位不符')
    except Exception as _e_dgtw:
        print(f'[Export/data.gov.tw-6053] ❌ {type(_e_dgtw).__name__}: {scrub_secrets(str(_e_dgtw))}')
        _ex_errs.append(f'data.gov.tw/6053:{type(_e_dgtw).__name__}')

    # 方案 FRED: FRED CSV(XTEXVA01TWM664S,OECD MEI,延遲 2-3 月)
    try:
        from src.data.proxy import fetch_url as _fu_ex
        _ex_start = (_dt_ex.datetime.now() - _dt_ex.timedelta(days=365 * 5)).strftime('%Y-%m-%d')
        _ex_end = _dt_ex.datetime.now().strftime('%Y-%m-%d')
        _fred_ex_p = {'id': 'XTEXVA01TWM664S', 'observation_start': _ex_start,
                      'observation_end': _ex_end}
        if fred_api_key:
            _fred_ex_p['api_key'] = fred_api_key
        _r_fred = _fu_ex('https://fred.stlouisfed.org/graph/fredgraph.csv',
                         params=_fred_ex_p, timeout=8, attempts=1)
        print(f'[Export/FRED-XTEXVA01TWM664S] response={"OK" if _r_fred else "None"}')
        if _r_fred is not None and _r_fred.text.strip():
            _df_fred = _pd7.read_csv(
                _io_ex.StringIO(_r_fred.text),
                names=['date', 'value'], skiprows=1)
            _df_fred['value'] = _pd7.to_numeric(_df_fred['value'], errors='coerce')
            _df_fred = _df_fred.dropna(subset=['value'])
            if len(_df_fred) >= 13:
                _cur_f = float(_df_fred['value'].iloc[-1])
                _prev_f = float(_df_fred['value'].iloc[-13])
                if _prev_f and _prev_f != 0:
                    _yoy_f = round((_cur_f - _prev_f) / abs(_prev_f) * 100, 2)
                    _date_f = str(_df_fred['date'].iloc[-1])[:7]
                    print(f'[Export/FRED-XTEXVA01TWM664S] ✅ YoY={_yoy_f:.2f}% date={_date_f}')
                    return {'tw_export': {'yoy': _yoy_f, 'date': _date_f,
                                          'source': 'FRED/XTEXVA01TWM664S'}}
        _ex_errs.append('FRED-CSV:未取得有效序列(OECD MEI 停更)')
    except Exception as _e_fred:
        print(f'[Export/FRED-XTEXVA01TWM664S] ❌ {type(_e_fred).__name__}: {scrub_secrets(str(_e_fred))}')
        _ex_errs.append(f'FRED-CSV:{type(_e_fred).__name__}')

    # 方案 GOV-MOF: data.gov.tw CKAN(財政部進出口統計)
    try:
        _pkg2 = _s_ex.get(
            'https://data.gov.tw/api/3/action/package_search',
            params={'q': '進出口貿易統計', 'fq': 'organization:mof', 'rows': 5},
            headers={'Accept': 'application/json'},
            timeout=5)
        _pkg2_j = _pkg2.json()
        _res_id2 = None
        for _pk2 in ((_pkg2_j.get('result') or {}).get('results') or []):
            for _rs2 in (_pk2.get('resources') or []):
                if _rs2.get('format', '').upper() in ('CSV', 'TEXT'):
                    _res_id2 = _rs2.get('url') or _rs2.get('download_url')
                    break
            if _res_id2:
                break
        if _res_id2:
            _csv_ex = _s_ex.get(_res_id2, timeout=10)
            _df_ex = _pd7.read_csv(
                _io_ex.StringIO(_csv_ex.content.decode('utf-8-sig', errors='ignore')))
            _val_k = next((c for c in _df_ex.columns
                           if '出口' in c and '值' in c and '增' not in c), None)
            _dt_k = next((c for c in _df_ex.columns
                          if '年月' in c or '月份' in c or 'DATE' in c.upper()), None)
            if _val_k and _dt_k and len(_df_ex) >= 13:
                # v19.133 資料穩健:MOF CKAN CSV 列序不保證(常降序),先依年月排序再取
                # iloc[-1]/[-13]。否則會拿到最舊列 → YoY 算反(對照 line 896 FRED-API 路徑
                # 已 sort;line 979 註解早點名此 pattern)。MOF「年月」為 YYYYMM,數值/字典序=時序。
                _df_ex = _df_ex.dropna(subset=[_val_k]).sort_values(_dt_k)
                _cur = float(str(_df_ex[_val_k].iloc[-1]).replace(',', ''))
                _prev = float(str(_df_ex[_val_k].iloc[-13]).replace(',', ''))
                if _prev != 0:
                    _yoy = round((_cur - _prev) / abs(_prev) * 100, 2)
                    _dv = str(_df_ex[_dt_k].iloc[-1])[:7]
                    print(f'[Export/gov-mof] ✅ YoY={_yoy:.2f}% date={_dv}')
                    return {'tw_export': {'yoy': _yoy, 'date': _dv, 'source': 'MOF-CSV'}}
        print(f'[Export/gov-mof] ❌ res_id={_res_id2}')
        _ex_errs.append('CKAN:無 CSV 資源或欄位不符')
    except Exception as _e_gov2:
        print(f'[Export/gov-mof] ❌ {type(_e_gov2).__name__}: {scrub_secrets(str(_e_gov2))}')
        _ex_errs.append(f'CKAN:{type(_e_gov2).__name__}')

    # §1 Fail Loud:所有方案全失敗 → **不捏造**任何數值(原 v18.330 修正)。
    # v19.112:改回 {'_err_export': ...} fail-trace token — section_mid 錯誤碼面板
    # (v18.194)與 health_inspector 的 `_err_export` 讀取端原為死鍵(從無 setter),
    # 出口全敗時 user 看不到任何錯誤碼。token 僅含「來源:錯誤型別」診斷字串,
    # 不含 'tw_export' key = 仍不貢獻任何數值,§1 不捏造精神不變。
    _err_msg_ex = ' | '.join(_ex_errs) or 'all 6 tiers failed'
    print(f'[Export/fallback] ⚠️ 所有方案全失敗 → 回 _err_export 診斷 token'
          f'(不捏造假值),UI 顯示「待取得」:{_err_msg_ex}')
    return {'_err_export': _err_msg_ex}
