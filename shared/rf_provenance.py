"""shared/rf_provenance.py — 夏普無風險利率（rf）的「適用性」判定（L0 純函式；Q27，客戶 Gate）。

GPT #1199 c7585434902（Q27＝(ii)）：TWD 計價 ETF 的報酬**不能**僅因 USD FEDFUNDS 即時取得就認定 rf 適用；
無合格「同幣別、期間、年化口徑」證據 → 健檢 B **未評估**（不當 0／安全／中性；不據以觸發汰弱、換股、加碼或正式行動）。
A／C／D 與其他獨立有效風險訊號照常。不同幣別利率不直接替代；rf=0 是另一種定義，不採。

本檔只做一件事：把「這個 rf 是否可用來評這個標的的夏普」變成**可測的 fail-closed 判定**。
⛔ 不抓資料、不選來源、不發明正式 schema（`RfProvenance` 是內部判定用的最小欄位集，非對外契約）；
⛔ 零 I/O、零時鐘（參考日由呼叫端傳入）、零 `src.*`。

判定原則（任一缺證 → 不適用，理由碼如下）：
  - `no_provenance`：沒有 rf provenance（注入失敗／例外退 0；＝「非即時」，沿用 Q25 `MISS_RF_NOT_LIVE`）；
  - `currency_unknown`：標的計價幣別無法確認（`asset_currency` 為 None）；
  - `currency_mismatch`：rf 幣別 ≠ 標的幣別（例：USD FEDFUNDS 評 TWD ETF）；
  - `as_of_missing`：rf 觀測／可得日缺；
  - `stale`：rf 觀測日距參考日超過該頻率的容許天數（`RF_MAX_AGE_DAYS`）；
  - `frequency_unknown`：頻率缺或不在已知集合；
  - `annualization_mismatch`：年化口徑 ≠ `sharpe_weekly` 實際使用的口徑（`rf_pct/100/52`，名目年化 %）——
    ⛔ 不得混用有效利率與名目利率、交易日與日曆日（GPT Q27）。

⚠️ `RF_MAX_AGE_DAYS` 為**候選值，待 P1／G1 核**（Q27：P1/B1 核合法免費 TWD 無風險利率候選、投資期間與日／週年化口徑；
G1 核權利與 PIT；按原新來源 Gate）。本檔不選任何來源：現況沒有任何合格的 TWD rf 來源，故 production 對所有 TWD 標的
都會回 `currency_mismatch`（＝B 未評）——這是 Q27 的預期結果，不是 bug。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

#: `sharpe_weekly` 使用的 rf 口徑（`dividend_station.sharpe_weekly`：週 rf ＝ rf_pct / 100 / 52，名目年化 %）。
SHARPE_WEEKLY_RF_ANNUALIZATION = "annual_pct_nominal_div52"

#: 已知觀測頻率 → 容許的最大落後天數（候選，待 P1／G1 核）。
RF_MAX_AGE_DAYS: dict[str, int] = {"daily": 7, "weekly": 21, "monthly": 62}

# 理由碼（None＝適用）
R_NO_PROVENANCE = "no_provenance"
R_CURRENCY_UNKNOWN = "currency_unknown"
R_CURRENCY_MISMATCH = "currency_mismatch"
R_AS_OF_MISSING = "as_of_missing"
R_STALE = "stale"
R_FREQUENCY_UNKNOWN = "frequency_unknown"
R_ANNUALIZATION_MISMATCH = "annualization_mismatch"
ALL_REASONS = (R_NO_PROVENANCE, R_CURRENCY_UNKNOWN, R_CURRENCY_MISMATCH, R_AS_OF_MISSING, R_STALE,
               R_FREQUENCY_UNKNOWN, R_ANNUALIZATION_MISMATCH)


@dataclass(frozen=True)
class RfProvenance:
    """一筆無風險利率的出處（判定用最小欄位集；非正式 schema）。"""
    source: str
    currency: str | None
    as_of: date | None
    frequency: str | None
    annualization: str | None


def rf_unproven_reason(prov: "RfProvenance | None", *, asset_currency: str | None,
                       ref_date: date | None) -> str | None:
    """這個 rf 對該標的的夏普是否「已證適用」。適用 → None；否則回理由碼（fail-closed，缺證一律不適用）。

    `asset_currency`：標的計價幣別（大寫，例 "TWD"）；無法確認 → None（→ `currency_unknown`）。
    `ref_date`：參考日（通常是價格資料日；⛔ 不取時鐘）；None 時無法判新鮮度 → 視為 `stale`（缺證 fail-closed）。
    判定順序固定（先回的理由優先，供測試與揭露穩定）：no_provenance → currency_unknown → currency_mismatch →
    as_of_missing → frequency_unknown → annualization_mismatch → stale。
    """
    if prov is None or type(prov) is not RfProvenance:
        return R_NO_PROVENANCE
    if not isinstance(asset_currency, str) or not asset_currency.strip():
        return R_CURRENCY_UNKNOWN
    if not isinstance(prov.currency, str) or prov.currency.strip().upper() != asset_currency.strip().upper():
        return R_CURRENCY_MISMATCH
    if type(prov.as_of) is not date:
        return R_AS_OF_MISSING
    if prov.frequency not in RF_MAX_AGE_DAYS:
        return R_FREQUENCY_UNKNOWN
    if prov.annualization != SHARPE_WEEKLY_RF_ANNUALIZATION:
        return R_ANNUALIZATION_MISMATCH
    if type(ref_date) is not date:
        return R_STALE
    _age = (ref_date - prov.as_of).days
    if _age < 0 or _age > RF_MAX_AGE_DAYS[prov.frequency]:      # 觀測日在參考日之後＝前視，同樣不適用
        return R_STALE
    return None
