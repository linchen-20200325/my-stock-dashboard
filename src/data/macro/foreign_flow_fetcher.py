"""src/data/macro/foreign_flow_fetcher.py — 外資資金流量 fetcher(L1 Data)。

v18.425 Phase 2 Batch 3a:從 `src/ui/tabs/hot_money.py:135`(L5 UI)抽出。

**動機**:Phase 1 §0.11 audit 點名 R-UI-FETCH-1 — L5 UI Tab 不應定義 L1 fetcher
(違反 §8.2 + EX-PASSTHRU-1 規範只允許 pass-through,不允許新建 fetcher)。

**回溯相容**:`src/ui/tabs/hot_money.py:fetch_foreign_flow_series` 改 thin re-export,
caller(本檔 `render_hot_money_section` / tab_macro.py)無需改 import path。

**§8.2.A EX-CACHE-1 letter compliance**:條件 import streamlit + _NoOpST fallback,
僅用 `@st.cache_data` 裝飾器(無 UI 呼叫)。

對外 API:
- `fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]`
  回 (df[date, foreign_net_yi 億元], error_msg or "")
"""
from __future__ import annotations

import datetime as _dt

import pandas as pd

# §8.2.A EX-CACHE-1:條件 import streamlit + 無 UI 呼叫 fallback。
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

from shared.fail_cooldown import (CachedFailure as _CachedFailure, FailCooldown as _FailCooldown,
                                  NO_HIT as _FC_NO_HIT)
from shared.inst_labels import is_finmind_foreign_investor, is_foreign_dealer_label  # 批 Z40 SSOT(L0)
from shared.ttls import TTL_30MIN
from src.data.core.provenance import prov_log


#: XV-M3-S4g(40·§1.A-3 (b)):外資買賣超抓取失敗退避。冷卻期內同 (days, token) 不重打 FinMind,回同一份失敗值。
_foreign_flow_fail_cooldown = _FailCooldown()


def fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]:
    """抓最近 N 天外資買賣超(走 L1 finmind_client(同 leading_indicators.finmind_get 參數);public wrapper,XV-M3-S4g)。

    抓取**確定失敗**(連線／逾時等例外,或 FinMind 402／429／5xx)時回傳值與原本逐字相同
    (空 df, `"FinMind 抓取失敗:…"`／`"無資料回傳(可能為非交易日區間)"`),但**不進** st.cache_data
    (原凍結 TTL_30MIN;§1.A-3 (a)),且 `FAIL_COOLDOWN_SEC` 秒內同一組參數不重打上游(§1.A-3 (b))。
    確定性結果照舊快取:FinMind 回 200 但空資料、缺類別欄、無 Foreign 類別、成功。簽章、回傳型別不變。`.clear()` 同清兩者。
    NV:FinMind 其他非暫時性錯誤碼(如 422)與「查無資料」不可區分,維持快取。

    Args:
        days: 抓取天數(實際多抓 14 天緩衝日曆 vs 交易日差異)
        token: FinMind API token

    Returns:
        (df[date, foreign_net_yi 億元], error_msg or "")
    """
    _key = (str(days), str(token or ""))   # token 只作進程內快取鍵(不寫 log、不進 payload)
    _hit, _gen = _foreign_flow_fail_cooldown.begin(_key)
    if _hit is not _FC_NO_HIT:
        return _hit
    try:
        _res = _fetch_foreign_flow_series_body(days, token)
    except _CachedFailure as _cf:
        return _foreign_flow_fail_cooldown.fail(_key, _gen, _cf.payload)
    _foreign_flow_fail_cooldown.success(_key)
    return _res


def _clear_fetch_foreign_flow_series() -> None:
    getattr(_fetch_foreign_flow_series_body, "clear", lambda: None)()
    _foreign_flow_fail_cooldown.clear()


