"""src/services/dividend_tax_service.py — 配息稅後試算編排(L3 service)。

編排:L1 取配息(fetch_etf_dividends)+ L2 幣別判定(portfolio_fx.holding_currency)+
L2 稅務純函式(dividend_tax)→ UI-ready 稅後 view。§8.2 L3:合法組合 L1 fetcher + L2 純函式。

職責:給 ETF 組合持股(代號 + 股數),逐檔取近 1 年**逐筆**配息(每股 × 股數)→
二代健保逐筆 + 綜所稅年度(合併/分開取較省)→ 稅前/稅後 + 每檔明細 + 海外標記。

§1 / §4.6:
- **海外/美元 ETF**(海外所得+最低稅負制,不適用國內二代健保與綜所稅二擇一)→ 排除稅務計算、
  僅標記,不混算。
- 抓不到配息 → 該檔 0,不捏造。
- marginal_rate=None → 只算二代健保、不算綜所稅(綜所稅需使用者選邊際率)。
"""
from __future__ import annotations

import datetime as _dt

import pandas as pd

from shared import station_specs as SS
from src.data.etf import DIVIDENDS_FETCH_FAILED_ATTR, fetch_etf_dividends
from src.compute.etf.portfolio_fx import CURRENCY_USD, holding_currency
from src.compute.etf.dividend_tax import after_tax_dividend, nhi_premium
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

_LOOKBACK_DAYS = 365

#: 批 Z53（客戶 2026-10-13 裁示 B）：近一年配息值是 NaN／±inf／轉不成數字 → 這一檔的配息
#: **不計算、不下結論**（⛔ 不把壞值當 0／當沒付、⛔ 不只丟掉壞的那幾筆算其餘的）。
#: 句子一律走 L0 `SS.invalid_data_text()`；項目名「配息」同新 UI 找標的頁配息卡既有用法。
INVALID_DIVIDEND_TEXT: str = SS.invalid_data_text("配息")


def _recent_payments_twd(ticker, shares: int) -> list[float]:
    """近 `_LOOKBACK_DAYS` 天逐筆股利金額(TWD;每筆 = 該次每股配息 × 股數)。

    僅台幣 ETF 呼叫(海外已於上層排除)。抓不到/無配息 → []。tz-aware index 先去時區
    (對齊 etf_tab_portfolio 既有處理),避免與 naive cutoff 比較報錯。
    """
    return _recent_payments_and_failure(ticker, shares)[0]


def _recent_payments_and_failure(ticker, shares: int) -> tuple[list[float], str]:
    """同 `_recent_payments_twd()`，另回 L1 的抓取失敗旗標（`""` = 沒有失敗）。

    ⚠️ 失敗時金額照舊是 `[]`（既有輸出不變）；分辨「抓不到」與「沒配息」
    只靠 L1 `fetch_etf_dividends` 在空 Series 上掛的 `attrs` 旗標。
    L1 沒拋例外、只回空序列時旗標為空 —— 那一種本層仍分不出來（§1 不猜）。
    """
    _div_s = fetch_etf_dividends(ticker)
    if _div_s is None or len(_div_s) == 0:
        _attrs = getattr(_div_s, "attrs", None) or {}
        return [], str(_attrs.get(DIVIDENDS_FETCH_FAILED_ATTR) or "")
    try:
        _idx = _div_s.index
        if getattr(_idx, "tz", None) is not None:
            _div_s = _div_s.copy()
            _div_s.index = _idx.tz_localize(None)
    except Exception as _e:                       # tz 去除失敗 → 不硬比,回空(§1 不猜)
        print(f"[dividend_tax/{ticker}] tz strip 失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}")
        return [], ""
    _cutoff = pd.Timestamp(_dt.date.today() - _dt.timedelta(days=_LOOKBACK_DAYS))
    _recent = _div_s[_div_s.index >= _cutoff]
    # 批 Z53：近一年任一筆是異常值 → 整檔不算（金額 `[]`），失敗說明＝客戶句
    # （呼叫端 `get_dividend_tax_view` 依這一句另列 `invalid`，⛔ 不併進「抓取失敗」）。
    if any(SS.is_invalid_number(_v) for _v in _recent.values):
        print(f"[dividend_tax/{ticker}] 近一年配息含異常值 → 不計算：{INVALID_DIVIDEND_TEXT}")
        return [], INVALID_DIVIDEND_TEXT
    return ([float(_v) * shares for _v in _recent.values if float(_v or 0.0) > 0],
            "")


def get_dividend_tax_view(holdings, *, marginal_rate=None) -> dict:
    """ETF 組合持股 → 配息稅後試算 view。

    Args:
        holdings: [{'ticker': str, 'shares': int}](通常來自 ETF 組合 rows)。
        marginal_rate: 綜所稅邊際稅率(0.05/.../0.40);None → 只算二代健保。

    Returns dict:
        summary   after_tax_dividend 結果(gross/nhi_premium/income_tax/tax_method/net_after_all…)
        per_etf   [{代號, 幣別, 近1年稅前配息, 二代健保, 配息筆數}](僅台幣 ETF)
        overseas  [代號](美元/海外 ETF,已排除稅務計算,僅標記)
        n_tw      納入計算的台幣 ETF 檔數
        fetch_failed  {代號: 失敗訊息} —— L1 配息**抓取失敗**的台幣 ETF（它們照舊
                  出現在 per_etf、金額 0；本鍵是**附加**的，既有讀 per_etf/summary 的
                  caller 不受影響）。空 dict = 沒有抓取失敗。
        invalid   批 Z53，**只有異常時才有這一鍵**：{代號: 客戶句} —— 近一年配息含 NaN／±inf／
                  轉不成數字的台幣 ETF（同 fetch_failed：照舊出現在 per_etf、金額 0，
                  **不是**「沒配息」）。正常時回傳 dict 逐鍵同修前。
    """
    _tw_payments_all: list[float] = []
    _per_etf: list[dict] = []
    _overseas: list[str] = []
    _failed: dict[str, str] = {}
    _invalid: dict[str, str] = {}

    for _h in holdings or []:
        _tk = str((_h or {}).get("ticker") or "").strip()
        try:
            _sh = int(round(float((_h or {}).get("shares") or 0)))
        except (TypeError, ValueError):
            _sh = 0
        if not _tk or _sh <= 0:
            continue
        if holding_currency(_tk) == CURRENCY_USD:      # §4.6 海外不適用國內稅制 → 排除標記
            _overseas.append(_tk)
            continue
        _pays, _fail = _recent_payments_and_failure(_tk, _sh)
        if _fail == INVALID_DIVIDEND_TEXT:      # 批 Z53：資料異常 ≠ 抓取失敗，分開列
            _invalid[_tk] = _fail
        elif _fail:
            _failed[_tk] = _fail
        _tw_payments_all.extend(_pays)
        _per_etf.append({
            "代號": _tk,
            "幣別": "TWD",
            "近1年稅前配息": round(sum(_pays)),
            "二代健保": sum(nhi_premium(_p) for _p in _pays),
            "配息筆數": len(_pays),
        })

    _summary = after_tax_dividend(_tw_payments_all, marginal_rate=marginal_rate)
    _view = {
        "summary": _summary,
        "per_etf": _per_etf,
        "overseas": _overseas,
        "n_tw": len(_per_etf),
        "fetch_failed": _failed,
    }
    if _invalid:                                # 批 Z53：只有異常時才有這一鍵
        _view["invalid"] = _invalid
    return _view
