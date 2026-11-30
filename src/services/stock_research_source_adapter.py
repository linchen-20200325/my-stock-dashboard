"""src/services/stock_research_source_adapter.py — 個股「離線研究來源包」組裝（L3；R23.73；**暫定介面，待 B／P 鎖定後可能改名**）。

把**已提供的** `StockLatestOhlcv`（L1 結果）→ `to_bars_frame` → L2 `build_stock_research_facts` → 不可變的
`StockResearchSourcePack`（frozen）。⛔ 本檔**只組裝**：不取數、不讀檔、不讀環境變數、不連網、不取時鐘、不 log、不快取、
無全域可變狀態；新鮮度的「今天」一律由呼叫端**顯式傳入** `today`。

層級（CLAUDE.md §8.2）：L3。可 import L0（`shared.staleness`）、L1 的**結果型別與純轉換**（`src.data.stock.stock_latest_ohlcv` 的
`StockLatestOhlcv`／狀態常數／`to_bars_frame`）、L2（`build_stock_research_facts`）。
⚠️ 傳遞性事實：`stock_latest_ohlcv` 自己 import `src.data.core.finmind_client`（→ `requests`）；本檔**不直接** import
`finmind_client`／`finmind_get`／`fetch_stock_latest_ohlcv`，也不呼叫任何取數函式。
⛔ 不 import B 即將建立的 `shared/ui2_contract/stock_research_evidence.py`、`src/services/stock_research_evidence_adapter.py`，
也不 import `stock_local_lookup_service`。

═══ 規則 ═══
1. **只有 `state == OK` 才組 facts**。NO_DATA／FETCH_FAILED／INVALID_SYMBOL／INVALID_DATA（含未知狀態字串）一律**不假成功**：
   state 與原因碼（`error_code`／`reasons`）原樣保留，facts 欄位全 None／空、`bar_count=0`、`freshness=UNKNOWN`，不補 0。
2. **`basis_verified`：keyword-only、預設 False，且以關鍵字明傳給 facts**（簽名上沒有預設 True；非 bool → TypeError）。
   ⚠️ **目前沒有任何價格口徑證據**（FinMind 欄位單位與還原口徑未驗；不得單憑來源名稱判已驗），故所有 caller 現應傳 False；
   True 僅限日後有**具名**口徑證據時。非 OK 狀態下無 facts，`price_basis_verified` 一律 False（沒有任何東西被驗證）。
3. **freshness 三態**（`FRESHNESS_FRESH`／`FRESHNESS_STALE`／`FRESHNESS_UNKNOWN`）：以顯式 `today` 與 `shared.staleness.staleness_days`
   ＋`STALE_DAYS_DAILY`（> 門檻＝STALE）。**UNKNOWN＝無法判定，不可當 FRESH**：`as_of` 缺（非 OK）、`as_of` 晚於 `today`
   （時鐘不一致）、`staleness_days` 回 None，皆為 UNKNOWN。非 OK 狀態恆為 UNKNOWN。
4. 原金融計算不變：一律呼叫既有 `build_stock_research_facts`，本檔不新增公式／門檻／評級。缺值（None）保持 None、真 0 保持 0.0。
5. 型別錯誤輸入 fail loud（TypeError／ValueError，**固定訊息**，不含 token、路徑、原始列內容）：`result` 非 `StockLatestOhlcv`、
   `today` 非 `date`（含 `datetime`）、`basis_verified` 非 bool、OK 但 rows／as_of 不一致、facts 建構失敗。
6. **新鮮度細節（與 `shared.staleness`／L3 一致，不改行為）**：`staleness_days` 為負值（`as_of` 比「預期最新交易日」還新，
   例如週末當天有資料）時**仍為 fresh**。`today` 應為**台北日**，由呼叫端負責（本檔不取時鐘、不做時區換算）。
7. 輸出不含：rows／latest 的原始列、`authenticated`（token 相關布林）、`n_rows`。`symbol`／`source`／`error_code`／`reasons`
   是 L1 已驗證的固定字串／短碼，**原樣**帶出。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime

from shared.staleness import STALE_DAYS_DAILY, staleness_days
from src.compute.strategy.stock_research_facts import (
    PRICE_BASIS_UNADJUSTED,
    PRICE_BASIS_UNADJUSTED_DECLARED,
    StockResearchFactsInputError,
    build_stock_research_facts,
)
from src.data.stock.stock_latest_ohlcv import STATE_OK, StockLatestOhlcv, to_bars_frame

# ── 具名常數 ────────────────────────────────────────────────────────────
FRESHNESS_FRESH = "fresh"
FRESHNESS_STALE = "stale"
FRESHNESS_UNKNOWN = "unknown"
FRESHNESS_STATES = (FRESHNESS_FRESH, FRESHNESS_STALE, FRESHNESS_UNKNOWN)

#: 固定錯誤訊息（不含任何輸入內容）。
MSG_RESULT_TYPE = "result must be a StockLatestOhlcv"
MSG_TODAY_TYPE = "today must be a datetime.date (not datetime)"
MSG_BASIS_TYPE = "basis_verified must be a bool"
MSG_OK_INCONSISTENT = "OK result has no usable bars (rows/as_of inconsistent)"
MSG_FACTS_FAILED = "research facts could not be built from the provided bars"
MSG_RESULT_FIELD_TYPE = "result has a field with an invalid type"
MSG_PACK_TYPE = "StockResearchSourcePack field has an invalid type"
MSG_PACK_VALUE = "StockResearchSourcePack invariant violated"
#: facts 的價格口徑取值集合（以 `stock_research_facts` 實際常數為準）。
_BASIS_VALUES = (PRICE_BASIS_UNADJUSTED, PRICE_BASIS_UNADJUSTED_DECLARED)


def _num_ok(x: object) -> bool:
    """有限實數（非 bool）。"""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    try:
        return math.isfinite(x)
    except OverflowError:
        return False


def _int_ok(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _aware_or_none(x: object) -> bool:
    return x is None or (isinstance(x, datetime) and x.tzinfo is not None and x.utcoffset() is not None)


def _str_seq_ok(x: object) -> bool:
    return isinstance(x, (tuple, list)) and all(isinstance(i, str) for i in x)


@dataclass(frozen=True)
class StockResearchSourcePack:
    """【暫定介面，待 B／P 鎖定後可能改名】不可變的離線研究來源包。欄位語意見模組 docstring。

    非 OK 狀態：facts 欄位必為 None／空（`__post_init__` 強制），避免「不假成功」被繞過。"""
    state: str
    symbol: str | None
    as_of: date | None
    fetched_at: datetime | None
    source: str
    freshness: str
    staleness_days: int | None
    price_basis: str | None
    price_basis_verified: bool
    bar_count: int
    first_date: date | None
    close: float | None
    ma: tuple[tuple[int, float | None], ...]
    rsi14: float | None
    volume_ratio5: float | None
    bias20_pct: float | None
    overextension_level: str | None
    overheated: bool | None
    support_20d: float | None
    resistance_20d: float | None
    support_resistance_bars: int | None
    limitations: tuple[str, ...]
    error_code: str | None
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        # ── 型別（固定訊息；不含輸入內容）──
        if not isinstance(self.state, str) or not isinstance(self.source, str):
            raise TypeError(MSG_PACK_TYPE)
        if self.symbol is not None and not isinstance(self.symbol, str):
            raise TypeError(MSG_PACK_TYPE)
        if not _aware_or_none(self.fetched_at):
            raise TypeError(MSG_PACK_TYPE)
        if type(self.price_basis_verified) is not bool:
            raise TypeError(MSG_PACK_TYPE)
        if self.error_code is not None and not isinstance(self.error_code, str):
            raise TypeError(MSG_PACK_TYPE)
        if not (isinstance(self.ma, tuple) and isinstance(self.limitations, tuple) and isinstance(self.reasons, tuple)):
            raise TypeError(MSG_PACK_TYPE)
        if not (all(isinstance(x, str) for x in self.limitations) and all(isinstance(x, str) for x in self.reasons)):
            raise TypeError(MSG_PACK_TYPE)
        if not _int_ok(self.bar_count) or (self.staleness_days is not None and not _int_ok(self.staleness_days)):
            raise TypeError(MSG_PACK_TYPE)
        if self.freshness not in FRESHNESS_STATES:
            raise ValueError(MSG_PACK_VALUE)
        if self.state != STATE_OK:
            empty = (self.price_basis, self.first_date, self.close, self.rsi14, self.volume_ratio5, self.bias20_pct,
                     self.overextension_level, self.overheated, self.support_20d, self.resistance_20d,
                     self.support_resistance_bars, self.staleness_days)
            if (any(v is not None for v in empty) or self.ma or self.limitations or self.bar_count != 0
                    or self.price_basis_verified or self.freshness != FRESHNESS_UNKNOWN):
                raise ValueError(MSG_PACK_VALUE)                        # 非 OK 不得帶 facts（不假成功）
            return
        # ── OK 狀態的不變量 ──
        if (not isinstance(self.as_of, date) or isinstance(self.as_of, datetime)
                or not isinstance(self.first_date, date) or isinstance(self.first_date, datetime)):
            raise TypeError(MSG_PACK_TYPE)
        if not isinstance(self.symbol, str) or not self.symbol:
            raise TypeError(MSG_PACK_TYPE)
        if self.first_date > self.as_of or self.bar_count < 1:
            raise ValueError(MSG_PACK_VALUE)
        if self.price_basis not in _BASIS_VALUES or self.price_basis_verified != (self.price_basis == PRICE_BASIS_UNADJUSTED):
            raise ValueError(MSG_PACK_VALUE)                            # 口徑與「已驗證」旗標必須一致
        if self.error_code is not None or self.reasons:
            raise ValueError(MSG_PACK_VALUE)
        # freshness 與 staleness_days 一致（unknown↔None；fresh／stale 與門檻一致）
        if self.freshness == FRESHNESS_UNKNOWN:
            if self.staleness_days is not None:
                raise ValueError(MSG_PACK_VALUE)
        else:
            if self.staleness_days is None:
                raise ValueError(MSG_PACK_VALUE)
            if (self.freshness == FRESHNESS_STALE) != (self.staleness_days > STALE_DAYS_DAILY):
                raise ValueError(MSG_PACK_VALUE)
        # 數值欄位：None 或有限實數（真 0 合法）；close 另須為正
        if self.close is not None and (not _num_ok(self.close) or self.close <= 0):
            raise ValueError(MSG_PACK_VALUE)
        for v in (self.rsi14, self.volume_ratio5, self.bias20_pct, self.support_20d, self.resistance_20d):
            if v is not None and not _num_ok(v):
                raise ValueError(MSG_PACK_VALUE)
        if self.support_resistance_bars is not None and (not _int_ok(self.support_resistance_bars)
                                                         or self.support_resistance_bars < 1):
            raise ValueError(MSG_PACK_VALUE)
        if self.overheated is not None and type(self.overheated) is not bool:
            raise TypeError(MSG_PACK_TYPE)
        if self.overextension_level is not None and not isinstance(self.overextension_level, str):
            raise TypeError(MSG_PACK_TYPE)
        # ma：((視窗, 值|None), ...)，視窗為嚴格遞增的 int
        prev = 0
        for pair in self.ma:
            if not (isinstance(pair, tuple) and len(pair) == 2 and _int_ok(pair[0])):
                raise TypeError(MSG_PACK_TYPE)
            win, val = pair
            if win <= prev or (val is not None and not _num_ok(val)):
                raise ValueError(MSG_PACK_VALUE)
            prev = win

    @property
    def ma20(self) -> float | None:
        return dict(self.ma).get(20)

    @property
    def ma240(self) -> float | None:
        return dict(self.ma).get(240)


def _freshness(as_of: date, today: date) -> tuple[str, int | None]:
    """OK 狀態的新鮮度。UNKNOWN＝無法判定（as_of 晚於 today、或 staleness_days 無解）；不可當 FRESH。"""
    if as_of > today:
        return FRESHNESS_UNKNOWN, None
    days = staleness_days(as_of, today=today)
    if days is None:
        return FRESHNESS_UNKNOWN, None
    return (FRESHNESS_STALE if days > STALE_DAYS_DAILY else FRESHNESS_FRESH), days


def _check_result_fields(result: StockLatestOhlcv) -> tuple[str, ...]:
    """檢查 result 的可帶出欄位型別（固定訊息 TypeError）；回傳 reasons 的 tuple 版。不拆字串、不接受 None。"""
    if result.symbol is not None and not isinstance(result.symbol, str):
        raise TypeError(MSG_RESULT_FIELD_TYPE)
    if not isinstance(result.source, str) or not _aware_or_none(result.fetched_at):
        raise TypeError(MSG_RESULT_FIELD_TYPE)
    if result.error_code is not None and not isinstance(result.error_code, str):
        raise TypeError(MSG_RESULT_FIELD_TYPE)
    if not _str_seq_ok(result.reasons):
        raise TypeError(MSG_RESULT_FIELD_TYPE)
    return tuple(result.reasons)


def _not_ok_pack(result: StockLatestOhlcv, reasons: tuple[str, ...]) -> StockResearchSourcePack:
    return StockResearchSourcePack(
        state=result.state, symbol=result.symbol, as_of=result.as_of, fetched_at=result.fetched_at,
        source=result.source, freshness=FRESHNESS_UNKNOWN, staleness_days=None, price_basis=None,
        price_basis_verified=False, bar_count=0, first_date=None, close=None, ma=(), rsi14=None,
        volume_ratio5=None, bias20_pct=None, overextension_level=None, overheated=None, support_20d=None,
        resistance_20d=None, support_resistance_bars=None, limitations=(), error_code=result.error_code,
        reasons=reasons)


def build_stock_research_source_pack(result: StockLatestOhlcv, *, today: date,
                                     basis_verified: bool = False) -> StockResearchSourcePack:
    """`StockLatestOhlcv` ＋顯式 `today` → `StockResearchSourcePack`（純函式；規則見模組 docstring）。

    `basis_verified`（keyword-only、預設 False）：價格口徑「未調整原始價」是否已被**具名證據**驗證。
    目前沒有任何此類證據（FinMind 欄位單位與還原口徑未驗；不得單憑來源名稱判已驗），所有 caller 現應傳 False。
    """
    if type(basis_verified) is not bool:
        raise TypeError(MSG_BASIS_TYPE)
    if not isinstance(today, date) or isinstance(today, datetime):
        raise TypeError(MSG_TODAY_TYPE)
    if not isinstance(result, StockLatestOhlcv):
        raise TypeError(MSG_RESULT_TYPE)
    reasons = _check_result_fields(result)
    if result.state != STATE_OK:
        return _not_ok_pack(result, reasons)                # 不假成功：不算 facts、不補 0
    try:
        bars = to_bars_frame(result)
    except ValueError:
        raise ValueError(MSG_OK_INCONSISTENT) from None
    try:
        facts = build_stock_research_facts(bars, as_of=result.as_of, basis_verified=basis_verified)
    except StockResearchFactsInputError:
        raise ValueError(MSG_FACTS_FAILED) from None
    if facts.price_basis_verified is not basis_verified:    # facts 與要求的口徑旗標矛盾：fail closed，不讓 pack 悄悄升格／降格
        raise ValueError(MSG_FACTS_FAILED)
    freshness, days = _freshness(result.as_of, today)
    return StockResearchSourcePack(
        state=result.state, symbol=result.symbol, as_of=result.as_of, fetched_at=result.fetched_at,
        source=result.source, freshness=freshness, staleness_days=days, price_basis=facts.price_basis,
        price_basis_verified=facts.price_basis_verified, bar_count=facts.bar_count, first_date=facts.first_date,
        close=facts.close, ma=tuple(sorted(facts.ma.items())), rsi14=facts.rsi14, volume_ratio5=facts.volume_ratio5,
        bias20_pct=facts.bias20_pct, overextension_level=facts.overextension_level, overheated=facts.overheated,
        support_20d=facts.support_20d, resistance_20d=facts.resistance_20d,
        support_resistance_bars=facts.support_resistance_bars, limitations=tuple(facts.limitations),
        error_code=None, reasons=())