@st.cache_data(ttl=TTL_30MIN, show_spinner=False)
def _fetch_foreign_flow_series_body(days: int, token: str) -> tuple[pd.DataFrame, str]:
    """快取本體:確定失敗拋 `_CachedFailure((空 df, 錯誤訊息))`(不入 st.cache_data;wrapper 回該 tuple)。"""
    _failed: list = []        # finmind_get(failed=…):例外／402／429／5xx 的說明(非空＝確定抓取失敗)
    try:
        # XV-M3-S4g:直接走 L1 client(與 `leading_indicators.finmind_get` thin wrapper 同參數 timeout=25／retries=2),
        # 以取得 `failed=`(例外／402／429／5xx 的說明);wrapper 本身不轉傳 `failed`,不改它以免動到其他檔的還原鏈。
        from src.data.core.finmind_client import finmind_get as _fm_client
        end_d = _dt.date.today()
        start_d = end_d - _dt.timedelta(days=days + 14)
        df = _fm_client("TaiwanStockTotalInstitutionalInvestors", data_id="",
                        start_date=start_d.strftime("%Y%m%d"), end_date=end_d.strftime("%Y%m%d"),
                        token=token or "", timeout=25, retries=2, failed=_failed)
    except Exception as e:
        raise _CachedFailure((pd.DataFrame(columns=["date", "foreign_net_yi"]), f"FinMind 抓取失敗:{e}"))

    if df is None or df.empty:
        _payload = (pd.DataFrame(columns=["date", "foreign_net_yi"]), "無資料回傳(可能為非交易日區間)")
        if _failed:
            raise _CachedFailure(_payload)       # 回空但實為確定抓取失敗:同值回傳、不入快取
        return _payload

    # 過濾「外資」類別。批 Z40（客戶 Q-z24＝A' 官方口徑）：外資 ＝ 只取 name == "Foreign_Investor"
    #   （＝外資及陸資，不含外資自營商）；中文退路：含「外資」且**非**外資自營商列
    #   （⚠️ 不能單純排除含「自營」——「外資及陸資(不含外資自營商)」本身就含「自營」）。
    #   修前 `contains("Foreign|外資")` 會把 Foreign_Dealer_Self 一起加進外資。
    name_col = next((c for c in ("name", "institutional_investors") if c in df.columns), None)
    if name_col is None:
        return pd.DataFrame(columns=["date", "foreign_net_yi"]), f"FinMind 缺類別欄(cols={list(df.columns)[:8]})"
    _names = df[name_col].astype(str)
    mask = (_names.map(is_finmind_foreign_investor)
            | (_names.str.contains("外資", na=False, regex=False)
               & ~_names.map(is_foreign_dealer_label)))
    fdf = df.loc[mask].copy()
    if fdf.empty:
        return pd.DataFrame(columns=["date", "foreign_net_yi"]), "FinMind 無 Foreign 類別資料"

    fdf["net"] = pd.to_numeric(fdf["buy"], errors="coerce") - pd.to_numeric(fdf["sell"], errors="coerce")
    out = (fdf.groupby("date", as_index=False)["net"].sum()
              .assign(foreign_net_yi=lambda d: d["net"] / 1e8)
              .loc[:, ["date", "foreign_net_yi"]])
    out["date"] = pd.to_datetime(out["date"])
    _result = out.sort_values("date").reset_index(drop=True)
    # v18.357 PR-Q5c S-PROV-1 phase 19:DataFrame attrs
    try:
        _result.attrs.setdefault('source',
            'FinMind:TaiwanStockTotalInstitutionalInvestors:Foreign_Investor(via leading_indicators.finmind_get)')
        _result.attrs.setdefault('fetched_at', pd.Timestamp.now('UTC').isoformat())
    except Exception:
        pass
    # provenance log
    prov_log('fetch_foreign_flow_series',
             'FinMind:TaiwanStockTotalInstitutionalInvestors:Foreign_Investor',
             f'days={days}:DataFrame:rows={len(_result)}')
    # Phase 2 pandera Priority 2 v18.434:log-mode foreign flow schema
    # (date ascending + foreign_net_yi 億 TWD ∈ ±9999 防單位混淆)
    try:
        from shared.schemas import validate_in_log_mode, ForeignFlowSchema
        validate_in_log_mode(_result, ForeignFlowSchema,
                              label=f'fetch_foreign_flow_series:days={days}')
    except Exception:
        pass
    return _result, ""


fetch_foreign_flow_series.clear = _clear_fetch_foreign_flow_series
