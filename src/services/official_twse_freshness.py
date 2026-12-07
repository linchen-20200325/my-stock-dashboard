"""src/services/official_twse_freshness.py — 官方 FMTQIK 快取事實的「新鮮度／是否過期」判定（L3 薄層純函式；P1 S2-PREP；**不含 UI2 接線**）。

職責（一句話）：輸入一份已重驗的 `OfficialCloseFact` 與「現在」（aware datetime），輸出不可變的新鮮度結果
`fresh`／`stale`／`undeterminable`——**判不出來就回「無法判定」，不得補成 fresh 或 stale**（missing ≠ stale ≠ 0）。

規則來源（⛔ 本檔不自設任何新鮮度門檻）
====================================
直接委派 L0 `shared/freshness_policy.assess_daily`（客戶 2026-10-14 已核准：日頻資料最新有效資料落後超過
`DAILY_MAX_LAG_TRADING_DAYS` 個**交易日**＝已過期；以交易日計，不是曆日）。交易日曆由**呼叫端傳入**（`shared.trading_days.CalendarSets`，
由 L1 `twse_holiday_fetcher` 的休市表轉得；本檔**不讀檔、不連網、不自創假日表**）：
- 休市表完整 → 精確計數 → `fresh`／`stale`；
- 休市表取不到（`None`）或未涵蓋區間內某些日子 → 區間法：上界仍在上限內 → `fresh`（至多落後 N 個交易日）；下界已超過上限 → `stale`；
  其餘 → `undeterminable`（原因碼 `trading_calendar_unavailable`／`trading_calendar_incomplete`）。**不把假日猜成交易日或非交易日。**
- 資料日晚於「現在的台北日」→ `undeterminable`（`data_date_in_future`），不判 fresh。
- fact 不是 `ok`（`missing`／`invalid`）→ `undeterminable`，原因碼 `fact_missing`／`fact_invalid`，並帶出 fact 自己的原因碼；**不判 stale、也不判 fresh**。

「今天」＝ `now` 換算成台北日曆日。依 `freshness_policy` 的客戶定義，落後交易日數與時刻無關（今天若是交易日就計入），故本判定不看 17:00。
`now` 由呼叫端注入且必須 aware；本檔不取時鐘、不做 I/O。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from shared.freshness_policy import DAILY_MAX_LAG_TRADING_DAYS, FreshnessStatus, assess_daily
from shared.official_twse_cache_constants import TAIPEI_TZ
from shared.trading_days import CalendarSets, count_trading_days_after
from src.services.official_twse_cache_fact_service import FACT_INVALID, FACT_MISSING, FACT_OK, OfficialCloseFact

# ── 狀態 ──────────────────────────────────────────────────────────────
STATUS_FRESH = "fresh"
STATUS_STALE = "stale"
STATUS_UNDETERMINABLE = "undeterminable"

# ── 固定原因碼 ────────────────────────────────────────────────────────
REASON_WITHIN_LIMIT = "within_lag_limit"
REASON_BEYOND_LIMIT = "beyond_lag_limit"
REASON_CALENDAR_UNAVAILABLE = "trading_calendar_unavailable"
REASON_CALENDAR_INCOMPLETE = "trading_calendar_incomplete"
REASON_DATA_DATE_IN_FUTURE = "data_date_in_future"
REASON_FACT_MISSING = "fact_missing"
REASON_FACT_INVALID = "fact_invalid"

#: 休市表依據。
CALENDAR_PROVIDED = "provided"
CALENDAR_NONE = "none"

_STATUS_TO_IS_STALE = {STATUS_FRESH: False, STATUS_STALE: True, STATUS_UNDETERMINABLE: None}
_REASONS_BY_STATUS = {
    STATUS_FRESH: frozenset({REASON_WITHIN_LIMIT}),
    STATUS_STALE: frozenset({REASON_BEYOND_LIMIT}),
    STATUS_UNDETERMINABLE: frozenset({REASON_CALENDAR_UNAVAILABLE, REASON_CALENDAR_INCOMPLETE, REASON_DATA_DATE_IN_FUTURE,
                                      REASON_FACT_MISSING, REASON_FACT_INVALID}),
}


@dataclass(frozen=True)
class OfficialCloseFreshness:
    """新鮮度結果（不可變）。

    - `status`／`is_stale`：`fresh`＝False、`stale`＝True、`undeterminable`＝**None**（⛔ 不得補成 False）。
    - `reason`：固定原因碼（見模組常數）。`policy_detail`：L0 規則給的中文說明（追溯用，fresh／stale 才有，可含精確天數；`undeterminable` 一律為 None——原因只看 `reason`，不帶任何天數／區間）。
    - `data_date`：fact 的資料日（fact 非 ok 為 None）。`evaluated_on`：`now` 的台北日曆日。
    - `lag_trading_days_lower`／`lag_trading_days_upper`：(資料日, 評估日] 內交易日數的下／上界（休市表完整時兩者相等；判不出來為 None）。
    - `max_lag_trading_days`：套用的上限（取自 L0 規則）。`calendar_basis`：`provided`／`none`。
    - `fact_state`／`fact_reason`：原 fact 的狀態與原因碼（fact 非 ok 時才有 `fact_reason`）。
    """
    status: str
    is_stale: bool | None
    reason: str
    evaluated_on: date
    data_date: date | None = None
    lag_trading_days_lower: int | None = None
    lag_trading_days_upper: int | None = None
    max_lag_trading_days: int = DAILY_MAX_LAG_TRADING_DAYS
    calendar_basis: str = CALENDAR_NONE
    fact_state: str | None = None
    fact_reason: str | None = None
    policy_detail: str | None = None

    def __post_init__(self) -> None:
        if self.status not in _STATUS_TO_IS_STALE:
            raise ValueError("unknown status")
        if self.is_stale is not _STATUS_TO_IS_STALE[self.status]:
            raise ValueError("is_stale inconsistent with status")
        if self.reason not in _REASONS_BY_STATUS[self.status]:
            raise ValueError("reason inconsistent with status")
        if self.calendar_basis not in (CALENDAR_PROVIDED, CALENDAR_NONE):
            raise ValueError("unknown calendar_basis")
        self._check_cross_field_consistency()

    def _check_cross_field_consistency(self) -> None:
        """手工構造也不得出現矛盾組合（O1-1318-NB-4）。只涵蓋 `assess_official_close_freshness` 全部合法輸出皆滿足的不變量
        （本檔不自設整數常數，故以 `abs`／真值判斷表達「非負」「為 0」）。"""
        lo, hi, span_end = self.lag_trading_days_lower, self.lag_trading_days_upper, self.evaluated_on
        if (lo is None) != (hi is None):
            raise ValueError("lag bounds must be both None or both set")
        if lo is not None:
            if isinstance(lo, bool) or isinstance(hi, bool) or not isinstance(lo, int) or not isinstance(hi, int):
                raise ValueError("lag bounds must be ints")
            if lo != abs(lo) or lo > hi:                                      # 0 <= lower <= upper
                raise ValueError("lag bounds must satisfy 0 <= lower <= upper")
            if self.calendar_basis == CALENDAR_NONE and lo:                   # 無休市表時下界恆為 0
                raise ValueError("lag lower bound must be 0 without a calendar")
        if self.status != STATUS_UNDETERMINABLE:                              # fresh／stale
            if (self.data_date is None) != (lo is None):
                raise ValueError("fresh/stale: data_date and lag bounds must be both set or both None")
            if self.fact_state not in (None, FACT_OK) or self.fact_reason is not None:
                raise ValueError("fresh/stale requires an ok fact without fact_reason")
            if self.data_date is not None:
                if self.data_date > span_end or hi > (span_end - self.data_date).days or not self.policy_detail:
                    raise ValueError("fresh/stale: lag bounds/policy_detail inconsistent with data_date..evaluated_on")
            return
        # undeterminable：永不帶區間與 policy_detail
        if lo is not None or self.policy_detail is not None:
            raise ValueError("undeterminable must not carry lag bounds or policy_detail")
        if self.reason in (REASON_FACT_MISSING, REASON_FACT_INVALID):
            expected = FACT_MISSING if self.reason == REASON_FACT_MISSING else FACT_INVALID
            if self.data_date is not None or self.fact_state != expected or not self.fact_reason:
                raise ValueError("non-ok fact reason inconsistent with data_date/fact_state/fact_reason")
            return
        if self.data_date is None or self.fact_state != FACT_OK or self.fact_reason is not None:
            raise ValueError("undeterminable (ok fact) requires data_date, ok fact_state and no fact_reason")
        if (self.data_date > span_end) != (self.reason == REASON_DATA_DATE_IN_FUTURE):
            raise ValueError("data_date_in_future if and only if data_date is after evaluated_on")
        if self.reason != REASON_DATA_DATE_IN_FUTURE and (self.reason == REASON_CALENDAR_UNAVAILABLE) != (self.calendar_basis == CALENDAR_NONE):
            raise ValueError("calendar reason inconsistent with calendar_basis")


def assess_official_close_freshness(fact: OfficialCloseFact, *, now: datetime,
                                    calendar: CalendarSets | None) -> OfficialCloseFreshness:
    """判定一份已重驗 fact 的新鮮度。`now` 必須是 aware datetime（naive → `ValueError`）；`calendar`＝呼叫端提供的休市表或 `None`。"""
    if not isinstance(fact, OfficialCloseFact):
        raise TypeError("fact must be an OfficialCloseFact")
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    if calendar is not None and not isinstance(calendar, CalendarSets):
        raise TypeError("calendar must be a CalendarSets or None")
    today = now.astimezone(TAIPEI_TZ).date()
    basis = CALENDAR_NONE if calendar is None else CALENDAR_PROVIDED

    if not fact.ok:
        reason = REASON_FACT_MISSING if fact.state == FACT_MISSING else REASON_FACT_INVALID
        if fact.state not in (FACT_MISSING, FACT_INVALID):
            raise ValueError("unexpected fact state")
        return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=reason, evaluated_on=today,
                                      calendar_basis=basis, fact_state=fact.state, fact_reason=fact.reason)

    data_date = fact.result.as_of
    if data_date > today:
        return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=REASON_DATA_DATE_IN_FUTURE,
                                      evaluated_on=today, data_date=data_date, calendar_basis=basis, fact_state=fact.state)

    count = count_trading_days_after(data_date, today, calendar)
    verdict = assess_daily(data_date, today=today, calendar=calendar, calendar_kind="twse")
    common = dict(evaluated_on=today, data_date=data_date, lag_trading_days_lower=count.lower, lag_trading_days_upper=count.upper,
                  calendar_basis=basis, fact_state=fact.state, policy_detail=verdict.reason)
    if verdict.status is FreshnessStatus.FRESH:
        return OfficialCloseFreshness(status=STATUS_FRESH, is_stale=False, reason=REASON_WITHIN_LIMIT, **common)
    if verdict.status is FreshnessStatus.STALE:
        return OfficialCloseFreshness(status=STATUS_STALE, is_stale=True, reason=REASON_BEYOND_LIMIT, **common)
    if verdict.status is FreshnessStatus.UNDETERMINED:
        reason = REASON_CALENDAR_UNAVAILABLE if calendar is None else REASON_CALENDAR_INCOMPLETE
        common["lag_trading_days_lower"] = common["lag_trading_days_upper"] = None      # 判不出來就不報區間，避免被當成一個數字
        common["policy_detail"] = None       # L0 的「無法判定」說明帶「落後 X～Y 個交易日」區間；與上面清成 None 的欄位不一致，故不轉出（原因只看 `reason`）
        return OfficialCloseFreshness(status=STATUS_UNDETERMINABLE, is_stale=None, reason=reason, **common)
    raise ValueError("unexpected policy status")                                      # 有資料日時 L0 不會回 MISSING；真的來了就大聲失敗
