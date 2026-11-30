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

═══ 同一次 facts 的私有組裝邊界（R23.78／R23.82；**暫定介面，待 B／P 鎖定後可能改名**）═══
- `SourceFactsAssembly`（frozen）：**同一個** `StockResearchFacts` 物件（不複製、不攤平）＋成對的來源／資料日／取得時間／新鮮度。
  供 B 的證據層 `build_stock_research_evidence(facts, …)` 直接消費；**本檔不 import B 的檔案**。
- `assemble_source_facts(result: StockLatestOhlcv, *, today, basis_verified=False, basis_source=None)`：非 OK→None；OK 才算 facts，
  **恰算一次**。`basis_source` 只在非 None 時轉送給 `build_stock_research_facts`（None 時呼叫與先前逐位元相同）。
  `build_stock_research_source_pack` 改為「呼叫同一個內部組裝 → 攤平」，**不由攤平的 pack 重建 facts**。
- `assemble_twse_source_facts(result: TwseDailyOhlcv, *, today)`：TWSE 11549 單日→`basis_verified=False`＋`basis_source="unverified"`
  （非使用者聲明、系統亦未驗證）；`source` 取自解析器的顯名常數（匯出為 `SOURCE_LABEL_TWSE_11549`，**同一個字串**，不複製字面值）；
  單日 1 根→MA／乖離等缺值，不補 0、不複製假歷史。
- `staleness_days` 保留**來源原值**（`shared.staleness` 明載資料比預期新時可為負）：不強制 0、不在此改寫；`freshness` 沿用既有 `_freshness`
  規則（不改舊行為）；**日期晚於 `today`→UNKNOWN，不得 fresh**。證據層對負值的處置（undeterminable）由 B 負責，本檔不判。
- **`freshness` 對負 `staleness_days` 值非權威**：負值時 `assembly.freshness` 仍依既有舊規則為 fresh（不改行為）；B 的證據層以 `staleness_days`
  為準並映 undeterminable，**不得**讀 `assembly.freshness` 當新鮮度結論。
- **建構不變量只防呆**：`SourceFactsAssembly`／`StockResearchSourcePack` 的 `__post_init__` 擋「明顯不一致」（口徑與旗標、新鮮度與天數、成對欄位、
  symbol／bar_count 形狀…），**不**重驗 facts 的每個欄位（NaN、空 limitations、嵌套 replace 等需刻意繞過者不再擴大）。
  **來源與 facts 的綁定（這份 facts 是否真的來自該來源標記）由 B 的整合入口負責**（QA SF-1，歸 B）。
- `overextension_level`／`overheated` 在 facts 永遠成對：單邊有值（或單邊為 None）＝不完整→組裝邊界固定拒絕，不推定另一值；真 False 與 None 可區分。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime

from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract.target_selection import parse_ticker_input
from src.compute.strategy.stock_research_facts import (
    BASIS_SOURCE_UNVERIFIED,
    PRICE_BASIS_UNADJUSTED,
    PRICE_BASIS_UNADJUSTED_DECLARED,
    PRICE_BASIS_UNVERIFIED,
    StockResearchFacts,
    StockResearchFactsInputError,
    build_stock_research_facts,
)
from src.data.stock.stock_latest_ohlcv import STATE_OK, StockLatestOhlcv, rows_to_bars_frame, to_bars_frame
from src.data.stock.twse_daily_ohlcv import SOURCE_LABEL as SOURCE_LABEL_TWSE_11549
from src.data.stock.twse_daily_ohlcv import TwseDailyOhlcv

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
MSG_TWSE_RESULT_TYPE = "result must be a TwseDailyOhlcv"
MSG_ASSEMBLY_TYPE = "SourceFactsAssembly field has an invalid type"
MSG_ASSEMBLY_VALUE = "SourceFactsAssembly invariant violated"
#: facts 的價格口徑取值集合（以 `stock_research_facts` 實際常數為準）。
_BASIS_VALUES = (PRICE_BASIS_UNADJUSTED, PRICE_BASIS_UNADJUSTED_DECLARED, PRICE_BASIS_UNVERIFIED)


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
        if (self.overextension_level is None) is not (self.overheated is None):
            raise ValueError(MSG_PACK_VALUE)                            # 等級與 overheated 在 facts 永遠成對：單邊有值＝不完整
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


