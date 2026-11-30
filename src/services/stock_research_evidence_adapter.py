"""src/services/stock_research_evidence_adapter.py — `StockResearchFacts` → `StockResearchEvidence`（L3 純函式；R23.70～R23.73）。

零 I/O、零時鐘、零 streamlit、零 Provider／網路／檔案／session；不改 facts；同入同出。
唯一消費者是測試（本切片**不接** `LocalLookupResponse`／UI／Digest／session；無 production caller）。

簽名（鎖定，R23.72）::

    build_stock_research_evidence(facts, *, symbol, source_label, staleness_days, fetched_at, source_user_declared)

- **沒有 `basis_verified` 參數，不存在任何把 False 升格 True 的途徑**：口徑旗標只取 `facts.price_basis_verified` 的實值
  （缺欄位／非 bool → fail closed，**不預設 True**）。facts 的預設是 True（為向後相容），所以「`price_basis_verified=True` 且
  `source_user_declared=True`」（使用者聲明的口徑被 facts 預設值誤標為已驗證）由 L0 契約 fail closed。
- `staleness_days` 由呼叫端用既有 `shared.staleness.staleness_days` 導出（已扣週末與假日）；None→undeterminable；已知天數與既有
  `STALE_DAYS_DAILY` 比較，**不另設門檻**。undeterminable 時不產生任何有值項：原本會有值的項改為 `not_evaluated`。
- 缺值原因只用**結構性證據**：`facts.bar_count` 小於該指標的最少根數（facts 模組的具名常數）→ `insufficient_bars`；其餘一律 `unknown`
  （**不從限制句／格式字串反解原因**，也不猜 no_variation／unrepresentable）。
- 限制句＝`facts.limitations` ＋ 固定 session-only 字樣（`LIMITATION_SESSION_ONLY`）；其餘文案不新增。

- **來源與口徑互相一致（MF-1／R23.78）**：adapter 同時取 `facts.price_basis` 與 `facts.price_basis_verified` 實值，與 `(source_label, source_user_declared)`
  核對；**不得由 adapter 參數升格**。核准組合只有三個：本機匯入（declared=True、facts `unadjusted_declared`）、FinMind 離線候選與 TWSE 11549 上市單日（皆 declared=False、facts `unverified`）。
  facts 為 `unverified` 但 declared=True 必拒；facts 為 `unadjusted_declared` 但 declared=False 必拒（QA MF-1 的矛盾組合，現由「來源與口徑一致」處理，而非整個關閉）；
  任何 verified=True 的組合一律拒絕（無證據欄位；facts 預設 True 的漏傳風險）。不符＝固定 ValueError。TWSE 來源的 `fetched_at` 由呼叫端傳入（aware 或 None＝未知；不以 as_of／today 推定）。
- **session-only 限制句去重**：facts 的 `unverified` 路徑已含 `LIMITATION_EVIDENCE_NOT_PERSISTED`（與本層 `LIMITATION_SESSION_ONLY` 逐字相同）；
  adapter 只在 facts.limitations 尚未含該句時才附加，確保只出現一次。
- **負 `staleness_days`（R23.78）**：`shared/staleness` 明載資料比預期新時可為負；A 的 `_assemble` 把負值視為 fresh。證據層**不強制 0、不當 fresh**：
  來源原值的負值映成 `freshness=undeterminable`、`staleness_days=None`（日期晚於 today 不得 fresh；有值項一律 NOT_EVALUATED）。
  **不改舊本機／全站門檻**。非 int／bool 仍拒絕。

- **來源綁定入口（R23.84）**：`build_stock_research_evidence_from_assembly(assembly, *, source_label, source_user_declared)` 吃 A 的來源橋接模組產生的
  「單次組裝物」（同一次 `build_stock_research_facts` 的原始 facts＋來源／代號／資料日／取得時間／天數成對；**結構性檢查，不 import A 的模組**——A 的
  「無 production 引用」守衛禁止，且 L3 不需要）。`source_label` 必須與組裝物所載 `source` **逐字一致**（不容許大小寫／空白差異）；TWSE facts 貼 FinMind 標籤、
  FinMind facts 貼 TWSE 標籤、本機互換一律固定拒絕（短碼 `source_label_mismatch`，不回顯）。**不由組裝物的平坦欄位重建 facts**；新鮮度只用 `staleness_days`
  （組裝物自己的 freshness 字串對負值非權威，不讀）。既有 `build_stock_research_evidence(facts, …)` 保留為底層入口（不綁定 facts 來源，整合請用本入口）。
  ⚠️ 限制：組裝物若被手工偽造（`source` 與 facts 實際來源不符），本層無從得知；來源只能信任 A 的組裝函式（該 dataclass 建構子只防呆）。
- 數值欄位只收 int／float／numpy 數值（`numbers.Real` 且非 bool）；bytes／bytearray／str 等一律拒絕（`float(b"1")` 不得通過）。
- 等級與 overheated 在 facts 永遠成對：單邊有值（或單邊為 None）＝不完整→固定拒絕，不推定另一值。
- `facts.ma` 的視窗集合必須恰為 `MA_WINDOWS`（視窗與值一一對應）。

錯誤一律固定訊息、不回顯輸入（TypeError／ValueError）；對手工壞 facts／極端值（超大整數、`as_of` 非日期、`ma=None`、`limitations=None`…）
只丟 TypeError／ValueError。**只有「讀 facts 欄位」那一段**把 AttributeError／KeyError／OverflowError 轉成固定 TypeError；
L0 建構段不包寬泛 except（L0 內部的程式錯誤原樣浮現，不改寫成輸入錯誤）；不吞 KeyboardInterrupt 等 BaseException。
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime
from numbers import Real

from shared.staleness import STALE_DAYS_DAILY
from shared.ui2_contract.stock_research_evidence import (
    FRESHNESS_FRESH, FRESHNESS_STALE, FRESHNESS_UNDETERMINABLE, LIMITATION_SESSION_ONLY, MSG_SOURCE_BASIS_NOT_APPROVED,
    REASON_INSUFFICIENT_BARS, REASON_NOT_EVALUATED, REASON_UNKNOWN, ITEM_KEYS, EvidenceItem, StockResearchEvidence,
    source_basis_combination_allowed,
)
from shared.ui2_contract.models import FieldState
from src.compute.strategy.stock_research_facts import (
    MA_WINDOWS, MIN_BARS_OVEREXT, MIN_BARS_RSI, MIN_BARS_VOLUME_RATIO, SR_MIN_BARS, StockResearchFacts,
)

__all__ = ["build_stock_research_evidence", "build_stock_research_evidence_from_assembly",
           "MSG_SOURCE_LABEL_MISMATCH", "MSG_ASSEMBLY_SHAPE", "MSG_ASSEMBLY_INCONSISTENT"]

#: 固定短碼（不回顯輸入）。
MSG_SOURCE_LABEL_MISMATCH = "source_label_mismatch"
MSG_ASSEMBLY_SHAPE = "assembly_shape_invalid"
MSG_ASSEMBLY_INCONSISTENT = "assembly_inconsistent"

#: 各指標的最少根數（facts 模組的具名常數）；`bar_count` 小於它＝根數不足（結構性證據）。
_MIN_BARS: dict[str, int] = {
    **{f"ma_{w}": w for w in MA_WINDOWS},
    "rsi14": MIN_BARS_RSI, "volume_ratio5": MIN_BARS_VOLUME_RATIO, "bias20_pct": MIN_BARS_OVEREXT,
    "support_20d": SR_MIN_BARS, "resistance_20d": SR_MIN_BARS,
    "overextension_level": MIN_BARS_OVEREXT, "overheated": MIN_BARS_OVEREXT,
}


def _to_float(raw: object) -> float:
    """數值正規化為 Python float。白名單：`numbers.Real` 且非 bool（int／float／numpy 數值）；bytes／str／其他型別一律固定 TypeError。"""
    if isinstance(raw, bool) or not isinstance(raw, Real):
        raise TypeError("facts 數值必須是 int／float／numpy 數值")
    try:
        return float(raw)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("facts 數值無法轉為 float") from None


def _raw_values(facts: StockResearchFacts) -> dict[str, object]:
    ma = facts.ma
    if not isinstance(ma, Mapping):
        raise TypeError("facts.ma 必須是 Mapping")
    if set(ma.keys()) != set(MA_WINDOWS):
        raise ValueError("facts.ma 的視窗集合不符")
    out: dict[str, object] = {"close": facts.close}
    for w in MA_WINDOWS:
        out[f"ma_{w}"] = ma.get(w)
    out.update({
        "rsi14": facts.rsi14, "volume_ratio5": facts.volume_ratio5, "bias20_pct": facts.bias20_pct,
        "support_20d": facts.support_20d, "resistance_20d": facts.resistance_20d,
        "overextension_level": facts.overextension_level, "overheated": facts.overheated})
    return out


def _to_item(key: str, raw: object, bar_count: int, value_status: FieldState | None) -> EvidenceItem:
    """`raw` 非 None：有值態（`value_status`）；undeterminable 時 `value_status=None`→not_evaluated。`raw` 為 None：missing＋結構性原因。"""
    if raw is None:
        need = _MIN_BARS.get(key)
        reason = REASON_INSUFFICIENT_BARS if (need is not None and bar_count < need) else REASON_UNKNOWN
        return EvidenceItem(key, None, FieldState.MISSING, reason)
    if value_status is None:
        return EvidenceItem(key, None, FieldState.NOT_EVALUATED, REASON_NOT_EVALUATED)
    value = raw if isinstance(raw, (bool, str)) else _to_float(raw)   # bool／等級字串原樣（L0 驗型別）；數值轉 Python float
    return EvidenceItem(key, value, value_status, None)


def _with_session_only(limitations: tuple) -> tuple:
    """附加 session-only 句；facts 的 unverified 路徑已含同一句（逐字相同）時不重複。"""
    return limitations if LIMITATION_SESSION_ONLY in limitations else limitations + (LIMITATION_SESSION_ONLY,)


def _read_facts(facts: StockResearchFacts) -> dict[str, object]:
    """讀取並驗證 facts 欄位（**唯一**包寬泛例外轉換的區段；不含任何 L0 建構）。"""
    try:
        if type(facts.bar_count) is not int:
            raise TypeError("facts.bar_count 必須是 int")
        if not isinstance(facts.as_of, date) or not isinstance(facts.first_date, date):
            raise TypeError("facts.as_of／first_date 必須是 date")
        if not isinstance(facts.limitations, (tuple, list)):
            raise TypeError("facts.limitations 必須是 tuple 或 list")
        if (facts.overextension_level is None) is not (facts.overheated is None):
            raise ValueError("facts 的 overextension_level 與 overheated 必須成對（單邊有值＝不完整）")
        return {
            "raw": _raw_values(facts), "bar_count": facts.bar_count, "as_of": facts.as_of.isoformat(),
            "first_date": facts.first_date.isoformat(), "price_basis": facts.price_basis,
            "support_resistance_bars": facts.support_resistance_bars, "limitations": tuple(facts.limitations)}
    except (AttributeError, KeyError, OverflowError):
        raise TypeError("facts 內容不合法") from None


def build_stock_research_evidence(facts: StockResearchFacts, *, symbol: str, source_label: str,
                                  staleness_days: int | None, fetched_at: datetime | None,
                                  source_user_declared: bool) -> StockResearchEvidence:
    """由 facts 與呼叫端已知的 provenance 組出研究證據。見模組 docstring。"""
    if not isinstance(facts, StockResearchFacts):
        raise TypeError("facts 必須是 StockResearchFacts")
    if type(source_user_declared) is not bool:
        raise TypeError("source_user_declared 必須是 bool")
    if not isinstance(source_label, str):
        raise TypeError("source_label 必須是 str")
    if staleness_days is not None and (not isinstance(staleness_days, int) or isinstance(staleness_days, bool)):
        raise TypeError("staleness_days 必須是 int 或 None")
    verified = getattr(facts, "price_basis_verified", None)          # 缺欄位→None→下一行 fail closed（絕不預設 True）
    if type(verified) is not bool:
        raise TypeError("facts.price_basis_verified 必須是 bool（缺旗標不得預設為已驗證）")
    if staleness_days is None or staleness_days < 0:                 # 負值＝來源原值（資料比預期新）：不當 fresh、不強制 0
        freshness, value_status, days_out = FRESHNESS_UNDETERMINABLE, None, None
    elif staleness_days <= STALE_DAYS_DAILY:
        freshness, value_status, days_out = FRESHNESS_FRESH, FieldState.OK, staleness_days
    else:
        freshness, value_status, days_out = FRESHNESS_STALE, FieldState.STALE, staleness_days
    r = _read_facts(facts)
    if not source_basis_combination_allowed(source_label, source_user_declared, verified, r["price_basis"]):
        raise ValueError(MSG_SOURCE_BASIS_NOT_APPROVED)               # 來源與口徑互相一致＋核准組合（R23.78）
    raw = r["raw"]
    items = tuple(_to_item(k, raw[k], r["bar_count"], value_status) for k in ITEM_KEYS)
    # L0 建構段：不包寬泛 except；L0 內部的程式錯誤原樣浮現。
    return StockResearchEvidence(
        symbol=symbol, as_of=r["as_of"], bar_count=r["bar_count"], first_date=r["first_date"],
        source_label=source_label, fetched_at=fetched_at, price_basis=r["price_basis"], price_basis_verified=verified,
        source_user_declared=source_user_declared, freshness=freshness, staleness_days=days_out, items=items,
        support_resistance_bars=r["support_resistance_bars"], limitations=_with_session_only(r["limitations"]))


def build_stock_research_evidence_from_assembly(assembly: object, *, source_label: str,
                                                source_user_declared: bool) -> StockResearchEvidence:
    """來源綁定入口：`source_label` 必須與組裝物所載 `source` 逐字一致，其餘委派給底層入口（見模組 docstring）。"""
    try:
        facts, symbol, source = assembly.facts, assembly.symbol, assembly.source
        as_of, fetched_at, days = assembly.as_of, assembly.fetched_at, assembly.staleness_days
    except AttributeError:
        raise TypeError(MSG_ASSEMBLY_SHAPE) from None
    if (not isinstance(facts, StockResearchFacts) or not isinstance(symbol, str) or not isinstance(source, str)
            or not isinstance(as_of, date) or isinstance(as_of, datetime)):
        raise TypeError(MSG_ASSEMBLY_SHAPE)
    if not isinstance(source_label, str):
        raise TypeError("source_label 必須是 str")
    if source_label != source:                                       # 精確比對：不容許大小寫／空白差異、不做任何正規化
        raise ValueError(MSG_SOURCE_LABEL_MISMATCH)
    if facts.as_of != as_of:
        raise ValueError(MSG_ASSEMBLY_INCONSISTENT)
    return build_stock_research_evidence(facts, symbol=symbol, source_label=source_label, staleness_days=days,
                                         fetched_at=fetched_at, source_user_declared=source_user_declared)
