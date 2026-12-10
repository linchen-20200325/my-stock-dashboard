"""src/data/stock/share_capital_fetcher.py — 個股股本 L1 fetcher(v18.412 R-FETCH-1).

從 src/ui/tabs/tab_stock.py:71 搬出(原 `_fetch_share_capital`),修正 §8.2 違憲:
原為 UI 層(L5)藏 L1 fetcher,完整 FinMind REST API 呼叫 + cache 邏輯。

職責:抓 FinMind TaiwanStockBalanceSheet 最新一季的「股本」(普通股股本)。
供龍頭預警區(stock_sections.section_dragon_alert)計算「合約負債 / 資本支出 對股本
比」真實比例 — 取代舊版 >0 假判斷。

§8.2 layer:L1 Data(EX-CACHE-1 letter-compliant try/import streamlit fallback)。
S-PROV-1 phase 19:success-path provenance log 保留(stderr)。
"""
from __future__ import annotations

# EX-CACHE-1 letter-compliant: 純 py 環境(無 Streamlit lifecycle)時 fallback no-op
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

from shared.data_categories import CAT_STOCK
from shared.fail_cooldown import (CachedFailure as _CachedFailure, FailCooldown as _FailCooldown,
                                  NO_HIT as _FC_NO_HIT)
from shared.fetch_monitor import monitored
from shared.ttls import TTL_1DAY
from src.config import FINMIND_API_URL  # Batch 10b v18.412 SSOT
from src.data.core.provenance import prov_log
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


#: XV-M3-S4a(40·§1.A-3 (b)):股本抓取失敗退避。冷卻期內同一檔不重打 FinMind,回同一份失敗值(0.0)。
_share_capital_fail_cooldown = _FailCooldown()


def fetch_share_capital(sid: str) -> float:
    """FinMind 抓最新一季股本(普通股股本),回傳原始元值;失敗回 0(public wrapper,XV-M3-S4a)。

    抓取**確定失敗**(HTTP≠200、FinMind JSON status≠200、連線／解析例外)時回 0.0,但**不進**
    st.cache_data(原凍結 TTL_1DAY;§1.A-3 (a)),且 `FAIL_COOLDOWN_SEC` 秒內同一檔不重打上游(§1.A-3 (b));
    HTTP 200 但無資料／無股本列＝確定性結果,照舊快取。簽章、回傳值型別與 0.0 語意不變。`.clear()` 同清兩者。
    """
    _hit, _gen = _share_capital_fail_cooldown.begin(sid)
    if _hit is not _FC_NO_HIT:
        return _hit
    try:
        _res = _fetch_share_capital_body(sid)
    except _CachedFailure as _cf:
        return _share_capital_fail_cooldown.fail(sid, _gen, _cf.payload)
    _share_capital_fail_cooldown.success(sid)
    return _res


def _clear_fetch_share_capital() -> None:
    getattr(_fetch_share_capital_body, "clear", lambda: None)()
    _share_capital_fail_cooldown.clear()


@st.cache_data(ttl=TTL_1DAY, show_spinner=False)
@monitored('fetch_share_capital', category=CAT_STOCK, frequency='quarterly',
           registry_key=None)  # v19.105 cache 內=只記真實抓;registry key 動態 per 股(scanner B5 `[個股] {sid} | 股本`),固定填必孤兒誤報 → 誠實 None
def _fetch_share_capital_body(sid: str) -> float:
    """快取本體:確定失敗拋 `_CachedFailure(0.0)`(不入 st.cache_data;monitored 記 failed,wrapper 回 0.0)。

    Args:
        sid: 股票代碼(如 "2330")

    Returns:
        float 股本值(元;0.0 代表無資料;抓取失敗由 wrapper 回 0.0)
    """
    import os as _os_sc
    import datetime as _dt_sc
    import requests as _rq_sc
    try:
        _tok = _os_sc.environ.get('FINMIND_TOKEN', '')
        _start = (_dt_sc.date.today() - _dt_sc.timedelta(days=540)).strftime('%Y-%m-%d')
        _p = {'dataset': 'TaiwanStockBalanceSheet', 'data_id': sid, 'start_date': _start}
        # S8 v19.78 UA 補漏(v19.82):原 plain requests 無 UA 易被限流,走
        # data_loader._fm_raw_headers SSOT(同 app_stock_fetchers 前例)。
        # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access log)
        # 推翻 v19.82 的「token 維持走 params」— 改把 _tok 交給 _fm_raw_headers,
        # 由它組 Authorization: Bearer;params 不再含 token。
        from src.data.core.data_loader import _fm_raw_headers as _fm_hdrs_sc
        _r = _rq_sc.get(FINMIND_API_URL,
                        params=_p, headers=_fm_hdrs_sc(_tok), timeout=15)
        if _r.status_code != 200:
            raise _CachedFailure(0.0)          # HTTP≠200＝確定失敗(原誤當「無資料」凍結 1 日)
        _j = _r.json()
        if not isinstance(_j, dict):
            raise _CachedFailure(0.0)
        if _j.get('status') not in (None, 200):
            raise _CachedFailure(0.0)          # FinMind JSON status≠200(402/429/5xx)＝確定失敗
        _data = _j.get('data', []) or []
        if not _data:
            return 0.0
        _dates = sorted({_row.get('date', '') for _row in _data}, reverse=True)
        _latest = _dates[0] if _dates else ''
        for _row in _data:
            if _row.get('date') != _latest:
                continue
            _t = str(_row.get('type', ''))
            _nm = str(_row.get('origin_name', ''))
            if (_t in ('CommonStock', 'OrdinaryShare', 'ShareCapital')
                    or '股本' in _t or '普通股股本' in _nm or '股本' in _nm):
                try:
                    _v = float(str(_row.get('value', 0) or 0).replace(',', ''))
                    if _v > 0:
                        # v18.356 PR-Q5b S-PROV-1 phase 19:success-path provenance
                        prov_log('fetch_share_capital', 'FinMind:TaiwanStockBalanceSheet',
                                 f'float:{_v}', ticker=sid)
                        return _v
                except (TypeError, ValueError):
                    continue
        return 0.0
    except _CachedFailure:
        raise
    except Exception as _e:
        import sys as _sys
        print(f'[fetch_share_capital] swallow: {type(_e).__name__}: {scrub_secrets(str(_e))}', file=_sys.stderr)
        raise _CachedFailure(0.0)              # 例外＝確定失敗:回 0.0 但不入快取


fetch_share_capital.clear = _clear_fetch_share_capital