@dataclass(frozen=True)
class SourceFactsAssembly:
    """【暫定介面，待 B／P 鎖定後可能改名】同一次 `build_stock_research_facts` 的原始物件＋成對的來源／資料日／取得時間／新鮮度。

    `facts` 是**同一個物件**（非複製、非攤平）；`staleness_days` 為**來源原值**（可為負，不強制 0）；`freshness` 沿用 `_freshness` 規則。
    """
    facts: StockResearchFacts
    symbol: str
    source: str
    as_of: date
    fetched_at: datetime | None
    staleness_days: int | None
    freshness: str

    def __post_init__(self) -> None:
        if not isinstance(self.facts, StockResearchFacts):
            raise TypeError(MSG_ASSEMBLY_TYPE)
        if not isinstance(self.symbol, str) or not isinstance(self.source, str) or not self.symbol or not self.source:
            raise TypeError(MSG_ASSEMBLY_TYPE)
        if parse_ticker_input(self.symbol).symbol != self.symbol:      # 形狀以既有公開驗證路徑（L0 `parse_ticker_input`）為準；不複製規則
            raise ValueError(MSG_ASSEMBLY_VALUE)
        if not isinstance(self.as_of, date) or isinstance(self.as_of, datetime) or not _aware_or_none(self.fetched_at):
            raise TypeError(MSG_ASSEMBLY_TYPE)
        if self.staleness_days is not None and not _int_ok(self.staleness_days):
            raise TypeError(MSG_ASSEMBLY_TYPE)
        if self.freshness not in FRESHNESS_STATES:
            raise ValueError(MSG_ASSEMBLY_VALUE)
        if self.facts.as_of != self.as_of:
            raise ValueError(MSG_ASSEMBLY_VALUE)
        if not _int_ok(self.facts.bar_count) or self.facts.bar_count < 1:
            raise ValueError(MSG_ASSEMBLY_VALUE)
        if self.facts.price_basis not in _BASIS_VALUES or type(self.facts.price_basis_verified) is not bool or (
                self.facts.price_basis_verified != (self.facts.price_basis == PRICE_BASIS_UNADJUSTED)):
            raise ValueError(MSG_ASSEMBLY_VALUE)                       # 口徑與「已驗證」旗標必須一致
        if (self.facts.overextension_level is None) is not (self.facts.overheated is None):
            raise ValueError(MSG_ASSEMBLY_VALUE)                       # 等級與 overheated 單邊有值＝不完整→拒絕
        if self.freshness == FRESHNESS_UNKNOWN:
            if self.staleness_days is not None:
                raise ValueError(MSG_ASSEMBLY_VALUE)
        else:
            if self.staleness_days is None or (self.freshness == FRESHNESS_STALE) != (self.staleness_days > STALE_DAYS_DAILY):
                raise ValueError(MSG_ASSEMBLY_VALUE)                   # 負值合法（來源原值）；fresh／stale 與門檻一致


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


def _validate_common(today: object) -> None:
    if not isinstance(today, date) or isinstance(today, datetime):
        raise TypeError(MSG_TODAY_TYPE)


def _facts_once(bars, as_of: date, basis_verified: bool, basis_source: str | None) -> StockResearchFacts:
    """恰呼叫一次 `build_stock_research_facts`；`basis_source` 只在非 None 時才轉送（None 時呼叫與先前逐位元相同）。"""
    try:
        if basis_source is None:
            return build_stock_research_facts(bars, as_of=as_of, basis_verified=basis_verified)
        return build_stock_research_facts(bars, as_of=as_of, basis_verified=basis_verified, basis_source=basis_source)
    except StockResearchFactsInputError:
        raise ValueError(MSG_FACTS_FAILED) from None


def _assemble_finmind(result: StockLatestOhlcv, today: date, basis_verified: bool,
                      basis_source: str | None) -> tuple[tuple[str, ...], SourceFactsAssembly | None]:
    """內部：驗證輸入 → (reasons, assembly|None)。非 OK→assembly 為 None（reasons 供非 OK pack 使用）。"""
    if type(basis_verified) is not bool:
        raise TypeError(MSG_BASIS_TYPE)
    _validate_common(today)
    if not isinstance(result, StockLatestOhlcv):
        raise TypeError(MSG_RESULT_TYPE)
    reasons = _check_result_fields(result)
    if result.state != STATE_OK:
        return reasons, None                                # 不假成功：不算 facts、不補 0
    try:
        bars = to_bars_frame(result)
    except ValueError:
        raise ValueError(MSG_OK_INCONSISTENT) from None
    facts = _facts_once(bars, result.as_of, basis_verified, basis_source)
    if facts.price_basis_verified is not basis_verified:    # facts 與要求的口徑旗標矛盾：fail closed，不讓組裝悄悄升格／降格
        raise ValueError(MSG_FACTS_FAILED)
    freshness, days = _freshness(result.as_of, today)
    return reasons, SourceFactsAssembly(
        facts=facts, symbol=result.symbol, source=result.source, as_of=result.as_of, fetched_at=result.fetched_at,
        staleness_days=days, freshness=freshness)


def assemble_source_facts(result: StockLatestOhlcv, *, today: date, basis_verified: bool = False,
                          basis_source: str | None = None) -> SourceFactsAssembly | None:
    """【暫定介面】`StockLatestOhlcv` → 同一次 facts 的組裝邊界；非 OK→None（不假成功）。純函式，無 I/O、無時鐘。

    `basis_verified`（keyword-only、預設 False）與 `basis_source`（預設 None；非 None 才轉送給 facts）語意同 facts。
    FinMind 離線候選應以 `basis_verified=False, basis_source="unverified"` 呼叫（非使用者聲明、系統亦未驗證）。"""
    return _assemble_finmind(result, today, basis_verified, basis_source)[1]


def assemble_twse_source_facts(result: TwseDailyOhlcv, *, today: date) -> SourceFactsAssembly | None:
    """【暫定介面】TWSE 11549 單日結果 → 同一次 facts 的組裝邊界；非 OK（no_data／invalid_*）→None。純函式。

    `basis_verified=False`＋`basis_source="unverified"`；`source`＝解析器的顯名常數（`SOURCE_LABEL_TWSE_11549`），**不得**冒稱使用者聲明或 FinMind；
    單日 1 根→MA／乖離等缺值（不補 0、不複製假歷史）。"""
    _validate_common(today)
    if not isinstance(result, TwseDailyOhlcv):
        raise TypeError(MSG_TWSE_RESULT_TYPE)
    if result.state != STATE_OK:
        return None
    try:
        bars = rows_to_bars_frame(result.rows)
    except ValueError:
        raise ValueError(MSG_OK_INCONSISTENT) from None
    facts = _facts_once(bars, result.data_date, False, BASIS_SOURCE_UNVERIFIED)
    if facts.price_basis_verified is not False or facts.price_basis != PRICE_BASIS_UNVERIFIED:
        raise ValueError(MSG_FACTS_FAILED)                  # 單日 TWSE 絕不可被標為已驗證／使用者聲明
    freshness, days = _freshness(result.data_date, today)
    return SourceFactsAssembly(
        facts=facts, symbol=result.symbol, source=result.source, as_of=result.data_date, fetched_at=result.fetched_at,
        staleness_days=days, freshness=freshness)


def _pack_from_assembly(a: SourceFactsAssembly) -> StockResearchSourcePack:
    f = a.facts
    return StockResearchSourcePack(
        state=STATE_OK, symbol=a.symbol, as_of=a.as_of, fetched_at=a.fetched_at, source=a.source,
        freshness=a.freshness, staleness_days=a.staleness_days, price_basis=f.price_basis,
        price_basis_verified=f.price_basis_verified, bar_count=f.bar_count, first_date=f.first_date,
        close=f.close, ma=tuple(sorted(f.ma.items())), rsi14=f.rsi14, volume_ratio5=f.volume_ratio5,
        bias20_pct=f.bias20_pct, overextension_level=f.overextension_level, overheated=f.overheated,
        support_20d=f.support_20d, resistance_20d=f.resistance_20d,
        support_resistance_bars=f.support_resistance_bars, limitations=tuple(f.limitations),
        error_code=None, reasons=())


def build_stock_research_source_pack(result: StockLatestOhlcv, *, today: date,
                                     basis_verified: bool = False) -> StockResearchSourcePack:
    """`StockLatestOhlcv` ＋顯式 `today` → `StockResearchSourcePack`（純函式；規則見模組 docstring）。

    **內部呼叫 `assemble_source_facts` 的同一個組裝後攤平**（facts 恰算一次；不由 pack 重建 facts）。
    `basis_verified`（keyword-only、預設 False）：價格口徑「未調整原始價」是否已被**具名證據**驗證。
    目前沒有任何此類證據（FinMind 欄位單位與還原口徑未驗；不得單憑來源名稱判已驗），所有 caller 現應傳 False。
    """
    reasons, assembly = _assemble_finmind(result, today, basis_verified, None)
    if assembly is None:
        return _not_ok_pack(result, reasons)
    return _pack_from_assembly(assembly)
